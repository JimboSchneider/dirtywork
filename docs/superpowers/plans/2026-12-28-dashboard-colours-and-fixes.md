# Dashboard colours and nine fixes: Implementation Plan

> **For agentic workers:** the product code is written by dirtywork with the local worker, one brief per task, from a tested reference (the repository's dogfood rule). Steps use checkbox (`- [ ]`) syntax.

**Goal:** give every colour in the hidden theme one job, and remove nine small bugs from the dashboard page.

**Architecture:** browser code only (`dirtywork/dashboard_assets/`). Small pure helpers go where Node tests can load them; colours are rules scoped to the hidden theme.

**Tech stack:** plain JavaScript and CSS, no build step; Node's own test runner; pytest.

**Spec:** `docs/superpowers/specs/2026-12-28-dashboard-colours-and-fixes-design.md`

## Global constraints

- Ion, Orchid and Terminal: the computed colours do not change, light or dark.
- No new feature, no layout change, no text size change except the "Tokens offloaded" label.
- The guide, the README, commit messages and the pull request say "the hidden theme", never its name or how to open it.
- DRY and SOLID: one helper per rule, no second copy of a text or colour.
- Every text colour in the hidden theme has a contrast of at least 4.5 to 1.
- Exact texts: `Not ready to review yet`; `Select a run…`; `[ VERIFICATION FAILED ]`;
  `Lost contact with the dashboard. Start it again with: dirtywork dashboard. This page reconnects by itself.`;
  `Not confirmed. Your note is still here. The page checks again by itself; look at the status before you try again.`;
  without a typed note `Not confirmed. The page checks again by itself; look at the status before you try again.`;
  `This run already has a verdict.`

## Review focus

1. The dashboard answers with an error (it is running): the page must not say "Lost contact". It shows the server's message and "Retrying automatically."
2. Browser storage is blocked or full: typing a note still works, and nothing is thrown.
3. A note typed for run A never appears on run B, also after a reload.
4. A decision that was saved although the browser saw a timeout: the next refresh shows the saved decision and its saved note, not the draft, and no "Not confirmed". Another decision on the run shows `This run already has a verdict.`
5. An accepted run whose final check had failed: the badge says "Accepted" without the failure colour; "Verification: Failed" keeps it.

## Task 1: say the right thing (fixes 3 to 7)

**Files:** `dirtywork/dashboard_assets/presentation.js`, `wopr.js`, `app.js`; tests `tests/dashboard_presentation.test.cjs`, `dashboard_wopr.test.cjs`, `dashboard_timeline.test.cjs`, `dashboard_selection.test.cjs`, `dashboard_repository_controller.test.cjs`.

**Produces:** `presentation.sentences(...parts) -> string`: trims each part, drops empty ones, ends each with a full stop unless it already ends in `.`, `!`, `?` or `…`, joins with one space.

- [ ] Failing tests: `sentences('Failed to fetch', 'Retrying automatically.')` is `Failed to fetch. Retrying automatically.`; a part that ends in `.` gets no second one; an empty or missing part leaves no gap. `statusStamp` for an ended `verify_failed` run is `[ VERIFICATION FAILED ]`, the five statuses tested today are unchanged. A Reject entry in the review history has no "failed or blocked" in its label and still has `data-outcome="failed"`; a failed tool marker keeps the words. The run menu's first entry says `Select a run…` after the first list. A running run is headed `Not ready to review yet`.
- [ ] Failing tests for the connection message: a rejected `fetch` or a timeout gives the exact text above with the browser's error in the notice's `title`; an answer with an error status gives `sentences(<server message>, 'Retrying automatically.')` and an empty `title`.
- [ ] Implement. All places that glue two sentences together today use `sentences` (task type, review, selected run, page refresh).
- [ ] `node --test tests/dashboard_*.test.cjs` and the full Python suite pass. Commit: `fix(dashboard): messages say what is true`.

## Task 2: keep what the reader is holding (fixes 1 and 2)

**Files:** `dirtywork/dashboard_assets/app.js`; tests `tests/dashboard_presentation.test.cjs` or the file that already loads the function.

**Interfaces:** `set(id, value)` writes only when the text differs. Rebuilt lists keep a selection too: `changed(node, data) -> boolean` and `replaceRows(id, items, row)` rebuild a list only when its data changes. `noteDraft(slug) -> string` and `keepNoteDraft(slug, text)` are the only readers and writers of drafts: memory first, copied to `sessionStorage` under `dirtywork.note.<slug>`; an empty text removes the entry; storage errors are swallowed as in `stored` and `remember`.

- [ ] Failing tests: `set` with the same text makes no write, with `null` over an empty text makes none, with a new text makes one. A draft survives a new page (new memory, same storage), belongs to its run only, is gone after Accept or Reject is saved, stays after a failed save and after Start Review, and works in memory when storage throws.
- [ ] Failing tests: a failed save shows the server's or browser's message and then the exact text above, with `Your note is still here.` only when a note was typed. Once the run shows a verdict the message is gone if that decision was saved, else it reads `This run already has a verdict.` A restored note opens its section. The funnel and model rows survive a refresh with unchanged data.
- [ ] Implement, run both suites, commit: `fix(dashboard): a refresh keeps selected text and review notes`.

## Task 3: one colour per job (colours, fixes 8 and 9)

**Files:** `dirtywork/dashboard_assets/style.css`, `app.js` (tone), tests in the file that loads `renderDetail`'s neighbours.

**Interfaces:** `setTone(id, bad)` sets `data-tone="bad"` or removes the attribute. Callers: `#verdict` when the verdict is `reject`; `#verification` when `verify.passed` is `false`; `#run-status` when the verdict is `reject`, or when there is no verdict, the run is not `running` and the final check failed. Choosing another run clears the mark on `#verdict`.

- [ ] Failing tests for the three callers, including an accepted run whose final check failed.
- [ ] Add the approved rules after the hidden theme's existing ones, and remove the older rules they replace. `.file-diff summary:focus-visible{outline-offset:-3px;border-radius:7px}` applies to all themes.
- [ ] Both suites pass; in a headless browser: colours of the other three themes unchanged, contrast, focus ring, label size. Commit: `feat(dashboard): one colour per job in the hidden theme`.

## Briefs

One commit is one or more runs, in this order, each passing both suites by itself: Task 1 is briefs D1 and D2; Task 2 is D3, D4 and D5; Task 3 is D6.

## After the runs

- [ ] Compare each result with the reference byte for byte; run both suites again on the host. The worker image has Node, so its gate runs `node --test tests/dashboard_*.test.cjs` as well as the Python suite.
- [ ] Ledger, samplers, this plan with the briefs word for word, one docs commit. Then ask the owner before anything is pushed.

## The worker briefs, word for word

Each brief is the task text of one run. The briefs build on each other in this order.

### Brief D1: messages say what is true, first half

~~~~~~~~text
Dashboard change 1, brief D1 (messages say what is true, first half). The dashboard page gets one helper, sentences, that joins message parts so each reads as its own sentence. A running run is headed Not ready to review yet, the run menu's first entry becomes a prompt once runs are listed, a review entry in the history no longer says it failed or was blocked, and a run that ended on a failed final check no longer reads as lost signal in the hidden theme. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/presentation.js`, `dirtywork/dashboard_assets/wopr.js`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_presentation.test.cjs`, `tests/dashboard_selection.test.cjs`, `tests/dashboard_timeline.test.cjs`, `tests/dashboard_wopr.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS or HTML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
8 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 317-319 at the base; the nearest definition above the change is `renderReviewControls` (line 303).

OLD:
`````text
    } else if (!eligible) {
      set('review-summary-title', 'Waiting for review');
      set('review-summary-note', run.activity_state === 'running'
`````

NEW:
`````text
    } else if (!eligible) {
      set('review-summary-title', run.activity_state === 'running' ? 'Not ready to review yet' : 'Waiting for review');
      set('review-summary-note', run.activity_state === 'running'
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 492-496 at the base; the nearest definition above the change is `renderList` (line 477).

OLD:
`````text
    if (!previousOption) {
      previousOption = element('option', '', 'Select a run…'); previousOption.value = '';
      jump.insertBefore(previousOption, jump.firstChild);
    }
    for (const run of runs) {
`````

NEW:
`````text
    if (!previousOption) {
      previousOption = element('option'); previousOption.value = '';
      jump.insertBefore(previousOption, jump.firstChild);
    }
    // The page ships this entry as "Loading runs…".
    const prompt = 'Select a run…';
    if (previousOption.textContent !== prompt) previousOption.textContent = prompt;
    for (const run of runs) {
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 662-664 at the base; the nearest definition above the change is `renderTimeline` (line 583).

OLD:
`````text
      if (button.children[1].textContent !== time.label) button.children[1].textContent = time.label;
      button.setAttribute('aria-label', `${point.label} · ${time.label}${point.outcome === 'failed' ? ' · failed or blocked' : ''}`);
      button.setAttribute('aria-pressed', String(key === timelineSelection));
`````

NEW:
`````text
      if (button.children[1].textContent !== time.label) button.children[1].textContent = time.label;
      button.setAttribute('aria-label', `${point.label} · ${time.label}`);
      button.setAttribute('aria-pressed', String(key === timelineSelection));
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/presentation.js
KIND: edit_file
old is lines 59-60 at the base; the nearest definition above the change is `runCounts` (line 53).

OLD:
`````text
  return {taskTitle, scopeSnapshot, filterRuns, runCounts};
});
`````

NEW:
`````text
  // Join message parts so each one reads as its own sentence.
  function sentences(...parts) {
    return parts.map(part => String(part ?? '').trim()).filter(Boolean)
      .map(part => /[.!?…]$/.test(part) ? part : part + '.').join(' ');
  }

  return {taskTitle, scopeSnapshot, filterRuns, runCounts, sentences};
});
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/wopr.js
KIND: edit_file
old is lines 16-17 at the base; the nearest definition above the change is `statusStamp` (line 8).

