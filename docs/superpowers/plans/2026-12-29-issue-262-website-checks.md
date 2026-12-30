# The website rules as checks (issue #262): plan

**Goal:** two rules about the website that people had to remember become checks that fail by themselves.

| Rule in `CLAUDE.md` | Check |
| --- | --- |
| Change the version on the website only after PyPI has the release | `tools/site_check.py version`, a CI job on every pull request |
| After a `docs/` merge, the Pages build succeeded and every sitemap URL answers 200 | `tools/site_check.py build` and `pages`, in the new workflow `website.yml` after every push to `main` |

**Two more repairs in the same change**

- **The `gate` job.** It is the only check that `main` requires. A failed job made GitHub skip it, and GitHub's documentation says that a skipped job may not block a merge. PR #76, PR #78 and PR #80 were merged in August with a skipped `gate`. It now always runs and fails unless every job it needs has succeeded.
- **Tests that leaned on other tests.** Three tests in `tests/test_soak_tools.py` found their module only when another test had loaded it first in the same process. They failed in the first run of this brief, where the tests were spread differently.

**Decisions**

- The version check asks PyPI up to three times, because `gate` depends on it. No answer is a failure of its own (exit 2), never a yes.
- A pull request that puts a new version on the website stays red until PyPI has that version. Then someone runs the job again.
- A version followed by "and later" and the version of another package (`playwright@1.62.1`) do not count.
- `website.yml` runs on a push and then asks for the Pages build of that commit. GitHub's `page_build` event also comes for builds that failed.
- A page gets ten minutes to appear, which is how long GitHub's cache may keep an old answer. An old 200 cannot be told from a new one; a test compares the sitemap with the files in `docs/` before the merge.
- `website.yml` cannot stop a merge. It can only show right afterwards that something is wrong.

**Not part of this:** changing the branch protection, and the Windows job, which stays advisory (issue #96).

One brief, run by the released dirtywork 0.15.1 with a local model. The result must equal a tested reference byte for byte. The first attempt (I1) wrote every file correctly, but the gate failed on the three older tests, so it was stopped, and the brief below (I2) repairs them as well. `CLAUDE.md` and these records are written by Claude.

## Brief I2

``````text
Two rules about the website, so far only written down, become checks. `tools/site_check.py version` fails when `docs/index.html` names a version of dirtywork that PyPI does not have, and CI runs it on every pull request. After a push to main, the new workflow `website.yml` waits for the GitHub Pages build of that commit (`site_check.py build`) and then requests every page of the sitemap (`site_check.py pages`). The job `gate`, the only check that main requires, now runs always and fails unless every job it needs has succeeded; before, a failed job skipped it. The tests are part of the change and use no network outside this machine. Three tests in `tests/test_soak_tools.py` passed only when another test had loaded `tools/soak_harvest.py` before them in the same process; they now take it from the `harvest` fixture. Keep the code DRY and SOLID: `tests/tool_scripts.py` is the one place that loads a script of `tools/`, and it replaces two copies.

Touch ONLY these files: `.github/workflows/ci.yml`, `tests/test_junit_summary.py`, `tests/test_soak_tools.py`, `.github/workflows/website.yml`, `tests/test_site_check.py`, `tests/tool_scripts.py`, `tools/site_check.py`.
Use paths relative to the working directory, with no leading slash: `.github/workflows/ci.yml`, not `/work/.github/workflows/ci.yml`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are JavaScript, CSS, HTML, Python or YAML source and a backslash or quote must arrive as shown. Some lines hold characters outside ASCII, such as the long dash and the arrow; copy each as that same character, never as an escape. Do not "fix" or reword any comment or string.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
Do not search or read a file before an edit: every OLD text below is exact, and edit_file tells you when it is not found. Go straight from one pair to the next.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. 4 files are new (`.github/workflows/website.yml`, `tests/test_site_check.py`, `tests/tool_scripts.py`, `tools/site_check.py`): write each with ONE write_file call holding the whole CONTENT below, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end), except where a pair says it is a piece of one line. Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: .github/workflows/ci.yml
KIND: edit_file
old is lines 152-154 at the base. OLD has 3 lines, NEW has 12 lines.

OLD:
`````text
          smoke/bin/dirtywork --version > version.txt && grep -q '^dirtywork ' version.txt

  gate:
`````

