# Issue #237 and issue #238, second part: follow the later-run rule and say what is true

> Built on 2026-12-28 by dirtywork 0.14.1 with a local worker, one brief per run. Ledger: `docs/superpowers/bench/2026-12-28-issue-237-238-later-run-rule-ledger.md`. First part: `docs/superpowers/plans/2026-12-13-issue-237-238-unexported-run.md`. What the commands do now: `docs/operating.md`.

**Goal:** `runs clean`, `resume` and `runs export` agree about a Docker run with no finished export, and following what any of them prints leads to the work.

**Why a second part:** the first part was written before PR #236. That pull request gave `runs export` a rule for later runs in the same worktree. This part brings `runs clean` and `resume` onto the same rule, on top of main after PR #236.

**Rules:**

- One predicate, `no_finished_export`, and one helper, `worktree_state_and_later`, in `dirtywork/resume.py`; all three commands use them.
- While the volume exists, `resume` refuses and says how to get the work out. Without the volume it goes on only from files that a first run or a later run left there; for a later run it prints one warning line.
- `runs clean` without `--force` never removes a volume with no finished export. Every line that offers `--force` names what it would delete.
- A run whose worker never started is told apart by its transcript. `resume` and `runs export` refuse it and say how to go on: a new run, or `resume` of the earlier run. Its volume is kept like any other.
- Where the records do not prove whose files are in a place, the text says "may hold".
- A run left `running` takes the end that its transcript records, else `interrupted`. The export result then applies as for any other run.
- No text advises deleting something that can be the only copy without saying to look at it or move it first.

**Left for later:** a worktree with only its `.git` file after a finished export; `--branch-from` and `runs snapshot` of a resumed run with no finished export; once the worktree is gone, a plain `runs clean` still deletes the stash folders and a branch that has snapshot commits.

## The worker briefs, word for word

Each brief is the task text of one run. They build on each other in this order, and the full suite passes after each.

### Brief F01: tests: the clean and resume tests follow the merged stash texts

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F01 of 22. This brief: tests only: the tests that fail at the base now match what the code does: the pre-resume stash refusal has new words, and a test asks the real `runs export` whether it goes on; an outdated export refusal helper and its three tests are removed.

Touch ONLY these files: `tests/test_clean_keeps_unexported_volume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_clean_keeps_unexported_volume.py`, not `/work/tests/test_clean_keeps_unexported_volume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 14-15 at the base.

OLD:
`````text
from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _export_args
`````

NEW:
`````text
from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _docker_run_json, _export_args
`````

## PAIR 2
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 355-358 at the base; the nearest definition above the change is `test_clean_all_skips_only_the_unexported_run` (line 342).

OLD:
`````text
    assert rc == 1


@pytest.mark.parametrize("state", ["missing", "pristine", "prior", "stash-blocked", "occupied"])
`````

NEW:
`````text
    assert rc == 1


def export_goes_on(slug, monkeypatch):
    """Whether the real `runs export` accepts the worktree and the volume; it is stopped right after."""
    reached = []

    def stop(repo):
        reached.append(repo)
        raise RuntimeError("far enough")
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", stop)
    assert runs.cmd_export(_export_args(slug)) == 2
    return bool(reached)


@pytest.mark.parametrize("state", ["missing", "pristine", "prior", "stash-blocked", "occupied"])
`````

## PAIR 3
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 370-379 at the base; the nearest definition above the change is `test_the_first_text_is_printed_exactly_when_the_real_export_gets_past_the_worktree` (line 359). NEW is 7 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    out = capsys.readouterr().out.splitlines()
    fake.calls.clear()
    # The volume question ends the export: nothing after it may reach real docker.
    fake.script(["volume", "inspect"],
                _fail(b"[]\nError response from daemon: get dw-slug1-work: no such volume"))
    runs.cmd_export(_export_args("slug1"))
    capsys.readouterr()
    got_past = any(c[0][:2] == ["volume", "inspect"] for c in fake.calls)
    assert (_first("slug1", "n/a") in out) == got_past
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
`````

NEW:
`````text
    out = capsys.readouterr().out.splitlines()
    assert (_first("slug1", "n/a") in out) == export_goes_on("slug1", monkeypatch)
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
`````

## PAIR 4
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 14-15 at the base.

OLD:
`````text
from tests.docker_fakes import FakeDocker, _fail, _ok
from tests.test_export_lock_and_index import _env
`````

NEW:
`````text
from tests.docker_fakes import FakeDocker, _fail, _ok
from tests.test_clean_keeps_unexported_volume import export_goes_on
from tests.test_export_lock_and_index import _env
`````

## PAIR 5
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 149-151 at the base; the nearest definition above the change is `test_the_stash_refusal_of_the_preflight_still_comes_first` (line 147).

OLD:
`````text
    stash_dir_for(tmp_path / "wt", "s9").mkdir()
    assert "was interrupted and left its pre-resume stash" in _refusal(_prior(tmp_path))
    assert fake.calls == []
`````

NEW:
`````text
    stash_dir_for(tmp_path / "wt", "s9").mkdir()
    assert _refusal(_prior(tmp_path)).startswith("pre-resume stash with earlier content of ")
    assert fake.calls == []
`````

## PAIR 6
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 171-174 at the base; the nearest definition above the change is `test_export_first_is_only_said_when_the_real_export_gets_past_the_worktree` (line 171).

OLD:
`````text
def test_export_first_is_only_said_when_the_real_export_gets_past_the_worktree(
        tmp_path, monkeypatch, capsys, state, volume):
    prior = _seed(tmp_path, monkeypatch, state)
    fake = _docker(monkeypatch)
`````

NEW:
`````text
def test_export_first_is_only_said_when_the_real_export_gets_past_the_worktree(
        tmp_path, monkeypatch, state, volume):
    prior = _seed(tmp_path, monkeypatch, state)
    _docker(monkeypatch)
`````

## PAIR 7
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 184-191 at the base; the nearest definition above the change is `ask` (line 176). NEW is 5 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        said = str(e)
    fake.calls.clear()
    # The volume question ends the export: nothing after it may reach real docker.
    fake.script(["volume", "inspect"], _fail(REAL_ABSENT))
    runs.cmd_export(_export_args("s1"))
    capsys.readouterr()
    got_past = any(c[0][:2] == ["volume", "inspect"] for c in fake.calls)
    export_first = {"pristine": EXPORT_FIRST, "prior": _export_first_prior(tmp_path)}.get(state)
`````

NEW:
`````text
        said = str(e)
    got_past = export_goes_on("s1", monkeypatch)
    export_first = {"pristine": EXPORT_FIRST, "prior": _export_first_prior(tmp_path)}.get(state)
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 235-272 at the base; the nearest definition above the change is `broken` (line 231). NEW is 34 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        docker_cli.volume_exists("v")


def _export_error(wt, extra):
    return (f"error: worktree {wt} is not empty (it holds more than the .git file); "
            f"the export refuses to overwrite work already on disk{extra}\n")


SENTENCES = (". Run 'slug2' has resumed this run since, so the worktree may hold that run's work. "
             "If docker volume dw-slug1-work still exists, it holds the work of 'slug1': move what is "
             "in the worktree somewhere else, leave only the .git file there, then run this command again")


@pytest.mark.parametrize("over", [{}, {"export_status": "n/a"}, {"export_status": "export_failed: x"}])
def test_export_refusal_names_the_resume_when_it_is_not_ok(tmp_path, repo, monkeypatch, capsys, over):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, resumed_by="slug2", **over)
    (wt / "by-resume.txt").write_text("x")
    calls.clear()
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _export_error(wt, SENTENCES)
    assert calls == []


def test_export_refusal_is_unchanged_when_the_export_is_ok(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, resumed_by="slug2", export_status="ok")
    (wt / "stray.txt").write_text("x")
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _export_error(wt, "")


def test_export_refusal_without_resumed_by_is_unchanged(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch)
    (wt / "stray.txt").write_text("x")
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _export_error(wt, "")


def test_export_prints_the_old_text_for_an_absent_volume(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
        docker_cli.volume_exists("v")


def test_export_prints_the_old_text_for_an_absent_volume(tmp_path, repo, monkeypatch, capsys):
`````

## PAIR 9
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 347-350 at the base; the nearest definition above the change is `test_following_the_advice_for_a_resume_needs_the_stash_deleted` (line 336). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        check_resumable(reload(), volume_exists=ask)
    assert str(e.value).startswith("an earlier resume of this run was interrupted and left its pre-resume "
                                   f"stash at {stash}")
    shutil.rmtree(stash)
`````

NEW:
`````text
        check_resumable(reload(), volume_exists=ask)
    assert str(e.value).startswith("pre-resume stash with earlier content of ")
    shutil.rmtree(stash)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py tests/test_resume_refuses_unexported_run.py` (expect `84 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F02: runs clean takes a later run in the worktree into account

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F02 of 22. Brief F01 is already in this tree. This brief: `runs clean` takes a later run in the worktree into account when it says what to do about a volume it keeps; four export tests in the resume test file are removed. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_keeps_unexported_volume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1354-1356 at the base; the nearest definition above the change is `_keep_volume_why` (line 1346).

OLD:
`````text
        try:
            state = export_worktree_state(data, slug)
        except OSError:
`````

NEW:
`````text
        try:
            state = export_worktree_state(data, slug, later_run_in_worktree(rundir.RUNS_DIR, data, slug))
        except OSError:
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1359-1363 at the base; the nearest definition above the change is `_keep_volume_why` (line 1346).

OLD:
`````text
        return f"{head} -- run 'dirtywork runs export {slug}' first"
    if state == "occupied" and not data.get("resumed_by"):  # else the files may be a later run's
        return (f"{head}, but 'dirtywork runs export {slug}' would refuse because the worktree is "
                f"not empty -- if the work is already in the worktree, remove the volume with "
                f"'docker volume rm {data['volume']}'")
`````

NEW:
`````text
        return f"{head} -- run 'dirtywork runs export {slug}' first"
    if state == "occupied":
        return (f"{head}, but 'dirtywork runs export {slug}' would refuse because the worktree is "
                f"not empty -- if all of the work is already in the worktree, remove the volume with "
                f"'docker volume rm {data['volume']}'")
`````

## PAIR 3
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 80-82 at the base; the nearest definition above the change is `_t2` (line 79).

OLD:
`````text
    return (f"{_head(slug, status)}, but 'dirtywork runs export {slug}' would refuse "
            f"because the worktree is not empty -- if the work is already in the worktree, "
            f"remove the volume with 'docker volume rm dw-{slug}-work'")
`````

NEW:
`````text
    return (f"{_head(slug, status)}, but 'dirtywork runs export {slug}' would refuse "
            f"because the worktree is not empty -- if all of the work is already in the worktree, "
            f"remove the volume with 'docker volume rm dw-{slug}-work'")
`````

## PAIR 4
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 370-374 at the base; the nearest definition above the change is `stop` (line 362).

OLD:
`````text
@pytest.mark.parametrize("state", ["missing", "pristine", "prior", "stash-blocked", "occupied"])
def test_the_first_text_is_printed_exactly_when_the_real_export_gets_past_the_worktree(
        tmp_path, repo, monkeypatch, capsys, state):
    extra = {"resumed_from": "old"} if state in ("prior", "stash-blocked") else {}
    if state == "missing":
`````

NEW:
`````text
# later-run: a run that shares the worktree and started later, with no `resumed_by` naming it
@pytest.mark.parametrize("state", ["missing", "pristine", "prior", "stash-blocked", "occupied", "later-run",
                                   "pristine-later"])
def test_the_first_text_is_printed_exactly_when_the_real_export_goes_on(
        tmp_path, repo, monkeypatch, capsys, state):
    extra = {"resumed_from": "old"} if state in ("prior", "stash-blocked", "later-run") else {}
    if state == "missing":
`````

## PAIR 5
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 376-378 at the base; the nearest definition above the change is `test_the_first_text_is_printed_exactly_when_the_real_export_gets_past_the_worktree` (line 371).

OLD:
`````text
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", **extra)
    if state in ("prior", "stash-blocked", "occupied"):
        (wt / "work.txt").write_text("x")
`````

NEW:
`````text
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", **extra)
    if state in ("prior", "stash-blocked", "occupied", "later-run"):
        (wt / "work.txt").write_text("x")
`````

## PAIR 6
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 380-381 at the base; the nearest definition above the change is `test_the_first_text_is_printed_exactly_when_the_real_export_gets_past_the_worktree` (line 371).

OLD:
`````text
        stash_dir_for(wt, "slug1").mkdir()
    runs.cmd_clean(_args("slug1"))
`````

NEW:
`````text
        stash_dir_for(wt, "slug1").mkdir()
    if state in ("later-run", "pristine-later"):
        _docker_run_json(tmp_path / "runs", "newer", repo, wt, started="2026-01-02T00:00:00+00:00")
    runs.cmd_clean(_args("slug1"))
`````

## PAIR 7
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 384-385 at the base; the nearest definition above the change is `test_the_first_text_is_printed_exactly_when_the_real_export_gets_past_the_worktree` (line 371).

OLD:
`````text
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state in ("missing", "stash-blocked"))
`````

NEW:
`````text
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state in ("missing", "stash-blocked", "later-run"))
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 231-268 at the base; the nearest definition above the change is `broken` (line 227). NEW is 34 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        docker_cli.volume_exists("v")


def test_export_prints_the_old_text_for_an_absent_volume(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda argv, timeout=None: FakeCaptured(
                            1, b"[]\nError response from daemon: get dw-slug1-work: no such volume"))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == ("error: volume 'dw-slug1-work' does not exist -- nothing to export "
                                       "(it may already have been removed by 'runs clean')\n")


def test_export_says_when_docker_cannot_be_asked(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1, DOWN.encode()))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == f"error: cannot query docker: {DOWN}\n"


def test_export_with_an_empty_answer_says_it_cannot_query_docker(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1, b""))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: docker volume inspect dw-slug1-work failed\n"


def test_export_reads_a_missing_docker_binary_as_before(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)

    def nobin(argv, timeout=None):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(runs.docker_cli, "run", nobin)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: docker\n"


def _real_worktree(repo, slug):
`````

NEW:
`````text
        docker_cli.volume_exists("v")


def _real_worktree(repo, slug):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py tests/test_resume_refuses_unexported_run.py` (expect `82 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F03: resume refusal texts for a run with no finished export

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F03 of 22. Briefs F01 to F02 are already in this tree. This brief: `resume` of a run with no finished export: the refusal texts are true (the work may still be in the volume; move the stash folder to a place you keep; do not delete what is in the worktree). The tests change with it.

Touch ONLY these files: `dirtywork/resume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 307-309 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
    if exists:
        head = f"run {slug} has no finished export: its work is still in docker volume {volume}"
        first = f"Run 'dirtywork runs export {slug}' first"
`````

NEW:
`````text
    if exists:
        head = f"run {slug} has no finished export: its work may still be in docker volume {volume}"
        first = f"Run 'dirtywork runs export {slug}' first"
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 313-317 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
        stash = stash_dir_for(Path(prior["worktree"]), slug)
        raise ResumeError(f"{head}. {first}; it keeps the worktree's present content in {stash}, and "
                          f"resume refuses until that folder is deleted (check the export before you "
                          f"delete it)")
    gone = f"run {slug} has no finished export and its docker volume {volume} does not exist, so "
`````

NEW:
`````text
        stash = stash_dir_for(Path(prior["worktree"]), slug)
        raise ResumeError(f"{head}. {first}: it moves what is in the worktree now to {stash}. Compare "
                          f"that folder with the export, then move it to a place you keep, outside "
                          f"{stash.parent}, before you resume")
    gone = f"run {slug} has no finished export and its docker volume {volume} does not exist, so "
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 320-322 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
                          f"file. Start a new run instead")
    raise ResumeError(f"{gone}nothing of its own is left to resume. Resume run {prior['resumed_from']}, "
                      f"which it was resumed from, if that run still exists, or start a new run")
`````

NEW:
`````text
                          f"file. Start a new run instead")
    raise ResumeError(f"{gone}it cannot be exported. Do not delete what is in worktree {prior['worktree']}: "
                      f"it may be the only full copy of a run's work. To go on from it, resume run "
                      f"{prior['resumed_from']}, which {slug} was resumed from, if that run still exists, or "
                      f"start a new run with --branch-from @{slug}")
`````

## PAIR 4
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 4-6 at the base.

OLD:
`````text
import itertools
import shutil
import subprocess
`````

NEW:
`````text
import itertools
import subprocess
from types import SimpleNamespace
`````

## PAIR 5
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 10-12 at the base.

OLD:
`````text
from dirtywork import resume, rundir, runs
from dirtywork.resume import ResumeError, check_resumable, stash_dir_for
from dirtywork.sandbox import docker_cli
`````

NEW:
`````text
from dirtywork import __main__ as main
from dirtywork import resume, rundir, runs
from dirtywork.resume import ResumeError, check_resumable, load_prior_run, stash_dir_for
from dirtywork.sandbox import docker_cli
`````

## PAIR 6
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 15-16 at the base.

OLD:
`````text
from tests.test_clean_keeps_unexported_volume import export_goes_on
from tests.test_export_lock_and_index import _env
`````

NEW:
`````text
from tests.test_clean_keeps_unexported_volume import export_goes_on
from tests.test_export_finishes_interrupted_resume import _day
from tests.test_export_lock_and_index import _env
`````

## PAIR 7
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 17-18 at the base.

OLD:
`````text
from tests.test_resume import _prior as _base_prior
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401
`````

NEW:
`````text
from tests.test_resume import _prior as _base_prior
from tests.test_runs import FakeCaptured, _docker_run_json, _export_args, repo  # noqa: F401
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 20-23 at the base.

OLD:
`````text
DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"
EXPORT_FIRST = ("run s1 has no finished export: its work is still in docker volume dw-s1-work, not in the "
                "worktree. Run 'dirtywork runs export s1' first, then resume")
NO_DOCKER = ("run s1 has no finished export, and docker cannot be asked whether its volume dw-s1-work "
`````

NEW:
`````text
DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"


HEAD = "run s1 has no finished export: its work may still be in docker volume dw-s1-work"
EXPORT_FIRST = f"{HEAD}, not in the worktree. Run 'dirtywork runs export s1' first, then resume"
NO_DOCKER = ("run s1 has no finished export, and docker cannot be asked whether its volume dw-s1-work "
`````

## PAIR 9
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 27-31 at the base. NEW is 3 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
                     "Start a new run instead")
GONE = ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so nothing of its "
        "own is left to resume. Resume run s0, which it was resumed from, if that run still exists, "
        "or start a new run")
REAL_ABSENT = b"[]\nError response from daemon: get dw-s1-work: no such volume"
`````

NEW:
`````text
                     "Start a new run instead")
REAL_ABSENT = b"[]\nError response from daemon: get dw-s1-work: no such volume"
`````

## PAIR 10
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 36-40 at the base; the nearest definition above the change is `_export_first_prior` (line 36).

OLD:
`````text
def _export_first_prior(tmp_path):
    return ("run s1 has no finished export: its work is still in docker volume dw-s1-work. "
            "Run 'dirtywork runs export s1' first; it keeps the worktree's present content in "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}, and resume refuses until that folder is deleted "
            "(check the export before you delete it)")
`````

NEW:
`````text
def _export_first_prior(tmp_path):
    return (f"{HEAD}. Run 'dirtywork runs export s1' first: it moves what is in the worktree now to "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}. Compare that folder with the export, then move it to a "
            f"place you keep, outside {tmp_path}, before you resume")


def _gone(tmp_path):
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so it cannot be "
            f"exported. Do not delete what is in worktree {tmp_path / 'wt'}: it may be the only full copy of a "
            "run's work. To go on from it, resume run s0, which s1 was resumed from, if that run still exists, "
            "or start a new run with --branch-from @s1")
`````

## PAIR 11
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 44-46 at the base; the nearest definition above the change is `_prior` (line 43).

OLD:
`````text
    """A Docker run whose worktree holds only the .git file; `over` edits run.json."""
    prior = _base_prior(tmp_path, sandbox="docker", volume="dw-s1-work", export_status="n/a")
    prior.update(over)
`````

NEW:
`````text
    """A Docker run whose worktree holds only the .git file; `over` edits run.json."""
    prior = _base_prior(tmp_path, sandbox="docker", volume="dw-s1-work", export_status="n/a",
                        run_dir=str(tmp_path / "runs" / "s1"))
    prior.update(over)
`````

## PAIR 12
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 96-97 at the base; the nearest definition above the change is `test_no_volume_and_a_prior_export_in_the_worktree_is_refused` (line 93).

OLD:
`````text
    _fill(tmp_path)
    assert _refusal(prior) == GONE
`````

NEW:
`````text
    _fill(tmp_path)
    assert _refusal(prior) == _gone(tmp_path)
`````

## PAIR 13
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 248-249 at the base; the nearest definition above the change is `export_fn` (line 243).

OLD:
`````text
        (wt / "old.txt").write_text("earlier run")
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch, export_fn, wt=wt, export_status="n/a",
`````

NEW:
`````text
        (wt / "old.txt").write_text("earlier run")
    over = {"branch": "dirtywork/slug1", "task": "t", "model": "m", **over}
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch, export_fn, wt=wt, export_status="n/a",
`````

## PAIR 14
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 250-251 at the base; the nearest definition above the change is `export_fn` (line 243).

OLD:
`````text
                             status="max_turns", **over)
    return wt, run_dir, (lambda: rundir.read_run_json(run_dir)), calls
`````

NEW:
`````text
                             status="max_turns", **over)
    return wt, run_dir, (lambda: load_prior_run(run_dir)), calls
`````

## PAIR 15
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 264-278 at the base; the nearest definition above the change is `test_following_the_advice_for_a_resume_needs_the_stash_deleted` (line 264).

OLD:
`````text
def test_following_the_advice_for_a_resume_needs_the_stash_deleted(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, resumed_from="slug0")
    ask = lambda name: True  # noqa: E731
    stash = stash_dir_for(wt, "slug1")
    with pytest.raises(ResumeError) as e:
        check_resumable(reload(), volume_exists=ask)
    assert str(e.value).endswith(f"keeps the worktree's present content in {stash}, and resume refuses "
                                 f"until that folder is deleted (check the export before you delete it)")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (stash / "old.txt").read_text() == "earlier run"
    with pytest.raises(ResumeError) as e:
        check_resumable(reload(), volume_exists=ask)
    assert str(e.value).startswith("pre-resume stash with earlier content of ")
    shutil.rmtree(stash)
    assert check_resumable(reload(), volume_exists=ask) is None
`````

NEW:
`````text
def test_following_the_advice_for_a_resume_ends_with_both_copies_kept(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, resumed_from="slug0")
    stash, kept = stash_dir_for(wt, "slug1"), tmp_path / "kept"
    with pytest.raises(ResumeError) as e:
        check_resumable(reload())
    assert str(e.value).endswith(f"it moves what is in the worktree now to {stash}. Compare that folder with "
                                 f"the export, then move it to a place you keep, outside {wt.parent}, before "
                                 f"you resume")
    assert runs.cmd_export(_export_args("slug1")) == 0
    with pytest.raises(ResumeError, match="pre-resume stash with earlier content"):
        check_resumable(reload())
    stash.rename(kept)
    assert check_resumable(reload()) is None
    assert (kept / "old.txt").read_text() == "earlier run" and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
    """slug0's export finished but was not recorded, slug1 resumed it and failed; both volumes are gone."""
    wt, run_dir, reload, calls = _export_then_reload(
        tmp_path, repo, monkeypatch, resumed_from="slug0", started=_day(2),
        volume_reply=FakeCaptured(1, REAL_ABSENT))
    slug0 = _docker_run_json(tmp_path / "runs", "slug0", repo, wt, started=_day(1), resumed_by="slug1",
                             branch="dirtywork/slug1", task="t", model="m")
    with pytest.raises(ResumeError) as e:
        check_resumable(reload())
    assert "resume run slug0, which slug1 was resumed from" in str(e.value)
    assert check_resumable(load_prior_run(slug0)) is None  # and not "resume slug1 instead"
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
    monkeypatch.setattr(main, "RUNS_DIR", tmp_path / "runs")
    assert main._resolve_branch_from(SimpleNamespace(branch_from="@slug1")) == ("dirtywork/slug1", "slug1")
    show = subprocess.run(["git", "-C", str(repo), "show", "dirtywork/slug1:old.txt"], capture_output=True)
    assert show.stdout == b"earlier run"
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume_refuses_unexported_run.py` (expect `44 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F04: resume asks Docker also when a later run came into the worktree

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F04 of 22. Briefs F01 to F03 are already in this tree. This brief: `resume` of a run with no finished export asks Docker also when a later run came into the worktree. The tests change with it.

Touch ONLY these files: `dirtywork/resume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 289-291 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export
    is left to `runs export` in the states that command accepts; `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
`````

NEW:
`````text
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export
    is left to `runs export` in the states that command accepts, and while its volume exists also
    when a later run came into the worktree; `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 296-301 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
    try:
        state = export_worktree_state(prior, slug)
    except OSError as e:
        raise ResumeError(f"cannot read worktree {prior.get('worktree', '')}: {e}")
    if state not in EXPORT_ACCEPTS:
        return
`````

NEW:
`````text
    try:
        later = later_run_in_worktree(Path(prior["run_dir"]).parent, prior, slug)
        state = export_worktree_state(prior, slug, later)
    except OSError as e:
        raise ResumeError(f"cannot check worktree {prior['worktree']}: {e}")
    if state not in (*EXPORT_ACCEPTS, "later-run"):
        return
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 311-312 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
            raise ResumeError(f"{head}, not in the worktree. {first}, then resume")
        # prior: the export parks the present content in this folder, and the preflight refuses on it
`````

NEW:
`````text
            raise ResumeError(f"{head}, not in the worktree. {first}, then resume")
        if state == "later-run":
            raise ResumeError(f"{head}, and the files in the worktree may be the work of run {later}. "
                              f"{first}: it says what to move out of the worktree")
        # prior: the export parks the present content in this folder, and the preflight refuses on it
`````

## PAIR 4
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 316-317 at the base; the nearest definition above the change is `check_resumable` (line 288).

OLD:
`````text
                          f"{stash.parent}, before you resume")
    gone = f"run {slug} has no finished export and its docker volume {volume} does not exist, so "
`````

NEW:
`````text
                          f"{stash.parent}, before you resume")
    if state == "later-run":
        return  # nothing to export: go on from the later run's files, as after a finished export
    gone = f"run {slug} has no finished export and its docker volume {volume} does not exist, so "
`````

## PAIR 5
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 16-18 at the base.

OLD:
`````text
from tests.test_clean_keeps_unexported_volume import export_goes_on
from tests.test_export_finishes_interrupted_resume import _day
from tests.test_export_lock_and_index import _env
`````

NEW:
`````text
from tests.test_clean_keeps_unexported_volume import export_goes_on
from tests.test_export_finishes_interrupted_resume import LATER_RUNS, _day, _move_out, move_out_text
from tests.test_export_lock_and_index import _env
`````

## PAIR 6
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 40-43 at the base; the nearest definition above the change is `_export_first_prior` (line 37).

OLD:
`````text
            f"place you keep, outside {tmp_path}, before you resume")


def _gone(tmp_path):
`````

NEW:
`````text
            f"place you keep, outside {tmp_path}, before you resume")


def _export_first_later(later):
    return (f"{HEAD}, and the files in the worktree may be the work of run {later}. Run 'dirtywork runs "
            f"export s1' first: it says what to move out of the worktree")


def _gone(tmp_path):
`````

