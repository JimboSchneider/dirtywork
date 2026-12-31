"""Issue #237 and issue #238: a Docker run whose worker never started, and what `runs clean` says
about a later run's work, a branch with commits, a leftover export container and a missing volume."""
from __future__ import annotations

import contextlib
import json
import os
import shutil
import subprocess

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import (ResumeError, check_resumable, continued_runs, later_run_in_worktree, load_prior_run,
                              occupied_ways_on, stash_dir_for, worker_never_started)
from dirtywork.sandbox import docker_args
from tests.docker_fakes import _fail, _ok
from tests.test_clean_keeps_unexported_volume import _args, _setup, _volume_rms
from tests.test_runs import _export_args, _git, repo  # noqa: F401

LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"
MAY_GO = "this run may be removed with 'dirtywork runs clean slug1 --force'"


def _transcript(run_dir, *events):
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps({"event": e}) + "\n" for e in events))


def _run(tmp_path, repo, monkeypatch, slug="slug1", *, events=(), **extra):
    extra.setdefault("export_status", "n/a")
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, slug, task="t", model="m", **extra)
    _transcript(run_dir, *events)
    return wt, run_dir, fake


def _sibling(tmp_path, slug, wt, *, events=("run_start",), **extra):
    """Another run's record that shares the worktree."""
    run_dir = tmp_path / "runs" / slug
    run_dir.mkdir(parents=True, exist_ok=True)
    data = {"slug": slug, "worktree": str(wt), "volume": f"dw-{slug}-work", "status": "interrupted",
            "sandbox": "docker", "export_status": "n/a", **extra}
    (run_dir / "run.json").write_text(json.dumps(data))
    _transcript(run_dir, *events)
    return run_dir


def _resumed(tmp_path, repo, monkeypatch, **extra):
    """Run slug1, resumed from `old`, whose work is in the worktree; slug1's worker never started."""
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, resumed_from="old", started="2026-01-02", **extra)
    _sibling(tmp_path, "old", wt, export_status="ok", started="2026-01-01", resumed_by="slug1")
    (wt / "work.txt").write_text("work of old\n")
    return wt, run_dir, fake


def _refused(run_dir):
    with pytest.raises(ResumeError) as e:
        check_resumable(load_prior_run(run_dir))
    return str(e.value)


def _export(slug, capsys):
    assert runs.cmd_export(_export_args(slug)) == 2
    return capsys.readouterr().err


def _clean(capsys, slug="slug1", force=False):
    rc = runs.cmd_clean(_args(slug, force=force))
    return rc, capsys.readouterr().out


# ---- the predicate ----


@pytest.mark.parametrize("write, never", [
    (lambda p: None, False),                                        # missing
    (lambda p: p.mkdir(), False),                                   # cannot be read
    (lambda p: p.write_bytes(b"\xff\xfe\n"), False),                # cannot be read
    (lambda p: p.write_text(""), True),
    (lambda p: p.write_text('{"event": "sandbox_reset"}\n\n'), True),
    (lambda p: p.write_text('{"event": "sandbox_reset"}\n{"event": "run_e'), False),
    (lambda p: p.write_bytes(b"\0\0\0"), False),
    (lambda p: p.write_text("5\n"), False),
    (lambda p: p.write_text('{"event": "run_start"}\n'), False),
    (lambda p: p.write_text('{"event": "assistant"}\n'), False),
    (lambda p: p.write_text('{"event": "tool_result"}\n'), False),
])
def test_never_started_means_a_transcript_that_proves_it(tmp_path, write, never):
    write(tmp_path / "transcript.jsonl")
    assert worker_never_started(tmp_path, {"volume": "v", "export_status": "n/a"}) is never


@pytest.mark.parametrize("run", [{"volume": "v", "export_status": "ok"}, {"export_status": "n/a"}])
def test_a_finished_export_or_no_volume_is_not_the_never_started_state(tmp_path, run):
    _transcript(tmp_path)
    assert not worker_never_started(tmp_path, run)


# ---- resume and runs export ----


