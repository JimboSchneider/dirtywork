# A resume that never started leaves the earlier run its work: plan (issue #278)

**Goal:** [the design](../specs/2026-12-31-failed-resume-keeps-work-design.md), in two briefs: first the
resume and `runs clean`, then the dashboard list. One brief would have had 31 edits; 30 is the limit
here, because a worker has dropped edits from much longer briefs.

**Files:** `dirtywork/__main__.py`, `dirtywork/resume.py`, `dirtywork/runs.py` (first brief);
`dirtywork/dashboard_data.py` (second brief); five test files.

**Steps**

- [x] Tests first: they fail on `main`; the most important one shows that the earlier run's file is deleted.
- [x] A first version, and two reviewers who try to lose work with it. Two more agents repeat what they found.
- [x] The confirmed findings, each with a test. The reviewers' 240 orders of cleaning again.
- [x] Each condition broken once, to see that a test notices.
- [x] The first brief below, by dirtywork 0.16.0 with the local worker; every byte compared with the tested
      version.
- [x] The second brief below, in the same way.
- [x] Docs, by Claude: `dirtywork/contract/SKILL.md` and `dirtywork/contract/machine-contract.md` with the
      code; the guide, the transcript schema and these pages after the release.
- [x] [Ledger](../bench/2026-12-31-failed-resume-keeps-work-ledger.md).

**What the review looks for:** any order of commands after which work is gone or has no record; a mark that is
missing although a worker started, or set although none did; a run with work that is on no list.

## First brief: "resume"

``````text
A resume that never started must leave the earlier run its work (issue #278). Today a resume marks the earlier run with `resumed_by` before its own sandbox exists, and nothing takes the mark back when the start fails; and `runs clean --force` of such a failed resume deletes the worktree and the branch that hold the earlier run's work. Now the mark is set when the worker starts; a clean of a resume that never started keeps the worktree, the branch and a stash folder, names the run they belong to and corrects a mark that an older version left; and a clean does not touch a worktree in which another run is running. Keep the code DRY and SOLID: each rule stands in one place.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/resume.py`, `dirtywork/runs.py`, `tests/test_main.py`, `tests/test_signals.py`, `tests/test_worker_never_started.py`.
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
old is lines 54-56 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
from .transcript import Transcript
from .resume import (ResumeError, build_resume_task, check_resumable, load_prior_run,
                     preflight_run_worktree, process_start, render_transcript_tail, resolve_run_dir)
`````

NEW:
`````text
from .transcript import Transcript
from .resume import (ResumeError, build_resume_task, check_resumable, continued_runs, load_prior_run,
                     preflight_run_worktree, process_start, render_transcript_tail, resolve_run_dir)
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1022-1026 at the base; the nearest definition above the change is `_execute` (line 1009). OLD has 5 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    _write_run_json_start(run_dir, ctx, args)
    if ctx.prior_run_dir is not None:
        _update_run_json(ctx.prior_run_dir, mark_ended=False, resumed_by=ctx.slug)

    # ---- run ----
`````

NEW:
`````text
    _write_run_json_start(run_dir, ctx, args)

    # ---- run ----
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1036-1041 at the base; the nearest definition above the change is `_execute` (line 1009). OLD has 6 lines, NEW has 7 lines.

OLD:
`````text
    try:
        if args.run_info_file is not None:
            _write_run_info(args.run_info_file, ctx, run_dir=run_dir,
                            transcript_path=transcript_path)
        transcript = Transcript(transcript_path)  # constructed BEFORE the sandbox so sandbox_reset events reach it
        # Bound before it is started: the `finally` below then stops it on
`````

NEW:
`````text
    try:
        # Before all that can fail, so that a run which never starts has an end in it; sandbox_reset events too.
        transcript = Transcript(transcript_path)
        if args.run_info_file is not None:
            _write_run_info(args.run_info_file, ctx, run_dir=run_dir,
                            transcript_path=transcript_path)
        # Bound before it is started: the `finally` below then stops it on
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1113-1114 at the base; the nearest definition above the change is `finalize` (line 1055). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
                                            allow_commit=bool(args.allow_commit))
        result = runner.run(system_prompt, ctx.task)
`````

NEW:
`````text
                                            allow_commit=bool(args.allow_commit))
        for continued in continued_runs(ctx.prior_run_dir):  # not earlier: a resume that never starts takes nothing over
            _update_run_json(continued, mark_ended=False, resumed_by=ctx.slug)
        result = runner.run(system_prompt, ctx.task)
`````

## PAIR 5
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 13-14 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from .rundir import iter_run_dirs, read_run_json, run_json_or_none
from .sandbox import docker_args, docker_cli, export
`````

NEW:
`````text
from .rundir import (RunDirError, iter_run_dirs, read_run_json, run_dir_for, run_json_or_none,
                     update_run_json)
from .sandbox import docker_args, docker_cli, export
`````

## PAIR 6
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 94-100 at the base; the nearest definition above the change is `worker_never_started` (line 94). OLD has 7 lines, NEW has 10 lines.

OLD:
`````text
def worker_never_started(run_dir: Path, run: dict) -> bool:
    """A Docker run with no finished export whose transcript proves that the worker never started: it
    can be read, every line of it that is not empty is an event, and none is one of WORKER_EVENTS.
    Its volume can hold only a copy of the repository or, for a resume, of the worktree."""
    if not no_finished_export(run):
        return False
    try:
`````

NEW:
`````text
def worker_never_started(run_dir: Path, run: dict) -> bool:
    """A Docker run with no finished export whose worker never started. Its volume can hold only a copy
    of the repository or, for a resume, of the worktree."""
    return no_finished_export(run) and _no_worker_event(run_dir)


def _no_worker_event(run_dir: Path) -> bool:
    """The transcript proves that the worker never started: it can be read, every line of it that is not
    empty is an event, and none is one of WORKER_EVENTS."""
    try:
`````

## PAIR 7
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 103-105 at the base; the nearest definition above the change is `worker_never_started` (line 94). OLD has 3 lines, NEW has 8 lines.

OLD:
`````text
                       for line in fh if line.strip())
    except (OSError, ValueError, AttributeError):  # AttributeError: a line that is not an object
        return False
