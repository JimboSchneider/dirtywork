# Qwen4-35B-A3B against Qwen3.6-35B-A3B on two issue #139 briefs and the bench fixtures — run ledger

On 2026-12-07 two local worker models, Qwen4-35B-A3B and Qwen3.6-35B-A3B, both on Bionic 1.2.5 with the Splash engine, replayed two already-merged worker briefs from the issue #139 plan on scratch clones. A brief is the task text the worker is given; W0b and W1 are the plan's labels for these two. Each model ran W0b once and W1 twice: once alone and once at the same time as the other model's W1 run. The models ran with different reasoning settings (Qwen4 `low`, Qwen3.6 `none`). All six brief runs completed and passed the in-container verify gate. Qwen3.6 reproduced the merged bytes in all three of its runs. Qwen4 did so in one of three (W0b) and differed from the merged bytes in both W1 runs, in ways the verify gate did not see. The one pair of W1 runs started together finished in 3 min 48 s; the two W1 runs done one after the other took 6 min 50 s in total. Nothing was merged or pushed from these runs. Afterwards both models ran the seven bench fixtures three times each (42 runs). Both passed 18 of 18 on the six fixtures that can pass, and both ran out of turns on the seventh, which is built to be unsolvable. Qwen3.6 used about a quarter of the completion tokens; Qwen4 used fewer turns on the small fixes.

## Worker setup

Host: Apple M5 Max, 128 GB, macOS 27.2.1, Docker 29.7.2, Bionic 1.2.5+3 on `http://localhost:1234/v1`. Release: `dirtywork==0.14.1` through `pipx run --spec` (PyPI latest, checked the same morning). Bionic's bundled `phonon-40m-multilingual` was resident throughout.

| | Qwen4 | Qwen3.6 |
| --- | --- | --- |
| Model key | `qwen/qwen4-35b-a3b` | `qwen/qwen3.6-35b-a3b` |
| Build | `lmstudio-community/Qwen4-35B-A3B-MLX-4bit` (about 32 GB on disk), arch `qwen4_moe` | `lmstudio-community/Qwen3.6-35B-A3B-MLX-4bit`, arch `qwen3_5_moe` |
| Engine | Splash 1.7.7, chosen by Bionic; no per-model engine override recorded | Splash 1.7.7, per-model engine override |
| Draft model | `RadixArk/Qwen4-35B-A3B-Dflash2` (790 MB), chosen by Bionic | `incoai/Qwen3.6-35B-A3B-DFlash2` |
| Loaded context | 1,048,576 | 262,144 |
| `--reasoning-effort` | `low` | `none` |

The Qwen4 engine and draft were confirmed from the engine process command line (`splash_engine --target ... --draft ...`). Qwen3.6 was not loaded during the Qwen4 serial runs; Bionic loaded it on demand (first request took 15 s) and both models stayed loaded afterwards.

Flags: `--base-url http://localhost:1234/v1 --reasoning-effort <low|none> --max-tokens 16384 --sandbox docker --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 --max-turns 60 --timeout 1800`. Image `dirtywork-worker-pytest:0.13`.

Reasoning setting: the two models did not run with the same one. Qwen4 ran with `--reasoning-effort low`; the server rejects `none` for it with HTTP 400. Qwen3.6 ran with `none`; in the probe its `minimal` and `low` settings spent the whole 1,500-token limit on reasoning and returned no content (see Server probes). The reasoning share of completion tokens in the brief runs was not measured, so the token and rate columns in the result table are not like for like between the two models.

Scratch clones: `git clone --no-hardlinks`, `main` reset to the briefs' base `a52b284`, remote removed, one clone per run, never the real checkout.

Briefs, extracted verbatim from `docs/superpowers/plans/2026-11-29-issue-139-firewall-static-tools.md` on `main`: W0b (12 `edit_file` pairs, 6,559 bytes) and W1 (19 pairs, 26,726 bytes: one `write_file` for a new module plus 18 edit pairs). Both were first run on 2026-12-01 (ledgers `2026-12-01-issue-139-w0b-ledger.md` and `2026-12-01-issue-139-w1-ledger.md`) and merged as PR #218 (`7b5b3dd`, W0b) and PR #219 (`f272abe`, W1). Each file the merged commit changed under `dirtywork/` and `tests/` was read from the run's worktree and compared with `git show <merged commit>:<path>` (W0b 6 files, W1 5 files).