OLD:
`````text
    }
    if (run.status === 'completed') {
`````

NEW:
`````text
    }
    if (run.status === 'verify_failed') return '[ VERIFICATION FAILED ]';
    if (run.status === 'completed') {
`````

## PAIR 6
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 300-302 at the base; the nearest definition above the change is `taskTypeHarness` (line 195).

OLD:
`````text
  const ui = taskTypeHarness();
  for (const activity_state of ['running', 'unconfirmed', null]) {
    const run = {...ui.state.detail, verdict: null, review_eligible: false, status: 'running', activity_state};
`````

NEW:
`````text
  const ui = taskTypeHarness();
  for (const [activity_state, title] of [['running', 'Not ready to review yet'],
    ['unconfirmed', 'Waiting for review'], [null, 'Waiting for review']]) {
    const run = {...ui.state.detail, verdict: null, review_eligible: false, status: 'running', activity_state};
`````

## PAIR 7
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 306-308 at the base; the nearest definition above the change is `taskTypeHarness` (line 195).

OLD:
`````text
    assert.doesNotMatch(ui.nodes['review-panel'].className, /\breview-actionable\b/);
    assert.match(ui.nodes['review-summary-title'].textContent, /waiting|running/i);
    assert.match(ui.nodes['review-summary-note'].textContent, /worker|finish|end/i);
`````

NEW:
`````text
    assert.doesNotMatch(ui.nodes['review-panel'].className, /\breview-actionable\b/);
    assert.equal(ui.nodes['review-summary-title'].textContent, title);
    assert.match(ui.nodes['review-summary-note'].textContent, /worker|finish|end/i);
`````

## PAIR 8
FILE: tests/dashboard_presentation.test.cjs
KIND: edit_file
old is lines 107-108 at the base; the nearest definition above the change is `presentation` (line 9).

OLD:
`````text
  assert.deepEqual({...context.window.DirtyworkPresentation.runCounts(runs)}, {all: 7, active: 1, review: 2});
});
`````

NEW:
`````text
  assert.deepEqual({...context.window.DirtyworkPresentation.runCounts(runs)}, {all: 7, active: 1, review: 2});
});

test('sentences joins messages with one full stop each and leaves no gap', () => {
  const {sentences} = presentation();
  assert.equal(sentences('Failed to fetch', 'Retrying automatically.'), 'Failed to fetch. Retrying automatically.');
  assert.equal(sentences(' Saved. ', 'Really?', 'Stop!', 'Loading…'), 'Saved. Really? Stop! Loading…');
  assert.equal(sentences('', undefined, null, '  ', 'Retrying'), 'Retrying.');
});
`````

## PAIR 9
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 166-168 at the base; the nearest definition above the change is `jumpValues` (line 115).

OLD:
`````text
});

test('identical polling retains jump options and an in-progress native selection', () => {
`````

NEW:
`````text
});

test('the loading entry of the run menu becomes a prompt once runs are listed', () => {
  const ui = harness();
  const loading = new Element('option', '', 'Loading runs…');
  ui.nodes['run-jump'].append(loading);
  ui.render();
  assert.equal(ui.nodes['run-jump'].children[0], loading);
  assert.equal(loading.textContent, 'Select a run…');
});

test('identical polling retains jump options and an in-progress native selection', () => {
`````

## PAIR 10
FILE: tests/dashboard_timeline.test.cjs
KIND: edit_file
old is lines 117-119 at the base; the nearest definition above the change is `reviews` (line 85).

OLD:
`````text
  assert.match(ui.nodes['timeline-selection'].textContent, /Oct 19, 2026/);
  assert.match(ui.nodes['timeline-selection'].textContent, /failed or blocked/);
});
`````

NEW:
`````text
  assert.match(ui.nodes['timeline-selection'].textContent, /Oct 19, 2026/);
  assert.match(ui.nodes['timeline-selection'].textContent, /Review: reject/);
  assert.doesNotMatch(ui.nodes['timeline-selection'].textContent, /failed or blocked/);
  assert.equal(reviews(ui)[0].dataset.outcome, 'failed');
});

test('a failed tool marker says it failed or was blocked', () => {
  const ui = harness();
  ui.render(run([{...point(1, 'tools', 60, 'Tool refused'), outcome: 'failed'}]));
  assert.match(markers(ui)[0].getAttribute('aria-label'), /failed or blocked/);
});
`````

## PAIR 11
FILE: tests/dashboard_wopr.test.cjs
KIND: edit_file
old is lines 60-62 at the base; the nearest definition above the change is `event` (line 22).

OLD:
`````text
});

test('stopped processes and terminal failures report lost signal', () => {
`````

NEW:
`````text
});

test('a run that ended on a failed final check says so instead of reporting lost signal', () => {
  assert.equal(statusStamp(run({status: 'verify_failed', activity_state: 'ended'})), '[ VERIFICATION FAILED ]');
});

test('stopped processes and terminal failures report lost signal', () => {
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_presentation.test.cjs tests/dashboard_selection.test.cjs tests/dashboard_timeline.test.cjs tests/dashboard_wopr.test.cjs` (expect `pass 68, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief D2: messages say what is true, second half

~~~~~~~~text
Dashboard change 1, brief D2 (messages say what is true, second half). Brief D1 is already in this tree. The page tells a dashboard it cannot reach apart from one that answers with an error, shows one plain message for lost contact with the browser's own error as hover text, and uses the sentences helper for every message made of two parts. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_repository_controller.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS or HTML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 246-250 at the base; the nearest definition above the change is `api` (line 246).

OLD:
`````text
  async function api(path) {
    const response = await fetch(path, {cache: 'no-store', signal: AbortSignal.timeout(15000)});
    if (!response.ok) throw new Error(`Run records request failed (${response.status}).`);
    return response.json();
  }
`````

NEW:
`````text
  async function api(path) {
    // `lost` marks the failures where no answer arrived from the dashboard.
    const lost = error => { throw Object.assign(error, {lost: true}); };
    const response = await fetch(path, {cache: 'no-store', signal: AbortSignal.timeout(15000)}).catch(lost);
    if (!response.ok) {
      const payload = await response.json().catch(() => null);
      throw new Error(payload?.error || `Run records request failed (${response.status}).`);
    }
    return response.json().catch(error => { if (error.name === 'SyntaxError') throw error; lost(error); });
  }
  const lostContact = 'Lost contact with the dashboard. Start it again with: dirtywork dashboard. This page reconnects by itself.';
  function showError(error, advice) {
    set('error', error.lost ? lostContact : presentation.sentences(error.message, advice));
    $('error').title = error.lost ? error.message : '';
    $('error').hidden = false;
  }
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 293-295 at the base; the nearest definition above the change is `performTaskType` (line 272).

OLD:
`````text
    } catch (error) {
      state.taskTypeFeedback = {slug, message: error.message + ' Refresh to check the saved type before retrying.', error: true};
    } finally {
`````

NEW:
`````text
    } catch (error) {
      state.taskTypeFeedback = {slug, message: presentation.sentences(error.message, 'Refresh to check the saved type before retrying.'), error: true};
    } finally {
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 364-366 at the base; the nearest definition above the change is `performReview` (line 344).

OLD:
`````text
    } catch (error) {
      state.reviewFeedback = {slug, message: error.message + ' Refresh to check the saved state before retrying.', error: true};
    } finally {
`````

NEW:
`````text
    } catch (error) {
      state.reviewFeedback = {slug, message: presentation.sentences(error.message, 'Refresh to check the saved state before retrying.'), error: true};
    } finally {
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 989-992 at the base; the nearest definition above the change is `loadDetail` (line 977).

OLD:
`````text
      if (state.selected === slug && state.detailRevision === revision && !state.reviewBusy && !state.taskTypeBusy) {
        set('error', error.message + ' Keeping the last available values; retrying automatically.');
        $('error').hidden = false;
      }
`````

NEW:
`````text
      if (state.selected === slug && state.detailRevision === revision && !state.reviewBusy && !state.taskTypeBusy) {
        showError(error, 'Keeping the last available values; retrying automatically.');
      }
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1020-1022 at the base; the nearest definition above the change is `refresh` (line 995).

OLD:
`````text
      set('error', error.message + ' Check that dirtywork dashboard is still running. Retrying automatically.');
      $('error').hidden = false;
    } finally { state.busy = false; }
