# One look for the whole website: plan

**Goal:** the change in `docs/superpowers/specs/2026-12-31-site-house-style-design.md`: the 13 article pages get the look of the home page, from one shared stylesheet, and the home page gets seven small changes.

**How:** four briefs, run one after another by the released dirtywork 0.16.1 with a local model. Brief 1 starts from `main` at `a5569e1`, brief 2 from brief 1's accepted branch, brief 3 from brief 2's. Brief 4 came after a review of the built pages and starts from brief 3's accepted work. Claude wrote the change first as a reference copy: for the first three briefs 42 steps that change 18 files: 39 edits, two new files (the stylesheet, and a helper script that is removed again) and one command. In each of two rounds four Claude critics measured the reference in headless Chrome, at desktop and phone width, in dark and in light (new critics in the second round), and another Claude agent repaired what they found after each round. Eight more reviewers then checked the final copy: three the look, two the stylesheet, the tests, the tool and the conversion script as code, and three the briefs. What they confirmed is in the reference and in the briefs below. The briefs are generated from the same steps and each is replayed against the tree it starts from, so that nothing in them is retyped. The result of each run must equal the reference byte for byte. After brief 4 these are the SHA-256 sums:

- `docs/assets/site.css`: `b2d192f04d9b29c629a5d344c3c2169041c015d016247716c30621e44289923e`
- `docs/building-localagent.html`: `c1c1742fca2a272bb3559adaa8cae0516875c8202d7905ac45567719d83cc81b`
- `docs/every-failure-was-the-harness.html`: `a27298c68c95773dd87a16ec68b05ad5f5f8e98061789d1bb6b7921862146a8a`
- `docs/how-do-i-get-your-setup.html`: `81e226b34fbc5663e9ac2b13cebe987c582e9e7dcb11629573ae54b563a040a4`
- `docs/index.html`: `d659b017dd6cba14c0767c520b9beecc7fcf53a797fa8e33b341d62a3de8b433`
- `docs/it-worked-every-time-before.html`: `9d68b44afec2c8c3360e0d7031beaac2b099227b020275ce0ff7b485e1e43a5e`
- `docs/nothing-changed.html`: `f120cbd97fcae2643f7055c3824da0ef9504e4b988684d83b62ae76a82f41aee`
- `docs/ollama-claude-desktop.html`: `c8de01107aade991dbe79ba5804da8fdd58530dfcc8b976e223fd6e69e5255ed`
- `docs/one-line-one-report.html`: `e300d3b95d9fa2c2053119f07ef1a88626ed65a62d874b161fcf47e743285143`
- `docs/orchestrator-setup.html`: `0a79c6a92d0761363a796ff61646e04a738763ea0ccb97fb2059bb8ec831bb65`
- `docs/sitemap.xml`: `9198b632426fafff9bc1f37d00314502e15f444bbfca6aedc5c351c61439d1f3`
- `docs/the-reviews-outranked-the-spec.html`: `f7c82ab4687f3d8c4c547a117254f11b224eaa81f5183bfb2ebe5a762b917c8c`
- `docs/the-tool-renamed-itself.html`: `c5199c68f0acca39f3cf7dcf67994d330d21bc97535c965d6262a37cf8e5dedc`
- `docs/there-was-nothing-to-format.html`: `3ee474fca07f75d93cf25e5ca712fec3a533a7b56f727ce3dfecff4394cc361f`
- `docs/what-the-meter-said.html`: `f0f29dbd21ff7cf9f12de9af5059ce2caf43b05e967a577723b8d710ab77178e`
- `docs/you-dont-need-a-chainsaw.html`: `420f422027deabb03da8bcb603b0d3d33929e47cd0d4ae2e85afa783d8010e02`
- `tests/test_site_check.py`: `060d3c62d440062e1261ee7e1a488c93ab9fd282898390e1f6b6c1e9ab51b2ad`
- `tools/site_check.py`: `6bbdf1d8d6f38f51d15600d0162459b4f5c24d59dd97dc8bd68ef9f746a4f2e0`

**Checks before the pull request**

- `tests/test_site_check.py` passes with 33 tests after brief 1, 36 after brief 2 and 43 after brief 3. On `main` it has 32. Brief 4 adds no test.
- On the built branch, after brief 4, the Python suite passes on the host with Docker blocked (5,577 passed, 1 skipped), and so do the 219 dashboard tests. `tools/site_check.py version` says ok.
- The conversion command of brief 3 was run inside the worker's image before the runs, without a network. Its 13 pages are the same bytes as from a run on a Mac.
- In Chrome, with the site served from the built branch: the two tables under "Checked in a browser" in the spec.
- After each run the worker's files have the sums its brief names. The gate checks them too, and after brief 3 also that the helper script is gone. The sums above are those after brief 4.

**The critique loop** of `design/DESIGN.md` section 10 (that file comes with its own pull request) was run on the reference before the build and on the built branch after it, at 1440 by 900 and at 390 by 844, in dark and in light. The critics looked at their own pictures in each round. These are the pictures that Claude looked at:

- Before the build, on the reference: the top of "Every Failure Was the Harness" (1440 dark, 390 light), its scoreboard (390 dark) and the card at its end (390 light); the receipts of the home page (1440 dark); the command boxes of the setup guide (390 dark); a quote of "You Don't Need a Chainsaw for Every Cut" (1440 dark); the chart of "Building localagent" (1440 light); the table of "How Do I Get Your Setup?" (390 light); and "Every Failure Was the Harness" with forced colours (1440).
- After the build, on the built branch: the top of the home page (1440 dark) and its receipts (1440 light); the top of "Every Failure Was the Harness" (390 dark) and its scoreboard (390 light); the commands of the setup guide (390 dark); the chart of "Building localagent" (1440 light); a quote of "You Don't Need a Chainsaw for Every Cut" (390 light); the card at the end of "What the Meter Said" (1440 dark).
- After brief 3, two Claude critics ran the loop once more on the built branch, with pictures of their own. What was done about their points is in the spec under "Repairs after the build": brief 4 repairs three of the four they wanted repaired, and one of their notes.
- After brief 4, on the built branch: the top of "The Tool Renamed Itself" (1440 light), the top of the setup guide (768 dark, 390 light), the scoreboard of "Nothing Changed" (1440 dark) and a screen of text of "How Do I Get Your Setup?" (1440 dark).

**Decisions**

- **Three briefs, not one.** 42 steps are past what one brief carries safely with this worker. Brief 1 has 6 steps, brief 2 has 22 and brief 3 has 14; each ends with a check that the worker runs itself. Brief 4, the repairs after the review of the built pages, has 4.
- **The stylesheet comes first and nothing uses it.** After brief 1 the site looks as before, and the site check already asks for the file. After brief 2 the home page uses it. After brief 3 the articles do. Each state is a website that works.
- **A test comes with the step that makes it true.** The gate runs the whole suite after every brief. The three tests about the home page and the stylesheet are in brief 2, the eight about the articles in brief 3.
- **One script for the 13 articles**, as the spec says. Brief 3 has the worker write it, check its SHA-256 sum before it runs, run it and remove it, in one command. That command is the one exception that brief 3 names to the worker's rule that files change only through its file tools. Two small repairs also go through the shell when they are needed: a missing last newline is added with `printf` (run 1 needed that for the stylesheet), and the helper script is removed with `rm` if it fails.
- **The script names the two dashes by their numbers** (`chr(8211)`, `chr(8212)`), so that every block of a brief is plain ASCII and a slip in the copy cannot turn an escape into a character.
- **Bottom-up within a file**, so that the line numbers a brief quotes are those of the file when that step's turn comes.
- **No edit can succeed twice.** After each of the 43 edits its OLD is no longer in the file. The conversion command fails a second time because the script is gone, and a repeated write_file leaves the same file.
- **The sitemap date** is the day of the build for the one article whose words changed. The home page's line has that date already. If the pull request is merged on a later day, both dates are corrected by hand just before the merge.

**After a release** the number in the header of all 14 pages changes with one command, here for a release X.Y.Z:

```
perl -pi -e 's/(<span class="ver mono">v)[0-9][0-9a-z.]*( beta<\/span>)/${1}X.Y.Z${2}/' docs/*.html
```

The home page names the release in two more places, the line under the dashboard picture and the closing paragraph. `tests/test_site_check.py` fails while a header differs from the home page's, and `tools/site_check.py version` fails while the home page names more than one release.

**Run each with:** the invocation in `CLAUDE.md`, with `--task-file`, `--branch-from` as named above, `--cpus 6 --memory 16g --max-turns 100`, a derived image that has pytest-xdist (here `dirtywork-worker-pytest-xdist:0.15`), and `--verify "python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs && printf '%s\n' <the sums of the brief's files> | sha256sum -c -"`. For brief 3 the gate ends with `&& test ! -e convert_articles.py`.

## Brief 1

Brief sha256, first 16: `d8c8b813a45ab84b`. Starts from `main` at `a5569e1`.

``````text
The website gets one shared stylesheet, `docs/assets/site.css`. This step adds that file, and it makes the site check ask for the file too when it checks that every page of the website loads. No page uses the file yet, so the website looks as it did before.

Touch ONLY these 3 files: `docs/assets/site.css`, `tests/test_site_check.py`, `tools/site_check.py`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
Do the steps in the order given, STEP 1 to STEP 7. Send one tool call per step. Do not collect several steps into one call.
A step of KIND write_file makes a new file: call write_file once, with `path` set to the FILE of the step and `content` set to the whole CONTENT block followed by one newline. Never write a file in pieces, and never use append_file for it.
A step of KIND edit_file changes a file that exists: call edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Never use write_file for a file that was there before this task. The one exception is a file that a write_file step of this brief made: the last step says when to write it again.
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit. If the same step fails three times, stop: finish and say which step it was and what the error said.
read_file shows only a part of a long file. To see the lines quoted for a step, pass `offset` (how many lines to skip before the first line you want) and `limit` (how many lines to show).
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again.
Within a file the steps go from the bottom of the file to the top, so the line numbers quoted for a step are those of the file as it is when that step's turn comes.
Each OLD occurs exactly once in its file and is made of whole lines.
Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Blank lines inside a block are real and must be kept. Every block is plain ASCII.
Copy every backslash and quote character exactly as written in a block, and do not re-escape anything: the blocks are source text, and a backslash or a quote must arrive in the file as it is shown here.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/assets/site.css
KIND: write_file
The file does not exist yet. CONTENT has 450 lines. Its last line is `}`, and the file ends with one newline after it.

