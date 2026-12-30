# The leftovers of issue #259, 2026-12-29: run ledger

One brief added `dirtywork runs list --repo` and the reasoning effort in `run.json`. The released dirtywork 0.15.1 ran it in one attempt.

Plan and brief: `docs/superpowers/plans/2026-12-29-issue-259-leftovers.md`. Issue #259.

`dirtywork==0.15.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs`.

| Run | Edit pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| H1 | 17 | 4 | 14,968 | `6af4f9bace1b128e` | completed | 19 | 78.9 | 200,557 | 3,771 | 47.8 | 0 | 0 | passed, round 1 | accept |

The four files were identical to the tested reference. The wall seconds include the gate. Other test suites were running on the same Mac at the time, so the seconds do not compare well with other ledgers.

The skill, the machine contract, `docs/operating.md`, `docs/transcript-schema.md` and these records were written by Claude.
