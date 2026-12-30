# `dirtywork batch` (issue #110), the dashboard part, 2026-12-30: run ledger

Steps C11 and C12 of `docs/superpowers/plans/2026-12-29-issue-110-batch.md`: the dashboard can show only the runs of one batch. The first part is in `2026-12-30-issue-110-batch-ledger.md`.

`dirtywork==0.15.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs`, at most 100 turns and 1,800 seconds. The wall seconds include the gate. Times are US Central (CST).

| Run | Pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| C11 | 3 | 2 | 5,392 | `be1f4509bb8ab85e` | completed | 11 | 151.4 | 63,632 | 1,679 | 11.1 | 0 | 0 | passed, round 2 | 3.57 | accept |
| C12 | 25 | 6 | 35,386 | `cc548badd1ec42f9` | completed | 32 | 184.0 | 657,617 | 9,765 | 53.1 | 0 | 0 | passed, round 2 | 1.68 | accept |

Together: 43 turns, 335 wall seconds, 721,249 prompt tokens, 11,444 completion tokens.

Every changed file was byte-identical to the planner's tested reference.

**Both needed a second round of the check, and not because of their own work.** The first round failed in `test_two_quick_ctrl_c_leave_no_run_at_work`, a test of the first part that pressed Ctrl-C once too often on a busy machine. The worker ran it again, saw it pass and changed nothing. Step C13 has corrected it since; the first part's ledger explains it.

With C13 and C14 below these two steps, the Mac passes 5,544 Python tests (9 skipped) and 209 page tests. No test reached the real Docker.

## The runs and their commits

- C11: `eleventh-step-towards-dirtywork-batch-1230081433-2ad7d395`, feat(dashboard): the server names a run's batch
- C12: `last-step-towards-dirtywork-batch-1230081711-18a8e1ff`, feat(dashboard): one choice shows only the runs of a batch

The documentation and these records were written by Claude.
