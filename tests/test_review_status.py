import argparse
import copy
from datetime import datetime, timezone
import json
import os

import pytest

from dirtywork import __main__ as m, review

NOW = datetime(2026, 10, 18, tzinfo=timezone.utc)


def test_terminal_transcript_allows_review_without_rewriting_status(tmp_path):
    data = {"status": "running", "host_pid": os.getpid()}
    (tmp_path / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    updated = review.start_review(data, NOW, run_dir=tmp_path)
    assert updated["review_started_at"] == NOW.isoformat()
    assert updated["status"] == "running"
    assert data == {"status": "running", "host_pid": os.getpid()}


def test_dead_worker_is_eligible(monkeypatch):
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
    assert review.effective_run_status({"status": "running", "host_pid": 123}) == ("running", "inactive")
    assert review.start_review({"status": "running", "host_pid": 123}, NOW)["review_started_at"]


@pytest.mark.parametrize("more", [{"verdict": "reject"}, {"host_start": "another start"}])
def test_a_judged_run_or_a_reused_process_number_is_not_running(tmp_path, more):
    data = {"status": "running", "host_pid": os.getpid()}
    assert review.effective_run_status(data) == ("running", "running")
    assert review.effective_run_status({**data, **more}) == ("running", "inactive")
    assert review.end_dead_run({**data, **more}, run_dir=tmp_path) == {**data, **more, "status": "interrupted"}


@pytest.mark.parametrize("data", [{}, {"status": "unknown"}, {"status": "running"},
    {"status": "running", "host_pid": 0}, {"status": "running", "host_pid": True},
    {"status": "running", "host_pid": "123"}, {"status": "running", "host_pid": os.getpid()}])
def test_unknown_or_unconfirmed_or_live_workers_are_blocked(data):
    with pytest.raises(ValueError, match="finish|status"):
        review.start_review(data, NOW)


def test_parsed_terminal_evidence_wins_running_metadata():
    assert review.effective_run_status({"status": "running"}, {"event": "run_end", "status": "timeout"}) == ("timeout", "ended")
    assert review.start_review({"status": "running"}, NOW, end={"event": "run_end"})["review_started_at"]


def test_incomplete_terminal_record_does_not_unlock_review(tmp_path):
    (tmp_path / "transcript.jsonl").write_text('{"event":"run_end","status":"completed"}')
    with pytest.raises(ValueError):
        review.start_review({"status": "running"}, NOW, run_dir=tmp_path)


def test_superseded_run_cannot_start_review():
    with pytest.raises(ValueError, match="superseded"):
        review.start_review({"status": "completed", "resumed_by": "new"}, NOW)


def test_symlink_transcript_is_not_terminal_evidence(tmp_path):
    target = tmp_path / "outside.jsonl"
    target.write_text('{"event":"run_end","status":"completed"}\n')
    (tmp_path / "transcript.jsonl").symlink_to(target)
    with pytest.raises(ValueError):
        review.start_review({"status": "running"}, NOW, run_dir=tmp_path)


def test_status_reader_opens_the_transcript_only_for_an_open_run(tmp_path, monkeypatch):
    reads = []
    monkeypatch.setattr(review, "_terminal_event", lambda run_dir: reads.append(run_dir))
    assert review.effective_run_status({"status": "completed"}, run_dir=tmp_path) == ("completed", "ended")
    assert reads == []
    assert review.effective_run_status({"status": "running"}, run_dir=tmp_path) == ("running", "unconfirmed")
    assert reads == [tmp_path]


@pytest.mark.parametrize("verdict", ["accept", "reject", "cleanup"])
def test_verdict_needs_a_timer_or_an_explicit_duration(verdict):
    with pytest.raises(ValueError, match="Start review"):
        review.record_verdict({"status": "completed"}, verdict, None, None, NOW)
    with pytest.raises(ValueError, match="Start review"):    # a stored duration is neither a timer nor explicit
        review.record_verdict(
            {"status": "completed", "review_seconds": 7, "review_seconds_source": "manual"}, verdict, None, None, NOW)
    manual = review.record_verdict({"status": "completed"}, verdict, None, 5, NOW)
    assert (manual["verdict"], manual["review_seconds"], manual["review_seconds_source"]) == (verdict, 5, "manual")
    timed = review.record_verdict(
        {"status": "completed", "review_started_at": "2026-10-17T23:59:30Z"}, verdict, None, None, NOW)
    assert (timed["review_seconds"], timed["review_seconds_source"]) == (30, "timer")


@pytest.mark.parametrize("data,message", [
    ({"status": "completed", "verdict": "accept"}, "already has a verdict"),
    ({"status": "completed", "resumed_by": "new"}, "superseded"),
    ({"status": "running", "host_pid": os.getpid()}, "finish"),
    ({"status": "running"}, "finish"),
    ({}, "finish"),
])
def test_verdict_refusals_live_in_the_shared_rule(data, message):
    with pytest.raises(ValueError, match=message):
        review.record_verdict(data, "accept", None, 1, NOW)


def test_verdict_uses_terminal_evidence_like_review_start(tmp_path):
    (tmp_path / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    data = {"status": "running", "host_pid": os.getpid()}
    updated = review.record_verdict(data, "reject", None, 1, NOW, run_dir=tmp_path)
    assert updated["verdict"] == "reject" and updated["status"] == "running"
    assert review.record_verdict(data, "reject", None, 1, NOW, end={"event": "run_end"})["verdict"] == "reject"
    assert "verdict" not in data


def test_start_review_and_record_verdict_begin_with_the_one_shared_refusal(monkeypatch):
    # red if start_review keeps its own inline copy of the checks
    def probe(data, *, end=None, run_dir=None):
        raise ValueError("probe: the shared refusal ran")

    monkeypatch.setattr(review, "require_reviewable", probe)
    with pytest.raises(ValueError, match="probe"):
        review.start_review({"status": "completed"}, NOW)
    with pytest.raises(ValueError, match="probe"):
        review.record_verdict({"status": "completed"}, "accept", None, 1, NOW)


@pytest.mark.parametrize("bad", ["bogus", "", None, "ACCEPT", "accept ", 1, ["accept"]])
@pytest.mark.parametrize("data", [
    {"status": "completed"},
    {"status": "running"},
    {"status": "completed", "verdict": "accept"},
], ids=["acceptable", "unfinished", "judged"])
def test_record_verdict_rejects_an_unsupported_value_itself(bad, data):
    original = copy.deepcopy(data)
    with pytest.raises(ValueError, match="Verdict must be one of accept, reject or cleanup"):
        review.record_verdict(data, bad, None, 1, NOW)
    assert data == original


@pytest.mark.parametrize("verdict", review.VERDICTS)
def test_record_verdict_records_every_supported_value(verdict):
    assert review.record_verdict({"status": "completed"}, verdict, None, 1, NOW)["verdict"] == verdict


def test_runs_verdict_parser_choices_are_the_shared_verdicts():
    runs = next(a for a in m._build_parser()._actions if isinstance(a, argparse._SubParsersAction)).choices["runs"]
    sub = next(a for a in runs._actions if isinstance(a, argparse._SubParsersAction))
    verdict = next(a for a in sub.choices["verdict"]._actions if a.dest == "verdict")
    assert list(verdict.choices) == list(review.VERDICTS)


def test_note_rule_is_pure_and_refuses_a_judged_run():
    data = {"status": "running"}
    assert review.record_note(data, "x") == {"status": "running", "note": "x"}
    assert data == {"status": "running"}
    with pytest.raises(ValueError, match="already has a verdict"):
        review.record_note({"status": "completed", "verdict": "reject"}, "x")
    for bad in ("x" * 2001, None, 5):
        with pytest.raises(ValueError, match="2,000"):
            review.record_note(data, bad)


def test_note_limit_message_states_the_constant(monkeypatch):
    # red if the message keeps its own copy of the limit
    monkeypatch.setattr(review, "MAX_NOTE_CHARS", 1234)
    assert review.checked_note("x" * 1234) == "x" * 1234
    with pytest.raises(ValueError, match="at most 1,234 characters"):
        review.checked_note("x" * 1235)


def test_verdict_without_a_note_keeps_the_existing_note():
    data = {"status": "completed", "note": "standalone"}
    assert review.record_verdict(data, "accept", None, 1, NOW)["note"] == "standalone"
    assert review.record_verdict(data, "accept", "new", 1, NOW)["note"] == "new"
    assert review.record_verdict({"status": "completed"}, "accept", None, 1, NOW)["note"] is None


T1, T2, T3 = "2026-12-01T10:00:00+00:00", "2026-12-01T10:05:00+00:00", "2026-12-01T10:06:00+00:00"


def _transcript(run_dir, *records, tail=""):
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records) + tail)


