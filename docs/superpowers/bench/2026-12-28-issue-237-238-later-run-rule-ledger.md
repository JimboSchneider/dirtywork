# Issue #237 and issue #238, second part, 2026-12-28: run ledger

`runs clean` and `resume` now follow the same rule for later runs as `runs export` does since PR #236, and what the three commands print leads to the work. 33 briefs, run by the released dirtywork 0.14.1 with Qwen3.6-35B-A3B as the worker. Every changed file is byte-identical to the planner's tested reference. 3 of the 33 briefs needed a resume with feedback. The reference itself was written by the planner's Claude subagents; the code on the branch is what the local worker wrote.

Plan and briefs: `docs/superpowers/plans/2026-12-28-issue-237-238-later-run-rule.md`. First part: `docs/superpowers/bench/2026-12-13-issue-237-238-ledger.md`, which also explains the words used here (brief, edit pair, reference, gate). Times are US Central (CST).

## How it came about

The first part was finished on 2026-12-13, before PR #236 was merged. Moved onto the new main, two of its three commits needed changes: main had its own answer for some cases, and the two answers did not agree. The planner's Sonnet subagents wrote the change on a scratch clone, and it was reviewed four times before the first 22 worker runs. What the reviews changed:

| Finding | Change |
| --- | --- |
| `resume` accepted a first run whose export was cut off in the middle, without a word about the volume | It asks Docker in every state and refuses while the volume exists, with two ways on |
| "Export first, then resume" ended in another refusal for a killed run | The run takes its recorded end, or `interrupted`, not `completed` |
| `runs clean --force` deleted stash folders that the clean before it had not named, and took other runs' folders while the worktree stayed | Every line that offers `--force` names what it deletes; other runs' folders go only with the worktree |
| The advice for "volume is in use" named only the export container; after a killed run the worker's container is the cause | One command with both names |
| The same rule was written in several places | One predicate and one helper |

In the last sweep of that round (real command line, git and extraction, fake Docker) 1,831 states were followed word for word from `resume`, `runs clean` and `runs export`. Without `--force` no last copy of a run's work was lost.

## What real Docker showed after the first 22 briefs

After F22 the finished branch was tried with real Docker, with throwaway names only. No worker's work was lost, but one case ended badly, and a fake Docker could not have shown it: a run killed in its first moments, while the repository or the worktree is still being copied into the volume. The volume then holds only a part of the files. The advice was to export and resume, and the next run worked on the incomplete copy and could end `completed`. Main has the same gap for a first run, without a warning.

G01 to G11 close it. They were written, checked and corrected three times before a worker saw them:

| Finding | Change |
| --- | --- |
| A run killed before its worker started was sent to `runs export` | One predicate reads the transcript; `resume` and `runs export` refuse such a run and name the way on |
| The first version of this fix let a plain `runs clean` remove the volume of such a run. With the worktree gone, that volume can be the last full copy of an earlier run's work | The guard has no exception: without `--force` no volume with no finished export is removed |
| `runs clean --force` could remove a later run's files, or a branch with snapshot commits, that the clean before it had not named | Both are named first |
| The text "keep the one from the stash" could put old files over the finished work of a run that was exported later | It is printed only when no other run's work came in after that run |
| Texts said that the worktree "has" a run's work when that work was still in a volume | "may hold", said by one helper |
| A leftover export container stopped `runs clean --force` the first time | It is removed with the same label check as in `runs export` |
| Advice about a volume that did not exist | Docker is asked first |

## The briefs

A script that shares no code with the generator replays each brief, and the result must equal the reference byte for byte. Each of the 33 steps passed the full suite on the host. The commit before F01 fails 9 tests, because its texts are from before PR #236; F01 repairs them.

