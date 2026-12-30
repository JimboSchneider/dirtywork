"""What a user directly on Windows is told (issue #96). The program asks the firewall whether it
can read the path of the repository, so these tests hand the firewall a Windows path instead.
They run on every system."""
from __future__ import annotations

import json
from pathlib import Path, PureWindowsPath
from types import SimpleNamespace

import pytest

from dirtywork import __main__ as m
from dirtywork import batch
from dirtywork.firewall_gate import policy_context_for
from dirtywork.workspace import WorkspaceError

from .shared_helpers import git
from .test_main import _host_repo, _install_host_harness

WSL2 = "Use dirtywork inside WSL2."
REFUSAL = ("error: dirtywork does not run without Docker directly on Windows: its safety rules do "
           f"not read Windows paths. {WSL2}\n")
NOTE = f"note: dirtywork does not support running directly on Windows. {WSL2}\n"
ON_THE_HOST = "--sandbox none to run unsandboxed on the host."
# The Docker check that fails -> our advice, and how it ends where host runs work.
DOCKER_ADVICE = {
    "docker_version": ("Docker is the default sandbox since 0.4. Start Docker Desktop / dockerd",
                       f", or pass {ON_THE_HOST}"),
    "resolve_image": ("Build or pull the worker image (see docker/README.md) or pass --image <ref> "
                      "to use a different one", f", or {ON_THE_HOST}"),
    "validate_objects_dir": ("Check that the repository's git object store is valid",
                             f", or pass {ON_THE_HOST}"),
}

both_systems = pytest.mark.parametrize("windows", [False, True], ids=["elsewhere", "windows"])


@pytest.fixture
def repo(tmp_path, monkeypatch):
    """A repository, and a model server with a known context window, so that no warning is mixed in."""
    _install_host_harness(monkeypatch, tmp_path)
    monkeypatch.setenv("DIRTYWORK_CONTEXT_WINDOW", "20000")
    return _host_repo(tmp_path)


def _on_windows(monkeypatch) -> None:
    monkeypatch.setattr(m, "policy_context_for",
                        lambda mode, root: policy_context_for(mode, PureWindowsPath("C:/a/b")))


def _docker_check_fails(monkeypatch, check="docker_version") -> None:
    error = WorkspaceError if check == "validate_objects_dir" else m.DockerError

    def fail(*args, **kwargs):
        raise error("no luck")

    for name in DOCKER_ADVICE:
        monkeypatch.setattr(m, name, fail if name == check else lambda *args, **kwargs: None)
    monkeypatch.setattr(m.docker_cli, "image_repo_digest", lambda *args, **kwargs: None)


def _nothing_may_be_asked(monkeypatch) -> list:
    """What was asked all the same: the repository or the model server."""
    asked = []
    for name in ("preflight_repo", "get_provider"):
        monkeypatch.setattr(m, name, lambda *args, name=name: asked.append(name))
    return asked


def _earlier_run(repo, capsys, sandbox) -> Path:
    """The folder of a finished host run, recorded as a run with `sandbox`."""
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    run_dir = Path(json.loads(capsys.readouterr().out)["run_dir"])
    m._update_run_json(run_dir, mark_ended=False, sandbox=sandbox)
    return run_dir


def test_a_host_run_is_refused_before_anything_is_asked_or_created(repo, tmp_path, monkeypatch, capsys):
    _on_windows(monkeypatch)
    asked = _nothing_may_be_asked(monkeypatch)

    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 2

    assert capsys.readouterr() == ("", REFUSAL)
    assert asked == []
    assert not (tmp_path / "runs").exists() and not (repo / ".worktrees").exists()
    assert git(repo, "branch", "--list", "dirtywork/*") == ""


def test_a_resume_of_a_host_run_is_refused_and_leaves_that_run_alone(repo, monkeypatch, capsys):
    run_dir = _earlier_run(repo, capsys, "none")
    before = (run_dir / "run.json").read_bytes()
    _on_windows(monkeypatch)
    asked = _nothing_may_be_asked(monkeypatch)

    assert m.main(["resume", run_dir.name, "--feedback", "again"]) == 2

    assert capsys.readouterr() == ("", REFUSAL)
    assert asked == []
    assert list(run_dir.parent.iterdir()) == [run_dir]
    assert (run_dir / "run.json").read_bytes() == before


def test_a_resume_with_docker_gets_the_note_and_goes_on(repo, monkeypatch, capsys):
    run_dir = _earlier_run(repo, capsys, "docker")
    _on_windows(monkeypatch)
    _docker_check_fails(monkeypatch)
    assert m.main(["resume", run_dir.name, "--feedback", "again"]) == 2
    advice, _ = DOCKER_ADVICE["docker_version"]
    assert capsys.readouterr() == ("", f"{NOTE}error: no luck\n{advice}. {WSL2}\n")


@both_systems
@pytest.mark.parametrize("check", DOCKER_ADVICE)
def test_the_way_around_docker(check, windows, repo, monkeypatch, capsys):
    """A run with Docker gets as far as Docker on both, directly on Windows after the note."""
    _docker_check_fails(monkeypatch, check)
    advice, way = DOCKER_ADVICE[check]
    said = f"error: no luck\n{advice}{way}\n"
    if windows:
        _on_windows(monkeypatch)
        said = f"{NOTE}error: no luck\n{advice}. {WSL2}\n"
    assert m.main(["run", "--repo", str(repo), "t"]) == 2
    assert capsys.readouterr() == ("", said)


@both_systems
def test_the_way_to_let_the_worker_commit(windows, repo, monkeypatch, capsys):
    said = ("error: --allow-commit requires --sandbox none (host mode): "
            "docker export carries files, not commits\n")
    if windows:
        _on_windows(monkeypatch)
        said = (f"{NOTE}error: --allow-commit needs a run without Docker: "
                f"docker export carries files, not commits. {WSL2}\n")
    assert m.main(["run", "--repo", str(repo), "--allow-commit", "t"]) == 2
    assert capsys.readouterr() == ("", said)


def test_batch_sends_to_wsl2(monkeypatch, capsys):
    monkeypatch.setattr(batch, "os", SimpleNamespace(name="nt"))
    assert batch.dispatch(None) == 2
    assert capsys.readouterr() == ("", f"error: dirtywork batch does not run on Windows. {WSL2}\n")
