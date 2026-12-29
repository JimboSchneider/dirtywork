"""`runs clean` keeps the docker volume of a run with no finished export."""
from __future__ import annotations

import argparse
import json

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import occupied_ways_on, stash_dir_for
from dirtywork.sandbox import docker_args, export

from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _docker_run_json, _export_args, _git, repo  # noqa: F401

_MISSING = object()
OLD_DEAD = "skip: 'slug1': status is 'running' with a dead host process -- pass --force to confirm cleanup"


def _args(slug=None, all=False, force=False):
    return argparse.Namespace(slug=slug, all=all, keep_transcript=False, force=force)


def _docker(monkeypatch, repo, slug, volume_exists=True):
    fake = FakeDocker()
    label = f"{slug}\t{docker_args.repo_label(repo)}".encode()
    if volume_exists:
        fake.script(["volume", "inspect"], _ok(label))
    else:
        fake.script(["volume", "inspect"], _fail(b"Error: No such volume: x"))
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    return fake


def _setup(tmp_path, repo, monkeypatch, slug, *, volume_exists=True, **extra):
    """A finished docker run with a pristine worktree (the repo's only commit is empty)."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / f"dw-{slug}"
    _git(repo, "worktree", "add", "-b", f"dirtywork/{slug}", str(wt), "HEAD")
    run_dir = tmp_path / "runs" / slug
    run_dir.mkdir(parents=True, exist_ok=True)
    data = {"status": "interrupted", "sandbox": "docker", "slug": slug, "repo": str(repo),
            "worktree": str(wt), "branch": f"dirtywork/{slug}", "container": None,
            "base_commit": _git(repo, "rev-parse", "HEAD").stdout.strip(),
            "volume": f"dw-{slug}-work"}
    data.update(extra)
    data = {k: v for k, v in data.items() if v is not _MISSING}
    (run_dir / "run.json").write_text(json.dumps(data))
    return wt, run_dir, _docker(monkeypatch, repo, slug, volume_exists)


def _volume_rms(fake):
    return [c for c in fake.calls if c[0][:2] == ["volume", "rm"]]


def _head(slug, status):
    return (f"run.json records no finished export (export status: {status}), "
            f"so this volume may hold the only copy of the work")


def _t1(slug, status):
    return f"{_head(slug, status)} -- run 'dirtywork runs export {slug}' first"


def _t2(slug, status):
    return (f"{_head(slug, status)}, but 'dirtywork runs export {slug}' would refuse "
            f"because the worktree is not empty. {occupied_ways_on(slug, f'dw-{slug}-work')}")


def _t4(slug, status):
    return (f"{_head(slug, status)}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to "
            f"export into; the volume can be looked into with 'docker volume inspect dw-{slug}-work && "
            f"docker run --rm -v dw-{slug}-work:/work:ro {docker_args.DEFAULT_IMAGE} ls -la /work'")


def _t3(slug, status):
    return (f"{_head(slug, status)}, and 'dirtywork runs export {slug}' would refuse the worktree "
            f"as it is -- run it to see why")


def _t5(slug, status, later="newer"):
    return (f"{_head(slug, status)}, and 'dirtywork runs export {slug}' would refuse the worktree as it is: "
            f"it may hold the work of run {later} -- run it to see what to move")


def _skip(text, slug="slug1"):
    return f"skip-volume: 'dw-{slug}-work': {text}"


def _first(slug, status):
    return _skip(_t1(slug, status), slug)


def _second(slug, status):
    return _skip(_t2(slug, status), slug)


def _third(slug, status):
    return _skip(_t3(slug, status), slug)


SKIPS = "skips the check that keeps a volume with no finished export"
LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"


def _removes(wt):
    return f"removes the worktree {wt} with any uncommitted changes in it"


def _does(wt):
    return f"{SKIPS}, and {_removes(wt)}{LOOK}"


def _kept_dir(run_dir, does):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force {does})")


def _old_kept_dir(run_dir):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"-- fix that first, then re-run")


def _dead(volume_text, does):
    return (f"skip: 'slug1': status is 'running' with a dead host process; docker volume "
            f"dw-slug1-work still exists: {volume_text} (--force confirms "
            f"the cleanup; it {does})")


def _check_kept(run_dir, wt, fake, capsys, rc, expected, does=None):
    out = capsys.readouterr().out.splitlines()
    assert expected in out
    assert any(line.startswith("kept-worktree: ") for line in out)
    assert _kept_dir(run_dir, does or _does(wt)) in out
    assert not any("re-run with --force" in line for line in out)
    assert _volume_rms(fake) == []
    assert wt.exists() and run_dir.exists()
    assert rc == 1


@pytest.mark.parametrize("extra, status", [
    ({"export_status": "n/a"}, "n/a"),
    ({"export_status": _MISSING}, "not recorded"),
    ({"export_status": ""}, "not recorded"),
    ({"export_status": "export_failed: tar broke"}, "export_failed: tar broke"),
])
def test_unexported_pristine_volume_is_kept(tmp_path, repo, monkeypatch, capsys, extra, status):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", **extra)
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _first("slug1", status))


def test_resume_with_prior_content_gets_the_first_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               resumed_from="old")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _first("slug1", "n/a"))


def test_resume_with_its_stash_present_gets_the_third_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               resumed_from="old")
    (wt / "work.txt").write_text("x")
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _third("slug1", "n/a") in out and any(line.startswith("kept-stash: ") for line in out)
    assert f"and deletes {stash} beside the worktree" in out[-1]
    assert _volume_rms(fake) == [] and wt.exists() and run_dir.exists() and rc == 1


def test_late_window_gets_the_second_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _second("slug1", "n/a"))


def test_late_window_of_a_run_a_later_run_resumed_names_that_run(tmp_path, repo, monkeypatch,
                                                                       capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               resumed_by="newer")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _skip(_t5("slug1", "n/a")), SKIPS)


def test_missing_worktree_says_it_is_gone_and_the_volume_can_be_read_by_hand(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               worktree=str(tmp_path / "gone"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _skip(_t4("slug1", "n/a")) in out
    assert _kept_dir(run_dir, SKIPS) in out
    assert _volume_rms(fake) == []
    assert run_dir.exists() and rc == 1


def test_unreadable_worktree_gets_the_third_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")

    def boom(path):
        raise PermissionError("denied")
    monkeypatch.setattr(export, "worktree_is_pristine", boom)
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"))


@pytest.mark.parametrize("worktree", [None, _MISSING, ""])
def test_no_worktree_recorded_gets_the_third_text(tmp_path, repo, monkeypatch, capsys, worktree):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               worktree=worktree)
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _third("slug1", "n/a") in out
    assert _kept_dir(run_dir, SKIPS) in out
    assert _volume_rms(fake) == []
    assert run_dir.exists() and rc == 1


def test_a_volume_with_another_runs_labels_is_not_called_this_runs_only_copy(tmp_path, repo, monkeypatch,
                                                                             capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], _ok(b"other\tother"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert "skip-volume: 'dw-slug1-work': labels do not match this run -- never touching it" in out
    assert not any("only copy of the work" in line for line in out)
    assert _volume_rms(fake) == [] and rc == 1


def test_force_removes_the_unexported_volume(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    rc = runs.cmd_clean(_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "removed-volume: dw-slug1-work" in out
    assert "skip" not in out
    assert len(_volume_rms(fake)) == 1
    assert not wt.exists() and not run_dir.exists()
    assert rc == 0


def test_exported_volume_is_removed_without_force(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok")
    rc = runs.cmd_clean(_args("slug1"))
    assert "removed-volume: dw-slug1-work" in capsys.readouterr().out
    assert len(_volume_rms(fake)) == 1
    assert not run_dir.exists()
    assert rc == 0


def test_absent_volume_of_an_unexported_run_is_not_a_skip(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", volume_exists=False,
                               export_status="n/a")
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out
    assert "absent-volume" in out and "skip" not in out
    assert "kept-run-dir" not in out and "re-run with --force" not in out
    assert not run_dir.exists()
    assert rc == 0


def test_docker_down_on_an_unexported_run_prints_the_new_kept_run_dir_line(tmp_path, repo, monkeypatch,
                                                                         capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], _fail(b"Cannot connect to the Docker daemon"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert "skip-volume: 'dw-slug1-work': cannot inspect: Cannot connect to the Docker daemon" in out
    assert _kept_dir(run_dir, _does(wt)) in out
    assert _old_kept_dir(run_dir) not in out
    assert rc == 1


def test_foreign_container_next_to_the_kept_volume_prints_the_new_line(tmp_path, repo, monkeypatch,
                                                                       capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               container="dw-slug1")
    fake.script(["inspect"], _ok(b"other\tother"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert "skip-container: 'dw-slug1': labels do not match this run -- never touching it" in out
    assert _first("slug1", "n/a") in out
    assert _kept_dir(run_dir, _does(wt)) in out
    assert _old_kept_dir(run_dir) not in out
    assert rc == 1


def test_absent_volume_and_a_dirty_worktree_print_the_new_line(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", volume_exists=False,
                               export_status="n/a")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert (f"skip-worktree: '{wt}': has uncommitted changes (pass --force to remove anyway; it "
            f"{_removes(wt)}{LOOK})") in out
    assert _kept_dir(run_dir, _does(wt)) in out
    assert _old_kept_dir(run_dir) not in out
    assert rc == 1


def test_exported_run_with_a_skip_prints_the_old_line(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", volume_exists=False,
                               export_status="ok")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert not any("(--force " in line and "kept-run-dir" in line for line in out)
    assert rc == 1


def test_force_with_a_skip_prints_the_old_line(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], _fail(b"Cannot connect to the Docker daemon"))
    rc = runs.cmd_clean(_args("slug1", force=True))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert not any("(--force " in line and "kept-run-dir" in line for line in out)
    assert rc == 1


@pytest.mark.parametrize("state, text", [
    ("pristine", _t1), ("prior", _t1), ("occupied", _t2), ("occupied-resumed", _t5),
    ("stash-blocked", _t3), ("missing", _t4), ("none", _t3)])
def test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text(
        tmp_path, repo, monkeypatch, capsys, state, text):
    extra = {"resumed_from": "old"} if state in ("prior", "stash-blocked") else {}
    if state == "occupied-resumed":
        extra["resumed_by"] = "newer"
    if state == "missing":
        extra["worktree"] = str(tmp_path / "gone")
    if state == "none":
        extra["worktree"] = None
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", status="running",
                               host_pid=999999, export_status="n/a", **extra)
    if state in ("prior", "stash-blocked", "occupied", "occupied-resumed"):
        (wt / "work.txt").write_text("x")
    if state == "stash-blocked":
        stash_dir_for(wt, "slug1").mkdir()
    rc = runs.cmd_clean(_args("slug1"))
    does = _does(wt)
    if state in ("occupied-resumed", "missing", "none"):
        does = SKIPS
    if state == "stash-blocked":
        does = (f"{SKIPS}, {_removes(wt)}, and deletes {stash_dir_for(wt, 'slug1')} beside the "
                f"worktree{LOOK}")
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
    assert _volume_rms(fake) == [] and run_dir.exists()
    assert rc == 1


def test_dead_running_run_with_force_is_removed(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", status="running",
                               host_pid=999999, export_status="n/a")
    rc = runs.cmd_clean(_args("slug1", force=True))
    assert "removed-volume: dw-slug1-work" in capsys.readouterr().out
    assert not run_dir.exists() and rc == 0


@pytest.mark.parametrize("extra", [{"volume": None}, {"export_status": "ok"}])
def test_dead_running_run_without_the_risk_keeps_the_old_refusal(tmp_path, repo, monkeypatch, capsys, extra):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", status="running",
                               host_pid=999999, **extra)
    rc = runs.cmd_clean(_args("slug1"))
    assert capsys.readouterr().out.splitlines() == [f"{OLD_DEAD}; it {_removes(wt)}{LOOK}"]
    assert rc == 1


def test_clean_all_skips_only_the_unexported_run(tmp_path, repo, monkeypatch, capsys):
    wt1, dir1, _ = _setup(tmp_path, repo, monkeypatch, "aaa", export_status="ok")
    wt2, dir2, _ = _setup(tmp_path, repo, monkeypatch, "bbb", export_status="n/a")
    fake = FakeDocker()
    labels = {s: f"{s}\t{docker_args.repo_label(repo)}".encode() for s in ("aaa", "bbb")}
    fake.script(["volume", "inspect"],
                lambda argv: _ok(labels["aaa" if "aaa" in argv[-1] else "bbb"]))
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    rc = runs.cmd_clean(_args(all=True))
    out = capsys.readouterr().out.splitlines()
    assert _first("bbb", "n/a") in out
    assert "removed-volume: dw-aaa-work" in out
    assert not dir1.exists() and dir2.exists()
    assert rc == 1


def export_goes_on(slug, monkeypatch):
    """Whether the real `runs export` accepts the worktree and the volume; it is stopped right after."""
    reached = []

    def stop(repo):
        reached.append(repo)
        raise RuntimeError("far enough")
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", stop)
    assert runs.cmd_export(_export_args(slug)) == 2
    return bool(reached)


# later-run: a run that shares the worktree and started later, with no `resumed_by` naming it
@pytest.mark.parametrize("state", ["missing", "pristine", "prior", "stash-blocked", "occupied", "later-run",
                                   "pristine-later"])
def test_the_first_text_is_printed_exactly_when_the_real_export_goes_on(
        tmp_path, repo, monkeypatch, capsys, state):
    extra = {"resumed_from": "old"} if state in ("prior", "stash-blocked", "later-run") else {}
    if state == "missing":
        extra["worktree"] = str(tmp_path / "gone")
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", **extra)
    if state in ("prior", "stash-blocked", "occupied", "later-run"):
        (wt / "work.txt").write_text("x")
    if state == "stash-blocked":
        stash_dir_for(wt, "slug1").mkdir()
    if state in ("later-run", "pristine-later"):
        _docker_run_json(tmp_path / "runs", "newer", repo, wt, started="2026-01-02T00:00:00+00:00")
    runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert (_first("slug1", "n/a") in out) == export_goes_on("slug1", monkeypatch)
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state == "stash-blocked")
    assert (_skip(_t5("slug1", "n/a")) in out) == (state == "later-run")
    assert (_skip(_t4("slug1", "n/a")) in out) == (state == "missing")
