# Dashboard, the work first: Implementation Plan

> **For agentic workers:** the product code is written by dirtywork with the local worker, one brief per step, from a tested reference (the repository's dogfood rule). Steps use checkbox (`- [ ]`) syntax.

**Goal:** find last night's runs at a glance, go from one review to the next without searching, and know when a run ends.

**Architecture:** one server function decides what waits for review. The page's words, dates and choices are plain functions in `presentation.js`. `attention.js` holds the tab title, the checks while hidden and the notifications, and is handed the page, the browser's notifications and its storage. `app.js` puts them on the page.

**Tech stack:** plain JavaScript and CSS, no build step; Python standard library; Node's own test runner; pytest.

**Spec:** `docs/superpowers/specs/2026-12-28-dashboard-review-flow-design.md`

## Global constraints

- Ion, Orchid and Terminal: no colour value changes, light or dark.
- The guide, the README, commit messages and the pull request say "the hidden theme", never its name or how to open it.
- No text says more than the page knows. A finished worker is not an accepted result.
- DRY and SOLID: one rule, one list of words, one place.
- All text sizes in rem, 0.75rem at least. Status words and selected controls have a contrast of at least 4.5 to 1.
- Nothing new is written to disk, and the server sends only two new values: `needs_review` and `demos_without_verdict`.

## Decisions made while building

The design left these open or needed them settled:

1. A run stored as `ended`, `unknown` or without a status reads `Ending not recorded`; a code that the page does not know reads `Other ending`.
2. A run whose process is gone reads `Interrupted` and can be reviewed.
3. The top line shows only after a refresh that succeeded. Without contact the line with the live counts is hidden as well; after an error answer it reads `The dashboard answered with an error · last available data shown`.
4. All runs of today and yesterday are listed, at least eight; `Show more runs` adds 20.
5. A run that is neither working nor ended with a record reads `Not open for review`.
6. The strip's `Review verdict` reads `None yet` where it said `Pending`: on a benchmark, "Pending" sounded like waiting.
7. The separate `Review time` fact is gone; the time stands under the verdict.
8. The review timer keeps one spoken name. A name that changes each second could make a screen reader speak all the time.
9. A notification click scrolls to the run and leaves the keyboard where it was.

## Review focus

1. Two quick presses of Enter on Start Review: the second one decides nothing.
2. A verdict given in another window or by the command while a note is being typed: the note stays readable, and the page says that it was not saved.
3. The dashboard stops, or answers with an error: the page claims nothing about what is running.
4. A run ends, and its last clean-up changes how it ended: it is announced once, with the final ending.
5. A run removed from disk while its notification is still on the screen: a click changes nothing.

## The steps

Each step passes all page tests and the dashboard's Python tests by itself. The last one is the tested reference.

- [x] **B1: the server says what waits for review.** 22 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_data.py`, `dirtywork/task_types.py`. Tests: `tests/dashboard_offloading.test.cjs`, `tests/dashboard_presentation.test.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_repository_scope.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/test_dashboard_repositories.py`, `tests/test_dashboard_needs_review.py`.
- [x] **B2: one set of words for how a run ended and what is to do.** 17 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/wopr.js`. Tests: `tests/dashboard_offloading.test.cjs`, `tests/dashboard_wopr.test.cjs`, `tests/dashboard_words.test.cjs`.
- [x] **B3: a top line says what runs and what waits.** 22 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_list.test.cjs`, `tests/dashboard_page.cjs`.
- [x] **B4: the run list is grouped by day and shows how each run ended.** 22 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_activity.test.cjs`, `tests/dashboard_list.test.cjs`, `tests/dashboard_selection.test.cjs`.
- [x] **B5: the token totals move to Outcomes.** 24 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_activity.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_page.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_run.test.cjs`.
- [x] **B6: the review buttons follow the reader while the timer runs.** 25 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_activity.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_run.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_review.test.cjs`.
- [x] **B7: a second Enter after Start Review decides nothing.** 15 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_activity.test.cjs`, `tests/dashboard_review.test.cjs`.
- [x] **B8: the next run to review is one click away.** 23 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_activity.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_page.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_review.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_next.test.cjs`, `tests/dashboard_opened.test.cjs`.
- [x] **B9: all changed files open at once.** 13 edit pairs. Code: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_activity.test.cjs`, `tests/dashboard_next.test.cjs`, `tests/dashboard_page.cjs`, `tests/test_dashboard.py`.
- [x] **B10: a note that was not saved stays in sight.** 21 edit pairs. Code: `dirtywork/dashboard_assets/app.js`. Tests: `tests/dashboard_next.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_page.cjs`.
- [x] **B11: the browser says when a run has ended.** 25 edit pairs. Code: `.github/workflows/ci.yml`, `dirtywork/dashboard.py`, `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/style.css`, `docs/fixtures/worker-observatory/capture.cjs`, `dirtywork/dashboard_assets/attention.js`. Tests: `tests/dashboard_offloading.test.cjs`, `tests/dashboard_opened.test.cjs`, `tests/dashboard_page.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/test_dashboard.py`, `tests/dashboard_attention.test.cjs`, `tests/dashboard_notify.test.cjs`.
- [x] **B12: text sizes follow the browser's text size.** 5 edit pairs. Code: `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_style.test.cjs`.
- [x] **B13: narrow windows and large text cut nothing off.** 6 edit pairs. Code: `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_style.test.cjs`.
- [x] **B14: two small faults from the last check.** 4 edit pairs. Code: `dirtywork/dashboard_assets/attention.js`, `dirtywork/dashboard_assets/style.css`. Tests: `tests/dashboard_notify.test.cjs`, `tests/dashboard_style.test.cjs`.

## After the runs

- [x] Compare each result with the reference byte for byte. A run that differs is resumed with feedback generated from the difference.
- [x] Run both suites again on the host, and use the finished branch in a browser.
- [x] Spec, this plan with the briefs word for word, ledger with samplers, guide and README, one docs commit.
- [ ] The owner sees and clicks one real notification.
- [ ] Ask the owner before anything is pushed. After the merge: the website's two dashboard pictures and the note beside them, as a small change of their own.

## The worker briefs, word for word

Each brief is the task text of one run. The briefs build on each other in this order.

### Brief B1: the server says what waits for review

~~~~~~~~text
Dashboard change 2, brief B1 (the server says what waits for review). One server function decides whether a run waits for review: it ended, has no verdict, no later run continued it, and its task type is not Demos & benchmarks. Every run is sent with that answer (needs_review), the count of waiting runs follows it, and benchmarks and demos without a verdict get their own count. The page uses the server's answer. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_data.py`, `dirtywork/task_types.py`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_presentation.test.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_repository_scope.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/test_dashboard_repositories.py`, `tests/test_dashboard_needs_review.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
10 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_dashboard_needs_review.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1025-1027 at the base; the nearest definition above the change is `renderOutcomes` (line 999). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    });
    set('outcome-note', `${number(summary.awaiting_review)} ended runs without a verdict · ${number(summary.cleanup)} cleanup verdicts · ${number(summary.rejected)} rejected. Reviewed runs can include failed worker runs.`);
    replaceRows('models', state.snapshot.models, model => {
`````

NEW:
`````text
    });
    set('outcome-note', presentation.outcomeNote(summary));
    replaceRows('models', state.snapshot.models, model => {
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 27-29 at the base; the nearest definition above the change is `needsReview` (line 27). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  function needsReview(run) {
    return run.review_eligible === true && !run.verdict && !run.resumed_by;
  }
`````

NEW:
`````text
  function needsReview(run) {
    return run.needs_review === true;
  }
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 57-59 at the base; the nearest definition above the change is `runCounts` (line 53). OLD has 3 lines, NEW has 17 lines.

OLD:
`````text
  }

  // Join message parts so each one reads as its own sentence.
`````

NEW:
`````text
  }

  // Made once: the list formats hundreds of runs on each key press.
  const whole = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});

  function counted(count, one, many) {
    return `${whole.format(count)} ${count === 1 ? one : many}`;
  }

  function outcomeNote({awaiting_review, demos_without_verdict, cleanup, rejected}) {
    return [`${counted(awaiting_review, 'run', 'runs')} waiting for review`,
      `${counted(demos_without_verdict, 'benchmark or demo', 'benchmarks and demos')} without a verdict (not counted as waiting)`,
      counted(cleanup, 'cleanup verdict', 'cleanup verdicts'),
      `${whole.format(rejected)} rejected. Reviewed runs can include failed worker runs.`].join(' · ');
  }

  // Join message parts so each one reads as its own sentence.
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 65-66 at the base; the nearest definition above the change is `sentences` (line 60). OLD has 2 lines, NEW has 2 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  return {taskTitle, scopeSnapshot, filterRuns, runCounts, sentences};
});
`````

NEW:
`````text
  return {taskTitle, scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences};
});
`````

## PAIR 5
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 17-18 at the base. OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
from .review import VERDICTS, start_review, record_verdict, effective_run_status, review_eligible, require_reviewable
from .task_types import TASK_TYPE_OPTIONS, classify_task, offloading_summary
`````

NEW:
`````text
from .review import VERDICTS, start_review, record_verdict, effective_run_status, review_eligible, require_reviewable
from .task_types import TASK_TYPE_OPTIONS, classify_task, is_demo, offloading_summary
`````

## PAIR 6
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 295-298 at the base; the nearest definition above the change is `_timeline` (line 270). OLD has 4 lines, NEW has 14 lines.

OLD:
`````text
            "origin": "run start" if started else "first recorded event" if origin else None}


class RunStore:
`````

NEW:
`````text
            "origin": "run start" if started else "first recorded event" if origin else None}


def _unjudged(run):
    """Open to a verdict and without one; a continued run is not eligible."""
    return run["review_eligible"] and run["verdict"] is None


def needs_review(run):
    """The one rule for what waits for review: the list, the counts and the page use its answer."""
    return _unjudged(run) and not is_demo(run["task_type"])


class RunStore:
`````

## PAIR 7
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 547-548 at the base; the nearest definition above the change is `_detail` (line 475). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
                    "warnings": warnings + transcript["warnings"]})
        return run
`````

NEW:
`````text
                    "warnings": warnings + transcript["warnings"]})
        run["needs_review"] = needs_review(run)
        return run
`````

## PAIR 8
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 574-577 at the base; the nearest definition above the change is `snapshot` (line 550). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
                    "slug", "status", "activity_state", "model", "repo", "worktree", "branch", "started", "ended",
                    "duration_s", "verdict", "review_seconds", "review_in_progress", "review_eligible", "resumed_by", "usage",
                    "task_type")}, "task": run["task"]})
            runs.sort(key=lambda r: (r["started"] or "", r["slug"]), reverse=True)
`````

NEW:
`````text
                    "slug", "status", "activity_state", "model", "repo", "worktree", "branch", "started", "ended",
                    "duration_s", "verdict", "review_seconds", "review_in_progress", "review_eligible", "needs_review",
                    "resumed_by", "usage", "task_type")}, "task": run["task"]})
            runs.sort(key=lambda r: (r["started"] or "", r["slug"]), reverse=True)
`````

## PAIR 9
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 634-636 at the base; the nearest definition above the change is `aggregate` (line 621). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
            "cleanup": sum(r["verdict"] == "cleanup" for r in runs),
            "awaiting_review": sum(review_eligible(r["status"], r["activity_state"]) and r["verdict"] is None and not r.get("resumed_by") for r in runs),
            "acceptance_rate": accepted / len(reviewed) if reviewed else None,
`````

NEW:
`````text
            "cleanup": sum(r["verdict"] == "cleanup" for r in runs),
            "awaiting_review": sum(map(needs_review, runs)),
            "demos_without_verdict": sum(_unjudged(r) and is_demo(r["task_type"]) for r in runs),
            "acceptance_rate": accepted / len(reviewed) if reviewed else None,
`````

## PAIR 10
FILE: dirtywork/task_types.py
KIND: edit_file
old is lines 96-99 at the base; the nearest definition above the change is `classify_task` (line 71). OLD has 4 lines, NEW has 9 lines.

OLD:
`````text
    return {"id": category, "label": _LABELS[category], "source": "suggested"}


def _review_time(value):
`````

NEW:
`````text
    return {"id": category, "label": _LABELS[category], "source": "suggested"}


def is_demo(task_type):
    """"Demos & benchmarks": left out of comparisons, and never waiting for review."""
    return task_type["id"] == "demo"


def _review_time(value):
`````

## PAIR 11
FILE: dirtywork/task_types.py
KIND: edit_file
old is lines 133-138 at the base; the nearest definition above the change is `offloading_summary` (line 120). OLD has 6 lines, NEW has 6 lines.

OLD:
`````text
            task_type = classify_task(run.get("task"), repo=run.get("repo", ""))
        category = task_type["id"]
        if category == "demo":
            excluded_demos += 1
            continue
        if category not in groups:
`````

NEW:
`````text
            task_type = classify_task(run.get("task"), repo=run.get("repo", ""))
        if is_demo(task_type):
            excluded_demos += 1
            continue
        category = task_type["id"]
        if category not in groups:
`````

## PAIR 12
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 675-677 at the base; the nearest definition above the change is `typeNote` (line 556). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  };
  const context = {$, element: (tag, className, content) => new Element(tag, className, content),
    set: (id, value) => { $(id).textContent = value; }, number: String, compactNumber: String, duration: String,
`````

NEW:
`````text
  };
  const context = {$, element: (tag, className, content) => new Element(tag, className, content), presentation,
    set: (id, value) => { $(id).textContent = value; }, number: String, compactNumber: String, duration: String,
`````

## PAIR 13
FILE: tests/dashboard_presentation.test.cjs
KIND: edit_file
old is lines 47-52 at the base; the nearest definition above the change is `presentation` (line 9). OLD has 6 lines, NEW has 6 lines.

OLD:
`````text
    status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null,
    task_type: {label: 'Documentation'}},
  {slug: 'reviewing', task: 'Exercise browser', model: 'Other', repo: '/repo/two',
    status: 'verify_failed', activity_state: 'ended', review_eligible: true,
    review_in_progress: true, verdict: null},
  {slug: 'accepted', task: 'Accepted task', model: 'Qwen', repo: '/repo/one',
`````

NEW:
`````text
    status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null,
    needs_review: true, task_type: {label: 'Documentation'}},
  {slug: 'reviewing', task: 'Exercise browser', model: 'Other', repo: '/repo/two',
    status: 'verify_failed', activity_state: 'ended', review_eligible: true,
    review_in_progress: true, verdict: null, needs_review: true},
  {slug: 'accepted', task: 'Accepted task', model: 'Qwen', repo: '/repo/one',
`````

## PAIR 14
FILE: tests/dashboard_presentation.test.cjs
KIND: edit_file
old is lines 108-110 at the base; the nearest definition above the change is `presentation` (line 9). OLD has 3 lines, NEW has 18 lines.

OLD:
`````text
});

test('sentences joins messages with one full stop each and leaves no gap', () => {
`````

NEW:
`````text
});

test('what waits for review is what the server says, not what the page could guess', () => {
  const {filterRuns, runCounts} = presentation();
  const demo = {slug: 'demo', status: 'completed', review_eligible: true, verdict: null, needs_review: false};
  assert.deepEqual(filterRuns([demo], {scope: 'review'}), []);
  assert.equal(runCounts([demo]).review, 0);
});

test('the Outcomes line keeps waiting runs, demos and verdicts apart', () => {
  const {outcomeNote} = presentation();
  const note = (awaiting_review, demos_without_verdict, cleanup, rejected) =>
    outcomeNote({awaiting_review, demos_without_verdict, cleanup, rejected});
  assert.equal(note(1, 1, 1, 1), '1 run waiting for review · 1 benchmark or demo without a verdict (not counted as waiting) · 1 cleanup verdict · 1 rejected. Reviewed runs can include failed worker runs.');
  assert.equal(note(0, 1200, 2, 0), `0 runs waiting for review · ${(1200).toLocaleString()} benchmarks and demos without a verdict (not counted as waiting) · 2 cleanup verdicts · 0 rejected. Reviewed runs can include failed worker runs.`);
});

test('sentences joins messages with one full stop each and leaves no gap', () => {
`````

## PAIR 15
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 84-86 at the base; the nearest definition above the change is `fixture` (line 82). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    {slug: 'second-ended', repo: secondRepo, task: 'Second repo saved task',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
    {slug: 'first-unconfirmed', repo: firstRepo, task: 'Unconfirmed worker',
`````

NEW:
`````text
    {slug: 'second-ended', repo: secondRepo, task: 'Second repo saved task',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
    {slug: 'first-unconfirmed', repo: firstRepo, task: 'Unconfirmed worker',
`````

## PAIR 16
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 90-96 at the base; the nearest definition above the change is `fixture` (line 82). OLD has 7 lines, NEW has 7 lines.

OLD:
`````text
    {slug: 'first-ended', repo: firstRepo, task: 'First repo saved task',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
    {slug: 'unknown', task: 'Legacy metadata',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
    {slug: 'literal', repo: literalRepo, task: '<img src=x onerror=alert(1)>',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
  ];
`````

NEW:
`````text
    {slug: 'first-ended', repo: firstRepo, task: 'First repo saved task',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
    {slug: 'unknown', task: 'Legacy metadata',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
    {slug: 'literal', repo: literalRepo, task: '<img src=x onerror=alert(1)>',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
  ];
`````

## PAIR 17
FILE: tests/dashboard_repository_scope.test.cjs
KIND: edit_file
old is lines 20-22 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
      worktree: '/worktrees/first-review', branch: 'codex/shared-branch',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
    {slug: 'first-accepted', repo: firstRepo, task: briefPreview, model: 'Other',
`````

NEW:
`````text
      worktree: '/worktrees/first-review', branch: 'codex/shared-branch',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
    {slug: 'first-accepted', repo: firstRepo, task: briefPreview, model: 'Other',
`````

## PAIR 18
FILE: tests/dashboard_repository_scope.test.cjs
KIND: edit_file
old is lines 27-29 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    {slug: 'unknown-empty', repo: '', task: 'No recorded repository',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
    {slug: 'unknown-missing', task: 'Legacy metadata with no repository',
`````

NEW:
`````text
    {slug: 'unknown-empty', repo: '', task: 'No recorded repository',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
    {slug: 'unknown-missing', task: 'Legacy metadata with no repository',
`````

## PAIR 19
FILE: tests/dashboard_repository_scope.test.cjs
KIND: edit_file
old is lines 32-34 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
      worktree: '/worktrees/<script>alert("tree")</script>', branch: 'fix/<b>literal</b>',
      status: 'completed', activity_state: 'ended', review_eligible: true, verdict: null},
  ],
`````

NEW:
`````text
      worktree: '/worktrees/<script>alert("tree")</script>', branch: 'fix/<b>literal</b>',
      status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true, verdict: null},
  ],
`````

## PAIR 20
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 72-76 at the base; the nearest definition above the change is `fixtureRuns` (line 66). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
    {slug: 'pending', task: '### Review <script>literal</script> changes\nSecond line',
      model: 'Local', status: 'completed', activity_state: 'ended', review_eligible: true},
    {slug: 'reviewing', task: 'Inspect verification output', model: 'Other', status: 'verify_failed',
      activity_state: 'ended', review_eligible: true, review_in_progress: true},
    {slug: 'accepted', task: 'Saved decision', model: 'Local', status: 'completed',
`````

NEW:
`````text
    {slug: 'pending', task: '### Review <script>literal</script> changes\nSecond line',
      model: 'Local', status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true},
    {slug: 'reviewing', task: 'Inspect verification output', model: 'Other', status: 'verify_failed',
      activity_state: 'ended', review_eligible: true, needs_review: true, review_in_progress: true},
    {slug: 'accepted', task: 'Saved decision', model: 'Local', status: 'completed',
`````

## PAIR 21
FILE: tests/test_dashboard_repositories.py
KIND: edit_file
old is lines 87-89 at the base; the nearest definition above the change is `test_repository_summaries_isolate_usage_outcomes_models_and_offloading` (line 52). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        "reviewed": 2, "accepted": 1, "rejected": 1, "cleanup": 1,
        "awaiting_review": 0, "acceptance_rate": 0.5,
        "median_duration_s": 26, "duration_samples": 2,
`````

NEW:
`````text
        "reviewed": 2, "accepted": 1, "rejected": 1, "cleanup": 1,
        "awaiting_review": 0, "demos_without_verdict": 0, "acceptance_rate": 0.5,
        "median_duration_s": 26, "duration_samples": 2,
`````

## PAIR 22
FILE: tests/test_dashboard_needs_review.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""What waits for review: an ended run without a verdict, not continued, that is not a demo."""
import json
from datetime import datetime, timezone

import pytest

from dirtywork.dashboard_data import RunStore, needs_review


NOW = datetime(2026, 10, 18, 12, 0, tzinfo=timezone.utc)


def record(root, slug, **metadata):
    directory = root / slug
    directory.mkdir()
    (directory / "run.json").write_text(json.dumps({"status": "completed", **metadata}))


def waiting(store, slug):
    """needs_review of one run, the same in the list and in the detail."""
    listed = next(run for run in store.snapshot(now=NOW)["runs"] if run["slug"] == slug)
    detail = store.detail(slug, now=NOW)
    assert listed["needs_review"] is detail["needs_review"] is needs_review(detail)
    return listed["needs_review"]


def counts(summary):
    return summary["awaiting_review"], summary["demos_without_verdict"]


@pytest.mark.parametrize("metadata,waits,demos", [
    ({"task": "Fix the parser."}, True, 0),
    ({"task": "Fix the parser.", "repo": "/tmp/dwbench-7/project"}, False, 1),
    ({"task": "Dashboard live demo: create one file."}, False, 1),
    ({"task": "Compare two helpers.", "task_type": "demo"}, False, 1),
    ({"task": "Dashboard live demo: create one file.", "task_type": "bugfix"}, True, 0),
    ({"task": "Dashboard live demo: create one file.", "verdict": "accept"}, False, 0),
    ({"task": "Dashboard live demo: create one file.", "resumed_by": "next"}, False, 0),
    ({"task": "Fix the parser.", "verdict": "cleanup"}, False, 0),
    ({"task": "Fix the parser.", "resumed_by": "next"}, False, 0),
    ({"task": "Fix the parser.", "status": "running"}, False, 0),
    ({"task": "Fix the parser.", "status": "running", "host_pid": 2 ** 22 + 5}, True, 0),
], ids=["ended", "benchmark", "demo", "set-demo-by-hand", "set-work-by-hand", "judged-demo",
        "continued-demo", "judged", "continued", "unconfirmed", "process-gone"])
def test_what_waits_for_review(tmp_path, monkeypatch, metadata, waits, demos):
    monkeypatch.setattr("dirtywork.review.pid_alive", lambda pid: False)
    record(tmp_path, "one", **metadata)
    store = RunStore(tmp_path)
    assert waiting(store, "one") is waits
    assert counts(store.snapshot(now=NOW)["summary"]) == (int(waits), demos)


def test_choosing_a_type_moves_a_run_on_and_off_the_list(tmp_path):
    record(tmp_path, "one", task="Fix the parser.")
    store = RunStore(tmp_path)
    assert store.set_task_type("one", "demo")["needs_review"] is False
    assert counts(store.snapshot(now=NOW)["summary"]) == (0, 1)
    assert store.set_task_type("one", "tests")["needs_review"] is True
    assert waiting(store, "one") is True


def test_a_benchmark_can_still_be_reviewed(tmp_path):
    record(tmp_path, "bench", task="Fix the parser.", repo="/tmp/dwbench/project")
    store = RunStore(tmp_path)
    assert store.detail("bench", now=NOW)["review_eligible"] is True
    assert store.review_action("bench", "start")["review_in_progress"] is True
    decided = store.review_action("bench", "accept")
    assert (decided["verdict"], decided["needs_review"]) == ("accept", False)
    assert counts(store.snapshot()["summary"]) == (0, 0)


def test_one_repository_counts_only_its_own_runs(tmp_path):
    record(tmp_path, "work", task="Fix the parser.", repo="/projects/atlas")
    record(tmp_path, "trial", task="Fix the parser.", repo="/projects/atlas", task_type="demo")
    record(tmp_path, "other", task="Fix the parser.", repo="/projects/beacon")
    record(tmp_path, "other-trial", task="Fix the parser.", repo="/projects/beacon", task_type="demo")
    record(tmp_path, "more", task="Add a flag.", repo="/projects/beacon")
    snapshot = RunStore(tmp_path).snapshot(now=NOW)
    scopes = {scope["repo"]: counts(scope["summary"]) for scope in snapshot["repositories"]}
    assert scopes == {"/projects/atlas": (1, 1), "/projects/beacon": (2, 1)}
    assert counts(snapshot["summary"]) == (3, 2)
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_dashboard_needs_review.py'])]"
`````

2. Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_presentation.test.cjs tests/dashboard_repository_controller.test.cjs tests/dashboard_repository_scope.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 90, fail 0`).
3. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard_needs_review.py tests/test_dashboard_repositories.py` (expect `23 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B2: one set of words for how a run ended and what is to do

~~~~~~~~text
Dashboard change 2, brief B2 (one set of words for how a run ended and what is to do). Brief B1 is already in this tree. presentation.js gets plain functions for the words of the page: how a run ended, its review label, day headings and dates, the next run to review, the top line and the Outcomes line. The stamps of the hidden theme tell a finished worker from an accepted run. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/wopr.js`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_wopr.test.cjs`, `tests/dashboard_words.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/dashboard_words.test.cjs`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 101-102 at the base; the nearest definition above the change is `remember` (line 43). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
  state.runScope = ['all', 'active', 'review'].includes(stored('runScope')) ? stored('runScope') : 'all';
  const number = value => value == null ? '—' : new Intl.NumberFormat(undefined, {maximumFractionDigits: 0}).format(value);
`````

NEW:
`````text
  state.runScope = ['all', 'active', 'review'].includes(stored('runScope')) ? stored('runScope') : 'all';
  const number = value => value == null ? '—' : presentation.whole.format(value);
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 446-448 at the base; the nearest definition above the change is `renderRepositoryScope` (line 431). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
      if (!option) { option = element('option'); option.value = key; }
      const text = `${group.repo || 'Repository not recorded'} · ${number(group.summary.total)} ${group.summary.total === 1 ? 'run' : 'runs'}`;
      if (option.textContent !== text) option.textContent = text;
`````

NEW:
`````text
      if (!option) { option = element('option'); option.value = key; }
      const text = `${group.repo || presentation.repositoryName()} · ${presentation.counted(group.summary.total, 'run', 'runs')}`;
      if (option.textContent !== text) option.textContent = text;
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 459-461 at the base; the nearest definition above the change is `renderRepositoryScope` (line 431). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    const total = state.snapshot.summary.total;
    const description = `${state.repositoryNotice || ''}${context} · ${number(total)} recorded ${total === 1 ? 'run' : 'runs'}`;
    set('repository-context', description);
`````

NEW:
`````text
    const total = state.snapshot.summary.total;
    const description = `${state.repositoryNotice || ''}${context} · ${presentation.counted(total, 'recorded run', 'recorded runs')}`;
    set('repository-context', description);
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 542-544 at the base; the nearest definition above the change is `renderList` (line 535). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
    }
    set('run-count', `${number(runs.length)}${state.query ? ' matches' : ' runs'}`);
    const jump = $('run-jump');
`````

NEW:
`````text
    }
    set('run-count', presentation.counted(runs.length, ...(state.query ? ['match', 'matches'] : ['run', 'runs'])));
    const jump = $('run-jump');
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 595-597 at the base; the nearest definition above the change is `renderList` (line 535). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
      button.children[3].textContent = run.slug;
      button.children[4].textContent = `${run.repo ? run.repo.split(/[\\/]/).filter(Boolean).pop() : 'Repository not recorded'} · ${run.branch || 'Branch not recorded'}`;
      button.children[4].title = [run.repo, run.worktree, run.branch].filter(Boolean).join('\n');
`````

NEW:
`````text
      button.children[3].textContent = run.slug;
      button.children[4].textContent = `${presentation.repositoryName(run.repo)} · ${run.branch || 'Branch not recorded'}`;
      button.children[4].title = [run.repo, run.worktree, run.branch].filter(Boolean).join('\n');
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 964-966 at the base; the nearest definition above the change is `renderOffloading` (line 911). OLD has 3 lines, NEW has 4 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
      } else type.append(element('span', '', group.label));
      type.append(element('small', '', `${number(group.total)} ${group.total === 1 ? 'run' : 'runs'} · ${number(group.distinct_tasks)} unique task ${group.distinct_tasks === 1 ? 'description' : 'descriptions'}`));
      const rate = element('td');
`````

NEW:
`````text
      } else type.append(element('span', '', group.label));
      type.append(element('small', '', [presentation.counted(group.total, 'run', 'runs'),
        presentation.counted(group.distinct_tasks, 'unique task description', 'unique task descriptions')].join(' · ')));
      const rate = element('td');
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 990-992 at the base; the nearest definition above the change is `renderOffloading` (line 911). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
      evidence.append(coverage,
        element('small', '', `${number(group.distinct_reviewed_tasks)} unique reviewed task ${group.distinct_reviewed_tasks === 1 ? 'description' : 'descriptions'} · ${number(group.distinct_timed_tasks)} timed`));
      row.append(type, rate, review, evidence); return row;
`````

NEW:
`````text
      evidence.append(coverage,
        element('small', '', `${presentation.counted(group.distinct_reviewed_tasks, 'unique reviewed task description', 'unique reviewed task descriptions')} · ${number(group.distinct_timed_tasks)} timed`));
      row.append(type, rate, review, evidence); return row;
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 41-42 at the base; the nearest definition above the change is `filterRuns` (line 41). OLD has 2 lines, NEW has 78 lines. The last line of NEW ends with exactly these 3 characters: `'';`.

OLD:
`````text
  function filterRuns(runs, {scope = 'all', query = ''} = {}) {
    const search = typeof query === 'string' ? query.toLowerCase().trim() : '';
`````

NEW:
`````text
  // Stored status -> words and colour. A finished worker is not an accepted result.
  const ENDINGS = {
    completed: ['Worker finished', 'muted'], verify_failed: ['Check failed', 'danger'],
    export_failed: ['Changes could not be exported', 'danger'], max_turns: ['Stopped at the turn limit', 'warning'],
    timeout: ['Timed out', 'warning'], budget_exceeded: ['Stopped at the disk or file limit', 'warning'],
    context_exhausted: ['Ran out of context', 'warning'], stalled: ['Stopped without progress', 'warning'],
    stuck: ['Stopped on repeated steps', 'warning'], unchanged: ['Ended with no changes', 'warning'],
    interrupted: ['Interrupted', 'warning'], model_error: ['Model or program error', 'danger'],
    sandbox_error: ['Sandbox error', 'danger'], ended: ['Ending not recorded', 'warning'],
    unknown: ['Ending not recorded', 'warning'],
  };

  // The run list and the run itself both know these two fields, so they never disagree.
  function ending({status, activity_state}) {
    const words = ([text, tone], note = '') =>
      ({text, tone, stored: status ? `Stored status: ${status}${note}` : 'No status stored'});
    if (activity_state === 'running') return words(['Running', 'accent']);
    if (activity_state === 'unconfirmed') return words(['Running, not confirmed', 'warning']);
    if (activity_state === 'inactive') return words(['Interrupted', 'warning'], ' (process gone)');
    const code = status || 'unknown';
    return words(Object.hasOwn(ENDINGS, code) ? ENDINGS[code] : ['Other ending', 'warning']);
  }

  const VERDICTS = {accept: ['Accepted', 'accent'], reject: ['Rejected', 'danger'], cleanup: ['Cleanup', 'muted']};

  function reviewState(run) {
    const label = (text, tone, stored) => ({text, tone, stored});
    if (['running', 'unconfirmed'].includes(run.activity_state)) return null;
    if (run.verdict) return label(...VERDICTS[run.verdict], `Stored verdict: ${run.verdict}`);
    if (run.resumed_by) return label('Superseded', 'muted', `Resumed by ${run.resumed_by}`);
    if (run.review_in_progress) return label('In review', 'warning', 'Review timer started, no verdict');
    if (needsReview(run)) return label('Needs review', 'warning', 'No verdict recorded');
    if (run.review_eligible) return label('Benchmark or demo', 'muted', 'No verdict recorded; not counted as waiting');
    return null;
  }

  // Made once: the list formats hundreds of runs on each key press.
  const dateFormat = options => {
    const format = new Intl.DateTimeFormat(undefined, options);
    // Plain spaces, so that a time can be searched for as it is typed.
    return date => format.format(date).replace(/\s/g, ' ');
  };
  const clock = dateFormat({hour: 'numeric', minute: '2-digit'});
  const dayThisYear = dateFormat({month: 'short', day: 'numeric'});
  const dayOtherYear = dateFormat({month: 'short', day: 'numeric', year: 'numeric'});
  const monthDay = (date, now) => (date.getFullYear() === now.getFullYear() ? dayThisYear : dayOtherYear)(date);
  const midnight = date => new Date(date.getFullYear(), date.getMonth(), date.getDate());

  function dayOf(started, now) {
    const date = new Date(started || NaN);
    if (Number.isNaN(date.getTime())) return {group: 'Date not recorded', date: null};
    // Rounded, because a day with a clock change is not 24 hours.
    const ago = Math.round((midnight(now) - midnight(date)) / 86400000);
    return {group: ago <= 0 ? 'Today' : ago === 1 ? 'Yesterday' : 'Earlier', date};
  }

  function dayGroup(started, now = new Date()) {
    return dayOf(started, now).group;
  }

  function listWhen(started, now = new Date()) {
    const {group, date} = dayOf(started, now);
    if (!date) return group;
    return group === 'Earlier' ? monthDay(date, now) : `${group} ${clock(date)}`;
  }

  function startedLine(started, now = new Date()) {
    const {group, date} = dayOf(started, now);
    return date ? `Started ${monthDay(date, now)}, ${clock(date)}` : group;
  }

  function repositoryName(repo) {
    if (typeof repo !== 'string' || !repo) return 'Repository not recorded';
    return repo.split(/[\\/]/).filter(Boolean).pop() || repo;
  }

  function filterRuns(runs, {scope = 'all', query = '', now = new Date()} = {}) {
    const search = typeof query === 'string' ? query.toLowerCase().trim() : '';
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 47-49 at the base; the nearest definition above the change is `filterRuns` (line 41). OLD has 3 lines, NEW has 4 lines. The last line of NEW ends with exactly these 3 characters: `));`.

OLD:
`````text
      return [run.task, run.slug, run.model, run.repo, run.worktree, run.branch, run.status, run.verdict,
        run.task_type && run.task_type.label]
        .some(value => typeof value === 'string' && value.toLowerCase().includes(search));
`````

NEW:
`````text
      return [run.task, run.slug, run.model, run.repo, run.worktree, run.branch, run.status, run.verdict,
        run.task_type && run.task_type.label, ending(run).text, reviewState(run)?.text,
        listWhen(run.started, now), repositoryName(run.repo)]
        .some(value => typeof value === 'string' && value.toLowerCase().includes(search));
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 59-60 at the base; the nearest definition above the change is `runCounts` (line 53). OLD has 2 lines, NEW has 11 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  // Made once: the list formats hundreds of runs on each key press.
  const whole = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});
`````

NEW:
`````text
  // The next older waiting run in the filter, then the newest one; only then one outside the filter.
  function nextToReview(runs, current, {scope, query} = {}) {
    const at = runs.findIndex(run => run.slug === current);
    const waiting = list => list.filter(run => run.slug !== current && needsReview(run));
    const pick = list => list.find(run => runs.indexOf(run) > at) || list[0];
    const inside = pick(waiting(filterRuns(runs, {scope, query})));
    const run = inside || pick(waiting(runs));
    return run ? {run, outside: !inside} : null;
  }

  const whole = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});
`````

## PAIR 11
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 71-73 at the base; the nearest definition above the change is `outcomeNote` (line 66). OLD has 3 lines, NEW has 13 lines.

OLD:
`````text
  }

  // Join message parts so each one reads as its own sentence.
`````

NEW:
`````text
  }

  function topLine({active, awaiting_review}, unconfirmed, repository) {
    const scoped = repository !== null;
    const where = !scoped ? '' : repository ? ` in ${repositoryName(repository)}` : ' among runs with no recorded repository';
    const working = [active && `${counted(active, 'run is', 'runs are')} working${where}.`,
      unconfirmed && `${counted(unconfirmed, 'run', 'runs')} may still be working${where}.`].filter(Boolean);
    const waiting = awaiting_review ? counted(awaiting_review, 'run is', 'runs are') : 'No run is';
    return [...(working.length ? working : [`Nothing is running${where}.`]),
      `${waiting} waiting for review${scoped ? ' there' : ''}.`].join(' ');
  }

  // Join message parts so each one reads as its own sentence.
`````

## PAIR 12
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 79-80 at the base; the nearest definition above the change is `sentences` (line 74). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  return {taskTitle, scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences};
});
`````

NEW:
`````text
  return {taskTitle, ending, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine,
    scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences, counted, whole};
});
`````

## PAIR 13
FILE: dirtywork/dashboard_assets/wopr.js
KIND: edit_file
old is lines 9-10 at the base; the nearest definition above the change is `statusStamp` (line 8). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `]';`.

OLD:
`````text
    if (!run) return '';
    if (['unconfirmed', 'unknown'].includes(run.activity_state)) return '[ AWAITING SIGNAL ]';
`````

NEW:
`````text
    if (!run) return '';
    if (run.verdict === 'accept') return '[ MISSION COMPLETE ]';
    if (['unconfirmed', 'unknown'].includes(run.activity_state)) return '[ AWAITING SIGNAL ]';
`````

## PAIR 14
FILE: dirtywork/dashboard_assets/wopr.js
KIND: edit_file
old is lines 18-20 at the base; the nearest definition above the change is `statusStamp` (line 8). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    if (run.status === 'completed') {
      return run.verify?.passed === false ? '[ VERIFICATION FAILED ]' : '[ MISSION COMPLETE ]';
    }
`````

NEW:
`````text
    if (run.status === 'completed') {
      return run.verify?.passed === false ? '[ VERIFICATION FAILED ]' : '[ WORKER FINISHED ]';
    }
`````

## PAIR 15
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 39-41 at the base; the nearest definition above the change is `harness` (line 30). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  const context = {
    state: {snapshot: {offloading}}, $: id => {
      assert.ok(nodes[id], `unexpected dashboard element: ${id}`); return nodes[id];
`````

NEW:
`````text
  const context = {
    presentation, state: {snapshot: {offloading}}, $: id => {
      assert.ok(nodes[id], `unexpected dashboard element: ${id}`); return nodes[id];
`````

## PAIR 16
FILE: tests/dashboard_wopr.test.cjs
KIND: edit_file
old is lines 55-60 at the base; the nearest definition above the change is `event` (line 22). OLD has 6 lines, NEW has 14 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
test('completed runs report the mission result and respect failed verification', () => {
  const completed = run({status: 'completed', activity_state: 'ended'});
  assert.equal(statusStamp(completed), '[ MISSION COMPLETE ]');
  assert.equal(statusStamp({...completed, verify: {passed: true}}), '[ MISSION COMPLETE ]');
  assert.equal(statusStamp({...completed, verify: {passed: false}}), '[ VERIFICATION FAILED ]');
});
`````

NEW:
`````text
test('a finished worker is not an accomplished mission until its run is accepted', () => {
  const completed = run({status: 'completed', activity_state: 'ended'});
  assert.equal(statusStamp(completed), '[ WORKER FINISHED ]');
  assert.equal(statusStamp({...completed, verify: {passed: true}}), '[ WORKER FINISHED ]');
  assert.equal(statusStamp({...completed, verdict: 'reject'}), '[ WORKER FINISHED ]');
  assert.equal(statusStamp({...completed, verify: {passed: false}}), '[ VERIFICATION FAILED ]');
});