NEW:
`````text
          smoke/bin/dirtywork --version > version.txt && grep -q '^dirtywork ' version.txt

  website:
    # The website must not name a version that people cannot install yet.
    # This asks PyPI, so it is a job of its own and not part of the unit suite.
    name: website (PyPI has the version it names)
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
      - run: python3 tools/site_check.py version

  gate:
`````

## PAIR 2
FILE: .github/workflows/ci.yml
KIND: edit_file
old is lines 157-161 at the base. OLD has 5 lines, NEW has 12 lines.

OLD:
`````text
    # requires docker-live, not just the FakeDocker-only unit suite.
    needs: [test, docker-live, wheel-smoke]
    runs-on: ubuntu-latest
    steps:
      - run: echo "all matrix legs green"
`````

NEW:
`````text
    # requires docker-live, not just the FakeDocker-only unit suite.
    needs: [test, docker-live, wheel-smoke, website]
    # Without this line a failed job above skips the gate, and GitHub can take
    # a skipped check for a passed one.
    if: always()
    runs-on: ubuntu-latest
    steps:
      - env:
          RESULTS: ${{ join(needs.*.result, ' ') }}
        run: |
          echo "$RESULTS"
          for result in $RESULTS; do [ "$result" = success ] || exit 1; done
`````

## PAIR 3
FILE: tests/test_junit_summary.py
KIND: edit_file
old is lines 3-18 at the base. OLD has 16 lines, NEW has 9 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
import importlib.util
import os
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent.parent / "tools" / "junit_summary.py"


