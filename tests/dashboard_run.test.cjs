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
  assert.deepEqual([page.$('verdict').textContent, page.$('verdict-note').textContent], ['In review', '1m 1s so far']);
  server.runs = [run('one', 0, {verdict: 'accept', needs_review: false, started: null})];
  await page.refresh();
  assert.deepEqual([page.$('verdict-note').textContent, page.$('run-started').textContent],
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
