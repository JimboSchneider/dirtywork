# The hidden theme stays unlocked: plan

**Goal:** the change in `docs/superpowers/specs/2026-12-31-hidden-theme-stays-unlocked-design.md`: a browser that has unlocked the WOPR theme keeps it, and the Appearance control is disabled while WOPR is on.

**How:** one brief, T1, run by the released dirtywork 0.16.1 with a local model, from `main` at `5ebaca2`. The change was written first as a reference (edit pairs and one new test file), tested, tried in Chrome, and read by two reviewers, one for the code and its tests and one for the brief. What they found is in the reference and in the brief below. The brief is generated from the same pairs and replayed against the base, so that nothing in it is retyped. The worker's result must equal the reference byte for byte:

- `dirtywork/dashboard_assets/app.js`: `b85551cf33be4ccbef7a0d5cab4d6bcdd0ab9e8a29268b6398fa1c81e77dda19`
- `tests/dashboard_page.cjs`: `62bb90e34df6572f56f652a0f9af468e4a65258991c993bbd2442ba5fc6e4f75`
- `tests/dashboard_theme.test.cjs`: `fb8c41978efcc413afb32bd7b9f8e3a988c5864bd605c9aa4090f4d6837428eb`

**Checks before the pull request**

- On the code before the change, with only the tests applied: 5 of the 8 new tests fail, and the 211 tests from before still pass on the changed page helper.
- On the reference: `node --test tests/dashboard_*.test.cjs` passes (219 tests), and the Python suite passes.
- Ten single changes that break the fix on purpose (the unlock not stored, the theme not stored, Appearance never disabled, a goodbye on every change of theme, the entry added too late, no title, no stamp, a message left standing in two ways, Appearance stored but not applied): each makes at least one test fail.
- In Chrome, with the six sample runs of `docs/fixtures/worker-observatory/`: the steps in the spec's last section.
- The worker's three files have the sums above. The gate checks them too.

**Decisions**

- The three edits to `app.js` go from the bottom of the file to the top, so the line numbers in the brief are those of the untouched file for every step.
- The theme select gets one `change` listener. The page tests keep one listener per event and node, so with two listeners a test would have run only the second.
- `tests/dashboard_page.cjs` gives back the storage of the page it opened. A test opens the page a second time with it, which is a reload in the same browser.
- The page helper of the tests gets closer to a browser in two ways that this change needs: a select has the options that `index.html` writes and takes only a value it has an option for, and a node that a script added to the body is found by its id. Without the first, a test could not tell whether the WOPR entry is added before the stored theme is set. Without the second, removing a message did nothing in a test.
- The brief ends with a check that the worker runs itself (`sha256sum` of the three files, then the eight new tests), as the home page brief of the same day does. The gate runs the whole suite, so the worker does not.

## Brief T1

``````text
In the dashboard the hidden WOPR theme, which a key sequence unlocks, is lost at the next reload, and while it is on the Appearance control changes nothing although it looks as if it should. After this change a browser that has unlocked WOPR keeps it in the theme list and keeps it chosen across reloads, and the Appearance control shows Dark and is disabled while WOPR is on.

Touch ONLY these three files: `dirtywork/dashboard_assets/app.js`, `tests/dashboard_page.cjs` and the new file `tests/dashboard_theme.test.cjs`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
For STEPS 1 to 8 use edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation (two spaces per level). Never use write_file on a file that exists.
For STEP 9 use ONE write_file with `path` and `content`. Run the commands of STEP 10 with the bash tool (argument `command`), and end with the finish tool (argument `summary`).
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit.
Do the steps in the order given. Within a file they go from the bottom of the file to the top, so the line numbers quoted here are those of the file before any edit and stay right.
Each OLD occurs exactly once in its file and is made of whole lines. Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end.
The OLD block of STEP 2 and the NEW block of STEP 3 each have one line with a middle dot (the character U+00B7) between the words WOPR and unlocked. Copy it as it stands in the block: do not replace it with a period, a hyphen or an escape sequence.
Only the NEW block of STEP 6 holds a backslash, exactly one, in the regular expression: `<` then a backslash then `/option>`. Keep it as it stands in the block.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
OLD is lines 88 to 99 of the untouched file (12 lines). Its first line is `secretAlertTimer = setTimeout(() => message.remove(), 3000);` and its last line is `state.selected = stored('run');`.
NEW has 3 lines.

OLD:
`````text
    secretAlertTimer = setTimeout(() => message.remove(), 3000);
  });
  $('theme').addEventListener('change', () => {
    if ($('theme').value !== 'wopr') {
      const unlocked = $('theme').querySelector('option[value="wopr"]');
      if (unlocked) disconnectWopr();
      unlocked?.remove();
      clearTimeout(secretAlertTimer);
      $('secret-theme-status')?.remove();
    }
  });
  state.selected = stored('run');
`````

