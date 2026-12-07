# Issue #225 — worker prompt path rule: design

Issue #225 (label `harness`). Written 2026-12-07 against `main` at `f6472e6`. Status: design proposed, backed by measurements in scratch clones; the change is not yet made in the repository; decisions D1 to D7 below are Jim's to confirm or override. Plan: `docs/superpowers/plans/2026-12-07-issue-225-worker-prompt-path-rule.md`.

## 1. Problem

`build_system_prompt` in `dirtywork/__main__.py` names the working directory twice. Line 92 reads:

```
You are a coding agent. Your files live at {display_root} -- treat it as your working directory for every tool call.
```

Line 98, in the rules list, reads:

```
- Paths are relative to {display_root}.
```

`display_root` is `DOCKER_WORKDIR` (`/work`) in Docker mode and `str(ctx.worktree)` in host mode (`dirtywork/__main__.py`, about line 988). In Docker mode the firewall denies every absolute path on a file tool (`path_outside_workspace`); the model sees `BLOCKED: path resolves outside the worktree`. Host mode allows an absolute path under the worktree root. The issue #138 spec records the Docker-mode denial as a ruling (section 9, item 2).

What the worker did: seven bench fixtures three times each (21 runs), `qwen/qwen3.6-35b-a3b` on Bionic with the Splash engine, Docker sandbox, `--reasoning-effort none --max-tokens 16384`. On the unchanged prompt there were 40 `path_outside_workspace` denials in 18 of 21 runs. In 16 runs the first call was an absolute path. After the first denial, 9 runs retried with a relative path and were not denied again. The other 9 listed `/work` in bash (`ls /work`, once `ls -la /work`), went back to `/work/...` on the file tools, and collected all 22 later denials. A substring count found 17 write-like bash commands in the sweep (an indicator, see section 2): 13 write a file through bash, which the prompt forbids, and 4 are `python3 <<` heredocs in `py-canonical-config` runs that contain no write call. `--reasoning-effort low` did not fix it (29 denials, 17 first calls absolute). `qwen/qwen4-35b-a3b` on the same prompt had 1 path denial in 21 runs.

## 2. Evidence

Every sweep: seven fixtures times three repeats, Docker sandbox, default bench image, max 40 turns, `--max-tokens 16384`, model `qwen/qwen3.6-35b-a3b`, `--reasoning-effort none` unless stated. Scratch clones at `a52b284` (docs-only commits after the 0.14.1 release `d125024`). Runner: the checkout's `dirtywork.bench.run_one_bench_case` through a small driver that appends the reasoning and max-token flags, because `dirtywork bench` cannot pass them. Three of the 21 runs per sweep are `py-canonical-config`, unsolvable by design, so 18 passes is the ceiling.

| Sweep | Change | Ran | Path denials | Runs with a path denial | First call absolute | Total turns | Wall s | Completion tokens | Write-like bash commands | Acceptance passed |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Baseline | none | alongside a Qwen4 sweep | 40 | 18 | 16 | 323 | 776 | 87,940 | 17 | 18 |
| Effort low | none, `--reasoning-effort low` | alone | 29 | 19 | 17 | 312 | 1,905 | 282,031 | not counted | 17 |
| P1 | rule line reworded, with the "is refused" sentence | three sweeps at once | 2 | 2 | 0 | 269 | 895 | 121,158 | 2 | 17 |
| P2 | P1 rule without the `{display_root}` example, and line 92 changed to "Your files are in the working directory of every tool call." | three sweeps at once | 0 | 0 | 0 | 281 | 824 | 112,880 | 2 | 17 |
| P3 | prompt unchanged; denial text for an absolute path gets a retry hint | three sweeps at once | 17 | 17 | 15 | 289 | 1,153 | 89,239 | 1 | 18 |
| P4 | the line in section 3 | alone | 0 | 0 | 0 | 268 | 573 | 126,844 | 0 | 18 |

Caveats:

