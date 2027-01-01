from __future__ import annotations

import json
import re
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

SHEET = "assets/site.css"


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def part(page: str, start: str, end: str) -> str:
    """The one piece of a page from `start` to the next `end`, both included."""
    assert page.count(start) == 1, start
    return start + page.split(start)[1].split(end)[0] + end


def rules(css: str) -> str:
    """A stylesheet without its comments."""
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)


def declarations(css: str) -> set[tuple[str, str, str]]:
    """Every (media query, selector, property) that a stylesheet sets."""
    found, blocks = set(), []
    for text, mark in re.findall(r"([^{};]*)([{};])", rules(css)):
        text = " ".join(text.split())
        if mark == "{":
            blocks.append(text)
            continue
        if blocks and ":" in text:
            media = " ".join(block for block in blocks if block.startswith("@"))
            found |= {(media, one.strip(), text.split(":")[0]) for one in blocks[-1].split(",")}
        if mark == "}":
            blocks.pop()
    return found


def test_the_website_names_one_version():
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert len(load_tool("site_check").named_versions(html)) == 1


def test_every_page_of_the_sitemap_has_a_file():
    urls = load_tool("site_check").sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8"))
    assert urls and all(url.startswith(SITE) for url in urls)
    assert [url for url in urls if not (DOCS / (url[len(SITE):] or "index.html")).is_file()] == []


def test_every_article_leads_home():
    line = ('<nav class="site" aria-label="Site"><a class="home" href="/">dirtywork<span>.</span></a>'
            '<a href="/#writing">All posts</a></nav>')
    pages = sorted(page for page in DOCS.glob("*.html") if page.name != "index.html")
    assert pages
    assert [page.name for page in pages if line not in page.read_text(encoding="utf-8")] == []


def test_all_posts_has_a_place_to_land():
    assert 'id="writing"' in (DOCS / "index.html").read_text(encoding="utf-8")


def test_the_home_page_repeats_nothing_of_the_house_style():
    own = declarations(part(read("index.html"), "<style>", "</style>").removeprefix("<style>"))
    assert own & declarations(read(SHEET)) == set()
    assert [prop for _, _, prop in own if prop.startswith("--")] == []


def test_the_house_style_is_written_right():
    css = rules(read(SHEET))
    assert css.count("{") == css.count("}")
    # Two colons before one semicolon: the semicolon between two declarations is missing.
    assert re.findall(r"[^;{}]*:[^;{}]*:[^;{}]*[;}]", css) == []


def test_the_house_style_asks_no_other_site_and_uses_only_its_tokens():
    css = read(SHEET)
    own = part(read("index.html"), "<style>", "</style>")
    assert re.findall(r"@import|@font-face|url\(|https?:", css + own) == []
    tokens = {prop for _, _, prop in declarations(css) if prop.startswith("--")}
    used = set(re.findall(r"var\((--[\w-]+)", css + read("index.html")))
    assert {name for name in used - tokens if not re.fullmatch(r"--[lu]\d", name)} == set()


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
    asked, answers = [], ["200", "404", "200", "200"]
    monkeypatch.setattr(site, "fetch_status", lambda url: asked.append(url) or answers.pop(0))
    assert site.main(["pages"]) == 0
    assert asked == [SITE, f"{SITE}new.html", f"{SITE}assets/site.css", f"{SITE}new.html"]
    assert site.slept == [site.PAUSE_SECONDS]


@pytest.mark.parametrize("gone", ["gone.html", "assets/site.css"])
def test_pages_names_the_address_that_never_loads(site, tmp_path, monkeypatch, capsys, gone):
    _sitemap(tmp_path, "", "gone.html")
    monkeypatch.setattr(site, "fetch_status", lambda url: "404" if gone in url else "200")
    assert site.main(["pages"]) == 1
    assert capsys.readouterr().err == f"{SITE}{gone} does not load (404)\n"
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
