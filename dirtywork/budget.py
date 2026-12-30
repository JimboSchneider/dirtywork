from __future__ import annotations

import os
import stat
from dataclasses import dataclass
from pathlib import Path

from .tools import is_temp_name

DEFAULT_MAX_WORKTREE_MB = 2048
DEFAULT_MAX_WORKTREE_FILES = 200_000


class BudgetExceeded(Exception):
    """Raised when a worktree exceeds a configured disk/file-count budget."""

    def __init__(self, reason: str):
        super().__init__(reason)
        self.reason = reason


@dataclass
class BudgetReport:
    bytes: int
    files: int
    escaping_symlinks: list
    violation: str | None
    # Spec §2.5: staging temps this walk removed. Defaulted and LAST, so every
    # existing four-positional construction stays valid; 0 unless the caller
    # asked for the sweep.
    swept: int = 0


class _UnreadableDir(Exception):
    def __init__(self, path: str):
        self.path = path


def _is_escaping(dirpath: str, target: str, root: str) -> bool:
    """A symlink target counts as escaping if it is absolute (regardless of
    where it actually points — matching the SP2 export validator's rule) or,
    for a relative target, if normalizing it against the symlink's own
    directory lands outside `root`."""
    if os.path.isabs(target):
        return True
    candidate = os.path.normpath(os.path.join(dirpath, target))
    root_norm = os.path.normpath(root)
    return not (candidate == root_norm or candidate.startswith(root_norm + os.sep))


def measure_worktree(worktree: Path, *, max_bytes: int, max_files: int,
                     sweep_temps: bool = False) -> BudgetReport:
    """`sweep_temps` (spec §2.5) removes a leftover `.dw-tmp.<name>.<8 hex>`
    staging file as this walk passes it, rather than counting it. Folded in
    here so the sweep costs NO second traversal: HostSandbox already walks the
    worktree at start and again at finalize. A swept entry is not counted
    toward `files`/`bytes` -- it is about to stop existing."""
    root = str(worktree)
    total_bytes = 0
    total_files = 0
    swept = 0
    escaping: list = []

    def _onerror(err: OSError) -> None:
        raise _UnreadableDir(err.filename or str(err))

    try:
        for dirpath, dirnames, filenames, dirfd in os.fwalk(
            root, onerror=_onerror, follow_symlinks=False
        ):
            for name in dirnames + filenames:
                try:
                    st = os.stat(name, dir_fd=dirfd, follow_symlinks=False)
                except OSError as e:
                    raise _UnreadableDir(e.filename or str(e))
                if sweep_temps and stat.S_ISREG(st.st_mode) and is_temp_name(name):
                    try:
                        os.unlink(name, dir_fd=dirfd)
                    except OSError:
                        pass          # still there next walk; never fail a run for it
                    else:
                        swept += 1
                        continue
                total_files += 1
                total_bytes += (
                    st.st_blocks * 512 if hasattr(st, "st_blocks") else st.st_size
                )
                if stat.S_ISLNK(st.st_mode):
                    target = os.readlink(name, dir_fd=dirfd)
                    if _is_escaping(dirpath, target, root):
                        rel = os.path.relpath(os.path.join(dirpath, name), root)
                        escaping.append(rel)
                if total_bytes > max_bytes:
                    return BudgetReport(
                        total_bytes, total_files, escaping,
                        f"worktree exceeds {max_bytes // (1024 * 1024)} MB", swept,
                    )
                if total_files > max_files:
                    return BudgetReport(
                        total_bytes, total_files, escaping,
                        f"worktree exceeds {max_files} entries", swept,
                    )
    except _UnreadableDir as e:
        return BudgetReport(total_bytes, total_files, escaping,
                             f"unreadable directory: {e.path}", swept)

    return BudgetReport(total_bytes, total_files, escaping, None, swept)
