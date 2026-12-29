# Dashboard, the work first, 2026-12-29: run ledger

Fourteen briefs changed the dashboard so that the work comes first: a line that says what waits, a run list by day, a review that follows the reader, and a notice when a run ends. The released dirtywork 0.15.0 ran each brief against this repository with Qwen3.6-35B-A3B as the worker. Every changed file is byte-identical to the planner's tested reference. Two of the fourteen briefs needed a resume with feedback. No code on the branch was written by a Claude implementer.

Design: `docs/superpowers/specs/2026-12-28-dashboard-review-flow-design.md`. Plan and briefs: `docs/superpowers/plans/2026-12-29-dashboard-review-flow.md`. The words used here (brief, edit pair, reference, gate) are explained in `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r-ledger.md`. Times are US Central (CST).

## The reference

A Sonnet subagent for each part built the change on a scratch clone, tests first. Four reviewers then used it in a real browser and read its code, each with a view of their own: the reader's morning, keyboard and colours, notifications and failures, and the code. They reported 21 problems, none of which had to stop the work: 4 that should be fixed and 17 small ones. A second reviewer reproduced every one. What changed because of them:

- A clicked notification could open the run far above the visible part of the page.
- A mouse click on something half under the following review row was lost, because the page moved between press and release.
- A run decided long ago, with a note that was never saved, kept a large box on the screen.
- Nine rules of the design had no test. They have one now, and each test was seen to fail when its rule is broken.
- Notifications that were switched off in one tab went on in another.
- "Pending" under "Review verdict" became "None yet": on a benchmark it sounded like waiting.

The reference was then cut into steps of at most 25 edit pairs, each of which passes all page tests and the dashboard's Python tests by itself.

## The briefs

A script that shares no code with the generator replays each brief, and the result must equal the reference byte for byte.

| Brief | What | Edit pairs | Files | Bytes | sha256 (first 16) |
| --- | --- | ---: | ---: | ---: | --- |
| B1 | the server says what waits for review | 22 | 11 | 24,691 | `6182ba82d3272e0c` |
| B2 | one set of words for how a run ended and what is to do | 17 | 6 | 28,766 | `afe5ee9534c5b408` |
| B3 | a top line says what runs and what waits | 22 | 7 | 34,144 | `7150a50e12215c4b` |
| B4 | the run list is grouped by day and shows how each run ended | 22 | 6 | 45,827 | `4bf569d4bf70881b` |
| B5 | the token totals move to Outcomes | 24 | 9 | 45,763 | `ff4145b39ee2de37` |
| B6 | the review buttons follow the reader while the timer runs | 25 | 9 | 35,705 | `e07e763d64d2103e` |
| B7 | a second Enter after Start Review decides nothing | 15 | 4 | 14,618 | `e2f17313e4924666` |
| B8 | the next run to review is one click away | 23 | 11 | 27,453 | `9717073e879549c1` |
| B9 | all changed files open at once | 13 | 7 | 16,895 | `cda32355ece113a3` |
| B10 | a note that was not saved stays in sight | 21 | 4 | 23,084 | `b9816beb52402cae` |
| B11 | the browser says when a run has ended | 25 | 15 | 41,826 | `f606fbc57357a3bd` |
| B12 | text sizes follow the browser's text size | 5 | 2 | 14,295 | `cc63036ff60bbb64` |
| B13 | narrow windows and large text cut nothing off | 6 | 2 | 28,585 | `be0d26bf49d89e5a` |
| B14 | two small faults from the last check | 4 | 4 | 5,328 | `46fdfdf89e7a4807` |

## The runs

`dirtywork==0.15.0` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 8 CPUs and 16 GB, `--max-turns 60` for B1 to B4 and 100 from B4's resume on, gate `python3 -m pytest -q -p no:cacheprovider -n 8 && node --test tests/dashboard_*.test.cjs`. After each run every changed file was compared with the reference; all are identical in the accepted runs.