def test_resume_and_export_of_a_first_run_say_to_start_a_new_one_without_docker(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch)
    before = (run_dir / "run.json").read_text()
    said = "the worker of run slug1 never started, so there is nothing to resume or export; start a new run"
    assert _refused(run_dir) == said
    assert _export("slug1", capsys) == f"error: {said}\n"
    assert fake.calls == []
    assert (run_dir / "run.json").read_text() == before
    assert [p.name for p in wt.iterdir()] == [".git"]


def test_resume_and_export_of_a_resumed_run_name_the_earlier_run(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    said = ("the worker of run slug1 never started; the worktree may hold the work of run old or of a "
            "later run; resume run old instead")
    assert _refused(run_dir) == said
    assert _export("slug1", capsys) == f"error: {said}\n"
    assert fake.calls == []
    assert (wt / "work.txt").read_text() == "work of old\n"
    assert not stash_dir_for(wt, "slug1").exists()


def test_with_the_earlier_record_gone_the_way_on_is_branch_from(tmp_path, repo, monkeypatch):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, resumed_from="gone")
    (wt / "work.txt").write_text("x")
    assert _refused(run_dir).endswith("the record of run gone is missing, so start a new run with "
                                      "--branch-from @slug1")


def test_a_later_run_with_work_in_the_worktree_is_the_one_to_resume(tmp_path, repo, monkeypatch):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "later", wt, export_status="ok", started="2026-01-03")
    assert _refused(run_dir) == ("the worker of run slug1 never started; the worktree may hold the work "
                                 "of run later; resume run later instead")


def test_an_empty_worktree_is_not_said_to_hold_work(tmp_path, repo, monkeypatch):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    (wt / "work.txt").unlink()
    assert _refused(run_dir) == "the worker of run slug1 never started; resume run old instead"


@pytest.mark.parametrize("make", [_run, _resumed])
def test_export_with_the_worktree_gone_names_no_run_to_resume(tmp_path, repo, monkeypatch, capsys, make):
    wt, run_dir, fake = make(tmp_path, repo, monkeypatch)
    _git(repo, "worktree", "remove", "--force", str(wt))
    assert _export("slug1", capsys) == (f"error: the worker of run slug1 never started, and worktree {wt} "
                                        f"is missing\n")
    with pytest.raises(ResumeError, match="is missing; nothing to resume"):
        check_resumable(load_prior_run(run_dir))
    assert fake.calls == []


@pytest.mark.parametrize("extra, later", [
    ({}, None), ({"status": "running", "host_pid": "me"}, "b"), ({"export_status": "ok"}, "b"),
    ({"status": "running", "host_pid": "me", "host_start": "another start"}, None)])
def test_a_run_that_never_started_brought_no_work_in(tmp_path, extra, later):
    wt = tmp_path / "wt"
    if extra.get("host_pid"):
        extra = dict(extra, host_pid=os.getpid())
    _sibling(tmp_path, "b", wt, events=(), started="2026-01-02", **extra)
    a = {"worktree": str(wt), "started": "2026-01-01", "resumed_by": "b"}
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


# ---- an export that was cut off after the worker never started: the work is in the stash ----

MOVE_BACK = ("Move everything in the stash back into the worktree; where a file is in both places and "
             "differs, keep the one from the stash")


@pytest.mark.parametrize("owner", ["slug1", "other"])
def test_with_a_stash_of_a_run_that_never_started_every_text_says_to_move_it_back(
        tmp_path, repo, monkeypatch, capsys, owner):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    if owner != "slug1":
        _sibling(tmp_path, owner, wt, events=(), started="2026-01-03")
    stash = stash_dir_for(wt, owner)
    stash.mkdir()
    (wt / "work.txt").rename(stash / "work.txt")
    for text in (_refused(run_dir), _export("slug1", capsys)):
        assert str(stash) in text and MOVE_BACK in text
        assert "runs export" not in text and "Compare" not in text
        assert text.count("never started") <= 1
    assert fake.calls == []
    rc, out = _clean(capsys)
    assert rc == 1 and MOVE_BACK in out and _volume_rms(fake) == []
    assert (stash / "work.txt").exists() and wt.exists()


