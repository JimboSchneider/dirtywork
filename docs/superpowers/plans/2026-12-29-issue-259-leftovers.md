# The leftovers of issue #259: plan

**Goal:** close the three gaps that Grok Build ran into while it drove dirtywork. They are in the comment on issue #259, and they are the same for every agent.

| Gap | Change |
| --- | --- |
| `runs list` has no filter by repository | `dirtywork runs list --repo PATH`; the JSON list names each run's `repo` |
| `run.json` does not hold the reasoning effort | `run.json` records `reasoning_effort`; `runs show` prints it, also as Markdown |
| How a verdict, `resume` and `--branch-from @<slug>` work together is nowhere in one place | One section of the skill, with a table. The contract points to it at the top |

It also settles the last open point of the issue: the contract is about 50 KB and some terminal tools cut long output, so the skill now says to write it to a file and search that.

**Decisions**

- The filter compares folders, not text, so a link or other letter case finds the same runs. A deleted repository keeps its runs and is found by its path.
- With `--repo`, a run whose `run.json` cannot be read is left out, because nobody can tell whose it is. Without it, nothing changes.
- A path without runs says `no runs found for <path>`, with `--json` on stderr, so that a wrong path does not look like a repository without runs. A subfolder or a linked worktree is a path of its own, as in `run --repo`.
- The skill has the reader check first that the work arrived. A run that ended `max_turns` or `timeout` keeps that status when its export failed too, and cleaning it with `--force` would delete the only copy.
- `resume` still does not take over the reasoning effort. `docs/operating.md` says so, like for `--temperature`. The skill now says to repeat it.
- The text about verdict and resume is in the skill and not in the contract, because an agent reads the skill first and whole.

**Not part of this:** filters for other `runs` commands, a repository column in the table, and issue #110 (batch), which adds a filter by batch to the same command afterwards.

Two briefs, run by the released dirtywork 0.15.1 with a local model. H2 came out of the review of H1. Each result must equal a tested reference byte for byte. The documentation and these records are written by Claude.

## Brief H1

``````text
Two small gaps in how dirtywork reports its runs. First, `dirtywork runs list --repo PATH` shows only the runs of one repository; `runs list --json` also names each run's `repo`. Two spellings of one folder (a link, other letter case) are the same repository, and a repository that was deleted keeps its runs. A run whose `run.json` cannot be read is left out when `--repo` is given. Second, `run.json` records `reasoning_effort`, and `runs show` prints it, also as Markdown. The tests are part of the change. Keep the code DRY and SOLID: one helper compares the folders, and nothing else is added.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/runs.py`, `tests/test_main.py`, `tests/test_runs.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 547-548 at the base; the nearest definition above the change is `_write_run_json_start` (line 532). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
        "max_tokens": getattr(args, "max_tokens", DEFAULT_MAX_TOKENS),
        "branch_from_run": ctx.branch_from_run,
`````

NEW:
`````text
        "max_tokens": getattr(args, "max_tokens", DEFAULT_MAX_TOKENS),
        "reasoning_effort": args.reasoning_effort,
        "branch_from_run": ctx.branch_from_run,
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1200-1202 at the base; the nearest definition above the change is `_add_runs_parsers` (line 1193). OLD has 3 lines, NEW has 5 lines.

OLD:
`````text
    list_p.add_argument("--json", action="store_true", help="machine-readable output")

    show_p = runs_sub.add_parser("show", help="show one run's summary, run.json and timeline")
`````

NEW:
`````text
    list_p.add_argument("--json", action="store_true", help="machine-readable output")
    list_p.add_argument("--repo", default=None, metavar="PATH",
                        help="only the runs of the repository at PATH")

    show_p = runs_sub.add_parser("show", help="show one run's summary, run.json and timeline")
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 40-42 at the base. OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
SHOW_FIELDS = ("slug", "status", "sandbox", "task", "model", "provider",
               "context_window", "turns",
               "resumed_from", "resumed_by", "branch", "worktree", "started", "ended",
`````