`````

NEW:
`````text
                       for line in fh if line.strip())
    except (OSError, ValueError, AttributeError, RecursionError):  # AttributeError: a line that is not an object
        return False


def _took_nothing_over(run_dir: Path, run: dict) -> bool:
    """A resume whose worker never started: the worktree and what is in it still belong to an earlier run."""
    return bool(run.get("resumed_from")) and _no_worker_event(run_dir)
`````

## PAIR 8
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 111-112 at the base; the nearest definition above the change is `_brought_no_work` (line 108). OLD has 2 lines, NEW has 51 lines.

OLD:
`````text
        return False
    return worker_never_started(run_dir, run)
`````

NEW:
`````text
        return False
    return worker_never_started(run_dir, run) or _took_nothing_over(run_dir, run)


def continued_runs(run_dir: Path | None) -> list:
    """The runs whose work a resume of this run takes over: this one and, behind each resume that never
    started, the run before it. Empty for None, a run that is no resume."""
    found = []
    while run_dir is not None and run_dir not in found:
        found.append(run_dir)
        run = run_json_or_none(run_dir) or {}
        try:
            run_dir = run_dir_for(run["resumed_from"], run_dir.parent) if _took_nothing_over(run_dir, run) else None
        except (RunDirError, TypeError):  # edited by hand: not a slug
            break
    return found


def _others_in_worktree(runs_dir: Path, run: dict, slug: str):
    """(folder, record) of every other run that was recorded with this run's worktree."""
    worktree = run.get("worktree")
    for run_dir in iter_run_dirs(runs_dir) if worktree else ():
        other = None if run_dir.name == slug else run_json_or_none(run_dir)
        if other is not None and other.get("worktree") == worktree:
            yield run_dir, other


