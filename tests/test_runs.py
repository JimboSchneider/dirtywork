from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from dirtywork import review, rundir, runs
from dirtywork.__main__ import _build_parser
from dirtywork.budget import DEFAULT_MAX_WORKTREE_FILES, DEFAULT_MAX_WORKTREE_MB
from dirtywork.changes import UNCHANGED_PLAIN, UNCHANGED_REQUIRED
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import RunArtifacts, docker_args

from .fake_docker import FakeCaptured, no_docker


def _git(repo, *args):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)


@pytest.fixture()
def repo(tmp_path):
    r = tmp_path / "repo"
    r.mkdir()
    _git(r, "init")
    _git(r, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "--allow-empty", "-m", "i")
    return r


def _write_run(runs_dir: Path, slug: str, data: dict) -> Path:
    run_dir = runs_dir / slug
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps(data))
    return run_dir


def test_cmd_list_prints_table_with_status_and_started(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "fix-bug-0101", {
        "status": "stalled", "started": "2026-08-16T00:00:00+00:00",
        "branch": "dirtywork/fix-bug-0101", "repo": str(repo),
        "worktree": str(repo / ".worktrees" / "dw-fix-bug-0101"),
        "container": None, "volume": None,
    })
    rc = runs.cmd_list(argparse.Namespace(json=False))
    assert rc == 0
    out = capsys.readouterr().out
    assert "SLUG" in out and "STATUS" in out and "RESUMED" in out
    assert "fix-bug-0101" in out
    assert "stalled" in out           # SP2.5 status must render like any other


def test_cmd_list_json_output(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "slug1", {
        "status": "running", "started": "t", "branch": "b", "repo": str(repo),
        "worktree": str(repo), "container": None, "volume": None,
    })
    rc = runs.cmd_list(argparse.Namespace(json=True))
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["slug"] == "slug1"
    assert payload[0]["status"] == "running"


def test_cmd_list_marks_resumed_runs(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "aaa-first", {
        "status": "max_turns", "started": "t", "branch": "dirtywork/aaa-first",
        "repo": str(repo), "worktree": str(repo), "container": None, "volume": None,
        "resumed_from": None, "resumed_by": "bbb-second",
    })
    _write_run(tmp_path / "runs", "bbb-second", {
        "status": "completed", "started": "t", "branch": "dirtywork/aaa-first",
        "repo": str(repo), "worktree": str(repo), "container": None, "volume": None,
        "resumed_from": "aaa-first", "resumed_by": None,
    })
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    table = capsys.readouterr().out
    assert "by bbb-second" in table
    assert "from aaa-first" in table

    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    payload = {row["slug"]: row for row in json.loads(capsys.readouterr().out)}
    assert payload["aaa-first"]["resumed_by"] == "bbb-second"
    assert payload["bbb-second"]["resumed_from"] == "aaa-first"
    assert payload["bbb-second"]["resumed"] == "from aaa-first"


