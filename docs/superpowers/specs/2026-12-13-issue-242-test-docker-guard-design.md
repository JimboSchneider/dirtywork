# Issue #242: a test without the docker marker cannot start docker (design)

This document describes the design as it was built. The working spec it replaces was written before
the build; a dry run with two reviewers changed it a little, and what they changed is summarised near
the end. Base of the change: `main` at `aaf8462`. The change is tests only, in two commits. The worker
commits are `6a673fe8ba25cf8f6e996d2e5405440744024eee` (W1) and
`012d0b5f11620d6ca89b5f873e13ae8b9da0ac96` (W2); the tree of each is equal to the reference commit it
was made from. Nothing is pushed and no PR is open.

## The problem

Issue #242, "The default test suite can start real Docker", was filed on 2026-12-13 at 09:47 CST. The
default run leaves the `docker`-marked tests out, but nothing stopped a test without the marker from
starting a `docker` process.

At `aaf8462` the default suite made 17 attempts to start `docker`. They were counted with the
planner's logging plugin, which refuses and logs every process whose first argument is docker.

| Attempts | Where | Why |
| --- | --- | --- |
| 1 | `_docker_available()` in `tests/conftest.py`, one `docker version` | Collection, outside any test. Wanted. |
| 16 | Seven tests that call `runs.cmd_list` | One `docker ps -a` and one `docker volume ls` per call. One of the seven calls it twice. |

The seven:

- `tests/test_main.py::test_runs_list_dispatches_to_cmd_list`
- `tests/test_runs.py::test_cmd_list_no_runs`
- `tests/test_runs.py::test_cmd_list_worktree_present_detection`
- `tests/test_runs.py::test_cmd_list_prints_table_with_status_and_started`
- `tests/test_runs.py::test_cmd_list_json_output`
- `tests/test_runs.py::test_cmd_list_unreadable_run_json_is_a_row_not_a_crash`
- `tests/test_runs.py::test_cmd_list_marks_resumed_runs`

With every attempt refused, the suite ended `3240 passed, 10 skipped, 38 deselected`. So none of those
tests needs the daemon to pass.

### The case that led to the issue

On the same day, while the fix for issue #237 was built in a scratch clone, a new test replaced
`docker_cli.run` with a fake and called the real `runs.cmd_export`. That did not cover it.
`resolve_image(image, *, run=run)` and `export_run(..., run=docker_cli.run, popen=subprocess.Popen)`
bind the real functions as default arguments at import time. So the export ran against the real daemon
and left one empty volume. It was removed with the owner's word.

The hard part was finding which path led to docker. That is why the refusal below keeps its traceback.

## The rule

The `docker` marker is the only thing that lets a test use a real Docker daemon. A test without it
cannot start a `docker` process and cannot reach a daemon.

## What was measured before designing

All on 2026-12-13, by the planner.

- pytest on the host venv is 9.2.0 with pluggy 1.7.0, Python 3.12.11. In the worker image
  `dirtywork-worker-pytest:0.14`, where the verify gate runs, it is pytest 7.2.1 with pluggy 1.0.0,
  Python 3.11.2. CI installs the newest pytest (`python -m pip install pytest`). The code has to work on
  both, so the hooks are old-style `hookwrapper=True` hooks (`outcome = yield`,
  `outcome.get_result()`), not `wrapper=True`.
- `DOCKER_HOST=unix:///nonexistent/dw-no-docker.sock docker version`, and the same with
  `docker volume ls`, fail with "failed to connect to the docker API at
  unix:///nonexistent/dw-no-docker.sock", although the configured context is `desktop-linux`. With
  `DOCKER_CONTEXT=desktop-linux` set as well the result is the same. macOS, Docker 29.7.2. Not checked on
  Linux or Windows.
