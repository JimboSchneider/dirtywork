# `dirtywork batch`: several briefs at once, reviewed together (issue #110)

Date: 2026-12-29. Status: approved by the owner on 2026-12-29. A trial build and its review changed some points afterwards; they are listed at the end, under "Changed after the approval".

## Why

An orchestrator with ten small, independent edits has to start ten `dirtywork run` processes, keep track of ten outputs, and then remember which ten runs belong together. In the field report behind the issue that was more trouble than the edits were worth, so they went to a frontier model instead. That is the work dirtywork is for.

A trial on 2026-12-29 with the released 0.15.1 showed that the runs themselves mostly get along already. Tiny edits, all in one repo, all started at the same moment, `qwen/qwen3.6-35b-a3b` on Bionic, Docker sandbox:

| Runs at once | All correct | Wall time |
|---|---|---|
| 1 | yes | 3.8 s |
| 4 | yes | 5.1 s |
| 8 | yes | 7.0 s |
| 12 | yes | 9.5 s |

The review of the trial build found one thing that does not get along: two `git worktree add` in one repository at the same moment. The second can read a worktree that the first has only half written, and fail. It is rare, and it can hit two ordinary runs today as well. So the runs of a repository now take turns for that one step.

These runs had a one-line check, not a test suite. The trial build then ran four briefs with dirtywork's full test suite as the check: 68 seconds side by side, 238 seconds one after another, all of them correct. That was with 3 CPUs and 6 GB for each run, on a Mac with 12 cores for Docker.

## Goals

- One command starts many independent briefs, keeps a set number working, and gives one report.
- A brief that `run` would refuse stops the batch before anything starts.
- The runs of a batch can be seen and reviewed as a group, in `runs list` and in the dashboard.
- Each brief stays an ordinary run. Everything that works on a run today works on it: `resume`, `runs show`, verdicts, `runs clean`.

## Not in this change

- Order or dependencies between briefs. That is the orchestrator's job.
- Merging accepted runs onto one branch. It can come later, on top of the grouping.
- Several repositories in one batch, or resuming, accepting or cleaning a whole batch with one command.
- A verdict for a batch. Each run is still reviewed on its own.

## Approaches

**How the briefs run**

- **A. A small parent that starts ordinary `dirtywork run` processes (chosen).** Since 0.15, `--run-info-file` and `--result-file` give it what it needs to know about each run. One run that crashes cannot take the others with it.
- B. Threads in one process. Cheaper to start, but a run takes over stdout, stderr and the signal handlers of its whole process, so two cannot share one.
- C. Only describe a shell recipe in the docs. No code, but the tracking stays with the orchestrator, and bad briefs show up one by one.

**How the results are reviewed**

- A. A report only.
- **B. A report, and a shared batch name on every run (chosen by the owner).**
- C. Also combine accepted runs onto one branch. Most helpful, but handling conflicts is a project of its own.

## The command

```
dirtywork batch FILE [FILE ...] --repo PATH [--name NAME] [--jobs N] [run flags]
```

```
dirtywork batch briefs.json --repo ~/repos/site --name footer-links --verify "npm test"
dirtywork batch briefs/*.md --repo ~/repos/site --name footer-links
```

**Briefs.** Either one `.json` file, or one or more text files that each hold one brief. The JSON file is a list, in the order of the report:

```json
[
  {"task": "In about.html add the privacy link ..."},
  {"task_file": "briefs/sitemap.md", "verify": "xmllint --noout sitemap.xml", "max_turns": 20}
]
```

- Each entry has exactly one of `task` and `task_file`. A `task_file` is relative to the JSON file and must lie in its folder or below, links followed, and not be hidden: no part of the path below that folder starts with a dot. Its text goes to the model and into the records, and a briefs file from someone else could otherwise name a private key. It must be a regular file, so that no pipe or device can hold the command up. Text files given on the command line may be anywhere.
- Any other key is the full name of a `run` flag that takes a value, with underscores. It replaces the batch's value for that brief. The value is text or a number. A brief says what to do and how long to try, so these are allowed: `model`, `reasoning_effort`, `temperature`, `context_window`, `max_tokens`, `branch_from`, `max_turns`, `timeout`, `stall_turns`, `stuck_repeats`, `verify`, `verify_rounds`, `verify_timeout`.
- Everything else is set on the command line, for the whole batch, because a briefs file may come from someone else. The code holds the list above, so a new flag of `run` is closed to briefs until someone adds it. The closed ones that matter most:
  - `base_url`: dirtywork sends the API key from the environment to that address, and does so in the checks.
  - `provider`: a brief could move the work, and the code with it, from a local model to a paid cloud service.
  - `sandbox`, `image`, `memory`, `cpus` and the size limits: they protect the machine.