## PAIR 7
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 129-133 at the base; the nearest definition above the change is `test_an_unreadable_worktree_is_a_resume_error` (line 129).

OLD:
`````text
def test_an_unreadable_worktree_is_a_resume_error(tmp_path, monkeypatch):
    def boom(run, slug):
        raise OSError("denied")
    monkeypatch.setattr(resume, "export_worktree_state", boom)
    assert _refusal(_prior(tmp_path)) == f"cannot read worktree {tmp_path / 'wt'}: denied"
`````

NEW:
`````text
def test_an_unreadable_worktree_is_a_resume_error(tmp_path, monkeypatch):
    def boom(*args):
        raise OSError("denied")
    for step in ("later_run_in_worktree", "export_worktree_state"):
        with monkeypatch.context() as m:
            m.setattr(resume, step, boom)
            assert _refusal(_prior(tmp_path)) == f"cannot check worktree {tmp_path / 'wt'}: denied"
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 149-150 at the base; the nearest definition above the change is `never` (line 149).

OLD:
`````text
    def never(run, slug):
        raise AssertionError("the worktree must not be listed")
`````

NEW:
`````text
    def never(*args):
        raise AssertionError("the worktree must not be listed")
`````

## PAIR 9
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 165-169 at the base; the nearest definition above the change is `_seed` (line 163).

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    extra = {"resumed_from": "s0"} if state in ("prior", "stash-blocked") else {}
    prior = _prior(tmp_path, **extra)
    if state != "pristine":
        _fill(tmp_path)
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    extra = {"resumed_from": "s0"} if state in ("prior", "stash-blocked", "later-run") else {}
    prior = _prior(tmp_path, **extra)
    if state in ("later-run", "pristine-later"):
        _docker_run_json(tmp_path / "runs", "s2", tmp_path / "repo", tmp_path / "wt", started=_day(2))
    if not state.startswith("pristine"):
        _fill(tmp_path)
`````

## PAIR 10
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 178-181 at the base; the nearest definition above the change is `_seed` (line 163).

OLD:
`````text
@pytest.mark.parametrize("state,volume", list(itertools.product(
    ["pristine", "prior", "occupied", "stash-blocked"], ["exists", "absent", "error"])))
def test_export_first_is_only_said_when_the_real_export_gets_past_the_worktree(
        tmp_path, monkeypatch, state, volume):
`````

NEW:
`````text
@pytest.mark.parametrize("state,volume", list(itertools.product(
    ["pristine", "pristine-later", "prior", "occupied", "stash-blocked", "later-run"],
    ["exists", "absent", "error"])))
def test_resume_says_export_first_exactly_when_the_real_export_goes_on(
        tmp_path, monkeypatch, state, volume):
`````

## PAIR 11
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 193-202 at the base; the nearest definition above the change is `ask` (line 185).

OLD:
`````text
        said = str(e)
    got_past = export_goes_on("s1", monkeypatch)
    export_first = {"pristine": EXPORT_FIRST, "prior": _export_first_prior(tmp_path)}.get(state)
    if said in (EXPORT_FIRST, _export_first_prior(tmp_path)):
        assert got_past
    if state in ("occupied", "stash-blocked"):
        assert said not in (EXPORT_FIRST, _export_first_prior(tmp_path)) and not got_past
    else:
        assert got_past
        assert (said == export_first) == (volume == "exists")
`````

NEW:
`````text
        said = str(e)
    assert (said in (EXPORT_FIRST, _export_first_prior(tmp_path))) == (
        volume == "exists" and export_goes_on("s1", monkeypatch))
    assert (said == _export_first_later("s2")) == (volume == "exists" and state == "later-run")


@pytest.mark.parametrize("own,others,later", LATER_RUNS.values(), ids=LATER_RUNS)
def test_a_later_run_in_the_worktree(tmp_path, monkeypatch, own, others, later):
    prior = _prior(tmp_path, started=_day(2), **own)
    for slug, day, over in others:
        _docker_run_json(tmp_path / "runs", slug, tmp_path / "repo", tmp_path / "wt", started=_day(day), **over)
    _fill(tmp_path)
    _docker(monkeypatch)
    assert _refusal(prior) == _export_first_later(later)
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode()))
    assert _refusal(prior) == NO_DOCKER.replace("docker is asleep", DOWN)
    # Without a volume there is nothing to export: the resume goes on from the files that are there.
    _docker(monkeypatch, _fail(REAL_ABSENT))
    assert check_resumable(prior) is None
`````

## PAIR 12
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 286-289 at the base; the nearest definition above the change is `test_following_the_advice_for_a_resume_ends_with_both_copies_kept` (line 273).

OLD:
`````text
    assert (kept / "old.txt").read_text() == "earlier run" and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
`````

NEW:
`````text
    assert (kept / "old.txt").read_text() == "earlier run" and (wt / "new.txt").read_text() == "exported"


def test_following_the_advice_after_a_later_run_ends_with_both_copies_kept(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, resumed_by="slug2")
    (wt / "later.txt").write_text("later run")
    with pytest.raises(ResumeError, match="export slug1' first: it says what to move out of the worktree"):
        check_resumable(reload())
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert move_out_text() in capsys.readouterr().err
    _move_out(wt, tmp_path / "kept")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert check_resumable(reload()) is None
    assert (tmp_path / "kept" / "later.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume_refuses_unexported_run.py` (expect `60 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F05: one home for no_finished_export and worktree_state_and_later

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F05 of 22. Briefs F01 to F04 are already in this tree. This brief: one home for two rules: no_finished_export and worktree_state_and_later in resume.py, used by runs.py. The tests change with it.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/runs.py`, `tests/test_export_worktree_state.py`, `tests/test_resume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 63-66 at the base; the nearest definition above the change is `_run_json_or_none` (line 57).

OLD:
`````text
    return data if isinstance(data, dict) else None


def later_run_in_worktree(runs_dir: Path, run: dict, slug: str) -> str | None:
`````

NEW:
`````text
    return data if isinstance(data, dict) else None


def no_finished_export(run: dict) -> bool:
    """A Docker run whose export never finished: its volume may hold the only copy of its work."""
    return bool(run.get("volume")) and run.get("export_status") != "ok"


def later_run_in_worktree(runs_dir: Path, run: dict, slug: str) -> str | None:
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 94-96 at the base; the nearest definition above the change is `export_worktree_state` (line 84).

OLD:
`````text
        return "pristine"
    if run.get("export_status") != "ok":
        if later:
`````

NEW:
`````text
        return "pristine"
    if no_finished_export(run):
        if later:
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 100-103 at the base; the nearest definition above the change is `export_worktree_state` (line 84).

OLD:
`````text
    return "occupied"


def find_stashes(worktree: Path) -> list:
`````

NEW:
`````text
    return "occupied"


def worktree_state_and_later(runs_dir: Path, run: dict, slug: str) -> tuple[str, str | None]:
    """(export_worktree_state, later_run_in_worktree) of run `slug`: the state is only right when it is
    told about the later run, so both are asked here. Raises OSError as export_worktree_state does."""
    later = later_run_in_worktree(runs_dir, run, slug)
    return export_worktree_state(run, slug, later), later


def find_stashes(worktree: Path) -> list:
`````

## PAIR 4
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 252-254 at the base; the nearest definition above the change is `_stash_refusal` (line 245).

OLD:
`````text
        run = _run_json_or_none(Path(prior["run_dir"]).parent / slug) if prior.get("run_dir") else None
        if run is not None and run.get("export_status") != "ok":
            text += (f"Run `dirtywork runs export {slug}` first: if its docker volume still exists, "
`````

NEW:
`````text
        run = _run_json_or_none(Path(prior["run_dir"]).parent / slug) if prior.get("run_dir") else None
        if run is not None and no_finished_export(run):
            text += (f"Run `dirtywork runs export {slug}` first: if its docker volume still exists, "
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 26-30 at the base.

OLD:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, export_worktree_state,
                     find_stashes, finish_by_hand_note, later_run_in_worktree, load_prior_run,
                     pid_alive, preflight_run_worktree, stash_dir_for, worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
                     load_prior_run, no_finished_export, pid_alive, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo, worktree_state_and_later)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 780-783 at the base; the nearest definition above the change is `_export_locked` (line 772). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    try:
        later = later_run_in_worktree(rundir.RUNS_DIR, data, args.slug)
        state = export_worktree_state(data, args.slug, later)
    except OSError as e:
`````

NEW:
`````text
    try:
        state, later = worktree_state_and_later(rundir.RUNS_DIR, data, args.slug)
    except OSError as e:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1038-1040 at the base; the nearest definition above the change is `_staleness` (line 1027).

OLD:
`````text
        return True, None
    if _unexported(data):
        return False, ("status is 'running' with a dead host process; if docker volume "
`````

NEW:
`````text
        return True, None
    if no_finished_export(data):
        return False, ("status is 'running' with a dead host process; if docker volume "
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1330-1337 at the base; the nearest definition above the change is `_clean_run_dir` (line 1312). NEW is 4 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
_FORCE_SKIPS = "skips the check that keeps a volume with no finished export"


def _unexported(data: dict) -> bool:
    return bool(data.get("volume")) and data.get("export_status") != "ok"


def _kept_run_dir(run_dir: Path, guarded: bool) -> tuple:
`````

NEW:
`````text
_FORCE_SKIPS = "skips the check that keeps a volume with no finished export"


def _kept_run_dir(run_dir: Path, guarded: bool) -> tuple:
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1354-1356 at the base; the nearest definition above the change is `_keep_volume_why` (line 1346).

OLD:
`````text
        try:
            state = export_worktree_state(data, slug, later_run_in_worktree(rundir.RUNS_DIR, data, slug))
        except OSError:
`````

NEW:
`````text
        try:
            state, _ = worktree_state_and_later(rundir.RUNS_DIR, data, slug)
        except OSError:
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1387-1389 at the base; the nearest definition above the change is `_clean_one` (line 1368).

OLD:
`````text
        _clean_docker_resource("container", data["container"], repo, slug, log)
    guarded = _unexported(data) and not force
    if data.get("volume"):
`````

NEW:
`````text
        _clean_docker_resource("container", data["container"], repo, slug, log)
    guarded = no_finished_export(data) and not force
    if data.get("volume"):
`````

## PAIR 11
FILE: tests/test_export_worktree_state.py
KIND: edit_file
old is lines 14-16 at the base; the nearest definition above the change is `_run` (line 14).

OLD:
`````text
def _run(wt, **over):
    data = {"worktree": str(wt)}
    data.update(over)
`````

NEW:
`````text
def _run(wt, **over):
    data = {"worktree": str(wt), "volume": "dw-slug1-work"}
    data.update(over)
`````

## PAIR 12
FILE: tests/test_resume.py
KIND: edit_file
old is lines 315-316 at the base; the nearest definition above the change is `_stash_from` (line 303).

OLD:
`````text
                  "complete work. ")
FAILED = '{"export_status": "export_failed: x"}'
`````

NEW:
`````text
                  "complete work. ")
FAILED = '{"volume": "dw-a-work", "export_status": "export_failed: x"}'
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_worktree_state.py tests/test_resume.py` (expect `75 passed, 1 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F06: status of a run left running after export

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F06 of 22. Briefs F01 to F05 are already in this tree. This brief: after an export a run left running is interrupted; `runs clean` says that a gone worktree leaves only the volume; the export container's name gets one function. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `dirtywork/sandbox/docker_args.py`, `dirtywork/sandbox/export.py`, `tests/test_clean_keeps_unexported_volume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 203-207 at the base; the nearest definition above the change is `_export_status_update` (line 200).

OLD:
`````text
    run left marked 'running' by a crash). A run that ended `budget_exceeded` or
    `timeout` keeps that status — the export is not why it ended."""
    if export_status == "ok":
        return "completed" if previous in (None, "", "running", "export_failed") else previous
    return "export_failed" if previous in (None, "", "running", "completed") else previous
`````

NEW:
`````text
    run left marked 'running' by a crash). A run that ended `budget_exceeded` or
    `timeout` keeps that status — the export is not why it ended. A run left
    'running' did not end by itself, so a good export makes it 'interrupted'."""
    if export_status == "ok":
        if previous == "running":
            return "interrupted"
        return "completed" if previous in (None, "", "export_failed") else previous
    return "export_failed" if previous in (None, "", "running", "completed") else previous
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 812-814 at the base; the nearest definition above the change is `_export_locked` (line 772).

OLD:
`````text
                                   max_worktree_files=args.max_worktree_files)
    leftover = f"{docker_args.container_name(args.slug)}-export"
    clean_log: list = []
`````

NEW:
`````text
                                   max_worktree_files=args.max_worktree_files)
    leftover = docker_args.export_container_name(args.slug)
    clean_log: list = []
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1358-1359 at the base; the nearest definition above the change is `_keep_volume_why` (line 1341).

OLD:
`````text
                f"'docker volume rm {data['volume']}'")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
`````

NEW:
`````text
                f"'docker volume rm {data['volume']}'")
    if state == "missing":
        return (f"{head}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to export "
                f"into; the volume can be read by hand, as the operating guide (docs/operating.md) describes")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
`````

## PAIR 4
FILE: dirtywork/sandbox/docker_args.py
KIND: edit_file
old is lines 61-64 at the base; the nearest definition above the change is `volume_name` (line 60).

OLD:
`````text
    return f"dw-{slug}-work"


def pin_for(image: str) -> str | None:
`````

NEW:
`````text
    return f"dw-{slug}-work"


def export_container_name(slug: str) -> str:
    return f"{container_name(slug)}-export"


def pin_for(image: str) -> str | None:
`````

## PAIR 5
FILE: dirtywork/sandbox/docker_args.py
KIND: edit_file
old is lines 190-192 at the base; the nearest definition above the change is `export_create_argv` (line 181).

OLD:
`````text
    runs here."""
    name = f"{container_name(slug)}-export"
    return [
`````

NEW:
`````text
    runs here."""
    name = export_container_name(slug)
    return [
`````

## PAIR 6
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is line 351 at the base; the nearest definition above the change is `export_run` (line 327).

OLD:
`````text
    name = f"{docker_args.container_name(slug)}-export"
`````

NEW:
`````text
    name = docker_args.export_container_name(slug)
`````

## PAIR 7
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 82-85 at the base; the nearest definition above the change is `_t2` (line 79).

OLD:
`````text
            f"remove the volume with 'docker volume rm dw-{slug}-work'")


def _t3(slug, status):
`````

NEW:
`````text
            f"remove the volume with 'docker volume rm dw-{slug}-work'")


def _t4(slug, status):
    return (f"{_head(slug, status)}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to "
            f"export into; the volume can be read by hand, as the operating guide (docs/operating.md) "
            f"describes")


def _t3(slug, status):
`````

## PAIR 8
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 178-179 at the base; the nearest definition above the change is `test_missing_worktree_gets_the_third_text` (line 178).

OLD:
`````text
def test_missing_worktree_gets_the_third_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
`````

NEW:
`````text
def test_missing_worktree_says_it_is_gone_and_the_volume_can_be_read_by_hand(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 180-185 at the base; the nearest definition above the change is `test_missing_worktree_gets_the_third_text` (line 178).

OLD:
`````text
                               worktree=str(tmp_path / "gone"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _third("slug1", "n/a") in out
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
`````

NEW:
`````text
                               worktree=str(tmp_path / "gone"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _skip(_t4("slug1", "n/a")) in out
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
`````

## PAIR 10
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 206-211 at the base; the nearest definition above the change is `test_no_worktree_recorded_gets_the_third_text` (line 200).

OLD:
`````text
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
    assert run_dir.exists() and rc == 1


def test_force_removes_the_unexported_volume(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
    assert run_dir.exists() and rc == 1


def test_a_volume_with_another_runs_labels_is_not_called_this_runs_only_copy(tmp_path, repo, monkeypatch,
                                                                             capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], _ok(b"other\tother"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert "skip-volume: 'dw-slug1-work': labels do not match this run -- never touching it" in out
    assert not any("only copy of the work" in line for line in out)
    assert _volume_rms(fake) == [] and rc == 1


def test_force_removes_the_unexported_volume(tmp_path, repo, monkeypatch, capsys):
`````

## PAIR 11
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 302-304 at the base; the nearest definition above the change is `test_force_with_a_skip_prints_the_old_line` (line 291).

OLD:
`````text
    ("pristine", _t1), ("prior", _t1), ("occupied", _t2), ("occupied-resumed", _t3),
    ("stash-blocked", _t3), ("missing", _t3), ("none", _t3)])
def test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text(
`````

NEW:
`````text
    ("pristine", _t1), ("prior", _t1), ("occupied", _t2), ("occupied-resumed", _t3),
    ("stash-blocked", _t3), ("missing", _t4), ("none", _t3)])
def test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text(
`````

## PAIR 12
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 388-389 at the base; the nearest definition above the change is `test_the_first_text_is_printed_exactly_when_the_real_export_goes_on` (line 373).

OLD:
`````text
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state in ("missing", "stash-blocked", "later-run"))
`````

NEW:
`````text
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state in ("stash-blocked", "later-run"))
    assert (_skip(_t4("slug1", "n/a")) in out) == (state == "missing")
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py` (expect `40 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F07: runs clean says why a stash folder is kept

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F07 of 22. Briefs F01 to F06 are already in this tree. This brief: `runs clean` says what --force removes and why a stash folder is kept. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_keeps_unexported_volume.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1043-1045 at the base; the nearest definition above the change is `_staleness` (line 1029).

OLD:
`````text
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_FORCE_SKIPS})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

NEW:
`````text
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_FORCE_DOES})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1309-1311 at the base; the nearest definition above the change is `_clean_stashes` (line 1287).

OLD:
`````text
            log.append(("kept-stash",
                        f"{stash}: kept -- worktree was not removed (pass --force to "
                        f"remove it too)"))
`````

NEW:
`````text
            log.append(("kept-stash",
                        f"{stash}: kept -- worktree was not removed. It can hold the only copy of "
                        f"a run's work: look at it or move it first, because --force deletes it too"))
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is line 1332 at the base; the nearest definition above the change is `_clean_run_dir` (line 1314).

OLD:
`````text
_FORCE_SKIPS = "skips the check that keeps a volume with no finished export"
`````

NEW:
`````text
_FORCE_DOES = ("skips the check that keeps a volume with no finished export, and removes the worktree "
               "with any uncommitted changes in it")
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1338-1340 at the base; the nearest definition above the change is `_kept_run_dir` (line 1335).

OLD:
`````text
                f"{run_dir}: kept because a resource it describes was not removed "
                f"(--force {_FORCE_SKIPS})")
    return ("kept-run-dir",
`````

NEW:
`````text
                f"{run_dir}: kept because a resource it describes was not removed "
                f"(--force {_FORCE_DOES})")
    return ("kept-run-dir",
`````

## PAIR 5
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 5-8 at the base. NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
import json
import subprocess

import pytest
`````

NEW:
`````text
import json

import pytest
`````

## PAIR 6
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 14-15 at the base.

OLD:
`````text
from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _docker_run_json, _export_args
`````

NEW:
`````text
from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _docker_run_json, _export_args, _git, repo  # noqa: F401
`````

## PAIR 7
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 18-34 at the base. NEW is 13 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
OLD_DEAD = "skip: 'slug1': status is 'running' with a dead host process -- pass --force to confirm cleanup"


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init")
    _git(r, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "--allow-empty", "-m", "i")
    return r


def _args(slug=None, all=False, force=False):
`````

NEW:
`````text
OLD_DEAD = "skip: 'slug1': status is 'running' with a dead host process -- pass --force to confirm cleanup"


def _args(slug=None, all=False, force=False):
`````

## PAIR 8
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 113-114 at the base; the nearest definition above the change is `_kept_dir` (line 112).

OLD:
`````text
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force skips the check that keeps a volume with no finished export)")
`````

NEW:
`````text
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force skips the check that keeps a volume with no finished export, and removes the worktree "
            f"with any uncommitted changes in it)")
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 124-125 at the base; the nearest definition above the change is `_dead` (line 122).

OLD:
`````text
            f"dw-slug1-work still exists: {volume_text} (--force confirms the cleanup; it skips "
            f"the check that keeps a volume with no finished export)")
`````

NEW:
`````text
            f"dw-slug1-work still exists: {volume_text} (--force confirms the cleanup; it skips "
            f"the check that keeps a volume with no finished export, and removes the worktree with any "
            f"uncommitted changes in it)")
`````

## PAIR 10
FILE: tests/test_runs.py
KIND: edit_file
old is lines 780-782 at the base; the nearest definition above the change is `test_clean_keeps_stash_when_worktree_removal_refused_removes_it_with_force` (line 763).

OLD:
`````text
    out = capsys.readouterr().out
    assert "kept-stash" in out
    assert stash.exists()
`````

NEW:
`````text
    out = capsys.readouterr().out
    assert (f"kept-stash: {stash}: kept -- worktree was not removed. It can hold the only copy of a run's work: "
            f"look at it or move it first, because --force deletes it too") in out.splitlines()
    assert stash.exists()
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py tests/test_runs.py` (expect `171 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of F07

~~~~~~~~text
Almost done. The other files are right. 2 edit(s) are still missing or not exact. Make exactly these, one edit_file call each, in order, with the arguments path, old_string (the OLD block) and new_string (the NEW block). Where NEW has fewer lines than OLD, the other lines go away. Copy every character as shown. Change nothing else, then run the full test suite once and finish.

## EDIT 1
path: `tests/test_clean_keeps_unexported_volume.py`

OLD:
`````text
"""`runs clean` keeps the docker volume of a run with no finished export."""
from __future__ import annotations

import json

import pytest
`````

NEW:
`````text
"""`runs clean` keeps the docker volume of a run with no finished export."""
from __future__ import annotations

import argparse
import json

import pytest
`````

## EDIT 2
path: `tests/test_clean_keeps_unexported_volume.py`

OLD:
`````text
from dirtywork.sandbox import docker_args, export

from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _docker_run_json, _export_args, _git, repo, argparse  # noqa: F401

_MISSING = object()
OLD_DEAD = "skip: 'slug1': status is 'running' with a dead host process -- pass --force to confirm cleanup"
`````

NEW:
`````text
from dirtywork.sandbox import docker_args, export

from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _docker_run_json, _export_args, _git, repo  # noqa: F401

_MISSING = object()
OLD_DEAD = "skip: 'slug1': status is 'running' with a dead host process -- pass --force to confirm cleanup"
`````
~~~~~~~~

### Brief F08: tests: volume_exists and missing-docker tests move to the files that own those commands

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F08 of 22. Briefs F01 to F07 are already in this tree. This brief: tests only: tests of docker_cli.volume_exists and of a missing docker program move to the files that own those commands.

Touch ONLY these files: `tests/test_docker_cli.py`, `tests/test_export_finishes_interrupted_resume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_docker_cli.py`, not `/work/tests/test_docker_cli.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_docker_cli.py
KIND: edit_file
old is lines 81-84 at the base; the nearest definition above the change is `test_volume_exists_raises_the_last_line_that_says_something` (line 77).

OLD:
`````text
    assert str(raised.value) == message


def test_docker_version_returns_string_on_success():
`````

NEW:
`````text
    assert str(raised.value) == message


def test_volume_exists_lets_the_exception_of_run_through(monkeypatch):
    def broken(argv, **kw):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(docker_cli, "run", broken)
    with pytest.raises(FileNotFoundError):
        docker_cli.volume_exists("v")


def test_docker_version_returns_string_on_success():
`````

## PAIR 2
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 411-414 at the base; the nearest definition above the change is `test_unreachable_docker_is_not_reported_as_a_missing_volume` (line 408).

OLD:
`````text
    assert capsys.readouterr().err == "error: cannot query docker: Cannot connect\n"