@pytest.mark.parametrize("end,means", [
    ({"status": "completed", "export_status": "export_failed: x"}, "export_failed"),
    ({"status": "completed", "finalize_error": "OSError: x"}, "export_failed"),
    ({"status": "completed", "watchdog_violation": "disk", "watchdog_violation_kind": "budget"}, "budget_exceeded"),
    ({"status": "completed", "watchdog_violation": "x", "watchdog_violation_kind": "sandbox_error"}, "sandbox_error"),
    ({"status": "max_turns", "export_status": "export_failed: x"}, "max_turns"),
])
def test_a_recorded_end_means_what_the_run_would_have_written(end, means):
    record = {"event": "run_end", **end}
    assert review.effective_run_status({"status": "running"}, record) == (means, "ended")


@pytest.mark.parametrize("pid,state", [
    (101, "running"), (102, "inactive"), (None, "unconfirmed"), (0, "unconfirmed"), (True, "unconfirmed"),
    ("123", "unconfirmed"), (2 ** 31, "unconfirmed")])
def test_process_state(monkeypatch, pid, state):
    monkeypatch.setattr(review, "pid_alive", lambda p: p == 101)
    assert review.process_state({"host_pid": pid}) == state


def test_transcript_end_gives_the_last_end_and_the_last_time(tmp_path):
    _transcript(tmp_path, {"event": "run_end", "ts": T1, "status": "completed"},
                {"event": "run_end", "ts": T2, "status": "timeout"}, {"event": "note", "ts": T3})
    end, last = review.transcript_end(tmp_path)
    assert (end["status"], last) == ("timeout", T3)


