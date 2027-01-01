# AI-Assisted Visual Design Guidelines

> This document defines the process and standards for visual design in
> dirtywork: the website (dirtywork.run, the pages under `docs/`) and the
> dashboard (`dirtywork/dashboard_assets/`). It exists specifically to prevent
> AI-generated interfaces from converging on generic contemporary design
> patterns.
>
> **Do not begin implementing significant UI until dirtywork's own
> `BRAND.md` (`design/BRAND.md`) has been established.**
>
> dirtywork's design documents live in `design/` and not under `docs/`,
> because in this repository `docs/` is the public website. dirtywork shipped
> before this process existed. That is the trigger to create its `BRAND.md`,
> even mid-project, and not an exemption from having one.
>
> This is a general guideline, adapted for dirtywork. A paragraph that begins
> "In dirtywork" was added for this repository.

---

# 1. Philosophy

AI is an implementation tool and design collaborator, not the final art
director.

A prompt such as:

> "Build a modern, professional website for this product."

is insufficient design direction.

When design decisions are unspecified, AI tends to select statistically common
patterns from contemporary websites. The result may be polished and usable,
but visually interchangeable with thousands of other sites.

Our goal is not merely to produce attractive interfaces.

Our goal is to produce interfaces that are:

- appropriate to the product
- recognizable as belonging to the brand
- internally consistent
- memorable
- usable and accessible
- intentionally designed rather than assembled from common patterns

A successful design should retain some recognizable identity even if the logo
and product name are removed.

---

# 2. Design Process

For new products or substantial redesigns, use this process:

**Identity → Metaphor → Visual Directions → Selection → Visual Grammar →
Anti-Patterns → Design System → Implementation → Critique → Iteration**

Do not skip directly from product requirements to implementation.

---

# 3. Understand the Identity

Before proposing visual designs, understand the product.

Determine:

- Who is it for?
- What does it do?
- Why does it exist?
- What differentiates it?
- What emotional response should it create?
- What should it explicitly NOT feel like?
- What existing visual associations naturally belong to its domain?
- What personality should the product have?

Document these decisions in `BRAND.md`.

Do not begin by choosing colors.

## Redesigning an Existing, Undocumented Product

A common real-world case: the product already ships, already has a visual
identity (intentional or accidental), and has no `BRAND.md` — possibly
because it predates this process, or because a redesign brief was written
as a standalone document outside it (a plans file, a ticket, a design-review
doc).

In dirtywork this was the case until 2026-12-31: the home page, the article
pages and the dashboard were designed in specs and plans under
`docs/superpowers/`. Their decisions are now gathered in `BRAND.md`, and the
website is built from it.

When this happens:

- Treat any existing redesign brief, prior design-system doc, or informal
  notes as raw input, not as the system of record. Fold their decisions into
  `BRAND.md` as step zero of the redesign, rather than leaving them as a
  separate file that `BRAND.md` doesn't reference and can drift from.
- Check for an existing design-direction document under the product's own
  `docs/` (it may not be named `BRAND.md` or `DESIGN.md`; in dirtywork look
  in `docs/superpowers/specs/` and `docs/superpowers/plans/`). If one exists and
  contradicts the direction actually being implemented, do not leave it in
  place unmodified — a stale design doc will mislead the next agent or human
  back toward the old direction. Either update it to match, or add a clear
  superseded-by notice pointing at the new `BRAND.md`.
- Do not begin substantial implementation until this backfilled `BRAND.md`
  exists, even though the product itself is not new.

---

# 4. Find a Visual Metaphor

Every product should have one or more visual concepts from which its design
language can naturally emerge.

The metaphor should come from the product's domain, personality, history,
audience, or purpose.

Examples:

- a tool that records work → log books, receipts, ledgers, stamped forms
- developer brand → source code, terminals, syntax, technical diagrams
- fantasy product → artifacts, maps, inscriptions, equipment interfaces
- financial product → ledgers, tickers, reports, analytical instruments

