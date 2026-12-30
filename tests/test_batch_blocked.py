"""Ctrl-C twice, and output that nobody reads: the batch ends, and every run that it started is
told to stop (issue #110)."""
from __future__ import annotations

import os
import signal
import subprocess
import time

import pytest

from .batch_helpers import WAIT, batch      # noqa: F401  (a fixture)
from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)

pytestmark = [pytest.mark.skipif(os.name == "nt", reason="POSIX signals and pipes"),
              pytest.mark.usefixtures("ctrl_c")]


@pytest.fixture
def pipe():
    read, write = os.pipe()
    yield write
    os.close(read)
    os.close(write)


def _fill(write):
    """Fill the pipe, so that the next write to it blocks."""
    os.set_blocking(write, False)
    for size in (4096, 1):
        with pytest.raises(BlockingIOError):
            while True:
                os.write(write, b"x" * size)
    os.set_blocking(write, True)


def _interrupt_until_it_ends(batch, every=1.0, sent=0) -> int:
    """Ctrl-C every `every` seconds: one is counted, and the next must end the command. `sent`
    says how many it got before. Returns its exit code."""
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        batch.process.send_signal(signal.SIGINT)
        sent += 1
        try:
            code = batch.process.wait(timeout=every)
        except subprocess.TimeoutExpired:
            continue
        # A third can meet Python on its way out, when the handlers of the command are gone. The
        # process then ends by the signal itself, and a shell says 130 for that as well.
        return 130 if code == -signal.SIGINT and sent > 2 else code
    pytest.fail("the batch did not end: " + batch.stderr())


def _two_at_work(batch, **streams):
    batch.start([WAIT, WAIT], "--jobs", "2", **streams)
    batch.until(lambda: len(batch.workers()) == 2)


def _all_interrupted(batch):
    batch.until(lambda: [r["status"] for r in batch.records()] == ["interrupted"] * 2)


def test_the_report_goes_to_a_pipe_that_is_full(batch, pipe):     # noqa: F811
    _fill(pipe)
    batch.start(["a"], stdout=pipe)
    batch.until((batch.folder / "report.json").exists)
    assert _interrupt_until_it_ends(batch) == 130, batch.stderr()
    assert "dirtywork runs list --batch links" in batch.stderr()


def test_the_progress_goes_to_a_pipe_that_is_full(batch, pipe):     # noqa: F811
    batch.start([WAIT, "b"], "--jobs", "1", stderr=pipe)
    batch.until(batch.workers)
    _fill(pipe)
    batch.release()
    assert _interrupt_until_it_ends(batch) == 130
    assert not (batch.folder / "report.json").exists()


def test_the_runs_are_told_before_a_reader_who_is_not_there(batch, pipe):     # noqa: F811
    _two_at_work(batch, stderr=pipe)
    _fill(pipe)
    batch.process.send_signal(signal.SIGINT)
    _all_interrupted(batch)
    assert _interrupt_until_it_ends(batch, sent=1) == 130


@pytest.mark.parametrize("blocked", [False, True], ids=["read", "blocked"])
def test_two_quick_ctrl_c_leave_no_run_at_work(batch, pipe, blocked):     # noqa: F811
    _two_at_work(batch, **({"stderr": pipe} if blocked else {}))
    if blocked:
        _fill(pipe)
    batch.process.send_signal(signal.SIGINT)
    time.sleep(0.01)
    # Two that are close can arrive as one, so Ctrl-C goes on until the end; a further one
    # must not disturb the stopping.
    assert _interrupt_until_it_ends(batch, 0.01, sent=1) == 130, batch.stderr()
    _all_interrupted(batch)