NEW:
`````text
SHOW_FIELDS = ("slug", "status", "sandbox", "task", "model", "provider",
               "context_window", "reasoning_effort", "turns",
               "resumed_from", "resumed_by", "branch", "worktree", "started", "ended",
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 158-159 at the base; the nearest definition above the change is `cmd_list` (line 158). OLD has 2 lines, NEW has 15 lines.

OLD:
`````text
def cmd_list(args) -> int:
    containers, volumes = _docker_state()
`````

NEW:
`````text
def _same_repo(recorded, wanted: str) -> bool:
    """Whether a run's `repo` is the folder `wanted`, also through a link or in other letter case."""
    if not isinstance(recorded, str):
        return False
    try:
        return os.path.samefile(recorded, wanted)
    except (OSError, ValueError):
        return recorded == wanted       # the folder is gone, its runs are not


def cmd_list(args) -> int:
    wanted = getattr(args, "repo", None)
    if wanted is not None:
        wanted = os.path.realpath(os.path.expanduser(wanted))
    containers, volumes = _docker_state()
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 167-171 at the base; the nearest definition above the change is `cmd_list` (line 158). OLD has 5 lines, NEW has 8 lines.

OLD:
`````text
        except (OSError, ValueError) as e:
            rows.append({"slug": slug, "status": "?", "activity_state": "unknown", "started": "?", "resumed": "?",
                         "branch": "?", "worktree": "?", "container": "?", "volume": "?",
                         "error": f"unreadable run.json: {e}"})
            continue
`````

NEW:
`````text
        except (OSError, ValueError) as e:
            if wanted is None:      # whose run this was cannot be read either
                rows.append({"slug": slug, "status": "?", "activity_state": "unknown", "started": "?",
                             "resumed": "?", "repo": None, "branch": "?", "worktree": "?",
                             "container": "?", "volume": "?", "error": f"unreadable run.json: {e}"})
            continue
        if wanted is not None and not _same_repo(data.get("repo"), wanted):
            continue
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 183-184 at the base; the nearest definition above the change is `cmd_list` (line 158). OLD has 2 lines, NEW has 3 lines. The last line of NEW ends with exactly these 3 characters: `"),`.

OLD:
`````text
            "resumed_by": data.get("resumed_by"),
            "branch": data.get("branch", "?"),
`````

NEW:
`````text
            "resumed_by": data.get("resumed_by"),
            "repo": data.get("repo"),
            "branch": data.get("branch", "?"),
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 192-194 at the base; the nearest definition above the change is `cmd_list` (line 158). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    if not rows:
        print("no runs found")
        return 0
`````

NEW:
`````text
    if not rows:
        print("no runs found" + (f" for {_safe_line(wanted)}" if wanted else ""))
        return 0
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 337-340 at the base; the nearest definition above the change is `_timeline_line` (line 303). OLD has 4 lines, NEW has 4 lines.

OLD:
`````text
MD_HEADER_FIELDS = ("status", "task", "model", "provider", "context_window", "sandbox",
                    "turns", "base_commit", "branch", "worktree", "resumed_from",
                    "resumed_by")
MD_VERDICT_FIELDS = ("verdict", "note")
`````

NEW:
`````text
MD_HEADER_FIELDS = ("status", "task", "model", "provider", "context_window",
                    "reasoning_effort", "sandbox", "turns", "base_commit", "branch",
                    "worktree", "resumed_from", "resumed_by")
MD_VERDICT_FIELDS = ("verdict", "note")
`````

## PAIR 9
FILE: tests/test_main.py
KIND: edit_file
old is lines 1274-1275 at the base; the nearest definition above the change is `test_run_start_records_reasoning_effort` (line 1274). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
def test_run_start_records_reasoning_effort(tmp_path, monkeypatch):
    import subprocess
`````