test('an accepted run has the same stamp however it ended', () => {
  for (const status of ['completed', 'verify_failed', 'timeout']) {
    const accepted = run({status, activity_state: 'ended', verdict: 'accept', verify: {passed: false}});
    assert.equal(statusStamp(accepted), '[ MISSION COMPLETE ]', status);
  }
});
`````

## PAIR 17
FILE: tests/dashboard_words.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const assert = require('node:assert/strict');
const path = require('node:path');
const test = require('node:test');

const {ending, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine, filterRuns, counted, whole} =
  require(path.join(__dirname, '../dirtywork/dashboard_assets/presentation.js'));

const ended = status => ({status, activity_state: 'ended'});

test('each stored ending has its words and colour', () => {
  const table = {
    completed: ['Worker finished', 'muted'], verify_failed: ['Check failed', 'danger'],
    export_failed: ['Changes could not be exported', 'danger'], max_turns: ['Stopped at the turn limit', 'warning'],
    timeout: ['Timed out', 'warning'], budget_exceeded: ['Stopped at the disk or file limit', 'warning'],
    context_exhausted: ['Ran out of context', 'warning'], stalled: ['Stopped without progress', 'warning'],
    stuck: ['Stopped on repeated steps', 'warning'], unchanged: ['Ended with no changes', 'warning'],
    interrupted: ['Interrupted', 'warning'], model_error: ['Model or program error', 'danger'],
    sandbox_error: ['Sandbox error', 'danger'], ended: ['Ending not recorded', 'warning'],
    unknown: ['Ending not recorded', 'warning'], bench_error: ['Other ending', 'warning'],
    constructor: ['Other ending', 'warning'],
  };
  for (const [status, [text, tone]] of Object.entries(table)) {
    assert.deepEqual(ending(ended(status)), {text, tone, stored: `Stored status: ${status}`}, status);
  }
  assert.deepEqual(ending(ended()), {text: 'Ending not recorded', tone: 'warning', stored: 'No status stored'});
});

test('a running record is worded by what is known of its process, never by its check', () => {
  const running = activity_state => ending({status: 'running', activity_state});
  assert.deepEqual([running('running').text, running('running').tone], ['Running', 'accent']);
  assert.deepEqual([running('unconfirmed').text, running('unconfirmed').tone], ['Running, not confirmed', 'warning']);
  assert.deepEqual(running('inactive'), {text: 'Interrupted', tone: 'warning', stored: 'Stored status: running (process gone)'});
  assert.equal(ending({...ended('completed'), verify: {passed: false}}).text, 'Worker finished');
});

test('the review label follows verdict, superseded, started, waiting, then demo', () => {
  const run = {activity_state: 'ended', review_eligible: true, needs_review: true};
  const label = extra => { const state = reviewState({...run, ...extra}); return state && [state.text, state.tone]; };
  assert.deepEqual(label({verdict: 'accept', resumed_by: 'b'}), ['Accepted', 'accent']);
  assert.deepEqual(label({verdict: 'reject'}), ['Rejected', 'danger']);
  assert.deepEqual(label({verdict: 'cleanup'}), ['Cleanup', 'muted']);
  assert.deepEqual(label({resumed_by: 'b', review_eligible: false, needs_review: false}), ['Superseded', 'muted']);
  assert.equal(reviewState({...run, resumed_by: 'b'}).stored, 'Resumed by b');
  assert.deepEqual(label({review_in_progress: true, needs_review: false}), ['In review', 'warning']);
  assert.deepEqual(label({}), ['Needs review', 'warning']);
  assert.deepEqual(label({needs_review: false}), ['Benchmark or demo', 'muted']);
  assert.equal(label({review_eligible: false, needs_review: false}), null);
  for (const activity_state of ['running', 'unconfirmed']) assert.equal(label({activity_state, resumed_by: 'b'}), null);
});

// Local times, so the day headings are the reader's own.
const now = new Date(2026, 11, 29, 0, 30);
const at = (...parts) => new Date(...parts).toISOString();
const format = options => date => new Intl.DateTimeFormat(undefined, options).format(date).replace(/\s/g, ' ');
const clock = format({hour: 'numeric', minute: '2-digit'});
const day = format({month: 'short', day: 'numeric'});
const dated = format({month: 'short', day: 'numeric', year: 'numeric'});

test('days are the calendar days of the browser, over midnight and over a new year', () => {
  const late = new Date(2026, 11, 28, 23, 50);
  assert.equal(dayGroup(at(2026, 11, 29, 0, 5), now), 'Today');
  assert.equal(dayGroup(late.toISOString(), now), 'Yesterday');
  assert.equal(dayGroup(at(2026, 11, 27, 23, 59), now), 'Earlier');
  assert.equal(dayGroup(at(2027, 0, 3), now), 'Today');
  assert.equal(dayGroup(at(2026, 11, 31, 23, 0), new Date(2027, 0, 1, 1, 0)), 'Yesterday');
  assert.equal(listWhen(late.toISOString(), now), `Yesterday ${clock(late)}`);
  assert.equal(listWhen(at(2026, 11, 26, 9, 0), now), day(new Date(2026, 11, 26)));
  assert.equal(listWhen(at(2025, 11, 26, 9, 0), now), dated(new Date(2025, 11, 26)));
  assert.equal(startedLine(late.toISOString(), now), `Started ${day(late)}, ${clock(late)}`);
  assert.equal(startedLine(late.toISOString(), new Date(2027, 0, 1)), `Started ${dated(late)}, ${clock(late)}`);
  for (const bad of [null, undefined, '', 'soon']) {
    for (const words of [dayGroup, listWhen, startedLine]) assert.equal(words(bad, now), 'Date not recorded');
  }
});

test('a repository is named by its last folder', () => {
  assert.equal(repositoryName('/projects/atlas/'), 'atlas');
  assert.equal(repositoryName('C:\\work\\beacon'), 'beacon');
  assert.equal(repositoryName('/'), '/');
  for (const none of ['', undefined, null]) assert.equal(repositoryName(none), 'Repository not recorded');
});

const waiting = (slug, extra = {}) => ({slug, task: slug, activity_state: 'ended', review_eligible: true, needs_review: true, ...extra});
const list = [waiting('new-parser'), waiting('open'), waiting('done', {needs_review: false, verdict: 'accept'}),
  waiting('old-docs'), waiting('old-parser')];
const next = (current, filter) => {
  const found = nextToReview(list, current, filter);
  return found && [found.run.slug, found.outside];
};

test('the next run is the next older one waiting, then the newest, then one outside the filter', () => {
  assert.deepEqual(next('open'), ['old-docs', false]);
  assert.deepEqual(next('done', {scope: 'review'}), ['old-docs', false]);
  assert.deepEqual(next('old-parser'), ['new-parser', false]);
  assert.deepEqual(next('gone'), ['new-parser', false]);
  assert.deepEqual(next('open', {query: 'parser'}), ['old-parser', false]);
  assert.deepEqual(next('open', {query: 'open'}), ['old-docs', true]);
  assert.deepEqual(next('open', {scope: 'active'}), ['old-docs', true]);
  assert.equal(nextToReview([list[1], list[2]], 'open'), null);
});

test('the top line counts what runs and what waits', () => {
  const line = (active, awaiting_review, unsure = 0, repository = null) =>
    topLine({active, awaiting_review}, unsure, repository);
  assert.equal(line(0, 0), 'Nothing is running. No run is waiting for review.');
  assert.equal(line(1, 1), '1 run is working. 1 run is waiting for review.');
  assert.equal(line(3, 4, 1), '3 runs are working. 1 run may still be working. 4 runs are waiting for review.');
  assert.equal(line(0, 0, 2), '2 runs may still be working. No run is waiting for review.');
  assert.equal(line(0, 4, 0, '/projects/atlas'), 'Nothing is running in atlas. 4 runs are waiting for review there.');
  assert.equal(line(1, 0, 0, ''), '1 run is working among runs with no recorded repository. No run is waiting for review there.');
});

test('a count of one is said in the singular, and numbers have one format', () => {
  assert.deepEqual([1, 0, 2].map(n => counted(n, 'match', 'matches')), ['1 match', '0 matches', '2 matches']);
  assert.equal(counted(1200, 'run', 'runs'), `${whole.format(1200)} runs`);
});

test('search finds the words a row shows', () => {
  const runs = [
    {slug: 'a', status: 'verify_failed', activity_state: 'ended', review_eligible: true, needs_review: true, repo: '/projects/atlas', started: at(2026, 11, 28, 9, 14)},
    {slug: 'b', status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: false},
  ];
  const found = query => filterRuns(runs, {query, now}).map(run => run.slug);
  assert.deepEqual(found('check failed'), ['a']);
  assert.deepEqual(found('needs review'), ['a']);
  assert.deepEqual(found('Benchmark or demo'), ['b']);
  assert.deepEqual(found(`yesterday ${clock(new Date(2026, 11, 28, 9, 14))}`), ['a']);
  assert.deepEqual(found('date not recorded'), ['b']);
  assert.deepEqual(found('repository not recorded'), ['b']);
});
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/dashboard_words.test.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_wopr.test.cjs tests/dashboard_words.test.cjs` (expect `pass 64, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of B2

~~~~~~~~text
Almost done: 5 of the 6 files are exactly right. One small difference is left in `dirtywork/dashboard_assets/presentation.js`. Make this ONE edit and nothing else.

Each edit is one edit_file call with exactly these three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).

## EDIT 1
path: `dirtywork/dashboard_assets/presentation.js`
OLD has 4 lines, NEW has 3 lines. What NEW leaves out goes away.

OLD:
`````text
  }

  // Made once: the list formats hundreds of runs on each key press.
  const whole = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});
`````

NEW:
`````text
  }

  const whole = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});
`````

Do not touch any other line or file. Then run:
- Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_wopr.test.cjs tests/dashboard_words.test.cjs` (expect `pass 64, fail 0`).

Then call finish.
~~~~~~~~

### Brief B3: a top line says what runs and what waits

~~~~~~~~text
Dashboard change 2, brief B3 (a top line says what runs and what waits). Briefs B1 to B2 are already in this tree. A line above the run list says how many runs are working and how many wait for review, with a button that opens the newest waiting run. It shows only after a refresh that succeeded. Two test files are new: a small test page that other tests will share, and the first tests on it. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_list.test.cjs`, `tests/dashboard_page.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. 2 files are new (`tests/dashboard_list.test.cjs`, `tests/dashboard_page.cjs`): write each with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 6-8 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  const state = {allSnapshot: null, snapshot: null, repository: null, selected: null, detail: null, view: 'activity', limit: 8, query: '', busy: false,
    reviewBusy: false, detailRevision: 0, reviewNotes: new Map(), reviewFeedback: null,
    taskTypeBusy: null, taskTypeFeedback: null};
`````

NEW:
`````text
  const state = {allSnapshot: null, snapshot: null, repository: null, selected: null, detail: null, view: 'activity', limit: 8, query: '', busy: false,
    reviewBusy: false, stale: true, detailRevision: 0, reviewNotes: new Map(), reviewFeedback: null,
    taskTypeBusy: null, taskTypeFeedback: null};
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 467-468 at the base; the nearest definition above the change is `renderRepositoryScope` (line 431). OLD has 2 lines, NEW has 10 lines.

OLD:
`````text
  }
  function applyRepositoryScope() {
`````

NEW:
`````text
  }
  // Only after a refresh that succeeded does the page know what is running.
  function renderTopLine() {
    const {runs, summary} = state.snapshot;
    $('next-line').hidden = state.stale || !runs.length;
    const unconfirmed = runs.filter(run => run.activity_state === 'unconfirmed').length;
    set('next-text', presentation.topLine(summary, unconfirmed, state.repository));
    $('review-newest').hidden = !summary.awaiting_review;
  }
  function applyRepositoryScope() {
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 500-504 at the base; the nearest definition above the change is `applyRepositoryScope` (line 468). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
    renderOutcomes();
    const summary = snapshot.summary;
    const connection = `Live · ${number(summary.active)} active · ${summary.reviewing ? number(summary.reviewing) + ' in review · ' : ''}${number(summary.total)} recorded`;
    set('connection', connection);
  }
`````

NEW:
`````text
    renderOutcomes();
    renderTopLine();
    const summary = snapshot.summary;
    const connection = `Live · ${number(summary.active)} active · ${summary.reviewing ? number(summary.reviewing) + ' in review · ' : ''}${number(summary.total)} recorded`;
    if (!state.stale) set('connection', connection);
  }
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 517-518 at the base; the nearest definition above the change is `applyRepositoryScope` (line 468). OLD has 2 lines, NEW has 9 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
    loadDetail();
  });
`````

NEW:
`````text
    loadDetail();
  });
  // The repository decides which runs; the filter and the search do not.
  $('review-newest').addEventListener('click', () => {
    const [newest] = presentation.filterRuns(state.snapshot.runs, {scope: 'review'});
    if (!newest) return;
    tab('activity');
    selectRun(newest.slug);
  });
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1061-1062 at the base; the nearest definition above the change is `refresh` (line 1056). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
      state.allSnapshot = snapshot;
      $('error').hidden = true;
`````

NEW:
`````text
      state.allSnapshot = snapshot;
      state.stale = false;
      $('live-line').hidden = false;
      $('error').hidden = true;
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1076-1081 at the base; the nearest definition above the change is `refresh` (line 1056). OLD has 6 lines, NEW has 10 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
      clearTimeout(syncIndicatorTimer);
      $('connection-dot').classList.remove('syncing');
      $('connection-dot').classList.add('offline');
      set('connection', 'Disconnected · last available data shown');
      $('connection').title = 'Connection unavailable · retrying automatically every 3 seconds';
      showError(error, 'Retrying automatically.');
`````

NEW:
`````text
      clearTimeout(syncIndicatorTimer);
      state.stale = true;
      $('next-line').hidden = true;
      // Without contact only the notice shows; after an error answer the page was reached.
      $('live-line').hidden = Boolean(error.lost);
      $('connection-dot').classList.remove('syncing');
      $('connection-dot').classList.add('offline');
      set('connection', 'The dashboard answered with an error · last available data shown');
      $('connection').title = 'Retrying automatically every 3 seconds';
      showError(error, 'Retrying automatically.');
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 25-27 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    <div class="page-heading">
      <div><div class="eyebrow">Local intelligence / observable work</div><h1>Mission control.</h1><div class="connection"><span class="connection-dot" id="connection-dot" aria-hidden="true"><span></span><span></span><span></span></span><span id="connection" role="status">Connecting to run records…</span></div></div>
      <div class="tabs" role="tablist" aria-label="Dashboard view">
`````

NEW:
`````text
    <div class="page-heading">
      <div><div class="eyebrow">Local intelligence / observable work</div><h1>Mission control.</h1><div class="connection" id="live-line"><span class="connection-dot" id="connection-dot" aria-hidden="true"><span></span><span></span><span></span></span><span id="connection" role="status">Connecting to run records…</span></div></div>
      <div class="tabs" role="tablist" aria-label="Dashboard view">
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 30-31 at the base. OLD has 2 lines, NEW has 6 lines.

OLD:
`````text
      </div>
    </div>
`````

NEW:
`````text
      </div>
    </div>
    <div id="next-line" class="next-line" hidden>
      <p id="next-text" role="status"></p>
      <button id="review-newest" type="button">Review the newest</button>
    </div>
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 1-6 at the base. OLD has 6 lines, NEW has 6 lines.

OLD:
`````text
:root{color-scheme:light dark;--canvas:light-dark(#f1f4f8,#0c111b);--surface:light-dark(#fff,#141d2b);--inset:light-dark(#f6f8fb,#101722);--ink:light-dark(#1b2940,#e6eefb);--muted:light-dark(#596b84,#9badc6);--line:light-dark(#dce4ef,#28364b);--accent:light-dark(#087a8c,#63d7e7);--accent-soft:light-dark(#e4f3f6,#19323e);--warning:light-dark(#8c5116,#edbd80);--danger:light-dark(#b03342,#f2a0a9);--radius:12px;--sans:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;--mono:ui-monospace,SFMono-Regular,Consolas,monospace;font:14px/1.5 var(--sans);background:var(--canvas);color:var(--ink)}
:root[data-appearance=light]{color-scheme:light}:root[data-appearance=dark]{color-scheme:dark}
:root[data-theme=orchid]{--accent:light-dark(#7951bd,#c5a0ff);--accent-soft:light-dark(#efe9f9,#302640)}
:root[data-theme=terminal]{--accent:light-dark(#367238,#a3e76e);--accent-soft:light-dark(#e9f2df,#293724)}
*{box-sizing:border-box}body{margin:0}button,select{font:inherit;color:inherit}button{cursor:pointer}button:focus-visible,select:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:4px}button,select{min-height:36px}button:disabled{cursor:default}a{color:inherit}h1,h2,h3,p{margin:0}h1{font-size:32px;line-height:1.2;letter-spacing:-1.2px;font-weight:600;margin:9px 0 12px}h2{font-size:20px;line-height:1.4;letter-spacing:-.4px;font-weight:600;overflow-wrap:anywhere}h3{font-size:14px;font-weight:600;letter-spacing:-.2px}pre,code{font-family:var(--mono);font-size:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.8}button,select{border:1px solid var(--line);border-radius:6px;background:var(--surface)}[hidden]{display:none!important}
.app-header{display:flex;align-items:center;flex-wrap:wrap;gap:22px;padding:19px max(24px,calc((100vw - 1300px)/2));background:var(--surface);border-bottom:1px solid var(--line)}.brand{display:flex;align-items:center;gap:10px;font-size:25px;font-weight:650;letter-spacing:-1.4px;text-decoration:none}.brand-mark{display:grid;place-items:center;width:34px;height:34px;background:var(--accent-soft);border:1px solid color-mix(in srgb,var(--accent) 25%,transparent);color:var(--accent);border-radius:8px;font:500 20px var(--mono);letter-spacing:-4px;padding-right:4px}.brand-period{color:var(--accent)}.eyebrow{font:10px/1.5 var(--mono);color:var(--muted);letter-spacing:1.2px;text-transform:uppercase}.preferences{display:flex;gap:14px;margin-left:auto;flex-wrap:wrap}.preferences label{display:flex;align-items:center;gap:8px;font-size:11px;color:var(--muted)}.preferences select{font-size:12px;padding:4px 8px;background:var(--inset);color:var(--ink)}main{max-width:1300px;margin:auto;padding:32px 24px 20px}.page-heading{display:flex;justify-content:space-between;align-items:center;gap:24px;margin-bottom:28px;flex-wrap:wrap}.connection{display:flex;align-items:center;gap:7px;font:11px var(--mono);color:var(--muted)}
`````

NEW:
`````text
:root{color-scheme:light dark;--canvas:light-dark(#f1f4f8,#0c111b);--surface:light-dark(#fff,#141d2b);--inset:light-dark(#f6f8fb,#101722);--ink:light-dark(#1b2940,#e6eefb);--muted:light-dark(#596b84,#9badc6);--line:light-dark(#dce4ef,#28364b);--accent:light-dark(#087a8c,#63d7e7);--accent-soft:light-dark(#e4f3f6,#19323e);--warning:light-dark(#8c5116,#edbd80);--danger:light-dark(#b03342,#f2a0a9);--radius:12px;--sans:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;--mono:ui-monospace,SFMono-Regular,Consolas,monospace;font:100%/1.5 var(--sans);background:var(--canvas);color:var(--ink)}
:root[data-appearance=light]{color-scheme:light}:root[data-appearance=dark]{color-scheme:dark}
:root[data-theme=orchid]{--accent:light-dark(#7951bd,#c5a0ff);--accent-soft:light-dark(#efe9f9,#302640)}
:root[data-theme=terminal]{--accent:light-dark(#367238,#a3e76e);--accent-soft:light-dark(#e9f2df,#293724)}
*{box-sizing:border-box}body{margin:0;font-size:.875rem}button,select{font:inherit;color:inherit}button{cursor:pointer}button:focus-visible,select:focus-visible,summary:focus-visible,a:focus-visible{outline:2px solid var(--accent);outline-offset:4px}button,select{min-height:36px}button:disabled{cursor:default}a{color:inherit}h1,h2,h3,p{margin:0}h1{font-size:32px;line-height:1.2;letter-spacing:-1.2px;font-weight:600;margin:9px 0 12px}h2{font-size:20px;line-height:1.4;letter-spacing:-.4px;font-weight:600;overflow-wrap:anywhere}h3{font-size:14px;font-weight:600;letter-spacing:-.2px}pre,code{font-family:var(--mono);font-size:12px}pre{white-space:pre-wrap;overflow-wrap:anywhere;line-height:1.8}button,select{border:1px solid var(--line);border-radius:6px;background:var(--surface)}[hidden]{display:none!important}
.app-header{display:flex;align-items:center;flex-wrap:wrap;gap:22px;padding:19px max(24px,calc((100vw - 1300px)/2));background:var(--surface);border-bottom:1px solid var(--line)}.brand{display:flex;align-items:center;gap:10px;font-size:25px;font-weight:650;letter-spacing:-1.4px;text-decoration:none}.brand-mark{display:grid;place-items:center;width:34px;height:34px;background:var(--accent-soft);border:1px solid color-mix(in srgb,var(--accent) 25%,transparent);color:var(--accent);border-radius:8px;font:500 20px var(--mono);letter-spacing:-4px;padding-right:4px}.brand-period{color:var(--accent)}.eyebrow{font:10px/1.5 var(--mono);color:var(--muted);letter-spacing:1.2px;text-transform:uppercase}.preferences{display:flex;gap:14px;margin-left:auto;flex-wrap:wrap}.preferences label{display:flex;align-items:center;gap:8px;font-size:11px;color:var(--muted)}.preferences select{font-size:12px;padding:4px 8px;background:var(--inset);color:var(--ink)}main{max-width:1300px;margin:auto;padding:32px 24px 20px}.page-heading{display:flex;justify-content:space-between;align-items:center;gap:24px;margin-bottom:28px;flex-wrap:wrap}.connection{display:flex;align-items:center;gap:7px;font:11px var(--mono);color:var(--muted)}
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 123 at the base. OLD has 1 line, NEW has 3 lines.

OLD:
`````text
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:24px}.review-actionable{top:4px;padding:11px}.review-buttons button{padding:8px 10px}.run-filters button{font-size:11px}.run-jump-control select{font-size:16px}.scope-label{font-size:9px}}
`````

NEW:
`````text
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:24px}.review-actionable{top:4px;padding:11px}.review-buttons button{padding:8px 10px}.run-filters button{font-size:11px}.run-jump-control select{font-size:16px}.scope-label{font-size:9px}}
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
#review-newest{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
`````

## PAIR 11
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 124-126 at the base; the nearest definition above the change is `harness` (line 119). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 6 characters: `')]));`.

OLD:
`````text
    'connection', 'run-panel', 'run-loading', 'empty', 'run-task', ...writeControls,
    'worker-time', 'turns', 'verdict', 'worker-time-note', 'verdict-note']
    .map(id => [id, new Element(id === 'repository' ? 'select' : 'div')]));
`````

NEW:
`````text
    'connection', 'run-panel', 'run-loading', 'empty', 'run-task', ...writeControls,
    'worker-time', 'turns', 'verdict', 'worker-time-note', 'verdict-note', 'next-line', 'next-text', 'review-newest']
    .map(id => [id, new Element(id === 'repository' ? 'select' : 'div')]));
`````

## PAIR 12
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 480-482 at the base; the nearest definition above the change is `refreshAgainst` (line 475). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 6 characters: `')]));`.

OLD:
`````text
  assert.ok(start !== -1 && apiEnd > start && refreshEnd > refreshStart, 'the actual refresh must exist');
  const nodes = Object.fromEntries(['error', 'connection', 'connection-dot']
    .map(id => [id, new Element('div')]));
`````

NEW:
`````text
  assert.ok(start !== -1 && apiEnd > start && refreshEnd > refreshStart, 'the actual refresh must exist');
  const nodes = Object.fromEntries(['error', 'connection', 'connection-dot', 'next-line', 'live-line']
    .map(id => [id, new Element('div')]));
`````

## PAIR 13
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 114-115 at the base; the nearest definition above the change is `slugs` (line 114). OLD has 2 lines, NEW has 5 lines.

OLD:
`````text
function slugs(ui) { return ui.nodes['run-list'].children.map(node => node.dataset.slug); }
function jumpValues(ui) { return ui.nodes['run-jump'].children.map(node => node.value).filter(Boolean); }
`````

NEW:
`````text
function slugs(ui) { return ui.nodes['run-list'].children.map(node => node.dataset.slug).filter(Boolean); }
function jumpOptions(ui) {
  return ui.nodes['run-jump'].children.flatMap(node => node.tagName === 'OPTGROUP' ? node.children : [node]);
}
function jumpValues(ui) { return jumpOptions(ui).map(node => node.value).filter(Boolean); }
`````

## PAIR 14
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 159-161 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
  assert.equal(ui.nodes['run-jump'].value, '');
  const placeholder = ui.nodes['run-jump'].children.find(node => node.value === '');
  assert.ok(placeholder, 'an outside-filter selection needs a neutral jump option');
`````

NEW:
`````text
  assert.equal(ui.nodes['run-jump'].value, '');
  const placeholder = jumpOptions(ui).find(node => node.value === '');
  assert.ok(placeholder, 'an outside-filter selection needs a neutral jump option');
`````

## PAIR 15
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 179-181 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
  ui.render();
  const options = [...ui.nodes['run-jump'].children];
  assert.ok(options.length > 0, 'the jump selector must have options to retain');
`````

NEW:
`````text
  ui.render();
  const options = jumpOptions(ui);
  assert.ok(options.length > 0, 'the jump selector must have options to retain');
`````

## PAIR 16
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 185-187 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  ui.render();
  assert.deepEqual(ui.nodes['run-jump'].children, options);
  assert.equal(ui.nodes['run-jump'].mutations, mutations);
`````

NEW:
`````text
  ui.render();
  assert.deepEqual(jumpOptions(ui), options);
  assert.equal(ui.nodes['run-jump'].mutations, mutations);
`````

## PAIR 17
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 198-200 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  ui.render();
  const choices = ui.nodes['run-jump'].children.filter(node => node.value);
  assert.equal(new Set(choices.map(node => node.textContent)).size, 2);
`````

NEW:
`````text
  ui.render();
  const choices = jumpOptions(ui).filter(node => node.value);
  assert.equal(new Set(choices.map(node => node.textContent)).size, 2);
`````

## PAIR 18
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 206-208 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  ui.render();
  const pending = ui.nodes['run-jump'].children.find(node => node.value === 'pending');
  ui.nodes['run-jump'].value = 'pending';
`````

NEW:
`````text
  ui.render();
  const pending = jumpOptions(ui).find(node => node.value === 'pending');
  ui.nodes['run-jump'].value = 'pending';
`````

## PAIR 19
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 211-213 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
  ui.render();
  assert.equal(ui.nodes['run-jump'].children.find(node => node.value === 'pending'), pending);
  assert.equal(ui.nodes['run-jump'].value, 'pending');
`````

NEW:
`````text
  ui.render();
  assert.equal(jumpOptions(ui).find(node => node.value === 'pending'), pending);
  assert.equal(ui.nodes['run-jump'].value, 'pending');
`````

## PAIR 20
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 224-226 at the base; the nearest definition above the change is `jumpValues` (line 115). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 4 characters: `'));`.

OLD:
`````text
  assert.equal(pending.children[0].textContent, 'Review <script>literal</script> changes');
  const jump = ui.nodes['run-jump'].children.find(node => node.value === 'pending');
  assert.ok(jump.textContent.includes('Review <script>literal</script> changes'));
`````

NEW:
`````text
  assert.equal(pending.children[0].textContent, 'Review <script>literal</script> changes');
  const jump = jumpOptions(ui).find(node => node.value === 'pending');
  assert.ok(jump.textContent.includes('Review <script>literal</script> changes'));
`````

## PAIR 21
FILE: tests/dashboard_list.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {test} = require('node:test');
const {assets, openPage, run} = require('./dashboard_page.cjs');

const waiting = (more = {}) => ({runs: [run('new'), run('old', 1)], summary: {total: 2, awaiting_review: 2}, ...more});

test('the top line counts what runs and what waits, and Review the newest opens the newest waiting run', async () => {
  const runs = [run('live', 0, {status: 'running', activity_state: 'running', needs_review: false, review_eligible: false}),
    run('new'), run('old', 1)];
  const page = await openPage({runs, summary: {total: 3, active: 1, awaiting_review: 2}});
  assert.equal(page.$('next-line').hidden, false);
  const html = fs.readFileSync(path.join(assets, 'index.html'), 'utf8');
  assert.ok(html.indexOf('id="next-line"') < html.indexOf('class="repository-scope"'), 'it stands above the repository choice');
  assert.equal(page.$('next-text').textContent, '1 run is working. 2 runs are waiting for review.');
  page.$('outcomes-tab').click();
  page.$('filter-active').click();
  page.$('review-newest').click();
  await page.settle();
  assert.equal(page.$('run-slug').textContent, 'new');
  assert.equal(page.$('activity-view').hidden, false);
});

test('with nothing waiting the top line has no button', async () => {
  const page = await openPage({runs: [run('done', 0, {verdict: 'accept', needs_review: false})], summary: {total: 1}});
  assert.equal(page.$('next-text').textContent, 'Nothing is running. No run is waiting for review.');
  assert.equal(page.$('review-newest').hidden, true);
});

test('lost contact leaves only the notice; an error answer keeps a status line that does not say disconnected', async () => {
  const server = waiting();
  const page = await openPage(server);
  const hidden = () => ['next-line', 'live-line', 'error'].map(id => page.$(id).hidden);
  server.lost = true;
  await page.refresh();
  assert.deepEqual(hidden(), [true, true, false]);
  Object.assign(server, {lost: false, error: 'Run records could not be read'});
  await page.refresh();
  assert.deepEqual(hidden(), [true, false, false]);
  assert.equal(page.$('connection').textContent, 'The dashboard answered with an error · last available data shown');
  server.error = null;
  await page.refresh();
  assert.deepEqual(hidden(), [false, false, true]);
});

test('after an error answer or lost contact, choosing another repository claims nothing new', async () => {
  const repositories = ['/projects/atlas', '/projects/ledger'].map(repo => ({repo, summary: {total: 1}, models: []}));
  for (const [failure, hidden] of [['error', false], ['lost', true]]) {
    const server = {runs: [run('one'), run('two', 0, {repo: '/projects/ledger'})], summary: {total: 2}, repositories};
    const page = await openPage(server);
    server[failure] = 'Run records could not be read';
    await page.refresh();
    const said = page.$('connection').textContent;
    page.$('repository').value = 'repo:/projects/ledger';
    page.$('repository').listeners.change();
    await page.settle();
    assert.deepEqual(['next-line', 'live-line'].map(id => page.$(id).hidden), [true, hidden], failure);
    assert.equal(page.$('connection').textContent, said, failure);
    assert.match(said, /answered with an error/);
  }
});
`````

## PAIR 22
FILE: tests/dashboard_page.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
// The whole page in Node: the real scripts over a small DOM, the runs handed in.
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const assets = path.join(__dirname, '../dirtywork/dashboard_assets');
const read = name => fs.readFileSync(path.join(assets, name), 'utf8');

class Node {
  constructor(tag, document) {
    this.tagName = tag.toUpperCase(); this.ownerDocument = document; this.children = []; this.parentNode = null;
    this.dataset = {}; this.style = {}; this.attributes = {}; this.listeners = {};
    this.className = ''; this.hidden = false; this.disabled = false; this.value = ''; this.writes = 0; this._text = '';
    const names = () => this.className.split(' ').filter(Boolean);
    const keep = list => { this.className = list.join(' '); };
    this.classList = {
      contains: name => names().includes(name),
      add: name => keep([...new Set([...names(), name])]),
      remove: name => keep(names().filter(other => other !== name)),
      toggle: (name, on = !names().includes(name)) => this.classList[on ? 'add' : 'remove'](name),
    };
  }
  get textContent() { return this._text + this.children.map(child => child.textContent).join(''); }
  set textContent(value) { this.replaceChildren(); this._text = String(value ?? ''); this.writes++; }
  get firstChild() { return this.children[0] || null; }
  get nextSibling() { return this.parentNode?.children[this.parentNode.children.indexOf(this) + 1] || null; }
  remove() {
    this.parentNode?.children.splice(this.parentNode.children.indexOf(this), 1);
    this.parentNode = null;
  }
  insertBefore(node, before) {
    node.remove();
    this.children.splice(before ? this.children.indexOf(before) : this.children.length, 0, node);
    node.parentNode = this;
    return node;
  }
  append(...nodes) { for (const node of nodes) this.insertBefore(node, null); }
  replaceChildren(...nodes) {
    for (const child of [...this.children]) child.remove();
    this._text = ''; this.append(...nodes);
  }
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  removeAttribute(name) { delete this.attributes[name]; }
  addEventListener(name, listener) { this.listeners[name] = listener; }
  querySelectorAll(selector) {
    const [, tag, className, attribute, , value] = selector.match(/^(\w+)?(?:\.([\w-]+))?(?:\[([\w-]+)(="([^"]*)")?\])?$/) || [];
    const data = attribute?.startsWith('data-') && attribute.slice(5);
    const found = node => (!tag || node.tagName === tag.toUpperCase()) && (!className || node.classList.contains(className)) &&
      (!attribute || (value === undefined ? node[attribute] : data ? node.dataset[data] : node[attribute]) === (value ?? true));
    return this.children.flatMap(child => [...(found(child) ? [child] : []), ...child.querySelectorAll(selector)]);
  }
  querySelector(selector) { return this.querySelectorAll(selector)[0] || null; }
  closest() { return null; }
  contains(node) { return node === this || this.children.some(child => child.contains(node)); }
  focus() { this.ownerDocument.activeElement = this; }
  scrollIntoView() { this.ownerDocument.scrolled = this; }
  getBoundingClientRect() { return {top: 0, bottom: 0, left: 0}; }
  click() { return this.listeners.click?.({target: this}); }
}

const settle = () => new Promise(resolve => setImmediate(resolve));

// The next refresh reads `server.runs` and `server.summary`; `server.lost` gives no answer, `server.error` an error answer.
async function openPage(server) {
  const nodes = new Map();
  const listeners = {};
  const document = {hidden: false, activeElement: null, listeners,
    createElement: tag => new Node(tag, document),
    getElementById: id => nodes.get(id) || null,
    querySelectorAll: () => [],
    hasFocus: () => true,
    addEventListener: (name, listener) => { listeners[name] = listener; }};
  document.body = new Node('body', document);
  document.documentElement = new Node('html', document);
  for (const [, tag, rest] of read('index.html').matchAll(/<(\w+)([^>]*\sid="[^"]*"[^>]*)>/g)) {
    const node = new Node(tag, document);
    node.id = rest.match(/\sid="([^"]*)"/)[1];
    node.hidden = /\shidden(\s|$)/.test(rest);
    node.disabled = /\sdisabled(\s|$)/.test(rest);
    node.className = rest.match(/\sclass="([^"]*)"/)?.[1] || '';
    nodes.set(node.id, node);
  }
  const summary = {total: 0, active: 0, awaiting_review: 0, demos_without_verdict: 0, cleanup: 0, rejected: 0, ...server.summary};
  const answer = url => {
    if (server.lost) return Promise.reject(new TypeError('Failed to fetch'));
    if (server.error) return Promise.resolve({ok: false, status: 500, json: async () => ({error: server.error})});
    const slug = url.match(/^\/api\/runs\/([^/]+)$/)?.[1];
    const body = slug ? {warnings: [], activity: [], ...server.runs.find(run => run.slug === decodeURIComponent(slug))}
      : {runs: server.runs, repositories: server.repositories || [], models: [], warnings: [], task_type_options: [], csrf_token: 'token',
        updated_at: new Date().toISOString(), runs_dir: '/runs', summary: {...summary, ...server.summary}};
    return Promise.resolve({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(body))});
  };
  const stored = new Map(Object.entries(server.stored || {}));
  const storage = {getItem: key => stored.get(key) ?? null, setItem: (key, value) => stored.set(key, String(value)),
    removeItem: key => stored.delete(key)};
  const intervals = [];
  const context = vm.createContext({document, console, Intl, Date, AbortSignal, encodeURIComponent,
    fetch: url => answer(url), localStorage: storage, sessionStorage: storage, innerWidth: 1320, innerHeight: 900,
    addEventListener: () => {}, matchMedia: () => ({matches: false}), setTimeout: () => 0, clearTimeout: () => {},
    setInterval: listener => intervals.push(listener)});
  context.window = context;
  for (const script of ['wopr.js', 'presentation.js', 'app.js']) vm.runInContext(read(script), context);
  await settle();
  const $ = id => document.getElementById(id);
  return {$, document, refresh: async () => { for (const tick of intervals) tick(); await settle(); },
    rows: () => $('run-list').children.filter(node => node.dataset.slug),
    choose: async slug => { $('run-list').children.find(node => node.dataset.slug === slug).click(); await settle(); }, settle};
}

// A run as the server lists it; `days` counts back from today.
function run(slug, days = 0, more = {}) {
  const started = new Date();
  started.setDate(started.getDate() - days);
  started.setHours(12, 0, 0, 0);
  return {slug, task: `Task ${slug}.`, status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: true,
    verdict: null, model: 'qwen', repo: '/projects/atlas', worktree: `/projects/atlas/.worktrees/${slug}`, branch: `dirtywork/${slug}`,
    started: started.toISOString(), duration_s: 95, ...more};
}

module.exports = {assets, openPage, run};
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/dashboard_list.test.cjs', 'tests/dashboard_page.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_list.test.cjs tests/dashboard_repository_controller.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 38, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B4: the run list is grouped by day and shows how each run ended

~~~~~~~~text
Dashboard change 2, brief B4 (the run list is grouped by day and shows how each run ended). Briefs B1 to B3 are already in this tree. The run list and the run menu get day headings, start times and status labels. All runs of today and yesterday are listed, and the row, the run itself and the menu take their words from the same functions. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_list.test.cjs`, `tests/dashboard_selection.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
6 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 111-122 at the base; the nearest definition above the change is `remember` (line 43). OLD has 12 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
  const words = value => String(value || 'Unknown').replaceAll('_', ' ');
  function label(run) {
    if (run.verdict === 'accept') return 'Accepted';
    if (run.verdict === 'reject') return 'Rejected';
    if (run.verdict === 'cleanup') return 'Cleanup';
    if (run.resumed_by) return `Superseded by ${run.resumed_by}`;
    if (run.review_in_progress) return 'In review';
    if (run.activity_state === 'inactive') return 'Inactive · process stopped';
    if (run.activity_state === 'unconfirmed') return 'Running · unconfirmed';
    return words(run.status);
  }
  function element(tag, className, content) {
`````

NEW:
`````text
  const words = value => String(value || 'Unknown').replaceAll('_', ' ');
  function element(tag, className, content) {
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 127-131 at the base; the nearest definition above the change is `element` (line 122). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
  }
  // Writing unchanged text would drop the reader's text selection on every refresh.
  function set(id, value) {
    const node = $(id), text = String(value ?? '');
    if (node.textContent !== text) node.textContent = text;
`````

