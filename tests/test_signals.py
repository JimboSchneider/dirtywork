"""SIGTERM and SIGHUP by launch phase, through main() (issue #211): from before
a slug exists up to the runner loop; tests/test_signals_loop.py goes on from
there. POSIX only. No real Docker, no model: host mode with a scripted
provider, or the fake DockerSandbox. Signals are sent with signal.raise_signal
from a faked step."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from dirtywork import procs
from dirtywork.procs import Captured
from dirtywork.sandbox import RunArtifacts, SandboxError
from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox

from .provider_doubles import text_body, tool_call_body
from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_main import (_ScriptedClient, _docker_mode_scaffold, _fake_docker_sandbox_class,
                        _first_run, _host_repo, _install_host_harness, _read_only_run_json)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

BOTH = [("SIGTERM", 143), ("SIGHUP", 129)]


def _host_argv(repo, *extra):
    return ["run", "--repo", str(repo), "--sandbox", "none", *extra, "some task"]


def _signal_once(name="SIGTERM"):
    """A callable that sends this process the signal the first time it runs."""
    fired = []

    def fire(*args, **kwargs):
        if not fired:
            fired.append(1)
            signal.raise_signal(getattr(signal, name))

    return fire


def _signal_then(original, name="SIGTERM"):
    """`original`, preceded by one signal: the step itself still completes."""
    fire = _signal_once(name)

    def wrapped(*args, **kwargs):
        fire()
        return original(*args, **kwargs)

    return wrapped


def _ctrl_c(*args, **kwargs):
    raise KeyboardInterrupt


def _ctrl_c_noting_worktrees(repo, present):
    """A Ctrl-C that first notes which worktrees exist at the moment it lands."""
    def fire(*args, **kwargs):
        present.extend(sorted(p.name for p in (repo / ".worktrees").iterdir()))
        raise KeyboardInterrupt

    return fire


def _start_failure(name=None):
    """A sandbox start that fails. With `name`, that signal arrives first: it
    is held, because the sandbox is not whole yet."""
    def start(*args, **kwargs):
        if name is not None:
            signal.raise_signal(getattr(signal, name))
        raise SandboxError("boom at start")

    return start


class _DeadStderr:
    """A stderr whose every write and flush fails, as on a terminal that hung
    up. on_write, if given, is called with the text before the failure."""

    def __init__(self, exc, on_write=None):
        self._exc = exc
        self._on_write = on_write

    def write(self, text):
        if self._on_write:
            self._on_write(text)
        raise self._exc

    def flush(self):
        raise self._exc


_DEAD = [OSError(5, "Input/output error"), ValueError("I/O operation on closed file")]


def _stderr_gone(monkeypatch, tmp_path):
    """Make stderr fail as on a terminal that hung up. Returns a list that
    receives run.json's status (None before it exists) at each failed write."""
    recorded = []

    def note(text):
        found = list((tmp_path / "runs").rglob("run.json"))
        recorded.append(json.loads(found[0].read_text())["status"] if found else None)

    monkeypatch.setattr(sys, "stderr", _DeadStderr(OSError(5, "Input/output error"), note))
    return recorded


def _assert_ended_interrupted(payload, rc):
    """Exit 1, with `interrupted` on stdout, in run.json and as the one run_end."""
    assert rc == 1
    assert payload["status"] == "interrupted"
    run_dir = Path(payload["run_dir"])
    assert json.loads((run_dir / "run.json").read_text())["status"] == "interrupted"
    events = [json.loads(line) for line in Path(payload["transcript"]).read_text().splitlines()]
    assert [e["event"] for e in events].count("run_end") == 1
    assert events[-1]["event"] == "run_end" and events[-1]["status"] == "interrupted"
    return events


def _assert_interrupted(payload, rc):
    events = _assert_ended_interrupted(payload, rc)
    assert Path(payload["worktree"]).is_dir()                 # the worktree is preserved
    return events


