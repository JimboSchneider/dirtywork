from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import pytest

from dirtywork.__main__ import build_system_prompt, main
from dirtywork.resume import process_start
from dirtywork.sandbox.docker_cli import DockerError

from .fake_docker import no_docker
from .provider_doubles import (DictProvider, PreflightProvider, patch_provider,
                               text_body, tool_call_body)

# Fix item 3: the six 0.8 evidence keys plus changed must be present -- with
# these null/empty defaults -- on EVERY stdout payload, including the two
# failure paths where runner.run() never returns.
_DEFAULT_EVIDENCE = {
    "stuck_on": None,
    "files_changed": [],
    "files_changed_truncated": False,
    "last_tool_result": None,
    "last_assistant_text": None,
    "verify": None,
    "trimmed_turns": 0,
    "timeouts": 0,
    "truncations": 0,
    "changed": None,
}


def _assert_default_evidence_keys(payload: dict) -> None:
    for key, default in _DEFAULT_EVIDENCE.items():
        assert key in payload, f"{key!r} missing from payload"
        assert payload[key] == default, f"{key!r} was {payload[key]!r}, expected {default!r}"


def _assert_context_window_source_is_a_string(payload: dict) -> None:
    """context_window_source (0.9, spec §6) is resolved in preflight and is a
    real string on every failure path _fail_setup/_fail_run can reach --
    unlike the _DEFAULT_EVIDENCE keys, `_emit_result`'s bare seed for it
    (None) is not what these paths actually carry, so it is asserted
    separately rather than folded into that dict's exact-equality check."""
    assert "context_window_source" in payload, "'context_window_source' missing from payload"
    assert isinstance(payload["context_window_source"], str), (
        f"context_window_source was {payload['context_window_source']!r}, expected a string")


def test_emit_result_seeds_the_contract_keys_with_defaults():
    import dirtywork.__main__ as m
    payload = m._emit_result(
        status="sandbox_error", worktree=Path("/wt"), branch="b",
        transcript_path=Path("/t.jsonl"), run_dir=Path("/rd"), turns=None,
        usage={}, final_message="boom", provider="openai",
    )
    _assert_default_evidence_keys(payload)
    # extras still override the defaults (order matters: seed, then update)
    payload2 = m._emit_result(
        status="completed", worktree=Path("/wt"), branch="b",
        transcript_path=Path("/t.jsonl"), run_dir=Path("/rd"), turns=1,
        usage={}, final_message="ok", provider="openai",
        stuck_on={"command": "x"}, files_changed=["a.py"],
        files_changed_truncated=True, last_tool_result={"tool": "bash"},
        last_assistant_text="done", verify={"passed": True},
    )
    assert payload2["stuck_on"] == {"command": "x"}
    assert payload2["files_changed"] == ["a.py"]
    assert payload2["files_changed_truncated"] is True
    assert payload2["last_tool_result"] == {"tool": "bash"}
    assert payload2["last_assistant_text"] == "done"
    assert payload2["verify"] == {"passed": True}


def test_main_docker_preflight_failure_exits_2_with_hint(tmp_path, monkeypatch, capsys):
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)

    def boom(*a, **k):
        raise DockerError("Cannot connect to the Docker daemon")

    monkeypatch.setattr(m, "docker_version", boom)

    rc = m.main(["run", "--repo", str(repo), "some task"])  # --sandbox defaults to docker

    assert rc == 2
    err = capsys.readouterr().err
    assert "Docker" in err
    assert "Start Docker Desktop" in err
    assert "--sandbox none" in err


def test_main_docker_preflight_image_failure_exits_2_with_image_hint(tmp_path, monkeypatch, capsys):
    # Fix item 6: an image resolution failure (unpullable image, pinned-digest
    # mismatch) is NOT the daemon's fault -- the exit-2 hint must not tell the
    # operator to start Docker Desktop (it's already running; docker_version
    # succeeded). It should point at building/pulling the image or --image.
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)
    monkeypatch.setattr(m, "docker_version", lambda *a, **k: "29.7.2")  # daemon IS reachable

    def boom(*a, **k):
        raise DockerError("docker pull dirtywork/worker:0.4 failed: manifest unknown")

    monkeypatch.setattr(m, "resolve_image", boom)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 2
    err = capsys.readouterr().err
    assert "manifest unknown" in err
    assert "Start Docker Desktop" not in err
    assert "--image" in err
    assert "--sandbox none" in err


