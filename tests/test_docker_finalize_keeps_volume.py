"""finalize() must keep the volume unless the export finished: until then it
holds the only complete copy of the worker's output."""
from __future__ import annotations

import pytest

from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.export import RunArtifacts
from tests.test_docker_sandbox import (  # noqa: F401  (fixtures)
    docker, started, _fake_repo,
)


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


def test_exception_after_finished_export_does_not_keep_volume_or_hint(started, monkeypatch, capsys):
    sb, fake, _ = started
    _stub_export(monkeypatch)

    def boom(wt):
        raise RuntimeError("read-tree failed")

    monkeypatch.setattr(docker_mod, "host_read_tree", boom)
    with pytest.raises(RuntimeError):
        sb.finalize()
    assert sb._export_unfinished is False
    sb.stop()
    assert len(_volume_rms(fake)) == 1
    assert "kept" not in capsys.readouterr().err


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
