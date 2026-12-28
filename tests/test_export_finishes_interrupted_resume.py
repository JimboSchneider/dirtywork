"""M1-W6 commit 3: `runs export` can finish an interrupted resume (the worktree holds the prior export)."""
from __future__ import annotations

import json
import os
import shutil
import sys
import time

import pytest

from dirtywork import runs
from dirtywork.resume import (check_resumable, later_run_in_worktree, load_prior_run, preflight_run_worktree,
                              ResumeError, stash_dir_for)
from dirtywork.sandbox import RunArtifacts, export
from tests.test_export_lock_and_index import _env
from tests.test_resume import _stash_text
from tests.test_runs import FakeCaptured, _docker_run_json, _export_args, repo  # noqa: F401


def move_out_text(slug="slug1"):
    return (f"Docker volume dw-{slug}-work still exists and may hold the work of '{slug}'. Move everything "
            f"except the .git file out of the worktree to a place you keep (do not delete it), then run this "
            f"command again")


def kept_notice(kept):
    return (f"earlier content of the worktree is at {kept}. Compare it with the export, then move it to "
            f"a place you keep, outside {kept.parent}: resume, snapshot and --branch-from refuse while it is "
            f"there, and `runs clean` can delete it")


def _later_refusal(later, wt, slug="slug1"):
    return (f"error: run '{later}' was started in worktree {wt}, or exported into it, after '{slug}' was "
            f"started, so the files there may be the work of '{later}', and this command will not replace "
            f"them. If '{later}' is still running, wait for it first. {move_out_text(slug)}\n")


def _prior(wt):
    (wt / "old.txt").write_text("prior")
    (wt / "sub").mkdir()
    (wt / "sub" / "deep.txt").write_text("deep")


def _prior_is_back(wt, slug="slug1"):
    return ((wt / "old.txt").read_text() == "prior" and (wt / "sub" / "deep.txt").read_text() == "deep"
            and not stash_dir_for(wt, slug).exists())


def _exporting(seen=None):
    def fn(cfg, *, worktree, **kw):
        if seen is not None:
            seen.append(sorted(p.name for p in worktree.iterdir()))
        (worktree / "new.txt").write_text("exported")
        return RunArtifacts(export_status="ok")
    return fn


def test_interrupted_resume_is_finished_and_the_prior_content_is_kept_in_the_stash(tmp_path, repo, monkeypatch, capsys):
    seen = []
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _exporting(seen), resumed_from="prev", export_status="export_failed: x")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 0
    out = capsys.readouterr().out
    aside = stash_dir_for(wt, "slug1")
    assert seen == [[".git"]]
    assert (wt / "new.txt").read_text() == "exported" and not (wt / "old.txt").exists()
    assert (aside / "old.txt").read_text() == "prior" and (aside / "sub" / "deep.txt").read_text() == "deep"
    notice, exported = kept_notice(aside), f"exported 'slug1' into {wt}"
    assert notice in out.splitlines() and exported in out.splitlines()
    assert out.index(notice) < out.index(exported)


def test_failed_export_in_stash_mode_puts_the_prior_content_back(tmp_path, repo, monkeypatch, capsys):
    def failing(cfg, *, worktree, **kw):
        (worktree / "partial.txt").write_text("x")
        return RunArtifacts(export_status="export_failed: too many files")

    wt, run_dir, calls = _env(tmp_path, repo, monkeypatch, failing, resumed_from="prev")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 1
    assert "error: export failed:" in capsys.readouterr().err
    assert _prior_is_back(wt) and not (wt / "partial.txt").exists()
    assert not any(c[:2] == ["volume", "rm"] for c in calls)
    assert "exported_at" not in (run_dir / "run.json").read_text()


def test_interrupt_in_stash_mode_puts_the_prior_content_back(tmp_path, repo, monkeypatch):
    def interrupted(cfg, *, worktree, **kw):
        (worktree / "partial.txt").write_text("x")
        raise KeyboardInterrupt

    wt, _, _ = _env(tmp_path, repo, monkeypatch, interrupted, resumed_from="prev")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 130
    assert _prior_is_back(wt) and not (wt / "partial.txt").exists()


@pytest.mark.parametrize("run_json", [{}, {"resumed_from": "prev", "export_status": "ok"}])
def test_other_runs_with_content_in_the_worktree_are_refused_unchanged(tmp_path, repo, monkeypatch, capsys, run_json):
    # Regression guard: not a resume, or a resume whose export already finished.
    wt, _, calls = _env(tmp_path, repo, monkeypatch, **run_json)
    _prior(wt)
    calls.clear()
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert f"error: worktree {wt} is not empty (it holds more than the .git file); " in capsys.readouterr().err
    assert _prior_is_back(wt) and calls == []


