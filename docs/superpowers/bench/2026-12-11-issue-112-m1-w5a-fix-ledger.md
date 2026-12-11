# Issue #112 M1-W5a-fix (issue #211): hold the cancel gate across the spawn: run ledger

On 2026-12-11 the released dirtywork 0.14.1 ran brief M1-W5a-fix of the issue #112 plan against this repository with Qwen3.6-35B-A3B as the worker. This is a review fix for PR #233. An external review found (priority P2) that cancelling a run could leave a child process running: in `run_capped` (`dirtywork/procs.py`) the cleanup that kills the child started only after `_spawn()` had returned, so a cancel signal (SIGTERM or SIGHUP) that arrived while `subprocess.Popen` was still starting the child escaped, and the child kept running. The fix makes `cancel.hold()` report whether the gate was open, and makes `run_capped` hold the cancel gate across the spawn and release it inside the `try` that kills the child tree. The run completed on the first attempt in 12 turns and 182.1 s, and every changed file is byte-identical to the dry-run commit. The run itself commits nothing: the change is uncommitted in the run worktree.

## How to read this ledger

- **Brief**: the written task given to the worker model. Here it is the plan's brief M1-W5a-fix, launched word for word.
- **Dry run**: before the worker runs, the planner (here Claude, the model that also reviews the result) makes the same change itself on a scratch clone. The brief is generated from that commit's edit pairs (an edit pair is "replace this exact text with that exact text"), and replaying it must reproduce the commit exactly. The dry run is the answer key.
- **Byte-identical**: two files have exactly the same bytes, checked with `cmp`. It is the strictest way to say the worker's result equals the dry run.
- **Verify gate**: after the worker says it is done, dirtywork itself runs the test command (`python3 -m pytest -q -p no:cacheprovider`) inside the worker's container. The run only counts as passed if that exits 0.
- **Red check**: run the new tests against the old, unfixed code. They must fail there. If they pass on the bug, they do not guard against it.
- **Nudge**: a message dirtywork sends when the worker stalls or answers without using a tool. 0 means the worker never needed one.
- **Firewall denial**: dirtywork refused a tool call from the worker, for example a path outside its workspace. 0 means none were refused.
- **Selected tests**: passed plus skipped. It is the number of tests pytest chose to run, whether or not they were skipped.

Other words used below:

- **Child process**: a program that `run_capped` starts and then waits for. Cancelling a run must also stop it.
- **Cancel gate**: a switch in `dirtywork/cancel.py` that makes a cancel signal wait until it is safe to act on. "Hold" closes the switch, so a signal is remembered and not acted on; "release" opens it again and a remembered signal is then acted on.
- **P2**: the review's priority label for a real bug that should be fixed but is not an emergency.
- **Bionic**: the local application that serves the worker model on `http://localhost:1234`.
- **`--branch-from`**: starts the run on top of an existing branch instead of on `main`. **Worktree**: a separate checkout of the same repository in its own folder, so a run does not touch the main checkout. **Docker mode**: the worker runs inside a container, and the host does the committing, so the worker itself commits nothing.

## Worker setup

Host: Apple M5 Max, 128 GB, macOS 27.2.1, Docker 29.7.2, Bionic on `http://localhost:1234`. Loaded throughout: `qwen/qwen3.6-35b-a3b` (context 262,144) and `phonon-40m-multilingual`. Release: `dirtywork==0.14.1` through `pipx run --spec`. Base: stacked on the accepted M1-W5a result with `--branch-from @issue-211-brief-m1-w5a-a-1210081447-4bfafd96`; the run's base commit is `ce2535a`, the head of PR #233 before the fix. Docker Desktop's virtual machine was set to 4096 MiB of memory and 6 CPUs (`docker info` reports 6 CPUs and 4,106,870,784 bytes of memory), and two unrelated containers were running in it. For the worker container dirtywork asked for its defaults, `--memory 4g --cpus 2`.

| | M1-W5a-fix |
| --- | --- |
| Model | `qwen/qwen3.6-35b-a3b` |
| Image | `dirtywork-worker-pytest:0.14` |
| Sandbox | docker (network none, memory 4g, cpus 2) |
| Reasoning | `--reasoning-effort none --max-tokens 16384` |
| Verify | `python3 -m pytest -q -p no:cacheprovider`, `--verify-rounds 2` |
| Limits | `--max-turns 60 --timeout 1800` |
| Run slug | `issue-211-brief-m1-w5a-fix-a-1211144156-1b8a9ff1` |
| Branch | `dirtywork/issue-211-brief-m1-w5a-fix-a-1211144156-1b8a9ff1` |

Brief: M1-W5a-fix in `docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`, 7,150 bytes, 5 edit pairs and 0 new files, launched verbatim (the recorded task is 7,149 bytes: the shell's command substitution drops the brief's final newline). The brief was built from a dry run: the planner first made the change itself on a scratch clone (dry-run commit `fb848b5`, not in the repository), the brief was generated from that commit's 5 edit pairs, and a replay confirmed that the brief reproduces the commit byte for byte. Spec: `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`.

Sampler: `tools/soak_sampler.sh`, 5 s interval, `2026-12-11-issue-112-m1-w5a-fix-sampler.csv` (36 rows).

## Memory during the run

| | Lowest (GB) | Highest (GB) |
| --- | ---: | ---: |
| Free | 0.09 | 0.82 |
| Inactive | 43.31 | 44.20 |
| Free + inactive | 43.64 | 44.61 |