@pytest.mark.parametrize("failures,left", [({2: OSError("disk on fire")}, False),
`````

NEW:
`````text
    assert capsys.readouterr().err == "error: cannot query docker: Cannot connect\n"


def test_a_missing_docker_program_is_reported_as_a_query_that_failed(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)

    def nobin(argv, timeout=None):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(runs.docker_cli, "run", nobin)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: docker\n"


@pytest.mark.parametrize("failures,left", [({2: OSError("disk on fire")}, False),
`````

## PAIR 3
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 221-261 at the base; the nearest definition above the change is `test_a_later_run_in_the_worktree` (line 210). NEW is 37 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    assert check_resumable(prior) is None


def test_volume_exists_answers_exists_absent_and_cannot_ask(monkeypatch):
    fake = _docker(monkeypatch)
    assert docker_cli.volume_exists("v") is True
    assert fake.calls == [(["volume", "inspect", "v"], docker_cli.T_QUERY, None)]
    _docker(monkeypatch, _fail(b"[]\nError response from daemon: get v: no such volume\n"))
    assert docker_cli.volume_exists("v") is False
    _docker(monkeypatch, _fail(b"Error: No such volume: v"))
    assert docker_cli.volume_exists("v") is False
    _docker(monkeypatch, _fail(DOWN.encode()))
    with pytest.raises(docker_cli.DockerError) as e:
        docker_cli.volume_exists("v")
    assert str(e.value) == DOWN


def test_volume_exists_carries_the_error_line_not_the_empty_list(monkeypatch):
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode() + b"\n\n"))
    with pytest.raises(docker_cli.DockerError) as e:
        docker_cli.volume_exists("v")
    assert str(e.value) == DOWN


@pytest.mark.parametrize("output", [b"", b"\n  \n", b"[]", b"[]\n[]\n"])
def test_volume_exists_with_no_output_names_the_command(monkeypatch, output):
    _docker(monkeypatch, _fail(output))
    with pytest.raises(docker_cli.DockerError) as e:
        docker_cli.volume_exists("v")
    assert str(e.value) == "docker volume inspect v failed"


def test_volume_exists_lets_the_exception_of_run_through(monkeypatch):
    def broken(argv, **kw):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(docker_cli, "run", broken)
    with pytest.raises(FileNotFoundError):
        docker_cli.volume_exists("v")


def _real_worktree(repo, slug):
`````

NEW:
`````text
    assert check_resumable(prior) is None


def _real_worktree(repo, slug):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_docker_cli.py tests/test_export_finishes_interrupted_resume.py tests/test_resume_refuses_unexported_run.py` (expect `136 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F09: resume asks Docker in every state and refuses a first run with files while its volume exists

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F09 of 22. Briefs F01 to F08 are already in this tree. This brief: `resume` of a run with no finished export asks Docker in every state and refuses a first run with files while its volume exists. The tests change with it.

Touch ONLY these files: `dirtywork/resume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 300-312 at the base; the nearest definition above the change is `check_resumable` (line 300).

OLD:
`````text
def check_resumable(prior: dict, *, alive=pid_alive, volume_exists=None) -> None:
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export
    is left to `runs export` in the states that command accepts, and while its volume exists also
    when a later run came into the worktree; `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
    volume = prior.get("volume")
    if not volume or prior.get("export_status") == "ok":
        return
    slug = prior["slug"]
    try:
        later = later_run_in_worktree(Path(prior["run_dir"]).parent, prior, slug)
        state = export_worktree_state(prior, slug, later)
    except OSError as e:
`````

NEW:
`````text
def _volume_refusal(prior: dict, state: str, later: str | None) -> str:
    """Why a run with no finished export is not resumed while its volume exists, and how to go on."""
    slug, volume = prior["slug"], prior["volume"]
    head = f"run {slug} has no finished export: its work may still be in docker volume {volume}"
    export_it = f"'dirtywork runs export {slug}'"
    if state == "pristine":
        return f"{head}, not in the worktree. Run {export_it} first, then resume"
    if state == "later-run":
        return (f"{head}, and the files in the worktree may be the work of run {later}. Run {export_it} "
                f"first: it says what to move out of the worktree")
    if state == "occupied":  # a first run: `runs export` does not accept a worktree with files in it
        return (f"{head}, and the worktree may hold only a part of it. Either move everything except the .git "
                f"file out of the worktree to a place you keep (do not delete it), run {export_it} and then "
                f"resume; or, if you have checked that all of the work is in the worktree, remove the volume "
                f"with 'docker volume rm {volume}' and resume")
    # prior: the export parks the present content in this folder, and the preflight refuses on it
    stash = stash_dir_for(Path(prior["worktree"]), slug)
    return (f"{head}. Run {export_it} first: it moves what is in the worktree now to {stash}. Then run "
            f"resume again: it says what to do with that folder")


def _lost_volume_refusal(prior: dict, state: str) -> str:
    """Why a run with no finished export and no volume is not resumed (no later run came into it)."""
    slug = prior["slug"]
    gone = f"run {slug} has no finished export and its docker volume {prior['volume']} does not exist, so "
    if state == "pristine":
        return (f"{gone}there is nothing to resume from: the worktree holds only its .git file. "
                f"Start a new run instead")
    return (f"{gone}it cannot be exported. Do not delete what is in worktree {prior['worktree']}: "
            f"it may be the only full copy of a run's work. To go on from it, resume run "
            f"{prior['resumed_from']}, which {slug} was resumed from, if that run still exists, or "
            f"start a new run with --branch-from @{slug}")


def check_resumable(prior: dict, *, alive=pid_alive, volume_exists=None) -> None:
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export is not
    resumed while its volume exists; without the volume it is resumed only from files that a first run
    or a later run left in the worktree. `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
    if not no_finished_export(prior):
        return
    slug, volume = prior["slug"], prior["volume"]
    try:
        state, later = worktree_state_and_later(Path(prior["run_dir"]).parent, prior, slug)
    except OSError as e:
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 313-316 at the base; the nearest definition above the change is `check_resumable` (line 300). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        raise ResumeError(f"cannot check worktree {prior['worktree']}: {e}")
    if state not in (*EXPORT_ACCEPTS, "later-run"):
        return
    try:
`````

NEW:
`````text
        raise ResumeError(f"cannot check worktree {prior['worktree']}: {e}")
    try:
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 321-343 at the base; the nearest definition above the change is `check_resumable` (line 300). NEW is 16 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    if exists:
        head = f"run {slug} has no finished export: its work may still be in docker volume {volume}"
        first = f"Run 'dirtywork runs export {slug}' first"
        if state == "pristine":
            raise ResumeError(f"{head}, not in the worktree. {first}, then resume")
        if state == "later-run":
            raise ResumeError(f"{head}, and the files in the worktree may be the work of run {later}. "
                              f"{first}: it says what to move out of the worktree")
        # prior: the export parks the present content in this folder, and the preflight refuses on it
        stash = stash_dir_for(Path(prior["worktree"]), slug)
        raise ResumeError(f"{head}. {first}: it moves what is in the worktree now to {stash}. Compare "
                          f"that folder with the export, then move it to a place you keep, outside "
                          f"{stash.parent}, before you resume")
    if state == "later-run":
        return  # nothing to export: go on from the later run's files, as after a finished export
    gone = f"run {slug} has no finished export and its docker volume {volume} does not exist, so "
    if state == "pristine":
        raise ResumeError(f"{gone}there is nothing to resume from: the worktree holds only its .git "
                          f"file. Start a new run instead")
    raise ResumeError(f"{gone}it cannot be exported. Do not delete what is in worktree {prior['worktree']}: "
                      f"it may be the only full copy of a run's work. To go on from it, resume run "
                      f"{prior['resumed_from']}, which {slug} was resumed from, if that run still exists, or "
                      f"start a new run with --branch-from @{slug}")
`````

NEW:
`````text
    if exists:
        raise ResumeError(_volume_refusal(prior, state, later))
    if state == "later-run":  # nothing to export: go on from the files, as after a finished export
        return
    if state == "occupied":
        return
    raise ResumeError(_lost_volume_refusal(prior, state))
`````

## PAIR 4
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 38-40 at the base; the nearest definition above the change is `_export_first_prior` (line 37).

OLD:
`````text
    return (f"{HEAD}. Run 'dirtywork runs export s1' first: it moves what is in the worktree now to "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}. Compare that folder with the export, then move it to a "
            f"place you keep, outside {tmp_path}, before you resume")
`````

NEW:
`````text
    return (f"{HEAD}. Run 'dirtywork runs export s1' first: it moves what is in the worktree now to "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}. Then run resume again: it says what to do with that folder")


OCCUPIED = (f"{HEAD}, and the worktree may hold only a part of it. Either move everything except the .git file "
            "out of the worktree to a place you keep (do not delete it), run 'dirtywork runs export s1' and then "
            "resume; or, if you have checked that all of the work is in the worktree, remove the volume with "
            "'docker volume rm dw-s1-work' and resume")
`````

## PAIR 5
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 143-145 at the base; the nearest definition above the change is `test_late_window_is_accepted_and_docker_is_not_asked` (line 143).

OLD:
`````text
def test_late_window_is_accepted_and_docker_is_not_asked(tmp_path, monkeypatch):
    fake = _docker(monkeypatch)
    prior = _prior(tmp_path)
`````

NEW:
`````text
def test_a_first_run_with_files_and_a_live_volume_is_refused(tmp_path, monkeypatch):
    _docker(monkeypatch)
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert _refusal(prior) == OCCUPIED


def test_a_first_run_with_files_and_no_volume_is_accepted_without_a_notice(tmp_path, monkeypatch):
    _docker(monkeypatch, _fail(REAL_ABSENT))
    prior = _prior(tmp_path)
`````

## PAIR 6
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 147-148 at the base; the nearest definition above the change is `test_late_window_is_accepted_and_docker_is_not_asked` (line 143).

OLD:
`````text
    assert check_resumable(prior) is None
    assert fake.calls == []
`````

NEW:
`````text
    assert check_resumable(prior) is None


def test_a_first_run_with_files_is_refused_when_docker_does_not_answer(tmp_path, monkeypatch):
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode()))
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert _refusal(prior) == NO_DOCKER.replace("docker is asleep", DOWN)


def test_a_missing_docker_program_is_a_resume_error(tmp_path, monkeypatch):
    def nobin(argv, **kw):
        raise FileNotFoundError("no docker program")
    monkeypatch.setattr(docker_cli, "run", nobin)
    assert _refusal(_prior(tmp_path)) == NO_DOCKER.replace("docker is asleep", "no docker program")
`````

## PAIR 7
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 259-263 at the base; the nearest definition above the change is `test_following_the_advice_for_a_resume_ends_with_both_copies_kept` (line 255). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        check_resumable(reload())
    assert str(e.value).endswith(f"it moves what is in the worktree now to {stash}. Compare that folder with "
                                 f"the export, then move it to a place you keep, outside {wt.parent}, before "
                                 f"you resume")
    assert runs.cmd_export(_export_args("slug1")) == 0
`````

NEW:
`````text
        check_resumable(reload())
    assert str(e.value).endswith(f"it moves what is in the worktree now to {stash}. Then run resume again: "
                                 f"it says what to do with that folder")
    assert runs.cmd_export(_export_args("slug1")) == 0
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 281-284 at the base; the nearest definition above the change is `test_following_the_advice_after_a_later_run_ends_with_both_copies_kept` (line 271).

OLD:
`````text
    assert (tmp_path / "kept" / "later.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
`````

NEW:
`````text
    assert (tmp_path / "kept" / "later.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_following_the_advice_for_a_first_run_with_a_part_of_the_work(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch)
    (wt / "part.txt").write_text("a cut-off export")
    with pytest.raises(ResumeError, match="may hold only a part of it"):
        check_resumable(reload())
    _move_out(wt, tmp_path / "kept")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert check_resumable(reload()) is None
    assert (tmp_path / "kept" / "part.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume_refuses_unexported_run.py` (expect `57 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F10: resume prints a warning when it goes on from a later run's files

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F10 of 22. Briefs F01 to F09 are already in this tree. This brief: `resume` prints a warning when it goes on from a later run's files because the volume is gone. The tests change with it.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/resume.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 830-832 at the base; the nearest definition above the change is `_load_resume_target` (line 825).

OLD:
`````text
        prior = load_prior_run(run_dir)
        check_resumable(prior)
    except ResumeError as e:
`````

NEW:
`````text
        prior = load_prior_run(run_dir)
        notice = check_resumable(prior)
    except ResumeError as e:
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 833-834 at the base; the nearest definition above the change is `_load_resume_target` (line 825).

OLD:
`````text
        raise PreflightFailure(str(e))
    args.sandbox = prior["sandbox"]
`````

NEW:
`````text
        raise PreflightFailure(str(e))
    if notice:
        print(f"warning: {notice}", file=sys.stderr)
    args.sandbox = prior["sandbox"]
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 334-335 at the base; the nearest definition above the change is `check_resumable` (line 334).

OLD:
`````text
def check_resumable(prior: dict, *, alive=pid_alive, volume_exists=None) -> None:
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export is not
`````

NEW:
`````text
def check_resumable(prior: dict, *, alive=pid_alive, volume_exists=None) -> str | None:
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export is not
`````

## PAIR 4
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 336-338 at the base; the nearest definition above the change is `check_resumable` (line 334).

OLD:
`````text
    resumed while its volume exists; without the volume it is resumed only from files that a first run
    or a later run left in the worktree. `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
`````

NEW:
`````text
    resumed while its volume exists; without the volume it is resumed only from files that a first run
    or a later run left in the worktree. Returns a line to show the user when those files may be another
    run's work, else None. `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
`````

## PAIR 5
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 339-341 at the base; the nearest definition above the change is `check_resumable` (line 334).

OLD:
`````text
    if not no_finished_export(prior):
        return
    slug, volume = prior["slug"], prior["volume"]
`````

NEW:
`````text
    if not no_finished_export(prior):
        return None
    slug, volume = prior["slug"], prior["volume"]
`````

## PAIR 6
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 353-357 at the base; the nearest definition above the change is `check_resumable` (line 334).

OLD:
`````text
    if state == "later-run":  # nothing to export: go on from the files, as after a finished export
        return
    if state == "occupied":
        return
    raise ResumeError(_lost_volume_refusal(prior, state))
`````

NEW:
`````text
    if state == "later-run":  # nothing to export: go on from the files, as after a finished export
        return (f"run {slug} has no finished export and its docker volume {volume} does not exist, so its "
                f"work cannot be exported; going on from the files in the worktree, which may be the work "
                f"of run {later}")
    if state == "occupied":
        return None
    raise ResumeError(_lost_volume_refusal(prior, state))
`````

## PAIR 7
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 22-25 at the base. NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"


HEAD = "run s1 has no finished export: its work may still be in docker volume dw-s1-work"
`````

NEW:
`````text
DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"
HEAD = "run s1 has no finished export: its work may still be in docker volume dw-s1-work"
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 45-48 at the base; the nearest definition above the change is `_export_first_prior` (line 37).

OLD:
`````text
            "'docker volume rm dw-s1-work' and resume")


def _export_first_later(later):
`````

NEW:
`````text
            "'docker volume rm dw-s1-work' and resume")


def _gone_later(later):
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so its work cannot "
            f"be exported; going on from the files in the worktree, which may be the work of run {later}")


def _export_first_later(later):
`````

## PAIR 9
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 243-246 at the base; the nearest definition above the change is `test_a_later_run_in_the_worktree` (line 235).

OLD:
`````text
    assert _refusal(prior) == NO_DOCKER.replace("docker is asleep", DOWN)
    # Without a volume there is nothing to export: the resume goes on from the files that are there.
    _docker(monkeypatch, _fail(REAL_ABSENT))
    assert check_resumable(prior) is None
`````

NEW:
`````text
    assert _refusal(prior) == NO_DOCKER.replace("docker is asleep", DOWN)
    # Without a volume there is nothing to export: the resume goes on from the files that are there, and says so.
    _docker(monkeypatch, _fail(REAL_ABSENT))
    assert check_resumable(prior) == _gone_later(later)
`````

## PAIR 10
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 305-308 at the base; the nearest definition above the change is `test_following_the_advice_after_a_later_run_ends_with_both_copies_kept` (line 295).

OLD:
`````text
    assert (tmp_path / "kept" / "later.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_following_the_advice_for_a_first_run_with_a_part_of_the_work(tmp_path, repo, monkeypatch):
`````

NEW:
`````text
    assert (tmp_path / "kept" / "later.txt").exists() and (wt / "new.txt").read_text() == "exported"


def _resume_through_main(tmp_path, monkeypatch, capsys):
    """`dirtywork resume slug1` up to the model server, which is not reached: what stderr says."""
    def far_enough(args):
        raise main.PreflightFailure("far enough")
    monkeypatch.setattr(main, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(main, "_preflight_llm", far_enough)
    assert main.main(["resume", "slug1"]) == 2
    return capsys.readouterr().err


@pytest.mark.parametrize("own", [{}, {"resumed_from": "slug0"}], ids=["first-run", "resume"])
def test_export_first_then_resume_is_true_for_a_run_left_running(tmp_path, repo, monkeypatch, capsys, own):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, **own)
    rundir.update_run_json(run_dir, lambda data: {**data, "status": "running", "host_pid": 999999})
    assert "Run 'dirtywork runs export slug1' first" in _resume_through_main(tmp_path, monkeypatch, capsys)
    assert runs.cmd_export(_export_args("slug1")) == 0
    if own:  # the second step of the advice for a resume: the stash
        stash_dir_for(wt, "slug1").rename(tmp_path / "kept")
    capsys.readouterr()
    assert reload()["status"] == "interrupted"
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


def test_following_the_advice_for_a_first_run_with_a_part_of_the_work(tmp_path, repo, monkeypatch):
`````

## PAIR 11
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 316-319 at the base; the nearest definition above the change is `test_following_the_advice_for_a_first_run_with_a_part_of_the_work` (line 308).

OLD:
`````text
    assert (tmp_path / "kept" / "part.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
`````

NEW:
`````text
    assert (tmp_path / "kept" / "part.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_main_prints_the_notice_when_it_goes_on_from_a_later_runs_files(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, reload, calls = _export_then_reload(
        tmp_path, repo, monkeypatch, resumed_by="slug2", volume_reply=FakeCaptured(1, REAL_ABSENT))
    (wt / "later.txt").write_text("later run")
    notice = ("warning: run slug1 has no finished export and its docker volume dw-slug1-work does not exist, so "
              "its work cannot be exported; going on from the files in the worktree, which may be the work of "
              "run slug2\n")
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == notice + "error: far enough\n"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
`````

## PAIR 12
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 328-330 at the base; the nearest definition above the change is `test_the_advice_without_a_volume_leads_on` (line 319).

OLD:
`````text
    assert "resume run slug0, which slug1 was resumed from" in str(e.value)
    assert check_resumable(load_prior_run(slug0)) is None  # and not "resume slug1 instead"
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
`````

NEW:
`````text
    assert "resume run slug0, which slug1 was resumed from" in str(e.value)
    notice = check_resumable(load_prior_run(slug0))  # accepted, and not "resume slug1 instead"
    assert notice.endswith("going on from the files in the worktree, which may be the work of run slug1")
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume_refuses_unexported_run.py` (expect `60 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of F10

~~~~~~~~text
Almost done. The other files are right. 1 edit(s) are still missing or not exact. Make exactly these, one edit_file call each, in order, with the arguments path, old_string (the OLD block) and new_string (the NEW block). Where NEW has fewer lines than OLD, the other lines go away. Copy every character as shown. Change nothing else, then run the full test suite once and finish.

## EDIT 1
path: `tests/test_resume_refuses_unexported_run.py`

OLD:
`````text
            "'docker volume rm dw-s1-work' and resume")


def _gone_later(later):
    return (f"run s1 has no finished export and its docker volume dw-s1-work does not exist, so its work cannot "
            f"be exported; going on from the files in the worktree, which may be the work of run {later}")


def _export_first_later(later):
`````

NEW:
`````text
            "'docker volume rm dw-s1-work' and resume")


def _gone_later(later):
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so its work cannot "
            f"be exported; going on from the files in the worktree, which may be the work of run {later}")


def _export_first_later(later):
`````
~~~~~~~~

### Brief F11: volume-in-use advice

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F11 of 22. Briefs F01 to F10 are already in this tree. This brief: every advice to remove a volume says what to do when docker says the volume is in use; new test file tests/test_clean_and_export_texts.py. The tests change with it.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/runs.py`, `tests/test_export_interrupt_message.py`, `tests/test_resume_refuses_unexported_run.py`, `tests/test_runs.py`, `tests/test_clean_and_export_texts.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_clean_and_export_texts.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 12-14 at the base.

OLD:
`````text
from .rundir import iter_run_dirs, read_run_json
from .sandbox import docker_cli, export
from ctypes import byref, c_uint32
`````

NEW:
`````text
from .rundir import iter_run_dirs, read_run_json
from .sandbox import docker_args, docker_cli, export
from ctypes import byref, c_uint32
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 40-43 at the base; the nearest definition above the change is `earlier_content_note` (line 37).

OLD:
`````text
    return f" Earlier content of the worktree is at {kept}." if kept.exists() else ""


def finish_by_hand_note(worktree: Path, slug: str, volume: str | None) -> str:
`````

NEW:
`````text
    return f" Earlier content of the worktree is at {kept}." if kept.exists() else ""


def volume_in_use_note(slug: str) -> str:
    """Follows every advice to remove a run's volume by hand (no final period): an export that was
    killed leaves its container behind, and docker does not remove a volume that a container uses."""
    return (f"If docker says that the volume is in use, first remove the leftover container with "
            f"'docker rm -f {docker_args.export_container_name(slug)}'")


def occupied_ways_on(slug: str, volume: str, then: str = "") -> str:
    """The two ways on for a first run with no finished export whose worktree holds files (no final
    period). `then` is what follows either way, for a caller that has a further step."""
    return (f"Either move everything except the .git file out of the worktree to a place you keep (do not "
            f"delete it), run 'dirtywork runs export {slug}'{then}; or, if you have checked that all of the "
            f"work is in the worktree, remove the volume with 'docker volume rm {volume}'{then}. "
            f"{volume_in_use_note(slug)}")


def finish_by_hand_note(worktree: Path, slug: str, volume: str | None) -> str:
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 48-50 at the base; the nearest definition above the change is `finish_by_hand_note` (line 43).

OLD:
`````text
    if volume:
        note += f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}."
    return note + earlier_content_note(worktree, slug)
`````

NEW:
`````text
    if volume:
        note += (f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}. "
                 f"{volume_in_use_note(slug)}.")
    return note + earlier_content_note(worktree, slug)
`````

## PAIR 4
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 310-315 at the base; the nearest definition above the change is `_volume_refusal` (line 300). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    if state == "occupied":  # a first run: `runs export` does not accept a worktree with files in it
        return (f"{head}, and the worktree may hold only a part of it. Either move everything except the .git "
                f"file out of the worktree to a place you keep (do not delete it), run {export_it} and then "
                f"resume; or, if you have checked that all of the work is in the worktree, remove the volume "
                f"with 'docker volume rm {volume}' and resume")
    # prior: the export parks the present content in this folder, and the preflight refuses on it
`````

NEW:
`````text
    if state == "occupied":  # a first run: `runs export` does not accept a worktree with files in it
        return (f"{head}, and the worktree may hold only a part of it. "
                f"{occupied_ways_on(slug, volume, ' and then resume')}")
    # prior: the export parks the present content in this folder, and the preflight refuses on it
`````

## PAIR 5
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 318-321 at the base; the nearest definition above the change is `_volume_refusal` (line 300).

OLD:
`````text
            f"resume again: it says what to do with that folder")


def _lost_volume_refusal(prior: dict, state: str) -> str:
`````

NEW:
`````text
            f"resume again: it says what to do with that folder")


def _lost_volume_head(prior: dict) -> str:
    """How the refusal and the notice for a run with no finished export and no volume begin."""
    return (f"run {prior['slug']} has no finished export and its docker volume {prior['volume']} "
            f"does not exist, so ")


def _lost_volume_refusal(prior: dict, state: str) -> str:
`````

## PAIR 6
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 323-325 at the base; the nearest definition above the change is `_lost_volume_refusal` (line 321).

OLD:
`````text
    slug = prior["slug"]
    gone = f"run {slug} has no finished export and its docker volume {prior['volume']} does not exist, so "
    if state == "pristine":
`````

NEW:
`````text
    slug = prior["slug"]
    gone = _lost_volume_head(prior)
    if state == "pristine":
`````

## PAIR 7
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 354-358 at the base; the nearest definition above the change is `check_resumable` (line 334). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    if state == "later-run":  # nothing to export: go on from the files, as after a finished export
        return (f"run {slug} has no finished export and its docker volume {volume} does not exist, so its "
                f"work cannot be exported; going on from the files in the worktree, which may be the work "
                f"of run {later}")
    if state == "occupied":
`````

NEW:
`````text
    if state == "later-run":  # nothing to export: go on from the files, as after a finished export
        return (f"{_lost_volume_head(prior)}its work cannot be exported; going on from the files in the "
                f"worktree, which may be the work of run {later}")
    if state == "occupied":
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 28-30 at the base.

OLD:
`````text
                     load_prior_run, no_finished_export, pid_alive, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo, worktree_state_and_later)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
                     load_prior_run, no_finished_export, pid_alive, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo, worktree_state_and_later,
                     volume_in_use_note)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 892-894 at the base; the nearest definition above the change is `merge_export` (line 854).

OLD:
`````text
            print(f"warning: the work is exported, but docker volume {volume} could not be "
                  f"removed; remove it with: docker volume rm {volume}", file=sys.stderr)
    kept = stash_dir_for(worktree, args.slug)
`````

NEW:
`````text
            print(f"warning: the work is exported, but docker volume {volume} could not be "
                  f"removed; remove it with: docker volume rm {volume}. {volume_in_use_note(args.slug)}",
                  file=sys.stderr)
    kept = stash_dir_for(worktree, args.slug)
`````

## PAIR 10
FILE: tests/test_export_interrupt_message.py
KIND: edit_file
old is lines 21-22 at the base; the nearest definition above the change is `finish_text` (line 17).

OLD:
`````text
        text += f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}."
    if kept:
`````

NEW:
`````text
        text += f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}."
        text += (f" If docker says that the volume is in use, first remove the leftover container with "
                 f"'docker rm -f dw-{slug}-export'.")
    if kept:
`````

## PAIR 11
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 42-43 at the base; the nearest definition above the change is `_export_first_prior` (line 35).

OLD:
`````text
            "resume; or, if you have checked that all of the work is in the worktree, remove the volume with "
            "'docker volume rm dw-s1-work' and resume")
`````

NEW:
`````text
            "resume; or, if you have checked that all of the work is in the worktree, remove the volume with "
            "'docker volume rm dw-s1-work' and then resume. If docker says that the volume is in use, first remove "
            "the leftover container with 'docker rm -f dw-s1-export'")
`````

## PAIR 12
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1836-1837 at the base; the nearest definition above the change is `test_cmd_export_without_leftover_removes_nothing` (line 1830).

OLD:
`````text
    assert not [c for c in calls if c[:1] == ["rm"]]
    assert "leftover" not in capsys.readouterr().err
`````

NEW:
`````text
    assert not [c for c in calls if c[:1] == ["rm"]]
    assert "leftover export container" not in capsys.readouterr().err
`````

## PAIR 13
FILE: tests/test_clean_and_export_texts.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""Issue #237 and issue #238, stack review: the status after an export of a killed run, the text that
says what --force does, the stash folders `runs clean` takes, and the two ways on for a first run."""
from __future__ import annotations

from dirtywork.resume import finish_by_hand_note, occupied_ways_on
from dirtywork.sandbox import docker_args


def in_use(slug="slug1"):
    return (f"If docker says that the volume is in use, first remove the leftover container with "
            f"'docker rm -f dw-{slug}-export'")


def test_the_in_use_advice_names_the_export_container(tmp_path):
    assert docker_args.export_container_name("slug1") == "dw-slug1-export"
    assert in_use() in finish_by_hand_note(tmp_path, "slug1", "dw-slug1-work")
    assert in_use() not in finish_by_hand_note(tmp_path, "slug1", None)
    assert occupied_ways_on("slug1", "dw-slug1-work").endswith(in_use())
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_clean_and_export_texts.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_export_interrupt_message.py tests/test_resume_refuses_unexported_run.py tests/test_runs.py` (expect `206 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F12: a run left running takes the end its transcript records

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F12 of 22. Briefs F01 to F11 are already in this tree. This brief: after an export a run left running takes the end that its transcript records. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 201-211 at the base; the nearest definition above the change is `_export_status_update` (line 201).

OLD:
`````text
def _export_status_update(previous: str, export_status: str) -> str:
    """What `status` becomes after a re-export, mirroring `__main__._final_status`:
    an export result only ever replaces a status that was ABOUT the export (or a
    run left marked 'running' by a crash). A run that ended `budget_exceeded` or
    `timeout` keeps that status — the export is not why it ended. A run left
    'running' did not end by itself, so a good export makes it 'interrupted'."""
    if export_status == "ok":
        if previous == "running":
            return "interrupted"
        return "completed" if previous in (None, "", "export_failed") else previous
    return "export_failed" if previous in (None, "", "running", "completed") else previous
`````

NEW:
`````text
def _export_status_update(data: dict, run_dir: Path, export_status: str) -> str:
    """What `status` becomes after a re-export, mirroring `__main__._final_status`:
    an export result only ever replaces a status that was ABOUT the export. A run
    that ended `budget_exceeded` or `timeout` keeps that status — the export is not
    why it ended. A run left 'running' by a crash gets the end its transcript
    records, or 'interrupted', whatever the export does: `export_status` has that."""
    previous = data.get("status")
    if previous == "running":
        status, _ = effective_run_status(data, run_dir=run_dir)
        return "interrupted" if status == "running" else status
    if export_status == "ok":
        return "completed" if previous in (None, "", "export_failed") else previous
    return "export_failed" if previous in (None, "", "completed") else previous
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 855-857 at the base; the nearest definition above the change is `merge_export` (line 855).

OLD:
`````text
    def merge_export(data):
        data["status"] = _export_status_update(data.get("status"), artifacts.export_status)
        data["export_status"] = artifacts.export_status
`````

NEW:
`````text
    def merge_export(data):
        data["status"] = _export_status_update(data, run_dir, artifacts.export_status)
        data["export_status"] = artifacts.export_status
`````

## PAIR 3
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 5-6 at the base.

OLD:
`````text
from dirtywork.resume import finish_by_hand_note, occupied_ways_on
from dirtywork.sandbox import docker_args
`````

NEW:
`````text
import json

import pytest

from dirtywork import runs
from dirtywork.resume import finish_by_hand_note, occupied_ways_on
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.test_export_finishes_interrupted_resume import _exporting
from tests.test_export_lock_and_index import _env
from tests.test_resume_refuses_unexported_run import _resume_through_main
from tests.test_runs import _export_args, repo  # noqa: F401
`````

## PAIR 4
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is line 18 at the base; the nearest definition above the change is `test_the_in_use_advice_names_the_export_container` (line 14).

OLD:
`````text
    assert occupied_ways_on("slug1", "dw-slug1-work").endswith(in_use())
`````

NEW:
`````text
    assert occupied_ways_on("slug1", "dw-slug1-work").endswith(in_use())


# ---- the status after an export of a run left "running" ----


def _end(run_dir, status):
    (run_dir / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": status}) + "\n")


def _record(run_dir):
    return json.loads((run_dir / "run.json").read_text())


def _failing(cfg, **kw):
    return RunArtifacts(export_status="export_failed: docker broke")


@pytest.mark.parametrize("end,status", [(None, "interrupted"), ("completed", "completed"),
                                        ("max_turns", "max_turns")])
@pytest.mark.parametrize("export_fn", [None, _failing], ids=["good", "failed"])
def test_a_run_left_running_takes_its_real_end_whatever_the_export_does(
        tmp_path, repo, monkeypatch, end, status, export_fn):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, export_fn, status="running")
    if end:
        _end(run_dir, end)
    runs.cmd_export(_export_args("slug1"))
    record = _record(run_dir)
    assert record["status"] == status
    assert record["export_status"] == ("export_failed: docker broke" if export_fn else "ok")


@pytest.mark.parametrize("status", ["", None])
@pytest.mark.parametrize("export_fn,after", [(None, "completed"), (_failing, "export_failed")],
                         ids=["good", "failed"])
def test_an_empty_or_missing_status_is_handled_as_before(tmp_path, repo, monkeypatch, status, export_fn,
                                                         after):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, export_fn, status=status)
    if status is None:
        record = _record(run_dir)
        del record["status"]
        (run_dir / "run.json").write_text(json.dumps(record))
    _end(run_dir, "max_turns")  # not asked: the status was not "running"
    runs.cmd_export(_export_args("slug1"))
    assert _record(run_dir)["status"] == after


def test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _env(tmp_path, repo, monkeypatch, _failing, status="running",
                          branch="dirtywork/slug1", task="t", model="m")
    (wt / ".git").write_text(f"gitdir: {repo / '.git' / 'worktrees' / wt.name}\n")
    assert runs.cmd_export(_export_args("slug1")) == 1
    monkeypatch.setattr(runs.export, "export_run", _exporting())
    assert runs.cmd_export(_export_args("slug1")) == 0
    capsys.readouterr()
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py` (expect `12 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F13: two ways on for a first run with files

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F13 of 22. Briefs F01 to F12 are already in this tree. This brief: the two ways on for a first run with files in its worktree, in `runs export` and `runs clean`; a command to look into a volume whose worktree is gone. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`, `tests/test_clean_keeps_unexported_volume.py`, `tests/test_export_finishes_interrupted_resume.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 29-31 at the base.

OLD:
`````text
                     worktree_belongs_to_repo, worktree_state_and_later,
                     volume_in_use_note)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
                     worktree_belongs_to_repo, worktree_state_and_later,
                     occupied_ways_on, volume_in_use_note)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 747-751 at the base; the nearest definition above the change is `_export_refusal` (line 741).

OLD:
`````text
        return f"worktree {worktree} is missing; nothing to export into"
    if state == "occupied":
        return (f"worktree {worktree} is not empty (it holds more than the .git file); "
                f"the export refuses to overwrite work already on disk")
    try:
`````

NEW:
`````text
        return f"worktree {worktree} is missing; nothing to export into"
    occupied = (f"worktree {worktree} is not empty (it holds more than the .git file); "
                f"the export refuses to overwrite work already on disk")
    if state == "occupied" and not no_finished_export(data):
        return occupied
    try:
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 764-765 at the base; the nearest definition above the change is `_export_refusal` (line 741).

OLD:
`````text
        return text
    move_out = (f"Docker volume {volume} still exists and may hold the work of '{slug}'. Move everything "
`````

NEW:
`````text
        return text
    if state == "occupied":
        return f"{occupied}. {occupied_ways_on(slug, volume)}"
    move_out = (f"Docker volume {volume} still exists and may hold the work of '{slug}'. Move everything "
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1364-1367 at the base; the nearest definition above the change is `_keep_volume_why` (line 1349). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        return (f"{head}, but 'dirtywork runs export {slug}' would refuse because the worktree is "
                f"not empty -- if all of the work is already in the worktree, remove the volume with "
                f"'docker volume rm {data['volume']}'")
    if state == "missing":
`````

NEW:
`````text
        return (f"{head}, but 'dirtywork runs export {slug}' would refuse because the worktree is "
                f"not empty. {occupied_ways_on(slug, data['volume'])}")
    if state == "missing":
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1368-1370 at the base; the nearest definition above the change is `_keep_volume_why` (line 1349).

OLD:
`````text
        return (f"{head}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to export "
                f"into; the volume can be read by hand, as the operating guide (docs/operating.md) describes")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
`````

NEW:
`````text
        return (f"{head}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to export "
                f"into; the volume can be looked into with 'docker run --rm -v {data['volume']}:/work:ro "
                f"{data.get('image') or docker_args.DEFAULT_IMAGE} ls -la /work'")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
`````

## PAIR 6
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 11-13 at the base.

OLD:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.test_export_finishes_interrupted_resume import _exporting
from tests.test_export_lock_and_index import _env
`````

NEW:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.test_export_finishes_interrupted_resume import _exporting, _prior
from tests.test_export_lock_and_index import _env
`````

## PAIR 7
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 14-15 at the base.

OLD:
`````text
from tests.test_resume_refuses_unexported_run import _resume_through_main
from tests.test_runs import _export_args, repo  # noqa: F401
`````

NEW:
`````text
from tests.test_resume_refuses_unexported_run import _resume_through_main
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401
`````

## PAIR 8
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is line 83 at the base; the nearest definition above the change is `test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback` (line 74).

OLD:
`````text
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"
`````

NEW:
`````text
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


# ---- the two ways on for a first run with files in its worktree ----


def _refusal_of_export(wt):
    return (f"error: worktree {wt} is not empty (it holds more than the .git file); "
            f"the export refuses to overwrite work already on disk")


def test_export_of_a_first_run_with_files_gives_both_ways_on(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == (f"{_refusal_of_export(wt)}. "
                                       f"{occupied_ways_on('slug1', 'dw-slug1-work')}\n")
    assert [c[:2] for c in calls] == [["volume", "inspect"]] and (wt / "old.txt").exists()


def test_export_of_a_first_run_with_files_and_no_volume_says_what_to_keep(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch,
                    volume_reply=FakeCaptured(1, b"Error: No such volume: dw-slug1-work"))
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    err = capsys.readouterr().err
    assert "does not exist -- nothing to export" in err and f"Keep what is in worktree {wt}" in err
    assert "docker volume rm" not in err


def test_export_of_an_exported_run_with_files_keeps_the_short_refusal(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, export_status="ok")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _refusal_of_export(wt) + "\n"
    assert calls == []
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 9-11 at the base.

OLD:
`````text
from dirtywork import rundir, runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker_args, export
`````

NEW:
`````text
from dirtywork import rundir, runs
from dirtywork.resume import occupied_ways_on, stash_dir_for
from dirtywork.sandbox import docker_args, export
`````

## PAIR 10
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 66-68 at the base; the nearest definition above the change is `_t2` (line 65). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    return (f"{_head(slug, status)}, but 'dirtywork runs export {slug}' would refuse "
            f"because the worktree is not empty -- if all of the work is already in the worktree, "
            f"remove the volume with 'docker volume rm dw-{slug}-work'")
`````

NEW:
`````text
    return (f"{_head(slug, status)}, but 'dirtywork runs export {slug}' would refuse "
            f"because the worktree is not empty. {occupied_ways_on(slug, f'dw-{slug}-work')}")
`````

## PAIR 11
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 72-74 at the base; the nearest definition above the change is `_t4` (line 71).

OLD:
`````text
    return (f"{_head(slug, status)}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to "
            f"export into; the volume can be read by hand, as the operating guide (docs/operating.md) "
            f"describes")
`````

NEW:
`````text
    return (f"{_head(slug, status)}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to "
            f"export into; the volume can be looked into with 'docker run --rm -v dw-{slug}-work:/work:ro "
            f"{docker_args.DEFAULT_IMAGE} ls -la /work'")
`````

## PAIR 12
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 106-107 at the base; the nearest definition above the change is `test_other_runs_with_content_in_the_worktree_are_refused_unchanged` (line 100).

OLD:
`````text
    assert f"error: worktree {wt} is not empty (it holds more than the .git file); " in capsys.readouterr().err
    assert _prior_is_back(wt) and calls == []
`````

NEW:
`````text
    assert f"error: worktree {wt} is not empty (it holds more than the .git file); " in capsys.readouterr().err
    assert _prior_is_back(wt)
    # only a run with no finished export has a volume to ask about
    assert calls == ([] if run_json else [["volume", "inspect", "dw-slug1-work"]])
`````

## PAIR 13
FILE: tests/test_runs.py
KIND: edit_file
old is lines 287-288 at the base; the nearest definition above the change is `test_cmd_export_non_empty_worktree_rejected` (line 283).

OLD:
`````text
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    rc = runs.cmd_export(_export_args("slug1"))
`````

NEW:
`````text
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: FakeCaptured(0))  # the volume is asked about
    rc = runs.cmd_export(_export_args("slug1"))
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_clean_keeps_unexported_volume.py tests/test_export_finishes_interrupted_resume.py tests/test_runs.py` (expect `237 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F14: runs clean keeps other runs' stash folders when the worktree stays

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F14 of 22. Briefs F01 to F13 are already in this tree. This brief: `runs clean` keeps the stash folders of other runs when the worktree stays. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1203-1206 at the base; the nearest definition above the change is `_delete_orphaned_branch` (line 1182).

OLD:
`````text
        log.append(("skip-branch", f"'{branch}': {e}"))


def _clean_worktree_and_branch(data: dict, force: bool, log: list) -> bool:
`````

NEW:
`````text
        log.append(("skip-branch", f"'{branch}': {e}"))


def _foreign_worktree(worktree: str, repo: str) -> str | None:
    """Why an existing worktree is not one `runs clean` may remove, with or without --force; else None.
    Same trust boundary as resume, tightened: run.json is data, not authority.
    `git worktree remove --force` may only ever target the worktree dirtywork
    itself created for a run: <repo>/.worktrees/dw-<slug> (create_worktree's
    naming) that is a linked worktree of the recorded repo (a `.git` FILE whose
    gitdir resolves under <repo>/.git). Any other linked worktree of the repo
    (the operator's own, or another tool's) is refused."""
    if not _is_dirtywork_worktree(worktree, repo):
        return f"not a dirtywork-managed worktree ({repo}/.worktrees/dw-*) -- refusing to remove"
    if not worktree_belongs_to_repo(Path(worktree), Path(repo)):
        return f"not a linked worktree of {repo} (refusing to remove)"
    return None


def _force_clears_worktree(data: dict) -> str:
    """What `runs clean --force` does to the run's worktree: "removes" it, finds it "gone", or
    "keeps" it. The same rules as _clean_worktree_and_branch, asked without changing anything."""
    worktree = data.get("worktree")
    repo = data.get("repo", "")
    if not worktree or not repo or data.get("resumed_by"):
        return "keeps"
    if not Path(worktree).exists():
        return "gone"
    return "keeps" if _foreign_worktree(worktree, repo) else "removes"


def _clean_worktree_and_branch(data: dict, force: bool, log: list) -> bool:
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1228-1243 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1206). NEW is 11 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        return True
    # Same trust boundary as resume, tightened: run.json is data, not authority.
    # `git worktree remove --force` may only ever target the worktree dirtywork
    # itself created for a run: <repo>/.worktrees/dw-<slug> (create_worktree's
    # naming) that is a linked worktree of the recorded repo (a `.git` FILE whose
    # gitdir resolves under <repo>/.git). Any other linked worktree of the repo
    # (the operator's own, or another tool's) is refused.
    if not _is_dirtywork_worktree(worktree, repo):
        log.append(("skip-worktree",
                    f"'{worktree}': not a dirtywork-managed worktree "
                    f"({repo}/.worktrees/dw-*) -- refusing to remove"))
        return False
    if not worktree_belongs_to_repo(Path(worktree), Path(repo)):
        log.append(("skip-worktree",
                    f"'{worktree}': not a linked worktree of {repo} (refusing to remove)"))
        return False
`````

NEW:
`````text
        return True
    foreign = _foreign_worktree(worktree, repo)
    if foreign:
        log.append(("skip-worktree", f"'{worktree}': {foreign}"))
        return False
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1291-1294 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1206).

OLD:
`````text
    return True


def _clean_stashes(data: dict, slug: str, worktree_removed: bool, force: bool, log: list) -> None:
`````

NEW:
`````text
    return True


def _stash_targets(data: dict, slug: str, worktree_cleared: bool) -> list:
    """The stash folders a clean of run `slug` takes when it takes any: the one that run made and,
    only when the worktree itself is cleared (removed, or already gone), every other one beside it."""
    if not data.get("worktree"):
        return []
    worktree = Path(data["worktree"])
    targets = [stash_dir_for(worktree, slug)]
    if worktree_cleared:
        targets += [p for p in find_stashes(worktree) if p not in targets]
    return [p for p in targets if p.is_dir()]


def _log_kept_stashes(data: dict, slug: str, force: bool, log: list) -> None:
    """A `kept-stash` line for every stash folder left beside a worktree that stays."""
    if not data.get("worktree"):
        return
    at_risk = [] if force else _stash_targets(data, slug, _force_clears_worktree(data) != "keeps")
    for stash in find_stashes(Path(data["worktree"])):
        if not stash.is_dir():
            continue
        tail = ", because --force deletes it too" if stash in at_risk else " before you delete it"
        log.append(("kept-stash",
                    f"{stash}: kept -- worktree was not removed. It can hold the only copy of "
                    f"a run's work: look at it or move it first{tail}"))


def _clean_stashes(data: dict, slug: str, worktree_removed: bool, force: bool, log: list) -> None:
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1295-1313 at the base; the nearest definition above the change is `_clean_stashes` (line 1294). NEW is 11 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    """A docker resume parks the pre-resume worktree content in
    `<worktree>.pre-resume-<slug>` (resume.stash_dir_for). Cleaning a run removes
    the stash that run created; once the worktree itself is gone, every remaining
    stash beside it is orphaned and goes too. A stash is only ever removed when
    the worktree it belongs beside was actually removed in this invocation, or
    --force was given -- otherwise it is left in place (it may still be needed
    to recover the worktree's pre-resume content)."""
    worktree = data.get("worktree")
    if not worktree:
        return
    worktree = Path(worktree)
    targets = [stash_dir_for(worktree, slug)]
    if worktree_removed or force:
        targets += [p for p in find_stashes(worktree) if p not in targets]
    for stash in targets:
        if not stash.is_dir():
            continue
        if worktree_removed or force:
            shutil.rmtree(stash, ignore_errors=True)
`````

NEW:
`````text
    """A docker resume parks the pre-resume worktree content in
    `<worktree>.pre-resume-<slug>` (resume.stash_dir_for). A stash is only ever
    removed when the worktree it belongs beside was removed (or was already gone),
    or, for the one this run made, when --force was given. Every other one is left
    in place and named: it may be the only copy of a run's work."""
    if worktree_removed or force:
        for stash in _stash_targets(data, slug, worktree_removed):
            shutil.rmtree(stash, ignore_errors=True)
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1314-1318 at the base; the nearest definition above the change is `_clean_stashes` (line 1294). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
            log.append(("removed-stash", str(stash)))
        else:
            log.append(("kept-stash",
                        f"{stash}: kept -- worktree was not removed. It can hold the only copy of "
                        f"a run's work: look at it or move it first, because --force deletes it too"))
`````

NEW:
`````text
            log.append(("removed-stash", str(stash)))
    if not worktree_removed:
        _log_kept_stashes(data, slug, force, log)
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1408-1409 at the base; the nearest definition above the change is `_clean_one` (line 1377).

OLD:
`````text
                    f"run was not removed -- fix that first, then re-run"))
        log.append(_kept_run_dir(run_dir, guarded))
`````

NEW:
`````text
                    f"run was not removed -- fix that first, then re-run"))
        _log_kept_stashes(data, slug, force, log)
        log.append(_kept_run_dir(run_dir, guarded))
`````

## PAIR 7
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 9-12 at the base.

OLD:
`````text
from dirtywork import runs
from dirtywork.resume import finish_by_hand_note, occupied_ways_on
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.test_export_finishes_interrupted_resume import _exporting, _prior
`````

NEW:
`````text
from dirtywork import runs
from dirtywork.resume import finish_by_hand_note, occupied_ways_on, stash_dir_for
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.test_clean_keeps_unexported_volume import _args, _setup
from tests.test_export_finishes_interrupted_resume import _exporting, _prior
`````

## PAIR 8
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 83-86 at the base; the nearest definition above the change is `test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback` (line 74).

OLD:
`````text
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


# ---- the two ways on for a first run with files in its worktree ----
`````

NEW:
`````text
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


def _kept_stash(stash, *, forced_too):
    tail = ", because --force deletes it too" if forced_too else " before you delete it"
    return (f"kept-stash: {stash}: kept -- worktree was not removed. It can hold the only copy of a run's "
            f"work: look at it or move it first{tail}")


def _stash(wt, slug):
    path = stash_dir_for(wt, slug)
    path.mkdir()
    (path / "a.txt").write_text(slug)
    return path


def _clean(capsys, **kw):
    rc = runs.cmd_clean(_args("slug1", **kw))
    return rc, capsys.readouterr().out.splitlines()


# ---- the stash folders of other runs ----


def test_force_keeps_other_runs_stash_when_the_worktree_stays(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok", resumed_by="newer")
    own, other = _stash(wt, "slug1"), _stash(wt, "newer")
    rc, out = _clean(capsys, force=True)
    assert f"removed-stash: {own}" in out and f"removed-stash: {other}" not in out
    assert _kept_stash(other, forced_too=False) in out
    assert other.exists() and not own.exists() and not run_dir.exists() and rc == 0


# ---- the two ways on for a first run with files in its worktree ----
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py` (expect `16 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F15: the --force text names what it deletes

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F15 of 22. Briefs F01 to F14 are already in this tree. This brief: the --force text of `runs clean` names what it deletes. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_keeps_unexported_volume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1050-1052 at the base; the nearest definition above the change is `_staleness` (line 1036).

OLD:
`````text
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_FORCE_DOES})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

NEW:
`````text
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_force_does(data, slug)})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1368-1369 at the base; the nearest definition above the change is `_clean_run_dir` (line 1350).

OLD:
`````text
_FORCE_DOES = ("skips the check that keeps a volume with no finished export, and removes the worktree "
               "with any uncommitted changes in it")
`````

NEW:
`````text
def _force_does(data: dict, slug: str) -> str:
    """What --force does beyond a plain clean, said about this run."""
    fate = _force_clears_worktree(data)
    does = ["skips the check that keeps a volume with no finished export"]
    if fate == "removes":
        does.append("removes the worktree with any uncommitted changes in it")
    stashes = _stash_targets(data, slug, fate != "keeps")
    if stashes:
        does.append(f"deletes {', '.join(str(p) for p in stashes)} beside the worktree (look at it or move "
                    f"it first: it can hold the only copy of a run's work)")
    if len(does) == 1:
        return does[0]
    return f"{', '.join(does[:-1])}, and {does[-1]}"
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1372-1378 at the base; the nearest definition above the change is `_kept_run_dir` (line 1372).

OLD:
`````text
def _kept_run_dir(run_dir: Path, guarded: bool) -> tuple:
    if guarded:
        return ("kept-run-dir",
                f"{run_dir}: kept because a resource it describes was not removed "
                f"(--force {_FORCE_DOES})")
    return ("kept-run-dir",
            f"{run_dir}: kept because a resource it describes was not removed -- re-run with --force")
`````

NEW:
`````text
def _kept_run_dir(run_dir: Path, force_does: str | None) -> tuple:
    """`force_does` is given when the check that keeps an unexported volume applied. Otherwise what
    stopped the clean is named in its own line, with --force there if that is what helps."""
    why = f"{run_dir}: kept because a resource it describes was not removed"
    if force_does:
        return ("kept-run-dir", f"{why} (--force {force_does})")
    return ("kept-run-dir", f"{why} -- fix that first, then re-run")
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1438-1440 at the base; the nearest definition above the change is `_clean_one` (line 1406).

OLD:
`````text
        _log_kept_stashes(data, slug, force, log)
        log.append(_kept_run_dir(run_dir, guarded))
        return log
`````

NEW:
`````text
        _log_kept_stashes(data, slug, force, log)
        log.append(_kept_run_dir(run_dir, _force_does(data, slug) if guarded else None))
        return log
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1444-1446 at the base; the nearest definition above the change is `_clean_one` (line 1406).

OLD:
`````text
    if any(action.startswith("skip") for action, _ in log):
        log.append(_kept_run_dir(run_dir, guarded))
    else:
`````

NEW:
`````text
    if any(action.startswith("skip") for action, _ in log):
        log.append(_kept_run_dir(run_dir, _force_does(data, slug) if guarded else None))
    else:
`````

## PAIR 6
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 97-100 at the base; the nearest definition above the change is `_kept_dir` (line 97).

OLD:
`````text
def _kept_dir(run_dir):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force skips the check that keeps a volume with no finished export, and removes the worktree "
            f"with any uncommitted changes in it)")
`````

NEW:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
DOES = f"{SKIPS}, and removes the worktree with any uncommitted changes in it"


def _kept_dir(run_dir, does=None):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force {does or DOES})")
`````

## PAIR 7
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 104-105 at the base; the nearest definition above the change is `_old_kept_dir` (line 103).

OLD:
`````text
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"-- re-run with --force")
`````

NEW:
`````text
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"-- fix that first, then re-run")
`````

## PAIR 8
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 108-112 at the base; the nearest definition above the change is `_dead` (line 108). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
def _dead(volume_text):
    return ("skip: 'slug1': status is 'running' with a dead host process; if docker volume "
            f"dw-slug1-work still exists: {volume_text} (--force confirms the cleanup; it skips "
            f"the check that keeps a volume with no finished export, and removes the worktree with any "
            f"uncommitted changes in it)")
`````

