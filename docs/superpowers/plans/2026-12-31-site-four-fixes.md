# Four faults on the website: plan

**Goal:** the change in `docs/superpowers/specs/2026-12-31-site-four-fixes-design.md`: every article leads back to the home page, the bar chart in "Building localagent" draws its bars at their true heights, the two diagrams can be read on a phone, and the note under the home page's three figures says where they come from.

**How:** four briefs, T1 to T4, run one after another by the released dirtywork 0.16.1 with a local model. T1 starts from `main` at `b045c70`, T2 from T1's accepted branch, T3 from T2's. Claude wrote the change first as a reference (36 edit pairs in 16 files), measured it in Chrome before and after, and had it read by four Claude reviewers, each followed by a second reader who tried to refute the findings. What they confirmed is in the reference and in the briefs below. T4 came later: two more reviewers read the branch that the first three runs had built, and what they found in the two diagram pages became 6 more pairs. T4 starts from the branch that holds the first three runs and their texts. The briefs are generated from the same pairs and each is replayed against the tree it starts from, so that nothing in them is retyped. The result of the four runs must equal the reference byte for byte:

- `docs/building-localagent.html`: `4a8c5a069dab63c5d8cd6e5b76937c4e52526e186f477cfa1f5a09cbf84012e1`
- `docs/every-failure-was-the-harness.html`: `4fe5d6d4e8001a1435392ecee6cbdbefc538e772aef6af42ce4248b81714e25f`
- `docs/how-do-i-get-your-setup.html`: `02b2a833108f8895292b7aa5795a19b99ca1fbfc6e936c44dc03763cf4db4ae7`
- `docs/index.html`: `3ac8ea246b9692bb42914e3a3930579ec45e50e515eff43aab957b03b9f0567b`
- `docs/it-worked-every-time-before.html`: `be8890daf5cafaa2fb1cc3166ade9c4917cfbdfcdc7ae15007dbb706e3c3e7f7`
- `docs/nothing-changed.html`: `e591d61472afeb41f883b4a1ee209bff63441aec32a8d4848ad4f9f7f3365793`
- `docs/ollama-claude-desktop.html`: `8acb296e59be94092ffa38d0f7f75d7c45dbdb60d30914474782017ba9025e18`
- `docs/one-line-one-report.html`: `ac8813a28f3d1a2e6c0febd26e77381d0e4655e9ef5a27eb29a0dc218592abb1`
- `docs/orchestrator-setup.html`: `6c37a881ae411abf766d6f2def63b6aba2d2f8cd58d1e36a51cc4c3da3fad321`
- `docs/sitemap.xml`: `5d42141a20c41e8ce8a952f92991528733efbd4aa1f9543486c3c4521661fbbd`
- `docs/the-reviews-outranked-the-spec.html`: `17582f94473529194e86967532668091cb5dc3660774988e92a9642a2e86749f`
- `docs/the-tool-renamed-itself.html`: `65abc4806cdbc158e6c973d2fe35221c040045bc88dc5ca0e4adbb8b7a7c90ee`
- `docs/there-was-nothing-to-format.html`: `a02548de267a028246a585b472286136262a1c64872c12d02e19d0d118eb16c4`
- `docs/what-the-meter-said.html`: `7e6c6248d199a1bf74519e717705f06f88ce01af174c435beb41d6e66d28e029`
- `docs/you-dont-need-a-chainsaw.html`: `5ef9f376ba2a1ca9db1cb6f7612784cc289824c50676e49d7553ad06c00c5c3e`
- `tests/test_site_check.py`: `8eb5cc0ee1c81477391a78d3e41e05a0310a62d4add76eedca8840675622e775`

**Checks before the pull request**

- On `main` with only the two tests applied: `test_every_article_leads_home` fails for all 13 pages; the other 31 tests of `tests/test_site_check.py` pass.
- On the reference: `tests/test_site_check.py` passes (32 tests), and so do the Python suite and the dashboard tests.
- In Chrome, with the site served from a copy of `main` and from the reference: the table at the end of the spec, at 320, 390, 761, 768, 800, 822, 840 and 1440 pixels, in light and in dark, and with the browser's rules for a printed page. For T4 the two diagram pages again at 13 widths from 390 to 1440 pixels, with the text size doubled, and with the rules for a printed page.
- After each run the worker's files have the sums the brief names. The gate checks them too.

