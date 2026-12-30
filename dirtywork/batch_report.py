"""The report of a batch (issue #110): a short entry for every brief, in their order. The full
result of a run stays in its result file."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from . import launch, review
from .batch_plan import Job, Plan
from .rundir import write_json_atomic
from .termtext import safe_json, tell

REPORT_FILE = "report.json"
MAX_TASK_CHARS = 100
MAX_MESSAGE_CHARS = 500


def without_run(status: str, error: str | None = None) -> launch.Outcome:
    """Where a brief stands that never had a process: not_started or failed_to_start."""
    return launch.Outcome(status, None, None, {}, error)


def build(plan: Plan, ended: dict[int, launch.Outcome]) -> dict:
    """`ended` by brief number; a brief without one was never started."""
    runs = [_entry(plan, job, ended.get(job.number, without_run("not_started"))) for job in plan.jobs]
    return {"schema_version": 1, "batch": plan.name, "repo": str(plan.repo),
            "batch_dir": str(plan.folder),
            "counts": dict(Counter(run["status"] for run in runs)), "runs": runs}


def emit(report: dict, folder: Path, out) -> None:
    """To report.json, then to `out` as one JSON object."""
    try:
        write_json_atomic(folder / REPORT_FILE, report)
    except OSError as e:
        tell(f"warning: cannot write {folder / REPORT_FILE}: {e}")
    print(safe_json(json.dumps(report)), file=out, flush=True)


def _entry(plan: Plan, job: Job, ended: launch.Outcome) -> dict:
    fields = ended.fields
    message = review.worker_words(fields)[0]
    verify = fields.get("verify")
    result_file = plan.job_folder(job.number) / launch.RESULT_FILE
    return {
        "brief": job.number,
        "task": job.task.strip().split("\n", 1)[0].rstrip()[:MAX_TASK_CHARS],
        "model": job.model,
        "status": ended.status,
        "exit_code": ended.exit_code,
        "slug": ended.run_dir.name if ended.run_dir else None,
        "branch": fields.get("branch"),
        "worktree": fields.get("worktree"),
        "base_commit": fields.get("base_commit"),
        "files_changed": fields.get("files_changed"),
        "verify_passed": verify.get("passed") if isinstance(verify, dict) else None,
        "turns": fields.get("turns"),
        "message": message[:MAX_MESSAGE_CHARS] if message else None,
        "error": ended.error,
        "result_file": str(result_file) if result_file.exists() else None,
    }