NEW:
`````text
def _dead(volume_text, does):
    return ("skip: 'slug1': status is 'running' with a dead host process; if docker volume "
            f"dw-slug1-work still exists: {volume_text} (--force confirms the cleanup; it {does})")
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 115-116 at the base; the nearest definition above the change is `_check_kept` (line 115).

OLD:
`````text
def _check_kept(run_dir, wt, fake, capsys, rc, expected):
    out = capsys.readouterr().out.splitlines()
`````

NEW:
`````text
def _check_kept(run_dir, wt, fake, capsys, rc, expected, does=None):
    out = capsys.readouterr().out.splitlines()
`````

## PAIR 10
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 118-120 at the base; the nearest definition above the change is `_check_kept` (line 115).

OLD:
`````text
    assert any(line.startswith("kept-worktree: ") for line in out)
    assert _kept_dir(run_dir) in out
    assert not any("re-run with --force" in line for line in out)
`````

NEW:
`````text
    assert any(line.startswith("kept-worktree: ") for line in out)
    assert _kept_dir(run_dir, does) in out
    assert not any("re-run with --force" in line for line in out)
`````

## PAIR 11
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 149-152 at the base; the nearest definition above the change is `test_resume_with_its_stash_present_gets_the_third_text` (line 146).

OLD:
`````text
    (wt / "work.txt").write_text("x")
    stash_dir_for(wt, "slug1").mkdir()
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"))
`````

NEW:
`````text
    (wt / "work.txt").write_text("x")
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _third("slug1", "n/a") in out and any(line.startswith("kept-stash: ") for line in out)
    assert f"and deletes {stash} beside the worktree" in out[-1]
    assert _volume_rms(fake) == [] and wt.exists() and run_dir.exists() and rc == 1
`````

## PAIR 12
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 166-171 at the base; the nearest definition above the change is `test_late_window_of_a_run_a_later_run_resumed_gets_the_third_text` (line 162).

OLD:
`````text
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"))


def test_missing_worktree_says_it_is_gone_and_the_volume_can_be_read_by_hand(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"), SKIPS)


def test_missing_worktree_says_it_is_gone_and_the_volume_can_be_read_by_hand(tmp_path, repo, monkeypatch, capsys):
`````

## PAIR 13
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 176-178 at the base; the nearest definition above the change is `test_missing_worktree_says_it_is_gone_and_the_volume_can_be_read_by_hand` (line 171).

OLD:
`````text
    assert _skip(_t4("slug1", "n/a")) in out
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
`````

NEW:
`````text
    assert _skip(_t4("slug1", "n/a")) in out
    assert _kept_dir(run_dir, SKIPS) in out
    assert _volume_rms(fake) == []
`````

## PAIR 14
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 198-200 at the base; the nearest definition above the change is `test_no_worktree_recorded_gets_the_third_text` (line 193).

OLD:
`````text
    assert _third("slug1", "n/a") in out
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
`````

NEW:
`````text
    assert _third("slug1", "n/a") in out
    assert _kept_dir(run_dir, SKIPS) in out
    assert _volume_rms(fake) == []
`````

## PAIR 15
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 323-325 at the base; the nearest definition above the change is `test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text` (line 308).

OLD:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"))]
    assert fake.calls == [] and run_dir.exists()
`````

NEW:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    does = DOES
    if state in ("occupied-resumed", "missing", "none"):
        does = SKIPS
    if state == "stash-blocked":
        does = (f"{SKIPS}, removes the worktree with any uncommitted changes in it, and deletes "
                f"{stash_dir_for(wt, 'slug1')} beside the worktree (look at it or move it first: it can hold "
                f"the only copy of a run's work)")
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
    assert fake.calls == [] and run_dir.exists()
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py` (expect `40 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F16: tests: tests of the --force text and of the stash folders

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F16 of 22. Briefs F01 to F15 are already in this tree. This brief: tests only: tests of the --force text and of the stash folders.

Touch ONLY these files: `tests/test_clean_and_export_texts.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_clean_and_export_texts.py`, not `/work/tests/test_clean_and_export_texts.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 84-87 at the base; the nearest definition above the change is `test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback` (line 75).

OLD:
`````text
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


def _kept_stash(stash, *, forced_too):
`````

NEW:
`````text
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


# ---- what --force says it does ----

SKIPS = "skips the check that keeps a volume with no finished export"
REMOVES = "removes the worktree with any uncommitted changes in it"


def _deletes(*stashes):
    return (f"deletes {', '.join(str(p) for p in stashes)} beside the worktree (look at it or move it "
            f"first: it can hold the only copy of a run's work)")


def _kept_dir_line(run_dir, does):
    return f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed (--force {does})"


def _kept_stash(stash, *, forced_too):
`````

## PAIR 2
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 102-105 at the base; the nearest definition above the change is `_clean` (line 100).

OLD:
`````text
    return rc, capsys.readouterr().out.splitlines()


# ---- the stash folders of other runs ----
`````

NEW:
`````text
    return rc, capsys.readouterr().out.splitlines()


def test_force_text_names_every_stash_folder_it_would_delete(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    own, other = _stash(wt, "slug1"), _stash(wt, "other")
    rc, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, {REMOVES}, and {_deletes(own, other)}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=True) in out
    assert rc == 1 and own.exists() and other.exists()


def test_force_text_of_a_resumed_run_does_not_name_the_worktree(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", resumed_by="newer")
    own, other = _stash(wt, "slug1"), _stash(wt, "other")
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_deletes(own)}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=False) in out


def test_force_text_without_worktree_or_stash_names_the_check_only(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", resumed_by="newer")
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, SKIPS) in out