**Decisions**

- **Three briefs, not one.** 36 pairs are past what one brief carries safely with this worker. T1 has 13 steps, T2 14 and T3 9, each of them one `edit_file` call.
- **A fourth brief, not a hand edit.** The review of the built branch found two things to change in the two diagram pages. They are a change to the website like the others, so the worker makes them too: T4 has 6 steps.
- **The figure's margin is `max(-3.5rem, 50% - 50vw + 1rem)`.** The figure reaches 3.5rem out of its column on each side, as before, but never closer than 1rem to the edge of the window. The first three runs had set the margin to zero up to 840 pixels instead, which stopped the sideways scrolling and drew the diagram smaller than `main` does between 808 and 840 pixels. T4 takes that back.
- **The tests come last.** `test_every_article_leads_home` fails until all 13 pages have the line, and the gate runs the whole suite after every brief. So the test is in T3, with the last four pages.
- **Bottom-up within a file**, so that the line numbers a brief quotes are those of the file before any edit, for every step.
- **Sixteen of the pairs add lines after a line they keep.** Such a step can succeed a second time and leave its lines in the file twice. The briefs say to apply each step once and to read the file before repeating one; the sums at the end catch what is left.
- **No pair touches a line with a character outside ASCII.** That is why the picture and caption lines of the two figures stay as they are, and why the new attributes go on the `figure` line.
- **The sitemap date** is today's for the one article whose content was corrected. The home page's line has today's date already. If the pull request is merged on a later day, both dates are corrected by hand just before the merge.
- **Each brief ends with a check that the worker runs itself**: `sha256sum` of its files and, in T3, the 32 tests of `tests/test_site_check.py`. The gate runs the whole suite, so the worker does not.

## Brief T1

Brief sha256, first 16: `c8fe31c23db0916e`. Starts from `main` at `b045c70`.

``````text
Four things on the website are wrong, and this is the first of three steps that repair them. This step gives the five older article pages a line at the top that leads back to the home page, makes the bar chart in one of them draw its bars at their true heights, corrects one note on the home page, and puts today's date on that page in the sitemap.

Touch ONLY these 7 files: `docs/index.html`, `docs/sitemap.xml`, `docs/building-localagent.html`, `docs/every-failure-was-the-harness.html`, `docs/the-reviews-outranked-the-spec.html`, `docs/the-tool-renamed-itself.html`, `docs/what-the-meter-said.html`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
For STEPS 1 to 13 use edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Send one edit_file call per step. Do not collect several steps into one call, and never use write_file.
Run the commands of STEP 14 with the bash tool (argument `command`), and end with the finish tool (argument `summary`).
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit.
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again: a step sent twice can succeed twice and leave its lines in the file two times.
Do the steps in the order given. Within a file they go from the bottom of the file to the top, so the line numbers quoted here are those of the file before any edit and stay right.
Each OLD occurs exactly once in its file and is made of whole lines. Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Every block is plain ASCII.
Several steps carry the same OLD and NEW for different files. Each step is still its own edit of its own file: do every one of them.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/index.html
KIND: edit_file
OLD is line 469 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  <p class="note">From <a href="one-line-one-report.html">One Line, One Report</a> (2026-12-31). Batch trial on a Mac with 12 cores for Docker, 3 CPUs and 6 GB per run.</p>
`````

NEW:
`````text
  <p class="note">The first two figures are from <a href="one-line-one-report.html">One Line, One Report</a> (2026-12-31). Batch trial on a Mac with 12 cores for Docker, 3 CPUs and 6 GB per run. $0 is the price: a local model charges nothing per token. The electricity is yours.</p>
`````

## STEP 2
FILE: docs/sitemap.xml
KIND: edit_file
OLD is line 16 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  <url><loc>https://dirtywork.run/building-localagent.html</loc><lastmod>2026-08-14</lastmod></url>
`````

NEW:
`````text
  <url><loc>https://dirtywork.run/building-localagent.html</loc><lastmod>2026-12-31</lastmod></url>
`````

## STEP 3
FILE: docs/building-localagent.html
KIND: edit_file
OLD is lines 270 to 273 of the untouched file (4 lines). Its first line is `<body>` and its last line is `<header>`.
NEW has 5 lines.

