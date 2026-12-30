# `dirtywork batch` (issue #110), first part, 2026-12-30: run ledger

The command itself: steps C1 to C10 of the plan, and one follow-up step, C13. The dashboard part (C11 and C12) has a ledger of its own.

Design: `docs/superpowers/specs/2026-12-29-issue-110-batch-design.md`. Plan and briefs C1 to C12, word for word: `docs/superpowers/plans/2026-12-29-issue-110-batch.md`. Brief C13 is at the end of this file.

`dirtywork==0.15.1` through `pipx run --spec`, `qwen/qwen3.6-35b-a3b` on Bionic, `--reasoning-effort none --max-tokens 16384`, Docker sandbox with 6 CPUs and 16 GB, gate `python3 -m pytest -q -p no:cacheprovider -n 6 && node --test tests/dashboard_*.test.cjs`, at most 100 turns and 1,800 seconds. The wall seconds include the gate. Times are US Central (CST).

| Run | Pairs | Files | Brief bytes | Brief sha256 (first 16) | Status | Turns | Wall seconds | Prompt tokens | Completion tokens | Completion tokens / wall second | Nudges | Tool errors | Gate | Free GB, least | Verdict |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | ---: | --- |
| C1 | 11 | 4 | 15,464 | `bc53a2ddc567d567` | completed | 14 | 47.5 | 133,303 | 3,622 | 76.3 | 0 | 0 | passed, round 1 | 15.74 | accept |
| C2 | 22 | 5 | 25,289 | `a1cccb8b39a3a9e6` | completed | 25 | 56.8 | 360,747 | 6,440 | 113.4 | 0 | 0 | passed, round 1 | 14.83 | accept |
| C3 | 10 | 5 | 14,628 | `cf330bc2804f7298` | completed | 14 | 50.6 | 133,389 | 3,737 | 73.9 | 0 | 0 | passed, round 1 | 13.7 | accept |
| C4 | 12 | 4 | 20,603 | `c5fdaf86dece9ceb` | completed | 15 | 52.5 | 192,219 | 5,185 | 98.8 | 0 | 0 | passed, round 1 | 13.21 | accept |
| C5 | 14 | 9 | 30,399 | `072d317ba191c5a3` | completed | 17 | 63.7 | 256,264 | 7,728 | 121.3 | 0 | 0 | passed, round 1 | 11.16 | none, resumed |
| C5, resumed | 1 | 9 | 659 | feedback | completed | 7 | 46.9 | 97,028 | 648 | 13.8 | 1 | 0 | passed, round 2 | 11.84 | accept |
| C6 | 10 | 5 | 20,611 | `3fecc58438c8b07c` | completed | 13 | 56.8 | 154,596 | 5,395 | 95.0 | 0 | 0 | passed, round 1 | 11.69 | accept |
| C7 | 21 | 5 | 19,190 | `f1162ec4996f48e0` | completed | 24 | 59.2 | 294,651 | 4,653 | 78.6 | 0 | 0 | passed, round 1 | 10.27 | accept |
| C8 | 6 | 6 | 27,883 | `09cb158ae12d4921` | completed | 9 | 48.9 | 132,666 | 7,446 | 152.3 | 0 | 0 | passed, round 1 | 9.42 | accept |
| C9 | 13 | 9 | 34,397 | `5641d413be9a78db` | completed | 17 | 65.4 | 288,234 | 9,152 | 139.9 | 0 | 0 | passed, round 1 | 6.49 | accept |
| C10 | 5 | 5 | 17,369 | `24367597289bd828` | completed | 8 | 72.6 | 79,993 | 4,462 | 61.5 | 0 | 0 | passed, round 1 | 4.58 | accept |
| C13 | 3 | 1 | 5,025 | `91b568f9d3eeb916` | completed | 5 | 57.8 | 24,255 | 921 | 15.9 | 0 | 0 | passed, round 1 | 1.55 | accept |

Together: 168 turns, 679 wall seconds, 2,147,345 prompt tokens, 59,389 completion tokens.

Every changed file was compared with the planner's tested reference before the commit and was byte-identical to it.

