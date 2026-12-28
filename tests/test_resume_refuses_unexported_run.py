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
from tests.test_export_finishes_interrupted_resume import LATER_RUNS, _day, _move_out, move_out_text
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
            f"{stash_dir_for(tmp_path / 'wt', 's1')}. Then run resume again: it says what to do with that folder")


OCCUPIED = (f"{HEAD}, and the worktree may hold only a part of it. Either move everything except the .git file "
            "out of the worktree to a place you keep (do not delete it), run 'dirtywork runs export s1' and then "
            "resume; or, if you have checked that all of the work is in the worktree, remove the volume with "
            "'docker volume rm dw-s1-work' and then resume. If docker says that the volume is in use, first remove "
            "the leftover containers with 'docker rm -f dw-s1 dw-s1-export'")


def _gone_later(later):
    return ("run s1 has no finished export and its docker volume dw-s1-work does not exist, so its work cannot "
            f"be exported; going on from the files in the worktree, which may be the work of run {later}")


def _export_first_later(later):
    return (f"{HEAD}, and the files in the worktree may be the work of run {later}. Run 'dirtywork runs "
            f"export s1' first: it says what to move out of the worktree")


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
    def boom(*args):
        raise OSError("denied")
    for step in ("later_run_in_worktree", "export_worktree_state"):
        with monkeypatch.context() as m:
            m.setattr(resume, step, boom)
            assert _refusal(_prior(tmp_path)) == f"cannot check worktree {tmp_path / 'wt'}: denied"


def test_a_first_run_with_files_and_a_live_volume_is_refused(tmp_path, monkeypatch):
    _docker(monkeypatch)
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert _refusal(prior) == OCCUPIED


def test_a_first_run_with_files_and_no_volume_is_accepted_without_a_notice(tmp_path, monkeypatch):
    _docker(monkeypatch, _fail(REAL_ABSENT))
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert check_resumable(prior) is None


def test_a_first_run_with_files_is_refused_when_docker_does_not_answer(tmp_path, monkeypatch):
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode()))
    prior = _prior(tmp_path)
    _fill(tmp_path)
    assert _refusal(prior) == NO_DOCKER.replace("docker is asleep", DOWN)


def test_a_missing_docker_program_is_a_resume_error(tmp_path, monkeypatch):
    def nobin(argv, **kw):
        raise FileNotFoundError("no docker program")
    monkeypatch.setattr(docker_cli, "run", nobin)
    assert _refusal(_prior(tmp_path)) == NO_DOCKER.replace("docker is asleep", "no docker program")


@pytest.mark.parametrize("over", [{"export_status": "ok"}, {"volume": None, "sandbox": "none"},
                                  {"volume": ""}])
def test_exported_and_host_mode_runs_do_not_list_the_worktree_or_ask_docker(tmp_path, monkeypatch, over):
    fake = _docker(monkeypatch)

    def never(*args):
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
    extra = {"resumed_from": "s0"} if state in ("prior", "stash-blocked", "later-run") else {}
    prior = _prior(tmp_path, **extra)
    if state in ("later-run", "pristine-later"):
        _docker_run_json(tmp_path / "runs", "s2", tmp_path / "repo", tmp_path / "wt", started=_day(2))
    if not state.startswith("pristine"):
        _fill(tmp_path)
    if state == "stash-blocked":
        stash_dir_for(tmp_path / "wt", "s1").mkdir()
    run_dir = tmp_path / "runs" / "s1"
    run_dir.mkdir(parents=True)
    rundir.write_run_json(run_dir, prior)
    return prior


@pytest.mark.parametrize("state,volume", list(itertools.product(
    ["pristine", "pristine-later", "prior", "occupied", "stash-blocked", "later-run"],
    ["exists", "absent", "error"])))