| Brief | What | Edit pairs | Bytes | sha256 (first 16) |
| --- | --- | ---: | ---: | --- |
| F01 | tests: the clean and resume tests follow the merged stash texts | 9 | 10,419 | `0fa36dab6b94b87a` |
| F02 | runs clean takes a later run in the worktree into account | 8 | 9,727 | `0b58a5f0af7241e9` |
| F03 | resume refusal texts for a run with no finished export | 15 | 15,062 | `ffd00def2f26f9f4` |
| F04 | resume asks Docker also when a later run came into the worktree | 12 | 12,483 | `e22ec23d5debb15a` |
| F05 | one home for no_finished_export and worktree_state_and_later | 12 | 9,311 | `9671657f6cac6ebd` |
| F06 | status of a run left running after export | 12 | 10,596 | `56f2b2e386c3f19f` |
| F07 | runs clean says why a stash folder is kept | 10 | 7,985 | `825f56e8fd75a4ef` |
| F08 | tests: volume_exists and missing-docker tests move to the files that own those commands | 3 | 6,132 | `e450c67ca4def9ec` |
| F09 | resume asks Docker in every state and refuses a first run with files while its volume exists | 8 | 14,090 | `2c288130357bbe77` |
| F10 | resume prints a warning when it goes on from a later run's files | 12 | 11,922 | `ba695066c2a7ec59` |
| F11 | volume-in-use advice | 13 | 13,070 | `22dd2ab0cedfbfd3` |
| F12 | a run left running takes the end its transcript records | 4 | 8,116 | `39c221340846c264` |
| F13 | two ways on for a first run with files | 13 | 12,150 | `fec28100192eaab2` |
| F14 | runs clean keeps other runs' stash folders when the worktree stays | 8 | 12,684 | `702a45f4fed01736` |
| F15 | the --force text names what it deletes | 15 | 12,928 | `d97d0fa411913d89` |
| F16 | tests: tests of the --force text and of the stash folders | 3 | 6,423 | `5a8b4e1ab3d64a4b` |
| F17 | export result applies to the recorded end | 13 | 11,644 | `440e3080e6944c62` |
| F18 | one function says what a clean does with the worktree | 14 | 11,421 | `129ecc711b711dde` |
| F19 | tests: clean tests build the --force text in one place (same text) | 12 | 9,724 | `f23849eb003a9bea` |
| F20 | the --force text names the worktree it removes | 14 | 12,565 | `6ac173a4de645305` |
| F21 | every runs clean line that asks for --force says what it removes | 10 | 9,401 | `2b7f716d5f87334a` |
| F22 | a volume or container Docker does not remove is reported with Docker's reply | 3 | 5,495 | `8eb8316a58519511` |
| G01 | a predicate for a run whose worker never started | 9 | 12,600 | `0694586d11915150` |
| G02 | resume says that a worktree may hold another run's work | 9 | 9,757 | `57c38a69d1ac61fb` |
| G03 | runs export and runs clean say may hold, and name a later run | 13 | 11,323 | `d1cdecdd7a56912f` |
| G04 | runs clean takes the export lock and removes a leftover export container | 14 | 13,072 | `f1e7762b4c34a771` |
| G05 | one function decides what runs clean does with the branch | 8 | 14,567 | `0785a66d491d8525` |
| G06 | the --force text names a branch that has commits | 3 | 5,440 | `ea4be4a21a7522d2` |
| G07 | runs clean asks Docker before it gives advice about a volume | 5 | 8,173 | `a9914196734d77c6` |
| G08 | resume and runs export refuse a run whose worker never started | 6 | 10,534 | `6aec99e26f8060d3` |
| G09 | runs clean says what the volume of a never-started run can hold | 5 | 8,669 | `afd6f4fcbaa34991` |
| G10 | the stash of a never-started run is moved back | 3 | 8,391 | `cc4fae2440629993` |
| G11 | tests: a mixed pair of stashes, and a run whose files cannot be read | 2 | 3,816 | `fe974ddc50e784e4` |

## The runs

`dirtywork==0.14.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 8 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 8`.

