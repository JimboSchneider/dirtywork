"""A signal at the two moments where a batch could leave something behind (issue #110)."""
from __future__ import annotations

import os
import signal

import pytest

import dirtywork.__main__ as m
from dirtywork import batch, batch_plan, cancel, rundir

from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)

pytestmark = [pytest.mark.skipif(os.name == "nt", reason="POSIX signals"),
              pytest.mark.usefixtures("ctrl_c")]


@pytest.mark.parametrize("signum", [signal.SIGINT, signal.SIGTERM], ids=lambda s: s.name)
def test_a_signal_while_the_folder_is_made_leaves_none(tmp_path, monkeypatch, signum):
    monkeypatch.setattr(rundir, "BATCHES_DIR", tmp_path / "batches")
    make = rundir.create_batch_dir

    def made_then_signalled(name):
        folder = make(name)
        signal.raise_signal(signum)
        return folder

    monkeypatch.setattr(rundir, "create_batch_dir", made_then_signalled)
    plan = batch_plan.Plan("links", tmp_path, tmp_path / "batches" / "links",
                           [batch_plan.Job(1, "t", "model", ["run"])], [])
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(KeyboardInterrupt):
            batch._set_up(plan)
    assert not plan.folder.exists()


def test_a_ctrl_c_before_the_batch_has_begun_is_a_quiet_130(monkeypatch, capsys):
    def interrupted(args):
        signal.raise_signal(signal.SIGINT)

    monkeypatch.setattr(batch, "dispatch", interrupted)
    assert m.main(["batch", "briefs.json", "--repo", "."]) == 130
    assert capsys.readouterr().err == ""
