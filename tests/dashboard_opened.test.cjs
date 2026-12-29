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
