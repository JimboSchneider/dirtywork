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
