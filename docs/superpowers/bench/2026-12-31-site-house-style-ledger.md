# One look for the whole website: run ledger

Four briefs, each run once by the released dirtywork 0.16.1 with `qwen/qwen3.6-35b-a3b` on Bionic, in the Docker sandbox (6 CPUs, 16 GB, at most 100 turns, image `dirtywork-worker-pytest-xdist:0.15`). Brief 1 started from `main` at `a5569e1`, brief 2 from brief 1's accepted branch, brief 3 from brief 2's, and brief 4, written after the review of the built pages, from brief 3's accepted work. The gate of each run was the Python suite on 6 workers, the dashboard tests, and the SHA-256 sums of the files of its brief; for brief 3 also that the helper script is gone. The briefs are in `docs/superpowers/plans/2026-12-31-site-house-style.md`, word for word. Times are US Central.

| Brief | Steps | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| 1 | 6 | 3 | 37,674 | `d8c8b813a45ab84b` | completed | 16 | 75.5 | 430,340 | 11,569 | 153.2 | 0 | 0 | 5,548 passed, 20 skipped, 46.36 s, round 1 | 0.13 | accept |
| 2 | 22 | 2 | 27,112 | `9a544582836df63e` | completed | 46 | 85.8 | 1,207,203 | 9,270 | 108.0 | 0 | 1 | 5,551 passed, 20 skipped, 47.03 s, round 1 | 0.12 | accept |
| 3 | 14 | 15 | 26,559 | `f2e946c56ce0b398` | completed | 30 | 74.1 | 631,510 | 6,783 | 91.5 | 0 | 0 | 5,558 passed, 20 skipped, 45.92 s, round 1 | 0.14 | accept |
| 4 | 4 | 2 | 6,854 | `2a39808911432694` | completed | 6 | 54.3 | 38,694 | 1,141 | 21.0 | 0 | 0 | 5,558 passed, 20 skipped, 46.02 s, round 1 | 0.13 | accept |

Together: 46 steps in 18 files, 98 turns, 289.7 seconds, 2,307,747 prompt tokens and 28,763 completion tokens. Every gate passed in its first round, and after each run every file was the reference copy byte for byte. The wall time of a run is mostly its gate: 47 to 48 of 54 to 86 seconds, of which the Python suite takes about 46.

- Brief 1: record `the-website-gets-one-shared-1231181916-3750475a`, 18:19:16 to 18:20:33, 15 samples: free 0.13 to 0.52 GB, inactive 8.84 to 9.56 GB (`2026-12-31-site-house-style-1-sampler.csv`). Tool calls: `write_file`, `read_file` 5 times, `edit_file` 5 times, `bash` 4 times, `finish`. The stylesheet, the site check and its tests. The worker wrote the stylesheet without the newline after its last line; its own check said 449 lines, it added the newline as the brief says, and the sums matched.
- Brief 2: record `the-home-page-of-the-1231182100-7b1df5c3`, 18:21:00 to 18:22:27, 17 samples: free 0.12 to 0.66 GB, inactive 7.16 to 9.14 GB (`2026-12-31-site-house-style-2-sampler.csv`). Tool calls: `edit_file` 23 times, `read_file` 20 times, `bash` twice, `finish`. The home page and three tests. The tool refused one edit, step 2, because the worker's OLD was not in the file; the worker read the lines and sent the step again. It sent the three steps for the test file in the opposite order, 22, 21 and 20, and gave step 20 one more line at the top of OLD and NEW. The two files are the reference's, byte for byte.
- Brief 3: record `the-13-article-pages-of-1231182239-b83b2cf5`, 18:22:38 to 18:23:54, 15 samples: free 0.14 to 1.06 GB, inactive 7.38 to 8.12 GB (`2026-12-31-site-house-style-3-sampler.csv`). Tool calls: `write_file`, `bash` 4 times, `read_file` 12 times, `edit_file` 12 times, `finish`. The 13 articles, the sitemap and the tests. The conversion command ran once and printed `13 articles converted`; the helper script was gone afterwards.
- Brief 4: record `three-small-repairs-to-the-1231185143-07f05ff8`, 18:51:42 to 18:52:38, 11 samples: free 0.13 to 0.43 GB, inactive 8.86 to 9.33 GB (`2026-12-31-site-house-style-4-sampler.csv`). Tool calls: `edit_file` 4 times, `bash`, `finish`. Three of the points to repair and one note from the review of the built pages: two edits in the stylesheet and two in one article. The tool took each edit at the first try.

Review time, from `dirtywork runs review-start` to the recorded verdict: 21.1, 8.6, 18.3 and 31.9 seconds. For the first three runs that is the byte comparison with the reference and the recording of the verdict; for the fourth also the reading of its diff. The reading of the change as a whole was done on the reference before the runs and is not in those numbers.

