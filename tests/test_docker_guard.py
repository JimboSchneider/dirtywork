"""The guard in tests/conftest.py: a test without the `docker` marker cannot start docker.

No test here starts a real process named docker: the end-to-end cases swap in a
recorder that starts nothing before the inner run begins."""
from __future__ import annotations

import os
import pathlib
import subprocess
import sys

import pytest

from . import conftest as guard
from .conftest import NO_DOCKER_HOST, keep_docker_out

pytest_plugins = ["pytester"]

REFUSAL = "a test without the `docker` marker tried to start docker: "
SWALLOWED = "the code under test swallowed the refusal: "


@pytest.mark.parametrize("args, executable", [
    (["docker", "ps"], None),
    (["/usr/local/bin/docker", "ps"], None),
    (["C:\\Program Files\\Docker\\docker.exe", "ps"], None),
    (["DOCKER", "ps"], None),
    ("docker ps -a", None),
    (["something", "ps"], "/usr/bin/docker"),
    ([pathlib.Path("/usr/bin/docker"), "ps"], None),
    (pathlib.Path("/usr/bin/docker"), None),
    ([b"docker", b"ps"], None),
    (b"/usr/bin/docker ps", None),
    (["something"], b"/usr/bin/docker"),
])
def test_docker_command_found(args, executable):
    assert guard._docker_command(args, executable) is not None


@pytest.mark.parametrize("args, executable", [
    (["git", "status"], None),
    (["docker-compose", "up"], None),
    ("echo docker", None),
    (["/opt/docker/bin/git", "log"], None),
    (["docker", "ps"], "/usr/bin/git"),
    ([], None),
    ("", None),
    (None, None),
    ([object()], None),
    (12, None),
])
def test_docker_command_not_found(args, executable):
    assert guard._docker_command(args, executable) is None


def test_docker_command_text():
    assert guard._docker_command(["docker", "volume", "ls"]) == "docker volume ls"
    assert guard._docker_command([b"docker", b"ps"]) == "docker ps"
    assert guard._docker_command(b"docker ps -a") == "docker ps -a"
    assert guard._docker_command(["tool", "ps"], "/usr/bin/docker") == "tool ps (executable=/usr/bin/docker)"


def test_guard_refuses_docker_and_records_it(request):
    with keep_docker_out() as refused:
        with pytest.raises(pytest.fail.Exception) as info:
            subprocess.Popen(["docker", "volume", "ls"])
    assert str(info.value) == REFUSAL + "docker volume ls\n" + guard._ADVICE
    assert refused == ["docker volume ls"]
    assert request.node.stash[guard._REFUSED] == []   # the inner block refused first


def test_guard_refuses_docker_given_as_keywords():
    with keep_docker_out() as refused:
        with pytest.raises(pytest.fail.Exception):
            subprocess.Popen(args=["tool", "ps"], executable="/usr/bin/docker")
    assert refused == ["tool ps (executable=/usr/bin/docker)"]


def test_guard_refuses_docker_given_as_the_third_positional_argument():
    with keep_docker_out() as refused:
        with pytest.raises(pytest.fail.Exception):
            subprocess.Popen(["tool", "ps"], -1, "/usr/bin/docker")
    assert refused == ["tool ps (executable=/usr/bin/docker)"]


def test_guard_lets_other_processes_run():
    with keep_docker_out() as refused:
        proc = subprocess.Popen([sys.executable, "-c", "pass"])
        assert proc.wait() == 0
    assert refused == []


def test_guard_restores_everything(monkeypatch):
    monkeypatch.setenv("DOCKER_HOST", "unix:///elsewhere.sock")
    monkeypatch.setenv("DOCKER_CONTEXT", "somewhere")
    before = subprocess.Popen.__init__
    with keep_docker_out():
        assert os.environ["DOCKER_HOST"] == NO_DOCKER_HOST
        assert "DOCKER_CONTEXT" not in os.environ
        assert subprocess.Popen.__init__ is not before
    assert subprocess.Popen.__init__ is before
    assert os.environ["DOCKER_HOST"] == "unix:///elsewhere.sock"
    assert os.environ["DOCKER_CONTEXT"] == "somewhere"


