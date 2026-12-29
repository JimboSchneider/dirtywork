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
            f"started, so the worktree may hold the work of run {later}, and this command will not replace "
            f"what is there. If '{later}' is still running, wait for it first. {move_out_text(slug)}\n")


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
    assert _prior_is_back(wt)
    # only a run with no finished export has a volume to ask about
    assert calls == ([] if run_json else [["volume", "inspect", "dw-slug1-work"]])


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


def _other_run(tmp_path, repo, wt, slug, day, **over):
    _docker_run_json(tmp_path / "runs", slug, repo, wt, started=_day(day), **over)


def _day(n):
    return f"2026-01-0{n}T00:00:00+00:00"


def _move_out(wt, to):
    to.mkdir()
    for entry in wt.iterdir():
        if entry.name != ".git":
            entry.rename(to / entry.name)


# slug1 is B (day 2). Each case: what B records, the other runs (slug, day, run.json), and the run to name.
LATER_RUNS = {
    "B->C": ({"resumed_from": "A", "resumed_by": "C"}, [("C", 3, {"resumed_from": "slug1"})], "C"),
    "A->B,A->C": ({"resumed_from": "A"},
                  [("A", 1, {"resumed_by": "C"}), ("C", 3, {"resumed_from": "A"})], "C"),
    "A->Y,A->B,Y->R": ({"resumed_from": "A"},
                       [("A", 1, {"resumed_by": "slug1"}), ("Y", 1, {"resumed_from": "A", "resumed_by": "R"}),
                        ("R", 4, {"resumed_from": "Y"})], "R"),
    "first-run-B->C": ({"resumed_by": "C"}, [("C", 3, {"resumed_from": "slug1"})], "C"),
    "B->C->D": ({"resumed_from": "A", "resumed_by": "C"},
                [("C", 3, {"resumed_from": "slug1", "resumed_by": "D"}), ("D", 4, {"resumed_from": "C"})],
                "D"),
    "C-record-gone": ({"resumed_from": "A", "resumed_by": "C"}, [], "C"),
    "Y-exported-after-B-started": (
        {"resumed_from": "A"},
        [("Y", 1, {"resumed_from": "A", "export_status": "ok", "exported_at": _day(3)})], "Y"),
    "C-ended-after-B-started": (
        {"resumed_from": "A"},
        [("C", 1, {"resumed_from": "A", "export_status": "ok", "ended": _day(3)})], "C"),
    "C-finished-without-end-times": (
        {"resumed_from": "A"}, [("C", 3, {"resumed_from": "A", "export_status": "ok"})], "C"),
}


@pytest.mark.parametrize("stash", [False, True])
@pytest.mark.parametrize("own,others,later", LATER_RUNS.values(), ids=LATER_RUNS)
def test_a_later_run_in_the_worktree_blocks_the_export_until_the_content_is_moved_out(
        tmp_path, repo, monkeypatch, capsys, own, others, later, stash):
    seen = []
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _exporting(seen), started=_day(2), **own)
    for slug, day, over in others:
        _other_run(tmp_path, repo, wt, slug, day, **over)
    _prior(wt)
    aside = stash_dir_for(wt, "slug1")
    if stash:
        aside.mkdir()
        (aside / "mine.txt").write_text("keep")
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _later_refusal(later, wt)
    assert sorted(p.name for p in wt.iterdir()) == [".git", "old.txt", "sub"]
    assert aside.exists() == stash and (not stash or (aside / "mine.txt").read_text() == "keep")
    assert seen == [] and not any(c[:2] == ["volume", "rm"] for c in calls)
    _move_out(wt, tmp_path / "safe")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (wt / "new.txt").read_text() == "exported"


def test_work_exported_after_a_resume_started_blocks_that_resume(tmp_path, repo, monkeypatch, capsys):
    # slug1 is A, B resumed it; neither export finished and the worktree is empty
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), started=_day(1), resumed_by="B")
    _other_run(tmp_path, repo, wt, "B", 2, resumed_from="slug1")
    assert runs.cmd_export(_export_args("slug1")) == 0
    capsys.readouterr()
    assert runs.cmd_export(_export_args("B")) == 2
    assert capsys.readouterr().err == _later_refusal("slug1", wt, slug="B")


