# Issue #112 M1-W6R1 to M1-W6R3 (issue #211): review fixes for PR #236 (the volume goes last, one export at a time, export finishes a resume): run ledger

On 2026-12-12 an external review of PR #236 (brief M1-W6, which keeps the Docker volume when a run is interrupted while it finishes) asked for changes. It named two blocking and two smaller problems, all four were reproduced with failing tests before any fix was written, and three briefs fixed them: M1-W6R1, M1-W6R2 and M1-W6R3. The released dirtywork 0.14.1 ran each brief against this repository with Qwen3.6-35B-A3B as the worker. Each brief was done in one run, with every changed file byte-identical to the planner's reference commit (14 of 14 files). There was no resume, no feedback round and no Claude-implementer fallback; every byte of code and tests came from the worker. In a check with real Docker and real Ctrl-C signals, the work was never in neither place in 26 runs on the fixed tree, while the tree before the fix lost it in 3 of 3 runs of the two-export race. The runs commit nothing: the changes are uncommitted in the run worktrees, and the planner committed the three steps afterwards as `ebf0e5f`, `403ba30` and `89aca79`. The merge of PR #236 is on hold, and nothing was pushed while this ledger was written. A fourth fix was added the same day: `dirtywork runs export` now ends a Ctrl-C with one line and exit code 130 instead of a Python traceback. It is not part of the three steps above; its section is "Review fix 4: Ctrl-C on `runs export` (M1-W6R4)", just before "What is still open".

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

## Review fix 4: Ctrl-C on `runs export` (M1-W6R4)

Times in this section are US Central (CST), 2026-12-12.

### Why it exists and what the command does now

This fix did not come from the external review. The real-Docker check of the first three fixes (above) showed that `dirtywork runs export`, interrupted with Ctrl-C, died of SIGINT with a Python `KeyboardInterrupt` traceback. The work was safe, but the output said nothing useful. The first version of this ledger listed it as still open. The owner then asked for it to be fixed in PR #236.

Now `cmd_export` catches the `KeyboardInterrupt` that leaves `_export_locked`, prints one line on stderr and returns 130 (128 plus SIGINT; `run` already uses 128 plus N for its signals). The line depends on whether the work is already in the worktree.

Before the work is in the worktree:

```
interrupted: 'runs export' of '<slug>' did not finish. If the worktree is missing the work, run this command again; the docker volume is kept until an export has finished
```

After it is there:

```
interrupted: the work of '<slug>' is exported into <worktree>, but the last steps did not finish. If git status there looks wrong, run: git -C <worktree> read-tree HEAD. If docker volume <volume> still exists, remove it with: docker volume rm <volume>. The worktree's earlier content is kept at <folder>.
```

The volume sentence is left out with `--keep-volume`. The last sentence is added only if the stash folder exists. The notice `the worktree's earlier content is kept at <folder>; ...` is now printed after any `runs export` that finds the stash folder, not only when that same command made it.

### The first design was rejected by its own review

- First reference build (scratch clone, commit `4d1b729`): one message for every interrupt. Host suite 3,289 passed, 9 skipped, 38 deselected.
- A second agent, told to break it, made an interrupt arrive at 8 points with the project's fake Docker. The single message was untrue whenever the interrupt came after the export had finished: it said "did not finish" and "the docker volume is kept". In one of those cases the volume removal had already been issued, and running the command again was refused because the worktree already held the work. No work was lost in any case. It also showed that after an interrupt in the step that moves earlier content aside, a re-run exported and left a stash folder that no output mentioned.
- Second design (reference commit `29fef7d`): two messages, chosen by whether the work is in the worktree, and the stash notice printed whenever the folder exists. A second attack review made an interrupt arrive at 14 points (fake Docker) and compared the printed text with the state each time. In 13 of 14 the text was fully true. In the other one, an interrupt in the very last `print` of a finished export, the words "the last steps did not finish" are not quite true, because only the last output line was lost. That one is accepted and written down.
- Host suite on the reference: 3,294 passed, 9 skipped, 38 deselected (170.28 s, and 170.53 s again by the reviewer). Touched test files in the worker container: 18 passed.
- Accepted and not changed: an interrupt in the middle of moving a resumed run's earlier content aside or back still splits it (the message is printed; a re-run refuses and names both places); after the "after" message a re-run refuses because the work is already there; an interrupt in `update_run_json` after a good export leaves `run.json` saying the export did not finish; a second Ctrl-C while the message is printed is a traceback again; SIGTERM and SIGKILL are not handled.

