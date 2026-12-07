# Issue #225 — worker prompt path rule: plan

> **For agentic workers:** this plan is executed by the released `dirtywork` with a local worker model, per the repository's dogfood rule. The task below is one worker brief, reproduced verbatim in a fenced block. Claude generated the brief from a dry run, reviews the produced branch byte for byte, and writes the docs.

**Goal:** replace the one path-rule line in `build_system_prompt`, which in the P4 sweep took `qwen/qwen3.6-35b-a3b` in Docker mode from 40 path denials to 0 on the bench fixtures (other workers not measured), and pin the line with two tests.

**Spec:** `docs/superpowers/specs/2026-12-07-issue-225-worker-prompt-path-rule-design.md`. **Issue:** [issue #225](https://github.com/JimboSchneider/dirtywork/issues/225).

**Base commit:** `f6472e6` (`main`, after PR #224).

**Scope:** the worker changes only `dirtywork/__main__.py` and `tests/test_main.py`. Claude writes the ledger after the run. There is no changelog step: no CHANGELOG file exists at `f6472e6`.

## Preconditions

- The main checkout `/Users/jimschneider/repos/dirtywork` is fast-forwarded to `f6472e6`, and `git status` is empty.
- The model `qwen/qwen3.6-35b-a3b` is loaded on Bionic, served at `http://localhost:1234/v1`, and no other run or sweep is in progress.
- For the after-sweep, `qwen/qwen4-35b-a3b` is loaded on Bionic as well.
- The image `dirtywork-worker-pytest:0.14` exists (`docker image ls dirtywork-worker-pytest`).
- PyPI latest was 0.14.1 when this plan was written. Check it before running; if a newer release exists, use it and say so in the ledger.
- Never merge a PR or cut a release without Jim's explicit per-action go-ahead.

## Dry run

Done on 2026-12-07 in scratch clones at base `f6472e6`, before the brief was generated.

- Red: with only the two new tests applied, both fail for the right reason. The relative-form test fails because `Paths are relative to` is still in the prompt. The tool-list test fails on `assert len(lines) == 1` (`assert 0 == 1`) because no line starts with `- File tools (`. Of the five tests selected with `-k build_system_prompt`, 2 failed and the three existing ones passed.
- Green: with the change applied, the five prompt tests pass (5 passed, 150 deselected).
- Host suite: before `3049 passed, 9 skipped, 38 deselected in 144.37s`; after `3051 passed, 9 skipped, 38 deselected in 141.54s`.
- In-container suite (`dirtywork-worker-pytest:0.14`, Python 3.11), after: `3031 passed, 29 skipped, 38 deselected in 84.55s`. No in-container base count was measured. The container skips 29 and the host 9; 20 of the container's skips are case-sensitive-volume skips (6 in `tests/test_guardrails_paths.py`, 14 in `tests/test_runner.py`) and 1 is `docker daemon not available`.
- The registry order matched the spec: read_file, write_file, append_file, edit_file, apply_edits, insert_before, insert_after, list_dir, grep have a `path` property; bash and finish do not.
- The brief (2 edit pairs, 3279 bytes) was generated from the same edit pairs as the dry-run change and replayed on a fresh clone; the result was byte-identical to the dry-run diff. Pair 1 is line 98; pair 2 (lines 1056-1059) ends on the real line `def test_main_bad_repo_exits_2(...)`. Neither side of either pair ends on a blank line. The brief contains no tool-call markup (grep count 0).

## Task W1: the path rule and its two tests

- [x] Dry-run the exact edits on a scratch clone: red on base, green with the change (done, above).
- [x] Launch the brief below verbatim through the released dirtywork with the metrics sampler active.
- [x] Review the worker's two files against the dry-run tree; run the full suite on the host.
- [x] Run the after-sweep and write the ledger.
- [x] Open a PR that closes issue #225 (Jim's go given 2026-12-07).

## Brief W1

The brief is reproduced verbatim from `/private/tmp/claude-501/s/578456875615/scratchpad/issue225/brief.txt` (3279 bytes). The fence is seven backticks because the brief contains five-backtick fences of its own. Save the text between the fences to `brief-225-w1.txt`.

```````text
Issue #225: with the Docker-mode path rule ("Paths are relative to /work.") in the system prompt, the Qwen3.6 worker sent absolute `/work/...` paths to file tools, which the firewall denies. Replace that one rule line in `build_system_prompt` with a rule that names the nine path-taking file tools and shows the relative form, and pin it with two tests in `tests/test_main.py`.

Touch ONLY `dirtywork/__main__.py` and `tests/test_main.py`. NEVER use write_file or append_file. Use edit_file (or apply_edits) with the exact old/new text below. Use paths relative to the working directory.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Each "old" text occurs exactly once at the base. Apply every pair.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is line 98 at the base, the path rule inside `def build_system_prompt`.

OLD:
`````text
- Paths are relative to {display_root}.
`````

NEW:
`````text
- File tools (read_file, write_file, append_file, edit_file, apply_edits, insert_before, insert_after, list_dir, grep) take paths relative to the working directory, with no leading slash: `src/app.py`, not `{display_root}/src/app.py`; `.` is the working directory itself.
`````

## PAIR 2
FILE: tests/test_main.py
KIND: edit_file
old is lines 1056-1059 at the base, the end of `test_build_system_prompt_no_context` and the start of `def test_main_bad_repo_exits_2`.

OLD:
`````text
    assert "Repository conventions" not in p


def test_main_bad_repo_exits_2(tmp_path: Path, capsys):
`````

NEW:
`````text
    assert "Repository conventions" not in p


def test_build_system_prompt_path_rule_gives_the_relative_form(tmp_path: Path):
    # issue #225: the rule must show the relative form, in both sandbox modes.
    for root in ("/work", tmp_path):
        p = build_system_prompt(root, None)
        assert "Paths are relative to" not in p
        assert "with no leading slash" in p
        assert f"`src/app.py`, not `{root}/src/app.py`" in p
        assert "take paths relative to the working directory" in p
        assert "`.` is the working directory itself" in p


def test_build_system_prompt_path_rule_names_every_path_taking_file_tool():
    from dirtywork.builtin_tools import default_registry
    expected = [s["function"]["name"] for s in default_registry().schemas()
                if "path" in s["function"]["parameters"]["properties"]]
    lines = [ln for ln in build_system_prompt("/work", None).splitlines()
             if ln.startswith("- File tools (")]
    assert len(lines) == 1
    line = lines[0]
    named = line[len("- File tools ("):line.index(")")].split(", ")
    assert named == expected


def test_main_bad_repo_exits_2(tmp_path: Path, capsys):
`````

## VERIFY
1. Prompt tests: `python3 -m pytest -q -p no:cacheprovider tests/test_main.py -k build_system_prompt` (expect `5 passed, 150 deselected`: the three existing prompt tests and the two new ones).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect inside the worker container: `3031 passed, 29 skipped, 38 deselected` (measured on the dry-run tree with the change applied).
If a count differs, report it; do not edit tests to make it match.

Then call finish.
```````

## Run

Start the sampler first, in the background (it blocks in the foreground). It appends `ts,free_gb,inactive_gb,lms_models_loaded,lms_status` every 5 seconds to the CSV and writes `<csv>.pid`:

```
cd /Users/jimschneider/repos/dirtywork
tools/soak_sampler.sh docs/superpowers/bench/2026-12-07-issue-225-w1-sampler.csv &
```

Then the run, with the brief passed from the file (released 0.14.1 through `pipx run --spec`; confirm flag spellings with `dirtywork run --help` for the release in use):

```
pipx run --spec 'dirtywork==0.14.1' dirtywork run "$(cat brief-225-w1.txt)" \
  --repo /Users/jimschneider/repos/dirtywork \
  --model qwen/qwen3.6-35b-a3b --sandbox docker \
  --image dirtywork-worker-pytest:0.14 \
  --reasoning-effort none --max-tokens 16384 \
  --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

When the run exits, on every exit path, stop the sampler:

```
tools/soak_sampler.sh docs/superpowers/bench/2026-12-07-issue-225-w1-sampler.csv --stop
```

## Review

1. Byte comparison: take `dirtywork/__main__.py` and `tests/test_main.py` from the run worktree (branch `dirtywork/<slug>`) and `cmp` each against the dry-run tree. The dry-run tree is `/private/tmp/claude-501/s/578456875615/scratchpad/issue225/dry` and its diff is `/private/tmp/claude-501/s/578456875615/scratchpad/issue225/dryrun.diff`. The run leaves its changes uncommitted, so compare the worktree, not the branch tip: `git -C <run worktree> diff f6472e6` must equal the dry-run diff. If the scratch files are gone, rebuild the tree by applying the brief's two pairs to a clean checkout of `f6472e6`. Any other touched file, any difference, or any rewritten passing test is a finding.
2. Read the run transcript for tool errors and `firewall_denial` events. Note every denial and its reason code.
3. Full suite on the host, from the scratch Python 3.12 venv recipe in the project notes: `python3 -m pytest -q -p no:cacheprovider`. Expect `3051 passed, 9 skipped, 38 deselected`. Run `git diff --check`.
4. Independently confirm the two new tests fail on the base file.

## After-sweep

Acceptance measurement for the change. It runs from the source checkout (the worker's run branch), so no release is needed. The driver lives outside the repository, at `/private/tmp/claude-501/s/578456875615/scratchpad/pathfix/driver.py`; its content is reproduced here so the step is reproducible. It runs the bench's own case runner for one model and appends `--reasoning-effort` and `--max-tokens 16384` to each run, because `dirtywork bench` cannot pass them. It takes `DW_CHECKOUT` from the environment and arguments `<model> <effort> <repeats> <out.jsonl>`.

```python
"""driver.py <model> <effort> <repeats> <out.jsonl> : the bench's own case runner, one model,
with --reasoning-effort and --max-tokens appended to each run (the bench CLI cannot pass them)."""
import json, sys, time
import os; sys.path.insert(0, os.environ["DW_CHECKOUT"])
import dirtywork.__main__  # noqa: F401,E402  (bench.run_once imports it lazily)
import dirtywork.bench as bench  # noqa: E402

model, effort, repeats, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
_orig = bench.run_once
bench.run_once = lambda argv: _orig(list(argv) + ["--reasoning-effort", effort, "--max-tokens", "16384"])
stamp = time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())
with open(out, "a", encoding="utf-8") as fh:
    for task in bench.available_tasks():
        for rep in range(1, repeats + 1):
            row = bench.run_one_bench_case(model, task, rep, provider=None,
                                           base_url="http://localhost:1234/v1", stamp=stamp,
                                           max_turns=40, timeout=1800)
            row["reasoning_effort"] = effort
            fh.write(json.dumps(row) + "\n"); fh.flush()
            print(time.strftime("%H:%M:%S", time.gmtime()), model, task, rep, row["status"], row["acceptance"],
                  "turns", row["turns"], "wall", row["wall_s"], file=sys.stderr, flush=True)
```

Run both models at the same time, as in the baseline, with `DW_CHECKOUT` set to the run worktree and three repeats (21 runs each). The P1 to P4 sweeps ran the driver with `python3.12` (`run.sh` and `run4.sh` beside the driver); use the same.

```
cd /Users/jimschneider/repos/dirtywork
D=/private/tmp/claude-501/s/578456875615/scratchpad/pathfix/driver.py
tools/soak_sampler.sh docs/superpowers/bench/2026-12-07-issue-225-after-sweep-sampler.csv &
DW_CHECKOUT=<run worktree> python3.12 $D qwen/qwen3.6-35b-a3b none 3 ~/.dirtywork/bench/<date>-pathfix-final-qwen36-effort-none.jsonl & Q36=$!
DW_CHECKOUT=<run worktree> python3.12 $D qwen/qwen4-35b-a3b low 3 ~/.dirtywork/bench/<date>-pathfix-final-qwen4-effort-low.jsonl & Q4=$!
wait $Q36 $Q4
tools/soak_sampler.sh docs/superpowers/bench/2026-12-07-issue-225-after-sweep-sampler.csv --stop
```

Pass rule (D6 in the spec): in the Qwen3.6 transcripts, `firewall_denial` events with `reason_code` `path_outside_workspace` number 2 or fewer (baseline 40); acceptance passes on the six solvable fixtures are 17 or 18 of 18 for each model, and any failure is read and shown not to involve a denied `/work/...` path; Qwen4's path denials do not rise above 1. Count from the transcripts, not from `run_end.firewall_denials`, which mixes reason codes. The result rows go to the `.jsonl` files above (outside the repository); the table goes to the ledger.

## Ledger

Written by Claude after the run, one new file under `docs/superpowers/bench/`: `2026-12-07-issue-225-w1-ledger.md` (use the run date), with the sampler CSV beside it. It holds:

- the per-run row: status, turns, wall, tokens, tok/s, nudges, verdict, plus the review findings from the section above;
- the sweep table in the same columns as the spec (path denials, runs with a path denial, first call absolute, total turns, wall, completion tokens, write-like bash commands, acceptance passed), one row per model, next to the baseline and P4 rows for comparison;
- the pass-rule verdict.

## Pull request

Only on Jim's explicit go-ahead. The PR closes issue #225 and must say: what the one line change is; the dry-run and host suite counts; that the worker produced the change (model, release, turns, wall) or, if it did not, that a Claude implementer was used and why; the after-sweep result against the D6 rule; a link to the ledger; and that ledger rows after this change are not prompt-for-prompt comparable with earlier ones. End the description with the attribution line the session requires.

## Fallback

If the worker's result is wrong or the verify gate fails, resume once with feedback (`pipx run --spec 'dirtywork==0.14.1' dirtywork resume <slug> --feedback "<the specific finding>"`). If that also fails, fall back to a Claude implementer and say so explicitly in the PR.

## Docs after the run

Written by Claude, not the worker. The scan at `f6472e6` found no user-facing text that quotes the rule wording and no CHANGELOG file, so the only docs are the ledger above. Historical records that mention the old wording stay untouched: `docs/superpowers/bench/2026-12-07-qwen4-vs-qwen36-ab-ledger.md` and the three older plans listed in the spec.
