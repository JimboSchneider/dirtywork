"""`dirtywork runs ...` — inspect and clean up finished runs (spec SP3 section 4).

Everything here reads what a run left behind (`~/.dirtywork/runs/<slug>/`:
`run.json`, `transcript.jsonl`, `diff.patch`) plus, best effort, the docker and
git state around it. Nothing in this module ever starts a model run, and no
docker/git failure here is fatal to the command as a whole: a run directory is
the source of truth, the rest is decoration.

RUNS_DIR is read through the `rundir` module (`rundir.RUNS_DIR`) rather than
imported by value, so tests can point it at a tmp_path.
"""
from __future__ import annotations

import contextlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import rundir, workspace
from .review import (NotRunning, StillRunning, closed_status, effective_run_status, end_dead_run, process_state,
                     record_note, record_verdict, start_review)
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
                     load_prior_run, no_finished_export, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo, worktree_state_and_later,
                     occupied_ways_on, volume_in_use_note, later_run_in_worktree, may_hold,
                     correct_resumed_by, holds_unproven_work, live_run_in_worktree, owner_of_borrowed_worktree,
                     never_started_refusal, never_started_way_on, worker_never_started)
from .sandbox import docker_args, docker_cli, export
from .tools import is_timeout_result
from .workspace import WorkspaceError, host_worktree_dirty, snapshot_worktree

COLUMN_GAP = "  "
LIST_COLUMNS = ("slug", "status", "activity_state", "started", "resumed", "branch", "worktree",
                "container", "volume")
SHOW_FIELDS = ("slug", "status", "sandbox", "task", "model", "provider",
               "context_window", "reasoning_effort", "turns",
               "resumed_from", "resumed_by", "batch", "branch", "worktree", "started", "ended",
               "stuck_on", "files_changed", "verify", "trimmed_turns", "timeouts")
TASK_PREVIEW_CHARS = 200
from .termtext import (CONTROL_CHARS as _CONTROL_CHARS, safe_line as _safe_line, safe_text as _safe_text,
                       tell as _tell)


class RunsError(Exception):
    """A `runs` subcommand refusal that maps to exit 2 (bad slug, unreadable
    run.json, a run this command cannot act on)."""


def format_table(columns, rows) -> str:
    """Fixed-width table: upper-case header, one line per row, every column
    padded to its widest cell. Shared with `dirtywork bench summarize` so both
    CLIs render identically."""
    widths = {c: max([len(c)] + [len(str(r.get(c, ""))) for r in rows]) for c in columns}
    lines = [COLUMN_GAP.join(str(c).upper().ljust(widths[c]) for c in columns).rstrip()]
    for row in rows:
        lines.append(COLUMN_GAP.join(str(row.get(c, "")).ljust(widths[c]) for c in columns).rstrip())
    return "\n".join(lines)


def _run_dir_for(slug: str) -> Path:
    """`<RUNS_DIR>/<slug>` via the ONE shared rule (rundir.run_dir_for, spec
    §4.1), re-raised as the RunsError every `dirtywork runs` subcommand
    reports. RUNS_DIR is read from the module here (not captured at import) so
    a test can point it at a tmp_path."""
    try:
        return rundir.run_dir_for(slug, Path(rundir.RUNS_DIR))
    except rundir.RunDirError as e:
        raise RunsError(str(e))


def _existing_run_dir(slug: str) -> Path:
    """`_run_dir_for(slug)`, but also requires the directory to exist — the
    'no such run' RunsError every single-run subcommand raises, worded
    identically everywhere (including `cmd_snapshot`, which can't use
    `_open_run` below because it needs `resume.load_prior_run`'s stricter
    validation instead of `_open_run`'s bare "is a dict")."""
    run_dir = _run_dir_for(slug)
    if not run_dir.is_dir():
        raise RunsError(f"no such run '{slug}' under {rundir.RUNS_DIR}")
    return run_dir


def _open_run(slug: str):
    """(run_dir, run.json dict) or RunsError — the one lookup every single-run
    subcommand uses, so 'no such run' reads identically everywhere."""
    run_dir = _existing_run_dir(slug)
    try:
        data = rundir.read_run_json(run_dir)
    except (OSError, ValueError) as e:
        raise RunsError(f"cannot read run.json for '{slug}': {e}")
    if not isinstance(data, dict):
        raise RunsError(f"run.json for '{slug}' is not a JSON object")
    return run_dir, data


def _docker_state():
    """(container_states: dict[name, state], volume_names: set[str]), both
    best effort: any docker failure yields empty results so the command still
    prints every run instead of dying on a missing daemon."""
    containers, volumes = {}, set()
    try:
        cp = docker_cli.run(["ps", "-a", "--format", "{{.Names}}\t{{.State}}",
                             "--filter", "label=dirtywork.run"], timeout=docker_cli.T_QUERY)
        if cp.returncode == 0:
            for line in cp.output.decode("utf-8", errors="replace").splitlines():
                if "\t" in line:
                    name, state = line.split("\t", 1)
                    containers[name.strip()] = state.strip()
    except Exception:
        pass
    try:
        cp = docker_cli.run(["volume", "ls", "--format", "{{.Name}}",
                             "--filter", "label=dirtywork.run"], timeout=docker_cli.T_QUERY)
        if cp.returncode == 0:
            volumes = {ln.strip() for ln in cp.output.decode("utf-8", errors="replace").splitlines()
                       if ln.strip()}
    except Exception:
        pass
    return containers, volumes


def _worktree_present(repo, worktree):
    """True/False if git could be asked, None if it could not."""
    if not repo or not worktree:
        return None
    try:
        cp = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"],
                            capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if cp.returncode != 0:
        return None
    paths = [ln.split(" ", 1)[1] for ln in cp.stdout.splitlines() if ln.startswith("worktree ")]
    try:
        resolved = {str(Path(p).resolve()) for p in paths}
        return str(Path(worktree).resolve()) in resolved
    except OSError:
        return None


def _resumed_mark(data: dict) -> str:
    """How `runs list` marks a run that is part of a resume chain: `from <slug>`
    for a resumed run, `by <slug>` for one that was later resumed, both when a
    run sits in the middle of a chain."""
    marks = []
    if data.get("resumed_from"):
        marks.append(f"from {data['resumed_from']}")
    if data.get("resumed_by"):
        marks.append(f"by {data['resumed_by']}")
    return ", ".join(marks) if marks else "-"


def _same_repo(recorded, wanted: str) -> bool:
    """Whether a run's `repo` is the folder `wanted`, also through a link or in other letter case."""
    if not isinstance(recorded, str):
        return False
    try:
        return os.path.samefile(recorded, wanted)
    except (OSError, ValueError):
        return recorded == wanted       # the folder is gone, its runs are not


def cmd_list(args) -> int:
    repo, wanted_batch = getattr(args, "repo", None), getattr(args, "batch", None)
    if repo is not None:
        repo = os.path.realpath(os.path.expanduser(repo))
    filtered = repo is not None or wanted_batch is not None
    containers, volumes = _docker_state()
    rows = []
    for run_dir in rundir.iter_run_dirs(rundir.RUNS_DIR):
        slug = run_dir.name
        try:
            data = rundir.read_run_json(run_dir)
            if not isinstance(data, dict):
                raise ValueError("run.json is not a JSON object")
        except (OSError, ValueError) as e:
            if not filtered:    # whose run this was cannot be read either
                rows.append({"slug": slug, "status": "?", "activity_state": "unknown", "started": "?",
                             "resumed": "?", "repo": None, "batch": None, "branch": "?", "worktree": "?",
                             "container": "?", "volume": "?", "error": f"unreadable run.json: {e}"})
            continue
        batch = rundir.recorded_batch(data)
        if (repo is not None and not _same_repo(data.get("repo"), repo)
                or wanted_batch is not None and batch != wanted_batch):
            continue
        present = _worktree_present(data.get("repo", ""), data.get("worktree", ""))
        container_name = data.get("container")
        volume_name = data.get("volume")
        status, activity_state = effective_run_status(data, run_dir=run_dir)
        rows.append({
            "slug": slug,
            "status": status,
            "activity_state": activity_state,
            "started": data.get("started", "?"),
            "resumed": _resumed_mark(data),
            "resumed_from": data.get("resumed_from"),
            "resumed_by": data.get("resumed_by"),
            "repo": data.get("repo"),
            "batch": batch,
            "branch": data.get("branch", "?"),
            "worktree": "?" if present is None else ("yes" if present else "no"),
            "container": containers.get(container_name, "-") if container_name else "-",
            "volume": ("present" if volume_name in volumes else "absent") if volume_name else "-",
        })
    none_found = ("no runs found" + (f" for {_safe_line(repo)}" if repo is not None else "")
                  + (f" in batch '{_safe_line(wanted_batch)}'" if wanted_batch is not None else ""))
    if getattr(args, "json", False):
        if filtered and not rows:
            _tell(none_found)
        print(json.dumps(rows, indent=2))
        return 0
    if not rows:
        print(none_found)
        return 0
    columns = LIST_COLUMNS
    if any(r["batch"] for r in rows):
        columns += ("batch",)
        rows = [{**r, "batch": r["batch"] or "-"} for r in rows]
    print(format_table(columns, [{c: _safe_line(str(r.get(c, ""))) for c in columns} for r in rows]))
    return 0


