"""A task or feedback text read from a file, and its size limit (imports nothing from the
package but osfs)."""
from __future__ import annotations

import os
import stat
from pathlib import Path

from .osfs import open_below

MAX_TEXT_CHARS = 64_000


class _NotAllowed(Exception):
    """Why a briefs file may not name this file."""


def _inside(path, folder: Path) -> Path:
    """Where `path` leads from `folder`, links followed. The text goes to the model server and
    into the report, so it must not come from a private file of the user's: none outside the
    folder, and none that is hidden, such as the .env beside the briefs."""
    root = folder.resolve()
    full = (root / path).resolve()
    if str(path).startswith("~") or not full.is_relative_to(root):
        raise _NotAllowed("is outside the folder of the briefs file")
    if any(part.startswith(".") for part in full.relative_to(root).parts):
        raise _NotAllowed("is hidden: a part of its path starts with a dot")
    return full


def _open_inside(full: Path, folder: Path) -> int:
    """A descriptor of the file that `_inside` found: whoever can write to the folder could put a
    link or a pipe there after `_inside` looked."""
    root = folder.resolve()
    return open_below(root, full.relative_to(root).parts)


def read_text_file(path, what: str, *, beside: Path | None = None, bounded: bool = False,
                   regular: bool = False) -> str:
    """The text of the `what` file at `path`. A briefs file names its file with `beside`, its own
    folder; `_inside` says which files it may name. ValueError with the whole message otherwise.
    `bounded`: a text over MAX_TEXT_CHARS is refused, and no more of it is read than it takes to
    know. `regular`: no pipe or device, for a path that the user did not type: a FIFO would wait
    and /dev/zero would not end."""
    try:
        full = Path(path).expanduser() if beside is None else _inside(path, beside)
        if regular and not stat.S_ISREG(os.stat(full).st_mode):
            raise OSError("not a regular file")
        with (full.open(encoding="utf-8") if beside is None
              else open(_open_inside(full, beside), encoding="utf-8")) as file:
            text = file.read(MAX_TEXT_CHARS + 1 if bounded else -1)
    except _NotAllowed as e:
        raise ValueError(f"{what} file '{path}' {e}") from None
    except (OSError, ValueError, RuntimeError) as e:     # RuntimeError: ~ of an unknown user
        raise ValueError(f"cannot read {what} file '{path}': {e}") from None
    if bounded and len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"{what} file '{path}' is over the {MAX_TEXT_CHARS}-char limit")
    return text


def check_text_length(text: str, what: str) -> None:
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"{what} is {len(text)} chars, over the {MAX_TEXT_CHARS}-char limit")


def check_task_text(text: str, what: str) -> None:
    """What a task from a file or from a briefs list must be."""
    if not text.strip():
        raise ValueError(f"{what} is empty")
    check_text_length(text, "task")


def read_task_file(path, *, beside: Path | None = None, regular: bool = False) -> str:
    text = read_text_file(path, "task", beside=beside, bounded=True, regular=regular)
    check_task_text(text, f"task file '{path}'")
    return text
