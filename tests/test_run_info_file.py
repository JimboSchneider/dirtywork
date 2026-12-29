"""--run-info-file: the run's identity on disk once run.json exists (issue #211)."""
from __future__ import annotations

import json
import os
from pathlib import Path

from dirtywork.runner import RunResult

from .test_main import _first_run, _host_repo, _install_host_harness
from .test_rundir import _assert_atomic_renames, _spy_os_replace

KEYS = {"slug", "run_dir", "transcript", "worktree", "branch", "host_pid"}


def _spy_first_turn(monkeypatch, m, info_path):
    """Stand in for the worker loop and record four moments: what run.json
    said when the info file was written, how the file reached its path,
    whether it was there when the sandbox was built, and what a launcher
    could read when the first model turn would start."""
    seen = {"replaced": _spy_os_replace(monkeypatch)}
    real_write = m._write_run_info
    real_sandbox = m._build_sandbox

    def write_and_note(path, ctx, *, run_dir, transcript_path):
        record = Path(run_dir) / "run.json"
        seen["status_at_write"] = json.loads(record.read_text())["status"] if record.exists() else None
        return real_write(path, ctx, run_dir=run_dir, transcript_path=transcript_path)

    def sandbox_and_note(*args, **kwargs):
        seen["info_at_sandbox"] = Path(info_path).exists()
        return real_sandbox(*args, **kwargs)

    def fake_run(self, system_prompt, task):
        seen["info"] = json.loads(Path(info_path).read_text())
        seen["run_json"] = json.loads((Path(seen["info"]["run_dir"]) / "run.json").read_text())
        seen["siblings"] = sorted(p.name for p in Path(info_path).parent.iterdir())
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m, "_write_run_info", write_and_note)
    monkeypatch.setattr(m, "_build_sandbox", sandbox_and_note)
    monkeypatch.setattr(m.Runner, "run", fake_run)
    return seen


def _assert_identity(seen, payload, info_path):
    info = seen["info"]
    assert set(info) == KEYS
    assert seen["status_at_write"] == "running"            # run.json existed first (issue #211: "once run.json exists")
    assert seen["info_at_sandbox"] is True                 # and the file was there before the sandbox was built
    assert info["host_pid"] == os.getpid() == seen["run_json"]["host_pid"]
    assert seen["run_json"]["status"] == "running"
    assert info["slug"] == seen["run_json"]["slug"] == Path(payload["run_dir"]).name
    for key in ("run_dir", "transcript", "worktree", "branch"):
        assert info[key] == payload[key]
    _assert_atomic_renames(seen["replaced"], info_path)   # written through the one atomic writer
    assert seen["siblings"] == ["run-info.json"]          # and no temporary file left beside it


def _launch_dir(tmp_path):
    launch = tmp_path / "launch"
    launch.mkdir()
    return launch / "run-info.json"


def test_run_info_file_is_written_before_the_first_model_turn_on_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    info = _launch_dir(tmp_path)
    seen = _spy_first_turn(monkeypatch, m, info)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--run-info-file", str(info), "t"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0, payload
    _assert_identity(seen, payload, info)


def test_run_info_file_is_written_before_the_first_model_turn_on_resume(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    info = _launch_dir(tmp_path)
    seen = _spy_first_turn(monkeypatch, m, info)
    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going",
                 "--run-info-file", str(info)])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0, payload
    _assert_identity(seen, payload, info)
    assert seen["info"]["slug"] != Path(first["run_dir"]).name
    assert seen["info"]["worktree"] == first["worktree"]
    assert seen["info"]["branch"] == first["branch"]


def test_no_run_info_file_without_the_flag(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def must_not_run(*args, **kwargs):
        raise AssertionError("_write_run_info called without --run-info-file")

    monkeypatch.setattr(m, "_write_run_info", must_not_run)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0


def test_unwritable_run_info_file_fails_the_run_with_its_json(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    info = tmp_path / "no-such-dir" / "run-info.json"
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--run-info-file", str(info), "t"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert payload["status"] == "model_error"
    assert payload["final_message"].startswith(f"cannot write --run-info-file {info}: ")
    assert "unexpected error" not in payload["final_message"] and "No such file" in payload["final_message"]
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "model_error"
    assert Path(payload["worktree"]).is_dir()
    assert not info.exists()
