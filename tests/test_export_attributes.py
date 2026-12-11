from __future__ import annotations

import io
import tarfile
from pathlib import Path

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
    for rule in ("-export-ignore", "-export-subst", "diff=dw-none", "-text", "-eol", "-filter"):
        assert rule in attrs
    assert " -diff" not in attrs and "binary" not in attrs  # a real binary stays binary
    assert "{" not in attrs  # the script goes through str.format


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
