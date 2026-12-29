"""M1-W6 step 4: Ctrl-C on `runs export` ends with one message on stderr and exit 130, not a traceback."""
from __future__ import annotations

import pytest

from dirtywork import rundir, runs
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import RunArtifacts
from tests.test_export_finishes_interrupted_resume import _exporting, _prior, _prior_is_back, kept_notice
from tests.test_export_lock_and_index import _env
from tests.test_runs import _export_args, repo  # noqa: F401

MESSAGE = ("interrupted: 'runs export' of 'slug1' did not finish. If the worktree is missing the work, "
           "run this command again; the docker volume is kept until an export has finished\n")


def finish_text(slug, wt, volume=None, kept=None):
    text = (f"the work of '{slug}' is exported into {wt}, but the last steps did not finish. "
            f"If git status there looks wrong, run: git -C {wt} read-tree HEAD.")
    if volume:
        text += f" If docker volume {volume} still exists, remove it with: docker volume rm {volume}."
        text += (f" If docker says that the volume is in use, first remove the leftover containers with "
                 f"'docker rm -f dw-{slug} dw-{slug}-export'.")
    if kept:
        text += f" Earlier content of the worktree is at {kept}."
    return text


def _after(wt, *, volume=True, kept=None):
    return f"interrupted: {finish_text('slug1', wt, 'dw-slug1-work' if volume else None, kept)}\n"


def _interrupted(*a, **kw):
    raise KeyboardInterrupt


def _volume_rms(calls):
    return [c for c in calls if c[:2] == ["volume", "rm"]]


def _check(capsys, expected):
    captured = capsys.readouterr()
    assert captured.err == expected and captured.out == ""


def test_interrupt_inside_the_export_gives_the_before_message_and_130_and_frees_the_lock(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, MESSAGE)
    assert _volume_rms(calls) == []
    monkeypatch.setattr(runs.export, "export_run", lambda cfg, **kw: RunArtifacts(export_status="ok"))
    assert runs.cmd_export(_export_args("slug1")) == 0


def test_interrupt_after_the_export_returned_ok_keeps_the_work_and_the_volume(tmp_path, repo, monkeypatch, capsys):
    def exporting(cfg, *, worktree, **kw):
        (worktree / "new.txt").write_text("exported")
        return RunArtifacts(export_status="ok")

    wt, _, calls = _env(tmp_path, repo, monkeypatch, exporting, fake_read_tree=False)
    monkeypatch.setattr(runs.workspace, "host_read_tree", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, _after(wt))
    assert (wt / "new.txt").read_text() == "exported"
    assert _volume_rms(calls) == []


def test_interrupt_in_stash_mode_gives_the_message_and_puts_the_prior_content_back(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch, _interrupted, resumed_from="prev", export_status="export_failed: x")
    _prior(wt)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, MESSAGE)
    assert _prior_is_back(wt) and not stash_dir_for(wt, "slug1").exists()
    assert _volume_rms(calls) == []


def test_interrupt_in_update_run_json_after_a_good_export_names_the_volume(tmp_path, repo, monkeypatch, capsys):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, _after(wt))
    assert _volume_rms(calls) == []


def test_the_after_message_has_no_volume_sentence_with_keep_volume(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1", keep_volume=True)) == 130
    _check(capsys, _after(wt, volume=False))


def test_the_after_message_names_the_stash_folder_in_stash_mode(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), resumed_from="prev", export_status="export_failed: x")
    _prior(wt)
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    kept = stash_dir_for(wt, "slug1")
    _check(capsys, _after(wt, kept=kept))
    assert (kept / "old.txt").read_text() == "prior"


def test_interrupt_after_a_failed_export_gives_the_before_message(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"))
    monkeypatch.setattr(rundir, "update_run_json", _interrupted)
    assert runs.cmd_export(_export_args("slug1")) == 130
    _check(capsys, MESSAGE)


def test_a_leftover_stash_folder_is_named_in_the_notice_and_left_alone(tmp_path, repo, monkeypatch, capsys):
    wt, _, _ = _env(tmp_path, repo, monkeypatch, _exporting(), resumed_from="prev", export_status="export_failed: x")
    kept = stash_dir_for(wt, "slug1")
    kept.mkdir()
    (kept / "old.txt").write_text("prior")
    assert runs.cmd_export(_export_args("slug1")) == 0
    out = capsys.readouterr().out
    assert kept_notice(kept) in out.splitlines()
    assert (kept / "old.txt").read_text() == "prior" and (wt / "new.txt").read_text() == "exported"


def _disk_full(*a, **kw):
    raise OSError("disk full")


# target, fake, exit code, stderr without the note, what goes before the note, whether "." stays without one
NOTE_CASES = {
    "interrupted": (runs.export, "export_run", _interrupted, 130, MESSAGE.rstrip("\n"), "."),
    "run-json": (rundir, "update_run_json", _disk_full, 2,
                 "error: cannot update run metadata: disk full; docker volume dw-slug1-work is kept.", ""),
    "export-failed": (runs.export, "export_run",
                      lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"), 1,
                      "error: export failed: export_failed: x\n"
                      "the volume was kept, so this command can be retried after raising a limit", "."),
}


# regression guard: without a stash the interrupted and the export-failed texts are unchanged
@pytest.mark.parametrize("stash", [False, True])
@pytest.mark.parametrize("module,name,fake,rc,text,period", NOTE_CASES.values(), ids=NOTE_CASES)
def test_a_message_that_can_leave_the_stash_behind_names_it(
        tmp_path, repo, monkeypatch, capsys, module, name, fake, rc, text, period, stash):
    wt, _, calls = _env(tmp_path, repo, monkeypatch)
    monkeypatch.setattr(module, name, fake)
    kept = stash_dir_for(wt, "slug1")
    if stash:
        kept.mkdir()
        text += f"{period} Earlier content of the worktree is at {kept}."
    assert runs.cmd_export(_export_args("slug1")) == rc
    assert capsys.readouterr().err == text + "\n"
    assert _volume_rms(calls) == []
