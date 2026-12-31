# Transcript schema

`dirtywork` writes one JSON object per line to
`~/.dirtywork/runs/<slug>/transcript.jsonl`. Since 1.0 the events of one model
turn are flushed together when the turn ends (`run_start`, and a `run_end`
written by the CLI's own failure path, are flushed immediately), so `tail -f`
shows a run one turn at a time and a hard kill loses at most the current turn.
Every line has at least `ts` (UTC ISO-8601, stamped when the event happened,
not when it was flushed) and `event`
(one of the ten event names below). `schema_version` marks the overall
version and appears once, on `run_start`, and again in the CLI's stdout JSON
and in `run.json` — not on every line.

**Control and reordering characters.** The writer has always escaped the C0
control characters (JSON requires it). As of 0.15 it also writes DEL
(U+007F), the C1 controls (U+0080 to U+009F) and the characters that
reorder or hide text (U+061C, U+200E, U+200F, U+2028 to U+202E, U+2066 to
U+2069) as `\uNNNN` escapes in every string. Each line is still one valid
JSON object and a parser returns the same strings as before; only the bytes
on disk differ, so `tail -f` does not send those characters to your
terminal. All other text, non-ASCII included, is written as it was.

**v1** is the pre-hardening shape (dirtywork ≤ 0.2.0, host-only execution, no
`schema_version` field at all — its absence *is* the v1 marker). **v2** (0.3.0
and later, including the 0.4.x Docker sandbox, the 0.5.x harness-robustness
releases and the 0.8 run-evidence release) adds Docker-sandbox provenance,
provider identity, resume lineage, six new terminal statuses, the `nudge`,
`sandbox_reset` and `verify` events, richer `run_end` fields from the export
validator, and 0.8's end-of-run evidence (`files_changed`,
`files_changed_truncated`, `last_tool_result`, `last_assistant_text`,
`stuck_on`, `verify`). A v1 reader that ignores unknown
fields keeps working unmodified against v2 output: every v2 addition is a new
field, a new event, or a new enum value — never a removed or renamed one. That
is the same compatibility rule the stdout JSON contract follows, for the same
reason. **0.8 keeps `schema_version` at 2** for exactly that reason: everything
it adds is additive. The same rule holds within `schema_version` 2 going forward — 1.0 (#61)
adds an event name (`stray_kill`), two `nudge.kind` values and sparse fields — so a consumer must
ignore event names, `nudge.kind` values and `sandbox_reset.reason` values it does not recognise
rather than reject the line. 1.0 (#65/#66) adds two more `nudge.kind` values (`no_change`,
`unchanged_finish`), one status (`unchanged`) and three `run_end` fields (`truncations`,
`changed`, `changed_reason`) under the same rule. 1.0 (#67) adds one more `nudge.kind` (`name_recovered`), one sparse `tool_result` field (`tool_raw`) and caps every recorded tool name (`assistant.tool_calls[].name`, `tool_result.tool`, `last_tool_result.tool`) at 200 characters head-and-tail (the first 120, `…`, the last 80 — 201 characters when capped).

## Events

### `run_start`

One per run, always the first line.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `ts` | ✓ | ✓ | string | UTC ISO-8601 |
| `event` | ✓ | ✓ | `"run_start"` | |
| `task` | ✓ | ✓ | string | the task text; on a resumed run it also carries the `--- RESUMED RUN ---` block, or the `--- RESUMED RUN: REVIEW FEEDBACK ---` block when `--feedback` was given. Both markers are stripped from the prior task before a new block is built, so resuming a resume never stacks them |
| `model` | ✓ | ✓ | string | |
| `max_turns` | ✓ | ✓ | integer | |
| `timeout` | ✓ | ✓ | integer | seconds, whole-run wall clock |
| `max_tokens` | | ✓ | integer | 0.10: `--max-tokens`, the per-reply output cap sent to the provider. Subtracted from `context_window` before the prompt budget is computed. Refused at preflight when it is not smaller than the window |
| `repo` | ✓ | ✓ | string | absolute path |
| `worktree` | ✓ | ✓ | string | absolute path |
| `schema_version` | | ✓ | `2` | present from v2 onward; its absence marks v1 |
| `context_window` | | ✓ | integer | tokens; the resolved value (`--context-window` > `DIRTYWORK_CONTEXT_WINDOW` > what the server reports it loaded the model with > the provider's static table > 32768) |
| `context_window_source` | | ✓ | string \| null | 0.9: which of those steps answered — `flag`, `env`, `provider:<name>:server` (the server's own report, e.g. LM Studio's `loaded_context_length`), `provider:<name>` (the built-in table), or `default` (nothing knew; the "assuming 32768 tokens" warning fires only for this one). `null` only for a `Runner` constructed directly without a source |
| `base_commit` | | ✓ | string | resolved commit the worktree branched from |
| `branch` | | ✓ | string | `dirtywork/<slug>` |
| `branch_from` | | ✓ | string \| null | the ref the worktree was branched from, or null for repo HEAD. For `--branch-from @<slug>` this is the **resolved branch name** of that run, not the `@<slug>` text; `run.json`'s `branch_from_run` records the slug |
| `base_url` | | ✓ | string | the provider endpoint actually used (after the per-provider default is applied) |
| `dirtywork_version` | | ✓ | string | `dirtywork.__version__` |
| `temperature` | | ✓ | number \| null | omitted from the request when null |
| `reasoning_effort` | | ✓ | string \| null | `--reasoning-effort`, sent as `reasoning_effort` by the openai and ollama providers; omitted from the request when null; not validated |
| `provider` | | ✓ | `"openai"` \| `"anthropic"` \| `"ollama"` | |
| `resumed_from` | | ✓ | string \| null | slug of the run this one continues |
| `feedback` | | ✓ | string \| null | 0.8: `resume --feedback`/`--feedback-file` text, verbatim (max 64 000 chars); null on a fresh run or a resume without feedback. Since 0.10 an EMPTY or whitespace-only `--feedback`/`--feedback-file` is normalized to null at parse, so it is treated as absent everywhere — including by the gate that refuses to resume a `completed` run without feedback |
| `sandbox` | | ✓ | `"none"` \| object | `"none"` in host mode; in Docker mode `{backend, image, image_digest, image_pinned, network, memory, cpus, pids_limit, tmp_size, gitdir_size, home_size, max_worktree_mb, max_worktree_files, user}` |

### `assistant`

One per model turn that produced a reply, with or without tool calls.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `text` | ✓ | ✓ | string | the reply text; capped at `MAX_ASSISTANT_TEXT_CHARS` (64 000) **in the transcript only** — the full text is still sent to the model, and the cap is marked inline |
| `tool_calls` | ✓ | ✓ | list | `[{name, arguments}, …]` — `arguments` is the model's own raw JSON argument string, capped at 2000 chars; `name` is capped head-and-tail at 200 chars (1.0/#67). Structurally invalid entries the provider could not address are **not** listed here; they appear as `tool_result` records with an empty `tool` |
| `finish_reason` | | ✓ | string \| null | 0.10: the provider's own stop reason for this turn, passed through. Common values are `stop`, `length` and `tool_calls`, but this is **not a closed enum** — a provider may report anything, and a non-string value (the Anthropic adapter passes unknown stop reasons through raw) is recorded as `null` |
| `placeholder` | | ✓ | string | 1.0 (#60): **sparse** — present only when the reply had no addressable tool call and no non-whitespace text. The history entry sent to the model on later turns carries this value (currently `[empty reply]`) instead of the empty text, so a strict chat template cannot drop the turn; `text` stays the model's real reply (`""`) |

### `tool_result`

One per tool call executed, plus one per malformed tool-call entry discarded.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `tool` | ✓ | ✓ | string | tool name — one of `read_file`, `write_file`, `append_file`, `edit_file`, `apply_edits`, `insert_before`, `insert_after`, `list_dir`, `grep`, `bash`, `finish` (`insert_before`/`insert_after` are v2, added in 0.8; `apply_edits` in 0.9; `append_file` in 0.10); or, on an `unknown_tool` error, the name the model sent, capped head-and-tail at 200 chars (1.0/#67); or `""` for a discarded malformed entry |
| `tool_raw` | | ✓ | string | 1.0 (#67): **sparse** — present only when the name the model sent was recovered: it carried stray text and a tool-call marker before a registered tool name (Devstral's `[TOOL_CALLS]`), the harness dispatched that tool, and this is the raw name, capped head-and-tail at 200 chars. `tool` holds the recovered name. |
| `args` | ✓ | ✓ | string | the raw JSON argument string, capped at 500 chars; `""` for a discarded malformed entry |
| `result` | ✓ | ✓ | string | the tool's result, trimmed per the tool's `Caps.transcript` setting. All built-in tools but `finish` declare `preview`, which caps the record at 2000 chars (`finish` declares `full` since 1.0 — its result is harness-authored and bounded); the registry also supports `none`, unused by any shipped tool (`full` is used only by `finish`). Since 0.8 a successful `edit_file`/`write_file`/`insert_before`/`insert_after` result is `<Verb> <path>: +A -D [(removed N non-blank lines)]` followed by a unified diff (capped at 40 lines / 3000 chars, then `[diff truncated: N more lines]`); `write_file` on a new file returns `Wrote N bytes to <path> (new file, M lines)` with no diff. 0.9's `apply_edits` uses the same shape with the verb `Applied N edits to` (`Applied 1 edit to` for a single edit). When either side of the edit exceeds 20000 lines, the diff itself is never computed (it is quadratic-ish on files with popular repeated lines) — the result is just `<Verb> <path>: <N> lines (diff omitted: file too large)`. An in-place tool whose RESULT would exceed the 5 MB write limit returns `ERROR: result is <n> bytes, over the <limit>-byte write limit; nothing was written` on both backends (0.9). 0.10's `append_file` uses the same shape with the verb `Appended to`; it reads `+A -0` only when the file already ended in a newline — when it did not, the final line is a REPLACE and the header reads `+A -1 (removed 1 non-blank line)`, which is the visible consequence of not starting `text` with a newline |
| `timed_out` | | ✓ | boolean | 0.9: `true` on a `bash` tool result whose command hit its timeout. **Sparse** — the key is absent, not `false`, on every other result, including a `grep` timeout (a different wording and a different meaning: the harness's search, not the worker's command) and the `--verify` command (not a tool call, so it produces no `tool_result` at all; its outcome is in `verify`) |
| `follow_up` | | ✓ | string | 1.0 (#60): **sparse** — present when this result carried harness text on the wire. The exact text appended after the tool's own result, uncapped (harness-authored and bounded): the model received `result + "\n\n" + follow_up` as this call's result. Only the **last** tool result of a turn can carry one; it merges every nudge of that turn in the order `malformed_entry`, sandbox notices, `timeout`, `name_recovered`, `stall`, `no_change` (1.0, #66) (or `timeout` and/or `name_recovered` on a verify-feedback turn). The `unchanged_finish` nudge's text is never a `follow_up`: on the finish-tool path it *is* the finish call's `result` (as verify feedback is), on a plain answer it is the next `user` message |

A `finish(summary=…)` call is an ordinary tool call: it appears in the
`assistant` event's `tool_calls` and produces a `tool_result`. Since 1.0 (#60)
its `result` is honest about what happened: `run finished` when the agent loop
ended `completed` (an interrupt or export failure *after* that point is
reported in `run_end.status` / the CLI status, not here); the full `VERIFY
FAILED (round r of R) …` feedback text when
`--verify` failed and a fix round remains (the run continues — that text is what
the model receives as the call's result); `run not finished: verify failed (exit
N); no fix rounds remain` (run ends `verify_failed`); `run not finished: verify
could not run (<reason>)` (`budget_exceeded`/`sandbox_error` raised by the verify
command); since 1.0 (#66) also `run not finished: change check could not run
(<reason>)` (the same two statuses raised by the worktree fingerprint the harness
takes before verify), the `Not accepted as the end of the run: …` text when the
completion changed nothing in the worktree and it was the run's first such
completion (the run continues; that text is what the model receives as the
call's result), and `run not finished: nothing changed` when a second such
completion ends a `resume --feedback` run `unchanged`; `run not finished:
<status>` when the turn ended before verify ran (a
later call in the same turn raised, three consecutive failures, or an
interrupt); and `run not finished: verify did not run` only if an unhandled
exception left the turn. The summary becomes the run's `final_message`.

### `nudge`

**v2 only.** One per corrective text the harness injected on a turn. Where the
text lands (since 1.0, #60): on a turn that made at least one addressable tool
call it is appended to that turn's **last** tool result (`via: "tool_result"`;
the exact text is in that `tool_result` event's `follow_up`); on a text-only
turn it is the next `user` message (`via: "user"`). Several nudges on one turn
are merged into a single follow-up (in the order `malformed_entry`, sandbox notices
(`stray_kill`/`sandbox_reset`, in the order they happened), `timeout`, `name_recovered`, `stall`, `no_change`;
`truncated`/`empty`/`text_tool_call`, sandbox notices, `stall`, then `no_change` on a text turn), but each is recorded here separately. The history never carries a `user` message
directly after a tool result, nor two consecutive `user` messages — the shapes
strict chat templates (Mistral/Devstral) reject.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `kind` | | ✓ | string | `truncated` (the reply hit the token limit), `empty` (no tool call and no answer), `text_tool_call` (a tool call written as prose instead of through the tools API), `stall` (no progress for `--stall-turns // 2` turns), `timeout` (0.9: at least one `bash` command timed out on this turn — exactly one per turn however many timed out, and only on a turn that continues; a timeout is not a `FailureTracker` event), `malformed_entry` (1.0: N tool-call entries had no usable id/name and were discarded — delivered since 0.5, recorded since 1.0), `stray_kill` and `sandbox_reset` (1.0, #61: a docker-mode sandbox notice — the container killed stray processes in place, or was reset; the text tells the worker what happened and what it lost; one per `stray_kill`/`sandbox_reset` event; delivered on the turn it was drained, which for a notice the watchdog thread queued after a turn's drain is the following turn; neither is a `FailureTracker` event), `no_change` (1.0, #66: every ten turns the harness fingerprints the worktree — every repository under it, content-addressed — and when the fingerprint equals the previous check's it says so; never an abort; at most one per ten turns; the text names `finish` only when the tree has changed since the run started or the run required no changes), `unchanged_finish` (1.0, #66: a completion — `finish` or a plain answer — that left the worktree byte-identical to the run's start was not accepted; at most one per run, since a second such completion is accepted (`completed`, `run_end.changed: false`) or, on a `resume --feedback`, ends the run `unchanged`; `via: tool_result` when the text is the finish call's own `result`, `user` on a plain answer; not a `FailureTracker` event), `name_recovered` (1.0, #67: a tool call's name carried stray text and a tool-call marker before a registered tool name; the harness ran that tool — once per turn, on the turn's last tool result, never on a turn that ends the run) |
| `turn` | | ✓ | integer | 1-based turn number the nudge was issued on |
| `via` | | ✓ | string | 1.0: `tool_result` or `user` — the carrier this nudge rode on (see above). **Sparse**: absent when the run ended on that same turn before the text was delivered (the third empty-reply strike or the sixth cut-off reply → `model_error`; a stall verdict on a text turn → `stalled`); the event is still written, as in 0.9, so nudge counts stay comparable |

### `guardrail_block`

One per call that the tool itself refused with a `BLOCKED:` result. Written by
the tool registry (`ToolRegistry(transcript=…)`), not by the runner — this
moved from `ToolExecutor` in sub-project 3. Since the Worker Action Firewall
decides on every call first, a bash denylist hit or a path outside the
worktree normally appears as a `firewall_denial` instead, and this event only
for a call that the firewall let through.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `tool` | ✓ | ✓ | string | |
| `args` | ✓ | ✓ | object | the validated argument dict actually passed to the tool (unknown keys already dropped, `timeout` already clamped) |
| `reason` | ✓ | ✓ | string | the full `BLOCKED: …` text |

### `firewall_denial`

**v2 only**, issue #138. One per `DENY` outcome from the Firewall's `decide_batch`,
written by the Runner (`dirtywork/firewall_gate.py`), not the registry, for every
denied call at the moment it is reached — immediately before that call's own
`tool_result`. Never written for `ALLOW`. Fields are `outcome.event.to_dict()`
plus `tool`; when every event factory the outcome's path reaches has failed, a
minimal `event_missing` record is written instead (see below). The worker sees
the refusal in the `tool_result` that follows: `BLOCKED: …` when `reason_class`
is `authority`, `ERROR: …` for the other classes. The event carries the reason
as a code and not the refused command or path; the arguments are in that
`tool_result`.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `schema_version` | | ✓ | integer | the `FirewallEvent` schema version (distinct from the transcript's own `schema_version`) |
| `stage` | | ✓ | string | `"request"` or `"action"` — where the decision was made. **Sparse**: absent on an `event_missing` record |
| `turn` | | ✓ | integer | 1-based turn number |
| `call_id` | | ✓ | string | the call's id, capped at 256 chars |
| `tool` | | ✓ | string | the capped name the call's `tool_result` event uses |
| `kind` | | ✓ | string | the canonical action kind. **Sparse**: absent on an `event_missing` record |
| `capabilities` | | ✓ | list | the action's declared capabilities. **Sparse**: absent on an `event_missing` record |
| `decision` | | ✓ | `"deny"` | |
| `reason_code` | | ✓ | string | the `ReasonCode` value |
| `reason_class` | | ✓ | string | `authority`, `malformed`, `bounds`, or `internal` |
| `action_identity` | | ✓ | string | canonical identity of the denied action, a SHA-256 in hex. **Sparse**: absent on an `event_missing` record |
| `semantic_status` | | ✓ | string | **Sparse**: absent on an `event_missing` record |
| `event_missing` | | ✓ | boolean | **Sparse**: present (`true`) only when every event factory the outcome's own path reaches raised — the record then carries only `schema_version`, `turn`, `call_id`, `tool`, `decision`, `reason_code`, `reason_class` and `event_missing`, with `reason_code: "firewall_internal_error"` and `reason_class: "internal"` |

### `sandbox_reset`

**v2 only**, Docker sandbox mode. Emitted when the container is reset — since 1.0 (#61) only
when a stray process could not be killed in place (`stray process after bash`), the container is
unreachable (`container unreachable after bash`), an out-of-memory kill (`oom`), or the watchdog's
worktree sample failed twice (`budget sample failed`). A reset re-initializes the worker's git
metadata in `/gitdir` (index, stashes, local commits and branches); the working tree survives.
Written inside the bash call that triggered it, before that call's `tool_result`; the worker is
told through a `nudge` of kind `sandbox_reset` on the same turn.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `reason` | | ✓ | string | why the reset happened |
| `strays` | | ✓ | list of string | 1.0 (#61), **sparse**: the `docker top` CMD of every non-tether process the reaper saw (in `docker top` order, at most 20, each cut to 200 chars with a trailing `…`); present only when the ladder's first `docker top` had stray rows — `reason` `stray process after bash`, or `oom` found right after an in-place kill |
| `strays_total` | | ✓ | integer | 1.0 (#61), **sparse**: present only when more than 20 rows were seen — then the full count |

### `stray_kill`

**v2 only, 1.0 (#61)**, Docker sandbox mode. Emitted when the reaper found processes that
outlived a `bash` call and killed them in place — the container, its `/tmp` and the worker's git
metadata in `/gitdir` are all kept. Written inside the bash call, before that call's
`tool_result`; the worker is told through a `nudge` of kind `stray_kill` on the same turn (its text
is that carrier's `follow_up`). Never written on a path that ends in a `sandbox_reset`.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `strays` | | ✓ | list of string | the `docker top` CMD of every non-tether row from the first `docker top`, in `docker top` order; at most 20, each cut to 200 chars with a trailing `…`; never empty |
| `strays_total` | | ✓ | integer | **sparse**: present only when more than 20 rows were seen — then the full count |
| `locks_removed` | | ✓ | list of string | **sparse**: present only when the post-kill sweep removed at least one stale git lock (`*.lock` or `gc.pid` under `/gitdir`) — absolute paths, `find` order, at most 20 |
| `locks_removed_total` | | ✓ | integer | **sparse**: present only when more than 20 were removed and the sweep's output was not truncated — then the exact count |

### `verify`

**v2 only**, 0.8 and later, and only when `--verify CMD` was given. One per
execution of the verification command, written on the completion path before
the export runs.

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `round` | | ✓ | integer | 1-based; at most `--verify-rounds` + 1 of them |
| `exit_code` | | ✓ | integer \| null | the integer after `exit code: ` in the bash result; `null` for an `ERROR:`/`BLOCKED:` result that never produced a status |
| `passed` | | ✓ | boolean | true only for exit code 0 |
| `via` | | ✓ | string | 1.0 (#60): **sparse** — present only when feedback for another round was delivered: `finish_result` (the feedback became the `finish` call's result) or `user` (the worker answered in prose, so the feedback is the next user message) |

### Wire shape (1.0, #60)

Two rules the runner enforces on the history it sends every provider:

- **R1 — a harness follow-up never directly follows a tool result.** On a turn
  with at least one addressable tool call, verify feedback becomes the
  `finish` call's own `result` and every nudge is appended to that turn's
  last tool result (`follow_up`); on a turn with none, the follow-up is the
  next `user` message.
- **R2 — an assistant history entry is never droppable.** A reply with no
  addressable tool call and no non-whitespace text is stored as
  `[empty reply]` (`assistant.placeholder`).

Mistral-family templates count only `user` messages and tool-call-free
assistant messages and require them to alternate; a `user` after a `tool`,
or after an assistant message the server dropped as empty, is an HTTP 400.

**Reconstructing what the model was sent.** A tool message is
`result + "\n\n" + follow_up` (`result` alone without a `follow_up`); an
assistant message is `placeholder` when present, else `text`. Three limits:
a non-`finish` `result` is the 2000-char preview (exact only under the cap;
`follow_up` and `finish` results are always exact); on later turns
`trim_messages` replaces the oldest tool results in *history* with
`[result trimmed — re-run the tool if needed]` (their `follow_up` included)
and the transcript records only `run_end.trimmed_turns`, not which results —
so the transcript is exact for what the model saw *when the result was
produced*, not for what a later request re-sent; user-carried nudges are
recorded by `kind` and `via` only (the stall count and the malformed count are
not transcribed), and plain-answer verify feedback is summarized by `verify`
and `run_end.verify` (last round's tail).

### `run_end`

One per run, always the last line. Written by the runner on every terminal
status, and by the CLI's failure paths when the runner never returned (in that
case it carries `status`, `error` and the rows marked **always** below —
run-level fields that are known even when the agent loop never started).

| Field | v1 | v2 | Type | Notes |
|---|---|---|---|---|
| `status` | ✓ | ✓ | string | see the status table below |
| `turns` | ✓ | ✓ | integer | |
| `duration_s` | ✓ | ✓ | number | wall-clock seconds, one decimal |
| `usage` | ✓ | ✓ | object | `{prompt_tokens, completion_tokens}`, cumulative across turns, sanitized (finite, non-negative) |
| `error` | | ✓ | string | only on the CLI failure paths, where `turns`/`duration_s`/`usage` are absent |
| `diff_stat` | | ✓ | string | capped `git diff --stat` against the base commit. Host mode: tracked changes only. Docker mode: already includes new files, since the export stages everything first |
| `untracked` | | ✓ | string | host mode: `git status --porcelain` `??` entries, capped at 64 000 chars. Docker mode: always `""` |
| `patch_path` | | ✓ | string \| null | path to `diff.patch` (Docker mode's container-computed patch) |
| `worktree_bytes` | | ✓ | integer \| null | sampled worktree size from `budget.measure_worktree` |
| `worktree_files` | | ✓ | integer \| null | sampled worktree entry count |
| `escaping_symlinks` | | ✓ | list | symlinks whose target is absolute or escapes the worktree — never followed, always reported |
| `dropped_git_entries` | | ✓ | list | Docker mode: `.git`-named entries under the worktree that the export dropped, relative to `/work`, in `find` order (1.0, #61: the root gitfile `/work/.git` is excluded, and an entry at depth ≥ 2 means its parent directory was a nested repository exported as plain files) |
| `export_status` | | ✓ | string | `"ok"`, `"export_failed: <reason>"`, or `"n/a"` (host mode never exports) |
| `watchdog_violation` | | ✓ | string \| null | Docker mode: the reason the watchdog killed the container, when that happened after the last tool call returned |
| `watchdog_violation_kind` | | ✓ | string \| null | `"budget"` (worktree-size or host-disk-floor breach) or `"sandbox_error"` (the watchdog's own sampling exec failed twice); meaningful only alongside `watchdog_violation` |
| `finalize_error` | | ✓ | string \| null | set when the finalize/export step itself raised after the agent loop finished; the run's own status is unaffected except that `completed` becomes `export_failed`; `KeyboardInterrupt: interrupted during finalize` when an interrupt landed inside the export — the export is attempted once and never re-run, and `run_end.status` is `interrupted` |
| `stuck_on` | | ✓ | object \| null | 0.8: `{command, output, repeats}` for the failing bash call that ended the run as `stuck` (`output` capped at 4000 chars); `null` on every other status |
| `files_changed` | | ✓ | list | 0.8: repo-relative paths the run changed, sorted, capped at 1000. Docker mode: `git diff --cached --name-only <base_commit>` in the container right after the export's `git add -A`. Host mode: `git diff --name-only <base_commit>` plus `git ls-files --others --exclude-standard`. `[]` when nothing changed or the export never ran |
| `files_changed_truncated` | | ✓ | boolean | 0.8: true when `files_changed` was cut at the 1000-path cap |
| `last_tool_result` | | ✓ | object \| null | 0.8: `{tool, args, result}` for the last tool call the runner executed other than `finish` (`args` ≤500 chars, `result` ≤2000 chars, `tool` capped head-and-tail at 200 chars (1.0/#67)); `null` if no tool ever ran |
| `last_assistant_text` | | ✓ | string \| null | 0.8: the model's last non-empty assistant text, capped at 2000 chars; `null` if there was none |
| `verify` | | ✓ | object \| null | 0.8: `{command, exit_code, output_tail, rounds, passed}` for the LAST `--verify` execution (`output_tail` capped at 4000 chars); `null` when `--verify` was not given |
| `trimmed_turns` | | ✓ | integer | **always** — 0.9: the number of turns on which the runner had to replace at least one tool result with `[result trimmed — re-run the tool if needed]` to fit the char budget. A result already trimmed is never recounted, and the final failing trim (the one that ends the run `context_exhausted`) counts if it trimmed anything. `0` on a run that never trimmed, and on the two failure paths where the runner never returned |
| `context_window_source` | | ✓ | string | **always** — 0.9: the same value as `run_start.context_window_source`, repeated at the end so a consumer that reads only the last line still knows where the window came from |
| `batch` | | ✓ | string \| null | only on the CLI failure paths. `run.json` and the stdout JSON name the batch of every run |
| `timeouts` | | ✓ | integer | **always** — 0.9: how many `bash` TOOL CALLS timed out during the run (per call, not per turn). `grep` timeouts and the `--verify` command are excluded. `0` on a run where nothing timed out, and on the two failure paths where the runner never returned |
| `truncations` | | ✓ | integer | **always** — 1.0 (#65): how many TURNS produced a truncation message — a `truncated` nudge or a cut-off tool call's `ERROR: … cut off at the --max-tokens cap …` result (once per turn however many calls were cut). Never reset within a run; the sixth ends the run `model_error` with `aborted after 6 cut-off replies at --max-tokens N: …`. `0` when none, and on the two failure paths |
| `firewall_denials` | | ✓ | integer | **always** — issue #138: how many `DENY` outcomes the Firewall applied, including request-stage rejections and internal errors. `0` on a run with none, and on the two failure paths where the runner never returned (unless a `runner` instance is available, in which case the CLI's failure path overwrites the zero seed from it) |
| `firewall_internal_errors` | | ✓ | integer | **always** — issue #138: the subset of `firewall_denials` whose `reason_code` is `firewall_internal_error`; never greater than `firewall_denials`. `0` on a run with none, and on the two failure paths under the same overwrite rule as `firewall_denials` |
| `changed` | | ✓ | boolean \| null | **always** — 1.0 (#66): whether the newest worktree fingerprint the harness took (at a completion, at a ten-turn check, or first thing when the run ended) differed from the one it took at run start — every repository under the worktree, tracked and untracked-but-not-ignored content plus the root's `HEAD`, so a commit counts and a byte-identical rewrite does not. `null` when the guard could not measure (see `changed_reason`), when the run ended before any measurement after the start one (`interrupted` on turn 1), and on the two failure paths |
| `changed_reason` | | ✓ | string | **Sparse** — 1.0 (#66): present exactly when `changed` is `null` because a fingerprint was attempted and failed or raised — the first diagnostic line of the failed measurement, ≤ 200 chars (git's own `error: …`, `ERROR: command timed out after …`, `[output truncated at 10000 chars — bash output capped]`, `budget: <reason>`, `sandbox: <error>`, `sandbox has no bash`). The CLI echoes it once on stderr as `dirtywork: change guard off: <reason>`. Absent when `changed` is `null` only because nothing was measured after the start |

## Statuses

| Status | v1 | v2 | Meaning |
|---|---|---|---|
| `completed` | ✓ | ✓ | the model called `finish(summary=…)` or replied with a plain answer |
| `max_turns` | ✓ | ✓ | `--max-turns` reached |
| `timeout` | ✓ | ✓ | `--timeout` wall clock reached |
| `context_exhausted` | ✓ | ✓ | history could not be trimmed under the char budget |
| `model_error` | ✓ | ✓ | repeated malformed replies/tool calls, an unreadable response body, or any exception the CLI caught |
| `interrupted` | ✓ | ✓ | an interrupt (Ctrl-C, SIGTERM or SIGHUP) during the sandbox start or the loop, once `run.json` exists; a Ctrl-C, SIGTERM or SIGHUP that arrives while the run is ending does not change its status. `runs export` also records it for a run that was left `running` and whose transcript records no end, and `dirtywork runs end` for such a run whose process is gone |
| `stalled` | | ✓ | `--stall-turns` consecutive turns with no progress (no new tool call, no successful write, no new command output) |
| `stuck` | | ✓ | 0.8: the same **failing** bash command ran `--stuck-repeats` times in a row (fingerprint as the stall detector's: timings/shas stripped); edits in between do not reset the streak, a passing run does |
| `verify_failed` | | ✓ | 0.8: the worker declared itself done, but the `--verify` command exited non-zero on its last allowed round |
| `unchanged` | | ✓ | 1.0 (#66): the run required changes (`resume --feedback`) and the worker completed twice — `finish` or a plain answer — without changing the worktree since the run started; the first completion was refused with the reason as the call's result, the second ended the run here. Nothing was verified; the export is the prior work, unchanged. Exit code 1; resuming it requires `--feedback`, like `completed` |
| `budget_exceeded` | | ✓ | worktree size/file budget or host disk floor breached |
| `sandbox_error` | | ✓ | the sandbox backend failed in a way the run cannot continue past |
| `export_failed` | | ✓ | the run itself completed, but the validated export of the worker's files did not |

## `schema_version` and the stdout JSON contract

`schema_version: 2` also appears in the CLI's single stdout JSON object
(`dirtywork run`'s machine contract — see
[the machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md)). Its fields: `schema_version`, `status`, `worktree`, `branch`,
`transcript`, `turns`, `usage`, `final_message`, `run_dir`, `provider`,
`base_commit`, `resumed_from`, `finalize_error`, `watchdog_violation`,
`watchdog_violation_kind`, `stuck_on`, `files_changed`,
`files_changed_truncated`, `last_tool_result`, `last_assistant_text`, `verify`,
`trimmed_turns`, `timeouts`, `context_window_source`, `truncations`, `changed` (1.0, #65/#66;
`changed_reason` rides along when present), `firewall_denials`, `firewall_internal_errors`, `batch`,
and `export_status` on the exception-recovery path.
Per this project's compatibility rule the stdout JSON may only gain fields,
never lose or rename `status`, `worktree`, `branch`, `transcript`, `turns`,
`usage`, `final_message`.

## `run.json`

Separate from the transcript: `~/.dirtywork/runs/<slug>/run.json` is a single
JSON object (not JSONL), written at run start and merge-updated at run end.

| Field | Written | Notes |
|---|---|---|
| `schema_version` | start | `2` |
| `status` | start, end, export | `"running"` at start, then the terminal status; `dirtywork runs export` sets it for a run left `running` and changes a status that was about the export; `dirtywork runs end` writes it for a run whose process is gone |
| `slug` | start | run slug; the run directory's name |
| `repo` | start | absolute path |
| `worktree` | start | absolute path |
| `branch` | start | `dirtywork/<slug>` |
| `base_commit` | start | |
| `task` | start | |
| `model` | start | |
| `provider` | start | `"openai"` \| `"anthropic"` \| `"ollama"` |
| `context_window` | start | resolved tokens |
| `max_tokens` | start | 0.10: `--max-tokens`, the per-reply output cap. `dirtywork resume` inherits it; a `run.json` written before 0.10 has no such key, and the resume falls back to the 8192 default |
| `reasoning_effort` | start | since 0.16.0: `--reasoning-effort` as given, or null. `dirtywork resume` does not inherit it. A `run.json` written before has no such key; for runs of 0.14.1 to 0.15.1 `run_start.reasoning_effort` has the value |
| `context_window_source` | start, end | 0.9: `flag` \| `env` \| `provider:<name>:server` \| `provider:<name>` \| `default` — which precedence step produced `context_window`. Written at start and repeated at end (including on the two failure paths) so the plain `dirtywork runs show`, which reads only `run.json`, never shows `-` |
| `resumed_from` | start | slug of the run this one continues, or null |
| `batch` | start, end | the name given with `run --batch`, or null; `dirtywork resume` takes it over |
| `resumed_by` | — | written onto the **prior** run's `run.json` when the worker of a resume starts (before 0.16.1: when the resume itself did, even if its worker never started). When the prior run is itself a resume that never started, the run before it gets the mark too. `dirtywork runs clean` of a resume that never started corrects a mark that an older version left: to the run that did continue the work, or to null |
| `branch_from_run` | start | 0.8: the slug `--branch-from @<slug>` named, or null. The resolved branch itself is `run_start.branch_from` |
| `feedback` | start | 0.8: `resume --feedback`/`--feedback-file` text, or null |
| `verify_command` | start | 0.8: `--verify` as given, or null. `dirtywork resume` inherits this (and `verify_rounds`/`verify_timeout` below) when not given, so the gate survives a run that ended before verify ever ran (`max_turns`/`stalled`/`stuck`/`timeout`/`budget_exceeded`) |
| `verify_rounds` | start | 0.8: `--verify-rounds` as given, else `1` |
| `verify_timeout` | start | 0.8: `--verify-timeout` as given (clamped to 1-600 by the runner), else `600` |
| `container` | start | Docker mode container name, else null |
| `volume` | start | Docker mode volume name, else null |
| `tmp_size` | start | 1.0 (#63): Docker mode `--tmp-size`, the canonical lower-cased value (default `1g`); null in host mode. `dirtywork resume` inherits it when the flag is not given; a `run.json` written before 1.0 has no such key, and the resume falls back to the default |
| `gitdir_size` | start | 1.0 (#63): Docker mode `--gitdir-size`, the canonical lower-cased value (default `512m`); null in host mode. `dirtywork resume` inherits it when the flag is not given; a `run.json` written before 1.0 has no such key, and the resume falls back to the default |
| `home_size` | start | 1.0 (#63): Docker mode `--home-size`, the canonical lower-cased value (default `256m`); null in host mode — the `/home/worker` tmpfs cap. Package caches (`~/.nuget/packages`, `~/.npm`, `~/.cache/pip`) live under `$HOME` by default, and this counts against `--memory` alongside `tmp_size`/`gitdir_size`. `dirtywork resume` inherits it when the flag is not given; a `run.json` written before 1.0 has no such key, and the resume falls back to the default |
| `image` | start | `--image` as given (Docker mode), else null |
| `image_digest` | start | registry digest from `RepoDigests`, or null for a locally built image — provenance only |
| `image_pinned` | start | true only when the maintained default image was pinned and enforced |
| `host_pid` | start | the CLI's pid; `resume` uses it to refuse a run still in progress |
| `host_start` | start | new in 0.16.1: names the start of the process `host_pid`, so that a later process with the same number is not taken for the run. Only for comparing: the text differs between systems. null when the system does not say; absent in older records, where a live process with that number counts as the run until there is a verdict |
| `started` | start | UTC ISO-8601 |
| `sandbox` | start | `"docker"` \| `"none"` |
| `ended` | end | UTC ISO-8601. Written before the container and volume are removed. From `dirtywork runs end` it is the time of the last transcript entry, and absent when there is none |
| `exported_at` | export | UTC ISO-8601, set by `dirtywork runs export` when it succeeds; absent otherwise |
| `turns` | end | |
| `diff_stat` | end, export | rewritten by `dirtywork runs export` when it succeeds |
| `export_status` | end, export | `"ok"` \| `"export_failed: …"` \| `"n/a"`; rewritten by `dirtywork runs export`; `dirtywork runs end` copies it from a recorded `run_end` when `run.json` has none |
| `patch_path` | end, export | rewritten by `dirtywork runs export` |
| `worktree_bytes` | end (docker), or export | sampled worktree size from `budget.measure_worktree`; absent in host mode until an export is run |
| `worktree_files` | end (docker), or export | sampled worktree entry count; absent in host mode until an export is run |
| `escaping_symlinks` | end (docker), or export | symlinks whose target is absolute or escapes the worktree — never followed, always reported |
| `dropped_git_entries` | end (docker), or export | `.git`-named entries the export dropped (root gitfile excluded; a nested repository's files are exported as plain files) |
| `finalize_error` | end | |
| `watchdog_violation` | end | |
| `watchdog_violation_kind` | end | |
| `stuck_on` | end | 0.8: `{command, output, repeats}` when the run ended `stuck`, else null |
| `files_changed` | end, export | 0.8: sorted repo-relative paths the run changed, capped at 1000; rewritten by `dirtywork runs export` |
| `files_changed_truncated` | end, export | 0.8: true when the 1000-path cap cut the list |
| `last_tool_result` | end | 0.8: `{tool, args, result}` for the last non-`finish` tool call, or null (`tool` capped head-and-tail at 200 chars (1.0/#67)) |
| `last_assistant_text` | end | 0.8: the last non-empty assistant text (≤2000 chars), or null |
| `verify` | end | 0.8: `{command, exit_code, output_tail, rounds, passed}` for the last `--verify` execution, or null (null whenever verify never ran, even if `--verify` was given — see `verify_command` above, which `dirtywork resume` reads from instead) |
| `trimmed_turns` | end | 0.9: turns on which at least one tool result was trimmed to fit the context budget; `0` when nothing was trimmed |
| `timeouts` | end | 0.9: how many `bash` tool calls timed out; `0` when none did |
| `truncations` | end | 1.0 (#65): turns that produced a truncation message; `0` when none did |
| `firewall_denials` | end | tool calls the Worker Action Firewall refused, malformed calls included; `0` when none were |
| `firewall_internal_errors` | end | how many of those were errors of the firewall itself |
| `changed` | end | 1.0 (#66): whether the worktree fingerprint changed between run start and the run's newest measurement; null when the guard could not measure |
| `changed_reason` | end | 1.0 (#66): why the newest measurement failed, only when `changed` is null for that reason (absent otherwise) |
| `allow_commit` | start | (bool) records whether the run's system prompt told the worker to commit as it went (`--allow-commit`, host mode only — see [the machine contract](https://github.com/JimboSchneider/dirtywork/blob/main/dirtywork/contract/machine-contract.md)). A run that predates the flag has no such key. |
| `verdict` | verdict | written by `dirtywork runs verdict`: `"accept"` \| `"reject"` \| `"cleanup"` |
| `note` | verdict | `--note` text, or null; also written alone by `dirtywork runs note <slug> <text>`, and a verdict without `--note` keeps it |
| `verdict_at` | verdict | UTC ISO-8601 |
| `review_seconds` | verdict | explicit `--review-seconds` or elapsed review timer seconds; a new verdict always has one of the two, and null appears only on older records |
| `review_started_at` | review-start | UTC ISO-8601 timestamp written by `dirtywork runs review-start <slug>`; repeated starts preserve it |
| `review_seconds_source` | verdict | `"timer"` when measured from `review_started_at`, `"manual"` when explicitly supplied; absent on older records |
| `task_type` | dashboard labeling | optional manual primary-task category: `prescribed`, `bugfix`, `feature`, `tests`, `docs`, `refactor`, `maintenance`, `other`, or `demo`; reset removes this field. Automatic suggestions are computed from the full task brief and are never persisted |
| `time_to_verdict_s` | verdict | seconds from `ended` to `verdict_at`; null when the run has no `ended` yet |

Rows marked *verdict* are added post hoc by `dirtywork runs verdict <slug> …`
(a merge-update; no existing key is dropped) and are absent until then, except `note`, which `dirtywork runs note` can write earlier.

`review_seconds` is now also measured automatically from an explicit
`review_started_at` to the verdict when `--review-seconds` is omitted. It is
wall-clock review elapsed time, including checks and pauses. A verdict needs a
started timer or an explicit `--review-seconds`; with neither, `runs verdict`
exits 2 and writes nothing. A run that already has a verdict is refused, so a
saved duration is not replaced. No duration is inferred from worker completion;
older reviews without timing remain null.

`dirtywork runs snapshot <slug>` writes no `run.json` field: it reads `branch`,
`worktree`, `repo`, `status` and `host_pid` and commits the worktree's current
content onto that branch with git plumbing only. The run directory is unchanged.

`dirtywork runs show <slug>` prints this file alongside a tool-call timeline
reconstructed from the transcript. `dirtywork runs show <slug> --markdown
[--out FILE]` exports those same two sources as one Markdown document —
`run.json` for the header block and the `## Result` section (the header's own
`task` field is only a one-line preview; a `## Task` section holds the full
task text), the transcript for one `### Turn N` per `assistant` event with its
`tool_result`s as `<details>` blocks (capped at the transcript's 2000-char
preview; `finish` results are shown in full), a `> **harness → model:**`
callout with the fenced `follow_up` text under a result that carried one,
`_(sent as: [empty reply])_` under an assistant turn stored with a
placeholder, `[not finished]` on a `finish` that did not finish the run, and
its `nudge`/`firewall_denial`/`guardrail_block`/`sandbox_reset`/`stray_kill` events as blockquote callouts
(`stray_kill` and a `sandbox_reset` with `strays` list the killed commands as code spans).
Token counts in the header come from
`run_end.usage`, and the final message from the `finish` call's `summary`,
because `run.json` records neither. As of 0.15 these views print control and
reordering characters from any field as visible `\xNN` or `\uNNNN` escapes.

### Live file-change previews

New runs may contain a best-effort `live_changes.json` artifact with `version: 1`, `state` (`ready`, `unavailable` or `too_large`), `patch`, `captured_at` (UTC timestamp), and `message`. The harness replaces it atomically after edits and commands. It is dashboard preview evidence, not a transcript event or a replacement for the final export. A `ready` patch is bounded to 1 MiB and compares current files with the original base commit. Preview failures never change the run outcome.