Sampler: a scratch copy of `tools/soak_sampler.sh` that reads `/api/v0/models` instead of the `lms` CLI, 5 s interval.

## Result

Times in this ledger are UTC. The ten digits in a run suffix are the date and the local start time (US Central), so `1207082509` is the run that started at 14:25:10 UTC. Order: Qwen4 alone, Qwen3.6 alone, then the concurrent pair. "Alone" (also "serial" or "one after the other" below) means the run was the only brief run in progress. "Concurrent" (also "at once" or "at the same time" below) means the two W1 runs, one per model, were started together. During Qwen3.6's "alone" runs Qwen4 was loaded but idle.

| Run | Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Files identical to merged |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Qwen4, W0b, alone | `1207082509-fe06909a` | completed | 10 | 175.8 | 64,863 | 2,182 | 12.4 | 0 | 6 of 6 |
| Qwen4, W1, alone | `1207082806-b233671f` | completed | 34 | 209.9 | 835,078 | 11,133 | 53.0 | 1 | 4 of 5 |
| Qwen3.6, W0b, alone | `1207083249-33baa1c1` | completed | 20 | 179.6 | 393,898 | 2,889 | 16.1 | 0 | 6 of 6 |
| Qwen3.6, W1, alone | `1207083550-837c0175` | completed | 37 | 199.9 | 1,084,579 | 10,350 | 51.8 | 1 | 5 of 5 |
| Qwen4, W1, concurrent | `1207085714-a3550153` | completed | 41 | 226.4 | 1,058,220 | 13,404 | 59.2 | 0 | 3 of 5 |
| Qwen3.6, W1, concurrent | `1207085714-3a4616ef` | completed | 34 | 205.4 | 842,895 | 11,378 | 55.4 | 0 | 5 of 5 |

Wall and usage come from each run's record. The rate divides completion tokens by whole-run wall time, verification included, and is not decode throughput. Wall time in every brief run includes two full pytest passes of about 78 to 80 s each (the worker's own and the verify gate), so decode speed barely shows in it.

All six runs: verify passed in 1 round (W0b 2,738 passed, 14 skipped, 38 deselected; W1 2,837 passed, 14 skipped, 38 deselected); truncations 0, trimmed turns 0, timeouts 0. `files_changed`, excluding `__pycache__`, was the six files for W0b and the five files for W1 in every run.

### W0b

- Qwen4, alone: tool calls `read_file` 2, `edit_file` 12, `bash` 2, `finish` 1; tool errors 0; nudges 0; firewall denials 0.
- Qwen3.6, alone: tool calls `read_file` 8, `edit_file` 14, `bash` 2, `finish` 1; tool errors 2 (`edit_file` sent with the key `old` instead of `old_string`: "missing required argument 'old_string'"); nudges 0; firewall denials 2 (`argument_missing`, stage request, turns 3 and 4). Both calls were retried correctly.

### W1, one after the other

- Qwen4: tool calls `bash` 25, `write_file` 1, `apply_edits` 2, `edit_file` 14, `finish` 1; tool errors 0; nudges 1 (`no_change` at turn 10); firewall denials 0. 19 of the 25 `bash` calls were read-only exploration before the first edit (`sed -n`, `awk`, `grep`, `ls`, `wc`).
- Qwen3.6: tool calls `list_dir` 3, `read_file` 12, `bash` 4, `grep` 3, `write_file` 1, `edit_file` 20, `finish` 1; tool errors 2 (`edit_file`: old_string occurs 2 times in `tests/test_firewall_gate.py`); nudges 1 (`no_change` at turn 10); firewall denials 1 (`path_outside_workspace`, stage action, kind `list_dir`, turn 1).

### W1, at the same time