CONTENT:
`````text
/* The house style of dirtywork.run: every page loads this file.
   First what all pages share, then what only the articles have (each of those rules starts at an
   element or a class that index.html does not use). What only the home page has is in its own
   style block. The values and the rules behind them are in design/BRAND.md. Plain ASCII, and nothing from another address. */

/* ---------- tokens: dark is the default look; a reader who asks for light gets light ---------- */
:root {
  color-scheme: dark light;
  --bg: #0A0D0A;
  --panel: #0F140F;
  --panel-2: #141A14;
  --line: #232B23;
  --line-strong: #2A332A;
  --ink: #E8EEE8;
  --ink-read: #CBD4CC;
  --ink-soft: #A9B4AA;
  --ink-faint: #8A968B;
  --local: #4EC58C;
  --local-hover: #7FDDAE;
  --on-local: #06120B;
  --local-tint: #0E1912;
  --local-edge: #1E3A2A;
  --pill-bg: #17301F;
  --pill-ink: #7FDDAE;
  --frontier: #E0A962;
  --frontier-tint: #15120C;
  --frontier-edge: #3A2E1C;
  --mark: #E8A33D;
  --nav-bg: rgba(10, 13, 10, 0.86);
  --code-bg: #070A07;
  --code-ink: #CFDCCF;
  --code-dim: #7A877B;
  --code-fail: #E08A8A;
  --sans: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
  --mono: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, "Cascadia Mono", monospace;
}
/* Paper is light too. */
@media (prefers-color-scheme: light), print {
  :root {
    --bg: #F7F8F6;
    --panel: #FFFFFF;
    --panel-2: #EEF1ED;
    --line: #D9DFDA;
    --line-strong: #C9D1CB;
    --ink: #1B221D;
    --ink-read: #2F3932;
    --ink-soft: #4A544D;
    --ink-faint: #5C665F;
    --local: #0E7A4E;
    --local-hover: #0A5C3A;
    --on-local: #FFFFFF;
    --local-tint: #E2F0E8;
    --local-edge: #B9DCC8;
    --pill-bg: #E2F0E8;
    --pill-ink: #0A5C3A;
    --frontier: #8F5A16;
    --frontier-tint: #F4EBDD;
    --frontier-edge: #E2CCA8;
    --mark: #B8741C;
    --nav-bg: rgba(247, 248, 246, 0.9);
    --code-bg: #10150F;
    --code-ink: #D6E2D6;
    --code-dim: #7C8A7D;
  }
}
/* A browser leaves grounds out when it prints, so the code needs dark ink there. */
@media print {
  :root { --code-bg: #FFFFFF; --code-ink: #1B221D; --code-dim: #5C665F; --code-fail: #9B2C2C; }
}

/* ---------- base ---------- */
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
@media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
body { margin: 0; background-color: var(--bg); color: var(--ink); font-family: var(--sans); font-size: 1rem; line-height: 1.6; }
code, pre, .mono, .eyebrow, .sec-mark .n, .tier .who, .bar-n, .bar-label { font-family: var(--mono); }
/* A command in running text stays in one piece: without this "--agent" breaks after its dashes. */
p code, .nb { white-space: nowrap; }
a { color: var(--local); text-underline-offset: 2px; }
a:hover { color: var(--local-hover); }
/* :where() keeps the ring round: a button, a pill or a card has its own radius, and that one wins. */
:where(a, button):focus-visible { outline: 2px solid var(--local); outline-offset: 3px; border-radius: 6px; }
.skip { position: absolute; left: -999px; }
.skip:focus { left: 1rem; top: 1rem; z-index: 10; background: var(--panel); padding: 0.6rem 1rem; }
.sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
/* Only the sides are set here: a padding shorthand would cancel the space above each section. */
.wrap { max-width: 75rem; margin: 0 auto; padding-left: 1.5rem; padding-right: 1.5rem; }

/* ---------- header of the site ---------- */
.nav { position: sticky; top: 0; z-index: 5; background: var(--nav-bg); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); border-bottom: 1px solid var(--line); }
.nav .wrap { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 2rem; padding-top: 0.5rem; padding-bottom: 0.5rem; }
.brand { display: inline-flex; align-items: center; gap: 0.55rem; min-height: 2.75rem; color: var(--ink); text-decoration: none; font-weight: 800; font-size: 1.2rem; letter-spacing: -0.02em; }
.brand:hover { color: var(--ink); }
.brand-mark { width: 2.2rem; height: auto; fill: var(--mark); color: var(--ink); }
.brand .dot, .wordmark .dot { color: var(--local); }
.nav-links { display: flex; gap: 1.5rem; font-size: 0.9rem; flex: 1 1 auto; min-width: 0; }
.nav-links a { display: inline-flex; align-items: center; min-height: 2.75rem; color: var(--ink-soft); text-decoration: none; white-space: nowrap; }
.nav-links a:hover { color: var(--ink); }
/* The place the reader is in: underlined, not only lighter. */
.nav-links a[aria-current] { color: var(--ink); text-decoration: underline; text-decoration-color: var(--local); text-decoration-thickness: 2px; text-underline-offset: 0.45rem; }
.gh { display: inline-flex; align-items: center; gap: 0.6rem; min-height: 2.75rem; padding: 0 0.9rem; border: 1px solid var(--line-strong); border-radius: 999px; background: var(--panel); color: var(--ink); text-decoration: none; font-size: 0.9rem; font-weight: 500; }
.gh:hover { color: var(--ink); background: var(--panel-2); }
.gh .sep { width: 1px; height: 1rem; background: var(--line-strong); }
.gh .ver { position: relative; top: 1px; font-size: 0.75rem; color: var(--local); }
/* Narrow screens: the mark and the release share the first row, the links get a second row
   that scrolls sideways, and the bar scrolls away with the page. */
@media (max-width: 62rem) {
  .nav { position: static; }
  .nav .wrap { gap: 0 1rem; }
  /* The row runs to the edge of the screen, and its end fades to show that it goes on. */
  .nav-links { order: 3; flex: 0 0 calc(100% + 1.5rem); margin-right: -1.5rem; gap: 1.25rem; overflow-x: auto; scrollbar-width: none; padding-right: 2.5rem; -webkit-mask-image: linear-gradient(90deg, #000 calc(100% - 2.5rem), transparent); mask-image: linear-gradient(90deg, #000 calc(100% - 2.5rem), transparent); }
  .nav-links::-webkit-scrollbar { display: none; }
  .nav-links a:focus-visible { outline-offset: -2px; }
  /* A keyboard user in the row sees every link, with its whole focus ring. */
  .nav-links:has(a:focus-visible) { flex-wrap: wrap; overflow: visible; padding-right: 0; -webkit-mask-image: none; mask-image: none; }
  /* The place the reader is in comes first, where it can be seen. With the keyboard the row keeps its written order. */
  .nav-links a[aria-current] { order: -1; }
  .nav-links:has(a:focus-visible) a[aria-current] { order: 0; }
}
/* Where the bar stays at the top, a jump or a focus must not end up under it. */
@media (min-width: 62.01rem) {
  #main, main a, footer a, .wide { scroll-margin-top: 5rem; }
}
/* Phones: the pill shows the release alone, so it fits beside the mark. The word stays for screen readers. */
@media (max-width: 30rem) {
  .nav .wrap { gap: 0 0.5rem; }
  .gh { padding: 0 0.7rem; }
  .gh-label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  .gh .sep { display: none; }
}
@media print { .nav { position: static; } }

/* ---------- footer of the site ---------- */
footer { padding-top: 4.5rem; padding-bottom: 3.5rem; }
.foot { border-top: 1px solid var(--line); padding-top: 1.75rem; display: flex; flex-wrap: wrap; gap: 1rem 2rem; align-items: center; font-size: 0.9rem; color: var(--ink-faint); }
.foot a { color: var(--ink-soft); }
.foot > a { display: inline-flex; align-items: center; min-height: 2.75rem; }
.foot .wordmark { color: var(--ink); font-weight: 800; text-decoration: none; }
.foot a:hover { color: var(--ink); }
.foot .wordmark:hover { text-decoration: underline; }
.foot .credit { flex: 1 1 auto; text-align: right; }
@media (max-width: 60rem) { .foot .credit { text-align: left; } }
@media (max-width: 32rem) {
  .foot { gap: 0 1.5rem; }
  .foot .credit { margin-top: 0.5rem; }
}

/* ---------- parts that the home page and the articles share ---------- */
.kicker, .eyebrow { font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--local); }

/* Figures: a rule on top, the figure, what it counts. */
.stats { margin-top: 2.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 2.25rem 1.25rem; }
.stat { border-top: 2px solid var(--local); padding-top: 1.25rem; }
.stat .big, .stat-num { font-size: 3.5rem; font-weight: 700; letter-spacing: -0.04em; line-height: 1; }
.stat p, .stat-cap { margin: 0.75rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }
.stat p code { color: var(--ink); }

/* The run record: one form for a run, on every page. Never wider than 40rem. The bar names it and
   says whose receipt it is. Then the log, when the source printed one. Then the receipt: a label and
   an entry per line, in the order task, worker, checks, main branch. What the source does not give is
   left out. The last line is the recorded verdict, or the review when no verdict was recorded, on the
   tint of the frontier side. A log alone (.terminal) has the same frame. */
.record, .terminal { max-width: 40rem; margin: 0; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); overflow: hidden; }
.record-bar { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 0.1rem 1.5rem; padding: 0.65rem 1.5rem; font-size: 0.82rem; color: var(--ink-faint); }
.record-bar b { font-size: 0.95rem; font-weight: 600; color: var(--ink); }
.record-lines { margin: 0; }
.record-lines div { display: grid; grid-template-columns: 6rem minmax(0, 1fr); gap: 0 1rem; align-items: baseline; padding: 0.5rem 1.5rem; border-top: 1px solid var(--line); }
.record-lines dt { font-size: 0.82rem; color: var(--ink-faint); }
.record-lines dd { margin: 0; font-size: 0.95rem; line-height: 1.5; color: var(--ink); text-wrap: pretty; }
.record-lines .ruling { border-top-color: var(--frontier-edge); background: var(--frontier-tint); }
.record-lines .ruling dt { color: var(--frontier); }
.record-lines .word { font-size: 1.25rem; font-weight: 700; letter-spacing: -0.02em; line-height: 1.4; }
/* Who did the typing: green for a local model, amber for a frontier one. The name says it too. */
.by-local { color: var(--local); }
.by-frontier { color: var(--frontier); }
@media (max-width: 32rem) {
  .record-bar, .record-lines div { padding-left: 1.25rem; padding-right: 1.25rem; }
  .record-lines div { grid-template-columns: 5rem minmax(0, 1fr); }
}
/* Under 20rem is no phone at the normal text size, but a phone whose reader has set large text. What
   stays whole elsewhere may be wider than that screen, so a command breaks there. */
@media (max-width: 19.99rem) {
  p code { white-space: normal; overflow-wrap: anywhere; }
  .record-lines div { grid-template-columns: minmax(0, 1fr); }
}
/* Paper: a heading stays with what follows it, and nothing in a frame is cut in two. The footer is low,
   so that the last sheet does not hold one line alone. */
@media print {
  h2, h3, .kicker, .sec-mark { break-after: avoid; }
  .stat, .record, .terminal, .tier, .chart, .closing, .foot, pre { break-inside: avoid; }
  footer { padding-top: 2rem; padding-bottom: 0; }
  .foot { row-gap: 0; }
}

/* ==========================================================================
   Articles only from here on. index.html has no <article>.
   ========================================================================== */

/* ---------- the column ----------
   Text keeps to 40rem in the middle of the grid of the home page. Evidence that needs more room says
   "max-width: none" and gets the whole grid. The side margins belong to these two rules: every
   other rule for a child of a section sets only the space above it. */
article { padding-top: 2.5rem; overflow-wrap: break-word; }
article > *, article > section > * { max-width: 40rem; margin-left: auto; margin-right: auto; }
article > section { max-width: none; padding-top: 2.75rem; }

/* ---------- title block ---------- */
.eyebrow { margin: 0; line-height: 1.6; }
article h1 { margin: 0.75rem 0 0; font-size: clamp(2.2rem, 6vw, 3.1rem); line-height: 1.05; letter-spacing: -0.035em; font-weight: 700; text-wrap: balance; }
.standfirst { margin: 1.25rem 0 0; font-size: 1.15rem; line-height: 1.55; color: var(--ink-soft); }
article .record, article .terminal { margin: 1.75rem auto 0; }
.term-cap, .wide figcaption, .full { margin-top: 0.75rem; font-size: 0.88rem; line-height: 1.6; color: var(--ink-faint); }
article > header + p { margin-top: 2.25rem; }

/* ---------- section headings: a hairline, the number where there is one, the heading ---------- */
article h2 { margin-top: 0; margin-bottom: 0; font-size: clamp(1.4rem, 3vw, 1.6rem); line-height: 1.2; letter-spacing: -0.025em; font-weight: 700; text-wrap: balance; }
article section > h2, .sec-mark { padding-top: 1.5rem; border-top: 1px solid var(--line); }
.sec-mark { display: flex; align-items: baseline; gap: 0.9rem; }
.sec-mark .n { flex: none; color: var(--local); font-size: 0.9rem; }
article h3 { margin-top: 2.25rem; margin-bottom: 0; font-size: 1.25rem; line-height: 1.3; letter-spacing: -0.02em; font-weight: 600; text-wrap: balance; }

/* ---------- reading text ---------- */
article p, article ul, article ol { margin-top: 1.15rem; margin-bottom: 0; }
article p, article li { font-size: 1.125rem; line-height: 1.7; color: var(--ink-read); text-wrap: pretty; }
article ul, article ol { padding-left: 1.4rem; }
article li + li { margin-top: 0.6rem; }
article li::marker { color: var(--ink-faint); }
article h3 + p, article h3 + ul { margin-top: 0.75rem; }
article strong { color: var(--ink); font-weight: 600; }
article code, article section p .mono { color: var(--ink); font-size: 0.92em; }
article a code { color: inherit; }
/* A quote: something said, asked or ruled. It is set apart by its size, its ink and a neutral rule:
   a quote belongs to neither side, so it has neither colour. */
article blockquote { margin-top: 1.75rem; margin-bottom: 0; padding-left: 1.25rem; border-left: 2px solid var(--line-strong); color: var(--ink); font-size: 1.25rem; line-height: 1.5; text-wrap: pretty; }
article blockquote p { margin-top: 0; font-size: inherit; line-height: inherit; color: inherit; }
article blockquote + p { margin-top: 1.75rem; }

/* ---------- typed and printed text ----------
   One dark box for commands, logs and listings, dark in both schemes. Long lines wrap, so nothing is
   hidden at the side; a copied command stays one line. What wraps goes on set in, so that it is not
   read as the next command. */
article pre { margin-top: 1.5rem; margin-bottom: 0; padding: 0.85rem 1.5rem; border: 1px solid var(--line); border-radius: 16px; background: var(--code-bg); color: var(--code-ink); font-size: 0.8rem; line-height: 1.65; white-space: pre-wrap; overflow-wrap: anywhere; text-indent: 2ch hanging each-line; }
article pre code { color: inherit; font-size: inherit; }
article pre .c, article pre .comment { color: var(--code-dim); }
article pre .err { color: var(--code-fail); }
article .record pre, article .terminal pre { margin-top: 0; border-width: 0; border-radius: 0; }
article .record pre { border-top-width: 1px; }
/* A box with a line that is longer than the column holds, 76 characters, gets more room. */
article pre.block { max-width: 48rem; }
/* Phones: a comment behind a command has no room there. It stands under its command, set in twice as
   far as a wrapped line, so that it is not read as the heading of the next one. */
@media screen and (max-width: 47.99rem) {
  article pre .comment { display: inline-block; width: calc(100% - 2ch); padding-left: 2ch; }
}

/* ---------- figures in a row ---------- */
article .stats { grid-template-columns: repeat(2, minmax(0, 1fr)); }
article .stat-num { display: block; font-size: clamp(1.7rem, 4vw, 2.25rem); }
article .stat-cap { display: block; text-wrap: pretty; }
article .stats + * { margin-top: 2.5rem; }
@media (max-width: 63.99rem) {
  article .stat:last-child:nth-child(odd) { grid-column: 1 / -1; }
}
/* The narrowest phones: the longest figure, "58 -> 12-27", stays on one line. */
@media (max-width: 22.49rem) {
  article .stat-num { font-size: 1.4rem; white-space: nowrap; }
}
@media (min-width: 64rem) {
  article .stats { max-width: none; grid-template-columns: none; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); }
}

/* ---------- who does what ----------
   The pair of cards of the home page: amber ground for the frontier side, green for the local side, the
   plain panel for the person. Two cards stay in the column; more than two get the whole grid. */
.tiers { margin-top: 1.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 1rem; }
.tiers + p { margin-top: 1.75rem; }
.tier { padding: 1.35rem; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); }
.tier.frontier { background: var(--frontier-tint); border-color: var(--frontier-edge); }
.tier.local { background: var(--local-tint); border-color: var(--local-edge); }
.tier .who { margin: 0; font-size: 0.75rem; line-height: 1.6; letter-spacing: 0.12em; text-transform: uppercase; color: var(--ink-faint); }
.tier.frontier .who { color: var(--frontier); }
.tier.local .who { color: var(--local); }
.tier .role { margin: 0.6rem 0 0; font-size: 0.95rem; line-height: 1.5; color: var(--ink); }
.tier .cost { margin: 0.6rem 0 0; font-size: 0.9rem; line-height: 1.5; color: var(--ink-soft); }
@media (min-width: 40rem) and (max-width: 63.99rem) {
  .tiers { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .tier:last-child:nth-child(odd) { grid-column: 1 / -1; }
}
@media (min-width: 64rem) {
  .tiers { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  article .tiers:has(> :nth-child(3)) { max-width: none; grid-template-columns: none; grid-auto-flow: column; grid-auto-columns: minmax(0, 1fr); }
  .tiers:has(> :nth-child(3)) .tier { padding: 1.1rem; }
}

/* ---------- the bar chart ----------
   The bars stand on one line in a field 90px high, and each height is a percentage of it written in
   the page: 5, 3, 2 and 1 findings are 90, 54, 36 and 18px. So a bar must not shrink (flex: none),
   and the numbers and labels may not take room from the field. The bars count what a review found,
   not the work of a side, so they are grey. */
.chart { margin-top: 1.75rem; padding: 1.25rem 1.5rem 0.9rem; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); }
.chart .chart-title { margin: 0; font-size: 0.95rem; line-height: 1.5; font-weight: 600; color: var(--ink); }
.bars { display: flex; align-items: flex-end; gap: 0.6rem; height: 90px; margin: 2.6rem 0 1.6rem; }
.bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 0.35rem; height: 100%; justify-content: flex-end; position: relative; }
.bar { flex: none; width: 100%; max-width: 2.6rem; background: var(--ink-faint); border-radius: 3px 3px 0 0; }
.bar.zero { background: var(--line-strong); height: 3px; }
.bar-n { font-size: 0.75rem; color: var(--ink-soft); }
.bar-label { position: absolute; left: 0; right: 0; top: calc(100% + 0.35rem); text-align: center; font-size: 0.75rem; color: var(--ink-faint); }
@media (forced-colors: active) { .bar { forced-color-adjust: none; background: CanvasText; } }

/* ---------- tables: one receipt per row, in the frame of the run record ----------
   In a table of runs (.runs) everything between the name of the run and the last column was recorded, so
   it is monospace; a number is always. */
.tblwrap { margin-top: 2rem; overflow-x: auto; }
article table { margin-top: 2rem; width: 100%; border: 1px solid var(--line); border-radius: 16px; border-spacing: 0; background: var(--panel); font-size: 0.9rem; line-height: 1.6; }
article .tblwrap table { margin-top: 0; }
article caption { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
article th, article td { padding: 0.6rem 1.5rem 0.6rem 0; text-align: left; vertical-align: baseline; }
article th:first-child, article td:first-child { padding-left: 1.5rem; }
article th { font-size: 0.82rem; font-weight: 500; color: var(--ink-faint); text-wrap: balance; }
article td { border-top: 1px solid var(--line); color: var(--ink-soft); text-wrap: pretty; }
article td:first-child { color: var(--ink); font-weight: 600; }
.runs td:not(:first-child, :last-child), .runs td.num { font-family: var(--mono); font-size: 0.85rem; font-variant-numeric: tabular-nums; white-space: nowrap; color: var(--ink); }
.runs td.by-local { color: var(--local); }
.runs td.by-frontier { color: var(--frontier); }
.runs .num:not(:first-child) { text-align: right; padding-right: 2rem; }
.runs .totals td { border-top-color: var(--line-strong); background: var(--panel-2); color: var(--ink); font-weight: 600; }
.runs .totals td:first-child { border-bottom-left-radius: 15px; }
.runs .totals td:last-child { border-bottom-right-radius: 15px; }
article table + p { margin-top: 1.75rem; }
.tblwrap + p { margin-top: 1.75rem; }
/* The footnote of the scoreboard stands at the left edge of the table. Its inline style sets size and colour. */
article .tblwrap + p[style] { max-width: none; margin-top: 0.75rem; line-height: 1.6; }
/* Two columns stay in the column of the text. Three or four take what their words need, five or more
   the whole grid. */
@media (min-width: 48rem), print {
  article .tblwrap:has(th:nth-child(3)), article table:has(th:nth-child(3)) { max-width: none; }
  article table:has(th:nth-child(3)) { width: auto; min-width: min(40rem, 100%); margin-left: auto; margin-right: auto; }
  article table:has(th:nth-child(5)) { width: 100%; }
}
/* Until the grid has its full width, and on paper: closer columns, so that six of them fit without scrolling. */
@media (min-width: 48rem) and (max-width: 74.99rem), print {
  article th, article td { padding-right: 1rem; }
  .runs .num:not(:first-child) { padding-right: 1.25rem; }
}
/* Paper cannot scroll: a recorded cell may wrap there, but not a number and its unit. A row stays on one sheet. */
@media print {
  .tblwrap { overflow: visible; }
  .runs td:not(:first-child, :last-child, .num) { white-space: normal; }
  article tr { break-inside: avoid; }
}
/* Phones: a row is a few short lines, and nothing has to be scrolled sideways. The words that the
   column headings said come from the style attribute of the table: --u3 is a unit after the third
   cell, --l3 a label in front of it. A table that carries its words hides its heading row: the row in
   thead, or the first row where there is no thead. A table with two columns carries none and keeps
   its two headings, one above the other like the cells. Screens only: a sheet of paper is narrower
   than 48rem, and a table is printed as a table. */
@media screen and (max-width: 47.99rem) {
  article table, article thead, article tbody, article th, article td { display: block; }
  article tr { display: block; padding: 0.85rem 1.25rem; border-top: 1px solid var(--line); }
  article thead tr, article table[style] tbody > tr:first-child, article table[style] tbody:first-child > tr:first-child + tr { border-top: 0; }
  article table[style] thead tr, article table[style] tbody:first-child > tr:first-child { position: absolute; width: 1px; height: 1px; padding: 0; overflow: hidden; clip-path: inset(50%); }
  article th, article td, article th:first-child, article td:first-child, .runs .num:not(:first-child) { padding: 0; border-top: 0; text-align: left; }
  .runs tr { display: grid; grid-template-columns: 8.25rem minmax(0, 1fr); align-items: baseline; gap: 0.1rem 0.75rem; }
  .runs td:not(:first-child, :last-child), .runs td.num { font-size: 0.8rem; }
  .runs th, .runs td.review, .runs .totals td:last-child { grid-column: 1 / -1; }
  .runs tr:has(.review) td:first-child { grid-column: 1 / -1; }
  .runs .totals { background: var(--panel-2); border-top-color: var(--line-strong); border-radius: 0 0 15px 15px; }
  .runs .totals td { background: none; }
  .runs td:nth-child(1)::after { content: var(--u1); }
  .runs td:nth-child(3)::after { content: var(--u3); }
  .runs td:nth-child(4)::after { content: var(--u4); }
  .runs td:nth-child(5)::after { content: var(--u5); }
  .lines tr { display: block; }
  /* The second selector is for a number cell: it has to win over the padding of 0 above. */
  .lines td:not(:first-child), .runs.lines td:not(:first-child) { display: flow-root; margin-top: 0.4rem; padding-left: 6.5rem; line-height: 1.4rem; white-space: normal; }
  .lines td::before { float: left; width: 5.5rem; margin-left: -6.5rem; font-family: var(--sans); font-size: 0.82rem; font-weight: 400; line-height: 1.4rem; color: var(--ink-faint); white-space: normal; }
  .lines td:nth-child(2)::before { content: var(--l2); }
  .lines td:nth-child(3)::before { content: var(--l3); }
  .lines td:nth-child(4)::before { content: var(--l4); }
  .lines td:nth-child(5)::before { content: var(--l5); }
  .lines td:nth-child(6)::before { content: var(--l6); }
}
/* The narrowest phones: one cell per line. */
@media screen and (max-width: 22.49rem) {
  .runs tr { grid-template-columns: minmax(0, 1fr); }
}

/* ---------- diagrams ----------
   As wide as the grid, with the edges of the header and the tables. On a phone the diagram keeps a
   size that can be read (60rem) and scrolls inside its own frame while the caption stays. Paper gets
   the whole diagram and no link. */
.wide, .full { max-width: none; }
.wide { margin-top: 2.25rem; margin-bottom: 0; }
.wide img { display: block; width: 100%; height: auto; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); }
.wide:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; }
.full { margin-top: 0; }
.full a { display: inline-block; line-height: 44px; }
.full + p { margin-top: 1.25rem; }
@media screen and (max-width: 760px) {
  .wide { overflow-x: auto; padding-bottom: 0.6rem; scrollbar-color: var(--ink-faint) transparent; }
  .wide img { max-width: none; width: 60rem; }
  .wide figcaption { left: 0; position: sticky; }
}
@media print { .full { display: none; } .wide { margin-bottom: 2.8rem; } }

/* ---------- the end of an article ----------
   A paragraph with the class "closing" leads to the post before or after. It looks like a post card
   of the home page: the label, the title, the sentence. The whole card is its one link. */
.all-posts { margin-top: 2.75rem; line-height: 1.6; }
.all-posts a { display: inline-flex; align-items: center; min-height: 2.75rem; font-size: 0.95rem; }
article .closing { position: relative; margin-top: 2.75rem; padding: 1.5rem; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); font-size: 0.9rem; line-height: 1.6; color: var(--ink-soft); }
article .closing:hover { border-color: var(--line-strong); }
article .closing strong { display: block; font-family: var(--mono); font-size: 0.75rem; font-weight: 400; color: var(--ink-faint); }
article .closing a { display: block; margin: 0.6rem 0 0.5rem; font-size: 1.2rem; font-weight: 600; color: var(--ink); text-decoration: none; text-wrap: balance; }
/* The sentence of the card starts its own line, so it starts with a capital. The colon and the dash
   that join the three parts in the sentence are for a screen reader. */
article .closing .sum { display: block; }
article .closing .sum::first-letter { text-transform: uppercase; }
article .closing a::after { content: ""; position: absolute; inset: 0; border-radius: 16px; }
article .closing a:focus-visible { outline: none; }
article .closing a:focus-visible::after { outline: 2px solid var(--local); outline-offset: 3px; }
article .closing + .all-posts { margin-top: 0.5rem; }
/* The closing note: what the model did and what the owner did. */
.footnote { margin-top: 1.5rem; padding-top: 1.5rem; border-top: 1px solid var(--line); font-size: 0.95rem; line-height: 1.6; color: var(--ink-soft); }
.footnote + .footnote { margin-top: 0.75rem; padding-top: 0; border-top: 0; }

/* ---------- commands ----------
   A command in the text, a list, a cell, an entry or a heading moves to the next line whole, and the
   comma or the bracket beside it stays with it. One of more than 25 characters has the class "long":
   it can be wider than a phone, so there it wraps, at a space or behind a slash, never in a word with
   a hyphen. The places behind the slashes are written in the page (wbr) and are for phones only. */
article :is(li, td, dd, h2) code, .footnote .mono { white-space: nowrap; }
@media (max-width: 47.99rem) {
  article code.long { white-space: normal; overflow-wrap: anywhere; }
}
@media (min-width: 48rem) {
  article wbr { display: none; }
}
/* Large text on a phone, as above. */
@media (max-width: 19.99rem) {
  article :is(li, td, dd, h2) code, article .nb, article .footnote .mono { white-space: normal; overflow-wrap: anywhere; }
}
/* Phones: tighter cards and a tighter label. */
@media (max-width: 32rem) {
  .eyebrow { letter-spacing: 0.1em; }
  article pre { padding-left: 1.2rem; padding-right: 1.2rem; }
  .tier { padding: 1.25rem; }
  .chart { padding-left: 1.25rem; padding-right: 1.25rem; }
  article .closing { padding: 1.25rem; }
}
`````

