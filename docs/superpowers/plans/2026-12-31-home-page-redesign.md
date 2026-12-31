# A home page that shows the product first: plan

**Goal:** rewrite `docs/index.html` as the page in the spec (`docs/superpowers/specs/2026-12-31-home-page-redesign-design.md`), and move the home page's `lastmod` in `docs/sitemap.xml` to 2026-12-31.

**How:** one brief, run by the released dirtywork with a local model, on Jim's Mac. The page below is the tested reference; the result must equal it byte for byte (sha256 `386bc56ea4dad9193f89cf187ab98043553c3c113a115a21c2468531d1de7727`, 451 lines). The spec, this plan and the reference were written by Claude in a cloud session, which cannot run the worker. Nothing has been run yet: the ledger row and the review come with the run.

**Checks before the PR leaves draft**

- `python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py` passes (one version named, every sitemap URL has a file).
- `shasum -a 256 docs/index.html` prints the sha256 above.
- `python3 tools/site_check.py version` says `version: ok` (PyPI has 0.16.0).
- Look at the page in a browser at 1440px and at 390px, once in dark and once in light: no text cut off, nothing overlapping, the screenshot shows its top part, the Copy buttons copy.
- After the merge, the `Website` workflow on `main` passes before the page is called live.

**Decisions**

- The whole file is replaced with one `write_file`. A rewrite of every section as edit pairs would be longer than the file and easier to get wrong.
- The screenshot provenance comment is kept word for word.
- The GitHub button has no logo: the logo's SVG path is full of dotted numbers, and `named_versions` reads them as versions.

## Brief H1

``````text
The home page of the website, `docs/index.html`, gets a new design: a sticky bar, a hero with the install line and a Copy button, the Worker Observatory screenshot right under it, three steps, the sandbox, measured numbers, the posts and a closing panel. Dark unless the reader asks for light. Only two files change, and the tests already cover them.

Touch ONLY these files: `docs/index.html`, `docs/sitemap.xml`.
Use paths relative to the working directory, with no leading slash: `docs/index.html`, not `/work/docs/index.html`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are HTML, CSS and JavaScript source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the middle dot, the arrows and the curly apostrophe; copy each as that same character, never as an escape or an HTML entity. Do not "fix" or reword any comment or string.
Do not search or read a file before an edit: every block below is exact. Go straight from one step to the next.
`docs/index.html` exists and is replaced as a whole: write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file or edit_file.
`docs/sitemap.xml` exists: change it with ONE edit_file call. edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
Do not change anything else.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept. The file ends with one newline after `</html>`.