def live_run_in_worktree(runs_dir: Path, run: dict, slug: str) -> str | None:
    """The slug of another run that is at work in this run's worktree now, its setup included."""
    return next((run_dir.name for run_dir, other in _others_in_worktree(runs_dir, run, slug)
                 if other.get("status") == "running" and still_running(other)), None)


def owner_of_borrowed_worktree(runs_dir: Path, run: dict, slug: str) -> str | None:
    """For a resume that never started: the slug of the run whose work came into the worktree last. None
    for every other run, and when no such record is left."""
    if not _took_nothing_over(Path(runs_dir) / slug, run):
        return None
    return later_run_in_worktree(runs_dir, {"worktree": run.get("worktree")}, slug)


def correct_resumed_by(runs_dir: Path, run: dict, slug: str) -> None:
    """Before the record of a resume that never started goes: when the earlier run names it in
    `resumed_by` (0.16.0 and older set that before the worker started), let it name the run that did
    bring work in, or none."""
    if not _took_nothing_over(Path(runs_dir) / slug, run):
        return
    for run_dir, other in _others_in_worktree(runs_dir, run, slug):
        if other.get("resumed_by") == slug:
            took_over = later_run_in_worktree(runs_dir, {**other, "resumed_by": None}, run_dir.name)
            update_run_json(run_dir, lambda current: {**current, "resumed_by": took_over})
`````

## PAIR 9
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 120-126 at the base; the nearest definition above the change is `later_run_in_worktree` (line 115). OLD has 7 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    started brought no work in, so it does not count."""
    worktree = run.get("worktree")
    last_time, last = str(run.get("started") or ""), None
    for run_dir in iter_run_dirs(runs_dir) if worktree else ():
        other = None if run_dir.name == slug else run_json_or_none(run_dir)
        if other is None or other.get("worktree") != worktree or _brought_no_work(run_dir, other):
            continue
`````

NEW:
`````text
    started brought no work in, so it does not count."""
    last_time, last = str(run.get("started") or ""), None
    for run_dir, other in _others_in_worktree(runs_dir, run, slug):
        if _brought_no_work(run_dir, other):
            continue
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 31-32 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold,
                     never_started_refusal, never_started_way_on, worker_never_started)
`````

NEW:
`````text
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold,
                     correct_resumed_by, live_run_in_worktree, owner_of_borrowed_worktree,
                     never_started_refusal, never_started_way_on, worker_never_started)
`````

## PAIR 11
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1328-1329 at the base; the nearest definition above the change is `_worktree_fate` (line 1328). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def _worktree_fate(data: dict) -> tuple[str, tuple | None]:
    """What a clean does to the run's worktree, changing nothing: it "removes" it, finds it "gone" or
`````

NEW:
`````text
def _worktree_fate(data: dict, slug: str) -> tuple[str, tuple | None]:
    """What a clean does to the run's worktree, changing nothing: it "removes" it, finds it "gone" or
`````

## PAIR 12
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1340-1343 at the base; the nearest definition above the change is `_worktree_fate` (line 1328). OLD has 4 lines, NEW has 14 lines.

OLD:
`````text
                         f"run `dirtywork runs clean {resumed_by}` to remove them")
    if not Path(worktree).exists():
        return "gone", ("absent-worktree", f"'{worktree}': already gone")
    foreign = _foreign_worktree(worktree, repo)
`````

NEW:
`````text
                         f"run `dirtywork runs clean {resumed_by}` to remove them")
    owner = owner_of_borrowed_worktree(rundir.RUNS_DIR, data, slug)
    present = Path(worktree).exists()
    if not (present or owner):
        return "gone", ("absent-worktree", f"'{worktree}': already gone")
    live = live_run_in_worktree(rundir.RUNS_DIR, data, slug)
    if live:
        return "keeps", ("skip-worktree", f"'{worktree}': run {live} is running in it; wait for it or stop it")
    if owner:
        holds = "it holds the work" if present else "already gone, but the branch stays: it can hold commits"
        return "keeps", ("kept-worktree",
                         f"'{worktree}': {holds} of run {owner}, and the worker of this run never started -- "
                         f"run `dirtywork runs clean {owner}` to remove what is left")
    foreign = _foreign_worktree(worktree, repo)
