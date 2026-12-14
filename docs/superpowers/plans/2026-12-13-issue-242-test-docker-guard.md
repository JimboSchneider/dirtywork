# Issue #242: test guard against real Docker (plan)

## Goal

No test without the `docker` marker may start a real `docker` process (issue #242). Today the default
suite starts `docker` 17 times at `main` `aaf8462`. The change is in tests only: seven tests get a fake
Docker, and `tests/conftest.py` gets a guard that fails any unmarked test that tries to start docker.
This plan says how the work was done. Product code does not change.

## How the work is done here

The released dirtywork from PyPI (0.14.1, run with `pipx run --spec`) and a local worker model
(`qwen/qwen3.6-35b-a3b` on the local server at `http://localhost:1234/v1`) build every code change.
The planner (the model that plans and reviews) writes the briefs and reviews the results; the planner
does not implement. Docs come after the code.

For this issue the planner wrote the design. One builder and two reviewers (3 Sonnet agents) built it
on a scratch clone and attacked it, and the planner changed the code and added tests after their
findings. That scratch work is the dry run; its result is the reference. Each brief was then
generated from the reference by a script (`gen.py`) and replayed onto the base tree by a second script
(`replay.py`) that shares no code with the first. For both briefs every file came out identical to the
reference and the whole-tree diff was empty. A worker run counts as correct only if every file it
changed is byte-identical to the reference.

## The order

Two steps, one brief and one worker run each, on the base `aaf8462` (`main`). W2 is stacked on the
commit the planner made after W1:

1. W1, on `aaf84620a1e6eef1deb5f010035074c53a28dd9e`.
2. W2, on `6a673fe8ba25cf8f6e996d2e5405440744024eee` (W1's commit).

Why two briefs:

- One commit with the guard and without the seven fakes fails the suite, because those seven tests start
  docker. So the fakes come first.
- Two briefs stay far below the edit-pair ceiling.
- W1 alone is a complete step: the suite passes and asks Docker nothing.

| | W1 | W2 |
| --- | --- | --- |
| Brief | 13 edit pairs, 0 new files | 5 edit pairs (4 edits and 1 new file of 235 lines) |
| Files | 3 | 2 |
| Commit made after review | `6a673fe8ba25cf8f6e996d2e5405440744024eee` | `012d0b5f11620d6ca89b5f873e13ae8b9da0ac96` |

### Brief W1: seven tests stop asking the real Docker

This brief adds `no_docker(monkeypatch)` to `tests/fake_docker.py`: every `docker_cli.run` call answers
returncode 1 with no output. Six of the seven tests that call `runs.cmd_list` in `tests/test_runs.py`
call it, and so does the seventh, in `tests/test_main.py`
(`test_runs_list_dispatches_to_cmd_list`). The helper replaces `_no_docker` in `tests/test_runs.py`,
whose two callers (`_activity_store` and
`test_cmd_list_takes_status_and_activity_from_one_reader_call`) now call `no_docker`. No assertion
changes and no file outside `tests/` changes. The brief is 9,054 bytes, has 13 edit pairs (13 edits, 0
new files), and its sha256 starts with `3fcaf5f75f05acde`. Expected in the VERIFY text: `284 passed`
(`tests/test_runs.py tests/test_main.py`).

```````text
Issue #242, brief W1 (seven tests stop asking the real Docker). Seven tests call "dirtywork runs list", which asks Docker for the containers and volumes of dirtywork runs through docker_cli.run. They pass with or without Docker, but on a machine where Docker runs they query the developer's real daemon. This brief adds one helper, no_docker(monkeypatch), to tests/fake_docker.py: it makes every docker_cli.run call answer returncode 1 with no output. The seven tests call it. The helper replaces _no_docker in tests/test_runs.py, which did the same thing for two other tests. No assertion changes and no file outside tests/ changes.

Touch ONLY these files: `tests/fake_docker.py`, `tests/test_main.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `tests/fake_docker.py`, not `/work/tests/fake_docker.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Three files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/fake_docker.py
KIND: edit_file
old is lines 1-5 at the base.

OLD:
`````text
"""Shared FakeCaptured double for tests that stub dirtywork.sandbox.docker_cli.run."""
from __future__ import annotations


class FakeCaptured:
`````

NEW:
`````text
"""Shared doubles for tests that stub dirtywork.sandbox.docker_cli.run."""
from __future__ import annotations

from dirtywork.sandbox import docker_cli


class FakeCaptured:
`````

## PAIR 2
FILE: tests/fake_docker.py
KIND: edit_file
old is line 13 at the base; the nearest definition above the change is `__init__` (line 9).

OLD:
`````text
        self.timed_out = timed_out
`````

NEW:
`````text
        self.timed_out = timed_out


def no_docker(monkeypatch) -> None:
    """Every docker_cli.run call answers returncode 1 with no output, as a docker
    command that failed does. For a test that reaches a Docker query it is not about."""
    monkeypatch.setattr(docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1))
`````

## PAIR 3
FILE: tests/test_main.py
KIND: edit_file
old is lines 11-13 at the base.

OLD:
`````text
from dirtywork.sandbox.docker_cli import DockerError

from .provider_doubles import (DictProvider, PreflightProvider, patch_provider,
`````

NEW:
`````text
from dirtywork.sandbox.docker_cli import DockerError

from .fake_docker import no_docker
from .provider_doubles import (DictProvider, PreflightProvider, patch_provider,
`````

## PAIR 4
FILE: tests/test_main.py
KIND: edit_file
old is lines 1902-1903 at the base; the nearest definition above the change is `test_runs_list_dispatches_to_cmd_list` (line 1899).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    rc = m.main(["runs", "list", "--json"])
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    rc = m.main(["runs", "list", "--json"])
`````

## PAIR 5
FILE: tests/test_runs.py
KIND: edit_file
old is lines 16-21 at the base.

OLD:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args

from .fake_docker import FakeCaptured


def _git(repo, *args):
`````

NEW:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args

from .fake_docker import FakeCaptured, no_docker


def _git(repo, *args):
`````

## PAIR 6
FILE: tests/test_runs.py
KIND: edit_file
old is lines 42-43 at the base; the nearest definition above the change is `test_cmd_list_prints_table_with_status_and_started` (line 41).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "fix-bug-0101", {
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "fix-bug-0101", {
`````

## PAIR 7
FILE: tests/test_runs.py
KIND: edit_file
old is lines 57-59 at the base; the nearest definition above the change is `test_cmd_list_json_output` (line 57).

OLD:
`````text
def test_cmd_list_json_output(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
`````

NEW:
`````text
def test_cmd_list_json_output(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "slug1", {
`````

## PAIR 8
FILE: tests/test_runs.py
KIND: edit_file
old is lines 71-72 at the base; the nearest definition above the change is `test_cmd_list_marks_resumed_runs` (line 70).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "aaa-first", {
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "aaa-first", {
`````

## PAIR 9
FILE: tests/test_runs.py
KIND: edit_file
old is lines 95-96 at the base; the nearest definition above the change is `test_cmd_list_no_runs` (line 94).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    rc = runs.cmd_list(argparse.Namespace(json=False))
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    rc = runs.cmd_list(argparse.Namespace(json=False))
`````

## PAIR 10
FILE: tests/test_runs.py
KIND: edit_file
old is lines 102-103 at the base; the nearest definition above the change is `test_cmd_list_worktree_present_detection` (line 101).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-present"
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    wt = repo / ".worktrees" / "dw-present"
`````

## PAIR 11
FILE: tests/test_runs.py
KIND: edit_file
old is lines 155-156 at the base; the nearest definition above the change is `test_cmd_list_unreadable_run_json_is_a_row_not_a_crash` (line 154).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = (tmp_path / "runs" / "broken")
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    run_dir = (tmp_path / "runs" / "broken")
`````

## PAIR 12
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1023-1034 at the base; the nearest definition above the change is `test_runs_note_through_the_parser` (line 1016).

OLD:
`````text
    assert "no such run" in capsys.readouterr().err


def _no_docker(monkeypatch):
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1))


def _activity_store(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == 7)
    _no_docker(monkeypatch)
    root = tmp_path / "runs"
`````

NEW:
`````text
    assert "no such run" in capsys.readouterr().err


def _activity_store(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == 7)
    no_docker(monkeypatch)
    root = tmp_path / "runs"
`````

## PAIR 13
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1067-1069 at the base; the nearest definition above the change is `test_cmd_list_takes_status_and_activity_from_one_reader_call` (line 1066).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "only", {"status": "running"})
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "only", {"status": "running"})
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_runs.py tests/test_main.py` (expect `284 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
```````

### Brief W2: a test without the docker marker cannot start docker

This brief builds on W1. In `tests/conftest.py` it adds `_is_docker_test`, `NO_DOCKER_HOST`,
`_docker_command`, the context manager `keep_docker_out()`, and two hook wrappers
(`pytest_runtest_protocol` and `pytest_runtest_makereport`). It makes `pytest_collection_modifyitems`
ask `_is_docker_test` (the marker itself) instead of the word `docker` among the test's keywords. It
adds `tests/test_docker_guard.py` (235 lines, 35 tests when collected), which tests the guard without
starting any docker process. The brief is 16,476 bytes, has 5 edit pairs (4 edits and 1 new file of 235
lines), and its sha256 starts with `f19e1566903d71ca`. Expected in the VERIFY text: `319 passed`
(`tests/test_docker_guard.py tests/test_runs.py tests/test_main.py`).

```````text
Issue #242, brief W2 (a test without the docker marker cannot start docker). It builds on brief W1, which is already in this tree. tests/conftest.py gets a guard: while a test without the docker marker runs, starting a process named docker through subprocess fails the test with a message that names the command, and the DOCKER_HOST environment variable points at a socket that does not exist. A test with the marker is left alone. The rule that skips docker tests when no daemon answers now asks for the marker itself, not for the word among the test's keywords. tests/test_docker_guard.py is new and tests the guard without starting any docker process. No file outside tests/ changes.

Touch ONLY these files: `tests/conftest.py`, `tests/test_docker_guard.py`.
Use paths relative to the working directory, with no leading slash: `tests/conftest.py`, not `/work/tests/conftest.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
One file exists: NEVER write_file or append_file on it; use edit_file with the exact old/new text below. One file is new (`tests/test_docker_guard.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/conftest.py
KIND: edit_file
old is lines 2-4 at the base.

OLD:
`````text
from __future__ import annotations

import shutil
`````

NEW:
`````text
from __future__ import annotations

import contextlib
import os
import shutil
`````

## PAIR 2
FILE: tests/conftest.py
KIND: edit_file
old is lines 7-10 at the base.

OLD:
`````text
import pytest


def _docker_available() -> bool:
`````

NEW:
`````text
import pytest

# The `docker` marker is the only thing that lets a test use a real Docker daemon
# (issue #242). While a test without it runs, keep_docker_out() below refuses to start
# a `docker` process, and `docker` is pointed at this address, where nothing listens:
# that covers a docker started in a way the refusal cannot see (a shell, a child).
NO_DOCKER_HOST = "unix:///nonexistent/dirtywork-tests-use-no-docker.sock"

_ADVICE = (
    "Fake the call (tests/fake_docker.py and tests/docker_fakes.py hold the fakes), "
    "or mark the test with @pytest.mark.docker if it needs a real daemon."
)
_REFUSED = pytest.StashKey[list]()


def _docker_available() -> bool:
`````

## PAIR 3
FILE: tests/conftest.py
KIND: edit_file
old is lines 23-26 at the base; the nearest definition above the change is `docker_available` (line 22).

OLD:
`````text
    return _docker_available()


def pytest_collection_modifyitems(config, items):
`````

NEW:
`````text
    return _docker_available()


def _is_docker_test(item) -> bool:
    """True only for a test that carries the `docker` marker. A parameter id or a
    name that merely contains the word does not count."""
    return item.get_closest_marker("docker") is not None


def pytest_collection_modifyitems(config, items):
`````

## PAIR 4
FILE: tests/conftest.py
KIND: edit_file
old is lines 35-37 at the base; the nearest definition above the change is `pytest_collection_modifyitems` (line 26).

OLD:
`````text
    for item in items:
        if "docker" in item.keywords:
            item.add_marker(skip_docker)
`````

NEW:
`````text
    for item in items:
        if _is_docker_test(item):
            item.add_marker(skip_docker)


def _docker_command(args, executable=None) -> str | None:
    """The command line as text if starting it would start `docker`, else None.
    The program is `executable` when given, as it is for subprocess. Never raises:
    odd input gives None, so subprocess reports it as it always did."""
    try:
        if executable is not None:
            program = os.fspath(executable)
        elif isinstance(args, (list, tuple)):
            program = os.fspath(args[0])
        else:
            program = os.fspath(args).split()[0]
        if isinstance(program, bytes):
            program = os.fsdecode(program)
        name = os.path.basename(program.replace("\\", "/")).lower()
        if name not in ("docker", "docker.exe"):
            return None
        if isinstance(args, (list, tuple)):
            text = " ".join(os.fsdecode(a) if isinstance(a, bytes) else str(a) for a in args)
        else:
            text = os.fsdecode(os.fspath(args))
        return text if executable is None else f"{text} (executable={program})"
    except Exception:
        return None


@contextlib.contextmanager
def keep_docker_out():
    """Refuse to start a `docker` process inside the block, and point any docker that
    gets started some other way (a shell, a child) at a socket that does not exist.
    Yields the list of refused commands. Everything is put back on exit.
    The refusal is pytest.fail, a BaseException, so that code under test which
    catches Exception around a docker call cannot swallow it; its traceback shows
    which path led to docker."""
    refused: list[str] = []
    previous = subprocess.Popen.__init__

    def guarded(self, *a, **k):
        args = a[0] if a else k.get("args")
        executable = a[2] if len(a) > 2 else k.get("executable")
        command = _docker_command(args, executable)
        if command is not None:
            refused.append(command)
            pytest.fail(
                f"a test without the `docker` marker tried to start docker: {command}\n{_ADVICE}")
        return previous(self, *a, **k)

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DOCKER_HOST", NO_DOCKER_HOST)
        mp.delenv("DOCKER_CONTEXT", raising=False)
        mp.setattr(subprocess.Popen, "__init__", guarded)
        yield refused


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item):
    """A test without the `docker` marker runs wholly inside keep_docker_out():
    its fixtures of every scope, the call and the teardown."""
    if _is_docker_test(item):
        yield
        return
    with keep_docker_out() as refused:
        item.stash[_REFUSED] = refused
        yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """The backstop: a refusal that the code under test swallowed (it caught
    BaseException, or it ran in another thread) still fails the phase it happened in.
    A phase that failed or was skipped anyway is left as it is."""
    outcome = yield
    refused = item.stash.get(_REFUSED, None)
    if not refused:
        return
    commands = "; ".join(refused)
    refused.clear()                       # each phase answers for its own attempts
    report = outcome.get_result()
    if report.passed:
        report.outcome = "failed"
        report.longrepr = (
            "a test without the `docker` marker tried to start docker, and the code "
            f"under test swallowed the refusal: {commands}\n{_ADVICE}"
        )
`````

## PAIR 5
FILE: tests/test_docker_guard.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""The guard in tests/conftest.py: a test without the `docker` marker cannot start docker.

No test here starts a real process named docker: the end-to-end cases swap in a
recorder that starts nothing before the inner run begins."""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

import pytest

from . import conftest as guard
from .conftest import NO_DOCKER_HOST, keep_docker_out

pytest_plugins = ["pytester"]

REFUSAL = "a test without the `docker` marker tried to start docker: "
SWALLOWED = "the code under test swallowed the refusal: "


@pytest.mark.parametrize("args, executable", [
    (["docker", "ps"], None),
    (["/usr/local/bin/docker", "ps"], None),
    (["C:\\Program Files\\Docker\\docker.exe", "ps"], None),
    (["DOCKER", "ps"], None),
    ("docker ps -a", None),
    (["something", "ps"], "/usr/bin/docker"),
    ([pathlib.Path("/usr/bin/docker"), "ps"], None),
    (pathlib.Path("/usr/bin/docker"), None),
    ([b"docker", b"ps"], None),
    (b"/usr/bin/docker ps", None),
    (["something"], b"/usr/bin/docker"),
])
def test_docker_command_found(args, executable):
    assert guard._docker_command(args, executable) is not None


@pytest.mark.parametrize("args, executable", [
    (["git", "status"], None),
    (["docker-compose", "up"], None),
    ("echo docker", None),
    (["/opt/docker/bin/git", "log"], None),
    (["docker", "ps"], "/usr/bin/git"),
    ([], None),
    ("", None),
    (None, None),
    ([object()], None),
    (12, None),
])
def test_docker_command_not_found(args, executable):
    assert guard._docker_command(args, executable) is None


def test_docker_command_text():
    assert guard._docker_command(["docker", "volume", "ls"]) == "docker volume ls"
    assert guard._docker_command([b"docker", b"ps"]) == "docker ps"
    assert guard._docker_command(b"docker ps -a") == "docker ps -a"
    assert guard._docker_command(["tool", "ps"], "/usr/bin/docker") == "tool ps (executable=/usr/bin/docker)"


def test_guard_refuses_docker_and_records_it(request):
    with keep_docker_out() as refused:
        with pytest.raises(pytest.fail.Exception) as info:
            subprocess.Popen(["docker", "volume", "ls"])
    assert str(info.value) == REFUSAL + "docker volume ls\n" + guard._ADVICE
    assert refused == ["docker volume ls"]
    assert request.node.stash[guard._REFUSED] == []   # the inner block refused first


def test_guard_refuses_docker_given_as_keywords():
    with keep_docker_out() as refused:
        with pytest.raises(pytest.fail.Exception):
            subprocess.Popen(args=["tool", "ps"], executable="/usr/bin/docker")
    assert refused == ["tool ps (executable=/usr/bin/docker)"]


def test_guard_refuses_docker_given_as_the_third_positional_argument():
    with keep_docker_out() as refused:
        with pytest.raises(pytest.fail.Exception):
            subprocess.Popen(["tool", "ps"], -1, "/usr/bin/docker")
    assert refused == ["tool ps (executable=/usr/bin/docker)"]


def test_guard_lets_other_processes_run():
    with keep_docker_out() as refused:
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        assert proc.wait() == 0
    assert refused == []


def test_guard_restores_everything(monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "unix:///elsewhere.sock")
    monkeypatch.setenv("DOCKER_CONTEXT", "somewhere")
    before = subprocess.Popen.__init__
    with keep_docker_out():
        assert os.environ["DOCKER_HOST"] == NO_DOCKER_HOST
        assert "DOCKER_CONTEXT" not in os.environ
        assert subprocess.Popen.__init__ is not before
    assert subprocess.Popen.__init__ is before
    assert os.environ["DOCKER_HOST"] == "unix:///elsewhere.sock"
    assert os.environ["DOCKER_CONTEXT"] == "somewhere"


def test_guard_restores_everything_when_the_block_raises():
    before = subprocess.Popen.__init__
    host = os.environ.get("DOCKER_HOST")
    with pytest.raises(RuntimeError):
        with keep_docker_out():
            raise RuntimeError("boom")
    assert subprocess.Popen.__init__ is before
    assert os.environ.get("DOCKER_HOST") == host


def test_an_unmarked_test_sees_no_docker_host():
    assert os.environ["DOCKER_HOST"] == NO_DOCKER_HOST
    assert "DOCKER_CONTEXT" not in os.environ


def _inner_run(pytester, monkeypatch, source, daemon=True):
    """Run `source` as an inner test module under the real guard hooks. Starting a
    process does nothing: the recorder replaces Popen.__init__ first. Returns the
    result and the list of command lines the recorder saw."""
    seen = []
    monkeypatch.setattr(subprocess.Popen, "__init__", lambda self, args, *a, **k: seen.append(args))
    monkeypatch.setattr(guard, "_docker_available", lambda: daemon)
    pytester.makeconftest("from tests.conftest import *\n")
    pytester.makepyfile(source)
    return pytester.runpytest_inprocess("-p", "no:cacheprovider"), seen


def test_inner_unmarked_test_that_starts_docker_fails(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess

        def test_x():
            subprocess.Popen(["docker", "ps"])
    """)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*" + REFUSAL + "docker ps*"])
    assert seen == []


def test_inner_marked_test_may_start_docker(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess
        import pytest

        @pytest.mark.docker
        def test_x():
            subprocess.Popen(["docker", "ps"])
    """)
    result.assert_outcomes(passed=1)
    assert seen == [["docker", "ps"]]


def test_inner_swallowed_refusal_still_fails(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess

        def test_x():
            try:
                subprocess.Popen(["docker", "ps"])
            except BaseException:
                pass
    """)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*" + SWALLOWED + "docker ps*"])
    assert seen == []


def test_inner_swallowed_refusal_in_a_fixture_fails_that_phase(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess
        import pytest

        def swallow():
            try:
                subprocess.Popen(["docker", "ps"])
            except BaseException:
                pass

        @pytest.fixture
        def in_setup():
            swallow()

        @pytest.fixture
        def in_teardown():
            yield
            swallow()

        def test_setup(in_setup):
            pass

        def test_teardown(in_teardown):
            pass
    """)
    result.assert_outcomes(passed=1, errors=2)   # test_teardown's own call passed
    result.stdout.fnmatch_lines(["*ERROR at setup of test_setup*", "*" + SWALLOWED + "docker ps*",
                                 "*ERROR at teardown of test_teardown*", "*" + SWALLOWED + "docker ps*"])
    assert seen == []


def test_inner_fixture_of_a_wider_scope_is_refused_too(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess
        import pytest

        @pytest.fixture(scope="module")
        def listing():
            subprocess.Popen(["docker", "volume", "ls"])

        def test_x(listing):
            pass
    """)
    result.assert_outcomes(errors=1)
    result.stdout.fnmatch_lines(["*" + REFUSAL + "docker volume ls*"])
    assert seen == []


def test_inner_marker_skips_without_a_daemon_but_a_parameter_id_does_not(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import pytest

        @pytest.mark.docker
        def test_marked():
            pass

        @pytest.mark.parametrize("context", ["host", "docker"])
        def test_param(context):
            pass
    """, daemon=False)
    result.assert_outcomes(passed=2, skipped=1)
    assert seen == []
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_docker_guard.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_docker_guard.py tests/test_runs.py tests/test_main.py` (expect `319 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
```````

### Run

The planner's launch script did the same things for each brief. `<id>` is `W1` or `W2`, `<from>` is the
commit the run is branched from, and `<checkout>` is the path of the dirtywork checkout.

1. It refused to start if another `dirtywork run` or `dirtywork resume` was active, if the brief file
   was empty, or if the main checkout was not clean.
2. It started the sampler in the background (it blocks in the foreground). The CSV was written outside
   the repository, so that the checkout stayed clean for `--branch-from`, and was copied to
   `docs/superpowers/bench/` afterwards:

   ```
   tools/soak_sampler.sh <scratch folder>/2026-12-13-issue-242-<id>-sampler.csv &
   ```

3. It ran the brief, word for word from its file:

   ```
   pipx run --spec 'dirtywork==0.14.1' dirtywork run "$(cat brief-<id>.txt)" \
     --repo <checkout> --branch-from <from> \
     --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 \
     --sandbox docker --image dirtywork-worker-pytest:0.14 --memory 16g --cpus 8 \
     --reasoning-effort none --max-tokens 16384 \
     --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
     --max-turns 60 --timeout 1800
   ```

4. It stopped the sampler: `tools/soak_sampler.sh <the same CSV> --stop`.

`<from>` was a commit id each time:

| Run | Slug | `--branch-from` |
| --- | --- | --- |
| W1 | `issue-242-brief-w1-seven-1213121555-0f7fed61` | `aaf84620a1e6eef1deb5f010035074c53a28dd9e` (the base) |
| W2 | `issue-242-brief-w2-a-1213122156-da70eac6` | `6a673fe8ba25cf8f6e996d2e5405440744024eee` (W1's commit) |

W1 ran from 12:15:55 to 12:17:44 CST, W2 from 12:21:56 to 12:23:43 CST, both on 2026-12-13.

The first launch of W2 failed before the worker's first turn. The planner launched it at 12:21:02 CST,
one second after the planner committed W1 in the W1 worktree (the same repository). Its slug was
`issue-242-brief-w2-a-1213122102-3f2a2148`. The status was `sandbox_error` after 0.55 s:
`in-container init failed: fatal: loose object 72aaf2b642a67b0c6f671286b3f1d908dafbaf8d (stored in
/repo.git/objects/72/aaf2b642a67b0c6f671286b3f1d908dafbaf8d) is corrupt`. On the host that object is a
valid tree (one entry, `SKILL.md`) that has been in the repository since 2026-11-29, and its content
hashes to its name. Its modification time was 12:21:01 CST, one second before the launch. Read from a
container a minute later, it was a `tree` with no error. The planner's reading, not proven: Docker
Desktop's file sharing served a stale view of a file whose time stamp had just changed. The earlier runs
the same day were also launched seconds after a commit and did not fail. The failed launch left no
worktree, no branch, no container and no volume; its run folder is kept. The second launch, 54 seconds
later, used the same brief and the same commit and completed. The worker was not resumed and got no
feedback, because it had not run.

Recorded for each run: status, turns, run seconds, prompt and completion tokens, time waiting on the
model and in the verify gate, tool calls, nudges, firewall denials, the container and host suite counts,
the number of files identical to the reference, the verdict, and the sampler file. These go into the
ledger under `docs/superpowers/bench/`.

### Review

For each run, in order:

1. Byte comparison. The run leaves its changes uncommitted, so compare the worktree, not the branch
   tip: every touched file against the same file in the reference (W1: 3 files, W2: 2). Any difference,
   or any other touched file, is a finding. Result: 3 of 3 and 2 of 2 identical.
2. `git diff --check`: clean in both worktrees.
3. The full suite on the host, from a scratch Python 3.12 virtual environment, with the planner's
   logging plugin that refuses and logs every process whose first argument is docker. W1:
   `3240 passed, 10 skipped, 38 deselected in 169.56s`, log 1 line. W2:
   `3276 passed, 9 skipped, 38 deselected`, log 1 line. On the final code the suite was run once more,
   alone and without the plugin, as a developer runs it:
   `3276 passed, 9 skipped, 38 deselected in 170.41s`.
4. The verdict, `accept` for both, recorded with `dirtywork runs verdict`. The review took 186.1 s for
   W1 and 209.9 s for W2, as `runs verdict` recorded them.
5. The commit, made by the planner on the run's branch: `6a673fe8ba25cf8f6e996d2e5405440744024eee` for W1
   and `012d0b5f11620d6ca89b5f873e13ae8b9da0ac96` for W2.
6. The tree comparison: the tree of each commit is equal to the tree of its reference commit (yes for
   both).

After the runs: containers 16 and volumes 103 (44 named `dw-`) on the machine, the same as before them.

### Fallback

If a worker's result is wrong or its verify gate fails, resume once with feedback that names the exact
pair or finding (`dirtywork resume <slug> --feedback ...`). Only if that also fails does a Claude
implementer repair the step, and then the PR must say so explicitly. Neither was needed: both runs
completed, their files were byte-identical to the reference, and they had 0 resumes and 0 nudges.

### Acceptance

- [x] Commit W1: the seven tests call `no_docker(monkeypatch)`; `_no_docker` is removed; no assertion
  changed (done; 3 of 3 files identical to the reference).
- [x] Commit W2: the guard in `tests/conftest.py` and `tests/test_docker_guard.py` exist (done; 2 of 2
  files identical to the reference).
- [x] Two worker runs completed, each with 0 nudges, 0 firewall denials, 0 tool errors and 0 resumes
  (done: W1 18 turns, W2 13 turns).
- [x] Each commit's tree equals its reference commit's tree (done).
- [x] The verify gate passed in round 1 for both runs (done: `3221 passed, 29 skipped, 38 deselected in
  86.36s` and `3257 passed, 28 skipped, 38 deselected in 86.49s`).
- [x] The full suite on the host passes, with the logging plugin (done: W1 alone `3240 passed, 10
  skipped, 38 deselected`, and the log holds 1 line where it held 17 at `aaf8462`; both commits `3276
  passed, 9 skipped, 38 deselected`, log 1 line, which is `docker version` from collection).
- [x] The full suite on the host passes on the final code without the plugin (done:
  `3276 passed, 9 skipped, 38 deselected in 170.41s`).
- [x] With `no_docker(monkeypatch)` removed from the seven tests on a copy of the final code, each fails
  with the refusal text (done: `7 failed`).
- [x] Two accept verdicts recorded (done).
- [x] Docs: spec, this plan with both briefs, ledger, two sampler files, one line in the README's
  contributing rules (done).
- [x] The reference checked on both pytest versions, 9.2.0 on the host and 7.2.1 in the worker image
  (done: `tests/test_docker_guard.py` 35 passed on both).
- [ ] Branch pushed and PR opened (not done: needs the owner's word; nothing is pushed and no PR is
  open).
- [ ] CI run on the change (not done: nothing is pushed, so CI has not run; CI's Windows job is advisory).
- [ ] The 29 `docker`-marked tests run with this change (not done: they create containers; for a marked
  test the new hooks do nothing, and the list `-m docker` selects is the same 29 tests before and
  after).
- [ ] Check that `DOCKER_HOST` keeps docker away from a daemon on Linux and on Windows (not done: measured
  on macOS with Docker 29.7.2 only).
