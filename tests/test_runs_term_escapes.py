from __future__ import annotations

import argparse
import json
import re

from dirtywork import rundir, runs

from .fake_docker import no_docker
from .platform_helpers import WINDOWS, storable

# ESC ] 52 (clipboard), ESC [ 2 J (clear screen), a bare CR, a C1 byte (CSI as 0x9b).
EVIL = "a\x1b]52;c;ZXZpbA==\x07b\x1b[2Jc\rd\u009be"
RAW_CONTROL = re.compile("[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]|\r(?!\n)")


def _setup(tmp_path, monkeypatch, data=None, events=None, patch=None):
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    run_dir = tmp_path / "runs" / "s1"
    run_dir.mkdir(parents=True)
    body = {"status": "completed", "task": EVIL, "note": EVIL, "files_changed": [EVIL]}
    body.update(data or {})
    (run_dir / "run.json").write_text(json.dumps(body))
    if events is not None:
        (run_dir / "transcript.jsonl").write_text(
            "".join(json.dumps(e) + "\n" for e in events))
    if patch is not None:
        (run_dir / "diff.patch").write_bytes(patch.encode("utf-8"))


def _show(capsys, **kw):
    assert runs.cmd_show(argparse.Namespace(slug="s1", **kw)) == 0
    return capsys.readouterr().out


def test_safe_text_keeps_newline_and_tab_and_shows_the_rest():
    assert runs._safe_text("a\tb\nc") == "a\tb\nc"
    assert runs._safe_text("\x1b\r\x7f\u009b") == "\\x1b\\x0d\\x7f\\x9b"


def test_safe_text_keeps_cr_before_lf_and_shows_a_bare_cr():
    assert runs._safe_text("+a\r\n+b\r\n") == "+a\r\n+b\r\n"
    assert runs._safe_text("a\rb\r") == "a\\x0db\\x0d"
    assert runs._safe_text("a\r\r\nb") == "a\\x0d\r\nb"


def test_list_table_has_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    no_docker(monkeypatch)
    _setup(tmp_path, monkeypatch, data={"branch": EVIL, "started": EVIL})
    folder = tmp_path / "runs" / storable("s\x1b[2J2")
    folder.mkdir()
    (folder / "run.json").write_text("{")
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    out = capsys.readouterr().out
    assert "\\x1b]52" in out and ("s\\x9b[2J2" if WINDOWS else "s\\x1b[2J2") in out
    assert not RAW_CONTROL.search(out)


def test_show_summary_and_json_dump_have_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, data={"stuck_on": {"command": EVIL}, "x": "\x7f"})
    out = _show(capsys)
    assert not RAW_CONTROL.search(out)
    assert "files_changed: 1 (a\\x1b]52" in out
    assert "\\x1b[2Jc\\x0dd\\x9be" in out


def test_show_timeline_has_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    events = [
        {"event": "tool_result", "tool": EVIL, "args": EVIL, "result": "ok"},
        {"event": "guardrail_block", "tool": EVIL, "reason": EVIL},
        {"event": "sandbox_reset", "reason": EVIL, "strays": [EVIL]},
        {"event": "firewall_denial", "tool": EVIL, "reason_code": EVIL, "reason_class": EVIL},
    ]
    _setup(tmp_path, monkeypatch, events=events)
    out = _show(capsys)
    assert "\\x1b]52" in out
    assert not RAW_CONTROL.search(out)


def test_show_diff_has_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, patch="+" + EVIL + "\n")
    out = _show(capsys, diff=True)
    assert "+a\\x1b]52" in out
    assert not RAW_CONTROL.search(out)


def test_show_markdown_stdout_has_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    events = [{"event": "tool_result", "tool": "bash", "args": EVIL, "result": EVIL},
              {"event": "run_end", "status": EVIL}]
    _setup(tmp_path, monkeypatch, data={"error": EVIL}, events=events, patch=EVIL)
    out = _show(capsys, markdown=True, diff=True)
    assert "\\x1b[2J" in out
    assert not RAW_CONTROL.search(out)


