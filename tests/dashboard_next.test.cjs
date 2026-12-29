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