`````

NEW:
`````text
      showError(error, 'Retrying automatically.');
    } finally { state.busy = false; }
`````

## PAIR 6
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 7-8 at the base.

OLD:
`````text
// Run the actual renderer; task labels must remain text throughout rendering.
const source = fs.readFileSync(path.join(__dirname, '../dirtywork/dashboard_assets/app.js'), 'utf8');
`````

NEW:
`````text
// Run the actual renderer; task labels must remain text throughout rendering.
const presentation = require(path.join(__dirname, '../dirtywork/dashboard_assets/presentation.js'));
const source = fs.readFileSync(path.join(__dirname, '../dirtywork/dashboard_assets/app.js'), 'utf8');
`````

## PAIR 7
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 213-214 at the base; the nearest definition above the change is `taskTypeHarness` (line 195).

OLD:
`````text
    element: (tag, className, content) => new Element(tag, className, content),
    AbortSignal,
`````

NEW:
`````text
    element: (tag, className, content) => new Element(tag, className, content),
    presentation,
    AbortSignal,
`````

## PAIR 8
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 413-415 at the base; the nearest definition above the change is `taskTypeHarness` (line 195).

OLD:
`````text
});

test('a late task type response cannot replace the run selected while saving', async () => {
`````

NEW:
`````text
});

test('failed saves end the server message with a full stop before the advice', async () => {
  const refused = async () => ({ok: false, json: async () => ({error: 'Disk is full'})});
  const ui = taskTypeHarness(refused);
  await ui.performTaskType();
  assert.equal(ui.state.taskTypeFeedback.message, 'Disk is full. Refresh to check the saved type before retrying.');
});

test('a late task type response cannot replace the run selected while saving', async () => {
`````

## PAIR 9
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 379-381 at the base; the nearest definition above the change is `detailHarness` (line 369).

OLD:
`````text
    reviewBusy: false, taskTypeBusy: null};
  const context = {state,
    api: url => { requests.push(url); return pending; },
`````

NEW:
`````text
    reviewBusy: false, taskTypeBusy: null};
  const context = {state, presentation,
    api: url => { requests.push(url); return pending; },
`````

## PAIR 10
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 384-387 at the base; the nearest definition above the change is `detailHarness` (line 369).

OLD:
`````text
    set: (id, value) => { assert.equal(id, 'error'); error.textContent = value; }};
  vm.createContext(context);
  vm.runInContext(source.slice(start, end) + '\nthis.load = loadDetail;', context);
  return {state, error, rendered, requests, resolveRead, rejectRead, load: context.load};
`````

NEW:
`````text
    set: (id, value) => { assert.equal(id, 'error'); error.textContent = value; }};
  const messageStart = source.indexOf('  const lostContact');
  const messageEnd = source.indexOf('  function renderTaskType(run)', messageStart);
  assert.ok(messageStart !== -1 && messageEnd > messageStart, 'the actual error notice must exist');
  vm.createContext(context);
  vm.runInContext(source.slice(messageStart, messageEnd) + source.slice(start, end)
    + '\nthis.load = loadDetail;', context);
  return {state, error, rendered, requests, resolveRead, rejectRead, load: context.load};
`````

## PAIR 11
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 423-425 at the base; the nearest definition above the change is `detailHarness` (line 369).

OLD:
`````text
  assert.equal(ui.error.hidden, false);
  assert.match(ui.error.textContent, /Current detail failed/);
});
`````

NEW:
`````text
  assert.equal(ui.error.hidden, false);
  assert.equal(ui.error.textContent, 'Current detail failed. Keeping the last available values; retrying automatically.');
  assert.equal(ui.error.title, '');
});

test('lost contact while loading a run reads the same as at a refresh', async () => {
  const ui = detailHarness();
  const loading = ui.load();
  ui.rejectRead(Object.assign(new TypeError('Failed to fetch'), {lost: true}));
  await loading;
  assert.equal(ui.error.textContent, lostContact);
  assert.equal(ui.error.title, 'Failed to fetch');
});
`````

## PAIR 12
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 446-448 at the base; the nearest definition above the change is `detailHarness` (line 369).

OLD:
`````text
    assert.equal(ui.error.hidden, true);
  }
});
`````

NEW:
`````text
    assert.equal(ui.error.hidden, true);
  }
});

const lostContact = 'Lost contact with the dashboard. Start it again with: dirtywork dashboard. This page reconnects by itself.';

async function refreshAgainst(fetch) {
  const start = source.indexOf('  async function api(path)');
  const apiEnd = source.indexOf('  function renderTaskType(run)', start);
  const refreshStart = source.indexOf('  async function refresh()');
  const refreshEnd = source.indexOf('  refresh();\n  setInterval', refreshStart);
  assert.ok(start !== -1 && apiEnd > start && refreshEnd > refreshStart, 'the actual refresh must exist');
  const nodes = Object.fromEntries(['error', 'connection', 'connection-dot']
    .map(id => [id, new Element('div')]));
  nodes['connection-dot'].classList = {add: () => {}, remove: () => {}};
  nodes.error.title = 'An older browser error';
  const context = {state: {busy: false}, presentation, fetch, AbortSignal, clearTimeout,
    document: {hidden: false}, syncIndicatorTimer: undefined,
    $: id => { assert.ok(nodes[id], `unexpected refresh element: ${id}`); return nodes[id]; }};
  context.set = (id, value) => { context.$(id).textContent = value; };
  vm.createContext(context);
  vm.runInContext(source.slice(start, apiEnd) + source.slice(refreshStart, refreshEnd)
    + '\nthis.run = refresh;', context);
  await context.run();
  assert.equal(nodes.error.hidden, false);
  return nodes.error;
}

test('an unreachable dashboard gets one plain message with the browser error as hover text', async () => {
  // api() marks the error it sees, so every case needs an error of its own.
  const failures = [() => new TypeError('Failed to fetch'),
    () => new DOMException('signal timed out', 'TimeoutError')];
  for (const make of failures) {
    for (const fetchFailing of [failure => async () => { throw failure; },
      failure => async () => ({ok: true, json: async () => { throw failure; }})]) {
      const failure = make();
      const error = await refreshAgainst(fetchFailing(failure));
      assert.equal(error.textContent, lostContact);
      assert.equal(error.title, failure.message);
    }
  }
});

test('a dashboard that answers with an error is not reported as lost', async () => {
  const error = await refreshAgainst(async () => ({ok: false, status: 503,
    json: async () => ({error: 'Run records are temporarily unavailable; retry shortly.'})}));
  assert.equal(error.textContent, 'Run records are temporarily unavailable; retry shortly. Retrying automatically.');
  assert.equal(error.title, '');
});

test('an error answer without a readable message still names the status', async () => {
  for (const json of [async () => ({}), async () => { throw new SyntaxError('not JSON'); }]) {
    const error = await refreshAgainst(async () => ({ok: false, status: 502, json}));
    assert.equal(error.textContent, 'Run records request failed (502). Retrying automatically.');
    assert.equal(error.title, '');
  }
});

test('an unreadable answer is reported as such, not as lost contact', async () => {
  const error = await refreshAgainst(async () => ({ok: true,
    json: async () => { throw new SyntaxError('Unexpected token'); }}));
  assert.equal(error.textContent, 'Unexpected token. Retrying automatically.');
  assert.equal(error.title, '');
});
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_repository_controller.test.cjs` (expect `pass 51, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief D3: a refresh keeps selected text

~~~~~~~~text
Dashboard change 1, brief D3 (a refresh keeps selected text). Briefs D1 and D2 are already in this tree. A refresh writes an element only when its text changes, and rebuilds a list only when its data changes. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_presentation.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS or HTML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 127-129 at the base; the nearest definition above the change is `element` (line 122).

