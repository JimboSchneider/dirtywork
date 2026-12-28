"""M1-W6 commit 1, round 2: a second Ctrl-C in the handler, a second finalize() after an interrupt in the
bookkeeping, an interrupt in the last statement of export_run, and the 'could not be removed' warning."""
from __future__ import annotations

from pathlib import Path

import pytest

from dirtywork import runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox import export as export_mod
from dirtywork.sandbox.docker_args import DockerConfig
from dirtywork.sandbox.export import export_run, worktree_is_pristine
from tests.docker_fakes import FakeDocker, _ok
from tests.test_export_finishes_interrupted_resume import _failing_renames
from tests.test_export_interrupt_message import finish_text
from tests.test_docker_sandbox import docker  # noqa: F401
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401
from tests.test_volume_outlives_export import (SLUG, XNAME, BASE, _cmd_export_env, _script_export, _started, _tar,
                                               _volume_rms)


def test_second_interrupt_in_the_handler_still_leaves_the_worktree_pristine(tmp_path, monkeypatch):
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

    def rm_interrupts(argv):  # the second Ctrl-C lands in the docker call of the handler
        if seen:
            raise KeyboardInterrupt()
        return _ok()

    monkeypatch.setattr(export_mod, "open_nofollow", interrupting_open)
    fake.script(["rm", "-f"], rm_interrupts)
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    with pytest.raises(KeyboardInterrupt):
        export_run(DockerConfig(), slug=SLUG, base_commit=BASE, worktree=wt, run_dir=run_dir,
                   objects_dir=Path("/repo/.git/objects"), image_ref="dirtywork/worker@sha256:" + "a" * 64,
                   uid=501, gid=20, repo_label="deadbeef", run=fake.run, popen=fake.popen)
    assert len(seen) == 2
    assert worktree_is_pristine(wt)


@pytest.mark.parametrize("seeded", [False, True])
def test_second_finalize_after_an_interrupt_in_the_bookkeeping_does_not_export_again(docker, tmp_path, monkeypatch, seeded):
    sb, fake, wt = _started(docker, tmp_path, seeded=seeded)
    reads = []

    def read_tree(w):
        reads.append(w)
        if len(reads) == 1:
            raise KeyboardInterrupt()

    monkeypatch.setattr(docker_mod, "host_read_tree", read_tree)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert (wt / "new.txt").read_text() == "NEW WORK"
    fake.calls.clear()
    artifacts = sb.finalize()
    assert artifacts.export_status == "ok"
    assert fake.calls == []
    assert len(reads) == 2
    assert sb.export_pending is False
    assert (wt / "new.txt").read_text() == "NEW WORK" and not stash_dir_for(wt, SLUG).exists()
    assert sb.finalize() is artifacts and len(reads) == 2  # regression guard: the index is not read again
    sb.stop()
    assert len(_volume_rms(fake)) == 1


def test_interrupt_in_the_last_statement_of_export_run_keeps_the_volume_and_the_prior_content(docker, tmp_path, monkeypatch, capsys):
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    real = export_mod.RunArtifacts

    def artifacts_factory(*a, **kw):
        if kw.get("export_status") == "ok":
            raise KeyboardInterrupt()
        return real(*a, **kw)

    monkeypatch.setattr(export_mod, "RunArtifacts", artifacts_factory)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert _volume_rms(fake) == []
    assert (wt / "old.txt").read_text() == "PRIOR WORK" and not (wt / "new.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err.count(sb.volume) == 1


def test_interrupt_after_export_run_returned_puts_the_prior_content_back_and_a_second_finalize_finishes(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda w: None)
    real, sets = export_mod.RunArtifacts, []

    class Interrupting(real):
        def __setattr__(self, name, value):
            if name == "watchdog_violation":
                sets.append(1)
                if len(sets) == 2:  # the first is the dataclass init inside export_run, the second is finalize
                    raise KeyboardInterrupt()
            super().__setattr__(name, value)

    monkeypatch.setattr(export_mod, "RunArtifacts", Interrupting)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert (wt / "old.txt").read_text() == "PRIOR WORK" and not (wt / "new.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()
    assert _volume_rms(fake) == []
    artifacts = sb.finalize()
    assert artifacts.export_status == "ok"
    assert (wt / "new.txt").read_text() == "NEW WORK" and not (wt / "old.txt").exists()
    assert not stash_dir_for(wt, SLUG).exists()


def test_a_finalize_whose_stash_fails_changes_nothing_and_keeps_the_volume(docker, tmp_path, monkeypatch):
    sb, fake, wt = _started(docker, tmp_path, seeded=True)
    (wt / "more.txt").write_text("MORE")
    _failing_renames(monkeypatch, {2: OSError("disk on fire")})
    with pytest.raises(OSError, match="disk on fire"):
        sb.finalize()
    assert (wt / "old.txt").read_text() == "PRIOR WORK" and (wt / "more.txt").read_text() == "MORE"
    assert not stash_dir_for(wt, SLUG).exists()
    sb.stop()
    assert _volume_rms(fake) == []


@pytest.mark.parametrize("step,seeded", [("rmtree", True), ("read_tree", True), ("read_tree", False)])
def test_interrupt_in_the_last_steps_keeps_the_volume_and_says_how_to_finish(
        docker, tmp_path, monkeypatch, capsys, step, seeded):
    sb, fake, wt = _started(docker, tmp_path, seeded=seeded)
    aside = stash_dir_for(wt, SLUG)
    real_rmtree = docker_mod.shutil.rmtree

    def interrupted_rmtree(path, *a, **kw):
        if path == aside:
            (path / "old.txt").unlink()  # part of the stash is really gone
            raise KeyboardInterrupt
        real_rmtree(path, *a, **kw)

    def interrupted_read_tree(w):
        if step == "read_tree":
            raise KeyboardInterrupt

    if step == "rmtree":
        monkeypatch.setattr(docker_mod.shutil, "rmtree", interrupted_rmtree)
    monkeypatch.setattr(docker_mod, "host_read_tree", interrupted_read_tree)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    capsys.readouterr()
    sb.stop()
    assert _volume_rms(fake) == []
    assert (wt / "new.txt").read_text() == "NEW WORK"
    text = finish_text(SLUG, wt, sb.volume, aside if step == "rmtree" else None)
    assert capsys.readouterr().err == f"docker volume {sb.volume} kept: {text}\n"


def _inspect_says_absent(monkeypatch):
    base = runs.docker_cli.run

    def fake_run(argv, timeout=None):
        if argv[:3] == ["volume", "inspect", "--format"]:
            return FakeCaptured(1, b"Error: No such volume: dw-slug1-work")
        return base(argv, timeout=timeout)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)


def test_cmd_export_says_nothing_when_the_volume_is_already_gone(tmp_path, repo, monkeypatch, capsys):
    calls = _cmd_export_env(tmp_path, repo, monkeypatch)
    _inspect_says_absent(monkeypatch)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert calls == [] and "could not be removed" not in capsys.readouterr().err


def test_cmd_export_warns_when_the_volume_cannot_be_inspected(tmp_path, repo, monkeypatch, capsys):
    _cmd_export_env(tmp_path, repo, monkeypatch)
    base = runs.docker_cli.run

    def fake_run(argv, timeout=None):
        if argv[:3] == ["volume", "inspect", "--format"]:
            return FakeCaptured(1, b"Cannot connect to the Docker daemon")
        return base(argv, timeout=timeout)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert "docker volume dw-slug1-work could not be removed" in capsys.readouterr().err