def test_cmd_list_no_runs(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    rc = runs.cmd_list(argparse.Namespace(json=False))
    assert rc == 0
    assert "no runs found" in capsys.readouterr().out


def _list(capsys, repo, *flags):
    """(stdout, stderr) of `runs list --repo`."""
    assert runs.cmd_list(_build_parser().parse_args(["runs", "list", "--repo", str(repo), *flags])) == 0
    return capsys.readouterr()


def _listed(capsys, repo) -> list:
    return [(row["slug"], row["repo"]) for row in json.loads(_list(capsys, repo, "--json").out)]


def test_cmd_list_repo_shows_only_the_runs_of_that_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    here, link, gone = (tmp_path / name for name in ("here", "link", "gone"))
    here.mkdir()
    link.symlink_to(here)       # as after a move that left a link behind
    for slug, recorded in (("aaa-here", str(here)), ("bbb-gone", str(gone)), ("ccc-number", 0),
                           ("ddd-none", None), ("fff-nul", "a\0b"), ("ggg-moved", str(link))):
        _write_run(tmp_path / "runs", slug, {"status": "completed", "repo": recorded})
    broken = _write_run(tmp_path / "runs", "eee-broken", {})
    (broken / "run.json").write_text("{")

    for path in (here, link, "here", f"{here}/../here/"):
        assert _listed(capsys, path) == [("aaa-here", str(here)), ("ggg-moved", str(link))]
    # A repository that was deleted still has its runs.
    for path in (gone, "gone/", "~/gone"):
        assert _listed(capsys, path) == [("bbb-gone", str(gone))]
    table = _list(capsys, here)
    assert "aaa-here" in table.out and "bbb-gone" not in table.out and table.err == ""


def test_cmd_list_says_when_a_path_has_no_runs(tmp_path, monkeypatch, capsys):
    """A wrong path must not look like a repository without runs, in the JSON neither."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    said = f"no runs found for {tmp_path}/a\\x1b[2Jb\n"
    assert _list(capsys, tmp_path / "a\x1b[2Jb") == (said, "")
    assert _list(capsys, tmp_path / "a\x1b[2Jb", "--json") == ("[]\n", said)


def test_cmd_list_without_repo_shows_every_run_with_its_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "aaa", {"status": "completed", "repo": "/one"})
    broken = _write_run(tmp_path / "runs", "bbb", {})
    (broken / "run.json").write_text("{")
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    assert [(r["slug"], r["repo"]) for r in json.loads(capsys.readouterr().out)] == [
        ("aaa", "/one"), ("bbb", None)]


def test_cmd_list_worktree_present_detection(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    wt = repo / ".worktrees" / "dw-present"
    _git(repo, "worktree", "add", "-b", "dirtywork/present", str(wt), "HEAD")
    _write_run(tmp_path / "runs", "present", {
        "status": "completed", "started": "t", "branch": "dirtywork/present", "repo": str(repo),
        "worktree": str(wt), "container": None, "volume": None,
    })
    rc = runs.cmd_list(argparse.Namespace(json=True))
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["worktree"] == "yes"


def test_cmd_list_docker_state_columns(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")

    def fake_run(argv, timeout=None):
        if argv[:2] == ["ps", "-a"]:
            return FakeCaptured(0, b"dw-slug1\texited\n")
        if argv[:2] == ["volume", "ls"]:
            return FakeCaptured(0, b"dw-slug1-work\n")
        return FakeCaptured(1)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "started": "t", "branch": "b", "repo": str(repo),
        "worktree": str(repo), "container": "dw-slug1", "volume": "dw-slug1-work",
    })
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["container"] == "exited"
    assert payload[0]["volume"] == "present"


def test_cmd_list_docker_query_failure_is_non_fatal(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")

    def fake_run(*a, **k):
        raise RuntimeError("docker not installed")

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "started": "t", "branch": "b", "repo": str(repo),
        "worktree": str(repo), "container": "dw-slug1", "volume": "dw-slug1-work",
    })
    rc = runs.cmd_list(argparse.Namespace(json=True))
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["container"] == "-"     # best effort, never fatal
    assert payload[0]["volume"] == "absent"


def test_cmd_list_unreadable_run_json_is_a_row_not_a_crash(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    run_dir = (tmp_path / "runs" / "broken")
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text("{not json")
    rc = runs.cmd_list(argparse.Namespace(json=True))
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload[0]["slug"] == "broken"
    assert payload[0]["status"] == "?"
    assert "error" in payload[0]


def test_cmd_show_prints_summary_run_json_and_timeline(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "stalled", "slug": "slug1", "task": "fix the bug",
        "model": "qwen/qwen3-coder-next", "provider": "openai", "turns": 12,
        "resumed_from": "older-run", "resumed_by": None, "sandbox": "docker",
        "reasoning_effort": "none",
    })
    (run_dir / "transcript.jsonl").write_text(
        json.dumps({"ts": "t1", "event": "run_start", "model": "qwen/qwen3-coder-next"}) + "\n"
        + json.dumps({"ts": "t2", "event": "tool_result", "tool": "bash",
                      "args": "{\"command\": \"ls\"}", "result": "exit code: 0"}) + "\n"
        + json.dumps({"ts": "t3", "event": "nudge", "kind": "stall", "turn": 6}) + "\n"
        + json.dumps({"ts": "t4", "event": "run_end", "status": "stalled", "turns": 12}) + "\n"
    )
    rc = runs.cmd_show(argparse.Namespace(slug="slug1", diff=False))
    assert rc == 0
    out = capsys.readouterr().out
    assert "task: fix the bug" in out
    assert "model: qwen/qwen3-coder-next" in out
    assert "provider: openai" in out
    assert "\nreasoning_effort: none\n" in out
    assert "turns: 12" in out
    assert "resumed_from: older-run" in out
    assert "resumed_by: -" in out
    assert '"status": "stalled"' in out          # the full run.json is still printed
    assert "timeline:" in out
    assert "kind=stall" in out                   # nudge events are visible in the timeline
    assert "bash" in out


def test_cmd_show_unknown_slug_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    rc = runs.cmd_show(argparse.Namespace(slug="nope", diff=False))
    assert rc == 2
    assert "no such run" in capsys.readouterr().err


def test_cmd_show_diff_prints_patch(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    (run_dir / "diff.patch").write_text("--- a/x\n+++ b/x\n")
    rc = runs.cmd_show(argparse.Namespace(slug="slug1", diff=True))
    assert rc == 0
    out = capsys.readouterr().out
    assert "diff:" in out
    assert "--- a/x" in out


def test_cmd_show_diff_missing_patch_notes_it(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    rc = runs.cmd_show(argparse.Namespace(slug="slug1", diff=True))
    assert rc == 0
    assert "no diff.patch" in capsys.readouterr().out


def _docker_run_json(runs_dir: Path, slug: str, repo: Path, worktree: Path, **over):
    data = {
        "status": "export_failed", "sandbox": "docker", "slug": slug,
        "repo": str(repo), "worktree": str(worktree), "base_commit": "abc123",
        "volume": f"dw-{slug}-work", "container": f"dw-{slug}",
        "image": "ghcr.io/jimboschneider/dirtywork-worker:0.5", "host_pid": 999999,
    }
    data.update(over)
    return _write_run(runs_dir, slug, data)


def _empty_worktree(repo: Path, slug: str) -> Path:
    """A worktree in the state export_run requires: the .git file and nothing else."""
    wt = repo / ".worktrees" / f"dw-{slug}"
    wt.mkdir(parents=True)
    (wt / ".git").write_text("gitdir: /nowhere\n")
    return wt


def _export_ok(monkeypatch, artifacts):
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: FakeCaptured(0))
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir",
                        lambda repo: Path(repo) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image",
                        lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run", lambda cfg, **kw: artifacts)


def _export_args(slug, **over):
    args = dict(slug=slug, max_patch_mb=10, keep_volume=False,
               max_worktree_mb=DEFAULT_MAX_WORKTREE_MB,
               max_worktree_files=DEFAULT_MAX_WORKTREE_FILES)
    args.update(over)
    return argparse.Namespace(**args)


def test_cmd_export_not_docker_sandbox_rejected(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "hostrun", {"status": "completed", "sandbox": "none"})
    rc = runs.cmd_export(_export_args("hostrun"))
    assert rc == 2
    assert "not a docker-sandbox run" in capsys.readouterr().err


def test_cmd_export_live_run_rejected(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt,
                     status="running", host_pid=os.getpid())
    rc = runs.cmd_export(_export_args("slug1"))
    assert rc == 2
    assert "still running" in capsys.readouterr().err


def test_cmd_export_non_empty_worktree_rejected(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    (wt / "already-exported.txt").write_text("x")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: FakeCaptured(0))  # the volume is asked about
    rc = runs.cmd_export(_export_args("slug1"))
    assert rc == 2
    assert "not empty" in capsys.readouterr().err


def test_cmd_export_missing_volume_exits_2(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda *a, **k: FakeCaptured(1, b"Error: No such volume: dw-slug1-work"))
    rc = runs.cmd_export(_export_args("slug1"))
    assert rc == 2
    assert "does not exist" in capsys.readouterr().err


def test_cmd_export_success_updates_run_json(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    _export_ok(monkeypatch, RunArtifacts(diff_stat=" 1 file changed",
                                         patch_path=str(run_dir / "diff.patch"),
                                         worktree_bytes=100, worktree_files=1,
                                         export_status="ok"))
    rc = runs.cmd_export(_export_args("slug1"))
    assert rc == 0
    assert "exported 'slug1'" in capsys.readouterr().out
    data = json.loads((run_dir / "run.json").read_text())
    assert data["export_status"] == "ok"
    assert data["diff_stat"] == " 1 file changed"
    assert data["status"] == "completed"       # export_failed -> completed


def test_cmd_export_success_keeps_a_non_export_status(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt, status="budget_exceeded")
    _export_ok(monkeypatch, RunArtifacts(export_status="ok"))
    rc = runs.cmd_export(_export_args("slug1"))
    assert rc == 0
    data = json.loads((run_dir / "run.json").read_text())
    assert data["export_status"] == "ok"
    assert data["status"] == "budget_exceeded"   # why the run ended is not rewritten


def test_cmd_export_failure_reports_and_returns_1(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    run_dir = _docker_run_json(tmp_path / "runs", "slug1", repo, wt, status="completed")
    _export_ok(monkeypatch, RunArtifacts(export_status="export_failed: archive too large"))
    rc = runs.cmd_export(_export_args("slug1"))
    assert rc == 1
    assert "export failed" in capsys.readouterr().err
    data = json.loads((run_dir / "run.json").read_text())
    assert data["status"] == "export_failed"


def test_cmd_export_passes_worktree_limits_into_cfg(tmp_path, repo, monkeypatch, capsys):
    # E1: --max-worktree-mb/--max-worktree-files must reach the DockerConfig
    # export_run builds, not just the defaults baked into DockerConfig itself.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: FakeCaptured(0))
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir",
                        lambda repo: Path(repo) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image",
                        lambda image, **kw: f"sha256:{'a' * 64}")
    seen_cfg = []

    def fake_export_run(cfg, **kw):
        seen_cfg.append(cfg)
        return RunArtifacts(export_status="ok")

    monkeypatch.setattr(runs.export, "export_run", fake_export_run)
    rc = runs.cmd_export(_export_args("slug1", max_worktree_mb=777, max_worktree_files=123))
    assert rc == 0
    assert seen_cfg[0].max_worktree_mb == 777
    assert seen_cfg[0].max_worktree_files == 123


def _fake_docker_run(container_label=None, volume_label=None, rm_ok=True):
    """container_label/volume_label are the `<run>\t<repo>` label pair the fake
    `docker inspect --format` prints; None means 'no such object'."""
    def _run(argv, timeout=None):
        if argv[:1] == ["inspect"]:
            return FakeCaptured(1) if container_label is None else FakeCaptured(
                0, container_label.encode())
        if argv[:2] == ["volume", "inspect"]:
            return FakeCaptured(1) if volume_label is None else FakeCaptured(
                0, volume_label.encode())
        if argv[:1] == ["rm"] or argv[:2] == ["volume", "rm"]:
            return FakeCaptured(0 if rm_ok else 1)
        return FakeCaptured(1)
    return _run


def _clean_args(slug=None, all=False, keep_transcript=False, force=False):
    return argparse.Namespace(slug=slug, all=all, keep_transcript=keep_transcript, force=force)


def test_clean_skips_unlabeled_container(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": None, "branch": None,
    })
    monkeypatch.setattr(runs.docker_cli, "run",
                        _fake_docker_run(container_label="other-slug\twrong-repo-label"))
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    out = capsys.readouterr().out
    assert "labels do not match" in out
    assert rc == 1


def test_clean_skips_not_owned_by_current_user(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": None, "volume": None,
    })
    real_uid = os.getuid()
    # capture the real uid FIRST: the lambda must not call the patched getuid
    monkeypatch.setattr(runs.os, "getuid", lambda: real_uid + 1)
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    assert "not owned by the current user" in capsys.readouterr().out
    assert rc == 1


def test_clean_skips_running_with_alive_pid(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "running", "host_pid": os.getpid(), "repo": str(repo),
        "worktree": None, "container": None, "volume": None,
    })
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    assert "host process" in capsys.readouterr().out
    assert rc == 1


def test_clean_refuses_dead_pid_without_force(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "running", "host_pid": 999999, "repo": str(repo),
        "worktree": None, "container": None, "volume": None,
    })
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    assert "dead host process" in capsys.readouterr().out
    assert rc == 1


def test_clean_removes_dead_pid_with_force(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "running", "host_pid": 999999, "repo": str(repo),
        "worktree": None, "container": None, "volume": None, "branch": None,
    })
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    assert "removed-rundir" in capsys.readouterr().out
    assert not run_dir.exists()
    assert rc == 0


def test_clean_completed_docker_run_with_resources_already_gone_removes_run_dir(tmp_path, repo, monkeypatch, capsys):
    # The normal end state of a completed docker run: sandbox.stop() already
    # removed the container and volume. That is not a refusal -- the run dir
    # goes, and the exit code is 0 without --force.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": "dw-slug1-work", "branch": None,
    })
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda argv, timeout=None: FakeCaptured(1, b"Error: No such object"))
    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert "absent-container" in out and "absent-volume" in out
    assert "kept-run-dir" not in out
    assert not (tmp_path / "runs" / "slug1").exists()
    assert rc == 0


def test_clean_removes_matching_container_and_volume(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    label = docker_args.repo_label(repo)
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": "dw-slug1-work", "branch": None,
        "export_status": "ok",
    })
    monkeypatch.setattr(runs.docker_cli, "run", _fake_docker_run(
        container_label=f"slug1\t{label}", volume_label=f"slug1\t{label}"))
    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert "removed-container: dw-slug1" in out
    assert "removed-volume: dw-slug1-work" in out
    assert rc == 0


def test_clean_refuses_dirty_worktree_without_force(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    (wt / "dirty.txt").write_text("uncommitted")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
    })
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    out = capsys.readouterr().out
    assert "uncommitted changes" in out
    assert wt.exists()
    # B4: a skip anywhere in the run's log means the run dir is kept too --
    # this test now also covers that (was: only checked the worktree survived).
    assert "kept-run-dir" in out
    assert run_dir.exists()
    assert (run_dir / "run.json").exists()
    assert rc == 1


def test_clean_refuses_branch_with_commits_beyond_base_without_force(tmp_path, repo, monkeypatch, capsys):
    # B1: even a CLEAN worktree must not be force-deleted if its branch carries
    # commits beyond the run's base_commit -- an --allow-commit run's real work
    # would otherwise be silently lost (the dirty-worktree check alone misses this
    # since a committed change leaves the worktree clean).
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    base = _git(repo, "rev-parse", "HEAD").stdout.strip()
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    (wt / "new.txt").write_text("work")
    _git(wt, "add", "new.txt")
    _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "work")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
        "base_commit": base,
    })
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    out = capsys.readouterr().out
    assert "commit(s) beyond base" in out
    assert wt.exists()
    assert "kept-run-dir" in out
    assert rc == 1


def test_clean_force_removes_branch_with_commits_beyond_base(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    base = _git(repo, "rev-parse", "HEAD").stdout.strip()
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    (wt / "new.txt").write_text("work")
    _git(wt, "add", "new.txt")
    _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "work")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
        "base_commit": base,
    })
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "removed-worktree" in out
    assert "removed-branch" in out
    assert not wt.exists()
    assert rc == 0


def test_clean_skips_branch_delete_when_worktree_checked_out_a_different_branch(
        tmp_path, repo, monkeypatch, capsys):
    # B2: run.json is data, not authority -- `git branch -D` must only ever
    # target the branch the worktree actually had checked out, read BEFORE
    # removal via `git worktree list --porcelain`.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    base = _git(repo, "rev-parse", "HEAD").stdout.strip()
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/actual", str(wt), "HEAD")
    _git(wt, "checkout", "-b", "dirtywork/other")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/actual",
        "base_commit": base,
    })
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    out = capsys.readouterr().out
    assert "removed-worktree" in out
    assert "skip-branch" in out
    assert "not the branch checked out" in out
    assert not wt.exists()
    assert "dirtywork/actual" in _git(repo, "branch", "--list", "dirtywork/actual").stdout
    assert rc == 1                     # skip-branch is a "skip" -> exit 1, run dir kept
    assert "kept-run-dir" in out


def test_clean_force_removes_dirty_worktree_and_branch(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    (wt / "dirty.txt").write_text("uncommitted")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
    })
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "removed-worktree" in out
    assert "removed-branch" in out
    assert not wt.exists()
    assert rc == 0
    assert "dirtywork/slug1" not in _git(repo, "branch", "--list", "dirtywork/slug1").stdout


def test_clean_refuses_worktree_that_is_not_a_linked_worktree_of_the_repo(tmp_path, repo, monkeypatch, capsys):
    # run.json is data, not authority: a recorded worktree that is not a linked
    # worktree of the recorded repo (here: a plain directory with a file in it,
    # e.g. a user's own checkout or a corrupted record) must never be force-removed.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    stray = tmp_path / "not-a-worktree"
    stray.mkdir()
    (stray / "precious.txt").write_text("keep me")
    head_branch = _git(repo, "rev-parse", "--abbrev-ref", "HEAD").stdout.strip()
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(stray),
        "container": None, "volume": None, "branch": head_branch,
    })
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "not a dirtywork-managed worktree" in out
    assert (stray / "precious.txt").exists()
    assert head_branch in _git(repo, "branch", "--list", head_branch).stdout
    assert rc == 1


def test_clean_refuses_another_linked_worktree_of_the_repo(tmp_path, repo, monkeypatch, capsys):
    # A run.json edited to point at a linked worktree dirtywork did NOT create
    # (here: <repo>/.worktrees/feature -- e.g. the operator's own worktree) must
    # be refused even though it IS a linked worktree of the repo.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    other = repo / ".worktrees" / "feature"
    _git(repo, "worktree", "add", "-b", "feature", str(other), "HEAD")
    (other / "work.txt").write_text("mine")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(other),
        "container": None, "volume": None, "branch": "feature",
    })
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "not a dirtywork-managed worktree" in out
    assert (other / "work.txt").exists()
    assert "feature" in _git(repo, "branch", "--list", "feature").stdout
    assert rc == 1


def test_clean_docker_daemon_failure_is_a_refusal_and_keeps_worktree_and_run_dir(tmp_path, repo, monkeypatch, capsys):
    # `docker inspect` failing for any reason other than "no such object"
    # (daemon down, permission denied) means we could not verify the resource is
    # gone: refuse, and remove NOTHING else, so a retry can still finish.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": "dw-slug1", "volume": "dw-slug1-work", "branch": "dirtywork/slug1",
    })
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda argv, timeout=None: FakeCaptured(1, b"Cannot connect to the Docker daemon at unix:///var/run/docker.sock"))
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "skip-container" in out and "cannot inspect" in out
    assert "kept-worktree" in out and "kept-run-dir" in out
    assert wt.exists()
    assert (tmp_path / "runs" / "slug1").exists()
    assert rc == 1


@pytest.mark.parametrize("output", [
    b"Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?",
    b"error during connect: Get \"http://%2Fvar%2Frun%2Fdocker.sock/v1.47/containers/x/json\": dial unix /var/run/docker.sock: connect: no such file or directory",
    b"permission denied while trying to connect to the Docker daemon socket",
])
def test_clean_daemon_down_messages_are_refusals_even_when_they_say_no_such(tmp_path, repo, monkeypatch, capsys, output):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": None, "branch": None,
    })
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1, output))
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert "skip-container" in out and "absent-container" not in out
    assert (tmp_path / "runs" / "slug1").exists()
    assert rc == 1


@pytest.mark.parametrize("output", [
    b"Error: No such object: dw-slug1",
    b"Error response from daemon: get dw-slug1-work: no such volume",
    b"Error: No such container: dw-slug1",
])
def test_clean_object_level_no_such_is_absent(tmp_path, repo, monkeypatch, capsys, output):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": "dw-slug1", "volume": None, "branch": None,
    })
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1, output))
    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert "absent-container" in out
    assert not (tmp_path / "runs" / "slug1").exists()
    assert rc == 0


def test_clean_already_gone_worktree_is_absent_not_a_refusal(tmp_path, repo, monkeypatch, capsys):
    # A worktree removed by hand (or by an earlier partial clean) must not strand
    # the run record: prune git's bookkeeping, drop dirtywork's own orphaned
    # branch (when it has no commits beyond base_commit), remove the run dir, exit 0.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    base = _git(repo, "rev-parse", "HEAD").stdout.strip()
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    shutil.rmtree(wt)
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
        "base_commit": base,
    })
    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert "absent-worktree" in out
    assert "removed-branch" in out
    assert "dirtywork/slug1" not in _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert not (tmp_path / "runs" / "slug1").exists()
    assert rc == 0


def test_clean_refuses_branch_with_commits_beyond_base_when_worktree_already_gone(
        tmp_path, repo, monkeypatch, capsys):
    # Issue #290: removing the worktree by hand must not bypass the
    # commits-beyond-base guard and delete a branch carrying unmerged work.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    base = _git(repo, "rev-parse", "HEAD").stdout.strip()
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    (wt / "work.txt").write_text("work")
    _git(wt, "add", "work.txt")
    _git(wt, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "work")
    _git(repo, "worktree", "remove", "--force", str(wt))
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
        "base_commit": base,
    })

    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert rc == 1
    assert "absent-worktree" in out
    assert "skip-branch: 'dirtywork/slug1': has 1 commit(s) beyond base" in out
    assert base[:7] in out
    assert "pass --force to remove anyway" in out
    assert "kept-run-dir" in out
    assert "dirtywork/slug1" in _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert _git(repo, "rev-list", "--count", f"{base}..dirtywork/slug1").stdout.strip() == "1"
    assert run_dir.exists()

    rc2 = runs.cmd_clean(_clean_args("slug1", force=True))
    out2 = capsys.readouterr().out
    assert rc2 == 0
    assert "removed-branch: dirtywork/slug1" in out2
    assert "dirtywork/slug1" not in _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert not run_dir.exists()


def test_clean_refuses_branch_with_unknown_base_when_worktree_already_gone(
        tmp_path, repo, monkeypatch, capsys):
    # Fail closed when the worktree is gone and commits beyond base cannot be counted.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    _git(repo, "worktree", "remove", "--force", str(wt))
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
    })

    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert rc == 1
    assert "skip-branch: 'dirtywork/slug1': cannot determine commits beyond base ?" in out
    assert "kept-run-dir" in out
    assert "dirtywork/slug1" in _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert run_dir.exists()

    rc2 = runs.cmd_clean(_clean_args("slug1", force=True))
    assert rc2 == 0
    assert "dirtywork/slug1" not in _git(repo, "branch", "--list", "dirtywork/slug1").stdout
    assert not run_dir.exists()


def test_clean_already_gone_worktree_and_branch_needs_no_base_commit(
        tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    _git(repo, "worktree", "remove", "--force", str(wt))
    _git(repo, "branch", "-D", "dirtywork/slug1")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
    })

    rc = runs.cmd_clean(_clean_args("slug1"))
    out = capsys.readouterr().out
    assert rc == 0
    assert "absent-worktree" in out
    assert "absent-branch" in out
    assert not run_dir.exists()


@pytest.mark.parametrize("bad", ["../escape", "/etc", ".", "..", "a/b", "", "-x"])
def test_open_run_rejects_slugs_that_are_not_plain_names(tmp_path, monkeypatch, bad):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    (tmp_path / "escape").mkdir()
    (tmp_path / "escape" / "run.json").write_text("{}")
    with pytest.raises(runs.RunsError):
        runs._open_run(bad)


def test_clean_with_escaping_slug_touches_nothing(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    victim = tmp_path / "victim"
    victim.mkdir()
    (victim / "run.json").write_text(json.dumps({"status": "completed", "repo": str(tmp_path),
                                                 "worktree": None, "container": None,
                                                 "volume": None, "branch": None}))
    rc = runs.cmd_clean(_clean_args("../victim", force=True))
    out = capsys.readouterr().out
    assert "invalid run slug" in out
    assert (victim / "run.json").exists()
    assert rc == 1


def test_clean_removes_the_runs_pre_resume_stash(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-prior"
    _git(repo, "worktree", "add", "-b", "dirtywork/prior", str(wt), "HEAD")
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (stash / "kept.txt").write_text("prior content")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/prior",
    })
    rc = runs.cmd_clean(_clean_args("slug1", force=True))
    out = capsys.readouterr().out
    assert f"removed-stash: {stash}" in out
    assert not stash.exists()
    assert rc == 0


def test_clean_keeps_stash_when_worktree_removal_refused_removes_it_with_force(
        tmp_path, repo, monkeypatch, capsys):
    # B3: a stash beside a worktree that clean refused to remove must survive
    # too (it may still be needed to recover that worktree's content) --
    # unless --force is given, which removes both together.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-slug1"
    _git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(wt), "HEAD")
    (wt / "dirty.txt").write_text("uncommitted")
    stash = stash_dir_for(wt, "slug1")
    stash.mkdir()
    (stash / "kept.txt").write_text("prior content")
    _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/slug1",
    })
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    out = capsys.readouterr().out
    assert (f"kept-stash: {stash}: kept -- worktree was not removed. It can hold the only copy of a run's work: "
            f"look at it or move it first, because --force deletes it too") in out.splitlines()
    assert stash.exists()
    assert rc == 1

    rc2 = runs.cmd_clean(_clean_args("slug1", force=True))
    out2 = capsys.readouterr().out
    assert "removed-stash" in out2
    assert not stash.exists()
    assert rc2 == 0


def test_clean_keeps_worktree_shared_with_a_later_resume(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = repo / ".worktrees" / "dw-first"
    _git(repo, "worktree", "add", "-b", "dirtywork/first", str(wt), "HEAD")
    run_dir = _write_run(tmp_path / "runs", "first", {
        "status": "max_turns", "repo": str(repo), "worktree": str(wt),
        "container": None, "volume": None, "branch": "dirtywork/first",
        "resumed_by": "second",
    })
    rc = runs.cmd_clean(_clean_args("first"))
    out = capsys.readouterr().out
    assert "kept-worktree" in out
    assert "second" in out
    assert wt.exists()                                   # the newer run still owns it
    assert "dirtywork/first" in _git(repo, "branch", "--list", "dirtywork/first").stdout
    assert not run_dir.exists()                          # but this run's own dir is gone
    assert rc == 0


def test_clean_keep_transcript_preserves_transcript_and_run_json(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "repo": str(repo), "worktree": None,
        "container": None, "volume": None,
    })
    (run_dir / "transcript.jsonl").write_text('{"event": "run_start"}\n')
    (run_dir / "diff.patch").write_text("stuff")
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    assert rc == 0
    assert (run_dir / "transcript.jsonl").exists()
    assert (run_dir / "run.json").exists()
    assert not (run_dir / "diff.patch").exists()


def test_clean_all_processes_every_run_dir(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    for slug in ("a", "b"):
        _write_run(tmp_path / "runs", slug, {
            "status": "completed", "repo": str(repo), "worktree": None,
            "container": None, "volume": None,
        })
    rc = runs.cmd_clean(_clean_args(all=True))
    assert rc == 0
    assert not (tmp_path / "runs" / "a").exists()
    assert not (tmp_path / "runs" / "b").exists()


def test_clean_unknown_slug_reports_skip(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    rc = runs.cmd_clean(_clean_args("nope", keep_transcript=True))
    assert "no such run" in capsys.readouterr().out
    assert rc == 1


def test_cmd_verdict_records_fields(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "ended": "2026-08-16T00:00:00+00:00",
    })
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="accept",
                                             note="looks good", review_seconds=42))
    assert rc == 0
    data = json.loads((run_dir / "run.json").read_text())
    assert data["verdict"] == "accept"
    assert data["note"] == "looks good"
    assert data["review_seconds"] == 42
    assert "verdict_at" in data
    assert data["time_to_verdict_s"] >= 0
    assert data["status"] == "completed"        # the run's own fields are untouched


def test_cmd_verdict_missing_ended_leaves_time_to_verdict_none(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="cleanup",
                                             note=None, review_seconds=0))
    assert rc == 0
    data = json.loads((run_dir / "run.json").read_text())
    assert data["time_to_verdict_s"] is None


def test_cmd_verdict_naive_ended_timestamp_assumes_utc(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "ended": "2026-08-16T00:00:00",   # no tz offset
    })
    rc = runs.cmd_verdict(argparse.Namespace(slug="slug1", verdict="accept",
                                             note=None, review_seconds=0))
    assert rc == 0
    data = json.loads((run_dir / "run.json").read_text())
    assert data["time_to_verdict_s"] is not None
    assert data["time_to_verdict_s"] >= 0


def test_cmd_verdict_unknown_slug_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    rc = runs.cmd_verdict(argparse.Namespace(slug="nope", verdict="reject",
                                             note=None, review_seconds=None))
    assert rc == 2
    assert "no such run" in capsys.readouterr().err


def _verdict_args(verdict="accept", seconds=None, note=None, slug="slug1"):
    return argparse.Namespace(slug=slug, verdict=verdict, note=note, review_seconds=seconds)


def _refused_unchanged(run_dir, args, capsys, needle):
    before = (run_dir / "run.json").read_bytes()
    assert runs.cmd_verdict(args) == 2
    assert needle in capsys.readouterr().err
    assert (run_dir / "run.json").read_bytes() == before


@pytest.mark.parametrize("verdict", ["accept", "reject", "cleanup"])
def test_cmd_verdict_refuses_without_timer_or_explicit_seconds(tmp_path, monkeypatch, capsys, verdict):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    _refused_unchanged(run_dir, _verdict_args(verdict), capsys, "Start review")


@pytest.mark.parametrize("verdict", ["accept", "reject", "cleanup"])
def test_cmd_verdict_accepts_a_started_timer_without_explicit_seconds(tmp_path, monkeypatch, capsys, verdict):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "review_started_at": "2026-08-16T00:00:00+00:00"})
    assert runs.cmd_verdict(_verdict_args(verdict)) == 0
    data = json.loads((run_dir / "run.json").read_text())
    assert data["verdict"] == verdict
    assert data["review_seconds_source"] == "timer" and data["review_seconds"] > 0


@pytest.mark.parametrize("second", ["accept", "reject"])
def test_cmd_verdict_refuses_any_existing_verdict(tmp_path, monkeypatch, capsys, second):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "verdict": "accept", "note": "first"})
    _refused_unchanged(run_dir, _verdict_args(second, seconds=1), capsys, "already has a verdict")


@pytest.mark.parametrize("data", [
    {"status": "running"},                              # no host_pid: unconfirmed
    {"status": "running", "host_pid": os.getpid()},     # still alive
    {},                                                 # no status: unknown
])
def test_cmd_verdict_refuses_an_active_or_unknown_run(tmp_path, monkeypatch, capsys, data):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", data)
    _refused_unchanged(run_dir, _verdict_args(seconds=1), capsys, "finish")


def test_cmd_verdict_refuses_a_superseded_run(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed", "resumed_by": "newer-run"})
    _refused_unchanged(run_dir, _verdict_args(seconds=1), capsys, "superseded")


def test_cmd_verdict_accepts_a_dead_host_and_a_terminal_transcript(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == 7)
    dead = _write_run(tmp_path / "runs", "slug1", {"status": "running", "host_pid": 4242})
    assert runs.cmd_verdict(_verdict_args(seconds=1)) == 0
    assert json.loads((dead / "run.json").read_text())["status"] == "running"   # never rewritten
    ended = _write_run(tmp_path / "runs", "slug2", {"status": "running", "host_pid": 7})
    (ended / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    assert runs.cmd_verdict(_verdict_args(seconds=1, slug="slug2")) == 0


def _note_args(text, slug="slug1"):
    return argparse.Namespace(slug=slug, text=text)


def test_cmd_note_records_a_note_without_timer_or_verdict(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("check the migration")) == 0
    assert capsys.readouterr().out == "recorded note for 'slug1'\n"
    assert json.loads((run_dir / "run.json").read_text()) == {
        "status": "completed", "note": "check the migration"}
    assert sorted(p.name for p in run_dir.iterdir()) == [".run.json.lock", "run.json"]


@pytest.mark.parametrize("data", [
    {"status": "running", "host_pid": os.getpid()},
    {"status": "completed", "resumed_by": "newer-run"},
    {"status": "max_turns", "resumed_from": "older-run"},
])
def test_cmd_note_is_allowed_on_running_and_resumed_runs(tmp_path, monkeypatch, capsys, data):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", data)
    assert runs.cmd_note(_note_args("n")) == 0
    assert json.loads((run_dir / "run.json").read_text()) == {**data, "note": "n"}


def test_cmd_note_refuses_a_run_with_a_verdict(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {
        "status": "completed", "verdict": "accept", "note": "first"})
    before = (run_dir / "run.json").read_bytes()
    assert runs.cmd_note(_note_args("second")) == 2
    assert "already has a verdict" in capsys.readouterr().err
    assert (run_dir / "run.json").read_bytes() == before


def test_cmd_note_length_limit_is_2000_characters(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("x" * 2000)) == 0
    before = (run_dir / "run.json").read_bytes()
    assert runs.cmd_note(_note_args("x" * 2001)) == 2
    assert "2,000" in capsys.readouterr().err
    assert (run_dir / "run.json").read_bytes() == before


def test_second_note_replaces_the_first(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("first")) == 0
    assert runs.cmd_note(_note_args("second")) == 0
    assert json.loads((run_dir / "run.json").read_text())["note"] == "second"


@pytest.mark.parametrize("given,kept", [(None, "standalone"), ("with the verdict", "with the verdict")])
def test_verdict_keeps_a_standalone_note_unless_it_brings_its_own(tmp_path, monkeypatch, capsys, given, kept):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    assert runs.cmd_note(_note_args("standalone")) == 0
    assert runs.cmd_verdict(_verdict_args(seconds=1, note=given)) == 0
    assert json.loads((run_dir / "run.json").read_text())["note"] == kept


def test_runs_note_through_the_parser(tmp_path, monkeypatch, capsys):
    from dirtywork.__main__ import main
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "slug1", {"status": "running"})
    assert main(["runs", "note", "slug1", "from the command line"]) == 0
    assert json.loads((run_dir / "run.json").read_text())["note"] == "from the command line"
    assert main(["runs", "note", "nope", "x"]) == 2
    assert "no such run" in capsys.readouterr().err


def _activity_store(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == 7)
    no_docker(monkeypatch)
    root = tmp_path / "runs"
    dead = _write_run(root, "a-dead", {"status": "running", "host_pid": 4242})
    _write_run(root, "b-live", {"status": "running", "host_pid": 7})
    _write_run(root, "c-nopid", {"status": "running"})
    _write_run(root, "d-done", {"status": "completed"})
    ended = _write_run(root, "e-ended", {"status": "running", "host_pid": 7})
    (ended / "transcript.jsonl").write_text(json.dumps({"event": "run_end", "status": "completed"}) + "\n")
    _write_run(root, "f-nostatus", {})
    (root / "g-broken").mkdir()
    (root / "g-broken" / "run.json").write_text("{not json")
    return dead


def test_cmd_list_json_reports_activity_state_and_keeps_the_stored_status(tmp_path, monkeypatch, capsys):
    dead = _activity_store(tmp_path, monkeypatch)
    stored = {p.parent.name: p.read_bytes() for p in (tmp_path / "runs").glob("*/run.json")}
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    rows = {r["slug"]: r for r in json.loads(capsys.readouterr().out)}
    assert {slug: (r["status"], r["activity_state"]) for slug, r in rows.items()} == {
        "a-dead": ("running", "inactive"),       # dead host, no terminal record: the stored status
        "b-live": ("running", "running"),
        "c-nopid": ("running", "unconfirmed"),
        "d-done": ("completed", "ended"),
        "e-ended": ("completed", "ended"),       # the transcript's run_end, as the dashboard shows it
        "f-nostatus": ("unknown", "unknown"),
        "g-broken": ("?", "unknown"),
    }
    # listing never rewrites a record, the dead run's `running` included
    assert {p.parent.name: p.read_bytes() for p in (tmp_path / "runs").glob("*/run.json")} == stored
    assert json.loads((dead / "run.json").read_text())["status"] == "running"


def test_cmd_list_takes_status_and_activity_from_one_reader_call(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "only", {"status": "running"})
    calls = []

    def reader(data, end=None, *, run_dir=None):
        calls.append(run_dir)
        return "from-the-reader", "also-from-the-reader"

    monkeypatch.setattr(runs, "effective_run_status", reader)
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    row = json.loads(capsys.readouterr().out)[0]
    assert (row["status"], row["activity_state"]) == ("from-the-reader", "also-from-the-reader")
    assert calls == [tmp_path / "runs" / "only"]


def test_cmd_list_table_shows_inactivity(tmp_path, monkeypatch, capsys):
    _activity_store(tmp_path, monkeypatch)
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    lines = capsys.readouterr().out.splitlines()
    assert lines[0].split()[:3] == ["SLUG", "STATUS", "ACTIVITY_STATE"]
    assert next(l for l in lines if l.startswith("a-dead")).split()[1:3] == ["running", "inactive"]


FENCE = "`" * 3


def _markdown_run(tmp_path, **over):
    """A run dir with a two-turn transcript: a nudge, a guardrail_block, a
    finish call, and a run_end carrying usage."""
    data = {
        "status": "completed", "slug": "md1", "task": "fix the off-by-one",
        "model": "qwen/qwen3-coder-next", "provider": "openai", "turns": 2,
        "reasoning_effort": "none",
        "sandbox": "docker", "base_commit": "abc1234", "branch": "dirtywork/md1",
        "worktree": "/repo/.worktrees/dw-md1", "resumed_from": None, "resumed_by": None,
        "diff_stat": " x.py | 2 +-\n 1 file changed", "export_status": "ok",
        "verdict": "accept", "note": "clean patch",
    }
    data.update(over)
    run_dir = _write_run(tmp_path / "runs", "md1", data)
    (run_dir / "transcript.jsonl").write_text(
        json.dumps({"ts": "t0", "event": "run_start", "model": "qwen/qwen3-coder-next"}) + "\n"
        + json.dumps({"ts": "t1", "event": "assistant", "text": "Looking at the file.",
                      "tool_calls": [{"name": "bash", "arguments": "{}"}]}) + "\n"
        + json.dumps({"ts": "t2", "event": "tool_result", "tool": "bash",
                      "args": "{\"command\": \"rm -rf /\"}",
                      "result": "BLOCKED: refusing <destructive> command"}) + "\n"
        + json.dumps({"ts": "t3", "event": "guardrail_block", "tool": "bash",
                      "args": {"command": "rm -rf /"},
                      "reason": "BLOCKED: refusing <destructive> command"}) + "\n"
        + json.dumps({"ts": "t4", "event": "nudge", "kind": "stall", "turn": 1}) + "\n"
        + json.dumps({"ts": "t5", "event": "assistant", "text": "Fixed it.",
                      "tool_calls": [{"name": "finish", "arguments": "{}"}]}) + "\n"
        + json.dumps({"ts": "t6", "event": "tool_result", "tool": "finish",
                      "args": "{\"summary\": \"off-by-one corrected\"}",
                      "result": "run finished"}) + "\n"
        + json.dumps({"ts": "t7", "event": "run_end", "status": "completed", "turns": 2,
                      "usage": {"prompt_tokens": 1234, "completion_tokens": 56}}) + "\n"
    )
    return run_dir


def test_cmd_show_markdown_renders_document(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _markdown_run(tmp_path)
    rc = runs.cmd_show(argparse.Namespace(slug="md1", diff=False, markdown=True, out=None))
    assert rc == 0
    out = capsys.readouterr().out
    # header block
    assert out.startswith("# md1\n")
    assert "- **task:** fix the off-by-one" in out
    assert "## Task\n" in out and "(full text below)" not in out
    assert "- **model:** qwen/qwen3-coder-next" in out
    assert "- **provider:** openai" in out
    assert "- **reasoning_effort:** none" in out
    assert "- **base_commit:** abc1234" in out
    assert "- **branch:** dirtywork/md1" in out
    assert "- **prompt_tokens:** 1234" in out
    assert "- **completion_tokens:** 56" in out
    assert "- **verdict:** accept" in out
    assert "- **note:** clean patch" in out
    # one section per assistant turn, in order
    assert "## Timeline" in out
    assert "### Turn 1" in out
    assert "### Turn 2" in out
    assert out.index("### Turn 1") < out.index("### Turn 2")
    assert "Looking at the file." in out
    # tool calls become collapsible blocks with the result in a fenced block,
    # where text is literal and therefore NOT html-escaped
    assert "<details>" in out and "</details>" in out
    assert "- `bash` — {}" in out         # assistant tool-call bullet (P2-1)
    assert "- `finish` — {}" in out
    assert "<summary>bash(" in out
    assert "BLOCKED: refusing <destructive> command" in out
    assert FENCE in out
    # harness events become blockquote callouts -- inline context, so escaped
    assert "> **nudge**" in out
    assert "> **guardrail_block**" in out
    assert "refusing &lt;destructive&gt; command" in out
    # result block
    assert "## Result" in out
    assert "- **status:** completed" in out
    assert "- **export_status:** ok" in out
    assert "1 file changed" in out
    assert "off-by-one corrected" in out          # final message from the finish call


def test_cmd_show_markdown_out_writes_file(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _markdown_run(tmp_path)
    target = tmp_path / "report.md"
    rc = runs.cmd_show(argparse.Namespace(slug="md1", diff=False, markdown=True,
                                          out=str(target)))
    assert rc == 0
    text = target.read_text()
    assert text.startswith("# md1\n")
    assert "### Turn 2" in text
    assert str(target) in capsys.readouterr().out   # the path is reported, not the document


def test_cmd_show_markdown_diff_embeds_fenced_patch(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _markdown_run(tmp_path)
    (run_dir / "diff.patch").write_text("--- a/x.py\n+++ b/x.py\n@@\n-1\n+2\n")
    rc = runs.cmd_show(argparse.Namespace(slug="md1", diff=True, markdown=True, out=None))
    assert rc == 0
    out = capsys.readouterr().out
    assert "## Diff" in out
    assert FENCE + "diff" in out
    assert "--- a/x.py" in out


def test_cmd_show_out_without_markdown_exits_2(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _markdown_run(tmp_path)
    rc = runs.cmd_show(argparse.Namespace(slug="md1", diff=False, markdown=False,
                                          out=str(tmp_path / "x.md")))
    assert rc == 2
    assert "--out requires --markdown" in capsys.readouterr().err


def test_cmd_show_markdown_caps_long_results_and_survives_inner_fences(
        tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "md1", {"status": "completed", "slug": "md1"})
    huge = FENCE + "\n" + ("x" * 5000)
    (run_dir / "transcript.jsonl").write_text(
        json.dumps({"ts": "t1", "event": "assistant", "text": "", "tool_calls": []}) + "\n"
        + json.dumps({"ts": "t2", "event": "tool_result", "tool": "read_file",
                      "args": "{\"path\": \"big.txt\"}", "result": huge}) + "\n"
    )
    rc = runs.cmd_show(argparse.Namespace(slug="md1", diff=False, markdown=True, out=None))
    assert rc == 0
    out = capsys.readouterr().out
    assert "x" * 100 in out
    assert "x" * 4000 not in out                  # capped at MD_RESULT_CHARS
    assert "[truncated]" in out
    assert FENCE + "`" in out                     # fence widened past the inner fence


def test_cmd_show_markdown_prints_the_full_task_text(tmp_path, monkeypatch, capsys):
    # A long task is previewed in the header (no "(full text below)" -- there is
    # no JSON dump in Markdown mode) and printed in full under "## Task".
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    long_task = "line one of a long task\n" + ("x" * 300) + "\nlast line"
    _write_run(tmp_path / "runs", "mdlong", {"status": "completed", "task": long_task,
                                             "model": "m", "provider": "openai"})
    (tmp_path / "runs" / "mdlong" / "transcript.jsonl").write_text("")
    rc = runs.cmd_show(argparse.Namespace(slug="mdlong", diff=False, markdown=True, out=None))
    out = capsys.readouterr().out
    assert rc == 0
    assert "(full text below)" not in out
    assert "## Task" in out
    assert long_task in out                     # verbatim, newlines intact
    assert "- **task:** line one of a long task" in out and " ..." in out


def test_md_timeline_auto_closes_unbalanced_fence_before_next_turn():
    events = [
        {"event": "assistant", "tool_calls": [],
         "text": "partial:\n```python\ndef f():\n    pass"},
        {"event": "assistant", "tool_calls": [], "text": "next turn"},
    ]
    lines = runs._md_timeline(events)
    text = "\n".join(lines)
    assert text.count("```") == 2   # the opener plus the auto-added closer
    assert "_[fence auto-closed by the exporter]_" in text
    assert text.index("_[fence auto-closed by the exporter]_") < text.index("### Turn 2")


def test_md_timeline_assistant_tool_call_without_result_renders_args_bullet():
    # A run that aborts mid-call (budget/sandbox error, model_error after a
    # malformed call) never writes a matching tool_result -- the transcript
    # ends right after the assistant event (or run_end follows directly).
    # The bullet is the only place the command survives.
    events = [
        {"ts": "t1", "event": "assistant", "text": "",
         "tool_calls": [{"name": "bash", "arguments": "{\"command\": \"ls -la\"}"}]},
        {"ts": "t2", "event": "run_end", "status": "budget_exceeded", "turns": 1},
    ]
    lines = runs._md_timeline(events)
    text = "\n".join(lines)
    assert "- `bash` — {\"command\": \"ls -la\"}" in text
    assert "<details>" not in text        # nothing to collapse -- no tool_result recorded


def test_md_timeline_assistant_tool_call_null_or_missing_arguments_renders_dash():
    events = [
        {"event": "assistant", "text": "",
         "tool_calls": [{"name": "bash", "arguments": None}, {"name": "finish"}]},
    ]
    lines = runs._md_timeline(events)
    text = "\n".join(lines)
    assert "- `bash` — -" in text
    assert "- `finish` — -" in text


def test_md_event_lines_sandbox_reset_callout_escapes_reason():
    event = {"event": "sandbox_reset", "reason": "container died: <oom>"}
    lines = runs._md_event_lines(event)
    text = "\n".join(lines)
    assert "> **sandbox_reset**: container died: &lt;oom&gt;" in text


def test_render_markdown_error_branch_prints_callout():
    doc = runs.render_markdown("slug1", {}, [], error="boom")
    assert "> **transcript unreadable:** boom" in doc


def test_md_inline_collapses_newlines_to_spaces():
    assert runs._md_inline("line one\nline two", 200) == "line one line two"


def test_render_markdown_task_header_falls_back_to_dash_when_missing():
    doc = runs.render_markdown("slug1", {}, [])
    assert "- **task:** -" in doc


def test_render_markdown_result_includes_run_end_error():
    events = [{"event": "run_end", "status": "model_error", "error": "no such model"}]
    doc = runs.render_markdown("slug1", {"status": "model_error"}, events)
    assert "- **error:** no such model" in doc


def test_render_markdown_diff_fallback_note_is_plain_text_not_fenced():
    doc = runs.render_markdown("slug1", {}, [], diff=runs.NO_PATCH_NOTE)
    assert runs.NO_PATCH_NOTE in doc
    assert "```diff" not in doc


def test_show_renders_stuck_on_plain_and_markdown(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "stuck1", {
        "slug": "stuck1", "status": "stuck", "task": "grind",
        "stuck_on": {"command": "npm test", "output": "exit code: 1\n3 failing",
                     "repeats": 4},
    })
    assert runs.cmd_show(argparse.Namespace(slug="stuck1", diff=False)) == 0
    out = capsys.readouterr().out
    assert "stuck_on: npm test" in out

    assert runs.cmd_show(argparse.Namespace(slug="stuck1", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "**stuck on**" in md
    assert "npm test" in md and "3 failing" in md


def test_show_renders_end_of_run_evidence(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "eve1", {
        "slug": "eve1", "status": "max_turns", "task": "do it",
        "files_changed": ["a.ts", "b.ts", "c.ts", "d.ts"],
        "files_changed_truncated": False,
        "last_tool_result": {"tool": "bash", "args": '{"command": "npm test"}',
                             "result": "exit code: 1\n3 failing"},
        "last_assistant_text": "I could not get the suite green.",
    })
    assert runs.cmd_show(argparse.Namespace(slug="eve1", diff=False)) == 0
    out = capsys.readouterr().out
    assert "files_changed: 4 (a.ts, b.ts, c.ts, ...)" in out

    assert runs.cmd_show(argparse.Namespace(slug="eve1", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "**files changed (4)**" in md
    assert "- `d.ts`" in md
    assert "<details><summary>last tool result: bash(" in md
    assert "3 failing" in md
    assert "> I could not get the suite green." in md


def test_summary_value_renders_an_empty_files_changed_list_as_a_dash():
    assert runs._summary_value("files_changed", {"files_changed": []}) == "-"
    assert runs._summary_value("files_changed", {"files_changed": ["a.ts"]}) == "1 (a.ts)"


def test_show_renders_verify(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "ver1", {
        "slug": "ver1", "status": "verify_failed", "task": "do it",
        "verify": {"command": "npm run gate", "exit_code": 2,
                   "output_tail": "exit code: 2\n2 failing", "rounds": 1, "passed": False},
    })
    assert runs.cmd_show(argparse.Namespace(slug="ver1", diff=False)) == 0
    assert "verify: failed (exit 2)" in capsys.readouterr().out

    assert runs.cmd_show(argparse.Namespace(slug="ver1", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "**verify** — failed (exit 2) after 1 round(s)" in md
    assert "npm run gate" in md and "2 failing" in md


def _linked_worktree(repo: Path, slug: str) -> Path:
    wt = repo / ".worktrees" / f"dw-{slug}"
    wt.parent.mkdir(parents=True, exist_ok=True)
    _git(repo, "worktree", "add", "-b", f"dirtywork/{slug}", str(wt))
    return wt


def test_cmd_snapshot_commits_the_worktree_on_the_run_branch(
        tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _linked_worktree(repo, "snap1")
    (wt / "new.txt").write_text("work in progress\n")
    _write_run(tmp_path / "runs", "snap1", {
        "slug": "snap1", "status": "max_turns", "repo": str(repo),
        "worktree": str(wt), "branch": "dirtywork/snap1", "host_pid": None,
        "base_commit": "deadbeef", "sandbox": "none", "task": "do it", "model": "m",
    })
    rc = runs.cmd_snapshot(argparse.Namespace(slug="snap1"))
    out = capsys.readouterr().out
    assert rc == 0, out
    assert out.startswith("snapshot ") and "on dirtywork/snap1" in out
    assert "new.txt" in _git(repo, "ls-tree", "-r", "--name-only", "dirtywork/snap1").stdout

    head = _git(repo, "rev-parse", "dirtywork/snap1").stdout.strip()
    assert runs.cmd_snapshot(argparse.Namespace(slug="snap1")) == 0
    assert "nothing to snapshot" in capsys.readouterr().out
    assert _git(repo, "rev-parse", "dirtywork/snap1").stdout.strip() == head


def test_cmd_snapshot_refuses_a_live_run_and_a_foreign_worktree(
        tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _linked_worktree(repo, "snap2")
    (wt / "new.txt").write_text("x\n")
    _write_run(tmp_path / "runs", "snap2", {
        "slug": "snap2", "status": "running", "repo": str(repo),
        "worktree": str(wt), "branch": "dirtywork/snap2", "host_pid": os.getpid(),
        "base_commit": "deadbeef", "sandbox": "none", "task": "do it", "model": "m",
    })
    assert runs.cmd_snapshot(argparse.Namespace(slug="snap2")) == 2
    err = capsys.readouterr().err
    assert "still in progress" in err
    assert "before snapshotting" in err   # M15: cmd_snapshot's own wording, not "resuming"

    # A plain clone (a directory `.git`, not the FILE a linked worktree has)
    # is a foreign directory dirtywork did not create — must be refused, not
    # just "missing" (it exists and has SOME `.git`).
    outside = tmp_path / "outside"
    outside.mkdir()
    _git(outside, "init")
    (outside / "f.txt").write_text("x\n")
    _write_run(tmp_path / "runs", "snap3", {
        "slug": "snap3", "status": "stalled", "repo": str(repo),
        "worktree": str(outside), "branch": "dirtywork/snap3", "host_pid": None,
        "base_commit": "deadbeef", "sandbox": "none", "task": "do it", "model": "m",
    })
    assert runs.cmd_snapshot(argparse.Namespace(slug="snap3")) == 2
    assert "not a linked worktree" in capsys.readouterr().err


def test_cmd_snapshot_refuses_a_worktree_the_export_never_populated(
        tmp_path, repo, monkeypatch, capsys):
    # A `--no-checkout` worktree off a NON-empty branch: the branch has real
    # content, but nothing was ever checked out into this worktree (the
    # docker export never landed) — snapshot_worktree's empty-tree guard must
    # refuse rather than commit "delete everything" onto the branch.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (repo / "f.txt").write_text("content\n")
    _git(repo, "add", "f.txt")
    _git(repo, "-c", "user.email=t@t", "-c", "user.name=t", "commit", "-m", "add f")
    wt = repo / ".worktrees" / "dw-snap4"
    wt.parent.mkdir(parents=True, exist_ok=True)
    _git(repo, "worktree", "add", "--no-checkout", "-b", "dirtywork/snap4", str(wt))
    _write_run(tmp_path / "runs", "snap4", {
        "slug": "snap4", "status": "sandbox_error", "repo": str(repo),
        "worktree": str(wt), "branch": "dirtywork/snap4", "host_pid": None,
        "base_commit": "deadbeef", "sandbox": "none", "task": "do it", "model": "m",
    })
    assert runs.cmd_snapshot(argparse.Namespace(slug="snap4")) == 2
    assert "empty tree" in capsys.readouterr().err


def test_cmd_snapshot_refuses_a_malformed_run_json_cleanly(tmp_path, monkeypatch, capsys):
    # A run.json missing required keys (e.g. hand-edited, or from a crashed
    # write) must not reach preflight_run_worktree's prior["worktree"]/
    # ["repo"] indexing at all -- that raises a bare KeyError/traceback
    # instead of a clean, exit-2 error message.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "x1", {"slug": "x1", "status": "max_turns"})
    rc = runs.cmd_snapshot(argparse.Namespace(slug="x1"))
    err = capsys.readouterr().err
    assert rc == 2
    assert err.startswith("error: ")
    assert "repo" in err


def test_cmd_snapshot_reports_skipped_non_regular_entries(
        tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _linked_worktree(repo, "snap5")
    (wt / "new.txt").write_text("x\n")
    os.mkfifo(wt / "fifo")
    _write_run(tmp_path / "runs", "snap5", {
        "slug": "snap5", "status": "max_turns", "repo": str(repo),
        "worktree": str(wt), "branch": "dirtywork/snap5", "host_pid": None,
        "base_commit": "deadbeef", "sandbox": "none", "task": "do it", "model": "m",
    })
    rc = runs.cmd_snapshot(argparse.Namespace(slug="snap5"))
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "(1 non-regular entry skipped)" in out


def test_cmd_snapshot_pluralizes_skipped_entries_correctly(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _linked_worktree(repo, "snap6")
    (wt / "new.txt").write_text("x\n")
    os.mkfifo(wt / "fifo1")
    os.mkfifo(wt / "fifo2")
    _write_run(tmp_path / "runs", "snap6", {
        "slug": "snap6", "status": "max_turns", "repo": str(repo),
        "worktree": str(wt), "branch": "dirtywork/snap6", "host_pid": None,
        "base_commit": "deadbeef", "sandbox": "none", "task": "do it", "model": "m",
    })
    rc = runs.cmd_snapshot(argparse.Namespace(slug="snap6"))
    out = capsys.readouterr().out
    assert rc == 0, out
    assert "(2 non-regular entries skipped)" in out


def test_show_renders_trimmed_turns_plain_and_markdown(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "trim1", {
        "slug": "trim1", "status": "context_exhausted", "task": "big brief",
        "trimmed_turns": 7,
    })
    assert runs.cmd_show(argparse.Namespace(slug="trim1", diff=False)) == 0
    assert "trimmed_turns: 7" in capsys.readouterr().out

    assert runs.cmd_show(argparse.Namespace(slug="trim1", diff=False, markdown=True)) == 0
    assert "- **trimmed_turns:** 7" in capsys.readouterr().out


def test_show_renders_trimmed_turns_zero_without_a_transcript(tmp_path, monkeypatch, capsys):
    # M3: `data.get(key) or end.get(key)` hid a legitimate 0 whenever there was
    # no run_end event to fall back to -- e.g. no transcript.jsonl at all, which
    # is exactly what _write_run produces here. `0` must still render.
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "trim0", {
        "slug": "trim0", "status": "completed", "task": "small brief",
        "trimmed_turns": 0,
    })
    assert runs.cmd_show(argparse.Namespace(slug="trim0", diff=False, markdown=True)) == 0
    assert "- **trimmed_turns:** 0" in capsys.readouterr().out


def test_show_renders_context_window_with_its_source(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "ctx1", {
        "slug": "ctx1", "status": "completed", "task": "t",
        "context_window": 65536, "context_window_source": "provider:openai:server",
    })
    assert runs.cmd_show(argparse.Namespace(slug="ctx1", diff=False)) == 0
    assert "context_window: 65536 (provider:openai:server)" in capsys.readouterr().out

    assert runs.cmd_show(argparse.Namespace(slug="ctx1", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "- **context_window:** 65536 (provider:openai:server)" in md


def test_timed_out_is_its_own_outcome_class_in_both_views(tmp_path, monkeypatch, capsys):
    from dirtywork.tools import timeout_result
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "to1", {
        "slug": "to1", "status": "completed", "task": "t", "timeouts": 2,
    })
    (run_dir / "transcript.jsonl").write_text("\n".join(json.dumps(e) for e in [
        {"ts": "T", "event": "tool_result", "tool": "bash",
         "args": '{"command": "sleep 999"}', "result": timeout_result(120),
         "timed_out": True},
        {"ts": "T", "event": "tool_result", "tool": "bash",
         "args": '{"command": "false"}', "result": "ERROR: bash failed: boom"},
    ]) + "\n")

    assert runs.cmd_show(argparse.Namespace(slug="to1", diff=False)) == 0
    plain = capsys.readouterr().out
    assert "[timed out]" in plain
    assert "[ERROR]" in plain             # the ordinary failure keeps its class
    assert "timeouts: 2" in plain

    assert runs.cmd_show(argparse.Namespace(slug="to1", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "[timed out]" in md
    assert "- **timeouts:** 2" in md


def test_tool_result_outcome_returns_not_finished_for_finish_results(tmp_path, monkeypatch):
    # finish results other than "run finished" return "not finished"
    assert runs._tool_result_outcome("run not finished: verify failed (exit 1)", tool="finish") == "not finished"
    assert runs._tool_result_outcome("run not finished: nothing changed", tool="finish") == "not finished"
    assert runs._tool_result_outcome("run not finished: change check could not run (x)", tool="finish") == "not finished"
    # UNCHANGED_REQUIRED and UNCHANGED_PLAIN
    assert runs._tool_result_outcome(UNCHANGED_REQUIRED, tool="finish") == "not finished"
    assert runs._tool_result_outcome(UNCHANGED_PLAIN, tool="finish") == "not finished"
    # But "run finished" returns ok
    assert runs._tool_result_outcome("run finished", tool="finish") == "ok"


def test_render_markdown_notes_a_truncated_files_changed_list():
    doc = runs.render_markdown("slug1", {"files_changed": ["a.py", "b.py"],
                                         "files_changed_truncated": True}, [])
    assert "**files changed (2) — list truncated**" in doc
    plain = runs.render_markdown("slug1", {"files_changed": ["a.py", "b.py"],
                                           "files_changed_truncated": False}, [])
    assert "**files changed (2)**" in plain
    assert "list truncated" not in plain


def test_show_renders_truncations_and_changed_fields(tmp_path, monkeypatch, capsys):
    # truncations and changed False both render
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "tr1", {
        "slug": "tr1", "status": "unchanged", "task": "t",
        "truncations": 2, "changed": False,
    })
    assert runs.cmd_show(argparse.Namespace(slug="tr1", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "- **truncations:** 2" in md
    assert "- **changed:** False" in md


def test_show_skips_none_truncations_and_changed_reason(tmp_path, monkeypatch, capsys):
    # changed None and no changed_reason → neither line
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = _write_run(tmp_path / "runs", "tr2", {
        "slug": "tr2", "status": "completed", "task": "t",
        "changed": None,
    })
    assert runs.cmd_show(argparse.Namespace(slug="tr2", diff=False, markdown=True)) == 0
    md = capsys.readouterr().out
    assert "- **changed:**" not in md
    assert "changed_reason" not in md


ADVERSARIAL_FOLLOW_UP = "```\n> quoted\n# heading\n</details>\r\nlast line"


def _followup_run(tmp_path):
    # _write_run creates the run dir itself (tests/test_runs.py:33-37)
    run_dir = _write_run(tmp_path / "runs", "fu1", {
        "slug": "fu1", "task": "t", "status": "verify_failed", "repo": "/r", "worktree": "/w",
        "model": "m", "provider": "openai", "turns": 2, "started": "2026-08-23T00:00:00+00:00",
        "sandbox": "none",
    })
    events = [
        {"ts": "t1", "event": "run_start", "model": "m", "task": "t"},
        {"ts": "t2", "event": "assistant", "text": "", "tool_calls": [{"name": "bash", "arguments": "{}"}]},
        {"ts": "t3", "event": "tool_result", "tool": "bash", "args": "{}", "result": "exit code: 0",
         "follow_up": ADVERSARIAL_FOLLOW_UP},
        {"ts": "t4", "event": "nudge", "kind": "timeout", "turn": 1, "via": "tool_result"},
        {"ts": "t5", "event": "assistant", "text": "", "placeholder": "[empty reply]"},
        {"ts": "t6", "event": "nudge", "kind": "empty", "turn": 2, "via": "user"},
        {"ts": "t7", "event": "assistant", "text": "", "tool_calls": [{"name": "finish", "arguments": "{}"}]},
        {"ts": "t8", "event": "tool_result", "tool": "finish", "args": "{\"summary\": \"s\"}",
         "result": "run not finished: verify failed (exit 1); no fix rounds remain"},
        {"ts": "t9", "event": "tool_result", "tool": "finish", "args": "{}", "result": "x" * 2500},
        {"ts": "t10", "event": "run_end", "status": "verify_failed", "turns": 3},
    ]
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    return run_dir


def test_cmd_show_timeline_marks_follow_up_placeholder_and_not_finished(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _followup_run(tmp_path)
    assert runs.cmd_show(argparse.Namespace(slug="fu1", diff=False)) == 0
    out = capsys.readouterr().out
    bash_line = next(l for l in out.splitlines() if "tool_result" in l and "bash" in l)
    assert bash_line.rstrip().endswith("[ok] +follow_up")
    assert ADVERSARIAL_FOLLOW_UP.splitlines()[1] not in out          # the text itself is not dumped in the timeline
    assert "(sent as: [empty reply])" in out
    assert "[not finished]" in out
    assert out.count("[not finished]") == 2


def test_cmd_show_markdown_fences_follow_up_and_shows_finish_in_full(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _followup_run(tmp_path)
    assert runs.cmd_show(argparse.Namespace(slug="fu1", diff=False, markdown=True, out=None)) == 0
    out = capsys.readouterr().out
    # spec §6.3 (v4): a callout line, then the text verbatim inside a fence
    # longer than any backtick run it contains -- never a raw blockquote.
    assert "> **harness → model:**\n\n````\n" + ADVERSARIAL_FOLLOW_UP + "\n````\n" in out
    assert "\n# heading\n" not in out.replace("````\n" + ADVERSARIAL_FOLLOW_UP + "\n````", "")
    assert "> > quoted" not in out and "> # heading" not in out
    assert "_[fence auto-closed by the exporter]_" not in out
    assert "_(sent as: [empty reply])_" in out
    assert "[not finished]" in out
    assert "x" * 2500 in out                                           # finish exempt from the 2000 trim
    assert "... [truncated]" not in out


def test_runs_show_tolerates_old_transcripts_without_the_new_keys(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _markdown_run(tmp_path)
    assert runs.cmd_show(argparse.Namespace(slug="md1", diff=False, markdown=True, out=None)) == 0
    out = capsys.readouterr().out
    assert "harness → model" not in out and "sent as" not in out and "[not finished]" not in out


def test_md_code_plain():
    """_md_code("plain", 200) == "`plain`"."""
    assert runs._md_code("plain", 200) == "`plain`"


def test_md_code_with_backtick():
    """_md_code handles backticks by using double-backtick fences."""
    # "a`b" contains one backtick, so fence length should be 2
    result = runs._md_code("a`b", 200)
    assert "`` a`b ``" in result
    # Should not contain HTML entities
    assert "&lt;" not in result
    assert "&amp;" not in result


def test_md_event_lines_stray_kill():
    """_md_event_lines renders stray_kill events with code spans for strays."""
    event = {
        "event": "stray_kill",
        "strays_total": 2,
        "strays": ["a`b", "c|d *e*"],
        "locks_removed_total": 1,
        "locks_removed": ["/gitdir/lock"]
    }
    lines = runs._md_event_lines(event)
    # Check the output has proper structure
    assert any("> **stray_kill**:" in line for line in lines)
    # Check code span with backtick survives
    assert "`` a`b ``" in "\n".join(lines)
    # Check no HTML entities
    output = "\n".join(lines)
    assert "&lt;" not in output
    assert "&amp;" not in output
    # Check lock file message
    assert "1 lock file removed" in "\n".join(lines)


def test_md_event_lines_sandbox_reset_with_strays():
    """_md_event_lines renders sandbox_reset events with strays."""
    event = {
        "event": "sandbox_reset",
        "reason": "oom",
        "strays": ["a`b", "c|d *e*"]
    }
    lines = runs._md_event_lines(event)
    # Check the output has strays section
    output = "\n".join(lines)
    assert "> **sandbox_reset**:" in output
    # Check code span with backtick survives
    assert "`` a`b ``" in output
    # Check no HTML entities
    assert "&lt;" not in output
    assert "&amp;" not in output
    # Check strays are present
    assert "strays:" in output


def test_timeline_line_stray_kill():
    """_timeline_line renders stray_kill events."""
    event = {
        "ts": "2026-01-01T00:00:00+00:00",
        "event": "stray_kill",
        "strays_total": 2,
        "strays": ["echo hello", "sleep 10"]
    }
    line = runs._timeline_line(event)
    assert "stray_kill" in line
    assert "2 killed" in line


def test_timeline_line_sandbox_reset_with_strays():
    """_timeline_line renders sandbox_reset events with strays."""
    event = {
        "ts": "2026-01-01T00:00:00+00:00",
        "event": "sandbox_reset",
        "reason": "oom",
        "strays": ["echo hello", "sleep 10"]
    }
    line = runs._timeline_line(event)
    assert "sandbox_reset" in line
    assert "strays:" in line


def test_export_preserves_review_recorded_while_exporting(tmp_path, repo, monkeypatch):
    monkeypatch.setattr(rundir, 'RUNS_DIR', tmp_path / 'runs')
    wt = _empty_worktree(repo, 'slug1')
    run_dir = _docker_run_json(tmp_path / 'runs', 'slug1', repo, wt)
    _export_ok(monkeypatch, RunArtifacts(export_status='ok'))
    def concurrent_export(*a, **kw):
        current = rundir.read_run_json(run_dir)
        current.update(verdict='accept', review_seconds=12, review_started_at='earlier')
        rundir.write_run_json(run_dir, current)
        return RunArtifacts(export_status='ok')
    monkeypatch.setattr(runs.export, 'export_run', concurrent_export)
    assert runs.cmd_export(_export_args('slug1')) == 0
    updated = rundir.read_run_json(run_dir)
    assert updated['verdict'] == 'accept'
    assert updated['review_seconds'] == 12
    assert updated['review_started_at'] == 'earlier'


def _export_with_container_fake(monkeypatch, repo, *, leftover_present):
    """docker_cli.run fake for cmd_export: records argvs; the `-export` container
    exists (labelled for slug1 + repo) until it is `rm -f`ed."""
    calls = []
    state = {"present": leftover_present}
    label = f"slug1\t{docker_args.repo_label(Path(repo))}".encode()

    def fake_run(argv, timeout=None):
        calls.append(list(argv))
        if argv[:1] == ["inspect"]:
            if state["present"]:
                return FakeCaptured(0, label)
            return FakeCaptured(1, b"Error: No such object: " + argv[-1].encode())
        if argv[:2] == ["rm", "-f"]:
            state["present"] = False
        return FakeCaptured(0)

    monkeypatch.setattr(runs.docker_cli, "run", fake_run)
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir",
                        lambda repo: Path(repo) / ".git" / "objects")
    monkeypatch.setattr(runs.docker_cli, "resolve_image",
                        lambda image, **kw: f"sha256:{'a' * 64}")
    monkeypatch.setattr(runs.export, "export_run",
                        lambda cfg, **kw: RunArtifacts(export_status="ok"))
    return calls


def test_cmd_export_removes_leftover_export_container_first(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    calls = _export_with_container_fake(monkeypatch, repo, leftover_present=True)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert [c for c in calls if c[:2] == ["rm", "-f"]] == [["rm", "-f", "dw-slug1-export"]]
    assert "removed leftover export container dw-slug1-export" in capsys.readouterr().err


def test_cmd_export_without_leftover_removes_nothing(tmp_path, repo, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    wt = _empty_worktree(repo, "slug1")
    _docker_run_json(tmp_path / "runs", "slug1", repo, wt)
    calls = _export_with_container_fake(monkeypatch, repo, leftover_present=False)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert not [c for c in calls if c[:1] == ["rm"]]
    assert "leftover export container" not in capsys.readouterr().err


DENIAL = {"event": "firewall_denial", "ts": "T1", "tool": "bash", "reason_code": "repo_publish",
          "reason_class": "authority"}


def test_timeline_line_firewall_denial():
    assert runs._timeline_line(DENIAL) == "T1  firewall_denial bash: repo_publish (authority)"
    assert runs._timeline_line(dict(DENIAL, reason_code="x" * 500)).endswith("bash: " + "x" * 120)


def test_md_event_lines_firewall_denial():
    assert runs._md_event_lines(DENIAL) == ["> **firewall_denial** `bash`: repo_publish (authority)", ""]


def test_firewall_denial_views_tolerate_missing_and_odd_typed_fields():
    for event in ({"event": "firewall_denial"},
                  {"event": "firewall_denial", "tool": 5, "reason_code": ["<x>"], "reason_class": None}):
        assert "firewall_denial" in runs._timeline_line(event)
        assert runs._md_event_lines(event)[0].startswith("> **firewall_denial** `")
    assert "<x>" not in runs._md_event_lines(event)[0]


def test_md_firewall_denial_keeps_a_tool_name_with_a_line_break_inside_the_callout():
    lines = runs._md_event_lines(dict(DENIAL, tool="a`\n\n# b"))
    assert "\n" not in lines[0] and lines[0].startswith("> **firewall_denial** `` a`  # b ``: ")


@pytest.mark.parametrize("field", ["worktree", "repo"])
@pytest.mark.parametrize("value", [5, ["x"], {"x": 1}], ids=["int", "list", "dict"])
def test_clean_all_skips_a_record_with_a_wrong_typed_field(tmp_path, repo, monkeypatch, capsys, field, value):
    runs_dir = tmp_path / "runs"
    monkeypatch.setattr(rundir, "RUNS_DIR", runs_dir)
    no_docker(monkeypatch)
    wt = _linked_worktree(repo, "a1")
    bad = {"status": "completed", "repo": str(repo), "worktree": str(wt),
           "branch": "dirtywork/a1", field: value}
    _write_run(runs_dir, "a1", bad)
    _write_run(runs_dir, "b2", {"status": "completed"})
    _write_run(runs_dir, "c3", {"status": "running", "host_pid": 999999999})

    assert runs.cmd_clean(_clean_args(all=True, force=True)) == 1

    out = capsys.readouterr().out
    assert "skip: 'a1': cannot clean: " in out
    assert (runs_dir / "a1").exists() and wt.exists()
    assert not (runs_dir / "b2").exists() and not (runs_dir / "c3").exists()