def test_a_stash_of_a_run_that_started_still_gets_the_compare_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "other", wt, started="2026-01-01T12")  # before slug1: only its stash decides
    stash_dir_for(wt, "slug1").mkdir()
    stash_dir_for(wt, "other").mkdir()
    text = _export("slug1", capsys)
    assert "Run `dirtywork runs export other` first" in text and "Compare the stash" in text
    assert MOVE_BACK not in text and "runs export slug1" not in text


def test_a_stash_is_not_put_over_the_work_of_a_run_exported_after_it(tmp_path, repo, monkeypatch, capsys):
    """killed and slug1 were both resumed from old. The export of slug1, which never started, was cut off
    with old's files in the stash; after that killed was exported into the worktree."""
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    prior = {**json.loads((run_dir / "run.json").read_text()), "volume": "dw-killed-work"}
    killed = _sibling(tmp_path, **{**prior, "slug": "killed", "wt": wt, "export_status": "ok",
                                   "started": "2026-01-01T12", "exported_at": "2026-01-03"})
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (wt / "work.txt").rename(stash / "work.txt")
    (wt / "work.txt").write_text("work of killed\n")
    for text in (_refused(killed), _refused(run_dir), _export("slug1", capsys), _clean(capsys)[1]):
        assert str(stash) in text and "Compare the stash with the worktree" in text
        assert MOVE_BACK not in text and "runs export" not in text
    assert fake.calls and _volume_rms(fake) == []


# ---- runs clean ----


def _copy_of(earlier=None):
    holds = (f"a copy, maybe a part, of what was in the worktree after run {earlier}" if earlier
             else "only a copy of the repository")
    return f"the worker of this run never started, so this volume can hold {holds}"


def test_a_plain_clean_keeps_the_volume_of_a_first_run_that_never_started(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch)
    rc, out = _clean(capsys)
    assert rc == 1
    assert f"skip-volume: 'dw-slug1-work': {_copy_of()}; {MAY_GO}\n" in out
    assert "runs export" not in out
    assert _volume_rms(fake) == [] and run_dir.exists() and wt.exists()
    rc, out = _clean(capsys, force=True)
    assert rc == 0, out
    assert len(_volume_rms(fake)) == 1 and not run_dir.exists()


def test_with_files_in_the_worktree_of_such_a_run_the_advice_is_to_look_first(tmp_path, repo, monkeypatch, capsys):
    wt, _, fake = _run(tmp_path, repo, monkeypatch)
    (wt / "mine.txt").write_text("put there by hand\n")
    rc, out = _clean(capsys)
    assert rc == 1 and _volume_rms(fake) == []
    assert f"{_copy_of()}; {MAY_GO}, but the worktree is not empty: look at it or move it first\n" in out


@pytest.mark.parametrize("run_between", [False, True])
def test_clean_of_a_resumed_run_that_never_started_says_to_resume_the_earlier_one(
        tmp_path, repo, monkeypatch, capsys, run_between):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    if run_between:  # old was resumed twice: the work in the worktree and in the volume is the first resume's
        _sibling(tmp_path, "between", wt, export_status="ok", started="2026-01-01T12", ended="2026-01-01T13")
    rc, out = _clean(capsys)
    assert rc == 1 and _volume_rms(fake) == []
    assert (f"{_copy_of('old')}; the worktree may hold the work of run old or of a later run; resume run "
            f"old instead\n") in out
    assert "removes the worktree" not in out and "deletes branch" not in out
    assert (wt / "work.txt").exists()


@pytest.mark.parametrize("status", ["interrupted", "running"])
def test_with_the_worktree_gone_the_volume_is_kept_and_can_be_looked_into(
        tmp_path, repo, monkeypatch, capsys, status):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch, status=status, host_pid=999999)
    _git(repo, "worktree", "remove", "--force", str(wt))
    rc, out = _clean(capsys)
    assert rc == 1 and _volume_rms(fake) == [] and run_dir.exists()
    assert f"{_copy_of('old')}. The worktree is gone" in out
    assert "docker volume inspect dw-slug1-work && docker run --rm -v dw-slug1-work:/work:ro" in out
    assert "resume run" not in out and "may be removed" not in out


