"""Issue #238: `resume` does not start on a Docker run with no finished export."""
from __future__ import annotations

import itertools
import subprocess
from types import SimpleNamespace

import pytest

from dirtywork import __main__ as main
from dirtywork import resume, rundir, runs
from dirtywork.resume import ResumeError, check_resumable, load_prior_run, stash_dir_for
from dirtywork.sandbox import docker_cli
from dirtywork.sandbox.export import RunArtifacts
from tests.docker_fakes import FakeDocker, _fail, _ok
from tests.test_clean_keeps_unexported_volume import export_goes_on
from tests.test_export_finishes_interrupted_resume import _day
from tests.test_export_lock_and_index import _env
from tests.test_resume import _prior as _base_prior
from tests.test_runs import FakeCaptured, _docker_run_json, _export_args, repo  # noqa: F401

DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"


HEAD = "run s1 has no finished export: its work may still be in docker volume dw-s1-work"
EXPORT_FIRST = f"{HEAD}, not in the worktree. Run 'dirtywork runs export s1' first, then resume"
NO_DOCKER = ("run s1 has no finished export, and docker cannot be asked whether its volume dw-s1-work "
             "still exists (docker is asleep). Try again when docker answers")
NOTHING_TO_RESUME = ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so "
                     "there is nothing to resume from: the worktree holds only its .git file. "
                     "Start a new run instead")
REAL_ABSENT = b"[]\nError response from daemon: get dw-s1-work: no such volume"

STATUSES = ["n/a", "", "export_failed: too many files", None]


def _export_first_prior(tmp_path):
    return (f"{HEAD}. Run 'dirtywork runs export s1' first: it moves what is in the worktree now to "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}. Compare that folder with the export, then move it to a "
            f"place you keep, outside {tmp_path}, before you resume")


def _gone(tmp_path):
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so it cannot be "
            f"exported. Do not delete what is in worktree {tmp_path / 'wt'}: it may be the only full copy of a "
            "run's work. To go on from it, resume run s0, which s1 was resumed from, if that run still exists, "
            "or start a new run with --branch-from @s1")


def _prior(tmp_path, **over):
    """A Docker run whose worktree holds only the .git file; `over` edits run.json."""
    prior = _base_prior(tmp_path, sandbox="docker", volume="dw-s1-work", export_status="n/a",
                        run_dir=str(tmp_path / "runs" / "s1"))
    prior.update(over)
    return {k: v for k, v in prior.items() if v is not None or k in ("volume", "worktree")}


def _docker(monkeypatch, answer=None):
    """A fake docker whose `volume inspect` says exists (None), absent or `answer`."""
    fake = FakeDocker()
    fake.script(["volume", "inspect"], answer or _ok(b"[]"))
    monkeypatch.setattr(docker_cli, "run", fake.run)
    return fake


def _absent():
    return _fail(b"Error: No such volume: dw-s1-work")


def _fill(tmp_path):
    (tmp_path / "wt" / "old.txt").write_text("already there")


def _refusal(prior, **kw):
    with pytest.raises(ResumeError) as e:
        check_resumable(prior, **kw)
    return str(e.value)


@pytest.mark.parametrize("status", STATUSES)
def test_live_volume_is_refused(tmp_path, monkeypatch, status):
    fake = _docker(monkeypatch)
    assert _refusal(_prior(tmp_path, export_status=status)) == EXPORT_FIRST
    assert fake.calls == [(["volume", "inspect", "dw-s1-work"], docker_cli.T_QUERY, None)]


def test_live_volume_of_a_resume_with_content_is_refused(tmp_path, monkeypatch):
    _docker(monkeypatch)
    prior = _prior(tmp_path, resumed_from="s0")
    _fill(tmp_path)
    assert _refusal(prior) == _export_first_prior(tmp_path)


@pytest.mark.parametrize("status", STATUSES)
def test_no_volume_and_a_pristine_worktree_is_refused(tmp_path, monkeypatch, status):
    _docker(monkeypatch, _fail(REAL_ABSENT))
    assert _refusal(_prior(tmp_path, export_status=status)) == NOTHING_TO_RESUME


@pytest.mark.parametrize("status", STATUSES)
def test_no_volume_and_a_prior_export_in_the_worktree_is_refused(tmp_path, monkeypatch, status):
    _docker(monkeypatch, _fail(REAL_ABSENT))
    prior = _prior(tmp_path, resumed_from="s0", export_status=status)
    _fill(tmp_path)
    assert _refusal(prior) == _gone(tmp_path)


