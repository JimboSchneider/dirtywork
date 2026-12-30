# Set up a frontier agent as your dirtywork orchestrator

Here is the idea in one breath: a frontier coding agent (Claude Code, Codex
CLI or Grok Build, say) does the thinking — picks the task, writes the brief,
reviews the result — and a local model on your own machine does the typing,
inside a sandbox, for free. You review the diff and
merge what survives. This page gets you there. It is the setup I use to build
dirtywork itself.

You need dirtywork 0.12.0 or later — 0.13.0 for anything but Claude
Code. Not counting the model download, the
whole thing takes a few minutes.

On Windows, do all of this inside WSL2, with the repository there too. The
model server can stay on Windows. The README says
[what to get right](https://github.com/JimboSchneider/dirtywork/blob/main/README.md#platform-support).
Outside WSL2, dirtywork is not supported.

## You need three things

**A local model.** Install [LM Studio](https://lmstudio.ai), its newer agent
app [Bionic](https://lmstudio.ai/docs/bionic), or [Ollama](https://ollama.com),
pull a model that can call tools, and have it serving. dirtywork talks to
`localhost:1234`, where LM Studio and Bionic serve, unless you say otherwise:
`--provider ollama` for Ollama, `--base-url <url>` for any other
OpenAI-compatible server (or a Bionic that opened another port). I run
`qwen/qwen3.6-35b-a3b` on Bionic; `qwen/qwen3-coder-next` (dirtywork's
default) and `mistralai/devstral-small-2-2512` are the others I test with. Load one
model with as much context as your machine can hold rather than two small
ones — the difference is measured in
[the operating guide](operating.md#sizing-the-context-window).

**Docker.** Docker Desktop or `dockerd`, running. That is where the worker
lives: no network (unless you pass `--allow-network` on purpose), no access
to your home directory, just the repo. The
worker image downloads itself the first time you run.

**dirtywork.**

    pipx install dirtywork
    dirtywork --version

If the second line says `command not found`, run `pipx ensurepath` and open a
new terminal.

Quick check that all three are awake (the first line is for LM Studio and
Bionic; on Ollama it is `ollama ps`):

    curl -s http://localhost:1234/v1/models
    docker info
    dirtywork --version

## Teach your agent the loop

Go to a project and run the line for your agent:

    cd ~/repos/yourproject
    dirtywork init --repo .                 # Claude Code (the default)
    dirtywork init --agent codex --repo .   # Codex CLI, Grok Build and the rest

You'll see two lines. For Claude Code:

    wrote: /Users/you/.claude/skills/dirtywork/SKILL.md
    wrote: /Users/you/repos/yourproject/.claude/skills/dirtywork/SKILL.md

For the others, the same two files under `.agents/skills/` instead of
`.claude/skills/`.

That file is a *skill* — a short set of instructions, in the
[Agent Skills](https://agentskills.io) layout, that your agent reads when a
task looks like "hand this to dirtywork". The home copy follows you into
every project; the project copy travels with the repo. Commit the project
copy, and everyone who clones the repo gets an agent that already knows how
to drive.

The skill tells the agent to check that your model server and Docker are up, read
`dirtywork contract` (the full flag reference for the version you installed)
instead of guessing, write a brief that names files and tests, run, read the
result, review the diff, send the worker back with feedback if it's close,
and record a verdict. It's project-neutral — no paths, no model names, nothing
about my machine.

One thing to know about where instructions go: your project's `CLAUDE.md`
(or `AGENTS.md`) is handed to the *worker* at the start of every run so it
inherits your conventions. That's the place for "we use pytest, four-space
indents, no new dependencies" — not for orchestrator instructions. Leave the
driving to the skill.

## Which agents read it

Claude Code reads the skill from `.claude/skills/`. Codex CLI, Gemini CLI,
Cursor, GitHub Copilot and Grok Build all look in one shared directory,
`.agents/skills/`, so one `dirtywork init --agent codex` covers all five.
`--agent gemini`, `--agent cursor`, `--agent copilot` and `--agent grok` write
those same two files (`init` will say `up to date:`). The file is byte-for-byte what
`--agent claude` writes; only the directory differs. What each tool does with
it:

- **Claude Code** picks it up on its own when a request matches the
  description.
- **Codex CLI** lists it as `$dirtywork` and picks it on its own when a
  request matches the description.
- **Gemini CLI** asks you to confirm the first time it activates the skill —
  you'll see the name, the description and the path. `/skills list` shows it.
- **Cursor** and **Copilot** show it in the `/` menu and can pick it on their
  own. For Copilot that means the CLI or VS Code's agent mode; the cloud agent
  runs on GitHub's machines and can't reach your model server or Docker.
- **Grok Build** read it as soon as I asked for dirtywork by name. It looks in
  `.claude/skills` too; with a copy in both places, it used the shared one, so
  keep that one up to date.

I drive dirtywork with Claude Code day to day. Of the others, Codex CLI and
Grok Build are the ones I've watched do it. Codex CLI (one run,
2026-08-29) picked the skill up from `.agents/skills`, wrote the brief, ran,
checked the result on the host and recorded the verdict. Grok Build (two small
test projects, 2026-12-29) did the same, and it turned down a run whose tests
passed but whose result was wrong, sent it back with feedback, and checked the
second try. The other three read the same file; I haven't run them.

The rule is the same everywhere: the skill never goes into `AGENTS.md` or
`CLAUDE.md`, because dirtywork hands those to the *worker* on every run.
`init` never writes there. Needs 0.13.0 or later.

## Try it

Open your agent in the repo and ask for something small:

> Use dirtywork to add a unit test for `parse_duration` in `tests/test_config.py`.

Here is what should happen. The agent checks the prerequisites, writes a brief
that names the file and the test, and calls `dirtywork run`. You'll see a
transcript path on the terminal; `tail -f` it if you want to watch the local
model work. A few minutes later the agent reads the result, looks at the diff,
runs your tests, and either sends the worker back with a note ("the test
doesn't cover the negative case") or tells you it's done and there's a
`dirtywork/<slug>` branch to look at.

Then you do the part that doesn't change: read the diff like it came from a
contributor, and merge only what you'd merge from a person. Every run leaves a
transcript and a verdict; `dirtywork runs list` shows them all.

## How I use it

None of this is required, but it's what makes the setup stick for me.

- dirtywork's own [`CLAUDE.md`](https://github.com/JimboSchneider/dirtywork/blob/main/CLAUDE.md)
  says every code change is made by running the released dirtywork against
  the checkout, with Claude as planner and reviewer, never implementer. The
  worker sees that rule, which is fine — it's project policy. The mechanics
  stay in the skill.
- I spend the frontier model's tokens on the spec, the plan and the review.
  The briefs go into the plan word for word before a single run starts, so a
  cheaper session can execute them later.
- I keep receipts: turns, wall time, tokens per second, whether the tests
  passed, one row per run. That's where the numbers in the
  [essays](https://dirtywork.run) come from.
- Independent briefs run at the same time. LM Studio serves several requests
  per loaded model. Two tasks in one brief is the mistake I keep making anyway.

## Good to know

- **Upgrades.** After `pipx upgrade dirtywork`, run `dirtywork init` again.
  The upgrade replaces the wheel, not the skill file it wrote, so until you
  do, your agent is driving the new release with the old release's instructions.
  `init` refreshes a copy you haven't touched, leaves a current one alone, and
  won't overwrite one you edited unless you pass `--force`. It tells you
  which happened, one line per file.
- **Other providers.** The skill's run template carries `--provider` and
  `--base-url`, and its first-run check covers LM Studio, Ollama and any
  other OpenAI-compatible endpoint — it asks rather than guessing when more
  than one is running. If you added a `--provider` line by hand under 0.12,
  `init` will now report your copy as locally modified; `--force` takes the
  new template, which has the line. One more thing the skill says, because
  it bit a user: `resume` inherits `--provider` but not a custom
  `--base-url`, so that URL goes on every resume.
- **The worker can't install things.** The sandbox is offline by default
  (`--allow-network` is the deliberate exception). If
  your tests need a tool the image lacks — pytest, say — build a derived image
  once (a five-line Dockerfile in the
  [worker image guide](https://github.com/JimboSchneider/dirtywork/blob/main/docker/README.md#derived-images-extra-packages))
  and pass it with `--image`.
- **The project skill is a file in the repo** — under `.claude/` or
  `.agents/` — so a worker can read it like any other file. Its first
  paragraph tells a worker to ignore it. That's a polite request, not a
  wall; hiding it from the worker for real is
  [#84](https://github.com/JimboSchneider/dirtywork/issues/84).
- **Your agent doesn't seem to know about dirtywork.** Check that the skill
  file exists (`~/.claude/skills/dirtywork/SKILL.md` for Claude Code,
  `~/.agents/skills/dirtywork/SKILL.md` for the others), then start a fresh
  session and ask it to delegate something.
- Everything else: the [operating guide](operating.md).

## Before 0.12.0

Kept for the record. Until 0.12.0 there was no `dirtywork init` and no
skill in the wheel. To get Claude Code driving dirtywork you had to write
the instructions yourself — condense the operating guide and the machine
contract into a user-level file (`~/.claude/CLAUDE.md`, or a hand-made
`~/.claude/skills/dirtywork/SKILL.md`), keep it in step with each release by
hand, and remember not to put it in the project's `CLAUDE.md`, where the
worker would read it on every run. That is how I ran it for the first
eleven minor versions, with the details living in one machine's memory. None of
it is needed any more; `dirtywork init` is the product's copy of that file.
