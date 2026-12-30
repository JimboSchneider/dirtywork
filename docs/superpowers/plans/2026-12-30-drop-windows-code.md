# Remove what only Windows used

**Goal:** the second of the two pull requests of [the design](../specs/2026-12-30-windows-dropped-design.md).
Every command is refused directly on Windows, so the code, the tests and the CI job that existed only for
it go. Nothing changes on Linux and macOS: no behaviour, no order of side effects, no message, no exit code.

**Rules for every brief**

- The package must still import on Windows (`import fcntl` stays inside `file_lock`), or a traceback hides
  the refusal. `tests/test_windows_import.py` imitates what Windows lacks and guards this.
- A skip mark with a second reason (root, no `bash`, the Python version) keeps that reason.
- Risky paths touched: `dirtywork/sandbox/` (brief "sandbox") and `.github/workflows/ci.yml` (brief "job").
  `gate` must need the same jobs as before.

**Steps**

- [x] A complete tested version in a scratch folder: 5,504 passed, 1 skipped, dashboard tests 211 passed. An
      independent review compared every changed function and found no change on Linux and macOS; its four
      small remarks are in.
- [x] Cut into eight briefs. Each was replayed byte for byte, and the tests it touches pass with that part alone.
- [x] Seven briefs as one `dirtywork batch` (released 0.16.0, four at a time, sampler on), all from the
      same commit. They share no file.
- [x] "osfs" alone afterwards, because `procs.py` and others import from it until the batch is merged.
- [x] Compare every byte with the tested version; full suite and dashboard tests on the Mac.
- [x] Docs, by Claude: one sentence each in `docs/security.md` and the machine contract. The rest went
      with the first pull request.
- [x] Ledger, section "Second step".

**What the review looks for:** a caller that still passes a removed parameter; a test of Linux or macOS
behaviour that went with the Windows ones; anything that still names the CI job or its report.

## Brief "procs"

``````text
Remove the Windows branches from `dirtywork/procs.py` and `dirtywork/resume.py`, with their tests. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `dirtywork/procs.py`, `dirtywork/resume.py`, `tests/test_procs.py`, `tests/test_resume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/procs.py`, not `/work/dirtywork/procs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

FIRST, before any pair, run exactly this command once with the bash tool, and never again. It deletes whole blocks of lines in `dirtywork/procs.py`, `tests/test_procs.py`, `tests/test_resume.py`; the pairs below fit the file as the command leaves it:

`````text
python3 -c "
import pathlib
for f, a, b in [('dirtywork/procs.py', 39, 132),
                ('tests/test_procs.py', 282, 329),
                ('tests/test_procs.py', 177, 279),
                ('tests/test_resume.py', 101, 158)]:
    p = pathlib.Path(f); s = p.read_text().splitlines(True); del s[a - 1:b]; p.write_text(''.join(s))
"
`````

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 7-13 after the command. OLD has 7 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from dataclasses import dataclass
from . import cancel, osfs
from .osfs import (CREATE_SUSPENDED, ERROR_NO_MORE_FILES, INVALID_HANDLE_VALUE, JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
                   JobObjectExtendedLimitInformation, PROCESS_SET_QUOTA, PROCESS_TERMINATE,
                   TH32CS_SNAPTHREAD, THREAD_SUSPEND_RESUME, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
                   THREADENTRY32)
from ctypes import byref, sizeof
`````

NEW:
`````text
from dataclasses import dataclass
from . import cancel
`````

