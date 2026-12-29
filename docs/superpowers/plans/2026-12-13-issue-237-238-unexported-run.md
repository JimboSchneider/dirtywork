# Issue #237 and issue #238: a run with no finished export keeps its volume and is not resumed (plan)

> Note of 2026-12-28: PR #236 is merged. Later commits changed the texts quoted here and added the
> later-run rule. For what the commands do now, see [docs/operating.md](../../operating.md).

## Goal

`dirtywork runs clean` must keep the Docker volume of a run whose export never finished (issue #237).
`dirtywork resume` must refuse such a run instead of starting from a worktree that lacks its work
(issue #238). The design is in the spec of the same name; this plan says how the work was done.

## How the work is done here

The released dirtywork from PyPI (0.14.1, run with `pipx run --spec`) and a local worker model
(`qwen/qwen3.6-35b-a3b` on the local server at `http://localhost:1234/v1`) build every code change.
The planner (Claude, the model that plans and reviews) writes the briefs and reviews the results; the
planner does not implement. Docs come after the code.

For each step the planner first makes the change itself on a scratch clone, tests it and commits it
(the dry run; its commit is the reference). The brief is then generated from that exact diff and
replayed by a script onto the base tree; the replay must equal the reference byte for byte before the
brief is launched. A worker run counts as correct only if every file it changed is byte-identical to the
reference.

## The order

Three steps, one brief and one worker run each, stacked on the base `8dfe06e` (the head of PR #236,
which is open and not merged):

1. A, on `8dfe06e`.
2. B, on A's commit (`--branch-from 622c30b`).
3. C, on B's commit (`--branch-from d916a08`).

| | A | B | C |
| --- | --- | --- | --- |
| Brief file | `brief-A.txt` | `brief-B.txt` | `brief-C.txt` |
| Reference commit (scratch clone) | `5ad6b38` | `68bc7fd` | `d21995e` |
| Commit made after review | `622c30b` | `d916a08` | `f6e7a6a` |

### Brief A: one function for the worktree state

This brief adds `EXPORT_ACCEPTS` and `export_worktree_state` to `dirtywork/resume.py`, makes
`_export_locked` use it, and adds `tests/test_export_worktree_state.py`. It changes no behaviour. The
brief is 11,844 bytes, has 4 edit pairs and 1 new file, and its sha256 starts with `bf9cbd000e56638e`.

```````text
Issue #237 and issue #238, brief A (one function for the worktree state). A refactor with no behaviour change. "dirtywork runs export" decides inside `_export_locked` in which state it finds a run's worktree: missing, holding only the .git file, holding an earlier export of a resumed run, or holding other work. Two later briefs need the same answer in "runs clean" and in "resume", so this brief moves that decision into one function, `export_worktree_state` in `dirtywork/resume.py`, and makes `_export_locked` use it. Every message, every exit code and the order of the checks stay exactly as they are, and the existing tests pass unchanged.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/runs.py`, `tests/test_export_worktree_state.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Two files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below. One file is new (`tests/test_export_worktree_state.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 12-13 at the base.

OLD:
`````text
from .rundir import read_run_json
from ctypes import byref, c_uint32
`````

NEW:
`````text
from .rundir import read_run_json
from .sandbox import export
from ctypes import byref, c_uint32
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 30-33 at the base; the nearest definition above the change is `stash_dir_for` (line 26).

OLD:
`````text
    return worktree.parent / f"{worktree.name}{PRE_RESUME_SUFFIX}-{slug}"


def find_stashes(worktree: Path) -> list:
`````

NEW:
`````text
    return worktree.parent / f"{worktree.name}{PRE_RESUME_SUFFIX}-{slug}"


# The states of export_worktree_state in which `runs export` goes on to the volume.
EXPORT_ACCEPTS = ("pristine", "prior")


def export_worktree_state(run: dict, slug: str) -> str:
    """How `runs export <slug>` finds the run's worktree: missing, pristine (only the .git
    file), prior (a resume's earlier export, moved aside first), stash-blocked (same, but its
    stash folder exists) or occupied (refused). Raises OSError if it cannot be listed."""
    worktree = Path(run.get("worktree", ""))
    if not worktree.is_dir():
        return "missing"
    if export.worktree_is_pristine(worktree):
        return "pristine"
    if run.get("resumed_from") and run.get("export_status") != "ok":
        return "stash-blocked" if stash_dir_for(worktree, slug).exists() else "prior"
    return "occupied"


def find_stashes(worktree: Path) -> list:
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 26-29 at the base.

OLD:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (ResumeError, find_stashes, load_prior_run, pid_alive,
                      preflight_run_worktree, stash_dir_for, worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (ResumeError, export_worktree_state, find_stashes, load_prior_run, pid_alive,
                     preflight_run_worktree, stash_dir_for, worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 751-777 at the base; the nearest definition above the change is `_export_locked` (line 744).

OLD:
`````text
    worktree = Path(data.get("worktree", ""))
    if not worktree.is_dir():
        print(f"error: worktree {worktree} is missing; nothing to export into", file=sys.stderr)
        return 2
    try:
        pristine = export.worktree_is_pristine(worktree)
    except OSError as e:
        print(f"error: cannot read worktree {worktree}: {e}", file=sys.stderr)
        return 2
    aside = None
    if not pristine:
        if data.get("resumed_from") and data.get("export_status") != "ok":
            # A resume whose export never finished: the worktree still holds the prior
            # export the resume started from. It is moved aside just before the export.
            aside = stash_dir_for(worktree, args.slug)
            if aside.exists():
                print(f"error: worktree {worktree} is not empty and a stash from the interrupted run "
                      f"is still at {aside}; dirtywork will not guess which one is newer. Check both, "
                      f"leave only the .git file in the worktree, then run this command again",
                      file=sys.stderr)
                return 2
        else:
            print(f"error: worktree {worktree} is not empty (it holds more than the .git file); "
                  f"the export refuses to overwrite work already on disk", file=sys.stderr)
            return 2

    try:
`````

NEW:
`````text
    worktree = Path(data.get("worktree", ""))
    try:
        state = export_worktree_state(data, args.slug)
    except OSError as e:
        print(f"error: cannot read worktree {worktree}: {e}", file=sys.stderr)
        return 2
    if state == "missing":
        print(f"error: worktree {worktree} is missing; nothing to export into", file=sys.stderr)
        return 2
    aside = None
    if state == "stash-blocked":
        print(f"error: worktree {worktree} is not empty and a stash from the interrupted run "
              f"is still at {stash_dir_for(worktree, args.slug)}; dirtywork will not guess which "
              f"one is newer. Check both, leave only the .git file in the worktree, then run "
              f"this command again", file=sys.stderr)
        return 2
    if state == "occupied":
        print(f"error: worktree {worktree} is not empty (it holds more than the .git file); "
              f"the export refuses to overwrite work already on disk", file=sys.stderr)
        return 2
    if state == "prior":
        # A resume whose export never finished: the worktree still holds the prior
        # export the resume started from. It is moved aside just before the export.
        aside = stash_dir_for(worktree, args.slug)

    try:
`````

## PAIR 5
FILE: tests/test_export_worktree_state.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""export_worktree_state says how `runs export <slug>` finds the run's worktree."""
import itertools
from pathlib import Path

import pytest

from dirtywork import runs
from dirtywork.resume import EXPORT_ACCEPTS, export_worktree_state, stash_dir_for
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401


def _run(wt, **over):
    data = {"worktree": str(wt)}
    data.update(over)
    return data


def _wt(tmp_path):
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /x\n")
    return wt


def test_missing(tmp_path):
    assert export_worktree_state(_run(tmp_path / "nope"), "slug1") == "missing"


def test_missing_worktree_key_reads_as_the_current_directory(tmp_path, monkeypatch):
    (tmp_path / ".git").write_text("gitdir: /x\n")
    monkeypatch.chdir(tmp_path)
    assert export_worktree_state({}, "s") == "pristine"


def test_pristine(tmp_path):
    assert export_worktree_state(_run(_wt(tmp_path)), "slug1") == "pristine"


def test_occupied_first_run(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    assert export_worktree_state(_run(wt), "slug1") == "occupied"


def test_occupied_when_the_resume_export_is_ok(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    assert export_worktree_state(_run(wt, resumed_from="s0", export_status="ok"), "slug1") == "occupied"


def test_prior(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    assert export_worktree_state(_run(wt, resumed_from="s0", export_status="n/a"), "slug1") == "prior"


def test_stash_blocked(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    stash_dir_for(wt, "slug1").mkdir()
    assert export_worktree_state(_run(wt, resumed_from="s0"), "slug1") == "stash-blocked"


def test_oserror_when_the_worktree_cannot_be_listed(tmp_path, monkeypatch):
    wt = _wt(tmp_path)

    def boom(self):
        raise PermissionError("denied")
    monkeypatch.setattr(Path, "iterdir", boom)
    with pytest.raises(OSError):
        export_worktree_state(_run(wt), "slug1")


def test_the_stash_folder_is_named_from_the_slug_argument_not_from_run_json(tmp_path):
    wt = _wt(tmp_path)
    (wt / "x").write_text("x")
    stash_dir_for(wt, "arg-slug").mkdir()
    run = _run(wt, resumed_from="s0", slug="json-slug")
    assert export_worktree_state(run, "arg-slug") == "stash-blocked"
    assert export_worktree_state(run, "json-slug") == "prior"


def test_accepted_states():
    assert set(EXPORT_ACCEPTS) == {"pristine", "prior"}


@pytest.mark.parametrize("pristine,resumed_from,status,stash", list(itertools.product(
    [True, False], [None, "s0"], ["n/a", "ok", None, "export_failed: x"], [False, True])))
def test_cmd_export_gets_past_the_worktree_checks_exactly_when_accepted(
        tmp_path, repo, monkeypatch, pristine, resumed_from, status, stash):
    over = {}
    if resumed_from:
        over["resumed_from"] = resumed_from
    if status is not None:
        over["export_status"] = status
    wt, run_dir, calls = _env(tmp_path, repo, monkeypatch, **over)
    if not pristine:
        (wt / "x.txt").write_text("x")
    if stash:
        stash_dir_for(wt, "slug1").mkdir()
    state = export_worktree_state(runs.rundir.read_run_json(run_dir), "slug1")
    if pristine:
        expected = "pristine"
    elif resumed_from and status != "ok":
        expected = "stash-blocked" if stash else "prior"
    else:
        expected = "occupied"
    assert state == expected
    calls.clear()
    runs.cmd_export(_export_args("slug1"))
    got_past = any(c[:2] == ["volume", "inspect"] for c in calls)
    assert got_past == (state in EXPORT_ACCEPTS)
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_export_worktree_state.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_export_worktree_state.py tests/test_export_flow.py tests/test_export_lock_and_index.py tests/test_export_finishes_interrupted_resume.py` (expect `87 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
```````

### Brief B: runs clean keeps the volume of a run with no finished export

This brief changes `_clean_docker_resource`, `_clean_one` and `_staleness` in `dirtywork/runs.py`, adds
the helpers that build the three volume texts and the `kept-run-dir` line, and adds
`tests/test_clean_keeps_unexported_volume.py`. It also adds `"export_status": "ok"` to the fixtures of
two existing tests. The brief is 29,597 bytes, has 12 edit pairs and 1 new file, and its sha256 starts
with `8cd250352344f742`.

```````text
Issue #237 and issue #238, brief B (runs clean keeps the volume of a run with no finished export). It builds on brief A, which is already in this tree. A Docker run keeps its work in a Docker volume until "dirtywork runs export" has copied it into the worktree; run.json then records the export status "ok". Until now "dirtywork runs clean <slug>" removed the volume of a run whose export never finished, without `--force`, and with it the only copy of the work. This brief makes `runs clean` keep such a volume and print why, with advice that depends on what `runs export` would do with the worktree (it asks `export_worktree_state` from brief A). With `--force` the volume is removed as before. A run that is still marked "running" although its process is dead gets the same advice in its refusal. All of the product change is in `dirtywork/runs.py`. Two existing test fixtures describe a finished, exported run and now say so with "export_status": "ok". The new tests are in `tests/test_clean_keeps_unexported_volume.py`; they fake Docker and must stay exactly as written.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_docker_runs.py`, `tests/test_runs.py`, `tests/test_clean_keeps_unexported_volume.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Three files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below. One file is new (`tests/test_clean_keeps_unexported_volume.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 26-29 at the base.

OLD:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (ResumeError, export_worktree_state, find_stashes, load_prior_run, pid_alive,
                     preflight_run_worktree, stash_dir_for, worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (EXPORT_ACCEPTS, ResumeError, export_worktree_state, find_stashes,
                     load_prior_run, pid_alive, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1003-1007 at the base; the nearest definition above the change is `dispatch` (line 983).

OLD:
`````text
    return handlers[args.runs_cmd](args)


def _staleness(data: dict, force: bool):
    """(is_stale, why_not) per SP2 section 3: any status other than 'running' is
`````

NEW:
`````text
    return handlers[args.runs_cmd](args)


def _staleness(slug: str, data: dict, force: bool):
    """(is_stale, why_not) per SP2 section 3: any status other than 'running' is
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1017-1018 at the base; the nearest definition above the change is `_staleness` (line 1006).

OLD:
`````text
        return True, None
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

NEW:
`````text
        return True, None
    if _unexported(data):
        return False, ("status is 'running' with a dead host process; if docker volume "
                       f"{data['volume']} still exists: {_keep_volume_why(slug, data)} (--force "
                       f"confirms the cleanup; it {_FORCE_SKIPS})")
    return False, ("status is 'running' with a dead host process -- pass --force to "
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1030-1037 at the base; the nearest definition above the change is `_run_json_owned_by_current_user` (line 1022).

OLD:
`````text
        return False


def _clean_docker_resource(kind: str, name: str, repo: str, slug: str, log: list) -> None:
    """kind is 'container' or 'volume'. Removes ONLY a resource whose
    dirtywork.run/dirtywork.repo labels match this exact run; anything missing,
    unlabeled, or belonging to another run/repo is reported and left alone."""
    if kind == "container":
`````

NEW:
`````text
        return False


def _clean_docker_resource(kind: str, name: str, repo: str, slug: str, log: list,
                           *, keep_why: str | None = None) -> None:
    """kind is 'container' or 'volume'. Removes ONLY a resource whose
    dirtywork.run/dirtywork.repo labels match this exact run; anything missing,
    unlabeled, or belonging to another run/repo is reported and left alone.
    With keep_why, a matching resource is kept for that reason."""
    if kind == "container":
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1071-1072 at the base; the nearest definition above the change is `_clean_docker_resource` (line 1033).

OLD:
`````text
        log.append((f"skip-{kind}", f"'{name}': labels do not match this run -- never touching it"))
        return
`````

NEW:
`````text
        log.append((f"skip-{kind}", f"'{name}': labels do not match this run -- never touching it"))
        return
    if keep_why:
        log.append((f"skip-{kind}", f"'{name}': {keep_why}"))
        return
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1301-1304 at the base; the nearest definition above the change is `_clean_run_dir` (line 1286).

OLD:
`````text
        log.append(("removed-rundir", str(run_dir)))


def _clean_one(slug: str, *, keep_transcript: bool, force: bool) -> list:
`````

NEW:
`````text
        log.append(("removed-rundir", str(run_dir)))


_FORCE_SKIPS = "skips the check that keeps a volume with no finished export"


def _unexported(data: dict) -> bool:
    return bool(data.get("volume")) and data.get("export_status") != "ok"


def _kept_run_dir(run_dir: Path, guarded: bool) -> tuple:
    if guarded:
        return ("kept-run-dir",
                f"{run_dir}: kept because a resource it describes was not removed "
                f"(--force {_FORCE_SKIPS})")
    return ("kept-run-dir",
            f"{run_dir}: kept because a resource it describes was not removed -- re-run with --force")


def _keep_volume_why(slug: str, data: dict) -> str:
    """Why `runs clean` keeps the volume of a run with no finished export. It sends the user
    to `runs export` only when that command would accept the worktree."""
    status = data.get("export_status") or "not recorded"
    head = (f"run.json records no finished export (export status: {status}), "
            f"so this volume may hold the only copy of the work")
    state = None
    if data.get("worktree"):  # a run.json without one is not the current directory
        try:
            state = export_worktree_state(data, slug)
        except OSError:
            pass
    if state in EXPORT_ACCEPTS:
        return f"{head} -- run 'dirtywork runs export {slug}' first"
    if state == "occupied" and not data.get("resumed_by"):  # else the files may be a later run's
        return (f"{head}, but 'dirtywork runs export {slug}' would refuse because the worktree is "
                f"not empty -- if the work is already in the worktree, remove the volume with "
                f"'docker volume rm {data['volume']}'")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
            f"-- run it to see why")


def _clean_one(slug: str, *, keep_transcript: bool, force: bool) -> list:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1315-1317 at the base; the nearest definition above the change is `_clean_one` (line 1304).

OLD:
`````text
        return log
    is_stale, why_not = _staleness(data, force)
    if not is_stale:
`````

NEW:
`````text
        return log
    is_stale, why_not = _staleness(slug, data, force)
    if not is_stale:
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1323-1326 at the base; the nearest definition above the change is `_clean_one` (line 1304).

OLD:
`````text
        _clean_docker_resource("container", data["container"], repo, slug, log)
    if data.get("volume"):
        _clean_docker_resource("volume", data["volume"], repo, slug, log)
    if any(action.startswith("skip") for action, _ in log):
`````

NEW:
`````text
        _clean_docker_resource("container", data["container"], repo, slug, log)
    guarded = _unexported(data) and not force
    if data.get("volume"):
        _clean_docker_resource("volume", data["volume"], repo, slug, log,
                               keep_why=_keep_volume_why(slug, data) if guarded else None)
    if any(action.startswith("skip") for action, _ in log):
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1333-1337 at the base; the nearest definition above the change is `_clean_one` (line 1304).

OLD:
`````text
                    f"run was not removed -- fix that first, then re-run"))
        log.append(("kept-run-dir",
                    f"{run_dir}: kept because a resource it describes was not removed "
                    f"-- re-run with --force"))
        return log
`````

NEW:
`````text
                    f"run was not removed -- fix that first, then re-run"))
        log.append(_kept_run_dir(run_dir, guarded))
        return log
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1341-1345 at the base; the nearest definition above the change is `_clean_one` (line 1304).

OLD:
`````text
    if any(action.startswith("skip") for action, _ in log):
        log.append(("kept-run-dir",
                    f"{run_dir}: kept because a resource it describes was not removed "
                    f"-- re-run with --force"))
    else:
`````

NEW:
`````text
    if any(action.startswith("skip") for action, _ in log):
        log.append(_kept_run_dir(run_dir, guarded))
    else:
`````

## PAIR 11
FILE: tests/test_docker_runs.py
KIND: edit_file
old is lines 113-115 at the base; the nearest definition above the change is `test_docker_runs_clean_label_match_removes_pair_and_spares_decoy` (line 87).

OLD:
`````text
            '{"slug": "%s", "status": "completed", "repo": "%s", "worktree": null, '
            '"branch": null, "container": "%s", "volume": "%s"}'
            % (slug, str(repo), container, volume)
`````

NEW:
`````text
            '{"slug": "%s", "status": "completed", "repo": "%s", "worktree": null, '
            '"branch": null, "container": "%s", "volume": "%s", "export_status": "ok"}'
            % (slug, str(repo), container, volume)
`````

## PAIR 12
FILE: tests/test_runs.py
KIND: edit_file
old is lines 467-470 at the base; the nearest definition above the change is `test_clean_removes_matching_container_and_volume` (line 463).

OLD:
`````text
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": "dw-slug1-work", "branch": None,
    })
    monkeypatch.setattr(runs.docker_cli, "run", _fake_docker_run(
`````

NEW:
`````text
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": "dw-slug1-work", "branch": None,
        "export_status": "ok",
    })
    monkeypatch.setattr(runs.docker_cli, "run", _fake_docker_run(
`````

## PAIR 13
FILE: tests/test_clean_keeps_unexported_volume.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""`runs clean` keeps the docker volume of a run with no finished export."""
from __future__ import annotations

import argparse
import json
import subprocess

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker_args, export

from .docker_fakes import FakeDocker, _fail, _ok
from .test_runs import _export_args

_MISSING = object()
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
    return argparse.Namespace(slug=slug, all=all, keep_transcript=False, force=force)


def _docker(monkeypatch, repo, slug, volume_exists=True):
    fake = FakeDocker()
    label = f"{slug}\t{docker_args.repo_label(repo)}".encode()
    if volume_exists:
        fake.script(["volume", "inspect"], _ok(label))
    else:
        fake.script(["volume", "inspect"], _fail(b"Error: No such volume: x"))
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    return fake


def _setup(tmp_path, repo, monkeypatch, slug, *, volume_exists=True, **extra):
    """A finished docker run with a pristine worktree (the repo's only commit is empty)."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / f"dw-{slug}"
    _git(repo, "worktree", "add", "-b", f"dirtywork/{slug}", str(wt), "HEAD")
    run_dir = tmp_path / "runs" / slug
    run_dir.mkdir(parents=True, exist_ok=True)
    data = {"status": "interrupted", "sandbox": "docker", "slug": slug, "repo": str(repo),
            "worktree": str(wt), "branch": f"dirtywork/{slug}", "container": None,
            "base_commit": _git(repo, "rev-parse", "HEAD").stdout.strip(),
            "volume": f"dw-{slug}-work"}
    data.update(extra)
    data = {k: v for k, v in data.items() if v is not _MISSING}
    (run_dir / "run.json").write_text(json.dumps(data))
    return wt, run_dir, _docker(monkeypatch, repo, slug, volume_exists)


def _volume_rms(fake):
    return [c for c in fake.calls if c[0][:2] == ["volume", "rm"]]


def _head(slug, status):
    return (f"run.json records no finished export (export status: {status}), "
            f"so this volume may hold the only copy of the work")


def _t1(slug, status):
    return f"{_head(slug, status)} -- run 'dirtywork runs export {slug}' first"


def _t2(slug, status):
    return (f"{_head(slug, status)}, but 'dirtywork runs export {slug}' would refuse "
            f"because the worktree is not empty -- if the work is already in the worktree, "
            f"remove the volume with 'docker volume rm dw-{slug}-work'")


def _t3(slug, status):
    return (f"{_head(slug, status)}, and 'dirtywork runs export {slug}' would refuse the worktree "
            f"as it is -- run it to see why")


def _skip(text, slug="slug1"):
    return f"skip-volume: 'dw-{slug}-work': {text}"


def _first(slug, status):
    return _skip(_t1(slug, status), slug)


def _second(slug, status):
    return _skip(_t2(slug, status), slug)


def _third(slug, status):
    return _skip(_t3(slug, status), slug)


def _kept_dir(run_dir):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"(--force skips the check that keeps a volume with no finished export)")


def _old_kept_dir(run_dir):
    return (f"kept-run-dir: {run_dir}: kept because a resource it describes was not removed "
            f"-- re-run with --force")


def _dead(volume_text):
    return ("skip: 'slug1': status is 'running' with a dead host process; if docker volume "
            f"dw-slug1-work still exists: {volume_text} (--force confirms the cleanup; it skips "
            f"the check that keeps a volume with no finished export)")


def _check_kept(run_dir, wt, fake, capsys, rc, expected):
    out = capsys.readouterr().out.splitlines()
    assert expected in out
    assert any(line.startswith("kept-worktree: ") for line in out)
    assert _kept_dir(run_dir) in out
    assert not any("re-run with --force" in line for line in out)
    assert _volume_rms(fake) == []
    assert wt.exists() and run_dir.exists()
    assert rc == 1


@pytest.mark.parametrize("extra, status", [
    ({"export_status": "n/a"}, "n/a"),
    ({"export_status": _MISSING}, "not recorded"),
    ({"export_status": ""}, "not recorded"),
    ({"export_status": "export_failed: tar broke"}, "export_failed: tar broke"),
])
def test_unexported_pristine_volume_is_kept(tmp_path, repo, monkeypatch, capsys, extra, status):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", **extra)
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _first("slug1", status))


def test_resume_with_prior_content_gets_the_first_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               resumed_from="old")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _first("slug1", "n/a"))


def test_resume_with_its_stash_present_gets_the_third_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               resumed_from="old")
    (wt / "work.txt").write_text("x")
    stash_dir_for(wt, "slug1").mkdir()
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"))


def test_late_window_gets_the_second_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _second("slug1", "n/a"))


def test_late_window_of_a_run_a_later_run_resumed_gets_the_third_text(tmp_path, repo, monkeypatch,
                                                                       capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               resumed_by="newer")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"))


def test_missing_worktree_gets_the_third_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               worktree=str(tmp_path / "gone"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _third("slug1", "n/a") in out
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
    assert run_dir.exists() and rc == 1


def test_unreadable_worktree_gets_the_third_text(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")

    def boom(path):
        raise PermissionError("denied")
    monkeypatch.setattr(export, "worktree_is_pristine", boom)
    rc = runs.cmd_clean(_args("slug1"))
    _check_kept(run_dir, wt, fake, capsys, rc, _third("slug1", "n/a"))


@pytest.mark.parametrize("worktree", [None, _MISSING, ""])
def test_no_worktree_recorded_gets_the_third_text(tmp_path, repo, monkeypatch, capsys, worktree):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               worktree=worktree)
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _third("slug1", "n/a") in out
    assert _kept_dir(run_dir) in out
    assert _volume_rms(fake) == []
    assert run_dir.exists() and rc == 1


def test_force_removes_the_unexported_volume(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    rc = runs.cmd_clean(_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "removed-volume: dw-slug1-work" in out
    assert "skip" not in out
    assert len(_volume_rms(fake)) == 1
    assert not wt.exists() and not run_dir.exists()
    assert rc == 0


def test_exported_volume_is_removed_without_force(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="ok")
    rc = runs.cmd_clean(_args("slug1"))
    assert "removed-volume: dw-slug1-work" in capsys.readouterr().out
    assert len(_volume_rms(fake)) == 1
    assert not run_dir.exists()
    assert rc == 0


def test_absent_volume_of_an_unexported_run_is_not_a_skip(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", volume_exists=False,
                               export_status="n/a")
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out
    assert "absent-volume" in out and "skip" not in out
    assert "kept-run-dir" not in out and "re-run with --force" not in out
    assert not run_dir.exists()
    assert rc == 0


def test_docker_down_on_an_unexported_run_prints_the_new_kept_run_dir_line(tmp_path, repo, monkeypatch,
                                                                         capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], _fail(b"Cannot connect to the Docker daemon"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert "skip-volume: 'dw-slug1-work': cannot inspect: Cannot connect to the Docker daemon" in out
    assert _kept_dir(run_dir) in out
    assert _old_kept_dir(run_dir) not in out
    assert rc == 1


def test_foreign_container_next_to_the_kept_volume_prints_the_new_line(tmp_path, repo, monkeypatch,
                                                                       capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a",
                               container="dw-slug1")
    fake.script(["inspect"], _ok(b"other\tother"))
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert "skip-container: 'dw-slug1': labels do not match this run -- never touching it" in out
    assert _first("slug1", "n/a") in out
    assert _kept_dir(run_dir) in out
    assert _old_kept_dir(run_dir) not in out
    assert rc == 1


def test_absent_volume_and_a_dirty_worktree_print_the_new_line(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", volume_exists=False,
                               export_status="n/a")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert f"skip-worktree: '{wt}': has uncommitted changes (pass --force to remove anyway)" in out
    assert _kept_dir(run_dir) in out
    assert _old_kept_dir(run_dir) not in out
    assert rc == 1


def test_exported_run_with_a_skip_prints_the_old_line(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", volume_exists=False,
                               export_status="ok")
    (wt / "work.txt").write_text("x")
    rc = runs.cmd_clean(_args("slug1"))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert _kept_dir(run_dir) not in out
    assert rc == 1


def test_force_with_a_skip_prints_the_old_line(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a")
    fake.script(["volume", "inspect"], _fail(b"Cannot connect to the Docker daemon"))
    rc = runs.cmd_clean(_args("slug1", force=True))
    out = capsys.readouterr().out.splitlines()
    assert _old_kept_dir(run_dir) in out
    assert _kept_dir(run_dir) not in out
    assert rc == 1


@pytest.mark.parametrize("state, text", [
    ("pristine", _t1), ("prior", _t1), ("occupied", _t2), ("occupied-resumed", _t3),
    ("stash-blocked", _t3), ("missing", _t3), ("none", _t3)])
def test_dead_running_unexported_run_gets_a_refusal_built_from_the_volume_text(
        tmp_path, repo, monkeypatch, capsys, state, text):
    extra = {"resumed_from": "old"} if state in ("prior", "stash-blocked") else {}
    if state == "occupied-resumed":
        extra["resumed_by"] = "newer"
    if state == "missing":
        extra["worktree"] = str(tmp_path / "gone")
    if state == "none":
        extra["worktree"] = None
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", status="running",
                               host_pid=999999, export_status="n/a", **extra)
    if state in ("prior", "stash-blocked", "occupied", "occupied-resumed"):
        (wt / "work.txt").write_text("x")
    if state == "stash-blocked":
        stash_dir_for(wt, "slug1").mkdir()
    rc = runs.cmd_clean(_args("slug1"))
    assert capsys.readouterr().out.splitlines() == [_dead(text("slug1", "n/a"))]
    assert fake.calls == [] and run_dir.exists()
    assert rc == 1


def test_dead_running_run_with_force_is_removed(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", status="running",
                               host_pid=999999, export_status="n/a")
    rc = runs.cmd_clean(_args("slug1", force=True))
    assert "removed-volume: dw-slug1-work" in capsys.readouterr().out
    assert not run_dir.exists() and rc == 0


@pytest.mark.parametrize("extra", [{"volume": None}, {"export_status": "ok"}])
def test_dead_running_run_without_the_risk_keeps_the_old_refusal(tmp_path, repo, monkeypatch, capsys, extra):
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", status="running",
                               host_pid=999999, **extra)
    rc = runs.cmd_clean(_args("slug1"))
    assert capsys.readouterr().out.splitlines() == [OLD_DEAD]
    assert rc == 1


def test_clean_all_skips_only_the_unexported_run(tmp_path, repo, monkeypatch, capsys):
    wt1, dir1, _ = _setup(tmp_path, repo, monkeypatch, "aaa", export_status="ok")
    wt2, dir2, _ = _setup(tmp_path, repo, monkeypatch, "bbb", export_status="n/a")
    fake = FakeDocker()
    labels = {s: f"{s}\t{docker_args.repo_label(repo)}".encode() for s in ("aaa", "bbb")}
    fake.script(["volume", "inspect"],
                lambda argv: _ok(labels["aaa" if "aaa" in argv[-1] else "bbb"]))
    monkeypatch.setattr(runs.docker_cli, "run", fake.run)
    rc = runs.cmd_clean(_args(all=True))
    out = capsys.readouterr().out.splitlines()
    assert _first("bbb", "n/a") in out
    assert "removed-volume: dw-aaa-work" in out
    assert not dir1.exists() and dir2.exists()
    assert rc == 1


@pytest.mark.parametrize("state", ["missing", "pristine", "prior", "stash-blocked", "occupied"])
def test_the_first_text_is_printed_exactly_when_the_real_export_gets_past_the_worktree(
        tmp_path, repo, monkeypatch, capsys, state):
    extra = {"resumed_from": "old"} if state in ("prior", "stash-blocked") else {}
    if state == "missing":
        extra["worktree"] = str(tmp_path / "gone")
    wt, run_dir, fake = _setup(tmp_path, repo, monkeypatch, "slug1", export_status="n/a", **extra)
    if state in ("prior", "stash-blocked", "occupied"):
        (wt / "work.txt").write_text("x")
    if state == "stash-blocked":
        stash_dir_for(wt, "slug1").mkdir()
    runs.cmd_clean(_args("slug1"))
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
    assert (_third("slug1", "n/a") in out) == (state in ("missing", "stash-blocked"))
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_clean_keeps_unexported_volume.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_clean_keeps_unexported_volume.py tests/test_runs.py tests/test_export_worktree_state.py` (expect `210 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
```````

### Brief C: resume does not start on a run with no finished export

This brief adds `volume_exists` and `DOCKER_ABSENT_RE` to `dirtywork/sandbox/docker_cli.py`, adds the
second step to `check_resumable` in `dirtywork/resume.py`, makes `_export_locked` ask Docker through
`volume_exists` and extends its refusal, and adds `tests/test_resume_refuses_unexported_run.py`. The brief
is 28,263 bytes, has 10 edit pairs and 1 new file, and its sha256 starts with `daaab8b1b23c9d1c`.

```````text
Issue #237 and issue #238, brief C (resume does not start on a run with no finished export). It builds on briefs A and B, which are already in this tree. Until now "dirtywork resume" accepted a Docker run whose work was never exported, and the new run then started from a worktree that did not hold that work. This brief makes `check_resumable` in `dirtywork/resume.py` refuse such a run in the two worktree states that `runs export` accepts, with a text that says what to do next. To ask Docker whether the volume still exists it adds `volume_exists` to `dirtywork/sandbox/docker_cli.py` and moves the pattern for "no such volume" there as `DOCKER_ABSENT_RE`. `_export_locked` in `dirtywork/runs.py` asks through the same function, so a Docker error that is not "no such volume" now prints "error: cannot query docker: ..." where it used to say that the volume does not exist. The "not empty" refusal of `runs export` gains two sentences when a later run has resumed this one. The new tests are in `tests/test_resume_refuses_unexported_run.py`; they fake Docker and must stay exactly as written.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/runs.py`, `dirtywork/sandbox/docker_cli.py`, `tests/test_runs.py`, `tests/test_resume_refuses_unexported_run.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Four files exist: NEVER write_file or append_file on them; use edit_file with the exact old/new text below. One file is new (`tests/test_resume_refuses_unexported_run.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 12-14 at the base.

OLD:
`````text
from .rundir import read_run_json
from .sandbox import export
from ctypes import byref, c_uint32
`````

NEW:
`````text
from .rundir import read_run_json
from .sandbox import docker_cli, export
from ctypes import byref, c_uint32
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 221-228 at the base; the nearest definition above the change is `preflight_run_worktree` (line 193).

OLD:
`````text
            f"before {gerund} again")


def check_resumable(prior: dict, *, alive=pid_alive) -> None:
    preflight_run_worktree(prior, alive=alive)


def _render_event(event: dict) -> str | None:
`````

NEW:
`````text
            f"before {gerund} again")


def check_resumable(prior: dict, *, alive=pid_alive, volume_exists=None) -> None:
    """Raises ResumeError when the run cannot be resumed. A Docker run with no finished export
    is left to `runs export` in the states that command accepts; `volume_exists` is for tests."""
    preflight_run_worktree(prior, alive=alive)
    volume = prior.get("volume")
    if not volume or prior.get("export_status") == "ok":
        return
    slug = prior["slug"]
    try:
        state = export_worktree_state(prior, slug)
    except OSError as e:
        raise ResumeError(f"cannot read worktree {prior.get('worktree', '')}: {e}")
    if state not in EXPORT_ACCEPTS:
        return
    try:
        exists = (volume_exists or docker_cli.volume_exists)(volume)
    except Exception as e:
        raise ResumeError(f"run {slug} has no finished export, and docker cannot be asked whether its "
                          f"volume {volume} still exists ({e}). Try again when docker answers")
    if exists:
        head = f"run {slug} has no finished export: its work is still in docker volume {volume}"
        first = f"Run 'dirtywork runs export {slug}' first"
        if state == "pristine":
            raise ResumeError(f"{head}, not in the worktree. {first}, then resume")
        # prior: the export parks the present content in this folder, and the preflight refuses on it
        stash = stash_dir_for(Path(prior["worktree"]), slug)
        raise ResumeError(f"{head}. {first}; it keeps the worktree's present content in {stash}, and "
                          f"resume refuses until that folder is deleted (check the export before you "
                          f"delete it)")
    gone = f"run {slug} has no finished export and its docker volume {volume} does not exist, so "
    if state == "pristine":
        raise ResumeError(f"{gone}there is nothing to resume from: the worktree holds only its .git "
                          f"file. Start a new run instead")
    raise ResumeError(f"{gone}nothing of its own is left to resume. Resume run {prior['resumed_from']}, "
                      f"which it was resumed from, if that run still exists, or start a new run")


def _render_event(event: dict) -> str | None:
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 66-72 at the base; the nearest definition above the change is `_iter_run_dirs` (line 60).

OLD:
`````text
            yield d


_DOCKER_ABSENT_RE = re.compile(r"no such (?:object|container|volume)\b", re.IGNORECASE)


def _run_dir_for(slug: str) -> Path:
`````

NEW:
`````text
            yield d


def _run_dir_for(slug: str) -> Path:
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 768-771 at the base; the nearest definition above the change is `_export_locked` (line 745).

OLD:
`````text
    if state == "occupied":
        print(f"error: worktree {worktree} is not empty (it holds more than the .git file); "
              f"the export refuses to overwrite work already on disk", file=sys.stderr)
        return 2
`````

NEW:
`````text
    if state == "occupied":
        resumer = data.get("resumed_by")
        since = (f". Run '{resumer}' has resumed this run since, so the worktree may hold that run's "
                 f"work. If docker volume {volume} still exists, it holds the work of '{args.slug}': "
                 f"move what is in the worktree somewhere else, leave only the .git file there, then "
                 f"run this command again" if resumer and data.get("export_status") != "ok" else "")
        print(f"error: worktree {worktree} is not empty (it holds more than the .git file); "
              f"the export refuses to overwrite work already on disk{since}", file=sys.stderr)
        return 2
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 777-783 at the base; the nearest definition above the change is `_export_locked` (line 745).

OLD:
`````text
    try:
        cp = docker_cli.run(["volume", "inspect", volume], timeout=docker_cli.T_QUERY)
    except Exception as e:
        print(f"error: cannot query docker: {e}", file=sys.stderr)
        return 2
    if cp.returncode != 0:
        print(f"error: volume '{volume}' does not exist -- nothing to export "
`````

NEW:
`````text
    try:
        exists = docker_cli.volume_exists(volume)
    except Exception as e:
        print(f"error: cannot query docker: {e}", file=sys.stderr)
        return 2
    if not exists:
        print(f"error: volume '{volume}' does not exist -- nothing to export "
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1060-1066 at the base; the nearest definition above the change is `_clean_docker_resource` (line 1038).

OLD:
`````text
        text = cp.output.decode("utf-8", errors="replace").strip()
        # Object-level "gone" only: `Error: No such object: <name>` (container),
        # `... no such volume` (volume). A bare "no such" would also match a
        # DAEMON-DOWN message ("dial unix /var/run/docker.sock: connect: no such
        # file or directory") and misfile an outage as "already removed".
        if _DOCKER_ABSENT_RE.search(text):
            # Not a refusal: a completed docker run already removed its container
`````

NEW:
`````text
        text = cp.output.decode("utf-8", errors="replace").strip()
        if docker_cli.DOCKER_ABSENT_RE.search(text):
            # Not a refusal: a completed docker run already removed its container
`````

## PAIR 7
FILE: dirtywork/sandbox/docker_cli.py
KIND: edit_file
old is lines 4-5 at the base.

OLD:
`````text
import os
import stat
`````

NEW:
`````text
import os
import re
import stat
`````

## PAIR 8
FILE: dirtywork/sandbox/docker_cli.py
KIND: edit_file
old is lines 35-38 at the base; the nearest definition above the change is `__init__` (line 33).

OLD:
`````text
        self.timed_out = timed_out


def _warn(msg: str) -> None:
`````

NEW:
`````text
        self.timed_out = timed_out


# Object-level "gone" only. A bare "no such" would also match a daemon-down message
# ("... connect: no such file or directory") and misfile an outage as "already removed".
DOCKER_ABSENT_RE = re.compile(r"no such (?:object|container|volume)\b", re.IGNORECASE)


def _warn(msg: str) -> None:
`````

## PAIR 9
FILE: dirtywork/sandbox/docker_cli.py
KIND: edit_file
old is lines 59-62 at the base; the nearest definition above the change is `run` (line 44).

OLD:
`````text
    return captured


def docker_version(*, run=run) -> str:
`````

NEW:
`````text
    return captured


def volume_exists(name: str) -> bool:
    """True when the volume exists, False when Docker says it does not. Any other failure
    (a stopped daemon, say) raises DockerError with the last line of Docker's output."""
    captured = run(["volume", "inspect", name], timeout=T_QUERY)
    if captured.returncode == 0:
        return True
    text = captured.output.decode("utf-8", "replace")
    if DOCKER_ABSENT_RE.search(text):
        return False
    # Docker prints `[]` before the error line, so the first line is not the error.
    lines = [line.strip() for line in text.splitlines() if line.strip() not in ("", "[]")]
    raise DockerError(lines[-1] if lines else f"docker volume inspect {name} failed")


def docker_version(*, run=run) -> str:
`````

## PAIR 10
FILE: tests/test_runs.py
KIND: edit_file
old is lines 290-292 at the base; the nearest definition above the change is `test_cmd_export_missing_volume_exits_2` (line 287).

OLD:
`````text
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: FakeCaptured(1))
    rc = runs.cmd_export(_export_args("slug1"))
`````

NEW:
`````text
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda *a, **k: FakeCaptured(
                            1, b"[]\nError response from daemon: get dw-slug1-work: no such volume"))
    rc = runs.cmd_export(_export_args("slug1"))
`````

## PAIR 11
FILE: tests/test_resume_refuses_unexported_run.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""Issue #238: `resume` does not start on a Docker run with no finished export."""
from __future__ import annotations

import itertools
import shutil
import subprocess

import pytest

from dirtywork import resume, rundir, runs
from dirtywork.resume import ResumeError, check_resumable, stash_dir_for
from dirtywork.sandbox import docker_cli
from dirtywork.sandbox.export import RunArtifacts
from tests.docker_fakes import FakeDocker, _fail, _ok
from tests.test_export_lock_and_index import _env
from tests.test_resume import _prior as _base_prior
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401

DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"
EXPORT_FIRST = ("run s1 has no finished export: its work is still in docker volume dw-s1-work, not in the "
                "worktree. Run 'dirtywork runs export s1' first, then resume")
NO_DOCKER = ("run s1 has no finished export, and docker cannot be asked whether its volume dw-s1-work "
             "still exists (docker is asleep). Try again when docker answers")
NOTHING_TO_RESUME = ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so "
                     "there is nothing to resume from: the worktree holds only its .git file. "
                     "Start a new run instead")
GONE = ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so nothing of its "
        "own is left to resume. Resume run s0, which it was resumed from, if that run still exists, "
        "or start a new run")
REAL_ABSENT = b"[]\nError response from daemon: get dw-s1-work: no such volume"

STATUSES = ["n/a", "", "export_failed: too many files", None]


def _export_first_prior(tmp_path):
    return ("run s1 has no finished export: its work is still in docker volume dw-s1-work. "
            "Run 'dirtywork runs export s1' first; it keeps the worktree's present content in "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}, and resume refuses until that folder is deleted "
            "(check the export before you delete it)")


def _prior(tmp_path, **over):
    """A Docker run whose worktree holds only the .git file; `over` edits run.json."""
    prior = _base_prior(tmp_path, sandbox="docker", volume="dw-s1-work", export_status="n/a")
    prior.update(over)
    return {k: v for k, v in prior.items() if v is not None or k in ("volume", "worktree")}


def _docker(monkeypatch, answer=None):
    """A fake docker whose `volume inspect` says exists (None), absent or `answer`."""
    fake = FakeDocker()
    fake.script(["volume", "inspect"], answer or _ok(b"[]"))
    monkeypatch.setattr(docker_cli, "run", fake.run)
    return fake


def _absent():
    return _fail(b"Error: No such volume: dw-s1-work")


def _fill(tmp_path):
    (tmp_path / "wt" / "old.txt").write_text("already there")


def _refusal(prior, **kw):
    with pytest.raises(ResumeError) as e:
        check_resumable(prior, **kw)
    return str(e.value)


@pytest.mark.parametrize("status", STATUSES)
def test_live_volume_is_refused(tmp_path, monkeypatch, status):
    fake = _docker(monkeypatch)
    assert _refusal(_prior(tmp_path, export_status=status)) == EXPORT_FIRST
    assert fake.calls == [(["volume", "inspect", "dw-s1-work"], docker_cli.T_QUERY, None)]


def test_live_volume_of_a_resume_with_content_is_refused(tmp_path, monkeypatch):
    _docker(monkeypatch)
    prior = _prior(tmp_path, resumed_from="s0")
    _fill(tmp_path)
    assert _refusal(prior) == _export_first_prior(tmp_path)


@pytest.mark.parametrize("status", STATUSES)
def test_no_volume_and_a_pristine_worktree_is_refused(tmp_path, monkeypatch, status):
    _docker(monkeypatch, _fail(REAL_ABSENT))
    assert _refusal(_prior(tmp_path, export_status=status)) == NOTHING_TO_RESUME


@pytest.mark.parametrize("status", STATUSES)
def test_no_volume_and_a_prior_export_in_the_worktree_is_refused(tmp_path, monkeypatch, status):
    _docker(monkeypatch, _fail(REAL_ABSENT))
    prior = _prior(tmp_path, resumed_from="s0", export_status=status)
    _fill(tmp_path)
    assert _refusal(prior) == GONE


def test_a_raised_exception_means_docker_cannot_be_asked(tmp_path):
    def asleep(volume):
        raise docker_cli.DockerError("docker is asleep")
    assert _refusal(_prior(tmp_path), volume_exists=asleep) == NO_DOCKER


def test_a_stopped_daemon_is_never_read_as_a_missing_volume(tmp_path, monkeypatch):
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode()))
    expected = NO_DOCKER.replace("docker is asleep", DOWN)
    assert _refusal(_prior(tmp_path)) == expected
    assert "does not exist" not in expected
    prior = _prior(tmp_path, resumed_from="s0")
    _fill(tmp_path)
    assert _refusal(prior) == expected


def test_the_default_question_is_looked_up_when_called(tmp_path, monkeypatch):
    monkeypatch.setattr(docker_cli, "volume_exists", lambda name: name == "dw-s1-work")
    assert _refusal(_prior(tmp_path)) == EXPORT_FIRST


def test_an_unreadable_worktree_is_a_resume_error(tmp_path, monkeypatch):
    def boom(run, slug):
        raise OSError("denied")
    monkeypatch.setattr(resume, "export_worktree_state", boom)
    assert _refusal(_prior(tmp_path)) == f"cannot read worktree {tmp_path / 'wt'}: denied"


def test_late_window_is_accepted_and_docker_is_not_asked(tmp_path, monkeypatch):
    fake = _docker(monkeypatch)
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert check_resumable(prior) is None
    assert fake.calls == []


@pytest.mark.parametrize("over", [{"export_status": "ok"}, {"volume": None, "sandbox": "none"},
                                  {"volume": ""}])
def test_exported_and_host_mode_runs_do_not_list_the_worktree_or_ask_docker(tmp_path, monkeypatch, over):
    fake = _docker(monkeypatch)

    def never(run, slug):
        raise AssertionError("the worktree must not be listed")
    monkeypatch.setattr(resume, "export_worktree_state", never)
    assert check_resumable(_prior(tmp_path, **over)) is None
    assert fake.calls == []


def test_the_stash_refusal_of_the_preflight_still_comes_first(tmp_path, monkeypatch):
    fake = _docker(monkeypatch)
    stash_dir_for(tmp_path / "wt", "s9").mkdir()
    assert "was interrupted and left its pre-resume stash" in _refusal(_prior(tmp_path))
    assert fake.calls == []


def _seed(tmp_path, monkeypatch, state):
    """run.json of run s1 in the runs folder (for cmd_export) and the same dict (for check_resumable)."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    extra = {"resumed_from": "s0"} if state in ("prior", "stash-blocked") else {}
    prior = _prior(tmp_path, **extra)
    if state != "pristine":
        _fill(tmp_path)
    if state == "stash-blocked":
        stash_dir_for(tmp_path / "wt", "s1").mkdir()
    run_dir = tmp_path / "runs" / "s1"
    run_dir.mkdir(parents=True)
    rundir.write_run_json(run_dir, prior)
    return prior


@pytest.mark.parametrize("state,volume", list(itertools.product(
    ["pristine", "prior", "occupied", "stash-blocked"], ["exists", "absent", "error"])))
def test_export_first_is_only_said_when_the_real_export_gets_past_the_worktree(
        tmp_path, monkeypatch, capsys, state, volume):
    prior = _seed(tmp_path, monkeypatch, state)
    fake = _docker(monkeypatch)

    def ask(name):
        if volume == "error":
            raise docker_cli.DockerError("docker is asleep")
        return volume == "exists"
    try:
        check_resumable(prior, volume_exists=ask)
        said = None
    except ResumeError as e:
        said = str(e)
    fake.calls.clear()
    # The volume question ends the export: nothing after it may reach real docker.
    fake.script(["volume", "inspect"], _fail(REAL_ABSENT))
    runs.cmd_export(_export_args("s1"))
    capsys.readouterr()
    got_past = any(c[0][:2] == ["volume", "inspect"] for c in fake.calls)
    export_first = {"pristine": EXPORT_FIRST, "prior": _export_first_prior(tmp_path)}.get(state)
    if said in (EXPORT_FIRST, _export_first_prior(tmp_path)):
        assert got_past
    if state in ("occupied", "stash-blocked"):
        assert said not in (EXPORT_FIRST, _export_first_prior(tmp_path)) and not got_past
    else:
        assert got_past
        assert (said == export_first) == (volume == "exists")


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
    """A linked worktree of the repo (its only commit is empty, so it holds only the .git file)."""
    wt = repo / ".worktrees" / f"dw-{slug}"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", "-b", f"dirtywork/{slug}", str(wt),
                    "HEAD"], check=True)
    return wt


def _export_then_reload(tmp_path, repo, monkeypatch, **over):
    def export_fn(cfg, *, worktree, **kw):
        (worktree / "new.txt").write_text("exported")
        return RunArtifacts(export_status="ok")
    wt = _real_worktree(repo, "slug1")
    if over.get("resumed_from"):
        (wt / "old.txt").write_text("earlier run")
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch, export_fn, wt=wt, export_status="n/a",
                             status="max_turns", **over)
    return wt, run_dir, (lambda: rundir.read_run_json(run_dir)), calls


def test_following_the_advice_for_a_pristine_run_unblocks_the_resume(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch)
    ask = lambda name: True  # noqa: E731
    with pytest.raises(ResumeError, match="Run 'dirtywork runs export slug1' first, then resume"):
        check_resumable(reload(), volume_exists=ask)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert reload()["export_status"] == "ok"
    assert check_resumable(reload(), volume_exists=ask) is None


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
    assert str(e.value).startswith("an earlier resume of this run was interrupted and left its pre-resume "
                                   f"stash at {stash}")
    shutil.rmtree(stash)
    assert check_resumable(reload(), volume_exists=ask) is None
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_resume_refuses_unexported_run.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume_refuses_unexported_run.py tests/test_clean_keeps_unexported_volume.py tests/test_runs.py tests/test_resume.py tests/test_docker_cli.py tests/test_export_flow.py tests/test_export_lock_and_index.py tests/test_export_finishes_interrupted_resume.py` (expect `321 passed, 1 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
```````

### Run

The planner's launch script did the same four things for each step. `<step>` is `A`, `B` or `C`,
`<from>` is the commit the step is stacked on, and `<checkout>` is the path of the dirtywork checkout.

1. It refused to start if another `dirtywork run` was active or the main checkout was not clean.
2. It started the sampler in the background (it blocks in the foreground). The CSV was written outside
   the repository, so that the checkout stayed clean for `--branch-from`, and was copied to
   `docs/superpowers/bench/` afterwards:

   ```
   tools/soak_sampler.sh <scratch folder>/2026-12-13-issue-237-238-<step>-sampler.csv &
   ```

3. It ran the brief, word for word from its file:

   ```
   pipx run --spec 'dirtywork==0.14.1' dirtywork run "$(cat brief-<step>.txt)" \
     --repo <checkout> --branch-from <from> \
     --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 \
     --sandbox docker --image dirtywork-worker-pytest:0.14 --memory 16g --cpus 8 \
     --reasoning-effort none --max-tokens 16384 \
     --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
     --max-turns 60 --timeout 1800
   ```

4. It stopped the sampler: `tools/soak_sampler.sh <the same CSV> --stop`.

`<from>` was a commit id each time, as each run's transcript records it:

| Run | Slug | `--branch-from` |
| --- | --- | --- |
| A | `issue-237-and-issue-238-1213093843-086030f6` | `8dfe06e7326293ccf4ae634b6767bbab5a1a8797` (the base) |
| B | `issue-237-and-issue-238-1213101040-628bdf2f` | `622c30b` (run A's commit) |
| C | `issue-237-and-issue-238-1213101627-181455d9` | `d916a08` (run B's commit) |

Recorded for each run: status, turns, run seconds, prompt and completion tokens, time waiting on the
model and in the verify gate, tool calls, nudges, firewall denials, the container and host suite
counts, the number of files identical to the reference, the verdict, and the sampler file. These go
into the ledger under `docs/superpowers/bench/`.

### Review

For each run, in order:

1. Byte comparison. The run leaves its changes uncommitted, so compare the worktree, not the branch
   tip: every touched file against the same file in the reference commit (A: 3 files, B: 4, C: 5; new
   files with `cmp`). Any difference, or any other touched file, is a finding.
2. `git diff --check`.
3. The full suite on the host, from a scratch Python 3.12 virtual environment.
4. The verdict: `pipx run --spec 'dirtywork==0.14.1' dirtywork runs verdict <slug> accept --note
   "<what was reviewed>"`. The next run is not launched before this is done.
5. The commit, made by the planner on the run's branch.
6. The tree comparison: `git rev-parse <commit>^{tree}` for the commit and for its reference commit
   must be equal.

### Fallback

If a worker's result is wrong or its verify gate fails, resume once with feedback that names the exact
pair or finding (`dirtywork resume <slug> --feedback ...`). Only if that also fails does a Claude
implementer repair the step, and then the PR must say so explicitly. Neither was needed: all three
runs completed, were byte-identical to the reference, and had 0 resumes and 0 nudges.

### After the three runs

- Real-Docker check on the code the worker built (run C's worktree at `f6e7a6a`), done at 10:22 CST on
  2026-12-13: a planner script that creates and removes only volumes named `dw-realcheck-i237-...`
  passed 16 of 16 checks; none were left.
- Docs: `docs/operating.md` was changed by the planner in five passages (resume refusals; `runs
  export` and the Docker question; `runs clean` keeps the volume; the `kept-run-dir` line; the two
  bullets about an interrupted run). The spec and this plan are two further documents; the ledger of
  the three runs is the third.
- The Docker-marked test
  `tests/test_docker_runs.py::test_docker_runs_clean_label_match_removes_pair_and_spares_decoy`, which
  no CI job runs, was run once against the real Docker daemon with the owner's word (11:33 CST): 1
  passed in 3.06 s, and the machine's lists of containers and volumes were the same before and after.
- Waits for the owner: pushing the branch and opening the PR (it sits on PR #236, which is waiting for
  a review). No push has been made and no PR is open.

### Acceptance

- [x] Commit A: `export_worktree_state` and `EXPORT_ACCEPTS` exist; `_export_locked` uses them; no
  existing test changed (done).
- [x] Commit B: `runs clean` without `--force` keeps the volume of an unexported run, with one of
  three texts chosen by the worktree state (done).
- [x] Commit C: `resume` refuses an unexported run in the states `pristine` and `prior`, and
  `runs export` separates "cannot query docker" from "no such volume" (done).
- [x] Three worker runs completed, each with 0 nudges, 0 firewall denials and 0 resumes (done).
- [x] 12 of 12 touched files byte-identical to the reference; each commit's tree equals its
  reference's tree (done).
- [x] The full suite on the host passes after each step: 3,336, 3,373 and 3,425 passed (done).
- [x] Three accept verdicts recorded (done).
- [x] Real-Docker check of the final code, 16 of 16 (done).
- [x] `docs/operating.md` updated (done).
- [x] The Docker-marked test `tests/test_docker_runs.py::test_docker_runs_clean_label_match_removes_pair_and_spares_decoy`
  run against real Docker (done once with the owner's word: 1 passed; no CI job runs that file).
- [ ] Branch pushed and PR opened (not done: needs the owner's word).
- [ ] PR #236, which this stack sits on, reviewed and merged (not done: merge is on hold).
- [ ] Issue #242, a repository-level guard so that no unmarked test can start Docker (not done: it
  comes after this work).
- [ ] Release notes for 0.15.0 (the three items in the spec's "Changed on purpose") put into the release
  text (not done: no release has been cut).