- `tests/` is a package, so `tests/conftest.py` is the module `tests.conftest`.
- No test patched `subprocess.Popen.__init__` and none used `pytester` before this change.
- The parameter-id test. `tests/test_runner.py::test_gate_option_like_path_allowed_and_handed_over[docker]`
  has no `docker` marker (it is `@pytest.mark.parametrize("context", ["host", "docker"])`), but
  `"docker" in item.keywords` is true for it because of the parameter id. So it was skipped on a machine
  with no daemon. Its own comment says "no Docker run here".
- `python -m pytest -m docker --collect-only` selects 29 tests at `aaf8462`: 23 in
  `tests/test_docker_live.py`, 3 in `tests/test_docker_lifecycle.py`, 2 in `tests/test_docker_runs.py`,
  1 in `tests/test_docker_image.py`.

## The design, in two commits

Five files change: `tests/conftest.py`, `tests/fake_docker.py`, `tests/test_runs.py`,
`tests/test_main.py`, and the new `tests/test_docker_guard.py`. Against `aaf8462` it is +361 -9. The
commits are stacked in this order. Each was built by one worker run. A third commit holds the docs: this
spec, the plan, the ledger, the two sampler files, and one line in the README's contributing rules that
states the rule.

Why two commits: one commit with the guard and without the seven fakes fails the suite. W1 alone is a
complete step: the suite passes and asks Docker nothing. The split also keeps each brief far below the
edit-pair ceiling.

### Commit W1: the seven tests get a fake (3 files, +20 -8)

`tests/fake_docker.py` gains `no_docker(monkeypatch)`: every `docker_cli.run` call answers returncode 1
with no output (`lambda argv, timeout=None: FakeCaptured(1)`, the same lambda as the `_no_docker` it
replaces in `tests/test_runs.py`, whose two callers now call `no_docker`). The seven tests call it. No
assertion changed.

### Commit W2: the guard and its tests (2 files, +341 -1)

#### One predicate for "is a docker test"

`_is_docker_test(item)` in `tests/conftest.py` is `item.get_closest_marker("docker") is not None`. Both
places use it: `pytest_collection_modifyitems` (in place of `"docker" in item.keywords`) and the guard.
One predicate means the skip logic and the guard cannot disagree about which tests are docker tests.

#### `_docker_command(args, executable=None) -> str | None`

It returns the command line as text if starting it would start docker, else `None`.

- The program is `executable` when given. Otherwise it is `args[0]` of a list or tuple. Otherwise it is
  the first whitespace-separated token of one string, bytes or path.
- It is docker when its basename, lower-cased, with backslashes read as slashes, is `docker` or
  `docker.exe`.
- It never raises. For odd input it returns `None`, so `subprocess` gives its own error as before.
- When `executable` is given, the text ends with ` (executable=<program>)`, so the message names the
  program that would start.

#### `keep_docker_out()`

A context manager. Inside the block:

- `DOCKER_HOST` is `NO_DOCKER_HOST`, which is
  `"unix:///nonexistent/dirtywork-tests-use-no-docker.sock"`, and `DOCKER_CONTEXT` is unset.
- `subprocess.Popen.__init__` is wrapped. For a docker command, the command text is appended to a list
  and `pytest.fail` is called with the refusal text; the traceback is kept. Anything else goes to the
  previous `__init__` with its arguments as given. `args` may be positional or the keyword `args`;
  `executable` may be the third positional argument or a keyword.
- It yields the list. Everything is put back on exit, also when the block raises
  (`pytest.MonkeyPatch.context()`).

The refusal, where the start is attempted:

```
a test without the `docker` marker tried to start docker: <command>
Fake the call (tests/fake_docker.py and tests/docker_fakes.py hold the fakes), or mark the test with @pytest.mark.docker if it needs a real daemon.
```

Decisions and reasons:

- `pytest.fail` raises a `BaseException`. `_docker_state` in `dirtywork/runs.py` catches `Exception`
  around both of its queries and would swallow anything else.