def _uid_gid():
    """Same rule DockerSandbox.start uses: the invoking user."""
    return os.getuid(), os.getgid()


def _export_status_update(data: dict, run_dir: Path, export_status: str) -> str:
    """What `status` becomes after a re-export, mirroring `review.final_status`:
    an export result only ever replaces a status that was ABOUT the export. A run
    that ended `budget_exceeded` or `timeout` keeps that status — the export is not
    why it ended. A run left 'running' by a crash first gets the end its transcript
    records, and the export result then applies to that end as to any other; with no
    recorded end it is 'interrupted', whatever the export does."""
    previous = data.get("status")
    if previous == "running":
        previous = closed_status(data, run_dir=run_dir)
    if export_status == "ok":
        return "completed" if previous in (None, "", "export_failed") else previous
    return "export_failed" if previous in (None, "", "completed") else previous


def _summary_value(key: str, data: dict) -> str:
    value = data.get(key)
    if value is None or value == "" or value == []:
        return "-"
    # Structured end-of-run evidence: the plain view shows the one thing an
    # operator scans for, not the whole object (the JSON dump below has it all).
    if key == "stuck_on" and isinstance(value, dict):
        return str(value.get("command") or "-")
    if key == "files_changed" and isinstance(value, list):
        head = ", ".join(str(p) for p in value[:3])
        tail = ", ..." if len(value) > 3 else ""
        return f"{len(value)} ({head}{tail})"
    if key == "verify" and isinstance(value, dict):
        state = "passed" if value.get("passed") else "failed"
        return f"{state} (exit {value.get('exit_code')})"
    if key == "context_window":
        # 0.9: the number alone cannot be read -- 32768 may be the model's real
        # window or the fallback nobody chose. The source says which. A run.json
        # written before 0.9 has no source and renders the bare number.
        source = data.get("context_window_source")
        return f"{value} ({source})" if source else str(value)
    text = str(value)
    if key == "task" and len(text) > TASK_PREVIEW_CHARS:
        text = text[:TASK_PREVIEW_CHARS].replace("\n", " ") + " ... (full text below)"
    return text.replace("\n", " ") if key == "task" else text


def read_transcript_events(path) -> tuple:
    """(events, error) -- the one transcript parser in this module. Both
    renderers of `runs show` (the text timeline and the Markdown document) read
    the file through here, so what counts as an event is decided once. A missing
    transcript is not an error (a run that died in preflight never wrote one); an
    unreadable one yields no events plus the message to report."""
    path = Path(path)
    if not path.is_file():
        return [], None
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError as e:
        return [], str(e)
    events = []
    for line in text.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events, None


def _tool_result_outcome(result_text, tool=None) -> str:
    """'timed out' / ERROR / BLOCKED / 'not finished' / ok, from the tool
    result's leading token -- the one classification both the text timeline
    and the Markdown export use, composed into `[{outcome}]` by each. The
    timeout class is checked FIRST because a timed-out result also starts
    with ERROR, and "the command never finished, so its result is unknown"
    is a different thing to an operator than "the command failed" (spec
    §4.3). No emoji, one rule, both views. Since 1.0 a `finish` result other
    than `run finished` is `not finished` (#60 §4)."""
    text = str(result_text or "")
    if tool == "finish" and text != "run finished":
        return "not finished"
    if is_timeout_result(text):
        return "timed out"
    if text.startswith("ERROR"):
        return "ERROR"
    if text.startswith("BLOCKED"):
        return "BLOCKED"
    return "ok"


# The events that say a tool call was refused: the old guardrail's and the Worker Action Firewall's.
REFUSAL_EVENTS = ("guardrail_block", "firewall_denial")


def _refusal_why(event: dict) -> str:
    """Why a refusal event's call was refused."""
    if event.get("event") == "guardrail_block":
        return str(event.get("reason", ""))
    return f"{event.get('reason_code', '')} ({event.get('reason_class', '')})"


def _timeline_line(event: dict) -> str:
    ts = event.get("ts", "")
    name = str(event.get("event", ""))
    if name == "tool_result":
        result = str(event.get("result", ""))
        tool = event.get("tool") or "(malformed call)"
        outcome = _tool_result_outcome(result, event.get("tool"))  # the raw tool, never the "(malformed call)" fallback
        suffix = " +follow_up" if "follow_up" in event else ""
        return (f"{ts}  {name:<15} {tool:<12} {str(event.get('args', ''))[:80]:<80} "
                f"[{outcome}]{suffix}")
    if name == "assistant":
        tools = ",".join(str(tc.get("name")) for tc in (event.get("tool_calls") or [])
                         if isinstance(tc, dict))
        sent_as = f" (sent as: {event['placeholder']})" if event.get("placeholder") else ""
        return f"{ts}  {name:<15} " + (f"tools: {tools}" if tools else "text reply") + sent_as
    if name == "nudge":
        return f"{ts}  {name:<15} kind={event.get('kind', '')} turn={event.get('turn', '')}"
    if name in REFUSAL_EVENTS:
        return f"{ts}  {name:<15} {event.get('tool', '')}: {_refusal_why(event)[:120]}"
    if name == "sandbox_reset":
        reason = str(event.get('reason', ''))
        strays = event.get("strays") or []
        if strays:
            return f"{ts}  {name:<15} {reason[:120]} — strays: {'; '.join(strays)[:120]}"
        return f"{ts}  {name:<15} {reason[:120]}"
    if name == "stray_kill":
        strays = event.get("strays") or []
        n = event.get("strays_total") or len(strays)
        return f"{ts}  {name:<15} {n} killed — " + "; ".join(strays)[:120]
    if name == "run_end":
        return f"{ts}  {name:<15} status={event.get('status', '')} turns={event.get('turns', '')}"
    return f"{ts}  {name}"


MD_HEADER_FIELDS = ("status", "task", "model", "provider", "context_window",
                    "reasoning_effort", "sandbox", "turns", "base_commit", "branch",
                    "worktree", "resumed_from", "resumed_by", "batch")
MD_VERDICT_FIELDS = ("verdict", "note")
# `trimmed_turns` and `timeouts` (0.9) are ints that are meaningful at 0, and
# _md_result's loop prints anything not None/"" -- so they render "0" rather
# than disappearing, which is the point: "nothing was trimmed" and "nothing
# timed out" are facts worth reading.
MD_RESULT_FIELDS = ("status", "error", "export_status", "finalize_error",
                    "watchdog_violation", "trimmed_turns", "timeouts",
                    "truncations", "changed", "changed_reason")
MD_ARGS_CHARS = 200      # the transcript already caps `args` at 500
MD_RESULT_CHARS = 2000   # the transcript's preview cap for model/tool-authored results; finish is exempt (#60)


def _md_trim(value, limit: int) -> str:
    text = str(value)
    return text if len(text) <= limit else text[:limit] + " ... [truncated]"


def _md_code(value, limit: int) -> str:
    """CommonMark code span; `_md_inline` would HTML-escape and break on a backtick."""
    text = _md_trim(value, limit).replace("\r\n", " ").replace("\n", " ")
    # Determine fence length needed (longest backtick run + 1)
    longest = max([len(m) for m in re.findall(r"`+", text)] or [0])
    delim = "`" * (longest + 1)
    # Use spaced delimiters when len(delim) > 1 or text starts/ends with backtick
    if len(delim) > 1 or text.startswith("`") or text.endswith("`"):
        return f"{delim} {text} {delim}"
    else:
        return f"{delim}{text}{delim}"


def _md_fence(text: str) -> str:
    """A fence longer than any backtick run inside `text` -- a tool result (or a
    diff of a Markdown file) may itself contain a fence and would otherwise close
    the block early."""
    longest = max([len(m) for m in re.findall(r"`+", text)] or [0])
    return "`" * max(3, longest + 1)


def _md_block(text: str, lang: str = "") -> list:
    fence = _md_fence(text)
    return [f"{fence}{lang}", text, fence, ""]


def _md_inline(value, limit: int) -> str:
    """Model/tool output that lands in an inline Markdown or HTML context (a
    <summary> line, a blockquote callout): trimmed, then HTML-escaped, because
    tool arguments and guardrail reasons routinely contain `<` and `&`. Text
    that lands inside a fenced block is NOT escaped -- a fence is already
    literal, and escaping there would print `&lt;` to the reader. `quote=False`:
    this is element text, never an attribute value, and JSON arguments are full
    of quotes that would otherwise render as `&quot;` noise. Newlines collapse
    to spaces: a blank line inside a tool's `args` would otherwise open a
    second paragraph inside a <summary>/<details> element and break it."""
    text = _md_trim(value, limit).replace("\r\n", "\n").replace("\n", " ")
    return html.escape(text, quote=False)


