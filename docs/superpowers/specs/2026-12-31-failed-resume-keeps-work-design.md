# A resume that never started leaves the earlier run its work: design (issue #278)

## What was wrong

1. A `resume` wrote `resumed_by` into the earlier run before its own sandbox was built. When the setup
   failed, was cancelled or was killed, the mark stayed. The earlier run then counted as superseded: it
   was not on "Needs review", and `runs review-start` and `runs verdict` refused it.
2. `runs clean` kept a shared worktree only for a run that has `resumed_by` itself. The failed resume has
   none, so `runs clean <failed resume> --force` removed the worktree and the branch, with the earlier
   run's work in them.
3. The same clean deleted a stash folder that the failed resume had made, and the branch when the worktree
   was already gone. Both can hold the earlier run's work.

## What changes

1. **The mark is set when the worker starts**, right before the first turn. A setup that fails, a Ctrl-C, a
   held SIGTERM and a kill before that point leave the earlier run as it was. There is nothing to undo, so
   no way out of the setup can forget it.
2. **The mark goes to every run that is taken over.** A resume that never started can be resumed itself. The
   new run then also takes over from the run before it, so that one is marked too.
3. **A resume that never started owns nothing.** Its clean keeps the worktree, the branch and its stash
   folder, and names the run whose work came into the worktree last. Its volume and its record go. When no
   record of such a run is left, the clean does what it did before. One exception came later the same day
   (F1 and F2 in the [release ledger](../bench/2026-12-31-release-0.16.1-ledger.md)): if there is a stash
   folder, a clean without `--force` keeps it, and this run's record with it.
4. **`runs clean` leaves a worktree in which another run is running.** The early mark also protected the
   worktree while a resume was being set up; this check does that now.
5. **An old mark is corrected.** 0.16.0 and older can have marked the earlier run for a resume that never
   started. When that resume is cleaned, the mark names the run that did bring work in, or nothing.
   Otherwise it would point to a record that no longer exists, and nobody could clean the worktree.
6. **The transcript is opened before anything that can fail.** A resume that could not write its
   `--run-info-file` had no transcript, so nothing proved that its worker never started.
7. **The dashboard** lists a resume that never started only while it is the only way to the work: the
   earlier run's record is gone, or still names it. A resume that was killed before its worker started
   counts as never started too.

"Never started" is one question with one answer in the code: the transcript can be read, and no event in it
is `run_start`, `assistant` or `tool_result`. A transcript that is missing or damaged proves nothing, and
then everything stays as before.

## Considered and not chosen

- **Set the mark early and take it back on failure.** Needs a step on each way out of the setup, cannot run
  after a kill, and has to know which value it replaced.
- **Leave the mark and let every reader work out whether it counts.** The dashboard, `runs list`, `clean`,
  `review-start` and `verdict` would each need the other run's record, and tools that read `run.json`
  directly would still be misled.
- **Refuse to resume a resume that never started.** Simpler than marking two runs, but it takes away the only
  way on in host mode when the earlier run's record is gone.

## Found by the review, not in it

- With the worktree removed by hand, a plain `runs clean` deletes the run's branch even when it holds
  commits. It did so before, for every run.
- A record without `started`, which no version writes, is not seen as the owner of a worktree.
- Issue #243: another try when the container fails to start.
