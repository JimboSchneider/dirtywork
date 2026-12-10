# Issue #112 M1-W5a (issue #211): the cancel gate and the child kill: run ledger

On 2026-12-10 the released dirtywork 0.14.1 ran brief M1-W5a of the issue #112 plan against this repository with Qwen3.6-35B-A3B as the worker. The brief adds `dirtywork/cancel.py` (the gate that holds SIGTERM and SIGHUP during setup and teardown and remembers what it received) and makes `run_capped` in `dirtywork/procs.py` kill its child when a cancel arrives. The run completed on the first attempt in 10 turns and 182.3 s, and every changed file is byte-identical to the dry-run tree. Nothing is committed by the run: the change is uncommitted in the run worktree.

## Worker setup

Host: Apple M5 Max, 128 GB, macOS 27.2.1, Docker 29.7.2, Bionic on `http://localhost:1234`. Loaded throughout: `qwen/qwen3.6-35b-a3b` (context 262,144) and `phonon-40m-multilingual`. Release: `dirtywork==0.14.1` through `pipx run --spec` (PyPI latest, checked before the first run of the day). Base: stacked on the accepted M1-W4 result with `--branch-from @issue-211-brief-m1-w4-run-1210080839-1fdcec2c`.

| | M1-W5a |
| --- | --- |
| Model | `qwen/qwen3.6-35b-a3b` |
| Image | `dirtywork-worker-pytest:0.14` |
| Sandbox | docker |
| Reasoning | `--reasoning-effort none --max-tokens 16384` |
| Verify | `python3 -m pytest -q -p no:cacheprovider`, `--verify-rounds 2` |
| Limits | `--max-turns 60 --timeout 1800` |
| Run slug | `issue-211-brief-m1-w5a-a-1210081447-4bfafd96` |
| Branch | `dirtywork/issue-211-brief-m1-w5a-a-1210081447-4bfafd96` |

Brief: M1-W5a in `docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`, 22,045 bytes, 4 pairs (2 edit pairs and 2 new files), launched verbatim (the recorded task is 22,044 bytes: the shell's command substitution drops the brief's final newline). Spec: `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`.

Sampler: `tools/soak_sampler.sh`, 5 s interval, `2026-12-10-issue-112-m1-w5a-sampler.csv` (36 rows, free memory 0.9 to 2.86 GB).

## Result

Times are UTC. The run started 14:14:47 and ended 14:17:50.

| Run | Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Firewall denials | Files identical to the dry run | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M1-W5a | `1210081447-4bfafd96` | completed | 10 | 182.3 | 132,738 | 5,522 | 30.3 | 0 | 0 | 4 of 4 | accept |

The rate divides completion tokens by whole-run wall time and is not decode throughput. Most of the wall time is two full-suite runs of about 80 s each, the worker's own and the verify gate's.

Tool calls: 12 (2 `list_dir`, 3 `read_file`, 2 `write_file`, 2 `edit_file`, 2 `bash`, 1 `finish`). File-tool calls with an absolute path: 0. `bash` calls that began with `cd /work`: 0. Verify passed on round 1 (in-container: 3147 passed, 29 skipped, 38 deselected in 82.01s (0:01:22)). Timeouts 0, truncations 0.

The run's recorded diff is 4 files changed, 486 insertions(+), 36 deletions(-).

## Review

- Byte comparison: the run's base (the `wip:` commit that `--branch-from` made of the previous accepted worktree) equals dry-run commit `c9f4477` on every file under `dirtywork/` and `tests/`. 4 of 4 changed files are `cmp`-identical to dry-run commit `6b38c25`, and `git status --porcelain` lists no other file.
- Host full suite on the run worktree (Python 3.12 scratch venv): 3167 passed, 9 skipped, 38 deselected, the dry-run count.
- `git diff --check`: clean.
- Mutation spot-check, on a scratch copy of the worktree: with the gate no longer clearing `_last_received` on entry, 1 test fails (`tests/test_cancel.py::test_a_new_gate_forgets_what_an_earlier_gate_received`).
- The new files `dirtywork/cancel.py` and `tests/test_cancel.py` are untracked in the run worktree, as the plan expects after the Docker export, and were compared with `cmp` against the dry-run commit.
- In the container the two touched test files give 42 passed, 2 skipped, the dry-run count.
- Verdict `accept` recorded with `runs verdict` (review timer 180 s).
