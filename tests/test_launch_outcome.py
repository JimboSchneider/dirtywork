"""launch.read_outcome on hand-written files: which of them says how a launched
run ended (issue #110)."""
from __future__ import annotations

import json
import signal
from pathlib import Path

import pytest

from dirtywork import launch


def _result(folder, exit_code, **fields):
    stdout = json.dumps(fields) if fields else ""
    (folder / launch.RESULT_FILE).write_text(json.dumps({"exit_code": exit_code, "stdout": stdout}))


def _run_record(folder, record: str):
    run_dir = folder / "run"
    run_dir.mkdir()
    (run_dir / "run.json").write_text(record)
    (folder / launch.RUN_INFO_FILE).write_text(json.dumps({"run_dir": str(run_dir)}))
    return run_dir


def _stderr(folder, text):
    (folder / launch.STDERR_FILE).write_text(text)


def test_the_result_file_wins(tmp_path):
    _run_record(tmp_path, '{"status": "running"}')
    _result(tmp_path, 1, status="verify_failed", run_dir="/r", final_message="no")
    outcome = launch.read_outcome(tmp_path, 0)
    assert (outcome.status, outcome.exit_code, outcome.error) == ("verify_failed", 1, None)
    assert str(outcome.run_dir) == str(Path("/r")) and outcome.fields["final_message"] == "no"


@pytest.mark.parametrize("status", ["model_error", "sandbox_error"])
def test_an_error_status_gives_what_it_said(tmp_path, status):
    _result(tmp_path, 1, status=status, run_dir="/r", final_message="x" * 600)
    assert launch.read_outcome(tmp_path, 1).error == "x" * 500


def test_a_failed_export_says_why(tmp_path):
    _result(tmp_path, 1, status="export_failed", run_dir="/r", final_message="Done.",
            export_status="export_failed: patch too large")
    assert launch.read_outcome(tmp_path, 1).error == "export_failed: patch too large"


@pytest.mark.parametrize("record, status", [
    ('{"status": "running"}', "interrupted"),
    ('{"status": "completed"}', "completed"),
    ("{half", "unknown"),
    ("[]", "unknown"),
])
def test_without_a_result_the_run_record_gives_the_status(tmp_path, record, status):
    run_dir = _run_record(tmp_path, record)
    (tmp_path / launch.RESULT_FILE).write_text('{"exit_code": 1, "std')     # half-written
    outcome = launch.read_outcome(tmp_path, 3)
    assert (outcome.status, outcome.exit_code, outcome.run_dir) == (status, 3, run_dir)
    assert outcome.error == "the run left no result: the process exited with code 3"


@pytest.mark.parametrize("stderr, error", [
    ("error: first\nwarning: w\nerror: two\nlines\n", "two\nlines"),
    ("usage: dirtywork run\ndirtywork run: error: bad flag\n", "dirtywork run: error: bad flag"),
    ("error: " + "y" * 600, "y" * 500),
    ("", "the process exited with code 2"),
])
def test_a_process_that_never_became_a_run(tmp_path, stderr, error):
    _result(tmp_path, 2)
    _stderr(tmp_path, stderr)
    (tmp_path / launch.RUN_INFO_FILE).write_text("{")
    outcome = launch.read_outcome(tmp_path, 2)
    assert outcome == launch.Outcome(None, 2, None, {}, error)


def test_no_file_at_all_after_a_signal(tmp_path):
    outcome = launch.read_outcome(tmp_path, -signal.SIGTERM)
    assert outcome == launch.Outcome(None, 128 + signal.SIGTERM, None, {},
                                     "the process was killed by SIGTERM")
    assert launch.read_outcome(tmp_path, -200).error == "the process was killed by signal 200"
