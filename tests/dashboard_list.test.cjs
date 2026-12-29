const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {test} = require('node:test');
const {assets, openPage, run} = require('./dashboard_page.cjs');

const headings = page => page.$('run-list').children.map(node => node.dataset.slug || node.textContent);
const words = container => container.children.map(node => [node.textContent, node.dataset.tone, node.title]);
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
