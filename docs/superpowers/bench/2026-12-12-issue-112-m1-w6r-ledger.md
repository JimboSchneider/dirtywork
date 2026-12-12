# Issue #112 M1-W6R1 to M1-W6R3 (issue #211): review fixes for PR #236 (the volume goes last, one export at a time, export finishes a resume): run ledger

On 2026-12-12 an external review of PR #236 (brief M1-W6, which keeps the Docker volume when a run is interrupted while it finishes) asked for changes. It named two blocking and two smaller problems, all four were reproduced with failing tests before any fix was written, and three briefs fixed them: M1-W6R1, M1-W6R2 and M1-W6R3. The released dirtywork 0.14.1 ran each brief against this repository with Qwen3.6-35B-A3B as the worker. Each brief was done in one run, with every changed file byte-identical to the planner's reference commit (14 of 14 files). There was no resume, no feedback round and no Claude-implementer fallback; every byte of code and tests came from the worker. In a check with real Docker and real Ctrl-C signals, the work was never in neither place in 26 runs on the fixed tree, while the tree before the fix lost it in 3 of 3 runs of the two-export race. The runs commit nothing: the changes are uncommitted in the run worktrees, and the planner committed the three steps afterwards as `ebf0e5f`, `403ba30` and `89aca79`. The merge of PR #236 is on hold, and nothing was pushed while this ledger was written.

## How to read this ledger

- **Brief**: the written task given to the worker model. Here it is the plan's brief M1-W6R1, M1-W6R2 or M1-W6R3, launched word for word.
- **Edit pair**: "replace this exact text with that exact text" in one file. A brief is a list of edit pairs, plus the full text of any new file.
- **Dry run**: before the worker runs, the planner (here Claude, the model that also reviews the result) makes the same change itself on a scratch clone, tests it, and generates the brief from that exact diff. The dry run is the answer key.
- **Round**: one pass of the dry run: build or amend the reference, test it, then try to break it. This work took three rounds.
- **Attack review**: a review whose job is to break the fix, for example by interrupting it at an awkward moment. It is not a check that the fix looks right.
- **Reference commit**: the dry run's commit for a step, in the scratch clone. The worker's result is compared with it.
- **Replay check**: apply the brief's edit pairs mechanically, with a script, to a clean tree and compare the result with the reference commit. If they differ, the brief is wrong, and no worker can be blamed for it.
- **Byte-identical**: two files have exactly the same bytes, checked with `cmp`. It is the strictest way to say the worker's result equals the reference.
- **Verify gate**: after the worker says it is done, dirtywork itself runs the test command (`python3 -m pytest -q -p no:cacheprovider`) inside the worker's container. The run only counts as passed if that exits 0. It passes or fails on test results only, so it cannot see a comment or any text that no test reads.
- **Red check**: run a step's tests against the code from before the step. The tests that guard the new behaviour must fail there. If they pass on the bug, they do not guard against it.
- **Nudge**: a message dirtywork sends when the worker stalls or answers without using a tool. 0 means the worker never needed one.
- **Firewall denial**: dirtywork refused a tool call from the worker, for example a path outside its workspace. 0 means none were refused.
- **Resume with feedback**: `dirtywork resume <slug> --feedback-file <file>` starts a second run on the first run's worktree and gives the worker the reviewer's feedback. It was not needed here.
- **Free and inactive memory** (macOS): "free" is memory nothing is using at all. "Inactive" is memory the system keeps as cache and can usually hand back when something needs it. The worker model's weights on the GPU are "wired" and not in either column. The sampler records free and inactive only, so a low free figure is normal on this machine.

Other words used below:

