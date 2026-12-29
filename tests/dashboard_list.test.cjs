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