### The change

One product file, `dirtywork/runs.py`, 34 lines changed. In all 4 files: 146 insertions and 12 deletions. Tests: one new file, `tests/test_export_interrupt_message.py` (8 tests, 110 lines), and two existing test files adapted.

### The brief

Brief M1-W6R4 is 15,215 bytes: 8 edit pairs and 1 new file, 4 files touched. Its sha256 (first 16) is `5622f3514c4fdf9f`. A script generated it from the reference diff. It was replayed from the brief text by its builder and again by a second agent with its own applier; the result was byte-identical to the reference both times. It has no tool-call marker text, no control characters and no non-ASCII; the longest line is 479 characters. It is in the plan word for word, section "Brief M1-W6R4".

### The run

Same setup as runs 1 to 3: `dirtywork==0.14.1` through `pipx run --spec`.

| Field | Value |
| --- | --- |
| Run slug | `issue-211-brief-m1-w6r4-a-1212131136-4344a228` |
| Branched from | run 3's branch plus the first docs commit, at `8f5781a` |
| Start to end (CST) | 13:11:36 to 13:13:21 |
| Status | completed |
| Turns | 15 |
| Wall seconds (`duration_s`) | 103.9 |
| Prompt tokens | 323,746 |
| Completion tokens | 4,099 |
| Completion tokens / wall second | 39.5 |
| Nudges | 0 |
| Firewall denials | 0 |
| Tool calls | `read_file` 6, `edit_file` 8, `write_file` 1, `bash` 3, `finish` 1 |
| Verify gate (worker container) | 3,274 passed, 29 skipped, 38 deselected, 85.65 s, one round |
| Files identical to the reference | 4 of 4 |
| Host full suite in the run worktree | 3,294 passed, 9 skipped, 38 deselected, 169.93 s |
| Review timer | 226.6 s |
| Verdict | accept |
| Commit made by the planner after review | `4b2bd29` |
| Tree hash, commit and reference | `373c92e2058ba0524dabdd3135d520df6eec426f` on both sides |

- No resume, no feedback round, no Claude-implementer fallback. Every byte of code and tests came from the worker.
- Sampler (`docs/superpowers/bench/2026-12-12-issue-112-m1-w6r4-sampler.csv`): 21 samples; free memory 0.46 to 2.20 GB; inactive 27.45 to 27.68 GB; one model loaded.
- Red check, on the tree before this fix (`8f5781a`): the new test file cannot report per test, because the first test's `KeyboardInterrupt` leaves `cmd_export` and stops pytest (that is the old behaviour). `tests/test_export_lock_reopens_the_run.py`: 1 failed, 1 passed (the stand-in for `_export_locked` takes four arguments; the old code passes three).

### Totals for all four worker runs

| Turns | Wall seconds | Prompt tokens | Completion tokens | Files identical to the reference |
| ---: | ---: | ---: | ---: | --- |
| 69 | 426.2 | 1,301,890 | 22,915 | 18 of 18 |

### Real Docker check of the new messages

The final tree, real `dirtywork` child processes, real Docker, a real SIGINT to the process group, a scripted model server, a throwaway home folder and a throwaway repository. One agent staged 25 counted runs: 21 interrupted `runs export` runs (T1 to T4) and 4 baselines (T5, T6). A second agent then re-ran one run of each scenario with its own copy of the script (8 runs: T1 once, T2 twice, T3, T4a, T4b, T5, T6) and read every log and result file.

