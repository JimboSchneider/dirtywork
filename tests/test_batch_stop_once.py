"""One SIGTERM for each run that has started, however often the loop asks and however it is
left (issue #110)."""
from __future__ import annotations

import os
import signal
import subprocess
import sys
from collections import deque

import pytest

from dirtywork import batch, batch_plan, cancel, launch

from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)


class _Process:
    """A run that goes on: it counts the signals that it is sent."""
    terminated = 0

    def poll(self):
        return None

    def terminate(self):
        self.terminated += 1


def test_one_signal_over_several_turns_of_the_loop(tmp_path, capsys):
    processes = [_Process(), _Process()]
    running = {n: (launch.Launch(p, tmp_path), 0.0) for n, p in enumerate(processes, 1)}
    waiting, stopped = deque(["a brief"]), set()
    for _ in range(3):
        batch._stop(waiting, running, stopped)
    assert [p.terminated for p in processes] == [1, 1]
    assert not waiting and stopped == {1, 2}
    assert capsys.readouterr().err.count("stopping:") == 1


def _interrupt():
    signal.raise_signal(signal.SIGINT)


def _sleeper(interrupt_on_terminate: bool):
    """A real process as a run; it may bring a Ctrl-C with the signal that it is sent."""
    process = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
    if interrupt_on_terminate:
        terminate = process.terminate
        process.terminate = lambda: (_interrupt(), terminate())
    return process


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
@pytest.mark.parametrize("moment", ["a run starts", "the runs are told"])
def test_no_ctrl_c_leaves_a_started_run_untold(tmp_path, monkeypatch, ctrl_c, moment):     # noqa: F811
    processes = []

    def start(argv, folder):
        first = not processes
        processes.append(_sleeper(first and moment == "the runs are told"))
        if moment == "a run starts":
            _interrupt()
            _interrupt()
        elif not first:
            _interrupt()                 # counted: the loop tells the runs next
        return launch.Launch(processes[-1], folder)

    monkeypatch.setattr(launch, "start", start)
    jobs = [batch_plan.Job(n, "t", "m", ["run"]) for n in (1, 2)]
    plan = batch_plan.Plan("links", tmp_path, tmp_path, jobs, [])
    try:
        with cancel.signals_cancel_run():
            cancel.hold_interrupts()
            cancel.release_second_interrupt()
            with pytest.raises(cancel.RunCancelled):
                batch._work(plan, 2)
        codes = [p.wait(timeout=10) for p in processes]
    finally:
        for process in processes:
            process.kill()
            process.wait()
    assert codes == [-signal.SIGTERM] * (1 if moment == "a run starts" else 2)