NEW:
`````text
  }
  function set(id, value) { put($(id), value); }
  // Writing unchanged text would drop the reader's text selection on every refresh.
  function put(node, value) {
    const text = String(value ?? '');
    if (node.textContent !== text) node.textContent = text;
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 142-143 at the base; the nearest definition above the change is `replaceRows` (line 140). OLD has 2 lines, NEW has 29 lines.

OLD:
`````text
    if (changed(list, items)) list.replaceChildren(...items.map(row));
  }
`````

NEW:
`````text
    if (changed(list, items)) list.replaceChildren(...items.map(row));
  }
  // Children that stay are not moved or made again, for the same reason.
  function keyedChildren(parent, keys, make) {
    const key = node => node.dataset.key || '';
    const wanted = new Set(keys);
    for (const child of [...parent.children]) if (!wanted.has(key(child))) child.remove();
    const kept = new Map([...parent.children].map(child => [key(child), child]));
    return keys.map((name, index) => {
      let node = kept.get(name);
      if (!node) { node = make(index); node.dataset.key = name; }
      if (parent.children[index] !== node) parent.insertBefore(node, parent.children[index] || null);
      return node;
    });
  }
  // The status words of a run: for its row, its header and its menu entry.
  const statusStates = run => [presentation.reviewState(run), presentation.ending(run)];
  const statusWords = run => statusStates(run).filter(Boolean).map(status => status.text).join(' · ');
  function chips(container, run) {
    const states = statusStates(run);
    if (!changed(container, states)) return;
    container.replaceChildren(...states.map((status, index) => {
      if (!status) return null;
      const node = element('span', index ? 'chip' : 'chip review-chip', status.text);
      node.dataset.tone = status.tone;
      node.title = status.stored;
      return node;
    }).filter(Boolean));
  }
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 563-582 at the base; the nearest definition above the change is `renderList` (line 551). OLD has 20 lines, NEW has 16 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    const jumpKeys = new Set(['', ...runs.map(run => run.slug)]);
    for (const option of [...jump.children]) if (!jumpKeys.has(option.value)) option.remove();
    let previousOption = [...jump.children].find(option => option.value === '');
    if (!previousOption) {
      previousOption = element('option'); previousOption.value = '';
      jump.insertBefore(previousOption, jump.firstChild);
    }
    // The page ships this entry as "Loading runs…".
    const prompt = 'Select a run…';
    if (previousOption.textContent !== prompt) previousOption.textContent = prompt;
    for (const run of runs) {
      let option = [...jump.children].find(option => option.value === run.slug);
      if (!option) { option = element('option'); option.value = run.slug; }
      const title = `${presentation.taskTitle(run.task, run.slug)} · ${label(run)} · ${run.slug}`;
      if (option.textContent !== title) option.textContent = title;
      const next = previousOption.nextSibling;
      if (next !== option) jump.insertBefore(option, next);
      previousOption = option;
    }
    const selectedInScope = runs.some(run => run.slug === state.selected);
`````

NEW:
`````text
    const jumpKeys = new Set(['', ...runs.map(run => run.slug)]);
    const days = byDay(runs);
    const option = value => { const node = element('option'); node.value = value; return node; };
    const [prompt, ...groups] = keyedChildren(jump, ['', ...days.map(([day]) => 'day:' + day)],
      index => index ? element('optgroup') : option(''));
    // The page ships this entry as "Loading runs…".
    put(prompt, 'Select a run…');
    days.forEach(([day, dayRuns], group) => {
      groups[group].label = day;
      keyedChildren(groups[group], dayRuns.map(run => run.slug), index => option(dayRuns[index].slug))
        .forEach((node, index) => {
          const run = dayRuns[index];
          put(node, `${presentation.listWhen(run.started)} · ${presentation.taskTitle(run.task, run.slug)} · ${statusWords(run)} · ${run.slug}`);
        });
    });
    const selectedInScope = runs.some(run => run.slug === state.selected);
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 588-619 at the base; the nearest definition above the change is `renderList` (line 551). OLD has 32 lines, NEW has 12 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    jump.disabled = !runs.length;
    const list = $('run-list');
    const desired = runs.slice(0, state.limit);
    if (state.selected && !desired.some(run => run.slug === state.selected)) {
      const selected = runs.find(run => run.slug === state.selected);
      if (selected) desired.unshift(selected);
    }
    const keep = new Set(desired.map(run => run.slug));
    for (const child of [...list.children]) if (!keep.has(child.dataset.slug)) child.remove();
    let previous = null;
    for (const run of desired) {
      let button = [...list.children].find(child => child.dataset.slug === run.slug);
      if (!button) {
        button = element('button', 'run-choice');
        button.type = 'button';
        button.dataset.slug = run.slug;
        button.append(element('span', 'run-choice-title'), element('span', 'run-choice-meta'), element('span', 'run-choice-model'), element('span', 'run-choice-slug'), element('span', 'run-choice-context'));
        button.addEventListener('click', () => selectRun(run.slug));
      }
      button.setAttribute('aria-pressed', String(run.slug === state.selected));
      button.children[0].textContent = presentation.taskTitle(run.task, run.slug);
      button.children[1].textContent = `${label(run)} · ${duration(run.duration_s)}`;
      button.children[2].textContent = run.model || 'Unknown model';
      button.children[3].textContent = run.slug;
      button.children[4].textContent = `${presentation.repositoryName(run.repo)} · ${run.branch || 'Branch not recorded'}`;
      button.children[4].title = [run.repo, run.worktree, run.branch].filter(Boolean).join('\n');
      const next = previous ? previous.nextSibling : list.firstChild;
      if (next !== button) list.insertBefore(button, next);
      previous = button;
    }
    $('more-runs').hidden = runs.length <= state.limit;
    $('no-matches').hidden = runs.length > 0 && selectedInScope;
`````

NEW:
`````text
    jump.disabled = !runs.length;
    // All of today and yesterday is listed, and a selected run further down in its place.
    const recent = new Set(days.filter(([day]) => day === 'Today' || day === 'Yesterday').flatMap(([, dayRuns]) => dayRuns));
    const listed = new Set(runs.filter((run, index) => index < state.limit || recent.has(run)));
    const shown = byDay(runs.filter(run => listed.has(run) || run.slug === state.selected));
    const rows = shown.flatMap(([day, dayRuns]) => [day, ...dayRuns]);
    keyedChildren($('run-list'), rows.map(row => typeof row === 'string' ? 'day:' + row : row.slug),
      index => typeof rows[index] === 'string' ? dayHeading(rows[index]) : runRow(rows[index].slug))
      .forEach((node, index) => { if (typeof rows[index] !== 'string') fillRow(node, rows[index]); });
    $('more-runs').dataset.listed = listed.size;
    $('more-runs').hidden = rows.length - shown.length >= runs.length;
    $('no-matches').hidden = runs.length > 0 && selectedInScope;
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 622-623 at the base; the nearest definition above the change is `renderList` (line 551). OLD has 2 lines, NEW has 34 lines.

OLD:
`````text
      ? 'No active workers right now.' : state.runScope === 'review' ? 'No runs are waiting for review.' : 'No saved runs yet.');
  }
`````

NEW:
`````text
      ? 'No active workers right now.' : state.runScope === 'review' ? 'No runs are waiting for review.' : 'No saved runs yet.');
  }
  // Days in the order of the runs: [[heading, runs], …].
  function byDay(runs) {
    const now = new Date(), days = new Map();
    for (const run of runs) {
      const day = presentation.dayGroup(run.started, now);
      if (!days.has(day)) days.set(day, []);
      days.get(day).push(run);
    }
    return [...days];
  }
  function dayHeading(day) {
    const heading = element('h4', 'day-heading', day);
    heading.setAttribute('aria-level', '3');
    return heading;
  }
  function runRow(slug) {
    const button = element('button', 'run-choice');
    button.type = 'button';
    button.dataset.slug = slug;
    button.append(...['title', 'meta', 'state', 'model'].map(part => element('span', 'run-choice-' + part)));
    button.addEventListener('click', () => selectRun(slug));
    return button;
  }
  function fillRow(button, run) {
    button.setAttribute('aria-pressed', String(run.slug === state.selected));
    const [title, meta, status, model] = button.children;
    put(title, presentation.taskTitle(run.task, run.slug));
    put(meta, `${presentation.listWhen(run.started)} · ${duration(run.duration_s)}`);
    chips(status, run);
    put(model, `${run.model || 'Unknown model'} · ${presentation.repositoryName(run.repo)}`);
    button.title = [run.slug, run.repo, run.worktree, run.branch].filter(Boolean).join('\n');
  }
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 634-636 at the base; the nearest definition above the change is `renderList` (line 551). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 4 characters: `']];`.

OLD:
`````text
  });
  $('more-runs').addEventListener('click', () => { state.limit += 20; renderList(); });
  const timelineLanes = [['lifecycle', 'Run'], ['model', 'Model'], ['tools', 'Tools'], ['harness', 'Harness'], ['verify', 'Verify']];
`````

NEW:
`````text
  });
  $('more-runs').addEventListener('click', () => { state.limit = Number($('more-runs').dataset.listed) + 20; renderList(); });
  const timelineLanes = [['lifecycle', 'Run'], ['model', 'Model'], ['tools', 'Tools'], ['harness', 'Harness'], ['verify', 'Verify']];
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 870-878 at the base; the nearest definition above the change is `renderDetail` (line 850). OLD has 9 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    set('run-branch', run.branch || 'Not recorded');
    set('run-status', label(run));
    setTone('verdict', run.verdict === 'reject');
    setTone('verification', run.verify?.passed === false);
    // While the run is going, a failed check round is not yet its final check.
    setTone('run-status', run.verdict === 'reject' ||
      (!run.verdict && run.status !== 'running' && run.verify?.passed === false));
    $('run-status').classList.toggle('warning', run.verdict === 'reject' || ['inactive', 'unconfirmed', 'unknown'].includes(run.activity_state) || !['running', 'completed'].includes(run.status));
    const verification = run.verify?.passed === true ? 'Passed' : run.verify?.passed === false ? 'Failed' : 'Not recorded';
`````

NEW:
`````text
    set('run-branch', run.branch || 'Not recorded');
    chips($('run-status'), run);
    setTone('verdict', run.verdict === 'reject');
    setTone('verification', run.verify?.passed === false);
    const verification = run.verify?.passed === true ? 'Passed' : run.verify?.passed === false ? 'Failed' : 'Not recorded';
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 60-62 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        <aside class="panel recent-panel" aria-label="Run selection">
          <div class="section-head"><h3 data-help="runs">Runs</h3><span id="run-count" class="secondary mono">0 records</span></div>
          <div class="run-filters" role="group" aria-label="Filter runs">
`````

NEW:
`````text
        <aside class="panel recent-panel" aria-label="Run selection">
          <div class="section-head"><h3 data-help="runs" aria-level="2">Runs</h3><span id="run-count" class="secondary mono">0 records</span></div>
          <div class="run-filters" role="group" aria-label="Filter runs">
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 71-73 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        <article class="panel run-detail" id="run-panel" aria-label="Selected run">
          <div class="section-head"><span class="run-identifier"><span class="eyebrow" id="run-slug">Selected run</span><span data-help="selected-run"></span></span><span id="run-status" class="badge">—</span></div>
          <div id="wopr-run-status" role="status" aria-live="polite" aria-atomic="true"></div>
`````

NEW:
`````text
        <article class="panel run-detail" id="run-panel" aria-label="Selected run">
          <div class="section-head"><span class="run-identifier"><span class="eyebrow" id="run-slug">Selected run</span><span data-help="selected-run"></span></span><span id="run-status" class="chips"></span></div>
          <div id="wopr-run-status" role="status" aria-live="polite" aria-atomic="true"></div>
`````

