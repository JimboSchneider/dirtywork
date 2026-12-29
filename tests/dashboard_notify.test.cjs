const test = require('node:test');
const assert = require('node:assert/strict');
const {connect} = require('../dirtywork/dashboard_assets/attention.js');
const {run} = require('./dashboard_page.cjs');

const at = (slug, activity_state = 'ended', more = {}) => ({...run(slug), activity_state,
  status: activity_state === 'ended' ? 'completed' : 'running', ...more});
const going = slug => at(slug, 'running');
const advice = "If you do not see it, check your computer's notification settings and any Focus mode.";

// The page and the browser, as far as the thin part uses them.
function browser({permission = 'default', answer = 'granted', stored = {}, supported = true, away = true} = {}) {
  const made = [], timers = [], opened = [], heard = {};
  const nodes = Object.fromEntries(['notify', 'notify-test', 'notify-note'].map(id => [id,
    {checked: false, hidden: false, textContent: '', addEventListener: (name, listener) => { heard[`${id} ${name}`] = listener; }}]));
  const page = {away, clock: 0, made, timers, opened, nodes, heard, asked: 0, focused: 0, stored: new Map(Object.entries(stored))};
  class Note {
    static permission = permission;
    static async requestPermission() { page.asked++; return Note.permission = answer; }
    constructor(title, options) { Object.assign(this, {title, ...options}); made.push(this); }
    close() { this.closed = true; }
  }
  page.Note = Note;
  page.document = {title: 'dirtywork · Worker observatory', hidden: false, hasFocus: () => !page.away,
    getElementById: id => nodes[id], addEventListener: (name, listener) => { heard[name] = listener; }};
  page.window = {focus: () => page.focused++, addEventListener: (name, listener) => { heard[name] = listener; },
    setTimeout: (listener, after) => timers.push(after), clearTimeout: () => {}, ...(supported ? {Notification: Note} : {})};
  page.attention = connect({document: page.document, window: page.window, now: () => page.clock, check: () => {},
    open: slug => opened.push(slug), stored: key => page.stored.get(key) ?? null, remember: (key, value) => page.stored.set(key, value),
    storageKey: key => 'dirtywork.' + key});
  page.switch = async on => { nodes.notify.checked = on; await heard['notify change'](); };
  // Looks at a run that works and then ends, past the second look.
  page.finish = (run, others = []) => {
    for (const runs of [[going(run.slug)], [run], [run]]) { page.attention.observe([...runs, ...others]); page.clock += 5000; }
  };
  return page;
}

test('the tab counts the runs at work and names the one that ended while the reader was away', () => {
  const page = browser({supported: false});
  page.attention.observe([going('a'), going('b')]);
  assert.equal(page.document.title, '2 running · dirtywork');
  page.finish(at('a'), [going('b')]);
  assert.equal(page.document.title, 'Ended: Task a.');
  page.attention.lost();
  assert.equal(page.document.title, 'Ended: Task a.');
  page.away = false; page.heard.focus();
  assert.equal(page.document.title, 'dirtywork · Worker observatory');
  page.attention.observe([going('b')]);
  page.attention.lost();
  assert.equal(page.document.title, 'dirtywork · Worker observatory', 'no contact, no claim');
});

test('nothing is announced while the page has the focus', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}, away: false});
  page.finish(at('a'));
  assert.equal(page.document.title, 'dirtywork · Worker observatory');
  assert.equal(page.made.length, 0);
});

test('one notification per run says how it ended and opens it when clicked', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  page.finish(at('a'));
  page.finish(at('b', 'ended', {status: 'verify_failed'}));
  page.finish(at('c', 'ended', {needs_review: false}));
  assert.deepEqual(page.made.map(note => [note.title, note.body]), [['Ready for review', 'Task a.'],
    ['Check failed', 'Task b.'], ['Worker finished', 'Task c.']]);
  assert.equal(new Set(page.made.map(note => note.tag)).size, 3, 'one does not replace another');
  page.made[0].onclick();
  assert.deepEqual([page.focused, page.opened, page.made[0].closed], [1, ['a'], true]);
});

test('the switch is off at first, asks only on its click and shows the test button while on', async () => {
  const page = browser();
  assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.asked], [false, true, 0]);
  await page.switch(true);
  assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.asked, page.stored.get('notify')], [true, false, 1, 'on']);
  page.heard['notify-test click']();
  assert.equal(page.nodes['notify-note'].textContent, advice);
  assert.equal(page.made.length, 1);
  await page.switch(false);
  assert.deepEqual([page.nodes['notify-test'].hidden, page.nodes['notify-note'].textContent, page.stored.get('notify')], [true, '', 'off']);
  page.finish(at('a'));
  assert.equal(page.made.length, 1);
});

test('refused, dismissed or missing notifications leave the switch off and say why', async () => {
  for (const [options, note] of [
    [{answer: 'denied'}, 'Notifications are blocked for this page. Allow them in the site settings beside the address bar, then switch this on again.'],
    [{answer: 'default'}, 'The browser did not give permission for notifications.'],
    [{supported: false}, 'This browser cannot show notifications.']]) {
    const page = browser(options);
    await page.switch(true);
    assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.nodes['notify-note'].textContent], [false, true, note]);
    page.finish(at('a'));
    assert.equal(page.document.title, 'Ended: Task a.');
    assert.equal(page.made.length, 0);
  }
});

test('permission taken back after the switch was on turns it off at the test', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  assert.equal(page.nodes.notify.checked, true);
  page.Note.permission = 'denied';
  page.heard['notify-test click']();
  assert.deepEqual([page.nodes.notify.checked, page.nodes['notify-test'].hidden, page.made.length], [false, true, 0]);
  assert.match(page.nodes['notify-note'].textContent, /blocked/);
});

test('the switch follows what another tab stored, and permission taken away', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  const shows = () => [page.nodes.notify.checked, !page.nodes['notify-test'].hidden];
  const stored = (value, key) => { page.stored.set('notify', value); page.heard.storage({key}); return shows(); };
  assert.deepEqual(stored('off', 'dirtywork.notify'), [false, false]);
  assert.deepEqual(stored('on', null), [true, true]);
  assert.deepEqual(stored('off', 'dirtywork.theme'), [true, true]);
  page.Note.permission = 'denied';
  page.attention.observe([]);
  assert.deepEqual(shows(), [false, false]);
});

test('the advice about the test notification goes with its button', () => {
  const page = browser({permission: 'granted', stored: {notify: 'on'}});
  const advice = () => page.nodes['notify-note'].textContent;
  page.heard['notify-test click']();
  assert.match(advice(), /check your computer's notification settings/);
  page.attention.observe([]);
  assert.match(advice(), /check your computer's notification settings/);
  page.stored.set('notify', 'off');
  page.heard.storage({key: 'dirtywork.notify'});
  assert.equal(advice(), '');
});