These are sources of visual language, not instructions to create a themed
novelty interface.

For example, dirtywork takes its look from a receipt and a run record. It should
not render a paper receipt with torn edges and the type of a till printer.

Instead, it borrows:

- one line per entry
- a fixed order of the entries
- monospace for what was typed or recorded
- a verdict at the end, set apart
- hairlines between the entries, not a box around each
- a bar that says what the record is and where it comes from

The metaphor should influence the design without overwhelming usability.

Document the selected metaphor(s) in `BRAND.md`.

---

# 5. Explore Before Implementing

Before implementing a major interface, generate multiple visual directions.

Do not produce three minor variations of the same design.

Directions should differ substantially in:

- typography
- composition
- grid
- information density
- geometry
- imagery
- navigation
- section rhythm
- motion
- visual metaphor

A useful exploration prompt is:

> Develop three radically different visual directions for this product.
>
> Do not design or implement the website yet.
>
> Each direction must derive from the product's identity and differ
> substantially in typography, grid, density, geometry, imagery, navigation,
> composition, motion, and visual metaphor.
>
> Explain what makes each direction recognizable and what prevents it from
> looking like a generic contemporary website.

More than three directions may be explored when useful.

Image generation may be used to produce visual concept boards or full-page
compositions before implementation. Where the tooling supports it, prefer
small interactive coded mockups (for example, standalone HTML pages such as
Claude Artifacts) over static images — a coded mockup can be checked at real
type sizes, at phone width, and with real motion, which a static image
cannot show. These mockups are throwaway exploration artifacts: capture what
each direction actually was (concept, typography, composition, geometry,
motion, distinctiveness, risks) in `BRAND.md` under "Directions explored"
once a direction is chosen, rather than leaving the decision record only in
the mockup files themselves.

The purpose is **divergent exploration**, not immediately finding the final
design.

---

# 6. Select and Define the Visual Grammar

After exploration, choose a direction or deliberately combine compatible
elements from multiple directions.

Then define the project's visual grammar in `BRAND.md`.

At minimum, specify:

## Typography

Define:

- display typography
- body typography
- utility/metadata typography
- scale
- weight
- casing
- line-height
- tracking
- when each type treatment is appropriate

Typography is part of brand identity, not merely readability.

Avoid automatically selecting the currently popular default web fonts.

---

## Geometry

Define the project's characteristic shapes.

Examples:

- sharp vs. rounded
- border radius rules
- line weights
- button shapes
- card/container shapes
- image treatments
- decorative geometry

Do not allow every UI element to become a rounded rectangle by default.

---

## Composition

Define:

- maximum content widths
- grid behavior
- alignment
- asymmetry
- whitespace
- section rhythm
- full-bleed elements
- intentional overlap
- elements allowed to break the grid

Avoid placing the entire site inside the same centered content rectangle.

Where appropriate, include deliberate composition-breaking moments such as:

- full-bleed imagery
- off-grid typography
- overlapping elements
- vertical text
- edge-to-edge sections
- intentionally narrow reading columns
- content extending beyond conventional containers

These should be intentional and limited, not arbitrary decoration.

---

## Color

Define:

- primary palette
- accent palette
- semantic colors
- background hierarchy
- text hierarchy
- contrast requirements

Color supports identity but does not create identity by itself.

A generic interface does not become distinctive merely because its accent
color changes.

---

## Imagery

Define what kinds of imagery belong to the brand.

Specify:

- photography style
- illustration style
- screenshots
- diagrams
- textures
- iconography
- image treatment
- subjects to favor
- subjects/styles to avoid

Avoid generic AI-generated abstract illustrations unless they are genuinely
part of the visual language.

---

## Motion

Define the personality of motion.

Examples:

- restrained
- mechanical
- playful
- theatrical
- physical
- immediate
- cinematic

Specify where animation adds meaning.

