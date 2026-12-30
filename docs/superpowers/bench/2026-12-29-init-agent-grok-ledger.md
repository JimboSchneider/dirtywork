# `dirtywork init --agent grok`, 2026-12-29: run ledger

One brief added Grok Build to the agents that `dirtywork init` knows. The released dirtywork 0.15.1 ran it in one attempt.

Plan and brief: `docs/superpowers/plans/2026-12-29-init-agent-grok.md`. Issue #259.

`dirtywork==0.15.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs`.

| Run | Edit pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| G1 | 7 | 4 | 8,414 | `dd673260eda5429b` | completed | 9 | 45.4 | 62,450 | 1,918 | 42.2 | 0 | 0 | passed, round 1 | accept |

The four files were identical to the tested reference. The wall seconds include the gate. Other test suites were running on the same Mac at the time, so the seconds do not compare well with other ledgers.

The README, `docs/operating.md`, the orchestrator setup page and these records were written afterwards by Claude.