OLD:
`````text
<body>

<div class="wrap">
<header>
`````

NEW:
`````text
<body>

<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<div class="wrap">
<header>
`````

## STEP 4
FILE: docs/building-localagent.html
KIND: edit_file
OLD is lines 254 to 258 of the untouched file (5 lines). Its first line is `.bars { display: flex; align-items: flex-end; gap: 0.6rem; height: 90px; }` and its last line is `.bar-label { font-size: 0.68rem; color: var(--ink-faint); }`.
NEW has 5 lines.

OLD:
`````text
  .bars { display: flex; align-items: flex-end; gap: 0.6rem; height: 90px; }
  .bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 0.35rem; height: 100%; justify-content: flex-end; }
  .bar { width: 100%; max-width: 2.6rem; background: var(--local); border-radius: 3px 3px 0 0; opacity: 0.85; }
  .bar.zero { background: var(--line); height: 3px !important; }
  .bar-label { font-size: 0.68rem; color: var(--ink-faint); }
`````

NEW:
`````text
  .bars { display: flex; align-items: flex-end; gap: 0.6rem; height: 90px; margin: 2.6rem 0 1.6rem; }
  .bar-col { flex: 1; display: flex; flex-direction: column; align-items: center; gap: 0.35rem; height: 100%; justify-content: flex-end; position: relative; }
  .bar { flex: none; width: 100%; max-width: 2.6rem; background: var(--local); border-radius: 3px 3px 0 0; opacity: 0.85; }
  .bar.zero { background: var(--line); height: 3px !important; }
  .bar-label { font-size: 0.68rem; color: var(--ink-faint); left: 0; position: absolute; right: 0; text-align: center; top: calc(100% + 0.35rem); }
`````

## STEP 5
FILE: docs/building-localagent.html
KIND: edit_file
OLD is line 160 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 44rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 6
FILE: docs/every-failure-was-the-harness.html
KIND: edit_file
OLD is lines 252 to 255 of the untouched file (4 lines). Its first line is `<body>` and its last line is `<header>`.
NEW has 5 lines.

OLD:
`````text
<body>

<div class="wrap">
<header>
`````

NEW:
`````text
<body>

<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<div class="wrap">
<header>
`````

## STEP 7
FILE: docs/every-failure-was-the-harness.html
KIND: edit_file
OLD is line 157 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 44rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 8
FILE: docs/the-reviews-outranked-the-spec.html
KIND: edit_file
OLD is lines 252 to 255 of the untouched file (4 lines). Its first line is `<body>` and its last line is `<header>`.
NEW has 5 lines.

OLD:
`````text
<body>

<div class="wrap">
<header>
`````

NEW:
`````text
<body>

<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<div class="wrap">
<header>
`````

## STEP 9
FILE: docs/the-reviews-outranked-the-spec.html
KIND: edit_file
OLD is line 157 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 44rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 10
FILE: docs/the-tool-renamed-itself.html
KIND: edit_file
OLD is lines 201 to 204 of the untouched file (4 lines). Its first line is `<body>` and its last line is `<header>`.
NEW has 5 lines.

OLD:
`````text
<body>

<div class="wrap">
<header>
`````

NEW:
`````text
<body>

<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<div class="wrap">
<header>
`````

## STEP 11
FILE: docs/the-tool-renamed-itself.html
KIND: edit_file
OLD is line 156 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 44rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 12
FILE: docs/what-the-meter-said.html
KIND: edit_file
OLD is lines 252 to 255 of the untouched file (4 lines). Its first line is `<body>` and its last line is `<header>`.
NEW has 5 lines.

OLD:
`````text
<body>

<div class="wrap">
<header>
`````

NEW:
`````text
<body>

<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<div class="wrap">
<header>
`````

## STEP 13
FILE: docs/what-the-meter-said.html
KIND: edit_file
OLD is line 157 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 44rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 14
Check the result with this one command:

    sha256sum docs/index.html docs/sitemap.xml docs/building-localagent.html docs/every-failure-was-the-harness.html docs/the-reviews-outranked-the-spec.html docs/the-tool-renamed-itself.html docs/what-the-meter-said.html