def _md_event_lines(event: dict) -> list:
    """One non-assistant timeline event as Markdown: tool results become
    collapsible <details> blocks, harness events become blockquote callouts."""
    name = str(event.get("event", ""))
    if name == "tool_result":
        tool = event.get("tool") or "(malformed call)"
        result = str(event.get("result", ""))
        outcome = _tool_result_outcome(result, event.get("tool"))  # the raw tool, never the "(malformed call)" fallback
        summary = (f"{html.escape(str(tool), quote=False)}"
                   f"({_md_inline(event.get('args', ''), MD_ARGS_CHARS)}) [{outcome}]")
        lines = ["<details>", f"<summary>{summary}</summary>", ""]
        # Spec #60 §4/§6.3: the finish result is harness-authored, bounded and
        # recorded in full; trimming it here would reproduce the truncation the
        # transcript no longer has.
        lines += _md_block(result if event.get("tool") == "finish" else _md_trim(result, MD_RESULT_CHARS))
        lines += ["</details>", ""]
        if "follow_up" in event:
            # Spec #60 §6.3 (v4): verify output and the operator's command can
            # hold fences, `>`, headings or HTML -- a fence longer than any
            # backtick run inside is the only rendering that survives them.
            lines += ["> **harness → model:**", ""]
            lines += _md_block(str(event["follow_up"]))
        return lines
    if name == "nudge":
        return [f"> **nudge** `{event.get('kind', '')}` (turn {event.get('turn', '')})", ""]
    if name in REFUSAL_EVENTS:
        # _md_code: the tool name is the model's own text and may hold a backtick or a line break
        return [f"> **{name}** {_md_code(event.get('tool', ''), MD_ARGS_CHARS)}: "
                f"{_md_inline(_refusal_why(event), MD_ARGS_CHARS)}", ""]
    if name == "sandbox_reset":
        reason = _md_inline(event.get('reason', ''), MD_ARGS_CHARS)
        strays = event.get("strays") or []
        if strays:
            stray_str = ", ".join(_md_code(s, MD_ARGS_CHARS) for s in strays)
            return [f"> **sandbox_reset**: {reason} — strays: {stray_str}", ""]
        return [f"> **sandbox_reset**: {reason}", ""]
    if name == "stray_kill":
        strays = event.get("strays") or []
        n = event.get("strays_total") or len(strays)
        strays_str = ", ".join(_md_code(s, MD_ARGS_CHARS) for s in strays)
        m = event.get("locks_removed_total") or len(event.get("locks_removed") or [])
        locks_msg = ""
        if m:
            lock_word = "file" if m == 1 else "files"
            locks_msg = f", {m} lock {lock_word} removed"
        return [f"> **stray_kill**: {n} process{'' if n == 1 else 'es'} killed — {strays_str}{locks_msg}", ""]
    return []


_MD_FENCE_LINE_RE = re.compile(r"^ {0,3}(`{3,}|~{3,})", re.MULTILINE)


def _balance_fences(text: str) -> str:
    """An assistant reply is emitted into the Markdown document raw -- it is
    already the reader's own Markdown. An odd number of fence-opening lines
    means the last one was never closed, and everything the exporter appends
    after it (later turns, the `## Result` section) would be swallowed into
    that code block. Close it explicitly instead, with a fence of the same
    char/length as the unclosed opener."""
    openers = _MD_FENCE_LINE_RE.findall(text)
    if len(openers) % 2 == 0:
        return text
    closer = openers[-1]
    return f"{text}\n{closer}\n\n_[fence auto-closed by the exporter]_"


def _md_timeline(events: list) -> list:
    """`## Timeline`, one `### Turn N` per assistant event; every other event is
    rendered under the turn it followed."""
    lines = ["## Timeline", ""]
    turn = 0
    for event in events:
        name = str(event.get("event", ""))
        if name in ("run_start", "run_end"):
            continue
        if name == "assistant":
            turn += 1
            lines += [f"### Turn {turn}", ""]
            text = str(event.get("text") or "").strip()
            if text:
                lines += [_balance_fences(text), ""]
            tool_calls = [tc for tc in (event.get("tool_calls") or []) if isinstance(tc, dict)]
            if tool_calls:
                # One bullet per call, independent of whether a matching
                # tool_result was ever recorded: a run that aborts mid-call
                # (budget/sandbox error, model_error after a malformed call)
                # loses the <details> block that would normally carry the
                # command -- this is the only place it survives.
                for tc in tool_calls:
                    tool = tc.get("name") or "(unnamed tool)"
                    arguments = tc.get("arguments")
                    args_text = "-" if arguments is None else _md_inline(arguments, MD_ARGS_CHARS)
                    lines.append(f"- `{tool}` — {args_text}")
                lines.append("")
            else:
                lines += ["_text reply, no tool calls_", ""]
            if event.get("placeholder"):
                lines += [f"_(sent as: {_md_inline(event['placeholder'], MD_ARGS_CHARS)})_", ""]
            continue
        lines += _md_event_lines(event)
    if len(lines) == 2:   # nothing was appended after the '## Timeline' heading
        lines += ["_(no timeline events recorded)_", ""]
    return lines


def _last_event(events: list, name: str) -> dict:
    for event in reversed(events):
        if event.get("event") == name:
            return event
    return {}


def _final_message(events: list) -> str:
    """The run's final message, reconstructed from the transcript: run.json does
    not record it. A `finish(summary=...)` call is what the runner turned into
    `final_message`; otherwise (or when the 500-char `args` cap truncated the
    JSON) it is the last non-empty assistant reply."""
    for event in reversed(events):
        if event.get("event") == "tool_result" and event.get("tool") == "finish":
            try:
                args = json.loads(str(event.get("args") or "{}"))
            except ValueError:
                args = {}
            if isinstance(args, dict) and args.get("summary"):
                return str(args["summary"])
            break
    for event in reversed(events):
        if event.get("event") == "assistant":
            text = str(event.get("text") or "").strip()
            if text:
                return text
    return ""


def _md_result(data: dict, events: list) -> list:
    end = _last_event(events, "run_end")
    lines = ["## Result", ""]
    for key in MD_RESULT_FIELDS:
        value = data.get(key)
        if value is None:
            value = end.get(key)
        if value not in (None, ""):
            lines.append(f"- **{key}:** {str(value).splitlines()[0]}")
    lines.append("")
    verify = data.get("verify") or end.get("verify")
    if isinstance(verify, dict):
        state = "passed" if verify.get("passed") else "failed"
        lines += [f"**verify** — {state} (exit {verify.get('exit_code')}) after "
                  f"{verify.get('rounds')} round(s)", ""]
        lines += _md_block(str(verify.get("command") or ""))
        lines += _md_block(str(verify.get("output_tail") or ""))
    stuck_on = data.get("stuck_on") or end.get("stuck_on")
    if isinstance(stuck_on, dict):
        lines += [f"**stuck on** — the same failing command ran "
                  f"{stuck_on.get('repeats')} times in a row", ""]
        lines += _md_block(str(stuck_on.get("command") or ""))
        lines += _md_block(str(stuck_on.get("output") or ""))
    files_changed = data.get("files_changed") or end.get("files_changed")
    if isinstance(files_changed, list) and files_changed:
        truncated = data.get("files_changed_truncated") or end.get("files_changed_truncated")
        note = " — list truncated" if truncated else ""
        lines += [f"**files changed ({len(files_changed)}){note}**", ""]
        lines += [f"- `{_md_inline(path, MD_ARGS_CHARS)}`" for path in files_changed]
        lines.append("")
    last_tool = data.get("last_tool_result") or end.get("last_tool_result")
    if isinstance(last_tool, dict):
        lines.append(f"<details><summary>last tool result: "
                     f"{_md_inline(last_tool.get('tool'), MD_ARGS_CHARS)}"
                     f"({_md_inline(last_tool.get('args'), MD_ARGS_CHARS)})</summary>")
        lines.append("")
        lines += _md_block(str(last_tool.get("result") or ""))
        lines += ["</details>", ""]
    last_text = data.get("last_assistant_text") or end.get("last_assistant_text")
    if last_text:
        lines += ["**last assistant text**", ""]
        lines += [f"> {line}" for line in str(last_text).splitlines()] + [""]
    diff_stat = data.get("diff_stat") or end.get("diff_stat")
    if diff_stat:
        lines += ["**diff_stat**", ""] + _md_block(str(diff_stat))
    final = _final_message(events)
    lines += ["**final message**", ""]
    lines += _md_block(final) if final else ["_(none recorded)_", ""]
    return lines


def render_markdown(slug: str, data: dict, events: list, *, diff=None, error=None) -> str:
    """The whole run as one Markdown document: run.json for the header and the
    result, the transcript for the turns. Token counts come from the transcript's
    `run_end.usage` -- run.json has never carried them."""
    lines = [f"# {slug}", ""]
    for key in MD_HEADER_FIELDS:
        if key == "task":
            # The full task text gets its own section below; the header keeps a
            # one-line preview (no "(full text below)" -- there is no JSON dump here).
            # Missing/empty falls back to "-" like every other header field.
            raw_task = data.get("task")
            if not raw_task:
                lines.append("- **task:** -")
                continue
            preview = str(raw_task).replace("\n", " ")
            if len(preview) > TASK_PREVIEW_CHARS:
                preview = preview[:TASK_PREVIEW_CHARS] + " ..."
            lines.append(f"- **task:** {preview}")
            continue
        lines.append(f"- **{key}:** {_summary_value(key, data)}")
    usage = _last_event(events, "run_end").get("usage")
    usage = usage if isinstance(usage, dict) else {}
    for key in ("prompt_tokens", "completion_tokens"):
        value = usage.get(key)
        lines.append(f"- **{key}:** {'-' if value is None else value}")
    for key in MD_VERDICT_FIELDS:
        if data.get(key):
            lines.append(f"- **{key}:** {_summary_value(key, data)}")
    lines.append("")
    if error:
        lines += [f"> **transcript unreadable:** {error}", ""]
    task_text = data.get("task")
    if task_text:
        lines += ["## Task", ""] + _md_block(str(task_text))
    lines += _md_timeline(events)
    lines += _md_result(data, events)
    if diff is not None:
        # The "no diff.patch" fallback sentence is prose, not a patch -- it must
        # not be wrapped in a ```diff fence like a real patch would be.
        lines += ["## Diff", ""]
        lines += [diff, ""] if diff == NO_PATCH_NOTE else _md_block(diff, "diff")
    return _safe_text("\n".join(lines).rstrip() + "\n")


