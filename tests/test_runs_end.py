"""`dirtywork runs end`: close a run that is recorded as running although its
process is gone. It deletes nothing and never asks Docker."""
from __future__ import annotations

import json
import os
import shutil

import pytest

from dirtywork import __main__ as cli, review, rundir, runs
from dirtywork.dashboard_data import RunStore

DEAD, ALIVE = 4242, 777
T1, T2 = "2026-12-01T10:00:00+00:00", "2026-12-01T10:05:00+00:00"
EVENTS = ({"event": "run_start", "ts": T1}, {"event": "assistant", "ts": T2})


@pytest.fixture
def store(tmp_path, monkeypatch):
    """add(slug, events=, **run_json_fields) -> (run_dir, data). Pid 777 is alive."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == ALIVE)

    def no_docker(*a, **k):
        raise AssertionError("docker was asked")

    monkeypatch.setattr(runs.docker_cli, "run", no_docker)

    def add(slug, events=EVENTS, **fields):
        run_dir = tmp_path / "runs" / slug
        run_dir.mkdir(parents=True)
        worktree = tmp_path / "wt" / slug
        worktree.mkdir(parents=True)
        (worktree / ".git").write_text("gitdir: x")
        data = {"slug": slug, "status": "running", "host_pid": DEAD, "started": T1, "repo": str(tmp_path),
                "worktree": str(worktree), "sandbox": "docker", "volume": f"dw-{slug}-work",
                "container": f"dw-{slug}", **fields}
        (run_dir / "run.json").write_text(json.dumps(data))
        (run_dir / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        return run_dir, data

    return add


def _record(run_dir):
    return json.loads((run_dir / "run.json").read_text())


def _end(*args):
    return cli.main(["runs", "end", *args])


def _tree(path):
    return sorted(str(p.relative_to(path)) for p in path.rglob("*"))


def test_end_closes_a_dead_run_and_deletes_nothing(tmp_path, store, capsys):
    run_dir, data = store("a")
    before = [p for p in _tree(tmp_path) if not p.endswith(".lock")]
    assert _end("a") == 0
    assert _record(run_dir) == {**data, "status": "interrupted", "ended": T2}
    assert set(before) <= set(_tree(tmp_path))
    assert capsys.readouterr().out.startswith("ended 'a' as interrupted\n")


@pytest.mark.parametrize("content", ["empty", "full", "missing"])
def test_the_volume_line_names_the_next_command(tmp_path, store, capsys, content):
    _, data = store("a")
    worktree = tmp_path / "wt" / "a"
    if content == "full":
        (worktree / "work.txt").write_text("work")
    if content == "missing":
        shutil.rmtree(worktree)
    assert _end("a") == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    note = lines[1]
    assert note.startswith("note: 'a': if docker volume dw-a-work still exists: ")
    assert "may hold the only copy" in note and "runs export a" in note
    if content == "full":
        assert "move everything except the .git file" in note and "remove the volume" in note
    if content == "missing":
        assert "docker run --rm" in note


@pytest.mark.parametrize("fields,events", [
    ({"export_status": "ok"}, EVENTS),
    ({}, ({"event": "run_end", "ts": T2, "status": "completed", "export_status": "ok"},)),
    ({"sandbox": "none", "volume": None, "container": None}, EVENTS),
], ids=["record", "transcript", "host"])
def test_no_volume_line_after_a_finished_export(store, capsys, fields, events):
    store("a", events=events, **fields)
    assert _end("a") == 0
    assert len(capsys.readouterr().out.splitlines()) == 1


@pytest.mark.parametrize("case,said", [
    ("alive", f"process {ALIVE} is alive"), ("no-pid", "no usable process id is recorded"),
    ("ended", "it is not recorded as running (status: completed)"), ("unknown", "nope"),
    ("broken", "cannot read run.json")])
def test_end_refuses(store, capsys, case, said):
    fields = {"alive": {"host_pid": ALIVE}, "no-pid": {"host_pid": None}, "ended": {"status": "completed"}}
    run_dir, _ = store("a", **fields.get(case, {}))
    if case == "broken":
        (run_dir / "run.json").write_text("{")
    before = (run_dir / "run.json").read_bytes()
    assert _end("nope" if case == "unknown" else "a") == 2
    out = capsys.readouterr()
    assert out.out == "" and out.err.count("\n") == 1
    assert out.err.startswith("error: ") and said in out.err
    assert (run_dir / "run.json").read_bytes() == before


def test_a_verdict_stays_and_the_acceptance_rate_does_not_move(tmp_path, store):
    run_dir, _ = store("a", verdict="reject", note="n", review_seconds=5)

    def outcome():
        summary = RunStore(tmp_path / "runs").snapshot()["summary"]
        return {k: summary[k] for k in ("reviewed", "accepted", "rejected", "acceptance_rate")}

    before = outcome()
    assert before["rejected"] == 1
    assert _end("a") == 0
    assert outcome() == before
    assert (_record(run_dir)["verdict"], _record(run_dir)["note"], _record(run_dir)["review_seconds"]) == (
        "reject", "n", 5)


def test_end_of_a_resumed_and_of_a_resuming_run(store):
    first, a = store("a", resumed_by="b")
    second, b = store("b", resumed_from="a")
    assert _end("a") == 0
    assert _record(first) == {**a, "status": "interrupted", "ended": T2}
    assert _record(second) == b
    assert _end("b") == 0
    assert _record(second)["resumed_from"] == "a"


def test_end_all_closes_every_dead_run(store, capsys):
    a, _ = store("a")
    b, live = store("b", host_pid=ALIVE)
    c, done = store("c", status="completed")
    d, _ = store("d")
    assert _end("--all") == 0
    out = capsys.readouterr()
    assert [_record(a)["status"], _record(d)["status"]] == ["interrupted"] * 2
    assert (_record(b), _record(c)) == (live, done)
    assert out.out.count("ended '") == 2 and f"skip: 'b': process {ALIVE} is alive" in out.out
    assert "'c'" not in out.out + out.err


@pytest.mark.parametrize("text", ["{", "[" * 200_000], ids=["cut-off", "nested"])
def test_end_all_goes_on_after_a_broken_record(store, capsys, text):
    broken, _ = store("a")
    (broken / "run.json").write_text(text)
    other, _ = store("b")
    assert _end("--all") == 2
    assert _record(other)["status"] == "interrupted"
    assert capsys.readouterr().err.count("error: cannot end 'a': cannot read run.json") == 1


@pytest.mark.parametrize("runs_there", [False, True])
def test_end_all_with_nothing_to_do(store, capsys, runs_there):
    if runs_there:
        store("a", status="completed")
    assert _end("--all") == 0
    assert capsys.readouterr().out == "no run to end\n"


def test_end_needs_a_slug_or_all_not_both(store, capsys):
    assert _end() == 2
    assert "'runs end' needs a slug or --all" in capsys.readouterr().err
    assert _end("a", "--all") == 2
    assert "'runs end' takes a slug or --all, not both" in capsys.readouterr().err
    assert cli.main(["runs", "clean"]) == 2
    assert capsys.readouterr().err == "error: 'runs clean' needs a slug or --all\n"


def test_the_help_explains_slug_and_all(capsys):
    with pytest.raises(SystemExit):
        _end("--help")
    text = " ".join(capsys.readouterr().out.split())
    assert "slug the run to close" in text and "skips a run whose process is alive" in text


@pytest.mark.parametrize("pid", [None, "4242", 4242.0, True, 0, -5, 2 ** 40])
def test_end_and_clean_judge_a_process_id_alike(store, capsys, pid):
    run_dir, data = store("a", host_pid=pid)
    assert _end("a") == 2
    assert cli.main(["runs", "clean", "a", "--force"]) == 1
    out = capsys.readouterr()
    assert "no usable process id is recorded" in out.err and "no usable process id is recorded" in out.out
    assert _record(run_dir) == data


@pytest.mark.parametrize("target,code", [("a", 2), ("--all", 0)])
def test_a_run_that_writes_its_own_end_meanwhile_keeps_it(store, monkeypatch, capsys, target, code):
    run_dir, _ = store("a")

    def finishing(pid):
        rundir.update_run_json(run_dir, lambda c: {**c, "status": "completed", "ended": "its own"})
        return False

    monkeypatch.setattr(review, "pid_alive", finishing)
    assert _end(target) == code
    assert (_record(run_dir)["status"], _record(run_dir)["ended"]) == ("completed", "its own")
    out = capsys.readouterr()
    assert "ended '" not in out.out and ("not recorded as running" in out.err) == (code == 2)


def test_a_run_that_is_just_starting_is_left_alone(tmp_path, store, monkeypatch, capsys):
    empty = tmp_path / "runs" / "starting"
    empty.mkdir(parents=True)
    assert _end("--all") == 0
    assert capsys.readouterr().out == "no run to end\n"
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == os.getpid())
    run_dir, _ = store("a", host_pid=os.getpid())
    before = (run_dir / "run.json").read_bytes()
    assert _end("a") == 2
    assert (run_dir / "run.json").read_bytes() == before


@pytest.mark.parametrize("fields", [{}, {"resumed_from": "b"}], ids=["first-run", "resume"])
def test_the_note_during_an_export_says_only_to_wait(tmp_path, store, capsys, fields):
    run_dir, _ = store("a", **fields)
    (tmp_path / "wt" / "a" / "part1.txt").write_text("half of the export")
    with rundir.export_lock(run_dir):
        assert _end("a") == 0
    assert capsys.readouterr().out.splitlines() == [
        "ended 'a' as interrupted",
        f"note: 'a': {rundir.export_busy_text('a')} before you do anything with the volume or the worktree"]


@pytest.mark.parametrize("end_first", [True, False])
@pytest.mark.parametrize("export", ["ok", "export_failed: x"])
@pytest.mark.parametrize("recorded", [{"status": "completed"}, {}, None], ids=["completed", "no-status", "no-end"])
def test_end_and_export_agree_in_either_order(store, end_first, export, recorded):
    events = EVENTS if recorded is None else ({"event": "run_end", "ts": T2, **recorded},)
    run_dir, _ = store("a", events=events)

    def export_writes(current):     # what `runs export` writes when it finishes
        return {**current, "status": runs._export_status_update(current, run_dir, export),
                "export_status": export}

    with rundir.export_lock(run_dir):       # `runs end` must not wait for it
        if end_first:
            assert _end("a") == 0
            rundir.update_run_json(run_dir, export_writes)
        else:
            rundir.update_run_json(run_dir, export_writes)
            assert _end("a") == 2       # the export closed the run already
    expected = {"ok": "completed", "export_failed: x": "export_failed"}[export] if recorded else "interrupted"
    assert _record(run_dir)["status"] == expected


def test_the_lock_is_asked_before_the_record_is_written(store, monkeypatch, capsys):
    run_dir, _ = store("a")

    def an_export_that_just_finishes(d):
        rundir.update_run_json(d, lambda c: {**c, "status": "completed", "export_status": "ok"})
        return True

    monkeypatch.setattr(rundir, "export_lock_held", an_export_that_just_finishes)
    assert _end("a") == 2
    assert capsys.readouterr().out == ""
    assert _record(run_dir)["status"] == "completed"


def test_end_all_leaves_no_lock_file_for_a_run_that_is_not_running(store):
    done, _ = store("a", status="completed")
    assert _end("--all") == 0
    assert not (done / ".export.lock").exists()


@pytest.mark.parametrize("fields", [{}, {"resumed_from": "s0"}], ids=["first-run", "resume"])
@pytest.mark.parametrize("there", [True, False], ids=["worktree", "gone"])
def test_the_note_of_a_run_that_never_started_does_not_name_runs_export(tmp_path, store, capsys, fields, there):
    store("a", events=(), **fields)
    if not there:
        shutil.rmtree(tmp_path / "wt" / "a")
    assert _end("a") == 0
    note = capsys.readouterr().out.splitlines()[1]
    assert note.startswith("note: 'a': if docker volume dw-a-work still exists: the worker of this run never started")
    assert "runs export" not in note
    assert "--force" not in note.replace("'dirtywork runs clean a --force'", "")     # runs end has no --force


def test_the_note_of_a_run_that_never_started_and_names_no_worktree(store, capsys):
    store("a", events=(), worktree="")
    assert _end("a") == 0
    assert capsys.readouterr().out == (
        "ended 'a' as interrupted\nnote: 'a': if docker volume dw-a-work still exists: the worker of this run "
        "never started, so this volume can hold only a copy of the repository\n")


@pytest.mark.parametrize("target", ["a", "--all"])
def test_runs_that_cannot_be_listed_give_one_error_line(store, monkeypatch, capsys, target):
    def denied(*_args):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(runs, "_chosen_slugs", denied)
    assert _end(target) == 2
    out = capsys.readouterr()
    assert out.out == "" and out.err.startswith("error: cannot list the runs: ") and out.err.count("\n") == 1


def test_end_all_goes_on_after_a_field_with_a_wrong_type(store, capsys):
    store("a", worktree=7)
    other, _ = store("b")
    assert _end("--all") == 2
    assert _record(other)["status"] == "interrupted"
    out = capsys.readouterr()
    assert "ended 'a' as interrupted" in out.out
    assert out.err.count("\n") == 1
    assert out.err.startswith("error: 'a' is ended, but what to do with docker volume dw-a-work cannot be worked out")
