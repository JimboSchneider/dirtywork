"""`dirtywork batch` (issue #110): several briefs at once, one report. batch_plan checks,
this module keeps the runs going, batch_report says how they ended."""
from __future__ import annotations

import argparse
import dataclasses
import os
import select
import shutil
import sys
import time
from collections import deque

from . import batch_report, cancel, launch, rundir, workspace
from .batch_plan import TASK_FILE, Job, Plan, Refused, prepare
from .termtext import safe_line, tell

POLL_SECONDS = 0.1


def dispatch(args) -> int:
    """Called inside signals_cancel_run(), so the gate starts held."""
    from . import __main__ as cli     # lazy: __main__ imports this module
    if os.name == "nt":
        cli._err(f"dirtywork batch does not run on Windows. {cli.USE_WSL2}")
        return 2
    try:
        cancel.release()        # until the runs start, a signal ends the command
        plan = prepare(args)
        _set_up(plan)
    except Refused as e:
        cancel.hold()
        for problem in e.problems:
            cli._err(problem)
        return 2
    try:
        # From here a second Ctrl-C raises, also out of a write to a pipe that nobody reads.
        cancel.release_second_interrupt()
        report = batch_report.build(plan, _work(plan, args.jobs))
        batch_report.emit(report, plan.folder, cli._TolerantStream(sys.stdout))   # it may be gone
    except cancel.RunCancelled as e:
        _give_up(plan.name)
        return e.exit_code
    return 0 if all(run["status"] == "completed" for run in report["runs"]) else 1


def _give_up(name: str) -> None:
    """End without waiting for a reader: what is not sent yet is dropped, for Python would flush
    it again at exit, and the last line is said only if stderr takes it at once."""
    try:
        heard = bool(select.select([], [2], [], 0)[1])
    except (OSError, ValueError):
        heard = False
    if heard:
        tell(f"stopped by the second Ctrl-C; the runs that started still end by themselves: "
             f"dirtywork runs list --batch {name}")
    null = os.open(os.devnull, os.O_WRONLY)
    for fd in (1,) if heard else (1, 2):
        os.dup2(null, fd)
    os.close(null)


def _set_up(plan: Plan) -> None:
    """The batch folder with the task files, and what the runs must not race for. On return a
    signal no longer raises; on any failure the folder is gone."""
    from . import __main__ as cli
    # Held until the try below, which removes the folder: a signal that raised between the
    # mkdir and there would leave it, and the name would be used up.
    cancel.hold()
    cancel.hold_interrupts()
    try:
        folder = rundir.create_batch_dir(plan.name)
    except rundir.RunDirError as e:
        raise Refused(safe_line(str(e)))
    try:
        with cancel.first_interrupt_raises():
            cancel.release()
            for job in plan.jobs:
                _write_task(plan, job)
            for ref in plan.snapshots:
                cli._resolve_branch_from(argparse.Namespace(branch_from=ref))
            workspace.ensure_worktrees_excluded(plan.repo)
            cancel.hold()
    except BaseException as e:
        cancel.hold()      # Ctrl-C is held again too: half a folder must not stay
        shutil.rmtree(folder, ignore_errors=True)
        if isinstance(e, cli.PreflightFailure):
            raise Refused(str(e))
        if isinstance(e, (workspace.WorkspaceError, OSError)):
            raise Refused(safe_line(str(e)))
        raise


def _write_task(plan: Plan, job: Job) -> None:
    folder = plan.job_folder(job.number)
    os.mkdir(folder, mode=0o700)
    fd = os.open(folder / TASK_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8", newline="") as file:
        file.write(job.task)


def _work(plan: Plan, limit: int) -> dict[int, launch.Outcome]:
    """Keep up to `limit` runs going until none is left. Returns how each started brief ended,
    by number."""
    waiting, running, ended, stopped = deque(plan.jobs), {}, {}, set()
    try:
        while waiting or running:
            _collect(running, ended, stopped)
            if cancel.stop_requested():
                _stop(waiting, running, stopped)
            while waiting and len(running) < limit and not cancel.stop_requested():
                _start(plan, waiting.popleft(), running, ended)
            if running:
                time.sleep(POLL_SECONDS)
    finally:
        _stop_runs(running)     # however the loop is left, no run works on untold
    return ended


def _start(plan: Plan, job: Job, running: dict, ended: dict) -> None:
    tell(f"brief {job.number} started")
    began = time.monotonic()
    try:
        # A run that has a process is in `running`, so that whoever leaves the loop stops it.
        with cancel.second_interrupt_held():
            running[job.number] = (launch.start(job.argv, plan.job_folder(job.number)), began)
    except OSError as e:
        failure = batch_report.without_run("failed_to_start", launch.cut(str(e)))
        _record(ended, job.number, failure, began)


def _collect(running: dict, ended: dict, stopped: set) -> None:
    """Take the runs that are over out of `running`."""
    for number, (run, began) in list(running.items()):
        if run.running():
            continue
        del running[number]
        _record(ended, number, _ended(run.outcome(), number in stopped), began)


def _record(ended: dict, number: int, how: launch.Outcome, began: float) -> None:
    ended[number] = how
    tell(f"brief {number} {how.status} ({time.monotonic() - began:.0f} s)")


def _stop(waiting: deque, running: dict, stopped: set) -> None:
    """Start nothing more, tell each working run once, and then say so."""
    news = bool(waiting or set(running) - stopped)
    waiting.clear()
    _stop_runs(running)
    stopped.update(running)
    if news:
        tell("stopping: no new brief starts, and the working runs are asked to stop "
             "(a second Ctrl-C ends this command without a report)")


def _stop_runs(running: dict) -> None:
    """One SIGTERM to each run. No Ctrl-C cuts this short."""
    with cancel.second_interrupt_held():
        for run, _ in running.values():
            run.stop()          # which signals a run only once


def _ended(outcome: launch.Outcome, stopped: bool) -> launch.Outcome:
    status, error = outcome.status, outcome.error
    if status is None:
        # Stopped in its checks it never began; exit 2 is a refusal of its own.
        if stopped and outcome.exit_code != 2:
            status, error = "not_started", None
        else:
            status = "failed_to_start"
    return dataclasses.replace(outcome, status=status, error=error)