def test_a_dead_run_that_never_started_is_not_sent_to_export(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, status="running", host_pid=999999)
    rc, out = _clean(capsys)
    assert (f"skip: 'slug1': status is 'running' with a dead host process; docker volume "
            f"dw-slug1-work still exists: {_copy_of()}; {MAY_GO} (--force "
            f"confirms the cleanup; it skips the check") in out
    assert "runs export" not in out and _volume_rms(fake) == []


def test_run_json_is_read_again_under_the_lock(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",))

    @contextlib.contextmanager
    def an_export_finished_first(_run_dir):
        data = json.loads((run_dir / "run.json").read_text())
        (run_dir / "run.json").write_text(json.dumps(dict(data, export_status="ok")))
        yield

    monkeypatch.setattr(runs.rundir, "export_lock", an_export_finished_first)
    rc, out = _clean(capsys)
    assert rc == 0, out
    assert len(_volume_rms(fake)) == 1


def test_a_dead_run_without_a_volume_keeps_the_word_about_files_in_the_worktree(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",), status="running",
                             host_pid=999999)
    fake.script(["volume", "inspect"], _fail(b"Error: No such volume: dw-slug1-work"))
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    (wt / "work.txt").write_text("x")
    rc, out = _clean(capsys)
    assert f"What is in worktree {wt} may be the only full copy of a run's work" in out


# ---- what happens to the branch: one answer for the text and for the deletion ----


def _branch(tmp_path, repo, monkeypatch, case):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    data = json.loads((run_dir / "run.json").read_text())
    fate = "removes"
    if case in ("gone", "absent", "in-use", "foreign"):
        _git(repo, "worktree", "remove", "--force", str(wt))
        fate = "gone"
    elif case in ("deleted-by-hand", "not-a-repo", "no-list"):  # git still lists the worktree
        shutil.rmtree(wt)
        fate = "gone"
    if case == "absent":
        _git(repo, "branch", "-D", "dirtywork/slug1")
    elif case == "in-use":
        _git(repo, "worktree", "add", str(tmp_path / "elsewhere"), "dirtywork/slug1")
    elif case == "foreign":
        _git(repo, "branch", "mine")
        data["branch"] = "mine"
    elif case == "switched":
        _git(wt, "checkout", "-b", "dirtywork/another")
    elif case == "not-a-repo":
        data["repo"] = str(run_dir)
    elif case == "no-list":
        monkeypatch.setattr(runs, "_worktree_branches", lambda repo: (None, ""))
    return data, fate


@pytest.mark.parametrize("case, decision, why", [
    ("there", "delete", None),
    ("gone", "delete", None),
    ("deleted-by-hand", "delete", None),
    ("not-a-repo", "leave", "cannot list worktrees"),
    ("no-list", "leave", "cannot list worktrees"),
    ("absent", "absent", None),
    ("in-use", "leave", "still checked out in a worktree"),
    ("foreign", "leave", "not a dirtywork/* branch -- left alone"),
    ("switched", "leave", "not the branch checked out"),
])
def test_what_a_clean_does_with_the_branch(tmp_path, repo, monkeypatch, case, decision, why):
    data, fate = _branch(tmp_path, repo, monkeypatch, case)
    got, said = runs._branch_fate(data, fate)
    assert got == decision
    assert said is None if why is None else why in said


def test_a_branch_that_does_not_exist_does_not_stop_a_clean(tmp_path, repo, monkeypatch, capsys):
    data, _ = _branch(tmp_path, repo, monkeypatch, "absent")
    assert "branch" not in runs._force_does(data, "slug1", guarded=False)
    rc, out = _clean(capsys)
    assert rc == 0, out
    assert "absent-branch: 'dirtywork/slug1': already gone\n" in out


def test_a_branch_git_does_not_delete_is_left_with_gits_reason(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    _git(repo, "worktree", "lock", str(wt))  # so that `git worktree prune` keeps its entry
    shutil.rmtree(wt)
    rc, out = _clean(capsys)
    assert rc == 1 and run_dir.exists()
    line = next(line for line in out.splitlines() if line.startswith("skip-branch: 'dirtywork/slug1': "))
    assert wt.name in line


@pytest.mark.parametrize("status", ["interrupted", "running"])
def test_clean_and_force_texts_name_the_later_run(tmp_path, repo, monkeypatch, capsys, status):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), resumed_from="old",
                          status=status, host_pid=999999, started="2026-01-01")
    _sibling(tmp_path, "later", wt, export_status="ok", started="2026-01-03")
    (wt / "c.txt").write_text("c")
    rc, out = _clean(capsys)
    assert rc == 1
    assert "the worktree as it is: it may hold the work of run later" in out
    assert f"removes the worktree {wt}, which may hold the work of run later, with any" in out