Do not add animation merely because it is possible.

Always respect accessibility preferences such as `prefers-reduced-motion`.

---

# 7. Establish Project-Specific Anti-Patterns

Every `BRAND.md` should contain:

## Things We Do Not Do

This list should identify patterns that would weaken the project's identity.

The following patterns should be considered suspect by default unless there is
a clear design reason to use them:

- generic centered hero with headline, subtitle, and two buttons
- interchangeable three-card feature sections
- excessive pill-shaped controls
- excessive rounded rectangles
- generic Bento grids
- glassmorphism
- decorative gradient blobs
- glowing orb backgrounds
- tiny uppercase letter-spaced eyebrow labels
- generic icon + heading + paragraph feature cards
- alternating left-image/right-text feature sections
- default SaaS dashboards
- generic testimonial carousels
- generic logo clouds
- gratuitous statistics sections
- generic abstract AI illustrations
- excessive use of generic icon libraries as visual identity
- identical centered `max-width` containers for every section
- visual effects that exist primarily to communicate "modern"

These patterns are **not universally forbidden**.

They are forbidden as defaults.

If one is used, there should be a specific reason it serves the product,
content, usability, or established visual language.

---

# 8. Design Systems Are Constraints

Once the direction has been selected, establish reusable design tokens and
components.

Where applicable define:

- typography tokens
- spacing scale
- colors
- border widths
- radii
- shadows
- container widths
- breakpoints
- animation timing
- buttons
- links
- inputs
- cards
- navigation
- content layouts

The purpose of the design system is not to turn the interface into a collection
of interchangeable components.

It exists to make deliberate design decisions repeatable.

Components should support the visual language rather than define it.

---

# 9. Implementation Rules for AI Agents

When implementing UI:

1. Read `DESIGN.md` (this file, `design/DESIGN.md`).
2. Read the project's `BRAND.md` (`design/BRAND.md`).
3. Inspect existing UI before introducing new patterns.
4. Reuse established tokens and visual grammar.
5. Do not introduce a new design pattern simply because it is common.
6. Do not silently substitute generic UI when the brand specification is
   ambiguous.
7. Preserve accessibility and responsive behavior.
8. Prefer semantic HTML and maintainable CSS over visual hacks.
9. Treat screenshots/design references as compositions to understand, not
   merely collections of components to reproduce.
10. If a proposed implementation conflicts with `BRAND.md`, the brand
    specification wins unless technical or accessibility constraints require
    otherwise.

When the design direction is genuinely unclear, stop and explore rather than
filling the gap with generic design conventions.

In dirtywork a page is built by the worker that dirtywork runs, from a brief
(the dogfood rule in `CLAUDE.md`). The worker does not read this file or
`BRAND.md`. Whoever writes the brief reads both, and the brief carries every
rule the work needs. It names the classes and tokens to use: for the website
those of `docs/assets/site.css`, and for the home page also those of its own
style block; for the dashboard those of
`dirtywork/dashboard_assets/style.css`. Only what is new stands in the brief
as exact values, with the file it goes into. An article has no style block, so
a new form for an article goes into `docs/assets/site.css`.

---

# 10. Visual Critique Loop

Implementation is not the end of the design process.

For significant pages:

**Implement → Render → Screenshot → Critique → Revise → Render**

Review the actual rendered interface at representative desktop and mobile
sizes.

Do not critique only the source code.

Treat this loop as a named, required step, not an implicit one that
finishes automatically when the implementation compiles and looks right in
passing. It is easy for an agent under time or token pressure to do a quick
visual spot-check instead and call the work done — this loop is what
catches that. Where the project has a repeatable command or skill for
reviews (for example, a code-review command), give this critique loop the
same status: a discrete, invokable step someone can point to and ask "was
this run?"

In dirtywork the loop is run in a real browser at 1440x900 and at 390x844, in
dark and in light: on the reference page before the worker builds it, and on
the built page after. The plan names the screenshots that were reviewed, and
the pull request says under Details that the loop was run, or that it was not
and why.

