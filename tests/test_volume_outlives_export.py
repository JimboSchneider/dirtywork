"""M1-W6 commit 1: the Docker volume is removed last, by the caller of export_run, never by
export_run itself. An interrupted export leaves the worktree as it was and keeps the volume."""
from __future__ import annotations

import io
import json
import tarfile
from pathlib import Path

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox import docker_args, export as export_mod
from dirtywork.sandbox.docker_args import DockerConfig
from dirtywork.sandbox.export import EXPORT_GIT_ENTRIES_SCRIPT, RunArtifacts, export_run, worktree_is_pristine
from tests.docker_fakes import FakeDocker, _ok
from tests.test_docker_sandbox import docker, _fake_repo, _started_worktree  # noqa: F401
from tests.test_runs import FakeCaptured, _docker_run_json, _empty_worktree, _export_args, repo  # noqa: F401

BASE = "deadbeef" * 5
SLUG = "new1"
XNAME = "dw-new1-export"


def _tar(*files) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, content in files:
            i = tarfile.TarInfo(name)
            i.size = len(content)
            t.addfile(i, io.BytesIO(content))
    return buf.getvalue()


def _index_of(tar_bytes) -> bytes:
    """`git ls-files -s -z` output listing exactly the files of the scripted archive."""
    with tarfile.open(fileobj=io.BytesIO(tar_bytes)) as t:
        return b"".join(b"100644 " + b"b" * 40 + b" 0\t" + m.name.encode() + b"\0" for m in t.getmembers())


def _script_export(fake, name, tar_bytes):
    fake.script(["exec", "-w", "/work", name, "/bin/sh", "-c", EXPORT_GIT_ENTRIES_SCRIPT], _ok(b""))
    fake.script(["exec", "-w", "/work", name, "/usr/bin/git", "ls-files", "-s", "-z"], _ok(_index_of(tar_bytes)))
    fake.script(["exec", "-w", "/work", name, "/usr/bin/git", "write-tree"], _ok(b"tree1\n"))
    fake.script(["exec", "-w", "/work", name, "/usr/bin/git", "diff", "--stat", BASE, "tree1"],
                _ok(b" 1 file changed\n"))
    fake.script_popen_stdout(["docker", "exec", "-w", "/work", name, "/usr/bin/git", "diff", BASE, "tree1"], b"diff\n")
    fake.script_popen_stdout(["docker", "exec", "-w", "/work", name, "/usr/bin/git", "archive",
                              "--format=tar", "tree1"], tar_bytes)


def _volume_rms(fake):
    return [c[0] for c in fake.calls if c[0][:2] == ["volume", "rm"]]


def _started(docker, tmp_path, *, seeded):
    sb, fake, _ = docker
    repo_dir, worktree = _started_worktree(tmp_path)
    if seeded:
        sb.start(worktree, repo_dir, SLUG, BASE, branch="dirtywork/orig", seed_from_worktree=True)
        (worktree / "old.txt").write_text("PRIOR WORK")
    else:
        sb.start(worktree, repo_dir, SLUG, BASE)
    _script_export(fake, XNAME, _tar(("new.txt", b"NEW WORK")))
    fake.calls.clear()
    return sb, fake, worktree


