# `dirtywork batch` (issue #110), first part, 2026-12-30: run ledger

The command itself: steps C1 to C10 of the plan, and two follow-up steps, C13 and C14. The dashboard part (C11 and C12) has a ledger of its own.

Design: `docs/superpowers/specs/2026-12-29-issue-110-batch-design.md`. Plan and briefs C1 to C12, word for word: `docs/superpowers/plans/2026-12-29-issue-110-batch.md`. Briefs C13 and C14 are at the end of this file.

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
| C14 | 12 | 7 | 11,879 | `5c1af7a004909757` | completed | 35 | 279.6 | 485,285 | 5,856 | 20.9 | 0 | 1 | passed, round 2 | 0.14 | none, resumed |
| C14, resumed | 5 | 7 | 5,598 | feedback | completed | 9 | 56.1 | 114,091 | 1,385 | 24.7 | 0 | 0 | passed, round 1 | 1.37 | accept |

Together: 212 turns, 1,014 wall seconds, 2,746,721 prompt tokens, 66,630 completion tokens.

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

## C14: what the review of the pull request found

After PR #266 was opened, four reviewers read the finished branch: stopping, briefs from someone else, the documentation, and what changes for people who never use `batch`. A second reviewer tried to refute each finding. Nine were confirmed, all minor; the fourth reviewer found nothing.

Three are changed in the code, by C14:

- A wrong `branch_from` could add lines of its own to the refusal on the terminal.
- The advice "Load it with: lms load ..." put the name of the model into the command unquoted.
- A task file that was replaced by a link in the moment after its check was read, also from outside the folder. It needs somebody who can write to the folder at that time. One process swapped the file all the time while another one read it: before the change the private file came back 15,139 times in 175,000 tries, after it never in 73,639.

The other six are sentences in the machine contract and in `docs/security.md`: what happens when nobody reads the output of a batch, or its reader is gone; that `batch` handles signals too; when `error` is `null`; where the status of a killed run comes from; and why a bare `*` is a bad idea.

**The first attempt at C14 failed its first check, and the brief was wrong, not the worker.** The planner had tried its reference with the touched test files only. `test_no_raw_nofollow_opens_outside_osfs` wants such a function in `osfs.py`. The worker found that out, moved it there and passed the second check. It was resumed once, to tidy names and imports in two files. The corrected reference had passed both full suites on the Mac before that.

## Checks after the runs

| Tree | Python tests on the Mac | Page tests |
| --- | --- | --- |
| C10 with C13 | 5,537 passed, 9 skipped | 192 passed |
| The same with C14 | 5,542 passed, 9 skipped | 192 passed |

No test reached the real Docker. The trials below ran before C14. One more batch of the ten small edits ran after it, four at a time and with half of the briefs in files of their own: 10 of 10 correct in 14.1 seconds.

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
- C14: `a-follow-up-step-for-dirtywork-1230091135-b80e4cf1`, fix(batch): three gaps that a briefs file from someone else could use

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

## Brief C14

sha256 `5c1af7a004909757` (first 16)

