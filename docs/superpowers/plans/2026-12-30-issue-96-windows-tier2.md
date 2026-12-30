# Windows, tier 2: plan (issue #96)

Date: 2026-12-30. Spec: `docs/superpowers/specs/2026-12-30-issue-96-windows-tier2-design.md`, approved the same day.

**Goal:** send Windows users to WSL2 before anything is created, and make the Windows test job readable.

**How:** one run lays shared ground in the tests. Its Windows job decides what the briefs of the batch hold. The batch fixes the rest side by side.

## Rules for every task

- Built by the released dirtywork 0.16.0 with `qwen/qwen3.6-35b-a3b`, in Docker. Gate: the full Python suite and the dashboard tests.
- Each brief is generated from a version that was built and tested first, and replayed by a second program. The worker's result is compared with that version byte for byte.
- Nothing changes in `dirtywork/firewall/`, `dirtywork/firewall_gate.py`, `dirtywork/sandbox/` or `docker/`.
- On Linux and macOS every test that runs today still runs and checks at least the same.
- No brief changes a helper that another test file imports: `_install_host_harness`, `_host_repo`, `_ScriptedClient` (`test_main.py`), `repo`, `_export_args`, `FakeCaptured` (`test_runs.py`), `parts`, `GATE_CTX` (`test_runner.py`), `sentinel` (`test_cancel.py`), `_setup` (`test_clean_keeps_unexported_volume.py`).
- At most 25 edits in one brief.
- A push, the draft pull request and the merge each wait for the owner's word.

## Task 1: shared ground (one run, brief G)

New: `tests/platform_helpers.py`, `tests/test_platform_helpers.py`, `tests/test_windows_stops.py`, `.gitattributes`. Changed: `tests/conftest.py`. The brief is at the end of this plan.

What later tasks use from `tests/platform_helpers.py`:

| Name | For |
| --- | --- |
| `host_mode_only`, `known_windows_limit`, `needs_fifo`, `needs_uid` | skip marks, each with its reason |
| `storable(name)` | a hostile name as Windows can store it |
| `write_lf(path, text)` | a file with plain line ends |
| `read_events(path)` | a transcript, read as UTF-8 |
| `set_home(monkeypatch, path)` | `HOME` and `USERPROFILE` |
| `assert_mode(path, mode)` | permission bits, where they exist |
| `REAL_OWNER_CHECK` | the real owner check, for tests of the refusal |

Checked before the brief was written, on macOS with Python 3.12:

- Full suite: 5,566 passed, 9 skipped (17 more tests than before), dashboard tests 211 passed.
- Each stop was opened on purpose: every time a test in `test_windows_stops.py` failed.
- With the stand-ins forced on for the whole suite, one test fails: `test_runs.py::test_clean_skips_not_owned_by_current_user`. It checks the owner refusal itself with an invented user id. Task 3 marks it `needs_uid`.
- `.gitattributes` changes no stored file, and a checkout with `core.autocrlf=true` gets plain line ends everywhere but in the one CSV file that is stored with others.

## Task 2: the Windows job after task 1

Needs a push and a draft pull request. The report is compared test by test with run 52804673503. These seven cases passed there for the wrong reason, because they expect an error and got the ValueError of the firewall, or because a check was swallowed. If one turns red, that is a find:

- `test_main.py`: `test_transcript_closed_even_on_unexpected_error`, `test_llm_error_during_run_prints_model_error_json`, `test_task_size_warning_fires_on_resume`, `test_resume_records_its_own_context_window_source`
- `test_tools_bash.py::test_bash_git_ignores_worktree_gitconfig` (two cases)
- `test_cleanup_window.py::test_runs_clean_can_be_repeated_when_docker_is_busy`

## Task 3: the batch

One start commit, four at a time, no file in two briefs. The briefs are added here after task 2. What is known today:

