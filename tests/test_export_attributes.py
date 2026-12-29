from __future__ import annotations

import io
import os
import subprocess
import tarfile
from pathlib import Path

import pytest

from dirtywork.sandbox.docker_args import DockerConfig
from dirtywork.sandbox.export import export_run
from dirtywork.sandbox.lifecycle import ENV_INIT_SCRIPT, EXPORT_ATTRIBUTES
from tests.docker_fakes import FakeDocker, _ok
from tests.test_export_flow import _make_tar

X = ["exec", "-w", "/work", "dw-abc123-export", "/usr/bin/git"]


def _export(tmp_path, ls_files: bytes, tar: bytes):
    fake = FakeDocker()
    fake.script(["create"], _ok())
    fake.script(["exec"], _ok())
    fake.script(X + ["write-tree"], _ok(b"treehash1234\n"))
    fake.script(X + ["ls-files", "-s", "-z"], _ok(ls_files))
    fake.script_popen_stdout(
        ["docker"] + X + ["archive", "--format=tar", "treehash1234"], tar)
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: /somewhere\n")
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    artifacts = export_run(
        DockerConfig(), slug="abc123", base_commit="deadbeef" * 5, worktree=worktree,
        run_dir=run_dir, objects_dir=Path("/repo/.git/objects"),
        image_ref="dirtywork/worker@sha256:" + "a" * 64, uid=501, gid=20,
        repo_label="deadbeef", run=fake.run, popen=fake.popen,
    )
    return fake, artifacts, worktree


def test_init_script_overrides_worker_and_repo_attributes():
    attrs = next(p for p in ENV_INIT_SCRIPT.split("; ") if "info/attributes" in p and "echo" in p)
    for rule in ("-export-ignore", "-export-subst", "diff=dw-none", "-filter"):
        assert rule in attrs
    assert " -diff" not in attrs and "binary" not in attrs  # a real binary stays binary
    assert "{" not in attrs  # the script goes through str.format


def _git(cwd, *args, **env) -> bytes:
    """Real git without any config of the machine, as in the export container."""
    return subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args], cwd=cwd, check=True,
        capture_output=True, env={**os.environ, "GIT_CONFIG_GLOBAL": os.devnull,
                                  "GIT_CONFIG_NOSYSTEM": "1", **env}).stdout


def _checkout_and_export_dir(tmp_path, attributes: str, files: dict):
    """A commit, its checkout, and an export git directory as the init script makes it."""
    repo, work, gitdir = tmp_path / "repo", tmp_path / "work", tmp_path / "gitdir"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / ".gitattributes").write_bytes(attributes.encode())
    for name, content in files.items():
        (repo / name).write_bytes(content)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "base")
    _git(tmp_path, "clone", "-q", str(repo), str(work))
    (work / ".git").rename(gitdir)
    (gitdir / "info").mkdir(exist_ok=True)
    (gitdir / "info" / "attributes").write_text(EXPORT_ATTRIBUTES + "\n")
    return work, {"GIT_DIR": str(gitdir), "GIT_WORK_TREE": str(work)}


def _export_tree(work, env) -> str:
    _git(work, "read-tree", "HEAD", **env)
    _git(work, "add", "-A", **env)
    return _git(work, "write-tree", **env).decode().strip()


@pytest.mark.parametrize("attributes", [
    "*.bat text eol=crlf\n", "* text=auto eol=crlf\n", "*.id ident\n",
    "*.u16 text working-tree-encoding=UTF-16\n",
])
def test_files_that_nobody_touched_are_not_changes(tmp_path, attributes):
    work, env = _checkout_and_export_dir(tmp_path, attributes, {
        "a.txt": b"one\ntwo\n", "run.bat": b"@echo off\necho hi\n", "v.id": b"$Id$\n",
        "w.u16": "hello\n".encode("utf-16")})
    (work / "a.txt").write_bytes((work / "a.txt").read_bytes().replace(b"two", b"three"))
    tree = _export_tree(work, env)
    assert _git(work, "diff", "--name-only", "HEAD", tree, **env) == b"a.txt\n"
    assert _git(work, "diff", "--numstat", "HEAD", tree, **env) == b"1\t1\ta.txt\n"
    # the exported files are the files of the worker, byte for byte
    with tarfile.open(fileobj=io.BytesIO(_git(work, "archive", "--format=tar", tree, **env))) as tar:
        exported = {m.name: tar.extractfile(m).read() for m in tar.getmembers() if m.isfile()}
    assert exported == {p.name: p.read_bytes() for p in work.iterdir() if p.is_file()}


def test_attributes_of_the_worker_hide_no_file_and_no_content(tmp_path):
    work, env = _checkout_and_export_dir(tmp_path, "", {"a.txt": b"one\n", "b.txt": b"$Format:%H$\n"})
    (work / ".gitattributes").write_text("* -diff export-ignore export-subst filter=evil\n")
    (work / "a.txt").write_bytes(b"two\n")
    ran = tmp_path / "ran"
    _git(work, "config", "filter.evil.clean", f"touch '{ran.as_posix()}'; cat", **env)
    tree = _export_tree(work, env)
    patch = _git(work, "diff", "HEAD", tree, **env)
    assert b"-one\n+two\n" in patch and b"Binary files" not in patch
    with tarfile.open(fileobj=io.BytesIO(_git(work, "archive", "--format=tar", tree, **env))) as tar:
        assert sorted(tar.getnames()) == [".gitattributes", "a.txt", "b.txt"]
        assert tar.extractfile("b.txt").read() == b"$Format:%H$\n"
    assert not ran.exists()