## STEP 1
FILE: docs/index.html
KIND: write_file
CONTENT has 451 lines.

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
        linear-gradient(27deg, #EEF0ED 5px, transparent 5px),
        linear-gradient(207deg, #EEF0ED 5px, transparent 5px),
        linear-gradient(27deg, #F3F5F2 5px, transparent 5px),
        linear-gradient(207deg, #F3F5F2 5px, transparent 5px),
        linear-gradient(90deg, #F5F6F4 10px, transparent 10px),
        linear-gradient(#F2F4F1 25%, #F5F6F4 25%, #F5F6F4 50%, transparent 50%, transparent 75%, #F1F3F0 75%, #F1F3F0);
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
  a { color: var(--local); text-underline-offset: 2px; }
  a:hover { color: var(--local-hover); }
  a:focus-visible, button:focus-visible { outline: 2px solid var(--local); outline-offset: 3px; border-radius: 6px; }
  .skip { position: absolute; left: -999px; }
  .skip:focus { left: 1rem; top: 1rem; z-index: 10; background: var(--panel); padding: 0.5rem 0.8rem; }
  .wrap { max-width: 75rem; margin: 0 auto; padding: 0 1.5rem; }
  section { padding-top: 7.5rem; scroll-margin-top: 4rem; }

  /* ---------- nav ---------- */
  .nav { position: sticky; top: 0; z-index: 5; background: var(--nav-bg); backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px); border-bottom: 1px solid var(--line); }
  .nav .wrap { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem 2rem; padding-top: 0.75rem; padding-bottom: 0.75rem; }
  .brand { display: inline-flex; align-items: center; gap: 0.55rem; color: var(--ink); text-decoration: none; font-weight: 800; font-size: 1.2rem; letter-spacing: -0.02em; }
  .brand:hover { color: var(--ink); }
  .brand-mark { width: 2.2rem; height: auto; fill: var(--mark); color: var(--ink); }
  .brand .dot, .wordmark .dot { color: var(--local); }
  .nav-links { display: flex; flex-wrap: wrap; gap: 0.4rem 1.5rem; font-size: 0.9rem; flex: 1 1 20rem; }
  .nav-links a { color: var(--ink-soft); text-decoration: none; }
  .nav-links a:hover { color: var(--ink); }
  .gh { display: inline-flex; align-items: center; gap: 0.6rem; min-height: 2.5rem; padding: 0 0.9rem; border: 1px solid var(--line-strong); border-radius: 999px; background: var(--panel); color: var(--ink); text-decoration: none; font-size: 0.9rem; font-weight: 500; }
  .gh:hover { color: var(--ink); background: var(--panel-2); }
  .gh .sep { width: 1px; height: 1rem; background: var(--line-strong); }
  .gh .ver { font-size: 0.75rem; color: var(--local); }

  /* ---------- hero ---------- */
  .hero { display: flex; flex-wrap: wrap; gap: 3.5rem; align-items: center; padding-top: 5.5rem; padding-bottom: 3.5rem; }
  .hero-main { flex: 999 1 35rem; min-width: 0; }
  .hero-side { flex: 1 1 21rem; min-width: 0; display: flex; flex-direction: column; gap: 0.9rem; }
  .news { display: inline-flex; flex-wrap: wrap; align-items: center; gap: 0.6rem; padding: 0.35rem 0.9rem 0.35rem 0.35rem; border: 1px solid var(--line-strong); border-radius: 999px; background: var(--panel); color: var(--ink-soft); text-decoration: none; font-size: 0.82rem; }
  .news:hover { color: var(--ink); }
  .news .tag { padding: 0.1rem 0.6rem; border-radius: 999px; background: var(--pill-bg); color: var(--pill-ink); font-weight: 600; font-size: 0.75rem; }
  h1 { margin: 1.75rem 0 0; font-size: clamp(2.6rem, 6.4vw, 5rem); line-height: 1.02; letter-spacing: -0.035em; font-weight: 700; }
  h1 span { display: block; }
  h1 .dirty { color: var(--local); }
  .lede { margin: 1.75rem 0 0; max-width: 39rem; font-size: 1.2rem; color: var(--ink-soft); }
  .lede strong { color: var(--ink); font-weight: 600; }
  .install-card { margin-top: 2.25rem; max-width: 35rem; border: 1px solid var(--line-strong); border-radius: 14px; background: var(--panel); padding: 1.1rem 1.1rem 0.9rem; }
  .install-card .label { font-size: 0.82rem; color: var(--ink-faint); }
  .install-row { margin-top: 0.6rem; display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; }
  .install-row code { flex: 1 1 15rem; font-size: 1.05rem; color: var(--ink); }
  .install-row .p { color: var(--ink-faint); user-select: none; }
  .copy { min-height: 2.75rem; padding: 0 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--panel-2); color: var(--ink); font-weight: 500; font-size: 0.9rem; font-family: inherit; cursor: pointer; }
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
  .fineprint { margin: 1.1rem 0 0; font-size: 0.82rem; color: var(--ink-faint); }
  .role { border-radius: 16px; padding: 1.35rem; border: 1px solid; }
  .role.frontier { background: var(--frontier-tint); border-color: var(--frontier-edge); }
  .role.local { background: var(--local-tint); border-color: var(--local-edge); }
  .role .who { font-size: 0.75rem; letter-spacing: 0.12em; text-transform: uppercase; }
  .role.frontier .who { color: var(--frontier); }
  .role.local .who { color: var(--local); }
  .role .what { margin-top: 0.6rem; font-size: 1.1rem; font-weight: 600; line-height: 1.4; }
  .role .cost { margin-top: 0.4rem; font-size: 0.9rem; color: var(--ink-soft); }
  .handoff { align-self: center; font-size: 0.82rem; color: var(--ink-faint); }

  /* ---------- product ---------- */
  .window { border: 1px solid var(--line); border-radius: 18px; background: var(--panel); overflow: hidden; }
  .window-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 0.75rem; padding: 0.75rem 1.1rem; border-bottom: 1px solid var(--line); font-size: 0.82rem; color: var(--ink-faint); }
  .lights { display: flex; gap: 0.45rem; }
  .lights span { width: 0.7rem; height: 0.7rem; border-radius: 50%; background: var(--line-strong); }
  .window-bar code { flex: 1 1 12rem; }
  .window img { display: block; width: 100%; height: auto; aspect-ratio: 16 / 9; object-fit: cover; object-position: top; }
  .window-foot { margin: 0.7rem 0 0; font-size: 0.82rem; color: var(--ink-faint); }
  .features { display: grid; grid-template-columns: repeat(auto-fit, minmax(15rem, 1fr)); gap: 2rem; padding-top: 2.5rem; }
  .features h3 { margin: 0; font-size: 1rem; font-weight: 600; }
  .features p { margin: 0.35rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }

  /* ---------- sections ---------- */
  .kicker { font-size: 0.75rem; letter-spacing: 0.14em; text-transform: uppercase; color: var(--local); }
  .kicker.frontier { color: var(--frontier); }
  h2 { margin: 0.9rem 0 0; max-width: 48rem; font-size: clamp(2rem, 4vw, 3rem); line-height: 1.1; letter-spacing: -0.03em; font-weight: 700; }
  .section-lede { margin: 1.1rem 0 0; max-width: 40rem; font-size: 1.05rem; color: var(--ink-soft); }
  .cards { margin-top: 2.75rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(18rem, 1fr)); gap: 1.25rem; }
  .card { border: 1px solid var(--line); border-radius: 16px; background: var(--panel); padding: 1.6rem; }
  .card .num { color: var(--local); font-size: 0.9rem; }
  .card h3 { margin: 0.75rem 0 0; font-size: 1.25rem; font-weight: 600; }
  .card pre { margin: 1rem 0 0; padding: 0.9rem 1rem; border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.88rem; white-space: pre-wrap; overflow-wrap: anywhere; }
  .card p { margin: 0.75rem 0 0; font-size: 0.9rem; color: var(--ink-soft); }
  .card p code { color: var(--ink); }
  .grid-lines { margin-top: 2.5rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(15.5rem, 1fr)); gap: 1px; background: var(--line); border: 1px solid var(--line); border-radius: 16px; overflow: hidden; }
  .grid-lines div { background: var(--panel); padding: 1.5rem; }
  .grid-lines code { font-size: 0.95rem; color: var(--local); }
  .grid-lines p { margin: 0.5rem 0 0; font-size: 0.9rem; color: var(--ink-soft); }
  .note { margin: 1.1rem 0 0; font-size: 0.88rem; color: var(--ink-faint); }
  .stats { margin-top: 2.75rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(16rem, 1fr)); gap: 1.25rem; }
  .stat { border-top: 2px solid var(--local); padding-top: 1.25rem; }
  .stat.frontier { border-top-color: var(--frontier); }
  .stat .big { font-size: 3.5rem; font-weight: 700; letter-spacing: -0.04em; line-height: 1; }
  .stat p { margin: 0.75rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }
  .stat p code { color: var(--ink); }
  .row-head { display: flex; flex-wrap: wrap; align-items: baseline; justify-content: space-between; gap: 0.75rem; }
  .row-head h2 { font-size: clamp(1.75rem, 3.4vw, 2.5rem); }
  .posts { margin-top: 2rem; display: grid; grid-template-columns: repeat(auto-fit, minmax(17.5rem, 1fr)); gap: 1.25rem; }
  .post { display: block; border: 1px solid var(--line); border-radius: 16px; background: var(--panel); padding: 1.5rem; color: var(--ink); text-decoration: none; }
  .post:hover { color: var(--ink); border-color: var(--line-strong); }
  .post .date { font-size: 0.75rem; color: var(--ink-faint); }
  .post .title { margin-top: 0.6rem; font-size: 1.2rem; font-weight: 600; }
  .post .sum { margin-top: 0.5rem; font-size: 0.9rem; color: var(--ink-soft); }
  .archive { margin: 1.5rem 0 0; padding: 0; list-style: none; columns: 2 18rem; column-gap: 2rem; font-size: 0.9rem; }
  .archive li { margin: 0 0 0.45rem; break-inside: avoid; }
  .archive .date { font-size: 0.75rem; color: var(--ink-faint); margin-right: 0.6rem; }
  .closing { display: flex; flex-wrap: wrap; gap: 1.75rem; align-items: center; justify-content: space-between; border: 1px solid var(--line); border-radius: 20px; background: var(--panel); padding: 3rem 2rem; }
  .closing-text { flex: 1 1 26rem; min-width: 0; }
  .closing-text .big { font-size: clamp(1.6rem, 3vw, 2.25rem); font-weight: 700; letter-spacing: -0.03em; line-height: 1.15; }
  .closing-text p { margin: 0.6rem 0 0; font-size: 0.95rem; color: var(--ink-soft); }
  .closing .install-row { margin: 0; flex: 0 1 auto; }
  .closing .install-row .p { color: var(--code-dim); }
  .closing .install-row code { flex: 0 1 auto; padding: 0.75rem 1rem; border: 1px solid var(--line-strong); border-radius: 10px; background: var(--code-bg); color: var(--code-ink); font-size: 0.95rem; }
  footer { padding-top: 4.5rem; padding-bottom: 3.5rem; }
  .foot { border-top: 1px solid var(--line); padding-top: 1.75rem; display: flex; flex-wrap: wrap; gap: 1rem 2rem; align-items: center; font-size: 0.9rem; color: var(--ink-faint); }
  .foot a { color: var(--ink-soft); }
  .foot .wordmark { color: var(--ink); font-weight: 800; }
  .foot .credit { flex: 1 1 14rem; text-align: right; }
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
    <a class="gh" href="https://github.com/JimboSchneider/dirtywork/releases/latest">GitHub<span class="sep"></span><span class="ver mono">v0.16.0 beta</span></a>
  </div>
