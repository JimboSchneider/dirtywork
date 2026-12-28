"""SIGTERM and SIGHUP by launch phase, through main() (issue #211), continued
from tests/test_signals.py: a failed sandbox start, a signal after run.json
exists but before the loop, and Ctrl-C inside the sandbox start;
tests/test_signals_loop.py goes on from there. POSIX only. No real Docker, no
model: host mode with a scripted provider, or the fake DockerSandbox. Signals
are sent with signal.raise_signal from a faked step."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from dirtywork.procs import Captured
from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox

from .provider_doubles import text_body, tool_call_body
from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_main import (_ScriptedClient, _docker_mode_scaffold, _first_run, _host_repo,
                        _install_host_harness)
from .test_signals import (_DEAD, _DeadStderr, _assert_ended_interrupted, _assert_handlers_restored,
                           _assert_interrupted, _assert_rolled_back, _assert_setup_failure,
                           _branches, _ctrl_c, _ctrl_c_noting_worktrees, _docker_fakes,
                           _host_argv, _signal_once, _signal_then, _start_failure,
                           _stderr_gone)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


# ---- the held window ends in an error: the error keeps its outcome --------

@pytest.mark.parametrize("held", [None, "SIGTERM", "SIGHUP"])
def test_sandbox_start_failure_is_a_setup_failure_with_or_without_a_held_signal(
        tmp_path, monkeypatch, capsys, sentinel, held):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "start", _start_failure(held))
    rc = no_escape(m.main)(_host_argv(repo))
    _assert_setup_failure(json.loads(capsys.readouterr().out), rc, repo)
    _assert_handlers_restored(sentinel)


@pytest.mark.parametrize("held", [None, "SIGHUP"])
def test_setup_failure_is_recorded_before_stderr_is_written(
        tmp_path, monkeypatch, capsys, sentinel, held):
    # A hung-up terminal makes the stderr write fail. run.json says
    # `sandbox_error` by then, and the stdout JSON and the result file still go out.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "start", _start_failure(held))
    recorded = _stderr_gone(monkeypatch, tmp_path)
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(_host_argv(repo, "--result-file", str(result)))
    out = capsys.readouterr().out
    _assert_setup_failure(json.loads(out), rc, repo)
    assert recorded[-1] == "sandbox_error"                       # recorded first, then the failed write
    assert json.loads(result.read_text()) == {"exit_code": 1, "stdout": out}
    _assert_handlers_restored(sentinel)


def test_sandbox_start_failure_with_a_held_signal_leaves_no_container(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_start=_start_failure("SIGTERM"))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    _assert_setup_failure(json.loads(capsys.readouterr().out), rc, repo)
    assert len(made) == 1 and made[0].stopped                  # the half-started container is torn down
    assert finalized == []                                      # it never started: nothing to export
    _assert_handlers_restored(sentinel)


# ---- run.json exists, before the loop -------------------------------------

@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP"])
def test_signal_after_run_json_before_the_loop_is_interrupted(
        tmp_path, monkeypatch, capsys, sentinel, name):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context, name))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == f"cancelled by {name}"
    assert _ScriptedClient.instances[-1].calls == 0
    _assert_handlers_restored(sentinel)


def test_sigterm_before_the_loop_leaves_no_container(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert len(made) == 1 and made[0].stopped                  # the container is torn down
    assert finalized == made                                    # exported once, before teardown
    assert payload["export_status"] == "ok"
    _assert_handlers_restored(sentinel)


def test_sigterm_inside_sandbox_start_waits_for_a_whole_sandbox_then_stops_it(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_start=_signal_once())
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert len(made) == 1 and made[0].stopped
    assert finalized == made
    _assert_handlers_restored(sentinel)


def test_second_signal_during_teardown_is_ignored(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_stop=_signal_once())
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert made[0].stopped
    _assert_handlers_restored(sentinel)


def test_ctrl_c_before_the_loop_ends_interrupted_with_json(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _ctrl_c)
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"


def test_signal_while_a_ctrl_c_before_the_loop_is_recorded_keeps_interrupted(
        tmp_path, monkeypatch, capsys, sentinel):
    # red without cancel.hold() in _execute's `except KeyboardInterrupt` (the
    # signal would raise inside _fail_run, main() would return 143 with no
    # JSON and run.json would stay `running`)
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _ctrl_c)
    monkeypatch.setattr(m, "_update_run_json", _signal_then(m._update_run_json))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"            # the Ctrl-C, not the late signal
    _assert_handlers_restored(sentinel)


# ---- Ctrl-C before the sandbox started: interrupted, nothing kept ----------

def test_ctrl_c_inside_sandbox_start_stops_the_half_started_sandbox(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    present = []
    made, finalized = _docker_fakes(m, monkeypatch,
                                    on_start=_ctrl_c_noting_worktrees(repo, present))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_ended_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"
    assert made[0].stopped
    assert finalized == []                                      # it never started: nothing to export
    # The worktree was made without a checkout and nothing was exported into
    # it. Kept, it would be resumable, and the resume would see every file deleted.
    assert present == [Path(payload["worktree"]).name]
    _assert_rolled_back(payload, repo)
    _assert_handlers_restored(sentinel)


def test_ctrl_c_inside_host_sandbox_start_rolls_the_worktree_back(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    present = []
    monkeypatch.setattr(m.HostSandbox, "start", _ctrl_c_noting_worktrees(repo, present))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_ended_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"
    assert _ScriptedClient.instances[-1].calls == 0            # no model turn happened
    assert present == [Path(payload["worktree"]).name]
    _assert_rolled_back(payload, repo)
    _assert_handlers_restored(sentinel)


def test_ctrl_c_inside_sandbox_start_on_resume_leaves_the_prior_worktree(
        tmp_path, monkeypatch, capsys, sentinel):
    # A resume works in the prior run's worktree. It does not own it, so it
    # asks for no rollback, and the prior run's work and branch stay.
    m, repo, rc = _first_run(monkeypatch, tmp_path, [
        tool_call_body("write_file", {"path": "new.txt", "content": "x\n"}), text_body()])
    first = json.loads(capsys.readouterr().out)
    present, removed = [], []
    monkeypatch.setattr(m.HostSandbox, "start", _ctrl_c_noting_worktrees(repo, present))
    monkeypatch.setattr(m, "remove_worktree", lambda repo, slug: removed.append(slug))
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == "interrupted"
    assert payload["resumed_from"] == Path(first["run_dir"]).name
    assert (payload["worktree"], payload["branch"]) == (first["worktree"], first["branch"])
    assert present == [Path(first["worktree"]).name]
    assert removed == []
    assert (Path(first["worktree"]) / "new.txt").read_text() == "x\n"
    assert _branches(repo, first["branch"]) == [first["branch"]]
    _assert_handlers_restored(sentinel)


def test_ctrl_c_as_the_watchdog_starts_stops_the_sandbox(tmp_path, monkeypatch, capsys, sentinel):
    # start() has returned, the sandbox is not yet the caller's: red when the
    # teardown only owns the sandbox once _build_sandbox has returned.
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch, on_watchdog_start=_ctrl_c)
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    _assert_ended_interrupted(payload, rc)
    assert len(made) == 1 and made[0].stopped                  # the container is torn down
    assert finalized == []                                      # it never started: nothing to export
    _assert_rolled_back(payload, repo)
    _assert_handlers_restored(sentinel)


def test_ctrl_c_as_the_watchdog_starts_on_resume_stops_the_sandbox(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    _docker_fakes(m, monkeypatch)
    assert m.main(["run", "--repo", str(repo), "some task"]) == 0
    first = json.loads(capsys.readouterr().out)
    made, finalized = _docker_fakes(m, monkeypatch, on_watchdog_start=_ctrl_c)
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)                            # the prior worktree is kept
    assert len(made) == 1 and made[0].stopped
    assert finalized == []
    _assert_handlers_restored(sentinel)


# ---- a dead stderr before run.json -----------------------------------------

def _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, exc, held=None):
    """One host run, with stderr dead from the start of main() and an optional
    signal held since the slug. Returns (rc, stdout text, payload, result file)."""
    repo = _host_repo(tmp_path)
    if held:
        monkeypatch.setattr(m, "create_worktree", _signal_then(m.create_worktree, held))
    monkeypatch.setattr(sys, "stderr", _DeadStderr(exc))
    result = tmp_path / "result.json"
    # a known window: no warning before the worktree exists
    argv = _host_argv(repo, "--context-window", "32768", "--result-file", str(result))
    rc = no_escape(m.main)(argv)
    out = capsys.readouterr().out
    return rc, out, json.loads(out or "null"), result


def _assert_recorded_and_finished(rc, out, payload, result, status):
    assert payload["status"] == status
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == status
    assert Path(payload["worktree"]).is_dir()
    assert json.loads(result.read_text()) == {"exit_code": rc, "stdout": out}


@pytest.mark.parametrize("exc", _DEAD, ids=["oserror", "valueerror"])
def test_dead_stderr_before_run_json_still_records_and_finishes_the_run(
        tmp_path, monkeypatch, capsys, sentinel, exc):
    # The `transcript:` and `worktree:` lines are written after the worktree
    # exists and before run.json: a failed write must not skip the record.
    m = _install_host_harness(monkeypatch, tmp_path)
    rc, out, payload, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, exc)
    assert rc == 0
    _assert_recorded_and_finished(rc, out, payload, result, "completed")
    _assert_handlers_restored(sentinel)


@pytest.mark.parametrize("exc", _DEAD, ids=["oserror", "valueerror"])
def test_dead_stderr_with_a_held_sighup_ends_interrupted_with_its_record(
        tmp_path, monkeypatch, capsys, sentinel, exc):
    m = _install_host_harness(monkeypatch, tmp_path)
    rc, out, payload, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, exc, "SIGHUP")
    assert rc == 1
    _assert_recorded_and_finished(rc, out, payload, result, "interrupted")
    _assert_handlers_restored(sentinel)


def test_dead_stderr_does_not_stop_the_task_size_advice_from_running_the_task(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    monkeypatch.setattr(m, "TASK_WARN_FRACTION", 0)             # the advisory line fires
    advised = []
    real_warn = m._warn_task_size
    monkeypatch.setattr(m, "_warn_task_size", lambda ctx: (advised.append("warn"), real_warn(ctx)))
    rc, out, payload, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, OSError(5, "gone"))
    assert "warn" in advised and rc == 0
    _assert_recorded_and_finished(rc, out, payload, result, "completed")
    _assert_handlers_restored(sentinel)


@pytest.mark.parametrize("step, error", [("worktree_base_commit", "WorkspaceError"),
                                         ("create_run_dir", "RunDirError")])
def test_dead_stderr_keeps_exit_2_for_a_refusal_after_the_worktree_exists(
        tmp_path, monkeypatch, capsys, sentinel, step, error):
    m = _install_host_harness(monkeypatch, tmp_path)

    def refuse(*args, **kwargs):
        raise getattr(m, error)("refused")

    monkeypatch.setattr(m, step, refuse)
    rc, out, _, result = _run_with_dead_stderr(m, monkeypatch, capsys, tmp_path, OSError(5, "gone"))
    assert (rc, out) == (2, "")
    assert json.loads(result.read_text()) == {"exit_code": 2, "stdout": ""}
    _assert_handlers_restored(sentinel)


def test_the_transcript_and_worktree_lines_reach_a_live_stderr(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    rc = no_escape(m.main)(_host_argv(_host_repo(tmp_path), "--context-window", "32768"))
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert captured.err.splitlines()[:2] == [f"transcript: {payload['transcript']}",
                                             f"worktree:   {payload['worktree']}"]
    assert rc == 0


# ---- the volume is kept from the moment the run has started ------------------

def test_a_started_docker_run_marks_its_export_pending(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, _ = _docker_fakes(m, monkeypatch)
    assert m.main(["run", "--repo", str(repo), "some task"]) == 0
    assert made[0].export_pending is True  # the fake finalize never clears it


def _real_sandbox_fakes(m, monkeypatch, start_error=None):
    """A real DockerSandbox around a start() that only names its volume (then raises `start_error`);
    returns the recorded docker calls."""
    calls = []

    def docker_run(argv, **kw):
        calls.append(list(argv))
        return Captured(1, b"", False, False)

    class Recording(RealDockerSandbox):
        """The real finalize() and stop() around a start() that creates nothing."""

        def __init__(self, cfg, **kw):
            super().__init__(cfg, run=docker_run, popen=None, **kw)  # popen: never reached

        def start(self, worktree, repo, slug, base_commit, **kw):
            self.volume, self._worktree, self._slug = "dw-fake-work", worktree, slug
            if start_error:
                raise start_error
            self.watchdog = MagicMock(violation=None, **{"is_alive.return_value": False,
                                                         "take_violation.return_value": None})

        def bash(self, command, timeout):
            return "exit_code: 1"  # the change guard's fingerprint: off for this run

    monkeypatch.setattr(m.docker_cli, "run", docker_run)
    monkeypatch.setattr(m, "DockerSandbox", Recording)
    return calls


def test_a_sandbox_that_never_came_up_still_removes_its_volume(tmp_path, monkeypatch, capsys, sentinel):
    # regression guard
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    calls = _real_sandbox_fakes(m, monkeypatch, start_error=RuntimeError("boom"))
    m.main(["run", "--repo", str(repo), "some task"])
    assert ["volume", "rm", "dw-fake-work"] in calls


def test_ctrl_c_before_the_sandbox_finalize_runs_keeps_the_volume(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    calls, fired = _real_sandbox_fakes(m, monkeypatch), []
    real_hold = m.cancel.hold

    def hold():
        real_hold()
        if sys._getframe(1).f_code.co_name == "finalize" and not fired:
            fired.append(1)
            raise KeyboardInterrupt  # before DockerSandbox.finalize is entered

    monkeypatch.setattr(m.cancel, "hold", hold)
    no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    assert fired == [1]
    assert ["volume", "rm", "dw-fake-work"] not in calls
    assert "docker volume dw-fake-work kept: the export did not finish." in capsys.readouterr().err


def test_a_failed_run_whose_export_also_fails_says_how_to_recover_the_work(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    calls = _real_sandbox_fakes(m, monkeypatch)

    def boom(*a, **kw):
        raise RuntimeError("boom")

    monkeypatch.setattr(m, "load_repo_context", boom)          # outside the runner
    monkeypatch.setattr(RealDockerSandbox, "finalize", boom)
    assert m.main(["run", "--repo", str(repo), "some task"]) != 0
    assert ["volume", "rm", "dw-fake-work"] not in calls
    assert "docker volume dw-fake-work kept: the export did not finish." in capsys.readouterr().err