## STEP 2
FILE: tools/site_check.py
KIND: edit_file
OLD is lines 113 to 115 of the file (3 lines). Its first line is `waiting = dict.fromkeys(sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8")))` and its last line is `return "docs/sitemap.xml lists no page"`.
NEW has 4 lines.

OLD:
`````text
    waiting = dict.fromkeys(sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8")))
    if not waiting:
        return "docs/sitemap.xml lists no page"
`````

NEW:
`````text
    pages = sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8"))
    if not pages:
        return "docs/sitemap.xml lists no page"
    waiting = dict.fromkeys([*pages, STYLESHEET])
`````

## STEP 3
FILE: tools/site_check.py
KIND: edit_file
OLD is lines 24 to 25 of the file (2 lines). Its first line is `PYPI = "https://pypi.org/pypi/dirtywork/{}/json"` and its last line is `PAUSE_SECONDS = 15`.
NEW has 4 lines.

OLD:
`````text
PYPI = "https://pypi.org/pypi/dirtywork/{}/json"
PAUSE_SECONDS = 15
`````

NEW:
`````text
PYPI = "https://pypi.org/pypi/dirtywork/{}/json"
# Every page takes its look from this file, and the sitemap does not list it.
STYLESHEET = "https://dirtywork.run/assets/site.css"
PAUSE_SECONDS = 15
`````

