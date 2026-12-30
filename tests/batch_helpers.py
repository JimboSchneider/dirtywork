"""A real `dirtywork batch` for the tests (no test_ prefix: imported, never collected): host
sandbox, private HOME, and a stand-in model server that answers several requests at once. What
the worker does is written in its task."""
from __future__ import annotations

import contextlib
import http.server
import json
import os
import shlex
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from .provider_doubles import DEFAULT_MODEL, text_body, tool_call_body
from .test_docker_lifecycle import _spawn_env
from .shared_helpers import WAIT_FOR_GO, send_json, wait_until
from .test_main import _host_repo

# A task "SH: cmd" makes the worker run cmd once and then finish.
SHELL = "SH: "
# A task "LOOP: cmd" makes the worker say something and run cmd, on every turn.
LOOP = "LOOP: "
# The worker's shell says that it works and then waits for `release`.
WAIT = SHELL + WAIT_FOR_GO


class _Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        self.server.gets.append(self.path)
        if len(self.server.gets) > self.server.free:
            self.server.listed.wait(30)
        send_json(self, {"data": [{"id": DEFAULT_MODEL}]})

    def do_POST(self):
        request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        messages = request["messages"]
        task = next(m["content"] for m in messages if m["role"] == "user")
        if task.startswith(SHELL) and not any(m["role"] == "tool" for m in messages):
            send_json(self, tool_call_body("bash", {"command": task[len(SHELL):]}))
        elif task.startswith(LOOP):
            body = tool_call_body("bash", {"command": task[len(LOOP):]})
            body["choices"][0]["message"]["content"] = "I try again"
            send_json(self, body)
        else:
            send_json(self, text_body())


class Batch:
    """A repo, a HOME and a model server; `start` runs the real command on them."""

    def __init__(self, tmp_path, server):
        self.tmp_path, self.server = tmp_path, server
        self.url = f"http://127.0.0.1:{server.server_address[1]}/v1"
        self.listed = server.listed   # cleared: the server holds back its model lists
        self.gets = server.gets       # one entry for each time a model list was asked for
        self.repo = _host_repo(tmp_path)
        self.home = tmp_path / "home"
        self.home.mkdir()
        self.folder = self.home / ".dirtywork" / "batches" / "links"
        self.process = None
        self.path_first = []      # folders whose programs the batch and its runs find first
        self.held = []            # each HeldGit, released when the test is over

    def start(self, entries, *flags, repo=None, cwd=None, **streams):
        """`streams` replace the files that stdout and stderr go to."""
        briefs = self.tmp_path / "briefs.json"
        briefs.write_text(json.dumps([e if isinstance(e, dict) else {"task": e}
                                      for e in entries]))
        argv = [sys.executable, "-P", "-m", "dirtywork", "batch", str(briefs), "--name", "links",
                "--repo", str(repo or self.repo), "--sandbox", "none", "--base-url", self.url]
        env = _spawn_env(self.home)
        env["PYTHONPATH"] = str(Path(__file__).resolve().parent.parent)
        env["PATH"] = os.pathsep.join([*self.path_first, env["PATH"]])
        # A session of its own, so that a test's SIGINT reaches only the batch.
        with open(self.tmp_path / "out", "w") as out, open(self.tmp_path / "err", "w") as err:
            self.process = subprocess.Popen(
                [*argv, *flags], env=env, cwd=cwd, start_new_session=True, text=True,
                **{"stdout": out, "stderr": err, **streams})
        return self

    def stderr(self) -> str:
        return (self.tmp_path / "err").read_text()

    def wait(self):
        """(exit code, report or None, stderr)."""
        code = self.process.wait(timeout=60)
        out = (self.tmp_path / "out").read_text()
        return code, json.loads(out) if out else None, self.stderr()

    def run(self, entries, *flags, **kwargs):
        return self.start(entries, *flags, **kwargs).wait()

    def until(self, ready):
        wait_until(ready, lambda: self.stderr()[-2000:])

    def workers(self) -> list:
        """The worktrees in which a worker's shell has said that it works."""
        return [p.parent for p in self.repo.glob(".worktrees/*/working")]

    def release(self):
        (self.tmp_path / "go").write_text("")

    def records(self) -> list:
        runs = self.home / ".dirtywork" / "runs"
        return [json.loads(p.read_text()) for p in sorted(runs.glob("*/run.json"))]


class HeldGit:
    """A `git` that waits before the command that holds `words`, until the test releases it."""

    def __init__(self, folder: Path, words: str):
        self.folder = folder
        folder.mkdir()
        at, go = shlex.quote(str(folder / "reached")), shlex.quote(str(folder / "go"))
        script = folder / "git"
        script.write_text(
            f'#!/bin/sh\ncase "$*" in *{shlex.quote(words)}*) : > {at}; '
            f'while [ ! -e {go} ]; do sleep 0.05; done;; esac\n'
            f'exec {shlex.quote(shutil.which("git"))} "$@"\n')
        script.chmod(0o755)

    def reached(self) -> bool:
        return (self.folder / "reached").exists()

    def release(self):
        (self.folder / "go").write_text("")


def hold_git(batch: Batch, words: str) -> HeldGit:
    held = HeldGit(batch.tmp_path / "held", words)
    batch.path_first.append(str(held.folder))
    batch.held.append(held)
    return held


@contextlib.contextmanager
def batch_on_stub(tmp_path):
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    server.listed = threading.Event()
    server.listed.set()
    server.gets = []
    server.free = 0               # so many model lists are given although they are held back
    threading.Thread(target=server.serve_forever, daemon=True).start()
    batch = Batch(tmp_path, server)
    try:
        yield batch
    finally:
        batch.release()
        for held in batch.held:
            held.release()
        server.listed.set()
        if batch.process is not None and batch.process.poll() is None:
            batch.process.kill()
            batch.process.wait()
        server.shutdown()


@pytest.fixture
def batch(tmp_path):
    with batch_on_stub(tmp_path) as made:
        yield made