NO_PATCH_NOTE = "no diff.patch for this run (host mode, or the export never ran)"


def cmd_show(args) -> int:
    try:
        run_dir, data = _open_run(args.slug)
    except RunsError as e:
        _tell(f"error: {e}")
        return 2

    # `getattr`, not `args.x`: existing callers build a Namespace with
    # slug/diff only (tests/test_runs.py) and must keep working.
    want_diff = getattr(args, "diff", False)
    markdown = getattr(args, "markdown", False)
    out = getattr(args, "out", None)
    if out and not markdown:
        print("error: --out requires --markdown", file=sys.stderr)
        return 2

    transcript_path = run_dir / "transcript.jsonl"
    patch_path = run_dir / "diff.patch"

    if markdown:
        events, read_error = read_transcript_events(transcript_path)
        diff_text = None
        if want_diff:
            diff_text = (patch_path.read_bytes().decode("utf-8", errors="replace")
                         if patch_path.is_file() else NO_PATCH_NOTE)
        document = render_markdown(args.slug, data, events, diff=diff_text, error=read_error)
        if out:
            try:
                Path(out).write_text(document, encoding="utf-8")
            except OSError as e:
                print(f"error: cannot write '{out}': {e}", file=sys.stderr)
                return 2
            print(f"wrote {out}")
        else:
            print(document, end="")
        return 0

    for key in SHOW_FIELDS:
        print(_safe_line(f"{key}: {_summary_value(key, data)}"))
    print()
    print(_safe_text(json.dumps(data, indent=2, sort_keys=True)))

    if transcript_path.is_file():
        print("\ntimeline:")
        events, read_error = read_transcript_events(transcript_path)
        if read_error:
            print(_safe_text(f"  (cannot read transcript: {read_error})"))
        for event in events:
            print(_safe_line(_timeline_line(event)))

    if want_diff:
        if patch_path.is_file():
            print("\ndiff:")
            print(_safe_text(patch_path.read_bytes().decode("utf-8", errors="replace")))
        else:
            print(f"\n{NO_PATCH_NOTE}")
    return 0


def cmd_export(args) -> int:
    """Spec SP3 section 4: re-run the SP2 section 7 export for a run whose volume
    still exists (a crash, or `export_failed` after the operator raised a limit).
    Refuses a non-empty worktree (except that of a resumed run whose export never
    finished and that no later run came into), a still-running run, and anything that
    is not a docker-sandbox run.

    One exception to "never remove anything this invocation did not create"
    (DockerSandbox.check_name_collision): a leftover `<container>-export` from an
    interrupted export of this same run is removed first. It is the run's own
    by-product and holds no data (export_create_argv mounts the volume and the
    objects dir read-only; its tmpfs scratch is rebuilt by every export). The
    removal goes through _clean_docker_resource, so it only touches that exact
    name and only when its labels match this run and repo."""
    try:
        run_dir, data = _open_run(args.slug)
    except RunsError as e:
        _tell(f"error: {e}")
        return 2

    if data.get("sandbox") != "docker":
        _tell(f"error: run '{args.slug}' is not a docker-sandbox run; nothing to export")
        return 2
    if data.get("status") == "running" and process_state(data) == "running":
        _tell(f"error: run '{args.slug}' is still running (pid {data.get('host_pid')}); "
              f"wait for it to finish before exporting")
        return 2

    with contextlib.ExitStack() as stack:
        try:
            stack.enter_context(rundir.export_lock(run_dir))
        except rundir.ExportInProgress:
            _tell(f"error: {rundir.export_busy_text(args.slug)}")
            return 2
        except OSError as e:
            _tell(f"error: cannot lock run '{args.slug}' for export: {e}")
            return 2
        # run.json may have changed while another export held the lock
        try:
            run_dir, data = _open_run(args.slug)
        except RunsError as e:
            _tell(f"error: {e}")
            return 2
        progress: dict = {}
        try:
            return _export_locked(args, run_dir, data, progress)
        except KeyboardInterrupt:
            # The volume is removed only after the work is in the worktree (see _export_locked),
            # so nothing is lost whatever was interrupted: say where things stand, not a traceback.
            if "exported" in progress:
                worktree, volume = progress["exported"]
                note = finish_by_hand_note(worktree, args.slug, None if args.keep_volume else volume)
                _tell(f"interrupted: {note}")
            else:
                note = _and_earlier(Path(data.get("worktree", "")), args.slug)
                _tell(f"interrupted: 'runs export' of '{args.slug}' did not finish. If the worktree is "
                      f"missing the work, run this command again; the docker volume is kept until an "
                      f"export has finished{note}")
            return 130


def _and_earlier(worktree: Path, slug: str) -> str:
    """earlier_content_note as the end of a message that has no final period."""
    note = earlier_content_note(worktree, slug)
    return f".{note}" if note else ""


def _export_refusal(data: dict, slug: str, state: str, later: str | None) -> str | None:
    """Why `runs export` must not go on, or None. Changes nothing, and asks Docker nothing when the
    worktree alone settles it."""
    worktree = Path(data.get("worktree", ""))
    volume = data["volume"]
    if state == "missing":
        return f"worktree {worktree} is missing; nothing to export into"
    occupied = (f"worktree {worktree} is not empty (it holds more than the .git file); "
                f"the export refuses to overwrite work already on disk")
    if state == "occupied" and not no_finished_export(data):
        return occupied
    try:
        exists = docker_cli.volume_exists(volume)
    except Exception as e:
        return f"cannot query docker: {e}"
    kept = stash_dir_for(worktree, slug)
    if not exists:
        text = (f"volume '{volume}' does not exist -- nothing to export "
                f"(it may already have been removed by 'runs clean')")
        if state != "pristine":
            text += f". Keep what is in worktree {worktree}: it may be the only full copy of a run's work"
        if kept.exists():
            too = "" if state == "pristine" else " too"
            text += f". Keep {kept}{too}: it holds earlier content of the worktree"
        return text
    if state == "occupied":
        return f"{occupied}. {occupied_ways_on(slug, volume)}"
    move_out = (f"Docker volume {volume} still exists and may hold the work of '{slug}'. Move everything "
                f"except the .git file out of the worktree to a place you keep (do not delete it), then "
                f"run this command again")
    if state == "stash-blocked":
        return (f"worktree {worktree} is not empty and earlier content of it is also at {kept}; "
                f"this command will not merge or replace either. {move_out}")
    if state == "later-run":
        return (f"run '{later}' was started in worktree {worktree}, or exported into it, after '{slug}' was "
                f"started, so the worktree {may_hold(later)}, and this command will not "
                f"replace what is there. If '{later}' is still running, wait for it first. {move_out}")
    return None