| Run | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Gate | Compared with the reference |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| F01 | completed | 14 | 40.9 | 264,100 | 3,009 | 73.6 | 0 | passed, round 1 | identical, accept |
| F02 | completed | 14 | 38.7 | 126,185 | 2,682 | 69.3 | 0 | passed, round 1 | identical, accept |
| F03 | completed | 28 | 52.7 | 564,491 | 5,887 | 111.7 | 0 | passed, round 1 | identical, accept |
| F04 | completed | 18 | 43.9 | 327,965 | 3,827 | 87.2 | 0 | passed, round 1 | identical, accept |
| F05 | completed | 23 | 42.8 | 362,791 | 2,836 | 66.3 | 0 | passed, round 1 | identical, accept |
| F06 | completed | 25 | 46.2 | 492,816 | 3,742 | 81.0 | 1 | passed, round 1 | identical, accept |
| F07, first attempt | completed | 23 | 46.0 | 277,994 | 3,671 | 79.8 | 0 | passed, round 1 | one file differed, resumed |
| F07, resumed | completed | 6 | 32.3 | 69,690 | 777 | 24.1 | 1 | passed, round 1 | identical, accept |
| F08 | completed | 7 | 34.6 | 92,651 | 1,723 | 49.8 | 0 | passed, round 1 | identical, accept |
| F09 | completed | 16 | 42.3 | 305,675 | 4,158 | 98.3 | 0 | passed, round 1 | identical, accept |
| F10, first attempt | completed | 21 | 43.3 | 243,711 | 3,851 | 88.9 | 0 | passed, round 1 | one file differed, resumed |
| F10, resumed | completed | 7 | 32.8 | 78,870 | 766 | 23.4 | 0 | passed, round 1 | identical, accept |
| F11 | completed | 23 | 45.7 | 466,006 | 3,769 | 82.5 | 0 | passed, round 1 | identical, accept |
| F12 | completed | 11 | 35.5 | 77,777 | 2,418 | 68.1 | 0 | passed, round 1 | identical, accept |
| F13 | completed | 28 | 44.1 | 317,652 | 3,865 | 87.6 | 0 | passed, round 1 | identical, accept |
| F14 | completed | 21 | 53.3 | 357,880 | 7,605 | 142.7 | 0 | passed, round 1 | identical, accept |
| F15 | completed | 23 | 44.8 | 325,480 | 3,773 | 84.2 | 0 | passed, round 1 | identical, accept |
| F16 | completed | 6 | 33.1 | 46,573 | 1,729 | 52.2 | 0 | passed, round 1 | identical, accept |
| F17 | completed | 20 | 44.7 | 455,017 | 3,441 | 77.0 | 0 | passed, round 1 | identical, accept |
| F18 | completed | 21 | 44.2 | 349,048 | 3,281 | 74.2 | 0 | passed, round 1 | identical, accept |
| F19 | completed | 16 | 41.0 | 234,553 | 2,880 | 70.2 | 0 | passed, round 1 | identical, accept |
| F20 | completed | 26 | 45.2 | 337,276 | 4,137 | 91.5 | 1 | passed, round 1 | identical, accept |
| F21 | completed | 21 | 41.8 | 304,955 | 2,843 | 68.0 | 0 | passed, round 1 | identical, accept |
| F22 | completed | 8 | 33.5 | 45,407 | 1,562 | 46.6 | 0 | passed, round 1 | identical, accept |
| G01 | completed | 18 | 44.5 | 350,904 | 3,899 | 87.6 | 0 | passed, round 1 | identical, accept |
| G02, first attempt | completed | 20 | 44.5 | 403,260 | 3,524 | 79.2 | 0 | passed, round 1 | one file differed, resumed |
| G02, resumed | completed | 7 | 57.1 | 83,705 | 899 | 15.7 | 1 | passed, round 2 | identical, accept |
| G03 | completed | 38 | 50.2 | 894,603 | 5,239 | 104.4 | 1 | passed, round 1 | identical, accept |
| G04 | completed | 30 | 53.4 | 693,367 | 5,859 | 109.7 | 0 | passed, round 1 | identical, accept |
| G05 | completed | 15 | 44.6 | 226,190 | 3,972 | 89.1 | 0 | passed, round 1 | identical, accept |
| G06 | completed | 10 | 36.5 | 61,809 | 1,643 | 45.0 | 0 | passed, round 1 | identical, accept |
| G07 | completed | 12 | 38.5 | 95,484 | 2,364 | 61.4 | 0 | passed, round 1 | identical, accept |
| G08 | completed | 17 | 45.0 | 304,872 | 3,712 | 82.5 | 0 | passed, round 1 | identical, accept |
| G09 | completed | 11 | 38.8 | 154,682 | 2,883 | 74.3 | 0 | passed, round 1 | identical, accept |
| G10 | completed | 10 | 36.2 | 82,818 | 2,496 | 69.0 | 0 | passed, round 1 | identical, accept |
| G11 | completed | 7 | 32.1 | 52,240 | 1,023 | 31.9 | 0 | passed, round 1 | identical, accept |

