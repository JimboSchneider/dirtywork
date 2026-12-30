# dirtywork

[![CI](https://github.com/JimboSchneider/dirtywork/actions/workflows/ci.yml/badge.svg)](https://github.com/JimboSchneider/dirtywork/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/dirtywork.svg)](https://pypi.org/project/dirtywork/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](https://github.com/JimboSchneider/dirtywork/blob/main/LICENSE)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-blue.svg)](https://github.com/JimboSchneider/dirtywork/blob/main/pyproject.toml)

*Frontier models do the thinking. Local models do the dirty work.*

Runs one coding task against a local model (LM Studio or Ollama) in an agentic
tool-use loop, inside an isolated git worktree. Built to be driven by an orchestrating
agent (Claude Code, in our case) — the expensive frontier model orchestrates
and reviews, the free local model grinds. Humans watch with `tail -f`.

**The division of labor:**

| | Role |
|---|---|
| Orchestrator (a frontier model, e.g. Claude Code — or you) | Picks the task, invokes `dirtywork`, reviews the worktree diff and transcript, commits/PRs what survives review |
| Worker (local model, via dirtywork) | Explores the repo, edits files, runs builds/tests — file tools are confined to the worktree; `bash` is a real shell (see [Security & trust](#security--trust)) |

File edits go through path confinement into an isolated git worktree, and nothing
the worker produces merges without your review. But the worker can run `bash`, and
a shell is a shell — read [Security & trust](#security--trust) before pointing this
at a model or repo you don't trust. Parallelism comes from separate processes:
start several runs yourself, or let [`dirtywork batch`](#several-briefs-at-once)
do it. LM Studio serves 4 concurrent requests per model.

Developed and benchmarked on macOS/Apple Silicon; CI-tested on Linux and
macOS (Windows unsupported — see below).

## Documentation

- **[Orchestrator setup](https://github.com/JimboSchneider/dirtywork/blob/main/docs/orchestrator-setup.md)** — put Claude Code (or any
  agent) in the driver's seat: LM Studio, Docker, `pipx install`, `dirtywork init`, the review loop.
- **[Operating guide](https://github.com/JimboSchneider/dirtywork/blob/main/docs/operating.md)** — running a task, resuming,
  reviewing, the `runs` subcommands, benchmarking, troubleshooting.
- **[Machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md)** — every flag, the stdout
  JSON schema, exit codes, transcript events; `dirtywork contract` prints the installed version's copy.
- **[Security](https://github.com/JimboSchneider/dirtywork/blob/main/docs/security.md)** — the Docker containment model, known
  exposures, and `--sandbox none`'s host-mode caveats.
- **[Transcript schema](https://github.com/JimboSchneider/dirtywork/blob/main/docs/transcript-schema.md)** — the full
  field-by-field JSONL/`run.json` reference.
- **[Worker image](https://github.com/JimboSchneider/dirtywork/blob/main/docker/README.md)** — building, publishing, and
  deriving the sandbox's Docker image.

## Security & trust

**Docker is the default sandbox as of 0.4 — a breaking change from 0.2.**
Every tool call (`read_file`/`write_file`/`append_file`/`edit_file`/`apply_edits`/
`insert_before`/`insert_after`/`list_dir`/`grep`/`bash`) runs inside a
locked-down container: `--network none` by default,
`--read-only` root filesystem, `--cap-drop ALL`, kernel-enforced memory/CPU/
process-count/per-file-size limits, and no host path mounted in except the
parent repository's read-only git object store.

`--sandbox none` is **not a sandbox**: `bash` there is a real shell behind a
best-effort regex denylist that catches plain accidents, and your review of
the result is the gate (see
[what the rules do not read](https://github.com/JimboSchneider/dirtywork/blob/main/docs/security.md#what-the-rules-do-not-read)).

The server at `--base-url` receives your task, the repository content the
worker reads and any API key you set, and it steers the worker: point it only
at a server you trust.

Full model, known exposures and the host-mode caveats:
[docs/security.md](https://github.com/JimboSchneider/dirtywork/blob/main/docs/security.md).

## Platform support

| Tier | Platform | What it means |
|---|---|---|
| Developed & benchmarked | macOS on Apple Silicon (M-series, unified memory) with LM Studio | all worker/bench numbers and model-sizing guidance in `docs/superpowers/bench/` were measured here |
| CI-tested | Linux x86_64 (Ubuntu, Python 3.11 + 3.13) and macOS | unit suite on every push; the Docker sandbox live tests run on Linux in CI |
| Unsupported | Windows | the unit suite runs on `windows-latest` in CI as an advisory (allowed-to-fail) job with a per-file pass/fail/error/skip table and, since #96 tier 1, runs to completion — the three POSIX-only crashes (`killpg`, `O_NOFOLLOW`, `os.kill(pid, 0)`) have Windows branches; Windows remains unsupported until an integration suite passes (Docker mode there is untested) (see the note in [Security & trust](https://github.com/JimboSchneider/dirtywork/blob/main/docs/security.md#security--trust)); the plan is [#96](https://github.com/JimboSchneider/dirtywork/issues/96); **WSL2 is the way in — note below** |
**Windows: use WSL2** *(one report so far, 2026-08-27: runs cleanly — more welcome)*. Native
Windows no longer crashes on the three POSIX-only calls (0.13.0, #96 tier 1), but the unit suite
still fails there in 702 places (CI, 2026-12-30) — the tier-2 list on
[#96](https://github.com/JimboSchneider/dirtywork/issues/96) — so it stays unsupported. Inside
WSL2 it's the CI-tested Linux path. What to get right — the first report hit the third and fourth:

- Keep the repo and `~/.dirtywork` on the distro's own filesystem (`~/repos/…`), not `/mnt/c/…`
  — drvfs is slow for git and its permission and symlink semantics differ.
- Your model server is on the Windows side. Either enable
  [mirrored networking](https://learn.microsoft.com/windows/wsl/networking#mirrored-mode-networking)
  (`networkingMode=mirrored` under `[wsl2]` in `%UserProfile%\.wslconfig`, Windows 11 22H2+) so
  `localhost` reaches it, or pass `--base-url` with the Windows host's IP on the WSL network — and
  make the server listen on all interfaces (LM Studio: enable serving on the local network in its
  server settings; Ollama: `OLLAMA_HOST=0.0.0.0`).
- Docker: Docker Desktop with WSL integration turned on for that distro, or Docker Engine
  installed inside it. `docker info` must succeed *inside the distro* before you start; if it
  doesn't, that is the whole problem.
- Load the model with enough context. dirtywork reads the loaded context length from the server
  and refuses to start (exit 2) when it is too small for a run — reload the model with a larger
  context in LM Studio rather than working around the check.
- Run Claude Code inside WSL too, so `dirtywork init`, the skill and the `dirtywork` command are
  all on the same side.

**Pick a worker with a record.** `qwen/qwen3-coder-next` (the default) and
`mistralai/devstral-small-2-2512` are the benchmarked workers. gpt-oss models on LM Studio have
known tool-call parser issues — empty replies and partial file writes are the symptom, not a scope
problem — see the
[local-model research note](https://github.com/JimboSchneider/dirtywork/blob/main/docs/superpowers/bench/2026-08-16-local-model-research.md).
`dirtywork bench` measures any model before you trust it with a task. And run with `--verify`: the
worker's summary is never the receipt; the verify command and the diff are.

Other OpenAI-compatible servers (vLLM, llama.cpp) should work via
`--base-url`/`--provider`. LM Studio (`--provider openai`) and Ollama
(`--provider ollama`) are both exercised — recorded-fixture contract tests for
each, plus an opt-in live smoke per server; the Anthropic API adapter
(`--provider anthropic`) has recorded-fixture tests and no live tests. Parallel
tool calls are unverified on Ollama. The Ollama models tried so far are
`qwen3.6:latest` (three bench tasks) and `gemma4:latest` (the live smoke's default).

## Requirements

- macOS/Linux, Python 3.11+ (stdlib only — no venv, no pip deps). The Python
  that ships with macOS is 3.9, so install a newer one first (for example
  `brew install python`) and let `pipx` use it.
- **Docker Desktop or dockerd** (default sandbox as of 0.4) — `docker
  version` must succeed. Missing/unreachable Docker is a preflight error
  with a hint; pass `--sandbox none` to skip this requirement and run
  unsandboxed on the host instead. The worker image
  (`ghcr.io/jimboschneider/dirtywork-worker:0.13`, pulled on the first run)
  ships git, bash, Python 3, Node 22 with npm, .NET SDK 8 and 10, ripgrep, jq,
  curl and shellcheck. Nothing can be installed at run time — the sandbox is
  offline — so anything else means a derived image (see the
  [worker image guide](https://github.com/JimboSchneider/dirtywork/blob/main/docker/README.md#derived-images-extra-packages)).
- [LM Studio](https://lmstudio.ai) serving its OpenAI-compatible API at
  `localhost:1234` with a tool-calling-capable model loaded. Verified
  working: `qwen/qwen3-coder-next` (65k context, default) and
  `mistralai/devstral-small-2-2512` (32k context). One slot loaded with the
  largest context your machine holds beats several smaller ones — see
  [Sizing the context window](https://github.com/JimboSchneider/dirtywork/blob/main/docs/operating.md#sizing-the-context-window)
  for the measured numbers
- `--provider anthropic` needs the `ANTHROPIC_API_KEY` environment variable
  set; the default (`--provider openai`, LM Studio or any OpenAI-compatible
  server) and `--provider ollama` need no key. If the OpenAI-compatible
  server does require one, set `OPENAI_API_KEY` and it is sent as a Bearer
  token; unset, nothing is sent.
- `--provider ollama` talks to `http://localhost:11434/v1` and asks
  `GET /api/ps` what context length the model is actually loaded with. Run
  `ollama run <model>` first — Ollama lists *pulled* models, not resident ones,
  so an unloaded model passes preflight and then gets whatever `num_ctx`
  Ollama picks. Model ids include the tag (`gemma4:latest`).
- The target repo must be a git repo with at least one commit

**Other servers:** anything speaking the OpenAI chat-completions API with tool
calling should work via `--base-url`. Ollama has its own `--provider ollama`
as of 0.10 (default base URL `http://localhost:11434/v1`, with a real
loaded-context probe) — see [Platform support](#platform-support) for what's
actually exercised by the test suites. Reports welcome.

## Install

**Recommended — pipx (PyPI):**

    pipx install dirtywork

Update later with `pipx upgrade dirtywork`, then run `dirtywork init` again
(why: below). pipx keeps dirtywork in its own venv and puts a `dirtywork`
shim on your PATH, so it can't collide with your projects' dependencies. If
you don't have pipx, see the
[pipx install docs](https://pipx.pypa.io/stable/how-to/install-pipx.html) (macOS:
`brew install pipx && pipx ensurepath`).

### Use it from Claude Code — or Codex

    dirtywork init --repo .

installs the `dirtywork` skill for Claude Code — in your home (`~/.claude/skills/dirtywork/`) and,
with `--repo`, in the project — so Claude knows how to brief a run, read its JSON, review the
worktree, resume with feedback and record a verdict. Ask it to delegate a task to dirtywork. Codex
CLI, Gemini CLI, Cursor, Copilot and Grok Build read the same file from one shared directory:
`dirtywork init --agent codex --repo .` writes it to `.agents/skills/dirtywork/` (home and project),
and `--agent gemini|cursor|copilot|grok` write those same two files. Codex CLI has driven a real run this
way *(one report, 2026-08-29: brief → run → host verify → verdict on a Vite project; the worker image
needed Node 22 for it, hence 0.13)*. So has Grok Build, in two small test projects *(2026-12-29: it
also turned down a run whose tests passed but whose result was wrong, and sent it back with
feedback)*. Gemini CLI, Cursor and Copilot read the same file — not yet
tried here; reports welcome. The full reference is `dirtywork contract`. The skill's run template
carries `--provider`/`--base-url`, so Ollama and other endpoints need no hand edits. The
walkthrough, from LM Studio to the first delegated task:
[Orchestrator setup](https://github.com/JimboSchneider/dirtywork/blob/main/docs/orchestrator-setup.md).

**`init` configures nothing.** It writes one Markdown file that Claude Code loads by name;
`contract` only prints. Which model, provider, sandbox and image a run uses are flags on
`dirtywork run`, every time — there is no config file. If both a personal and a project copy exist,
Claude Code loads the personal one, so put your own tweaks (a default `--model`, say) in
`~/.claude/skills/dirtywork/SKILL.md`, not the committed copy.

**Re-run `dirtywork init` after every upgrade.** The skill is a file on disk, written by the
version that installed it. `pipx upgrade` replaces the wheel and leaves that file alone, so until
you re-run `init`, Claude is driving the new release with the old release's instructions — flags,
JSON fields and exit codes it describes may no longer match. `init` is safe to repeat: it refreshes
a copy you haven't edited, leaves a current one alone, and refuses to overwrite one you changed
unless you pass `--force`; it prints one line per file saying which.

**pipx (straight from GitHub, unreleased `main`):**

    pipx install git+https://github.com/JimboSchneider/dirtywork

**From source (for hacking on dirtywork itself):**

    git clone https://github.com/JimboSchneider/dirtywork
    cd dirtywork
    chmod +x bin/dirtywork
    ln -sf "$PWD/bin/dirtywork" ~/.local/bin/dirtywork

The launcher is self-locating, so this works from any clone location. Note
that whatever branch or working tree is checked out becomes "the tool" —
prefer the pipx install for day-to-day use and run `bin/dirtywork` from the
clone explicitly when testing unreleased changes.

## Use

    dirtywork run --repo ~/repos/someproject "Add a unit test for X"

- **Watch a run:** `tail -f` the transcript path printed on stderr.
- **Open the dashboard:** `dirtywork dashboard --open` — live activity,
  verification evidence and recorded review outcomes, with persistent themes.
  Runs locally at `http://127.0.0.1:8765`; reads your existing run records.
- **Review a run:** `git -C <worktree> diff`, read the transcript, run the
  repo's tests — then commit the branch or discard it.
- **Time the review:** `dirtywork runs review-start <slug>` before inspecting
  the result; `dirtywork runs verdict <slug> accept|reject` saves the elapsed
  review time for the dashboard.
- **Clean up a run:** `dirtywork runs clean <slug>`.

### Worker Observatory

The Worker Observatory is dirtywork’s local dashboard for watching runs and
reviewing their results in your browser. It is included in dirtywork 0.14.0
and later through the normal `pipx install dirtywork`. Existing users can
run `pipx upgrade dirtywork`, then launch:

    dirtywork dashboard --open

It opens at `http://127.0.0.1:8765` and reads your existing run records. While
it is running, the view refreshes every three seconds.

- **See what needs you:** one line says how many runs are working and how many
  wait for your review. Runs are listed by day, with how each one ended.
  Benchmarks and demos are counted apart.
- **Know when a run ends:** the browser tab shows it, and you can switch on a
  notification that opens the run when you click it.
- **Watch active work:** follow elapsed worker time, the activity stream and
  a timeline of model actions, tools and verification events.
- **Focus on a repository:** scope the run list, counts, Outcomes and token
  totals to a saved repository path. Active, Needs review, a batch and search
  further narrow the list within that scope. Each run shows its repository,
  worktree and branch.
- **Inspect results:** view verification evidence and PR-style file diffs
  with line numbers and highlighted additions and removals. New runs publish
  live snapshots after edits and commands; completed Docker runs use their
  saved export. Older runs show saved patches when available.
- **Review in the browser:** choose **Start Review**, then **Accept** or
  **Reject** to stop the timer and record the review outcome, elapsed review
  time and an optional note. The buttons follow you through the diff, and
  **Next run to review** takes you to the next one. Merging changes, retrying the task and cleaning
  up the worker’s workspace are separate steps for you or your AI agent.
- **Understand outcomes:** compare recorded outcomes, worker and review
  times, and tokens offloaded to workers. Token usage is a proxy for offloaded
  work, not a measurement of net token savings.
- **Find good offloading candidates:** Outcomes groups real work by task type,
  showing acceptance, review effort, and distinct task samples. Types are
  suggested locally from the full brief and can be corrected on each run.
- **Choose your appearance:** Ion, Orchid and Terminal themes support light,
  dark and system appearance, with your preferences remembered locally.

The server binds only to your computer’s loopback interface. It runs until
stopped; automatic startup is a separate setup step. For ports, custom run
folders and metric definitions, see the [dashboard operating guide](https://github.com/JimboSchneider/dirtywork/blob/main/docs/operating.md#dashboard).

### The review→fix loop

- `dirtywork resume <slug> --feedback "…"` — send the same worktree back to
  the worker with your review notes.
- `dirtywork run --branch-from @<slug> "…"` — start a fresh run from what an
  earlier run produced.
- `dirtywork runs snapshot <slug>` — commit a run's worktree onto its own
  branch by hand, without a full resume.
- `--verify "<cmd>"` — make your gate the harness's gate; a failing command
  comes back to the worker as a fix round before the run ends.

### Several briefs at once

`dirtywork batch` (new in 0.16.0) starts many small, independent jobs in one
repository, keeps four of them working at a time, and gives you one report:

    dirtywork batch briefs.json --repo ~/repos/site --name footer-links --verify "node --test"

`briefs.json` is a list. A brief can bring its own check, model or limits:

```json
[
  {"task": "In about.html add the privacy link to the footer ..."},
  {"task_file": "briefs/sitemap.md", "verify": "node scripts/check-sitemap.js"}
]
```

- **Nothing starts when a brief is wrong.** Each wrong brief is listed by its
  number, with its first problem.
- **Each brief is an ordinary run** in its own worktree. You review, resume and
  judge it like any other. `dirtywork runs list --batch footer-links` shows them
  together, and so does the **Batch** choice in the dashboard.
- **Ctrl-C stops the whole batch** and still gives you the report.

How to write the briefs and how many to run at once:
[Running several briefs at once](https://github.com/JimboSchneider/dirtywork/blob/main/docs/operating.md#running-several-briefs-at-once).

### When a run is stopped partway

Unfinished work never counts as accepted. A stopped run ends as `interrupted`,
gets no verdict, and leaves its files uncommitted in its own worktree.

- **After Ctrl-C:** the files written so far are in the run's worktree. Look at
  them with `git -C <worktree> status`; new files do not show in `git diff`.
- **After a hard kill or a power cut:** the record still says `running`, and in
  Docker mode (the default) the work may exist only in the run's Docker volume.
  `dirtywork runs export <slug>` copies it into the worktree and closes the
  record; `resume` refuses until you do. With `--sandbox none` the files are
  already in the worktree, and `dirtywork runs end <slug>` closes the record.
- **Carry on:** `dirtywork resume <slug>` continues in the same worktree.
- **Drop it:** `dirtywork runs clean <slug> --force` deletes the worktree with
  the unfinished files, the branch and the run's record. Without `--force` it
  keeps them.

More on this in [Resuming a run](https://github.com/JimboSchneider/dirtywork/blob/main/docs/operating.md#resuming-a-run).

Everything else — resuming, the `runs` subcommands, benchmarking,
troubleshooting: [docs/operating.md](https://github.com/JimboSchneider/dirtywork/blob/main/docs/operating.md); every flag, the
stdout JSON and exit codes: [the machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md).

## How a run works

1. **Preflight** — model server reachable, model loaded, repo valid. Any
   failure exits 2 with nothing created.
2. **Worktree** — a fresh worktree at `<repo>/.worktrees/dw-<slug>` on new
   branch `dirtywork/<slug>`, branched from `--branch-from` (default:
   repo HEAD). In docker mode (the default) the worktree stays empty
   (only its `.git` file) for the whole run — the worker's tree lives on a
   Docker volume and reaches the worktree only via the validated export
   after the run ends. `.worktrees/` is added to the repo's local
   `.git/info/exclude` automatically. If the repo has a `CLAUDE.md` or
   `AGENTS.md` at its base commit, its content is injected into the
   worker's system prompt so it inherits your conventions.
3. **The loop** — the model gets eleven tools (`read_file`, `write_file`,
   `append_file`, `edit_file`, `apply_edits`, `insert_before`, `insert_after`,
   `list_dir`, `grep`, `bash`, `finish`) via OpenAI function-calling.
   `append_file` adds text verbatim to the end of an existing file, so a file
   larger than one reply is `write_file` for the first part and `append_file`
   for each part after it — the recovery a truncated `write_file` is now told
   to use by name, in a message that states the `--max-tokens` cap and a
   chunk size to stay under (1.0, #65).
   `insert_before`/`insert_after` add
   whole lines around a unique anchor without touching the anchor's own line
   — the primitive for "add a line here", which `edit_file` could only express
   as a replace. `apply_edits` takes a brief's whole numbered list of exact
   replacements to one file in a single call, applied in order, all-or-nothing:
   if any `old` does not match exactly once at its turn, nothing is written and
   the result names the first failure. Since 0.10 every file write is staged
   in a temp file and promoted atomically, so a run killed mid-write leaves
   the file byte-identical instead of truncated. Every successful
   `edit_file`/`apply_edits`/`write_file`/`append_file`/`insert_*` result
   echoes a capped unified diff of what actually changed, so a replace that
   silently deleted a line is visible to the worker in the same turn — except
   `write_file` on a NEW file, which has nothing to diff against and reports
   its byte and line count instead.
   Context is budgeted per model — dirtywork asks the server what window it
   actually loaded and reports both the value and its source, and the payload's
   `trimmed_turns` says on how many turns the oldest tool results had to be
   dropped to fit. Three consecutive tool failures of one kind (malformed
   call, malformed arguments, unknown tool, bad arguments, empty reply) or
   six in total abort the run, or six cut-off replies at `--max-tokens` (1.0,
   #65). The model ends a run by calling the
   `finish(summary=...)` tool (a plain reply with no tool call also ends it);
   an empty, think-only, or truncated reply, or a tool call written as text,
   is sent back with a one-line nudge instead of being treated as completion.
4. **No auto-commit** — changes stay uncommitted in the worktree; the
   transcript lands at `~/.dirtywork/runs/<slug>/transcript.jsonl`
   (outside the worktree, so it can never pollute the diff).

## Development

    python3 -m pytest                    # unit suite (no LM Studio or Docker needed)
    python3 -m pytest -m live -v         # live suite (requires LM Studio running;
                                          # includes a real end-to-end agent run)
    python3 -m pytest -m docker -v       # docker suite (requires a running Docker
                                          # daemon; host-sentinel and lifecycle tests)
    python3 -m pytest -m ollama -v       # ollama suite (requires a running Ollama
                                          # server; opt-in, same shape as -m live)

Design docs: `docs/superpowers/specs/2026-08-13-localagent-design.md`
(architecture and contracts) and
`docs/superpowers/plans/2026-08-14-localagent.md` (implementation plan).

## The story

dirtywork's first version was designed, built, reviewed, and shipped in a
single day — by the exact orchestrator/worker pattern it implements — and
its first production run surfaced a real cent-level rounding bug in the
invoicing app it was pointed at. That was v0.1. Since then the work has been
the unglamorous kind: hardening the host mode (0.3), putting the worker in a
container (0.4), and running the tool against its own security plans, task
by task, with a frontier model planning and reviewing, a local model doing
the typing, and every decision on the record — reviews, ledgers, a
scoreboard, and a release gate that runs on real Docker. The postmortems:
[building localagent](https://dirtywork.run/building-localagent.html),
[the tool renamed itself](https://dirtywork.run/the-tool-renamed-itself.html),
and the process record for the sandbox work in
[`docs/superpowers/bench/`](https://github.com/JimboSchneider/dirtywork/tree/main/docs/superpowers/bench/).
The same record as pages you can open, failures included:
[claude.ai/u/jimboschneider](https://claude.ai/u/jimboschneider).

In August 2026 the project was renamed **dirtywork** — same tool, a name that says what it does.

## Contributing

Issues and PRs welcome. Ground rules:

- Runtime stays **stdlib-only** — that zero-dependency install is a feature,
  not an accident. Dev-only dependencies (pytest) are fine.
- `python3 -m pytest` must be green; if your change touches the model-facing
  path, run the live suite too (`python3 -m pytest -m live -v`, needs a
  running LM Studio).
- A test reaches a real Docker daemon only when it carries
  `@pytest.mark.docker`. Any other test that starts a `docker` process fails,
  and the message names the command (`tests/conftest.py`). Fake the call
  instead: `tests/fake_docker.py` and `tests/docker_fakes.py` hold the fakes.
- Tool functions never raise; the client raises `LLMError` only; stdout is
  exactly one JSON object post-preflight. These contracts have tests — keep
  them green.

## License

[MIT](https://github.com/JimboSchneider/dirtywork/blob/main/LICENSE) © 2026 Dirt Simple Solutions, LLC