## PAIR 2
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 39-46 after the command; the nearest definition above the change is `_spawn` (line 39). OLD has 8 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def _spawn(argv, *, cwd, env, stdin, kill_group):
    """(proc, tree) or a Captured describing why the child could not be started.
    POSIX: exactly today's Popen call. Windows with kill_group: the job branch."""
    if os.name == "nt" and kill_group:
        return _spawn_windows(argv, cwd=cwd, env=env, stdin=stdin)
    try:
        proc = subprocess.Popen(
            argv,
`````

NEW:
`````text
def _spawn(argv, *, cwd, env, stdin, kill_group):
    """The Popen, or a Captured describing why the child could not be started."""
    try:
        return subprocess.Popen(
            argv,
`````

## PAIR 3
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 55-77 after the command; the nearest definition above the change is `_spawn` (line 39). OLD has 23 lines, NEW has 6 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        return Captured(returncode=None, output=str(e).encode(), truncated=False, timed_out=False)
    return proc, None


def _kill_tree(proc, tree, kill_group: bool):
    """Unconditional, clean exit included -- as today. Returns None, or a
    string run_capped appends to the output describing a kill or close that
    failed, so a Windows kill that did not happen is never silent. POSIX
    always returns None (byte-identical behaviour)."""
    if tree is not None:
        win = osfs.win32()
        notes = []
        if not win.TerminateJobObject(tree.job, 1):      # replaces _kill_group(proc.pid)
            notes.append(f"TerminateJobObject failed [WinError {win.get_last_error()}]")
            try:
                proc.kill()                                # fall back to the child alone
            except OSError as e:
                notes.append(f"TerminateProcess failed: {e}")
        for h in (tree.job, tree.proc):                    # KILL_ON_JOB_CLOSE: belt to TerminateJobObject's braces
            if not win.CloseHandle(h):
                notes.append(f"CloseHandle({h}) failed [WinError {win.get_last_error()}]")
        return "process-tree kill: " + "; ".join(notes) if notes else None
    if kill_group:
`````

NEW:
`````text
        return Captured(returncode=None, output=str(e).encode(), truncated=False, timed_out=False)


def _kill_tree(proc, kill_group: bool):
    """Unconditional, clean exit included."""
    if kill_group:
`````

## PAIR 4
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 83-87 after the command; the nearest definition above the change is `_kill_tree` (line 59). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
            pass
    return None


def run_capped(argv: list[str], *, timeout: float, cwd=None, env=None,
`````

NEW:
`````text
            pass


def run_capped(argv: list[str], *, timeout: float, cwd=None, env=None,
`````

## PAIR 5
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 92-98 after the command; the nearest definition above the change is `run_capped` (line 87). OLD has 7 lines, NEW has 7 lines.

OLD:
`````text
    pipe from filling, even past the cap), and enforce `timeout` by killing
    the whole process group (POSIX) or job (Windows) so backgrounded children cannot outlive the call.
    """
    # Issue #211: from the fork inside Popen until the try below owns the
    # child, a cancel must not raise -- the child would have no owner and,
    # in its own session or job, would outlive the run. Hold it across the
    # handoff; it is raised inside the try, where the tree is killed.
`````

NEW:
`````text
    pipe from filling, even past the cap), and enforce `timeout` by killing
    the whole process group so backgrounded children cannot outlive the call.
    """
    # Issue #211: from the fork inside Popen until the try below owns the
    # child, a cancel must not raise -- the child would have no owner and,
    # in its own session, would outlive the run. Hold it across the
    # handoff; it is raised inside the try, where the tree is killed.
`````

## PAIR 6
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 110-111 after the command; the nearest definition above the change is `run_capped` (line 87). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
        return spawned
    proc, tree = spawned
`````

NEW:
`````text
        return spawned
    proc = spawned
`````

## PAIR 7
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 157-170 after the command; the nearest definition above the change is `_feed` (line 135). OLD has 14 lines, NEW has 12 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        # Ctrl-C or a cancel signal (issue #211) after the child was started.
        # It is in its own session or job, so nothing else will stop it: kill
        # it, then let the interrupt go on.
        _kill_tree(proc, tree, kill_group)
        raise

    trailer = _kill_tree(proc, tree, kill_group)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        if tree is not None:                                   # POSIX: unchanged (pass)
            note = f"child pid {proc.pid} NOT confirmed dead after 5s"
            trailer = f"{trailer}; {note}" if trailer else f"process-tree kill: {note}"
    reader.join(timeout=5)
`````

NEW:
`````text
        # Ctrl-C or a cancel signal (issue #211) after the child was started.
        # It is in its own session, so nothing else will stop it: kill
        # it, then let the interrupt go on.
        _kill_tree(proc, kill_group)
        raise

    _kill_tree(proc, kill_group)
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        pass
    reader.join(timeout=5)
`````

## PAIR 8
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 176-179 after the command; the nearest definition above the change is `_feed` (line 135). OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        trunc = truncated
    if trailer:
        out = out + b"\n[dirtywork] " + trailer.encode()
    returncode = None if timed_out else proc.returncode
`````

NEW:
`````text
        trunc = truncated
    returncode = None if timed_out else proc.returncode
`````

## PAIR 9
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 11-16 at the base. OLD has 6 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from . import osfs
from .osfs import PROCESS_QUERY_LIMITED_INFORMATION, ERROR_ACCESS_DENIED, STILL_ACTIVE
from .rundir import iter_run_dirs, read_run_json, run_json_or_none
from .sandbox import docker_args, docker_cli, export
from .workspace import read_tree_command
from ctypes import byref, c_uint32
`````

NEW:
`````text
from .rundir import iter_run_dirs, read_run_json, run_json_or_none
from .sandbox import docker_args, docker_cli, export
from .workspace import read_tree_command
`````

## PAIR 10
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 273-281 at the base; the nearest definition above the change is `pid_alive` (line 273). OLD has 9 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def pid_alive(pid, *, win=None) -> bool:
    """Is `pid` a live process? POSIX: os.kill(pid, 0). Windows: OpenProcess +
    GetExitCodeProcess -- never os.kill, whose signal 0 is CTRL_C_EVENT and
    would Ctrl-C the operator's own console (#96). `win` is for tests."""
    if not usable_pid(pid):
        return False
    if os.name == "nt":
        return _pid_alive_windows(pid, osfs.win32() if win is None else win)
    try:
`````

NEW:
`````text
def pid_alive(pid) -> bool:
    """Is `pid` a live process? os.kill(pid, 0)."""
    if not usable_pid(pid):
        return False
    try:
`````

## PAIR 11
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 289-302 at the base; the nearest definition above the change is `pid_alive` (line 273). OLD has 14 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    return True


def _pid_alive_windows(pid: int, win) -> bool:
    h = win.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return win.get_last_error() == ERROR_ACCESS_DENIED   # exists, not ours -- POSIX PermissionError -> True
    code = c_uint32()
    ok = win.GetExitCodeProcess(h, byref(code))
    win.CloseHandle(h)
    return bool(ok) and code.value == STILL_ACTIVE


def _gerund(action: str) -> str:
`````

NEW:
`````text
    return True


def _gerund(action: str) -> str:
`````

## PAIR 12
FILE: tests/test_procs.py
KIND: edit_file
old is lines 6-8 after the command. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
import time

import pytest
`````

NEW:
`````text
import time
from types import SimpleNamespace

import pytest
`````

## PAIR 13
FILE: tests/test_procs.py
KIND: edit_file
old is lines 10-11 after the command. OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
from dirtywork import procs
from dirtywork.procs import Captured, MAX_CAPTURE_BYTES, run_capped, _spawn_windows, _kill_tree, _Tree, _fail
`````

NEW:
`````text
from dirtywork import procs
from dirtywork.procs import Captured, MAX_CAPTURE_BYTES, run_capped, _kill_tree
`````

## PAIR 14
FILE: tests/test_procs.py
KIND: edit_file
old is lines 62-66 after the command; the nearest definition above the change is `test_run_capped_stdin_is_devnull_by_default` (line 59). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert result.timed_out is False


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
def test_run_capped_kills_the_child_when_the_wait_is_interrupted(monkeypatch):
`````

NEW:
`````text
    assert result.timed_out is False


def test_run_capped_kills_the_child_when_the_wait_is_interrupted(monkeypatch):
`````

## PAIR 15
FILE: tests/test_procs.py
KIND: edit_file
old is lines 80-84 after the command; the nearest definition above the change is `wait` (line 71). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
def test_run_capped_kills_the_child_when_interrupted_before_the_wait(monkeypatch):
`````

NEW:
`````text
    assert spawned[0].wait(timeout=5) == -signal.SIGKILL


def test_run_capped_kills_the_child_when_interrupted_before_the_wait(monkeypatch):
`````

## PAIR 16
FILE: tests/test_procs.py
KIND: edit_file
old is lines 108-112 after the command; the nearest definition above the change is `start` (line 97). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    spawned[0].stdout.close()


@pytest.mark.skipif(os.name == "nt", reason="POSIX fork and process groups")
def test_a_cancel_during_the_spawn_handoff_still_kills_the_child(monkeypatch, sentinel):
`````

NEW:
`````text
    spawned[0].stdout.close()


def test_a_cancel_during_the_spawn_handoff_still_kills_the_child(monkeypatch, sentinel):
`````

## PAIR 17
FILE: tests/test_procs.py
KIND: edit_file
old is lines 139-143 after the command; the nearest definition above the change is `__init__` (line 125). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert sentinel.seen == []


@pytest.mark.skipif(os.name == "nt", reason="POSIX process groups")
def test_a_cancel_right_after_popen_returns_still_kills_the_child(monkeypatch, sentinel):
`````

NEW:
`````text
    assert sentinel.seen == []


def test_a_cancel_right_after_popen_returns_still_kills_the_child(monkeypatch, sentinel):
`````

## PAIR 18
FILE: tests/test_procs.py
KIND: edit_file
old is lines 181-217 after the command; the nearest definition above the change is `test_kill_tree_posix_uses_killpg` (line 179). OLD has 37 lines, NEW has 15 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    monkeypatch.setattr(procs, "_kill_group", lambda pid: seen.setdefault("pid", pid))
    assert _kill_tree(FakeProc(pid=99), None, True) is None
    assert seen["pid"] == 99


@WINDOWS_ONLY
def test_run_capped_resumes_suspended_child():
    result = procs.run_capped(["python", "-c", "print('hi')"], timeout=20)
    assert result.output.strip() == b"hi" and result.returncode == 0 and result.timed_out is False


@WINDOWS_ONLY
def test_run_capped_kills_grandchild_on_timeout():
    from dirtywork.resume import pid_alive
    import time
    code = ("import subprocess, sys, time; p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)']);"
            " print(p.pid, flush=True); time.sleep(60)")
    result = procs.run_capped(["python", "-c", code], timeout=3)
    assert result.timed_out is True and b"[dirtywork]" not in result.output
    grandchild = int(result.output.split()[0])
    deadline = time.monotonic() + 2
    while pid_alive(grandchild) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert pid_alive(grandchild) is False

def test_run_capped_epilogue_goes_only_through_kill_tree(monkeypatch):
    """Simulate Windows on any platform: _kill_group must be unreachable from
    run_capped itself -- only _kill_tree may decide how to kill. A leftover
    direct call is exactly what broke 141 tests on the Windows CI leg."""
    def boom(pid):
        raise AttributeError("module 'os' has no attribute 'killpg' (simulated Windows)")
    monkeypatch.setattr(procs, "_kill_group", boom)
    seen = {}
    def fake_kill_tree(proc, tree, kg):
        seen["called"] = True
        return None
    monkeypatch.setattr(procs, "_kill_tree", fake_kill_tree)
`````

NEW:
`````text
    monkeypatch.setattr(procs, "_kill_group", lambda pid: seen.setdefault("pid", pid))
    _kill_tree(SimpleNamespace(pid=99), True)
    assert seen["pid"] == 99


def test_run_capped_epilogue_goes_only_through_kill_tree(monkeypatch):
    """_kill_group must be unreachable from run_capped itself -- only _kill_tree
    may decide how to kill."""
    def boom(pid):
        raise AssertionError("run_capped must not call _kill_group itself")
    monkeypatch.setattr(procs, "_kill_group", boom)
    seen = {}
    def fake_kill_tree(proc, kg):
        seen["called"] = True
    monkeypatch.setattr(procs, "_kill_tree", fake_kill_tree)
`````

## PAIR 19
FILE: tests/test_resume.py
KIND: edit_file
old is lines 13-15 after the command. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    ResumeError,
    _pid_alive_windows,
    build_resume_task,
`````

NEW:
`````text
    ResumeError,
    build_resume_task,
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_procs.py tests/test_resume.py` (expect `41 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "program"

``````text
Remove the Windows branches from seven modules of the program, and add a test that importing the package needs nothing that Windows lacks. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `dirtywork/budget.py`, `dirtywork/dashboard_data.py`, `dirtywork/review.py`, `dirtywork/rundir.py`, `dirtywork/runs.py`, `dirtywork/tools.py`, `dirtywork/workspace.py`, `tests/test_budget.py`, `tests/test_rundir.py`, `tests/test_workspace.py`, `tests/test_worktree_lock.py`, `tests/test_windows_import.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/budget.py`, not `/work/dirtywork/budget.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
11 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_windows_import.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

FIRST, before any pair, run exactly this command once with the bash tool, and never again. It deletes whole blocks of lines in `dirtywork/budget.py`; the pairs below fit the file as the command leaves it:

`````text
python3 -c "
import pathlib
for f, a, b in [('dirtywork/budget.py', 108, 169)]:
    p = pathlib.Path(f); s = p.read_text().splitlines(True); del s[a - 1:b]; p.write_text(''.join(s))
"
`````

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/budget.py
KIND: edit_file
old is lines 51-52 after the command; the nearest definition above the change is `_measure_posix` (line 51). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def _measure_posix(worktree: Path, max_bytes: int, max_files: int,
                   sweep_temps: bool = False) -> BudgetReport:
`````

NEW:
`````text
def measure_worktree(worktree: Path, *, max_bytes: int, max_files: int,
                     sweep_temps: bool = False) -> BudgetReport:
`````

## PAIR 2
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 60-62 at the base; the nearest definition above the change is `_open_regular` (line 60). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def _open_regular(path):
    fd = open_nofollow(path, os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
    if not stat.S_ISREG(os.fstat(fd).st_mode):
`````

NEW:
`````text
def _open_regular(path):
    fd = open_nofollow(path, os.O_RDONLY | os.O_NONBLOCK)
    if not stat.S_ISREG(os.fstat(fd).st_mode):
`````

## PAIR 3
FILE: dirtywork/review.py
KIND: edit_file
old is lines 20-23 at the base; the nearest definition above the change is `transcript_end` (line 15). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    try:
        fd = open_nofollow(Path(run_dir) / "transcript.jsonl",
                           os.O_RDONLY | getattr(os, "O_NONBLOCK", 0))
        if not stat.S_ISREG(os.fstat(fd).st_mode):
`````

NEW:
`````text
    try:
        fd = open_nofollow(Path(run_dir) / "transcript.jsonl", os.O_RDONLY | os.O_NONBLOCK)
        if not stat.S_ISREG(os.fstat(fd).st_mode):
`````

## PAIR 4
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 37-39 at the base; the nearest definition above the change is `_ensure_owned_dir` (line 25). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        raise RunDirError(f"{path} exists and is not a directory")
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise RunDirError(f"{path} is not owned by the current user")
`````

NEW:
`````text
        raise RunDirError(f"{path} exists and is not a directory")
    if st.st_uid != os.getuid():
        raise RunDirError(f"{path} is not owned by the current user")
`````

## PAIR 5
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 42-44 at the base; the nearest definition above the change is `_ensure_owned_dir` (line 25). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    # transcripts are already created 0700/0600, so tighten the container too.
    if hasattr(os, "getuid") and stat.S_IMODE(st.st_mode) & 0o077:
        try:
`````

NEW:
`````text
    # transcripts are already created 0700/0600, so tighten the container too.
    if stat.S_IMODE(st.st_mode) & 0o077:
        try:
`````

## PAIR 6
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 170-171 at the base; the nearest definition above the change is `ExportInProgress` (line 166). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
# What an attempt to lock raises when another holds the lock (Windows says EACCES or EDEADLK).
_LOCK_HELD = (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES, errno.EDEADLK)
`````

NEW:
`````text
# The errors of an attempt to lock that are taken to mean "another holds the lock".
_LOCK_HELD = (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES, errno.EDEADLK)
`````

## PAIR 7
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 185-200 at the base; the nearest definition above the change is `file_lock` (line 175). OLD has 16 lines, NEW has 7 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
            raise OSError(f"unsafe run metadata lock: {lock}")
        if os.name == "nt":
            import msvcrt
            def acquire():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            def release():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            def acquire():
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            def release():
                fcntl.flock(fd, fcntl.LOCK_UN)
        deadline = time.monotonic() + wait
`````

NEW:
`````text
            raise OSError(f"unsafe run metadata lock: {lock}")
        import fcntl        # not at the top: Windows has none, and the import would hide the refusal
        def acquire():
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        def release():
            fcntl.flock(fd, fcntl.LOCK_UN)
        deadline = time.monotonic() + wait
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 228-231 at the base; the nearest definition above the change is `_uid_gid` (line 228). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def _uid_gid():
    """Same rule DockerSandbox.start uses: the invoking user on POSIX, the
    image's baked-in worker uid elsewhere."""
    return (os.getuid(), os.getgid()) if os.name == "posix" else (1000, 1000)
`````

NEW:
`````text
def _uid_gid():
    """Same rule DockerSandbox.start uses: the invoking user."""
    return os.getuid(), os.getgid()
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1120-1125 at the base; the nearest definition above the change is `_run_json_owned_by_current_user` (line 1120). OLD has 6 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def _run_json_owned_by_current_user(run_dir: Path) -> bool:
    """SP2 section 3's ownership condition. Windows has no uid ownership and no
    integration suite yet, so this fails closed there."""
    if not hasattr(os, "getuid"):
        return False
    try:
`````

NEW:
`````text
def _run_json_owned_by_current_user(run_dir: Path) -> bool:
    """SP2 section 3's ownership condition."""
    try:
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1622-1624 at the base; the nearest definition above the change is `_clean_one` (line 1604). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        return [("skip", f"'{slug}': cannot clean: {e}")]
    if done:  # after the lock: Windows cannot delete the lock file while it is open
        _clean_run_dir(run_dir, keep_transcript, log)
`````

NEW:
`````text
        return [("skip", f"'{slug}': cannot clean: {e}")]
    if done:
        _clean_run_dir(run_dir, keep_transcript, log)
`````

## PAIR 11
FILE: dirtywork/tools.py
KIND: edit_file
old is lines 103-106 at the base; the nearest definition above the change is `_open_regular` (line 86). OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `"""`.

OLD:
`````text
    ordinary reads/writes on the returned file object behave normally.
    On Windows, O_NONBLOCK and O_CLOEXEC have no filesystem equivalent (they are
    still passed to os.open but are no-ops).
    """
`````

NEW:
`````text
    ordinary reads/writes on the returned file object behave normally.
    """
`````

## PAIR 12
FILE: dirtywork/tools.py
KIND: edit_file
old is lines 116-119 at the base; the nearest definition above the change is `_open_regular` (line 86). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
            )
        if os.name != "nt":
            os.set_blocking(fd, True)  # nonblock is a no-op on Windows; set_blocking is pipes-only there
    except Exception:
`````

NEW:
`````text
            )
        os.set_blocking(fd, True)
    except Exception:
`````

## PAIR 13
FILE: dirtywork/workspace.py
KIND: edit_file
old is lines 325-327 at the base; the nearest definition above the change is `read_tree_command` (line 323). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    path = str(worktree)
    quoted = subprocess.list2cmdline([path]) if os.name == "nt" else shlex.quote(path)
    return f"git -C {quoted} read-tree HEAD"
`````

NEW:
`````text
    path = str(worktree)
    quoted = shlex.quote(path)
    return f"git -C {quoted} read-tree HEAD"
`````

## PAIR 14
FILE: tests/test_budget.py
KIND: edit_file
old is lines 3-5 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import os
import sys
from pathlib import Path
`````

NEW:
`````text
import os
from pathlib import Path
`````

## PAIR 15
FILE: tests/test_budget.py
KIND: edit_file
old is lines 74-82 at the base; the nearest definition above the change is `test_measure_does_not_report_internal_symlink` (line 63). OLD has 9 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
# `os.getuid` does not exist on Windows, and this decorator is evaluated at
# COLLECTION time -- calling it unguarded makes the whole module fail to import
# there, which would hide every other budget test from the advisory Windows run
# (spec §5). `chmod 000` does not deny access on Windows either, so the test is
# skipped rather than fixed.
@pytest.mark.skipif(getattr(os, "getuid", lambda: -1)() == 0 or sys.platform == "win32",
                    reason="root (or Windows, where chmod 000 does not deny access) "
                           "ignores directory permissions")
def test_measure_unreadable_dir_is_violation(wt: Path):
`````

NEW:
`````text
@pytest.mark.skipif(os.getuid() == 0, reason="root ignores directory permissions")
def test_measure_unreadable_dir_is_violation(wt: Path):
`````

## PAIR 16
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 56-60 at the base; the nearest definition above the change is `test_ensure_runs_dir_wrong_owner_raises` (line 48). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        ensure_runs_dir(runs)


@pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX only")
def test_ensure_runs_dir_tightens_loose_perms(tmp_path: Path):
`````

NEW:
`````text
        ensure_runs_dir(runs)


def test_ensure_runs_dir_tightens_loose_perms(tmp_path: Path):
`````

## PAIR 17
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 283-285 at the base; the nearest definition above the change is `test_write_json_atomic_replaces_the_whole_file_through_a_private_temp` (line 275). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    _assert_atomic_renames(replaced, target, count=2)    # one rename per write
    if os.name == "posix":
        assert stat.S_IMODE(os.stat(target).st_mode) == 0o600
`````

NEW:
`````text
    _assert_atomic_renames(replaced, target, count=2)    # one rename per write
    assert stat.S_IMODE(os.stat(target).st_mode) == 0o600
`````

## PAIR 18
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 1061-1064 at the base; the nearest definition above the change is `test_read_tree_command_runs_in_a_shell_for_any_folder_name` (line 1055). OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        assert command == f"git -C {wt} read-tree HEAD"
    if os.name == "nt":
        return
    _git(repo, "worktree", "add", "-q", "--detach", str(wt))
`````

NEW:
`````text
        assert command == f"git -C {wt} read-tree HEAD"
    _git(repo, "worktree", "add", "-q", "--detach", str(wt))
`````

## PAIR 19
FILE: tests/test_worktree_lock.py
KIND: edit_file
old is lines 6-8 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
import errno
import os
import signal
`````

NEW:
`````text
import errno
import fcntl
import signal
`````

## PAIR 20
FILE: tests/test_worktree_lock.py
KIND: edit_file
old is lines 53-57 at the base; the nearest definition above the change is `git` (line 45). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert not free


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
def test_a_signal_ends_the_wait(tmp_path, monkeypatch):
`````

NEW:
`````text
    assert not free


def test_a_signal_ends_the_wait(tmp_path, monkeypatch):
`````

## PAIR 21
FILE: tests/test_worktree_lock.py
KIND: edit_file
old is lines 73-75 at the base; the nearest definition above the change is `test_a_lock_that_cannot_be_locked_is_done_without` (line 73). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def test_a_lock_that_cannot_be_locked_is_done_without(tmp_path, monkeypatch):
    fcntl = pytest.importorskip("fcntl")
    repo = _host_repo(tmp_path)
`````

NEW:
`````text
def test_a_lock_that_cannot_be_locked_is_done_without(tmp_path, monkeypatch):
    repo = _host_repo(tmp_path)
`````

## PAIR 22
FILE: tests/test_windows_import.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""Directly on Windows the refusal (test_windows_refused.py) is only reached when the package can be
imported there (issue #96)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from .test_windows_refused import REFUSAL

# The standard library needs some of the names itself while it is imported, so what dirtywork imports
# from it comes first, and only then is Windows imitated.
PROBE = """
import sys
import argparse, contextlib, dataclasses, datetime, difflib, http.server, json, pathlib, secrets
import shutil, subprocess, tarfile, tempfile, threading, urllib.request, webbrowser
import os, select, signal
from types import SimpleNamespace

for name in ("fcntl", "grp", "posix", "pty", "pwd", "readline", "resource", "syslog", "termios", "tty"):
    sys.modules[name] = None
for module, names in ((os, ("getuid", "geteuid", "getgid", "getegid", "fork", "setsid", "getpgid", "killpg",
                            "mkfifo", "fwalk", "WNOHANG", "O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK",
                            "O_DIRECTORY", "O_NOCTTY")),
                      (select, ("poll",)),
                      (signal, ("SIGHUP", "SIGKILL", "SIGALRM", "SIGCHLD", "SIGPIPE", "SIGQUIT", "SIGUSR1",
                                "SIGUSR2", "alarm", "pthread_sigmask", "setitimer"))):
    for name in names:
        if hasattr(module, name):
            delattr(module, name)

import dirtywork.__main__ as m

m.os = SimpleNamespace(name="nt")
sys.exit(m.main(["runs", "list"]))
"""


def test_the_refusal_reaches_a_system_without_what_windows_lacks():
    root = Path(__file__).resolve().parent.parent
    result = subprocess.run([sys.executable, "-c", PROBE], cwd=str(root), capture_output=True,
                            text=True, timeout=60)
    assert (result.returncode, result.stdout, result.stderr) == (2, "", REFUSAL)
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_windows_import.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_budget.py tests/test_rundir.py tests/test_worktree_lock.py tests/test_workspace.py tests/test_windows_import.py` (expect `126 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "sandbox"

``````text
Remove the Windows branches from the three modules in `dirtywork/sandbox/`, with their tests. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/docker_cli.py`, `dirtywork/sandbox/export.py`, `tests/test_docker_cli.py`, `tests/test_docker_finalize_keeps_volume.py`, `tests/test_export_finishes_interrupted_resume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/sandbox/docker.py`, not `/work/dirtywork/sandbox/docker.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
6 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 305-306 at the base; the nearest definition above the change is `start` (line 293). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
        self.uid = os.getuid() if os.name == "posix" else 1000
        self.gid = os.getgid() if os.name == "posix" else 1000
`````

NEW:
`````text
        self.uid = os.getuid()
        self.gid = os.getgid()
`````

## PAIR 2
FILE: dirtywork/sandbox/docker_cli.py
KIND: edit_file
old is lines 203-205 at the base; the nearest definition above the change is `docker_storage_paths` (line 201). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"""`.

OLD:
`````text
    data root on Linux, the user's home volume on macOS/Windows (Docker
    Desktop's VM disk lives there), and always "/" on POSIX (the union mount
    for tmpfs-backed containers can also live on the root filesystem)."""
`````

NEW:
`````text
    data root on Linux, the user's home volume on macOS (Docker
    Desktop's VM disk lives there), and always "/" (the union mount
    for tmpfs-backed containers can also live on the root filesystem)."""
`````

## PAIR 3
FILE: dirtywork/sandbox/docker_cli.py
KIND: edit_file
old is lines 214-217 at the base; the nearest definition above the change is `docker_storage_paths` (line 201). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        paths.append(Path.home())
    if os.name == "posix":
        paths.append(Path("/"))
    deduped = []
`````

NEW:
`````text
        paths.append(Path.home())
    paths.append(Path("/"))
    deduped = []
`````

## PAIR 4
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 305-318 at the base; the nearest definition above the change is `extract_validated` (line 232). OLD has 14 lines, NEW has 10 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
                    os.makedirs(str(target_path.parent), exist_ok=True)
                    if sys.platform == "win32":
                        with open(target_path, "w", encoding="utf-8") as fh:
                            fh.write(member.linkname)
                    else:
                        os.symlink(member.linkname, str(target_path))
                        link_target = member.linkname
                        normalized = posixpath.normpath(
                            posixpath.join(posixpath.dirname(name), link_target)
                        )
                        if (posixpath.isabs(link_target) or normalized == ".."
                                or normalized.startswith("../")):
                            escaping_symlinks.append(name)
            if tar.pax_headers:  # defense in depth: a trailing global header (tarfile itself normally refuses one)
`````

NEW:
`````text
                    os.makedirs(str(target_path.parent), exist_ok=True)
                    os.symlink(member.linkname, str(target_path))
                    link_target = member.linkname
                    normalized = posixpath.normpath(
                        posixpath.join(posixpath.dirname(name), link_target)
                    )
                    if (posixpath.isabs(link_target) or normalized == ".."
                            or normalized.startswith("../")):
                        escaping_symlinks.append(name)
            if tar.pax_headers:  # defense in depth: a trailing global header (tarfile itself normally refuses one)
`````

## PAIR 5
FILE: tests/test_docker_cli.py
KIND: edit_file
old is lines 289-293 at the base; the nearest definition above the change is `test_docker_storage_paths_linux` (line 289). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def test_docker_storage_paths_linux(monkeypatch):
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "linux")
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.os.name", "posix")

    def fake_run(argv, *, timeout, stdin=None):
`````

NEW:
`````text
def test_docker_storage_paths_linux(monkeypatch):
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "linux")

    def fake_run(argv, *, timeout, stdin=None):
`````

## PAIR 6
FILE: tests/test_docker_cli.py
KIND: edit_file
old is lines 303-306 at the base; the nearest definition above the change is `test_docker_storage_paths_darwin_uses_home` (line 302). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "darwin")
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.os.name", "posix")

    def fake_run(argv, *, timeout, stdin=None):
`````

NEW:
`````text
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "darwin")

    def fake_run(argv, *, timeout, stdin=None):
`````

## PAIR 7
FILE: tests/test_docker_cli.py
KIND: edit_file
old is lines 314-318 at the base; the nearest definition above the change is `test_docker_storage_paths_dedupes` (line 314). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def test_docker_storage_paths_dedupes(monkeypatch):
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "linux")
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.os.name", "posix")

    def fake_run(argv, *, timeout, stdin=None):
