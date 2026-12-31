# Runs that stay on "Needs review" or "Running" for ever

2026-12-31. Approved by Jim at 09:06 CST.

## What was seen

The dashboard said that 6 runs wait for a review and that 1 run is active.

- **Five of the six had nothing to review.** Their container failed to start (issue #243), so each ended
  `sandbox_error` after about a second. The worktree and the branch were removed again, and the same
  brief was launched once more as a new run and accepted. The dashboard counts every ended run without a
  verdict as waiting; it did not know that a worker can fail to start. The launch script had also started
  a review timer on each of them before it stopped.
- The sixth run holds real work and belongs on the list.
- **The active run had been dead for 112 days.** A run is taken for alive when a process with its number
  exists. The system had given that number to another program.

Of 951 recorded runs, six never started: these five, and one that already had the verdict `cleanup`.

## What changes

1. **A worker that never started leaves nothing to review.** Such a run is not on the list, not "In
   review" and not in the counts, and its page says "Nothing to review". All of this must be true:
   - the transcript has a `run_end`, and no `run_start`, no answer and no tool result;
   - the status is `sandbox_error`, `model_error` or `interrupted`, the only ones that such a run can get;
   - `run.json` and the transcript were read without a warning;
   - the run is not a resume. (Changed later the same day for issue #278: a resume that never started is
     left off too, even when it was killed before it could record its end, as long as the earlier run's
     record can be read and does not name it in `resumed_by`. See
     [its design](2026-12-31-failed-resume-keeps-work-design.md).)

   The commands do not change: `runs review-start` and `runs verdict` still take such a run, so it can
   be closed as `cleanup`.
2. **A run with a verdict is over.** A verdict is refused while the worker works, so a live process with
   that number is another program.
3. **A run records when its process started** (`host_start` in `run.json`). A live process with the run's
   number is another one only when both starts are known and differ. In every other case the run counts
   as running: a live run that is taken for dead can lose its work to `runs clean --force`.
4. **The skill and the guide** say what to do with a run whose container did not start: no review timer,
   no verdict, launch it again.

The rules of 2 and 3 stand in one function, `still_running` in `dirtywork/resume.py`. The dashboard, `runs
list`, `end`, `export`, `clean`, `snapshot` and `resume` all ask it.

## Approaches that were not chosen

- **A new field for "never started".** It would miss the runs that exist already, and the ways to fail
  that write no such field. The transcript has the proof.
- **"The process started later than the run", without a new field.** On Linux the start of a process is
  worked out from the time of the boot, so a clock that is set forward (WSL2 after a sleep) moves it. A
  live run could look dead. This also leaves records of older releases without a verdict as they were.
- **Dropping the `run_end` condition.** After a power cut the transcript can be empty although the worker
  had worked.
- **Hiding a failed resume too.** The earlier run is marked as superseded before the sandbox starts, so
  the failed resume can be the only run on the list that leads to the earlier work (issue #278, solved
  on the same day in [a design of its own](2026-12-31-failed-resume-keeps-work-design.md)).

## Not in it

- Issue #278: a resume that fails to start hides the earlier run, and cleaning it with `--force` deletes
  that run's work. See [its design](2026-12-31-failed-resume-keeps-work-design.md).
- Issue #243: another try when the container fails to start.

## Not checked

- Whether macOS keeps the start of a process when the clock is set. If it does not, a run that is working
  while the clock is set could be taken for dead.
- WSL2 itself. The Linux part was tried in the worker image.