def test_the_force_text_names_the_branch_and_its_commits(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), status="running",
                          host_pid=999999)
    base = _git(wt, "rev-parse", "HEAD").stdout.strip()
    (wt / "a.txt").write_text("a")
    _git(wt, "add", "a.txt")
    _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "snapshot")
    said = f"deletes branch dirtywork/slug1, which has 1 commit(s) beyond base {base[:7]}"
    rc, out = _clean(capsys)
    assert said in out and LOOK in out


@pytest.mark.parametrize("labels_match", [True, False])
def test_clean_removes_only_its_own_leftover_export_container(
        tmp_path, repo, monkeypatch, capsys, labels_match):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    slug = "slug1" if labels_match else "other"
    fake.script(["inspect"], _ok(f"{slug}\t{docker_args.repo_label(repo)}".encode()))
    rc, out = _clean(capsys)
    assert rc == 0, out
    removed = ["rm", "-f", "dw-slug1-export"] in [c[0] for c in fake.calls]
    assert removed is labels_match
    assert ("removed-container: dw-slug1-export" in out) is labels_match


def test_clean_waits_for_an_export_in_progress(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",))
    with rundir.export_lock(run_dir):
        rc, out = _clean(capsys, force=True)
    assert rc == 1
    assert ("skip: another 'runs export' or a 'runs clean' of 'slug1' is in progress; "
            "wait for it to finish\n") in out
    assert fake.calls == [] and run_dir.exists() and wt.exists()


@pytest.mark.parametrize("answer, said", [
    (_fail(b"Error: No such volume: dw-slug1-work"),
     "docker volume dw-slug1-work does not exist, so there is nothing to export"),
    (_fail(b"Cannot connect to the Docker daemon"),
     "docker cannot be asked whether volume dw-slug1-work still exists (Cannot connect to the Docker "
     "daemon). Try again when docker answers"),
])
def test_a_dead_run_gets_no_volume_advice_without_a_volume(tmp_path, repo, monkeypatch, capsys,
                                                           answer, said):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",), status="running",
                             host_pid=999999)
    fake.script(["volume", "inspect"], answer)
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    rc, out = _clean(capsys)
    assert rc == 1 and said in out
    assert "docker run" not in out and "runs export" not in out


def test_a_run_whose_files_cannot_be_read_is_skipped_and_kept(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch)

    def unreadable(run_dir):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(runs.rundir, "export_lock", unreadable)
    rc, out = _clean(capsys, force=True)
    assert rc == 1 and "skip: 'slug1': cannot clean: [Errno 13] Permission denied" in out
    assert _volume_rms(fake) == [] and run_dir.exists() and wt.exists()


@pytest.mark.parametrize("then, sentence", [
    ("", "(do not delete it) and run 'dirtywork runs export s'; or"),
    (" and then resume", "(do not delete it), run 'dirtywork runs export s' and then resume; or"),
])
def test_the_two_ways_on_read_as_a_sentence(then, sentence):
    assert sentence in occupied_ways_on("s", "v", then)


