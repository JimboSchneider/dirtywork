"""Directly on Windows every command is refused and points to WSL2 (issue #96). These tests run on
every system: they give the command an `os` that says Windows and can do nothing else, so a command
that touched a file or a process before the refusal would fail here."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from dirtywork import __main__ as m

REFUSAL = "error: dirtywork does not run directly on Windows. Use dirtywork inside WSL2.\n"


@pytest.fixture(autouse=True)
def on_windows(monkeypatch):
    monkeypatch.setattr(m, "os", SimpleNamespace(name="nt"))


@pytest.mark.parametrize("argv", [
    ["run", "--repo", "r", "task"],
    ["run", "--repo", "r", "--sandbox", "none", "task"],
    ["resume", "slug"],
    ["batch", "--repo", "r", "one", "two"],
    ["runs", "list"],
    ["runs", "clean", "slug", "--force"],
    ["bench"],
    ["dashboard"],
    ["contract"],
    ["init"],
], ids=" ".join)
def test_every_command_is_refused(argv, capsys):
    assert m.main(argv) == 2
    assert capsys.readouterr() == ("", REFUSAL)


@pytest.mark.parametrize("flag", ["--version", "--help"])
def test_the_version_and_the_help_still_answer(flag, capsys):
    with pytest.raises(SystemExit) as end:
        m.main([flag])
    assert end.value.code == 0
    out, err = capsys.readouterr()
    assert "dirtywork" in out and err == ""