def _export_locked(args, run_dir, data, progress) -> int:
    """The body of cmd_export, run while the export lock is held. Sets progress["exported"]
    once the work is in the worktree, for cmd_export's interrupt message."""
    volume = data.get("volume") or ""
    if not volume:
        _tell(f"error: run.json for '{args.slug}' records no volume")
        return 2
    worktree = Path(data.get("worktree", ""))
    try:
        if worker_never_started(run_dir, data):  # before docker is asked or anything is moved
            _tell(f"error: {never_started_refusal(rundir.RUNS_DIR, data, args.slug)}")
            return 2
        state, later = worktree_state_and_later(rundir.RUNS_DIR, data, args.slug)
    except OSError as e:
        _tell(f"error: cannot check worktree {worktree}: {e}")
        return 2
    refusal = _export_refusal(data, args.slug, state, later)
    if refusal:
        _tell(f"error: {refusal}")
        return 2
    aside = None
    if state == "prior":
        # A resume whose export never finished: the worktree holds earlier content, normally the
        # export the resume started from. It is moved aside just before the export.
        aside = stash_dir_for(worktree, args.slug)

    repo = Path(data["repo"])
    try:
        objects_dir = docker_cli.validate_objects_dir(repo)
    except Exception as e:
        _tell(f"error: {e}")
        return 2

    image = data.get("image") or docker_args.DEFAULT_IMAGE
    try:
        image_ref = docker_cli.resolve_image(image, pinned_digest=docker_args.pin_for(image))
    except Exception as e:
        # not _tell: docker's text here can be several lines
        print(f"error: cannot resolve image '{_safe_line(image)}': {_safe_text(str(e))}", file=sys.stderr)
        return 2

    cfg = docker_args.DockerConfig(image=image, max_patch_mb=args.max_patch_mb,
                                   keep_volume=args.keep_volume,
                                   max_worktree_mb=args.max_worktree_mb,
                                   max_worktree_files=args.max_worktree_files)
    leftover = _remove_leftover_export_container(data["repo"], args.slug)
    if leftover:
        _tell(f"removed leftover export container {leftover} from an interrupted export")
    uid, gid = _uid_gid()

    def _move_back() -> None:
        try:
            export.restore_worktree_content(worktree, aside)
        except OSError as e:
            _tell(f"warning: the worktree's earlier content could not be moved back from {aside}: {e}")

    if aside is not None:
        try:
            export.stash_worktree_content(worktree, aside)
        except OSError as e:
            left = f". Part of that content is still in {aside}" if aside.exists() else ""
            _tell(f"error: the worktree's earlier content could not be moved aside: {e}. Nothing was "
                  f"exported and docker volume {volume} is kept{left}")
            return 2
    try:
        artifacts = export.export_run(
            cfg, slug=args.slug, base_commit=data["base_commit"], worktree=worktree,
            run_dir=run_dir, objects_dir=objects_dir, image_ref=image_ref, uid=uid, gid=gid,
            repo_label=docker_args.repo_label(repo),
        )
    except BaseException:
        if aside is not None:
            _move_back()
        raise
    if aside is not None and artifacts.export_status != "ok":
        _move_back()
    if artifacts.export_status == "ok":
        progress["exported"] = (worktree, volume)

    def merge_export(data):
        data["status"] = _export_status_update(data, run_dir, artifacts.export_status)
        data["export_status"] = artifacts.export_status
        data["diff_stat"] = artifacts.diff_stat
        data["patch_path"] = artifacts.patch_path
        data["worktree_bytes"] = artifacts.worktree_bytes
        data["worktree_files"] = artifacts.worktree_files
        data["escaping_symlinks"] = artifacts.escaping_symlinks
        data["dropped_git_entries"] = artifacts.dropped_git_entries
        data["files_changed"] = artifacts.files_changed
        data["files_changed_truncated"] = artifacts.files_changed_truncated
        if artifacts.export_status == "ok":
            data["exported_at"] = datetime.now(timezone.utc).isoformat()
        return data
    try:
        rundir.update_run_json(run_dir, merge_export)
    except (OSError, ValueError) as e:
        _tell(f"error: cannot update run metadata: {e}; docker volume {volume} is kept."
              f"{earlier_content_note(worktree, args.slug)}")
        return 2

    if artifacts.export_status != "ok":
        _tell(f"error: export failed: {artifacts.export_status}")
        _tell(f"the volume was kept, so this command can be retried after raising a limit"
              f"{_and_earlier(worktree, args.slug)}")
        return 1
    try:
        workspace.host_read_tree(worktree)
    except WorkspaceError as e:
        _tell(f"warning: the work is exported into {worktree}, but its git index could not be "
              f"read: {e}; run: {workspace.read_tree_command(worktree)}")
    if not args.keep_volume:
        # export_run never removes the volume; the work is on the host and run.json
        # says so, so the volume goes last (labels are checked, as in `runs clean`).
        volume_log: list = []
        _clean_docker_resource("volume", volume, data["repo"], args.slug, volume_log)
        if any(kind == "skip-volume" for kind, _ in volume_log):
            _tell(f"warning: the work is exported, but docker volume {volume} could not be "
                  f"removed; remove it with: docker volume rm {volume}. {volume_in_use_note(args.slug)}")
    kept = stash_dir_for(worktree, args.slug)
    if kept.exists():
        print(_safe_line(
            f"earlier content of the worktree is at {kept}. Compare it with the export, then move it to a "
            f"place you keep, outside {worktree.parent}: resume, snapshot and --branch-from refuse while "
            f"it is there, and `runs clean` can delete it"))
    print(_safe_line(f"exported '{args.slug}' into {worktree}"))
    if artifacts.diff_stat:
        print(_safe_text(artifacts.diff_stat))
    return 0


def cmd_review_start(args) -> int:
    """Start review wall time explicitly, without resetting an existing timer."""
    try:
        run_dir, data = _open_run(args.slug)
        now = datetime.now(timezone.utc)
        updated = rundir.update_run_json(
            run_dir, lambda current: start_review(current, now, run_dir=run_dir))
    except (RunsError, OSError, ValueError) as e:
        _tell(f"error: {e}")
        return 2
    print(f"review timer started for '{args.slug}' at {updated['review_started_at']}")
    return 0


def cmd_verdict(args) -> int:
    """Record a decision and an explicit or timed review duration."""
    try:
        run_dir, data = _open_run(args.slug)
        now = datetime.now(timezone.utc)
        updated = rundir.update_run_json(
            run_dir, lambda current: record_verdict(
                current, args.verdict, args.note, args.review_seconds, now, run_dir=run_dir))
    except (RunsError, OSError, ValueError) as e:
        _tell(f"error: {e}")
        return 2
    print(f"recorded verdict '{args.verdict}' for '{args.slug}'")
    return 0


def cmd_note(args) -> int:
    """Record a note on its own; a later verdict keeps it unless it brings one."""
    try:
        run_dir, data = _open_run(args.slug)
        rundir.update_run_json(run_dir, lambda current: record_note(current, args.text))
    except (RunsError, OSError, ValueError) as e:
        _tell(f"error: {e}")
        return 2
    print(f"recorded note for '{args.slug}'")
    return 0


def cmd_snapshot(args) -> int:
    """Spec §6.1: commit the run worktree's current content onto the run's own
    branch, using plumbing that never runs a filter or a hook (the repo's
    ignore rules ARE applied, though, the same way `git add -A` would apply
    them). Plumbing-only by design — the review→fix loop needs a commit to branch from
    (`--branch-from @<slug>`) without asking the operator for a manual wip
    commit that their own git config would have filtered. The live-pid,
    missing/foreign-worktree and pre-resume-stash guards are
    `resume.preflight_run_worktree` — the same guards `dirtywork resume`
    applies before touching a prior run's worktree, and Task 8's
    `--branch-from @<slug>` is the third caller. The empty-tree guard lives
    inside `snapshot_worktree` itself, since that function has callers (Task
    8) that never pass through this CLI guard at all.

    Reads run.json via `resume.load_prior_run` rather than `_open_run` (which
    validates only "is a dict"): `preflight_run_worktree` indexes
    `prior["worktree"]`/`["repo"]`/`["slug"]` directly, so a malformed
    run.json must be refused with a clean RunsError/ResumeError message
    BEFORE that, not surfaced as a bare KeyError traceback. `_existing_run_dir`
    still does the slug-shape/containment/existence validation `_open_run` uses."""
    try:
        run_dir = _existing_run_dir(args.slug)
    except RunsError as e:
        _tell(f"error: {e}")
        return 2
    try:
        data = load_prior_run(run_dir)
    except ResumeError as e:
        _tell(f"error: {e}")
        return 2

    try:
        preflight_run_worktree(data, action="snapshot")
    except ResumeError as e:
        _tell(f"error: {e}")
        return 2
    # load_prior_run already required "branch" to be a str (_REQUIRED_STR_KEYS);
    # only the empty-string case still needs a check here.
    branch = data["branch"]
    if not branch:
        print(f"error: run.json for '{args.slug}' records no branch", file=sys.stderr)
        return 2
    worktree = Path(data.get("worktree", ""))

    report: dict = {}
    try:
        sha = snapshot_worktree(worktree, branch, f"wip: dirtywork run {args.slug}",
                                report=report)
    except WorkspaceError as e:
        _tell(f"error: {e}")
        return 2
    line = f"snapshot {sha} on {branch}" if sha else "nothing to snapshot"
    skipped = report.get("skipped", 0)
    if skipped:
        noun = "entry" if skipped == 1 else "entries"
        line += f" ({skipped} non-regular {noun} skipped)"
    print(_safe_line(line))
    return 0


def dispatch(args) -> int:
    """`main()` routes `dirtywork runs <sub>` here. Each later task adds one
    entry to this table and one parser block in `__main__._add_runs_parsers`."""
    if args.runs_cmd in ("clean", "end"):
        if not args.all and not args.slug:
            print(f"error: 'runs {args.runs_cmd}' needs a slug or --all", file=sys.stderr)
            return 2
        if args.all and args.slug:
            print(f"error: 'runs {args.runs_cmd}' takes a slug or --all, not both", file=sys.stderr)
            return 2
    handlers = {
        "list": cmd_list,
        "show": cmd_show,
        "export": cmd_export,
        "clean": cmd_clean,
        "end": cmd_end,
        "verdict": cmd_verdict,
        "note": cmd_note,
        "review-start": cmd_review_start,
        "snapshot": cmd_snapshot,
    }
    return handlers[args.runs_cmd](args)


def _staleness(slug: str, data: dict, force: bool):
    """(is_stale, why_not) per SP2 section 3: any status other than 'running' is
    stale; 'running' is stale only with a confirmed-dead host_pid AND --force."""
    if data.get("status") != "running":
        return True, None
    state = process_state(data)
    if state == "unconfirmed":
        return False, "status is 'running' and no usable process id is recorded to check"
    if state == "running":
        return False, f"status is 'running' and its host process ({data['host_pid']}) is alive"
    if force:
        return True, None
    dead = "status is 'running' with a dead host process"
    if no_finished_export(data):
        return False, f"{dead}{_dead_run_volume_why(slug, data)}"
    return False, f"{dead} -- {_pass_force(data, slug, 'confirm cleanup')}"