~~~~~~~~text
A follow-up step for `dirtywork batch` (issue #110), from the review of its pull request. A briefs file can come from someone else, so: the refusal of a wrong `branch_from` stays on one line, the advice to load a model quotes the model's name for the shell, and a task file that is replaced by a link or a pipe right after it was checked is not read. The tests are part of the change. Keep the code DRY and SOLID.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/textfile.py`, `tests/test_batch_plan.py`, `tests/test_batch_task_file.py`, `tests/test_briefs.py`, `tests/test_text_limits.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
6 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 10-11 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
import re
import sys
`````

NEW:
`````text
import re
import shlex
import sys
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 240-242 at the base; the nearest definition above the change is `_inherit_tmpfs_size` (line 215). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
# an entry rather than another branch. `{model}` is substituted with str.replace
# (never str.format): a model id is operator input and may contain braces.
_MODEL_HINTS = {
`````

NEW:
`````text
# an entry rather than another branch. `{model}` is substituted with str.replace
# (never str.format): a model id may contain braces. It goes in quoted for the
# shell, because the hint is there to be pasted and a briefs file can name the model.
_MODEL_HINTS = {
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 275-277 at the base; the nearest definition above the change is `_preflight_llm` (line 263). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        hint = _MODEL_HINTS.get(args.provider, _DEFAULT_MODEL_HINT).replace(
            "{model}", args.model)
        absent = _MODEL_ABSENT_WORD.get(args.provider, "not loaded")
`````

NEW:
`````text
        hint = _MODEL_HINTS.get(args.provider, _DEFAULT_MODEL_HINT).replace(
            "{model}", shlex.quote(args.model))
        absent = _MODEL_ABSENT_WORD.get(args.provider, "not loaded")
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 350-352 at the base; the nearest definition above the change is `_check_branch_from` (line 327). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    except RunDirError as e:
        raise PreflightFailure(str(e))
    if not run_dir.is_dir():
`````

NEW:
`````text
    except RunDirError as e:
        raise _refusal(str(e))
    if not run_dir.is_dir():
`````

## PAIR 5
FILE: dirtywork/textfile.py
KIND: edit_file
old is lines 26-29 at the base; the nearest definition above the change is `_inside` (line 16). OLD has 4 lines, NEW has 19 lines.

OLD:
`````text
    return full


def read_text_file(path, what: str, *, beside: Path | None = None, bounded: bool = False,
`````

NEW:
`````text
    return full


def _open_inside(full: Path, folder: Path) -> int:
    """A descriptor of the file that `_inside` found, reached part by part with no link followed:
    whoever can write to the folder could put a link there after `_inside` looked. A pipe put
    there does not make this wait."""
    root = folder.resolve()
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    for part in full.relative_to(root).parts:
        parent = fd
        try:
            fd = os.open(part, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=parent)
        finally:
            os.close(parent)
    return fd


def read_text_file(path, what: str, *, beside: Path | None = None, bounded: bool = False,
`````

## PAIR 6
FILE: dirtywork/textfile.py
KIND: edit_file
old is lines 39-41 at the base; the nearest definition above the change is `read_text_file` (line 29). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
            raise OSError("not a regular file")
        with full.open(encoding="utf-8") as file:
            text = file.read(MAX_TEXT_CHARS + 1 if bounded else -1)
`````

NEW:
`````text
            raise OSError("not a regular file")
        with (full.open(encoding="utf-8") if beside is None
              else open(_open_inside(full, beside), encoding="utf-8")) as file:
            text = file.read(MAX_TEXT_CHARS + 1 if bounded else -1)
`````

## PAIR 7
FILE: tests/test_batch_plan.py
KIND: edit_file
old is lines 175-178 at the base; the nearest definition above the change is `test_a_problem_is_one_safe_line` (line 175). OLD has 4 lines, NEW has 13 lines. The last line of NEW ends with exactly these 3 characters: `'")`.

OLD:
`````text
def test_a_problem_is_one_safe_line(tmp_path, repo):
    message = _refusal(tmp_path, repo, [{"task": "a", "x\n\x1b[2J": 1}])
    assert message.startswith("brief 1: unknown key")
    assert "\n" not in message and "\x1b" not in message
`````

NEW:
`````text
@pytest.mark.parametrize("entry,words", [
    ({"x\n\x1b[2J": 1}, "unknown key"),
    ({"branch_from": "@x\nerror: \x1b[2J"}, "invalid run slug"),
])
def test_a_problem_is_one_safe_line(tmp_path, repo, entry, words):
    message = _refusal(tmp_path, repo, [{"task": "a", **entry}])
    assert message.startswith(f"brief 1: {words}")
    assert "\n" not in message and "\x1b" not in message


def test_the_advice_to_load_a_model_can_be_pasted(tmp_path, repo):
    message = _refusal(tmp_path, repo, [{"task": "a", "model": "no/such; rm -r x"}])
    assert message.endswith("Load it with: lms load 'no/such; rm -r x'")
`````

## PAIR 8
FILE: tests/test_batch_task_file.py
KIND: edit_file
old is lines 3-5 at the base. OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
from __future__ import annotations

import pytest
`````

NEW:
`````text
from __future__ import annotations

import os

import pytest
`````

## PAIR 9
FILE: tests/test_batch_task_file.py
KIND: edit_file
old is lines 9-11 at the base. OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
from .test_batch_plan import _args, repo                          # noqa: F401  (a fixture)

SECRET = "the text of a private key"
`````

NEW:
`````text
from .test_batch_plan import _args, repo                          # noqa: F401  (a fixture)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")

SECRET = "the text of a private key"
`````

## PAIR 10
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 4-5 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
import json
from pathlib import Path
`````

NEW:
`````text
import json
import os
from pathlib import Path
`````

## PAIR 11
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 31-34 at the base; the nearest definition above the change is `_problem` (line 28). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    return problems[0][1]


def test_a_json_list_in_its_order(tmp_path):
`````

NEW:
`````text
    return problems[0][1]


@pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")
def test_a_json_list_in_its_order(tmp_path):
`````

## PAIR 12
FILE: tests/test_text_limits.py
KIND: edit_file
old is lines 31-44 at the base; the nearest definition above the change is `test_a_task_file_of_a_brief_that_is_a_fifo` (line 23). OLD has 14 lines, NEW has 43 lines.

OLD:
`````text
@pytest.mark.skipif(os.name == "nt", reason="POSIX links")
def test_a_task_file_is_opened_where_the_check_found_it(tmp_path, monkeypatch):
    """By its resolved path: a link that is changed after the check leads nowhere else."""
    (tmp_path / "real.md").write_text("the task")
    (tmp_path / "link.md").symlink_to("real.md")
    opened, open_path = [], textfile.Path.open

    def note(path, *args, **kwargs):
        opened.append(path)
        return open_path(path, *args, **kwargs)

    monkeypatch.setattr(textfile.Path, "open", note)
    assert textfile.read_task_file("link.md", beside=tmp_path) == "the task"
    assert opened == [tmp_path.resolve() / "real.md"]
`````

NEW:
`````text
@pytest.fixture
def swap(tmp_path, monkeypatch):
    """swap(name, by): right after the check, `name` in the folder of the briefs is replaced by a
    link to `by` outside it, or by a pipe when `by` is None."""
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "real.md").write_text("a private text")
    folder = tmp_path / "briefs"
    (folder / "sub").mkdir(parents=True)
    (folder / "sub" / "real.md").write_text("the task")
    (folder / "link.md").symlink_to("sub/real.md")
    check = textfile._inside

    def arrange(name, by):
        def check_and_swap(*args):
            found = check(*args)
            (folder / name).rename(tmp_path / "moved")
            if by is None:
                os.mkfifo(folder / name)
            else:
                (folder / name).symlink_to(tmp_path / by)
            return found
        monkeypatch.setattr(textfile, "_inside", check_and_swap)
        return folder
    return arrange


@pytest.mark.skipif(os.name == "nt", reason="POSIX links")
def test_a_task_file_is_opened_where_the_check_found_it(swap):
    """By its resolved path: a link that is changed after the check leads nowhere else."""
    folder = swap("link.md", "out/real.md")
    assert textfile.read_task_file("link.md", beside=folder) == "the task"


@pytest.mark.skipif(os.name == "nt", reason="POSIX links and pipes")
@pytest.mark.parametrize("name,by,words", [
    ("sub/real.md", "out/real.md", "cannot read task file 'link.md'"),
    ("sub", "out", "cannot read task file 'link.md'"),
    ("sub/real.md", None, "task file 'link.md' is empty"),
], ids=["file", "folder", "pipe"])
def test_what_takes_its_place_after_the_check_is_not_read(swap, name, by, words):
    folder = swap(name, by)
    with pytest.raises(ValueError, match=words):
        textfile.read_task_file("link.md", beside=folder)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_batch_plan.py tests/test_batch_task_file.py tests/test_briefs.py tests/test_text_limits.py` (expect `no failure; 78 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

The feedback of its resume:

~~~~~~~~text
Your work is right, and moving the function to `dirtywork/osfs.py` was the right answer to the failed test: the brief had missed that rule. Two files need tidying, so that `osfs.py` stays free of names from the briefs and keeps the import style of the package. All other files are finished: do not touch them.

Touch ONLY these files: `dirtywork/osfs.py`, `dirtywork/textfile.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/osfs.py`, not `/work/dirtywork/osfs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/osfs.py
KIND: edit_file
old is lines 13-17 at the base. OLD has 5 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import os
from pathlib import Path
from ctypes import Structure, byref, c_int, c_size_t, c_uint, c_ulonglong, sizeof

__all__ = ["open_nofollow", "win32", "_open_inside"]
`````

NEW:
`````text
import os
from ctypes import Structure, byref, c_int, c_size_t, c_uint, c_ulonglong, sizeof

__all__ = ["open_below", "open_nofollow", "win32"]
`````

## PAIR 2
FILE: dirtywork/osfs.py
KIND: edit_file
old is lines 245-252 at the base; the nearest definition above the change is `_open_inside` (line 245). OLD has 8 lines, NEW has 7 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def _open_inside(full: Path, folder: Path) -> int:
    """A descriptor of the file that `_inside` found, reached part by part with no link followed:
    whoever can write to the folder could put a link there after `_inside` looked. A pipe put
    there does not make this wait."""
    root = folder.resolve()
    fd = os.open(root, os.O_RDONLY | os.O_DIRECTORY)
    for part in full.relative_to(root).parts:
        parent = fd
`````

NEW:
`````text
def open_below(folder, parts) -> int:
    """A descriptor to read the file `parts` below `folder`, with no symlink followed at any of
    them, where open_nofollow() looks at the last one only. A FIFO does not make it wait. POSIX
    only: Windows has no dir_fd."""
    fd = os.open(folder, os.O_RDONLY | os.O_DIRECTORY)
    for part in parts:
        parent = fd
`````

## PAIR 3
FILE: dirtywork/textfile.py
KIND: edit_file
old is lines 1-3 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
"""A task or feedback text read from a file, and its size limit (leaf module: imports nothing
from the package)."""
from __future__ import annotations
`````

NEW:
`````text
"""A task or feedback text read from a file, and its size limit (imports nothing from the
package but osfs)."""
from __future__ import annotations
`````

## PAIR 4
FILE: dirtywork/textfile.py
KIND: edit_file
old is lines 7-8 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from pathlib import Path
from dirtywork.osfs import _open_inside
`````

NEW:
`````text
from pathlib import Path

from .osfs import open_below
`````

## PAIR 5
FILE: dirtywork/textfile.py
KIND: edit_file
old is lines 27-30 at the base; the nearest definition above the change is `_inside` (line 17). OLD has 4 lines, NEW has 11 lines.

OLD:
`````text
    return full


def read_text_file(path, what: str, *, beside: Path | None = None, bounded: bool = False,
`````

NEW:
`````text
    return full


def _open_inside(full: Path, folder: Path) -> int:
    """A descriptor of the file that `_inside` found: whoever can write to the folder could put a
    link or a pipe there after `_inside` looked."""
    root = folder.resolve()
    return open_below(root, full.relative_to(root).parts)


def read_text_file(path, what: str, *, beside: Path | None = None, bounded: bool = False,
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_osfs.py tests/test_text_limits.py tests/test_batch_task_file.py` (expect `no failure`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~
