"""What tests need so that they run directly on Windows too (issue #96). Imported, never collected.

dirtywork refuses host runs and `runs clean` directly on Windows, and both refusals stay.
pass_the_windows_stops() lets the tests reach the code behind them. The refusals
themselves are tested in tests/test_windows_stops.py, on every system.
"""
from __future__ import annotations

import json
import ntpath
import os
import re
import shutil
import stat
from pathlib import Path

import pytest

from dirtywork import __main__ as cli
from dirtywork import runner, runs, tools
from dirtywork.firewall import PolicyContext
from dirtywork.firewall_gate import policy_context_for

WINDOWS = os.name == "nt"

# The real check, for the tests of the refusal.
REAL_OWNER_CHECK = runs._run_json_owned_by_current_user

host_mode_only = pytest.mark.skipif(
    WINDOWS, reason="only a host run reaches this, and host runs are refused directly on Windows")
known_windows_limit = pytest.mark.skipif(
    WINDOWS, reason="a known limit directly on Windows, listed on issue #96")
needs_fifo = pytest.mark.skipif(
    not hasattr(os, "mkfifo"), reason="this system has no FIFO files")
needs_uid = pytest.mark.skipif(
    not hasattr(os, "getuid"), reason="this system has no user ids")


def host_root(path: str) -> str:
    """An absolute path as the firewall's rules read one: no drive letter, forward slashes."""
    return ntpath.splitdrive(path)[1].replace("\\", "/")


def stand_in_policy_context(sandbox_mode, worktree):
    """policy_context_for, with a worktree root that the host rules can read. It stays a
    host context: with a Docker one, the host tests would check the Docker case twice."""
    if sandbox_mode != "none" or worktree is None:
        return policy_context_for(sandbox_mode, worktree)
    return PolicyContext("host", (host_root(os.path.realpath(worktree)),))


def has_run_json(run_dir) -> bool:
    """The stand-in for the owner check: a run without run.json is still refused."""
    return (Path(run_dir) / "run.json").is_file()


def git_bash(git: str | None) -> str | None:
    """The bash that Git for Windows brings along, found from its git; None if there is none.
    The plain name `bash` starts the WSL launcher on Windows."""
    for folder in Path(git).parents if git else ():
        bash = folder / "bin" / "bash.exe"
        if bash.is_file():
            return str(bash)
    return None


def pass_the_windows_stops(monkeypatch) -> None:
    """Put the stand-ins in place, wherever the program knows the real functions by name."""
    monkeypatch.setattr(runner, "policy_context_for", stand_in_policy_context)
    monkeypatch.setattr(cli, "policy_context_for", stand_in_policy_context)
    monkeypatch.setattr(runs, "_run_json_owned_by_current_user", has_run_json)
    bash = git_bash(shutil.which("git"))
    if bash is None:
        return
    real_run_capped = tools.run_capped

    def run_capped(argv, **kwargs):
        return real_run_capped([bash if argv[0] == "bash" else argv[0], *argv[1:]], **kwargs)

    monkeypatch.setattr(tools, "run_capped", run_capped)


def storable(name: str, windows: bool = WINDOWS) -> str:
    """`name` as a file or folder can have it. Windows refuses some characters; there each
    becomes U+009B, which it accepts and which has to be escaped in a terminal as well."""
    return re.sub(r'[\x00-\x1f<>:"/\\|?*]', "\x9b", name) if windows else name


def write_lf(path, text: str) -> None:
    """Write `text` as it is. Path.write_text turns every line end into CRLF on Windows."""
    Path(path).write_bytes(text.encode("utf-8"))


def read_events(path) -> list:
    """The events of a transcript, which is UTF-8 on every system."""
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def set_home(monkeypatch, path) -> None:
    """Move the home folder. Windows reads USERPROFILE, the others read HOME."""
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.setenv("USERPROFILE", str(path))


def assert_mode(path, mode: int) -> None:
    """Check the permission bits, where the system has them."""
    if not WINDOWS:
        assert stat.S_IMODE(os.stat(path).st_mode) == mode
