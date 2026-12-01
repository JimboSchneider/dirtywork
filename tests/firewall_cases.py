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
