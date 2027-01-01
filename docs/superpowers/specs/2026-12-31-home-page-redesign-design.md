# A home page that shows the product first

Date: 2026-12-31. Status: the owner asked for a fresher, more premium dirtywork.run, looked at a mockup of this page and said to open this PR. Merging it was the owner's call. The page was corrected the same day, after it was first opened in a browser; the last section says what changed.

Note, 2026-12-31: this page has been live since PR #280, and PR #295 changed it the same day: the dashboard picture shows one run and its review, apart from the `dw_` mark amber now stands only for the frontier side, the three agents are plain words, a run record stands under the figures, and the shared rules moved to `docs/assets/site.css`. Where this spec and `design/BRAND.md` disagree, `design/BRAND.md` is the one to follow.

## Why

The home page reads like a README. It is one 46rem column in a serif body face, the hero carries two dense paragraphs of requirements, there are no buttons, and the first picture of the product is about three screens down. Pages for similar tools open on a short promise, one install line, a way to start, and the product itself right under that.

## What changes

Only `docs/index.html`. No other page, picture or file. (The home page's `lastmod` in `docs/sitemap.xml` is 2026-12-31 since PR #285. The page was merged on that day, so it stands.)

- **Layout and type.** A 75rem grid instead of the 46rem column. One sans stack for everything, from the reader's own system fonts (Inter where it is installed), plus the monospace stack for code. No web fonts and no request to any other site.
- **Dark first, light kept.** The page is dark unless the reader asks for light; light keeps today's colours. The colour roles stay as they are: amber is the frontier side, green the local side. The ground has a faint carbon-fibre weave in both themes, fainter in light, drawn in CSS with no image file.
- **A bar** with the `dw_` mark from `favicon.svg` (the same `<use>` the dashboard has), links to the page's sections and the setup guide, and a GitHub button that names the release, `v0.16.1 beta`, and opens the latest release. From 62rem wide it is one row and stays at the top. Below that it has two rows, the mark and the release and then the links, which scroll sideways when they do not fit, and it scrolls away with the page: a bar that stays would take too much of a phone's screen. Under 30rem the button shows the release alone.
- **The hero:** the tagline as the headline, one sentence on what dirtywork does, the install line with a Copy button, the three orchestrators named on the site today, a button to the setup guide and one to the two-minute intro video. Beside it, two cards: what the frontier side does and what the local worker does.
- **The Worker Observatory screenshot** comes right after the hero, in a window frame, cropped to its top 16:9 with the cut edge fading into the frame, with the four points that sit beside it today, made shorter.
- **How it works** becomes three steps with the real commands: `pipx install dirtywork`, `dirtywork init --repo .`, `dirtywork run`.
- **Contained by default:** four cells on the sandbox and the Worker Action Firewall, and a link to `security.md`.
- **Receipts, not testimonials:** the numbers from One Line, One Report, with their source and conditions under them.
- **Writing:** the three newest posts as cards, each with one line on what it is about, and the other nine as a list.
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
- Text contrast is at least 4.5:1 in both themes, touch targets are at least 44px high (a link inside a sentence stays plain text), and the page has a skip link and labelled sections.
- It works without JavaScript; the only script adds the Copy buttons.
- Motion: smooth scrolling to sections is off when the reader asks for reduced motion.
- The source is pure ASCII: a special character is written as an HTML entity. The local worker copies the page from the brief, and on its first run it replaced a curly apostrophe with a straight one.

## Approaches

- **A. Rewrite `docs/index.html` in place (chosen).** One file, no build step, no new assets. The site stays plain HTML served from `docs/`.
- B. A static site generator with templates. More moving parts than a one-page site needs.
- C. A web font for the headline. It would look a little sharper, but it adds a request to another site, which the page has never made.

## Corrected after the first look in a browser

The first version of the page was written in a cloud session that had no browser. On 2026-12-31 it was opened at 1440px, 820px and 390px in dark and in light, measured at 17 widths from 320px to 1920px, and read by five reviewers (desktop look, phone look, accessibility, facts and links, the worker's brief). After the corrections two more reviewers looked at the finished page and found four small things, which are in the lists below. What was found and changed:

**Layout**

- There was no space above the sections or around the footer. `.wrap` set `padding: 0 1.5rem`, and a class wins over the `section` rule that sets that space. `.wrap` now sets only the sides.
- On a phone the bar was 172px tall and stayed at the top. It is 105px there now and scrolls away.
- The links in the bar, the mark, the footer links and the list of older posts were 23 to 31px high. All are at least 44px now. The news pill keeps its size and has a larger touch area.
- The sandbox cells, the four points under the screenshot, the steps, the numbers and the post cards were laid out by `auto-fit`. Between about 580px and 1100px that left one item alone on a second row, and an empty grey block beside the fourth sandbox cell. Each row now has a fixed number of columns for each width: one, then two (the third step takes the whole row), then three or four.
- The news pill broke into three lines inside a fully round shape. Its text now wraps as one block.
- On a phone the buttons span the column, the screenshot is enlarged to its left half so that it can be read, and the command in step 3 is shorter (`--repo .`, as in step 2) so that it does not break inside a line.
- Headings ended with one word alone on a line. They are balanced now, as are the titles on the post cards, and a heading of two sentences breaks between them.
- A flag inside a sentence, such as `--agent codex`, could break after its two dashes on a phone, so that the next line began with `agent codex`. A command inside a sentence now stays in one piece.
- The headline is 72px at most, where the first version had 80px, and the hero starts higher, so that the install line is on the first screen of a laptop.
- The weave was stronger in light than in dark, against this spec. Its colours in light are closer together now.

**Reading and keyboard**

- The four points under the screenshot were `h3` with no `h2` before them. The section now has a heading for screen readers, and the post titles and the closing line are headings.
- Without JavaScript the Copy buttons were shown and did nothing. They are hidden until the script has run.
- In light, "View full-size image" opened the dark picture. It opens the picture of the reader's theme now.
- Where the bar stays at the top, a link reached with Shift+Tab could end up under it. On narrow screens the focus ring of the links in the bar was cut off; the row unfolds while a keyboard user is in it.

**Wording**

- "needs LM Studio, Bionic or Ollama" was narrower than the README: another OpenAI-compatible server works too.
- "Dashboard refresh with 780 runs" left out what the post says: the runs were made up, and the time is the browser's work only.
- The firewall cell said that every call logs a reason code. Only a refusal does.
- "`dirtywork resume` picks up any run" said too much. The card says what resume does.
- Two of the three post cards had no summary.
- The alt text of the screenshot named things that the crop does not show.

**Left as it was, on purpose**

- A link inside a sentence stays plain text and is under 44px high, which WCAG allows. A larger touch area there would also enlarge its focus ring over the lines around it.
- "$0" keeps its amber line, as in the mockup, although green would follow the colour roles more strictly.
- The page names local servers only. The page before also named the Anthropic API (`--provider anthropic`); the README still does.
- At 320px the command in step 3 and the closing command still break, each at a space.

**Checked in Chrome only.** Not checked: Safari and Firefox, a real phone, a screen reader, and Windows high-contrast themes beyond Chrome's emulation.
