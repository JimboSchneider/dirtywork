# Dashboard: stronger colours in the hidden theme, and nine fixes

Date: 2026-12-28. Status: approved by the owner on 2026-12-28. First of two dashboard changes; the second (review flow, dates, layout, larger text,
notifications) has its own design.

## Why

In the hidden theme nearly all text is one of two close greens, so titles, labels, values and help text look alike. The owner asked for a more
pronounced colour scheme there and approved it from a clickable mockup. A usability review of the dashboard on the same day also found nine bugs.
They are small and independent, so they go first.

## Goals

- In the hidden theme every colour has one job.
- The nine bugs below are gone, each held by a test where a test can see it.

## Not in this change

- Ion, Orchid and Terminal keep their colours. The owner wants them calm.
- No new features, no layout change, no change to text sizes (one label is a bug, see 9).
- The theme stays hidden: the guide, the README and the pull request do not say what it is or how to open it.

## Colours (hidden theme only)

| Job | Colour | Where |
| --- | --- | --- |
| Titles | cyan `--neon-cyan` | page title, section titles, "Review history", the empty state |
| Task title of the run | near white `#e3ffea` | `#run-task` |
| Labels | amber `#ffd06b` | small capitals, form labels, location names, table heads, timeline lanes |
| Values | bright green `--accent`, with glow | numbers and results in the cards, the strip and the token panel |
| Help text | dim green `#79a891` | notes, hints, the run's slug |
| Warnings | orange `#ff9a4d` | today's amber, which is now the label colour |
| Failures | pink `--danger` | a rejected or failed verdict, verification and status badge |

Every text colour keeps a contrast of at least 4.5 to 1 on its background.

## Fixes

1. **Selected text is lost every three seconds.** `set()` in `app.js` writes the text on every refresh. Write only when the text differs. Rebuilt lists
   keep a selection too: the funnel, the model table, the data notices and the offloading chart are rebuilt only when their data changes.
2. **A review note can be lost.** After a failed save the page says "Refresh to check the saved state", and a reload empties the note. Keep the draft in the
   browser's session storage, per run, until the decision is saved; a restored note opens its section, so it is not sent unseen. After a failed save say:
   "Not confirmed. Your note is still here. The page checks again by itself; look at the status before you try again." "Your note is still here." appears
   only when a note was typed; otherwise the text is "Not confirmed. The page checks again by itself; look at the status before you try again." Once the run shows a
   verdict the message goes away if that decision was the one saved, and otherwise reads "This run already has a verdict."
3. **A failed final check reads "[ SIGNAL LOST ]" in the hidden theme.** The status `verify_failed` gets "[ VERIFICATION FAILED ]". Other endings stay as they are.
4. **A running run is headed "Waiting for review".** It becomes "Not ready to review yet".
5. **The connection error runs two sentences together.** One plain message: "Lost contact with the dashboard. Start it again with: dirtywork dashboard. This page
   reconnects by itself." The browser's own error goes into the hover text. An answer from the dashboard that carries an
   error is not lost contact: it shows the server's message and "Retrying automatically." The other messages built the same way (saving a review, saving a task type, loading a
   run) get a full stop between their two parts, from one helper.
6. **The run menu in narrow windows says "Loading runs…" for good.** Its first entry becomes "Select a run…" once runs are loaded.
7. **A review entry in the timeline says "failed or blocked" for a Reject.** A Reject is a decision. Review entries leave these words out; their colour stays.
8. **The keyboard highlight is cut off on file rows.** Draw it inside the row, with rounded corners, in every theme.
9. **"Tokens offloaded" is far larger than its neighbours in the hidden theme.** It is a heading, so the theme's heading size wins. It gets the label size.

## Approaches

- **A. Rules scoped to the hidden theme (chosen).** About ten lines after the theme's existing rules. The other themes cannot change, because no rule applies to them.
- B. A colour variable per job in all themes. Cleaner if every theme were to get this treatment, but it touches every theme to change one, and the owner wants the others left alone.

The page marks a failed or rejected value with `data-tone="bad"`, set from the run's data (verdict, verification, status), never from the displayed words. Only the hidden
theme styles it. A running run's status badge is not marked for a failed check round, and choosing another run clears the mark on the verdict card.

## Checks

- `tests/dashboard_wopr.test.cjs`: `verify_failed`; the other endings unchanged.
- Browser-side tests in the existing Node test files where they reach the function; otherwise the planner checks the behaviour in a headless browser before the pull request.
- Computed text colours of Ion, Orchid and Terminal, light and dark, are the same before and after.
- Contrast of every text colour in the hidden theme.
- The full Python suite.

## How it is built

By dirtywork with the local worker, from a tested reference, after the fix round of PR #236. The guide needs no change except where it quotes one of the texts above.