NEW:
`````text
@pytest.mark.parametrize("flag, recorded", [([], None), (["--reasoning-effort", "none"], "none")])
def test_reasoning_effort_is_recorded(tmp_path, monkeypatch, flag, recorded):
    import subprocess
`````

## PAIR 10
FILE: tests/test_main.py
KIND: edit_file
old is lines 1294-1295 at the base; the nearest definition above the change is `reply` (line 1288). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", "--reasoning-effort", "none", "some task"])
    assert rc == 0
`````

NEW:
`````text
    rc = m.main(["run", "--repo", str(repo), "--sandbox", "none", *flag, "some task"])
    assert rc == 0
`````

## PAIR 11
FILE: tests/test_main.py
KIND: edit_file
old is lines 1298-1299 at the base; the nearest definition above the change is `reply` (line 1288). OLD has 2 lines, NEW has 4 lines.

OLD:
`````text
    run_start = next(e for e in events if e["event"] == "run_start")
    assert run_start["reasoning_effort"] == "none"
`````

NEW:
`````text
    run_start = next(e for e in events if e["event"] == "run_start")
    assert run_start["reasoning_effort"] == recorded
    run_json = json.loads((transcript_files[0].parent / "run.json").read_text())
    assert run_json["reasoning_effort"] == recorded
`````

## PAIR 12
FILE: tests/test_runs.py
KIND: edit_file
old is lines 12-13 at the base. OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
from dirtywork import review, rundir, runs
from dirtywork.budget import DEFAULT_MAX_WORKTREE_FILES, DEFAULT_MAX_WORKTREE_MB
`````

NEW:
`````text
from dirtywork import review, rundir, runs
from dirtywork.__main__ import _build_parser
from dirtywork.budget import DEFAULT_MAX_WORKTREE_FILES, DEFAULT_MAX_WORKTREE_MB
`````

## PAIR 13
FILE: tests/test_runs.py
KIND: edit_file
old is lines 102-105 at the base; the nearest definition above the change is `test_cmd_list_no_runs` (line 97). OLD has 4 lines, NEW has 45 lines.

OLD:
`````text
    assert "no runs found" in capsys.readouterr().out


def test_cmd_list_worktree_present_detection(tmp_path, repo, monkeypatch, capsys):
`````

NEW:
`````text
    assert "no runs found" in capsys.readouterr().out


def _list(capsys, repo, *, as_json=True):
    args = _build_parser().parse_args(
        ["runs", "list", "--repo", str(repo), *(["--json"] if as_json else [])])
    assert runs.cmd_list(args) == 0
    out = capsys.readouterr().out
    return json.loads(out) if as_json else out


def test_cmd_list_repo_shows_only_the_runs_of_that_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    here, gone = tmp_path / "here", tmp_path / "gone"
    here.mkdir()
    (tmp_path / "link").symlink_to(here)
    for slug, recorded in (("aaa-here", str(here)), ("bbb-gone", str(gone)),
                           ("ccc-number", 0), ("ddd-none", None)):
        _write_run(tmp_path / "runs", slug, {"status": "completed", "repo": recorded})
    broken = _write_run(tmp_path / "runs", "eee-broken", {})
    (broken / "run.json").write_text("{")

    for path in (here, tmp_path / "link", f"{here}/../here/"):
        assert [(r["slug"], r["repo"]) for r in _list(capsys, path)] == [("aaa-here", str(here))]
    # A repository that was deleted still has its runs.
    assert [r["slug"] for r in _list(capsys, gone)] == ["bbb-gone"]
    assert "aaa-here" in _list(capsys, here, as_json=False)
    # A wrong path must not look like a repository without runs.
    assert _list(capsys, tmp_path / "typo") == []
    assert _list(capsys, tmp_path / "typo", as_json=False) == f"no runs found for {tmp_path / 'typo'}\n"


def test_cmd_list_without_repo_shows_every_run_with_its_repository(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    _write_run(tmp_path / "runs", "aaa", {"status": "completed", "repo": "/one"})
    broken = _write_run(tmp_path / "runs", "bbb", {})
    (broken / "run.json").write_text("{")
    assert runs.cmd_list(argparse.Namespace(json=True)) == 0
    assert [(r["slug"], r["repo"]) for r in json.loads(capsys.readouterr().out)] == [
        ("aaa", "/one"), ("bbb", None)]


def test_cmd_list_worktree_present_detection(tmp_path, repo, monkeypatch, capsys):
`````