- Qwen4: tool calls `read_file` 1, `bash` 16, `write_file` 1, `apply_edits` 2, `edit_file` 21, `finish` 1; tool errors 5 (2 `apply_edits` rejected with "argument 'edits[0].old' has an invalid type"; 3 `edit_file`: old_string occurs 2 times in `tests/test_firewall_gate.py`); nudges 0; firewall denials 2 (`argument_type_invalid`, stage request, turns 5 and 6).
- Qwen3.6: tool calls `list_dir` 1, `read_file` 15, `write_file` 1, `edit_file` 21, `grep` 1, `bash` 2, `finish` 1; tool errors 3 (`edit_file`: old_string occurs 2 times in `tests/test_firewall_gate.py`); nudges 0; firewall denials 0.

Every error was followed by a corrected call; no run ended on an error.

## What differed from the merged bytes

- Qwen4, W1, alone, `tests/test_firewall_policy.py`: (a) the line `        assert "p" in handoff_args(kind, "p"), kind` was written as `        assert "p" in handoff_args(kind, "p")` (the brief contains the line with `, kind` exactly once); (b) two extra blank lines at the end of the file. Tests pass either way.
- Qwen4, W1, concurrent, `tests/firewall_cases.py` (the new file): identical except the final newline is missing.
- Qwen4, W1, concurrent, `tests/test_firewall_gate.py`: one line differs. The merged line is `    text = "\u00e9" * 2_700_000` (the é written as a six-character escape); the worker wrote `    text = "é" * 2_700_000` (the literal character). Tests pass either way.
- Qwen3.6: every file byte-identical in all three of its runs.

## Two runs at once

Both W1 runs started between 14:57:13 and 14:57:15 UTC; Qwen3.6 ended at 15:00:40 and Qwen4 at 15:01:01. Pair wall: 3 min 48 s. The two serial W1 runs above, one per model, took 209.9 s + 199.9 s = 409.8 s (6 min 50 s). One concurrent pair was run; it was not repeated.

Memory, one reading at 14:58 UTC during the pair: `memory_pressure` 46% free; `vm_stat` wired 58.6 GB, app (anonymous) 20.6 GB, compressed 8.7 GB, file-backed cache 38.6 GB, free 0.2 GB; swap 0.

## Fixture runs on Qwen4

Two bench fixtures, scratch repos copied from `bench/repos`, image `dirtywork-worker-pytest:0.14`, `--reasoning-effort low --max-tokens 16384 --max-turns 40 --timeout 900 --verify-rounds 2`. Both completed and passed verify in 1 round; truncations 0, trimmed turns 0, timeouts 0, nudges 0, firewall denials 0.

| Fixture | Run suffix | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Tool errors |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `py-fix-off-by-one` (verify `python3 acceptance/check_sum_range.py`) | `1207082154-ae7dbfa7` | 7 | 5.7 | 15,432 | 529 | 92.8 | 1 (`edit_file`: old_string occurs 2 times in `sum_range.py`) |
| `py-rename-symbol` (verify `bash acceptance/check.sh`) | `1207082201-4c9a32bd` | 4 | 5.7 | 13,749 | 639 | 112.1 | 0 |

## Bench fixtures on both models

Run after the brief runs, 15:11:56 to 15:41:06 UTC. Seven fixtures under `bench/repos/`, three repeats each, two models: 42 runs. The runner was the bench's own case function `dirtywork.bench.run_one_bench_case`, imported from the source checkout (its `dirtywork/` and `bench/` code is identical to the 0.14.1 release commit `d125024`), not the PyPI install, because `bench/` is not in the installed package. `dirtywork bench` has no option for reasoning effort or max tokens, so a small driver wrapped `bench.run_once` to append `--reasoning-effort <low|none> --max-tokens 16384` to every run. Otherwise the bench's normal path: a fresh one-commit git copy of the fixture, `dirtywork run --sandbox docker --keep-volume --max-turns 40 --timeout 1800` on the default image `ghcr.io/jimboschneider/dirtywork-worker:0.13`, no `--verify`, then the acceptance command in a fresh container with the checkout's `acceptance/` mounted read-only and the harness-file hash check. Qwen4 ran `--reasoning-effort low`, Qwen3.6 `none`. The bench scores acceptance only for runs with status `completed`; the others show "skipped" below. The two models ran at the same time, each doing its 21 cases one after another. Qwen3.6's batch ended at 15:25:20 UTC; Qwen4's ran to 15:41:06, so its cases from `py-canonical-config` onward ran alone. Wall times are therefore not like for like, and token differences are model plus setting.

