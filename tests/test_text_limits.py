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


@pytest.fixture
def swap(tmp_path, monkeypatch):
    """swap(name, by): right after the check, `name` in the folder of the briefs is replaced by a
    link to `by` outside it, or by a pipe when `by` is None."""
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "real.md").write_text("a private text")
    folder = tmp_path / "briefs"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "real.md").write_text("the task")
    (folder / "link.md").symlink_to("sub/real.md")
    check = textfile._inside

    def arrange(name, by):
        def check_and_swap(*args):
            found = check(*args)
            (folder / name).rename(tmp_path / "moved")
            if by is None:
                os.mkfifo(folder / name)
            else:
                (folder / name).symlink_to(tmp_path / by)
            return found
        monkeypatch.setattr(textfile, "_inside", check_and_swap)
        return folder
    return arrange


@pytest.mark.skipif(os.name == "nt", reason="POSIX links")
def test_a_task_file_is_opened_where_the_check_found_it(swap):
    """By its resolved path: a link that is changed after the check leads nowhere else."""
    folder = swap("link.md", "out/real.md")
    assert textfile.read_task_file("link.md", beside=folder) == "the task"


@pytest.mark.skipif(os.name == "nt", reason="POSIX links and pipes")
@pytest.mark.parametrize("name,by,words", [
    ("sub/real.md", "out/real.md", "cannot read task file 'link.md'"),
    ("sub", "out", "cannot read task file 'link.md'"),
    ("sub/real.md", None, "task file 'link.md' is empty"),
], ids=["file", "folder", "pipe"])
def test_what_takes_its_place_after_the_check_is_not_read(swap, name, by, words):
    folder = swap(name, by)
    with pytest.raises(ValueError, match=words):
        textfile.read_task_file("link.md", beside=folder)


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
