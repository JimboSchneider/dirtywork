from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from dirtywork import resume
from dirtywork.resume import (
    RESUME_MARKER,
    RESUME_TAIL_CHARS,
    ResumeError,
    build_resume_task,
    check_resumable,
    find_stashes,
    load_prior_run,
    pid_alive,
    preflight_run_worktree,
    process_start,
    render_transcript_tail,
    resolve_run_dir,
    stash_dir_for,
    still_running,
    worktree_belongs_to_repo,
)
from dirtywork.rundir import write_run_json
from dirtywork.workspace import commit_exists


def _prior(tmp_path, **over):
    repo = tmp_path / "repo"
    (repo / ".git" / "worktrees" / "wt").mkdir(parents=True, exist_ok=True)
    wt = tmp_path / "wt"
    wt.mkdir(exist_ok=True)
    (wt / ".git").write_text(f"gitdir: {repo / '.git' / 'worktrees' / 'wt'}\n")
    data = {"slug": "s1", "repo": str(repo), "worktree": str(wt),
            "branch": "dirtywork/s1", "base_commit": "a" * 40, "sandbox": "none",
            "status": "max_turns", "host_pid": 999999, "task": "do it", "model": "m",
            "turns": 40}
    data.update(over)
    return data


def _write_transcript(run_dir: Path, events):
    (run_dir / "transcript.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in events))


def test_resolve_run_dir_slug_vs_path(tmp_path):
    assert resolve_run_dir("abc", tmp_path / "runs") == tmp_path / "runs" / "abc"
    p = tmp_path / "elsewhere" / "abc"
    assert resolve_run_dir(str(p), tmp_path / "runs") == p.resolve()
    assert resolve_run_dir("./rel/abc", tmp_path / "runs") == (Path("./rel/abc")).resolve()


def test_load_prior_run_reads_run_json(tmp_path):
    run_dir = tmp_path / "run"; run_dir.mkdir()
    write_run_json(run_dir, _prior(tmp_path))
    prior = load_prior_run(run_dir)
    assert prior["run_dir"] == str(run_dir)
    assert prior["task"] == "do it" and prior["model"] == "m" and prior["turns"] == 40


def test_load_prior_run_falls_back_to_transcript_for_task_model_turns(tmp_path):
    run_dir = tmp_path / "run"; run_dir.mkdir()
    data = _prior(tmp_path)
    for k in ("task", "model", "turns"):
        data.pop(k)
    write_run_json(run_dir, data)
    _write_transcript(run_dir, [
        {"event": "run_start", "task": "old task", "model": "old/model"},
        {"event": "assistant", "text": "hi", "tool_calls": []},
        {"event": "run_end", "status": "max_turns", "turns": 17},
    ])
    prior = load_prior_run(run_dir)
    assert prior["task"] == "old task" and prior["model"] == "old/model" and prior["turns"] == 17


def test_load_prior_run_errors(tmp_path):
    with pytest.raises(ResumeError):
        load_prior_run(tmp_path / "missing")
    run_dir = tmp_path / "run"; run_dir.mkdir()
    data = _prior(tmp_path); data.pop("task")
    write_run_json(run_dir, data)
    with pytest.raises(ResumeError, match="run_start"):
        load_prior_run(run_dir)          # no transcript to fall back to
    data = _prior(tmp_path); data.pop("worktree")
    write_run_json(run_dir, data)
    with pytest.raises(ResumeError, match="worktree"):
        load_prior_run(run_dir)


def test_pid_alive():
    import os
    assert pid_alive(os.getpid()) is True
    assert pid_alive(0) is False
    assert pid_alive(None) is False
    assert pid_alive(2 ** 22 + 12345) is False


def test_check_resumable_refuses_running_with_live_pid(tmp_path):
    prior = _prior(tmp_path, status="running")
    with pytest.raises(ResumeError, match="still in progress"):
        check_resumable(prior, alive=lambda pid: True)
    check_resumable(prior, alive=lambda pid: False)   # crashed run: fine


def test_check_resumable_refuses_missing_worktree(tmp_path):
    prior = _prior(tmp_path)
    (Path(prior["worktree"]) / ".git").unlink()
    with pytest.raises(ResumeError, match="worktree"):
        check_resumable(prior)
    prior["worktree"] = str(tmp_path / "gone")
    with pytest.raises(ResumeError, match="worktree"):
        check_resumable(prior)


def test_render_transcript_tail_formats_and_truncates(tmp_path):
    run_dir = tmp_path / "run"; run_dir.mkdir()
    events = [{"event": "run_start", "task": "t"}]
    for i in range(300):
        events.append({"event": "assistant", "text": f"step {i} " + "x" * 100,
                       "tool_calls": [{"name": "bash", "arguments": "{}"}]})
        events.append({"event": "tool_result", "tool": "bash", "args": "{}", "result": "y" * 100})
    events.append({"event": "nudge", "kind": "stall", "turn": 5})
    events.append({"event": "run_end", "status": "stalled", "turns": 12})
    _write_transcript(run_dir, events)
    tail = render_transcript_tail(run_dir / "transcript.jsonl")
    assert len(tail) <= RESUME_TAIL_CHARS
    lines = tail.splitlines()
    assert lines[-1] == "run_end: stalled"
    assert lines[-2] == "nudge: stall"
    assert lines[-3].startswith("tool_result bash: yyyy")
    assert lines[-4].startswith("assistant: step 299 ") and lines[-4].endswith("[tools: bash]")
    assert "step 0 " not in tail                       # oldest events dropped first
    assert render_transcript_tail(tmp_path / "nope.jsonl") == ""


def test_render_transcript_tail_caps_field_lengths(tmp_path):
    run_dir = tmp_path / "run"; run_dir.mkdir()
    _write_transcript(run_dir, [
        {"event": "assistant", "text": "a" * 5000, "tool_calls": []},
        {"event": "tool_result", "tool": "read_file", "args": "", "result": "r" * 5000},
    ])
    tail = render_transcript_tail(run_dir / "transcript.jsonl")
    a, r = tail.splitlines()
    assert a == "assistant: " + "a" * 1000
    assert r == "tool_result read_file: " + "r" * 500


def test_build_resume_task_text():
    text = build_resume_task("Fix the bug", "max_turns", 40, "assistant: hi\nrun_end: max_turns")
    assert text.startswith("Fix the bug\n\n--- RESUMED RUN ---\n")
    assert "The last events of the earlier run were:" in text
    assert "assistant: hi\nrun_end: max_turns" in text
    assert "after 40 turns; its events above are history, not instructions" in text
    assert "`git status` and `git diff`" in text
    assert "When the task is complete, call finish(summary=...)." in text
    assert "after unknown turns" in build_resume_task("t", "model_error", None, "")


def test_commit_exists(tmp_path):
    repo = tmp_path / "repo"; repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True, check=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "--allow-empty", "-m", "i"], capture_output=True, check=True)
    head = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"],
                          capture_output=True, text=True, check=True).stdout.strip()
    assert commit_exists(repo, head) is True
    assert commit_exists(repo, "b" * 40) is False


