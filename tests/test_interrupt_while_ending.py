"""One Ctrl-C while a run is ending keeps its record and its one JSON object; a
second one ends the command with 130, the record complete."""
from __future__ import annotations

import json
import os
import shutil
import signal
import sys
from pathlib import Path

import pytest

from dirtywork import cancel, rundir
from dirtywork.llm import LLMError
from dirtywork.runner import RunResult
from dirtywork.sandbox import SandboxError, docker as docker_mod, docker_args
from dirtywork.sandbox.docker import DockerSandbox
from dirtywork.sandbox.export import RunArtifacts
from dirtywork.transcript import Transcript

from .ending_doubles import OK, docker_run, is_container_rm, is_volume_rm, left_line, run_json
from .test_cancel import ctrl_c, no_escape, sentinel  # noqa: F401  (fixtures)
from .test_main import _host_repo, _install_host_harness

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

PACKAGE = str(Path(cancel.__file__).parent)


def _press(times):
    """A Ctrl-C, or two: the second while the first unwinds."""
    try:
        signal.raise_signal(signal.SIGINT)
    finally:
        if times == 2:
            signal.raise_signal(signal.SIGINT)


def _before(monkeypatch, obj, name, then):
    real = getattr(obj, name)

    def wrapped(*args, **kwargs):
        then()
        return real(*args, **kwargs)

    monkeypatch.setattr(obj, name, wrapped)


def _complete(data, status="completed", export="ok"):
    assert (data["status"], data["export_status"], bool(data["ended"])) == (status, export, True)


def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")


@pytest.mark.parametrize("times", [1, 2])
@pytest.mark.parametrize("step", ["record", "container", "volume", "transcript", "print"])
@no_escape
def test_ctrl_c_at_each_step(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, step, times):
    def at(argv, calls):
        if ((step == "container" and is_container_rm(argv) and sum(map(is_container_rm, calls)) == 2)
                or (step == "volume" and is_volume_rm(argv))):
            _press(times)

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    if step == "record":
        _before(monkeypatch, m, "_update_run_json", lambda: _press(times))
    if step == "transcript":
        _before(monkeypatch, Transcript, "close", lambda: _press(times))
    if step == "print":
        class Json:
            def __getattr__(self, name):
                return getattr(json, name)

            def dumps(self, *args, **kwargs):
                _press(times)
                return json.dumps(*args, **kwargs)

        monkeypatch.setattr(m, "json", Json())
    result = tmp_path / "result.json"
    code = m.main(argv + ["--result-file", str(result)])
    out, data = capsys.readouterr(), run_json(tmp_path)
    _complete(data)
    if times == 1:
        assert code == 0 and json.loads(out.out)["status"] == "completed" and result.exists()
    else:
        assert (code, out.out) == (130, "") and not result.exists()
    assert (left_line(data) in out.err) == (step in ("record", "container", "volume"))


@no_escape
def test_a_second_ctrl_c_after_the_first_was_handled(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if is_volume_rm(argv) else None)
    _before(monkeypatch, Transcript, "close", lambda: _press(1))
    assert m.main(argv) == 130
    out, data = capsys.readouterr(), run_json(tmp_path)
    _complete(data)
    assert out.out == "" and left_line(data) in out.err


@pytest.mark.parametrize("mode,status", [("host", "completed"), ("docker", "completed"),
                                         ("export-failed", "export_failed")])
@no_escape
def test_ctrl_c_at_run_end_keeps_the_status(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, mode, status):
    if mode == "host":
        m = _install_host_harness(monkeypatch, tmp_path)
        argv = ["run", "--repo", str(_host_repo(tmp_path)), "--sandbox", "none", "t"]
    else:
        export = RunArtifacts(export_status="export_failed: too big" if mode == "export-failed" else "ok")
        m, argv, _ = docker_run(tmp_path, monkeypatch, export=lambda cfg, **kw: export)
    real = Transcript.write

    def write(self, event, **fields):
        record = real(self, event, **fields)
        if event == "run_end":
            ctrl_c()
        return record

    monkeypatch.setattr(Transcript, "write", write)
    assert m.main(argv) == (0 if status == "completed" else 1)
    assert run_json(tmp_path)["status"] == status == json.loads(capsys.readouterr().out)["status"]


@pytest.mark.parametrize("times", [1, 2])
@no_escape
def test_ctrl_c_at_the_record_of_a_run_that_never_finalized(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, times):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.Runner, "run", lambda *a: RunResult("completed", 1, "ok", {}))
    _before(monkeypatch, m, "_update_run_json", lambda: _press(times))
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == (0 if times == 1 else 130)
    assert run_json(tmp_path)["status"] == "completed"


@pytest.mark.parametrize("step", ["after-export", "volume"])
@no_escape
def test_ctrl_c_while_a_failed_run_is_ending(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, step):
    m, argv, _ = docker_run(
        tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if step == "volume" and is_volume_rm(argv) else None)
    monkeypatch.setattr(m.Runner, "run", _boom)
    if step == "after-export":
        real = DockerSandbox.finalize

        def finalize(self):
            artifacts = real(self)
            ctrl_c()
            return artifacts

        monkeypatch.setattr(DockerSandbox, "finalize", finalize)
    assert m.main(argv) == 1
    data = run_json(tmp_path)
    _complete(data, "model_error")
    assert json.loads(capsys.readouterr().out)["status"] == "model_error"