## PAIR 14
FILE: tests/test_runs.py
KIND: edit_file
old is lines 178-179 at the base; the nearest definition above the change is `test_cmd_show_prints_summary_run_json_and_timeline` (line 173). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
        "resumed_from": "older-run", "resumed_by": None, "sandbox": "docker",
    })
`````

NEW:
`````text
        "resumed_from": "older-run", "resumed_by": None, "sandbox": "docker",
        "reasoning_effort": "none",
    })
`````

## PAIR 15
FILE: tests/test_runs.py
KIND: edit_file
old is lines 192-193 at the base; the nearest definition above the change is `test_cmd_show_prints_summary_run_json_and_timeline` (line 173). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    assert "provider: openai" in out
    assert "turns: 12" in out
`````

NEW:
`````text
    assert "provider: openai" in out
    assert "\nreasoning_effort: none\n" in out
    assert "turns: 12" in out
`````

## PAIR 16
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1105-1106 at the base; the nearest definition above the change is `_markdown_run` (line 1100). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
        "model": "qwen/qwen3-coder-next", "provider": "openai", "turns": 2,
        "sandbox": "docker", "base_commit": "abc1234", "branch": "dirtywork/md1",
`````

NEW:
`````text
        "model": "qwen/qwen3-coder-next", "provider": "openai", "turns": 2,
        "reasoning_effort": "none",
        "sandbox": "docker", "base_commit": "abc1234", "branch": "dirtywork/md1",
`````

## PAIR 17
FILE: tests/test_runs.py
KIND: edit_file
old is lines 1146-1147 at the base; the nearest definition above the change is `test_cmd_show_markdown_renders_document` (line 1135). OLD has 2 lines, NEW has 3 lines.

OLD:
`````text
    assert "- **provider:** openai" in out
    assert "- **base_commit:** abc1234" in out
`````

NEW:
`````text
    assert "- **provider:** openai" in out
    assert "- **reasoning_effort:** none" in out
    assert "- **base_commit:** abc1234" in out
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 6` (expect `5225 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````

## Brief H2

``````text
Two follow-ups for `dirtywork runs list --repo PATH`, from a review. First, when no run belongs to PATH, `--json` still prints `[]` on stdout and now also says so on stderr, with the same sentence as the table view, so that a wrong path does not look like a repository without runs. Second, the tests get stricter: they cover a repository that was moved and left a link behind, a relative path, a path that starts with `~`, a slash at the end and control characters. Keep the code DRY and SOLID: the sentence is written once.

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
old is lines 205-211 at the base; the nearest definition above the change is `cmd_list` (line 168). OLD has 7 lines, NEW has 10 lines.

OLD:
`````text
        })
    if getattr(args, "json", False):
        print(json.dumps(rows, indent=2))
        return 0
    if not rows:
        print("no runs found" + (f" for {_safe_line(wanted)}" if wanted else ""))
        return 0
`````

NEW:
`````text
        })
    none_found = "no runs found" + (f" for {_safe_line(wanted)}" if wanted else "")
    if getattr(args, "json", False):
        if wanted and not rows:
            _tell(none_found)
        print(json.dumps(rows, indent=2))
        return 0
    if not rows:
        print(none_found)
        return 0
`````

## PAIR 2
FILE: tests/test_runs.py
KIND: edit_file
old is lines 106-111 at the base; the nearest definition above the change is `_list` (line 106). OLD has 6 lines, NEW has 8 lines.