It must print exactly these 7 lines:

    3ac8ea246b9692bb42914e3a3930579ec45e50e515eff43aab957b03b9f0567b  docs/index.html
    5d42141a20c41e8ce8a952f92991528733efbd4aa1f9543486c3c4521661fbbd  docs/sitemap.xml
    4a8c5a069dab63c5d8cd6e5b76937c4e52526e186f477cfa1f5a09cbf84012e1  docs/building-localagent.html
    4fe5d6d4e8001a1435392ecee6cbdbefc538e772aef6af42ce4248b81714e25f  docs/every-failure-was-the-harness.html
    17582f94473529194e86967532668091cb5dc3660774988e92a9642a2e86749f  docs/the-reviews-outranked-the-spec.html
    65abc4806cdbc158e6c973d2fe35221c040045bc88dc5ca0e4adbb8b7a7c90ee  docs/the-tool-renamed-itself.html
    7e6c6248d199a1bf74519e717705f06f88ce01af174c435beb41d6e66d28e029  docs/what-the-meter-said.html

When all 7 lines match, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a line does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped or applied twice, a long line that was wrapped or cut, a changed indentation, or a dropped or added closing brace, bracket or quote on the last line of a block. Correct it with one edit_file and check again. If the lines still differ after two corrections, finish and report the lines you got.
``````

## Brief T2

Brief sha256, first 16: `84962c3f42c96ab0`. Starts from the accepted branch of T1.

``````text
This is the second of three steps that repair the website. This step gives four more article pages the line at the top that leads back to the home page, and makes the diagram in two of them readable on a small screen.

Touch ONLY these 4 files: `docs/you-dont-need-a-chainsaw.html`, `docs/ollama-claude-desktop.html`, `docs/how-do-i-get-your-setup.html`, `docs/it-worked-every-time-before.html`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
For STEPS 1 to 14 use edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Send one edit_file call per step. Do not collect several steps into one call, and never use write_file.
Run the commands of STEP 15 with the bash tool (argument `command`), and end with the finish tool (argument `summary`).
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit.
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again: a step sent twice can succeed twice and leave its lines in the file two times.
Do the steps in the order given. Within a file they go from the bottom of the file to the top, so the line numbers quoted here are those of the file before any edit and stay right.
Each OLD occurs exactly once in its file and is made of whole lines. Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Every block is plain ASCII.
Several steps carry the same OLD and NEW for different files. Each step is still its own edit of its own file: do every one of them.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is line 114 of the untouched file, one line.
NEW has 2 lines.

OLD:
`````text
    </figure>
`````

NEW:
`````text
    </figure>
    <p class="full"><a href="assets/dirtywork-system.svg">Open the diagram by itself</a></p>
`````

## STEP 2
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is line 111 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
    <figure>
`````

NEW:
`````text
    <figure class="wide" tabindex="0" aria-label="Diagram: the division of labor in dirtywork">
`````

## STEP 3
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 4
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is line 91 of the untouched file, one line.
NEW has 10 lines.

OLD:
`````text
  @media (max-width: 760px) { figure { margin-left: 0; margin-right: 0; } }
`````

NEW:
`````text
  @media (max-width: 840px) { figure { margin-left: 0; margin-right: 0; } }
  .wide { margin-bottom: 0; }
  .wide:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; }
  .full { font-size: .82rem; margin: 0 0 2.1rem; text-align: center; }
  .full a { display: inline-block; line-height: 44px; }
  @media screen and (max-width: 760px) {
    .wide { overflow-x: auto; padding-bottom: .6rem; scrollbar-color: var(--ink-faint) transparent; }
    .wide img { max-width: none; width: 60rem; }
    .wide figcaption { left: 0; position: sticky; }
  }
`````

## STEP 5
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 6
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 130 of the untouched file, one line.
NEW has 2 lines.

OLD:
`````text
    </figure>
`````

NEW:
`````text
    </figure>
    <p class="full"><a href="assets/ollama-leg-c2.svg">Open the diagram by itself</a></p>
`````

## STEP 7
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 127 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
    <figure>
`````

NEW:
`````text
    <figure class="wide" tabindex="0" aria-label="Diagram: three bounded tasks on one local model">
`````

## STEP 8
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 9
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 91 of the untouched file, one line.
NEW has 10 lines.

