# Operating dirtywork

Day-to-day usage once dirtywork is installed: running a task, reviewing and resuming a run, the `runs` subcommands, benchmarking, and troubleshooting.

## Use

    dirtywork run --repo ~/repos/someproject "Add a unit test for X"

> See [Security & trust](security.md#security--trust) — docker mode does not protect
> repository-history confidentiality.

- **Watch a run:** `tail -f` the transcript path printed on stderr. Control
  characters and the characters that reorder or hide text are written there
  as JSON escapes (`\uNNNN`, or a short form such as `\t`), so they are not
  sent to your terminal.
- **Review a run:** `git -C <worktree> diff`, read the transcript, run the
  repo's tests — then commit the branch or discard it. (The worktree is
  only populated after the run ends, once the export step completes.)
- **Cap hidden reasoning:** models that reason by default can spend the whole
  `--max-tokens` budget before a tool call. `--reasoning-effort <value>` sends
  `reasoning_effort` on every request (`none`, `low`, `medium`, `high` are
  typical; the value is passed through unvalidated and omitted when unset).
  The openai and ollama providers send it, anthropic ignores it. It is recorded
  on `run_start` and, since 0.16.0, in `run.json`, so `dirtywork runs show`
  prints it. `resume` does not inherit it, like `--temperature`.

  > **The worker cannot install dependencies in docker mode** (`--network none`,
  > no host directories mounted); it can only run what the image ships — git,
  > bash, coreutils, findutils, python3, node/npm (Node 22), the .NET SDKs (8.0 and 10.0
  > since the `:0.11` image; the old `:0.10` image had 8.0 only), ripgrep, jq,
  > uuid-runtime, shellcheck and curl. Always run the repo's own gate yourself
  > on the exported worktree, or pass it as [`--verify`](#verifying-a-run). For
  > a Node repo whose gate needs `node_modules`, symlink your own into the
  > exported worktree for the gate and remove it afterwards — a `node_modules/`
  > gitignore pattern does **not** match a symlink, so a forgotten one shows up
  > as an untracked path. If the gate needs a tool the image lacks, build a
  > derived image (see the recipe next to `--image` in [Machine
  > contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md#machine-contract)).
- **A long task:** `--task-file PATH` (new in 0.16.0) reads it from a UTF-8 file, in
  place of the text on the command line. The limit is 64,000 characters.
- **Many small tasks:** see [Running several briefs at once](#running-several-briefs-at-once).
- **Clean up a run:** `dirtywork runs clean <slug>` — see
  [Inspecting, cleaning up and re-exporting runs](#inspecting-cleaning-up-and-re-exporting-runs)
  for the safety rules and the rest of the `runs` subcommands.

- **All flags, stdout JSON, exit codes, transcript events:** see
  [Machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md#machine-contract).

## Dashboard

    dirtywork dashboard --open

Opens a local dashboard at `http://127.0.0.1:8765`. Leave the command running
while viewing it; Ctrl-C stops the server. To use an available port or another
records directory:

    dirtywork dashboard --port 0 --runs-dir /path/to/runs --open

The **Repository** selector scopes the run list and its counts, Outcomes,
offloading fit and lifetime token totals. **All repositories** includes every
saved run; choose a repository to focus those views. Repositories are grouped
by the exact repository path saved in each run, without discovering Git
repositories or external worktrees. Paths recorded differently remain separate
choices. Runs without a recorded repository have their own selectable group.
The selected run shows its recorded repository, worktree and branch explicitly;
missing values show **Not recorded**.

**Run activity** opens with one line: how many runs are working, how many may
still be working, and how many wait for review in the chosen repository.
**Review the newest** opens the newest run that waits. The line is hidden while
the dashboard cannot be reached.

The run list is grouped by day, in your computer's time zone. It lists every run
of today and yesterday, and at least eight; **Show more runs** adds twenty. Each
run shows when it started, its worker time, its review label and how it ended.
Search finds a run by task, slug, model, repository, worktree, branch, task type,
date, batch or any of those status words. The Active, Needs review and All filters and
search narrow only the run list within the repository scope; they do not change
Outcomes or token totals.

**Batch** (new in 0.16.0) appears above the search when the chosen repository has runs
of a [batch](#running-several-briefs-at-once). Choose one, and the list, its three counts, the
search and **Next run to review** stay inside it. When nothing in the batch waits any
more, the button goes on to the next run outside it and says so. The line at the top,
Outcomes and the token totals still cover the whole repository. Newest batches come
first, and with all repositories shown each one names its repository. A clicked
notification or **Review the newest** that opens a run outside the batch, or choosing
another repository, sets it back to **All runs**. The details of a run name its batch.

A finished worker is not an accepted result, so the two are said apart:

| Label | Meaning |
|---|---|
| Needs review | ended, no verdict, and nothing else below applies |
| In review | the review timer was started, no verdict yet |
| Accepted, Rejected, Cleanup | the recorded verdict |
| Superseded | a later run continued this one |
| Benchmark or demo | no verdict, and not counted as waiting |

A run whose worker never started, because its container failed to start for example,
has no label here and does not wait for a review: there is nothing to look at, and the
run itself says **Nothing to review**. (A resume that was killed during its setup says
**Not open for review** until you close it with `runs end`.) That needs proof in the run's
own records. When the transcript is missing, when it or `run.json` is damaged, or when a
first run was killed before it recorded an end, the run stays on the list. After a `resume`
that never started, the earlier run waits for its review as before. Only when that run's
record is gone (after you cleaned that run, for example), or an older version has already
marked it as continued, does the failed resume stay on the list, because it may then be the
only entry that leads to the work. If you have cleaned the earlier run, clean the failed
resume too.

The ending beside it is the recorded status in words, such as **Worker finished**,
**Check failed**, **Stopped at the turn limit** or **Changes could not be
exported**. A run that stored no reason reads **Ending not recorded**. Hover over
the words to see the stored value.

Benchmarks and demos do not wait for review: a run whose task type is **Demos &
benchmarks** is left out of the top line, the Needs review filter and the
next-run button, and Outcomes counts it by itself. You can still give it a
verdict. Choosing another **Task type** puts it on the list, and choosing Demos &
benchmarks takes a run off it. A trial run in a temporary folder is not
recognised by itself; set its type, or give it a verdict.

The selected run shows its start, worker duration, observed turns and tool results, the latest 60 transcript
events, recorded verification, final token totals, changed files and the review
verdict. New records and appended events appear on the next three-second refresh
while the page is visible. Events are flushed at turn boundaries, so this is not
a token-by-token stream. Result previews are the evidence saved by dirtywork,
not a new execution of the commands.

Use **View edit** on a file-edit result to see line numbers, added and removed
lines, and a short change summary. It shows that individual edit; **File changes**
shows the cumulative run diff. Limited edit previews are labeled **Partial preview**.
Other tool results use **View output** and retain their recorded text.

The **Run timeline** beside the activity stream plots recorded timestamps in
separate lanes for run lifecycle, model replies, tool results, harness
interventions and verification. Select a marker by mouse or keyboard to
see its elapsed time. It uses the selected theme, refreshes with the stream and
stacks above it on small screens. A running process advances the time axis even
while waiting for the next flushed turn. Markers show when events were recorded;
gaps are unclassified time, not measured inference or tool durations. Review
history appears separately below the worker timeline, with recorded review
times available on selection. Events without usable timestamps are
counted in the note, and the timeline retains the latest 2,000 transcript events
independently of the activity stream's 60-event window.

**Outcomes** separates worker completion from review acceptance. Acceptance uses
only `accept` and `reject` verdicts; `cleanup` is reported separately. Worker-time
medians include ended runs with recorded or derivable duration, including failed
runs. Review-time medians use only accept/reject runs with `review_seconds`.
Every median shows its sample count; missing evidence displays as a dash. Model
comparisons describe different tasks, not a controlled benchmark. Record reviews
with `dirtywork runs verdict <slug> accept --review-seconds 42` (or `reject`), or
start the review timer first (see below). A verdict needs one of the two.

**Offloading fit** groups task types by acceptance and median review time. High
acceptance with short reviews is a useful signal when choosing work to delegate.
The comparison suggests a primary type from the full brief using local rules,
without another model call. Prescribed edits, bug fixes, features, tests,
documentation, refactoring and maintenance are separate types; ambiguous briefs
remain **Other / unclear**. Suggestions can be wrong: use **Task type** on any run
to save a correction, or choose **Use automatic suggestion** to reset it. Labels
can be changed independently of review decisions, including on active runs.

Demos and benchmark fixtures are excluded from this comparison. Acceptance is
accepted attempts divided by accepted and rejected attempts; cleanup and pending
runs do not enter that rate or review medians. Repeated attempts remain visible
as run counts alongside distinct full briefs (whitespace differences are ignored).
Missing timing is **Not timed**, never zero. Counts show how many reviews and
distinct briefs have timing. A type needs five distinct reviewed briefs and five
distinct timed briefs before leaving **Limited data**; this is a coverage rule,
not a statistical guarantee. The chart plots only measured pairs, with hollow
points for limited samples. Compare higher acceptance and shorter review effort;
these observations do not measure net time saved or control for model/task difficulty.

Saved overrides are written to `run.json`; automatic suggestions are computed at
read time and leave old records untouched. Both views refresh every three seconds.

To track future review durations automatically, start the timer before inspecting
the result, then record the verdict when you finish:

    dirtywork runs review-start <slug>
    # Read the diff, inspect the transcript, and run your checks.
    dirtywork runs verdict <slug> accept --note "Reviewed and verified"

`review-start` does not reset a timer that is already running, and refuses runs
still marked `running` or already carrying a verdict. The verdict saves elapsed
wall-clock seconds since that explicit start, including time spent on checks and
any pauses. `--review-seconds` can be given instead of a timer, or to override
it, with a finite, non-negative duration. With neither a started timer nor
`--review-seconds`, `runs verdict` exits 2 and writes nothing, and `cleanup` is
held to the same rule. A run that already has a verdict is refused, whatever the
new verdict is. A malformed or future timer must be corrected with an explicit
duration.

The time under the selected run's **Review verdict** counts upward while review is
in progress; the review timeline includes its start marker and the header counts reviewing runs.
Once an accept/reject verdict is saved, its duration contributes to the review-time
median. Old untimed reviews remain unknown: worker completion to verdict includes
queueing time and is a separate measurement.

You can also review entirely in the dashboard. Select a finished, unreviewed run,
click **Start Review**, inspect its evidence, optionally write a review note, then
choose **Accept** or **Reject**. The timer stops and the verdict, note and duration
are saved to that run's `run.json`. While the timer runs, a small row with the time,
the two buttons and the note stays at the top of the window, so you can decide from
anywhere in the diff; in a very low window it stays in its place. **Open all files**
opens every changed file at once. After a decision, **Next run to review** opens the
next older run that waits within the current filter and search, then the newest. When
only runs outside the filter are left, the button says so. It never starts a timer by
itself. Decision buttons stay disabled until review
starts (the dashboard always needs its timer); running and
already-reviewed runs cannot be changed through these controls.
Repeated requests for the same decision preserve the saved result. A different
decision cannot overwrite it through the dashboard. Neither button merges changes,
executes tests, cleans up worktrees or deletes files. Draft notes survive polling,
run switches and a reload of the page in the same tab; they are saved only with a
decision. If the run got its verdict elsewhere, the page says that your note was not
saved and keeps it in sight, so that you can copy it.
The shipped orchestrator skill includes the timer workflow; refresh installed
copies with `dirtywork init` after installing this version. Older tools can still
use measured elapsed seconds with the existing `--review-seconds` flag; with the
timer not started, a verdict needs that flag.

**Tokens offloaded**, at the top of Outcomes, is the sum of recorded worker input and output tokens across
runs in the repository scope with both usage values available, including rejected
runs. The accepted-work subtotal uses only `accept` verdicts, and coverage shows
how many records contribute.
Missing or partial usage is excluded; recorded zero remains zero. Totals refresh
when `run_end.usage` is written, not during inference. Usage is the harness's saved
provider counts (providers that omit usage may have recorded zeros). Input tokens
include repeated context across turns. This is gross worker usage, a proxy for
offloaded work, not measured net frontier-token savings: it does not establish what
a frontier model would have used, translate between tokenizers, or deduct the
orchestrator's briefing and review usage.

The Ion, Orchid and Terminal themes and System/Light/Dark appearance are saved in
your browser. Small info buttons beside section titles explain what each section
shows: hover, focus with Tab, or tap to read; Escape or clicking outside dismisses
the explanation. All assets are bundled; no frontend build or external service is
needed. The dashboard reads `~/.dirtywork/runs` by default and writes only review
metadata when you use its review controls. It never starts workers or executes
tools. It listens only on IPv4 loopback, rejects foreign browser origins, and
requires a per-server request token for review actions. Keep it local; it is not an authenticated remote
service.

#### Knowing that a run has ended

While a run is working, the browser tab reads "1 running · dirtywork". When a run
ends while you are in another tab or program, the tab reads "Ended:" and the task
until you come back.

Switch on **Notify me when a run finishes** to get a browser notification as well.
The switch is off at first and is kept in your browser. The browser asks for
permission when you switch it on. Each run is announced once, with its task title and
**Ready for review** or how it ended, and only while the dashboard is not in front of
you. A click opens the run. The tab title and the notifications cover all repositories.

Use **Send a test notification** to see whether they arrive. If nothing appears, check
your computer's notification settings for the browser and any Focus mode: the page
cannot see either.

Known limits:

- Nothing is announced while the page is closed or `dirtywork dashboard` is not
  running.
- While the page is hidden it looks for news about every 30 seconds, and only if a run
  was working when it was hidden. A browser can slow this to once a minute.
- A run that starts and ends between two looks is not announced.
- An ending is announced only after it has stayed the same for about five seconds,
  because the last clean-up can still change it.
- A run that may still be working (see below) is never announced.
- Two open dashboard tabs both announce; the browser shows one notification per run.

A record still marked `running` whose host process has stopped reads **Interrupted**.
Without PID evidence it reads **Running, not confirmed**. A live PID is a best-effort
signal (operating systems can reuse process IDs). Missing or corrupt evidence is
reported under data notices; other runs remain available. Terminal transcript
evidence takes precedence over a stale `running` label in metadata.

#### Editing files

The worker changes files only through tools — `write_file`, `append_file`,
`edit_file`, `apply_edits`, `insert_before`, `insert_after` — never through
`bash`. A file larger than one reply is `write_file` for the first part and
`append_file` for each part after it; `append_file` adds text verbatim to the
end of an EXISTING file, inserting nothing between the old content and the
new, so `text` needs a leading newline when the file does not end with one.
When a
brief lists several exact replacements in one file, say so and expect one
`apply_edits` call rather than a run of `edit_file` calls: the edits are applied
**in order on the running text** (edit 3 may depend on what edit 1 produced),
each `old` must match exactly once at its turn, and the whole batch is
all-or-nothing before the write — the first failure writes nothing and the
result names it. That is one turn instead of five, and one prompt-cache hit
instead of five, which is most of the difference on a small local model.

> **File writes are atomic as of 0.10.** Every refusal — validation, a
> non-matching `old`, an unreadable or non-UTF-8 file, a result over the 5 MB
> write limit — still happens before the file is opened. And now the write
> itself is staged: `write_file`, `append_file`, `edit_file`, `apply_edits` and
> `insert_*` write into a sibling `.dw-tmp.<name>.<8 hex>` file and promote it
> with an atomic rename, so an I/O error or a kill mid-write leaves the target
> byte-identical instead of truncated. The file's mode is carried across the
> promote (an executable stays executable). In host mode two exceptions keep the
> old behaviour on purpose: a target with more than one hard link is written
> through the shared inode, because that is what a hardlink is *for*; and a
> target in a directory dirtywork cannot write is written in place, because a
> rename is impossible there. In docker mode the rename replaces a hard link with
> a file of its own, and there is no fd fallback: a writable file inside an
> unwritable directory refuses (Permission denied) where host mode writes in
> place. The promote changes the inode, so a background process the worker left
> holding the file open keeps seeing the old content. Recovery for a genuinely bad write is still `git -C <worktree>
> checkout -- <path>` — the worktree is a scratch branch.

#### Verifying a run

    dirtywork run --repo ~/repos/someproject --verify 'npm test' "Add a unit test for X"

`--verify CMD` makes your gate the harness's gate. The moment the worker
declares itself done — `finish(summary=…)` or a plain answer — dirtywork runs
`CMD` inside the sandbox, through the same `bash` path the worker used (same
guardrails, same `--network none`, same budget watchdog), and **before** the
export. A zero exit leaves the run `completed`; anything else ends it
`verify_failed` (exit 1), with the command, its exit code and a 4000-char
output tail in `verify` on the stdout JSON, the `run_end` event and `run.json`.
`--verify-rounds N` (default 1) is how many fix rounds follow a failure: the
default hands the first failure back to the worker — as the `finish` call's
own result when it finished through `finish(summary=…)`, or as the next
message when it answered in prose — naming the command, the exit code and the
output tail, and lets it try once more against the ordinary
`--max-turns`/`--timeout` budget (the command may run N+1 times);
`0` verifies once and ends the run either way. `--verify-timeout S` (default 600, clamped to
1–600) bounds each run. In docker mode the command can only use what the image
ships — see the callout under *Review a run*. `dirtywork resume` inherits the
verify command from the run it continues.

#### The bash tool

`bash(command, timeout=120)` runs one shell command in the worktree. The
per-call `timeout` is the model's to set (default 120 s, maximum 600 s, clamped;
`--timeout` is the separate whole-run wall clock). A command that hits its
timeout is killed (host mode kills its whole process group; in docker mode the
`docker exec` is abandoned, which is why the result is *unknown*, not *failed*)
and returns exactly:

    ERROR: command timed out after 120s — it did not finish and its result is unknown. Re-run it with a larger timeout (up to 600) or split it into smaller commands; do not report it as passed.

**No partial output is appended**, deliberately: the host backend could produce
a tail and the container backend cannot, and a tail is exactly what a small
model reads as "the command's result" when the command never finished. The same
turn also carries a one-line nudge — appended to the turn's last tool result,
so no chat template sees a user message after a tool result (1.0, #60) —
telling the worker in words that the result is unknown and must not be
reported as a pass, the `tool_result` transcript event
carries `timed_out: true`, and the run's `timeouts` counter rises — visible on
the stdout JSON, in `run_end`, in `run.json`, in `dirtywork runs show`
(where the call renders `[timed out]` rather than `[ERROR]`), and in
`dirtywork bench summarize` (a `timeouts=N` token in the FAILURES column, and
the fourth number of the `--compare` harness cell).

A timeout is **not** counted as a model failure: it does not feed the
consecutive-failure abort, and it resets that streak like any other tool call
that executed. It does count toward `--stuck-repeats` — the same command timing
out four times in a row ends the run `stuck`, which is the honest outcome.

In docker mode, only a real expired timeout renders that way; any other docker
failure (a killed container, an exec that could not start) returns
`ERROR: bash failed: …` instead, so an ordinary failure is never read as "it
might still be running".

**Background processes, and git inside the sandbox.** A process cannot outlive
the `bash` call that started it. Host mode SIGKILLs the command's process group;
docker mode (since 1.0, #61) kills every process but the container's tether in
place — a timed-out command's abandoned process included — records them in a
`stray_kill` transcript event, sweeps any stale git lock they left, and tells the
worker on the same turn (`The sandbox killed N background process(es) …`). The
container, its `/tmp` and the worker's git metadata in `/gitdir` all survive a
kill — a `git stash` made before the call pops afterwards — but `/tmp` is not
reclaimed either: a stray that filled it leaves it full until the worker cleans
it or a reset happens. Only when the kill cannot be performed or verified (a
process flood at the pids limit, an unreachable container) or the container ran
out of memory is the container **reset**: the working tree survives, the index,
stashes, local commits and branches are re-initialized from the base commit,
and the worker is told exactly that. The one thing the reaper cannot see is a
background process whose `docker top` command is exactly `cat`; it is not
reported, though it dies with any other stray. Git inside the sandbox behaves
like git anywhere: the worktree is found through the gitfile `/work/.git` →
`/gitdir`, nothing the worker runs inherits `GIT_DIR`/`GIT_WORK_TREE`, and a
`git init` in a temp dir stays there. A nested repository the worker creates
under the worktree (`cargo new`, a fixture, a `git init` in a sub-project) is
exported as plain files — its `.git` entry is dropped and listed in
`dropped_git_entries`, its files (with its own ignore rules plus the top-level
`.gitignore`) come out like any others.

### Resuming a run

A run that ended early (`max_turns`, `stalled`, `timeout`, `interrupted`, a
crash) keeps its worktree. Continue it on the same worktree and branch:

    dirtywork resume <slug>          # slug from the run's stdout JSON / ~/.dirtywork/runs
    dirtywork resume ~/.dirtywork/runs/<slug> --max-turns 60

A resume is a new run (new slug, transcript, run dir, and — in docker mode —
container and volume) whose task is the original task plus a summary of how
the earlier run ended and the tail of its transcript; the model is told to
`git status`/`git diff` first and continue rather than restart. The sandbox
mode is the original run's; `--model` and the other run flags may be
overridden. Refused (exit 2, nothing created) when the earlier run is still
running, its worktree is gone, or its base commit no longer exists.

A Docker run with no finished export (`run.json` names a volume and
`export_status` is not `ok`) may have its work only in the volume, and a resume
could start without it. `resume` looks at the worktree and asks Docker about the
volume.

One state comes first. The worker never started when the transcript can be read,
every line of it that is not empty is an event, and none of them is `run_start`,
`assistant` or `tool_result`. The volume can then hold only a copy of the
repository or, for a resumed run, a copy (maybe a part) of what was in the
worktree after the earlier run. (A transcript that is missing or cannot be read
counts as started.)
`resume` and `runs export` then refuse without asking Docker, and `runs export`
moves and writes nothing:

- The worktree is missing: the message says so and names no run to resume.
- A first run: there is nothing to resume or export. Start a new run.
- A run that is itself a resume: resume the earlier run instead (the message
  names it, and says that the worktree may hold the work of that run or of a
  later one). If a later run came into the worktree, the message names that one.
  If the named run's directory is gone, start a new run with
  `--branch-from @<slug>`.
- A `<worktree>.pre-resume-<slug>` folder of a run that never started can be
  there too: an export that followed a failed setup was cut off. Move everything
  in the folder back into the worktree; where a file is in both places and
  differs, keep the one from the folder. Then remove the empty folder. The
  message says this only when no other run's work came into the worktree after
  that run started. If some did (another run was exported since, say), it says
  to compare the two, as in the paragraph on a resume killed mid-export below.

Otherwise:

- The volume exists: refused, whatever the worktree holds. What to do is in
  the message:
  - The worktree holds only the `.git` file: run `dirtywork runs export <slug>`,
    then resume.
  - The run is itself a resume: run `dirtywork runs export <slug>`. It moves
    what is in the worktree into `<worktree>.pre-resume-<slug>`. Then run
    `resume` again; it says what to do with that folder.
  - A later run came into the worktree: run `dirtywork runs export <slug>`; it
    says what to move out of the worktree first.
  - A first run with files in its worktree and no later run there: the files may
    be only a part of the work. Either move everything except `.git` to a place
    you keep (do not delete it), run `dirtywork runs export <slug>` and resume;
    or, if you have checked that all of the work is in the worktree, remove the
    volume with `docker volume rm dw-<slug>-work` and resume. If Docker says
    that the volume is in use, first remove the leftover containers with
    `docker rm -f dw-<slug> dw-<slug>-export`.
- The volume is gone and the worktree holds only the `.git` file: refused, there
  is nothing to resume from. Start a new run.
- The volume is gone, the worktree has files, and a later run came into it:
  accepted, with a `warning:` line on stderr that names the later run. The
  resume goes on from the files that are there, which may be that run's work.
- The volume is gone, the worktree has files, no later run came into it, and the
  run is a first run: accepted. The resume goes on from those files.
- The volume is gone, the worktree has files, no later run came into it, and the
  run is itself a resume: refused. Do not delete those files, they may be the
  only full copy of a run's work. To go on from them, resume the run this one was
  resumed from, or start a new run with `--branch-from @<slug>`.
- Docker does not answer: refused. Try again when it does.

In docker mode the prior work is moved aside during the final export and put back if that
export fails, so a failed resume leaves the worktree exactly as it was. If a docker
resume is killed mid-export, that stash (`<worktree>.pre-resume-<slug>`, next to the
worktree) still holds the pre-resume content. `resume` then refuses to run again and
says what to do: finish the interrupted run with `runs export` first if it asks for that,
then compare the stash with the worktree. If the worktree is empty or has only a part of
that content, move the stash's content back; otherwise move the stash to a place you
keep, outside `.worktrees/`. Do not delete it: it can be the only full copy of a run's
work. `resume` never deletes a stash it did not create.

**Sending review feedback.** `--feedback TEXT` (or `--feedback-file PATH`, a
UTF-8 file, max 64 000 chars; the two are mutually exclusive) turns a resume
into a review round. The resumed task keeps the original brief, then (1.0)
appends the tail of the earlier run's transcript, the status it ended with,
the reviewer's feedback — framed as *not yet applied* — and a closing
sentence telling the worker to inspect the worktree with `git status`/`git
diff`, apply every item of the feedback and run the check it names, and
nothing else, then call `finish(summary=...)`.

    dirtywork resume <slug> --feedback "You dropped the null check in api.ts; restore it."

The harness will not accept a completion (`finish`, or a plain answer with no
tool call) that changed nothing in the worktree since the resumed run
started (1.0, #66): the first such completion is refused once, with the
reason as its own result or the next user message, and the run continues; a
second one ends the run `unchanged` — exit 1, nothing verified. Resuming a
run that ended `completed` **or `unchanged`** requires feedback — without it
the command refuses (exit 2, nothing created), because a plain resume strips
the feedback block and would let the same non-work end `completed`/`unchanged`
again with nothing new to apply. Every other status resumes with or without
feedback, as before. The feedback text is recorded in the new run's
`run.json` (`feedback`) and its
`run_start` event; both resume markers (`--- RESUMED RUN ---` and
`--- RESUMED RUN: REVIEW FEEDBACK ---`) are stripped from the prior task before
a new block is built, so resuming a resume never accumulates preambles.

Docker-mode limit: export stores files, not the worker's in-container
commits, so a resumed docker worker sees the earlier work as uncommitted
changes against the base commit — not as its old commit history. Host mode
(`--sandbox none`) keeps the real commits.

## Running several briefs at once

`dirtywork batch` (new in 0.16.0) is for many small jobs that do not depend on
each other, all in one repository. It starts an ordinary `dirtywork run` for each,
keeps four working at a time, and ends with one report.

    dirtywork batch briefs.json --repo ~/repos/site --name footer-links --verify "node --test"
    dirtywork batch briefs/*.md --repo ~/repos/site --name footer-links

It does not order the briefs or merge their results. A brief that needs the work of
another belongs in a later batch, or in a run with `--branch-from @<slug>`.

**The briefs.** Either text files with one brief each, or one `.json` file with a list:

```json
[
  {"task": "In about.html add the privacy link to the footer ..."},
  {"task_file": "briefs/sitemap.md", "verify": "node scripts/check-sitemap.js", "max_turns": 20}
]
```

Each entry has either `task` or `task_file`. The path of a `task_file` starts at the
folder of the JSON file. The other keys replace the batch's value for that one brief:
`model`, `reasoning_effort`, `temperature`, `context_window`, `max_tokens`,
`branch_from`, `max_turns`, `timeout`, `stall_turns`, `stuck_repeats`, `verify`,
`verify_rounds` and `verify_timeout`. Everything else, such as the server address, the
sandbox and the memory, is set on the command line for the whole batch, because a
briefs file may come from someone else. [Security](security.md#a-briefs-file-from-someone-else)
says what such a file can and cannot do.

**Before anything starts**, every brief is checked the way `run` checks its own task: the
flags, the repository, the start commit and the model, and then Docker and the image. If
something is wrong, the command exits 2 and leaves nothing behind. It lists each wrong
brief by its number, with the first problem of that brief:

    error: brief 2: 'base_url' cannot be set by a brief
    error: briefs 4, 7: task file 'briefs/empty.md' is empty

**The start commit** is looked up once. All briefs start from it, also when someone
commits while the batch works. Only with `--branch-from @<slug>` does each run take that
run's branch as it is when the run starts.

**Two models.** Give `--model` more than once, and the briefs without a model of their own
take turns. If the models need different flags, put the model and its flags into the
brief instead.

### How many at once

`--jobs` is 4 by default. Two things limit it:

- **The model server.** Keep `--jobs` at or below the number of requests that the server
  works on at the same time. `--timeout` counts the time a run waits for the model, so
  too many jobs can end runs that did nothing wrong.
- **Memory.** Each Docker run may use up to `--memory`, 4 GB by default, and dirtywork does
  not add these up. `docker info --format '{{.MemTotal}}'` prints what Docker has, in
  bytes.

Measured on 2026-12-30 on one Mac, with `qwen/qwen3.6-35b-a3b` on Bionic: ten small edits
took 40 seconds one at a time and 14 seconds four at a time. Four runs that each ran
dirtywork's own test suite, with `--cpus 3 --memory 6g` and 12 cores for Docker, took 214
seconds one after another and 57 seconds side by side.

### While it works, and how to stop it

stderr gets one line when a brief starts and one when it ends. To look into a run, use
`dirtywork runs list --batch <name>` or the dashboard.

- **Ctrl-C once, `kill`, or a closed terminal:** no new brief starts, and the working runs
  are asked to stop. Their work so far is saved, and you still get the report.
- **Ctrl-C twice:** the command ends at once, with exit 130 and no report. The runs still
  end by themselves.
- **`kill -9`:** the working runs carry on to their normal end, and the other briefs never
  start.

### The report

stdout is one JSON object, and `report.json` in `~/.dirtywork/batches/<name>/` holds the
same. It has one short entry for each brief, in the order you gave them, with the
status, the branch, the changed files, whether the check passed, and the worker's last
words. `result_file` names the file with the full result. The fields are in the
[Machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md#machine-contract).

The exit code is 0 when every brief is `completed`, 1 when one is not, and 2 when the
batch was refused.

> **`completed` is not `correct`.** It means that the worker finished and the check
> passed, if there was one. A worker can make up something that it could not find, and a
> weak check lets that through
> ([issue #258](https://github.com/JimboSchneider/dirtywork/issues/258)). Among ten good
> results that is easy to miss, so give each brief a check that fails when the work is
> wrong, and read each diff.

### Reviewing a batch

There is no verdict for a batch: each run gets its own, as in
[Inspecting, cleaning up and re-exporting runs](#inspecting-cleaning-up-and-re-exporting-runs).
In the [dashboard](#dashboard), choose the batch above the search and go through its runs with
**Next run to review**.
A run that you resume stays in the batch. To add a run by hand, start it with
`dirtywork run --batch <name>`. A batch name can be used for one batch only; without
`--name`, dirtywork makes one from the date and the time.

The folder of a batch stays until you delete it. It holds the briefs, the results and what
the runs wrote to stderr, not the work.

## Inspecting, cleaning up and re-exporting runs

Every run leaves a directory under `~/.dirtywork/runs/<slug>/` (`run.json`,
`transcript.jsonl`, and in docker mode `diff.patch`); the `runs` subcommands
work from that directory (plus best-effort docker/git lookups) independently
of whether the run is still going:

- `dirtywork runs list [--repo PATH] [--batch NAME] [--json]` — every run under
  `~/.dirtywork/runs`, or with `--repo` (new in 0.16.0) only those of the
  repository at that path, also when it was deleted since, or with `--batch`
  (new in 0.16.0) only those of that batch: slug,
  status, an `activity_state` (`running`, `inactive`, `unconfirmed`, `ended` or
  `unknown`), when it started, its place in a resume chain, branch, whether the
  worktree still exists, and container/volume state. A run whose `run.json` says
  `running` but whose host process is gone shows `running` with `inactive`. One
  whose transcript holds a complete end shows that end status. `run.json` is
  never rewritten. As of 0.15 control characters and the characters that
  reorder or hide text in any value are printed as `\xNN` or `\uNNNN`
  escapes, and a line break inside a value is shown as `\n`, so a run stays
  on one table row.
- `dirtywork runs end <slug>` or `dirtywork runs end --all` — closes a run that
  is recorded as `running` although its process is gone, after a hard kill or a
  power cut for example. It deletes nothing: the worktree, the container, the
  volume, the verdict and the note stay. The status becomes the end that the
  transcript records, else `interrupted`. The real end time is not known, so
  `ended` is the time of the last transcript entry (unset when there is none).
  When the run has a volume and no finished export, a `note:` line says that the
  volume may hold work and what to do next. It refuses a run whose process is
  alive, one with no usable process id in its record, and one whose transcript
  is there but cannot be read; `--all` skips a run whose process is alive.
  A process id means something only on the machine that started the run. When
  another program has taken over the number, dirtywork sees that by the start of
  the process, which each run records (`host_start`), and a run with a verdict
  counts as over in any case. Only a run without a verdict whose start cannot be
  compared (a record from an older release, or a system that did not say) can
  still be held up by another program: the message names the number so that you
  can look; run the command again when that program has ended. A closed run
  counts in the dashboard's median duration, with the time from its start to its
  last transcript entry.
- `dirtywork runs show <slug> [--diff] [--markdown] [--out FILE]` — the run's
  summary fields, its full `run.json`, and a timeline reconstructed from the
  transcript; `--diff` also prints `diff.patch`. `--markdown` renders the same
  run as a Markdown report instead (header block whose `task` field is a
  one-line preview, a `## Task` section with the full task text, one
  `### Turn N` section per assistant turn, collapsible `<details>` tool
  results, blockquote callouts for nudges/refused calls/sandbox resets/stray kills,
  the harness text a tool result carried to the model (1.0: a fenced
  "harness → model" block), `(sent as: [empty reply])` on a turn the harness
  had to pad, a `## Result` section, and with `--diff` the patch in a fenced
  block) —
  paste-ready for a PR or an issue; `--out FILE` writes it to a file instead
  of stdout. As of 0.15 every view prints control characters and the
  characters that reorder or hide text as `\xNN` or `\uNNNN` escapes, and
  a summary line or timeline line keeps a line break inside a value on one
  line as `\n`; newline and tab are kept. The Markdown file written by
  `--out` is escaped the same way.
- `dirtywork runs export <slug> [--max-worktree-mb 2048] [--max-worktree-files 200000] [--max-patch-mb 10] [--keep-volume]` —
  re-runs the docker export into the worktree for a run whose volume still
  exists (after `export_failed`, or a crash before the export ran); refuses
  a non-empty worktree, a still-running run, or a non-docker-sandbox run.
  `--max-worktree-mb`/`--max-worktree-files` default to the same limits as
  `dirtywork run` — raise them here to retry an export that failed because
  the tree was too big.
  Only one `runs export` or `runs clean` of a run works at a time. A `runs
  export` started while one is going exits 2 with `error: another 'runs export'
  or a 'runs clean' of '<slug>' is in progress; wait for it to finish` and
  touches nothing; `runs clean` prints a `skip:` line and leaves the run alone.
  A run whose worker never started is refused (see
  [Resuming a run](#resuming-a-run)).
  After a successful export the command reads the worktree's git index, so
  `git status` there shows the work as changes against the base commit,
  and only then removes the Docker volume (`--keep-volume` keeps it). A run
  that was still recorded as `running` (after a hard kill or a power cut,
  for example) gets the end its transcript records, or `interrupted` when it
  records none, whether this export succeeds or fails (`export_status` says
  which). The export result then applies as for any run: `completed`
  becomes `export_failed` when the export fails, and `export_failed`
  becomes `completed` after a good export. An `interrupted` run resumes
  with or without `--feedback`. An
  export that fails or is interrupted keeps the volume and leaves the
  worktree as it was, so the command can be run again.
  Ctrl-C ends the command with one line on stderr and exit code 130. If
  the work had not reached the worktree, the line says the export did not
  finish and to run the command again. If it had, the line says the work
  is exported and names what may be left to do by hand: `git -C
  <worktree> read-tree HEAD` if `git status` there looks wrong, `docker
  volume rm dw-<slug>-work` if the volume still exists, and where earlier
  content of the worktree is. Running the command again at that point
  refuses for a first run, because the work is already in the worktree.
  For a resumed run it can export again, and then keeps what was in the
  worktree as described next.
  For a first run with no finished export whose worktree holds files, the
  refusal gives the same two ways on as `resume` does (see
  [Resuming a run](#resuming-a-run)).
  One non-empty worktree is accepted: that of a resumed run whose export
  never finished, as long as no later run came into that worktree. It
  normally holds the content the resume started from. The command moves
  that content into `<worktree>.pre-resume-<slug>`, exports, and prints
  where it is; if the export fails, the content is moved back. Compare
  that folder with the export, then move it to a place you keep, outside
  `.worktrees/`: `resume`, `runs snapshot` and `--branch-from` refuse
  while it is there, and `runs clean` can delete it. If the folder already
  exists, the command refuses and moves nothing. The line that says where
  the earlier content is gets printed whenever that folder is there after
  an export, also when an earlier attempt made it.
  When a later run was started in the same worktree, or was exported into
  it after this run started, the command refuses, because the files there
  may be that run's work. To export anyway, move everything except the
  `.git` file to a place you keep and run the command again.
  When the Docker volume no longer exists there is nothing to export. The
  command says so before it gives any other advice about a worktree with
  content in it, and says what to keep. If Docker answers with any other
  error (a stopped daemon, say), the command exits 2 with `error: cannot
  query docker: <reason>` and changes nothing.
- `dirtywork runs clean <slug>|--all [--force] [--keep-transcript]` —
  remove a run's container, volume, worktree, branch, and run directory.
  Every refusal is printed and makes the command exit 1:
  - refuses a worktree with uncommitted changes, or a branch that has
    commits beyond the run's recorded base commit — both are what make
    `--allow-commit` runs safe to clean; `--force` removes them anyway. The
    line says what `--force` removes: the worktree, with its path, the branch
    and the number of its commits beyond the base commit, and any stash folder
    it would delete. When another run's work is in the worktree (a later run's,
    say), the line names that run.
  - refuses a run that's still marked `running` with a live (or
    unconfirmable) host process — not overridable; once the process is
    confirmed dead, `--force` is required to confirm the cleanup.
  - keeps the volume of a Docker run with no finished export (`run.json`
    names a volume and `export_status` is not `ok`, or is missing), if
    that volume still exists and carries this run's labels: it may hold
    the only copy of the work. The `skip-volume` line says what to do
    next. For a run whose worker never started (see
    [Resuming a run](#resuming-a-run)) it says what the volume can hold,
    and then: a first run may be removed with `--force`; for a resumed run,
    resume the earlier run. `--force` removes such a resumed run too, and keeps
    the worktree as long as the record of a run that worked in it is there. (To
    remove only that volume, look into it
    first, as below, and then run `docker volume rm dw-<slug>-work`. If Docker says that the volume is in use, first remove
    the leftover containers with `docker rm -f dw-<slug> dw-<slug>-export`.)
    With the worktree gone it says how to read the
    volume by hand, as below. Otherwise, where `runs export` would accept the worktree, it says to run
    `dirtywork runs export <slug>` first. Where the worktree is gone, it says
    so; the volume can then be read by hand (`docker volume inspect
    dw-<slug>-work && docker run --rm -v dw-<slug>-work:/work:ro <image>
    ls -la /work`; without the first part, Docker would create a volume that is
    not there). Where `runs export` would refuse for
    another reason (a later run came into the worktree, say), it says so. For a
    first run with files in its worktree and no later run there, it gives the
    same two ways on as `resume` does. The worktree, branch and run directory are kept as
    well. For a run still marked `running` whose process is dead, `runs clean`
    asks Docker about the volume first. If it exists, the refusal above carries
    the same advice; if it does not, the refusal says that there is nothing to
    export; if Docker does not answer, it says so.
  - removes a leftover `dw-<slug>-export` container of the run, with the same
    label check as `runs export`.
  - when Docker does not remove a container or a volume, the `skip-` line
    carries Docker's reply; for a volume it also gives the
    `docker rm -f dw-<slug> dw-<slug>-export` advice.
  - `--force` skips that check; the volume is then removed like any other, and
    only if its labels match this run. `--force` also removes the worktree with
    any uncommitted changes in it, and the stash folder this run made. It
    deletes the other stash folders beside the worktree only when the worktree
    itself is removed or is already gone. A plain clean that removes the
    worktree, or finds it gone, does the same, but since 0.16.1 only with a stash
    folder whose maker worked and finished its export. It keeps any other: a
    `skip-stash` line names it, and the run's record stays. The
    worktree and a stash folder can each hold the
    only copy of a run's work: look at it or move it first. The `--force` text of a refusal says what it would remove
    and delete for that run, with the paths. When a clean gets past the run's status check
    and leaves a stash folder beside a worktree it did not remove, a
    `kept-stash` line names each one.
  - never deletes a branch unless it's still the one actually checked out
    in the worktree (protects against deleting the wrong branch if you
    checked out something else there by hand). A branch that no longer
    exists gets an `absent-branch:` line and is not a refusal. As of 0.15 a
    run whose worktree and branch are both gone is therefore cleaned
    completely, and its run directory goes too. 0.14 always kept that
    directory, so the first `runs clean --all` after an upgrade can remove
    many old records, with their verdicts and patches, from the dashboard. Use
    `--keep-transcript` to keep `run.json` and `transcript.jsonl`.
  - a run whose worktree was taken over by a later `resume`
    (`resumed_by` set) keeps its worktree and branch — they belong to the
    newest run in the chain; clean that run instead.
  - a `resume` whose worker never started owns neither. Its clean, with
    `--force` too, keeps the worktree, the branch and a stash folder that it
    made, and the `kept-worktree` line names the run whose work they hold.
    With `--force` its volume and its run directory go. A plain clean does the
    same when the volume no longer exists, which is the usual case after a
    failed start; otherwise it keeps both, as the `skip-volume` line above
    says. Where an older version had marked the earlier run as continued by
    it, that mark is corrected. When no record of a run that worked in the
    worktree is left, this run is cleaned like any other: `--force` then
    removes the worktree with everything in it, the branch and the stash
    folder. Look at them or move them first.
  - never touches a worktree in which another run is still running, not even
    with `--force`. A `skip-worktree` line names the running run, and the
    record of the run you wanted to clean stays. Only a run that is already
    marked as continued (`resumed_by`) is cleaned as described above: a
    `kept-worktree` line names the run that continued it, and its own record
    goes.
  - only ever removes the worktree dirtywork itself created for the run
    (`<repo>/.worktrees/dw-<slug>`, a linked worktree of the recorded repo)
    — an edited `run.json` cannot point it at another worktree; a worktree
    that is already gone is not a refusal (git bookkeeping is pruned and the
    run's own `dirtywork/<slug>` branch removed if nothing has it checked out).
  - container/volume removal only ever touches a resource whose
    `dirtywork.run`/`dirtywork.repo` labels match this exact run (the SP2
    collision rule); anything else is left alone and reported. A resource
    that is already gone ("no such object") is fine; any other `docker
    inspect` failure (daemon down, permission denied) is a refusal, and then
    the worktree, branch and run directory are left untouched too, so a
    retry can still finish.
  - if anything above was refused, the run directory is kept too, so
    nothing it describes is lost before you can retry. Where a
    `kept-run-dir` line is printed, it says to fix that first and re-run; the
    line that refused names `--force` where that helps. For a Docker run with
    no finished export cleaned without `--force`, it says what `--force` would
    do to this run.
  - slugs are plain names (`[A-Za-z0-9._-]`); paths are rejected.
  - `--keep-transcript` keeps `run.json`/`transcript.jsonl` and removes
    the rest of the run directory.
- `dirtywork runs verdict <slug> accept|reject|cleanup [--note TEXT] [--review-seconds N]` —
  record the operator's verdict on a run into its `run.json`. A verdict that
  brings no `--note` keeps a note recorded earlier.
- `dirtywork runs note <slug> <text>`: record a note of at most 2,000
  characters on a run without a verdict and without a review timer. It works on
  running, superseded and resumed runs, replaces an earlier note, and is
  refused (exit 2, nothing written) once the run has a verdict.
- `dirtywork runs snapshot <slug>` — commit the run worktree's current content
  onto the run's own branch as `wip: dirtywork run <slug>`, then print
  `snapshot <sha> on <branch>` (or `nothing to snapshot` when the tree already
  matches the branch head). Built entirely from git plumbing — no `git add`, no
  `git commit` — so a worker-authored `.gitattributes` plus a configured clean
  filter, and any hook in your repo, are bypassed rather than executed; the
  repo's ignore rules ARE applied, the same way `git add -A` would apply them
  (`git check-ignore`, config-neutral — a tracked file matching an ignore
  pattern is still kept). Symlinks are recorded by their target string, never
  followed; executable bits are preserved; anything that is not a regular file
  or a symlink is skipped. Refuses (exit 2) a run still going with a live pid, a
  missing worktree, a worktree that is not a linked worktree of the run's repo,
  a worktree with a pre-resume stash beside it, and one the export never
  populated. Mostly you will not call it by hand: `--branch-from @<slug>` calls
  it for you. `--branch-from` takes a git ref or `@<slug>`; as of 0.15 a
  value that starts with `-` is refused before git starts (exit 2, `error:
  --branch-from must not start with '-': '<value>'`), and the worktree
  command ends git's options before the ref.

## Sizing the context window

**One slot loaded with the largest context your machine holds beats more slots
with smaller ones.** These numbers are from the SP3 build record
(`docs/superpowers/bench/2026-08-17-sp3-worker-scoreboard.md` and
`-run-split.md`), measured on a 128 GB Apple Silicon machine with LM Studio
serving `qwen/qwen3-coder-next`:

| Loaded context | Per turn | Prompt throughput | Outcome on a 1,084-line brief |
|---|---|---|---|
| 65k | 15–17 s | ~3k tok/s | `context_exhausted` twice — the per-turn trim invalidated the prompt cache, so every turn re-read the whole history from scratch |
| 131k | 2.6–5 s | ~13k tok/s | no exhaustion |

The 65k number is not a slow model; it is a *cache-miss* number. Once the
history stops fitting, dirtywork trims the oldest tool results every turn, the
prompt prefix changes every turn, and the server re-processes it every turn.
The fix is a bigger window, not a faster machine.

Two 131k slots do **not** fit on 128 GB: loading the second one crashed LM
Studio (55.9 GB wired, 1.2 GB free just before the crash), while a single 131k
slot peaks around 66 GB wired. Load one:

    lms load qwen/qwen3-coder-next -c 131072

dirtywork asks the server what it actually loaded (LM Studio's
`GET /api/v0/models` reports `loaded_context_length`) and uses that, so you do
not have to repeat the number as `--context-window`. The run records where the
value came from in `context_window_source` — `provider:openai:server` when the
server answered, `provider:openai` when the built-in table did, `flag`/`env`
when you said so, `default` when nothing knew. `--provider ollama` is probed
too, with `GET /api/ps` — the `context_length` it reports is the loaded
`num_ctx` and moves when a chat sets `options.num_ctx` — and shows up as
`provider:ollama:server`. There is no static table for Ollama, so a model that
is not resident goes straight to `default` (32768): Ollama's `/v1/models` lists
models you have *pulled*, not models it has *loaded*, so preflight cannot tell.
Run `ollama run <model>` before the run (or pass `--context-window`) or Ollama
will load its own, usually smaller, `num_ctx` and truncate server-side without
telling anyone.

**Ollama quickstart:**

    ollama run gemma4:latest            # make it resident first
    dirtywork run --provider ollama --model gemma4:latest \
      --repo ~/repos/someproject "Add a unit test for X"

Some Ollama builds load a model with a small default `num_ctx` (4096 or
lower); if the probed window comes back at or below 8192 the flat
`--max-tokens` refusal exits 2 (it defaults to 8192, and the check is
`max_tokens >= window`), so on such setups pass `--max-tokens` below the
loaded window — or raise `num_ctx` before loading.

The full tag is required — `gemma4` and `gemma4:latest` are different ids to
Ollama, and `--model` must match what `/v1/models` lists. Parallel tool calls
are not verified on Ollama; if a model emits them, dirtywork parses them the
same way it parses LM Studio's.

The window is shared between the prompt and the reply, so `--max-tokens`
(default 8192) is subtracted from it before the prompt budget is computed:
`(window - max_tokens) * 0.75 * 4` characters. At the 32768 default that is
about 18.4k tokens' worth of prompt, versus the cap-blind 24.5k before 0.10 —
real slack instead of a reply that runs off the end. Raising `--max-tokens`
buys longer single replies at the cost of prompt room, and decode is the slow
half on a local model: a cap you never reach costs nothing, but a cap you do
reach costs seconds per turn. Lower it when a model rejects it (some older
Claude models cap output at 4096) or when you would rather spend the window on
context than on one long reply. The refusal is flat, with no small-window
exemption: a server-reported context window at or below 8192 refuses every run
until you pass `--max-tokens` and lower it below that window.

When a reply does hit the cap (1.0, #65), the harness no longer just says
content was cut: the message states the `--max-tokens` cap and a per-call
target size (characters and lines) to stay under next time. Truncations are
counted for the whole run and never reset; six cut-off replies end it
`model_error`. A cut-off reply counts only toward that budget: it takes no
empty-reply or malformed-arguments strike, so the three-consecutive-failure
rule is for replies that are genuinely empty and calls that are malformed
without being cut.

**Rules of thumb**

- Keep a dispatched brief under ~450 lines. Past roughly 20% of the window
  dirtywork prints a `warning: the task text is ~N tokens, P% of the …` line on
  stderr; that is the same signal, earlier.
- Bias briefs toward whole-file writes and `apply_edits` batches rather than
  long prose: the model re-reads the task every turn, so a compact brief is
  cheaper on every turn, not just the first.
- Watch `trimmed_turns` on the run's stdout JSON (and in `dirtywork runs show`).
  A run with a non-zero count paid the cache-miss tax on that many turns; a run
  with a large one wanted a bigger window or a smaller brief.

## Setting up an orchestrator

`dirtywork init` writes the skill that teaches your orchestrating agent to drive dirtywork. By
default that is Claude Code's copy, at `~/.claude/skills/dirtywork/SKILL.md`; `--repo PATH` writes a
project copy too (commit it so the whole team's agent gets it); `--no-user` skips the home copy;
`--agent codex` (or `gemini`, `cursor`, `copilot`, `grok`) writes the same file to `.agents/skills/` instead —
the directory those five tools share. The file is stamped, so re-running
`init` after an upgrade refreshes an unmodified copy and leaves one you edited alone unless you pass
`--force` (`skipped (locally modified)` and exit 1 tell you which). `dirtywork init --stdout` prints
the skill; `dirtywork contract` prints the machine contract — every flag, the
stdout JSON, exit codes — for the installed version. The end-to-end walkthrough, from LM Studio
to the first delegated task, is [Orchestrator setup](orchestrator-setup.md).

## Benchmarking

    dirtywork bench --models 'model[@provider][=base_url],...' \
        [--provider openai] [--base-url URL] [--tasks name1,name2] \
        [--repeats N] [--out PATH] [--max-turns 40] [--timeout 1800]
    dirtywork bench summarize <results.jsonl> [--compare <other.jsonl>]

Runs every (model × task × repeat) combination through the normal
`dirtywork run --sandbox docker --keep-volume` path against the fixture
repos under `bench/repos/` (each with a `bench.json` of expected file
hashes plus an acceptance command), then scores the result: a fresh
acceptance container mounts the run's volume at `/work` and the fixture's
own `bench/repos/<task>/acceptance/` read-only at `/acceptance`, hashes the
worker's copy of `acceptance/` to catch tampering (marked `gamed`), and
runs the acceptance command from the read-only mount to get `pass`/`fail`.
Each row also records harness-failure counts (nudges by kind, stalls,
`max_turns`, `sandbox_error`, aborts). `--models` takes comma-separated
`model[@provider][=base_url]` specs — anything a spec omits falls back to
the sweep-wide `--provider`/`--base-url`, which in turn fall back to
`dirtywork run`'s own defaults. Results append to
`~/.dirtywork/bench/<UTC-timestamp>.jsonl` (or `--out`); `dirtywork bench
summarize <file>` prints a per-case table plus a per-model summary
(completion/acceptance/verdict rates, gamed count, mean tokens/wall time,
median review seconds). `--compare <other.jsonl>` prints two paired
`A -> B (Δ)` tables instead — the per-(model, task) table and the paired
per-model summary — deltas are B minus A, a key only one sweep ran shows
`-` on the other side, the per-(model, task) table's `outcomes` column
breaks the acceptance rate down as `pass/fail/gamed/skipped` per side (count
cells carry a component-wise delta, e.g. `0/0/1/0 -> 1/0/0/0 (+1/0/-1/0)`), and
its `harness` column reads `-` for a side whose rows never ran the harness
(bench_error only) or is suffixed `*` when only some of that side's rows did.

`bench` runs from a source checkout only — `bench/` and its fixture repos
are not part of the installed package.

## Troubleshooting

- **exit 2, "Is the OpenAI-compatible server running?" / "Is Ollama
  running?"** — the model server is not up. LM Studio: `lms ps`, then
  `curl -s localhost:1234/v1/models`; Bionic: the same `curl`; Ollama: `ollama ps`; another server:
  curl the `--base-url` you pass. If you meant a different provider, the hint
  says which flag: `--provider ollama`, or `--base-url <url>`.
- **exit 2, "model not loaded"** (Ollama says "not available") — LM Studio:
  `lms load <model>`; Ollama: `ollama run <model>` (ids carry the tag, e.g.
  `gemma4:latest`). The error lists what the server has.
- **exit 2, "ANTHROPIC_API_KEY is not set"** — set that environment variable
  before running with `--provider anthropic`.
- **exit 2, HTTP 401 from an OpenAI-compatible server** — the server wants a
  key. Set `OPENAI_API_KEY`; the default provider sends it as a Bearer token
  on every request when it is set, and sends no `Authorization` header when
  it is not.
- **exit 2, "HTTP 302 redirect from ... refused; set --base-url to the final
  address"** (also 301, 303, 307, 308) — as of 0.15 the model client refuses
  every HTTP redirect, so it never re-sends the API key to a redirect target.
  The message names the scheme, host and port of the target. Set `--base-url`
  to that final address if you trust it. If a redirect appears in the middle
  of a run, the run ends with status `model_error` and the same text.
- **a bash result "BLOCKED: more than 64 options before a git subcommand is
  not allowed"** — as of 0.15 both modes refuse a git command with more than
  64 options before its subcommand. Run it with fewer options. The transcript
  records it like a `git push` refusal (capability and reason code
  `repo_publish`).
- **status `max_turns` / `timeout`** — the worktree is kept; read the
  transcript to see where it stalled, salvage what's useful, or re-run with
  higher limits.
- **status `stalled`** — N turns (`--stall-turns`) passed with no file change
  and no new command output; the worktree is kept. Usually the work is
  done but the model never called `finish` — inspect the worktree, or
  `dirtywork resume <slug>`.
- **status `stuck`** — the same failing `bash` command ran `--stuck-repeats`
  times in a row (default 4) with output that differed only in timing; the
  worktree is kept. The payload's `stuck_on` names the command, its output and
  the repeat count. Usually the worker cannot run the repo's gate at all (a
  missing dependency in docker mode) or is re-running a test it has no way to
  pass — read `stuck_on`, fix the environment or the brief, then
  `dirtywork resume <slug> --feedback "..."`. `--stuck-repeats 0` disables it.
- **status `verify_failed`** — the worker declared itself done but the
  `--verify` command exited non-zero on its last allowed run; the worktree is
  kept and the export still ran. Read `verify.output_tail` in the payload, then
  `dirtywork resume <slug> --feedback "<what to fix>"` — the resume inherits
  the same verify command. In docker mode, check first that the command can run
  at all in the image (`--network none`, nothing installed at run time).
- **status `unchanged`** (1.0, #66) — the run was a `resume --feedback` and
  the worker completed twice — `finish` or a plain answer — without changing
  the worktree since the run started; nothing was verified, but the export
  still ran (the evidence is the prior work, unchanged). Read the transcript
  to see what the reviewer's feedback actually asked for, then `dirtywork
  resume <slug> --feedback "..."` again — resuming an `unchanged` run
  requires `--feedback`, like `completed`.
- **`changed: null` / `changed_reason` set** — the change guard could not
  measure the worktree fingerprint; `changed_reason` on `run_end` (and echoed
  once on stderr as `dirtywork: change guard off: <reason>`) names why. One
  common cause on a resume: an over-budget worktree ends the run before the
  first turn — clean the worktree or raise `--max-worktree-mb`.
- **`changed: true` on a run that appears to have edited nothing (host
  mode)** — host mode's `HOME` is the worktree, so a tool's caches
  (`.npm/`, `.cache/`, `.nuget/`, `.dotnet/`, …) written there count as
  changes just like `files_changed` counts them. Redirect the cache per tool
  (`PIP_CACHE_DIR`, `npm_config_cache`, `NUGET_PACKAGES`, …) or list the
  paths in the worktree's `.git/info/exclude` if you want the guard (and
  `files_changed`) to ignore them.
- **host mode (`--sandbox none`): "No module named pytest", or a
  `Library/`/`.cache/` directory appears in the worktree** — bash runs with
  `HOME` set to the worktree on purpose (so `~/.ssh` and friends are out of
  reach), which is where `$HOME`-keyed caches and `pip install --user` land.
  The operator's own user-site packages stay importable (they are put on
  `PYTHONPATH`), and the roots of `$HOME`-keyed toolchain managers are carried
  over (`VOLTA_HOME`, `RUSTUP_HOME`, `CARGO_HOME`, `NVM_DIR`, `PYENV_ROOT` —
  kept when set in your shell, else defaulted to `~/.volta`-style directories
  that exist) so `node`/`cargo` shims do not re-download toolchains into the
  worktree; if a tool still cannot be found, install it system-wide or in the
  project's virtualenv rather than with `pip install --user` from inside a run
  (as of 0.15 `PYTHONNOUSERSITE` is set, so Python does not load the user site
  under the worktree `HOME`). For the same reason a plain `pip install` outside
  a virtualenv can now end in `Permission denied` where pip used to fall back
  to a user install; pip's hint to add `--user` does not help there.
- **status `context_exhausted`** — the task needed more context than the
  model's window; split the task or use the larger-context model.
- **status `budget_exceeded`** — the worktree grew past
  `--max-worktree-mb`/`--max-worktree-files` during a tool call; the
  worktree and branch are kept for salvage. Raise the limit or investigate
  what wrote so much.
- **`No space left on device` during a package restore in docker mode** —
  package-manager caches live under `$HOME`, which is a tmpfs capped at
  `--home-size` (256m by default); a real restore can overflow that. Raise
  `--home-size` (and `--memory` alongside it — tmpfs writes are charged to
  the container's memory cgroup), or redirect the cache per command instead.
  See the `--tmp-size`/`--gitdir-size`/`--home-size` bullet in
  [Machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md#machine-contract).
- **`File size limit exceeded` / exit 153 from any `dotnet` command on the
  old `:0.10` image** — a 0.10 defect, not a dirtywork bug: that image's
  .NET 8 runtime trips the sandbox's per-command file-size limit
  (`ulimit -f 524288`, 256 MiB) at startup with W^X enabled, the .NET
  default. Use the `:0.13` image (the default since 0.13.0), or a derived
  image based on `:0.10` that adds `ENV DOTNET_EnableWriteXorExecute=0` — see
  [`docker/README.md`](../docker/README.md).
- **`aborted after 3 consecutive unknown_tool failures` on Devstral, with tool names that end in `[TOOL_CALLS]bash`** — 0.10 counted each as an unknown tool. 1.0 (#67) recovers the call: the tool after the last marker runs with the arguments given, the transcript's `tool_result` shows `tool: bash` and the raw name in `tool_raw`, and the model is told once per turn (`nudge` kind `name_recovered`) to emit clean calls. If a name has a marker but no real tool after it, it is still an unknown-tool failure.
- **exit 2, "Docker is the default sandbox since 0.4..."** — Docker
  Desktop/dockerd isn't running or isn't reachable. Start it, or pass
  `--sandbox none` to run unsandboxed on the host.
- **exit 2 with "permission denied while trying to connect to the Docker
  daemon socket"** (Linux) — the daemon is up but your user can't talk to
  it. Either add yourself to the `docker` group (`sudo usermod -aG docker
  $USER`, then log out and back in — `newgrp docker` works for the current
  shell), or run rootless Docker (`dockerd-rootless-setuptool.sh install`,
  then `DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock`). Verify with
  `docker version` before retrying; dirtywork uses the same `docker` CLI
  and socket you do. On macOS with Docker Desktop this doesn't apply
  (Desktop owns the socket for your user); if Desktop shows running but
  `docker version` fails, `DOCKER_HOST` or a stale `~/.docker/config.json`
  context is the usual culprit (`docker context ls`).
- **`docker: command not found` / "Cannot connect to the Docker daemon"
  from inside a run's `bash` tool** — expected in docker mode: the worker
  has no docker socket and no network by design (the container mounts only
  the run's volume and the read-only object store; `--network none`).
  In host mode the worker inherits your PATH, so this means the same
  socket problem as above.
- **exit 2, "Build or pull the worker image..."** — the configured
  `--image` couldn't be resolved (not pullable, or a digest mismatch
  against `PINNED_DIGEST`). Build/pull it per `docker/README.md`, pass a
  different `--image`, or use `--sandbox none`.
- **exit 2, "Check that the repository's git object store is valid..."**
  — `--repo`'s git object store failed validation (a symlinked or missing
  `objects` directory, or one that escapes the git common dir). Verify
  the repo with `git -C <repo> fsck`, or use `--sandbox none`.
- **status `sandbox_error` with `turns` null, usually after a second** — the
  sandbox could not be set up (the container did not start, or its preparation
  failed), so the worker never started. The worktree and branch of a
  new run are removed again and there is nothing to review: read `final_message`
  and launch the run again. After a `resume`, the earlier run and its worktree are
  as they were: resume that run again.
- **status `sandbox_error`** — a docker command failed or timed out mid-run
  (daemon hang, container killed unexpectedly twice in a row, etc.); the
  worktree may be partially or not exported. Check `run_end.error` in the
  transcript and `docker ps -a --filter label=dirtywork.run=<slug>`.
- **status `export_failed` (in `run.json`'s `export_status`, and as the
  overall `status` if the agent loop itself otherwise completed)** — the
  worker's tree could not be validated/exported (e.g. it exceeded
  `--max-worktree-mb`/`--max-worktree-files`). The Docker volume
  `dw-<slug>-work` is kept (unless it was already going to be removed).
  Retry the export in place with `dirtywork runs export <slug>
  --max-worktree-mb <n> --max-worktree-files <n>` after raising the limit
  that tripped it (see [Inspecting, cleaning up and re-exporting
  runs](#inspecting-cleaning-up-and-re-exporting-runs)). To salvage the
  tree by hand instead, inspect the volume directly (`docker volume
  inspect dw-<slug>-work && docker run --rm -v dw-<slug>-work:/work <image> ...`), or discard it with `docker volume rm
  dw-<slug>-work` once you're done. If Docker says that the volume is in use,
  first remove the leftover containers with
  `docker rm -f dw-<slug> dw-<slug>-export`.
- **A run interrupted while it was finishing** (for example a second
  Ctrl-C after the first) — the Docker volume `dw-<slug>-work` is the last
  thing dirtywork removes. The export itself never removes it: `dirtywork
  run`, `resume` and `runs export` do, and only after the work is on the
  host. An interrupt before that keeps the volume and leaves the worktree
  as it was before the export began: only the `.git` file on a first run,
  the earlier content on a resumed run. If the steps after the copy were
  interrupted, the volume is kept too. `dirtywork` prints one line on
  stderr. When the work had not reached the worktree:

  ```text
  docker volume dw-<slug>-work kept: the export did not finish. If the worktree is missing the work, run `dirtywork runs export <slug>` to recover it.
  ```

  When the worker never started, the first line is instead
  `docker volume dw-<slug>-work kept: the export did not finish. The worker never started.`

  `runs export` refuses such a run, because there is no work in its volume to
  recover.

  When the work had reached the worktree, and only the last steps are missing:

  ```text
  docker volume dw-<slug>-work kept: the work of '<slug>' is exported into <worktree>, but the last steps did not finish. If git status there looks wrong, run: git -C <worktree> read-tree HEAD. If docker volume dw-<slug>-work still exists, remove it with: docker volume rm dw-<slug>-work. If docker says that the volume is in use, first remove the leftover containers with 'docker rm -f dw-<slug> dw-<slug>-export'.
  ```

  These lines end with the place of the worktree's earlier content when a
  stash folder is still there.

  When the line says to run `dirtywork runs export <slug>`, that command copies
  the work out of the volume. It
  works for a first run and for a resumed run (for a resumed run it keeps
  the worktree's earlier content in `<worktree>.pre-resume-<slug>`, see
  `runs export` above), and if it is interrupted itself it can be run
  again. With `--keep-volume` the volume is always kept; the same lines are
  printed when an export did not finish, without the advice to remove it.

  Export such a run before you do anything else with it. Until it is
  exported, two commands hold back:
  - `dirtywork runs clean <slug>` keeps the volume and says to export
    first, because the volume is the only complete copy of the work.
    Only `--force` skips that check.
  - `dirtywork resume <slug>` is refused and says to export first.

  What is left over in rare cases, none of which deletes work:
  - The interrupt came in the few steps after the export had already
    copied the work. The worktree has the work and the volume is still
    there. On a first run `runs export` refuses because the worktree is not
    empty; remove the volume with `docker volume rm dw-<slug>-work` (if Docker
    says it is in use, first
    `docker rm -f dw-<slug> dw-<slug>-export`). On a
    resumed run `runs export` exports again and keeps what was in the
    worktree in `<worktree>.pre-resume-<slug>`; if that folder is still
    there from the run, it refuses and names both places. If `git status`
    in the worktree then lists files as both deleted and untracked, the
    git index was not read: run `git -C <worktree> read-tree HEAD`.
  - The interrupt came while a resumed run's earlier content was being
    moved aside or back. A move aside that is cut off is undone. If the
    undo or the move back is cut off as well, the content is split between
    the worktree and `<worktree>.pre-resume-<slug>`. `runs export` refuses
    and names both places: move everything except the `.git` file out of
    the worktree to a place you keep (do not delete it), and run the
    command again.
  - `runs export` was killed outright in the middle of the copy (SIGTERM
    or SIGKILL; Ctrl-C is not this case, see `runs export` above). Part of
    the files are in the worktree, the volume is kept, and a stopped
    container `dw-<slug>-export` is left. `runs export` refuses because
    the worktree is not empty: move everything except the `.git` file to a
    place you keep and run it again. It removes the leftover container
    itself.
  - The Ctrl-C came after a finished export, while `run` or `resume` was
    removing the container or the volume. The run's end is already recorded.
    The command stops the removal, prints one line, then the normal JSON
    result, and exits with the code the run has earned:

    ```text
    the run is finished and its work is in <worktree>, but docker volume dw-<slug>-work may still exist. Remove it with: docker volume rm dw-<slug>-work. If docker says that the volume is in use, first remove the leftover containers with 'docker rm -f dw-<slug> dw-<slug>-export'.
    ```

    The same line appears when Docker refuses to remove the volume or does not
    answer. `dirtywork runs clean <slug>` removes the leftover too. A second
    Ctrl-C ends the command at once with exit code 130; the record is complete.
    A run that is still recorded as `running` with no process left (a hard
    kill, a power cut) is closed with `dirtywork runs end <slug>`.
- **One command per run at a time** — `runs export` and `runs clean` refuse
  to work on a run while another of them does. `runs end` may run beside a
  `runs export`: it then says only that you should wait. Do not run `runs end`
  and `runs clean` of the same run at the same moment: the record of the
  removed run can come back. The other pairs are not guarded yet: do
  not run `resume`, `runs export`, `runs snapshot` or `runs clean` on the
  same run, or on a run and a resume of it, at the same time. What was
  seen when they overlap, with real Docker on a test setup:
  - Two `resume` of one run: the one that finishes last replaces what the
    other exported. The other's change is then only in its run folder, as
    `~/.dirtywork/runs/<slug>/diff.patch`.
  - `runs export` of an earlier run while a resume of it is working: with
    content in the worktree the export is refused, because a later run is
    there. With an empty worktree it goes on. The resume's export then
    replaces the exported files, and the earlier run's volume is already
    removed. Its change is then only in its run folder's `diff.patch`.
  - `runs snapshot` during an export commits whatever is on disk at that
    moment.


### Inspecting file changes in the dashboard

Expand **File changes** on a selected run, then select a file to see its unified diff. Added and removed lines use the selected theme. New files appear in full.

New runs publish `live_changes.json` after file-edit tools and shell commands finish, and after verification. The snapshot compares the current files with the run’s original base commit, including staged, unstaged and new files. Snapshots run serially between tools with a private Git index and configuration; they do not stage changes in the worker’s index. Changes made partway through a long shell command appear after that command returns. The dashboard reads these artifacts and refreshes the expanded viewer every three seconds; it never executes container commands or repository code.

Live patches are limited to 1 MiB, with bounded capture time and explicit unavailable/oversized messages. Live previews exclude submodule and nested-repository internals; the final export remains authoritative for those paths. Preview failures do not fail the worker task. Older active runs launched without this feature show a waiting message until a live snapshot or saved export becomes available.

Once a Docker run ends, its saved `diff.patch` is authoritative. If no saved patch exists, the viewer can show the last successful live snapshot, clearly labeled as such. Host-mode runs (`--sandbox none`) publish live snapshots too, but do not export a final saved patch. Missing artifacts show an explicit unavailable message.

Review history appears separately from the worker timeline so delayed reviews do not compress worker events; selecting a review shows its recorded time. Superseded runs, benchmarks and demos do not count as waiting for review.
