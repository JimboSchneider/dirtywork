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


def _clean(capsys, slug="slug1", force=False):
    rc = runs.cmd_clean(_args(slug, force=force))
    return rc, capsys.readouterr().out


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


@pytest.mark.parametrize("extra, later", [
    ({}, None), ({"status": "running", "host_pid": "me"}, "b"), ({"export_status": "ok"}, "b")])
def test_a_run_that_never_started_brought_no_work_in(tmp_path, extra, later):
    wt = tmp_path / "wt"
    if extra.get("host_pid"):
        extra = dict(extra, host_pid=os.getpid())
    _sibling(tmp_path, "b", wt, events=(), started="2026-01-02", **extra)
    a = {"worktree": str(wt), "started": "2026-01-01", "resumed_by": "b"}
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
def test_clean_and_force_texts_name_the_later_run(tmp_path, repo, monkeypatch, capsys, status):
    wt, run_dir, _ = _run(tmp_path, repo, monkeypatch, events=("run_start",), resumed_from="old",
                          status=status, host_pid=999999, started="2026-01-01")
    _sibling(tmp_path, "later", wt, export_status="ok", started="2026-01-03")
    (wt / "c.txt").write_text("c")
    rc, out = _clean(capsys)
    assert rc == 1
    assert "the worktree as it is: it may hold the work of run later" in out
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
    ("", "(do not delete it) and run 'dirtywork runs export s'; or"),
    (" and then resume", "(do not delete it), run 'dirtywork runs export s' and then resume; or"),
])
def test_the_two_ways_on_read_as_a_sentence(then, sentence):
    assert sentence in occupied_ways_on("s", "v", then)
