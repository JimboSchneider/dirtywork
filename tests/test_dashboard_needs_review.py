"""What waits for review: an ended run without a verdict, not continued, that is not a demo."""
import json
from datetime import datetime, timezone

import pytest

from dirtywork.dashboard_data import MAX_LINE, RunStore, needs_review


NOW = datetime(2026, 10, 18, 12, 0, tzinfo=timezone.utc)


def record(root, slug, **metadata):
    directory = root / slug
    directory.mkdir()
    (directory / "run.json").write_text(json.dumps({"status": "completed", **metadata}))


def waiting(store, slug):
    """needs_review of one run, the same in the list and in the detail."""
    listed = next(run for run in store.snapshot(now=NOW)["runs"] if run["slug"] == slug)
    detail = store.detail(slug, now=NOW)
    assert listed["needs_review"] is detail["needs_review"] is needs_review(detail)
    return listed["needs_review"]


def counts(summary):
    return summary["awaiting_review"], summary["demos_without_verdict"]


END = json.dumps({"event": "run_end", "status": "sandbox_error", "ts": "2026-10-18T11:00:01+00:00"})


def failed_run(root, *lines, **metadata):
    """The run "one", which ended in an error, with these lines in its transcript."""
    record(root, "one", **{"task": "Fix the parser.", "status": "sandbox_error", **metadata})
    (root / "one" / "transcript.jsonl").write_text("".join(line + "\n" for line in lines))


@pytest.mark.parametrize("metadata,waits,demos", [
    ({"task": "Fix the parser."}, True, 0),
    ({"task": "Fix the parser.", "repo": "/tmp/dwbench-7/project"}, False, 1),
    ({"task": "Dashboard live demo: create one file."}, False, 1),
    ({"task": "Compare two helpers.", "task_type": "demo"}, False, 1),
    ({"task": "Dashboard live demo: create one file.", "task_type": "bugfix"}, True, 0),
    ({"task": "Dashboard live demo: create one file.", "verdict": "accept"}, False, 0),
    ({"task": "Dashboard live demo: create one file.", "resumed_by": "next"}, False, 0),
    ({"task": "Fix the parser.", "verdict": "cleanup"}, False, 0),
    ({"task": "Fix the parser.", "resumed_by": "next"}, False, 0),
    ({"task": "Fix the parser.", "status": "running"}, False, 0),
    ({"task": "Fix the parser.", "status": "running", "host_pid": 2 ** 22 + 5}, True, 0),
], ids=["ended", "benchmark", "demo", "set-demo-by-hand", "set-work-by-hand", "judged-demo",
        "continued-demo", "judged", "continued", "unconfirmed", "process-gone"])
def test_what_waits_for_review(tmp_path, monkeypatch, metadata, waits, demos):
    monkeypatch.setattr("dirtywork.review.pid_alive", lambda pid: False)
    record(tmp_path, "one", **metadata)
    store = RunStore(tmp_path)
    assert waiting(store, "one") is waits
    assert counts(store.snapshot(now=NOW)["summary"]) == (int(waits), demos)


def test_choosing_a_type_moves_a_run_on_and_off_the_list(tmp_path):
    record(tmp_path, "one", task="Fix the parser.")
    store = RunStore(tmp_path)
    assert store.set_task_type("one", "demo")["needs_review"] is False
    assert counts(store.snapshot(now=NOW)["summary"]) == (0, 1)
    assert store.set_task_type("one", "tests")["needs_review"] is True
    assert waiting(store, "one") is True


def test_a_benchmark_can_still_be_reviewed(tmp_path):
    record(tmp_path, "bench", task="Fix the parser.", repo="/tmp/dwbench/project")
    store = RunStore(tmp_path)
    assert store.detail("bench", now=NOW)["review_eligible"] is True
    assert store.review_action("bench", "start")["review_in_progress"] is True
    decided = store.review_action("bench", "accept")
    assert (decided["verdict"], decided["needs_review"]) == ("accept", False)
    assert counts(store.snapshot()["summary"]) == (0, 0)


def test_one_repository_counts_only_its_own_runs(tmp_path):
    record(tmp_path, "work", task="Fix the parser.", repo="/projects/atlas")
    record(tmp_path, "trial", task="Fix the parser.", repo="/projects/atlas", task_type="demo")
    record(tmp_path, "other", task="Fix the parser.", repo="/projects/beacon")
    record(tmp_path, "other-trial", task="Fix the parser.", repo="/projects/beacon", task_type="demo")
    record(tmp_path, "more", task="Add a flag.", repo="/projects/beacon")
    snapshot = RunStore(tmp_path).snapshot(now=NOW)
    scopes = {scope["repo"]: counts(scope["summary"]) for scope in snapshot["repositories"]}
    assert scopes == {"/projects/atlas": (1, 1), "/projects/beacon": (2, 1)}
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
], ids=["resume-of-a-lost-run", "completed", "started", "answered", "used-a-tool", "start-too-large", "damaged-line", "empty"])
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


@pytest.mark.parametrize("resumed_by,waits", [(None, False), ("later", False), ("one", True)])
def test_a_resume_that_never_started_waits_only_while_the_earlier_run_names_it(tmp_path, resumed_by, waits):
    record(tmp_path, "earlier", task="Fix the parser.", resumed_by=resumed_by)
    failed_run(tmp_path, END, resumed_from="earlier")
    store = RunStore(tmp_path)
    assert waiting(store, "one") is waits
    assert waiting(store, "earlier") is (resumed_by is None)


@pytest.mark.parametrize("status", ["running", "interrupted"])
def test_a_resume_killed_before_its_worker_started_leaves_only_the_earlier_run_waiting(tmp_path, status):
    record(tmp_path, "earlier", task="Fix the parser.")
    failed_run(tmp_path, status=status, host_pid=999999, resumed_from="earlier")
    store = RunStore(tmp_path)
    assert (waiting(store, "one"), waiting(store, "earlier")) == (False, True)
