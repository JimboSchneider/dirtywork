"""A batch that starts from an earlier run's work, and its set up (issue #110)."""
from __future__ import annotations

import os

import pytest

import dirtywork.__main__ as m
from dirtywork import batch, batch_plan, rundir

from .batch_helpers import SHELL, batch_on_stub
from .test_main import _host_repo

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def test_an_earlier_run_is_snapshotted_once(tmp_path):
    with batch_on_stub(tmp_path) as stub:
        code, first, err = stub.run([SHELL + "echo x > new.txt"])
        assert code == 0, err
        slug = first["runs"][0]["slug"]
        code, report, err = stub.run(["a", "b"], "--name", "again", "--branch-from", "@" + slug)
        assert code == 0, err
        assert err.count("snapshot ") == 1
        one, two = report["runs"]
        assert one["base_commit"] == two["base_commit"] != first["runs"][0]["base_commit"]
        assert [r["branch_from_run"] for r in stub.records() if r["batch"] == "again"] == [slug] * 2


@pytest.mark.parametrize("error,refused", [
    (m.PreflightFailure("no snapshot"), True),
    (OSError("disk full"), True),
    (KeyboardInterrupt(), False),
])
def test_a_failed_set_up_leaves_no_folder(tmp_path, monkeypatch, error, refused):
    monkeypatch.setattr(rundir, "BATCHES_DIR", tmp_path / "batches")

    def fail(*a):
        raise error

    monkeypatch.setattr(m, "_resolve_branch_from", fail)
    plan = batch_plan.Plan("links", tmp_path, tmp_path / "batches" / "links",
                           [batch_plan.Job(1, "t", "model", ["run"])], ["@earlier"])
    with pytest.raises(batch_plan.Refused if refused else KeyboardInterrupt):
        batch._set_up(plan)
    assert not plan.folder.exists()


def test_windows_is_refused(monkeypatch, capsys):
    monkeypatch.setattr(batch.os, "name", "nt")
    assert batch.dispatch(None) == 2
    assert "does not run on Windows" in capsys.readouterr().err


def test_set_up_keeps_the_worktrees_out_of_git(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "BATCHES_DIR", tmp_path / "batches")
    repo = _host_repo(tmp_path)
    batch._set_up(batch_plan.Plan("links", repo, tmp_path / "batches" / "links", [], []))
    assert ".worktrees/" in (repo / ".git" / "info" / "exclude").read_text()
