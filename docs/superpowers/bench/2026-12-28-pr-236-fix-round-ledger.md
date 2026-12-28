# PR #236 fix round, 2026-12-28 (issue #211): `runs export` never loses or replaces the only copy of a run's work: run ledger

A review of PR #236 on 2026-12-28 found two blocking problems and four smaller ones in what happens when a run or an export is interrupted. Six briefs fixed them. The released dirtywork 0.14.1 ran each brief against this repository with Qwen3.6-35B-A3B as the worker. Every file the worker changed is byte-identical to the planner's tested reference (28 of 28 file results). Two of the six needed one resume with feedback: W3 stopped after 6.6 seconds without changing anything, and W6 copied one line wrongly and then worked around it. No code was written by a Claude implementer.

Spec: `docs/superpowers/specs/2026-12-28-pr-236-fix-round-design.md`. Briefs: `docs/superpowers/plans/2026-12-28-pr-236-fix-round.md`. The words used here (brief, edit pair, reference, gate, stash folder and so on) are explained in `docs/superpowers/bench/2026-12-12-issue-112-m1-w6r-ledger.md`. Times are US Central (CST).

## What was wrong

| | Problem | What could happen |
| --- | --- | --- |
| Blocker 1 | `runs export` of an older interrupted resume did not look for later runs in the same worktree | A later run's finished work was moved out of the worktree into a stash folder, and the notice said the folder could be deleted |
| Blocker 2 | `runs export` gave its advice about the worktree before it asked Docker whether the volume exists | With the volume gone it could still advise leaving only the `.git` file in the worktree, which was then the only full copy |
| 1 | The volume was marked as needed only from the start of the export until the copy was done | A Ctrl-C just before, or an error just after, could still remove it |
| 2 | `resume`, `runs snapshot` and `--branch-from` said a stash may be deleted | It can be the only full copy of a run's work |
| 3 | A file error while content was moved aside | A Python traceback, and the content split over two folders |
| 4 | Some tests used a fake Docker that never let a volume be removed | They could not notice a volume that is removed too early |

## The design took three versions

All of this was done on scratch clones, with a fake Docker, before any worker run.

| Version | Suite on the reference | What the attack reviews found |
| --- | --- | --- |
| 1 | 3,369 passed | One way to lose work: the design compared when runs started, not when their work came into the worktree, so a run that started earlier but was exported later was not seen. 6 texts that had to change, some because they still said a stash could be deleted. 13 mutants (small deliberate bugs) that no test caught |
| 2 | 3,394 passed | No lost work in 10,450 random sequences of commands (185,263 operations). 9 smaller problems in the texts, 9 mutants not caught |
| 3 | 3,400 passed | No lost work in 1,279 more random sequences (22,864 operations) and in 12,520 cases with one or two interrupts or a failing rename. Three smaller problems, all fixed: no recovery line with `--keep-volume`, no advice for content that is split over two folders, and a missing test. 167 of 171 mutants caught; two of the other four cannot lose work, one got a test, and one is accepted |

Final reference: 3,406 passed, 10 skipped, 38 deselected on the host. Main at `4820e51` merged into version 3 without a conflict: 3,436 passed, 9 skipped.

## The briefs

Each brief comes from the diff between two tested trees. A script that shares no code with the generator replays it, and the result must equal the reference byte for byte. Each of the six steps passed the full suite on the host by itself: 3,340, 3,354, 3,358, 3,363, 3,370 and 3,406 passed.

| Brief | Edit pairs | Files | Bytes | sha256 (first 16) |
| --- | ---: | ---: | ---: | --- |
| W1 | 23 | 9 | 21,285 | `25211effd1d026af` |
| W2 | 7 | 3 | 12,812 | `3f2669daa506c074` |
| W3 | 13 | 6 | 10,371 | `ed4b6cac545d9b66` |
| W4 | 9 | 3 | 10,986 | `2af0e2e450129a4a` |
| W5 | 22 | 6 | 29,396 | `f49983ffd62c6c31` |
| W6 | 1 | 1 | 15,173 | `70dcba878f013fa9` |

