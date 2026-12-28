"""export_worktree_state says how `runs export <slug>` finds the run's worktree."""
import itertools
from pathlib import Path

import pytest

from dirtywork import runs
from dirtywork.resume import EXPORT_ACCEPTS, export_worktree_state, stash_dir_for
from dirtywork.sandbox import RunArtifacts
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401


def _run(wt, **over):
    data = {"worktree": str(wt), "volume": "dw-slug1-work"}
    data.update(over)
    return data


def _wt(tmp_path):
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /x\n")
    return wt


def test_missing(tmp_path):
    assert export_worktree_state(_run(tmp_path / "nope"), "slug1") == "missing"


def test_missing_worktree_key_reads_as_the_current_directory(tmp_path, monkeypatch):
    (tmp_path / ".git").write_text("gitdir: /x\n")
    monkeypatch.chdir(tmp_path)
    assert export_worktree_state({}, "s") == "pristine"


def test_pristine(tmp_path):
    assert export_worktree_state(_run(_wt(tmp_path)), "slug1") == "pristine"


def test_occupied_first_run(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    assert export_worktree_state(_run(wt), "slug1") == "occupied"


def test_occupied_when_the_resume_export_is_ok(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    assert export_worktree_state(_run(wt, resumed_from="s0", export_status="ok"), "slug1") == "occupied"


def test_prior(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    assert export_worktree_state(_run(wt, resumed_from="s0", export_status="n/a"), "slug1") == "prior"


def test_stash_blocked(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    stash_dir_for(wt, "slug1").mkdir()
    assert export_worktree_state(_run(wt, resumed_from="s0"), "slug1") == "stash-blocked"


def test_oserror_when_the_worktree_cannot_be_listed(tmp_path, monkeypatch):
    wt = _wt(tmp_path)

    def boom(self):
        raise PermissionError("denied")
    monkeypatch.setattr(Path, "iterdir", boom)
    with pytest.raises(OSError):
        export_worktree_state(_run(wt), "slug1")


def test_the_stash_folder_is_named_from_the_slug_argument_not_from_run_json(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    stash_dir_for(wt, "arg-slug").mkdir()
    run = _run(wt, resumed_from="s0", slug="json-slug")
    assert export_worktree_state(run, "arg-slug") == "stash-blocked"
    assert export_worktree_state(run, "json-slug") == "prior"


def test_accepted_states():
    assert set(EXPORT_ACCEPTS) == {"pristine", "prior"}


@pytest.mark.parametrize("pristine,resumed_from,status,stash", list(itertools.product(
    [True, False], [None, "s0"], ["n/a", "ok", None, "export_failed: x"], [False, True])))
def test_cmd_export_gets_past_the_worktree_checks_exactly_when_accepted(
        tmp_path, repo, monkeypatch, pristine, resumed_from, status, stash):
    over = {}
    if resumed_from:
        over["resumed_from"] = resumed_from
    if status is not None:
        over["export_status"] = status
    exported = []
    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch,
                          lambda cfg, **kw: exported.append(1) or RunArtifacts(export_status="ok"), **over)
    if not pristine:
        (wt / "x.txt").write_text("x")
    if stash:
        stash_dir_for(wt, "slug1").mkdir()
    state = export_worktree_state(runs.rundir.read_run_json(run_dir), "slug1")
    if pristine:
        expected = "pristine"
    elif resumed_from and status != "ok":
        expected = "stash-blocked" if stash else "prior"
    else:
        expected = "occupied"
    assert state == expected
    runs.cmd_export(_export_args("slug1"))
    assert bool(exported) == (state in EXPORT_ACCEPTS)
