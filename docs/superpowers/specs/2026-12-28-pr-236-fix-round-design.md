# PR #236 fix round: two ways `runs export` can lose work, and four related defects

Date: 2026-12-28. Status: built by six dirtywork runs (plan `docs/superpowers/plans/2026-12-28-pr-236-fix-round.md`,
ledger `docs/superpowers/bench/2026-12-28-pr-236-fix-round-ledger.md`). This is the third version of the design. The first
two were rejected or corrected by reviews that tried to break them; the ledger says what was wrong.

A review of PR #236 on 2026-12-28 found two blocking problems:

1. `dirtywork runs export` of an older interrupted resume moved a later run's finished work out of the worktree.
2. `dirtywork runs export` could advise emptying the worktree when the Docker volume was already gone, so the only full copy
   of the work could be thrown away.

It also found four smaller ones: the volume was not kept by default in every early end; `resume`, `runs snapshot` and
`--branch-from` advised deleting a stash that can be the only copy; a file error while content is moved aside ended in a
traceback; and some tests could not notice a volume that is removed too early.

Base: commit `622c30b` (= PR #236 head `8dfe06e` + the already accepted refactor that adds
`resume.export_worktree_state`). Two commits on top: F1 (sandbox side), F2 (`runs export` and `resume` side).
Each part must be green on its own. The worker built them as six smaller steps, W1 and W2 for F1, W3 to W6 for F2.

Words used below: B is the run being exported. W is its worktree. V is its Docker volume.
S is `stash_dir_for(W, B)`. "Finished export" means `run.json` has `export_status == "ok"`.

Rules for everything here:
- DRY and SOLID. A duplicated block or a function with two jobs is an important defect, not a style note.
- A message may only say what the code has checked. It never says which of two copies is newer, and it never tells the
  user to delete or empty a worktree or a stash. "Move it to a place you keep" is always enough: it clears every refusal.
- No new behaviour outside this list. Findings outside it go to a follow-up issue.
- Existing comments and docstrings that a change makes untrue are corrected in the same commit.
- Tests never start real Docker.

## F1: sandbox side

F1.1 `sandbox/export.py`, `stash_worktree_content`: undo on failure.
  New helper `_move_stash_back(worktree, aside)`: move every entry of `aside` into `worktree`, then `aside.rmdir()`.
  `restore_worktree_content` = `_cleanup_to_dot_git_only(worktree)` + `_move_stash_back(...)`.
  `stash_worktree_content`: after `aside.mkdir()`, the moving loop is in `try`; `except BaseException:` calls
  `_move_stash_back`, ignores an `OSError` from it (what could not go back stays in `aside`), and re-raises the FIRST
  error. It must NOT use `restore_worktree_content`: that wipes the worktree, which still holds entries not yet moved.
  Docstring: if the undo fails too, the rest stays in `aside`.

F1.2 `resume.py`: `finish_by_hand_note(worktree, slug, volume) -> str`, next to `stash_dir_for`. The text that
  `runs.cmd_export` prints today after "interrupted: " when the work is already in the worktree, byte for byte:
    "the work of '<slug>' is exported into <W>, but the last steps did not finish. If git status there looks wrong,
     run: git -C <W> read-tree HEAD."
    + (volume given)  " If docker volume <V> still exists, remove it with: docker volume rm <V>."
    + `earlier_content_note(worktree, slug)`: " Earlier content of the worktree is at <S>." when S exists, else "".
      A helper of its own, because every message that can leave S behind ends with it (F1.5, F2.5).
  (today: "The worktree's earlier content is kept at <S>."; that is untrue in stop() when Ctrl-C landed inside the removal
  of S and part of it is gone.) `volume` is None when the volume is meant to stay (`--keep-volume`). `cmd_export` uses it;
  the rest of its output is unchanged.

F1.3 `sandbox/docker.py`: the volume is kept by default.
  Rename `_export_unfinished` to the public attribute `export_pending` (docker.py and tests). Meaning: "the volume may
  hold work that is not safely on the host; stop() keeps it". False in `__init__` (a sandbox that never came up holds
  no work, and `_build_sandbox`'s own stop() must still remove the volume). `__main__._execute` sets
  `sandbox.export_pending = True` on the line right after `sandbox_started = True` (attribute, not a method: test
  doubles have no such method; harmless in host mode, say so in a short comment). `finalize()` still sets it True
  itself. Only `_finish_export` sets it False.

