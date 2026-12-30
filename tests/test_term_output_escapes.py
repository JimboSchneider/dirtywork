from __future__ import annotations

import argparse
import functools
import json
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest

import dirtywork.__main__ as m
from dirtywork import review, rundir, runs, termtext
from dirtywork.llm import LLMError
from dirtywork.procs import Captured
from dirtywork.sandbox import RunArtifacts, SandboxError, docker_args, docker_cli, export
from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
from dirtywork.sandbox.docker_args import DockerConfig
from dirtywork.workspace import WorkspaceError

from .fake_docker import no_docker
from .platform_helpers import WINDOWS, storable
from .provider_doubles import DictProvider, patch_provider, text_body
from .test_resume import _prior

# U+009B, U+007F, U+061C, U+200E, U+2028, U+202E, U+2066.
DANGEROUS = "\u009b\u007f\u061c\u200e\u2028\u202e\u2066"

# ESC [ 31 m, OSC 52 (clipboard), a bare CR, U+202E (right-to-left override).
EVIL = "a\x1b[31mb\x1b]52;c;ZXZpbA==\x07c\rd\u202ee"
RAW = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u202e]|\r(?!\n)")
SPELLED = ("\\x1b[31m", "\\x1b]52;c;ZXZpbA==\\x07", "\\x0d", "\\u202e")
WITH_NEWLINE = "x\n" + EVIL + "\ny"
NAME = storable(WITH_NEWLINE)     # the same, as a file or folder can have it
# What the terminal shows of NAME, for a message that holds no other hostile text.
NAME_SPELLED = ("\\x9b[31m", "\\x9b]52;c;ZXZpbA==\\x9b", "\\x9bd", "\\u202e") if WINDOWS else SPELLED
NAME_BEGINS = "x\\x9b" if WINDOWS else "x\\n"
FOLDER_SPELLED = ("a\\x9b" if WINDOWS else "a\\x1b") + "[31m\\u202eb"


def _assert_spelled(text):
    assert not RAW.search(text), repr(text)
    for part, of_name in zip(SPELLED, NAME_SPELLED):      # one and the same, except directly on Windows
        assert part in text or of_name in text, (part, text)


def test_helpers_are_one_object():
    assert runs._tell is termtext.tell
    assert runs._safe_text is termtext.safe_text
    assert runs._safe_line is termtext.safe_line
    assert runs._CONTROL_CHARS is termtext.CONTROL_CHARS


def test_ordinary_messages_print_unchanged(capsys):
    m._err("cannot reach http://localhost:1234/v1: refused\nstart the server\n")
    assert capsys.readouterr().err == "error: cannot reach http://localhost:1234/v1: refused\nstart the server\n\n"
    assert termtext.safe_line("loaded: a, b \u00e9\u4e2d") == "loaded: a, b \u00e9\u4e2d"
    assert termtext.safe_text("+a\r\n b\tc\n") == "+a\r\n b\tc\n"


def test_err_spells_out_every_message(capsys):
    m._err(EVIL)
    _assert_spelled(capsys.readouterr().err)


def test_preflight_model_ids_are_spelled_out_on_one_line(monkeypatch, capsys):
    class P(DictProvider):
        def list_models(self):
            return [WITH_NEWLINE, "ok"]
    patch_provider(monkeypatch, m, lambda base_url=None: P(base_url))
    args = argparse.Namespace(base_url="http://x/v1", provider="openai", model="missing")
    with pytest.raises(m.PreflightFailure) as exc:
        m._preflight_llm(args)
    assert "\n" not in str(exc.value).split(". ", 1)[0]
    m._err(str(exc.value))
    err = capsys.readouterr().err
    assert not RAW.search(err)
    assert "(loaded: x\\n" in err and "\\u202e" in err and "\\x1b[31m" in err


def test_preflight_endpoint_error_is_spelled_out_on_one_line(monkeypatch, capsys):
    class P(DictProvider):
        def list_models(self):
            raise LLMError("cannot reach http://x: HTTP/" + WITH_NEWLINE)
    patch_provider(monkeypatch, m, lambda base_url=None: P(base_url))
    args = argparse.Namespace(base_url="http://x/v1", provider="openai", model="missing")
    with pytest.raises(m.PreflightFailure) as exc:
        m._preflight_llm(args)
    first = str(exc.value).split("\n")[0]
    assert first.startswith("cannot reach http://x: HTTP/x\\n")
    m._err(str(exc.value))
    assert not RAW.search(capsys.readouterr().err)


def _repo(tmp_path):
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "--allow-empty", "-m", "i"], capture_output=True)
    return repo


def _docker_run(tmp_path, monkeypatch, *, bash_result="", start_error=None):
    repo = _repo(tmp_path)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(m, "docker_version", lambda *a, **k: "29.7.2")
    monkeypatch.setattr(m, "resolve_image", lambda *a, **k: "dirtywork/worker@sha256:" + "a" * 64)
    monkeypatch.setattr(m, "validate_objects_dir", lambda repo: repo / ".git" / "objects")
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    class Watchdog:
        def start(self):
            pass

    class FakeDockerSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            self.cfg, self.run_dir, self.uid, self.gid = cfg, run_dir, 501, 20
            self.image_ref = image_ref
            self.watchdog = Watchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            if start_error is not None:
                raise start_error

        def stop(self):
            pass

        def bash(self, command, timeout=120):
            return bash_result

        def finalize(self):
            return RunArtifacts(export_status="ok", diff_stat="")

    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class P(DictProvider):
        def reply(self, model, history, tools):
            return text_body("done")
    patch_provider(monkeypatch, m, lambda base_url=None: P(base_url))
    return repo


def test_change_guard_reason_is_spelled_out_on_one_line(tmp_path, monkeypatch, capsys):
    repo = _docker_run(tmp_path, monkeypatch, bash_result="ERROR: bash failed " + EVIL + "\nsecond")
    assert m.main(["run", "--repo", str(repo), "some task"]) == 0
    err = capsys.readouterr().err
    lines = [ln for ln in err.split("\n") if "change guard off" in ln]
    assert len(lines) == 1, err
    assert not RAW.search(err)
    assert "\\x1b[31m" in lines[0]


