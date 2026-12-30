"""A run can carry a batch name (issue #110): the rule, the run's records, resume and runs."""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import pytest

from dirtywork import rundir, runs
from dirtywork.llm import LLMError
from dirtywork.sandbox import SandboxError

from .test_main import _host_repo, _install_host_harness
from .test_runs import _write_run, no_docker


@pytest.mark.parametrize("name", ["a", "7", "footer-links", "a" * 64, "0-"])
def test_valid_batch_names(name):
    assert rundir.valid_batch_name(name) is True


@pytest.mark.parametrize("name", ["", "-a", "A", "a_b", "a b", "a.b", "a/b", "a\n", "a" * 65, None, 7, ["a"]])
def test_invalid_batch_names(name):
    assert rundir.valid_batch_name(name) is False


def _run(m, repo, *extra):
    return m.main(["run", "--repo", str(repo), "--sandbox", "none", *extra, "t"])


def _records(tmp_path, capsys):
    """The stdout JSON and run.json of the one run that was made."""
    record = json.loads(next((tmp_path / "runs").rglob("run.json")).read_text())
    return json.loads(capsys.readouterr().out), record


def test_a_completed_run_records_its_batch(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    assert _run(m, _host_repo(tmp_path), "--batch", "footer-links") == 0
    out, record = _records(tmp_path, capsys)
    assert out["batch"] == record["batch"] == "footer-links"


def test_a_run_without_a_batch_says_null(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    assert _run(m, _host_repo(tmp_path)) == 0
    out, record = _records(tmp_path, capsys)
    assert out["batch"] is None and record["batch"] is None


@pytest.mark.parametrize("where, error, status", [
    ("_build_sandbox", SandboxError("no sandbox"), "sandbox_error"),
    ("Runner.run", LLMError("connection dropped"), "model_error"),
])
def test_a_run_that_fails_still_names_its_batch(tmp_path, monkeypatch, capsys, where, error, status):
    m = _install_host_harness(monkeypatch, tmp_path)

    def boom(*args, **kwargs):
        raise error

    monkeypatch.setattr(f"dirtywork.__main__.{where}", boom)
    assert _run(m, _host_repo(tmp_path), "--batch", "b1") == 1
    out, record = _records(tmp_path, capsys)
    assert out["status"] == status
    assert out["batch"] == record["batch"] == "b1"


def test_run_refuses_a_bad_name(tmp_path, capsys):
    import dirtywork.__main__ as m
    with pytest.raises(SystemExit) as refused:
        m.main(["run", "--repo", str(tmp_path), "--batch", "Bad_Name", "t"])
    assert refused.value.code == 2
    assert rundir.BATCH_NAME_RULE in capsys.readouterr().err


def test_resume_has_no_batch_flag():
    import dirtywork.__main__ as m
    with pytest.raises(SystemExit):
        m._parse_args(["resume", "slug", "--batch", "b1"])


@pytest.mark.parametrize("recorded, taken", [("b1", "b1"), ("Not Valid", None), (7, None), (None, None)])
def test_resume_takes_a_valid_name_over(tmp_path, monkeypatch, capsys, recorded, taken):
    m = _install_host_harness(monkeypatch, tmp_path)
    assert _run(m, _host_repo(tmp_path)) == 0
    first = Path(json.loads(capsys.readouterr().out)["run_dir"])
    rundir.update_run_json(first, lambda data: {**data, "batch": recorded})
    at_work, work = [], m.Runner.run

    def look(*args, **kwargs):      # what run.json says while the resumed run works
        records = [json.loads(p.read_text()) for p in (tmp_path / "runs").glob("*/run.json")]
        at_work.extend(r["batch"] for r in records if r.get("resumed_from") == first.name)
        return work(*args, **kwargs)

    monkeypatch.setattr(m.Runner, "run", look)
    assert m.main(["resume", first.name, "--feedback", "again"]) in (0, 1)
    out = json.loads(capsys.readouterr().out)
    assert out["batch"] == taken
    assert at_work == [taken]
    assert rundir.read_run_json(Path(out["run_dir"]))["batch"] == taken


def _listed(tmp_path, monkeypatch, capsys, *, batch=None, as_json=True):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    assert runs.cmd_list(argparse.Namespace(json=as_json, batch=batch)) == 0
    out = capsys.readouterr().out
    return json.loads(out) if as_json else out


def _three_runs(tmp_path):
    _write_run(tmp_path / "runs", "one", {"status": "completed", "batch": "b1"})
    _write_run(tmp_path / "runs", "two", {"status": "completed"})
    _write_run(tmp_path / "runs", "zz-broken", {}).joinpath("run.json").write_text("{")


def test_list_json_has_the_batch_of_every_row(tmp_path, monkeypatch, capsys):
    _three_runs(tmp_path)
    rows = _listed(tmp_path, monkeypatch, capsys)
    assert {row["slug"]: row["batch"] for row in rows} == {"one": "b1", "two": None, "zz-broken": None}


def test_list_ignores_a_name_that_no_run_could_have(tmp_path, monkeypatch, capsys):
    _write_run(tmp_path / "runs", "one", {"status": "completed", "batch": "Not\x1b[2J"})
    assert [row["batch"] for row in _listed(tmp_path, monkeypatch, capsys)] == [None]


def test_list_filters_before_it_asks_git(tmp_path, monkeypatch, capsys):
    _three_runs(tmp_path)
    asked = []
    monkeypatch.setattr(runs, "_worktree_present", lambda *a: asked.append(a))
    assert [row["slug"] for row in _listed(tmp_path, monkeypatch, capsys, batch="b1")] == ["one"]
    assert len(asked) == 1
    assert _listed(tmp_path, monkeypatch, capsys, batch="other") == []


def test_the_table_has_a_batch_column_only_when_a_run_has_one(tmp_path, monkeypatch, capsys):
    _three_runs(tmp_path)
    lines = _listed(tmp_path, monkeypatch, capsys, as_json=False).splitlines()
    assert lines[0].split()[-1] == "BATCH"
    assert [line.split()[-1] for line in lines[1:]] == ["b1", "-", "-"]
    (tmp_path / "runs" / "one" / "run.json").write_text("{}")
    assert "BATCH" not in _listed(tmp_path, monkeypatch, capsys, as_json=False)


def test_list_takes_repo_and_batch_together(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    for slug, repo, batch in (("one", "/a", "b1"), ("two", "/b", "b1"), ("three", "/a", "b2")):
        _write_run(tmp_path / "runs", slug, {"status": "completed", "repo": repo, "batch": batch})

    def listed(batch, as_json=True):
        assert runs.cmd_list(argparse.Namespace(json=as_json, repo="/a", batch=batch)) == 0
        return capsys.readouterr()
    assert [row["slug"] for row in json.loads(listed("b1").out)] == ["one"]
    said = f"no runs found for {os.path.realpath('/a')} in batch 'no\\x1b[2J'\n"
    assert listed("no\x1b[2J", as_json=False).out == said
    assert listed("no\x1b[2J") == ("[]\n", said)


def test_list_parser_takes_batch():
    import dirtywork.__main__ as m
    assert m._parse_args(["runs", "list", "--batch", "b1"]).batch == "b1"
    assert m._parse_args(["runs", "list"]).batch is None


@pytest.mark.parametrize("markdown, line", [(False, "batch: b1"), (True, "- **batch:** b1")])
def test_show_names_the_batch(tmp_path, monkeypatch, capsys, markdown, line):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "one", {"status": "completed", "batch": "b1"})
    assert runs.cmd_show(argparse.Namespace(slug="one", diff=False, markdown=markdown, out=None)) == 0
    assert line in capsys.readouterr().out.splitlines()
