# Four faults on the website: run ledger

Three briefs, T1 to T3, each run once by the released dirtywork 0.16.1 with `qwen/qwen3.6-35b-a3b` on Bionic, in the Docker sandbox (6 CPUs, 16 GB). T1 started from `main` at `b045c70`, T2 from T1's accepted branch, T3 from T2's. The gate of each run is the full Python suite, the dashboard tests and the sha256 of the files that brief changes. Each result is compared with a reference that was written, measured in a browser and reviewed first. Times are US Central (CST). The design is in `docs/superpowers/specs/2026-12-31-site-four-fixes-design.md`, the plan and the three briefs in `docs/superpowers/plans/2026-12-31-site-four-fixes.md`.

| Run | Edits | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| T1 | 13 | 7 | 13,643 | `c8fe31c23db0916e` | completed | 15 | 62.9 | 172,712 | 3,395 | 54.0 | 0 | 0 | 5,545 passed, 20 skipped, 46.85 s, round 1 | 0.14 | accept |
| T2 | 14 | 4 | 12,003 | `84962c3f42c96ab0` | completed | 16 | 61.9 | 173,573 | 3,036 | 49.0 | 0 | 0 | 5,545 passed, 20 skipped, 46.25 s, round 1 | 0.14 | accept |
| T3 | 9 | 5 | 10,411 | `ed0347caf641dc5b` | completed | 12 | 58.8 | 109,374 | 2,354 | 40.0 | 0 | 0 | 5,547 passed, 20 skipped, 45.39 s, round 1 | 0.13 | accept |

Together: 36 edits in 16 files, 43 turns, 183.6 seconds, 455,659 prompt tokens and 8,785 completion tokens. Every edit applied on the first try, and every gate passed in its first round. The wall time of a run is mostly its gate: about 46 of 60 seconds.

- T1: record `four-things-on-the-website-1231151444-8e744c6b`, 15:14:43 to 15:15:48, 13 samples: free 0.14 to 1.53 GB, inactive 9.73 to 10.43 GB (`2026-12-31-site-four-fixes-t1-sampler.csv`). Tool calls: `edit_file` 13 times, `bash`, `finish`. Five article pages, the chart, the note on the home page, one sitemap date.
- T2: record `this-is-the-second-of-1231151620-2e355910`, 15:16:20 to 15:17:23, 12 samples: free 0.14 to 0.89 GB, inactive 8.66 to 9.55 GB (`2026-12-31-site-four-fixes-t2-sampler.csv`). Tool calls: `edit_file` 14 times, `bash`, `finish`. The two diagram pages and two more article pages.
- T3: record `this-is-the-last-of-1231151740-a0ad0570`, 15:17:39 to 15:18:40, 12 samples: free 0.13 to 0.35 GB, inactive 7.72 to 9.57 GB (`2026-12-31-site-four-fixes-t3-sampler.csv`). Tool calls: `edit_file` 9 times, `bash` twice (the sums, then the 32 tests of `tests/test_site_check.py`), `finish`. The last four article pages and the two tests. Its gate counts 5,547 tests, two more than the gates before it.

Review time recorded by the timer: 26.3, 10.8 and 9.6 seconds. That is the byte comparison with the reference and the recording of the verdict. The reading of the change was done on the reference before the runs and is not in those numbers.

## Found in a browser first

Each fault was measured in Chrome on a copy of `main` before anything was written:

| On `main` | Result |
| --- | --- |
| Bars for 5 and for 3 findings in "Building localagent" | 42.4 pixels each |
| Width of each diagram at 390 pixels | 335 pixels for a drawing 1600 units wide |
| Article pages with a link to the home page at the top | 0 of 13; 7 of 13 have none anywhere |
| "$0" in "One Line, One Report", the post the note credits | not there |

## The reference, before the runs

- With only the two tests applied to `main`, `test_every_article_leads_home` fails and the other 31 tests of the file pass. On the reference all 32 pass.
- Four reviewers read the reference (layout, accessibility, truth of the statements, tests and process), and a second reader tried to refute each one's findings. Taken from them before the runs:
  - printed on paper, the first draft cut off the right part of both diagrams, because a printed page is narrower than 760 pixels; the scrolling now applies to screens only;
  - the link under a diagram was 16 pixels high and is 44; its words were "View full-size image", which is not true on a phone, and are "Open the diagram by itself";
  - a figure that takes keyboard focus has a name;
  - a screen reader got "dirtywork ." for the home link, with a space, and gets "dirtywork.";
  - the note under the three figures no longer contradicts the heading above it;
  - the sitemap date changes for one page, not three, so that no page's own `dateModified` disagrees with it;
  - the test looks for the whole line, and a second test guards the place "All posts" links to;
  - the first draft of the spec said that none of the 13 articles linked to the home page; six do, once, further down.
- One more fault of the same kind was on `main` and is repaired here: at 761 to 822 pixels the two diagram pages scrolled sideways by up to 31 pixels.
- Left as they are and listed in the spec: four article pages that scroll sideways at 320 pixels, five without a `main` element, and bars that a browser's default print settings leave out.

## After the runs

- The branch of the three runs equals the reference in every file.
- On the host, with real Docker blocked: the Python suite passes (5,566 passed, 1 skipped, Python 3.12) and so do the dashboard tests (219 of 219).
- In Chrome on the built branch, at 1440 and 390 pixels, in dark and in light: no page of the 14 scrolls sideways, all 13 articles have the line, no new link is under 44 pixels high, and the lowest contrast of a new link is 5.36 in dark and 4.84 in light. The bars are 90, 54, 18, 18, 18, 36, 54 and 3 pixels. Tab reaches the name, then "All posts", then the figure. Both links of the line and the link to the picture lead where they say. Sixteen pictures were taken and five of them looked at.
