# dirtywork: what it looks and feels like

`design/DESIGN.md` says how dirtywork is designed. This file says what
dirtywork looks and feels like: the website (dirtywork.run, the pages under
`docs/`) and the dashboard (`dirtywork/dashboard_assets/`).

**Status: a direction is selected.** dirtywork shipped before this file
existed. This file gathers what the specs already decided and what the product
shows today. The owner confirmed the identity on 2026-12-31 and selected
direction D on the same day. The website was built in direction D and has been
live in it since 2026-12-31. Its grammar and its tokens are below, and they hold
for the website. The dashboard keeps its own look until the owner decides
otherwise. Three points under "Mark and brand usage" are still open; the build
of D uses the mark as the home page did before it and changes nothing about
it.

Each statement carries one of these marks:

- **Recorded**: decided earlier and written in a spec, which is named.
- **Observed**: what the product shows today. Nobody decided it as a rule.
- **Confirmed**: proposed while this file was gathered, and approved by the
  owner on 2026-12-31.
- **Selected**: part of direction D, which the owner selected on 2026-12-31
  from a mockup of the home page and of one article.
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

**Selected: the receipt and the run record.** Direction D shows a run as a
run record and a number as a receipt: what it is, where it comes from, and what
the reviewer decided. The words of the product point to more pictures than
these two:

- the receipt and the ledger ("Receipts, not testimonials", the scoreboard):
  the form of every figure and every table;
- the run record (the card with a real run on the home page and under the
  title of a post, the stage bar Started / Activity / Verify / Review): the
  form of a run. Two posts still show the log alone under their title;
- the two seats (frontier and local, judgment and electricity, the handoff
  between them): they stay as the pair of role cards and as the two colours;
- the workshop (dirty work, grunt work, the chainsaw and the string) and the
  control room ("Mission control.", "Worker Observatory"): they stay in the
  words and shape nothing.

## Selected design direction

**D, "The house style, carried through".** The owner selected it on
2026-12-31 from the four directions under "Directions explored".

- The home page that went live on 2026-12-31 is the house style, and it stays.
- The articles move into it: the same header, typeface, colours, cards and
  footer, with the text in a narrow column and the evidence at the full width
  where it needs it.
- A run is shown as a run record: a card that says what it is and where it
  comes from, the lines of the run, and what the reviewer decided.

The website is built this way and has been live since 2026-12-31. What was
built, what was checked and what is known and left is in
`docs/superpowers/specs/2026-12-31-site-house-style-design.md`.

Why: it removes the largest fault the review found, that the home page and an
article did not look like one product, and it does so without a new look. The
owner preferred it to the three bolder directions. It is the least distinctive
of the four, and that is accepted.

Two lines under "Project-specific anti-patterns" were confirmed before the
selection and did not fit D as it was shown: D keeps green as the colour of
links, buttons and small labels, and it keeps the small labels that repeat the
menu. The owner had both lines reworded to fit D on the same day.

## Visual grammar

The rules of direction D, for the website. Each is **Selected** unless it
carries another mark. A line marked **Open** names a form that the mockup did
not show: it is built as the line says, and it stays open until the owner has
seen it on the pages.

### Typography

- One sans face for headings and for reading: Inter where the reader's machine
  has it, otherwise the system's own sans. No font is loaded (**Recorded**,
  home page spec). No serif.
- Monospace only for what was typed or recorded (commands, logs, flags, file
  names, the recorded cells of a table, the release number) and for small
  labels, dates, the numbers of sections and steps, and the numbers and labels
  of a chart.
- Italics are no style of their own. An emphasised word stays italic.
- Uppercase only in the small label and the label of a role card.