def _branches(repo, name):
    listed = subprocess.run(["git", "-C", str(repo), "branch", "--list", name,
                             "--format=%(refname:short)"], capture_output=True, text=True)
    assert listed.returncode == 0
    return listed.stdout.split()


def _assert_rolled_back(payload, repo):
    """The run's own worktree and branch are gone."""
    assert not Path(payload["worktree"]).exists()
    assert _branches(repo, payload["branch"]) == []


def _assert_setup_failure(payload, rc, repo):
    """The sandbox never started: `sandbox_error`, and the run's own worktree
    and branch are rolled back."""
    assert rc == 1
    assert (payload["status"], payload["final_message"]) == ("sandbox_error", "boom at start")
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "sandbox_error"
    _assert_rolled_back(payload, repo)


def _assert_handlers_restored(sentinel, seen=()):
    """The handlers from before main() are back. `seen` is what they received:
    nothing from main() itself, the consumed signal after run_once()."""
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
    assert sentinel.seen == list(seen)


def _docker_fakes(m, monkeypatch, *, on_start=None, on_stop=None, on_watchdog_start=None):
    """A fake DockerSandbox whose instances and finalize calls are recorded."""
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))
    made, finalized = [], []

    def finalize(self):
        finalized.append(self)
        return RunArtifacts(export_status="ok")

    Base = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)

    class Tracked(Base):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            made.append(self)
            if on_watchdog_start is not None:
                self.watchdog.start = on_watchdog_start

        def start(self, *args, **kwargs):
            if on_start is not None:
                on_start()

        def stop(self):
            super().stop()
            if on_stop is not None:
                on_stop()

    monkeypatch.setattr(m, "DockerSandbox", Tracked)
    return made, finalized


# ---- before a slug exists -------------------------------------------------

@pytest.mark.parametrize("name,code", BOTH)
def test_signal_before_a_slug_exits_128_plus_n_and_creates_nothing(
        tmp_path, monkeypatch, capsys, sentinel, name, code):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "preflight_repo", _signal_once(name))
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(_host_argv(repo, "--result-file", str(result)))
    assert rc == code
    assert capsys.readouterr().out == ""
    assert not (repo / ".worktrees").exists()
    assert not (tmp_path / "runs").exists()
    assert json.loads(result.read_text()) == {"exit_code": code, "stdout": ""}
    _assert_handlers_restored(sentinel)