def test_guard_restores_everything_when_the_block_raises():
    before = subprocess.Popen.__init__
    host = os.environ.get("DOCKER_HOST")
    with pytest.raises(RuntimeError):
        with keep_docker_out():
            raise RuntimeError("boom")
    assert subprocess.Popen.__init__ is before
    assert os.environ.get("DOCKER_HOST") == host


def test_an_unmarked_test_sees_no_docker_host():
    assert os.environ["DOCKER_HOST"] == NO_DOCKER_HOST
    assert "DOCKER_CONTEXT" not in os.environ


def _inner_run(pytester, monkeypatch, source, daemon=True):
    """Run `source` as an inner test module under the real guard hooks. Starting a
    process does nothing: the recorder replaces Popen.__init__ first. Returns the
    result and the list of command lines the recorder saw."""
    seen = []
    monkeypatch.setattr(subprocess.Popen, "__init__", lambda self, args, *a, **k: seen.append(args))
    monkeypatch.setattr(guard, "_docker_available", lambda: daemon)
    pytester.makeconftest("from tests.conftest import *\n")
    pytester.makepyfile(source)
    return pytester.runpytest_inprocess("-p", "no:cacheprovider"), seen


def test_inner_unmarked_test_that_starts_docker_fails(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess

        def test_x():
            subprocess.Popen(["docker", "ps"])
    """)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*" + REFUSAL + "docker ps*"])
    assert seen == []


def test_inner_marked_test_may_start_docker(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess
        import pytest

        @pytest.mark.docker
        def test_x():
            subprocess.Popen(["docker", "ps"])
    """)
    result.assert_outcomes(passed=1)
    assert seen == [["docker", "ps"]]


def test_inner_swallowed_refusal_still_fails(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess

        def test_x():
            try:
                subprocess.Popen(["docker", "ps"])
            except BaseException:
                pass
    """)
    result.assert_outcomes(failed=1)
    result.stdout.fnmatch_lines(["*" + SWALLOWED + "docker ps*"])
    assert seen == []


def test_inner_swallowed_refusal_in_a_fixture_fails_that_phase(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess
        import pytest

        def swallow():
            try:
                subprocess.Popen(["docker", "ps"])
            except BaseException:
                pass

        @pytest.fixture
        def in_setup():
            swallow()

        @pytest.fixture
        def in_teardown():
            yield
            swallow()

        def test_setup(in_setup):
            pass

        def test_teardown(in_teardown):
            pass
    """)
    result.assert_outcomes(passed=1, errors=2)   # test_teardown's own call passed
    result.stdout.fnmatch_lines(["*ERROR at setup of test_setup*", "*" + SWALLOWED + "docker ps*",
                                 "*ERROR at teardown of test_teardown*", "*" + SWALLOWED + "docker ps*"])
    assert seen == []


def test_inner_fixture_of_a_wider_scope_is_refused_too(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import subprocess
        import pytest

        @pytest.fixture(scope="module")
        def listing():
            subprocess.Popen(["docker", "volume", "ls"])

        def test_x(listing):
            pass
    """)
    result.assert_outcomes(errors=1)
    result.stdout.fnmatch_lines(["*" + REFUSAL + "docker volume ls*"])
    assert seen == []


def test_inner_marker_skips_without_a_daemon_but_a_parameter_id_does_not(pytester, monkeypatch):
    result, seen = _inner_run(pytester, monkeypatch, """
        import pytest

        @pytest.mark.docker
        def test_marked():
            pass

        @pytest.mark.parametrize("context", ["host", "docker"])
        def test_param(context):
            pass
    """, daemon=False)
    result.assert_outcomes(passed=2, skipped=1)
    assert seen == []