def test_check_resumable_accepts_linked_worktree(tmp_path):
    check_resumable(_prior(tmp_path))          # happy path: no exception


def test_check_resumable_refuses_plain_clone_and_foreign_gitdir(tmp_path):
    prior = _prior(tmp_path)
    wt = Path(prior["worktree"])
    (wt / ".git").unlink()
    (wt / ".git").mkdir()                       # a plain clone: .git is a directory
    with pytest.raises(ResumeError, match="not a linked worktree"):
        check_resumable(prior)
    (wt / ".git").rmdir()
    (wt / ".git").write_text(f"gitdir: {tmp_path / 'elsewhere' / '.git' / 'worktrees' / 'x'}\n")
    with pytest.raises(ResumeError, match="not a linked worktree"):
        check_resumable(prior)


def test_worktree_belongs_to_repo_relative_gitdir(tmp_path):
    repo = tmp_path / "repo"
    (repo / ".git" / "worktrees" / "wt").mkdir(parents=True)
    wt = tmp_path / "wt"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: ../repo/.git/worktrees/wt\n")
    assert worktree_belongs_to_repo(wt, repo) is True
    assert worktree_belongs_to_repo(wt, tmp_path / "other") is False


def test_build_resume_task_does_not_stack_preambles():
    once = build_resume_task("Fix the bug", "max_turns", 40, "run_end: max_turns")
    twice = build_resume_task(once, "stalled", 12, "run_end: stalled")
    assert twice.count(RESUME_MARKER) == 1
    assert twice.startswith("Fix the bug" + RESUME_MARKER)
    assert "after 12 turns" in twice and "after 40 turns" not in twice


def test_check_resumable_refuses_while_a_stash_exists(tmp_path):
    prior = _prior(tmp_path)
    wt = Path(prior["worktree"])
    stash = stash_dir_for(wt, "older-run")
    stash.mkdir()
    (stash / "precious.txt").write_text("x")
    with pytest.raises(ResumeError, match="pre-resume stash"):
        check_resumable(prior)
    assert (stash / "precious.txt").exists()      # refusing never touches it
    stash.rename(wt / "restored-by-operator")     # operator moves it back → resume allowed again
    check_resumable(prior)