On macOS, "free" is memory nothing is using at all, and "inactive" is memory the system keeps as cache and can usually hand back when something needs it. The worker model's weights are loaded on the GPU and counted by macOS as "wired" memory, which this sampler does not record. A low free figure is therefore normal: with 43.64 GB or more of free plus inactive memory in every row on a 128 GB machine, the run was not short of memory.

## Result

Times are UTC. The run started 20:41:57 and ended 20:44:59.

| Run | Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Firewall denials | Files identical to the dry run | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M1-W5a-fix | `1211144156-1b8a9ff1` | completed | 12 | 182.1 | 194,138 | 2,495 | 13.7 | 0 | 0 | 3 of 3 | accept |

The rate divides completion tokens by whole-run wall time and is not decode throughput. Most of the wall time is test runs: the worker's own full-suite run (about 85 s between its call and its result in the transcript; the output was cut short, so no duration was printed) and the verify gate's (82.69 s).

Tool calls: 15 (6 `read_file`, 1 `grep`, 5 `edit_file`, 2 `bash`, 1 `finish`). File-tool calls with an absolute path: 0. `bash` calls that began with `cd /work`: 2 of 2 (both ran inside the container workspace). Verify passed on round 1 (in-container: 3151 passed, 29 skipped, 38 deselected in 82.69s (0:01:22)). Timeouts 0, truncations 0.

The run's recorded diff is 3 files changed, 96 insertions(+), 6 deletions(-).

## Test counts

| Where | Passed | Skipped | Deselected | Selected (passed + skipped) |
| --- | ---: | ---: | ---: | ---: |
| In the worker container (verify gate) | 3151 | 29 | 38 | 3180 |
| On the host (macOS, Python 3.12 scratch venv) | 3171 | 9 | 38 | 3180 |
| Expected, container (dry run, same image) | 3151 | 29 | 38 | 3180 |
| Expected, host (dry run) | 3171 | 9 | 38 | 3180 |

Both places select the same 3180 tests; they differ only in which ones skip. The container skips 29: 8 "Windows only" (5 in `tests/test_osfs.py`, 2 in `tests/test_procs.py`, 1 in `tests/test_resume.py`), 20 "case-sensitive volume" (6 in `tests/test_guardrails_paths.py`, 14 in `tests/test_runner.py`; these tests need a case-insensitive disk, which macOS has by default and the Linux container does not) and 1 "docker daemon not available" (`tests/test_runner.py`; there is no Docker inside the worker container). The host skips 9: the same 8 "Windows only" and 1 "filesystem refuses an undecodable filename" (`tests/test_workspace.py`), which runs in the container. So the container skips 21 tests that the Mac runs and the Mac skips 1 that the container runs, which is the whole difference of 20 in the passed counts.

Before the fix the same tree selected 3177 tests (collection only, not a full run); the fix adds 3 tests, all in `tests/test_procs.py`. The older M1-W5a ledger (2026-12-10) says 3167 passed and 9 skipped on the host, 3176 in all: one test, `tests/test_contract.py::test_machine_contract_has_the_issue_211_needles`, joined the branch afterwards with the documentation that merged in PR #229, which is why this run starts from 3177 and not 3176.

## Review

- Byte comparison: 3 of 3 changed files (`dirtywork/cancel.py`, `dirtywork/procs.py`, `tests/test_procs.py`) are `cmp`-identical to dry-run commit `fb848b5`; the run's whole diff equals the dry-run diff; `git status --porcelain` in the run worktree listed only those three files.
- Host full suite on the run worktree: 3171 passed, 9 skipped, 38 deselected in 165.75 s, the dry-run count. A second in-container run after the fact, with skip reasons listed, gave 3151 passed, 29 skipped, 38 deselected in 87.73 s, the same counts as the verify gate.
- `git diff --check`: clean.
- Red check: the new `tests/test_procs.py` run against the unfixed code at `ce2535a` gave 2 failed, 26 passed, 2 skipped in 11.29 s. The failures are `test_a_cancel_during_the_spawn_handoff_still_kills_the_child` and `test_a_cancel_right_after_popen_returns_still_kills_the_child`, so those two tests do catch the bug. The third new test, `test_run_capped_leaves_the_gate_as_it_found_it`, passes on the unfixed code too: it guards the gate's state, not the bug.
- Verification before the fix was written (a Claude verification agent on a scratch clone at the PR head of that time; the scripts are not in the repository): with a real SIGTERM sent during the spawn, the child outlived the cancel in 181 of 300 trials on the unfixed code and in 0 of 300 with the fix. `subprocess.Popen` took about 1.1 to 1.8 ms in those trials.
- Verdict `accept` recorded with `dirtywork runs verdict`. The review time of 300 s is an estimate entered by hand: the `runs review-start` timer was not running because the first call to it did not execute (a shell quoting slip). dirtywork recorded 316 s from the run's end to the verdict.
- The worker commits nothing in Docker mode. After the review, Claude (the reviewer) committed the worker's change on the PR #233 branch as `b1e30d6`.

## What this fix does not cover

A Ctrl-C (SIGINT) does not go through the cancel gate. In the same sweep with SIGINT on the fixed code the child was still left running in 123 of 300 trials. That behaviour is older than PR #233 and this run does not change it. It will be recorded as an open question in the spec with the documentation for PR #234.