| Text | Size | Weight | Line height | Tracking |
|---|---|---|---|---|
| headline of the home page | clamp(2.6rem, 6.4vw, 4.5rem); under 32rem clamp(2.2rem, 10.7vw, 2.6rem) | 700 | 1.02 | -0.035em |
| section heading of the home page | clamp(2rem, 4vw, 3rem); in the closing card clamp(1.6rem, 3vw, 2.25rem) at 1.15 | 700 | 1.1 | -0.03em |
| title of an article | clamp(2.2rem, 6vw, 3.1rem) | 700 | 1.05 | -0.035em |
| standfirst | 1.15rem, soft ink | 400 | 1.55 | 0 |
| section heading of an article | clamp(1.4rem, 3vw, 1.6rem) | 700 | 1.2 | -0.025em |
| heading inside a section of an article (**Open**) | 1.25rem | 600 | 1.3 | -0.02em |
| heading of a card on the home page | 1.25rem in a step card, 1.2rem for a post, 1rem in a note under the dashboard window | 600 | inherited | 0 |
| reading text and lists | 1.125rem, reading ink | 400 | 1.7 | 0 |
| quote (**Open**) | 1.25rem, full ink | 400 | 1.5 | 0 |
| second texts, closing note | 0.95rem; 0.9rem inside a step, safety or post card, for the cost line of a role card, and in the card at an article's end | 400 | 1.5 to 1.6 | 0 |
| tables | 0.9rem; recorded cells 0.85rem mono, 0.8rem below 48rem; column headings 0.82rem, faint | 400; first cell 600; headings 500 | 1.6 | 0 |
| captions | 0.88rem, faint ink; 0.82rem for the line under the dashboard window and the fine print of the home page | 400 | 1.6 | 0 |
| logs, commands, listings in an article | 0.8rem mono | 400 | 1.65 | 0 |
| commands on the home page | mono: 0.85rem in a step card, 1.05rem in the install card (1rem under 32rem), 0.95rem in the closing card, 0.82rem in the bar of the dashboard window | 400 | inherited | 0 |
| small label | 0.75rem mono, uppercase, green | 400 | 1.6 | 0.14em (0.1em above an article's title under 32rem) |
| label of a role card | 0.75rem mono, uppercase, in the colour of the role, faint for a person | 400 | 1.6 | 0.12em |
| figure | 3.5rem on the home page, clamp(1.7rem, 4vw, 2.25rem) in an article (1.4rem under 22.5rem) | 700 | 1 | -0.04em |

Forms that are not in this table, such as the ledes of the home page and the
lines of a run record, are in the stylesheet and in the home page's style
block.

### Colour

- Dark first, with a true light version. The tokens are under "Design tokens".
- Amber means the frontier side and nothing else; only the `dw_` mark has an
  amber of its own (`--mark`). In a run record the verdict,
  or the review, is the frontier side's part, so that line stands on the amber
  tint.
- Green means the local side, and it is the site's one accent: links, the main
  button, small labels and step numbers (**Confirmed**, under "Project-specific
  anti-patterns"). It is also in eight small places: the rule over a figure,
  the flags in the safety grid, the release number in the header, the full
  stop of the wordmark, the focus ring, the "New" tag of the home page, the
  number of an article's section, and on an article the line under the current
  menu word (**Observed**). Nothing else gets green.
- What belongs to neither side is neutral: a quote and the bars of a chart
  (**Open**). A person has no colour; a role has one, also where a person
  fills it, as on the home page's frontier card.
- Red-pink marks only the line of a log where a run failed.
- Colour never says something that the words do not say.
- Text has a contrast of at least 4.5:1 against its ground, in dark and in
  light (**Recorded**).
- A log, a listing and a command box stand on a dark ground in both schemes.
  Two commands of the home page stand on the panel instead: the one in the
  install card and the one in the bar of the dashboard window. On paper typed
  text is dark ink on white.

### Geometry

- A card has a 1px line, a 16px radius, the panel ground and no shadow. A role
  card stands on the tint of its role. A card is one thing with an end: a run,
  a role, a chart, a post. Text is never put on a card to decorate it.
- Radii: 16px for a card, a table, an article's code box and a diagram; 18px
  for the dashboard window; 20px for the closing card and the news link of the
  home page; 14 and 12px for the install card and a button; 10px for the copy
  button and the code boxes of the home page; 3px on top of a chart's bars and
  6px for the focus ring on a plain link. A full pill only for the GitHub
  button and the "New" tag.
- Lines are 1px. Four are 2px: the green rule over a figure, the green line
  under the current menu word, the neutral rule beside a quote (**Open**), and
  the focus ring.
- No shadows.

### Composition

- A grid of 75rem with 1.5rem at each side, so 72rem inside, centred.
- An article's text stands in a column of 40rem in the middle of that grid.
  Evidence that needs more room gets it. A diagram takes the whole grid. From
  64rem a row of figures and more than two role cards take the whole grid;
  below that they stand two by two in the column. From 48rem a table with five
  or more columns takes the whole grid, and a table with three or four columns
  takes what its words need. A command or a listing outside a run record with
  a line of more than 76 characters, which is about what the column holds,
  gets 48rem. A table with two columns and one run stay in the column.
- The home page has the weave on its ground. An article has the same ground,
  flat.
- One small label above an article's title says what kind of post it is and
  when. A section of an article has no label, only a hairline and, where the
  post numbers its sections, the number. A section of the home page has a
  small label above its heading and no hairline.
- A figure is large, sans, under a 2px green rule, with what it counts right
  below. A figure is never amber, because none of them is the frontier's.
- A run record is the one form for a run, at most 40rem wide, always in this
  order: a bar that says what it is and whose receipt, the log if the source
  printed one, one line per entry (task, worker, checks, main branch), and the
  verdict or the review last, on the amber tint. What the source does not give
  is left out. A log alone stands in the same frame, without a bar and
  entries, and from 48rem with only 0.75rem at its sides, so that a line of 79
  characters stays whole (**Open**: two posts have it so).
- On a phone a table row becomes a few short lines. A number stands with the
  word of its column, and in a table whose rows become lines every value does
  (**Open** for the tables the mockup did not have). In an article a log and a
  command wrap, and what wraps goes on set in by 2 characters, so that it is
  not read as the next command. An article's figures stand two by two, the
  home page's one under the other; cards stand under each other. Only a
  diagram, inside its frame, and the menu row of the header scroll sideways.
  Under 40rem an article puts the current menu word first, because up to
  about 35rem that row is longer than the screen. While the keyboard is in the
  row, and on a wider screen, the row keeps its written order on every page.
- In an article a command box stands 1.5rem from the line that leads to it
  and 1.5rem from the paragraph after it. A heading after it keeps its own
  space.
- What stays in one piece (**Open**): a flag, a date, a range (20-40), a
  number with the sign of its unit (6 GB, 240 ms) and a command of up to 25
  characters. A number with a word (20 minutes) may break in running text, as
  in any text; in a record, a table or a figure a mark in the page (the class
  `nb`) keeps it together. Two places do not have that mark yet: "780 made-up
  runs" on the home page and "2 tests failing" in the scoreboard of "Every
  Failure Was the Harness". A longer command in the text is whole from 48rem
  up; in a box a line of up to 90 characters is whole from 49.5rem. On a phone
  a command breaks at a space or behind a slash, not inside a word with a
  hyphen. A comment behind a command is dimmer than the command; on a phone it
  stands under it, set in by 4 characters.
- With text set so large that a phone holds fewer than 20rem, most of this
  may break, so that a page scrolls sideways as little as possible.
- On paper a table stays a table, a card of an article and a step or post
  card of the home page are not cut in two, and a heading stays with its text
  (**Open**).
- Breakpoints: 20, 22.5, 30, 32, 40, 48, 60, 62, 64 and 75rem, and 760px for
  the diagrams.

### Imagery and iconography

- The real dashboard capture with sample data, cropped to what the words
  beside it talk about; real run logs; plain diagrams, up to the width of the
  grid.
- The two diagrams on the site are older pictures. They have their own
  colours and a light ground in both schemes, and one of them has thicker
  lines and a soft shadow. They do not follow this grammar yet (**Open**).
- No illustration, no photograph, no icon library, no logo of another company
  (**Recorded**).
- The `dw_` mark is drawn from the icon file, never copied into a page.

### Motion

None, but for the smooth jump within a page, and that is off for a reader who
asks for reduced motion.

## What exists today

All **Observed** unless a source is named. This is a description, not a rule.
It describes the product since the website went live in direction D on
2026-12-31. The rules the website follows are under "Visual grammar"; this
section says what a reader meets.

- **Two design languages.** The website (system sans, 75rem grid, green-black
  ground, dark first with a light version) and the dashboard (blue-slate
  ground, cyan accent in its default theme, dense instrument layout). The home
  page and the 13 article pages have the same header and footer and take their
  look from one stylesheet, `docs/assets/site.css`; the home page keeps the
  rules that only it uses in its own style block. The home page's ground has a
  weave, an article's is flat. With the names removed, a reader would place
  the home page and an article in the same product, and would still not place
  the dashboard with them.
- **Typography.** No font is loaded on the website (**Recorded**, home page
  spec), so each page shows what the reader's machine has. Every page of the
  website names Inter first and then the system's sans, for headings and for
  reading. Monospace carries commands, logs, the recorded cells of tables, the
  release number, small labels, the dates of posts, the numbers of sections
  and steps, and the numbers and labels of the chart. The articles have no
  serif any more.
- **Colour.** **Recorded:** amber is the frontier side, green is the local
  side (home page spec). In the pages themselves amber now stands only for the
  frontier side, and for the `dw_` mark, which has an amber of its own. Green
  is the local side and also the site's one accent, so it keeps two jobs. The
  home page and the articles have the same values. The pictures keep their own
  colours: in the dashboard capture amber is "Needs review". In the dashboard
  amber means that something wants a look, for example "Needs review", "In
  review", and a run that stopped at a limit, was interrupted or changed
  nothing.
- **Geometry.** Rounded rectangles on the website: 16px on the articles (3px
  on top of a chart's bars), and 10, 12, 14, 16, 18 and 20px on the home page.
  One post has only text and a quote, and no such box. Full pills for the
  GitHub button and the "New" tag; the news link of the home page looks like
  one while its text stands on one line. Hairlines of 1px, and a few lines of
  2px. No shadows, but for a soft one inside one of the two diagrams. The
  square cuts and the underscore of the `dw_` mark appear nowhere else.
- **Composition.** Every section of the home page sits in the same centred
  75rem rectangle. An article's text stands in a 40rem column in the middle of
  that rectangle. On a wide screen some evidence reaches beyond the column: a
  command box with a long line to 48rem, and a wide table, a row of figures, a
  row of more than two role cards and a diagram up to 72rem, which is the
  rectangle without its side margins. On a phone nothing reaches beyond the
  column.
- **Imagery.** A real capture of the dashboard with sample data on the home
  page, cropped to one run and its review, with the list of runs beside it on
  a wide screen; a run record on the home page and on one post, and a log
  alone under the title of two posts; two older diagrams, which keep their own
  colours and typeface and a light ground in both schemes, and on a phone
  scroll sideways inside their frame.
- **Iconography.** No icon library. On the website: the `dw_` mark, text
  arrows, one check mark in a chart, a play triangle, and three grey dots in
  the bar of the dashboard window.
- **Motion.** Almost none on the site: a link inside a page scrolls smoothly;
  with the reduced-motion setting it jumps there at once. The dashboard's
  public themes are quiet, and motion there respects the reduced-motion
  setting.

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

**Selected**, for the website: the tokens of the home page, one more tone for
long reading (`--ink-read`), the colour of a failed line from the articles
(`--code-fail`), and names for the two font stacks (`--sans`, `--mono`). They
are written once, in the site's stylesheet, and every page uses them by name.
A page states no colour of its own, but for the weave on the ground of the
home page, which is written out in that page. On paper typed text has its own
four values, in the stylesheet's rules for print: `#FFFFFF`, `#1B221D`,
`#5C665F`, and `#9B2C2C` for a failed line. Where this table and the
stylesheet disagree, one of them is wrong, and the same pull request corrects
it. The dashboard has its own tokens in
`dirtywork/dashboard_assets/style.css`; they are not part of this table.

| Token | Dark | Light | What it is for |
|---|---|---|---|
| `--bg` | `#0A0D0A` | `#F7F8F6` | the ground of the page |
| `--panel` | `#0F140F` | `#FFFFFF` | the ground of a card |
| `--panel-2` | `#141A14` | `#EEF1ED` | a second ground: a total row, the copy button, the GitHub button under the pointer |
| `--line` | `#232B23` | `#D9DFDA` | hairlines and the edges of cards |
| `--line-strong` | `#2A332A` | `#C9D1CB` | edges of controls, a card under the pointer, the rule beside a quote |
| `--ink` | `#E8EEE8` | `#1B221D` | headings, strong words, commands, entries |
| `--ink-read` | `#CBD4CC` | `#2F3932` | the running text of an article |
| `--ink-soft` | `#A9B4AA` | `#4A544D` | ledes, second texts, the menu |
| `--ink-faint` | `#8A968B` | `#5C665F` | captions, dates, column headings, the bars of a chart |
| `--local` | `#4EC58C` | `#0E7A4E` | the local side, and the accent |
| `--local-hover` | `#7FDDAE` | `#0A5C3A` | a link or the main button under the pointer |
| `--on-local` | `#06120B` | `#FFFFFF` | text on `--local` |
| `--local-tint` | `#0E1912` | `#E2F0E8` | the ground of a card of the local side |
| `--local-edge` | `#1E3A2A` | `#B9DCC8` | its edge |
| `--pill-bg` | `#17301F` | `#E2F0E8` | the ground of a "new" mark |
| `--pill-ink` | `#7FDDAE` | `#0A5C3A` | its text |
| `--frontier` | `#E0A962` | `#8F5A16` | the frontier side, and nothing else |
| `--frontier-tint` | `#15120C` | `#F4EBDD` | the ground of what is the frontier side's: its card, and the verdict or the review in a run record |
| `--frontier-edge` | `#3A2E1C` | `#E2CCA8` | its edge |
| `--mark` | `#E8A33D` | `#B8741C` | the `dw_` mark only |
| `--nav-bg` | `rgba(10, 13, 10, 0.86)` | `rgba(247, 248, 246, 0.9)` | the header over moving text |
| `--code-bg` | `#070A07` | `#10150F` | the ground of typed or printed text, dark in both schemes |
| `--code-ink` | `#CFDCCF` | `#D6E2D6` | its text |
| `--code-dim` | `#7A877B` | `#7C8A7D` | command lines and comments in a log |
| `--code-fail` | `#E08A8A` | `#E08A8A` | the line where a run failed |
| `--sans` | Inter, then the system's sans | the same | headings and reading |
| `--mono` | the system's monospace | the same | what was typed or recorded; small labels, dates, numbers of sections |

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

What the pages show (**Observed**). Direction D keeps it, and makes the
wordmark in the footer a link home:

- In the header the mark stands in front of the wordmark, 2.2rem wide, with
  0.55rem between them. The `d` and the cursor have the mark's own amber
  (`--mark`), the `w` has the colour of the text, in dark and in light.
- The wordmark is "dirtywork." in a heavy weight (800), with a green full
  stop. In the footer it stands alone, without the mark.
- The icon file has its own dark ground with rounded corners. It is the icon
  of the browser tab.

**Open**, and the owner's to decide: the clear space around the mark, its
smallest size, and how dirtywork relates to the Dirt Simple Solutions
identity.

## Directions explored

Four directions were built on 2026-12-31 as small coded mockups of the home
page and of one article ("Every Failure Was the Harness"), with the words and
figures of the site as it was live then. Each was rendered at 1440 and 390
pixels in dark and in light, read by an independent critic and revised once.
**The owner selected D**; see "Selected design direction".

A, B and C are the three radically different directions that `DESIGN.md` asks
for. At a first look the owner found them a stretch, so D was added for
comparison: the home page approved that day, kept, with the articles brought
into it.

In A, B and C, amber means the frontier side and green the local side and
nothing else. In D amber is the frontier side only, and green is the local side
and also the colour of links, buttons and small labels, as on the home page.
In all four, no font is loaded and no other site is asked for anything, and
the home page and the article are plainly one site, which the site that was
live before the build of D was not.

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

- **Concept:** the home page that went live on 2026-12-31 is the house style.
  It stays, and the articles move into it. One modest new form, the run
  record, gives "receipt" and "verdict" something to look at: a card with a
  bar that says what it is and where it comes from, the lines of the run, and
  a last line with what the reviewer decided.
- **Typography:** the home page's sans-serif for headings and for reading, on
  both pages. Monospace only for what was typed or recorded, and for the small
  labels, dates and step numbers, as before. The articles give up their serif.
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
  `DESIGN.md` calls suspect by default stay.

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
  (it says the home page uses the same design tokens as the blog pages; that
  was untrue for some hours of 2026-12-31 and holds again now that direction
  D is live, through `docs/assets/site.css`)
- `docs/superpowers/specs/2026-08-14-dirtywork-rename-design.md`
