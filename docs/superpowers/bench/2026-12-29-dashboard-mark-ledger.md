# The mark in the dashboard, 2026-12-29: run ledger

One brief gave the dashboard a tab icon and put the same mark in its header. The released dirtywork 0.15.1 ran it in one attempt.

Design: `docs/superpowers/specs/2026-12-29-dirtywork-mark-design.md`. Plan and brief: `docs/superpowers/plans/2026-12-29-dirtywork-mark.md`.

`dirtywork==0.15.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 8 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 8 && node --test tests/dashboard_*.test.cjs`.

| Run | Edit pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| K1 | 10 | 9 | 5,905 | `f95121a30f7829ba` | completed | 15 | 52.2 | 110,984 | 2,325 | 44.5 | 0 | 0 | passed, round 1 | accept |

The nine files were identical to the tested reference. The wall seconds include the gate.

The icon link on the website's 13 pages and these records were written afterwards by Claude.
