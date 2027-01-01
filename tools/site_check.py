#!/usr/bin/env python3
"""Check what the website promises. Stdlib only.

    site_check.py version               PyPI has the version that the website names
    site_check.py build OWNER/REPO SHA  GitHub Pages has built that commit (needs `gh`)
    site_check.py pages                 every page of the sitemap loads, and so does the stylesheet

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
# Every page takes its look from this file, and the sitemap does not list it.
STYLESHEET = "https://dirtywork.run/assets/site.css"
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
    pages = sitemap_urls((DOCS / "sitemap.xml").read_text(encoding="utf-8"))
    if not pages:
        return "docs/sitemap.xml lists no page"
    waiting = dict.fromkeys([*pages, STYLESHEET])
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
