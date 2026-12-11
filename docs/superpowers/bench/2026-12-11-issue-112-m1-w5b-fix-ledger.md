# Issue #112 M1-W5b-fix (issue #211): stop the sandbox when Ctrl-C lands during setup: run ledger

On 2026-12-11 the released dirtywork 0.14.1 ran brief M1-W5b-fix of the issue #112 plan against this repository with Qwen3.6-35B-A3B as the worker. This is a review fix for PR #234. An external review found (priority P2) that a Ctrl-C during watchdog startup left the sandbox unstopped. `_build_sandbox` in `dirtywork/__main__.py` guarded only `sandbox.start()`. A Ctrl-C while the watchdog thread started, or before `_execute` had bound the function's result, ended the run with status `interrupted` and rolled the new worktree back without ever calling `sandbox.stop()`. The fix splits the function: `_make_sandbox` only constructs the backend, `_execute` binds it, and `_build_sandbox` starts it and stops it again if anything in the setup fails, so the existing `finally` in `_execute` stops the sandbox on every way out. The run completed on the first attempt in 16 turns and 186.3 s, and every changed file is byte-identical to the dry-run commit. The run itself commits nothing: the change is uncommitted in the run worktree.

## How to read this ledger

- **Brief**: the written task given to the worker model. Here it is the plan's brief M1-W5b-fix, launched word for word.
- **Dry run**: before the worker runs, the planner (here Claude, the model that also reviews the result) makes the same change itself on a scratch clone. The brief is generated from that commit's edit pairs (an edit pair is "replace this exact text with that exact text"), and replaying it must reproduce the commit exactly. The dry run is the answer key.
- **Byte-identical**: two files have exactly the same bytes, checked with `cmp`. It is the strictest way to say the worker's result equals the dry run.
- **Verify gate**: after the worker says it is done, dirtywork itself runs the test command (`python3 -m pytest -q -p no:cacheprovider`) inside the worker's container. The run only counts as passed if that exits 0.
- **Red check**: run the new tests against the old, unfixed code. They must fail there. If they pass on the bug, they do not guard against it.
- **Nudge**: a message dirtywork sends when the worker stalls or answers without using a tool. 0 means the worker never needed one.
- **Firewall denial**: dirtywork refused a tool call from the worker, for example a path outside its workspace. 0 means none were refused.
- **Selected tests**: passed plus skipped. It is the number of tests pytest chose to run, whether or not they were skipped.

Other words used below:

- **Sandbox**: the place where a run's worker does its work. In Docker mode it is a container plus a volume (the container's disk); in host mode it is the worktree itself. Starting a sandbox creates things outside dirtywork's own process, and stopping it removes them. If a run ends without stopping the sandbox, those things are left behind.
- **Watchdog thread**: a background thread that a Docker sandbox starts after the container is up, to keep an eye on the worker's limits.
- **Ctrl-C versus SIGTERM**: Ctrl-C sends the signal SIGINT. SIGTERM and SIGHUP are the signals a `kill` command or a closing terminal sends. dirtywork's cancel gate (`dirtywork/cancel.py`) can make SIGTERM and SIGHUP wait until a step is finished; it cannot do that for Ctrl-C. So during setup a SIGTERM is held and handled correctly, and only a Ctrl-C can arrive in the middle of a step. That is why this bug shows only with Ctrl-C.
- **Bind**: to assign the result of a function call to a variable. Until `_execute` had bound the sandbox to a variable, the cleanup code in its `finally` block had nothing to stop. After the fix the sandbox is bound first and started second, so anything the start creates is already owned by the `finally`.
- **P2**: the review's priority label for a real bug that should be fixed but is not an emergency.
- **Fake Docker harness**: the test suite's stand-in for the Docker command line. It records what dirtywork asks Docker to do, so a test can check that `stop()` was called, without a real Docker daemon.
- **Bionic**: the local application that serves the worker model on `http://localhost:1234`.
- **`--branch-from`**: starts the run on top of an existing branch instead of on `main`. **Worktree**: a separate checkout of the same repository in its own folder, so a run does not touch the main checkout. **Docker mode**: the worker runs inside a container, and the host does the committing, so the worker itself commits nothing.

## Worker setup

