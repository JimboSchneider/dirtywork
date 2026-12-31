# The hidden theme stays unlocked, and Appearance says when it has no say: design

Date: 2026-12-31. Status: the owner reported both faults on the released dashboard (0.16.1). He asked for the Appearance switch to be checked, and for the unlock to stay: once someone has unlocked the theme, it stays unlocked for them. Built by dirtywork 0.16.1; the run is in `docs/superpowers/bench/2026-12-31-hidden-theme-stays-unlocked-ledger.md`. Merging is his call.

## What was wrong

The dashboard has a fourth theme, WOPR, that is not in the theme list. A key sequence unlocks it.

1. **A reload wiped it.** The unlock was kept only in the open page. Nothing was stored, so after a reload the theme was Ion again and the list had three entries. Choosing another theme also took the entry out of the list.
2. **Appearance looked broken while WOPR was on.** WOPR has dark colours only. The Appearance control stayed active all the same: choosing Light stored "light" and changed nothing on screen. After a reload WOPR was gone (fault 1), and the page came up light. To the reader that looks like a switch that needs a reload.

In the three listed themes a change of Appearance is applied at once. That was checked in Chrome on the released dashboard, element by element, and is not changed here.

## What changes

1. **The unlock is stored in the browser** (`localStorage`, key `dirtywork.wopr`). From then on the theme list of that browser has the entry "WOPR · unlocked", on every load.
2. **WOPR is a theme like the others once it is unlocked.** It is stored as the chosen theme, so a reload keeps it. Choosing another theme keeps the entry in the list, and WOPR can be chosen from the list again.
3. **While WOPR is on, the Appearance control shows Dark and is disabled**, with the title "WOPR is dark only". The stored appearance is not touched: on leaving WOPR the control shows it again and the page follows it.
4. **"[ CONNECTION TERMINATED ]" shows when WOPR is left**, as before, and not on a change between two other themes. Before, the entry was in the list only while WOPR was on, so the code could ask "is the entry there". Now it asks which theme was on.

One function, `chooseTheme`, does all of this for both ways in, the key sequence and the list, and one function, `woprOn`, answers whether WOPR is on. The theme select has one `change` listener where it had two.

## Not in this change

- **A light WOPR.** Its colours were approved as a dark screen.
- **Other tabs.** A tab that is already open learns of the unlock at its next reload, as it does for a change of theme today.
- **The first paint.** The page is painted with Ion before the script sets the stored theme. That is so for a stored Orchid or Terminal today, and is the same for WOPR.
- **Private browsing.** Where the browser refuses to store anything, the unlock lasts as long as the page, as before.
- **A reason that everyone can read.** The title on the disabled control shows on hover only. A keyboard or touch user sees that the control says Dark and is disabled, and not why.

## What "stays unlocked" means

The unlock is kept by the browser for the address of the dashboard. `http://127.0.0.1:8765`, the default, always has it. Another port, or `localhost` in place of `127.0.0.1`, is a separate store to the browser, as it already is for the chosen theme, and there the keys are needed once more. So are they for someone who found the theme in 0.16.1 or before, because those versions stored nothing.

## Rules the change must keep

- Run evidence is never inserted as HTML, and the page has no inline script.
- A stored theme of `wopr` without the stored unlock is ignored: the theme is Ion.
- The three listed themes and their colours do not change.

## Tests

`tests/dashboard_theme.test.cjs`, eight tests over the whole page in Node. The page helper, `tests/dashboard_page.cjs`, changes in three ways for them: it gives back the browser's storage, so that a test can open the page a second time as the same browser; a select has the options that `index.html` writes and takes only a value it has an option for, as in a browser; and a node that a script added to the body is found by its id.

- the theme is not offered before it is found, and a stored choice alone does not bring it;
- once found, it is still on after a reload;
- another theme can be chosen and the entry stays, also after a reload, and WOPR can be chosen from the list;
- finding it a second time adds no second entry;
- Appearance cannot be chosen while it is on, says why in its title, comes back as it was stored, and a later choice is applied at once;
- leaving it says so once, and a change between the other themes says nothing;
- the message about finding the theme and the one about leaving it never show together;
- the stamp of the selected run shows only while it is on, whichever way it was switched on.

Five of the eight fail on the code before the change. Ten single changes that break the fix on purpose were tried, and each makes at least one test fail.

## Checked in a browser

Chrome, on the fixed dashboard with the six sample runs of `docs/fixtures/worker-observatory/`: unlock, reload (still WOPR, with its status stamp), Light cannot be chosen while WOPR is on, another theme chosen (the stored appearance returns, the entry stays), reload, WOPR chosen from the list, then back in Ion a change to Dark and to Light, each applied without a reload. No page errors. The steps and what each showed are in the ledger. Not checked: Safari, Firefox and screen readers.