def _load():
    """tools/ is deliberately not a package (adding __init__.py would put a CI
    helper into the installable surface), so the script is loaded by path."""
    spec = importlib.util.spec_from_file_location("junit_summary", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
`````

NEW:
`````text
import os

import pytest

from .tool_scripts import load_tool


def _load():
    return load_tool("junit_summary")
`````

## PAIR 4
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 9-12 at the base. OLD has 4 lines, NEW has 3 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from __future__ import annotations

import importlib.util
import json
`````

NEW:
`````text
from __future__ import annotations

import json
`````

## PAIR 5
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 18-27 at the base. OLD has 10 lines, NEW has 2 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
from .markers import TOOL_CALLS

TOOLS = Path(__file__).resolve().parent.parent / "tools"


def _load(name: str):
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
`````

NEW:
`````text
from .markers import TOOL_CALLS
from .tool_scripts import load_tool
`````

## PAIR 6
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 31-32 at the base; the nearest definition above the change is `harvest` (line 31). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def harvest():
    return _load("soak_harvest")
`````

NEW:
`````text
def harvest():
    return load_tool("soak_harvest")
`````

## PAIR 7
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 36-37 at the base; the nearest definition above the change is `driver` (line 36). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def driver():
    return _load("soak_driver")
`````

NEW:
`````text
def driver():
    return load_tool("soak_driver")
`````

## PAIR 8
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 41-42 at the base; the nearest definition above the change is `common` (line 41). OLD has 2 lines, NEW has 2 lines.

OLD:
`````text
def common():
    return _load("soak_common")
`````

NEW:
`````text
def common():
    return load_tool("soak_common")
`````

## PAIR 9
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 957-967 at the base; the nearest definition above the change is `test_detect_features_f10_feedback_resume` (line 957). OLD has 11 lines, NEW has 9 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
def test_detect_features_f10_feedback_resume():
    from soak_harvest import detect_features
    assert "F10" in detect_features({"feedback": "reviewer: continue"}, [])
    assert "F10" not in detect_features({"feedback": None}, [])


def test_f5_path_from_truncated_call_result_text_when_args_are_capped():
    """runner.truncated_call_result names the recovered path in its ERROR text;
    tool_result.args is capped at 500 chars and may have lost the key."""
    from soak_harvest import _event_path, detect_features
    from dirtywork.runner import truncated_call_result
`````

NEW:
`````text
def test_detect_features_f10_feedback_resume(harvest):
    assert "F10" in harvest.detect_features({"feedback": "reviewer: continue"}, [])
    assert "F10" not in harvest.detect_features({"feedback": None}, [])


def test_f5_path_from_truncated_call_result_text_when_args_are_capped(harvest):
    """runner.truncated_call_result names the recovered path in its ERROR text;
    tool_result.args is capped at 500 chars and may have lost the key."""
    from dirtywork.runner import truncated_call_result
`````

## PAIR 10
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 973-975 at the base; the nearest definition above the change is `test_f5_path_from_truncated_call_result_text_when_args_are_capped` (line 963). OLD has 3 lines, NEW has 3 lines.

OLD:
`````text
    ev = {"event": "tool_result", "tool": "write_file", "args": raw[:500], "result": err}
    assert _event_path(ev) == "bonus/lost.txt"
    events = [
`````

NEW:
`````text
    ev = {"event": "tool_result", "tool": "write_file", "args": raw[:500], "result": err}
    assert harvest._event_path(ev) == "bonus/lost.txt"
    events = [
`````

## PAIR 11
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 980-988 at the base; the nearest definition above the change is `test_f5_path_from_truncated_call_result_text_when_args_are_capped` (line 963). OLD has 9 lines, NEW has 8 lines: what NEW leaves out goes away, so keep none of it.

OLD:
`````text
    ]
    assert "F5" in detect_features({}, events)


def test_f5_ignores_a_write_file_that_comes_after_the_append():
    """A later write_file must not retroactively vouch for an earlier append
    (PR #62 review round 2): the write is not the file the append extended."""
    from soak_harvest import detect_features
    def a(**kw): return {"event": "assistant", "tool_calls": [], **kw}
`````

NEW:
`````text
    ]
    assert "F5" in harvest.detect_features({}, events)


def test_f5_ignores_a_write_file_that_comes_after_the_append(harvest):
    """A later write_file must not retroactively vouch for an earlier append
    (PR #62 review round 2): the write is not the file the append extended."""
    def a(**kw): return {"event": "assistant", "tool_calls": [], **kw}
`````

## PAIR 12
FILE: tests/test_soak_tools.py
KIND: edit_file
old is lines 998-1002 at the base; the nearest definition above the change is `r` (line 989). OLD has 5 lines, NEW has 5 lines.

OLD:
`````text
    write_after = common + [r("write_file", "Wrote 12 bytes to out.csv (new file, 1 line)", "out.csv")]
    assert "F5" not in detect_features({}, write_after)
    write_before = [a(finish_reason="tool_calls"),
                    r("write_file", "Wrote 12 bytes to out.csv (new file, 1 line)", "out.csv")] + common
    assert "F5" in detect_features({}, write_before)
`````

NEW:
`````text
    write_after = common + [r("write_file", "Wrote 12 bytes to out.csv (new file, 1 line)", "out.csv")]
    assert "F5" not in harvest.detect_features({}, write_after)
    write_before = [a(finish_reason="tool_calls"),
                    r("write_file", "Wrote 12 bytes to out.csv (new file, 1 line)", "out.csv")] + common
    assert "F5" in harvest.detect_features({}, write_before)
`````

## PAIR 13
FILE: .github/workflows/website.yml
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
name: Website

# GitHub Pages builds docs/ after a push to main, so a broken page cannot stop
# a pull request. This run fails right after the merge instead.
on:
  push:
    branches: [main]

permissions:
  contents: read
  pages: read

# A newer push brings a newer build, and the older one may never finish.
concurrency:
  group: website
  cancel-in-progress: true

jobs:
  pages:
    name: every page of the sitemap loads
    if: github.repository == 'JimboSchneider/dirtywork'
    runs-on: ubuntu-latest
    timeout-minutes: 30
    steps:
      - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7
      - name: Wait for the Pages build of this commit
        env:
          GH_TOKEN: ${{ github.token }}
        run: python3 tools/site_check.py build "$GITHUB_REPOSITORY" "$GITHUB_SHA"
      - name: Request every page
        run: python3 tools/site_check.py pages
`````

## PAIR 14
FILE: tests/test_site_check.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
from __future__ import annotations

import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from types import SimpleNamespace

import pytest

from .tool_scripts import load_tool

DOCS = Path(__file__).resolve().parent.parent / "docs"
SITE = "https://dirtywork.run/"
SITEMAP = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{}</urlset>'


@pytest.fixture()
def site(tmp_path, monkeypatch):
    """The script with docs/ in tmp_path. Its pauses land in `site.slept` and take no time."""
    module = load_tool("site_check")
    module.slept = []
    monkeypatch.setattr(module, "DOCS", tmp_path)
    monkeypatch.setattr(module, "time", SimpleNamespace(
        sleep=module.slept.append, monotonic=lambda: sum(module.slept)))
    monkeypatch.setattr(module, "fetch_status", lambda url: pytest.fail(f"asked {url}"))
    return module


# --- the real docs/ ---

def test_the_website_names_one_version():
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert len(load_tool("site_check").named_versions(html)) == 1


def test_every_page_of_the_sitemap_has_a_file():
    urls = load_tool("site_check").sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8"))
    assert urls and all(url.startswith(SITE) for url in urls)
    assert [url for url in urls if not (DOCS / (url[len(SITE):] or "index.html")).is_file()] == []


# --- version ---

@pytest.mark.parametrize("html, versions", [
    ("<b>v0.15.1 beta</b> shows 0.15.1; run <code>pipx install dirtywork==0.15.1</code>.", ["0.15.1"]),
    ("dirtywork 0.15.1, and further down releases/tag/v0.16.0", ["0.15.1", "0.16.0"]),
    ("v0.16.0rc1 beta", ["0.16.0rc1"]),
    ("since 0.14.0 and later, 0.14.10\n  and later", []),
    ("npx playwright@1.62.1 on 127.0.0.1", []),
])
def test_named_versions(site, html, versions):
    assert site.named_versions(html) == versions


@pytest.mark.parametrize("answers, code, said", [
    (["200"], 0, "version: ok"),
    (["404"], 1, "names 0.16.0, and PyPI does not have it"),
    (["503", "200"], 0, "version: ok"),
    (["503", "503", "no answer: timed out"], 2, "could not find out: PyPI: no answer: timed out"),
])
def test_version_asks_pypi(site, tmp_path, monkeypatch, capsys, answers, code, said):
    (tmp_path / "index.html").write_text("v0.16.0", encoding="utf-8")
    asked, left = [], list(answers)
    monkeypatch.setattr(site, "fetch_status", lambda url: asked.append(url) or left.pop(0))
    assert site.main(["version"]) == code
    assert asked == ["https://pypi.org/pypi/dirtywork/0.16.0/json"] * len(answers)
    assert said in "".join(capsys.readouterr())


@pytest.mark.parametrize("html", ["no version", "v0.15.1 and dirtywork==0.16.0"])
def test_version_wants_exactly_one(site, tmp_path, capsys, html):
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    assert site.main(["version"]) == 1
    assert "must name one version" in capsys.readouterr().err


# --- build ---

BUILT, FAILED = ["old", "built", None], ["older", "errored", "superseded"]


def _builds(site, monkeypatch, *answers):
    """Each round takes the next answer; the last one repeats."""
    left = list(answers)

    def builds(repo):
        assert repo == "o/r"
        answer = left.pop(0) if len(left) > 1 else left[0]
        if isinstance(answer, Exception):
            raise answer
        return answer
    monkeypatch.setattr(site, "pages_builds", builds)


def test_build_waits_for_its_own_commit(site, monkeypatch):
    _builds(site, monkeypatch, [BUILT, FAILED], [FAILED, BUILT], site.Unknown("gh is down"),
            [["new", "building", None], BUILT], [["new", "built", None], BUILT])
    assert site.main(["build", "o/r", "new"]) == 0
    assert site.slept == [site.PAUSE_SECONDS] * 4


def test_build_of_an_older_commit_is_found_and_its_newest_try_counts(site, monkeypatch):
    _builds(site, monkeypatch, [["new", "built", None], BUILT, ["old", "errored", "first try"]])
    assert site.main(["build", "o/r", "old"]) == 0


def test_build_that_failed_ends_the_wait(site, monkeypatch, capsys):
    _builds(site, monkeypatch, [["new", "errored", "bad page"], BUILT])
    assert site.main(["build", "o/r", "new"]) == 1
    assert site.slept == [] and "or a newer push replaced it: bad page" in capsys.readouterr().err


@pytest.mark.parametrize("answer, said", [
    ([BUILT], "the Pages build of new did not finish: not there"),
    (Exception, "the Pages build of new did not finish: gh is down"),
])
def test_build_that_never_comes(site, monkeypatch, capsys, answer, said):
    _builds(site, monkeypatch, site.Unknown("gh is down") if answer is Exception else answer)
    assert site.main(["build", "o/r", "new"]) == 2
    assert sum(site.slept) == site.WAIT_SECONDS
    assert said in capsys.readouterr().err


def test_pages_builds_reads_what_gh_prints(site, monkeypatch):
    def run(cmd, **kwargs):
        assert cmd == ["gh", "api", "repos/o/r/pages/builds", "--jq",
                       "[.[] | [.commit, .status, .error.message]]"]
        assert kwargs["check"]
        return subprocess.CompletedProcess(cmd, 0, stdout=json.dumps([BUILT]))
    monkeypatch.setattr(site.subprocess, "run", run)
    assert site.pages_builds("o/r") == [BUILT]


@pytest.mark.parametrize("error, said", [
    (subprocess.CalledProcessError(1, "gh", stderr="HTTP 404"), "HTTP 404"),
    (FileNotFoundError("no gh here"), "no gh here"),
])
def test_pages_builds_without_an_answer(site, monkeypatch, error, said):
    def run(cmd, **kwargs):
        raise error
    monkeypatch.setattr(site.subprocess, "run", run)
    with pytest.raises(site.Unknown, match=said):
        site.pages_builds("o/r")


# --- pages ---

def _sitemap(tmp_path, *names):
    locs = "".join(f"<url><loc>{SITE}{name}</loc></url>" for name in names)
    (tmp_path / "sitemap.xml").write_text(SITEMAP.format(locs), encoding="utf-8")


def test_pages_asks_again_only_for_what_did_not_load(site, tmp_path, monkeypatch):
    _sitemap(tmp_path, "", "new.html")
    asked, answers = [], ["200", "404", "200"]
    monkeypatch.setattr(site, "fetch_status", lambda url: asked.append(url) or answers.pop(0))
    assert site.main(["pages"]) == 0
    assert asked == [SITE, f"{SITE}new.html", f"{SITE}new.html"]
    assert site.slept == [site.PAUSE_SECONDS]


def test_pages_names_the_page_that_never_loads(site, tmp_path, monkeypatch, capsys):
    _sitemap(tmp_path, "", "gone.html")
    monkeypatch.setattr(site, "fetch_status", lambda url: "404" if "gone" in url else "200")
    assert site.main(["pages"]) == 1
    assert capsys.readouterr().err == f"{SITE}gone.html does not load (404)\n"
    assert sum(site.slept) == site.WAIT_SECONDS


def test_slow_answers_count_as_waiting(site, tmp_path, monkeypatch):
    _sitemap(tmp_path, "gone.html")
    monkeypatch.setattr(site, "fetch_status", lambda url: site.slept.append(20) or "no answer")
    assert site.main(["pages"]) == 1
    assert sum(site.slept) < site.WAIT_SECONDS + 60


def test_pages_of_an_empty_sitemap(site, tmp_path, capsys):
    _sitemap(tmp_path)
    assert site.main(["pages"]) == 1
    assert "lists no page" in capsys.readouterr().err


# --- the rest ---

def test_fetch_status_over_http():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200 if self.path == "/here" else 404)
            self.end_headers()

        def log_message(self, *args):
            pass
    fetch_status = load_tool("site_check").fetch_status
    server = HTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        assert [fetch_status(f"{base}/{path}") for path in ("here", "gone")] == ["200", "404"]
    finally:
        server.shutdown()
        server.server_close()
    assert fetch_status(f"{base}/here").startswith("no answer: ")


@pytest.mark.parametrize("argv", [[], ["nonsense"], ["build", "o/r"], ["pages", "extra"]])
def test_wrong_arguments_print_the_usage(site, argv, capsys):
    assert site.main(argv) == 2
    assert "site_check.py build OWNER/REPO SHA" in capsys.readouterr().err
`````

## PAIR 15
FILE: tests/tool_scripts.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
from __future__ import annotations

import importlib.util
from pathlib import Path

TOOLS = Path(__file__).resolve().parent.parent / "tools"


def load_tool(name: str):
    """tools/ is deliberately not a package (adding __init__.py would put a CI
    helper into the installable surface), so its scripts are loaded by path."""
    spec = importlib.util.spec_from_file_location(name, TOOLS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
`````

## PAIR 16
FILE: tools/site_check.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
#!/usr/bin/env python3
"""Check what the website promises. Stdlib only.

    site_check.py version               PyPI has the version that the website names
    site_check.py build OWNER/REPO SHA  GitHub Pages has built that commit (needs `gh`)
    site_check.py pages                 every page of the sitemap loads

Exit 0: yes. Exit 1: no. Exit 2: it could not be found out.
"""
from __future__ import annotations

import http.client
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent / "docs"
PYPI = "https://pypi.org/pypi/dirtywork/{}/json"
PAUSE_SECONDS = 15
# GitHub's cache may serve an old answer for ten minutes. A page that is missing
# there gets that long to appear. An old 200 cannot be told from a new one; the
# test that every page of the sitemap has a file covers that before the merge.
WAIT_SECONDS = 600

# A version of dirtywork as the website writes it. Not the version of another package
# ("playwright@1.62.1"), and not the one that brought a feature ("0.14.0 and later"):
# that stays true after the next release.
_VERSION = re.compile(r"(?<![\w.@])v?(\d+\.\d+\.\d+(?:(?:a|b|rc)\d+)?)(?!\.?\d|\s+and later)")


class Unknown(Exception):
    """The question has no answer yet, which is not the same as a no."""


def named_versions(html: str) -> list[str]:
    return sorted(set(_VERSION.findall(html)))


def sitemap_urls(xml: str) -> list[str]:
    return [loc.text for loc in ET.fromstring(xml).iterfind("{*}url/{*}loc")]


def fetch_status(url: str) -> str:
    """The HTTP status, or the reason why there was no answer."""
    try:
        with urllib.request.urlopen(url, timeout=20) as reply:
            return str(reply.status)
    except urllib.error.HTTPError as e:
        return str(e.code)
    except (OSError, http.client.HTTPException) as e:
        return f"no answer: {e}"


def pages_builds(repo: str) -> list:
    """[commit, status, error message] of each recent GitHub Pages build, newest first."""
    try:
        got = subprocess.run(
            ["gh", "api", f"repos/{repo}/pages/builds", "--jq", "[.[] | [.commit, .status, .error.message]]"],
            capture_output=True, text=True, timeout=60, check=True)
        return json.loads(got.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as e:
        raise Unknown(f"gh could not read the Pages builds: {getattr(e, 'stderr', None) or e}") from e


def _rounds(seconds: float):
    """Now, and then every PAUSE_SECONDS until the time is up."""
    end = time.monotonic() + seconds
    yield
    while time.monotonic() < end:
        time.sleep(PAUSE_SECONDS)
        yield


def check_version() -> str | None:
    """None for a yes, or what is wrong. The other checks answer the same way."""
    versions = named_versions((DOCS / "index.html").read_text(encoding="utf-8"))
    if len(versions) != 1:
        return f"docs/index.html must name one version of dirtywork, but it names {versions}"
    status = ""
    for _ in _rounds(2 * PAUSE_SECONDS):
        status = fetch_status(PYPI.format(versions[0]))
        if status == "200":
            return None
        if status == "404":
            return (f"docs/index.html names {versions[0]}, and PyPI does not have it. "
                    "The website changes after the release, not before it.")
    raise Unknown(f"PyPI: {status}")


def check_build(repo: str, sha: str) -> str | None:
    seen = ""
    for _ in _rounds(WAIT_SECONDS):
        try:
            own = [build for build in pages_builds(repo) if build[0] == sha]
        except Unknown as e:
            seen = str(e)
            continue
        _, seen, error = own[0] if own else (sha, "not there", None)
        if seen == "built":
            return None
        if seen == "errored":
            return f"the Pages build of {sha} failed, or a newer push replaced it: {error}"
    raise Unknown(f"the Pages build of {sha} did not finish: {seen}")


def check_pages() -> str | None:
    waiting = dict.fromkeys(sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8")))
    if not waiting:
        return "docs/sitemap.xml lists no page"
    for _ in _rounds(WAIT_SECONDS):
        statuses = {url: fetch_status(url) for url in waiting}
        waiting = {url: status for url, status in statuses.items() if status != "200"}
        if not waiting:
            return None
    return "\n".join(f"{url} does not load ({status})" for url, status in waiting.items())


CHECKS = {"version": (check_version, 0), "build": (check_build, 2), "pages": (check_pages, 0)}


def main(argv: list[str]) -> int:
    check, count = CHECKS.get(argv[0] if argv else "", (None, 0))
    if check is None or len(argv) != count + 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        wrong = check(*argv[1:])
    except Unknown as e:
        print(f"could not find out: {e}", file=sys.stderr)
        return 2
    if wrong:
        print(wrong, file=sys.stderr)
        return 1
    print(f"{argv[0]}: ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['.github/workflows/website.yml', 'tests/test_site_check.py', 'tests/tool_scripts.py', 'tools/site_check.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider -n 6` (expect `5237 passed, 28 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
``````
