"""How a run that ended stands in the report of a batch (issue #110)."""
from __future__ import annotations

import io
import json
from pathlib import Path

import pytest

from dirtywork import batch, batch_plan, batch_report, launch


@pytest.mark.parametrize("status,exit_code,stopped,expected", [
    ("completed", 0, True, "completed"),          # stopped while it cleaned up
    ("interrupted", 130, True, "interrupted"),    # stopped while it set up or worked
    (None, 143, True, "not_started"),             # stopped in its checks
    (None, -9, True, "not_started"),
    (None, 2, True, "failed_to_start"),           # refused on its own
    (None, 143, False, "failed_to_start"),
    ("blocked", 1, False, "blocked"),             # a status that batch has never heard of
])
def test_the_status_of_a_brief(status, exit_code, stopped, expected):
    outcome = launch.Outcome(status, exit_code, None, {}, "why" if status is None else None)
    ended = batch._ended(outcome, stopped)
    assert (ended.status, ended.exit_code) == (expected, exit_code)
    assert ended.error == ("why" if expected == "failed_to_start" else None)


def _entry(tmp_path, **ended):
    plan = batch_plan.Plan("links", tmp_path, tmp_path, [], [])
    job = batch_plan.Job(1, " " + "x" * 200 + "\nmore", "model", ["run"])
    plan.jobs.append(job)
    how = launch.Outcome(**{"exit_code": None, "run_dir": None, "fields": {}, "error": None,
                            **ended})
    return batch_report.build(plan, {1: how})["runs"][0]


def test_what_is_long_is_cut_and_what_is_unknown_is_null(tmp_path):
    entry = _entry(tmp_path, status="completed", fields={"status": "completed", "final_message": "m" * 900})
    assert (entry["task"], entry["message"]) == ("x" * 100, "m" * 500)
    unknown = ("slug", "branch", "worktree", "base_commit", "files_changed", "verify_passed",
               "turns", "error", "exit_code", "result_file")
    assert [entry[key] for key in unknown] == [None] * len(unknown)


def test_the_reason_of_dirtywork_is_not_given_as_the_message(tmp_path):
    fields = {"status": "model_error", "final_message": "model gone" * 100,
              "last_assistant_text": "half done", "run_dir": "r"}
    entry = _entry(tmp_path, status="model_error", run_dir=Path("/runs/a-slug"), fields=fields,
                   error=fields["final_message"][:500])
    assert (entry["message"], entry["slug"]) == ("half done", "a-slug")
    assert entry["error"] == fields["final_message"][:500]


def test_a_brief_that_never_started(tmp_path):
    plan = batch_plan.Plan("links", tmp_path, tmp_path,
                           [batch_plan.Job(1, "t", "model", ["run"])], [])
    report = batch_report.build(plan, {})
    assert report["counts"] == {"not_started": 1} and report["runs"][0]["message"] is None


def test_a_report_file_that_cannot_be_written_is_only_a_warning(tmp_path, capsys):
    out = io.StringIO()
    batch_report.emit({"batch": "links"}, tmp_path / "gone", out)
    assert json.loads(out.getvalue()) == {"batch": "links"}
    assert "warning: cannot write " in capsys.readouterr().err


def test_the_report_on_stdout_goes_through_safe_json(tmp_path, monkeypatch):
    seen, real = [], batch_report.safe_json

    def note(text):
        seen.append(real(text))
        return seen[-1]

    monkeypatch.setattr(batch_report, "safe_json", note)
    report, out = {"task": "a \x1b[2J b"}, io.StringIO()
    batch_report.emit(report, tmp_path, out)
    assert out.getvalue() == seen[0] + "\n"
    assert "\x1b" not in seen[0] and json.loads(seen[0]) == report
