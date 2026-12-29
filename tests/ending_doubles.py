"""A `dirtywork run` in docker mode through main(), on a fake Docker: the real
DockerSandbox with a start() that only sets names, a replaced export, and every
docker call recorded. Shared by the tests of how a run ends."""
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock

from dirtywork import resume
from dirtywork.procs import Captured
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.docker import DockerSandbox
from dirtywork.sandbox.export import RunArtifacts

from .provider_doubles import patch_provider
from .test_main import _ScriptedClient, _docker_mode_scaffold, _read_only_run_json as run_json  # noqa: F401

OK = Captured(0, b"", False, False)


def exported(cfg=None, **kw):
    return RunArtifacts(export_status="ok")


def is_container_rm(argv) -> bool:
    return argv[:2] == ["rm", "-f"]


def is_volume_rm(argv) -> bool:
    return argv[:2] == ["volume", "rm"]


def left_line(data: dict, *, worktree: bool = True) -> str:
    """The line about a volume that may be left, for this run.json."""
    return resume.volume_left_note(data["slug"], data["volume"],
                                   Path(data["worktree"]) if worktree else None)


def docker_run(tmp_path, monkeypatch, *, at=None, export=exported, start=None):
    """(module, argv for main(), the docker calls so far). `at(argv, calls)` runs
    at each docker call and may raise, or return the reply; `start()` runs at the
    end of the sandbox's start and may raise."""
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    patch_provider(monkeypatch, m, _ScriptedClient)
    calls = []

    def run(argv, **kw):
        calls.append(list(argv))
        return (at(list(argv), calls) if at else None) or OK

    class Sandbox(DockerSandbox):
        def __init__(self, cfg, **kw):
            super().__init__(cfg, run=run, popen=None, **kw)

        def start(self, worktree, repo, slug, base_commit, **kw):
            self.volume, self.container = f"dw-{slug}-work", f"dw-{slug}"
            self._worktree, self._slug, self._repo = worktree, slug, repo
            self.watchdog = MagicMock(**{"is_alive.return_value": False, "take_violation.return_value": None})
            if start:
                start()

        def bash(self, command, timeout):
            return "exit_code: 1"

    monkeypatch.setattr(m.docker_cli, "run", lambda argv, **kw: Captured(1, b"", False, False))
    monkeypatch.setattr(m, "DockerSandbox", Sandbox)
    monkeypatch.setattr(docker_mod.export, "export_run", export)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda wt: None)
    return m, ["run", "--repo", str(repo), "some task"], calls
