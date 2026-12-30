# Windows, tier 2 (issue #96), 2026-12-30: run ledger

> **Replaced on 2026-12-30 at 13:54 CST:** direct Windows support is dropped, see
> [the new design](../specs/2026-12-30-windows-dropped-design.md). What this file describes was built and then
> taken back; it stays as the record.

Design: `docs/superpowers/specs/2026-12-30-issue-96-windows-tier2-design.md`. Plan and all 16 briefs, word for word: `docs/superpowers/plans/2026-12-30-issue-96-windows-tier2.md`.

`dirtywork==0.16.0` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox, gate: the full Python suite and the dashboard tests, at most 100 turns and 1,800 seconds. The wall seconds include the gate. Times are US Central (CST).

Every changed file was compared with a version that was built, tested and reviewed first, and was byte-identical to it before the commit. So the review of the content came before the runs. The review time in the run records, about a quarter of a second each in the batch, only covers the commit and the verdict.

## Brief G: shared ground

One run with 6 CPUs and 16 GB, five edits.

| Run | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| G | 15,285 | `eea383e68e3d2b20` | completed | 8 | 60.9 | 74,792 | 3,912 | 64.2 | 0 | 0 | 5,547 passed, 28 skipped, 46.41 s, round 1 | accept | `599c049` |

Free memory 1.64 to 2.92 GB, inactive 27.74 to 28.08 GB. Sampler: `2026-12-30-issue-96-G-sampler.csv`.

## The batch: 14 briefs, four at a time

`dirtywork batch` with `--jobs 4 --cpus 3 --memory 6g`, the first real work given to it since its release. It ran from 13:18:39 to 13:24:39.

| Brief | Name | Edits | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| ---: | --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| 1 | advice | 9 | 16,009 | `70b711ca7370860b` | completed | 12 | 87.5 | 123,030 | 3,842 | 43.9 | 0 | 0 | 5,559 passed, 28 skipped, 61.57 s, round 1 | accept | `d84999a` |
| 2 | cleantext | 8 | 7,810 | `5d84fff0725f7c97` | completed | 10 | 85.0 | 68,635 | 1,924 | 22.6 | 0 | 0 | 5,548 passed, 28 skipped, 63.31 s, round 1 | accept | `a09a652` |
| 3 | runner | 16 | 13,697 | `c52b284a53ca8c34` | completed | 18 | 91.5 | 179,293 | 3,089 | 33.8 | 0 | 0 | 5,547 passed, 28 skipped, 60.57 s, round 1 | accept | `70235ef` |
| 4 | runner2 | 12 | 10,373 | `8fdc2bb2dea4b54d` | completed | 14 | 89.0 | 106,011 | 2,208 | 24.8 | 0 | 0 | 5,547 passed, 28 skipped, 60.12 s, round 1 | accept | `67e9901` |
| 5 | files | 22 | 14,705 | `c06d8639c1c89937` | completed | 32 | 103.6 | 959,054 | 3,872 | 37.4 | 0 | 0 | 5,547 passed, 28 skipped, 59.14 s, round 1 | accept | `a2bbe36` |
| 6 | workspace | 22 | 17,298 | `5c744f5d622e3363` | completed | 45 | 104.8 | 703,073 | 5,224 | 49.8 | 0 | 0 | 5,547 passed, 28 skipped, 57.82 s, round 1 | accept | `ff59e32` |
| 7 | host | 22 | 14,108 | `d1d8aba139c5396a` | completed | 24 | 101.3 | 242,893 | 3,468 | 34.2 | 0 | 0 | 5,547 passed, 28 skipped, 59.36 s, round 1 | accept | `9a706e9` |
| 8 | limits | 8 | 7,141 | `b72a83da62509663` | completed | 10 | 93.1 | 64,289 | 1,590 | 17.1 | 0 | 0 | 5,547 passed, 28 skipped, 59.82 s, round 1 | accept | `7537607` |
| 9 | escapes | 25 | 18,001 | `52d64f88c5318a9f` | completed | 35 | 107.5 | 1,182,789 | 5,036 | 46.8 | 0 | 0 | 5,547 passed, 28 skipped, 59.03 s, round 1 | accept | `5125500` |
| 10 | clean | 4 | 5,329 | `6eb88bb4ad61e79c` | completed | 6 | 79.0 | 31,650 | 1,076 | 13.6 | 0 | 0 | 5,547 passed, 28 skipped, 60.78 s, round 1 | accept | `64e8313` |
| 11 | procs | 6 | 7,039 | `a3dc789dea5ee176` | completed | 8 | 81.9 | 50,167 | 1,521 | 18.6 | 0 | 0 | 5,547 passed, 28 skipped, 60.75 s, round 1 | accept | `00a1fd1` |
| 12 | home | 13 | 9,772 | `5e5e363766ec332b` | completed | 15 | 89.2 | 117,530 | 2,250 | 25.2 | 0 | 0 | 5,547 passed, 28 skipped, 60.22 s, round 1 | accept | `b110e1e` |
| 13 | paths | 17 | 11,787 | `39c3d603ad58385b` | completed | 19 | 85.5 | 180,046 | 2,971 | 34.7 | 0 | 0 | 5,547 passed, 28 skipped, 55.64 s, round 1 | accept | `a94abab` |
| 14 | export | 13 | 11,363 | `76ae024ce1d19d63` | completed | 15 | 77.4 | 136,457 | 2,746 | 35.5 | 0 | 0 | 5,553 passed, 28 skipped, 55.66 s, round 1 | accept | `1578cfd` |

