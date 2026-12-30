"""One tolerant stderr for `run` and `resume` (issue #211): main() swaps
sys.stderr for a stream whose writes never fail the run, so no stderr line on
the run path needs its own guard. POSIX only. Host mode with a scripted
provider, or the fake DockerSandbox."""
from __future__ import annotations

import contextlib
import io
import json
import os
import signal
import sys
from pathlib import Path

import pytest

from dirtywork import __main__ as m, cancel
from dirtywork.sandbox import RunArtifacts

from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_main import _docker_mode_scaffold, _host_repo, _install_host_harness
from .test_signals import _DEAD, _DeadStderr, _docker_fakes, _host_argv

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def _main_with_stderr(m, monkeypatch, tmp_path, stderr, *extra):
    monkeypatch.setattr(sys, "stderr", stderr)
    return no_escape(m.main)(_host_argv(_host_repo(tmp_path), *extra))


@pytest.mark.parametrize("exc", _DEAD, ids=["oserror", "valueerror"])
def test_dead_stderr_during_finalize_does_not_stop_the_export(
        tmp_path, monkeypatch, capsys, sentinel, exc):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    _docker_fakes(m, monkeypatch)

    def finalize(self):
        print("exporting", file=sys.stderr)
        return RunArtifacts(export_status="ok", diff_stat="1 file changed")

    monkeypatch.setattr(m.DockerSandbox, "finalize", finalize)
    monkeypatch.setattr(sys, "stderr", _DeadStderr(exc))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    assert (rc, payload["status"]) == (0, "completed")
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert (run_json["export_status"], run_json["diff_stat"]) == ("ok", "1 file changed")


def test_dead_stderr_at_the_change_guard_line_keeps_a_finished_run_finished(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    real_run = m.Runner.run

    def run(self, system_prompt, task):
        result = real_run(self, system_prompt, task)
        result.extra["changed_reason"] = "no git here"
        return result

    monkeypatch.setattr(m.Runner, "run", run)
    rc = _main_with_stderr(m, monkeypatch, tmp_path, _DeadStderr(OSError(5, "gone")))
    payload = json.loads(capsys.readouterr().out)
    assert (rc, payload["status"]) == (0, "completed")


def test_dead_stderr_at_the_context_window_warning_does_not_raise_out_of_main(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    rc = _main_with_stderr(m, monkeypatch, tmp_path, _DeadStderr(OSError(5, "gone")))
    assert (rc, json.loads(capsys.readouterr().out)["status"]) == (0, "completed")


def test_no_stderr_at_start_keeps_stdout_to_the_one_json_object(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    monkeypatch.setattr(m, "TASK_WARN_FRACTION", 0)             # every advisory line fires
    rc = _main_with_stderr(m, monkeypatch, tmp_path, None)
    out = capsys.readouterr().out
    assert rc == 0 and json.loads(out)["status"] == "completed"
    assert out.startswith("{") and out.endswith("}\n")          # nothing else on stdout


def test_stderr_is_restored_after_main_returns_and_after_it_raises(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    before = io.StringIO()
    monkeypatch.setattr(sys, "stderr", before)
    no_escape(m.main)(_host_argv(_host_repo(tmp_path)))
    assert sys.stderr is before
    inside = []

    def boom(args):
        inside.append(sys.stderr)
        raise ZeroDivisionError

    monkeypatch.setattr(m, "_run_or_resume", boom)
    with pytest.raises(ZeroDivisionError):
        m.main(_host_argv(tmp_path))
    assert inside[0] is not before                              # replaced for the run
    assert sys.stderr is before


def test_the_text_still_reaches_a_redirected_stderr(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    buf = io.StringIO()
    with contextlib.redirect_stderr(buf):
        no_escape(m.main)(_host_argv(_host_repo(tmp_path), "--context-window", "32768"))
    payload = json.loads(capsys.readouterr().out)
    assert buf.getvalue().splitlines()[:2] == [f"transcript: {payload['transcript']}",
                                               f"worktree:   {payload['worktree']}"]


@pytest.mark.parametrize("inner", [None, *map(_DeadStderr, _DEAD)], ids=["none", "oserror", "valueerror"])
def test_the_wrapper_drops_text_for_a_dead_or_absent_stream(inner):
    stream = m._TolerantStream(inner)
    assert stream.write("abc") == 3
    stream.flush()


@pytest.mark.parametrize("exc", [RuntimeError("boom"), cancel.RunCancelled(getattr(signal, "SIGHUP", signal.SIGTERM))],
                         ids=["runtimeerror", "runcancelled"])
def test_the_wrapper_lets_every_other_error_out(exc):
    stream = m._TolerantStream(_DeadStderr(exc))
    with pytest.raises(type(exc)):
        stream.write("abc")
    with pytest.raises(type(exc)):
        stream.flush()


def test_the_wrapper_passes_other_attributes_to_the_inner_stream():
    assert m._TolerantStream(io.StringIO()).isatty() is False