| Scenario | Runs | What happened |
| --- | ---: | --- |
| T1. `runs export` of an interrupted first run, Ctrl-C at the export container's create, at the archive step, and in the middle of the archive (three each; in the mid-archive runs 8 files of the copy were already on disk at the signal) | 9 | Exit code 130 (a normal exit, not death by signal) in 9 of 9. Stderr was exactly the "before" line and nothing else; stdout empty; no traceback. Afterwards the worktree held only `.git`, the volume was kept, no export container was left. Running the command again: exit 0, all the work in the worktree, volume removed, 9 of 9 |
| T2. Ctrl-C after the copy, while the volume removal was held (and one more late point; three each) | 6 | Exit code 130 in 6 of 6, the "after" line naming the worktree and the volume, no traceback. The work was in the worktree, `run.json` said `export_status: ok`, the volume still existed. `git status` was already right; the printed `git ... read-tree HEAD` ran with exit 0 and changed nothing; the printed `docker volume rm` removed the volume. One more `runs export` was refused with exit 2 ("worktree ... is not empty"), as documented |
| T3. Ctrl-C inside the export after the files were written but before it returned (the removal of the export container held) | 2 | Exit code 130, the "before" line, which is the right one: the export's own cleanup had wiped the worktree back to `.git` and kept the volume. Running it again: exit 0, 2 of 2 |
| T4a. Resumed run whose export never finished; `runs export` of it interrupted early | 2 | Exit code 130, the "before" line; the earlier content was back in the worktree, no stash folder, volume kept. Running it again: exit 0, the stash notice first on stdout, the earlier content in the stash folder and the resume's work in the worktree |
| T4b. The same, interrupted late (volume removal held) | 2 | Exit code 130, the "after" line including the clause that names the stash folder; the folder existed and held the earlier content; the worktree held the resume's work |
| T5. Baseline, nothing interrupted: plain `dirtywork runs clean <slug>` (no `--force`) on an interrupted first run with a kept volume | 2 | Exit code 1. It printed `removed-volume: ...`, then `skip-worktree: ... has uncommitted changes (pass --force to remove anyway)` and `kept-run-dir: ...`. The volume, the only complete copy of the work, was removed. The run folder had no `diff.patch`; its `live_changes.json` held a patch for 1 of the 301 files the run had written |
| T6. Baseline: `dirtywork resume <slug>` of an interrupted first run with a kept volume | 2 | Accepted with no message, exit 0. The worker's `ls -la` showed only the `.git` file. The resume's result held only its own new file; its `diff.patch` showed the repository's `README.md` as deleted. The interrupted run's volume still existed afterwards and still held its work |

The checker's result: every behaviour above held in its own 8 runs (6 of them interrupted exports) and in the logs. The word `Traceback` appears 0 times in any log, result file or run output. Every clause of every printed `interrupted:` line was true in the state recorded right after it, and none of the advice lost work. The checker first marked the staging report "not ok" for three reporting gaps (raw logs for only 3 of 9 T1 runs, one unsupported field for two T2 runs, and a wrong file count); all three are corrected above and in the cautions below.

The checker also noted two things that were not changed. The "after" line names the stash folder but, unlike the notice on a successful export, does not say that `resume` and `runs snapshot` refuse while the folder exists. And in T6 the worker's prompt said the worktree already contained the earlier run's work, while the worktree held only the `.git` file.

Cautions:

- The "held" docker call is a stand-in on `PATH` that blocks one docker call. dirtywork killed it on Ctrl-C, so a `docker volume rm` that completes at the same moment as the interrupt was not staged. In all T2 and T4b runs the volume was still there at exit.
- The first T1 pass at the mid-archive point let too few bytes through, and no file was on disk at the signal, so those three runs were really three more archive-step runs (same outcome: exit 130, the "before" line). That point was re-run with a larger limit, and those runs are the ones counted. Counting the first pass, 24 interrupted exports were staged; all 24 exited with code 130 and one line.
- Raw logs were kept for 3 of the 9 counted T1 runs (a later invocation overwrote the log file). The other 6 are kept as structured results only.
- In T2 and T4b `git status` was already right when the interrupt came, so the `read-tree` advice was run but never needed. The short stretch between the export returning and the index read and `run.json` update (no docker call to hold) was not staged with real Docker; it is covered by the fake-Docker tests only.
- T5 and T6 show older behaviour and are not part of this change. They are listed because the "volume kept" line of this PR is where a user meets them.
- An interrupt in the middle of moving a resumed run's earlier content aside or back was not staged with real Docker (the loop is too short to hit with a real signal).

### Planner-side cost of this step

Subagents ran on Sonnet; tokens as reported by the workflow tool.

| Step | Agents | Tokens | Wall |
| --- | ---: | ---: | ---: |
| First reference build and its attack review (shared a workflow with the first issue drafts and their check) | 4 | 389,422 | 11.1 min |
| Second design: amend, attack again, build the brief, verify the brief | 4 | 289,920 | 12.2 min |
| Real-Docker staging of the still-open cases, with a checker | 3 | 363,812 | 21.0 min |
| Second revision of the issue drafts, with a fact-check | 2 | 181,485 | 3.4 min |
| Real-Docker check of the new messages, with a checker | 2 | 314,487 | 14.8 min |
| All | 15 | 1,539,126 | |