Together: 621 turns, 1524.8 seconds, 9,928,497 prompt and 115,745 completion tokens.

| Run | Slug | Start to end | Commit |
| --- | --- | --- | --- |
| F01 | `clean-and-resume-fixes-for-1228154628-6f68e597` | 15:46:27 to 15:47:10 | `3abe846` |
| F02 | `clean-and-resume-fixes-for-1228154716-0c85da85` | 15:47:15 to 15:47:55 | `7ec37e9` |
| F03 | `clean-and-resume-fixes-for-1228154801-342ce42e` | 15:48:01 to 15:48:55 | `db9b68c` |
| F04 | `clean-and-resume-fixes-for-1228154901-11625b01` | 15:49:01 to 15:49:46 | `ea54acb` |
| F05 | `clean-and-resume-fixes-for-1228154952-e39cb00e` | 15:49:52 to 15:50:36 | `b847acc` |
| F06 | `clean-and-resume-fixes-for-1228155042-f336d165` | 15:50:42 to 15:51:29 | `b0c535c` |
| F07, first attempt | `clean-and-resume-fixes-for-1228155135-9d0c916c` | 15:51:35 to 15:52:22 |  |
| F07, resumed | `clean-and-resume-fixes-for-1228155223-561f1ffc` | 15:52:23 to 15:52:56 | `a475cf2` |
| F08 | `clean-and-resume-fixes-for-1228155302-83a3b565` | 15:53:02 to 15:53:38 | `0a025b9` |
| F09 | `clean-and-resume-fixes-for-1228155344-cfca1191` | 15:53:44 to 15:54:27 | `83950e9` |
| F10, first attempt | `clean-and-resume-fixes-for-1228155433-a2ca354e` | 15:54:33 to 15:55:18 |  |
| F10, resumed | `clean-and-resume-fixes-for-1228155518-19200088` | 15:55:18 to 15:55:52 | `fcf21dd` |
| F11 | `clean-and-resume-fixes-for-1228155558-dc67607c` | 15:55:58 to 15:56:45 | `bd7984a` |
| F12 | `clean-and-resume-fixes-for-1228155651-a2bcd019` | 15:56:51 to 15:57:28 | `f7fc57d` |
| F13 | `clean-and-resume-fixes-for-1228155733-314ed9ce` | 15:57:33 to 15:58:19 | `aabb74b` |
| F14 | `clean-and-resume-fixes-for-1228155825-cc9e2bb4` | 15:58:24 to 15:59:19 | `17a72ac` |
| F15 | `clean-and-resume-fixes-for-1228155925-1d041908` | 15:59:25 to 16:00:11 | `8a0e39a` |
| F16 | `clean-and-resume-fixes-for-1228160017-cc375b8e` | 16:00:17 to 16:00:51 | `e94d562` |
| F17 | `clean-and-resume-fixes-for-1228160057-a8d9192a` | 16:00:57 to 16:01:43 | `60297a2` |
| F18 | `clean-and-resume-fixes-for-1228160149-6f35a2b7` | 16:01:49 to 16:02:34 | `fb1e691` |
| F19 | `clean-and-resume-fixes-for-1228160240-4bf18de2` | 16:02:40 to 16:03:22 | `0cb4630` |
| F20 | `clean-and-resume-fixes-for-1228160328-9e653401` | 16:03:28 to 16:04:14 | `821dadb` |
| F21 | `clean-and-resume-fixes-for-1228160420-385ae02d` | 16:04:20 to 16:05:03 | `98007a6` |
| F22 | `clean-and-resume-fixes-for-1228160509-bee87b80` | 16:05:09 to 16:05:44 | `15e90fd` |
| G01 | `clean-and-resume-fixes-for-1228183511-fffd63d8` | 18:35:10 to 18:35:56 | `a30f596` |
| G02, first attempt | `clean-and-resume-fixes-for-1228183603-9ed15ef3` | 18:36:02 to 18:36:48 |  |
| G02, resumed | `clean-and-resume-fixes-for-1228183649-aac8d499` | 18:36:49 to 18:37:47 | `af56220` |
| G03 | `clean-and-resume-fixes-for-1228183753-d7bdef6c` | 18:37:53 to 18:38:44 | `6f398cf` |
| G04 | `clean-and-resume-fixes-for-1228183850-b759cf00` | 18:38:50 to 18:39:45 | `42a1c9b` |
| G05 | `clean-and-resume-fixes-for-1228183951-f1df09ba` | 18:39:51 to 18:40:37 | `8b6acb3` |
| G06 | `clean-and-resume-fixes-for-1228184044-ab9f94fa` | 18:40:43 to 18:41:21 | `66e12c3` |
| G07 | `clean-and-resume-fixes-for-1228184128-b75c1e82` | 18:41:27 to 18:42:07 | `8a3b691` |
| G08 | `clean-and-resume-fixes-for-1228184214-42b71439` | 18:42:13 to 18:43:00 | `6812f90` |
| G09 | `clean-and-resume-fixes-for-1228184306-11b403d6` | 18:43:06 to 18:43:46 | `de90d8f` |
| G10 | `clean-and-resume-fixes-for-1228184352-c942f345` | 18:43:51 to 18:44:29 | `b84853a` |
| G11 | `clean-and-resume-fixes-for-1228184435-0a185472` | 18:44:35 to 18:45:08 | `d2f81bd` |

