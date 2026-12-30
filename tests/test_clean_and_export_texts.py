"""Issue #237 and issue #238, stack review: the status after an export of a killed run, the text that
says what --force does, the stash folders `runs clean` takes, and the two ways on for a first run."""
from __future__ import annotations

import json
import shutil

import pytest

from dirtywork import runs
from dirtywork.resume import find_stashes, finish_by_hand_note, occupied_ways_on, stash_dir_for
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.platform_helpers import storable
from tests.test_clean_keeps_unexported_volume import _args, _setup
from tests.test_export_finishes_interrupted_resume import _exporting, _prior
from tests.test_export_lock_and_index import _env
from tests.test_resume_refuses_unexported_run import _resume_through_main
from tests.test_runs import FakeCaptured, _export_args, _git, repo  # noqa: F401


def in_use(slug="slug1"):
    return (f"If docker says that the volume is in use, first remove the leftover containers with "
            f"'docker rm -f dw-{slug} dw-{slug}-export'")


def test_the_in_use_advice_names_both_containers(tmp_path):
    assert docker_args.container_name("slug1") == "dw-slug1"
    assert docker_args.export_container_name("slug1") == "dw-slug1-export"
    assert in_use() in finish_by_hand_note(tmp_path, "slug1", "dw-slug1-work")
    assert in_use() not in finish_by_hand_note(tmp_path, "slug1", None)
    assert occupied_ways_on("slug1", "dw-slug1-work").endswith(in_use())


# ---- the status after an export of a run left "running" ----


def _end(run_dir, status):
    events = [{"event": "run_start"}, {"event": "run_end", "status": status}]
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))


def _record(run_dir):
    return json.loads((run_dir / "run.json").read_text())


def _failing(cfg, **kw):
    return RunArtifacts(export_status="export_failed: docker broke")


@pytest.mark.parametrize("end,good,failed", [
    (None, "interrupted", "interrupted"), ("completed", "completed", "export_failed"),
    ("export_failed", "completed", "export_failed"), ("max_turns", "max_turns", "max_turns")])
@pytest.mark.parametrize("export_fn", [None, _failing], ids=["good", "failed"])
def test_a_run_left_running_takes_its_real_end_and_then_the_export_result(
        tmp_path, repo, monkeypatch, end, good, failed, export_fn):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, export_fn, status="running")
    if end:
        _end(run_dir, end)
    runs.cmd_export(_export_args("slug1"))
    record = _record(run_dir)
    assert record["status"] == (failed if export_fn else good)
    assert record["export_status"] == ("export_failed: docker broke" if export_fn else "ok")


def test_a_killed_completed_run_keeps_one_status_over_two_failed_exports(tmp_path, repo, monkeypatch):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, _failing, status="running")
    _end(run_dir, "completed")
    for _ in range(2):
        runs.cmd_export(_export_args("slug1"))
        assert _record(run_dir)["status"] == "export_failed"


@pytest.mark.parametrize("status", ["", None])
@pytest.mark.parametrize("export_fn,after", [(None, "completed"), (_failing, "export_failed")],
                         ids=["good", "failed"])
def test_an_empty_or_missing_status_is_handled_as_before(tmp_path, repo, monkeypatch, status, export_fn,
                                                         after):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, export_fn, status=status)
    if status is None:
        record = _record(run_dir)
        del record["status"]
        (run_dir / "run.json").write_text(json.dumps(record))
    _end(run_dir, "max_turns")  # not asked: the status was not "running"
    runs.cmd_export(_export_args("slug1"))
    assert _record(run_dir)["status"] == after


def test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch, _failing, status="running",
                          branch="dirtywork/slug1", task="t", model="m")
    (wt / ".git").write_text(f"gitdir: {repo / '.git' / 'worktrees' / wt.name}\n")
    assert runs.cmd_export(_export_args("slug1")) == 1
    monkeypatch.setattr(runs.export, "export_run", _exporting())
    assert runs.cmd_export(_export_args("slug1")) == 0
    capsys.readouterr()
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


# ---- what --force says it does ----

