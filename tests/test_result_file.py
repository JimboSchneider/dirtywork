"""--result-file: the exit code and the exact stdout text, on disk (issue #211)."""
from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from dirtywork.__main__ import DEFAULT_MODEL
from dirtywork.llm import LLMError
from dirtywork.sandbox import SandboxError

from .provider_doubles import patch_provider, tool_call_body
from .test_docker_lifecycle import _spawn_env, _start_fake_llm_server
from .test_main import _ScriptedClient, _first_run, _host_repo, _install_host_harness
from .test_rundir import _assert_atomic_renames, _spy_os_replace

REPO_ROOT = Path(__file__).resolve().parent.parent

# A text-mode stdout turns "\n" into "\r\n" on Windows; the contract is the text.
posix_bytes = pytest.mark.skipif(os.name == "nt", reason="byte equality with fd 1 is POSIX-only")


def _real_run_argv(repo, server, *extra):
    """A real `python -m dirtywork run`, host mode, against the stub model server."""
    return [sys.executable, "-m", "dirtywork", "run", "--repo", str(repo), "--sandbox", "none",
            "--base-url", f"http://127.0.0.1:{server.server_address[1]}/v1", *extra, "t"]


def _real_run_env(tmp_path):
    """The child's environment: a private HOME, so its runs directory is under tmp_path."""
    home = tmp_path / "home"
    home.mkdir()
    return _spawn_env(home)


def _run(m, repo, result, *extra):
    """main() for a host-mode run with --result-file. A KeyboardInterrupt that
    escapes would make pytest abort the session, so it becomes a failure."""
    try:
        return m.main(["run", "--repo", str(repo), "--sandbox", "none",
                       "--result-file", str(result), *extra, "t"])
    except KeyboardInterrupt:
        raise AssertionError("KeyboardInterrupt escaped main()") from None


def _assert_result(result: Path, rc: int, out: str) -> dict:
    """The file is one JSON object: the exit code and exactly what went to stdout."""
    assert json.loads(result.read_text()) == {"exit_code": rc, "stdout": out}
    assert [p.name for p in result.parent.iterdir() if p.name.endswith(".tmp")] == []
    return json.loads(out) if out else {}


def test_result_file_for_a_completed_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    replaced = _spy_os_replace(monkeypatch)
    rc = _run(m, repo, result)
    assert rc == 0
    assert _assert_result(result, 0, capsys.readouterr().out)["status"] == "completed"
    _assert_atomic_renames(replaced, result)       # through the one atomic writer, not a direct write


def test_result_file_for_a_run_that_ends_max_turns(tmp_path, monkeypatch, capsys):
    loop = [tool_call_body("write_file", {"path": "new.txt", "content": "x\n"})]
    m = _install_host_harness(monkeypatch, tmp_path, loop)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result, "--max-turns", "2")
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "max_turns"


def test_result_file_for_a_failed_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def boom(self, system_prompt, task):
        raise LLMError("connection dropped")

    monkeypatch.setattr(m.Runner, "run", boom)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "model_error"


def test_result_file_for_a_setup_failure(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    class ExplodingHost:
        def __init__(self, *args, **kwargs):
            pass

        def start(self, *args, **kwargs):
            raise SandboxError("boom at start")

    monkeypatch.setattr(m, "HostSandbox", ExplodingHost)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "sandbox_error"


def test_result_file_for_an_interrupted_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    class Interrupting(_ScriptedClient):
        def reply(self, model, messages, tools):
            raise KeyboardInterrupt

    patch_provider(monkeypatch, m, lambda base_url=None: Interrupting(base_url))
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "interrupted"


def test_result_file_for_a_preflight_error_has_code_2_and_empty_stdout(tmp_path, capsys):
    import dirtywork.__main__ as m
    result = tmp_path / "result.json"
    rc = m.main(["run", "--repo", str(tmp_path / "nope"), "--result-file", str(result), "t"])
    assert rc == 2
    out = capsys.readouterr().out
    assert out == ""
    _assert_result(result, 2, "")


def test_result_file_for_a_run_dir_collision_has_code_2(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "make_slug", lambda task, now: "fixed-slug")
    (tmp_path / "runs" / "fixed-slug").mkdir(parents=True)
    result = tmp_path / "result.json"
    rc = _run(m, repo, result)
    assert rc == 2
    out = capsys.readouterr().out
    assert out == ""
    _assert_result(result, 2, "")


def test_result_file_on_resume(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    result = tmp_path / "result.json"
    rc = m.main(["resume", Path(first["run_dir"]).name, "--result-file", str(result)])
    assert rc == 2                                   # a completed run needs --feedback
    assert capsys.readouterr().out == ""
    _assert_result(result, 2, "")

    def boom(self, system_prompt, task):
        raise LLMError("connection dropped")

    monkeypatch.setattr(m.Runner, "run", boom)
    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going",
                 "--result-file", str(result)])
    assert rc == 1
    assert _assert_result(result, 1, capsys.readouterr().out)["status"] == "model_error"


