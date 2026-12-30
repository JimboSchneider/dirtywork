"""What `batch` asks of the signal gate and of the run folders (issue #110)."""
from __future__ import annotations

import json
import os
import signal
import stat

import pytest

from dirtywork import cancel, rundir

from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)

posix = pytest.mark.skipif(os.name == "nt", reason="POSIX signals and modes")


def test_without_a_gate_nothing_asks_for_a_stop():
    assert not cancel.stop_requested()


@posix
def test_a_held_sigterm_asks_for_a_stop():
    with cancel.signals_cancel_run():
        assert not cancel.stop_requested()
        signal.raise_signal(signal.SIGTERM)
        assert cancel.stop_requested()


@posix
@pytest.mark.usefixtures("ctrl_c")
def test_a_held_ctrl_c_asks_for_a_stop():
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        assert not cancel.stop_requested()
        signal.raise_signal(signal.SIGINT)
        assert cancel.stop_requested()


@posix
@pytest.mark.usefixtures("ctrl_c")
def test_a_second_ctrl_c_that_is_held_raises_on_leaving():
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        cancel.release_second_interrupt()
        done = []
        with pytest.raises(cancel.RunCancelled):
            with cancel.second_interrupt_held():
                signal.raise_signal(signal.SIGINT)
                signal.raise_signal(signal.SIGINT)
                done.append("the block went on")
        assert done == ["the block went on"]


@pytest.fixture
def home(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "BATCHES_DIR", tmp_path / "home" / "batches")
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "home" / "runs")
    (tmp_path / "home").mkdir()
    return tmp_path / "home"


@posix
def test_a_batch_folder_is_private_and_used_once(home):
    assert not rundir.batch_name_taken("links")
    folder = rundir.create_batch_dir("links")
    assert folder == home / "batches" / "links"
    assert [stat.S_IMODE(p.stat().st_mode) for p in (folder, folder.parent)] == [0o700, 0o700]
    assert rundir.batch_name_taken("links")
    with pytest.raises(rundir.RunDirError, match="already exists"):
        rundir.create_batch_dir("links")


def test_a_batch_folder_is_not_made_through_a_file(home):
    (home / "batches").write_text("")
    with pytest.raises(rundir.RunDirError, match="not a directory"):
        rundir.create_batch_dir("links")


def test_a_name_that_a_run_record_has_is_taken(home):
    for slug, record in (("a", "{"), ("b", "[]"), ("c", json.dumps({"batch": "links"}))):
        (home / "runs" / slug).mkdir(parents=True)
        (home / "runs" / slug / "run.json").write_text(record)
    assert rundir.batch_name_taken("links")
    assert not rundir.batch_name_taken("other")


@posix
def test_a_link_that_leads_nowhere_takes_its_name(home):
    (home / "batches").mkdir()
    (home / "batches" / "links").symlink_to(home / "nowhere")
    assert rundir.batch_name_taken("links")


@pytest.mark.parametrize("record,read", [(None, None), ("{", None), ("[]", None),
                                         ('{"batch": "a"}', {"batch": "a"})])
def test_a_run_record_that_is_none(tmp_path, record, read):
    if record is not None:
        (tmp_path / "run.json").write_text(record)
    assert rundir.run_json_or_none(tmp_path) == read