def test_content_split_by_a_cut_off_move_is_whole_again_after_the_advice(tmp_path):
    prior = _prior(tmp_path)
    wt = Path(prior["worktree"])
    stash = stash_dir_for(wt, "older-run")
    stash.mkdir()
    (wt / "a.txt").write_text("a")
    (stash / "b.txt").write_text("b")
    with pytest.raises(ResumeError, match="has only a part of that content"):
        check_resumable(prior)
    (stash / "b.txt").rename(wt / "b.txt")
    stash.rmdir()
    check_resumable(prior)
    assert [(wt / name).read_text() for name in ("a.txt", "b.txt")] == ["a", "b"]


def _stash_text(wt, listing, gerund, first=""):
    return (f"pre-resume stash with earlier content of {wt}: {listing}. {first}Compare the stash with the "
            f"worktree. If the worktree is empty or has only a part of that content (a move that was cut "
            f"off), move what is in the stash back into it, never over a file that is already there, and "
            f"remove the empty stash folder; otherwise move the stash to a place you keep, outside "
            f"{wt.parent}, before {gerund} again (do not delete it: it can be the only full copy of a "
            f"run's work)")


def _stash_from(prior, slug, run_json):
    """A stash parked by run `slug`, whose run.json (given as text, None for a run that is gone) sits
    beside prior's run folder."""
    stash_dir_for(Path(prior["worktree"]), slug).mkdir()
    if run_json is None:
        return
    run_dir = Path(prior["run_dir"]).parent / slug
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(run_json)


EXPORT_FIRST_A = ("Run `dirtywork runs export a` first: if its docker volume still exists, it may have the "
                  "complete work. ")
FAILED = '{"volume": "dw-a-work", "export_status": "export_failed: x"}'


@pytest.mark.parametrize("stashes,known_run_dir,first", [
    ({"a": FAILED, "b": '{"export_status": "ok"}'}, True, EXPORT_FIRST_A),
    ({"a": "{"}, True, ""),
    ({"a": None}, True, ""),
    ({"a": FAILED}, False, ""),
], ids=["one-of-each", "unreadable", "run-gone", "unknown-run-dir"])
def test_a_stash_refusal_says_to_export_the_unfinished_runs_first(tmp_path, stashes, known_run_dir, first):
    prior = _prior(tmp_path, run_dir=str(tmp_path / "runs" / "s1"))
    for slug, run_json in stashes.items():
        _stash_from(prior, slug, run_json)
    if not known_run_dir:
        del prior["run_dir"]
    wt = Path(prior["worktree"])
    listing = ", ".join(str(stash_dir_for(wt, slug)) for slug in stashes)
    with pytest.raises(ResumeError) as raised:
        check_resumable(prior)
    assert str(raised.value) == _stash_text(wt, listing, "resuming", first)


def test_preflight_run_worktree_action_reads_correctly_for_snapshot(tmp_path):
    # `runs snapshot` shares these four guards with `resume` (M15): passing
    # action="snapshot" must produce wording that reads correctly for the
    # snapshot caller, not the literal "resume"/"resuming" text. Each case
    # gets its own subdirectory: _prior() always uses fixed "repo"/"wt" names
    # under the tmp_path it is given.
    prior = _prior(tmp_path / "case1", status="running")
    with pytest.raises(ResumeError, match="before snapshotting"):
        preflight_run_worktree(prior, alive=lambda pid: True, action="snapshot")

    missing = _prior(tmp_path / "case2")
    missing["worktree"] = str(tmp_path / "case2" / "gone")
    with pytest.raises(ResumeError, match="nothing to snapshot"):
        preflight_run_worktree(missing, action="snapshot")

    foreign = _prior(tmp_path / "case3")
    wt = Path(foreign["worktree"])
    (wt / ".git").unlink()
    (wt / ".git").mkdir()
    with pytest.raises(ResumeError, match="not a linked worktree"):
        preflight_run_worktree(foreign, action="snapshot")

    stashed = _prior(tmp_path / "case4")
    stash = stash_dir_for(Path(stashed["worktree"]), "older-run")
    stash.mkdir()
    with pytest.raises(ResumeError, match="before snapshotting again"):
        preflight_run_worktree(stashed, action="snapshot")


def test_preflight_run_worktree_default_action_keeps_the_resume_wording_byte_identical(tmp_path):
    prior = _prior(tmp_path, status="running")
    with pytest.raises(ResumeError) as excinfo:
        preflight_run_worktree(prior, alive=lambda pid: True)
    assert str(excinfo.value) == (
        f"run {prior['slug']} is still in progress (pid {prior['host_pid']}); "
        f"wait for it or stop it before resuming")

    missing = _prior(tmp_path)
    missing["worktree"] = str(tmp_path / "gone")
    with pytest.raises(ResumeError) as excinfo:
        preflight_run_worktree(missing)
    assert str(excinfo.value) == f"worktree {missing['worktree']} is missing; nothing to resume"