Host: Apple M5 Max, 128 GB, macOS 27.2.1, Docker 29.7.2, Bionic on `http://localhost:1234`. Loaded when checked after the run (and one model in every sampler row): `qwen/qwen3.6-35b-a3b` (context 262,144) and `phonon-40m-multilingual`. Release: `dirtywork==0.14.1` through `pipx run --spec`. Base: stacked on the accepted M1-W5b result with `--branch-from @issue-211-brief-m1-w5b-wires-1210083215-1d16f041`; the run's base commit is `b75ff71`, the PR #234 branch restacked on the PR #233 fix commit `b1e30d6` (a stacked branch is built on top of another pull request's branch; restacking replays its commits onto that branch's newer head). Docker Desktop's virtual machine was set to 4096 MiB of memory and 6 CPUs (`docker info` reports 6 CPUs and 4,106,870,784 bytes of memory), and two unrelated containers were running in it. For the worker container dirtywork asked for its defaults, `--memory 4g --cpus 2`.

| | M1-W5b-fix |
| --- | --- |
| Model | `qwen/qwen3.6-35b-a3b` |
| Image | `dirtywork-worker-pytest:0.14` |
| Sandbox | docker (network none, memory 4g, cpus 2) |
| Reasoning | `--reasoning-effort none --max-tokens 16384` (effort `none` turns off the model's thinking mode; `--max-tokens` caps each reply) |
| Verify | `python3 -m pytest -q -p no:cacheprovider`, `--verify-rounds 2` |
| Limits | `--max-turns 60 --timeout 1800` |
| Run slug | `issue-211-brief-m1-w5b-fix-a-1211145050-b37beaad` |
| Branch | `dirtywork/issue-211-brief-m1-w5b-fix-a-1211145050-b37beaad` |

Brief: M1-W5b-fix in `docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`, 8,646 bytes, 7 edit pairs and 0 new files, launched verbatim (the recorded task is 8,645 bytes: the shell's command substitution drops the brief's final newline). The brief was built from a dry run: the planner first made the change itself on a scratch clone (dry-run commit `daeae8c` on dry-run base `bc1b817`, neither in the repository; the base's tree is identical to the tree of `b75ff71`), the brief was generated from that commit's 7 edit pairs, and a replay confirmed that the brief reproduces the commit byte for byte. Spec: `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`.

Sampler: `tools/soak_sampler.sh`, 5 s interval, `2026-12-11-issue-112-m1-w5b-fix-sampler.csv` (37 rows).

## Memory during the run

| | Lowest (GB) | Highest (GB) |
| --- | ---: | ---: |
| Free | 0.11 | 1.18 |
| Inactive | 42.10 | 43.14 |
| Free + inactive | 42.33 | 43.65 |

On macOS, "free" is memory nothing is using at all, and "inactive" is memory the system keeps as cache and can usually hand back when something needs it. The worker model's weights are loaded on the GPU and counted by macOS as "wired" memory, which this sampler does not record. A low free figure is therefore normal: with 42.33 GB or more of free plus inactive memory in every row on a 128 GB machine, the run was not short of memory.

## Result

Times are UTC. The run started 20:50:50 and ended 20:53:57.

| Run | Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Firewall denials | Files identical to the dry run | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M1-W5b-fix | `1211145050-b37beaad` | completed | 16 | 186.3 | 155,833 | 2,735 | 14.7 | 0 | 0 | 3 of 3 | accept |

The rate divides completion tokens by whole-run wall time and is not decode throughput. Most of the wall time is test runs: the worker's own full-suite run (86.3 s between its call and its result in the transcript) and the verify gate's (84.80 s, as pytest reports it).

Tool calls: 16 (6 `read_file`, 7 `edit_file`, 2 `bash`, 1 `finish`). File-tool calls with an absolute path: 0. `bash` calls that began with `cd /work` (counted because an earlier worker habit of writing absolute `/work` paths was denied by the file firewall, issue #225): 0 of 2 (the two `bash` calls ran pytest in the container workspace without a `cd`). Verify passed on round 1 (in-container: 3221 passed, 29 skipped, 38 deselected in 84.80s (0:01:24)). Timeouts 0, truncations 0.

The run's recorded diff is 3 files changed, 65 insertions(+), 26 deletions(-).

## Test counts

| Where | Passed | Skipped | Deselected | Selected (passed + skipped) |
| --- | ---: | ---: | ---: | ---: |
| In the worker container (verify gate) | 3221 | 29 | 38 | 3250 |
| On the host (macOS, Python 3.12 scratch venv) | 3241 | 9 | 38 | 3250 |
| Expected, container (dry run, same image) | 3221 | 29 | 38 | 3250 |
| Expected, host (dry run) | 3241 | 9 | 38 | 3250 |

"Deselected" means tests the project's pytest configuration leaves out of the default run (38 in both places). Both places select the same 3250 tests; they differ only in which ones skip. The container skips 29: 8 "Windows only" (5 in `tests/test_osfs.py`, 2 in `tests/test_procs.py`, 1 in `tests/test_resume.py`), 20 "case-sensitive volume" (6 in `tests/test_guardrails_paths.py`, 14 in `tests/test_runner.py`; these tests need a case-insensitive disk, which macOS has by default and the Linux container does not) and 1 "docker daemon not available" (`tests/test_runner.py`; there is no Docker inside the worker container). The host skips 9: the same 8 "Windows only" and 1 "filesystem refuses an undecodable filename" (`tests/test_workspace.py`), which runs in the container. So the container skips 21 tests that the Mac runs and the Mac skips 1 that the container runs, which is the whole difference of 20 in the passed counts.

Before the fix the same tree selected 3248 tests (collection only, not a full run); the fix adds 2 tests, both in `tests/test_signals_start.py`. The older M1-W5b ledger (2026-12-10) says 3235 passed and 9 skipped on the host, 3244 in all. Today's starting point is 4 higher: one test, `tests/test_contract.py::test_machine_contract_has_the_issue_211_needles`, joined with the documentation merged in PR #229, and the 3 tests of the M1-W5a-fix run (see its ledger) sit underneath this branch.

## Review

- Byte comparison: 3 of 3 changed files (`dirtywork/__main__.py`, `tests/test_signals.py`, `tests/test_signals_start.py`) are `cmp`-identical to dry-run commit `daeae8c`; the run's whole diff equals the dry-run diff; `git status --porcelain` in the run worktree listed only those three files.
- Host full suite on the run worktree (macOS, Python 3.12 scratch venv): 3241 passed, 9 skipped, 38 deselected in 179.44 s, the dry-run count. A second in-container run after the fact, with skip reasons listed, gave 3221 passed, 29 skipped, 38 deselected in 91.53 s, the same counts as the verify gate.
- `git diff --check`: clean.
- Red check: the new `tests/test_signals.py` and `tests/test_signals_start.py` run against the unfixed code at `b75ff71` gave 2 failed, 38 passed in 7.59 s. The failures are `test_ctrl_c_as_the_watchdog_starts_stops_the_sandbox` and `test_ctrl_c_as_the_watchdog_starts_on_resume_stops_the_sandbox`, so the two new tests do catch the bug.
- Verification before the fix was written (a Claude verification agent on a scratch clone at the PR head of that time, using the test suite's fake Docker harness; the scripts are not in the repository): on the unfixed code a Ctrl-C raised as the watchdog thread started gave, for `run`, exit code 1 and status `interrupted` with the worktree rolled back and the sandbox never stopped; for `resume`, the first sandbox was stopped and the second was not. A SIGTERM in the same place was handled correctly, because the cancel gate holds it there. How wide the window is in time was not measured. The bug was reproduced only with the fake Docker harness, not against a real Docker daemon, so that a container and volume are really left behind follows from the code and was not observed.
- Verdict `accept` recorded with `dirtywork runs verdict`; review time 229 s, measured by the `runs review-start` timer. dirtywork recorded 233.6 s from the run's end to the verdict; the 4.6 s difference is the gap between the run ending (20:53:57 UTC) and `runs review-start` (20:54:02 UTC), before the timer began.
- The worker commits nothing in Docker mode. After the review, Claude (the reviewer) committed the worker's change on the PR #234 branch as `c2b9fe4`.

## What this fix does not cover

This fix closes one window: a Ctrl-C while the sandbox is being started, the watchdog thread included. It does not make Ctrl-C safe everywhere. The review sweep that accompanied the two findings of PR #233 and PR #234 looked for sibling windows and listed 12. Five are already documented in the spec or the contract (open questions 28 and 34, decisions D21 and D51, the contract's known gaps), though two of those texts understate what can be left behind. The other seven entries are unfixed and were not documented before this run:

- A Ctrl-C during the spawn of a child in `run_capped`. The PR #233 fix holds only SIGTERM and SIGHUP; with SIGINT on the fixed code the child was still left running in 123 of 300 trials (measured). That is older than PR #233.
- `export_run` in `dirtywork/sandbox/export.py` leaves the export container (reproduced with the fake Docker harness).
- A Ctrl-C during `finalize` before the export lets the teardown's `volume rm` delete the worker's only copy of its work. This one is data loss. It was reproduced only with the fake Docker harness and has not been independently re-verified.
- The resume stash window and the raw `Popen` children in `_seed_from_worktree` (found by reading only), and a suspended child in `_spawn_windows` on Windows (found by reading only).

All of these are recorded as open question 44 in the spec, with where each is and how it was observed. On 2026-12-11 the owner chose to fix them in a follow-up after M1; no plan exists yet.
