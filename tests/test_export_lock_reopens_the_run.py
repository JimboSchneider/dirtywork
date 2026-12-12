"""M1-W6 commit 2, round 2: run.json is read again once the export lock is held."""
from __future__ import annotations

import contextlib

from dirtywork import rundir, runs
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401


def _rewriting_lock(monkeypatch, write):
    @contextlib.contextmanager
    def lock(run_dir):
        write(run_dir)  # what another export, which held the lock before us, may have done to run.json
        yield

    monkeypatch.setattr(rundir, "export_lock", lock)


def test_export_locked_gets_the_run_json_read_after_the_lock_was_taken(tmp_path, repo, monkeypatch):
    _, run_dir, _ = _env(tmp_path, repo, monkeypatch)
    _rewriting_lock(monkeypatch, lambda d: rundir.update_run_json(d, lambda data: {**data, "export_status": "ok", "marker": 1}))
    seen = []
    monkeypatch.setattr(runs, "_export_locked", lambda args, d, data, progress: (seen.append((d, data)), 0)[1])
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert len(seen) == 1
    assert seen[0][0] == run_dir
    assert seen[0][1]["marker"] == 1 and seen[0][1]["export_status"] == "ok"


def test_unreadable_run_json_after_the_lock_is_reported_and_nothing_runs(tmp_path, repo, monkeypatch, capsys):
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch)
    _rewriting_lock(monkeypatch, lambda d: (d / "run.json").write_text("[]"))
    ran = []
    monkeypatch.setattr(runs, "_export_locked", lambda *a: ran.append(1) or 0)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert "error: run.json for 'slug1' is not a JSON object" in capsys.readouterr().err
    assert ran == [] and calls == []
