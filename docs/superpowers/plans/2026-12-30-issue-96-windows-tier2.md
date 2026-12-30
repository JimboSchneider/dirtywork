# Windows, tier 2: plan (issue #96)

> **Replaced on 2026-12-30 at 13:54 CST:** direct Windows support is dropped, see
> [the new design](../specs/2026-12-30-windows-dropped-design.md). What this file describes was built and then
> taken back; it stays as the record.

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

Result (run 52815048732 on `599c049`): 5,095 passed, before 4,598; 225 red, before 705; 243 skipped, as before. No test turned red, so there was no find among the seven.

## Task 3: the batch

One start commit, 14 briefs, four at a time, no file in two briefs. The briefs are at the end of this plan.

| Brief | Files | Edits | What |
| --- | --- | --- | --- |
| advice | `dirtywork/__main__.py`, `dirtywork/batch.py`, `tests/test_windows_advice.py` (new) | 9 | `_host_rules_read(repo)`, the refusal, the note, the advice in the Docker and `--allow-commit` texts, one constant for WSL2 |
| cleantext | `dirtywork/runs.py`, `tests/test_runs.py` | 8 | the honest text of the refusal; `needs_uid`, `needs_fifo`, home folder, separators |
| runner | `tests/test_runner.py` | 16 | UTF-8, plain line ends, link targets and refusal texts in the Windows form, `host_mode_only` |
| runner2 | `tests/test_firewall_gate.py`, `tests/test_launch_outcome.py`, `tests/test_live_changes.py`, `tests/test_live_changes_runner.py`, `tests/test_main.py` | 12 | the same for the files around the run loop; two tests change their file through bash |
| files | `tests/test_tools_files.py` | 22 | line ends, modes, a fake `rg` that still starts a real process, the known limit |
| workspace | `tests/test_workspace.py` | 22 | names from a stand-in walk, modes, a repository without `autocrlf` |
| host | `tests/test_budget.py`, `tests/test_guardrails_bash.py`, `tests/test_live_diff.py`, `tests/test_sandbox_host.py`, `tests/test_tools_bash.py` | 22 | `host_mode_only`, the known limit, paths as Git Bash prints them |
| limits | `tests/test_firewall_paths.py`, `tests/test_firewall_shell.py`, `tests/test_llm_redirect.py`, `tests/test_shell_rules_redos.py` | 8 | long text on stdin, time measured without an alarm signal, reading a request before the answer |
| escapes | `tests/test_runs_term_escapes.py`, `tests/test_term_output_escapes.py` | 25 | `storable` |
| clean | `tests/test_clean_and_export_texts.py`, `tests/test_cleanup_window.py` | 4 | names; a check that nobody saw fail now counts |
| procs | `tests/test_procs.py`, `tests/test_signals_stderr.py` | 6 | no `SIGHUP` where there is none; the timeout test also fails when only the child is stopped |
| home | `tests/test_briefs.py`, `tests/test_contract.py`, `tests/test_dashboard.py`, `tests/test_export_lock_and_index.py` | 13 | `set_home`, `write_lf`, `needs_fifo` |
| paths | `tests/test_batch_name.py`, `tests/test_docker_args.py`, `tests/test_docker_cli.py`, `tests/test_rundir.py`, `tests/test_transcript.py` | 17 | `assert_mode`, `needs_uid`, separators |
| export | `tests/test_docker_sandbox.py`, `tests/test_export_validator.py`, `tests/test_soak_tools.py` | 13 | the Windows message of a refusal that works; known limits |

Checked before the briefs were written:

- Every brief was built in a copy of its own and reviewed by a second reader, who broke the code on purpose to see the tests fail.
- All 14 together, macOS with Python 3.12: 5,585 passed, 9 skipped; dashboard tests 211 passed. In the worker image: 5,566 passed, 28 skipped.
- Every brief replayed by a second program gives the tested version byte for byte.
- What only Windows can show is known from its tracebacks and from imitations, not from a run. Task 4 decides.

Found on the way. None of it is changed here:

- When git turns line ends into CRLF on checkout, a snapshot commits CRLF for files that nobody touched. `core.autocrlf=true` does that in host runs, a `text eol=crlf` rule in `.gitattributes` in Docker runs too. Reproduced on macOS, issue #274.
- Directly on Windows the size check of a host run follows links. A link that Windows cannot follow ends the run as `budget_exceeded` before its first turn. Known from reading and from twelve tracebacks. Host runs are refused there, so no user meets it.
- When `run.json` disappears just before `runs clean` looks at its owner, the text says that somebody else owns it. Nothing is removed. Reproduced on macOS.

The command, from the folder that holds the brief files:

```
pipx run --spec 'dirtywork==0.16.0' dirtywork batch <the 14 files> --name issue-96-windows-tests \
  --repo <checkout> --branch-from issue-96-windows-tier2 --jobs 4 --sandbox docker \
  --image dirtywork-worker-pytest-xdist:0.15 --cpus 3 --memory 6g \
  --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 --reasoning-effort none --max-tokens 16384 \
  --verify "python3 -m pytest -q -p no:cacheprovider -n 3 && node --test tests/dashboard_*.test.cjs" \
  --verify-rounds 2 --max-turns 100 --timeout 1800
```

Each result is reviewed on its own, gets a verdict and is committed on its own branch. Then all are merged into this branch and the full suite runs once more on the host.

## Task 4: the Windows job again, and at most one more round

Same comparison as in task 2. What is still red afterwards stays red and is listed on issue #96.

Result (run 52824048122 on `cc705a0`): 5,277 passed, 1 failed, 316 skipped; before 5,095, 225 and 243. No test turned red.

The one failure is `test_briefs.py::test_a_briefs_file_in_the_home_folder_finds_its_task_files`. It reads a task file named in a JSON list. Only `batch` does that, and `batch` is refused there. Its neighbour has a skip for that reason; this test did not need one before, because the wrong home folder stopped it earlier. Brief briefs gives it the same mark, in one run.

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

## Brief advice

