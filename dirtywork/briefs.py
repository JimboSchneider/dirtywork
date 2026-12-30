"""The briefs of a batch (issue #110): read them, and say what is wrong with each. Nothing
here looks at a repository or a model server."""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

from .textfile import check_task_text, read_task_file, read_text_file

TASK_KEYS = ("task", "task_file")


class BriefError(Exception):
    """The input as a whole cannot be read as briefs; the text is the whole message."""


@dataclass(frozen=True)
class Brief:
    number: int             # from 1, the order of the report
    task: str
    flags: dict[str, str]   # flag dest to its value as text, for this brief alone


def read_briefs(files: list[Path], allowed: set[str],
                known: set[str] = frozenset()) -> tuple[list[Brief], list[tuple[int, str]]]:
    """One `.json` file with a list, or text files with one brief each. `allowed` are the keys an
    entry may set, `known` those that are a flag at all. Returns the good briefs and the first
    problem of each bad one, as (brief number, text)."""
    if any(path.suffix.lower() == ".json" for path in files):
        if len(files) > 1:
            raise BriefError("a .json file of briefs must be the only file")
        entries = _read_list(files[0])
        folder = files[0].expanduser().parent
        readers = [lambda e=entry: _from_entry(e, folder, allowed, known) for entry in entries]
    else:
        readers = [lambda p=path: (read_task_file(p), {}) for path in files]
    briefs, problems = [], []
    for number, read in enumerate(readers, 1):
        try:
            briefs.append(Brief(number, *read()))
        except ValueError as e:
            problems.append((number, str(e)))
    return briefs, problems


class _Repeated:
    """An object of the file that gives a key twice. json would keep the last value and drop the
    other without a word, a whole task perhaps."""

    def __init__(self, key: str):
        self.key = key


def _object(pairs: list):
    seen = set()
    for key, _ in pairs:
        if key in seen:
            return _Repeated(key)
        seen.add(key)
    return dict(pairs)


def _read_list(path: Path) -> list:
    try:
        data = json.loads(read_text_file(path, "brief"), object_pairs_hook=_object)
    except (ValueError, RecursionError) as e:
        raise BriefError(f"cannot read the briefs of '{path}': {e}") from None
    if not isinstance(data, list) or not data:
        raise BriefError(f"'{path}' must hold a list with at least one brief")
    return data


def _from_entry(entry, folder: Path, allowed: set[str], known: set[str]) -> tuple:
    """(task, flags) of one entry of the list; ValueError with its first problem."""
    if isinstance(entry, _Repeated):
        raise ValueError(f"'{entry.key}' is given twice")
    if not isinstance(entry, dict):
        raise ValueError("a brief must be an object")
    if sum(key in entry for key in TASK_KEYS) != 1:
        raise ValueError("a brief has exactly one of 'task' and 'task_file'")
    flags = {}
    for key, value in entry.items():
        if key in TASK_KEYS:
            continue
        # The exact name: the command line takes shortened flags, and "sand" must not be --sandbox.
        if key not in allowed:
            raise ValueError(f"'{key}' cannot be set by a brief" if key in known
                             else f"unknown key '{key}'")
        flags[key] = _flag_value(key, value)
    return _task(entry, folder), flags


def _task(entry: dict, folder: Path) -> str:
    key = next(key for key in TASK_KEYS if key in entry)
    value = entry[key]
    if not isinstance(value, str):
        raise ValueError(f"'{key}' must be text")
    if key == "task_file":
        return read_task_file(value, beside=folder, regular=True)
    _check_utf8(value, "the task")
    check_task_text(value, "the task")
    return value


def _flag_value(key: str, value) -> str:
    """A flag's value as the command line would give it."""
    # isfinite only of a float: a whole number too large for one raises OverflowError.
    number = (isinstance(value, int) and not isinstance(value, bool)
              or isinstance(value, float) and math.isfinite(value))
    if not (number or isinstance(value, str)):
        raise ValueError(f"'{key}' must be text or a number")
    text = str(value)
    if "\0" in text:
        raise ValueError(f"'{key}' holds a NUL character")
    _check_utf8(text, f"'{key}'")
    return text


def _check_utf8(text: str, what: str) -> None:
    """A lone surrogate, which JSON allows, fits no file and no command line."""
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        raise ValueError(f"{what} holds a lone surrogate") from None
