# A home page that shows the product first: plan

**Goal:** rewrite `docs/index.html` as the page in the spec (`docs/superpowers/specs/2026-12-31-home-page-redesign-design.md`).

**Updated on 2026-12-31, after the release of 0.16.1:** the page names 0.16.1 in its three places. The step for `docs/sitemap.xml` is gone: PR #285 already set the home page's `lastmod` to 2026-12-31. If this page is merged on a later day, set that date to the day of the merge in the same pull request.

**Updated again on 2026-12-31, after the first look in a browser:** the first version of the page had layout faults that only a browser shows, and its first run did not copy the page exactly. The page was corrected (the spec lists what changed, in its last section), and the brief was hardened: the page is pure ASCII, and in a second step the worker checks its own copy. The brief below is the one that built the page. Its first version is in this file's history, and the ledger has every run: `docs/superpowers/bench/2026-12-31-home-page-ledger.md`.

**How:** one brief, run by the released dirtywork with a local model, on Jim's Mac. The page in the brief is the tested reference; the result must equal it byte for byte (sha256 `67981d99fcf5d9ca4d6cf0d1d432e288d527c8dc566046b7396e72f4a043176c`, 535 lines). The spec and the first versions of this plan and of the page were written by Claude in a cloud session, which cannot run the worker. The corrections were made and the runs were started in a session on the Mac.

**Checks before the PR leaves draft**

- `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py` passes (one version named, every sitemap URL has a file).
- `shasum -a 256 docs/index.html` prints the sha256 above.
- `python3 tools/site_check.py version` says `version: ok` (PyPI has 0.16.1).
- Look at the page in a browser at 1440px and at 390px, once in dark and once in light: no text cut off, nothing overlapping, the screenshot shows its top part, the Copy buttons copy.
- After the merge, the `Website` workflow on `main` passes before the page is called live.

**Decisions**

- The whole file is replaced with one `write_file`. A rewrite of every section as edit pairs would be longer than the file and easier to get wrong.
- The screenshot provenance comment is kept word for word.
- The GitHub button has no logo: the logo's SVG path is full of dotted numbers, and `named_versions` reads them as versions.
- The page is pure ASCII and has no apostrophe character: every special character is an HTML entity. On its first run the worker replaced a curly apostrophe with a straight one. An entity is plain text to copy, and "no apostrophe anywhere" can be checked with one `grep`.
- The brief ends with a check that the worker runs itself (`wc -l` and `sha256sum`), and the gate checks the same sum. On the first run the worker left out the newline after `</html>`, and nothing in the run noticed. With the check it finds that itself and adds the newline.

## Brief H1

``````text
The home page of the website, `docs/index.html`, gets a new design: a bar with the mark and the release, a hero with the install line and a Copy button, the Worker Observatory screenshot right under it, three steps, the sandbox, measured numbers, the posts and a closing panel. Dark unless the reader asks for light. Only one file changes, and the tests already cover it.

Touch ONLY this file: `docs/index.html`.
Use paths relative to the working directory, with no leading slash: `docs/index.html`, not `/work/docs/index.html`.
Do not search or read any file first: go straight to the write in STEP 1, then run STEP 2.
`docs/index.html` exists and is replaced as a whole: write it with ONE write_file call, with `path` set to `docs/index.html` and `content` set to the whole CONTENT below. The content string ends with `</html>` and then one newline. Never write the file in pieces and never use append_file or edit_file. The only other change allowed is the `printf` in STEP 2.
The file must hold every character exactly as the block shows it: add none, remove none, reword nothing, and do not "fix" any comment, string or style rule. Lines that look repeated, such as the `-webkit-` declarations and the two colour lists, are intended.
The file is pure ASCII and has no apostrophe character anywhere. Special characters are written as HTML entities: `&middot;`, `&nbsp;`, `&rarr;`, `&darr;`, `&uarr;` and `&rsquo;`. Copy each entity letter for letter and never replace one with the character it stands for. Where a word has an apostrophe the file says `&rsquo;`, as in `doesn&rsquo;t`.
Line 441 of the file ends in one backslash, a shell line continuation inside a `pre` block. The file holds exactly that one backslash.
Do not change anything else.

The fenced block is exact file text. Its first and last lines are real content (nothing blank at either end). Blank lines inside the block are real and must be kept.

## STEP 1
FILE: docs/index.html
KIND: write_file
CONTENT has 535 lines.

