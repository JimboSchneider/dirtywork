"""The checks and the flags of `run` as parts that stand alone (issue #110)."""
from __future__ import annotations

import argparse
import json

import pytest

from dirtywork.workspace import resolve_commit

from .provider_doubles import text_body, tool_call_body
from .shared_helpers import git
from .test_main import _host_repo, _install_host_harness


@pytest.mark.parametrize("ref", ["HEAD", "side", "v1", "full", "short"])
def test_resolve_commit_gives_the_full_id(tmp_path, ref):
    repo = _host_repo(tmp_path)
    head = git(repo, "rev-parse", "HEAD")
    git(repo, "branch", "side")
    git(repo, "tag", "-a", "v1", "-m", "an annotated tag")
    assert resolve_commit(repo, {"full": head, "short": head[:8]}.get(ref, ref)) == head


@pytest.mark.parametrize("ref", ["nope", "", "-", "--all", "-q", "b" * 40, "HEAD^{tree}"])
def test_resolve_commit_gives_none_for_what_names_no_commit(tmp_path, ref):
    assert resolve_commit(_host_repo(tmp_path), ref) is None


def _parsed(repo, *extra):
    import dirtywork.__main__ as m
    return m._parse_args(["run", "--repo", str(repo), "--sandbox", "none", *extra, "t"])


def test_preflight_returns_the_client_and_window_and_creates_nothing(tmp_path, monkeypatch):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    args = _parsed(repo, "--context-window", "20000")
    client, window, source = m._preflight(args, repo)
    assert m.DEFAULT_MODEL in client.list_models()
    assert (window, source) == (20000, "flag")
    assert args.allow_commit is False
    assert not (tmp_path / "runs").exists() and not (repo / ".worktrees").exists()


def test_preflight_looks_at_the_repo_before_the_model(tmp_path, monkeypatch):
    m = _install_host_harness(monkeypatch, tmp_path)
    args = _parsed(tmp_path / "nowhere", "--model", "no/such")
    with pytest.raises(m.PreflightFailure, match="is not a directory"):
        m._preflight(args, tmp_path / "nowhere")


def test_check_branch_from_passes_an_ordinary_ref_through():
    import dirtywork.__main__ as m
    assert m._check_branch_from(argparse.Namespace(branch_from="main")) == ("main", None, None)
    assert m._check_branch_from(argparse.Namespace(branch_from=None)) == (None, None, None)


def test_check_branch_from_looks_and_makes_no_snapshot(tmp_path, monkeypatch, capsys):
    loop = [tool_call_body("write_file", {"path": "new.txt", "content": "x\n"}), text_body()]
    m = _install_host_harness(monkeypatch, tmp_path, loop)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    first = json.loads(capsys.readouterr().out)
    slug = next((tmp_path / "runs").iterdir()).name
    args = argparse.Namespace(branch_from=f"@{slug}")
    branch, run, dirty = m._check_branch_from(args)
    assert (branch, run, str(dirty)) == (first["branch"], slug, first["worktree"])
    assert git(repo, "rev-parse", branch) == first["base_commit"]


RUN_ARGV = ["--repo", "/x", "--verify=-x", "--max-turns=3", "--batch=b1", "--task-file=f"]


def test_parse_run_reads_what_the_command_line_reads():
    import dirtywork.__main__ as m
    expected = vars(m._parse_args(["run", *RUN_ARGV]))
    expected.pop("cmd")
    assert vars(m.parse_run(RUN_ARGV)) == expected


@pytest.mark.parametrize("argv, said", [
    (["t"], "--repo"),
    (["--repo", "/x", "--max-turns", "many", "t"], "--max-turns"),
    (["--repo", "/x", "--sandbox", "vm", "t"], "--sandbox"),
    (["--repo", "/x", "--sand", "none", "t"], "--sand"),
    (["--repo", "/x", "--batch", "Bad", "t"], "batch name"),
    (["--repo", "/x", "--help", "t"], "--help"),
])
def test_parse_run_raises_in_place_of_exiting(argv, said, capsys):
    import dirtywork.__main__ as m
    with pytest.raises(ValueError, match=said):
        m.parse_run(argv)
    assert capsys.readouterr() == ("", "")


def test_run_flags_names_every_flag_of_run():
    import dirtywork.__main__ as m
    flags = m.run_flags()
    assert set(flags) == set(vars(m.parse_run(["--repo", "/x", "t"]))) - {"task"}
    assert flags["max_turns"].option_strings == ["--max-turns"]
    assert flags["allow_network"].nargs == 0