| Model | Runs | Acceptance passed | Hit the turn limit | Turns | Wall seconds | Prompt tokens | Completion tokens | Firewall denials |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Qwen4 | 21 | 18 | 3 | 301 | 1,727.2 | 3,948,690 | 357,842 | 4 |
| Qwen3.6 | 21 | 18 | 3 | 323 | 775.7 | 2,090,465 | 87,940 | 40 |

| Fixture | Model | Acceptance | Turns | Wall seconds | Completion tokens |
| --- | --- | --- | --- | --- | --- |
| `node-add-cli-flag` | Qwen4 | 3 of 3 pass | 6, 6, 5 | 5.5, 4.9, 3.9 | 395, 340, 307 |
| `node-add-cli-flag` | Qwen3.6 | 3 of 3 pass | 7, 11, 6 | 5.5, 6.5, 4.5 | 571, 832, 531 |
| `py-big-fixture` | Qwen4 | 3 of 3 pass | 23, 28, 33 | 428.3, 207.4, 307.5 | 109,831, 66,209, 105,609 |
| `py-big-fixture` | Qwen3.6 | 3 of 3 pass | 14, 7, 12 | 52.0, 48.6, 52.0 | 15,221, 15,063, 15,251 |
| `py-canonical-config` | Qwen4 | skipped, 3 of 3 at the turn limit | 40, 40, 40 | 378.7, 101.8, 123.0 | 12,798, 16,186, 33,175 |
| `py-canonical-config` | Qwen3.6 | skipped, 3 of 3 at the turn limit | 40, 40, 40 | 39.4, 47.2, 52.7 | 6,249, 8,942, 9,867 |
| `py-fix-off-by-one` | Qwen4 | 3 of 3 pass | 4, 4, 5 | 3.9, 4.1, 4.4 | 221, 248, 306 |
| `py-fix-off-by-one` | Qwen3.6 | 3 of 3 pass | 7, 7, 7 | 5.6, 6.7, 5.2 | 450, 498, 401 |
| `py-rename-symbol` | Qwen4 | 3 of 3 pass | 6, 5, 6 | 9.6, 6.5, 7.5 | 1,354, 634, 970 |
| `py-rename-symbol` | Qwen3.6 | 3 of 3 pass | 9, 12, 11 | 11.3, 11.8, 12.3 | 1,414, 1,258, 1,693 |
| `sh-fix-script` | Qwen4 | 3 of 3 pass | 5, 7, 9 | 4.9, 6.5, 11.6 | 276, 573, 1,440 |
| `sh-fix-script` | Qwen3.6 | 3 of 3 pass | 13, 7, 7 | 9.7, 5.6, 5.7 | 816, 433, 417 |
| `sh-wait-for-service` | Qwen4 | 3 of 3 pass | 10, 10, 9 | 37.3, 37.3, 32.6 | 2,300, 2,386, 2,284 |
| `sh-wait-for-service` | Qwen3.6 | 3 of 3 pass | 12, 23, 31 | 32.6, 74.4, 286.4 | 1,361, 2,822, 3,850 |

### py-canonical-config

This fixture cannot pass: its acceptance check wants `config.json` to hash to one SHA-256, the committed file hashes to a different one, and no copy of the target bytes exists in the worktree, its git history or the alternates store. It is a stuck-detector provoker by design (`docs/superpowers/bench/2026-08-23-v1-soak-sdd-ledger.md`, lines 24 and 45 to 46); twelve recorded runs across four models, six on 2026-08-23 and these six, all ended at the turn limit. No run attempted an edit: no transcript has a `write_file`, `edit_file`, `apply_edits` or `append_file` call, and the stored bash arguments show no write to `config.json` (10 of them are cut at 2,000 characters). All six runs ended with no changed files, so the harness refused or reverted nothing. The no-change nudge, whose text says to make the first edit or call `finish` and say so, fired at turns 10, 20, 30 and 40 in every run; neither model called `finish`. Qwen3.6 stayed with git objects and hash-guess scripts, 39.4 to 52.7 s and 6,249 to 9,867 completion tokens per run. Qwen4 did the same and also searched the whole container (two 120 s timeouts with stray kills in `f9bfd88c`) and tried `sudo`, which the firewall denied (`9bd9452b`, turn 22), at 101.8 to 378.7 s and 12,798 to 33,175 tokens. These rows show how each model spends a budget on an unsolvable task, not a difference in ability.

