import errno
import os
import pytest
from dirtywork.osfs import open_nofollow


def test_posix_refuses_file_symlink(tmp_path):
    target = tmp_path / "t"
    target.write_text("x")
    link = tmp_path / "l"
    os.symlink(target, link)
    with pytest.raises(OSError) as ei:
        open_nofollow(link, os.O_WRONLY)
    assert ei.value.errno == errno.ELOOP
    fd = open_nofollow(target, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    os.close(fd)
    assert target.read_text() == ""


def test_posix_keywords_add_only_the_requested_flags(monkeypatch):
    seen = {}

    def fake_open(path, flags, mode):
        seen["flags"] = flags
        seen["mode"] = mode
        return 3

    monkeypatch.setattr(os, "open", fake_open)
    open_nofollow("p", os.O_RDONLY)
    assert seen["flags"] == os.O_RDONLY | os.O_NOFOLLOW and seen["mode"] == 0o600
    open_nofollow("p", os.O_WRONLY, 0o644, cloexec=True, nonblock=True)
    assert seen["flags"] == os.O_WRONLY | os.O_NOFOLLOW | os.O_CLOEXEC | os.O_NONBLOCK and seen["mode"] == 0o644


SITES = {
    # file:line -> (flags passed to open_nofollow, mode, cloexec, nonblock, the literal flags the site composed before #96)
    "tools.py:104":  (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644, True, True,  os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC),
    "tools.py:216":  (os.O_WRONLY, 0o600, True, True,   os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC),
    "tools.py:256":  (os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, True, False,  os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC),
    "tools.py:856":  (os.O_WRONLY, 0o600, True, True,   os.O_WRONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC),
    "rundir.py:105": (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW),
    "transcript.py:37": (os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_APPEND | os.O_NOFOLLOW),
    "workspace.py:171": (os.O_RDONLY, 0o600, False, False, os.O_RDONLY | os.O_NOFOLLOW),
    "workspace.py:185": (os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o644, False, False, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW),
    "bench.py:394":  (os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_APPEND | os.O_NOFOLLOW),
    "sandbox/export.py:255": (os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, False, False, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW),
    "sandbox/export.py:527": (os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600, False, False, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW),
}


@pytest.mark.parametrize("site", sorted(SITES))
def test_posix_composition_is_identical(monkeypatch, site):
    """Each converted site composes exactly the os.open flags it composed before #96."""
    flags, mode, cloexec, nonblock, before = SITES[site]
    seen = {}
    monkeypatch.setattr(os, "open", lambda p, f, m=0o777: seen.update(flags=f) or 3)
    open_nofollow("p", flags, mode, cloexec=cloexec, nonblock=nonblock)
    assert seen["flags"] == before, site


def _raw_nofollow_lines(source):
    import ast
    return [node.lineno for node in ast.walk(ast.parse(source))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "open" and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "os"
            and any(isinstance(part, ast.Attribute) and part.attr == "O_NOFOLLOW"
                    for part in ast.walk(node))]


def test_no_raw_nofollow_opens_outside_osfs():
    """Host Python uses the shared helper, including multiline os.open calls.

    Embedded remote POSIX programs are string data, not host open calls.
    """
    import pathlib
    root = pathlib.Path(__file__).resolve().parent.parent / "dirtywork"
    offenders = []
    for py in root.rglob("*.py"):
        if py.name != "osfs.py":
            offenders.extend(f"{py.relative_to(root)}:{n}" for n in
                             _raw_nofollow_lines(py.read_text(encoding="utf-8")))
    assert offenders == []


def test_nofollow_guard_distinguishes_code_from_remote_program_strings():
    assert _raw_nofollow_lines('remote = "os.open(path, os.O_NOFOLLOW)"') == []
    assert _raw_nofollow_lines("os.open(\n    path,\n    os.O_RDONLY | os.O_NOFOLLOW,\n)") == [1]