## STEP 4
FILE: tools/site_check.py
KIND: edit_file
OLD is lines 6 to 8 of the file (3 lines). Its first line is `site_check.py pages                 every page of the sitemap loads` and its last line is `Exit 0: yes. Exit 1: no. Exit 2: it could not be found out.`.
NEW has 3 lines.

OLD:
`````text
    site_check.py pages                 every page of the sitemap loads

Exit 0: yes. Exit 1: no. Exit 2: it could not be found out.
`````

NEW:
`````text
    site_check.py pages                 every page of the sitemap loads, and so does the stylesheet

Exit 0: yes. Exit 1: no. Exit 2: it could not be found out.
`````

## STEP 5
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 176 to 180 of the file (5 lines). Its first line is `def test_pages_names_the_page_that_never_loads(site, tmp_path, monkeypatch, capsys):` and its last line is `assert capsys.readouterr().err == f"{SITE}gone.html does not load (404)\n"`.
NEW has 6 lines.

OLD:
`````text
def test_pages_names_the_page_that_never_loads(site, tmp_path, monkeypatch, capsys):
    _sitemap(tmp_path, "", "gone.html")
    monkeypatch.setattr(site, "fetch_status", lambda url: "404" if "gone" in url else "200")
    assert site.main(["pages"]) == 1
    assert capsys.readouterr().err == f"{SITE}gone.html does not load (404)\n"
`````

NEW:
`````text
@pytest.mark.parametrize("gone", ["gone.html", "assets/site.css"])
def test_pages_names_the_address_that_never_loads(site, tmp_path, monkeypatch, capsys, gone):
    _sitemap(tmp_path, "", "gone.html")
    monkeypatch.setattr(site, "fetch_status", lambda url: "404" if gone in url else "200")
    assert site.main(["pages"]) == 1
    assert capsys.readouterr().err == f"{SITE}{gone} does not load (404)\n"
`````

## STEP 6
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 169 to 172 of the file (4 lines). Its first line is `asked, answers = [], ["200", "404", "200"]` and its last line is `assert asked == [SITE, f"{SITE}new.html", f"{SITE}new.html"]`.
NEW has 4 lines.

OLD:
`````text
    asked, answers = [], ["200", "404", "200"]
    monkeypatch.setattr(site, "fetch_status", lambda url: asked.append(url) or answers.pop(0))
    assert site.main(["pages"]) == 0
    assert asked == [SITE, f"{SITE}new.html", f"{SITE}new.html"]
`````

NEW:
`````text
    asked, answers = [], ["200", "404", "200", "200"]
    monkeypatch.setattr(site, "fetch_status", lambda url: asked.append(url) or answers.pop(0))
    assert site.main(["pages"]) == 0
    assert asked == [SITE, f"{SITE}new.html", f"{SITE}assets/site.css", f"{SITE}new.html"]
`````

## STEP 7
Check the result. First run this one command:

    wc -l docs/assets/site.css && sha256sum docs/assets/site.css tests/test_site_check.py tools/site_check.py

It must print exactly these 4 lines:

    450 docs/assets/site.css
    e09b83e3a6cb0f4a5bbb5a49f0c6380783efdddad53a5c47bca23796d014d814  docs/assets/site.css
    39b54271872ce7cf91c6b67e815fe41fdb2737008336808a5017e015adc2d533  tests/test_site_check.py
    6bbdf1d8d6f38f51d15600d0162459b4f5c24d59dd97dc8bd68ef9f746a4f2e0  tools/site_check.py

If the line for `docs/assets/site.css` from `wc -l` says 449, the newline after its last line is missing: run `printf '\n' >> docs/assets/site.css` and run the check again. If it says 450 and the sum differs, a character changed in the copy: write the file again with write_file from its CONTENT block, character for character.
When all lines match, run `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py`. It must report 33 passed. If it does not, change no file and put its output into the finish summary.
When everything matches, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a sum does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped, a long line that was wrapped or cut, a changed indentation, a blank line that was dropped or added, an entity such as `&nbsp;` or `&middot;` that was turned into its character, a backslash that was doubled or dropped, or a closing bracket or quote that was dropped or added on the last line of a block. Correct it with one edit_file and check again. If the sums still differ after two corrections, finish and report the lines you got.
``````

## Brief 2

Brief sha256, first 16: `9a544582836df63e`. Starts from brief 1's accepted branch.

``````text
The home page of the website, `docs/index.html`, now takes its shared rules from the stylesheet `docs/assets/site.css` and keeps only its own rules in the page. It also gets seven small changes that the owner chose. Three tests are added for the home page and the stylesheet, with the small helpers that they share.

Touch ONLY these 2 files: `docs/index.html`, `tests/test_site_check.py`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
Do the steps in the order given, STEP 1 to STEP 23. Send one tool call per step. Do not collect several steps into one call.
A step of KIND edit_file changes a file that exists: call edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Never use write_file for a file that was there before this task.
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit. If the same step fails three times, stop: finish and say which step it was and what the error said.
read_file shows only a part of a long file. To see the lines quoted for a step, pass `offset` (how many lines to skip before the first line you want) and `limit` (how many lines to show).
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again.
Within a file the steps go from the bottom of the file to the top, so the line numbers quoted for a step are those of the file as it is when that step's turn comes.
Each OLD occurs exactly once in its file and is made of whole lines.
Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Blank lines inside a block are real and must be kept. Every block is plain ASCII.
Copy every backslash and quote character exactly as written in a block, and do not re-escape anything: the blocks are source text, and a backslash or a quote must arrive in the file as it is shown here.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/index.html
KIND: edit_file
OLD is line 509 of the file, one line.
NEW has 1 line.

OLD:
`````text
    <span class="wordmark">dirtywork<span class="dot">.</span></span>
`````

NEW:
`````text
    <a class="wordmark" href="/">dirtywork<span class="dot">.</span></a>
`````

## STEP 2
FILE: docs/index.html
KIND: edit_file
OLD is line 469 of the file, one line.
NEW has 16 lines.

OLD:
`````text
  <p class="note">The first two figures are from <a href="one-line-one-report.html">One Line, One Report</a> (2026-12-31). Batch trial on a Mac with 12 cores for Docker, 3 CPUs and 6 GB per run. $0 is the price: a local model charges nothing per token. The electricity is yours.</p>
`````

NEW:
`````text
  <p class="note">The first two figures are from <a href="one-line-one-report.html">One Line, One Report</a> <span class="nb">(2026-12-31)</span>. Batch trial on a Mac with 12 cores for Docker, 3&nbsp;CPUs and 6&nbsp;GB per run. $0 is the price: a local model charges nothing per token. The electricity is yours.</p>
  <div class="receipt">
    <div>
      <h3>Every run leaves a transcript. The review adds the verdict.</h3>
      <p><code>dirtywork runs list</code> shows every run. In this one Codex CLI wrote the brief, checked the result on the host and recorded the verdict.</p>
    </div>
    <figure class="record">
      <figcaption class="record-bar"><b>Run record</b><span>Receipt from <a href="there-was-nothing-to-format.html">There Was Nothing to Format</a> <span class="nb">(2026-08-29)</span></span></figcaption>
      <dl class="record-lines">
        <div><dt>Task</dt><dd>Edge-case tests for a formatting module</dd></div>
        <div><dt>Checks</dt><dd>Typecheck passed. Tests <span class="nb">31 of 31</span> focused, <span class="nb">112 of 112</span> overall</dd></div>
        <div><dt>Main branch</dt><dd>Untouched</dd></div>
        <div class="ruling"><dt>Verdict</dt><dd class="word">Accepted</dd></div>
      </dl>
    </figure>
  </div>
`````

## STEP 3
FILE: docs/index.html
KIND: edit_file
OLD is line 467 of the file, one line.
NEW has 1 line.

OLD:
`````text
    <div class="stat frontier"><div class="big">$0</div><p>Per worker run on your own hardware. Your frontier model only spends tokens on planning and review.</p></div>
`````

NEW:
`````text
    <div class="stat"><div class="big">$0</div><p>Per worker run on your own hardware. Your frontier model only spends tokens on planning and review.</p></div>
`````

## STEP 4
FILE: docs/index.html
KIND: edit_file
OLD is line 462 of the file, one line.
NEW has 1 line.

OLD:
`````text
  <div class="kicker frontier mono">Receipts, not testimonials</div>
`````

NEW:
`````text
  <div class="kicker mono">Receipts, not testimonials</div>
`````

## STEP 5
FILE: docs/index.html
KIND: edit_file
OLD is line 410 of the file, one line.
NEW has 1 line.

OLD:
`````text
      <img src="assets/worker-observatory-dark.png" width="2560" height="2948" loading="lazy" decoding="async" alt="Worker Observatory showing how many runs wait for review, an example run that needs review, and the list of runs.">
`````

NEW:
`````text
      <img src="assets/worker-observatory-dark.png" width="2560" height="2948" loading="lazy" decoding="async" alt="Worker Observatory showing an example run that needs review, with its Start Review, Accept and Reject controls and its changed lines, beside the list of runs.">
`````

## STEP 6
FILE: docs/index.html
KIND: edit_file
OLD is line 407 of the file, one line.
NEW has 1 line.

OLD:
`````text
    <div class="window-bar"><span class="lights" aria-hidden="true"><span></span><span></span><span></span></span><code>dirtywork dashboard --open</code><span>Worker Observatory</span></div>
`````

NEW:
`````text
    <div class="window-bar"><span class="lights" aria-hidden="true"><span></span><span></span><span></span></span><code>dirtywork dashboard <span class="nb">--open</span></code><span>Worker Observatory &middot; sample data</span></div>
`````

## STEP 7
FILE: docs/index.html
KIND: edit_file
OLD is line 356 of the file, one line.
NEW has 1 line.

OLD:
`````text
      <div class="drivers"><span>Driven by</span><span>Claude Code</span><span>Codex CLI</span><span>Grok Build</span></div>
`````

NEW:
`````text
      <div class="drivers">Driven by <b>Claude Code</b>, <b>Codex CLI</b> or <b>Grok Build</b></div>
`````

## STEP 8
FILE: docs/index.html
KIND: edit_file
OLD is lines 316 to 319 of the file (4 lines). Its first line is `.closing .install-row code { padding: 0.75rem; }` and its last line is `}`.
NEW has 7 lines.

OLD:
`````text
    .closing .install-row code { padding: 0.75rem; }
    .foot { gap: 0 1.5rem; }
    .foot .credit { margin-top: 0.5rem; }
  }
`````

