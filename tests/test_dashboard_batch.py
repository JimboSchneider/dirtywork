"""The dashboard's view of a run's batch."""
import pytest

from dirtywork.dashboard_data import RunStore

from tests.test_dashboard import record


def test_details_and_list_name_the_batch(tmp_path):
    record(tmp_path, "grouped", {"status": "completed", "batch": "footer-links"})
    store = RunStore(tmp_path)
    assert store.detail("grouped")["batch"] == "footer-links"
    assert store.snapshot()["runs"][0]["batch"] == "footer-links"


def test_a_run_without_a_batch_names_none(tmp_path):
    record(tmp_path, "null", {"status": "completed", "batch": None})
    record(tmp_path, "older", {"status": "completed"})
    record(tmp_path, "odd", {"status": "completed", "batch": ["footer-links"]})
    assert [run["batch"] for run in RunStore(tmp_path).snapshot()["runs"]] == ["", "", ""]


@pytest.mark.parametrize("name", ["footer\x1b[31m\nlinks", "footer\u202elinks", "   ", "Footer Links", "x" * 65])
def test_a_name_that_no_batch_can_have_counts_as_none(tmp_path, name):
    record(tmp_path, "edited", {"status": "completed", "batch": name})
    assert RunStore(tmp_path).snapshot()["runs"][0]["batch"] == ""