</nav>

<main id="main">
<header class="wrap hero">
  <div class="hero-main">
    <a class="news" href="one-line-one-report.html"><span class="tag">New</span>One line that says what needs you, and dirtywork batch <span aria-hidden="true">→</span></a>
    <h1><span>Frontier models do the thinking.</span><span class="dirty">Local models do the dirty work.</span></h1>
    <p class="lede">dirtywork hands coding tasks to the free model already running on your machine, in a locked-down Docker sandbox and its own git worktree. Your frontier agent plans and reviews. <strong>Nothing merges without review.</strong></p>
    <div class="install-card">
      <div class="label">Install, then point your agent at it</div>
      <div class="install-row">
        <code><span class="p">$ </span>pipx install dirtywork</code>
        <button class="copy" type="button" data-copy="pipx install dirtywork">Copy</button>
      </div>
      <div class="drivers"><span>Driven by</span><span>Claude Code</span><span>Codex CLI</span><span>Grok Build</span></div>
    </div>
    <div class="actions">
      <a class="btn btn-primary" href="orchestrator-setup.html">Read the setup guide</a>
      <a class="btn btn-quiet" href="https://youtu.be/BZZpc1zOlwk"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M4 2.5v11l9-5.5z"/></svg>Watch the 2-minute intro</a>
    </div>
    <p class="fineprint">MIT licensed · Python 3.11+, standard library only · macOS and Linux (Windows through WSL2) · needs LM&nbsp;Studio, Bionic or Ollama, and Docker for the default sandbox</p>
  </div>
  <div class="hero-side">
    <div class="role frontier">
      <div class="who mono">Frontier · you or your agent</div>
      <div class="what">Plans the task, reviews the diff, commits what survives.</div>
      <div class="cost">Spends judgment.</div>
    </div>
    <div class="handoff mono" aria-hidden="true">↓ dirtywork run &nbsp; ↑ diff + transcript</div>
    <div class="role local">
      <div class="who mono">Local · the worker</div>
      <div class="what">Explores the repo, edits, runs the tests in a sandbox.</div>
      <div class="cost">Spends electricity. $0 a run.</div>
    </div>
  </div>
