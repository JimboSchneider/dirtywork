# Leftovers on "Needs review" and "Running": plan

**Goal:** the first three changes of [the design](../specs/2026-12-31-needs-review-leftovers-design.md) in
one brief, the fourth in the docs. A second, small brief came out of the review: the events that prove
that a worker started stood in two places.

**Files:** `dirtywork/dashboard_data.py`, `dirtywork/dashboard_assets/app.js` (never started);
`dirtywork/resume.py`, `dirtywork/review.py`, `dirtywork/__main__.py` (is it still running);
`docs/transcript-schema.md` (the new field: a test asks for it); six test files.

**Steps**

- [x] Tests first: they fail on `main`, pass with the change, and each condition of the two rules is
      broken once to see that a test notices.
- [x] The first brief below, by dirtywork 0.16.0 with the local worker; compare every byte with the tested
      reference; full suite and dashboard tests on the Mac.
- [x] Review by three readers and a skeptic: one place for the list of events, two sentences in the docs.
- [x] The second brief below, in the same way.
- [x] Docs, by Claude: `docs/operating.md`, `dirtywork/contract/SKILL.md`,
      `dirtywork/contract/machine-contract.md`.
- [x] [Ledger](../bench/2026-12-31-needs-review-leftovers-ledger.md).

**What the review looks for:** real work that leaves the list; a live run that is taken for dead; a
second place that decides either question by itself.

## First brief: "leftovers"

``````text
Two corrections to how dirtywork reads its run records, each with its tests. First: the dashboard lists a run as "Needs review" although its worker never started (the container failed at its start), so there is nothing to review; such a run leaves the list, but only when its records prove it, and never when it is a resume. Second: a dead run counts as running for ever when the system gives its process number to another program; a run with a verdict is over, and a new field `host_start` in run.json tells the two processes apart. Keep the code DRY and SOLID: each rule stands in one place.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_data.py`, `dirtywork/resume.py`, `dirtywork/review.py`, `docs/transcript-schema.md`, `tests/dashboard_offloading.test.cjs`, `tests/test_dashboard_needs_review.py`, `tests/test_main.py`, `tests/test_resume.py`, `tests/test_review_status.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
12 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 55-57 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
from .resume import (ResumeError, build_resume_task, check_resumable, load_prior_run,
                     preflight_run_worktree, render_transcript_tail, resolve_run_dir)
from .textfile import MAX_TEXT_CHARS, check_text_length, read_task_file, read_text_file
`````

NEW:
`````text
from .resume import (ResumeError, build_resume_task, check_resumable, load_prior_run,
                     preflight_run_worktree, process_start, render_transcript_tail, resolve_run_dir)
from .textfile import MAX_TEXT_CHARS, check_text_length, read_task_file, read_text_file
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 585-586 at the base; the nearest definition above the change is `_write_run_json_start` (line 553). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
        "host_pid": os.getpid(),
        "started": datetime.now(timezone.utc).isoformat(),
`````

NEW:
`````text
        "host_pid": os.getpid(),
        "host_start": process_start(os.getpid()),
        "started": datetime.now(timezone.utc).isoformat(),
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 452-453 at the base; the nearest definition above the change is `renderReviewControls` (line 418). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 4 characters: `''];`.

OLD:
`````text
        unconfirmed: notReady('Wait for the worker to finish before starting review.'),
      }[run.activity_state] || ['Not open for review', 'No ending is recorded for this run.', ''];
`````

NEW:
`````text
        unconfirmed: notReady('Wait for the worker to finish before starting review.'),
        ended: ['Nothing to review', 'The worker never started.', ''],
      }[run.activity_state] || ['Not open for review', 'No ending is recorded for this run.', ''];
`````

## PAIR 4
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 295-298 at the base; the nearest definition above the change is `_timeline` (line 270). OLD has 4 lines, NEW has 17 lines.

OLD:
`````text
            "origin": "run start" if started else "first recorded event" if origin else None}


def _unjudged(run):
`````

