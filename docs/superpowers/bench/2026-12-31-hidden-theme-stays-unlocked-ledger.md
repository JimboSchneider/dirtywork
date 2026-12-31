# The hidden theme stays unlocked: run ledger

One brief, T1, run once by the released dirtywork 0.16.1 with `qwen/qwen3.6-35b-a3b` on Bionic, in the Docker sandbox (6 CPUs, 16 GB). The gate is the full Python suite, the dashboard tests and the sha256 of the three files that change. The result is compared with a reference that was written, tested and reviewed first. Times are US Central (CST). The design is in `docs/superpowers/specs/2026-12-31-hidden-theme-stays-unlocked-design.md`, the plan and the brief in `docs/superpowers/plans/2026-12-31-hidden-theme-stays-unlocked.md`.

| Run | Pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| T1 | 8 and one new file | 3 | 16,066 | `791325cb94e15318` | completed | 12 | 61.8 | 129,539 | 3,594 | 58.2 | 0 | 0 | 5,545 passed, 20 skipped, 46.42 s, round 1 | 0.12 | accept |

- T1: record `in-the-dashboard-the-hidden-1231133844-14b38f0e`, 13:38:43 to 13:39:47, 13 samples: free 0.12 to 0.43 GB, inactive 11.34 to 11.78 GB (`2026-12-31-hidden-theme-stays-unlocked-t1-sampler.csv`). Tool calls: `edit_file` eight times, `write_file`, `bash`, `bash`, `finish`. Review time recorded by hand: 120.0 s. Every edit applied on the first try. The worker's own check printed the three expected sums and 8 of 8 new tests passing, and it finished 13 s after the run started; the gate took the rest. All three files are identical to the reference, and the worker's patch was applied to the branch as it was.

## Found in a browser first

Both reports came from use of the released dashboard, and both were reproduced in Chrome on it before anything was written:

| Step, on 0.16.1 | Result |
| --- | --- |
| Ion, Appearance from Dark to Light | applied at once, on all 6,449 elements of the page |
| WOPR on, Appearance to Light | "light" is stored, the screen stays dark |
| Reload after that | WOPR is gone, the list has three entries, the page is light |

So the switch that seemed to need a reload was the Appearance control while WOPR was on, and the reload changed the page only because it dropped WOPR.

## The reference, before the run

- With only the tests applied to the code as it was, 5 of the 8 new tests fail. The 211 dashboard tests from before pass on the changed page helper.
- On the reference all 219 dashboard tests pass.
- Ten single changes that break the fix on purpose were tried: the unlock not stored, the theme not stored, Appearance never disabled, a goodbye on every change of theme, the entry added after the stored theme is set, no title, no stamp when WOPR is chosen from the list, the goodbye left standing when WOPR is entered, the access panel left standing when it is left, and Appearance stored but not applied. Each makes at least one test fail.

Two reviewers read the reference before the run, one the code and its tests, one the brief.

- **Code.** No fault found in `app.js`. Six of the ten broken versions above passed the first six tests, among them the fault that was reported (stored, but not applied until a reload). The cause in three cases was the page helper of the tests: its select took any value, and it could not find a node that a script had added. The helper now builds the options that `index.html` writes and finds added nodes by id, and two tests and two assertions were added. One function now answers whether WOPR is on, where the same comparison stood in three places.
- **Brief.** One block ended in the middle of a line, which a worker could have completed or cut differently: every block is now whole lines, and the generator refuses anything else. A sentence said that one line of `app.js` holds a middle dot, where 30 do: it now names the two blocks. The brief also names the tools for the last step and says what to do when an edit or a test fails.

Two proposals were left for the owner: `blocking="render"` on the script tag, so that a stored theme is there at the first paint (it needs a look in Safari and Firefox first), and the words "dark only" in the list entry.

## In a browser, on the reviewed fix

Chrome, with the six sample runs of `docs/fixtures/worker-observatory/` and the system set to dark:

| Step | Theme | Entries in the list | Appearance control | Screen | Stored theme, appearance, unlock |
| --- | --- | ---: | --- | --- | --- |
| Fresh browser | Ion | 3 | System | dark | none |
| Light chosen | Ion | 3 | Light | light, at once | -, light, - |
| The key sequence | WOPR | 4 | Dark, disabled, "WOPR is dark only" | WOPR, with the stamp of the run | wopr, light, unlocked |
| Reload | WOPR | 4 | Dark, disabled | WOPR, with the stamp | wopr, light, unlocked |
| Light while WOPR is on | WOPR | 4 | refused | WOPR | unchanged |
| Orchid chosen | Orchid | 4 | Light | light, with the goodbye | orchid, light, unlocked |
| Reload | Orchid | 4 | Light | light | orchid, light, unlocked |
| WOPR from the list | WOPR | 4 | Dark, disabled | WOPR, with the stamp | wopr, light, unlocked |
| Ion, then Dark | Ion | 4 | Dark | dark, at once | ion, dark, unlocked |
| Light, no reload | Ion | 4 | Light | light, at once | ion, light, unlocked |

No page errors. Not checked: Safari, Firefox, screen readers, and a browser that refuses to store anything, where the unlock lasts as long as the page.

## On the host, before the pull request

On the branch with the worker's patch: the Python suite, 5,564 passed and 1 skipped in 107.25 s with four processes, and the 219 dashboard tests. The suite ran with a guard that refuses every call to Docker. Its log holds the four probes at the start of the four test processes and nothing from a test.
