"""Shared doubles for tests that stub dirtywork.sandbox.docker_cli.run."""
from __future__ import annotations

from dirtywork.sandbox import docker_cli


class FakeCaptured:
    """Stand-in for dirtywork.procs.Captured (returncode, output, truncated, timed_out);
    callers under test read only returncode/output, the other two default to False."""

    def __init__(self, returncode, output=b"", truncated=False, timed_out=False):
        self.returncode = returncode
        self.output = output
        self.truncated = truncated
        self.timed_out = timed_out


def no_docker(monkeypatch) -> None:
    """Every docker_cli.run call answers returncode 1 with no output, as a docker
    command that failed does. For a test that reaches a Docker query it is not about."""
    monkeypatch.setattr(docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1))
