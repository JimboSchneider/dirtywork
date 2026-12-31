# One Line, One Report

*dirtywork 0.16.0 — a dashboard that says what needs you, and several briefs at once. Written and published 2026-12-31.*

---

On Monday my dashboard said 440 runs were waiting for review. That wasn't true in any
way that mattered. 301 of them were benchmarks, tests and trials, which pass or fail on
their own checks and never need me. The page opened on lifetime totals, the list had no
dates, and after every review I went hunting for the next run by hand.

dirtywork 0.16.0 is on PyPI, and it fixes that. It also adds `dirtywork batch`, for when
you have ten small jobs and don't want to start ten runs. If you haven't seen dirtywork
yet, the [two-minute intro](https://youtu.be/BZZpc1zOlwk) covers what it is.

## One line that says what needs you

The Worker Observatory now opens on a sentence: "Nothing is running. 4 runs are waiting
for review." and a **Review the newest** button. Pick a repository and the line counts
only that repository.

Benchmarks and demos no longer count as waiting. A run typed "Demos & benchmarks" gets a
muted "Benchmark or demo" label and its own count in Outcomes. You can still give it a
verdict, and changing its type puts it back on the list.

Runs are grouped by day: Today, Yesterday, Earlier. Each row says when it started, how
long it took, and how it ended in plain words: Worker finished, Check failed, Stopped at
the turn limit, Timed out, Ended with no changes.

## A review that keeps up with you

Press **Start Review** and the timer, Accept, Reject and Add note follow you down the
diff. **Open all files** opens every changed file at once. After you decide, the row
shows the result and your review time, and **Next run to review** opens the next one.
The page never moves on by itself and never starts the timer for you. If you review by
keyboard, the focus goes to the timer after Start Review, so a second Enter can't accept
anything by accident.

## Knowing when a run ends

While a run is working, the tab title says "1 running · dirtywork". When one ends while
you're somewhere else, it says "Ended:" and the task's title. There's also a switch, off
by default: **Notify me when a run finishes**. You get one browser notification per run,
and clicking it opens that run. The page looks again about five seconds after a run ends
and only tells you about an ending that stayed the same. If nothing shows up, use **Send
a test notification**. On my Mac, both Chrome's macOS notification setting and a Focus
mode were in the way. It only works while the dashboard is open in a tab.

No text is smaller than 12px now, and sizes follow your browser's text size.

## One report

`dirtywork batch` takes a list of small, independent briefs for one repository, keeps
four of them working at a time, and ends with one report:

    dirtywork batch briefs.json --repo ~/repos/site --name footer-links --verify "node --test"

A brief can bring its own check, model or limits. If any brief is wrong, nothing starts,
and each wrong one is listed by its number with its first problem. Ctrl-C stops the whole
batch and still gives you the report.

Each brief is an ordinary run in its own worktree, so you review, resume and judge it
like any other. `dirtywork runs list --batch footer-links` shows them together, and so
does the new **Batch** choice in the dashboard, which keeps Next run to review inside the
batch.

It doesn't order the briefs or merge their results. A brief that needs another's work
belongs in a later batch.

## Faster

Running briefs side by side is the point of `batch`. In a trial with four briefs, each
checked by dirtywork's full test suite, the four took 68 seconds side by side and 238
seconds one after another, all of them correct. That was on a Mac with 12 cores for
Docker and 3 CPUs and 6 GB for each run.

The dashboard got faster too. With 780 made-up runs, each refresh of the page went from
43.7 ms of browser work to 6.6 ms, and a key press in the search field from 33 ms to
between 2.7 and 5.4 ms. A long run list no longer makes the page feel slow.

## Also in 0.16.0

- `dirtywork init --agent grok` sets up Grok Build as the orchestrator.
- `dirtywork runs list --repo PATH` lists one repository's runs, and each run records its
  reasoning effort.
- The README says what to do when a run is stopped partway. Unfinished work never counts
  as accepted.
- The dashboard and the website have a tab icon.

## Try it

    pipx upgrade dirtywork        # or: pipx install dirtywork
    dirtywork dashboard --open

It's still a beta. It works on my setup, Bionic serving Qwen3.6 with Claude Code as the
orchestrator. Codex CLI and Grok Build have driven it in smaller tests, and it's young
everywhere else. If it breaks on yours, tell me what happened.

Claude wrote and tested the dashboard change first, and then dirtywork 0.15.0 had a
local model rebuild it from fourteen briefs, byte for byte, in 16 runs. How that went is
the next post.
