# dirtywork MCP server: a local stdio server for the worker

Issue #112 (tier 2), delivered by issue #210 (M0). Sub-issues: issue #211 to issue #217 (M1 to M7), filed 2026-12-03. Parent designs and neighbours: `2026-09-06-worker-action-firewall-design.md` (the Firewall the server must not weaken), `2026-08-26-operator-contract-init-design.md` (listed an MCP server as "later", lines 14 and 69; this spec is that later), and `2026-11-29-issue-139-firewall-static-tools-design.md` (the layout this spec follows).

Written 2026-12-04 against `main` at `f272abe` (release 0.14.1). It merges three sources. Precedence when they differ: the bodies of issue #112 and issue #210 to issue #217 (newest, 2026-12-03), then the "dirtywork MCP server plan" doc of 2026-11-29 (read against `d125024`), then the 23 review suggestions of that doc, which nobody had accepted in the doc. A suggestion counts as adopted only where an issue body carries its substance (section 7). Repo facts in section 3 were checked in the worktree at `f272abe`. PR #220 and PR #221 merged later the same day (`main` at `7f9b712`); they changed only `tests/test_runner.py` and two run ledgers, so no fact below moved. External facts (MCP spec, SDK, clients, Microsoft Learn, GitHub) come from the plan doc, were not re-checked here, and keep its "unverified" marks. Where something is unknown, the text says "unknown". Nothing in this issue changes code.

## 1. Scope

Covered: the design of `dirtywork mcp`, a stdio MCP server that lets an MCP-capable orchestrator (Claude Code, VS Code, Cursor) call local workers as tools, with the same contract and receipts as the CLI. This is the second tier of issue #112. The first tier (document the wrapper-agent pattern) is a separate piece of work; section 10 asks whether it is done.

Issue #210 (M0) delivers:
- this spec, and the matching plan at `docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`;
- the decisions of 2026-11-29 with their dates (section 2);
- the list of unverified items, each with the milestone that settles it (section 6);
- no code.

Out of scope, with the reason:
- HTTP transport (streamable HTTP). Stays a later option, for example an orchestrator in another VM.
- MCP Tasks. Not portable today (plan doc; section 4.4). Revisit later.
- Merge, commit, push and clean tools. The server stops at a branch and a worktree, where the CLI stops.
- `runs snapshot`, `runs export`, `dashboard`, `bench`, `init` as tools.
- Running WSL itself on a hosted Windows CI runner. Possible with community actions by the plan doc's account; unverified; not planned.

## 2. Decisions

### 2.1 The six decisions of 2026-11-29

All six were decided by Jim on 2026-11-29 and are listed in issue #210.