def test_dead_running_refusal_names_the_stash(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", status="running",
                      host_pid=999999)
    own = _stash(wt, "slug1")
    _, out = _clean(capsys)
    assert out[0].endswith(f"(--force confirms the cleanup; it {SKIPS}, {REMOVES}, and {_deletes(own)})")


# ---- the stash folders of other runs ----
`````

## PAIR 3
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 114-117 at the base; the nearest definition above the change is `test_force_keeps_other_runs_stash_when_the_worktree_stays` (line 108).

OLD:
`````text
    assert other.exists() and not own.exists() and not run_dir.exists() and rc == 0


# ---- the two ways on for a first run with files in its worktree ----
`````

NEW:
`````text
    assert other.exists() and not own.exists() and not run_dir.exists() and rc == 0


def test_force_stopped_by_docker_names_the_stash_and_says_fix_that_first(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], FakeCaptured(1, b"Cannot connect to the Docker daemon"))
    own = _stash(wt, "slug1")
    _, out = _clean(capsys, force=True)
    assert _kept_stash(own, forced_too=False) in out
    assert (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"-- fix that first, then re-run") in out


# ---- the two ways on for a first run with files in its worktree ----
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py` (expect `21 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F17: export result applies to the recorded end

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F17 of 22. Briefs F01 to F16 are already in this tree. This brief: the status after an export of a killed run applies the export result to the recorded end; the in-use note names both containers; a worktree name with glob characters finds only its own stashes. The tests change with it.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`, `tests/test_export_interrupt_message.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 4-6 at the base.

OLD:
`````text
from __future__ import annotations

import json
`````

NEW:
`````text
from __future__ import annotations

import glob
import json
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 43-47 at the base; the nearest definition above the change is `volume_in_use_note` (line 43).

OLD:
`````text
def volume_in_use_note(slug: str) -> str:
    """Follows every advice to remove a run's volume by hand (no final period): an export that was
    killed leaves its container behind, and docker does not remove a volume that a container uses."""
    return (f"If docker says that the volume is in use, first remove the leftover container with "
            f"'docker rm -f {docker_args.export_container_name(slug)}'")
`````

NEW:
`````text
def volume_in_use_note(slug: str) -> str:
    """Follows every advice to remove a run's volume by hand (no final period): a run or an export that
    was killed leaves its container behind, and docker does not remove a volume that a container uses."""
    containers = f"{docker_args.container_name(slug)} {docker_args.export_container_name(slug)}"
    return (f"If docker says that the volume is in use, first remove the leftover containers with "
            f"'docker rm -f {containers}'")
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 133-134 at the base; the nearest definition above the change is `find_stashes` (line 132).

OLD:
`````text
    """Every pre-resume stash left beside `worktree` (any slug), sorted."""
    return sorted(worktree.parent.glob(f"{worktree.name}{PRE_RESUME_SUFFIX}-*"))
`````

NEW:
`````text
    """Every pre-resume stash left beside `worktree` (any slug), sorted."""
    return sorted(worktree.parent.glob(f"{glob.escape(worktree.name)}{PRE_RESUME_SUFFIX}-*"))
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 205-207 at the base; the nearest definition above the change is `_export_status_update` (line 201).

OLD:
`````text
    why it ended. A run left 'running' by a crash gets the end its transcript
    records, or 'interrupted', whatever the export does: `export_status` has that."""
    previous = data.get("status")
`````

NEW:
`````text
    why it ended. A run left 'running' by a crash first gets the end its transcript
    records, and the export result then applies to that end as to any other; with no
    recorded end it is 'interrupted', whatever the export does."""
    previous = data.get("status")
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 209-211 at the base; the nearest definition above the change is `_export_status_update` (line 201).

OLD:
`````text
        status, _ = effective_run_status(data, run_dir=run_dir)
        return "interrupted" if status == "running" else status
    if export_status == "ok":
`````

NEW:
`````text
        status, _ = effective_run_status(data, run_dir=run_dir)
        if status == "running":
            return "interrupted"
        previous = status
    if export_status == "ok":
`````

## PAIR 6
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 9-11 at the base.

OLD:
`````text
from dirtywork import runs
from dirtywork.resume import finish_by_hand_note, occupied_ways_on, stash_dir_for
from dirtywork.sandbox import RunArtifacts, docker_args
`````

NEW:
`````text
from dirtywork import runs
from dirtywork.resume import find_stashes, finish_by_hand_note, occupied_ways_on, stash_dir_for
from dirtywork.sandbox import RunArtifacts, docker_args
`````

## PAIR 7
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 19-21 at the base; the nearest definition above the change is `in_use` (line 19).

OLD:
`````text
def in_use(slug="slug1"):
    return (f"If docker says that the volume is in use, first remove the leftover container with "
            f"'docker rm -f dw-{slug}-export'")
`````

NEW:
`````text
def in_use(slug="slug1"):
    return (f"If docker says that the volume is in use, first remove the leftover containers with "
            f"'docker rm -f dw-{slug} dw-{slug}-export'")
`````

## PAIR 8
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 24-25 at the base; the nearest definition above the change is `test_the_in_use_advice_names_the_export_container` (line 24).

OLD:
`````text
def test_the_in_use_advice_names_the_export_container(tmp_path):
    assert docker_args.export_container_name("slug1") == "dw-slug1-export"
`````

NEW:
`````text
def test_the_in_use_advice_names_both_containers(tmp_path):
    assert docker_args.container_name("slug1") == "dw-slug1"
    assert docker_args.export_container_name("slug1") == "dw-slug1-export"
`````

## PAIR 9
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 46-51 at the base; the nearest definition above the change is `_failing` (line 42).

OLD:
`````text
@pytest.mark.parametrize("end,status", [(None, "interrupted"), ("completed", "completed"),
                                        ("max_turns", "max_turns")])
@pytest.mark.parametrize("export_fn", [None, _failing], ids=["good", "failed"])
def test_a_run_left_running_takes_its_real_end_whatever_the_export_does(
        tmp_path, repo, monkeypatch, end, status, export_fn):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, export_fn, status="running")
`````

NEW:
`````text
@pytest.mark.parametrize("end,good,failed", [
    (None, "interrupted", "interrupted"), ("completed", "completed", "export_failed"),
    ("export_failed", "completed", "export_failed"), ("max_turns", "max_turns", "max_turns")])
@pytest.mark.parametrize("export_fn", [None, _failing], ids=["good", "failed"])
def test_a_run_left_running_takes_its_real_end_and_then_the_export_result(
        tmp_path, repo, monkeypatch, end, good, failed, export_fn):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, export_fn, status="running")
`````

## PAIR 10
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 55-57 at the base; the nearest definition above the change is `test_a_run_left_running_takes_its_real_end_whatever_the_export_does` (line 49).

OLD:
`````text
    record = _record(run_dir)
    assert record["status"] == status
    assert record["export_status"] == ("export_failed: docker broke" if export_fn else "ok")
`````

NEW:
`````text
    record = _record(run_dir)
    assert record["status"] == (failed if export_fn else good)
    assert record["export_status"] == ("export_failed: docker broke" if export_fn else "ok")


def test_a_killed_completed_run_keeps_one_status_over_two_failed_exports(tmp_path, repo, monkeypatch):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch, _failing, status="running")
    _end(run_dir, "completed")
    for _ in range(2):
        runs.cmd_export(_export_args("slug1"))
        assert _record(run_dir)["status"] == "export_failed"
`````

## PAIR 11
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is line 205 at the base; the nearest definition above the change is `test_export_of_an_exported_run_with_files_keeps_the_short_refusal` (line 200).

OLD:
`````text
    assert calls == []
`````

NEW:
`````text
    assert calls == []


# ---- a worktree name that reads as a glob pattern ----


@pytest.mark.parametrize("name,like", [("dw-[a]", "dw-a"), ("dw-a?", "dw-ab"), ("dw-a*", "dw-abc"),
                                       ("a[31m]*?", "a3xx")])
def test_stashes_are_found_beside_a_worktree_with_such_a_name(tmp_path, name, like):
    worktree = tmp_path / name
    stash = stash_dir_for(worktree, "s1")
    stash.mkdir()
    stash_dir_for(tmp_path / like, "s1").mkdir()  # another worktree's, which the pattern would take
    assert find_stashes(worktree) == [stash]
`````

## PAIR 12
FILE: tests/test_export_interrupt_message.py
KIND: edit_file
old is lines 21-24 at the base; the nearest definition above the change is `finish_text` (line 17).

OLD:
`````text
        text += f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}."
        text += (f" If docker says that the volume is in use, first remove the leftover container with "
                 f"'docker rm -f dw-{slug}-export'.")
    if kept:
`````

NEW:
`````text
        text += f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}."
        text += (f" If docker says that the volume is in use, first remove the leftover containers with "
                 f"'docker rm -f dw-{slug} dw-{slug}-export'.")
    if kept:
`````

## PAIR 13
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 43-44 at the base; the nearest definition above the change is `_export_first_prior` (line 35).

OLD:
`````text
            "'docker volume rm dw-s1-work' and then resume. If docker says that the volume is in use, first remove "
            "the leftover container with 'docker rm -f dw-s1-export'")
`````

NEW:
`````text
            "'docker volume rm dw-s1-work' and then resume. If docker says that the volume is in use, first remove "
            "the leftover containers with 'docker rm -f dw-s1 dw-s1-export'")
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_export_interrupt_message.py tests/test_resume_refuses_unexported_run.py` (expect `102 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F18: one function says what a clean does with the worktree

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F18 of 22. Briefs F01 to F17 are already in this tree. This brief: one function says what a clean does with the worktree; the kept-stash line says whether --force deletes the folder. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1224-1227 at the base; the nearest definition above the change is `_force_clears_worktree` (line 1224).

OLD:
`````text
def _force_clears_worktree(data: dict) -> str:
    """What `runs clean --force` does to the run's worktree: "removes" it, finds it "gone", or
    "keeps" it. The same rules as _clean_worktree_and_branch, asked without changing anything."""
    worktree = data.get("worktree")
`````

NEW:
`````text
def _worktree_fate(data: dict) -> tuple[str, tuple | None]:
    """What a clean does to the run's worktree, changing nothing: it "removes" it, finds it "gone" or
    "keeps" it, with the line that says why when there is one. `--force` does not change this answer."""
    worktree = data.get("worktree")
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1228-1233 at the base; the nearest definition above the change is `_force_clears_worktree` (line 1224).

OLD:
`````text
    repo = data.get("repo", "")
    if not worktree or not repo or data.get("resumed_by"):
        return "keeps"
    if not Path(worktree).exists():
        return "gone"
    return "keeps" if _foreign_worktree(worktree, repo) else "removes"
`````

NEW:
`````text
    repo = data.get("repo", "")
    if not worktree or not repo:
        return "keeps", None
    resumed_by = data.get("resumed_by")
    if resumed_by:
        return "keeps", ("kept-worktree",
                         f"'{worktree}': shared with the later resume run '{resumed_by}' -- "
                         f"the worktree and branch belong to the newest run in the chain; "
                         f"run `dirtywork runs clean {resumed_by}` to remove them")
    if not Path(worktree).exists():
        return "gone", ("absent-worktree", f"'{worktree}': already gone")
    foreign = _foreign_worktree(worktree, repo)
    if foreign:
        return "keeps", ("skip-worktree", f"'{worktree}': {foreign}")
    return "removes", None
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1241-1252 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1236). NEW is 8 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    repo = data.get("repo", "")
    if not worktree or not repo:
        return False
    resumed_by = data.get("resumed_by")
    if resumed_by:
        log.append(("kept-worktree",
                    f"'{worktree}': shared with the later resume run '{resumed_by}' -- "
                    f"the worktree and branch belong to the newest run in the chain; "
                    f"run `dirtywork runs clean {resumed_by}` to remove them"))
        return False
    if not Path(worktree).exists():
        # Already gone (removed by hand, or by an earlier partial clean): not a
`````

NEW:
`````text
    repo = data.get("repo", "")
    fate, line = _worktree_fate(data)
    if fate == "gone":
        # Already gone (removed by hand, or by an earlier partial clean): not a
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1255-1257 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1236).

OLD:
`````text
                       capture_output=True, text=True, timeout=30)
        log.append(("absent-worktree", f"'{worktree}': already gone"))
        _delete_orphaned_branch(repo, data.get("branch"), log)
`````

NEW:
`````text
                       capture_output=True, text=True, timeout=30)
        log.append(line)
        _delete_orphaned_branch(repo, data.get("branch"), log)
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1258-1262 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1236).

OLD:
`````text
        return True
    foreign = _foreign_worktree(worktree, repo)
    if foreign:
        log.append(("skip-worktree", f"'{worktree}': {foreign}"))
        return False
`````

NEW:
`````text
        return True
    if fate == "keeps":
        if line:
            log.append(line)
        return False
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1325-1326 at the base; the nearest definition above the change is `_log_kept_stashes` (line 1325).

OLD:
`````text
def _log_kept_stashes(data: dict, slug: str, force: bool, log: list) -> None:
    """A `kept-stash` line for every stash folder left beside a worktree that stays."""
`````

NEW:
`````text
def _log_kept_stashes(data: dict, slug: str, log: list) -> None:
    """A `kept-stash` line for every stash folder left beside a worktree that stays."""
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1328-1330 at the base; the nearest definition above the change is `_log_kept_stashes` (line 1325).

OLD:
`````text
        return
    at_risk = [] if force else _stash_targets(data, slug, _force_clears_worktree(data) != "keeps")
    for stash in find_stashes(Path(data["worktree"])):
`````

NEW:
`````text
        return
    at_risk = _stash_targets(data, slug, _worktree_fate(data)[0] != "keeps")
    for stash in find_stashes(Path(data["worktree"])):
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1332-1334 at the base; the nearest definition above the change is `_log_kept_stashes` (line 1325).

OLD:
`````text
            continue
        tail = ", because --force deletes it too" if stash in at_risk else " before you delete it"
        log.append(("kept-stash",
`````

NEW:
`````text
            continue
        then = "first, because --force deletes it too" if stash in at_risk else "before you delete it"
        log.append(("kept-stash",
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1335-1336 at the base; the nearest definition above the change is `_log_kept_stashes` (line 1325).

OLD:
`````text
                    f"{stash}: kept -- worktree was not removed. It can hold the only copy of "
                    f"a run's work: look at it or move it first{tail}"))
`````

NEW:
`````text
                    f"{stash}: kept -- worktree was not removed. It can hold the only copy of "
                    f"a run's work: look at it or move it {then}"))
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1349-1350 at the base; the nearest definition above the change is `_clean_stashes` (line 1339).

OLD:
`````text
    if not worktree_removed:
        _log_kept_stashes(data, slug, force, log)
`````

NEW:
`````text
    if not worktree_removed:
        _log_kept_stashes(data, slug, log)
`````

## PAIR 11
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1372-1374 at the base; the nearest definition above the change is `_force_does` (line 1371).

OLD:
`````text
    """What --force does beyond a plain clean, said about this run."""
    fate = _force_clears_worktree(data)
    does = ["skips the check that keeps a volume with no finished export"]
`````

NEW:
`````text
    """What --force does beyond a plain clean, said about this run."""
    fate = _worktree_fate(data)[0]
    does = ["skips the check that keeps a volume with no finished export"]
`````

## PAIR 12
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1451-1453 at the base; the nearest definition above the change is `_clean_one` (line 1420).

OLD:
`````text
                    f"run was not removed -- fix that first, then re-run"))
        _log_kept_stashes(data, slug, force, log)
        log.append(_kept_run_dir(run_dir, _force_does(data, slug) if guarded else None))
`````

NEW:
`````text
                    f"run was not removed -- fix that first, then re-run"))
        _log_kept_stashes(data, slug, log)
        log.append(_kept_run_dir(run_dir, _force_does(data, slug) if guarded else None))
`````

## PAIR 13
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 112-115 at the base; the nearest definition above the change is `_kept_stash` (line 112).

OLD:
`````text
def _kept_stash(stash, *, forced_too):
    tail = ", because --force deletes it too" if forced_too else " before you delete it"
    return (f"kept-stash: {stash}: kept -- worktree was not removed. It can hold the only copy of a run's "
            f"work: look at it or move it first{tail}")
`````

NEW:
`````text
def _kept_stash(stash, *, forced_too):
    tail = "first, because --force deletes it too" if forced_too else "before you delete it"
    return (f"kept-stash: {stash}: kept -- worktree was not removed. It can hold the only copy of a run's "
            f"work: look at it or move it {tail}")
`````

## PAIR 14
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 177-179 at the base; the nearest definition above the change is `test_force_stopped_by_docker_names_the_stash_and_says_fix_that_first` (line 173).

OLD:
`````text
    _, out = _clean(capsys, force=True)
    assert _kept_stash(own, forced_too=False) in out
    assert (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
`````

NEW:
`````text
    _, out = _clean(capsys, force=True)
    assert _kept_stash(own, forced_too=True) in out
    assert (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py` (expect `28 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F19: tests: clean tests build the --force text in one place (same text)

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F19 of 22. Briefs F01 to F18 are already in this tree. This brief: tests only: the clean tests build the --force text in one place, with the same text; the new test file gets the imports that the next brief needs.

Touch ONLY these files: `tests/test_clean_and_export_texts.py`, `tests/test_clean_keeps_unexported_volume.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_clean_and_export_texts.py`, not `/work/tests/test_clean_and_export_texts.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 5-7 at the base.

OLD:
`````text
import json

import pytest
`````

NEW:
`````text
import json
import shutil

import pytest
`````

## PAIR 2
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 15-16 at the base.

OLD:
`````text
from tests.test_resume_refuses_unexported_run import _resume_through_main
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401
`````

NEW:
`````text
from tests.test_resume_refuses_unexported_run import _resume_through_main
from tests.test_runs import FakeCaptured, _export_args, _git, repo  # noqa: F401
`````

## PAIR 3
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 97-98 at the base; the nearest definition above the change is `_third` (line 93).

OLD:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
DOES = f"{SKIPS}, and removes the worktree with any uncommitted changes in it"
`````

NEW:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
LOOK = ""
`````

## PAIR 4
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 101-103 at the base; the nearest definition above the change is `_kept_dir` (line 101).

OLD:
`````text
def _kept_dir(run_dir, does=None):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force {does or DOES})")
`````

NEW:
`````text
def _removes(wt):
    return "removes the worktree with any uncommitted changes in it"


def _does(wt):
    return f"{SKIPS}, and {_removes(wt)}{LOOK}"


def _kept_dir(run_dir, does):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force {does})")
`````

## PAIR 5
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 119-121 at the base; the nearest definition above the change is `_check_kept` (line 116).

OLD:
`````text
    assert any(line.startswith("kept-worktree: ") for line in out)
    assert _kept_dir(run_dir, does) in out
    assert not any("re-run with --force" in line for line in out)
`````

NEW:
`````text
    assert any(line.startswith("kept-worktree: ") for line in out)
    assert _kept_dir(run_dir, does or _does(wt)) in out
    assert not any("re-run with --force" in line for line in out)
`````

## PAIR 6
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 257-259 at the base; the nearest definition above the change is `test_docker_down_on_an_unexported_run_prints_the_new_kept_run_dir_line` (line 251).

OLD:
`````text
    assert "skip-volume: 'dw-slug1-work': cannot inspect: Cannot connect to the Docker daemon" in out
    assert _kept_dir(run_dir) in out
    assert _old_kept_dir(run_dir) not in out
`````

NEW:
`````text
    assert "skip-volume: 'dw-slug1-work': cannot inspect: Cannot connect to the Docker daemon" in out
    assert _kept_dir(run_dir, _does(wt)) in out
    assert _old_kept_dir(run_dir) not in out
`````

## PAIR 7
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 271-273 at the base; the nearest definition above the change is `test_foreign_container_next_to_the_kept_volume_prints_the_new_line` (line 263).

OLD:
`````text
    assert _first("slug1", "n/a") in out
    assert _kept_dir(run_dir) in out
    assert _old_kept_dir(run_dir) not in out
`````

NEW:
`````text
    assert _first("slug1", "n/a") in out
    assert _kept_dir(run_dir, _does(wt)) in out
    assert _old_kept_dir(run_dir) not in out
`````

## PAIR 8
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 283-285 at the base; the nearest definition above the change is `test_absent_volume_and_a_dirty_worktree_print_the_new_line` (line 277).

OLD:
`````text
    assert f"skip-worktree: '{wt}': has uncommitted changes (pass --force to remove anyway)" in out
    assert _kept_dir(run_dir) in out
    assert _old_kept_dir(run_dir) not in out
`````

NEW:
`````text
    assert f"skip-worktree: '{wt}': has uncommitted changes (pass --force to remove anyway)" in out
    assert _kept_dir(run_dir, _does(wt)) in out
    assert _old_kept_dir(run_dir) not in out
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 293-300 at the base; the nearest definition above the change is `test_exported_run_with_a_skip_prints_the_old_line` (line 289).

OLD:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert _kept_dir(run_dir) not in out
    assert rc == 1


def test_force_with_a_skip_prints_the_old_line(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert not any("(--force " in line and "kept-run-dir" in line for line in out)
    assert rc == 1


def test_force_with_a_skip_prints_the_old_line(tmp_path, repo, monkeypatch, capsys):
`````

## PAIR 10
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 303-310 at the base; the nearest definition above the change is `test_force_with_a_skip_prints_the_old_line` (line 300).

OLD:
`````text
    rc = runs.cmd_clean(_args("slug1", force=True))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert _kept_dir(run_dir) not in out
    assert rc == 1


@pytest.mark.parametrize("state, text", [
`````

NEW:
`````text
    rc = runs.cmd_clean(_args("slug1", force=True))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert not any("(--force " in line and "kept-run-dir" in line for line in out)
    assert rc == 1


@pytest.mark.parametrize("state, text", [
`````

## PAIR 11
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 328-330 at the base; the nearest definition above the change is `test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text` (line 313).

OLD:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    does = DOES
    if state in ("occupied-resumed", "missing", "none"):
`````

NEW:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    does = _does(wt)
    if state in ("occupied-resumed", "missing", "none"):
`````

## PAIR 12
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 332-336 at the base; the nearest definition above the change is `test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text` (line 313).

OLD:
`````text
    if state == "stash-blocked":
        does = (f"{SKIPS}, removes the worktree with any uncommitted changes in it, and deletes "
                f"{stash_dir_for(wt, 'slug1')} beside the worktree (look at it or move it first: it can hold "
                f"the only copy of a run's work)")
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
`````

NEW:
`````text
    if state == "stash-blocked":
        does = (f"{SKIPS}, {_removes(wt)}, and deletes {stash_dir_for(wt, 'slug1')} beside the "
                f"worktree (look at it or "
                f"move it first: it can hold the only copy of a run's work)")
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_clean_keeps_unexported_volume.py` (expect `68 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F20: the --force text names the worktree it removes

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F20 of 22. Briefs F01 to F19 are already in this tree. This brief: the --force text names the worktree it removes and says once to look at it or move it first. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`, `tests/test_clean_keeps_unexported_volume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1053-1055 at the base; the nearest definition above the change is `_staleness` (line 1039).

OLD:
`````text
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_force_does(data, slug)})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

NEW:
`````text
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_force_does(data, slug, guarded=True)})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1372-1378 at the base; the nearest definition above the change is `_force_does` (line 1372).

OLD:
`````text
def _force_does(data: dict, slug: str) -> str:
    """What --force does beyond a plain clean, said about this run."""
    fate = _worktree_fate(data)[0]
    does = ["skips the check that keeps a volume with no finished export"]
    if fate == "removes":
        does.append("removes the worktree with any uncommitted changes in it")
    stashes = _stash_targets(data, slug, fate != "keeps")
`````

NEW:
`````text
def _force_does(data: dict, slug: str, *, guarded: bool) -> str:
    """What --force does beyond a plain clean, said about this run; "" when nothing. `guarded` says that
    the check that keeps a volume with no finished export applies."""
    fate = _worktree_fate(data)[0]
    does = ["skips the check that keeps a volume with no finished export"] if guarded else []
    takes = []
    if fate == "removes":
        takes.append(f"removes the worktree {data['worktree']} with any uncommitted changes in it")
    stashes = _stash_targets(data, slug, fate != "keeps")
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1379-1384 at the base; the nearest definition above the change is `_force_does` (line 1372).

OLD:
`````text
    if stashes:
        does.append(f"deletes {', '.join(str(p) for p in stashes)} beside the worktree (look at it or move "
                    f"it first: it can hold the only copy of a run's work)")
    if len(does) == 1:
        return does[0]
    return f"{', '.join(does[:-1])}, and {does[-1]}"
`````

NEW:
`````text
    if stashes:
        takes.append(f"deletes {', '.join(str(p) for p in stashes)} beside the worktree")
    does += takes
    text = f"{', '.join(does[:-1])}, and {does[-1]}" if len(does) > 1 else "".join(does)
    if takes:
        text += " (look at it or move it first: it can hold the only copy of a run's work)"
    return text
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1453-1455 at the base; the nearest definition above the change is `_clean_one` (line 1421).

OLD:
`````text
        _log_kept_stashes(data, slug, log)
        log.append(_kept_run_dir(run_dir, _force_does(data, slug) if guarded else None))
        return log
`````

NEW:
`````text
        _log_kept_stashes(data, slug, log)
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
        return log
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1459-1461 at the base; the nearest definition above the change is `_clean_one` (line 1421).

OLD:
`````text
    if any(action.startswith("skip") for action, _ in log):
        log.append(_kept_run_dir(run_dir, _force_does(data, slug) if guarded else None))
    else:
`````

NEW:
`````text
    if any(action.startswith("skip") for action, _ in log):
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
    else:
`````

## PAIR 6
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 100-101 at the base; the nearest definition above the change is `test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback` (line 86).

OLD:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
REMOVES = "removes the worktree with any uncommitted changes in it"
`````

NEW:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"


LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"


def _removes(wt):
    return f"removes the worktree {wt} with any uncommitted changes in it"
`````

## PAIR 7
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 104-106 at the base; the nearest definition above the change is `_deletes` (line 104). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
def _deletes(*stashes):
    return (f"deletes {', '.join(str(p) for p in stashes)} beside the worktree (look at it or move it "
            f"first: it can hold the only copy of a run's work)")
`````

NEW:
`````text
def _deletes(*stashes):
    return f"deletes {', '.join(str(p) for p in stashes)} beside the worktree"
`````

## PAIR 8
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 134-136 at the base; the nearest definition above the change is `test_force_text_names_every_stash_folder_it_would_delete` (line 131).

OLD:
`````text
    rc, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, {REMOVES}, and {_deletes(own, other)}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=True) in out
`````

NEW:
`````text
    rc, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, {_removes(wt)}, and {_deletes(own, other)}{LOOK}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=True) in out
`````

## PAIR 9
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 143-145 at the base; the nearest definition above the change is `test_force_text_of_a_resumed_run_does_not_name_the_worktree` (line 140).

OLD:
`````text
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_deletes(own)}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=False) in out
`````

NEW:
`````text
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_deletes(own)}{LOOK}") in out
    assert _kept_stash(own, forced_too=True) in out and _kept_stash(other, forced_too=False) in out
`````

## PAIR 10
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 158-159 at the base; the nearest definition above the change is `test_dead_running_refusal_names_the_stash` (line 154).

OLD:
`````text
    _, out = _clean(capsys)
    assert out[0].endswith(f"(--force confirms the cleanup; it {SKIPS}, {REMOVES}, and {_deletes(own)})")
`````

NEW:
`````text
    _, out = _clean(capsys)
    assert out[0].endswith(f"(--force confirms the cleanup; it {SKIPS}, {_removes(wt)}, and {_deletes(own)}{LOOK})")
`````

## PAIR 11
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 216-219 at the base; the nearest definition above the change is `test_export_of_an_exported_run_with_files_keeps_the_short_refusal` (line 211).

OLD:
`````text
    assert calls == []


# ---- a worktree name that reads as a glob pattern ----
`````

NEW:
`````text
    assert calls == []


# ---- what --force does to the worktree ----


def test_force_text_names_the_worktree_without_a_stash(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_removes(wt)}{LOOK}") in out


def test_force_text_and_stash_line_when_the_worktree_is_gone(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    other = _stash(wt, "other")
    shutil.rmtree(wt)
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, f"{SKIPS}, and {_deletes(other)}{LOOK}") in out
    assert _kept_stash(other, forced_too=True) in out


def test_force_text_of_a_worktree_dirtywork_does_not_manage(tmp_path, repo, monkeypatch, capsys):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    _, run_dir, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                           worktree=str(elsewhere))
    _, out = _clean(capsys)
    assert _kept_dir_line(run_dir, SKIPS) in out


# ---- a worktree name that reads as a glob pattern ----
`````

## PAIR 12
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 97-98 at the base; the nearest definition above the change is `_third` (line 93).

OLD:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
LOOK = ""
`````

NEW:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"
`````

## PAIR 13
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 101-102 at the base; the nearest definition above the change is `_removes` (line 101).

OLD:
`````text
def _removes(wt):
    return "removes the worktree with any uncommitted changes in it"
`````

NEW:
`````text
def _removes(wt):
    return f"removes the worktree {wt} with any uncommitted changes in it"
`````

## PAIR 14
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 341-344 at the base; the nearest definition above the change is `test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text` (line 321). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        does = (f"{SKIPS}, {_removes(wt)}, and deletes {stash_dir_for(wt, 'slug1')} beside the "
                f"worktree (look at it or "
                f"move it first: it can hold the only copy of a run's work)")
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
`````

NEW:
`````text
        does = (f"{SKIPS}, {_removes(wt)}, and deletes {stash_dir_for(wt, 'slug1')} beside the "
                f"worktree{LOOK}")
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_clean_keeps_unexported_volume.py` (expect `71 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F21: every runs clean line that asks for --force says what it removes

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F21 of 22. Briefs F01 to F20 are already in this tree. This brief: every `runs clean` line that asks for --force says what --force removes. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`, `tests/test_clean_keeps_unexported_volume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1054-1056 at the base; the nearest definition above the change is `_staleness` (line 1039).

OLD:
`````text
                       f"confirms the cleanup; it {_force_does(data, slug, guarded=True)})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
                   "confirm cleanup")
`````

NEW:
`````text
                       f"confirms the cleanup; it {_force_does(data, slug, guarded=True)})")
    return False, ("status is 'running' with a dead host process -- "
                   f"{_pass_force(data, slug, 'confirm cleanup')}")
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1245-1246 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1245).

OLD:
`````text
def _clean_worktree_and_branch(data: dict, force: bool, log: list) -> bool:
    """Returns True when the worktree was actually removed. A run whose worktree
`````

NEW:
`````text
def _clean_worktree_and_branch(data: dict, slug: str, force: bool, log: list) -> bool:
    """Returns True when the worktree was actually removed. A run whose worktree
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1265-1267 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1245).

OLD:
`````text
        log.append(("skip-worktree",
                    f"'{worktree}': has uncommitted changes (pass --force to remove anyway)"))
        return False
`````

NEW:
`````text
        log.append(("skip-worktree",
                    f"'{worktree}': has uncommitted changes ({_pass_force(data, slug)})"))
        return False
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1276-1279 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1245). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
                        f"'{branch}': cannot determine commits beyond base "
                        f"{data.get('base_commit') or '?'} (unknown -- pass --force to "
                        f"remove anyway)"))
            return False
`````

NEW:
`````text
                        f"'{branch}': cannot determine commits beyond base "
                        f"{data.get('base_commit') or '?'} (unknown -- {_pass_force(data, slug)})"))
            return False
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1283-1285 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1245).

OLD:
`````text
                        f"'{branch}': has {beyond} commit(s) beyond base {short_base} "
                        f"(pass --force to remove anyway)"))
            return False
