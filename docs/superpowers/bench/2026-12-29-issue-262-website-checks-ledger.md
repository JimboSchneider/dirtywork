# The website rules as checks (issue #262), 2026-12-29: run ledger

One change: `tools/site_check.py`, a CI job, the workflow `website.yml`, a repaired `gate` job, and three tests that no longer depend on another test.

Plan and brief: `docs/superpowers/plans/2026-12-29-issue-262-website-checks.md`. Issue #262.

`dirtywork==0.15.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs`.

| Run | Pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| I1 | 12 | 7 | 23,338 | `bc02890acdea7f8b` | interrupted | 74 | 358.5 | 1,802,477 | 12,088 | 33.7 | 1 | 0 | failed, round 1 | reject |
| I2 | 16 | 7 | 27,621 | `fd52ee9f18dca4fa` | completed | 19 | 98.0 | 278,963 | 7,306 | 74.6 | 0 | 0 | passed, round 1 | accept |

**I1 was not the worker's mistake.** All its files were identical to the reference. The gate failed on three tests in `tests/test_soak_tools.py` that pass only when another test has loaded their module in the same process, and `pytest -n 6` had spread the tests differently. The worker looked for the cause for about 60 turns. Some of its git commands failed with "loose object is corrupt" (see issue #243), and it tried to delete such an object. The sandbox mounts the repository's objects read-only, so nothing happened to them; `git fsck` on the host was clean. The run was stopped by hand.

After that every test of `main` ran alone in a process of its own. Only these three failed for this reason.

All files of I2 were identical to the tested reference. The wall seconds include the gate. Other test suites were running on the same Mac at the time, so the seconds do not compare well with other ledgers.

`CLAUDE.md` and these records were written by Claude.