`````

## PAIR 13
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1354-1356 at the base; the nearest definition above the change is `_clean_worktree_and_branch` (line 1349). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    repo = data.get("repo", "")
    fate, line = _worktree_fate(data)
    if fate == "gone":
`````

NEW:
`````text
    repo = data.get("repo", "")
    fate, line = _worktree_fate(data, slug)
    if fate == "gone":
`````

## PAIR 14
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1405-1408 at the base; the nearest definition above the change is `_stash_targets` (line 1404). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    """The stash folders a clean of run `slug` takes when it takes any: the one that run made and,
    only when the worktree itself is cleared (removed, or already gone), every other one beside it."""
    if not data.get("worktree"):
        return []
`````

NEW:
`````text
    """The stash folders a clean of run `slug` takes when it takes any: the one that run made and,
    only when the worktree itself is cleared (removed, or already gone), every other one beside it. None
    for a resume that never started: what it moved aside is the work of the run it was to continue."""
    if not data.get("worktree") or owner_of_borrowed_worktree(rundir.RUNS_DIR, data, slug):
        return []
`````

## PAIR 15
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1419-1421 at the base; the nearest definition above the change is `_log_kept_stashes` (line 1416). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        return
    at_risk = _stash_targets(data, slug, _worktree_fate(data)[0] != "keeps")
    for stash in find_stashes(Path(data["worktree"])):
`````

NEW:
`````text
        return
    at_risk = _stash_targets(data, slug, _worktree_fate(data, slug)[0] != "keeps")
    for stash in find_stashes(Path(data["worktree"])):
`````

## PAIR 16
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1464-1466 at the base; the nearest definition above the change is `_force_does` (line 1462). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    the check that keeps a volume with no finished export applies."""
    fate = _worktree_fate(data)[0]
    does = ["skips the check that keeps a volume with no finished export"] if guarded else []
`````

NEW:
`````text
    the check that keeps a volume with no finished export applies."""
    fate = _worktree_fate(data, slug)[0]
    does = ["skips the check that keeps a volume with no finished export"] if guarded else []
`````

## PAIR 17
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1662-1663 at the base; the nearest definition above the change is `_clean_locked` (line 1624). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
        return log, False
    return log, True
`````

NEW:
`````text
        return log, False
    correct_resumed_by(rundir.RUNS_DIR, data, slug)
    return log, True
`````

## PAIR 18
FILE: tests/test_main.py
KIND: edit_file
old is lines 1682-1685 at the base; the nearest definition above the change is `start` (line 1675). OLD has 4 lines, NEW has 17 lines.

OLD:
`````text
    assert Path(first["worktree"]).is_dir()            # prior work preserved


def _install_docker_fake(monkeypatch, tmp_path, start_calls: list):
`````

NEW:
`````text
    assert Path(first["worktree"]).is_dir()            # prior work preserved
    assert "resumed_by" not in json.loads((Path(first["run_dir"]) / "run.json").read_text())


def test_a_resume_of_a_failed_resume_takes_over_from_the_first_run_too(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = Path(json.loads(capsys.readouterr().out)["run_dir"])
    assert m.main(["resume", first.name, "--feedback", "x", "--run-info-file", str(tmp_path / "no" / "f")]) == 1
    failed = Path(json.loads(capsys.readouterr().out)["run_dir"])
    assert "resumed_by" not in json.loads((first / "run.json").read_text())
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    m.main(["resume", failed.name, "--feedback", "keep going"])
    last = Path(json.loads(capsys.readouterr().out)["run_dir"]).name
    assert [json.loads((d / "run.json").read_text())["resumed_by"] for d in (first, failed)] == [last, last]


def _install_docker_fake(monkeypatch, tmp_path, start_calls: list):
`````

