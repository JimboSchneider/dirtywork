"""A task or feedback text read from a file, and its size limit (leaf module: imports nothing
from the package)."""
from __future__ import annotations

from pathlib import Path

MAX_TEXT_CHARS = 64_000


def read_text_file(path, what: str, *, bounded: bool = False) -> str:
    """The text of the `what` file at `path`. ValueError with the whole message otherwise.
    `bounded`: a text over MAX_TEXT_CHARS is refused, and no more of it is read than it takes to
    know."""
    try:
        with Path(path).expanduser().open(encoding="utf-8") as file:
            text = file.read(MAX_TEXT_CHARS + 1 if bounded else -1)
    except (OSError, ValueError) as e:
        raise ValueError(f"cannot read {what} file '{path}': {e}") from None
    if bounded and len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"{what} file '{path}' is over the {MAX_TEXT_CHARS}-char limit")
    return text


def check_text_length(text: str, what: str) -> None:
    if len(text) > MAX_TEXT_CHARS:
        raise ValueError(f"{what} is {len(text)} chars, over the {MAX_TEXT_CHARS}-char limit")