</header>

<section id="observatory" class="wrap" style="padding-top: 1.5rem" aria-label="Worker Observatory">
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
      <img src="assets/worker-observatory-dark.png" width="2560" height="2948" loading="lazy" decoding="async" alt="Worker Observatory showing how many runs wait for review, an example run with its file changes and timed review controls, and the list of runs.">
    </picture>
  </figure>
  <p class="window-foot">dirtywork 0.16.0 with illustrative sample data · <a href="assets/worker-observatory-dark.png">View full-size image</a> · Already installed? Run <code>pipx upgrade dirtywork</code> first.</p>
  <div class="features">
    <div><h3>Know what needs you</h3><p>One line says how many runs are working and how many wait for your review.</p></div>
    <div><h3>See progress live</h3><p>Activity, verification evidence and file diffs as each worker action finishes.</p></div>
    <div><h3>Time your review</h3><p>Accept or Reject stops the timer and records the outcome and your note.</p></div>
    <div><h3>Choose what to delegate</h3><p>Compare acceptance and review effort by task type, with sample counts in view.</p></div>
  </div>
</section>

<section id="how" class="wrap" aria-labelledby="how-heading">
  <div class="kicker mono">How it works</div>
  <h2 id="how-heading">Three steps. Your agent learns the loop once.</h2>
  <div class="cards">
    <div class="card">
      <div class="num mono">01</div>
      <h3>Install it</h3>
      <pre><code>pipx install dirtywork</code></pre>
      <p>Needs LM&nbsp;Studio, Bionic or Ollama serving a tool-calling model, and Docker for the sandbox (<code>--sandbox none</code> runs on the host).</p>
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
      <pre><code>dirtywork run --repo ~/code/app \
  "Add unit tests for parser.ts"</code></pre>
      <p>You get a diff and a full JSONL transcript. Nothing is committed for you, and <code>dirtywork resume</code> picks up any run.</p>
    </div>
  </div>