- The traceback is kept, because it shows which path led to docker. That was the hard part of the case
  that led to the issue.
- `__init__` is patched on the class; the class is not replaced. Product code holds `subprocess.Popen`
  as a default argument (`export_run(..., popen=subprocess.Popen)`), and that is the same class object.
  Every start of a process through `subprocess` ends in that class, whichever function a test did or did
  not fake.
- `DOCKER_HOST` is the second line of defence, for what the wrapper cannot see: a docker started through
  a shell (`shell=True`, `sh -c`), `os.system`, `os.posix_spawn`, or by a child process.

#### The hook that applies it

`pytest_runtest_protocol` is an old-style hookwrapper. A test without the marker runs wholly inside
`keep_docker_out()`, and the list is kept in `item.stash`. A test with the marker is not touched.

Why a protocol hook and not an autouse fixture: the hook covers fixtures of module and session scope
that are set up during a test, which an autouse fixture would not.

#### The backstop

`pytest_runtest_makereport` is an old-style hookwrapper. If the list is not empty after a phase, it is
cleared, and if that phase's report passed, the report is set to failed with the swallowed text. A phase
that failed or was skipped anyway is left as it is.

The swallowed text, set on the report:

```
a test without the `docker` marker tried to start docker, and the code under test swallowed the refusal: <command>[; <command> ...]
Fake the call (tests/fake_docker.py and tests/docker_fakes.py hold the fakes), or mark the test with @pytest.mark.docker if it needs a real daemon.
```

The second line is one constant used by both texts. The backstop is for a refusal that the code under
test swallowed anyway, for example with `except BaseException`. Each phase answers for its own attempts,
because the list is cleared after each report.

#### What stays as it was

`_docker_available()`, the `docker_available` fixture and the docstring of
`pytest_collection_modifyitems` are unchanged. The one `docker version` at collection stays: it runs
outside any test, so the guard does not see it, and the skip logic needs the answer.

## What changes on purpose

One test is no longer skipped on a machine with no daemon:
`tests/test_runner.py::test_gate_option_like_path_allowed_and_handed_over[docker]`. It has no marker, so
it is not a docker test, and it never needed a daemon. In the worker image, which has no daemon, both of
its parameters passed (`2 passed in 0.32s`). On the host the count is 3240 + 35 new tests + this 1 test
that is no longer skipped = 3276.

## What does not change

- Product code. The default arguments stay: `resolve_image(image, *, run=run)`,
  `export_run(..., run=docker_cli.run, popen=subprocess.Popen)` and `DockerSandbox.__init__`. With the
  guard, a test that forgets to fake one of them fails instead of reaching the daemon.
- The `docker`-marked tests. For a marked test the new hooks do nothing. The list that
  `python -m pytest -m docker --collect-only` selects is the same 29 tests at `aaf8462` and at the
  worker's final tree.
- The one `docker version` at collection.
- The seven tests assert what they asserted.

## Known limits

Each was stated by a reviewer or by the planner. None is fixed.

- The wrapper does not refuse: a quoted program name inside one string (`'"docker" ps'`), a path with
  spaces inside one string, `sh -c 'docker ps'`, `['env', 'docker', 'ps']`, `os.system`,
  `os.posix_spawn`, or a grandchild process. `DOCKER_HOST` is the only cover for these, and it was
  measured on macOS only. In `dirtywork/`, a reviewer's grep found no `shell=True`, `os.system` or
  `posix_spawn`.
- A test that swallows the refusal and then calls `pytest.skip` is reported skipped. With a strict xfail
  it fails as XPASS(strict) without the refusal text. In both cases no docker process started.
- A higher-scope fixture's teardown that swallows a refusal is counted against the last test that used
  it.

## How it is tested

`tests/test_docker_guard.py` is new: 235 lines, 35 tests when collected. No test in it starts a real
process named docker. Its module docstring says so.