**C5** passed the gate at its first attempt, but one word of a comment was wrong: "128 minus N" in place of "128 plus N". It was resumed with that one edit as feedback. The first check of the resumed run ended with exit code 137 after three seconds, because the sandbox was reset ("budget sample failed"); the second one passed.

## Five starts that failed

Four starts of C1 and one of C6 ended as `sandbox_error` before the worker had a turn: git in the container said "loose object ... is corrupt" or "failed to read object ...: Permission denied". This is issue #243. All 3,160 loose objects were fine on the Mac, three times over. Read through Docker Desktop's file sharing, 0 to 2 of them in each pass were refused with "Permission denied", another one each time, and could be read a moment later. Git calls such an object corrupt. Why Docker refuses is not known.

Git looks in packs first, so `git repack -q` before each start makes it open far fewer files. A checkout like the one of a run worked 0 of 10 times before and 10 of 10 times after it, later 20 of 20. The start of C6 failed all the same: the object that it could not read is only in a pack, so Docker refuses a pack now and then as well. The same start worked when it was repeated. Nothing but the run record was left behind by any of the five.

## C13: a test that pressed Ctrl-C once too often

The full suite on the Mac failed in `test_two_quick_ctrl_c_leave_no_run_at_work`, in both its forms. The test presses Ctrl-C until the batch ends, and expects exit code 130. A third one can reach Python on its way out, when the handlers of the command are gone; the process then ends by the signal itself.

- Exactly two Ctrl-C on 20 real batches: exit code 130 each time.
- One every 2 ms on 20 more: ended by the signal each time. In all 40, both runs were stopped and recorded.
- The file under load, eight at a time: at least one failure in 16 of 16 runs of the file before the change, none in 40 after it.

The test still wants exactly 130 after two.

## Checks after the runs

| Tree | Python tests on the Mac | Page tests |
| --- | --- | --- |
| C10 with C13 | 5,537 passed, 9 skipped | 192 passed |

No test reached the real Docker.

## The finished build, used for real

Docker sandbox, the same model, a throwaway repository and a home folder of its own.

**Ten small edits**, each with a one-line check. All 50 results were compared with the task: each branch has exactly the one new line, in the right file.

| `--jobs` | Correct | Wall seconds |
| ---: | ---: | ---: |
| 1 | 10 of 10 | 39.7 |
| 2 | 10 of 10 | 20.7 |
| 4 | 10 of 10 | 14.2 |
| 8 | 10 of 10 | 11.5 |
| 10 | 10 of 10 | 9.3 |

One batch for each number, so small differences mean nothing.

**Four runs with the full test suite as the check**, 3 CPUs and 6 GB each: 57 seconds side by side, 214 seconds one after another. All eight completed.

**Stopping**, with four runs at work or starting:

| What happened | Exit | Report | The runs |
| --- | ---: | --- | --- |
| One Ctrl-C while the workers worked | 1 | 4 `interrupted`, 6 `not_started` | ended within 2 s, their work exported |
| SIGTERM at the same moment | 1 | 4 `interrupted`, 6 `not_started` | ended within 2 s, their work exported |
| Two Ctrl-C | 130 | none | ended by themselves within 3 s |
| One Ctrl-C while the runs were being set up | 1 | 4 `interrupted`, 6 `not_started` | ended within 2 s |
| `kill -9` of the batch command | -9 | none | the four working runs completed |

**Wrong and mixed files.** A file with four bad briefs was refused with all four problems, exit 2, and left nothing behind. A file with one brief whose check always fails gave two `completed` and one `verify_failed`, exit 1. A resumed run kept its batch name. A batch name that exists was refused.

No container and no volume stayed behind in any of these.

## The runs and their commits