`````

NEW:
`````text
def test_docker_storage_paths_dedupes(monkeypatch):
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "linux")

    def fake_run(argv, *, timeout, stdin=None):
`````

## PAIR 8
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is lines 5-8 at the base. OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import dataclasses
import os

import pytest
`````

NEW:
`````text
import dataclasses

import pytest
`````

## PAIR 9
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is lines 244-248 at the base; the nearest definition above the change is `test_ctrl_c_in_stop_with_keep_volume_says_nothing` (line 238). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert capsys.readouterr().err == ""


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
def test_a_second_ctrl_c_in_stop_gets_out_after_the_line(started, monkeypatch, capsys, ctrl_c, sentinel):
`````

NEW:
`````text
    assert capsys.readouterr().err == ""


def test_a_second_ctrl_c_in_stop_gets_out_after_the_line(started, monkeypatch, capsys, ctrl_c, sentinel):
`````

## PAIR 10
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 360-361 at the base; the nearest definition above the change is `test_later_run_in_worktree_names_the_last_one_that_came_in_later` (line 337). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0 or sys.version_info >= (3, 14),
                    reason="needs a folder that cannot be entered; from 3.14 exists() hides that")
`````

NEW:
`````text
@pytest.mark.skipif(os.geteuid() == 0 or sys.version_info >= (3, 14),
                    reason="needs a folder that cannot be entered; from 3.14 exists() hides that")
`````

