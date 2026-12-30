# Refuse every command directly on Windows

**Goal:** the first of the two pull requests of [the design](../specs/2026-12-30-windows-dropped-design.md):
every command is refused directly on Windows and points to WSL2.

**Files:** `dirtywork/__main__.py` (the check), `dirtywork/batch.py` (its own check goes),
`tests/test_windows_refused.py` (new), `tests/test_batch_from_run.py` (the test of the old check goes).

**Steps**

- [x] Program, tests and docs back to `main` (a commit on top, nothing is rewritten).
- [x] The brief below, by dirtywork 0.16.0 with the local worker; compare every byte with the tested
      reference; full suite and dashboard tests on the Mac.
- [x] Docs, by Claude: `README.md`, `docs/security.md`, `docs/operating.md`, the machine contract, the
      skill. They say what is refused and where to go, and no longer what works directly on Windows.
- [x] Ledger: this run, the run "briefs" and the second Windows run.
- [x] After the push: in the Windows job, `tests/test_windows_refused.py` must pass. (All 12 did.)

**What the review looks for:** a command that gets past the check; something that runs before it (an
import that fails on Windows would hide the advice); a doc that still promises something directly on Windows.

## The brief

``````text
Direct Windows support is dropped (issue #96). Every `dirtywork` command is refused there, before it touches a file or a process, and points to WSL2. The check stands once, at the start of `main()`, so the one that only `batch` had goes. `--version` and `--help` still answer. Keep the code DRY and SOLID: one check, one text.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/batch.py`, `tests/test_batch_from_run.py`, `tests/test_windows_refused.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_windows_refused.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1532-1533 at the base; the nearest definition above the change is `main` (line 1531). OLD has 2 lines, NEW has 5 lines.

OLD:
`````text
    args = _parse_args(argv)
    if args.cmd == "dashboard":
`````

NEW:
`````text
    args = _parse_args(argv)
    if os.name == "nt":     # every command: what they rely on (process groups, user ids) is not there
        _err("dirtywork does not run directly on Windows. Use dirtywork inside WSL2.")
        return 2
    if args.cmd == "dashboard":
`````

## PAIR 2
FILE: dirtywork/batch.py
KIND: edit_file
old is lines 23-27 at the base; the nearest definition above the change is `dispatch` (line 21). OLD has 5 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    from . import __main__ as cli     # lazy: __main__ imports this module
    if os.name == "nt":
        cli._err("dirtywork batch does not run on Windows")
        return 2
    try:
`````

NEW:
`````text
    from . import __main__ as cli     # lazy: __main__ imports this module
    try:
`````

## PAIR 3
FILE: tests/test_batch_from_run.py
KIND: edit_file
old is lines 46-55 at the base; the nearest definition above the change is `fail` (line 38). OLD has 10 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert not plan.folder.exists()


def test_windows_is_refused(monkeypatch, capsys):
    monkeypatch.setattr(batch.os, "name", "nt")
    assert batch.dispatch(None) == 2
    assert "does not run on Windows" in capsys.readouterr().err


def test_set_up_keeps_the_worktrees_out_of_git(tmp_path, monkeypatch):
`````

NEW:
`````text
    assert not plan.folder.exists()


def test_set_up_keeps_the_worktrees_out_of_git(tmp_path, monkeypatch):
`````

## PAIR 4
FILE: tests/test_windows_refused.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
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
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_windows_refused.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_windows_refused.py tests/test_batch_from_run.py` (expect `17 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "words", after the review

The review of the refusal found no way past it. It found that the docstring of the new tests claims more
than they prove, and four sentences in the docs, which Claude corrected.

``````text
The docstring of `tests/test_windows_refused.py` claims more than its tests prove. It gets the true words; no code changes (issue #96).

Touch ONLY these files: `tests/test_windows_refused.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_windows_refused.py`, not `/work/tests/test_windows_refused.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_windows_refused.py
KIND: edit_file
old is lines 1-4 at the base. OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
"""Directly on Windows every command is refused and points to WSL2 (issue #96). These tests run on
every system: they give the command an `os` that says Windows and can do nothing else, so a command
that touched a file or a process before the refusal would fail here."""
from __future__ import annotations
`````

NEW:
`````text
"""Directly on Windows every command is refused and points to WSL2 (issue #96). These tests run on
every system: they give `__main__` an `os` that only says Windows, and check the exit code and the
text. They do not prove that nothing ran before the check."""
from __future__ import annotations
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_windows_refused.py` (expect `12 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
