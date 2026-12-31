# dirtywork: what it looks and feels like

`design/DESIGN.md` says how dirtywork is designed. This file says what
dirtywork looks and feels like: the website (dirtywork.run, the pages under
`docs/`) and the dashboard (`dirtywork/dashboard_assets/`).

**Status: step zero.** dirtywork shipped before this file existed. This file
gathers what the specs already decided and what the product shows today. The
owner confirmed the identity on 2026-12-31. No visual direction has been
selected yet, so the sections from "Selected design direction" on are open,
and no significant interface work starts from this file until they are filled
in.

Each statement carries one of these marks:

- **Recorded**: decided earlier and written in a spec, which is named.
- **Observed**: what the product shows today. Nobody decided it as a rule.
- **Confirmed**: proposed while this file was gathered, and approved by the
  owner on 2026-12-31.
- **Open**: not decided.

## Product identity

- **Recorded.** dirtywork hands a coding task to a local model. The model
  works in its own git worktree, in a locked-down Docker sandbox, and leaves a
  diff and a full transcript. A frontier model, or a person, plans the task
  and reviews the result. Nothing merges without review. (README; home page.)
- **Recorded.** The position: keep the frontier model, but only as planner and
  auditor. (`docs/superpowers/specs/2026-08-14-dirtywork-rename-design.md`.)
- **Recorded.** The name ties into Dirt Simple Solutions, and the domain reads
  as an order: dirtywork, run. (Same spec.)
- **Observed.** The line that explains both the product and the name:
  "Frontier models do the thinking. Local models do the dirty work."

## Audience

- **Recorded.** dirtywork is built to be driven by an orchestrating agent such
  as Claude Code, Codex CLI or Grok Build. People watch. (README.)
- **Confirmed.** The person reading the site is a developer who already runs a
  local model and already pays for a frontier agent, on macOS or Linux. They
  doubt claims about AI and want to check them.

## Personality

- **Recorded.** The voice: short sentences that land and stop, at most one dry
  aside per piece, no corporate jargon, no growth-hack tropes.
  (`docs/superpowers/specs/2026-08-14-self-rename-post-and-announcements-design.md`.)
- **Observed.** First person and plain. It reports its own failures with the
  numbers left in: "Every Failure Was the Harness", "It Worked Every Time
  Before", "It works on my setup. Tell me what breaks."
- **Confirmed.** A maintainer who keeps an honest build log: dry, concrete,
  plain-spoken, and never in a hurry to impress.

## Desired emotional response

- **Confirmed.** Calm control. You hand off the grunt work, you stay the one
  who decides, and you can check everything that was done.
- **Recorded.** The public dashboard themes stay calm.
  (`docs/superpowers/specs/2026-12-28-dashboard-colours-and-fixes-design.md`.)

## This should feel like

- **Confirmed.** A record you can check: a job ticket, a run log, a receipt
  with every line on it, a verdict that someone signed.
- **Confirmed.** A tool somebody built for their own bench and then shared.

## This should NOT feel like

- **Recorded.** No testimonials, user counts, star counts or logos of other
  companies. No web fonts and no request to any other site.
  (`docs/superpowers/specs/2026-12-31-home-page-redesign-design.md`.)
- **Confirmed.** Not an AI startup's launch page. Not a hosted service with a
  login. Not magic and not autonomous: the review is the product.
- **Confirmed.** Not a claim that the work is free of cost or risk. Numbers
  appear with their conditions, or they do not appear.

## Visual metaphor(s)

**Open.** The words of the product already point to several pictures, and no
one of them shapes the layout, the type or the shapes today:

- the receipt and the ledger ("Receipts, not testimonials", the scoreboard);
- the run record (the terminal block with a real run under an article's title,
  the stage bar Started / Activity / Verify / Review);
- the two seats (frontier and local, judgment and electricity, the handoff
  between them);