def test_existing_stash_is_refused_and_nothing_is_moved(tmp_path, repo, monkeypatch, capsys):
    ran = []
    wt, _, calls = _env(tmp_path, repo, monkeypatch, lambda cfg, **kw: ran.append(1), resumed_from="prev")
    _prior(wt)
    aside = stash_dir_for(wt, "slug1")
    aside.mkdir()
    (aside / "mine.txt").write_text("keep")
    assert runs.cmd_export(_export_args("slug1")) == 2
    err = capsys.readouterr().err
    assert (f"error: worktree {wt} is not empty and earlier content of it is also at {aside}; "
            f"this command will not merge or replace either. {move_out_text()}\n") == err
    assert (wt / "old.txt").read_text() == "prior" and (aside / "mine.txt").read_text() == "keep"
    assert ran == [] and not any(c[:2] == ["volume", "rm"] for c in calls)


def test_failed_export_warns_when_the_prior_content_cannot_be_moved_back(tmp_path, repo, monkeypatch, capsys):
    def failing(cfg, *, worktree, **kw):
        return RunArtifacts(export_status="export_failed: too many files")

    def cannot_restore(worktree, aside):
        raise OSError("disk on fire")

    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch, failing, resumed_from="prev")
    _prior(wt)
    monkeypatch.setattr(runs.export, "restore_worktree_content", cannot_restore)
    assert runs.cmd_export(_export_args("slug1")) == 1
    err = capsys.readouterr().err
    aside = stash_dir_for(wt, "slug1")
    assert f"warning: the worktree's earlier content could not be moved back from {aside}: disk on fire" in err
    assert "error: export failed: export_failed: too many files" in err
    assert json.loads((run_dir / "run.json").read_text())["export_status"] == "export_failed: too many files"


def test_interrupt_with_a_move_back_that_fails_warns_and_returns_130(tmp_path, repo, monkeypatch, capsys):
    def interrupted(cfg, *, worktree, **kw):
        raise KeyboardInterrupt

    def cannot_restore(worktree, aside):
        raise OSError("disk on fire")

    wt, _, _ = _env(tmp_path, repo, monkeypatch, interrupted, resumed_from="prev")
    _prior(wt)
    monkeypatch.setattr(runs.export, "restore_worktree_content", cannot_restore)
    assert runs.cmd_export(_export_args("slug1")) == 130
    aside = stash_dir_for(wt, "slug1")
    err = capsys.readouterr().err
    assert f"warning: the worktree's earlier content could not be moved back from {aside}: disk on fire\n" in err
    assert err.splitlines()[-1].startswith("interrupted: 'runs export' of 'slug1' did not finish.")


def _failing_renames(monkeypatch, failures):
    """os.rename raises failures[n] on its n-th call (from 1); every other call really renames."""
    real, calls = os.rename, []

    def rename(src, dst):
        calls.append(src)
        if len(calls) in failures:
            raise failures[len(calls)]
        real(src, dst)

    monkeypatch.setattr(export.os, "rename", rename)
    return calls


def _to_stash(tmp_path):
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /x\n")
    _prior(wt)
    return wt, stash_dir_for(wt, "slug1")


@pytest.mark.parametrize("error", [OSError("disk on fire"), KeyboardInterrupt()], ids=["oserror", "ctrl-c"])
def test_a_stash_that_fails_half_way_is_undone(tmp_path, monkeypatch, error):
    wt, aside = _to_stash(tmp_path)
    _failing_renames(monkeypatch, {2: error})
    with pytest.raises(type(error)) as raised:
        export.stash_worktree_content(wt, aside)
    assert raised.value is error
    assert _prior_is_back(wt) and not aside.exists()


def test_a_stash_undo_that_fails_too_raises_the_first_error_and_loses_nothing(tmp_path, monkeypatch):
    wt, aside = _to_stash(tmp_path)
    first = OSError("first")
    calls = _failing_renames(monkeypatch, {2: first, 3: OSError("second")})
    with pytest.raises(OSError) as raised:
        export.stash_worktree_content(wt, aside)
    assert raised.value is first and len(calls) == 3  # the third is the undo
    in_both = sorted(p.name for p in [*wt.iterdir(), *aside.iterdir()])
    assert in_both == [".git", "old.txt", "sub"] and len(list(aside.iterdir())) == 1


def test_stash_never_reuses_a_folder(tmp_path):
    # regression guard
    wt, aside = _to_stash(tmp_path)
    aside.mkdir()
    (aside / "old.txt").write_text("older stash")
    with pytest.raises(FileExistsError):
        export.stash_worktree_content(wt, aside)
    assert (wt / "old.txt").read_text() == "prior" and (aside / "old.txt").read_text() == "older stash"


@pytest.mark.parametrize("kind", ["folder", "symlink"])
def test_stash_leaves_only_a_regular_git_file(tmp_path, kind):
    # regression guard
    wt, aside = tmp_path / "wt", tmp_path / "aside"
    wt.mkdir()
    if kind == "folder":
        (wt / ".git").mkdir()
    else:
        (tmp_path / "gitfile").write_text("gitdir: /x")
        (wt / ".git").symlink_to(tmp_path / "gitfile")
    export.stash_worktree_content(wt, aside)
    assert os.listdir(aside) == [".git"] and os.listdir(wt) == []
