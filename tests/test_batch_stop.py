"""Stopping a batch: one Ctrl-C or signal, a second Ctrl-C, a killed batch (issue #110)."""
from __future__ import annotations

import os
import signal

import pytest

from .batch_helpers import WAIT, SHELL, batch, hold_git      # noqa: F401  (a fixture)
from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)

pytestmark = [pytest.mark.skipif(os.name == "nt", reason="POSIX signals"),
              pytest.mark.usefixtures("ctrl_c")]


def _group_interrupt(batch):
    """As a terminal's Ctrl-C does it: to the whole group of the batch."""
    os.killpg(batch.process.pid, signal.SIGINT)


@pytest.mark.parametrize("send", [
    _group_interrupt, lambda b: b.process.send_signal(signal.SIGTERM),
    lambda b: b.process.send_signal(signal.SIGHUP)], ids=["SIGINT", "SIGTERM", "SIGHUP"])
def test_one_signal_stops_the_runs_and_still_reports(batch, send):     # noqa: F811
    batch.start([WAIT, WAIT, "c"], "--jobs", "2")
    batch.until(lambda: len(batch.workers()) == 2)
    send(batch)
    code, report, err = batch.wait()
    assert code == 1, err
    assert [run["status"] for run in report["runs"]] == ["interrupted", "interrupted",
                                                         "not_started"]
    assert report["runs"][2]["slug"] is None and report["runs"][2]["exit_code"] is None
    assert err.count("stopping:") == 1


def test_a_run_still_in_its_checks_was_not_started(batch):     # noqa: F811
    batch.server.free = 2                # the batch's own check asks for the model list twice
    batch.listed.clear()                 # and the run's check is held at its first
    batch.start(["a", "b"], "--jobs", "1")
    batch.until(lambda: len(batch.gets) > 2)
    assert "brief 1 started" in batch.stderr()
    batch.process.send_signal(signal.SIGTERM)
    code, report, err = batch.wait()
    assert [run["status"] for run in report["runs"]] == ["not_started"] * 2, err
    assert (code, report["runs"][0]["error"]) == (1, None)


@pytest.mark.parametrize("signum,exit_code", [(signal.SIGINT, 130), (signal.SIGTERM, 143)])
def test_a_signal_during_the_checks_ends_the_command(batch, signum, exit_code):     # noqa: F811
    batch.listed.clear()
    batch.start(["a"])
    batch.until(lambda: batch.gets)
    batch.process.send_signal(signum)
    code, report, err = batch.wait()
    assert (code, report) == (exit_code, None), err
    assert not batch.folder.exists()


@pytest.mark.parametrize("words,first,error,files", [
    ("worktree add", "interrupted", "cancelled by SIGTERM", []),
    ("--stat", "completed", None, ["new.txt"]),
], ids=["set up", "export"])
def test_a_run_stopped_at_a_moment_that_git_holds(batch, words, first, error,     # noqa: F811
                                                 files):
    held = hold_git(batch, words)
    batch.start([SHELL + "echo x > new.txt", "b"], "--jobs", "1")
    batch.until(held.reached)
    batch.process.send_signal(signal.SIGTERM)
    batch.until(lambda: "stopping:" in batch.stderr())
    held.release()
    code, report, err = batch.wait()
    one, two = report["runs"]
    assert (code, one["status"], two["status"]) == (1, first, "not_started"), err
    assert (one["error"], one["files_changed"] or []) == (error, files)


def test_a_second_ctrl_c_ends_the_command_without_a_report(batch):     # noqa: F811
    held = hold_git(batch, "--stat")     # the stopped run cannot end before the test lets it
    batch.start([WAIT, "b"], "--jobs", "1")
    batch.until(batch.workers)
    batch.process.send_signal(signal.SIGINT)
    batch.until(held.reached)
    batch.process.send_signal(signal.SIGINT)
    code, report, err = batch.wait()
    assert (code, report) == (130, None), err
    assert "dirtywork runs list --batch links" in err
    held.release()
    batch.until(lambda: batch.records()[0]["status"] == "interrupted")


def test_the_runs_of_a_killed_batch_end_by_themselves(batch):     # noqa: F811
    batch.start([WAIT, "b"], "--jobs", "1")
    batch.until(batch.workers)
    batch.process.kill()
    batch.process.wait()
    batch.release()
    batch.until(lambda: batch.records()[0]["status"] == "completed")
    assert [record["batch"] for record in batch.records()] == ["links"]