`````

NEW:
`````text
                        f"'{branch}': has {beyond} commit(s) beyond base {short_base} "
                        f"({_pass_force(data, slug)})"))
            return False
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1387-1390 at the base; the nearest definition above the change is `_force_does` (line 1372).

OLD:
`````text
    return text


def _kept_run_dir(run_dir: Path, force_does: str | None) -> tuple:
`````

NEW:
`````text
    return text


def _pass_force(data: dict, slug: str, to: str = "remove anyway") -> str:
    """The advice to use --force in a line that is not about the volume check."""
    does = _force_does(data, slug, guarded=False)
    return f"pass --force to {to}" + (f"; it {does}" if does else "")


def _kept_run_dir(run_dir: Path, force_does: str | None) -> tuple:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1460-1461 at the base; the nearest definition above the change is `_clean_one` (line 1424).

OLD:
`````text
    worktree_removed = _clean_worktree_and_branch(data, force, log)
    _clean_stashes(data, slug, worktree_removed, force, log)
`````

NEW:
`````text
    worktree_removed = _clean_worktree_and_branch(data, slug, force, log)
    _clean_stashes(data, slug, worktree_removed, force, log)
`````

## PAIR 8
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 248-251 at the base; the nearest definition above the change is `test_force_text_of_a_worktree_dirtywork_does_not_manage` (line 242).

OLD:
`````text
    assert _kept_dir_line(run_dir, SKIPS) in out


# ---- a worktree name that reads as a glob pattern ----
`````

NEW:
`````text
    assert _kept_dir_line(run_dir, SKIPS) in out


@pytest.mark.parametrize("why", ["dirty", "commits", "unknown", "dead"])
def test_every_line_that_asks_for_force_says_what_it_removes(tmp_path, repo, monkeypatch, capsys, why):
    extra = {"unknown": {"base_commit": None},
             "dead": {"status": "running", "host_pid": 999999}}.get(why, {})
    wt, _, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok", **extra)
    if why == "dirty":
        (wt / "new.txt").write_text("x")
    if why == "commits":
        _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "--allow-empty", "-m", "w")
    own = _stash(wt, "slug1")
    rc, out = _clean(capsys)
    line = next(text for text in out if "pass --force" in text)
    end = "" if why == "dead" else ")"
    assert line.endswith(f"; it {_removes(wt)}, and {_deletes(own)}{LOOK}{end}") and SKIPS not in line
    assert rc == 1 and own.exists()


def test_a_dead_run_that_force_takes_nothing_from_gets_the_short_line(tmp_path, repo, monkeypatch, capsys):
    _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok", resumed_by="newer",
           status="running", host_pid=999999)
    _, out = _clean(capsys)
    assert out == ["skip: 'slug1': status is 'running' with a dead host process -- pass --force to "
                   "confirm cleanup"]


# ---- a worktree name that reads as a glob pattern ----
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 290-292 at the base; the nearest definition above the change is `test_absent_volume_and_a_dirty_worktree_print_the_new_line` (line 285).

OLD:
`````text
    out = capsys.readouterr().out.splitlines()
    assert f"skip-worktree: '{wt}': has uncommitted changes (pass --force to remove anyway)" in out
    assert _kept_dir(run_dir, _does(wt)) in out
`````

NEW:
`````text
    out = capsys.readouterr().out.splitlines()
    assert (f"skip-worktree: '{wt}': has uncommitted changes (pass --force to remove anyway; it "
            f"{_removes(wt)}{LOOK})") in out
    assert _kept_dir(run_dir, _does(wt)) in out
`````

## PAIR 10
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 360-362 at the base; the nearest definition above the change is `test_dead_running_run_without_the_risk_keeps_the_old_refusal` (line 357).

OLD:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    assert capsys.readouterr().out.splitlines() == [OLD_DEAD]
    assert rc == 1
`````

NEW:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    assert capsys.readouterr().out.splitlines() == [f"{OLD_DEAD}; it {_removes(wt)}{LOOK}"]
    assert rc == 1
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_clean_keeps_unexported_volume.py` (expect `76 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief F22: a volume or container Docker does not remove is reported with Docker's reply

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief F22 of 22. Briefs F01 to F21 are already in this tree. This brief: a volume or container that docker does not remove is reported with docker's reply, and a volume with the in-use note. The tests change with it.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1115-1116 at the base; the nearest definition above the change is `_clean_docker_resource` (line 1070).

OLD:
`````text
        return
    log.append((f"removed-{kind}" if rm.returncode == 0 else f"skip-{kind}", name))
`````

NEW:
`````text
        return
    if rm.returncode == 0:
        log.append((f"removed-{kind}", name))
        return
    said = rm.output.decode("utf-8", errors="replace").strip()
    why = f"'{name}': docker did not remove it" + (f": {said}" if said else "")
    if kind == "volume":
        why += f". {volume_in_use_note(slug)}"
    log.append((f"skip-{kind}", why))
`````

## PAIR 2
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 100-103 at the base; the nearest definition above the change is `test_a_failed_then_a_good_export_of_a_killed_run_resumes_without_feedback` (line 86). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"


LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"
`````

NEW:
`````text
SKIPS = "skips the check that keeps a volume with no finished export"
LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"
`````

## PAIR 3
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 273-276 at the base; the nearest definition above the change is `test_a_dead_run_that_force_takes_nothing_from_gets_the_short_line` (line 268).

OLD:
`````text
                   "confirm cleanup"]


# ---- a worktree name that reads as a glob pattern ----
`````

NEW:
`````text
                   "confirm cleanup"]


# ---- docker does not remove the volume ----

IN_USE = b"Error response from daemon: remove dw-slug1-work: volume is in use - [abc]\n"


def test_skip_volume_line_carries_dockers_reply_and_the_note(tmp_path, repo, monkeypatch, capsys):
    _, _, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok")
    fake.script(["volume", "rm"], FakeCaptured(1, IN_USE))
    rc, out = _clean(capsys)
    assert (f"skip-volume: 'dw-slug1-work': docker did not remove it: {IN_USE.decode().strip()}. "
            f"{in_use()}") in out
    assert rc == 1


def test_export_warning_for_a_volume_that_stays_has_the_note(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    inner = runs.docker_cli.run
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: (
        FakeCaptured(1, IN_USE) if argv[:2] == ["volume", "rm"] else inner(argv, timeout)))
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (f"docker volume dw-slug1-work could not be removed; remove it with: docker volume rm "
            f"dw-slug1-work. {in_use()}\n") in capsys.readouterr().err


def test_the_volume_is_looked_into_with_the_runs_own_image(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", image="mine:1")
    shutil.rmtree(wt)
    _, out = _clean(capsys)
    assert any("docker run --rm -v dw-slug1-work:/work:ro mine:1 ls -la /work" in text for text in out)


# ---- a worktree name that reads as a glob pattern ----
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py` (expect `39 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G01: a predicate for a run whose worker never started

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G01 of 11. This brief: a new predicate says when a run's worker never started (only a transcript that proves it counts); the note printed when a Docker run stops no longer sends such a run to `runs export`, and such a run no longer counts as a later run in a shared worktree.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/sandbox/docker.py`, `tests/test_clean_and_export_texts.py`, `tests/test_docker_finalize_keeps_volume.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_worker_never_started.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 87-90 at the base; the nearest definition above the change is `no_finished_export` (line 85).

OLD:
`````text
    return bool(run.get("volume")) and run.get("export_status") != "ok"


def later_run_in_worktree(runs_dir: Path, run: dict, slug: str) -> str | None:
`````

NEW:
`````text
    return bool(run.get("volume")) and run.get("export_status") != "ok"


def worker_never_started(run_dir: Path, run: dict) -> bool:
    """A Docker run with no finished export whose transcript proves that the worker never started: it
    can be read, every line of it that is not empty is an event, and none is run_start, assistant or
    tool_result. Its volume can hold only a copy of the repository or, for a resume, of the worktree."""
    if not no_finished_export(run):
        return False
    try:
        with open(Path(run_dir) / "transcript.jsonl", "r", encoding="utf-8") as fh:
            return all(json.loads(line).get("event") not in ("run_start", "assistant", "tool_result")
                       for line in fh if line.strip())
    except (OSError, ValueError, AttributeError):  # AttributeError: a line that is not an object
        return False


def _brought_no_work(run_dir: Path, run: dict) -> bool:
    """True for a run that never started and is not running now: a live one is still in its setup."""
    if run.get("status") == "running" and pid_alive(run.get("host_pid")):
        return False
    return worker_never_started(run_dir, run)


def later_run_in_worktree(runs_dir: Path, run: dict, slug: str) -> str | None:
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 93-95 at the base; the nearest definition above the change is `later_run_in_worktree` (line 90).

OLD:
`````text
    in from its start and, with a finished export, as late as that export: `runs export` of an earlier run
    can be after this one started. Times are UTC ISO text, so text order is time order."""
    worktree = run.get("worktree")
`````

NEW:
`````text
    in from its start and, with a finished export, as late as that export: `runs export` of an earlier run
    can be after this one started. Times are UTC ISO text, so text order is time order. A run that never
    started brought no work in, so it does not count."""
    worktree = run.get("worktree")
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 98-100 at the base; the nearest definition above the change is `later_run_in_worktree` (line 90).

OLD:
`````text
        other = None if run_dir.name == slug else _run_json_or_none(run_dir)
        if other is None or other.get("worktree") != worktree:
            continue
`````

NEW:
`````text
        other = None if run_dir.name == slug else _run_json_or_none(run_dir)
        if other is None or other.get("worktree") != worktree or _brought_no_work(run_dir, other):
            continue
`````

## PAIR 4
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 104-105 at the base; the nearest definition above the change is `later_run_in_worktree` (line 90).

OLD:
`````text
            last_time, last = came_in, run_dir.name
    return last or run.get("resumed_by")
`````

NEW:
`````text
            last_time, last = came_in, run_dir.name
    if last or not run.get("resumed_by"):
        return last
    resumed_by = Path(runs_dir) / run["resumed_by"]
    record = _run_json_or_none(resumed_by)
    return None if record is not None and _brought_no_work(resumed_by, record) else run["resumed_by"]
`````

## PAIR 5
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 49-51 at the base.

OLD:
`````text
from ..workspace import host_read_tree
from ..resume import earlier_content_note, finish_by_hand_note, stash_dir_for
from . import strays
`````

NEW:
`````text
from ..workspace import host_read_tree
from ..resume import earlier_content_note, finish_by_hand_note, stash_dir_for, worker_never_started
from . import strays
`````

## PAIR 6
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 419-422 at the base; the nearest definition above the change is `_stop_volume` (line 415).

OLD:
`````text
            if self._exported is None:
                why = (f"the export did not finish. If the worktree is missing the work, run "
                       f"`dirtywork runs export {self._slug}` to recover it.")
                why += earlier_content_note(self._worktree, self._slug)
`````

NEW:
`````text
            if self._exported is None:
                if worker_never_started(self.run_dir, {"volume": self.volume}):  # runs export refuses it
                    why = "the export did not finish. The worker never started."
                else:
                    why = (f"the export did not finish. If the worktree is missing the work, run "
                           f"`dirtywork runs export {self._slug}` to recover it.")
                why += earlier_content_note(self._worktree, self._slug)
`````

## PAIR 7
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 36-37 at the base; the nearest definition above the change is `_end` (line 36).

OLD:
`````text
def _end(run_dir, status):
    (run_dir / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": status}) + "\n")
`````

NEW:
`````text
def _end(run_dir, status):
    events = [{"event": "run_start"}, {"event": "run_end", "status": status}]
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
`````

## PAIR 8
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is lines 125-128 at the base; the nearest definition above the change is `test_a_started_run_stopped_without_finalize_keeps_the_volume` (line 112).

OLD:
`````text
        + (f" Earlier content of the worktree is at {aside}." if stash else "") + "\n")


def test_successful_finalize_still_removes_volume(started, monkeypatch):
`````

NEW:
`````text
        + (f" Earlier content of the worktree is at {aside}." if stash else "") + "\n")


def test_a_run_whose_worker_never_started_is_not_sent_to_runs_export(started, capsys):
    sb, fake, _ = started
    (sb.run_dir / "transcript.jsonl").write_text("")
    sb.export_pending = True
    sb.stop()
    assert _volume_rms(fake) == []
    assert capsys.readouterr().err == (
        f"docker volume {sb.volume} kept: the export did not finish. The worker never started.\n")


def test_successful_finalize_still_removes_volume(started, monkeypatch):
`````

## PAIR 9
FILE: tests/test_worker_never_started.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""Issue #237 and issue #238: a Docker run whose worker never started, and what `runs clean` says
about a later run's work, a branch with commits, a leftover export container and a missing volume."""
from __future__ import annotations

import contextlib
import json
import os
import shutil

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import (ResumeError, check_resumable, later_run_in_worktree, load_prior_run,
                              occupied_ways_on, stash_dir_for, worker_never_started)
from dirtywork.sandbox import docker_args
from tests.docker_fakes import _fail, _ok
from tests.test_clean_keeps_unexported_volume import _args, _setup, _volume_rms
from tests.test_runs import _export_args, _git, repo  # noqa: F401

LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"


def _transcript(run_dir, *events):
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps({"event": e}) + "\n" for e in events))


def _run(tmp_path, repo, monkeypatch, slug="slug1", *, events=(), **extra):
    extra.setdefault("export_status", "n/a")
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, slug, task="t", model="m", **extra)
    _transcript(run_dir, *events)
    return wt, run_dir, fake


def _sibling(tmp_path, slug, wt, *, events=("run_start",), **extra):
    """Another run's record that shares the worktree."""
    run_dir = tmp_path / "runs" / slug
    run_dir.mkdir(parents=True, exist_ok=True)
    data = {"slug": slug, "worktree": str(wt), "volume": f"dw-{slug}-work", "status": "interrupted",
            "sandbox": "docker", "export_status": "n/a", **extra}
    (run_dir / "run.json").write_text(json.dumps(data))
    _transcript(run_dir, *events)
    return run_dir


# ---- the predicate ----


@pytest.mark.parametrize("write, never", [
    (lambda p: None, False),                                        # missing
    (lambda p: p.mkdir(), False),                                   # cannot be read
    (lambda p: p.write_bytes(b"\xff\xfe\n"), False),                # cannot be read
    (lambda p: p.write_text(""), True),
    (lambda p: p.write_text('{"event": "sandbox_reset"}\n\n'), True),
    (lambda p: p.write_text('{"event": "sandbox_reset"}\n{"event": "run_e'), False),
    (lambda p: p.write_bytes(b"\0\0\0"), False),
    (lambda p: p.write_text("5\n"), False),
    (lambda p: p.write_text('{"event": "run_start"}\n'), False),
    (lambda p: p.write_text('{"event": "assistant"}\n'), False),
    (lambda p: p.write_text('{"event": "tool_result"}\n'), False),
])
def test_never_started_means_a_transcript_that_proves_it(tmp_path, write, never):
    write(tmp_path / "transcript.jsonl")
    assert worker_never_started(tmp_path, {"volume": "v", "export_status": "n/a"}) is never


@pytest.mark.parametrize("run", [{"volume": "v", "export_status": "ok"}, {"export_status": "n/a"}])
def test_a_finished_export_or_no_volume_is_not_the_never_started_state(tmp_path, run):
    _transcript(tmp_path)
    assert not worker_never_started(tmp_path, run)
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_worker_never_started.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_docker_finalize_keeps_volume.py tests/test_worker_never_started.py` (expect `66 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G02: resume says that a worktree may hold another run's work

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G02 of 11. Brief G01 is already in this tree. This brief: `resume` says that a worktree another run came into "may hold" that run's work, said by one helper; the two ways on for an occupied worktree read as one sentence.

Touch ONLY these files: `dirtywork/resume.py`, `tests/test_resume_refuses_unexported_run.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 54-57 at the base; the nearest definition above the change is `occupied_ways_on` (line 52).

OLD:
`````text
    period). `then` is what follows either way, for a caller that has a further step."""
    return (f"Either move everything except the .git file out of the worktree to a place you keep (do not "
            f"delete it), run 'dirtywork runs export {slug}'{then}; or, if you have checked that all of the "
            f"work is in the worktree, remove the volume with 'docker volume rm {volume}'{then}. "
`````

NEW:
`````text
    period). `then` is what follows either way, for a caller that has a further step."""
    joined = "," if then else " and"  # with a further step the two moves are a list of three
    return (f"Either move everything except the .git file out of the worktree to a place you keep (do not "
            f"delete it){joined} run 'dirtywork runs export {slug}'{then}; or, if you have checked that all of the "
            f"work is in the worktree, remove the volume with 'docker volume rm {volume}'{then}. "
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 131-134 at the base; the nearest definition above the change is `later_run_in_worktree` (line 111).

OLD:
`````text
    return None if record is not None and _brought_no_work(resumed_by, record) else run["resumed_by"]


def export_worktree_state(run: dict, slug: str, later: str | None = None) -> str:
`````

NEW:
`````text
    return None if record is not None and _brought_no_work(resumed_by, record) else run["resumed_by"]


def may_hold(later: str | None, earlier: str | None = None) -> str:
    """What is said about a worktree that another run came into: the records do not prove more. With no
    `later` run it is about `earlier`, the run that a never-started one was resumed from: other resumes
    of that run can have come in between the two."""
    return f"may hold the work of run {later or f'{earlier} or of a later run'}"


def export_worktree_state(run: dict, slug: str, later: str | None = None) -> str:
`````

## PAIR 3
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 352-354 at the base; the nearest definition above the change is `_volume_refusal` (line 345).

OLD:
`````text
    if state == "later-run":
        return (f"{head}, and the files in the worktree may be the work of run {later}. Run {export_it} "
                f"first: it says what to move out of the worktree")
`````

NEW:
`````text
    if state == "later-run":
        return (f"{head}, and the worktree {may_hold(later)}. Run {export_it} "
                f"first: it says what to move out of the worktree")
`````

## PAIR 4
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 404-406 at the base; the nearest definition above the change is `check_resumable` (line 383).

OLD:
`````text
        return (f"{_lost_volume_head(prior)}its work cannot be exported; going on from the files in the "
                f"worktree, which may be the work of run {later}")
    if state == "occupied":
`````

NEW:
`````text
        return (f"{_lost_volume_head(prior)}its work cannot be exported; going on from the files in the "
                f"worktree, which {may_hold(later)}")
    if state == "occupied":
`````

## PAIR 5
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 48-49 at the base; the nearest definition above the change is `_gone_later` (line 47).

OLD:
`````text
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so its work cannot "
            f"be exported; going on from the files in the worktree, which may be the work of run {later}")
`````

NEW:
`````text
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so its work cannot "
            f"be exported; going on from the files in the worktree, which may hold the work of run {later}")
`````

## PAIR 6
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 52-54 at the base; the nearest definition above the change is `_export_first_later` (line 52).

OLD:
`````text
def _export_first_later(later):
    return (f"{HEAD}, and the files in the worktree may be the work of run {later}. Run 'dirtywork runs "
            f"export s1' first: it says what to move out of the worktree")
`````

NEW:
`````text
def _export_first_later(later):
    return (f"{HEAD}, and the worktree may hold the work of run {later}. Run 'dirtywork runs "
            f"export s1' first: it says what to move out of the worktree")
`````

## PAIR 7
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 350-352 at the base; the nearest definition above the change is `test_main_prints_the_notice_when_it_goes_on_from_a_later_runs_files` (line 346).

OLD:
`````text
    notice = ("warning: run slug1 has no finished export and its docker volume dw-slug1-work does not exist, so "
              "its work cannot be exported; going on from the files in the worktree, which may be the work of "
              "run slug2\n")
`````

NEW:
`````text
    notice = ("warning: run slug1 has no finished export and its docker volume dw-slug1-work does not exist, so "
              "its work cannot be exported; going on from the files in the worktree, which may hold the work of "
              "run slug2\n")
`````

## PAIR 8
FILE: tests/test_resume_refuses_unexported_run.py
KIND: edit_file
old is lines 366-368 at the base; the nearest definition above the change is `test_the_advice_without_a_volume_leads_on` (line 356).

OLD:
`````text
    notice = check_resumable(load_prior_run(slug0))  # accepted, and not "resume slug1 instead"
    assert notice.endswith("going on from the files in the worktree, which may be the work of run slug1")
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
`````

NEW:
`````text
    notice = check_resumable(load_prior_run(slug0))  # accepted, and not "resume slug1 instead"
    assert notice.endswith("going on from the files in the worktree, which may hold the work of run slug1")
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
`````

## PAIR 9
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is line 69 at the base; the nearest definition above the change is `test_a_finished_export_or_no_volume_is_not_the_never_started_state` (line 67).

OLD:
`````text
    assert not worker_never_started(tmp_path, run)
`````

NEW:
`````text
    assert not worker_never_started(tmp_path, run)


@pytest.mark.parametrize("extra, later", [
    ({}, None), ({"status": "running", "host_pid": "me"}, "b"), ({"export_status": "ok"}, "b")])
def test_a_run_that_never_started_brought_no_work_in(tmp_path, extra, later):
    wt = tmp_path / "wt"
    if extra.get("host_pid"):
        extra = dict(extra, host_pid=os.getpid())
    _sibling(tmp_path, "b", wt, events=(), started="2026-01-02", **extra)
    a = {"worktree": str(wt), "started": "2026-01-01", "resumed_by": "b"}
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


@pytest.mark.parametrize("then, sentence", [
    ("", "(do not delete it) and run 'dirtywork runs export s'; or"),
    (" and then resume", "(do not delete it), run 'dirtywork runs export s' and then resume; or"),
])
def test_the_two_ways_on_read_as_a_sentence(then, sentence):
    assert sentence in occupied_ways_on("s", "v", then)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume_refuses_unexported_run.py tests/test_worker_never_started.py` (expect `78 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of G02

~~~~~~~~text
Almost done. The other files are right. 1 edit(s) are still missing or not exact. Make exactly these, one edit_file call each, in order, with the arguments path, old_string (the OLD block) and new_string (the NEW block). Where NEW has fewer lines than OLD, the other lines go away. Copy every character as shown. Change nothing else, then run the full test suite once and finish.

## EDIT 1
path: `tests/test_worker_never_started.py`

OLD:
`````text
from dirtywork import rundir, runs
from dirtywork.resume import (ResumeError, check_resumable, later_run_in_worktree, load_prior_run,
                              may_hold, occupied_ways_on, stash_dir_for, worker_never_started)
from dirtywork.sandbox import docker_args
from tests.docker_fakes import _fail, _ok
`````

NEW:
`````text
from dirtywork import rundir, runs
from dirtywork.resume import (ResumeError, check_resumable, later_run_in_worktree, load_prior_run,
                              occupied_ways_on, stash_dir_for, worker_never_started)
from dirtywork.sandbox import docker_args
from tests.docker_fakes import _fail, _ok
`````
~~~~~~~~

### Brief G03: runs export and runs clean say may hold, and name a later run

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G03 of 11. Briefs G01 to G02 are already in this tree. This brief: `runs export` and `runs clean` use the same "may hold the work of run" words; the kept-volume text and the `--force` text of `runs clean` name a later run.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_keeps_unexported_volume.py`, `tests/test_export_finishes_interrupted_resume.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 29-31 at the base.