- the workshop (dirty work, grunt work, the chainsaw and the string);
- the control room ("Mission control.", "Worker Observatory").

Choosing among them is part of choosing the direction.

## Selected design direction

**D, "The house style, carried through".** The owner selected it on
2026-12-31 from the four directions under "Directions explored".

- The home page that went live on 2026-12-31 is the house style, and it stays.
- The articles move into it: the same header, typeface, colours, cards and
  footer, with the text in a narrow column and the evidence at the full width
  where it needs it.
- A run is shown as a run record: a card that says what it is and where it
  comes from, the lines of the run, and what the reviewer decided.

Why: it removes the largest fault the review found, that the home page and an
article do not look like one product, and it does so without a new look. The
owner preferred it to the three bolder directions. It is the least distinctive
of the four, and that is accepted.

Two lines under "Project-specific anti-patterns" were confirmed before the
selection and did not fit D as it was shown: D keeps green as the colour of
links, buttons and small labels, and it keeps the small labels that repeat the
menu. The owner had both lines reworded to fit D on the same day.

## What exists today

All **Observed** unless a source is named. This is a description, not a rule.

- **Three design languages.** The home page (system sans, 75rem grid,
  green-black ground with a weave, dark first), the 13 article pages (Avenir
  Next headings over Charter text, one narrow column, light first, no site
  header) and the dashboard (blue-slate ground, cyan accent in its default
  theme, dense instrument layout). With the names removed, a reader would not
  place the home page and an article in the same product.
- **Typography.** No font is loaded anywhere (**Recorded**, home page spec), so
  each page shows what the reader's machine has. The home page names Inter
  first; the articles name Avenir Next and Charter, which mostly exist on
  Apple systems only. Monospace carries labels, dates, commands and figures.
- **Colour.** **Recorded:** amber is the frontier side, green is the local
  side (home page spec). Today the rule has exceptions: amber also heads the
  receipts section and the "$0" figure, article labels are green whatever the
  role, and in the dashboard amber means "Needs review". The same role has
  different values on the home page and in the articles.
- **Geometry.** Rounded rectangles and pills on the home page (radii of 10,
  12, 14, 16, 18 and 20px and full pills), thin rules in the articles, 1px
  hairlines everywhere. The square cuts and the underscore of the `dw_` mark
  appear nowhere else.
- **Composition.** Every section of the home page sits in the same centred
  75rem rectangle with the same gap above it. Every article sits in one 44rem
  or 46rem column, and nothing leaves it.
- **Imagery.** A real capture of the dashboard with sample data on the home
  page; real run records as terminal blocks on three articles; two diagrams
  whose text is too small to read on a phone.
- **Iconography.** No icon library. The `dw_` mark, text arrows, a play
  triangle.
- **Motion.** Almost none on the site. The dashboard's public themes are
  quiet, and motion there respects the reduced-motion setting.

## Characteristic visual motifs

What is already dirtywork's own, and should survive any direction
(**Confirmed** as a list to keep):

- the `dw_` mark with its cursor (**Recorded**,
  `docs/superpowers/specs/2026-12-29-dirtywork-mark-design.md`), and the
  wordmark "dirtywork." with a coloured full stop;
- the frontier and local pair, with "Spends judgment." and "Spends
  electricity.", and the handoff between them: `dirtywork run` down, diff and
  transcript up;
- a run record shown as it was, failures included;
- real flags as headings: `--network none`, `--read-only`, `--cap-drop ALL`;
- the stage bar that ends in an unfilled Review, and a verdict stated apart
  from "worker finished";
- numbers with their machine, their comparison and their source next to them;
- the ruled, dated list of posts, and a label that says what kind of page it
  is (release, postmortem, guide) with its date;
- the closing note on a post that says what the model did and what the owner
  did.

## Design tokens

**Open** until a direction is selected. The values in use today are in
`docs/index.html`, in the article pages and in
`dirtywork/dashboard_assets/style.css`. They disagree with each other in
places, and settling them is part of the design system that follows the
selection.