- "Write-like bash commands" is a substring count over bash commands (`<<`, `sed -i`, ` > /work`, `> /tmp`, ` mv `, `tee `). It is an indicator, not an audit, and a weak one: the transcript keeps only the first 2,000 characters of a call's arguments, a longer bash command does not parse, and the count skips it. Bash calls cut that way: baseline 4, P1 40, P2 8, P3 7, P4 34, nearly all in `py-canonical-config` runs (one in P2 is not). Matching the substrings against the cut text as well gives baseline 17, P1 2, P2 2, P3 2, P4 12. The end of a cut command is not in the transcript, so the column cannot show that bash writes stopped; what the transcripts do show is that no P4 run sent a `/work` path to a file tool.
- P4 first calls: `list_dir .` in 18 runs, bash in 3 (the three `py-canonical-config` runs, as in the baseline).
- P4 turns per fixture (three repeats): node-add-cli-flag 7,6,7; py-big-fixture 14,9,11; py-canonical-config 40,40,40; py-fix-off-by-one 5,5,6; py-rename-symbol 6,6,6; sh-fix-script 6,6,7; sh-wait-for-service 17,11,13. Baseline: 7,11,6; 14,7,12; 40,40,40; 7,7,7; 9,12,11; 13,7,7; 12,23,31.
- The extra acceptance failure in P1 is `py-big-fixture` repeat 2: the check reports `FAIL: row 101 col balance: expected '333.00', got '332.99'`. That run holds one of P1's two path denials: on turn 5 `read_file` on `/tmp/rows_content.csv`, a file its own bash script had written outside the worktree, was denied, and the model then typed the rows with `write_file` and `append_file`. It is not a `/work/...` path. P1's other denial is `list_dir /work` on turn 2 of `py-canonical-config` repeat 3. The extra failure in P2 (`sh-wait-for-service` repeat 2: `build.sh` exits 1 on timeout) has no denial. With three repeats this cannot be told apart from run-to-run variation.
- Wall times are not like for like: different numbers of sweeps shared the machine.
- Baseline detail: 40 denials are 18 first denials plus 22 later ones. All 22 later ones are in the 9 runs that answered the first denial by listing `/work` in bash.
- Result rows and patches are outside the repository, in `~/.dirtywork/bench/` (`20261207-fixtures-qwen36-effort-none.jsonl` is the baseline, `20261207-fixtures-qwen36-effort-low.jsonl` the effort-low sweep, `20261207-fixtures-qwen4-effort-low.jsonl` the Qwen4 sweep; P1 to P4 are `20261207-pathfix-pN-qwen36-effort-none.jsonl` with `20261207-pathfix-pN.patch`). The baseline ledger is `docs/superpowers/bench/2026-12-07-qwen4-vs-qwen36-ab-ledger.md` (PR #224, merged as `f6472e6`).

## 3. Design

Replace line 98 with exactly this line:

```
- File tools (read_file, write_file, append_file, edit_file, apply_edits, insert_before, insert_after, list_dir, grep) take paths relative to the working directory, with no leading slash: `src/app.py`, not `{display_root}/src/app.py`; `.` is the working directory itself.
```

Nothing else in the prompt changes: line 92, the other rules, the tool schemas, `tests/fixtures/tool_schemas.json`, the denial text and the firewall stay as they are. `dirtywork/__main__.py`, `dirtywork/builtin_tools.py` and `dirtywork/firewall_gate.py` are identical between tag v0.14.1 and `f6472e6`. Five other production files differ between `a52b284`, where the sweeps ran, and `f6472e6` (`dirtywork/firewall/paths.py`, `dirtywork/firewall/policy.py`, `dirtywork/guardrails.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`; 21 insertions, 7 deletions). P4 was not measured on the base tree; the after-sweep is the first measurement on it.

The nine tools named are the registry schemas that have a `path` property, in registry order. `bash` and `finish` have none.

One wording serves both modes because it states only what is true in both: file tools take a relative path, and the example substitutes the mode's own root. In Docker mode the example reads `` `src/app.py`, not `/work/src/app.py` ``; in host mode it shows the worktree path. It makes no claim about what happens to an absolute path, which differs by mode. `build_system_prompt` gets no mode parameter.

Two tests go in `tests/test_main.py`, directly after `test_build_system_prompt_no_context` (line 1054):

1. `test_build_system_prompt_path_rule_gives_the_relative_form(tmp_path)`. For each root in `("/work", tmp_path)` the prompt does not contain `Paths are relative to`, contains `with no leading slash`, contains `` `src/app.py`, not `{root}/src/app.py` `` with the root filled in, contains `take paths relative to the working directory`, and contains the clause "`.` is the working directory itself". It pins that the old wording is gone and the relative form is shown, in both modes.
2. `test_build_system_prompt_path_rule_names_every_path_taking_file_tool()`. The tool names inside the parentheses of the line that starts `- File tools (` equal, in order, the names of the registry schemas that have a `path` property; exactly one line starts that way (asserted with `len(lines) == 1`). It guards the hand-written list against drift when a tool is added or a `path` parameter is removed.

The three existing prompt tests (lines 1045, 1054, 1895) do not quote the rule wording and keep passing.

## 4. Decisions taken that Jim may want to override

1. **D1: one wording for both modes; no mode parameter.** P1 ended with "A file-tool path that starts with `/` is refused." That sentence is untrue in host mode, where an absolute path under the worktree is allowed. P4 without it did at least as well (0 denials, 18 passes). The alternative, a mode-specific prompt, adds a parameter and a second wording to test for no measured gain.
2. **D2: line 92 still names the display root.** P2 removed it and also reached 0 denials. The reasons to keep it are not measured: a model may want the absolute location for bash commands, and a model with no absolute string to copy may invent another one. Dropping it would save one sentence and risks a new failure.
3. **D3: tool schemas and `tests/fixtures/tool_schemas.json` are not touched.** Three of the nine have a `path` description today: `read_file` ("Path relative to worktree root") and `list_dir` and `grep` ("Default '.'"); only the `read_file` one says the path is relative. Changing schemas moves the frozen fixture, and the P4 result shows it is not needed for Qwen3.6 on these fixtures.
4. **D4: the denial text is not touched.** The issue #139 spec decision D5 (`BLOCKED:` wording for static denials stays) stands. P3 shows what a hint would buy: 17 denials left, because it cannot reach the first call. The P3 patch as measured breaks no test at `f6472e6` (host suite with it applied: 3049 passed, 9 skipped, 38 deselected). The first version of issue #225 said it breaks `test_gate_forced_deny_benign_call_never_reaches_implementation`; that was wrong and the issue is corrected: the test forces its denial on a relative path and the hint is added only to a path that starts with `/`.
5. **D5: the firewall is not touched.** The issue #138 spec records that absolute paths are denied in Docker mode (section 9, item 2, inherited from the issue #137 spec). That item gives as its ground that the dogfood worker sends relative paths, which the baseline shows is not true of Qwen3.6 on the bench fixtures, so the ruling is Jim's to revisit; this spec keeps it. Mapping `/work/...` to the relative path would hide the habit instead of changing it.
6. **D6: pass rule for the after-sweep.** In the Qwen3.6 transcripts, `firewall_denial` events with `reason_code` `path_outside_workspace` number 2 or fewer (baseline 40). Acceptance passes on the six solvable fixtures are 17 or 18 of 18 for each model, and any failure is read and shown not to involve a denied `/work/...` path. Qwen4's path denials do not rise above 1. Count from the transcripts, not from `run_end.firewall_denials`, which mixes reason codes. Loosening the 2-or-fewer bound costs nothing in code; tightening it to 0 would fail a sweep on one denial of a path that really is outside the worktree, such as P1's `read_file /tmp/rows_content.csv`.
7. **D7: the tool list in the rule is hand-written and pinned by a test.** The alternative is to build the list in `build_system_prompt` from the registry schemas that have a `path` property (`default_registry` is already imported in `dirtywork/__main__.py`). That removes the second copy of the list and the drift test; it makes the prompt change whenever a tool gains or loses a `path` parameter, and it was not measured, although the text it produces today would be the same.

## 5. Out of scope

- A retry hint on the denial (P3), see D4.
- Accepting `/work/...` on file tools, see D5.
- Path descriptions on the tool schemas, see D3.
- Other workers and host-sandbox runs, see section 8.

## 6. Files touched

The worker changes two files:

- `dirtywork/__main__.py`: line 98 only.
- `tests/test_main.py`: two new tests inserted before `def test_main_bad_repo_exits_2` (line 1059 at the base), directly after `test_build_system_prompt_no_context`.

Claude writes, after the run: the per-run ledger and sweep table under `docs/superpowers/bench/`. No CHANGELOG exists at `f6472e6` (no changelog file anywhere in the tree), so no changelog step. A scan of `dirtywork/`, `tests/`, `bench/`, `tools/`, `docs/`, `README.md`, `docker/README.md`, `.claude/` and `.agents/` found no test, user-facing doc, blog post or snapshot that quotes the rule wording, so no user-facing text needs to change.

Records that must not change, because they describe the old wording as history:

- `docs/superpowers/bench/2026-12-07-qwen4-vs-qwen36-ab-ledger.md` (line 169, already accurate).
- `docs/superpowers/plans/2026-08-14-localagent.md` (line 1670) and `2026-08-16-sp2-docker-sandbox.md` (line 5115), which quote an earlier form ("Paths are relative to the worktree root."), and `2026-08-16-sp3-extensibility.md` (line 7672).

## 7. Acceptance

- Unit tests: the two new tests fail on the base for the right reason (the first because `Paths are relative to` is still in the prompt, the second on `assert len(lines) == 1` because no line starts with `- File tools (`) and pass with the change. `tests/test_main.py -k build_system_prompt`: 5 passed, 150 deselected.
- Full suite, dry run on a scratch clone at `f6472e6`: host before 3049 passed, 9 skipped, 38 deselected; host after 3051 passed, 9 skipped, 38 deselected; in `dirtywork-worker-pytest:0.14` (Python 3.11) after 3031 passed, 29 skipped, 38 deselected. No in-container base count was measured. The container skips 29 and the host 9; 20 of the container's skips are case-sensitive-volume skips (6 in `tests/test_guardrails_paths.py`, 14 in `tests/test_runner.py`) and 1 is `docker daemon not available`.
- The after-sweep passes the D6 rule, run from the worker's run branch with both models at once (Qwen3.6 `none`, Qwen4 `low`), as in the baseline.

## 8. Not verified

- Other workers (`qwen/qwen3-coder-next`, `mistralai/devstral-small-2-2512`) with the new wording.
- Host-sandbox runs. The wording is checked for host mode by reading and by the unit test only.
- Three repeats per fixture: pass-rate effects are not resolved at this sample size.
- That the prompt wording is the cause in a strict sense. The same prompt gave Qwen4 one denial in 21 runs. What is shown is that changing the line removes the behaviour for Qwen3.6.
- The prompt changes for every model and run, so ledger rows after the change are not prompt-for-prompt comparable with earlier ones.
- Whether a model with no absolute root string in the opening line would invent one (D2).