SKIPS = "skips the check that keeps a volume with no finished export"
LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"


def _removes(wt):
    return f"removes the worktree {wt} with any uncommitted changes in it"


def _deletes(*stashes):
    return f"deletes {', '.join(str(p) for p in stashes)} beside the worktree"


def _kept_dir_line(run_dir, does):
    return f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed (--force {does})"


def _kept_stash(stash, *, forced_too):
    tail = "first, because --force deletes it too" if forced_too else "before you delete it"
    return (f"kept-stash: {stash}: kept -- worktree was not removed. It can hold the only copy of a run's "
            f"work: look at it or move it {tail}")


def _stash(wt, slug):
    path = stash_dir_for(wt, slug)
    path.mkdir()
    (path / "a.txt").write_text(slug)
    return path


def _clean(capsys, **kw):
    rc = runs.cmd_clean(_args("slug1", **kw))
    return rc, capsys.readouterr().out.splitlines()


def test_force_text_names_every_stash_folder_it_would_delete(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    own, other = _stash(wt, "slug1"), _stash(wt, "other")
    rc, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, {_removes(wt)}, and {_deletes(own, other)}{LOOK}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=True) in out
    assert rc == 1 and own.exists() and other.exists()


def test_force_text_of_a_resumed_run_does_not_name_the_worktree(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", resumed_by="newer")
    own, other = _stash(wt, "slug1"), _stash(wt, "other")
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_deletes(own)}{LOOK}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=False) in out


def test_force_text_without_worktree_or_stash_names_the_check_only(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", resumed_by="newer")
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, SKIPS) in out


def test_dead_running_refusal_names_the_stash(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", status="running",
                      host_pid=999999)
    own = _stash(wt, "slug1")
    _, out = _clean(capsys)
    assert out[0].endswith(f"(--force confirms the cleanup; it {SKIPS}, {_removes(wt)}, and {_deletes(own)}{LOOK})")


# ---- the stash folders of other runs ----


def test_force_keeps_other_runs_stash_when_the_worktree_stays(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok", resumed_by="newer")
    own, other = _stash(wt, "slug1"), _stash(wt, "newer")
    rc, out = _clean(capsys, force=True)
    assert f"removed-stash: {own}" in out and f"removed-stash: {other}" not in out
    assert _kept_stash(other, forced_too=False) in out
    assert other.exists() and not own.exists() and not run_dir.exists() and rc == 0


def test_force_stopped_by_docker_names_the_stash_and_says_fix_that_first(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], FakeCaptured(1, b"Cannot connect to the Docker daemon"))
    own = _stash(wt, "slug1")
    _, out = _clean(capsys, force=True)
    assert _kept_stash(own, forced_too=True) in out
    assert (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"-- fix that first, then re-run") in out


# ---- the two ways on for a first run with files in its worktree ----


def _refusal_of_export(wt):
    return (f"error: worktree {wt} is not empty (it holds more than the .git file); "
            f"the export refuses to overwrite work already on disk")


def test_export_of_a_first_run_with_files_gives_both_ways_on(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == (f"{_refusal_of_export(wt)}. "
                                       f"{occupied_ways_on('slug1', 'dw-slug1-work')}\n")
    assert [c[:2] for c in calls] == [["volume", "inspect"]] and (wt / "old.txt").exists()


def test_export_of_a_first_run_with_files_and_no_volume_says_what_to_keep(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch,
                    volume_reply=FakeCaptured(1, b"Error: No such volume: dw-slug1-work"))
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    err = capsys.readouterr().err
    assert "does not exist -- nothing to export" in err and f"Keep what is in worktree {wt}" in err
    assert "docker volume rm" not in err


def test_export_of_an_exported_run_with_files_keeps_the_short_refusal(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, export_status="ok")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _refusal_of_export(wt) + "\n"
    assert calls == []


# ---- what --force does to the worktree ----


def test_force_text_names_the_worktree_without_a_stash(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_removes(wt)}{LOOK}") in out


def test_force_text_and_stash_line_when_the_worktree_is_gone(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    other = _stash(wt, "other")
    shutil.rmtree(wt)
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_deletes(other)}{LOOK}") in out
    assert _kept_stash(other, forced_too=True) in out


def test_force_text_of_a_worktree_dirtywork_does_not_manage(tmp_path, repo, monkeypatch, capsys):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                           worktree=str(elsewhere))
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, SKIPS) in out


