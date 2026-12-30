"""batch_plan.py: the checks of a batch and the runs it would start; it creates nothing."""
from __future__ import annotations

import argparse
import json

import pytest

import dirtywork.__main__ as m
from dirtywork import batch_plan, rundir

from .provider_doubles import DEFAULT_MODEL, DictProvider, patch_provider
from .shared_helpers import git
from .test_main import _host_repo

OTHER_MODEL = "other/model"


class _Server(DictProvider):
    default_models = (DEFAULT_MODEL, OTHER_MODEL)
    asked = []

    def list_models(self):
        self.asked.append(self.base_url)
        return super().list_models()


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "BATCHES_DIR", tmp_path / "batches")
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(_Server, "asked", [])
    patch_provider(monkeypatch, m, _Server)
    return _host_repo(tmp_path)


def _args(tmp_path, repo, entries, *flags, folder=None):
    briefs = (folder or tmp_path) / "briefs.json"
    briefs.write_text(json.dumps(entries))
    parser = argparse.ArgumentParser()
    m._add_batch_command(parser)
    return parser.parse_args([str(briefs), "--repo", str(repo), "--sandbox", "none",
                              "--name", "links", *flags])


def _refusal(tmp_path, repo, entries, *flags) -> str:
    with pytest.raises(batch_plan.Refused) as e:
        batch_plan.prepare(_args(tmp_path, repo, entries, *flags))
    assert not (tmp_path / "batches").exists()
    assert not (repo / ".worktrees").exists()
    return str(e.value)


def _parsed(job):
    return m.parse_run(job.argv[1:])


def test_the_command_line_of_each_brief(tmp_path, repo):
    entries = [{"task": "a"}, {"task": "b", "max_turns": 3, "model": DEFAULT_MODEL},
               {"task": "c"}, {"task": "d"}]
    plan = batch_plan.prepare(_args(
        tmp_path, repo, entries, "--model", DEFAULT_MODEL, "--model", OTHER_MODEL,
        "--verify=-x", "--max-turns", "9", "--allow-network"))
    assert [(j.number, j.task, j.model) for j in plan.jobs] == [
        (1, "a", DEFAULT_MODEL), (2, "b", DEFAULT_MODEL), (3, "c", OTHER_MODEL),
        (4, "d", DEFAULT_MODEL)]      # a brief with a model of its own takes no turn
    first, second = _parsed(plan.jobs[0]), _parsed(plan.jobs[1])
    assert (first.max_turns, second.max_turns, first.verify) == (9, 3, "-x")
    assert first.allow_network and first.sandbox == "none" and first.batch == "links"
    assert first.task_file == str(plan.job_folder(1) / "task.md")
    assert first.branch_from == git(repo, "rev-parse", "HEAD")
    assert "--timeout" not in " ".join(plan.jobs[0].argv)     # a default is left to `run`
    assert len(_Server.asked) == 2        # once for each model, not for each brief
    assert not plan.folder.exists()


def test_every_bad_brief_is_named_and_equal_problems_share_a_line(tmp_path, repo):
    entries = [{"task": "a", "model": "no/such"}, {"task": "b", "max_turns": "many"},
               {"task": "c", "model": "no/such"}, {"task": "d", "sand": "none"},
               {"task": "e", "branch_from": "nowhere"}, {"task": "f", "allow_network": 1},
               {"task": "g", "branch_from": "@unknown"}]
    message = _refusal(tmp_path, repo, entries)
    assert "briefs 1, 3: model 'no/such' not loaded" in message
    assert "brief 2: argument --max-turns: invalid int value" in message
    assert "brief 4: unknown key 'sand'" in message
    assert "brief 5: --branch-from 'nowhere' names no commit" in message
    assert "brief 6: 'allow_network' cannot be set by a brief" in message
    assert "brief 7: unknown run 'unknown'" in message


@pytest.mark.parametrize("flags,words", [
    (("--allow-commit", "--sandbox", "docker"), "requires --sandbox none"),
    (("--context-window", "100"), "--max-tokens"),
    (("--branch-from=-x",), "must not start with '-'"),
])
def test_a_refusal_of_run_is_a_refusal_of_the_batch(tmp_path, repo, flags, words):
    assert words in _refusal(tmp_path, repo, [{"task": "a"}], *flags)


