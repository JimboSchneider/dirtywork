"""launch.py: a `run` as a process of its own, and how it ended (issue #110).
Real children in host mode against the stand-in model server, with a private
HOME; tests/test_launch_outcome.py has the rules on hand-written files."""
from __future__ import annotations

import contextlib
import json
import os
import signal
import stat
import subprocess
import sys
from pathlib import Path

import pytest

from dirtywork import launch
from dirtywork.__main__ import DEFAULT_MODEL

from .provider_doubles import tool_call_body
from .shared_helpers import WAIT_FOR_GO, wait_until
from .test_docker_lifecycle import _start_fake_llm_server
from .test_main import _host_repo

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

# The run stays at work until the test is over.
BUSY = [tool_call_body("bash", {"command": WAIT_FOR_GO})]


@pytest.fixture
def repo(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))       # the child's runs folder
    return _host_repo(tmp_path)


@contextlib.contextmanager
def _started(tmp_path, repo, responses=(), task=("t",)):
    """A launched run against a server that gives `responses`, then "done"."""
    server, _ = _start_fake_llm_server(DEFAULT_MODEL, list(responses))
    folder = tmp_path / "launch"
    folder.mkdir()
    url = f"http://127.0.0.1:{server.server_address[1]}/v1"
    run = launch.start(["run", "--repo", str(repo), "--sandbox", "none", "--base-url", url, *task],
                       folder)
    try:
        yield run, folder
    finally:
        (tmp_path / "go").write_text("")
        run.stop()
        _wait_until(lambda: not run.running(), folder)
        server.shutdown()


def _wait_until(ready, folder):
    wait_until(ready, lambda: (folder / launch.STDERR_FILE).read_text()[-2000:])


def _outcome(run, folder):
    _wait_until(lambda: not run.running(), folder)
    return run.outcome()


def _wait_for_worker(repo, folder) -> int:
    def pids():
        return [p.read_text() for p in repo.glob(".worktrees/*/working")]

    _wait_until(lambda: any(text.endswith("\n") for text in pids()), folder)
    return int(pids()[0])


def test_a_completed_run(tmp_path, repo):
    with _started(tmp_path, repo, task=("--", "-t")) as (run, folder):
        outcome = _outcome(run, folder)
    assert (outcome.status, outcome.exit_code, outcome.error) == ("completed", 0, None)
    assert outcome.fields["status"] == "completed" and outcome.fields["final_message"] == "done"
    assert str(outcome.run_dir) == outcome.fields["run_dir"]
    assert outcome.run_dir.parent == tmp_path / "home" / ".dirtywork" / "runs"
    assert json.loads((folder / launch.RUN_INFO_FILE).read_text())["run_dir"] == str(outcome.run_dir)
    assert stat.S_IMODE((folder / launch.STDERR_FILE).stat().st_mode) == 0o600


def test_a_refused_run(tmp_path, repo):
    with _started(tmp_path, tmp_path / "no-repo") as (run, folder):
        outcome = _outcome(run, folder)
        with pytest.raises(OSError):        # a folder holds one launch
            launch.start(["run", "t"], folder)
    assert (outcome.status, outcome.exit_code, outcome.run_dir) == (None, 2, None)
    assert outcome.fields == {} and "no-repo" in outcome.error
    assert not outcome.error.startswith("error:")


def test_a_run_reads_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(launch, "_BOOT", "import os, sys; sys.stderr.write(str("
                        "os.path.samestat(os.fstat(0), os.stat(os.devnull))))")
    read, write = os.pipe()         # our own stdin may be /dev/null already
    before = os.dup(0)
    os.dup2(read, 0)
    try:
        run = launch.start(["run"], tmp_path)
    finally:
        os.dup2(before, 0)
        for fd in (before, read, write):
            os.close(fd)
    _outcome(run, tmp_path)
    assert (tmp_path / launch.STDERR_FILE).read_text() == "True"