NEW:
`````text
    .closing .install-row code { padding: 0.75rem; }
  }
  /* Paper: the commands get a line round them, because their ground is white there, and no card is cut in two. */
  @media print {
    .card pre { border: 1px solid var(--line); }
    .features > div, .card, .receipt, .post { break-inside: avoid; }
  }
`````

## STEP 9
FILE: docs/index.html
KIND: edit_file
OLD is lines 304 to 307 of the file (4 lines). Its first line is `.btn { justify-content: center; }` and its last line is `.drivers span + span { padding: 0.15rem 0.45rem; }`.
NEW has 1 line.

OLD:
`````text
    .btn { justify-content: center; }
    .drivers { gap: 0.4rem; }
    .drivers span:first-child { flex: 1 1 100%; }
    .drivers span + span { padding: 0.15rem 0.45rem; }
`````

NEW:
`````text
    .btn { justify-content: center; }
`````

## STEP 10
FILE: docs/index.html
KIND: edit_file
OLD is lines 292 to 293 of the file (2 lines). Its first line is `@media (min-width: 64rem) {` and its last line is `.features, .grid-lines { grid-template-columns: repeat(4, minmax(0, 1fr)); }`.
NEW has 3 lines.

OLD:
`````text
  @media (min-width: 64rem) {
    .features, .grid-lines { grid-template-columns: repeat(4, minmax(0, 1fr)); }
`````

NEW:
`````text
  @media (min-width: 64rem) {
    .receipt { grid-template-columns: minmax(0, 1fr) minmax(0, 40rem); }
    .features, .grid-lines { grid-template-columns: repeat(4, minmax(0, 1fr)); }
`````

## STEP 11
FILE: docs/index.html
KIND: edit_file
OLD is lines 274 to 281 of the file (8 lines). Its first line is `.closing .install-row code { flex: 0 1 auto; padding: 0.75rem 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.95rem; }` and its last line is `@media (max-width: 60rem) { .foot .credit { text-align: left; } }`.
NEW has 1 line.

OLD:
`````text
  .closing .install-row code { flex: 0 1 auto; padding: 0.75rem 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.95rem; }
  footer { padding-top: 4.5rem; padding-bottom: 3.5rem; }
  .foot { border-top: 1px solid var(--line); padding-top: 1.75rem; display: flex; flex-wrap: wrap; gap: 1rem 2rem; align-items: center; font-size: 0.9rem; color: var(--ink-faint); }
  .foot a { color: var(--ink-soft); }
  .foot > a { display: inline-flex; align-items: center; min-height: 2.75rem; }
  .foot .wordmark { color: var(--ink); font-weight: 800; }
  .foot .credit { flex: 1 1 auto; text-align: right; }
  @media (max-width: 60rem) { .foot .credit { text-align: left; } }
`````

NEW:
`````text
  .closing .install-row code { flex: 0 1 auto; padding: 0.75rem 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.95rem; }
`````

## STEP 12
FILE: docs/index.html
KIND: edit_file
OLD is lines 251 to 257 of the file (7 lines). Its first line is `.stats { margin-top: 2.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 2.25rem 1.25rem; }` and its last line is `.stat p code { color: var(--ink); }`.
NEW has 6 lines.

OLD:
`````text
  .stats { margin-top: 2.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 2.25rem 1.25rem; }
  .stats + .note { margin-top: 2rem; }
  .stat { border-top: 2px solid var(--local); padding-top: 1.25rem; }
  .stat.frontier { border-top-color: var(--frontier); }
  .stat .big { font-size: 3.5rem; font-weight: 700; letter-spacing: -0.04em; line-height: 1; }
  .stat p { margin: 0.75rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }
  .stat p code { color: var(--ink); }
`````

NEW:
`````text
  .stats + .note { margin-top: 2rem; max-width: 48rem; }
  /* What the run record shows, beside it: words left and card right, as in the hero. */
  .receipt { margin-top: 3rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 1.5rem 3rem; align-items: center; }
  .receipt h3 { margin: 0; max-width: 26rem; font-size: 1.25rem; line-height: 1.3; letter-spacing: -0.02em; font-weight: 600; text-wrap: balance; }
  .receipt p { margin: 0.75rem 0 0; max-width: 40rem; font-size: 0.95rem; color: var(--ink-soft); text-wrap: pretty; }
  .receipt p code { color: var(--ink); }
`````

## STEP 13
FILE: docs/index.html
KIND: edit_file
OLD is lines 234 to 236 of the file (3 lines). Its first line is `/* ---------- sections ---------- */` and its last line is `.kicker.frontier { color: var(--frontier); }`.
NEW has 1 line.

OLD:
`````text
  /* ---------- sections ---------- */
  .kicker { font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--local); }
  .kicker.frontier { color: var(--frontier); }
`````

NEW:
`````text
  /* ---------- sections ---------- */
`````

## STEP 14
FILE: docs/index.html
KIND: edit_file
OLD is lines 220 to 224 of the file (5 lines). Its first line is `.window-bar code { flex: 1 1 12rem; }` and its last line is `.window picture::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 18%; background: linear-gradient(transparent, var(--panel)); pointer-events: none; }`.
NEW has 8 lines.

OLD:
`````text
  .window-bar code { flex: 1 1 12rem; }
  .window picture { display: block; position: relative; }
  .window img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; object-position: top; }
  /* The picture is cropped to its top part; the fade shows that it goes on. */
  .window picture::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 18%; background: linear-gradient(transparent, var(--panel)); pointer-events: none; }
`````

NEW:
`````text
  /* The command has a line of its own when it needs one; the narrowest phones leave out the three lights for it. */
  .window-bar code { flex: 1 1 auto; }
  @media (max-width: 22.49rem) { .lights { display: none; } }
  .window picture { display: block; position: relative; }
  /* The picture is cropped to one run and its review: rows 690 to 2655 of 2948, from the top of the
     run's panel to the end of its diff. The short fade shows that it goes on. A new capture needs new values. */
  .window img { display: block; width: 100%; height: auto; aspect-ratio: 2560 / 1965; object-fit: cover; object-position: 0 70.2%; }
  .window picture::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 2.5%; background: linear-gradient(transparent, var(--panel)); pointer-events: none; }
`````

## STEP 15
FILE: docs/index.html
KIND: edit_file
OLD is lines 195 to 196 of the file (2 lines). Its first line is `.drivers { margin-top: 0.9rem; padding-top: 0.75rem; border-top: 1px solid var(--line); display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; font-size: 0.82rem; color: var(--ink-faint); }` and its last line is `.drivers span + span { padding: 0.15rem 0.6rem; border: 1px solid var(--line-strong); border-radius: 999px; color: var(--frontier); }`.
NEW has 2 lines.

OLD:
`````text
  .drivers { margin-top: 0.9rem; padding-top: 0.75rem; border-top: 1px solid var(--line); display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; font-size: 0.82rem; color: var(--ink-faint); }
  .drivers span + span { padding: 0.15rem 0.6rem; border: 1px solid var(--line-strong); border-radius: 999px; color: var(--frontier); }
`````

NEW:
`````text
  .drivers { margin-top: 0.9rem; padding-top: 0.75rem; border-top: 1px solid var(--line); font-size: 0.82rem; color: var(--ink-faint); }
  .drivers b { font-weight: 500; color: var(--frontier); }
`````

## STEP 16
FILE: docs/index.html
KIND: edit_file
OLD is lines 134 to 172 of the file (39 lines). Its first line is `#observatory { padding-top: 1.5rem; }` and its last line is `}`.
NEW has 5 lines.

OLD:
`````text
  #observatory { padding-top: 1.5rem; }

  /* ---------- nav ---------- */
  .nav { position: sticky; top: 0; z-index: 5; background: var(--nav-bg); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); border-bottom: 1px solid var(--line); }
  .nav .wrap { display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 0 2rem; padding-top: 0.5rem; padding-bottom: 0.5rem; }
  .brand { display: inline-flex; align-items: center; gap: 0.55rem; min-height: 2.75rem; color: var(--ink); text-decoration: none; font-weight: 800; font-size: 1.2rem; letter-spacing: -0.02em; }
  .brand:hover { color: var(--ink); }
  .brand-mark { width: 2.2rem; height: auto; fill: var(--mark); color: var(--ink); }
  .brand .dot, .wordmark .dot { color: var(--local); }
  .nav-links { display: flex; gap: 1.5rem; font-size: 0.9rem; flex: 1 1 auto; min-width: 0; }
  .nav-links a { display: inline-flex; align-items: center; min-height: 2.75rem; color: var(--ink-soft); text-decoration: none; white-space: nowrap; }
  .nav-links a:hover { color: var(--ink); }
  .gh { display: inline-flex; align-items: center; gap: 0.6rem; min-height: 2.75rem; padding: 0 0.9rem; border: 1px solid var(--line-strong); border-radius: 999px; background: var(--panel); color: var(--ink); text-decoration: none; font-size: 0.9rem; font-weight: 500; }
  .gh:hover { color: var(--ink); background: var(--panel-2); }
  .gh .sep { width: 1px; height: 1rem; background: var(--line-strong); }
  .gh .ver { position: relative; top: 1px; font-size: 0.75rem; color: var(--local); }
  /* Narrow screens: the mark and the release share the first row, the links get a second row
     that scrolls sideways, and the bar scrolls away with the page. */
  @media (max-width: 62rem) {
    .nav { position: static; }
    .nav .wrap { gap: 0 1rem; }
    /* The row runs to the edge of the screen, and its end fades to show that it goes on. */
    .nav-links { order: 3; flex: 0 0 calc(100% + 1.5rem); margin-right: -1.5rem; gap: 1.25rem; overflow-x: auto; scrollbar-width: none; padding-right: 2.5rem; -webkit-mask-image: linear-gradient(90deg, #000 calc(100% - 2.5rem), transparent); mask-image: linear-gradient(90deg, #000 calc(100% - 2.5rem), transparent); }
    .nav-links::-webkit-scrollbar { display: none; }
    .nav-links a:focus-visible { outline-offset: -2px; }
    /* A keyboard user in the row sees every link, with its whole focus ring. */
    .nav-links:has(a:focus-visible) { flex-wrap: wrap; overflow: visible; padding-right: 0; -webkit-mask-image: none; mask-image: none; }
  }
  /* Where the bar stays at the top, a jump or a focus must not end up under it. */
  @media (min-width: 62.01rem) {
    #observatory, main a, main button, footer a { scroll-margin-top: 5rem; }
  }
  /* Phones: the pill shows the release alone, so it fits beside the mark. The word stays for screen readers. */
  @media (max-width: 30rem) {
    .nav .wrap { gap: 0 0.5rem; }
    .gh { padding: 0 0.7rem; }
    .gh-label { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
    .gh .sep { display: none; }
  }
`````

NEW:
`````text
  #observatory { padding-top: 1.5rem; }
  /* Where the bar stays at the top, a jump or a focus must not end up under it. */
  @media (min-width: 62.01rem) {
    #observatory, main button { scroll-margin-top: 5rem; }
  }
`````

## STEP 17
FILE: docs/index.html
KIND: edit_file
OLD is lines 112 to 133 of the file (22 lines). Its first line is `html { scroll-behavior: smooth; }` and its last line is `section { padding-top: clamp(4.5rem, 10vw, 7.5rem); }`.
NEW has 1 line.

OLD:
`````text
  html { scroll-behavior: smooth; }
  @media (prefers-reduced-motion: reduce) { html { scroll-behavior: auto; } }
  body {
    margin: 0;
    background-color: var(--bg);
    color: var(--ink);
    font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", "Helvetica Neue", Arial, sans-serif;
    font-size: 1rem;
    line-height: 1.6;
  }
  code, pre, .mono { font-family: ui-monospace, "SF Mono", "JetBrains Mono", Menlo, "Cascadia Mono", monospace; }
  /* A command in running text stays in one piece: without this "--agent" breaks after its dashes. */
  p code, .nb { white-space: nowrap; }
  a { color: var(--local); text-underline-offset: 2px; }
  a:hover { color: var(--local-hover); }
  a:focus-visible, button:focus-visible { outline: 2px solid var(--local); outline-offset: 3px; border-radius: 6px; }
  .skip { position: absolute; left: -999px; }
  .skip:focus { left: 1rem; top: 1rem; z-index: 10; background: var(--panel); padding: 0.6rem 1rem; }
  .sr-only { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  /* Only the sides are set here: a padding shorthand would cancel the space above each section. */
  .wrap { max-width: 75rem; margin: 0 auto; padding-left: 1.5rem; padding-right: 1.5rem; }
  section { padding-top: clamp(4.5rem, 10vw, 7.5rem); }
`````

NEW:
`````text
  section { padding-top: clamp(4.5rem, 10vw, 7.5rem); }
`````

## STEP 18
FILE: docs/index.html
KIND: edit_file
OLD is lines 32 to 89 of the file (58 lines). Its first line is `<style>` and its last line is `/* A faint carbon-fibre weave on the ground, fainter in light. */`.
NEW has 3 lines.