- **Result:** 14 of 14 completed on the first try, without a nudge, a refused call, a tool error or a second round. No start failed. `git repack -q` ran once before the batch (issue #243).
- **Together:** 197 edits, 263 turns, 4,144,917 prompt tokens, 40,817 completion tokens.
- **Time:** the batch took 6 minutes. The wall seconds of its runs add up to 21 minutes 16 seconds, 3.5 times as much. That is not a measured comparison with one run at a time: a single run would have had more of the computer. Brief G's gate took 46 s with 6 CPUs, the gates of the batch took 56 to 63 s with 3.
- **Memory:** free 0.12 to 1.83 GB, median 0.64; inactive 20.33 to 28.07 GB, which macOS gives back when it is needed. One model was loaded. Sampler: `2026-12-30-issue-96-windows-tests-sampler.csv`.
- **Reading files:** three briefs (files, workspace, escapes) made the worker read its file 9 to 20 times, although the brief says not to. They used 69 percent of all prompt tokens. The result was the same.

## Checks after the merge

The 14 results were merged into `issue-96-windows-tier2` at once. They change different files.

- Same content as the combination that was tested before the briefs were written.
- Full suite on macOS with Python 3.12: 5,585 passed, 9 skipped. Dashboard tests: 211 passed.
- No file changed in `dirtywork/firewall/`, `dirtywork/firewall_gate.py`, `dirtywork/sandbox/`, `docker/`, `.github/` or `scripts/`.

## The Windows job

| Commit | Run | Passed | Failed or error | Skipped |
| --- | --- | ---: | ---: | ---: |
| before | 52804673503 | 4,598 | 705 | 243 |
| `599c049`, brief G | 52815048732 | 5,095 | 225 | 243 |
| `cc705a0`, after the batch | 52824048122 | 5,277 | 1 | 316 |

## Brief "briefs": the last red test

`tests/test_briefs.py` had one test about `batch` without the skip mark of its neighbour. One run with 6 CPUs and 16 GB, three edits.

| Run | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| briefs | 3,836 | `3e7429807a307c63` | completed | 6 | 54.3 | 37,493 | 694 | 12.8 | 0 | 0 | 5,566 passed, 28 skipped, 46.64 s, round 1 | accept | `23d788f` |

Free memory 0.17 to 1.44 GB, inactive 19.92 to 20.66 GB. Sampler: `2026-12-30-issue-96-briefs-sampler.csv`. This commit was never pushed on its own, so it has no Windows run. Minutes later direct Windows support was dropped and all of this was taken back.