def _dead_run_volume_why(slug: str, data: dict) -> str:
    """The rest of the text for a dead run with no finished export. Docker is asked first, so no
    advice is about a volume that is not there."""
    volume = data["volume"]
    try:
        exists = docker_cli.volume_exists(volume)
    except Exception as e:
        return (f", and docker cannot be asked whether volume {volume} still exists ({e}). Try again when "
                f"docker answers; {_pass_force(data, slug, 'confirm cleanup')}")
    if exists:
        return (f"; docker volume {volume} still exists: {_keep_volume_why(slug, data)} (--force confirms "
                f"the cleanup; it {_force_does(data, slug, guarded=True)})")
    text = f"; docker volume {volume} does not exist, so there is nothing to export"
    worktree = data.get("worktree")
    try:
        holds_files = bool(worktree) and not export.worktree_is_pristine(Path(worktree))
    except OSError:  # gone, or it cannot be listed
        holds_files = bool(worktree) and Path(worktree).is_dir()
    if holds_files:
        text += f". What is in worktree {worktree} may be the only full copy of a run's work"
    return f"{text} -- {_pass_force(data, slug, 'confirm cleanup')}"


def _run_json_owned_by_current_user(run_dir: Path) -> bool:
    """SP2 section 3's ownership condition."""
    try:
        return (run_dir / "run.json").stat().st_uid == os.getuid()
    except OSError:
        return False


def _clean_docker_resource(kind: str, name: str, repo: str, slug: str, log: list,
                           *, keep_why: str | None = None) -> None:
    """kind is 'container' or 'volume'. Removes ONLY a resource whose
    dirtywork.run/dirtywork.repo labels match this exact run; anything missing,
    unlabeled, or belonging to another run/repo is reported and left alone.
    With keep_why, a matching resource is kept for that reason."""
    if kind == "container":
        inspect_argv = ["inspect", "--format",
                        '{{index .Config.Labels "dirtywork.run"}}\t'
                        '{{index .Config.Labels "dirtywork.repo"}}', name]
        rm_argv = ["rm", "-f", name]
    else:
        inspect_argv = ["volume", "inspect", "--format",
                        '{{index .Labels "dirtywork.run"}}\t'
                        '{{index .Labels "dirtywork.repo"}}', name]
        rm_argv = ["volume", "rm", name]
    try:
        cp = docker_cli.run(inspect_argv, timeout=docker_cli.T_QUERY)
    except Exception as e:
        log.append((f"skip-{kind}", f"'{name}': cannot inspect: {e}"))
        return
    if cp.returncode != 0:
        text = cp.output.decode("utf-8", errors="replace").strip()
        if docker_cli.DOCKER_ABSENT_RE.search(text):
            # Not a refusal: a completed docker run already removed its container
            # and volume in sandbox.stop(), so this is the normal end state. It must
            # not count as "skipped" (exit 1 / run dir kept / --force needed).
            log.append((f"absent-{kind}", f"'{name}': not found (already removed)"))
        else:
            # Daemon down, permission denied, timeout... -- we could NOT verify the
            # resource is gone, so nothing else may be removed either (see _clean_one).
            first = text.splitlines()[0] if text else "docker inspect failed"
            log.append((f"skip-{kind}", f"'{name}': cannot inspect: {first}"))
        return
    run_label, _, repo_label_value = cp.output.decode("utf-8", errors="replace").strip().partition("\t")
    if run_label != slug or repo_label_value != docker_args.repo_label(Path(repo)):
        log.append((f"skip-{kind}", f"'{name}': labels do not match this run -- never touching it"))
        return
    if keep_why:
        log.append((f"skip-{kind}", f"'{name}': {keep_why}"))
        return
    try:
        rm = docker_cli.run(rm_argv, timeout=docker_cli.T_LIFECYCLE)
    except Exception as e:
        log.append((f"skip-{kind}", f"'{name}': removal failed: {e}"))
        return
    if rm.returncode == 0:
        log.append((f"removed-{kind}", name))
        return
    said = rm.output.decode("utf-8", errors="replace").strip()
    why = f"'{name}': docker did not remove it" + (f": {said}" if said else "")
    if kind == "volume":
        why += f". {volume_in_use_note(slug)}"
    log.append((f"skip-{kind}", why))


def _remove_leftover_export_container(repo: str, slug: str) -> str | None:
    """Remove the run's `-export` container, with the label check; its name when it was removed. The
    caller holds the run's export lock, so no live export owns it. It holds no data, and a container
    that stays shows up again as "volume is in use"."""
    name = docker_args.export_container_name(slug)
    log: list = []
    _clean_docker_resource("container", name, repo, slug, log)
    return name if ("removed-container", name) in log else None


def _worktree_is_dirty(worktree: str) -> bool:
    """Fail closed: if git cannot be asked, treat the worktree as dirty.
    Delegates to the one config-neutral dirty check in workspace.py."""
    return host_worktree_dirty(worktree)