OLD:
`````text
<style>
  /* Dark is the default look; a reader who asks for light gets light. */
  :root {
    color-scheme: dark light;
    --bg: #0A0D0A;
    --panel: #0F140F;
    --panel-2: #141A14;
    --code-bg: #070A07;
    --line: #232B23;
    --line-strong: #2A332A;
    --ink: #E8EEE8;
    --ink-soft: #A9B4AA;
    --ink-faint: #8A968B;
    --code-ink: #CFDCCF;
    --code-dim: #7A877B;
    --local: #4EC58C;
    --local-hover: #7FDDAE;
    --on-local: #06120B;
    --local-tint: #0E1912;
    --local-edge: #1E3A2A;
    --pill-bg: #17301F;
    --pill-ink: #7FDDAE;
    --frontier: #E0A962;
    --frontier-tint: #15120C;
    --frontier-edge: #3A2E1C;
    --mark: #E8A33D;
    --nav-bg: rgba(10, 13, 10, 0.86);
  }
  @media (prefers-color-scheme: light) {
    :root {
      --bg: #F7F8F6;
      --panel: #FFFFFF;
      --panel-2: #EEF1ED;
      --code-bg: #10150F;
      --line: #D9DFDA;
      --line-strong: #C9D1CB;
      --ink: #1B221D;
      --ink-soft: #4A544D;
      --ink-faint: #5C665F;
      --code-ink: #D6E2D6;
      --code-dim: #7C8A7D;
      --local: #0E7A4E;
      --local-hover: #0A5C3A;
      --on-local: #FFFFFF;
      --local-tint: #E2F0E8;
      --local-edge: #B9DCC8;
      --pill-bg: #E2F0E8;
      --pill-ink: #0A5C3A;
      --frontier: #8F5A16;
      --frontier-tint: #F4EBDD;
      --frontier-edge: #E2CCA8;
      --mark: #B8741C;
      --nav-bg: rgba(247, 248, 246, 0.9);
    }
  }

  * { box-sizing: border-box; }
  /* A faint carbon-fibre weave on the ground, fainter in light. */
`````

NEW:
`````text
<style>
  /* The house style is in assets/site.css. Here is only what no other page has. */
  /* A faint carbon-fibre weave on the ground, fainter in light. */
`````

## STEP 19
FILE: docs/index.html
KIND: edit_file
OLD is lines 7 to 8 of the file (2 lines). Its first line is `<link rel="icon" href="/favicon.svg" type="image/svg+xml">` and its last line is `<title>dirtywork</title>`.
NEW has 3 lines.

OLD:
`````text
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<title>dirtywork</title>
`````

NEW:
`````text
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="assets/site.css">
<title>dirtywork</title>
`````

## STEP 20
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 53 to 56 of the file (4 lines). Its first line is `assert 'id="writing"' in (DOCS / "index.html").read_text(encoding="utf-8")` and its last line is `# --- version ---`.
NEW has 26 lines.

OLD:
`````text
    assert 'id="writing"' in (DOCS / "index.html").read_text(encoding="utf-8")


# --- version ---
`````

NEW:
`````text
    assert 'id="writing"' in (DOCS / "index.html").read_text(encoding="utf-8")


def test_the_home_page_repeats_nothing_of_the_house_style():
    own = declarations(part(read("index.html"), "<style>", "</style>").removeprefix("<style>"))
    assert own & declarations(read(SHEET)) == set()
    assert [prop for _, _, prop in own if prop.startswith("--")] == []


def test_the_house_style_is_written_right():
    css = rules(read(SHEET))
    assert css.count("{") == css.count("}")
    # Two colons before one semicolon: the semicolon between two declarations is missing.
    assert re.findall(r"[^;{}]*:[^;{}]*:[^;{}]*[;}]", css) == []


def test_the_house_style_asks_no_other_site_and_uses_only_its_tokens():
    css = read(SHEET)
    own = part(read("index.html"), "<style>", "</style>")
    assert re.findall(r"@import|@font-face|url\(|https?:", css + own) == []
    tokens = {prop for _, _, prop in declarations(css) if prop.startswith("--")}
    used = set(re.findall(r"var\((--[\w-]+)", css + read("index.html")))
    assert {name for name in used - tokens if not re.fullmatch(r"--[lu]\d", name)} == set()


# --- version ---
`````

## STEP 21
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 31 to 33 of the file (3 lines). Its first line is `# --- the real docs/ ---` and its last line is `def test_the_website_names_one_version():`.
NEW has 37 lines.

OLD:
`````text
# --- the real docs/ ---

def test_the_website_names_one_version():
`````

NEW:
`````text
# --- the real docs/ ---

SHEET = "assets/site.css"


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def part(page: str, start: str, end: str) -> str:
    """The one piece of a page from `start` to the next `end`, both included."""
    assert page.count(start) == 1, start
    return start + page.split(start)[1].split(end)[0] + end


def rules(css: str) -> str:
    """A stylesheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def declarations(css: str) -> set[tuple[str, str, str]]:
    """Every (media query, selector, property) that a stylesheet sets."""
    found, blocks = set(), []
    for text, mark in re.findall(r"([^{};]*)([{};])", rules(css)):
        text = " ".join(text.split())
        if mark == "{":
            blocks.append(text)
            continue
        if blocks and ":" in text:
            media = " ".join(block for block in blocks if block.startswith("@"))
            found |= {(media, one.strip(), text.split(":")[0]) for one in blocks[-1].split(",")}
        if mark == "}":
            blocks.pop()
    return found


def test_the_website_names_one_version():
`````

## STEP 22
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 3 to 4 of the file (2 lines). Its first line is `import json` and its last line is `import subprocess`.
NEW has 3 lines.

OLD:
`````text
import json
import subprocess
`````

NEW:
`````text
import json
import re
import subprocess
`````

## STEP 23
Check the result. First run this one command:

    sha256sum docs/index.html tests/test_site_check.py

It must print exactly these 2 lines:

    d659b017dd6cba14c0767c520b9beecc7fcf53a797fa8e33b341d62a3de8b433  docs/index.html
    df769cc7298dc12ac4753697b2968e6ee3d981e18b350bf15e37ee0eb645688d  tests/test_site_check.py

When all lines match, run `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py`. It must report 36 passed. If it does not, change no file and put its output into the finish summary.
When everything matches, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a sum does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped, a long line that was wrapped or cut, a changed indentation, a blank line that was dropped or added, an entity such as `&nbsp;` or `&middot;` that was turned into its character, a backslash that was doubled or dropped, or a closing bracket or quote that was dropped or added on the last line of a block. Correct it with one edit_file and check again. If the sums still differ after two corrections, finish and report the lines you got.
``````

## Brief 3

Brief sha256, first 16: `f2e946c56ce0b398`. Starts from brief 2's accepted branch.

``````text
The 13 article pages of the website get the home page's header, footer and stylesheet. A short script does that for all 13 pages at once. After it, five pages get eight small edits, one date in the sitemap changes, and the tests are brought up to date.

Touch ONLY these 15 files: `docs/building-localagent.html`, `docs/every-failure-was-the-harness.html`, `docs/how-do-i-get-your-setup.html`, `docs/it-worked-every-time-before.html`, `docs/nothing-changed.html`, `docs/ollama-claude-desktop.html`, `docs/one-line-one-report.html`, `docs/orchestrator-setup.html`, `docs/sitemap.xml`, `docs/the-reviews-outranked-the-spec.html`, `docs/the-tool-renamed-itself.html`, `docs/there-was-nothing-to-format.html`, `docs/what-the-meter-said.html`, `docs/you-dont-need-a-chainsaw.html`, `tests/test_site_check.py`. The helper `convert_articles.py` of STEP 1 is the one file besides them; STEP 2 removes it again.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
Do the steps in the order given, STEP 1 to STEP 15. Send one tool call per step. Do not collect several steps into one call.
A step of KIND write_file makes a new file: call write_file once, with `path` set to the FILE of the step and `content` set to the whole CONTENT block followed by one newline. Never write a file in pieces, and never use append_file for it.
A step of KIND edit_file changes a file that exists: call edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Never use write_file for a file that was there before this task. The one exception is the helper of STEP 1: STEP 2 says when to write it again.
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit. If the same step fails three times, stop: finish and say which step it was and what the error said.
read_file shows only a part of a long file. To see the lines quoted for a step, pass `offset` (how many lines to skip before the first line you want) and `limit` (how many lines to show).
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again.
Within a file the steps go from the bottom of the file to the top, so the line numbers quoted for a step are those of the file as it is when that step's turn comes.
Each OLD occurs exactly once in its file and is made of whole lines.
STEP 2 is an exception to your standing rule that files are never changed through bash. The maintainer decided it for this task: the 13 pages get the same change, and a script makes it the same way on each. Only the one command of STEP 2 is covered. In every other step, change files with write_file and edit_file only.
`convert_articles.py` is a helper for this task and not part of the result. STEP 2 removes it. It must not be there when you finish.
The script of STEP 2 changes all 13 article pages. Your own edits, STEP 3 to STEP 14, go to 7 files: `docs/every-failure-was-the-harness.html`, `docs/how-do-i-get-your-setup.html`, `docs/ollama-claude-desktop.html`, `docs/sitemap.xml`, `docs/there-was-nothing-to-format.html`, `docs/what-the-meter-said.html`, `tests/test_site_check.py`. The other pages are changed by the script alone: never edit one of them by hand.
Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Blank lines inside a block are real and must be kept. Every block is plain ASCII.
Copy every backslash and quote character exactly as written in a block, and do not re-escape anything: the blocks are source text, and a backslash or a quote must arrive in the file as it is shown here.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: convert_articles.py
KIND: write_file
The file does not exist yet. CONTENT has 101 lines. Its last line is `print(len(done), "articles converted")`, and the file ends with one newline after it.

