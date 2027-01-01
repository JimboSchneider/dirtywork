# UX Brief: [Screen, page or feature of dirtywork]

**Handoff audience:** whoever writes the spec and the worker's brief (Claude,
as planner and reviewer), the worker that builds it (dirtywork with a local
model), and the owner, who decides.

Copy this file to `docs/superpowers/specs/` as the UX part of a spec, or paste
its sections into the spec. Read `design/DESIGN.md` and `design/BRAND.md`
first.

## Product Context

- **Which surface:** the website (dirtywork.run, `docs/`), the dashboard
  (`dirtywork dashboard`, `dirtywork/dashboard_assets/`), or the command line
  (what a command prints)
- **Purpose of this screen, page or feature:**
- **What the person using dirtywork gets out of it:**
- **Related spec, issue or plan:**
- **Design constraints:** (from `design/BRAND.md`, and from the rules under
  "dirtywork Presentation Architecture" below)

## Users and Personas

- **Persona:** (for example: a developer who runs a local model and reviews
  its work; an orchestrating agent that calls dirtywork; a visitor deciding
  whether to install it)
  - **Goals:**
  - **Pain points:**
  - **What they can see and do:** (the dashboard is local and has no
    accounts; say so, or say what differs)

## Key User Flows

### [Flow Name]

- **Starting state:**
- **Trigger:**
- **Steps:**
  1. [ ]
- **Success state:**
- **Failure, loading, and empty states:**

## Screen Inventory

- **Screen/route:**
  - **Purpose:**
  - **Primary actions:**
  - **Data/state:**
  - **What it must never show or do:** (for example: run evidence is never
    inserted as HTML)

## dirtywork Presentation Architecture

dirtywork has no front-end framework and no build step. Say which of these
the work touches, and keep to its rules.

- **Website:** one plain HTML file per page under `docs/`. All pages share one
  stylesheet, `docs/assets/site.css`, which holds the tokens and the forms
  that pages share by class. An article has no style block of its own; the
  home page keeps the rules that only it uses in its own style block. Two
  forms are written in both places under different names: the role card
  (`.role` on the home page, `.tier` in the stylesheet) and the post card
  (`.post` on the home page, `.closing` in the stylesheet). A change to one
  needs the other. The header and the footer are the home page's, and a test
  compares them. No script is needed to read a page, and a page asks no other
  site for anything (no fonts, analytics or embeds from elsewhere). A new page
  goes into `docs/sitemap.xml`; no check notices a page that is missing there.
  `tools/site_check.py` and the `Website` workflow check the site. A merge
  that touches `docs/` is live right away.
- **Dashboard:** `index.html`, `style.css` and plain scripts in
  `dirtywork/dashboard_assets/`, served by `dirtywork dashboard` on the local
  machine. The page's content security policy allows scripts and styles from
  the dashboard itself only, so no inline script and no inline style. Data
  comes from `/api/runs`. What the browser remembers is in `localStorage`
  under keys that begin `dirtywork.`. Tests are `tests/dashboard_*.test.cjs`,
  run with `node --test`.
- **Command line:** what a command prints is part of the interface. What a
  program reads is in the machine contract
  (`dirtywork/contract/machine-contract.md`, printed by `dirtywork contract`)
  and does not change casually.

| Feature/route | Files | Data it reads | State it keeps | Tests |
| :------------ | :---- | :------------ | :------------- | :---- |
|               |       |               |                |       |

## Legal & Compliance UX

Note which of these user-visible items apply, or mark N/A: licence and
security-policy links (`LICENSE`, `SECURITY.md`), a statement of what leaves
the machine (the dashboard is local; the website sets no cookies and loads
nothing from other sites), AI disclosure (an article ends with a footnote that
says how it was written; the newer ones say what Claude did and what the owner
did), trademarks and names of other products, an accessibility contact.

## Interaction and Content Rules

- Navigation and information hierarchy:
- Forms and validation:
- Notifications and errors:
- Destructive actions and confirmation: (cleaning a run, deleting a branch,
  recording a verdict)
- Loading, empty, offline, and degraded states: (no runs yet; the dashboard's
  server stopped; Docker not running)
- Wording: plain words a dirtywork user would use, one name per thing.

## Accessibility and Responsive Behavior

- Keyboard and screen-reader expectations:
- Color contrast and non-color cues: (in every theme, in dark and in light)
- Responsive layout behavior: (checked at 1440px and at 390px at least)
- Reduced-motion or other preferences:

## Visual Direction

- Tokens and components from `design/BRAND.md` to use:
- Anything new this needs that `BRAND.md` does not have yet: (add it there
  first)
- Custom CSS justified only for:
- Typography, imagery, and content tone:
- Patterns from `design/DESIGN.md` section 7 that this uses, each with its
  reason:

## Handoff Notes

- Open design questions:
- Prototype/wireframe references:
- Acceptance criteria for design review: (the Definition of Done in
  `design/DESIGN.md` section 14, and the screenshots the critique loop of
  section 10 must produce)
