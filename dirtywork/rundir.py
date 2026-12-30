from __future__ import annotations

import errno
import json
import os
import re
import stat
import secrets
import time
from contextlib import contextmanager
from pathlib import Path

from .osfs import open_nofollow

DIRTYWORK_HOME = Path.home() / ".dirtywork"
RUNS_DIR = DIRTYWORK_HOME / "runs"
BENCH_HOME = DIRTYWORK_HOME / "bench"
BATCHES_DIR = DIRTYWORK_HOME / "batches"


class RunDirError(Exception):
    """Raised when ~/.dirtywork or a per-run directory cannot be trusted."""


def _ensure_owned_dir(path: Path) -> None:
    try:
        os.mkdir(path, mode=0o700)
    except FileExistsError:
        pass
    except OSError as e:
        raise RunDirError(f"cannot create {path}: {e}")
    try:
        st = os.lstat(path)
    except OSError as e:
        raise RunDirError(f"cannot stat {path}: {e}")
    if not stat.S_ISDIR(st.st_mode):
        raise RunDirError(f"{path} exists and is not a directory")
    if hasattr(os, "getuid") and st.st_uid != os.getuid():
        raise RunDirError(f"{path} is not owned by the current user")
    # A pre-existing ~/.dirtywork (or runs/) with group/other-readable perms
    # would leak run slugs/task names via directory listing -- run dirs and
    # transcripts are already created 0700/0600, so tighten the container too.
    if hasattr(os, "getuid") and stat.S_IMODE(st.st_mode) & 0o077:
        try:
            os.chmod(path, 0o700)
        except OSError as e:
            raise RunDirError(f"cannot tighten permissions on {path}: {e}")


def ensure_runs_dir(runs_dir: Path = RUNS_DIR) -> Path:
    runs_dir = Path(runs_dir)
    _ensure_owned_dir(runs_dir.parent)
    _ensure_owned_dir(runs_dir)
    return runs_dir


def ensure_bench_dir(bench_home: Path = BENCH_HOME) -> Path:
    """Same ownership/permission guarantees as ensure_runs_dir, for
    ~/.dirtywork/bench (dirtywork bench's own results directory)."""
    bench_home = Path(bench_home)
    _ensure_owned_dir(bench_home.parent)
    _ensure_owned_dir(bench_home)
    return bench_home


def _create_new_dir(path: Path, taken: str) -> Path:
    """A private folder that was not there before; `taken` says why an existing one is refused."""
    try:
        os.mkdir(path, mode=0o700)
    except FileExistsError:
        raise RunDirError(f"{path} already exists{taken}")
    except OSError as e:
        raise RunDirError(f"cannot create {path}: {e}")
    return path


def create_run_dir(runs_dir: Path, slug: str) -> Path:
    return _create_new_dir(Path(runs_dir) / slug, " — slug collision")


# Spec §4.1. A slug arrives from the command line (`runs show <slug>`,
# `--branch-from @<slug>`) or from a results file; it must never be able to
# name a path outside `runs_dir`.
_SLUG_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*")


def iter_run_dirs(runs_dir: Path):
    """Every folder under `runs_dir` that holds a run.json, in name order."""
    runs_dir = Path(runs_dir)
    if not runs_dir.is_dir():
        return
    for d in sorted(runs_dir.iterdir()):
        if d.is_dir() and (d / "run.json").exists():
            yield d


def run_dir_for(slug: str, runs_dir: Path) -> Path:
    """`<runs_dir>/<slug>` for a plain slug ONLY. Raises RunDirError.

    The ONE rule, in one place: `dirtywork runs …` reaches it through
    `runs._run_dir_for` (re-raised as RunsError) and `--branch-from @<slug>`
    through `__main__._resolve_branch_from` (re-raised as PreflightFailure).
    Before 0.10 the second route went through the path-permissive
    `resume.resolve_run_dir`, so `@../x` and `@/etc` were accepted by one
    entry point and refused by the other. This does NOT require the directory
    to exist -- a syntactically valid slug that names no run gets each
    caller's own "unknown run" message."""
    if not _SLUG_RE.fullmatch(slug) or slug in (".", ".."):
        raise RunDirError(f"invalid run slug '{slug}'")
    runs_dir = Path(runs_dir)
    run_dir = runs_dir / slug
    try:
        if run_dir.resolve().parent != runs_dir.resolve():
            raise RunDirError(f"invalid run slug '{slug}'")
    except OSError as e:
        raise RunDirError(f"cannot resolve run '{slug}': {e}")
    return run_dir


BATCH_NAME_RULE = "lower-case letters, digits and hyphens, starting with a letter or digit, at most 64 characters"
_BATCH_NAME_RE = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")


def valid_batch_name(name) -> bool:
    return isinstance(name, str) and _BATCH_NAME_RE.fullmatch(name) is not None


def recorded_batch(data: dict) -> str | None:
    """The batch a run record names. A record can be edited by hand, so only a valid name counts."""
    name = data.get("batch")
    return name if valid_batch_name(name) else None


def run_json_or_none(run_dir: Path) -> dict | None:
    """run.json as a dict; None when it cannot be read or is not one."""
    try:
        data = read_run_json(run_dir)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def batch_name_taken(name: str) -> bool:
    """Whether a batch folder or a run record already has this name."""
    if os.path.lexists(BATCHES_DIR / name):
        return True
    return any(recorded_batch(run_json_or_none(run_dir) or {}) == name
               for run_dir in iter_run_dirs(RUNS_DIR))


