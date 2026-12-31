# A resume that never started leaves the earlier run its work, 2026-12-31: run ledger

Design: `docs/superpowers/specs/2026-12-31-failed-resume-keeps-work-design.md`. Plan and both briefs, word for word: `docs/superpowers/plans/2026-12-31-failed-resume-keeps-work.md`.

`dirtywork==0.16.0` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate: the full Python suite and the dashboard tests, at most 100 turns and 1,800 seconds. The wall seconds include the gate. Times are US Central (CST).

| Run | Pairs | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict | Commit |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| resume | 22 | 28,561 | `2cdf084ae19f94c9` | completed | 24 | 77.9 | 401,739 | 7,371 | 94.6 | 0 | 0 | 5,529 passed, 20 skipped, 44.80 s, round 1 | accept | `a6ca016` |
| list | 9 | 11,693 | `3828b6ac66a23c00` | completed | 11 | 68.6 | 91,947 | 2,389 | 34.8 | 0 | 0 | 5,534 passed, 20 skipped, 44.22 s, round 1 | accept | `7e259ef` |

- Both were right on the first try and byte-identical to a version that was built and tested first. "resume" ran from 10:47:36 to 10:48:56, "list" from 10:49:13 to 10:50:23. The largest new block had 125 lines and came through without a slip.
- The review came before the briefs this time. Two agents had the job to lose work with the first version, and two more repeated what they found. Three of the findings that belong to this change were ways to lose work: one that the first version had added (a resume of a failed resume left the first run without a mark) and two that were there before (a resume without a transcript, and the stash folder). They are fixed, each with a test, and so are the smaller ones. Two older ways to lose work are not part of this change; the design names them.
- The reviewers' 240 combinations of resumes, records, modes and orders of cleaning lost work in 24 groups on `main`, and in none with the final version.
- Each condition was broken once. A test failed for 25 of 26; the last one only saves reading every record, and the result is the same without it. The first round had shown three conditions that no test noticed.
- Tried afterwards in real Docker, with a real worker and a scratch home folder: a finished run, a `resume` whose container Docker refused (`--cpus 9999`), and `runs clean --force` of that resume. 0.16.0 deleted the file and the branch of the finished run. The new version kept both, the finished run still waited for its review, and the next `resume` continued it.
- Free memory 0.23 to 3.04 GB in "resume" and 0.13 to 1.01 GB in "list", inactive 13.38 to 14.82 GB and 13.22 to 14.69 GB. Samplers: `2026-12-31-failed-resume-resume-sampler.csv`, `2026-12-31-failed-resume-list-sampler.csv`.
