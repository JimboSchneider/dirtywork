"""briefs.py: the briefs of a batch, read from a JSON file or from text files (issue #110)."""
from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from dirtywork.briefs import Brief, BriefError, read_briefs
from dirtywork.textfile import MAX_TEXT_CHARS

from .platform_helpers import set_home

ALLOWED = {"model", "verify", "max_turns", "temperature", "branch_from"}
KNOWN = ALLOWED | {"sandbox"}
refused_on_windows = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def _json(tmp_path, data) -> list:
    path = tmp_path / "briefs.json"
    path.write_text(data if isinstance(data, str) else json.dumps(data))
    return [path]


def _text(tmp_path, name, text):
    path = tmp_path / name
    path.write_text(text)
    return path


def _problem(tmp_path, entry) -> str:
    briefs, problems = read_briefs(_json(tmp_path, [entry]), ALLOWED, KNOWN)
    assert briefs == [] and [number for number, _ in problems] == [1]
    return problems[0][1]


@refused_on_windows
def test_a_json_list_in_its_order(tmp_path):
    _text(tmp_path, "second.md", "two\n")
    entries = [{"task": "one", "max_turns": 20, "temperature": 0.5, "verify": "true"},
               {"task_file": "second.md"}]
    assert read_briefs(_json(tmp_path, entries), ALLOWED) == ([
        Brief(1, "one", {"max_turns": "20", "temperature": "0.5", "verify": "true"}),
        Brief(2, "two\n", {})], [])


@refused_on_windows
def test_a_briefs_file_in_the_home_folder_finds_its_task_files(tmp_path, monkeypatch):
    # Quoted, or started by a program, no shell has replaced the ~.
    set_home(monkeypatch, tmp_path)
    _text(tmp_path, "t.md", "beside it")
    _json(tmp_path, [{"task_file": "t.md"}])
    assert read_briefs([Path("~/briefs.json")], ALLOWED) == ([Brief(1, "beside it", {})], [])


def test_text_files_hold_one_brief_each(tmp_path):
    files = [_text(tmp_path, "b.md", "bee"), _text(tmp_path, "a.txt", "  \n"),
             tmp_path / "missing.md"]
    briefs, problems = read_briefs(files, ALLOWED)
    assert briefs == [Brief(1, "bee", {})]
    assert [number for number, _ in problems] == [2, 3]
    assert "is empty" in problems[0][1] and "cannot read task file" in problems[1][1]


@pytest.mark.parametrize("data", ["{", "{}", "[]", '"t"', "[" * 100_000],
                         ids=["broken", "object", "empty", "string", "deep"])
def test_a_json_file_that_is_no_list_of_briefs(tmp_path, data):
    with pytest.raises(BriefError):
        read_briefs(_json(tmp_path, data), ALLOWED)


def test_a_json_file_stands_alone(tmp_path):
    with pytest.raises(BriefError, match="only file"):
        read_briefs(_json(tmp_path, [{"task": "t"}]) + [_text(tmp_path, "a.md", "a")], ALLOWED)
    with pytest.raises(BriefError, match="cannot read"):
        read_briefs([tmp_path / "missing.json"], ALLOWED)


@pytest.mark.parametrize("entry,words", [
    ("t", "object"),
    ({}, "exactly one"),
    ({"task": "t", "task_file": "f"}, "exactly one"),
    ({"task": 1}, "'task' must be text"),
    ({"task_file": ["f"]}, "'task_file' must be text"),
    ({"task_file": "missing.md"}, "cannot read task file"),
    ({"task_file": "~no-such-user-here/t.md"}, "outside the folder"),
    ({"task": " \n"}, "empty"),
    ({"task": "x" * (MAX_TEXT_CHARS + 1)}, "limit"),
    ({"task": "\ud800"}, "surrogate"),
    ({"task": "t", "sand": "none"}, "unknown key 'sand'"),
    ({"task": "t", "max-turns": 2}, "unknown key 'max-turns'"),
    ({"task": "t", "sandbox": "none"}, "'sandbox' cannot be set by a brief"),
])
def test_a_bad_entry(tmp_path, entry, words):
    assert words in _problem(tmp_path, entry)


@pytest.mark.parametrize("value", [True, False, None, ["a"], {"a": 1}, float("nan"),
                                   float("inf"), "a\0b", "a\udcff\ud800"])
def test_a_value_that_is_refused(tmp_path, value):
    assert "'verify'" in _problem(tmp_path, {"task": "t", "verify": value})


def test_a_whole_number_too_large_for_a_float_is_a_value(tmp_path):
    briefs, problems = read_briefs(_json(tmp_path, [{"task": "t", "max_turns": 10 ** 400}]),
                                   ALLOWED)
    assert problems == [] and briefs[0].flags == {"max_turns": str(10 ** 400)}


@pytest.mark.parametrize("entry,key", [
    ('{"task": "delete the page", "task": "add a page"}', "task"),
    ('{"task": "t", "max_turns": "many", "max_turns": 3}', "max_turns"),
])
def test_a_repeated_key_is_the_problem_of_its_brief(tmp_path, entry, key):
    briefs, problems = read_briefs(_json(tmp_path, f'[{entry}, {{"task": "ok"}}]'), ALLOWED)
    assert briefs == [Brief(2, "ok", {})]
    assert problems == [(1, f"'{key}' is given twice")]


def test_every_bad_brief_is_named(tmp_path):
    briefs, problems = read_briefs(_json(tmp_path, [{}, {"task": "ok"}, {"task": ""}]), ALLOWED)
    assert briefs == [Brief(2, "ok", {})] and [number for number, _ in problems] == [1, 3]
