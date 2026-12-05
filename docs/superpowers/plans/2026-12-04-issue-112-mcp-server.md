# dirtywork MCP server: a local stdio server for the worker — implementation plan

> **For agentic workers:** this plan is executed by the released `dirtywork` with a local worker model, per the repository's dogfood rule. Each worker brief is one task. Claude generates each brief from a dry run on a scratch clone, reviews the produced branch byte for byte, and writes the docs. Verbatim brief text is NOT in this plan yet: it is added to this file in each milestone's own docs PR, after that milestone's dry run (section "Briefs" below says why).

**Goal:** ship `dirtywork mcp`, a stdio MCP server behind an optional `dirtywork[mcp]` extra, so an MCP-capable orchestrator can start, follow, cancel and review local-worker runs with the same contract and receipts as the CLI, without loosening containment.

**Scope:** milestones M1 to M7 (issue #211 to issue #217) of issue #112, tier 2. M0 (issue #210) is this plan and its spec; it changes no code. The compatibility notes, contract text and operator docs are written by Claude, not the worker.

**Spec:** `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`

**Base commit:** `f272abe` (`main`, release 0.14.1), as read on 2026-12-04. `main` moved to `7f9b712` later that day (PR #220 and PR #221: `tests/test_runner.py` and ledgers only). Every later brief re-pins its own base and counts at its dry run.

## Global Constraints

- Python 3.11 floor (`requires-python = ">=3.11"` in `pyproject.toml`); follow each file's existing annotation style.
- The core install stays stdlib-only. `pyproject.toml` has no `dependencies` key today and must not gain one. The SDK appears only under `[project.optional-dependencies]`, and `dirtywork mcp` imports it lazily (spec section 4.7).
- The server only launches the CLI. It never calls the worker loop in-process and adds no second copy of CLI logic (spec section 4.1).
- Nothing but protocol on the server's stdout. Logs go to stderr and a file under `~/.dirtywork/`. Child processes write to files, never to a pipe the server holds.
- Containment flags (sandbox mode, network, commit permission, image, resource limits, provider, base URL) are launch arguments only and never tool inputs. A tool argument named `sandbox` or `base_url` is rejected as unknown.
- Shared rules live in one function (DRY and SOLID, per the project's standing rule): verdict checks in `record_verdict` in `dirtywork/review.py`; run status through `effective_run_status`; slug validation through `rundir.run_dir_for`; flag mapping derived from the CLI's own flag definitions. A brief that duplicates a rule is a review finding.
- Proposal, pending Jim's acceptance of suggestion s3 (spec sections 4.1 and 7): keep the protocol layer, the launch policy and the process launcher (behind an interface, so tests inject a fake child) separate. "Plain functions, no SDK imports" for the policy is this plan's own addition.
- No worker brief contains a literal tool-call marker; build any such text by concatenation and grep each brief before launch.
- Briefs stay well under the edit-pair ceiling: about 25 pairs is comfortable, about 50 is too many (the issue #139 notes). Every edit block ends on real content, not a blank line.
- The worker writes code and tests. Claude writes `docs/` prose and contract text afterwards.
- Baseline suite count at `7f9b712`, observed on GitHub CI on 2026-12-04: Ubuntu 3,030 passed and 28 skipped; macOS 3,048 passed and 10 skipped. The host count was not run. Each brief records the count at its own dry run.

## Worker setup

- Released dirtywork through `pipx run --spec 'dirtywork==<latest>'`. Check PyPI for the current release at run time; the spec was written against 0.14.1.
- Model `qwen/qwen3.6-35b-a3b` on Bionic 1.2.3 with the Splash 1.7.3 engine, served at `http://localhost:1234/v1`, as in the issue #139 plan. Confirm at run time that the server is up and what it lists.
- Docker sandbox. M1 is stdlib only and uses the usual pytest image, `dirtywork-worker-pytest:0.13` (`FROM ghcr.io/jimboschneider/dirtywork-worker:0.13` plus `python3-pytest`, per "Derived images" in `docker/README.md`).
- **From M2 on**, the verify gate must run SDK tests inside the worker container, which has no network and no `mcp` package. A derived image with the extra installed is a prerequisite, per issue #212. The maintained image has apt `python3` and `python3-venv` but no `python3-pip` in its apt list, so whether pip can run in the build is unknown until M2 builds it (spec section 6). Name and tag of that image: to be fixed in M2.
- Start the sampler first, in the background: `tools/soak_sampler.sh <csv> &` (it blocks in the foreground).

## Run recipe

```
pipx run --spec 'dirtywork==<latest>' dirtywork run "$(cat brief-112-<id>.txt)" \
  --repo /Users/jimschneider/repos/dirtywork \
  [--branch-from @<previous slug>] \
  --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 --max-tokens 16384 \
  --sandbox docker --image <worker image for this milestone> \
  --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

Write each brief's text to `brief-112-<id>.txt` first. Confirm the flag spellings against `dirtywork run --help` for the release in use; the recipe follows the issue #139 plan and has not been re-run for this feature. The `--base-url` line is needed only if the local server is not the default endpoint. For M2 onward the image is the derived image with the extra; for M1 it is `dirtywork-worker-pytest:0.13`.

## Run order and bases

Dependencies are exactly the issue lines (spec section 5).

| Milestone | Issue | Needs | Base for the worker run |
|-----------|-------|-------|-------------------------|
| M0 | issue #210 | none | docs only (this PR) |
| M1 | issue #211 | issue #210 | `main` for M1-W1; M1-W2 to M1-W5 stacked in one chain (see M1) |
| M2 | issue #212 | issue #211 | `main` after M1 merged |
| M3 | issue #213 | issue #211, issue #212 | `main` after M1 and M2 merged |
| M4 | issue #214 | issue #211, issue #212 | `main` after M1, M2 and the M3 policy briefs (M3-W1, M3-W3) merged; see below |
| M5 | issue #215 | issue #213, issue #214 | `main` after M3 and M4 merged |
| M6 | issue #216 | issue #212, issue #215 | `main` after M2 and M5 merged |
| M7 | issue #217 | issue #211 to issue #216 | `main` after all merged |

Side by side: none by default. Issue #214 depends only on issue #211 and issue #212, but M4-W1 applies the recorded-repo allowlist check, and that code is written in M3-W1 and wired to the server's launch arguments in M3-W3. So M4-W1 runs after those two briefs merge (spec section 10, question 1). M4 does not wait for M3's live run unless Jim says so. Do not run two worker runs at once on one local model server unless free RAM and the other run's state have been checked (a past contention incident produced junk output with a silent `completed`). M5 and M6 are sequential (M6 needs M5). Inside M1, the five briefs run as one stack (see M1).

Each PR merges in order after review and a green host suite. Stacked PRs: merge the first, retarget the next to `main`, then the next, per the stacked-PR recipe of the issue #137 notes. Never merge a PR or cut a release without Jim's explicit per-action go-ahead. Before any `--branch-from` run, `git status` must be empty and every asset must be committed.

## Review recipe (per run)

1. Byte comparison: compare the worker's tree on the `dirtywork/<slug>` branch against the dry-run diff for that brief. Any difference is a finding, not noise.
2. Full suite on the host, from the scratch Python 3.12 venv recipe in the project notes: `python3 -m pytest -q -p no:cacheprovider`. Compare with the counts recorded at the dry run. From M2 on, also run the SDK tests with the extra installed in that venv.
3. Mutation spot-check: break one production rule the brief claims to protect (for example, make `record_verdict` skip the timer check, or let the launcher pass a `sandbox` argument through) and confirm the new tests fail; restore it.
4. Ledger row under `docs/superpowers/bench/` (see "Ledger").
5. If the worker fails a resume-with-feedback, fall back to a Claude implementer and say so in the PR.

## Briefs

**Why no verbatim brief text yet.** The house plan reproduces each brief verbatim from a dry run. Here that is impossible for most milestones: M2 to M7 change code that does not exist until M1 and M2 merge, and line numbers, symbol names and pair counts move with every merge (the issue #139 docs already cite pre-W0b line numbers). So every milestone below is a table of proposed briefs. Each milestone's own docs PR replaces its outline with verbatim brief text: dry-run on a scratch clone of then-current `main`, generate the brief from the same edit pairs, replay it byte for byte, put line numbers next to anchors. Counts, line numbers and file lists below are proposals marked "unverified" where they are not read from the checkout.

File names below are real only where they come from the grounding reports at `f272abe`: `dirtywork/__main__.py` (`_execute`, `_write_run_json_start`, `_emit_result`, `_fail_setup`, `_fail_run`, `_add_run_flags`), `dirtywork/review.py` (`effective_run_status`, `review_eligible`, `start_review`, `record_verdict`), `dirtywork/runs.py` (`cmd_list`, `cmd_verdict`), `dirtywork/dashboard_data.py` (`RunStore.review_action`), `dirtywork/rundir.py` (`write_run_json`, `update_run_json`, `run_dir_for`), `dirtywork/resume.py` (`pid_alive`, `resolve_run_dir`), `dirtywork/runner.py` (`Runner.run`), `dirtywork/sandbox/docker.py` (`DockerSandbox`), `dirtywork/contract/machine-contract.md`, `dirtywork/contract/SKILL.md`, `dirtywork/contract/__init__.py` (`render_skill`, `dispatch`). Existing test files for these modules, checked by their import lines at `f272abe`: `tests/test_main.py` (`dirtywork.__main__`), `tests/test_contract.py` (`dirtywork.__main__`, `dirtywork.contract`), `tests/test_review_status.py` (`dirtywork.review`), `tests/test_review_timer.py` and `tests/test_runs.py` (`dirtywork.runs`, `dirtywork.rundir`), `tests/test_dashboard.py` (`RunStore`), `tests/test_rundir.py`, `tests/test_resume.py`, `tests/test_runner.py`, `tests/test_docker_sandbox.py` (`DockerSandbox`). Brief ids: M1 uses W1 to W5 in dependency order; M2 starts at W0 for infrastructure. "New" means the file does not exist at `f272abe`.

### M1: CLI groundwork (issue #211)

Fullest split; order is a proposal (spec section 9). Edit-pair counts are unknown until a dry run.

| Id | Goal | Files touched | Tests it adds | Issue acceptance it proves | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|----------------------------|-------------------|---------------------|
| M1-W1 | One status reader and shared verdict rules. `runs list` goes through `effective_run_status`; the timer, no-overwrite and eligibility checks move into `record_verdict`; `RunStore.review_action` calls the shared rules. Define what a dead run reports (status string or the `inactive` activity value; spec section 10, question 6). | `dirtywork/review.py`, `dirtywork/runs.py`, `dirtywork/dashboard_data.py`, `tests/test_runs.py` | Verdict refusals for no timer, a second different verdict, a still-running run; `runs list --json` with a dead `host_pid`; existing dashboard tests (`tests/test_dashboard.py`) unchanged; the three `tests/test_runs.py` verdict tests that pin the old no-timer behaviour (`test_cmd_verdict_records_fields`, `test_cmd_verdict_missing_ended_leaves_time_to_verdict_none`, `test_cmd_verdict_naive_ended_timestamp_assumes_utc`) change; re-check `tests/test_review_timer.py` | `runs verdict` refusals; dashboard behaves as before; `runs list --json` shows a dead run as not running | medium, about 15 pairs | machine-contract text on list status and verdict (`machine-contract.md` lines 53-57), `docs/operating.md` lines 95 and 128-132, `dirtywork/contract/SKILL.md` lines 94-98 and 120-122, all of which describe `--review-seconds` without a timer; whether that path survives is open (spec section 10, question 12) |
| M1-W2 | Note without a verdict. Add the command (proposed `runs note <slug> <text>`, spec D1). Which of the shared rules apply to a note alone is unknown (spec section 10, question 13). It writes `run.json` only. | `dirtywork/__main__.py` (runs parser), `dirtywork/runs.py`, `dirtywork/review.py` | Note recorded alone; refused on a superseded run only if the dry run or Jim confirms that rule (no source states it); nothing outside `run.json` changes | A note can be recorded without a verdict | small, about 8 pairs. Needs M1-W1 | contract text for the note command |
| M1-W3 | Run-info file. `--run-info-file PATH` on `run` and `resume` (added where `_add_run_flags` is shared, or per parser; the dry run decides), written atomically right after `_write_run_json_start`. Fields `{slug, run_dir, transcript, worktree, branch, host_pid}`. | `dirtywork/__main__.py` | File exists before the first model turn on `run` and on `resume`; includes `host_pid`; atomic write (no partial file) | Run-info file acceptance | small, about 8 pairs | contract text for the flag |
| M1-W4 | Result file. `--result-file PATH` receives the stdout JSON and the exit code, atomically, on the three emit paths (normal end, `_fail_setup`, `_fail_run`). Preflight exit 2 prints no JSON today; the brief fixes what the file holds there (spec section 10, question 5). | `dirtywork/__main__.py` | Byte equality with stdout, plus exit code, for completed, failed, interrupted and preflight-error runs; one case through `run_once`, where stdout is redirected, so the file write cannot depend on the real stdout | Result file acceptance | medium, about 12 pairs. Stacked on M1-W3 (same function) | contract text for the flag |
| M1-W5 | Signals. SIGTERM and SIGHUP handlers that work before `Runner.run`, during the loop, and after `runner.run()` returns: status `interrupted`, JSON and result file written, worktree intact, container and volume cleaned up. First settle by test the unknowns of spec section 6 (SIGINT inheritance, container exit when the host dies, exit code of an uncaught `KeyboardInterrupt`). | `dirtywork/__main__.py`, `dirtywork/runner.py`; `dirtywork/sandbox/docker.py` only if the dry run shows it is needed (unverified) | SIGTERM before the loop and during the loop: status, JSON, no container left; handler restore on exit; a SIGHUP case; handlers installed only for signals the platform has (SIGHUP is Unix-only per Python's documentation, unchecked here; what cancel means on native Windows is unknown); handlers installed and restored per `main()` call, with a `run_once` test, because `dirtywork bench` calls `main()` in-process through `run_once` in `dirtywork/__main__.py` | Signals acceptance | largest; split in two if the dry run shows more than about 25 pairs. Stacked on M1-W4 | contract text; note on the interrupt guarantee |

After all five: the existing stdout JSON contract tests must pass unchanged and no runtime dependency is added (acceptance of issue #211). Claude updates `dirtywork/contract/machine-contract.md` for the two flags, the note command and the changed verdict behaviour in the PR of the brief that changes each, as the "Claude writes after" column says. Bases (proposal): one stack. M1-W1 from `main`; M1-W2 to M1-W5 each stacked on the previous (`--branch-from @<slug>`), because W2 and W3 both edit `dirtywork/__main__.py`; merge the first, retarget the next to `main`, in order. M1's briefs wait for Jim's answer to spec section 10, question 4, and for the open M1 questions (5, 6, 12, 13).

### M2: server skeleton, read-only tools (issue #212)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Prerequisite: the derived worker image with the extra.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M2-W0 | Infrastructure: `[project.optional-dependencies] mcp`, the package entry in the explicit `packages` list, CI install of the extra in the test jobs, the wheel-smoke "no runtime dependencies" assertion, a second wheel-smoke install with the extra (issue #217 relies on it; spec section 10, D4), a derived worker image recipe. Claude builds and checks the image by hand (no network in the worker). | `pyproject.toml`, `.github/workflows/ci.yml`, `docker/` (derived-image recipe; exact file unknown) | Wheel-smoke assertion; the extra installs in CI; the wheel installs with the extra | Wheel without extra behaves as today; no runtime dependencies; prepares issue #217's wheel-smoke line | small. Claude writes it only after the worker fails a resume-with-feedback (repo `CLAUDE.md`); say so in the PR | record of import path and dependency list |
| M2-W1 | `dirtywork mcp` entry, lazy SDK import, exit 2 with an "install dirtywork[mcp]" message, stdio only, logging to stderr and a file under `~/.dirtywork/` | `dirtywork/__main__.py` (new subcommand), new server package (location unknown; spec section 10, question 10) | No-extra test of the lazy import and exit 2; stdout-purity test | Wheel without extra; stdout purity | medium | none |
| M2-W2 | Tools `dirtywork_runs_list` and `dirtywork_run_show` (diff cap about 40 KB, truncation flag, `diff.patch` path), untrusted-text labels and size bounds, the contract and skill as a prompt or resource (serve `render_skill`) | new server modules; reads through the M1 status reader | SDK test client against fixture run directories, on protocol revisions 2025-11-25 and 2026-07-28 | SDK client lists and calls tools; both revisions | medium to large; split if over about 25 pairs | contract section stub |

### M3: start, wait, cancel (issue #213)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M1 and M2.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M3-W1 | Launch policy as pure functions: repo allowlist after symlink resolution, input bounds (64,000 characters for `task` and `feedback`, slugs through `rundir.run_dir_for`, `wait_seconds` clamp), recorded-repo check for slug tools, `branch_from @<slug>` cross-repo refusal, concurrency cap over live runs in `~/.dirtywork/runs` | new policy module | Allowlist and bounds cases; cap held across two servers; stale `running` not counted | Repo outside allowlist refused; cap behaviour | medium | none |
| M3-W2 | Launcher interface and the real launcher: detached child in its own session, stdout and stderr to files in the run directory, run-info file wait, `preflight_error` on exit 2, `starting` state, flag mapping derived from the CLI's flag definitions (`resume` takes no `--sandbox`, `--repo` or `--branch-from`) | new launcher module | Fake-child tests: start, wait, completed; preflight exit 2; restart picks up a running slug | start/wait/completed; preflight exit 2; restart | large; split if needed | none |
| M3-W3 | Tools `dirtywork_run_start`, `dirtywork_resume_start`, `dirtywork_run_wait`, `dirtywork_run_cancel`; unknown-argument rejection; cancel by `host_pid` with a pid-reuse guard (unknown today; spec section 4.5); wires the recorded-repo check into the M2 `dirtywork_run_show` tool; parses `--allow-repo` and the policy flags on `dirtywork mcp`; how `run_cancel` signals a run on native Windows is unknown and must be decided before the tests run in `windows-unit` | new tool modules; the M2 server entry module and `dirtywork_run_show` | Cancel to `interrupted`, including before the runner loop; `sandbox` or `base_url` rejected; resume outside allowlist refused; `run_show` of a run outside the allowlist refused; `--allow-repo` and policy-flag parsing | Cancel and policy acceptance | medium | ledger for the live run |

Between M2 and M3, `dirtywork_run_show` is unrestricted. Whether `dirtywork_runs_list` is filtered by the allowlist is unknown (spec section 10, question 14).

Claude additionally: one live run on the maintainer's Mac through Claude Code (not a worker task), and the settled `run_wait` maximum once Claude Code's MCP docs are read.

### M4: review tools (issue #214)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M1 and M2.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M4-W1 | `dirtywork_review_start` and `dirtywork_verdict` over the shared rules in `dirtywork/review.py`: `reject` with optional note, or a note alone; `accept` and `cleanup` refused; recorded-repo allowlist check | new tool module | `accept`/`cleanup` refused; no timer refused; second different verdict refused; note alone recorded; nothing outside `run.json` changes | All five acceptance lines of issue #214 | small to medium, one brief | ledger row |

### M5: client setup and docs (issue #215)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M3 and M4.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M5-W1 | `dirtywork mcp --print-config` with the client name (claude, vscode or cursor); one `mcpServers` shape, per-client file location in the text | the server entry module from M2 | Snippet content per client | Snippet printing | small | operating guide section (`docs/operating.md`), "MCP server" section in `dirtywork/contract/machine-contract.md` listing every tool and launch-time-only flag, short section in `dirtywork/contract/SKILL.md`, MCP pointers in `docs/orchestrator-setup.md`, README requirements qualifier; user-scope config advice with the project-scope `.mcp.json` warning; the statement that the limits protect MCP-only clients and that host mode gives command execution through the task text; install paths (`pipx install 'dirtywork[mcp]'`, and `uvx --from` with extras only after it is confirmed against uv's docs, a step done before documenting it) |

Claude also tries each printed snippet in its client and records which and when. Issue #112 tier 1 (the wrapper pattern) has no text in `docs/orchestrator-setup.md` by keyword search; M5's work on `docs/orchestrator-setup.md` waits on Jim's answer to spec section 10, question 3; tier 1 is not part of M5 by default. An automated check that the contract lists every tool and flag is wanted; how is unspecified.

### M6: Windows via WSL2 (issue #216)

Verbatim brief text is added here in this milestone's docs PR, after a dry run on a scratch clone. Needs M2 and M5.

| Id | Goal | Files touched | Tests it adds | Acceptance proved | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|-------------------|-------------------|---------------------|
| M6-W1 | stderr warning when an allowed repo is under `/mnt/`; make the MCP tests run in the advisory `windows-unit` job (install the extra there; whether the SDK installs on `windows-latest` is unknown, and if it does not, issue #216's acceptance stays unmet and Jim decides) | server entry or policy module; `.github/workflows/ci.yml` | `/mnt/` warning test; protocol tests with a fake child | Windows job runs MCP tests and its per-file summary (`tools/junit_summary.py`) shows the MCP results; warning covered | small | WSL docs section (filesystem note, NAT and mirrored networking, speed as general guidance with `dirtywork bench`, `wsl.exe` bridge marked untested, call for a Windows tester) |

`windows-unit` is outside `gate`, so these tests are advisory. The outside report of the `wsl.exe` bridge is not in our control; the docs keep it untested until one arrives.

### M7: release and dogfood over MCP (issue #217)

No worker brief. These are Claude-led steps, each needing Jim's explicit go-ahead where the project rules say so:
- check that wheel-smoke is green with and without the extra on the release commit (the with-extra step lands in M2-W0);
- release with the extra published (release number and the dogfood task are unknown; spec section 10, question 2);
- drive one real roadmap task from Claude Code through the MCP tools; ledger row recording it was driven over MCP; a post if the run earns one (verify the Pages build and sitemap URLs after any `docs/` merge);
- close issue #112's second tier once this lands.

## Ledger

One file per run under `docs/superpowers/bench/`, named `<date>-issue-112-<brief id>-ledger.md` (for example `2026-12-10-issue-112-m1-w1-ledger.md`), following the issue #139 ledgers. Sampler CSV beside it. One row per attempt, columns as in the issue #139 W1 ledger:

| Run suffix | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |

M3's live Claude Code run and M7's dogfood run add a note that they were driven over MCP. No ledger file is created in M0.

## Acceptance for issue #210

| Criterion | Where it is met |
|-----------|-----------------|
| Spec and plan merged | `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md` and this plan, in the M0 docs PR. Merge needs Jim's go-ahead; not done by this change. |
| Every decision appears in the spec with its date | Spec section 2.1: the six decisions, each dated 2026-11-29. |
| Every unverified item names the milestone that settles it | Spec section 6, "Settled by" column; the four items issue #210 names (SDK import path and floor, Claude Code MCP timeouts, `uvx --from` with extras, the `wsl.exe` bridge) are listed first and map to M2, M3, M5 and M6. Two items about out-of-scope work (Tasks support, WSL on a hosted Windows runner) had no milestone in any source; the spec assigns M7 and M6 (spec section 10, D3). |
| No code changes | This change adds two files under `docs/superpowers/` and touches nothing else. |

Also recorded, as issue #210 asks: the narrowing of issue #112's tool set (no `runs clean`) and the start-then-wait design, in spec section 2.2 and 4.4.
