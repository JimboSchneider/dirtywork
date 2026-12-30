"""tests/platform_helpers.py, checked on every system."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from dirtywork import __main__ as cli
from dirtywork import runner, runs, tools
from dirtywork.firewall_gate import policy_context_for
from dirtywork.termtext import safe_line

from . import platform_helpers as ph


@pytest.mark.parametrize("path, root", [
    (r"C:\Users\me\wt", "/Users/me/wt"),
    (r"D:\a", "/a"),
    ("/home/me/wt", "/home/me/wt"),
])
def test_host_root(path, root):
    assert ph.host_root(path) == root


def test_the_stand_in_stays_a_host_context(tmp_path):
    context = ph.stand_in_policy_context("none", tmp_path)
    assert context.mode == "host"
    assert context.worktree_roots == (ph.host_root(os.path.realpath(tmp_path)),)


def test_the_stand_in_leaves_everything_else_to_the_real_function(tmp_path):
    assert ph.stand_in_policy_context("docker", tmp_path) == policy_context_for("docker", tmp_path)
    with pytest.raises(ValueError, match="must not be None"):
        ph.stand_in_policy_context("none", None)
    with pytest.raises(ValueError, match="unknown sandbox mode"):
        ph.stand_in_policy_context("other", tmp_path)


def test_git_bash_is_found_beside_git(tmp_path):
    bash = tmp_path / "Git" / "bin" / "bash.exe"
    bash.parent.mkdir(parents=True)
    bash.touch()
    assert ph.git_bash(str(tmp_path / "Git" / "cmd" / "git.exe")) == str(bash)
    assert ph.git_bash(str(tmp_path / "Git" / "mingw64" / "bin" / "git.exe")) == str(bash)


def test_no_git_bash(tmp_path):
    assert ph.git_bash(None) is None
    assert ph.git_bash(str(tmp_path / "git")) is None


def test_passing_the_stops_replaces_every_name(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(tools, "run_capped", lambda argv, **kwargs: calls.append((argv, kwargs)))
    monkeypatch.setattr(ph, "git_bash", lambda git: "git-bash")
    ph.pass_the_windows_stops(monkeypatch)
    assert runner.policy_context_for is cli.policy_context_for is ph.stand_in_policy_context
    assert runs._run_json_owned_by_current_user(tmp_path) is False
    (tmp_path / "run.json").touch()
    assert runs._run_json_owned_by_current_user(tmp_path) is True
    tools.run_capped(["bash", "-c", "true"], timeout=1)
    tools.run_capped(["rg", "x"], timeout=2)
    assert calls == [(["git-bash", "-c", "true"], {"timeout": 1}), (["rg", "x"], {"timeout": 2})]


def test_without_git_bash_the_shell_stays_as_it_is(monkeypatch):
    before = tools.run_capped
    monkeypatch.setattr(ph, "git_bash", lambda git: None)
    ph.pass_the_windows_stops(monkeypatch)
    assert tools.run_capped is before


def test_storable():
    hostile = 'a\n\x1b[31m?"b'
    assert ph.storable(hostile, windows=False) == hostile
    assert ph.storable(hostile, windows=True) == "a\x9b\x9b[31m\x9b\x9bb"
    assert "\x9b" not in safe_line(ph.storable(hostile, windows=True))


def test_write_lf(tmp_path):
    ph.write_lf(tmp_path / "a", "one\ntwo …\n")
    assert (tmp_path / "a").read_bytes() == "one\ntwo …\n".encode("utf-8")


def test_read_events(tmp_path):
    (tmp_path / "t.jsonl").write_bytes('{"a": "…"}\n{"b": 2}\n'.encode("utf-8"))
    assert ph.read_events(tmp_path / "t.jsonl") == [{"a": "…"}, {"b": 2}]


def test_set_home(tmp_path, monkeypatch):
    ph.set_home(monkeypatch, tmp_path)
    assert Path.home() == tmp_path


def test_assert_mode(tmp_path):
    (tmp_path / "a").touch()
    os.chmod(tmp_path / "a", 0o600)
    ph.assert_mode(tmp_path / "a", 0o600)
    if not ph.WINDOWS:
        with pytest.raises(AssertionError):
            ph.assert_mode(tmp_path / "a", 0o644)