| Run | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| B1 | completed | 33 | 66.9 | 730,857 | 7,719 | 115.4 | 0 | 0 | passed, round 1 | accept |
| B2, first attempt | completed | 34 | 85.4 | 1,215,079 | 8,338 | 97.6 | 1 | 0 | passed, round 1 | resumed |
| B2, resumed | completed | 7 | 35.8 | 112,333 | 610 | 17.0 | 0 | 0 | passed, round 1 | accept |
| B3 | completed | 41 | 80.0 | 1,570,424 | 9,347 | 116.8 | 1 | 0 | passed, round 1 | accept |
| B4, first attempt | max_turns | 60 | 53.7 | 1,991,453 | 9,901 | 184.4 | 0 | 1 | not reached | resumed |
| B4, resumed | completed | 12 | 40.9 | 270,626 | 1,454 | 35.6 | 0 | 0 | passed, round 1 | accept |
| B5 | completed | 31 | 76.6 | 895,396 | 13,603 | 177.6 | 0 | 1 | passed, round 1 | accept |
| B6 | completed | 29 | 66.2 | 641,022 | 9,556 | 144.4 | 0 | 0 | passed, round 1 | accept |
| B7 | completed | 17 | 46.5 | 167,593 | 3,384 | 72.8 | 0 | 0 | passed, round 1 | accept |
| B8 | completed | 27 | 66.3 | 448,359 | 7,307 | 110.2 | 0 | 0 | passed, round 1 | accept |
| B9 | completed | 16 | 60.2 | 191,027 | 4,438 | 73.7 | 0 | 0 | passed, round 1 | accept |
| B10 | completed | 24 | 61.8 | 358,713 | 5,486 | 88.8 | 0 | 0 | passed, round 1 | accept |
| B11 | completed | 30 | 82.9 | 644,500 | 11,116 | 134.1 | 0 | 0 | passed, round 1 | accept |
| B12 | completed | 9 | 44.1 | 102,511 | 4,219 | 95.7 | 0 | 0 | passed, round 1 | accept |
| B13 | completed | 33 | 114.5 | 1,440,216 | 20,888 | 182.4 | 1 | 2 | passed, round 1 | accept |
| B14 | completed | 6 | 41.0 | 30,938 | 1,102 | 26.9 | 0 | 0 | passed, round 1 | accept |

Together: 16 runs, 409 turns, 1,022.8 seconds, 10,811,047 prompt and 118,468 completion tokens.

| Run | Slug | Start to end | Commit |
| --- | --- | --- | --- |
| B1 | `dashboard-change-2-brief-b1-1229132608-248a8ab9` | 13:26:08 to 13:27:16 | `b40dd43` |
| B2, first attempt | `dashboard-change-2-brief-b2-1229132723-82476663` | 13:27:22 to 13:28:49 |  |
| B2, resumed | `dashboard-change-2-brief-b2-1229132937-5e8ebdc7` | 13:29:37 to 13:30:14 | `2108c7d` |
| B3 | `dashboard-change-2-brief-b3-1229133021-3a26627a` | 13:30:20 to 13:31:42 | `574ab2c` |
| B4, first attempt | `dashboard-change-2-brief-b4-1229133149-373d086a` | 13:31:48 to 13:32:44 |  |
| B4, resumed | `dashboard-change-2-brief-b4-1229133342-5c8f2a45` | 13:33:42 to 13:34:24 | `b869fa5` |
| B5 | `dashboard-change-2-brief-b5-1229133431-9ae124df` | 13:34:30 to 13:35:48 | `a20b07d` |
| B6 | `dashboard-change-2-brief-b6-1229133555-e162afb3` | 13:35:54 to 13:37:02 | `4cd06a9` |
| B7 | `dashboard-change-2-brief-b7-1229133708-08ca912c` | 13:37:08 to 13:37:56 | `30a62c5` |
| B8 | `dashboard-change-2-brief-b8-1229133803-44e2f5ec` | 13:38:02 to 13:39:10 | `41e9586` |
| B9 | `dashboard-change-2-brief-b9-1229133917-d516df4b` | 13:39:16 to 13:40:18 | `6b96bb4` |
| B10 | `dashboard-change-2-brief-b10-1229134025-2d2d25b5` | 13:40:24 to 13:41:28 | `23cf666` |
| B11 | `dashboard-change-2-brief-b11-1229134134-9149fb44` | 13:41:33 to 13:42:58 | `37abc52` |
| B12 | `dashboard-change-2-brief-b12-1229134305-efd16296` | 13:43:04 to 13:43:50 | `48d5f03` |
| B13 | `dashboard-change-2-brief-b13-1229134356-e7f4837d` | 13:43:56 to 13:45:52 | `b8fa0c9` |
| B14 | `dashboard-change-2-brief-b14-1229135954-6599418e` | 13:59:54 to 14:00:37 | `83248c5` |