| Part | What it shows |
| --- | --- |
| `_docker_command` | 11 positive and 10 negative parametrized cases, and one test of the text. |
| `keep_docker_out()` used directly | A docker start is refused and recorded, with the exact text. `args=` and `executable=` as keywords are refused. `executable` as the third positional argument is refused. A non-docker process still runs. Everything is put back, also when the block raises. |
| An unmarked test | It sees `DOCKER_HOST == NO_DOCKER_HOST` and no `DOCKER_CONTEXT`. |
| End to end, six cases | `pytester.runpytest_inprocess`, with the inner `conftest.py` being `from tests.conftest import *`. |

The six end-to-end cases:

1. An unmarked inner test that starts docker fails with the refusal text, and the recorder saw nothing.
2. A marked inner test passes, and the recorder saw exactly its start.
3. A refusal swallowed by `except BaseException` still fails.
4. A swallowed refusal in a fixture's setup, and in a fixture's teardown, gives an error for that phase.
5. A module-scoped fixture that starts docker is refused.
6. With no daemon, the marked inner test is skipped, and an unmarked inner test whose parameter id is
   `docker` runs.

How the end-to-end cases avoid starting a real process: before each inner run, the outer test replaces
`subprocess.Popen.__init__` with a recorder that starts nothing, and replaces
`tests.conftest._docker_available`. So no inner test can start a real process, and the inner collection
asks no daemon. The recorder also takes the outer guard out of the way for the inner run.

`pytest_plugins = ["pytester"]` is set in the test module, and the tests passed on pytest 9.2.0 and on
7.2.1 (see the table below).

## What the dry run changed

The design was first built in a scratch clone by workflow `wf_ee19ddda-bb8`: three Sonnet agents (one
builder, two reviewers), 233,356 tokens, 53 tool calls, 23.1 minutes. The agents ran no docker. The
builder implemented the written design with no deviation (29 guard tests; full suite `3270 passed, 9
skipped, 38 deselected in 166.30s`; log 1 line). Both reviewers returned `ok: true` with 0 must-fix.

- Reviewer "guard": 1 should-fix (with `executable=` the message named `args[0]`, not the program that
  would start). Its 5 mutations were all caught. It did not check pytest 7.2.1.
- Reviewer "tests": 3 should-fix. Of 26 mutations, 22 were caught and 4 survived: `executable` as third
  positional argument was read by no test; a backstop limited to the call phase passed; two
  bytes-handling mutations passed.
- The planner's changes: the message names the executable when one is given; the traceback is kept (the
  builder had switched it off); 6 tests were added (bytes cases, `executable` as third positional, a
  swallowed refusal in fixture setup and teardown, a module-scoped fixture); a dead line and an unused
  parameter were removed. The file then had 35 tests. The 4 surviving mutations, run again by the
  planner, are each caught now (1, 1, 4 and 1 failing tests).
- One of the reviewer's full-suite logs held 2 lines. The planner explained it from the file times: the
  builder's run created the file at 11:45:08 CST and the reviewer's first run appended to it at 11:49:12
  CST. The plugin appends. Each run logged 1 line.

## The measured result

| Where | What | Result |
| --- | --- | --- |
| host, pytest 9.2.0, logging plugin | `tests/test_docker_guard.py` | `35 passed in 0.27s`, log 1 line |
| worker image, pytest 7.2.1 | `tests/test_docker_guard.py` | `35 passed in 0.09s` |
| worker image, pytest 7.2.1 | full suite, both commits | `3257 passed, 28 skipped, 38 deselected in 89.93s` |
| host, pytest 9.2.0, logging plugin | full suite, both commits | `3276 passed, 9 skipped, 38 deselected in 169.87s`, log 1 line |
| worker image, pytest 7.2.1 | full suite, commit W1 alone | `3221 passed, 29 skipped, 38 deselected in 89.88s` |
| host, pytest 9.2.0, logging plugin | full suite, commit W1 alone | `3240 passed, 10 skipped, 38 deselected in 173.78s`, log 1 line (it was 17) |
| host, pytest 9.2.0, no plugin | full suite, the worker's final code (`012d0b5`), run alone | `3276 passed, 9 skipped, 38 deselected in 170.41s` |
| host, pytest 9.2.0, logging plugin | the seven tests on a copy of the worker's final code with `no_docker(monkeypatch)` removed from each | `7 failed`, each with the refusal text |