CONTENT:
`````text
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="dark light">
<link rel="icon" href="/favicon.svg" type="image/svg+xml">
<title>dirtywork</title>
<meta name="description" content="dirtywork delegates coding tasks to free local LLMs in isolated git worktrees, so your frontier model only plans and reviews. pipx install dirtywork.">
<link rel="canonical" href="https://dirtywork.run/">
<meta property="og:type" content="website">
<meta property="og:title" content="dirtywork">
<meta property="og:description" content="Frontier models do the thinking. Local models do the dirty work. Delegate coding tasks to free local LLMs in isolated git worktrees.">
<meta property="og:url" content="https://dirtywork.run/">
<meta property="og:image" content="https://dirtywork.run/og-card.png">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="dirtywork">
<meta name="twitter:description" content="Frontier models do the thinking. Local models do the dirty work. Delegate coding tasks to free local LLMs in isolated git worktrees.">
<meta name="twitter:image" content="https://dirtywork.run/og-card.png">
<script type="application/ld+json">
{
  "@context": "https://schema.org",
  "@type": "SoftwareApplication",
  "name": "dirtywork",
  "url": "https://dirtywork.run/",
  "description": "A CLI harness that delegates coding tasks to local LLMs in isolated git worktrees, producing a reviewable diff and a full JSONL transcript for a frontier-model orchestrator to audit.",
  "operatingSystem": "macOS, Linux",
  "applicationCategory": "DeveloperApplication",
  "offers": { "@type": "Offer", "price": "0", "priceCurrency": "USD" }
}
</script>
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
  body {
    background-image:
      linear-gradient(27deg, #10140F 5px, transparent 5px),
      linear-gradient(207deg, #10140F 5px, transparent 5px),
      linear-gradient(27deg, #0C100C 5px, transparent 5px),
      linear-gradient(207deg, #0C100C 5px, transparent 5px),
      linear-gradient(90deg, #0B0E0B 10px, transparent 10px),
      linear-gradient(#0D110D 25%, #0B0E0B 25%, #0B0E0B 50%, transparent 50%, transparent 75%, #0E120E 75%, #0E120E);
    background-size: 20px 20px;
    background-position: 0 5px, 10px 0, 0 10px, 10px 5px, 0 0, 0 0;
  }
  @media (prefers-color-scheme: light) {
    body {
      background-image:
        linear-gradient(27deg, #F2F4F1 5px, transparent 5px),
        linear-gradient(207deg, #F2F4F1 5px, transparent 5px),
        linear-gradient(27deg, #F5F6F4 5px, transparent 5px),
        linear-gradient(207deg, #F5F6F4 5px, transparent 5px),
        linear-gradient(90deg, #F6F7F5 10px, transparent 10px),
        linear-gradient(#F4F6F3 25%, #F6F7F5 25%, #F6F7F5 50%, transparent 50%, transparent 75%, #F4F5F2 75%, #F4F5F2);
    }
  }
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

  /* ---------- hero ---------- */
  .hero { display: flex; flex-wrap: wrap; gap: clamp(2.25rem, 5vw, 3.5rem); align-items: center; padding-top: clamp(2.5rem, 8vw, 3.5rem); padding-bottom: 3.5rem; }
  .hero-main { flex: 999 1 35rem; min-width: 0; }
  .hero-side { flex: 1 1 21rem; min-width: 0; display: flex; flex-direction: column; gap: 0.9rem; }
  .news { position: relative; display: inline-flex; align-items: center; gap: 0.6rem; max-width: 100%; padding: 0.35rem 0.9rem 0.35rem 0.35rem; border: 1px solid var(--line-strong); border-radius: 1.25rem; background: var(--panel); color: var(--ink-soft); text-decoration: none; font-size: 0.82rem; }
  .news:hover { color: var(--ink); }
  /* The pill stays slim; this gives it a touch target 44px high. */
  .news::after { content: ""; position: absolute; left: 0; right: 0; top: 50%; height: 2.75rem; transform: translateY(-50%); }
  .news .tag { padding: 0.1rem 0.6rem; border-radius: 999px; background: var(--pill-bg); color: var(--pill-ink); font-weight: 600; font-size: 0.75rem; }
  h1 { margin: 1.75rem 0 0; font-size: clamp(2.6rem, 6.4vw, 4.5rem); line-height: 1.02; letter-spacing: -0.035em; font-weight: 700; }
  h1 span, h2 span { display: block; text-wrap: balance; }
  h1 .dirty { color: var(--local); }
  .lede { margin: 1.75rem 0 0; max-width: 39rem; font-size: 1.2rem; color: var(--ink-soft); }
  .lede strong { color: var(--ink); font-weight: 600; }
  .install-card { margin-top: 2.25rem; max-width: 35rem; border: 1px solid var(--line-strong); border-radius: 14px; background: var(--panel); padding: 1.1rem 1.1rem 0.9rem; }
  .install-card .label { font-size: 0.82rem; color: var(--ink-faint); }
  .install-row { margin-top: 0.6rem; display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; }
  .install-row code { flex: 1 1 15rem; font-size: 1.05rem; color: var(--ink); }
  .install-row .p { color: var(--ink-faint); user-select: none; }
  .copy { min-width: 5.5rem; min-height: 2.75rem; padding: 0 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--panel-2); color: var(--ink); font-weight: 500; font-size: 0.9rem; font-family: inherit; cursor: pointer; }
  .copy:hover { border-color: var(--ink-faint); }
  .drivers { margin-top: 0.9rem; padding-top: 0.75rem; border-top: 1px solid var(--line); display: flex; flex-wrap: wrap; align-items: center; gap: 0.5rem; font-size: 0.82rem; color: var(--ink-faint); }
  .drivers span + span { padding: 0.15rem 0.6rem; border: 1px solid var(--line-strong); border-radius: 999px; color: var(--frontier); }
  .actions { margin-top: 1.75rem; display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center; }
  .btn { display: inline-flex; align-items: center; gap: 0.6rem; min-height: 3rem; padding: 0 1.3rem; border-radius: 12px; text-decoration: none; font-weight: 600; font-size: 0.95rem; }
  .btn-primary { background: var(--local); color: var(--on-local); }
  .btn-primary:hover { background: var(--local-hover); color: var(--on-local); }
  .btn-quiet { border: 1px solid var(--line-strong); color: var(--ink); font-weight: 500; }
  .btn-quiet:hover { color: var(--ink); background: var(--panel); }
  .btn svg { width: 1rem; height: 1rem; fill: currentColor; }
  .fineprint { margin: 1.1rem 0 0; max-width: 39rem; font-size: 0.82rem; color: var(--ink-faint); }
  .role { border-radius: 16px; padding: 1.35rem; border: 1px solid; }
  .role.frontier { background: var(--frontier-tint); border-color: var(--frontier-edge); }
  .role.local { background: var(--local-tint); border-color: var(--local-edge); }
  .role .who { font-size: 0.75rem; letter-spacing: 0.12em; text-transform: uppercase; }
  .role.frontier .who { color: var(--frontier); }
  .role.local .who { color: var(--local); }
  .role .what { margin-top: 0.6rem; font-size: 1.1rem; font-weight: 600; line-height: 1.4; }
  .role .cost { margin-top: 0.4rem; font-size: 0.9rem; color: var(--ink-soft); }
  .handoff { align-self: center; display: flex; flex-wrap: wrap; justify-content: center; gap: 0 1.5rem; font-size: 0.82rem; color: var(--ink-faint); }

  /* ---------- product ---------- */
  .window { border: 1px solid var(--line); border-radius: 18px; background: var(--panel); overflow: hidden; }
  .window-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; padding: 0.75rem 1.1rem; border-bottom: 1px solid var(--line); font-size: 0.82rem; color: var(--ink-faint); }
  .lights { display: flex; gap: 0.45rem; }
  .lights span { width: 0.7rem; height: 0.7rem; border-radius: 50%; background: var(--line-strong); }
  .window-bar code { flex: 1 1 12rem; }
  .window picture { display: block; position: relative; }
  .window img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; object-position: top; }
  /* The picture is cropped to its top part; the fade shows that it goes on. */
  .window picture::after { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: 18%; background: linear-gradient(transparent, var(--panel)); pointer-events: none; }
  .window-foot { margin: 0.7rem 0 0; font-size: 0.82rem; color: var(--ink-faint); }
  .window-foot a { white-space: nowrap; }
  /* The full-size link opens the picture of the theme the reader sees. */
  .if-light { display: none; }
  @media (prefers-color-scheme: light) { .if-light { display: inline; } .if-dark { display: none; } }
  .features { display: grid; grid-template-columns: minmax(0, 1fr); gap: 2rem; padding-top: 2.5rem; }
  .features h3 { margin: 0; font-size: 1rem; font-weight: 600; }
  .features p { margin: 0.35rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }

  /* ---------- sections ---------- */
  .kicker { font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--local); }
  .kicker.frontier { color: var(--frontier); }
  h2 { margin: 0.9rem 0 0; max-width: 48rem; font-size: clamp(2rem, 4vw, 3rem); line-height: 1.1; letter-spacing: -0.03em; font-weight: 700; text-wrap: balance; }
  .section-lede { margin: 1.1rem 0 0; max-width: 40rem; font-size: 1.05rem; color: var(--ink-soft); }
  .cards { margin-top: 2.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 1.25rem; }
  .card { border: 1px solid var(--line); border-radius: 16px; background: var(--panel); padding: 1.5rem; }
  .card .num { color: var(--local); font-size: 0.9rem; }
  .card h3 { margin: 0.75rem 0 0; font-size: 1.25rem; font-weight: 600; }
  .card pre { margin: 1rem 0 0; padding: 0.9rem 1rem; border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.85rem; white-space: pre-wrap; overflow-wrap: anywhere; }
  .card p { margin: 0.75rem 0 0; font-size: 0.9rem; color: var(--ink-soft); }
  .card p code { color: var(--ink); }
  .grid-lines { margin-top: 2.5rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 1px; background: var(--line); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; }
  .grid-lines div { background: var(--panel); padding: 1.5rem; }
  .grid-lines code { font-size: 0.95rem; color: var(--local); }
  .grid-lines p { margin: 0.5rem 0 0; font-size: 0.9rem; color: var(--ink-soft); }
  .note { margin: 1.1rem 0 0; font-size: 0.88rem; color: var(--ink-faint); }
  .stats { margin-top: 2.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 2.25rem 1.25rem; }
  .stats + .note { margin-top: 2rem; }
  .stat { border-top: 2px solid var(--local); padding-top: 1.25rem; }
  .stat.frontier { border-top-color: var(--frontier); }
  .stat .big { font-size: 3.5rem; font-weight: 700; letter-spacing: -0.04em; line-height: 1; }
  .stat p { margin: 0.75rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }
  .stat p code { color: var(--ink); }
  .posts { margin-top: 2.75rem; display: grid; grid-template-columns: minmax(0, 1fr); gap: 1.25rem; }
  .post { display: block; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); padding: 1.5rem; color: var(--ink); text-decoration: none; }
  .post:hover { color: var(--ink); border-color: var(--line-strong); }
  .post .date { font-size: 0.75rem; color: var(--ink-faint); }
  .post .title { margin: 0.6rem 0 0; font-size: 1.2rem; font-weight: 600; text-wrap: balance; }
  .post .sum { margin-top: 0.5rem; font-size: 0.9rem; color: var(--ink-soft); }
  .archive { margin: 2rem 0 0; padding: 0; list-style: none; columns: 2 18rem; column-gap: 2rem; font-size: 0.9rem; }
  .archive li { display: flex; align-items: baseline; gap: 0.9rem; border-top: 1px solid var(--line); break-inside: avoid; }
  .archive .date { flex: none; font-size: 0.75rem; color: var(--ink-faint); }
  .archive a { display: flex; align-items: center; flex: 1 1 auto; min-height: 2.75rem; padding: 0.4rem 0; line-height: 1.35; }
  .closing { display: flex; flex-wrap: wrap; gap: 1.75rem; align-items: center; justify-content: space-between; border: 1px solid var(--line); border-radius: 20px; background: var(--panel); padding: 3rem 2rem; }
  .closing-text { flex: 1 1 26rem; min-width: 0; }
  .closing-text .big { margin: 0; max-width: none; font-size: clamp(1.6rem, 3vw, 2.25rem); font-weight: 700; letter-spacing: -0.03em; line-height: 1.15; text-wrap: balance; }
  .closing-text p { margin: 0.9rem 0 0; max-width: 40rem; font-size: 0.95rem; color: var(--ink-soft); }
  .closing .install-row { margin: 0; flex: 0 1 auto; align-items: stretch; }
  .closing .install-row .p { color: var(--code-dim); }
  .closing .install-row code { flex: 0 1 auto; padding: 0.75rem 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.95rem; }
  footer { padding-top: 4.5rem; padding-bottom: 3.5rem; }
  .foot { border-top: 1px solid var(--line); padding-top: 1.75rem; display: flex; flex-wrap: wrap; gap: 1rem 2rem; align-items: center; font-size: 0.9rem; color: var(--ink-faint); }
  .foot a { color: var(--ink-soft); }
  .foot > a { display: inline-flex; align-items: center; min-height: 2.75rem; }
  .foot .wordmark { color: var(--ink); font-weight: 800; }
  .foot .credit { flex: 1 1 auto; text-align: right; }
  @media (max-width: 60rem) { .foot .credit { text-align: left; } }

  /* ---------- widths ---------- */
  .features p, .card p, .grid-lines p, .stat p, .post .sum, .note, .fineprint, .closing-text p, .archive a { text-wrap: pretty; }
  @media (min-width: 40rem) {
    .features, .grid-lines, .cards { grid-template-columns: repeat(2, minmax(0, 1fr)); }
    .cards > :last-child { grid-column: 1 / -1; }
  }
  @media (min-width: 48rem) {
    .stats, .posts { grid-template-columns: repeat(3, minmax(0, 1fr)); }
  }
  @media (min-width: 64rem) {
    .features, .grid-lines { grid-template-columns: repeat(4, minmax(0, 1fr)); }
    .cards { grid-template-columns: repeat(3, minmax(0, 1fr)); }
    .cards > :last-child { grid-column: auto; }
    /* One-line and two-line commands get boxes of one height, so the text under them starts level. */
    .card pre { min-height: 4.55rem; display: grid; align-content: center; }
  }
  /* Phones: buttons as wide as the column, a larger crop of the screenshot, tighter cards. */
  @media (max-width: 32rem) {
    h1 { font-size: clamp(2.2rem, 10.7vw, 2.6rem); }
    .install-row code { font-size: 1rem; }
    .install-row .copy, .btn { flex: 1 1 100%; }
    .btn { justify-content: center; }
    .drivers { gap: 0.4rem; }
    .drivers span:first-child { flex: 1 1 100%; }
    .drivers span + span { padding: 0.15rem 0.45rem; }
    .window-bar { flex-wrap: nowrap; }
    .window-bar > span:last-child { display: none; }
    .window img { width: 190%; }
    .window picture::before { content: ""; position: absolute; top: 0; right: 0; bottom: 0; width: 14%; background: linear-gradient(90deg, transparent, var(--panel)); pointer-events: none; }
    .role, .card, .grid-lines div, .post { padding: 1.25rem; }
    .card pre { padding: 0.9rem 0.75rem; }
    .closing { padding: 2rem 1.5rem; }
    .closing .install-row, .closing .install-row code { flex: 1 1 100%; }
    .closing .install-row code { padding: 0.75rem; }
    .foot { gap: 0 1.5rem; }
    .foot .credit { margin-top: 0.5rem; }
  }
  @media (forced-colors: active) {
    .btn-primary, .news .tag { border: 1px solid; }
    .grid-lines div { outline: 1px solid CanvasText; }
  }
</style>
</head>
<body>
<a class="skip" href="#main">Skip to the content</a>

<nav class="nav" aria-label="Site">
  <div class="wrap">
    <a class="brand" href="/"><svg class="brand-mark" viewBox="55 106 700 589" aria-hidden="true"><use href="/favicon.svg#mark"/></svg><span>dirtywork<span class="dot">.</span></span></a>
    <div class="nav-links">
      <a href="#how">How it works</a>
      <a href="#observatory">Observatory</a>
      <a href="#safety">Safety</a>
      <a href="#receipts">Receipts</a>
      <a href="#writing">Writing</a>
      <a href="orchestrator-setup.html">Setup guide</a>
    </div>
    <a class="gh" href="https://github.com/JimboSchneider/dirtywork/releases/latest"><span class="gh-label">GitHub</span><span class="sep"></span><span class="ver mono">v0.16.1 beta</span></a>
  </div>
</nav>

<main id="main">
<header class="wrap hero">
  <div class="hero-main">
    <a class="news" href="one-line-one-report.html"><span class="tag">New</span><span>One line that says what needs you, and dirtywork batch</span><span aria-hidden="true">&rarr;</span></a>
    <h1><span>Frontier models do the thinking.</span><span class="dirty">Local models do&nbsp;the dirty work.</span></h1>
    <p class="lede">dirtywork hands coding tasks to the free model already running on your machine, in a locked-down Docker sandbox and its own git worktree. Your frontier agent plans and reviews. <strong>Nothing merges without review.</strong></p>
    <div class="install-card">
      <div class="label">Install, then point your agent at it</div>
      <div class="install-row">
        <code><span class="p">$ </span>pipx install dirtywork</code>
        <button class="copy" type="button" data-copy="pipx install dirtywork" hidden>Copy</button>
      </div>
      <div class="drivers"><span>Driven by</span><span>Claude Code</span><span>Codex CLI</span><span>Grok Build</span></div>
    </div>
    <div class="actions">
      <a class="btn btn-primary" href="orchestrator-setup.html">Read the setup guide</a>
      <a class="btn btn-quiet" href="https://youtu.be/BZZpc1zOlwk"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5v11l9-5.5z"/></svg>Watch the 2-minute intro</a>
    </div>
    <p class="fineprint">MIT licensed&nbsp;&middot; Python 3.11+, standard library only&nbsp;&middot; macOS and Linux (Windows through WSL2)&nbsp;&middot; needs LM&nbsp;Studio, Bionic, Ollama or another OpenAI-compatible server, and Docker for the default sandbox</p>
  </div>
  <div class="hero-side">
    <div class="role frontier">
      <div class="who mono">Frontier &middot; you or your agent</div>
      <div class="what">Plans the task, reviews the diff, commits what survives.</div>
      <div class="cost">Spends judgment.</div>
    </div>
    <div class="handoff mono" aria-hidden="true"><span>&darr; dirtywork run</span><span>&uarr; diff + transcript</span></div>
    <div class="role local">
      <div class="who mono">Local &middot; the worker</div>
      <div class="what">Explores the repo, edits, runs the tests in a sandbox.</div>
      <div class="cost">Spends electricity. $0 a run.</div>
    </div>
  </div>
</header>

<section id="observatory" class="wrap" aria-labelledby="observatory-heading">
  <h2 id="observatory-heading" class="sr-only">Worker Observatory</h2>
  <!--
    Screenshot provenance: merged main f9143096752ebadfa9d9722c9398ca7a283c7f6e
    (PR #268), captured 2026-12-30. Both PNGs are 2560 x 2948 at 2x.
    Six fictional records are committed in docs/fixtures/worker-observatory/runs;
    they are illustrative data, not measured product performance. No live workers
    or real repositories are used. Capture controls use Ion, repository Atlas,
    sample-rounding, Run activity, and light/dark appearance. The frame starts at
    the dashboard header and ends 24 CSS px after complete verification evidence.

    Regenerate from the repository root with Python 3.11+ and Node 22+:
      git fetch origin main
      capture_runs=$(mktemp -d /tmp/dirtywork-observatory.XXXXXX)
      cp -R docs/fixtures/worker-observatory/runs "$capture_runs/runs"
      python3 -m dirtywork dashboard --port 8768 --runs-dir "$capture_runs/runs"
    In a second terminal, install optional capture tooling outside the checkout:
      capture_tools=$(mktemp -d /tmp/dirtywork-observatory-tools.XXXXXX)
      npm install --prefix "$capture_tools" playwright@1.62.1
      "$capture_tools/node_modules/.bin/playwright" install chromium
      NODE_PATH="$capture_tools/node_modules" node docs/fixtures/worker-observatory/capture.cjs
    CHROMIUM_EXECUTABLE_PATH may select an existing Chromium/Chrome executable.
    The script checks the six fixture slugs and served assets against origin/main,
    uses a 1280 CSS px viewport at device scale 2, and saves lossless PNGs under
    docs/assets. Stop the preview server when finished. Recheck the composition,
    dimensions, and revision above whenever dashboard UI changes.
  -->
  <figure class="window" style="margin: 0">
    <div class="window-bar"><span class="lights" aria-hidden="true"><span></span><span></span><span></span></span><code>dirtywork dashboard --open</code><span>Worker Observatory</span></div>
    <picture>
      <source srcset="assets/worker-observatory-light.png" media="(prefers-color-scheme: light)">
      <img src="assets/worker-observatory-dark.png" width="2560" height="2948" loading="lazy" decoding="async" alt="Worker Observatory showing how many runs wait for review, an example run that needs review, and the list of runs.">
    </picture>
  </figure>
  <p class="window-foot">dirtywork 0.16.1 with illustrative sample data&nbsp;&middot; <a class="if-dark" href="assets/worker-observatory-dark.png">View full-size image</a><a class="if-light" href="assets/worker-observatory-light.png">View full-size image</a>&nbsp;&middot; Already installed? Run <code>pipx upgrade dirtywork</code> first.</p>
  <div class="features">
    <div><h3>Know what needs you</h3><p>One line says how many runs are working and how many wait for your review.</p></div>
    <div><h3>See progress live</h3><p>Activity, verification evidence and file diffs as worker actions finish.</p></div>
    <div><h3>Time your review</h3><p>Accept or Reject stops the timer and records the outcome and your note.</p></div>
    <div><h3>Choose what to delegate</h3><p>Compare acceptance and review effort by task type, with sample counts in view.</p></div>
  </div>
</section>

<section id="how" class="wrap" aria-labelledby="how-heading">
  <div class="kicker mono">How it works</div>
  <h2 id="how-heading"><span>Three steps.</span> <span>Your agent learns the loop once.</span></h2>
  <div class="cards">
    <div class="card">
      <div class="num mono">01</div>
      <h3>Install it</h3>
      <pre><code>pipx install dirtywork</code></pre>
      <p>Needs LM&nbsp;Studio, Bionic, Ollama or another OpenAI-compatible server with a tool-calling model, and Docker for the sandbox (<code>--sandbox none</code> runs on the host).</p>
    </div>
    <div class="card">
      <div class="num mono">02</div>
      <h3>Teach your agent</h3>
      <pre><code>dirtywork init --repo .</code></pre>
      <p>Writes a skill your agent reads. For Codex CLI, Grok Build and the rest, add <code>--agent codex</code>.</p>
    </div>
    <div class="card">
      <div class="num mono">03</div>
      <h3>Hand off the grunt work</h3>
      <pre><code>dirtywork run --repo . \
  "Add tests for parser.ts"</code></pre>
      <p>You get a diff and a full JSONL transcript. Nothing is committed for you, and <code>dirtywork resume</code> sends a run back with your feedback.</p>
    </div>
  </div>
</section>

<section id="safety" class="wrap" aria-labelledby="safety-heading">
  <div class="kicker mono">Contained by default</div>
  <h2 id="safety-heading"><span>The worker gets a shell.</span> <span>It doesn&rsquo;t get your machine.</span></h2>
  <p class="section-lede">Every tool call runs inside a locked-down container over an isolated worktree. Every refusal is written to the transcript, so you see attempted escapes at review time.</p>
  <div class="grid-lines">
    <div><code>--network none</code><p>No network by default.</p></div>
    <div><code>--read-only</code><p>Read-only root filesystem.</p></div>
    <div><code>--cap-drop ALL</code><p>No Linux capabilities, plus memory, CPU and process limits.</p></div>
    <div><code>firewall_denial</code><p>The Worker Action Firewall rules on each call first. A refusal is logged with a reason code.</p></div>
  </div>
  <p class="note"><a href="https://github.com/JimboSchneider/dirtywork/blob/main/docs/security.md">Read the security model</a>, including what <code>--sandbox none</code> gives up.</p>
</section>

<section id="receipts" class="wrap" aria-labelledby="receipts-heading">
  <div class="kicker frontier mono">Receipts, not testimonials</div>
  <h2 id="receipts-heading">Measured on the machine it was built on.</h2>
  <div class="stats">
    <div class="stat"><div class="big">68 s</div><p>Four briefs side by side with <code>dirtywork batch</code>, against 238&nbsp;s one after another. All four correct.</p></div>
    <div class="stat"><div class="big">6.6 ms</div><p>Browser work per dashboard refresh with 780 <span class="nb">made-up</span> runs, down from 43.7&nbsp;ms.</p></div>
    <div class="stat frontier"><div class="big">$0</div><p>Per worker run on your own hardware. Your frontier model only spends tokens on planning and review.</p></div>
  </div>
  <p class="note">From <a href="one-line-one-report.html">One Line, One Report</a> (2026-12-31). Batch trial on a Mac with 12 cores for Docker, 3 CPUs and 6 GB per run.</p>
</section>

<section id="writing" class="wrap" aria-labelledby="writing-heading">
  <div class="kicker mono">Writing</div>
  <h2 id="writing-heading">From the build log</h2>
  <div class="posts">
    <a class="post" href="one-line-one-report.html"><div class="date mono">2026-12-31</div><h3 class="title">One Line, One Report</h3><div class="sum">A dashboard that says what needs you, and several briefs at once.</div></a>
    <a class="post" href="it-worked-every-time-before.html"><div class="date mono">2026-08-29</div><h3 class="title">It Worked Every Time Before</h3><div class="sum">Two orchestration mistakes in one afternoon, both Claude&rsquo;s and both self-caught.</div></a>
    <a class="post" href="there-was-nothing-to-format.html"><div class="date mono">2026-08-29</div><h3 class="title">There Was Nothing to Format</h3><div class="sum">The plan was a format per tool. The docs said one shared skills directory.</div></a>
  </div>
  <ul class="archive">
    <li><span class="date mono">2026-08-27</span><a href="how-do-i-get-your-setup.html">How Do I Get Your Setup?</a></li>
    <li><span class="date mono">2026-08-26</span><a href="ollama-claude-desktop.html">Ollama Puts a Local Model Behind Claude Desktop</a></li>
    <li><span class="date mono">2026-08-26</span><a href="nothing-changed.html">Nothing Changed</a></li>
    <li><span class="date mono">2026-08-24</span><a href="you-dont-need-a-chainsaw.html">You Don&rsquo;t Need a Chainsaw for Every Cut</a></li>
    <li><span class="date mono">2026-08-23</span><a href="the-reviews-outranked-the-spec.html">The Reviews Outranked the Spec</a></li>
    <li><span class="date mono">2026-08-18</span><a href="what-the-meter-said.html">What the Meter Said</a></li>
    <li><span class="date mono">2026-08-17</span><a href="every-failure-was-the-harness.html">Every Failure Was the Harness</a></li>
    <li><span class="date mono">2026-08-14</span><a href="the-tool-renamed-itself.html">The Tool Renamed Itself</a></li>
    <li><span class="date mono">2026-08-14</span><a href="building-localagent.html">Building localagent</a></li>
  </ul>
</section>

<section class="wrap" aria-label="Get started">
  <div class="closing">
    <div class="closing-text">
      <h2 class="big">Give the dirty work to the model that&rsquo;s already running.</h2>
      <p>0.16.1 is a beta. It works on my setup, Bionic serving Qwen3.6 with Claude Code driving (Codex CLI and Grok Build in smaller tests), and it&rsquo;s young everywhere else. Flags and output may shift. <a href="https://github.com/JimboSchneider/dirtywork/issues">Tell&nbsp;me&nbsp;what&nbsp;breaks.</a></p>
    </div>
    <div class="install-row">
      <code><span class="p">$ </span>pipx install dirtywork</code>
      <button class="copy" type="button" data-copy="pipx install dirtywork" hidden>Copy</button>
    </div>
  </div>
</section>
</main>

<footer class="wrap">
  <div class="foot">
    <span class="wordmark">dirtywork<span class="dot">.</span></span>
    <a href="https://github.com/JimboSchneider/dirtywork">GitHub</a>
    <a href="https://pypi.org/project/dirtywork/">PyPI</a>
    <a href="https://github.com/JimboSchneider/dirtywork#readme">Docs / README</a>
    <a href="https://www.youtube.com/@dirtyworkrun">YouTube</a>
    <a href="https://claude.ai/u/jimboschneider">Claude profile</a>
    <span class="credit">A <a href="https://dirtsimplesolutions.com">Dirt Simple Solutions</a> project&nbsp;&middot; MIT licensed</span>
  </div>
</footer>

<script>
  // Copy buttons: the page works without this; it only shows the buttons and makes them copy.
  for (const button of document.querySelectorAll("button[data-copy]")) {
    button.hidden = false;
    button.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(button.dataset.copy);
        button.textContent = "Copied";
      } catch {
        button.textContent = "Select and copy";
      }
      setTimeout(() => { button.textContent = "Copy"; }, 1600);
    });
  }
</script>
</body>
</html>
`````

