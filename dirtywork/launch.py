"""One `dirtywork run` or `resume` as a process of its own: start it, stop it,
and read how it ended from the files it leaves (issue #110, and #213 after it)."""
from __future__ import annotations

import json
import os
import signal
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

from . import review, rundir

RUN_INFO_FILE, RESULT_FILE, STDERR_FILE = "run-info.json", "result.json", "stderr.txt"
MAX_ERROR_CHARS = 500

# The child must run the package that this process runs, whatever the current
# folder or an installed copy holds, and hand its environment on unchanged. The
# folder leaves sys.path again so that nothing in it shadows the standard library.
_PACKAGE_HOME = str(Path(__file__).absolute().parent.parent)
_BOOT = ("import sys; home = sys.argv.pop(1); sys.path.insert(0, home); import dirtywork; "
         "sys.path.remove(home); from dirtywork.__main__ import main; sys.exit(main())")


@dataclass(frozen=True)
class Outcome:
    status: str | None      # the run's own status; None when it never became a run
    exit_code: int | None   # of the result file or the process (128 plus N); None without one
    run_dir: Path | None
    fields: dict            # the run's stdout JSON, else its run record, else {}
    error: str | None       # why it did not start, or dirtywork's reason for how it ended


class Launch:
    def __init__(self, process: subprocess.Popen, folder: Path):
        self._process = process
        self._folder = folder
        self._stopped = False

    def running(self) -> bool:
        return self._process.poll() is None

    def stop(self) -> None:
        """One SIGTERM, to the run and not to its group: it ends its helpers itself."""
        if not self._stopped and self.running():
            self._stopped = True
            self._process.terminate()

    def outcome(self) -> Outcome:
        if self.running():
            raise RuntimeError("the run has not ended")
        return read_outcome(self._folder, self._process.returncode)


def start(argv: list[str], folder: Path) -> Launch:
    """`argv` is ["run", ...] or ["resume", ...]. `folder` takes the files of this
    one launch. Raises OSError when no process can be started."""
    command, *rest = argv
    # Right after the subcommand: a task may follow `--`.
    child = [sys.executable, "-P", "-c", _BOOT, _PACKAGE_HOME, command,
             f"--run-info-file={folder / RUN_INFO_FILE}",
             f"--result-file={folder / RESULT_FILE}", *rest]
    # O_EXCL: the mode holds, and no earlier launch's files are read as this one's.
    stderr = os.open(folder / STDERR_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        # A session of its own: a Ctrl-C in the terminal reaches only the parent.
        process = subprocess.Popen(child, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                                   stderr=stderr, start_new_session=True)
    finally:
        os.close(stderr)
    return Launch(process, folder)


def read_outcome(folder: Path, returncode: int) -> Outcome:
    """How the launch in `folder` ended, its process having ended with `returncode`."""
    result = _read_object(folder / RESULT_FILE)
    exit_code = result.get("exit_code")
    if not isinstance(exit_code, int):
        exit_code = returncode if returncode >= 0 else 128 - returncode
    return (_from_result(result, exit_code)
            or _from_record(folder, exit_code, returncode)
            or Outcome(None, exit_code, None, {},
                       cut(_stderr_message(folder / STDERR_FILE) or _ending(returncode))))


def _from_result(result: dict, exit_code: int) -> Outcome | None:
    fields = _parse_object(result.get("stdout"))
    status = fields.get("status")
    if not isinstance(status, str):
        return None
    reason = review.worker_words(fields)[1]
    return Outcome(status, exit_code, _path(fields.get("run_dir")), fields,
                   cut(reason) if reason else None)


def _from_record(folder: Path, exit_code: int, returncode: int) -> Outcome | None:
    """For a run that left no result, because it was killed for example."""
    run_dir = _path(_read_object(folder / RUN_INFO_FILE).get("run_dir"))
    if run_dir is None:
        return None
    record = rundir.run_json_or_none(run_dir) or {}
    return Outcome(review.closed_status(record, run_dir=run_dir), exit_code, run_dir, record,
                   f"the run left no result: {_ending(returncode)}")


def _parse_object(text) -> dict:
    """The JSON object in `text`; {} for anything else, so that a broken or
    half-written file counts as absent."""
    try:
        data = json.loads(text)
    except (TypeError, ValueError, RecursionError):
        return {}
    return data if isinstance(data, dict) else {}


def _read_object(path: Path) -> dict:
    try:
        return _parse_object(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _path(value) -> Path | None:
    return Path(value) if isinstance(value, str) and value else None


def _stderr_message(path: Path) -> str | None:
    """The last `error:` message up to the end, else the last line, else None."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").strip().split("\n")
    except OSError:
        return None
    for i in reversed(range(len(lines))):
        if lines[i].startswith("error: "):
            return "\n".join(lines[i:]).removeprefix("error: ")
    return lines[-1] or None


def _ending(returncode: int) -> str:
    if returncode >= 0:
        return f"the process exited with code {returncode}"
    try:
        name = signal.Signals(-returncode).name
    except ValueError:
        name = f"signal {-returncode}"
    return f"the process was killed by {name}"


def cut(text: str) -> str:
    return text[:MAX_ERROR_CHARS]