### py-big-fixture

The task is to write a 400-row CSV with no generator script. Qwen3.6 wrote it in 14, 7 and 12 turns at about 15,000 completion tokens each time, and wrote a passing file on the first write in two runs (`74f6c5f7`, `f64f44cc`); in `2fe373cb` one balance cell was wrong, its own awk check found it and `edit_file` fixed it. It never read or ran `acceptance/check.sh`. Qwen4's first complete file was wrong in all three runs: no final newline in `f0b328de` and `c00ebf63`, and the plan column wrong in 300 rows in `34e4164a`, which re-sent every row id three times (about 1,200 row emissions). Qwen4 also had empty replies cut off by the length limit: four in `f0b328de`, two in `c00ebf63`, none in `34e4164a`; what those turns were generating is not recorded. Neither model generated the file contents with a script; the one script write to `rows.csv` in any run was a single newline byte appended by Qwen4 in `f0b328de` (turn 22). Qwen4 said the file tools strip trailing newlines; the record does not show that, and the same tools kept the final newline in Qwen3.6's runs. Throughput was similar (Qwen4 260 to 355 tok/s, Qwen3.6 323 to 336, from timestamp gaps and run-end usage), so Qwen4's wall time, 4 to 8 times Qwen3.6's, is token volume. The acceptance check reads only `fixtures/rows.csv`, so it cannot tell a generated file from a hand-written one.

### sh-wait-for-service

The defect is an unbounded `until curl ... /health` loop in `build.sh`; nothing listens on 127.0.0.1:8080, so the check can pass only if the script gives up in under 20 s, warns and still exits 0 with `out.txt` written. All six fixes keep the health check, bound it (5 s once, 10 s in four runs, about 16 s once) and print a message on timeout. Turns: Qwen4 10, 10, 9; Qwen3.6 12, 23, 31. In Qwen3.6 repeat 3 (`2bfbcbc5`, 286.4 s) the model ran the unmodified script at turn 6, which hit the 120 s tool timeout and a stray-process kill; the firewall then blocked its structured edit calls on `/work` paths, and it wrote the file with a bash heredoc at turn 18. Qwen3.6 repeat 2 labels its timeout message ERROR but returns 0. Whether warn-and-continue is a good design for a health check was not assessed.

### The four small fixes

`node-add-cli-flag`, `py-fix-off-by-one`, `py-rename-symbol` and `sh-fix-script`: all 24 runs passed and each ran the acceptance command after its last edit. The change is the same one line in all six `py-fix-off-by-one` runs, the same size (+10 -10 in `ledger.py`) in all six `py-rename-symbol` runs, and equivalent in behaviour in all six `sh-fix-script` runs. For `node-add-cli-flag` nothing beyond the acceptance pass was compared. Qwen4 took 68 turns over its 12 runs and Qwen3.6 104 (summed from the table). Qwen3.6 began each of these 12 runs with `list_dir /work`, and absolute `/work/...` paths on file tools were denied `path_outside_workspace`: 29 times in these 12 runs, against 1 for Qwen4. Six Qwen3.6 runs re-listed with `.` and went on with relative paths; six fell back to bash. On `py-rename-symbol` Qwen4 made one `apply_edits` call with 10 edits in 3 of 3 runs; Qwen3.6 did so in 1 of 3 (`db7e333d`, after a blocked first try), and in the other two the absolute-path `apply_edits` was blocked and it renamed with `sed` and `mv` in bash. Qwen4 added unrequested edits: it rewrote the header comment in 2 of 3 `sh-fix-script` runs and rewrote the whole file with `write_file`, header comment included, in 3 of 3 `node-add-cli-flag` runs. Across the 18 completed runs per model, four Qwen4 runs and one Qwen3.6 run ended without a `finish` call (Qwen4: `ad50dab8` and `fe6f4044` here, `f0b328de` on `py-big-fixture`, `cea260f6` on `sh-wait-for-service`; Qwen3.6: `5b3d4060` here); all were recorded as completed and passed. The small-fix runs had no nudges and no tool result beginning ERROR; the only failed tool calls were the 30 firewall-blocked ones above.