| Brief | Files | What |
| --- | --- | --- |
| advice | `dirtywork/__main__.py`, `dirtywork/batch.py`, `tests/test_windows_advice.py` (new) | `_host_rules_read(repo)`, the refusal, the note, the advice in the Docker and `--allow-commit` texts, one constant for WSL2 |
| clean text | `dirtywork/runs.py`, `tests/test_runs.py` | the honest text of the refusal; `needs_uid`, `needs_fifo`, home folder, separators |
| file tools | `tests/test_tools_files.py` | line ends, modes, a fake `rg` that still starts a real process, the known limit |
| workspace | `tests/test_workspace.py` | names, modes, a repository without `autocrlf`, the known limit |
| export, bench | `tests/test_export_validator.py`, `tests/test_soak_tools.py`, `tests/test_docker_sandbox.py` | the Windows message of a refusal that works; known limits |
| processes | `tests/test_procs.py`, `tests/test_cancel.py`, `tests/test_signals_stderr.py` | Python instead of `bash`, no `SIGHUP` where there is none |
| runner | `tests/test_runner.py`, `tests/test_firewall_gate.py`, `tests/test_live_changes.py` | the host path cases, UTF-8, what task 2 shows |
| host code | `tests/test_live_diff.py`, `tests/test_budget.py`, `tests/test_guardrails_bash.py`, `tests/test_sandbox_host.py`, `tests/test_tools_bash.py` | `host_mode_only` |
| escapes | `tests/test_term_output_escapes.py`, `tests/test_runs_term_escapes.py` | `storable` |
| clean tests | `tests/test_clean_and_export_texts.py`, `tests/test_cleanup_window.py` | names; checks that nobody saw fail |
| home and text | `tests/test_contract.py`, `tests/test_briefs.py`, `tests/test_dashboard.py`, `tests/test_export_lock_and_index.py` | `set_home`, `write_lf`, `needs_fifo` |
| paths and modes | `tests/test_rundir.py`, `tests/test_transcript.py`, `tests/test_batch_name.py`, `tests/test_docker_args.py`, `tests/test_docker_cli.py` | `assert_mode`, `needs_uid`, separators |
| limits | `tests/test_firewall_shell.py`, `tests/test_firewall_paths.py`, `tests/test_shell_rules_redos.py`, `tests/test_llm_redirect.py` | long text on stdin, timing, reading a request before the answer |

Each result is reviewed on its own, gets a verdict and is committed on its own branch. Then all are merged into this branch and the full suite runs once more on the host.

## Task 4: the Windows job again, and at most one more round

Same comparison as in task 2. What is still red afterwards stays red and is listed on issue #96.

## Task 5: docs and ledger, by Claude

README, `docs/security.md`, `docs/operating.md`, `dirtywork/contract/machine-contract.md` and `dirtywork/contract/SKILL.md`: WSL2 in the same words, the two stops, the known limits, how to clean up by hand on Windows, the new number of failures. The ledger goes to `docs/superpowers/bench/2026-12-30-issue-96-windows-tier2-ledger.md`.

## Brief G