def test_a_raised_exception_means_docker_cannot_be_asked(tmp_path):
    def asleep(volume):
        raise docker_cli.DockerError("docker is asleep")
    assert _refusal(_prior(tmp_path), volume_exists=asleep) == NO_DOCKER


def test_a_stopped_daemon_is_never_read_as_a_missing_volume(tmp_path, monkeypatch):
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode()))
    expected = NO_DOCKER.replace("docker is asleep", DOWN)
    assert _refusal(_prior(tmp_path)) == expected
    assert "does not exist" not in expected
    prior = _prior(tmp_path, resumed_from="s0")
    _fill(tmp_path)
    assert _refusal(prior) == expected


def test_the_default_question_is_looked_up_when_called(tmp_path, monkeypatch):
    monkeypatch.setattr(docker_cli, "volume_exists", lambda name: name == "dw-s1-work")
    assert _refusal(_prior(tmp_path)) == EXPORT_FIRST


def test_an_unreadable_worktree_is_a_resume_error(tmp_path, monkeypatch):
    def boom(run, slug):
        raise OSError("denied")
    monkeypatch.setattr(resume, "export_worktree_state", boom)
    assert _refusal(_prior(tmp_path)) == f"cannot read worktree {tmp_path / 'wt'}: denied"


def test_late_window_is_accepted_and_docker_is_not_asked(tmp_path, monkeypatch):
    fake = _docker(monkeypatch)
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert check_resumable(prior) is None
    assert fake.calls == []


@pytest.mark.parametrize("over", [{"export_status": "ok"}, {"volume": None, "sandbox": "none"},
                                  {"volume": ""}])
def test_exported_and_host_mode_runs_do_not_list_the_worktree_or_ask_docker(tmp_path, monkeypatch, over):
    fake = _docker(monkeypatch)

    def never(run, slug):
        raise AssertionError("the worktree must not be listed")
    monkeypatch.setattr(resume, "export_worktree_state", never)
    assert check_resumable(_prior(tmp_path, **over)) is None
    assert fake.calls == []


def test_the_stash_refusal_of_the_preflight_still_comes_first(tmp_path, monkeypatch):
    fake = _docker(monkeypatch)
    stash_dir_for(tmp_path / "wt", "s9").mkdir()
    assert _refusal(_prior(tmp_path)).startswith("pre-resume stash with earlier content of ")
    assert fake.calls == []