``````text
What dirtywork says directly on Windows (issue #96). Its safety rules read no Windows path, so a run without Docker is refused there; that refusal stays. Now it is refused at the start with a message that names WSL2, a Docker run gets one line that says the same, and the three Docker hints, the `--allow-commit` message and `dirtywork batch` stop recommending a host run there. On Linux and macOS every text stays the same, character for character. Keep the code DRY and SOLID: `USE_WSL2`, `_host_rules_read` and `_or_host_run` are the one place for the advice.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/batch.py`, `tests/test_windows_advice.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_windows_advice.py`): write it with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 73-74 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
DOCKER_WORKDIR = "/work"
# Spec §2.1: a brief past this fraction of the window earns one stderr line.
`````

NEW:
`````text
DOCKER_WORKDIR = "/work"
USE_WSL2 = "Use dirtywork inside WSL2."
# Spec §2.1: a brief past this fraction of the window earns one stderr line.
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 262-265 at the base; the nearest definition above the change is `_refusal_with_hint` (line 260). OLD has 4 lines, NEW has 31 lines.

OLD:
`````text
    return PreflightFailure(f"{safe_line(message.strip())}\n{hint}")


def _preflight_llm(args):
`````

NEW:
`````text
    return PreflightFailure(f"{safe_line(message.strip())}\n{hint}")


def _host_rules_read(repo: Path) -> bool:
    """Whether a host run can work here: its safety rules read no Windows path (issue #96). This
    asks the firewall, not the operating system, so the advice cannot disagree with the refusal."""
    try:
        policy_context_for("none", repo)
    except ValueError:
        return False
    return True


def _or_host_run(hint: str, repo: Path, way: str = "pass --sandbox none") -> str:
    """`hint` and the way around Docker: a host run, or WSL2 where host runs are refused."""
    if _host_rules_read(repo):
        return f"{hint}, or {way} to run unsandboxed on the host."
    return f"{hint}. {USE_WSL2}"


def _check_system(args, repo: Path) -> None:
    """Directly on Windows: refuse a host run, and say one line before a Docker run."""
    if _host_rules_read(repo):
        return
    if args.sandbox != "docker":
        raise PreflightFailure("dirtywork does not run without Docker directly on Windows: its safety "
                               f"rules do not read Windows paths. {USE_WSL2}")
    tell(f"note: dirtywork does not support running directly on Windows. {USE_WSL2}")


def _preflight_llm(args):
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 315-316 at the base; the nearest definition above the change is `_resolve_allow_commit` (line 315). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def _resolve_allow_commit(args) -> None:
    """Normalize `--allow-commit` to a real bool on args and refuse the
`````

NEW:
`````text
def _resolve_allow_commit(args, repo: Path) -> None:
    """Normalize `--allow-commit` to a real bool on args and refuse the
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 322-326 at the base; the nearest definition above the change is `_resolve_allow_commit` (line 315). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
    if args.allow_commit and args.sandbox == "docker":
        raise PreflightFailure(
            "--allow-commit requires --sandbox none (host mode): docker export "
            "carries files, not commits")
    args.allow_commit = bool(args.allow_commit)
`````

NEW:
`````text
    if args.allow_commit and args.sandbox == "docker":
        why = "docker export carries files, not commits"
        if not _host_rules_read(repo):
            raise PreflightFailure(f"--allow-commit needs a run without Docker: {why}. {USE_WSL2}")
        raise PreflightFailure(f"--allow-commit requires --sandbox none (host mode): {why}")
    args.allow_commit = bool(args.allow_commit)
`````

## PAIR 5
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 493-503 at the base; the nearest definition above the change is `_docker_preflight_or_fail` (line 488). OLD has 11 lines, NEW has 9 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
        if getattr(e, "preflight_step", "daemon") == "daemon":
            raise _refusal_with_hint(
                str(e), "Docker is the default sandbox since 0.4. Start Docker Desktop / dockerd, "
                        "or pass --sandbox none to run unsandboxed on the host.")
        raise _refusal_with_hint(
            str(e), "Build or pull the worker image (see docker/README.md) or pass --image <ref> to "
                    "use a different one, or --sandbox none to run unsandboxed on the host.")
    except WorkspaceError as e:
        raise _refusal_with_hint(
            str(e), "Check that the repository's git object store is valid, or pass "
                    "--sandbox none to run unsandboxed on the host.")
`````

NEW:
`````text
        if getattr(e, "preflight_step", "daemon") == "daemon":
            raise _refusal_with_hint(str(e), _or_host_run(
                "Docker is the default sandbox since 0.4. Start Docker Desktop / dockerd", repo))
        raise _refusal_with_hint(str(e), _or_host_run(
            "Build or pull the worker image (see docker/README.md) or pass --image <ref> to "
            "use a different one", repo, "--sandbox none"))
    except WorkspaceError as e:
        raise _refusal_with_hint(str(e), _or_host_run(
            "Check that the repository's git object store is valid", repo))
`````

## PAIR 6
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1564-1567 at the base; the nearest definition above the change is `_preflight` (line 1564). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
def _preflight(args, repo: Path) -> tuple:
    """The checks that create nothing, in order: repo, allow-commit, model server, model,
    context window. Returns (client, context_window, window_source)."""
    try:
`````

NEW:
`````text
def _preflight(args, repo: Path) -> tuple:
    """The checks that create nothing, in order: system, repo, allow-commit, model server, model,
    context window. Returns (client, context_window, window_source)."""
    _check_system(args, repo)
    try:
`````

## PAIR 7
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1570-1572 at the base; the nearest definition above the change is `_preflight` (line 1564). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        raise _refusal(str(e))      # on a resume the path comes from run.json
    _resolve_allow_commit(args)
    client = _preflight_llm(args)
`````

NEW:
`````text
        raise _refusal(str(e))      # on a resume the path comes from run.json
    _resolve_allow_commit(args, repo)
    client = _preflight_llm(args)
`````

## PAIR 8
FILE: dirtywork/batch.py
KIND: edit_file
old is lines 24-26 at the base; the nearest definition above the change is `dispatch` (line 21). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    if os.name == "nt":
        cli._err("dirtywork batch does not run on Windows")
        return 2
`````

NEW:
`````text
    if os.name == "nt":
        cli._err(f"dirtywork batch does not run on Windows. {cli.USE_WSL2}")
        return 2
`````

## PAIR 9
FILE: tests/test_windows_advice.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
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
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_windows_advice.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_windows_advice.py` (expect `12 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief cleantext

``````text
`dirtywork runs clean` says why it removes nothing on a system without user ids, and `tests/test_runs.py` runs directly on Windows (issue #96). The refusal itself and the check behind it stay exactly as they are; only the text changes, and only where nothing could be compared. On Linux and macOS the text stays the same. Keep the code DRY and SOLID.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1613-1615 at the base; the nearest definition above the change is `_clean_one` (line 1604). OLD has 3 lines, NEW has 7 lines.

OLD:
`````text
    if not _run_json_owned_by_current_user(run_dir):
        log.append(("skip", f"'{slug}': run.json is not owned by the current user"))
        return log
`````

NEW:
`````text
    if not _run_json_owned_by_current_user(run_dir):
        # Without user ids, as directly on Windows, nothing was compared: say that instead.
        why = ("run.json is not owned by the current user" if hasattr(os, "getuid") else
               "cannot confirm on this system who owns run.json, so nothing was removed; "
               "--force does not change that")
        log.append(("skip", f"'{slug}': {why}"))
        return log
`````

## PAIR 2
FILE: tests/test_runs.py
KIND: edit_file
old is lines 19-22 at the base. OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
from .fake_docker import FakeCaptured, no_docker


def _git(repo, *args):
`````

NEW:
`````text
from .fake_docker import FakeCaptured, no_docker
from .platform_helpers import REAL_OWNER_CHECK, needs_fifo, needs_uid, set_home


def _git(repo, *args):
`````

## PAIR 3
FILE: tests/test_runs.py
KIND: edit_file
old is lines 119-121 at the base; the nearest definition above the change is `test_cmd_list_repo_shows_only_the_runs_of_that_repository` (line 116). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"))`.

OLD:
`````text
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    here, link, gone = (tmp_path / name for name in ("here", "link", "gone"))
`````

NEW:
`````text
    monkeypatch.chdir(tmp_path)
    set_home(monkeypatch, tmp_path)
    here, link, gone = (tmp_path / name for name in ("here", "link", "gone"))
`````

## PAIR 4
FILE: tests/test_runs.py
KIND: edit_file
old is lines 142-144 at the base; the nearest definition above the change is `test_cmd_list_says_when_a_path_has_no_runs` (line 139). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"")`.

OLD:
`````text
    no_docker(monkeypatch)
    said = f"no runs found for {tmp_path}/a\\x1b[2Jb\n"
    assert _list(capsys, tmp_path / "a\x1b[2Jb") == (said, "")
`````

NEW:
`````text
    no_docker(monkeypatch)
    said = f"no runs found for {tmp_path}{os.sep}a\\x1b[2Jb\n"
    assert _list(capsys, tmp_path / "a\x1b[2Jb") == (said, "")
`````

## PAIR 5
FILE: tests/test_runs.py
KIND: edit_file
old is lines 457-460 at the base; the nearest definition above the change is `test_clean_skips_unlabeled_container` (line 446). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert rc == 1


def test_clean_skips_not_owned_by_current_user(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    assert rc == 1


@needs_uid
def test_clean_skips_not_owned_by_current_user(tmp_path, repo, monkeypatch, capsys):
`````

## PAIR 6
FILE: tests/test_runs.py
KIND: edit_file
old is lines 469-471 at the base; the nearest definition above the change is `test_clean_skips_not_owned_by_current_user` (line 460). OLD has 3 lines, NEW has 15 lines.

OLD:
`````text
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    assert "not owned by the current user" in capsys.readouterr().out
    assert rc == 1
`````

NEW:
`````text
    rc = runs.cmd_clean(_clean_args("slug1", keep_transcript=True))
    assert capsys.readouterr().out == "skip: 'slug1': run.json is not owned by the current user\n"
    assert rc == 1


def test_clean_says_when_nobody_can_tell_who_owns_the_run(tmp_path, monkeypatch, capsys):
    """Directly on Windows there are no user ids (issue #96)."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    _write_run(tmp_path / "runs", "slug1", {"status": "completed"})
    monkeypatch.setattr(runs, "_run_json_owned_by_current_user", REAL_OWNER_CHECK)
    monkeypatch.delattr(os, "getuid", raising=False)
    assert runs.cmd_clean(_clean_args("slug1", force=True)) == 1
    assert capsys.readouterr().out == (
        "skip: 'slug1': cannot confirm on this system who owns run.json, so nothing was removed; "
        "--force does not change that\n")
`````

## PAIR 7
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1534-1537 at the base; the nearest definition above the change is `test_cmd_snapshot_refuses_a_malformed_run_json_cleanly` (line 1523). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "repo" in err


def test_cmd_snapshot_reports_skipped_non_regular_entries(
`````

NEW:
`````text
    assert "repo" in err


@needs_fifo
def test_cmd_snapshot_reports_skipped_non_regular_entries(
`````

## PAIR 8
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1551-1554 at the base; the nearest definition above the change is `test_cmd_snapshot_reports_skipped_non_regular_entries` (line 1537). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "(1 non-regular entry skipped)" in out


def test_cmd_snapshot_pluralizes_skipped_entries_correctly(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    assert "(1 non-regular entry skipped)" in out


@needs_fifo
def test_cmd_snapshot_pluralizes_skipped_entries_correctly(tmp_path, repo, monkeypatch, capsys):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_runs.py` (expect `145 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief runner

``````text
`tests/test_runner.py`, made to run directly on Windows (issue #96): transcripts are read as UTF-8, files are written with plain line ends, and link targets and refusal texts take the form Windows gives them. Cases that Windows cannot have are skipped there with a named reason. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_runner.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_runner.py`, not `/work/tests/test_runner.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_runner.py
KIND: edit_file
old is lines 55-56 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from .markers import TOOL_CALL_OPEN, TOOL_CALL_CLOSE, TOOL_CALLS
from .firewall_cases import PATH_KINDS, READ_PATH_KINDS, WRITE_PATH_KINDS, file_args, handoff_args
`````

NEW:
`````text
from .markers import TOOL_CALL_OPEN, TOOL_CALL_CLOSE, TOOL_CALLS
from .platform_helpers import WINDOWS, host_mode_only, known_windows_limit, read_events, write_lf
from .firewall_cases import PATH_KINDS, READ_PATH_KINDS, WRITE_PATH_KINDS, file_args, handoff_args
`````

## PAIR 2
FILE: tests/test_runner.py
KIND: edit_file
old is lines 156-157 at the base; the nearest definition above the change is `_events` (line 156). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def _events(tmp_path: Path):
    return [json.loads(l) for l in (tmp_path / "t.jsonl").read_text().splitlines()]
`````

NEW:
`````text
def _events(tmp_path: Path):
    return read_events(tmp_path / "t.jsonl")
`````

## PAIR 3
FILE: tests/test_runner.py
KIND: edit_file
old is lines 607-610 at the base; the nearest definition above the change is `test_length_truncated_but_parseable_call_still_dispatches` (line 590). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "cut off at the token limit" not in results[0]


def test_an_append_only_turn_counts_as_progress_and_does_not_stall(parts):
`````

NEW:
`````text
    assert "cut off at the token limit" not in results[0]


@known_windows_limit
def test_an_append_only_turn_counts_as_progress_and_does_not_stall(parts):
`````

## PAIR 4
FILE: tests/test_runner.py
KIND: edit_file
old is lines 2057-2061 at the base; the nearest definition above the change is `test_recovered_finish_that_completes_writes_no_nudge` (line 2056). OLD has 5 lines, NEW has 6 lines. The last line of NEW ends with exactly these 6 characters: `"})]),`.

OLD:
`````text
    # A write_file turn (so guard accepts), then a polluted finish completes.
    wt, registry, sandbox, transcript, tmp = git_parts
    provider = FakeProvider([
        _resp(tool_calls=[_call("w1", "write_file", {"path": "f.txt", "content": "new\n"})]),
        _resp(tool_calls=[_call("f1", "prose" + TOOL_CALLS + "finish", {"summary": "done"})]),
`````

NEW:
`````text
    # A write_file turn (so guard accepts), then a polluted finish completes.
    # A new file: a host run on Windows cannot replace one that it holds open (issue #96).
    wt, registry, sandbox, transcript, tmp = git_parts
    provider = FakeProvider([
        _resp(tool_calls=[_call("w1", "write_file", {"path": "new.txt", "content": "new\n"})]),
        _resp(tool_calls=[_call("f1", "prose" + TOOL_CALLS + "finish", {"summary": "done"})]),
`````

## PAIR 5
FILE: tests/test_runner.py
KIND: edit_file
old is lines 2136-2140 at the base; the nearest definition above the change is `test_recovered_finish_on_a_verify_feedback_turn_gets_the_nudge` (line 2134). OLD has 5 lines, NEW has 5 lines. The last line of NEW ends with exactly these 3 characters: `"),`.

OLD:
`````text
    wt, registry, sandbox, transcript, tmp = git_parts
    provider = FakeProvider([
        _resp(tool_calls=[_call("w1", "write_file", {"path": "f.txt", "content": "new\n"})]),
        _resp(tool_calls=[_call("f1", "prose" + TOOL_CALLS + "finish", {"summary": "done"})]),
        _resp(content="ok now"),
`````

NEW:
`````text
    wt, registry, sandbox, transcript, tmp = git_parts
    provider = FakeProvider([
        _resp(tool_calls=[_call("w1", "write_file", {"path": "new.txt", "content": "new\n"})]),
        _resp(tool_calls=[_call("f1", "prose" + TOOL_CALLS + "finish", {"summary": "done"})]),
        _resp(content="ok now"),
`````

## PAIR 6
FILE: tests/test_runner.py
KIND: edit_file
old is lines 4468-4469 at the base; the nearest definition above the change is `test_no_change_nudge_since_start` (line 4445). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    events = [json.loads(l) for l in (tmp / "t.jsonl").read_text().splitlines()]
    # Find the no_change nudge on turn 3
`````

NEW:
`````text
    events = _events(tmp)
    # Find the no_change nudge on turn 3
`````

## PAIR 7
FILE: tests/test_runner.py
KIND: edit_file
old is lines 4516-4518 at the base; the nearest definition above the change is `test_no_change_nudge_recent_after_a_change` (line 4488). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    assert result2.status == "completed"
    events2 = [json.loads(l) for l in (tmp / "t2.jsonl").read_text().splitlines()]
    no_change_nudges2 = [e for e in events2 if e["event"] == "nudge" and e["kind"] == "no_change"]
`````

NEW:
`````text
    assert result2.status == "completed"
    events2 = read_events(tmp / "t2.jsonl")
    no_change_nudges2 = [e for e in events2 if e["event"] == "nudge" and e["kind"] == "no_change"]
`````

## PAIR 8
FILE: tests/test_runner.py
KIND: edit_file
old is lines 4552-4554 at the base; the nearest definition above the change is `test_no_change_check_skips` (line 4533). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    assert result_a.status == "max_turns"
    events_a = [json.loads(l) for l in (tmp_a / "t.jsonl").read_text().splitlines()]
    # No nudge at turn 3 (measurement failed)
`````

NEW:
`````text
    assert result_a.status == "max_turns"
    events_a = _events(tmp_a)
    # No nudge at turn 3 (measurement failed)
`````

## PAIR 9
FILE: tests/test_runner.py
KIND: edit_file
old is lines 4787-4794 at the base; the nearest definition above the change is `test_polluted_bash_name_is_recovered_and_dispatched` (line 4777). OLD has 8 lines, NEW has 8 lines.

OLD:
`````text
    transcript.close()

    assert result.status == "completed"

    events = [json.loads(l) for l in (tmp / "t.jsonl").read_text().splitlines()]
    tool_results = [e for e in events if e["event"] == "tool_result"]
    # find the bash result (not finish)
    bash_tr = next(tr for tr in tool_results if tr["tool"] == "bash")
`````

NEW:
`````text
    transcript.close()

    assert result.status == "completed"

    events = _events(tmp)
    tool_results = [e for e in events if e["event"] == "tool_result"]
    # find the bash result (not finish)
    bash_tr = next(tr for tr in tool_results if tr["tool"] == "bash")
`````

## PAIR 10
FILE: tests/test_runner.py
KIND: edit_file
old is lines 4859-4860 at the base; the nearest definition above the change is `test_recorded_names_are_capped_head_and_tail` (line 4845). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    events = [json.loads(l) for l in (tmp / "t.jsonl").read_text().splitlines()]
    assistants = [e for e in events if e["event"] == "assistant"]
`````

NEW:
`````text
    events = _events(tmp)
    assistants = [e for e in events if e["event"] == "assistant"]
`````

## PAIR 11
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5278-5279 at the base; the nearest definition above the change is `test_gate_symlink_escape_refused_by_tool_after_allow` (line 5261). OLD has 2 lines, NEW has 6 lines.

OLD:
`````text
@pytest.mark.parametrize("path", ["glink/pre-commit", "glink/../config"])
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
`````

NEW:
`````text
@pytest.mark.parametrize("path", [
    "glink/pre-commit",
    # Windows drops `glink/..` before it follows the link: there this names <worktree>/config.
    pytest.param("glink/../config", marks=host_mode_only),
])
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
`````

## PAIR 12
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5285-5287 at the base; the nearest definition above the change is `test_gate_symlink_into_git_write_refused_by_tool_after_allow` (line 5280). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    _make_git_dir(wt)
    os.symlink(".git/hooks", wt / "glink")
    config = (wt / ".git" / "config").read_bytes()
`````

NEW:
`````text
    _make_git_dir(wt)
    os.symlink(os.path.join(".git", "hooks"), wt / "glink")   # Windows cannot follow a target with "/"
    config = (wt / ".git" / "config").read_bytes()
`````

## PAIR 13
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5304-5307 at the base; the nearest definition above the change is `test_gate_final_symlink_refused_by_tool_after_allow` (line 5301). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    # containment (see the symlink escape test) and never reaches O_NOFOLLOW.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "real.txt").write_text(_REAL_TEXT)
    os.symlink("real.txt", wt / "link.txt")
`````

NEW:
`````text
    # containment (see the symlink escape test) and never reaches O_NOFOLLOW.
    wt, registry, sandbox, transcript, tmp = parts
    write_lf(wt / "real.txt", _REAL_TEXT)
    os.symlink("real.txt", wt / "link.txt")
`````

## PAIR 14
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5330-5332 at the base; the nearest definition above the change is `test_gate_final_directory_symlink_refused_by_tool_after_allow` (line 5320). OLD has 3 lines, NEW has 6 lines.

OLD:
`````text
    text = _assert_tool_refused(box, events, kind)
    if kind in _PLAIN_WRITERS:
        assert text.startswith("ERROR: 'dlink' is a symlink; writing through a symlink")
`````

NEW:
`````text
    text = _assert_tool_refused(box, events, kind)
    if WINDOWS:   # a link to a folder is refused as a folder there
        opened = wt.resolve() / ("dlink" if kind in _PLAIN_WRITERS else "sub")
        assert text == _folder_refused_on_windows(kind, "dlink", opened)
    elif kind in _PLAIN_WRITERS:
        assert text.startswith("ERROR: 'dlink' is a symlink; writing through a symlink")
`````

## PAIR 15
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5350-5353 at the base; the nearest definition above the change is `test_gate_readers_follow_in_worktree_final_symlink` (line 5341). OLD has 4 lines, NEW has 10 lines.

OLD:
`````text
    assert "xb" in text and not text.startswith("ERROR:")


def _non_regular_expectation(kind, target):
`````

NEW:
`````text
    assert "xb" in text and not text.startswith("ERROR:")


def _folder_refused_on_windows(kind, name, opened):
    """The tools' whole text for a folder on Windows, where CreateFileW opens none."""
    lead = {"write_file": "write", "append_file": "append to"}.get(kind, "read")
    return f"ERROR: cannot {lead} '{name}': [Errno 13] CreateFileW: [WinError 5] Access is denied.: {str(opened)!r}"


def _non_regular_expectation(kind, target):
`````

## PAIR 16
FILE: tests/test_runner.py
KIND: edit_file
old is lines 5380-5381 at the base; the nearest definition above the change is `test_gate_non_regular_target_refused_by_tool_after_allow` (line 5366). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
    prefix, suffix = _non_regular_expectation(kind, target)
    assert text.startswith(prefix) and text.endswith(suffix)
`````

NEW:
`````text
    prefix, suffix = _non_regular_expectation(kind, target)
    if WINDOWS and target == "adir":
        prefix = suffix = _folder_refused_on_windows(kind, "adir", wt.resolve() / "adir")
    assert text.startswith(prefix) and text.endswith(suffix)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_runner.py` (expect `444 passed, 14 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief runner2

``````text
Five test files around the run loop, made to run directly on Windows (issue #96): sources and events are read as UTF-8, paths are compared in the form of the system, and two tests change their file through bash because a file tool cannot replace a file that is open there. Cases that Windows cannot have are skipped there with a named reason. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_firewall_gate.py`, `tests/test_launch_outcome.py`, `tests/test_live_changes.py`, `tests/test_live_changes_runner.py`, `tests/test_main.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_firewall_gate.py`, not `/work/tests/test_firewall_gate.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 36-38 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
from .firewall_cases import PATH_KINDS, WRITE_PATH_KINDS, file_args

_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
`````

NEW:
`````text
from .firewall_cases import PATH_KINDS, WRITE_PATH_KINDS, file_args
from .platform_helpers import host_mode_only

_REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
`````

## PAIR 2
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 83-86 at the base; the nearest definition above the change is `test_policy_context_for_docker_gives_empty_roots` (line 81). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert ctx == PolicyContext("docker", ())


def test_policy_context_for_host_gives_given_and_resolved_longest_first(tmp_path):
`````

NEW:
`````text
    assert ctx == PolicyContext("docker", ())


@host_mode_only
def test_policy_context_for_host_gives_given_and_resolved_longest_first(tmp_path):
`````

## PAIR 3
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 101-104 at the base; the nearest definition above the change is `test_policy_context_for_host_gives_given_and_resolved_longest_first` (line 86). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert len(ctx.worktree_roots[0]) >= len(ctx.worktree_roots[1])


def test_policy_context_for_host_collapses_equal_forms(tmp_path):
`````

NEW:
`````text
    assert len(ctx.worktree_roots[0]) >= len(ctx.worktree_roots[1])


@host_mode_only
def test_policy_context_for_host_collapses_equal_forms(tmp_path):
`````

## PAIR 4
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 112-115 at the base; the nearest definition above the change is `test_policy_context_for_host_collapses_equal_forms` (line 104). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert ctx.worktree_roots[0] == os.path.normpath(real.as_posix())


def test_policy_context_for_host_given_form_first_on_a_tie(tmp_path, monkeypatch):
`````

NEW:
`````text
    assert ctx.worktree_roots[0] == os.path.normpath(real.as_posix())


@host_mode_only
def test_policy_context_for_host_given_form_first_on_a_tie(tmp_path, monkeypatch):
`````

## PAIR 5
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 611-613 at the base; the nearest definition above the change is `test_runner_is_only_caller_of_registry_execute` (line 604). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    for path in sorted((_REPO_ROOT / "dirtywork").rglob("*.py")):
        for call, chain in _execute_call_sites(path.read_text()):
            found.append((path.relative_to(_REPO_ROOT).as_posix(), call, chain))
`````

NEW:
`````text
    for path in sorted((_REPO_ROOT / "dirtywork").rglob("*.py")):
        for call, chain in _execute_call_sites(path.read_text(encoding="utf-8")):
            found.append((path.relative_to(_REPO_ROOT).as_posix(), call, chain))
`````

## PAIR 6
FILE: tests/test_launch_outcome.py
KIND: edit_file
old is lines 6-8 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
import signal

import pytest
`````

NEW:
`````text
import signal
from pathlib import Path

import pytest
`````

## PAIR 7
FILE: tests/test_launch_outcome.py
KIND: edit_file
old is lines 34-35 at the base; the nearest definition above the change is `test_the_result_file_wins` (line 30). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    assert (outcome.status, outcome.exit_code, outcome.error) == ("verify_failed", 1, None)
    assert str(outcome.run_dir) == "/r" and outcome.fields["final_message"] == "no"
`````

NEW:
`````text
    assert (outcome.status, outcome.exit_code, outcome.error) == ("verify_failed", 1, None)
    assert str(outcome.run_dir) == str(Path("/r")) and outcome.fields["final_message"] == "no"
`````

## PAIR 8
FILE: tests/test_live_changes.py
KIND: edit_file
old is lines 15-17 at the base; the nearest definition above the change is `test_publishes_each_successful_capture_and_leaves_export_untouched` (line 10). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    publisher()
    first = json.loads((tmp_path / 'live_changes.json').read_text())
    assert first == {'version': 1, 'state': 'ready', 'patch': 'first patch',
`````

NEW:
`````text
    publisher()
    first = json.loads((tmp_path / 'live_changes.json').read_text(encoding='utf-8'))
    assert first == {'version': 1, 'state': 'ready', 'patch': 'first patch',
`````

## PAIR 9
FILE: tests/test_live_changes_runner.py
KIND: edit_file
old is lines 6-8 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
from dirtywork.transcript import Transcript

from .provider_doubles import DictProvider, tool_call_body
`````

NEW:
`````text
from dirtywork.transcript import Transcript

from .platform_helpers import known_windows_limit
from .provider_doubles import DictProvider, tool_call_body
`````

## PAIR 10
FILE: tests/test_live_changes_runner.py
KIND: edit_file
old is lines 37-40 at the base; the nearest definition above the change is `run_tools` (line 25). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        transcript.close()


def test_live_changes_capture_each_mutation_before_the_next_tool(tmp_path):
`````

NEW:
`````text
        transcript.close()


@known_windows_limit
def test_live_changes_capture_each_mutation_before_the_next_tool(tmp_path):
`````

## PAIR 11
FILE: tests/test_live_changes_runner.py
KIND: edit_file
old is lines 79-83 at the base; the nearest definition above the change is `failing_callback` (line 75). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
    result = run_tools(tmp_path, [
        ("write_file", {"path": "file.txt", "content": "first\n"}),
        ("append_file", {"path": "file.txt", "text": "second\n"}),
        ("finish", {"summary": "done"}),
    ], failing_callback)
`````

NEW:
`````text
    result = run_tools(tmp_path, [
        ("write_file", {"path": "file.txt", "content": "first\n"}),
        # bash appends in place; a host run on Windows cannot replace a file it holds open (#96).
        ("bash", {"command": "printf 'second\\n' >> file.txt"}),
        ("finish", {"summary": "done"}),
    ], failing_callback)
`````

## PAIR 12
FILE: tests/test_main.py
KIND: edit_file
old is lines 1322-1327 at the base; the nearest definition above the change is `reply` (line 1319). OLD has 6 lines, NEW has 7 lines.

OLD:
`````text
                    "role": "assistant", "content": None,
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "write_file",
                                                  "arguments": json.dumps(
                                                      {"path": "existing.txt", "content": "changed\n"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
`````

NEW:
`````text
                    "role": "assistant", "content": None,
                    # bash writes in place; on Windows the file tools cannot replace a file here (#96).
                    "tool_calls": [{"id": "c1", "type": "function",
                                     "function": {"name": "bash",
                                                  "arguments": json.dumps(
                                                      {"command": "printf 'changed\\n' > existing.txt"})}}],
                }}], "usage": {"prompt_tokens": 1, "completion_tokens": 1}}
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_firewall_gate.py tests/test_launch_outcome.py tests/test_live_changes.py tests/test_live_changes_runner.py tests/test_main.py` (expect `274 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief files

``````text
`tests/test_tools_files.py`, made to run directly on Windows (issue #96): plain line ends, file modes only where the system has them, and a stand-in for `rg` that Windows can start. Tests that meet the known limit, that a file tool cannot replace a file dirtywork holds open there, are skipped with that reason. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_tools_files.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_tools_files.py`, not `/work/tests/test_tools_files.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 9-12 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork import tools


@pytest.fixture()
`````

NEW:
`````text
from dirtywork import tools

from .platform_helpers import WINDOWS, assert_mode, known_windows_limit, needs_fifo, write_lf


@pytest.fixture()
`````

## PAIR 2
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 51-54 at the base; the nearest definition above the change is `test_write_file_git_blocked` (line 48). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert out.startswith("ERROR:")


def test_edit_file_unique_match(wt: Path):
`````

NEW:
`````text
    assert out.startswith("ERROR:")


@known_windows_limit
def test_edit_file_unique_match(wt: Path):
`````

## PAIR 3
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 101-104 at the base; the nearest definition above the change is `test_grep_rg_branch` (line 101). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
def test_grep_rg_branch(wt: Path, tmp_path: Path, monkeypatch):
    fake_rg = tmp_path / "fake-rg"
    fake_rg.write_text("#!/bin/bash\necho \"$PWD/src/app.py:2:    return 42\"\n")
    fake_rg.chmod(0o755)
`````

NEW:
`````text
def test_grep_rg_branch(wt: Path, tmp_path: Path, monkeypatch):
    fake_rg = tmp_path / ("fake-rg.cmd" if WINDOWS else "fake-rg")   # Windows starts no `#!` file
    fake_rg.write_text("@echo src/app.py:2:    return 42\n" if WINDOWS
                       else "#!/bin/bash\necho \"$PWD/src/app.py:2:    return 42\"\n")
    fake_rg.chmod(0o755)
`````

## PAIR 4
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 117-120 at the base; the nearest definition above the change is `test_read_file_refuses_oversized` (line 110). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "over the" in out and "read limit" in out


def test_read_file_refuses_fifo(wt: Path):
`````

NEW:
`````text
    assert "over the" in out and "read limit" in out


@needs_fifo
def test_read_file_refuses_fifo(wt: Path):
`````

## PAIR 5
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 351-354 at the base; the nearest definition above the change is `test_describe_write_new_file_keeps_the_byte_count` (line 347). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        "Wrote 4 bytes to one.txt (new file, 1 line)")


def test_edit_and_write_echo_their_diff(wt: Path):
`````

NEW:
`````text
        "Wrote 4 bytes to one.txt (new file, 1 line)")


@known_windows_limit
def test_edit_and_write_echo_their_diff(wt: Path):
`````

## PAIR 6
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 383-386 at the base; the nearest definition above the change is `test_insert_text_adds_the_missing_newlines` (line 377). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert tools.insert_text("a\nb\n", "a", "NEW\n", "before") == "NEW\na\nb\n"


def test_insert_before_and_after_write_the_file_and_echo_a_diff(wt: Path):
`````

NEW:
`````text
    assert tools.insert_text("a\nb\n", "a", "NEW\n", "before") == "NEW\na\nb\n"


@known_windows_limit
def test_insert_before_and_after_write_the_file_and_echo_a_diff(wt: Path):
`````

## PAIR 7
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 421-423 at the base; the nearest definition above the change is `test_apply_edits_applies_in_order` (line 421). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
def test_apply_edits_applies_in_order(wt: Path):
    (wt / "seq.txt").write_text("alpha\nbeta\n")
    out = tools.apply_edits(wt, "seq.txt", [
`````

NEW:
`````text
@known_windows_limit
def test_apply_edits_applies_in_order(wt: Path):
    write_lf(wt / "seq.txt", "alpha\nbeta\n")
    out = tools.apply_edits(wt, "seq.txt", [
`````

## PAIR 8
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 428-431 at the base; the nearest definition above the change is `test_apply_edits_applies_in_order` (line 421). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert (wt / "seq.txt").read_text() == "gamma\ndelta\n"


def test_apply_edits_singular_verb_for_one_edit(wt: Path):
`````

NEW:
`````text
    assert (wt / "seq.txt").read_text() == "gamma\ndelta\n"


@known_windows_limit
def test_apply_edits_singular_verb_for_one_edit(wt: Path):
`````

## PAIR 9
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 480-483 at the base; the nearest definition above the change is `test_apply_edits_rejects_a_repeated_old` (line 474). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert (wt / "dup.txt").read_text() == "aa\naa\n"


def test_apply_edits_result_carries_the_unified_diff(wt: Path):
`````

NEW:
`````text
    assert (wt / "dup.txt").read_text() == "aa\naa\n"


@known_windows_limit
def test_apply_edits_result_carries_the_unified_diff(wt: Path):
`````

## PAIR 10
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 493-495 at the base; the nearest definition above the change is `test_apply_edits_result_over_the_write_cap_is_refused` (line 491). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    # the result is exactly MAX_WRITE_BYTES + 2 bytes.
    (wt / "grow.txt").write_text("seed\n")
    huge = "x" * (tools.MAX_WRITE_BYTES + 1)
`````

NEW:
`````text
    # the result is exactly MAX_WRITE_BYTES + 2 bytes.
    write_lf(wt / "grow.txt", "seed\n")
    huge = "x" * (tools.MAX_WRITE_BYTES + 1)
`````

## PAIR 11
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 505-507 at the base; the nearest definition above the change is `test_edit_file_result_over_the_write_cap_is_refused` (line 503). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    # the identical refusal -- it had none at all before 0.9.
    (wt / "grow.txt").write_text("seed\n")
    huge = "x" * (tools.MAX_WRITE_BYTES + 1)
`````

NEW:
`````text
    # the identical refusal -- it had none at all before 0.9.
    write_lf(wt / "grow.txt", "seed\n")
    huge = "x" * (tools.MAX_WRITE_BYTES + 1)
`````

## PAIR 12
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 560-565 at the base; the nearest definition above the change is `test_write_atomic_creates_a_new_file_with_umask_default_mode` (line 556). OLD has 6 lines, NEW has 7 lines.

OLD:
`````text
    # Exactly what _open_regular(..., O_CREAT, mode=0o644) produced before 0.10.
    assert _stat.S_IMODE(target.stat().st_mode) == 0o644 & ~tools._UMASK
    assert _temp_leftovers(wt) == []


def test_write_atomic_preserves_an_existing_files_mode(wt: Path):
`````

NEW:
`````text
    # Exactly what _open_regular(..., O_CREAT, mode=0o644) produced before 0.10.
    assert_mode(target, 0o644 & ~tools._UMASK)
    assert _temp_leftovers(wt) == []


@known_windows_limit
def test_write_atomic_preserves_an_existing_files_mode(wt: Path):
`````

## PAIR 13
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 572-575 at the base; the nearest definition above the change is `test_write_atomic_preserves_an_existing_files_mode` (line 565). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert _temp_leftovers(wt) == []


def test_write_atomic_promotes_by_rename_so_the_inode_changes(wt: Path):
`````

NEW:
`````text
    assert _temp_leftovers(wt) == []


@known_windows_limit
def test_write_atomic_promotes_by_rename_so_the_inode_changes(wt: Path):
`````

## PAIR 14
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 681-685 at the base; the nearest definition above the change is `test_write_atomic_returns_an_error_string_on_an_oserror_during_the_write` (line 681). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
def test_write_atomic_returns_an_error_string_on_an_oserror_during_the_write(wt: Path, monkeypatch):
    target = wt / "f.txt"
    target.write_text("old\n")

    def _boom(fd, data):
`````

NEW:
`````text
def test_write_atomic_returns_an_error_string_on_an_oserror_during_the_write(wt: Path, monkeypatch):
    target = wt / "f.txt"
    write_lf(target, "old\n")

    def _boom(fd, data):
`````

## PAIR 15
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 701-703 at the base; the nearest definition above the change is `test_write_atomic_surfaces_a_close_failure_without_raising` (line 695). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    target = wt / "deferred.txt"
    target.write_text("old\n")
    staged = {}
`````

NEW:
`````text
    target = wt / "deferred.txt"
    write_lf(target, "old\n")
    staged = {}
`````

## PAIR 16
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 757-761 at the base; the nearest definition above the change is `test_write_atomic_reraises_a_non_oserror_and_unlinks_its_temp` (line 755). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
    # run-level signals the runner owns, NOT tool results.
    target = wt / "f.txt"
    target.write_text("old\n")

    def _boom(fd, data):
`````

NEW:
`````text
    # run-level signals the runner owns, NOT tool results.
    target = wt / "f.txt"
    write_lf(target, "old\n")

    def _boom(fd, data):
`````

## PAIR 17
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 801-804 at the base; the nearest definition above the change is `test_append_missing_and_not_utf8_strings` (line 793). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
# --- spec §1.2: host append_file.


def test_append_file_appends_verbatim_with_no_separator(wt: Path):
`````

NEW:
`````text
# --- spec §1.2: host append_file.


@known_windows_limit
def test_append_file_appends_verbatim_with_no_separator(wt: Path):
`````

## PAIR 18
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 810-813 at the base; the nearest definition above the change is `test_append_file_appends_verbatim_with_no_separator` (line 804). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "+two" in out


def test_append_file_header_when_the_file_did_not_end_in_a_newline(wt: Path):
`````

NEW:
`````text
    assert "+two" in out


@known_windows_limit
def test_append_file_header_when_the_file_did_not_end_in_a_newline(wt: Path):
`````

## PAIR 19
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 905-908 at the base; the nearest definition above the change is `test_append_file_never_creates_parent_directories` (line 901). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert not (wt / "brand").exists()


def test_append_file_preserves_mode_and_leaves_no_temp(wt: Path):
`````

NEW:
`````text
    assert not (wt / "brand").exists()


@known_windows_limit
def test_append_file_preserves_mode_and_leaves_no_temp(wt: Path):
`````

## PAIR 20
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 957-960 at the base; the nearest definition above the change is `_spy` (line 943). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
# --- spec §2.1/§2.3: every host write now goes through _write_atomic.


def test_write_file_promotes_by_rename_and_leaves_no_temp(wt: Path):
`````

NEW:
`````text
# --- spec §2.1/§2.3: every host write now goes through _write_atomic.


@known_windows_limit
def test_write_file_promotes_by_rename_and_leaves_no_temp(wt: Path):
`````

## PAIR 21
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 993-996 at the base; the nearest definition above the change is `_boom` (line 986). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert _temp_leftovers(wt / "src") == []


def test_transform_preserves_mode_through_the_promote(wt: Path):
`````

NEW:
`````text
    assert _temp_leftovers(wt / "src") == []


@known_windows_limit
def test_transform_preserves_mode_through_the_promote(wt: Path):
`````

## PAIR 22
FILE: tests/test_tools_files.py
KIND: edit_file
old is lines 1009-1010 at the base; the nearest definition above the change is `test_write_file_still_creates_parents_and_uses_the_umask_default_mode` (line 1005). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    assert made.read_text() == "deep\n"
    assert _stat.S_IMODE(made.stat().st_mode) == 0o644 & ~tools._UMASK
`````

NEW:
`````text
    assert made.read_text() == "deep\n"
    assert_mode(made, 0o644 & ~tools._UMASK)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_tools_files.py` (expect `98 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief workspace

``````text
`tests/test_workspace.py`, made to run directly on Windows (issue #96): names that Windows cannot store come from a stand-in walk, git writes no CRLF, and the executable bit is expected only where the system keeps it. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_workspace.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_workspace.py`, not `/work/tests/test_workspace.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 21-25 at the base. OLD has 5 lines, NEW has 7 lines.

OLD:
`````text
    worktree_base_commit,
)


def _git(repo: Path, *args: str) -> str:
`````

NEW:
`````text
    worktree_base_commit,
)

from .platform_helpers import WINDOWS, needs_fifo


def _git(repo: Path, *args: str) -> str:
`````

## PAIR 2
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 114-115 at the base; the nearest definition above the change is `test_create_worktree_puts_terminator_before_the_ref` (line 108). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    add = next(a for a in seen if a[:2] == ("worktree", "add"))
    assert add[-3:] == ("--", ".worktrees/dw-term-08141109", "main")
`````

NEW:
`````text
    add = next(a for a in seen if a[:2] == ("worktree", "add"))
    assert add[-3:] == ("--", str(Path(".worktrees/dw-term-08141109")), "main")
`````

## PAIR 3
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 529-532 at the base; the nearest definition above the change is `_snapshot_repo` (line 502). OLD has 4 lines, NEW has 34 lines.

OLD:
`````text
    return repo, wt


def test_snapshot_worktree_commits_raw_content_without_filters_or_hooks(tmp_path: Path):
`````

NEW:
`````text
    return repo, wt


def _put_file(monkeypatch, wt: Path, name: str) -> None:
    """A file called `name` in `wt`. Windows cannot hold such a name, so there the walk reports it."""
    if not WINDOWS:
        (wt / name).write_text("x")
        return
    import dirtywork.workspace as ws
    real = ws._walk_worktree

    def walk(worktree):
        files, *rest = real(worktree)
        return (files + [(name, False)], *rest)

    monkeypatch.setattr(ws, "_walk_worktree", walk)


def _lock_dir(monkeypatch, blocked: Path) -> None:
    """Make `blocked` unlistable. chmod cannot do that on Windows, so there os.scandir refuses it."""
    if not WINDOWS:
        blocked.chmod(0o000)
        return
    real, refused = os.scandir, str(blocked.resolve())

    def scandir(path="."):
        if str(path) == refused:
            raise PermissionError(13, "Permission denied", str(path))
        return real(path)

    monkeypatch.setattr(os, "scandir", scandir)


def test_snapshot_worktree_commits_raw_content_without_filters_or_hooks(tmp_path: Path):
`````

## PAIR 4
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 545-549 at the base; the nearest definition above the change is `test_snapshot_worktree_commits_raw_content_without_filters_or_hooks` (line 532). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
    assert entries["keep.txt"][0] == "100644"
    assert entries["script.sh"][0] == "100755"       # executable bit preserved
    assert entries["link"][0] == "120000"            # symlink, recorded not followed
    assert _git(repo, "cat-file", "-p", entries["link"][1]) == "/etc/passwd"
    # the clean filter never ran: the blob holds the raw bytes
`````

NEW:
`````text
    assert entries["keep.txt"][0] == "100644"
    # Windows has no executable bit to preserve: a known limit, listed on issue #96.
    assert entries["script.sh"][0] == ("100644" if WINDOWS else "100755")
    assert entries["link"][0] == "120000"            # symlink, recorded not followed
    assert _git(repo, "cat-file", "-p", entries["link"][1]) == os.readlink(wt / "link")
    # the clean filter never ran: the blob holds the raw bytes
`````

## PAIR 5
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 569-573 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_a_path_containing_a_newline` (line 569). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
def test_snapshot_worktree_refuses_a_path_containing_a_newline(tmp_path: Path):
    from dirtywork.workspace import snapshot_worktree
    repo, wt = _snapshot_repo(tmp_path)
    (wt / "we\nird.txt").write_text("x")
    with pytest.raises(WorkspaceError) as excinfo:
`````

NEW:
`````text
def test_snapshot_worktree_refuses_a_path_containing_a_newline(tmp_path: Path, monkeypatch):
    from dirtywork.workspace import snapshot_worktree
    repo, wt = _snapshot_repo(tmp_path)
    _put_file(monkeypatch, wt, "we\nird.txt")
    with pytest.raises(WorkspaceError) as excinfo:
`````

## PAIR 6
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 578-579 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_a_path_containing_a_carriage_return` (line 578). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def test_snapshot_worktree_refuses_a_path_containing_a_carriage_return(tmp_path: Path):
    # `hash-object --stdin-paths` strips a trailing \r from a line before
`````

NEW:
`````text
def test_snapshot_worktree_refuses_a_path_containing_a_carriage_return(tmp_path: Path, monkeypatch):
    # `hash-object --stdin-paths` strips a trailing \r from a line before
`````

## PAIR 7
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 584-586 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_a_path_containing_a_carriage_return` (line 578). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    (wt / "weird\rname.txt").write_text("x")
    with pytest.raises(WorkspaceError) as excinfo:
`````

NEW:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    _put_file(monkeypatch, wt, "weird\rname.txt")
    with pytest.raises(WorkspaceError) as excinfo:
`````

## PAIR 8
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 591-592 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_a_path_ending_in_a_carriage_return` (line 591). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def test_snapshot_worktree_refuses_a_path_ending_in_a_carriage_return(tmp_path: Path):
    # The exploitable shape the docstring above describes: `hash-object
`````

NEW:
`````text
def test_snapshot_worktree_refuses_a_path_ending_in_a_carriage_return(tmp_path: Path, monkeypatch):
    # The exploitable shape the docstring above describes: `hash-object
`````

## PAIR 9
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 597-599 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_a_path_ending_in_a_carriage_return` (line 591). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    (wt / "trailing\r").write_text("x")
    with pytest.raises(WorkspaceError) as excinfo:
`````

NEW:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    _put_file(monkeypatch, wt, "trailing\r")
    with pytest.raises(WorkspaceError) as excinfo:
`````

## PAIR 10
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 611-613 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_an_undecodable_filename` (line 604). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    bad_name = os.fsdecode(b"bad\xffname.txt")
    try:
`````

NEW:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    # What os.fsdecode makes of b"bad\xffname.txt"; on Windows it cannot decode that byte.
    bad_name = "bad\udcffname.txt"
    try:
`````

## PAIR 11
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 630-632 at the base; the nearest definition above the change is `test_snapshot_worktree_records_a_literal_quote_and_escape_in_a_filename` (line 622). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    weird_name = '"src\\057main.py"'
    (wt / weird_name).write_text("quoted name content\n")
`````

NEW:
`````text
    repo, wt = _snapshot_repo(tmp_path)
    # Windows holds no `"` or `\` in a name, so no name there can be C-unquoted.
    weird_name = "'src;057main.py'" if WINDOWS else '"src\\057main.py"'
    (wt / weird_name).write_text("quoted name content\n")
`````

## PAIR 12
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 692-695 at the base; the nearest definition above the change is `test_snapshot_worktree_refuses_to_commit_an_empty_tree_over_a_nonempty_head` (line 669). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert _git(repo, "rev-parse", "dirtywork/snap2").strip() == orig  # ref untouched


def test_snapshot_worktree_reports_skipped_non_regular_entries(tmp_path: Path):
`````

NEW:
`````text
    assert _git(repo, "rev-parse", "dirtywork/snap2").strip() == orig  # ref untouched


@needs_fifo
def test_snapshot_worktree_reports_skipped_non_regular_entries(tmp_path: Path):
`````

## PAIR 13
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 743-746 at the base; the nearest definition above the change is `test_snapshot_worktree_and_dirty_check_agree_when_only_ignored_files_changed` (line 735). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    (repo / ".gitignore").write_text("*.log\n")
    _git(repo, "add", ".")
`````

NEW:
`````text
    _git(repo, "config", "user.email", "t@t")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "core.autocrlf", "false")   # the neutral reads convert no line ends
    (repo / ".gitignore").write_text("*.log\n")
    _git(repo, "add", ".")
`````

## PAIR 14
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 784-785 at the base; the nearest definition above the change is `test_walk_worktree_raises_loudly_on_an_unreadable_directory` (line 784). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def test_walk_worktree_raises_loudly_on_an_unreadable_directory(tmp_path: Path):
    # Fix item 2: os.walk's default onerror silently skips a directory it
`````

NEW:
`````text
def test_walk_worktree_raises_loudly_on_an_unreadable_directory(tmp_path: Path, monkeypatch):
    # Fix item 2: os.walk's default onerror silently skips a directory it
`````

## PAIR 15
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 788-791 at the base; the nearest definition above the change is `test_walk_worktree_raises_loudly_on_an_unreadable_directory` (line 784). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    # whole snapshot loudly instead.
    from dirtywork.workspace import snapshot_worktree
    if os.geteuid() == 0:
        pytest.skip("root can read a chmod 000 directory")
`````

NEW:
`````text
    # whole snapshot loudly instead.
    from dirtywork.workspace import snapshot_worktree
    if getattr(os, "geteuid", lambda: -1)() == 0:
        pytest.skip("root can read a chmod 000 directory")
`````

## PAIR 16
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 796-798 at the base; the nearest definition above the change is `test_walk_worktree_raises_loudly_on_an_unreadable_directory` (line 784). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    (blocked / "secret.txt").write_text("nope\n")
    blocked.chmod(0o000)
    try:
`````

NEW:
`````text
    (blocked / "secret.txt").write_text("nope\n")
    _lock_dir(monkeypatch, blocked)
    try:
`````

## PAIR 17
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 807-808 at the base; the nearest definition above the change is `test_snapshot_worktree_succeeds_when_an_unreadable_directory_is_ignored` (line 807). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def test_snapshot_worktree_succeeds_when_an_unreadable_directory_is_ignored(tmp_path: Path):
    # Round 2 fix: an unreadable directory that turns out to be IGNORED
`````

NEW:
`````text
def test_snapshot_worktree_succeeds_when_an_unreadable_directory_is_ignored(tmp_path: Path, monkeypatch):
    # Round 2 fix: an unreadable directory that turns out to be IGNORED
`````

## PAIR 18
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 813-816 at the base; the nearest definition above the change is `test_snapshot_worktree_succeeds_when_an_unreadable_directory_is_ignored` (line 807). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    # else; only an unreadable dir that is NOT ignored still raises.
    from dirtywork.workspace import snapshot_worktree
    if os.geteuid() == 0:
        pytest.skip("root can read a chmod 000 directory")
`````

NEW:
`````text
    # else; only an unreadable dir that is NOT ignored still raises.
    from dirtywork.workspace import snapshot_worktree
    if getattr(os, "geteuid", lambda: -1)() == 0:
        pytest.skip("root can read a chmod 000 directory")
`````

## PAIR 19
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 831-833 at the base; the nearest definition above the change is `test_snapshot_worktree_succeeds_when_an_unreadable_directory_is_ignored` (line 807). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    (wt / "keep.txt").write_text("keep\n")
    blocked.chmod(0o000)
    try:
`````

NEW:
`````text
    (wt / "keep.txt").write_text("keep\n")
    _lock_dir(monkeypatch, blocked)
    try:
`````

## PAIR 20
FILE: tests/test_workspace.py
KIND: edit_file
old is line 963 at the base; the nearest definition above the change is `test_snapshot_worktree_prunes_an_ignored_directory_before_descending` (line 963). OLD has 1 line, NEW has 1 line.

OLD:
`````text
def test_snapshot_worktree_prunes_an_ignored_directory_before_descending(tmp_path: Path):
`````

NEW:
`````text
def test_snapshot_worktree_prunes_an_ignored_directory_before_descending(tmp_path: Path, monkeypatch):
`````

## PAIR 21
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 978-980 at the base; the nearest definition above the change is `test_snapshot_worktree_prunes_an_ignored_directory_before_descending` (line 963). OLD has 3 lines, NEW has 6 lines.

OLD:
`````text
    (wt / "build").mkdir()
    (wt / "build" / "we\nird.o").write_text("junk\n")
    (wt / "keep.txt").write_text("keep\n")
`````

NEW:
`````text
    (wt / "build").mkdir()
    (wt / "build" / ("junk.o" if WINDOWS else "we\nird.o")).write_text("junk\n")
    (wt / "keep.txt").write_text("keep\n")

    listed, real_scandir = [], os.scandir
    monkeypatch.setattr(os, "scandir", lambda path=".": listed.append(path) or real_scandir(path))
`````

## PAIR 22
FILE: tests/test_workspace.py
KIND: edit_file
old is lines 986-989 at the base; the nearest definition above the change is `test_snapshot_worktree_prunes_an_ignored_directory_before_descending` (line 963). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert not any(n.startswith("build/") for n in names)


def test_snapshot_worktree_keeps_a_tracked_file_inside_an_ignored_directory(tmp_path: Path):
`````

NEW:
`````text
    assert not any(n.startswith("build/") for n in names)
    assert str(wt.resolve()) in listed and str(wt.resolve() / "build") not in listed


def test_snapshot_worktree_keeps_a_tracked_file_inside_an_ignored_directory(tmp_path: Path):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_workspace.py` (expect `76 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief host

``````text
Tests of host runs (live diff, budget, bash rules, host sandbox, bash tool), made to run directly on Windows (issue #96): Git Bash writes a path in its own form, and cases that Windows cannot have or that meet a known limit are skipped there with a named reason. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_budget.py`, `tests/test_guardrails_bash.py`, `tests/test_live_diff.py`, `tests/test_sandbox_host.py`, `tests/test_tools_bash.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_budget.py`, not `/work/tests/test_budget.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_budget.py
KIND: edit_file
old is lines 9-12 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork.budget import DEFAULT_MAX_WORKTREE_FILES, DEFAULT_MAX_WORKTREE_MB, measure_worktree


@pytest.fixture()
`````

NEW:
`````text
from dirtywork.budget import DEFAULT_MAX_WORKTREE_FILES, DEFAULT_MAX_WORKTREE_MB, measure_worktree

from .platform_helpers import host_mode_only


@pytest.fixture()
`````

## PAIR 2
FILE: tests/test_budget.py
KIND: edit_file
old is lines 43-46 at the base; the nearest definition above the change is `test_measure_over_files_violation` (line 38). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "entries" in report.violation


def test_measure_reports_absolute_escaping_symlink(wt: Path):
`````

NEW:
`````text
    assert "entries" in report.violation


@host_mode_only
def test_measure_reports_absolute_escaping_symlink(wt: Path):
`````

## PAIR 3
FILE: tests/test_budget.py
KIND: edit_file
old is lines 51-54 at the base; the nearest definition above the change is `test_measure_reports_absolute_escaping_symlink` (line 46). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "esc.txt" in report.escaping_symlinks


def test_measure_reports_relative_escaping_symlink(wt: Path):
`````

NEW:
`````text
    assert "esc.txt" in report.escaping_symlinks


@host_mode_only
def test_measure_reports_relative_escaping_symlink(wt: Path):
`````

## PAIR 4
FILE: tests/test_budget.py
KIND: edit_file
old is lines 92-95 at the base; the nearest definition above the change is `test_measure_unreadable_dir_is_violation` (line 82). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        os.chmod(locked, 0o755)


def test_measure_does_not_descend_into_symlinked_dir(wt: Path):
`````

NEW:
`````text
        os.chmod(locked, 0o755)


@host_mode_only
def test_measure_does_not_descend_into_symlinked_dir(wt: Path):
`````

## PAIR 5
FILE: tests/test_budget.py
KIND: edit_file
old is lines 108-111 at the base; the nearest definition above the change is `test_default_constants` (line 106). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert DEFAULT_MAX_WORKTREE_FILES == 200_000


def test_measure_worktree_sweeps_only_generated_temps(wt: Path):
`````

NEW:
`````text
    assert DEFAULT_MAX_WORKTREE_FILES == 200_000


@host_mode_only
def test_measure_worktree_sweeps_only_generated_temps(wt: Path):
`````

## PAIR 6
FILE: tests/test_guardrails_bash.py
KIND: edit_file
old is lines 7-9 at the base. OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
from dirtywork.guardrails import build_env, check_bash_command

BLOCKED = [
`````

NEW:
`````text
from dirtywork.guardrails import build_env, check_bash_command

from .platform_helpers import WINDOWS, host_mode_only, host_root

BLOCKED = [
`````

## PAIR 7
FILE: tests/test_guardrails_bash.py
KIND: edit_file
old is lines 354-356 at the base; the nearest definition above the change is `test_bash_home_is_worktree_not_operator_home` (line 349). OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
    from dirtywork.tools import bash
    assert bash(tmp_path, "echo $HOME").splitlines()[-1] == str(tmp_path)
    (tmp_path / "id_rsa").write_text("SECRET")
`````

NEW:
`````text
    from dirtywork.tools import bash
    # Git's bash on Windows shows $HOME as /c/..., so ask it for the Windows form there.
    show_home = 'cygpath -m "$HOME"' if WINDOWS else "echo $HOME"
    assert bash(tmp_path, show_home).splitlines()[-1] == tmp_path.as_posix()
    (tmp_path / "id_rsa").write_text("SECRET")
`````

## PAIR 8
FILE: tests/test_guardrails_bash.py
KIND: edit_file
old is lines 389-392 at the base; the nearest definition above the change is `test_cd_worktree_parent_escape_blocked` (line 388). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert check_bash_command(f"cd {wt}/../other", worktree=wt) is not None


def test_cd_worktree_prefix_is_not_a_path_boundary_blocked(tmp_path):
`````

NEW:
`````text
    assert check_bash_command(f"cd {wt}/../other", worktree=wt) is not None


@host_mode_only
def test_cd_worktree_prefix_is_not_a_path_boundary_blocked(tmp_path):
`````

## PAIR 9
FILE: tests/test_guardrails_bash.py
KIND: edit_file
old is lines 405-406 at the base; the nearest definition above the change is `test_cd_into_worktree_blocked_when_worktree_arg_omitted` (line 404). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    # Old behaviour is preserved when the caller doesn't pass worktree=.
    assert check_bash_command(f"cd {wt}") is not None
`````

NEW:
`````text
    # Old behaviour is preserved when the caller doesn't pass worktree=.
    assert check_bash_command(f"cd {host_root(str(wt))}") is not None
`````

## PAIR 10
FILE: tests/test_live_diff.py
KIND: edit_file
old is lines 18-22 at the base. OLD has 5 lines, NEW has 7 lines.

OLD:
`````text
    capture_host_patch,
)


def git(repo, *args):
`````

NEW:
`````text
    capture_host_patch,
)

from .platform_helpers import host_mode_only


def git(repo, *args):
`````

## PAIR 11
FILE: tests/test_live_diff.py
KIND: edit_file
old is line 261 at the base; the nearest definition above the change is `test_host_sha256_repository` (line 245). OLD has 1 line, NEW has 6 lines.

OLD:
`````text
    assert b"+sha256 addition\n" in patch
`````

NEW:
`````text
    assert b"+sha256 addition\n" in patch


# Host runs are refused directly on Windows, and only they reach the host capture.
for _name in [name for name in globals() if name.startswith("test_host_")]:
    globals()[_name] = host_mode_only(globals()[_name])
`````

## PAIR 12
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 8-11 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork.sandbox.host import HostSandbox


@pytest.fixture()
`````

NEW:
`````text
from dirtywork.sandbox.host import HostSandbox

from .platform_helpers import host_mode_only, known_windows_limit


@pytest.fixture()
`````

## PAIR 13
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 35-38 at the base; the nearest definition above the change is `test_host_sandbox_start_is_noop_and_read_file_works` (line 32). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "hi" in sb.read_file("hello.txt")


def test_host_sandbox_write_edit_list_grep_bash(wt: Path):
`````

NEW:
`````text
    assert "hi" in sb.read_file("hello.txt")


@known_windows_limit
def test_host_sandbox_write_edit_list_grep_bash(wt: Path):
`````

## PAIR 14
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 91-94 at the base; the nearest definition above the change is `test_host_sandbox_bash_raises_budget_exceeded_over_cap` (line 85). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        sb.bash("dd if=/dev/zero of=big2.bin bs=1M count=5 2>/dev/null")


def test_host_sandbox_insert_before_and_after(wt: Path):
`````

NEW:
`````text
        sb.bash("dd if=/dev/zero of=big2.bin bs=1M count=5 2>/dev/null")


@known_windows_limit
def test_host_sandbox_insert_before_and_after(wt: Path):
`````

## PAIR 15
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 99-102 at the base; the nearest definition above the change is `test_host_sandbox_insert_before_and_after` (line 94). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert (wt / "hello.txt").read_text() == "hi\nbefore-there\nthere\n"


def test_host_sandbox_apply_edits(wt: Path):
`````

NEW:
`````text
    assert (wt / "hello.txt").read_text() == "hi\nbefore-there\nthere\n"


@known_windows_limit
def test_host_sandbox_apply_edits(wt: Path):
`````

## PAIR 16
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 109-112 at the base; the nearest definition above the change is `test_host_sandbox_apply_edits` (line 102). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert (wt / "batch.txt").read_text() == "1\n2\n"


def test_host_sandbox_append_file(wt: Path):
`````

NEW:
`````text
    assert (wt / "batch.txt").read_text() == "1\n2\n"


@known_windows_limit
def test_host_sandbox_append_file(wt: Path):
`````

## PAIR 17
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 119-122 at the base; the nearest definition above the change is `test_host_sandbox_append_file` (line 112). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        "write_file first")


def test_host_sandbox_start_sweeps_a_leftover_temp_and_says_so(wt: Path, capsys):
`````

NEW:
`````text
        "write_file first")


@host_mode_only
def test_host_sandbox_start_sweeps_a_leftover_temp_and_says_so(wt: Path, capsys):
`````

## PAIR 18
FILE: tests/test_sandbox_host.py
KIND: edit_file
old is lines 131-134 at the base; the nearest definition above the change is `test_host_sandbox_start_sweeps_a_leftover_temp_and_says_so` (line 122). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "swept 1 stale temp file" in capsys.readouterr().err


def test_host_sandbox_finalize_sweeps_and_reports(wt: Path, capsys):
`````

NEW:
`````text
    assert "swept 1 stale temp file" in capsys.readouterr().err


@host_mode_only
def test_host_sandbox_finalize_sweeps_and_reports(wt: Path, capsys):
`````

## PAIR 19
FILE: tests/test_tools_bash.py
KIND: edit_file
old is lines 11-14 at the base. OLD has 4 lines, NEW has 9 lines.

OLD:
`````text
from dirtywork.tools import bash, grep


@pytest.fixture()
`````

NEW:
`````text
from dirtywork.tools import bash, grep

from .platform_helpers import WINDOWS

# Git's bash on Windows prints C:/... only when asked.
_PWD = "pwd -W" if WINDOWS else "pwd"


@pytest.fixture()
`````

## PAIR 20
FILE: tests/test_tools_bash.py
KIND: edit_file
old is lines 20-24 at the base; the nearest definition above the change is `test_bash_runs_in_worktree_cwd` (line 20). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
def test_bash_runs_in_worktree_cwd(wt: Path):
    out = bash(wt, "pwd && cat hello.txt")
    assert "exit code: 0" in out
    assert str(wt.resolve()) in out
    assert "hi" in out
`````

NEW:
`````text
def test_bash_runs_in_worktree_cwd(wt: Path):
    out = bash(wt, f"{_PWD} && cat hello.txt")
    assert "exit code: 0" in out
    assert wt.resolve().as_posix() in out
    assert "hi" in out
`````

## PAIR 21
FILE: tests/test_tools_bash.py
KIND: edit_file
old is lines 61-63 at the base; the nearest definition above the change is `test_bash_cd_into_worktree_by_absolute_path_allowed` (line 58). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    out = bash(wt, f"cd {wt} && pwd")
    assert not out.startswith("BLOCKED")
    assert str(wt.resolve()) in out
`````

NEW:
`````text
    out = bash(wt, f"cd {wt.as_posix()} && {_PWD}")
    assert not out.startswith("BLOCKED")
    assert wt.resolve().as_posix() in out
`````

## PAIR 22
FILE: tests/test_tools_bash.py
KIND: edit_file
old is lines 114-115 at the base; the nearest definition above the change is `fake_popen` (line 111). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
    monkeypatch.setattr(dirtywork.procs.subprocess, "Popen", fake_popen)
    out = bash(wt, "true")
`````

NEW:
`````text
    monkeypatch.setattr(dirtywork.procs.subprocess, "Popen", fake_popen)
    # The Windows spawn took Popen as a default when it was defined.
    monkeypatch.setitem(dirtywork.procs._spawn_windows.__kwdefaults__, "popen", fake_popen)
    out = bash(wt, "true")
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_budget.py tests/test_guardrails_bash.py tests/test_live_diff.py tests/test_sandbox_host.py tests/test_tools_bash.py` (expect `641 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief limits

``````text
Tests with a time limit or a path rule, made to run directly on Windows (issue #96): Windows has no alarm signal, so the time is measured there instead, and a resolved path is compared exactly. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_firewall_paths.py`, `tests/test_firewall_shell.py`, `tests/test_llm_redirect.py`, `tests/test_shell_rules_redos.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_firewall_paths.py`, not `/work/tests/test_firewall_paths.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_firewall_paths.py
KIND: edit_file
old is lines 15-18 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
    action_identity,
)

W = TargetClass.WORKSPACE
`````

NEW:
`````text
    action_identity,
)

from .platform_helpers import WINDOWS

W = TargetClass.WORKSPACE
`````

## PAIR 2
FILE: tests/test_firewall_paths.py
KIND: edit_file
old is lines 75-76 at the base; the nearest definition above the change is `test_symlink_realpath_diverges_from_lexical_normalization` (line 63). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
    real = os.path.realpath(tmp_path / "link/../target.txt")
    assert real.endswith(os.path.join("nested", "target.txt"))
`````

NEW:
`````text
    real = os.path.realpath(tmp_path / "link/../target.txt")
    # Windows drops the ".." before it follows the link, so it never gets into nested/.
    followed = tmp_path / "target.txt" if WINDOWS else nested / "target.txt"
    assert real == os.path.realpath(followed)
`````

## PAIR 3
FILE: tests/test_firewall_shell.py
KIND: edit_file
old is lines 1156-1158 at the base; the nearest definition above the change is `test_command_readings_is_fast_on_long_inputs` (line 1133). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    "from dirtywork.firewall.shell import _as_bash_words, command_readings\n"
    "text = sys.argv[1]\n"
    "for call in (command_readings, _as_bash_words, lambda t: _as_bash_words(t, 'command'),\n"
`````

NEW:
`````text
    "from dirtywork.firewall.shell import _as_bash_words, command_readings\n"
    "text = sys.stdin.read()\n"
    "for call in (command_readings, _as_bash_words, lambda t: _as_bash_words(t, 'command'),\n"
`````

## PAIR 4
FILE: tests/test_firewall_shell.py
KIND: edit_file
old is lines 1167-1169 at the base; the nearest definition above the change is `test_here_document_shapes_are_fast` (line 1167). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
def test_here_document_shapes_are_fast(name: str):
    done = subprocess.run([sys.executable, "-c", _HEREDOC_SHAPE_CHILD, _HEREDOC_SHAPES[name]],
                          capture_output=True, text=True, timeout=20)
`````

NEW:
`````text
def test_here_document_shapes_are_fast(name: str):
    # On stdin: Windows cannot take a command line this long.
    done = subprocess.run([sys.executable, "-c", _HEREDOC_SHAPE_CHILD], input=_HEREDOC_SHAPES[name],
                          capture_output=True, text=True, timeout=20)
`````

## PAIR 5
FILE: tests/test_llm_redirect.py
KIND: edit_file
old is lines 115-116 at the base; the nearest definition above the change is `_go` (line 115). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
        def _go(self):
            self.send_response(302)
`````

NEW:
`````text
        def _go(self):
            # Read the request first: Windows breaks a connection that closes on unread data.
            self.rfile.read(int(self.headers.get("Content-Length") or 0))
            self.send_response(302)
`````

## PAIR 6
FILE: tests/test_shell_rules_redos.py
KIND: edit_file
old is lines 73-74 at the base; the nearest definition above the change is `_stop` (line 70). OLD has 2 lines, NEW has 6 lines.

OLD:
`````text
signal.signal(signal.SIGALRM, _stop)
worst = []
`````

NEW:
`````text
if hasattr(signal, "SIGALRM"):
    signal.signal(signal.SIGALRM, _stop)
    alarm = lambda seconds: signal.setitimer(signal.ITIMER_REAL, seconds)
else:  # Windows: only the timeout of the whole run stops a rule that never ends
    alarm = lambda seconds: None
worst = []
`````

## PAIR 7
FILE: tests/test_shell_rules_redos.py
KIND: edit_file
old is lines 78-80 at the base; the nearest definition above the change is `_stop` (line 70). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        start = time.perf_counter()
        signal.setitimer(signal.ITIMER_REAL, 10)
        try:
`````

NEW:
`````text
        start = time.perf_counter()
        alarm(10)
        try:
`````

## PAIR 8
FILE: tests/test_shell_rules_redos.py
KIND: edit_file
old is lines 84-86 at the base; the nearest definition above the change is `_stop` (line 70). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
            took = 10.0
        signal.setitimer(signal.ITIMER_REAL, 0)
        worst.append((took, table, index, name))
`````

NEW:
`````text
            took = 10.0
        alarm(0)
        worst.append((took, table, index, name))
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_firewall_paths.py tests/test_firewall_shell.py tests/test_llm_redirect.py tests/test_shell_rules_redos.py` (expect `816 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief escapes

``````text
Tests of control characters in terminal output, made to run directly on Windows (issue #96): Windows cannot store a line break or an escape character in a name, so there the tests use a name with U+009B, which Windows can store and which must be escaped too. The check that no raw control character is printed stays the same. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_runs_term_escapes.py`, `tests/test_term_output_escapes.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_runs_term_escapes.py`, not `/work/tests/test_runs_term_escapes.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_runs_term_escapes.py
KIND: edit_file
old is lines 9-11 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
from .fake_docker import no_docker

# ESC ] 52 (clipboard), ESC [ 2 J (clear screen), a bare CR, a C1 byte (CSI as 0x9b).
`````

NEW:
`````text
from .fake_docker import no_docker
from .platform_helpers import WINDOWS, storable

# ESC ] 52 (clipboard), ESC [ 2 J (clear screen), a bare CR, a C1 byte (CSI as 0x9b).
`````

## PAIR 2
FILE: tests/test_runs_term_escapes.py
KIND: edit_file
old is lines 48-54 at the base; the nearest definition above the change is `test_list_table_has_no_raw_control_bytes` (line 46). OLD has 7 lines, NEW has 8 lines.

OLD:
`````text
    _setup(tmp_path, monkeypatch, data={"branch": EVIL, "started": EVIL})
    (tmp_path / "runs" / ("s\x1b[2J" + "2")).mkdir()
    (tmp_path / "runs" / ("s\x1b[2J" + "2") / "run.json").write_text("{")
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    out = capsys.readouterr().out
    assert "\\x1b]52" in out and "s\\x1b[2J2" in out
    assert not RAW_CONTROL.search(out)
`````

NEW:
`````text
    _setup(tmp_path, monkeypatch, data={"branch": EVIL, "started": EVIL})
    folder = tmp_path / "runs" / storable("s\x1b[2J2")
    folder.mkdir()
    (folder / "run.json").write_text("{")
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    out = capsys.readouterr().out
    assert "\\x1b]52" in out and ("s\\x9b[2J2" if WINDOWS else "s\\x1b[2J2") in out
    assert not RAW_CONTROL.search(out)
`````

## PAIR 3
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 23-24 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from .fake_docker import no_docker
from .provider_doubles import DictProvider, patch_provider, text_body
`````

NEW:
`````text
from .fake_docker import no_docker
from .platform_helpers import WINDOWS, storable
from .provider_doubles import DictProvider, patch_provider, text_body
`````

## PAIR 4
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 34-37 at the base. OLD has 4 lines, NEW has 9 lines.

OLD:
`````text
WITH_NEWLINE = "x\n" + EVIL + "\ny"


def _assert_spelled(text):
`````

NEW:
`````text
WITH_NEWLINE = "x\n" + EVIL + "\ny"
NAME = storable(WITH_NEWLINE)     # the same, as a file or folder can have it
# What the terminal shows of NAME, for a message that holds no other hostile text.
NAME_SPELLED = ("\\x9b[31m", "\\x9b]52;c;ZXZpbA==\\x9b", "\\x9bd", "\\u202e") if WINDOWS else SPELLED
NAME_BEGINS = "x\\x9b" if WINDOWS else "x\\n"
FOLDER_SPELLED = ("a\\x9b" if WINDOWS else "a\\x1b") + "[31m\\u202eb"


def _assert_spelled(text):
`````

## PAIR 5
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 38-40 at the base; the nearest definition above the change is `_assert_spelled` (line 37). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    assert not RAW.search(text), repr(text)
    for part in SPELLED:
        assert part in text, (part, text)
`````

NEW:
`````text
    assert not RAW.search(text), repr(text)
    for part, of_name in zip(SPELLED, NAME_SPELLED):      # one and the same, except directly on Windows
        assert part in text or of_name in text, (part, text)
`````

## PAIR 6
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 174-176 at the base; the nearest definition above the change is `_docker_record` (line 170). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    run_dir.mkdir(parents=True)
    wt = tmp_path / worktree
    wt.mkdir(exist_ok=True)
`````

NEW:
`````text
    run_dir.mkdir(parents=True)
    wt = tmp_path / worktree.replace(WITH_NEWLINE, NAME)
    wt.mkdir(exist_ok=True)
`````

## PAIR 7
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 274-276 at the base; the nearest definition above the change is `test_runs_export_failure_names_the_earlier_content_on_one_line` (line 272). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
                         worktree=WITH_NEWLINE)
    runs.stash_dir_for(tmp_path / WITH_NEWLINE, "s1").mkdir()
    assert runs.cmd_export(args) == 1
`````

NEW:
`````text
                         worktree=WITH_NEWLINE)
    runs.stash_dir_for(tmp_path / NAME, "s1").mkdir()
    assert runs.cmd_export(args) == 1
`````

## PAIR 8
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 280-282 at the base; the nearest definition above the change is `_later_run` (line 280). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def _later_run(tmp_path, worktree, name):
    run_dir = tmp_path / "runs" / name
    run_dir.mkdir()
`````

NEW:
`````text
def _later_run(tmp_path, worktree, name):
    run_dir = tmp_path / "runs" / storable(name)
    run_dir.mkdir()
`````

## PAIR 9
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 289-290 at the base; the nearest definition above the change is `test_runs_export_names_a_later_run_on_one_line` (line 286). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    assert runs.cmd_export(args) == 2
    _assert_lines(capsys.readouterr().err, "error: run 'x\\n")
`````

NEW:
`````text
    assert runs.cmd_export(args) == 2
    _assert_lines(capsys.readouterr().err, "error: run '" + NAME_BEGINS)
`````

## PAIR 10
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 326-328 at the base; the nearest definition above the change is `test_a_stash_refusal_is_spelled_out_on_one_line` (line 325). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    worktree = _resumable(tmp_path, monkeypatch)
    runs.stash_dir_for(worktree, WITH_NEWLINE).mkdir()
    assert COMMANDS[command]("s1") == 2
`````

NEW:
`````text
    worktree = _resumable(tmp_path, monkeypatch)
    runs.stash_dir_for(worktree, NAME).mkdir()
    assert COMMANDS[command]("s1") == 2
`````

## PAIR 11
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 351-353 at the base; the nearest definition above the change is `test_the_stash_refusal_of_a_recorded_run_is_one_line` (line 350). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    worktree = _resumable(tmp_path, monkeypatch)
    runs.stash_dir_for(worktree, WITH_NEWLINE).mkdir()
    record = {"worktree": str(worktree), "started": "1", "volume": "v"}
`````

NEW:
`````text
    worktree = _resumable(tmp_path, monkeypatch)
    runs.stash_dir_for(worktree, NAME).mkdir()
    record = {"worktree": str(worktree), "started": "1", "volume": "v"}
`````

## PAIR 12
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 358-359 at the base; the nearest definition above the change is `test_the_stash_refusal_of_a_recorded_run_is_one_line` (line 350). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    _assert_lines(err, "error: pre-resume stash with earlier content of ")
    assert ("keep the one from the stash" if never_started else "Run `dirtywork runs export x\\n") in err
`````

NEW:
`````text
    _assert_lines(err, "error: pre-resume stash with earlier content of ")
    assert ("keep the one from the stash" if never_started else "Run `dirtywork runs export " + NAME_BEGINS) in err
`````

## PAIR 13
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 382-384 at the base; the nearest definition above the change is `test_the_kept_volume_note_is_spelled_out_on_one_line` (line 379). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    sandbox = RealDockerSandbox(DockerConfig(), run_dir=tmp_path)
    sandbox.volume, sandbox._slug, sandbox._worktree = "v", "s1", tmp_path / WITH_NEWLINE
    runs.stash_dir_for(sandbox._worktree, "s1").mkdir()
`````

NEW:
`````text
    sandbox = RealDockerSandbox(DockerConfig(), run_dir=tmp_path)
    sandbox.volume, sandbox._slug, sandbox._worktree = "v", "s1", tmp_path / NAME
    runs.stash_dir_for(sandbox._worktree, "s1").mkdir()
`````

## PAIR 14
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 420-423 at the base; the nearest definition above the change is `_clean_dead_run_without_volume` (line 419). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    """Files in the worktree, and a branch that --force would delete."""
    (tmp_path / WITH_NEWLINE).mkdir()
    (tmp_path / WITH_NEWLINE / "file.txt").write_text("work")
    monkeypatch.setattr(runs, "_branch_fate", lambda data, fate: ("delete", None))
`````

NEW:
`````text
    """Files in the worktree, and a branch that --force would delete."""
    (tmp_path / NAME).mkdir()
    (tmp_path / NAME / "file.txt").write_text("work")
    monkeypatch.setattr(runs, "_branch_fate", lambda data, fate: ("delete", None))
`````

## PAIR 15
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 449-451 at the base; the nearest definition above the change is `_clean_kept_volume` (line 445). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    if gone:
        (tmp_path / worktree).rmdir()
    return _clean()
`````

NEW:
`````text
    if gone:
        (tmp_path / worktree.replace(WITH_NEWLINE, NAME)).rmdir()
    return _clean()
`````

## PAIR 16
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 455-457 at the base; the nearest definition above the change is `_clean_all_folder_name` (line 454). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = tmp_path / "runs" / WITH_NEWLINE
    run_dir.mkdir(parents=True)
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = tmp_path / "runs" / NAME
    run_dir.mkdir(parents=True)
`````

## PAIR 17
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 468-470 at the base; the nearest definition above the change is `_clean_kept_stash` (line 467). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    _docker_record(tmp_path, monkeypatch, worktree=WITH_NEWLINE, sandbox="none", volume=None)
    runs.stash_dir_for(tmp_path / WITH_NEWLINE, "s1").mkdir()
    monkeypatch.setattr(runs, "_clean_worktree_and_branch", lambda *a: False)
`````

NEW:
`````text
    _docker_record(tmp_path, monkeypatch, worktree=WITH_NEWLINE, sandbox="none", volume=None)
    runs.stash_dir_for(tmp_path / NAME, "s1").mkdir()
    monkeypatch.setattr(runs, "_clean_worktree_and_branch", lambda *a: False)
`````

## PAIR 18
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 475-477 at the base; the nearest definition above the change is `_clean_occupied_kept_volume` (line 474). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    """A first run with files in its worktree, and a stash folder beside it."""
    worktree = tmp_path / WITH_NEWLINE
    worktree.mkdir()
`````

NEW:
`````text
    """A first run with files in its worktree, and a stash folder beside it."""
    worktree = tmp_path / NAME
    worktree.mkdir()
`````

## PAIR 19
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 483-485 at the base; the nearest definition above the change is `_clean_dead_run_with_stash` (line 483). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def _clean_dead_run_with_stash(tmp_path, monkeypatch):
    runs.stash_dir_for(tmp_path / WITH_NEWLINE, "s1").mkdir()
    _docker_record(tmp_path, monkeypatch, worktree=WITH_NEWLINE, status="running", host_pid=999999,
`````

NEW:
`````text
def _clean_dead_run_with_stash(tmp_path, monkeypatch):
    runs.stash_dir_for(tmp_path / NAME, "s1").mkdir()
    _docker_record(tmp_path, monkeypatch, worktree=WITH_NEWLINE, status="running", host_pid=999999,
`````

## PAIR 20
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 545-549 at the base; the nearest definition above the change is `_end` (line 539). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
    for folder in beside:
        (tmp_path / folder).mkdir()
    if gone:
        (tmp_path / WITH_NEWLINE).rmdir()
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
`````

NEW:
`````text
    for folder in beside:
        (tmp_path / folder.replace(WITH_NEWLINE, NAME)).mkdir()
    if gone:
        (tmp_path / NAME).rmdir()
    monkeypatch.setattr(review, "pid_alive", lambda pid: False)
`````

## PAIR 21
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 570-572 at the base; the nearest definition above the change is `_end` (line 539). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    "never started, with a stash": (
        {"events": [], "beside": [WITH_NEWLINE + ".pre-resume-s1"]}, 0, ENDED, "\\ny.pre-resume-s1"),
    "a field with a wrong type": (
`````

NEW:
`````text
    "never started, with a stash": (
        {"events": [], "beside": [WITH_NEWLINE + ".pre-resume-s1"]}, 0, ENDED,
        ("\\x9b" if WINDOWS else "\\n") + "y.pre-resume-s1"),
    "a field with a wrong type": (
`````

## PAIR 22
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 582-584 at the base; the nearest definition above the change is `_end` (line 539). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
                                                        "runs/" + WITH_NEWLINE + "/run.json"]}, 2,
        ["error: cannot end 'x\\n"], "invalid run slug"),
    "runs that cannot be listed": (
`````

NEW:
`````text
                                                        "runs/" + WITH_NEWLINE + "/run.json"]}, 2,
        ["error: cannot end '" + NAME_BEGINS], "invalid run slug"),
    "runs that cannot be listed": (
`````

## PAIR 23
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 868-870 at the base; the nearest definition above the change is `test_the_transcript_and_worktree_lines_are_one_line_each` (line 868). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def test_the_transcript_and_worktree_lines_are_one_line_each(tmp_path, monkeypatch, capsys):
    folder = tmp_path / WITH_NEWLINE
    folder.mkdir()
`````

NEW:
`````text
def test_the_transcript_and_worktree_lines_are_one_line_each(tmp_path, monkeypatch, capsys):
    folder = tmp_path / NAME
    folder.mkdir()
`````

## PAIR 24
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 959-961 at the base; the nearest definition above the change is `test_what_force_removes_is_named_on_the_line_that_asks_for_it` (line 958). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    # no line break: git's .git file cannot name a folder that has one
    folder = tmp_path / "a\x1b[31m\u202eb"
    folder.mkdir()
`````

NEW:
`````text
    # no line break: git's .git file cannot name a folder that has one
    folder = tmp_path / storable("a\x1b[31m\u202eb")
    folder.mkdir()
`````

## PAIR 25
FILE: tests/test_term_output_escapes.py
KIND: edit_file
old is lines 980-981 at the base; the nearest definition above the change is `test_what_force_removes_is_named_on_the_line_that_asks_for_it` (line 958). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    assert "it removes the worktree " in lines[0] and "look at it or move it first" in lines[0]
    assert lines[0].split("it removes")[1].count("a\\x1b[31m\\u202eb") == 2, out  # worktree and stash
`````

NEW:
`````text
    assert "it removes the worktree " in lines[0] and "look at it or move it first" in lines[0]
    assert lines[0].split("it removes")[1].count(FOLDER_SPELLED) == 2, out  # worktree and stash
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_runs_term_escapes.py tests/test_term_output_escapes.py` (expect `133 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief clean

``````text
Tests of `runs clean` and `runs export` texts, made to run directly on Windows (issue #96). Names that Windows cannot store are replaced there, and a check inside a callback, which was swallowed when it failed, now counts. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_clean_and_export_texts.py`, `tests/test_cleanup_window.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_clean_and_export_texts.py`, not `/work/tests/test_clean_and_export_texts.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 12-13 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.test_clean_keeps_unexported_volume import _args, _setup
`````

NEW:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args
from tests.platform_helpers import storable
from tests.test_clean_keeps_unexported_volume import _args, _setup
`````

## PAIR 2
FILE: tests/test_clean_and_export_texts.py
KIND: edit_file
old is lines 320-322 at the base; the nearest definition above the change is `test_stashes_are_found_beside_a_worktree_with_such_a_name` (line 320). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def test_stashes_are_found_beside_a_worktree_with_such_a_name(tmp_path, name, like):
    worktree = tmp_path / name
    stash = stash_dir_for(worktree, "s1")
`````

NEW:
`````text
def test_stashes_are_found_beside_a_worktree_with_such_a_name(tmp_path, name, like):
    worktree = tmp_path / storable(name)
    stash = stash_dir_for(worktree, "s1")
`````

## PAIR 3
FILE: tests/test_cleanup_window.py
KIND: edit_file
old is lines 22-24 at the base; the nearest definition above the change is `_during_volume_rm` (line 19). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")

    def at(argv, calls):
`````

NEW:
`````text
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    failed = []

    def at(argv, calls):
`````

## PAIR 4
FILE: tests/test_cleanup_window.py
KIND: edit_file
old is lines 26-33 at the base; the nearest definition above the change is `at` (line 24). OLD has 8 lines, NEW has 14 lines.

OLD:
`````text
            return None
        data = run_json(tmp_path)
        assert resume.pid_alive(data["host_pid"])
        act(data, tmp_path / "runs" / data["slug"])
        return Captured(1, b"Error: No such volume: x", False, False)

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at, export=export)
    return m.main(argv)
`````

NEW:
`````text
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
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_clean_and_export_texts.py tests/test_cleanup_window.py` (expect `45 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief procs

``````text
Tests of child processes and signals, made to run directly on Windows (issue #96): a fixture gives one test a SIGHUP where the system has none, a file that could not even be collected there can be collected now, and the timeout test now also fails when only the child is stopped and not its own child. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_procs.py`, `tests/test_signals_stderr.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_procs.py`, not `/work/tests/test_procs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_procs.py
KIND: edit_file
old is lines 16-18 at the base; the nearest definition above the change is `test_run_capped_returns_output_and_returncode` (line 16). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def test_run_capped_returns_output_and_returncode():
    result = run_capped(["bash", "-c", "echo hi; exit 3"], timeout=5)
    assert isinstance(result, Captured)
`````

NEW:
`````text
def test_run_capped_returns_output_and_returncode():
    result = run_capped([sys.executable, "-c", "print('hi'); raise SystemExit(3)"], timeout=5)
    assert isinstance(result, Captured)
`````

## PAIR 2
FILE: tests/test_procs.py
KIND: edit_file
old is lines 36-41 at the base; the nearest definition above the change is `test_run_capped_timeout_kills_group` (line 35). OLD has 6 lines, NEW has 4 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    start = time.monotonic()
    result = run_capped(
        ["bash", "-c", "(sleep 2 && touch /tmp/dirtywork_procs_survived) & wait"],
        timeout=1,
    )
    assert result.timed_out is True
`````

NEW:
`````text
    start = time.monotonic()
    grandchild = "import subprocess, sys; subprocess.run([sys.executable, '-c', 'import time; time.sleep(30)'])"
    result = run_capped([sys.executable, "-c", grandchild], timeout=1)
    assert result.timed_out is True
`````

## PAIR 3
FILE: tests/test_procs.py
KIND: edit_file
old is lines 52-56 at the base; the nearest definition above the change is `test_run_capped_respects_cwd_and_env` (line 52). OLD has 5 lines, NEW has 6 lines.

OLD:
`````text
def test_run_capped_respects_cwd_and_env():
    result = run_capped(["bash", "-c", "pwd && echo $MY_VAR"], timeout=5,
                         cwd="/tmp", env={"MY_VAR": "hello", "PATH": "/usr/bin:/bin"})
    assert b"/tmp" in result.output
    assert b"hello" in result.output
`````

NEW:
`````text
def test_run_capped_respects_cwd_and_env(tmp_path):
    code = "import os; print(os.getcwd()); print(os.environ['MY_VAR'])"
    result = run_capped([sys.executable, "-c", code], timeout=5,
                         cwd=str(tmp_path), env={**os.environ, "MY_VAR": "hello"})
    assert os.path.realpath(tmp_path).encode() in result.output
    assert b"hello" in result.output
`````

## PAIR 4
FILE: tests/test_procs.py
KIND: edit_file
old is lines 59-61 at the base; the nearest definition above the change is `test_run_capped_stdin_is_devnull_by_default` (line 59). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def test_run_capped_stdin_is_devnull_by_default():
    result = run_capped(["bash", "-c", "read x; echo got:$x"], timeout=5)
    assert result.output.strip() == b"got:"
`````

NEW:
`````text
def test_run_capped_stdin_is_devnull_by_default():
    result = run_capped([sys.executable, "-c", "import sys; print('got:' + sys.stdin.read())"], timeout=5)
    assert result.output.strip() == b"got:"
`````

## PAIR 5
FILE: tests/test_procs.py
KIND: edit_file
old is lines 163-164 at the base; the nearest definition above the change is `test_run_capped_leaves_the_gate_as_it_found_it` (line 163). OLD has 2 lines, NEW has 10 lines.

OLD:
`````text
def test_run_capped_leaves_the_gate_as_it_found_it(sentinel):
    import signal
`````

NEW:
`````text
@pytest.fixture
def sighup(monkeypatch):
    """`sentinel` catches SIGHUP as well. Windows has none: there SIGBREAK takes its place."""
    import signal
    if not hasattr(signal, "SIGHUP"):
        monkeypatch.setattr(signal, "SIGHUP", signal.SIGBREAK, raising=False)


def test_run_capped_leaves_the_gate_as_it_found_it(sighup, sentinel):
    import signal
`````

## PAIR 6
FILE: tests/test_signals_stderr.py
KIND: edit_file
old is lines 121-122 at the base; the nearest definition above the change is `test_the_wrapper_drops_text_for_a_dead_or_absent_stream` (line 115). OLD has 2 lines, NEW has 2 lines. The last line of NEW ends with exactly these 3 characters: `"])`.

OLD:
`````text
@pytest.mark.parametrize("exc", [RuntimeError("boom"), cancel.RunCancelled(signal.SIGHUP)],
                         ids=["runtimeerror", "runcancelled"])
`````

NEW:
`````text
@pytest.mark.parametrize("exc", [RuntimeError("boom"), cancel.RunCancelled(getattr(signal, "SIGHUP", signal.SIGTERM))],
                         ids=["runtimeerror", "runcancelled"])
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_procs.py tests/test_signals_stderr.py` (expect `41 passed, 2 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief home

``````text
Tests that use a home folder or exact line ends, made to run directly on Windows (issue #96): Windows takes the home folder from USERPROFILE and writes text files with CRLF, so these tests use `set_home` and `write_lf`. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_briefs.py`, `tests/test_contract.py`, `tests/test_dashboard.py`, `tests/test_export_lock_and_index.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_briefs.py`, not `/work/tests/test_briefs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 11-13 at the base. OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
from dirtywork.textfile import MAX_TEXT_CHARS

ALLOWED = {"model", "verify", "max_turns", "temperature", "branch_from"}
`````

NEW:
`````text
from dirtywork.textfile import MAX_TEXT_CHARS

from .platform_helpers import set_home

ALLOWED = {"model", "verify", "max_turns", "temperature", "branch_from"}
`````

## PAIR 2
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 46-48 at the base; the nearest definition above the change is `test_a_briefs_file_in_the_home_folder_finds_its_task_files` (line 45). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    # Quoted, or started by a program, no shell has replaced the ~.
    monkeypatch.setenv("HOME", str(tmp_path))
    _text(tmp_path, "t.md", "beside it")
`````

NEW:
`````text
    # Quoted, or started by a program, no shell has replaced the ~.
    set_home(monkeypatch, tmp_path)
    _text(tmp_path, "t.md", "beside it")
`````

## PAIR 3
FILE: tests/test_contract.py
KIND: edit_file
old is lines 13-16 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork.workspace import load_repo_context


def test_contract_prints_packaged_reference_verbatim(capsys):
`````

NEW:
`````text
from dirtywork.workspace import load_repo_context

from .platform_helpers import set_home, write_lf


def test_contract_prints_packaged_reference_verbatim(capsys):
`````

## PAIR 4
FILE: tests/test_contract.py
KIND: edit_file
old is lines 101-103 at the base; the nearest definition above the change is `home` (line 101). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
def home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    return tmp_path
`````

NEW:
`````text
def home(tmp_path, monkeypatch):
    set_home(monkeypatch, tmp_path)
    return tmp_path
`````

## PAIR 5
FILE: tests/test_contract.py
KIND: edit_file
old is lines 158-160 at the base; the nearest definition above the change is `test_init_updates_older_stamped_copy` (line 156). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"])`.

OLD:
`````text
    path.parent.mkdir(parents=True)
    path.write_text(contract.render_skill("0.0.1"), encoding="utf-8")
    rc = m.main(["init"])
`````

NEW:
`````text
    path.parent.mkdir(parents=True)
    write_lf(path, contract.render_skill("0.0.1"))
    rc = m.main(["init"])
`````

## PAIR 6
FILE: tests/test_contract.py
KIND: edit_file
old is lines 169-171 at the base; the nearest definition above the change is `test_init_skips_locally_modified_without_force` (line 166). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    edited = path.read_text(encoding="utf-8") + "\nMy own rule.\n"
    path.write_text(edited, encoding="utf-8")
    capsys.readouterr()
`````

NEW:
`````text
    edited = path.read_text(encoding="utf-8") + "\nMy own rule.\n"
    write_lf(path, edited)
    capsys.readouterr()
`````

## PAIR 7
FILE: tests/test_contract.py
KIND: edit_file
old is lines 180-182 at the base; the nearest definition above the change is `test_init_force_overwrites_modified` (line 178). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    path = _user_skill(home)
    path.write_text(path.read_text(encoding="utf-8") + "\nMy own rule.\n", encoding="utf-8")
    capsys.readouterr()
`````

NEW:
`````text
    path = _user_skill(home)
    write_lf(path, path.read_text(encoding="utf-8") + "\nMy own rule.\n")
    capsys.readouterr()
`````

## PAIR 8
FILE: tests/test_contract.py
KIND: edit_file
old is lines 232-234 at the base; the nearest definition above the change is `test_init_detects_edited_frontmatter` (line 226). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"])`.

OLD:
`````text
    assert edited != old
    path.write_text(edited, encoding="utf-8")
    rc = m.main(["init"])
`````

NEW:
`````text
    assert edited != old
    write_lf(path, edited)
    rc = m.main(["init"])
`````

## PAIR 9
FILE: tests/test_contract.py
KIND: edit_file
old is lines 267-269 at the base; the nearest definition above the change is `test_init_same_version_template_change_updates` (line 259). OLD has 3 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"])`.

OLD:
`````text
    stamp = f"<!-- dirtywork-skill v{__version__} sha256:{contract._digest(head + changed_body)} -->\n"
    path.write_text(head + stamp + changed_body, encoding="utf-8")
    rc = m.main(["init"])
`````

NEW:
`````text
    stamp = f"<!-- dirtywork-skill v{__version__} sha256:{contract._digest(head + changed_body)} -->\n"
    write_lf(path, head + stamp + changed_body)
    rc = m.main(["init"])
`````

## PAIR 10
FILE: tests/test_dashboard.py
KIND: edit_file
old is lines 9-12 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork.dashboard_data import RunStore


NOW = datetime(2026, 10, 18, 12, 0, tzinfo=timezone.utc)
`````

NEW:
`````text
from dirtywork.dashboard_data import RunStore

from .platform_helpers import needs_fifo


NOW = datetime(2026, 10, 18, 12, 0, tzinfo=timezone.utc)
`````

## PAIR 11
FILE: tests/test_dashboard.py
KIND: edit_file
old is lines 533-534 at the base; the nearest definition above the change is `test_invalid_live_capture_is_explicitly_unavailable` (line 525). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
@pytest.mark.parametrize('kind', ['symlink', 'fifo', 'large_record', 'large_patch'])
def test_live_capture_refuses_unsafe_files_and_bounds_record_and_patch(tmp_path, kind):
`````

NEW:
`````text
@pytest.mark.parametrize('kind', ['symlink', pytest.param('fifo', marks=needs_fifo),
                                  'large_record', 'large_patch'])
def test_live_capture_refuses_unsafe_files_and_bounds_record_and_patch(tmp_path, kind):
`````

## PAIR 12
FILE: tests/test_export_lock_and_index.py
KIND: edit_file
old is lines 14-15 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args, export
from tests.test_runs import FakeCaptured, _docker_run_json, _empty_worktree, _export_args, repo  # noqa: F401
`````

NEW:
`````text
from dirtywork.sandbox import RunArtifacts, docker_args, export
from tests.platform_helpers import write_lf
from tests.test_runs import FakeCaptured, _docker_run_json, _empty_worktree, _export_args, repo  # noqa: F401
`````

## PAIR 13
FILE: tests/test_export_lock_and_index.py
KIND: edit_file
old is lines 152-155 at the base; the nearest definition above the change is `test_cmd_export_leaves_a_correct_git_index_in_a_real_worktree` (line 149). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    _git(real, "init", "-q", "-b", "main")
    (real / "a.txt").write_text("one\n")
    (real / "b.txt").write_text("two\n")
    _git(real, "add", "-A")
`````

NEW:
`````text
    _git(real, "init", "-q", "-b", "main")
    write_lf(real / "a.txt", "one\n")
    write_lf(real / "b.txt", "two\n")
    _git(real, "add", "-A")
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_briefs.py tests/test_contract.py tests/test_dashboard.py tests/test_export_lock_and_index.py` (expect `178 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief paths

``````text
Tests of folders, file modes and Docker paths, made to run directly on Windows (issue #96): Windows writes paths with backslashes and a drive, has no user ids and no POSIX file modes. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_batch_name.py`, `tests/test_docker_args.py`, `tests/test_docker_cli.py`, `tests/test_rundir.py`, `tests/test_transcript.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_batch_name.py`, not `/work/tests/test_batch_name.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_batch_name.py
KIND: edit_file
old is lines 5-6 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
import json
from pathlib import Path
`````

NEW:
`````text
import json
import os
from pathlib import Path
`````

## PAIR 2
FILE: tests/test_batch_name.py
KIND: edit_file
old is lines 156-158 at the base; the nearest definition above the change is `listed` (line 153). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    assert [row["slug"] for row in json.loads(listed("b1").out)] == ["one"]
    said = "no runs found for /a in batch 'no\\x1b[2J'\n"
    assert listed("no\x1b[2J", as_json=False).out == said
`````

NEW:
`````text
    assert [row["slug"] for row in json.loads(listed("b1").out)] == ["one"]
    said = f"no runs found for {os.path.realpath('/a')} in batch 'no\\x1b[2J'\n"
    assert listed("no\x1b[2J", as_json=False).out == said
`````

## PAIR 3
FILE: tests/test_docker_args.py
KIND: edit_file
old is lines 96-99 at the base; the nearest definition above the change is `test_worker_create_argv_exact` (line 94). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    image_ref = "dirtywork/worker@sha256:" + "a" * 64
    argv = worker_create_argv(cfg, "abc123", image_ref, 501, 20,
                               Path("/Users/x/repo/.git/objects"),
                               repo_label="deadbeef" * 8)
`````

NEW:
`````text
    image_ref = "dirtywork/worker@sha256:" + "a" * 64
    objects = Path("/Users/x/repo/.git/objects")
    argv = worker_create_argv(cfg, "abc123", image_ref, 501, 20,
                               objects,
                               repo_label="deadbeef" * 8)
`````

## PAIR 4
FILE: tests/test_docker_args.py
KIND: edit_file
old is lines 112-114 at the base; the nearest definition above the change is `test_worker_create_argv_exact` (line 94). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        "--mount", "type=volume,src=dw-abc123-work,dst=/work",
        "--mount", "type=bind,src=/Users/x/repo/.git/objects,dst=/repo.git/objects,readonly",
        "-e", "HOME=/home/worker",
`````

NEW:
`````text
        "--mount", "type=volume,src=dw-abc123-work,dst=/work",
        "--mount", f"type=bind,src={objects},dst=/repo.git/objects,readonly",
        "-e", "HOME=/home/worker",
`````

## PAIR 5
FILE: tests/test_docker_args.py
KIND: edit_file
old is lines 154-157 at the base; the nearest definition above the change is `test_export_create_argv_exact` (line 152). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    image_ref = "dirtywork/worker@sha256:" + "a" * 64
    argv = export_create_argv(cfg, "abc123", image_ref, 501, 20,
                               Path("/repo/.git/objects"), repo_label="deadbeef")
    assert argv == [
`````

NEW:
`````text
    image_ref = "dirtywork/worker@sha256:" + "a" * 64
    objects = Path("/repo/.git/objects")
    argv = export_create_argv(cfg, "abc123", image_ref, 501, 20,
                               objects, repo_label="deadbeef")
    assert argv == [
`````

## PAIR 6
FILE: tests/test_docker_args.py
KIND: edit_file
old is lines 169-171 at the base; the nearest definition above the change is `test_export_create_argv_exact` (line 152). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
        "--mount", "type=volume,src=dw-abc123-work,dst=/work,readonly",
        "--mount", "type=bind,src=/repo/.git/objects,dst=/repo.git/objects,readonly",
        "-e", "GIT_DIR=/gitdir",
`````

NEW:
`````text
        "--mount", "type=volume,src=dw-abc123-work,dst=/work,readonly",
        "--mount", f"type=bind,src={objects},dst=/repo.git/objects,readonly",
        "-e", "GIT_DIR=/gitdir",
`````

## PAIR 7
FILE: tests/test_docker_cli.py
KIND: edit_file
old is lines 4-6 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
from pathlib import Path

import pytest
`````

NEW:
`````text
from pathlib import Path
from types import SimpleNamespace

import pytest
`````

## PAIR 8
FILE: tests/test_docker_cli.py
KIND: edit_file
old is lines 303-304 at the base; the nearest definition above the change is `test_docker_storage_paths_darwin_uses_home` (line 302). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"))`.

OLD:
`````text
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "darwin")
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.os.name", "posix")
`````

NEW:
`````text
    monkeypatch.setattr("dirtywork.sandbox.docker_cli.sys.platform", "darwin")
    # Only the module's `os`: with os.name itself changed, Path.home() fails on Windows.
    monkeypatch.setattr(docker_cli, "os", SimpleNamespace(name="posix"))
`````

## PAIR 9
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 13-16 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
                              export_lock)


def test_ensure_runs_dir_creates_0700_dirs(tmp_path: Path):
`````

NEW:
`````text
                              export_lock)

from .platform_helpers import assert_mode, needs_uid


def test_ensure_runs_dir_creates_0700_dirs(tmp_path: Path):
`````

## PAIR 10
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 24-26 at the base; the nearest definition above the change is `test_ensure_runs_dir_creates_0700_dirs` (line 16). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    assert result == runs
    assert stat.S_IMODE((home / ".dirtywork").stat().st_mode) == 0o700
    assert stat.S_IMODE(runs.stat().st_mode) == 0o700
`````

NEW:
`````text
    assert result == runs
    assert_mode(home / ".dirtywork", 0o700)
    assert_mode(runs, 0o700)
`````

## PAIR 11
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 45-48 at the base; the nearest definition above the change is `test_ensure_runs_dir_symlink_raises` (line 37). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        ensure_runs_dir(home / ".dirtywork" / "runs")


def test_ensure_runs_dir_wrong_owner_raises(tmp_path: Path, monkeypatch):
`````

NEW:
`````text
        ensure_runs_dir(home / ".dirtywork" / "runs")


@needs_uid
def test_ensure_runs_dir_wrong_owner_raises(tmp_path: Path, monkeypatch):
`````

## PAIR 12
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 59-60 at the base; the nearest definition above the change is `test_ensure_runs_dir_wrong_owner_raises` (line 48). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
@pytest.mark.skipif(not hasattr(os, "getuid"), reason="POSIX only")
def test_ensure_runs_dir_tightens_loose_perms(tmp_path: Path):
`````

NEW:
`````text
@needs_uid
def test_ensure_runs_dir_tightens_loose_perms(tmp_path: Path):
`````

## PAIR 13
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 81-83 at the base; the nearest definition above the change is `test_ensure_bench_dir_creates_0700_dirs` (line 76). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    assert result == bench
    assert stat.S_IMODE((home / ".dirtywork").stat().st_mode) == 0o700
    assert stat.S_IMODE(bench.stat().st_mode) == 0o700
`````

NEW:
`````text
    assert result == bench
    assert_mode(home / ".dirtywork", 0o700)
    assert_mode(bench, 0o700)
`````

## PAIR 14
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 98-99 at the base; the nearest definition above the change is `test_create_run_dir` (line 94). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    assert run_dir == runs / "some-slug"
    assert stat.S_IMODE(run_dir.stat().st_mode) == 0o700
`````

NEW:
`````text
    assert run_dir == runs / "some-slug"
    assert_mode(run_dir, 0o700)
`````

## PAIR 15
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 125-127 at the base; the nearest definition above the change is `test_write_run_json_creates_file_mode_0600` (line 120). OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    assert p.exists()
    mode = stat.S_IMODE(os.stat(p).st_mode)
    assert mode == 0o600
`````

NEW:
`````text
    assert p.exists()
    assert_mode(p, 0o600)
`````

## PAIR 16
FILE: tests/test_transcript.py
KIND: edit_file
old is lines 8-11 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork.transcript import Transcript


def test_writes_jsonl_events_with_ts(tmp_path: Path):
`````

NEW:
`````text
from dirtywork.transcript import Transcript

from .platform_helpers import assert_mode


def test_writes_jsonl_events_with_ts(tmp_path: Path):
`````

## PAIR 17
FILE: tests/test_transcript.py
KIND: edit_file
old is lines 233-238 at the base; the nearest definition above the change is `test_file_mode_is_0600` (line 233). OLD has 6 lines, NEW has 5 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def test_file_mode_is_0600(tmp_path: Path):
    import stat
    path = tmp_path / "transcript.jsonl"
    t = Transcript(path)
    t.close()
    assert stat.S_IMODE(path.stat().st_mode) == 0o600
`````

NEW:
`````text
def test_file_mode_is_0600(tmp_path: Path):
    path = tmp_path / "transcript.jsonl"
    t = Transcript(path)
    t.close()
    assert_mode(path, 0o600)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_batch_name.py tests/test_docker_args.py tests/test_docker_cli.py tests/test_rundir.py tests/test_transcript.py` (expect `133 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief export

``````text
Tests of the export, the soak tools and the Docker sandbox, made to run directly on Windows (issue #96). A few cases are skipped there with a named reason, because Windows has no such thing or because of a known limit. Keep the code DRY and SOLID: `tests/platform_helpers.py` is the one place for the shared helpers, and it stays as it is. No file under `dirtywork/` changes. On Linux and macOS every test checks what it checked before.

Touch ONLY these files: `tests/test_docker_sandbox.py`, `tests/test_export_validator.py`, `tests/test_soak_tools.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_docker_sandbox.py`, not `/work/tests/test_docker_sandbox.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is lines 18-20 at the base. OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
from tests.docker_fakes import FakeDocker, FakePopen, _fail, _ok, _rc

DockerError = docker_cli.DockerError
`````

NEW:
`````text
from tests.docker_fakes import FakeDocker, FakePopen, _fail, _ok, _rc
from tests.platform_helpers import known_windows_limit, read_events, write_lf

DockerError = docker_cli.DockerError
`````

## PAIR 2
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is line 2026 at the base; the nearest definition above the change is `test_apply_edits_matches_the_host_text_for_success_and_every_refusal` (line 2026). OLD has 1 line, NEW has 12 lines.

OLD:
`````text
def test_apply_edits_matches_the_host_text_for_success_and_every_refusal(started, tmp_path):
`````

NEW:
`````text
@pytest.mark.parametrize("content,edits", [
    # The success replaces an existing file on the host, a known limit on Windows.
    pytest.param("one\ntwo\n", [{"old": "one", "new": "1"}, {"old": "two", "new": "2"}],
                 marks=known_windows_limit),
    ("one\ntwo\n", [{"old": "one", "new": "1"}, {"old": "nope", "new": "x"}]),
    ("one\ntwo\n", [{"old": "", "new": "x"}]),
    ("aa\naa\n", [{"old": "aa", "new": "b"}]),
    ("one\ntwo\n", [{"old": "one"}]),           # missing "new" (host+docker parity, M6)
    ("one\ntwo\n", ["one"]),                     # not a dict at all
    ("one\ntwo\n", [{"old": "one", "new": 2}]),  # "new" not a string
])
def test_apply_edits_matches_the_host_text_for_success_and_every_refusal(started, tmp_path, content, edits):
`````

## PAIR 3
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is lines 2031-2046 at the base; the nearest definition above the change is `test_apply_edits_matches_the_host_text_for_success_and_every_refusal` (line 2026). OLD has 16 lines, NEW has 6 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    wt.mkdir()
    cases = [
        ("one\ntwo\n", [{"old": "one", "new": "1"}, {"old": "two", "new": "2"}]),
        ("one\ntwo\n", [{"old": "one", "new": "1"}, {"old": "nope", "new": "x"}]),
        ("one\ntwo\n", [{"old": "", "new": "x"}]),
        ("aa\naa\n", [{"old": "aa", "new": "b"}]),
        ("one\ntwo\n", [{"old": "one"}]),           # missing "new" (host+docker parity, M6)
        ("one\ntwo\n", ["one"]),                     # not a dict at all
        ("one\ntwo\n", [{"old": "one", "new": 2}]),  # "new" not a string
    ]
    for content, edits in cases:
        (wt / "f.txt").write_text(content)
        host_out = tools.apply_edits(wt, "f.txt", edits)
        fake.script(["exec"], [_ok(content.encode("utf-8")), _ok()])
        docker_out = sb.apply_edits("f.txt", edits)
        assert docker_out == host_out
`````

NEW:
`````text
    wt.mkdir()
    write_lf(wt / "f.txt", content)
    host_out = tools.apply_edits(wt, "f.txt", edits)
    fake.script(["exec"], [_ok(content.encode("utf-8")), _ok()])
    docker_out = sb.apply_edits("f.txt", edits)
    assert docker_out == host_out
`````

## PAIR 4
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is lines 2374-2375 at the base; the nearest definition above the change is `_events` (line 2373). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    transcript.close()
    return [json.loads(l) for l in (run_dir / "transcript.jsonl").read_text().splitlines()]
`````

NEW:
`````text
    transcript.close()
    return read_events(run_dir / "transcript.jsonl")
`````

## PAIR 5
FILE: tests/test_export_validator.py
KIND: edit_file
old is lines 3-5 at the base. OLD has 3 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import io
import stat as st
import tarfile
`````

NEW:
`````text
import io
import tarfile
`````

## PAIR 6
FILE: tests/test_export_validator.py
KIND: edit_file
old is lines 11-14 at the base. OLD has 4 lines, NEW has 6 lines.

OLD:
`````text
from dirtywork.sandbox.export import ExportError, ExportReport, extract_validated


def _make_tar(entries: list) -> io.BytesIO:
`````

NEW:
`````text
from dirtywork.sandbox.export import ExportError, ExportReport, extract_validated

from .platform_helpers import WINDOWS, assert_mode, known_windows_limit


def _make_tar(entries: list) -> io.BytesIO:
`````

## PAIR 7
FILE: tests/test_export_validator.py
KIND: edit_file
old is lines 89-92 at the base; the nearest definition above the change is `test_extract_validated_normal_files_and_dirs` (line 79). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert report.escaping_symlinks == []


def test_extract_validated_reports_escaping_absolute_symlink(empty_worktree):
`````

NEW:
`````text
    assert report.escaping_symlinks == []


@known_windows_limit
def test_extract_validated_reports_escaping_absolute_symlink(empty_worktree):
`````

## PAIR 8
FILE: tests/test_export_validator.py
KIND: edit_file
old is lines 96-99 at the base; the nearest definition above the change is `test_extract_validated_reports_escaping_absolute_symlink` (line 92). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert "esc" in report.escaping_symlinks


def test_extract_validated_reports_escaping_relative_symlink(empty_worktree):
`````

NEW:
`````text
    assert "esc" in report.escaping_symlinks


@known_windows_limit
def test_extract_validated_reports_escaping_relative_symlink(empty_worktree):
`````

## PAIR 9
FILE: tests/test_export_validator.py
KIND: edit_file
old is lines 129-131 at the base; the nearest definition above the change is `test_extract_validated_refuses_write_through_earlier_symlink` (line 125). OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
    ])
    with pytest.raises(ExportError, match="escapes"):
        extract_validated(stream, empty_worktree, max_files=100, max_bytes=1_000_000)
`````

NEW:
`````text
    ])
    # Windows gets the link as a plain file, so the folder of that name cannot be made.
    refusal = r"export extraction failed: \[WinError 183\]" if WINDOWS else "escapes"
    with pytest.raises(ExportError, match=refusal):
        extract_validated(stream, empty_worktree, max_files=100, max_bytes=1_000_000)
`````

## PAIR 10
FILE: tests/test_export_validator.py
KIND: edit_file
old is lines 223-226 at the base; the nearest definition above the change is `test_extract_validated_normalizes_modes` (line 217). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
    extract_validated(stream, empty_worktree, max_files=100, max_bytes=1_000_000)
    assert st.S_IMODE((empty_worktree / "dir1").stat().st_mode) == 0o755
    assert st.S_IMODE((empty_worktree / "plain.txt").stat().st_mode) == 0o644
    assert st.S_IMODE((empty_worktree / "script.sh").stat().st_mode) == 0o755
`````

NEW:
`````text
    extract_validated(stream, empty_worktree, max_files=100, max_bytes=1_000_000)
    assert_mode(empty_worktree / "dir1", 0o755)
    assert_mode(empty_worktree / "plain.txt", 0o644)
    assert_mode(empty_worktree / "script.sh", 0o755)
`````

## PAIR 11
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 17-18 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from .markers import TOOL_CALLS
from .tool_scripts import load_tool
`````

NEW:
`````text
from .markers import TOOL_CALLS
from .platform_helpers import known_windows_limit
from .tool_scripts import load_tool
`````

## PAIR 12
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 803-805 at the base; the nearest definition above the change is `test_dry_run_reports_mutual_exclusion_error_inline` (line 788). OLD has 3 lines, NEW has 4 lines.

OLD:
`````text
# --------------------------------------------------------------------------

def test_run_one_cleans_up_staged_repo_dir_on_keyboard_interrupt(driver, bench_task_dir, monkeypatch):
`````

NEW:
`````text
# --------------------------------------------------------------------------

@known_windows_limit
def test_run_one_cleans_up_staged_repo_dir_on_keyboard_interrupt(driver, bench_task_dir, monkeypatch):
`````

## PAIR 13
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 828-831 at the base; the nearest definition above the change is `boom` (line 818). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
    assert not staged["dir"].exists()      # ...but was cleaned up despite the interrupt


def test_run_one_cleans_up_staged_repo_dir_on_ordinary_exception(driver, bench_task_dir, monkeypatch):
`````

NEW:
`````text
    assert not staged["dir"].exists()      # ...but was cleaned up despite the interrupt


@known_windows_limit
def test_run_one_cleans_up_staged_repo_dir_on_ordinary_exception(driver, bench_task_dir, monkeypatch):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 4 tests/test_docker_sandbox.py tests/test_export_validator.py tests/test_soak_tools.py` (expect `290 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief briefs

``````text
One test of the briefs of a batch, skipped directly on Windows like its neighbour (issue #96): it reads a task file named in a JSON list, only `dirtywork batch` does that, and that command is refused there. Both tests share one skip mark. Keep the code DRY and SOLID. No file under `dirtywork/` changes. On Linux and macOS every test runs and checks what it checked before.

Touch ONLY these files: `tests/test_briefs.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_briefs.py`, not `/work/tests/test_briefs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 16-19 at the base. OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
KNOWN = ALLOWED | {"sandbox"}


def _json(tmp_path, data) -> list:
`````

NEW:
`````text
KNOWN = ALLOWED | {"sandbox"}
refused_on_windows = pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")


def _json(tmp_path, data) -> list:
`````

## PAIR 2
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 37-38 at the base; the nearest definition above the change is `_problem` (line 31). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
@pytest.mark.skipif(os.name == "nt", reason="batch is refused on Windows")
def test_a_json_list_in_its_order(tmp_path):
`````

NEW:
`````text
@refused_on_windows
def test_a_json_list_in_its_order(tmp_path):
`````

## PAIR 3
FILE: tests/test_briefs.py
KIND: edit_file
old is lines 44-47 at the base; the nearest definition above the change is `test_a_json_list_in_its_order` (line 38). OLD has 4 lines, NEW has 5 lines.

OLD:
`````text
        Brief(2, "two\n", {})], [])


def test_a_briefs_file_in_the_home_folder_finds_its_task_files(tmp_path, monkeypatch):
`````

NEW:
`````text
        Brief(2, "two\n", {})], [])


@refused_on_windows
def test_a_briefs_file_in_the_home_folder_finds_its_task_files(tmp_path, monkeypatch):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_briefs.py` (expect `35 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
