"""A text file is read no further than its limit allows (issue #110)."""
from __future__ import annotations

import pytest

from dirtywork import textfile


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
    lambda: textfile.read_text_file("endless", "task", bounded=True),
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