def _seed(tmp_path, monkeypatch, state):
    """run.json of run s1 in the runs folder (for cmd_export) and the same dict (for check_resumable)."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    extra = {"resumed_from": "s0"} if state in ("prior", "stash-blocked") else {}
    prior = _prior(tmp_path, **extra)
    if state != "pristine":
        _fill(tmp_path)
    if state == "stash-blocked":
        stash_dir_for(tmp_path / "wt", "s1").mkdir()
    run_dir = tmp_path / "runs" / "s1"
    run_dir.mkdir(parents=True)
    rundir.write_run_json(run_dir, prior)
    return prior


@pytest.mark.parametrize("state,volume", list(itertools.product(
    ["pristine", "prior", "occupied", "stash-blocked"], ["exists", "absent", "error"])))
def test_export_first_is_only_said_when_the_real_export_gets_past_the_worktree(
        tmp_path, monkeypatch, state, volume):
    prior = _seed(tmp_path, monkeypatch, state)
    _docker(monkeypatch)

    def ask(name):
        if volume == "error":
            raise docker_cli.DockerError("docker is asleep")
        return volume == "exists"
    try:
        check_resumable(prior, volume_exists=ask)
        said = None
    except ResumeError as e:
        said = str(e)
    got_past = export_goes_on("s1", monkeypatch)
    export_first = {"pristine": EXPORT_FIRST, "prior": _export_first_prior(tmp_path)}.get(state)
    if said in (EXPORT_FIRST, _export_first_prior(tmp_path)):
        assert got_past
    if state in ("occupied", "stash-blocked"):
        assert said not in (EXPORT_FIRST, _export_first_prior(tmp_path)) and not got_past
    else:
        assert got_past
        assert (said == export_first) == (volume == "exists")


def test_volume_exists_answers_exists_absent_and_cannot_ask(monkeypatch):
    fake = _docker(monkeypatch)
    assert docker_cli.volume_exists("v") is True
    assert fake.calls == [(["volume", "inspect", "v"], docker_cli.T_QUERY, None)]
    _docker(monkeypatch, _fail(b"[]\nError response from daemon: get v: no such volume\n"))
    assert docker_cli.volume_exists("v") is False
    _docker(monkeypatch, _fail(b"Error: No such volume: v"))
    assert docker_cli.volume_exists("v") is False
    _docker(monkeypatch, _fail(DOWN.encode()))
    with pytest.raises(docker_cli.DockerError) as e:
        docker_cli.volume_exists("v")
    assert str(e.value) == DOWN


def test_volume_exists_carries_the_error_line_not_the_empty_list(monkeypatch):
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode() + b"\n\n"))
    with pytest.raises(docker_cli.DockerError) as e:
        docker_cli.volume_exists("v")
    assert str(e.value) == DOWN


@pytest.mark.parametrize("output", [b"", b"\n  \n", b"[]", b"[]\n[]\n"])
def test_volume_exists_with_no_output_names_the_command(monkeypatch, output):
    _docker(monkeypatch, _fail(output))
    with pytest.raises(docker_cli.DockerError) as e:
        docker_cli.volume_exists("v")
    assert str(e.value) == "docker volume inspect v failed"


def test_volume_exists_lets_the_exception_of_run_through(monkeypatch):
    def broken(argv, **kw):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(docker_cli, "run", broken)
    with pytest.raises(FileNotFoundError):
        docker_cli.volume_exists("v")


def _real_worktree(repo, slug):
    """A linked worktree of the repo (its only commit is empty, so it holds only the .git file)."""
    wt = repo / ".worktrees" / f"dw-{slug}"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-q", "-b", f"dirtywork/{slug}", str(wt),
                    "HEAD"], check=True)
    return wt


def _export_then_reload(tmp_path, repo, monkeypatch, **over):
    def export_fn(cfg, *, worktree, **kw):
        (worktree / "new.txt").write_text("exported")
        return RunArtifacts(export_status="ok")
    wt = _real_worktree(repo, "slug1")
    if over.get("resumed_from"):
        (wt / "old.txt").write_text("earlier run")
    over = {"branch": "dirtywork/slug1", "task": "t", "model": "m", **over}
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch, export_fn, wt=wt, export_status="n/a",
                             status="max_turns", **over)
    return wt, run_dir, (lambda: load_prior_run(run_dir)), calls


def test_following_the_advice_for_a_pristine_run_unblocks_the_resume(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch)
    ask = lambda name: True  # noqa: E731
    with pytest.raises(ResumeError, match="Run 'dirtywork runs export slug1' first, then resume"):
        check_resumable(reload(), volume_exists=ask)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert reload()["export_status"] == "ok"
    assert check_resumable(reload(), volume_exists=ask) is None


def test_following_the_advice_for_a_resume_ends_with_both_copies_kept(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, resumed_from="slug0")
    stash, kept = stash_dir_for(wt, "slug1"), tmp_path / "kept"
    with pytest.raises(ResumeError) as e:
        check_resumable(reload())
    assert str(e.value).endswith(f"it moves what is in the worktree now to {stash}. Compare that folder with "
                                 f"the export, then move it to a place you keep, outside {wt.parent}, before "
                                 f"you resume")
    assert runs.cmd_export(_export_args("slug1")) == 0
    with pytest.raises(ResumeError, match="pre-resume stash with earlier content"):
        check_resumable(reload())
    stash.rename(kept)
    assert check_resumable(reload()) is None
    assert (kept / "old.txt").read_text() == "earlier run" and (wt / "new.txt").read_text() == "exported"


def test_the_advice_without_a_volume_leads_on(tmp_path, repo, monkeypatch):
    """slug0's export finished but was not recorded, slug1 resumed it and failed; both volumes are gone."""
    wt, run_dir, reload, calls = _export_then_reload(
        tmp_path, repo, monkeypatch, resumed_from="slug0", started=_day(2),
        volume_reply=FakeCaptured(1, REAL_ABSENT))
    slug0 = _docker_run_json(tmp_path / "runs", "slug0", repo, wt, started=_day(1), resumed_by="slug1",
                             branch="dirtywork/slug1", task="t", model="m")
    with pytest.raises(ResumeError) as e:
        check_resumable(reload())
    assert "resume run slug0, which slug1 was resumed from" in str(e.value)
    assert check_resumable(load_prior_run(slug0)) is None  # and not "resume slug1 instead"
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
    monkeypatch.setattr(main, "RUNS_DIR", tmp_path / "runs")
    assert main._resolve_branch_from(SimpleNamespace(branch_from="@slug1")) == ("dirtywork/slug1", "slug1")
    show = subprocess.run(["git", "-C", str(repo), "show", "dirtywork/slug1:old.txt"], capture_output=True)
    assert show.stdout == b"earlier run"
