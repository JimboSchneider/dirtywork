"""Whose text `final_message` is: the worker's goes into a batch report's `message`,
dirtywork's reason into its `error` (issue #110)."""
from __future__ import annotations

import pytest

from dirtywork.review import worker_words


def _words(status, **fields):
    return worker_words({"status": status, "final_message": "final", "last_assistant_text": "last",
                         **fields})


@pytest.mark.parametrize("status", ["completed", "verify_failed", "unchanged"])
def test_the_final_message_of_the_worker(status):
    assert _words(status) == ("final", None)


@pytest.mark.parametrize("status", ["stuck", "stalled", "budget_exceeded", "sandbox_error",
                                    "model_error", "interrupted"])
def test_a_reason_of_dirtywork(status):
    assert _words(status) == ("last", "final")


@pytest.mark.parametrize("status", ["max_turns", "interrupted"])
def test_an_end_without_any_final_message(status):
    assert _words(status, final_message="") == ("last", None)


@pytest.mark.parametrize("status", ["budget_exceeded", "sandbox_error"])
def test_a_finished_run_that_a_limit_turned_into_a_failure(status):
    assert _words(status, watchdog_violation="disk is full") == ("final", "disk is full")


def test_a_limit_that_ended_the_run_left_no_word_of_the_worker():
    assert _words("budget_exceeded", final_message="disk is full",
                  watchdog_violation="disk is full") == ("last", "disk is full")


@pytest.mark.parametrize("fields, reason", [
    ({"export_status": "export_failed: patch too large"}, "export_failed: patch too large"),
    ({"export_status": "n/a", "finalize_error": "OSError: gone"}, "OSError: gone"),
])
def test_an_export_that_failed(fields, reason):
    assert _words("export_failed", **fields) == ("final", reason)


@pytest.mark.parametrize("fields", [{}, {"status": "completed", "final_message": 3,
                                         "last_assistant_text": ["x"]}])
def test_what_is_no_text_counts_as_absent(fields):
    assert worker_words(fields) == (None, None)
