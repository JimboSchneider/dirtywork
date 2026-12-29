/* What the page tells a reader who is elsewhere: the tab title, checks while hidden, notifications. */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) module.exports = factory(require('./presentation.js'));
  else root.DirtyworkAttention = factory(root.DirtyworkPresentation);
})(typeof window !== 'undefined' ? window : globalThis, function (presentation) {
  'use strict';
  const {taskTitle, ending, needsReview, runCounts} = presentation;

  // A run's end is recorded just before the last clean-up, which can still change it.
  const SECOND_LOOK = 5000;
  // A little under 30s, so that the page's 3s tick does not make it 33s.
  const HIDDEN_EVERY = 29000;
  const TEST_ADVICE = "If you do not see it, check your computer's notification settings and any Focus mode.";
  const UNSUPPORTED = 'This browser cannot show notifications.';
  const BLOCKED = 'Notifications are blocked for this page. Allow them in the site settings beside the address bar, then switch this on again.';
  const NOT_ALLOWED = 'The browser did not give permission for notifications.';

  // Which runs to announce, and when to look again. It knows nothing of the page.
  function tracker() {
    let watched = new Map(); // slug -> null while not ended, then the ending first seen and when to trust it
    const told = new Set();
    let busy = false, watching = false, unseen = false, checked = 0;
    const over = run => ['ended', 'inactive'].includes(run.activity_state);
    return {
      look(runs, now) {
        const next = new Map(), announce = [];
        let again = null;
        for (const run of runs) {
          if (told.has(run.slug)) continue;
          if (!over(run)) { next.set(run.slug, null); continue; }
          if (!watched.has(run.slug)) continue;
          const {text} = ending(run);
          let seen = watched.get(run.slug);
          if (seen?.text !== text) seen = {text, at: now + SECOND_LOOK};
          if (now < seen.at) {
            next.set(run.slug, seen);
            again = Math.min(again ?? Infinity, seen.at - now);
          } else { announce.push(run); told.add(run.slug); }
        }
        watched = next;
        busy = again !== null || runCounts(runs).active > 0;
        // A look that was under way as the page was hidden counts too.
        if (unseen && busy && !watching) { watching = true; checked = now; }
        return {announce, again};
      },
      // Checks start at the hiding, or at a later look that finds something running, and last until the page is seen.
      hid(now) { unseen = true; watching = busy; checked = now; },
      due(hidden, now) {
        if (!hidden) { unseen = false; return true; }
        if (!watching) return false;
        const secondLook = [...watched.values()].some(seen => seen && checked < seen.at && now >= seen.at);
        if (!secondLook && now - checked < HIDDEN_EVERY) return false;
        checked = now;
        return true;
      },
    };
  }

  // The thin part: the page, the browser's notifications and its storage are handed in.
  function connect({document, window, stored, remember, storageKey, open, check, now = () => Date.now()}) {
    const $ = id => document.getElementById(id);
    const runsSeen = tracker();
    const idle = document.title;
    const supported = 'Notification' in window;
    // Held here too, so that the switch works for this visit when storage is blocked.
    let wanted = stored('notify') === 'on';
    let active = 0, ended = null, timer;
    const granted = () => supported && window.Notification.permission === 'granted';
    // Away: another tab, or another program in front. A page on a second screen is not being read.
    const away = () => document.hidden || !document.hasFocus();
    function title() {
      document.title = ended ? `Ended: ${ended}` : active ? `${active} running · dirtywork` : idle;
    }
    const explain = message => { $('notify-note').textContent = message; };
    const whyNot = () => !supported ? UNSUPPORTED : window.Notification.permission === 'denied' ? BLOCKED : NOT_ALLOWED;
    function showSwitch() {
      const on = wanted && granted();
      // The advice about the test notification goes with its button.
      if (!on && !$('notify-test').hidden) explain('');
      $('notify').checked = on;
      $('notify-test').hidden = !on;
    }
    // Some browsers have Notification and still refuse to make one from a page.
    function show(heading, options, clicked) {
      try {
        const note = new window.Notification(heading, options);
        note.onclick = () => { window.focus(); clicked?.(); note.close(); };
        return true;
      } catch { return false; }
    }
    function announce(run) {
      if (!away()) return;
      ended = taskTitle(run.task, run.slug);
      if (!wanted || !granted()) return;
      const heading = run.status === 'completed' && needsReview(run) ? 'Ready for review' : ending(run).text;
      show(heading, {body: ended, tag: 'dirtywork-run-' + run.slug}, () => open(run.slug));
    }
    $('notify').addEventListener('change', async () => {
      explain('');
      const asked = $('notify').checked;
      // Permission is only ever asked here, from the click.
      if (asked && supported && window.Notification.permission === 'default') await window.Notification.requestPermission();
      wanted = asked && granted();
      if (asked && !wanted) explain(whyNot());
      remember('notify', wanted ? 'on' : 'off');
      showSwitch();
    });
    $('notify-test').addEventListener('click', () => {
      if (!granted()) { showSwitch(); explain(whyNot()); return; }
      const shown = show('dirtywork', {body: 'This is a test notification.', tag: 'dirtywork-test'});
      explain(shown ? TEST_ADVICE : UNSUPPORTED);
    });
    document.addEventListener('visibilitychange', () => { if (document.hidden) runsSeen.hid(now()); });
    window.addEventListener('focus', () => { ended = null; title(); });
    // Another tab switched it, or the storage was cleared.
    window.addEventListener('storage', ({key}) => {
      if (key !== null && key !== storageKey('notify')) return;
      wanted = stored('notify') === 'on';
      showSwitch();
    });
    showSwitch();
    return {
      due: () => runsSeen.due(document.hidden, now()),
      observe(runs) {
        const {announce: over, again} = runsSeen.look(runs, now());
        active = runCounts(runs).active;
        // The list is newest first, and the last one announced names the tab.
        [...over].reverse().forEach(announce);
        title();
        // Permission can be taken away while the switch is on.
        if (wanted) showSwitch();
        window.clearTimeout(timer);
        // Just after, because a timer may fire a moment early.
        if (again !== null) timer = window.setTimeout(check, again + 100);
      },
      // Without contact the tab does not claim that something is running.
      lost() { active = 0; title(); },
    };
  }

  return {tracker, connect};
});