| # | Date | Decision | Rationale (plan doc) |
|---|------|----------|----------------------|
| 1 | 2026-11-29 | Built on the official MCP Python SDK, shipped as an optional `dirtywork[mcp]` extra. The core install stays stdlib-only. | The SDK tracks protocol revisions (2025-11-25 clients still exist, and 2026-07-28 changed the handshake). The core install stays dependency-free. |
| 2 | 2026-11-29 | Runs keep going when the editor or client closes. | Closing VS Code must not kill a 25-minute run halfway. The run finishes and later clients can read it. |
| 3 | 2026-11-29 | No clean tool. Deleting worktrees and branches stays a human step. | `runs clean` deletes worktrees and branches. |
| 4 | 2026-11-29 | Through MCP an agent records only reject and notes. Accept stays in the dashboard. | It backs up "nothing merges unreviewed". |
| 5 | 2026-11-29 | Repo scope defaults to the folder the client launched the server in. `--allow-repo` widens it. | None stated in the plan doc. (This spec's reading: an orchestrator reading untrusted text must not be able to point a run at any repo.) |
| 6 | 2026-11-29 | Milestones are tracked as sub-issues of issue #112. | One receipt per milestone. Filed 2026-12-03 as issue #210 to issue #217. |

### 2.2 Two recorded design points

- **Narrowing of issue #112's tool set.** Issue #112 lists `run`, `resume` and `runs show/verdict/clean`. This design drops `runs clean` (decision 3) and limits `verdict` to reject and notes (decision 4). It adds `run_wait` and `run_cancel`, and a read-only `runs list`.
- **Start-then-wait for long runs.** Issue #112's wrapper pattern is synchronous: run, wait, parse the JSON. A default run can take 30 minutes (`--timeout 1800`), so the server needs a start tool that returns at once and a wait tool that long-polls. Start-then-wait is new in this design. Section 4.4 weighs it against the alternatives.

## 3. What the repo gives today

Checked against `main` at `f272abe`. The right-hand column is the gap that issue #211 (M1) closes, where there is one. The checkout contains no MCP code (a case-insensitive search for "mcp" over `dirtywork/` and `pyproject.toml` found nothing), and the CLI entry point is `dirtywork/__main__.py`.

| Fact today | Where | Gap and what closes it |
|------------|-------|------------------------|
| `run` and `resume` print one JSON object on stdout at the end, from `_emit_result`, via `print(json.dumps(..., indent=2))`. Exit 0 only for `completed`, 1 for any other status, 2 for preflight errors. | `dirtywork/__main__.py` (`_emit_result`, `_execute`, `main`); `dirtywork/contract/machine-contract.md` | None for the shape. |
| The JSON is not written to any file. `run.json` is merge-updated with most of the same fields but lacks `usage` and `final_message`. `usage` is on the transcript's `run_end` event; `final_message` can be rebuilt from `transcript.jsonl` by `runs._final_message` (the `finish` call's `summary`, subject to the 500-character `args` cap, else the last non-empty assistant reply). No byte-for-byte copy of the stdout object exists. | `dirtywork/__main__.py` (`_execute`, `_update_run_json`); `dirtywork/runner.py` (`run_end` transcript event carries usage); `dirtywork/runs.py` (`_final_message`, the existing function to reuse, not copy) | A detached run whose launcher has exited loses the exact stdout object. M1 adds `--result-file`. |
| On exit 2 the CLI prints no JSON, only `error: ...` on stderr (`_err`). The plan doc says "or the full payload if preflight fails (exit 2, nothing created)"; that is wrong. | `dirtywork/__main__.py` (`_err`, `main`); `machine-contract.md` exit codes | The server must build its own `preflight_error` result from stderr. |
| `_execute` creates the run directory, prints `transcript: <run_dir>/transcript.jsonl` and `worktree:` to stderr, and only then calls `_write_run_json_start`. `run` and `resume` share this function. | `dirtywork/__main__.py` (`_execute`, `_write_run_json_start`); `dirtywork/rundir.py` (`create_run_dir`) | The line is not proof that `run.json` exists. M1 adds `--run-info-file`, written once `run.json` exists. |
| `run.json` at start (schema_version 2) holds status `running`, slug, repo, worktree, branch, base_commit, task, model, provider, verify settings, sandbox, image, `host_pid` (`os.getpid()`), started and more. | `dirtywork/__main__.py` (`_write_run_json_start`) | `host_pid` is the dirtywork process id, not a process group id. Nothing records a group id. |
| Only `Runner.run` catches `KeyboardInterrupt`, inside the turn loop and between turns. The result is status `interrupted` with JSON. | `dirtywork/runner.py` (`Runner.run`) | The plan's "Ctrl-C becomes a clean status" is narrow. Before the loop (preflight, docker start, run-start setup) or after `runner.run()` returns, an interrupt escapes `main()` as a traceback and leaves `run.json` at `running` with no JSON. `machine-contract.md` says Ctrl-C is not caught at main level. M1 adds signal handling that works before `Runner.run`. |
| No SIGTERM or SIGHUP handler exists. `signal` is used only in `dirtywork/procs.py` (SIGKILL of child process groups). | `dirtywork/procs.py` (`_kill_group`) | Default signal action kills the process without running cleanup, so a container and volume would remain. M1 adds handlers. |
| `run_once(argv)` calls `main(argv)` in-process with stdout and stderr redirected; `dirtywork bench` drives its cases through it, so a run is not always its own child process. | `dirtywork/__main__.py` (`run_once`); `dirtywork/bench.py` | M1-W5's handlers must be installed and restored per `main()` call and must not change a bench sweep's Ctrl-C behaviour; M1-W4's file write must not depend on real stdout. |
| Unknown: whether SIGINT reaches a detached child as `KeyboardInterrupt` (a child launched from a non-interactive shell can inherit SIGINT as ignored), whether the worker container exits on its own when the host process dies (a `docker start -ai` tether exists in `DockerSandbox`), and the exit code of an uncaught `KeyboardInterrupt`. | `dirtywork/sandbox/docker.py` | Not tested here. M1 settles them by test before the server relies on any of them. |
| `procs.run_capped` starts tool and verify commands in their own session. The `dirtywork run` process itself is not made a group leader by anything in the repo. | `dirtywork/procs.py` (`run_capped`) | The server must start each child with its own session at launch (issue #213). |
| `rundir._SLUG_RE` is `[A-Za-z0-9][A-Za-z0-9._-]*`, used with `fullmatch` in `run_dir_for`, which also rejects `.` and `..` and checks the resolved parent. The plan's rule `[A-Za-z0-9._-]` omitted the first-character rule. | `dirtywork/rundir.py` (`_SLUG_RE`, `run_dir_for`); callers in `dirtywork/runs.py`, `dirtywork/__main__.py` (`_resolve_branch_from`), `dirtywork/dashboard_data.py` | `dirtywork resume <run>` does not use this rule: `resume.resolve_run_dir` accepts a bare slug or any path. The server must apply `run_dir_for` itself before launching `resume`. |
| `MAX_FEEDBACK_CHARS = 64_000`, enforced in `_load_feedback`. There is no limit on `task` text; `_warn_task_size` is advisory. | `dirtywork/resume.py`; `dirtywork/__main__.py` (`_load_feedback`, `_warn_task_size`) | The 64,000-character cap on `task` in issue #213 is a new server-side limit. |
| `run` flags come from `_add_run_flags(resume=False)` plus `task`, `--repo`, `--branch-from`, `--sandbox`. `resume` takes `run`, `--feedback`, `--feedback-file` and `_add_run_flags(resume=True)`, whose defaults for model, provider, verify rounds and timeout, max tokens, image and tmp sizes are None so they inherit from the prior run. `resume` takes no `--sandbox`, `--repo` or `--branch-from`. | `dirtywork/__main__.py` (`_add_run_flags`, `_load_resume_target`) | Issue #213 derives the flag mapping from these definitions rather than copying them. |
| `resume` creates a new slug and run directory, reuses the prior branch and worktree, and marks the prior run `resumed_by`. A `completed` or `unchanged` run needs non-empty feedback (exit 2 otherwise). | `dirtywork/__main__.py` (`_load_resume_target`: feedback gate; `_workspace_resume`: new slug, reused branch and worktree; `_execute`: `resumed_by`) | `resume_start` returns the new slug. |
| `runs list` prints the raw `run.json` status with no liveness check, so a hard-killed run lists as `running`. `effective_run_status(data, end, run_dir)` in `review.py` does the check (via `pid_alive` in `resume.py`) but only the dashboard imports it. For a dead host it keeps status `running` and returns activity `inactive`, so "not running" must be read from the activity value. `pid_alive` uses `os.kill(pid, 0)` on POSIX and `OpenProcess` plus `GetExitCodeProcess` through `osfs.win32()` (`_pid_alive_windows`) on Windows, never `os.kill` there; neither branch checks process start time. | `dirtywork/runs.py` (`cmd_list`); `dirtywork/review.py` (`effective_run_status`, `review_eligible`); `dirtywork/resume.py` (`pid_alive`) | M1 makes `runs list` use `effective_run_status` and defines what it reports for a dead run. Pid reuse after a hard crash could make a cancel by `host_pid` hit an unrelated process; see section 4.5. |
| `record_verdict` checks only that `review_seconds` is valid. It does not require a started timer, refuse an existing verdict or check eligibility, so `runs verdict` skips all three. `RunStore.review_action` in the dashboard does the checks. `start_review` in `review.py` already refuses superseded, judged and ineligible runs. The plan doc says `verdict` "also keeps the CLI rule that a decision needs a started review timer"; that is wrong. `record_verdict` also writes the single `note` field on every verdict. | `dirtywork/review.py` (`record_verdict`, `start_review`); `dirtywork/runs.py` (`cmd_verdict`); `dirtywork/dashboard_data.py` (`RunStore.review_action`) | M1 moves the three checks into `record_verdict`. This breaks behaviour that tests pin: `tests/test_runs.py` (`test_cmd_verdict_records_fields`, `test_cmd_verdict_missing_ended_leaves_time_to_verdict_none`, `test_cmd_verdict_naive_ended_timestamp_assumes_utc`) record verdicts with no started timer or on a `running` run and expect exit 0; re-check `tests/test_review_timer.py`. Three shipped texts describe the old path and change with it: `dirtywork/contract/machine-contract.md` (lines 53-57), `docs/operating.md` (lines 95 and 128-132), `dirtywork/contract/SKILL.md` (lines 94-98 and 120-122). Whether `--review-seconds` still works without `review-start`, and whether `cleanup` needs a timer, is open (section 10, question 12). |
| CLI verdict choices are `accept`, `reject`, `cleanup` (required). No `runs note` command exists; a note is stored only with a verdict. The dashboard accepts `start`, `accept`, `reject`. | `dirtywork/__main__.py` (runs verdict parser); `dirtywork/dashboard.py` (POST handler whitelists `start`, `accept`, `reject`); `dirtywork/dashboard_data.py` (`RunStore.review_action` does not check the value) | M1 adds a way to record a note alone; the shared `record_verdict` must not rely on the caller having whitelisted the verdict value. `runs note <slug> <text>` is a proposal, not an existing command. |
| Review is metadata only: `start_review` and `record_verdict` write only `run.json`. | `dirtywork/review.py`; `dirtywork/runs.py` | None. |
| Dashboard status data lives on the `RunStore` class (cached transcript parse, activity events, elapsed time), not in free functions. There is no blocking wait facility. | `dirtywork/dashboard_data.py` (`RunStore`) | `run_wait` needs the M1 status-reader extraction, or `RunStore` itself. |
| `runs clean` removes containers, volumes, worktrees, branches and run directories. `runs snapshot` commits the worktree onto the run branch with git plumbing. `runs export` fills the worktree and `diff.patch` and updates `run.json`. | `dirtywork/runs.py` (`cmd_clean`, `cmd_snapshot`, `cmd_export`) | These stay out of the tool set. |
| `pyproject.toml` has no `dependencies` key and no `[project.optional-dependencies]` table. `requires-python` is `>=3.11`. The package list is explicit, so a new package needs adding to it. | `pyproject.toml` | M2 adds the extra and any new package. |
| `dirtywork contract` prints `machine-contract.md`. `dirtywork init --stdout` prints `render_skill(__version__)` (the skill template with a version stamp). | `dirtywork/contract/__init__.py` (`dispatch`, `render_skill`) | The MCP prompt or resource should serve `render_skill`, not the raw template. |
| CI: jobs `test`, `windows-unit` (advisory, outside `gate`), `docker-live`, `wheel-smoke`, and `gate` (needs `test`, `docker-live`, `wheel-smoke`). Each test job installs only pytest. The wheel-smoke job installs the bare wheel and checks assets, contract, init and `--version`; it does not assert the dependency list. | `.github/workflows/ci.yml` | M2 adds the extra install, the derived image and the no-runtime-dependencies assertion. |
| The maintained worker image has apt `python3` and `python3-venv` but no pytest and no `python3-pip`. Docker mode runs without network. `DEFAULT_IMAGE` is `ghcr.io/jimboschneider/dirtywork-worker:0.13`. | `docker/Dockerfile`; `docker/README.md` (derived images); `dirtywork/sandbox/docker_args.py` (`DEFAULT_IMAGE`) | M2 builds a derived image with the SDK baked in. |
| README lists Windows as "Unsupported" and says WSL2 is the way in, on one user report (2026-08-27). Its Requirements line says "stdlib only — no venv, no pip deps". | `README.md` | The plan's "supported via WSL2" is wrong. Section 4.8 uses the README's wording. The Requirements line needs a qualifier when the extra ships. |
| `--allow-commit` with `--sandbox docker` is a preflight failure ("--allow-commit requires --sandbox none (host mode): docker export carries files, not commits"), so worker commits cannot leave the container. | `dirtywork/__main__.py` (`_resolve_allow_commit`) | None. Commit permission still stays a launch argument (section 4.6), because host mode allows it. |

## 4. Design

### 4.1 Shape

The server is a thin adapter. It has three separate parts (a proposal that follows open suggestion s3 and needs Jim's acceptance; "plain functions with no SDK imports" is this spec's own addition):
- the **protocol layer**: SDK registration of tools, prompts and resources, input schemas, result shaping;
- the **launch policy**: the launch-time flags, the repo allowlist, input bounds and the concurrency cap, as plain functions with no SDK imports;
- a **process launcher** behind an interface, so tests inject a fake child and the real one spawns `dirtywork`.

It adds no second copy of CLI logic. Slug validation, input limits, the `run` and `resume` flag definitions, the verdict rules and the run-status reader each come from the one function the CLI and the dashboard already use. Where that function does not exist yet (verdict rules, run status, flag definitions as data), M1 or M3 creates it once. This is the DRY and SOLID rule of the project (suggestion s3; section 7 notes that issue bodies carry the substance only in part).

Each run is a child `dirtywork run` or `resume` process, not an in-process call. The server never touches the worker loop. Preflight, sandbox, Firewall, verify gate, watchdog and receipts are exactly what a human typing the command gets. The Firewall sits between the worker's tool-call parsing and execution inside the run; the server sits above the whole process and never sees worker tool calls, so it cannot weaken the Firewall as long as it only launches the CLI.

### 4.2 Transport

Stdio only. It is the one transport all three clients launch locally and the SDK default (plan doc, unverified), and it needs no port, auth or binding decision. The dashboard binds only to loopback; an HTTP endpoint would add a second network surface for no gain while model, repo and Docker share a machine.

Stdout is the protocol wire. The server writes nothing else to stdout: logs go to stderr and a file under `~/.dirtywork/`. A test fails if anything but protocol reaches stdout (issue #212). Children never write to the server's stdout either (section 4.5).

### 4.3 Tool set

Names are the proposals of issue #213, issue #214 and issue #212. Every tool returns structured JSON. The run payload is the CLI's stdout object, untouched. Worker-written text in any result is labelled untrusted and size-bounded (section 4.6).

| Tool | Inputs | Returns | Read-only | Ships in |
|------|--------|---------|-----------|----------|
| `dirtywork_runs_list` | optional `repo`, `active_only` | run rows read through the M1 status reader (liveness-checked status, repo field) | yes | M2 (issue #212) |
| `dirtywork_run_show` | `slug`, optional `include_diff`, `max_diff_kb` (default about 40 KB) | run summary, `run.json`, diff capped with a truncation flag and the `diff.patch` path | yes | M2 (issue #212) |
| contract and operator skill, as a prompt or resource | none | the text `dirtywork contract` and `dirtywork init --stdout` print | yes | M2 (issue #212) |
| `dirtywork_run_start` | `repo`, `task`, optional `verify`, `verify_rounds`, `verify_timeout`, `model`, `max_turns`, `timeout`, `branch_from` (including `@<slug>`) | `{slug, run_dir, transcript, worktree, branch, status: "running"}` once the run-info file appears; a `starting` state if preflight outlasts the tool budget; a `preflight_error` result with the stderr text on exit 2 | no (not destructive) | M3 (issue #213) |
| `dirtywork_resume_start` | `slug`, `feedback` (required for a completed or unchanged run), optional `model`, `verify` overrides | same shape, with the new slug | no (not destructive) | M3 (issue #213) |
| `dirtywork_run_wait` | `slug`, `wait_seconds` (default 45, clamped) | while running: status, turns, elapsed time, last few activity events. When ended: the stdout payload plus exit code, read from the result file. Sends progress notifications during the wait for clients that show them; nothing depends on them (plan doc design, not required by issue #213) | yes | M3 (issue #213) |
| `dirtywork_run_cancel` | `slug` | the run's state after a signal to `host_pid` from `run.json` | no (not destructive) | M3 (issue #213) |
| `dirtywork_review_start` | `slug` | review timer state | no (writes `run.json` only) | M4 (issue #214) |
| `dirtywork_verdict` | `slug`, `reject` with optional `note`, or a note alone | recorded verdict or note | no (writes `run.json` only) | M4 (issue #214) |

The exact input names above come from the plan doc and are proposals until M2 and M3 write them down. The returns of `dirtywork_run_cancel`, `dirtywork_review_start` and `dirtywork_verdict` are not specified in any source and are proposals of this spec. The plan doc marks `review_start` and `verdict` read-only; this spec marks them not read-only because both write `run.json` (section 10, D2). Which other `run` flags from `_add_run_flags` (`--max-tokens`, `--reasoning-effort`, `--temperature`, `--context-window`, `--stall-turns`, `--stuck-repeats`, `--keep-volume`, `--max-patch-mb`, `--max-worktree-mb`, `--max-worktree-files`, `--min-free-mb`) are tool inputs, launch arguments or not reachable is unsettled; M3 decides (section 10, question 15). `run_wait` while running reuses status, activity and elapsed data that today lives on `RunStore` in `dashboard_data.py`; M1's status-reader extraction or `RunStore` itself serves it.

Not exposed: `runs clean` (decision 3), `runs snapshot`, `runs export`, `dashboard`, `bench`, `init`, any merge, commit or push. `accept` and `cleanup` verdicts are refused (decision 4).

### 4.4 Long runs

A default run can take 30 minutes (`--timeout 1800`). Three options were weighed (plan doc):

| Option | For | Against |
|--------|-----|---------|
| One blocking tool call with progress | Simplest for callers. | Holds the agent's turn for the whole run. Depends on each client's timeout (Claude Code's is unverified here; VS Code and Cursor document none). Loses the result if the stdio connection drops. |
| MCP Tasks | The protocol's own answer. | In revision 2026-07-28 it is an opt-in extension (`io.modelcontextprotocol/tasks`) that clients must declare. The Python SDK v2 removed its experimental Tasks support (plan doc, unverified). Suggestion s10 adds that the SDK does not implement the extension yet and that Claude Code supports it from v2.1.304; no issue body carries this, so it stays unverified (section 7). |
| Start, then wait | `run_start` returns in seconds. The agent loops on `run_wait`, can start several runs in parallel, can read `run_show` mid-run. All state is on disk, so a restarted server or a new chat can pick a run up by slug. | A new pattern for callers; section 2.2. |

Choice: start, then wait. Issue #213 sets `run_wait` to long-poll with a default of 45 seconds. Its maximum is "set below Claude Code's tool-call backgrounding threshold, to be confirmed against its MCP docs". The plan doc as it stands gives "max 120" with no reason and does not mention backgrounding. The two-minute figure and the 90-second maximum come only from pending suggestions s2 and s6; issue #210 and issue #213 carry the existence of a backgrounding threshold but no number, so the maximum is open (section 10).

Revisit Tasks once the SDK and at least two of the three clients support the extension (plan doc). Suggestion s12 would reduce this to the SDK alone; open. When it happens, `run_start` could answer with a task for clients that declare the extension and keep the poll tools for the rest.

### 4.5 Lifecycle

- **Detached children.** Each run is a child `dirtywork run` or `resume` process started in its own process group or session (`start_new_session=True` is the natural spelling; the repo does not do this for `dirtywork run` itself, so the server must). Closing the editor does not kill the run.
- **Files, not pipes.** The child's stdout and stderr go to files in the run directory, never to a pipe the server holds. The server may exit while the child runs. Stdout is the protocol wire, so a pipe from a child would also be a hazard (section 4.2).
- **Identity.** The server learns the slug and paths from the M1 run-info file, not from the stderr `transcript:` line, which prints before `run.json` exists. The file holds `{slug, run_dir, transcript, worktree, branch, host_pid}` and appears before the first model turn, on `run` and `resume`.
- **Result.** The server reads the final JSON and exit code from the M1 result file, which matches stdout byte for byte.
- **Cancel.** `run_cancel` signals the `host_pid` in `run.json`, after the allowlist check on that run's repo, so it works after a server restart. The run ends `interrupted` with JSON and worktree intact only once M1 adds SIGTERM and SIGHUP handling. The plan's "only runs this server started can be cancelled" is superseded by issue #213. Pid reuse: `pid_alive` checks only that some process has the pid, so after a hard crash a cancel could hit an unrelated process. How to guard this (for example by checking the process's start time or command line before signalling) is unknown and is left to M3; section 10 lists it. How `run_cancel` signals a run on native Windows is also unknown (`os.kill` signal 0 is not usable there); decide before the tests run in `windows-unit`.
- **Concurrency cap.** `run_start` refuses past a configurable cap (default 2, issue #213), counted across every live run in `~/.dirtywork/runs`, not only this server's children, since each editor window starts its own server. "Live" uses the M1 status reader, so a stale `running` run is not counted. The message names the running slugs. Rationale from the README: LM Studio serves 4 concurrent requests per model.
- **Restart.** A server restart picks up a running slug from `run.json` and the run directory; the server holds no state of its own.

### 4.6 Policy

- **Launch-time-only flags.** Sandbox mode, network, commit permission, image, resource limits, provider and base URL are server launch arguments, never tool inputs. The orchestrator may be reading untrusted text. If `base_url` were a tool argument, an injected instruction could point a run at an outside endpoint and send it the repo; if `sandbox` were, it could ask for host mode. A tool argument named `sandbox` or `base_url` is rejected as unknown. Example launch (plan doc): `dirtywork mcp --allow-repo ~/repos/app --model qwen/qwen3-coder-next --image my-worker:0.13`.
- **Repo allowlist.** `repo` must resolve, after symlinks, inside an allowed path. With no `--allow-repo`, the folder the client launched the server in is the only allowed repo.
- **Every tool, by the run's recorded repo.** `resume_start`, `run_wait`, `run_cancel`, `run_show`, `review_start` and `verdict` take only a slug, and all runs share one store under `~/.dirtywork/runs`. Each reads `run.json` and applies the allowlist to its recorded `repo` before doing anything. `branch_from @<slug>` is refused unless that run's repo is the requested repo, because the CLI otherwise commits a `wip:` snapshot onto the source run's branch (suggestion s17; issue #213 carries the `branch_from` rule, issue #214 the review tools). Whether `dirtywork_runs_list` is filtered by the allowlist is not stated in any source (section 10, question 14). Between M2 and M3, `dirtywork_run_show` is unrestricted.
- **Input bounds.** `task` and `feedback` are capped at 64,000 characters (the CLI's feedback limit is the model; the task cap is new). Slugs are validated with `rundir.run_dir_for`, so the rule is `[A-Za-z0-9][A-Za-z0-9._-]*` with full match, not `.` or `..`. `wait_seconds` is clamped.
- **Results are untrusted text.** Diffs, activity events, `final_message`, `last_tool_result` and the verify output tail are written by the worker model or come from repo content, and land in the orchestrator's context. Each tool result labels them as untrusted data and bounds their size (issue #212).
- **What the limits do not stop.** An orchestrator that also has a shell can run `dirtywork run --sandbox none` or `dirtywork runs verdict <slug> accept` directly. The launch-time policy and the reject-only verdict protect MCP-only clients and give the client's approval prompt something precise to show. They are not a boundary against an agent with shell access (issue #215 documents this).
- **Docker-mode assumption.** These guarantees assume Docker mode. `verify` runs wherever the worker runs: in the container in Docker mode, on the host with the user's privileges under `--sandbox none`. In host mode, the docs say plainly that the orchestrator gets local command execution through the task text (issue #215). Whether `verify` becomes launch-time only in host mode (suggestion s16) is not in an issue body; section 10 lists it.
- **User-scope config.** A project `.mcp.json` is committed with the repository, so any repo can ship a server entry that sets `--sandbox none`, `--base-url` or `--allow-repo`. The docs recommend user scope for the policy flags and say a project-scope entry deserves the same review as code (issue #215).
- **Agents cannot accept.** `accept` and `cleanup` are refused. `run_show` with the diff is the natural step before a reject.

### 4.7 Packaging and setup

- `pyproject.toml` gains `[project.optional-dependencies] mcp = ["mcp>=2.3,<3"]`. The floor is unverified until M2 confirms it against the installed package. The core wheel's dependency list stays empty; today the key does not exist at all.
- `dirtywork mcp` imports the SDK lazily. Without it, exit 2 with a message that says to install `dirtywork[mcp]`.
- Install: `pipx install 'dirtywork[mcp]'`, or `uvx --from 'dirtywork[mcp]' dirtywork mcp` once confirmed against uv's docs (unverified, M5).
- `dirtywork mcp --print-config claude|vscode|cursor` prints each client's snippet. `init` still configures nothing, and the `init` skill gains a short section telling the agent to prefer the MCP tools when present.
- One config shape (`mcpServers`, `command: dirtywork`, `args: ["mcp", ...]`) covers all three clients; only the file location differs (plan doc, unverified for each client; recheck at release because VS Code's configuration is moving).
- The machine contract gains an "MCP server" section: tool names, inputs, outputs and the launch-time-only flags.
- The README Requirements line ("stdlib only — no venv, no pip deps") needs a qualifier for the extra; the Contributing sentence can stay if the extra is described as optional.
- The extra is not small. Pending suggestion s20 (PyPI metadata read 2026-11-29; open, section 7; unverified here) says `mcp` 2.3.0 pulls in anyio, httpx2, jsonschema, pydantic, starlette, sse-starlette, python-multipart, opentelemetry-api and pyjwt with cryptography, among others.

### 4.8 Windows via WSL2

Windows is unsupported in the README; WSL2 is documented as the way in, on one user report (2026-08-27). This design says "a documented path via WSL2", not "supported" (suggestion s1; issue #216 documents the WSL2 path, and the unsupported wording rests on the README).

The shape: dirtywork, Docker, the repo and the MCP server run inside WSL2; the model server runs natively on Windows.
- **Speed.** WSL does not run the model, so it does not slow inference. Speed depends on whether the model fits in GPU memory. This is general guidance, not measured for dirtywork; the docs say so and point to `dirtywork bench`. How the benchmarked workers perform on typical Windows GPUs is unknown.
- **Networking, NAT mode.** Reach the Windows host by IP (found with `ip route`), make the model server listen on all interfaces, pass `--base-url` in the launch arguments.
- **Networking, mirrored mode.** Windows 11 22H2 or later; a Hyper-V firewall rule may be needed. These details come from Microsoft Learn through the plan doc and were not re-checked here.
- **Filesystem.** Keep repos in the WSL filesystem (for example `/home/<user>/project`, not `/mnt/c/...`). `dirtywork mcp` warns on stderr when an allowed repo is under `/mnt/`, and a test covers the warning.
- **Editor bridge.** Claude Code inside WSL needs no bridge. A Windows-native editor launching the server through `wsl.exe` is untested and stays marked untested until a Windows user reports it.
- **CI.** The MCP protocol tests run in the advisory `windows-unit` job, which is outside `gate`. They use a fake child and catch pure-Python issues (paths, process spawning, signal handling); they cannot test WSL networking or the `wsl.exe` bridge. Whether the SDK installs on `windows-latest` is unknown.

## 5. Milestones

| Milestone | Issue | Depends on | Goal |
|-----------|-------|------------|------|
| M0 | issue #210 | none | Design spec and worker-brief plan |
| M1 | issue #211 | issue #210 | CLI groundwork: run-info file, result file, signals, shared review and status rules |
| M2 | issue #212 | issue #211 | Server skeleton on the official SDK with read-only tools |
| M3 | issue #213 | issue #211, issue #212 | Start, wait and cancel under launch-time policy |
| M4 | issue #214 | issue #211, issue #212 | Review tools: reject and notes only |
| M5 | issue #215 | issue #213, issue #214 | Client setup and docs for Claude Code, VS Code and Cursor |
| M6 | issue #216 | issue #212, issue #215 | Windows via WSL2: docs and advisory CI (related: issue #96, issue #24) |
| M7 | issue #217 | issue #211, issue #212, issue #213, issue #214, issue #215, issue #216 | Release with the extra and a dogfood run over MCP |

Per the project rule, code changes go through the latest released dirtywork with a local worker. Claude plans and reviews and writes docs.

### M0, issue #210
Scope: this spec and the plan, following the layout of the issue #139 pair; the six decisions with dates; the narrowing of the tool set and the start-then-wait design; the unverified items, each with its milestone.
Acceptance: spec and plan merged. Every decision appears in the spec with its date. Every unverified item names the milestone that settles it. No code changes.

### M1, issue #211
Scope:
- Run-info file: `run` and `resume` accept `--run-info-file PATH` and write `{slug, run_dir, transcript, worktree, branch, host_pid}` atomically once `run.json` exists.
- Result file: `--result-file PATH` receives the final stdout JSON and the exit code, atomically.
- Signals: SIGTERM and SIGHUP end a run as `interrupted` with its JSON and worktree intact and the container cleaned up, including before the runner loop starts.
- Verdict rules in one place: the dashboard's checks (review timer started, no overwrite of an existing verdict, run eligible for review) move into `record_verdict` in `dirtywork/review.py`.
- Note without a verdict: a way to record a note on its own (proposed: `runs note <slug> <text>`).
- One status reader: `runs list` uses `effective_run_status`, so a dead run stops showing as `running`.
- The machine contract is updated for the two new flags, the note command and the changed `runs verdict` behaviour (section 3).

Acceptance:
- The run-info file appears before the first model turn, on `run` and `resume`, and includes `host_pid`.
- The result file matches stdout byte for byte, plus the exit code, for completed, failed, interrupted and preflight-error runs.
- SIGTERM sent before and during the runner loop both end with status `interrupted`, JSON written and no container left behind.
- `runs verdict` refuses a run with no started timer, a second different verdict, and a run still running; the dashboard behaves as before.
- A note can be recorded without a verdict.
- `runs list --json` shows a dead run as not running.
- Existing stdout JSON contract tests pass unchanged; no runtime dependencies added.

### M2, issue #212
Scope:
- `pyproject.toml` gains `mcp = ["mcp>=2.3,<3"]` (confirm the floor against the installed package). The core wheel's dependency list stays empty.
- `dirtywork mcp` imports the SDK lazily; without it, exit 2 with "install dirtywork[mcp]".
- Stdio only. Nothing but protocol to stdout; logs to stderr and a file under `~/.dirtywork/`.
- Read-only tools: `dirtywork_runs_list` (through the M1 status reader), `dirtywork_run_show` (diff capped, about 40 KB, truncation flag, `diff.patch` path). The contract and operator skill as a prompt or resource.
- Worker-written text in results labelled as untrusted data and size-bounded.
- Confirm and record the SDK's canonical import path and dependency list.
- Test infrastructure: CI test jobs install the extra; the dogfood worker image gets a derived variant with `mcp` installed so the verify gate can run SDK tests.

Acceptance:
- A wheel installed without the extra behaves exactly as today, and the wheel-smoke job asserts the core wheel declares no runtime dependencies.
- With the extra, an SDK test client lists the tools and calls them against fixture run directories.
- A test fails if anything other than protocol reaches stdout.
- The server is tested against an SDK client on both protocol revisions in use (2025-11-25 and 2026-07-28).

### M3, issue #213
Scope:
- Tools: `dirtywork_run_start`, `dirtywork_resume_start`, `dirtywork_run_wait`, `dirtywork_run_cancel`.
- Each run is a detached child in its own process group, with stdout and stderr to files in the run directory, never to a pipe the server holds.
- `run_start` returns `{slug, run_dir, transcript, worktree, branch, status: "running"}` once the run-info file appears, or a `preflight_error` result with the stderr text on exit 2. A `starting` state covers a preflight that outlasts the tool budget (a first image pull can take minutes).
- `resume_start` requires feedback for a completed or unchanged run and returns the new slug.
- `run_wait` long-polls (default 45 seconds; the maximum is set below Claude Code's backgrounding threshold, to be confirmed), returns early when the run ends, and reads the M1 result file.
- `run_cancel` signals the `host_pid` from `run.json`.
- Launch-time policy as in section 4.6; repo allowlist checked after symlink resolution; every slug-taking tool checks the recorded repo; `branch_from @<slug>` refused unless that run's repo is the requested repo.
- Input bounds: task and feedback 64,000 characters, slugs validated with the CLI's own pattern, `wait_seconds` clamped.
- Concurrency cap (default 2) counted across all live runs in `~/.dirtywork/runs`.
- Flag mapping per subcommand derived from the CLI's own flag definitions.

Acceptance, with a fake `dirtywork` child:
- start, wait, completed; and preflight exit 2.
- cancel, `interrupted`, including a cancel sent before the runner loop starts.
- A repo outside the allowlist refused, and a resume of a run outside the allowlist refused.
- `sandbox` or `base_url` as a tool argument rejected as unknown.
- The cap enforced, held across two servers, and a stale `running` run not counted.
- A server restart picking up a running slug.

Plus one live run on the maintainer's Mac through Claude Code.

### M4, issue #214
Scope: `dirtywork_review_start` and `dirtywork_verdict`, using the shared rules M1 moved into `dirtywork/review.py`. `dirtywork_verdict` takes `reject` with an optional note, or a note alone; `accept` and `cleanup` are refused. Metadata only: nothing outside `run.json` changes. Both tools apply the repo allowlist to the run's recorded repo.
Acceptance:
- An `accept` or `cleanup` verdict sent through MCP is refused.
- A verdict without a started review timer is refused.
- A second, different verdict is refused.
- A note without a verdict is recorded.
- Nothing outside `run.json` changes.

### M5, issue #215
Scope:
- `dirtywork mcp --print-config claude|vscode|cursor`. `init` still configures nothing.
- Docs recommend user-scope config for the policy flags and say a project-scope `.mcp.json` entry deserves the same review as code.
- Docs say plainly that the launch-time limits protect MCP-only clients, not an agent that also has a shell, and that host mode (`--sandbox none`) gives the orchestrator local command execution through the task text.
- Operating guide section; an "MCP server" section in the machine contract (tool names, inputs, outputs, launch-time-only flags).
- The `init` skill gains a short section telling the agent to prefer the MCP tools when present.
- Install paths: `pipx install 'dirtywork[mcp]'`, and `uvx --from 'dirtywork[mcp]' dirtywork mcp` once confirmed against uv's docs.
- Update the wrapper-pattern docs in `docs/orchestrator-setup.md` to point at the server. Note: keyword search of that file found no wrapper-agent text (section 10).

Acceptance:
- Each printed snippet is tried in its client at least once, and the docs say which were tried and when.
- The machine contract's MCP section lists every tool and every launch-time-only flag.

### M6, issue #216
Scope: the WSL2 docs section (section 4.8); speed note marked general guidance, with `dirtywork bench`; NAT and mirrored networking; the WSL filesystem note and the `/mnt/` stderr warning; the `wsl.exe` bridge marked untested; MCP protocol tests in the advisory `windows-latest` job; a call for a Windows tester.
Acceptance:
- The Windows CI job runs the MCP tests and its per-file summary shows the results.
- The docs include the WSL filesystem note and the `/mnt/` warning is covered by a test.
- One outside report of the `wsl.exe` bridge working, or the docs keep it marked untested.

### M7, issue #217
Scope: release with the extra published; drive one real dirtywork roadmap task end to end from Claude Code through the MCP tools; ledger row, and a post if the run earns one.
Acceptance:
- The release's wheel installs with and without the extra (wheel smoke green). Today the wheel-smoke job installs the bare wheel only; the with-extra install step is new work, placed in M2-W0 (section 9).
- The dogfood run's ledger row records that it was driven over MCP.
- Issue #112's second tier can be closed once this lands.

## 6. Unverified items

The four named in issue #210 come first. "Settled by" is the milestone whose acceptance work checks the item.

| Item | Where the claim came from | Settled by | How |
|------|---------------------------|------------|-----|
| SDK canonical import path. The SDK home page shows `from mcp.server import MCPServer`; the migration guide summary mentions `mcp.server.mcpserver`; suggestion s20 says `from mcp.server.mcpserver import MCPServer` and that `mcp.server.fastmcp` no longer exists. | Plan doc; suggestion s20 | M2 (issue #212) | Install the package, import, record the path in the spec and the plan. |
| SDK dependency list and floor `mcp>=2.3,<3`. Plan doc: latest release 2.3.0, v2 stable, v1 in maintenance, Python 3.11 or later. | Plan doc; suggestion s20 | M2 (issue #212) | Read the installed package metadata; record the list. |
| Claude Code MCP timeouts: tool-call timeout about 28 hours unless set (`MCP_TOOL_TIMEOUT`), stdio idle timeout 30 minutes, output cap `MAX_MCP_OUTPUT_TOKENS` default 25,000 tokens, automatic backgrounding of a tool call after two minutes. Suggestion s2 says the first three were confirmed 2026-11-29; no issue body adopts that. | Plan doc (from a summary of a truncated page) for the first three figures; suggestions s2 and s6 only for the backgrounding figure | M3 (issue #213) | Read Claude Code's MCP docs; test a long `run_wait` in the live run; then fix the `run_wait` maximum. |
| `uvx --from 'dirtywork[mcp]'` with extras. | Plan doc | M5 (issue #215) | Check against uv's docs; run it once. |
| The `wsl.exe` bridge: exact argument form, stdio pass-through, working directory and PATH (pipx shims) the server gets. Whether VS Code's WSL remote runs workspace servers inside WSL with the new config locations. | Plan doc | M6 (issue #216) | One outside report, or the docs keep it marked untested. |
| MCP spec revision 2026-07-28 is the latest (inferred from a changelog with no release date); it removed the initialize handshake and sessions, made progress notifications server-to-client only, moved Tasks to an extension. | Plan doc | M2 (issue #212) | The both-revisions SDK client tests record what each revision does. Not otherwise re-checked. |
| VS Code configuration: portable `mcpServers` at `~/.copilot/mcp-config.json` or workspace `.mcp.json` (behind an experimental setting); older `.vscode/mcp.json` uses a `servers` key; no documented timeout or task support. | Plan doc | M5 (issue #215) | Try each snippet in the client; recheck at release. |
| Cursor configuration: `.cursor/mcp.json` or `~/.cursor/mcp.json`, `${workspaceFolder}`, approval before MCP tool use; no documented timeout. | Plan doc | M5 (issue #215) | Same. |
| Claude Code command `claude mcp add --transport stdio --scope project dirtywork -- dirtywork mcp` writes a project `.mcp.json`. | Plan doc | M5 (issue #215) | Same. |
| GitHub Actions: standard hosted runners free for public repos, so `windows-latest` costs nothing. No per-job time or concurrency numbers checked. | Plan doc | M6 (issue #216) | Recheck GitHub's docs when M6 starts. |
| Windows networking details (NAT host IP via `ip route`, mirrored mode on Windows 11 22H2 or later, Hyper-V firewall default since WSL 2.0.9). | Plan doc (Microsoft Learn) | M6 (issue #216) | Recheck against Microsoft Learn when writing the docs. |
| How the benchmarked workers perform on typical Windows GPUs. | Plan doc | M6 (issue #216) | Stays unknown unless a Windows user runs `dirtywork bench`; the docs say it is general guidance. |
| Whether SIGINT reaches a detached child as `KeyboardInterrupt`; whether the worker container exits when the host process is killed; the exit code of an uncaught `KeyboardInterrupt`. | Grounding check at `f272abe` (not tested) | M1 (issue #211) | Tests for SIGTERM before and during the runner loop, including container cleanup. |
| Pid reuse: whether a cancel by `host_pid` can hit an unrelated process after a hard crash. `pid_alive` has no start-time check. | Grounding check at `f272abe` | M3 (issue #213) | Decide a guard; test it. Unknown today. Also unknown: how `run_cancel` signals a run on native Windows (`pid_alive` has a separate Windows branch; `os.kill` is never used there). |
| Whether pip can run in the derived worker image build (`python3-pip` is not in the apt list; `python3-venv` may provide a route). | Grounding check at `f272abe` | M2 (issue #212) | Build the derived image. |
| Whether the SDK installs and the MCP tests pass on `windows-latest`. | Grounding check at `f272abe` | M2 (issue #212) and M6 (issue #216) | First CI run with the extra. An MCP test module that imports the SDK at import time is a collection error in a job that installs only pytest. |

**Two items about out-of-scope work.** No source names a milestone for them. This spec assigns one so the list is complete (section 10, D3):

| Item | Where the claim came from | Settled by | How |
|------|---------------------------|------------|-----|
| MCP Tasks support: Claude Code supports the extension from v2.1.304 (suggestion s10); SDK v2 removed experimental Tasks; VS Code and Cursor unknown. | Plan doc; suggestion s10 | M7 (issue #217) | Re-read the SDK and client docs at release and record whether the revisit condition of section 4.4 is met. No Tasks work is planned. |
| Running WSL itself on a hosted Windows runner: possible with community actions per the plan doc. | Plan doc | M6 (issue #216) | Not tried. The M6 docs keep it marked unverified; no work is planned. |

**Checked, not unknown.** `final_message` and `usage` are not in `run.json`; `usage` is on the transcript's `run_end` event and `final_message` can be rebuilt by `runs._final_message` (the 500-character `args` cap applies). M1's result file adds the exact copy of the stdout object. Between `d125024` and `f272abe` the only changes are PR #209 (docs), PR #218 (W0b: `dirtywork/firewall/paths.py`, `dirtywork/firewall/policy.py`, `dirtywork/guardrails.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`) and PR #219 (W1: tests). No file the plan doc cites changed, and PR #220 and PR #221 after it changed tests and ledgers only. Each milestone's dry run still re-opens every cited symbol at then-current main.

## 7. Review suggestions of 2026-11-29

Twenty-three suggestions were pending in the plan doc. Disposition: "adopted in issue #N" where that issue body carries the substance; "open" where no issue body does. Where an issue carries only part, the table says so.

| # | Proposed | Disposition |
|---|----------|-------------|
| s1 | Windows wording: "a documented path via WSL2" instead of "supported" | partly adopted in issue #216 (documented path); the unsupported wording rests on the README, which still lists Windows unsupported. |
| s2 | Claude Code timeout figures confirmed 2026-11-29; calls backgrounded after two minutes | partly adopted in issue #210 and issue #213 (a backgrounding threshold exists and bounds `run_wait`); the two-minute figure and the "confirmed 2026-11-29" claim are open. Issue #210 lists the figures as unverified; issue #213 says the maximum is "to be confirmed against its MCP docs". |
| s3 | DRY/SOLID shape: protocol layer, launch policy, launcher behind an interface | partly adopted in issue #211, issue #213 and issue #214 (shared rules, flag mapping from CLI definitions, fake child). The three-part layering itself is open; this spec states it (section 4.1). |
| s4 | `run_start` trigger is the run-info file, not the `transcript:` line; `preflight_error` result with stderr text | adopted in issue #211 and issue #213 |
| s5 | `resume_start` required feedback for completed or unchanged runs; returns the new slug | adopted in issue #213 |
| s6 | `run_wait` maximum 90 seconds | partly adopted in issue #213 (maximum below the backgrounding threshold); the number 90 is open. Issue #213 says "the maximum is set below Claude Code's tool-call backgrounding threshold, to be confirmed against its MCP docs"; no number. |
| s7 | `run_cancel` signals `host_pid`, works after restart, depends on M1 signal handling | adopted in issue #211 and issue #213 |
| s8 | `runs_list` reads through the shared run reader with liveness and the repo field | adopted in issue #211 and issue #212. The repo-filter field is not stated in an issue body. |
| s9 | Verdict rules move into `dirtywork/review.py` so CLI, dashboard and tool share them | adopted in issue #211 and issue #214 |
| s10 | Tasks: Claude Code supports the extension from v2.1.304; the SDK does not; not usable through the SDK | open (unverified). Issue #210 and the issues do not mention Tasks. |
| s11 | Start-then-wait is new relative to issue #112's synchronous wrapper pattern | adopted in issue #210 |
| s12 | Revisit Tasks once the Python SDK implements the extension | open |
| s13 | Result file; children write stdout and stderr to files in the run directory | adopted in issue #211 and issue #213 |
| s14 | Concurrency cap counted across all live runs in `~/.dirtywork/runs` | adopted in issue #213 |
| s15 | "What these limits do not stop": an agent with a shell bypasses the policy | adopted in issue #215 |
| s16 | Docker-mode assumption; `verify` launch-time only in host mode; user-scope config for policy flags | partly adopted in issue #215 (host-mode warning, user-scope advice). Making `verify` launch-time only in host mode is open. |
| s17 | Allowlist applies to every tool by the run's recorded repo; `branch_from @<slug>` refused across repos | adopted in issue #213 and issue #214 |
| s18 | Slug rule `[A-Za-z0-9][A-Za-z0-9._-]*` | not stated in an issue body (issue #213 says "the CLI's own pattern"); confirmed by `rundir._SLUG_RE`. |
| s19 | Results are untrusted text, labelled and size-bounded | adopted in issue #212 |
| s20 | The extra is not small; dependency list; canonical import path | open. Issue #212 only asks to confirm and record both; the content is unverified (section 6). |
| s21 | M1 additions: result file, signals, shared verdict rules, one status reader, run-info file with `host_pid` | adopted in issue #211 |
| s22 | M2 prerequisites: derived worker image with `mcp`, CI installs the extra, wheel-smoke asserts no runtime dependencies, both protocol eras tested | adopted in issue #212 |
| s23 | M3 additions: flag mapping per subcommand, `starting` state, tests for resume allowlist, stale `running`, cap across two servers, pre-loop cancel | adopted in issue #213 |

Suggestion id s16 appears on two inserted blocks (the Docker-mode assumption, which includes host-mode `verify`, and user-scope config); they are one row here.

## 8. Tests

No test exists for any of this yet. Types of proof, from the issues:

| Milestone | Proof |
|-----------|-------|
| M1 (issue #211) | Unit tests on the run-info file and result file, including resume and the four result kinds (completed, failed, interrupted, preflight error). Signal tests for SIGTERM before and during the runner loop, checking status, JSON and container cleanup. Verdict-rule tests for the CLI and the existing dashboard tests unchanged; the three `tests/test_runs.py` verdict tests named in section 3 change. A `runs list --json` test with a dead `host_pid`. The existing stdout JSON contract tests pass unchanged. |
| M2 (issue #212) | SDK test client against fixture run directories, on both protocol revisions (2025-11-25 and 2026-07-28). A stdout-purity test. A no-extra test of the lazy import and exit 2. CI: test jobs install the extra; the wheel-smoke job asserts no runtime dependencies. Derived worker image so the verify gate can run SDK tests. |
| M3 (issue #213) | A fake `dirtywork` child behind the launcher interface covers start, wait, completed; preflight exit 2; cancel to `interrupted`, including before the runner loop; allowlist refusals for `run_start` and `resume_start`; unknown-argument rejection for `sandbox` and `base_url`; the cap enforced, held across two servers, with a stale `running` run not counted; restart picking up a running slug. One live run on the maintainer's Mac through Claude Code, recorded in a ledger. |
| M4 (issue #214) | Tests on accept and cleanup refusal, no timer, a second different verdict, a note alone, and that nothing outside `run.json` changes. |
| M5 (issue #215) | Each printed snippet tried in its client; the docs record which and when. A check that the machine contract's MCP section lists every tool and launch-time-only flag (how this check is automated is not specified in the issue). |
| M6 (issue #216) | The advisory Windows job runs the MCP tests and its per-file summary (`tools/junit_summary.py`) shows them. A test for the `/mnt/` warning. |
| M7 (issue #217) | Wheel smoke installs with and without the extra. Ledger row recording an MCP-driven run. |

## 9. Brief split for the local worker

The worker writes code and tests. Claude writes docs and reviews each branch byte for byte against the dry-run diff, per the project's dogfood rule and the issue #139 plan. Each brief stays well under about 50 edit pairs (the issue #139 notes found about 25 comfortable and about 50 too many).

| Milestone | Worker briefs (code and tests) | Claude-written |
|-----------|-------------------------------|----------------|
| M0 | none | this spec and the plan |
| M1 | Proposed split of five briefs, below | machine contract update, the matching lines of `docs/operating.md` and `dirtywork/contract/SKILL.md` (section 3), ledger rows |
| M2 | Package and lazy import; read-only tools; stdout-purity and SDK-client tests; CI and Dockerfile changes (the Dockerfile and workflow edits are small and may fit one brief), including the with-extra install step in the wheel-smoke job that issue #217 later relies on | docs, the recorded import path and dependency list |
| M3 | Policy and bounds (pure functions); launcher interface and real launcher; tools and fake-child tests | live-run ledger |
| M4 | One brief | none beyond ledger |
| M5 | `--print-config` code and tests | operating guide, contract section, skill text, orchestrator-setup text |
| M6 | `/mnt/` warning and its test; CI job change | WSL docs |
| M7 | none (the with-extra wheel-smoke step lands in M2-W0; M7 checks it is green on the release) | release steps (with Jim's explicit go-ahead), ledger row, post |

Proposed M1 split, in dependency order (counts of edit pairs are estimates; they are unknown until a dry run):
1. **M1-W1, status reader and verdict rules.** `effective_run_status` used by `runs list`; checks moved into `record_verdict`; the dashboard's `review_action` calls the shared function; tests. Touches `dirtywork/review.py`, `dirtywork/runs.py`, `dirtywork/dashboard_data.py` and tests.
2. **M1-W2, note without a verdict.** The note command and its tests. Depends on M1-W1.
3. **M1-W3, run-info file.** `--run-info-file` on both subcommands, written after `_write_run_json_start`; tests including resume.
4. **M1-W4, result file.** `--result-file` on the three emit paths (normal end, `_fail_setup`, `_fail_run`) plus the exit code; tests for all four result kinds. Preflight exit 2 prints no JSON today, so what the result file holds for preflight errors is a question for the brief (section 10).
5. **M1-W5, signals.** SIGTERM and SIGHUP handlers covering the windows before `Runner.run` and after it returns; container cleanup; tests. Likely the largest brief; split further if the dry run shows more than about 25 pairs.

The order of M1-W1 to M1-W5 is a proposal. The plan runs them as one stack, each branched from the previous, because M1-W2 to M1-W5 all edit `dirtywork/__main__.py`.

**Where the brief text lives.** The verbatim text of each brief is not written in this spec or in the M0 plan. It is written into the plan, in that milestone's own docs PR, after a dry run on a scratch clone of then-current main. M2 and later change code that does not exist yet, and line numbers and pair counts move with every merge (the issue #139 docs already cite pre-W0b line numbers). The plan written in M0 carries the fixed parts (global constraints, worker setup, run recipe, run order and bases, review recipe) and one stub per milestone naming the issue, the goal, the expected files (marked unverified) and the stacked base.

## 10. Decisions Jim may want to override, and open questions

**Decisions taken here.**
- **D1: the command name `runs note`.** Issue #211 says "proposed". Alternative: an option on `runs verdict` that records a note with no verdict (no name proposed). Reason to keep `runs note`: `runs verdict` takes a required verdict choice.
- **D2: tool annotations.** `dirtywork_review_start` and `dirtywork_verdict` are marked not read-only, because both write `run.json`. This corrects the plan doc's sentence that marks everything except run, resume and cancel read-only. Jim may override.
- **D3: milestones for two out-of-scope unverified items.** Issue #210 wants every unverified item to name a milestone. No source names one for MCP Tasks support or for WSL on a hosted Windows runner. Section 6 assigns M7 (a re-read at release) and M6 (kept marked unverified in the docs). Neither adds work.
- **D4: the with-extra wheel-smoke step lands in M2, not M7.** Issue #217's acceptance needs it; the extra and the CI install first exist in M2, so M2-W0 carries the step and M7 only checks it.

**Fixed by the issues; Jim may still override.**
- **D5: the concurrency cap default.** Issue #213 says 2, counted across all live runs. The README says LM Studio serves 4 concurrent requests per model. Whether 2 is right for other backends is unknown.
- **D6: M7 gates on M1 to M6.** Issue #217 says "Depends on" all six; section 5 keeps the lines exactly as the issues have them.

**Open questions.**
1. **Does the M3 live run gate M4 and M5?** The issues have M4 depending on issue #211 and issue #212 only, and M5 on issue #213 and issue #214. A failed live run in M3 would block M5 through issue #213. Whether M4 should wait for it is not stated. Separately, issue #214 requires both review tools to apply the repo allowlist, and the allowlist code is M3 work (issue #213). So M4's brief needs M3's policy briefs merged first, although issue #214's dependency line does not say so. The plan orders it that way; Jim may want to add issue #213 to issue #214's dependency line.
2. **The M7 dogfood task and release version.** Which roadmap task, and which release number, are unknown. Per the project rule, a release needs Jim's explicit per-action go-ahead.
3. **Is issue #112 tier 1 done?** Keyword search of `README.md`, `docs/`, `dirtywork/contract` and `tools/` found no wrapper-agent text, and `docs/orchestrator-setup.md` has no wrapper section or Claude Code `Workflow` snippet (checked by its seven section headings and a search for "wrapper" and "subagent"; the 188-line file was not read in full). Issue #215 says to "update" those docs, which assumes text that is not there. Either tier 1 is written first, or M5 writes the MCP section there and the wrapper pattern together.
4. **Verbatim briefs per milestone, not all in M0.** The house plan holds every brief verbatim. That is impossible here because M2 to M7 depend on code that does not exist. Recommended: verbatim briefs for each milestone are written in that milestone's own docs PR after a dry run (section 9). Alternative: write only M1's briefs in the M0 plan, if they can be dry-run now. M1's briefs wait for this answer and for the open M1 questions (5, 6, 12, 13).
5. **What the result file holds on preflight exit 2.** The CLI prints no JSON there. Issue #211 requires the result file to match stdout "for preflight-error runs"; for exit 2 that means an empty stdout plus the exit code, unless the stderr text is added. Unknown; settle in the M1-W4 brief.
6. **How a dead run is shown.** `effective_run_status` keeps status `running` and sets activity `inactive` for a dead host. Issue #211 says `runs list --json` shows it "as not running". Whether that means a changed status string or the activity field is unknown; M1-W1 defines it.
7. **Pid reuse guard for `run_cancel`** (section 4.5). Unknown.
8. **Should `verify` be launch-time only in host mode** (suggestion s16)? Open.
9. **The task cap.** 64,000 characters for task text is new; there is no CLI limit today.
10. **Where the server code lives** (a new package such as `dirtywork/mcp/` or a module) is unknown. Whichever it is, `pyproject.toml`'s explicit package list needs the entry.
11. **The `run_wait` maximum.** The plan doc proposed 120 with no stated reason. Suggestion s6 proposed 90, citing a two-minute automatic backgrounding that only suggestion s2 asserts (unverified). Issue #213 leaves the number open. This spec does not pick one. The default is 45 seconds.
12. **Verdict compatibility.** Does `runs verdict --review-seconds N` without `review-start` still succeed after M1? Does `cleanup` need a timer? Existing tests and three shipped texts pin the old behaviour (section 3).
13. **Standalone notes.** `record_verdict` writes the single `note` field on every verdict, so a note recorded alone would be overwritten by a later verdict without `--note`. Whether a note shares that field, and which of the timer, no-overwrite, eligibility and superseded checks apply to a note alone, is not stated in any source (`start_review` refuses superseded runs; `record_verdict` does not). Settle in the M1-W2 dry run or with Jim.
14. **Allowlist and `dirtywork_runs_list`.** Whether runs from repos outside the allowlist are filtered out of the list is not stated in any source.
15. **Run flags.** Which `_add_run_flags` flags beyond the proposed tool inputs are tool inputs, launch arguments or not reachable (section 4.3). M3 decides.
16. **Native Windows signals.** How `run_cancel` signals a run there, and whether M1-W5's handlers install SIGHUP (Python documents it as Unix-only; from Python's documentation, not checked on a Windows host).
