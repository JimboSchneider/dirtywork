# A home page that shows the product first

Date: 2026-12-31. Status: the owner asked for a fresher, more premium dirtywork.run, looked at a mockup of this page and said to open this PR. Merging it is his call.

## Why

The home page reads like a README. It is one 46rem column in a serif body face, the hero carries two dense paragraphs of requirements, there are no buttons, and the first picture of the product is about three screens down. Pages for similar tools open on a short promise, one install line, a way to start, and the product itself right under that.

## What changes

Only `docs/index.html`. No other page, picture or file. (The home page's `lastmod` in `docs/sitemap.xml` is 2026-12-31 since PR #285; it changes only if this page is merged on a later day.)

- **Layout and type.** A 75rem grid instead of the 46rem column. One sans stack for everything, from the reader's own system fonts (Inter where it is installed), plus the monospace stack for code. No web fonts and no request to any other site.
- **Dark first, light kept.** The page is dark unless the reader asks for light; light keeps today's colours. The colour roles stay as they are: amber is the frontier side, green the local side. The ground has a faint carbon-fibre weave in both themes, fainter in light, drawn in CSS with no image file.
- **A sticky bar** with the `dw_` mark from `favicon.svg` (the same `<use>` the dashboard has), links to the page's sections and the setup guide, and a GitHub button that names the release, `v0.16.1 beta`, and opens the latest release.
- **The hero:** the tagline as the headline, one sentence on what dirtywork does, the install line with a Copy button, the three orchestrators named on the site today, a button to the setup guide and one to the two-minute intro video. Beside it, two cards: what the frontier side does and what the local worker does.
- **The Worker Observatory screenshot** comes right after the hero, in a window frame, cropped to its top 16:9, with the four points that sit beside it today, made shorter.
- **How it works** becomes three steps with the real commands: `pipx install dirtywork`, `dirtywork init --repo .`, `dirtywork run`.
- **Contained by default:** four cells on the sandbox and the Worker Action Firewall, and a link to `security.md`.
- **Receipts, not testimonials:** the numbers from One Line, One Report, with their source and conditions under them.
- **Writing:** the three newest posts as cards, the other nine as a list.
- **The beta note** moves into a closing panel with a second install line.

## Not in this change

- No other page of the site.
- No new pictures. The screenshots stay the ones taken with 0.16.0, and their provenance comment stays word for word. 0.16.1 shows the same for these sample runs: served with both versions, the dashboard got the same data.
- No star count. The repository is young, and a small count is a weaker signal than the release it shows. The button can show stars once the count says something.
- No testimonials, user counts or logos of other companies. Every claim on the page comes from the README, `security.md`, the orchestrator setup guide or the 0.16.0 post.
- No change to `og-card.png`.

## Rules the page must keep

- It names exactly one version of dirtywork, `0.16.1` (`tools/site_check.py version`, `test_the_website_names_one_version`). Path data with dotted numbers counts as a version for that check, so the page has no inline SVG paths with such numbers. That is why the GitHub button has no logo.
- Every page of the sitemap still has a file.
- Text contrast is at least 4.5:1 in both themes, touch targets are at least 44px high, and the page has a skip link and labelled sections.
- It works without JavaScript; the only script adds the Copy buttons.
- Motion: smooth scrolling to sections is off when the reader asks for reduced motion.

## Approaches

- **A. Rewrite `docs/index.html` in place (chosen).** One file, no build step, no new assets. The site stays plain HTML served from `docs/`.
- B. A static site generator with templates. More moving parts than a one-page site needs.
- C. A web font for the headline. It would look a little sharper, but it adds a request to another site, which the page has never made.