## PAIR 19
FILE: tests/test_signals.py
KIND: edit_file
old is lines 315-318 at the base; the nearest definition above the change is `test_sigterm_on_resume_before_run_json_is_deferred_then_interrupted` (line 307). OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert payload["worktree"] == first["worktree"]
    prior = json.loads((Path(first["run_dir"]) / "run.json").read_text())
    assert prior["resumed_by"] == Path(payload["run_dir"]).name
    _assert_handlers_restored(sentinel)
`````

NEW:
`````text
    assert payload["worktree"] == first["worktree"]
    assert "resumed_by" not in json.loads((Path(first["run_dir"]) / "run.json").read_text())
    _assert_handlers_restored(sentinel)
`````

## PAIR 20
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 13-15 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
from dirtywork import rundir, runs
from dirtywork.resume import (ResumeError, check_resumable, later_run_in_worktree, load_prior_run,
                              occupied_ways_on, stash_dir_for, worker_never_started)
`````

NEW:
`````text
from dirtywork import rundir, runs
from dirtywork.resume import (ResumeError, check_resumable, continued_runs, later_run_in_worktree, load_prior_run,
                              occupied_ways_on, stash_dir_for, worker_never_started)
`````

## PAIR 21
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 258-260 at the base; the nearest definition above the change is `test_clean_of_a_resumed_run_that_never_started_says_to_resume_the_earlier_one` (line 250). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
            f"old instead\n") in out
    assert f"removes the worktree {wt}, which may hold the work of run old or of a later run, with any" in out
    assert (wt / "work.txt").exists()
`````

NEW:
`````text
            f"old instead\n") in out
    assert "removes the worktree" not in out and "deletes branch" not in out
    assert (wt / "work.txt").exists()
`````

## PAIR 22
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is line 478 at the base; the nearest definition above the change is `run` (line 469). OLD has 1 line, NEW has 125 lines.

OLD:
`````text
    assert runs._worktree_checked_out_branch(data["repo"], data["worktree"]) is None
`````

NEW:
`````text
    assert runs._worktree_checked_out_branch(data["repo"], data["worktree"]) is None


# ---- a resume that never started leaves the earlier run its work (issue #278) ----


def test_clean_of_a_resume_that_never_started_keeps_the_earlier_runs_work(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, fake = _resumed(tmp_path, repo, monkeypatch)
    rc, out = _clean(capsys, force=True)
    assert rc == 0, out
    assert (f"kept-worktree: '{wt}': it holds the work of run old, and the worker of this run never started -- "
            f"run `dirtywork runs clean old` to remove what is left\n") in out
    assert (wt / "work.txt").exists() and _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert len(_volume_rms(fake)) == 1 and not run_dir.exists()
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] is None


def test_the_mark_goes_to_the_resume_that_did_the_work(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "between", wt, export_status="ok", started="2026-01-01T12", ended="2026-01-01T13")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (wt / "work.txt").exists()
    assert "it holds the work of run between" in out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] == "between"


@pytest.mark.parametrize("extra", [{"sandbox": "none", "volume": None, "container": None}, {"export_status": "ok"}],
                         ids=["host-mode", "exported"])
def test_every_kind_of_failed_resume_gives_the_worktree_back(tmp_path, repo, monkeypatch, capsys, extra):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch, **extra)
    _sibling(tmp_path, "also-failed", wt, events=("run_end",), started="2026-01-03", resumed_from="old", **extra)
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (wt / "work.txt").exists(), out
    assert "it holds the work of run old" in out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] is None


def test_what_a_failed_resume_moved_aside_is_kept(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch)
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (wt / "work.txt").rename(stash / "work.txt")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (stash / "work.txt").exists(), out
    assert f"kept-stash: {stash}: kept" in out and "removed-stash" not in out


def test_a_failed_resume_is_not_cleaned_while_another_one_runs(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _sibling(tmp_path, "next", wt, events=(), status="running", host_pid=os.getpid(), resumed_from="old")
    rc, out = _clean(capsys, force=True)
    assert rc == 1 and run_dir.exists() and "run next is running in it" in out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] == "slug1"


