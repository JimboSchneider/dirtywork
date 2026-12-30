"""An OSError in the checks of a batch is a refusal, never a traceback (issue #110)."""
from __future__ import annotations

import errno

import pytest

import dirtywork.__main__ as m
from dirtywork import rundir, workspace

from .test_batch_plan import _refusal, repo                      # noqa: F401  (a fixture)


def test_a_number_of_400_digits(tmp_path, repo):                 # noqa: F811
    message = _refusal(tmp_path, repo, [{"task": "a", "max_tokens": 10 ** 400}])
    assert message.startswith("brief 1: ")


def test_a_start_point_too_long_for_a_command_line(tmp_path, repo):  # noqa: F811
    message = _refusal(tmp_path, repo, [{"task": "a"}, {"task": "b", "branch_from": "a" * 2_000_000}])
    assert message.startswith("brief 2: ")


@pytest.mark.parametrize("where", [(rundir, "batch_name_taken"), (workspace, "preflight_repo"),
                                   (m, "_docker_preflight_or_fail")], ids=lambda w: w[1])
def test_no_process_left_for_a_check_of_the_whole_batch(tmp_path, repo, monkeypatch, where):  # noqa: F811
    def fail(*a):
        raise BlockingIOError(errno.EAGAIN, "Resource temporarily unavailable")

    monkeypatch.setattr(*where, fail)
    message = _refusal(tmp_path, repo, [{"task": "a"}], "--sandbox", "docker")
    assert "Resource temporarily unavailable" in message