</section>

<section id="safety" class="wrap" aria-labelledby="safety-heading">
  <div class="kicker mono">Contained by default</div>
  <h2 id="safety-heading">The worker gets a shell. It doesn't get your machine.</h2>
  <p class="section-lede">Every tool call runs inside a locked-down container over an isolated worktree. Every refusal is written to the transcript, so you see attempted escapes at review time.</p>
  <div class="grid-lines">
    <div><code>--network none</code><p>No network by default.</p></div>
    <div><code>--read-only</code><p>Read-only root filesystem.</p></div>
    <div><code>--cap-drop ALL</code><p>No Linux capabilities, plus memory, CPU and process limits.</p></div>
    <div><code>firewall_denial</code><p>The Worker Action Firewall rules on each call first and logs a reason code.</p></div>
  </div>
  <p class="note"><a href="https://github.com/JimboSchneider/dirtywork/blob/main/docs/security.md">Read the security model</a>, including what <code>--sandbox none</code> gives up.</p>
</section>

<section id="receipts" class="wrap" aria-labelledby="receipts-heading">
  <div class="kicker frontier mono">Receipts, not testimonials</div>
  <h2 id="receipts-heading">Measured on the machine it was built on.</h2>
  <div class="stats">
    <div class="stat"><div class="big">68 s</div><p>Four briefs side by side with <code>dirtywork batch</code>, against 238 s one after another. All four correct.</p></div>
    <div class="stat"><div class="big">6.6 ms</div><p>Dashboard refresh with 780 runs, down from 43.7 ms.</p></div>
    <div class="stat frontier"><div class="big">$0</div><p>Per worker run on your own hardware. Your frontier model only spends tokens on planning and review.</p></div>
  </div>
  <p class="note">From <a href="one-line-one-report.html">One Line, One Report</a> (2026-12-31). Batch trial on a Mac with 12 cores for Docker, 3 CPUs and 6 GB per run.</p>