- C1: `first-of-twelve-small-steps-1230080124-dcdecdd5`, fix(workspace): one worktree at a time in a repository
- C2: `second-step-towards-dirtywork-batch-1230080218-2fb67344`, feat(run): a run can carry a batch name
- C3: `third-step-towards-dirtywork-batch-1230080321-9c8a1cd3`, feat(run): the task can come from a file
- C4: `fourth-step-towards-dirtywork-batch-1230080418-e7b1d655`, refactor(run): the checks of run stand alone
- C5: `fifth-step-towards-dirtywork-batch-1230080702-fb6413cd`, feat(launch): start a run as a process of its own and read how it ended
- C6: `sixth-step-towards-dirtywork-batch-1230080840-ef519020`, feat(batch): read the briefs of a batch
- C7: `seventh-step-towards-dirtywork-batch-1230080943-10324735`, feat(batch): the gate answers a loop, and a batch has a folder
- C8: `eighth-step-towards-dirtywork-batch-1230081048-c02cd4c5`, feat(batch): check every brief before anything starts
- C9: `ninth-step-towards-dirtywork-batch-1230081143-fcb9ca05`, feat(batch): several briefs at once, one report
- C10: `tenth-step-towards-dirtywork-batch-1230081255-c47c2b71`, test(batch): stopping a batch, and who can stop it
- C13: `a-follow-up-step-for-dirtywork-1230082024-e9b2ff29`, test(batch): a third Ctrl-C can reach Python on its way out

The documentation and these records were written by Claude.

## Brief C13

sha256 `91b568f9d3eeb916` (first 16)

~~~~~~~~text
A follow-up step for `dirtywork batch` (issue #110). Only one test file changes: a test that presses Ctrl-C again and again until the batch ends must allow for the third press. That one can reach Python on its way out, when the handlers of the command are gone, and then the process ends by the signal itself. Keep the code DRY and SOLID.

Touch ONLY these files: `tests/test_batch_blocked.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_batch_blocked.py`, not `/work/tests/test_batch_blocked.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_batch_blocked.py
KIND: edit_file
old is lines 37-46 at the base; the nearest definition above the change is `_interrupt_until_it_ends` (line 37). OLD has 10 lines, NEW has 15 lines.

OLD:
`````text
def _interrupt_until_it_ends(batch, every=1.0) -> int:
    """Ctrl-C every `every` seconds: one is counted, and the next must end the command."""
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        batch.process.send_signal(signal.SIGINT)
        try:
            return batch.process.wait(timeout=every)
        except subprocess.TimeoutExpired:
            pass
    pytest.fail("the batch did not end: " + batch.stderr())
`````

NEW:
`````text
def _interrupt_until_it_ends(batch, every=1.0, sent=0) -> int:
    """Ctrl-C every `every` seconds: one is counted, and the next must end the command. `sent`
    says how many it got before. Returns its exit code."""
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        batch.process.send_signal(signal.SIGINT)
        sent += 1
        try:
            code = batch.process.wait(timeout=every)
        except subprocess.TimeoutExpired:
            continue
        # A third can meet Python on its way out, when the handlers of the command are gone. The
        # process then ends by the signal itself, and a shell says 130 for that as well.
        return 130 if code == -signal.SIGINT and sent > 2 else code
    pytest.fail("the batch did not end: " + batch.stderr())
`````

## PAIR 2
FILE: tests/test_batch_blocked.py
KIND: edit_file
old is lines 79-80 at the base; the nearest definition above the change is `test_the_runs_are_told_before_a_reader_who_is_not_there` (line 75). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    _all_interrupted(batch)
    assert _interrupt_until_it_ends(batch) == 130
`````

NEW:
`````text
    _all_interrupted(batch)
    assert _interrupt_until_it_ends(batch, sent=1) == 130
`````

## PAIR 3
FILE: tests/test_batch_blocked.py
KIND: edit_file
old is lines 91-93 at the base; the nearest definition above the change is `test_two_quick_ctrl_c_leave_no_run_at_work` (line 84). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    # must not disturb the stopping.
    assert _interrupt_until_it_ends(batch, 0.01) == 130, batch.stderr()
    _all_interrupted(batch)
`````

NEW:
`````text
    # must not disturb the stopping.
    assert _interrupt_until_it_ends(batch, 0.01, sent=1) == 130, batch.stderr()
    _all_interrupted(batch)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_batch_blocked.py` (expect `no failure; 5 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~