- With `--sandbox none` a brief may not set `verify` either: that command goes straight to the machine's own shell, and the firewall does not check it. `--verify` on the command line still works.
- A key that an entry gives twice is refused. JSON readers keep the last value and drop the other without a word.
- The key must match exactly. The command line also accepts shortened flags, so a loose check would let `"sand": "none"` turn the sandbox off.
- The values are checked by the parser that `dirtywork run` uses, not by a second set of rules.

**`--name`** names the batch: lower-case letters, digits and hyphens, at most 64 characters. Without it, dirtywork makes one from the date, the time and a random part. A name that a batch folder or a run record already has is refused.

**`--jobs`** is how many briefs work at the same time, 4 by default. When a run ends, the next brief starts.

**`--model`** may be given more than once. Briefs without a model of their own then take turns: the first of them gets the first model, the second of them the second, and so on. A brief with its own model takes no turn. Two models may need different flags (Qwen4 refuses `--reasoning-effort none`, for example). In that case, put the model and its flags into the brief.

**The start commit.** Without `--branch-from`, or with a branch or tag, the commit is looked up once, and every brief that uses it starts there, even if someone commits while the batch works. The run then records that commit, not the name of the branch. With `@<slug>` the run gets `@<slug>` itself, so it still records which run it came from.

## What happens, in order

1. **Read and check everything.** The files, the entries, the flags of each brief, the repo, the start commit, the model server, each model, Docker and the image. Each check is the one `run` makes, moved into functions that both call. The first problem of every bad brief is listed with its number, also when the repo or the name is refused, and the command ends with exit 2. No worktree, branch, folder or run exists then. As with `run`, a missing worker image may have been pulled.
2. **Create the batch folder** `~/.dirtywork/batches/<name>/`, with one numbered folder per brief: its text, its run-info file, its result file and what it wrote to stderr. If a brief starts from `@<slug>` and that run has unsaved work, the snapshot is made now, once, so that two briefs cannot race for it. If this step fails, the folder is removed and the command ends with exit 2. A snapshot that was already made stays, as with `run`.
3. **Start the runs**, at most `--jobs` at a time. Each one runs the very code that the batch command runs, whatever folder it was started in.
4. **Tell a person what goes on**: one line on stderr when a brief starts and one when it ends, with its number, its status and its time.
5. **Write the report** to `report.json` in the batch folder, then print it on stdout as one JSON object.

One failed brief does not stop the others.

### Stopping

On the first Ctrl-C, SIGTERM or closed terminal, no new brief starts, and each working run gets one SIGTERM. The batch command waits for them and then writes the report:

| Where a brief is at that moment | What the report says |
|---|---|
| Not started, or still in its checks | `not_started` |
| Setting up its worktree and sandbox | `interrupted`, once the sandbox is up |
| The worker works | `interrupted`, with the work so far exported |
| Exporting or cleaning up | The status it has earned, for example `completed` |

A second Ctrl-C ends the batch command at once with exit 130 and no report, also when nobody reads its output any more. Every working run has had its SIGTERM by then. The runs end by themselves, and a line says how to find them: `dirtywork runs list --batch <name>`. During step 1 or 2 the first Ctrl-C ends the command, and nothing stays but what step 2 allows.

If the batch command is killed, its working runs carry on to their normal end, and the rest never start. The runs that exist carry the batch name.

## The report

