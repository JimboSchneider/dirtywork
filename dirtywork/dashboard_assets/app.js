/* Run evidence is untrusted text: never insert it as HTML. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const root = document.documentElement;
  const state = {allSnapshot: null, snapshot: null, repository: null, selected: null, detail: null, view: 'activity', limit: 8, query: '', busy: false,
    reviewBusy: false, stale: true, opening: null, detailRevision: 0, reviewNotes: new Map(), reviewFeedback: null,
    taskTypeBusy: null, taskTypeFeedback: null};
  const knownThemes = ['ion', 'orchid', 'terminal'];
  const appearances = ['system', 'light', 'dark'];
  const wopr = window.DirtyworkWopr;
  const presentation = window.DirtyworkPresentation;
  let lastWoprRun = null, woprPulseTimer, disconnectTimer, syncIndicatorTimer;
  const woprOn = () => root.dataset.theme === 'wopr';
  function renderWoprRun(run) {
    const active = woprOn();
    const stamp = $('wopr-run-status');
    const text = active ? wopr.statusStamp(run) : '';
    if (stamp.textContent !== text) stamp.textContent = text;
    if (active && wopr.hasNewActivity(lastWoprRun, run) &&
        !matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const panel = $('run-panel');
      clearTimeout(woprPulseTimer);
      panel.classList.remove('wopr-activity-pulse');
      // Restart the single pulse even if new events arrive during its fade.
      void panel.offsetWidth;
      panel.classList.add('wopr-activity-pulse');
      woprPulseTimer = setTimeout(() => panel.classList.remove('wopr-activity-pulse'), 800);
    }
    lastWoprRun = run;
  }
  function disconnectWopr() {
    clearTimeout(disconnectTimer);
    $('wopr-disconnect')?.remove();
    const message = element('div', '', '[ CONNECTION TERMINATED ]');
    message.id = 'wopr-disconnect'; message.setAttribute('role', 'status');
    document.body.append(message);
    disconnectTimer = setTimeout(() => message.remove(), 1500);
    clearTimeout(woprPulseTimer);
    $('run-panel').classList.remove('wopr-activity-pulse');
    renderWoprRun(state.detail);
  }
  const storageKey = key => 'dirtywork.' + key;
  function stored(key) { try { return localStorage.getItem(storageKey(key)); } catch { return null; } }
  function remember(key, value) { try { localStorage.setItem(storageKey(key), value); } catch { /* Private browsing can disable storage. */ } }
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
  let secretBuffer = [], secretLastKey = 0, secretAlertTimer;
  document.addEventListener('keydown', event => {
    if (event.repeat || event.ctrlKey || event.metaKey || event.altKey ||
        event.target.closest('input, textarea, select, [contenteditable]')) {
      secretBuffer = []; return;
    }
    const now = Date.now();
    if (now - secretLastKey > 3000) secretBuffer = [];
    secretLastKey = now;
    secretBuffer.push(event.key);
    secretBuffer = secretBuffer.slice(-secretKeys.length);
    if (!secretKeys.every((key, index) => secretBuffer[index] === key)) return;
    secretBuffer = [];
    offerWopr();
    remember('wopr', 'unlocked');
    chooseTheme('wopr');
    clearTimeout(secretAlertTimer);
    $('secret-theme-status')?.remove();
    const message = document.createElement('div'); message.id = 'secret-theme-status';
    message.setAttribute('role', 'status');
    const panel = document.createElement('div'); panel.className = 'access-panel';
    panel.append(element('span', 'access-code', '[ AUTHENTICATION COMPLETE ]'),
      element('strong', 'access-title', 'ACCESS GRANTED'),
      element('span', 'access-subtitle', 'WOPR ONLINE // SHALL WE PLAY A GAME?'),
      element('span', 'access-countdown'));
    message.append(panel); document.body.append(message);
    secretAlertTimer = setTimeout(() => message.remove(), 3000);
  });
  state.selected = stored('run');
  const savedRepository = stored('repository');
  state.repository = savedRepository?.startsWith('repo:') ? savedRepository.slice(5) : null;
  state.runScope = ['all', 'active', 'review'].includes(stored('runScope')) ? stored('runScope') : 'all';
  state.batch = stored('batch') || '';
  const number = value => value == null ? '—' : presentation.whole.format(value);
  const compactNumber = value => value == null ? '—' : new Intl.NumberFormat(undefined, {notation: 'compact', maximumFractionDigits: 1}).format(value);
  const duration = value => {
    if (value == null) return '—';
    const seconds = Math.floor(value);
    if (seconds < 60) return `${seconds}s`;
    if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
    return `${Math.floor(seconds / 3600)}h ${Math.floor(seconds % 3600 / 60)}m`;
  };
  const words = value => String(value || 'Unknown').replaceAll('_', ' ');
  function element(tag, className, content) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (content != null) node.textContent = content;
    return node;
  }
  function set(id, value) { put($(id), value); }
  // Writing unchanged text would drop the reader's text selection on every refresh.
  function put(node, value) {
    const text = String(value ?? '');
    if (node.textContent !== text) node.textContent = text;
  }
  // Rebuilt rows drop the selection too, so a list is rebuilt only when its data changes.
  function changed(node, data) {
    const signature = JSON.stringify(data);
    if (node.dataset.signature === signature) return false;
    node.dataset.signature = signature;
    return true;
  }
  function replaceRows(id, items, row) {
    const list = $(id);
    if (changed(list, items)) list.replaceChildren(...items.map(row));
  }
  // Children that stay are not moved or made again, for the same reason.
  function keyedChildren(parent, keys, make) {
    const key = node => node.dataset.key || '';
    const wanted = new Set(keys);
    for (const child of [...parent.children]) if (!wanted.has(key(child))) child.remove();
    const kept = new Map([...parent.children].map(child => [key(child), child]));
    return keys.map((name, index) => {
      let node = kept.get(name);
      if (!node) { node = make(index); node.dataset.key = name; }
      if (parent.children[index] !== node) parent.insertBefore(node, parent.children[index] || null);
      return node;
    });
  }
  // A refresh must not undo a choice that is still being made: a select moves before it says `change`.
  // So the page writes its value only when what that stands for (`own`) changed, or when the value
  // read before this refresh (`pending`) is no longer offered.
  function keepChoice(select, {value, own, offered, pending}) {
    if (select.dataset.own !== own || !offered.has(pending)) select.value = value;
    else if (select.value !== pending) select.value = pending;
    select.dataset.own = own;
  }
  function optionFor(value) {
    const node = element('option');
    node.value = value;
    return node;
  }
  // The status words of a run: for its row, its header and its menu entry.
  const statusStates = run => [presentation.reviewState(run), presentation.ending(run)];
  const statusWords = run => statusStates(run).filter(Boolean).map(status => status.text).join(' · ');
  function chips(container, run) {
    const states = statusStates(run);
    if (!changed(container, states)) return;
    container.replaceChildren(...states.map((status, index) => {
      if (!status) return null;
      const node = element('span', index ? 'chip' : 'chip review-chip', status.text);
      node.dataset.tone = status.tone;
      node.title = status.stored;
      return node;
    }).filter(Boolean));
  }
  // Failures are marked from run data, never from the words shown.
  function setTone(id, bad) {
    if (bad) $(id).dataset.tone = 'bad';
    else delete $(id).dataset.tone;
  }
  const explanations = {
    'repository-scope': ['Repository scope', 'Choose a recorded repository to scope runs, token totals, and Outcomes together; search and run filters only narrow the run list.'],
    offloaded: ['Tokens offloaded', 'Recorded worker tokens measure offloaded work, rather than exact token savings.'],
    'accepted-tokens': ['Accepted work', 'Worker tokens used on runs that a reviewer accepted.'],
    coverage: ['Runs with usage', 'Runs with both input and output token counts, out of all saved runs.'],
    'worker-time': ['Worker time', 'Time spent on the selected run, still counting while its worker is active.'],
    turns: ['Turns and tool results', 'The number of model replies and tool results recorded for this run.'],
    verdict: ['Review verdict', 'The recorded review decision, which is separate from the worker finishing.'],
    'review-actions': ['Review actions', 'Accept and Reject save the review outcome, elapsed review time and optional note. Merging, retrying and cleanup are separate steps for you or your AI agent.'],
    'selected-run': ['Selected run', 'The task, model, and results for the run you selected.'],
    verification: ['Verification', 'Whether the run’s configured check passed, if a result was recorded.'],
    tokens: ['Input and output tokens', 'Tokens are pieces of text: input goes to the worker and output comes back.'],
    files: ['Changed files', 'How many files the selected run changed, when that information is available.'],
    timeline: ['Run timeline', 'Worker events share a time scale; review history is shown separately with its recorded times.'],
    stream: ['Activity stream', 'The latest recorded actions and results from the selected run, updated as they arrive.'],
    runs: ['Runs', 'Search your saved runs and select one to inspect its task and results.'],
    acceptance: ['Accepted and reviewed runs', 'Runs accepted by review, out of runs with an accept or reject decision.'],
    'median-worker': ['Median worker time', 'The middle worker duration across ended runs with timing data, including failed runs.'],
    'median-review': ['Median review time', 'The middle recorded review duration for accepted or rejected runs that include review time.'],
    funnel: ['From recorded to accepted', 'Counts of saved runs, completed work, review decisions, and accepted results.'],
    models: ['Worker comparison', 'Recorded outcomes and worker times grouped by model, across different tasks.'],
    'task-type': ['Task type', 'A suggested category based on the full task description; choose another type to correct it, or return to Auto.'],
    'offload-fit': ['Offloading fit', 'Acceptance and measured review effort by task type, with sample counts so repeated or sparsely timed work stays visible.'],
  };
  const help = element('div', 'section-help');
  help.id = 'section-help';
  help.setAttribute('role', 'tooltip');
  help.hidden = true;
  document.body.append(help);
  let helpButton = null;
  let helpPinned = false;
  let helpTimer;
  function positionHelp() {
    if (!helpButton || help.hidden) return;
    const rect = helpButton.getBoundingClientRect();
    const width = help.offsetWidth;
    const height = help.offsetHeight;
    help.style.left = `${Math.max(12, Math.min(rect.left, innerWidth - width - 12))}px`;
    help.style.top = `${Math.max(12, rect.bottom + height + 20 <= innerHeight ? rect.bottom + 8 : rect.top - height - 8)}px`;
  }
  function closeHelp() {
    clearTimeout(helpTimer);
    if (helpButton) {
      helpButton.setAttribute('aria-expanded', 'false');
      helpButton.removeAttribute('aria-describedby');
    }
    help.hidden = true;
    helpButton = null;
    helpPinned = false;
  }
  function showHelp(button) {
    clearTimeout(helpTimer);
    if (helpButton !== button) closeHelp();
    helpButton = button;
    help.textContent = explanations[button.dataset.helpKey][1];
    help.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    button.setAttribute('aria-describedby', help.id);
    positionHelp();
  }
  function leaveHelp() {
    clearTimeout(helpTimer);
    if (!helpPinned && document.activeElement !== helpButton) helpTimer = setTimeout(closeHelp, 160);
  }
  for (const label of document.querySelectorAll('[data-help]')) {
    const key = label.dataset.help;
    if (/^H[1-6]$/.test(label.tagName)) label.setAttribute('aria-label', label.textContent.trim());
    const button = element('button', 'section-info');
    button.type = 'button';
    button.dataset.helpKey = key;
    button.setAttribute('aria-label', `About ${explanations[key][0]}`);
    button.setAttribute('aria-expanded', 'false');
    button.setAttribute('aria-controls', help.id);
    const icon = element('span', '', 'i');
    icon.setAttribute('aria-hidden', 'true');
    button.append(icon);
    label.append(button);
    button.addEventListener('mouseenter', () => showHelp(button));
    button.addEventListener('mouseleave', leaveHelp);
    button.addEventListener('focus', () => showHelp(button));
    button.addEventListener('blur', closeHelp);
    button.addEventListener('click', () => {
      if (helpButton === button && helpPinned) closeHelp();
      else { showHelp(button); helpPinned = true; }
    });
  }
  help.addEventListener('mouseenter', () => clearTimeout(helpTimer));
  help.addEventListener('mouseleave', leaveHelp);
  document.addEventListener('keydown', event => { if (event.key === 'Escape') closeHelp(); });
  document.addEventListener('pointerdown', event => {
    if (!event.target.closest('.section-info') && !help.contains(event.target)) closeHelp();
  });
  document.addEventListener('scroll', closeHelp, true);
  window.addEventListener('resize', closeHelp);
  function tab(name, focus = false) {
    closeHelp();
    state.view = name;
    for (const key of ['activity', 'outcomes']) {
      const active = key === name;
      $(key + '-view').hidden = !active;
      $(key + '-tab').setAttribute('aria-selected', String(active));
      $(key + '-tab').tabIndex = active ? 0 : -1;
      if (active && focus) $(key + '-tab').focus();
    }
    remember('view', name);
  }
  for (const name of ['activity', 'outcomes']) {
    $(name + '-tab').addEventListener('click', () => tab(name));
    $(name + '-tab').addEventListener('keydown', event => {
      if (['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) {
        event.preventDefault();
        tab(event.key === 'Home' ? 'activity' : event.key === 'End' ? 'outcomes' : state.view === 'activity' ? 'outcomes' : 'activity', true);
      }
    });
  }
  tab(stored('view') === 'outcomes' ? 'outcomes' : 'activity');
  async function api(path) {
    // `lost` marks the failures where no answer arrived from the dashboard.
    const lost = error => { throw Object.assign(error, {lost: true}); };
    const response = await fetch(path, {cache: 'no-store', signal: AbortSignal.timeout(15000)}).catch(lost);
    if (!response.ok) {
      const payload = await response.json().catch(() => null);
      throw new Error(payload?.error || `Run records request failed (${response.status}).`);
    }
    return response.json().catch(error => { if (error.name === 'SyntaxError') throw error; lost(error); });
  }
  const lostContact = 'Lost contact with the dashboard. Start it again with: dirtywork dashboard. This page reconnects by itself.';
  function showError(error, advice) {
    set('error', error.lost ? lostContact : presentation.sentences(error.message, advice));
    $('error').title = error.lost ? error.message : '';
    $('error').hidden = false;
  }
  function renderTaskType(run) {
    const select = $('task-type');
    const options = state.snapshot?.task_type_options || [];
    const signature = JSON.stringify(options);
    if (select.dataset.signature !== signature) {
      const automatic = element('option', '', 'Use automatic suggestion');
      automatic.value = '';
      select.replaceChildren(automatic, ...options.map(type => {
        const option = element('option', '', type.label); option.value = type.id; return option;
      }));
      select.dataset.signature = signature;
    }
    const manual = run.task_type?.source === 'manual';
    select.children[0].textContent = manual ? 'Use automatic suggestion' : `Auto · ${run.task_type?.label || 'Other / unclear'}`;
    if (state.taskTypeBusy !== run.slug) select.value = manual ? run.task_type.id : '';
    select.disabled = Boolean(state.taskTypeBusy) || state.reviewBusy || !options.length;
    set('task-type-source', manual ? 'Set by you.' : 'Suggested from the task description.');
    const feedback = state.taskTypeFeedback?.slug === run.slug ? state.taskTypeFeedback : null;
    set('task-type-feedback', feedback?.message || '');
    $('task-type-feedback').classList.toggle('review-error', Boolean(feedback?.error));
  }
  async function performTaskType() {
    if (state.taskTypeBusy || state.reviewBusy || !state.detail || state.detail.slug !== state.selected) return;
    const slug = state.selected, token = state.snapshot?.csrf_token;
    if (!token) return;
    const taskType = $('task-type').value || null;
    const revision = ++state.detailRevision;
    state.taskTypeBusy = slug;
    state.taskTypeFeedback = {slug, message: 'Saving task type…', error: false};
    renderTaskType(state.detail);
    renderReviewControls(state.detail);
    try {
      const response = await fetch('/api/runs/' + encodeURIComponent(slug) + '/task-type', {
        method: 'POST', headers: {'Content-Type': 'application/json', 'X-Dirtywork-CSRF': token},
        body: JSON.stringify({task_type: taskType}), signal: AbortSignal.timeout(15000),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Could not save the task type.');
      state.taskTypeFeedback = {slug, message: taskType ? 'Task type saved.' : 'Automatic suggestion restored.', error: false};
      if (state.selected === slug && state.detailRevision === revision) {
        state.detail = payload.run; renderDetail(payload.run);
      }
    } catch (error) {
      state.taskTypeFeedback = {slug, message: presentation.sentences(error.message, 'Refresh to check the saved type before retrying.'), error: true};
    } finally {
      state.detailRevision++;
      state.taskTypeBusy = null;
      if (state.detail?.slug === state.selected) { renderTaskType(state.detail); renderReviewControls(state.detail); }
      refresh();
    }
  }
  $('task-type').addEventListener('change', performTaskType);
  // Unsaved review notes: memory first, copied to session storage so a reload keeps them.
  const noteKey = slug => storageKey('note.' + slug);
  function noteDraft(slug) {
    if (state.reviewNotes.has(slug)) return state.reviewNotes.get(slug);
    try { return sessionStorage.getItem(noteKey(slug)) || ''; } catch { return ''; }
  }
  function keepNoteDraft(slug, text) {
    state.reviewNotes.set(slug, text);
    try {
      if (text) sessionStorage.setItem(noteKey(slug), text);
      else sessionStorage.removeItem(noteKey(slug));
    } catch { /* Blocked or full storage leaves the copy in memory. */ }
  }
  // The server's count, carried on by this browser's clock until the next read.
  function renderElapsed(run) {
    if (state.timer?.run !== run) state.timer = {run, at: Date.now()};
    const time = duration(run.review_elapsed_s + (Date.now() - state.timer.at) / 1000);
    set('review-timer', time);
    set('verdict-note', `${time} so far`);
  }
  const noteShown = () => $('note-toggle').getAttribute('aria-expanded') === 'true';
  function showNote(open) {
    $('note-toggle').setAttribute('aria-expanded', String(open));
    set('note-toggle', open ? 'Hide note' : $('review-panel').classList.contains('review-slim') ? 'Add note' : 'Add a review note (optional)');
    $('note-field').hidden = !open || $('review-form').hidden;
  }
  const focusQuietly = node => node.focus({preventScroll: true});
  // How the server holds a note does not decide whether it was saved: outer space aside.
  const sameNote = (one, other) => String(one ?? '').trim() === String(other ?? '').trim();
  const nextRun = run => presentation.nextToReview(state.snapshot.runs, run.slug,
    {scope: state.runScope, query: state.query, batch: state.batch});
  // Where the keyboard goes once a review control is gone: never to Accept.
  function focusAfterReview() {
    focusQuietly($(!$('review-timer').hidden ? 'review-timer' : !$('next-review').hidden ? 'next-review' : 'review-summary-title'));
  }
  // A control that goes away must not take the keyboard with it. `held` had the focus before the
  // page changed: a browser drops the focus of a hidden control at once. A save under way moves it itself.
  function keepKeyboard(held) {
    if (!state.reviewBusy && !state.taskTypeBusy && (held?.hidden || held?.disabled) &&
        ['start-review', 'accept-review', 'reject-review', 'review-timer', 'next-review'].includes(held.id)) focusAfterReview();
  }
  function renderNextButton(run = state.detail) {
    const held = document.activeElement;
    const settled = Boolean(run?.verdict);
    const next = settled ? nextRun(run) : null;
    $('next-review').hidden = !next;
    $('next-none').hidden = !settled || Boolean(next);
    set('next-review', next?.outside ? 'Next run outside this filter' : 'Next run to review');
    set('next-none', `Nothing left to review${state.repository === null ? '' : ' in this repository'}.`);
    // Without a rendered run the next one is on its way.
    if (run) keepKeyboard(held);
  }
  function renderReviewControls(run) {
    const held = document.activeElement;
    $('repository').disabled = state.reviewBusy || Boolean(state.taskTypeBusy);
    const settled = Boolean(run.verdict);
    const eligible = Boolean(!settled && run.review_eligible && !run.resumed_by);
    const running = eligible && Boolean(run.review_in_progress);
    const panel = $('review-panel');
    // A typed note is dropped only once the server holds it.
    const draft = noteDraft(run.slug);
    const unsaved = settled && !sameNote(draft, '') && !sameNote(draft, run.note);
    // The row follows the page while the timer runs, and stays with it after the decision.
    const following = running || (settled && panel.dataset.slug === run.slug && panel.classList.contains('review-following'));
    panel.dataset.slug = run.slug;
    for (const [state, on] of [['actionable', eligible], ['following', following], ['slim', running], ['settled', settled]]) {
      panel.classList.toggle('review-' + state, on);
    }
    $('review-form').hidden = !eligible;
    $('review-hint').hidden = !eligible;
    $('review-summary').hidden = eligible;
    let hint = eligible ? 'Start review to begin timing' : '';
    if (settled) {
      const time = run.review_seconds != null ? `review time ${duration(run.review_seconds)}` : 'review time not recorded';
      set('review-summary-title', `${presentation.verdictText(run.verdict)} · ${time}`);
      // The following row stays small; the saved note is also under the activity.
      set('review-summary-note', following ? '' : run.note);
    } else if (run.resumed_by) {
      set('review-summary-title', 'Superseded');
      set('review-summary-note', `Continued in ${run.resumed_by}. Review the latest run.`);
      hint = `Superseded by ${run.resumed_by}`;
    } else if (!eligible) {
      // Only a worker that may still be working is waited for.
      const notReady = note => ['Not ready to review yet', note, 'Wait for the worker to finish'];
      const [title, note, waiting] = {
        running: notReady('The worker is still running. Review will be available when it finishes.'),
        unconfirmed: notReady('Wait for the worker to finish before starting review.'),
        ended: ['Nothing to review', 'The worker never started.', ''],
      }[run.activity_state] || ['Not open for review', 'No ending is recorded for this run.', ''];
      set('review-summary-title', title);
      set('review-summary-note', note);
      hint = waiting;
    }
    const locked = state.reviewBusy || Boolean(state.taskTypeBusy) || !eligible;
    $('start-review').hidden = running;
    $('start-review').disabled = locked || running;
    $('accept-review').disabled = locked || !running;
    $('reject-review').disabled = locked || !running;
    $('review-timer').hidden = !running;
    if (running) renderElapsed(run);
    renderNextButton(run);
    keepKeyboard(held);
    // A note that was not saved stays in sight under the result, to read and copy.
    $('review-note').readOnly = settled;
    $('review-note').disabled = !settled && (state.reviewBusy || !eligible);
    if (settled) {
      if (!unsaved) keepNoteDraft(run.slug, '');
      const note = unsaved ? draft : run.note || '';
      if ($('review-note').value !== note) $('review-note').value = note;
      $('review-note').dataset.slug = run.slug;
      showNote(false);
      $('note-field').hidden = !unsaved;
    } else if ($('review-note').dataset.slug !== run.slug) {
      $('review-note').value = draft;
      $('review-note').dataset.slug = run.slug;
      // A restored note is sent with the decision, so it must be in sight.
      showNote(Boolean($('review-note').value));
    } else showNote(noteShown());
    set('review-controls-state', hint);
    let feedback = state.reviewFeedback?.slug === run.slug ? state.reviewFeedback : null;
    if (settled && feedback?.error) {
      // "Not confirmed" is out of date: either this decision was saved, or another one stands.
      // An empty note leaves a note recorded earlier in place.
      const saved = run.verdict === feedback.action && (!feedback.note || sameNote(run.note, feedback.note));
      feedback = saved ? null : {message: 'This run already has a verdict.', error: true};
    } else if (feedback?.error && feedback.action === 'start' && run.review_in_progress) feedback = null;
    if (unsaved) feedback = {message: 'This run already has a verdict. Your note was not saved.', error: true};
    set('review-feedback', feedback?.message);
    $('review-feedback').classList.toggle('review-error', Boolean(feedback?.error));
  }
  $('review-note').addEventListener('input', () => {
    if (state.selected) keepNoteDraft(state.selected, $('review-note').value);
  });
  $('note-toggle').addEventListener('click', () => {
    showNote(!noteShown());
    if (noteShown()) focusQuietly($('review-note'));
  });
  async function performReview(action) {
    if (state.reviewBusy || state.taskTypeBusy || !state.detail || state.detail.slug !== state.selected) return;
    const slug = state.selected;
    const token = state.snapshot?.csrf_token;
    if (!token) return;
    const note = noteDraft(slug);
    const pressed = $(action + '-review');
    const held = document.activeElement === pressed; // disabling it drops the focus
    let saved = false;
    state.reviewBusy = true;
    const revision = ++state.detailRevision;
    state.reviewFeedback = {slug, message: 'Saving…', error: false};
    renderReviewControls(state.detail);
    renderTaskType(state.detail);
    try {
      const response = await fetch('/api/runs/' + encodeURIComponent(slug) + '/review', {
        method: 'POST', headers: {'Content-Type': 'application/json', 'X-Dirtywork-CSRF': token},
        body: JSON.stringify({action, note}),
        signal: AbortSignal.timeout(15000),
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.error || 'Could not save the review.');
      saved = true;
      state.reviewFeedback = {slug, message: action === 'start' ? 'Review started. The timer is running.' : `${action === 'accept' ? 'Accepted' : 'Rejected'}. Decision and review time saved.`, error: false};
      if (state.selected === slug && state.detailRevision === revision) { state.detail = payload.run; renderDetail(payload.run); }
    } catch (error) {
      state.reviewFeedback = {slug, action, note, message: presentation.sentences(error.message, 'Not confirmed.',
        note && 'Your note is still here.', 'The page checks again by itself; look at the status before you try again.'), error: true};
    } finally {
      state.reviewBusy = false;
      if (state.detail?.slug === state.selected) { renderReviewControls(state.detail); renderTaskType(state.detail); }
      // Never to Accept: after Start Review a second Enter must decide nothing.
      if (held && state.selected === slug && [document.body, pressed].includes(document.activeElement)) {
        if (saved) focusAfterReview();
        else focusQuietly(pressed);
      }
      refresh();
    }
  }
  $('start-review').addEventListener('click', () => performReview('start'));
  $('accept-review').addEventListener('click', () => performReview('accept'));
  $('reject-review').addEventListener('click', () => performReview('reject'));
  // An opened run starts at its title once it is rendered. Opened for review, it also gets the
  // keyboard on Start Review or on a running timer. Never on Accept, where Enter would decide.
  function showOpened() {
    const run = state.detail;
    if (!run || state.opening?.slug !== run.slug) return;
    const {focus} = state.opening;
    state.opening = null;
    $('run-task').scrollIntoView({block: 'start'});
    if (focus) focusQuietly($(run.review_in_progress ? 'review-timer' : 'start-review'));
  }
  // It never starts the timer.
  function openRun(slug, focus) {
    tab('activity');
    selectRun(slug, {slug, focus});
    showOpened();
  }
  $('next-review').addEventListener('click', () => {
    const next = nextRun(state.detail);
    if (next) openRun(next.run.slug, true);
  });
  setInterval(() => {
    if (state.detail?.review_in_progress && !state.stale) renderElapsed(state.detail);
  }, 1000);
  // The following row must not cover the control that has the focus.
  document.addEventListener('focusin', event => {
    const box = $('review-panel');
    if (!event.target.matches(':focus-visible') || box.contains(event.target) || !box.classList.contains('review-following')) return;
    requestAnimationFrame(() => {
      if (getComputedStyle(box).position !== 'sticky') return;
      const target = event.target.getBoundingClientRect(), cover = box.getBoundingClientRect();
      if (target.top < cover.bottom && target.bottom > cover.top && target.left < cover.right && target.right > cover.left) {
        scrollBy(0, target.top - cover.bottom - 12);
      }
    });
  });
  // Notifications cover all repositories, so a clicked run can be outside the chosen one.
  function openNotified(slug) {
    const listed = snapshot => snapshot.runs.some(run => run.slug === slug);
    if (!listed(state.snapshot) && listed(state.allSnapshot)) {
      $('repository').value = '';
      repositoryChosen();
    }
    // Still unlisted: the run was removed, or a save under way refused the change of repository.
    if (!listed(state.snapshot)) return;
    leaveBatch(slug);
    openRun(slug, false);
  }
  const attention = window.DirtyworkAttention.connect({document, window, stored, remember, storageKey, open: openNotified, check: () => refresh()});
  function renderRepositoryScope() {
    const select = $('repository');
    const value = state.repository === null ? '' : 'repo:' + state.repository;
    const choiceBeforePoll = select.value;
    const groups = state.allSnapshot.repositories || [];
    const keys = new Set(['', ...groups.map(group => 'repo:' + group.repo)]);
    for (const option of [...select.children]) if (!keys.has(option.value)) option.remove();
    let previous = [...select.children].find(option => option.value === '');
    if (!previous) {
      previous = element('option', '', 'All repositories'); previous.value = '';
      select.insertBefore(previous, select.firstChild);
    }
    for (const group of groups) {
      const key = 'repo:' + group.repo;
      let option = [...select.children].find(option => option.value === key);
      if (!option) { option = element('option'); option.value = key; }
      const text = `${group.repo || presentation.repositoryName()} · ${presentation.counted(group.summary.total, 'run', 'runs')}`;
      if (option.textContent !== text) option.textContent = text;
      if (previous.nextSibling !== option) select.insertBefore(option, previous.nextSibling);
      previous = option;
    }
    keepChoice(select, {value, own: value, offered: keys, pending: choiceBeforePoll});
    select.disabled = state.reviewBusy || Boolean(state.taskTypeBusy);
    const all = state.repository === null;
    const scope = all ? 'All repositories' : 'This repository';
    const context = all ? 'All repositories' : `Repository: ${state.repository || 'Not recorded'}`;
    const total = state.snapshot.summary.total;
    const description = `${state.repositoryNotice || ''}${context} · ${presentation.counted(total, 'recorded run', 'recorded runs')}`;
    set('repository-context', description);
    set('token-scope', `Lifetime · ${scope.toLowerCase()} · including demos`);
    set('outcomes-scope', `${scope} · all runs, including demos`);
    set('funnel-scope', `${scope} · including demos`);
    set('models-scope', `${scope} · including demos`);
    set('fit-scope', `Real work only · ${scope.toLowerCase()}`);
  }
  // Only after a refresh that succeeded does the page know what is running.
  function renderTopLine() {
    const {runs, summary} = state.snapshot;
    $('next-line').hidden = state.stale || !runs.length;
    const unconfirmed = runs.filter(run => run.activity_state === 'unconfirmed').length;
    set('next-text', presentation.topLine(summary, unconfirmed, state.repository));
    $('review-newest').hidden = !summary.awaiting_review;
  }
  // The run's panel, or what stands in for it while the run is on the way.
  function showPanel(ready) {
    $('run-panel').hidden = !ready;
    $('run-loading').hidden = ready || !state.selected;
    if (ready) return;
    state.detail = null;
    for (const id of ['start-review', 'accept-review', 'reject-review', 'review-note', 'task-type']) $(id).disabled = true;
    renderWoprRun(null);
    set('run-task', 'Loading selected run…');
  }
  function applyRepositoryScope() {
    if (!state.allSnapshot) return;
    let snapshot = presentation.scopeSnapshot(state.allSnapshot, state.repository);
    if (!snapshot) {
      state.repository = null;
      state.repositoryNotice = 'Saved repository is no longer available; showing all repositories. ';
      remember('repository', '');
      chooseBatch('');
      state.detailRevision++;
      snapshot = state.allSnapshot;
    }
    state.snapshot = snapshot;
    if (!snapshot.runs.some(run => run.slug === state.selected)) {
      const inBatch = presentation.filterRuns(snapshot.runs, {batch: state.batch});
      const from = inBatch.length ? inBatch : snapshot.runs;
      state.selected = (from.find(run => run.activity_state === 'running') || from[0])?.slug || null;
      state.detail = null;
      state.opening = null;
      state.detailRevision++;
      remember('run', state.selected || '');
    }
    const hasDetail = state.detail?.slug === state.selected && Boolean(state.selected) &&
      (state.repository === null || (state.detail.repo || '') === state.repository);
    showPanel(hasDetail);
    $('empty').hidden = snapshot.runs.length > 0;
    renderRepositoryScope();
    renderBatches();
    renderList();
    renderOutcomes();
    renderTopLine();
    const summary = snapshot.summary;
    const connection = `Live · ${number(summary.active)} active · ${summary.reviewing ? number(summary.reviewing) + ' in review · ' : ''}${number(summary.total)} recorded`;
    if (!state.stale) set('connection', connection);
  }
  function repositoryChosen() {
    if (state.reviewBusy || state.taskTypeBusy) {
      $('repository').value = state.repository === null ? '' : 'repo:' + state.repository;
      return;
    }
    const value = $('repository').value;
    state.repository = value.startsWith('repo:') ? value.slice(5) : null;
    state.repositoryNotice = '';
    state.detailRevision++;
    state.limit = 8;
    chooseBatch('');
    remember('repository', value);
    applyRepositoryScope();
    loadDetail();
  }
  $('repository').addEventListener('change', repositoryChosen);
  // The repository decides which runs; the filter and the search do not.
  $('review-newest').addEventListener('click', () => {
    const [newest] = presentation.filterRuns(state.snapshot.runs, {scope: 'review'});
    if (!newest) return;
    leaveBatch(newest.slug);
    openRun(newest.slug, true);
  });
  // A pending open belongs to one selection, so each call replaces it.
  function selectRun(slug, opening = null) {
    state.opening = opening;
    if (state.selected === slug) return;
    state.selected = slug;
    state.detail = null;
    state.detailRevision++;
    $('review-panel').classList.remove('review-following');
    remember('run', slug);
    renderList();
    showPanel(false);
    loadDetail();
  }
  function chooseBatch(name) {
    state.batch = name;
    remember('batch', name);
  }
  function showBatch(name) {
    chooseBatch(name);
    state.limit = 8;
    renderBatches();
    renderList();
  }
  // A run opened from elsewhere must not be left out of the list by the chosen batch.
  function leaveBatch(slug) {
    if (state.batch && state.snapshot.runs.find(run => run.slug === slug)?.batch !== state.batch) showBatch('');
  }
  function renderBatches() {
    const found = presentation.batches(state.snapshot.runs);
    if (state.batch && !found.some(batch => batch.name === state.batch)) chooseBatch('');
    const select = $('batch');
    const names = ['', ...found.map(batch => batch.name)];
    const labels = ['All runs', ...found.map(batch => presentation.batchLabel(batch, state.repository === null))];
    const pending = select.value;
    keyedChildren(select, names, index => optionFor(names[index])).forEach((node, index) => put(node, labels[index]));
    keepChoice(select, {value: state.batch, own: state.batch, offered: new Set(names), pending});
    // A long name is cut in the closed select.
    select.title = labels[names.indexOf(state.batch)];
    $('batch-control').hidden = !found.length;
  }
  $('batch').addEventListener('change', () => showBatch($('batch').value));
  function renderList() {
    const allRuns = state.snapshot.runs;
    const {batch} = state;
    const runs = presentation.filterRuns(allRuns, {scope: state.runScope, query: state.query, batch});
    const counts = presentation.runCounts(presentation.filterRuns(allRuns, {batch}));
    for (const scope of ['all', 'active', 'review']) {
      set('filter-count-' + scope, number(counts[scope]));
      $('filter-' + scope).setAttribute('aria-pressed', String(scope === state.runScope));
    }
    set('run-count', presentation.counted(runs.length, ...(state.query ? ['match', 'matches'] : ['run', 'runs'])));
    renderNextButton();
    const jump = $('run-jump');
    const choiceBeforePoll = jump.value;
    const jumpKeys = new Set(['', ...runs.map(run => run.slug)]);
    const days = byDay(runs);
    const [prompt, ...groups] = keyedChildren(jump, ['', ...days.map(([day]) => 'day:' + day)],
      index => index ? element('optgroup') : optionFor(''));
    // The page ships this entry as "Loading runs…".
    put(prompt, 'Select a run…');
    days.forEach(([day, dayRuns], group) => {
      groups[group].label = day;
      keyedChildren(groups[group], dayRuns.map(run => run.slug), index => optionFor(dayRuns[index].slug))
        .forEach((node, index) => {
          const run = dayRuns[index];
          put(node, `${presentation.listWhen(run.started)} · ${presentation.taskTitle(run.task, run.slug)} · ${statusWords(run)} · ${run.slug}`);
        });
    });
    const selectedInScope = runs.some(run => run.slug === state.selected);
    keepChoice(jump, {value: selectedInScope ? state.selected : '', offered: jumpKeys, pending: choiceBeforePoll,
      own: JSON.stringify([state.repository, state.runScope, state.query, batch, state.selected])});
    jump.disabled = !runs.length;
    // All of today and yesterday is listed, and a selected run further down in its place.
    const recent = new Set(days.filter(([day]) => day === 'Today' || day === 'Yesterday').flatMap(([, dayRuns]) => dayRuns));
    const listed = new Set(runs.filter((run, index) => index < state.limit || recent.has(run)));
    const shown = byDay(runs.filter(run => listed.has(run) || run.slug === state.selected));
    const rows = shown.flatMap(([day, dayRuns]) => [day, ...dayRuns]);
    keyedChildren($('run-list'), rows.map(row => typeof row === 'string' ? 'day:' + row : row.slug),
      index => typeof rows[index] === 'string' ? dayHeading(rows[index]) : runRow(rows[index].slug))
      .forEach((node, index) => { if (typeof rows[index] !== 'string') fillRow(node, rows[index]); });
    $('more-runs').dataset.listed = listed.size;
    $('more-runs').hidden = rows.length - shown.length >= runs.length;
    $('no-matches').hidden = runs.length > 0 && selectedInScope;
    set('no-matches', runs.length ? 'Choose a run from this filter. Your current selection is unchanged.'
      : state.query ? 'No runs match this search in the selected filter.'
      : state.runScope === 'active' ? `No active workers ${batch ? 'in this batch ' : ''}right now.`
      : state.runScope === 'review' ? `No runs ${batch ? 'of this batch ' : ''}are waiting for review.` : 'No saved runs yet.');
  }
  // Days in the order of the runs: [[heading, runs], …].
  function byDay(runs) {
    const now = new Date(), days = new Map();
    for (const run of runs) {
      const day = presentation.dayGroup(run.started, now);
      if (!days.has(day)) days.set(day, []);
      days.get(day).push(run);
    }
    return [...days];
  }
  function dayHeading(day) {
    const heading = element('h4', 'day-heading', day);
    heading.setAttribute('aria-level', '3');
    return heading;
  }
  function runRow(slug) {
    const button = element('button', 'run-choice');
    button.type = 'button';
    button.dataset.slug = slug;
    button.append(...['title', 'meta', 'state', 'model'].map(part => element('span', 'run-choice-' + part)));
    button.addEventListener('click', () => selectRun(slug));
    return button;
  }
  function fillRow(button, run) {
    button.setAttribute('aria-pressed', String(run.slug === state.selected));
    const [title, meta, status, model] = button.children;
    put(title, presentation.taskTitle(run.task, run.slug));
    put(meta, `${presentation.listWhen(run.started)} · ${duration(run.duration_s)}`);
    chips(status, run);
    put(model, `${run.model || 'Unknown model'} · ${presentation.repositoryName(run.repo)}`);
    button.title = [run.slug, run.repo, run.worktree, run.branch].filter(Boolean).join('\n');
  }
  for (const scope of ['all', 'active', 'review']) $('filter-' + scope).addEventListener('click', () => {
    state.runScope = scope; state.limit = 8;
    remember('runScope', scope);
    if (state.snapshot) renderList();
  });
  $('run-jump').addEventListener('change', () => { if ($('run-jump').value) selectRun($('run-jump').value); });
  $('run-search').addEventListener('input', () => {
    state.query = $('run-search').value.trim().toLowerCase();
    state.limit = 8;
    if (state.snapshot) renderList();
  });
  $('more-runs').addEventListener('click', () => { state.limit = Number($('more-runs').dataset.listed) + 20; renderList(); });
  const timelineLanes = [['lifecycle', 'Run'], ['model', 'Model'], ['tools', 'Tools'], ['harness', 'Harness'], ['verify', 'Verify']];
  const timelineNodes = new Map();
  let timelineSlug = null;
  let timelineSelection = null;
  function timelineRecordedTime(point, run) {
    let stamp = typeof point.ts === 'string' ? Date.parse(point.ts) : NaN;
    if (!Number.isFinite(stamp) && run.timeline?.origin === 'run start' &&
        typeof run.started === 'string' && Number.isFinite(point.at_s)) {
      stamp = Date.parse(run.started) + point.at_s * 1000;
    }
    const date = new Date(stamp);
    if (Number.isFinite(date.getTime())) {
      return {stamp, label: date.toLocaleString(undefined, {year: 'numeric', month: 'short', day: 'numeric',
        hour: 'numeric', minute: '2-digit', second: '2-digit', timeZoneName: 'short'})};
    }
    if (!Number.isFinite(point.at_s) || point.at_s < 0) return null;
    const seconds = point.at_s.toLocaleString(undefined, {maximumFractionDigits: 6});
    return {stamp: null, label: `${seconds}s after ${run.timeline?.origin || 'the recorded origin'}`};
  }
  function selectTimelineEvent(key) {
    timelineSelection = key;
    for (const [id, node] of timelineNodes) node.setAttribute('aria-pressed', String(id === key));
    set('timeline-selection', timelineNodes.get(key).getAttribute('aria-label'));
  }
  function renderTimeline(run) {
    const chart = $('timeline-chart');
    const history = $('review-events');
    if (timelineSlug !== run.slug) {
      timelineSlug = run.slug;
      timelineSelection = null;
      timelineNodes.clear();
      chart.replaceChildren();
      history.replaceChildren();
      set('timeline-selection', 'Select an event for its recorded time.');
    }
    const timeline = run.timeline;
    const points = timeline?.points || [];
    const workerPoints = points.filter(point => timelineLanes.some(([lane]) => lane === point.lane) &&
      Number.isFinite(point.at_s) && point.at_s >= 0);
    const reviewPoints = points.filter(point => point.lane === 'review')
      .map(point => ({point, time: timelineRecordedTime(point, run)})).filter(event => event.time)
      .sort((a, b) => a.time.stamp != null && b.time.stamp != null
        ? a.time.stamp - b.time.stamp : (a.point.at_s || 0) - (b.point.at_s || 0));
    const wanted = new Set([...workerPoints, ...reviewPoints.map(event => event.point)]
      .map(point => String(point.sequence)));
    for (const [key, button] of timelineNodes) {
      if (!wanted.has(key)) { button.remove(); timelineNodes.delete(key); }
    }
    if (!workerPoints.length) {
      if (!chart.querySelector('.timeline-empty')) {
        chart.replaceChildren(element('p', 'timeline-empty', 'No timestamped worker events recorded yet.'));
      }
    } else {
      if (!chart.querySelector('.timeline-axis')) {
        chart.replaceChildren(element('div', 'timeline-axis'));
        for (const [lane, label] of timelineLanes) {
          const row = element('div', 'timeline-lane');
          const track = element('div', 'timeline-track');
          track.dataset.lane = lane;
          row.append(element('span', 'timeline-lane-label', label), track);
          chart.append(row);
        }
      }
      const extent = Math.max(Number.isFinite(timeline.elapsed_s) ? timeline.elapsed_s : 0,
        ...workerPoints.map(point => point.at_s), 1);
      const axis = chart.querySelector('.timeline-axis');
      if (!axis.children.length) axis.append(...[0, 0.5, 1].map(() => element('span')));
      [0, 0.5, 1].forEach((fraction, index) => {
        const value = duration(extent * fraction);
        if (axis.children[index].textContent !== value) axis.children[index].textContent = value;
      });
      for (const point of workerPoints) {
        const key = String(point.sequence);
        let marker = timelineNodes.get(key);
        if (!marker) {
          marker = element('button', 'timeline-marker');
          marker.type = 'button';
          marker.dataset.lane = point.lane;
          marker.addEventListener('click', () => selectTimelineEvent(key));
          chart.querySelector(`[data-lane="${point.lane}"]`).append(marker);
          timelineNodes.set(key, marker);
        }
        marker.style.left = `${Math.min(100, point.at_s / extent * 100)}%`;
        marker.dataset.outcome = point.outcome;
        const seconds = point.at_s.toLocaleString(undefined, {maximumFractionDigits: 2});
        marker.setAttribute('aria-label', `${point.label} · ${seconds}s after ${timeline.origin}${point.outcome === 'failed' ? ' · failed or blocked' : ''}`);
        marker.setAttribute('aria-pressed', String(key === timelineSelection));
      }
    }
    $('review-history').hidden = !reviewPoints.length;
    let previous = null;
    for (const {point, time} of reviewPoints) {
      const key = String(point.sequence);
      let button = timelineNodes.get(key);
      if (!button) {
        button = element('button', 'review-event');
        button.type = 'button';
        button.append(element('span', 'review-event-label'), element('span', 'review-event-time'));
        button.addEventListener('click', () => selectTimelineEvent(key));
        timelineNodes.set(key, button);
      }
      button.dataset.outcome = point.outcome;
      if (button.children[0].textContent !== point.label) button.children[0].textContent = point.label;
      if (button.children[1].textContent !== time.label) button.children[1].textContent = time.label;
      button.setAttribute('aria-label', `${point.label} · ${time.label}`);
      button.setAttribute('aria-pressed', String(key === timelineSelection));
      const next = previous ? previous.nextSibling : history.firstChild;
      if (next !== button) history.insertBefore(button, next);
      previous = button;
    }
    if (timelineSelection && !wanted.has(timelineSelection)) {
      timelineSelection = null;
      set('timeline-selection', 'Selected event is outside the retained timeline.');
    } else if (timelineSelection) {
      const selectedLabel = timelineNodes.get(timelineSelection).getAttribute('aria-label');
      set('timeline-selection', selectedLabel);
    } else if (!wanted.size && $('timeline-selection').textContent !== 'No timestamped events to select.') {
      set('timeline-selection', 'No timestamped events to select.');
    } else if (wanted.size && $('timeline-selection').textContent === 'No timestamped events to select.') {
      set('timeline-selection', 'Select an event for its recorded time.');
    }
    set('timeline-status', run.review_in_progress ? 'Live review · 3s refresh' : run.activity_state === 'running' ? 'Live · 3s refresh' : 'Recorded events');
    const notices = ['Worker event timestamps · gaps are unclassified time.'];
    if (timeline?.untimed_events) notices.push(`${number(timeline.untimed_events)} events without usable timestamps.`);
    if (timeline?.omitted_events) notices.push(`Latest 2,000 events shown; ${number(timeline.omitted_events)} older events omitted.`);
    set('timeline-note', notices.join(' '));
  }
  function diffCode(file) {
    const code = element('div', 'diff-code');
    code.setAttribute('role', 'table');
    code.setAttribute('aria-label', `Changes to ${file.path}`);
    for (const line of file.rows) {
      const kind = {add: 'diff-add', remove: 'diff-remove', hunk: 'diff-hunk', notice: 'diff-notice', context: 'diff-context'}[line.kind];
      const entry = element('div', 'diff-line ' + kind);
      entry.setAttribute('role', 'row');
      const old = element('span', 'diff-number', line.old ?? '');
      const next = element('span', 'diff-number', line.new ?? '');
      old.setAttribute('role', 'cell'); next.setAttribute('role', 'cell');
      old.setAttribute('aria-label', line.old == null ? 'No previous line' : `Before: line ${line.old}`);
      next.setAttribute('aria-label', line.new == null ? 'No new line' : `After: line ${line.new}`);
      const sign = element('span', 'diff-sign', {add: '+', remove: '−', hunk: '⋯'}[line.kind] || '');
      sign.setAttribute('role', 'cell');
      const content = element('code', 'diff-text', line.kind === 'hunk' ? (line.text || 'Changed lines') : line.text);
      content.setAttribute('role', 'cell');
      entry.append(old, next, sign, content); code.append(entry);
    }
    if (!file.rows.length) code.append(element('p', 'diff-empty', 'File metadata or binary contents changed; no text lines to display.'));
    return code;
  }
  function renderResultPreview(event) {
    const details = element('details', 'result-preview');
    const preview = event.change_preview;
    if (preview) {
      const heading = element('summary', 'edit-preview-heading');
      heading.append(element('span', '', 'View edit'),
        element('span', 'diff-count-add', `+${preview.additions}`),
        element('span', 'diff-count-remove', `−${preview.deletions}`));
      const body = element('div', 'activity-edit');
      body.append(element('p', 'edit-description', preview.summary),
        diffCode({path: event.target || 'this file', rows: preview.rows}),
        element('p', 'edit-preview-note', preview.truncated
          ? 'Partial preview. See File changes below for more context.'
          : 'This edit only. See File changes below for the overall run.'));
      details.append(heading, body);
    } else {
      details.append(element('summary', '', 'View output'), element('pre', '', event.detail));
    }
    return details;
  }
  let changesRequest = null, changesQueued = null;
  function loadChanges(slug) {
    const revision = state.detailRevision;
    if (changesRequest) {
      if (changesRequest.slug !== slug || changesRequest.revision !== revision) changesQueued = {slug, revision};
      return changesRequest.promise;
    }
    const request = {slug, revision};
    changesRequest = request;
    request.promise = fetchChanges(slug, revision).finally(() => {
      changesRequest = null;
      const next = changesQueued;
      changesQueued = null;
      if (next && state.selected === next.slug && state.detailRevision === next.revision && $('files-details').open) loadChanges(next.slug);
    });
    return request.promise;
  }
  async function fetchChanges(slug, revision) {
    try {
      const data = await api(`/api/runs/${encodeURIComponent(slug)}/changes`);
      if (state.selected !== slug || state.detailRevision !== revision) return;
      set('files-status', data.message);
      $('files-status').title = data.captured_at ? `Captured ${new Date(data.captured_at).toLocaleString()}` : '';
      const output = $('files-output');
      const signature = JSON.stringify([slug, data.files]);
      if (output.dataset.signature === signature) return;
      const expanded = new Set([...output.querySelectorAll('details[open]')].map(node => node.dataset.path));
      output.replaceChildren(...data.files.map(file => {
        const row = element('details', 'file-diff');
        row.dataset.path = file.path;
        row.open = data.files.length === 1 || expanded.has(file.path);
        row.addEventListener('toggle', renderOpenAll);
        const heading = element('summary');
        heading.append(element('span', 'diff-filename', file.path), element('span', 'diff-type', file.change_type),
          element('span', 'diff-count-add', `+${file.additions}`), element('span', 'diff-count-remove', `−${file.deletions}`));
        row.append(heading, diffCode(file)); return row;
      }));
      output.dataset.signature = signature;
      renderOpenAll();
    } catch (_) {
      if (state.selected === slug && state.detailRevision === revision) set('files-status', 'Could not load changes. Retrying on the next refresh.');
    }
  }
  function renderOpenAll() {
    const rows = [...$('files-output').children];
    $('open-all').hidden = rows.length < 2;
    $('open-all').disabled = rows.every(row => row.open);
  }
  $('open-all').addEventListener('click', () => {
    const rows = [...$('files-output').children];
    for (const row of rows) row.open = true;
    renderOpenAll();
    focusQuietly(rows[0].querySelector('summary'));
  });
  $('files-details').addEventListener('toggle', () => {
    if ($('files-details').open && state.selected) loadChanges(state.selected);
  });

  function renderDetail(run) {
    showPanel(true);
    renderWoprRun(run);
    renderTaskType(run);
    renderReviewControls(run);
    renderTimeline(run);
    set('worker-time', duration(run.duration_s));
    set('turns', `${number(run.turns)} / ${number(run.tool_calls)}`);
    // A label that only says what is still to do is no verdict.
    const review = run.verdict || run.resumed_by || run.review_in_progress ? presentation.reviewState(run) : null;
    set('verdict', review?.text ?? 'None yet');
    // While the timer runs, renderElapsed writes this line.
    if (!run.review_in_progress) set('verdict-note', run.review_seconds != null ? `Review time ${duration(run.review_seconds)}` : run.verdict ? 'Review time not recorded' : '');
    set('run-slug', run.slug);
    const title = presentation.taskTitle(run.task, 'Task not recorded');
    set('run-task', title);
    set('run-started', presentation.startedLine(run.started));
    set('run-model', [run.model || 'Unknown model', run.provider, run.sandbox && `${run.sandbox} sandbox`].filter(Boolean).join(' · '));
    set('run-repository', run.repo || 'Not recorded');
    set('run-worktree', run.worktree || 'Not recorded');
    set('run-branch', run.branch || 'Not recorded');
    $('run-batch-row').hidden = !run.batch;
    set('run-batch', run.batch);
    chips($('run-status'), run);
    setTone('verdict', run.verdict === 'reject');
    setTone('verification', run.verify?.passed === false);
    const verification = run.verify?.passed === true ? 'Passed' : run.verify?.passed === false ? 'Failed' : 'Not recorded';
    set('verification', verification);
    set('tokens', `${number(run.usage?.prompt_tokens)} / ${number(run.usage?.completion_tokens)}`);
    set('file-count', run.files_changed == null ? '—' : `${number(run.files_changed.length)}${run.files_changed_truncated ? '+' : ''}`);
    for (const [id, recorded] of [['start', Boolean(run.started)], ['work', (run.turns || 0) > 0], ['verify', Boolean(run.verify)], ['review', Boolean(run.verdict) || run.review_in_progress]]) {
      $('stage-' + id).classList.toggle('recorded', recorded);
    }
    $('stage-verify').classList.toggle('failed', run.verify?.passed === false);
    $('task-details').hidden = !run.task || run.task.trim() === title;
    set('full-task', run.task);
    $('verify-details').hidden = !run.verify;
    set('verify-output', run.verify ? [run.verify.command, `Result: ${verification} · exit ${run.verify.exit_code ?? 'unknown'}`, run.verify.output_tail].filter(Boolean).join('\n') : '');
    if ($('files-output').dataset.slug !== run.slug) {
      $('files-output').replaceChildren();
      $('files-output').dataset.slug = run.slug;
      $('files-output').dataset.signature = '';
      renderOpenAll();
      $('files-details').open = Boolean(run.review_eligible || run.activity_state === 'running' || run.files_changed?.length);
      $('verify-details').open = Boolean(run.verify && run.review_eligible);
      set('files-status', 'Expand to load file changes.');
      $('files-status').title = '';
    }
    if ($('files-details').open) loadChanges(run.slug);
    set('lineage', [run.resumed_from && `Resumed from ${run.resumed_from}`, run.resumed_by && `Resumed by ${run.resumed_by}`, run.note && `Review note: ${run.note}`].filter(Boolean).join(' · '));
    $('run-warnings').hidden = !run.warnings.length;
    set('run-warnings', run.warnings.join(' '));
    const signature = JSON.stringify(run.activity);
    if ($('activity-log').dataset.signature !== signature) {
      const focused = document.activeElement?.closest('#activity-log details');
      const focusedKey = focused?.dataset.key;
      const expanded = new Set([...$('activity-log').querySelectorAll('details[open]')].map(node => node.dataset.key));
      const rows = run.activity.map(event => {
        const row = element('div', 'log-row');
        const head = element('div', 'log-summary');
        const elapsed = event.ts && run.started ? (Date.parse(event.ts) - Date.parse(run.started)) / 1000 : null;
        head.append(element('span', 'log-time', elapsed != null && Number.isFinite(elapsed) ? duration(Math.max(0, elapsed)) : '—'), element('span', 'log-event', event.tool || words(event.event)), element('span', 'log-target', event.target || (event.event === 'tool_result' ? '' : event.detail)));
        row.append(head);
        if (event.detail && event.event === 'tool_result') {
          const details = renderResultPreview(event);
          details.dataset.key = `${run.slug}:${event.sequence}`;
          details.open = expanded.has(details.dataset.key);
          row.append(details);
        }
        return row;
      });
      $('activity-log').replaceChildren(...(rows.length ? rows : [element('p', 'secondary', 'No flushed transcript events yet.')]));
      $('activity-log').dataset.signature = signature;
      if (focusedKey) [...$('activity-log').querySelectorAll('details')].find(node => node.dataset.key === focusedKey)?.querySelector('summary').focus({preventScroll: true});
    }
    showOpened();
  }
  function renderOffloading() {
    const data = state.snapshot.offloading || {groups: [], reviewed: 0, review_samples: 0, excluded_demos: 0, unclassified: 0};
    const output = $('offload-fit-types');
    if (!changed(output, data)) return;
    set('offload-fit-summary', `${number(data.reviewed)} reviewed real-work attempts · ${number(data.review_samples)} timed reviews · ${number(data.excluded_demos)} demo or benchmark runs excluded`);
    const groups = data.groups;
    const hasTiming = groups.some(group => Number.isFinite(group.median_review_s) && group.median_review_s >= 0);
    const timed = groups.filter(group => Number.isFinite(group.median_review_s) && group.median_review_s >= 0 &&
      Number.isFinite(group.acceptance_rate) && group.acceptance_rate >= 0 && group.acceptance_rate <= 1);
    const chart = $('offload-fit-chart');
    chart.hidden = !timed.length;
    $('offload-fit-empty').hidden = Boolean(timed.length);
    set('offload-fit-empty', groups.length
      ? hasTiming ? 'No task type has both a recorded review time and an acceptance rate yet.'
        : 'No timed real-work reviews yet. Dashes mark missing timing. Start a review before inspecting a result, then accept or reject it to record the effort.'
      : 'Review a real task to begin comparing task types. Demos and benchmarks stay outside this comparison.');
    set('offload-fit-selection', '');
    const describe = group => `${group.label}: ${number(group.accepted)} / ${number(group.reviewed)} accepted (${Math.round(group.acceptance_rate * 100)}%). Median review ${duration(group.median_review_s)} across ${number(group.review_samples)} timed reviews and ${number(group.distinct_timed_tasks)} unique timed task descriptions. ${group.evidence === 'ready' ? 'At least five unique reviewed and timed task descriptions.' : 'Limited data; treat this as an early signal.'}`;
    const selectGroup = group => set('offload-fit-selection', describe(group));
    chart.replaceChildren();
    if (timed.length) {
      chart.setAttribute('role', 'figure');
      chart.setAttribute('aria-label', 'Task types by acceptance rate and median review time. Higher and farther left is favorable.');
      const maximum = Math.ceil(Math.max(60, ...timed.map(group => group.median_review_s)) / 60) * 60;
      const yLabel = element('p', 'fit-y-label', 'Acceptance rate');
      const yAxis = element('div', 'fit-axis-y');
      yAxis.append(...['100%', '50%', '0%'].map(value => element('span', '', value)));
      const plot = element('div', 'fit-plot');
      for (const group of timed) {
        const index = groups.indexOf(group) + 1;
        const point = element('button', 'fit-point' + (group.evidence === 'ready' ? '' : ' fit-point-limited'), index);
        point.type = 'button';
        point.style.left = `${group.median_review_s / maximum * 100}%`;
        point.style.top = `${(1 - group.acceptance_rate) * 100}%`;
        point.setAttribute('aria-label', describe(group));
        point.title = describe(group);
        point.addEventListener('click', () => selectGroup(group));
        point.addEventListener('focus', () => selectGroup(group));
        plot.append(point);
      }
      const xAxis = element('div', 'fit-axis-x');
      xAxis.append(...[0, maximum / 2, maximum].map(value => element('span', '', duration(value))));
      chart.append(yLabel, yAxis, plot, xAxis,
        element('p', 'fit-x-label', 'Median review time · shorter is farther left'),
        element('p', 'secondary fit-chart-note', 'Numbers match the table. Hollow points have limited data. Select a point or task type for details.'));
    }
    output.replaceChildren(...groups.map((group, index) => {
      const row = element('tr'); row.dataset.type = group.id;
      const type = element('td');
      if (timed.includes(group)) {
        const name = element('button', 'fit-type-button', group.label); name.type = 'button';
        name.addEventListener('click', () => selectGroup(group));
        type.append(element('span', 'fit-key', index + 1), name);
      } else type.append(element('span', '', group.label));
      type.append(element('small', '', [presentation.counted(group.total, 'run', 'runs'),
        presentation.counted(group.distinct_tasks, 'unique task description', 'unique task descriptions')].join(' · ')));
      const rate = element('td');
      const knownRate = Number.isFinite(group.acceptance_rate) && group.acceptance_rate >= 0 && group.acceptance_rate <= 1;
      rate.append(element('span', 'fit-value', knownRate ? `${Math.round(group.acceptance_rate * 100)}%` : 'No verdicts'),
        element('small', '', `${number(group.accepted)} / ${number(group.reviewed)} reviewed`));
      if (knownRate) {
        const track = element('div', 'fit-rate-track');
        const fill = element('span', 'fit-rate-fill'); fill.style.width = `${group.acceptance_rate * 100}%`;
        track.setAttribute('aria-hidden', 'true'); track.append(fill); rate.append(track);
      }
      const review = element('td');
      const knownTime = Number.isFinite(group.median_review_s) && group.median_review_s >= 0;
      const time = element('span', 'fit-value', knownTime ? duration(group.median_review_s) : '—');
      if (!knownTime) {
        time.setAttribute('aria-label', 'No review time recorded');
        time.title = 'No review time recorded';
      }
      review.append(time,
        element('small', '', `${number(group.review_samples)} / ${number(group.reviewed)} reviews timed`));
      const evidence = element('td');
      const coverage = element('span', 'fit-evidence', {no_timing: '—', limited: 'Limited data', ready: '5+ timed task descriptions'}[group.evidence] || 'Limited data');
      if (group.evidence === 'no_timing') {
        coverage.setAttribute('aria-label', 'No timed reviews recorded');
        coverage.title = 'No timed reviews recorded';
      }
      evidence.append(coverage,
        element('small', '', `${presentation.counted(group.distinct_reviewed_tasks, 'unique reviewed task description', 'unique reviewed task descriptions')} · ${number(group.distinct_timed_tasks)} timed`));
      row.append(type, rate, review, evidence); return row;
    }));
    if (!groups.length) {
      const row = element('tr'), cell = element('td', '', 'No task types to compare yet.');
      cell.setAttribute('colspan', '4'); row.append(cell); output.append(row);
    }
  }
  function renderOutcomes() {
    renderOffloading();
    const summary = state.snapshot.summary;
    set('offloaded-tokens', compactNumber(summary.offloaded_tokens));
    $('offloaded-tokens').setAttribute('aria-label', `${number(summary.offloaded_tokens)} recorded worker tokens`);
    $('offloaded-tokens').title = `${number(summary.offloaded_tokens)} recorded worker tokens`;
    set('accepted-tokens', compactNumber(summary.accepted_offloaded_tokens));
    $('accepted-tokens').setAttribute('aria-label', `${number(summary.accepted_offloaded_tokens)} recorded worker tokens on accepted runs`);
    $('accepted-tokens').title = `${number(summary.accepted_offloaded_tokens)} recorded worker tokens on accepted runs`;
    set('accepted-tokens-note', `${number(summary.accepted_token_usage_samples)} of ${number(summary.accepted)} accepted runs with usage`);
    set('token-coverage', `${number(summary.token_usage_samples)} / ${number(summary.total)}`);
    set('token-breakdown', `${compactNumber(summary.offloaded_prompt_tokens)} input + ${compactNumber(summary.offloaded_completion_tokens)} output`);
    set('accepted', `${number(summary.accepted)} / ${number(summary.reviewed)}`);
    set('accepted-note', summary.acceptance_rate == null ? 'No accept/reject verdicts recorded' : `${Math.round(summary.acceptance_rate * 100)}% acceptance · recorded verdicts`);
    set('median-worker', duration(summary.median_duration_s));
    set('median-worker-note', `${number(summary.duration_samples)} ended runs with duration`);
    set('median-review', duration(summary.median_review_s));
    set('median-review-note', `${number(summary.review_samples)} accept/reject runs with review time`);
    replaceRows('funnel', [['Recorded', summary.total], ['Completed', summary.completed], ['Reviewed', summary.reviewed], ['Accepted', summary.accepted]], ([name, value]) => {
      const row = element('div', 'funnel-row');
      const track = element('div', 'funnel-track');
      const fill = element('div', 'funnel-fill');
      fill.style.width = `${summary.total ? value / summary.total * 100 : 0}%`;
      track.append(fill);
      row.append(element('span', '', name), track, element('strong', '', number(value)));
      return row;
    });
    set('outcome-note', presentation.outcomeNote(summary));
    replaceRows('models', state.snapshot.models, model => {
      const row = element('tr');
      row.append(element('td', '', model.model));
      const accepted = element('td', '', `${number(model.accepted)} / ${number(model.reviewed)}`);
      accepted.append(element('small', '', `${number(model.total)} total runs`));
      const time = element('td', '', duration(model.median_duration_s));
      time.append(element('small', '', `${number(model.duration_samples)} duration samples`));
      row.append(accepted, time);
      return row;
    });
  }
  async function loadDetail() {
    if (state.reviewBusy || state.taskTypeBusy) return;
    const slug = state.selected;
    const revision = state.detailRevision;
    if (!slug) return;
    try {
      const run = await api('/api/runs/' + encodeURIComponent(slug));
      if (state.selected !== slug || state.detailRevision !== revision || state.reviewBusy || state.taskTypeBusy) return;
      if (typeof state.repository === 'string' && (run.repo || '') !== state.repository) return;
      state.detail = run;
      renderDetail(run);
    } catch (error) {
      if (state.selected === slug && state.detailRevision === revision && !state.reviewBusy && !state.taskTypeBusy) {
        showError(error, 'Keeping the last available values; retrying automatically.');
      }
    }
  }
  async function refresh() {
    if (state.busy || !attention.due()) return;
    state.busy = true;
    try {
      const snapshot = await api('/api/runs');
      state.allSnapshot = snapshot;
      state.stale = false;
      $('live-line').hidden = false;
      $('error').hidden = true;
      const indicator = $('connection-dot');
      indicator.classList.remove('offline');
      indicator.classList.add('syncing');
      clearTimeout(syncIndicatorTimer);
      syncIndicatorTimer = setTimeout(() => indicator.classList.remove('syncing'), 900);
      $('connection').title = `Refreshes every 3 seconds · Last synced ${new Date(snapshot.updated_at).toLocaleTimeString()}`;
      set('source', snapshot.runs_dir);
      applyRepositoryScope();
      attention.observe(snapshot.runs);
      $('data-warnings').hidden = !snapshot.warnings.length;
      set('warning-summary', `All repositories · ${number(snapshot.warnings.length)} run data notices`);
      replaceRows('warnings-list', snapshot.warnings, warning => element('li', '', warning));
      // A hidden page needs the list only; the selected run is read when it is seen again.
      if (!document.hidden) await loadDetail();
    } catch (error) {
      clearTimeout(syncIndicatorTimer);
      state.stale = true;
      $('next-line').hidden = true;
      attention.lost();
      // Without contact only the notice shows; after an error answer the page was reached.
      $('live-line').hidden = Boolean(error.lost);
      $('connection-dot').classList.remove('syncing');
      $('connection-dot').classList.add('offline');
      set('connection', 'The dashboard answered with an error · last available data shown');
      $('connection').title = 'Retrying automatically every 3 seconds';
      showError(error, 'Retrying automatically.');
    } finally { state.busy = false; }
  }
  refresh();
  setInterval(refresh, 3000);
  document.addEventListener('visibilitychange', () => { if (!document.hidden) refresh(); });
})();