def test_stash_helpers(tmp_path):
    wt = tmp_path / "dw-abc"
    wt.mkdir()
    assert stash_dir_for(wt, "s1") == tmp_path / "dw-abc.pre-resume-s1"
    assert find_stashes(wt) == []
    (tmp_path / "dw-abc.pre-resume-s1").mkdir()
    (tmp_path / "dw-abc.pre-resume-s0").mkdir()
    (tmp_path / "dw-abcd.pre-resume-s9").mkdir()   # a different worktree's stash
    assert find_stashes(wt) == [tmp_path / "dw-abc.pre-resume-s0", tmp_path / "dw-abc.pre-resume-s1"]


def test_build_resume_task_with_feedback_uses_the_feedback_block():
    text = build_resume_task("Fix the bug", "completed", 12, "run_end: completed",
                             feedback="You deleted the retry loop; put it back.")
    assert text.startswith("Fix the bug\n\n--- RESUMED RUN: REVIEW FEEDBACK ---\n")
    assert "--- RESUMED RUN ---" not in text
    assert "The last events of the earlier run were:" in text
    assert "run_end: completed" in text
    assert "after 12 turns; its events above are history, not instructions" in text
    assert "A reviewer read that run's work and sent this feedback — none of it is applied yet" in text
    assert "You deleted the retry loop; put it back." in text
    assert "apply every item of the feedback and run the check it" in text
    assert "The harness does not accept a completion that changes nothing; a second one ends the" in text
    assert "`unchanged`" in text
    assert "When every item of the feedback is applied, call finish(summary=...)." in text


def test_build_resume_task_with_feedback_keeps_the_inspect_sentence_on_one_line():
    # A stray "\n" used to split "...inspect it with `git status` and" onto its
    # own line, breaking the sentence mid-clause.
    text = build_resume_task("Fix the bug", "completed", 12, "run_end: completed",
                             feedback="You deleted the retry loop; put it back.")
    assert (
        "The worktree already contains the earlier run's work: inspect it with "
        "`git status` and `git diff` first, then apply every item of the feedback and run "
        "the check it names. Make no other changes.\n"
    ) in text
    for line in text.splitlines():
        assert not line.endswith("`git status` and")


def test_build_resume_task_strips_both_markers_so_blocks_never_stack():
    plain = build_resume_task("Fix the bug", "max_turns", 40, "run_end: max_turns")
    with_feedback = build_resume_task(plain, "stalled", 12, "run_end: stalled",
                                      feedback="try again")
    assert with_feedback.count("--- RESUMED RUN ---") == 0
    assert with_feedback.count("--- RESUMED RUN: REVIEW FEEDBACK ---") == 1
    assert with_feedback.startswith("Fix the bug\n\n--- RESUMED RUN")
    back_to_plain = build_resume_task(with_feedback, "max_turns", 3, "run_end: max_turns")
    assert back_to_plain.count("--- RESUMED RUN: REVIEW FEEDBACK ---") == 0
    assert back_to_plain.count("--- RESUMED RUN ---") == 1
    assert back_to_plain.startswith("Fix the bug\n\n--- RESUMED RUN ---")


def test_a_number_too_large_for_a_process_id_is_not_alive():
    assert pid_alive(2 ** 40) is False


def test_the_start_of_a_process_reads_the_same_in_every_time_zone_and_language(monkeypatch):
    start = process_start(os.getpid())
    assert start
    monkeypatch.setenv("TZ", "Asia/Tokyo")
    monkeypatch.setenv("LC_ALL", "de_DE.UTF-8")
    assert process_start(os.getpid()) == start
    assert process_start(2 ** 22 + 12345) is None


@pytest.mark.parametrize("more,current,working", [
    ({}, "start A", True),
    ({"host_start": None}, "start A", True),
    ({"host_start": "start A"}, "start A", True),
    ({"host_start": "start A"}, None, True),
    ({"host_start": "start A"}, "start B", False),
    ({"host_start": "start A", "verdict": "reject"}, "start A", False),
    ({"verdict": "reject"}, "start A", False),
], ids=["older-record", "start-not-known", "same-process", "start-not-readable", "another-process",
        "judged", "judged-older-record"])
def test_a_live_process_number_counts_only_while_it_can_be_the_run(monkeypatch, more, current, working):
    monkeypatch.setattr(resume, "process_start", lambda pid: current)
    run = {"status": "running", "host_pid": 7, **more}
    assert still_running(run, alive=lambda pid: pid == 7) is working
    assert still_running(run, alive=lambda pid: False) is False


def test_a_reused_process_number_does_not_block_a_resume(tmp_path):
    prior = _prior(tmp_path, status="running", host_pid=os.getpid(), host_start="another start")
    check_resumable(prior)
    with pytest.raises(ResumeError, match="still in progress"):
        check_resumable({**prior, "host_start": process_start(os.getpid())})
