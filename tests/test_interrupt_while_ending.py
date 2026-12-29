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