@pytest.mark.parametrize("failure, why", [
    (subprocess.CompletedProcess([], 128, "", "fatal: not a git repository\n"),
     "cannot list worktrees (fatal: not a git repository)"),
    (OSError("no git here"), "cannot list worktrees (no git here)"),
    (subprocess.CompletedProcess([], 1, "", ""), "cannot list worktrees"),
])
def test_a_clean_says_why_git_cannot_list_the_worktrees(tmp_path, repo, monkeypatch, failure, why):
    data, fate = _branch(tmp_path, repo, monkeypatch, "gone")
    real_run = subprocess.run

    def run(argv, *args, **kwargs):
        if "worktree" not in argv:
            return real_run(argv, *args, **kwargs)
        if isinstance(failure, Exception):
            raise failure
        return failure

    monkeypatch.setattr(runs.subprocess, "run", run)
    assert runs._branch_fate(data, fate) == ("leave", why)
    assert runs._worktree_checked_out_branch(data["repo"], data["worktree"]) is None


# ---- a resume that never started leaves the earlier run its work (issue #278) ----


def test_clean_of_a_resume_that_never_started_keeps_the_earlier_runs_work(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    rc, out = _clean(capsys, force=True)
    assert rc == 0, out
    assert (f"kept-worktree: '{wt}': it holds the work of run old, and the worker of this run never started -- "
            f"run `dirtywork runs clean old` to remove what is left\n") in out
    assert (wt / "work.txt").exists() and _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert len(_volume_rms(fake)) == 1 and not run_dir.exists()
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] is None


def test_the_mark_goes_to_the_resume_that_did_the_work(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "between", wt, export_status="ok", started="2026-01-01T12", ended="2026-01-01T13")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (wt / "work.txt").exists()
    assert "it holds the work of run between" in out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] == "between"


@pytest.mark.parametrize("extra", [{"sandbox": "none", "volume": None, "container": None}, {"export_status": "ok"}],
                         ids=["host-mode", "exported"])
def test_every_kind_of_failed_resume_gives_the_worktree_back(tmp_path, repo, monkeypatch, capsys, extra):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch, **extra)
    _sibling(tmp_path, "also-failed", wt, events=("run_end",), started="2026-01-03", resumed_from="old", **extra)
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (wt / "work.txt").exists(), out
    assert "it holds the work of run old" in out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] is None


def test_what_a_failed_resume_moved_aside_is_kept(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch)
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (wt / "work.txt").rename(stash / "work.txt")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (stash / "work.txt").exists(), out
    assert f"kept-stash: {stash}: kept" in out and "removed-stash" not in out


@pytest.mark.parametrize("cleaned, gone", [("old", None), ("old", "slug1"), ("slug1", "old")])
@pytest.mark.parametrize("by_hand", [True, False], ids=["worktree-gone", "worktree-clean"])
def test_a_plain_clean_does_not_delete_what_a_failed_resume_moved_aside(tmp_path, repo, monkeypatch, capsys,
                                                                        cleaned, gone, by_hand):
    wt, _, _ = _run(tmp_path, repo, monkeypatch, resumed_from="old", started="2026-01-02", export_status="ok")
    _sibling(tmp_path, "old", wt, sandbox="none", volume=None, started="2026-01-01", repo=str(repo),
             branch="dirtywork/slug1", base_commit=_git(repo, "rev-parse", "HEAD").stdout.strip())
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (stash / "work.txt").write_text("work of old\n")
    if by_hand:
        shutil.rmtree(wt)
    if gone:
        shutil.rmtree(tmp_path / "runs" / gone)
    rc, out = _clean(capsys, cleaned)
    assert rc == 1 and (stash / "work.txt").exists() and (tmp_path / "runs" / cleaned).exists(), out
    assert f"skip-stash: '{stash}': " in out and "removed-stash" not in out and not wt.exists()
    rc, out = _clean(capsys, cleaned, force=True)
    assert rc == 0 and not stash.exists() and f"removed-stash: {stash}" in out


@pytest.mark.parametrize("transcript", ["", None, '{"event": "run_end"}\n{"eve', '{"event": "run_start"}\n'],
                         ids=["empty", "missing", "cut-off", "started"])
def test_a_plain_clean_does_not_delete_the_stash_of_an_unfinished_export(tmp_path, repo, monkeypatch, capsys,
                                                                         transcript):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, resumed_from="old", started="2026-01-02", volume=None)
    if transcript is None:
        (run_dir / "transcript.jsonl").unlink()
    else:
        (run_dir / "transcript.jsonl").write_text(transcript)
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    shutil.rmtree(wt)
    rc, out = _clean(capsys)
    assert rc == 1 and stash.exists() and f"skip-stash: '{stash}': " in out, out