The one logged line is always `docker version` from collection. The 9 host skips are 8 "Windows only" and
1 "filesystem refuses an undecodable filename".

## Done when

The five items of issue #242, each with what was measured.

| Item in the issue | What was measured |
| --- | --- |
| On a machine with Docker running, the default suite starts no `docker` process from inside a test. The one `docker version` in `tests/conftest.py` may stay. | With the planner's logging plugin the default suite on the worker's final code logged 1 start, the `docker version` at collection. It was 17. Without the plugin the same suite ended `3276 passed, 9 skipped, 38 deselected in 170.41s`. |
| A test without the `docker` marker that tries to start `docker` fails, and the message names the command. | On a copy of the worker's final code with `no_docker(monkeypatch)` removed from the seven tests: `7 failed`, each with the refusal text, which names the `docker ps -a` command. The traceback shows the path: `cmd_list`, `_docker_state`, `docker_cli.run`, `run_capped`, `_spawn`. |
| A test of that guard exists: it shows the failure for an unmarked test and no failure for a marked one. | End-to-end cases 1 and 2 in `tests/test_docker_guard.py`. |
| The seven tests listed above pass with a fake and assert what they assert today. | Commit W1 adds one line to each and changes no assertion. The suite passes on the host and in the worker image. |
| `python -m pytest -m docker` behaves as before. | `--collect-only` selects the same 29 tests before and after, and for a marked test the new hooks do nothing. The 29 tests were not run with this change (see "What was not verified"). The skip with no daemon changed for one unmarked test only, as designed. |

## The worker runs

Built with dirtywork 0.14.1 from PyPI, model `qwen/qwen3.6-35b-a3b` on Bionic, image
`dirtywork-worker-pytest:0.14`. Both runs ended `completed`, verdict accept, with 0 nudges, denials, tool
errors and resumes, and every file identical to the reference.

Brief W1: 13 edits, 9,054 bytes, sha256 `3fcaf5f75f05acde` (first 16); 18 turns, 108.3 run seconds. Brief
W2: 4 edits and 1 new file of 235 lines, 16,476 bytes, `f19e1566903d71ca`; 13 turns, 106.2 run seconds.
Totals: 401,057 prompt tokens, 7,179 completion tokens.

The first launch of W2 failed before the worker's first turn (`sandbox_error` after 0.55 s: "in-container
init failed: fatal: loose object ... is corrupt"), one second after the planner committed W1. The object
is valid on the host. The planner's reading, not proven: Docker Desktop's file sharing served a stale
view of a file whose time stamp had just changed. The failed launch left no worktree, branch, container
or volume. The second launch, 54 seconds later, used the same brief and completed; the worker was not
resumed, because it had not run.

## What was not verified

- That `DOCKER_HOST` keeps docker away from a daemon on Linux and on Windows.
- Windows: 8 tests are "Windows only" and were skipped here. CI's Windows job is advisory.
- CI has not run: nothing is pushed.
- The 29 `docker`-marked tests were not run with this change, because they create containers. For a
  marked test the new hooks do nothing, the list `-m docker` selects is unchanged, and the marked path is
  tested with a recorder in `tests/test_docker_guard.py`. CI's Docker job runs
  `tests/test_docker_live.py` and `tests/test_docker_lifecycle.py`.
- Whether a launch right after a commit can fail again in the way the first W2 launch did, and why
  exactly.
