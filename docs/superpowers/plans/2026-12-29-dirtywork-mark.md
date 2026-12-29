# A tab icon, and the mark in the dashboard's themes: plan

**Goal:** the dashboard and the website have a tab icon, and the dashboard's header shows the same mark in the colours of the theme.

**Design:** `docs/superpowers/specs/2026-12-29-dirtywork-mark-design.md`.

One brief, run by the released dirtywork 0.15.1 with a local model. The result must equal a tested reference byte for byte. The icon link on the website's 13 pages and these records are written afterwards.

## Brief K1

``````text
Give the dirtywork dashboard a tab icon, and show the same mark in its header in the colours of the chosen theme. The website gets a copy of the same icon file.

The mark is drawn once, in `favicon.svg`. The header takes its shapes from that file with an SVG `use` element, so do not copy the shapes anywhere else. Keep the code DRY and SOLID.

Touch ONLY these files: `dirtywork/dashboard_assets/favicon.svg`, `docs/favicon.svg`, `dirtywork/dashboard_assets/index.html`, `dirtywork/dashboard_assets/style.css`, `dirtywork/dashboard.py`, `pyproject.toml`, `.github/workflows/ci.yml`, `docs/fixtures/worker-observatory/capture.cjs`, `tests/test_dashboard.py`.
Use paths relative to the working directory, with no leading slash. Do not search or read a file before an edit: edit_file refuses a text that it does not find. Do not change anything else in these files.

## STEP 1: one write_file call
write_file takes `path` and `content`. The content ends with one newline after `</svg>`.
FILE: dirtywork/dashboard_assets/favicon.svg

CONTENT:
`````text
<svg xmlns="http://www.w3.org/2000/svg" viewBox="55 50 700 700" fill="#e8a33d" color="#e6edf3">
  <rect x="55" y="50" width="700" height="700" rx="110" fill="#0e1116"/>
  <g id="mark">
    <path fill-rule="evenodd" d="M219 260H283V536H220V505C208 528 190 540 163 540C112 540 79 498 79 438C79 377 113 336 163 336C190 336 208 347 219 366ZM182 387C158 387 143 406 143 438C143 470 158 489 182 489C206 489 222 469 222 438C222 407 206 387 182 387Z"/>
    <path fill="currentColor" d="M302 340H369L385 405Q393 438 400 473Q407 440 416 405L433 340H490L507 405Q516 440 524 473Q530 438 538 405L553 340H621L561 536H495L474 462Q467 438 461.5 417Q456 440 450 462L428 536H362Z"/>
    <path d="M640 506H731V541H640Z"/>
  </g>
</svg>
`````

## STEP 2: one bash call
`cp dirtywork/dashboard_assets/favicon.svg docs/favicon.svg`

## STEP 3: 10 edit_file calls, one per pair, in order
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block). Each OLD text occurs exactly once in its file. Go straight from one pair to the next.

### PAIR 1
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file

OLD:
`````text
  <link rel="icon" href="data:,">
`````

NEW:
`````text
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
`````

### PAIR 2
FILE: dirtywork/dashboard_assets/index.html
KIND: edit_file

OLD:
`````text
<span class="brand-mark" aria-hidden="true">›_</span>
`````

NEW:
`````text
<svg class="brand-mark" viewBox="55 106 700 589" aria-hidden="true"><use href="/favicon.svg#mark"/></svg>
`````

### PAIR 3
FILE: dirtywork/dashboard_assets/style.css
KIND: edit_file

OLD:
`````text
.brand-mark{display:grid;place-items:center;width:34px;height:34px;background:var(--accent-soft);border:1px solid color-mix(in srgb,var(--accent) 25%,transparent);color:var(--accent);border-radius:8px;font:500 1.25rem var(--mono);letter-spacing:-4px;padding-right:4px}
`````

NEW:
`````text
.brand-mark{flex-shrink:0;width:40px;height:34px;background:var(--accent-soft);border:1px solid color-mix(in srgb,var(--accent) 25%,transparent);fill:var(--accent);color:var(--ink);border-radius:8px}
`````

### PAIR 4
FILE: dirtywork/dashboard.py
KIND: edit_file

OLD:
`````text
          "/style.css": ("style.css", "text/css; charset=utf-8"),
`````

NEW:
`````text
          "/favicon.svg": ("favicon.svg", "image/svg+xml"),
          "/style.css": ("style.css", "text/css; charset=utf-8"),
`````

### PAIR 5
FILE: pyproject.toml
KIND: edit_file

OLD:
`````text
["*.html", "*.css", "*.js", "*.ttf", "*-OFL.txt"]
`````

NEW:
`````text
["*.html", "*.css", "*.js", "*.svg", "*.ttf", "*-OFL.txt"]
`````

### PAIR 6
FILE: .github/workflows/ci.yml
KIND: edit_file

OLD:
`````text
"attention.js", "VT323-Regular.ttf"
`````

NEW:
`````text
"attention.js", "favicon.svg", "VT323-Regular.ttf"
`````

### PAIR 7
FILE: docs/fixtures/worker-observatory/capture.cjs
KIND: edit_file

OLD:
`````text
'attention.js', 'wopr.js']
`````

NEW:
`````text
'attention.js', 'wopr.js', 'favicon.svg']
`````

### PAIR 8
FILE: tests/test_dashboard.py
KIND: edit_file

OLD:
`````text
from datetime import datetime, timezone
`````

NEW:
`````text
from datetime import datetime, timezone
from pathlib import Path
`````

### PAIR 9
FILE: tests/test_dashboard.py
KIND: edit_file

OLD:
`````text
                       ("/style.css", "text/css")):
`````

NEW:
`````text
                       ("/style.css", "text/css"), ("/favicon.svg", "image/svg+xml")):
`````

### PAIR 10
FILE: tests/test_dashboard.py
KIND: edit_file

OLD:
`````text
@pytest.mark.parametrize("path,headers,method,status", [
    ("/api/runs", {"Host": "evil.example"}, "GET", 403),
`````

NEW:
`````text
def test_tab_icon_header_and_website_share_one_drawing_of_the_mark():
    root = Path(__file__).resolve().parents[1]
    assets = root / "dirtywork" / "dashboard_assets"
    page = (assets / "index.html").read_text(encoding="utf-8")
    assert '<link rel="icon" href="/favicon.svg" type="image/svg+xml">' in page
    assert '<use href="/favicon.svg#mark"/>' in page
    icon = (assets / "favicon.svg").read_bytes()
    assert b'<g id="mark">' in icon
    assert (root / "docs" / "favicon.svg").read_bytes() == icon


@pytest.mark.parametrize("path,headers,method,status", [
    ("/api/runs", {"Host": "evil.example"}, "GET", 403),
`````

## VERIFY
1. `python3 -m pytest -q -p no:cacheprovider tests/test_dashboard.py` (expect 85 passed).
2. `git status --short` (expect exactly the 9 files named above; the two `favicon.svg` files are new).
If a test fails or a file does not parse, do not experiment and do not change a test: compare the NEW block or the CONTENT block with the file character by character. The usual cause is a character that was dropped or added.
Do not run the full suite: the verify gate runs it once after you finish.

Then call finish.
``````