## What is still open

These cases are older than PR #236, and each needs its own design. They were left out of this change on purpose. No GitHub issue has been filed for them. The owner decides whether to file one and when. Drafts of five issues exist on the owner's machine.

Most of the cases below were staged with real Docker after the first three fixes, on the product code of commit `8f5781a`, the tree before fix 4. The model was a scripted stand-in that writes a marker file as "the work". Every run used a throwaway home folder and a throwaway repository. In most scenarios a stand-in `docker` on `PATH` held one docker call open (up to 120 s) to stretch a window that lasts milliseconds to seconds in real use; where no hold was used, the list says so. How often these windows are hit in normal use was not measured. Each case below says how many runs were staged and whether the checker's own re-run agreed.

Cases staged with real Docker:

- **Two `resume` of the same finished run at the same time.** 3 runs staged, and the checker's re-run agreed. No hold was used: the second command started while the first worker was in a normal 47 second step. Nothing is refused and both exit 0. After the second one finished, the worktree holds the earlier run's file and the second resume's file; the first resume's file is gone from the worktree, there is no stash folder, and all volumes are removed. The earlier run's `run.json` names only one of the two in `resumed_by`. A copy survives: the first resume's run folder still has `diff.patch` (its change as a patch), `live_changes.json` and the transcript, so its work can be re-applied from `diff.patch`. Not checked: whether `diff.patch` is complete for large or binary work.
- **`runs export` of a run while a resume of it works, where the run's export never finished.** 3 runs staged, and the checker's re-run agreed. No hold was used. `resume` of such a run is accepted with no message. `runs export` then exits 0 and the run's files are in the worktree. When the resume finishes, the worktree holds only `.git` and the resume's file: the earlier run's files are gone from the worktree, there is no stash folder and no volume. A copy survives: the earlier run's folder has `diff.patch` with its change (written by the export) and the transcript. The resume's own result shows the repository's files as deleted (its `diff.patch` has `README.md` going to `/dev/null`), because it started from a worktree that held only `.git`.
- **`runs clean --force` of an earlier run while a resume of it is inside its export, and that export is then interrupted.** 3 runs staged, and the checker's 2 re-runs agreed. A docker call was held. `clean` prints `kept-worktree ... shared with the later resume run`, then `removed-stash` of the resume's stash folder, then `removed-rundir`. The resume then exits 1 with the "docker volume ... kept: the export did not finish" line. The worktree holds only `.git`, and the earlier content is in no folder. A copy survives: the resume's kept volume holds the earlier content (a resume copies the worktree into its volume at the start) plus the resume's work, and the checker's `runs export` of the resume brought both back. No lasting loss was seen, and if the resume's export succeeds nothing is lost at all. No traceback appeared with real Docker; the fake-Docker test had shown a `FileNotFoundError`, and why real Docker did not was not traced.
- **`runs clean` of a run while its `runs export` is in the middle of the copy.** 3 runs staged, and the checker's re-run agreed; the copy was held open. `clean`, with and without `--force`, exits 1 and removes nothing (`skip-volume`, `kept-worktree`, `kept-run-dir`), and the export finishes normally. The reason for `skip-volume` is inferred (Docker does not remove a volume a container uses); it was not read from a Docker message.
- **`runs clean` of a run while its `runs export` is held before the export container exists.** 4 runs staged, and the checker's 2 re-runs agreed.
  - Without `--force`: `clean` prints `removed-volume`, then `skip-worktree ... has uncommitted changes (pass --force to remove anyway)`, and exits 1. The export then goes on, exits 0 and prints `exported '<slug>' into <worktree>` with a diff stat showing `README.md` deleted, plus `warning: the work is exported, but docker volume ... could not be removed`. What happened: `docker create` made a new, empty volume under the same name, and the export copied that. `run.json` says `export_status: ok`. A copy survives: the run folder is kept in this case and its `live_changes.json` still holds the change. That is not a documented recovery path.
  - With `--force`: `clean` removes the volume, the worktree, the branch and the run folder (exit 0). The export then prints a Python traceback (`FileNotFoundError`, from the cleanup in `export_run`) and does not exit: the process was still alive 67 s later and had to be killed. A sample of the live process showed it waiting at interpreter shutdown for a thread that never ends. Seen in 2 runs staged and 1 re-run by the checker.
  - The checker's baseline: plain `runs clean` of such a run with no export running also removes the volume. So the volume removal is `runs clean`'s normal behaviour; the overlap adds the false success and the hang.
