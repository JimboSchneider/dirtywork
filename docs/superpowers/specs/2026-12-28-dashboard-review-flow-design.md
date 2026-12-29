# Dashboard: the work first, a faster review, and notifications

Date: 2026-12-28. Status: approved by the owner on 2026-12-28; the rule for benchmarks and demos (section 3) added at the owner's word on 2026-12-29. Second of two dashboard changes; it builds on
`2026-12-28-dashboard-colours-and-fixes-design.md`.

## Why

The owner had about 780 recorded runs, 440 of them waiting for review. (On 2026-12-29 the old ones were closed with the verdict `cleanup`: 301 of the 440 were benchmarks, tests and trials.) Today the page opens with lifetime totals, the list shows no dates, and after each
decision the next run has to be found by hand. The owner tried a clickable mockup of this design on 2026-12-28 and liked it. A real notification was seen, and
clicking it opened the run, in Chrome on macOS. The mockup is the reference for placement and look; this document wins on words and behaviour. It differs from the mockup in these points: "Check failed",
"review time" instead of "saved", "Ended:" in the tab title, "waiting for review" in the top line, the test button, the stamp in the hidden theme, the ending of an export that failed, and the second look before a notification.

## Goals

- Find last night's runs at a glance, and go from one review to the next without searching.
- Know that a run has ended without looking at the page.
- "Waiting for review" means work that needs the reader. Benchmarks and demos do not.
- Read everything without effort: no text under 12px.

## Not in this change

- Ion, Orchid and Terminal keep their colour values. The hidden theme stays hidden: no public text says what it is or how to open it.
- No server push, no native notification program, no new review actions, no bulk accept.
- No page text says more than the page knows. A finished worker is not "done" or "accepted"; a quiet one is not "stuck".

## Approaches

- **A. In the page, with the polling it has (chosen).** The run list already carries everything this needs. Small, no new moving parts.
- B. The server pushes events. Faster by seconds, but it needs a long-lived connection, reconnect rules and tests for both, for a page with one reader.
- C. dirtywork itself sends a macOS notification. It works with the page closed, but only on macOS, and it needs its own switch and settings. It can follow later.

## What changes

### 1. The top line
One sentence and one button: "Nothing is running. 4 runs are waiting for review." [Review the newest]. With none waiting: "No run is waiting for review."
- With a repository chosen it names it and counts only its runs. "Review the newest" follows the repository and ignores the filter and the search.
- A run that cannot be confirmed is neither running nor finished: "1 run may still be working."
- While the connection is lost, only the notice shows.

### 2. The run list
Each row: task title; when and how long ("Today 9:14 AM · 2m 18s"); review state and ending; model and repository. Slug and branch are in the hover text. Day headings: Today, Yesterday, Earlier, Date not recorded. All of
Today and Yesterday is listed, then "Show more runs". Search also finds the words on the page.

The review state is a bordered label: Needs review, In review, Accepted, Rejected, and in muted colour Cleanup and Superseded (a later run continued it; its slug is in the hover text). A verdict wins over Superseded. A run that is running or not confirmed has no
review label. The ending is plain text, with the stored code in the hover text:

| Stored | Words | Colour |
| --- | --- | --- |
| running, confirmed | Running | accent |
| running, not confirmed | Running, not confirmed | warning |
| running, process gone | Interrupted | warning |
| `completed` | Worker finished | muted |
| `verify_failed` | Check failed | danger |
| `export_failed` | Changes could not be exported | danger |
| `max_turns` | Stopped at the turn limit | warning |
| `timeout` | Timed out | warning |
| `budget_exceeded` | Stopped at the disk or file limit | warning |
| `context_exhausted` | Ran out of context | warning |
| `stalled` / `stuck` | Stopped without progress / Stopped on repeated steps | warning |
| `unchanged` | Ended with no changes | warning |
| `interrupted` | Interrupted | warning |
| `model_error` / `sandbox_error` | Model or program error / Sandbox error | danger |
| missing | Ending not recorded | warning |
| a code the page does not know | Other ending | warning |

"Check failed", not "Tests failed" as in the mockup: the check can be any command. `model_error` also covers unexpected errors of dirtywork itself. Known limit: a run that crashed and was exported later is stored as `completed`, so it reads "Worker finished".

### 3. Benchmarks and demos do not wait for review
A benchmark passes or fails by its own acceptance check, so nobody reviews it, but today each one counts as waiting. One day of benchmarks added 189 to the list.
- **The rule:** an ended run waits for review when it has no verdict, no later run continued it, and its task type is not "Demos & benchmarks". The task type is the one the dashboard already shows, saved by hand or suggested. Choosing another type for a run puts it on the list; choosing "Demos & benchmarks" takes it off.
- **One place:** the server decides it in one function and sends it with each run (`needs_review`). `awaiting_review`, the "Needs review" label, the review filter, "Review the newest" and "Next run to review" all use that answer. `review_eligible` stays as it is: it says whether a verdict can be recorded.
- **Their own number:** Outcomes says "N benchmarks and demos without a verdict (not counted as waiting)". The top line does not mention them.
- **In the list** such a run has the muted label "Benchmark or demo" in place of "Needs review". Once a review was started or a verdict given, the usual labels apply. All runs still shows it.
- **A verdict stays possible:** the review box works as for any run. `bench summarize` reads verdicts as before.
- **Notifications:** its title is "Worker finished", not "Ready for review".
- Acceptance rate, totals and `runs list` do not change. Nothing is written to a run record.
- Known limit: a trial run started by hand in a temporary folder is not recognised as a benchmark. It stays on the list until its type is set or it gets a verdict.

