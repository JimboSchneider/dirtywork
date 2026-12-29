"""finalize() must keep the volume unless the export finished: until then it
holds the only complete copy of the worker's output."""
from __future__ import annotations

import dataclasses
import os

import pytest

from dirtywork import cancel
from dirtywork.procs import Captured
from dirtywork.resume import stash_dir_for, volume_left_note
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.docker_cli import DockerError
from dirtywork.sandbox.export import RunArtifacts
from tests.test_docker_sandbox import (  # noqa: F401  (fixtures)
    docker, started, _fake_repo,
)
from tests.test_cancel import ctrl_c, no_escape, sentinel  # noqa: F401  (fixtures)


def _volume_rms(fake):
    return [c[0] for c in fake.calls if c[0][:2] == ["volume", "rm"]]


def _stub_export(monkeypatch, status="ok"):
    monkeypatch.setattr(
        docker_mod.export, "export_run",
        lambda cfg, **kw: RunArtifacts(export_status=status))
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda wt: None)


def _raise_once_on(sb, pred, exc):
    real = sb._run
    state = {"fired": False}

    def run(argv, *, timeout, stdin=None):
        if not state["fired"] and pred(argv):
            state["fired"] = True
            raise exc
        return real(argv, timeout=timeout, stdin=stdin)

    sb._run = run


def _is_sweep(argv):
    return "-regextype" in argv


def _is_container_rm(argv):
    return argv[:2] == ["rm", "-f"]


@pytest.mark.parametrize("pred,exc", [
    (_is_sweep, KeyboardInterrupt()),
    (_is_container_rm, KeyboardInterrupt()),
    (_is_sweep, RuntimeError("boom")),
], ids=["interrupt-at-sweep", "interrupt-at-container-rm", "runtime-error-at-sweep"])
def test_exception_before_export_keeps_volume(started, monkeypatch, pred, exc):
    sb, fake, _ = started
    _stub_export(monkeypatch)
    _raise_once_on(sb, pred, exc)
    with pytest.raises(type(exc)):
        sb.finalize()
    sb.stop()
    assert _volume_rms(fake) == []


def test_interrupt_inside_export_run_keeps_volume(started, monkeypatch):
    sb, fake, _ = started

    def ki(cfg, **kw):
        raise KeyboardInterrupt()

    monkeypatch.setattr(docker_mod.export, "export_run", ki)
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    sb.stop()
    assert _volume_rms(fake) == []


def test_kept_volume_hint_names_volume_and_command_once(started, monkeypatch, capsys):
    sb, _, _ = started
    _stub_export(monkeypatch)
    _raise_once_on(sb, _is_sweep, KeyboardInterrupt())
    with pytest.raises(KeyboardInterrupt):
        sb.finalize()
    assert capsys.readouterr().err == ""
    sb.stop()
    sb.stop()  # stop() returns early on a second call
    err = capsys.readouterr().err
    assert err.count(sb.volume) == 1
    assert f"dirtywork runs export {sb._slug}" in err


@pytest.mark.parametrize("keep_volume", [False, True])
def test_exception_in_the_last_steps_keeps_the_volume_and_says_how_to_finish(
        started, monkeypatch, capsys, keep_volume):
    sb, fake, _ = started
    sb.cfg.keep_volume = keep_volume
    _stub_export(monkeypatch)

    def boom(wt):
        raise RuntimeError("read-tree failed")

    monkeypatch.setattr(docker_mod, "host_read_tree", boom)
    with pytest.raises(RuntimeError):
        sb.finalize()
    assert sb.export_pending is True
    sb.stop()
    assert _volume_rms(fake) == []
    err = capsys.readouterr().err
    assert f"docker volume {sb.volume} kept: the work of '{sb._slug}' is exported into" in err
    assert ("docker volume rm" in err) is not keep_volume


@pytest.mark.parametrize("keep_volume", [False, True])
@pytest.mark.parametrize("stash", [False, True])
def test_a_started_run_stopped_without_finalize_keeps_the_volume(started, capsys, stash, keep_volume):
    sb, fake, _ = started
    sb.cfg.keep_volume = keep_volume
    aside = stash_dir_for(sb._worktree, sb._slug)
    if stash:
        aside.mkdir()
    sb.export_pending = True  # what __main__ sets once the sandbox is up
    sb.stop()
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err == (
        f"docker volume {sb.volume} kept: the export did not finish. "
        f"If the worktree is missing the work, run `dirtywork runs export {sb._slug}` to recover it."
        + (f" Earlier content of the worktree is at {aside}." if stash else "") + "\n")


def test_a_run_whose_worker_never_started_is_not_sent_to_runs_export(started, capsys):
    sb, fake, _ = started
    (sb.run_dir / "transcript.jsonl").write_text("")
    sb.export_pending = True
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err == (
        f"docker volume {sb.volume} kept: the export did not finish. The worker never started.\n")


def test_successful_finalize_still_removes_volume(started, monkeypatch):
    sb, fake, _ = started
    _stub_export(monkeypatch)
    sb.finalize()
    sb.stop()
    assert len(_volume_rms(fake)) == 1


