# dirtywork MCP server: a local stdio server for the worker — implementation plan

> **For agentic workers:** this plan is executed by the released `dirtywork` with a local worker model, per the repository's dogfood rule. Each worker brief is one task. Claude generates each brief from a dry run on a scratch clone, reviews the produced branch byte for byte, and writes the docs. Verbatim brief text is NOT in this plan yet: it is added to this file in each milestone's own docs PR, after that milestone's dry run (section "Briefs" below says why).

**Goal:** ship `dirtywork mcp`, a stdio MCP server behind an optional `dirtywork[mcp]` extra, so an MCP-capable orchestrator can start, follow, cancel and review local-worker runs with the same contract and receipts as the CLI, without loosening containment.

**Scope:** milestones M1 to M7 (issue #211 to issue #217) of issue #112, tier 2. M0 (issue #210) is this plan and its spec; it changes no code. The compatibility notes, contract text and operator docs are written by Claude, not the worker.

**Spec:** `docs/superpowers/specs/2026-12-04-issue-112-mcp-server-design.md`

**Base commit:** `f272abe` (`main`, release 0.14.1), as read on 2026-12-04. `main` moved to `7f9b712` later that day (PR #220 and PR #221: `tests/test_runner.py` and ledgers only). Every later brief re-pins its own base and counts at its dry run. This plan was amended on 2026-12-08 after the review of PR #223 and a second review round; the line numbers those amendments cite were read at `4b80db6`.

## Global Constraints

- Python 3.11 floor (`requires-python = ">=3.11"` in `pyproject.toml`); follow each file's existing annotation style.
- The core install stays stdlib-only. `pyproject.toml` has no `dependencies` key today and must not gain one. The SDK appears only under `[project.optional-dependencies]`, and `dirtywork mcp` imports it lazily (spec section 4.7).
- The server only launches the CLI. It never calls the worker loop in-process and adds no second copy of CLI logic (spec section 4.1).
- Nothing but protocol on the server's stdout. Logs go to stderr and a file under `~/.dirtywork/`. Child processes write to files, never to a pipe the server holds.
- Launch arguments only: containment flags (sandbox mode, network, commit permission, image, resource limits, provider, base URL) are launch arguments and never tool inputs. A tool argument named `sandbox` or `base_url` is rejected as unknown.
- Passed explicitly on every launch: the server passes each containment flag explicitly. No child may get a containment setting the server did not choose.
- Resume refusal: `resume` inherits sandbox mode always and commit permission whenever the flag is absent, so `resume_start` refuses a prior run whose recorded sandbox mode differs from the server's, or whose record would resolve commit permission on (any truthy `allow_commit`) when the server has none (spec section 4.6).
- One launch record: every server-started launch has one record under `~/.dirtywork/launches` (spec section 4.5). It is the handle before a slug exists, the capacity reservation, and the home of the child's stdout, stderr, run-info and result files.
- One admission step: the policy checks that read a run record, the count, the reservation and the spawn happen in one step under one machine-wide lock. The shared lock helper takes the lock path and the wait bound as parameters.
- Review findings: a brief that adds a second pending store, takes the count outside the lock, or copies the lock code of `_run_json_lock` instead of sharing it, is a review finding.
- Shared rules live in one function (DRY and SOLID, per the project's standing rule): verdict checks in `record_verdict` in `dirtywork/review.py`; run status through `effective_run_status`; slug validation through `rundir.run_dir_for`; flag mapping derived from the CLI's own flag definitions. A brief that duplicates a rule is a review finding (one stated exception: the resume commit rule, spec section 10, question 24).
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

Side by side: none by default. Issue #214 depends only on issue #211 and issue #212, but M4-W1 applies the recorded-repo allowlist check, and that code is written in M3-W1 and wired to the server's launch arguments in M3-W3. So M4-W1 runs after those two briefs merge (spec section 10, question 1). M4 does not wait for M3's live run unless Jim says so. Do not run two worker runs at once on one local model server unless free RAM and the other run's state have been checked (a past contention incident produced junk output with a silent `completed`). The server's cap guards against the same thing, which is why spec section 4.5 makes it count launches still in preflight and reserve under a lock. M5 and M6 are sequential (M6 needs M5). Inside M1, the five briefs run as one stack (see M1).

Each PR merges in order after review and a green host suite. Stacked PRs: merge the first, retarget the next to `main`, then the next, per the stacked-PR recipe of the issue #137 notes. Never merge a PR or cut a release without Jim's explicit per-action go-ahead. Before any `--branch-from` run, `git status` must be empty and every asset must be committed.

## Review recipe (per run)

1. Byte comparison: compare the worker's tree on the `dirtywork/<slug>` branch against the dry-run diff for that brief. Any difference is a finding, not noise.
2. Full suite on the host, from the scratch Python 3.12 venv recipe in the project notes: `python3 -m pytest -q -p no:cacheprovider`. Compare with the counts recorded at the dry run. From M2 on, also run the SDK tests with the extra installed in that venv.
3. Mutation spot-check: break one production rule the brief claims to protect (for example, make `record_verdict` skip the timer check, let the launcher pass a `sandbox` argument through, make `resume_start` skip the recorded-sandbox check, or take the cap count outside the admission lock) and confirm the new tests fail; restore it.
4. Ledger row under `docs/superpowers/bench/` (see "Ledger").
5. If the worker fails a resume-with-feedback, fall back to a Claude implementer and say so in the PR.

## Briefs

**Why no verbatim brief text yet.** The house plan reproduces each brief verbatim from a dry run. Here that is impossible for most milestones: M2 to M7 change code that does not exist until M1 and M2 merge, and line numbers, symbol names and pair counts move with every merge (the issue #139 docs already cite pre-W0b line numbers). So every milestone below is a table of proposed briefs. Each milestone's own docs PR replaces its outline with verbatim brief text: dry-run on a scratch clone of then-current `main`, generate the brief from the same edit pairs, replay it byte for byte, put line numbers next to anchors. Counts, line numbers and file lists below are proposals marked "unverified" where they are not read from the checkout.

File names below are real only where they come from the grounding reports at `f272abe`: `dirtywork/__main__.py` (`_execute`, `_write_run_json_start`, `_emit_result`, `_fail_setup`, `_fail_run`, `_add_run_flags`), `dirtywork/review.py` (`effective_run_status`, `review_eligible`, `start_review`, `record_verdict`), `dirtywork/runs.py` (`cmd_list`, `cmd_verdict`), `dirtywork/dashboard_data.py` (`RunStore.review_action`), `dirtywork/rundir.py` (`write_run_json`, `update_run_json`, `run_dir_for`), `dirtywork/resume.py` (`pid_alive`, `resolve_run_dir`), `dirtywork/runner.py` (`Runner.run`), `dirtywork/sandbox/docker.py` (`DockerSandbox`), `dirtywork/contract/machine-contract.md`, `dirtywork/contract/SKILL.md`, `dirtywork/contract/__init__.py` (`render_skill`, `dispatch`). Existing test files for these modules, checked by their import lines at `f272abe`: `tests/test_main.py` (`dirtywork.__main__`), `tests/test_contract.py` (`dirtywork.__main__`, `dirtywork.contract`), `tests/test_review_status.py` (`dirtywork.review`), `tests/test_review_timer.py` and `tests/test_runs.py` (`dirtywork.runs`, `dirtywork.rundir`), `tests/test_dashboard.py` (`RunStore`), `tests/test_rundir.py`, `tests/test_resume.py`, `tests/test_runner.py`, `tests/test_docker_sandbox.py` (`DockerSandbox`). Brief ids: M1 uses W1 to W5 in dependency order; M2 starts at W0 for infrastructure. "New" means the file does not exist at `f272abe`.

### M1: CLI groundwork (issue #211)

Fullest split; order is a proposal (spec section 9). Edit-pair counts are unknown until a dry run.

| Id | Goal | Files touched | Tests it adds | Issue acceptance it proves | Size (unverified) | Claude writes after |
|----|------|---------------|---------------|----------------------------|-------------------|---------------------|
| M1-W1 | One status reader and shared verdict rules. `runs list` goes through `effective_run_status`; the timer, no-overwrite and eligibility checks move into `record_verdict`; `RunStore.review_action` calls the shared rules. Define what a dead run reports (status string or the `inactive` activity value; spec section 10, question 6). The pid-reuse guard waits on spec section 10, question 7. | `dirtywork/review.py`, `dirtywork/runs.py`, `dirtywork/dashboard_data.py`, `tests/test_runs.py` | Verdict refusals for no timer, a second different verdict, a still-running run; `runs list --json` with a dead `host_pid`; existing dashboard tests (`tests/test_dashboard.py`) unchanged; the three `tests/test_runs.py` verdict tests that pin the old no-timer behaviour (`test_cmd_verdict_records_fields`, `test_cmd_verdict_missing_ended_leaves_time_to_verdict_none`, `test_cmd_verdict_naive_ended_timestamp_assumes_utc`) change; re-check `tests/test_review_timer.py` | `runs verdict` refusals; dashboard behaves as before; `runs list --json` shows a dead run as not running | medium, about 15 pairs | machine-contract text on list status and verdict (`machine-contract.md` lines 53-57), `docs/operating.md` lines 95 and 128-132, `dirtywork/contract/SKILL.md` lines 94-98 and 120-122, all of which describe `--review-seconds` without a timer; whether that path survives is open (spec section 10, question 12) |
| M1-W2 | Note without a verdict. Add the command (proposed `runs note <slug> <text>`, spec D1). Which of the shared rules apply to a note alone is unknown (spec section 10, question 13). It writes `run.json` only. | `dirtywork/__main__.py` (runs parser), `dirtywork/runs.py`, `dirtywork/review.py` | Note recorded alone; refused on a superseded run only if the dry run or Jim confirms that rule (no source states it); nothing outside `run.json` changes | A note can be recorded without a verdict | small, about 8 pairs. Needs M1-W1 | contract text for the note command |
| M1-W3 | Run-info file. `--run-info-file PATH` on `run` and `resume` (added where `_add_run_flags` is shared, or per parser; the dry run decides), written atomically right after `_write_run_json_start`. Fields `{slug, run_dir, transcript, worktree, branch, host_pid}`. | `dirtywork/__main__.py` | File exists before the first model turn on `run` and on `resume`; includes `host_pid`; atomic write (no partial file) | Run-info file acceptance | small, about 8 pairs | contract text for the flag |
| M1-W4 | Result file. `--result-file PATH` receives the stdout JSON and the exit code, atomically, on the three emit paths (normal end, `_fail_setup`, `_fail_run`). Preflight exit 2 prints no JSON today; the brief fixes what the file holds there (spec section 10, question 5). On a preflight failure raised inside `main` (exit 2) the file must exist and hold the exit code: the server's launch states read it (spec section 4.5). Question 5 settles what else it holds, not whether it exists. An argument-parsing exit 2 happens inside `parse_args` before the flag is known and leaves no file (the server reads it as `launch_failed`). | `dirtywork/__main__.py` | Byte equality with stdout, plus exit code, for completed, failed, interrupted and preflight-error runs; one case through `run_once`, where stdout is redirected, so the file write cannot depend on the real stdout; a preflight exit 2 raised inside `main`, with `--result-file`, leaves a file holding exit code 2 | Result file acceptance | medium, about 12 pairs. Stacked on M1-W3 (same function) | contract text for the flag |
| M1-W5 | Signals. SIGTERM and SIGHUP handlers that work before `Runner.run`, during the loop, and after `runner.run()` returns: status `interrupted`, JSON and result file written, worktree intact, container and volume cleaned up. First settle by test the unknowns of spec section 6 (SIGINT inheritance, container exit when the host dies, exit code of an uncaught `KeyboardInterrupt`). What a signal does during preflight, before a slug exists, follows spec section 10, question 19; the brief waits for that answer. | `dirtywork/__main__.py`, `dirtywork/runner.py`; `dirtywork/sandbox/docker.py` only if the dry run shows it is needed (unverified) | SIGTERM before the loop and during the loop: status, JSON, no container left; handler restore on exit; a SIGHUP case; handlers installed only for signals the platform has (SIGHUP is Unix-only per Python's documentation, unchecked here; what cancel means on native Windows is unknown); handlers installed and restored per `main()` call, with a `run_once` test, because `dirtywork bench` calls `main()` in-process through `run_once` in `dirtywork/__main__.py`; the preflight-window tests (if question 19 places them here) are listed under this table | Signals acceptance | largest; split in two if the dry run shows more than about 25 pairs. Stacked on M1-W4 | contract text; note on the interrupt guarantee |

M1-W5 preflight-window tests, if question 19 places them here:
- SIGTERM before `make_slug` creates nothing; a `--branch-from` snapshot commit is the stated exception.
- Between worktree creation and `run.json` the owned worktree and branch are removed (a resume's is left alone).
- Exit code not 2 and no JSON in both windows.
- The result file is as question 5 settles.
- A `docker pull` in progress is stopped by the handler itself, since it runs in its own session (spec section 6; whether it outlives the parent is not tested). The `docker start -ai` tether is not in its own session (spec section 4.5).

After all five: the existing stdout JSON contract tests must pass unchanged and no runtime dependency is added (acceptance of issue #211). Claude updates `dirtywork/contract/machine-contract.md` for the two flags, the note command and the changed verdict behaviour in the PR of the brief that changes each, as the "Claude writes after" column says. Bases (proposal): one stack. M1-W1 from `main`; M1-W2 to M1-W5 each stacked on the previous (`--branch-from @<slug>`), because W2 and W3 both edit `dirtywork/__main__.py`; merge the first, retarget the next to `main`, in order. M1's briefs wait for Jim's answer to spec section 10, question 4, and for the open M1 questions (5, 6, 12, 13, 16, 19 and 24, the M1 parts of 7, 17 and 23, and 20 and 21 only if Jim picks the CLI option).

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
| M3-W1 | Launch policy as pure functions, one per line:<br>- repo allowlist after symlink resolution;<br>- input bounds (64,000 characters for `task` and `feedback`, slugs through `rundir.run_dir_for`, a `launch_id` through the same function against the launches directory, `wait_seconds` clamp);<br>- recorded-repo check for slug tools and for a launch record;<br>- resume containment check (recorded `sandbox` equals the server's mode; commit permission refused when the CLI's own rule, `bool(prior.get("allow_commit", False))`, would resolve it on and the server has none; a missing key is false; spec section 10, question 24);<br>- `branch_from @<slug>` cross-repo refusal;<br>- the cap's count rule (live-run rows plus pending-launch rows against the cap).<br>The lock and the launch store are not here; they are M3-W2a. | new policy module | Allowlist and bounds cases; resume containment (host-mode record against a Docker-mode policy, Docker record against a host-mode policy, `allow_commit` true without commit permission, a non-boolean truthy `allow_commit` refused, missing `allow_commit` key accepted, a record with no `sandbox` key refused); count rule (stale `running` not counted, pending launch counted, pending with a dead pid not counted, no double count once a run-info file exists) | Repo outside allowlist refused; cap counting; the resume containment lines added in review (spec section 5) | medium | none |
| M3-W2a | Launch store, launch states and admission. Store: `~/.dirtywork/launches/<launch_id>/` with `launch.json` (atomic writes; fields as spec section 4.5; written before the spawn and replaced with the pid under the admission lock), the child's stdout and stderr, and the run-info and result files, created with mode 0700 under the same rule as `ensure_runs_dir`. States: the ordered definition of spec section 4.5 (`starting`, slug reached, `preflight_error`, `launch_failed`, with the launch age bound). Admission: one machine-wide lock (helper shared with `_run_json_lock` in `dirtywork/rundir.py`, not copied, taking the lock path and the wait bound as parameters); under it, the policy checks that read a run record on a fresh read, the refusal of a second `resume_start` of the same slug, the count, the reservation and the spawn through the launcher interface; a count that applies the status reader only to `running` records. | new launch-store module; admission module; `dirtywork/rundir.py` if the shared lock helper lives there (unverified) | State, cap, failure-path and admission tests of the M3-W2a lists under this table | the cap lines and the `starting` lines added in review (spec section 5); cap held across two servers | medium to large; the dry run decides | none |
| M3-W2b | The real launcher behind the launcher interface. M3-W2b stacks on M3-W2a. Launcher: detached child in its own session; every launch-time setting passed explicitly on `run` and on `resume` (image, tmpfs sizes and provider on `resume`; sandbox mode on `run`); `task` after `--` and feedback as `--feedback=TEXT`; flag mapping derived from the CLI's flag definitions (`resume` takes no `--sandbox`, `--repo` or `--branch-from`). Reaping: one waiter per child, not a tool call, writing the exit code into `launch.json`. | new launcher module | Start-and-wait, launch-handle, failure-path and argv tests of the M3-W2b list under this table | start/wait/completed; preflight exit 2; restart; the launch-handle lines added in review (spec section 5) | medium to large; the dry run decides | none |
| M3-W3 | Tools, one per line:<br>- `dirtywork_run_start`;<br>- `dirtywork_resume_start` (returns the policy refusal for a containment mismatch and is refused at the cap);<br>- `dirtywork_run_wait` (exactly one of `slug` or `launch_id`);<br>- `dirtywork_run_cancel` (exactly one of `slug` or `launch_id`; by `host_pid` with a pid-reuse guard, unknown today, spec section 4.5; for a launch with no slug it signals the child pid in the launch record under the same guard, and a record with no pid signals nothing and returns `starting` with a reason);<br>- a pending-launch listing, if question 25 keeps a listing, in the form spec section 10, question 25 settles.<br>Also: unknown-argument rejection; the recorded-repo check wired into the M2 `dirtywork_run_show` tool; `--allow-repo` and the policy flags parsed on `dirtywork mcp`; how `run_cancel` signals a run on native Windows is unknown and must be decided before the tests run in `windows-unit`. | new tool modules; the M2 server entry module and `dirtywork_run_show` | Cancel to `interrupted`, including before the runner loop; `sandbox` or `base_url` rejected; resume outside allowlist refused; `run_show` of a run outside the allowlist refused; `--allow-repo` and policy-flag parsing; cancel by `launch_id` before a slug exists ends as `launch_failed` and frees the slot; a Docker-mode server refuses `resume_start` of a host-mode run and of a run whose record would resolve commit permission on, with nothing spawned (the host-mode-refuses-Docker case is policy-level only, in M3-W1); a `launch_id` for a repo outside the allowlist refused; a malformed `launch_id` refused; `resume_start` refused at the cap; `run_cancel` by `launch_id` on a record with no pid signals nothing and returns `starting` with a reason; the pending-launch listing, if question 25 keeps a listing | Cancel and policy acceptance; the resume containment and cancel-by-handle lines added in review (spec section 5) | medium | ledger for the live run |

M3-W2a tests, over a fake launcher in a temporary home, grouped as in spec section 8:
- Launch handle: `starting` then the slug by `launch_id`; `starting` then `preflight_error` by `launch_id`; a second launcher instance resolves a pending `launch_id`; an exited child is not reported as `starting`.
- Cap: cap 1 with one child held in preflight refuses a second start and names the pending launch; two launchers started at the same instant with cap 1, exactly one spawns, and the same for two starts inside one launcher instance; a preflight exit 2 frees the slot; a pending record with a dead pid is not counted; a second `resume_start` of the same slug while the first is in preflight is refused and names the launch (spec D16); an admission over a runs directory with many ended runs reads none of their transcripts; a lock timeout gives a distinct retryable result.
- Failure paths: a launch whose `launch.json` write fails after the spawn terminates the child and refuses the start; a record with no pid counts as pending until its age bound passes; a spawn that raises marks the record failed; a pending record older than the age bound with a live pid reads `launch_failed`, and a run-info file that appears later reads as the run.

M3-W2b tests, over a fake child in a temporary home, grouped as in spec section 8:
- Start and wait: start, wait, completed; preflight exit 2; restart picks up a running slug.
- Launch handle: child stdout and stderr land in the launch directory and nothing is created under the runs directory by the server; a start whose response is discarded, then a second launcher instance lists, waits on and cancels the launch (subject to spec section 10, question 25).
- Failure paths: instance B cancels a no-slug launch spawned by instance A while A stays idle (both report `launch_failed`, slot free); an argument-parsing exit 2 reads `launch_failed` with the stderr tail and the exit code; a child that exited is `launch_failed` once the waiter has written its exit code, whether or not its pid is reused.
- Argv: both argvs carry the server's base URL, provider, network, memory, cpus, image and tmpfs sizes where accepted, `run` also sandbox mode, and `--allow-commit` appears exactly when the server has commit permission; a `task` and a feedback that start with `-` reach the child as values; the parser-defaults test (covers nine flags only, not `--allow-commit`, `--verify` or sandbox mode) and a test that runs `_load_resume_target` on a sentinel record, with a truthy and a falsy `allow_commit` (spec section 4.6).

M3's briefs wait for Jim's answers to spec section 10, questions 7, 8, 11, 14, 15, 16, 17, 18, 20, 22, 23, 24, 25 and 26, and 21 only if Jim's answer changes the M3 count.

Between M2 and M3, `dirtywork_run_show` is unrestricted. Whether `dirtywork_runs_list` is filtered by the allowlist is unknown (spec section 10, question 14).

Claude additionally: one live run on the maintainer's Mac through Claude Code (not a worker task), and the settled `run_wait` maximum once Claude Code's MCP docs are read. In the same live run Claude compares the spawned pid with `host_pid`, times preflight, and reads `dirtywork/sandbox/docker_args.py` in full for the run-directory mount question; each result goes into spec section 6. The added acceptance lines go beyond issue #213's list until Jim rules on spec section 10, question 18.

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