### 4. The run
- The lifetime token panel moves to Outcomes, wording unchanged.
- Worker time, turns and verdict move from the three big cards into the strip inside the run, one row in wide windows.
- "Started Dec 28, 9:14 AM" under the title, in the browser's local time.
- In the hidden theme an accepted run always has the stamp "[ MISSION COMPLETE ]". Without that verdict, `completed` gets "[ WORKER FINISHED ]"; "[ VERIFICATION FAILED ]", "[ SIGNAL LOST ]" and the other stamps stay as they are.

### 5. The review
- Before the timer starts, the box stays where it is in the page. While it runs, one row follows down the page: timer, Accept, Reject, Add note. It does not follow in windows 520px high or less.
- After a decision the row keeps following, now with "Accepted · review time 4m 12s" and [Next run to review], until another run is opened. A run that was decided earlier shows its result in place.
- The next run is the next older one waiting in the current filter and search, then the newest one waiting. If none is left there, the button says "Next run outside this filter". It stays within the chosen repository. If none is left: "Nothing left to review.", or "Nothing left to review in this repository."
- Opening a run this way puts its title at the top of the window and the focus on Start Review. It never starts the timer, and the page never moves on by itself. If the run's timer is already running, the focus goes to the timer.
- "Open all files" opens every changed file. An open file uses its full height.

Left over from the check of the first change, and fixed here because the same code changes:
- A typed note is dropped only when it was saved. If the run got its verdict elsewhere, the page says "This run already has a verdict. Your note was not saved." and keeps the note in sight.
- After an error answer the status line does not say "Disconnected". A run that cannot be confirmed is headed "Not ready to review yet". "Not confirmed" goes away once the timer runs. A refresh of the run list keeps a selection that ends in it.

### 6. Keyboard and screen readers
After Start Review the focus goes to the timer, never to Accept, so a second Enter decides nothing. After a decision it goes to the next-run button or, with none left, to the result line. After "Open all files" it goes to the first file row. The result is announced in a
polite live region; the timer is not. The following box never covers the focused control.

### 7. Knowing that a run has ended
- **Tab title:** "1 running · dirtywork"; after an ending, while the reader is away, "Ended: <task title>" until the page has the focus again.
- **Away** means that the tab is hidden or the window does not have the focus. A dashboard on a second screen is not being read.
- **Checking while hidden:** about every 30 seconds, only if a run was active when the page was hidden, and then for as long as it stays hidden, so that a series of runs is announced. Chrome can slow this to once a minute.
- **Notifications:** a switch "Notify me when a run finishes", off at first. The browser is asked for permission only on that click. One notification per run: the title says how it ended ("Ready for review" for a finished worker whose run waits for review, otherwise the words above), the body is the task title. A click
  brings the tab forward with that run open.
- **Scope:** the tab title and the notifications cover all repositories. If the clicked run is outside the chosen repository, the page switches to All repositories.
- **"Send a test notification"** beside the switch. Its text: "If you do not see it, check your computer's notification settings and any Focus mode." On the owner's Mac both Chrome's macOS setting and a Focus stood in the way, and the page can see neither.
- **A second look.** A run's end is recorded a moment before the last clean-up, which can still change how it ended. So the page looks again after about five seconds and announces only an ending that has stayed the same. An unconfirmed run is never announced.
- Known limits, stated in the guide: nothing is announced when the page is closed, when no run was active as the page was hidden, or for a run that starts and ends between two checks.

### 8. Text and contrast
All sizes in rem, 0.75rem at least. No sideways scrolling at 320, 375, 660, 950 and 1320px, also with a browser text size of 20px. Status words and selected controls have a contrast of at least 4.5 to 1 on their real background; bordered labels, the selected tab and the selected filter button use the surface colour as
background. The open tab looks like the selected filter button. No status is told by colour alone.

### 9. Room for a compact view
A compact view (the computer's memory, and run counts) is planned as a change of its own. This change builds none of it, and leaves room in three ways:
- The row with Run activity and Outcomes has space for a third entry, also at 320px.
- The top line takes its counts from the summary that the server already sends (`active`, `awaiting_review`), and the words for an ending are plain functions in `presentation.js` that know nothing of this page. The compact view uses the same ones, and `acceptance_rate` from the same summary, so the two never disagree.
- The space that the token panel leaves above the run list is not reserved: the work stays first. The compact view is best a page of its own, with its own files.

## Server and files

The server sends two new values, `needs_review` for each run and the number of benchmarks and demos without a verdict in each summary, and `awaiting_review` follows the rule of section 3. Nothing else that it sends changes, and nothing new is written to disk. The switch is kept in the browser. The code for title, checking and notifications goes into its own file, `attention.js`; the server's list of files, the package check in CI, the asset test and the capture script name it.

## Checks

- Node tests for the pure parts: endings, day headings and dates, the next run, search, the top line, when to check, when to announce.
- Python test that the new file is served and packaged.
- Python tests of the rule in section 3: a benchmark, a demo, a type set by hand in both directions, a verdict on a benchmark, a superseded run, one repository chosen.
- In a browser: a full review by mouse and by keyboard only, the widths and text sizes above, contrast in all themes, 780 runs, and one real notification seen and clicked by the owner.

## How it is built

By dirtywork with the local worker, in several briefs from a tested reference, after the release that carries the first dashboard change. `docs/operating.md` and `README.md` are updated with it. The website's two dashboard pictures and the note beside them (`docs/index.html`) follow
in a small second pull request, because the capture script compares the page with main.
