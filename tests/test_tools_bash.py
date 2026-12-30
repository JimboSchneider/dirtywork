from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest

from dirtywork.guardrails import build_env
from dirtywork.tools import bash, grep

from .platform_helpers import WINDOWS

# Git's bash on Windows prints C:/... only when asked.
_PWD = "pwd -W" if WINDOWS else "pwd"


@pytest.fixture()
def wt(tmp_path: Path) -> Path:
    (tmp_path / "hello.txt").write_text("hi\n")
    return tmp_path


def test_bash_runs_in_worktree_cwd(wt: Path):
    out = bash(wt, f"{_PWD} && cat hello.txt")
    assert "exit code: 0" in out
    assert wt.resolve().as_posix() in out
    assert "hi" in out


def test_bash_nonzero_exit_reported(wt: Path):
    out = bash(wt, "exit 3")
    assert "exit code: 3" in out


def test_bash_blocked_command(wt: Path):
    out = bash(wt, "sudo ls")
    assert out.startswith("BLOCKED:")


def test_bash_timeout(wt: Path):
    # Spec §4.1: the exact canonical text, so a wording drift fails here rather
    # than in a worker's head.
    out = bash(wt, "sleep 5", timeout=1)
    assert out == (
        "ERROR: command timed out after 1s — it did not finish and its result is "
        "unknown. Re-run it with a larger timeout (up to 600) or split it into "
        "smaller commands; do not report it as passed.")


def test_bash_timeout_appends_no_partial_output(wt: Path):
    # Spec §4.1: the host CAN produce a tail (it captured one) and docker cannot.
    # Parity wins: a tail is what a small model misreads as the command's result.
    out = bash(wt, "echo PARTIAL_MARKER; sleep 5", timeout=1)
    assert "PARTIAL_MARKER" not in out
    assert out == (
        "ERROR: command timed out after 1s — it did not finish and its result is "
        "unknown. Re-run it with a larger timeout (up to 600) or split it into "
        "smaller commands; do not report it as passed.")


def test_bash_cd_into_worktree_by_absolute_path_allowed(wt: Path):
    # A model cd-ing into the worktree with an absolute path (common local-model
    # behavior) must not be denylisted — only escapes past the worktree root should be.
    out = bash(wt, f"cd {wt.as_posix()} && {_PWD}")
    assert not out.startswith("BLOCKED")
    assert wt.resolve().as_posix() in out


def test_bash_env_is_minimal(wt: Path, monkeypatch):
    monkeypatch.setenv("MY_SECRET", "sekrit")
    out = bash(wt, "env")
    assert "PATH=" in out
    assert "MY_SECRET" not in out  # parent env not inherited wholesale


def test_grep_timeout_kwarg_works(wt: Path):
    out = grep(wt, "hi", timeout=5)
    assert "hello.txt" in out


def test_bash_output_is_capped(wt: Path):
    # 2 MB of output must not blow up; it is capped and noted.
    out = bash(wt, "python3 -c \"import sys; sys.stdout.write('A'*2000000)\"")
    assert len(out) < 20000
    assert "capped" in out


def test_bash_runaway_output_times_out_without_ooming(wt: Path):
    # cat /dev/zero would OOM under unbounded capture; here it is drained and killed.
    out = bash(wt, "cat /dev/zero", timeout=1)
    assert "timed out" in out.lower()


def test_bash_backgrounded_child_does_not_stall(wt: Path):
    start = time.monotonic()
    out = bash(wt, "sleep 30 & echo hi", timeout=10)
    assert "hi" in out
    # Before the process-group fix, the reader thread stalled ~5s on the
    # backgrounded sleep still holding the stdout pipe.
    assert time.monotonic() - start < 3.0


def test_bash_timeout_reaps_process_tree(wt: Path):
    out = bash(wt, "(sleep 2 && touch survived.txt) & wait", timeout=1)
    assert "timed out" in out.lower()
    time.sleep(2.5)  # past when the sleep would fire if it had survived the kill
    assert not (wt / "survived.txt").exists()  # killpg reaped the whole group


def test_bash_popen_failure_returns_error_prefix(wt: Path, monkeypatch):
    import dirtywork.procs
    original_popen = dirtywork.procs.subprocess.Popen

    def fake_popen(*args, **kwargs):
        raise OSError("boom")

    monkeypatch.setattr(dirtywork.procs.subprocess, "Popen", fake_popen)
    # The Windows spawn took Popen as a default when it was defined.
    monkeypatch.setitem(dirtywork.procs._spawn_windows.__kwdefaults__, "popen", fake_popen)
    out = bash(wt, "true")
    assert out.startswith("ERROR: bash failed:")
    assert "boom" in out


@pytest.mark.parametrize("name", [".gitconfig", ".config/git/config"])
def test_bash_git_ignores_worktree_gitconfig(wt: Path, name: str):
    # HOME is the worktree, so a committed .gitconfig must not run code via git.
    marker = wt.parent / (wt.name + "-marker")
    (wt / name).parent.mkdir(parents=True, exist_ok=True)
    (wt / name).write_text(
        f"[alias]\n\tst = !touch {marker}\n[core]\n\tpager = touch {marker}\n")
    out = bash(wt, "git init -q . ; git st; git -p status")
    assert "exit code" in out
    assert not marker.exists()


def test_the_git_config_switch_never_names_a_device(wt: Path):
    # As root, `git config --global` renames a file over the path it is given.
    (wt / ".gitconfig").write_text("[user]\n\tname = committed\n")
    env = build_env(home=wt)
    assert Path(env["GIT_CONFIG_GLOBAL"]).parent == Path("/dev/null")
    p = subprocess.run(["git", "config", "--global", "user.name", "x"], cwd=wt, env=env, capture_output=True)
    assert p.returncode != 0
    assert "committed" in (wt / ".gitconfig").read_text()


def test_bash_git_is_untouched_without_a_worktree_gitconfig(wt: Path):
    # A test suite that brings its own HOME and git config has to work as usual.
    assert not [k for k in build_env(home=wt) if k.startswith("GIT_")]
    (wt / "t.sh").write_text(
        'mkdir home; HOME="$PWD/home"; export HOME\ngit config --global user.name Tester\n'
        'git config --global --get user.name\n')
    out = bash(wt, "sh t.sh")
    assert "exit code: 0" in out and "Tester" in out


def test_bash_python_ignores_worktree_user_site(wt: Path):
    # HOME is the worktree, so a committed usercustomize.py in the user site must not run.
    marker = wt.parent / (wt.name + "-pymarker")
    site = subprocess.run(
        ["python3", "-c", "import site; print(site.getusersitepackages())"],
        env={**os.environ, "HOME": str(wt)}, capture_output=True, text=True).stdout.strip()
    Path(site).mkdir(parents=True)
    (Path(site) / "usercustomize.py").write_text(f"open({str(marker)!r}, 'w').close()\n")
    out = bash(wt, "python3 -c pass")
    assert "exit code: 0" in out
    assert not marker.exists()
