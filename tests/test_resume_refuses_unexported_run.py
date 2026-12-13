"""Issue #238: `resume` does not start on a Docker run with no finished export."""
from __future__ import annotations

import itertools
import shutil
import subprocess

import pytest

from dirtywork import resume, rundir, runs
from dirtywork.resume import ResumeError, check_resumable, stash_dir_for
from dirtywork.sandbox import docker_cli
from dirtywork.sandbox.export import RunArtifacts
from tests.docker_fakes import FakeDocker, _fail, _ok
from tests.test_export_lock_and_index import _env
from tests.test_resume import _prior as _base_prior
from tests.test_runs import FakeCaptured, _export_args, repo  # noqa: F401

DOWN = "Cannot connect to the Docker daemon at unix:///var/run/docker.sock. Is the docker daemon running?"
EXPORT_FIRST = ("run s1 has no finished export: its work is still in docker volume dw-s1-work, not in the "
                "worktree. Run 'dirtywork runs export s1' first, then resume")
NO_DOCKER = ("run s1 has no finished export, and docker cannot be asked whether its volume dw-s1-work "
             "still exists (docker is asleep). Try again when docker answers")
NOTHING_TO_RESUME = ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so "
                     "there is nothing to resume from: the worktree holds only its .git file. "
                     "Start a new run instead")
GONE = ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so nothing of its "
        "own is left to resume. Resume run s0, which it was resumed from, if that run still exists, "
        "or start a new run")
REAL_ABSENT = b"[]\nError response from daemon: get dw-s1-work: no such volume"

STATUSES = ["n/a", "", "export_failed: too many files", None]


def _export_first_prior(tmp_path):
    return ("run s1 has no finished export: its work is still in docker volume dw-s1-work. "
            "Run 'dirtywork runs export s1' first; it keeps the worktree's present content in "
            f"{stash_dir_for(tmp_path / 'wt', 's1')}, and resume refuses until that folder is deleted "
            "(check the export before you delete it)")


def _prior(tmp_path, **over):
    """A Docker run whose worktree holds only the .git file; `over` edits run.json."""
    prior = _base_prior(tmp_path, sandbox="docker", volume="dw-s1-work", export_status="n/a")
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
    assert _refusal(prior) == GONE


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
    assert "was interrupted and left its pre-resume stash" in _refusal(_prior(tmp_path))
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
        tmp_path, monkeypatch, capsys, state, volume):
    prior = _seed(tmp_path, monkeypatch, state)
    fake = _docker(monkeypatch)

    def ask(name):
        if volume == "error":
            raise docker_cli.DockerError("docker is asleep")
        return volume == "exists"
    try:
        check_resumable(prior, volume_exists=ask)
        said = None
    except ResumeError as e:
        said = str(e)
    fake.calls.clear()
    # The volume question ends the export: nothing after it may reach real docker.
    fake.script(["volume", "inspect"], _fail(REAL_ABSENT))
    runs.cmd_export(_export_args("s1"))
    capsys.readouterr()
    got_past = any(c[0][:2] == ["volume", "inspect"] for c in fake.calls)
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


def _export_error(wt, extra):
    return (f"error: worktree {wt} is not empty (it holds more than the .git file); "
            f"the export refuses to overwrite work already on disk{extra}\n")


SENTENCES = (". Run 'slug2' has resumed this run since, so the worktree may hold that run's work. "
             "If docker volume dw-slug1-work still exists, it holds the work of 'slug1': move what is "
             "in the worktree somewhere else, leave only the .git file there, then run this command again")


@pytest.mark.parametrize("over", [{}, {"export_status": "n/a"}, {"export_status": "export_failed: x"}])
def test_export_refusal_names_the_resume_when_it_is_not_ok(tmp_path, repo, monkeypatch, capsys, over):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, resumed_by="slug2", **over)
    (wt / "by-resume.txt").write_text("x")
    calls.clear()
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _export_error(wt, SENTENCES)
    assert calls == []


def test_export_refusal_is_unchanged_when_the_export_is_ok(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, resumed_by="slug2", export_status="ok")
    (wt / "stray.txt").write_text("x")
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _export_error(wt, "")


def test_export_refusal_without_resumed_by_is_unchanged(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch)
    (wt / "stray.txt").write_text("x")
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == _export_error(wt, "")


def test_export_prints_the_old_text_for_an_absent_volume(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda argv, timeout=None: FakeCaptured(
                            1, b"[]\nError response from daemon: get dw-slug1-work: no such volume"))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == ("error: volume 'dw-slug1-work' does not exist -- nothing to export "
                                       "(it may already have been removed by 'runs clean')\n")


def test_export_says_when_docker_cannot_be_asked(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1, DOWN.encode()))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == f"error: cannot query docker: {DOWN}\n"


def test_export_with_an_empty_answer_says_it_cannot_query_docker(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, timeout=None: FakeCaptured(1, b""))
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: docker volume inspect dw-slug1-work failed\n"


def test_export_reads_a_missing_docker_binary_as_before(tmp_path, repo, monkeypatch, capsys):
    _env(tmp_path, repo, monkeypatch)

    def nobin(argv, timeout=None):
        raise FileNotFoundError("docker")
    monkeypatch.setattr(runs.docker_cli, "run", nobin)
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert capsys.readouterr().err == "error: cannot query docker: docker\n"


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
    _, run_dir, calls = _env(tmp_path, repo, monkeypatch, export_fn, wt=wt, export_status="n/a",
                             status="max_turns", **over)
    return wt, run_dir, (lambda: rundir.read_run_json(run_dir)), calls


def test_following_the_advice_for_a_pristine_run_unblocks_the_resume(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch)
    ask = lambda name: True  # noqa: E731
    with pytest.raises(ResumeError, match="Run 'dirtywork runs export slug1' first, then resume"):
        check_resumable(reload(), volume_exists=ask)
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert reload()["export_status"] == "ok"
    assert check_resumable(reload(), volume_exists=ask) is None


def test_following_the_advice_for_a_resume_needs_the_stash_deleted(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, resumed_from="slug0")
    ask = lambda name: True  # noqa: E731
    stash = stash_dir_for(wt, "slug1")
    with pytest.raises(ResumeError) as e:
        check_resumable(reload(), volume_exists=ask)
    assert str(e.value).endswith(f"keeps the worktree's present content in {stash}, and resume refuses "
                                 f"until that folder is deleted (check the export before you delete it)")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert (stash / "old.txt").read_text() == "earlier run"
    with pytest.raises(ResumeError) as e:
        check_resumable(reload(), volume_exists=ask)
    assert str(e.value).startswith("an earlier resume of this run was interrupted and left its pre-resume "
                                   f"stash at {stash}")
    shutil.rmtree(stash)
    assert check_resumable(reload(), volume_exists=ask) is None