def _commits_beyond_base(repo: str, base_commit, branch):
    """Commits `branch` carries past `base_commit`, or None when either value
    is missing or git could not answer. Callers treat None as "unknown,
    assume the worst": an --allow-commit run's real work must never be
    force-deleted just because we couldn't check."""
    if not base_commit or not branch:
        return None
    try:
        cp = subprocess.run(["git", "-C", str(repo), "rev-list", "--count",
                            f"{base_commit}..{branch}"],
                            capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        return None
    if cp.returncode != 0:
        return None
    try:
        return int(cp.stdout.strip())
    except ValueError:
        return None


def _worktree_branches(repo: str) -> tuple[dict | None, str]:
    """({resolved worktree path: short branch name}, "") from `git worktree list --porcelain`, without
    detached worktrees; (None, what git or the system said) when git cannot be asked."""
    try:
        cp = subprocess.run(["git", "-C", str(repo), "worktree", "list", "--porcelain"],
                            capture_output=True, text=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        return None, str(e)
    if cp.returncode != 0:
        return None, cp.stderr.strip()
    branches, current = {}, None
    for line in cp.stdout.splitlines():
        if line.startswith("worktree "):
            try:
                current = str(Path(line[len("worktree "):]).resolve())
            except OSError:
                current = None
        elif line.startswith("branch refs/heads/") and current:
            branches[current] = line[len("branch refs/heads/"):]
    return branches, ""


def _worktree_checked_out_branch(repo: str, worktree):
    """The short branch name `git worktree list --porcelain` records for
    `worktree`, read BEFORE any removal so `git branch -D` only ever targets
    the branch actually checked out there -- run.json is data, not authority.
    None for a detached HEAD or a worktree git does not know about."""
    try:
        target = str(Path(worktree).resolve())
    except OSError:
        return None
    return (_worktree_branches(repo)[0] or {}).get(target)


def _branch_fate(data: dict, fate: str) -> tuple[str, str | None]:
    """What a clean does with the run's branch, given what it does with the worktree (_worktree_fate),
    changing nothing: "delete", "absent", or "leave" with the reason, when there is one. Ask before the
    worktree is removed: afterwards git can no longer say which branch it had checked out."""
    branch, repo, worktree = data.get("branch"), data.get("repo", ""), data.get("worktree")
    if not branch or fate == "keeps":
        return "leave", None
    try:
        ref = subprocess.run(["git", "-C", str(repo), "show-ref", "--verify", "--quiet",
                              f"refs/heads/{branch}"], capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError) as e:
        return "leave", str(e)
    if ref.returncode == 1:
        return "absent", None
    if fate == "removes":
        actual = _worktree_checked_out_branch(repo, worktree)
        if actual != branch:
            return "leave", f"not the branch checked out in {worktree} (was {actual or 'detached'})"
        return "delete", None
    # the worktree is already gone: only dirtywork's own branch, checked out nowhere else
    if not str(branch).startswith("dirtywork/"):
        return "leave", "not a dirtywork/* branch -- left alone"
    branches, said = _worktree_branches(repo)
    if branches is None:
        return "leave", "cannot list worktrees" + (f" ({said})" if said else "")
    own = str(Path(worktree).resolve())
    if any(name == branch for path, name in branches.items() if path != own):
        return "leave", "still checked out in a worktree"
    return "delete", None


def _apply_branch_fate(repo: str, branch, decided: tuple, log: list) -> None:
    decision, why = decided
    if decision == "delete":
        try:
            br = subprocess.run(["git", "-C", str(repo), "branch", "-D", str(branch)],
                                capture_output=True, text=True, timeout=10)
            why = None if br.returncode == 0 else br.stderr.strip() or "git branch -D failed"
        except (OSError, subprocess.SubprocessError) as e:
            why = str(e)
    if decision == "absent":
        log.append(("absent-branch", f"'{branch}': already gone"))
    elif why:
        log.append(("skip-branch", f"'{branch}': {why}"))
    elif decision == "delete":
        log.append(("removed-branch", str(branch)))


def _is_dirtywork_worktree(worktree: str, repo: str) -> bool:
    """True only for `<repo>/.worktrees/dw-<something>` (resolved), the shape
    workspace.create_worktree produces. Fail closed on any OSError."""
    try:
        wt = Path(worktree).resolve()
        managed = (Path(repo) / ".worktrees").resolve()
    except OSError:
        return False
    return wt.parent == managed and wt.name.startswith("dw-")


def _foreign_worktree(worktree: str, repo: str) -> str | None:
    """Why an existing worktree is not one `runs clean` may remove, with or without --force; else None.
    Same trust boundary as resume, tightened: run.json is data, not authority.
    `git worktree remove --force` may only ever target the worktree dirtywork
    itself created for a run: <repo>/.worktrees/dw-<slug> (create_worktree's
    naming) that is a linked worktree of the recorded repo (a `.git` FILE whose
    gitdir resolves under <repo>/.git). Any other linked worktree of the repo
    (the operator's own, or another tool's) is refused."""
    if not _is_dirtywork_worktree(worktree, repo):
        return f"not a dirtywork-managed worktree ({repo}/.worktrees/dw-*) -- refusing to remove"
    if not worktree_belongs_to_repo(Path(worktree), Path(repo)):
        return f"not a linked worktree of {repo} (refusing to remove)"
    return None


def _worktree_fate(data: dict, slug: str) -> tuple[str, tuple | None]:
    """What a clean does to the run's worktree, changing nothing: it "removes" it, finds it "gone" or
    "keeps" it, with the line that says why when there is one. `--force` does not change this answer."""
    worktree = data.get("worktree")
    repo = data.get("repo", "")
    if not worktree or not repo:
        return "keeps", None
    resumed_by = data.get("resumed_by")
    if resumed_by:
        return "keeps", ("kept-worktree",
                         f"'{worktree}': shared with the later resume run '{resumed_by}' -- "
                         f"the worktree and branch belong to the newest run in the chain; "
                         f"run `dirtywork runs clean {resumed_by}` to remove them")
    owner = owner_of_borrowed_worktree(rundir.RUNS_DIR, data, slug)
    present = Path(worktree).exists()
    if not (present or owner):
        return "gone", ("absent-worktree", f"'{worktree}': already gone")
    live = live_run_in_worktree(rundir.RUNS_DIR, data, slug)
    if live:
        return "keeps", ("skip-worktree", f"'{worktree}': run {live} is running in it; wait for it or stop it")
    if owner:
        holds = "it holds the work" if present else "already gone, but the branch stays: it can hold commits"
        return "keeps", ("kept-worktree",
                         f"'{worktree}': {holds} of run {owner}, and the worker of this run never started -- "
                         f"run `dirtywork runs clean {owner}` to remove what is left")
    foreign = _foreign_worktree(worktree, repo)
    if foreign:
        return "keeps", ("skip-worktree", f"'{worktree}': {foreign}")
    return "removes", None


def _branch_commits_refusal(data: dict, slug: str) -> str | None:
    """Why a plain clean refuses to delete the run's branch when it carries (or may
    carry) commits beyond base_commit, or None when it is safe (0 commits)."""
    repo = data.get("repo", "")
    branch = data.get("branch")
    beyond = _commits_beyond_base(repo, data.get("base_commit"), branch)
    if beyond is None:
        return (f"cannot determine commits beyond base {data.get('base_commit') or '?'} "
                f"(unknown -- {_pass_force(data, slug)})")
    if beyond > 0:
        short_base = str(data.get("base_commit"))[:7]
        return f"has {beyond} commit(s) beyond base {short_base} ({_pass_force(data, slug)})"
    return None


def _clean_worktree_and_branch(data: dict, slug: str, force: bool, log: list) -> bool:
    """Returns True when the worktree was actually removed. A run whose worktree
    was taken over by a later resume (resumed_by set) keeps both the worktree and
    the branch -- they belong to the newest run in the chain."""
    worktree = data.get("worktree")
    repo = data.get("repo", "")
    fate, line = _worktree_fate(data, slug)
    if fate == "gone":
        # Already gone (removed by hand, or by an earlier partial clean): not a
        # refusal. Prune git's bookkeeping and let the run finish cleaning up,
        # but still keep a branch that carries commits beyond base_commit unless
        # --force is given.
        subprocess.run(["git", "-C", str(repo), "worktree", "prune"],
                       capture_output=True, text=True, timeout=30)
        log.append(line)
        decided = _branch_fate(data, fate)
        if not force and decided[0] == "delete":
            why = _branch_commits_refusal(data, slug)
            if why:
                decided = ("leave", why)
        _apply_branch_fate(repo, data.get("branch"), decided, log)
        return True
    if fate == "keeps":
        if line:
            log.append(line)
        return False
    if _worktree_is_dirty(worktree) and not force:
        log.append(("skip-worktree",
                    f"'{worktree}': has uncommitted changes ({_pass_force(data, slug)})"))
        return False
    branch = data.get("branch")
    # A dirty-worktree check alone misses an --allow-commit run: the worker
    # may have committed real work, leaving the worktree clean but the branch
    # ahead of base_commit. That work must survive an un-forced clean too.
    if not force:
        why = _branch_commits_refusal(data, slug)
        if why:
            log.append(("skip-worktree", f"'{branch}': {why}"))
            return False
    decided = _branch_fate(data, fate)
    try:
        rm = subprocess.run(["git", "-C", str(repo), "worktree", "remove", "--force", str(worktree)],
                            capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        log.append(("skip-worktree", f"'{worktree}': {e}"))
        return False
    if rm.returncode != 0:
        log.append(("skip-worktree", f"'{worktree}': {rm.stderr.strip() or 'git worktree remove failed'}"))
        return False
    log.append(("removed-worktree", str(worktree)))
    _apply_branch_fate(repo, branch, decided, log)
    return True


def _stash_targets(data: dict, slug: str, worktree_cleared: bool) -> list:
    """The stash folders a clean of run `slug` takes when it takes any: the one that run made and,
    only when the worktree itself is cleared (removed, or already gone), every other one beside it. None
    for a resume that never started: what it moved aside is the work of the run it was to continue."""
    if not data.get("worktree") or owner_of_borrowed_worktree(rundir.RUNS_DIR, data, slug):
        return []
    worktree = Path(data["worktree"])
    targets = [stash_dir_for(worktree, slug)]
    if worktree_cleared:
        targets += [p for p in find_stashes(worktree) if p not in targets]
    return [p for p in targets if p.is_dir()]


def _log_kept_stashes(data: dict, slug: str, log: list) -> None:
    """A `kept-stash` line for every stash folder left beside a worktree that stays."""
    if not data.get("worktree"):
        return
    at_risk = _stash_targets(data, slug, _worktree_fate(data, slug)[0] != "keeps")
    for stash in find_stashes(Path(data["worktree"])):
        if not stash.is_dir():
            continue
        then = "first, because --force deletes it too" if stash in at_risk else "before you delete it"
        log.append(("kept-stash",
                    f"{stash}: kept -- worktree was not removed. It can hold the only copy of "
                    f"a run's work: look at it or move it {then}"))


def _clean_stashes(data: dict, slug: str, worktree_removed: bool, force: bool, log: list) -> None:
    """A docker resume parks the pre-resume worktree content in
    `<worktree>.pre-resume-<slug>` (resume.stash_dir_for). A stash is only ever
    removed when the worktree it belongs beside was removed (or was already gone),
    or, for the one this run made, when --force was given. Every other one is left
    in place and named: it may be the only copy of a run's work. So may one that
    holds_unproven_work: only --force takes that."""
    if worktree_removed or force:
        for stash in _stash_targets(data, slug, worktree_removed):
            if not force and holds_unproven_work(rundir.RUNS_DIR, Path(data["worktree"]), stash):
                log.append(("skip-stash", f"'{stash}': can hold work that is nowhere else ({_pass_force(data, slug)})"))
                continue
            shutil.rmtree(stash, ignore_errors=True)
            log.append(("removed-stash", str(stash)))
    if not worktree_removed:
        _log_kept_stashes(data, slug, log)


def _clean_run_dir(run_dir: Path, keep_transcript: bool, log: list) -> None:
    if keep_transcript:
        for child in run_dir.iterdir():
            if child.name in ("transcript.jsonl", "run.json"):
                continue
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child, ignore_errors=True)
            else:
                try:
                    child.unlink()
                except OSError:
                    pass
        log.append(("kept-transcript", str(run_dir)))
    else:
        shutil.rmtree(run_dir, ignore_errors=True)
        log.append(("removed-rundir", str(run_dir)))


def _force_does(data: dict, slug: str, *, guarded: bool) -> str:
    """What --force does beyond a plain clean, said about this run; "" when nothing. `guarded` says that
    the check that keeps a volume with no finished export applies."""
    fate = _worktree_fate(data, slug)[0]
    does = ["skips the check that keeps a volume with no finished export"] if guarded else []
    takes = []
    if fate == "removes":
        later = later_run_in_worktree(rundir.RUNS_DIR, data, slug)
        never_started = worker_never_started(Path(rundir.RUNS_DIR) / slug, data)
        earlier = data.get("resumed_from") if never_started else None
        whose = f", which {may_hold(later, earlier)}," if later or earlier else ""
        takes.append(f"removes the worktree {data['worktree']}{whose} with any uncommitted changes in it")
    if _branch_fate(data, fate)[0] == "delete":
        branch = data["branch"]
        base = data.get("base_commit")
        beyond = _commits_beyond_base(data.get("repo", ""), base, branch)
        if beyond is None:
            takes.append(f"deletes branch {branch}, whose commits beyond the base commit could not be counted")
        elif beyond:
            takes.append(f"deletes branch {branch}, which has {beyond} commit(s) beyond base {str(base)[:7]}")
    stashes = _stash_targets(data, slug, fate != "keeps")
    if stashes:
        takes.append(f"deletes {', '.join(str(p) for p in stashes)} beside the worktree")
    does += takes
    text = f"{', '.join(does[:-1])}, and {does[-1]}" if len(does) > 1 else "".join(does)
    if takes:
        text += " (look at it or move it first: it can hold the only copy of a run's work)"
    return text


def _pass_force(data: dict, slug: str, to: str = "remove anyway") -> str:
    """The advice to use --force in a line that is not about the volume check."""
    does = _force_does(data, slug, guarded=False)
    return f"pass --force to {to}" + (f"; it {does}" if does else "")


def _kept_run_dir(run_dir: Path, force_does: str | None) -> tuple:
    """`force_does` is given when the check that keeps an unexported volume applied. Otherwise what
    stopped the clean is named in its own line, with --force there if that is what helps."""
    why = f"{run_dir}: kept because a resource it describes was not removed"
    if force_does:
        return ("kept-run-dir", f"{why} (--force {force_does})")
    return ("kept-run-dir", f"{why} -- fix that first, then re-run")


def _keep_volume_why(slug: str, data: dict) -> str:
    """Why `runs clean` keeps the volume of a run with no finished export. It sends the user
    to `runs export` only when that command would accept the worktree, and never for a run whose
    worker never started, which that command refuses."""
    status = data.get("export_status") or "not recorded"
    head = (f"run.json records no finished export (export status: {status}), "
            f"so this volume may hold the only copy of the work")
    state = None
    if data.get("worktree"):  # a run.json without one is not the current directory
        try:
            state, later = worktree_state_and_later(rundir.RUNS_DIR, data, slug)
        except OSError:
            pass
    never_started = worker_never_started(Path(rundir.RUNS_DIR) / slug, data)
    if never_started:
        earlier = data.get("resumed_from")
        holds = (f"a copy, maybe a part, of what was in the worktree after run {earlier}" if earlier
                 else "only a copy of the repository")
        head = f"the worker of this run never started, so this volume can hold {holds}"
        if state is None:  # no worktree to look at, and `runs export` refuses this run anyway
            return head
        if state != "missing":  # the worktree is there
            way_on = never_started_way_on(rundir.RUNS_DIR, data, slug)
            look = "" if state == "pristine" else ", but the worktree is not empty: look at it or move it first"
            return f"{head}; " + (way_on or f"this run may be removed with 'dirtywork runs clean {slug} --force'{look}")
    if state in EXPORT_ACCEPTS:
        return f"{head} -- run 'dirtywork runs export {slug}' first"
    if state == "occupied":
        return (f"{head}, but 'dirtywork runs export {slug}' would refuse because the worktree is "
                f"not empty. {occupied_ways_on(slug, data['volume'])}")
    if state == "missing":
        no_export = "" if never_started else f", so 'dirtywork runs export {slug}' has nothing to export into"
        return (f"{head}. The worktree is gone{no_export}; the volume can be looked into with "
                f"'docker volume inspect {data['volume']} && docker run --rm -v {data['volume']}:/work:ro "
                f"{data.get('image') or docker_args.DEFAULT_IMAGE} ls -la /work'")
    if state == "later-run":
        return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is: it "
                f"{may_hold(later)} -- run it to see what to move")
    return (f"{head}, and 'dirtywork runs export {slug}' would refuse the worktree as it is "
            f"-- run it to see why")


def _chosen_slugs(args) -> list:
    """The runs a command that takes a slug or --all is about."""
    return [d.name for d in rundir.iter_run_dirs(rundir.RUNS_DIR)] if args.all else [args.slug]


def cmd_end(args) -> int:
    """Close runs that are recorded as running although their process is gone. Deletes nothing, asks
    Docker nothing, and does not wait for an export of the same run: that writes other fields, and the
    status comes out the same whichever is first (closed_status)."""
    failed = said = False
    try:
        slugs = _chosen_slugs(args)
    except OSError as e:
        _tell(f"error: cannot list the runs: {e}")
        return 2
    for slug in slugs:
        try:
            run_dir, data = _open_run(slug)
            if args.all and data.get("status") != "running":
                continue
            # Asked first: an export that finishes before run.json is read again has closed the run itself.
            busy = rundir.export_lock_held(run_dir)
            data = rundir.update_run_json(run_dir, lambda current: end_dead_run(current, run_dir=run_dir))
        except (RunsError, OSError, TypeError, ValueError) as e:
            if args.all and isinstance(e, NotRunning):
                continue                # it ended between the look and the write: nothing to close
            if args.all and isinstance(e, StillRunning):
                print(_safe_line(f"skip: '{slug}': {e}"))
                said = True
                continue
            _tell(f"error: cannot end '{slug}': {e}")
            failed = True
            continue
        said = True
        print(_safe_line(f"ended '{slug}' as {data['status']}"))
        try:
            if busy:
                print(_safe_line(f"note: '{slug}': {rundir.export_busy_text(slug)} before you do anything with "
                                 f"the volume or the worktree"))
            elif no_finished_export(data):
                print(_safe_line(f"note: '{slug}': if docker volume {data['volume']} still exists: "
                                 f"{_keep_volume_why(slug, data)}"))
        except (OSError, TypeError) as e:   # a field with a wrong type, a folder that cannot be read
            _tell(f"error: '{slug}' is ended, but what to do with docker volume {data.get('volume')} cannot "
                  f"be worked out; it may hold work: {e}")
            failed = True
    if args.all and not said and not failed:
        print("no run to end")
    return 2 if failed else 0


def _clean_one(slug: str, *, keep_transcript: bool, force: bool) -> list:
    """(action, detail) pairs describing what happened. Any action starting with
    'skip' means something was deliberately left alone -- never a silent no-op."""
    log: list = []
    try:
        run_dir, data = _open_run(slug)
    except RunsError as e:
        log.append(("skip", str(e)))
        return log
    if not _run_json_owned_by_current_user(run_dir):
        log.append(("skip", f"'{slug}': run.json is not owned by the current user"))
        return log
    try:
        with rundir.export_lock(run_dir):  # a live export owns its container and reads the volume
            log, done = _clean_locked(slug, force=force)
    except rundir.ExportInProgress:
        return [("skip", rundir.export_busy_text(slug))]
    except (OSError, TypeError) as e:    # TypeError: a run.json field with a wrong type
        return [("skip", f"'{slug}': cannot clean: {e}")]
    if done:
        _clean_run_dir(run_dir, keep_transcript, log)
    return log


def _clean_locked(slug: str, *, force: bool) -> tuple:
    """The part of _clean_one that runs while the export lock is held: (log, whether the run dir may go)."""
    log: list = []
    try:
        run_dir, data = _open_run(slug)  # an export may have changed it before the lock was taken
    except RunsError as e:
        return [("skip", str(e))], False
    is_stale, why_not = _staleness(slug, data, force)
    if not is_stale:
        log.append(("skip", f"'{slug}': {why_not}"))
        return log, False

    repo = data.get("repo", "")
    if data.get("container"):
        _clean_docker_resource("container", data["container"], repo, slug, log)
    guarded = no_finished_export(data) and not force
    if data.get("volume"):
        leftover = _remove_leftover_export_container(repo, slug)
        if leftover:
            log.append(("removed-container", leftover))
        _clean_docker_resource("volume", data["volume"], repo, slug, log,
                               keep_why=_keep_volume_why(slug, data) if guarded else None)
    if any(action.startswith("skip") for action, _ in log):
        # A container/volume we could not verify or remove: stop here. Removing
        # the worktree now would leave a run dir that can never be cleaned (its
        # worktree is gone, its docker resources are not) -- keep everything so
        # a retry (daemon back up, or --force) can finish the job.
        log.append(("kept-worktree",
                    f"'{data.get('worktree')}': kept because a docker resource of this "
                    f"run was not removed -- fix that first, then re-run"))
        _log_kept_stashes(data, slug, log)
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
        return log, False

    worktree_removed = _clean_worktree_and_branch(data, slug, force, log)
    _clean_stashes(data, slug, worktree_removed, force, log)
    if any(action.startswith("skip") for action, _ in log):
        log.append(_kept_run_dir(run_dir, _force_does(data, slug, guarded=True) if guarded else None))
        return log, False
    correct_resumed_by(rundir.RUNS_DIR, data, slug)
    return log, True


def cmd_clean(args) -> int:
    any_skipped = False
    for slug in _chosen_slugs(args):
        for action, detail in _clean_one(slug, keep_transcript=args.keep_transcript,
                                         force=args.force):
            print(_safe_line(f"{action}: {detail}"))
            if action.startswith("skip"):
                any_skipped = True
    return 1 if any_skipped else 0
