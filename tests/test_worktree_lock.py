"""One `git worktree add` at a time in a repository (issue #110): runs started together
must not fail on each other's half-written worktrees."""
from __future__ import annotations

import contextlib
import errno
import os
import signal
import threading

import pytest

from dirtywork import cancel, rundir, workspace
from dirtywork.workspace import create_worktree

from .test_main import _host_repo


def _lock(repo):
    return rundir.file_lock(workspace.common_git_dir(repo) / workspace.WORKTREE_LOCK,
                            0, OSError, "held by the test")


def _in_thread(repo, slug):
    made = []
    thread = threading.Thread(target=lambda: made.append(create_worktree(repo, slug, None)),
                              daemon=True)
    thread.start()
    return thread, made


def test_a_second_worktree_waits_for_the_first(tmp_path):
    repo = _host_repo(tmp_path)
    with _lock(repo):
        thread, made = _in_thread(repo, "second")
        thread.join(1)
        assert thread.is_alive() and not (repo / ".worktrees").exists()
    thread.join(60)
    assert made == [repo / ".worktrees" / "dw-second"]


def test_the_lock_is_held_while_git_adds(tmp_path, monkeypatch):
    repo, real, free = _host_repo(tmp_path), workspace._git, []

    def git(where, *args):
        if args[:2] == ("worktree", "add"):     # whoever can take the lock now was not kept out
            with contextlib.suppress(OSError), _lock(repo):
                free.append(args)
        return real(where, *args)

    monkeypatch.setattr(workspace, "_git", git)
    assert create_worktree(repo, "one", None).is_dir()
    assert not free


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
def test_a_signal_ends_the_wait(tmp_path, monkeypatch):
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(workspace, "LOCK_WAIT_SECONDS", 5)
    with _lock(repo), cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)         # held, as it is after the slug is made
        with pytest.raises(cancel.RunCancelled):
            create_worktree(repo, "stopped", None)
    assert not (repo / ".worktrees").exists()


def test_a_lock_that_cannot_be_made_is_done_without(tmp_path):
    repo = _host_repo(tmp_path)
    (workspace.common_git_dir(repo) / workspace.WORKTREE_LOCK).mkdir()
    assert create_worktree(repo, "unlocked", None).is_dir()


def test_a_lock_that_cannot_be_locked_is_done_without(tmp_path, monkeypatch):
    fcntl = pytest.importorskip("fcntl")
    repo = _host_repo(tmp_path)

    def no_locks_here(fd, operation):
        raise OSError(errno.ENOLCK, "no locks on this filesystem")

    monkeypatch.setattr(fcntl, "flock", no_locks_here)
    monkeypatch.setattr(workspace, "LOCK_WAIT_SECONDS", 600)     # it must not wait for this
    thread, made = _in_thread(repo, "unlocked")
    thread.join(30)
    assert made and made[0].is_dir()