## PAIR 11
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 12-15 at the base. OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
.connection-dot.offline>span{background:var(--warning);opacity:.7;box-shadow:none;animation:none}
.tabs{display:flex;background:color-mix(in srgb,var(--muted) 9%,var(--canvas));padding:4px;border-radius:8px;gap:3px}.tabs button{border:0;background:transparent;font-size:12px;padding:7px 15px}.tabs button[aria-selected=true]{background:var(--surface);box-shadow:0 1px 4px light-dark(#1c304a14,#00000030)}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:22px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:var(--radius);background:linear-gradient(130deg,color-mix(in srgb,var(--accent) 4%,var(--surface)),var(--surface));position:relative;display:flex;flex-direction:column;min-width:0}.metric::after{content:"";position:absolute;top:22px;right:20px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}.metric strong{font-size:33px;line-height:1.3;font-weight:500;letter-spacing:-1.2px;margin:9px 0 7px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.secondary{font-size:11px;color:var(--muted)}.mono{font-family:var(--mono)}.activity-layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(270px,1fr);gap:20px;align-items:start}.outcomes-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:20px}.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:23px;min-width:0;box-shadow:0 5px 18px light-dark(#1b2c4a04,#0000000a)}.section-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:15px}.section-head>.eyebrow{overflow-wrap:anywhere;min-width:0}.run-detail h2{margin:15px 0 8px}.badge{font:10px/1.5 var(--mono);padding:4px 8px;background:var(--accent-soft);color:var(--accent);border:1px solid color-mix(in srgb,var(--accent) 20%,transparent);border-radius:5px;white-space:nowrap}.badge.warning{color:var(--warning);background:color-mix(in srgb,var(--warning) 8%,var(--surface));border-color:color-mix(in srgb,var(--warning) 20%,transparent)}.stages{display:flex;gap:7px;margin:26px 0 22px}.stages>div{flex:1;font:10px var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.stages span{display:block;height:4px;border-radius:2px;background:var(--line);margin-bottom:9px}.stages span.recorded{background:var(--accent)}.stages span.failed{background:var(--warning)}.evidence-strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.evidence-strip>div{display:flex;flex-direction:column;gap:8px;min-width:0}.evidence-strip .eyebrow{font-size:9px;letter-spacing:.5px}.evidence-strip strong{font:12px/1.6 var(--mono);overflow-wrap:anywhere}.activity-heading{margin-top:22px;margin-bottom:10px}.activity-log{background:var(--inset);border:1px solid var(--line);border-radius:8px;padding:8px 13px}.log-row{padding:9px 0;border-bottom:1px solid var(--line)}.log-row:last-child{border-bottom:0}.log-summary{display:flex;align-items:baseline;gap:9px;font:11px/1.8 var(--mono);overflow-wrap:anywhere}.log-time{color:var(--muted);font-variant-numeric:tabular-nums;min-width:44px}.log-event{color:var(--accent)}.log-target{overflow-wrap:anywhere;min-width:0}.log-row summary{font:11px/1.8 var(--mono);color:var(--muted);margin:4px 0;cursor:pointer}.log-row pre{font-size:11px;margin:8px 0}.activity-log>.secondary{padding:12px 0}.run-list{display:flex;flex-direction:column;gap:5px}.run-choice{display:block;width:100%;text-align:left;border:1px solid transparent;background:transparent;padding:12px 11px;border-radius:7px}.run-choice:hover{background:var(--inset)}.run-choice[aria-pressed=true]{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 18%,transparent)}.run-choice-title{font-size:13px;display:block;font-weight:500;overflow-wrap:anywhere}.run-choice-meta{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:6px 0;font:10px/1.7 var(--mono);color:var(--muted);flex-wrap:wrap}.run-choice-model{display:block;font:10px var(--mono);color:var(--muted);overflow-wrap:anywhere}.secondary-button{font-size:12px;padding:8px 12px;background:var(--inset);margin-top:12px}.funnel-row{display:grid;grid-template-columns:90px minmax(30px,1fr) 35px;gap:12px;align-items:center;margin:23px 0;font-size:12px}.funnel-row>strong{font:12px var(--mono);text-align:right}.funnel-track{height:8px;background:var(--line);border-radius:3px;overflow:hidden}.funnel-fill{height:100%;background:var(--accent);border-radius:3px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin-top:13px;font-size:12px}th{text-align:left;color:var(--muted);font-weight:400;font-size:10px}td,th{padding:14px 8px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}td:first-child{max-width:220px}td:not(:first-child){font:11px var(--mono);font-variant-numeric:tabular-nums}td small{display:block;color:var(--muted);margin-top:4px}table+p{margin-top:16px}.notice{padding:13px 16px;background:var(--accent-soft);border:1px solid var(--line);border-radius:8px;font-size:12px;margin:16px 0;overflow-wrap:anywhere}.notice.error{color:var(--danger);background:color-mix(in srgb,var(--danger) 6%,var(--surface));border-color:color-mix(in srgb,var(--danger) 20%,var(--line))}details:not(.log-row details){font-size:12px;margin-top:16px}summary{cursor:pointer}details pre{padding:12px;background:var(--inset);border:1px solid var(--line);border-radius:6px;max-height:none}.empty-state{padding:46px 24px;text-align:center;border:1px solid var(--line);background:var(--surface);border-radius:var(--radius);margin-bottom:24px}.empty-state h2{font-size:25px;margin:8px 0}.empty-state p{color:var(--muted);margin:8px 0 20px}.empty-state code{display:inline-block;padding:12px;background:var(--inset);border-radius:6px;overflow-wrap:anywhere}footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:24px;font:10px/1.8 var(--mono);color:var(--muted)}footer span{overflow-wrap:anywhere;min-width:0}#lineage{margin-top:16px;overflow-wrap:anywhere}#run-model{overflow-wrap:anywhere}
.run-search-label{display:block;font:10px var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:12px var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.run-choice-slug{display:block;font:9px/1.7 var(--mono);color:var(--muted);margin-top:5px;overflow-wrap:anywhere}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
@media(max-width:800px){.activity-layout,.outcomes-layout{grid-template-columns:1fr}.wordmark-caption{display:none}.run-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.metric{padding:17px}.metric strong{font-size:29px}}
`````

NEW:
`````text
.connection-dot.offline>span{background:var(--warning);opacity:.7;box-shadow:none;animation:none}
.tabs{display:flex;background:color-mix(in srgb,var(--muted) 9%,var(--canvas));padding:4px;border-radius:8px;gap:3px}.tabs button{border:0;background:transparent;font-size:12px;padding:7px 15px}.tabs button[aria-selected=true]{background:var(--surface);box-shadow:0 1px 4px light-dark(#1c304a14,#00000030)}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:22px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:var(--radius);background:linear-gradient(130deg,color-mix(in srgb,var(--accent) 4%,var(--surface)),var(--surface));position:relative;display:flex;flex-direction:column;min-width:0}.metric::after{content:"";position:absolute;top:22px;right:20px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}.metric strong{font-size:33px;line-height:1.3;font-weight:500;letter-spacing:-1.2px;margin:9px 0 7px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.secondary{font-size:11px;color:var(--muted)}.mono{font-family:var(--mono)}.activity-layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(270px,1fr);gap:20px;align-items:start}.outcomes-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:20px}.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:23px;min-width:0;box-shadow:0 5px 18px light-dark(#1b2c4a04,#0000000a)}.section-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:15px}.section-head>.eyebrow{overflow-wrap:anywhere;min-width:0}.run-detail h2{margin:15px 0 8px}.stages{display:flex;gap:7px;margin:26px 0 22px}.stages>div{flex:1;font:10px var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.stages span{display:block;height:4px;border-radius:2px;background:var(--line);margin-bottom:9px}.stages span.recorded{background:var(--accent)}.stages span.failed{background:var(--warning)}.evidence-strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.evidence-strip>div{display:flex;flex-direction:column;gap:8px;min-width:0}.evidence-strip .eyebrow{font-size:9px;letter-spacing:.5px}.evidence-strip strong{font:12px/1.6 var(--mono);overflow-wrap:anywhere}.activity-heading{margin-top:22px;margin-bottom:10px}.activity-log{background:var(--inset);border:1px solid var(--line);border-radius:8px;padding:8px 13px}.log-row{padding:9px 0;border-bottom:1px solid var(--line)}.log-row:last-child{border-bottom:0}.log-summary{display:flex;align-items:baseline;gap:9px;font:11px/1.8 var(--mono);overflow-wrap:anywhere}.log-time{color:var(--muted);font-variant-numeric:tabular-nums;min-width:44px}.log-event{color:var(--accent)}.log-target{overflow-wrap:anywhere;min-width:0}.log-row summary{font:11px/1.8 var(--mono);color:var(--muted);margin:4px 0;cursor:pointer}.log-row pre{font-size:11px;margin:8px 0}.activity-log>.secondary{padding:12px 0}.run-list{display:flex;flex-direction:column;gap:5px}.run-choice{display:block;width:100%;text-align:left;border:1px solid transparent;background:transparent;padding:12px 11px;border-radius:7px}.run-choice:hover{background:var(--inset)}.run-choice[aria-pressed=true]{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 18%,transparent)}.run-choice-title{font-size:13px;display:block;font-weight:500;overflow-wrap:anywhere}.run-choice-meta{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:6px 0;font:10px/1.7 var(--mono);color:var(--muted);flex-wrap:wrap}.run-choice-model{display:block;font:10px var(--mono);color:var(--muted);overflow-wrap:anywhere}.secondary-button{font-size:12px;padding:8px 12px;background:var(--inset);margin-top:12px}.funnel-row{display:grid;grid-template-columns:90px minmax(30px,1fr) 35px;gap:12px;align-items:center;margin:23px 0;font-size:12px}.funnel-row>strong{font:12px var(--mono);text-align:right}.funnel-track{height:8px;background:var(--line);border-radius:3px;overflow:hidden}.funnel-fill{height:100%;background:var(--accent);border-radius:3px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin-top:13px;font-size:12px}th{text-align:left;color:var(--muted);font-weight:400;font-size:10px}td,th{padding:14px 8px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}td:first-child{max-width:220px}td:not(:first-child){font:11px var(--mono);font-variant-numeric:tabular-nums}td small{display:block;color:var(--muted);margin-top:4px}table+p{margin-top:16px}.notice{padding:13px 16px;background:var(--accent-soft);border:1px solid var(--line);border-radius:8px;font-size:12px;margin:16px 0;overflow-wrap:anywhere}.notice.error{color:var(--danger);background:color-mix(in srgb,var(--danger) 6%,var(--surface));border-color:color-mix(in srgb,var(--danger) 20%,var(--line))}details:not(.log-row details){font-size:12px;margin-top:16px}summary{cursor:pointer}details pre{padding:12px;background:var(--inset);border:1px solid var(--line);border-radius:6px;max-height:none}.empty-state{padding:46px 24px;text-align:center;border:1px solid var(--line);background:var(--surface);border-radius:var(--radius);margin-bottom:24px}.empty-state h2{font-size:25px;margin:8px 0}.empty-state p{color:var(--muted);margin:8px 0 20px}.empty-state code{display:inline-block;padding:12px;background:var(--inset);border-radius:6px;overflow-wrap:anywhere}footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:24px;font:10px/1.8 var(--mono);color:var(--muted)}footer span{overflow-wrap:anywhere;min-width:0}#lineage{margin-top:16px;overflow-wrap:anywhere}#run-model{overflow-wrap:anywhere}
.run-search-label{display:block;font:10px var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:12px var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
@media(max-width:800px){.activity-layout,.outcomes-layout{grid-template-columns:1fr}.wordmark-caption{display:none}.run-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.metric{padding:17px}.metric strong{font-size:29px}}
`````

## PAIR 12
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 96-98 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
.repository-control{display:grid;grid-template-columns:auto 24px minmax(0,1fr);align-items:center;gap:8px;min-width:0}.repository-control label{font:11px var(--mono);color:var(--muted)}.repository-control .section-info{margin:0}.repository-control select{width:100%;max-width:100%;min-width:0;padding:7px 10px;background:var(--inset);font:12px var(--mono);text-overflow:ellipsis}.repository-control select:focus-visible{outline:2px solid var(--accent);outline-offset:3px}#repository-context{min-width:0;overflow-wrap:anywhere;line-height:1.7}
.run-location{display:grid;gap:6px;margin:14px 0 0;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.run-location-row{display:grid;grid-template-columns:78px minmax(0,1fr);gap:12px;align-items:baseline;min-width:0}.run-location dt{font-size:11px;color:var(--muted)}.run-location dd{margin:0;min-width:0;font:11px/1.7 var(--mono);color:var(--ink);overflow-wrap:anywhere}.run-choice-context{display:block;margin-top:5px;font:10px/1.7 var(--mono);color:var(--muted);overflow-wrap:anywhere}
.scope-label{font:10px/1.6 var(--mono);color:var(--muted);margin:0 0 10px;letter-spacing:.4px;max-width:100%;overflow-wrap:anywhere}
`````

NEW:
`````text
.repository-control{display:grid;grid-template-columns:auto 24px minmax(0,1fr);align-items:center;gap:8px;min-width:0}.repository-control label{font:11px var(--mono);color:var(--muted)}.repository-control .section-info{margin:0}.repository-control select{width:100%;max-width:100%;min-width:0;padding:7px 10px;background:var(--inset);font:12px var(--mono);text-overflow:ellipsis}.repository-control select:focus-visible{outline:2px solid var(--accent);outline-offset:3px}#repository-context{min-width:0;overflow-wrap:anywhere;line-height:1.7}
.run-location{display:grid;gap:6px;margin:14px 0 0;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.run-location-row{display:grid;grid-template-columns:78px minmax(0,1fr);gap:12px;align-items:baseline;min-width:0}.run-location dt{font-size:11px;color:var(--muted)}.run-location dd{margin:0;min-width:0;font:11px/1.7 var(--mono);color:var(--ink);overflow-wrap:anywhere}
.scope-label{font:10px/1.6 var(--mono);color:var(--muted);margin:0 0 10px;letter-spacing:.4px;max-width:100%;overflow-wrap:anywhere}
`````

## PAIR 13
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 118-120 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
:root[data-theme=wopr] :is(#verdict,#verification)[data-tone=bad]{color:var(--danger);text-shadow:0 0 13px #ff72b655}
:root[data-theme=wopr] #run-status[data-tone=bad]{color:var(--danger);background:#ff72b612;border-color:#ff72b640}
@media(max-width:1100px){.recent-panel,.run-detail{grid-column:1;grid-row:auto}.recent-panel .run-list,.recent-panel #more-runs{display:none}.run-jump-control{display:block}.recent-panel{padding:16px 20px}.recent-panel .section-head{margin-bottom:10px}.run-filters{margin-bottom:12px}}
`````

NEW:
`````text
:root[data-theme=wopr] :is(#verdict,#verification)[data-tone=bad]{color:var(--danger);text-shadow:0 0 13px #ff72b655}
@media(max-width:1100px){.recent-panel,.run-detail{grid-column:1;grid-row:auto}.recent-panel .run-list,.recent-panel #more-runs{display:none}.run-jump-control{display:block}.recent-panel{padding:16px 20px}.recent-panel .section-head{margin-bottom:10px}.run-filters{margin-bottom:12px}}
`````

## PAIR 14
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 123-124 at the base. OLD has 2 lines, NEW has 15 lines.

OLD:
`````text
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:24px}.review-actionable{top:4px;padding:11px}.review-buttons button{padding:8px 10px}.run-filters button{font-size:11px}.run-jump-control select{font-size:16px}.scope-label{font-size:9px}}
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
`````

NEW:
`````text
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:24px}.review-actionable{top:4px;padding:11px}.review-buttons button{padding:8px 10px}.run-filters button{font-size:11px}.run-jump-control select{font-size:16px}.scope-label{font-size:9px}}

/* Status words: a colour per meaning, always with the words. */
[data-tone=accent]{--tone:var(--accent)}
[data-tone=danger]{--tone:var(--danger)}
[data-tone=warning]{--tone:var(--warning)}
[data-tone=muted]{--tone:var(--muted)}
.chips,.run-choice-state{display:flex;flex-wrap:wrap;align-items:center;gap:0.3125rem 0.5rem;min-width:0}
.run-choice-state{margin:0 0 0.3125rem}
.chip{font:0.75rem/1.5 var(--mono);color:var(--tone)}
.review-chip{padding:0.125rem 0.4375rem;border:1px solid color-mix(in srgb,var(--tone) 55%,transparent);border-radius:0.3125rem;background:var(--surface)}
.run-choice[aria-pressed=true] .chip:not(.review-chip){padding:0 0.25rem;border-radius:0.25rem;background:var(--surface)}
.day-heading{margin:0.625rem 0.6875rem 0.125rem;font:600 0.75rem var(--mono);letter-spacing:1px;text-transform:uppercase;color:var(--muted);grid-column:1/-1}
.day-heading:first-child{margin-top:0}
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
`````

## PAIR 15
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 98-100 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `}};`.

OLD:
`````text
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
    label: () => '', element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task'}, document: {activeElement: null}};
`````

NEW:
`````text
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
    chips: () => {}, element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task'}, document: {activeElement: null}};
`````

## PAIR 16
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 105-107 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    warnings: [], activity: [], ...overrides});
  const bad = () => ['verdict', 'verification', 'run-status'].filter(id => $(id).dataset.tone === 'bad');
  return {render, bad};
`````

NEW:
`````text
    warnings: [], activity: [], ...overrides});
  const bad = () => ['verdict', 'verification'].filter(id => $(id).dataset.tone === 'bad');
  return {render, bad};
`````

## PAIR 17
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 113-116 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 4 lines, NEW has 4 lines. The last line of NEW ends with exactly these 4 characters: `']],`.

OLD:
`````text
  for (const [run, expected] of [
    [{verdict: 'reject', verify: {passed: true}}, ['verdict', 'run-status']],
    [failed, ['verification', 'run-status']],
    [{...failed, verdict: 'accept'}, ['verification']],
`````

NEW:
`````text
  for (const [run, expected] of [
    [{verdict: 'reject', verify: {passed: true}}, ['verdict']],
    [failed, ['verification']],
    [{...failed, verdict: 'accept'}, ['verification']],
`````

## PAIR 18
FILE: tests/dashboard_list.test.cjs
KIND: edit_file
old is lines 5-7 at the base. OLD has 3 lines, NEW has 5 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
const {assets, openPage, run} = require('./dashboard_page.cjs');

const waiting = (more = {}) => ({runs: [run('new'), run('old', 1)], summary: {total: 2, awaiting_review: 2}, ...more});
`````

NEW:
`````text
const {assets, openPage, run} = require('./dashboard_page.cjs');

const headings = page => page.$('run-list').children.map(node => node.dataset.slug || node.textContent);
const words = container => container.children.map(node => [node.textContent, node.dataset.tone, node.title]);
const waiting = (more = {}) => ({runs: [run('new'), run('old', 1)], summary: {total: 2, awaiting_review: 2}, ...more});
`````

## PAIR 19
FILE: tests/dashboard_list.test.cjs
KIND: edit_file
old is lines 45-47 at the base. OLD has 3 lines, NEW has 69 lines.

OLD:
`````text
});

test('after an error answer or lost contact, choosing another repository claims nothing new', async () => {
`````

NEW:
`````text
});

test('each row says title, when and how long, the review label, the ending, the model and the repository', async () => {
  const page = await openPage({runs: [run('one', 0, {status: 'max_turns'})], summary: {total: 1}});
  const [title, when, state, model] = page.rows()[0].children;
  assert.equal(title.textContent, 'Task one.');
  assert.match(when.textContent, /^Today 12:00 PM · 1m 35s$/);
  assert.deepEqual(words(state), [['Needs review', 'warning', 'No verdict recorded'],
    ['Stopped at the turn limit', 'warning', 'Stored status: max_turns']]);
  assert.equal(model.textContent, 'qwen · atlas');
  assert.equal(page.rows()[0].title, 'one\n/projects/atlas\n/projects/atlas/.worktrees/one\ndirtywork/one');
});

test('the run header and the run menu use the same words as the row', async () => {
  const page = await openPage({runs: [run('one', 0, {verdict: 'reject', needs_review: false})], summary: {total: 1}});
  assert.deepEqual(words(page.$('run-status')), words(page.rows()[0].children[2]));
  const [prompt, today] = page.$('run-jump').children;
  assert.equal(prompt.textContent, 'Select a run…');
  assert.equal(today.label, 'Today');
  assert.match(today.children[0].textContent, /^Today 12:00 PM · Task one\. · Rejected · Worker finished · one$/);
});

test('rows stand under their day; today and yesterday are all listed, then Show more runs adds twenty', async () => {
  const runs = [...Array.from({length: 9}, (_, i) => run('t' + i)), run('y', 1),
    ...Array.from({length: 30}, (_, i) => run('e' + i, 5 + i)), run('lost', 0, {started: null})];
  const page = await openPage({runs, summary: {total: runs.length}});
  assert.deepEqual(headings(page).filter(text => !/^[tye]\d*$/.test(text)), ['Today', 'Yesterday']);
  assert.equal(page.rows().length, 10);
  page.$('more-runs').click();
  assert.equal(page.rows().length, 30);
  page.$('more-runs').click();
  assert.equal(page.rows().length, runs.length);
  assert.deepEqual(headings(page).filter(text => !/^([tye]\d*|lost)$/.test(text)), ['Today', 'Yesterday', 'Earlier', 'Date not recorded']);
  assert.equal(page.$('more-runs').hidden, true);
});

test('a selected run further down is listed in its place under its day', async () => {
  const runs = Array.from({length: 40}, (_, i) => run('e' + i, 5 + i));
  const page = await openPage({runs, summary: {total: 40}, stored: {'dirtywork.run': 'e30'}});
  assert.deepEqual(headings(page), ['Earlier', ...runs.slice(0, 8).map(r => r.slug), 'e30']);
  page.$('more-runs').click();
  assert.equal(page.rows().length, 29, 'twenty more, and the selected run further down');
});

test('a refresh writes nothing into rows that did not change and keeps them in place for a new run', async () => {
  const server = waiting();
  const page = await openPage(server);
  const before = [...page.$('run-list').children];
  const texts = () => page.rows().flatMap(row => row.children.flatMap(part => [part, ...part.children]));
  const written = () => texts().map(node => node.writes);
  const nodes = texts(), counts = written();
  server.runs = [run('newest'), ...server.runs];
  await page.refresh();
  assert.deepEqual(page.$('run-list').children.filter(node => node.dataset.slug !== 'newest'), before);
  assert.deepEqual(nodes.map(node => node.writes), counts);
  assert.ok(nodes.every(node => texts().includes(node)));
});

test('one run and one match are counted in the singular', async () => {
  const page = await openPage({runs: [run('one')], summary: {total: 1},
    repositories: [{repo: '/projects/atlas', summary: {total: 1}, models: []}]});
  assert.equal(page.$('run-count').textContent, '1 run');
  assert.match(page.$('repository').children[1].textContent, / · 1 run$/);
  page.$('run-search').value = 'one';
  page.$('run-search').listeners.input();
  assert.equal(page.$('run-count').textContent, '1 match');
});

test('after an error answer or lost contact, choosing another repository claims nothing new', async () => {
`````

## PAIR 20
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 102-104 at the base; the nearest definition above the change is `harness` (line 85). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    duration: value => value == null ? '—' : `${value}s`,
    label: run => run.verdict || run.status,
    remember: () => {},
`````

NEW:
`````text
    duration: value => value == null ? '—' : `${value}s`,
    remember: () => {},
`````

## PAIR 21
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 109-110 at the base; the nearest definition above the change is `harness` (line 85). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
  vm.createContext(context);
  vm.runInContext(source.slice(start, end) + '\nthis.render = renderList;', context);
`````

NEW:
`````text
  vm.createContext(context);
  const writers = source.indexOf('  function set(id, value)');
  vm.runInContext(source.slice(writers, source.indexOf('  const explanations =', writers)), context);
  vm.runInContext(source.slice(start, end) + '\nthis.render = renderList;', context);
`````

## PAIR 22
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 114-115 at the base; the nearest definition above the change is `slugs` (line 114). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
function slugs(ui) { return ui.nodes['run-list'].children.map(node => node.dataset.slug).filter(Boolean); }
function jumpOptions(ui) {
`````

NEW:
`````text
function slugs(ui) { return ui.nodes['run-list'].children.map(node => node.dataset.slug).filter(Boolean); }
// The menu holds one group per day under its prompt.
function jumpOptions(ui) {
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_list.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 26, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of B4

~~~~~~~~text
Almost done: 4 of the 6 files are exactly right. 3 small differences are left in `dirtywork/dashboard_assets/style.css`, `tests/dashboard_selection.test.cjs`. Make these 3 edits, in this order, and nothing else.

Each edit is one edit_file call with exactly these three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).

## EDIT 1
path: `dirtywork/dashboard_assets/style.css`
OLD has 1 line, NEW has 1 line.

OLD:
`````text
.run-search-label{display:block;font:10px var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:12px var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.run-choice-slug{display:block;font:9px/1.7 var(--mono);color:var(--muted);margin-top:5px;overflow-wrap:anywhere}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
`````

NEW:
`````text
.run-search-label{display:block;font:10px var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:12px var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
`````

## EDIT 2
path: `tests/dashboard_selection.test.cjs`
OLD has 1 line, NEW has 2 lines.

OLD:
`````text
function slugs(ui) { return ui.nodes['run-list'].children.map(node => node.dataset.slug).filter(Boolean); }
`````

NEW:
`````text
function slugs(ui) { return ui.nodes['run-list'].children.map(node => node.dataset.slug).filter(Boolean); }
// The menu holds one group per day under its prompt.
`````

## EDIT 3
path: `tests/dashboard_selection.test.cjs`
OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
  vm.createContext(context);
  vm.runInContext(source.slice(start, end) + '\nthis.render = renderList;', context);
`````

NEW:
`````text
  vm.createContext(context);
  const writers = source.indexOf('  function set(id, value)');
  vm.runInContext(source.slice(writers, source.indexOf('  const explanations =', writers)), context);
  vm.runInContext(source.slice(start, end) + '\nthis.render = renderList;', context);
`````

Do not touch any other line or file. Then run:
- Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_list.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 26, fail 0`).

Then call finish.
~~~~~~~~

### Brief B5: the token totals move to Outcomes

~~~~~~~~text
Dashboard change 2, brief B5 (the token totals move to Outcomes). Briefs B1 to B4 are already in this tree. The token totals move to the Outcomes view. The three large cards become part of one slim row of facts inside the run, and the run says when it was started. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_page.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_run.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
8 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/dashboard_run.test.cjs`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 174-176 at the base; the nearest definition above the change is `setTone` (line 163). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `'],`.

OLD:
`````text
    verdict: ['Review verdict', 'The recorded review decision, which is separate from the worker finishing.'],
    'review-time': ['Review time', 'Time from starting review to recording a decision, including any checks and waiting.'],
    'review-actions': ['Review actions', 'Accept and Reject save the review outcome, elapsed review time and optional note. Merging, retrying and cleanup are separate steps for you or your AI agent.'],
`````

NEW:
`````text
    verdict: ['Review verdict', 'The recorded review decision, which is separate from the worker finishing.'],
    'review-actions': ['Review actions', 'Accept and Reject save the review outcome, elapsed review time and optional note. Merging, retrying and cleanup are separate steps for you or your AI agent.'],
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 519-522 at the base; the nearest definition above the change is `applyRepositoryScope` (line 494). OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
      renderWoprRun(null);
      for (const [id, text] of [['worker-time', '—'], ['turns', '— / —'], ['verdict', '—'], ['worker-time-note', state.selected ? 'Loading selected run' : 'No run selected'], ['verdict-note', 'No verdict recorded']]) set(id, text);
      setTone('verdict', false);
      set('run-task', 'Loading selected run…');
`````

NEW:
`````text
      renderWoprRun(null);
      set('run-task', 'Loading selected run…');
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 563-566 at the base; the nearest definition above the change is `selectRun` (line 553). OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
    renderWoprRun(null);
    for (const [id, text] of [['worker-time', '—'], ['turns', '— / —'], ['verdict', '—'], ['worker-time-note', 'Loading selected run'], ['verdict-note', 'No verdict recorded']]) set(id, text);
    setTone('verdict', false);
    set('run-task', 'Loading selected run…');
`````

NEW:
`````text
    renderWoprRun(null);
    set('run-task', 'Loading selected run…');
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 883-892 at the base; the nearest definition above the change is `renderDetail` (line 876). OLD has 10 lines, NEW has 9 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `));`.

OLD:
`````text
    set('worker-time', duration(run.duration_s));
    set('worker-time-note', run.activity_state === 'running' ? 'Elapsed · live process detected' : run.duration_s == null ? 'Duration unavailable' : 'Recorded worker duration');
    set('turns', `${number(run.turns)} / ${number(run.tool_calls)}`);
    set('verdict', {accept: 'Accepted', reject: 'Rejected', cleanup: 'Cleanup'}[run.verdict] || (run.resumed_by ? 'Superseded' : run.review_in_progress ? 'Reviewing' : 'Pending'));
    set('verdict-note', run.review_in_progress ? `${duration(run.review_elapsed_s)} review in progress` : run.review_seconds != null ? `${duration(run.review_seconds)} recorded review time` : run.verdict ? 'Review time not recorded' : run.activity_state === 'running' ? 'Worker is still running' : 'No verdict recorded');
    set('review-time', duration(run.review_in_progress ? run.review_elapsed_s : run.review_seconds));
    set('review-time-state', run.review_in_progress ? 'Timer running' : run.review_seconds != null ? 'Recorded duration' : 'Not tracked');
    set('run-slug', run.slug);
    const title = presentation.taskTitle(run.task, 'Task not recorded');
    set('run-task', title);
`````

NEW:
`````text
    set('worker-time', duration(run.duration_s));
    set('turns', `${number(run.turns)} / ${number(run.tool_calls)}`);
    set('verdict', {accept: 'Accepted', reject: 'Rejected', cleanup: 'Cleanup'}[run.verdict] || (run.resumed_by ? 'Superseded' : run.review_in_progress ? 'Reviewing' : 'Pending'));
    set('verdict-note', run.review_in_progress ? `${duration(run.review_elapsed_s)} so far`
      : run.review_seconds != null ? `Review time ${duration(run.review_seconds)}` : run.verdict ? 'Review time not recorded' : '');
    set('run-slug', run.slug);
    const title = presentation.taskTitle(run.task, 'Task not recorded');
    set('run-task', title);
    set('run-started', presentation.startedLine(run.started));
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 40-57 at the base. OLD has 18 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    <div id="error" class="notice error" role="alert" hidden></div>
    <section class="panel offload-summary" aria-label="Token offloading">
      <p id="token-scope" class="scope-label">Lifetime · all repositories · including demos</p>
      <div class="offload-grid">
        <div class="offload-main"><h2 class="eyebrow" data-help="offloaded">Tokens offloaded</h2><strong id="offloaded-tokens">—</strong><span class="secondary">Gross worker usage · recorded at run end</span></div>
        <div><span class="eyebrow" data-help="accepted-tokens">Accepted work</span><strong id="accepted-tokens">—</strong><span id="accepted-tokens-note" class="secondary">No recorded usage yet</span></div>
        <div><span class="eyebrow" data-help="coverage">Runs with usage</span><strong id="token-coverage">— / —</strong><span id="token-breakdown" class="secondary">Input + output tokens</span></div>
      </div>
      <details class="offload-method"><summary>How this relates to savings</summary><p>Recorded worker input + output tokens are a proxy for work offloaded from the orchestrator. These are not measured net frontier-token savings: tokenizers and execution paths differ, repeated input context is included, and orchestration/review tokens are not subtracted. All runs with complete recorded usage contribute, including rejected runs; accepted work is shown separately. Missing usage is excluded; providers that omit usage may have recorded zeros. Totals update when usage is written at run end.</p></details>
    </section>
    <div id="empty" class="empty-state" hidden><span class="eyebrow">Ready when you are</span><h2>No runs yet.</h2><p>Run a dirtywork task and its activity will appear here automatically.</p><code>dirtywork run --repo /path/to/repo "Your task"</code></div>
    <section id="activity-view" role="tabpanel" aria-labelledby="activity-tab">
      <p class="scope-label">Selected run</p>
      <div class="metrics">
        <article class="metric"><span class="eyebrow" data-help="worker-time">Worker time</span><strong id="worker-time">—</strong><span id="worker-time-note" class="secondary">Select a run</span></article>
        <article class="metric"><span class="eyebrow" data-help="turns">Turns / tool results</span><strong id="turns">— / —</strong><span class="secondary">Observed in run evidence</span></article>
        <article class="metric"><span class="eyebrow" data-help="verdict">Review verdict</span><strong id="verdict">—</strong><span id="verdict-note" class="secondary">Separate from worker completion</span></article>
      </div>
`````

NEW:
`````text
    <div id="error" class="notice error" role="alert" hidden></div>
    <div id="empty" class="empty-state" hidden><span class="eyebrow">Ready when you are</span><h2>No runs yet.</h2><p>Run a dirtywork task and its activity will appear here automatically.</p><code>dirtywork run --repo /path/to/repo "Your task"</code></div>
    <section id="activity-view" role="tabpanel" aria-labelledby="activity-tab">
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 74-75 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
          <h2 id="run-task">Loading run records…</h2>
          <div id="run-model" class="secondary mono"></div>
`````

NEW:
`````text
          <h2 id="run-task">Loading run records…</h2>
          <div id="run-started" class="secondary"></div>
          <div id="run-model" class="secondary mono"></div>
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 81-82 at the base. OLD has 2 lines, NEW has 9 lines.

OLD:
`````text
          <div class="stages" id="stages" aria-label="Recorded run stages"><div><span id="stage-start"></span>Started</div><div><span id="stage-work"></span>Activity</div><div><span id="stage-verify"></span>Verify</div><div><span id="stage-review"></span>Review</div></div>
          <div class="evidence-strip"><div><span class="eyebrow" data-help="verification">Verification</span><strong id="verification">—</strong></div><div><span class="eyebrow" data-help="tokens">Tokens · in / out</span><strong id="tokens">— / —</strong></div><div><span class="eyebrow" data-help="files">Changed files</span><strong id="file-count">—</strong></div><div><span class="eyebrow" data-help="review-time">Review time</span><strong id="review-time">—</strong><span id="review-time-state" class="secondary"></span></div></div>
`````

NEW:
`````text
          <div class="stages" id="stages" aria-label="Recorded run stages"><div><span id="stage-start"></span>Started</div><div><span id="stage-work"></span>Activity</div><div><span id="stage-verify"></span>Verify</div><div><span id="stage-review"></span>Review</div></div>
          <div class="evidence-strip">
            <div><span class="eyebrow" data-help="worker-time">Worker time</span><strong id="worker-time">—</strong></div>
            <div><span class="eyebrow" data-help="turns">Turns / tool results</span><strong id="turns">— / —</strong></div>
            <div><span class="eyebrow" data-help="verdict">Review verdict</span><strong id="verdict">—</strong><span id="verdict-note" class="secondary"></span></div>
            <div><span class="eyebrow" data-help="verification">Verification</span><strong id="verification">—</strong></div>
            <div><span class="eyebrow" data-help="tokens">Tokens · in / out</span><strong id="tokens">— / —</strong></div>
            <div><span class="eyebrow" data-help="files">Changed files</span><strong id="file-count">—</strong></div>
          </div>
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 107-108 at the base. OLD has 2 lines, NEW has 11 lines.

OLD:
`````text
      <p id="outcomes-scope" class="scope-label">All repositories · including demos</p>
      <div class="metrics">
`````

NEW:
`````text
      <p id="outcomes-scope" class="scope-label">All repositories · including demos</p>
      <section class="panel offload-summary" aria-label="Token offloading">
        <p id="token-scope" class="scope-label">Lifetime · all repositories · including demos</p>
        <div class="offload-grid">
          <div class="offload-main"><h2 class="eyebrow" data-help="offloaded">Tokens offloaded</h2><strong id="offloaded-tokens">—</strong><span class="secondary">Gross worker usage · recorded at run end</span></div>
          <div><span class="eyebrow" data-help="accepted-tokens">Accepted work</span><strong id="accepted-tokens">—</strong><span id="accepted-tokens-note" class="secondary">No recorded usage yet</span></div>
          <div><span class="eyebrow" data-help="coverage">Runs with usage</span><strong id="token-coverage">— / —</strong><span id="token-breakdown" class="secondary">Input + output tokens</span></div>
        </div>
        <details class="offload-method"><summary>How this relates to savings</summary><p>Recorded worker input + output tokens are a proxy for work offloaded from the orchestrator. These are not measured net frontier-token savings: tokenizers and execution paths differ, repeated input context is included, and orchestration/review tokens are not subtracted. All runs with complete recorded usage contribute, including rejected runs; accepted work is shown separately. Missing usage is excluded; providers that omit usage may have recorded zeros. Totals update when usage is written at run end.</p></details>
      </section>
      <div class="metrics">
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 12-14 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
.connection-dot.offline>span{background:var(--warning);opacity:.7;box-shadow:none;animation:none}
.tabs{display:flex;background:color-mix(in srgb,var(--muted) 9%,var(--canvas));padding:4px;border-radius:8px;gap:3px}.tabs button{border:0;background:transparent;font-size:12px;padding:7px 15px}.tabs button[aria-selected=true]{background:var(--surface);box-shadow:0 1px 4px light-dark(#1c304a14,#00000030)}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:22px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:var(--radius);background:linear-gradient(130deg,color-mix(in srgb,var(--accent) 4%,var(--surface)),var(--surface));position:relative;display:flex;flex-direction:column;min-width:0}.metric::after{content:"";position:absolute;top:22px;right:20px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}.metric strong{font-size:33px;line-height:1.3;font-weight:500;letter-spacing:-1.2px;margin:9px 0 7px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.secondary{font-size:11px;color:var(--muted)}.mono{font-family:var(--mono)}.activity-layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(270px,1fr);gap:20px;align-items:start}.outcomes-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:20px}.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:23px;min-width:0;box-shadow:0 5px 18px light-dark(#1b2c4a04,#0000000a)}.section-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:15px}.section-head>.eyebrow{overflow-wrap:anywhere;min-width:0}.run-detail h2{margin:15px 0 8px}.stages{display:flex;gap:7px;margin:26px 0 22px}.stages>div{flex:1;font:10px var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.stages span{display:block;height:4px;border-radius:2px;background:var(--line);margin-bottom:9px}.stages span.recorded{background:var(--accent)}.stages span.failed{background:var(--warning)}.evidence-strip{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.evidence-strip>div{display:flex;flex-direction:column;gap:8px;min-width:0}.evidence-strip .eyebrow{font-size:9px;letter-spacing:.5px}.evidence-strip strong{font:12px/1.6 var(--mono);overflow-wrap:anywhere}.activity-heading{margin-top:22px;margin-bottom:10px}.activity-log{background:var(--inset);border:1px solid var(--line);border-radius:8px;padding:8px 13px}.log-row{padding:9px 0;border-bottom:1px solid var(--line)}.log-row:last-child{border-bottom:0}.log-summary{display:flex;align-items:baseline;gap:9px;font:11px/1.8 var(--mono);overflow-wrap:anywhere}.log-time{color:var(--muted);font-variant-numeric:tabular-nums;min-width:44px}.log-event{color:var(--accent)}.log-target{overflow-wrap:anywhere;min-width:0}.log-row summary{font:11px/1.8 var(--mono);color:var(--muted);margin:4px 0;cursor:pointer}.log-row pre{font-size:11px;margin:8px 0}.activity-log>.secondary{padding:12px 0}.run-list{display:flex;flex-direction:column;gap:5px}.run-choice{display:block;width:100%;text-align:left;border:1px solid transparent;background:transparent;padding:12px 11px;border-radius:7px}.run-choice:hover{background:var(--inset)}.run-choice[aria-pressed=true]{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 18%,transparent)}.run-choice-title{font-size:13px;display:block;font-weight:500;overflow-wrap:anywhere}.run-choice-meta{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:6px 0;font:10px/1.7 var(--mono);color:var(--muted);flex-wrap:wrap}.run-choice-model{display:block;font:10px var(--mono);color:var(--muted);overflow-wrap:anywhere}.secondary-button{font-size:12px;padding:8px 12px;background:var(--inset);margin-top:12px}.funnel-row{display:grid;grid-template-columns:90px minmax(30px,1fr) 35px;gap:12px;align-items:center;margin:23px 0;font-size:12px}.funnel-row>strong{font:12px var(--mono);text-align:right}.funnel-track{height:8px;background:var(--line);border-radius:3px;overflow:hidden}.funnel-fill{height:100%;background:var(--accent);border-radius:3px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin-top:13px;font-size:12px}th{text-align:left;color:var(--muted);font-weight:400;font-size:10px}td,th{padding:14px 8px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}td:first-child{max-width:220px}td:not(:first-child){font:11px var(--mono);font-variant-numeric:tabular-nums}td small{display:block;color:var(--muted);margin-top:4px}table+p{margin-top:16px}.notice{padding:13px 16px;background:var(--accent-soft);border:1px solid var(--line);border-radius:8px;font-size:12px;margin:16px 0;overflow-wrap:anywhere}.notice.error{color:var(--danger);background:color-mix(in srgb,var(--danger) 6%,var(--surface));border-color:color-mix(in srgb,var(--danger) 20%,var(--line))}details:not(.log-row details){font-size:12px;margin-top:16px}summary{cursor:pointer}details pre{padding:12px;background:var(--inset);border:1px solid var(--line);border-radius:6px;max-height:none}.empty-state{padding:46px 24px;text-align:center;border:1px solid var(--line);background:var(--surface);border-radius:var(--radius);margin-bottom:24px}.empty-state h2{font-size:25px;margin:8px 0}.empty-state p{color:var(--muted);margin:8px 0 20px}.empty-state code{display:inline-block;padding:12px;background:var(--inset);border-radius:6px;overflow-wrap:anywhere}footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:24px;font:10px/1.8 var(--mono);color:var(--muted)}footer span{overflow-wrap:anywhere;min-width:0}#lineage{margin-top:16px;overflow-wrap:anywhere}#run-model{overflow-wrap:anywhere}
.run-search-label{display:block;font:10px var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:12px var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
`````

NEW:
`````text
.connection-dot.offline>span{background:var(--warning);opacity:.7;box-shadow:none;animation:none}
.tabs{display:flex;background:color-mix(in srgb,var(--muted) 9%,var(--canvas));padding:4px;border-radius:8px;gap:3px}.tabs button{border:0;background:transparent;font-size:12px;padding:7px 15px}.tabs button[aria-selected=true]{background:var(--surface);box-shadow:0 1px 4px light-dark(#1c304a14,#00000030)}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:22px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:var(--radius);background:linear-gradient(130deg,color-mix(in srgb,var(--accent) 4%,var(--surface)),var(--surface));position:relative;display:flex;flex-direction:column;min-width:0}.metric::after{content:"";position:absolute;top:22px;right:20px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}.metric strong{font-size:33px;line-height:1.3;font-weight:500;letter-spacing:-1.2px;margin:9px 0 7px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.secondary{font-size:11px;color:var(--muted)}.mono{font-family:var(--mono)}.activity-layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(270px,1fr);gap:20px;align-items:start}.outcomes-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:20px}.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:23px;min-width:0;box-shadow:0 5px 18px light-dark(#1b2c4a04,#0000000a)}.section-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:15px}.section-head>.eyebrow{overflow-wrap:anywhere;min-width:0}.run-detail h2{margin:15px 0 8px}.stages{display:flex;gap:7px;margin:26px 0 22px}.stages>div{flex:1;font:10px var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.stages span{display:block;height:4px;border-radius:2px;background:var(--line);margin-bottom:9px}.stages span.recorded{background:var(--accent)}.stages span.failed{background:var(--warning)}.evidence-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.5rem,1fr));gap:12px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.evidence-strip>div{display:flex;flex-direction:column;gap:8px;min-width:0}.evidence-strip .eyebrow{font-size:9px;letter-spacing:.5px}.evidence-strip strong{font:12px/1.6 var(--mono);overflow-wrap:anywhere}.activity-heading{margin-top:22px;margin-bottom:10px}.activity-log{background:var(--inset);border:1px solid var(--line);border-radius:8px;padding:8px 13px}.log-row{padding:9px 0;border-bottom:1px solid var(--line)}.log-row:last-child{border-bottom:0}.log-summary{display:flex;align-items:baseline;gap:9px;font:11px/1.8 var(--mono);overflow-wrap:anywhere}.log-time{color:var(--muted);font-variant-numeric:tabular-nums;min-width:44px}.log-event{color:var(--accent)}.log-target{overflow-wrap:anywhere;min-width:0}.log-row summary{font:11px/1.8 var(--mono);color:var(--muted);margin:4px 0;cursor:pointer}.log-row pre{font-size:11px;margin:8px 0}.activity-log>.secondary{padding:12px 0}.run-list{display:flex;flex-direction:column;gap:5px}.run-choice{display:block;width:100%;text-align:left;border:1px solid transparent;background:transparent;padding:12px 11px;border-radius:7px}.run-choice:hover{background:var(--inset)}.run-choice[aria-pressed=true]{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 18%,transparent)}.run-choice-title{font-size:13px;display:block;font-weight:500;overflow-wrap:anywhere}.run-choice-meta{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:6px 0;font:10px/1.7 var(--mono);color:var(--muted);flex-wrap:wrap}.run-choice-model{display:block;font:10px var(--mono);color:var(--muted);overflow-wrap:anywhere}.secondary-button{font-size:12px;padding:8px 12px;background:var(--inset);margin-top:12px}.funnel-row{display:grid;grid-template-columns:90px minmax(30px,1fr) 35px;gap:12px;align-items:center;margin:23px 0;font-size:12px}.funnel-row>strong{font:12px var(--mono);text-align:right}.funnel-track{height:8px;background:var(--line);border-radius:3px;overflow:hidden}.funnel-fill{height:100%;background:var(--accent);border-radius:3px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin-top:13px;font-size:12px}th{text-align:left;color:var(--muted);font-weight:400;font-size:10px}td,th{padding:14px 8px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}td:first-child{max-width:220px}td:not(:first-child){font:11px var(--mono);font-variant-numeric:tabular-nums}td small{display:block;color:var(--muted);margin-top:4px}table+p{margin-top:16px}.notice{padding:13px 16px;background:var(--accent-soft);border:1px solid var(--line);border-radius:8px;font-size:12px;margin:16px 0;overflow-wrap:anywhere}.notice.error{color:var(--danger);background:color-mix(in srgb,var(--danger) 6%,var(--surface));border-color:color-mix(in srgb,var(--danger) 20%,var(--line))}details:not(.log-row details){font-size:12px;margin-top:16px}summary{cursor:pointer}details pre{padding:12px;background:var(--inset);border:1px solid var(--line);border-radius:6px;max-height:none}.empty-state{padding:46px 24px;text-align:center;border:1px solid var(--line);background:var(--surface);border-radius:var(--radius);margin-bottom:24px}.empty-state h2{font-size:25px;margin:8px 0}.empty-state p{color:var(--muted);margin:8px 0 20px}.empty-state code{display:inline-block;padding:12px;background:var(--inset);border-radius:6px;overflow-wrap:anywhere}footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:24px;font:10px/1.8 var(--mono);color:var(--muted)}footer span{overflow-wrap:anywhere;min-width:0}#lineage{margin-top:16px;overflow-wrap:anywhere}#run-model{overflow-wrap:anywhere}
.run-search-label{display:block;font:10px var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:12px var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 26-29 at the base. OLD has 4 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
@media(pointer:coarse){.section-info{width:32px;height:36px;min-height:36px;min-width:32px}}
.evidence-strip{grid-template-columns:repeat(4,minmax(0,1fr))}
@media(max-width:500px){.evidence-strip{grid-template-columns:repeat(2,minmax(0,1fr))}}
.review-controls{margin:20px 0;padding:18px 0;border-bottom:1px solid var(--line)}.review-note-label{display:block;font-size:12px;margin-bottom:7px}.review-controls textarea{display:block;width:100%;resize:vertical;min-height:64px;max-height:220px;font:12px/1.7 var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;padding:10px 12px}.review-controls textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.review-buttons{display:flex;gap:9px;flex-wrap:wrap;margin:12px 0}.review-buttons button{padding:8px 15px;font-size:12px;font-weight:500}.review-buttons button:enabled:hover{background:var(--accent-soft);border-color:var(--accent)}.review-buttons button:disabled{opacity:.45}#start-review:enabled{color:var(--accent);border-color:var(--accent)}#reject-review:enabled{color:var(--danger)}.review-feedback{font-size:12px;color:var(--accent);margin-top:10px;min-height:18px}.review-feedback.review-error{color:var(--danger)}
`````

NEW:
`````text
@media(pointer:coarse){.section-info{width:32px;height:36px;min-height:36px;min-width:32px}}
.review-controls{margin:20px 0;padding:18px 0;border-bottom:1px solid var(--line)}.review-note-label{display:block;font-size:12px;margin-bottom:7px}.review-controls textarea{display:block;width:100%;resize:vertical;min-height:64px;max-height:220px;font:12px/1.7 var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;padding:10px 12px}.review-controls textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.review-buttons{display:flex;gap:9px;flex-wrap:wrap;margin:12px 0}.review-buttons button{padding:8px 15px;font-size:12px;font-weight:500}.review-buttons button:enabled:hover{background:var(--accent-soft);border-color:var(--accent)}.review-buttons button:disabled{opacity:.45}#start-review:enabled{color:var(--accent);border-color:var(--accent)}#reject-review:enabled{color:var(--danger)}.review-feedback{font-size:12px;color:var(--accent);margin-top:10px;min-height:18px}.review-feedback.review-error{color:var(--danger)}
`````

## PAIR 11
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 99-101 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    chips: () => {}, element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task'}, document: {activeElement: null}};
  vm.createContext(context);
`````

NEW:
`````text
    chips: () => {}, element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task', startedLine: () => ''}, document: {activeElement: null}};
  vm.createContext(context);
`````

## PAIR 12
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 14-16 at the base; the nearest definition above the change is `Element` (line 10). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `));`.

OLD:
`````text
    this.listeners = {}; this.hidden = false; this.mutations = 0; this._text = content ?? '';
    this.classList = {toggle: (name, active) => {
      const classes = new Set(this.className.split(/\s+/).filter(Boolean));
`````

NEW:
`````text
    this.listeners = {}; this.hidden = false; this.mutations = 0; this._text = content ?? '';
    this.classList = {contains: name => this.className.split(/\s+/).includes(name), toggle: (name, active) => {
      const classes = new Set(this.className.split(/\s+/).filter(Boolean));
`````

## PAIR 13
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 26-27 at the base; the nearest definition above the change is `Element` (line 10). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
  setAttribute(name, value) { this.attributes[name] = String(value); }
  addEventListener(name, listener) { this.listeners[name] = listener; }
`````

NEW:
`````text
  setAttribute(name, value) { this.attributes[name] = String(value); }
  getAttribute(name) { return this.attributes[name] ?? null; }
  focus() {}
  addEventListener(name, listener) { this.listeners[name] = listener; }
`````

## PAIR 14
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 225-227 at the base; the nearest definition above the change is `taskTypeHarness` (line 205). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    presentation,
    AbortSignal, sessionStorage,
    fetch: async (url, options) => { calls.push({url, options}); return fetchResult(url, options); },
`````

NEW:
`````text
    presentation,
    AbortSignal, sessionStorage, document: {activeElement: null, body: null},
    fetch: async (url, options) => { calls.push({url, options}); return fetchResult(url, options); },
`````

## PAIR 15
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 56-57 at the base; the nearest definition above the change is `Node` (line 9). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
  focus() { this.ownerDocument.activeElement = this; }
  scrollIntoView() { this.ownerDocument.scrolled = this; }
`````

NEW:
`````text
  focus() { this.ownerDocument.activeElement = this; }
  getClientRects() { return this.hidden ? [] : [this.getBoundingClientRect()]; }
  scrollIntoView() { this.ownerDocument.scrolled = this; }
`````

## PAIR 16
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 64-65 at the base; the nearest definition above the change is `Node` (line 9). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
// The next refresh reads `server.runs` and `server.summary`; `server.lost` gives no answer, `server.error` an error answer.
async function openPage(server) {
`````

NEW:
`````text
// The next refresh reads `server.runs` and `server.summary`; `server.lost` gives no answer, `server.error` an error answer.
// `server.post(run, body)` changes a run as a review request would; `server.now` is the browser's clock.
async function openPage(server) {
`````

## PAIR 17
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 84-93 at the base; the nearest definition above the change is `openPage` (line 65). OLD has 10 lines, NEW has 12 lines.

OLD:
`````text
  const summary = {total: 0, active: 0, awaiting_review: 0, demos_without_verdict: 0, cleanup: 0, rejected: 0, ...server.summary};
  const answer = url => {
    if (server.lost) return Promise.reject(new TypeError('Failed to fetch'));
    if (server.error) return Promise.resolve({ok: false, status: 500, json: async () => ({error: server.error})});
    const slug = url.match(/^\/api\/runs\/([^/]+)$/)?.[1];
    const body = slug ? {warnings: [], activity: [], ...server.runs.find(run => run.slug === decodeURIComponent(slug))}
      : {runs: server.runs, repositories: server.repositories || [], models: [], warnings: [], task_type_options: [], csrf_token: 'token',
        updated_at: new Date().toISOString(), runs_dir: '/runs', summary: {...summary, ...server.summary}};
    return Promise.resolve({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(body))});
  };
`````

NEW:
`````text
  const summary = {total: 0, active: 0, awaiting_review: 0, demos_without_verdict: 0, cleanup: 0, rejected: 0, ...server.summary};
  const answer = (url, options) => {
    if (server.lost) return Promise.reject(new TypeError('Failed to fetch'));
    if (server.error) return Promise.resolve({ok: false, status: 500, json: async () => ({error: server.error})});
    const posted = options?.method === 'POST' && url.match(/^\/api\/runs\/([^/]+)\//)?.[1];
    if (posted) server.post(server.runs.find(run => run.slug === decodeURIComponent(posted)), JSON.parse(options.body));
    const slug = posted || url.match(/^\/api\/runs\/([^/]+)$/)?.[1];
    const body = slug ? {warnings: [], activity: [], ...server.runs.find(run => run.slug === decodeURIComponent(slug))}
      : {runs: server.runs, repositories: server.repositories || [], models: [], warnings: [], task_type_options: [], csrf_token: 'token',
        updated_at: new Date().toISOString(), runs_dir: '/runs', summary: {...summary, ...server.summary}};
    return Promise.resolve({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(posted ? {run: body} : body))});
  };
`````

## PAIR 18
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 97-102 at the base; the nearest definition above the change is `openPage` (line 65). OLD has 6 lines, NEW has 9 lines.

OLD:
`````text
  const intervals = [];
  const context = vm.createContext({document, console, Intl, Date, AbortSignal, encodeURIComponent,
    fetch: url => answer(url), localStorage: storage, sessionStorage: storage, innerWidth: 1320, innerHeight: 900,
    addEventListener: () => {}, matchMedia: () => ({matches: false}), setTimeout: () => 0, clearTimeout: () => {},
    setInterval: listener => intervals.push(listener)});
  context.window = context;
`````

NEW:
`````text
  const intervals = [];
  class Clock extends Date { static now() { return server.now ?? Date.now(); } }
  const context = vm.createContext({document, console, Intl, Date: Clock, AbortSignal, encodeURIComponent,
    requestAnimationFrame: listener => listener(), getComputedStyle: () => ({position: 'sticky'}),
    scrollBy: (x, y) => { document.scrolledBy = y; },
    fetch: (url, options) => answer(url, options), localStorage: storage, sessionStorage: storage, innerWidth: 1320, innerHeight: 900,
    addEventListener: () => {}, matchMedia: () => ({matches: false}), setTimeout: () => 0, clearTimeout: () => {},
    setInterval: (listener, every) => intervals.push({listener, every})});
  context.window = context;
`````

## PAIR 19
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 105-107 at the base; the nearest definition above the change is `openPage` (line 65). OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
  const $ = id => document.getElementById(id);
  return {$, document, refresh: async () => { for (const tick of intervals) tick(); await settle(); },
    rows: () => $('run-list').children.filter(node => node.dataset.slug),
`````

NEW:
`````text
  const $ = id => document.getElementById(id);
  const tick = async every => { for (const interval of intervals) if (interval.every === every) interval.listener(); await settle(); };
  return {$, document, tick, refresh: () => tick(3000),
    press: async id => { $(id).focus(); $(id).click(); await settle(); },
    rows: () => $('run-list').children.filter(node => node.dataset.slug),
`````

## PAIR 20
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 124-126 at the base; the nearest definition above the change is `harness` (line 119). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 6 characters: `')]));`.

OLD:
`````text
    'connection', 'run-panel', 'run-loading', 'empty', 'run-task', ...writeControls,
    'worker-time', 'turns', 'verdict', 'worker-time-note', 'verdict-note', 'next-line', 'next-text', 'review-newest']
    .map(id => [id, new Element(id === 'repository' ? 'select' : 'div')]));
`````

NEW:
`````text
    'connection', 'run-panel', 'run-loading', 'empty', 'run-task', ...writeControls,
    'next-line', 'next-text', 'review-newest']
    .map(id => [id, new Element(id === 'repository' ? 'select' : 'div')]));
`````

## PAIR 21
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 138-140 at the base; the nearest definition above the change is `harness` (line 119). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    renderWoprRun: run => woprRuns.push(run),
    setTone: (id, bad) => { if (bad) context.$(id).dataset.tone = 'bad'; else delete context.$(id).dataset.tone; },
    renderList: () => lists.push(state.snapshot.runs),
`````

NEW:
`````text
    renderWoprRun: run => woprRuns.push(run),
    renderList: () => lists.push(state.snapshot.runs),
`````

## PAIR 22
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 244-255 at the base; the nearest definition above the change is `optionFor` (line 160). OLD has 12 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  for (const id of writeControls) assert.equal(ui.nodes[id].disabled, true, id);
  assert.equal(ui.nodes['worker-time'].textContent, '—');
  assert.equal(ui.nodes.verdict.textContent, '—');
});

test('clearing the selected run also clears the failure mark on the verdict card', () => {
  const ui = harness({repository: firstRepo, selected: 'first-live', detail: null});
  ui.nodes.verdict.dataset.tone = 'bad';
  ui.apply();
  assert.equal(ui.nodes.verdict.textContent, '—');
  assert.equal(ui.nodes.verdict.dataset.tone, undefined);
});
`````

NEW:
`````text
  for (const id of writeControls) assert.equal(ui.nodes[id].disabled, true, id);
});
`````

## PAIR 23
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 262-277 at the base; the nearest definition above the change is `jumpValues` (line 120). OLD has 16 lines, NEW has 1 line: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
});

test('choosing another run clears the failure mark on the verdict card while it loads', () => {
  const start = source.indexOf('  function selectRun(slug)');
  const end = source.indexOf('  function renderList()', start);
  assert.ok(start !== -1 && end > start, 'the real run chooser must exist');
  const nothing = () => {};
  const tones = [];
  const context = {state: {selected: 'rejected', detailRevision: 0}, $: () => ({}), set: nothing,
    setTone: (id, bad) => tones.push([id, bad]), remember: nothing, renderList: nothing,
    renderWoprRun: nothing, loadDetail: nothing};
  vm.createContext(context);
  vm.runInContext(source.slice(start, end) + '\nthis.choose = selectRun;', context);
  context.choose('other');
  assert.deepEqual(tones, [['verdict', false]]);
});
`````

NEW:
`````text
});
`````

## PAIR 24
FILE: tests/dashboard_run.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {test} = require('node:test');
const {assets, openPage, run} = require('./dashboard_page.cjs');

const html = fs.readFileSync(path.join(assets, 'index.html'), 'utf8');
const between = (from, to) => html.slice(html.indexOf(`id="${from}"`), html.indexOf(`id="${to}"`));
const has = (part, id) => part.includes(`id="${id}"`);

test('the token totals are in Outcomes, and the run holds its own time, turns and verdict', () => {
  const runView = between('activity-view', 'outcomes-view');
  const strip = runView.slice(runView.indexOf('class="evidence-strip"'), runView.indexOf('id="review-panel"'));
  for (const id of ['offloaded-tokens', 'accepted-tokens', 'token-coverage']) {
    assert.ok(has(between('outcomes-view', 'data-warnings'), id), id);
  }
  for (const id of ['worker-time', 'turns', 'verdict', 'verification', 'tokens', 'file-count']) assert.ok(has(strip, id), id);
  assert.doesNotMatch(runView, /class="metric/);
});

test('the run says when it started, how long it worked and what its review took', async () => {
  const done = run('done', 0, {turns: 7, tool_calls: 9, verdict: 'accept', needs_review: false, review_seconds: 252});
  const page = await openPage({runs: [done], summary: {total: 1}});
  const text = id => page.$(id).textContent;
  assert.match(text('run-started'), /^Started [A-Z][a-z]{2} \d+, 12:00 PM$/);
  assert.deepEqual(['worker-time', 'turns', 'verdict', 'verdict-note'].map(text), ['1m 35s', '7 / 9', 'Accepted', 'Review time 4m 12s']);
});

test('the verdict says so far while the timer runs, and nothing before it', async () => {
  const server = {runs: [run('one')], summary: {total: 1}};
  const page = await openPage(server);
  assert.equal(page.$('verdict-note').textContent, '');
  server.runs = [run('one', 0, {review_in_progress: true, review_elapsed_s: 61})];
  await page.refresh();
  assert.deepEqual([page.$('verdict').textContent, page.$('verdict-note').textContent], ['Reviewing', '1m 1s so far']);
  server.runs = [run('one', 0, {verdict: 'accept', needs_review: false, started: null})];
  await page.refresh();
  assert.deepEqual([page.$('verdict-note').textContent, page.$('run-started').textContent],
    ['Review time not recorded', 'Date not recorded']);
});
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/dashboard_run.test.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_offloading.test.cjs tests/dashboard_repository_controller.test.cjs tests/dashboard_run.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 79, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B6: the review buttons follow the reader while the timer runs

~~~~~~~~text
Dashboard change 2, brief B6 (the review buttons follow the reader while the timer runs). Briefs B1 to B5 are already in this tree. While the review timer runs, a small row with the time, Accept, Reject and a note button stays at the top of the window. After a decision it stays until another run is opened. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_run.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_review.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
8 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/dashboard_review.test.cjs`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 363-364 at the base; the nearest definition above the change is `keepNoteDraft` (line 357). OLD has 2 lines, NEW has 16 lines.

OLD:
`````text
  }
  function renderReviewControls(run) {
`````

NEW:
`````text
  }
  // The server's count, carried on by this browser's clock until the next read.
  function renderElapsed(run) {
    if (state.timer?.run !== run) state.timer = {run, at: Date.now()};
    const time = duration(run.review_elapsed_s + (Date.now() - state.timer.at) / 1000);
    set('review-timer', time);
    set('verdict-note', `${time} so far`);
  }
  const noteShown = () => $('note-toggle').getAttribute('aria-expanded') === 'true';
  function showNote(open) {
    $('note-toggle').setAttribute('aria-expanded', String(open));
    set('note-toggle', open ? 'Hide note' : $('review-panel').classList.contains('review-slim') ? 'Add note' : 'Add a review note (optional)');
    $('note-field').hidden = !open || $('review-form').hidden;
  }
  const focusQuietly = node => node.focus({preventScroll: true});
  function renderReviewControls(run) {
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 367-375 at the base; the nearest definition above the change is `renderReviewControls` (line 364). OLD has 9 lines, NEW has 18 lines.

OLD:
`````text
    const eligible = Boolean(!settled && run.review_eligible && !run.resumed_by);
    $('review-panel').classList.toggle('review-actionable', eligible);
    $('review-form').hidden = !eligible;
    $('review-summary').hidden = eligible;
    if (settled) {
      set('review-summary-title', {accept: 'Accepted', reject: 'Rejected', cleanup: 'Cleanup'}[run.verdict] || 'Review saved');
      const timing = run.review_seconds != null ? `${duration(run.review_seconds)} recorded review time` : 'Review time not recorded';
      set('review-summary-note', timing + (run.note ? ` · ${run.note}` : ''));
    } else if (run.resumed_by) {
`````

NEW:
`````text
    const eligible = Boolean(!settled && run.review_eligible && !run.resumed_by);
    const running = eligible && Boolean(run.review_in_progress);
    const panel = $('review-panel');
    // The row follows the page while the timer runs, and stays with it after the decision.
    const following = running || (settled && panel.dataset.slug === run.slug && panel.classList.contains('review-following'));
    panel.dataset.slug = run.slug;
    for (const [state, on] of [['actionable', eligible], ['following', following], ['slim', running], ['settled', settled]]) {
      panel.classList.toggle('review-' + state, on);
    }
    $('review-form').hidden = !eligible;
    $('review-hint').hidden = !eligible;
    $('review-summary').hidden = eligible;
    if (settled) {
      const time = run.review_seconds != null ? `review time ${duration(run.review_seconds)}` : 'review time not recorded';
      set('review-summary-title', `${presentation.verdictText(run.verdict)} · ${time}`);
      // The following row stays small; the saved note is also under the activity.
      set('review-summary-note', following ? '' : run.note);
    } else if (run.resumed_by) {
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 383-388 at the base; the nearest definition above the change is `renderReviewControls` (line 364). OLD has 6 lines, NEW has 9 lines.

OLD:
`````text
    }
    $('start-review').disabled = state.reviewBusy || Boolean(state.taskTypeBusy) || !eligible || run.review_in_progress;
    $('start-review').textContent = run.review_in_progress ? 'Review started' : 'Start Review';
    $('accept-review').disabled = state.reviewBusy || Boolean(state.taskTypeBusy) || !eligible || !run.review_in_progress;
    $('reject-review').disabled = state.reviewBusy || Boolean(state.taskTypeBusy) || !eligible || !run.review_in_progress;
    $('review-note').disabled = state.reviewBusy || !eligible;
`````

NEW:
`````text
    }
    const locked = state.reviewBusy || Boolean(state.taskTypeBusy) || !eligible;
    $('start-review').hidden = running;
    $('start-review').disabled = locked || running;
    $('accept-review').disabled = locked || !running;
    $('reject-review').disabled = locked || !running;
    $('review-timer').hidden = !running;
    if (running) renderElapsed(run);
    $('review-note').disabled = state.reviewBusy || !eligible;
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 393-394 at the base; the nearest definition above the change is `renderReviewControls` (line 364). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
      $('review-note').dataset.slug = run.slug;
    } else if ($('review-note').dataset.slug !== run.slug) {
`````

NEW:
`````text
      $('review-note').dataset.slug = run.slug;
      showNote(false);
    } else if ($('review-note').dataset.slug !== run.slug) {
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 397-401 at the base; the nearest definition above the change is `renderReviewControls` (line 364). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
      // A restored note is sent with the decision, so it must be in sight.
      if ($('review-note').value) $('review-note-details').open = true;
    }
    set('review-controls-state', settled ? 'Review saved' : run.resumed_by ? `Superseded by ${run.resumed_by}` : !eligible ? 'Wait for the worker to finish' : run.review_in_progress ? `${duration(run.review_elapsed_s)} · Timer running` : 'Start review to begin timing');
    let feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
`````

NEW:
`````text
      // A restored note is sent with the decision, so it must be in sight.
      showNote(Boolean($('review-note').value));
    } else showNote(noteShown());
    set('review-controls-state', settled ? '' : run.resumed_by ? `Superseded by ${run.resumed_by}` : !eligible ? 'Wait for the worker to finish' : 'Start review to begin timing');
    let feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 412-413 at the base; the nearest definition above the change is `renderReviewControls` (line 364). OLD has 2 lines, NEW has 6 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
    if (state.selected) keepNoteDraft(state.selected, $('review-note').value);
  });
`````

NEW:
`````text
    if (state.selected) keepNoteDraft(state.selected, $('review-note').value);
  });
  $('note-toggle').addEventListener('click', () => {
    showNote(!noteShown());
    if (noteShown()) focusQuietly($('review-note'));
  });
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 447-448 at the base; the nearest definition above the change is `performReview` (line 414). OLD has 2 lines, NEW has 5 lines.

OLD:
`````text
  $('reject-review').addEventListener('click', () => performReview('reject'));
  function renderRepositoryScope() {
`````

NEW:
`````text
  $('reject-review').addEventListener('click', () => performReview('reject'));
  setInterval(() => {
    if (state.detail?.review_in_progress && !state.stale) renderElapsed(state.detail);
  }, 1000);
  function renderRepositoryScope() {
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 554-556 at the base; the nearest definition above the change is `selectRun` (line 550). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    state.detailRevision++;
    for (const id of ['start-review', 'accept-review', 'reject-review', 'review-note', 'task-type']) $(id).disabled = true;
    remember('run', slug);
`````

NEW:
`````text
    state.detailRevision++;
    $('review-panel').classList.remove('review-following');
    remember('run', slug);
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 879-883 at the base; the nearest definition above the change is `renderDetail` (line 871). OLD has 5 lines, NEW has 7 lines.

OLD:
`````text
    set('turns', `${number(run.turns)} / ${number(run.tool_calls)}`);
    set('verdict', {accept: 'Accepted', reject: 'Rejected', cleanup: 'Cleanup'}[run.verdict] || (run.resumed_by ? 'Superseded' : run.review_in_progress ? 'Reviewing' : 'Pending'));
    set('verdict-note', run.review_in_progress ? `${duration(run.review_elapsed_s)} so far`
      : run.review_seconds != null ? `Review time ${duration(run.review_seconds)}` : run.verdict ? 'Review time not recorded' : '');
    set('run-slug', run.slug);
`````

NEW:
`````text
    set('turns', `${number(run.turns)} / ${number(run.tool_calls)}`);
    // A label that only says what is still to do is no verdict.
    const review = run.verdict || run.resumed_by || run.review_in_progress ? presentation.reviewState(run) : null;
    set('verdict', review?.text ?? 'None yet');
    // While the timer runs, renderElapsed writes this line.
    if (!run.review_in_progress) set('verdict-note', run.review_seconds != null ? `Review time ${duration(run.review_seconds)}` : run.verdict ? 'Review time not recorded' : '');
    set('run-slug', run.slug);
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 77-84 at the base. OLD has 8 lines, NEW has 19 lines.

OLD:
`````text
          <section id="review-panel" class="review-controls" aria-labelledby="review-controls-heading">
            <div class="section-head"><h3 id="review-controls-heading" data-help="review-actions">Review this run</h3><span id="review-controls-state" class="secondary"></span></div>
            <div id="review-summary" hidden><strong id="review-summary-title"></strong><p id="review-summary-note" class="secondary"></p></div>
            <div id="review-form">
              <div class="review-buttons"><button id="start-review" type="button" disabled>Start Review</button><button id="accept-review" type="button" disabled>Accept</button><button id="reject-review" type="button" disabled>Reject</button></div>
              <details id="review-note-details" class="review-note-details"><summary>Add a review note (optional)</summary><label for="review-note" class="review-note-label">What did you check or find?</label><textarea id="review-note" rows="2" maxlength="2000" placeholder="Record your findings…"></textarea></details>
              <p class="secondary review-hint">Start the timer before inspecting the files and checks below. Accept or Reject saves the review outcome, elapsed review time and optional note. You or your AI agent handle merging, retrying and cleanup separately.</p>
            </div>
`````

NEW:
`````text
          <p id="review-hint" class="secondary review-hint">Start the timer before inspecting the files and checks below. Accept or Reject saves the review outcome, elapsed review time and optional note. You or your AI agent handle merging, retrying and cleanup separately.</p>
          <section id="review-panel" class="review-controls" aria-labelledby="review-controls-heading">
            <div class="section-head review-head"><h3 id="review-controls-heading" data-help="review-actions">Review this run</h3><span id="review-controls-state" class="secondary"></span></div>
            <div id="review-summary" hidden>
              <div><strong id="review-summary-title" tabindex="-1"></strong><p id="review-summary-note" class="secondary"></p></div>
            </div>
            <div id="review-form">
              <div class="review-buttons">
                <span id="review-timer" role="timer" tabindex="-1" aria-label="Review timer running" title="Review timer" hidden></span>
                <button id="start-review" type="button" disabled>Start Review</button>
                <button id="accept-review" type="button" disabled>Accept</button>
                <button id="reject-review" type="button" disabled>Reject</button>
                <button id="note-toggle" type="button" aria-expanded="false" aria-controls="note-field">Add a review note (optional)</button>
              </div>
            </div>
            <div id="note-field" hidden>
              <label for="review-note" class="review-note-label">What did you check or find?</label>
              <textarea id="review-note" rows="2" maxlength="2000" placeholder="Record your findings…"></textarea>
            </div>
`````

## PAIR 11
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 64-66 at the base; the nearest definition above the change is `ending` (line 54). OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
  const VERDICTS = {accept: ['Accepted', 'accent'], reject: ['Rejected', 'danger'], cleanup: ['Cleanup', 'muted']};

  function reviewState(run) {
`````

NEW:
`````text
  const VERDICTS = {accept: ['Accepted', 'accent'], reject: ['Rejected', 'danger'], cleanup: ['Cleanup', 'muted']};

  const verdictText = verdict => VERDICTS[verdict][0];

  function reviewState(run) {
`````

## PAIR 12
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 175-176 at the base; the nearest definition above the change is `sentences` (line 170). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
  return {taskTitle, ending, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine,
    scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences, counted, whole};
`````

NEW:
`````text
  return {taskTitle, ending, verdictText, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine,
    scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences, counted, whole};
`````

## PAIR 13
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 101-109 at the base. OLD has 9 lines, NEW has 10 lines.

OLD:
`````text
.run-jump-control{display:none}.run-jump-control select{width:100%;min-width:0;padding:8px 10px;background:var(--inset);font-size:12px;text-overflow:ellipsis}
.review-controls{padding:14px 0;margin:18px 0}.review-controls .section-head{margin-bottom:8px}.review-buttons{margin:8px 0}.review-hint{line-height:1.7;margin-top:9px}.review-feedback:empty{display:none}.review-feedback{min-height:0}.review-controls .review-note-details{margin:8px 0}.review-note-details summary{color:var(--muted);font-size:11px}.review-note-label{margin-top:10px}
.review-actionable{position:sticky;top:10px;z-index:5;padding:14px;background:var(--surface);border:1px solid var(--line);border-radius:8px;box-shadow:0 6px 18px light-dark(#1b2c4a0c,#0005)}
#review-summary{display:grid;gap:5px}#review-summary-title{font-size:13px;font-weight:500}#review-summary-note{line-height:1.8;overflow-wrap:anywhere}
#files-details,#verify-details{scroll-margin-top:240px;margin:18px 0}#files-details>summary,#verify-details>summary{font-weight:500}#task-details{margin:22px 0}
.review-history{padding-top:14px;margin:6px 0 18px;border-top:1px solid var(--line)}.review-history h4{font-size:12px;font-weight:500;margin:0 0 5px}#review-events{display:grid;gap:8px;margin-top:10px}.review-event{display:grid;gap:4px;width:100%;text-align:left;padding:10px 12px}.review-event-label{font-size:11px}.review-event-time{font:10px/1.5 var(--mono);color:var(--muted)}.review-event[aria-pressed=true]{background:var(--accent-soft);border-color:var(--accent)}.review-event[data-outcome=failed] .review-event-label{color:var(--danger)}
.fit-method{margin-top:16px}.fit-method p{margin-top:10px;max-width:850px}
:root[data-theme=wopr] .scope-badge{border-radius:2px;color:var(--neon-cyan)}:root[data-theme=wopr] .review-event[aria-pressed=true]{border-color:var(--neon-magenta)}:root[data-theme=wopr] .review-actionable{border-radius:2px;border-top-color:var(--neon-cyan)}:root[data-theme=wopr] .review-history h4{font:22px VT323,var(--mono)}
:root[data-theme=wopr] .repository-scope{border-radius:2px;border-left-color:var(--neon-cyan)}:root[data-theme=wopr] .repository-control select:focus-visible{outline-color:var(--neon-cyan)}
`````

NEW:
`````text
.run-jump-control{display:none}.run-jump-control select{width:100%;min-width:0;padding:8px 10px;background:var(--inset);font-size:12px;text-overflow:ellipsis}
.review-controls{padding:14px 0;margin:18px 0}.review-controls .section-head{margin-bottom:8px}.review-buttons{margin:8px 0}.review-hint{line-height:1.7;margin-top:1.125rem}.review-feedback:empty{display:block;margin:0}.review-feedback{min-height:0}.review-note-label{margin-top:10px}
.review-actionable,.review-following{padding:0.625rem 0.75rem;background:var(--surface);border:1px solid var(--line);border-radius:0.5rem}
.review-following{position:sticky;top:0.625rem;z-index:5;box-shadow:0 0.375rem 1.125rem light-dark(#1b2c4a18,#0008)}
#review-summary{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:0.625rem}#review-summary-title{font-size:0.875rem;font-weight:500}#review-summary-note{line-height:1.8;overflow-wrap:anywhere}
#files-details,#verify-details{scroll-margin-top:5rem;margin:18px 0}#files-details>summary,#verify-details>summary{font-weight:500}#task-details{margin:22px 0}
.review-history{padding-top:14px;margin:6px 0 18px;border-top:1px solid var(--line)}.review-history h4{font-size:12px;font-weight:500;margin:0 0 5px}#review-events{display:grid;gap:8px;margin-top:10px}.review-event{display:grid;gap:4px;width:100%;text-align:left;padding:10px 12px}.review-event-label{font-size:11px}.review-event-time{font:10px/1.5 var(--mono);color:var(--muted)}.review-event[aria-pressed=true]{background:var(--accent-soft);border-color:var(--accent)}.review-event[data-outcome=failed] .review-event-label{color:var(--danger)}
.fit-method{margin-top:16px}.fit-method p{margin-top:10px;max-width:850px}
:root[data-theme=wopr] .scope-badge{border-radius:2px;color:var(--neon-cyan)}:root[data-theme=wopr] .review-event[aria-pressed=true]{border-color:var(--neon-magenta)}:root[data-theme=wopr] :is(.review-actionable,.review-following){border-radius:2px;border-top-color:var(--neon-cyan)}:root[data-theme=wopr] .review-history h4{font:22px VT323,var(--mono)}
:root[data-theme=wopr] .repository-scope{border-radius:2px;border-left-color:var(--neon-cyan)}:root[data-theme=wopr] .repository-control select:focus-visible{outline-color:var(--neon-cyan)}
`````

## PAIR 14
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 119-120 at the base. OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
@media(max-width:500px){.repository-scope{padding:12px;margin-top:-6px}.repository-control{grid-template-columns:auto minmax(0,1fr);gap:7px}.repository-control>span{justify-self:start}.repository-control select{grid-column:1/-1;font-size:16px}}
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:24px}.review-actionable{top:4px;padding:11px}.review-buttons button{padding:8px 10px}.run-filters button{font-size:11px}.run-jump-control select{font-size:16px}.scope-label{font-size:9px}}
`````

NEW:
`````text
@media(max-width:500px){.repository-scope{padding:12px;margin-top:-6px}.repository-control{grid-template-columns:auto minmax(0,1fr);gap:7px}.repository-control>span{justify-self:start}.repository-control select{grid-column:1/-1;font-size:16px}}
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:24px}.review-following{top:0.25rem}.review-actionable,.review-following{padding:0.5rem}.review-buttons button{padding:8px 10px}.run-filters button{font-size:11px}.run-jump-control select{font-size:16px}.scope-label{font-size:9px}}
`````

## PAIR 15
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 135 at the base. OLD has 1 line, NEW has 11 lines.

OLD:
`````text
#review-newest{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
`````

NEW:
`````text
#review-newest{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}

/* The review row: it follows the page only while the timer runs, or right after a decision. */
.review-controls{margin-top:0.625rem}
.review-slim .review-head,.review-settled .review-head{display:none}
.review-slim .review-buttons{margin:0;align-items:center;gap:0.375rem}
.review-slim .review-buttons button{padding:0.375rem 0.625rem}
#review-timer{min-width:3.5rem;font:600 0.875rem var(--mono);font-variant-numeric:tabular-nums;color:var(--accent)}
:is(.review-slim,.review-settled) .review-feedback:not(.review-error){position:absolute;width:1px;height:1px;margin:0;overflow:hidden;clip-path:inset(50%)}
@media(max-height:520px){.review-following{position:static}}
@media(max-width:500px){.review-slim .review-buttons button{padding:0.375rem 0.5rem}}
`````

## PAIR 16
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 99-101 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    chips: () => {}, element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task', startedLine: () => ''}, document: {activeElement: null}};
  vm.createContext(context);
`````

NEW:
`````text
    chips: () => {}, element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task', startedLine: () => '', reviewState: () => null}, document: {activeElement: null}};
  vm.createContext(context);
`````

## PAIR 17
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 213-215 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title', 'review-summary-note',
    'start-review', 'accept-review', 'reject-review', 'review-note', 'review-note-details', 'review-controls-state',
    'review-feedback', 'repository']
`````

NEW:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title', 'review-summary-note',
    'start-review', 'accept-review', 'reject-review', 'review-note', 'note-field', 'note-toggle', 'review-hint', 'review-timer', 'verdict-note', 'review-controls-state',
    'review-feedback', 'repository']
`````

## PAIR 18
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 272-275 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
  ui.renderReviewControls(run);
  assert.match(ui.nodes['review-controls-state'].textContent, /1m 5s/);
  assert.match(ui.nodes['review-controls-state'].textContent, /running|in progress/i);
  assert.equal(ui.nodes['review-form'].hidden, false);
`````

NEW:
`````text
  ui.renderReviewControls(run);
  assert.equal(ui.nodes['review-timer'].textContent, '1m 5s');
  assert.equal(ui.nodes['review-timer'].hidden, false);
  assert.equal(ui.nodes['review-form'].hidden, false);
`````

## PAIR 19
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 295-298 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `));`.

OLD:
`````text
    assert.doesNotMatch(ui.nodes['review-panel'].className, /\breview-actionable\b/);
    assert.equal(ui.nodes['review-summary-title'].textContent, title);
    assert.match(ui.nodes['review-summary-note'].textContent, /1m 12s/);
    assert.ok(ui.nodes['review-summary-note'].textContent.includes(note));
`````

NEW:
`````text
    assert.doesNotMatch(ui.nodes['review-panel'].className, /\breview-actionable\b/);
    assert.equal(ui.nodes['review-summary-title'].textContent, `${title} · review time 1m 12s`);
    assert.ok(ui.nodes['review-summary-note'].textContent.includes(note));
`````

## PAIR 20
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 306-311 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 6 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  ui.renderReviewControls({...ui.state.detail, review_seconds: null});
  assert.match(ui.nodes['review-summary-note'].textContent, /time not recorded|not timed/i);
  assert.doesNotMatch(ui.nodes['review-summary-note'].textContent, /0s/);
  ui.renderReviewControls({...ui.state.detail, review_seconds: 0});
  assert.match(ui.nodes['review-summary-note'].textContent, /0s/);
});
`````

NEW:
`````text
  ui.renderReviewControls({...ui.state.detail, review_seconds: null});
  assert.match(ui.nodes['review-summary-title'].textContent, /review time not recorded$/);
  ui.renderReviewControls({...ui.state.detail, review_seconds: 0});
  assert.match(ui.nodes['review-summary-title'].textContent, /review time 0s$/);
});
`````

## PAIR 21
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 644-648 at the base; the nearest definition above the change is `typeNote` (line 558). OLD has 5 lines, NEW has 5 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  ui.renderReviewControls({...run, slug: 'another-run'});
  assert.ok(!ui.nodes['review-note-details'].open);
  ui.renderReviewControls(run);
  assert.equal(ui.nodes['review-note-details'].open, true);
});
`````

NEW:
`````text
  ui.renderReviewControls({...run, slug: 'another-run'});
  assert.equal(ui.nodes['note-field'].hidden, true);
  ui.renderReviewControls(run);
  assert.equal(ui.nodes['note-field'].hidden, false);
});
`````

## PAIR 22
FILE: tests/dashboard_run.test.cjs
KIND: edit_file
old is lines 34-36 at the base. OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 4 characters: `})];`.

OLD:
`````text
  await page.refresh();
  assert.deepEqual([page.$('verdict').textContent, page.$('verdict-note').textContent], ['Reviewing', '1m 1s so far']);
  server.runs = [run('one', 0, {verdict: 'accept', needs_review: false, started: null})];
`````

NEW:
`````text
  await page.refresh();
  assert.deepEqual([page.$('verdict').textContent, page.$('verdict-note').textContent], ['In review', '1m 1s so far']);
  server.runs = [run('one', 0, {verdict: 'accept', needs_review: false, started: null})];
`````

## PAIR 23
FILE: tests/dashboard_run.test.cjs
KIND: edit_file
old is lines 39-40 at the base. OLD has 2 lines, NEW has 13 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
    ['Review time not recorded', 'Date not recorded']);
});
`````

NEW:
`````text
    ['Review time not recorded', 'Date not recorded']);
});

test('the verdict in the strip has the words of the review label, and None yet without a record', async () => {
  const open = {needs_review: false, review_eligible: false};
  for (const [more, words] of [
    [{verdict: 'reject'}, 'Rejected'], [{verdict: 'cleanup'}, 'Cleanup'], [{resumed_by: 'two'}, 'Superseded'],
    [{}, 'None yet'], [{needs_review: false}, 'None yet'],
    [{...open, activity_state: 'running', status: 'running'}, 'None yet'], [{...open, activity_state: 'unknown'}, 'None yet']]) {
    const page = await openPage({runs: [run('one', 0, more)], summary: {total: 1}});
    assert.equal(page.$('verdict').textContent, words, JSON.stringify(more));
  }
});
`````

## PAIR 24
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 248-250 at the base; the nearest definition above the change is `jumpValues` (line 120). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title',
    'review-summary-note', 'review-note-details', 'review-history', 'review-events']) {
    assert.equal((html.match(new RegExp(`\\bid="${id}"`, 'g')) || []).length, 1,
`````

NEW:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title',
    'review-summary-note', 'note-field', 'review-history', 'review-events']) {
    assert.equal((html.match(new RegExp(`\\bid="${id}"`, 'g')) || []).length, 1,
`````

## PAIR 25
FILE: tests/dashboard_review.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const assert = require('node:assert/strict');
const {test} = require('node:test');
const {openPage, run} = require('./dashboard_page.cjs');

// Start, Accept and Reject as the server applies them.
function post(run, {action, note}) {
  if (action === 'start') Object.assign(run, {review_in_progress: true, review_elapsed_s: 5});
  else Object.assign(run, {verdict: action, review_in_progress: false, needs_review: false, review_seconds: 252, note});
}
const open = (runs, more) => {
  const server = {runs, post, summary: {total: runs.length}, ...more};
  return openPage(server).then(page => Object.assign(page, {server}));
};
const classes = page => ['following', 'slim', 'settled']
  .filter(name => page.$('review-panel').classList.contains('review-' + name));
const focused = page => page.document.activeElement?.id;
const text = (page, id) => page.$(id).textContent;

test('the box stays in place until the timer runs, then one row follows', async () => {
  const page = await open([run('one')]);
  assert.deepEqual(classes(page), []);
  assert.equal(page.$('review-timer').hidden, true);
  assert.equal(page.$('review-hint').hidden, false);
  assert.equal(text(page, 'note-toggle'), 'Add a review note (optional)');
  await page.press('start-review');
  assert.deepEqual(classes(page), ['following', 'slim']);
  assert.equal(page.$('review-timer').hidden, false);
  assert.equal(text(page, 'review-timer'), '5s');
  assert.equal(page.$('start-review').hidden, true);
  assert.equal(text(page, 'note-toggle'), 'Add note');
});

test('after a decision the row keeps following, until another run is opened', async () => {
  const page = await open([run('one'), run('two', 0, {verdict: 'reject', needs_review: false})]);
  await page.press('start-review');
  await page.press('accept-review');
  assert.deepEqual(classes(page), ['following', 'settled']);
  assert.equal(text(page, 'review-summary-title'), 'Accepted · review time 4m 12s');
  assert.equal(text(page, 'review-feedback'), 'Accepted. Decision and review time saved.');
  assert.equal(page.$('review-hint').hidden, true);
  assert.equal(text(page, 'review-controls-state'), '');
  await page.refresh();
  assert.deepEqual(classes(page), ['following', 'settled']);
  await page.choose('two');
  assert.deepEqual(classes(page), ['settled']);
  assert.equal(text(page, 'review-summary-title'), 'Rejected · review time not recorded');
  await page.choose('one');
  assert.deepEqual(classes(page), ['settled']);
});

test('the timer counts each second between refreshes, and stops while contact is lost', async () => {
  const page = await open([run('one', 0, {review_in_progress: true, review_elapsed_s: 61})], {now: 1000});
  assert.equal(text(page, 'review-timer'), '1m 1s');
  page.server.now = 3000;
  await page.tick(1000);
  assert.deepEqual(['review-timer', 'verdict-note'].map(id => text(page, id)), ['1m 3s', '1m 3s so far']);
  page.server.lost = true;
  await page.refresh();
  page.server.now = 60000;
  await page.tick(1000);
  assert.equal(text(page, 'review-timer'), '1m 3s');
});

test('the note opens and closes from the row, and a restored note is open', async () => {
  const page = await open([run('one'), run('two')], {stored: {'dirtywork.note.two': 'Seen before'}});
  assert.equal(page.$('note-field').hidden, true);
  await page.press('note-toggle');
  assert.deepEqual([page.$('note-field').hidden, text(page, 'note-toggle'), focused(page)], [false, 'Hide note', 'review-note']);
  await page.refresh();
  assert.equal(page.$('note-field').hidden, false);
  await page.press('note-toggle');
  assert.equal(page.$('note-field').hidden, true);
  await page.choose('two');
  assert.deepEqual([page.$('note-field').hidden, page.$('review-note').value], [false, 'Seen before']);
});
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/dashboard_review.test.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_offloading.test.cjs tests/dashboard_review.test.cjs tests/dashboard_run.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 61, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B7: a second Enter after Start Review decides nothing

~~~~~~~~text
Dashboard change 2, brief B7 (a second Enter after Start Review decides nothing). Briefs B1 to B6 are already in this tree. After Start Review the keyboard focus goes to the timer, never to Accept. A control that goes away hands the focus on, and the following row does not cover the control that has the keyboard focus. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_review.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 450-451 at the base; the nearest definition above the change is `performReview` (line 445). OLD has 2 lines, NEW has 5 lines.

OLD:
`````text
    const note = noteDraft(slug);
    state.reviewBusy = true;
`````

NEW:
`````text
    const note = noteDraft(slug);
    const pressed = $(action + '-review');
    const held = document.activeElement === pressed; // disabling it drops the focus
    let saved = false;
    state.reviewBusy = true;
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 463-464 at the base; the nearest definition above the change is `performReview` (line 445). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 4 characters: `'');`.

OLD:
`````text
      if (!response.ok) throw new Error(payload.error || 'Could not save the review.');
      if (action !== 'start') keepNoteDraft(slug, '');
`````

NEW:
`````text
      if (!response.ok) throw new Error(payload.error || 'Could not save the review.');
      saved = true;
      if (action !== 'start') keepNoteDraft(slug, '');
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 472-473 at the base; the nearest definition above the change is `performReview` (line 445). OLD has 2 lines, NEW has 6 lines.

OLD:
`````text
      if (state.detail?.slug === state.selected) { renderReviewControls(state.detail); renderTaskType(state.detail); }
      refresh();
`````

NEW:
`````text
      if (state.detail?.slug === state.selected) { renderReviewControls(state.detail); renderTaskType(state.detail); }
      // Never to Accept: after Start Review a second Enter must decide nothing.
      if (held && state.selected === slug && [document.body, pressed].includes(document.activeElement)) {
        focusQuietly(!saved ? pressed : $(action === 'start' ? 'review-timer' : 'review-summary-title'));
      }
      refresh();
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 481-482 at the base; the nearest definition above the change is `performReview` (line 445). OLD has 2 lines, NEW has 14 lines.

OLD:
`````text
  }, 1000);
  function renderRepositoryScope() {
`````

NEW:
`````text
  }, 1000);
  // The following row must not cover the control that has the focus.
  document.addEventListener('focusin', event => {
    const box = $('review-panel');
    if (!event.target.matches(':focus-visible') || box.contains(event.target) || !box.classList.contains('review-following')) return;
    requestAnimationFrame(() => {
      if (getComputedStyle(box).position !== 'sticky') return;
      const target = event.target.getBoundingClientRect(), cover = box.getBoundingClientRect();
      if (target.top < cover.bottom && target.bottom > cover.top && target.left < cover.right && target.right > cover.left) {
        scrollBy(0, target.top - cover.bottom - 12);
      }
    });
  });
  function renderRepositoryScope() {
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 526-527 at the base; the nearest definition above the change is `renderTopLine` (line 520). OLD has 2 lines, NEW has 12 lines.

OLD:
`````text
  }
  function applyRepositoryScope() {
`````

NEW:
`````text
  }
  // The run's panel, or what stands in for it while the run is on the way.
  function showPanel(ready) {
    $('run-panel').hidden = !ready;
    $('run-loading').hidden = ready || !state.selected;
    if (ready) return;
    state.detail = null;
    for (const id of ['start-review', 'accept-review', 'reject-review', 'review-note', 'task-type']) $(id).disabled = true;
    renderWoprRun(null);
    set('run-task', 'Loading selected run…');
  }
  function applyRepositoryScope() {
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 545-555 at the base; the nearest definition above the change is `applyRepositoryScope` (line 527). OLD has 11 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
      (state.repository === null || (state.detail.repo || '') === state.repository);
    $('run-panel').hidden = !hasDetail;
    $('run-loading').hidden = !state.selected || hasDetail;
    $('empty').hidden = snapshot.runs.length > 0;
    if (!hasDetail) {
      state.detail = null;
      for (const id of ['start-review', 'accept-review', 'reject-review', 'review-note', 'task-type']) $(id).disabled = true;
      renderWoprRun(null);
      set('run-task', 'Loading selected run…');
    }
    renderRepositoryScope();
`````

NEW:
`````text
      (state.repository === null || (state.detail.repo || '') === state.repository);
    showPanel(hasDetail);
    $('empty').hidden = snapshot.runs.length > 0;
    renderRepositoryScope();
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 591-596 at the base; the nearest definition above the change is `selectRun` (line 584). OLD has 6 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    renderList();
    $('run-panel').hidden = true;
    $('run-loading').hidden = false;
    renderWoprRun(null);
    set('run-task', 'Loading selected run…');
    loadDetail();
`````

NEW:
`````text
    renderList();
    showPanel(false);
    loadDetail();
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 905-908 at the base; the nearest definition above the change is `renderDetail` (line 905). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
  function renderDetail(run) {
    $('run-panel').hidden = false;
    $('run-loading').hidden = true;
    renderWoprRun(run);
`````

NEW:
`````text
  function renderDetail(run) {
    showPanel(true);
    renderWoprRun(run);
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 136-138 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
#review-newest{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}

/* The review row: it follows the page only while the timer runs, or right after a decision. */
`````

NEW:
`````text
#review-newest{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
/* The review row: it follows the page only while the timer runs, or right after a decision. */
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 144-145 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
:is(.review-slim,.review-settled) .review-feedback:not(.review-error){position:absolute;width:1px;height:1px;margin:0;overflow:hidden;clip-path:inset(50%)}
@media(max-height:520px){.review-following{position:static}}
`````

NEW:
`````text
:is(.review-slim,.review-settled) .review-feedback:not(.review-error){position:absolute;width:1px;height:1px;margin:0;overflow:hidden;clip-path:inset(50%)}
[tabindex="-1"]:focus-visible{outline:2px solid var(--accent);outline-offset:0.25rem}
@media(max-height:520px){.review-following{position:static}}
`````

## PAIR 11
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 96-98 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
`````

NEW:
`````text
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing, showPanel: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
`````

## PAIR 12
FILE: tests/dashboard_review.test.cjs
KIND: edit_file
old is lines 19-20 at the base; the nearest definition above the change is `post` (line 6). OLD has 2 lines, NEW has 2 lines. The last line of NEW ends with exactly these 5 characters: `')]);`.

OLD:
`````text
test('the box stays in place until the timer runs, then one row follows', async () => {
  const page = await open([run('one')]);
`````

NEW:
`````text
test('the box stays in place until the timer runs, then one row follows with the focus on the timer', async () => {
  const page = await open([run('one')]);
`````

## PAIR 13
FILE: tests/dashboard_review.test.cjs
KIND: edit_file
old is lines 30-31 at the base; the nearest definition above the change is `post` (line 6). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  assert.equal(text(page, 'note-toggle'), 'Add note');
});
`````

NEW:
`````text
  assert.equal(text(page, 'note-toggle'), 'Add note');
  assert.equal(focused(page), 'review-timer');
});
`````

## PAIR 14
FILE: tests/dashboard_review.test.cjs
KIND: edit_file
old is lines 39-40 at the base; the nearest definition above the change is `post` (line 6). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
  assert.equal(text(page, 'review-feedback'), 'Accepted. Decision and review time saved.');
  assert.equal(page.$('review-hint').hidden, true);
`````

NEW:
`````text
  assert.equal(text(page, 'review-feedback'), 'Accepted. Decision and review time saved.');
  assert.equal(focused(page), 'review-summary-title');
  assert.equal(page.$('review-hint').hidden, true);
`````

## PAIR 15
FILE: tests/dashboard_review.test.cjs
KIND: edit_file
old is lines 74-75 at the base; the nearest definition above the change is `post` (line 6). OLD has 2 lines, NEW has 37 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  assert.deepEqual([page.$('note-field').hidden, page.$('review-note').value], [false, 'Seen before']);
});
`````

NEW:
`````text
  assert.deepEqual([page.$('note-field').hidden, page.$('review-note').value], [false, 'Seen before']);
});