OLD:
`````text
  @media (max-width: 760px) { figure { margin-left: 0; margin-right: 0; } }
`````

NEW:
`````text
  @media (max-width: 840px) { figure { margin-left: 0; margin-right: 0; } }
  .wide { margin-bottom: 0; }
  .wide:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; }
  .full { font-size: .82rem; margin: 0 0 2.1rem; text-align: center; }
  .full a { display: inline-block; line-height: 44px; }
  @media screen and (max-width: 760px) {
    .wide { overflow-x: auto; padding-bottom: .6rem; scrollbar-color: var(--ink-faint) transparent; }
    .wide img { max-width: none; width: 60rem; }
    .wide figcaption { left: 0; position: sticky; }
  }
`````

## STEP 10
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 11
FILE: docs/how-do-i-get-your-setup.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 12
FILE: docs/how-do-i-get-your-setup.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 13
FILE: docs/it-worked-every-time-before.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 14
FILE: docs/it-worked-every-time-before.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 15
Check the result with this one command:

    sha256sum docs/you-dont-need-a-chainsaw.html docs/ollama-claude-desktop.html docs/how-do-i-get-your-setup.html docs/it-worked-every-time-before.html

It must print exactly these 4 lines:

    371f13f83bb164d4b113f483059b1b8d926606906d498c9e4e56e3d76c3eeba1  docs/you-dont-need-a-chainsaw.html
    81c54b53f791d913f128ae037394953708687ae2a28c4aac7d37ae494b3210b6  docs/ollama-claude-desktop.html
    02b2a833108f8895292b7aa5795a19b99ca1fbfc6e936c44dc03763cf4db4ae7  docs/how-do-i-get-your-setup.html
    be8890daf5cafaa2fb1cc3166ade9c4917cfbdfcdc7ae15007dbb706e3c3e7f7  docs/it-worked-every-time-before.html

When all 4 lines match, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a line does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped or applied twice, a long line that was wrapped or cut, a changed indentation, or a dropped or added closing brace, bracket or quote on the last line of a block. Correct it with one edit_file and check again. If the lines still differ after two corrections, finish and report the lines you got.
``````

## Brief T3

Brief sha256, first 16: `ed0347caf641dc5b`. Starts from the accepted branch of T2.

``````text
This is the last of three steps that repair the website. This step gives the last four article pages the line at the top that leads back to the home page, and adds two tests: one fails when an article page has no such line, the other when the place that line links to is gone.

Touch ONLY these 5 files: `docs/nothing-changed.html`, `docs/one-line-one-report.html`, `docs/orchestrator-setup.html`, `docs/there-was-nothing-to-format.html`, `tests/test_site_check.py`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
For STEPS 1 to 9 use edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Send one edit_file call per step. Do not collect several steps into one call, and never use write_file.
Run the commands of STEP 10 with the bash tool (argument `command`), and end with the finish tool (argument `summary`).
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit.
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again: a step sent twice can succeed twice and leave its lines in the file two times.
Do the steps in the order given. Within a file they go from the bottom of the file to the top, so the line numbers quoted here are those of the file before any edit and stay right.
Each OLD occurs exactly once in its file and is made of whole lines. Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Every block is plain ASCII.
Several steps carry the same OLD and NEW for different files. Each step is still its own edit of its own file: do every one of them.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/nothing-changed.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 2
FILE: docs/nothing-changed.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 3
FILE: docs/one-line-one-report.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 4
FILE: docs/one-line-one-report.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 5
FILE: docs/orchestrator-setup.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 6
FILE: docs/orchestrator-setup.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 7
FILE: docs/there-was-nothing-to-format.html
KIND: edit_file
OLD is lines 94 to 95 of the untouched file (2 lines). Its first line is `<body>` and its last line is `<main class="wrap">`.
NEW has 3 lines.

OLD:
`````text
<body>
<main class="wrap">
`````

NEW:
`````text
<body>
<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a><a href="/#writing">All posts</a></nav>
<main class="wrap">
`````

## STEP 8
FILE: docs/there-was-nothing-to-format.html
KIND: edit_file
OLD is line 76 of the untouched file, one line.
NEW has 7 lines.