CONTENT:
`````text
"""Moves the 13 articles in docs/ into the house style. Used once, not kept."""
import html
import re
from pathlib import Path

DOCS = Path("docs")
ICON = '<link rel="icon" href="/favicon.svg" type="image/svg+xml">\n'
SCHEME = '<meta name="color-scheme" content="dark light">\n'
ALL_POSTS = '<p class="all-posts"><a href="/#writing">All posts</a></p>\n'
WHOLE = r'<span class="nb">\1</span>'
NUMBER = r"\d(?:[\d.,]*\d)?"
SIGN = r"\s+(?:ms|s|[KMG]i?B)"
EN, EM = chr(8211), chr(8212)  # the en dash and the em dash
# What stays whole in the text: a flag, a date or a range, a number with the sign of its unit.
TOKEN = rf"(?<![\w./-])(--[a-z][\w-]*|{NUMBER}(?:[-{EN}]{NUMBER})+(?:{SIGN})?|{NUMBER}{SIGN})(?![\w-]|[./]\w)"


def piece(page, pattern):
    """The one piece of a page that fits the pattern."""
    found = re.findall(pattern, page, re.S)
    assert len(found) == 1, (len(found), pattern)
    return found[0]


def longest(markup):
    """How many characters the longest line of a box or a command has."""
    return max(map(len, html.unescape(re.sub(r"<[^>]+>", "", markup)).split("\n")))


def paths(markup):
    """A long path may break behind a slash, but not behind ~/. A long address may break behind its // only."""
    places = lambda word: r"(?<=://)" if "://" in word[0] else r"(?<=[\w.]/)(?=[\w.])"
    return re.sub(r"[^\s<>&\"']{26,}", lambda word: re.sub(places(word), "<wbr>", word[0]), markup)


def typed(markup):
    """What was typed: a word with a hyphen stays whole, a flag too, and a lone dot stays with the flag before it."""
    word = r"([^\s/<>]*-[^\s/<>]+(?: \.(?![^\s<]))?)"
    return re.sub(word, lambda found: found.expand(WHOLE) if longest(found[1]) <= 25 else found[1], paths(markup))


def box(markup):
    """A box: a comment behind a command is marked as one. A line that the column cannot hold gets more room."""
    markup = typed(re.sub(r'(?<= {2})(?:<span class="c">)?(# [^<\n]+)(?:</span>)?', r'<span class="comment">\1</span>', markup))
    return re.sub(r"^<pre>(?!<span)", '<pre class="block">', markup) if longest(markup) > 76 else markup


def between(found):
    """Between the boxes: a command, a long one may wrap on a phone, or a piece that is whole already, or text."""
    if found[1]:
        return f'<code class="long">{typed(found[1])}</code>' if longest(found[1]) > 25 else found[0]
    return found[0] if found[0][0] == "<" else re.sub(TOKEN, WHOLE, paths(found[0]))


home = (DOCS / "index.html").read_text(encoding="utf-8")
sheet = piece(home, r'<link rel="stylesheet"[^\n]*\n')
skip = piece(home, r'<a class="skip"[^\n]*\n')
nav = piece(home, r'<nav class="nav".*?</nav>\n').replace('href="#', 'href="/#')
footer = piece(home, r"<footer.*?</footer>\n")

done = {}
for path in sorted(DOCS.glob("*.html")):
    page = path.read_text(encoding="utf-8")
    if path.name == "index.html" or "<style>" not in page:
        continue
    guide = path.name == "orchestrator-setup.html"
    here, word = ('<a href="orchestrator-setup.html"', "page") if guide else ('<a href="/#writing"', "true")
    top = skip + "\n" + nav.replace(here, f'{here} aria-current="{word}"') + '\n<main id="main">\n<article class="wrap">\n'
    for old, new in (
        (r"<style>\n.*?</style>\n", ""),
        (re.escape(ICON), SCHEME + ICON + sheet),
        (r'<nav class="site"[^\n]*\n<(?:div|main) class="wrap">\n', top),
        (r"</(?:div|main)>\n\n?</body>\n", "</article>\n</main>\n\n" + footer + "\n</body>\n"),
    ):
        page = page.replace(piece(page, old), new)
    # The way to the other posts stands in front of the first closing note.
    page = re.sub(r'^( *)(?=<p class="footnote">)', r"\g<1>" + ALL_POSTS + r"\g<1>", page, count=1, flags=re.M)
    # The link to the post before or after is a card: a label, the title and the sentence, without a loose colon or dash.
    page = re.sub(rf'<p(?: class="closing")?><strong>(Next|Previous):</strong> (<a [^\n]*?</a>)(\s{EM}\s)(.*?)</p>',
                  r'<p class="closing"><strong>\1<span class="sr-only">:</span></strong> \2<span class="sr-only">\3</span>'
                  r'<span class="sum">\4</span></p>', page, flags=re.S)
    # The label breaks in front of its date.
    page = re.sub(r'(?<=<p class="eyebrow">)([^<\d]*)(\d[^<]*)', r'\1<span class="nb">\2</span>', page)
    # In a scoreboard a number stands at the right, and the name of the model says who did the typing.
    page = re.sub(r"<td>(\d+(?: s)?)</td>", r'<td class="num">\1</td>', page)
    page = re.sub(r"<td>(qwen3-coder-next|Qwen3\.6-35B-A3B)</td>", r'<td class="by-local">\1</td>', page)
    page = page.replace("<td>Sonnet</td>", '<td class="by-frontier">Sonnet</td>')
    # In the log of TR the two new names are what it is about.
    page = re.sub(r'<span class="k">(dw-|dirtywork/)</span>', r"<b>\1</b>", page)
    # What stays whole and what may break: in the boxes, and between them in the commands and in the text.
    start = page.index("<article")
    parts = re.split(r"(<pre.*?</pre>)", page[start:], flags=re.S)
    parts[1::2] = map(box, parts[1::2])
    pieces = r'<code>(.*?)</code>|<(?:span class="nb"|td class="num")>[^<]*|(?<=>)[^<]+'
    parts[::2] = [re.sub(pieces, between, part, flags=re.S) for part in parts[::2]]
    done[path] = page[:start] + "".join(parts)

# Nothing is written before every page has passed.
for path, page in done.items():
    path.write_text(page, encoding="utf-8")
print(len(done), "articles converted")
`````

## STEP 2
KIND: bash
Run this one command with the bash tool, exactly as written, as one command:

    echo '08e8bba10592306f537f02d33c82a8ed7f8aff7573c05a865a5b8fe61cb9b72f  convert_articles.py' | sha256sum -c && python3 convert_articles.py && rm convert_articles.py

It checks the script of the step before, runs it, and removes it. It must print these two lines:

    convert_articles.py: OK
    13 articles converted

If the line `13 articles converted` is missing and the output says `FAILED`, the script is not the CONTENT of the step before, and it did not run: no page was changed. Run `wc -l convert_articles.py`. If that says 100, the newline after the last line is missing: run `printf '\n' >> convert_articles.py` and run the command of this step again. Otherwise write the file again with write_file from the CONTENT block, character for character, and run the command again. If it still says `FAILED` after you have written the file again twice, run `rm convert_articles.py`, then finish and say so.
If the script stops with an error of its own, it has changed no page. Run `rm convert_articles.py`, put the error into the finish summary and finish.
Run the command once. After it has printed `13 articles converted` the script is gone, and that is right: do not write it again.

## STEP 3
FILE: docs/every-failure-was-the-harness.html
KIND: edit_file
OLD is lines 138 to 140 of the file (3 lines). Its first line is `<table class="runs">` and its last line is `<thead><tr><th>Run</th><th>Model</th><th>Status</th><th>Turns</th><th>Wall</th><th>Review</th></tr></thead>`.
NEW has 3 lines.

OLD:
`````text
  <table class="runs">
  <caption>SP2 worker scoreboard, representative rows</caption>
  <thead><tr><th>Run</th><th>Model</th><th>Status</th><th>Turns</th><th>Wall</th><th>Review</th></tr></thead>
`````

NEW:
`````text
  <table class="runs" style="--u4: ' turns'; --u5: ' wall'">
  <caption>SP2 worker scoreboard, representative rows</caption>
  <thead><tr><th>Run</th><th>Model</th><th>Status</th><th class="num">Turns</th><th class="num">Wall</th><th>Review</th></tr></thead>
`````

## STEP 4
FILE: docs/every-failure-was-the-harness.html
KIND: edit_file
OLD is lines 57 to 58 of the file (2 lines). Its first line is `</div>` and its last line is `<p class="term-cap">The work was already committed. The run failed because it succeeded.</p>`.
NEW has 6 lines.

OLD:
`````text
  </div>
  <p class="term-cap">The work was already committed. The run failed because it succeeded.</p>
`````

NEW:
`````text
  <dl class="record-lines">
    <div><dt>Worker</dt><dd><span class="mono by-local">qwen3-coder-next</span>, <span class="nb">26 turns</span>, <span class="nb">2.7m wall</span></dd></div>
    <div class="ruling"><dt>Review</dt><dd>committed, then 3&times; fake <code>finish</code> call</dd></div>
  </dl>
  </figure>
  <p class="term-cap">The work was already committed. The run failed because it succeeded.</p>
`````

## STEP 5
FILE: docs/every-failure-was-the-harness.html
KIND: edit_file
OLD is line 51 of the file, one line.
NEW has 2 lines.

OLD:
`````text
  <div class="terminal">
`````

NEW:
`````text
  <figure class="record">
  <figcaption class="record-bar"><b>Run record</b><span>Receipt for Task 6</span></figcaption>
`````

## STEP 6
FILE: docs/how-do-i-get-your-setup.html
KIND: edit_file
OLD is lines 89 to 90 of the file (2 lines). Its first line is `<table>` and its last line is `<tr><th>Task</th><th>Turns</th><th>Wall</th><th>Prompt / completion tokens</th><th>Verify</th><th>Result</th></tr>`.
NEW has 2 lines.

OLD:
`````text
    <table>
      <tr><th>Task</th><th>Turns</th><th>Wall</th><th>Prompt / completion tokens</th><th>Verify</th><th>Result</th></tr>
`````

NEW:
`````text
    <table class="runs lines" style="--l2: 'Turns'; --l3: 'Wall'; --l4: 'Prompt / completion tokens'; --l5: 'Verify'; --l6: 'Result'">
      <tr><th>Task</th><th class="num">Turns</th><th class="num">Wall</th><th>Prompt / completion tokens</th><th>Verify</th><th>Result</th></tr>
`````

## STEP 7
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 72 of the file, one line.
NEW has 1 line.

OLD:
`````text
    <table><thead><tr><th>Layer</th><th>The question</th><th>Ollama's gateway</th><th>dirtywork</th></tr></thead><tbody>
`````

NEW:
`````text
    <table class="lines" style="--l2: 'The question'; --l3: 'Ollama\'s gateway'; --l4: 'dirtywork'"><thead><tr><th>Layer</th><th>The question</th><th>Ollama's gateway</th><th>dirtywork</th></tr></thead><tbody>
`````

## STEP 8
FILE: docs/there-was-nothing-to-format.html
KIND: edit_file
OLD is lines 86 to 87 of the file (2 lines). Its first line is `<table>` and its last line is `<tr><th>Task</th><th>Status</th><th>Turns</th><th>Wall</th><th>Resumes</th><th>What came back</th></tr>`.
NEW has 2 lines.

OLD:
`````text
    <table>
      <tr><th>Task</th><th>Status</th><th>Turns</th><th>Wall</th><th>Resumes</th><th>What came back</th></tr>
`````

NEW:
`````text
    <table class="runs lines" style="--l2: 'Status'; --l3: 'Turns'; --l4: 'Wall'; --l5: 'Resumes'; --l6: 'What came back'">
      <tr><th>Task</th><th>Status</th><th class="num">Turns</th><th class="num">Wall</th><th class="num">Resumes</th><th>What came back</th></tr>
`````

## STEP 9
FILE: docs/what-the-meter-said.html
KIND: edit_file
OLD is lines 101 to 103 of the file (3 lines). Its first line is `<table class="runs">` and its last line is `<thead><tr><th>Context</th><th>Model time per turn</th><th>Prompt tok/s (model time)</th><th>The runs</th></tr></thead>`.
NEW has 3 lines.

OLD:
`````text
  <table class="runs">
  <caption>Local model throughput at 65k vs 131k context</caption>
  <thead><tr><th>Context</th><th>Model time per turn</th><th>Prompt tok/s (model time)</th><th>The runs</th></tr></thead>
`````

NEW:
`````text
  <table class="runs lines" style="--u1: ' context'; --l2: 'Model time per turn'; --l3: 'Prompt tok/s (model time)'; --l4: 'The runs'">
  <caption>Local model throughput at 65k vs 131k context</caption>
  <thead><tr><th>Context</th><th class="num">Model time per turn</th><th class="num">Prompt tok/s (model time)</th><th>The runs</th></tr></thead>
`````

## STEP 10
FILE: docs/what-the-meter-said.html
KIND: edit_file
OLD is lines 61 to 63 of the file (3 lines). Its first line is `<table class="runs">` and its last line is `<thead><tr><th>Run</th><th>Status</th><th>Turns</th><th>Wall</th></tr></thead>`.
NEW has 3 lines.

OLD:
`````text
  <table class="runs">
  <caption>SP3 worker scoreboard, all recorded runs</caption>
  <thead><tr><th>Run</th><th>Status</th><th>Turns</th><th>Wall</th></tr></thead>
`````

NEW:
`````text
  <table class="runs" style="--u3: ' turns'; --u4: ' wall'">
  <caption>SP3 worker scoreboard, all recorded runs</caption>
  <thead><tr><th>Run</th><th>Status</th><th class="num">Turns</th><th class="num">Wall</th></tr></thead>
`````

## STEP 11
FILE: docs/sitemap.xml
KIND: edit_file
OLD is line 14 of the file, one line.
NEW has 1 line.

OLD:
`````text
  <url><loc>https://dirtywork.run/every-failure-was-the-harness.html</loc><lastmod>2026-08-17</lastmod></url>
`````

NEW:
`````text
  <url><loc>https://dirtywork.run/every-failure-was-the-harness.html</loc><lastmod>2026-12-31</lastmod></url>
`````

## STEP 12
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 79 to 84 of the file (6 lines). Its first line is `def test_every_article_leads_home():` and its last line is `assert [page.name for page in pages if line not in page.read_text(encoding="utf-8")] == []`.
NEW has 76 lines.

OLD:
`````text
def test_every_article_leads_home():
    line = ('<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a>'
            '<a href="/#writing">All posts</a></nav>')
    pages = sorted(page for page in DOCS.glob("*.html") if page.name != "index.html")
    assert pages
    assert [page.name for page in pages if line not in page.read_text(encoding="utf-8")] == []
`````