def test_a_taken_name_and_a_bad_repo(tmp_path, repo):
    assert "not a git repository" in _refusal(tmp_path, tmp_path, [{"task": "a"}])
    (tmp_path / "runs" / "old").mkdir(parents=True)
    (tmp_path / "runs" / "old" / "run.json").write_text('{"batch": "links"}')
    assert "already exists" in _refusal(tmp_path, repo, [{"task": "a"}])


def test_jobs_0_is_refused(tmp_path, repo, capsys):
    with pytest.raises(SystemExit):
        _args(tmp_path, repo, [{"task": "a"}], "--jobs", "0")
    assert "argument --jobs" in capsys.readouterr().err


def test_without_a_usable_repo_only_the_flags_are_checked(tmp_path, repo):
    with pytest.raises(batch_plan.Refused) as e:
        batch_plan.prepare(_args(tmp_path, tmp_path, [{"task": "a", "model": "no/such"},
                                                      {"task": "b", "max_turns": "many"}]))
    where, flags = e.value.problems
    assert "not a git repository" in where and flags.startswith("brief 2: argument --max-turns")
    assert _Server.asked == []


def test_docker_and_the_image_are_checked_once(tmp_path, repo, monkeypatch):
    checked = []
    monkeypatch.setattr(m, "_docker_preflight_or_fail", lambda *a: checked.append(a))
    batch_plan.prepare(_args(tmp_path, repo, [{"task": "a"}, {"task": "b"}],
                             "--sandbox", "docker"))
    assert checked == [(repo.resolve(), m.DEFAULT_IMAGE)]


def test_a_made_name_is_valid(tmp_path, repo):
    args = _args(tmp_path, repo, [{"task": "a"}])
    args.name = None
    assert rundir.valid_batch_name(batch_plan.prepare(args).name)


@pytest.mark.parametrize("bad,words", [("repo", "not a git repository"),
                                       ("name", "already exists")])
def test_what_stops_the_whole_batch_does_not_hide_the_briefs(tmp_path, repo, bad, words):
    if bad == "name":
        (tmp_path / "batches" / "links").mkdir(parents=True)
    briefs = [{"task": "1", "max_turns": "many"}, {"task": "2", "sand": "none"}]
    with pytest.raises(batch_plan.Refused) as e:
        batch_plan.prepare(_args(tmp_path, tmp_path if bad == "repo" else repo, briefs))
    first, second, third = e.value.problems
    assert words in first and "brief 1: argument --max-turns" in second
    assert "brief 2: unknown key 'sand'" in third


def test_a_named_start_point_becomes_its_commit_and_is_looked_up_once(tmp_path, repo,
                                                                      monkeypatch):
    git(repo, "branch", "side")
    looked, check = [], m._check_branch_from
    monkeypatch.setattr(m, "_check_branch_from", lambda args: (looked.append(1), check(args))[1])
    plan = batch_plan.prepare(_args(tmp_path, repo, [{"task": "a"}, {"task": "b"}],
                                    "--branch-from", "side"))
    head = git(repo, "rev-parse", "side")
    assert [_parsed(job).branch_from for job in plan.jobs] == [head, head]
    assert len(looked) == 1


def test_a_server_that_refuses_is_asked_once(tmp_path, repo):
    _refusal(tmp_path, repo, [{"task": "a", "model": "no/such"},
                              {"task": "b", "model": "no/such"}])
    assert len(_Server.asked) == 1


@pytest.mark.parametrize("key,value", [("context_window", 100), ("max_tokens", 10_000_000)])
def test_a_brief_s_own_sizes_are_checked(tmp_path, repo, key, value):
    message = _refusal(tmp_path, repo, [{"task": "a"}, {"task": "b", key: value}],
                       "--context-window", "200000")
    assert message.startswith("brief 2: ") and "--max-tokens" in message


@pytest.mark.parametrize("entry,words", [
    ({"x\n\x1b[2J": 1}, "unknown key"),
    ({"branch_from": "@x\nerror: \x1b[2J"}, "invalid run slug"),
])
def test_a_problem_is_one_safe_line(tmp_path, repo, entry, words):
    message = _refusal(tmp_path, repo, [{"task": "a", **entry}])
    assert message.startswith(f"brief 1: {words}")
    assert "\n" not in message and "\x1b" not in message


def test_the_advice_to_load_a_model_can_be_pasted(tmp_path, repo):
    message = _refusal(tmp_path, repo, [{"task": "a", "model": "no/such; rm -r x"}])
    assert message.endswith("Load it with: lms load 'no/such; rm -r x'")