def test_result_file_through_run_once(tmp_path, monkeypatch):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    before = sys.stdout
    payload = m.run_once(["run", "--repo", str(repo), "--sandbox", "none",
                          "--result-file", str(result), "t"])
    assert sys.stdout is before
    data = json.loads(result.read_text())
    assert data["exit_code"] == 0
    assert json.loads(data["stdout"]) == payload
    assert data["stdout"].endswith("}\n")


def test_argparse_error_leaves_no_result_file(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    with pytest.raises(SystemExit) as caught:
        _run(m, repo, result, "--stall-turns", "-1")
    assert caught.value.code == 2
    assert not result.exists()


def test_unwritable_result_file_keeps_stdout_and_exit_code(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = _run(m, repo, tmp_path / "no-such-dir" / "result.json")
    captured = capsys.readouterr()
    assert rc == 0
    assert json.loads(captured.out)["status"] == "completed"
    assert "cannot write --result-file" in captured.err


def test_without_the_flag_stdout_is_not_wrapped(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def must_not_wrap(inner):
        raise AssertionError("stdout wrapped without --result-file")

    monkeypatch.setattr(m, "_StdoutTee", must_not_wrap)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"


def test_result_file_matches_the_bytes_a_launcher_captures(tmp_path):
    """A real process with stdout on a pipe: the launcher's view of fd 1 and
    the file agree. Preflight error only; no model is needed for it."""
    result = tmp_path / "result.json"
    cp = subprocess.run(
        [sys.executable, "-m", "dirtywork", "run", "--repo", str(tmp_path / "nope"),
         "--result-file", str(result), "t"],
        capture_output=True, cwd=str(REPO_ROOT), timeout=120)
    assert cp.returncode == 2
    data = json.loads(result.read_text())
    assert data == {"exit_code": 2, "stdout": ""}
    assert cp.stdout == data["stdout"].encode()


@posix_bytes
def test_result_file_matches_the_bytes_of_a_completed_real_process(tmp_path):
    """A real process, a non-empty stdout on a pipe: what the launcher read
    from fd 1, byte for byte, is the file's `stdout`, and the process's exit
    status is the file's `exit_code`."""
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    server, _ = _start_fake_llm_server(DEFAULT_MODEL, [])     # every chat request answers "done"
    try:
        cp = subprocess.run(_real_run_argv(repo, server, "--result-file", str(result)),
                            env=_real_run_env(tmp_path), cwd=str(REPO_ROOT),
                            capture_output=True, timeout=120)
    finally:
        server.shutdown()
    assert result.exists(), cp.stderr.decode("utf-8", "replace")[-2000:]
    data = json.loads(result.read_text())
    assert cp.returncode == data["exit_code"] == 0, cp.stderr.decode("utf-8", "replace")[-2000:]
    assert cp.stdout == data["stdout"].encode()
    assert cp.stdout and json.loads(cp.stdout)["status"] == "completed"


class _BrokenPipe(io.StringIO):
    """The launcher closed its end: every write raises BrokenPipeError."""

    def write(self, text):
        raise BrokenPipeError(32, "Broken pipe")


def _closed_stream():
    """A closed stream: every write raises ValueError."""
    stream = io.StringIO()
    stream.close()
    return stream


@pytest.mark.parametrize("dead_stdout", [_BrokenPipe, _closed_stream, lambda: None],
                         ids=["broken-pipe", "closed", "absent"])
def test_result_file_survives_a_stdout_that_cannot_be_written(tmp_path, monkeypatch, dead_stdout):
    """The launcher is gone: stdout raises on every write, is closed, or is
    absent (sys.stdout is None when fd 1 was closed at start). The run still
    ends and the file holds its result. A tee that did not ignore each would
    let out BrokenPipeError, ValueError or AttributeError and write no file."""
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    result = tmp_path / "result.json"
    with contextlib.redirect_stdout(dead_stdout()):
        rc = _run(m, repo, result)
    assert rc == 0
    data = json.loads(result.read_text())
    assert data["exit_code"] == 0 and data["stdout"].endswith("}\n")
    assert json.loads(data["stdout"])["status"] == "completed"
