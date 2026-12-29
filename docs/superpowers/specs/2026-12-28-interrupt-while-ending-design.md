# A Ctrl-C at the very end of a run, and closing old dead runs

Date: 2026-12-28. Status: approved by the owner on 2026-12-28.

## Why

When a Docker run has finished its export, dirtywork still removes the worker's container and its volume, and only then writes the run's end into `run.json`. A Ctrl-C in those last seconds ends the command in a Python traceback. The work is safe in the worktree, but the run is recorded as `running` for good, and nothing says that the volume may still be there. This was seen in 4 of 4 tries with real Docker. The owner wants it fixed before the next release.

A hard kill or a power cut leaves the same kind of record, and no code can prevent that. Today the only way to close such a run is to delete it.

## Approaches

- **A. Write the end first, then clean up (chosen).** The run's end goes into `run.json` before the container and the volume are removed. A Ctrl-C during the clean-up is caught and gives one line. The path for failed runs already works in this order, so both paths become the same.
- B. Ignore Ctrl-C while the run is ending. Simple to explain, but a Docker that hangs could then not be stopped for up to several minutes.
- C. Only catch the Ctrl-C and keep the order. The smallest change, but a second Ctrl-C, or a kill in the same seconds, still leaves the run as `running`.

## Part 1: Ctrl-C while a run is ending

- `run.json` gets the final status, the export result and all other end fields before the clean-up starts.
- The first Ctrl-C during the clean-up stops the clean-up. The command prints one line, then the normal JSON result, and exits with the code the run has earned: 0 for a completed run.
- The line, when the work was exported: `the run is finished and its work is in <worktree>, but docker volume dw-<slug>-work may still exist. Remove it with: docker volume rm dw-<slug>-work`, followed by the existing advice for a volume that is in use. When there was no finished export, the present text stays: the volume is kept, and it says how to recover the work.
- The same line appears when Docker refuses to remove the volume or does not answer. Today that is silent.
- A second Ctrl-C ends the command at once, without a traceback, with exit code 130. The record is complete by then.
- `runs clean <slug>` removes such a leftover volume later, as it does today.

## Part 2: `dirtywork runs end`

A new command closes a run that is still recorded as `running` although its process is gone. It deletes nothing.

- `dirtywork runs end <slug>` for one run, `dirtywork runs end --all` for every such run. With `--all`, a run that is still working is skipped with a line.
- The status becomes the end that the transcript records, else `interrupted`. `ended` becomes the time of the last transcript entry, because the real time is not known.
- A verdict, a note, the review time, the worktree, the container and the volume stay as they are.
- If the run names a volume and has no finished export, one more line says that the volume may hold work, and names the command that comes next.
- It refuses when the process is alive, or when no process id is recorded. If another program has taken over the old process id, the run counts as alive; the message names the id so that the user can look.
- `runs list` and the dashboard never change a record by themselves. That stays so.

A dead run whose transcript records no end becomes `interrupted`. A verdict stays, so the acceptance rate does not move.

## Not in this change

Hard kills cannot be caught; Part 2 is the answer to them. Nothing changes for a Ctrl-C while the worker works or while the export runs: PR #236 covers those. (The build found one exception, the export after a run has failed; it is closed in the same pull request.)

## Checks

- Tests with a fake Docker: a Ctrl-C at each step from the end of the export to the printed result, once and twice; a refused and a hanging volume removal; exactly one JSON object on stdout in every case but the second Ctrl-C.
- `runs end`: dead, alive, no process id, a recorded end, a verdict present, a resumed run, `--all`, a broken `run.json`.
- Real Docker, with throwaway names: Ctrl-C while the container and while the volume is being removed.

## How it is built

By dirtywork with the local worker, in one pull request of its own, after issue #237 and issue #238 are in. `docs/operating.md`, `docs/transcript-schema.md` and the machine contract are updated with it. It goes into 0.15.0.