- **Why B2 was resumed.** The worker left one comment line in twice. Both suites passed, because no test reads comments; only the comparison with the reference showed it. A script made the feedback from the difference, and the resumed run made the one edit.
- **Why B4 was resumed.** The worker searched and read the file before almost every edit, and used its 60 turns with three edits to go. What it had written was right. From B5 on, the briefs say that a search before an edit is not needed, because `edit_file` refuses a text that it does not find, and the limit was raised to 100 turns. No later brief needed more than 33 turns or a resume.
- **One command instead of hundreds of edits.** Text sizes had to change from px to rem in about 120 places in very long lines. Brief B12 gives the worker one command to run and two more edits to that file by hand. The brief is 14 KB; as edit pairs it was 68 KB.
- **B14 came from the last check** of the finished branch, described below.
- The review timer shows a script that compares every file with the reference, not a reading time.
- Memory during the runs: free memory 0.12 to 6.06 GB, inactive 8.92 to 14.18 GB, 210 samples.

## The finished branch

Same tree as the reference. On the host: 5,218 Python tests passed, 9 skipped, 38 deselected; 192 of 192 page tests passed (118 before the change).

Two reviewers used the finished branch after B13 beside the page from before the change, in headless Chrome.

| Check | Result |
| --- | --- |
| Labels and endings of 74 made-up runs against their records | 74 of 74 right |
| Counts in the top line, the filter and Outcomes, with task types changed in both directions | equal at every step |
| Three reviews in a row, by mouse and by keyboard alone | right each time; a second Enter after Start Review never decided anything |
| Focus stops covered by the following row | 0 of 24 |
| Notifications, with a recorder in place of the browser's | one per run; an ending that changed within five seconds was announced once, with the final ending |
| Colour values of Ion, Orchid and Terminal, light and dark | all 16 variables equal to those before the change |
| Element colours, 14 page states | differences only where the design asks for them |
| Lowest contrast of a status word, selected tab or selected filter | above 4.5 to 1 in all themes |
| Text under 12px | none, at five widths |
| 780 made-up runs, browser work per refresh | 6.6 ms, 43.7 ms before the change |
| 780 made-up runs, a key press in the search field | 2.7 to 5.4 ms, 33 ms before the change |
| 780 made-up runs, server time for the run list | about 3 ms more than before, on about 100 ms |

They found two faults that this change had brought in, both fixed by B14: a long repository name without a hyphen (45 characters in the test) in the top line made a phone-wide page scroll sideways; and the advice about the test notification stayed after another tab had switched notifications off.

Left as they are:

- With a keyboard, every listed run is a stop on the way to the selected run. "Review the newest" and "Next run to review" go around that.
- In windows of about 320px the following review row takes two lines.
- Placeholder text in the search and note fields has a contrast of 4.33 to 1 in light and 3.90 in dark, and the disabled review buttons 2.67 and 3.96, in Ion, Orchid and Terminal. Both were so before, and those colours were not to change.
- When contact is lost while the keyboard is on "Review the newest", the focus goes back to the page, because the button goes away.
- Checked only in headless Chrome. Nobody has tried a screen reader or another browser.