def test_transcript_end_ignores_what_is_not_a_complete_record(tmp_path):
    assert review.transcript_end(tmp_path) == (None, None)     # no file
    _transcript(tmp_path)
    assert review.transcript_end(tmp_path) == (None, None)     # empty
    _transcript(tmp_path, {"event": "a", "ts": T1}, {"event": "b"}, {"event": "c", "ts": "soon"}, [1],
                tail=json.dumps({"event": "run_end", "ts": T2, "status": "completed"}))   # cut off
    assert review.transcript_end(tmp_path) == (None, T1)
    link = tmp_path / "link"
    link.mkdir()
    try:
        (link / "transcript.jsonl").symlink_to(tmp_path / "transcript.jsonl")
    except OSError:
        pytest.skip("symlinks are not available")
    with pytest.raises(OSError):
        review.transcript_end(link)


# ---- closing a run whose process is gone ----

DEAD = {"status": "running", "host_pid": 102}


def _end(monkeypatch, run_dir, data, *records):
    monkeypatch.setattr(review, "pid_alive", lambda p: p == 101)
    if records:
        _transcript(run_dir, *records)
    return review.end_dead_run(data, run_dir=run_dir)


def test_a_dead_run_becomes_interrupted_at_its_last_entry(tmp_path, monkeypatch):
    data = dict(DEAD, task="t")
    ended = _end(monkeypatch, tmp_path, data, {"event": "run_start", "ts": T1}, {"event": "assistant", "ts": T2})
    assert ended == {**data, "status": "interrupted", "ended": T2}
    assert data == dict(DEAD, task="t")


def test_a_recorded_end_is_taken_over(tmp_path, monkeypatch):
    ended = _end(monkeypatch, tmp_path, DEAD,
                 {"event": "run_end", "ts": T2, "status": "completed", "export_status": "ok"})
    assert ended == {**DEAD, "status": "completed", "ended": T2, "export_status": "ok"}


@pytest.mark.parametrize("recorded", [{}, {"export_status": "export_failed: x"}])
def test_an_export_status_in_the_record_is_kept(tmp_path, monkeypatch, recorded):
    ended = _end(monkeypatch, tmp_path, dict(DEAD, export_status="ok"),
                 {"event": "run_end", "ts": T2, "status": "completed", **recorded})
    assert ended["export_status"] == "ok"


def test_a_run_end_without_a_status_is_not_an_end(tmp_path, monkeypatch):
    assert _end(monkeypatch, tmp_path, DEAD, {"event": "run_end", "ts": T2})["status"] == "interrupted"


def test_a_live_process_wins_over_a_recorded_end(tmp_path, monkeypatch):
    with pytest.raises(review.StillRunning, match="process 101 is alive"):
        _end(monkeypatch, tmp_path, dict(DEAD, host_pid=101), {"event": "run_end", "ts": T2, "status": "completed"})


def test_a_run_without_a_process_id_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="no usable process id is recorded") as caught:
        _end(monkeypatch, tmp_path, {"status": "running"})
    assert not isinstance(caught.value, review.StillRunning)


@pytest.mark.parametrize("data,said", [({"status": "completed"}, "status: completed"),
                                       ({"status": "interrupted"}, "status: interrupted"), ({}, "status: none")])
def test_only_running_can_be_ended(tmp_path, monkeypatch, data, said):
    with pytest.raises(ValueError, match=said):
        _end(monkeypatch, tmp_path, data)


def test_a_transcript_that_cannot_be_read_is_not_one_without_an_end(tmp_path, monkeypatch):
    (tmp_path / "transcript.jsonl").mkdir()
    with pytest.raises(ValueError, match="its transcript cannot be read, so .* how it ended"):
        _end(monkeypatch, tmp_path, DEAD)
    assert review.effective_run_status(DEAD, run_dir=tmp_path) == ("running", "inactive")    # `runs list` goes on


def test_verdict_note_and_review_stay(tmp_path, monkeypatch):
    kept = {"verdict": "reject", "note": "n", "verdict_at": T3, "review_started_at": T1, "review_seconds": 5,
            "review_seconds_source": "explicit", "time_to_verdict_s": 9, "worktree": "/w",
            "container": "dw-s", "volume": "dw-s-work"}
    ended = _end(monkeypatch, tmp_path, {**DEAD, **kept}, {"event": "a", "ts": T1})
    assert {k: ended[k] for k in kept} == kept


def test_no_transcript_time_leaves_ended_unset(tmp_path, monkeypatch):
    assert _end(monkeypatch, tmp_path, DEAD, {"event": "a"}) == {**DEAD, "status": "interrupted"}
