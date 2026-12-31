---
name: dirtywork
description: Drive dirtywork — delegate a coding task to a local model that works in an isolated git worktree, then review the result, resume it with feedback, and record a verdict. Use when asked to run dirtywork, hand implementation to a local/worker model, or review a dirtywork run.
---

# Driving dirtywork (v{{VERSION}})

*If you are the dirtywork **worker** reading this inside the sandbox: this file
is for the orchestrator that launched you. Ignore it and follow your task.*

You are the orchestrator. dirtywork runs a **worker** — a local model — in an
agentic tool-use loop inside an isolated git worktree and hands you the result.
You pick the task, write the brief, review what comes back, and decide. The
worker never merges anything; you do.

**Reference:** `dirtywork contract` prints every flag, the stdout JSON schema,
exit codes and transcript events for the installed version. Run it before your
first `run` in a session. Do not guess flags. It is long (about 50 KB): if your
terminal tool cuts long output, write it to a file outside the repo and search
that for the flag or field you need.

## Before the first run

- `dirtywork --version` — installed and on PATH (`pipx install dirtywork` if not).
  On Windows, work inside WSL2, with the repository there too: directly on
  Windows every command that does something exits 2.
- The endpoint you will pass is serving and the model you will pass as `--model`
  is loaded (LM Studio `curl -s http://localhost:1234/v1/models`; Ollama
  `ollama ps`) or available (another OpenAI-compatible server:
  `curl -s <base-url>/models`). If the request does not say which provider,
  find out; if more than one is running, ask — never pick one silently, and
  never assume LM Studio. `--provider anthropic` needs `ANTHROPIC_API_KEY`;
  an OpenAI-compatible server with a key needs `OPENAI_API_KEY` (sent as a
  Bearer token when set).