test('a control focused under the following row is scrolled out from under it', async () => {
  const page = await open([run('one', 0, {review_in_progress: true})]);
  const box = (rect, keyboard = true) => ({getBoundingClientRect: () => rect, matches: () => keyboard});
  page.$('review-panel').getBoundingClientRect = () => ({top: 10, bottom: 70, left: 0, right: 600});
  page.document.listeners.focusin({target: box({top: 40, bottom: 60, left: 20, right: 90}, false)});
  assert.equal(page.document.scrolledBy, undefined, 'a click moves nothing');
  page.document.listeners.focusin({target: box({top: 40, bottom: 60, left: 20, right: 90})});
  assert.equal(page.document.scrolledBy, 40 - 70 - 12);
  delete page.document.scrolledBy;
  page.document.listeners.focusin({target: box({top: 40, bottom: 60, left: 700, right: 900})});
  page.document.listeners.focusin({target: box({top: 90, bottom: 120, left: 20, right: 90})});
  assert.equal(page.document.scrolledBy, undefined);
});

test('a finished save does not take the focus from the search field', async () => {
  const page = await open([run('one', 0, {review_in_progress: true, review_elapsed_s: 1})]);
  page.$('accept-review').focus();
  page.$('accept-review').click();
  page.$('run-search').focus();
  await page.settle();
  assert.equal(text(page, 'review-summary-title'), 'Accepted · review time 4m 12s');
  assert.equal(focused(page), 'run-search');
});

test('a failed Start keeps the focus on Start Review', async () => {
  const page = await open([run('one')]);
  page.server.post = () => {
    // A browser drops the focus of a button while it is disabled.
    page.document.activeElement = page.document.body;
    throw new TypeError('Failed to fetch');
  };
  await page.press('start-review');
  assert.equal(focused(page), 'start-review');
});
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_review.test.cjs` (expect `pass 13, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B8: the next run to review is one click away

~~~~~~~~text
Dashboard change 2, brief B8 (the next run to review is one click away). Briefs B1 to B7 are already in this tree. After a decision a button opens the next run that waits for review: within the filter and search first, then outside them. A run opened this way starts at its title with the focus on Start Review, and no timer is started. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_page.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_review.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_next.test.cjs`, `tests/dashboard_opened.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
9 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. 2 files are new (`tests/dashboard_next.test.cjs`, `tests/dashboard_opened.test.cjs`): write each with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 6-8 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  const state = {allSnapshot: null, snapshot: null, repository: null, selected: null, detail: null, view: 'activity', limit: 8, query: '', busy: false,
    reviewBusy: false, stale: true, detailRevision: 0, reviewNotes: new Map(), reviewFeedback: null,
    taskTypeBusy: null, taskTypeFeedback: null};
`````

NEW:
`````text
  const state = {allSnapshot: null, snapshot: null, repository: null, selected: null, detail: null, view: 'activity', limit: 8, query: '', busy: false,
    reviewBusy: false, stale: true, opening: null, detailRevision: 0, reviewNotes: new Map(), reviewFeedback: null,
    taskTypeBusy: null, taskTypeFeedback: null};
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 377-379 at the base; the nearest definition above the change is `showNote` (line 372). OLD has 3 lines, NEW has 26 lines.

OLD:
`````text
  const focusQuietly = node => node.focus({preventScroll: true});
  function renderReviewControls(run) {
    $('repository').disabled = state.reviewBusy || Boolean(state.taskTypeBusy);
`````

NEW:
`````text
  const focusQuietly = node => node.focus({preventScroll: true});
  const nextRun = run => presentation.nextToReview(state.snapshot.runs, run.slug, {scope: state.runScope, query: state.query});
  // Where the keyboard goes once a review control is gone: never to Accept.
  function focusAfterReview() {
    focusQuietly($(!$('review-timer').hidden ? 'review-timer' : !$('next-review').hidden ? 'next-review' : 'review-summary-title'));
  }
  // A control that goes away must not take the keyboard with it. `held` had the focus before the
  // page changed: a browser drops the focus of a hidden control at once. A save under way moves it itself.
  function keepKeyboard(held) {
    if (!state.reviewBusy && !state.taskTypeBusy && (held?.hidden || held?.disabled) &&
        ['start-review', 'accept-review', 'reject-review', 'review-timer', 'next-review'].includes(held.id)) focusAfterReview();
  }
  function renderNextButton(run = state.detail) {
    const held = document.activeElement;
    const settled = Boolean(run?.verdict);
    const next = settled ? nextRun(run) : null;
    $('next-review').hidden = !next;
    $('next-none').hidden = !settled || Boolean(next);
    set('next-review', next?.outside ? 'Next run outside this filter' : 'Next run to review');
    set('next-none', `Nothing left to review${state.repository === null ? '' : ' in this repository'}.`);
    // Without a rendered run the next one is on its way.
    if (run) keepKeyboard(held);
  }
  function renderReviewControls(run) {
    const held = document.activeElement;
    $('repository').disabled = state.reviewBusy || Boolean(state.taskTypeBusy);
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 413-414 at the base; the nearest definition above the change is `renderReviewControls` (line 378). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
    if (running) renderElapsed(run);
    $('review-note').disabled = state.reviewBusy || !eligible;
`````

NEW:
`````text
    if (running) renderElapsed(run);
    renderNextButton(run);
    keepKeyboard(held);
    $('review-note').disabled = state.reviewBusy || !eligible;
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 478-480 at the base; the nearest definition above the change is `performReview` (line 445). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
      if (held && state.selected === slug && [document.body, pressed].includes(document.activeElement)) {
        focusQuietly(!saved ? pressed : $(action === 'start' ? 'review-timer' : 'review-summary-title'));
      }
`````