def test_init_exec_carries_the_attributes_override(tmp_path):
    fake, artifacts, _ = _export(
        tmp_path, b"100644 " + b"b" * 40 + b" 0\ta.txt\0", _make_tar([{"name": "a.txt", "content": b"a"}]))
    assert artifacts.export_status == "ok"
    init = next(c[0] for c in fake.calls if c[0][0] == "exec" and "-c" in c[0]
                and "/gitdir/info/attributes" in c[0][c[0].index("-c") + 1])
    assert "export-ignore" in init[init.index("-c") + 1]


def test_archive_missing_a_blob_is_export_failed_and_keeps_the_volume(tmp_path):
    ls = b"100644 " + b"b" * 40 + b" 0\ta.txt\0" + b"100644 " + b"c" * 40 + b" 0\ttests/t.py\0"
    fake, artifacts, worktree = _export(
        tmp_path, ls, _make_tar([{"name": "a.txt", "content": b"a"}]))
    assert artifacts.export_status == "export_failed: export archive holds 1 files but the tree has 2"
    assert not any(c[0][:2] == ["volume", "rm"] for c in fake.calls)
    assert [p.name for p in worktree.iterdir()] == [".git"]


def test_directories_and_gitlinks_do_not_count_as_blobs(tmp_path):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as tar:
        d = tarfile.TarInfo("vendor/x/")
        d.type = tarfile.DIRTYPE
        tar.addfile(d)
        f = tarfile.TarInfo("a.txt")
        f.size = 1
        tar.addfile(f, io.BytesIO(b"a"))
    ls = b"160000 " + b"a" * 40 + b" 0\tvendor/x\0" + b"100644 " + b"b" * 40 + b" 0\ta.txt\0"
    fake = FakeDocker()
    fake.script(["create"], _ok())
    fake.script(["exec"], _ok())
    fake.script(X + ["write-tree"], _ok(b"treehash1234\n"))
    fake.script(X + ["ls-files", "-s", "-z"], _ok(ls))
    fake.script(X + ["ls-tree", "-r", "-z", "deadbeef" * 5], _ok(b"160000 commit " + b"a" * 40 + b"\tvendor/x\0"))
    fake.script_popen_stdout(["docker"] + X + ["archive", "--format=tar", "treehash1234"], buf.getvalue())
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: /somewhere\n")
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    artifacts = export_run(
        DockerConfig(), slug="abc123", base_commit="deadbeef" * 5, worktree=worktree,
        run_dir=run_dir, objects_dir=Path("/repo/.git/objects"),
        image_ref="dirtywork/worker@sha256:" + "a" * 64, uid=501, gid=20,
        repo_label="deadbeef", run=fake.run, popen=fake.popen,
    )
    assert artifacts.export_status == "ok"
    assert artifacts.worktree_files == 2


def test_nested_repository_gets_the_same_attributes_override(tmp_path):
    from dirtywork.sandbox.export import EXPORT_GIT_ENTRIES_SCRIPT
    fake = FakeDocker()
    fake.script(["create"], _ok())
    fake.script(["exec"], _ok())
    fake.script(["exec", "-w", "/work", "dw-abc123-export", "/bin/sh", "-c", EXPORT_GIT_ENTRIES_SCRIPT],
                _ok(b"/work/a/.git\0"))
    fake.script(X + ["write-tree"], _ok(b"treehash1234\n"))
    fake.script(X + ["ls-files", "-s", "-z"], _ok(b""))
    fake.script_popen_stdout(["docker"] + X + ["archive", "--format=tar", "treehash1234"], _make_tar([]))
    worktree = tmp_path / "wt"
    worktree.mkdir()
    (worktree / ".git").write_text("gitdir: /somewhere\n")
    run_dir = tmp_path / "rundir"
    run_dir.mkdir()
    export_run(
        DockerConfig(), slug="abc123", base_commit="deadbeef" * 5, worktree=worktree,
        run_dir=run_dir, objects_dir=Path("/repo/.git/objects"),
        image_ref="dirtywork/worker@sha256:" + "a" * 64, uid=501, gid=20,
        repo_label="deadbeef", run=fake.run, popen=fake.popen,
    )
    calls = [c[0] for c in fake.calls]
    init = next(i for i, c in enumerate(calls) if "GIT_DIR=/tmp/nested-0" in c and c[-1] == "--template=")
    attrs = calls[init + 1]  # right after the nested init, before any git add
    assert "GIT_DIR=/tmp/nested-0" in attrs and attrs[attrs.index("-c") + 1].count(EXPORT_ATTRIBUTES) == 1
    assert "$GIT_DIR/info/attributes" in attrs[attrs.index("-c") + 1]
    assert f"echo '{EXPORT_ATTRIBUTES}' > /gitdir/info/attributes" in ENV_INIT_SCRIPT
