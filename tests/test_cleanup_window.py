"""run.json shows the end while the process still removes the container and the
volume. Each test acts from inside that `volume rm`, with the run's own process
alive, and pins what another command may do in those seconds."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from dirtywork import __main__ as cli, resume, rundir, runs
from dirtywork.procs import Captured
from dirtywork.sandbox.docker_args import repo_label
from dirtywork.sandbox.export import RunArtifacts

from .ending_doubles import docker_run, exported, is_volume_rm, run_json


def _during_volume_rm(tmp_path, monkeypatch, act, *, export=exported):
    """Run to the end, calling `act(data, run_dir)` at the run's `volume rm`;
    docker then says the volume is gone. Returns the run's exit code."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    failed = []

    def at(argv, calls):
        if not is_volume_rm(argv):
            return None
        try:
            data = run_json(tmp_path)
            assert resume.pid_alive(data["host_pid"])
            act(data, tmp_path / "runs" / data["slug"])
        except BaseException as exc:  # the run swallows what is raised at its `volume rm`
            failed.append(exc)
        return Captured(1, b"Error: No such volume: x", False, False)

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at, export=export)
    code = m.main(argv)
    if failed:
        raise failed[0]
    return code


def _docker_for_clean(monkeypatch, data, removal: bytes):
    """What `runs clean` sees: its own resources, and `removal` for each rm."""
    def run(argv, **kw):
        if "inspect" in argv:
            labels = f"{data['slug']}\t{repo_label(Path(data['repo']))}"
            return Captured(0, labels.encode(), False, False)
        return Captured(1, removal, False, False)

    monkeypatch.setattr(runs.docker_cli, "run", run)


def _docker_has_nothing(monkeypatch):
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda argv, **kw: Captured(1, b"Error: No such object: x", False, False))


def _clean(data):
    return cli.main(["runs", "clean", data["slug"]])


def test_resume_is_accepted_after_a_finished_export(tmp_path, monkeypatch):
    def act(data, run_dir):
        prior = resume.load_prior_run(run_dir)
        assert resume.check_resumable(prior, volume_exists=lambda v: True) is None

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0


def test_resume_is_refused_while_an_unexported_volume_exists(tmp_path, monkeypatch, capsys):
    seen = []

    def at(argv, calls):
        if argv[:2] != ["rm", "-f"] or sum(c[:2] == ["rm", "-f"] for c in calls) != 2:
            return None
        data = run_json(tmp_path)
        prior = resume.load_prior_run(tmp_path / "runs" / data["slug"])
        with pytest.raises(resume.ResumeError) as caught:
            resume.check_resumable(prior, volume_exists=lambda v: True)
        seen.append((data["volume"] in str(caught.value), "runs export" in str(caught.value)))

    # An unexported volume is never removed, so the hook is stop()'s `rm -f`.
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at,
                            export=lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"))
    assert m.main(argv) == 1
    assert seen == [(True, True)]


def test_runs_export_refuses_the_full_worktree(tmp_path, monkeypatch, capsys):
    codes = []

    def act(data, run_dir):
        (Path(data["worktree"]) / "work.txt").write_text("work")

        def no_docker(*a, **k):
            raise AssertionError("docker was asked")

        monkeypatch.setattr(runs.docker_cli, "run", no_docker)
        capsys.readouterr()
        codes.append(cli.main(["runs", "export", data["slug"]]))
        assert "is not empty" in capsys.readouterr().err

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0
    assert codes == [2]


def test_runs_clean_can_be_repeated_when_docker_is_busy(tmp_path, monkeypatch, capsys):
    def act(data, run_dir):
        _docker_for_clean(monkeypatch, data,
                          b"Error response from daemon: removal of x is already in progress")
        assert _clean(data) == 1
        assert run_dir.exists() and Path(data["worktree"]).exists()
        _docker_has_nothing(monkeypatch)
        assert _clean(data) == 0
        assert not run_dir.exists()

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0


def test_a_run_cleaned_away_meanwhile_still_ends_well(tmp_path, monkeypatch, capsys):
    def act(data, run_dir):
        _docker_has_nothing(monkeypatch)
        assert _clean(data) == 0
        capsys.readouterr()

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0
    out = capsys.readouterr()
    assert json.loads(out.out)["status"] == "completed"
    assert "may still exist" not in out.err
    assert list((tmp_path / "runs").iterdir()) == []


def test_a_verdict_given_meanwhile_stays(tmp_path, monkeypatch, capsys):
    def act(data, run_dir):
        capsys.readouterr()
        assert cli.main(["runs", "verdict", data["slug"], "reject", "--note", "no", "--review-seconds", "5"]) == 0
        capsys.readouterr()

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0
    assert (run_json(tmp_path)["verdict"], run_json(tmp_path)["note"]) == ("reject", "no")