def test_a_plain_clean_takes_the_stash_of_a_resume_that_worked(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), resumed_from="old", export_status="ok")
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    shutil.rmtree(wt)
    rc, out = _clean(capsys)
    assert rc == 0 and not stash.exists() and f"removed-stash: {stash}" in out


def test_a_failed_resume_is_not_cleaned_while_another_one_runs(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "next", wt, events=(), status="running", host_pid=os.getpid(), resumed_from="old")
    rc, out = _clean(capsys, force=True)
    assert rc == 1 and run_dir.exists() and "run next is running in it" in out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] == "slug1"


def test_a_transcript_nested_too_deep_does_not_stop_a_clean(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, _ = _run(tmp_path, repo, monkeypatch, export_status="ok", resumed_from="gone")
    (run_dir / "transcript.jsonl").write_text("[" * 200_000 + "\n")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not run_dir.exists(), out


def test_a_resume_takes_over_from_the_runs_behind_a_failed_one(tmp_path):
    runs_dir, wt = tmp_path / "runs", tmp_path / "wt"
    _sibling(tmp_path, "a", wt)
    _sibling(tmp_path, "b", wt, resumed_from="a")
    _sibling(tmp_path, "failed", wt, events=("run_end",), resumed_from="b")
    _sibling(tmp_path, "again", wt, events=("run_end",), resumed_from="failed")
    assert [d.name for d in continued_runs(runs_dir / "again")] == ["again", "failed", "b"]
    assert continued_runs(None) == []
    _sibling(tmp_path, "failed", wt, events=("run_end",), resumed_from="again")
    assert [d.name for d in continued_runs(runs_dir / "again")] == ["again", "failed"]
    _sibling(tmp_path, "failed", wt, events=("run_end",), resumed_from="../elsewhere")
    assert [d.name for d in continued_runs(runs_dir / "again")] == ["again", "failed"]


def test_a_resume_that_worked_still_takes_the_worktree_with_it(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not wt.exists(), out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] == "slug1"


def test_with_the_worktree_gone_the_branch_of_the_earlier_run_stays(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _git(repo, "worktree", "remove", "--force", str(wt))
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not run_dir.exists(), out
    assert f"kept-worktree: '{wt}': already gone, but the branch stays: it can hold commits of run old, and" in out
    assert _git(repo, "branch", "--list", "dirtywork/slug1").stdout


def test_with_no_other_record_left_force_removes_the_worktree(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, resumed_from="old")
    rc, out = _clean(capsys)
    assert f"removes the worktree {wt}, which may hold the work of run old or of a later run, with any" in out
    rc, out = _clean(capsys, force=True)
    assert rc == 0, out
    assert not wt.exists() and not run_dir.exists()


def test_clean_leaves_a_worktree_that_a_live_run_uses(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    _sibling(tmp_path, "starting", wt, events=(), status="running", host_pid=os.getpid(), resumed_from="slug1")
    rc, out = _clean(capsys, force=True)
    assert rc == 1 and wt.exists() and run_dir.exists()
    assert f"skip-worktree: '{wt}': run starting is running in it; wait for it or stop it\n" in out


@pytest.mark.parametrize("extra", [{"status": "running", "host_pid": 999999}, {"status": "completed", "host_pid": "me"}],
                         ids=["dead", "ended"])
def test_a_run_that_is_over_does_not_stop_a_clean(tmp_path, repo, monkeypatch, capsys, extra):
    wt, _, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    extra = dict(extra, host_pid=os.getpid() if extra["host_pid"] == "me" else extra["host_pid"])
    _sibling(tmp_path, "over", wt, **extra)
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not wt.exists(), out


def test_a_mark_that_names_another_run_stays(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch)
    old = _sibling(tmp_path, "old", wt, export_status="ok", started="2026-01-01", resumed_by="cleaned-since")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (wt / "work.txt").exists(), out
    assert json.loads((old / "run.json").read_text())["resumed_by"] == "cleaned-since"
