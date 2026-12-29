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
const NOT_SAVED = 'This run already has a verdict. Your note was not saved.';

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

test('review the newest takes no notice of the filter and the search', async () => {
  const page = await open([run('one'), run('two', 1, {task: 'Other thing'})], {summary: {total: 2, awaiting_review: 2}});
  page.$('run-search').value = 'Other';
  page.$('run-search').listeners.input();
  page.$('filter-active').click();
  await page.press('review-newest');
  assert.equal(text(page, 'run-slug'), 'one');
});