## Reviewed before the build

Each round was run by Claude agents on the reference copy, served over a local web server and measured in headless Chrome.

| Round | Who | Found | Done |
| --- | --- | --- | --- |
| 1 | four critics: the home page, the long articles, the short articles and the setup guide, the site as a whole | 44 findings: 2 must-fix, 16 should-fix, 26 polish. Both must-fix were on phones: long commands broke paragraphs, and a comment stood above the wrong command | 20 changes; 8 points declined, each with its reason |
| 2 | the same four views, new critics | 21 findings: 8 should-fix, 13 polish | 15 changes; 3 points declined |
| Final check | three critics of the look, two reviewers of the code, three readers of the briefs | every one of the eight said ready. The critics had 8 findings: one should-fix that the pages had before this change (a command copied together with its comment fails in zsh) and seven notes. The code reviewers had 12, four of them should-fix. The readers of the briefs found one wrong count, one pair of sentences that contradicted each other, and smaller unclear places | the four should-fix of the code reviewers and six smaller points were changed, the briefs were reworded, and the reference was measured again in Chrome |

The four should-fix of the final check: three tests passed on a damaged page (a card without its class, a class that only a comment of the stylesheet named, a table whose labels could not show), and a run record inside a section would have stood at the edge of the grid. The tests now fail on each of those damaged pages.

Most of what was declined or left is in the spec: under "Known, and left", under "Not in this change" (the zsh point among them), in the table of the owner's questions, and at the end of "Tests".

## After the build

After brief 3 the built branch was served over a local web server and checked in Chrome; the two tables are in the spec under "Checked in a browser". On the host the Python suite passed with Docker blocked (5,577 passed, 1 skipped), and the 219 dashboard tests passed.

Six Claude agents then checked the built branch and the texts about it.

| Who | Found | Done |
| --- | --- | --- |
| two critics of the built pages, one for the home page and the setup guide, one for the articles | 20 points: 4 to repair and 16 notes. None was a must-fix | three of the four and one note went to the worker as brief 4. The fourth is the owner's question 1 in the spec. The other notes are in the spec or led to corrections of `design/BRAND.md` (PR #296) |
| three fact-checkers, one each for the spec, for the plan with this ledger, and for the pull request text | 39 statements that were wrong, incomplete or unclear: 20 in the spec, 6 in the plan and this ledger, 13 in the pull request text. One was a must-fix: the pull request text said that a long command used to push a page sideways. In fact it ran on out of sight inside its box, and only a long path on the setup guide pushed a page | the texts were corrected |
| one scan of the texts and the diff for private details | nothing private. Three unclear places in the texts | corrected |

After brief 4 the sideways sweep was run again in Chrome (532 loads, none scrolls), the four repairs were measured on the built branch, and the suite was run again on the host: 5,577 passed and 1 skipped in 74 seconds, and the 219 dashboard tests passed. A first run of the suite, made while that sweep kept six Chromes busy, took 202 seconds and had one failure: `tests/test_batch_stop.py::test_one_signal_stops_the_runs_and_still_reports[SIGHUP]`, where the `dirtywork batch` process had not ended 60 seconds after the signal. That test has nothing to do with the website. It passed in the second run; the likely cause is the load, but that was not looked into.

A last check by five Claude agents followed: two fact-checkers of these texts, a critic of the four repairs, a fact-checker of `design/BRAND.md` and a scan for private details. The critic compared the place, the size and the style of every element of all 14 pages before and after brief 4, at nine widths in dark and in light, and found no difference but the four that were meant. The scan found nothing private. The fact-checkers found 21 more statements in the spec, the plan, this ledger and the pull request text that were wrong or inexact. One was a must-fix: the plan called its list of sums the state after brief 3, and it is the state after brief 4. They are corrected, and no agent checked those last corrections again.

## After the merge

The change was merged on 2026-12-31 as PR #295, a few minutes after `design/BRAND.md` and `design/DESIGN.md` came to `main` with PR #296. The Pages build and the `Website` workflow passed on the merge commit. Fetched from dirtywork.run right after: the 14 pages, the stylesheet and the seven pictures and icons that the pages use answer 200 and equal `main` byte for byte. A Claude agent then looked at the live site in headless Chrome, at 1440 by 900 and 390 by 844, in dark and in light (eight of the 14 pages, two of them in part): the stylesheet is applied on every page it looked at, the pictures and the two diagrams load, and the `http` and `www` addresses lead to the right page. It found nothing that the deploy broke. Two older slips in the words of "Every Failure Was the Harness" came up along the way and are left for the owner: a link whose text names one project and whose address is another, and the closing note's "linked above". It also noted that an address that does not exist shows GitHub's own error page, without the site's look.