NEW:
`````text
    secretAlertTimer = setTimeout(() => message.remove(), 3000);
  });
  state.selected = stored('run');
`````

## STEP 2
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
OLD is lines 69 to 78 of the untouched file (10 lines). Its first line is `secretBuffer = [];` and its last line is `clearTimeout(secretAlertTimer);`.
NEW has 5 lines.

OLD:
`````text
    secretBuffer = [];
    if (!$('theme').querySelector('option[value="wopr"]')) {
      const option = document.createElement('option');
      option.value = 'wopr'; option.textContent = 'WOPR · unlocked';
      $('theme').append(option);
    }
    root.dataset.theme = 'wopr'; $('theme').value = 'wopr';
    clearTimeout(disconnectTimer); $('wopr-disconnect')?.remove();
    renderWoprRun(state.detail);
    clearTimeout(secretAlertTimer);
`````

NEW:
`````text
    secretBuffer = [];
    offerWopr();
    remember('wopr', 'unlocked');
    chooseTheme('wopr');
    clearTimeout(secretAlertTimer);
`````

## STEP 3
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
OLD is lines 45 to 56 of the untouched file (12 lines). Its first line is `for (const [key, options, fallback] of [['theme', knownThemes, 'ion'], ['appearance', appearances, 'system']]) {` and its last line is `const secretKeys = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight'];`.
NEW has 43 lines.

OLD:
`````text
  for (const [key, options, fallback] of [['theme', knownThemes, 'ion'], ['appearance', appearances, 'system']]) {
    const saved = stored(key);
    const value = options.includes(saved) ? saved : fallback;
    root.dataset[key] = value;
    $(key).value = value;
    $(key).addEventListener('change', () => {
      root.dataset[key] = $(key).value;
      remember(key, $(key).value);
    });
  }
  // A session-only theme: changing the normal theme selector exits it.
  const secretKeys = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight'];
`````

NEW:
`````text
  // WOPR is found with a key sequence. Once found, it stays in this browser's list of themes.
  function offerWopr() {
    if ($('theme').querySelector('option[value="wopr"]')) return;
    const option = document.createElement('option');
    option.value = 'wopr'; option.textContent = 'WOPR · unlocked';
    $('theme').append(option);
  }
  // WOPR has dark colours only, so the appearance cannot be chosen while it is on.
  function showAppearance() {
    const locked = woprOn();
    $('appearance').disabled = locked;
    $('appearance').title = locked ? 'WOPR is dark only' : '';
    $('appearance').value = locked ? 'dark' : root.dataset.appearance;
  }
  function chooseTheme(theme) {
    const leaving = woprOn() && theme !== 'wopr';
    root.dataset.theme = theme; $('theme').value = theme;
    remember('theme', theme);
    showAppearance();
    if (leaving) {
      disconnectWopr();
      clearTimeout(secretAlertTimer);
      $('secret-theme-status')?.remove();
    } else if (theme === 'wopr') {
      clearTimeout(disconnectTimer); $('wopr-disconnect')?.remove();
      renderWoprRun(state.detail);
    }
  }
  const woprFound = stored('wopr') === 'unlocked';
  if (woprFound) offerWopr();
  for (const [key, options, fallback] of [['theme', woprFound ? [...knownThemes, 'wopr'] : knownThemes, 'ion'], ['appearance', appearances, 'system']]) {
    const saved = stored(key);
    const value = options.includes(saved) ? saved : fallback;
    root.dataset[key] = value;
    $(key).value = value;
  }
  showAppearance();
  $('theme').addEventListener('change', () => chooseTheme($('theme').value));
  $('appearance').addEventListener('change', () => {
    root.dataset.appearance = $('appearance').value;
    remember('appearance', $('appearance').value);
  });
  const secretKeys = ['ArrowUp', 'ArrowUp', 'ArrowDown', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'ArrowLeft', 'ArrowRight'];
`````

## STEP 4
FILE: dirtywork/dashboard_assets/app.js
KIND: edit_file
OLD is lines 14 to 15 of the untouched file (2 lines). Its first line is `function renderWoprRun(run) {` and its last line is `const active = root.dataset.theme === 'wopr';`.
NEW has 3 lines.

OLD:
`````text
  function renderWoprRun(run) {
    const active = root.dataset.theme === 'wopr';
`````

NEW:
`````text
  const woprOn = () => root.dataset.theme === 'wopr';
  function renderWoprRun(run) {
    const active = woprOn();
`````