- **Sandbox, volume, export**: in Docker mode the worker runs in a container, and the files it edits live in a Docker volume (the container's disk), not in the worktree on the host. When the worker is done, dirtywork copies ("exports") those files to the host worktree. Until then the volume holds the only complete copy of the work.
- **Worktree**: a separate checkout of the same repository in its own folder, so a run does not touch the main checkout.
- **Stash folder**: when a run is a resume of an earlier run, its worktree can already hold the earlier run's files. Before exporting, dirtywork moves them aside into a folder named `<worktree>.pre-resume-<slug>`. That folder is the stash folder. If the export fails, the files are moved back. If it works, the folder is kept and its place is printed.
- **Export lock**: a lock on the file `.export.lock` in the run's folder. `dirtywork runs export` takes it, and it does not wait: if another export of the same run holds it, the command refuses at once.
- **Git index**: git's own record of what is staged in a checkout. If it is wrong after an export, `git status` shows every file of the base as deleted and untracked, even though the files are fine.
- **Bionic**: the local application that serves the worker model on `http://localhost:1234`.

## What the review found and what was decided

The review was pasted into the planning session on 2026-12-12 at 09:52 CST. Who or what wrote it is not recorded. It said it had not modified the repository or posted anything to GitHub, that all seven GitHub checks had passed, and that the merge should be held until both blocking findings were fixed. The PR head it looked at was `60289a8`.

| | Finding | Weight | Where it comes from |
| --- | --- | --- | --- |
| 1 | Two `dirtywork runs export` of the same run at the same time can destroy recovered work. | Blocking | New in PR #236 (a regression against `main`) |
| 2 | A resumed run can still lose its new edits if it is interrupted at the very end of the export. | Blocking | Older than PR #236 (also on `main`) |
| 3 | The recovery command `dirtywork runs export` can refuse after an interrupt: partial files are left in the worktree of a first run, and earlier content is in the worktree of a resumed run. | Smaller | Older than PR #236 |
| 4 | After a successful `runs export` the worktree's git index is wrong. | Smaller | Older than PR #236 |

All four were reproduced with failing tests before any fix was written (fake Docker, six test files, eight agents). Two wider sweeps of the same code found more windows of the same kinds: a second `finalize()` call after an interrupt could export twice or record a false `export_failed`, a second Ctrl-C inside the interrupt handler could leave partial files, and several two-terminal cases (listed under "What is still open").

The rule behind the fix: the Docker volume is the last thing to go. `export_run` never removes it. Whoever called it removes it, and only after the work is safe on the host. An interrupted export leaves the worktree as it was before the export and keeps the volume, so `dirtywork runs export <slug>` can finish the job.

## The three steps

One brief and one worker run each, stacked on the PR's branch.

| Brief | What it changes | Files | Insertions | Deletions | New tests |
| --- | --- | ---: | ---: | ---: | ---: |
| M1-W6R1, "the volume goes last" | `export_run` no longer removes the volume; `DockerSandbox.stop()` and `runs export` do, after the work is on the host. An interrupted export wipes its partial files from the worktree first, then removes its container, and keeps the volume. `finalize()` remembers a finished export, so a second call never exports twice. | 6 | 406 | 17 | 15 |
| M1-W6R2, "one export at a time" | A shared file-lock helper in `dirtywork/rundir.py` and `export_lock(run_dir)`. `runs export` takes the lock, reads `run.json` again, and a second export is refused with exit 2. After a successful export the git index is read (`host_read_tree`); an unreadable index only warns. | 4 | 250 | 5 | 10 |
| M1-W6R3, "export finishes a resume" | The stash and restore of a resumed run's earlier worktree content become two shared helpers in `dirtywork/sandbox/export.py`. `runs export` accepts the non-empty worktree of a resumed run whose export never finished: it moves the content into the stash folder, exports, moves it back if the export fails, and keeps it and says where it is if the export succeeds. An existing stash is never overwritten. | 4 | 194 | 17 | 8 |
| All | | 10 distinct | 850 | 39 | 33 |

Files per step:

- R1: `dirtywork/runs.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_export_flow.py`, `tests/test_volume_outlives_export.py` (new), `tests/test_volume_outlives_export_amendments.py` (new).
- R2: `dirtywork/rundir.py`, `dirtywork/runs.py`, `tests/test_export_lock_and_index.py` (new), `tests/test_export_lock_reopens_the_run.py` (new).
- R3: `dirtywork/runs.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_export_finishes_interrupted_resume.py` (new).

Only one existing test assertion changed: `tests/test_export_flow.py::test_export_run_happy_path` used to assert that `export_run` issues `volume rm`; it now asserts the opposite. The product code across the three steps is 4 files (`dirtywork/runs.py`, `dirtywork/rundir.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`): 159 insertions and 38 deletions between PR head `60289a8` and the final commit.

New messages (exact text):

- `error: another 'runs export' of '<slug>' is in progress; wait for it to finish` (exit 2)
- `error: cannot lock run '<slug>' for export: <error>` (exit 2)
- `warning: the work is exported into <worktree>, but its git index could not be read: <error>; run: git -C <worktree> read-tree HEAD` (exit stays 0)
- `warning: the work is exported, but docker volume <volume> could not be removed; remove it with: docker volume rm <volume>` (exit stays 0)
- `error: worktree <worktree> is not empty and a stash from the interrupted run is still at <stash>; dirtywork will not guess which one is newer. Check both, leave only the .git file in the worktree, then run this command again` (exit 2)
- `the worktree's earlier content is kept at <stash>; delete it once you have checked the export (resume and snapshot refuse while it is there)` (printed before the `exported ...` line)
- `warning: the worktree's earlier content could not be moved back from <stash>: <error>`

## The dry run took three rounds

The dry run was done by the planner on a scratch clone; nothing was written in the repository.

- Round 1: three reference commits (`6871509`, `fe10ff7`, `8c93688`), host suite 3,275 passed. Three attack reviews (interrupt windows, locking, regression) then found: a second Ctrl-C inside `export_run`'s interrupt handler skipped the worktree wipe; an interrupt after a good export but before the result was remembered let a second `finalize()` export again and record a false `export_failed`; `run.json` was read before the lock was taken; a restore on the failed-export path was unguarded; a warning was printed for a volume that was already gone.
- Round 2: those were fixed (`0721814`, `29881c1`, `4b736bf`), host suite 3,284 passed. An end-to-end check then found one more narrow window: on a resumed run, an interrupt in the few statements after `export_run` returned and before the result was remembered left the earlier content stranded in the stash folder (nothing lost, but a second `finalize()` raised `FileExistsError`).
- Round 3: closed by remembering the finished export inside the same `try` (`6e9209c`, `86ef19b`, `e533f8c`), host suite 3,286 passed. These three are the reference commits the worker runs were compared with.

The six original reproduction test files were run against the final tree: 34 tests, 15 passed as written. Of the 19 that fail as written, none is a miss of the fix after round 3:

- 8 hook the old `volume rm` inside `export_run`, which no longer exists.
- 6 cover the cases left out on purpose (below).
- 2 use a `run.json` without `resumed_from`, which real runs record (all 7 tests of that file pass once it is added).
- 1 asserts the index straight after the low-level extraction, while the fix reads the index in `runs export` and in `finalize()`.
- 2 cover the round-2 window and were written before the design: they expect the new work on the host there, while the final tree leaves the earlier content in the worktree, no stash folder, and the new work in the kept volume. Re-run on the final tree on 2026-12-12 the state was `new: False, old: True, stash: False, volume: True`, and the "kept" line was printed.

## Worker setup

Host: Apple M5 Max, 128 GB, macOS 27.2.1, Docker 29.7.2, Bionic on `http://localhost:1234`. The Docker Desktop virtual machine size was not recorded. Release: `dirtywork==0.14.1` through `pipx run --spec`. The setup was the same for all three runs: model `qwen/qwen3.6-35b-a3b`, image `dirtywork-worker-pytest:0.14`, sandbox docker with `--memory 16g --cpus 8`, `--reasoning-effort none --max-tokens 16384`, verify `python3 -m pytest -q -p no:cacheprovider` with `--verify-rounds 2`, `--max-turns 60 --timeout 1800`. The sampler `tools/soak_sampler.sh` was on for every run.

| | M1-W6R1 | M1-W6R2 | M1-W6R3 |
| --- | --- | --- | --- |
| Run slug | `issue-211-brief-m1-w6r1-the-1212111625-795cb4a6` | `issue-211-brief-m1-w6r2-one-1212112150-708aeb07` | `issue-211-brief-m1-w6r3-export-1212112644-276a56a6` |
| Branched from | PR #236's branch at `60289a8` | run 1's branch at `ebf0e5f` | run 2's branch at `403ba30` |
| Brief | 35,564 bytes; 11 edit pairs and 2 new files | 16,846 bytes; 7 edit pairs and 2 new files | 14,374 bytes; 6 edit pairs and 1 new file |
| Brief sha256 (first 16) | `a29cc8717bfbb107` | `e104f1ab0653bfca` | `3070cf82020c0557` |
| Reference commit (scratch clone) | `6e9209c` | `86ef19b` | `e533f8c` |
| Commit made by the planner after review | `ebf0e5f` | `403ba30` | `89aca79` |

Each brief was generated by a script from the reference diff, replayed from the brief text onto the base tree by its builder, and then replayed again by a second agent with its own applier. All three were byte-identical to the reference both times. The briefs are in the plan, word for word (`docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`, sections "Brief M1-W6R1" to "Brief M1-W6R3").

## Result

Times are US Central (CST), 2026-12-12.

| Run | Start to end (CST) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Firewall denials | Files identical to the reference | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M1-W6R1 | 11:16:25 to 11:18:23 | completed | 21 | 116.5 | 509,216 | 9,833 | 84.4 | 0 | 0 | 6 of 6 | accept |
| M1-W6R2 | 11:21:49 to 11:23:34 | completed | 15 | 103.5 | 275,852 | 4,851 | 46.9 | 0 | 0 | 4 of 4 | accept |
| M1-W6R3 | 11:26:44 to 11:28:28 | completed | 18 | 102.3 | 193,076 | 4,132 | 40.4 | 0 | 0 | 4 of 4 | accept |
| All | | | 54 | 322.3 | 978,144 | 18,816 | 58.4 | 0 | 0 | 14 of 14 | |

- "Wall seconds" is the run's own `duration_s`; it includes the verify gate. "Completion tokens / wall second" is completion tokens divided by that wall time, so it is not the model's generation speed.
- No resume, no feedback round, no Claude-implementer fallback. Every byte of code and tests came from the worker. After each commit the commit's tree hash equalled the reference commit's tree hash (run 3: `9e0a0a053da9cdbcb075364b8a84fdc89e557cea` on both sides).
- Tool calls. R1: `list_dir` 2, `read_file` 9, `edit_file` 11, `write_file` 2, `bash` 3, `finish` 1. R2: `read_file` 4, `edit_file` 7, `write_file` 2, `bash` 3, `finish` 1. R3: `list_dir` 2, `read_file` 5, `edit_file` 6, `write_file` 1, `bash` 3, `finish` 1. So each pair was applied with one `edit_file` call and each new file with one `write_file` call, as the briefs ask.
- Review time recorded by `dirtywork runs review-start` and `runs verdict` (timer): R1 194.7 s, R2 182.9 s, R3 240.6 s. Most of it is the host full suite (166 to 172 s).

## Review checks

Full suite:

| Where | Passed | Skipped | Deselected | Time |
| --- | ---: | ---: | ---: | ---: |
| Host, before (tree `60289a8`) | 3,253 | 9 | 38 | not recorded here |
| Worker container, run 1 verify gate | 3,248 | 29 | 38 | 86.76 s |
| Worker container, run 2 verify gate | 3,258 | 29 | 38 | 85.46 s |
| Worker container, run 3 verify gate | 3,266 | 29 | 38 | 86.65 s |
| Host (macOS, Python 3.12 venv), run 1 worktree | 3,268 | 9 | 38 | 166.38 s |
| Host, run 2 worktree | 3,278 | 9 | 38 | 172.11 s |
| Host, run 3 worktree (final tree) | 3,286 | 9 | 38 | 170.21 s |

The verify gate passed in round 1 of 2 for every run. The container skips 20 more tests than the host; the totals agree (3,266 + 29 = 3,286 + 9).

The touched test files were also run in the worker container on the reference tree, as the briefs state: R1 44 passed, R2 10 passed, R3 8 passed.

Red check (each step's test files run on the host against the code before that step):

- Step 1: 12 failed and 32 passed of 44. The 32 are existing tests of `tests/test_export_flow.py` and new tests that pin behaviour that must not change.
- Step 2: 10 failed of 10.
- Step 3: 6 failed and 2 passed of 8.

## Real Docker, real Ctrl-C (after the three runs)

All the unit tests use a fake Docker. A scratch script (not in the repository; it follows the one used for the M1-W6 ledger) starts the real `python -m dirtywork run`, `resume` and `runs export` in Docker mode against a scripted local model server and sends real SIGINT signals to the process group. A small shim named `docker`, placed first on `PATH`, can hold one chosen docker call open so that a signal lands inside it. FIXED is the final tree (the reference `e533f8c`, byte-identical to commit `89aca79`). BEFORE is the PR head `60289a8`. A second agent then checked every claim against the raw logs and re-ran five cases itself (one fresh-run case at a new delay, two interrupted exports, one two-export race, one resumed-run case). Its results matched.

| Scenario | Tree | Runs | What happened | Work in neither place |
| --- | --- | ---: | --- | ---: |
| Control: a normal run | FIXED | 1 | Exit 0, work on the host, `git status --porcelain` prints exactly `?? MARKER.txt`, volume and containers gone | 0 of 1 |
| Fresh run, second SIGINT 0.1, 0.3, 0.5, 0.7 or 0.9 s after the first (two runs each) | FIXED | 10 | Exit 1, the "kept" line printed and the volume kept in 10 of 10, worktree holds only the `.git` file. `runs export <slug>` then: exit 0, work on the host, index right, volume gone, 10 of 10 | 0 of 10 |
| `runs export` itself interrupted (at the export container `create`, at the `git archive` call, and in the middle of reading the archive; three runs each) | FIXED | 9 | The process dies of SIGINT with a Python traceback; the worktree is back to the `.git` file only and the volume is kept, 9 of 9. A second `runs export`: exit 0, work on the host, volume gone, 9 of 9 | 0 of 9 |
| Two `runs export` of one run, the second started 1 s after the first while the first is held | FIXED | 3 | The first exits 0 and exports; the second exits 2 with `error: another 'runs export' of '<slug>' is in progress; wait for it to finish`; work on the host, volume gone | 0 of 3 |
| The same two exports | BEFORE | 3 | The second reports success (exit 0); the first then fails with `export_failed: worktree not empty` and its cleanup empties the worktree. A volume of the run's name exists afterwards but a further `runs export` brings back no work | 3 of 3 |
| Resumed run, double SIGINT (0.2, 0.5, 0.8 s), then `runs export <new slug>` | FIXED | 3 | Resume exits 1, the earlier content is back in the worktree, no stash folder left, the new volume kept. `runs export`: exit 0, prints where the earlier content is kept, both the old and the new file in the worktree, stash folder holds the earlier content, volume gone, `git status --porcelain` prints `?? MARKER.txt` and `?? MARKER2.txt` | 0 of 3 |
| The same resumed run | BEFORE | 1 | `runs export <new slug>` exits 2: `error: worktree <path> is not empty (it holds more than the .git file); the export refuses to overwrite work already on disk`. The new work stays in the volume | 0 of 1 (not lost, but not recoverable with the command) |

That is 30 runs by the first agent (26 on FIXED, 4 on BEFORE) and 5 re-runs by the checker (all on FIXED). On FIXED the work was never in neither place. No containers or volumes of the check were left in Docker afterwards.

Read these numbers with care:

- A first pass of the fresh-run scenario was invalid and thrown away: the script had been started as a background shell job, where SIGINT is ignored, so the signals did nothing. The script was fixed (it resets SIGINT to the default in every process it starts) and that scenario and everything after it were run again. Only the valid pass is counted.
- In the fresh-run scenario the second signal landed before the export began in the 4 runs at 0.1 and 0.3 s, and while the export container's `create` was held in the 6 runs at 0.5 s and more. In the resumed-run scenario it landed inside the held `create` only in the 0.8 s run. An interrupt in the middle of copying files out was staged only through `runs export` (6 of the 9 runs of that scenario); that is the same export function the run path calls.
- The held docker call is a staging aid. How often these windows are hit in normal use was not measured.
- For the BEFORE two-export loss, the mechanism (the second export removes the volume; the first then creates an empty volume of the same name and its failure cleanup empties the worktree) fits every observation, but the volume's creation time was not inspected.
- Not verified with real Docker: a second `finalize()` after an interrupt in the bookkeeping, the lock on Windows, a lock file deleted while held.

## Where the time went

| | M1-W6R1 | M1-W6R2 | M1-W6R3 |
| --- | ---: | ---: | ---: |
| Wall seconds | 116.5 | 103.5 | 102.3 |
| Verify gate, as pytest reports it | 86.76 s | 85.46 s | 86.65 s |
| Wall time not spent in the verify gate | 29.74 s | 18.04 s | 15.65 s |

The verify gate is most of each run. The briefs tell the worker to run only the touched test files and leave the full suite to the gate.

## Memory during the runs

The sampler took one sample about every 5 s: in the three CSV files the gap between two rows is 5 s or 6 s. Values are in GB.

| | R1 lowest | R1 highest | R2 lowest | R2 highest | R3 lowest | R3 highest |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Free | 1.09 | 2.80 | 0.33 | 1.77 | 0.99 | 2.11 |
| Inactive | 28.42 | 28.63 | 28.80 | 29.32 | 27.99 | 28.08 |
| Free + inactive | 29.55 | 31.22 | 29.41 | 30.60 | 29.01 | 30.13 |

Samples: 23, 21 and 21. One model was loaded in every row of the three files. Sampler files: `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r1-sampler.csv`, `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r2-sampler.csv` and `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r3-sampler.csv`.

## What the planning cost

Claude side. Subagents ran on Sonnet; the orchestrating session is not counted.

| Step | Agents | Subagent tokens | Wall |
| --- | ---: | ---: | --- |
| Reproduce the four findings and sweep for more | 8 | 845,377 | approximately 7 min |
| First reference build and three attack reviews | 6 | 525,063 | approximately 34 min |
| Round two: amend and end-to-end check | 2 | 221,480 | 16.0 min |
| Round three, then three briefs built and replayed | 7 | 459,291 | 8.0 min |
| Real Docker check and its checker | 2 | 230,128 | 37.3 min |
| All | 25 | 2,281,339 | |

The worker side, for comparison: 978,144 prompt tokens and 18,816 completion tokens on the local model, 322.3 s of wall time in three runs. The agents that wrote and checked this ledger are not in the table.

## What is still open

These cases are older than PR #236, and each needs its own design. They were left out of this change on purpose. No GitHub issue has been filed for them. The owner decides whether to file one and when.

- Two `resume` of the same run at the same time: the first one's work can be lost.
- `runs export` of an earlier run while a resume of it is running.
- `runs clean --force` of an earlier run while a resume of it is exporting (it deletes the live stash folder).
- `runs clean` racing `runs export`, and `runs snapshot` during an export. Not verified either way.
- A resume of a run whose export failed then blocks `runs export` of the earlier run (a refusal; nothing lost).
- An interrupt in the middle of moving a resumed run's earlier content aside or back: the content can end up split between the worktree and the stash folder. Nothing is deleted.
- A fresh run interrupted in the few statements after `export_run` returned: the complete work is on the host and the volume is also kept.
- The lock file deleted by hand while it is held, and lock behaviour on Windows. Not verified.
- Seen in the real-Docker check and not changed: `runs export` interrupted with Ctrl-C ends with a Python `KeyboardInterrupt` traceback instead of a one-line message (exit by signal). The work is safe and the command can be run again.
- The operating guide now says: one command per run at a time.

Three calls the planner made that the owner can overrule: the rescue export keeps the stash folder instead of deleting it; a failed index read after a good export is a warning with exit 0; and the two-terminal cases above stay out of this change.

## Where the evidence lives

In the repository: this ledger, the three sampler files, the three briefs in the plan, and the operating guide (`docs/operating.md`, the `runs export` entry and "A run interrupted while it was finishing"). On the owner's machine, outside the repository: the run folders under `~/.dirtywork/runs/<slug>/` (transcript, `run.json` with verdict and note), the reference commits as a git bundle, the brief generators and replay scripts, the six reproduction test files, and the real-Docker script with its raw logs and per-run results.