def test_an_export_after_moving_out_blocks_the_export_of_the_next_resume(tmp_path, repo, monkeypatch, capsys):
    # A finished, slug1 is B = resume of A, C = resume of B; B and C did not finish their exports
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), started=_day(2),
                    resumed_from="A", resumed_by="C")
    _other_run(tmp_path, repo, wt, "A", 1, export_status="ok", resumed_by="slug1")
    _other_run(tmp_path, repo, wt, "C", 3, resumed_from="slug1")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    _move_out(wt, tmp_path / "safe")
    assert runs.cmd_export(_export_args("slug1")) == 0
    capsys.readouterr()
    assert runs.cmd_export(_export_args("C")) == 2
    assert capsys.readouterr().err == _later_refusal("slug1", wt, slug="C")


def test_a_later_run_does_not_change_the_refusal_after_a_finished_export(tmp_path, repo, monkeypatch, capsys):
    # regression guard
    wt, _, calls = _env(tmp_path, repo, monkeypatch, resumed_from="A", resumed_by="C", export_status="ok")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == (
        f"error: worktree {wt} is not empty (it holds more than the .git file); "
        f"the export refuses to overwrite work already on disk\n")
    assert calls == []


def test_an_earlier_run_in_the_worktree_does_not_block(tmp_path, repo, monkeypatch):
    # regression guard
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), started=_day(3), resumed_from="A")
    _other_run(tmp_path, repo, wt, "A", 1, export_status="ok", ended=_day(2), exported_at=_day(2))
    _other_run(tmp_path, repo, wt, "Y", 2, export_status="export_failed: x", ended=_day(4))
    _other_run(tmp_path, repo, tmp_path / "elsewhere", "Z", 9)
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 0


def test_later_run_in_worktree_names_the_last_one_that_came_in_later(tmp_path, repo):
    runs_dir, wt = tmp_path / "runs", tmp_path / "wt"
    run = {"worktree": str(wt), "started": _day(2)}
    _other_run(tmp_path, repo, wt, "slug1", 9)        # itself
    _other_run(tmp_path, repo, wt, "earlier", 1)
    _other_run(tmp_path, repo, wt, "same-time", 2)
    _other_run(tmp_path, repo, "", "no-worktree", 9)
    _docker_run_json(runs_dir, "undated", repo, wt)
    for slug, text in (("garbled", "{"), ("a-list", "[]")):
        (runs_dir / slug).mkdir()
        (runs_dir / slug / "run.json").write_text(text)
    assert later_run_in_worktree(runs_dir, run, "slug1") is None
    assert later_run_in_worktree(runs_dir, {**run, "resumed_by": "gone"}, "slug1") == "gone"
    assert later_run_in_worktree(runs_dir, {**run, "worktree": ""}, "slug1") is None
    _other_run(tmp_path, repo, wt, "z-first", 3)
    _other_run(tmp_path, repo, wt, "a-last", 4)
    assert later_run_in_worktree(runs_dir, {**run, "resumed_by": "z-first"}, "slug1") == "a-last"
    _docker_run_json(runs_dir, "number", repo, wt, started=5)
    assert later_run_in_worktree(runs_dir, run, "slug1") == "number"  # compared as text, no TypeError
    assert later_run_in_worktree(runs_dir, {"worktree": str(wt)}, "slug1") == "number"  # no start: oldest
    assert later_run_in_worktree(runs_dir, {**run, "started": 5}, "slug1") is None


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0 or sys.version_info >= (3, 14),
                    reason="needs a folder that cannot be entered; from 3.14 exists() hides that")