def test_export_failed_still_keeps_volume(started, monkeypatch, capsys):
    sb, fake, _ = started
    _stub_export(monkeypatch, status="export_failed: nope")
    sb.finalize()
    sb.stop()
    assert _volume_rms(fake) == []
    assert f"dirtywork runs export {sb._slug}" in capsys.readouterr().err


# ---- stop() says when a volume that should have gone may still be there ----

def _is_volume_rm(argv):
    return argv[:2] == ["volume", "rm"]


def _reply_once_to_volume_rm(sb, reply):
    real = sb._run

    def run(argv, *, timeout, stdin=None):
        done = real(argv, timeout=timeout, stdin=stdin)
        if not _is_volume_rm(argv):
            return done
        if isinstance(reply, BaseException):
            raise reply
        return reply

    sb._run = run


def _exported_sandbox(started, monkeypatch, status="ok"):
    sb, fake, _ = started
    _stub_export(monkeypatch, status)
    sb.finalize()
    return sb, fake


def test_volume_left_note_text(tmp_path):
    advice = ("If docker says that the volume is in use, first remove the leftover containers with "
              "'docker rm -f dw-s dw-s-export'.")
    rest = f"but docker volume dw-s-work may still exist. Remove it with: docker volume rm dw-s-work. {advice}"
    assert volume_left_note("s", "dw-s-work", tmp_path) == f"the run is finished and its work is in {tmp_path}, {rest}"
    assert volume_left_note("s", "dw-s-work", None) == f"the worker never started, {rest}"


@pytest.mark.parametrize("reply", [
    Captured(1, b"Error response from daemon: remove x: volume is in use - [abc]", False, False),
    DockerError("docker volume rm timed out", timed_out=True),
], ids=["refused", "no-answer"])
def test_a_volume_docker_does_not_remove_is_named(started, monkeypatch, capsys, reply):
    sb, _ = _exported_sandbox(started, monkeypatch)
    _reply_once_to_volume_rm(sb, reply)
    capsys.readouterr()
    sb.stop()
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, sb._worktree) + "\n"


def test_a_volume_that_is_already_gone_is_not_named(started, monkeypatch, capsys):
    sb, _ = _exported_sandbox(started, monkeypatch)
    _reply_once_to_volume_rm(sb, Captured(1, b"Error: No such volume: x", False, False))
    capsys.readouterr()
    sb.stop()
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("pred", [_is_container_rm, _is_volume_rm], ids=["at-container", "at-volume"])
def test_ctrl_c_in_stop_ends_it_with_one_line(started, monkeypatch, capsys, pred):
    sb, fake = _exported_sandbox(started, monkeypatch)
    _raise_once_on(sb, pred, KeyboardInterrupt())
    fake.calls.clear()
    capsys.readouterr()
    no_escape(sb.stop)()
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, sb._worktree) + "\n"
    assert _volume_rms(fake) == []      # the interrupted call never reached docker, and none followed


def test_ctrl_c_in_stop_without_a_finished_export_gives_the_recovery_text(started, monkeypatch, capsys):
    sb, fake = _exported_sandbox(started, monkeypatch, "export_failed: x")
    _raise_once_on(sb, _is_container_rm, KeyboardInterrupt())
    capsys.readouterr()
    no_escape(sb.stop)()
    err = capsys.readouterr().err
    assert err.startswith(f"docker volume {sb.volume} kept: the export did not finish.") and err.count("\n") == 1
    assert _volume_rms(fake) == []


def test_ctrl_c_in_stop_with_keep_volume_says_nothing(started, monkeypatch, capsys):
    sb, _ = _exported_sandbox(started, monkeypatch)
    sb.cfg = dataclasses.replace(sb.cfg, keep_volume=True)
    _raise_once_on(sb, _is_container_rm, KeyboardInterrupt())
    capsys.readouterr()
    no_escape(sb.stop)()
    assert capsys.readouterr().err == ""


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
def test_a_second_ctrl_c_in_stop_gets_out_after_the_line(started, monkeypatch, capsys, ctrl_c, sentinel):
    sb, _ = _exported_sandbox(started, monkeypatch)
    real = sb._run

    def run(argv, *, timeout, stdin=None):
        if _is_volume_rm(argv):
            try:
                ctrl_c()
            finally:
                ctrl_c()
        return real(argv, timeout=timeout, stdin=stdin)

    sb._run = run
    capsys.readouterr()
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        cancel.release_second_interrupt()
        with pytest.raises(cancel.RunCancelled) as caught:
            sb.stop()
    assert caught.value.exit_code == 130
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, sb._worktree) + "\n"


def test_a_never_started_sandbox_names_its_volume_without_a_worktree(started, capsys):
    sb, _, _ = started
    assert not sb.export_pending
    _reply_once_to_volume_rm(sb, Captured(1, b"Error response from daemon: cannot connect", False, False))
    capsys.readouterr()
    sb.stop()
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, None) + "\n"