NEW:
`````text
            "origin": "run start" if started else "first recorded event" if origin else None}


# The only statuses that a run can get when it fails before its worker started.
_FAILED_START = ("sandbox_error", "model_error", "interrupted")


def _never_started(metadata, transcript, status, warnings):
    """The records prove that the worker never started, so there is nothing to review. A missing or
    damaged record proves nothing. A resume does not count: it can be the only run on the list that
    leads to the work of the run it continued."""
    return bool(status in _FAILED_START and transcript["end"] and not metadata.get("resumed_from")
                and not (transcript["start"] or transcript["turns"] or transcript["tool_calls"])
                and not (warnings or transcript["warnings"]))


def _unjudged(run):
`````

## PAIR 5
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 529-531 at the base; the nearest definition above the change is `_detail` (line 485). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
        review_started = timestamp(metadata.get("review_started_at"))
        reviewing = bool(review_started and review_started <= now and verdict is None and not metadata.get("resumed_by"))
        run = {k: text(metadata.get(k)) for k in
`````

NEW:
`````text
        review_started = timestamp(metadata.get("review_started_at"))
        reviewable = not (metadata.get("resumed_by") or _never_started(metadata, transcript, status, warnings))
        reviewing = bool(review_started and review_started <= now and verdict is None and reviewable)
        run = {k: text(metadata.get(k)) for k in
`````

## PAIR 6
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 550-552 at the base; the nearest definition above the change is `_detail` (line 485). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
                    "review_in_progress": reviewing,
                    "review_eligible": review_eligible(status, activity_state) and not metadata.get("resumed_by"),
                    "review_elapsed_s": (now - review_started).total_seconds() if reviewing else None,
`````

NEW:
`````text
                    "review_in_progress": reviewing,
                    "review_eligible": review_eligible(status, activity_state) and reviewable,
                    "review_elapsed_s": (now - review_started).total_seconds() if reviewing else None,
`````

## PAIR 7
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 8-9 at the base. OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
import os
from pathlib import Path
`````

NEW:
`````text
import os
import subprocess
import sys
from pathlib import Path
`````

## PAIR 8
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 103-105 at the base; the nearest definition above the change is `_brought_no_work` (line 102). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    """True for a run that never started and is not running now: a live one is still in its setup."""
    if run.get("status") == "running" and pid_alive(run.get("host_pid")):
        return False
`````

NEW:
`````text
    """True for a run that never started and is not running now: a live one is still in its setup."""
    if run.get("status") == "running" and still_running(run):
        return False
`````

## PAIR 9
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 282-285 at the base; the nearest definition above the change is `pid_alive` (line 270). OLD has 4 lines, NEW has 32 lines.

OLD:
`````text
    return True


def _gerund(action: str) -> str:
`````

NEW:
`````text
    return True


def process_start(pid) -> str | None:
    """A text that tells this process from every other one that had or will have its number; None when
    the system does not say. Only for comparing: on Linux it counts from the boot, so that a changed
    clock (WSL2 after a sleep) changes nothing."""
    try:
        if sys.platform.startswith("linux"):
            boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="utf-8").strip()
            stat = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8", errors="replace")
            # The name, in brackets, can hold anything. The start is field 22, the 20th after it.
            return f"{boot} {stat.rpartition(')')[2].split()[19]}"
        shown = subprocess.run(["/bin/ps", "-o", "lstart=", "-p", str(pid)], capture_output=True, text=True,
                               timeout=5, env={"LC_ALL": "C", "TZ": "UTC"})
        return shown.stdout.strip() or None
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None


def still_running(run: dict, alive=pid_alive) -> bool:
    """Whether the process of a run that is recorded as running still works on it. A verdict is only
    taken when the work is over. A live process with the run's number is another one only when both
    starts are known and differ; else it counts as the run, because a live run must never look dead."""
    if run.get("verdict") or not alive(run.get("host_pid")):
        return False
    recorded = run.get("host_start")
    current = process_start(run["host_pid"]) if recorded else None
    return current is None or current == recorded


def _gerund(action: str) -> str:
`````

## PAIR 10
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 334-336 at the base; the nearest definition above the change is `preflight_run_worktree` (line 324). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    gerund = _gerund(action)
    if prior.get("status") == "running" and alive(prior.get("host_pid")):
        raise ResumeError(f"run {prior['slug']} is still in progress (pid {prior['host_pid']}); "
`````

NEW:
`````text
    gerund = _gerund(action)
    if prior.get("status") == "running" and still_running(prior, alive):
        raise ResumeError(f"run {prior['slug']} is still in progress (pid {prior['host_pid']}); "
`````

## PAIR 11
FILE: dirtywork/review.py
KIND: edit_file
old is lines 10-12 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
from .osfs import open_nofollow
from .resume import pid_alive, usable_pid
from datetime import datetime, timezone
`````

NEW:
`````text
from .osfs import open_nofollow
from .resume import pid_alive, still_running, usable_pid
from datetime import datetime, timezone
`````

## PAIR 12
FILE: dirtywork/review.py
KIND: edit_file
old is lines 133-137 at the base; the nearest definition above the change is `process_state` (line 132). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    """"running", "inactive" (gone) or "unconfirmed" (no usable process id) for the run's host process."""
    pid = data.get("host_pid")
    if not usable_pid(pid):
        return "unconfirmed"
    return "running" if pid_alive(pid) else "inactive"
`````

NEW:
`````text
    """"running", "inactive" (gone) or "unconfirmed" (no usable process id) for the run's host process."""
    if not usable_pid(data.get("host_pid")):
        return "unconfirmed"
    return "running" if still_running(data, pid_alive) else "inactive"
`````

## PAIR 13
FILE: docs/transcript-schema.md
KIND: edit_file
old is lines 371-372 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
| `host_pid` | start | the CLI's pid; `resume` uses it to refuse a run still in progress |
| `started` | start | UTC ISO-8601 |
`````

NEW:
`````text
| `host_pid` | start | the CLI's pid; `resume` uses it to refuse a run still in progress |
| `host_start` | start | names the start of the process `host_pid`, so that a later process with the same number is not taken for the run. Only for comparing: the text differs between systems. null when the system does not say; absent in older records, where a live process with that number counts as the run until there is a verdict |
| `started` | start | UTC ISO-8601 |
`````

## PAIR 14
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 314-315 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
test('active and unknown workers show a waiting explanation without review inputs', () => {
  const ui = taskTypeHarness();
`````

NEW:
`````text
test('a run that is not open for review says why, without review inputs', () => {
  const ui = taskTypeHarness();
`````

## PAIR 15
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 319-320 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    ['unconfirmed', 'Not ready to review yet', 'Wait for the worker to finish before starting review.', wait],
    ['unknown', 'Not open for review', 'No ending is recorded for this run.', '']]) {
`````

NEW:
`````text
    ['unconfirmed', 'Not ready to review yet', 'Wait for the worker to finish before starting review.', wait],
    ['ended', 'Nothing to review', 'The worker never started.', ''],
    ['unknown', 'Not open for review', 'No ending is recorded for this run.', '']]) {
`````

## PAIR 16
FILE: tests/test_dashboard_needs_review.py
KIND: edit_file
old is line 7 at the base. OLD has 1 line, NEW has 1 line.

OLD:
`````text
from dirtywork.dashboard_data import RunStore, needs_review
`````

NEW:
`````text
from dirtywork.dashboard_data import MAX_LINE, RunStore, needs_review
`````

## PAIR 17
FILE: tests/test_dashboard_needs_review.py
KIND: edit_file
old is lines 28-31 at the base; the nearest definition above the change is `counts` (line 27). OLD has 4 lines, NEW has 13 lines.

OLD:
`````text
    return summary["awaiting_review"], summary["demos_without_verdict"]


@pytest.mark.parametrize("metadata,waits,demos", [
`````

NEW:
`````text
    return summary["awaiting_review"], summary["demos_without_verdict"]


END = json.dumps({"event": "run_end", "status": "sandbox_error", "ts": "2026-10-18T11:00:01+00:00"})


def failed_run(root, *lines, **metadata):
    """The run "one", which ended in an error, with these lines in its transcript."""
    record(root, "one", **{"task": "Fix the parser.", "status": "sandbox_error", **metadata})
    (root / "one" / "transcript.jsonl").write_text("".join(line + "\n" for line in lines))


@pytest.mark.parametrize("metadata,waits,demos", [
`````

## PAIR 18
FILE: tests/test_dashboard_needs_review.py
KIND: edit_file
old is line 81 at the base; the nearest definition above the change is `test_one_repository_counts_only_its_own_runs` (line 72). OLD has 1 line, NEW has 37 lines.

OLD:
`````text
    assert counts(snapshot["summary"]) == (3, 2)
`````

NEW:
`````text
    assert counts(snapshot["summary"]) == (3, 2)


@pytest.mark.parametrize("timer", [{}, {"review_started_at": "2026-10-18T11:00:02+00:00"}], ids=["no-timer", "timer"])
@pytest.mark.parametrize("status", ["sandbox_error", "model_error", "interrupted"])
def test_a_run_whose_worker_never_started_has_nothing_to_review(tmp_path, status, timer):
    failed_run(tmp_path, END, status=status, **timer)
    store = RunStore(tmp_path)
    assert waiting(store, "one") is False
    detail, summary = store.detail("one", now=NOW), store.snapshot(now=NOW)["summary"]
    assert (detail["review_eligible"], detail["review_in_progress"]) == (False, False)
    assert (counts(summary), summary["reviewing"]) == ((0, 0), 0)


@pytest.mark.parametrize("lines,metadata", [
    ([END], {"resumed_from": "earlier"}),
    ([END], {"status": "completed"}),
    (['{"event": "run_start"}', END], {}),
    (['{"event": "assistant"}', END], {}),
    (['{"event": "tool_result"}', END], {}),
    ([json.dumps({"event": "run_start", "task": "x" * MAX_LINE}), END], {}),
    (['{"event": "run_st', END], {}),
    ([], {}),
], ids=["resume", "completed", "started", "answered", "used-a-tool", "start-too-large", "damaged-line", "empty"])
def test_a_failed_run_waits_unless_its_records_prove_that_the_worker_never_started(tmp_path, lines, metadata):
    failed_run(tmp_path, *lines, **metadata)
    assert waiting(RunStore(tmp_path), "one") is True


def test_a_failed_run_with_a_damaged_or_missing_record_waits(tmp_path):
    failed_run(tmp_path, END)
    store = RunStore(tmp_path)
    (tmp_path / "one" / "run.json").write_text('{"status": "sandbox_error"')
    assert waiting(store, "one") is True
    (tmp_path / "one" / "run.json").write_text('{"status": "sandbox_error"}')
    (tmp_path / "one" / "transcript.jsonl").unlink()
    assert waiting(store, "one") is True
`````

## PAIR 19
FILE: tests/test_main.py
KIND: edit_file
old is lines 10-11 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from dirtywork.__main__ import build_system_prompt, main
from dirtywork.sandbox.docker_cli import DockerError
`````

NEW:
`````text
from dirtywork.__main__ import build_system_prompt, main
from dirtywork.resume import process_start
from dirtywork.sandbox.docker_cli import DockerError
`````

## PAIR 20
FILE: tests/test_main.py
KIND: edit_file
old is lines 2761-2764 at the base; the nearest definition above the change is `test_tmpfs_size_fields_are_null_in_host_mode` (line 2750). OLD has 4 lines, NEW has 13 lines. The last line of NEW ends with exactly these 3 characters: `"])`.

OLD:
`````text
    assert run_json["sandbox"] == "none"


@pytest.mark.parametrize("flag", ["--tmp-size", "--gitdir-size", "--home-size"])
`````

NEW:
`````text
    assert run_json["sandbox"] == "none"


def test_run_json_names_the_process_that_works_on_the_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)

    assert m.main(["run", "--repo", str(_host_repo(tmp_path)), "--sandbox", "none", "some task"]) == 0

    run_json = _read_only_run_json(tmp_path)
    assert (run_json["host_pid"], run_json["host_start"]) == (os.getpid(), process_start(os.getpid()))


@pytest.mark.parametrize("flag", ["--tmp-size", "--gitdir-size", "--home-size"])
`````

## PAIR 21
FILE: tests/test_resume.py
KIND: edit_file
old is lines 8-10 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
import pytest

from dirtywork.resume import (
`````

NEW:
`````text
import pytest

from dirtywork import resume
from dirtywork.resume import (
`````

## PAIR 22
FILE: tests/test_resume.py
KIND: edit_file
old is lines 19-23 at the base. OLD has 5 lines, NEW has 7 lines.

OLD:
`````text
    preflight_run_worktree,
    render_transcript_tail,
    resolve_run_dir,
    stash_dir_for,
    worktree_belongs_to_repo,
`````

NEW:
`````text
    preflight_run_worktree,
    process_start,
    render_transcript_tail,
    resolve_run_dir,
    stash_dir_for,
    still_running,
    worktree_belongs_to_repo,
`````

## PAIR 23
FILE: tests/test_resume.py
KIND: edit_file
old is line 378 at the base; the nearest definition above the change is `test_a_number_too_large_for_a_process_id_is_not_alive` (line 377). OLD has 1 line, NEW has 34 lines. The last line of NEW ends with exactly these 4 characters: `))})`.

OLD:
`````text
    assert pid_alive(2 ** 40) is False
`````

NEW:
`````text
    assert pid_alive(2 ** 40) is False


def test_the_start_of_a_process_reads_the_same_in_every_time_zone_and_language(monkeypatch):
    start = process_start(os.getpid())
    assert start
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
    assert process_start(os.getpid()) == start
    assert process_start(2 ** 22 + 12345) is None


@pytest.mark.parametrize("more,current,working", [
    ({}, "start A", True),
    ({"host_start": None}, "start A", True),
    ({"host_start": "start A"}, "start A", True),
    ({"host_start": "start A"}, None, True),
    ({"host_start": "start A"}, "start B", False),
    ({"host_start": "start A", "verdict": "reject"}, "start A", False),
    ({"verdict": "reject"}, "start A", False),
], ids=["older-record", "start-not-known", "same-process", "start-not-readable", "another-process",
        "judged", "judged-older-record"])
def test_a_live_process_number_counts_only_while_it_can_be_the_run(monkeypatch, more, current, working):
    monkeypatch.setattr(resume, "process_start", lambda pid: current)
    run = {"status": "running", "host_pid": 7, **more}
    assert still_running(run, alive=lambda pid: pid == 7) is working
    assert still_running(run, alive=lambda pid: False) is False


def test_a_reused_process_number_does_not_block_a_resume(tmp_path):
    prior = _prior(tmp_path, status="running", host_pid=os.getpid(), host_start="another start")
    check_resumable(prior)
    with pytest.raises(ResumeError, match="still in progress"):
        check_resumable({**prior, "host_start": process_start(os.getpid())})
`````

## PAIR 24
FILE: tests/test_review_status.py
KIND: edit_file
old is lines 26-29 at the base; the nearest definition above the change is `test_dead_worker_is_eligible` (line 23). OLD has 4 lines, NEW has 12 lines. The last line of NEW ends with exactly these 3 characters: `"},`.

OLD:
`````text
    assert review.start_review({"status": "running", "host_pid": 123}, NOW)["review_started_at"]


@pytest.mark.parametrize("data", [{}, {"status": "unknown"}, {"status": "running"},
`````

NEW:
`````text
    assert review.start_review({"status": "running", "host_pid": 123}, NOW)["review_started_at"]


@pytest.mark.parametrize("more", [{"verdict": "reject"}, {"host_start": "another start"}])
def test_a_judged_run_or_a_reused_process_number_is_not_running(tmp_path, more):
    data = {"status": "running", "host_pid": os.getpid()}
    assert review.effective_run_status(data) == ("running", "running")
    assert review.effective_run_status({**data, **more}) == ("running", "inactive")
    assert review.end_dead_run({**data, **more}, run_dir=tmp_path) == {**data, **more, "status": "interrupted"}


@pytest.mark.parametrize("data", [{}, {"status": "unknown"}, {"status": "running"},
`````

## PAIR 25
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 155-157 at the base; the nearest definition above the change is `test_export_with_the_worktree_gone_names_no_run_to_resume` (line 145). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
@pytest.mark.parametrize("extra, later", [
    ({}, None), ({"status": "running", "host_pid": "me"}, "b"), ({"export_status": "ok"}, "b")])
def test_a_run_that_never_started_brought_no_work_in(tmp_path, extra, later):
`````

NEW:
`````text
@pytest.mark.parametrize("extra, later", [
    ({}, None), ({"status": "running", "host_pid": "me"}, "b"), ({"export_status": "ok"}, "b"),
    ({"status": "running", "host_pid": "me", "host_start": "another start"}, None)])
def test_a_run_that_never_started_brought_no_work_in(tmp_path, extra, later):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard_needs_review.py tests/test_resume.py tests/test_review_status.py tests/test_worker_never_started.py tests/test_transcript_schema.py` (expect `221 passed`).
2. Touched test files: `node --test tests/dashboard_offloading.test.cjs` (expect `38 pass, 0 fail`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Second brief: "events"

``````text
A small clean-up after the review of the last change. The three transcript events that prove that a worker started stand in two places: `worker_never_started` in `dirtywork/resume.py`, and three fields that `_never_started` in `dirtywork/dashboard_data.py` puts together. They must stand in one place, `WORKER_EVENTS` in `dirtywork/resume.py`, and both must use it. Nothing changes in what the program does, so no test changes. Keep the code DRY and SOLID.

Touch ONLY these files: `dirtywork/dashboard_data.py`, `dirtywork/resume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_data.py`, not `/work/dirtywork/dashboard_data.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 16-17 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from .osfs import open_nofollow
from .review import VERDICTS, start_review, record_verdict, effective_run_status, review_eligible, require_reviewable
`````

NEW:
`````text
from .osfs import open_nofollow
from .resume import WORKER_EVENTS
from .review import VERDICTS, start_review, record_verdict, effective_run_status, review_eligible, require_reviewable
`````

## PAIR 2
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 306-308 at the base; the nearest definition above the change is `_never_started` (line 302). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 4 characters: `"]))`.

OLD:
`````text
    return bool(status in _FAILED_START and transcript["end"] and not metadata.get("resumed_from")
                and not (transcript["start"] or transcript["turns"] or transcript["tool_calls"])
                and not (warnings or transcript["warnings"]))
`````

NEW:
`````text
    return bool(status in _FAILED_START and transcript["end"] and not metadata.get("resumed_from")
                and not (transcript["worker_started"] or warnings or transcript["warnings"]))
`````

## PAIR 3
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 412-414 at the base; the nearest definition above the change is `_transcript` (line 406). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        result = {"turns": 0, "tool_calls": 0, "activity": [], "start": {}, "end": {},
                  "verify": None, "warnings": [], "available": False,
                  "timeline": [], "timeline_total": 0}
`````

NEW:
`````text
        result = {"turns": 0, "tool_calls": 0, "activity": [], "start": {}, "end": {},
                  "verify": None, "warnings": [], "available": False, "worker_started": False,
                  "timeline": [], "timeline_total": 0}
`````

## PAIR 4
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 443-444 at the base; the nearest definition above the change is `_transcript` (line 406). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
                        result["start"] = event
                    result["turns"] += kind == "assistant"
`````

NEW:
`````text
                        result["start"] = event
                    result["worker_started"] |= kind in WORKER_EVENTS
                    result["turns"] += kind == "assistant"
`````

## PAIR 5
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 90-94 at the base; the nearest definition above the change is `worker_never_started` (line 90). OLD has 5 lines, NEW has 9 lines.

OLD:
`````text
def worker_never_started(run_dir: Path, run: dict) -> bool:
    """A Docker run with no finished export whose transcript proves that the worker never started: it
    can be read, every line of it that is not empty is an event, and none is run_start, assistant or
    tool_result. Its volume can hold only a copy of the repository or, for a resume, of the worktree."""
    if not no_finished_export(run):
`````

NEW:
`````text
# One of these events in a transcript proves that the worker started.
WORKER_EVENTS = ("run_start", "assistant", "tool_result")


def worker_never_started(run_dir: Path, run: dict) -> bool:
    """A Docker run with no finished export whose transcript proves that the worker never started: it
    can be read, every line of it that is not empty is an event, and none is one of WORKER_EVENTS.
    Its volume can hold only a copy of the repository or, for a resume, of the worktree."""
    if not no_finished_export(run):
`````

## PAIR 6
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 97-99 at the base; the nearest definition above the change is `worker_never_started` (line 90). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        with open(Path(run_dir) / "transcript.jsonl", "r", encoding="utf-8") as fh:
            return all(json.loads(line).get("event") not in ("run_start", "assistant", "tool_result")
                       for line in fh if line.strip())
`````

NEW:
`````text
        with open(Path(run_dir) / "transcript.jsonl", "r", encoding="utf-8") as fh:
            return all(json.loads(line).get("event") not in WORKER_EVENTS
                       for line in fh if line.strip())
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard_needs_review.py tests/test_worker_never_started.py tests/test_dashboard.py` (expect `176 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