## The runs

`dirtywork==0.14.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 8 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 8`. These are the first recorded runs with the parallel gate: about 24 seconds, where the serial gate took about 85.

| Run | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Gate | Identical to the reference | Verdict |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| W1 | completed | 25 | 49.0 | 334,737 | 5,265 | 107.4 | 0 | 3321 passed, 29 skipped | 9 of 9 | accept |
| W2 | completed | 24 | 44.3 | 407,442 | 4,585 | 103.5 | 1 | 3335 passed, 29 skipped | 3 of 3 | accept |
| W3, first attempt | model_error | 4 | 6.6 | 72,561 | 921 | 139.5 | 0 | not reached | nothing changed | resumed |
| W3, resumed | completed | 19 | 46.7 | 549,908 | 3,520 | 75.4 | 0 | 3339 passed, 29 skipped | 6 of 6 | accept |
| W4 | completed | 22 | 41.3 | 221,789 | 3,765 | 91.2 | 0 | 3344 passed, 29 skipped | 3 of 3 | accept |
| W5 | completed | 53 | 65.8 | 1,821,468 | 9,614 | 146.1 | 2 | 3351 passed, 29 skipped | 6 of 6 | accept |
| W6, first attempt | completed | 17 | 106.1 | 329,363 | 11,217 | 105.7 | 0 | 3387 passed, 29 skipped | 0 of 1 | resumed |
| W6, resumed | completed | 5 | 31.3 | 70,447 | 603 | 19.3 | 0 | 3387 passed, 29 skipped | 1 of 1 | accept |

Together: 169 turns, 391.1 seconds, 3,807,715 prompt and 39,490 completion tokens.

| Run | Slug | Start to end | Commit |
| --- | --- | --- | --- |
| W1 | `pr-236-fix-round-brief-1228115527-58fb5a23` | 11:55:26 to 11:56:17 | `e73186c` |
| W2 | `pr-236-fix-round-brief-1228115703-d6e32332` | 11:57:03 to 11:57:49 | `e18664a` |
| W3, first attempt | `pr-236-fix-round-brief-1228115756-c2eddd1f` | 11:57:56 to 11:58:03 |  |
| W3 | `pr-236-fix-round-brief-1228115909-e29440bc` | 11:59:08 to 11:59:56 | `058b44a` |
| W4 | `pr-236-fix-round-brief-1228120007-ef3e3a2c` | 12:00:06 to 12:00:49 | `c1c8eaf` |
| W5 | `pr-236-fix-round-brief-1228120059-1f1a3844` | 12:00:59 to 12:02:06 | `0a4b98b` |
| W6, first attempt | `pr-236-fix-round-brief-1228120212-83273522` | 12:02:12 to 12:03:59 |  |
| W6 | `pr-236-fix-round-brief-1228120421-f4f496b8` | 12:04:21 to 12:04:53 | `aab26e8` |

- **Why W3 stopped.** The worker called `edit_file` with the arguments `old` and `new` instead of `old_string` and `new_string`, three times in a row, and dirtywork ends a run after three such failures (`aborted after 3 consecutive bad_args failures`). The brief spoke of "old/new text" and did not name the arguments. The feedback named them, and the resumed run made all 13 edits without an error. Briefs W4 to W6 name the three arguments, and none of them had such an error.
- **Why W6 was resumed.** Its brief is one block of 255 lines. The worker wrote `wt` where the brief has an empty string, in one line. The test failed, the worker did not compare its file with the brief, and it gave a test helper an extra parameter instead. The second gate round passed, so only the comparison with the reference showed the difference. The feedback gave the two edits, and the resumed run made them in 31 seconds.
- The review timer shows a script that compares every file with the reference, not a reading time. The code was read before the runs, in the reference.
- Memory during the runs: free memory 19.66 to 32.73 GB, inactive 31.99 to 34.76 GB, 81 samples, one model loaded. Sampler files: `docs/superpowers/bench/2026-12-28-pr-236-fix-*-sampler.csv`.