OLD:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
`````

NEW:
`````text
  a:focus-visible { outline: 2px solid var(--local); outline-offset: 2px; border-radius: 2px; }
  .site { align-items: center; display: flex; flex-wrap: wrap; gap: 0 1rem; justify-content: space-between; margin: 0 auto; max-width: 46rem; padding: .5rem 1.25rem 0; }
  .site a { color: var(--ink-faint); display: inline-block; font-family: "Avenir Next", "Avenir", "Segoe UI", "Helvetica Neue", sans-serif; font-size: .9rem; line-height: 44px; text-decoration: none; }
  .site a:hover { color: var(--ink); text-decoration: underline; }
  .site .home { color: var(--ink); font-size: 1.05rem; font-weight: 700; letter-spacing: -.02em; }
  .site .home span { color: var(--local); }
  .site + .wrap > header { padding-top: 2.75rem; }
`````

## STEP 9
FILE: tests/test_site_check.py
KIND: edit_file
OLD is line 41 of the untouched file, one line.
NEW has 13 lines.

OLD:
`````text
    assert [url for url in urls if not (DOCS / (url[len(SITE):] or "index.html")).is_file()] == []
`````

NEW:
`````text
    assert [url for url in urls if not (DOCS / (url[len(SITE):] or "index.html")).is_file()] == []


def test_every_article_leads_home():
    line = ('<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a>'
            '<a href="/#writing">All posts</a></nav>')
    pages = sorted(page for page in DOCS.glob("*.html") if page.name != "index.html")
    assert pages
    assert [page.name for page in pages if line not in page.read_text(encoding="utf-8")] == []


def test_all_posts_has_a_place_to_land():
    assert 'id="writing"' in (DOCS / "index.html").read_text(encoding="utf-8")
`````

## STEP 10
Check the result with this one command:

    sha256sum docs/nothing-changed.html docs/one-line-one-report.html docs/orchestrator-setup.html docs/there-was-nothing-to-format.html tests/test_site_check.py

It must print exactly these 5 lines:

    e591d61472afeb41f883b4a1ee209bff63441aec32a8d4848ad4f9f7f3365793  docs/nothing-changed.html
    ac8813a28f3d1a2e6c0febd26e77381d0e4655e9ef5a27eb29a0dc218592abb1  docs/one-line-one-report.html
    6c37a881ae411abf766d6f2def63b6aba2d2f8cd58d1e36a51cc4c3da3fad321  docs/orchestrator-setup.html
    a02548de267a028246a585b472286136262a1c64872c12d02e19d0d118eb16c4  docs/there-was-nothing-to-format.html
    8eb5cc0ee1c81477391a78d3e41e05a0310a62d4add76eedca8840675622e775  tests/test_site_check.py

When all lines match, run `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py`. It must report 32 passed. If it does not, change no file and put its output in the finish summary.

When all 5 lines match, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a line does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped or applied twice, a long line that was wrapped or cut, a changed indentation, or a dropped or added closing brace, bracket or quote on the last line of a block. Correct it with one edit_file and check again. If the lines still differ after two corrections, finish and report the lines you got.
``````

## Brief T4

Brief sha256, first 16: `7044b93d524470fa`. Starts from the branch that holds T1 to T3 and their texts.

``````text
Two article pages of the website show a wide diagram. An earlier step made the diagram scroll sideways on a small screen, and a review found two things left to put right: on a tablet the diagram is drawn smaller than it was before, and on paper a link under the diagram is printed that has no use there. This step corrects both, in the style block of the two pages.

Touch ONLY these 2 files: `docs/you-dont-need-a-chainsaw.html`, `docs/ollama-claude-desktop.html`.
Use paths relative to the working directory, with no leading slash.
Do not search or explore first: every place is given below with its line numbers. Go straight to STEP 1.
For STEPS 1 to 6 use edit_file with exactly these three arguments: `path`, `old_string` and `new_string`. Copy OLD into `old_string` and NEW into `new_string`, character for character, with the same indentation. Send one edit_file call per step. Do not collect several steps into one call, and never use write_file.
Run the commands of STEP 7 with the bash tool (argument `command`), and end with the finish tool (argument `summary`).
If edit_file reports an error, read the lines quoted for that step with read_file and send the same OLD and NEW again, copied from this brief. Do not invent a different edit.
Apply each step once. If you are not sure whether a step was applied, read the lines quoted for it with read_file before you send it again: a step sent twice can succeed twice and leave its lines in the file two times.
Do the steps in the order given. Within a file they go from the bottom of the file to the top, so the line numbers quoted here are those of the file before any edit and stay right.
Each OLD occurs exactly once in its file and is made of whole lines. Each fenced block is exact text: its first and last lines are real content, and nothing is blank at either end. Every block is plain ASCII.
Several steps carry the same OLD and NEW for different files. Each step is still its own edit of its own file: do every one of them.
Some lines in the blocks are long. Copy each as one line: do not wrap it and do not shorten it.
Do not change anything else: no other wording, no reformatting, no added comments.

## STEP 1
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is lines 105 to 107 of the untouched file (3 lines). Its first line is `.wide figcaption { left: 0; position: sticky; }` and its last line is `</style>`.
NEW has 4 lines.

OLD:
`````text
    .wide figcaption { left: 0; position: sticky; }
  }
