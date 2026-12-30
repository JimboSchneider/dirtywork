"""Small helpers that several test files need (no test_ prefix: imported, never collected)."""
from __future__ import annotations

import json
import signal
import subprocess
import time

import pytest


# A worker's shell writes down its id, which says that it works, and waits for the file `go`
# that the test creates beside the repo.
WAIT_FOR_GO = "echo $$ > working; while [ ! -e ../../../go ]; do sleep 0.05; done"


def git(repo, *args) -> str:
    """What `git` says in `repo`; it fails loudly."""
    return subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t",
                           *args], capture_output=True, text=True, check=True).stdout.strip()


def wait_until(ready, details=lambda: ""):
    """Poll until `ready()`; after a minute, fail with what `details()` says."""
    deadline = time.monotonic() + 60
    while not ready():
        if time.monotonic() > deadline:
            raise AssertionError("timed out: " + details())
        time.sleep(0.05)


def send_json(handler, data) -> None:
    """A stand-in model server's reply."""
    body = json.dumps(data).encode()
    handler.send_response(200)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Content-Length", str(len(body)))
    handler.end_headers()
    handler.wfile.write(body)


@pytest.fixture
def ctrl_c():
    """Send SIGINT, with Python's own handler installed for the test: a background start or a
    test runner may have SIGINT ignored, and a child process would inherit that."""
    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    yield lambda *_args, **_kwargs: signal.raise_signal(signal.SIGINT)
    signal.signal(signal.SIGINT, previous)