OLD:
`````text
                     worktree_belongs_to_repo, worktree_state_and_later,
                     occupied_ways_on, volume_in_use_note)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
                     worktree_belongs_to_repo, worktree_state_and_later,
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 778-781 at the base; the nearest definition above the change is `_export_refusal` (line 744).

OLD:
`````text
        return (f"run '{later}' was started in worktree {worktree}, or exported into it, after '{slug}' was "
                f"started, so the files there may be the work of '{later}', and this command will not "
                f"replace them. If '{later}' is still running, wait for it first. {move_out}")
    return None
`````

NEW:
`````text
        return (f"run '{later}' was started in worktree {worktree}, or exported into it, after '{slug}' was "
                f"started, so the worktree {may_hold(later)}, and this command will not "
                f"replace what is there. If '{later}' is still running, wait for it first. {move_out}")
    return None
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1384-1386 at the base; the nearest definition above the change is `_force_does` (line 1378).

OLD:
`````text
    if fate == "removes":
        takes.append(f"removes the worktree {data['worktree']} with any uncommitted changes in it")
    stashes = _stash_targets(data, slug, fate != "keeps")
`````

NEW:
`````text
    if fate == "removes":
        later = later_run_in_worktree(rundir.RUNS_DIR, data, slug)
        whose = f", which {may_hold(later)}," if later else ""
        takes.append(f"removes the worktree {data['worktree']}{whose} with any uncommitted changes in it")
    stashes = _stash_targets(data, slug, fate != "keeps")
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1419-1421 at the base; the nearest definition above the change is `_keep_volume_why` (line 1411).

OLD:
`````text
        try:
            state, _ = worktree_state_and_later(rundir.RUNS_DIR, data, slug)
        except OSError:
`````

NEW:
`````text
        try:
            state, later = worktree_state_and_later(rundir.RUNS_DIR, data, slug)
        except OSError:
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1431-1432 at the base; the nearest definition above the change is `_keep_volume_why` (line 1411).

OLD:
`````text
                f"{data.get('image') or docker_args.DEFAULT_IMAGE} ls -la /work'")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
`````

NEW:
`````text
                f"{data.get('image') or docker_args.DEFAULT_IMAGE} ls -la /work'")
    if state == "later-run":
        return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is: it "
                f"{may_hold(later)} -- run it to see what to move")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
`````

## PAIR 6
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 78-81 at the base; the nearest definition above the change is `_t3` (line 76).

OLD:
`````text
            f"as it is -- run it to see why")


def _skip(text, slug="slug1"):
`````

NEW:
`````text
            f"as it is -- run it to see why")


def _t5(slug, status, later="newer"):
    return (f"{_head(slug, status)}, and 'dirtywork runs export {slug}' would refuse the worktree as it is: "
            f"it may hold the work of run {later} -- run it to see what to move")


def _skip(text, slug="slug1"):
`````

## PAIR 7
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 175-176 at the base; the nearest definition above the change is `test_late_window_of_a_run_a_later_run_resumed_gets_the_third_text` (line 175).

OLD:
`````text
def test_late_window_of_a_run_a_later_run_resumed_gets_the_third_text(tmp_path, repo, monkeypatch,
                                                                       capsys):
`````

NEW:
`````text
def test_late_window_of_a_run_a_later_run_resumed_names_that_run(tmp_path, repo, monkeypatch,
                                                                       capsys):
`````

## PAIR 8
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 180-181 at the base; the nearest definition above the change is `test_late_window_of_a_run_a_later_run_resumed_gets_the_third_text` (line 175).

OLD:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"), SKIPS)
`````

NEW:
`````text
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _skip(_t5("slug1", "n/a")), SKIPS)
`````

## PAIR 9
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 319-321 at the base; the nearest definition above the change is `test_force_with_a_skip_prints_the_old_line` (line 309).

OLD:
`````text
@pytest.mark.parametrize("state, text", [
    ("pristine", _t1), ("prior", _t1), ("occupied", _t2), ("occupied-resumed", _t3),
    ("stash-blocked", _t3), ("missing", _t4), ("none", _t3)])
`````

NEW:
`````text
@pytest.mark.parametrize("state, text", [
    ("pristine", _t1), ("prior", _t1), ("occupied", _t2), ("occupied-resumed", _t5),
    ("stash-blocked", _t3), ("missing", _t4), ("none", _t3)])
`````

## PAIR 10
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 412-414 at the base; the nearest definition above the change is `test_the_first_text_is_printed_exactly_when_the_real_export_goes_on` (line 397).

OLD:
`````text
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state in ("stash-blocked", "later-run"))
    assert (_skip(_t4("slug1", "n/a")) in out) == (state == "missing")
`````

NEW:
`````text
    assert (_second("slug1", "n/a") in out) == (state == "occupied")
    assert (_third("slug1", "n/a") in out) == (state == "stash-blocked")
    assert (_skip(_t5("slug1", "n/a")) in out) == (state == "later-run")
    assert (_skip(_t4("slug1", "n/a")) in out) == (state == "missing")
`````

## PAIR 11
FILE: tests/test_export_finishes_interrupted_resume.py
KIND: edit_file
old is lines 34-36 at the base; the nearest definition above the change is `_later_refusal` (line 33).

OLD:
`````text
    return (f"error: run '{later}' was started in worktree {wt}, or exported into it, after '{slug}' was "
            f"started, so the files there may be the work of '{later}', and this command will not replace "
            f"them. If '{later}' is still running, wait for it first. {move_out_text(slug)}\n")
`````

NEW:
`````text
    return (f"error: run '{later}' was started in worktree {wt}, or exported into it, after '{slug}' was "
            f"started, so the worktree may hold the work of run {later}, and this command will not replace "
            f"what is there. If '{later}' is still running, wait for it first. {move_out_text(slug)}\n")
`````

## PAIR 12
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 42-45 at the base; the nearest definition above the change is `_sibling` (line 34).

OLD:
`````text
    return run_dir


# ---- the predicate ----
`````

NEW:
`````text
    return run_dir


def _clean(capsys, slug="slug1", force=False):
    rc = runs.cmd_clean(_args(slug, force=force))
    return rc, capsys.readouterr().out


# ---- the predicate ----
`````

## PAIR 13
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 80-83 at the base; the nearest definition above the change is `test_a_run_that_never_started_brought_no_work_in` (line 74).

OLD:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


@pytest.mark.parametrize("then, sentence", [
`````

NEW:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


@pytest.mark.parametrize("status", ["interrupted", "running"])
def test_clean_and_force_texts_name_the_later_run(tmp_path, repo, monkeypatch, capsys, status):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), resumed_from="old",
                          status=status, host_pid=999999, started="2026-01-01")
    _sibling(tmp_path, "later", wt, export_status="ok", started="2026-01-03")
    (wt / "c.txt").write_text("c")
    rc, out = _clean(capsys)
    assert rc == 1
    assert "the worktree as it is: it may hold the work of run later" in out
    assert f"removes the worktree {wt}, which may hold the work of run later, with any" in out


