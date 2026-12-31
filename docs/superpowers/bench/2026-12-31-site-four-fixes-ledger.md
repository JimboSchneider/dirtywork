# Four faults on the website: run ledger

Four briefs, T1 to T4, each run once by the released dirtywork 0.16.1 with `qwen/qwen3.6-35b-a3b` on Bionic, in the Docker sandbox (6 CPUs, 16 GB, at most 100 turns, image `dirtywork-worker-pytest-xdist:0.15`). T1 started from `main` at `b045c70`, T2 from T1's accepted branch, T3 from T2's. T4 came after a review of the built branch and started from the branch that holds the first three runs and their texts. The gate of each run is the full Python suite, the dashboard tests and the sha256 of the files that brief changes. Claude wrote and measured the change first, as a reference, and the briefs gave it to the local worker as exact edits; each result is compared with that reference byte for byte. Times are US Central (CST). The design is in `docs/superpowers/specs/2026-12-31-site-four-fixes-design.md`, the plan and the four briefs in `docs/superpowers/plans/2026-12-31-site-four-fixes.md`.

| Run | Edits | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| T1 | 13 | 7 | 13,643 | `c8fe31c23db0916e` | completed | 15 | 62.9 | 172,712 | 3,395 | 54.0 | 0 | 0 | 5,545 passed, 20 skipped, 46.85 s, round 1 | 0.14 | accept |
| T2 | 14 | 4 | 12,003 | `84962c3f42c96ab0` | completed | 16 | 61.9 | 173,573 | 3,036 | 49.0 | 0 | 0 | 5,545 passed, 20 skipped, 46.25 s, round 1 | 0.14 | accept |
| T3 | 9 | 5 | 10,411 | `ed0347caf641dc5b` | completed | 12 | 58.8 | 109,374 | 2,354 | 40.0 | 0 | 0 | 5,547 passed, 20 skipped, 45.39 s, round 1 | 0.13 | accept |
| T4 | 6 | 2 | 5,446 | `7044b93d524470fa` | completed | 8 | 53.8 | 49,787 | 1,071 | 19.9 | 0 | 0 | 5,547 passed, 20 skipped, 45.24 s, round 1 | 0.13 | accept |

Together: 42 edits in 16 files, 51 turns, 237.4 seconds, 505,446 prompt tokens and 9,856 completion tokens. Every edit applied on the first try, and every gate passed in its first round. The wall time of a run is mostly its gate: about 46 of 60 seconds.

- T1: record `four-things-on-the-website-1231151444-8e744c6b`, 15:14:43 to 15:15:48, 13 samples: free 0.14 to 1.53 GB, inactive 9.73 to 10.43 GB (`2026-12-31-site-four-fixes-t1-sampler.csv`). Tool calls: `edit_file` 13 times, `bash`, `finish`. Five article pages, the chart, the note on the home page, one sitemap date.
- T2: record `this-is-the-second-of-1231151620-2e355910`, 15:16:20 to 15:17:23, 12 samples: free 0.14 to 0.89 GB, inactive 8.66 to 9.55 GB (`2026-12-31-site-four-fixes-t2-sampler.csv`). Tool calls: `edit_file` 14 times, `bash`, `finish`. The two diagram pages and two more article pages.
- T3: record `this-is-the-last-of-1231151740-a0ad0570`, 15:17:39 to 15:18:40, 12 samples: free 0.13 to 0.35 GB, inactive 7.72 to 9.57 GB (`2026-12-31-site-four-fixes-t3-sampler.csv`). Tool calls: `edit_file` 9 times, `bash` twice (the sums, then the 32 tests of `tests/test_site_check.py`), `finish`. The last four article pages and the two tests. Its gate counts 5,547 tests, two more than the gates before it.
- T4: record `two-article-pages-of-the-1231153759-73be6439`, 15:37:59 to 15:38:54, 11 samples: free 0.13 to 1.61 GB, inactive 8.84 to 9.64 GB (`2026-12-31-site-four-fixes-t4-sampler.csv`). Tool calls: `edit_file` 6 times, `bash`, `finish`. The two diagram pages again: the margin of the figure, and a rule for paper.

Review time recorded by the timer: 26.3, 10.8, 9.6 and 23.8 seconds. That is the byte comparison with the reference and the recording of the verdict. The reading of the change was done on the reference before the runs and is not in those numbers.

## Found in a browser first

Each fault was measured in Chrome on a copy of `main` before anything was written. A width here is the width of the page, with a scrollbar that takes no room, as on a phone.