def test_sandbox_setup_failure_is_spelled_out(tmp_path, monkeypatch, capsys):
    repo = _docker_run(tmp_path, monkeypatch, start_error=SandboxError(EVIL))
    assert m.main(["run", "--repo", str(repo), "some task"]) == 1
    captured = capsys.readouterr()
    _assert_spelled(captured.err)
    assert json.loads(captured.out)["status"] == "sandbox_error"


def test_workspace_failure_before_the_run_is_spelled_out(tmp_path, monkeypatch, capsys):
    repo = _docker_run(tmp_path, monkeypatch)
    def boom(*a, **k):
        raise WorkspaceError("git worktree add failed: " + EVIL)
    monkeypatch.setattr(m, "_workspace_new", boom)
    assert m.main(["run", "--repo", str(repo), "some task"]) == 2
    _assert_spelled(capsys.readouterr().err)


def _docker_record(tmp_path, monkeypatch, *, worktree="wt", **run_json):
    """The finished docker run s1: its run.json and a worktree folder of that name."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = tmp_path / "runs" / "s1"
    run_dir.mkdir(parents=True)
    wt = tmp_path / worktree.replace(WITH_NEWLINE, NAME)
    wt.mkdir(exist_ok=True)
    (run_dir / "run.json").write_text(json.dumps({
        "status": "completed", "sandbox": "docker", "volume": "v", "worktree": str(wt),
        "repo": str(tmp_path), "base_commit": "abc", "image": "img", **run_json}))


def _export_setup(tmp_path, monkeypatch, artifacts, *, pristine=True, **record):
    _docker_record(tmp_path, monkeypatch, **record)
    monkeypatch.setattr(runs.export, "worktree_is_pristine", lambda p: pristine)
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: Captured(0, b"", False, False))
    monkeypatch.setattr(runs.docker_cli, "validate_objects_dir", lambda r: r)
    monkeypatch.setattr(runs.docker_cli, "resolve_image", lambda *a, **k: "img@sha256:x")
    monkeypatch.setattr(runs, "_clean_docker_resource", lambda *a, **k: None)
    monkeypatch.setattr(runs.export, "export_run", lambda *a, **k: artifacts)
    return argparse.Namespace(slug="s1", max_patch_mb=1, keep_volume=False,
                              max_worktree_mb=1, max_worktree_files=1)


def test_runs_export_failure_reason_is_spelled_out_on_one_line(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch,
                         RunArtifacts(export_status="export_failed: absolute path " + WITH_NEWLINE))
    assert runs.cmd_export(args) == 1
    err = capsys.readouterr().err
    assert not RAW.search(err)
    assert err.count("\n") == 2          # the two fixed lines, no forged third
    assert "absolute path x\\n" in err and "\\u202e" in err


def test_runs_export_diff_stat_is_spelled_out(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch,
                         RunArtifacts(export_status="ok", diff_stat=" " + EVIL + " | 1 +\n"))
    assert runs.cmd_export(args) == 0
    _assert_spelled(capsys.readouterr().out)


def _raises(exc):
    def boom(*a, **k):
        raise exc
    return boom


def _assert_lines(text, *starts):
    """`text` is exactly these messages, one line each: nothing in them adds a line or reaches the
    terminal raw."""
    lines = text.split("\n")
    assert lines.pop() == "" and len(lines) == len(starts), text
    for line, start in zip(lines, starts):
        assert line.startswith(start), (line, start)
    _assert_spelled(text)


# What stops `runs export` -> (the object and the name to replace, the replacement, exit code, the lines).
EXPORT_STOPS = {
    "the lock cannot be taken": (
        (runs.rundir, "export_lock"), _raises(OSError(WITH_NEWLINE)), 2, ["error: cannot lock run 's1'"]),
    "the worktree cannot be listed": (
        (runs, "worktree_state_and_later"), _raises(OSError(5, "I/O error")), 2, ["error: cannot check worktree "]),
    "docker does not answer": (
        (runs.docker_cli, "volume_exists"), _raises(RuntimeError(WITH_NEWLINE)), 2,
        ["error: cannot query docker: x\\n"]),
    "the objects folder is refused": (
        (runs.docker_cli, "validate_objects_dir"), _raises(WorkspaceError(WITH_NEWLINE)), 2, ["error: x\\n"]),
    "the earlier content cannot be moved aside": (
        (runs.export, "stash_worktree_content"), _raises(OSError(WITH_NEWLINE)), 2,
        ["error: the worktree's earlier content could not be moved aside: x\\n"]),
    "Ctrl-C in the export": (
        (runs.export, "export_run"), _raises(KeyboardInterrupt()), 130,
        ["warning: the worktree's earlier content could not be moved back from ",
         "interrupted: 'runs export' of 's1' did not finish."]),
    "Ctrl-C after the export": (
        (runs.workspace, "host_read_tree"), _raises(KeyboardInterrupt()), 130,
        ["interrupted: the work of 's1' is exported into "]),
    "run.json cannot be written": (
        (runs.rundir, "update_run_json"), _raises(OSError(WITH_NEWLINE)), 2,
        ["error: cannot update run metadata: x\\n"]),
    "the index cannot be read": (
        (runs.workspace, "host_read_tree"), _raises(WorkspaceError(WITH_NEWLINE)), 0,
        ["warning: the work is exported into "]),
}


@pytest.mark.parametrize("stop", EXPORT_STOPS)
def test_runs_export_messages_are_spelled_out_on_one_line(stop, tmp_path, monkeypatch, capsys):
    where, replacement, rc, lines = EXPORT_STOPS[stop]
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), worktree=WITH_NEWLINE,
                         pristine=False, resumed_from="s0", volume=WITH_NEWLINE)
    monkeypatch.setattr(runs.export, "stash_worktree_content", lambda worktree, aside: aside.mkdir())
    monkeypatch.setattr(runs.export, "restore_worktree_content", _raises(OSError(WITH_NEWLINE)))
    monkeypatch.setattr(*where, replacement)
    assert runs.cmd_export(args) == rc
    out, err = capsys.readouterr()
    _assert_lines(err, *lines)
    if rc == 0:
        _assert_lines(out, "earlier content of the worktree is at ", "exported 's1' into ")


def test_runs_export_failure_names_the_earlier_content_on_one_line(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="export_failed: too big"),
                         worktree=WITH_NEWLINE)
    runs.stash_dir_for(tmp_path / NAME, "s1").mkdir()
    assert runs.cmd_export(args) == 1
    _assert_lines(capsys.readouterr().err, "error: export failed: export_failed: too big", "the volume was kept, ")


def _later_run(tmp_path, worktree, name):
    run_dir = tmp_path / "runs" / storable(name)
    run_dir.mkdir()
    (run_dir / "run.json").write_text(json.dumps({"worktree": str(worktree), "started": "2026"}))


def test_runs_export_names_a_later_run_on_one_line(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), pristine=False)
    _later_run(tmp_path, tmp_path / "wt", WITH_NEWLINE)
    assert runs.cmd_export(args) == 2
    _assert_lines(capsys.readouterr().err, "error: run '" + NAME_BEGINS)


def _snapshot(slug):
    return runs.cmd_snapshot(argparse.Namespace(slug=slug))


def _main_refuses(call):
    """A command's exit code when `call` refuses, printed as main() prints it."""
    with pytest.raises(m.PreflightFailure) as exc:
        call()
    m._err(str(exc.value))
    return 2


