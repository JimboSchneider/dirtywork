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

test('the box stays in place until the timer runs, then one row follows with the focus on the timer', async () => {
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
  assert.equal(focused(page), 'review-timer');
});

test('after a decision the row keeps following, until another run is opened', async () => {
  const page = await open([run('one'), run('two', 0, {verdict: 'reject', needs_review: false})]);
  await page.press('start-review');
  await page.press('accept-review');
  assert.deepEqual(classes(page), ['following', 'settled']);
  assert.equal(text(page, 'review-summary-title'), 'Accepted · review time 4m 12s');
  assert.equal(text(page, 'review-feedback'), 'Accepted. Decision and review time saved.');
  assert.equal(focused(page), 'review-summary-title');
  assert.equal(page.$('next-review').hidden, true);
  assert.equal(text(page, 'next-none'), 'Nothing left to review.');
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
