from __future__ import annotations

import os
from pathlib import Path

import pytest

from dirtywork.guardrails import GuardrailError, resolve_in_worktree


@pytest.fixture()
def worktree(tmp_path: Path) -> Path:
    wt = tmp_path / "wt"
    (wt / ".git").mkdir(parents=True)
    (wt / "src").mkdir()
    (wt / "src" / "a.txt").write_text("hi")
    return wt


def test_relative_path_resolves_inside(worktree: Path):
    p = resolve_in_worktree("src/a.txt", worktree)
    assert p == (worktree / "src" / "a.txt").resolve()


def test_dotdot_escape_rejected(worktree: Path):
    with pytest.raises(GuardrailError):
        resolve_in_worktree("../outside.txt", worktree)


def test_absolute_path_outside_rejected(worktree: Path):
    with pytest.raises(GuardrailError):
        resolve_in_worktree("/etc/hosts", worktree)


def test_absolute_path_inside_allowed(worktree: Path):
    p = resolve_in_worktree(str(worktree / "src" / "a.txt"), worktree)
    assert p == (worktree / "src" / "a.txt").resolve()


def test_symlink_escape_rejected(worktree: Path, tmp_path: Path):
    outside = tmp_path / "secret.txt"
    outside.write_text("secret")
    os.symlink(outside, worktree / "link.txt")
    with pytest.raises(GuardrailError):
        resolve_in_worktree("link.txt", worktree)


def test_git_dir_write_rejected_read_allowed(worktree: Path):
    (worktree / ".git" / "config").write_text("x")
    # reading .git is fine
    resolve_in_worktree(".git/config", worktree)
    # writing is not
    with pytest.raises(GuardrailError):
        resolve_in_worktree(".git/hooks/pre-commit", worktree, writing=True)


def test_nonexistent_target_ok_for_writing(worktree: Path):
    # write_file creates new files; resolution must work for paths that don't exist yet
    p = resolve_in_worktree("src/new/deep/file.txt", worktree, writing=True)
    assert str(p).startswith(str(worktree.resolve()))


@pytest.mark.parametrize("name", [".GIT/hooks/pre-commit", ".Git/config", ".GIT"])
def test_case_variant_git_write_rejected_read_allowed(worktree: Path, name):
    with pytest.raises(GuardrailError):
        resolve_in_worktree(name, worktree, writing=True)
    resolve_in_worktree(name, worktree)


@pytest.mark.parametrize("name", [".github/x", ".gitignore", ".gitattributes", ".GitHub/x"])
def test_dotgit_prefixed_names_stay_writable(worktree: Path, name):
    resolve_in_worktree(name, worktree, writing=True)


@pytest.mark.parametrize("kind,args", [
    ("write_file", {"content": "x"}),
    ("append_file", {"text": "x"}),
    ("edit_file", {"old_string": "bare = false", "new_string": "bare = true"}),
    ("apply_edits", {"edits": [{"old": "bare = false", "new": "bare = true"}]}),
    ("insert_before", {"anchor": "[core]", "text": "x\n"}),
    ("insert_after", {"anchor": "[core]", "text": "x\n"}),
])
def test_case_variant_git_write_leaves_real_git_config_unchanged(tmp_path: Path, kind, args):
    import os
    import shutil
    import subprocess
    from dirtywork.builtin_tools import default_registry
    from dirtywork.sandbox.host import HostSandbox

    probe = tmp_path / "CaseProbe"
    probe.write_text("x")
    if not (tmp_path / "caseprobe").exists():
        pytest.skip("case-sensitive volume: .GIT is a different directory here")
    if shutil.which("git") is None:
        pytest.skip("git not on PATH")
    repo = tmp_path / "repo"
    repo.mkdir()
    git_env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull}
    subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, env=git_env)
    config = repo / ".git" / "config"
    config.write_text("[core]\n\tbare = false\n")
    before = config.read_bytes()
    result = default_registry().execute(
        kind, {"path": ".GIT/config", **args}, sandbox=HostSandbox(repo), deadline=None)
    assert result.text.startswith("ERROR:")
    assert config.read_bytes() == before
