"""Which keys a brief may set (issue #110). A briefs file can come from someone else, so
every flag of `run` is closed to it until it is put on the list."""
from __future__ import annotations

import pytest

import dirtywork.__main__ as m
from dirtywork import batch_plan

from .test_batch_plan import _args, _parsed, _refusal, repo       # noqa: F401  (a fixture)

# Named one by one, so that a new flag of `run` fails here until someone decides about it.
REFUSED = ("allow_commit", "allow_network", "base_url", "batch", "cpus", "gitdir_size",
           "home_size", "image", "keep_volume", "max_patch_mb", "max_worktree_files",
           "max_worktree_mb", "memory", "min_free_mb", "provider", "repo", "result_file",
           "run_info_file", "sandbox", "tmp_size")


def test_the_keys_that_a_brief_may_set():
    assert batch_plan.BRIEF_KEYS == (
        "model", "reasoning_effort", "temperature", "context_window", "max_tokens",
        "branch_from", "max_turns", "timeout", "stall_turns", "stuck_repeats", "verify",
        "verify_rounds", "verify_timeout")


def test_every_flag_of_run_is_allowed_or_refused():
    decided = [*batch_plan.BRIEF_KEYS, *REFUSED, "task_file"]      # task_file is the task itself
    assert sorted(decided) == sorted(m.run_flags())


@pytest.mark.parametrize("key", REFUSED)
def test_a_refused_key_stops_the_batch(tmp_path, repo, key):     # noqa: F811
    message = _refusal(tmp_path, repo, [{"task": "a"}, {"task": "b", key: "none"}])
    assert f"brief 2: '{key}' cannot be set by a brief" in message


def test_without_a_sandbox_only_the_command_line_gives_verify(tmp_path, repo):     # noqa: F811
    briefs = [{"task": "a"}, {"task": "b", "verify": "true"}]
    assert _refusal(tmp_path, repo, briefs) == (
        "brief 2: 'verify' cannot be set by a brief with --sandbox none")
    plan = batch_plan.prepare(_args(tmp_path, repo, briefs[:1], "--verify", "true"))
    assert _parsed(plan.jobs[0]).verify == "true"


def test_in_docker_a_brief_may_give_verify(tmp_path, repo, monkeypatch):     # noqa: F811
    monkeypatch.setattr(m, "_docker_preflight_or_fail", lambda *a: None)
    plan = batch_plan.prepare(_args(tmp_path, repo, [{"task": "a", "verify": "true"}],
                                    "--sandbox", "docker"))
    assert _parsed(plan.jobs[0]).verify == "true"