NEW:
`````text
def test_every_article_has_the_home_pages_header_and_footer():
    home = read("index.html")
    header = part(home, '<nav class="nav"', "</nav>").replace('href="#', 'href="/#')
    footer = part(home, "<footer", "</footer>")
    assert articles()
    for place in re.findall(r'href="/#(\w+)"', header):
        assert home.count(f' id="{place}"') == 1, place
    for name in articles():
        page = read(name)
        own = part(page, '<nav class="nav"', "</nav>")
        assert re.sub(r' aria-current="\w+"', "", own) == header, name
        guide = name == "orchestrator-setup.html"
        here = 'orchestrator-setup.html" aria-current="page"' if guide else '/#writing" aria-current="true"'
        assert own.count("aria-current") == own.count(here) == 1, name
        assert part(page, "<footer", "</footer>") == footer, name
        assert page.count('<p class="all-posts"><a href="/#writing">All posts</a></p>') == 1, name
        assert page.count('<main id="main">') == page.count('href="#main"') == 1, name
        assert page.count('</article>\n</main>\n') == 1, name


def test_every_page_gets_its_look_from_one_file():
    link = f'<link rel="stylesheet" href="{SHEET}">'
    for name in ["index.html", *articles()]:
        assert read(name).count(link) == read(name).count('rel="stylesheet"') == 1, name
    assert [name for name in articles() if "<style" in read(name)] == []
    assert load_tool("site_check").STYLESHEET == SITE + SHEET


def test_the_house_style_knows_every_class_of_an_article():
    known = {one for _, rule, _ in declarations(read(SHEET)) for one in re.findall(r"\.([a-z][\w-]*)", rule)}
    used = {one for name in articles() for many in re.findall(r' class="([^"]*)"', read(name)) for one in many.split()}
    # These three need no rule: the design gives them the plain form.
    assert used - known <= {"amber", "human", "k"}


def test_a_long_command_can_wrap_on_a_phone():
    for name in articles():
        text = re.sub(r"<pre.*?</pre>", "", read(name), flags=re.S)
        commands = [plain(code) for code in re.findall(r"<code>(.*?)</code>", text, re.S)]
        # A command without a class never breaks. A longer one would push a phone sideways: it needs class="long".
        assert [command for command in commands if len(command) > 25] == [], name


def test_a_page_loads_nothing_from_another_site():
    for name in ["index.html", *articles()]:
        assert re.findall(r'\bsrc(?:set)?="(?:[^"]*[\s,])?(?:\w+:)?//[^"]*"', read(name)) == [], name


def test_an_article_runs_no_script():
    for name in articles():
        assert re.findall(r'<script(?! type="application/ld\+json">)', read(name)) == [], name


def test_a_table_carries_its_headings_for_phones():
    sheet = read(SHEET)
    for name in articles():
        for table in re.findall(r"<table.*?</table>", read(name), re.S):
            tag = table.split(">")[0]
            heads = [plain(head) for head in re.findall(r"<th[ >].*?</th>", table)]
            labels = OWN_LABEL.findall(tag)
            assert labels or len(heads) < 3, name
            for number, label in labels:
                said = label.replace("\\'", "'").strip()
                assert said.casefold() == heads[int(number) - 1].casefold(), name
            # The stylesheet prints every label that a table names. A table of lines names one for each column but the first.
            assert [one for one in re.findall(r"--[lu]\d", tag) if f"var({one})" not in sheet] == [], name
            in_front = range(2, len(heads) + 1) if re.search(r'class="[^"]*\blines\b', tag) else []
            assert re.findall(r"--l(\d)", tag) == [str(number) for number in in_front], name


def test_the_link_to_another_post_is_a_card_with_one_link():
    for name in articles():
        page = read(name)
        assert re.findall(r"<p><strong>(?:Next|Previous)\b", page) == [], name
        for card in re.findall(r'<p class="closing">.*?</p>', page, re.S):
            assert card.count("<a ") == 1, name
`````

## STEP 13
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 34 to 41 of the file (8 lines). Its first line is `SHEET = "assets/site.css"` and its last line is `def part(page: str, start: str, end: str) -> str:`.
NEW has 18 lines.

OLD:
`````text
SHEET = "assets/site.css"


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def part(page: str, start: str, end: str) -> str:
`````

NEW:
`````text
SHEET = "assets/site.css"
OWN_LABEL = re.compile(r"--[lu](\d): '((?:\\'|[^'])*)'")


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def articles() -> list[str]:
    return sorted(page.name for page in DOCS.glob("*.html") if page.name != "index.html")


def plain(markup: str) -> str:
    """What a reader sees of a piece of markup: its text, without the tags."""
    return unescape(re.sub(r"<[^>]+>", "", markup))


def part(page: str, start: str, end: str) -> str:
`````

## STEP 14
FILE: tests/test_site_check.py
KIND: edit_file
OLD is lines 6 to 7 of the file (2 lines). Its first line is `import threading` and its last line is `from http.server import BaseHTTPRequestHandler, HTTPServer`.
NEW has 3 lines.

OLD:
`````text
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
`````

NEW:
`````text
import threading
from html import unescape
from http.server import BaseHTTPRequestHandler, HTTPServer
`````

## STEP 15
Check the result. First run this one command:

    sha256sum docs/building-localagent.html docs/every-failure-was-the-harness.html docs/how-do-i-get-your-setup.html docs/it-worked-every-time-before.html docs/nothing-changed.html docs/ollama-claude-desktop.html docs/one-line-one-report.html docs/orchestrator-setup.html docs/sitemap.xml docs/the-reviews-outranked-the-spec.html docs/the-tool-renamed-itself.html docs/there-was-nothing-to-format.html docs/what-the-meter-said.html docs/you-dont-need-a-chainsaw.html tests/test_site_check.py

It must print exactly these 15 lines:

    c1c1742fca2a272bb3559adaa8cae0516875c8202d7905ac45567719d83cc81b  docs/building-localagent.html
    a27298c68c95773dd87a16ec68b05ad5f5f8e98061789d1bb6b7921862146a8a  docs/every-failure-was-the-harness.html
    81e226b34fbc5663e9ac2b13cebe987c582e9e7dcb11629573ae54b563a040a4  docs/how-do-i-get-your-setup.html
    9d68b44afec2c8c3360e0d7031beaac2b099227b020275ce0ff7b485e1e43a5e  docs/it-worked-every-time-before.html
    94f3ad6d2accff4582d505d82e9948e22cd059aa92f98fea9ec04e213711cfe6  docs/nothing-changed.html
    c8de01107aade991dbe79ba5804da8fdd58530dfcc8b976e223fd6e69e5255ed  docs/ollama-claude-desktop.html
    e300d3b95d9fa2c2053119f07ef1a88626ed65a62d874b161fcf47e743285143  docs/one-line-one-report.html
    0a79c6a92d0761363a796ff61646e04a738763ea0ccb97fb2059bb8ec831bb65  docs/orchestrator-setup.html
    9198b632426fafff9bc1f37d00314502e15f444bbfca6aedc5c351c61439d1f3  docs/sitemap.xml
    f7c82ab4687f3d8c4c547a117254f11b224eaa81f5183bfb2ebe5a762b917c8c  docs/the-reviews-outranked-the-spec.html
    c5199c68f0acca39f3cf7dcf67994d330d21bc97535c965d6262a37cf8e5dedc  docs/the-tool-renamed-itself.html
    3ee474fca07f75d93cf25e5ca712fec3a533a7b56f727ce3dfecff4394cc361f  docs/there-was-nothing-to-format.html
    f0f29dbd21ff7cf9f12de9af5059ce2caf43b05e967a577723b8d710ab77178e  docs/what-the-meter-said.html
    420f422027deabb03da8bcb603b0d3d33929e47cd0d4ae2e85afa783d8010e02  docs/you-dont-need-a-chainsaw.html
    060d3c62d440062e1261ee7e1a488c93ab9fd282898390e1f6b6c1e9ab51b2ad  tests/test_site_check.py

When all lines match, run `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py`. It must report 43 passed. If it does not, change no file and put its output into the finish summary.
Then run `ls convert_articles.py`. It must say that there is no such file.
When everything matches, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.


If the sum of a page that none of STEP 3 to STEP 14 edits does not match, the script did not do its work there. Do not edit that page. Put the line into the finish summary and finish.
When a sum does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped, a long line that was wrapped or cut, a changed indentation, a blank line that was dropped or added, an entity such as `&nbsp;` or `&middot;` that was turned into its character, a backslash that was doubled or dropped, or a closing bracket or quote that was dropped or added on the last line of a block. Correct it with one edit_file and check again. If the sums still differ after two corrections, finish and report the lines you got.
``````

## Brief 4

Brief sha256, first 16: `2a39808911432694`. Starts from brief 3's accepted work. Written after the review of the built pages.

``````text
Three small repairs to the look of the website, found in a review of the built pages. In the shared stylesheet `docs/assets/site.css`: a run log that stands alone keeps its longest line whole on a wide screen, the text after a command box stands as far from it as the line before it, and the menu keeps its written order on every screen wider than a phone. In the page `docs/nothing-changed.html`: two rows of a table keep each number together with its word.

Touch ONLY these 2 files: `docs/assets/site.css`, `docs/nothing-changed.html`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
Do the steps in the order given, STEP 1 to STEP 5. Send one tool call per step. Do not collect several steps into one call.
A step of KIND edit_file changes a file that exists: call edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Never use write_file for a file that was there before this task.
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit. If the same step fails three times, stop: finish and say which step it was and what the error said.
read_file shows only a part of a long file. To see the lines quoted for a step, pass `offset` (how many lines to skip before the first line you want) and `limit` (how many lines to show).
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again.
Within a file the steps go from the bottom of the file to the top, so the line numbers quoted for a step are those of the file as it is when that step's turn comes.
Each OLD occurs exactly once in its file and is made of whole lines.
Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Blank lines inside a block are real and must be kept. Every block is plain ASCII.
Copy every backslash and quote character exactly as written in a block, and do not re-escape anything: the blocks are source text, and a backslash or a quote must arrive in the file as it is shown here.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/assets/site.css
KIND: edit_file
OLD is lines 247 to 248 of the file (2 lines). Its first line is `article .record pre { border-top-width: 1px; }` and its last line is `/* A box with a line that is longer than the column holds, 76 characters, gets more room. */`.
NEW has 6 lines.

OLD:
`````text
article .record pre { border-top-width: 1px; }
/* A box with a line that is longer than the column holds, 76 characters, gets more room. */
`````

NEW:
`````text
article .record pre { border-top-width: 1px; }
/* A log alone has less room at its sides from 48rem up, so that its longest line, 79 characters, stays whole. */
@media (min-width: 48rem) { article .terminal pre { padding-left: 0.75rem; padding-right: 0.75rem; } }
/* The text after a box stands as far from it as the line that leads to it. */
article pre + p { margin-top: 1.5rem; }
/* A box with a line that is longer than the column holds, 76 characters, gets more room. */
`````

## STEP 2
FILE: docs/assets/site.css
KIND: edit_file
OLD is lines 116 to 119 of the file (4 lines). Its first line is `/* The place the reader is in comes first, where it can be seen. With the keyboard the row keeps its written order. */` and its last line is `}`.
NEW has 7 lines.

OLD:
`````text
  /* The place the reader is in comes first, where it can be seen. With the keyboard the row keeps its written order. */
  .nav-links a[aria-current] { order: -1; }
  .nav-links:has(a:focus-visible) a[aria-current] { order: 0; }
}
`````

NEW:
`````text
}
/* Phones: the row is longer than the screen there, so the place the reader is in comes first, where it can
   be seen. With the keyboard the row keeps its written order. A wider screen shows the row as it is written. */
@media (max-width: 39.99rem) {
  .nav-links a[aria-current] { order: -1; }
  .nav-links:has(a:focus-visible) a[aria-current] { order: 0; }
}
`````

## STEP 3
FILE: docs/nothing-changed.html
KIND: edit_file
OLD is line 117 of the file, one line.
NEW has 1 line.

OLD:
`````text
      <tr><td>Plan review (3 lenses, 27 agents)</td><td>non-hex scripted hashes; a stale <code>changed</code> after a failed measurement</td></tr>
`````

NEW:
`````text
      <tr><td>Plan review <span class="nb">(3 lenses,</span> <span class="nb">27 agents)</span></td><td>non-hex scripted hashes; a stale <code>changed</code> after a failed measurement</td></tr>
`````

## STEP 4
FILE: docs/nothing-changed.html
KIND: edit_file
OLD is line 115 of the file, one line.
NEW has 1 line.

OLD:
`````text
      <tr><td>Spec red-team (6 lenses, 66 agents)</td><td>the scratch index still grows the real object store; a never-committed nested repo is fatal to <code>add -A</code>; the chunk target measured what LM Studio returned, not what the model generated</td></tr>
`````

NEW:
`````text
      <tr><td>Spec red-team <span class="nb">(6 lenses,</span> <span class="nb">66 agents)</span></td><td>the scratch index still grows the real object store; a never-committed nested repo is fatal to <code>add -A</code>; the chunk target measured what LM Studio returned, not what the model generated</td></tr>
`````

## STEP 5
Check the result. First run this one command:

    sha256sum docs/assets/site.css docs/nothing-changed.html

It must print exactly these 2 lines:

    b2d192f04d9b29c629a5d344c3c2169041c015d016247716c30621e44289923e  docs/assets/site.css
    f120cbd97fcae2643f7055c3824da0ef9504e4b988684d83b62ae76a82f41aee  docs/nothing-changed.html

When everything matches, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a sum does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped, a long line that was wrapped or cut, a changed indentation, a blank line that was dropped or added, an entity such as `&nbsp;` or `&middot;` that was turned into its character, a backslash that was doubled or dropped, or a closing bracket or quote that was dropped or added on the last line of a block. Correct it with one edit_file and check again. If the sums still differ after two corrections, finish and report the lines you got.
``````