def test_resume_says_export_first_exactly_when_the_real_export_goes_on(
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
    assert (said in (EXPORT_FIRST, _export_first_prior(tmp_path))) == (
        volume == "exists" and export_goes_on("s1", monkeypatch))
    assert (said == _export_first_later("s2")) == (volume == "exists" and state == "later-run")


@pytest.mark.parametrize("own,others,later", LATER_RUNS.values(), ids=LATER_RUNS)
def test_a_later_run_in_the_worktree(tmp_path, monkeypatch, own, others, later):
    prior = _prior(tmp_path, started=_day(2), **own)
    for slug, day, over in others:
        _docker_run_json(tmp_path / "runs", slug, tmp_path / "repo", tmp_path / "wt", started=_day(day), **over)
    _fill(tmp_path)
    _docker(monkeypatch)
    assert _refusal(prior) == _export_first_later(later)
    _docker(monkeypatch, _fail(b"[]\n" + DOWN.encode()))
    assert _refusal(prior) == NO_DOCKER.replace("docker is asleep", DOWN)
    # Without a volume there is nothing to export: the resume goes on from the files that are there, and says so.
    _docker(monkeypatch, _fail(REAL_ABSENT))
    assert check_resumable(prior) == _gone_later(later)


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
    assert str(e.value).endswith(f"it moves what is in the worktree now to {stash}. Then run resume again: "
                                 f"it says what to do with that folder")
    assert runs.cmd_export(_export_args("slug1")) == 0
    with pytest.raises(ResumeError, match="pre-resume stash with earlier content"):
        check_resumable(reload())
    stash.rename(kept)
    assert check_resumable(reload()) is None
    assert (kept / "old.txt").read_text() == "earlier run" and (wt / "new.txt").read_text() == "exported"


def test_following_the_advice_after_a_later_run_ends_with_both_copies_kept(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, resumed_by="slug2")
    (wt / "later.txt").write_text("later run")
    with pytest.raises(ResumeError, match="export slug1' first: it says what to move out of the worktree"):
        check_resumable(reload())
    assert runs.cmd_export(_export_args("slug1")) == 2
    assert move_out_text() in capsys.readouterr().err
    _move_out(wt, tmp_path / "kept")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert check_resumable(reload()) is None
    assert (tmp_path / "kept" / "later.txt").exists() and (wt / "new.txt").read_text() == "exported"


def _resume_through_main(tmp_path, monkeypatch, capsys):
    """`dirtywork resume slug1` up to the model server, which is not reached: what stderr says."""
    def far_enough(args):
        raise main.PreflightFailure("far enough")
    monkeypatch.setattr(main, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(main, "_preflight_llm", far_enough)
    assert main.main(["resume", "slug1"]) == 2
    return capsys.readouterr().err


@pytest.mark.parametrize("own", [{}, {"resumed_from": "slug0"}], ids=["first-run", "resume"])
def test_export_first_then_resume_is_true_for_a_run_left_running(tmp_path, repo, monkeypatch, capsys, own):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch, **own)
    rundir.update_run_json(run_dir, lambda data: {**data, "status": "running", "host_pid": 999999})
    assert "Run 'dirtywork runs export slug1' first" in _resume_through_main(tmp_path, monkeypatch, capsys)
    assert runs.cmd_export(_export_args("slug1")) == 0
    if own:  # the second step of the advice for a resume: the stash
        stash_dir_for(wt, "slug1").rename(tmp_path / "kept")
    capsys.readouterr()
    assert reload()["status"] == "interrupted"
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == "error: far enough\n"


def test_following_the_advice_for_a_first_run_with_a_part_of_the_work(tmp_path, repo, monkeypatch):
    wt, run_dir, reload, calls = _export_then_reload(tmp_path, repo, monkeypatch)
    (wt / "part.txt").write_text("a cut-off export")
    with pytest.raises(ResumeError, match="may hold only a part of it"):
        check_resumable(reload())
    _move_out(wt, tmp_path / "kept")
    assert runs.cmd_export(_export_args("slug1")) == 0
    assert check_resumable(reload()) is None
    assert (tmp_path / "kept" / "part.txt").exists() and (wt / "new.txt").read_text() == "exported"


def test_main_prints_the_notice_when_it_goes_on_from_a_later_runs_files(tmp_path, repo, monkeypatch, capsys):
    wt, run_dir, reload, calls = _export_then_reload(
        tmp_path, repo, monkeypatch, resumed_by="slug2", volume_reply=FakeCaptured(1, REAL_ABSENT))
    (wt / "later.txt").write_text("later run")
    notice = ("warning: run slug1 has no finished export and its docker volume dw-slug1-work does not exist, so "
              "its work cannot be exported; going on from the files in the worktree, which may be the work of "
              "run slug2\n")
    assert _resume_through_main(tmp_path, monkeypatch, capsys) == notice + "error: far enough\n"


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
    notice = check_resumable(load_prior_run(slug0))  # accepted, and not "resume slug1 instead"
    assert notice.endswith("going on from the files in the worktree, which may be the work of run slug1")
    assert str(e.value).endswith("or start a new run with --branch-from @slug1")
    monkeypatch.setattr(main, "RUNS_DIR", tmp_path / "runs")
    assert main._resolve_branch_from(SimpleNamespace(branch_from="@slug1")) == ("dirtywork/slug1", "slug1")
    show = subprocess.run(["git", "-C", str(repo), "show", "dirtywork/slug1:old.txt"], capture_output=True)
    assert show.stdout == b"earlier run"
