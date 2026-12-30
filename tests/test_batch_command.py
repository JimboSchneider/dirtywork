"""`dirtywork batch` from end to end: the order of the work and the report (issue #110)."""
from __future__ import annotations

import json
import os
import stat

import pytest

from dirtywork import batch as batch_module
from dirtywork import batch_plan, launch

from .batch_helpers import SHELL, WAIT, batch                     # noqa: F401  (a fixture)
from .shared_helpers import git

pytestmark = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def test_the_report_in_the_order_of_the_briefs(batch):
    code, report, err = batch.run(
        ["first line\nsecond", SHELL + "echo x > new.txt", {"task": "third", "verify_rounds": 0}],
        "--verify", "test ! -e new.txt", "--verify-rounds", "0")
    assert code == 1, err
    assert (report["schema_version"], report["batch"]) == (1, "links")
    assert report["repo"] == str(batch.repo) and report["batch_dir"] == str(batch.folder)
    assert report["counts"] == {"completed": 2, "verify_failed": 1}
    one, two, three = report["runs"]
    assert [r["brief"] for r in report["runs"]] == [1, 2, 3]
    assert (one["task"], one["message"], one["error"], one["exit_code"]) == (
        "first line", "done", None, 0)
    assert two["files_changed"] == ["new.txt"] and two["turns"] == 2
    assert (two["status"], two["verify_passed"], two["exit_code"]) == ("verify_failed", False, 1)
    assert (three["status"], three["verify_passed"]) == ("completed", True)
    assert one["branch"] == "dirtywork/" + one["slug"] and one["base_commit"]
    assert json.loads(open(one["result_file"]).read())["exit_code"] == 0
    assert json.loads((batch.folder / "report.json").read_text()) == report
    assert "brief 1 started" in err and "brief 2 verify_failed (" in err
    assert [record["batch"] for record in batch.records()] == ["links"] * 3
    task = batch.folder / "1" / "task.md"
    assert task.read_text() == "first line\nsecond"
    assert [stat.S_IMODE(p.stat().st_mode) for p in (batch.folder, task.parent, task)] == [
        0o700, 0o700, 0o600]


def test_all_completed_is_exit_0(batch):
    code, report, err = batch.run(["a"])
    assert (code, report["counts"]) == (0, {"completed": 1}), err


def test_no_more_than_jobs_at_a_time_and_one_start_commit(batch):
    head = git(batch.repo, "rev-parse", "HEAD")
    batch.start([WAIT, WAIT, WAIT], "--jobs", "2")
    batch.until(lambda: len(batch.workers()) == 2)
    assert "brief 3 started" not in batch.stderr()
    git(batch.repo, "commit", "--allow-empty", "-m", "meanwhile")    # the repo moves on
    batch.release()
    code, report, err = batch.wait()
    assert code == 0, err
    assert [run["base_commit"] for run in report["runs"]] == [head] * 3


def test_a_stdout_that_is_gone_is_no_traceback(batch):
    read, write = os.pipe()
    os.close(read)
    try:
        batch.start(["a"], stdout=write)
    finally:
        os.close(write)
    batch.process.wait(timeout=60)
    assert "Traceback" not in batch.stderr(), batch.stderr()
    assert (batch.folder / "report.json").exists()


def test_a_refused_batch_leaves_nothing(batch):
    code, report, err = batch.run(["a", {"task": "b", "sand": "none"}])
    assert (code, report) == (2, None)
    assert "error: brief 2: unknown key 'sand'" in err
    assert not batch.folder.exists() and not batch.records()
    assert not (batch.repo / ".worktrees").exists()


def test_a_run_without_a_result_file(batch):
    batch.start([WAIT, "b"], "--jobs", "1")
    batch.until(batch.workers)
    os.kill(batch.records()[0]["host_pid"], 9)
    code, report, err = batch.wait()
    one, two = report["runs"]
    assert (code, two["status"]) == (1, "completed"), err
    assert (one["status"], one["exit_code"], one["result_file"]) == ("interrupted", 137, None)
    assert "left no result" in one["error"] and one["slug"] and one["base_commit"]


def test_a_run_that_cannot_start_does_not_stop_the_others(batch):
    """The task file of brief 2 goes away, so `run` refuses brief 2."""
    batch.start([WAIT, "b", "c"], "--jobs", "1")
    batch.until(batch.workers)
    (batch.folder / "2" / "task.md").unlink()
    batch.release()
    code, report, err = batch.wait()
    one, two, three = report["runs"]
    assert (code, one["status"], three["status"]) == (1, "completed", "completed"), err
    assert (two["status"], two["exit_code"], two["slug"]) == ("failed_to_start", 2, None)
    assert "cannot read task file" in two["error"]


def test_a_process_that_cannot_be_started(tmp_path, monkeypatch):
    def fail(argv, folder):
        raise OSError("no processes left")

    monkeypatch.setattr(launch, "start", fail)
    plan = batch_plan.Plan("links", tmp_path, tmp_path, [batch_plan.Job(1, "t", "m", ["run"])], [])
    ended = batch_module._work(plan, 4)
    assert (ended[1].status, ended[1].error) == ("failed_to_start", "no processes left")


def test_the_runs_use_the_package_of_the_batch(batch, tmp_path):
    other = tmp_path / "elsewhere" / "dirtywork"
    other.mkdir(parents=True)
    (other / "__init__.py").write_text("")
    (other / "__main__.py").write_text("raise SystemExit(9)\n")
    code, report, err = batch.run(["a"], cwd=str(other.parent))
    assert code == 0, err