## PAIR 11
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 477-481 at the base; the nearest definition above the change is `test_after_a_good_export_the_stash_is_to_be_compared_and_moved` (line 463). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert str(raised.value) == _stash_text(wt, aside, "snapshotting")


@pytest.mark.skipif(sys.platform == "win32", reason="no time.tzset")
def test_exported_at_is_utc_in_any_time_zone(tmp_path, repo, monkeypatch):
`````

NEW:
`````text
    assert str(raised.value) == _stash_text(wt, aside, "snapshotting")


def test_exported_at_is_utc_in_any_time_zone(tmp_path, repo, monkeypatch):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_docker_cli.py tests/test_export_finishes_interrupted_resume.py tests/test_docker_finalize_keeps_volume.py` (expect `107 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "job"

``````text
Remove the Windows test job from the CI workflow, with the script and the test that only it used. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `.github/workflows/ci.yml`, `tests/test_soak_tools.py`.
Use paths relative to the working directory, with no leading slash: `.github/workflows/ci.yml`, not `/work/.github/workflows/ci.yml`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

FIRST, before any pair, run exactly this command once with the bash tool, and never again. It deletes `tests/test_junit_summary.py`, `tools/junit_summary.py`; that is wanted, so never bring them back:

`````text
rm tools/junit_summary.py tests/test_junit_summary.py
`````

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: .github/workflows/ci.yml
KIND: edit_file
old is lines 35-77 at the base. OLD has 43 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
      - run: bash scripts/check.sh

  windows-unit:
    # ADVISORY ONLY (spec §5, issue #24). Windows is NOT supported; this leg
    # exists to MEASURE what breaks there. It is a separate job, not a matrix
    # entry of `test`, and `gate` does not list it in `needs`, so it can never
    # block a merge or a release. `continue-on-error` at the job level keeps a
    # red result from failing the workflow; the same flag on the pytest step
    # (plus `if: always()` below) is what lets the report and the artifact
    # still be produced when tests fail -- which is the expected outcome.
    name: pytest (3.13, windows-latest) — advisory
    runs-on: windows-latest
    continue-on-error: true
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
      - uses: actions/setup-python@6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 # v7
        with:
          python-version: "3.13"
      - run: python -m pip install pytest
      # pyproject.toml's addopts deselect the live/docker markers here exactly as
      # they do everywhere else -- pytest reads them itself, so no shell quoting
      # is involved and PowerShell cannot mangle them. `--collect-only` records
      # what pytest itself intends to run; the summary then names every collected
      # file with no results, so a session that dies early can never read as
      # "measured" again (#96 -- one did, for 13 files, until 2026-08-27).
      - run: python -m pytest --collect-only -q > collected.txt
        continue-on-error: true
      # --continue-on-collection-errors: one module that cannot import on Windows must
      # not abort the session and hide the other 36 files (it did, on PR #99's first run).
      - run: python -m pytest --junitxml=junit-windows.xml -rE --continue-on-collection-errors
        continue-on-error: true
      - name: Per-file summary
        if: always()
        run: python tools/junit_summary.py junit-windows.xml --collected collected.txt
      - uses: actions/upload-artifact@cf430e030ddbb5b0abf93d22962f4752f3646cd9 # v7
        if: always()
        with:
          name: junit-windows
          path: |
            junit-windows.xml
            collected.txt

  docker-live:
