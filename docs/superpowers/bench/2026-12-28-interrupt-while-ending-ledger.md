# A Ctrl-C while a run is ending, and `runs end`, 2026-12-28: run ledger

A run's end is now recorded before its container and volume are removed, and `dirtywork runs end` closes a run whose process is gone. 22 briefs, run by the released dirtywork 0.14.1 with Qwen3.6-35B-A3B as the worker. Every changed file is byte-identical to the planner's tested reference. 2 of the 22 briefs needed a resume with feedback. The reference itself was written by the planner's Claude subagents; the code on the branch is what the local worker wrote.

Design: `docs/superpowers/specs/2026-12-28-interrupt-while-ending-design.md`. Briefs: `docs/superpowers/plans/2026-12-28-interrupt-while-ending.md`. The words used here (brief, edit pair, reference, gate) are explained in `docs/superpowers/bench/2026-12-13-issue-237-238-ledger.md`. Times are US Central (CST).

## The reviews of the reference

| Round | What it did | What came of it |
| --- | --- | --- |
| 1, on the first version | The real command with real signals and a stand-in for Docker: about 1,170 cases for the Ctrl-C part, 43 kinds of made-up runs for `runs end` | A Ctrl-C did not end the second export of a failed run; `runs end` during a `runs export` gave advice that could move files away; both fixed |
| 2, on the fixed version | About 12,400 runs with a signal at nearly every executed line after the export, 1,000 live runs that ended while `runs end` looked at them | No work lost. The record was complete in all but 11 runs, all stopped in the first few lines after a run had failed; the contract names that window. No live record was changed |
| 3, moved onto the finished issue #237 and issue #238 branch | The places where both changes meet, the export lock, broken versions against the tests | Texts for a run whose worker never started, and tests; fixed |

## The briefs

A script that shares no code with the generator replays each brief, and the result must equal the reference byte for byte. Each of the 22 steps passed the full suite on the host.

| Brief | What | Edit pairs | Bytes | sha256 (first 16) |
| --- | --- | ---: | ---: | --- |
| C01 | feat(signals): a Ctrl-C can be counted while a run's end is recorded | 9 | 13,871 | `ed6c501cbefe2edd` |
| C02 | refactor(review): the rule for a run's final status moves to review.py | 14 | 14,974 | `fc36832dca36ca6d` |
| C03 | test(run): a fake Docker for the tests of how a run ends | 2 | 6,822 | `a943126501c9e93a` |
| C04 | fix(run): a run's end is recorded before its container and volume are removed | 13 | 16,991 | `608d3bc5abbe477c` |
| C05 | test(run): the order in which a run ends | 5 | 6,656 | `b0521ef103e61db9` |
| C06 | fix(docker): a volume that may be left after a run is named, also after a Ctrl-C | 10 | 9,241 | `e3d66fde463d4259` |
| C07 | test(docker): the line about a volume that may be left | 8 | 10,097 | `1c6efbfbfdb1c6df` |
| C08 | fix(run): a Ctrl-C while a run is ending keeps its result; a second one gives 130 | 10 | 13,534 | `d90dacfdccc34be0` |
| C09 | test(run): more cases of a Ctrl-C while a run is ending | 2 | 8,400 | `b8430eb71ed7ce42` |
| C10 | fix(run): a Ctrl-C ends the export of a failed run, a second export too | 4 | 8,340 | `32f4219848f18351` |
| C11 | fix(docker): a second Ctrl-C just before the line about the volume does not lose it | 2 | 3,914 | `9dba429642b8359f` |
| C12 | fix(run): two Ctrl-C at the very end of a command give 130, not a traceback | 3 | 4,949 | `e42f05c602fa0b62` |
| C13 | test(run): what other commands may do while a finished run cleans up | 2 | 8,159 | `94d66f443d4dfa34` |
| C14 | fix(review): one rule says what a dead run's recorded end means | 10 | 10,647 | `c46b2993faea5d62` |
| C15 | fix(runs): every command judges a process id alike | 10 | 8,495 | `8f107b18bc0d4fd3` |
| C16 | feat(review): a run whose process is gone can be closed | 2 | 7,424 | `1d099548985aa8ae` |
| C17 | fix(rundir): the export lock waits a moment, and can be asked about | 6 | 5,551 | `bab46233475e3d07` |
| C18 | fix(runs): the note on a first run that never started names the whole command | 5 | 5,527 | `9f3b963670940d53` |
| C19 | feat(runs): runs end closes a run whose process is gone | 9 | 14,093 | `720aa67ca0d64103` |
| C20 | test(runs): more cases of runs end | 2 | 8,898 | `0811ecbcb8a07473` |
| C21 | fix(runs): runs end never ends in a traceback; the contract describes it | 13 | 17,046 | `d118f7068addf4b6` |
| C22 | fix(export): a kill timer no longer keeps a finished command waiting | 3 | 4,828 | `123ff6a613f70b5a` |

