"""Shared review state transitions for the command line and local dashboard."""
from __future__ import annotations

import math
import os
import stat
import json
from pathlib import Path

from .osfs import open_nofollow
from .resume import pid_alive, usable_pid
from datetime import datetime, timezone


def transcript_end(run_dir):
    """(the last run_end record or None, the time of the last record or None). Only complete
    records count; a partial final write is not evidence. Raises OSError when there is a
    transcript that cannot be read."""
    end = last = None
    try:
        fd = open_nofollow(Path(run_dir) / "transcript.jsonl",
                           os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            os.close(fd)
            raise OSError("transcript.jsonl is not a regular file")
        with os.fdopen(fd, "rb") as source:
            while True:
                line = source.readline(1_048_577)
                if not line:
                    break
                if len(line) > 1_048_576:
                    while line and not line.endswith(b"\n"):
                        line = source.readline(1_048_577)
                    continue
                if not line.endswith(b"\n"):
                    break
                try:
                    event = json.loads(line)
                except (ValueError, UnicodeError, RecursionError):
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("event") == "run_end":
                    end = event
                try:
                    review_timestamp(event.get("ts"))
                except ValueError:
                    continue
                last = event["ts"]
    except FileNotFoundError:
        pass
    return end, last


def _terminal_event(run_dir):
    """The recorded end; None also when the transcript cannot be read, so that a list goes on."""
    try:
        return transcript_end(run_dir)[0]
    except OSError:
        return None


# The ends of a run whose `final_message` is what the worker said.
_WORKER_ENDS = ("completed", "verify_failed", "unchanged", "export_failed")


def worker_words(fields: dict) -> tuple[str | None, str | None]:
    """(what the worker said last, dirtywork's reason for a run that failed), from the JSON or the
    record of a run. `final_message` holds one or the other, by the way the run ended."""
    def text(key):
        value = fields.get(key)
        return value if isinstance(value, str) and value else None

    status, final = fields.get("status"), text("final_message")
    limit = text("watchdog_violation")
    # A limit found after the worker had finished turns `completed` into a failure (final_status)
    # and keeps its message. A limit that ended the run is itself the final message.
    turned = status in ("budget_exceeded", "sandbox_error") and limit is not None and final != limit
    if status in _WORKER_ENDS or turned:
        said, reason = final, limit if turned else None
    else:
        said, reason = None, final
    if status == "export_failed":
        export = text("export_status")
        reason = export if export and export.startswith("export_failed") else text("finalize_error")
    return said or text("last_assistant_text"), reason


def final_status(status, extra) -> str:
    """Spec: an export failure must be visible in the final status even
    though it is not one of Runner's own terminal states. `finalize_error`
    (Runner.finish() catching an exception out of `finalize()`) and an
    export_status the sandbox itself reported as failed both mean the
    worker's changes never safely reached the host — either way the run did
    not deliver what its own status claims. However, export_failed should
    only replace 'completed'; other statuses (budget_exceeded, timeout, etc.)
    are the actual cause of the run ending and should be preserved.

    A `watchdog_violation` (Fix item 1: a disk-floor or fail-closed kill
    that fired after the model's last tool call, with no bash call left to
    surface it via BudgetExceeded) is checked before export_status and
    takes precedence over it — the budget breach is the actual cause of the
    run ending, same as a BudgetExceeded raised mid-run already is; an
    export failure downstream of that kill is a secondary symptom. Same
    only-replaces-'completed' rule applies.

    D1: `watchdog_violation_kind` (RunArtifacts.watchdog_violation_kind,
    threaded through by DockerSandbox.finalize()) picks which status the
    violation maps to -- "sandbox_error" for a watchdog-thread sample()
    failure (spec §6's second-failure case), "budget_exceeded" (the
    default kind, "budget") for every other watchdog kill."""
    if extra.get("finalize_error"):
        # Only replace completed with export_failed; keep other statuses as-is
        if status == "completed":
            return "export_failed"
        # For non-completed statuses, keep the original status
        return status
    if extra.get("watchdog_violation"):
        if status == "completed":
            mapped = "sandbox_error" if extra.get("watchdog_violation_kind") == "sandbox_error" else "budget_exceeded"
            return mapped
        return status
    export_status = extra.get("export_status", "")
    if isinstance(export_status, str) and export_status.startswith("export_failed"):
        # Only replace completed with export_failed; keep other statuses as-is
        if status == "completed":
            return "export_failed"
        # For non-completed statuses, keep the original status
        return status
    return status


def process_state(data):
    """"running", "inactive" (gone) or "unconfirmed" (no usable process id) for the run's host process."""
    pid = data.get("host_pid")
    if not usable_pid(pid):
        return "unconfirmed"
    return "running" if pid_alive(pid) else "inactive"


def effective_run_status(data, end=None, *, run_dir=None):
    """Return display status and activity without modifying stored metadata."""
    status = data.get("status")
    status = status if isinstance(status, str) and status else "unknown"
    if status in ("running", "unknown"):
        # Only a run that still looks open needs the transcript's terminal
        # record. An ended status never consults it, so `runs list` does not
        # read every transcript in the store.
        if end is None and run_dir is not None:
            end = _terminal_event(run_dir)
        if end:
            terminal_status = end.get("status")
            status = (final_status(terminal_status, end) if isinstance(terminal_status, str)
                      and terminal_status and terminal_status != "running" else "ended")
    if status == "running":
        activity = process_state(data)
    else:
        activity = "unknown" if status == "unknown" else "ended"
    return status, activity


def closed_status(data, end=None, *, run_dir=None) -> str:
    """What a run recorded as running becomes when its process is gone: the status its recorded
    end stands for, else `interrupted`. The one rule for `runs end` and `runs export`."""
    status, _ = effective_run_status(data, end, run_dir=run_dir)
    return "interrupted" if status in ("running", "ended") else status


def review_eligible(status, activity_state):
    return activity_state in ("ended", "inactive") and status != "unknown"


def review_timestamp(value):
    if not isinstance(value, str):
        raise ValueError("review start must be a timestamp")
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return result if result.tzinfo else result.replace(tzinfo=timezone.utc)


def _require_no_verdict(data):
    if data.get("verdict"):
        raise ValueError("Run already has a verdict.")


def require_reviewable(data, *, end=None, run_dir=None):
    """Refuse a run that review cannot act on: superseded by a resume, or still
    active or of unknown state. start_review and record_verdict both begin
    here; the dashboard calls it before its retry shortcut."""
    if data.get("resumed_by"):
        raise ValueError("Run is superseded by a resumed run.")
    status, activity = effective_run_status(data, end, run_dir=run_dir)
    if not review_eligible(status, activity):
        raise ValueError("Wait for the worker to finish before starting review.")


def start_review(data, now, *, run_dir=None, end=None):
    require_reviewable(data, end=end, run_dir=run_dir)
    _require_no_verdict(data)
    if data.get("review_started_at") is not None:
        if review_timestamp(data["review_started_at"]) > now:
            raise ValueError("Review start is in the future.")
        return dict(data)
    return {**data, "review_started_at": now.isoformat()}


class NotRunning(ValueError):
    """The record does not say running."""


class StillRunning(ValueError):
    """The run's process is alive."""


def end_dead_run(data, *, run_dir):
    """Close a run that is recorded as running although its process is gone. Changes the status, the
    end time and a missing export status, nothing else."""
    if data.get("status") != "running":
        raise NotRunning(f"it is not recorded as running (status: {data.get('status') or 'none'})")
    state = process_state(data)
    if state == "running":
        raise StillRunning(f"process {data['host_pid']} is alive. If that is not dirtywork, another program "
                           f"may have taken over the number")
    if state == "unconfirmed":
        raise ValueError("no usable process id is recorded, so dirtywork cannot tell whether it still works")
    try:
        end, last = transcript_end(run_dir)
    except OSError as e:
        raise ValueError(f"its transcript cannot be read, so dirtywork cannot tell how it ended: {e}")
    data = {**data, "status": closed_status(data, end)}
    if last:
        data["ended"] = last
    if end and data.get("export_status") is None and isinstance(end.get("export_status"), str):
        data["export_status"] = end["export_status"]
    return data


VERDICTS = ("accept", "reject", "cleanup")


def record_verdict(data, verdict, note, review_seconds, now, *, run_dir=None, end=None):
    """Record a verdict. The ONE place the verdict rules live (issue #211): the
    run must be reviewable, must not already have a verdict, and needs a
    started review timer or an explicit valid duration, for every verdict,
    `cleanup` included. The verdict itself must be one of VERDICTS, whatever
    the caller allows. `runs verdict` and the dashboard both call this."""
    if verdict not in VERDICTS:
        raise ValueError("Verdict must be one of accept, reject or cleanup.")
    require_reviewable(data, end=end, run_dir=run_dir)
    _require_no_verdict(data)
    data = dict(data)
    if review_seconds is not None:
        try:
            valid = not isinstance(review_seconds, bool) and review_seconds >= 0 and math.isfinite(review_seconds)
        except (TypeError, OverflowError):
            valid = False
        if not valid:
            raise ValueError("Review seconds must be a finite, non-negative number.")
        source = "manual"
    elif data.get("review_started_at") is not None:
        review_seconds = (now - review_timestamp(data["review_started_at"])).total_seconds()
        if review_seconds < 0:
            raise ValueError("Review start is in the future; supply --review-seconds to override.")
        source = "timer"
    else:
        raise ValueError("Start review before recording a verdict, or supply an explicit review duration.")
    data.update(verdict=verdict, note=data.get("note") if note is None else note,
                verdict_at=now.isoformat(),
                review_seconds=review_seconds, review_seconds_source=source,
                time_to_verdict_s=None)
    try:
        ended = review_timestamp(data.get("ended"))
        data["time_to_verdict_s"] = (now - ended).total_seconds()
    except ValueError:
        pass
    return data


MAX_NOTE_CHARS = 2000


def checked_note(note):
    """The one note-length rule: `runs note` and the dashboard's review notes."""
    if not isinstance(note, str) or len(note) > MAX_NOTE_CHARS:
        raise ValueError(f"Review notes must be at most {MAX_NOTE_CHARS:,} characters.")
    return note


def record_note(data, note):
    """A note on its own (issue #211): no review timer, no eligibility rule,
    allowed on running and on superseded or resumed runs; refused once a
    verdict exists. A second note replaces the first."""
    _require_no_verdict(data)
    return {**data, "note": checked_note(note)}