| On `main` | Result |
| --- | --- |
| Bars for 5 and for 3 findings in "Building localagent" | 42.4 pixels each |
| Width of each diagram at 390 pixels | 350 pixels for a drawing 1600 units wide |
| Article pages with a link to the home page at the top | 0 of 13; 7 of 13 have none anywhere |
| "$0" in "One Line, One Report", the post the note credits | not there |

## The reference, before the runs

- With only the two tests applied to `main`, `test_every_article_leads_home` fails and the other 31 tests of the file pass. On the reference all 32 pass.
- Four Claude reviewers read the reference (layout, accessibility, truth of the statements, tests and process), and a second reader tried to refute each one's findings. Taken from them before the runs:
  - printed on paper, the first draft cut off the right part of both diagrams, because a printed page is narrower than 760 pixels; the scrolling now applies to screens only;
  - the link under a diagram was 16 pixels high and is 44; its words were "View full-size image", which is not true on a phone, and are "Open the diagram by itself";
  - a figure that takes keyboard focus has a name;
  - the name Chrome gives a screen reader for the home link was "dirtywork .", with a space, and is "dirtywork.";
  - the note under the three figures no longer contradicts the heading above it;
  - the sitemap date changes for one page, not three, so that no page's own `dateModified` disagrees with it;
  - the test looks for the whole line, and a second test guards the place "All posts" links to;
  - the first draft of the spec said that none of the 13 articles linked to the home page; six do, once, further down.
- One more fault of the same kind was on `main` and is repaired here: where the page is 761 to 807 pixels wide, the two diagram pages scrolled sideways, by 23 pixels at 761.
- Left as they are and listed in the spec: one article page that scrolls sideways on screens narrower than 364 pixels, five pages without a `main` element, and bars that a browser's default print settings leave out.

## The review of the built branch, and T4

After the first three runs two more Claude reviewers read the result, one the pages and the test, one every statement in the spec, the plan, this ledger and the pull request text. A second reader again tried to refute each one's findings.

- **A diagram drawn smaller on a tablet.** The first repair of the sideways scrolling set the figure's margins to zero up to 840 pixels. Between 808 and 840 pixels `main` had no fault and drew the diagram 808 pixels wide; the first three runs drew it 696 pixels wide there. T4 takes that back: the figure reaches out of its column as before, but never closer than 16 pixels to the edge of the window. The diagram is 729 pixels wide at 761, 768 at 800, and 808 from 840 on.
- **A link printed on paper.** "Open the diagram by itself" was printed under each diagram. The reviewers printed both articles to PDF: on Letter paper one of them grew from 8 pages to 9. With T4 the link is not printed. The reviewers tried that rule on a copy and got 8 pages again; the built pages were not printed again after T4.
- **Widths that held a scrollbar.** The narrow widths in the first texts were those of a desktop window whose scrollbar took 15 of the pixels. "335 pixels at 390" was the page of a phone 375 pixels wide, and "four pages scroll sideways at 320" is one page on a phone. The widths in the spec and here are now those of the page, measured again without such a scrollbar.
- **Other statements corrected:** how much of a diagram's text is how small, by how much the title moves, that the caption is below the diagram, that three bars and not two had the wrong height, and that no screen reader was used.
- **Not taken:** a test that also checks where on the page the line stands. It would fail a later page that is right, for example one with a skip link before the line.

## After the runs

- The branch of the four runs equals the reference in every file.
- On the host, with real Docker blocked, run again after T4: the Python suite passes (5,566 passed, 1 skipped, Python 3.12) and so do the dashboard tests (219 of 219).
- In Chrome on the built branch, at 1440 and 390 pixels, in dark and in light, measured again after T4: no page of the 14 scrolls sideways, all 13 articles have the line, no new link is under 44 pixels high, and the lowest contrast of a new link is 5.36 in dark and 4.84 in light. The bars are 90, 54, 18, 18, 18, 36, 54 and 3 pixels. In "You Don't Need a Chainsaw" Tab reaches the name, then "All posts", then the figure. Both links of the line and the link to the picture lead where they say.
- The two diagram pages after T4, at 13 widths from 390 to 1440 pixels: neither scrolls sideways at any of them. Up to 760 pixels the diagram is 960 pixels wide in a figure that scrolls; above that it is whole. With the text size doubled neither page scrolls sideways at 841, 1024 or 1440 pixels. With the browser's rules for a printed page the diagram is whole and the link under it is hidden.
- Twenty pictures of the changed places were taken and twelve of them looked at: each of the four places in dark and in light, at a wide and at a narrow width. The first four pictures of the note on the home page showed the top of that page instead, because the page had not finished scrolling; they were taken again.
