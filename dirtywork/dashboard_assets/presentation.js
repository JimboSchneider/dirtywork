(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.DirtyworkPresentation = factory();
})(typeof window !== 'undefined' ? window : globalThis, function () {
  'use strict';

  function taskTitle(task, fallback = 'Untitled run') {
    if (typeof task !== 'string') return fallback;
    let title = '';
    for (const line of task.split(/\r?\n/)) {
      title = line.trim().replace(/^#{1,6}\s+/, '').replace(/^Task:\s*/i, '').trim();
      if (title) break;
    }
    if (!title) return fallback;
    // Sentence punctuation needs following whitespace: internal filename and
    // version periods remain literal task text.
    const sentence = title.match(/^.*?[.!?](?:["')\]]*)?(?=\s+\S)/);
    if (sentence) title = sentence[0];
    const characters = Array.from(title);
    if (characters.length <= 96) return title;
    let preview = characters.slice(0, 95).join('');
    const boundary = preview.search(/\s+\S*$/);
    if (boundary > 0) preview = preview.slice(0, boundary);
    return preview.trimEnd() + '…';
  }

  function needsReview(run) {
    return run.needs_review === true;
  }

  function scopeSnapshot(snapshot, repository = null) {
    if (repository === null) return snapshot;
    const group = (snapshot.repositories || []).find(group => group.repo === repository);
    if (!group) return null;
    // Aggregate from full briefs on the server, never the truncated run previews.
    return {...snapshot,
      runs: snapshot.runs.filter(run => (typeof run.repo === 'string' ? run.repo : '') === repository),
      summary: group.summary, models: group.models, offloading: group.offloading};
  }

  // Stored status -> words and colour. A finished worker is not an accepted result.
  const ENDINGS = {
    completed: ['Worker finished', 'muted'], verify_failed: ['Check failed', 'danger'],
    export_failed: ['Changes could not be exported', 'danger'], max_turns: ['Stopped at the turn limit', 'warning'],
    timeout: ['Timed out', 'warning'], budget_exceeded: ['Stopped at the disk or file limit', 'warning'],
    context_exhausted: ['Ran out of context', 'warning'], stalled: ['Stopped without progress', 'warning'],
    stuck: ['Stopped on repeated steps', 'warning'], unchanged: ['Ended with no changes', 'warning'],
    interrupted: ['Interrupted', 'warning'], model_error: ['Model or program error', 'danger'],
    sandbox_error: ['Sandbox error', 'danger'], ended: ['Ending not recorded', 'warning'],
    unknown: ['Ending not recorded', 'warning'],
  };

  // The run list and the run itself both know these two fields, so they never disagree.
  function ending({status, activity_state}) {
    const words = ([text, tone], note = '') =>
      ({text, tone, stored: status ? `Stored status: ${status}${note}` : 'No status stored'});
    if (activity_state === 'running') return words(['Running', 'accent']);
    if (activity_state === 'unconfirmed') return words(['Running, not confirmed', 'warning']);
    if (activity_state === 'inactive') return words(['Interrupted', 'warning'], ' (process gone)');
    const code = status || 'unknown';
    return words(Object.hasOwn(ENDINGS, code) ? ENDINGS[code] : ['Other ending', 'warning']);
  }

  const VERDICTS = {accept: ['Accepted', 'accent'], reject: ['Rejected', 'danger'], cleanup: ['Cleanup', 'muted']};

  const verdictText = verdict => VERDICTS[verdict][0];

  function reviewState(run) {
    const label = (text, tone, stored) => ({text, tone, stored});
    if (['running', 'unconfirmed'].includes(run.activity_state)) return null;
    if (run.verdict) return label(...VERDICTS[run.verdict], `Stored verdict: ${run.verdict}`);
    if (run.resumed_by) return label('Superseded', 'muted', `Resumed by ${run.resumed_by}`);
    if (run.review_in_progress) return label('In review', 'warning', 'Review timer started, no verdict');
    if (needsReview(run)) return label('Needs review', 'warning', 'No verdict recorded');
    if (run.review_eligible) return label('Benchmark or demo', 'muted', 'No verdict recorded; not counted as waiting');
    return null;
  }

  // Made once: the list formats hundreds of runs on each key press.
  const dateFormat = options => {
    const format = new Intl.DateTimeFormat(undefined, options);
    // Plain spaces, so that a time can be searched for as it is typed.
    return date => format.format(date).replace(/\s/g, ' ');
  };
  const clock = dateFormat({hour: 'numeric', minute: '2-digit'});
  const dayThisYear = dateFormat({month: 'short', day: 'numeric'});
  const dayOtherYear = dateFormat({month: 'short', day: 'numeric', year: 'numeric'});
  const monthDay = (date, now) => (date.getFullYear() === now.getFullYear() ? dayThisYear : dayOtherYear)(date);
  const midnight = date => new Date(date.getFullYear(), date.getMonth(), date.getDate());

  function dayOf(started, now) {
    const date = new Date(started || NaN);
    if (Number.isNaN(date.getTime())) return {group: 'Date not recorded', date: null};
    // Rounded, because a day with a clock change is not 24 hours.
    const ago = Math.round((midnight(now) - midnight(date)) / 86400000);
    return {group: ago <= 0 ? 'Today' : ago === 1 ? 'Yesterday' : 'Earlier', date};
  }

  function dayGroup(started, now = new Date()) {
    return dayOf(started, now).group;
  }

  function listWhen(started, now = new Date()) {
    const {group, date} = dayOf(started, now);
    if (!date) return group;
    return group === 'Earlier' ? monthDay(date, now) : `${group} ${clock(date)}`;
  }

  function startedLine(started, now = new Date()) {
    const {group, date} = dayOf(started, now);
    return date ? `Started ${monthDay(date, now)}, ${clock(date)}` : group;
  }

  function repositoryName(repo) {
    if (typeof repo !== 'string' || !repo) return 'Repository not recorded';
    return repo.split(/[\\/]/).filter(Boolean).pop() || repo;
  }

  // The batches of some runs, in the order of the runs, so newest first for the server's list.
  function batches(runs) {
    const found = new Map();
    for (const {batch, repo} of runs) {
      if (!batch) continue;
      if (!found.has(batch)) found.set(batch, new Set());
      found.get(batch).add(repo || '');
    }
    return [...found].map(([name, repos]) => ({name, repos: [...repos]}));
  }

  function batchLabel({name, repos}, withRepository) {
    if (!withRepository) return name;
    const where = repos.length === 1 ? repositoryName(repos[0]) : counted(repos.length, 'repository', 'repositories');
    return `${name} · ${where}`;
  }

  function filterRuns(runs, {scope = 'all', query = '', batch = '', now = new Date()} = {}) {
    const search = typeof query === 'string' ? query.toLowerCase().trim() : '';
    return runs.filter(run => {
      if (batch && run.batch !== batch) return false;
      if (scope === 'active' && run.activity_state !== 'running') return false;
      if (scope === 'review' && !needsReview(run)) return false;
      if (!search) return true;
      return [run.task, run.slug, run.model, run.repo, run.worktree, run.branch, run.status, run.verdict, run.batch,
        run.task_type && run.task_type.label, ending(run).text, reviewState(run)?.text,
        listWhen(run.started, now), repositoryName(run.repo)]
        .some(value => typeof value === 'string' && value.toLowerCase().includes(search));
    });
  }

  function runCounts(runs) {
    return {all: runs.length,
      active: runs.filter(run => run.activity_state === 'running').length,
      review: runs.filter(needsReview).length};
  }

  // The next older waiting run in the filter, then the newest one; then the same in the chosen batch
  // without the filter; only then outside the batch.
  function nextToReview(runs, current, {scope, query, batch} = {}) {
    const at = runs.findIndex(run => run.slug === current);
    const waiting = list => list.filter(run => run.slug !== current && needsReview(run));
    const pick = list => list.find(run => runs.indexOf(run) > at) || list[0];
    const inside = pick(waiting(filterRuns(runs, {scope, query, batch})));
    const run = inside || pick(waiting(filterRuns(runs, {batch}))) || pick(waiting(runs));
    return run ? {run, outside: !inside} : null;
  }

  const whole = new Intl.NumberFormat(undefined, {maximumFractionDigits: 0});

  function counted(count, one, many) {
    return `${whole.format(count)} ${count === 1 ? one : many}`;
  }

  function outcomeNote({awaiting_review, demos_without_verdict, cleanup, rejected}) {
    return [`${counted(awaiting_review, 'run', 'runs')} waiting for review`,
      `${counted(demos_without_verdict, 'benchmark or demo', 'benchmarks and demos')} without a verdict (not counted as waiting)`,
      counted(cleanup, 'cleanup verdict', 'cleanup verdicts'),
      `${whole.format(rejected)} rejected. Reviewed runs can include failed worker runs.`].join(' · ');
  }

  function topLine({active, awaiting_review}, unconfirmed, repository) {
    const scoped = repository !== null;
    const where = !scoped ? '' : repository ? ` in ${repositoryName(repository)}` : ' among runs with no recorded repository';
    const working = [active && `${counted(active, 'run is', 'runs are')} working${where}.`,
      unconfirmed && `${counted(unconfirmed, 'run', 'runs')} may still be working${where}.`].filter(Boolean);
    const waiting = awaiting_review ? counted(awaiting_review, 'run is', 'runs are') : 'No run is';
    return [...(working.length ? working : [`Nothing is running${where}.`]),
      `${waiting} waiting for review${scoped ? ' there' : ''}.`].join(' ');
  }

  // Join message parts so each one reads as its own sentence.
  function sentences(...parts) {
    return parts.map(part => String(part ?? '').trim()).filter(Boolean)
      .map(part => /[.!?…]$/.test(part) ? part : part + '.').join(' ');
  }

  return {taskTitle, needsReview, ending, verdictText, reviewState, dayGroup, listWhen, startedLine, repositoryName, nextToReview, topLine,
    scopeSnapshot, batches, batchLabel, filterRuns, runCounts, outcomeNote, sentences, counted, whole};
});
