"""SIGTERM and SIGHUP through main() (issue #211), continued from
tests/test_signals.py: during the runner loop, while the run is ending, and
main() called in-process. POSIX only. No real Docker, no model: host mode with
a scripted provider, or the fake DockerSandbox. Signals are sent with
signal.raise_signal from a faked step, except in the one real-process test,
which sends SIGTERM from outside."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import threading
from pathlib import Path

import pytest

from dirtywork import cancel
from dirtywork.__main__ import DEFAULT_MODEL
from dirtywork.llm import LLMError
from dirtywork.runner import RunResult

from .provider_doubles import patch_provider, text_body, tool_call_body
from .test_cancel import no_escape, sentinel  # noqa: F401  (fixture re-exported)
from .test_docker_lifecycle import _ScriptedHandler, _start_fake_llm_server
from .test_main import (_ScriptedClient, _docker_mode_scaffold, _host_repo,
                        _install_host_harness, _read_only_run_json)
from .test_result_file import REPO_ROOT, _real_run_argv, _real_run_env
from .test_signals import (_assert_handlers_restored, _assert_interrupted, _docker_fakes,
                           _host_argv, _signal_once, _signal_then, _start_failure, _stderr_gone)

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


def _client_that_signals(monkeypatch, m, name="SIGTERM"):
    """A scripted provider whose first reply sends the signal: the run is in
    the loop, waiting on the model, when it arrives."""
    fire = _signal_once(name)

    class Waiting(_ScriptedClient):
        def reply(self, model, messages, tools):
            fire()
            return text_body()

    patch_provider(monkeypatch, m, lambda base_url=None: Waiting(base_url))


# ---- during the loop ------------------------------------------------------

def test_sigterm_while_waiting_on_the_model_is_interrupted(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    _client_that_signals(monkeypatch, m)
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    events = _assert_interrupted(payload, rc)
    assert any(e["event"] == "run_start" for e in events)     # the loop had started
    assert isinstance(payload["turns"], int)
    _assert_handlers_restored(sentinel)


def test_sigterm_during_the_loop_leaves_no_container(tmp_path, monkeypatch, capsys, sentinel):
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch)
    _client_that_signals(monkeypatch, m)
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    events = _assert_interrupted(payload, rc)
    assert any(e["event"] == "run_start" for e in events)     # the loop had started
    assert len(made) == 1 and made[0].stopped                  # the container is torn down
    assert finalized == made                                    # exported once, before teardown
    _assert_handlers_restored(sentinel)


def test_sigterm_inside_a_tool_call_is_interrupted(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path, [tool_call_body("bash", {"command": "echo hi"})])
    repo = _host_repo(tmp_path)
    fire = _signal_once()
    real_bash = m.HostSandbox.bash

    def bash(self, command, timeout=120):
        if command == "echo hi":
            fire()
        return real_bash(self, command, timeout)

    monkeypatch.setattr(m.HostSandbox, "bash", bash)
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    _assert_interrupted(payload, rc)
    _assert_handlers_restored(sentinel)


class _BlockingChat(_ScriptedHandler):
    """The stub model server, except that a chat request reports its arrival
    and then waits: the run is provably blocked on the model when the test
    sends the signal. No sleep, no polling."""

    def do_POST(self):
        self.server.chat_seen.set()
        self.server.let_go.wait(60)
        try:
            super().do_POST()
        except OSError:
            pass                                    # the cancelled client has gone


def test_sigterm_from_outside_a_real_process_blocked_on_the_model(tmp_path):
    """Every other signal test raises the signal from Python code on the main
    thread. This one sends it from another process while `python -m dirtywork
    run` is blocked in a socket read, and reads the exit status that
    `sys.exit(main())` produced."""
    repo = _host_repo(tmp_path)
    info, result = tmp_path / "info.json", tmp_path / "result.json"
    server, _ = _start_fake_llm_server(DEFAULT_MODEL, [])
    server.chat_seen, server.let_go = threading.Event(), threading.Event()
    server.RequestHandlerClass = _BlockingChat      # looked up per request; none has arrived yet
    proc = subprocess.Popen(
        _real_run_argv(repo, server, "--run-info-file", str(info), "--result-file", str(result)),
        env=_real_run_env(tmp_path), cwd=str(REPO_ROOT),
        stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    try:
        assert server.chat_seen.wait(60), "the run never reached the model"
        assert json.loads(info.read_text())["host_pid"] == proc.pid     # there before the first turn ended
        proc.send_signal(signal.SIGTERM)
        out, err = proc.communicate(timeout=60)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.communicate()
        server.let_go.set()
        server.shutdown()
    data = json.loads(result.read_text())
    assert proc.returncode == data["exit_code"] == 1, err.decode("utf-8", "replace")[-2000:]
    assert out == data["stdout"].encode()
    payload = json.loads(out)
    assert payload["status"] == "interrupted"
    assert Path(payload["worktree"]).is_dir()
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "interrupted"


# ---- the run is ending or has ended ---------------------------------------

def test_signal_during_the_final_export_does_not_replace_the_status(
        tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "finalize", _signal_then(m.HostSandbox.finalize))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0 and payload["status"] == "completed"
    _assert_handlers_restored(sentinel)


def test_signal_after_the_run_ended_keeps_its_real_result(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.Runner, "run", lambda self, sp, t: RunResult("completed", 1, "ok", {}))
    monkeypatch.setattr(m, "_update_run_json", _signal_then(m._update_run_json))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0 and payload["status"] == "completed"
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["status"] == "completed"
    _assert_handlers_restored(sentinel)


def test_signal_while_a_failed_run_is_recorded_keeps_the_failure(tmp_path, monkeypatch, capsys, sentinel):
    # red without cancel.hold() in _execute's `except Exception`
    # (the signal would raise inside _fail_run and main() would return 143)
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    def boom(self, system_prompt, task):
        raise LLMError("connection dropped")

    monkeypatch.setattr(m.Runner, "run", boom)
    monkeypatch.setattr(m, "_update_run_json", _signal_then(m._update_run_json))
    rc = no_escape(m.main)(_host_argv(repo))
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1 and payload["status"] == "model_error"
    assert _read_only_run_json(tmp_path)["status"] == "model_error"
    _assert_handlers_restored(sentinel)


def test_ctrl_c_after_the_runner_returned_keeps_the_result_and_exports_once(
        tmp_path, monkeypatch, capsys, sentinel):
    # red without the `result is None` test in _execute's `except KeyboardInterrupt`:
    # the finished run would be recorded `interrupted` and exported a second time
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    made, finalized = _docker_fakes(m, monkeypatch)
    patch_provider(monkeypatch, m, _ScriptedClient)
    returned = []
    real_run, real_hold = m.Runner.run, cancel.hold

    def run(self, system_prompt, task):
        result = real_run(self, system_prompt, task)
        returned.append(result.status)
        return result

    def hold():
        real_hold()
        if returned == ["completed"]:                           # the first step after runner.run returned
            returned.append("ctrl-c")
            raise KeyboardInterrupt

    monkeypatch.setattr(m.Runner, "run", run)
    monkeypatch.setattr(cancel, "hold", hold)
    rc = no_escape(m.main)(["run", "--repo", str(repo), "some task"])
    payload = json.loads(capsys.readouterr().out)
    assert returned == ["completed", "ctrl-c"]
    assert rc == 0 and payload["status"] == "completed"
    assert _read_only_run_json(tmp_path)["status"] == "completed"
    assert finalized == made and made[0].stopped                # exported once, then torn down
    _assert_handlers_restored(sentinel)


def test_interrupted_is_recorded_before_stderr_is_written(tmp_path, monkeypatch, capsys, sentinel):
    # A hung-up terminal makes the stderr write fail. run.json says `interrupted`
    # by then, and the stdout JSON and the result file still go out.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context, "SIGHUP"))
    recorded = _stderr_gone(monkeypatch, tmp_path)
    result = tmp_path / "result.json"
    rc = no_escape(m.main)(_host_argv(repo, "--result-file", str(result)))
    out = capsys.readouterr().out
    _assert_interrupted(json.loads(out), rc)
    assert recorded[-1] == "interrupted"                         # recorded first, then the failed write
    assert json.loads(result.read_text()) == {"exit_code": 1, "stdout": out}
    _assert_handlers_restored(sentinel)


# ---- main() called in-process (dirtywork bench) and off the main thread ----

def test_run_once_reports_interrupted_then_hands_the_signal_on(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    payload = no_escape(m.run_once)(_host_argv(repo))
    assert payload["status"] == "interrupted"
    # bench: the case ended cleanly, and the signal still reached the handler
    # that was there before the run (by default it would end the process)
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_run_once_raises_for_a_cancel_before_a_slug_and_hands_the_signal_on(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "preflight_repo", _signal_once())
    with pytest.raises(RuntimeError, match="exit 143"):
        no_escape(m.run_once)(_host_argv(repo))
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_run_once_hands_on_a_signal_the_run_did_not_act_on(tmp_path, monkeypatch, sentinel):
    # a signal during the final export changes nothing in the run: handing it
    # on is the only way bench learns of it
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "finalize", _signal_then(m.HostSandbox.finalize))
    payload = no_escape(m.run_once)(_host_argv(repo))
    assert payload["status"] == "completed"                     # the run kept its real result
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_run_once_hands_on_a_signal_held_while_the_sandbox_failed_to_start(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.HostSandbox, "start", _start_failure("SIGTERM"))
    payload = no_escape(m.run_once)(_host_argv(repo))
    assert payload["status"] == "sandbox_error"                 # the error's outcome, not the signal's
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])


def test_a_signal_in_one_run_once_does_not_leak_into_the_next(tmp_path, monkeypatch, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "load_repo_context", _signal_then(m.load_repo_context))
    first = no_escape(m.run_once)(_host_argv(repo))
    second = no_escape(m.run_once)(_host_argv(repo))           # the sentinel swallowed the signal: go on
    assert (first["status"], second["status"]) == ("interrupted", "completed")
    _assert_handlers_restored(sentinel, seen=[signal.SIGTERM])  # handed on once, not twice


def test_a_cancel_no_phase_caught_leaves_main_as_its_exit_code(tmp_path, monkeypatch, capsys, sentinel):
    # red without the last-resort clause in main(): the few-instruction windows
    # it serves cannot be hit on purpose, so the cancel is raised in their place
    import dirtywork.__main__ as m

    def cancelled(args):
        raise cancel.RunCancelled(signal.SIGTERM)

    monkeypatch.setattr(m, "_with_result_file", cancelled)
    assert no_escape(m.main)(_host_argv(tmp_path)) == 143
    assert capsys.readouterr().out == ""
    _assert_handlers_restored(sentinel)


def test_handlers_are_installed_only_while_main_runs(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    seen = {}

    def spy(self, system_prompt, task):
        seen["handler"] = signal.getsignal(signal.SIGTERM)
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m.Runner, "run", spy)
    assert no_escape(m.main)(_host_argv(repo)) == 0
    assert seen["handler"] is not sentinel
    _assert_handlers_restored(sentinel)


def test_main_off_the_main_thread_installs_no_handlers(tmp_path, monkeypatch, capsys, sentinel):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    seen, box = {}, {}

    def spy(self, system_prompt, task):
        seen["handler"] = signal.getsignal(signal.SIGTERM)
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m.Runner, "run", spy)
    thread = threading.Thread(target=lambda: box.setdefault("rc", m.main(_host_argv(repo))))
    thread.start()
    thread.join()
    assert box == {"rc": 0}
    assert seen["handler"] is sentinel
    _assert_handlers_restored(sentinel)
