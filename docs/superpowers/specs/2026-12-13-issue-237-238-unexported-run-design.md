# Issue #237 and issue #238: a run with no finished export keeps its volume and is not resumed (design)

> Note of 2026-12-28: PR #236 is merged. Later commits changed the texts quoted here and added the
> later-run rule. For what the commands do now, see [docs/operating.md](../../operating.md).

This document describes the design as it was built. The working spec it replaces went through six
review rounds; what those rounds changed is summarised near the end. Base of the change: commit
`8dfe06e`, the head of PR #236 (open, not merged). The final code is the commit `d21995e` of the
planner's scratch clone; the worker-built commit `f6e7a6a` has the same tree.

## The two problems

Some words first.

- **Volume.** In Docker mode the worker edits files inside a Docker volume (named
  `dw-<slug>-work`, recorded as `volume` in the run's `run.json`), not in the host folder.
- **Worktree.** A separate checkout of the repository in its own folder on the host, made for one
  run.
- **Export.** The copy of the volume's files into the worktree, done at the end of a run or by
  `dirtywork runs export <slug>`. Until it has finished, the volume may hold the only complete copy
  of the work.
- **Export status.** The `export_status` key of `run.json`. It is `ok` after a finished export.
  Anything else (`n/a`, missing, empty, `export_failed: ...`) means "no finished export".

Issue #237. `dirtywork runs clean <slug>` removed the container and the volume of any run whose
status was not `running`, without looking at `export_status`. For a run whose export had never
finished, that removed the only copy of the work, and `--force` was not needed.

Issue #238. `dirtywork resume <slug>` accepted such a run. A resume copies the worktree into its own
new volume. If the worktree held only the `.git` file (the export had not happened), the worker
started in an empty folder, and its result showed every file of the repository as deleted. A later
`dirtywork runs export` of the earlier run then refused, because the worktree was no longer in the
state the export accepts.

## Words used here

- **Unexported run.** A run whose `run.json` records a `volume` and whose `export_status` is not
  `ok`. A host-mode run records no volume; nothing changes for it.
- **`resumed_from`.** In the `run.json` of a resume: the slug of the run it resumed.
- **`resumed_by`.** In the `run.json` of the earlier run: written when a resume of it starts; one
  string, only the latest resume.
- **Stash folder.** `stash_dir_for(worktree, slug)`: a folder beside the worktree where the export of
  a resumed run parks the worktree's earlier content before it exports.
- **`export_worktree_state(run, slug)`.** One function in `dirtywork/resume.py` that says how
  `dirtywork runs export <slug>` finds the run's worktree. It returns one of five states:

| State | Meaning |
| --- | --- |
| `missing` | The worktree is not a directory. |
| `pristine` | The worktree holds only the `.git` file. |
| `prior` | It holds more, the run has `resumed_from`, its `export_status` is not `ok`, and no stash folder exists. The export moves the content aside first and goes on. |
| `stash-blocked` | The same as `prior`, but the stash folder exists. The export refuses. |
| `occupied` | Anything else: the worktree holds more than the `.git` file and the export refuses. |

  It raises `OSError` if the worktree cannot be listed. It reads the worktree as the export does
  (`Path(run.get("worktree", ""))`) and takes the slug as a parameter.
- **`EXPORT_ACCEPTS`.** The tuple `("pristine", "prior")`: the states in which `runs export` goes on
  to the volume.

One principle ties the design together. `dirtywork runs export <slug>` is the command that gets the
work of an unexported run out of its volume. The other commands step aside for it, and they send the
user to it only in the states in which it would accept the run. No new text points at `--force` as the
way forward.

## Rulings by the owner

Given on 2026-12-13 at 08:56 CST; all three were accepted.

1. `resume` refuses (it does not only warn) for a Docker run with no finished export.
2. `runs clean` without `--force` keeps the volume of any run with no finished export, including
   runs of older releases that recorded no export status. This needs a release note.
3. `runs export` prints `cannot query docker: ...` for a Docker error that is not "no such volume".

## The design, in three commits

The three commits are stacked in this order. Each was built by one worker run.

### Commit A: one function for the worktree state (no change of behaviour)

- `dirtywork/resume.py` gains `EXPORT_ACCEPTS` and `export_worktree_state`, as described above.
- `_export_locked` in `dirtywork/runs.py` calls it once and branches on the state. Every message, exit
  code and the order of the checks stay as they were. The existing tests pass unchanged.
- New tests: `tests/test_export_worktree_state.py`. Each of the five states, the `OSError`, the
  missing `worktree` key, and a table test that runs the real `cmd_export` against a fake Docker over
  every combination of pristine or not, `resumed_from` or not, `export_status` (`n/a`, `ok`, missing,
  `export_failed: x`) and stash present or not. It asserts that the export gets past its worktree
  checks exactly when the state is in `EXPORT_ACCEPTS`.
- A 480-scenario comparison of `cmd_export` before and after this refactor found no difference
  (review round 2, repeated in round 3).

### Commit B: issue #237, `runs clean` keeps the volume

Changes in `dirtywork/runs.py`:

- `_clean_docker_resource(kind, name, repo, slug, log, *, keep_why=None)`: when the resource exists,
  its labels match this run and `keep_why` is given, it appends `("skip-<kind>", f"'{name}': {keep_why}")`
  and does not remove it.
- `_unexported(data)` is true when run.json records a volume and `export_status` is not `ok`. The
  guard is on when the run is unexported and `--force` was not given. `_clean_one` passes `keep_why`
  for the volume only then.
- `_keep_volume_why(slug, data)` builds the reason. `<status>` is run.json's `export_status`, or
  `not recorded` when it is missing or empty. All three texts start with the same clause (HEAD):

```text
run.json records no finished export (export status: <status>), so this volume may hold the only copy of the work
```

  The spec called the three texts T1, T2 and T3. Each is the detail of a `skip-volume` log entry, after `'<volume>': `.

  T1, when the state is in `EXPORT_ACCEPTS`:

```text
run.json records no finished export (export status: <status>), so this volume may hold the only copy of the work -- run 'dirtywork runs export <slug>' first
```

  T2, when the state is `occupied` and run.json has no `resumed_by` (the export would refuse; the
  work may already be in the worktree):

```text
run.json records no finished export (export status: <status>), so this volume may hold the only copy of the work, but 'dirtywork runs export <slug>' would refuse because the worktree is not empty -- if the work is already in the worktree, remove the volume with 'docker volume rm <volume>'
```

  T3, in every other case: the state is `missing` or `stash-blocked`; the state is `occupied` and
  run.json has `resumed_by` (the files may be a later run's); the worktree cannot be read; or run.json
  records no worktree (that case is not passed to the helper):

```text
run.json records no finished export (export status: <status>), so this volume may hold the only copy of the work, and 'dirtywork runs export <slug>' would refuse the worktree as it is -- run it to see why
```

- The `kept-run-dir` line is built in one place (`_kept_run_dir`). When the guard is on, whatever was
  skipped:

```text
kept-run-dir: <run folder>: kept because a resource it describes was not removed (--force skips the check that keeps a volume with no finished export)
```

  Otherwise it is unchanged:

```text
kept-run-dir: <run folder>: kept because a resource it describes was not removed -- re-run with --force
```

  The `kept-worktree` line is unchanged. `cmd_clean` exits 1 for any skip, as before.
- A run still marked `running` whose process is dead, without `--force`. `_staleness(slug, data,
  force)` now takes the slug. When the run is unexported, the refusal is built from the same function
  as the volume texts (Docker is not asked here, hence the "if"):

```text
status is 'running' with a dead host process; if docker volume <volume> still exists: <T1, T2 or T3> (--force confirms the cleanup; it skips the check that keeps a volume with no finished export)
```

  Otherwise (host-mode run, or an exported Docker run) the old refusal is printed:

```text
status is 'running' with a dead host process -- pass --force to confirm cleanup
```

  With `--force`, `_staleness` behaves as before.
- Unchanged: the container is removed first; an absent volume is not a skip; foreign labels are
  reported as before; with `--force` the cleanup is as before; `--all` uses the same function.
- New tests: `tests/test_clean_keeps_unexported_volume.py`. Two existing fixtures describing a Docker
  run gained `"export_status": "ok"` (`tests/test_runs.py::test_clean_removes_matching_container_and_volume`
  and the Docker-marked
  `tests/test_docker_runs.py::test_docker_runs_clean_label_match_removes_pair_and_spares_decoy`).

### Commit C: issue #238, `resume` does not start on such a run

Changes in `dirtywork/sandbox/docker_cli.py`:

- `DOCKER_ABSENT_RE` (the "no such object, container or volume" pattern) moved here from
  `dirtywork/runs.py`, with its comment, so there is one copy.
- `volume_exists(name) -> bool` runs `docker volume inspect <name>`. Three outcomes:
  1. exit 0: it returns `True`;
  2. non-zero and the output matches `DOCKER_ABSENT_RE`: it returns `False`;
  3. any other non-zero answer (a stopped daemon, an empty output): it raises `DockerError` carrying
     the last line of the output that is neither empty nor just `[]` (Docker prints `[]` first when
     a volume is absent, so the first line is not the error), or
     `docker volume inspect <name> failed` when there is no such line.

  An exception of `run` itself (timeout, no docker binary) passes through.

Changes in `dirtywork/resume.py`, function `check_resumable(prior, *, alive=pid_alive, volume_exists=None)`.
The keyword `volume_exists` is for tests; `None` means `docker_cli.volume_exists`, resolved at call
time. After `preflight_run_worktree` (which already refuses a live process, a missing worktree, a
worktree that is not a linked worktree of the repo, and any parked stash), a second step runs only for
a prior run that records a `volume` and whose `export_status` is not `ok`. For any other run the
worktree is not listed and Docker is not asked.

- If the worktree cannot be read, the refusal is (state: none, the read failed):

```text
cannot read worktree <worktree>: <error>
```

- If `export_worktree_state` is not in `EXPORT_ACCEPTS` (in practice `occupied`: a first run whose
  work is already in the worktree), nothing changes and Docker is not asked.
- Otherwise `volume_exists(<volume>)` is asked, and every outcome is a `ResumeError`:

  Docker cannot be asked (any exception), state `pristine` or `prior`:

```text
run <slug> has no finished export, and docker cannot be asked whether its volume <volume> still exists (<error>). Try again when docker answers
```

  The volume exists, state `pristine`:

```text
run <slug> has no finished export: its work is still in docker volume <volume>, not in the worktree. Run 'dirtywork runs export <slug>' first, then resume
```

  The volume exists, state `prior` (`<stash>` is the stash folder):

```text
run <slug> has no finished export: its work is still in docker volume <volume>. Run 'dirtywork runs export <slug>' first; it keeps the worktree's present content in <stash>, and resume refuses until that folder is deleted (check the export before you delete it)
```

  The volume does not exist, state `pristine`:

```text
run <slug> has no finished export and its docker volume <volume> does not exist, so there is nothing to resume from: the worktree holds only its .git file. Start a new run instead
```

  The volume does not exist, state `prior` (this is also true for a resume that failed before it
  wrote anything):

```text
run <slug> has no finished export and its docker volume <volume> does not exist, so nothing of its own is left to resume. Resume run <resumed_from>, which it was resumed from, if that run still exists, or start a new run
```

- `check_resumable` still returns `None`; `dirtywork/__main__.py` is not changed. `runs snapshot`
  calls `preflight_run_worktree` directly and is not changed.

Changes in `_export_locked` (`dirtywork/runs.py`):

- It asks `docker_cli.volume_exists(volume)`. An absent volume prints the old text, byte for byte:

```text
error: volume '<volume>' does not exist -- nothing to export (it may already have been removed by 'runs clean')
```

  A missing docker binary reads as before. A Docker error that is not "no such volume" (an empty
  output included) now prints, with exit 2, instead of saying the volume does not exist:

```text
error: cannot query docker: <error>
```

- The `occupied` refusal gains two sentences when run.json has `resumed_by` and its `export_status`
  is not `ok`. `<R>` is the `resumed_by` slug:

```text
error: worktree <worktree> is not empty (it holds more than the .git file); the export refuses to overwrite work already on disk. Run '<R>' has resumed this run since, so the worktree may hold that run's work. If docker volume <volume> still exists, it holds the work of '<slug>': move what is in the worktree somewhere else, leave only the .git file there, then run this command again
```

  In every other case the refusal is unchanged:

```text
error: worktree <worktree> is not empty (it holds more than the .git file); the export refuses to overwrite work already on disk
```

- New tests: `tests/test_resume_refuses_unexported_run.py`. Another existing test changed: the fake
  of `tests/test_runs.py::test_cmd_export_missing_volume_exits_2` answers with Docker's real text
  instead of an empty output; its assertion stays.

## What each command does, state by state

"Clean" is `runs clean <slug>` without `--force` for an unexported run whose volume exists and carries
this run's labels. "Resume"
is `dirtywork resume <slug>` of that run.

| Worktree state | Clean prints | Resume does |
| --- | --- | --- |
| `pristine` | T1 | Asks Docker. Volume exists: refuses (work still in the volume, "not in the worktree"). Volume absent: refuses ("nothing to resume from", start a new run). Docker cannot be asked: refuses ("cannot be asked"). |
| `prior` | T1 | Asks Docker. Volume exists: refuses (export first; names the stash folder). Volume absent: refuses (resume `<resumed_from>` or start a new run). Docker cannot be asked: refuses. |
| `stash-blocked` | T3 | The existing preflight refuses first, because a stash folder exists beside the worktree. The new step adds nothing. |
| `occupied`, no `resumed_by` | T2 | Left to the existing checks; Docker is not asked. |
| `occupied`, with `resumed_by` | T3 | Left to the existing checks; Docker is not asked. |
| `missing` | T3 | The existing preflight refuses ("is missing; nothing to resume"). |
| Worktree cannot be read | T3 | Refuses with `cannot read worktree <worktree>: <error>`. |
| run.json records no worktree | T3 | Refused before `check_resumable` runs: `load_prior_run` requires the key and raises `<run folder>/run.json is missing 'worktree'`. |

For a run that is exported (`export_status` is `ok`), or a host-mode run, nothing in this table
applies: `runs clean` removes the volume as before and `resume` does not list the worktree or ask
Docker.

## Changed on purpose

These are the release notes owed for 0.15.0. The repository has no changelog file; they go into the
release text.

1. `runs clean` without `--force` keeps the volume of a Docker run with no finished export. This
   includes runs of older releases whose run.json records no export status, if their volume still
   exists. Remove such a volume with `--force` or `docker volume rm`.
2. `resume` refuses a Docker run with no finished export while `runs export` would accept its
   worktree. This also refuses a resume that failed before its sandbox started, and a first run whose
   worktree holds only the `.git` file and whose volume is gone.
3. `runs export` prints `error: cannot query docker: ...` (exit 2) for a Docker error that is not "no
   such volume", including the case of no output at all. It used to print that the volume does not
   exist.

## Accepted as it is

These are documentation items, not defects of this change.

- `--force` on `runs clean` also skips the checks that protect a worktree with uncommitted changes
  or commits, and it is the only way to clean a run still marked `running` whose process is dead.
  That is the behaviour from before. The new texts do not describe it, and do not change it.
- The existing line `skip-worktree: ...: has uncommitted changes (pass --force to remove anyway)` and
  the existing `kept-worktree` line keep their wording.
- The preflight's text for a pre-resume stash ("an earlier resume of this run was interrupted ...
  Move its contents back ... (or delete the stash ...)") keeps its wording. The new resume refusal for
  the `prior` state says to delete the folder, and so does the export's own closing line.
- A resume that failed before its sandbox started, and a first run whose worktree holds only `.git`
  with no volume, are refused where they were accepted before. Nothing is lost by it.
- A run from an older release with no `export_status` in run.json and a volume that still exists is
  kept by `runs clean` until `--force` or `docker volume rm` (owner's ruling 2).
- A kept volume of a run whose `export_status` is `ok` (`--keep-volume`) is removed without `--force`,
  as before: its work is on the host.

## No test may reach real Docker

In rounds 3 and 4 a table test of the reference called the real `cmd_export` with a fake that said
"the volume exists". The real export then started a helper container and created an empty, unlabelled
volume on the owner's machine. The cause: some functions bind their default arguments at import time
(`resolve_image(run=run)`, `export_run(run=docker_cli.run, popen=subprocess.Popen)`), so a test that
fakes `docker_cli.run` does not cover them. It was found through a reviewer's guard log, before any
worker run. The owner was told, the empty volume was removed on his word, and issue #242 was filed
("The default test suite can start real Docker").

The rule for the new tests:

- A test that calls the real `cmd_export` only to see whether it gets past the worktree checks makes
  the fake answer the volume question with Docker's "no such volume" text. The export stops there; the
  volume question being asked is the proof that it got past.
- A test that needs the export to finish fakes `docker_cli.resolve_image`,
  `docker_cli.validate_objects_dir` and `export.export_run`, as
  `tests/test_export_lock_and_index.py::_env` does.

Since then, every planner-side pytest run goes through a guard plugin that blocks and logs any
`docker` process a test starts. On the final reference the guard log names no new or changed test. It
still names seven existing tests on `main` that start `docker ps -a` or `docker volume ls`; that is
issue #242.

## What the review rounds changed

The design was attacked by reviewers (Sonnet agents, scratch clones only) in six rounds.

- Round 1 (rejected). The `runs clean` advice was wrong where the export refuses, and one sentence of
  the export refusal made claims nobody had checked. Now there are three texts, chosen by the
  worktree state, and the sentence added to the export refusal is conditional and claims nothing it
  has not checked.
- Round 2 (rejected). The `kept-run-dir` line steered to `--force`; a dead "running" run lost its
  volume without a word; a stopped daemon was read as "the volume does not exist"; a warning was
  printed before later refusals. Now no new text recommends `--force`; the dead-running refusal names
  the volume; `volume_exists` tells "absent" from "cannot ask"; the warning became a refusal.
- Round 3 (rejected). The dead-running refusal said "export first" in every state, and the advice for
  a resumed run ran into the stash folder that the export keeps. Now that refusal is built from the
  same three texts, behind "if docker volume ... still exists", and the `prior` resume refusal names
  the stash folder.
- Round 4 (rejected). A Docker-marked fixture was not updated; a clause of the `kept-run-dir` line
  was untrue; `[]` was printed as Docker's error text; "not in the worktree" was untrue in a short
  window. Now the fixture has `export_status: ok`, `volume_exists` skips `[]` lines, and the `prior`
  text no longer says "not in the worktree".
- Round 5 (rejected). A clause said `--force` skips "the checks that protect the worktree", but two
  of those checks are not skipped; two smaller wording points. Now the clause names only the one check
  this change adds: "it skips the check that keeps a volume with no finished export".
- Round 6 (accepted). 0 must-fix and 0 should-fix. Every clause of every new or changed message was
  walked against the states it can be printed in. Rounds 2 to 6 together used 1,786,798 Sonnet tokens;
  the figure for round 1 is not recorded.

After round 6 the planner made two readability edits with no change of behaviour or of any message:
a type hint in `runs.py`, and the two-case branch of the "volume exists" refusal in `resume.py`
written as two cases. The full suite on the final reference under the Docker guard: 3,424 passed, 10
skipped, 38 deselected in 184.68 s.

The lesson. Rounds 1 to 5 each rejected the design, and in most of them the findings were about a
sentence in a message that was untrue in some state, not about what the command does. A message must be
checked clause by clause against every state in which it can be printed, and a clause that says more
than the code has checked should be cut.

## Out of scope

- Issue #242: a repository-level guard so that no unmarked test can start Docker. It comes after this
  work.
- Two existing behaviours noticed and left alone:
  - `runs clean --force` on a run still marked "running" whose process is dead removes a worktree
    with uncommitted work without a check.
  - The resume preflight's stash text says "move its contents back" also after a finished
    `runs export`.
- The Docker-marked test
  `tests/test_docker_runs.py::test_docker_runs_clean_label_match_removes_pair_and_spares_decoy` is run
  by no CI job. With the owner's word the planner ran it once against the real Docker daemon
  (2026-12-13, 11:33 CST): it passed. Not verified: that it fails on the new code without its fixture
  change; that was shown on a fake-Docker replica only.