@pytest.mark.parametrize("why", ["dirty", "commits", "unknown", "dead"])
def test_every_line_that_asks_for_force_says_what_it_removes(tmp_path, repo, monkeypatch, capsys, why):
    extra = {"unknown": {"base_commit": None},
             "dead": {"status": "running", "host_pid": 999999}}.get(why, {})
    wt, _, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok", **extra)
    if why == "dirty":
        (wt / "new.txt").write_text("x")
    if why == "commits":
        _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "--allow-empty", "-m", "w")
    own = _stash(wt, "slug1")
    rc, out = _clean(capsys)
    line = next(text for text in out if "pass --force" in text)
    end = "" if why == "dead" else ")"
    goes = {"commits": "deletes branch dirtywork/slug1, which has 1 commit(s) beyond base ",
            "unknown": "deletes branch dirtywork/slug1, whose commits beyond the base commit could not be "
                       "counted"}.get(why)
    takes = f"{_removes(wt)}, and {_deletes(own)}"
    if goes:
        if why == "commits":
            goes += _git(repo, "rev-parse", "HEAD").stdout.strip()[:7]
        takes = f"{_removes(wt)}, {goes}, and {_deletes(own)}"
    assert line.endswith(f"; it {takes}{LOOK}{end}") and SKIPS not in line
    assert rc == 1 and own.exists()


def test_a_dead_run_that_force_takes_nothing_from_gets_the_short_line(tmp_path, repo, monkeypatch, capsys):
    _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok", resumed_by="newer",
           status="running", host_pid=999999)
    _, out = _clean(capsys)
    assert out == ["skip: 'slug1': status is 'running' with a dead host process -- pass --force to "
                   "confirm cleanup"]


# ---- docker does not remove the volume ----

IN_USE = b"Error response from daemon: remove dw-slug1-work: volume is in use - [abc]\n"


def test_skip_volume_line_carries_dockers_reply_and_the_note(tmp_path, repo, monkeypatch, capsys):
    _, _, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok")
    fake.script(["volume", "rm"], FakeCaptured(1, IN_USE))
    rc, out = _clean(capsys)
    assert (f"skip-volume: 'dw-slug1-work': docker did not remove it: {IN_USE.decode().strip()}. "
            f"{in_use()}") in out
    assert rc == 1


def test_export_warning_for_a_volume_that_stays_has_the_note(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    inner = runs.docker_cli.run
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: (
        FakeCaptured(1, IN_USE) if argv[:2] == ["volume", "rm"] else inner(argv, timeout)))
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (f"docker volume dw-slug1-work could not be removed; remove it with: docker volume rm "
            f"dw-slug1-work. {in_use()}\n") in capsys.readouterr().err


def test_the_volume_is_looked_into_with_the_runs_own_image(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", image="mine:1")
    shutil.rmtree(wt)
    _, out = _clean(capsys)
    assert any(("docker volume inspect dw-slug1-work && "
               "docker run --rm -v dw-slug1-work:/work:ro mine:1 ls -la /work") in text for text in out)


# ---- a worktree name that reads as a glob pattern ----


@pytest.mark.parametrize("name,like", [("dw-[a]", "dw-a"), ("dw-a?", "dw-ab"), ("dw-a*", "dw-abc"),
                                       ("a[31m]*?", "a3xx")])
def test_stashes_are_found_beside_a_worktree_with_such_a_name(tmp_path, name, like):
    worktree = tmp_path / storable(name)
    stash = stash_dir_for(worktree, "s1")
    stash.mkdir()
    stash_dir_for(tmp_path / like, "s1").mkdir()  # another worktree's, which the pattern would take
    assert find_stashes(worktree) == [stash]
