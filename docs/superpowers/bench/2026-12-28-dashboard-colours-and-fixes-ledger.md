# Dashboard colours and nine fixes, 2026-12-28: run ledger

Six briefs gave the dashboard's hidden theme one colour per job and removed nine small bugs. The released dirtywork 0.14.1 ran each brief against this repository with Qwen3.6-35B-A3B as the worker. Every changed file is byte-identical to the planner's tested reference. One of the six runs needed a resume with feedback. No code was written by a Claude implementer.

Design: `docs/superpowers/specs/2026-12-28-dashboard-colours-and-fixes-design.md`. Plan and briefs: `docs/superpowers/plans/2026-12-28-dashboard-colours-and-fixes.md`. The words used here (brief, edit pair, reference, gate) are explained in `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r-ledger.md`. Times are US Central (CST).

## How it came about

The owner asked for stronger text colours in the hidden theme and calm ones in the others, and approved the colours from a clickable mockup. A usability review of the dashboard on the same day found the nine bugs. The design was approved before any code was written.

## The reference

A Sonnet subagent built the change on a scratch clone, tests first. Two reviewers used it in a real browser and found 1 problem that had to be fixed, 7 that should be, and 11 small ones. What changed because of them:

- After a decision that was saved although the browser had seen a timeout, the page went on saying "Not confirmed" beside "Review saved".
- A note typed for a run that was judged in another window was gone, while the page said that it was still there. The page now says "This run already has a verdict."
- Selected text was still lost in three lists that were rebuilt on every refresh.
- A run that was still working got the failure colour after a first check round that failed.
- After a reload the restored note was hidden in a closed section.

One more text changed before the briefs were made: "Your note is still here" appears only when a note was typed.

## The briefs

A script that shares no code with the generator replays each brief, and the result must equal the reference byte for byte. Each of the six steps passed both suites on the host by itself.

| Brief | What | Edit pairs | Files | Bytes | sha256 (first 16) |
| --- | --- | ---: | ---: | ---: | --- |
| D1 | messages say what is true, first half | 11 | 8 | 10,641 | `2b18392d30588aa9` |
| D2 | messages say what is true, second half | 12 | 3 | 14,106 | `3486bab43746c97c` |
| D3 | a refresh keeps selected text | 13 | 3 | 12,667 | `3562f892ef53c49e` |
| D4 | a refresh or a reload keeps review notes | 13 | 4 | 15,660 | `0dd316065731d7f2` |
| D5 | what a failed save says | 4 | 2 | 7,026 | `236086ef8d7ebda7` |
| D6 | one colour per job in the hidden theme | 14 | 5 | 18,344 | `cc97872b424f5651` |

## The runs

`dirtywork==0.14.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 8 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 8 && node --test tests/dashboard_*.test.cjs`.

| Run | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Gate | Identical to the reference | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| D1 | completed | 25 | 43.0 | 353,440 | 3,342 | 77.7 | 1 | passed, round 1 | 8 of 8 | accept |
| D2 | completed | 30 | 47.8 | 590,022 | 4,256 | 89.0 | 1 | passed, round 1 | 3 of 3 | accept |
| D3 | completed | 24 | 47.1 | 500,889 | 3,763 | 79.9 | 0 | passed, round 1 | 3 of 3 | accept |
| D4 | completed | 25 | 57.1 | 651,473 | 4,494 | 78.7 | 1 | passed, round 1 | 4 of 4 | accept |
| D5 | completed | 9 | 36.8 | 89,778 | 1,913 | 52.0 | 0 | passed, round 1 | 2 of 2 | accept |
| D6, first attempt | completed | 33 | 56.1 | 658,975 | 6,338 | 113.0 | 0 | passed, round 1 | 4 of 5 | resumed |
| D6, resumed | completed | 6 | 31.5 | 81,000 | 587 | 18.6 | 0 | passed, round 1 | 5 of 5 | accept |

Together: 152 turns, 319.4 seconds, 2,925,577 prompt and 24,693 completion tokens.

| Run | Slug | Start to end | Commit |
| --- | --- | --- | --- |
| D1 | `dashboard-change-1-brief-d1-1228132719-0d243952` | 13:27:18 to 13:28:03 | `f5e0eab` |
| D2 | `dashboard-change-1-brief-d2-1228132809-a88d640f` | 13:28:09 to 13:28:58 | `1ce4964` |
| D3 | `dashboard-change-1-brief-d3-1228132904-f05aed33` | 13:29:04 to 13:29:52 | `298615a` |
| D4 | `dashboard-change-1-brief-d4-1228133018-a7034b55` | 13:30:17 to 13:31:16 | `bca405c` |
| D5 | `dashboard-change-1-brief-d5-1228133122-4265dc23` | 13:31:22 to 13:32:00 | `51ca3a7` |
| D6, first attempt | `dashboard-change-1-brief-d6-1228133206-b8fc99bd` | 13:32:06 to 13:33:03 |  |
| D6, resumed | `dashboard-change-1-brief-d6-1228133330-aa657d06` | 13:33:29 to 13:34:02 | `29603e1` |

- **Why D6 was resumed.** One pair replaced a line that held two CSS rules by a line with only the first. The worker kept the second rule on a line of its own. Both suites passed, because no test reads the stylesheet's rules; only the comparison with the reference showed it. The feedback gave the one edit, and the resumed run made it in 31.5 seconds.
- **A false stop between D3 and D4.** The planner's launch script looked for another active run by process name and matched something else, most likely tests that ran at the same time. It now reads the run records. No run was affected.
- The review timer shows a script that compares every file with the reference, not a reading time.
- Memory during the runs: free memory 1.58 to 10.47 GB, inactive 38.6 to 39.55 GB, 68 samples, one model loaded. Other test suites ran on the machine at the same time.

## The finished branch

Same tree as the reference. On the host: 3,442 Python tests passed, 9 skipped, 38 deselected; 118 of 118 page tests passed (94 before the change).

Two reviewers used the finished branch and its base side by side in headless Chrome, one for the behaviour and one for the colours. Neither found a reason to hold it back.

| Check | Result |
| --- | --- |
| Each of the nine fixes, before and after | The bug shows on the base and is gone on the branch |
| Colours, backgrounds, borders and font sizes of Ion, Orchid and Terminal, light and dark | 180 page states, 53,376 element comparisons, no difference |
| Hidden theme against the approved mockup | 22 states. Differences only in two placeholders (now readable) and one label (now the label colour) |
| Hidden theme, contrast | Lowest enabled text 5.16 to 1. With the theme's dark screen edge on top, one line at the edge of a phone-wide window is 4.03, and help text at the very bottom edge of the window is 3.26 |
| 780 made-up runs | 77.2 ms of browser work per refresh, 76.9 ms on the base |

They also found small problems. All but the first two are on the base as well. They are left for the second dashboard change, which rewrites the same parts:

- In the hidden theme a superseded or in-review run whose check failed has a status badge in the failure colour. This follows the design's rule, that the mark comes from the run's data.
- Help text in the hidden theme is slightly darker than before. It is the approved colour.
- A typed note is still dropped when the run gets its verdict in another window. When both windows accept, the page even says that the decision was saved.
- With an error answer from the dashboard, the status line above the correct message still says "Disconnected".
- A run that cannot be confirmed is still headed "Waiting for review".
- When the answer to Start Review is lost, "Not confirmed" stays although the timer runs.
- In the run list, a selection that ends inside a row loses its last line on a refresh.
- Disabled review buttons in the hidden theme have a contrast of 4.05 to 1, and in phone-wide windows one label is a pixel larger than its neighbours.
