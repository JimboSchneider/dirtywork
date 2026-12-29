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