def test_a_transcript_nested_too_deep_does_not_stop_a_clean(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, _ = _run(tmp_path, repo, monkeypatch, export_status="ok", resumed_from="gone")
    (run_dir / "transcript.jsonl").write_text("[" * 200_000 + "\n")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not run_dir.exists(), out


def test_a_resume_takes_over_from_the_runs_behind_a_failed_one(tmp_path):
    runs_dir, wt = tmp_path / "runs", tmp_path / "wt"
    _sibling(tmp_path, "a", wt)
    _sibling(tmp_path, "b", wt, resumed_from="a")
    _sibling(tmp_path, "failed", wt, events=("run_end",), resumed_from="b")
    _sibling(tmp_path, "again", wt, events=("run_end",), resumed_from="failed")
    assert [d.name for d in continued_runs(runs_dir / "again")] == ["again", "failed", "b"]
    assert continued_runs(None) == []
    _sibling(tmp_path, "failed", wt, events=("run_end",), resumed_from="again")
    assert [d.name for d in continued_runs(runs_dir / "again")] == ["again", "failed"]
    _sibling(tmp_path, "failed", wt, events=("run_end",), resumed_from="../elsewhere")
    assert [d.name for d in continued_runs(runs_dir / "again")] == ["again", "failed"]


def test_a_resume_that_worked_still_takes_the_worktree_with_it(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not wt.exists(), out
    assert json.loads((tmp_path / "runs" / "old" / "run.json").read_text())["resumed_by"] == "slug1"


def test_with_the_worktree_gone_the_branch_of_the_earlier_run_stays(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _resumed(tmp_path, repo, monkeypatch)
    _git(repo, "worktree", "remove", "--force", str(wt))
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not run_dir.exists(), out
    assert f"kept-worktree: '{wt}': already gone, but the branch stays: it can hold commits of run old, and" in out
    assert _git(repo, "branch", "--list", "dirtywork/slug1").stdout


def test_with_no_other_record_left_force_removes_the_worktree(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, resumed_from="old")
    rc, out = _clean(capsys)
    assert f"removes the worktree {wt}, which may hold the work of run old or of a later run, with any" in out
    rc, out = _clean(capsys, force=True)
    assert rc == 0, out
    assert not wt.exists() and not run_dir.exists()


def test_clean_leaves_a_worktree_that_a_live_run_uses(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    _sibling(tmp_path, "starting", wt, events=(), status="running", host_pid=os.getpid(), resumed_from="slug1")
    rc, out = _clean(capsys, force=True)
    assert rc == 1 and wt.exists() and run_dir.exists()
    assert f"skip-worktree: '{wt}': run starting is running in it; wait for it or stop it\n" in out


@pytest.mark.parametrize("extra", [{"status": "running", "host_pid": 999999}, {"status": "completed", "host_pid": "me"}],
                         ids=["dead", "ended"])
def test_a_run_that_is_over_does_not_stop_a_clean(tmp_path, repo, monkeypatch, capsys, extra):
    wt, _, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), export_status="ok")
    extra = dict(extra, host_pid=os.getpid() if extra["host_pid"] == "me" else extra["host_pid"])
    _sibling(tmp_path, "over", wt, **extra)
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and not wt.exists(), out


def test_a_mark_that_names_another_run_stays(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _resumed(tmp_path, repo, monkeypatch)
    old = _sibling(tmp_path, "old", wt, export_status="ok", started="2026-01-01", resumed_by="cleaned-since")
    rc, out = _clean(capsys, force=True)
    assert rc == 0 and (wt / "work.txt").exists(), out
    assert json.loads((old / "run.json").read_text())["resumed_by"] == "cleaned-since"
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py tests/test_main.py tests/test_signals.py` (expect `250 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Second brief: "list"

``````text
The dashboard part of issue #278. A resume whose worker never started has nothing of its own to review: the work in the worktree is the earlier run's. The dashboard still lists every such resume under "Needs review". Now it does so only while that resume is the only way to the earlier work, because the earlier run's record is gone or still names it in `resumed_by`. A resume that was killed before its worker started counts too. Reading a run.json stood in three places; it moves into one function. Keep the code DRY and SOLID.

Touch ONLY these files: `dirtywork/dashboard_data.py`, `tests/test_dashboard_needs_review.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/dashboard_data.py`, not `/work/dirtywork/dashboard_data.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 299-300 at the base; the nearest definition above the change is `_timeline` (line 271). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
# The only statuses that a run can get when it fails before its worker started.
_FAILED_START = ("sandbox_error", "model_error", "interrupted")
`````

NEW:
`````text
# The only statuses that a run can get when it fails before its worker started.
_FAILED_START = ("sandbox_error", "model_error", "interrupted", "running")
`````

## PAIR 2
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 304-308 at the base; the nearest definition above the change is `_never_started` (line 303). OLD has 5 lines, NEW has 20 lines.

OLD:
`````text
    """The records prove that the worker never started, so there is nothing to review. A missing or
    damaged record proves nothing. A resume does not count: it can be the only run on the list that
    leads to the work of the run it continued."""
    return bool(status in _FAILED_START and transcript["end"] and not metadata.get("resumed_from")
                and not (transcript["worker_started"] or warnings or transcript["warnings"]))
`````

NEW:
`````text
    """The records prove that the worker never started, so there is nothing to review. A missing or
    damaged record proves nothing. A first run must have recorded its end; a resume that was killed before
    that left nothing but the earlier run's work."""
    over = transcript["end"] or metadata.get("resumed_from")
    return bool(status in _FAILED_START and over
                and not (transcript["worker_started"] or warnings or transcript["warnings"]))


def _run_metadata(directory):
    with _open_regular(directory / "run.json") as source:
        raw = source.read(MAX_LINE + 1)
    if len(raw) > MAX_LINE:
        raise ValueError("run.json exceeds 1 MiB")
    metadata = json.loads(raw)
    if not isinstance(metadata, dict):
        raise ValueError("run.json is not an object")
    return metadata


_UNREADABLE = (OSError, ValueError, UnicodeError, RecursionError)
`````

## PAIR 3
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 341-349 at the base; the nearest definition above the change is `set_task_type` (line 327). OLD has 9 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
            try:
                with _open_regular(directory / "run.json") as source:
                    raw = source.read(MAX_LINE + 1)
                if len(raw) > MAX_LINE:
                    raise ValueError("Run metadata is too large.")
                data = json.loads(raw)
                if not isinstance(data, dict):
                    raise ValueError("Run metadata is not an object.")
            except (OSError, ValueError, UnicodeError, RecursionError) as e:
`````

NEW:
`````text
            try:
                data = _run_metadata(directory)
            except (OSError, ValueError, UnicodeError, RecursionError) as e:
`````

## PAIR 4
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 374-382 at the base; the nearest definition above the change is `review_action` (line 363). OLD has 9 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
            try:
                with _open_regular(directory / "run.json") as source:
                    raw = source.read(MAX_LINE + 1)
                if len(raw) > MAX_LINE:
                    raise ValueError("Run metadata is too large.")
                data = json.loads(raw)
                if not isinstance(data, dict):
                    raise ValueError("Run metadata is not an object.")
            except (OSError, ValueError, RecursionError) as e:
`````

NEW:
`````text
            try:
                data = _run_metadata(directory)
            except (OSError, ValueError, RecursionError) as e:
`````

## PAIR 5
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 497-499 at the base; the nearest definition above the change is `detail` (line 495). OLD has 3 lines, NEW has 14 lines.

OLD:
`````text
            return self._detail(slug, now or datetime.now(timezone.utc))

    def _detail(self, slug, now, *, full_task=False):
`````

NEW:
`````text
            return self._detail(slug, now or datetime.now(timezone.utc))

    def _leads_to_earlier_work(self, metadata, slug):
        """Whether a resume that never started is the only way to the work of the run it was to continue:
        that run's record cannot be read, or it still names this resume as the one that took over."""
        earlier = metadata.get("resumed_from")
        if not earlier:
            return False
        try:
            return _run_metadata(rundir.run_dir_for(str(earlier), self.root)).get("resumed_by") == slug
        except (rundir.RunDirError, *_UNREADABLE):
            return True

    def _detail(self, slug, now, *, full_task=False):
`````

## PAIR 6
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 509-518 at the base; the nearest definition above the change is `_detail` (line 499). OLD has 10 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        try:
            with _open_regular(directory / "run.json") as source:
                raw = source.read(MAX_LINE + 1)
            if len(raw) > MAX_LINE:
                raise ValueError("run.json exceeds 1 MiB")
            metadata = json.loads(raw)
            if not isinstance(metadata, dict):
                raise ValueError("run.json is not an object")
        except (OSError, ValueError, UnicodeError, RecursionError) as e:
            metadata = {}
`````

NEW:
`````text
        try:
            metadata = _run_metadata(directory)
        except _UNREADABLE as e:
            metadata = {}
`````

## PAIR 7
FILE: dirtywork/dashboard_data.py
KIND: edit_file
old is lines 543-545 at the base; the nearest definition above the change is `_detail` (line 499). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
        review_started = timestamp(metadata.get("review_started_at"))
        reviewable = not (metadata.get("resumed_by") or _never_started(metadata, transcript, status, warnings))
        reviewing = bool(review_started and review_started <= now and verdict is None and reviewable)
`````

NEW:
`````text
        review_started = timestamp(metadata.get("review_started_at"))
        reviewable = not (metadata.get("resumed_by") or (_never_started(metadata, transcript, status, warnings)
                                                         and not self._leads_to_earlier_work(metadata, slug)))
        reviewing = bool(review_started and review_started <= now and verdict is None and reviewable)
`````

## PAIR 8
FILE: tests/test_dashboard_needs_review.py
KIND: edit_file
old is lines 112-114 at the base; the nearest definition above the change is `test_a_run_whose_worker_never_started_has_nothing_to_review` (line 95). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    ([], {}),
], ids=["resume", "completed", "started", "answered", "used-a-tool", "start-too-large", "damaged-line", "empty"])
def test_a_failed_run_waits_unless_its_records_prove_that_the_worker_never_started(tmp_path, lines, metadata):
`````

NEW:
`````text
    ([], {}),
], ids=["resume-of-a-lost-run", "completed", "started", "answered", "used-a-tool", "start-too-large", "damaged-line", "empty"])
def test_a_failed_run_waits_unless_its_records_prove_that_the_worker_never_started(tmp_path, lines, metadata):
`````

## PAIR 9
FILE: tests/test_dashboard_needs_review.py
KIND: edit_file
old is lines 125-126 at the base; the nearest definition above the change is `test_a_failed_run_with_a_damaged_or_missing_record_waits` (line 119). OLD has 2 lines, NEW has 19 lines.

OLD:
`````text
    (tmp_path / "one" / "transcript.jsonl").unlink()
    assert waiting(store, "one") is True
`````

NEW:
`````text
    (tmp_path / "one" / "transcript.jsonl").unlink()
    assert waiting(store, "one") is True


@pytest.mark.parametrize("resumed_by,waits", [(None, False), ("later", False), ("one", True)])
def test_a_resume_that_never_started_waits_only_while_the_earlier_run_names_it(tmp_path, resumed_by, waits):
    record(tmp_path, "earlier", task="Fix the parser.", resumed_by=resumed_by)
    failed_run(tmp_path, END, resumed_from="earlier")
    store = RunStore(tmp_path)
    assert waiting(store, "one") is waits
    assert waiting(store, "earlier") is (resumed_by is None)


@pytest.mark.parametrize("status", ["running", "interrupted"])
def test_a_resume_killed_before_its_worker_started_leaves_only_the_earlier_run_waiting(tmp_path, status):
    record(tmp_path, "earlier", task="Fix the parser.")
    failed_run(tmp_path, status=status, host_pid=999999, resumed_from="earlier")
    store = RunStore(tmp_path)
    assert (waiting(store, "one"), waiting(store, "earlier")) == (False, True)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard_needs_review.py tests/test_dashboard.py` (expect `119 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
