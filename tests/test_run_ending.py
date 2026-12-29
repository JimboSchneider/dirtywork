"""The order in which a run ends: run.json has the end before the container and
the volume are removed, on every path, and the one JSON object follows."""
from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from dirtywork.llm import LLMError
from dirtywork.runner import RunResult
from dirtywork.sandbox import SandboxError

from .ending_doubles import docker_run, is_container_rm, is_volume_rm, run_json


def _watch(tmp_path, capsys, where):
    """An `at` hook that notes, at each call `where` accepts, the record and
    what is on stdout by then."""
    seen, out = [], []

    def at(argv, calls):
        if where(argv, calls):
            out.append(capsys.readouterr().out)
            seen.append((run_json(tmp_path), "".join(out)))

    return at, seen, out


def _stop_calls(argv, calls):
    """The two clean-up calls of stop(). finalize() removes the container once
    before, so stop()'s own `rm -f` is the second."""
    return is_volume_rm(argv) or (is_container_rm(argv) and sum(map(is_container_rm, calls)) == 2)


def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")


def test_the_end_is_recorded_before_the_clean_up(tmp_path, monkeypatch, capsys):
    at, seen, _ = _watch(tmp_path, capsys, _stop_calls)
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    assert m.main(argv) == 0
    assert [(d["status"], d["export_status"], bool(d["ended"])) for d, _ in seen] == [("completed", "ok", True)] * 2


def test_a_failed_run_ends_in_the_same_order(tmp_path, monkeypatch, capsys):
    at, seen, out = _watch(tmp_path, capsys, lambda argv, calls: is_volume_rm(argv))
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    monkeypatch.setattr(m.Runner, "run", _boom)
    assert m.main(argv) == 1
    assert [(d["status"], text) for d, text in seen] == [("model_error", "")]
    assert json.loads("".join(out) + capsys.readouterr().out)["status"] == "model_error"


def test_a_setup_failure_ends_in_the_same_order(tmp_path, monkeypatch, capsys):
    at, seen, out = _watch(tmp_path, capsys, lambda argv, calls: is_container_rm(argv))

    def start():
        raise SandboxError("the container did not start")

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at, start=start)
    assert m.main(argv) == 1
    assert [(d["status"], Path(d["worktree"]).exists(), text) for d, text in seen] == [("sandbox_error", False, "")]
    assert json.loads("".join(out) + capsys.readouterr().out)["status"] == "sandbox_error"


@pytest.mark.parametrize("result", [RunResult("completed", 1, "done", {}),
                                    RunResult("max_turns", 3, "", {}), None],
                         ids=["completed", "max_turns", "failed"])
def test_run_json_and_the_result_agree(tmp_path, monkeypatch, capsys, result):
    m, argv, _ = docker_run(tmp_path, monkeypatch)
    monkeypatch.setattr(m.Runner, "run", _boom if result is None else lambda *a: result)
    m.main(argv)
    payload, data = json.loads(capsys.readouterr().out), run_json(tmp_path)
    shared = set(payload) & set(data)
    assert "status" in shared
    assert {k: payload[k] for k in shared} == {k: data[k] for k in shared}


@pytest.mark.parametrize("where", ["worker", "ending"])
def test_an_exception_that_gets_out_still_stops_the_sandbox(tmp_path, monkeypatch, capsys, where):
    def escapes(*_args, **_kwargs):
        raise SystemExit("gets out")

    m, argv, calls = docker_run(tmp_path, monkeypatch)
    monkeypatch.setattr(m.Runner, "run", escapes if where == "worker" else _boom)
    if where == "ending":
        monkeypatch.setattr(m, "_fail_run", escapes)
    with pytest.raises(SystemExit, match="gets out"):
        m.main(argv)
    data = run_json(tmp_path)
    assert calls.count(["rm", "-f", data["container"]]) == 1
    assert f"docker volume {data['volume']} kept: the export did not finish." in capsys.readouterr().err
    assert not any(map(is_volume_rm, calls))


def test_the_run_writes_nothing_into_its_folder_after_the_record(tmp_path, monkeypatch, capsys):
    def at(argv, calls):
        if is_volume_rm(argv):
            shutil.rmtree(tmp_path / "runs")

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    assert m.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    assert not (tmp_path / "runs").exists()


def test_a_record_that_cannot_be_written_still_ends_with_a_result_and_a_clean_up(tmp_path, monkeypatch, capsys):
    m, argv, calls = docker_run(tmp_path, monkeypatch)

    def full_disk(*_args, **_kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(m, "update_run_json", full_disk)
    assert m.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    assert any(map(is_volume_rm, calls)) and sum(map(is_container_rm, calls)) == 2