F1.4 `_finish_export` order: remove the stash, read the git index, THEN `export_pending = False`, then `_finalized`.
  So an interrupt or error in these steps keeps the volume. (Before: the flag was cleared first, stop() deleted the
  volume without a word, and `runs export` later told the user to empty the worktree, which was the only full copy.)

F1.5 `_stop_volume`: when it keeps the volume because of `export_pending`:
  - `_exported` is None: today's line + `earlier_content_note(W, slug)` (an interrupted restore can leave S).
  - `_exported` is set: `docker volume <V> kept: ` + `finish_by_hand_note(W, slug, V)`.
  With `--keep-volume` the same lines are printed, without the advice to remove the volume (`finish_by_hand_note` gets None).
  The docstring of `__main__._fail_run` says the work is lost to stop() unless it is recovered first: correct that (stop()
  keeps the volume now). `_fail_run` no longer sets `keep_volume` itself: `export_pending` already keeps the volume there,
  and setting it hid the line that says how to finish.

F1 tests (extend the PR's own test files where the subject is already covered; reuse their helpers, do not copy them):
  - stash undo: the second rename fails with OSError -> everything back in W, S gone, the first error raised;
    the same with KeyboardInterrupt; an undo that also fails -> first error raised, the rest is still in S, nothing lost.
  - finalize of a seeded sandbox whose stash fails -> raises, W exactly as before, no `volume rm` after stop().
  - `export_pending = True` and stop() without finalize() -> no `volume rm`, today's hint printed once.
  - through `__main__` with the existing Docker fakes: the sandbox has `export_pending is True` once the run started; and
    a Ctrl-C that lands after `finalize_state["attempted"]` but before `DockerSandbox.finalize` runs (raise it from
    `cancel.hold`, first call in the finalize closure) leaves the volume.
  - interrupt in the stash removal (after one file of it is really gone) and in `host_read_tree` (each, seeded and fresh
    where it applies) -> volume kept, exact line.
  - guards for rules that no test held (each fails when its line is broken): a sandbox whose start() fails after the
    volume was made still removes it, through `main()`; `stash_worktree_content` refuses a stash folder that exists
    (FileExistsError, both sides unchanged); it leaves only a regular `.git` FILE behind (a `.git` folder and a `.git`
    symlink are moved); a
    second finalize() after success returns the same object and reads the git index once.
  - `test_exception_after_finished_export_does_not_keep_volume_or_hint` encoded the old order: rewrite it for the new one.

## F2: `runs export` and `resume` side

F2.1 `sandbox/docker_cli.py`: add `DOCKER_ABSENT_RE` and `volume_exists(name) -> bool` exactly as already
  written and tested for issue #238.
  Remove `runs._DOCKER_ABSENT_RE` (use the shared one) and any import that becomes unused.

F2.2 `rundir.py`: move `runs._iter_run_dirs` there as `iter_run_dirs` (same body, one-line docstring); `runs.py` uses it.

F2.3 `resume.py`:
  `later_run_in_worktree(runs_dir, run, slug) -> str | None`: the slug of the run whose work came into this run's worktree
    last, when that was after this run started; else `run.get("resumed_by")`; else None.
    Read every run.json under `runs_dir` (skip `slug`, skip unreadable or non-dict files) with the same `worktree` path.
    A run's time is `started`; when its `export_status` is "ok" it is the latest of `started`, `ended` and `exported_at`
    (missing ones count as ""). Compare as text (all are UTC ISO text) with this run's `started`; strictly later counts;
    the one with the latest time wins. An empty `worktree` never matches by the scan.
    Why the time the work came in and not only `started`: A fails to export, `resume A` = B fails to export,
    `runs export A` puts A's only full copy into the worktree, and B (seeded before that) does not contain it.
    Why the scan comes before `resumed_by`: it names a direct resume of this run only. B -> C (done) -> D (running): the
    run to wait for is D. `resumed_by` still counts when the record of that run is gone.
  `export_worktree_state(run, slug, later=None)`: the resumed-run branch applies only when `not later`; with a later run
    a non-empty worktree without a finished export of its own is "later-run", a state of its own, so that the rule is
    written once and `_export_locked` compares states only. A finished export stays "occupied". Docstring updated.
  A section comment in resume.py names what it now holds: the worktree rules and texts shared with `runs export` and the
  Docker sandbox.
  `_run_json_or_none(run_dir) -> dict | None`: the tolerant read (OSError, ValueError, not a dict -> None), one place, used
    here and in F2.4.
  `load_prior_run` sets `data["run_dir"] = str(run_dir)`; the line in `__main__` that did it is removed if it becomes
    redundant (check every caller first).

F2.4 `resume.preflight_run_worktree`, the stash refusal. One text, no plural forms (two stashes beside one worktree cannot
  come from commands run one after the other; the list still names every one):
    "pre-resume stash with earlier content of <W>: <list>. "
    + for each stash whose own run is on record without a finished export (slug = the folder name after
      `<W name>.pre-resume-`; its run.json is in the folder beside `prior["run_dir"]`; no readable record -> no sentence,
      `runs export` could not work there):
      "Run `dirtywork runs export <slug>` first: if its docker volume still exists, it may have the complete work. "
    + "Compare the stash with the worktree. If the worktree is empty or has only a part of that content (a move that was cut
      off), move what is in the stash back into it, never over a file that is already there, and remove the empty stash
      folder; otherwise move the stash to a place you keep, outside <W.parent>, before <gerund> again (do not delete it: it
      can be the only full copy of a run's work)"
  (outside: a stash renamed in the same folder still matches.) The docstring sentence "the default reproduces the
  original resume wording byte-for-byte" goes.
  The notice after a good `runs export` (runs.py, "the worktree's earlier content is kept at <S>; delete it once ...")
  becomes: "earlier content of the worktree is at <S>. Compare it with the export, then move it to a place you keep, outside
  <W.parent>: resume, snapshot and --branch-from refuse while it is there, and `runs clean` can delete it"

F2.5 `runs._export_locked`, order of checks:
  1. no volume recorded; 2. the later run and the state, both in the one `try` (OSError -> one line, return 2. The search
     can raise too, for a run folder that cannot be entered: "error: cannot check worktree <W>: <e>" for both);
  3. "missing" (as today);
  4. "occupied": today's "is not empty ... refuses to overwrite" line, before
     Docker is asked anything (as today);
  5. `docker_cli.volume_exists(V)`; an exception -> "error: cannot query docker: <e>", return 2;
  6. volume absent: today's "does not exist -- nothing to export (...)" line, and
     unless the state is "pristine": ". Keep what is in worktree <W>: it may be the only full copy of a run's work"
     if S exists, whatever the state: ". Keep <S> too: it holds earlier content of the worktree"
     (pristine: ". Keep <S>: it holds earlier content of the worktree")
  7. "stash-blocked": "error: worktree <W> is not empty and earlier content of it is also at <S>; this command will not
     merge or replace either. " + MOVE_OUT
  8. "later-run": "error: run '<later>' was started in worktree <W>, or exported into it,
     after '<B>' was started, so the files there may be the work of '<later>', and this command will not replace them. If
     '<later>' is still running, wait for it first. " + MOVE_OUT
     MOVE_OUT, one place in the code: "Docker volume <V> still exists and may hold the work of '<B>'. Move everything except
     the .git file out of the worktree to a place you keep (do not delete it), then run this command again"
  9. on to the export as today. Every refusal returns 2 and changes nothing.
  Moving the content aside: catch `OSError` from `stash_worktree_content`, print one line, return 2:
     "error: the worktree's earlier content could not be moved aside: <e>. Nothing was exported and docker volume <V> is
      kept" + (S exists: ". Part of that content is still in <S>")
  Three more messages of `runs export` can leave S behind and end with `earlier_content_note(W, slug)`:
    "interrupted: 'runs export' of '<slug>' did not finish. ..." (today's text + the note);
    "error: cannot update run metadata: <e>" -> + "; docker volume <V> is kept." + the note;
    "error: export failed: ... after raising a limit" (today's text) + "." + the note, only when S exists; without S the
    text stays byte for byte as today. Same for the interrupted text.
  The docstring of `cmd_export` says it refuses a non-empty worktree: add the exception (a resumed run whose export never
  finished, unless a later run came in).
  The comment on the "prior" state: the worktree holds earlier content, normally the export the resume started from.
  When the export is ok, `merge_export` also records `data["exported_at"]` = now as UTC ISO text, like `ended`.
  If `_export_locked` grows a second job, split the refusals into a helper that returns the error text or None.

F2.6 tests that can fail. `tests/test_export_lock_and_index.py::_env`: its fake answers `volume inspect --format` with
  this run's labels (`<slug>\t<repo label>`, as `_cmd_export_env` in tests/test_volume_outlives_export.py does) and the
  leftover container's `inspect` with rc 1 "No such object", so `volume rm` really is issued when the product removes the
  volume. Add a control test: a good export through `_env` issues exactly one `volume rm`. Let `_env` take what a test
  needs to make the volume absent or Docker unreachable (a parameter, not a second copy of `_env`).
  These three product mutants must each make a test fail: removing the volume (through `_clean_docker_resource`) in the
  "did not finish" interrupt branch, in the "is exported" interrupt branch, and after a failed export.
F2 tests:
  - later run, each with and without S: B->C; A->B, A->C; A->Y, A->B, Y->R; a first run B (not a resume) then C;
    B->C->D (names D, not C); C whose record is gone (named from `resumed_by`). Each: exit 2, W and S untouched, export_run
    not called, no `volume rm`, the message names the run that came last. After the content is moved out, the same command
    succeeds.
  - work that came in later though its run started earlier: (P1) A and B = resume of A both failed to export, W empty,
    `runs export A` ok, then `runs export B` is refused and names A; (P4) A ok, Y and B both resumes of A, Y exported
    after B started; (P5) A ok, B resumes A, C resumes B, both unexported: export B after moving out, then export C is
    refused and names B; (P6) an ok run whose `ended` is after B's `started`. P1 and P5 go through the real cmd_export for
    every step, so they also show that `exported_at` is written. A run that was started AND finished before B does not
    block B, nor does one started before B that never exported.
  - `later_run_in_worktree` alone: empty worktree -> None; equal times -> None; a non-text `started` does not raise.
  - a run folder that cannot be entered -> one line, exit 2, no traceback (skip as root / on Windows).
  - volume absent: W non-empty or pristine, with and without S: exact text, nothing touched. Docker unreachable: "cannot query docker", never "does not exist".
  - stash-blocked with the volume present: exact text.
  - preflight texts, exact: after a good `runs export` of a resume (resume and snapshot); an unfinished one, an unreadable
    run.json and an unknown run_dir; two stashes, one of each.
  - moving aside fails -> one line, exit 2, W as before, S gone, volume kept, no traceback.
  - run.json cannot be written after a good export -> exit 2 and the volume is kept.
  - a resumed run refused before the export (volume absent; image cannot be resolved) -> W untouched, no S.
  - `tests/test_export_worktree_state.py`: its "got past the checks" test used `volume inspect` as the sign; use
    `export_run` being called instead.
  - worktree missing -> exact text, exit 2, Docker not asked; `volume_exists` picks the last line that says something
    (`b"Cannot connect\n[]\n"`, `b"[]\nwarning: x\nCannot connect\n"`, `b""` -> "docker volume inspect <v> failed");
    `iter_run_dirs` gives name order and skips a folder without run.json.
  - `exported_at`: UTC whatever the time zone is (TZ=Etc/GMT+6 and time.tzset, skipped on Windows); not written when the
    export failed. A finished later run without `ended` and `exported_at` counts from its `started`; this run's own missing
    `started` counts as older, a non-text one does not raise.
  - the "is not empty" refusal, exact to its end; no stash -> no stash notice after a good export.
  - each of the three messages of F2.5 that end with the note: with S and without S.
  - following the preflight advice for an empty worktree (content moved back, folder removed) clears the refusal.
  Test helpers: MOVE_OUT and the finish-by-hand text exist once in tests, as functions of the slug.
  A new test that passes on the code before its commit gets the comment `# regression guard`.

## Accepted as it is (do not report again)
- Two commands on one run at the same moment (issue #241), a hard kill in the middle of the copy (issue #239).
- A Ctrl-C between the end of an export and the last steps leaves run.json without `export_status: ok`.
- `runs export` of a crashed run recording `completed`; the duplicate stash/export/restore sequence in docker.py and
  runs.py; the repo check before moving aside; a second Ctrl-C during the wipe: all go to the follow-up issue.
- `runs export` of a run into an EMPTY worktree while a later run is still working there, and two resumes of one run at
  the same moment: the same at main, part of issue #241, follow-up.
- A later run that never got its sandbox up is still named as "started in worktree": true, and moving out is the way on.
- `runs clean` without --force removes the stashes beside a worktree that it could remove or that is gone: as today, now
  said in the notice; changing it is for the follow-up issue.
- Python 3.14: `Path.exists()` is False for a run folder that cannot be entered, so `iter_run_dirs` skips it there; on
  older versions the command refuses. Content that is then moved aside is kept.
- A run exported with an older dirtywork has no `exported_at`; its content is moved aside, never deleted.