```json
{
  "schema_version": 1,
  "batch": "footer-links",
  "repo": "/Users/me/repos/site",
  "batch_dir": "/Users/me/.dirtywork/batches/footer-links",
  "counts": {"completed": 8, "verify_failed": 1, "not_started": 1},
  "runs": [
    {
      "brief": 1,
      "task": "In about.html add the privacy link ...",
      "model": "qwen/qwen3.6-35b-a3b",
      "status": "completed",
      "exit_code": 0,
      "slug": "in-abouthtml-add-the-privacy-1229183000-1a2b3c4d",
      "branch": "dirtywork/in-abouthtml-add-the-privacy-1229183000-1a2b3c4d",
      "worktree": "/Users/me/repos/site/.worktrees/dw-in-abouthtml-...",
      "base_commit": "3e64d35...",
      "files_changed": ["about.html"],
      "verify_passed": true,
      "turns": 4,
      "message": "Added the link before the closing body tag.",
      "error": null,
      "result_file": "/Users/me/.dirtywork/batches/footer-links/1/result.json"
    }
  ]
}
```

- `runs` is in the order of the briefs and always has one entry for each. What is not known is `null`.
- It is a short form on purpose. The full JSON of twelve tiny runs came to 23,000 characters, and one real run can be far longer. That fills an orchestrator's context.
- `result_file` holds the full result, in the form `--result-file` has today: the exit code, and the run's JSON as text.
- `task` is the first line of the brief, cut at 100 characters. `message` is what the worker said, cut at 500: its last message, or the last thing it wrote when the run did not get that far. `error` is dirtywork's own reason why the run did not end well, such as a limit or a failed export. The run's own JSON puts either one into `final_message`.
- `status` is the run's own status. Two values exist only here: `not_started`, and `failed_to_start` for a brief that never became a run. `error` then says why, from its stderr.
- If a run exists but left no result file, because it was killed for example, its status comes from its run record, by the rule that `runs end` uses.
- New run statuses need no change here. `blocked` from issue #258 would simply appear.

**Exit codes.** 0 when every brief is `completed`, 1 when any is not, 2 when the batch was refused before it started, 130 after a second Ctrl-C.

## The group

- `dirtywork run --batch NAME` records the name in `run.json` and prints it in the run's JSON, as `batch`, `null` without one. This is how the batch command marks its runs. An orchestrator that starts runs by hand can use it as well, also to add a run to an existing batch.
- `resume` takes the name over from the run it continues, so a repaired run stays in its batch.
- `dirtywork run --task-file PATH` reads the task from a file, with the reader and the 64,000-character limit of `--feedback-file`. An empty file is refused. The batch command uses it, so a long brief does not run into the length limit of a command line and is not visible in the process list.
- `runs list --batch NAME` shows only that batch, with `--json` too. The table gets a BATCH column when a listed run has one. `runs show` names the batch.

**In the dashboard**, a choice appears above the search as soon as the shown runs include a batch:

```
Runs                                          10 runs
[ Active 1 ]  [ Needs review 6 ]  [ All 10 ]
Batch     [ footer-links · site                 v ]
Find runs [ Task, slug, model ...                 ]

Today
  Footer link on the about page        Needs review
  Footer link on the contact page      Accepted
  ...
```

- "All runs" is the first entry and the default. Then come the batches of the chosen repository, newest first. With all repositories shown, every batch is listed, with the name of its repository.
- With a batch chosen, the list, the three counts, the search, "Select a run" and "Next run to review" stay inside it. When nothing in the batch waits any more, "Next run to review" goes on outside it and says so, as it does for the other filters.
- The totals at the top of the page do not change. They stay about the repository.
- Opening a run from outside the batch, by a notification or by the button at the top, sets the choice back to "All runs". So does changing the repository, and so does a remembered batch that no longer exists.
- The details of a run name its batch. The search finds batch names too.

## Parts

| Part | Its one job |
|---|---|
| `dirtywork/launch.py` (new) | Start one `dirtywork run` as a process of its own, with its files; wait for it; stop it; read its outcome. Knows nothing about batches. Issue #213 (the MCP server) needs the same and uses this one. |
| `dirtywork/briefs.py` (new) | Read the briefs: files, entries and keys. |
| `dirtywork/batch_plan.py` (new) | Check every brief before anything starts. |
| `dirtywork/batch.py` (new) | Keep `--jobs` working, and stop them. |
| `dirtywork/batch_report.py` (new) | Build the report. |
| `dirtywork/__main__.py` | The checks of `run` become one function without side effects that `run` and `batch` both call. The flags of `run` are defined once for both. |
| `runs.py`, `resume.py`, `rundir.py` | The name: one rule for what is valid, the filter, the hand-over on a resume. |
| dashboard files | The batch choice. |