`````

NEW:
`````text
      - run: bash scripts/check.sh

  docker-live:
`````

## PAIR 2
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 4-8 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `"""`.

OLD:
`````text
tools/ is deliberately not a package (test_junit_summary.py's own note: adding
__init__.py would put these operator scripts into the installable surface),
so each module is loaded by path, same as test_junit_summary.py does for
tools/junit_summary.py.
"""
`````

NEW:
`````text
tools/ is deliberately not a package (adding __init__.py would put these
operator scripts into the installable surface), so each module is loaded by path.
"""
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_soak_tools.py` (expect `75 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "signals"

``````text
In `dirtywork/cancel.py`, SIGHUP always exists now: drop the case of a system without it, and tidy the signal tests. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `dirtywork/cancel.py`, `tests/test_cancel.py`, `tests/test_interrupt_while_ending.py`, `tests/test_signals.py`, `tests/test_signals_loop.py`, `tests/test_signals_start.py`, `tests/test_signals_stderr.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/cancel.py`, not `/work/dirtywork/cancel.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
7 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 3-4 at the base. OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
SIGTERM, and SIGHUP where the platform has it, become RunCancelled, a
KeyboardInterrupt, so every path that already handles Ctrl-C (the runner loop,
`````

NEW:
`````text
SIGTERM and SIGHUP become RunCancelled, a
KeyboardInterrupt, so every path that already handles Ctrl-C (the runner loop,
`````

## PAIR 2
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 228-231 at the base; the nearest definition above the change is `signals_cancel_run` (line 217). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
        for name in SIGNAL_NAMES:
            signum = getattr(signal, name, None)
            if signum is None or signal.getsignal(signum) is signal.SIG_IGN:
                continue
`````

NEW:
`````text
        for name in SIGNAL_NAMES:
            signum = getattr(signal, name)
            if signal.getsignal(signum) is signal.SIG_IGN:
                continue
`````

## PAIR 3
FILE: tests/test_cancel.py
KIND: edit_file
old is lines 4-6 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import functools
import os
import signal
`````

NEW:
`````text
import functools
import signal
`````

## PAIR 4
FILE: tests/test_cancel.py
KIND: edit_file
old is lines 13-18 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


@pytest.fixture
`````

NEW:
`````text
from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)


@pytest.fixture
`````

## PAIR 5
FILE: tests/test_cancel.py
KIND: edit_file
old is lines 169-181 at the base; the nearest definition above the change is `test_another_thread_leaves_the_main_threads_gate_alone` (line 157). OLD has 13 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
            signal.raise_signal(signal.SIGTERM)         # the other thread's hold() did not close the gate


@no_escape
def test_gate_skips_a_signal_the_platform_lacks(sentinel, monkeypatch):
    hup = signal.SIGHUP
    monkeypatch.delattr(signal, "SIGHUP")
    with cancel.signals_cancel_run():
        assert signal.getsignal(signal.SIGTERM) is not sentinel
        assert signal.getsignal(hup) is sentinel      # untouched


@no_escape
`````

NEW:
`````text
            signal.raise_signal(signal.SIGTERM)         # the other thread's hold() did not close the gate


@no_escape
`````

## PAIR 6
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is lines 5-7 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import shutil
`````

NEW:
`````text
import json
import shutil
`````

## PAIR 7
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is lines 24-28 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .test_main import _host_repo, _install_host_harness

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

PACKAGE = str(Path(cancel.__file__).parent)
`````

NEW:
`````text
from .test_main import _host_repo, _install_host_harness

PACKAGE = str(Path(cancel.__file__).parent)
`````

## PAIR 8
FILE: tests/test_signals.py
KIND: edit_file
old is lines 8-10 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import signal
`````

NEW:
`````text
import json
import signal
`````

## PAIR 9
FILE: tests/test_signals.py
KIND: edit_file
old is lines 25-29 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
                        _first_run, _host_repo, _install_host_harness, _read_only_run_json)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

BOTH = [("SIGTERM", 143), ("SIGHUP", 129)]
`````

NEW:
`````text
                        _first_run, _host_repo, _install_host_harness, _read_only_run_json)

BOTH = [("SIGTERM", 143), ("SIGHUP", 129)]
`````

## PAIR 10
FILE: tests/test_signals_loop.py
KIND: edit_file
old is lines 9-11 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import signal
`````

NEW:
`````text
import json
import signal
`````

## PAIR 11
FILE: tests/test_signals_loop.py
KIND: edit_file
old is lines 30-35 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
                           _host_argv, _signal_once, _signal_then, _start_failure, _stderr_gone)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def _client_that_signals(monkeypatch, m, name="SIGTERM"):
`````

NEW:
`````text
                           _host_argv, _signal_once, _signal_then, _start_failure, _stderr_gone)


def _client_that_signals(monkeypatch, m, name="SIGTERM"):
`````

## PAIR 12
FILE: tests/test_signals_start.py
KIND: edit_file
old is lines 9-11 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import sys
`````

NEW:
`````text
import json
import sys
`````

## PAIR 13
FILE: tests/test_signals_start.py
KIND: edit_file
old is lines 28-33 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
                           _stderr_gone)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


# ---- the held window ends in an error: the error keeps its outcome --------
`````

NEW:
`````text
                           _stderr_gone)


# ---- the held window ends in an error: the error keeps its outcome --------
`````

## PAIR 14
FILE: tests/test_signals_stderr.py
KIND: edit_file
old is lines 9-11 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import signal
`````

NEW:
`````text
import json
import signal
`````

## PAIR 15
FILE: tests/test_signals_stderr.py
KIND: edit_file
old is lines 22-27 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .test_signals import _DEAD, _DeadStderr, _docker_fakes, _host_argv

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def _main_with_stderr(m, monkeypatch, tmp_path, stderr, *extra):
`````

NEW:
`````text
from .test_signals import _DEAD, _DeadStderr, _docker_fakes, _host_argv


def _main_with_stderr(m, monkeypatch, tmp_path, stderr, *extra):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_cancel.py tests/test_interrupt_while_ending.py tests/test_signals.py tests/test_signals_loop.py tests/test_signals_start.py tests/test_signals_stderr.py` (expect `142 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "batchtests"

``````text
Remove the Windows skip marks from the tests of `dirtywork batch` and of the briefs. Only test files change. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `tests/test_batch_blocked.py`, `tests/test_batch_command.py`, `tests/test_batch_from_run.py`, `tests/test_batch_gate.py`, `tests/test_batch_signals.py`, `tests/test_batch_stop.py`, `tests/test_batch_stop_once.py`, `tests/test_batch_task_file.py`, `tests/test_batch_words.py`, `tests/test_briefs.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_batch_blocked.py`, not `/work/tests/test_batch_blocked.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
10 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_batch_blocked.py
KIND: edit_file
old is lines 15-16 at the base. OLD has 2 lines, NEW has 1 line: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
pytestmark = [pytest.mark.skipif(os.name == "nt", reason="POSIX signals and pipes"),
              pytest.mark.usefixtures("ctrl_c")]
`````

NEW:
`````text
pytestmark = pytest.mark.usefixtures("ctrl_c")
`````

## PAIR 2
FILE: tests/test_batch_command.py
KIND: edit_file
old is lines 6-10 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import stat

import pytest

from dirtywork import batch as batch_module
`````

NEW:
`````text
import stat

from dirtywork import batch as batch_module
`````

## PAIR 3
FILE: tests/test_batch_command.py
KIND: edit_file
old is lines 14-19 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .shared_helpers import git

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def test_the_report_in_the_order_of_the_briefs(batch):
`````

NEW:
`````text
from .shared_helpers import git


def test_the_report_in_the_order_of_the_briefs(batch):
`````

## PAIR 4
FILE: tests/test_batch_from_run.py
KIND: edit_file
old is lines 2-6 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from __future__ import annotations

import os

import pytest
`````

NEW:
`````text
from __future__ import annotations

import pytest
`````

## PAIR 5
FILE: tests/test_batch_from_run.py
KIND: edit_file
old is lines 12-17 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .test_main import _host_repo

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def test_an_earlier_run_is_snapshotted_once(tmp_path):
`````

NEW:
`````text
from .test_main import _host_repo


def test_an_earlier_run_is_snapshotted_once(tmp_path):
`````

## PAIR 6
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 4-6 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import signal
`````

NEW:
`````text
import json
import signal
`````

## PAIR 7
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 13-18 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)

posix = pytest.mark.skipif(os.name == "nt", reason="POSIX signals and modes")


def test_without_a_gate_nothing_asks_for_a_stop():
`````

NEW:
`````text
from .shared_helpers import ctrl_c                                # noqa: F401  (a fixture)


def test_without_a_gate_nothing_asks_for_a_stop():
`````

## PAIR 8
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 19-23 at the base; the nearest definition above the change is `test_without_a_gate_nothing_asks_for_a_stop` (line 18). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert not cancel.stop_requested()


@posix
def test_a_held_sigterm_asks_for_a_stop():
`````

NEW:
`````text
    assert not cancel.stop_requested()


def test_a_held_sigterm_asks_for_a_stop():
`````

## PAIR 9
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 27-32 at the base; the nearest definition above the change is `test_a_held_sigterm_asks_for_a_stop` (line 23). OLD has 6 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        assert cancel.stop_requested()


@posix
@pytest.mark.usefixtures("ctrl_c")
def test_a_held_ctrl_c_asks_for_a_stop():
`````

NEW:
`````text
        assert cancel.stop_requested()


@pytest.mark.usefixtures("ctrl_c")
def test_a_held_ctrl_c_asks_for_a_stop():
`````

## PAIR 10
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 37-42 at the base; the nearest definition above the change is `test_a_held_ctrl_c_asks_for_a_stop` (line 32). OLD has 6 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        assert cancel.stop_requested()


@posix
@pytest.mark.usefixtures("ctrl_c")
def test_a_second_ctrl_c_that_is_held_raises_on_leaving():
`````

NEW:
`````text
        assert cancel.stop_requested()


@pytest.mark.usefixtures("ctrl_c")
def test_a_second_ctrl_c_that_is_held_raises_on_leaving():
`````

## PAIR 11
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 60-64 at the base; the nearest definition above the change is `home` (line 56). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    return tmp_path / "home"


@posix
def test_a_batch_folder_is_private_and_used_once(home):
`````

NEW:
`````text
    return tmp_path / "home"


def test_a_batch_folder_is_private_and_used_once(home):
`````

## PAIR 12
FILE: tests/test_batch_gate.py
KIND: edit_file
old is lines 85-89 at the base; the nearest definition above the change is `test_a_name_that_a_run_record_has_is_taken` (line 80). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert not rundir.batch_name_taken("other")


@posix
def test_a_link_that_leads_nowhere_takes_its_name(home):
`````

NEW:
`````text
    assert not rundir.batch_name_taken("other")


def test_a_link_that_leads_nowhere_takes_its_name(home):
`````

## PAIR 13
FILE: tests/test_batch_signals.py
KIND: edit_file
old is lines 2-5 at the base. OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from __future__ import annotations

import os
import signal
`````

NEW:
`````text
from __future__ import annotations

import signal
`````

## PAIR 14
FILE: tests/test_batch_signals.py
KIND: edit_file
old is lines 14-15 at the base. OLD has 2 lines, NEW has 1 line: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
pytestmark = [pytest.mark.skipif(os.name == "nt", reason="POSIX signals"),
              pytest.mark.usefixtures("ctrl_c")]
`````

NEW:
`````text
pytestmark = pytest.mark.usefixtures("ctrl_c")
`````

## PAIR 15
FILE: tests/test_batch_stop.py
KIND: edit_file
old is lines 12-13 at the base. OLD has 2 lines, NEW has 1 line: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
pytestmark = [pytest.mark.skipif(os.name == "nt", reason="POSIX signals"),
              pytest.mark.usefixtures("ctrl_c")]
`````

NEW:
`````text
pytestmark = pytest.mark.usefixtures("ctrl_c")
`````

## PAIR 16
FILE: tests/test_batch_stop_once.py
KIND: edit_file
old is lines 3-6 at the base. OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from __future__ import annotations

import os
import signal
`````

NEW:
`````text
from __future__ import annotations

import signal
`````

## PAIR 17
FILE: tests/test_batch_stop_once.py
KIND: edit_file
old is lines 50-54 at the base; the nearest definition above the change is `_sleeper` (line 44). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `"])`.

OLD:
`````text
    return process


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
@pytest.mark.parametrize("moment", ["a run starts", "the runs are told"])
`````

NEW:
`````text
    return process


@pytest.mark.parametrize("moment", ["a run starts", "the runs are told"])
`````

## PAIR 18
FILE: tests/test_batch_task_file.py
KIND: edit_file
old is lines 3-7 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from __future__ import annotations

import os

import pytest
`````

NEW:
`````text
from __future__ import annotations

import pytest
`````

## PAIR 19
FILE: tests/test_batch_task_file.py
KIND: edit_file
old is lines 11-15 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .test_batch_plan import _args, repo                          # noqa: F401  (a fixture)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")

SECRET = "the text of a private key"
`````

NEW:
`````text
from .test_batch_plan import _args, repo                          # noqa: F401  (a fixture)

SECRET = "the text of a private key"
`````

## PAIR 20
FILE: tests/test_batch_words.py
KIND: edit_file
old is lines 4-9 at the base. OLD has 6 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import argparse
import os

import pytest

import dirtywork.__main__ as m
`````

NEW:
`````text
import argparse

import dirtywork.__main__ as m
`````

## PAIR 21
FILE: tests/test_batch_words.py
KIND: edit_file
old is lines 11-16 at the base. OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .batch_helpers import LOOP, batch      # noqa: F401  (a fixture)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def test_a_stuck_run_keeps_the_words_of_the_worker(batch):     # noqa: F811
`````

NEW:
`````text
from .batch_helpers import LOOP, batch      # noqa: F401  (a fixture)


def test_a_stuck_run_keeps_the_words_of_the_worker(batch):     # noqa: F811
`````

## PAIR 22
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 4-6 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
from pathlib import Path
`````

NEW:
`````text
import json
from pathlib import Path
`````

## PAIR 23
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 32-36 at the base; the nearest definition above the change is `_problem` (line 29). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    return problems[0][1]


@pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")
def test_a_json_list_in_its_order(tmp_path):
`````

NEW:
`````text
    return problems[0][1]


def test_a_json_list_in_its_order(tmp_path):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_batch_blocked.py tests/test_batch_command.py tests/test_batch_from_run.py tests/test_batch_gate.py tests/test_batch_signals.py tests/test_batch_stop.py tests/test_batch_stop_once.py tests/test_batch_task_file.py tests/test_batch_words.py tests/test_briefs.py` (expect `99 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "othertests"

``````text
Remove the Windows skip marks from the tests of the runner, the tools and the launcher. Only test files change. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `tests/test_bench.py`, `tests/test_firewall_paths.py`, `tests/test_launch.py`, `tests/test_result_file.py`, `tests/test_runner.py`, `tests/test_shell_rules_real_bash.py`, `tests/test_text_limits.py`, `tests/test_tools_files.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_bench.py`, not `/work/tests/test_bench.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
8 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_bench.py
KIND: edit_file
old is lines 5-7 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import shlex
`````

NEW:
`````text
import json
import shlex
`````

## PAIR 2
FILE: tests/test_bench.py
KIND: edit_file
old is lines 12-16 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from pathlib import Path

import pytest

from dirtywork import bench
`````

NEW:
`````text
from pathlib import Path

from dirtywork import bench
`````

## PAIR 3
FILE: tests/test_bench.py
KIND: edit_file
old is lines 426-430 at the base; the nearest definition above the change is `fake_case` (line 412). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert ("m2", "sh-fix-script", 0, "anthropic", None) in calls


@pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX permissions only")
def test_cmd_bench_creates_bench_dir_and_results_file_with_safe_perms(tmp_path, monkeypatch, capsys):
`````

NEW:
`````text
    assert ("m2", "sh-fix-script", 0, "anthropic", None) in calls


def test_cmd_bench_creates_bench_dir_and_results_file_with_safe_perms(tmp_path, monkeypatch, capsys):
`````

## PAIR 4
FILE: tests/test_firewall_paths.py
KIND: edit_file
old is lines 69-73 at the base; the nearest definition above the change is `test_symlink_realpath_diverges_from_lexical_normalization` (line 63). OLD has 5 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    link = tmp_path / "link"
    try:
        os.symlink(child, link)
    except OSError:
        pytest.skip("symlinks not supported (e.g. Windows CI without privileges)")
`````

NEW:
`````text
    link = tmp_path / "link"
    os.symlink(child, link)
`````

## PAIR 5
FILE: tests/test_launch.py
KIND: edit_file
old is lines 23-27 at the base. OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .test_main import _host_repo

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

# The run stays at work until the test is over.
`````

NEW:
`````text
from .test_main import _host_repo

# The run stays at work until the test is over.
`````

## PAIR 6
FILE: tests/test_result_file.py
KIND: edit_file
old is lines 6-8 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import json
import os
import subprocess
`````

NEW:
`````text
import json
import subprocess
`````

## PAIR 7
FILE: tests/test_result_file.py
KIND: edit_file
old is lines 23-29 at the base. OLD has 7 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
REPO_ROOT = Path(__file__).resolve().parent.parent

# A text-mode stdout turns "\n" into "\r\n" on Windows; the contract is the text.
posix_bytes = pytest.mark.skipif(os.name == "nt", reason="byte equality with fd 1 is POSIX-only")


def _real_run_argv(repo, server, *extra):
`````

NEW:
`````text
REPO_ROOT = Path(__file__).resolve().parent.parent


def _real_run_argv(repo, server, *extra):
`````

## PAIR 8
FILE: tests/test_result_file.py
KIND: edit_file
old is lines 226-230 at the base; the nearest definition above the change is `test_result_file_matches_the_bytes_a_launcher_captures` (line 215). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert cp.stdout == data["stdout"].encode()


@posix_bytes
def test_result_file_matches_the_bytes_of_a_completed_real_process(tmp_path):
`````

NEW:
`````text
    assert cp.stdout == data["stdout"].encode()


def test_result_file_matches_the_bytes_of_a_completed_real_process(tmp_path):
`````

## PAIR 9
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5372-5375 at the base; the nearest definition above the change is `test_gate_non_regular_target_refused_by_tool_after_allow` (line 5366). OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    else:
        if not hasattr(os, "mkfifo"):
            pytest.skip("os.mkfifo is unavailable")
        os.mkfifo(wt / "fifo")
`````

NEW:
`````text
    else:
        os.mkfifo(wt / "fifo")
`````

## PAIR 10
FILE: tests/test_shell_rules_real_bash.py
KIND: edit_file
old is lines 34-37 at the base. OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import subprocess
import sys

import pytest
`````

NEW:
`````text
import subprocess

import pytest
`````

## PAIR 11
FILE: tests/test_shell_rules_real_bash.py
KIND: edit_file
old is lines 42-45 at the base. OLD has 4 lines, NEW has 1 line: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
pytestmark = pytest.mark.skipif(
    sys.platform == "win32" or shutil.which("bash") is None,
    reason="needs bash",
)
`````

NEW:
`````text
pytestmark = pytest.mark.skipif(shutil.which("bash") is None, reason="needs bash")
`````

## PAIR 12
FILE: tests/test_text_limits.py
KIND: edit_file
old is lines 19-23 at the base; the nearest definition above the change is `_problems` (line 16). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    return problems[0][1]


@pytest.mark.skipif(os.name == "nt", reason="POSIX files")
def test_a_task_file_of_a_brief_that_is_a_fifo(tmp_path):
`````

NEW:
`````text
    return problems[0][1]


def test_a_task_file_of_a_brief_that_is_a_fifo(tmp_path):
`````

## PAIR 13
FILE: tests/test_text_limits.py
KIND: edit_file
old is lines 54-58 at the base; the nearest definition above the change is `check_and_swap` (line 44). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    return arrange


@pytest.mark.skipif(os.name == "nt", reason="POSIX links")
def test_a_task_file_is_opened_where_the_check_found_it(swap):
`````

NEW:
`````text
    return arrange


def test_a_task_file_is_opened_where_the_check_found_it(swap):
`````

## PAIR 14
FILE: tests/test_text_limits.py
KIND: edit_file
old is lines 61-65 at the base; the nearest definition above the change is `test_a_task_file_is_opened_where_the_check_found_it` (line 58). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert textfile.read_task_file("link.md", beside=folder) == "the task"


@pytest.mark.skipif(os.name == "nt", reason="POSIX links and pipes")
@pytest.mark.parametrize("name,by,words", [
`````

NEW:
`````text
    assert textfile.read_task_file("link.md", beside=folder) == "the task"


@pytest.mark.parametrize("name,by,words", [
`````

## PAIR 15
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 164-168 at the base; the nearest definition above the change is `_on_alarm` (line 156). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        signal.signal(signal.SIGALRM, old)


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs require a POSIX OS")
def test_edit_file_refuses_fifo(wt: Path):
`````

NEW:
`````text
        signal.signal(signal.SIGALRM, old)


def test_edit_file_refuses_fifo(wt: Path):
`````

## PAIR 16
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 173-177 at the base; the nearest definition above the change is `test_edit_file_refuses_fifo` (line 168). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert "not a regular file" in out


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs require a POSIX OS")
def test_write_file_refuses_fifo(wt: Path):
`````

NEW:
`````text
    assert "not a regular file" in out


def test_write_file_refuses_fifo(wt: Path):
`````

## PAIR 17
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 593-597 at the base; the nearest definition above the change is `test_write_atomic_refuses_a_symlink_with_the_shipped_wording` (line 584). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert _temp_leftovers(wt) == []


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs require a POSIX OS")
def test_write_atomic_refuses_a_fifo_with_the_shipped_wording(wt: Path):
`````

NEW:
`````text
    assert _temp_leftovers(wt) == []


def test_write_atomic_refuses_a_fifo_with_the_shipped_wording(wt: Path):
`````

## PAIR 18
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 621-625 at the base; the nearest definition above the change is `test_write_atomic_writes_through_a_hardlinked_target` (line 606). OLD has 5 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
# `os.geteuid` does not exist on Windows and this decorator runs at COLLECTION
# time, so it is guarded exactly the way tests/test_budget.py:79 guards its own.
@pytest.mark.skipif(getattr(os, "geteuid", lambda: -1)() == 0 or os.name == "nt",
                    reason="root (and Windows) ignore directory permissions")
def test_write_atomic_falls_back_to_the_fd_in_an_unwritable_directory(wt: Path):
`````

NEW:
`````text
@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_write_atomic_falls_back_to_the_fd_in_an_unwritable_directory(wt: Path):
`````

## PAIR 19
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 640-642 at the base; the nearest definition above the change is `test_write_atomic_falls_back_to_the_fd_in_an_unwritable_directory` (line 625). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
@pytest.mark.skipif(getattr(os, "geteuid", lambda: -1)() == 0 or os.name == "nt",
                    reason="root (and Windows) ignore directory permissions")
def test_write_atomic_refuses_a_new_file_in_an_unwritable_directory(wt: Path):
`````

NEW:
`````text
@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores directory permissions")
def test_write_atomic_refuses_a_new_file_in_an_unwritable_directory(wt: Path):
`````

## PAIR 20
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 838-842 at the base; the nearest definition above the change is `test_append_file_refuses_a_symlink` (line 830). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert real.read_text() == "original\n"


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="FIFOs require a POSIX OS")
def test_append_file_refuses_a_fifo(wt: Path):
`````

NEW:
`````text
    assert real.read_text() == "original\n"


def test_append_file_refuses_a_fifo(wt: Path):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_bench.py tests/test_firewall_paths.py tests/test_launch.py tests/test_result_file.py tests/test_runner.py tests/test_shell_rules_real_bash.py tests/test_text_limits.py tests/test_tools_files.py` (expect `669 passed, 14 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief "osfs"

``````text
Remove the Windows half of `dirtywork/osfs.py`, with its tests. No other module uses it any more. Direct Windows support is dropped: `main()` refuses every command there, so code only for Windows is never reached (issue #96). Nothing may change on Linux and macOS.

Touch ONLY these files: `dirtywork/osfs.py`, `tests/test_osfs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/osfs.py`, not `/work/dirtywork/osfs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

FIRST, before any pair, run exactly this command once with the bash tool, and never again. It deletes whole blocks of lines in `dirtywork/osfs.py`, `tests/test_osfs.py`; the pairs below fit the file as the command leaves it:

`````text
python3 -c "
import pathlib
for f, a, b in [('dirtywork/osfs.py', 20, 225),
                ('tests/test_osfs.py', 201, 278),
                ('tests/test_osfs.py', 15, 171)]:
    p = pathlib.Path(f); s = p.read_text().splitlines(True); del s[a - 1:b]; p.write_text(''.join(s))
"
`````

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/osfs.py
KIND: edit_file
old is lines 1-20 after the command. OLD has 20 lines, NEW has 10 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
"""Symlink-safe opens and the Windows process/file bindings (#96 tier 1).

POSIX already has O_NOFOLLOW; Windows does not, and it also lacks os.killpg
and a side-effect-free os.kill(pid, 0). This module is the single home of the
ctypes bindings the Windows branches need (win32()) and of open_nofollow(),
which every O_NOFOLLOW site in the package calls with the flags it always did.
Nothing here imports ctypes.WinDLL unless os.name == "nt".
"""
from __future__ import annotations

import ctypes
import errno
import os
from ctypes import Structure, byref, c_int, c_size_t, c_uint, c_ulonglong, sizeof

__all__ = ["open_below", "open_nofollow", "win32"]

_WINDOWS = os.name == "nt"

def open_nofollow(path, flags: int, mode: int = 0o600, *, cloexec: bool = False,
`````

NEW:
`````text
"""Symlink-safe opens (#96): open_nofollow() for the last path component, open_below() for every
component below a folder."""
from __future__ import annotations

import os

__all__ = ["open_below", "open_nofollow"]


def open_nofollow(path, flags: int, mode: int = 0o600, *, cloexec: bool = False,
`````

## PAIR 2
FILE: dirtywork/osfs.py
KIND: edit_file
old is lines 22-35 after the command; the nearest definition above the change is `open_nofollow` (line 20). OLD has 14 lines, NEW has 8 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    """os.open(path, flags, mode) that refuses a symlink at the final path
    component: POSIX O_NOFOLLOW (plus O_CLOEXEC / O_NONBLOCK when asked);
    Windows CreateFileW + FILE_FLAG_OPEN_REPARSE_POINT with the attribute read
    from the handle we hold, ELOOP on a reparse point. `nonblock` is a no-op on
    Windows (no filesystem FIFOs a worktree path can name); `mode` is ignored
    there beyond what CreateFileW does (ACL inheritance; spec §4)."""
    if not _WINDOWS:
        extra = os.O_NOFOLLOW
        if cloexec:
            extra |= os.O_CLOEXEC
        if nonblock:
            extra |= os.O_NONBLOCK
        return os.open(str(path), flags | extra, mode)
    return _win_open(str(path), flags, cloexec, win32())
`````

NEW:
`````text
    """os.open(path, flags, mode) that refuses a symlink at the final path
    component: O_NOFOLLOW (plus O_CLOEXEC / O_NONBLOCK when asked)."""
    extra = os.O_NOFOLLOW
    if cloexec:
        extra |= os.O_CLOEXEC
    if nonblock:
        extra |= os.O_NONBLOCK
    return os.open(str(path), flags | extra, mode)
`````

## PAIR 3
FILE: dirtywork/osfs.py
KIND: edit_file
old is lines 39-42 after the command; the nearest definition above the change is `open_below` (line 38). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    """A descriptor to read the file `parts` below `folder`, with no symlink followed at any of
    them, where open_nofollow() looks at the last one only. A FIFO does not make it wait. POSIX
    only: Windows has no dir_fd."""
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
`````

NEW:
`````text
    """A descriptor to read the file `parts` below `folder`, with no symlink followed at any of
    them, where open_nofollow() looks at the last one only. A FIFO does not make it wait."""
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
`````

## PAIR 4
FILE: tests/test_osfs.py
KIND: edit_file
old is lines 3-15 after the command. OLD has 13 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import pytest
from dirtywork import osfs
# POSIX-only open flags, absent on Windows. Read with a 0 fallback so this module
# imports there (its Windows-only tests must collect); the composition test that
# uses them is POSIX-only and asserts against the real values.
_NOFOLLOW = getattr(os, "O_NOFOLLOW", 0)
_CLOEXEC = getattr(os, "O_CLOEXEC", 0)
_NONBLOCK = getattr(os, "O_NONBLOCK", 0)
from dirtywork.osfs import open_nofollow, _win_open_params, _win_open, INVALID_HANDLE_VALUE, ERROR_FILE_EXISTS, CREATE_NEW, OPEN_EXISTING, OPEN_ALWAYS, GENERIC_READ, GENERIC_WRITE, FILE_APPEND_DATA, FILE_ATTRIBUTE_REPARSE_POINT

WINDOWS_ONLY = pytest.mark.skipif(os.name != "nt", reason="Windows only")

def test_posix_refuses_file_symlink(tmp_path):
`````

NEW:
`````text
import pytest
from dirtywork.osfs import open_nofollow


def test_posix_refuses_file_symlink(tmp_path):
`````

## PAIR 5
FILE: tests/test_osfs.py
KIND: edit_file
old is lines 25-29 after the command; the nearest definition above the change is `test_posix_refuses_file_symlink` (line 15). OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert target.read_text() == ""


@pytest.mark.skipif(os.name == "nt", reason="POSIX composition")
def test_posix_keywords_add_only_the_requested_flags(monkeypatch):
`````

NEW:
`````text
    assert target.read_text() == ""


def test_posix_keywords_add_only_the_requested_flags(monkeypatch):
`````

## PAIR 6
FILE: tests/test_osfs.py
KIND: edit_file
old is lines 45-61 after the command; the nearest definition above the change is `fake_open` (line 32). OLD has 17 lines, NEW has 16 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    # file:line -> (flags passed to open_nofollow, mode, cloexec, nonblock, the literal flags the site composed before #96)
    "tools.py:104":  (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644, True, True,  os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW | _NONBLOCK | _CLOEXEC),
    "tools.py:216":  (os.O_WRONLY, 0o600, True, True,   os.O_WRONLY | _NOFOLLOW | _NONBLOCK | _CLOEXEC),
    "tools.py:256":  (os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, True, False,  os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW | _CLOEXEC),
    "tools.py:856":  (os.O_WRONLY, 0o600, True, True,   os.O_WRONLY | _NOFOLLOW | _NONBLOCK | _CLOEXEC),
    "rundir.py:105": (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW),
    "transcript.py:37": (os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND | _NOFOLLOW),
    "workspace.py:171": (os.O_RDONLY, 0o600, False, False, os.O_RDONLY | _NOFOLLOW),
    "workspace.py:185": (os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644, False, False, os.O_WRONLY | os.O_CREAT | os.O_APPEND | _NOFOLLOW),
    "bench.py:394":  (os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_APPEND | _NOFOLLOW),
    "sandbox/export.py:255": (os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, False, False, os.O_WRONLY | os.O_CREAT | os.O_EXCL | _NOFOLLOW),
    "sandbox/export.py:527": (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | _NOFOLLOW),
}


@pytest.mark.skipif(os.name == "nt", reason="POSIX composition")
@pytest.mark.parametrize("site", sorted(SITES))
`````

NEW:
`````text
    # file:line -> (flags passed to open_nofollow, mode, cloexec, nonblock, the literal flags the site composed before #96)
    "tools.py:104":  (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644, True, True,  os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC),
    "tools.py:216":  (os.O_WRONLY, 0o600, True, True,   os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC),
    "tools.py:256":  (os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, True, False,  os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC),
    "tools.py:856":  (os.O_WRONLY, 0o600, True, True,   os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC),
    "rundir.py:105": (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW),
    "transcript.py:37": (os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_NOFOLLOW),
    "workspace.py:171": (os.O_RDONLY, 0o600, False, False, os.O_RDONLY | os.O_NOFOLLOW),
    "workspace.py:185": (os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644, False, False, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW),
    "bench.py:394":  (os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW),
    "sandbox/export.py:255": (os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, False, False, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW),
    "sandbox/export.py:527": (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW),
}


@pytest.mark.parametrize("site", sorted(SITES))
`````

## PAIR 7
FILE: tests/test_osfs.py
KIND: edit_file
old is lines 98-118 after the command; the nearest definition above the change is `test_nofollow_guard_distinguishes_code_from_remote_program_strings` (line 96). OLD has 21 lines, NEW has 1 line: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert _raw_nofollow_lines("os.open(\n    path,\n    os.O_RDONLY | os.O_NOFOLLOW,\n)") == [1]


@pytest.mark.skipif(os.name == "nt", reason="POSIX values")
def test_posix_flag_fallbacks_are_the_real_values():
    assert (_NOFOLLOW, _CLOEXEC, _NONBLOCK) == (os.O_NOFOLLOW, os.O_CLOEXEC, os.O_NONBLOCK)


def test_module_imports_without_posix_only_flags():
    """Windows has no O_NOFOLLOW/O_CLOEXEC/O_NONBLOCK; this module must still import
    there. Simulate it in a subprocess: strip the attributes, then import."""
    import subprocess, sys, pathlib
    root = pathlib.Path(__file__).resolve().parent.parent
    code = ("import os\n"
            "for n in ('O_NOFOLLOW', 'O_CLOEXEC', 'O_NONBLOCK'):\n"
            "    if hasattr(os, n): delattr(os, n)\n"
            "import tests.test_osfs\n"
            "print('ok')\n")
    r = subprocess.run([sys.executable, "-c", code], cwd=str(root), capture_output=True, text=True,
                       env={**os.environ, "PYTHONPATH": str(root)}, timeout=60)
    assert r.returncode == 0 and r.stdout.strip() == "ok", r.stderr
`````

NEW:
`````text
    assert _raw_nofollow_lines("os.open(\n    path,\n    os.O_RDONLY | os.O_NOFOLLOW,\n)") == [1]
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 3 tests/test_osfs.py` (expect `15 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
