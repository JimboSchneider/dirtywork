"""Untrusted text made safe to print on the operator's terminal (leaf module: imports nothing
from the package)."""
from __future__ import annotations

import re
import sys

# Never sent raw: the C0 controls except tab, line feed and carriage return, DEL, the C1
# controls, the bidirectional controls and the line and paragraph separators (they reorder
# or hide text), and a surrogate without its partner, which no UTF-8 stream or file takes.
# Not U+200B to U+200D (zero-width space, non-joiner, joiner): they are part of ordinary
# text in several scripts and in emoji sequences.
_CONTROL_CLASS = "\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069\ud800-\udfff"
CONTROL_CHARS = re.compile("[" + _CONTROL_CLASS + "]|\r(?!\n)")
_JSON_DANGEROUS = re.compile("[" + _CONTROL_CLASS + "]")


def safe_text(text: str) -> str:
    """Worker-authored text made safe to show: every control character except
    newline, tab and CR before LF (C0, DEL, C1 -- ESC, CR, OSC and CSI starters) and every
    bidirectional control, line/paragraph separator or lone surrogate is spelled out as \\xNN
    (code points up to 0xFF) or \\uNNNN instead of reaching the terminal."""
    return CONTROL_CHARS.sub(
        lambda m: f"\\x{ord(m.group()):02x}" if ord(m.group()) <= 0xFF else f"\\u{ord(m.group()):04x}", text)


def safe_line(text: str) -> str:
    """safe_text with every line break spelled out as backslash and n, for values that
    must stay on one line."""
    return safe_text(text).replace("\r\n", "\\n").replace("\n", "\\n")


def tell(message: str) -> None:
    """One message as one line on stderr: a path, a slug or error text in it cannot end the line
    or steer the terminal."""
    print(safe_line(message), file=sys.stderr)


def safe_json(text: str) -> str:
    """A JSON document from json.dumps with every dangerous character spelled as \\uNNNN. In
    json.dumps output these characters occur only inside string values, where the escape is
    valid JSON that decodes to the same text."""
    return _JSON_DANGEROUS.sub(lambda m: f"\\u{ord(m.group()):04x}", text)