OLD:
`````text
  }
  function set(id, value) { $(id).textContent = value; }
  const explanations = {
`````

NEW:
`````text
  }
  // Writing unchanged text would drop the reader's text selection on every refresh.
  function set(id, value) {
    const node = $(id), text = String(value ?? '');
    if (node.textContent !== text) node.textContent = text;
  }
  // Rebuilt rows drop the selection too, so a list is rebuilt only when its data changes.
  function changed(node, data) {
    const signature = JSON.stringify(data);
    if (node.dataset.signature === signature) return false;
    node.dataset.signature = signature;
    return true;
  }
  function replaceRows(id, items, row) {
    const list = $(id);
    if (changed(list, items)) list.replaceChildren(...items.map(row));
  }
  const explanations = {
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 457-458 at the base; the nearest definition above the change is `applyRepositoryScope` (line 423).

OLD:
`````text
    if ($('connection').textContent !== connection) set('connection', connection);
  }
`````

NEW:
`````text
    set('connection', connection);
  }
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 687-689 at the base; the nearest definition above the change is `renderTimeline` (line 597).

OLD:
`````text
      const selectedLabel = timelineNodes.get(timelineSelection).getAttribute('aria-label');
      if ($('timeline-selection').textContent !== selectedLabel) set('timeline-selection', selectedLabel);
    } else if (!wanted.size && $('timeline-selection').textContent !== 'No timestamped events to select.') {
`````

NEW:
`````text
      const selectedLabel = timelineNodes.get(timelineSelection).getAttribute('aria-label');
      set('timeline-selection', selectedLabel);
    } else if (!wanted.size && $('timeline-selection').textContent !== 'No timestamped events to select.') {
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 762-764 at the base; the nearest definition above the change is `fetchChanges` (line 759).

OLD:
`````text
      if (state.selected !== slug || state.detailRevision !== revision) return;
      if ($('files-status').textContent !== data.message) set('files-status', data.message);
      $('files-status').title = data.captured_at ? `Captured ${new Date(data.captured_at).toLocaleString()}` : '';
`````

NEW:
`````text
      if (state.selected !== slug || state.detailRevision !== revision) return;
      set('files-status', data.message);
      $('files-status').title = data.captured_at ? `Captured ${new Date(data.captured_at).toLocaleString()}` : '';
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 861-864 at the base; the nearest definition above the change is `renderOffloading` (line 859).

OLD:
`````text
    const output = $('offload-fit-types');
    const signature = JSON.stringify(data);
    if (output.dataset.signature === signature) return;
    output.dataset.signature = signature;
`````

NEW:
`````text
    const output = $('offload-fit-types');
    if (!changed(output, data)) return;
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 966-968 at the base; the nearest definition above the change is `renderOutcomes` (line 949).

OLD:
`````text
    set('median-review-note', `${number(summary.review_samples)} accept/reject runs with review time`);
    $('funnel').replaceChildren(...[['Recorded', summary.total], ['Completed', summary.completed], ['Reviewed', summary.reviewed], ['Accepted', summary.accepted]].map(([name, value]) => {
      const row = element('div', 'funnel-row');
`````

NEW:
`````text
    set('median-review-note', `${number(summary.review_samples)} accept/reject runs with review time`);
    replaceRows('funnel', [['Recorded', summary.total], ['Completed', summary.completed], ['Reviewed', summary.reviewed], ['Accepted', summary.accepted]], ([name, value]) => {
      const row = element('div', 'funnel-row');
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 974-978 at the base; the nearest definition above the change is `renderOutcomes` (line 949).

OLD:
`````text
      return row;
    }));
    set('outcome-note', `${number(summary.awaiting_review)} ended runs without a verdict · ${number(summary.cleanup)} cleanup verdicts · ${number(summary.rejected)} rejected. Reviewed runs can include failed worker runs.`);
    $('models').replaceChildren(...state.snapshot.models.map(model => {
      const row = element('tr');
`````

NEW:
`````text
      return row;
    });
    set('outcome-note', `${number(summary.awaiting_review)} ended runs without a verdict · ${number(summary.cleanup)} cleanup verdicts · ${number(summary.rejected)} rejected. Reviewed runs can include failed worker runs.`);
    replaceRows('models', state.snapshot.models, model => {
      const row = element('tr');
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 985-987 at the base; the nearest definition above the change is `renderOutcomes` (line 949).

OLD:
`````text
      return row;
    }));
  }
`````

NEW:
`````text
      return row;
    });
  }
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 1022-1023 at the base; the nearest definition above the change is `refresh` (line 1005).

OLD:
`````text
      $('warnings-list').replaceChildren(...snapshot.warnings.map(warning => element('li', '', warning)));
      await loadDetail();
`````

NEW:
`````text
      replaceRows('warnings-list', snapshot.warnings, warning => element('li', '', warning));
      await loadDetail();
`````

## PAIR 10
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 33-34 at the base; the nearest definition above the change is `harness` (line 30).

OLD:
`````text
  const end = source.indexOf('  function renderOutcomes(', start);
  assert.ok(end > start, 'the offloading renderer must precede outcomes');
`````

NEW:
`````text
  const end = source.indexOf('  function renderOutcomes(', start);
  const changedStart = source.indexOf('  function changed(node, data)');
  const changedEnd = source.indexOf('  const explanations =', changedStart);
  assert.ok(end > start, 'the offloading renderer must precede outcomes');
`````

## PAIR 11
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 48-50 at the base; the nearest definition above the change is `harness` (line 30).

OLD:
`````text
  vm.createContext(context);
  vm.runInContext(source.slice(start, end) + '\nthis.render = renderOffloading;', context);
  return {nodes, state: context.state, render: context.render};
`````

NEW:
`````text
  vm.createContext(context);
  vm.runInContext(source.slice(changedStart, changedEnd) + source.slice(start, end)
    + '\nthis.render = renderOffloading;', context);
  return {nodes, state: context.state, render: context.render};
`````

## PAIR 12
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 540-541 at the base; the nearest definition above the change is `taskTypeHarness` (line 196).

OLD:
`````text
  assert.equal(ui.rendered.length, 0);
});
`````

NEW:
`````text
  assert.equal(ui.rendered.length, 0);
});

test('the outcome lists are rebuilt only when their data changes', () => {
  const nodes = {};
  const $ = id => nodes[id] ||= new Element('div');
  const slice = (from, to) => {
    const start = source.indexOf(from), end = source.indexOf(to, start);
    assert.ok(start !== -1 && end > start, `the real region from ${from.trim()} must exist`);
    return source.slice(start, end);
  };
  const context = {$, element: (tag, className, content) => new Element(tag, className, content),
    set: (id, value) => { $(id).textContent = value; }, number: String, compactNumber: String, duration: String,
    renderOffloading: () => {}, state: {snapshot: {summary: {total: 2, completed: 1, reviewed: 1, accepted: 1},
      models: [{model: 'Local', total: 2}]}}};
  vm.createContext(context);
  vm.runInContext(slice('  function changed(node, data)', '  const explanations =')
    + slice('  function renderOutcomes()', '  async function loadDetail()') + '\nthis.render = renderOutcomes;', context);
  context.render();
  const rows = () => [nodes.funnel.children[0], nodes.models.children[0]];
  const first = rows();
  context.state.snapshot = JSON.parse(JSON.stringify(context.state.snapshot));
  context.render();
  assert.equal(rows()[0], first[0]);
  assert.equal(rows()[1], first[1]);
  context.state.snapshot.summary.total = 3;
  context.state.snapshot.models[0].total = 3;
  context.render();
  assert.notEqual(rows()[0], first[0]);
  assert.notEqual(rows()[1], first[1]);
});
`````

## PAIR 13
FILE: tests/dashboard_presentation.test.cjs
KIND: edit_file
old is lines 114-115 at the base; the nearest definition above the change is `presentation` (line 9).

OLD:
`````text
  assert.equal(sentences('', undefined, null, '  ', 'Retrying'), 'Retrying.');
});
`````