def test_sigterm_stops_an_in_flight_preflight_child(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    waited = []

    class SignalDuringWait(subprocess.Popen):
        def wait(self, timeout=None):
            if self.args[:1] == ["sleep"] and not waited:
                waited.append(self)
                signal.raise_signal(signal.SIGTERM)
            return super().wait(timeout=timeout)

    monkeypatch.setattr(procs.subprocess, "Popen", SignalDuringWait)
    # A stand-in for `docker pull`: a long child started through the one
    # function every docker call uses.
    monkeypatch.setattr(m, "resolve_image",
                        lambda *a, **k: procs.run_capped(["sleep", "30"], timeout=30))
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    assert rc == 143
    assert capsys.readouterr().out == ""
    assert waited[0].wait(timeout=5) == -signal.SIGKILL       # the child was stopped
    assert not (repo / ".worktrees").exists()
    assert not (tmp_path / "runs").exists()
    _assert_handlers_restored(sentinel)


def test_sigterm_on_resume_before_a_slug_creates_nothing(tmp_path, monkeypatch, capsys, sentinel):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    monkeypatch.setattr(m, "commit_exists", _signal_then(m.commit_exists))
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    assert rc == 143
    assert capsys.readouterr().out == ""
    assert len(list((tmp_path / "runs").iterdir())) == 1
    assert "resumed_by" not in json.loads((Path(first["run_dir"]) / "run.json").read_text())
    _assert_handlers_restored(sentinel)


def test_sigterm_inside_a_branch_from_snapshot_leaves_the_snapshot_whole(
        tmp_path, monkeypatch, capsys, sentinel):
    import dirtywork.workspace as workspace
    m = _install_host_harness(monkeypatch, tmp_path, [
        tool_call_body("write_file", {"path": "new.txt", "content": "x\n"}), text_body()])
    repo = _host_repo(tmp_path)
    assert no_escape(m.main)(_host_argv(repo)) == 0
    first = json.loads(capsys.readouterr().out)

    def git(*args):
        return subprocess.run(["git", "-C", first["worktree"], *args],
                              capture_output=True, text=True).stdout

    head_before = git("rev-parse", "HEAD")
    assert "new.txt" in git("status", "--porcelain")            # the source worktree is dirty
    # the signal lands after the branch has moved and before its index is refreshed
    monkeypatch.setattr(workspace, "host_read_tree", _signal_then(workspace.host_read_tree))
    rc = no_escape(m.main)(_host_argv(repo, "--branch-from", "@" + Path(first["run_dir"]).name))
    assert rc == 143
    assert capsys.readouterr().out == ""
    assert git("rev-parse", "HEAD") != head_before              # the snapshot commit is there
    assert git("status", "--porcelain") == ""                   # and its index was refreshed: whole
    assert len(list((tmp_path / "runs").iterdir())) == 1        # no second run was created
    _assert_handlers_restored(sentinel)


def test_signal_while_an_exit_2_result_file_is_written_does_not_disturb_it(
        tmp_path, monkeypatch, capsys, sentinel):
    # red without cancel.hold() in the preflight-failure clause
    import dirtywork.__main__ as m
    monkeypatch.setattr(m, "write_json_atomic", _signal_then(m.write_json_atomic))
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(["run", "--repo", str(tmp_path / "nope"), "--result-file", str(result), "t"])
    assert rc == 2
    assert capsys.readouterr().out == ""
    assert json.loads(result.read_text()) == {"exit_code": 2, "stdout": ""}
    _assert_handlers_restored(sentinel)


# ---- a slug exists, run.json does not: deferred ---------------------------

@pytest.mark.parametrize("name", ["SIGTERM", "SIGHUP"])
@pytest.mark.parametrize("step", ["create_worktree", "worktree_base_commit", "create_run_dir"])
def test_signal_between_slug_and_run_json_is_deferred_then_interrupted(
        tmp_path, monkeypatch, capsys, sentinel, step, name):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, step, _signal_then(getattr(m, step), name))
    info = tmp_path / "run-info.json"
    rc = no_escape(m.main)(_host_argv(repo, "--run-info-file", str(info)))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["final_message"] == f"cancelled by {name}"
    assert payload["turns"] is None
    assert _ScriptedClient.instances[-1].calls == 0            # no model turn happened
    assert json.loads(info.read_text())["slug"] == Path(payload["run_dir"]).name
    _assert_handlers_restored(sentinel)


def test_sigterm_on_resume_before_run_json_is_deferred_then_interrupted(
        tmp_path, monkeypatch, capsys, sentinel):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    monkeypatch.setattr(m, "create_run_dir", _signal_then(m.create_run_dir))
    rc = no_escape(m.main)(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    assert payload["worktree"] == first["worktree"]
    prior = json.loads((Path(first["run_dir"]) / "run.json").read_text())
    assert prior["resumed_by"] == Path(payload["run_dir"]).name
    _assert_handlers_restored(sentinel)


def test_held_signal_and_a_run_dir_failure_exit_2_with_nothing_left(
        tmp_path, monkeypatch, capsys, sentinel):
    # No run directory means no run.json, so there is nothing to mark
    # `interrupted`: exit 2, worktree removed.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "make_slug", lambda task, now: "fixed-slug")
    (tmp_path / "runs" / "fixed-slug").mkdir(parents=True)
    monkeypatch.setattr(m, "create_worktree", _signal_then(m.create_worktree))
    rc = no_escape(m.main)(_host_argv(repo))
    assert rc == 2
    assert capsys.readouterr().out == ""
    assert not (repo / ".worktrees" / "dw-fixed-slug").exists()
    assert list((tmp_path / "runs" / "fixed-slug").iterdir()) == []
    _assert_handlers_restored(sentinel)
