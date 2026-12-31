const test = require('node:test');
const assert = require('node:assert/strict');
const {openPage, run} = require('./dashboard_page.cjs');

const keys = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight'];
const open = stored => openPage({runs: [], stored});
// The same browser opens the page again: what it stored is still there.
const reload = page => open(Object.fromEntries(page.stored));
const find = page => { for (const key of keys) page.document.listeners.keydown({key, target: {closest: () => null}}); };
const choose = (page, id, value) => { page.$(id).value = value; page.$(id).listeners.change(); };
// The entries after the three themes that index.html lists.
const offered = page => page.$('theme').children.map(option => option.value).slice(3);
const theme = page => [page.document.documentElement.dataset.theme, page.$('theme').value, offered(page)];
const appearance = page => [page.document.documentElement.dataset.appearance, page.$('appearance').value, page.$('appearance').disabled];

test('the hidden theme is not offered before it is found, and a stored choice of it alone does not bring it', async () => {
  assert.deepEqual(theme(await open({})), ['ion', 'ion', []]);
  assert.deepEqual(theme(await open({'dirtywork.theme': 'wopr'})), ['ion', 'ion', []]);
});

test('once found, the hidden theme is still on after a reload', async () => {
  const first = await open({});
  find(first);
  assert.deepEqual(theme(first), ['wopr', 'wopr', ['wopr']]);
  assert.deepEqual(theme(await reload(first)), ['wopr', 'wopr', ['wopr']]);
});

test('another theme can be chosen, and the hidden one stays in the list, also after a reload', async () => {
  const first = await open({});
  find(first);
  choose(first, 'theme', 'orchid');
  assert.deepEqual(theme(first), ['orchid', 'orchid', ['wopr']]);
  const second = await reload(first);
  assert.deepEqual(theme(second), ['orchid', 'orchid', ['wopr']]);
  choose(second, 'theme', 'wopr');
  assert.deepEqual(theme(await reload(second)), ['wopr', 'wopr', ['wopr']]);
});

test('finding the hidden theme a second time adds no second entry', async () => {
  const page = await reload(await open({'dirtywork.wopr': 'unlocked'}));
  find(page);
  find(page);
  assert.deepEqual(offered(page), ['wopr']);
});

test('the appearance cannot be chosen while the hidden theme is on, and comes back as it was stored', async () => {
  const page = await open({'dirtywork.appearance': 'light'});
  assert.deepEqual(appearance(page), ['light', 'light', false]);
  find(page);
  assert.deepEqual(appearance(page), ['light', 'dark', true]);
  assert.equal(page.$('appearance').title, 'WOPR is dark only');
  assert.deepEqual(appearance(await reload(page)), ['light', 'dark', true]);
  choose(page, 'theme', 'ion');
  assert.deepEqual(appearance(page), ['light', 'light', false]);
  choose(page, 'appearance', 'dark');
  assert.deepEqual(appearance(page), ['dark', 'dark', false]);
  assert.deepEqual(appearance(await reload(page)), ['dark', 'dark', false]);
});

test('leaving the hidden theme says so once; a change between the other themes says nothing', async () => {
  const page = await open({});
  const said = () => page.document.body.children.filter(node => node.id === 'wopr-disconnect').length;
  find(page);
  choose(page, 'theme', 'terminal');
  assert.equal(said(), 1);
  page.$('wopr-disconnect').remove();
  choose(page, 'theme', 'ion');
  assert.equal(said(), 0);
});

test('the message about finding the theme and the one about leaving it never show together', async () => {
  const page = await open({});
  const said = () => ['secret-theme-status', 'wopr-disconnect'].filter(id => page.$(id));
  find(page);
  assert.deepEqual(said(), ['secret-theme-status']);
  choose(page, 'theme', 'ion');
  assert.deepEqual(said(), ['wopr-disconnect']);
  choose(page, 'theme', 'wopr');
  assert.deepEqual(said(), []);
});

test('the stamp of the selected run shows only while the hidden theme is on', async () => {
  const page = await openPage({runs: [run('one')]});
  const stamp = () => page.$('wopr-run-status').textContent;
  assert.equal(stamp(), '');
  find(page);
  assert.equal(stamp(), '[ WORKER FINISHED ]');
  choose(page, 'theme', 'ion');
  assert.equal(stamp(), '');
  choose(page, 'theme', 'wopr');
  assert.equal(stamp(), '[ WORKER FINISHED ]');
});
