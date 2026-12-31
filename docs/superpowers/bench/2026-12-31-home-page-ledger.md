# A new home page: run ledger

One brief, run four times by the released dirtywork 0.16.1 with `qwen/qwen3.6-35b-a3b` on Bionic, in the Docker sandbox (6 CPUs, 16 GB), with the full Python suite and the dashboard tests as the gate. The brief carries the whole new `docs/index.html`, and the result is compared with that page byte for byte. Times are US Central (CST). The plan and the brief are in `docs/superpowers/plans/2026-12-31-home-page-redesign.md`.

The page changed between the runs, so each run has its own version of the brief. From H1-b on the gate also checks the sha256 of the page.

| Run | Pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| H1-a | whole file | 1 | 30,226 | `567ec69eca0a33f9` | completed | 3 | 213.1 | 61,678 | 10,126 | 47.5 | 0 | 0 | 5,545 passed, 20 skipped, 42.74 s, round 1 | 0.12 | reject |
| H1-b | whole file | 1 | 33,601 | `dfe1d02b2e814b45` | completed | 5 | 66.2 | 118,326 | 11,001 | 166.2 | 0 | 0 | 5,545 passed, 20 skipped, 46.26 s, round 1 | 0.14 | accept |
| H1-c | whole file | 1 | 37,853 | `19573d5fee662552` | completed | 3 | 70.3 | 73,018 | 12,219 | 173.8 | 0 | 0 | 5,545 passed, 20 skipped, 47.40 s, round 1 | 0.13 | accept |
| H1-d | whole file | 1 | 38,068 | `2e2d6e6aaa6015f8` | completed | 3 | 68.3 | 73,325 | 12,276 | 179.7 | 0 | 0 | 5,545 passed, 20 skipped, 46.74 s, round 1 | 0.12 | accept |

- H1-a: record `the-home-page-of-the-1231124713-bcaaddcf`, 12:47:13 to 12:50:48, 42 samples: free 0.12 to 1.86 GB, inactive 12.40 to 13.50 GB (`2026-12-31-home-page-hp-sampler.csv`). Tool calls: `write_file`, `bash`, `finish`. Review time recorded by hand: 120.0 s. The page it wrote differed from the reference in two places: the curly apostrophe in one post title had become a straight one, and the newline after `</html>` was missing. It also ran `scripts/check.sh` itself. The gate passed all the same, because no test compares the page with the brief.
- H1-b: record `the-home-page-of-the-1231130428-970c98c8`, 13:04:28 to 13:05:35, 14 samples: free 0.14 to 1.00 GB, inactive 11.48 to 12.61 GB (`2026-12-31-home-page-hp2-sampler.csv`). Tool calls: `write_file`, `bash`, `bash`, `bash`. Review time recorded by hand: 60.0 s. A trial of the hardened brief, on the page as it stood before the review. The worker left out the last newline again; its own check in step 2 showed 474 lines where 475 were expected, it added the newline and checked again. Identical to its reference.
- H1-c: record `the-home-page-of-the-1231131539-962b3469`, 13:15:39 to 13:16:50, 14 samples: free 0.13 to 1.05 GB, inactive 10.94 to 12.02 GB (`2026-12-31-home-page-hp3-sampler.csv`). Tool calls: `write_file`, `bash`, `finish`. Review time recorded by hand: 60.0 s. The page after the first review round. Identical to its reference on the first write.
- H1-d: record `the-home-page-of-the-1231132146-4695f2d3`, 13:21:46 to 13:22:56, 14 samples: free 0.12 to 0.77 GB, inactive 11.49 to 11.98 GB (`2026-12-31-home-page-hp4-sampler.csv`). Tool calls: `write_file`, `bash`, `finish`. Review time recorded by hand: 60.0 s. The page in this pull request. Identical to its reference on the first write; the worker's patch was applied to the branch as it was.

## What the first run taught

The worker copied 451 lines and got two characters wrong. Neither shows in a browser, and neither fails a test. Two rules came out of it, and both are in the brief now:

- The page is pure ASCII with no apostrophe character. A special character is an HTML entity, which the worker copies as plain letters.
- The worker checks its own copy: `wc -l` and `sha256sum`, with the two expected lines in the brief. In H1-b that check found the missing newline, and the worker repaired it without a second attempt. The gate checks the same sum.

H1-a took 213 s where the later runs took 66 to 70 s. Of that, 152 s went to `scripts/check.sh`, which the worker ran itself although the gate runs the same tests afterwards. The brief now says to leave the suite to the gate. In all four runs the write of the whole page, about 10,000 to 12,000 completion tokens, arrived 14 to 17 s after the run started, and the gate took about 45 s.

## In a browser, before the pull request

The finished page was opened in Chrome at 1440px, 820px and 390px, in dark and in light, and measured at 17 widths from 320px to 1920px:

| Check | Result |
| --- | --- |
| Anything wider than the screen | nothing, at every width |
| Links and buttons that stand alone | all at least 44px high |
| The bar | 105px and scrolling away below 993px; 61px and staying at the top from 993px |
| Columns (points, steps, sandbox, numbers, posts) | 1, 1, 1, 1, 1 below 640px; 2, 2, 2, 1, 1 from 640px; 2, 2, 2, 3, 3 from 768px; 4, 3, 4, 3, 3 from 1024px |
| Commands in the three steps | on their own lines from 360px; at 320px the command in step 3 takes three lines |
| A command inside a sentence | in one piece at every width |
| Lowest text contrast | 5.29 in dark, 4.57 in light (136 text elements each) |
| Copy button | copies `pipx install dirtywork`; hidden when JavaScript is off |
| A change from dark to light while the page is open | colours, screenshot and its link follow without a reload |
| `tests/test_site_check.py` | 30 passed |

Not checked: Safari and Firefox, a real phone, a screen reader.