</style>
`````

NEW:
`````text
    .wide figcaption { left: 0; position: sticky; }
  }
  @media print { .full { display: none; } .wide { margin-bottom: 2.8rem; } }
</style>
`````

## STEP 2
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is line 97 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  @media (max-width: 840px) { figure { margin-left: 0; margin-right: 0; } }
`````

NEW:
`````text
  @media (max-width: 760px) { figure { margin-left: 0; margin-right: 0; } }
`````

## STEP 3
FILE: docs/you-dont-need-a-chainsaw.html
KIND: edit_file
OLD is line 92 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  figure { margin: 2.4rem -3.5rem 2.8rem; }
`````

NEW:
`````text
  figure { margin: 2.4rem max(-3.5rem, 50% - 50vw + 1rem) 2.8rem; }
`````

## STEP 4
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is lines 105 to 107 of the untouched file (3 lines). Its first line is `.wide figcaption { left: 0; position: sticky; }` and its last line is `</style>`.
NEW has 4 lines.

OLD:
`````text
    .wide figcaption { left: 0; position: sticky; }
  }
</style>
`````

NEW:
`````text
    .wide figcaption { left: 0; position: sticky; }
  }
  @media print { .full { display: none; } .wide { margin-bottom: 2.8rem; } }
</style>
`````

## STEP 5
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 97 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  @media (max-width: 840px) { figure { margin-left: 0; margin-right: 0; } }
`````

NEW:
`````text
  @media (max-width: 760px) { figure { margin-left: 0; margin-right: 0; } }
`````

## STEP 6
FILE: docs/ollama-claude-desktop.html
KIND: edit_file
OLD is line 92 of the untouched file, one line.
NEW has 1 line.

OLD:
`````text
  figure { margin: 2.4rem -3.5rem 2.8rem; }
`````

NEW:
`````text
  figure { margin: 2.4rem max(-3.5rem, 50% - 50vw + 1rem) 2.8rem; }
`````

## STEP 7
Check the result with this one command:

    sha256sum docs/you-dont-need-a-chainsaw.html docs/ollama-claude-desktop.html

It must print exactly these 2 lines:

    5ef9f376ba2a1ca9db1cb6f7612784cc289824c50676e49d7553ad06c00c5c3e  docs/you-dont-need-a-chainsaw.html
    8acb296e59be94092ffa38d0f7f75d7c45dbdb60d30914474782017ba9025e18  docs/ollama-claude-desktop.html

When all 2 lines match, finish with a one-line summary. Do not run the rest of the test suite yourself: the gate runs it after you finish.

When a line does not match: do not experiment and do not rewrite a block in your own way. Read that file with read_file and compare it with the NEW block of each step for that file, character by character. The usual causes are a step that was skipped or applied twice, a long line that was wrapped or cut, a changed indentation, or a dropped or added closing brace, bracket or quote on the last line of a block. Correct it with one edit_file and check again. If the lines still differ after two corrections, finish and report the lines you got.
``````

**Run each with:** the invocation in `CLAUDE.md`, with `--task-file`, `--branch-from` as named above, `--cpus 6 --memory 16g --max-turns 100`, a derived image that has pytest-xdist (here `dirtywork-worker-pytest-xdist:0.15`), and `--verify "python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs && printf '%s\n' '<sha256>  <path>' ... | sha256sum -c -"` with the sums of that brief's files.