## STEP 5
FILE: tests/dashboard_page.cjs
KIND: edit_file
OLD is line 130 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  return {$, document, windowListeners, tick, refresh: () => tick(3000),
`````

NEW:
`````text
  return {$, document, windowListeners, stored, tick, refresh: () => tick(3000),
`````

## STEP 6
FILE: tests/dashboard_page.cjs
KIND: edit_file
OLD is line 100 of the untouched file, one line.
NEW has 12 lines.

OLD:
`````text
  const summary = {total: 0, active: 0, awaiting_review: 0, demos_without_verdict: 0, cleanup: 0, rejected: 0, ...server.summary};
`````

NEW:
`````text
  // The options written in index.html: a browser's select takes only the value of an option it has.
  for (const [, id, options] of read('index.html').matchAll(/<select id="([^"]*)"[^>]*>((?:<option[^>]*>[^<]*<\/option>)+)/g)) {
    for (const [, value, text] of options.matchAll(/<option value="([^"]*)">([^<]*)/g)) {
      const option = new Node('option', document);
      option.value = value; option.textContent = text;
      nodes.get(id).append(option);
    }
    let chosen = nodes.get(id).children[0].value;
    Object.defineProperty(nodes.get(id), 'value', {get: () => chosen,
      set: value => { chosen = nodes.get(id).querySelectorAll('option').some(option => option.value === value) ? value : ''; }});
  }
  const summary = {total: 0, active: 0, awaiting_review: 0, demos_without_verdict: 0, cleanup: 0, rejected: 0, ...server.summary};
`````

## STEP 7
FILE: tests/dashboard_page.cjs
KIND: edit_file
OLD is line 86 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
    getElementById: id => nodes.get(id) || null,
`````

NEW:
`````text
    getElementById: id => nodes.get(id) || document.body.querySelector(`[id="${id}"]`),
`````

## STEP 8
FILE: tests/dashboard_page.cjs
KIND: edit_file
OLD is lines 74 to 75 of the untouched file (2 lines).
NEW has 3 lines.

OLD:
`````text
// `server.away` takes the focus from the window; `server.Notification` is the browser's, none by default.
async function openPage(server) {
`````

NEW:
`````text
// `server.away` takes the focus from the window; `server.Notification` is the browser's, none by default.
// `server.stored` is what the browser's storage holds at the start; the opened page gives that storage back as `stored`.
async function openPage(server) {
`````

## STEP 9
FILE: tests/dashboard_theme.test.cjs (new file)
KIND: write_file
CONTENT has 92 lines and is pure ASCII. The content string ends with `});` and then one newline.

CONTENT:
`````text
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
`````

## STEP 10
Check the result with this one command:

    sha256sum dirtywork/dashboard_assets/app.js tests/dashboard_page.cjs tests/dashboard_theme.test.cjs

It must print exactly these three lines:

    b85551cf33be4ccbef7a0d5cab4d6bcdd0ab9e8a29268b6398fa1c81e77dda19  dirtywork/dashboard_assets/app.js
    62bb90e34df6572f56f652a0f9af468e4a65258991c993bbd2442ba5fc6e4f75  tests/dashboard_page.cjs
    fb8c41978efcc413afb32bd7b9f8e3a988c5864bd605c9aa4090f4d6837428eb  tests/dashboard_theme.test.cjs

When all three match, run `node --test tests/dashboard_theme.test.cjs`. It must report 8 tests and 8 passes. If it does not, change no file and put its output in the finish summary. Then finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When one of the three sha256sum output lines does not match:
- For `tests/dashboard_theme.test.cjs`: run `tail -c 1 tests/dashboard_theme.test.cjs | wc -l`. If that prints 0, only the last newline is missing: run exactly this with the bash tool, which is allowed here although it changes a file: `printf '\n' >> tests/dashboard_theme.test.cjs`. Then check again. Otherwise write the file again with one write_file, character for character from the CONTENT block.
- For the other two files: do not experiment and do not rewrite a block in your own way. Read the file with read_file and compare it with the NEW block of each step for that file, character by character; the usual cause is a dropped or added closing parenthesis, bracket or quote on the last line of a block, a changed indentation, or the middle dot replaced by another character. Correct it with one edit_file and check again.
If the three lines still differ after two corrections, finish and report the three lines you got.
``````

**Run it with:** the invocation in `CLAUDE.md`, with an image that has pytest-xdist and `--verify "python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs && printf '%s\n' 'b85551cf33be4ccbef7a0d5cab4d6bcdd0ab9e8a29268b6398fa1c81e77dda19  dirtywork/dashboard_assets/app.js' '62bb90e34df6572f56f652a0f9af468e4a65258991c993bbd2442ba5fc6e4f75  tests/dashboard_page.cjs' 'fb8c41978efcc413afb32bd7b9f8e3a988c5864bd605c9aa4090f4d6837428eb  tests/dashboard_theme.test.cjs' | sha256sum -c -"`.
