# tests/conftest.py
from __future__ import annotations

import contextlib
import os
import shutil
import subprocess

import pytest

# The `docker` marker is the only thing that lets a test use a real Docker daemon
# (issue #242). While a test without it runs, keep_docker_out() below refuses to start
# a `docker` process, and `docker` is pointed at this address, where nothing listens:
# that covers a docker started in a way the refusal cannot see (a shell, a child).
NO_DOCKER_HOST = "unix:///nonexistent/dirtywork-tests-use-no-docker.sock"

_ADVICE = (
    "Fake the call (tests/fake_docker.py and tests/docker_fakes.py hold the fakes), "
    "or mark the test with @pytest.mark.docker if it needs a real daemon."
)
_REFUSED = pytest.StashKey[list]()


def _docker_available() -> bool:
    docker_bin = shutil.which("docker")
    if not docker_bin:
        return False
    try:
        result = subprocess.run([docker_bin, "version"], capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


@pytest.fixture(scope="session")
def docker_available() -> bool:
    return _docker_available()


@pytest.fixture(autouse=True)
def past_the_windows_stops():
    """Directly on Windows, let every test reach the code behind the two refusals that stay
    there (issue #96, tests/platform_helpers.py). Nothing happens on other systems."""
    if os.name != "nt":
        yield
        return
    from .platform_helpers import pass_the_windows_stops
    with pytest.MonkeyPatch.context() as monkeypatch:
        pass_the_windows_stops(monkeypatch)
        yield


def _is_docker_test(item) -> bool:
    """True only for a test that carries the `docker` marker. A parameter id or a
    name that merely contains the word does not count."""
    return item.get_closest_marker("docker") is not None


def pytest_collection_modifyitems(config, items):
    """Every test marked `docker` is skipped automatically when no daemon
    is reachable — `-m 'not live and not docker'` in addopts already
    excludes them from the default run, but running `pytest -m docker`
    explicitly (or any invocation that overrides addopts) must still not
    hang or fail hard on a machine without Docker."""
    if _docker_available():
        return
    skip_docker = pytest.mark.skip(reason="docker daemon not available")
    for item in items:
        if _is_docker_test(item):
            item.add_marker(skip_docker)


def _docker_command(args, executable=None) -> str | None:
    """The command line as text if starting it would start `docker`, else None.
    The program is `executable` when given, as it is for subprocess. Never raises:
    odd input gives None, so subprocess reports it as it always did."""
    try:
        if executable is not None:
            program = os.fspath(executable)
        elif isinstance(args, (list, tuple)):
            program = os.fspath(args[0])
        else:
            program = os.fspath(args).split()[0]
        if isinstance(program, bytes):
            program = os.fsdecode(program)
        name = os.path.basename(program.replace("\\", "/")).lower()
        if name not in ("docker", "docker.exe"):
            return None
        if isinstance(args, (list, tuple)):
            text = " ".join(os.fsdecode(a) if isinstance(a, bytes) else str(a) for a in args)
        else:
            text = os.fsdecode(os.fspath(args))
        return text if executable is None else f"{text} (executable={program})"
    except Exception:
        return None


@contextlib.contextmanager
def keep_docker_out():
    """Refuse to start a `docker` process inside the block, and point any docker that
    gets started some other way (a shell, a child) at a socket that does not exist.
    Yields the list of refused commands. Everything is put back on exit.
    The refusal is pytest.fail, a BaseException, so that code under test which
    catches Exception around a docker call cannot swallow it; its traceback shows
    which path led to docker."""
    refused: list[str] = []
    previous = subprocess.Popen.__init__

    def guarded(self, *a, **k):
        args = a[0] if a else k.get("args")
        executable = a[2] if len(a) > 2 else k.get("executable")
        command = _docker_command(args, executable)
        if command is not None:
            refused.append(command)
            pytest.fail(
                f"a test without the `docker` marker tried to start docker: {command}\n{_ADVICE}")
        return previous(self, *a, **k)

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("DOCKER_HOST", NO_DOCKER_HOST)
        mp.delenv("DOCKER_CONTEXT", raising=False)
        mp.setattr(subprocess.Popen, "__init__", guarded)
        yield refused


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item):
    """A test without the `docker` marker runs wholly inside keep_docker_out():
    its fixtures of every scope, the call and the teardown."""
    if _is_docker_test(item):
        yield
        return
    with keep_docker_out() as refused:
        item.stash[_REFUSED] = refused
        yield


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """The backstop: a refusal that the code under test swallowed (it caught
    BaseException, or it ran in another thread) still fails the phase it happened in.
    A phase that failed or was skipped anyway is left as it is."""
    outcome = yield
    refused = item.stash.get(_REFUSED, None)
    if not refused:
        return
    commands = "; ".join(refused)
    refused.clear()                       # each phase answers for its own attempts
    report = outcome.get_result()
    if report.passed:
        report.outcome = "failed"
        report.longrepr = (
            "a test without the `docker` marker tried to start docker, and the code "
            f"under test swallowed the refusal: {commands}\n{_ADVICE}"
        )
