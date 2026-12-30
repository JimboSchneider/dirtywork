"""run --task-file (issue #110): the task text from a file, and exactly one source for it."""
from __future__ import annotations

import json

import pytest

from dirtywork.textfile import MAX_TEXT_CHARS

from .test_main import _host_repo, _install_host_harness


def _run(m, tmp_path, *task_args):
    result = tmp_path / "result.json"
    rc = m.main(["run", "--repo", str(tmp_path / "r"), "--sandbox", "none",
                 "--result-file", str(result), *task_args])
    assert json.loads(result.read_text())["exit_code"] == rc
    return rc


def _harness(tmp_path, monkeypatch):
    m = _install_host_harness(monkeypatch, tmp_path)
    _host_repo(tmp_path)
    return m


def _file(tmp_path, content: bytes):
    path = tmp_path / "brief.md"
    path.write_bytes(content)
    return str(path)


def test_the_text_of_the_file_is_the_task(tmp_path, monkeypatch):
    m = _harness(tmp_path, monkeypatch)
    text = "Add a link.\nKeep -- the rest.\n"
    assert _run(m, tmp_path, "--task-file", _file(tmp_path, text.encode())) == 0
    record = json.loads(next((tmp_path / "runs").rglob("run.json")).read_text())
    assert record["task"] == text


def _refused(tmp_path, monkeypatch, capsys, *task_args) -> str:
    """A preflight refusal: exit 2, nothing created. Returns what it said."""
    m = _harness(tmp_path, monkeypatch)
    assert _run(m, tmp_path, *task_args) == 2
    assert not (tmp_path / "runs").exists()
    assert not (tmp_path / "r" / ".worktrees").exists()
    return capsys.readouterr().err


def test_both_a_task_and_a_file_are_refused(tmp_path, monkeypatch, capsys):
    err = _refused(tmp_path, monkeypatch, capsys, "t", "--task-file", _file(tmp_path, b"u"))
    assert "exactly one" in err


def test_neither_a_task_nor_a_file_is_refused(tmp_path, monkeypatch, capsys):
    assert "exactly one" in _refused(tmp_path, monkeypatch, capsys)


@pytest.mark.parametrize("content, said", [
    (b"", "is empty"),
    (b" \n\t\n", "is empty"),
    (b"\xff\xfe broken", "cannot read task file"),
    (b"x" * (MAX_TEXT_CHARS + 1), f"over the {MAX_TEXT_CHARS}-char limit"),
])
def test_a_file_that_is_no_task_is_refused(tmp_path, monkeypatch, capsys, content, said):
    assert said in _refused(tmp_path, monkeypatch, capsys, "--task-file", _file(tmp_path, content))


def test_a_missing_file_is_refused(tmp_path, monkeypatch, capsys):
    err = _refused(tmp_path, monkeypatch, capsys, "--task-file", str(tmp_path / "nope.md"))
    assert "cannot read task file" in err


@pytest.mark.parametrize("argv, task", [
    (["t", "--repo", "r"], "t"),
    (["--repo", "r", "t"], "t"),
    (["--repo", "r", "--", "-t"], "-t"),
    (["--allow-network", "t", "--repo", "r"], "t"),
    (["--repo", "r", "--sandbox", "none", "t", "--max-turns", "3"], "t"),
    (["--repo", "r", "--task-file", "f"], None),
])
def test_the_orders_of_flags_and_task_still_parse(argv, task):
    import dirtywork.__main__ as m
    args = m._parse_args(["run", *argv])
    assert (args.task, str(args.repo)) == (task, "r")
