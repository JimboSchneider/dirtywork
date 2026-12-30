const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {test} = require('node:test');
const {assets, openPage, run} = require('./dashboard_page.cjs');
const {batches, batchLabel, filterRuns, nextToReview} = require(path.join(assets, 'presentation.js'));

const ledger = {repo: '/projects/ledger'};
const grouped = (slug, batch, more = {}) => run(slug, 0, {batch, ...more});
const accepted = {verdict: 'accept', needs_review: false};
// Newest first, as the server lists them.
const runs = () => [grouped('loose', null), grouped('f1', 'footer'), grouped('h1', 'header', ledger),
  grouped('f2', 'footer', accepted), grouped('h2', 'header')];
const repositories = ['/projects/atlas', '/projects/ledger'].map(repo => ({repo, summary: {total: 1}, models: []}));

async function open(more) {
  const server = {runs: runs(), repositories, summary: {total: 5, awaiting_review: 4}, ...more};
  return Object.assign(await openPage(server), {server});
}
const entries = page => page.$('batch').children.map(option => [option.value, option.textContent]);
const listed = page => page.rows().map(row => row.dataset.slug);
const counts = page => ['active', 'review', 'all'].map(scope => page.$('filter-count-' + scope).textContent);
function change(page, id, value) {
  page.$(id).value = value;
  page.$(id).listeners.change();
  return page.settle();
}

test('batches are listed newest first with their repositories, and filter the runs and the next review', () => {
  assert.deepEqual(batches(runs()), [{name: 'footer', repos: ['/projects/atlas']},
    {name: 'header', repos: ['/projects/ledger', '/projects/atlas']}]);
  assert.deepEqual(batches(runs()).map(batch => batchLabel(batch, true)), ['footer · atlas', 'header · 2 repositories']);
  assert.equal(batchLabel(batches(runs())[1], false), 'header');
  assert.deepEqual(filterRuns(runs(), {batch: 'footer'}).map(r => r.slug), ['f1', 'f2']);
  assert.deepEqual(filterRuns(runs(), {query: 'head'}).map(r => r.slug), ['h1', 'h2']);
  assert.equal(nextToReview(runs(), 'f2', {batch: 'footer'}).run.slug, 'f1');
  assert.equal(nextToReview(runs(), 'f1', {batch: 'footer'}).outside, true);
});

test('without a batch there is no choice', async () => {
  const page = await openPage({runs: [run('one')], summary: {total: 1}});
  assert.equal(page.$('batch-control').hidden, true);
});

test('the choice names each batch, with its repository only when all are shown', async () => {
  const page = await open();
  assert.equal(page.$('batch-control').hidden, false);
  assert.deepEqual(entries(page), [['', 'All runs'], ['footer', 'footer · atlas'], ['header', 'header · 2 repositories']]);
  await change(page, 'repository', 'repo:/projects/ledger');
  assert.deepEqual(entries(page), [['', 'All runs'], ['header', 'header']]);
});

test('a chosen batch holds the list, the counts, the menu and the search, not the totals, and is remembered', async () => {
  const page = await open();
  const top = page.$('next-text').textContent;
  await change(page, 'batch', 'footer');
  assert.deepEqual(listed(page), ['f1', 'f2']);
  assert.deepEqual(counts(page), ['0', '1', '2']);
  assert.deepEqual(page.$('run-jump').children[1].children.map(option => option.value), ['f1', 'f2']);
  page.$('run-search').value = 'h1';
  page.$('run-search').listeners.input();
  assert.deepEqual(listed(page), []);
  assert.equal(page.$('next-text').textContent, top);
  const again = await open({stored: {'dirtywork.batch': 'footer'}});
  assert.deepEqual([again.$('batch').value, listed(again)], ['footer', ['f1', 'f2']]);
});

test('next run to review stays in the batch, and going outside keeps the choice', async () => {
  const stored = {'dirtywork.batch': 'footer', 'dirtywork.run': 'f2'};
  const page = await open({stored});
  assert.equal(page.$('next-review').textContent, 'Next run to review');
  await page.press('next-review');
  assert.equal(page.$('run-slug').textContent, 'f1');
  Object.assign(page.server.runs[1], accepted);
  await page.refresh();
  assert.equal(page.$('next-review').textContent, 'Next run outside this filter');
  await page.press('next-review');
  assert.deepEqual([page.$('run-slug').textContent, page.$('batch').value], ['h1', 'footer']);
});

test('with a filter or a search that no waiting run matches, next run to review stays in the batch', async () => {
  const older = {repositories, runs: [...runs(), grouped('old', null)]};
  for (const [scope, query] of [['active', ''], ['all', 'f2']]) {
    const page = await open({...older, stored: {'dirtywork.batch': 'footer', 'dirtywork.run': 'f2'}});
    await page.press('filter-' + scope);
    page.$('run-search').value = query;
    page.$('run-search').listeners.input();
    assert.equal(page.$('next-review').textContent, 'Next run outside this filter');
    await page.press('next-review');
    assert.deepEqual([page.$('run-slug').textContent, page.$('batch').value], ['f1', 'footer']);
  }
});

test('when the open run is gone, another run of the batch takes its place', async () => {
  const page = await open({stored: {'dirtywork.batch': 'footer', 'dirtywork.run': 'f2'}});
  page.server.runs = runs().filter(r => r.slug !== 'f2');
  await page.refresh();
  assert.deepEqual([page.$('run-slug').textContent, page.$('batch').value], ['f1', 'footer']);
});