## The runs

`dirtywork==0.14.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 8 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 8`.

| Run | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Gate | Compared with the reference |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| C01 | completed | 18 | 41.3 | 306,427 | 3,896 | 94.3 | 0 | passed, round 1 | identical, accept |
| C02 | completed | 31 | 54.8 | 550,047 | 4,597 | 83.9 | 1 | passed, round 1 | identical, accept |
| C03 | completed | 24 | 41.3 | 456,062 | 2,739 | 66.3 | 1 | passed, round 1 | identical, accept |
| C04, first attempt | completed | 33 | 52.5 | 540,837 | 5,459 | 104.0 | 0 | passed, round 1 | a file differed, resumed |
| C04, resumed | completed | 9 | 40.5 | 139,365 | 789 | 19.5 | 0 | passed, round 1 | identical, accept |
| C05 | completed | 8 | 34.5 | 50,030 | 1,757 | 50.9 | 0 | passed, round 1 | identical, accept |
| C06 | completed | 20 | 45.0 | 360,343 | 3,116 | 69.2 | 0 | passed, round 1 | identical, accept |
| C07 | completed | 12 | 37.8 | 118,289 | 2,898 | 76.7 | 0 | passed, round 1 | identical, accept |
| C08 | completed | 25 | 43.8 | 282,803 | 4,179 | 95.4 | 0 | passed, round 1 | identical, accept |
| C09 | completed | 5 | 33.2 | 40,456 | 2,133 | 64.2 | 0 | passed, round 1 | identical, accept |
| C10 | completed | 16 | 38.7 | 138,844 | 2,863 | 74.0 | 0 | passed, round 1 | identical, accept |
| C11, first attempt | completed | 6 | 32.0 | 29,590 | 1,056 | 33.0 | 0 | passed, round 1 | a file differed, resumed |
| C11, resumed | completed | 5 | 31.2 | 30,555 | 695 | 22.3 | 0 | passed, round 1 | identical, accept |
| C12 | completed | 8 | 32.7 | 42,341 | 1,339 | 40.9 | 0 | passed, round 1 | identical, accept |
| C13 | completed | 9 | 33.7 | 71,329 | 2,086 | 61.9 | 0 | passed, round 1 | identical, accept |
| C14 | completed | 22 | 42.3 | 465,784 | 3,190 | 75.4 | 1 | passed, round 1 | identical, accept |
| C15 | completed | 22 | 39.3 | 185,998 | 2,683 | 68.3 | 0 | passed, round 1 | identical, accept |
| C16 | completed | 8 | 33.6 | 87,994 | 2,124 | 63.2 | 0 | passed, round 1 | identical, accept |
| C17 | completed | 9 | 34.6 | 111,709 | 1,555 | 44.9 | 0 | passed, round 1 | identical, accept |
| C18 | completed | 10 | 59.2 | 119,375 | 1,918 | 32.4 | 0 | passed, round 2 | identical, accept |
| C19 | completed | 25 | 44.4 | 308,011 | 4,496 | 101.3 | 0 | passed, round 1 | identical, accept |
| C20 | completed | 5 | 35.7 | 41,244 | 2,510 | 70.3 | 0 | passed, round 1 | identical, accept |
| C21 | completed | 25 | 51.3 | 499,059 | 5,355 | 104.4 | 0 | passed, round 1 | identical, accept |
| C22 | completed | 7 | 56.2 | 41,475 | 1,553 | 27.6 | 0 | passed, round 2 | identical, accept |

Together: 362 turns, 989.6 seconds, 5,017,967 prompt and 64,986 completion tokens.