## STEP 2
Check the copy with this one command:

    wc -l docs/index.html && sha256sum docs/index.html

It must print exactly these two lines:

    535 docs/index.html
    67981d99fcf5d9ca4d6cf0d1d432e288d527c8dc566046b7396e72f4a043176c  docs/index.html

When both lines match you are done: finish with a one-line summary. Do not run the test suite yourself: the gate runs it after you finish.

When they do not match:
- The first line says 534: run `tail -c 1 docs/index.html | wc -l`. If that prints 0, only the newline after `</html>` is missing: run `printf '\n' >> docs/index.html`, then run the check again. If it prints 1, a line was left out: write the whole file again as in STEP 1, then run the check again.
- Anything else: run `grep -nP '[^\x00-\x7F]|\x27' docs/index.html`. It should print nothing, and grep then reports exit code 1, which is the expected result and not an error. A line that it prints holds a character that has to be an entity. In both cases write the whole file again as in STEP 1, character for character from the CONTENT block, then run the check again.
Write the file again at most once. If the two lines still differ after that, finish and report the two lines you got. Never change the page to your own wording.
``````

**Run it with:** the invocation in `CLAUDE.md`, with an image that has pytest-xdist and `--verify "python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs && echo '67981d99fcf5d9ca4d6cf0d1d432e288d527c8dc566046b7396e72f4a043176c  docs/index.html' | sha256sum -c -"`.