def create_batch_dir(name: str) -> Path:
    """A new folder for one batch, private like the run folders; an existing one is refused."""
    ensure_runs_dir(BATCHES_DIR)
    return _create_new_dir(BATCHES_DIR / name, ": a batch name is used once")


class RunJsonConflict(OSError):
    """The run changed after the caller read it."""


def run_json_signature(data: dict) -> str:
    """A content signature independent of JSON indentation and key order."""
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


class ExportInProgress(OSError):
    """A `runs export` or `runs clean` of this run holds the export lock."""


# What an attempt to lock raises when another holds the lock (Windows says EACCES or EDEADLK).
_LOCK_HELD = (errno.EAGAIN, errno.EWOULDBLOCK, errno.EACCES, errno.EDEADLK)


@contextmanager
def file_lock(lock: Path, wait: float, busy_exc, busy_msg: str, *, on_wait=None):
    """An exclusive OS lock on the file `lock`, made if need be. Waits up to `wait` seconds for
    another holder and calls `on_wait` before each new attempt, then raises `busy_exc`. A file
    that cannot be locked at all raises OSError at once."""
    # Keep the inode in place: unlinking a lock lets a second writer lock a
    # different inode. OS locks are released even if the process is killed.
    fd = open_nofollow(lock, os.O_RDWR | os.O_CREAT, 0o600, cloexec=True)
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
            raise OSError(f"unsafe run metadata lock: {lock}")
        if os.name == "nt":
            import msvcrt
            def acquire():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            def release():
                os.lseek(fd, 0, os.SEEK_SET)
                msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            def acquire():
                fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            def release():
                fcntl.flock(fd, fcntl.LOCK_UN)
        deadline = time.monotonic() + wait
        while True:
            try:
                acquire()
                break
            except OSError as e:
                if e.errno not in _LOCK_HELD:
                    raise
                if time.monotonic() >= deadline:
                    raise busy_exc(f"{busy_msg}: {lock}")
                if on_wait is not None:
                    on_wait()
                time.sleep(0.01)
        try:
            yield
        finally:
            release()
    finally:
        os.close(fd)


def _run_json_lock(run_dir: Path):
    return file_lock(run_dir / ".run.json.lock", 5, OSError, "run metadata is busy")


def export_lock(run_dir: Path):
    """Exclusive lock for one `runs export` or `runs clean` of a run at a time. It waits 0.2 s, so
    that `runs end`, which only asks whether it is held, does not make another command refuse.
    A different file from the run.json lock, which update_run_json takes while
    this one is held."""
    return file_lock(run_dir / ".export.lock", 0.2, ExportInProgress, "export is in progress")


def export_busy_text(slug: str) -> str:
    """What a command that finds the export lock held says."""
    return f"another 'runs export' or a 'runs clean' of '{slug}' is in progress; wait for it to finish"


def export_lock_held(run_dir: Path) -> bool:
    """Whether a `runs export` or `runs clean` of this run is at work. The question takes the lock for
    a moment; False when it cannot be taken for another reason, for then both refuse too."""
    try:
        with export_lock(run_dir):
            return False
    except ExportInProgress:
        return True
    except OSError:
        return False


def write_json_atomic(path: Path, data) -> None:
    """Write `data` as JSON to `path` atomically: a private temporary file in
    the same directory (exclusive create, mode 0600, never through a symlink),
    then os.replace. A reader sees the old file or the whole new one, never a
    part. The one writer for run.json, --run-info-file and --result-file."""
    path = Path(path)
    for _ in range(100):
        tmp_path = path.parent / f".{path.name}.{secrets.token_hex(16)}.tmp"
        try:
            fd = open_nofollow(tmp_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, cloexec=True)
            break
        except FileExistsError:
            continue
    else:
        raise OSError(f"cannot allocate a private temporary file beside {path}")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
            fh.write("\n")
        os.replace(str(tmp_path), str(path))
    finally:
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass


def write_run_json(run_dir: Path, data: dict, *, expected_signature=None) -> None:
    """Atomically replace metadata using an exclusive, private temporary file.

    All writers serialize the compare-and-replace, so an expected signature
    rejects stale read/modify/write operations without losing newer fields.
    """
    run_dir = Path(run_dir)
    with _run_json_lock(run_dir):
        if expected_signature is not None:
            if run_json_signature(read_run_json(run_dir)) != expected_signature:
                raise RunJsonConflict("run metadata changed; retry the operation")
        write_json_atomic(run_dir / "run.json", data)


def update_run_json(run_dir: Path, transform) -> dict:
    """Apply a pure merge operation to fresh metadata, retrying conflicts."""
    for _ in range(20):
        current = read_run_json(run_dir)
        signature = run_json_signature(current)
        updated = transform(current)
        try:
            write_run_json(run_dir, updated, expected_signature=signature)
            return updated
        except RunJsonConflict:
            continue
    raise RunJsonConflict("run metadata kept changing; retry the operation")


def read_run_json(run_dir: Path) -> dict:
    with open(run_dir / "run.json", "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except RecursionError:
            raise ValueError("it is nested too deeply") from None
