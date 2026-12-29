const assert = require('node:assert/strict');
const path = require('node:path');
const test = require('node:test');

const {ending, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine, filterRuns, counted, whole} =
  require(path.join(__dirname, '../dirtywork/dashboard_assets/presentation.js'));

const ended = status => ({status, activity_state: 'ended'});

test('each stored ending has its words and colour', () => {
  const table = {
    completed: ['Worker finished', 'muted'], verify_failed: ['Check failed', 'danger'],
    export_failed: ['Changes could not be exported', 'danger'], max_turns: ['Stopped at the turn limit', 'warning'],
    timeout: ['Timed out', 'warning'], budget_exceeded: ['Stopped at the disk or file limit', 'warning'],
    context_exhausted: ['Ran out of context', 'warning'], stalled: ['Stopped without progress', 'warning'],
    stuck: ['Stopped on repeated steps', 'warning'], unchanged: ['Ended with no changes', 'warning'],
    interrupted: ['Interrupted', 'warning'], model_error: ['Model or program error', 'danger'],
    sandbox_error: ['Sandbox error', 'danger'], ended: ['Ending not recorded', 'warning'],
    unknown: ['Ending not recorded', 'warning'], bench_error: ['Other ending', 'warning'],
    constructor: ['Other ending', 'warning'],
  };
  for (const [status, [text, tone]] of Object.entries(table)) {
    assert.deepEqual(ending(ended(status)), {text, tone, stored: `Stored status: ${status}`}, status);
  }
  assert.deepEqual(ending(ended()), {text: 'Ending not recorded', tone: 'warning', stored: 'No status stored'});
});

test('a running record is worded by what is known of its process, never by its check', () => {
  const running = activity_state => ending({status: 'running', activity_state});
  assert.deepEqual([running('running').text, running('running').tone], ['Running', 'accent']);
  assert.deepEqual([running('unconfirmed').text, running('unconfirmed').tone], ['Running, not confirmed', 'warning']);
  assert.deepEqual(running('inactive'), {text: 'Interrupted', tone: 'warning', stored: 'Stored status: running (process gone)'});
  assert.equal(ending({...ended('completed'), verify: {passed: false}}).text, 'Worker finished');
});

test('the review label follows verdict, superseded, started, waiting, then demo', () => {
  const run = {activity_state: 'ended', review_eligible: true, needs_review: true};
  const label = extra => { const state = reviewState({...run, ...extra}); return state && [state.text, state.tone]; };
  assert.deepEqual(label({verdict: 'accept', resumed_by: 'b'}), ['Accepted', 'accent']);
  assert.deepEqual(label({verdict: 'reject'}), ['Rejected', 'danger']);
  assert.deepEqual(label({verdict: 'cleanup'}), ['Cleanup', 'muted']);
  assert.deepEqual(label({resumed_by: 'b', review_eligible: false, needs_review: false}), ['Superseded', 'muted']);
  assert.equal(reviewState({...run, resumed_by: 'b'}).stored, 'Resumed by b');
  assert.deepEqual(label({review_in_progress: true, needs_review: false}), ['In review', 'warning']);
  assert.deepEqual(label({}), ['Needs review', 'warning']);
  assert.deepEqual(label({needs_review: false}), ['Benchmark or demo', 'muted']);
  assert.equal(label({review_eligible: false, needs_review: false}), null);
  for (const activity_state of ['running', 'unconfirmed']) assert.equal(label({activity_state, resumed_by: 'b'}), null);
});

// Local times, so the day headings are the reader's own.
const now = new Date(2026, 11, 29, 0, 30);
const at = (...parts) => new Date(...parts).toISOString();
const format = options => date => new Intl.DateTimeFormat(undefined, options).format(date).replace(/\s/g, ' ');
const clock = format({hour: 'numeric', minute: '2-digit'});
const day = format({month: 'short', day: 'numeric'});
const dated = format({month: 'short', day: 'numeric', year: 'numeric'});