@pytest.mark.parametrize("then, sentence", [
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py tests/test_export_finishes_interrupted_resume.py tests/test_worker_never_started.py` (expect `111 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G04: runs clean takes the export lock and removes a leftover export container

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G04 of 11. Briefs G01 to G03 are already in this tree. This brief: `runs clean` takes the export lock of the run, reads run.json again under it, and removes a leftover `-export` container of that run; the text about a held lock names both commands.

Touch ONLY these files: `dirtywork/rundir.py`, `dirtywork/runs.py`, `tests/test_export_lock_and_index.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/rundir.py`, not `/work/dirtywork/rundir.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 123-124 at the base; the nearest definition above the change is `ExportInProgress` (line 123).

OLD:
`````text
class ExportInProgress(OSError):
    """Another `runs export` of this run holds the export lock."""
`````

NEW:
`````text
class ExportInProgress(OSError):
    """A `runs export` or `runs clean` of this run holds the export lock."""
`````

## PAIR 2
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 171-173 at the base; the nearest definition above the change is `export_lock` (line 171).

OLD:
`````text
def export_lock(run_dir: Path):
    """Exclusive, non-waiting lock for one `runs export` of a run at a time.
    A different file from the run.json lock, which update_run_json takes while
`````

NEW:
`````text
def export_lock(run_dir: Path):
    """Exclusive, non-waiting lock for one `runs export` or `runs clean` of a run at a time.
    A different file from the run.json lock, which update_run_json takes while
`````

## PAIR 3
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 175-178 at the base; the nearest definition above the change is `export_lock` (line 171).

OLD:
`````text
    return _file_lock(run_dir / ".export.lock", 0, ExportInProgress, "export is in progress")


def write_json_atomic(path: Path, data) -> None:
`````

NEW:
`````text
    return _file_lock(run_dir / ".export.lock", 0, ExportInProgress, "export is in progress")


def export_busy_text(slug: str) -> str:
    """What a command that finds the export lock held says."""
    return f"another 'runs export' or a 'runs clean' of '{slug}' is in progress; wait for it to finish"


def write_json_atomic(path: Path, data) -> None:
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 707-710 at the base; the nearest definition above the change is `cmd_export` (line 675). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        except rundir.ExportInProgress:
            print(f"error: another 'runs export' of '{args.slug}' is in progress; "
                  f"wait for it to finish", file=sys.stderr)
            return 2
`````

NEW:
`````text
        except rundir.ExportInProgress:
            print(f"error: {rundir.export_busy_text(args.slug)}", file=sys.stderr)
            return 2
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 824-829 at the base; the nearest definition above the change is `_export_locked` (line 784). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
                                   max_worktree_files=args.max_worktree_files)
    leftover = docker_args.export_container_name(args.slug)
    clean_log: list = []
    _clean_docker_resource("container", leftover, data["repo"], args.slug, clean_log)
    if ("removed-container", leftover) in clean_log:
        print(f"removed leftover export container {leftover} from an interrupted export",
`````

NEW:
`````text
                                   max_worktree_files=args.max_worktree_files)
    leftover = _remove_leftover_export_container(data["repo"], args.slug)
    if leftover:
        print(f"removed leftover export container {leftover} from an interrupted export",
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1123-1126 at the base; the nearest definition above the change is `_clean_docker_resource` (line 1070).

OLD:
`````text
    log.append((f"skip-{kind}", why))


def _worktree_is_dirty(worktree: str) -> bool:
`````

NEW:
`````text
    log.append((f"skip-{kind}", why))


def _remove_leftover_export_container(repo: str, slug: str) -> str | None:
    """Remove the run's `-export` container, with the label check; its name when it was removed. The
    caller holds the run's export lock, so no live export owns it. It holds no data, and a container
    that stays shows up again as "volume is in use"."""
    name = docker_args.export_container_name(slug)
    log: list = []
    _clean_docker_resource("container", name, repo, slug, log)
    return name if ("removed-container", name) in log else None


def _worktree_is_dirty(worktree: str) -> bool:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1452-1453 at the base; the nearest definition above the change is `_clean_one` (line 1441).

OLD:
`````text
        return log
    is_stale, why_not = _staleness(slug, data, force)
`````

NEW:
`````text
        return log
    try:
        with rundir.export_lock(run_dir):  # a live export owns its container and reads the volume
            log, done = _clean_locked(slug, force=force)
    except rundir.ExportInProgress:
        return [("skip", rundir.export_busy_text(slug))]
    except OSError as e:
        return [("skip", f"'{slug}': cannot clean: {e}")]
    if done:  # after the lock: Windows cannot delete the lock file while it is open
        _clean_run_dir(run_dir, keep_transcript, log)
    return log


def _clean_locked(slug: str, *, force: bool) -> tuple:
    """The part of _clean_one that runs while the export lock is held: (log, whether the run dir may go)."""
    log: list = []
    try:
        run_dir, data = _open_run(slug)  # an export may have changed it before the lock was taken
    except RunsError as e:
        return [("skip", str(e))], False
    is_stale, why_not = _staleness(slug, data, force)
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1455-1456 at the base; the nearest definition above the change is `_clean_one` (line 1441).

OLD:
`````text
        log.append(("skip", f"'{slug}': {why_not}"))
        return log
`````

NEW:
`````text
        log.append(("skip", f"'{slug}': {why_not}"))
        return log, False
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1462-1463 at the base; the nearest definition above the change is `_clean_one` (line 1441).

OLD:
`````text
    if data.get("volume"):
        _clean_docker_resource("volume", data["volume"], repo, slug, log,
`````

NEW:
`````text
    if data.get("volume"):
        leftover = _remove_leftover_export_container(repo, slug)
        if leftover:
            log.append(("removed-container", leftover))
        _clean_docker_resource("volume", data["volume"], repo, slug, log,
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1474-1475 at the base; the nearest definition above the change is `_clean_one` (line 1441).

OLD:
`````text
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
        return log
`````

NEW:
`````text
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
        return log, False
`````

## PAIR 11
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1480-1483 at the base; the nearest definition above the change is `_clean_one` (line 1441). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
    else:
        _clean_run_dir(run_dir, keep_transcript, log)
    return log
`````

NEW:
`````text
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
        return log, False
    return log, True
`````

## PAIR 12
FILE: tests/test_export_lock_and_index.py
KIND: edit_file
old is lines 90-92 at the base; the nearest definition above the change is `slow_export` (line 75).

OLD:
`````text
        err = capsys.readouterr().err
        assert "error: another 'runs export' of 'slug1' is in progress; wait for it to finish" in err
        assert calls == []
`````

NEW:
`````text
        err = capsys.readouterr().err
        assert ("error: another 'runs export' or a 'runs clean' of 'slug1' is in progress; "
                "wait for it to finish") in err
        assert calls == []
`````

## PAIR 13
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 85-88 at the base; the nearest definition above the change is `test_a_run_that_never_started_brought_no_work_in` (line 79).

OLD:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


@pytest.mark.parametrize("status", ["interrupted", "running"])
`````

NEW:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


def test_run_json_is_read_again_under_the_lock(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",))

    @contextlib.contextmanager
    def an_export_finished_first(_run_dir):
        data = json.loads((run_dir / "run.json").read_text())
        (run_dir / "run.json").write_text(json.dumps(dict(data, export_status="ok")))
        yield

    monkeypatch.setattr(runs.rundir, "export_lock", an_export_finished_first)
    rc, out = _clean(capsys)
    assert rc == 0, out
    assert len(_volume_rms(fake)) == 1


@pytest.mark.parametrize("status", ["interrupted", "running"])
`````

## PAIR 14
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 97-100 at the base; the nearest definition above the change is `test_clean_and_force_texts_name_the_later_run` (line 89).

OLD:
`````text
    assert f"removes the worktree {wt}, which may hold the work of run later, with any" in out


@pytest.mark.parametrize("then, sentence", [
`````

NEW:
`````text
    assert f"removes the worktree {wt}, which may hold the work of run later, with any" in out


@pytest.mark.parametrize("labels_match", [True, False])
def test_clean_removes_only_its_own_leftover_export_container(
        tmp_path, repo, monkeypatch, capsys, labels_match):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    slug = "slug1" if labels_match else "other"
    fake.script(["inspect"], _ok(f"{slug}\t{docker_args.repo_label(repo)}".encode()))
    rc, out = _clean(capsys)
    assert rc == 0, out
    removed = ["rm", "-f", "dw-slug1-export"] in [c[0] for c in fake.calls]
    assert removed is labels_match
    assert ("removed-container: dw-slug1-export" in out) is labels_match


def test_clean_waits_for_an_export_in_progress(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",))
    with rundir.export_lock(run_dir):
        rc, out = _clean(capsys, force=True)
    assert rc == 1
    assert ("skip: another 'runs export' or a 'runs clean' of 'slug1' is in progress; "
            "wait for it to finish\n") in out
    assert fake.calls == [] and run_dir.exists() and wt.exists()


@pytest.mark.parametrize("then, sentence", [
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_lock_and_index.py tests/test_worker_never_started.py` (expect `33 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G05: one function decides what runs clean does with the branch

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G05 of 11. Briefs G01 to G04 are already in this tree. This brief: one function decides what `runs clean` does with the run's branch (delete, absent, or leave with the reason); a branch that does not exist is reported as absent, and a branch git does not delete is reported with git's reason.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1160-1165 at the base; the nearest definition above the change is `_worktree_checked_out_branch` (line 1160). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
def _worktree_checked_out_branch(repo: str, worktree):
    """The short branch name `git worktree list --porcelain` records for
    `worktree`, read BEFORE any removal so `git branch -D` only ever targets
    the branch actually checked out there -- run.json is data, not authority.
    None for a detached HEAD or a worktree git does not know about."""
    try:
`````

NEW:
`````text
def _worktree_branches(repo: str) -> dict | None:
    """{resolved worktree path: short branch name} from `git worktree list --porcelain`, without
    detached worktrees; None when git cannot be asked."""
    try:
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1171-1177 at the base; the nearest definition above the change is `_worktree_checked_out_branch` (line 1160). NEW is 4 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        return None
    try:
        target = str(Path(worktree).resolve())
    except OSError:
        return None
    current = None
    for line in cp.stdout.splitlines():
`````

NEW:
`````text
        return None
    branches, current = {}, None
    for line in cp.stdout.splitlines():
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1182-1185 at the base; the nearest definition above the change is `_worktree_checked_out_branch` (line 1160).

OLD:
`````text
                current = None
        elif line.startswith("branch refs/heads/") and current == target:
            return line[len("branch refs/heads/"):]
    return None
`````

NEW:
`````text
                current = None
        elif line.startswith("branch refs/heads/") and current:
            branches[current] = line[len("branch refs/heads/"):]
    return branches


def _worktree_checked_out_branch(repo: str, worktree):
    """The short branch name `git worktree list --porcelain` records for
    `worktree`, read BEFORE any removal so `git branch -D` only ever targets
    the branch actually checked out there -- run.json is data, not authority.
    None for a detached HEAD or a worktree git does not know about."""
    try:
        target = str(Path(worktree).resolve())
    except OSError:
        return None
    return (_worktree_branches(repo) or {}).get(target)


def _branch_fate(data: dict, fate: str) -> tuple[str, str | None]:
    """What a clean does with the run's branch, given what it does with the worktree (_worktree_fate),
    changing nothing: "delete", "absent", or "leave" with the reason, when there is one. Ask before the
    worktree is removed: afterwards git can no longer say which branch it had checked out."""
    branch, repo, worktree = data.get("branch"), data.get("repo", ""), data.get("worktree")
    if not branch or fate == "keeps":
        return "leave", None
    try:
        ref = subprocess.run(["git", "-C", str(repo), "show-ref", "--verify", "--quiet",
                              f"refs/heads/{branch}"], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        return "leave", str(e)
    if ref.returncode == 1:
        return "absent", None
    if fate == "removes":
        actual = _worktree_checked_out_branch(repo, worktree)
        if actual != branch:
            return "leave", f"not the branch checked out in {worktree} (was {actual or 'detached'})"
        return "delete", None
    # the worktree is already gone: only dirtywork's own branch, checked out nowhere else
    if not str(branch).startswith("dirtywork/"):
        return "leave", "not a dirtywork/* branch -- left alone"
    branches = _worktree_branches(repo)
    if branches is None:
        return "leave", "cannot list worktrees"
    own = str(Path(worktree).resolve())
    if any(name == branch for path, name in branches.items() if path != own):
        return "leave", "still checked out in a worktree"
    return "delete", None


def _apply_branch_fate(repo: str, branch, decided: tuple, log: list) -> None:
    decision, why = decided
    if decision == "delete":
        try:
            br = subprocess.run(["git", "-C", str(repo), "branch", "-D", str(branch)],
                                capture_output=True, text=True, timeout=10)
            why = None if br.returncode == 0 else br.stderr.strip() or "git branch -D failed"
        except (OSError, subprocess.SubprocessError) as e:
            why = str(e)
    if decision == "absent":
        log.append(("absent-branch", f"'{branch}': already gone"))
    elif why:
        log.append(("skip-branch", f"'{branch}': {why}"))
    elif decision == "delete":
        log.append(("removed-branch", str(branch)))
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1196-1223 at the base; the nearest definition above the change is `_is_dirtywork_worktree` (line 1188). NEW is 24 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    return wt.parent == managed and wt.name.startswith("dw-")


def _delete_orphaned_branch(repo: str, branch, log: list) -> None:
    """After an already-gone worktree: delete the run's branch only when it is
    dirtywork's own (`dirtywork/<slug>`) and no worktree has it checked out."""
    if not branch:
        return
    if not str(branch).startswith("dirtywork/"):
        log.append(("skip-branch", f"'{branch}': not a dirtywork/* branch -- left alone"))
        return
    try:
        cp = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"],
                            capture_output=True, text=True, timeout=10)
        if cp.returncode != 0:      # fail closed: cannot tell where the branch is checked out
            log.append(("skip-branch", f"'{branch}': cannot list worktrees ({cp.stderr.strip() or 'git error'})"))
            return
        if f"branch refs/heads/{branch}\n" in cp.stdout + "\n":
            log.append(("skip-branch", f"'{branch}': still checked out in a worktree"))
            return
        br = subprocess.run(["git", "-C", str(repo), "branch", "-D", str(branch)],
                            capture_output=True, text=True, timeout=10)
        log.append(("removed-branch" if br.returncode == 0 else "skip-branch", str(branch)))
    except (OSError, subprocess.SubprocessError) as e:
        log.append(("skip-branch", f"'{branch}': {e}"))


def _foreign_worktree(worktree: str, repo: str) -> str | None:
`````

NEW:
`````text
    return wt.parent == managed and wt.name.startswith("dw-")


def _foreign_worktree(worktree: str, repo: str) -> str | None:
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1271-1273 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1259).

OLD:
`````text
        log.append(line)
        _delete_orphaned_branch(repo, data.get("branch"), log)
        return True
`````

NEW:
`````text
        log.append(line)
        _apply_branch_fate(repo, data.get("branch"), _branch_fate(data, fate), log)
        return True
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1298-1302 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1259). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
            return False
    # Read BEFORE removal: once the worktree is gone, git can no longer say
    # which branch it had checked out.
    actual_branch = _worktree_checked_out_branch(repo, worktree)
    try:
`````

NEW:
`````text
            return False
    decided = _branch_fate(data, fate)
    try:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1311-1324 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1259). NEW is 11 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    log.append(("removed-worktree", str(worktree)))
    if branch:
        if actual_branch != branch:
            log.append(("skip-branch",
                        f"'{branch}': not the branch checked out in {worktree} "
                        f"(was {actual_branch or 'detached'})"))
        else:
            try:
                br = subprocess.run(["git", "-C", str(repo), "branch", "-D", str(branch)],
                                    capture_output=True, text=True, timeout=10)
                log.append(("removed-branch" if br.returncode == 0 else "skip-branch", str(branch)))
            except (OSError, subprocess.SubprocessError) as e:
                log.append(("skip-branch", f"'{branch}': {e}"))
    return True
`````

NEW:
`````text
    log.append(("removed-worktree", str(worktree)))
    _apply_branch_fate(repo, branch, decided, log)
    return True
`````

## PAIR 8
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 100-103 at the base; the nearest definition above the change is `an_export_finished_first` (line 92).

OLD:
`````text
    assert len(_volume_rms(fake)) == 1


@pytest.mark.parametrize("status", ["interrupted", "running"])
`````

NEW:
`````text
    assert len(_volume_rms(fake)) == 1


# ---- what happens to the branch: one answer for the text and for the deletion ----


def _branch(tmp_path, repo, monkeypatch, case):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    data = json.loads((run_dir / "run.json").read_text())
    fate = "removes"
    if case in ("gone", "absent", "in-use", "foreign"):
        _git(repo, "worktree", "remove", "--force", str(wt))
        fate = "gone"
    elif case in ("deleted-by-hand", "not-a-repo", "no-list"):  # git still lists the worktree
        shutil.rmtree(wt)
        fate = "gone"
    if case == "absent":
        _git(repo, "branch", "-D", "dirtywork/slug1")
    elif case == "in-use":
        _git(repo, "worktree", "add", str(tmp_path / "elsewhere"), "dirtywork/slug1")
    elif case == "foreign":
        _git(repo, "branch", "mine")
        data["branch"] = "mine"
    elif case == "switched":
        _git(wt, "checkout", "-b", "dirtywork/another")
    elif case == "not-a-repo":
        data["repo"] = str(run_dir)
    elif case == "no-list":
        monkeypatch.setattr(runs, "_worktree_branches", lambda repo: None)
    return data, fate


@pytest.mark.parametrize("case, decision, why", [
    ("there", "delete", None),
    ("gone", "delete", None),
    ("deleted-by-hand", "delete", None),
    ("not-a-repo", "leave", "cannot list worktrees"),
    ("no-list", "leave", "cannot list worktrees"),
    ("absent", "absent", None),
    ("in-use", "leave", "still checked out in a worktree"),
    ("foreign", "leave", "not a dirtywork/* branch -- left alone"),
    ("switched", "leave", "not the branch checked out"),
])
def test_what_a_clean_does_with_the_branch(tmp_path, repo, monkeypatch, case, decision, why):
    data, fate = _branch(tmp_path, repo, monkeypatch, case)
    got, said = runs._branch_fate(data, fate)
    assert got == decision
    assert said is None if why is None else why in said


def test_a_branch_that_does_not_exist_does_not_stop_a_clean(tmp_path, repo, monkeypatch, capsys):
    data, _ = _branch(tmp_path, repo, monkeypatch, "absent")
    assert "branch" not in runs._force_does(data, "slug1", guarded=False)
    rc, out = _clean(capsys)
    assert rc == 0, out
    assert "absent-branch: 'dirtywork/slug1': already gone\n" in out


def test_a_branch_git_does_not_delete_is_left_with_gits_reason(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    _git(repo, "worktree", "lock", str(wt))  # so that `git worktree prune` keeps its entry
    shutil.rmtree(wt)
    rc, out = _clean(capsys)
    assert rc == 1 and run_dir.exists()
    line = next(line for line in out.splitlines() if line.startswith("skip-branch: 'dirtywork/slug1': "))
    assert wt.name in line


@pytest.mark.parametrize("status", ["interrupted", "running"])
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `35 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G06: the --force text names a branch that has commits

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G06 of 11. Briefs G01 to G05 are already in this tree. This brief: the `--force` text of `runs clean` names a branch it deletes when that branch has commits beyond the base commit or they cannot be counted.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_and_export_texts.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1411-1412 at the base; the nearest definition above the change is `_force_does` (line 1402).

OLD:
`````text
        takes.append(f"removes the worktree {data['worktree']}{whose} with any uncommitted changes in it")
    stashes = _stash_targets(data, slug, fate != "keeps")
`````

NEW:
`````text
        takes.append(f"removes the worktree {data['worktree']}{whose} with any uncommitted changes in it")
    if _branch_fate(data, fate)[0] == "delete":
        branch = data["branch"]
        base = data.get("base_commit")
        beyond = _commits_beyond_base(data.get("repo", ""), base, branch)
        if beyond is None:
            takes.append(f"deletes branch {branch}, whose commits beyond the base commit could not be counted")
        elif beyond:
            takes.append(f"deletes branch {branch}, which has {beyond} commit(s) beyond base {str(base)[:7]}")
    stashes = _stash_targets(data, slug, fate != "keeps")
`````

## PAIR 2
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 262-264 at the base; the nearest definition above the change is `test_every_line_that_asks_for_force_says_what_it_removes` (line 251).

OLD:
`````text
    end = "" if why == "dead" else ")"
    assert line.endswith(f"; it {_removes(wt)}, and {_deletes(own)}{LOOK}{end}") and SKIPS not in line
    assert rc == 1 and own.exists()
`````

NEW:
`````text
    end = "" if why == "dead" else ")"
    goes = {"commits": "deletes branch dirtywork/slug1, which has 1 commit(s) beyond base ",
            "unknown": "deletes branch dirtywork/slug1, whose commits beyond the base commit could not be "
                       "counted"}.get(why)
    takes = f"{_removes(wt)}, and {_deletes(own)}"
    if goes:
        if why == "commits":
            goes += _git(repo, "rev-parse", "HEAD").stdout.strip()[:7]
        takes = f"{_removes(wt)}, {goes}, and {_deletes(own)}"
    assert line.endswith(f"; it {takes}{LOOK}{end}") and SKIPS not in line
    assert rc == 1 and own.exists()
`````

## PAIR 3
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 177-180 at the base; the nearest definition above the change is `test_clean_and_force_texts_name_the_later_run` (line 169).

OLD:
`````text
    assert f"removes the worktree {wt}, which may hold the work of run later, with any" in out


@pytest.mark.parametrize("labels_match", [True, False])
`````

NEW:
`````text
    assert f"removes the worktree {wt}, which may hold the work of run later, with any" in out


def test_the_force_text_names_the_branch_and_its_commits(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), status="running",
                          host_pid=999999)
    base = _git(wt, "rev-parse", "HEAD").stdout.strip()
    (wt / "a.txt").write_text("a")
    _git(wt, "add", "a.txt")
    _git(wt, "commit", "-m", "snapshot")
    said = f"deletes branch dirtywork/slug1, which has 1 commit(s) beyond base {base[:7]}"
    rc, out = _clean(capsys)
    assert said in out and LOOK in out


@pytest.mark.parametrize("labels_match", [True, False])
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_and_export_texts.py tests/test_worker_never_started.py` (expect `75 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G07: runs clean asks Docker before it gives advice about a volume

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G07 of 11. Briefs G01 to G06 are already in this tree. This brief: for a dead run with no finished export, `runs clean` asks Docker first, so no advice is about a volume that is not there.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_clean_keeps_unexported_volume.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1047-1053 at the base; the nearest definition above the change is `_staleness` (line 1036).

OLD:
`````text
        return True, None
    if no_finished_export(data):
        return False, ("status is 'running' with a dead host process; if docker volume "
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_force_does(data, slug, guarded=True)})")
    return False, ("status is 'running' with a dead host process -- "
                   f"{_pass_force(data, slug, 'confirm cleanup')}")
`````

NEW:
`````text
        return True, None
    dead = "status is 'running' with a dead host process"
    if no_finished_export(data):
        return False, f"{dead}{_dead_run_volume_why(slug, data)}"
    return False, f"{dead} -- {_pass_force(data, slug, 'confirm cleanup')}"


def _dead_run_volume_why(slug: str, data: dict) -> str:
    """The rest of the text for a dead run with no finished export. Docker is asked first, so no
    advice is about a volume that is not there."""
    volume = data["volume"]
    try:
        exists = docker_cli.volume_exists(volume)
    except Exception as e:
        return (f", and docker cannot be asked whether volume {volume} still exists ({e}). Try again when "
                f"docker answers; {_pass_force(data, slug, 'confirm cleanup')}")
    if exists:
        return (f"; docker volume {volume} still exists: {_keep_volume_why(slug, data)} (--force confirms "
                f"the cleanup; it {_force_does(data, slug, guarded=True)})")
    text = f"; docker volume {volume} does not exist, so there is nothing to export"
    worktree = data.get("worktree")
    try:
        holds_files = bool(worktree) and not export.worktree_is_pristine(Path(worktree))
    except OSError:  # gone, or it cannot be listed
        holds_files = bool(worktree) and Path(worktree).is_dir()
    if holds_files:
        text += f". What is in worktree {worktree} may be the only full copy of a run's work"
    return f"{text} -- {_pass_force(data, slug, 'confirm cleanup')}"
`````

## PAIR 2
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 124-126 at the base; the nearest definition above the change is `_dead` (line 124).

OLD:
`````text
def _dead(volume_text, does):
    return ("skip: 'slug1': status is 'running' with a dead host process; if docker volume "
            f"dw-slug1-work still exists: {volume_text} (--force confirms the cleanup; it {does})")
`````

NEW:
`````text
def _dead(volume_text, does):
    return (f"skip: 'slug1': status is 'running' with a dead host process; docker volume "
            f"dw-slug1-work still exists: {volume_text} (--force confirms "
            f"the cleanup; it {does})")
`````

## PAIR 3
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: edit_file
old is lines 349-351 at the base; the nearest definition above the change is `test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text` (line 327).

OLD:
`````text
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
    assert fake.calls == [] and run_dir.exists()
    assert rc == 1
`````

NEW:
`````text
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"), does)]
    assert _volume_rms(fake) == [] and run_dir.exists()
    assert rc == 1
`````

## PAIR 4
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 100-103 at the base; the nearest definition above the change is `an_export_finished_first` (line 92).

OLD:
`````text
    assert len(_volume_rms(fake)) == 1


# ---- what happens to the branch: one answer for the text and for the deletion ----
`````

NEW:
`````text
    assert len(_volume_rms(fake)) == 1


def test_a_dead_run_without_a_volume_keeps_the_word_about_files_in_the_worktree(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",), status="running",
                             host_pid=999999)
    fake.script(["volume", "inspect"], _fail(b"Error: No such volume: dw-slug1-work"))
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    (wt / "work.txt").write_text("x")
    rc, out = _clean(capsys)
    assert f"What is in worktree {wt} may be the only full copy of a run's work" in out


# ---- what happens to the branch: one answer for the text and for the deletion ----
`````

## PAIR 5
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 212-215 at the base; the nearest definition above the change is `test_clean_waits_for_an_export_in_progress` (line 205).

OLD:
`````text
    assert fake.calls == [] and run_dir.exists() and wt.exists()


@pytest.mark.parametrize("then, sentence", [
`````

NEW:
`````text
    assert fake.calls == [] and run_dir.exists() and wt.exists()


@pytest.mark.parametrize("answer, said", [
    (_fail(b"Error: No such volume: dw-slug1-work"),
     "docker volume dw-slug1-work does not exist, so there is nothing to export"),
    (_fail(b"Cannot connect to the Docker daemon"),
     "docker cannot be asked whether volume dw-slug1-work still exists (Cannot connect to the Docker "
     "daemon). Try again when docker answers"),
])
def test_a_dead_run_gets_no_volume_advice_without_a_volume(tmp_path, repo, monkeypatch, capsys,
                                                           answer, said):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, events=("run_start",), status="running",
                             host_pid=999999)
    fake.script(["volume", "inspect"], answer)
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    rc, out = _clean(capsys)
    assert rc == 1 and said in out
    assert "docker run" not in out and "runs export" not in out


@pytest.mark.parametrize("then, sentence", [
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py tests/test_worker_never_started.py` (expect `79 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G08: resume and runs export refuse a run whose worker never started

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G08 of 11. Briefs G01 to G07 are already in this tree. This brief: `resume` and `runs export` refuse a run whose worker never started, before Docker is asked or anything is moved, and say how to go on.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/runs.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 350-353 at the base; the nearest definition above the change is `preflight_run_worktree` (line 328).

OLD:
`````text
        raise ResumeError(_stash_refusal(prior, stashes, gerund))


def _volume_refusal(prior: dict, state: str, later: str | None) -> str:
`````

NEW:
`````text
        raise ResumeError(_stash_refusal(prior, stashes, gerund))


def never_started_way_on(runs_dir: Path, run: dict, slug: str) -> str | None:
    """How to go on from a run that never started and whose worktree is there; None for a first run
    with nothing in the way."""
    worktree = Path(run["worktree"])
    stashes = find_stashes(worktree)
    if stashes:  # an export after the failed setup was cut off
        prior = dict(run, run_dir=str(Path(runs_dir) / slug))
        return _stash_refusal(prior, stashes, _gerund("resume"))
    later = later_run_in_worktree(runs_dir, run, slug)
    earlier = run.get("resumed_from")
    on = later or earlier
    if not on:
        return None
    holds = (f"the worktree {may_hold(later, earlier)}; "
             if later or not export.worktree_is_pristine(worktree) else "")
    if (Path(runs_dir) / on).is_dir():
        return f"{holds}resume run {on} instead"
    return f"{holds}the record of run {on} is missing, so start a new run with --branch-from @{slug}"


def never_started_refusal(runs_dir: Path, run: dict, slug: str) -> str:
    """Why a run that never started is neither resumed nor exported, and the way on."""
    head = f"the worker of run {slug} never started"
    worktree = run.get("worktree")
    if not worktree or not Path(worktree).is_dir():
        return f"{head}, and worktree {worktree} is missing"
    way_on = never_started_way_on(runs_dir, run, slug)
    if way_on is None:
        return f"{head}, so there is nothing to resume or export; start a new run"
    return f"{head}; {way_on}"


def _volume_refusal(prior: dict, state: str, later: str | None) -> str:
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 399-402 at the base; the nearest definition above the change is `check_resumable` (line 391).

OLD:
`````text
    slug, volume = prior["slug"], prior["volume"]
    try:
        state, later = worktree_state_and_later(Path(prior["run_dir"]).parent, prior, slug)
    except OSError as e:
`````

NEW:
`````text
    slug, volume = prior["slug"], prior["volume"]
    run_dir = Path(prior["run_dir"])
    try:
        if worker_never_started(run_dir, prior):  # before docker is asked: the volume does not matter
            raise ResumeError(never_started_refusal(run_dir.parent, prior, slug))
        state, later = worktree_state_and_later(run_dir.parent, prior, slug)
    except OSError as e:
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 29-31 at the base.

OLD:
`````text
                     worktree_belongs_to_repo, worktree_state_and_later,
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
                     worktree_belongs_to_repo, worktree_state_and_later,
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold,
                     never_started_refusal, worker_never_started)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 791-792 at the base; the nearest definition above the change is `_export_locked` (line 783).

OLD:
`````text
    try:
        state, later = worktree_state_and_later(rundir.RUNS_DIR, data, args.slug)
`````

NEW:
`````text
    try:
        if worker_never_started(run_dir, data):  # before docker is asked or anything is moved
            print(f"error: {never_started_refusal(rundir.RUNS_DIR, data, args.slug)}", file=sys.stderr)
            return 2
        state, later = worktree_state_and_later(rundir.RUNS_DIR, data, args.slug)
`````

## PAIR 5
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 42-45 at the base; the nearest definition above the change is `_sibling` (line 34).

OLD:
`````text
    return run_dir


def _clean(capsys, slug="slug1", force=False):
`````

NEW:
`````text
    return run_dir


def _resumed(tmp_path, repo, monkeypatch, **extra):
    """Run slug1, resumed from `old`, whose work is in the worktree; slug1's worker never started."""
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, resumed_from="old", started="2026-01-02", **extra)
    _sibling(tmp_path, "old", wt, export_status="ok", started="2026-01-01", resumed_by="slug1")
    (wt / "work.txt").write_text("work of old\n")
    return wt, run_dir, fake


def _refused(run_dir):
    with pytest.raises(ResumeError) as e:
        check_resumable(load_prior_run(run_dir))
    return str(e.value)


def _export(slug, capsys):
    assert runs.cmd_export(_export_args(slug)) == 2
    return capsys.readouterr().err


def _clean(capsys, slug="slug1", force=False):
`````

## PAIR 6
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 74-77 at the base; the nearest definition above the change is `test_a_finished_export_or_no_volume_is_not_the_never_started_state` (line 72).

OLD:
`````text
    assert not worker_never_started(tmp_path, run)


@pytest.mark.parametrize("extra, later", [
`````

NEW:
`````text
    assert not worker_never_started(tmp_path, run)


# ---- resume and runs export ----


def test_resume_and_export_of_a_first_run_say_to_start_a_new_one_without_docker(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch)
    before = (run_dir / "run.json").read_text()
    said = "the worker of run slug1 never started, so there is nothing to resume or export; start a new run"
    assert _refused(run_dir) == said
    assert _export("slug1", capsys) == f"error: {said}\n"
    assert fake.calls == []
    assert (run_dir / "run.json").read_text() == before
    assert [p.name for p in wt.iterdir()] == [".git"]


def test_resume_and_export_of_a_resumed_run_name_the_earlier_run(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    said = ("the worker of run slug1 never started; the worktree may hold the work of run old or of a "
            "later run; resume run old instead")
    assert _refused(run_dir) == said
    assert _export("slug1", capsys) == f"error: {said}\n"
    assert fake.calls == []
    assert (wt / "work.txt").read_text() == "work of old\n"
    assert not stash_dir_for(wt, "slug1").exists()


def test_with_the_earlier_record_gone_the_way_on_is_branch_from(tmp_path, repo, monkeypatch):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, resumed_from="gone")
    (wt / "work.txt").write_text("x")
    assert _refused(run_dir).endswith("the record of run gone is missing, so start a new run with "
                                      "--branch-from @slug1")


def test_a_later_run_with_work_in_the_worktree_is_the_one_to_resume(tmp_path, repo, monkeypatch):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "later", wt, export_status="ok", started="2026-01-03")
    assert _refused(run_dir) == ("the worker of run slug1 never started; the worktree may hold the work "
                                 "of run later; resume run later instead")


def test_an_empty_worktree_is_not_said_to_hold_work(tmp_path, repo, monkeypatch):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    (wt / "work.txt").unlink()
    assert _refused(run_dir) == "the worker of run slug1 never started; resume run old instead"


@pytest.mark.parametrize("make", [_run, _resumed])
def test_export_with_the_worktree_gone_names_no_run_to_resume(tmp_path, repo, monkeypatch, capsys, make):
    wt, run_dir, fake = make(tmp_path, repo, monkeypatch)
    _git(repo, "worktree", "remove", "--force", str(wt))
    assert _export("slug1", capsys) == (f"error: the worker of run slug1 never started, and worktree {wt} "
                                        f"is missing\n")
    with pytest.raises(ResumeError, match="is missing; nothing to resume"):
        check_resumable(load_prior_run(run_dir))
    assert fake.calls == []


@pytest.mark.parametrize("extra, later", [
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `46 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G09: runs clean says what the volume of a never-started run can hold

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G09 of 11. Briefs G01 to G08 are already in this tree. This brief: `runs clean` says what the volume of a run whose worker never started can hold and how to go on, and does not send it to `runs export`.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 30-32 at the base.

OLD:
`````text
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold,
                     never_started_refusal, worker_never_started)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold,
                     never_started_refusal, never_started_way_on, worker_never_started)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1434-1436 at the base; the nearest definition above the change is `_force_does` (line 1427).

OLD:
`````text
        later = later_run_in_worktree(rundir.RUNS_DIR, data, slug)
        whose = f", which {may_hold(later)}," if later else ""
        takes.append(f"removes the worktree {data['worktree']}{whose} with any uncommitted changes in it")
`````

NEW:
`````text
        later = later_run_in_worktree(rundir.RUNS_DIR, data, slug)
        never_started = worker_never_started(Path(rundir.RUNS_DIR) / slug, data)
        earlier = data.get("resumed_from") if never_started else None
        whose = f", which {may_hold(later, earlier)}," if later or earlier else ""
        takes.append(f"removes the worktree {data['worktree']}{whose} with any uncommitted changes in it")
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1471-1473 at the base; the nearest definition above the change is `_keep_volume_why` (line 1470).

OLD:
`````text
    """Why `runs clean` keeps the volume of a run with no finished export. It sends the user
    to `runs export` only when that command would accept the worktree."""
    status = data.get("export_status") or "not recorded"
`````

NEW:
`````text
    """Why `runs clean` keeps the volume of a run with no finished export. It sends the user
    to `runs export` only when that command would accept the worktree, and never for a run whose
    worker never started, which that command refuses."""
    status = data.get("export_status") or "not recorded"
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1481-1482 at the base; the nearest definition above the change is `_keep_volume_why` (line 1470).

OLD:
`````text
            pass
    if state in EXPORT_ACCEPTS:
`````

NEW:
`````text
            pass
    if worker_never_started(Path(rundir.RUNS_DIR) / slug, data):
        earlier = data.get("resumed_from")
        holds = (f"a copy, maybe a part, of what was in the worktree after run {earlier}" if earlier
                 else "only a copy of the repository")
        head = f"the worker of this run never started, so this volume can hold {holds}"
        if state not in (None, "missing"):  # the worktree is there
            way_on = never_started_way_on(rundir.RUNS_DIR, data, slug)
            return f"{head}; {way_on or 'this run may be removed with --force'}"
    if state in EXPORT_ACCEPTS:
`````

## PAIR 5
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 161-164 at the base; the nearest definition above the change is `test_a_run_that_never_started_brought_no_work_in` (line 155).

OLD:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


def test_run_json_is_read_again_under_the_lock(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


# ---- runs clean ----


def _copy_of(earlier=None):
    holds = (f"a copy, maybe a part, of what was in the worktree after run {earlier}" if earlier
             else "only a copy of the repository")
    return f"the worker of this run never started, so this volume can hold {holds}"


def test_a_plain_clean_keeps_the_volume_of_a_first_run_that_never_started(
        tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch)
    rc, out = _clean(capsys)
    assert rc == 1
    assert f"skip-volume: 'dw-slug1-work': {_copy_of()}; this run may be removed with --force\n" in out
    assert "runs export" not in out
    assert _volume_rms(fake) == [] and run_dir.exists() and wt.exists()
    rc, out = _clean(capsys, force=True)
    assert rc == 0, out
    assert len(_volume_rms(fake)) == 1 and not run_dir.exists()


@pytest.mark.parametrize("run_between", [False, True])
def test_clean_of_a_resumed_run_that_never_started_says_to_resume_the_earlier_one(
        tmp_path, repo, monkeypatch, capsys, run_between):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    if run_between:  # old was resumed twice: the work in the worktree and in the volume is the first resume's
        _sibling(tmp_path, "between", wt, export_status="ok", started="2026-01-01T12", ended="2026-01-01T13")
    rc, out = _clean(capsys)
    assert rc == 1 and _volume_rms(fake) == []
    assert (f"{_copy_of('old')}; the worktree may hold the work of run old or of a later run; resume run "
            f"old instead\n") in out
    assert f"removes the worktree {wt}, which may hold the work of run old or of a later run, with any" in out
    assert (wt / "work.txt").exists()


@pytest.mark.parametrize("status", ["interrupted", "running"])
def test_with_the_worktree_gone_the_volume_is_kept_and_can_be_looked_into(
        tmp_path, repo, monkeypatch, capsys, status):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch, status=status, host_pid=999999)
    _git(repo, "worktree", "remove", "--force", str(wt))
    rc, out = _clean(capsys)
    assert rc == 1 and _volume_rms(fake) == [] and run_dir.exists()
    assert f"{_copy_of('old')}. The worktree is gone" in out
    assert "docker run --rm -v dw-slug1-work:/work:ro" in out
    assert "resume run" not in out and "may be removed" not in out


def test_a_dead_run_that_never_started_is_not_sent_to_export(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch, status="running", host_pid=999999)
    rc, out = _clean(capsys)
    assert (f"skip: 'slug1': status is 'running' with a dead host process; docker volume "
            f"dw-slug1-work still exists: {_copy_of()}; this run may be removed with --force (--force "
            f"confirms the cleanup; it skips the check") in out
    assert "runs export" not in out and _volume_rms(fake) == []


def test_run_json_is_read_again_under_the_lock(tmp_path, repo, monkeypatch, capsys):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `52 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G10: the stash of a never-started run is moved back

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G10 of 11. Briefs G01 to G09 are already in this tree. This brief: the pre-resume stash refusal: when every stash is of a run that never started and no later run came into the worktree, it says to move the stash back.

Touch ONLY these files: `dirtywork/resume.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 314-315 at the base; the nearest definition above the change is `_stash_refusal` (line 310).

OLD:
`````text
    text = f"pre-resume stash with earlier content of {worktree}: {listing}. "
    for stash in stashes:
`````

NEW:
`````text
    text = f"pre-resume stash with earlier content of {worktree}: {listing}. "
    stash_wins, exports = [], ""
    for stash in stashes:
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 316-325 at the base; the nearest definition above the change is `_stash_refusal` (line 310).

OLD:
`````text
        slug = stash.name.removeprefix(stash_dir_for(worktree, "").name)
        run = _run_json_or_none(Path(prior["run_dir"]).parent / slug) if prior.get("run_dir") else None
        if run is not None and no_finished_export(run):
            text += (f"Run `dirtywork runs export {slug}` first: if its docker volume still exists, "
                     f"it may have the complete work. ")
    return text + (f"Compare the stash with the worktree. If the worktree is empty or has only a part of that "
                   f"content (a move that was cut off), move what is in the stash back into it, never over a "
                   f"file that is already there, and remove the empty stash folder; otherwise move the stash "
                   f"to a place you keep, outside {worktree.parent}, before {gerund} again (do not delete it: "
                   f"it can be the only full copy of a run's work)")
`````

NEW:
`````text
        slug = stash.name.removeprefix(stash_dir_for(worktree, "").name)
        run_dir = Path(prior["run_dir"]).parent / slug if prior.get("run_dir") else None
        run = _run_json_or_none(run_dir) if run_dir else None
        never_started = run is not None and worker_never_started(run_dir, run)
        stash_wins.append(never_started and not later_run_in_worktree(run_dir.parent, run, slug))
        if run is not None and no_finished_export(run) and not never_started:
            exports += (f"Run `dirtywork runs export {slug}` first: if its docker volume still exists, "
                        f"it may have the complete work. ")
    if all(stash_wins):  # it holds the files as they were; the worktree may hold cut-off copies of them
        return text + ("Move everything in the stash back into the worktree; where a file is in both places "
                       "and differs, keep the one from the stash. Then remove the empty stash folder")
    return text + exports + (
        f"Compare the stash with the worktree. If the worktree is empty or has only a part of that "
        f"content (a move that was cut off), move what is in the stash back into it, never over a "
        f"file that is already there, and remove the empty stash folder; otherwise move the stash "
        f"to a place you keep, outside {worktree.parent}, before {gerund} again (do not delete it: "
        f"it can be the only full copy of a run's work)")
`````

## PAIR 3
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 161-164 at the base; the nearest definition above the change is `test_a_run_that_never_started_brought_no_work_in` (line 155).

OLD:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


# ---- runs clean ----
`````

NEW:
`````text
    assert later_run_in_worktree(tmp_path / "runs", a, "a") == later


# ---- an export that was cut off after the worker never started: the work is in the stash ----

MOVE_BACK = ("Move everything in the stash back into the worktree; where a file is in both places and "
             "differs, keep the one from the stash")


@pytest.mark.parametrize("owner", ["slug1", "other"])
def test_with_a_stash_of_a_run_that_never_started_every_text_says_to_move_it_back(
        tmp_path, repo, monkeypatch, capsys, owner):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    if owner != "slug1":
        _sibling(tmp_path, owner, wt, events=(), started="2026-01-03")
    stash = stash_dir_for(wt, owner)
    stash.mkdir()
    (wt / "work.txt").rename(stash / "work.txt")
    for text in (_refused(run_dir), _export("slug1", capsys)):
        assert str(stash) in text and MOVE_BACK in text
        assert "runs export" not in text and "Compare" not in text
        assert text.count("never started") <= 1
    assert fake.calls == []
    rc, out = _clean(capsys)
    assert rc == 1 and MOVE_BACK in out and _volume_rms(fake) == []
    assert (stash / "work.txt").exists() and wt.exists()


def test_a_stash_of_a_run_that_started_still_gets_the_compare_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "other", wt, started="2026-01-03")
    stash_dir_for(wt, "slug1").mkdir()
    stash_dir_for(wt, "other").mkdir()
    text = _export("slug1", capsys)
    assert "Run `dirtywork runs export other` first" in text and "Compare the stash" in text
    assert MOVE_BACK not in text and "runs export slug1" not in text


def test_a_stash_is_not_put_over_the_work_of_a_run_exported_after_it(tmp_path, repo, monkeypatch, capsys):
    """killed and slug1 were both resumed from old. The export of slug1, which never started, was cut off
    with old's files in the stash; after that killed was exported into the worktree."""
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    prior = {**json.loads((run_dir / "run.json").read_text()), "volume": "dw-killed-work"}
    killed = _sibling(tmp_path, **{**prior, "slug": "killed", "wt": wt, "export_status": "ok",
                                   "started": "2026-01-01T12", "exported_at": "2026-01-03"})
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (wt / "work.txt").rename(stash / "work.txt")
    (wt / "work.txt").write_text("work of killed\n")
    for text in (_refused(killed), _refused(run_dir), _export("slug1", capsys), _clean(capsys)[1]):
        assert str(stash) in text and "Compare the stash with the worktree" in text
        assert MOVE_BACK not in text and "runs export" not in text
    assert fake.calls and _volume_rms(fake) == []


# ---- runs clean ----
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `56 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G11: tests: a mixed pair of stashes, and a run whose files cannot be read

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G11 of 11. Briefs G01 to G10 are already in this tree. This brief: tests only: a stash of a run whose worker never started beside a stash of a run that did start, and a run whose files cannot be read.

Touch ONLY these files: `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_worker_never_started.py`, not `/work/tests/test_worker_never_started.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash character, which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 190-192 at the base; the nearest definition above the change is `test_a_stash_of_a_run_that_started_still_gets_the_compare_text` (line 189).

OLD:
`````text
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "other", wt, started="2026-01-03")
    stash_dir_for(wt, "slug1").mkdir()
`````

NEW:
`````text
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "other", wt, started="2026-01-01T12")  # before slug1: only its stash decides
    stash_dir_for(wt, "slug1").mkdir()
`````

## PAIR 2
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 426-429 at the base; the nearest definition above the change is `test_a_dead_run_gets_no_volume_advice_without_a_volume` (line 418).

OLD:
`````text
    assert "docker run" not in out and "runs export" not in out


@pytest.mark.parametrize("then, sentence", [
`````

NEW:
`````text
    assert "docker run" not in out and "runs export" not in out


def test_a_run_whose_files_cannot_be_read_is_skipped_and_kept(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _run(tmp_path, repo, monkeypatch)

    def unreadable(run_dir):
        raise PermissionError(13, "Permission denied")
    monkeypatch.setattr(runs.rundir, "export_lock", unreadable)
    rc, out = _clean(capsys, force=True)
    assert rc == 1 and "skip: 'slug1': cannot clean: [Errno 13] Permission denied" in out
    assert _volume_rms(fake) == [] and run_dir.exists() and wt.exists()


@pytest.mark.parametrize("then, sentence", [
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `57 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief G12: tests: the commit in a clean test brings its own name and email

Added on 2026-12-29, after the first check run of the pull request.

~~~~~~~~text
Clean and resume fixes for runs with no finished export (issue #237 and issue #238), brief G12. Briefs G01 to G11 are already in this tree. This brief: one line of one test: its commit gets a name and an email, so that the test also passes on a machine where git has none configured.

Touch ONLY these files: `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_worker_never_started.py`, not `/work/tests/test_worker_never_started.py`.
Copy every quote character exactly as written in the blocks below.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
The file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. The "old" text occurs exactly once in the file.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 381-382 at the base; the nearest definition above the change is `test_the_force_text_names_the_branch_and_its_commits`.

OLD:
`````text
    _git(wt, "add", "a.txt")
    _git(wt, "commit", "-m", "snapshot")
`````

NEW:
`````text
    _git(wt, "add", "a.txt")
    _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "snapshot")
`````

## VERIFY
1. Touched test file: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `57 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

Then call finish.
~~~~~~~~
