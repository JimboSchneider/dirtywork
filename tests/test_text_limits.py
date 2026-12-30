"""A text file is read no further than its limit allows, and a briefs file may name
only regular files (issue #110)."""
from __future__ import annotations

import os
import threading

import pytest

from dirtywork import textfile
from dirtywork.briefs import read_briefs

from .test_briefs import _json


def _problems(tmp_path, task_file) -> str:
    briefs, problems = read_briefs(_json(tmp_path, [{"task_file": str(task_file)}]), set())
    assert briefs == []
    return problems[0][1]


@pytest.mark.skipif(os.name == "nt", reason="POSIX files")
def test_a_task_file_of_a_brief_that_is_a_fifo(tmp_path):
    fifo = tmp_path / "fifo"
    os.mkfifo(fifo)
    # A writer, so that a reader that opens the FIFO after all does not hang the test.
    threading.Thread(target=lambda: fifo.write_text("from a pipe"), daemon=True).start()
    assert "not a regular file" in _problems(tmp_path, fifo)


@pytest.mark.skipif(os.name == "nt", reason="POSIX links")
def test_a_task_file_is_opened_where_the_check_found_it(tmp_path, monkeypatch):
    """By its resolved path: a link that is changed after the check leads nowhere else."""
    (tmp_path / "real.md").write_text("the task")
    (tmp_path / "link.md").symlink_to("real.md")
    opened, open_path = [], textfile.Path.open

    def note(path, *args, **kwargs):
        opened.append(path)
        return open_path(path, *args, **kwargs)

    monkeypatch.setattr(textfile.Path, "open", note)
    assert textfile.read_task_file("link.md", beside=tmp_path) == "the task"
    assert opened == [tmp_path.resolve() / "real.md"]


class _Endless:
    """An opened file without end that notes how much was asked of it."""
    asked = []

    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def read(self, size=-1):
        self.asked.append(size)
        assert size >= 0, "the whole file was asked for"
        return "x" * size


@pytest.mark.parametrize("read", [
    lambda: textfile.read_task_file("endless"),
    lambda: textfile.read_text_file("endless", "feedback", bounded=True),
], ids=["task", "feedback"])
def test_reading_stops_after_the_limit_and_one_character(monkeypatch, read):
    monkeypatch.setattr(textfile.Path, "open", lambda *a, **k: _Endless())
    monkeypatch.setattr(_Endless, "asked", [])
    with pytest.raises(ValueError, match="over the 64000-char limit"):
        read()
    assert _Endless.asked == [textfile.MAX_TEXT_CHARS + 1]


def test_the_feedback_file_of_resume_is_read_that_way(tmp_path, monkeypatch):
    import argparse

    import dirtywork.__main__ as m

    asked = {}
    monkeypatch.setattr(m, "read_text_file", lambda path, what, **kw: asked.update(kw) or "more")
    assert m._load_feedback(argparse.Namespace(feedback=None, feedback_file="f")) == "more"
    assert asked == {"bounded": True}


def test_an_inline_feedback_has_the_same_limit():
    import argparse

    import dirtywork.__main__ as m

    text = "x" * (textfile.MAX_TEXT_CHARS + 1)
    with pytest.raises(m.PreflightFailure, match="feedback is 64001 chars, over the 64000-char"):
        m._load_feedback(argparse.Namespace(feedback=text, feedback_file=None))
