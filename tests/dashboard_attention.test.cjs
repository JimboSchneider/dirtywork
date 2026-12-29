const test = require('node:test');
const assert = require('node:assert/strict');
const {tracker} = require('../dirtywork/dashboard_assets/attention.js');

const at = (slug, activity_state = 'ended', status = 'completed', more = {}) =>
  ({slug, activity_state, status: activity_state === 'ended' ? status : 'running', task: `Task ${slug}.`, needs_review: true, ...more});
const going = slug => at(slug, 'running');
const slugs = look => look.announce.map(run => run.slug);

test('an ending is announced once, after it has stayed the same for five seconds', () => {
  const seen = tracker();
  seen.look([going('a')], 0);
  assert.deepEqual(seen.look([at('a')], 3000), {announce: [], again: 5000});
  assert.deepEqual(seen.look([at('a')], 6000), {announce: [], again: 2000});
  assert.deepEqual(slugs(seen.look([at('a')], 8000)), ['a']);
  assert.deepEqual(seen.look([at('a')], 20000), {announce: [], again: null});
  seen.look([going('a')], 23000);
  assert.deepEqual(seen.look([at('a')], 26000), {announce: [], again: null}, 'one announcement per run');
});

test('an ending that changes is not announced until it has stayed the same', () => {
  const seen = tracker();
  seen.look([going('a')], 0);
  seen.look([at('a')], 3000);
  assert.deepEqual(seen.look([at('a', 'ended', 'export_failed')], 8000), {announce: [], again: 5000});
  assert.deepEqual(slugs(seen.look([at('a', 'ended', 'export_failed')], 13000)), ['a']);
});

test('nothing for runs that had ended at the first look or were never seen working, and never for unconfirmed', () => {
  const seen = tracker();
  seen.look([at('old'), going('a'), at('u', 'unconfirmed')], 0);
  const later = [at('old'), at('a', 'unconfirmed'), at('u', 'unconfirmed'), at('quick')];
  assert.deepEqual(seen.look(later, 10000), {announce: [], again: null});
  assert.deepEqual(seen.look(later, 20000), {announce: [], again: null});
  seen.look([at('a'), at('u', 'inactive')], 30000);
  assert.deepEqual(slugs(seen.look([at('a'), at('u', 'inactive')], 35000)), ['a', 'u']);
});

test('a hidden page checks about every 30 seconds, only if a run was working, and for as long as it stays hidden', () => {
  const idle = tracker();
  idle.look([at('old'), at('u', 'unconfirmed')], 0);
  idle.hid(0);
  assert.equal(idle.due(true, 60000), false);
  assert.equal(idle.due(false, 60000), true);

  const seen = tracker();
  seen.look([going('a')], 0);
  seen.hid(1000);
  assert.equal(seen.due(true, 4000), false);
  assert.equal(seen.due(true, 30000), true);
  assert.equal(seen.due(true, 33000), false);
  seen.look([at('a')], 33000);
  assert.equal(seen.due(true, 36000), false);
  assert.equal(seen.due(true, 38000), true, 'the second look');
  assert.equal(seen.due(true, 41000), false, 'asked for once');
  assert.deepEqual(slugs(seen.look([at('a')], 41000)), ['a']);
  assert.equal(seen.due(true, 68000), true, 'the series goes on');
  seen.look([at('a'), going('b')], 68000);
  seen.look([at('a'), at('b')], 98000);
  assert.deepEqual(slugs(seen.look([at('a'), at('b')], 103000)), ['b']);
});

test('a look that arrives after the page was hidden starts the checks, unless the page is seen again first', () => {
  const late = tracker();
  late.hid(0);
  late.look([going('a')], 1000);
  assert.equal(late.due(true, 20000), false);
  assert.equal(late.due(true, 30000), true);
  const back = tracker();
  back.hid(0);
  back.due(false, 500);
  back.look([going('a')], 1000);
  assert.equal(back.due(true, 60000), false);
});