NEW:
`````text
      if (held && state.selected === slug && [document.body, pressed].includes(document.activeElement)) {
        if (saved) focusAfterReview();
        else focusQuietly(pressed);
      }
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 486-487 at the base; the nearest definition above the change is `performReview` (line 445). OLD has 2 lines, NEW has 22 lines.

OLD:
`````text
  $('reject-review').addEventListener('click', () => performReview('reject'));
  setInterval(() => {
`````

NEW:
`````text
  $('reject-review').addEventListener('click', () => performReview('reject'));
  // An opened run starts at its title once it is rendered. Opened for review, it also gets the
  // keyboard on Start Review or on a running timer. Never on Accept, where Enter would decide.
  function showOpened() {
    const run = state.detail;
    if (!run || state.opening?.slug !== run.slug) return;
    const {focus} = state.opening;
    state.opening = null;
    $('run-task').scrollIntoView({block: 'start'});
    if (focus) focusQuietly($(run.review_in_progress ? 'review-timer' : 'start-review'));
  }
  // It never starts the timer.
  function openRun(slug, focus) {
    tab('activity');
    selectRun(slug, {slug, focus});
    showOpened();
  }
  $('next-review').addEventListener('click', () => {
    const next = nextRun(state.detail);
    if (next) openRun(next.run.slug, true);
  });
  setInterval(() => {
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 570-571 at the base; the nearest definition above the change is `applyRepositoryScope` (line 557). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
      state.detail = null;
      state.detailRevision++;
`````

NEW:
`````text
      state.detail = null;
      state.opening = null;
      state.detailRevision++;
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 602-608 at the base; the nearest definition above the change is `applyRepositoryScope` (line 557). OLD has 7 lines, NEW has 7 lines.

OLD:
`````text
    const [newest] = presentation.filterRuns(state.snapshot.runs, {scope: 'review'});
    if (!newest) return;
    tab('activity');
    selectRun(newest.slug);
  });
  function selectRun(slug) {
    if (state.selected === slug) return;
`````

NEW:
`````text
    const [newest] = presentation.filterRuns(state.snapshot.runs, {scope: 'review'});
    if (newest) openRun(newest.slug, true);
  });
  // A pending open belongs to one selection, so each call replaces it.
  function selectRun(slug, opening = null) {
    state.opening = opening;
    if (state.selected === slug) return;
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 626-627 at the base; the nearest definition above the change is `renderList` (line 618). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
    set('run-count', presentation.counted(runs.length, ...(state.query ? ['match', 'matches'] : ['run', 'runs'])));
    const jump = $('run-jump');
`````

NEW:
`````text
    set('run-count', presentation.counted(runs.length, ...(state.query ? ['match', 'matches'] : ['run', 'runs'])));
    renderNextButton();
    const jump = $('run-jump');
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 995-997 at the base; the nearest definition above the change is `renderDetail` (line 925). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
      if (focusedKey) [...$('activity-log').querySelectorAll('details')].find(node => node.dataset.key === focusedKey)?.querySelector('summary').focus({preventScroll: true});
    }
  }
`````

NEW:
`````text
      if (focusedKey) [...$('activity-log').querySelectorAll('details')].find(node => node.dataset.key === focusedKey)?.querySelector('summary').focus({preventScroll: true});
    }
    showOpened();
  }
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 81-82 at the base. OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
              <div><strong id="review-summary-title" tabindex="-1"></strong><p id="review-summary-note" class="secondary"></p></div>
            </div>
`````

NEW:
`````text
              <div><strong id="review-summary-title" tabindex="-1"></strong><p id="review-summary-note" class="secondary"></p></div>
              <button id="next-review" type="button" hidden>Next run to review</button>
              <p id="next-none" class="secondary" hidden></p>
            </div>
`````

## PAIR 11
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 135-137 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
#review-newest{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
/* The review row: it follows the page only while the timer runs, or right after a decision. */
`````

NEW:
`````text
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
#review-newest,#next-review{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
/* The review row: it follows the page only while the timer runs, or right after a decision. */
`````

## PAIR 12
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 146 at the base. OLD has 1 line, NEW has 4 lines.

OLD:
`````text
@media(max-width:500px){.review-slim .review-buttons button{padding:0.375rem 0.5rem}}
`````

NEW:
`````text
@media(max-width:500px){.review-slim .review-buttons button{padding:0.375rem 0.5rem}}
/* A run opened for review shows its title under the line above it; the keyboard highlight shows however it got there. */
#run-task{scroll-margin-top:3.25rem}
#start-review:focus{outline:2px solid var(--accent);outline-offset:0.25rem}
`````

## PAIR 13
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 96-98 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing, showPanel: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
`````

NEW:
`````text
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing, showOpened: nothing, showPanel: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
`````

## PAIR 14
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 213-215 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title', 'review-summary-note',
    'start-review', 'accept-review', 'reject-review', 'review-note', 'note-field', 'note-toggle', 'review-hint', 'review-timer', 'verdict-note', 'review-controls-state',
    'review-feedback', 'repository']
`````

NEW:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title', 'review-summary-note',
    'start-review', 'accept-review', 'reject-review', 'review-note', 'next-review', 'next-none', 'note-field', 'note-toggle', 'review-hint', 'review-timer', 'verdict-note', 'review-controls-state',
    'review-feedback', 'repository']
`````

## PAIR 15
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 220-222 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `'},`.

OLD:
`````text
  const context = {
    state: {snapshot: {csrf_token: 'request-token', task_type_options: [
      {id: 'code', label: 'Code changes'}, {id: 'tests', label: '<b>Test changes</b>'},
`````

NEW:
`````text
  const context = {
    state: {snapshot: {csrf_token: 'request-token', runs: [], task_type_options: [
      {id: 'code', label: 'Code changes'}, {id: 'tests', label: '<b>Test changes</b>'},
`````

## PAIR 16
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 12-14 at the base; the nearest definition above the change is `Node` (line 9). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    this.dataset = {}; this.style = {}; this.attributes = {}; this.listeners = {};
    this.className = ''; this.hidden = false; this.disabled = false; this.value = ''; this.writes = 0; this._text = '';
    const names = () => this.className.split(' ').filter(Boolean);
`````

NEW:
`````text
    this.dataset = {}; this.style = {}; this.attributes = {}; this.listeners = {};
    this.className = ''; this._hidden = false; this.disabled = false; this.value = ''; this.writes = 0; this._text = '';
    const names = () => this.className.split(' ').filter(Boolean);
`````

## PAIR 17
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 24-25 at the base; the nearest definition above the change is `Node` (line 9). OLD has 2 lines, NEW has 8 lines.

OLD:
`````text
  set textContent(value) { this.replaceChildren(); this._text = String(value ?? ''); this.writes++; }
  get firstChild() { return this.children[0] || null; }
`````

NEW:
`````text
  set textContent(value) { this.replaceChildren(); this._text = String(value ?? ''); this.writes++; }
  get hidden() { return this._hidden; }
  // As in Chrome, a control that is hidden while it has the focus drops it at once.
  set hidden(value) {
    this._hidden = value;
    if (value && this.ownerDocument.activeElement === this) this.ownerDocument.activeElement = this.ownerDocument.body;
  }
  get firstChild() { return this.children[0] || null; }
`````

## PAIR 18
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 120-122 at the base; the nearest definition above the change is `harness` (line 119). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
  const start = source.indexOf('  function renderRepositoryScope()');
  const end = source.indexOf('  function selectRun(slug)', start);
  assert.ok(start !== -1 && end > start, 'the actual repository controller region must exist');
`````

NEW:
`````text
  const start = source.indexOf('  function renderRepositoryScope()');
  const end = source.indexOf('  function selectRun(', start);
  assert.ok(start !== -1 && end > start, 'the actual repository controller region must exist');
`````

## PAIR 19
FILE: tests/dashboard_review.test.cjs
KIND: edit_file
old is lines 41-42 at the base; the nearest definition above the change is `post` (line 6). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
  assert.equal(focused(page), 'review-summary-title');
  assert.equal(page.$('review-hint').hidden, true);
`````

NEW:
`````text
  assert.equal(focused(page), 'review-summary-title');
  assert.equal(page.$('next-review').hidden, true);
  assert.equal(text(page, 'next-none'), 'Nothing left to review.');
  assert.equal(page.$('review-hint').hidden, true);
`````

## PAIR 20
FILE: tests/dashboard_review.test.cjs
KIND: edit_file
old is lines 111-112 at the base; the nearest definition above the change is `post` (line 6). OLD has 2 lines, NEW has 32 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  assert.equal(focused(page), 'start-review');
});
`````

NEW:
`````text
  assert.equal(focused(page), 'start-review');
});

test('a decision that was saved although its answer was lost moves the focus on, not back to Accept', async () => {
  const page = await open([run('one', 0, {review_in_progress: true, review_elapsed_s: 1}), run('two')]);
  page.server.post = (run, body) => { post(run, body); throw new TypeError('Failed to fetch'); };
  await page.press('accept-review');
  await page.refresh();
  assert.equal(focused(page), 'next-review');
  Object.assign(page.server.runs[1], {verdict: 'accept', needs_review: false});
  await page.refresh();
  assert.equal(focused(page), 'review-summary-title', 'the next run button is gone too');
});

test('a verdict from elsewhere takes the focus from a control it removes, and from nothing else', async () => {
  for (const [control, running, after] of [['start-review', false, 'next-review'], ['review-timer', true, 'next-review'],
    ['reject-review', true, 'next-review'], ['run-search', true, 'run-search'], ['review-note', true, 'review-note']]) {
    const page = await open([run('one', 0, {review_in_progress: running, review_elapsed_s: 1}), run('two')]);
    page.$(control).focus();
    Object.assign(page.server.runs[0], {verdict: 'accept', needs_review: false, review_in_progress: false});
    await page.refresh();
    assert.equal(focused(page), after, control);
  }
});

test('a timer started elsewhere takes the focus from Start Review to the timer', async () => {
  const page = await open([run('one')]);
  page.$('start-review').focus();
  Object.assign(page.server.runs[0], {review_in_progress: true, review_elapsed_s: 1});
  await page.refresh();
  assert.equal(focused(page), 'review-timer');
});
`````

## PAIR 21
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 103-104 at the base; the nearest definition above the change is `harness` (line 85). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    remember: () => {},
    selectRun: slug => { selections.push(slug); },
`````

NEW:
`````text
    remember: () => {},
    renderNextButton: () => {},
    selectRun: slug => { selections.push(slug); },
`````

## PAIR 22
FILE: tests/dashboard_next.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const assert = require('node:assert/strict');
const {test} = require('node:test');
const {openPage, run} = require('./dashboard_page.cjs');

const verdict = run => Object.assign(run, {verdict: 'accept', needs_review: false, review_in_progress: false});
// Start, Accept and Reject as the server applies them; an empty note leaves the recorded one.
function post(run, {action, note}) {
  if (action === 'start') Object.assign(run, {review_in_progress: true, review_elapsed_s: 0});
  else Object.assign(verdict(run), {review_seconds: 9, note: note || run.note});
}
const open = async (runs, more) => {
  const server = {runs, post, summary: {total: runs.length}, ...more};
  return Object.assign(await openPage(server), {server});
};
const focused = page => page.document.activeElement?.id;
const text = (page, id) => page.$(id).textContent;
const decide = async page => { await page.press('start-review'); await page.press('accept-review'); };

test('after a decision the focus is on the next run, which opens at its title without starting the timer', async () => {
  const page = await open([run('one'), run('two')]);
  await decide(page);
  assert.deepEqual([text(page, 'next-review'), focused(page)], ['Next run to review', 'next-review']);
  await page.press('next-review');
  assert.equal(text(page, 'run-slug'), 'two');
  assert.equal(focused(page), 'start-review');
  assert.equal(page.document.scrolled, page.$('run-task'));
  assert.equal(page.server.runs[1].review_in_progress, undefined);
  assert.equal(page.$('review-panel').classList.contains('review-following'), false);
});

test('a next run whose timer runs gets the focus on the timer', async () => {
  const page = await open([run('one'), run('two', 0, {review_in_progress: true, review_elapsed_s: 4})]);
  await decide(page);
  await page.press('next-review');
  assert.equal(focused(page), 'review-timer');
});

test('review the newest opens the run the same way, also when it is already selected', async () => {
  const page = await open([run('one'), run('two')], {summary: {total: 2, awaiting_review: 2}});
  await page.press('review-newest');
  assert.deepEqual([text(page, 'run-slug'), focused(page)], ['one', 'start-review']);
  assert.equal(page.document.scrolled, page.$('run-task'));
});

test('the next run button says when the run is outside the filter, and follows the search', async () => {
  const page = await open([run('one'), run('two', 0, {task: 'Other thing'})]);
  await decide(page);
  page.$('run-search').value = 'Task one';
  page.$('run-search').listeners.input();
  assert.equal(text(page, 'next-review'), 'Next run outside this filter');
  page.$('filter-active').click();
  assert.equal(text(page, 'next-review'), 'Next run outside this filter');
  page.$('run-search').value = '';
  page.$('run-search').listeners.input();
  page.$('filter-review').click();
  assert.equal(text(page, 'next-review'), 'Next run to review');
});

test('with none left in the chosen repository the result says so', async () => {
  const repositories = ['/projects/atlas', '/projects/ledger'].map(repo => ({repo, summary: {total: 1, awaiting_review: 1}, models: []}));
  const page = await open([run('one'), run('two', 0, {repo: '/projects/ledger'})],
    {repositories, stored: {'dirtywork.repository': 'repo:/projects/atlas'}});
  await decide(page);
  assert.equal(page.$('next-review').hidden, true);
  assert.equal(text(page, 'next-none'), 'Nothing left to review in this repository.');
  assert.equal(focused(page), 'review-summary-title');
});
`````

## PAIR 23
FILE: tests/dashboard_opened.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const test = require('node:test');
const assert = require('node:assert/strict');
const {openPage, run} = require('./dashboard_page.cjs');

// The whole page with notifications on, and the reader elsewhere. `end` lets a run finish and be announced.
async function watched(more) {
  const made = [];
  class Note { static permission = 'granted'; constructor(title, options) { made.push(Object.assign(this, options)); } close() {} }
  const server = {now: 0, away: true, Notification: Note, ...more, stored: {'dirtywork.notify': 'on', ...more.stored}};
  const page = await openPage(server);
  const end = async run => {
    Object.assign(run, {activity_state: 'ended', status: 'completed'});
    for (const later of [1000, 6000]) { server.now += later; await page.refresh(); }
  };
  return {page, server, made, end};
}
const working = (slug, more) => run(slug, 0, {activity_state: 'running', status: 'running', ...more});
const atlasAndBorealis = {repositories: ['/projects/atlas', '/projects/borealis'].map(repo => ({repo, summary: {total: 1}})),
  stored: {'dirtywork.repository': 'repo:/projects/atlas'}};

// The reader asks for the newest run and, before its detail arrives, does something else.
async function reviewAsked(meanwhile) {
  const runs = [run('newest'), run('older', 1), run('far', 0, {repo: '/projects/borealis'})];
  const page = await openPage({runs, ...atlasAndBorealis, stored: {...atlasAndBorealis.stored, 'dirtywork.run': 'older'}});
  page.$('review-newest').click();
  meanwhile(page);
  await page.settle();
  return page;
}
const choose = (page, repo) => { page.$('repository').value = 'repo:/projects/' + repo; page.$('repository').listeners.change(); };
const unmoved = page => {
  assert.equal(page.$('run-slug').textContent, 'newest');
  assert.equal(page.document.scrolled, undefined);
  assert.notEqual(page.document.activeElement, page.$('start-review'));
};

test('a change of repository drops a pending open: the run is not scrolled to or focused later', async () => {
  const page = await reviewAsked(page => choose(page, 'borealis'));
  choose(page, 'atlas');
  await page.settle();
  await page.choose('newest');
  unmoved(page);
});

test('a plain click on the row drops a pending open', async () => {
  unmoved(await reviewAsked(page => page.rows()[0].click()));
});
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/dashboard_next.test.cjs', 'tests/dashboard_opened.test.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_next.test.cjs tests/dashboard_offloading.test.cjs tests/dashboard_opened.test.cjs tests/dashboard_repository_controller.test.cjs tests/dashboard_review.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 93, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B9: all changed files open at once

~~~~~~~~text
Dashboard change 2, brief B9 (all changed files open at once). Briefs B1 to B8 are already in this tree. A button above the file list opens every changed file. It is hidden for fewer than two files and disabled when all are open. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_next.test.cjs`, `tests/dashboard_page.cjs`, `tests/test_dashboard.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
7 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 958-959 at the base; the nearest definition above the change is `fetchChanges` (line 945). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
        row.open = data.files.length === 1 || expanded.has(file.path);
        const heading = element('summary');
`````

NEW:
`````text
        row.open = data.files.length === 1 || expanded.has(file.path);
        row.addEventListener('toggle', renderOpenAll);
        const heading = element('summary');
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 964-965 at the base; the nearest definition above the change is `fetchChanges` (line 945). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
      output.dataset.signature = signature;
    } catch (_) {
`````

NEW:
`````text
      output.dataset.signature = signature;
      renderOpenAll();
    } catch (_) {
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 968-969 at the base; the nearest definition above the change is `fetchChanges` (line 945). OLD has 2 lines, NEW has 13 lines.

OLD:
`````text
  }
  $('files-details').addEventListener('toggle', () => {
`````

NEW:
`````text
  }
  function renderOpenAll() {
    const rows = [...$('files-output').children];
    $('open-all').hidden = rows.length < 2;
    $('open-all').disabled = rows.every(row => row.open);
  }
  $('open-all').addEventListener('click', () => {
    const rows = [...$('files-output').children];
    for (const row of rows) row.open = true;
    renderOpenAll();
    focusQuietly(rows[0].querySelector('summary'));
  });
  $('files-details').addEventListener('toggle', () => {
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1012-1013 at the base; the nearest definition above the change is `renderDetail` (line 973). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
      $('files-output').dataset.signature = '';
      $('files-details').open = Boolean(run.review_eligible || run.activity_state === 'running' || run.files_changed?.length);
`````

NEW:
`````text
      $('files-output').dataset.signature = '';
      renderOpenAll();
      $('files-details').open = Boolean(run.review_eligible || run.activity_state === 'running' || run.files_changed?.length);
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 99-101 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
          </section>
          <details id="files-details"><summary>File changes</summary><p class="secondary">Select a file to inspect added and removed lines. Live previews update after worker actions.</p><p id="files-status" class="secondary"></p><div id="files-output"></div></details>
          <details id="verify-details" hidden><summary>Verification evidence</summary><pre id="verify-output"></pre></details>
`````

NEW:
`````text
          </section>
          <details id="files-details"><summary>File changes</summary><p class="secondary">Select a file to inspect added and removed lines. Live previews update after worker actions.</p><p id="files-status" class="secondary"></p><button id="open-all" class="secondary-button" type="button" hidden>Open all files</button><div id="files-output"></div></details>
          <details id="verify-details" hidden><summary>Verification evidence</summary><pre id="verify-output"></pre></details>
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 26-28 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
@media(pointer:coarse){.section-info{width:32px;height:36px;min-height:36px;min-width:32px}}
.review-controls{margin:20px 0;padding:18px 0;border-bottom:1px solid var(--line)}.review-note-label{display:block;font-size:12px;margin-bottom:7px}.review-controls textarea{display:block;width:100%;resize:vertical;min-height:64px;max-height:220px;font:12px/1.7 var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;padding:10px 12px}.review-controls textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.review-buttons{display:flex;gap:9px;flex-wrap:wrap;margin:12px 0}.review-buttons button{padding:8px 15px;font-size:12px;font-weight:500}.review-buttons button:enabled:hover{background:var(--accent-soft);border-color:var(--accent)}.review-buttons button:disabled{opacity:.45}#start-review:enabled{color:var(--accent);border-color:var(--accent)}#reject-review:enabled{color:var(--danger)}.review-feedback{font-size:12px;color:var(--accent);margin-top:10px;min-height:18px}.review-feedback.review-error{color:var(--danger)}
@media(pointer:coarse){.review-controls textarea{font-size:16px}}
`````

NEW:
`````text
@media(pointer:coarse){.section-info{width:32px;height:36px;min-height:36px;min-width:32px}}
.review-controls{margin:20px 0;padding:18px 0;border-bottom:1px solid var(--line)}.review-note-label{display:block;font-size:12px;margin-bottom:7px}.review-controls textarea{display:block;width:100%;resize:vertical;min-height:64px;max-height:220px;font:12px/1.7 var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;padding:10px 12px}.review-controls textarea:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.review-buttons{display:flex;gap:9px;flex-wrap:wrap;margin:12px 0}.review-buttons button{padding:8px 15px;font-size:12px;font-weight:500}.review-buttons button:enabled:hover{background:var(--accent-soft);border-color:var(--accent)}.review-buttons button:disabled,#open-all:disabled{opacity:.45}#start-review:enabled{color:var(--accent);border-color:var(--accent)}#reject-review:enabled{color:var(--danger)}.review-feedback{font-size:12px;color:var(--accent);margin-top:10px;min-height:18px}.review-feedback.review-error{color:var(--danger)}
@media(pointer:coarse){.review-controls textarea{font-size:16px}}
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 33-35 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
.file-diff{margin:12px 0;border:1px solid var(--line);border-radius:8px;overflow:hidden}.file-diff summary{padding:12px;overflow-wrap:anywhere}.diff-code{margin:0;padding:12px 0;overflow:auto;background:var(--inset);font:11px/1.8 var(--mono);max-height:520px}.diff-code span{display:block;min-width:max-content;padding:0 12px;white-space:pre}.diff-add{color:var(--accent);background:var(--accent-soft)}.diff-remove{color:var(--danger);background:color-mix(in srgb,var(--danger) 9%,transparent)}.diff-hunk{color:var(--muted)}

.file-diff summary{display:flex;align-items:center;gap:12px;background:var(--surface)}.file-diff summary:focus-visible{outline-offset:-3px;border-radius:7px}.file-diff summary::before{content:'▸';color:var(--muted)}.file-diff[open]>summary::before{content:'▾'}.diff-filename{font:12px var(--mono);overflow-wrap:anywhere}.diff-type{margin-left:auto;color:var(--muted);font-size:11px;white-space:nowrap}.diff-count-add{color:var(--accent);font:11px var(--mono)}.diff-count-remove{color:var(--danger);font:11px var(--mono)}.diff-code{padding:0;border-top:1px solid var(--line);border-radius:0;max-height:520px}.diff-line{display:grid;grid-template-columns:44px 44px 24px minmax(0,1fr);min-width:max-content;min-height:25px;line-height:25px}.diff-code .diff-line>span{display:block;padding:0;min-width:0;white-space:pre}.diff-number{text-align:right;color:var(--muted);padding-right:10px!important;border-right:1px solid var(--line);user-select:none}.diff-sign{text-align:center;user-select:none}.diff-text{white-space:pre;padding-right:16px;font:inherit}.diff-hunk{background:var(--accent-soft)}.diff-notice{color:var(--muted);font-style:italic}.diff-empty{padding:12px;color:var(--muted)}
`````

NEW:
`````text
.file-diff{margin:12px 0;border:1px solid var(--line);border-radius:8px;overflow:hidden}.file-diff summary{padding:12px;overflow-wrap:anywhere}.diff-code{margin:0;padding:12px 0;overflow:auto;background:var(--inset);font:11px/1.8 var(--mono)}.diff-code span{display:block;min-width:max-content;padding:0 12px;white-space:pre}.diff-add{color:var(--accent);background:var(--accent-soft)}.diff-remove{color:var(--danger);background:color-mix(in srgb,var(--danger) 9%,transparent)}.diff-hunk{color:var(--muted)}

.file-diff summary{display:flex;align-items:center;gap:12px;background:var(--surface)}.file-diff summary:focus-visible{outline-offset:-3px;border-radius:7px}.file-diff summary::before{content:'▸';color:var(--muted)}.file-diff[open]>summary::before{content:'▾'}.diff-filename{font:12px var(--mono);overflow-wrap:anywhere}.diff-type{margin-left:auto;color:var(--muted);font-size:11px;white-space:nowrap}.diff-count-add{color:var(--accent);font:11px var(--mono)}.diff-count-remove{color:var(--danger);font:11px var(--mono)}.diff-code{padding:0;border-top:1px solid var(--line);border-radius:0}.diff-line{display:grid;grid-template-columns:44px 44px 24px minmax(0,1fr);min-width:max-content;min-height:25px;line-height:25px}.diff-code .diff-line>span{display:block;padding:0;min-width:0;white-space:pre}.diff-number{text-align:right;color:var(--muted);padding-right:10px!important;border-right:1px solid var(--line);user-select:none}.diff-sign{text-align:center;user-select:none}.diff-text{white-space:pre;padding-right:16px;font:inherit}.diff-hunk{background:var(--accent-soft)}.diff-notice{color:var(--muted);font-style:italic}.diff-empty{padding:12px;color:var(--muted)}
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 149 at the base. OLD has 1 line, NEW has 2 lines.

OLD:
`````text
#start-review:focus{outline:2px solid var(--accent);outline-offset:0.25rem}
`````

NEW:
`````text
#start-review:focus{outline:2px solid var(--accent);outline-offset:0.25rem}
#open-all{margin:0.25rem 0 0}
`````

## PAIR 9
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 96-98 at the base; the nearest definition above the change is `detailRenderer` (line 85). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing, showOpened: nothing, showPanel: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
`````

NEW:
`````text
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing, renderOpenAll: nothing, showOpened: nothing, showPanel: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
`````

## PAIR 10
FILE: tests/dashboard_next.test.cjs
KIND: edit_file
old is lines 66-67 at the base; the nearest definition above the change is `post` (line 7). OLD has 2 lines, NEW has 17 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  assert.equal(focused(page), 'review-summary-title');
});
`````

NEW:
`````text
  assert.equal(focused(page), 'review-summary-title');
});

test('open all files opens every file and puts the focus on the first', async () => {
  const changes = ['a.py', 'b.py'].map(path => ({path, change_type: 'modified', additions: 1, deletions: 0, rows: []}));
  const page = await open([run('one', 0, {files_changed: ['a.py', 'b.py']})], {changes});
  page.$('files-details').open = true;
  await page.refresh();
  const rows = page.$('files-output').children;
  assert.deepEqual([page.$('open-all').hidden, page.$('open-all').disabled, rows.map(row => row.open)], [false, false, [false, false]]);
  await page.press('open-all');
  assert.deepEqual([page.$('open-all').disabled, rows.map(row => row.open)], [true, [true, true]]);
  assert.equal(page.document.activeElement, rows[0].children[0]);
  rows[1].open = false;
  rows[1].listeners.toggle();
  assert.equal(page.$('open-all').disabled, false);
});
`````

## PAIR 11
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 95-96 at the base; the nearest definition above the change is `openPage` (line 73). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    if (server.error) return Promise.resolve({ok: false, status: 500, json: async () => ({error: server.error})});
    const posted = options?.method === 'POST' && url.match(/^\/api\/runs\/([^/]+)\//)?.[1];
`````

NEW:
`````text
    if (server.error) return Promise.resolve({ok: false, status: 500, json: async () => ({error: server.error})});
    if (server.changes && url.endsWith('/changes')) return Promise.resolve({ok: true, status: 200, json: async () => ({message: '', files: server.changes})});
    const posted = options?.method === 'POST' && url.match(/^\/api\/runs\/([^/]+)\//)?.[1];
`````

## PAIR 12
FILE: tests/test_dashboard.py
KIND: edit_file
old is lines 569-570 at the base; the nearest definition above the change is `Element` (line 565). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
  setAttribute() {}
  querySelectorAll() { return this.children.filter(node => node.tag === 'details' && node.open); }
`````

NEW:
`````text
  setAttribute() {}
  addEventListener() {}
  querySelectorAll() { return this.children.filter(node => node.tag === 'details' && node.open); }
`````

## PAIR 13
FILE: tests/test_dashboard.py
KIND: edit_file
old is lines 573-575 at the base; the nearest definition above the change is `browser` (line 572). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
  const state = {selected: 'alpha', detailRevision: 0};
  const nodes = {'files-output': new Element('div'), 'files-status': new Element('p'), 'files-details': new Element('details')};
  nodes['files-details'].open = true;
`````

NEW:
`````text
  const state = {selected: 'alpha', detailRevision: 0};
  const nodes = {'files-output': new Element('div'), 'files-status': new Element('p'), 'files-details': new Element('details'),
    'open-all': new Element('button')};
  nodes['files-details'].open = true;
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_next.test.cjs` (expect `pass 12, fail 0`).
2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard.py` (expect `84 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B10: a note that was not saved stays in sight

~~~~~~~~text
Dashboard change 2, brief B10 (a note that was not saved stays in sight). Briefs B1 to B9 are already in this tree. When a run got its verdict elsewhere, a typed note that was not saved stays readable under the result, with a message that says so. A run that is not open for review is no longer headed as waiting, and an error answer is told apart from lost contact. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `tests/dashboard_next.test.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_page.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 377-378 at the base; the nearest definition above the change is `showNote` (line 372). OLD has 2 lines, NEW has 4 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  const focusQuietly = node => node.focus({preventScroll: true});
  const nextRun = run => presentation.nextToReview(state.snapshot.runs, run.slug, {scope: state.runScope, query: state.query});
`````

NEW:
`````text
  const focusQuietly = node => node.focus({preventScroll: true});
  // How the server holds a note does not decide whether it was saved: outer space aside.
  const sameNote = (one, other) => String(one ?? '').trim() === String(other ?? '').trim();
  const nextRun = run => presentation.nextToReview(state.snapshot.runs, run.slug, {scope: state.runScope, query: state.query});
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 406-407 at the base; the nearest definition above the change is `renderReviewControls` (line 400). OLD has 2 lines, NEW has 5 lines.

OLD:
`````text
    const panel = $('review-panel');
    // The row follows the page while the timer runs, and stays with it after the decision.
`````

NEW:
`````text
    const panel = $('review-panel');
    // A typed note is dropped only once the server holds it.
    const draft = noteDraft(run.slug);
    const unsaved = settled && !sameNote(draft, '') && !sameNote(draft, run.note);
    // The row follows the page while the timer runs, and stays with it after the decision.
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 415-416 at the base; the nearest definition above the change is `renderReviewControls` (line 400). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    $('review-summary').hidden = eligible;
    if (settled) {
`````

NEW:
`````text
    $('review-summary').hidden = eligible;
    let hint = eligible ? 'Start review to begin timing' : '';
    if (settled) {
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 423-429 at the base; the nearest definition above the change is `renderReviewControls` (line 400). OLD has 7 lines, NEW has 13 lines.

OLD:
`````text
      set('review-summary-note', `Continued in ${run.resumed_by}. Review the latest run.`);
    } else if (!eligible) {
      set('review-summary-title', run.activity_state === 'running' ? 'Not ready to review yet' : 'Waiting for review');
      set('review-summary-note', run.activity_state === 'running'
        ? 'The worker is still running. Review will be available when it finishes.'
        : 'Wait for the worker to finish before starting review.');
    }
`````

NEW:
`````text
      set('review-summary-note', `Continued in ${run.resumed_by}. Review the latest run.`);
      hint = `Superseded by ${run.resumed_by}`;
    } else if (!eligible) {
      // Only a worker that may still be working is waited for.
      const notReady = note => ['Not ready to review yet', note, 'Wait for the worker to finish'];
      const [title, note, waiting] = {
        running: notReady('The worker is still running. Review will be available when it finishes.'),
        unconfirmed: notReady('Wait for the worker to finish before starting review.'),
      }[run.activity_state] || ['Not open for review', 'No ending is recorded for this run.', ''];
      set('review-summary-title', title);
      set('review-summary-note', note);
      hint = waiting;
    }
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 438-448 at the base; the nearest definition above the change is `renderReviewControls` (line 400). OLD has 11 lines, NEW has 14 lines.

OLD:
`````text
    keepKeyboard(held);
    $('review-note').disabled = state.reviewBusy || !eligible;
    if (settled) {
      // The saved note replaces the draft, also when the browser saw the save fail.
      keepNoteDraft(run.slug, '');
      $('review-note').value = run.note || '';
      $('review-note').dataset.slug = run.slug;
      showNote(false);
    } else if ($('review-note').dataset.slug !== run.slug) {
      $('review-note').value = noteDraft(run.slug);
      $('review-note').dataset.slug = run.slug;
`````

NEW:
`````text
    keepKeyboard(held);
    // A note that was not saved stays in sight under the result, to read and copy.
    $('review-note').readOnly = settled;
    $('review-note').disabled = !settled && (state.reviewBusy || !eligible);
    if (settled) {
      if (!unsaved) keepNoteDraft(run.slug, '');
      const note = unsaved ? draft : run.note || '';
      if ($('review-note').value !== note) $('review-note').value = note;
      $('review-note').dataset.slug = run.slug;
      showNote(false);
      $('note-field').hidden = !unsaved;
    } else if ($('review-note').dataset.slug !== run.slug) {
      $('review-note').value = draft;
      $('review-note').dataset.slug = run.slug;
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 451-453 at the base; the nearest definition above the change is `renderReviewControls` (line 400). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    } else showNote(noteShown());
    set('review-controls-state', settled ? '' : run.resumed_by ? `Superseded by ${run.resumed_by}` : !eligible ? 'Wait for the worker to finish' : 'Start review to begin timing');
    let feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
`````

NEW:
`````text
    } else showNote(noteShown());
    set('review-controls-state', hint);
    let feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 456-460 at the base; the nearest definition above the change is `renderReviewControls` (line 400). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
      // An empty note leaves a note recorded earlier in place.
      const saved = run.verdict === feedback.action && (!feedback.note || run.note === feedback.note);
      feedback = saved ? null : {message: 'This run already has a verdict.', error: true};
    }
    set('review-feedback', feedback?.message);
`````

NEW:
`````text
      // An empty note leaves a note recorded earlier in place.
      const saved = run.verdict === feedback.action && (!feedback.note || sameNote(run.note, feedback.note));
      feedback = saved ? null : {message: 'This run already has a verdict.', error: true};
    } else if (feedback?.error && feedback.action === 'start' && run.review_in_progress) feedback = null;
    if (unsaved) feedback = {message: 'This run already has a verdict. Your note was not saved.', error: true};
    set('review-feedback', feedback?.message);
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 492-494 at the base; the nearest definition above the change is `performReview` (line 470). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
      saved = true;
      if (action !== 'start') keepNoteDraft(slug, '');
      state.reviewFeedback = {slug, message: action === 'start' ? 'Review started. The timer is running.' : `${action === 'accept' ? 'Accepted' : 'Rejected'}. Decision and review time saved.`, error: false};
`````

NEW:
`````text
      saved = true;
      state.reviewFeedback = {slug, message: action === 'start' ? 'Review started. The timer is running.' : `${action === 'accept' ? 'Accepted' : 'Rejected'}. Decision and review time saved.`, error: false};
`````

## PAIR 9
FILE: tests/dashboard_next.test.cjs
KIND: edit_file
old is lines 17-19 at the base; the nearest definition above the change is `post` (line 7). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
const decide = async page => { await page.press('start-review'); await page.press('accept-review'); };

test('after a decision the focus is on the next run, which opens at its title without starting the timer', async () => {
`````

NEW:
`````text
const decide = async page => { await page.press('start-review'); await page.press('accept-review'); };
const NOT_SAVED = 'This run already has a verdict. Your note was not saved.';

test('after a decision the focus is on the next run, which opens at its title without starting the timer', async () => {
`````

## PAIR 10
FILE: tests/dashboard_next.test.cjs
KIND: edit_file
old is lines 67-69 at the base; the nearest definition above the change is `post` (line 7). OLD has 3 lines, NEW has 54 lines.

OLD:
`````text
});

test('open all files opens every file and puts the focus on the first', async () => {
`````

NEW:
`````text
});

test('a note is dropped once it was saved, also when the server holds it without outer space', async () => {
  const stored = {'dirtywork.note.one': ' Fine \n'};
  const page = await open([run('one', 0, {verdict: 'accept', needs_review: false, note: 'Fine'})], {stored});
  assert.equal(page.$('note-field').hidden, true);
  assert.equal(text(page, 'review-feedback'), '');
  assert.equal(page.$('review-note').value, 'Fine');
});

test('a note typed while the verdict was given elsewhere stays in sight, read-only', async () => {
  const page = await open([run('one')]);
  await page.press('start-review');
  await page.press('note-toggle');
  page.$('review-note').value = 'Check the totals';
  page.$('review-note').listeners.input();
  verdict(page.server.runs[0]);
  for (const read of ['first', 'second']) {
    await page.refresh();
    assert.deepEqual([page.$('note-field').hidden, page.$('review-note').value, page.$('review-note').readOnly, page.$('review-note').disabled],
      [false, 'Check the totals', true, false], read);
    assert.equal(text(page, 'review-feedback'), NOT_SAVED, read);
    assert.equal(page.$('review-panel').classList.contains('review-following'), true, read);
  }
});

test('the note also survives a reload, and a decision answered with another saved note', async () => {
  const page = await open([run('one', 0, {verdict: 'reject', needs_review: false, note: 'Other window'})],
    {stored: {'dirtywork.note.one': 'Mine'}});
  assert.deepEqual([page.$('note-field').hidden, page.$('review-note').value, text(page, 'review-feedback')],
    [false, 'Mine', NOT_SAVED]);
  assert.equal(page.$('review-panel').classList.contains('review-following'), false, 'an unsaved note pins nothing');
  const repeat = await open([run('two', 0, {review_in_progress: true, review_elapsed_s: 1})]);
  repeat.server.post = run => verdict(run);
  await repeat.press('note-toggle');
  repeat.$('review-note').value = 'Mine';
  repeat.$('review-note').listeners.input();
  await repeat.press('accept-review');
  assert.deepEqual([repeat.$('review-note').value, text(repeat, 'review-feedback')], ['Mine', NOT_SAVED]);
});

test('a run that cannot be confirmed is not ready, and a failed start stops saying so once the timer runs', async () => {
  const unconfirmed = run('one', 0, {status: 'running', activity_state: 'unconfirmed', review_eligible: false, needs_review: false});
  assert.equal(text(await open([unconfirmed]), 'review-summary-title'), 'Not ready to review yet');
  const page = await open([run('two')]);
  page.server.post = () => { throw new TypeError('Failed to fetch'); };
  await page.press('start-review');
  assert.match(text(page, 'review-feedback'), /Not confirmed\./);
  page.server.runs = [run('two', 0, {review_in_progress: true, review_elapsed_s: 1})];
  await page.refresh();
  assert.equal(text(page, 'review-feedback'), '');
});

test('open all files opens every file and puts the focus on the first', async () => {
`````

## PAIR 11
FILE: tests/dashboard_next.test.cjs
KIND: edit_file
old is lines 81-82 at the base; the nearest definition above the change is `post` (line 7). OLD has 2 lines, NEW has 11 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  assert.equal(page.$('open-all').disabled, false);
});
`````

NEW:
`````text
  assert.equal(page.$('open-all').disabled, false);
});