## Project-specific anti-patterns

**Recorded** (they bind already):

- no testimonials, user counts, star counts or logos of other companies;
- no web fonts from another site, no analytics, no request to any other site;
- no status shown by colour alone in the dashboard; text contrast of at least
  4.5:1; touch targets of at least 44px on the home page;
- nothing public says what the dashboard's hidden theme is or how to open it.

**Confirmed** (from the review of 2026-12-31 against `design/DESIGN.md`):

- no number without its source and conditions on the same screen;
- no card that only repeats a list;
- no small uppercase label that only repeats the heading under it. A label
  that repeats the word the reader pressed in the menu is allowed: it says
  that the reader has arrived (reworded with the selection of D);
- no shape that looks like a control and is not one;
- amber means the frontier side and nothing else. Green means the local side,
  and it is also the site's one accent: links, the main button, small labels
  and step numbers (reworded with the selection of D).

## Mark and brand usage

**Open.** Not written anywhere yet: clear space and smallest size of the
mark, its colours on a light ground, how the mark and the wordmark stand
together, and how dirtywork relates to the Dirt Simple Solutions identity.

## Directions explored

Four directions were built on 2026-12-31 as small coded mockups of the home
page and of one article ("Every Failure Was the Harness"), with the words and
figures of the live site. Each was rendered at 1440 and 390 pixels in dark and
in light, read by an independent critic and revised once. **The owner selected
D**; see "Selected design direction".

A, B and C are the three radically different directions that `DESIGN.md` asks
for. At a first look the owner found them a stretch, so D was added for
comparison: the home page approved that day, kept, with the articles brought
into it.

In A, B and C, amber means the frontier side and green the local side and
nothing else. In D amber is the frontier side only, and green is the local side
and also the colour of links, buttons and small labels, as on the live home
page. In all four, no font is loaded and no other site is asked for anything,
and the home page and the article are plainly one site, which the live site is
not.

### A. The record

- **Concept:** the site is dirtywork's own paper trail. Every page is a
  document of record, and a run is a ruled form from task to verdict.
- **Typography:** monospace for what was recorded and for the structure
  (titles, labels, commands, figures, statuses); a serif (Charter and its
  fallbacks) for what is there to read. No uppercase labels.
- **Layout:** one ruled sheet with a margin column for dates, sources and
  machines, and a vertical rule. The title, the dashboard picture and the
  frame around the sandbox leave the grid on purpose.
- **Colour:** ink on paper in both schemes. Failure has no colour: the status
  is printed in reverse and the word says what happened.
- **Imagery:** the real dashboard picture with notes in the margin, and bars
  drawn to scale. No illustration, no icons.
- **Motion:** none.
- **Distinct:** the margin rule changes colour when the work changes hands;
  it closes into a frame once, around the sandbox; a final result is large and
  double-ruled like a ledger total, and one that somebody signed ends in the
  cursor of the mark.
- **Risks:** dense and dry, a form to read where a visitor may want a pitch;
  in dark the large monospace can read as a terminal theme; it depends on the
  reader's own monospace font; the article's text runs in two halves; a run's
  shorthand stands in the first screen; every new post needs margin notes.

### B. Two seats

- **Concept:** the page is the division of labour. Two grounds meet at a hard
  vertical edge, the frontier seat on the left and the local seat on the right.
- **Typography:** one face per seat and no sans-serif: an old-style serif for
  judgment, monospace for execution.
- **Layout:** full-width rows of two cells. Each section sets where the edge
  stands, giving room to whoever carries the work. Solid bars cross it when a
  task goes out and when evidence comes back.
- **Colour:** strictly by seat, on two coloured grounds. No status colour.
- **Imagery:** the real dashboard picture, square, running off the right edge.
  Bars drawn to scale.
- **Motion:** one. A bar slides its last stretch across the edge as it comes
  into view, and stays still when the reader asks for reduced motion.
