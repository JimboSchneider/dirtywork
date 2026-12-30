from __future__ import annotations

import os
import subprocess
import sys
import time
from types import SimpleNamespace

import pytest

from dirtywork import procs
from dirtywork.procs import Captured, MAX_CAPTURE_BYTES, run_capped, _kill_tree

from .test_cancel import sentinel  # noqa: F401  (fixture)


def test_run_capped_returns_output_and_returncode():
    result = run_capped(["bash", "-c", "echo hi; exit 3"], timeout=5)
    assert isinstance(result, Captured)
    assert result.returncode == 3
    assert result.output.strip() == b"hi"
    assert result.truncated is False
    assert result.timed_out is False


def test_run_capped_caps_output():
    result = run_capped(
        ["python3", "-c", "import sys; sys.stdout.write('A' * 2_000_000)"],
        timeout=10, cap=1024,
    )
    assert len(result.output) <= 1024
    assert result.truncated is True
    assert result.returncode == 0


def test_run_capped_timeout_kills_group():
    start = time.monotonic()
    result = run_capped(
        ["bash", "-c", "(sleep 2 && touch /tmp/dirtywork_procs_survived) & wait"],
        timeout=1,
    )
    assert result.timed_out is True
    assert result.returncode is None
    elapsed = time.monotonic() - start
    assert elapsed < 3.0


def test_run_capped_passes_stdin_bytes():
    result = run_capped(["cat"], timeout=5, stdin=b"from stdin\n")
    assert result.output == b"from stdin\n"


def test_run_capped_respects_cwd_and_env():
    result = run_capped(["bash", "-c", "pwd && echo $MY_VAR"], timeout=5,
                         cwd="/tmp", env={"MY_VAR": "hello", "PATH": "/usr/bin:/bin"})
    assert b"/tmp" in result.output
    assert b"hello" in result.output


def test_run_capped_stdin_is_devnull_by_default():
    result = run_capped(["bash", "-c", "read x; echo got:$x"], timeout=5)
    assert result.output.strip() == b"got:"
    assert result.timed_out is False


def test_run_capped_kills_the_child_when_the_wait_is_interrupted(monkeypatch):
    import signal
    spawned = []

    class InterruptedWait(subprocess.Popen):
        def wait(self, timeout=None):
            if not spawned:
                spawned.append(self)
                raise KeyboardInterrupt
            return super().wait(timeout=timeout)

    monkeypatch.setattr(procs.subprocess, "Popen", InterruptedWait)
    with pytest.raises(KeyboardInterrupt):
        run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL


def test_run_capped_kills_the_child_when_interrupted_before_the_wait(monkeypatch):
    # the interrupt lands between the spawn and the wait
    import signal
    import threading
    spawned = []
    fired = []
    real_start = threading.Thread.start

    class Recorded(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            spawned.append(self)

    def start(self):
        if not fired:
            fired.append(1)
            raise KeyboardInterrupt
        return real_start(self)

    monkeypatch.setattr(procs.subprocess, "Popen", Recorded)
    monkeypatch.setattr(procs.threading.Thread, "start", start)
    with pytest.raises(KeyboardInterrupt):
        run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL
    spawned[0].stdout.close()


def test_a_cancel_during_the_spawn_handoff_still_kills_the_child(monkeypatch, sentinel):
    # A real SIGTERM, sent by the forked child before it execs: it lands while
    # Popen waits for the exec, before run_capped holds the child.
    import signal
    from dirtywork import cancel
    parent = os.getpid()
    spawned = []

    def signal_the_parent_then_exec():
        os.kill(parent, signal.SIGTERM)
        time.sleep(0.2)

    class SignalledDuringSpawn(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            kwargs["preexec_fn"] = signal_the_parent_then_exec
            try:
                super().__init__(*args, **kwargs)
            finally:
                spawned.append(self)

    monkeypatch.setattr(procs.subprocess, "Popen", SignalledDuringSpawn)
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL
    spawned[0].stdout.close()
    assert sentinel.seen == []


def test_a_cancel_right_after_popen_returns_still_kills_the_child(monkeypatch, sentinel):
    import signal
    from dirtywork import cancel
    spawned = []

    class SignalledAfterSpawn(subprocess.Popen):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, **kwargs)
            spawned.append(self)
            signal.raise_signal(signal.SIGTERM)

    monkeypatch.setattr(procs.subprocess, "Popen", SignalledAfterSpawn)
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            run_capped(["sleep", "30"], timeout=30)
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL
    spawned[0].stdout.close()


def test_run_capped_leaves_the_gate_as_it_found_it(sentinel):
    import signal
    from dirtywork import cancel
    with cancel.signals_cancel_run():
        cancel.release()
        run_capped([sys.executable, "-c", "pass"], timeout=10)
        with pytest.raises(cancel.RunCancelled):        # still open: a cancel raises
            signal.raise_signal(signal.SIGTERM)
    with cancel.signals_cancel_run():
        cancel.hold()
        run_capped([sys.executable, "-c", "pass"], timeout=10)
        signal.raise_signal(signal.SIGTERM)             # still held: remembered, not raised
        with pytest.raises(cancel.RunCancelled):
            cancel.release()


def test_kill_tree_posix_uses_killpg(monkeypatch):
    seen = {}
    monkeypatch.setattr(procs, "_kill_group", lambda pid: seen.setdefault("pid", pid))
    _kill_tree(SimpleNamespace(pid=99), True)
    assert seen["pid"] == 99


def test_run_capped_epilogue_goes_only_through_kill_tree(monkeypatch):
    """_kill_group must be unreachable from run_capped itself -- only _kill_tree
    may decide how to kill."""
    def boom(pid):
        raise AssertionError("run_capped must not call _kill_group itself")
    monkeypatch.setattr(procs, "_kill_group", boom)
    seen = {}
    def fake_kill_tree(proc, kg):
        seen["called"] = True
    monkeypatch.setattr(procs, "_kill_tree", fake_kill_tree)
    r = procs.run_capped([sys.executable, "-c", "print('hi')"], timeout=20)
    assert r.output.strip() == b"hi" and r.returncode == 0
    assert seen == {"called": True}