- **The three resumed runs.** In F07, F10 and G02 one test file differed from the reference although the full suite passed. The feedback was made from the difference (two edits, one edit, one edit), and the resumed runs made exactly those.
- The review timer shows a script that compares every file with the reference, not a reading time.
- Memory during the runs: free memory 0.11 to 2.66 GB, inactive 14.72 to 41.67 GB, 319 samples, one model loaded.

## The finished branch

Same code and tests as the reference. On the host: 3,641 Python tests passed, 9 skipped, 38 deselected, and 118 of 118 page tests, on top of main after PR #245.

## After the pull request was opened

PR #246 was opened on 2026-12-29 and one test failed on both Linux machines: `test_the_force_text_names_the_branch_and_its_commits`. The test makes a git commit and gave it no name and no email. The Mac has both configured and dirtywork gives both to the worker's container, so every run before had passed; GitHub's Linux machines have neither, git refused the commit, and the text that the test looks for was rightly missing. Only the test was wrong. The full suite, run on the Mac with git's name and email taken away, failed in this one test and passes with the fix.

| Brief | What | Edit pairs | Bytes | sha256 (first 16) |
| --- | --- | ---: | ---: | --- |
| G12 | tests: the commit in a clean test brings its own name and email | 1 | 1,744 | `28e24eefbedafcec` |

| Run | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Gate | Compared with the reference |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| G12 | completed | 4 | 29.9 | 14,064 | 393 | 13.1 | 0 | passed, round 1 | identical, accept |

Slug `clean-and-resume-fixes-for-1229080143-d381c717`, 08:01:42 to 08:02:13, commit `10fea20`. It is not in the totals above.

## Real Docker

Five rounds on 2026-12-28, 333 cases, all with throwaway names that were removed afterwards. Processes were killed with SIGKILL (some with SIGTERM or Ctrl-C) at chosen moments, and then every printed text was followed word for word.

| Round | State of the code | Cases | Result |
| --- | --- | ---: | --- |
| 1 | after F22, first runs and exports | 78 | The export of a run killed before its repository was wholly in the volume had files missing (11 cases, 2 of them on main). All others as expected |
| 2 | after F22, resumed runs and `--force` | 116 | The same for 6 resumed runs; `--force` texts did not name a later run's files (2) or a branch with commits (3) |
| 3 | first version of G01 to G10 | 69 | The kills above are right now. A plain clean could remove the last copy when the worktree was gone |
| 4 | second version | 30 | One stash text could put old files over a later export |
| 5 | third version, the one that was built, except for two tests and guide sentences | 40 | All 40 passed |

Two older gaps were found and left alone, because main has them too and they are not about an unexported run: once the worktree is gone, a plain `runs clean` deletes a stash folder and a branch that has snapshot commits without naming them.

Not tried with real Docker: Windows, Linux, a reboot in the middle of a run, and natural timing for every kill; at most points one `docker` or `git` call was held so that the kill landed there.
