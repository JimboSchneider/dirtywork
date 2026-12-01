# Worker Action Firewall F: static and file tools through policy — implementation plan

> **For agentic workers:** this plan is executed by the released `dirtywork` with a local worker model, per the repository's dogfood rule. Each task below is one worker brief, reproduced verbatim in a fenced block. Claude generated each brief from a dry run, reviews the produced branch byte for byte, and writes the docs.

**Goal:** prove that the nine static and file tools (`read_file`, `list_dir`, `grep`, `write_file`, `append_file`, `edit_file`, `apply_edits`, `insert_before`, `insert_after`) take the common Firewall gate path, and state the `.git` component rule once.

**Scope:** one behaviour-preserving production refactor (W0b) and three tests-only briefs (W1, W2a, W2b). No rule changes. The compatibility records (spec sections 4 and 5) and the inventory addendum are written by Claude, not the worker.

**Spec:** `docs/superpowers/specs/2026-11-29-issue-139-firewall-static-tools-design.md`

**Base commit:** `d125024` (`main`, release 0.14.1).

## Global Constraints

- Python 3.11 floor (PR #206); follow each file's existing annotation style.
- `dirtywork/firewall/` keeps its import isolation: nothing inside it may import anything outside it. Modules outside the package may import it (decision D9 of the spec).
- Tests only in W1, W2a and W2b: no production file is touched, and every new test passes on the current code.
- The worker writes code and tests. Claude writes `docs/` prose afterwards.
- Baseline before W0b and W1: **2,742 passed, 9 skipped, 38 deselected** on a case-insensitive volume (macOS host).
- Counts from the dry runs (macOS host, case-insensitive volume; Linux figures are in each brief's VERIFY section and were not run):

| Brief | Edit pairs | Suite after, macOS host |
|---|---|---|
| W0b | 12 | 2,743 passed (base 2,742) |
| W1 | 19 | 2,842 passed (base 2,742) |
| W2a | 7 | 2,896 passed |
| W2b | 7 | 3,048 passed (14 Linux skips expected) |

## Worker setup

- Released dirtywork 0.14.1 through `pipx run --spec 'dirtywork==0.14.1'` (check PyPI for a newer release first; the spec was written against 0.14.1).
- Model `qwen/qwen3.6-35b-a3b` on Bionic 1.2.3 with the Splash 1.7.3 engine, served at `http://localhost:1234/v1`.
- Docker sandbox, image `dirtywork-worker-pytest:0.13`.
- Start the sampler first, in the background: `tools/soak_sampler.sh <csv> &` (it blocks in the foreground).

## Run recipe

```
pipx run --spec 'dirtywork==0.14.1' dirtywork run "$(cat brief-139-<id>.txt)" \
  --repo /Users/jimschneider/repos/dirtywork \
  [--branch-from @<previous slug>] \
  --model qwen/qwen3.6-35b-a3b --base-url http://localhost:1234/v1 --max-tokens 16384 \
  --sandbox docker --image dirtywork-worker-pytest:0.13 \
  --verify "python3 -m pytest -q -p no:cacheprovider" --verify-rounds 2 \
  --max-turns 60 --timeout 1800
```

Write each brief's text (the fenced block under its heading below) to `brief-139-<id>.txt` first. Confirm the flag spellings against `dirtywork run --help` for the release in use; the recipe above follows the issue #138 plan, which has not been re-run for 0.14.1. The `--base-url` line is needed only if the local server is not the default endpoint.

## Run order and bases

1. **W0b** from `main` (no `--branch-from`). Independent of the test briefs.
2. **W1** from `main` (no `--branch-from`). W1's tests do not depend on W0b.
3. **W2a** with `--branch-from @<W1 slug>`.
4. **W2b** with `--branch-from @<W2a slug>`.

Each PR merges in order after review and a green host suite. W2a and W2b are stacked: merge W1, then retarget W2a to `main`, then W2b, per the stacked-PR recipe of the issue #137 notes. Never merge a PR without Jim's explicit go-ahead. Before any `--branch-from` run, `git status` must be empty and every asset must be committed.

## Review recipe (per run)

1. Byte comparison: compare the worker's tree on the `dirtywork/<slug>` branch against the dry-run diff for that brief (the `final.diff` of W0b, `final2.diff` of W1, `final.diff` of W2a and W2b). Any difference is a finding, not noise.
2. Full suite on the host, from the scratch Python 3.12 venv recipe in the project notes: `python3 -m pytest -q -p no:cacheprovider`. Compare with the counts in the table above.
3. Mutation spot-check: break one production rule (for W0b, make `is_git_component` case-sensitive; for W1 to W2b, make the policy allow a `.git` write or the Runner skip the DENY branch) and confirm the new tests fail; restore it.
4. Ledger row under `docs/superpowers/bench/` (status, turns, wall, tokens, tok/s, nudges, verdict), one file per brief, following `2026-11-29-issue-139-w0-ledger.md`.
5. If the worker fails a resume-with-feedback, fall back to a Claude implementer and say so in the PR.

## Briefs

Each brief below is reproduced verbatim from its `brief.md`; it is the exact text handed to the worker. The fences are five backticks because the briefs contain triple-backtick fences of their own.

## Brief W0b

`````text
The rule "a path component names the repository metadata directory, compared with `.git` case-insensitively" was written out four times (plus two more in `dirtywork/sandbox/export.py`); this adds one pure helper, `is_git_component(part)` in `dirtywork/firewall/paths.py`, and every site calls it.
One statement of the rule instead of six; behaviour is unchanged, and the existing case-insensitivity tests must pass untouched.

Touch ONLY these files: `dirtywork/firewall/paths.py`, `dirtywork/firewall/policy.py`, `dirtywork/guardrails.py`, `dirtywork/sandbox/docker.py`, `dirtywork/sandbox/export.py`, `tests/test_firewall_paths.py`.

NEVER write_file or append_file; use edit_file with the exact old/new text below. Do not change anything else. Apply every pair in order; each "old" text occurs exactly once at the base (when a later pair is in a file an earlier pair changed, its old text is unaffected). Importing the helper into `dirtywork/guardrails.py`, `dirtywork/sandbox/docker.py` and `dirtywork/sandbox/export.py` is allowed: the firewall isolation tests restrict what `dirtywork/firewall/*` imports, not who imports it.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: dirtywork/firewall/paths.py
KIND: edit_file
old is lines 47-50, inside `def _target_class`.

OLD:
```python
def _target_class(kept: list, is_absolute: bool) -> TargetClass:
    if is_absolute or (kept and kept[0] == ".."):
        return TargetClass.OUTSIDE
    if kept and kept[0].lower() == ".git" and ".." not in kept:
```

NEW:
```python
def is_git_component(part: str) -> bool:
    """True when a single path component names the repository metadata
    directory. The one statement of the rule: the comparison with '.git'
    is case-insensitive, so '.GIT' and '.Git' match. A comparison only,
    never a rewrite. `part` must be a `str` (None-safety is the caller's
    job); a name that merely starts with '.git' (for example '.github')
    does not match."""
    return part.lower() == ".git"


def _target_class(kept: list, is_absolute: bool) -> TargetClass:
    if is_absolute or (kept and kept[0] == ".."):
        return TargetClass.OUTSIDE
    if kept and is_git_component(kept[0]) and ".." not in kept:
```

## PAIR 2
FILE: dirtywork/firewall/policy.py
KIND: edit_file
old is line 14, at module level.

OLD:
```python
from .paths import TargetClass, normalize_path
```

NEW:
```python
from .paths import TargetClass, is_git_component, normalize_path
```

## PAIR 3
FILE: dirtywork/firewall/policy.py
KIND: edit_file
old is line 124, inside `def _deny_relative`.

OLD:
```python
    if first_component is not None and first_component.lower() == ".git" and kind in WRITE_KINDS:
```

NEW:
```python
    if first_component is not None and is_git_component(first_component) and kind in WRITE_KINDS:
```

## PAIR 4
FILE: dirtywork/guardrails.py
KIND: edit_file
old is lines 7-10, at module level.

OLD:
```python
from pathlib import Path


class GuardrailError(Exception):
```

NEW:
```python
from pathlib import Path

from .firewall.paths import is_git_component


class GuardrailError(Exception):
```

## PAIR 5
FILE: dirtywork/guardrails.py
KIND: edit_file
old is line 32, inside `def resolve_in_worktree`.

OLD:
```python
        if rel_parts and rel_parts[0].lower() == ".git":
```

NEW:
```python
        if rel_parts and is_git_component(rel_parts[0]):
```

## PAIR 6
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 14-15, at module level.

OLD:
```python
from ..budget import BudgetExceeded
from ..guardrails import check_bash_command
```

NEW:
```python
from ..budget import BudgetExceeded
from ..firewall.paths import is_git_component
from ..guardrails import check_bash_command
```

## PAIR 7
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is line 94, inside `def _rel`.

OLD:
```python
    if writing and parts and parts[0].lower() == ".git":
```

NEW:
```python
    if writing and parts and is_git_component(parts[0]):
```

## PAIR 8
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 15-16, at module level.

OLD:
```python
from ..osfs import open_nofollow
from ..workspace import MAX_FILES_CHANGED
```

NEW:
```python
from ..firewall.paths import is_git_component
from ..osfs import open_nofollow
from ..workspace import MAX_FILES_CHANGED
```

## PAIR 9
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is line 50, inside `def parse_git_entries`.

OLD:
```python
            if last_component.lower() == ".git":
```

NEW:
```python
            if is_git_component(last_component):
```

## PAIR 10
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is line 236, inside `def extract_validated`.

OLD:
```python
                if any(p.lower() == ".git" for p in parts):
```

NEW:
```python
                if any(is_git_component(p) for p in parts):
```

## PAIR 11
FILE: tests/test_firewall_paths.py
KIND: edit_file
old is line 10, at module level.

OLD:
```python
from dirtywork.firewall.paths import NormalizedPath, TargetClass, normalize_path
```

NEW:
```python
from dirtywork.firewall.paths import NormalizedPath, TargetClass, is_git_component, normalize_path
```

## PAIR 12
FILE: tests/test_firewall_paths.py
KIND: edit_file
old is lines 147-149, inside `def test_target_class_vocabulary_pin`.

OLD:
```python
        "repo_metadata",
        "workspace",
    ]
```

NEW:
```python
        "repo_metadata",
        "workspace",
    ]


def test_is_git_component_is_case_insensitive_and_exact():
    for name in (".git", ".GIT", ".Git", ".gIt"):
        assert is_git_component(name) is True
    for name in ("", ".", "..", "git", ".github", ".gitx", "x.git", ".git ", ".gi"):
        assert is_git_component(name) is False
```

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_firewall_paths.py tests/test_firewall_policy.py tests/test_guardrails_paths.py tests/test_docker_sandbox.py tests/test_runner.py` (expect all pass).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect: `2743 passed, 9 skipped, 38 deselected` on a case-insensitive volume (host macOS). Inside the Linux worker container (case-sensitive) expect `2738 passed, 14 skipped, 38 deselected` (the observed Linux baseline at 0.14.1 is 2737 passed, 14 skipped: the six cases of `test_case_variant_git_write_leaves_real_git_config_unchanged` skip there; this brief adds one passing test; computed, not run).
If a count differs, report it; do not edit tests to make it match.
`````

## Brief W1

`````text
Add regression tests for issue #139 (Worker Action Firewall F): they prove the nine static and file tools (read_file, write_file, append_file, edit_file, apply_edits, insert_before, insert_after, list_dir, grep) take the common Firewall gate path, with `.git` and outside-path denials, lexical-strictness pins, a registry/field-table/capability agreement check, character-bound checks and an AST check that the Runner is the only caller of the registry's execute. A new shared test module `tests/firewall_cases.py` holds the tool-kind sets and per-kind argument builders once; the existing private copies of that table (and the write-name pin in `tests/test_runner.py`) are migrated onto it.
This is tests only: no production file changes, and every new test passes on the current code.

Touch ONLY these files: `tests/firewall_cases.py`, `tests/test_firewall_policy.py`, `tests/test_guardrails_paths.py`, `tests/test_firewall_gate.py`, `tests/test_runner.py`.

`tests/firewall_cases.py` does not exist yet: create it with write_file using the exact text of PAIR 1 (the only permitted write_file). NEVER use write_file or append_file on any other file; use edit_file (or apply_edits) with the exact old/new text below. Apply every pair in order, one at a time; each "old" text occurs exactly once at the brief's base unless the pair says it is chained to an earlier pair, and a chained pair's old text is the last lines of the previous pair's new text, so chained pairs must be applied in order. Do not change anything else.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end).

## PAIR 1
FILE: tests/firewall_cases.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
```python
"""Shared test cases for the tool kinds that take a `path` (issue #139).

Data and tiny pure builders only, imported by the firewall and runner tests so
that "which kinds exist and what valid arguments does each take" is defined
once. The kind sets are derived from the production tables (`FIELD_TABLE`,
`WRITE_KINDS`), so a new path-bearing tool kind shows up in every parametrized
test at once; `test_shared_kind_sets_match_the_spec_names` in
tests/test_firewall_policy.py is the single place the names are typed out.
No test doubles live here and nothing is collected from this module.
"""
from __future__ import annotations

from dirtywork.firewall.normalize import FIELD_TABLE, WRITE_KINDS

# Sorted tuples of ActionKind values (plain strings, as a request names them).
PATH_KINDS = tuple(sorted(
    kind.value for kind, fields in FIELD_TABLE.items() if any(f.name == "path" for f in fields)
))
WRITE_PATH_KINDS = tuple(sorted(kind.value for kind in WRITE_KINDS))
READ_PATH_KINDS = tuple(kind for kind in PATH_KINDS if kind not in WRITE_PATH_KINDS)

# kind -> (path, old, new) -> the tool's arguments. `old` is the text a
# search-and-replace tool looks for, `new` the text it writes.
_FILE_ARGS = {
    "read_file": lambda p, old, new: {"path": p},
    "list_dir": lambda p, old, new: {"path": p},
    "grep": lambda p, old, new: {"pattern": "x", "path": p},
    "write_file": lambda p, old, new: {"path": p, "content": new},
    "append_file": lambda p, old, new: {"path": p, "text": new},
    "edit_file": lambda p, old, new: {"path": p, "old_string": old, "new_string": new},
    "apply_edits": lambda p, old, new: {"path": p, "edits": [{"old": old, "new": new}]},
    "insert_before": lambda p, old, new: {"path": p, "anchor": old, "text": new},
    "insert_after": lambda p, old, new: {"path": p, "anchor": old, "text": new},
}

# The positional arguments the registry hands the sandbox method of each kind,
# for the arguments `_FILE_ARGS` builds (read_file and grep fill in defaults).
_HANDOFF_ARGS = {
    "read_file": lambda p, old, new: (p, 0, 400),
    "list_dir": lambda p, old, new: (p,),
    "grep": lambda p, old, new: ("x", p, None, 30),
    "write_file": lambda p, old, new: (p, new),
    "append_file": lambda p, old, new: (p, new),
    "edit_file": lambda p, old, new: (p, old, new),
    "apply_edits": lambda p, old, new: (p, [{"old": old, "new": new}]),
    "insert_before": lambda p, old, new: (p, old, new),
    "insert_after": lambda p, old, new: (p, old, new),
}


def file_args(kind, path, *, old="a", new="b"):
    """Valid arguments for `kind` aimed at `path`."""
    return _FILE_ARGS[kind](path, old, new)


def handoff_args(kind, path, *, old="a", new="b"):
    """The sandbox-method arguments the registry passes for `file_args(...)`."""
    return _HANDOFF_ARGS[kind](path, old, new)
```

## PAIR 2
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is line 17 at the base, at module level.

OLD:
```python
from dirtywork.firewall.capabilities import ActionKind, Capability
```

NEW:
```python
from dirtywork.firewall.capabilities import BASE_CAPABILITIES, ActionKind, Capability
```

## PAIR 3
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is line 38 at the base, at module level.

OLD:
```python
from dirtywork.firewall.shell import SHELL_RULES
```

NEW:
```python
from dirtywork.firewall.shell import SHELL_RULES

from .firewall_cases import (
    PATH_KINDS,
    READ_PATH_KINDS,
    WRITE_PATH_KINDS,
    file_args,
    handoff_args,
)
```

## PAIR 4
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is lines 119-132 at the base, at module level.

OLD:
```python
_PATH_KIND_ARGS = {
    "read_file": lambda p: {"path": p},
    "write_file": lambda p: {"path": p, "content": "x"},
    "append_file": lambda p: {"path": p, "text": "x"},
    "edit_file": lambda p: {"path": p, "old_string": "a", "new_string": "b"},
    "apply_edits": lambda p: {"path": p, "edits": [{"old": "a", "new": "b"}]},
    "insert_before": lambda p: {"path": p, "anchor": "a", "text": "b"},
    "insert_after": lambda p: {"path": p, "anchor": "a", "text": "b"},
    "list_dir": lambda p: {"path": p},
    "grep": lambda p: {"pattern": "x", "path": p},
}


@pytest.mark.parametrize("kind", sorted(_PATH_KIND_ARGS))
```

NEW:
```python
@pytest.mark.parametrize("kind", PATH_KINDS)
```

## PAIR 5
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is line 139 at the base, inside `def test_benign_relative_path_allowed_for_every_path_kind`.

OLD:
```python
        action = _action(kind, _PATH_KIND_ARGS[kind]("src/thing.py"))
```

NEW:
```python
        action = _action(kind, file_args(kind, "src/thing.py"))
```

## PAIR 6
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is lines 1011-1016 at the base, at module level.

OLD:
```python
_CASE_WRITE_KINDS = (
    "write_file", "append_file", "edit_file", "apply_edits", "insert_before", "insert_after",
)


@pytest.mark.parametrize("kind", _CASE_WRITE_KINDS)
```

NEW:
```python
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
```

## PAIR 7
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is line 1020 at the base, inside `def test_case_variant_git_write_denied_both_modes_with_unfolded_path`.

OLD:
```python
        args = _PATH_KIND_ARGS[kind](path)
```

NEW:
```python
        args = file_args(kind, path)
```

## PAIR 8
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is lines 1044-1045 at the base, inside `def test_case_variant_git_reads_allowed_both_modes`.

OLD:
```python
        for kind in ("read_file", "list_dir", "grep"):
            v = evaluate(_action(kind, _PATH_KIND_ARGS[kind](path)), ctx)
```

NEW:
```python
        for kind in READ_PATH_KINDS:
            v = evaluate(_action(kind, file_args(kind, path)), ctx)
```

## PAIR 9
FILE: tests/test_firewall_policy.py
KIND: edit_file
old is lines 1052-1053 at the base, inside `def test_dotgit_prefixed_names_stay_writable_both_modes`.

OLD:
```python
        v = evaluate(_action("write_file", {"path": path, "content": "x"}), ctx)
        assert v.policy.decision is Decision.ALLOW, (ctx.mode, path)
```

NEW:
```python
        v = evaluate(_action("write_file", file_args("write_file", path)), ctx)
        assert v.policy.decision is Decision.ALLOW, (ctx.mode, path)


# --- issue #139: the nine static and file tools through the file-target rules --

_MODES = ("host", "docker")


def _ctx_for(mode):
    return _ctx_host("/wt") if mode == "host" else _ctx_docker()


def test_shared_kind_sets_match_the_spec_names():
    # The one hand-typed copy of the nine names (spec issue #139 section 5);
    # tests/firewall_cases.py derives its sets from the production tables.
    nine = {
        "read_file", "list_dir", "grep", "write_file", "append_file", "edit_file",
        "apply_edits", "insert_before", "insert_after",
    }
    assert set(PATH_KINDS) == nine
    assert set(READ_PATH_KINDS) == {"read_file", "list_dir", "grep"}
    assert set(WRITE_PATH_KINDS) == nine - set(READ_PATH_KINDS)
    for kind in PATH_KINDS:
        write = kind in WRITE_PATH_KINDS
        expected = Capability.WORKSPACE_WRITE if write else Capability.WORKSPACE_READ
        assert BASE_CAPABILITIES[ActionKind(kind)] == frozenset({expected}), kind
        assert file_args(kind, "p")["path"] == "p", kind
        assert "p" in handoff_args(kind, "p"), kind


@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize("kind", PATH_KINDS)
def test_path_kind_deny_for_every_kind_outside(kind, mode):
    ctx = _ctx_for(mode)
    args = file_args(kind, "../x")
    v = evaluate(_action(kind, args), ctx)
    assert v.policy.decision is Decision.DENY
    assert v.policy.reason_code is ReasonCode.PATH_OUTSIDE_WORKSPACE
    assert v.policy.detail == DETAIL_PATH_OUTSIDE_WORKSPACE
    assert Capability.HOST_FS in v.action.capabilities
    assert BASE_CAPABILITIES[ActionKind(kind)] <= v.action.capabilities
    outcome = decide(_req(kind, args), ctx)
    assert outcome.policy.decision is Decision.DENY
    assert outcome.policy.reason_code is ReasonCode.PATH_OUTSIDE_WORKSPACE
    fields = outcome.event.to_dict()
    assert fields["reason_class"] == "authority"
    assert "host_fs" in fields["capabilities"]
    assert fields["kind"] == kind


@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_git_write_deny_for_every_write_kind(kind, mode):
    ctx = _ctx_for(mode)
    args = file_args(kind, ".git/config")
    v = evaluate(_action(kind, args), ctx)
    assert v.policy.decision is Decision.DENY
    assert v.policy.reason_code is ReasonCode.REPO_METADATA_TARGET
    assert v.policy.detail == DETAIL_REPO_METADATA_TARGET
    assert Capability.REPO_CONTROL in v.action.capabilities
    assert Capability.WORKSPACE_WRITE in v.action.capabilities
    assert Capability.HOST_FS not in v.action.capabilities
    outcome = decide(_req(kind, args), ctx)
    assert outcome.policy.reason_code is ReasonCode.REPO_METADATA_TARGET
    fields = outcome.event.to_dict()
    assert fields["reason_class"] == "authority"
    assert "repo_control" in fields["capabilities"]


@pytest.mark.parametrize("mode", _MODES)
@pytest.mark.parametrize("path", [".git/config", ".git"])
@pytest.mark.parametrize("kind", READ_PATH_KINDS)
def test_git_read_allowed_for_read_kinds(kind, path, mode):
    action = _action(kind, file_args(kind, path))
    v = evaluate(action, _ctx_for(mode))
    assert v.policy.decision is Decision.ALLOW
    assert v.action is action
    assert Capability.REPO_CONTROL not in v.action.capabilities
```

## PAIR 10
FILE: tests/test_firewall_policy.py
KIND: edit_file
CHAINED: old is the last 2 lines of the text added by an earlier pair (lines 1119-1120 of the file once the earlier pairs are applied); apply after it.

OLD:
```python
    assert v.action is action
    assert Capability.REPO_CONTROL not in v.action.capabilities
```

NEW:
```python
    assert v.action is action
    assert Capability.REPO_CONTROL not in v.action.capabilities


@pytest.mark.parametrize("path", [".git.", ".git ", ".git\u200c/config", ".git\u200c"])
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_git_lookalike_names_stay_allowed_for_every_write_kind(kind, path):
    # Sibling entries on APFS, not aliases of `.git`: the case fold must not
    # grow into a general normalizer. HFS+ and NTFS aliasing is not claimed.
    for ctx in (_ctx_host("/wt"), _ctx_docker()):
        v = evaluate(_action(kind, file_args(kind, path)), ctx)
        assert v.policy.decision is Decision.ALLOW, (ctx.mode, kind, path)


@pytest.mark.parametrize("kind", PATH_KINDS)
def test_lexical_strictness_pinned(kind):
    # Spec issue #139 section 4 items 2 to 4: the gate is lexical, so it is
    # stricter than a resolving tool. Each denial below was legal for the
    # legacy tool.
    write = kind in WRITE_PATH_KINDS
    # A path that leaves the worktree and re-enters it by name.
    for ctx in (_ctx_host("/wt"), _ctx_docker()):
        for path in ("../wt/f.txt", "sub/../../wt/f.txt", "a/../../x"):
            v = evaluate(_action(kind, file_args(kind, path)), ctx)
            assert v.policy.decision is Decision.DENY, (ctx.mode, path)
            assert v.policy.reason_code is ReasonCode.PATH_OUTSIDE_WORKSPACE, (ctx.mode, path)
    # `..` over a symlink, expressed lexically: collapsed by normpath, so a
    # write sees `.git/x` and a read sees an ordinary path.
    for ctx in (_ctx_host("/wt"), _ctx_docker()):
        v = evaluate(_action(kind, file_args(kind, "a/../.git/x")), ctx)
        if write:
            assert v.policy.decision is Decision.DENY, ctx.mode
            assert v.policy.reason_code is ReasonCode.REPO_METADATA_TARGET, ctx.mode
        else:
            assert v.policy.decision is Decision.ALLOW, ctx.mode
    # An absolute path through an alias root: only the two given roots count.
    roots = _ctx_host("/wt", "/real/wt")
    for path in ("/wt/f.txt", "/real/wt/f.txt"):
        assert evaluate(_action(kind, file_args(kind, path)), roots).policy.decision is Decision.ALLOW, path
    v = evaluate(_action(kind, file_args(kind, "/alias/wt/f.txt")), roots)
    assert v.policy.decision is Decision.DENY
    assert v.policy.reason_code is ReasonCode.PATH_OUTSIDE_WORKSPACE
    assert Capability.HOST_FS in v.action.capabilities
```

## PAIR 11
FILE: tests/test_guardrails_paths.py
KIND: edit_file
old is lines 75-83 at the base, at module level.

OLD:
```python
@pytest.mark.parametrize("kind,args", [
    ("write_file", {"content": "x"}),
    ("append_file", {"text": "x"}),
    ("edit_file", {"old_string": "bare = false", "new_string": "bare = true"}),
    ("apply_edits", {"edits": [{"old": "bare = false", "new": "bare = true"}]}),
    ("insert_before", {"anchor": "[core]", "text": "x\n"}),
    ("insert_after", {"anchor": "[core]", "text": "x\n"}),
])
def test_case_variant_git_write_leaves_real_git_config_unchanged(tmp_path: Path, kind, args):
```

NEW:
```python
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_case_variant_git_write_leaves_real_git_config_unchanged(tmp_path: Path, kind):
```

## PAIR 12
FILE: tests/test_guardrails_paths.py
KIND: edit_file
old is lines 103-104 at the base, inside `def test_case_variant_git_write_leaves_real_git_config_unchanged`.

OLD:
```python
    result = default_registry().execute(
        kind, {"path": ".GIT/config", **args}, sandbox=HostSandbox(repo), deadline=None)
```

NEW:
```python
    args = file_args(kind, ".GIT/config", old="[core]", new="x\n")
    result = default_registry().execute(kind, args, sandbox=HostSandbox(repo), deadline=None)
```

## PAIR 13
FILE: tests/test_guardrails_paths.py
KIND: edit_file
old is line 8 at the base, at module level.

OLD:
```python
from dirtywork.guardrails import GuardrailError, resolve_in_worktree
```

NEW:
```python
from dirtywork.guardrails import GuardrailError, resolve_in_worktree

from .firewall_cases import WRITE_PATH_KINDS, file_args
```

## PAIR 14
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 16-19 at the base, at module level.

OLD:
```python
from dirtywork.firewall import ActionRequest, PolicyContext, decide
from dirtywork.firewall.errors import FirewallInternalError
from dirtywork.firewall.normalize import canonicalize
from dirtywork.firewall.reasons import ReasonCode
```

NEW:
```python
from dirtywork.firewall import ActionRequest, PolicyContext, decide
from dirtywork.firewall.bounds import MAX_PATH_CHARS, MAX_STRING_CHARS
from dirtywork.firewall.capabilities import BASE_CAPABILITIES, ActionKind
from dirtywork.firewall.errors import FirewallInternalError
from dirtywork.firewall.normalize import FIELD_TABLE, canonicalize
from dirtywork.firewall.reasons import ReasonCode
```

## PAIR 15
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 31-32 at the base, at module level.

OLD:
```python
    policy_context_for,
)
```

NEW:
```python
    policy_context_for,
)

from .firewall_cases import PATH_KINDS, WRITE_PATH_KINDS, file_args
```

## PAIR 16
FILE: tests/test_firewall_gate.py
KIND: edit_file
old is lines 473-482 at the base, inside `def test_subprocess_import_isolation_for_firewall_package_still_passes`.

OLD:
```python
        "'dirtywork.guardrails','dirtywork.runner','dirtywork.sandbox') "
        "if m in sys.modules]; "
        "sys.exit(1 if bad else 0)"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(_REPO_ROOT),
        env={"PYTHONPATH": str(_REPO_ROOT), "PATH": os.environ.get("PATH", "")},
    )
    assert proc.returncode == 0
```

NEW:
```python
        "'dirtywork.guardrails','dirtywork.runner','dirtywork.sandbox') "
        "if m in sys.modules]; "
        "sys.exit(1 if bad else 0)"
    )
    proc = subprocess.run(
        [sys.executable, "-c", code],
        cwd=str(_REPO_ROOT),
        env={"PYTHONPATH": str(_REPO_ROOT), "PATH": os.environ.get("PATH", "")},
    )
    assert proc.returncode == 0


# --- issue #139: the nine static and file tools take the common gate path -----


def test_registry_kinds_field_table_and_capabilities_agree():
    kinds = {k.value for k in ActionKind}
    assert set(default_registry().names()) == kinds
    assert {k.value for k in FIELD_TABLE} == kinds
    assert {k.value for k in BASE_CAPABILITIES} == kinds
    assert set(FIELD_TABLE) == set(BASE_CAPABILITIES) == set(ActionKind)
    # The registry's own schemas name the path-bearing tools independently of
    # the field table that tests/firewall_cases.py derives PATH_KINDS from.
    schema_path_kinds = {
        s["function"]["name"] for s in default_registry().schemas()
        if "path" in s["function"]["parameters"]["properties"]
    }
    assert schema_path_kinds == set(PATH_KINDS)


@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_oversize_char_content_denied_for_every_writer(kind):
    # The gate counts characters (MAX_STRING_CHARS); the tool counts bytes
    # (MAX_WRITE_BYTES). One character over the bound is denied at the gate.
    assert MAX_STRING_CHARS == 5 * 1024 * 1024
    args = file_args(kind, "a.txt", new="a" * (MAX_STRING_CHARS + 1))
    for ctx in (_ctx_host("/wt"), _ctx_docker()):
        outcome = _outcome_for(kind, args, ctx=ctx)
        assert outcome.policy.decision.value == "deny", (ctx.mode, kind)
        assert outcome.policy.reason_code is ReasonCode.STRING_TOO_LONG, (ctx.mode, kind)
        assert outcome.event.to_dict()["reason_class"] == "bounds"


@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_multibyte_content_under_char_bound_allowed_at_gate(kind):
    # 2,700,000 two-byte characters: under the character bound, over the
    # 5 MiB write-byte limit. The gate allows; the tool refuses afterwards.
    text = "\u00e9" * 2_700_000
    assert len(text) < MAX_STRING_CHARS < len(text.encode("utf-8"))
    args = file_args(kind, "a.txt", new=text)
    for ctx in (_ctx_host("/wt"), _ctx_docker()):
        outcome = _outcome_for(kind, args, ctx=ctx)
        assert outcome.policy.decision.value == "allow", (ctx.mode, kind)


@pytest.mark.parametrize("kind", PATH_KINDS)
def test_oversize_path_denied_for_every_path_kind(kind):
    assert MAX_PATH_CHARS == 4096
    outcome = _outcome_for(kind, file_args(kind, "a" * (MAX_PATH_CHARS + 1)))
    assert outcome.policy.decision.value == "deny"
    assert outcome.policy.reason_code is ReasonCode.STRING_TOO_LONG
```

## PAIR 17
FILE: tests/test_firewall_gate.py
KIND: edit_file
CHAINED: old is the last 3 lines of the text added by an earlier pair (lines 535-537 of the file once the earlier pairs are applied); apply after it.

OLD:
```python
    outcome = _outcome_for(kind, file_args(kind, "a" * (MAX_PATH_CHARS + 1)))
    assert outcome.policy.decision.value == "deny"
    assert outcome.policy.reason_code is ReasonCode.STRING_TOO_LONG
```

NEW:
```python
    outcome = _outcome_for(kind, file_args(kind, "a" * (MAX_PATH_CHARS + 1)))
    assert outcome.policy.decision.value == "deny"
    assert outcome.policy.reason_code is ReasonCode.STRING_TOO_LONG


def _execute_call_sites(source):
    """Every `<expr>.execute(...)` call in `source`, as (call, ancestors) with
    ancestors listed from the call's parent outwards. Matches `ast.Call` nodes
    only, so comments and docstrings are ignored."""
    tree = ast.parse(source)
    parents = {}
    for node in ast.walk(tree):
        for child in ast.iter_child_nodes(node):
            parents[child] = node
    sites = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "execute":
            chain = []
            cur = node
            while cur in parents:
                cur = parents[cur]
                chain.append(cur)
            sites.append((node, chain))
    return sites


def _mentions_deny(test):
    return any(isinstance(n, ast.Attribute) and n.attr == "DENY" for n in ast.walk(test))


def _gate_shape_problems(call, chain):
    """Reasons `call` does not look like the gated dispatch: not inside a
    function that also calls decide_turn, not after that call, or not in the
    else branch of an if/elif whose test mentions Decision.DENY."""
    problems = []
    func = next((a for a in chain if isinstance(a, (ast.FunctionDef, ast.AsyncFunctionDef))), None)
    gate_lines = []
    if func is not None:
        gate_lines = [
            n.lineno for n in ast.walk(func)
            if isinstance(n, ast.Call) and (
                (isinstance(n.func, ast.Name) and n.func.id == "decide_turn")
                or (isinstance(n.func, ast.Attribute) and n.func.attr == "decide_turn"))
        ]
    if not gate_lines:
        problems.append("no decide_turn call in the enclosing function")
    elif min(gate_lines) > call.lineno:
        problems.append("execute precedes decide_turn")
    nodes = [call] + list(chain)
    in_else = any(
        isinstance(anc, ast.If) and nodes[i] in anc.orelse and _mentions_deny(anc.test)
        for i, anc in enumerate(nodes[1:])
    )
    if not in_else:
        problems.append("not in the else branch of a Decision.DENY test")
    return problems


def test_runner_is_only_caller_of_registry_execute():
    # An architectural heuristic, not the proof that dispatch stays gated.
    # Limits: it does not see a second dispatch under another method name, a
    # direct `sandbox.read_file(...)` call, getattr or alias dispatch, or the
    # harness calls (change-guard fingerprint, drain_notices, verify command).
    # Enforcement is proved by the Runner-level forced-deny test.
    found = []
    for path in sorted((_REPO_ROOT / "dirtywork").rglob("*.py")):
        for call, chain in _execute_call_sites(path.read_text()):
            found.append((path.relative_to(_REPO_ROOT).as_posix(), call, chain))
    assert [f[0] for f in found] == ["dirtywork/runner.py"], [f[0] for f in found]
    _, call, chain = found[0]
    assert _gate_shape_problems(call, chain) == []


def test_execute_call_site_walker_flags_misplaced_calls():
    gated = (
        "def run(self):\n"
        "    outcomes = decide_turn(calls)\n"
        "    if truncated:\n"
        "        pass\n"
        "    elif outcome.policy.decision is Decision.DENY:\n"
        "        pass\n"
        "    else:\n"
        "        self.registry.execute(name, args)\n"
    )
    ungated = {
        "no gate": "def run(self):\n    self.registry.execute(n, a)\n",
        "deny branch": gated.replace("Decision.DENY:\n        pass\n    else:\n        self.registry", "Decision.DENY:\n        self.registry"),
        "wrong test": gated.replace("Decision.DENY", "Decision.ALLOW"),
        "before gate": gated.replace("    outcomes = decide_turn(calls)\n", "    self.registry.execute(n, a)\n")
        + "    decide_turn(calls)\n",
        "other function": gated + "\ndef other(self):\n    self.registry.execute(n, a)\n",
    }
    sites = _execute_call_sites(gated)
    assert len(sites) == 1
    assert _gate_shape_problems(*sites[0]) == []
    for label, source in ungated.items():
        problems = [p for site in _execute_call_sites(source) for p in _gate_shape_problems(*site)]
        assert problems, label
```

## PAIR 18
FILE: tests/test_runner.py
KIND: edit_file
old is line 52 at the base, at module level.

OLD:
```python
from .markers import TOOL_CALL_OPEN, TOOL_CALL_CLOSE, TOOL_CALLS
```

NEW:
```python
from .markers import TOOL_CALL_OPEN, TOOL_CALL_CLOSE, TOOL_CALLS
from .firewall_cases import WRITE_PATH_KINDS
```

## PAIR 19
FILE: tests/test_runner.py
KIND: edit_file
old is lines 2398-2399 at the base, inside `def test_mutating_tools_includes_every_tool_that_changes_a_file`.

OLD:
```python
    assert set(_MUTATING_TOOLS) == {"write_file", "append_file", "edit_file",
                                    "apply_edits", "insert_before", "insert_after"}
```

NEW:
```python
    assert set(_MUTATING_TOOLS) == set(WRITE_PATH_KINDS)
```

## VERIFY
1. Touched test files:
   `python3 -m pytest -q -p no:cacheprovider tests/test_firewall_policy.py tests/test_firewall_gate.py tests/test_guardrails_paths.py tests/test_runner.py`
   Expect the three firewall/guardrail files to gain 100 net new cases (base 198, now 298; run them without test_runner.py to compare) and `test_mutating_tools_includes_every_tool_that_changes_a_file` to pass. Case-variant tests skip on a case-sensitive volume only where they already did at the base.
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect on the macOS host: `2842 passed, 9 skipped, 38 deselected` (base was 2742 passed, same skips). Inside the Linux worker container (case-sensitive) expect `2837 passed, 14 skipped, 38 deselected` (the observed Linux baseline at 0.14.1 is 2737 passed, 14 skipped: the six cases of `test_case_variant_git_write_leaves_real_git_config_unchanged` skip there; this brief adds 100 passing cases and no skip; computed, not run).
No test may FAIL; if a count differs, report it; do not edit production code or existing tests.
`````

## Brief W2a

`````text
Add regression tests for issue #139 to `tests/test_runner.py`: a recording sandbox helper, and tests proving that the nine static and file tools (read_file, write_file, append_file, edit_file, apply_edits, insert_before, insert_after, list_dir, grep) take the common Firewall gate path (forced deny, outside-path and .git denials, denial contract parity with bash, canonical argument handoff, NUL rejection).
This is tests only: no production code changes, and every new test passes on the current code.

Touch ONLY: `tests/test_runner.py`. The kind sets and per-kind argument builders come from the existing shared module `tests/firewall_cases.py` (PATH_KINDS, WRITE_PATH_KINDS, file_args, handoff_args); do NOT edit that file and do NOT define any kind list or argument table in test_runner.py.

NEVER use write_file or append_file; use edit_file (one pair at a time, not batched) with the exact old/new text below, in order. Pair 1 is the import line. Pairs 2-7 are chained and MUST be applied in order: each "old" is the last two lines of the previous pair's "new" (pair 2 anchors on the real end of the file). The file has no trailing newline and must still have none after pair 7. Each "old" occurs exactly once at the point where you apply it. Fenced blocks are exact file text; first and last lines are real content.

## PAIR 1
FILE: tests/test_runner.py
KIND: edit_file
old is line 53, the existing `from .firewall_cases import ...` line.

OLD:
```python
from .firewall_cases import WRITE_PATH_KINDS
```

NEW:
```python
from .firewall_cases import PATH_KINDS, WRITE_PATH_KINDS, file_args, handoff_args
```

## PAIR 2
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of the file at the base (real end of file, no trailing newline).

OLD:
```python
    assert tool_msgs[0]["content"].startswith("ERROR:")
    assert _events(tmp)[-1]["event"] == "run_end"
```

NEW:
```python
    assert tool_msgs[0]["content"].startswith("ERROR:")
    assert _events(tmp)[-1]["event"] == "run_end"


# ---- Issue #139: the static and file tools take the common gate path -------

_HARNESS_METHODS = frozenset({"bash", "drain_notices"})
_RECORDED_METHODS = (*PATH_KINDS, *sorted(_HARNESS_METHODS))


class _AllMethodsSandbox(HostSandbox):
    """A HostSandbox that records every sandbox method a tool can call as
    (method_name, positional_args). `tool_calls()` drops the harness-initiated
    entries: the change-guard fingerprint goes through `bash` and the Runner
    reads `drain_notices` itself, so a forced-deny run still shows both."""

    def __init__(self, worktree):
        super().__init__(worktree)
        self.calls = []

    def tool_calls(self):
        return [c for c in self.calls if c[0] not in _HARNESS_METHODS]


def _record_call(method_name):
    real = getattr(HostSandbox, method_name)

    def recorded(self, *args, **kwargs):
        self.calls.append((method_name, args))
        return real(self, *args, **kwargs)

    recorded.__name__ = method_name
    return recorded


for _method_name in _RECORDED_METHODS:
    setattr(_AllMethodsSandbox, _method_name, _record_call(_method_name))
```

## PAIR 3
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 2's NEW text (lines 4955-4956 once pair 2 is applied; not present at the base).

OLD:
```python
for _method_name in _RECORDED_METHODS:
    setattr(_AllMethodsSandbox, _method_name, _record_call(_method_name))
```

NEW:
```python
for _method_name in _RECORDED_METHODS:
    setattr(_AllMethodsSandbox, _method_name, _record_call(_method_name))

def _gate_run(tmp, box, batches, tag="g", **runner_kwargs):
    """Run one scripted Runner over `box`: each item of `batches` is one
    model turn's list of tool calls, then a final text reply. Returns
    (result, events, provider); the transcript is `<tag>.jsonl` under tmp."""
    transcript = Transcript(tmp / f"{tag}.jsonl")
    registry = default_registry(transcript=transcript)
    provider = FakeProvider([_resp(tool_calls=b) for b in batches] + [_resp(content="done")])
    result = Runner(provider, registry, box, transcript, model="m", **runner_kwargs).run("s", "t")
    transcript.close()
    events = [json.loads(l) for l in (tmp / f"{tag}.jsonl").read_text().splitlines()]
    return result, events, provider


def _firewall_denials(events):
    return [e for e in events if e["event"] == "firewall_denial"]
```

## PAIR 4
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 3's NEW text (lines 4971-4972 once pair 3 is applied; not present at the base).

OLD:
```python
def _firewall_denials(events):
    return [e for e in events if e["event"] == "firewall_denial"]
```

NEW:
```python
def _firewall_denials(events):
    return [e for e in events if e["event"] == "firewall_denial"]


@pytest.mark.parametrize("kind", PATH_KINDS)
def test_gate_forced_deny_benign_call_never_reaches_implementation(parts, monkeypatch, kind):
    # The AC1 proof (issue #139): a benign call that the real policy ALLOWs is
    # forced to DENY at the evaluate seam; none of the nine tools may then
    # reach its sandbox method. The control run, with no patch, shows the
    # recording sandbox does see the call, so a zero count is not vacuous.
    import dirtywork.firewall.policy as fw_policy
    from dirtywork.firewall import Decision, PolicyDecision, ReasonCode
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "a.txt").write_text("a\nb\n")
    call = _call("c1", kind, file_args(kind, "a.txt"))
    real = fw_policy.evaluate

    def forced(action, context):
        assert real(action, context).policy.decision is Decision.ALLOW
        return fw_policy.Verdict(action, PolicyDecision(
            Decision.DENY, ReasonCode.PATH_OUTSIDE_WORKSPACE, "forced by test"))

    with monkeypatch.context() as patch:
        patch.setattr(fw_policy, "evaluate", forced)
        box = _AllMethodsSandbox(wt)
        result, events, provider = _gate_run(tmp, box, [[call]], tag="forced")
    assert result.status == "completed"
    assert box.tool_calls() == []
    assert (wt / "a.txt").read_text() == "a\nb\n"
    assert [e["result"] for e in _tool_events(events)] == ["BLOCKED: forced by test"]
    denials = _firewall_denials(events)
    assert len(denials) == 1
    assert denials[0]["reason_code"] == "path_outside_workspace"
    assert denials[0]["reason_class"] == "authority"
    assert denials[0]["kind"] == kind
    assert next(e for e in events if e["event"] == "run_end")["firewall_denials"] == 1

    control_box = _AllMethodsSandbox(wt)
    _, control_events, _ = _gate_run(tmp, control_box, [[call]], tag="control")
    assert [c[0] for c in control_box.tool_calls()] == [kind]
    assert _firewall_denials(control_events) == []
```

## PAIR 5
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 4's NEW text (lines 5010-5011 once pair 4 is applied; not present at the base).

OLD:
```python
    assert [c[0] for c in control_box.tool_calls()] == [kind]
    assert _firewall_denials(control_events) == []
```

NEW:
```python
    assert [c[0] for c in control_box.tool_calls()] == [kind]
    assert _firewall_denials(control_events) == []


@pytest.mark.parametrize("context", ["host", "docker"])
@pytest.mark.parametrize("kind", PATH_KINDS)
def test_gate_denied_static_call_never_reaches_sandbox(parts, kind, context):
    wt, registry, sandbox, transcript, tmp = parts
    box = _AllMethodsSandbox(wt)
    extra = {"policy_context": GATE_CTX} if context == "docker" else {}
    call = _call("c1", kind, file_args(kind, "../x"))
    result, events, provider = _gate_run(tmp, box, [[call]], **extra)
    assert result.status == "completed"
    assert box.tool_calls() == []
    assert not (wt.parent / "x").exists()
    results = [e["result"] for e in _tool_events(events)]
    assert len(results) == 1 and results[0].startswith("BLOCKED:")
    denials = _firewall_denials(events)
    assert len(denials) == 1
    assert denials[0]["reason_code"] == "path_outside_workspace"
    assert denials[0]["kind"] == kind


@pytest.mark.parametrize("context", ["host", "docker"])
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_gate_denied_git_write_never_reaches_sandbox(parts, kind, context):
    wt, registry, sandbox, transcript, tmp = parts
    box = _AllMethodsSandbox(wt)
    extra = {"policy_context": GATE_CTX} if context == "docker" else {}
    call = _call("c1", kind, file_args(kind, ".git/config"))
    result, events, provider = _gate_run(tmp, box, [[call]], **extra)
    assert result.status == "completed"
    assert box.tool_calls() == []
    assert not (wt / ".git").exists()
    results = [e["result"] for e in _tool_events(events)]
    assert len(results) == 1 and results[0].startswith("BLOCKED:")
    denials = _firewall_denials(events)
    assert len(denials) == 1
    assert denials[0]["reason_code"] == "repo_metadata_target"
    assert denials[0]["kind"] == kind
```

## PAIR 6
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 5's NEW text (lines 5048-5049 once pair 5 is applied; not present at the base).

OLD:
```python
    assert denials[0]["reason_code"] == "repo_metadata_target"
    assert denials[0]["kind"] == kind
```

NEW:
```python
    assert denials[0]["reason_code"] == "repo_metadata_target"
    assert denials[0]["kind"] == kind


def test_gate_static_denial_matches_bash_contract_reset(parts):
    # Run 1: a path-rule denial resets the strike streak like a bash denial.
    # Two argument_missing strikes, the write_file denial (reset), then two
    # more strikes: the streak never reaches MAX_CONSECUTIVE_FAILURES (3).
    wt, registry, sandbox, transcript, tmp = parts
    box = _AllMethodsSandbox(wt)
    result, events, provider = _gate_run(tmp, box, [
        [_call("c1", "read_file", {})],
        [_call("c2", "read_file", {})],
        [_call("c3", "write_file", file_args("write_file", "../x"))],
        [_call("c4", "read_file", {})],
        [_call("c5", "read_file", {})],
    ])
    assert result.status == "completed"
    assert [d["reason_code"] for d in _firewall_denials(events)] == [
        "argument_missing", "argument_missing", "path_outside_workspace",
        "argument_missing", "argument_missing"]
    assert box.tool_calls() == []


def test_gate_static_denial_matches_bash_contract_events(parts):
    # Run 2: one write_file denial and one bash `git push` denial in the same
    # batch carry the same contract; only the per-action fields differ.
    wt, registry, sandbox, transcript, tmp = parts
    box = _AllMethodsSandbox(wt)
    result, events, provider = _gate_run(tmp, box, [[
        _call("w1", "write_file", file_args("write_file", "../x")),
        _bash_call("b1", "git push"),
    ]])
    assert result.status == "completed"
    denials = _firewall_denials(events)
    assert [d["call_id"] for d in denials] == ["w1", "b1"]
    file_denial, bash_denial = denials
    assert set(file_denial) == set(bash_denial)
    for key in ("schema_version", "stage", "decision", "reason_class"):
        assert file_denial[key] == bash_denial[key]
    assert file_denial["reason_class"] == "authority"
    for key in ("kind", "call_id", "reason_code", "action_identity", "tool"):
        assert file_denial[key] != bash_denial[key]
    assert file_denial["tool"] == "write_file" and bash_denial["tool"] == "bash"
    assert file_denial["reason_code"] == "path_outside_workspace"
    assert bash_denial["reason_code"] == "repo_publish"
    assert file_denial["semantic_status"] == "semantic_known"
    assert bash_denial["semantic_status"] == "semantic_unknown"
    results = [e["result"] for e in _tool_events(events)]
    assert len(results) == 2 and all(r.startswith("BLOCKED:") for r in results)
    tool_msgs = [m for m in provider.requests[1] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool_msgs] == ["w1", "b1"]
    assert next(e for e in events if e["event"] == "run_end")["firewall_denials"] == 2
    assert box.tool_calls() == []
    assert [c for c in box.calls if c[0] == "bash" and "git push" in c[1][0]] == []
```

## PAIR 7
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 6's NEW text (lines 5101-5102 once pair 6 is applied; not present at the base).

OLD:
```python
    assert box.tool_calls() == []
    assert [c for c in box.calls if c[0] == "bash" and "git push" in c[1][0]] == []
```

NEW:
```python
    assert box.tool_calls() == []
    assert [c for c in box.calls if c[0] == "bash" and "git push" in c[1][0]] == []


@pytest.mark.parametrize("kind", PATH_KINDS)
def test_gate_canonical_handoff_for_every_path_kind(parts, kind):
    # `./a//b.txt` is canonicalized once at the gate: the sandbox method
    # receives `a/b.txt`, not the model's spelling.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "a").mkdir()
    (wt / "a" / "b.txt").write_text("a\nb\n")
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, "./a//b.txt"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    assert result.status == "completed"
    assert _firewall_denials(events) == []
    assert box.tool_calls() == [(kind, handoff_args(kind, "a/b.txt"))]


_NUL_CALLS = {
    "path": ("read_file", file_args("read_file", "a\x00b")),
    "pattern": ("grep", {"pattern": "x\x00y"}),
    "glob": ("grep", {"pattern": "x", "glob": "*.t\x00xt"}),
    "command": ("bash", {"command": "echo a\x00b"}),
}


@pytest.mark.parametrize("field", sorted(_NUL_CALLS))
def test_gate_rejected_nul_call_contract(parts, field):
    # A NUL-rejected call and a valid neighbour in one batch: the rejected one
    # never reaches the sandbox, the neighbour runs, nothing on disk changes.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "a.txt").write_text("a\nb\n")
    before = {p.name: p.read_bytes() for p in wt.iterdir()}
    expected = HostSandbox(wt).read_file("a.txt")
    box = _AllMethodsSandbox(wt)
    tool, args = _NUL_CALLS[field]
    result, events, provider = _gate_run(tmp, box, [[
        _call("n1", tool, args),
        _call("n2", "read_file", file_args("read_file", "a.txt")),
    ]])
    assert result.status == "completed"
    assert [c for c in box.calls if "\\x00" in repr(c)] == []
    assert [c for c in box.calls if c[0] == "bash" and "echo a" in repr(c)] == []
    assert box.tool_calls() == [("read_file", handoff_args("read_file", "a.txt"))]
    tool_msgs = [m for m in provider.requests[1] if m["role"] == "tool"]
    assert [m["tool_call_id"] for m in tool_msgs] == ["n1", "n2"]
    assert tool_msgs[0]["content"].startswith("ERROR:")
    assert tool_msgs[1]["content"] == expected
    denials = _firewall_denials(events)
    assert [d["reason_code"] for d in denials] == ["argument_type_invalid"]
    assert denials[0]["call_id"] == "n1"
    assert {p.name: p.read_bytes() for p in wt.iterdir()} == before
```

## VERIFY
1. Touched file: `python3 -m pytest -q -p no:cacheprovider tests/test_runner.py`
   Expect `306 passed` (252 existing + 54 new), both on a case-insensitive volume and inside the Linux worker container (case-sensitive). No new test skips on either: none uses symlinks, mkfifo or case-insensitivity.
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect `2896 passed, 9 skipped, 38 deselected` on a case-insensitive volume (baseline at the W1 tree was 2842 passed, 9 skipped, 38 deselected). Inside the Linux worker container (case-sensitive) expect `2891 passed, 14 skipped, 38 deselected` (the Linux figure after W1 is 2837 passed, 14 skipped; this brief adds 54 passing cases and no skip; computed, not run).
No test may FAIL; if a count differs, report it; do not edit production code or existing tests.
`````

## Brief W2b

`````text
Add regression tests for issue #139 to `tests/test_runner.py`: the allowed-behaviour matrix (host and docker policy context), and Runner-level proofs that the tools' own second-line refusals still fire after the Firewall gate ALLOWs (symlink escape, symlink into .git, final-component symlinks, directory and FIFO targets, oversized UTF-8 content, the read cap, a case-variant .git write, an option-like path).
This is tests only: no production code changes, and every new test passes on the current code. It builds on the previous brief (W2a): `_AllMethodsSandbox`, `file_args`, `handoff_args`, `PATH_KINDS` and `WRITE_PATH_KINDS` (from `tests/firewall_cases.py`, already imported), `_gate_run` and `_firewall_denials` already exist in the file; do not redefine them.

Touch ONLY: `tests/test_runner.py`. All per-kind arguments come from `file_args(kind, path, old=, new=)` and `handoff_args(...)` in `tests/firewall_cases.py`; do not define any per-kind argument table in the test file.
Owner's rule: keep things DRY and SOLID. Do NOT re-declare any kind list or argument table that `tests/firewall_cases.py` provides (`PATH_KINDS`, `WRITE_PATH_KINDS`, `READ_PATH_KINDS`, `file_args`, `handoff_args`); import and use them.

NEVER use write_file or append_file; use edit_file (or apply_edits) with the exact old/new text below, in order. The 7 pairs are strictly sequential. Pairs 1 and 2 (imports) and pair 3 anchor on the file as it is now (line numbers below are for that file). Pairs 4-7 each anchor on the last two lines of the previous pair's "new" text, so they do not exist until the previous pair is applied: apply in order, never reorder. The file has no trailing newline and must still have none after pair 7. Each "old" occurs exactly once at the point where you apply it. Fenced blocks are exact file text; first and last lines are real content.

## PAIR 1
FILE: tests/test_runner.py
KIND: edit_file
old is the last four lines of the top import block (lines 3-6 of the file now).

OLD:
```python
import json
import shutil
import subprocess
import time
```

NEW:
```python
import json
import os
import shutil
import stat
import subprocess
import threading
import time
```

## PAIR 2
FILE: tests/test_runner.py
KIND: edit_file
old is the single `from .firewall_cases import ...` line (line 53 now, 56 once pair 1 is applied).

OLD:
```python
from .firewall_cases import PATH_KINDS, WRITE_PATH_KINDS, file_args, handoff_args
```

NEW:
```python
from .firewall_cases import PATH_KINDS, READ_PATH_KINDS, WRITE_PATH_KINDS, file_args, handoff_args
```

## PAIR 3
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of the file (real end of file, no trailing newline; lines 5152-5153 now, 5155-5156 once pair 1 is applied).

OLD:
```python
    assert denials[0]["call_id"] == "n1"
    assert {p.name: p.read_bytes() for p in wt.iterdir()} == before
```

NEW:
```python
    assert denials[0]["call_id"] == "n1"
    assert {p.name: p.read_bytes() for p in wt.iterdir()} == before


# ---- Issue #139 (W2b): allowed behaviour and second-line protections ------

# Runner-level pins: after the gate ALLOWs, the tool's own refusals still
# fire (symlinks, file type, size), and allowed calls reach the sandbox with
# the canonical path. Refusal text comes back as an `ERROR:` tool result
# (kind "ok"), so these tests assert the text and the absence of a
# `firewall_denial` event, not a result kind.

_REAL_TEXT = "a\nxb\n"  # holds the builders' default `old` ("a") and the grep pattern ("x")
# write_file and append_file open the target directly; the other write kinds
# read it first and then write, so they refuse a bad target earlier and in
# different words.
_PLAIN_WRITERS = ("write_file", "append_file")
assert set(_PLAIN_WRITERS) <= set(WRITE_PATH_KINDS)  # a renamed write kind fails at import
_READ_MODIFY_WRITERS = tuple(k for k in WRITE_PATH_KINDS if k not in _PLAIN_WRITERS)


def _gate_run_guarded(tmp, box, batches, tag="g", limit=20):
    """`_gate_run` on a daemon thread, so a target that blocks (a FIFO) fails
    the test after `limit` seconds instead of hanging the suite."""
    out = []

    def target():
        try:
            out.append(_gate_run(tmp, box, batches, tag=tag))
        except BaseException as exc:
            out.append(exc)

    worker = threading.Thread(target=target, daemon=True)
    worker.start()
    worker.join(limit)
    assert not worker.is_alive(), "the run blocked"
    if isinstance(out[0], BaseException):
        raise out[0]
    return out[0]


def _make_git_dir(wt):
    """A hand-made `.git` (config and one hook). Not a valid repository on
    purpose: the change guard then stays quiet and one scripted turn is enough."""
    (wt / ".git" / "hooks").mkdir(parents=True)
    (wt / ".git" / "config").write_text("[core]\n")
    (wt / ".git" / "hooks" / "pre-push.sample").write_text("#!/bin/sh\n")


def _assert_tool_refused(box, events, kind):
    """The gate let the call through (no denial, the tool's sandbox method ran
    once) and the tool answered; returns the single tool result text."""
    assert _firewall_denials(events) == []
    assert [c[0] for c in box.tool_calls()] == [kind]
    results = [e["result"] for e in _tool_events(events)]
    assert len(results) == 1
    return results[0]


@pytest.mark.parametrize("context, spelling, expected", [
    ("host", "a/b.txt", "a/b.txt"),
    ("docker", "a/b.txt", "a/b.txt"),
    ("host", "a//b.txt", "a/b.txt"),
    ("docker", "a//b.txt", "a/b.txt"),
    ("host", "./a/b.txt", "a/b.txt"),
    ("docker", "./a/b.txt", "a/b.txt"),
    ("host", "ABSOLUTE", "ABSOLUTE"),
])
@pytest.mark.parametrize("kind", PATH_KINDS)
def test_gate_allowed_matrix_host_and_docker_context(parts, kind, context, spelling, expected):
    # The docker context here drives a HostSandbox double: it proves the gate's
    # verdict and handoff, not DockerSandbox. An in-worktree absolute path is
    # allowed in the host context only, and is handed over as written.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "a").mkdir()
    (wt / "a" / "b.txt").write_text("a\nb\n")
    if spelling == "ABSOLUTE":
        spelling = expected = str(wt / "a" / "b.txt")
    extra = {"policy_context": GATE_CTX} if context == "docker" else {}
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, spelling))
    result, events, provider = _gate_run(tmp, box, [[call]], **extra)
    assert result.status == "completed"
    assert _firewall_denials(events) == []
    assert box.tool_calls() == [(kind, handoff_args(kind, expected))]
    assert not [e["result"] for e in _tool_events(events)][0].startswith("BLOCKED:")


@pytest.mark.parametrize("context", ["host", "docker"])
@pytest.mark.parametrize("path", [".git", ".git/config"])
@pytest.mark.parametrize("kind", READ_PATH_KINDS)
def test_gate_git_read_allowed_reaches_sandbox(parts, kind, path, context):
    wt, registry, sandbox, transcript, tmp = parts
    (wt / ".git").mkdir()
    (wt / ".git" / "config").write_text("[core]\n")
    extra = {"policy_context": GATE_CTX} if context == "docker" else {}
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, path))
    result, events, provider = _gate_run(tmp, box, [[call]], **extra)
    assert _firewall_denials(events) == []
    assert box.tool_calls() == [(kind, handoff_args(kind, path))]
    assert not [e["result"] for e in _tool_events(events)][0].startswith("BLOCKED:")
```

## PAIR 4
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 3's NEW text (lines 5255-5256 once pairs 1-3 are applied; not present before that).

OLD:
```python
    assert box.tool_calls() == [(kind, handoff_args(kind, path))]
    assert not [e["result"] for e in _tool_events(events)][0].startswith("BLOCKED:")
```

NEW:
```python
    assert box.tool_calls() == [(kind, handoff_args(kind, path))]
    assert not [e["result"] for e in _tool_events(events)][0].startswith("BLOCKED:")


@pytest.mark.parametrize("kind", PATH_KINDS)
def test_gate_symlink_escape_refused_by_tool_after_allow(parts, kind):
    # `link -> <dir outside the worktree>`: the gate sees a plain relative path,
    # the tool's containment check refuses after resolving physically.
    wt, registry, sandbox, transcript, tmp = parts
    outside = tmp / "outside"
    outside.mkdir()
    (outside / "x").write_text("secret\n")
    os.symlink(outside, wt / "link")
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, "link/x"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    assert text.startswith("ERROR: Path 'link/x' resolves outside the worktree")
    assert (outside / "x").read_text() == "secret\n"
    assert sorted(p.name for p in outside.iterdir()) == ["x"]


@pytest.mark.parametrize("path", ["glink/pre-commit", "glink/../config"])
@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_gate_symlink_into_git_write_refused_by_tool_after_allow(parts, kind, path):
    # `glink -> .git/hooks`: lexically innocent, so the gate allows; the tool's
    # writing guard refuses once it resolves the link. `glink/../config` is the
    # spelling whose lexical collapse (`config`) differs from the physical one.
    wt, registry, sandbox, transcript, tmp = parts
    _make_git_dir(wt)
    os.symlink(".git/hooks", wt / "glink")
    config = (wt / ".git" / "config").read_bytes()
    hooks = sorted(os.listdir(wt / ".git" / "hooks"))
    entries = sorted(p.name for p in wt.iterdir())
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, path))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    assert text == f"ERROR: Writing inside .git/ is not allowed (got '{path}')."
    assert (wt / ".git" / "config").read_bytes() == config
    assert sorted(os.listdir(wt / ".git" / "hooks")) == hooks
    assert sorted(p.name for p in wt.iterdir()) == entries


@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_gate_final_symlink_refused_by_tool_after_allow(parts, kind):
    # The in-worktree case: `link.txt -> real.txt` is refused by the no-follow
    # open in the tool. An outside-target link is refused earlier by
    # containment (see the symlink escape test) and never reaches O_NOFOLLOW.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "real.txt").write_text(_REAL_TEXT)
    os.symlink("real.txt", wt / "link.txt")
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, "link.txt"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    assert text.startswith("ERROR: 'link.txt' is a symlink; writing through a symlink "
                           "is not allowed even when its target is inside the worktree")
    assert (wt / "real.txt").read_bytes() == _REAL_TEXT.encode()
    assert os.path.islink(wt / "link.txt")
    assert os.readlink(wt / "link.txt") == "real.txt"


@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_gate_final_directory_symlink_refused_by_tool_after_allow(parts, kind):
    # `dlink -> sub`: the two plain writers hit the symlink guard first; the
    # four read-modify-write writers read first and fail on the file type, so
    # the two groups do not share one text.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "sub").mkdir()
    os.symlink("sub", wt / "dlink")
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, "dlink"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    if kind in _PLAIN_WRITERS:
        assert text.startswith("ERROR: 'dlink' is a symlink; writing through a symlink")
    else:
        assert text.startswith("ERROR: cannot read 'dlink'")
        assert text.endswith("is not a regular file (refusing FIFO/device/socket)")
    assert os.path.islink(wt / "dlink")
    assert list((wt / "sub").iterdir()) == []


@pytest.mark.parametrize("kind", ["read_file", "grep"])
def test_gate_readers_follow_in_worktree_final_symlink(parts, kind):
    # Readers follow an in-worktree link by design; only writers refuse it.
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "real.txt").write_text(_REAL_TEXT)
    os.symlink("real.txt", wt / "link.txt")
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, "link.txt"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    assert "xb" in text and not text.startswith("ERROR:")
```

## PAIR 5
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 4's NEW text (lines 5348-5349 once pairs 1-4 are applied; not present before that).

OLD:
```python
    text = _assert_tool_refused(box, events, kind)
    assert "xb" in text and not text.startswith("ERROR:")
```

NEW:
```python
    text = _assert_tool_refused(box, events, kind)
    assert "xb" in text and not text.startswith("ERROR:")


def _non_regular_expectation(kind, target):
    """(prefix, suffix) of the tool text for `kind` aimed at a directory
    (`adir`) or a FIFO (`fifo`)."""
    if kind in _PLAIN_WRITERS:
        if target == "fifo":
            return "ERROR: 'fifo' is not a regular file (refusing FIFO/device/socket)", ""
        verb = "write" if kind == "write_file" else "append to"
        return f"ERROR: cannot {verb} 'adir': [Errno 21] Is a directory", ""
    return f"ERROR: cannot read '{target}':", "is not a regular file (refusing FIFO/device/socket)"


@pytest.mark.parametrize("target", ["adir", "fifo"])
@pytest.mark.parametrize("kind", ["read_file", *WRITE_PATH_KINDS])
def test_gate_non_regular_target_refused_by_tool_after_allow(parts, kind, target):
    # grep is deliberately absent: grep on a FIFO blocks for its full 30 s
    # timeout (spec section 6.3, a known gap tracked outside issue #139).
    wt, registry, sandbox, transcript, tmp = parts
    if target == "adir":
        (wt / "adir").mkdir()
    else:
        if not hasattr(os, "mkfifo"):
            pytest.skip("os.mkfifo is unavailable")
        os.mkfifo(wt / "fifo")
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, target))
    result, events, provider = _gate_run_guarded(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    prefix, suffix = _non_regular_expectation(kind, target)
    assert text.startswith(prefix) and text.endswith(suffix)
    mode = os.lstat(wt / target).st_mode
    assert (stat.S_ISDIR(mode) if target == "adir" else stat.S_ISFIFO(mode))
```

## PAIR 6
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 5's NEW text (lines 5381-5382 once pairs 1-5 are applied; not present before that).

OLD:
```python
    mode = os.lstat(wt / target).st_mode
    assert (stat.S_ISDIR(mode) if target == "adir" else stat.S_ISFIFO(mode))
```

NEW:
```python
    mode = os.lstat(wt / target).st_mode
    assert (stat.S_ISDIR(mode) if target == "adir" else stat.S_ISFIFO(mode))


def _big_text():
    # 2,700,000 characters of two UTF-8 bytes each: 5,400,000 bytes. Under the
    # 5 Mi character bound the gate enforces, over the 5 MiB byte limit the
    # tools enforce.
    return "\u00e9" * 2_700_000


_WRITE_LIMIT_TAIL = "bytes, over the 5242880-byte write limit; nothing was written"


@pytest.mark.parametrize("kind", WRITE_PATH_KINDS)
def test_gate_oversize_bytes_refused_by_tool_after_allow(parts, kind):
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "real.txt").write_text(_REAL_TEXT)
    big = _big_text()
    args = file_args(kind, "new.txt" if kind == "write_file" else "real.txt", new=big)
    box = _AllMethodsSandbox(wt)
    result, events, provider = _gate_run(tmp, box, [[_call("c1", kind, args)]])
    assert _firewall_denials(events) == []
    results = [e["result"] for e in _tool_events(events)]
    assert len(results) == 1
    text = results[0]
    if kind == "apply_edits":
        # The registry refuses the oversize input before the tool is reached.
        assert box.tool_calls() == []
        assert text.startswith("ERROR: bad arguments for apply_edits: input is ")
        assert text.endswith("over the 2097152-byte limit.")
    else:
        assert [c[0] for c in box.tool_calls()] == [kind]
        if kind == "write_file":
            assert text.startswith("ERROR: content is 5400000 bytes, over the 5242880-byte write limit")
        elif kind == "append_file":
            assert text.startswith("ERROR: text is 5400000 bytes, over the 5242880-byte write limit")
        else:
            assert text.startswith("ERROR: result is ") and _WRITE_LIMIT_TAIL in text
    assert (wt / "real.txt").read_text() == _REAL_TEXT
    assert not (wt / "new.txt").exists()


@pytest.mark.parametrize("kind", ["read_file", *_READ_MODIFY_WRITERS])
def test_gate_read_cap_refused_by_tool_after_allow(parts, kind):
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "big.txt").write_bytes(b"a" * (5 * 1024 * 1024 + 10))
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, "big.txt"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, kind)
    assert text.startswith("ERROR: cannot read 'big.txt':")
    assert "over the 5242880-byte read limit" in text
    assert (wt / "big.txt").stat().st_size == 5 * 1024 * 1024 + 10


def test_gate_append_over_write_limit_refused_and_file_unchanged(parts):
    wt, registry, sandbox, transcript, tmp = parts
    (wt / "near.txt").write_bytes(b"a" * (5 * 1024 * 1024 - 5))
    box = _AllMethodsSandbox(wt)
    call = _call("c1", "append_file", file_args("append_file", "near.txt", new="0123456789"))
    result, events, provider = _gate_run(tmp, box, [[call]])
    text = _assert_tool_refused(box, events, "append_file")
    assert text == "ERROR: result is 5242885 bytes, over the 5242880-byte write limit; nothing was written"
    assert (wt / "near.txt").stat().st_size == 5 * 1024 * 1024 - 5
```

## PAIR 7
FILE: tests/test_runner.py
KIND: edit_file
old is the last two lines of pair 6's NEW text (lines 5444-5445 once pairs 1-6 are applied; not present before that).

OLD:
```python
    assert text == "ERROR: result is 5242885 bytes, over the 5242880-byte write limit; nothing was written"
    assert (wt / "near.txt").stat().st_size == 5 * 1024 * 1024 - 5
```

NEW:
```python
    assert text == "ERROR: result is 5242885 bytes, over the 5242880-byte write limit; nothing was written"
    assert (wt / "near.txt").stat().st_size == 5 * 1024 * 1024 - 5


@pytest.mark.parametrize("context", ["host", "docker"])
@pytest.mark.parametrize("kind, path", [(k, ".GIT/config") for k in WRITE_PATH_KINDS]
                         + [("write_file", ".Git/hooks/x")])
def test_gate_case_variant_git_write_never_changes_real_git(parts, kind, path, context):
    # Filesystem-sensitive: on a case-insensitive volume `.GIT` is the real
    # `.git`. The gate denies the spelling before any sandbox method runs. The
    # docker context only proves the policy verdict (a HostSandbox double
    # stands in); it is not covered by Docker execution.
    wt, registry, sandbox, transcript, tmp = parts
    _make_git_dir(wt)
    (tmp / "CaseProbe").write_text("x")
    if not (tmp / "caseprobe").exists():
        pytest.skip("case-sensitive volume")
    config = (wt / ".git" / "config").read_bytes()
    hooks = sorted(os.listdir(wt / ".git" / "hooks"))
    extra = {"policy_context": GATE_CTX} if context == "docker" else {}
    box = _AllMethodsSandbox(wt)
    call = _call("c1", kind, file_args(kind, path))
    result, events, provider = _gate_run(tmp, box, [[call]], **extra)
    assert box.tool_calls() == []
    results = [e["result"] for e in _tool_events(events)]
    assert len(results) == 1 and results[0].startswith("BLOCKED:")
    denials = _firewall_denials(events)
    assert len(denials) == 1
    assert denials[0]["reason_code"] == "repo_metadata_target"
    assert denials[0]["kind"] == kind
    assert (wt / ".git" / "config").read_bytes() == config
    assert sorted(os.listdir(wt / ".git" / "hooks")) == hooks


@pytest.mark.parametrize("context", ["host", "docker"])
def test_gate_option_like_path_allowed_and_handed_over(parts, context):
    # `-delete` is a plain relative name to the gate and reaches the sandbox
    # as written. The Docker `_rel` anchoring (`./-delete`) is pinned at unit
    # level in tests/test_docker_sandbox.py; no Docker run here.
    wt, registry, sandbox, transcript, tmp = parts
    extra = {"policy_context": GATE_CTX} if context == "docker" else {}
    box = _AllMethodsSandbox(wt)
    call = _call("c1", "list_dir", file_args("list_dir", "-delete"))
    result, events, provider = _gate_run(tmp, box, [[call]], **extra)
    text = _assert_tool_refused(box, events, "list_dir")
    assert box.tool_calls() == [("list_dir", handoff_args("list_dir", "-delete"))]
    assert text.startswith("ERROR: cannot list '-delete':")
    assert not (wt / "-delete").exists()
```

## VERIFY
1. Touched file: `python3 -m pytest -q -p no:cacheprovider tests/test_runner.py`
   Expect `458 passed` (306 existing + 152 new) on a case-insensitive volume (macOS). Inside the Linux worker container (case-sensitive) expect `444 passed, 14 skipped`: the 14 cases of `test_gate_case_variant_git_write_never_changes_real_git` skip with "case-sensitive volume"; the FIFO cases run because os.mkfifo exists on Linux (they would skip only where it is missing).
2. Full suite (use timeout=300): `python3 -m pytest -q -p no:cacheprovider`
   Expect `3048 passed, 9 skipped, 38 deselected` on a case-insensitive volume (the W2a state was 2896 passed, 9 skipped, 38 deselected). Inside the Linux worker container (case-sensitive) expect `3029 passed, 28 skipped, 38 deselected` (the Linux figure after W2a is 2891 passed, 14 skipped; this brief adds 138 passing cases and 14 skips; computed, not run).
No test may FAIL; if a count differs, report it; do not edit production code or existing tests.
`````