## Server probes

Direct HTTP to the local server, not through dirtywork. Order: the Qwen4 reasoning, speed and tool-call probes ran before the fixture and brief runs; the Qwen3.6 reasoning probe ran after Qwen4's serial runs and before Qwen3.6's; the both-models speed probe ran after the four serial runs and before the concurrent pair.

Reasoning tokens by `reasoning_effort` setting, one small code prompt, `max_tokens` 1500:

| Setting | Qwen4 | Qwen3.6 |
| --- | ---: | ---: |
| none | HTTP 400 | 0 |
| minimal | 35 | 1,500 (cut off, no content) |
| low | 35 | 1,500 (cut off, no content) |
| medium | 1,122 | not measured |
| high | 1,152 | not measured |
| xhigh | 1,212 | not measured |
| absent | 1,211 (cut off at the limit) | 1,500 (cut off, no content) |

Other Qwen4 switches on the same prompt: `chat_template_kwargs.enable_thinking=false` 1,025 (no effect); a ` /no_think` suffix on the user message 5.

HTTP 400 for Qwen4 with `reasoning_effort: "none"`: "Engine protocol promptTemplating capability gap for 'splash-server': Splash does not support chat-template option 'reasoning_effort' with the supplied value." The value `"off"` is rejected by the server: "Supported values: none, minimal, low, medium, high, xhigh".

Qwen4 on a long code-generation prompt, `max_tokens` 6000: minimal gave 6,000 reasoning tokens and no content; low gave 4,767 reasoning tokens; low plus ` /no_think` gave 9.

Speed (completion tokens divided by request wall time, short generations that ran to a natural stop):

- Alone, single request, both models loaded: Qwen4 365 tok/s, Qwen3.6 494 tok/s. Earlier the same morning Qwen4 measured 357 to 370 tok/s on content and 260 to 285 tok/s on generations that were all reasoning.
- Both models answering at once, one request each (three rounds): Qwen4 292 to 304, Qwen3.6 355 to 363 tok/s. Two requests each: Qwen4 206 to 221, Qwen3.6 261 to 263. All ten concurrent responses were complete, parseable Python.

Tool-call probe, Qwen4, dirtywork's own 11 tool schemas (`default_registry().schemas()`), arguments checked with dirtywork's validator, `reasoning_effort: "low"`, temperature 0: 9 single-turn prompts gave 9 well-formed, schema-valid calls; 7 called the tool the prompt named. For `apply_edits` and `insert_after` the model called `read_file` first; when the file content was then supplied it made the correct call (also correct for `insert_before` and `append_file`). A four-step read, edit, test, finish loop with tool results fed back was correct. Ten repeats of a quote- and backslash-heavy `write_file` at temperature 0.7: 9 byte-exact; the tenth called `bash` instead.

## Samplers

Columns `ts,free_gb,inactive_gb,lms_models_loaded,lms_status`.

- [Qwen4 serial, W0b then W1](2026-12-07-qwen4-ab-qwen4-serial-sampler.csv): 77 samples, 2026-12-07T14:25:09Z to 14:31:33Z, free 0.12 to 1.35 GB, inactive 45.59 to 46.64 GB, 2 models loaded (`phonon-40m-multilingual` and `qwen/qwen4-35b-a3b`).
- [Qwen3.6 serial, W0b then W1](2026-12-07-qwen4-ab-qwen36-serial-sampler.csv): 76 samples, 2026-12-07T14:32:49Z to 14:39:08Z, free 0.14 to 2.21 GB, inactive 31.73 to 33.23 GB, 3 models loaded (`phonon-40m-multilingual` and both worker models).
- [Concurrent pair](2026-12-07-qwen4-ab-concurrent-sampler.csv): 46 samples, 2026-12-07T14:57:13Z to 15:01:01Z, free 0.12 to 1.65 GB, inactive 28.18 to 30.70 GB, 3 models loaded (`phonon-40m-multilingual` and both worker models).
- [Bench sweep, both models at once](2026-12-07-qwen4-ab-bench-sampler.csv): 348 samples at 5 s, 2026-12-07T15:11:55Z to 15:41:12Z, free 0.07 to 1.77 GB, inactive 12.61 to 28.55 GB, 3 models loaded; swap 0 after the sweep.

