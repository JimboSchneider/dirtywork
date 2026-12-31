# Leftovers on "Needs review" and "Running", 2026-12-31: run ledger

Design: `docs/superpowers/specs/2026-12-31-needs-review-leftovers-design.md`. Plan and both briefs, word for word: `docs/superpowers/plans/2026-12-31-needs-review-leftovers.md`.

`dirtywork==0.16.0` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate: the full Python suite and the dashboard tests, at most 100 turns and 1,800 seconds. The wall seconds include the gate. Times are US Central (CST).

| Run | Pairs | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| leftovers | 25 | 24,202 | `c076d08e7ff2438a` | completed | 28 | 77.1 | 433,764 | 5,863 | 76.0 | 0 | 0 | 5,513 passed, 20 skipped, 46.12 s, round 1 | accept | `5262a24` |
| events | 6 | 7,105 | `cb39174cc798b16a` | completed | 8 | 67.5 | 48,876 | 1,513 | 22.4 | 0 | 0 | 5,513 passed, 20 skipped, 44.70 s, round 1 | accept | `f538693` |

- Both were right on the first try and byte-identical to a version that was built and tested first. "leftovers" ran from 09:14:01 to 09:15:20, "events" from 09:19:42 to 09:20:51.
- The new tests failed on `main` first. Then each condition of the two rules was broken once, 18 in all, and a test failed each time. The first round of this showed one condition that no test noticed (a live process with a reused number, in the rule for later runs in a worktree); it got a test before the brief was written.
- "events" came out of the review of "leftovers": the events that prove that a worker started stood in two places. The review also found one sentence in the guide that promised too much and one in the machine contract that was no longer true.
- Tried on 951 recorded runs, read only: 1 run waits for a review (it holds real work) and none is active. Before, 6 waited and 1 was active. The five that had nothing to review were tried as they were before they were closed.
- The last full run found the new skill text too long for the limit that a test sets. The text got shorter; the limit stayed.
- The page was opened in a browser with those five records: "Nothing to review", "The worker never started.", no timer and no buttons.
- Free memory 0.14 to 0.58 GB in "leftovers" and 0.12 to 2.26 GB in "events", inactive 14.58 to 15.35 GB and 13.24 to 14.25 GB. Other tests ran on the Mac at the same time. Samplers: `2026-12-31-needs-review-leftovers-sampler.csv`, `2026-12-31-needs-review-events-sampler.csv`.