</section>

<section id="writing" class="wrap" aria-labelledby="writing-heading">
  <div class="row-head"><h2 id="writing-heading">From the build log</h2></div>
  <div class="posts">
    <a class="post" href="one-line-one-report.html"><div class="date mono">2026-12-31</div><div class="title">One Line, One Report</div><div class="sum">A dashboard that says what needs you, and several briefs at once.</div></a>
    <a class="post" href="it-worked-every-time-before.html"><div class="date mono">2026-08-29</div><div class="title">It Worked Every Time Before</div></a>
    <a class="post" href="there-was-nothing-to-format.html"><div class="date mono">2026-08-29</div><div class="title">There Was Nothing to Format</div></a>
  </div>
  <ul class="archive">
    <li><span class="date mono">2026-08-27</span><a href="how-do-i-get-your-setup.html">How Do I Get Your Setup?</a></li>
    <li><span class="date mono">2026-08-26</span><a href="ollama-claude-desktop.html">Ollama Puts a Local Model Behind Claude Desktop</a></li>
    <li><span class="date mono">2026-08-26</span><a href="nothing-changed.html">Nothing Changed</a></li>
    <li><span class="date mono">2026-08-24</span><a href="you-dont-need-a-chainsaw.html">You Don’t Need a Chainsaw for Every Cut</a></li>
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
      <div class="big">Give the dirty work to the model that's already running.</div>
      <p>0.16.0 is a beta. It works on my setup, Bionic serving Qwen3.6 with Claude Code driving (Codex CLI and Grok Build in smaller tests), and it's young everywhere else. Flags and output may shift. <a href="https://github.com/JimboSchneider/dirtywork/issues">Tell me what breaks.</a></p>
    </div>
    <div class="install-row">
      <code><span class="p">$ </span>pipx install dirtywork</code>
      <button class="copy" type="button" data-copy="pipx install dirtywork">Copy</button>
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
    <span class="credit">A <a href="https://dirtsimplesolutions.com">Dirt Simple Solutions</a> project · MIT licensed</span>
  </div>
</footer>

<script>
  // Copy buttons: the page works without this; it only adds the copy.
  for (const button of document.querySelectorAll("button[data-copy]")) {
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
FILE: docs/sitemap.xml
KIND: edit_file
OLD has 1 line, NEW has 1 line.

OLD:
`````text
  <url><loc>https://dirtywork.run/</loc><lastmod>2026-12-30</lastmod></url>
`````

NEW:
`````text
  <url><loc>https://dirtywork.run/</loc><lastmod>2026-12-31</lastmod></url>
`````

When both steps are done, run the check and finish with a one-line summary.
``````

**Run it with:** the invocation in `CLAUDE.md`, `--verify "python3 -m pytest -q -p no:cacheprovider tests/test_site_check.py"`.