def test_show_markdown_firewall_denial_has_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    events = [{"event": "firewall_denial", "tool": EVIL, "reason_code": EVIL, "reason_class": EVIL}]
    _setup(tmp_path, monkeypatch, data={"task": "t", "note": "n", "files_changed": []}, events=events)
    out = _show(capsys, markdown=True)
    assert "firewall_denial" in out and "\\x1b]52" in out
    assert not RAW_CONTROL.search(out)


def test_show_markdown_out_file_has_no_raw_control_bytes(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, patch=EVIL)
    target = tmp_path / "run.md"
    _show(capsys, markdown=True, diff=True, out=str(target))
    text = target.read_text(encoding="utf-8")
    assert "\\x1b]52" in text
    assert not RAW_CONTROL.search(text)


BIDI = "x\u202ey\u2066z\u2028w"
RAW_BIDI = re.compile("[\u061c\u200e\u200f\u2028-\u202e\u2066-\u2069]")


def test_safe_text_spells_out_bidi_controls_but_not_zero_width_joiners():
    assert runs._safe_text(BIDI) == "x\\u202ey\\u2066z\\u2028w"
    assert runs._safe_text("\u061c\u200e\u200f\u2069") == "\\u061c\\u200e\\u200f\\u2069"
    assert runs._safe_text("a\u200b\u200c\u200db") == "a\u200b\u200c\u200db"


def test_safe_line_spells_out_line_breaks():
    assert runs._safe_line("a\nb\r\nc\rd") == "a\\nb\\nc\\x0dd"


def test_show_plain_spells_out_bidi_in_note_task_and_diff(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, data={"task": BIDI, "note": BIDI}, patch="+" + BIDI + "\n")
    out = _show(capsys, diff=True)
    assert "\\u202e" in out and "\\u2066" in out and "\\u2028" in out
    assert not RAW_BIDI.search(out)


def test_show_markdown_spells_out_bidi_in_note_task_and_diff(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, data={"task": BIDI, "note": BIDI}, patch="+" + BIDI + "\n")
    out = _show(capsys, markdown=True, diff=True)
    assert "\\u202e" in out and "\\u2066" in out
    assert not RAW_BIDI.search(out)


def test_zero_width_joiner_passes_through(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, data={"task": "a\u200db"})
    assert "task: a\u200db" in _show(capsys)


def test_summary_field_with_a_newline_stays_on_one_line(tmp_path, monkeypatch, capsys):
    # stuck_on.command is the command the worker ran when it got stuck: worker text.
    _setup(tmp_path, monkeypatch, data={"stuck_on": {"command": "ls\nrm -rf x"}})
    out = _show(capsys)
    assert "stuck_on: ls\\nrm -rf x\n" in out


def test_timeline_line_with_a_newline_in_raw_string_args_stays_on_one_line(tmp_path, monkeypatch, capsys):
    events = [{"event": "tool_result", "tool": "bash", "args": "ls\nFAKE LINE", "result": "ok"}]
    _setup(tmp_path, monkeypatch, events=events)
    out = _show(capsys)
    assert "ls\\nFAKE LINE" in out
    assert not any(line.startswith("FAKE LINE") for line in out.splitlines())


def test_list_cell_with_a_newline_adds_no_row(tmp_path, monkeypatch, capsys):
    no_docker(monkeypatch)
    _setup(tmp_path, monkeypatch, data={"branch": "a\nfake-row\r\nb"})
    assert runs.cmd_list(argparse.Namespace(json=False)) == 0
    out = capsys.readouterr().out
    assert len(out.splitlines()) == 2
    assert "a\\nfake-row\\nb" in out


def test_lone_cr_in_the_diff_file_is_spelled_out(tmp_path, monkeypatch, capsys):
    _setup(tmp_path, monkeypatch, patch="+one\rtwo\n")
    assert "+one\\x0dtwo" in _show(capsys, diff=True)
    assert "+one\\x0dtwo" in _show(capsys, markdown=True, diff=True)