COMMANDS = {
    "runs snapshot": _snapshot,
    "run --branch-from": lambda slug: _main_refuses(
        lambda: m._resolve_branch_from(argparse.Namespace(branch_from=f"@{slug}"))),
    "resume": lambda slug: _main_refuses(lambda: m._load_resume_target(argparse.Namespace(run=slug))),
}


def _resumable(tmp_path, monkeypatch, **run_json):
    """The run s1 with a worktree that the resume checks accept."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    prior = _prior(tmp_path, **run_json)
    run_dir = tmp_path / "runs" / "s1"
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps(prior))
    return Path(prior["worktree"])


@pytest.mark.parametrize("command", COMMANDS)
def test_a_stash_refusal_is_spelled_out_on_one_line(command, tmp_path, monkeypatch, capsys):
    worktree = _resumable(tmp_path, monkeypatch)
    runs.stash_dir_for(worktree, NAME).mkdir()
    assert COMMANDS[command]("s1") == 2
    _assert_lines(capsys.readouterr().err, "error: pre-resume stash with earlier content of ")


@pytest.mark.parametrize("command", COMMANDS)
def test_an_unreadable_run_record_is_spelled_out_on_one_line(command, tmp_path, monkeypatch, capsys):
    _resumable(tmp_path, monkeypatch)
    monkeypatch.setattr("dirtywork.resume.read_run_json", _raises(OSError(WITH_NEWLINE)))
    assert COMMANDS[command]("s1") == 2
    _assert_lines(capsys.readouterr().err, "error: cannot read ")


def test_resume_names_a_later_run_on_one_line(tmp_path, monkeypatch, capsys):
    worktree = _resumable(tmp_path, monkeypatch, volume="v")
    (worktree / "file.txt").write_text("work")
    _later_run(tmp_path, worktree, WITH_NEWLINE)
    monkeypatch.setattr(runs.docker_cli, "volume_exists", lambda name: True)
    assert COMMANDS["resume"]("s1") == 2
    _assert_lines(capsys.readouterr().err, "error: run s1 has no finished export: ")


@pytest.mark.parametrize("never_started", [False, True])
def test_the_stash_refusal_of_a_recorded_run_is_one_line(never_started, tmp_path, monkeypatch, capsys):
    worktree = _resumable(tmp_path, monkeypatch)
    runs.stash_dir_for(worktree, NAME).mkdir()
    record = {"worktree": str(worktree), "started": "1", "volume": "v"}
    monkeypatch.setattr("dirtywork.resume.run_json_or_none", lambda run_dir: record)
    monkeypatch.setattr("dirtywork.resume.worker_never_started", lambda *a: never_started)
    assert COMMANDS["resume"]("s1") == 2
    err = capsys.readouterr().err
    _assert_lines(err, "error: pre-resume stash with earlier content of ")
    assert ("keep the one from the stash" if never_started else "Run `dirtywork runs export " + NAME_BEGINS) in err


@pytest.mark.parametrize("command", ["export", "resume"])
def test_the_refusal_of_a_run_that_never_started_is_one_line(command, tmp_path, monkeypatch, capsys):
    record = {"volume": WITH_NEWLINE, "resumed_from": WITH_NEWLINE}
    if command == "export":
        args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), pristine=False,
                             worktree=WITH_NEWLINE, export_status=None, **record)
    else:
        (_resumable(tmp_path, monkeypatch, **record) / "file.txt").write_text("work")
    (tmp_path / "runs" / "s1" / "transcript.jsonl").touch()
    assert (runs.cmd_export(args) if command == "export" else COMMANDS["resume"]("s1")) == 2
    err = capsys.readouterr().err
    _assert_lines(err, "error: the worker of run s1 never started; the worktree may hold ")
    assert "the record of run x\\n" in err


@pytest.mark.parametrize("never_started", [False, True])
@pytest.mark.parametrize("exported", [False, True])
def test_the_kept_volume_note_is_spelled_out_on_one_line(exported, never_started, tmp_path, capsys):
    if never_started:
        (tmp_path / "transcript.jsonl").touch()
    sandbox = RealDockerSandbox(DockerConfig(), run_dir=tmp_path)
    sandbox.volume, sandbox._slug, sandbox._worktree = "v", "s1", tmp_path / NAME
    runs.stash_dir_for(sandbox._worktree, "s1").mkdir()
    sandbox.export_pending = True
    sandbox._exported = (RunArtifacts(export_status="ok"), None) if exported else None
    sandbox._say_volume_note()
    _assert_lines(capsys.readouterr().err, "docker volume v kept: the ")


@pytest.mark.parametrize("exported,start", [(True, "the run is finished and its work is in "),
                                            (False, "the worker never started, but docker volume x\\n")])
def test_the_line_about_a_volume_that_may_be_left_is_one_line(exported, start, tmp_path, capsys):
    sandbox = RealDockerSandbox(DockerConfig(), run_dir=tmp_path)
    sandbox.volume, sandbox._slug, sandbox._worktree = WITH_NEWLINE, "s1", tmp_path / WITH_NEWLINE
    sandbox._exported = (RunArtifacts(export_status="ok"), None) if exported else None
    sandbox._say_volume_note()
    _assert_lines(capsys.readouterr().err, start)


def _clean(**over):
    return runs.cmd_clean(argparse.Namespace(**{"all": False, "slug": "s1", "keep_transcript": False,
                                                "force": False, **over}))


def _own_volume(tmp_path, monkeypatch):
    """Docker answers every label query with the labels of run s1."""
    label = f"s1\t{docker_args.repo_label(tmp_path)}".encode()
    monkeypatch.setattr(runs.docker_cli, "run", lambda *a, **k: Captured(0, label, False, False))


def _clean_dead_run(tmp_path, monkeypatch, exists=lambda name: True, **record):
    _docker_record(tmp_path, monkeypatch, status="running", host_pid=999999, volume=WITH_NEWLINE, **record)
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
    monkeypatch.setattr(runs.docker_cli, "volume_exists", exists)
    return _clean()


def _clean_dead_run_without_volume(tmp_path, monkeypatch):
    """Files in the worktree, and a branch that --force would delete."""
    (tmp_path / NAME).mkdir()
    (tmp_path / NAME / "file.txt").write_text("work")
    monkeypatch.setattr(runs, "_branch_fate", lambda data, fate: ("delete", None))
    monkeypatch.setattr(runs, "_commits_beyond_base", lambda *a: 2)
    return _clean_dead_run(tmp_path, monkeypatch, lambda name: False, worktree=WITH_NEWLINE,
                           branch=WITH_NEWLINE)


def _clean_never_started(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "worker_never_started", lambda *a: True)
    return _clean_kept_volume(tmp_path, monkeypatch, resumed_from=WITH_NEWLINE)


def _clean_later_run(tmp_path, monkeypatch):
    monkeypatch.setattr(runs, "worktree_state_and_later", lambda *a: ("later-run", WITH_NEWLINE))
    return _clean_kept_volume(tmp_path, monkeypatch)


def _clean_lock_error(tmp_path, monkeypatch):
    _docker_record(tmp_path, monkeypatch)
    monkeypatch.setattr(rundir, "export_lock", _raises(OSError(WITH_NEWLINE)))
    return _clean()


def _clean_kept_volume(tmp_path, monkeypatch, worktree=WITH_NEWLINE, gone=False, **record):
    _docker_record(tmp_path, monkeypatch, worktree=worktree,
                   **{"export_status": "export_failed: " + WITH_NEWLINE, **record})
    _own_volume(tmp_path, monkeypatch)
    if gone:
        (tmp_path / worktree.replace(WITH_NEWLINE, NAME)).rmdir()
    return _clean()


def _clean_all_folder_name(tmp_path, monkeypatch):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = tmp_path / "runs" / NAME
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text("{}")
    return _clean(all=True, slug=None)


def _clean_resumed_run(tmp_path, monkeypatch):
    _docker_record(tmp_path, monkeypatch, sandbox="none", volume=None, resumed_by=WITH_NEWLINE)
    return _clean()


def _clean_kept_stash(tmp_path, monkeypatch):
    _docker_record(tmp_path, monkeypatch, worktree=WITH_NEWLINE, sandbox="none", volume=None)
    runs.stash_dir_for(tmp_path / NAME, "s1").mkdir()
    monkeypatch.setattr(runs, "_clean_worktree_and_branch", lambda *a: False)
    return _clean(keep_transcript=True)


def _clean_occupied_kept_volume(tmp_path, monkeypatch):
    """A first run with files in its worktree, and a stash folder beside it."""
    worktree = tmp_path / NAME
    worktree.mkdir()
    (worktree / "file.txt").write_text("work")
    runs.stash_dir_for(worktree, "s1").mkdir()
    return _clean_kept_volume(tmp_path, monkeypatch, volume=WITH_NEWLINE)


def _clean_dead_run_with_stash(tmp_path, monkeypatch):
    runs.stash_dir_for(tmp_path / NAME, "s1").mkdir()
    _docker_record(tmp_path, monkeypatch, worktree=WITH_NEWLINE, status="running", host_pid=999999,
                   volume=WITH_NEWLINE)
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
    monkeypatch.setattr(runs.docker_cli, "volume_exists", lambda name: True)
    return _clean()


# Which `runs clean` case -> (exit code, the start of every line it prints, words only that case says).
CLEAN_LINES = {
    "volume of a dead run": (_clean_dead_run, 1, ["skip: 's1': status is 'running' "], "dead host process"),
    "export status and worktree of a kept volume": (
        _clean_kept_volume, 1, ["removed-container: ", "skip-volume: 'v': ", "kept-worktree: ", "kept-run-dir: "], "export status: export_failed: x"),
    "folder name found by --all": (_clean_all_folder_name, None, None, None),
    "resumed_by": (_clean_resumed_run, 0, ["kept-worktree: ", "removed-rundir: "], "later resume run"),
    "kept volume, worktree gone": (
        functools.partial(_clean_kept_volume, gone=True), 1,
        ["removed-container: ", "skip-volume: 'v': ", "kept-worktree: ", "kept-run-dir: "], "The worktree is gone"),
    "occupied worktree of a kept volume": (
        _clean_occupied_kept_volume, 1,
        ["removed-container: ", "skip-volume: 'x\\n", "kept-worktree: ", "kept-stash: ", "kept-run-dir: "], "Either move everything"),
    "kept volume, worktree gone, hostile names": (
        functools.partial(_clean_kept_volume, gone=True, volume=WITH_NEWLINE, image=WITH_NEWLINE), 1,
        ["removed-container: ", "skip-volume: 'x\\n", "kept-worktree: ", "kept-run-dir: "], "docker run --rm -v x\\n"),
    "stash that --force deletes": (
        _clean_dead_run_with_stash, 1, ["skip: 's1': status is 'running' "], "beside the worktree"),
    "dead run, docker does not answer": (
        functools.partial(_clean_dead_run, exists=_raises(RuntimeError(WITH_NEWLINE))), 1,
        ["skip: 's1': status is 'running' "], "docker cannot be asked"),
    "dead run, no volume": (
        _clean_dead_run_without_volume, 1, ["skip: 's1': status is 'running' "], "which has 2 commit(s)"),
    "worker never started": (
        _clean_never_started, 1,
        ["removed-container: ", "skip-volume: 'v': ", "kept-worktree: ", "kept-run-dir: "], "never started"),
    "later run in the worktree of a kept volume": (
        _clean_later_run, 1,
        ["removed-container: ", "skip-volume: 'v': ", "kept-worktree: ", "kept-run-dir: "], "run it to see what"),
    "the lock cannot be taken": (_clean_lock_error, 1, ["skip: 's1': cannot clean: x\\n"], "cannot clean"),
    "kept stash": (_clean_kept_stash, 0, ["kept-stash: ", "kept-transcript: "], "look at it or move it first"),
}


@pytest.mark.parametrize("case", CLEAN_LINES)
def test_runs_clean_prints_one_entry_on_one_line(case, tmp_path, monkeypatch, capsys):
    run_clean, rc, starts, words = CLEAN_LINES[case]
    got = run_clean(tmp_path, monkeypatch)
    out = capsys.readouterr().out
    if starts is None:      # what `--all` says about such a folder is not the point: it is one line
        assert len(out.splitlines()) == 1 and not RAW.search(out), repr(out)
    else:
        assert got == rc
        _assert_lines(out, *starts)
        assert words in out, out


def _end(tmp_path, monkeypatch, *, events=({"event": "assistant"},), beside=(), gone=False, patch=None,
         all=False, **record):
    """`runs end` of run s1, whose process is gone. `beside`: folders to make, from tmp_path."""
    _docker_record(tmp_path, monkeypatch, **{"status": "running", "host_pid": 999999, "volume": WITH_NEWLINE,
                                             "worktree": WITH_NEWLINE, **record})
    (tmp_path / "runs" / "s1" / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
    for folder in beside:
        (tmp_path / folder.replace(WITH_NEWLINE, NAME)).mkdir()
    if gone:
        (tmp_path / NAME).rmdir()
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
    if patch:
        monkeypatch.setattr(*patch)
    return runs.cmd_end(argparse.Namespace(all=all, slug=None if all else "s1"))


ENDED = ["ended 's1' as interrupted", "note: 's1': if docker volume x\\n"]
# Which `runs end` case -> (what is different in it, exit code, the start of every line on stdout and then
# on stderr, words only that case says).
END_LINES = {
    "the end that the transcript records": (
        {"events": [{"event": "assistant"}, {"event": "run_end", "status": WITH_NEWLINE,
                                             "export_status": "export_failed: " + WITH_NEWLINE}]}, 0,
        ["ended 's1' as x\\n", ENDED[1]], "(export status: export_failed: x\\n"),
    "files in the worktree": ({"beside": [WITH_NEWLINE + "/folder"]}, 0, ENDED, "Either move everything"),
    "the worktree is gone": ({"gone": True, "image": WITH_NEWLINE}, 0, ENDED, "docker run --rm -v x\\n"),
    "a later run in the worktree": (
        {"patch": (runs, "worktree_state_and_later", lambda *a: ("later-run", WITH_NEWLINE))}, 0, ENDED,
        "may hold the work of run x\\n"),
    "a resume that never started": (
        {"events": [], "resumed_from": WITH_NEWLINE}, 0, ENDED, "in the worktree after run x\\n"),
    "never started, with a stash": (
        {"events": [], "beside": [WITH_NEWLINE + ".pre-resume-s1"]}, 0, ENDED,
        ("\\x9b" if WINDOWS else "\\n") + "y.pre-resume-s1"),
    "a field with a wrong type": (
        {"patch": (runs, "worktree_state_and_later", _raises(TypeError(WITH_NEWLINE)))}, 2,
        [ENDED[0], "error: 's1' is ended, but what to do with docker volume x\\n"], "it may hold work: x\\n"),
    "a status that is not running": (
        {"status": WITH_NEWLINE}, 2, ["error: cannot end 's1': "], "not recorded as running (status: x\\n"),
    "a transcript that cannot be read": (
        {"patch": (review, "transcript_end", _raises(OSError(WITH_NEWLINE)))}, 2, ["error: cannot end 's1': "],
        "cannot tell how it ended: x\\n"),
    "a folder name found by --all": (
        {"all": True, "status": "completed", "beside": ["runs/" + WITH_NEWLINE,
                                                        "runs/" + WITH_NEWLINE + "/run.json"]}, 2,
        ["error: cannot end '" + NAME_BEGINS], "invalid run slug"),
    "runs that cannot be listed": (
        {"patch": (runs, "_chosen_slugs", _raises(OSError(WITH_NEWLINE)))}, 2, ["error: cannot list the runs: x\\n"],
        "cannot list"),
}


@pytest.mark.parametrize("case", END_LINES)
def test_runs_end_prints_one_message_on_one_line(case, tmp_path, monkeypatch, capsys):
    setup, rc, starts, words = END_LINES[case]
    assert _end(tmp_path, monkeypatch, **setup) == rc
    said = capsys.readouterr()
    assert said.err.startswith("error: ") == (rc == 2)
    _assert_lines(said.out + said.err, *starts)
    assert words in said.out + said.err


def test_runs_snapshot_error_is_spelled_out(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs" / "s1").mkdir(parents=True)
    monkeypatch.setattr(runs, "load_prior_run", lambda d: {"branch": "b", "worktree": str(tmp_path)})
    monkeypatch.setattr(runs, "preflight_run_worktree", lambda *a, **k: None)
    def boom(*a, **k):
        raise WorkspaceError("worktree has " + EVIL + " checked out")
    monkeypatch.setattr(runs, "snapshot_worktree", boom)
    assert runs.cmd_snapshot(argparse.Namespace(slug="s1")) == 2
    _assert_spelled(capsys.readouterr().err)


def test_runs_clean_detail_is_spelled_out(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runs, "_clean_one", lambda slug, **k: [("skip-worktree", "was " + EVIL)])
    args = argparse.Namespace(all=False, slug="s1", keep_transcript=False, force=False)
    assert runs.cmd_clean(args) == 1
    _assert_spelled(capsys.readouterr().out)


def test_nested_repository_notice_is_spelled_out_on_one_line(capsys):
    # export_run needs a whole container flow to reach this print, so run the print statement
    # itself from the module source with the hostile root bound to R.
    src = Path(export.__file__).read_text(encoding="utf-8")
    print_line = [ln for ln in src.split("\n") if "exported as plain files" in ln][0]
    exec(print_line.strip(), {"safe_line": export.safe_line, "R": WITH_NEWLINE, "sys": sys})
    err = capsys.readouterr().err
    assert err.count("\n") == 1 and not RAW.search(err) and "\\u202e" in err

def test_runs_export_docker_query_error_is_spelled_out(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"))
    def boom(*a, **k):
        raise RuntimeError("docker said " + EVIL)
    monkeypatch.setattr(runs.docker_cli, "run", boom)
    assert runs.cmd_export(args) == 2
    err = capsys.readouterr().err
    assert err.startswith("error: cannot query docker: docker said ")
    _assert_spelled(err)


def test_runs_export_image_resolve_error_is_spelled_out(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"))
    def boom(*a, **k):
        raise RuntimeError("no such image " + EVIL)
    monkeypatch.setattr(runs.docker_cli, "resolve_image", boom)
    assert runs.cmd_export(args) == 2
    err = capsys.readouterr().err
    assert err.startswith("error: cannot resolve image 'img': no such image ")
    _assert_spelled(err)


def test_transcript_file_holds_no_raw_reordering_characters(tmp_path):
    from dirtywork.transcript import Transcript
    path = tmp_path / "t.jsonl"
    t = Transcript(path)
    t.write("tool_result", output="a" + "b".join(DANGEROUS) + "c")
    t.close()
    line = path.read_text(encoding="utf-8").strip()
    for ch in DANGEROUS:
        assert ch not in line
    for spelled in ("\\u009b", "\\u007f", "\\u061c", "\\u200e", "\\u2028", "\\u202e", "\\u2066"):
        assert spelled in line
    assert json.loads(line)["output"] == "a" + "b".join(DANGEROUS) + "c"


LONE = "a\ud800b\udcffc"      # half of a character: json.loads accepts it, a UTF-8 stream does not


def test_a_lone_surrogate_is_spelled_out_and_a_whole_character_stays():
    assert termtext.safe_text(LONE + "\U0001f600") == "a\\ud800b\\udcffc\U0001f600"
    assert json.loads(termtext.safe_json(json.dumps(LONE, ensure_ascii=False))) == LONE


def test_transcript_file_takes_a_lone_surrogate(tmp_path):
    from dirtywork.transcript import Transcript
    t = Transcript(tmp_path / "t.jsonl")
    t.write("assistant", text=LONE)
    t.close()
    assert json.loads((tmp_path / "t.jsonl").read_text(encoding="utf-8"))["text"] == LONE


@pytest.mark.parametrize("command", ["list", "show", "end"])
def test_a_lone_surrogate_in_a_record_does_not_stop_a_command(command, tmp_path, monkeypatch, capsys):
    end = {"event": "run_end", "status": LONE}
    if command == "end":
        assert _end(tmp_path, monkeypatch, events=[end]) == 0
    else:
        no_docker(monkeypatch)
        _docker_record(tmp_path, monkeypatch, branch=LONE, task=LONE, status=LONE)
        assert m.main(["runs", command, *(["s1"] if command == "show" else [])]) == 0
    capsys.readouterr().out.encode("utf-8")


def test_transcript_file_keeps_ordinary_non_ascii_text_raw(tmp_path):
    from dirtywork.transcript import Transcript
    path = tmp_path / "t.jsonl"
    text = "caf\u00e9 \u4e16\u754c \U0001f468\u200d\U0001f469"
    t = Transcript(path)
    t.write("tool_result", output=text)
    t.close()
    line = path.read_text(encoding="utf-8").strip()
    assert text in line
    assert json.loads(line)["output"] == text


def test_safe_json_round_trips_random_strings():
    rng = random.Random(20261211)
    alphabet = list("abc XYZ019 \t\n\r") + list(DANGEROUS) + ['"', "\\", "\x00", "\x1b", "\u00e9", "\u4e16", "\u200d", "\U0001f600"]
    for _ in range(300):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 40)))
        out = termtext.safe_json(json.dumps(s, ensure_ascii=False))
        assert json.loads(out) == s
        assert not any(ch in out for ch in DANGEROUS)


def test_runs_export_cleanup_messages_are_spelled_out_on_one_line(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), volume=WITH_NEWLINE)
    monkeypatch.setattr(runs.docker_args, "container_name", lambda slug: WITH_NEWLINE)
    monkeypatch.setattr(runs.workspace, "host_read_tree", lambda worktree: None)
    monkeypatch.setattr(runs, "_clean_docker_resource",
                        lambda kind, name, repo, slug, log:
                        log.append(("removed-container" if kind == "container" else "skip-volume", name)))
    assert runs.cmd_export(args) == 0
    _assert_lines(capsys.readouterr().err, "removed leftover export container x\\n",
                  "warning: the work is exported, but docker volume x\\n")


@pytest.mark.parametrize("command", ["show", "verdict", "note", "review_start", "snapshot", "export"])
def test_a_refused_slug_is_spelled_out_on_one_line(command, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    args = argparse.Namespace(slug=WITH_NEWLINE, verdict="accept", note=None, review_seconds=1, text="t")
    assert getattr(runs, "cmd_" + command)(args) == 2
    _assert_lines(capsys.readouterr().err, "error: ")


# Git accepts this as a branch name.
BRANCH = "dirtywork/a\u009b31m\u202eb"
BRANCH_SPELLED = "dirtywork/a\\x9b31m\\u202eb"


def test_runs_snapshot_line_spells_out_the_branch(tmp_path, monkeypatch, capsys):
    _resumable(tmp_path, monkeypatch, branch=BRANCH)
    monkeypatch.setattr(runs, "snapshot_worktree", lambda *a, **k: "abc")
    assert _snapshot("s1") == 0
    assert capsys.readouterr().out == f"snapshot abc on {BRANCH_SPELLED}\n"


def test_branch_from_snapshot_line_spells_out_the_branch(tmp_path, monkeypatch, capsys):
    _resumable(tmp_path, monkeypatch, branch=BRANCH)
    monkeypatch.setattr(m, "host_worktree_dirty", lambda w: True)
    monkeypatch.setattr(m, "snapshot_worktree", lambda *a, **k: "abc")
    m._resolve_branch_from(argparse.Namespace(branch_from="@s1"))
    assert capsys.readouterr().err == f"snapshot abc on {BRANCH_SPELLED} (from @s1)\n"


def test_docker_warning_is_spelled_out_on_one_line(capsys):
    docker_cli._warn(WITH_NEWLINE + " is a locally built image")
    _assert_lines(capsys.readouterr().err, "warning: x\\n")


def _resume(tmp_path, monkeypatch, *, files=False, later=False, volume_exists=None, args=None, **record):
    """`resume s1` up to its own refusals, for a run whose run.json holds `record`."""
    worktree = _resumable(tmp_path, monkeypatch, **record)
    if files:
        (worktree / "file.txt").write_text("work")
    if later:
        _later_run(tmp_path, worktree, "z" + WITH_NEWLINE)    # not the slug of the run itself
    if volume_exists is not None:
        monkeypatch.setattr(runs.docker_cli, "volume_exists", lambda name: volume_exists)
    return _main_refuses(lambda: m._load_resume_target(
        argparse.Namespace(run="s1", **(args or {}))))


_UNEXPORTED = {"slug": WITH_NEWLINE, "volume": WITH_NEWLINE}

# A run with no finished export -> the arguments of _resume, and words only that refusal says.
UNEXPORTED_RESUMES = {
    "volume, empty worktree": ({"volume_exists": True}, "not in the worktree"),
    "volume, later run": ({"volume_exists": True, "files": True, "later": True}, "may hold the work of run z"),
    "volume, first run with files": ({"volume_exists": True, "files": True}, "may hold only a part"),
    "volume, resumed run with files": (
        {"volume_exists": True, "files": True, "resumed_from": "s0"}, "it moves what is in the worktree"),
    "no volume, empty worktree": ({"volume_exists": False}, "nothing to resume from"),
    "no volume, resumed run with files": (
        {"volume_exists": False, "files": True, "resumed_from": WITH_NEWLINE}, "it cannot be exported"),
}


@pytest.mark.parametrize("case", UNEXPORTED_RESUMES)
def test_resume_of_an_unexported_run_refuses_on_one_line(case, tmp_path, monkeypatch, capsys):
    arguments, words = UNEXPORTED_RESUMES[case]
    assert _resume(tmp_path, monkeypatch, **_UNEXPORTED, **arguments) == 2
    err = capsys.readouterr().err
    _assert_lines(err, "error: run x\\n")
    assert words in err


def test_resume_warning_and_provider_refusal_are_one_line_each(tmp_path, monkeypatch, capsys):
    assert _resume(tmp_path, monkeypatch, **_UNEXPORTED, volume_exists=False, files=True, later=True,
                   args={"provider": "ollama"}) == 2
    _assert_lines(capsys.readouterr().err, "warning: run x\\n", "error: run x\\n")


@pytest.mark.parametrize("status", ["completed", "unchanged"])
def test_resume_feedback_refusal_is_one_line(status, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, "_load_feedback", lambda args: None)
    args = {name: None for name in ("tmp_size", "gitdir_size", "home_size", "allow_commit", "max_tokens")}
    args.update(provider=None, model="m", image="i")
    assert _resume(tmp_path, monkeypatch, slug=WITH_NEWLINE, status=status, args=args) == 2
    _assert_lines(capsys.readouterr().err, "error: run 'x\\n")


def test_resume_base_commit_refusal_is_one_line(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(m, "commit_exists", lambda *a: False)
    prior = {"repo": str(tmp_path / WITH_NEWLINE), "base_commit": WITH_NEWLINE}
    assert _main_refuses(lambda: m._workspace_resume(argparse.Namespace(), prior, 1, "x")) == 2
    _assert_lines(capsys.readouterr().err, "error: base commit x\\n")


def test_resume_of_a_repo_that_is_gone_refuses_on_one_line(tmp_path, monkeypatch, capsys):
    _resumable(tmp_path, monkeypatch, repo=str(tmp_path / WITH_NEWLINE))
    monkeypatch.setattr(m, "check_resumable", lambda prior: None)
    assert m.main(["resume", "s1"]) == 2
    _assert_lines(capsys.readouterr().err, "error: ")


def test_model_refusal_is_one_line(monkeypatch, capsys):
    class P(DictProvider):
        def list_models(self):
            return ["ok"]
    patch_provider(monkeypatch, m, lambda base_url=None: P(base_url))
    args = argparse.Namespace(base_url="http://x/v1", provider="openai", model=WITH_NEWLINE)
    assert _main_refuses(lambda: m._preflight_llm(args)) == 2
    _assert_lines(capsys.readouterr().err, "error: model 'x\\n")


def _image_error(text):
    error = m.DockerError(text)
    error.preflight_step = "image"
    return error


# The preflight error -> how the line with its hint begins.
PREFLIGHT_ERRORS = {
    "daemon": (m.DockerError(WITH_NEWLINE), "Docker is the default sandbox"),
    "image": (_image_error(WITH_NEWLINE), "Build or pull "),
    "workspace": (WorkspaceError(WITH_NEWLINE), "Check that "),
}


@pytest.mark.parametrize("case", PREFLIGHT_ERRORS)
def test_docker_preflight_refusal_is_the_error_and_its_hint(case, tmp_path, monkeypatch, capsys):
    error, hint = PREFLIGHT_ERRORS[case]
    monkeypatch.setattr(m, "_docker_preflight", _raises(error))
    assert _main_refuses(lambda: m._docker_preflight_or_fail(tmp_path, "img")) == 2
    err = capsys.readouterr().err
    _assert_spelled(err)
    assert err.startswith("error: x\\n") and err.count("\n") == 2, err
    assert err.split("\n")[1].startswith(hint), err


@pytest.mark.parametrize("make", [m.DockerError, _image_error], ids=["daemon", "image"])
def test_the_line_feed_that_ends_dockers_text_is_not_shown(make, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(m, "_docker_preflight", _raises(make("docker version failed: is it running?\n")))
    assert _main_refuses(lambda: m._docker_preflight_or_fail(tmp_path, "img")) == 2
    first, hint, end = capsys.readouterr().err.split("\n")
    assert first == "error: docker version failed: is it running?" and hint and not end


def test_the_transcript_and_worktree_lines_are_one_line_each(tmp_path, monkeypatch, capsys):
    folder = tmp_path / NAME
    folder.mkdir()
    repo = _docker_run(folder, monkeypatch)
    m.main(["run", "--repo", str(repo), "some task"])
    err = capsys.readouterr().err
    assert not RAW.search(err)
    for start in ("transcript: ", "worktree:   "):
        line, = [ln for ln in err.split("\n") if ln.startswith(start)]
        assert "\\u202e" in line and ("s-task" in line or "some-task" in line), line


def test_the_context_window_warning_is_one_line(monkeypatch, capsys):
    monkeypatch.delenv("DIRTYWORK_CONTEXT_WINDOW", raising=False)
    m._resolve_context_window(argparse.Namespace(model=WITH_NEWLINE, context_window=None, max_tokens=1))
    _assert_lines(capsys.readouterr().err, "warning: no known context window for 'x\\n")


@pytest.mark.parametrize("command", ["runs snapshot", "run --branch-from"])
def test_a_failed_snapshot_is_one_line(command, tmp_path, monkeypatch, capsys):
    _resumable(tmp_path, monkeypatch)
    for module in (runs, m):
        monkeypatch.setattr(module, "snapshot_worktree", _raises(WorkspaceError(WITH_NEWLINE)))
    monkeypatch.setattr(m, "host_worktree_dirty", lambda w: True)
    assert COMMANDS[command]("s1") == 2
    _assert_lines(capsys.readouterr().err, "error: x\\n")


def test_a_worktree_that_cannot_be_created_is_one_line(tmp_path, monkeypatch, capsys):
    repo = _docker_run(tmp_path, monkeypatch)
    monkeypatch.setattr(m, "create_worktree", _raises(WorkspaceError(WITH_NEWLINE)))
    assert m.main(["run", "--repo", str(repo), "--context-window", "32768", "some task"]) == 2
    _assert_lines(capsys.readouterr().err, "error: x\\n")


def test_an_image_name_cannot_add_a_line_to_the_resolve_error(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), image=WITH_NEWLINE)
    monkeypatch.setattr(runs.docker_cli, "resolve_image", _raises(RuntimeError("first\nsecond")))
    assert runs.cmd_export(args) == 2
    err = capsys.readouterr().err
    _assert_spelled(err)
    first, second, end = err.split("\n")
    assert first.startswith("error: cannot resolve image 'x\\n") and first.endswith("': first"), err
    assert second == "second" and not end      # docker's own lines are kept


def test_the_volume_that_stays_after_an_export_is_named_on_one_line(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), volume=WITH_NEWLINE)
    monkeypatch.setattr(runs.workspace, "host_read_tree", lambda worktree: None)

    def stays(kind, name, repo, slug, log, **kwargs):
        if kind == "volume":
            log.append(("skip-volume", name))
    monkeypatch.setattr(runs, "_clean_docker_resource", stays)
    assert runs.cmd_export(args) == 0
    err = capsys.readouterr().err
    _assert_lines(err, "warning: the work is exported, but docker volume x\\n")
    assert "volume is in use" in err


def test_the_ways_on_from_a_refused_export_are_on_the_same_line(tmp_path, monkeypatch, capsys):
    args = _export_setup(tmp_path, monkeypatch, RunArtifacts(export_status="ok"), pristine=False,
                         worktree=WITH_NEWLINE, volume=WITH_NEWLINE,
                         export_status="export_failed: too big")
    monkeypatch.setattr(runs.docker_cli, "volume_exists", lambda name: True)
    assert runs.cmd_export(args) == 2
    err = capsys.readouterr().err
    _assert_lines(err, "error: worktree ")
    assert "Either move everything" in err and "volume is in use" in err


@pytest.mark.parametrize("kind,record", [("volume", {"export_status": "ok"}),
                                         ("container", {"container": "c", "volume": None})])
def test_dockers_reply_to_a_refused_removal_is_on_the_skip_line(kind, record, tmp_path, monkeypatch, capsys):
    _docker_record(tmp_path, monkeypatch, **record)
    label = f"s1\t{docker_args.repo_label(tmp_path)}".encode()
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, **k: (
        Captured(1, WITH_NEWLINE.encode(), False, False) if "rm" in argv[:2]
        else Captured(0, label, False, False)))
    assert _clean() == 1
    out = capsys.readouterr().out
    _assert_lines(out, f"skip-{kind}: ", "kept-worktree: ", "kept-run-dir: ")
    assert "docker did not remove it: x\\n" in out.split("\n")[0]


# Why a line asks for --force -> its start.
ASKS_FOR_FORCE = {"dirty": "skip-worktree: ", "dead host process": "skip: 's1': status is 'running' "}


@pytest.mark.parametrize("why", ASKS_FOR_FORCE)
def test_what_force_removes_is_named_on_the_line_that_asks_for_it(why, tmp_path, monkeypatch, capsys):
    # no line break: git's .git file cannot name a folder that has one
    folder = tmp_path / storable("a\x1b[31m\u202eb")
    folder.mkdir()
    repo = _repo(folder)
    worktree = repo / ".worktrees" / "dw-s1"
    subprocess.run(["git", "-C", str(repo), "worktree", "add", "-b", "b", str(worktree)],
                   capture_output=True, check=True)
    (worktree / "new.txt").write_text("work")
    runs.stash_dir_for(worktree, "s1").mkdir()
    extra = {"status": "running", "host_pid": 999999} if why == "dead host process" else {}
    _docker_record(tmp_path, monkeypatch, worktree=str(worktree), repo=str(repo), sandbox="none",
                   volume=None, **extra)
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
    assert _clean() == 1
    out = capsys.readouterr().out
    starts = [ASKS_FOR_FORCE[why]]
    if why == "dirty":
        starts += ["kept-stash: ", "kept-run-dir: "]
    lines = out.split("\n")
    assert lines.pop() == "" and len(lines) == len(starts) and not RAW.search(out), repr(out)
    assert all(line.startswith(start) for line, start in zip(lines, starts)), out
    assert "it removes the worktree " in lines[0] and "look at it or move it first" in lines[0]
    assert lines[0].split("it removes")[1].count(FOLDER_SPELLED) == 2, out  # worktree and stash