OLD:
`````text
def _list(capsys, repo, *, as_json=True):
    args = _build_parser().parse_args(
        ["runs", "list", "--repo", str(repo), *(["--json"] if as_json else [])])
    assert runs.cmd_list(args) == 0
    out = capsys.readouterr().out
    return json.loads(out) if as_json else out
`````

NEW:
`````text
def _list(capsys, repo, *flags):
    """(stdout, stderr) of `runs list --repo`."""
    assert runs.cmd_list(_build_parser().parse_args(["runs", "list", "--repo", str(repo), *flags])) == 0
    return capsys.readouterr()


def _listed(capsys, repo) -> list:
    return [(row["slug"], row["repo"]) for row in json.loads(_list(capsys, repo, "--json").out)]
`````

## PAIR 3
FILE: tests/test_runs.py
KIND: edit_file
old is lines 116-122 at the base; the nearest definition above the change is `test_cmd_list_repo_shows_only_the_runs_of_that_repository` (line 114). OLD has 7 lines, NEW has 9 lines.

OLD:
`````text
    no_docker(monkeypatch)
    here, gone = tmp_path / "here", tmp_path / "gone"
    here.mkdir()
    (tmp_path / "link").symlink_to(here)
    for slug, recorded in (("aaa-here", str(here)), ("bbb-gone", str(gone)),
                           ("ccc-number", 0), ("ddd-none", None)):
        _write_run(tmp_path / "runs", slug, {"status": "completed", "repo": recorded})
`````

NEW:
`````text
    no_docker(monkeypatch)
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("HOME", str(tmp_path))
    here, link, gone = (tmp_path / name for name in ("here", "link", "gone"))
    here.mkdir()
    link.symlink_to(here)       # as after a move that left a link behind
    for slug, recorded in (("aaa-here", str(here)), ("bbb-gone", str(gone)), ("ccc-number", 0),
                           ("ddd-none", None), ("fff-nul", "a\0b"), ("ggg-moved", str(link))):
        _write_run(tmp_path / "runs", slug, {"status": "completed", "repo": recorded})
`````

## PAIR 4
FILE: tests/test_runs.py
KIND: edit_file
old is lines 126-133 at the base; the nearest definition above the change is `test_cmd_list_repo_shows_only_the_runs_of_that_repository` (line 114). OLD has 8 lines, NEW has 16 lines.

OLD:
`````text
    for path in (here, tmp_path / "link", f"{here}/../here/"):
        assert [(r["slug"], r["repo"]) for r in _list(capsys, path)] == [("aaa-here", str(here))]
    # A repository that was deleted still has its runs.
    assert [r["slug"] for r in _list(capsys, gone)] == ["bbb-gone"]
    assert "aaa-here" in _list(capsys, here, as_json=False)
    # A wrong path must not look like a repository without runs.
    assert _list(capsys, tmp_path / "typo") == []
    assert _list(capsys, tmp_path / "typo", as_json=False) == f"no runs found for {tmp_path / 'typo'}\n"
`````

NEW:
`````text
    for path in (here, link, "here", f"{here}/../here/"):
        assert _listed(capsys, path) == [("aaa-here", str(here)), ("ggg-moved", str(link))]
    # A repository that was deleted still has its runs.
    for path in (gone, "gone/", "~/gone"):
        assert _listed(capsys, path) == [("bbb-gone", str(gone))]
    table = _list(capsys, here)
    assert "aaa-here" in table.out and "bbb-gone" not in table.out and table.err == ""


def test_cmd_list_says_when_a_path_has_no_runs(tmp_path, monkeypatch, capsys):
    """A wrong path must not look like a repository without runs, in the JSON neither."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    no_docker(monkeypatch)
    said = f"no runs found for {tmp_path}/a\\x1b[2Jb\n"
    assert _list(capsys, tmp_path / "a\x1b[2Jb") == (said, "")
    assert _list(capsys, tmp_path / "a\x1b[2Jb", "--json") == ("[]\n", said)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 6` (expect `5226 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