## Real Docker check

After the six runs, two agents checked the finished tree with real `dirtywork` child processes, real Docker, a real Ctrl-C (SIGINT to the process group), a scripted model server, and a throwaway home folder and repository per case. A small stand-in for `docker` held one chosen call, so the interrupt landed where it was wanted. Together they made 72 runs on the finished tree; 68 went as expected, and the other 4 are one older gap, described below. No run lost work. The same scripts on the tree before the fix (`622c30b`) showed both blockers.

| Scenario | Runs | What happened |
| --- | ---: | --- |
| Blocker 1: an older interrupted resume is exported after a later run finished in the same worktree | 8 of 8 | Exit 2, the later run is named, its files and the volume are untouched. After following the printed advice word for word, the older run's work was exported and the later run's copy was in the place it was moved to. Before the fix (6 runs): the export went ahead and moved the later run's work into the stash folder, with a notice to delete that folder |
| An earlier run exported after a resume of it had started | 2 of 2 | Exit 2, the earlier run is named, nothing of it is moved |
| Blocker 2: the volume is gone, with and without a stash folder | 13 of 13 | Exit 2, says that the volume does not exist and what to keep, no advice to empty anything. Before the fix, with a stash folder and content in the worktree, it said to leave only the `.git` file |
| Docker cannot be reached | 4 of 4 | "cannot query docker", exit 2, nothing moved; the same command worked once Docker was back. Before the fix it said that the volume does not exist |
| Ctrl-C at the final sweep, the export container's create, the archive (before and in the middle), its removal, and the index read | 22 of 22 | One true line, no traceback, volume kept; `runs export` or the printed commands finished the job. Before the fix, an interrupt at the index read removed the volume without a word |
| A stash blocks `resume`, `runs snapshot` and `--branch-from` | 7 of 7 | All refuse and change nothing; following the text made the next command work |
| Normal use: run, resume, `--keep-volume`, `runs export` | 12 of 12 | Volumes removed or kept as asked; `exported_at` only after `runs export` |
| Ctrl-C while the volume itself is being removed, after a finished export | 0 of 4 | **Not fixed, and the same before this change.** The work is in the worktree, but the command ends in a traceback, `run.json` keeps the status `running`, and nothing says that the volume is still there |

Not staged with real Docker: an interrupt while the stash folder is being removed or `run.json` is being written (no Docker call to hold; the fake-Docker sweeps cover both), and two stash folders beside one worktree. Some stash states were made with a hard kill or by hand, because Ctrl-C now puts the content back.

## What the planning cost

Subagents only; the main session is not in these numbers. Tokens as reported by the workflow tool.

| Step | Agents | Tokens | Minutes |
| --- | ---: | ---: | ---: |
| Version 1: build, then four attack reviews | 5 | 900,321 | 32.5 |
| Version 2: revise, then three attack reviews | 4 | 812,261 | 26.5 |
| Version 3: revise, then two verifiers | 3 | 583,593 | 40.6 |
| Real Docker check | 2 | 331,088 | 6.0 |
| All | 14 | 2,627,263 | |

## What is still open

These were known before or were found on the way. None is new in this change, and they go to a follow-up issue.

- `runs export` into an empty worktree while a later run is still working there, and two resumes of one run at the same moment (part of issue #241).
- A hard kill in the middle of the copy leaves a part of the files in the worktree (issue #239).
- `runs clean` without `--force` can remove a stash folder beside a worktree that it removes. The notice after an export now says so.
- A Ctrl-C while the volume is being removed, after a finished export, ends in a traceback and leaves `run.json` at `running` (see the real Docker check).
- `run --branch-from` with a stash in the way says "before snapshotting again", the words of `runs snapshot`.
- `runs export` of a crashed run records the run as `completed`.
- A Ctrl-C between the end of an export and the last steps leaves `run.json` without `export_status: ok`.
- On Python 3.14 a run folder that cannot be entered is skipped without a word.