test('review the newest takes no notice of the filter and the search', async () => {
  const page = await open([run('one'), run('two', 1, {task: 'Other thing'})], {summary: {total: 2, awaiting_review: 2}});
  page.$('run-search').value = 'Other';
  page.$('run-search').listeners.input();
  page.$('filter-active').click();
  await page.press('review-newest');
  assert.equal(text(page, 'run-slug'), 'one');
});
`````

## PAIR 12
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 312-315 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 4 lines, NEW has 7 lines.

OLD:
`````text
  const ui = taskTypeHarness();
  for (const [activity_state, title] of [['running', 'Not ready to review yet'],
    ['unconfirmed', 'Waiting for review'], [null, 'Waiting for review']]) {
    const run = {...ui.state.detail, verdict: null, review_eligible: false, status: 'running', activity_state};
`````

NEW:
`````text
  const ui = taskTypeHarness();
  const wait = 'Wait for the worker to finish';
  for (const [activity_state, title, note, state] of [
    ['running', 'Not ready to review yet', 'The worker is still running. Review will be available when it finishes.', wait],
    ['unconfirmed', 'Not ready to review yet', 'Wait for the worker to finish before starting review.', wait],
    ['unknown', 'Not open for review', 'No ending is recorded for this run.', '']]) {
    const run = {...ui.state.detail, verdict: null, review_eligible: false, status: 'running', activity_state};
`````

## PAIR 13
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 320-322 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    assert.equal(ui.nodes['review-summary-title'].textContent, title);
    assert.match(ui.nodes['review-summary-note'].textContent, /worker|finish|end/i);
    assert.equal(ui.nodes['start-review'].disabled, true);
`````

NEW:
`````text
    assert.equal(ui.nodes['review-summary-title'].textContent, title);
    assert.equal(ui.nodes['review-summary-note'].textContent, note);
    assert.equal(ui.nodes['review-controls-state'].textContent, state);
    assert.equal(ui.nodes['start-review'].disabled, true);
`````

## PAIR 14
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 360-363 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 4 lines, NEW has 4 lines. The last line of NEW ends with exactly these 3 characters: `');`.

OLD:
`````text
  ui.renderReviewControls({...first, verdict: 'accept', review_seconds: 12, note: 'Saved note'});
  assert.equal(ui.nodes['review-note'].value, 'Saved note');
  assert.match(ui.nodes['review-summary-note'].textContent, /Saved note/);
  assert.equal(ui.state.reviewNotes.get(second.slug), 'Second run draft');
`````

NEW:
`````text
  ui.renderReviewControls({...first, verdict: 'accept', review_seconds: 12, note: 'Saved note'});
  assert.equal(ui.nodes['review-note'].value, 'First run draft');
  assert.equal(ui.nodes['review-note'].readOnly, true);
  assert.equal(ui.state.reviewNotes.get(second.slug), 'Second run draft');
`````

## PAIR 15
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 586-588 at the base; the nearest definition above the change is `typeNote` (line 556). OLD has 3 lines, NEW has 4 lines. The last line of NEW ends with exactly these 3 characters: `));`.

OLD:
`````text
    const store = sessionStore();
    const ui = taskTypeHarness(async () => ({ok: true, json: async () => ({run: ui.state.detail})}), undefined, store);
    ui.renderReviewControls(reviewable(ui));
`````

NEW:
`````text
    const store = sessionStore();
    const saved = action === 'start' ? {} : {verdict: action, note: 'My findings'};
    const ui = taskTypeHarness(async () => ({ok: true, json: async () => ({run: {...ui.state.detail, ...saved}})}), undefined, store);
    ui.renderReviewControls(reviewable(ui));
`````

## PAIR 16
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 595-596 at the base; the nearest definition above the change is `typeNote` (line 556). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
test('a decision that was saved despite a failed request replaces and drops the draft', () => {
  const store = sessionStore();
`````

NEW:
`````text
test('a verdict with the typed note drops the draft, and one without it keeps the draft', () => {
  const store = sessionStore();
`````

## PAIR 17
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 601-603 at the base; the nearest definition above the change is `typeNote` (line 556). OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
  ui.renderReviewControls({...ui.state.detail, verdict: 'accept', note: 'Saved findings'});
  assert.equal(ui.nodes['review-note'].value, 'Saved findings');
  assert.equal(store.entries.has(draftKey), false);
`````

NEW:
`````text
  ui.renderReviewControls({...ui.state.detail, verdict: 'accept', note: 'Saved findings'});
  assert.equal(ui.nodes['review-note'].value, 'My findings');
  assert.equal(store.entries.has(draftKey), true);
  ui.renderReviewControls({...ui.state.detail, verdict: 'accept', note: 'My findings'});
  assert.equal(store.entries.has(draftKey), false);
`````

## PAIR 18
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 648-650 at the base; the nearest definition above the change is `typeNote` (line 556). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
test('a failed save stops saying so once the run shows a verdict', async () => {
  const elsewhere = 'This run already has a verdict.';
  for (const [action, typed, saved, expected] of [
`````

NEW:
`````text
test('a failed save stops saying so once the run shows a verdict', async () => {
  const elsewhere = 'This run already has a verdict. Your note was not saved.';
  for (const [action, typed, saved, expected] of [
`````

## PAIR 19
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 71-73 at the base; the nearest definition above the change is `Node` (line 9). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
// The next refresh reads `server.runs` and `server.summary`; `server.lost` gives no answer, `server.error` an error answer.
// `server.post(run, body)` changes a run as a review request would; `server.now` is the browser's clock.
async function openPage(server) {
`````

NEW:
`````text
// The next refresh reads `server.runs` and `server.summary`; `server.lost` gives no answer, `server.error` an error answer.
// `server.post(run, body)` changes a run as a review request would (a promise holds back its answer);
// `server.now` is the browser's clock.
async function openPage(server) {
`````

## PAIR 20
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 97-99 at the base; the nearest definition above the change is `openPage` (line 73). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    const posted = options?.method === 'POST' && url.match(/^\/api\/runs\/([^/]+)\//)?.[1];
    if (posted) server.post(server.runs.find(run => run.slug === decodeURIComponent(posted)), JSON.parse(options.body));
    const slug = posted || url.match(/^\/api\/runs\/([^/]+)$/)?.[1];
`````

NEW:
`````text
    const posted = options?.method === 'POST' && url.match(/^\/api\/runs\/([^/]+)\//)?.[1];
    const held = posted ? server.post(server.runs.find(run => run.slug === decodeURIComponent(posted)), JSON.parse(options.body)) : null;
    const slug = posted || url.match(/^\/api\/runs\/([^/]+)$/)?.[1];
`````

## PAIR 21
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 102-104 at the base; the nearest definition above the change is `openPage` (line 73). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        updated_at: new Date().toISOString(), runs_dir: '/runs', summary: {...summary, ...server.summary}};
    return Promise.resolve({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(posted ? {run: body} : body))});
  };
`````

NEW:
`````text
        updated_at: new Date().toISOString(), runs_dir: '/runs', summary: {...summary, ...server.summary}};
    return Promise.resolve(held).then(() => ({ok: true, status: 200, json: async () => JSON.parse(JSON.stringify(posted ? {run: body} : body))}));
  };
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_next.test.cjs tests/dashboard_offloading.test.cjs` (expect `pass 49, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B11: the browser says when a run has ended

~~~~~~~~text
Dashboard change 2, brief B11 (the browser says when a run has ended). Briefs B1 to B10 are already in this tree. A new file, attention.js, keeps the tab title, checks for news while the page is hidden, and shows a notification for each ended run when the reader has switched that on. The server, the package check, the asset test and the capture script name the new file. The tests change with it.

Touch ONLY these files: `.github/workflows/ci.yml`, `dirtywork/dashboard.py`, `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/style.css`, `docs/fixtures/worker-observatory/capture.cjs`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_opened.test.cjs`, `tests/dashboard_page.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/test_dashboard.py`, `dirtywork/dashboard_assets/attention.js`, `tests/dashboard_attention.test.cjs`, `tests/dashboard_notify.test.cjs`.
Use paths relative to the working directory, with no leading slash: `.github/workflows/ci.yml`, not `/work/.github/workflows/ci.yml`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
12 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. 3 files are new (`dirtywork/dashboard_assets/attention.js`, `tests/dashboard_attention.test.cjs`, `tests/dashboard_notify.test.cjs`): write each with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: .github/workflows/ci.yml
KIND: edit_file
old is lines 139-141 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
          assets = files("dirtywork.dashboard_assets")
          for name in ("index.html", "style.css", "app.js", "wopr.js", "presentation.js", "VT323-Regular.ttf", "VT323-OFL.txt"):
              assert assets.joinpath(name).read_bytes(), f"Missing or empty dashboard asset: {name}"
`````

NEW:
`````text
          assets = files("dirtywork.dashboard_assets")
          for name in ("index.html", "style.css", "app.js", "wopr.js", "presentation.js", "attention.js", "VT323-Regular.ttf", "VT323-OFL.txt"):
              assert assets.joinpath(name).read_bytes(), f"Missing or empty dashboard asset: {name}"
`````

## PAIR 2
FILE: dirtywork/dashboard.py
KIND: edit_file
old is lines 20-21 at the base. OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `")}`.

OLD:
`````text
          "/presentation.js": ("presentation.js", "text/javascript; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8")}
`````

NEW:
`````text
          "/presentation.js": ("presentation.js", "text/javascript; charset=utf-8"),
          "/attention.js": ("attention.js", "text/javascript; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8")}
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 41-44 at the base; the nearest definition above the change is `disconnectWopr` (line 31). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
  }
  function stored(key) { try { return localStorage.getItem('dirtywork.' + key); } catch { return null; } }
  function remember(key, value) { try { localStorage.setItem('dirtywork.' + key, value); } catch { /* Private browsing can disable storage. */ } }
  for (const [key, options, fallback] of [['theme', knownThemes, 'ion'], ['appearance', appearances, 'system']]) {
`````

NEW:
`````text
  }
  const storageKey = key => 'dirtywork.' + key;
  function stored(key) { try { return localStorage.getItem(storageKey(key)); } catch { return null; } }
  function remember(key, value) { try { localStorage.setItem(storageKey(key), value); } catch { /* Private browsing can disable storage. */ } }
  for (const [key, options, fallback] of [['theme', knownThemes, 'ion'], ['appearance', appearances, 'system']]) {
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 351-353 at the base; the nearest definition above the change is `performTaskType` (line 320). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  // Unsaved review notes: memory first, copied to session storage so a reload keeps them.
  const noteKey = slug => 'dirtywork.note.' + slug;
  function noteDraft(slug) {
`````

NEW:
`````text
  // Unsaved review notes: memory first, copied to session storage so a reload keeps them.
  const noteKey = slug => storageKey('note.' + slug);
  function noteDraft(slug) {
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 562-563 at the base; the nearest definition above the change is `openRun` (line 539). OLD has 2 lines, NEW has 13 lines.

OLD:
`````text
  });
  function renderRepositoryScope() {
`````

NEW:
`````text
  });
  // Notifications cover all repositories, so a clicked run can be outside the chosen one.
  function openNotified(slug) {
    const listed = snapshot => snapshot.runs.some(run => run.slug === slug);
    if (!listed(state.snapshot) && listed(state.allSnapshot)) {
      $('repository').value = '';
      repositoryChosen();
    }
    // Still unlisted: the run was removed, or a save under way refused the change of repository.
    if (listed(state.snapshot)) openRun(slug, false);
  }
  const attention = window.DirtyworkAttention.connect({document, window, stored, remember, storageKey, open: openNotified, check: () => refresh()});
  function renderRepositoryScope() {
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 647-649 at the base; the nearest definition above the change is `applyRepositoryScope` (line 618). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  }
  $('repository').addEventListener('change', () => {
    if (state.reviewBusy || state.taskTypeBusy) {
`````

NEW:
`````text
  }
  function repositoryChosen() {
    if (state.reviewBusy || state.taskTypeBusy) {
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 660-662 at the base; the nearest definition above the change is `applyRepositoryScope` (line 618). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    loadDetail();
  });
  // The repository decides which runs; the filter and the search do not.
`````

NEW:
`````text
    loadDetail();
  }
  $('repository').addEventListener('change', repositoryChosen);
  // The repository decides which runs; the filter and the search do not.
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1221-1223 at the base; the nearest definition above the change is `refresh` (line 1221). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
  async function refresh() {
    if (state.busy || document.hidden) return;
    state.busy = true;
`````

NEW:
`````text
  async function refresh() {
    if (state.busy || !attention.due()) return;
    state.busy = true;
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1237-1242 at the base; the nearest definition above the change is `refresh` (line 1221). OLD has 6 lines, NEW has 8 lines.

OLD:
`````text
      applyRepositoryScope();
      $('data-warnings').hidden = !snapshot.warnings.length;
      set('warning-summary', `All repositories · ${number(snapshot.warnings.length)} run data notices`);
      replaceRows('warnings-list', snapshot.warnings, warning => element('li', '', warning));
      await loadDetail();
    } catch (error) {
`````

NEW:
`````text
      applyRepositoryScope();
      attention.observe(snapshot.runs);
      $('data-warnings').hidden = !snapshot.warnings.length;
      set('warning-summary', `All repositories · ${number(snapshot.warnings.length)} run data notices`);
      replaceRows('warnings-list', snapshot.warnings, warning => element('li', '', warning));
      // A hidden page needs the list only; the selected run is read when it is seen again.
      if (!document.hidden) await loadDetail();
    } catch (error) {
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1245-1246 at the base; the nearest definition above the change is `refresh` (line 1221). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
      $('next-line').hidden = true;
      // Without contact only the notice shows; after an error answer the page was reached.
`````

NEW:
`````text
      $('next-line').hidden = true;
      attention.lost();
      // Without contact only the notice shows; after an error answer the page was reached.
`````

## PAIR 11
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 11-12 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
  <script src="/presentation.js" defer></script>
  <script src="/app.js" defer></script>
`````

NEW:
`````text
  <script src="/presentation.js" defer></script>
  <script src="/attention.js" defer></script>
  <script src="/app.js" defer></script>
`````

## PAIR 12
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 19-20 at the base. OLD has 2 lines, NEW has 5 lines.

OLD:
`````text
    <div class="preferences">
      <label>Theme <select id="theme"><option value="ion">Ion</option><option value="orchid">Orchid</option><option value="terminal">Terminal</option></select></label>
`````

NEW:
`````text
    <div class="preferences">
      <label class="notify"><input type="checkbox" id="notify" role="switch"> Notify me when a run finishes</label>
      <button id="notify-test" type="button" hidden>Send a test notification</button>
      <span id="notify-note" role="status"></span>
      <label>Theme <select id="theme"><option value="ion">Ion</option><option value="orchid">Orchid</option><option value="terminal">Terminal</option></select></label>
`````

## PAIR 13
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 177-178 at the base; the nearest definition above the change is `sentences` (line 172). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
  return {taskTitle, ending, verdictText, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine,
    scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences, counted, whole};
`````

NEW:
`````text
  return {taskTitle, needsReview, ending, verdictText, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine,
    scopeSnapshot, filterRuns, runCounts, outcomeNote, sentences, counted, whole};
`````

## PAIR 14
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 150 at the base. OLD has 1 line, NEW has 7 lines.

OLD:
`````text
#open-all{margin:0.25rem 0 0}
`````

NEW:
`````text
#open-all{margin:0.25rem 0 0}
.notify input{width:1.125rem;height:1.125rem;margin:0;accent-color:var(--accent);cursor:pointer}
.preferences .notify{cursor:pointer}
.preferences button,#notify-note{font-size:.75rem}
.preferences button{padding:0 .625rem}
#notify-note{align-self:center;color:var(--muted);max-width:25rem}
#notify-note:empty{display:none}
`````

## PAIR 15
FILE: docs/fixtures/worker-observatory/capture.cjs
KIND: edit_file
old is lines 19-21 at the base; the nearest definition above the change is `capture` (line 16). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `));`.

OLD:
`````text
    'Point the capture at a disposable copy of the six committed fixture runs.');
  for (const asset of ['index.html', 'app.js', 'style.css', 'presentation.js', 'wopr.js']) {
    const served = Buffer.from(await (await fetch(new URL(asset === 'index.html' ? '/' : '/' + asset, base))).arrayBuffer());
`````

NEW:
`````text
    'Point the capture at a disposable copy of the six committed fixture runs.');
  for (const asset of ['index.html', 'app.js', 'style.css', 'presentation.js', 'attention.js', 'wopr.js']) {
    const served = Buffer.from(await (await fetch(new URL(asset === 'index.html' ? '/' : '/' + asset, base))).arrayBuffer());
`````

## PAIR 16
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 245-247 at the base; the nearest definition above the change is `taskTypeHarness` (line 207). OLD has 3 lines, NEW has 6 lines.

OLD:
`````text
  assert.ok(durationStart !== -1 && durationEnd > durationStart, 'the real duration formatter must exist');
  vm.runInContext(source.slice(durationStart, durationEnd)
    + source.slice(start, end) + source.slice(end, reviewStart)
`````

NEW:
`````text
  assert.ok(durationStart !== -1 && durationEnd > durationStart, 'the real duration formatter must exist');
  const keyStart = source.indexOf('  const storageKey =');
  const keyEnd = source.indexOf('  function stored(key)', keyStart);
  assert.ok(keyStart !== -1 && keyEnd > keyStart, 'the real storage key helper must exist');
  vm.runInContext(source.slice(keyStart, keyEnd) + source.slice(durationStart, durationEnd)
    + source.slice(start, end) + source.slice(end, reviewStart)
`````

## PAIR 17
FILE: tests/dashboard_opened.test.cjs
KIND: edit_file
old is lines 19-21 at the base; the nearest definition above the change is `Note` (line 8). OLD has 3 lines, NEW has 73 lines.

OLD:
`````text
  stored: {'dirtywork.repository': 'repo:/projects/atlas'}};

// The reader asks for the newest run and, before its detail arrives, does something else.
`````

NEW:
`````text
  stored: {'dirtywork.repository': 'repo:/projects/atlas'}};

test('a clicked run outside the chosen repository opens in All repositories; a hidden page reads the list only', async () => {
  const other = working('other', {repo: '/projects/borealis'});
  const {page, server, made} = await watched({runs: [run('here'), other], ...atlasAndBorealis});
  Object.assign(other, {activity_state: 'ended', status: 'completed'});
  page.document.hidden = true;
  page.document.listeners.visibilitychange();
  server.now = 30000;
  await page.refresh();
  server.now = 36000;
  server.runs[0].task = 'Changed while hidden.';
  await page.refresh();
  assert.equal(made.length, 1);
  assert.notEqual(page.$('run-task').textContent, 'Changed while hidden.', 'the selected run is not read');
  page.document.hidden = false;
  made[0].onclick();
  await page.settle();
  assert.equal(page.$('repository').value, '');
  assert.equal(page.$('run-slug').textContent, 'other');
  assert.equal(page.document.scrolled, page.$('run-task'));
});

test('a clicked notification shows the run from Outcomes, also when it is selected, and leaves the focus', async () => {
  const one = working('one');
  const {page, made, end} = await watched({runs: [one]});
  await end(one);
  page.$('outcomes-tab').click();
  page.$('outcomes-tab').focus();
  delete page.document.scrolled;
  made[0].onclick();
  await page.settle();
  assert.equal(page.$('activity-view').hidden, false);
  assert.equal(page.document.scrolled, page.$('run-task'));
  assert.equal(page.document.activeElement, page.$('outcomes-tab'), 'not moved to Start Review');
});

test('a clicked notification for a run removed since changes nothing', async () => {
  const gone = working('gone', {repo: '/projects/borealis'});
  const here = run('here');
  const {page, server, made, end} = await watched({runs: [here, gone], ...atlasAndBorealis});
  await end(gone);
  server.runs = [here];
  await page.refresh();
  page.$('outcomes-tab').click();
  made[0].onclick();
  await page.settle();
  assert.deepEqual([page.$('repository').value, page.$('run-slug').textContent, page.$('activity-view').hidden],
    ['repo:/projects/atlas', 'here', true]);
});

test('a clicked notification for a run in the chosen repository keeps that repository', async () => {
  const one = working('one');
  const {page, made, end} = await watched({runs: [run('here'), one], ...atlasAndBorealis});
  await end(one);
  made[0].onclick();
  await page.settle();
  assert.deepEqual([page.$('repository').value, page.$('run-slug').textContent], ['repo:/projects/atlas', 'one']);
});

test('a clicked notification during a save does not open a run outside the chosen repository', async () => {
  const other = working('other', {repo: '/projects/borealis'});
  const {page, made, end} = await watched({runs: [run('here'), other], ...atlasAndBorealis, post: () => new Promise(() => {})});
  await end(other);
  await page.press('start-review');
  page.$('outcomes-tab').click();
  made[0].onclick();
  await page.settle();
  assert.deepEqual([page.$('repository').value, page.$('run-slug').textContent, page.$('activity-view').hidden],
    ['repo:/projects/atlas', 'here', true]);
});

// The reader asks for the newest run and, before its detail arrives, does something else.
`````

## PAIR 18
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 73-77 at the base; the nearest definition above the change is `Node` (line 9). OLD has 5 lines, NEW has 12 lines.

OLD:
`````text
// `server.now` is the browser's clock.
async function openPage(server) {
  const nodes = new Map();
  const listeners = {};
  const document = {hidden: false, activeElement: null, listeners,
`````

NEW:
`````text
// `server.now` is the browser's clock.
// `server.away` takes the focus from the window; `server.Notification` is the browser's, none by default.
async function openPage(server) {
  const nodes = new Map();
  const listeners = {};
  // Two scripts may listen for the same event.
  const listen = heard => (name, listener) => {
    const first = heard[name];
    heard[name] = first ? event => { first(event); listener(event); } : listener;
  };
  const windowListeners = {};
  const document = {hidden: false, activeElement: null, listeners,
`````

## PAIR 19
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 80-83 at the base; the nearest definition above the change is `openPage` (line 74). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    querySelectorAll: () => [],
    hasFocus: () => true,
    addEventListener: (name, listener) => { listeners[name] = listener; }};
  document.body = new Node('body', document);
`````

NEW:
`````text
    querySelectorAll: () => [],
    hasFocus: () => !server.away,
    addEventListener: listen(listeners)};
  document.body = new Node('body', document);
`````

## PAIR 20
FILE: tests/dashboard_page.cjs
KIND: edit_file
old is lines 114-123 at the base; the nearest definition above the change is `Clock` (line 110). OLD has 10 lines, NEW has 11 lines.

OLD:
`````text
    fetch: (url, options) => answer(url, options), localStorage: storage, sessionStorage: storage, innerWidth: 1320, innerHeight: 900,
    addEventListener: () => {}, matchMedia: () => ({matches: false}), setTimeout: () => 0, clearTimeout: () => {},
    setInterval: (listener, every) => intervals.push({listener, every})});
  context.window = context;
  for (const script of ['wopr.js', 'presentation.js', 'app.js']) vm.runInContext(read(script), context);
  await settle();
  const $ = id => document.getElementById(id);
  const tick = async every => { for (const interval of intervals) if (interval.every === every) interval.listener(); await settle(); };
  return {$, document, tick, refresh: () => tick(3000),
    press: async id => { $(id).focus(); $(id).click(); await settle(); },
`````

NEW:
`````text
    fetch: (url, options) => answer(url, options), localStorage: storage, sessionStorage: storage, innerWidth: 1320, innerHeight: 900,
    addEventListener: listen(windowListeners), focus: () => {}, matchMedia: () => ({matches: false}), setTimeout: () => 0, clearTimeout: () => {},
    setInterval: (listener, every) => intervals.push({listener, every})});
  context.window = context;
  if (server.Notification) context.Notification = server.Notification;
  for (const script of ['wopr.js', 'presentation.js', 'attention.js', 'app.js']) vm.runInContext(read(script), context);
  await settle();
  const $ = id => document.getElementById(id);
  const tick = async every => { for (const interval of intervals) if (interval.every === every) interval.listener(); await settle(); };
  return {$, document, windowListeners, tick, refresh: () => tick(3000),
    press: async id => { $(id).focus(); $(id).click(); await settle(); },
`````

## PAIR 21
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 474-476 at the base; the nearest definition above the change is `refreshAgainst` (line 464). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `}};`.

OLD:
`````text
  const context = {state: {busy: false}, presentation, fetch, AbortSignal, clearTimeout,
    document: {hidden: false}, syncIndicatorTimer: undefined,
    $: id => { assert.ok(nodes[id], `unexpected refresh element: ${id}`); return nodes[id]; }};
`````

NEW:
`````text
  const context = {state: {busy: false}, presentation, fetch, AbortSignal, clearTimeout,
    document: {hidden: false}, attention: {due: () => true, lost: () => {}}, syncIndicatorTimer: undefined,
    $: id => { assert.ok(nodes[id], `unexpected refresh element: ${id}`); return nodes[id]; }};
`````

## PAIR 22
FILE: tests/test_dashboard.py
KIND: edit_file
old is lines 160-162 at the base; the nearest definition above the change is `test_http_assets_and_api_show_new_runs_without_restart` (line 153). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    for path, mime in (("/app.js", "javascript"), ("/wopr.js", "javascript"),
                       ("/presentation.js", "javascript"), ("/style.css", "text/css")):
        status, headers, body = request(server, path)
`````

NEW:
`````text
    for path, mime in (("/app.js", "javascript"), ("/wopr.js", "javascript"),
                       ("/presentation.js", "javascript"), ("/attention.js", "javascript"),
                       ("/style.css", "text/css")):
        status, headers, body = request(server, path)
`````

## PAIR 23
FILE: dirtywork/dashboard_assets/attention.js
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
/* What the page tells a reader who is elsewhere: the tab title, checks while hidden, notifications. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./presentation.js'));
  else root.DirtyworkAttention = factory(root.DirtyworkPresentation);
})(typeof window !== 'undefined' ? window : globalThis, function (presentation) {
  'use strict';
  const {taskTitle, ending, needsReview, runCounts} = presentation;

  // A run's end is recorded just before the last clean-up, which can still change it.
  const SECOND_LOOK = 5000;
  // A little under 30s, so that the page's 3s tick does not make it 33s.
  const HIDDEN_EVERY = 29000;
  const TEST_ADVICE = "If you do not see it, check your computer's notification settings and any Focus mode.";
  const UNSUPPORTED = 'This browser cannot show notifications.';
  const BLOCKED = 'Notifications are blocked for this page. Allow them in the site settings beside the address bar, then switch this on again.';
  const NOT_ALLOWED = 'The browser did not give permission for notifications.';

  // Which runs to announce, and when to look again. It knows nothing of the page.
  function tracker() {
    let watched = new Map(); // slug -> null while not ended, then the ending first seen and when to trust it
    const told = new Set();
    let busy = false, watching = false, unseen = false, checked = 0;
    const over = run => ['ended', 'inactive'].includes(run.activity_state);
    return {
      look(runs, now) {
        const next = new Map(), announce = [];
        let again = null;
        for (const run of runs) {
          if (told.has(run.slug)) continue;
          if (!over(run)) { next.set(run.slug, null); continue; }
          if (!watched.has(run.slug)) continue;
          const {text} = ending(run);
          let seen = watched.get(run.slug);
          if (seen?.text !== text) seen = {text, at: now + SECOND_LOOK};
          if (now < seen.at) {
            next.set(run.slug, seen);
            again = Math.min(again ?? Infinity, seen.at - now);
          } else { announce.push(run); told.add(run.slug); }
        }
        watched = next;
        busy = again !== null || runCounts(runs).active > 0;
        // A look that was under way as the page was hidden counts too.
        if (unseen && busy && !watching) { watching = true; checked = now; }
        return {announce, again};
      },
      // Checks start at the hiding, or at a later look that finds something running, and last until the page is seen.
      hid(now) { unseen = true; watching = busy; checked = now; },
      due(hidden, now) {
        if (!hidden) { unseen = false; return true; }
        if (!watching) return false;
        const secondLook = [...watched.values()].some(seen => seen && checked < seen.at && now >= seen.at);
        if (!secondLook && now - checked < HIDDEN_EVERY) return false;
        checked = now;
        return true;
      },
    };
  }

  // The thin part: the page, the browser's notifications and its storage are handed in.
  function connect({document, window, stored, remember, storageKey, open, check, now = () => Date.now()}) {
    const $ = id => document.getElementById(id);
    const runsSeen = tracker();
    const idle = document.title;
    const supported = 'Notification' in window;
    // Held here too, so that the switch works for this visit when storage is blocked.
    let wanted = stored('notify') === 'on';
    let active = 0, ended = null, timer;
    const granted = () => supported && window.Notification.permission === 'granted';
    // Away: another tab, or another program in front. A page on a second screen is not being read.
    const away = () => document.hidden || !document.hasFocus();
    function title() {
      document.title = ended ? `Ended: ${ended}` : active ? `${active} running · dirtywork` : idle;
    }
    const explain = message => { $('notify-note').textContent = message; };
    const whyNot = () => !supported ? UNSUPPORTED : window.Notification.permission === 'denied' ? BLOCKED : NOT_ALLOWED;
    function showSwitch() {
      const on = wanted && granted();
      $('notify').checked = on;
      $('notify-test').hidden = !on;
    }
    // Some browsers have Notification and still refuse to make one from a page.
    function show(heading, options, clicked) {
      try {
        const note = new window.Notification(heading, options);
        note.onclick = () => { window.focus(); clicked?.(); note.close(); };
        return true;
      } catch { return false; }
    }
    function announce(run) {
      if (!away()) return;
      ended = taskTitle(run.task, run.slug);
      if (!wanted || !granted()) return;
      const heading = run.status === 'completed' && needsReview(run) ? 'Ready for review' : ending(run).text;
      show(heading, {body: ended, tag: 'dirtywork-run-' + run.slug}, () => open(run.slug));
    }
    $('notify').addEventListener('change', async () => {
      explain('');
      const asked = $('notify').checked;
      // Permission is only ever asked here, from the click.
      if (asked && supported && window.Notification.permission === 'default') await window.Notification.requestPermission();
      wanted = asked && granted();
      if (asked && !wanted) explain(whyNot());
      remember('notify', wanted ? 'on' : 'off');
      showSwitch();
    });
    $('notify-test').addEventListener('click', () => {
      if (!granted()) { showSwitch(); explain(whyNot()); return; }
      const shown = show('dirtywork', {body: 'This is a test notification.', tag: 'dirtywork-test'});
      explain(shown ? TEST_ADVICE : UNSUPPORTED);
    });
    document.addEventListener('visibilitychange', () => { if (document.hidden) runsSeen.hid(now()); });
    window.addEventListener('focus', () => { ended = null; title(); });
    // Another tab switched it, or the storage was cleared.
    window.addEventListener('storage', ({key}) => {
      if (key !== null && key !== storageKey('notify')) return;
      wanted = stored('notify') === 'on';
      showSwitch();
    });
    showSwitch();
    return {
      due: () => runsSeen.due(document.hidden, now()),
      observe(runs) {
        const {announce: over, again} = runsSeen.look(runs, now());
        active = runCounts(runs).active;
        // The list is newest first, and the last one announced names the tab.
        [...over].reverse().forEach(announce);
        title();
        // Permission can be taken away while the switch is on.
        if (wanted) showSwitch();
        window.clearTimeout(timer);
        // Just after, because a timer may fire a moment early.
        if (again !== null) timer = window.setTimeout(check, again + 100);
      },
      // Without contact the tab does not claim that something is running.
      lost() { active = 0; title(); },
    };
  }

  return {tracker, connect};
});
`````

## PAIR 24
FILE: tests/dashboard_attention.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const test = require('node:test');
const assert = require('node:assert/strict');
const {tracker} = require('../dirtywork/dashboard_assets/attention.js');

const at = (slug, activity_state = 'ended', status = 'completed', more = {}) =>
  ({slug, activity_state, status: activity_state === 'ended' ? status : 'running', task: `Task ${slug}.`, needs_review: true, ...more});
const going = slug => at(slug, 'running');
const slugs = look => look.announce.map(run => run.slug);

test('an ending is announced once, after it has stayed the same for five seconds', () => {
  const seen = tracker();
  seen.look([going('a')], 0);
  assert.deepEqual(seen.look([at('a')], 3000), {announce: [], again: 5000});
  assert.deepEqual(seen.look([at('a')], 6000), {announce: [], again: 2000});
  assert.deepEqual(slugs(seen.look([at('a')], 8000)), ['a']);
  assert.deepEqual(seen.look([at('a')], 20000), {announce: [], again: null});
  seen.look([going('a')], 23000);
  assert.deepEqual(seen.look([at('a')], 26000), {announce: [], again: null}, 'one announcement per run');
});

test('an ending that changes is not announced until it has stayed the same', () => {
  const seen = tracker();
  seen.look([going('a')], 0);
  seen.look([at('a')], 3000);
  assert.deepEqual(seen.look([at('a', 'ended', 'export_failed')], 8000), {announce: [], again: 5000});
  assert.deepEqual(slugs(seen.look([at('a', 'ended', 'export_failed')], 13000)), ['a']);
});

test('nothing for runs that had ended at the first look or were never seen working, and never for unconfirmed', () => {
  const seen = tracker();
  seen.look([at('old'), going('a'), at('u', 'unconfirmed')], 0);
  const later = [at('old'), at('a', 'unconfirmed'), at('u', 'unconfirmed'), at('quick')];
  assert.deepEqual(seen.look(later, 10000), {announce: [], again: null});
  assert.deepEqual(seen.look(later, 20000), {announce: [], again: null});
  seen.look([at('a'), at('u', 'inactive')], 30000);
  assert.deepEqual(slugs(seen.look([at('a'), at('u', 'inactive')], 35000)), ['a', 'u']);
});

test('a hidden page checks about every 30 seconds, only if a run was working, and for as long as it stays hidden', () => {
  const idle = tracker();
  idle.look([at('old'), at('u', 'unconfirmed')], 0);
  idle.hid(0);
  assert.equal(idle.due(true, 60000), false);
  assert.equal(idle.due(false, 60000), true);

  const seen = tracker();
  seen.look([going('a')], 0);
  seen.hid(1000);
  assert.equal(seen.due(true, 4000), false);
  assert.equal(seen.due(true, 30000), true);
  assert.equal(seen.due(true, 33000), false);
  seen.look([at('a')], 33000);
  assert.equal(seen.due(true, 36000), false);
  assert.equal(seen.due(true, 38000), true, 'the second look');
  assert.equal(seen.due(true, 41000), false, 'asked for once');
  assert.deepEqual(slugs(seen.look([at('a')], 41000)), ['a']);
  assert.equal(seen.due(true, 68000), true, 'the series goes on');
  seen.look([at('a'), going('b')], 68000);
  seen.look([at('a'), at('b')], 98000);
  assert.deepEqual(slugs(seen.look([at('a'), at('b')], 103000)), ['b']);
});

test('a look that arrives after the page was hidden starts the checks, unless the page is seen again first', () => {
  const late = tracker();
  late.hid(0);
  late.look([going('a')], 1000);
  assert.equal(late.due(true, 20000), false);
  assert.equal(late.due(true, 30000), true);
  const back = tracker();
  back.hid(0);
  back.due(false, 500);
  back.look([going('a')], 1000);
  assert.equal(back.due(true, 60000), false);
});
`````

## PAIR 25
FILE: tests/dashboard_notify.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const test = require('node:test');
const assert = require('node:assert/strict');
const {connect} = require('../dirtywork/dashboard_assets/attention.js');
const {run} = require('./dashboard_page.cjs');

const at = (slug, activity_state = 'ended', more = {}) => ({...run(slug), activity_state,
  status: activity_state === 'ended' ? 'completed' : 'running', ...more});
const going = slug => at(slug, 'running');
const advice = "If you do not see it, check your computer's notification settings and any Focus mode.";

// The page and the browser, as far as the thin part uses them.
function browser({permission = 'default', answer = 'granted', stored = {}, supported = true, away = true} = {}) {
  const made = [], timers = [], opened = [], heard = {};
  const nodes = Object.fromEntries(['notify', 'notify-test', 'notify-note'].map(id => [id,
    {checked: false, hidden: false, textContent: '', addEventListener: (name, listener) => { heard[`${id} ${name}`] = listener; }}]));
  const page = {away, clock: 0, made, timers, opened, nodes, heard, asked: 0, focused: 0, stored: new Map(Object.entries(stored))};
  class Note {
    static permission = permission;
    static async requestPermission() { page.asked++; return Note.permission = answer; }
    constructor(title, options) { Object.assign(this, {title, ...options}); made.push(this); }
    close() { this.closed = true; }
  }
  page.Note = Note;
  page.document = {title: 'dirtywork · Worker observatory', hidden: false, hasFocus: () => !page.away,
    getElementById: id => nodes[id], addEventListener: (name, listener) => { heard[name] = listener; }};
  page.window = {focus: () => page.focused++, addEventListener: (name, listener) => { heard[name] = listener; },
    setTimeout: (listener, after) => timers.push(after), clearTimeout: () => {}, ...(supported ? {Notification: Note} : {})};
  page.attention = connect({document: page.document, window: page.window, now: () => page.clock, check: () => {},
    open: slug => opened.push(slug), stored: key => page.stored.get(key) ?? null, remember: (key, value) => page.stored.set(key, value),
    storageKey: key => 'dirtywork.' + key});
  page.switch = async on => { nodes.notify.checked = on; await heard['notify change'](); };
  // Looks at a run that works and then ends, past the second look.
  page.finish = (run, others = []) => {
    for (const runs of [[going(run.slug)], [run], [run]]) { page.attention.observe([...runs, ...others]); page.clock += 5000; }
  };
  return page;
}

test('the tab counts the runs at work and names the one that ended while the reader was away', () => {
  const page = browser({supported: false});
  page.attention.observe([going('a'), going('b')]);
  assert.equal(page.document.title, '2 running · dirtywork');
  page.finish(at('a'), [going('b')]);
  assert.equal(page.document.title, 'Ended: Task a.');
  page.attention.lost();
  assert.equal(page.document.title, 'Ended: Task a.');
  page.away = false; page.heard.focus();
  assert.equal(page.document.title, 'dirtywork · Worker observatory');
  page.attention.observe([going('b')]);
  page.attention.lost();
  assert.equal(page.document.title, 'dirtywork · Worker observatory', 'no contact, no claim');
});

test('nothing is announced while the page has the focus', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}, away: false});
  page.finish(at('a'));
  assert.equal(page.document.title, 'dirtywork · Worker observatory');
  assert.equal(page.made.length, 0);
});

test('one notification per run says how it ended and opens it when clicked', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  page.finish(at('a'));
  page.finish(at('b', 'ended', {status: 'verify_failed'}));
  page.finish(at('c', 'ended', {needs_review: false}));
  assert.deepEqual(page.made.map(note => [note.title, note.body]), [['Ready for review', 'Task a.'],
    ['Check failed', 'Task b.'], ['Worker finished', 'Task c.']]);
  assert.equal(new Set(page.made.map(note => note.tag)).size, 3, 'one does not replace another');
  page.made[0].onclick();
  assert.deepEqual([page.focused, page.opened, page.made[0].closed], [1, ['a'], true]);
});

test('the switch is off at first, asks only on its click and shows the test button while on', async () => {
  const page = browser();
  assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.asked], [false, true, 0]);
  await page.switch(true);
  assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.asked, page.stored.get('notify')], [true, false, 1, 'on']);
  page.heard['notify-test click']();
  assert.equal(page.nodes['notify-note'].textContent, advice);
  assert.equal(page.made.length, 1);
  await page.switch(false);
  assert.deepEqual([page.nodes['notify-test'].hidden, page.nodes['notify-note'].textContent, page.stored.get('notify')], [true, '', 'off']);
  page.finish(at('a'));
  assert.equal(page.made.length, 1);
});

test('refused, dismissed or missing notifications leave the switch off and say why', async () => {
  for (const [options, note] of [
    [{answer: 'denied'}, 'Notifications are blocked for this page. Allow them in the site settings beside the address bar, then switch this on again.'],
    [{answer: 'default'}, 'The browser did not give permission for notifications.'],
    [{supported: false}, 'This browser cannot show notifications.']]) {
    const page = browser(options);
    await page.switch(true);
    assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.nodes['notify-note'].textContent], [false, true, note]);
    page.finish(at('a'));
    assert.equal(page.document.title, 'Ended: Task a.');
    assert.equal(page.made.length, 0);
  }
});

test('permission taken back after the switch was on turns it off at the test', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  assert.equal(page.nodes.notify.checked, true);
  page.Note.permission = 'denied';
  page.heard['notify-test click']();
  assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.made.length], [false, true, 0]);
  assert.match(page.nodes['notify-note'].textContent, /blocked/);
});

test('the switch follows what another tab stored, and permission taken away', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  const shows = () => [page.nodes.notify.checked, !page.nodes['notify-test'].hidden];
  const stored = (value, key) => { page.stored.set('notify', value); page.heard.storage({key}); return shows(); };
  assert.deepEqual(stored('off', 'dirtywork.notify'), [false, false]);
  assert.deepEqual(stored('on', null), [true, true]);
  assert.deepEqual(stored('off', 'dirtywork.theme'), [true, true]);
  page.Note.permission = 'denied';
  page.attention.observe([]);
  assert.deepEqual(shows(), [false, false]);
});
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['dirtywork/dashboard_assets/attention.js', 'tests/dashboard_attention.test.cjs', 'tests/dashboard_notify.test.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_attention.test.cjs tests/dashboard_notify.test.cjs tests/dashboard_offloading.test.cjs tests/dashboard_opened.test.cjs tests/dashboard_repository_controller.test.cjs` (expect `pass 80, fail 0`).
3. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard.py` (expect `84 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B12: text sizes follow the browser's text size

~~~~~~~~text
Dashboard change 2, brief B12 (text sizes follow the browser's text size). Briefs B1 to B11 are already in this tree. All text sizes in the stylesheet become rem, at least 0.75rem. One command does the conversion; a few pairs finish it. A new test reads the stylesheet. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/style.css`, `tests/dashboard_style.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/style.css`, not `/work/dirtywork/dashboard_assets/style.css`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below. One file is new (`tests/dashboard_style.test.cjs`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

FIRST, before any pair, run exactly this command once with the bash tool, and never again. It changes sizes in `dirtywork/dashboard_assets/style.css`; the pairs below fit the file as the command leaves it:

`````text
python3 -c "import re,pathlib; p=pathlib.Path('dirtywork/dashboard_assets/style.css'); p.write_text(re.sub(r'(font(?:-size)?:)([^;}]*)', lambda m: m[1]+re.sub(r'([0-9.]+)px', lambda n: f'{max(float(n[1]),12)/16:g}rem', m[2]), p.read_text()))"
`````

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 15-18 after the command. OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
@media(max-width:800px){.activity-layout,.outcomes-layout{grid-template-columns:1fr}.wordmark-caption{display:none}.run-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.metric{padding:17px}.metric strong{font-size:1.8125rem}}
@media(max-width:500px){.app-header{padding:16px;gap:16px}.preferences{margin-left:0;gap:12px}.preferences label{gap:6px}main{padding:24px 14px}.page-heading{gap:18px}h1{font-size:1.8125rem}.metrics{gap:7px}.metric{padding:13px 10px}.metric::after{display:none}.metric>.eyebrow{font-size:0.75rem;letter-spacing:.3px}.metric strong{font-size:1.4375rem;letter-spacing:-.7px}.metric>.secondary{font-size:0.75rem}.panel{padding:16px}.run-list{grid-template-columns:1fr}.evidence-strip{gap:8px}.evidence-strip .eyebrow{font-size:0.75rem}.log-summary{flex-wrap:wrap;gap:4px 9px}.log-target{flex-basis:100%;padding-left:53px}.funnel-row{grid-template-columns:80px minmax(30px,1fr) 30px}}
@media(max-width:500px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.metric:last-child{grid-column:1/-1}.metric strong{white-space:nowrap;font-size:1.625rem}.metric>.eyebrow{font-size:0.75rem}.metric>.secondary{font-size:0.75rem}.run-detail h2{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}}
@media(pointer:coarse){button,select,.run-search{min-height:44px}}
`````

NEW:
`````text
@media(max-width:800px){.activity-layout,.outcomes-layout{grid-template-columns:1fr}.wordmark-caption{display:none}.run-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.metric{padding:17px}.metric strong{font-size:1.8125rem}}
@media(max-width:500px){.app-header{padding:16px;gap:16px}.preferences{margin-left:0;gap:12px}.preferences label{gap:6px}main{padding:24px 14px}.page-heading{gap:18px}h1{font-size:1.8125rem}.metrics{gap:7px}.metric{padding:13px 10px}.metric::after{display:none}.metric>.eyebrow{letter-spacing:.3px}.metric strong{font-size:1.4375rem;letter-spacing:-.7px}.panel{padding:16px}.run-list{grid-template-columns:1fr}.evidence-strip{gap:8px}.log-summary{flex-wrap:wrap;gap:4px 9px}.log-target{flex-basis:100%;padding-left:53px}.funnel-row{grid-template-columns:80px minmax(30px,1fr) 30px}}
@media(max-width:500px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.metric:last-child{grid-column:1/-1}.metric strong{white-space:nowrap;font-size:1.625rem}.run-detail h2{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}}
@media(pointer:coarse){button,select,.run-search{min-height:44px}}
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 23-26 after the command. OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
.offload-summary{margin-bottom:24px;background:linear-gradient(115deg,color-mix(in srgb,var(--accent) 6%,var(--surface)),var(--surface))}.offload-grid{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:24px;align-items:start}.offload-grid>div{display:flex;flex-direction:column;min-width:0}.offload-grid strong{font-size:1.875rem;font-weight:500;letter-spacing:-1px;line-height:1.4;font-variant-numeric:tabular-nums;margin:8px 0 5px}.offload-main strong{color:var(--accent)}.offload-grid h2.eyebrow{font-size:0.75rem;line-height:1.5;font-weight:400;letter-spacing:1.2px;margin:0}.offload-method{color:var(--muted);font-size:0.75rem}.offload-method p{margin-top:10px;max-width:900px;line-height:1.8}.offload-method summary{font-size:0.75rem}
@media(max-width:500px){.offload-grid{grid-template-columns:1fr 1fr;gap:18px}.offload-main{grid-column:1/-1}.offload-grid strong{font-size:1.6875rem}.offload-main strong{font-size:2.125rem}.offload-grid .eyebrow{font-size:0.75rem;letter-spacing:.6px}}
.section-info{display:inline-flex;align-items:center;justify-content:center;vertical-align:middle;width:24px;height:24px;min-width:24px;min-height:24px;padding:0;margin:0 0 0 5px;border:0;background:transparent;color:var(--muted);font:500 0.75rem/1 var(--sans);letter-spacing:0;text-transform:none;border-radius:5px;flex-shrink:0}.section-info>span{display:grid;place-items:center;width:13px;height:13px;border:1px solid currentColor;border-radius:50%}.section-info:hover,.section-info[aria-expanded=true]{color:var(--accent);background:var(--accent-soft)}.section-help{position:fixed;z-index:100;width:max-content;max-width:min(290px,calc(100vw - 24px));padding:12px 14px;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:8px;box-shadow:0 8px 24px light-dark(#16253b18,#00000040);font:0.75rem/1.7 var(--sans);overflow-wrap:anywhere}.run-identifier{display:inline-flex;align-items:center;min-width:0;gap:2px}.run-identifier>.eyebrow{overflow-wrap:anywhere}.metric::after{display:none}.evidence-strip .eyebrow{line-height:1.7}
@media(pointer:coarse){.section-info{width:32px;height:36px;min-height:36px;min-width:32px}}
`````

NEW:
`````text
.offload-summary{margin-bottom:24px;background:linear-gradient(115deg,color-mix(in srgb,var(--accent) 6%,var(--surface)),var(--surface))}.offload-grid{display:grid;grid-template-columns:1.2fr 1fr 1fr;gap:24px;align-items:start}.offload-grid>div{display:flex;flex-direction:column;min-width:0}.offload-grid strong{font-size:1.875rem;font-weight:500;letter-spacing:-1px;line-height:1.4;font-variant-numeric:tabular-nums;margin:8px 0 5px}.offload-main strong{color:var(--accent)}.offload-grid h2.eyebrow{font-size:0.75rem;line-height:1.5;font-weight:400;letter-spacing:1.2px;margin:0}.offload-method{color:var(--muted);font-size:0.75rem}.offload-method p{margin-top:10px;max-width:900px;line-height:1.8}.offload-method summary{font-size:0.75rem}
@media(max-width:500px){.offload-grid{grid-template-columns:1fr 1fr;gap:18px}.offload-main{grid-column:1/-1}.offload-grid strong{font-size:1.6875rem}.offload-main strong{font-size:2.125rem}.offload-grid .eyebrow{letter-spacing:.6px}}
.section-info{display:inline-flex;align-items:center;justify-content:center;vertical-align:middle;width:24px;height:24px;min-width:24px;min-height:24px;padding:0;margin:0 0 0 5px;border:0;background:transparent;color:var(--muted);font:500 0.75rem/1 var(--sans);letter-spacing:0;text-transform:none;border-radius:5px;flex-shrink:0}.section-info>span{display:grid;place-items:center;width:1rem;height:1rem;border:1px solid currentColor;border-radius:50%}.section-info:hover,.section-info[aria-expanded=true]{color:var(--accent);background:var(--accent-soft)}.section-help{position:fixed;z-index:100;width:max-content;max-width:min(290px,calc(100vw - 24px));padding:12px 14px;color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:8px;box-shadow:0 8px 24px light-dark(#16253b18,#00000040);font:0.75rem/1.7 var(--sans);overflow-wrap:anywhere}.run-identifier{display:inline-flex;align-items:center;min-width:0;gap:2px}.run-identifier>.eyebrow{overflow-wrap:anywhere}.metric::after{display:none}.evidence-strip .eyebrow{line-height:1.7}
@media(pointer:coarse){.section-info{width:32px;height:36px;min-height:36px;min-width:32px}}
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 120-121 after the command. OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
@media(max-width:500px){.repository-scope{padding:12px;margin-top:-6px}.repository-control{grid-template-columns:auto minmax(0,1fr);gap:7px}.repository-control>span{justify-self:start}.repository-control select{grid-column:1/-1;font-size:1rem}}
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:1.5rem}.review-following{top:0.25rem}.review-actionable,.review-following{padding:0.5rem}.review-buttons button{padding:8px 10px}.run-filters button{font-size:0.75rem}.run-jump-control select{font-size:1rem}.scope-label{font-size:0.75rem}}
`````

NEW:
`````text
@media(max-width:500px){.repository-scope{padding:12px;margin-top:-6px}.repository-control{grid-template-columns:auto minmax(0,1fr);gap:7px}.repository-control>span{justify-self:start}.repository-control select{grid-column:1/-1;font-size:1rem}}
@media(max-width:500px){.offload-summary{padding:13px 16px}.offload-grid{grid-template-columns:1fr 1fr;gap:12px}.offload-main{grid-column:1/-1}.offload-grid strong,.offload-main strong{font-size:1.5rem}.review-following{top:0.25rem}.review-actionable,.review-following{padding:0.5rem}.review-buttons button{padding:8px 10px}.run-jump-control select{font-size:1rem}}
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 156 after the command. OLD has 1 line, NEW has 2 lines.

OLD:
`````text
#notify-note:empty{display:none}
`````

NEW:
`````text
#notify-note:empty{display:none}
small{font-size:0.75rem}
`````

## PAIR 5
FILE: tests/dashboard_style.test.cjs
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const css = fs.readFileSync(path.join(__dirname, '../dirtywork/dashboard_assets/style.css'), 'utf8');

// The size in a `font` shorthand is the value before the optional line height and the family.
const sizes = [...css.matchAll(/(?<![\w-])font(-size)?\s*:\s*([^;}]+)/g)].map(([, size, value]) =>
  size ? value.trim() : value.split('/')[0].trim().split(/\s+/).filter(part => !/^\d00$/.test(part))[0])
  .filter(value => value !== 'inherit');

test('every text size is in rem and at least 0.75rem, so that it follows the browser', () => {
  assert.ok(sizes.length > 100);
  const lengths = sizes.flatMap(value => value.startsWith('clamp(')
    ? [value.slice(6).split(',')[0], value.split(',')[2].replace(')', '')] : [value]);
  // The root keeps the browser's own size.
  const wrong = lengths.filter(value => value !== '100%' && !(/^\d*\.?\d+rem$/.test(value) && parseFloat(value) >= 0.75));
  assert.deepEqual([...new Set(wrong)], []);
});

test('small print has a size of its own, not the browser step below its parent', () => {
  assert.match(css, /^small\{font-size:0\.75rem\}$/m);
});

test('the following row is sticky, and stays in its place in a window 520px high or less', () => {
  assert.match(css, /^\.review-following\{position:sticky;/m);
  assert.match(css, /^@media\(max-height:520px\)\{\.review-following\{position:static\}\}$/m);
});

test('a narrow-window rule does not repeat the smallest size', () => {
  const narrow = [...css.matchAll(/@media\(max-width:[^)]*\)\{((?:[^{}]|\{[^{}]*\})*)\}/g)];
  assert.ok(narrow.length > 5);
  assert.deepEqual(narrow.flatMap(([, rules]) => rules.match(/[^{}]+\{[^}]*font-size:0\.75rem[^}]*\}/g) || []), []);
});
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/dashboard_style.test.cjs'])]"
`````

2. Touched test files: `node --test tests/dashboard_style.test.cjs` (expect `pass 4, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B13: narrow windows and large text cut nothing off

~~~~~~~~text
Dashboard change 2, brief B13 (narrow windows and large text cut nothing off). Briefs B1 to B12 are already in this tree. Rules for narrow windows and large text, the selected tab and filter on the surface colour, and readable disabled buttons in the hidden theme. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/style.css`, `tests/dashboard_style.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/style.css`, not `/work/dirtywork/dashboard_assets/style.css`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 12-20 at the base. OLD has 9 lines, NEW has 9 lines.

OLD:
`````text
.connection-dot.offline>span{background:var(--warning);opacity:.7;box-shadow:none;animation:none}
.tabs{display:flex;background:color-mix(in srgb,var(--muted) 9%,var(--canvas));padding:4px;border-radius:8px;gap:3px}.tabs button{border:0;background:transparent;font-size:0.75rem;padding:7px 15px}.tabs button[aria-selected=true]{background:var(--surface);box-shadow:0 1px 4px light-dark(#1c304a14,#00000030)}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:22px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:var(--radius);background:linear-gradient(130deg,color-mix(in srgb,var(--accent) 4%,var(--surface)),var(--surface));position:relative;display:flex;flex-direction:column;min-width:0}.metric::after{content:"";position:absolute;top:22px;right:20px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}.metric strong{font-size:2.0625rem;line-height:1.3;font-weight:500;letter-spacing:-1.2px;margin:9px 0 7px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.secondary{font-size:0.75rem;color:var(--muted)}.mono{font-family:var(--mono)}.activity-layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(270px,1fr);gap:20px;align-items:start}.outcomes-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:20px}.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:23px;min-width:0;box-shadow:0 5px 18px light-dark(#1b2c4a04,#0000000a)}.section-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:15px}.section-head>.eyebrow{overflow-wrap:anywhere;min-width:0}.run-detail h2{margin:15px 0 8px}.stages{display:flex;gap:7px;margin:26px 0 22px}.stages>div{flex:1;font:0.75rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.stages span{display:block;height:4px;border-radius:2px;background:var(--line);margin-bottom:9px}.stages span.recorded{background:var(--accent)}.stages span.failed{background:var(--warning)}.evidence-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.5rem,1fr));gap:12px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.evidence-strip>div{display:flex;flex-direction:column;gap:8px;min-width:0}.evidence-strip .eyebrow{font-size:0.75rem;letter-spacing:.5px}.evidence-strip strong{font:0.75rem/1.6 var(--mono);overflow-wrap:anywhere}.activity-heading{margin-top:22px;margin-bottom:10px}.activity-log{background:var(--inset);border:1px solid var(--line);border-radius:8px;padding:8px 13px}.log-row{padding:9px 0;border-bottom:1px solid var(--line)}.log-row:last-child{border-bottom:0}.log-summary{display:flex;align-items:baseline;gap:9px;font:0.75rem/1.8 var(--mono);overflow-wrap:anywhere}.log-time{color:var(--muted);font-variant-numeric:tabular-nums;min-width:44px}.log-event{color:var(--accent)}.log-target{overflow-wrap:anywhere;min-width:0}.log-row summary{font:0.75rem/1.8 var(--mono);color:var(--muted);margin:4px 0;cursor:pointer}.log-row pre{font-size:0.75rem;margin:8px 0}.activity-log>.secondary{padding:12px 0}.run-list{display:flex;flex-direction:column;gap:5px}.run-choice{display:block;width:100%;text-align:left;border:1px solid transparent;background:transparent;padding:12px 11px;border-radius:7px}.run-choice:hover{background:var(--inset)}.run-choice[aria-pressed=true]{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 18%,transparent)}.run-choice-title{font-size:0.8125rem;display:block;font-weight:500;overflow-wrap:anywhere}.run-choice-meta{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:6px 0;font:0.75rem/1.7 var(--mono);color:var(--muted);flex-wrap:wrap}.run-choice-model{display:block;font:0.75rem var(--mono);color:var(--muted);overflow-wrap:anywhere}.secondary-button{font-size:0.75rem;padding:8px 12px;background:var(--inset);margin-top:12px}.funnel-row{display:grid;grid-template-columns:90px minmax(30px,1fr) 35px;gap:12px;align-items:center;margin:23px 0;font-size:0.75rem}.funnel-row>strong{font:0.75rem var(--mono);text-align:right}.funnel-track{height:8px;background:var(--line);border-radius:3px;overflow:hidden}.funnel-fill{height:100%;background:var(--accent);border-radius:3px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin-top:13px;font-size:0.75rem}th{text-align:left;color:var(--muted);font-weight:400;font-size:0.75rem}td,th{padding:14px 8px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}td:first-child{max-width:220px}td:not(:first-child){font:0.75rem var(--mono);font-variant-numeric:tabular-nums}td small{display:block;color:var(--muted);margin-top:4px}table+p{margin-top:16px}.notice{padding:13px 16px;background:var(--accent-soft);border:1px solid var(--line);border-radius:8px;font-size:0.75rem;margin:16px 0;overflow-wrap:anywhere}.notice.error{color:var(--danger);background:color-mix(in srgb,var(--danger) 6%,var(--surface));border-color:color-mix(in srgb,var(--danger) 20%,var(--line))}details:not(.log-row details){font-size:0.75rem;margin-top:16px}summary{cursor:pointer}details pre{padding:12px;background:var(--inset);border:1px solid var(--line);border-radius:6px;max-height:none}.empty-state{padding:46px 24px;text-align:center;border:1px solid var(--line);background:var(--surface);border-radius:var(--radius);margin-bottom:24px}.empty-state h2{font-size:1.5625rem;margin:8px 0}.empty-state p{color:var(--muted);margin:8px 0 20px}.empty-state code{display:inline-block;padding:12px;background:var(--inset);border-radius:6px;overflow-wrap:anywhere}footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:24px;font:0.75rem/1.8 var(--mono);color:var(--muted)}footer span{overflow-wrap:anywhere;min-width:0}#lineage{margin-top:16px;overflow-wrap:anywhere}#run-model{overflow-wrap:anywhere}
.run-search-label{display:block;font:0.75rem var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:0.75rem var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
@media(max-width:800px){.activity-layout,.outcomes-layout{grid-template-columns:1fr}.wordmark-caption{display:none}.run-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.metric{padding:17px}.metric strong{font-size:1.8125rem}}
@media(max-width:500px){.app-header{padding:16px;gap:16px}.preferences{margin-left:0;gap:12px}.preferences label{gap:6px}main{padding:24px 14px}.page-heading{gap:18px}h1{font-size:1.8125rem}.metrics{gap:7px}.metric{padding:13px 10px}.metric::after{display:none}.metric>.eyebrow{letter-spacing:.3px}.metric strong{font-size:1.4375rem;letter-spacing:-.7px}.panel{padding:16px}.run-list{grid-template-columns:1fr}.evidence-strip{gap:8px}.log-summary{flex-wrap:wrap;gap:4px 9px}.log-target{flex-basis:100%;padding-left:53px}.funnel-row{grid-template-columns:80px minmax(30px,1fr) 30px}}
@media(max-width:500px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.metric:last-child{grid-column:1/-1}.metric strong{white-space:nowrap;font-size:1.625rem}.run-detail h2{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}}
@media(pointer:coarse){button,select,.run-search{min-height:44px}}
.run-observations{display:grid;grid-template-columns:minmax(220px,1fr) minmax(220px,1fr);gap:22px}.timeline-panel,.stream-panel{min-width:0}.timeline-chart{position:relative;padding-bottom:26px}.timeline-axis{display:flex;justify-content:space-between;font:0.75rem var(--mono);color:var(--muted);margin:4px 0 12px 66px;gap:8px}.timeline-lane{display:grid;grid-template-columns:58px minmax(0,1fr);align-items:center;gap:8px;margin:13px 0}.timeline-lane-label{font:0.75rem var(--mono);color:var(--muted)}.timeline-track{height:29px;position:relative;background:repeating-linear-gradient(to right,transparent 0,transparent calc(25% - 1px),var(--line) calc(25% - 1px),var(--line) 25%);border-bottom:1px solid var(--line);margin:0 7px}.timeline-marker{position:absolute;top:2px;transform:translateX(-50%);width:24px;height:24px;min-height:24px;padding:0;border:0;background:transparent;border-radius:4px;z-index:1}.timeline-marker::after{content:"";display:block;margin:auto;width:7px;height:7px;border-radius:50%;background:var(--accent)}.timeline-marker[data-lane=model]::after{width:9px;height:9px;border-radius:2px;opacity:.65}.timeline-marker[data-lane=harness]::after{width:7px;height:7px;transform:rotate(45deg);border-radius:0}.timeline-marker[data-lane=lifecycle]::after{width:2px;height:13px;border-radius:0;background:var(--muted)}.timeline-marker[data-outcome=failed]::after{background:var(--warning)}.timeline-marker:hover,.timeline-marker[aria-pressed=true]{background:var(--accent-soft);z-index:2}.timeline-marker:focus-visible{z-index:3}.timeline-selection{font:0.75rem/1.8 var(--mono);margin-top:12px;padding:10px 12px;background:var(--inset);border-radius:7px;overflow-wrap:anywhere}.timeline-empty{padding:24px 0;font-size:0.75rem;color:var(--muted)}#timeline-note{line-height:1.8}.activity-layout{grid-template-columns:minmax(0,2.5fr) minmax(240px,1fr)}
.stream-panel .log-summary{flex-wrap:wrap}.stream-panel .log-time,.stream-panel .log-event{flex-shrink:0}.stream-panel .log-target{flex-basis:100%;padding-left:0}
`````

NEW:
`````text
.connection-dot.offline>span{background:var(--warning);opacity:.7;box-shadow:none;animation:none}
.tabs{display:flex;background:color-mix(in srgb,var(--muted) 9%,var(--canvas));padding:4px;border-radius:8px;gap:3px}.tabs button{border:1px solid transparent;background:transparent;font-size:0.75rem;padding:7px 15px}.metrics{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin-bottom:22px}.metric{padding:21px 23px;border:1px solid var(--line);border-radius:var(--radius);background:linear-gradient(130deg,color-mix(in srgb,var(--accent) 4%,var(--surface)),var(--surface));position:relative;display:flex;flex-direction:column;min-width:0}.metric::after{content:"";position:absolute;top:22px;right:20px;width:5px;height:5px;border-radius:50%;background:var(--accent);opacity:.6}.metric strong{font-size:2.0625rem;line-height:1.3;font-weight:500;letter-spacing:-1.2px;margin:9px 0 7px;font-variant-numeric:tabular-nums;overflow-wrap:anywhere}.secondary{font-size:0.75rem;color:var(--muted)}.mono{font-family:var(--mono)}.activity-layout{display:grid;grid-template-columns:minmax(0,1.5fr) minmax(270px,1fr);gap:20px;align-items:start}.outcomes-layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.35fr);gap:20px}.panel{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius);padding:23px;min-width:0;box-shadow:0 5px 18px light-dark(#1b2c4a04,#0000000a)}.section-head{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:10px;margin-bottom:15px}.section-head>.eyebrow{overflow-wrap:anywhere;min-width:0}.run-detail h2{margin:15px 0 8px}.stages{display:flex;gap:7px;margin:26px 0 22px}.stages>div{flex:1;font:0.75rem var(--mono);color:var(--muted);text-transform:uppercase;letter-spacing:.5px}.stages span{display:block;height:4px;border-radius:2px;background:var(--line);margin-bottom:9px}.stages span.recorded{background:var(--accent)}.stages span.failed{background:var(--warning)}.evidence-strip{display:grid;grid-template-columns:repeat(auto-fit,minmax(7.5rem,1fr));gap:12px;padding:16px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.evidence-strip>div{display:grid;grid-row:span 3;grid-template-rows:subgrid;align-content:start;gap:8px;min-width:0}.evidence-strip .eyebrow{font-size:0.75rem;letter-spacing:.5px}.evidence-strip strong{font:0.75rem/1.6 var(--mono);overflow-wrap:anywhere}.activity-heading{margin-top:22px;margin-bottom:10px}.activity-log{background:var(--inset);border:1px solid var(--line);border-radius:8px;padding:8px 13px}.log-row{padding:9px 0;border-bottom:1px solid var(--line)}.log-row:last-child{border-bottom:0}.log-summary{display:flex;align-items:baseline;gap:9px;font:0.75rem/1.8 var(--mono);overflow-wrap:anywhere}.log-time{color:var(--muted);font-variant-numeric:tabular-nums;min-width:44px}.log-event{color:var(--accent)}.log-target{overflow-wrap:anywhere;min-width:0}.log-row summary{font:0.75rem/1.8 var(--mono);color:var(--muted);margin:4px 0;cursor:pointer}.log-row pre{font-size:0.75rem;margin:8px 0}.activity-log>.secondary{padding:12px 0}.run-list{display:flex;flex-direction:column;gap:5px}.run-choice{display:block;width:100%;text-align:left;border:1px solid transparent;background:transparent;padding:12px 11px;border-radius:7px}.run-choice:hover{background:var(--inset)}.run-choice[aria-pressed=true]{background:var(--accent-soft);border-color:color-mix(in srgb,var(--accent) 18%,transparent)}.run-choice-title{font-size:0.8125rem;display:block;font-weight:500;overflow-wrap:anywhere}.run-choice-meta{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:6px 0;font:0.75rem/1.7 var(--mono);color:var(--muted);flex-wrap:wrap}.run-choice-model{display:block;font:0.75rem var(--mono);color:var(--muted);overflow-wrap:anywhere}.secondary-button{font-size:0.75rem;padding:8px 12px;background:var(--inset);margin-top:12px}.funnel-row{display:grid;grid-template-columns:6rem minmax(30px,1fr) 2.5rem;gap:12px;align-items:center;margin:23px 0;font-size:0.75rem}.funnel-row>strong{font:0.75rem var(--mono);text-align:right}.funnel-track{height:8px;background:var(--line);border-radius:3px;overflow:hidden}.funnel-fill{height:100%;background:var(--accent);border-radius:3px}.table-wrap{overflow-x:auto}table{width:100%;border-collapse:collapse;margin-top:13px;font-size:0.75rem}th{text-align:left;color:var(--muted);font-weight:400;font-size:0.75rem}td,th{padding:14px 8px;border-bottom:1px solid var(--line);overflow-wrap:anywhere}td:first-child{max-width:220px}td:not(:first-child){font:0.75rem var(--mono);font-variant-numeric:tabular-nums}td small{display:block;color:var(--muted);margin-top:4px}table+p{margin-top:16px}.notice{padding:13px 16px;background:var(--accent-soft);border:1px solid var(--line);border-radius:8px;font-size:0.75rem;margin:16px 0;overflow-wrap:anywhere}.notice.error{color:var(--danger);background:color-mix(in srgb,var(--danger) 6%,var(--surface));border-color:color-mix(in srgb,var(--danger) 20%,var(--line))}details:not(.log-row details){font-size:0.75rem;margin-top:16px}summary{cursor:pointer}details pre{padding:12px;background:var(--inset);border:1px solid var(--line);border-radius:6px;max-height:none}.empty-state{padding:46px 24px;text-align:center;border:1px solid var(--line);background:var(--surface);border-radius:var(--radius);margin-bottom:24px}.empty-state h2{font-size:1.5625rem;margin:8px 0}.empty-state p{color:var(--muted);margin:8px 0 20px}.empty-state code{display:inline-block;padding:12px;background:var(--inset);border-radius:6px;overflow-wrap:anywhere}footer{display:flex;justify-content:space-between;gap:16px;flex-wrap:wrap;margin-top:24px;font:0.75rem/1.8 var(--mono);color:var(--muted)}footer span{overflow-wrap:anywhere;min-width:0}#lineage{margin-top:16px;overflow-wrap:anywhere}#run-model{overflow-wrap:anywhere}
.run-search-label{display:block;font:0.75rem var(--mono);color:var(--muted);margin-bottom:6px}.run-search{width:100%;min-height:38px;padding:9px 11px;font:0.75rem var(--sans);color:var(--ink);background:var(--inset);border:1px solid var(--line);border-radius:7px;margin-bottom:12px}.run-search:focus-visible{outline:2px solid var(--accent);outline-offset:2px}.activity-log{max-height:560px;overflow-y:auto;scrollbar-color:var(--line) var(--inset)}
@media(max-width:800px){.activity-layout,.outcomes-layout{grid-template-columns:1fr}.wordmark-caption{display:none}.run-list{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.metric{padding:17px}.metric strong{font-size:1.8125rem}}
@media(max-width:500px){.app-header{padding:16px;gap:16px}.preferences{margin-left:0;gap:12px}.preferences label{gap:6px}main{padding:24px 14px}.page-heading{gap:18px}h1{font-size:1.8125rem}.metrics{gap:7px}.metric{padding:13px 10px}.metric::after{display:none}.metric>.eyebrow{letter-spacing:.3px}.metric strong{font-size:1.4375rem;letter-spacing:-.7px}.panel{padding:16px}.run-list{grid-template-columns:1fr}.evidence-strip{gap:8px}.log-summary{flex-wrap:wrap;gap:4px 9px}.log-target{flex-basis:100%;padding-left:53px}.funnel-row{grid-template-columns:5rem minmax(30px,1fr) 2rem}}
@media(max-width:500px){.metrics{grid-template-columns:repeat(2,minmax(0,1fr))}.metric:last-child{grid-column:1/-1}.metric strong{white-space:nowrap;font-size:1.625rem}.run-detail h2{display:-webkit-box;-webkit-box-orient:vertical;-webkit-line-clamp:4;overflow:hidden}}
@media(pointer:coarse){button,select,.run-search{min-height:44px}}
.run-observations{display:grid;grid-template-columns:minmax(220px,1fr) minmax(220px,1fr);gap:22px}.timeline-panel,.stream-panel{min-width:0}.timeline-chart{position:relative;padding-bottom:26px}.timeline-axis{display:flex;justify-content:space-between;font:0.75rem var(--mono);color:var(--muted);margin:4px 0 12px 4.5rem;gap:8px}.timeline-lane{display:grid;grid-template-columns:4rem minmax(0,1fr);align-items:center;gap:8px;margin:13px 0}.timeline-lane-label{font:0.75rem var(--mono);color:var(--muted)}.timeline-track{height:29px;position:relative;background:repeating-linear-gradient(to right,transparent 0,transparent calc(25% - 1px),var(--line) calc(25% - 1px),var(--line) 25%);border-bottom:1px solid var(--line);margin:0 7px}.timeline-marker{position:absolute;top:2px;transform:translateX(-50%);width:24px;height:24px;min-height:24px;padding:0;border:0;background:transparent;border-radius:4px;z-index:1}.timeline-marker::after{content:"";display:block;margin:auto;width:7px;height:7px;border-radius:50%;background:var(--accent)}.timeline-marker[data-lane=model]::after{width:9px;height:9px;border-radius:2px;opacity:.65}.timeline-marker[data-lane=harness]::after{width:7px;height:7px;transform:rotate(45deg);border-radius:0}.timeline-marker[data-lane=lifecycle]::after{width:2px;height:13px;border-radius:0;background:var(--muted)}.timeline-marker[data-outcome=failed]::after{background:var(--warning)}.timeline-marker:hover,.timeline-marker[aria-pressed=true]{background:var(--accent-soft);z-index:2}.timeline-marker:focus-visible{z-index:3}.timeline-selection{font:0.75rem/1.8 var(--mono);margin-top:12px;padding:10px 12px;background:var(--inset);border-radius:7px;overflow-wrap:anywhere}.timeline-empty{padding:24px 0;font-size:0.75rem;color:var(--muted)}#timeline-note{line-height:1.8}.activity-layout{grid-template-columns:minmax(0,2.5fr) minmax(240px,1fr)}
.stream-panel .log-summary{flex-wrap:wrap}.stream-panel .log-time,.stream-panel .log-event{flex-shrink:0}.stream-panel .log-target{flex-basis:100%;padding-left:0}
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 62-64 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
:root[data-theme=wopr] .app-header{border-bottom-color:var(--neon-cyan);box-shadow:0 2px 22px #33efff18}
:root[data-theme=wopr] .tabs button[aria-selected=true]{color:var(--neon-cyan);box-shadow:inset 0 -2px var(--neon-cyan),0 0 12px #33efff18}
:root[data-theme=wopr] .panel{border-top-color:#33efff80}
`````

NEW:
`````text
:root[data-theme=wopr] .app-header{border-bottom-color:var(--neon-cyan);box-shadow:0 2px 22px #33efff18}
:root[data-theme=wopr] .panel{border-top-color:#33efff80}
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 94-96 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
.repository-control{display:grid;grid-template-columns:auto 24px minmax(0,1fr);align-items:center;gap:8px;min-width:0}.repository-control label{font:0.75rem var(--mono);color:var(--muted)}.repository-control .section-info{margin:0}.repository-control select{width:100%;max-width:100%;min-width:0;padding:7px 10px;background:var(--inset);font:0.75rem var(--mono);text-overflow:ellipsis}.repository-control select:focus-visible{outline:2px solid var(--accent);outline-offset:3px}#repository-context{min-width:0;overflow-wrap:anywhere;line-height:1.7}
.run-location{display:grid;gap:6px;margin:14px 0 0;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.run-location-row{display:grid;grid-template-columns:78px minmax(0,1fr);gap:12px;align-items:baseline;min-width:0}.run-location dt{font-size:0.75rem;color:var(--muted)}.run-location dd{margin:0;min-width:0;font:0.75rem/1.7 var(--mono);color:var(--ink);overflow-wrap:anywhere}
.scope-label{font:0.75rem/1.6 var(--mono);color:var(--muted);margin:0 0 10px;letter-spacing:.4px;max-width:100%;overflow-wrap:anywhere}
`````

NEW:
`````text
.repository-control{display:grid;grid-template-columns:auto 24px minmax(0,1fr);align-items:center;gap:8px;min-width:0}.repository-control label{font:0.75rem var(--mono);color:var(--muted)}.repository-control .section-info{margin:0}.repository-control select{width:100%;max-width:100%;min-width:0;padding:7px 10px;background:var(--inset);font:0.75rem var(--mono);text-overflow:ellipsis}.repository-control select:focus-visible{outline:2px solid var(--accent);outline-offset:3px}#repository-context{min-width:0;overflow-wrap:anywhere;line-height:1.7}
.run-location{display:grid;gap:6px;margin:14px 0 0;padding:12px 0;border-top:1px solid var(--line);border-bottom:1px solid var(--line)}.run-location-row{display:grid;grid-template-columns:6rem minmax(0,1fr);gap:12px;align-items:baseline;min-width:0}.run-location dt{font-size:0.75rem;color:var(--muted)}.run-location dd{margin:0;min-width:0;font:0.75rem/1.7 var(--mono);color:var(--ink);overflow-wrap:anywhere}
.scope-label{font:0.75rem/1.6 var(--mono);color:var(--muted);margin:0 0 10px;letter-spacing:.4px;max-width:100%;overflow-wrap:anywhere}
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 99-101 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
.recent-panel{grid-column:2;grid-row:1}.run-detail{grid-column:1;grid-row:1}
.run-filters{display:flex;flex-wrap:wrap;gap:5px;margin:0 0 15px}.run-filters button{font-size:0.75rem;padding:5px 8px}.run-filters button span{font:0.75rem var(--mono);color:var(--muted);margin-left:4px}.run-filters button[aria-pressed=true]{background:var(--accent-soft);border-color:var(--accent);color:var(--accent)}
.run-jump-control{display:none}.run-jump-control select{width:100%;min-width:0;padding:8px 10px;background:var(--inset);font-size:0.75rem;text-overflow:ellipsis}
`````

NEW:
`````text
.recent-panel{grid-column:2;grid-row:1}.run-detail{grid-column:1;grid-row:1}
.run-filters{display:flex;flex-wrap:wrap;gap:5px;margin:0 0 15px}.run-filters button{font-size:0.75rem;padding:5px 8px}.run-filters button span{font:0.75rem var(--mono);color:var(--muted);margin-left:4px}.run-filters button[aria-pressed=true],.tabs button[aria-selected=true]{background:var(--surface);border-color:var(--accent);color:var(--accent)}
.run-jump-control{display:none}.run-jump-control select{width:100%;min-width:0;padding:8px 10px;background:var(--inset);font-size:0.75rem;text-overflow:ellipsis}
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 157 at the base. OLD has 1 line, NEW has 4 lines.

OLD:
`````text
small{font-size:0.75rem}
`````

NEW:
`````text
small{font-size:0.75rem}
.diff-count-add,.diff-count-remove{white-space:nowrap}
@media(max-width:25rem){.stages{flex-wrap:wrap}.stages>div{flex:1 1 40%;min-width:0;overflow-wrap:anywhere}.tabs button{padding:7px 0.5rem}}
:root[data-theme=wopr] .review-buttons button:disabled{opacity:.6}
`````

## PAIR 6
FILE: tests/dashboard_style.test.cjs
KIND: edit_file
old is lines 24-26 at the base. OLD has 3 lines, NEW has 30 lines.

OLD:
`````text
});

test('the following row is sticky, and stays in its place in a window 520px high or less', () => {
`````

NEW:
`````text
});

test('columns that hold text grow with it', () => {
  const columns = [...css.matchAll(/\.(run-location-row|timeline-lane|funnel-row)\{[^}]*?grid-template-columns:([^;}]+)/g)];
  assert.equal(new Set(columns.map(([, name]) => name)).size, 3);
  // Only the floor of the flexible track may stay in pixels.
  assert.deepEqual(columns.map(([, , value]) => value.replace(/minmax\([^)]*\)/g, '')).filter(value => value.includes('px')), []);
  assert.match(css, /\.timeline-axis\{[^}]*margin:[^;}]* 4\.5rem[;}]/);
});

test('at narrow widths the stages wrap, a line count stays whole and the strip values stand in one line', () => {
  assert.match(css, /^@media\(max-width:25rem\)\{\.stages\{flex-wrap:wrap\}/m);
  assert.match(css, /^\.diff-count-add,\.diff-count-remove\{white-space:nowrap\}$/m);
  assert.match(css, /\.evidence-strip>div\{[^}]*grid-template-rows:subgrid/);
});

test('the open tab looks like the selected filter button, on the surface colour', () => {
  const selected = '.run-filters button[aria-pressed=true],.tabs button[aria-selected=true]';
  assert.ok(css.includes(`${selected}{background:var(--surface);border-color:var(--accent);color:var(--accent)}`));
  // No other rule, in any theme, restyles the open tab.
  assert.equal(css.split('[aria-selected=true]').length, 2);
});

test('disabled review buttons in the hidden theme are dimmed less, to stay readable', () => {
  const opacity = [...css.matchAll(/:root\[data-theme=wopr\] \.review-buttons button:disabled\{opacity:([\d.]+)\}/g)];
  assert.equal(opacity.length, 1);
  assert.ok(Number(opacity[0][1]) >= 0.55);
});

test('the following row is sticky, and stays in its place in a window 520px high or less', () => {
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_style.test.cjs` (expect `pass 8, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief B14: two small faults from the last check

~~~~~~~~text
Dashboard change 2, brief B14 (two small faults from the last check). Briefs B1 to B13 are already in this tree. A long repository name in the top line breaks instead of widening the page, and the advice about the test notification goes away with its button. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/attention.js`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_notify.test.cjs`, `tests/dashboard_style.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/attention.js`, not `/work/dirtywork/dashboard_assets/attention.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/attention.js
KIND: edit_file
old is lines 77-78 at the base; the nearest definition above the change is `showSwitch` (line 76). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
      const on = wanted && granted();
      $('notify').checked = on;
`````

NEW:
`````text
      const on = wanted && granted();
      // The advice about the test notification goes with its button.
      if (!on && !$('notify-test').hidden) explain('');
      $('notify').checked = on;
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 134-135 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
#review-newest,#next-review{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
`````

NEW:
`````text
.next-line{display:flex;flex-wrap:wrap;align-items:center;gap:0.625rem 1rem;margin:-0.5rem 0 1.375rem;font-size:1rem}
#next-text{min-width:0;overflow-wrap:anywhere}
#review-newest,#next-review{padding:0.4375rem 0.875rem;color:var(--accent);border-color:var(--accent);font-size:0.8125rem}
`````

## PAIR 3
FILE: tests/dashboard_notify.test.cjs
KIND: edit_file
old is lines 119-120 at the base; the nearest definition above the change is `Note` (line 17). OLD has 2 lines, NEW has 14 lines. The last line of NEW ends with exactly these 3 characters: `});`.

OLD:
`````text
  assert.deepEqual(shows(), [false, false]);
});
`````

NEW:
`````text
  assert.deepEqual(shows(), [false, false]);
});

test('the advice about the test notification goes with its button', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  const advice = () => page.nodes['notify-note'].textContent;
  page.heard['notify-test click']();
  assert.match(advice(), /check your computer's notification settings/);
  page.attention.observe([]);
  assert.match(advice(), /check your computer's notification settings/);
  page.stored.set('notify', 'off');
  page.heard.storage({key: 'dirtywork.notify'});
  assert.equal(advice(), '');
});
`````

## PAIR 4
FILE: tests/dashboard_style.test.cjs
KIND: edit_file
old is lines 38-40 at the base. OLD has 3 lines, NEW has 7 lines.

OLD:
`````text
});

test('the open tab looks like the selected filter button, on the surface colour', () => {
`````

NEW:
`````text
});

test('a long repository name in the top line breaks instead of widening the page', () => {
  assert.match(css, /^#next-text\{min-width:0;overflow-wrap:anywhere\}$/m);
});

test('the open tab looks like the selected filter button, on the surface colour', () => {
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_notify.test.cjs tests/dashboard_style.test.cjs` (expect `pass 17, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~
