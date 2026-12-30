"""Symlink-safe opens (#96): open_nofollow() for the last path component, open_below() for every
component below a folder."""
from __future__ import annotations

import os

__all__ = ["open_below", "open_nofollow"]


def open_nofollow(path, flags: int, mode: int = 0o600, *, cloexec: bool = False,
                  nonblock: bool = False) -> int:
    """os.open(path, flags, mode) that refuses a symlink at the final path
    component: O_NOFOLLOW (plus O_CLOEXEC / O_NONBLOCK when asked)."""
    extra = os.O_NOFOLLOW
    if cloexec:
        extra |= os.O_CLOEXEC
    if nonblock:
        extra |= os.O_NONBLOCK
    return os.open(str(path), flags | extra, mode)


def open_below(folder, parts) -> int:
    """A descriptor to read the file `parts` below `folder`, with no symlink followed at any of
    them, where open_nofollow() looks at the last one only. A FIFO does not make it wait."""
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    for part in parts:
        parent = fd
        try:
            fd = os.open(part, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        finally:
            os.close(parent)
    return fd
