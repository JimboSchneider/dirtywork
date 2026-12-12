from __future__ import annotations

import json
import random

from dirtywork import runs, termtext

# U+009B, U+007F, U+061C, U+200E, U+2028, U+202E, U+2066.
DANGEROUS = "\u009b\u007f\u061c\u200e\u2028\u202e\u2066"


def test_helpers_are_one_object():
    assert runs._safe_text is termtext.safe_text
    assert runs._safe_line is termtext.safe_line
    assert runs._CONTROL_CHARS is termtext.CONTROL_CHARS


def test_transcript_file_holds_no_raw_reordering_characters(tmp_path):
    from dirtywork.transcript import Transcript
    path = tmp_path / "t.jsonl"
    t = Transcript(path)
    t.write("tool_result", output="a" + "b".join(DANGEROUS) + "c")
    t.close()
    line = path.read_text(encoding="utf-8").strip()
    for ch in DANGEROUS:
        assert ch not in line
    for spelled in ("\\u009b", "\\u007f", "\\u061c", "\\u200e", "\\u2028", "\\u202e", "\\u2066"):
        assert spelled in line
    assert json.loads(line)["output"] == "a" + "b".join(DANGEROUS) + "c"


def test_transcript_file_keeps_ordinary_non_ascii_text_raw(tmp_path):
    from dirtywork.transcript import Transcript
    path = tmp_path / "t.jsonl"
    text = "caf\u00e9 \u4e16\u754c \U0001f468\u200d\U0001f469"
    t = Transcript(path)
    t.write("tool_result", output=text)
    t.close()
    line = path.read_text(encoding="utf-8").strip()
    assert text in line
    assert json.loads(line)["output"] == text


def test_safe_json_round_trips_random_strings():
    rng = random.Random(20261211)
    alphabet = list("abc XYZ019 \t\n\r") + list(DANGEROUS) + ['"', "\\", "\x00", "\x1b", "\u00e9", "\u4e16", "\u200d", "\U0001f600"]
    for _ in range(300):
        s = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 40)))
        out = termtext.safe_json(json.dumps(s, ensure_ascii=False))
        assert json.loads(out) == s
        assert not any(ch in out for ch in DANGEROUS)