| Run | Slug | Start to end | Commit |
| --- | --- | --- | --- |
| C01 | `a-ctrl-c-while-a-run-1228212507-7035b12c` | 21:25:07 to 21:25:50 | `a22a061` |
| C02 | `a-ctrl-c-while-a-run-1228212556-af278659` | 21:25:55 to 21:26:51 | `94da7e2` |
| C03 | `a-ctrl-c-while-a-run-1228212657-9cae7067` | 21:26:57 to 21:27:40 | `c1c0ff3` |
| C04, first attempt | `a-ctrl-c-while-a-run-1228212746-4852a794` | 21:27:45 to 21:28:39 |  |
| C04, resumed | `a-ctrl-c-while-a-run-1228212840-cb068860` | 21:28:40 to 21:29:22 | `64b7a54` |
| C05 | `a-ctrl-c-while-a-run-1228212928-d3521d7e` | 21:29:27 to 21:30:03 | `32ed253` |
| C06 | `a-ctrl-c-while-a-run-1228213010-13e016a2` | 21:30:09 to 21:30:56 | `244aa6a` |
| C07 | `a-ctrl-c-while-a-run-1228213101-1171fd44` | 21:31:01 to 21:31:40 | `a811e1c` |
| C08 | `a-ctrl-c-while-a-run-1228213147-66e6d17c` | 21:31:46 to 21:32:31 | `a325910` |
| C09 | `a-ctrl-c-while-a-run-1228213237-2d2adcbb` | 21:32:37 to 21:33:11 | `338c44a` |
| C10 | `a-ctrl-c-while-a-run-1228213317-b4c20986` | 21:33:17 to 21:33:57 | `39c3b67` |
| C11, first attempt | `a-ctrl-c-while-a-run-1228213403-54be1556` | 21:34:03 to 21:34:36 |  |
| C11, resumed | `a-ctrl-c-while-a-run-1228213437-b55f0ba6` | 21:34:37 to 21:35:09 | `26824b9` |
| C12 | `a-ctrl-c-while-a-run-1228213515-ec3c3759` | 21:35:15 to 21:35:49 | `e74a53d` |
| C13 | `a-ctrl-c-while-a-run-1228213555-8e531c3a` | 21:35:55 to 21:36:30 | `2c083a5` |
| C14 | `a-ctrl-c-while-a-run-1228213636-7f668714` | 21:36:35 to 21:37:19 | `38c1775` |
| C15 | `a-ctrl-c-while-a-run-1228213725-e606fe45` | 21:37:25 to 21:38:05 | `66ca810` |
| C16 | `a-ctrl-c-while-a-run-1228213811-c84a995b` | 21:38:11 to 21:38:46 | `d8da383` |
| C17 | `a-ctrl-c-while-a-run-1228213852-ae6be8fd` | 21:38:52 to 21:39:28 | `d387f99` |
| C18 | `a-ctrl-c-while-a-run-1228213934-42757bdb` | 21:39:33 to 21:40:34 | `96a8a2c` |
| C19 | `a-ctrl-c-while-a-run-1228214040-c9917118` | 21:40:40 to 21:41:25 | `1edac0a` |
| C20 | `a-ctrl-c-while-a-run-1228214131-1d26704f` | 21:41:31 to 21:42:08 | `e06bfb3` |
| C21 | `a-ctrl-c-while-a-run-1228214214-53bda0be` | 21:42:14 to 21:43:06 | `300cff5` |
| C22 | `a-ctrl-c-while-a-run-1228214312-15d9ca96` | 21:43:12 to 21:44:10 | `c0d3476` |

- **The two resumed runs.** In C04 one line that should go had stayed (a second write of `run.json` for a failed run); the full suite passed all the same. In C11 one long line in a test was not wrapped. The feedback was made from the difference (one edit each), and the resumed runs made exactly that edit.
- **Two gates that passed in the second round.** In C18 and C22 the first round of the gate failed in three tests of `tests/test_soak_tools.py`, which these briefs do not touch. Those tests import a helper that another test of the same file puts on the import path, so with `-n 8` they fail when they land on a worker process that has not run that one. The second round passed and the files were identical to the reference. A run in one process, as in CI, is not affected.
- The review timer shows a script that compares every file with the reference, not a reading time.
- Memory during the runs: free memory 0.12 to 6.5 GB, inactive 9.62 to 12.0 GB, 208 samples, one model loaded.

## The finished branch

Same code and tests as the reference. On the host: 3,808 Python tests passed, 9 skipped, 38 deselected, and 118 of 118 page tests, on top of the finished issue #237 and issue #238 branch.

## Real Docker

84 runs on 2026-12-28 with the reference, which is the code that was then built, all with throwaway names that were removed afterwards. File contents were compared by SHA-256 with what the stand-in worker wrote.

| What | Result |
| --- | --- |
| One Ctrl-C while the container or the volume is being removed | Exit 0, one JSON object, a complete record, one line that names the volume |
| Two Ctrl-C there, also in a resume and in a failed run | Exit 130, no traceback, a complete record, the line printed once |
| The volume in use by another container, or Docker not answering | The same line. The printed commands worked once the other container was gone |
| Failed runs, runs whose worker never started, a Ctrl-C in the export | The earned status, one JSON object, the volume kept when it can hold work. The printed way on gave exactly the worker's files |
| Hard kill during the clean-up | The record was already complete; `runs end` refused or had nothing to do |
| Hard kill while the worker works or during the export, then `runs end` | `interrupted`, with the time of the last transcript entry; everything else unchanged, and the printed next step worked |
| Control: 8 of the same cases on the code before this change | The old fault in all 8: `running` for good, and nothing said about the volume |

In 8 runs the Ctrl-C landed after all output was written, in the last moment of the process. The command then ended by the signal, not with its own exit code; the record, the JSON and the result file were complete. The code before this change does the same, and the contract says so.

Not tried with real Docker: a real terminal (the process group was signalled), Linux, Windows, a stopped Docker daemon, a reboot.