@pytest.mark.parametrize("cause", ["setup-failure", "ctrl-c-before-the-start"])
@no_escape
def test_ctrl_c_during_a_rollback_is_recorded(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, cause):
    def start():
        if cause == "setup-failure":
            raise SandboxError("the container did not start")
        ctrl_c()

    m, argv, _ = docker_run(tmp_path, monkeypatch, start=start)
    _before(monkeypatch, m, "_roll_back_worktree", ctrl_c)
    assert m.main(argv) == 1
    data = run_json(tmp_path)
    status = "sandbox_error" if cause == "setup-failure" else "interrupted"
    assert data["status"] == status == json.loads(capsys.readouterr().out)["status"]
    assert not Path(data["worktree"]).exists()


@pytest.mark.parametrize("times", [1, 2])
@no_escape
def test_ctrl_c_in_the_clean_up_of_a_setup_failure(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, times):
    def start():
        raise SandboxError("the container did not start")

    m, argv, _ = docker_run(tmp_path, monkeypatch, start=start,
                            at=lambda argv, calls: _press(times) if is_volume_rm(argv) else None)
    assert m.main(argv) == (1 if times == 1 else 130)
    out, data = capsys.readouterr(), run_json(tmp_path)
    assert data["status"] == "sandbox_error" and data["ended"]
    assert left_line(data, worktree=False) in out.err
    assert bool(out.out) == (times == 1)


@pytest.mark.parametrize("presses", [1, 2])
@no_escape
def test_run_once_stops_the_bench_only_on_a_second_ctrl_c(tmp_path, monkeypatch, sentinel, ctrl_c, presses):
    m, argv, _ = docker_run(tmp_path, monkeypatch,
                            at=lambda argv, calls: _press(presses) if is_volume_rm(argv) else None)
    if presses == 1:
        assert m.run_once(argv)["status"] == "completed"
    else:
        with pytest.raises(AssertionError, match="KeyboardInterrupt escaped"):
            no_escape(m.run_once)(argv)


@pytest.mark.parametrize("presses", [1, 2])
@no_escape
def test_the_handlers_are_back_afterwards(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, presses):
    m, argv, _ = docker_run(tmp_path, monkeypatch,
                            at=lambda argv, calls: _press(presses) if is_volume_rm(argv) else None)
    assert m.main(argv) == (0 if presses == 1 else 130)
    assert signal.getsignal(signal.SIGINT) is signal.default_int_handler
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel


class _CtrlCAtBytecode:
    """A tracer that sends SIGINT, once or twice, at the n-th bytecode run in dirtywork's files."""

    def __init__(self, n, times=1):
        self.n, self.times, self.count = n, times, 0

    def __call__(self, frame, event, arg):
        if not frame.f_code.co_filename.startswith(PACKAGE):
            return None
        frame.f_trace_opcodes = True
        if event == "opcode":
            self.count += 1
            if self.count == self.n:
                _press(self.times)
        return self

    def run(self, call):
        # Set before settrace: Python 3.12 gives no opcode event at all without it.
        sys._getframe().f_trace_opcodes = True
        sys.settrace(self)
        try:
            return call()
        finally:
            sys.settrace(None)


@pytest.mark.parametrize("times", [1, 2])
@no_escape
def test_ctrl_c_at_every_bytecode_of_finish_run(tmp_path, capsys, sentinel, ctrl_c, times):
    import dirtywork.__main__ as m

    def one(n):
        run_dir = tmp_path / f"r{n}"
        run_dir.mkdir()
        rundir.write_run_json(run_dir, {"status": "running", "slug": "s"})
        calls = []
        sandbox = DockerSandbox(docker_args.DockerConfig(image="i"), run_dir=run_dir,
                                run=lambda argv, **kw: calls.append(argv) or OK, popen=None)
        sandbox.container, sandbox.volume, sandbox._slug = "dw-s", "dw-s-work", "s"
        sandbox._worktree, sandbox._exported = run_dir, (RunArtifacts(), None)
        transcript = Transcript(run_dir / "transcript.jsonl")
        end = m.RunEnd({"status": "completed"}, {"status": "completed"})
        tracer = _CtrlCAtBytecode(n, times)
        with cancel.signals_cancel_run():
            cancel.hold_interrupts()
            try:
                code = tracer.run(lambda: m._finish_run(end, run_dir=run_dir, sandbox=sandbox, transcript=transcript))
            except cancel.RunCancelled as e:
                code = e.exit_code
        out, data = capsys.readouterr(), rundir.read_run_json(run_dir)
        assert code == (130 if n and times == 2 else 0), n
        assert code or json.loads(out.out)["status"] == "completed", n
        assert data["status"] == "completed" and data["ended"], n
        assert ["volume", "rm", "dw-s-work"] in calls or "docker volume dw-s-work may still exist" in out.err, n
        shutil.rmtree(run_dir)
        return tracer.count

    total = one(0)
    assert total > 300
    for n in range(1, total + 1):
        one(n)


@no_escape
def test_ctrl_c_while_a_failed_host_run_is_ending(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    # No export here, so _fail_run's own hold is what keeps the record.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.Runner, "run", _boom)
    _before(monkeypatch, m, "_contract_fields", ctrl_c)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 1
    assert run_json(tmp_path)["status"] == "model_error" == json.loads(capsys.readouterr().out)["status"]