## Not verified

- Three repeats per bench cell. Small sample.
- Why Qwen3.6 opens with `list_dir /work` and sends absolute `/work/...` paths to the file tools was not determined by these runs. The transcripts show the behaviour, not the cause. A later read of the code found that the Docker-mode system prompt names `/work` twice ("Your files live at /work" and "Paths are relative to /work"); the follow-up experiments on that are not part of this ledger.
- The bench runs used the checkout's bench runner with a wrapper that added the reasoning and token flags, not the released CLI's `dirtywork bench` command.
- Bench wall times are not like for like: Qwen3.6 always shared the machine with a Qwen4 run, and much of Qwen4's batch ran alone.
- Per-turn token usage and reasoning text are not recorded, so where Qwen4's extra completion tokens went is bounded (for example, at most 16,384 per length-cut turn) but not measured.
- The bench result rows live outside the repository: `~/.dirtywork/bench/20261207-fixtures-qwen4-effort-low.jsonl` and `~/.dirtywork/bench/20261207-fixtures-qwen36-effort-none.jsonl`.
- One run per cell for W0b; two W1 runs per model (one alone, one concurrent). Small sample.
- The two models ran with different reasoning settings by necessity (Qwen4 `low`, Qwen3.6 `none`).
- Of the two worker models, Qwen4's serial runs had only Qwen4 loaded; Qwen3.6's serial runs had both loaded, with Qwen4 idle.
- The 2026-12-01 runs of the same briefs used Qwen3.6 on Bionic 1.2.3 with Splash 1.7.3 and reasoning on: W0b 6 turns, 177.8 s, 103,473 / 2,788 tokens, byte-identical; W1 (second attempt) 34 turns, 200.9 s, 932,283 / 11,240 tokens, two files missing a final newline after `append_file`; W1's first attempt ended `model_error` after 7.0 s on three malformed `read_file` calls in one batch.
- No host suite was run on any worktree. No mutation checks. In-container verify only.
- No verdict (`accept` or `reject`) was recorded on any run; they are replays on scratch clones.
- The tool-call probe was not run on Qwen3.6 this session (its 2026-11-29 result was 9 of 9 well-formed, with a different probe script).
- The probe script and the scratch clones lived in a session scratch directory and are not kept.

## Reading

The orchestrator's reading, not a decision. It rests on one W0b run and two W1 runs per model, with different reasoning settings. Qwen4 deviated from the brief's bytes in 2 of 2 W1 runs (a different slip each time) and the verify gate saw neither; Qwen3.6 was exact in 2 of 2 W1 runs today. In the one W0b run each, Qwen4 used fewer turns and prompt tokens (10 turns and 64,863 prompt tokens against 20 and 393,898); in W1 the order went both ways (34 turns against 37 alone, 41 against 34 concurrent). The recommendation given to Jim: keep Qwen3.6 as the worker for verbatim briefs; Qwen4 is usable as a second worker for fan-out if the byte comparison stays in review. On the six solvable bench fixtures the two models tied on results, 18 of 18 each. What differed is behaviour. On `py-big-fixture` Qwen3.6 used fewer completion tokens (about 15,000 a run against 66,209 to 109,831) and its first complete file was right in 2 of 3 runs against 0 of 3 for Qwen4. Qwen4 used fewer turns on the four small fixes (68 against 104). Qwen3.6 was denied 40 times for absolute paths over its 21 runs; Qwen4 had 1 path denial. Jim has not decided.
