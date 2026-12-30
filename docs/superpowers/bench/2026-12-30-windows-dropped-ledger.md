# Direct Windows support is dropped (issue #96), 2026-12-30: run ledger

Design: `docs/superpowers/specs/2026-12-30-windows-dropped-design.md`. Plan and brief, word for word: `docs/superpowers/plans/2026-12-30-windows-refused.md`.

`dirtywork==0.16.0` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate: the full Python suite and the dashboard tests, at most 100 turns and 1,800 seconds. The wall seconds include the gate. Times are US Central (CST).

## First step: every command is refused directly on Windows

| Run | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| refuse | 6,372 | `f20af37ba682a197` | completed | 8 | 55.7 | 46,933 | 1,421 | 25.5 | 0 | 0 | 5,541 passed, 28 skipped, 44.98 s, round 1 | accept | `4bd3783` |
| words | 3,079 | `0a3788cb22b24d1e` | completed | 3 | 57.5 | 12,336 | 382 | 6.6 | 0 | 0 | 5,541 passed, 28 skipped, 49.67 s, round 1 | accept | `4ad9ecb` |

- Three edits and one new file, 13:58:57 to 13:59:54. The result was byte-identical to a version that was built and tested first.
- On that version the ten refusal tests fail with the old `main()` and pass with the new one.
- Full suite on macOS with Python 3.12, with the new docs: 5,560 passed, 9 skipped. Dashboard tests: 211 passed.
- Free memory 0.78 to 1.83 GB, inactive 19.63 to 20.10 GB. Sampler: `2026-12-30-windows-dropped-refuse-sampler.csv`.
- "words" corrects one docstring after the review, 14:06:53 to 14:07:53, also byte-identical. Free memory 1.75 to 2.93 GB, inactive 18.32 to 18.76 GB. Sampler: `2026-12-30-windows-dropped-words-sampler.csv`. Some other tests ran on the Mac at the same time.