- **Distinct:** the stepped edge, two voices in two typefaces, and bars that
  show who handed what to whom. It would still work in one colour.
- **Risks:** loud, where "calm control" is the feeling asked for; half a row is
  blank when one seat has nothing to say; every section has to be sorted into
  two seats; 13 pixel monospace is small; the saturated amber may tire in a
  long read; on a phone the edge survives only in part.

### C. The shop log

- **Concept:** the site is a log book with a printed front page. A post is a
  dated entry, a run is a job sheet, a verdict is a stamp.
- **Typography:** a heavy condensed grotesque for headings, dates, figures and
  the menu; Charter for reading; monospace only for what is typed or logged.
- **Layout:** a printed sheet divided differently in each section. Rule weight
  has a meaning: 8 pixels starts a story, 3 a day or section, 1 an item.
- **Colour:** grey-green paper and near-black ink, light first, with a dark
  version. Red marks only a run that was aborted.
- **Imagery:** the real dashboard picture printed like a plate, and rules as
  long as their numbers.
- **Motion:** none.
- **Distinct:** the banner headline, the weighted rules, one date form on both
  pages, the newest entry leading the front page, and one stamp per page.
- **Risks:** the loudest of the three, nearer to blunt than to calm; without a
  condensed face on the reader's machine, as on many Linux systems, the page
  is much plainer; the stamp and the workshop picture can turn into costume;
  a front page led by its newest entry looks stale when nothing is posted.

### D. The house style, carried through

- **Concept:** the home page that is live today is the house style. It stays,
  and the articles move into it. One modest new form, the run record, gives
  "receipt" and "verdict" something to look at: a card with a bar that says
  what it is and where it comes from, the lines of the run, and a last line
  with what the reviewer decided.
- **Typography:** the home page's sans-serif for headings and for reading, on
  both pages. Monospace only for what was typed or recorded, and for the small
  labels, dates and step numbers, as today. The articles give up their serif.
- **Layout:** the home page's grid and spacing. An article has the same header
  and footer, its text in a centred column of about 80 characters, and its
  evidence may use the full width, so a wide table needs no sideways scrolling.
- **Colour:** the home page's tokens, dark first with a true light version,
  and one more tone for long reading. The article's text stands on a flat
  ground, without the home page's weave.
- **Imagery:** the real dashboard picture, cropped to one run and its review,
  so that the review buttons and the diff are in view.
- **Motion:** none added.
- **Distinct:** little, on purpose. With the name removed it could be taken
  for another well-made developer tool.
- **Risks:** the least distinctive of the four; the home page gets about 500
  pixels longer on a desktop and about 700 on a phone; readers who liked the
  articles' serif will miss it; green keeps two jobs; several patterns that
  `DESIGN.md` calls suspect by default stay, each with its reason in the
  designer's notes.

What no direction solved: the dashboard picture keeps its own rounded, blue
look, so the site and the dashboard still read as two products. Whether the
dashboard follows the selected direction is a later decision of the owner's.

## Earlier design documents

These specs hold the decisions this file was gathered from. Where one of them
disagrees with this file, this file is the one to follow, and the spec gets a
note that says so.

- `docs/superpowers/specs/2026-12-31-home-page-redesign-design.md`
- `docs/superpowers/specs/2026-12-29-dirtywork-mark-design.md`
- `docs/superpowers/specs/2026-12-28-dashboard-colours-and-fixes-design.md`
- `docs/superpowers/specs/2026-12-28-dashboard-review-flow-design.md`
- `docs/superpowers/specs/2026-10-18-dashboard-design.md`
- `docs/superpowers/specs/2026-08-14-self-rename-post-and-announcements-design.md`
  (stale: it says the home page uses the same design tokens as the blog
  pages, which has not been true since 2026-12-31)
- `docs/superpowers/specs/2026-08-14-dirtywork-rename-design.md`