def test_main_docker_mode_happy_path_with_fake_sandbox(tmp_path, monkeypatch, capsys):
    # Real coverage of the finalize path (fix item 7): Runner.run is NOT
    # monkeypatched away here -- a fake LLM client drives it for real (one
    # tool call, then a plain completion), so finalize() is actually invoked
    # by Runner.finish() rather than skipped by short-circuiting the loop.
    import subprocess
    import dirtywork.__main__ as m
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(m, "docker_version", lambda *a, **k: "29.7.2")
    monkeypatch.setattr(m, "resolve_image", lambda *a, **k: "dirtywork/worker@sha256:" + "a" * 64)
    monkeypatch.setattr(m, "validate_objects_dir", lambda repo: repo / ".git" / "objects")
    # the pre-worktree collision check inspects the container/volume names;
    # rc 1 == "no such object" == no collision
    from dirtywork.procs import Captured
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    class FakeWatchdog:
        def start(self):
            pass

    class FakeDockerSandbox:
        # Delegate to the real static method instead of re-implementing the
        # collision-check logic in a test double.
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            self.cfg = cfg
            self.run_dir = run_dir
            self.uid = 501
            self.gid = 20
            self.image_ref = image_ref
            self.watchdog = FakeWatchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            pass

        def stop(self):
            pass

        def read_file(self, path: str, offset: int = 0, limit: int = 400) -> str:
            return ""

        def write_file(self, path: str, content: str) -> str:
            return ""

        def edit_file(self, path: str, old_string: str, new_string: str) -> str:
            return ""

        def list_dir(self, path: str = ".") -> str:
            return ""

        def grep(self, pattern: str, path: str = ".", glob: str | None = None,
                 timeout: int = 30) -> str:
            return ""

        def bash(self, command: str, timeout: int = 120) -> str:
            return ""

        def finalize(self):
            return RunArtifacts(export_status="ok", diff_stat="1 file changed")

    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class WritingFakeClient(DictProvider):
        def reply(self, model, messages, tools):
            if self.calls == 1:
                return {"choices": [{"message": {
                    "role": "assistant", "content": None,
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "write_file",
                                                  "arguments": json.dumps(
                                                      {"path": "hi.txt", "content": "hi\n"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, lambda base_url=None: WritingFakeClient(base_url))

    rc = m.main(["run", "--repo", str(repo), "some task"])  # --sandbox defaults to docker

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["schema_version"] == 2
    assert "run_dir" in payload
    assert payload["status"] == "completed"

    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "completed"
    assert run_json["export_status"] == "ok"
    # image_digest is provenance (the registry digest from RepoDigests, or
    # None for a locally-built/never-pulled image) -- distinct from the
    # image_ref (Id) actually used to run the container. The fake
    # docker_cli.run above returns rc=1 for every call, so
    # image_repo_digest() can't inspect RepoDigests and falls back to None.
    assert run_json["image_digest"] is None

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_start = next(e for e in events if e["event"] == "run_start")
    assert run_start["sandbox"]["backend"] == "docker"
    assert run_start["sandbox"]["image"] == m.DEFAULT_IMAGE
    assert run_start["sandbox"]["image_digest"] is None
    run_end = next(e for e in events if e["event"] == "run_end")
    assert run_end["export_status"] == "ok"
    assert run_end["diff_stat"] == "1 file changed"


def test_guard_off_prints_one_stderr_line(tmp_path, monkeypatch, capsys):
    # Spec #66 §4.1/§4.3: a sandbox whose bash can't produce a fingerprint
    # (here, FakeDockerSandbox.bash always returns "") turns the change
    # guard off for the whole run. main() surfaces that exactly once, as a
    # single stderr line -- never silently, never more than once.
    import subprocess
    import dirtywork.__main__ as m
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(m, "docker_version", lambda *a, **k: "29.7.2")
    monkeypatch.setattr(m, "resolve_image", lambda *a, **k: "dirtywork/worker@sha256:" + "a" * 64)
    monkeypatch.setattr(m, "validate_objects_dir", lambda repo: repo / ".git" / "objects")
    from dirtywork.procs import Captured
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    class FakeWatchdog:
        def start(self):
            pass

    class FakeDockerSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            self.cfg = cfg
            self.run_dir = run_dir
            self.uid = 501
            self.gid = 20
            self.image_ref = image_ref
            self.watchdog = FakeWatchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            pass

        def stop(self):
            pass

        def read_file(self, path: str, offset: int = 0, limit: int = 400) -> str:
            return ""

        def write_file(self, path: str, content: str) -> str:
            return ""

        def edit_file(self, path: str, old_string: str, new_string: str) -> str:
            return ""

        def list_dir(self, path: str = ".") -> str:
            return ""

        def grep(self, pattern: str, path: str = ".", glob: str | None = None,
                 timeout: int = 30) -> str:
            return ""

        def bash(self, command: str, timeout: int = 120) -> str:
            return ""      # never a valid fingerprint -> guard off for this run

        def finalize(self):
            return RunArtifacts(export_status="ok", diff_stat="1 file changed")

    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class WritingFakeClient(DictProvider):
        def reply(self, model, messages, tools):
            if self.calls == 1:
                return {"choices": [{"message": {
                    "role": "assistant", "content": None,
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "write_file",
                                                  "arguments": json.dumps(
                                                      {"path": "hi.txt", "content": "hi\n"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, lambda base_url=None: WritingFakeClient(base_url))

    rc = m.main(["run", "--repo", str(repo), "some task"])  # --sandbox defaults to docker
    assert rc == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["status"] == "completed"

    guard_lines = [line for line in captured.err.splitlines()
                  if line.startswith("dirtywork: change guard off: ")]
    assert len(guard_lines) == 1, captured.err


def _docker_mode_scaffold(tmp_path, monkeypatch):
    """Shared setup for the docker-mode CLI tests below: a one-commit repo,
    LM Studio and docker preflight faked, run dir under tmp_path. Returns
    (module, repo)."""
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)
    monkeypatch.setattr(m, "docker_version", lambda *a, **k: "29.7.2")
    monkeypatch.setattr(m, "resolve_image", lambda *a, **k: "dirtywork/worker@sha256:" + "a" * 64)
    monkeypatch.setattr(m, "validate_objects_dir", lambda repo: repo / ".git" / "objects")
    return m, repo


def test_main_docker_build_sandbox_passes_preflight_image_ref(tmp_path, monkeypatch, capsys):
    # Fix item 2: _docker_preflight already resolved the image to its local
    # Id (for EXECUTION) before anything is created -- _build_sandbox must
    # hand that exact same value to DockerSandbox's constructor, so start()
    # doesn't spend a second `docker image inspect`/`pull` round trip
    # resolving it again. image_digest (run.json, PROVENANCE only) is a
    # separate value from image_repo_digest() -- None here since the fake
    # docker_cli.run below returns rc=1 for every call, so RepoDigests can't
    # be inspected.
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    constructed_with = []

    class FakeWatchdog:
        def start(self):
            pass

    class FakeDockerSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            constructed_with.append(image_ref)
            self.uid, self.gid = 501, 20
            self.watchdog = FakeWatchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            pass

        def stop(self):
            pass

        def read_file(self, path, offset=0, limit=400):
            return ""

        def write_file(self, path, content):
            return ""

        def edit_file(self, path, old_string, new_string):
            return ""

        def list_dir(self, path="."):
            return ""

        def grep(self, pattern, path=".", glob=None, timeout=30):
            return ""

        def bash(self, command, timeout=120):
            return ""

        def finalize(self):
            return RunArtifacts(export_status="ok")

    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    preflight_image_ref = "dirtywork/worker@sha256:" + "a" * 64  # whatever resolve_image returned
    assert constructed_with == [preflight_image_ref]  # the exact value _build_sandbox passed in
    assert run_json["image_digest"] is None  # provenance, resolved separately from image_ref


def _install_immediate_done_docker_fakes(m, monkeypatch, *, constructed_with=None, cfgs=None):
    """Shared plumbing for the two image_pinned tests below: a
    FakeDockerSandbox that records the image_ref it was constructed with (if
    a list is given) and completes start()/finalize() as no-ops, plus an
    LM Studio client that replies "done" on the first turn -- just enough
    for main() to reach rc 0 and a written run.json without a real Docker
    daemon or a real LLM. `cfgs`, if given, collects the DockerConfig each
    fake sandbox was constructed with."""
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox

    class FakeWatchdog:
        def start(self):
            pass

    class FakeDockerSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            if constructed_with is not None:
                constructed_with.append(image_ref)
            if cfgs is not None:
                cfgs.append(cfg)
            self.uid, self.gid = 501, 20
            self.watchdog = FakeWatchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            pass

        def stop(self):
            pass

        def read_file(self, path, offset=0, limit=400):
            return ""

        def write_file(self, path, content):
            return ""

        def edit_file(self, path, old_string, new_string):
            return ""

        def list_dir(self, path="."):
            return ""

        def grep(self, pattern, path=".", glob=None, timeout=30):
            return ""

        def bash(self, command, timeout=120):
            return ""

        def finalize(self):
            return RunArtifacts(export_status="ok")

    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)


def test_main_docker_custom_image_skips_pinning(tmp_path, monkeypatch, capsys):
    # Item 3: a user-supplied --image is never pinned, even when
    # PINNED_DIGEST is set for the default image -- the operator chose this
    # image deliberately. resolve_image must be called with pinned_digest
    # None for it (not skipped, so any image still resolves/warns/errors
    # exactly as it would for a bare "no pin configured" run -- it just
    # never compares against PINNED_DIGEST).
    from dirtywork.procs import Captured
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_args, "PINNED_DIGEST", "sha256:" + "f" * 64)

    calls = []

    def fake_resolve_image(image, *, pinned_digest=None, run=None):
        calls.append((image, pinned_digest))
        return "sha256:" + "b" * 64

    monkeypatch.setattr(m, "resolve_image", fake_resolve_image)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))
    _install_immediate_done_docker_fakes(m, monkeypatch)

    rc = m.main(["run", "--repo", str(repo), "--image", "custom-image:latest", "some task"])

    assert rc == 0
    assert calls == [("custom-image:latest", None)]  # pin not passed for a custom image
    payload = json.loads(capsys.readouterr().out)
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["image_pinned"] is False


def test_main_docker_run_json_records_image_pinned_true_for_pulled_default_image(
        tmp_path, monkeypatch, capsys):
    # Item 3: image_pinned is true only when the pin was actually enforced
    # against a pulled default image -- i.e. --image was not given (so the
    # default image is used) AND the image has a RepoDigests entry matching
    # PINNED_DIGEST (a locally built image with no RepoDigests would warn,
    # not enforce -- see test_docker_cli.py's local-build test).
    from dirtywork.procs import Captured
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    pinned = "sha256:" + "a" * 64
    monkeypatch.setattr(m.docker_args, "PINNED_DIGEST", pinned)
    name = m.DEFAULT_IMAGE.rsplit(":", 1)[0]
    repo_digest = f"{name}@{pinned}"

    def fake_docker_cli_run(argv, *, timeout, stdin=None):
        if argv[:2] == ["image", "inspect"]:
            return Captured(0, json.dumps([repo_digest]).encode(), False, False)
        return Captured(1, b"", False, False)  # container/volume collision checks: not found

    monkeypatch.setattr(m.docker_cli, "run", fake_docker_cli_run)
    _install_immediate_done_docker_fakes(m, monkeypatch)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["image_digest"] == repo_digest
    assert run_json["image_pinned"] is True


def test_main_docker_name_collision_exits_2_and_creates_nothing(tmp_path, monkeypatch, capsys):
    import subprocess
    from dirtywork.procs import Captured
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    # `docker container inspect dw-<slug>` succeeds → the name is taken
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(0, b"[{}]", False, False))

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 2
    err = capsys.readouterr().err
    assert "already exists" in err
    assert "docker rm -f" in err and "docker volume rm" in err
    assert not (tmp_path / "runs").exists() or not any((tmp_path / "runs").iterdir())
    wl = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"],
                        capture_output=True, text=True).stdout
    assert wl.count("worktree ") == 1  # only the main checkout


def test_main_docker_start_failure_is_sandbox_error_exit_1(tmp_path, monkeypatch, capsys):
    import subprocess
    from dirtywork.procs import Captured
    from dirtywork.sandbox import SandboxError
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    class BoomSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            self.uid, self.gid = 501, 20
            self.stopped = False

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            raise SandboxError("in-container git init failed: rc 128")

        def stop(self):
            self.stopped = True

    monkeypatch.setattr(m, "DockerSandbox", BoomSandbox)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "sandbox_error"
    assert "git init failed" in payload["final_message"]
    assert payload["turns"] is None
    _assert_default_evidence_keys(payload)  # fix item 3: _fail_setup path
    _assert_context_window_source_is_a_string(payload)
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "sandbox_error"

    # Binding adjustment #1 / fix item 4: a docker setup failure must not
    # orphan the worktree + branch create_worktree already made.
    slug = Path(payload["run_dir"]).name
    assert not (repo / ".worktrees" / f"dw-{slug}").exists()
    branch_check = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet",
         f"refs/heads/dirtywork/{slug}"],
        capture_output=True,
    )
    assert branch_check.returncode != 0


def test_main_docker_sandbox_error_mid_run_exits_1(tmp_path, monkeypatch, capsys):
    # Fix item 8 / release-gate coverage: stands in for the spec's Task 16
    # case 3, "Docker daemon unavailable mid-run" -- a controller ruling
    # noted that scenario cannot be reproduced in a unit test by actually
    # killing the daemon, so this drives the same observable contract with a
    # fake DockerSandbox whose bash() raises SandboxError("daemon
    # unreachable") on the first tool call, after start() already succeeded.
    # Runner.run()'s own `except SandboxError` (not a re-raise main() has to
    # catch) converts this to status sandbox_error and still calls
    # finalize() (best effort) via Runner.finish() before returning. The
    # worktree must NOT be removed: unlike a preflight-shaped failure
    # (_fail_setup, exercised by test_main_docker_start_failure_is_
    # sandbox_error_exit_1 above), the run had already begun, so main()
    # never reaches the rollback path.
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts, SandboxError
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    finalize_calls = []

    def finalize(self):
        finalize_calls.append(1)
        return RunArtifacts(export_status="ok")

    def boom_bash(self, command, timeout=120):
        raise SandboxError("daemon unreachable")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    FakeDockerSandbox.bash = boom_bash
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class OneBashCallClient(DictProvider):
        def reply(self, model, messages, tools):
            return {"choices": [{"message": {
                "role": "assistant", "content": None,
                "tool_calls": [{"id": "c1", "type": "function",
                                 "function": {"name": "bash",
                                              "arguments": json.dumps({"command": "echo hi"})}}],
            }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, OneBashCallClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "sandbox_error"
    assert "daemon unreachable" in payload["final_message"]
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "sandbox_error"
    assert finalize_calls == [1]  # finalize attempted best-effort, per the docker error path

    slug = Path(payload["run_dir"]).name
    assert (repo / ".worktrees" / f"dw-{slug}").exists()  # NOT removed -- the run had begun


def _fake_docker_sandbox_class(RealDockerSandbox, *, finalize):
    """Shared skeleton for the fake DockerSandbox classes below: a real
    check_name_collision, a no-op start/stop, and just enough of the tool
    surface for ToolExecutor to dispatch a write_file call. `finalize` is
    the body of the fake's finalize() method."""

    class FakeDockerSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            self.cfg = cfg
            self.uid, self.gid = 501, 20
            self.volume = "dw-fake-work"
            self.image_ref = image_ref
            self.stopped = False

            class FakeWatchdog:
                def start(self):
                    pass

            self.watchdog = FakeWatchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            pass

        def stop(self):
            self.stopped = True

        def read_file(self, path, offset=0, limit=400):
            return ""

        def write_file(self, path, content):
            return ""

        def edit_file(self, path, old_string, new_string):
            return ""

        def list_dir(self, path="."):
            return ""

        def grep(self, pattern, path=".", glob=None, timeout=30):
            return ""

        def bash(self, command, timeout=120):
            return ""

    FakeDockerSandbox.finalize = finalize
    return FakeDockerSandbox


def test_main_docker_llm_error_after_start_finalizes_before_stop(tmp_path, monkeypatch, capsys):
    # Fix item 5: an LLMError raised by client.chat() is not caught inside
    # Runner.run()'s own try/except, so it escapes to main()'s exception
    # handler. By then the sandbox has started and the agent already ran one
    # tool call -- finalize() must still be attempted (best effort) before
    # `finally: sandbox.stop()` would otherwise discard the volume.
    from dirtywork.llm import LLMError
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    finalize_calls = []

    def finalize(self):
        finalize_calls.append(1)
        return RunArtifacts(export_status="ok")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class FlakyClient(DictProvider):
        def reply(self, model, messages, tools):
            if self.calls == 1:
                return {"choices": [{"message": {
                    "role": "assistant", "content": None,
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "write_file",
                                                  "arguments": json.dumps(
                                                      {"path": "hi.txt", "content": "hi\n"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
            raise LLMError("connection dropped")

    patch_provider(monkeypatch, m, FlakyClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "model_error"
    assert payload["export_status"] == "ok"
    assert finalize_calls == [1]


def test_main_docker_firewall_denial_counter_survives_llm_error(tmp_path, monkeypatch, capsys):
    # Spec #138 §2/§7: turn 1's bash `git push` is denied by the Firewall
    # gate before the registry ever sees it; turn 2's LLMError escapes
    # Runner.run() into main()'s exception handler, same as the neighbour
    # test above -- the denial the runner already recorded must survive
    # onto both run.json and the stdout payload via _fail_run(runner=...).
    from dirtywork.llm import LLMError
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    def finalize(self):
        return RunArtifacts(export_status="ok")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class FlakyClient(DictProvider):
        def reply(self, model, messages, tools):
            if self.calls == 1:
                return tool_call_body("bash", {"command": "git push"}, call_id="c1")
            raise LLMError("connection dropped")

    patch_provider(monkeypatch, m, FlakyClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "model_error"
    assert payload["firewall_denials"] == 1
    assert payload["firewall_internal_errors"] == 0
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["firewall_denials"] == 1
    assert run_json["firewall_internal_errors"] == 0


def test_main_docker_export_failed_status_from_finalize_result(tmp_path, monkeypatch, capsys):
    # Fix item 6, trigger 1: Runner.run() completes normally and finalize()
    # (called inside Runner.finish()) returns an export_status that starts
    # with "export_failed" -- final_status() must override the terminal
    # status to "export_failed" even though Runner itself reported
    # "completed".
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    def finalize(self):
        return RunArtifacts(export_status="export_failed: boom")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "export_failed"
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "export_failed"
    assert run_json["export_status"] == "export_failed: boom"


def test_main_docker_watchdog_violation_status_from_finalize_result(tmp_path, monkeypatch, capsys):
    # Fix item 1: finalize() (called inside Runner.finish() after a normal
    # "completed" run) reports a watchdog_violation -- a disk-floor or
    # fail-closed kill that fired while the model was idle, after its last
    # tool call, so there was no bash call left to surface it via
    # _after_bash's BudgetExceeded raise. final_status() must override the
    # terminal status to "budget_exceeded", not let it report "completed".
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    def finalize(self):
        return RunArtifacts(export_status="ok",
                             watchdog_violation="host free space below 2048 MB")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "budget_exceeded"
    assert payload["watchdog_violation"] == "host free space below 2048 MB"
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "budget_exceeded"
    assert run_json["watchdog_violation"] == "host free space below 2048 MB"

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_end = next(e for e in events if e["event"] == "run_end")
    assert run_end["watchdog_violation"] == "host free space below 2048 MB"


def test_main_docker_watchdog_violation_sandbox_error_kind_status(tmp_path, monkeypatch, capsys):
    # D1: a watchdog_violation whose kind is "sandbox_error" (a
    # watchdog-thread sample() failure, spec §6's second-failure case) must
    # override a "completed" terminal status to "sandbox_error", not the
    # default "budget_exceeded" -- same only-replaces-'completed' rule as
    # the plain watchdog_violation case above.
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    def finalize(self):
        return RunArtifacts(export_status="ok",
                             watchdog_violation="watchdog: worktree budget sample failed twice in a row",
                             watchdog_violation_kind="sandbox_error")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "sandbox_error"
    assert payload["watchdog_violation_kind"] == "sandbox_error"
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "sandbox_error"
    assert run_json["watchdog_violation_kind"] == "sandbox_error"


def test_main_docker_export_failed_status_from_finalize_exception(tmp_path, monkeypatch, capsys):
    # Fix item 6, trigger 2: finalize() itself raises. Runner.finish() (SP1)
    # catches it and puts finalize_error into result.extra instead of
    # export_status -- final_status() must treat a present finalize_error
    # the same as an export_failed export_status.
    from dirtywork.procs import Captured
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    def finalize(self):
        raise RuntimeError("export exploded")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "export_failed"
    assert payload["finalize_error"]
    assert "export exploded" in payload["finalize_error"]
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "export_failed"
    assert run_json["finalize_error"]


def test_main_docker_export_failed_with_budget_exceeded_status(tmp_path, monkeypatch, capsys):
    # Fix item 4: export_failed should only replace 'completed', not other
    # statuses. Drive a real Runner (like the happy-path test above): the
    # fake sandbox's bash() raises BudgetExceeded, which runner.run() itself
    # catches and turns into a normal "budget_exceeded" RunResult -- then
    # Runner.finish() calls finalize(), which here reports an export_failed
    # export_status. final_status() must keep "budget_exceeded" (the actual
    # cause), not let the export failure overwrite it.
    from dirtywork.budget import BudgetExceeded
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    # rc 1 == "no such object" == no collision, same as the sibling tests
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    def finalize(self):
        return RunArtifacts(export_status="export_failed: x")

    FakeDockerSandbox = _fake_docker_sandbox_class(RealDockerSandbox, finalize=finalize)

    def boom_bash(self, command, timeout=120):
        raise BudgetExceeded("worktree exceeds 2048 MB or 200000 files")

    FakeDockerSandbox.bash = boom_bash
    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)

    class BashCallingClient(DictProvider):
        def reply(self, model, messages, tools):
            return {"choices": [{"message": {
                "role": "assistant", "content": None,
                "tool_calls": [{"id": "c1", "type": "function",
                                 "function": {"name": "bash",
                                              "arguments": json.dumps({"command": "echo hi"})}}],
            }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, BashCallingClient)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    # Status should stay budget_exceeded, not be replaced by export_failed
    assert payload["status"] == "budget_exceeded"
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "budget_exceeded"
    # But the export failure is still visible via export_status in run.json
    assert run_json["export_status"].startswith("export_failed")


def test_build_system_prompt_includes_rules_and_context(tmp_path: Path):
    p = build_system_prompt(tmp_path, "REPO RULES HERE")
    assert str(tmp_path) in p
    assert "edit_file" in p
    assert "REPO RULES HERE" in p
    assert "uncommitted" in p
    assert "finish(summary=...)" in p


def test_build_system_prompt_no_context(tmp_path: Path):
    p = build_system_prompt(tmp_path, None)
    assert "Repository conventions" not in p


def test_build_system_prompt_path_rule_gives_the_relative_form(tmp_path: Path):
    # issue #225: the rule must show the relative form, in both sandbox modes.
    for root in ("/work", tmp_path):
        p = build_system_prompt(root, None)
        assert "Paths are relative to" not in p
        assert "with no leading slash" in p
        assert f"`src/app.py`, not `{root}/src/app.py`" in p
        assert "take paths relative to the working directory" in p
        assert "`.` is the working directory itself" in p


def test_build_system_prompt_path_rule_names_every_path_taking_file_tool():
    from dirtywork.builtin_tools import default_registry
    expected = [s["function"]["name"] for s in default_registry().schemas()
                if "path" in s["function"]["parameters"]["properties"]]
    lines = [ln for ln in build_system_prompt("/work", None).splitlines()
             if ln.startswith("- File tools (")]
    assert len(lines) == 1
    line = lines[0]
    named = line[len("- File tools ("):line.index(")")].split(", ")
    assert named == expected


def test_main_bad_repo_exits_2(tmp_path: Path, capsys):
    rc = main(["run", "--repo", str(tmp_path / "nope"), "do things"])
    assert rc == 2
    assert "error" in capsys.readouterr().err.lower()


def test_main_lmstudio_down_exits_2(tmp_path: Path, capsys, monkeypatch):
    import subprocess
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    rc = main(["run", "--repo", str(repo), "--base-url",
               "http://127.0.0.1:1/v1", "do things"])
    assert rc == 2


def test_transcript_closed_even_on_unexpected_error(tmp_path, monkeypatch, capsys):
    # Machine contract: every post-preflight run prints exactly one JSON object,
    # even on an exception the runner doesn't itself convert to a status (e.g. a
    # bare RuntimeError escaping runner.run). No traceback, no missing run_end.
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    closed = {}
    class SpyTranscript(m.Transcript):
        def close(self):
            closed["yes"] = True
            super().close()
    monkeypatch.setattr(m, "Transcript", SpyTranscript)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)
    def boom(self, system_prompt, task):
        raise RuntimeError("boom")
    monkeypatch.setattr(m.Runner, "run", boom)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "model_error"
    assert "unexpected" in payload["final_message"]
    assert closed.get("yes")

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    assert len(transcript_files) == 1
    events = [json.loads(line) for line in transcript_files[0].read_text().splitlines()]
    assert events[-1]["event"] == "run_end"


def test_transcript_construction_failure_still_prints_json(tmp_path, monkeypatch, capsys):
    # The JSON exception boundary must cover more than runner.run() -- a failure
    # constructing Transcript itself (e.g. disk unavailable) must still produce
    # the documented stdout JSON instead of a traceback.
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)

    class BrokenTranscript:
        def __init__(self, path):
            raise OSError("disk unavailable")

    monkeypatch.setattr(m, "Transcript", BrokenTranscript)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])

    assert rc == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["status"] == "model_error"
    assert "disk unavailable" in payload["final_message"]
    assert payload["turns"] is None
    _assert_default_evidence_keys(payload)  # fix item 3: _fail_run path
    _assert_context_window_source_is_a_string(payload)


def test_load_repo_context_uses_worktree_not_caller_checkout(tmp_path, monkeypatch):
    import subprocess
    import dirtywork.__main__ as m
    from dirtywork.runner import RunResult
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    (repo / "CLAUDE.md").write_text("CONVENTIONS-FROM-COMMIT")
    subprocess.run(["git", "-C", str(repo), "add", "CLAUDE.md"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "-m", "add conventions"],
                   capture_output=True)
    # Dirty the working tree AFTER the commit — the worktree branches from
    # HEAD (the commit), so it must never see this uncommitted content.
    (repo / "CLAUDE.md").write_text("CONVENTIONS-DIRTY")

    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)

    captured = {}

    def fake_run(self, system_prompt, task):
        captured["system_prompt"] = system_prompt
        return RunResult("completed", 1, "ok", {})

    monkeypatch.setattr(m.Runner, "run", fake_run)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 0
    assert "CONVENTIONS-FROM-COMMIT" in captured["system_prompt"]
    assert "CONVENTIONS-DIRTY" not in captured["system_prompt"]


def test_llm_error_during_run_prints_model_error_json(tmp_path, monkeypatch, capsys):
    import subprocess
    import dirtywork.__main__ as m
    from dirtywork.llm import LLMError
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)

    def boom(self, system_prompt, task):
        raise LLMError("boom")
    monkeypatch.setattr(m.Runner, "run", boom)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 1
    out = capsys.readouterr().out
    payload = json.loads(out)
    assert payload["status"] == "model_error"
    assert "worktree" in payload
    assert payload["turns"] is None
    _assert_default_evidence_keys(payload)  # fix item 3: _fail_run path (LLMError)
    _assert_context_window_source_is_a_string(payload)


def test_run_start_has_all_provenance_fields(tmp_path, monkeypatch):
    # Runner.run() itself writes the run_start transcript event — replacing
    # Runner.run wholesale (as other tests in this file do to short-circuit
    # the agent loop) would skip that write entirely. Drive a minimal fake
    # LLM client through the REAL Runner.run() instead, so run_start is
    # actually emitted.
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")

    class ImmediateDoneClient(DictProvider):


        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 0

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_start = next(e for e in events if e["event"] == "run_start")
    for key in ("base_commit", "branch", "branch_from", "base_url",
                "dirtywork_version", "temperature", "sandbox", "provider", "reasoning_effort"):
        assert key in run_start, key
    assert run_start["sandbox"] == "none"
    assert run_start["provider"] == "openai"


@pytest.mark.parametrize("flag, recorded", [([], None), (["--reasoning-effort", "none"], "none")])
def test_reasoning_effort_is_recorded(tmp_path, monkeypatch, flag, recorded):
    import subprocess
    import json
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")

    class ImmediateDoneClient(DictProvider):

        def reply(self, model, messages, tools):
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, ImmediateDoneClient)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", *flag, "some task"])
    assert rc == 0
    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_start = next(e for e in events if e["event"] == "run_start")
    assert run_start["reasoning_effort"] == recorded
    run_json = json.loads((transcript_files[0].parent / "run.json").read_text())
    assert run_json["reasoning_effort"] == recorded


def test_run_end_has_diff_stat_after_writing_tracked_file(tmp_path, monkeypatch):
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    (repo / "existing.txt").write_text("original\n")
    subprocess.run(["git", "-C", str(repo), "add", "existing.txt"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "-m", "init"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")

    class WritingFakeClient(DictProvider):
        def reply(self, model, messages, tools):
            if self.calls == 1:
                return {"choices": [{"message": {
                    "role": "assistant", "content": None,
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "write_file",
                                                  "arguments": json.dumps(
                                                      {"path": "existing.txt", "content": "changed\n"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, WritingFakeClient)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 0

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_end = next(e for e in events if e["event"] == "run_end")
    assert "diff_stat" in run_end
    assert "existing.txt" in run_end["diff_stat"]


def test_run_end_has_untracked_after_writing_new_file(tmp_path, monkeypatch):
    # A model deliverable that's a brand-new file it never `git add`ed is
    # invisible to diff_stat (tracked changes only) — this pins that
    # untracked picks it up instead.
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    (repo / "existing.txt").write_text("original\n")
    subprocess.run(["git", "-C", str(repo), "add", "existing.txt"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "-m", "init"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")

    class WritingFakeClient(DictProvider):
        def reply(self, model, messages, tools):
            if self.calls == 1:
                return {"choices": [{"message": {
                    "role": "assistant", "content": None,
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "write_file",
                                                  "arguments": json.dumps(
                                                      {"path": "brand_new.txt", "content": "hi\n"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
            return {"choices": [{"message": {"role": "assistant", "content": "done"}}],
                    "usage": {"prompt_tokens": 1, "completion_tokens": 1}}

    patch_provider(monkeypatch, m, WritingFakeClient)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 0

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_end = next(e for e in events if e["event"] == "run_end")
    assert run_end["untracked"] == "brand_new.txt"
    assert run_end["diff_stat"] == ""


def test_rundir_error_exits_2(tmp_path, monkeypatch):
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    runs_dir = tmp_path / "runs"
    monkeypatch.setattr(m, "RUNS_DIR", runs_dir)
    patch_provider(monkeypatch, m, PreflightProvider)
    monkeypatch.setattr(m, "make_slug", lambda task, now: "fixed-slug")
    runs_dir.mkdir(parents=True)
    (runs_dir / "fixed-slug").mkdir()  # pre-existing run dir collides

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 2


def test_rundir_error_removes_orphaned_worktree(tmp_path, monkeypatch):
    # create_worktree already succeeded by the time RunDirError fires, so
    # without rollback the worktree dir + branch are silently orphaned.
    import subprocess
    import dirtywork.__main__ as m
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    runs_dir = tmp_path / "runs"
    monkeypatch.setattr(m, "RUNS_DIR", runs_dir)
    patch_provider(monkeypatch, m, PreflightProvider)
    monkeypatch.setattr(m, "make_slug", lambda task, now: "fixed-slug")
    runs_dir.mkdir(parents=True)
    (runs_dir / "fixed-slug").mkdir()  # pre-existing run dir collides

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 2

    assert not (repo / ".worktrees" / "dw-fixed-slug").exists()
    branch_check = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--verify", "--quiet",
         "refs/heads/dirtywork/fixed-slug"],
        capture_output=True,
    )
    assert branch_check.returncode != 0


def test_stdout_json_has_run_dir_and_base_commit(tmp_path, monkeypatch, capsys):
    import subprocess
    import dirtywork.__main__ as m
    from dirtywork.runner import RunResult
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t",
                    "-c", "user.name=t", "commit", "--allow-empty", "-m", "i"],
                   capture_output=True)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m, PreflightProvider)
    monkeypatch.setattr(m.Runner, "run", lambda self, sp, t: RunResult("completed", 1, "ok", {}))

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["run_dir"].endswith("run_dir_placeholder") is False  # sanity: it's a real path
    assert "runs" in payload["run_dir"]
    assert payload["base_commit"]
    # existing contract fields must still be present and unrenamed
    for key in ("status", "worktree", "branch", "transcript", "turns", "usage", "final_message"):
        assert key in payload


def _host_repo(tmp_path):
    import subprocess
    repo = tmp_path / "r"
    repo.mkdir()
    subprocess.run(["git", "-C", str(repo), "init"], capture_output=True)
    subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t",
                    "commit", "--allow-empty", "-m", "i"], capture_output=True)
    return repo


def _install_host_harness(monkeypatch, tmp_path, responses=None):
    import dirtywork.__main__ as m
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, responses))
    return m


class _ScriptedClient(DictProvider):
    """Provider stand-in driven by a list of OpenAI chat bodies; the last
    response repeats so a run can never underflow."""
    instances = []

    def __init__(self, base_url=None, responses=None):
        super().__init__(base_url)
        self.responses = list(responses or [text_body()])
        _ScriptedClient.instances.append(self)

    def list_models(self):
        import dirtywork.__main__ as m
        return [m.DEFAULT_MODEL, "other/model"]

    def reply(self, model, messages, tools):
        if len(self.responses) > 1:
            return self.responses.pop(0)
        return self.responses[0]


def _read_only_run_json(tmp_path):
    return json.loads(next((tmp_path / "runs").rglob("run.json")).read_text())


def test_run_json_records_task_model_context_window_and_turns(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--context-window", "5000",
                 "--max-tokens", "1000", "--stall-turns", "7", "some task"])
    assert rc == 0
    data = _read_only_run_json(tmp_path)
    assert data["task"] == "some task"
    assert data["model"] == m.DEFAULT_MODEL
    assert data["context_window"] == 5000
    assert data["turns"] == 2
    assert data["resumed_from"] is None
    start = next(e for e in (json.loads(l) for l in Path(
        next((tmp_path / "runs").rglob("transcript.jsonl"))).read_text().splitlines())
        if e["event"] == "run_start")
    assert start["context_window"] == 5000 and start["resumed_from"] is None
    out = json.loads(capsys.readouterr().out)
    assert out["resumed_from"] is None


def test_context_window_env_and_unknown_model_warning(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setenv("DIRTYWORK_CONTEXT_WINDOW", "4096")
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--model", "other/model",
                 "--max-tokens", "1000", "t"])
    assert rc == 0
    assert _read_only_run_json(tmp_path)["context_window"] == 4096
    assert "warning: no known context window" not in capsys.readouterr().err
    monkeypatch.delenv("DIRTYWORK_CONTEXT_WINDOW")
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs2")
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--model", "other/model", "t"])
    assert rc == 0
    err = capsys.readouterr().err
    assert "warning: no known context window for 'other/model'; assuming 32768 tokens" in err


def test_bad_context_window_env_exits_2(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setenv("DIRTYWORK_CONTEXT_WINDOW", "lots")
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"])
    assert rc == 2
    assert "DIRTYWORK_CONTEXT_WINDOW" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()


def test_bad_stall_turns_flag_exits_2(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    with pytest.raises(SystemExit) as ei:
        m.main(["run", "--repo", str(repo), "--sandbox", "none", "--stall-turns", "-1", "t"])
    assert ei.value.code == 2


def _first_run(monkeypatch, tmp_path, responses):
    m = _install_host_harness(monkeypatch, tmp_path, responses)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2", "add a file"])
    return m, repo, rc


def _resume_responses():
    return [{"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
                {"id": "b1", "type": "function", "function": {"name": "bash",
                 "arguments": json.dumps({"command": "git status --short; cat new.txt"})}}]}}],
             "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
            {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
                {"id": "w1", "type": "function", "function": {"name": "write_file",
                 "arguments": json.dumps({"path": "resumed.txt", "content": "x\n"})}}]}}],
             "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
            {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
                {"id": "f1", "type": "function", "function": {"name": "finish",
                 "arguments": json.dumps({"summary": "resumed and verified"})}}]}}],
             "usage": {"prompt_tokens": 1, "completion_tokens": 1}}]


def test_resume_host_mode_reuses_worktree_and_links_runs(tmp_path, monkeypatch, capsys):
    write_then_loop = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "new.txt", "content": "from run 1\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m, repo, rc = _first_run(monkeypatch, tmp_path, write_then_loop)
    assert rc == 1                                    # max_turns after 1 turn
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "max_turns"
    first_run_dir = Path(first["run_dir"])

    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    rc = m.main(["resume", first_run_dir.name])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0, out
    assert out["status"] == "completed"
    assert out["final_message"] == "resumed and verified"
    assert out["worktree"] == first["worktree"] and out["branch"] == first["branch"]
    assert out["resumed_from"] == first_run_dir.name
    assert out["run_dir"] != first["run_dir"]

    second = json.loads((Path(out["run_dir"]) / "run.json").read_text())
    assert second["resumed_from"] == first_run_dir.name
    assert second["task"].startswith("add a file\n\n--- RESUMED RUN ---")
    assert "ended with status 'max_turns' after 2 turns" in second["task"]
    assert second["model"] == m.DEFAULT_MODEL
    prior = json.loads((first_run_dir / "run.json").read_text())
    assert prior["resumed_by"] == second["slug"]
    assert prior["status"] == "max_turns"             # untouched

    events = [json.loads(l) for l in Path(out["transcript"]).read_text().splitlines()]
    start = next(e for e in events if e["event"] == "run_start")
    assert start["resumed_from"] == first_run_dir.name
    bash_result = next(e["result"] for e in events if e["event"] == "tool_result" and e["tool"] == "bash")
    assert "from run 1" in bash_result                 # prior work is in the worktree
    # the prior transcript tail reached the model
    assert "tool_result write_file" in start["task"]
    # only one worktree exists
    assert len(list((repo / ".worktrees").iterdir())) == 1


def test_resume_refuses_running_run_with_live_pid(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    data = json.loads((run_dir / "run.json").read_text())
    data["status"] = "running"; data["host_pid"] = os.getpid()
    (run_dir / "run.json").write_text(json.dumps(data))
    rc = m.main(["resume", run_dir.name])
    assert rc == 2
    assert "still in progress" in capsys.readouterr().err
    assert len(list((tmp_path / "runs").iterdir())) == 1   # nothing created


def test_resume_refuses_missing_worktree(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    shutil.rmtree(first["worktree"])
    rc = m.main(["resume", Path(first["run_dir"]).name])
    assert rc == 2
    assert "worktree" in capsys.readouterr().err


def test_resume_rejects_sandbox_flag_and_unknown_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    with pytest.raises(SystemExit):
        m.main(["resume", "--sandbox", "none", "abc"])
    rc = m.main(["resume", "no-such-run"])
    assert rc == 2
    assert "run.json" in capsys.readouterr().err


def test_resume_uses_prior_model_unless_overridden(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    rc = m.main(["resume", "--model", "other/model", "--feedback", "keep going",
                 Path(first["run_dir"]).name])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0
    assert json.loads((Path(out["run_dir"]) / "run.json").read_text())["model"] == "other/model"


def test_resume_setup_failure_keeps_worktree(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    from dirtywork.sandbox import SandboxError

    class ExplodingHost:
        def __init__(self, *a, **k):
            pass

        def start(self, *a, **k):
            raise SandboxError("boom at start")

    monkeypatch.setattr(m, "HostSandbox", ExplodingHost)
    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    out = json.loads(capsys.readouterr().out)
    assert rc == 1 and out["status"] == "sandbox_error"
    assert Path(first["worktree"]).is_dir()            # prior work preserved
    assert "resumed_by" not in json.loads((Path(first["run_dir"]) / "run.json").read_text())


def test_a_resume_of_a_failed_resume_takes_over_from_the_first_run_too(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = Path(json.loads(capsys.readouterr().out)["run_dir"])
    assert m.main(["resume", first.name, "--feedback", "x", "--run-info-file", str(tmp_path / "no" / "f")]) == 1
    failed = Path(json.loads(capsys.readouterr().out)["run_dir"])
    assert "resumed_by" not in json.loads((first / "run.json").read_text())
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    m.main(["resume", failed.name, "--feedback", "keep going"])
    last = Path(json.loads(capsys.readouterr().out)["run_dir"]).name
    assert [json.loads((d / "run.json").read_text())["resumed_by"] for d in (first, failed)] == [last, last]


def _install_docker_fake(monkeypatch, tmp_path, start_calls: list):
    """Docker-mode harness (same shape as test_main_docker_mode_happy_path_with_fake_sandbox):
    daemon/image/objects preflight faked, collision check sees no objects, and
    a fake DockerSandbox that records start() kwargs."""
    import dirtywork.__main__ as m
    from dirtywork.procs import Captured
    from dirtywork.sandbox import RunArtifacts
    from dirtywork.sandbox.docker import DockerSandbox as RealDockerSandbox
    monkeypatch.setattr(m, "docker_version", lambda *a, **k: "29.7.2")
    monkeypatch.setattr(m, "resolve_image", lambda *a, **k: "dirtywork/worker@sha256:" + "a" * 64)
    monkeypatch.setattr(m, "validate_objects_dir", lambda repo: repo / ".git" / "objects")
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))

    class FakeWatchdog:
        def start(self):
            pass

    class FakeDockerSandbox:
        check_name_collision = staticmethod(RealDockerSandbox.check_name_collision)

        def __init__(self, cfg, *, run_dir, transcript=None, image_ref=None):
            self.cfg = cfg
            self.run_dir = run_dir
            self.uid = 501
            self.gid = 20
            self.image_ref = image_ref
            self.watchdog = FakeWatchdog()

        def start(self, worktree, repo, slug, base_commit, **kwargs):
            start_calls.append({"slug": slug, "base_commit": base_commit, **kwargs})

        def stop(self):
            pass

        def read_file(self, path, offset=0, limit=400):
            return ""

        def write_file(self, path, content):
            return "ok"

        def edit_file(self, path, old_string, new_string):
            return "ok"

        def list_dir(self, path="."):
            return ""

        def grep(self, pattern, path=".", glob=None, timeout=30):
            return ""

        def bash(self, command, timeout=120):
            return "exit code: 0\n"

        def finalize(self):
            return RunArtifacts(export_status="ok", diff_stat="")

    monkeypatch.setattr(m, "DockerSandbox", FakeDockerSandbox)
    return m


def test_resume_docker_mode_seeds_and_keeps_branch(tmp_path, monkeypatch, capsys):
    start_calls = []
    m = _install_host_harness(monkeypatch, tmp_path)      # RUNS_DIR + scripted LLM ("done")
    _install_docker_fake(monkeypatch, tmp_path, start_calls)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "some task"])   # docker is the default sandbox
    first = json.loads(capsys.readouterr().out)
    assert rc == 0, first
    assert start_calls[0]["seed_from_worktree"] is False
    assert start_calls[0]["branch"] == first["branch"]

    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    second = json.loads(capsys.readouterr().out)
    assert rc == 0, second
    assert len(start_calls) == 2
    assert start_calls[1]["seed_from_worktree"] is True
    assert start_calls[1]["branch"] == first["branch"]
    assert start_calls[1]["slug"] != start_calls[0]["slug"]
    second_json = json.loads((Path(second["run_dir"]) / "run.json").read_text())
    first_json = json.loads((Path(first["run_dir"]) / "run.json").read_text())
    assert second_json["sandbox"] == "docker"
    assert second_json["image"] == first_json["image"]
    assert second_json["container"] != first_json["container"]


def test_main_unknown_provider_rejected_by_argparse(tmp_path):
    with pytest.raises(SystemExit) as exc_info:
        main(["run", "--repo", str(tmp_path), "--provider", "bogus", "do things"])
    assert exc_info.value.code == 2


def test_base_url_defaults_per_provider(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    from dirtywork.runner import RunResult
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m, "RUNS_DIR", tmp_path / "runs")
    seen = {}

    def factory(base_url=None):
        seen["base_url"] = base_url
        return PreflightProvider(base_url)

    patch_provider(monkeypatch, m, factory)
    monkeypatch.setattr(m.Runner, "run", lambda self, sp, task: RunResult("completed", 1, "ok", {}))
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "task"])
    assert rc == 0
    assert seen["base_url"] == "http://localhost:1234/v1"


def test_run_json_and_stdout_record_the_provider(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    m2 = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m2.main(["run", "--repo", str(repo), "--sandbox", "none", "task"])
    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["provider"] == "openai"
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["provider"] == "openai"
    transcript = (Path(payload["run_dir"]) / "transcript.jsonl").read_text().splitlines()
    run_start = next(json.loads(l) for l in transcript if json.loads(l)["event"] == "run_start")
    assert run_start["provider"] == "openai"
    assert run_start["base_url"] == "http://localhost:1234/v1"


def test_resume_refuses_a_provider_switch(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    m2 = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m2.main(["run", "--repo", str(repo), "--sandbox", "none", "task"]) == 0
    slug = json.loads(capsys.readouterr().out)["run_dir"].rsplit("/", 1)[-1]
    rc = m2.main(["resume", str(tmp_path / "runs" / slug), "--provider", "anthropic"])
    assert rc == 2
    assert "provider 'openai'" in capsys.readouterr().err


def test_resume_inherits_the_prior_provider(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    m2 = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m2.main(["run", "--repo", str(repo), "--sandbox", "none", "task"]) == 0
    slug = json.loads(capsys.readouterr().out)["run_dir"].rsplit("/", 1)[-1]
    patch_provider(monkeypatch, m2, lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    assert m2.main(["resume", str(tmp_path / "runs" / slug), "--feedback", "keep going"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["provider"] == "openai"


def test_fresh_run_zero_change_completes_with_changed_false(tmp_path, monkeypatch, capsys):
    # Spec #66 §4.3: a fresh run (no --feedback) does not require a change.
    # A plain "done" reply with nothing written is refused once (a nudge),
    # then accepted on the second "done" -- the run completes with
    # changed=False rather than being forced to "unchanged".
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    assert rc == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["status"] == "completed"
    assert payload["changed"] is False
    assert "dirtywork: change guard off:" not in captured.err   # guard is ON (real worktree)

    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "completed"
    assert run_json["changed"] is False
    assert run_json["truncations"] == 0
    assert "changed_reason" not in run_json


def test_resume_feedback_zero_change_ends_unchanged(tmp_path, monkeypatch, capsys):
    # Spec #66 §4.3: a --feedback resume DOES require a change. Two finishes
    # with nothing written -- the first refused, the second accepted -- ends
    # the run as "unchanged" (not "completed"), rc 1.
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "completed"
    slug = Path(first["run_dir"]).name

    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url, [
        tool_call_body("finish", {"summary": "no change 1"}, call_id="f1"),
        tool_call_body("finish", {"summary": "no change 2"}, call_id="f2"),
    ]))
    rc = m.main(["resume", slug, "--feedback", "keep going"])
    assert rc == 1
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "unchanged"
    assert out["changed"] is False

    run_json = json.loads((Path(out["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "unchanged"
    assert run_json["changed"] is False
    assert "changed_reason" not in run_json


def test_resume_feedback_with_a_write_completes_changed_true(tmp_path, monkeypatch, capsys):
    # Same shape as the zero-change resume above, but a write_file lands
    # between the two finish calls: the second finish's fingerprint differs
    # from the run's starting fingerprint, so it is accepted immediately as
    # "completed" with changed=True.
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "completed"
    slug = Path(first["run_dir"]).name

    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url, [
        tool_call_body("finish", {"summary": "no change 1"}, call_id="f1"),
        tool_call_body("write_file", {"path": "resumed.txt", "content": "x\n"}, call_id="w1"),
        tool_call_body("finish", {"summary": "changed and verified"}, call_id="f2"),
    ]))
    rc = m.main(["resume", slug, "--feedback", "write a file"])
    assert rc == 0
    out = json.loads(capsys.readouterr().out)
    assert out["status"] == "completed"
    assert out["changed"] is True

    run_json = json.loads((Path(out["run_dir"]) / "run.json").read_text())
    assert run_json["status"] == "completed"
    assert run_json["changed"] is True


def test_runs_list_dispatches_to_cmd_list(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    from dirtywork import rundir
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    rc = m.main(["runs", "list", "--json"])
    assert rc == 0
    assert capsys.readouterr().out.strip() == "[]"


def test_runs_show_unknown_slug_exits_2(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    from dirtywork import rundir
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    (tmp_path / "runs").mkdir()
    rc = m.main(["runs", "show", "nope"])
    assert rc == 2
    assert "no such run" in capsys.readouterr().err


def test_build_system_prompt_allow_commit_replaces_the_no_commit_rule(tmp_path: Path):
    default = build_system_prompt(tmp_path, None)
    assert "Do not run git commit" in default
    assert "leave all changes uncommitted for review" in default

    allowed = build_system_prompt(tmp_path, None, allow_commit=True)
    assert "Do not run git commit" not in allowed
    assert "small conventional commits" in allowed
    assert "git push" in allowed          # pushing stays forbidden, guardrail and prompt alike
    assert "finish(summary=...)" in allowed


def test_allow_commit_with_docker_sandbox_exits_2_and_creates_nothing(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "docker", "--allow-commit", "t"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "--allow-commit requires --sandbox none" in err
    assert "docker export carries files, not commits" in err
    assert not (tmp_path / "runs").exists()
    assert not (repo / ".worktrees").exists()   # refused before any workspace was created


def test_allow_commit_records_the_flag_and_switches_the_prompt(tmp_path, monkeypatch, capsys):
    from dirtywork.runner import RunResult
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    captured = {}

    def fake_run(self, system_prompt, task):
        captured["prompt"] = system_prompt
        return RunResult("completed", 1, "done", {"prompt_tokens": 0, "completion_tokens": 0})

    monkeypatch.setattr(m.Runner, "run", fake_run)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--allow-commit", "t"])
    assert rc == 0
    assert _read_only_run_json(tmp_path)["allow_commit"] is True
    assert "small conventional commits" in captured["prompt"]


def test_without_allow_commit_run_json_records_false(tmp_path, monkeypatch, capsys):
    from dirtywork.runner import RunResult
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    captured = {}

    def fake_run(self, system_prompt, task):
        captured["prompt"] = system_prompt
        return RunResult("completed", 1, "done", {"prompt_tokens": 0, "completion_tokens": 0})

    monkeypatch.setattr(m.Runner, "run", fake_run)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"])
    assert rc == 0
    assert _read_only_run_json(tmp_path)["allow_commit"] is False
    assert "Do not run git commit" in captured["prompt"]


def test_resume_inherits_allow_commit_from_the_prior_run(tmp_path, monkeypatch, capsys):
    import json
    # One tool-call response (which repeats) so the first run ends `max_turns`
    # instead of completing on turn 1 -- the shape the shipped resume tests use.
    write_once = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "new.txt", "content": "from run 1\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m = _install_host_harness(monkeypatch, tmp_path, write_once)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2",
                 "--allow-commit", "add a file"])
    assert rc == 1                      # max_turns after 2 turns
    first = json.loads(capsys.readouterr().out)
    assert json.loads((Path(first["run_dir"]) / "run.json").read_text())["allow_commit"] is True

    captured = {}
    real_build = m.build_system_prompt

    def spy_build(display_root, repo_context, **kwargs):
        captured.update(kwargs)
        return real_build(display_root, repo_context, **kwargs)

    monkeypatch.setattr(m, "build_system_prompt", spy_build)
    rc = m.main(["resume", Path(first["run_dir"]).name, "--max-turns", "2"])  # no --allow-commit
    second = json.loads(capsys.readouterr().out)
    assert captured["allow_commit"] is True
    assert json.loads((Path(second["run_dir"]) / "run.json").read_text())["allow_commit"] is True


def test_stuck_repeats_flag_reaches_the_runner_and_stuck_on_lands_everywhere(
        tmp_path, monkeypatch, capsys):
    failing = {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "b1", "type": "function", "function": {"name": "bash",
         "arguments": json.dumps({"command": "exit 7"})}}]}}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
    m = _install_host_harness(monkeypatch, tmp_path, [failing])
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--stuck-repeats", "2", "--max-turns", "9", "grind"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1, payload
    assert payload["status"] == "stuck"
    assert payload["stuck_on"]["command"] == "exit 7"
    assert payload["stuck_on"]["repeats"] == 2
    data = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert data["status"] == "stuck"
    assert data["stuck_on"]["command"] == "exit 7"


def test_stuck_on_is_null_on_an_ordinary_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["stuck_on"] is None
    assert json.loads((Path(payload["run_dir"]) / "run.json").read_text())["stuck_on"] is None


def test_end_of_run_evidence_lands_in_stdout_and_run_json(tmp_path, monkeypatch, capsys):
    write_then_answer = [
        {"choices": [{"message": {"role": "assistant", "content": "writing it", "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "evidence.txt", "content": "hi\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
        {"choices": [{"message": {"role": "assistant", "content": "done writing"}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m = _install_host_harness(monkeypatch, tmp_path, write_then_answer)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "write a file"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 0, payload
    assert payload["files_changed"] == ["evidence.txt"]
    assert payload["files_changed_truncated"] is False
    assert payload["last_tool_result"]["tool"] == "write_file"
    assert "Wrote 3 bytes" in payload["last_tool_result"]["result"]
    assert payload["last_assistant_text"] == "done writing"
    data = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert data["files_changed"] == ["evidence.txt"]
    assert data["last_assistant_text"] == "done writing"


def test_verify_flag_records_the_gate_and_can_fail_the_run(tmp_path, monkeypatch, capsys):
    finished = [{"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
        {"id": "f1", "type": "function", "function": {"name": "finish",
         "arguments": json.dumps({"summary": "claimed done"})}}]}}],
        "usage": {"prompt_tokens": 1, "completion_tokens": 1}}]
    m = _install_host_harness(monkeypatch, tmp_path, finished)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--verify", "echo nope; exit 4", "do it"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1, payload
    assert payload["status"] == "verify_failed"
    assert payload["verify"]["command"] == "echo nope; exit 4"
    assert payload["verify"]["exit_code"] == 4
    assert payload["verify"]["passed"] is False
    assert "nope" in payload["verify"]["output_tail"]
    data = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert data["status"] == "verify_failed"
    assert data["verify"]["exit_code"] == 4


def test_verify_is_null_without_the_flag_and_resume_inherits_the_command(
        tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2",
                   "--verify", "true", "do it"]) == 0
    first = json.loads(capsys.readouterr().out)
    assert first["verify"]["command"] == "true"

    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    assert m.main(["resume", Path(first["run_dir"]).name, "--feedback", "again"]) == 0
    second = json.loads(capsys.readouterr().out)
    assert second["verify"]["command"] == "true"      # inherited from the prior run.json


def test_resume_after_a_non_completed_end_inherits_verify_command_rounds_and_timeout(
        tmp_path, monkeypatch, capsys):
    # A run that never reaches the verify step (max_turns here; also stalled/
    # stuck/timeout/budget_exceeded) must still hand its gate on to resume:
    # the `verify` RESULT field stays null on these paths (verify never ran),
    # so the command/rounds/timeout must come from run.json's own
    # verify_command/verify_rounds/verify_timeout, recorded at run START.
    write_then_loop = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "new.txt", "content": "from run 1\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m = _install_host_harness(monkeypatch, tmp_path, write_then_loop)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2",
                 "--verify", "true", "--verify-rounds", "3", "--verify-timeout", "45",
                 "add a file"])
    assert rc == 1
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "max_turns"
    assert first["verify"] is None                    # verify never ran
    start_run_json = json.loads((Path(first["run_dir"]) / "run.json").read_text())
    assert start_run_json["verify_command"] == "true"
    assert start_run_json["verify_rounds"] == 3
    assert start_run_json["verify_timeout"] == 45

    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    assert m.main(["resume", Path(first["run_dir"]).name]) == 0
    second = json.loads(capsys.readouterr().out)
    assert second["verify"]["command"] == "true"
    second_run_json = json.loads((Path(second["run_dir"]) / "run.json").read_text())
    assert second_run_json["verify_command"] == "true"
    assert second_run_json["verify_rounds"] == 3
    assert second_run_json["verify_timeout"] == 45


def test_resume_explicit_verify_rounds_overrides_the_inherited_value(
        tmp_path, monkeypatch, capsys):
    write_then_loop = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "new.txt", "content": "from run 1\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m = _install_host_harness(monkeypatch, tmp_path, write_then_loop)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2",
                 "--verify", "true", "--verify-rounds", "3", "--verify-timeout", "45",
                 "add a file"])
    assert rc == 1
    first = json.loads(capsys.readouterr().out)

    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    assert m.main(["resume", Path(first["run_dir"]).name,
                   "--verify-rounds", "0", "--verify-timeout", "30"]) == 0
    second = json.loads(capsys.readouterr().out)
    second_run_json = json.loads((Path(second["run_dir"]) / "run.json").read_text())
    assert second_run_json["verify_rounds"] == 0
    assert second_run_json["verify_timeout"] == 30


def test_runs_snapshot_dispatches(tmp_path, monkeypatch, capsys):
    import dirtywork.__main__ as m
    from dirtywork import rundir as rundir_mod
    monkeypatch.setattr(rundir_mod, "RUNS_DIR", tmp_path / "runs")
    rc = m.main(["runs", "snapshot", "no-such-run"])
    assert rc == 2
    assert "no such run" in capsys.readouterr().err


def test_branch_from_run_reference_snapshots_and_branches_from_the_prior_run(
        tmp_path, monkeypatch, capsys):
    write_then_loop = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "first.txt", "content": "from run 1\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m, repo, rc = _first_run(monkeypatch, tmp_path, write_then_loop)
    first = json.loads(capsys.readouterr().out)
    assert rc == 1 and first["status"] == "max_turns"
    slug = Path(first["run_dir"]).name

    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--branch-from", f"@{slug}", "keep going"])
    err = capsys.readouterr()
    second = json.loads(err.out)
    assert rc == 0, second
    assert "snapshot " in err.err and f"(from @{slug})" in err.err

    data = json.loads((Path(second["run_dir"]) / "run.json").read_text())
    assert data["branch_from_run"] == slug
    # the new worktree starts from the SNAPSHOT of the earlier run's work
    assert (Path(second["worktree"]) / "first.txt").read_text() == "from run 1\n"
    start = next(e for e in (json.loads(l) for l in
                             Path(second["transcript"]).read_text().splitlines())
                 if e["event"] == "run_start")
    assert start["branch_from"] == first["branch"]      # the resolved branch NAME


def test_branch_from_unknown_run_exits_2_and_creates_nothing(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--branch-from", "@no-such-run", "t"])
    assert rc == 2
    assert "unknown run 'no-such-run'" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()
    assert not (repo / ".worktrees").exists()


def test_branch_from_a_clean_run_takes_no_snapshot(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    slug = Path(first["run_dir"]).name
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--branch-from", f"@{slug}", "keep going"])
    err = capsys.readouterr()
    assert rc == 0, err.out
    assert "snapshot " not in err.err                  # nothing was dirty
    assert json.loads((Path(json.loads(err.out)["run_dir"]) / "run.json")
                      .read_text())["branch_from_run"] == slug


def test_branch_from_a_plain_ref_is_unchanged(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none",
                   "--branch-from", "HEAD", "t"]) == 0
    payload = json.loads(capsys.readouterr().out)
    data = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert data["branch_from_run"] is None


def test_branch_from_dash_value_is_refused_before_git_starts(
        tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    import subprocess
    calls = []
    real = subprocess.run
    monkeypatch.setattr(subprocess, "run",
                        lambda *a, **k: calls.append(a) or real(*a, **k))
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--branch-from=--orphan", "t"])
    assert rc == 2
    assert "must not start with '-'" in capsys.readouterr().err
    assert not any("worktree" in str(c) for c in calls)


def test_branch_from_refuses_a_still_running_prior_run_and_snapshots_nothing(
        tmp_path, monkeypatch, capsys):
    # Controller ruling: `_resolve_branch_from` must run the same
    # preflight_run_worktree guard resume uses BEFORE the dirty check and
    # snapshot -- a still-running run's worktree must never be touched.
    import subprocess
    write_then_loop = [
        {"choices": [{"message": {"role": "assistant", "content": None, "tool_calls": [
            {"id": "w1", "type": "function", "function": {"name": "write_file",
             "arguments": json.dumps({"path": "first.txt", "content": "from run 1\n"})}}]}}],
         "usage": {"prompt_tokens": 1, "completion_tokens": 1}},
    ]
    m, repo, rc = _first_run(monkeypatch, tmp_path, write_then_loop)
    first = json.loads(capsys.readouterr().out)
    assert rc == 1 and first["status"] == "max_turns"
    run_dir = Path(first["run_dir"])
    slug = run_dir.name
    data = json.loads((run_dir / "run.json").read_text())
    data["status"] = "running"; data["host_pid"] = os.getpid()
    (run_dir / "run.json").write_text(json.dumps(data))

    branch_log_before = subprocess.run(
        ["git", "-C", str(repo), "log", "--oneline", data["branch"]],
        capture_output=True, text=True).stdout

    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--branch-from", f"@{slug}", "keep going"])
    err = capsys.readouterr().err
    assert rc == 2
    assert "still in progress" in err
    assert "before snapshotting" in err                  # action="snapshot", not "resume"
    assert "snapshot " not in err                       # no snapshot was taken

    branch_log_after = subprocess.run(
        ["git", "-C", str(repo), "log", "--oneline", data["branch"]],
        capture_output=True, text=True).stdout
    assert branch_log_after == branch_log_before         # no snapshot commit was made
    assert len(list((tmp_path / "runs").iterdir())) == 1  # nothing new created


def test_resume_feedback_reaches_the_task_run_json_and_run_start(
        tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "completed"
    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    rc = m.main(["resume", Path(first["run_dir"]).name,
                 "--feedback", "You removed the null check; restore it."])
    out = json.loads(capsys.readouterr().out)
    assert rc == 0, out
    data = json.loads((Path(out["run_dir"]) / "run.json").read_text())
    assert data["feedback"] == "You removed the null check; restore it."
    assert "--- RESUMED RUN: REVIEW FEEDBACK ---" in data["task"]
    assert "You removed the null check; restore it." in data["task"]
    start = next(e for e in (json.loads(l) for l in
                             Path(out["transcript"]).read_text().splitlines())
                 if e["event"] == "run_start")
    assert start["feedback"] == "You removed the null check; restore it."


def test_resume_of_a_completed_run_without_feedback_is_refused(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    slug = Path(first["run_dir"]).name
    assert m.main(["resume", slug]) == 2
    err = capsys.readouterr().err
    assert f"run '{slug}' ended 'completed'" in err
    assert "--feedback" in err
    assert len(list((tmp_path / "runs").iterdir())) == 1     # nothing created


def test_resume_of_an_unchanged_run_requires_feedback(tmp_path, monkeypatch, capsys):
    # Build a genuinely "unchanged" prior run (a --feedback resume whose two
    # finishes wrote nothing, per test_resume_feedback_zero_change_ends_unchanged
    # above), then resume THAT run without --feedback -- it must be refused
    # exactly the way a "completed" run is, just with the "unchanged" wording.
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    assert first["status"] == "completed"
    slug = Path(first["run_dir"]).name

    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url, [
        tool_call_body("finish", {"summary": "no change 1"}, call_id="f1"),
        tool_call_body("finish", {"summary": "no change 2"}, call_id="f2"),
    ]))
    rc = m.main(["resume", slug, "--feedback", "keep going"])
    assert rc == 1
    unchanged = json.loads(capsys.readouterr().out)
    assert unchanged["status"] == "unchanged"
    unchanged_slug = Path(unchanged["run_dir"]).name

    assert m.main(["resume", unchanged_slug]) == 2
    err = capsys.readouterr().err
    assert f"run '{unchanged_slug}' ended 'unchanged' (the worker changed nothing)" in err
    assert "pass --feedback to tell it what to change" in err
    assert len(list((tmp_path / "runs").iterdir())) == 2     # nothing new created


def test_resume_feedback_file_and_its_refusals(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    slug = Path(first["run_dir"]).name

    assert m.main(["resume", slug, "--feedback", "a", "--feedback-file", "b"]) == 2
    assert "mutually exclusive" in capsys.readouterr().err

    assert m.main(["resume", slug, "--feedback-file", str(tmp_path / "nope.txt")]) == 2
    assert "cannot read feedback file" in capsys.readouterr().err

    big = tmp_path / "big.txt"
    big.write_text("x" * 64_001, encoding="utf-8")
    assert m.main(["resume", slug, "--feedback-file", str(big)]) == 2
    assert "over the 64000-char limit" in capsys.readouterr().err

    note = tmp_path / "note.txt"
    note.write_text("Restore the retry loop.\n", encoding="utf-8")
    patch_provider(monkeypatch, m,
                        lambda base_url=None: _ScriptedClient(base_url, _resume_responses()))
    assert m.main(["resume", slug, "--feedback-file", str(note)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert json.loads((Path(out["run_dir"]) / "run.json").read_text())["feedback"] == (
        "Restore the retry loop.\n")


def test_trimmed_turns_lands_on_the_payload_run_end_and_run_json(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["trimmed_turns"] == 0
    run_dir = Path(payload["run_dir"])
    assert json.loads((run_dir / "run.json").read_text())["trimmed_turns"] == 0
    events = [json.loads(line) for line in
              (run_dir / "transcript.jsonl").read_text().splitlines()]
    end = [e for e in events if e["event"] == "run_end"][-1]
    assert end["trimmed_turns"] == 0


def test_timeouts_land_on_the_payload_run_end_and_run_json(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["timeouts"] == 0
    run_dir = Path(payload["run_dir"])
    assert json.loads((run_dir / "run.json").read_text())["timeouts"] == 0
    events = [json.loads(line) for line in
              (run_dir / "transcript.jsonl").read_text().splitlines()]
    assert [e for e in events if e["event"] == "run_end"][-1]["timeouts"] == 0


def test_task_size_warning_fires_for_a_long_brief(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    task = "x" * 40000                    # ~10000 tokens at 4 chars/token
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none",
                   "--context-window", "20000", "--max-tokens", "1000", task]) == 0
    err = capsys.readouterr().err
    assert "warning: the task text is ~10000 tokens, 50% of the 20000-token context window" in err
    assert "docs/operating.md#sizing-the-context-window" in err


def test_task_size_warning_is_silent_under_the_threshold(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    task = "x" * 400                      # ~100 tokens = 5% of 2000
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none",
                   "--context-window", "2000", "--max-tokens", "500", task]) == 0
    assert "the task text is" not in capsys.readouterr().err


def test_task_size_warning_fires_on_resume(tmp_path, monkeypatch, capsys):
    # resume has no args.task: the check runs against ctx.task, which
    # build_resume_task filled with the prior task plus the transcript tail.
    # The scripted client repeats its one tool call, so both runs end
    # `max_turns` after two turns -- resumable, and deterministic.
    loop = [tool_call_body("read_file", {"path": "README.md"})]
    m = _install_host_harness(monkeypatch, tmp_path, loop)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2",
                   "x" * 4000]) == 1
    prior = json.loads(capsys.readouterr().out)
    assert m.main(["resume", Path(prior["run_dir"]).name, "--context-window", "2000",
                   "--max-tokens", "500", "--max-turns", "2"]) == 1
    err = capsys.readouterr().err
    assert "warning: the task text is ~" in err
    assert "% of the 2000-token context window" in err


def test_context_window_source_lands_in_run_json_run_start_and_stdout(
        tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none",
                   "--context-window", "5000", "--max-tokens", "1000", "t"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["context_window_source"] == "flag"
    run_dir = Path(payload["run_dir"])
    data = json.loads((run_dir / "run.json").read_text())
    assert data["context_window"] == 5000
    assert data["context_window_source"] == "flag"
    events = [json.loads(line) for line in
              (run_dir / "transcript.jsonl").read_text().splitlines()]
    assert events[0]["event"] == "run_start"
    assert events[0]["context_window_source"] == "flag"
    end = [e for e in events if e["event"] == "run_end"][-1]
    assert end["context_window_source"] == "flag"


def test_resume_records_its_own_context_window_source(tmp_path, monkeypatch, capsys):
    # The window is re-resolved on resume exactly as on a fresh run, so the
    # source is the resuming invocation's, not the prior run's. Both runs end
    # `max_turns` after two turns: the scripted client repeats its tool call.
    loop = [tool_call_body("read_file", {"path": "README.md"})]
    m = _install_host_harness(monkeypatch, tmp_path, loop)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "--max-turns", "2",
                   "t"]) == 1
    prior = json.loads(capsys.readouterr().out)
    assert json.loads((Path(prior["run_dir"]) / "run.json").read_text())[
        "context_window_source"] == "default"
    assert m.main(["resume", Path(prior["run_dir"]).name, "--context-window", "7000",
                   "--max-tokens", "1000", "--max-turns", "2"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["context_window_source"] == "flag"
    resumed = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert resumed["context_window_source"] == "flag"
    # The prior run's max_tokens was the 8192 default; an explicit --max-tokens
    # on the resuming invocation overrides inheritance rather than being
    # shadowed by it.
    assert resumed["max_tokens"] == 1000


def test_emit_result_seeds_context_window_source():
    import dirtywork.__main__ as m
    payload = m._emit_result(
        status="sandbox_error", worktree=Path("/wt"), branch="b",
        transcript_path=Path("/t.jsonl"), run_dir=Path("/rd"), turns=None,
        usage={}, final_message="boom", provider="openai")
    assert payload["context_window_source"] is None       # seeded, then overridden
    payload = m._emit_result(
        status="sandbox_error", worktree=Path("/wt"), branch="b",
        transcript_path=Path("/t.jsonl"), run_dir=Path("/rd"), turns=None,
        usage={}, final_message="boom", provider="openai",
        context_window_source="provider:openai:server")
    assert payload["context_window_source"] == "provider:openai:server"


def test_max_tokens_flag_is_recorded_in_run_json(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none",
                   "--context-window", "20000", "--max-tokens", "3000", "t"]) == 0
    assert _read_only_run_json(tmp_path)["max_tokens"] == 3000
    payload = json.loads(capsys.readouterr().out)
    events = [json.loads(line) for line
              in Path(payload["transcript"]).read_text().splitlines()]
    start = next(e for e in events if e["event"] == "run_start")
    assert start["max_tokens"] == 3000


def test_max_tokens_defaults_to_8192_on_a_fresh_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 0
    capsys.readouterr()
    assert _read_only_run_json(tmp_path)["max_tokens"] == 8192


def test_max_tokens_at_or_over_the_context_window_exits_2(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--context-window", "4096", "--max-tokens", "4096", "t"])
    assert rc == 2
    assert ("--max-tokens 4096 must be smaller than the 4096-token context window"
            in capsys.readouterr().err)
    assert not (tmp_path / "runs").exists()


def test_resume_inherits_max_tokens_and_a_pre_0_10_run_falls_back_to_the_default(
        tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    prior = json.loads((run_dir / "run.json").read_text())
    assert prior["max_tokens"] == 8192

    # A run recorded with an explicit cap is inherited verbatim.
    prior["max_tokens"] = 2000
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    assert m.main(["resume", run_dir.name]) == 0
    second = json.loads(capsys.readouterr().out)
    assert json.loads((Path(second["run_dir"]) / "run.json").read_text())["max_tokens"] == 2000

    # A pre-0.10 run.json has no max_tokens at all: the new default applies.
    prior.pop("max_tokens")
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    assert m.main(["resume", run_dir.name]) == 0
    third = json.loads(capsys.readouterr().out)
    assert json.loads((Path(third["run_dir"]) / "run.json").read_text())["max_tokens"] == 8192

    # An explicit null (a hand-edited run.json, not merely a missing key) also
    # falls back to the default -- this is the branch `prior.get(k) if … is
    # not None else DEFAULT` exists for; a plain `prior.get(k, default)` would
    # inherit None here and traceback in the char_budget arithmetic.
    prior["max_tokens"] = None
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    assert m.main(["resume", run_dir.name]) == 0
    fourth = json.loads(capsys.readouterr().out)
    assert json.loads((Path(fourth["run_dir"]) / "run.json").read_text())["max_tokens"] == 8192

    # A hand-edited run.json can carry anything JSON allows for this key, not
    # just null or a missing key. A non-int inherited value also falls back to
    # the default rather than tracebacking in preflight's `>=` comparison.
    prior["max_tokens"] = "lots"
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    assert m.main(["resume", run_dir.name]) == 0
    fifth = json.loads(capsys.readouterr().out)
    assert json.loads((Path(fifth["run_dir"]) / "run.json").read_text())["max_tokens"] == 8192


def test_ollama_missing_model_says_not_available_and_names_ollama_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--provider", "ollama",
                 "--model", "gemma4:latest", "t"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "model 'gemma4:latest' not available" in err
    assert "Pull or run it first: ollama run gemma4:latest" in err
    assert "'gemma4:latest'" in err            # the tag reminder
    assert "lms load" not in err


def test_openai_missing_model_still_says_lms_load(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--model", "no/such-model", "t"])
    assert rc == 2
    err = capsys.readouterr().err
    assert "model 'no/such-model' not loaded" in err
    assert "Load it with: lms load no/such-model" in err


def test_resume_refuses_switching_between_openai_and_ollama(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    prior = json.loads((run_dir / "run.json").read_text())
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    assert m.main(["resume", run_dir.name, "--provider", "ollama"]) == 2
    assert "resume it with that provider" in capsys.readouterr().err


def test_branch_from_an_invalid_slug_exits_2_and_creates_nothing(tmp_path, monkeypatch, capsys):
    # Spec §4.1: `--branch-from @<slug>` now goes through the SAME rule
    # `runs snapshot` uses, instead of resume.resolve_run_dir, which treats
    # anything with a separator as a path.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none",
                 "--branch-from", "@../escape", "t"])
    assert rc == 2
    assert "invalid run slug '../escape'" in capsys.readouterr().err
    assert not (tmp_path / "runs").exists()
    assert not (repo / ".worktrees").exists()


def test_empty_feedback_is_treated_as_absent_and_recorded_null(tmp_path, monkeypatch, capsys):
    # Spec §6: normalized at PARSE, so the completed-run gate, the resume
    # prompt and run.json all agree -- which is what makes
    # docs/transcript-schema.md's "null means a resume without feedback" true.
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    prior = json.loads((run_dir / "run.json").read_text())
    prior["status"] = "completed"
    (run_dir / "run.json").write_text(json.dumps(prior))
    assert m.main(["resume", run_dir.name, "--feedback", ""]) == 2
    assert "pass --feedback to continue it" in capsys.readouterr().err


def test_whitespace_only_feedback_is_absent_too_and_recorded_null(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    prior = json.loads((run_dir / "run.json").read_text())
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    assert m.main(["resume", run_dir.name, "--feedback", "   \n\t "]) == 0
    second = json.loads(capsys.readouterr().out)
    assert json.loads((Path(second["run_dir"]) / "run.json").read_text())["feedback"] is None


def test_non_utf8_feedback_file_exits_2(tmp_path, monkeypatch, capsys):
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    prior = json.loads((run_dir / "run.json").read_text())
    prior["status"] = "max_turns"
    (run_dir / "run.json").write_text(json.dumps(prior))
    bad = tmp_path / "feedback.bin"
    bad.write_bytes(b"\xff\xfe not text")
    assert m.main(["resume", run_dir.name, "--feedback-file", str(bad)]) == 2
    assert f"cannot read feedback file '{bad}'" in capsys.readouterr().err


def test_explicit_null_verify_fields_in_run_json_fall_back_to_defaults(tmp_path, monkeypatch, capsys):
    # Spec §6: a hand-edited run.json carrying `"verify_rounds": null` must not
    # make args.verify_rounds None -- `.get(k, default)` would.
    m, repo, rc = _first_run(monkeypatch, tmp_path, None)
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])
    prior = json.loads((run_dir / "run.json").read_text())
    prior["status"] = "max_turns"
    prior["verify_rounds"] = None
    prior["verify_timeout"] = None
    (run_dir / "run.json").write_text(json.dumps(prior))
    patch_provider(monkeypatch, m, lambda base_url=None: _ScriptedClient(base_url))
    assert m.main(["resume", run_dir.name]) == 0
    second = json.loads(capsys.readouterr().out)
    resumed = json.loads((Path(second["run_dir"]) / "run.json").read_text())
    assert resumed["verify_rounds"] == m.DEFAULT_VERIFY_ROUNDS
    assert resumed["verify_timeout"] == m.DEFAULT_VERIFY_TIMEOUT


# --- issue #63: --home-size, and the shared _tmpfs_size validator it shares
# with --tmp-size/--gitdir-size -----------------------------------------


def test_home_size_docker_mode_custom_value_flows_to_config_transcript_and_run_json(
        tmp_path, monkeypatch, capsys):
    from dirtywork.procs import Captured
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))
    cfgs = []
    _install_immediate_done_docker_fakes(m, monkeypatch, cfgs=cfgs)

    rc = m.main(["run", "--repo", str(repo), "--home-size", "1G", "some task"])

    assert rc == 0
    assert cfgs[0].home_size == "1g"  # the DockerConfig the sandbox was built with

    payload = json.loads(capsys.readouterr().out)
    run_dir = Path(payload["run_dir"])
    run_json = json.loads((run_dir / "run.json").read_text())
    assert run_json["home_size"] == "1g"
    assert run_json["tmp_size"] == "1g"          # untouched default, still recorded
    assert run_json["gitdir_size"] == "512m"     # untouched default, still recorded
    assert run_json["sandbox"] == "docker"       # unchanged shape: a string, not a dict

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_start = next(e for e in events if e["event"] == "run_start")
    assert run_start["sandbox"]["home_size"] == "1g"


def test_home_size_docker_mode_default_is_256m(tmp_path, monkeypatch, capsys):
    from dirtywork.procs import Captured
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))
    _install_immediate_done_docker_fakes(m, monkeypatch)

    rc = m.main(["run", "--repo", str(repo), "some task"])

    assert rc == 0
    payload = json.loads(capsys.readouterr().out)
    run_json = json.loads((Path(payload["run_dir"]) / "run.json").read_text())
    assert run_json["home_size"] == "256m"

    transcript_files = list((tmp_path / "runs").rglob("transcript.jsonl"))
    events = [json.loads(l) for l in transcript_files[0].read_text().splitlines()]
    run_start = next(e for e in events if e["event"] == "run_start")
    assert run_start["sandbox"]["home_size"] == "256m"


def test_tmpfs_size_fields_are_null_in_host_mode(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)

    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "some task"])

    assert rc == 0
    run_json = _read_only_run_json(tmp_path)
    assert run_json["tmp_size"] is None
    assert run_json["gitdir_size"] is None
    assert run_json["home_size"] is None
    assert run_json["sandbox"] == "none"


def test_run_json_names_the_process_that_works_on_the_run(tmp_path, monkeypatch, capsys):
    m = _install_host_harness(monkeypatch, tmp_path)

    assert m.main(["run", "--repo", str(_host_repo(tmp_path)), "--sandbox", "none", "some task"]) == 0

    run_json = _read_only_run_json(tmp_path)
    assert (run_json["host_pid"], run_json["host_start"]) == (os.getpid(), process_start(os.getpid()))


@pytest.mark.parametrize("flag", ["--tmp-size", "--gitdir-size", "--home-size"])
@pytest.mark.parametrize("value", [
    "1024", "0", "00256m", "1.5g", "256mb", "256MiB", "50%",
    "1g,exec", "1t", "+256m", "256 m", "", "256m\n",
])
def test_bad_tmpfs_size_rejected_by_all_three_flags(flag, value, capsys):
    import dirtywork.__main__ as m
    with pytest.raises(SystemExit) as ei:
        m._parse_args(["run", "--repo", "/x", flag, value, "task"])
    assert ei.value.code == 2
    err = capsys.readouterr().err
    assert flag in err
    assert "expected a size like 256m or 1g" in err


_CANONICAL_TMPFS_SIZES = [  # (as typed, as recorded) -- case folds, nothing else changes
    ("256m", "256m"), ("256M", "256m"), ("1G", "1g"),
    ("1024k", "1024k"), ("1024K", "1024k"), ("999999g", "999999g"),
]


@pytest.mark.parametrize("raw,canonical", _CANONICAL_TMPFS_SIZES)
def test_home_size_flag_canonicalizes_through_the_cli_parser(raw, canonical):
    import dirtywork.__main__ as m
    args = m._parse_args(["run", "--repo", "/x", "--home-size", raw, "task"])
    assert args.home_size == canonical


@pytest.mark.parametrize("raw,canonical", _CANONICAL_TMPFS_SIZES)
def test_tmpfs_size_direct(raw, canonical):
    import dirtywork.__main__ as m
    assert m._tmpfs_size(raw) == canonical


def test_tmpfs_size_parser_defaults_match_dockerconfig(tmp_path, monkeypatch):
    # Item 4: one place for the three tmpfs-size defaults -- DockerConfig's
    # own dataclass field defaults -- not a second "1g"/"512m"/"256m" copy
    # in the argparse setup.
    import dirtywork.__main__ as m
    from dirtywork.sandbox.docker_args import DockerConfig
    defaults = DockerConfig()
    args = m._parse_args(["run", "--repo", "/x", "task"])
    assert args.tmp_size == defaults.tmp_size
    assert args.gitdir_size == defaults.gitdir_size
    assert args.home_size == defaults.home_size
    # resume: None until _load_resume_target fills it in from run.json/default
    resume_args = m._parse_args(["resume", "slug"])
    assert resume_args.tmp_size is None
    assert resume_args.gitdir_size is None
    assert resume_args.home_size is None


# --- issue #63: resume inherits --tmp-size/--gitdir-size/--home-size from
# the run it continues -----------------------------------------------------


def _docker_run_and_resume_scaffold(tmp_path, monkeypatch):
    """First-run + resume plumbing for the docker-mode tmpfs-size resume
    tests below (same fakes as _install_immediate_done_docker_fakes: a
    scripted 'done' LLM reply and a no-op DockerSandbox). `cfgs` collects
    the DockerConfig each fake sandbox construction got, in call order --
    cfgs[0] is the first run, cfgs[1] the first resume, and so on."""
    from dirtywork.procs import Captured
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    monkeypatch.setattr(m.docker_cli, "run",
                        lambda argv, *, timeout, stdin=None: Captured(1, b"", False, False))
    cfgs = []
    _install_immediate_done_docker_fakes(m, monkeypatch, cfgs=cfgs)
    return m, repo, cfgs


def test_resume_inherits_and_overrides_tmpfs_sizes_in_docker_mode(tmp_path, monkeypatch, capsys):
    m, repo, cfgs = _docker_run_and_resume_scaffold(tmp_path, monkeypatch)
    rc = m.main(["run", "--repo", str(repo), "--home-size", "2g", "--tmp-size", "2g",
                 "--gitdir-size", "1g", "some task"])
    assert rc == 0
    first = json.loads(capsys.readouterr().out)
    assert cfgs[0].home_size == "2g"
    assert cfgs[0].tmp_size == "2g"
    assert cfgs[0].gitdir_size == "1g"

    # (a) resume without flags inherits all three from the run it continues
    rc = m.main(["resume", Path(first["run_dir"]).name, "--feedback", "keep going"])
    assert rc == 0
    second = json.loads(capsys.readouterr().out)
    assert cfgs[1].home_size == "2g"
    assert cfgs[1].tmp_size == "2g"
    assert cfgs[1].gitdir_size == "1g"
    second_json = json.loads((Path(second["run_dir"]) / "run.json").read_text())
    assert second_json["home_size"] == "2g"
    assert second_json["tmp_size"] == "2g"
    assert second_json["gitdir_size"] == "1g"

    # (b) an explicit flag on resume overrides the inherited value
    rc = m.main(["resume", Path(second["run_dir"]).name, "--feedback", "keep going",
                 "--home-size", "1G"])
    assert rc == 0
    third = json.loads(capsys.readouterr().out)
    assert cfgs[2].home_size == "1g"    # canonicalized, and NOT the inherited 2g
    assert cfgs[2].tmp_size == "2g"     # unflagged sibling still inherits
    third_json = json.loads((Path(third["run_dir"]) / "run.json").read_text())
    assert third_json["home_size"] == "1g"


def test_resume_tmpfs_sizes_fall_back_to_defaults_for_missing_null_and_invalid_values(
        tmp_path, monkeypatch, capsys):
    # Mirrors test_resume_inherits_max_tokens_and_a_pre_0_10_run_falls_back_to_the_default's
    # shape: repeatedly hand-edit the SAME prior run.json and resume it again,
    # covering the fallback cases _inherit_tmpfs_size exists for.
    m, repo, cfgs = _docker_run_and_resume_scaffold(tmp_path, monkeypatch)
    rc = m.main(["run", "--repo", str(repo), "--home-size", "2g", "--tmp-size", "2g",
                 "--gitdir-size", "1g", "some task"])
    assert rc == 0
    first = json.loads(capsys.readouterr().out)
    run_dir = Path(first["run_dir"])

    # (c) a pre-1.0 run.json has no tmp_size/gitdir_size/home_size keys at all
    prior = json.loads((run_dir / "run.json").read_text())
    prior["status"] = "max_turns"
    del prior["tmp_size"], prior["gitdir_size"], prior["home_size"]
    (run_dir / "run.json").write_text(json.dumps(prior))
    assert m.main(["resume", run_dir.name]) == 0
    resumed = json.loads((Path(json.loads(capsys.readouterr().out)["run_dir"])
                          / "run.json").read_text())
    assert resumed["home_size"] == "256m"
    assert resumed["tmp_size"] == "1g"
    assert resumed["gitdir_size"] == "512m"

    # (d) an explicit null (hand-edited, not merely a missing key) also
    # falls back to the default
    prior["status"] = "max_turns"
    prior["tmp_size"] = None
    prior["gitdir_size"] = None
    prior["home_size"] = None
    (run_dir / "run.json").write_text(json.dumps(prior))
    assert m.main(["resume", run_dir.name]) == 0
    resumed = json.loads((Path(json.loads(capsys.readouterr().out)["run_dir"])
                          / "run.json").read_text())
    assert resumed["home_size"] == "256m"
    assert resumed["tmp_size"] == "1g"
    assert resumed["gitdir_size"] == "512m"

    # (e) an invalid recorded value -- something _tmpfs_size itself would
    # reject (a 't' unit, an int, ...) -- also falls back to the default
    # rather than tracebacking or handing DockerConfig a bad value.
    prior["status"] = "max_turns"
    prior["home_size"] = "1t"
    prior["tmp_size"] = 2048            # not even a string
    prior["gitdir_size"] = "00256m"     # leading zero, same rule as the CLI parser
    (run_dir / "run.json").write_text(json.dumps(prior))
    assert m.main(["resume", run_dir.name]) == 0
    resumed_json = json.loads(capsys.readouterr().out)
    resumed = json.loads((Path(resumed_json["run_dir"]) / "run.json").read_text())
    assert resumed["home_size"] == "256m"
    assert resumed["tmp_size"] == "1g"
    assert resumed["gitdir_size"] == "512m"