def test_stop_while_the_worker_works(tmp_path, repo):
    with _started(tmp_path, repo, BUSY) as (run, folder):
        _wait_for_worker(repo, folder)
        assert run.running()
        # A session of its own: a Ctrl-C in the terminal reaches only who started it.
        pid = json.loads((folder / launch.RUN_INFO_FILE).read_text())["host_pid"]
        assert os.getsid(pid) == pid
        with pytest.raises(RuntimeError):
            run.outcome()
        run.stop()
        run.stop()
        outcome = _outcome(run, folder)
    assert (outcome.status, outcome.exit_code) == ("interrupted", 1)
    assert outcome.fields["status"] == "interrupted"


def test_a_killed_run_has_the_status_of_its_record(tmp_path, repo):
    with _started(tmp_path, repo, BUSY) as (run, folder):
        shell = _wait_for_worker(repo, folder)
        os.kill(json.loads((folder / launch.RUN_INFO_FILE).read_text())["host_pid"], signal.SIGKILL)
        try:
            outcome = _outcome(run, folder)
        finally:
            os.kill(shell, signal.SIGKILL)        # nobody is left to end it
    assert (outcome.status, outcome.exit_code) == ("interrupted", 137)
    assert outcome.fields["status"] == "running"
    assert outcome.error == "the run left no result: the process was killed by SIGKILL"


def test_the_child_runs_this_package_from_inside_another_one(tmp_path, repo, monkeypatch):
    other = tmp_path / "other"
    (other / "dirtywork").mkdir(parents=True)
    (other / "dirtywork" / "__init__.py").write_text("")
    (other / "dirtywork" / "__main__.py").write_text("raise SystemExit('the wrong package')\n")
    (other / "json.py").write_text("raise SystemExit('not the standard library')\n")
    # A relative entry of PYTHONPATH would put the folder on the child's path all the same.
    monkeypatch.setenv("PYTHONPATH", os.pathsep.join(
        p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if os.path.isabs(p)))
    monkeypatch.chdir(other)
    with _started(tmp_path, repo) as (run, folder):
        outcome = _outcome(run, folder)
    assert outcome.status == "completed", outcome.error


def test_nothing_beside_the_package_shadows_the_standard_library(tmp_path, repo, monkeypatch):
    home = tmp_path / "installed"
    home.mkdir()
    (home / "dirtywork").symlink_to(Path(launch.__file__).parent)
    (home / "json.py").write_text("raise SystemExit('not the standard library')\n")
    monkeypatch.setattr(launch, "_PACKAGE_HOME", str(home))
    with _started(tmp_path, repo) as (run, folder):
        outcome = _outcome(run, folder)
    assert outcome.status == "completed", outcome.error


# A run with a helper in its own process group, which writes down a SIGTERM that reaches it.
_HELPER = """
import pathlib, signal, sys, time
folder = pathlib.Path(sys.argv[1])
signal.signal(signal.SIGTERM, lambda *a: (folder / "signalled").write_text(""))
(folder / "ready").write_text("")
while not (folder / "go").exists():
    time.sleep(0.02)
(folder / "over").write_text("")
"""
_RUN = ("import subprocess, sys, time; "
        "subprocess.Popen([sys.executable, '-c', sys.argv[1], sys.argv[2]]); time.sleep(60)")


def test_stop_signals_the_run_and_not_its_helpers(tmp_path):
    process = subprocess.Popen([sys.executable, "-c", _RUN, _HELPER, str(tmp_path)],
                               start_new_session=True)
    run = launch.Launch(process, tmp_path)
    try:
        wait_until((tmp_path / "ready").exists)
        run.stop()
        assert process.wait(timeout=10) == -signal.SIGTERM
    finally:
        process.kill()
        (tmp_path / "go").write_text("")
    wait_until((tmp_path / "over").exists)
    assert not (tmp_path / "signalled").exists()