NEW:
`````text
  assert.equal(sentences('', undefined, null, '  ', 'Retrying'), 'Retrying.');
});

test('a refresh writes an element only when its text changes', () => {
  const source = fs.readFileSync(path.join(path.dirname(helperPath), 'app.js'), 'utf8');
  const start = source.indexOf('  function set(id, value)');
  const end = source.indexOf('  const explanations =', start);
  assert.ok(start !== -1 && end > start, 'the real text writer must exist');
  let text = '', writes = 0;
  const node = {get textContent() { return text; },
    set textContent(value) { text = String(value ?? ''); writes++; }};
  const context = {$: () => node};
  vm.createContext(context);
  vm.runInContext(source.slice(start, end) + '\nthis.set = set;', context);
  context.set('id', null);
  context.set('id', undefined);
  assert.equal(writes, 0);
  context.set('id', 'Ready');
  context.set('id', 'Ready');
  assert.equal(writes, 1);
  context.set('id', 7);
  context.set('id', 7);
  assert.equal(writes, 2);
  context.set('id', null);
  assert.equal(writes, 3);
  assert.equal(text, '');
});
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_presentation.test.cjs` (expect `pass 38, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief D4: a refresh or a reload keeps review notes

~~~~~~~~text
Dashboard change 1, brief D4 (a refresh keeps review notes). Briefs D1 to D3 are already in this tree. An unsaved review note is copied to the browser's session storage, per run, until the decision is saved; a restored note opens its section. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/index.html`, `tests/dashboard_offloading.test.cjs`, `tests/dashboard_selection.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS or HTML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 328-329 at the base; the nearest definition above the change is `performTaskType` (line 298).

OLD:
`````text
  $('task-type').addEventListener('change', performTaskType);
  function renderReviewControls(run) {
`````

NEW:
`````text
  $('task-type').addEventListener('change', performTaskType);
  // Unsaved review notes: memory first, copied to session storage so a reload keeps them.
  const noteKey = slug => 'dirtywork.note.' + slug;
  function noteDraft(slug) {
    if (state.reviewNotes.has(slug)) return state.reviewNotes.get(slug);
    try { return sessionStorage.getItem(noteKey(slug)) || ''; } catch { return ''; }
  }
  function keepNoteDraft(slug, text) {
    state.reviewNotes.set(slug, text);
    try {
      if (text) sessionStorage.setItem(noteKey(slug), text);
      else sessionStorage.removeItem(noteKey(slug));
    } catch { /* Blocked or full storage leaves the copy in memory. */ }
  }
  function renderReviewControls(run) {
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 354-360 at the base; the nearest definition above the change is `renderReviewControls` (line 329).

OLD:
`````text
    if (settled) {
      $('review-note').value = run.note || '';
      $('review-note').dataset.slug = run.slug;
    } else if ($('review-note').dataset.slug !== run.slug) {
      $('review-note').value = state.reviewNotes.get(run.slug) || '';
      $('review-note').dataset.slug = run.slug;
    }
`````

NEW:
`````text
    if (settled) {
      // The saved note replaces the draft, also when the browser saw the save fail.
      keepNoteDraft(run.slug, '');
      $('review-note').value = run.note || '';
      $('review-note').dataset.slug = run.slug;
    } else if ($('review-note').dataset.slug !== run.slug) {
      $('review-note').value = noteDraft(run.slug);
      $('review-note').dataset.slug = run.slug;
      // A restored note is sent with the decision, so it must be in sight.
      if ($('review-note').value) $('review-note-details').open = true;
    }
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 367-369 at the base; the nearest definition above the change is `renderReviewControls` (line 329).

OLD:
`````text
  $('review-note').addEventListener('input', () => {
    if (state.selected) state.reviewNotes.set(state.selected, $('review-note').value);
  });
`````

NEW:
`````text
  $('review-note').addEventListener('input', () => {
    if (state.selected) keepNoteDraft(state.selected, $('review-note').value);
  });
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 374-375 at the base; the nearest definition above the change is `performReview` (line 370).

OLD:
`````text
    if (!token) return;
    state.reviewBusy = true;
`````

NEW:
`````text
    if (!token) return;
    const note = noteDraft(slug);
    state.reviewBusy = true;
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 382-384 at the base; the nearest definition above the change is `performReview` (line 370).

OLD:
`````text
        method: 'POST', headers: {'Content-Type': 'application/json', 'X-Dirtywork-CSRF': token},
        body: JSON.stringify({action, note: state.reviewNotes.get(slug) || ''}),
        signal: AbortSignal.timeout(15000),
`````

NEW:
`````text
        method: 'POST', headers: {'Content-Type': 'application/json', 'X-Dirtywork-CSRF': token},
        body: JSON.stringify({action, note}),
        signal: AbortSignal.timeout(15000),
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 387-388 at the base; the nearest definition above the change is `performReview` (line 370).

OLD:
`````text
      if (!response.ok) throw new Error(payload.error || 'Could not save the review.');
      state.reviewFeedback = {slug, message: action === 'start' ? 'Review started. The timer is running.' : `${action === 'accept' ? 'Accepted' : 'Rejected'}. Decision and review time saved.`, error: false};
`````

NEW:
`````text
      if (!response.ok) throw new Error(payload.error || 'Could not save the review.');
      if (action !== 'start') keepNoteDraft(slug, '');
      state.reviewFeedback = {slug, message: action === 'start' ? 'Review started. The timer is running.' : `${action === 'accept' ? 'Accepted' : 'Rejected'}. Decision and review time saved.`, error: false};
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is line 431 at the base; the nearest definition above the change is `renderRepositoryScope` (line 401).

OLD:
`````text
    if ($('repository-context').textContent !== description) set('repository-context', description);
`````

NEW:
`````text
    set('repository-context', description);
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file
old is lines 84-86 at the base.

OLD:
`````text
              <div class="review-buttons"><button id="start-review" type="button" disabled>Start Review</button><button id="accept-review" type="button" disabled>Accept</button><button id="reject-review" type="button" disabled>Reject</button></div>
              <details class="review-note-details"><summary>Add a review note (optional)</summary><label for="review-note" class="review-note-label">What did you check or find?</label><textarea id="review-note" rows="2" maxlength="2000" placeholder="Record your findings…"></textarea></details>
              <p class="secondary review-hint">Start the timer before inspecting the files and checks below. Accept or Reject saves the review outcome, elapsed review time and optional note. You or your AI agent handle merging, retrying and cleanup separately.</p>
`````

NEW:
`````text
              <div class="review-buttons"><button id="start-review" type="button" disabled>Start Review</button><button id="accept-review" type="button" disabled>Accept</button><button id="reject-review" type="button" disabled>Reject</button></div>
              <details id="review-note-details" class="review-note-details"><summary>Add a review note (optional)</summary><label for="review-note" class="review-note-label">What did you check or find?</label><textarea id="review-note" rows="2" maxlength="2000" placeholder="Record your findings…"></textarea></details>
              <p class="secondary review-hint">Start the timer before inspecting the files and checks below. Accept or Reject saves the review outcome, elapsed review time and optional note. You or your AI agent handle merging, retrying and cleanup separately.</p>
`````

## PAIR 9
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 199-200 at the base; the nearest definition above the change is `taskTypeHarness` (line 199).

OLD:
`````text
function taskTypeHarness(fetchResult, detailResult) {
  const start = source.indexOf('  function renderTaskType(run)');
`````

NEW:
`````text
function sessionStore(entries = new Map()) {
  return {entries, getItem: key => entries.get(key) ?? null,
    setItem: (key, value) => { entries.set(key, String(value)); },
    removeItem: key => { entries.delete(key); }};
}

function taskTypeHarness(fetchResult, detailResult, sessionStorage = sessionStore()) {
  const start = source.indexOf('  function renderTaskType(run)');
`````

## PAIR 10
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 205-207 at the base; the nearest definition above the change is `taskTypeHarness` (line 199).

OLD:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title', 'review-summary-note',
    'start-review', 'accept-review', 'reject-review', 'review-note', 'review-controls-state', 'review-feedback', 'repository']
    .map(id => [id, new Element(id === 'task-type' ? 'select' : 'div')]));
`````

NEW:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title', 'review-summary-note',
    'start-review', 'accept-review', 'reject-review', 'review-note', 'review-note-details', 'review-controls-state',
    'review-feedback', 'repository']
    .map(id => [id, new Element(id === 'task-type' ? 'select' : 'div')]));
`````

## PAIR 11
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 218-220 at the base; the nearest definition above the change is `taskTypeHarness` (line 199).

OLD:
`````text
    presentation,
    AbortSignal,
    fetch: async (url, options) => { calls.push({url, options}); return fetchResult(url, options); },
`````

NEW:
`````text
    presentation,
    AbortSignal, sessionStorage,
    fetch: async (url, options) => { calls.push({url, options}); return fetchResult(url, options); },
`````

## PAIR 12
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 544-546 at the base; the nearest definition above the change is `taskTypeHarness` (line 199).

OLD:
`````text
});

test('the outcome lists are rebuilt only when their data changes', () => {
`````

NEW:
`````text
});

const draftKey = 'dirtywork.note.run with spaces';
const reviewable = ui => Object.assign(ui.state.detail,
  {verdict: null, review_eligible: true, review_in_progress: true});
function typeNote(ui, text) {
  ui.nodes['review-note'].value = text;
  ui.nodes['review-note'].listeners.input();
}

test('a review note survives a reload and belongs to its run only', () => {
  const store = sessionStore();
  const before = taskTypeHarness(undefined, undefined, store);
  before.renderReviewControls(reviewable(before));
  typeNote(before, 'Checked the rounding');
  assert.equal(store.entries.get(draftKey), 'Checked the rounding');
  const after = taskTypeHarness(undefined, undefined, store);
  after.renderReviewControls({...reviewable(after), slug: 'another-run'});
  assert.equal(after.nodes['review-note'].value, '');
  after.renderReviewControls(reviewable(after));
  assert.equal(after.nodes['review-note'].value, 'Checked the rounding');
  typeNote(after, '');
  assert.equal(store.entries.has(draftKey), false);
});

test('a note restored after a reload is sent with the decision', async () => {
  const store = sessionStore(new Map([[draftKey, 'Typed before the reload']]));
  const ui = taskTypeHarness(async () => ({ok: false, json: async () => ({})}), undefined, store);
  reviewable(ui);
  await ui.performReview('accept');
  assert.equal(JSON.parse(ui.calls[0].options.body).note, 'Typed before the reload');
});

test('a saved decision drops the draft, while starting a review keeps it', async () => {
  for (const [action, kept] of [['start', true], ['accept', false], ['reject', false]]) {
    const store = sessionStore();
    const ui = taskTypeHarness(async () => ({ok: true, json: async () => ({run: ui.state.detail})}), undefined, store);
    ui.renderReviewControls(reviewable(ui));
    typeNote(ui, 'My findings');
    await ui.performReview(action);
    assert.equal(store.entries.has(draftKey), kept, action);
  }
});

test('a decision that was saved despite a failed request replaces and drops the draft', () => {
  const store = sessionStore();
  const ui = taskTypeHarness(undefined, undefined, store);
  ui.renderReviewControls(reviewable(ui));
  typeNote(ui, 'My findings');
  assert.equal(store.entries.get(draftKey), 'My findings');
  ui.renderReviewControls({...ui.state.detail, verdict: 'accept', note: 'Saved findings'});
  assert.equal(ui.nodes['review-note'].value, 'Saved findings');
  assert.equal(store.entries.has(draftKey), false);
});

test('review notes still work when browser storage throws', () => {
  const fail = () => { throw new Error('storage is blocked'); };
  const ui = taskTypeHarness(undefined, undefined, {getItem: fail, setItem: fail, removeItem: fail});
  const run = reviewable(ui);
  ui.renderReviewControls(run);
  typeNote(ui, 'Kept in memory');
  ui.renderReviewControls({...run, slug: 'another-run'});
  assert.equal(ui.nodes['review-note'].value, '');
  ui.renderReviewControls(run);
  assert.equal(ui.nodes['review-note'].value, 'Kept in memory');
});

test('a restored note opens its section, so it is not sent unseen', () => {
  const store = sessionStore(new Map([[draftKey, 'Typed before the reload']]));
  const ui = taskTypeHarness(undefined, undefined, store);
  const run = reviewable(ui);
  ui.renderReviewControls({...run, slug: 'another-run'});
  assert.ok(!ui.nodes['review-note-details'].open);
  ui.renderReviewControls(run);
  assert.equal(ui.nodes['review-note-details'].open, true);
});

test('the outcome lists are rebuilt only when their data changes', () => {
`````

## PAIR 13
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 243-245 at the base; the nearest definition above the change is `jumpValues` (line 115).

OLD:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title',
    'review-summary-note', 'review-history', 'review-events']) {
    assert.equal((html.match(new RegExp(`\\bid="${id}"`, 'g')) || []).length, 1,
`````

NEW:
`````text
    'review-panel', 'review-form', 'review-summary', 'review-summary-title',
    'review-summary-note', 'review-note-details', 'review-history', 'review-events']) {
    assert.equal((html.match(new RegExp(`\\bid="${id}"`, 'g')) || []).length, 1,
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_offloading.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 44, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief D5: what a failed save says

~~~~~~~~text
Dashboard change 1, brief D5 (what a failed save says). Briefs D1 to D4 are already in this tree. After a failed save the page says the decision is not confirmed, speaks of the note only when one was typed, and stops saying so once the run shows a verdict. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `tests/dashboard_offloading.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS or HTML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 379-382 at the base; the nearest definition above the change is `renderReviewControls` (line 342).

OLD:
`````text
    const feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
    const message = feedback?.message || '';
    if ($('review-feedback').textContent !== message) set('review-feedback', message);
    $('review-feedback').classList.toggle('review-error', Boolean(feedback?.error));
`````

NEW:
`````text
    let feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
    if (settled && feedback?.error) {
      // "Not confirmed" is out of date: either this decision was saved, or another one stands.
      // An empty note leaves a note recorded earlier in place.
      const saved = run.verdict === feedback.action && (!feedback.note || run.note === feedback.note);
      feedback = saved ? null : {message: 'This run already has a verdict.', error: true};
    }
    set('review-feedback', feedback?.message);
    $('review-feedback').classList.toggle('review-error', Boolean(feedback?.error));
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 409-411 at the base; the nearest definition above the change is `performReview` (line 387).

OLD:
`````text
    } catch (error) {
      state.reviewFeedback = {slug, message: presentation.sentences(error.message, 'Refresh to check the saved state before retrying.'), error: true};
    } finally {
`````

NEW:
`````text
    } catch (error) {
      state.reviewFeedback = {slug, action, note, message: presentation.sentences(error.message, 'Not confirmed.',
        note && 'Your note is still here.', 'The page checks again by itself; look at the status before you try again.'), error: true};
    } finally {
`````

## PAIR 3
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 604-606 at the base; the nearest definition above the change is `typeNote` (line 556).

OLD:
`````text
});

test('review notes still work when browser storage throws', () => {
`````

NEW:
`````text
});

test('a failed save keeps the note and says it is not confirmed', async () => {
  const store = sessionStore();
  const ui = taskTypeHarness(async () => { throw new Error('signal timed out'); }, undefined, store);
  ui.renderReviewControls(reviewable(ui));
  typeNote(ui, 'My findings');
  await ui.performReview('reject');
  assert.equal(store.entries.get(draftKey), 'My findings');
  assert.equal(ui.nodes['review-note'].value, 'My findings');
  assert.equal(ui.nodes['review-feedback'].textContent, 'signal timed out. Not confirmed. Your note is still here. '
    + 'The page checks again by itself; look at the status before you try again.');
});

test('a failed save without a note does not speak of one', async () => {
  const ui = taskTypeHarness(async () => { throw new Error('signal timed out'); });
  ui.renderReviewControls(reviewable(ui));
  await ui.performReview('accept');
  assert.equal(ui.nodes['review-feedback'].textContent, 'signal timed out. Not confirmed. '
    + 'The page checks again by itself; look at the status before you try again.');
});

test('review notes still work when browser storage throws', () => {
`````

## PAIR 4
FILE: tests/dashboard_offloading.test.cjs
KIND: edit_file
old is lines 625-626 at the base; the nearest definition above the change is `typeNote` (line 556).

OLD:
`````text
  assert.equal(ui.nodes['review-note-details'].open, true);
});
`````

NEW:
`````text
  assert.equal(ui.nodes['review-note-details'].open, true);
});

test('a failed save stops saying so once the run shows a verdict', async () => {
  const elsewhere = 'This run already has a verdict.';
  for (const [action, typed, saved, expected] of [
    ['accept', 'My findings', {verdict: 'accept', note: 'My findings'}, ''],
    ['reject', '', {verdict: 'reject', note: 'Recorded earlier'}, ''],
    ['accept', 'My findings', {verdict: 'reject', note: 'Other window'}, elsewhere],
    ['accept', 'My findings', {verdict: 'accept', note: 'Other window'}, elsewhere],
    ['start', 'My findings', {verdict: 'cleanup'}, elsewhere],
  ]) {
    const ui = taskTypeHarness(async () => { throw new Error('signal timed out'); });
    ui.renderReviewControls(reviewable(ui));
    typeNote(ui, typed);
    await ui.performReview(action);
    ui.renderReviewControls({...ui.state.detail, ...saved});
    const context = JSON.stringify([action, typed, saved]);
    assert.equal(ui.nodes['review-feedback'].textContent, expected, context);
    assert.equal(/\breview-error\b/.test(ui.nodes['review-feedback'].className), Boolean(expected), context);
  }
});
`````

## VERIFY
1. Touched test files: `node --test tests/dashboard_offloading.test.cjs` (expect `pass 38, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief D6: one colour per job in the hidden theme

~~~~~~~~text
Dashboard change 1, brief D6 (one colour per job in the hidden theme). Briefs D1 to D5 are already in this tree. Failed and rejected values are marked from the run's data, the hidden theme gets one colour per job through rules scoped to it, the keyboard highlight on file rows is drawn inside the row, and one label gets the label size. The tests change with it.

Touch ONLY these files: `dirtywork/dashboard_assets/app.js`, `dirtywork/dashboard_assets/style.css`, `tests/dashboard_activity.test.cjs`, `tests/dashboard_repository_controller.test.cjs`, `tests/dashboard_selection.test.cjs`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_assets/app.js`, not `/work/dirtywork/dashboard_assets/app.js`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS or HTML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the one-character ellipsis; copy each as that same character, never as three dots or an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 142-143 at the base; the nearest definition above the change is `replaceRows` (line 140).

OLD:
`````text
    if (changed(list, items)) list.replaceChildren(...items.map(row));
  }
`````

NEW:
`````text
    if (changed(list, items)) list.replaceChildren(...items.map(row));
  }
  // Failures are marked from run data, never from the words shown.
  function setTone(id, bad) {
    if (bad) $(id).dataset.tone = 'bad';
    else delete $(id).dataset.tone;
  }
`````

## PAIR 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 489-490 at the base; the nearest definition above the change is `applyRepositoryScope` (line 463).

OLD:
`````text
      for (const [id, text] of [['worker-time', '—'], ['turns', '— / —'], ['verdict', '—'], ['worker-time-note', state.selected ? 'Loading selected run' : 'No run selected'], ['verdict-note', 'No verdict recorded']]) set(id, text);
      set('run-task', 'Loading selected run…');
`````

NEW:
`````text
      for (const [id, text] of [['worker-time', '—'], ['turns', '— / —'], ['verdict', '—'], ['worker-time-note', state.selected ? 'Loading selected run' : 'No run selected'], ['verdict-note', 'No verdict recorded']]) set(id, text);
      setTone('verdict', false);
      set('run-task', 'Loading selected run…');
`````

## PAIR 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 524-525 at the base; the nearest definition above the change is `selectRun` (line 513).

OLD:
`````text
    for (const [id, text] of [['worker-time', '—'], ['turns', '— / —'], ['verdict', '—'], ['worker-time-note', 'Loading selected run'], ['verdict-note', 'No verdict recorded']]) set(id, text);
    set('run-task', 'Loading selected run…');
`````

NEW:
`````text
    for (const [id, text] of [['worker-time', '—'], ['turns', '— / —'], ['verdict', '—'], ['worker-time-note', 'Loading selected run'], ['verdict-note', 'No verdict recorded']]) set(id, text);
    setTone('verdict', false);
    set('run-task', 'Loading selected run…');
`````

## PAIR 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
old is lines 848-849 at the base; the nearest definition above the change is `renderDetail` (line 827).

OLD:
`````text
    set('run-status', label(run));
    $('run-status').classList.toggle('warning', run.verdict === 'reject' || ['inactive', 'unconfirmed', 'unknown'].includes(run.activity_state) || !['running', 'completed'].includes(run.status));
`````

NEW:
`````text
    set('run-status', label(run));
    setTone('verdict', run.verdict === 'reject');
    setTone('verification', run.verify?.passed === false);
    // While the run is going, a failed check round is not yet its final check.
    setTone('run-status', run.verdict === 'reject' ||
      (!run.verdict && run.status !== 'running' && run.verify?.passed === false));
    $('run-status').classList.toggle('warning', run.verdict === 'reject' || ['inactive', 'unconfirmed', 'unknown'].includes(run.activity_state) || !['running', 'completed'].includes(run.status));
`````

## PAIR 5
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is line 37 at the base. That line is very long: OLD and NEW are only a PIECE from the middle of it. Pass exactly this piece as old_string, with no line break before or after it, and leave the rest of the line alone.

OLD:
`````text
.file-diff summary::before{content:'▸';color:var(--muted)}
`````

NEW:
`````text
.file-diff summary:focus-visible{outline-offset:-3px;border-radius:7px}.file-diff summary::before{content:'▸';color:var(--muted)}
`````

## PAIR 6
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 40-42 at the base.

OLD:
`````text
/* WOPR: hidden phosphor-terminal cinema theme. No flicker. */
:root[data-theme=wopr]{color-scheme:dark;--canvas:#020805;--surface:#07130d;--inset:#030b07;--ink:#b2ffc3;--muted:#70b893;--line:#24593c;--accent:#65ff8c;--accent-soft:#11331d;--warning:#ffd06b;--danger:#ff72b6;--radius:2px;--sans:ui-monospace,SFMono-Regular,Consolas,monospace}
:root[data-theme=wopr] body::after{content:'';position:fixed;inset:0;pointer-events:none;z-index:99;background:repeating-linear-gradient(transparent 0px,transparent 3px,#00000020 3px,#00000020 4px);box-shadow:inset 0 0 120px #0009}
`````

NEW:
`````text
/* WOPR: hidden phosphor-terminal cinema theme. No flicker. */
:root[data-theme=wopr]{color-scheme:dark;--canvas:#020805;--surface:#07130d;--inset:#030b07;--ink:#b2ffc3;--muted:#79a891;--line:#24593c;--accent:#65ff8c;--accent-soft:#11331d;--warning:#ff9a4d;--label:#ffd06b;--danger:#ff72b6;--radius:2px;--sans:ui-monospace,SFMono-Regular,Consolas,monospace}
:root[data-theme=wopr] body::after{content:'';position:fixed;inset:0;pointer-events:none;z-index:99;background:repeating-linear-gradient(transparent 0px,transparent 3px,#00000020 3px,#00000020 4px);box-shadow:inset 0 0 120px #0009}
`````

## PAIR 7
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 43-45 at the base.

OLD:
`````text
:root[data-theme=wopr] .app-header{border-bottom:1px solid var(--accent);box-shadow:0 2px 22px #45ff7318}
:root[data-theme=wopr] h1,:root[data-theme=wopr] .brand,:root[data-theme=wopr] .metric strong,:root[data-theme=wopr] .offload-main strong{text-shadow:0 0 13px #65ff8c50}
:root[data-theme=wopr] h1{text-transform:uppercase;letter-spacing:2px}
`````

NEW:
`````text
:root[data-theme=wopr] .app-header{border-bottom:1px solid var(--accent);box-shadow:0 2px 22px #45ff7318}
:root[data-theme=wopr] h1,:root[data-theme=wopr] .brand{text-shadow:0 0 13px #65ff8c50}
:root[data-theme=wopr] h1{text-transform:uppercase;letter-spacing:2px}
`````

## PAIR 8
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 47-49 at the base.

OLD:
`````text
:root[data-theme=wopr] button,:root[data-theme=wopr] select,:root[data-theme=wopr] textarea,:root[data-theme=wopr] .brand-mark{border-radius:2px}
:root[data-theme=wopr] .eyebrow{letter-spacing:2px}:root[data-theme=wopr] .wordmark-caption{color:var(--warning)}
#secret-theme-status{position:fixed;inset:0;z-index:110;display:grid;place-items:center;padding:24px;background:#000b;backdrop-filter:blur(5px);pointer-events:none;animation:access-overlay 3s both}
`````

NEW:
`````text
:root[data-theme=wopr] button,:root[data-theme=wopr] select,:root[data-theme=wopr] textarea,:root[data-theme=wopr] .brand-mark{border-radius:2px}
:root[data-theme=wopr] .eyebrow{letter-spacing:2px}
#secret-theme-status{position:fixed;inset:0;z-index:110;display:grid;place-items:center;padding:24px;background:#000b;backdrop-filter:blur(5px);pointer-events:none;animation:access-overlay 3s both}
`````

## PAIR 9
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 61-63 at the base.

OLD:
`````text
:root[data-theme=wopr] h2{font-size:27px;line-height:1.15;letter-spacing:.3px}:root[data-theme=wopr] h3{font-size:24px;letter-spacing:.5px}
:root[data-theme=wopr] .offload-grid h2.eyebrow{font-family:var(--mono)}
:root[data-theme=wopr] .brand{font-size:32px;letter-spacing:0}
`````

NEW:
`````text
:root[data-theme=wopr] h2{font-size:27px;line-height:1.15;letter-spacing:.3px}:root[data-theme=wopr] h3{font-size:24px;letter-spacing:.5px}
:root[data-theme=wopr] .offload-grid h2.eyebrow{font-family:var(--mono);font-size:10px;line-height:1.5}
:root[data-theme=wopr] .brand{font-size:32px;letter-spacing:0}
`````

## PAIR 10
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file
old is lines 109-112 at the base.

OLD:
`````text
.fit-method{margin-top:16px}.fit-method p{margin-top:10px;max-width:850px}
:root[data-theme=wopr] .scope-badge{border-radius:2px;color:var(--neon-cyan)}:root[data-theme=wopr] .review-event[aria-pressed=true]{border-color:var(--neon-magenta)}:root[data-theme=wopr] .review-actionable{border-radius:2px;border-top-color:var(--neon-cyan)}:root[data-theme=wopr] .review-history h4{font:22px VT323,var(--mono);color:var(--neon-magenta)}
:root[data-theme=wopr] .repository-scope{border-radius:2px;border-left-color:var(--neon-cyan)}:root[data-theme=wopr] .repository-control label,:root[data-theme=wopr] .run-location dt{color:var(--neon-cyan)}:root[data-theme=wopr] .repository-control select:focus-visible{outline-color:var(--neon-cyan)}
@media(max-width:1100px){.recent-panel,.run-detail{grid-column:1;grid-row:auto}.recent-panel .run-list,.recent-panel #more-runs{display:none}.run-jump-control{display:block}.recent-panel{padding:16px 20px}.recent-panel .section-head{margin-bottom:10px}.run-filters{margin-bottom:12px}}
`````

NEW:
`````text
.fit-method{margin-top:16px}.fit-method p{margin-top:10px;max-width:850px}
:root[data-theme=wopr] .scope-badge{border-radius:2px;color:var(--neon-cyan)}:root[data-theme=wopr] .review-event[aria-pressed=true]{border-color:var(--neon-magenta)}:root[data-theme=wopr] .review-actionable{border-radius:2px;border-top-color:var(--neon-cyan)}:root[data-theme=wopr] .review-history h4{font:22px VT323,var(--mono)}
:root[data-theme=wopr] .repository-scope{border-radius:2px;border-left-color:var(--neon-cyan)}:root[data-theme=wopr] .repository-control select:focus-visible{outline-color:var(--neon-cyan)}
/* The hidden theme, one colour per job: cyan titles, amber labels, green values, dim green help, orange warnings, pink failures. */
:root[data-theme=wopr] :is(h3,.review-history h4,.empty-state h2){color:var(--neon-cyan);text-shadow:0 0 12px #33efff38}
:root[data-theme=wopr] #run-task{color:#e3ffea}
:root[data-theme=wopr] :is(.eyebrow,.preferences label,.repository-control label,.run-location dt,.run-search-label,.task-type-control label,.review-note-label,th,.timeline-lane-label){color:var(--label)}
:root[data-theme=wopr] #run-slug,:root[data-theme=wopr] ::placeholder{color:var(--muted)}
:root[data-theme=wopr] :is(.metric,.evidence-strip,.offload-grid) strong{color:var(--accent);text-shadow:0 0 13px #65ff8c55}
:root[data-theme=wopr] :is(#verdict,#verification)[data-tone=bad]{color:var(--danger);text-shadow:0 0 13px #ff72b655}
:root[data-theme=wopr] #run-status[data-tone=bad]{color:var(--danger);background:#ff72b612;border-color:#ff72b640}
@media(max-width:1100px){.recent-panel,.run-detail{grid-column:1;grid-row:auto}.recent-panel .run-list,.recent-panel #more-runs{display:none}.run-jump-control{display:block}.recent-panel{padding:16px 20px}.recent-panel .section-head{margin-bottom:10px}.run-filters{margin-bottom:12px}}
`````

## PAIR 11
FILE: tests/dashboard_activity.test.cjs
KIND: edit_file
old is lines 82-83 at the base; the nearest definition above the change is `preview` (line 35).

OLD:
`````text
  assert.match(code.children[0].textContent, /metadata or binary/);
});
`````

NEW:
`````text
  assert.match(code.children[0].textContent, /metadata or binary/);
});

function detailRenderer() {
  const start = source.indexOf('  function renderDetail(run)');
  const end = source.indexOf('  function renderOffloading()', start);
  assert.ok(start !== -1 && end > start, 'the real detail renderer must exist');
  const toneStart = source.indexOf('  function setTone(id, bad)');
  const toneEnd = source.indexOf('  const explanations =', toneStart);
  assert.ok(toneStart !== -1 && toneEnd > toneStart, 'the real tone helper must exist');
  const nodes = {};
  const $ = id => nodes[id] ||= {dataset: {}, classList: {toggle: () => {}},
    querySelectorAll: () => [], replaceChildren: () => {}};
  const nothing = () => {};
  const context = {$, set: (id, value) => { $(id).textContent = value; },
    renderWoprRun: nothing, renderTaskType: nothing, renderReviewControls: nothing,
    renderTimeline: nothing, loadChanges: nothing, duration: String, number: String, words: String,
    label: () => '', element: (tag, className, content) => new Element(tag, className, content),
    presentation: {taskTitle: () => 'Task'}, document: {activeElement: null}};
  vm.createContext(context);
  vm.runInContext(source.slice(toneStart, toneEnd) + source.slice(start, end)
    + '\nthis.render = renderDetail;', context);
  const render = overrides => context.render({slug: 'run', status: 'completed', activity_state: 'ended',
    warnings: [], activity: [], ...overrides});
  const bad = () => ['verdict', 'verification', 'run-status'].filter(id => $(id).dataset.tone === 'bad');
  return {render, bad};
}

test('only a rejection or a failed check marks a result as bad', () => {
  const ui = detailRenderer();
  const failed = {status: 'verify_failed', verify: {passed: false}};
  for (const [run, expected] of [
    [{verdict: 'reject', verify: {passed: true}}, ['verdict', 'run-status']],
    [failed, ['verification', 'run-status']],
    [{...failed, verdict: 'accept'}, ['verification']],
    [{...failed, verdict: 'cleanup'}, ['verification']],
    [{verdict: 'accept', verify: {passed: true}}, []],
    [{status: 'running', activity_state: 'running', verify: {passed: false}}, ['verification']],
    [{status: 'running', activity_state: 'inactive', verify: {passed: false}}, ['verification']],
    [{verify: null}, []],
  ]) {
    // One page shows run after run, so an earlier mark must not stay.
    ui.render({verdict: 'reject', ...failed});
    ui.render(run);
    assert.deepEqual(ui.bad(), expected, JSON.stringify(run));
  }
});
`````

## PAIR 12
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 138-139 at the base; the nearest definition above the change is `harness` (line 119).

OLD:
`````text
    renderWoprRun: run => woprRuns.push(run),
    renderList: () => lists.push(state.snapshot.runs),
`````

NEW:
`````text
    renderWoprRun: run => woprRuns.push(run),
    setTone: (id, bad) => { if (bad) context.$(id).dataset.tone = 'bad'; else delete context.$(id).dataset.tone; },
    renderList: () => lists.push(state.snapshot.runs),
`````

## PAIR 13
FILE: tests/dashboard_repository_controller.test.cjs
KIND: edit_file
old is lines 245-246 at the base; the nearest definition above the change is `optionFor` (line 159).

OLD:
`````text
  assert.equal(ui.nodes.verdict.textContent, '—');
});
`````

NEW:
`````text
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

## PAIR 14
FILE: tests/dashboard_selection.test.cjs
KIND: edit_file
old is lines 256-257 at the base; the nearest definition above the change is `jumpValues` (line 115).

OLD:
`````text
  assert.ok(files < timeline && verify < timeline, 'file and verification evidence precede the worker timeline');
});
`````

NEW:
`````text
  assert.ok(files < timeline && verify < timeline, 'file and verification evidence precede the worker timeline');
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

## VERIFY
1. Touched test files: `node --test tests/dashboard_activity.test.cjs tests/dashboard_repository_controller.test.cjs tests/dashboard_selection.test.cjs` (expect `pass 40, fail 0`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of D6

~~~~~~~~text
Almost done: four of the five files are exactly right. One old line is still in `dirtywork/dashboard_assets/style.css` and must go. Make this ONE edit and nothing else.

Call edit_file once, with exactly these three arguments:
- path: `dirtywork/dashboard_assets/style.css`
- old_string: the two lines of the OLD block
- new_string: the one line of the NEW block

OLD:
`````text
:root[data-theme=wopr] .eyebrow{letter-spacing:2px}
:root[data-theme=wopr] .wordmark-caption{color:var(--warning)}
`````

NEW:
`````text
:root[data-theme=wopr] .eyebrow{letter-spacing:2px}
`````

Do not touch any other line or file. Do not run other edits. Then run `node --test tests/dashboard_activity.test.cjs tests/dashboard_repository_controller.test.cjs tests/dashboard_selection.test.cjs` (expect pass 40, fail 0) and finish.
~~~~~~~~
