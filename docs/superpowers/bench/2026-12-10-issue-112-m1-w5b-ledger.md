# Issue #112 M1-W5b (issue #211): signal wiring by launch phase and one tolerant stderr: run ledger

On 2026-12-10 the released dirtywork 0.14.1 ran brief M1-W5b of the issue #112 plan against this repository with Qwen3.6-35B-A3B as the worker. The brief wires the cancel gate into `dirtywork/__main__.py` by launch phase (SIGTERM and SIGHUP cancel a run; a signal during setup or teardown is held) and installs one tolerant stderr for `run` and `resume` (spec D55, ruled 2026-12-10 on question 39). It is the brief regenerated on 2026-12-10 and merged in PR #228. The run completed on the first attempt in 47 turns and 282.6 s, and every changed file is byte-identical to the dry-run tree. Nothing is committed by the run: the change is uncommitted in the run worktree.

## Worker setup

Host: Apple M5 Max, 128 GB, macOS 27.2.1, Docker 29.7.2, Bionic on `http://localhost:1234`. Loaded throughout: `qwen/qwen3.6-35b-a3b` (context 262,144) and `phonon-40m-multilingual`. Release: `dirtywork==0.14.1` through `pipx run --spec` (PyPI latest, checked before the first run of the day). Base: stacked on the accepted M1-W5a result with `--branch-from @issue-211-brief-m1-w5a-a-1210081447-4bfafd96`; `main` was `d8b96c7` at launch.

| | M1-W5b |
| --- | --- |
| Model | `qwen/qwen3.6-35b-a3b` |
| Image | `dirtywork-worker-pytest:0.14` |
| Sandbox | docker |
| Reasoning | `--reasoning-effort none --max-tokens 16384` |
| Verify | `python3 -m pytest -q -p no:cacheprovider`, `--verify-rounds 2` |
| Limits | `--max-turns 60 --timeout 1800` |
| Run slug | `issue-211-brief-m1-w5b-wires-1210083215-1d16f041` |
| Branch | `dirtywork/issue-211-brief-m1-w5b-wires-1210083215-1d16f041` |

Brief: M1-W5b in `docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`, 67,334 bytes, 20 pairs (16 edit pairs and 4 new files), launched verbatim (the recorded task is 67,333 bytes: the shell's command substitution drops the brief's final newline). Spec: `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`.

Sampler: `tools/soak_sampler.sh`, 5 s interval, `2026-12-10-issue-112-m1-w5b-sampler.csv` (55 rows, free memory 0.17 to 2.19 GB).

## Result

Times are UTC. The run started 14:32:15 and ended 14:36:58.

| Run | Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Firewall denials | Files identical to the dry run | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M1-W5b | `1210083215-1d16f041` | completed | 47 | 282.6 | 2,486,353 | 23,574 | 83.4 | 1 | 1 | 5 of 5 | accept |

The rate divides completion tokens by whole-run wall time and is not decode throughput. Most of the wall time is two full-suite runs of about 80 s each, the worker's own and the verify gate's.

Tool calls: 47 (4 `list_dir`, 14 `read_file`, 17 `edit_file`, 4 `write_file`, 5 `bash`, 2 `grep`, 1 `finish`). File-tool calls with an absolute path: 1. `bash` calls that began with `cd /work`: 0. Verify passed on round 1 (in-container: 3215 passed, 29 skipped, 38 deselected in 83.70s (0:01:23)). Timeouts 0, truncations 0.

The run's recorded diff is 5 files changed, 1194 insertions(+), 21 deletions(-).

## Review

- Byte comparison: the run's base (the `wip:` commit that `--branch-from` made of the previous accepted worktree) equals dry-run commit `6b38c25` on every file under `dirtywork/` and `tests/`. 5 of 5 changed files are `cmp`-identical to dry-run commit `51d586a`, and `git status --porcelain` lists no other file.
- Host full suite on the run worktree (Python 3.12 scratch venv): 3235 passed, 9 skipped, 38 deselected, the dry-run count.
- `git diff --check`: clean.
- Mutation spot-check, on a scratch copy of the worktree: with `cancel.hold()` removed after `runner.run` returns, 2 tests fail (`test_signal_after_the_run_ended_keeps_its_real_result` and `test_ctrl_c_after_the_runner_returned_keeps_the_result_and_exports_once` in `tests/test_signals_loop.py`).
- The four new test files (`tests/test_signals.py`, `tests/test_signals_loop.py`, `tests/test_signals_start.py`, `tests/test_signals_stderr.py`) are untracked in the run worktree, as the plan expects after the Docker export, and were compared with `cmp` against the dry-run commit.
- Real-Docker SIGHUP check on the result, before the verdict: a scratch clone at the run's base commit with the five result files copied in and committed (its `dirtywork/` and `tests/` tree hashes equal those of dry-run commit `51d586a`), `sighup_check.py` with the default two repeats, Docker 29.7.2, image `dirtywork-worker-pytest:0.14`, a stub model, 14:40:18 to 14:41:19 UTC, exit status 0. Cases A, B, C, D, E, F and X all pass. In X (a hang-up reaching the whole process group in the runner loop) all 6 runs end `interrupted` with export `ok`, and the two runs after a worker write have `?? made.txt` in the host worktree. Nothing of the check is left in Docker (16 containers and 103 volumes that are not ours, before and after). The process exit status is 120 in E and X while the result file says `exit_code` 1 (spec question 35, open).
- The extras of the 2026-12-09 check (stale temp file, interactive zsh, hang-up during sandbox start) were not re-run on the result.
- Verdict `accept` recorded with `runs verdict` (review timer 303 s).

## Notes

- This is the largest brief the worker has reproduced byte for byte: 67,334 bytes, about 2.5 times the previous largest (26,726 bytes, issue #139 W1).
- After applying the 20 pairs the worker's first run of the four signal test files failed: one edit had left the old `return _with_result_file(args)` line in `main()` in front of the new block. The worker found it from the failing tests and removed it in one more `edit_file` call (17 `edit_file` calls for 16 edit pairs); the four files then gave 68 passed.
- The one firewall denial is `path_outside_workspace` on the first call, `list_dir /work`, although the brief carries the relative-path line. Every later file-tool path was relative. 0.14.1 does not carry the issue #225 prompt rule.
- The one nudge is `no_change` at turn 10, during the worker's reading before its first edit.
