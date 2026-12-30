"""M1-W6 commit 2: one `runs export` per run at a time, and the git index is read after the export."""
from __future__ import annotations

import io
import os
import subprocess
import tarfile
import threading
from pathlib import Path

import pytest

from dirtywork import resume, rundir, runs, workspace
from dirtywork.sandbox import RunArtifacts, docker_args, export
from tests.platform_helpers import write_lf
from tests.test_runs import FakeCaptured, _docker_run_json, _empty_worktree, _export_args, repo  # noqa: F401

ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t",
       "GIT_COMMITTER_EMAIL": "t@t", "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
TREE = {"a.txt": b"one edited\n", "b.txt": b"two\n", "new.txt": b"new\n"}


def _git(cwd, *a):
    return subprocess.run(["git", *a], cwd=cwd, env=ENV, capture_output=True, text=True, check=True).stdout


def _tar(files) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, data in files.items():
            i = tarfile.TarInfo(name)
            i.size = len(data)
            i.mode = 0o644
            t.addfile(i, io.BytesIO(data))
    return buf.getvalue()


def _env(tmp_path, repo, monkeypatch, export_fn=None, *, wt=None, fake_read_tree=True, volume_reply=None,
         **run_json):
    """A docker run whose worktree is the fake `.git`-file one; docker is faked and every call recorded.
    The volume exists with this run's labels unless `volume_reply` answers `volume inspect` instead."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = wt or _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt, **run_json)
    label = f"slug1\t{docker_args.repo_label(Path(repo))}".encode()
    calls = []

    def fake_run(argv, timeout=None):
        calls.append(list(argv))
        if argv[:2] == ["volume", "inspect"]:
            return volume_reply or FakeCaptured(0, label)
        if argv[:1] == ["inspect"]:  # no leftover export container
            return FakeCaptured(1, b"Error: No such object: " + argv[-1].encode())
        return FakeCaptured(0)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", lambda r: Path(r) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image", lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run", export_fn or (lambda cfg, **kw: RunArtifacts(export_status="ok")))
    if fake_read_tree:
        monkeypatch.setattr(runs.workspace, "host_read_tree", lambda w: None)
    return wt, run_dir, calls


def test_a_good_export_removes_the_volume_once(tmp_path, repo, monkeypatch, capsys):
    # regression guard: the control for every "no `volume rm`" assertion made through _env
    _, _, calls = _env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert [c for c in calls if c[:2] == ["volume", "rm"]] == [["volume", "rm", "dw-slug1-work"]]
    assert "earlier content" not in capsys.readouterr().out  # no stash, no stash notice


def test_second_export_while_the_first_runs_is_refused_without_touching_docker(tmp_path, repo, monkeypatch, capsys):
    inside, release = threading.Event(), threading.Event()

    def slow_export(cfg, *, worktree, **kw):
        (worktree / "hello.txt").write_text("exported")
        inside.set()
        assert release.wait(30)
        return RunArtifacts(export_status="ok")

    wt, run_dir, calls = _env(tmp_path, repo, monkeypatch, slow_export)
    first = []
    t = threading.Thread(target=lambda: first.append(runs.cmd_export(_export_args("slug1"))), name="first")
    t.start()
    try:
        assert inside.wait(30)
        calls.clear()
        capsys.readouterr()
        assert runs.cmd_export(_export_args("slug1")) == 2
        err = capsys.readouterr().err
        assert ("error: another 'runs export' or a 'runs clean' of 'slug1' is in progress; "
                "wait for it to finish") in err
        assert calls == []
    finally:
        release.set()
        t.join(30)
    assert first == [0]
    assert (wt / "hello.txt").read_text() == "exported"


def test_lock_is_free_after_success(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    with rundir.export_lock(run_dir):
        pass


def test_lock_is_free_after_each_early_error_return(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    (wt / "stray.txt").write_text("x")  # not pristine: _export_locked returns 2 while the lock is held
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert "is not empty" in capsys.readouterr().err
    with rundir.export_lock(run_dir):
        pass
    (wt / "stray.txt").unlink()
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert "in progress" not in capsys.readouterr().err


def test_held_lock_refuses_then_released_lock_runs(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch)
    with rundir.export_lock(run_dir):
        assert runs.cmd_export(_export_args("slug1")) == 2
        assert "in progress" in capsys.readouterr().err
        assert calls == []
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0


def test_other_lock_error_is_reported(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch)

    def broken(run_dir):
        raise OSError("disk on fire")

    monkeypatch.setattr(rundir, "export_lock", broken)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert "error: cannot lock run 'slug1' for export: disk on fire" in capsys.readouterr().err
    assert calls == []


def test_export_lock_is_a_different_file_from_the_run_json_lock(tmp_path):
    # regression guard: update_run_json takes .run.json.lock inside the export lock
    with rundir.export_lock(tmp_path):
        rundir.write_run_json(tmp_path, {"status": "completed"})
        rundir.update_run_json(tmp_path, lambda d: d)
    assert (tmp_path / ".export.lock").exists() and (tmp_path / ".run.json.lock").exists()


def test_cmd_export_leaves_a_correct_git_index_in_a_real_worktree(tmp_path, monkeypatch, capsys):
    real = tmp_path / "realrepo"
    real.mkdir()
    _git(real, "init", "-q", "-b", "main")
    write_lf(real / "a.txt", "one\n")
    write_lf(real / "b.txt", "two\n")
    _git(real, "add", "-A")
    _git(real, "commit", "-q", "-m", "init")
    wt = workspace.create_worktree(real, "slug1", None, no_checkout=True)

    def fake_export_run(cfg, *, worktree, **kw):
        rep = export.extract_validated(io.BytesIO(_tar(TREE)), worktree, max_files=100, max_bytes=10_000_000)
        return RunArtifacts(export_status="ok", worktree_files=rep.files, worktree_bytes=rep.bytes)

    _env(tmp_path, real, monkeypatch, fake_export_run, wt=wt, fake_read_tree=False,
         base_commit=_git(real, "rev-parse", "HEAD").strip())
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert set(_git(wt, "status", "--porcelain").splitlines()) == {" M a.txt", "?? new.txt"}


def test_unreadable_index_warns_and_still_returns_0_and_removes_the_volume(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)

    def failing(w):
        raise workspace.WorkspaceError("boom")

    monkeypatch.setattr(runs.workspace, "host_read_tree", failing)
    cleaned = []
    monkeypatch.setattr(runs, "_clean_docker_resource",
                        lambda kind, name, r, slug, log: (cleaned.append((kind, name)), log.append(("removed-volume", name))))
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (f"warning: the work is exported into {wt}, but its git index could not be read: boom; "
            f"run: git -C {wt} read-tree HEAD") in capsys.readouterr().err
    assert ("volume", "dw-slug1-work") in cleaned


def test_both_read_tree_texts_use_the_one_command(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch)

    def failing(w):
        raise workspace.WorkspaceError("boom")

    monkeypatch.setattr(runs.workspace, "host_read_tree", failing)
    monkeypatch.setattr(runs.workspace, "read_tree_command", lambda w: f"SHARED {w}")
    monkeypatch.setattr(resume, "read_tree_command", lambda w: f"SHARED {w}")
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 0
    assert f"boom; run: SHARED {wt}\n" in capsys.readouterr().err
    assert f"run: SHARED {wt}." in resume.finish_by_hand_note(wt, "slug1", None)