If the tool used to render or resize the page fails, hangs, or silently
produces no visible change (for example, a viewport-resize call that reports
success but the screenshot doesn't reflect it), say so explicitly and find
another way to verify — a different tool, a manually sized window, or
device emulation. Do not quietly fall back to reasoning about breakpoints
from the CSS and present that as equivalent to having reviewed the rendered
page; state plainly that the visual review did not happen and why.

---

## AI Art-Direction Review

A useful critique prompt is:

> Act as a critical art director.
>
> Ignore whether this interface is technically competent.
>
> Identify elements that look like generic AI-generated or template-generated
> contemporary web design.
>
> Examine:
>
> - composition
> - typography
> - hierarchy
> - spacing
> - cards and containers
> - buttons
> - navigation
> - imagery
> - section rhythm
> - visual motifs
> - information density
> - use of the project's visual metaphor
>
> Compare the rendered interface against `BRAND.md`.
>
> Identify where the implementation relies on contemporary defaults rather
> than the project's established visual language.
>
> Do not redesign the interface yet. First identify and explain the problems.

Use the critique to drive another implementation pass.

---

# 11. The Logo Removal Test

Periodically evaluate:

> If the logo, company name, and product name were removed from this page,
> would the interface still have a recognizable identity?

If the answer is no, investigate why.

Common causes include:

- color doing all the branding work
- generic typography
- generic layout
- generic components
- lack of visual metaphor
- lack of characteristic geometry
- lack of recognizable imagery
- excessive reliance on current design trends

Not every page must be visually dramatic, but the overall product should have
a recognizable design language.

---

# 12. Distinctiveness Does Not Override Usability

Do not pursue uniqueness for its own sake.

Avoid:

- confusing navigation
- illegible typography
- inaccessible contrast
- excessive animation
- unpredictable interaction
- unnecessary novelty
- hiding common actions for aesthetic reasons
- sacrificing responsive behavior

Familiar interaction patterns are often desirable.

The goal is not:

> Make every UI interaction unusual.

The goal is:

> Make the visual expression of the product recognizable while keeping the
> interaction understandable.

**Interaction may be familiar while presentation is distinctive.**

---

# 13. BRAND.md

Every substantial product should maintain a project-specific `BRAND.md`.

`DESIGN.md` defines **how we design**.

`BRAND.md` defines **what this product looks and feels like**.

At minimum, `BRAND.md` should contain:

- product identity
- audience
- personality
- desired emotional response
- "this should feel like..."
- "this should NOT feel like..."
- visual metaphor(s)
- selected design direction
- typography
- color
- geometry
- composition
- imagery
- iconography
- motion
- characteristic visual motifs
- design tokens where appropriate
- project-specific anti-patterns
- examples/reference imagery where useful

`BRAND.md` should evolve during exploration.

Once established, it becomes a constraint for future AI-assisted implementation.

---

# 14. Definition of Done

A significant new interface is not visually complete until:

- [ ] `BRAND.md` exists and reflects the selected direction
- [ ] the implementation follows the project's visual grammar
- [ ] typography is intentional
- [ ] composition is intentional
- [ ] generic patterns have not been introduced without reason
- [ ] desktop layout has been visually reviewed
- [ ] mobile layout has been visually reviewed
- [ ] accessibility has been considered
- [ ] reduced-motion behavior has been considered where applicable
- [ ] rendered screenshots have been critically reviewed
- [ ] obvious AI/template design clichés have been addressed
- [ ] the logo-removal test has been considered

---

# Core Principle

**Do not ask AI to make the product look good.**

Give it enough identity, constraints, references, and visual language that
"good" is no longer an open-ended question.

Use AI for:

**exploration → systemization → implementation → criticism → iteration**

Human direction remains responsible for choosing what the product should
actually become.