- **`runs snapshot` of a run while its `runs export` is in the middle of the copy.** 2 runs staged, and the checker's 2 re-runs agreed; the copy was held open. `snapshot` exits 0 and commits what is on disk at that moment: 40 of 302 files, one of them empty (0 bytes). The export then finishes and all 302 files are on disk. The branch keeps the partial commit, and `git status` shows one modified and 262 untracked files. Nothing is lost; the commit is incomplete and no error says so.
- **Plain `runs clean` removes the kept volume of a run whose work was never exported.** This is new in this list. Seen in 2 baseline runs of the real-Docker check of fix 4 (T5), on an interrupted first run with a kept volume and no `--force`: exit 1, `removed-volume` printed, then `skip-worktree ... has uncommitted changes` and `kept-run-dir`. The volume, the only complete copy of the work, was removed. The run folder had no `diff.patch`; its `live_changes.json` held a patch for 1 of the 301 files the run had written. Read from the code: `_clean_one` removes the container and the volume of any run that is not running, with no look at `export_status`; the "uncommitted changes" refusal guards only the worktree. `runs clean --all` calls the same function; that was read from the code and not run with Docker.
- **`resume` accepts a run whose export never finished, and the worker starts from an empty worktree.** This is new in this list. Seen in 2 baseline runs (T6) and in 3 staged runs with the checker's re-run (O6, no hold). `resume` is accepted with no message, exit 0. The worker sees only the `.git` file. The resume's result holds only its own new file, and its `diff.patch` shows the repository's `README.md` as deleted. The interrupted run's volume still exists and holds its work (checked by listing it), and it has no `diff.patch`, so that volume is its only copy. `runs export` of the earlier run then exits 2 with `error: worktree <path> is not empty (it holds more than the .git file); the export refuses to overwrite work already on disk`. That is a refusal; the work is not lost. Read from the code: `check_resumable` looks at the earlier run's process, its worktree and its stash folder, and not at `export_status`, the volume or `resumed_by`.
- **`runs export` killed outright in the middle of the copy.** This is new in this list. 3 runs staged (SIGTERM, SIGKILL with a hold, SIGKILL with no hold), and 3 re-runs by the checker agreed. The process exits by signal with no output at all. The worktree is left with part of the files (40, 40, and 12 or 8 of 302). A stopped container `dw-<slug>-export` is left behind. The volume is kept, so the work survives there. A second `runs export` exits 2 with the "is not empty" error. After the worktree is emptied by hand (everything except `.git`), a third `runs export` exits 0, copies all 302 files and prints `removed leftover export container ... from an interrupted export`. Not tested: a closed terminal (SIGHUP to the process group). The signal went to the dirtywork process only.

Cases not staged and not verified with real Docker:

- An interrupt in the middle of moving a resumed run's earlier content aside or back: the content can end up split between the worktree and the stash folder. Nothing is deleted.
- A fresh run interrupted in the few statements after `export_run` returns: the complete work is on the host and the volume is also kept. Not staged with real Docker; covered by the fake-Docker tests only.
- A second `finalize()` after an interrupt in the bookkeeping.
- The lock file deleted by hand while it is held, and lock behaviour on Windows.

The operating guide now says: one command per run at a time.

Three calls the planner made that the owner can overrule: the rescue export keeps the stash folder instead of deleting it; a failed index read after a good export is a warning with exit 0; and the two-terminal cases above stay out of this change.

## Where the evidence lives

In the repository: this ledger, the four sampler files, the four briefs in the plan (`docs/superpowers/plans/2026-12-04-issue-112-mcp-server.md`, sections "Brief M1-W6R1" to "Brief M1-W6R4"), and the operating guide (`docs/operating.md`, the `runs export` entry and "A run interrupted while it was finishing"). On the owner's machine, outside the repository: the run folders under `~/.dirtywork/runs/<slug>/` (transcript, `run.json` with verdict and note), the reference commits as a git bundle, the brief generators and replay scripts, the six reproduction test files, the real-Docker script of the first check with its raw logs and per-run results, the scripts, logs and results of the two later real-Docker checks (the still-open cases, and the new Ctrl-C messages), and the drafts of five issues for the cases under "What is still open".