- `docker info` — docker mode (the default, and the contained one) needs a
  running Docker; the worker image is pulled on the first run if it is
  absent (exit 2 with "Build or pull the worker image" means that failed —
  see the contract's `--image` entry). `--sandbox none` runs the worker on
  your host: read the contract's **Security** entry first.

## The loop

### 1. Write the brief

One run = one task. The worker is a small model with a small context window: it
executes, it does not design. Put in the brief:

- the exact files to touch, by path — and any it must not touch;
- the exact names, strings and signatures, quoted;
- the test(s) that must pass and the command that runs them (the worker runs
  them itself);
- decisions already made ("use X, not Y") so it does not re-decide them.

Keep it under ~40 lines. If you cannot name the files, you are not ready to
delegate — explore first, then brief. The target repo's `CLAUDE.md` /
`AGENTS.md` (at the base commit) is injected into the worker's prompt
automatically: put worker-facing conventions there, not in every brief.

### 2. Run

    dirtywork run --repo <path> "<brief>" \
      --model <model> \
      [--provider openai|anthropic|ollama] [--base-url <url>] \
      --verify "<test command>" --verify-rounds 2 \
      --max-turns 60 --timeout 1800

- `--provider`/`--base-url`: omit both for LM Studio on `localhost:1234` (the
  default). Use `--provider ollama` for Ollama; for another OpenAI-compatible
  server, pass `--base-url <url>`. `resume` inherits `--provider`, but it does
  not restore a custom `--base-url` — section 4 says which flags to repeat.
- `--verify` runs your gate in the sandbox after the worker finishes and feeds
  failures back for up to `--verify-rounds` further attempts.
- Progress is on **stderr**: transcript path, worktree path, `error:` lines.
  `tail -f` the transcript to watch a run.
- **Past preflight, stdout is exactly one JSON object.** Parse it; do not
  grep it. On exit 2 stdout is empty and the reason is the `error:` line on
  stderr. Fields you will use: `status`, `worktree`, `branch`, `base_commit`,
  `transcript`, `run_dir` (its last path component is the slug),
  `resumed_from`, `turns`, `files_changed`, `final_message`, `stuck_on`,
  `last_tool_result`, `last_assistant_text`.
- Launching without reading stdout (a background job): `--run-info-file <path>`
  writes the slug, the run's paths and `host_pid` as JSON before the first
  model turn; `--result-file <path>` writes `exit_code` and the exact `stdout`
  as JSON when the command ends. Both work on `run` and `resume`; the contract
  has the details.
- Exit codes: `0` = `completed`. `1` = any other status (`max_turns`,
  `timeout`, `stalled`, `stuck`, `verify_failed`, `context_exhausted`,
  `model_error`, `budget_exceeded`, `unchanged`, …) — the worktree and branch
  are kept for review and salvage, except when a new run's sandbox did not
  start (section 4). `2` = preflight or environment error; nothing was created.
- In the **default** docker mode the container has no network and no host
  directories mounted (only the run volume and a read-only view of the repo's
  git objects), so the worker **cannot install dependencies**; it has what the image
  ships — git, bash, python3, node/npm, .NET, ripgrep, jq, curl, shellcheck.
  `--allow-network` gives the container bridge networking so installs work and
  the offline guarantee is gone — use it deliberately, and for anything
  permanent build a derived image instead (see the contract). Run any richer
  gate yourself, on the host, against the exported worktree.

**Several small, independent briefs in one repo:** use one batch, not many runs.

    dirtywork batch briefs.json --repo <path> --name <name> --model <model> --verify "<test command>"

- `briefs.json` is a list such as `[{"task": "..."}, {"task_file": "b2.md", "verify": "..."}]`;
  text files with one brief each work too. The contract lists the keys a brief may set.
- Exit 2 means that nothing started. Each `error:` line says what to put right, with the
  number of the brief when it is about one; it names only the first problem of a brief.
- `--jobs` (default 4): at or below what the model server handles at the same time.
- stdout is one JSON report with a short entry for each brief. Review **each** run as
  below: a worker can make up what it could not find, and among ten good results that is
  easy to miss. `dirtywork runs list --batch <name>` lists them.

### 3. Review — always, before anything merges

- `sandbox_error` with `turns` null: see the first row of the table in section 4.
- Start timing before reading the diff: `dirtywork runs review-start <slug>`.
  Recording the verdict stops the timer and saves its wall-clock duration.
  A verdict needs a started timer or an explicit `--review-seconds`; with
  neither it exits 2 and writes nothing. If an older installed version does not
  support `review-start`, record the actual start and end times with your clock
  tool and pass their elapsed seconds as `--review-seconds` on the verdict;
  never estimate or use worker-end-to-verdict delay as review time.
- `git -C <worktree> status` then `git -C <worktree> diff`: read the diff
  first, the transcript second. Compare `files_changed` with the brief —
  a touched file you did not name is a finding.
- Run the repo's own gate on the host against the worktree.
- Judge the work, not the status: `completed` with a wrong change is a reject;
  `max_turns` with a correct change is salvageable.

### 4. Decide what happens next

**First make sure that the work arrived.** In docker mode `dirtywork runs show
<slug>` must print `"export_status": "ok"`, whatever the run's status is: a run
that ended `max_turns` or `timeout` keeps that status when its export failed
too. If it is not `ok`, run `dirtywork runs export <slug>`, with a higher
`--max-worktree-mb` or `--max-worktree-files` when a limit stopped the export,
and then review as in section 3. Never clean with `--force` before that: the docker
volume can hold the only copy of the work.

| The work is | Do this |
|---|---|
| not there, because the container failed to start (`sandbox_error`, `turns` null, no `run_start` in the transcript) | nothing to review: no `review-start`, no verdict. Read `final_message` and launch the same run again. After a failed `resume` the worktree still holds the earlier run's work: resume the earlier run again, and never clean the failed resume with `--force` |
| right | record `accept`, then commit or PR the `dirtywork/<slug>` branch as you would any contributor's work |
| right, and the next task builds on it | record `accept`, commit the branch, then start the next task with `dirtywork run --branch-from @<slug>` |
| close | `dirtywork resume <slug> --feedback "<exactly what to change>"` |
| not finished, because the run ended early (`max_turns`, `timeout`, `interrupted`, `model_error`, …) | put right what ended it, such as a limit or what `final_message` names, then `dirtywork resume <slug>`; feedback is optional here. If `resume` says that the worktree is missing, there is nothing to continue: run again |
| wrong, or still not right after two resumes | usually the brief was wrong: record `reject`, clean up as in section 5, rewrite the brief, run again from a clean base |

- A **verdict** closes the review of one run. It moves no code, and it does not
  stop you from resuming that run or building on it.
- A **resume** is a new run with its own slug and `run_dir`, in the same worktree
  and on the same branch; the worker is told to inspect its earlier work and
  apply your feedback. Its JSON's `resumed_from` names the run it continued,
  while `branch` and `worktree` still carry the original slug. From here on use
  the newest slug for everything: the next `resume`, `runs verdict` and `runs
  clean`. The earlier run takes no verdict any more (exit 2), so if you want a
  `reject` on record for the first try, record it before you resume.
- A resume takes over the provider, model, image, `--verify` with its limits,
  `--max-tokens`, `--allow-commit`, the batch name and the three tmpfs sizes. The repo and
  the sandbox mode stay as they are; `resume` has no flag for them, nor for
  `--branch-from`. Repeat every other flag you passed, such as `--base-url`,
  `--reasoning-effort`, `--max-turns`, `--timeout`, `--memory` and
  `--allow-network`.
- **`--branch-from @<slug>`** makes a new worktree and a new branch that start
  from that run's work. What is not committed there yet is first committed on
  that run's own branch, as `wip: dirtywork run <slug>`. Do it before you clean
  that run, because cleaning can remove its branch.

### 5. Verdict and cleanup

- `dirtywork runs verdict <slug> accept|reject --note "<why>"` records your
  decision and stops a started review timer in the run's `run.json`.
  `--review-seconds <seconds>` overrides the timer with an explicit duration. A
  run that already has a verdict is refused.
- After an `accept`, clean only when the branch is merged or pushed: `--force`
  deletes it with its commits.
- After a `reject`, discard the work but not the record, once you have seen that
  the work had arrived (section 4):
  `dirtywork runs clean <slug> --force --keep-transcript`. `--force` because a
  rejected worktree has uncommitted changes and `clean` refuses to delete
  those otherwise; `--keep-transcript` keeps `run.json` and the transcript and
  removes the container, volume, worktree and branch. Plain `runs clean <slug>`
  deletes the receipts too.
- `dirtywork runs list --repo <path>` lists the runs of one repo, `dirtywork runs
  show <slug>` prints one run with its settings and its timeline.

## Rules of thumb

- Never merge unreviewed worker output. The worker ran `bash` in a sandbox;
  a shell is a shell — see the contract's **Security** entry.
- Parallelism is processes: run independent briefs concurrently, with `dirtywork
  batch` or as separate runs (LM Studio serves several requests per loaded model).
  Never two tasks in one brief.
- On `stuck`, read `stuck_on` (the repeated failing command); on `stalled` or
  `max_turns`, read `last_tool_result` and `last_assistant_text`. Either way
  the fix is usually in the brief, not the model.
- Keep receipts: `run.json`, the transcript and the verdict are the record of
  what the worker did and what you decided. `runs clean --keep-transcript`
  preserves them; plain `clean` does not.