Each run gets a session of its own, so a Ctrl-C in the terminal reaches only the batch command, which then passes on exactly one signal, to the run and not to its helpers. Its stderr goes to a file, never into a pipe that could fill up.

## Limits to say out loud

- **`--timeout` counts waiting for the model.** If the server works on fewer requests than `--jobs`, runs wait, and that time counts. The docs say to keep `--jobs` at or below what the server handles at once.
- **More runs, more risk of trusting "completed".** Issue #258 showed runs that invented missing data and still passed. In a report of ten that is easier to miss. The docs say so beside the report, and issue #258 stays the answer to it.
- **Memory.** Each Docker run may use up to `--memory`, 4 GB by default, and nothing adds these up. The docs say how to choose `--jobs` for the memory that Docker has.
- **The limit on running tasks that issue #213 plans** counts every live run on the machine, so also those of a batch.
- **Two limits at once.** When one limit ends a Docker run and a second one is recorded before its work is saved, `message` holds the first reason and `error` the second. This was seen only in a test made for it.
- **Windows is refused** with one line. It is unsupported today, and a clean stop needs signals it does not have.
- Batch folders stay until someone deletes them. They hold only the briefs, the results and stderr.

## Checks

- **Tests with real child processes and no Docker**: the host sandbox, a stand-in model server that answers several requests at once, and a private home folder. They cover the order of the report, never more than `--jobs` at a time, a brief that fails among others that pass, every kind of refusal with nothing left behind, shortened and unknown keys, a run without a result file, the start commit while the repo moves on, a stop at each of the four moments above, a second Ctrl-C, a killed batch command, and a start from inside a folder that has its own `dirtywork/`.
- **Tests for the group**: the name's rule, `run.json`, the resume, the list filter, and the dashboard's choice, counts, next run and ways back to "All runs".
- **Real runs with Docker**, in a throwaway repo and home: ten edits like those of the field report; a Ctrl-C in the middle; a killed parent; and four runs with a full test suite each, against the same four one after another. The times go into the ledger. If four at once turns out to be slower or unreliable, the default changes.

## How it is built

By dirtywork with the local worker, in two pull requests: first the name and the command, then the dashboard. The README, `docs/operating.md`, the machine contract and the orchestrator skill are updated with each.

## Calls made while writing

The owner chose the report with grouping. These are the author's calls, open to change:

- 4 runs at a time by default.
- One repository per batch, and the sandbox and image cannot differ between briefs.
- The report is short, and the full results stay in files.
- A batch name cannot be used for a second batch.
- The first Ctrl-C stops all runs and still gives a report.
- The dashboard gets a choice, not headings in the list. The three existing filters then show how far a batch is.

The builder decides how the parts look inside, how the batch command waits for its runs, and the exact words of messages.

## Changed after the approval

A trial build was reviewed by four readers, repaired and checked again. What differs from the approved text:

| Point | Approved | Now | Why |
|---|---|---|---|
| Keys a brief may set | Every `run` flag that takes a value, but not the sandbox, the image and the like | The list of 13 above | A brief could have sent the API key to an address of its own (`base_url`), moved the work to a paid service (`provider`), or raised the machine's limits |
| `verify` in a brief | Always | Not with `--sandbox none` | The command would run in the machine's own shell without the firewall |
| `task_file` | Relative to the JSON file | Only in its folder or below, not hidden, a regular file | A briefs file from someone else could have named a private key or `.env` |
| `git worktree add` | Not known | One at a time in a repository | See "Why" |
| Parts | `batch.py` does it all | Four modules: `briefs.py`, `batch_plan.py`, `batch.py`, `batch_report.py` | One job for each |
| Release | Together with issue #258 | On its own when it is ready | The owner's release plan of 2026-12-29 leaves issue #258 for later |

The rest says more exactly what was meant: whose words `message` and `error` are, which briefs take turns over the models, and that problems are listed together.