test('a change of repository goes back to All runs', async () => {
  const page = await open();
  await change(page, 'batch', 'header');
  await change(page, 'repository', 'repo:/projects/atlas');
  assert.equal(page.$('batch').value, '');
  assert.deepEqual(listed(page), ['loose', 'f1', 'f2', 'h2']);
});

test('the button at the top goes back to All runs only for a run outside the batch', async () => {
  const inside = await open({stored: {'dirtywork.batch': 'footer'}, runs: runs().slice(1)});
  await inside.press('review-newest');
  assert.deepEqual([inside.$('run-slug').textContent, inside.$('batch').value], ['f1', 'footer']);
  const outside = await open({stored: {'dirtywork.batch': 'footer'}});
  await outside.press('review-newest');
  assert.deepEqual([outside.$('run-slug').textContent, outside.$('batch').value], ['loose', '']);
  assert.equal(listed(outside).length, 5);
});

test('a clicked notification of a run outside the batch goes back to All runs', async () => {
  const made = [];
  class Note {
    static permission = 'granted';
    constructor() { made.push(this); }
    close() {}
  }
  const going = grouped('live', 'header', {status: 'running', activity_state: 'running', needs_review: false});
  const page = await open({runs: [going, ...runs()], Notification: Note, away: true, now: 1000,
    stored: {'dirtywork.batch': 'footer', 'dirtywork.notify': 'on'}});
  Object.assign(page.server.runs[0], {status: 'completed', activity_state: 'ended'});
  await page.refresh();
  page.server.now = 7000;
  await page.refresh();
  made[0].onclick();
  await page.settle();
  assert.deepEqual([page.$('run-slug').textContent, page.$('batch').value], ['live', '']);
});

test('a batch that no run has any more is forgotten', async () => {
  const page = await open({stored: {'dirtywork.batch': 'gone'}});
  assert.deepEqual([page.$('batch').value, listed(page).length], ['', 5]);
  await change(page, 'batch', 'footer');
  page.server.runs = runs().filter(r => r.batch !== 'footer');
  await page.refresh();
  assert.deepEqual([page.$('batch').value, listed(page).length], ['', 3]);
  page.server.runs = runs();
  await page.refresh();
  assert.equal(page.$('batch').value, '');
});

test('the details name the batch only for a run that has one', async () => {
  const page = await open();
  assert.equal(page.$('run-batch-row').hidden, true);
  await page.choose('f1');
  assert.deepEqual([page.$('run-batch-row').hidden, page.$('run-batch').textContent], [false, 'footer']);
});

test('a refresh keeps a choice that is still being made, and the option nodes', async () => {
  const page = await open({stored: {'dirtywork.batch': 'footer'}});
  const options = [...page.$('batch').children];
  // As an open menu in some browsers: the value has moved and `change` has not come yet.
  page.$('batch').value = 'header';
  await page.refresh();
  assert.equal(page.$('batch').value, 'header');
  assert.deepEqual(page.$('batch').children, options);
  assert.deepEqual(listed(page), ['f1', 'f2']);
  page.server.runs = runs().filter(r => r.batch !== 'header');
  await page.refresh();
  assert.equal(page.$('batch').value, 'footer');
});

test('the closed choice carries its full label as its title', async () => {
  const page = await open();
  assert.equal(page.$('batch').title, 'All runs');
  await change(page, 'batch', 'header');
  assert.equal(page.$('batch').title, 'header · 2 repositories');
});

test('the choice cuts a long name with an ellipsis, in the text size of the other selects when narrow', () => {
  const css = fs.readFileSync(path.join(assets, 'style.css'), 'utf8');
  assert.match(css, /^#batch\{text-overflow:ellipsis\}$/m);
  assert.match(css, /\.run-jump-control select,#batch\{font-size:1rem\}/);
});

async function emptied(filter, batch) {
  const stored = batch ? {'dirtywork.batch': batch} : {};
  const page = await open({stored, runs: [grouped('other', null), grouped('done', 'footer', accepted)]});
  await page.press('filter-' + filter);
  return page.$('no-matches').textContent;
}

test('with no active run in it, the message speaks of the batch only when one is chosen', async () => {
  assert.equal(await emptied('active', 'footer'), 'No active workers in this batch right now.');
  assert.equal(await emptied('active'), 'No active workers right now.');
});

test('with no run of it waiting, the message speaks of the batch only when one is chosen', async () => {
  assert.equal(await emptied('review', 'footer'), 'No runs of this batch are waiting for review.');
  const page = await open({runs: [grouped('done', 'footer', accepted)]});
  await page.press('filter-review');
  assert.equal(page.$('no-matches').textContent, 'No runs are waiting for review.');
});

test('a saved repository that is gone takes the batch with it', async () => {
  const stored = {'dirtywork.repository': 'repo:/projects/gone', 'dirtywork.batch': 'footer'};
  const page = await open({stored});
  assert.match(page.$('repository-context').textContent, /no longer available/);
  assert.deepEqual([page.$('batch').value, listed(page).length], ['', 5]);
});

test('the run menu shows the selected run again after a batch without it', async () => {
  const page = await open({stored: {'dirtywork.run': 'f1'}});
  await change(page, 'batch', 'header');
  assert.equal(page.$('run-jump').value, '');
  await change(page, 'batch', '');
  assert.equal(page.$('run-jump').value, 'f1');
  await page.choose('h2');
  assert.equal(page.$('run-jump').value, 'h2');
});