def test_a_run_folder_that_cannot_be_entered_ends_in_one_line(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    _other_run(tmp_path, repo, wt, "locked", 1)
    locked = tmp_path / "runs" / "locked"
    locked.chmod(0)
    try:
        assert runs.cmd_export(_export_args("slug1")) == 2
    finally:
        locked.chmod(0o700)
    err = capsys.readouterr().err
    assert err.startswith(f"error: cannot check worktree {wt}: ") and err.count("\n") == 1
    assert calls == []


def test_a_missing_worktree_is_refused_before_docker_is_asked(tmp_path, repo, monkeypatch, capsys):
    # regression guard
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    shutil.rmtree(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == f"error: worktree {wt} is missing; nothing to export into\n"
    assert calls == []


# the case with neither content nor stash is a regression guard
@pytest.mark.parametrize("content", [False, True], ids=["pristine", "non-empty"])
@pytest.mark.parametrize("stash", [False, True], ids=["no-stash", "stash"])
def test_absent_volume_says_what_to_keep(tmp_path, repo, monkeypatch, capsys, content, stash):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, resumed_from="prev",
                        volume_reply=FakeCaptured(1, b"[]\nError: No such volume: dw-slug1-work"))
    if content:
        _prior(wt)
    aside = stash_dir_for(wt, "slug1")
    if stash:
        aside.mkdir()
    before = sorted(p.name for p in wt.iterdir())
    expected = ("error: volume 'dw-slug1-work' does not exist -- nothing to export (it may already have been "
                "removed by 'runs clean')")
    if content:
        expected += f". Keep what is in worktree {wt}: it may be the only full copy of a run's work"
    if stash:
        too = " too" if content else ""
        expected += f". Keep {aside}{too}: it holds earlier content of the worktree"
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == expected + "\n"
    assert sorted(p.name for p in wt.iterdir()) == before and aside.exists() == stash
    assert [c[:2] for c in calls] == [["volume", "inspect"]]


def test_unreachable_docker_is_not_reported_as_a_missing_volume(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch, volume_reply=FakeCaptured(1, b"[]\nCannot connect"))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: Cannot connect\n"


def test_a_missing_docker_program_is_reported_as_a_query_that_failed(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)

    def nobin(argv, timeout=None):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(runs.docker_cli, "run", nobin)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: docker\n"


@pytest.mark.parametrize("failures,left", [({2: OSError("disk on fire")}, False),
                                           ({2: OSError("disk on fire"), 3: OSError("again")}, True)],
                         ids=["undone", "part-left"])
def test_content_that_cannot_be_moved_aside_ends_in_one_line(
        tmp_path, repo, monkeypatch, capsys, failures, left):
    seen = []
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _exporting(seen), resumed_from="prev")
    _prior(wt)
    aside = stash_dir_for(wt, "slug1")
    _failing_renames(monkeypatch, failures)
    assert runs.cmd_export(_export_args("slug1")) == 2
    expected = ("error: the worktree's earlier content could not be moved aside: disk on fire. Nothing was "
                "exported and docker volume dw-slug1-work is kept")
    if left:
        expected += f". Part of that content is still in {aside}"
    assert capsys.readouterr().err == expected + "\n"
    assert seen == [] and not any(c[:2] == ["volume", "rm"] for c in calls)
    assert aside.exists() == left and (left or _prior_is_back(wt))


@pytest.mark.parametrize("refusal", ["volume-absent", "no-image"])
def test_a_resumed_run_refused_before_the_export_leaves_the_worktree_alone(
        tmp_path, repo, monkeypatch, refusal):
    # regression guard
    reply = FakeCaptured(1, b"Error: No such volume: dw-slug1-work") if refusal == "volume-absent" else None
    wt, _, _ = _env(tmp_path, repo, monkeypatch, resumed_from="prev", volume_reply=reply)
    if refusal == "no-image":
        def cannot_resolve(image, **kw):
            raise runs.docker_cli.DockerError("no image")

        monkeypatch.setattr(runs.docker_cli, "resolve_image", cannot_resolve)
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert sorted(p.name for p in wt.iterdir()) == [".git", "old.txt", "sub"]
    assert not stash_dir_for(wt, "slug1").exists()


def test_after_a_good_export_the_stash_is_to_be_compared_and_moved(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch, _exporting(), resumed_from="prev",
                          branch="dirtywork/slug1", task="t", model="m")
    (wt / ".git").write_text(f"gitdir: {repo / '.git' / 'worktrees' / wt.name}\n")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 0
    aside = stash_dir_for(wt, "slug1")
    assert kept_notice(aside) in capsys.readouterr().out.splitlines()
    prior = load_prior_run(run_dir)
    with pytest.raises(ResumeError) as raised:
        check_resumable(prior)
    assert str(raised.value) == _stash_text(wt, aside, "resuming")
    with pytest.raises(ResumeError) as raised:
        preflight_run_worktree(prior, action="snapshot")
    assert str(raised.value) == _stash_text(wt, aside, "snapshotting")


@pytest.mark.skipif(sys.platform == "win32", reason="no time.tzset")
def test_exported_at_is_utc_in_any_time_zone(tmp_path, repo, monkeypatch):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    monkeypatch.setenv("TZ", "Etc/GMT+6")
    time.tzset()
    try:
        assert runs.cmd_export(_export_args("slug1")) == 0
    finally:
        monkeypatch.undo()
        time.tzset()
    assert json.loads((run_dir / "run.json").read_text())["exported_at"].endswith("+00:00")
