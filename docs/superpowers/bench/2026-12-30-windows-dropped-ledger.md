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
- The Windows job of the last commit before the merge (run 52831797860, commit `7997f95`): all 12 tests of `tests/test_windows_refused.py` passed on a real Windows. Of the others 4,455 passed, 846 failed, 2 had errors, 242 were skipped. That was expected: commands are refused there, and the work that had made the suite readable is taken back.

## Second step: the code that only Windows used goes

Plan and briefs, word for word: `docs/superpowers/plans/2026-12-30-drop-windows-code.md`. Seven briefs ran as one `dirtywork batch` of the same release, `--jobs 4`, each worker with 3 CPUs and 6 GB. "osfs" ran alone afterwards with 6 CPUs and 16 GB, because the others stopped importing from it first.

| Run | Pairs | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| procs | 19 | 18,634 | `e8eb6cc9a2ab6ba2` | completed | 22 | 95.6 | 273,096 | 4,356 | 45.6 | 0 | 0 | 5,520 passed, 25 skipped, 59.51 s, round 1 | accept | `25b7a5f` |
| program | 22 | 18,392 | `3552528edcc48fff` | completed | 27 | 98.5 | 335,766 | 4,311 | 43.8 | 0 | 0 | 5,542 passed, 28 skipped, 58.61 s, round 1 | accept | `9acd2f6` |
| batchtests | 23 | 13,232 | `770b449c91c51c0e` | completed | 25 | 101.4 | 238,757 | 2,896 | 28.6 | 0 | 0 | 5,541 passed, 28 skipped, 58.00 s, round 1 | accept | `c96891e` |
| othertests | 20 | 13,545 | `673f1ca3995f3730` | completed | 22 | 114.8 | 209,501 | 2,829 | 24.6 | 0 | 0 | 5,541 passed, 28 skipped, 58.19 s, round 1 | accept | `65e4b44` |
| signals | 15 | 9,658 | `4646d070b92b1a9f` | completed | 17 | 82.0 | 133,659 | 2,464 | 30.0 | 0 | 0 | 5,540 passed, 28 skipped, 55.22 s, round 1 | accept | `5d8b750` |
| sandbox | 11 | 10,775 | `4b1539ef72212fae` | completed | 13 | 78.9 | 103,854 | 2,175 | 27.6 | 0 | 0 | 5,541 passed, 28 skipped, 56.36 s, round 1 | accept | `ae028b3` |
| job | 2 | 5,906 | `b69509b51e6fe43f` | completed | 8 | 73.3 | 64,634 | 2,168 | 29.6 | 0 | 1 | 5,525 passed, 28 skipped, 55.99 s, round 1 | accept | `751c4f6` |
| osfs (alone, afterwards) | 7 | 13,205 | `22d1f0f779e99da5` | completed | 18 | 66.7 | 254,919 | 4,305 | 64.5 | 0 | 0 | 5,485 passed, 20 skipped, 45.67 s, round 1 | accept | `0099792` |

- The batch took 181 seconds, 14:21:18 to 14:24:19. Its seven runs add up to 645 seconds. "osfs" ran from 14:24:53 to 14:26:01.
- All eight were right on the first try and byte-identical to a version that was built and tested first.
- The one tool error: in "job" the worker mistyped a block of 43 lines, was told that it was not found, read the file and sent it again.
- In "procs", "program" and "osfs", whole blocks of 25 lines and more were deleted by one exact command at the start of the brief, so that the worker did not have to type them again only to remove them. In "job" the command deleted only the two files: the worker had to type the lines of the CI job, and that is the block it mistyped.
- Full suite on macOS with Python 3.12: 5,504 passed, 1 skipped. Dashboard tests: 211 passed.
- Free memory in the batch 0.12 to 1.34 GB (median 0.60), inactive 14.36 to 18.92 GB; in "osfs" 0.12 to 1.15 GB and 14.81 to 15.60 GB. Samplers: `2026-12-30-windows-code-goes-sampler.csv`, `2026-12-30-windows-code-goes-osfs-sampler.csv`.
