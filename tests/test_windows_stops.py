"""Two refusals protect a user directly on Windows (issue #96): the firewall takes no Windows
path as the worktree root, because its rules do not read Windows paths, and `runs clean`
removes nothing when it cannot tell who owns a run. These tests run on every system."""
from __future__ import annotations

import json
import os
from pathlib import PureWindowsPath

import pytest

from dirtywork import __main__ as cli
from dirtywork import rundir, runs
from dirtywork.firewall_gate import policy_context_for

from .platform_helpers import REAL_OWNER_CHECK
from .shared_helpers import git


def test_the_firewall_refuses_a_drive_letter():
    with pytest.raises(ValueError, match="worktree root must be absolute"):
        policy_context_for("none", PureWindowsPath("C:/a/b"))


def test_the_firewall_refuses_a_network_share(monkeypatch):
    """Written with forward slashes a share starts with "/", so only the resolved form gives it
    away. On Windows that form keeps its backslashes, which `str` stands for here."""
    monkeypatch.setattr(os.path, "realpath", str)
    with pytest.raises(ValueError, match="worktree root must be absolute"):
        policy_context_for("none", PureWindowsPath(r"\\srv\share\a"))


def test_runs_clean_removes_nothing_when_nobody_can_tell_who_owns_the_run(
        tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "commit", "--allow-empty", "-m", "start")
    worktree = repo / ".worktrees" / "dw-slug1"
    git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(worktree))
    run_dir = tmp_path / "runs" / "slug1"
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "status": "completed", "repo": str(repo), "worktree": str(worktree),
        "branch": "dirtywork/slug1", "container": "dw-slug1", "volume": "dw-slug1-work"}))
    asked = []
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, **kwargs: asked.append(argv))
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(runs, "_run_json_owned_by_current_user", REAL_OWNER_CHECK)
    monkeypatch.delattr(os, "getuid", raising=False)

    assert cli.main(["runs", "clean", "slug1", "--force"]) == 1

    assert capsys.readouterr().out.startswith("skip: 'slug1': ")
    assert asked == []
    assert (run_dir / "run.json").is_file() and worktree.is_dir()
    assert git(repo, "branch", "--list", "dirtywork/slug1")