``````text
Test support for dirtywork directly on Windows (issue #96), four new files and one small edit. dirtywork refuses host runs and `runs clean` directly on Windows, and both refusals stay. A fixture lets the other tests reach the code behind the refusals on Windows; on Linux and macOS it does nothing. The refusals get tests of their own that run on every system. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for these helpers. No file under `dirtywork/` changes.

Touch ONLY these files: `tests/conftest.py`, `.gitattributes`, `tests/platform_helpers.py`, `tests/test_platform_helpers.py`, `tests/test_windows_stops.py`.
Use paths relative to the working directory, with no leading slash: `tests/conftest.py`, not `/work/tests/conftest.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below. 4 files are new (`.gitattributes`, `tests/platform_helpers.py`, `tests/test_platform_helpers.py`, `tests/test_windows_stops.py`): write each with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/conftest.py
KIND: edit_file
old is lines 37-40 at the base; the nearest definition above the change is `docker_available` (line 36). OLD has 4 lines, NEW has 17 lines.

OLD:
`````text
    return _docker_available()


def _is_docker_test(item) -> bool:
`````

NEW:
`````text
    return _docker_available()


@pytest.fixture(autouse=True)
def past_the_windows_stops():
    """Directly on Windows, let every test reach the code behind the two refusals that stay
    there (issue #96, tests/platform_helpers.py). Nothing happens on other systems."""
    if os.name != "nt":
        yield
        return
    from .platform_helpers import pass_the_windows_stops
    with pytest.MonkeyPatch.context() as monkeypatch:
        pass_the_windows_stops(monkeypatch)
        yield


def _is_docker_test(item) -> bool:
`````

## PAIR 2
FILE: .gitattributes
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
# Plain line ends in every checkout, also on Windows: some tests compare files byte by byte.
* text=auto eol=lf
# The one file that is stored with Windows line ends.
docs/superpowers/bench/2026-08-17-sp3-frontier-vs-local.csv -text
`````

## PAIR 3
FILE: tests/platform_helpers.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""What tests need so that they run directly on Windows too (issue #96). Imported, never collected.

dirtywork refuses host runs and `runs clean` directly on Windows, and both refusals stay.
pass_the_windows_stops() lets the tests reach the code behind them. The refusals
themselves are tested in tests/test_windows_stops.py, on every system.
"""
from __future__ import annotations

import json
import ntpath
import os
import re
import shutil
import stat
from pathlib import Path

import pytest

from dirtywork import __main__ as cli
from dirtywork import runner, runs, tools
from dirtywork.firewall import PolicyContext
from dirtywork.firewall_gate import policy_context_for

WINDOWS = os.name == "nt"

# The real check, for the tests of the refusal.
REAL_OWNER_CHECK = runs._run_json_owned_by_current_user

host_mode_only = pytest.mark.skipif(
    WINDOWS, reason="only a host run reaches this, and host runs are refused directly on Windows")
known_windows_limit = pytest.mark.skipif(
    WINDOWS, reason="a known limit directly on Windows, listed on issue #96")
needs_fifo = pytest.mark.skipif(
    not hasattr(os, "mkfifo"), reason="this system has no FIFO files")
needs_uid = pytest.mark.skipif(
    not hasattr(os, "getuid"), reason="this system has no user ids")


def host_root(path: str) -> str:
    """An absolute path as the firewall's rules read one: no drive letter, forward slashes."""
    return ntpath.splitdrive(path)[1].replace("\\", "/")


def stand_in_policy_context(sandbox_mode, worktree):
    """policy_context_for, with a worktree root that the host rules can read. It stays a
    host context: with a Docker one, the host tests would check the Docker case twice."""
    if sandbox_mode != "none" or worktree is None:
        return policy_context_for(sandbox_mode, worktree)
    return PolicyContext("host", (host_root(os.path.realpath(worktree)),))


def has_run_json(run_dir) -> bool:
    """The stand-in for the owner check: a run without run.json is still refused."""
    return (Path(run_dir) / "run.json").is_file()


def git_bash(git: str | None) -> str | None:
    """The bash that Git for Windows brings along, found from its git; None if there is none.
    The plain name `bash` starts the WSL launcher on Windows."""
    for folder in Path(git).parents if git else ():
        bash = folder / "bin" / "bash.exe"
        if bash.is_file():
            return str(bash)
    return None


def pass_the_windows_stops(monkeypatch) -> None:
    """Put the stand-ins in place, wherever the program knows the real functions by name."""
    monkeypatch.setattr(runner, "policy_context_for", stand_in_policy_context)
    monkeypatch.setattr(cli, "policy_context_for", stand_in_policy_context)
    monkeypatch.setattr(runs, "_run_json_owned_by_current_user", has_run_json)
    bash = git_bash(shutil.which("git"))
    if bash is None:
        return
    real_run_capped = tools.run_capped

    def run_capped(argv, **kwargs):
        return real_run_capped([bash if argv[0] == "bash" else argv[0], *argv[1:]], **kwargs)

    monkeypatch.setattr(tools, "run_capped", run_capped)


def storable(name: str, windows: bool = WINDOWS) -> str:
    """`name` as a file or folder can have it. Windows refuses some characters; there each
    becomes U+009B, which it accepts and which has to be escaped in a terminal as well."""
    return re.sub(r'[\x00-\x1f<>:"/\\|?*]', "\x9b", name) if windows else name


def write_lf(path, text: str) -> None:
    """Write `text` as it is. Path.write_text turns every line end into CRLF on Windows."""
    Path(path).write_bytes(text.encode("utf-8"))


def read_events(path) -> list:
    """The events of a transcript, which is UTF-8 on every system."""
    return [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines()]


def set_home(monkeypatch, path) -> None:
    """Move the home folder. Windows reads USERPROFILE, the others read HOME."""
    monkeypatch.setenv("HOME", str(path))
    monkeypatch.setenv("USERPROFILE", str(path))


def assert_mode(path, mode: int) -> None:
    """Check the permission bits, where the system has them."""
    if not WINDOWS:
        assert stat.S_IMODE(os.stat(path).st_mode) == mode
`````

## PAIR 4
FILE: tests/test_platform_helpers.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""tests/platform_helpers.py, checked on every system."""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from dirtywork import __main__ as cli
from dirtywork import runner, runs, tools
from dirtywork.firewall_gate import policy_context_for
from dirtywork.termtext import safe_line

from . import platform_helpers as ph


@pytest.mark.parametrize("path, root", [
    (r"C:\Users\me\wt", "/Users/me/wt"),
    (r"D:\a", "/a"),
    ("/home/me/wt", "/home/me/wt"),
])
def test_host_root(path, root):
    assert ph.host_root(path) == root


def test_the_stand_in_stays_a_host_context(tmp_path):
    context = ph.stand_in_policy_context("none", tmp_path)
    assert context.mode == "host"
    assert context.worktree_roots == (ph.host_root(os.path.realpath(tmp_path)),)


def test_the_stand_in_leaves_everything_else_to_the_real_function(tmp_path):
    assert ph.stand_in_policy_context("docker", tmp_path) == policy_context_for("docker", tmp_path)
    with pytest.raises(ValueError, match="must not be None"):
        ph.stand_in_policy_context("none", None)
    with pytest.raises(ValueError, match="unknown sandbox mode"):
        ph.stand_in_policy_context("other", tmp_path)


def test_git_bash_is_found_beside_git(tmp_path):
    bash = tmp_path / "Git" / "bin" / "bash.exe"
    bash.parent.mkdir(parents=True)
    bash.touch()
    assert ph.git_bash(str(tmp_path / "Git" / "cmd" / "git.exe")) == str(bash)
    assert ph.git_bash(str(tmp_path / "Git" / "mingw64" / "bin" / "git.exe")) == str(bash)


def test_no_git_bash(tmp_path):
    assert ph.git_bash(None) is None
    assert ph.git_bash(str(tmp_path / "git")) is None


def test_passing_the_stops_replaces_every_name(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(tools, "run_capped", lambda argv, **kwargs: calls.append((argv, kwargs)))
    monkeypatch.setattr(ph, "git_bash", lambda git: "git-bash")
    ph.pass_the_windows_stops(monkeypatch)
    assert runner.policy_context_for is cli.policy_context_for is ph.stand_in_policy_context
    assert runs._run_json_owned_by_current_user(tmp_path) is False
    (tmp_path / "run.json").touch()
    assert runs._run_json_owned_by_current_user(tmp_path) is True
    tools.run_capped(["bash", "-c", "true"], timeout=1)
    tools.run_capped(["rg", "x"], timeout=2)
    assert calls == [(["git-bash", "-c", "true"], {"timeout": 1}), (["rg", "x"], {"timeout": 2})]


def test_without_git_bash_the_shell_stays_as_it_is(monkeypatch):
    before = tools.run_capped
    monkeypatch.setattr(ph, "git_bash", lambda git: None)
    ph.pass_the_windows_stops(monkeypatch)
    assert tools.run_capped is before


def test_storable():
    hostile = 'a\n\x1b[31m?"b'
    assert ph.storable(hostile, windows=False) == hostile
    assert ph.storable(hostile, windows=True) == "a\x9b\x9b[31m\x9b\x9bb"
    assert "\x9b" not in safe_line(ph.storable(hostile, windows=True))


def test_write_lf(tmp_path):
    ph.write_lf(tmp_path / "a", "one\ntwo …\n")
    assert (tmp_path / "a").read_bytes() == "one\ntwo …\n".encode("utf-8")


def test_read_events(tmp_path):
    (tmp_path / "t.jsonl").write_bytes('{"a": "…"}\n{"b": 2}\n'.encode("utf-8"))
    assert ph.read_events(tmp_path / "t.jsonl") == [{"a": "…"}, {"b": 2}]


def test_set_home(tmp_path, monkeypatch):
    ph.set_home(monkeypatch, tmp_path)
    assert Path.home() == tmp_path


def test_assert_mode(tmp_path):
    (tmp_path / "a").touch()
    os.chmod(tmp_path / "a", 0o600)
    ph.assert_mode(tmp_path / "a", 0o600)
    if not ph.WINDOWS:
        with pytest.raises(AssertionError):
            ph.assert_mode(tmp_path / "a", 0o644)
`````

## PAIR 5
FILE: tests/test_windows_stops.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""Two refusals protect a user directly on Windows (issue #96): the firewall takes no Windows
path as the worktree root, because its rules do not read Windows paths, and `runs clean`
removes nothing when it cannot tell who owns a run. These tests run on every system."""
from __future__ import annotations

import json
import os
from pathlib import PureWindowsPath

import pytest

from dirtywork import __main__ as cli
from dirtywork import rundir, runs
from dirtywork.firewall_gate import policy_context_for

from .platform_helpers import REAL_OWNER_CHECK
from .shared_helpers import git


def test_the_firewall_refuses_a_drive_letter():
    with pytest.raises(ValueError, match="worktree root must be absolute"):
        policy_context_for("none", PureWindowsPath("C:/a/b"))


def test_the_firewall_refuses_a_network_share(monkeypatch):
    """Written with forward slashes a share starts with "/", so only the resolved form gives it
    away. On Windows that form keeps its backslashes, which `str` stands for here."""
    monkeypatch.setattr(os.path, "realpath", str)
    with pytest.raises(ValueError, match="worktree root must be absolute"):
        policy_context_for("none", PureWindowsPath(r"\\srv\share\a"))


def test_runs_clean_removes_nothing_when_nobody_can_tell_who_owns_the_run(
        tmp_path, monkeypatch, capsys):
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init")
    git(repo, "commit", "--allow-empty", "-m", "start")
    worktree = repo / ".worktrees" / "dw-slug1"
    git(repo, "worktree", "add", "-b", "dirtywork/slug1", str(worktree))
    run_dir = tmp_path / "runs" / "slug1"
    run_dir.mkdir(parents=True)
    (run_dir / "run.json").write_text(json.dumps({
        "status": "completed", "repo": str(repo), "worktree": str(worktree),
        "branch": "dirtywork/slug1", "container": "dw-slug1", "volume": "dw-slug1-work"}))
    asked = []
    monkeypatch.setattr(runs.docker_cli, "run", lambda argv, **kwargs: asked.append(argv))
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(runs, "_run_json_owned_by_current_user", REAL_OWNER_CHECK)
    monkeypatch.delattr(os, "getuid", raising=False)

    assert cli.main(["runs", "clean", "slug1", "--force"]) == 1

    assert capsys.readouterr().out.startswith("skip: 'slug1': ")
    assert asked == []
    assert (run_dir / "run.json").is_file() and worktree.is_dir()
    assert git(repo, "branch", "--list", "dirtywork/slug1")
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['.gitattributes', 'tests/platform_helpers.py', 'tests/test_platform_helpers.py', 'tests/test_windows_stops.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_platform_helpers.py tests/test_windows_stops.py tests/test_docker_guard.py` (expect `52 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
