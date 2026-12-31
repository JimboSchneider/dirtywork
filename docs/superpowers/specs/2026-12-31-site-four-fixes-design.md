# Four faults on the website: design

Date: 2026-12-31. Status: found on the same day by a review of dirtywork.run against a design guideline the project is adopting, each one checked in a browser before anything was written. The owner asked for them to be fixed now, apart from the redesign that the review also calls for. Built by dirtywork 0.16.1; the runs are in `docs/superpowers/bench/2026-12-31-site-four-fixes-ledger.md`. Merging is his call.

## What was wrong

1. **No article led back to the home page from its top.** Seven of the 13 article pages had no link to the home page at all. The other six name it once, in a closing note, an addendum or a list. A reader who arrived on an article from a search or a shared link saw no way to the rest of the site.
2. **A bar chart drew two different numbers the same.** In "Building localagent", the chart "Findings per review round" drew the bars for 5 and for 3 at the same height, 42.4 pixels each. The bars are asked to be 100% and 60% of a 90 pixel column, but the number above each bar and the label below it take part of that column, and the two tallest bars shrank to what was left.
3. **Two diagrams could not be read on a phone.** `assets/dirtywork-system.svg` and `assets/ollama-leg-c2.svg` are drawn 1600 units wide, with most of their text 19 or 22 units high and the smallest 14. In a phone's column of 335 pixels that is 4.0 or 4.6 pixels, and 2.9 for the smallest.
4. **A price stood among the measurements.** On the home page the figure "$0" stands under the heading "Measured on the machine it was built on." The note below credited the post "One Line, One Report", which holds the other two figures and never states this one.

A fifth fault of the same kind turned up in the review of the fix and is repaired with it: between 761 and 822 pixels of window width the two diagram pages scrolled sideways, by up to 31 pixels, because the figure reaches out of its column and the rule that stops that ended at 760 pixels.

## What changes

1. **Every article has one line above it**: the name "dirtywork." as a link to `/`, and "All posts" as a link to `/#writing`, where the home page lists all twelve posts. The line is as wide as the page's own column (46rem on eight pages, 44rem on five), uses the colours the page already has, and both links are 44 pixels high. The space above the title is reduced by what the line adds, so the title moves down by 24 pixels and no more. With very large text on a narrow screen "All posts" moves to a line of its own.
2. **A bar's height is its share of the 90 pixel scale**, whatever the labels need: 90, 54, 36 and 18 pixels for 5, 3, 2 and 1. The number still sits on its bar. The label under the bar is taken out of the column's flow, and the chart gets the room above and below that the number and the label now need.
3. **On a screen up to 760 pixels wide a diagram scrolls sideways** at 60rem (960 pixels). Most of its text is then 11.4 or 13.2 pixels high and the smallest 8.4, which is larger than on a desktop, where the same text is 9.6, 11.1 and 7.1 pixels. Its caption stays in place while the picture moves. The figure can take keyboard focus, so that it can be scrolled without a pointer, and it has a name for a screen reader. Under each figure a link, "Open the diagram by itself", opens the picture alone; it is 44 pixels high. On paper the whole diagram prints as before, because the scrolling applies to screens only. The rule that keeps the figure inside its column now holds up to 840 pixels.
4. **The note says where the figures come from**: "The first two figures are from One Line, One Report (2026-12-31). Batch trial on a Mac with 12 cores for Docker, 3 CPUs and 6 GB per run. $0 is the price: a local model charges nothing per token. The electricity is yours."

The sitemap gets today's date for "Building localagent", whose chart was wrong. The two diagram pages keep their dates: nothing they say or show changed, and each carries a `dateModified` that has to agree with its sitemap line. If the change is merged on a later day, that date is corrected by hand just before the merge.

Two tests are new. `test_every_article_leads_home` fails when a page in `docs/` other than the home page lacks the line. `test_all_posts_has_a_place_to_land` fails when the home page no longer has the place that "All posts" links to; it passes today and is there to keep it so.

## Not in this change

- **A site header like the home page's.** The home page and the articles are two designs today, and the review found that too. Bringing them together is part of the redesign, which waits for the owner's choice of a direction. This line is the smallest thing that gives a way home.
- **A link at the end of an article.** How the articles end is uneven in other ways as well, and belongs to the redesign.
- **Diagrams redrawn for a narrow screen.** A second drawing of each, stacked for a phone, would read better than a picture that scrolls. It is a drawing job of its own.
- **The mark.** The line carries the name and not the `dw_` mark, whose colours on a light ground are not decided.
- **The other figures in the articles.** Three articles have bands of figures that the review listed and nobody judged yet.

## Known and left as they are

The review of the fix measured these on `main` as well. None is caused or changed by it.

- At 320 pixels four article pages scroll sideways: `orchestrator-setup.html` by 60 pixels, `there-was-nothing-to-format.html` by 12, `what-the-meter-said.html` by 11 and `building-localagent.html` by 10.
- Five article pages have no `main` element.
- With a browser's default print settings the chart's bars are not printed, only their numbers and labels.
- A figure is a Tab stop on a wide screen too, where there is nothing to scroll. Without a script the page cannot make that depend on the width.
- The home page gives 68 s against 238 s for the batch comparison, from the trial build. `docs/operating.md` gives 57 s against 214 s, from the finished build. Which pair the site shows is the owner's choice.

## Rules the change keeps

- No request to any other site, no web font, no script.
- Text contrast of at least 4.5:1 in light and in dark, and touch targets of at least 44 pixels for the three new links.
- Nothing on a page scrolls the page itself sideways at 390 or at 1440 pixels.

## Checked in a browser

Chrome, before and after, with the site served from a copy of `main` and from the reference:

| What | Before | After |
| --- | --- | --- |
| Bars for 5, 3, 1, 1, 1, 2, 3, 0 | 42.4, 42.4, 18, 18, 18, 36, 42.4, 3 px | 90, 54, 18, 18, 18, 36, 54, 3 px |
| Width of a diagram at 390 px | 335 px | 960 px, in a figure that scrolls |
| Whole diagram on a printed page | yes | yes |
| Sideways scrolling of the two diagram pages at 761, 768, 800 and 822 px | 31, 28, 12 and 1 px | none |
| Article pages with the line at the top | 0 of 13 | 13 of 13 |
| Sideways scrolling of a page, 14 pages at 390, 840 and 1440 px | none | none |
| Height of the three new links | | 44 px |
| Contrast of the new line's text, light and dark | | 4.84 and 5.36 at least |
| Name a screen reader gets for the home link, and for a figure | | "dirtywork.", "Diagram: ..." |
| Caption while the figure is scrolled 300 px | | stays where it was |

Before the worker built it, the reference was read by four reviewers (layout, accessibility, truth of the statements, tests and process), each followed by a second reader who tried to refute the findings. What they confirmed is in this design: the print rule, the height of the link under a figure and its wording, the name of the figure, the wording of the note, the sitemap dates, the wider test, and the corrected count in "What was wrong".