def test_resumed_interrupt_after_extraction_keeps_volume_and_prior_content(docker, tmp_path, monkeypatch, capsys):
    # regression guard: also passes at 60289a8 (finalize restores the stash itself); it pins the rule end to end
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    fired = []

    def rm_export(argv):
        if argv[-1] == XNAME and not fired:
            fired.append(1)
            raise KeyboardInterrupt()
        return _ok()

    fake.script(["rm", "-f"], rm_export)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert _volume_rms(fake) == []
    assert (wt / "old.txt").read_text() == "PRIOR WORK"
    assert not (wt / "new.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err.count(sb.volume) == 1


def test_fresh_interrupt_in_the_middle_of_extraction_leaves_the_worktree_pristine(tmp_path, monkeypatch):
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /somewhere\n")
    fake = FakeDocker()
    _script_export(fake, XNAME, _tar(("a.txt", b"A"), ("b.txt", b"B")))
    real_open, seen = export_mod.open_nofollow, []

    def interrupting_open(path, *a, **kw):
        if str(path).startswith(str(wt)):
            seen.append(path)
            if len(seen) == 2:
                raise KeyboardInterrupt()
        return real_open(path, *a, **kw)

    monkeypatch.setattr(export_mod, "open_nofollow", interrupting_open)
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    with pytest.raises(KeyboardInterrupt):
        export_run(DockerConfig(), slug=SLUG, base_commit=BASE, worktree=wt, run_dir=run_dir,
                   objects_dir=Path("/repo/.git/objects"), image_ref="dirtywork/worker@sha256:" + "a" * 64,
                   uid=501, gid=20, repo_label="deadbeef", run=fake.run, popen=fake.popen)
    assert len(seen) == 2  # the first file really was written before the interrupt
    assert worktree_is_pristine(wt)
    assert _volume_rms(fake) == []


def test_successful_finalize_then_stop_removes_the_volume_once_and_last(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=False)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    assert sb.finalize().export_status == "ok"
    assert _volume_rms(fake) == []
    sb.stop()
    argvs = [c[0] for c in fake.calls]
    assert len(_volume_rms(fake)) == 1
    assert argvs.index(["rm", "-f", XNAME]) < argvs.index(_volume_rms(fake)[0])
    assert argvs[-1] == _volume_rms(fake)[0]


def test_second_finalize_after_success_returns_the_same_object_and_does_nothing(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=False)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    first = sb.finalize()
    calls = len(fake.calls)
    before = {p.name: p.stat().st_mtime_ns for p in wt.iterdir()}
    assert sb.finalize() is first
    assert len(fake.calls) == calls
    assert {p.name: p.stat().st_mtime_ns for p in wt.iterdir()} == before


def test_failed_finalize_is_not_remembered(docker, tmp_path, monkeypatch):
    # regression guard: only a fully successful finalize is remembered, a failed one may be retried
    sb, fake, wt = _started(docker, tmp_path, seeded=False)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    monkeypatch.setattr(docker_mod.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"))
    assert sb.finalize().export_status == "export_failed: x"
    monkeypatch.setattr(docker_mod.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="ok"))
    assert sb.finalize().export_status == "ok"


def _cmd_export_env(tmp_path, repo, monkeypatch, *, rm_rc=0, **run_json):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt, **run_json)
    label = f"slug1\t{docker_args.repo_label(Path(repo))}".encode()
    calls = []

    def fake_run(argv, timeout=None):
        argv = list(argv)
        if argv[:2] == ["volume", "rm"]:
            calls.append((argv, json.loads((run_dir / "run.json").read_text()).get("export_status")))
            return FakeCaptured(rm_rc)
        if argv[:2] == ["volume", "inspect"] or argv[:1] == ["inspect"]:
            return FakeCaptured(0, label)
        return FakeCaptured(0)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", lambda r: Path(r) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image", lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="ok"))
    return calls


def test_cmd_export_removes_the_volume_only_after_run_json_says_ok(tmp_path, repo, monkeypatch, capsys):
    calls = _cmd_export_env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert calls == [(["volume", "rm", "dw-slug1-work"], "ok")]
    assert "could not be removed" not in capsys.readouterr().err


# regression guard: passes at 60289a8 too (nothing removed the volume there outside export_run)
def test_cmd_export_keep_volume_removes_nothing(tmp_path, repo, monkeypatch):
    calls = _cmd_export_env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert calls == []


def test_cmd_export_failed_removal_warns_and_still_returns_0(tmp_path, repo, monkeypatch, capsys):
    _cmd_export_env(tmp_path, repo, monkeypatch, rm_rc=1)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert ("warning: the work is exported, but docker volume dw-slug1-work could not be removed; "
            "remove it with: docker volume rm dw-slug1-work") in capsys.readouterr().err


@pytest.mark.parametrize("fails, count", [(True, 1), (False, 2)], ids=["diff.patch-cannot-be-opened", "whole-export"])
def test_no_kill_timer_of_an_export_can_hold_the_process(tmp_path, monkeypatch, fails, count):
    wt, run_dir = tmp_path / "wt", tmp_path / "rundir"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /somewhere\n")
    (run_dir / "diff.patch" if fails else run_dir).mkdir(parents=True)     # a folder cannot be opened for writing
    fake = FakeDocker()
    _script_export(fake, XNAME, _tar(("a.txt", b"A")))
    timers, real = [], export_mod.threading.Timer

    def timer(*args):
        timers.append(real(*args))
        return timers[-1]

    monkeypatch.setattr(export_mod.threading, "Timer", timer)
    try:
        artifacts = export_run(
            DockerConfig(), slug=SLUG, base_commit=BASE, worktree=wt, run_dir=run_dir,
            objects_dir=Path("/repo/.git/objects"), image_ref="dirtywork/worker@sha256:" + "a" * 64,
            uid=501, gid=20, repo_label="deadbeef", run=fake.run, popen=fake.popen)
        assert artifacts.export_status.startswith("export_failed") == fails
    except OSError:
        pass
    finally:
        for t in timers:
            t.cancel()
    assert [t.daemon for t in timers] == [True] * count
