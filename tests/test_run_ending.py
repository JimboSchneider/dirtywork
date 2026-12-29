"""How a run ends, whatever its path."""
from __future__ import annotations

import json

import pytest

from dirtywork.llm import LLMError
from dirtywork.runner import RunResult

from .ending_doubles import docker_run, is_volume_rm, run_json


def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")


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