test('days are the calendar days of the browser, over midnight and over a new year', () => {
  const late = new Date(2026, 11, 28, 23, 50);
  assert.equal(dayGroup(at(2026, 11, 29, 0, 5), now), 'Today');
  assert.equal(dayGroup(late.toISOString(), now), 'Yesterday');
  assert.equal(dayGroup(at(2026, 11, 27, 23, 59), now), 'Earlier');
  assert.equal(dayGroup(at(2027, 0, 3), now), 'Today');
  assert.equal(dayGroup(at(2026, 11, 31, 23, 0), new Date(2027, 0, 1, 1, 0)), 'Yesterday');
  assert.equal(listWhen(late.toISOString(), now), `Yesterday ${clock(late)}`);
  assert.equal(listWhen(at(2026, 11, 26, 9, 0), now), day(new Date(2026, 11, 26)));
  assert.equal(listWhen(at(2025, 11, 26, 9, 0), now), dated(new Date(2025, 11, 26)));
  assert.equal(startedLine(late.toISOString(), now), `Started ${day(late)}, ${clock(late)}`);
  assert.equal(startedLine(late.toISOString(), new Date(2027, 0, 1)), `Started ${dated(late)}, ${clock(late)}`);
  for (const bad of [null, undefined, '', 'soon']) {
    for (const words of [dayGroup, listWhen, startedLine]) assert.equal(words(bad, now), 'Date not recorded');
  }
});

test('a repository is named by its last folder', () => {
  assert.equal(repositoryName('/projects/atlas/'), 'atlas');
  assert.equal(repositoryName('C:\\work\\beacon'), 'beacon');
  assert.equal(repositoryName('/'), '/');
  for (const none of ['', undefined, null]) assert.equal(repositoryName(none), 'Repository not recorded');
});

const waiting = (slug, extra = {}) => ({slug, task: slug, activity_state: 'ended', review_eligible: true, needs_review: true, ...extra});
const list = [waiting('new-parser'), waiting('open'), waiting('done', {needs_review: false, verdict: 'accept'}),
  waiting('old-docs'), waiting('old-parser')];
const next = (current, filter) => {
  const found = nextToReview(list, current, filter);
  return found && [found.run.slug, found.outside];
};

test('the next run is the next older one waiting, then the newest, then one outside the filter', () => {
  assert.deepEqual(next('open'), ['old-docs', false]);
  assert.deepEqual(next('done', {scope: 'review'}), ['old-docs', false]);
  assert.deepEqual(next('old-parser'), ['new-parser', false]);
  assert.deepEqual(next('gone'), ['new-parser', false]);
  assert.deepEqual(next('open', {query: 'parser'}), ['old-parser', false]);
  assert.deepEqual(next('open', {query: 'open'}), ['old-docs', true]);
  assert.deepEqual(next('open', {scope: 'active'}), ['old-docs', true]);
  assert.equal(nextToReview([list[1], list[2]], 'open'), null);
});

test('the top line counts what runs and what waits', () => {
  const line = (active, awaiting_review, unsure = 0, repository = null) =>
    topLine({active, awaiting_review}, unsure, repository);
  assert.equal(line(0, 0), 'Nothing is running. No run is waiting for review.');
  assert.equal(line(1, 1), '1 run is working. 1 run is waiting for review.');
  assert.equal(line(3, 4, 1), '3 runs are working. 1 run may still be working. 4 runs are waiting for review.');
  assert.equal(line(0, 0, 2), '2 runs may still be working. No run is waiting for review.');
  assert.equal(line(0, 4, 0, '/projects/atlas'), 'Nothing is running in atlas. 4 runs are waiting for review there.');
  assert.equal(line(1, 0, 0, ''), '1 run is working among runs with no recorded repository. No run is waiting for review there.');
});

test('a count of one is said in the singular, and numbers have one format', () => {
  assert.deepEqual([1, 0, 2].map(n => counted(n, 'match', 'matches')), ['1 match', '0 matches', '2 matches']);
  assert.equal(counted(1200, 'run', 'runs'), `${whole.format(1200)} runs`);
});

test('search finds the words a row shows', () => {
  const runs = [
    {slug: 'a', status: 'verify_failed', activity_state: 'ended', review_eligible: true, needs_review: true, repo: '/projects/atlas', started: at(2026, 11, 28, 9, 14)},
    {slug: 'b', status: 'completed', activity_state: 'ended', review_eligible: true, needs_review: false},
  ];
  const found = query => filterRuns(runs, {query, now}).map(run => run.slug);
  assert.deepEqual(found('check failed'), ['a']);
  assert.deepEqual(found('needs review'), ['a']);
  assert.deepEqual(found('Benchmark or demo'), ['b']);
  assert.deepEqual(found(`yesterday ${clock(new Date(2026, 11, 28, 9, 14))}`), ['a']);
  assert.deepEqual(found('date not recorded'), ['b']);
  assert.deepEqual(found('repository not recorded'), ['b']);
});
