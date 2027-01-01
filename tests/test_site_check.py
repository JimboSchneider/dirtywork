from __future__ import annotations

import json
import re
import subprocess
import threading
from html import unescape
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
OWN_LABEL = re.compile(r"--[lu](\d): '((?:\\'|[^'])*)'")


def read(name: str) -> str:
    return (DOCS / name).read_text(encoding="utf-8")


def articles() -> list[str]:
    return sorted(page.name for page in DOCS.glob("*.html") if page.name != "index.html")


def plain(markup: str) -> str:
    """What a reader sees of a piece of markup: its text, without the tags."""
    return unescape(re.sub(r"<[^>]+>", "", markup))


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


def test_every_article_has_the_home_pages_header_and_footer():
    home = read("index.html")
    header = part(home, '<nav class="nav"', "</nav>").replace('href="#', 'href="/#')
    footer = part(home, "<footer", "</footer>")
    assert articles()
    for place in re.findall(r'href="/#(\w+)"', header):
        assert home.count(f' id="{place}"') == 1, place
    for name in articles():
        page = read(name)
        own = part(page, '<nav class="nav"', "</nav>")
        assert re.sub(r' aria-current="\w+"', "", own) == header, name
        guide = name == "orchestrator-setup.html"
        here = 'orchestrator-setup.html" aria-current="page"' if guide else '/#writing" aria-current="true"'
        assert own.count("aria-current") == own.count(here) == 1, name
        assert part(page, "<footer", "</footer>") == footer, name
        assert page.count('<p class="all-posts"><a href="/#writing">All posts</a></p>') == 1, name
        assert page.count('<main id="main">') == page.count('href="#main"') == 1, name
        assert page.count('</article>\n</main>\n') == 1, name


def test_every_page_gets_its_look_from_one_file():
    link = f'<link rel="stylesheet" href="{SHEET}">'
    for name in ["index.html", *articles()]:
        assert read(name).count(link) == read(name).count('rel="stylesheet"') == 1, name
    assert [name for name in articles() if "<style" in read(name)] == []
    assert load_tool("site_check").STYLESHEET == SITE + SHEET


def test_the_house_style_knows_every_class_of_an_article():
    known = {one for _, rule, _ in declarations(read(SHEET)) for one in re.findall(r"\.([a-z][\w-]*)", rule)}
    used = {one for name in articles() for many in re.findall(r' class="([^"]*)"', read(name)) for one in many.split()}
    # These three need no rule: the design gives them the plain form.
    assert used - known <= {"amber", "human", "k"}


def test_a_long_command_can_wrap_on_a_phone():
    for name in articles():
        text = re.sub(r"<pre.*?</pre>", "", read(name), flags=re.S)
        commands = [plain(code) for code in re.findall(r"<code>(.*?)</code>", text, re.S)]
        # A command without a class never breaks. A longer one would push a phone sideways: it needs class="long".
        assert [command for command in commands if len(command) > 25] == [], name


def test_a_page_loads_nothing_from_another_site():
    for name in ["index.html", *articles()]:
        assert re.findall(r'\bsrc(?:set)?="(?:[^"]*[\s,])?(?:\w+:)?//[^"]*"', read(name)) == [], name


def test_an_article_runs_no_script():
    for name in articles():
        assert re.findall(r'<script(?! type="application/ld\+json">)', read(name)) == [], name


def test_a_table_carries_its_headings_for_phones():
    sheet = read(SHEET)
    for name in articles():
        for table in re.findall(r"<table.*?</table>", read(name), re.S):
            tag = table.split(">")[0]
            heads = [plain(head) for head in re.findall(r"<th[ >].*?</th>", table)]
            labels = OWN_LABEL.findall(tag)
            assert labels or len(heads) < 3, name
            for number, label in labels:
                said = label.replace("\\'", "'").strip()
                assert said.casefold() == heads[int(number) - 1].casefold(), name
            # The stylesheet prints every label that a table names. A table of lines names one for each column but the first.
            assert [one for one in re.findall(r"--[lu]\d", tag) if f"var({one})" not in sheet] == [], name
            in_front = range(2, len(heads) + 1) if re.search(r'class="[^"]*\blines\b', tag) else []
            assert re.findall(r"--l(\d)", tag) == [str(number) for number in in_front], name


def test_the_link_to_another_post_is_a_card_with_one_link():
    for name in articles():
        page = read(name)
        assert re.findall(r"<p><strong>(?:Next|Previous)\b", page) == [], name
        for card in re.findall(r'<p class="closing">.*?</p>', page, re.S):
            assert card.count("<a ") == 1, name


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
