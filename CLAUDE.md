# dirtywork — working rules for Claude

## Checks

`bash scripts/check.sh` runs the unit suite and the dashboard tests, the same as
CI. It takes a few minutes and needs no model and no Docker. On Python 3.14 one
test in `tests/test_result_file.py` fails; use `PYTHON=python3.12` there.

## Dogfood rule: dirtywork builds dirtywork

Every code change to this repo (roadmap items, features, fixes) is implemented
by running the **latest released** dirtywork from PyPI against this checkout,
with a **local worker model**. Claude's job is planner, brief-writer and
reviewer — not implementer. Do not have Claude or Claude subagents edit the
code directly by default.

Why: the product's proof is its receipts — scoreboard rows, ledger entries,
blog posts, metrics — and those only exist when dirtywork does the work.
Claude-implemented changes produce none of that.

### Invocation

Run the release, not the checkout (`pipx run --spec`, not a stale pipx
install; check the current PyPI version first):

```
pipx run --spec 'dirtywork==<latest>' dirtywork run "<task>" \
  --repo /Users/jimschneider/repos/dirtywork \
  --model qwen/qwen3.6-35b-a3b --reasoning-effort none --max-tokens 16384 \
  --sandbox docker \
  --image dirtywork-worker-pytest:<X.Y> \
  --verify "python3 -m pytest -q -p no:cacheprovider && node --test tests/dashboard_*.test.cjs" \
  --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

- Worker: `qwen/qwen3.6-35b-a3b` via Bionic (`http://localhost:1234/v1`);
  `mistralai/devstral-small-2-2512` as the second worker for fan-out.
- Image: the maintained worker image ships without pytest. Build a derived
  image (`FROM ghcr.io/jimboschneider/dirtywork-worker:<X.Y>` +
  `python3-pytest`) per the "Derived images" section of `docker/README.md`,
  and point `--image` at it.
- Task text: short and explicit — name the files, strings and tests; weave
  in prior rulings. The worker writes code + tests; Claude writes docs after.

### Process around a run

1. Spec → plan (`docs/superpowers/specs/`, `docs/superpowers/plans/`),
   worker briefs written verbatim into the plan.
2. Metrics sampler on for every run (`tools/soak_sampler.sh`), because its
   numbers can't be collected afterwards; a per-run row (status, turns, wall,
   tokens, tok/s, nudges, verdict) goes into the ledger under
   `docs/superpowers/bench/`.
3. Claude reviews the produced `dirtywork/<slug>` branch and runs the full
   suite on the host before opening the PR.
4. Fall back to a Claude implementer only after the worker fails a
   resume-with-feedback — and say so explicitly in the PR.

### In a cloud session (`CLAUDE_CODE_REMOTE=true`)

The worker model runs on Jim's Mac, so a cloud session can't follow the dogfood
rule. It does the planning half instead:

- Write the spec, the plan, the worker briefs and the acceptance tests, all as
  text under `docs/superpowers/`. Leave the code and `tests/` alone, because
  dirtywork builds them from the briefs afterwards.
- `gh pr` and `gh issue` don't work there (GraphQL is blocked). Use
  `gh api repos/JimboSchneider/dirtywork/...`.
- If a check is wrong or something can't be reached, say so in the PR and stop.
  A workaround would hide the problem from the review.

### Risky paths

Name every change to these in the PR description's "Risky paths" section,
right under the summary, so that it gets read early:

- `dirtywork/firewall/`, `dirtywork/firewall_gate.py`, `dirtywork/sandbox/` and
  `docker/` keep the worker away from the host. A gap there can pass every test.
- `.github/workflows/`, `scripts/check.sh` and `.claude/` decide what passes and
  what gets published.
- `docs/` is the public website, specs and plans included.

### Approvals

Never merge a PR or cut a release without an explicit per-action go-ahead: a
version on PyPI can't be replaced, and a merge that touches `docs/` is live on
dirtywork.run right away.
Change the version on the website only after PyPI has the release: CI fails
otherwise (`tools/site_check.py version`). The version stands in the header of
all 14 pages, and twice more on the home page (the line under the dashboard
picture and the closing paragraph). The command for the headers is under
"After a release" in `docs/superpowers/plans/2026-12-31-site-house-style.md`;
the other two are changed by hand.
After any `docs/` merge, wait for the `Website` workflow on `main` to pass
before calling a post live: it checks the Pages build, every sitemap URL and
the stylesheet (Pages is not a PR check).

## Pull request descriptions

Fill in `.github/pull_request_template.md`, and keep it short: a reader should
get the point from the first two or three sentences.

- Open with what changed for someone using dirtywork, and why, in plain words.
  Not with checks, file lists or the story of how it was built.
- Explain any name a reader wouldn't know, or use everyday words instead.
- List only the risky paths the PR touches, not the ones it leaves alone.
- Test counts, build and review notes go last, under Details.

## Design

Before a significant change to how the website (`docs/`) or the dashboard
(`dirtywork/dashboard_assets/`) looks, read `design/DESIGN.md` (how dirtywork
is designed) and `design/BRAND.md` (what dirtywork looks and feels like).
Start a new page or screen from `design/UX_BRIEF_TEMPLATE.md`.

- The worker does not read those files. The brief carries every rule the work
  needs and names the classes and tokens to use: the website's are in
  `docs/assets/site.css` (the home page has more in its own style block), the
  dashboard's in `dirtywork/dashboard_assets/style.css`. Only what is new
  stands in the brief as an exact value.
- Run the critique loop of `design/DESIGN.md` section 10 in a real browser, at
  desktop and phone width, in dark and in light. Say under Details in the pull
  request that it was run, or that it was not and why.
- The owner chooses the visual direction. Explore, and ask.
