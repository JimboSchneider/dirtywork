"""The deterministic shell-command analyzer: the nine guardrail denylist
rules copied by value from `dirtywork.guardrails`, pinned to it by a drift
test, and the worktree-reference rewrite without filesystem access (spec
§5)."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from .capabilities import Capability
from .errors import FirewallInternalError
from .reasons import ReasonCode

# ORDER IS THE CONTRACT: the reported reason for a two-rule-match command is
# a documented transcript field (`guardrail_block.reason`) an orchestrating
# agent may key on, so the scan order below matches guardrails._RULES
# exactly. "always" rules are mode-independent policy; "host" rules protect
# the host filesystem and the host repo's shared refs/config and are
# meaningless in docker mode, where the container itself is the boundary.
#
# The patterns read WORDS. The evaluators run them on three
# readings of the command (command_readings in firewall/shell.py): as written,
# with continuation lines joined, and with every redirection taken out. A
# command is denied if any reading is denied; the first reading is tried
# against all rules before the second, so the rule that answers for a command
# denied as written does not change. What is read: words, git's global
# options, redirections and continuation lines. What is not read: quoting,
# other backslash escapes and every shell expansion (variables, braces, globs,
# tilde, command or process substitution, here-document bodies).
#
# WHY the escape targets look the way they do: absolute (/), home (~) and
# parent-relative (..) are the natural accident forms for escaping a
# worktree. `$HOME` is deliberately NOT matched (it resolves inside the
# worktree); the small closed list of toolchain-manager home variables
# (_HOME_KEYED_VARS) IS matched, because those point at the operator's real
# home even though HOME itself is relocated into the worktree. See
# guardrails.py for the full rationale; these fragments are the same Python
# expressions, copied by value, so the two modules read alike.
_ESCAPE_TARGET = r"(?:\./)*(?:/|~|\.\.)"
_TOOLCHAIN_HOMES = (
    ("VOLTA_HOME", ".volta"),
    ("RUSTUP_HOME", ".rustup"),
    ("CARGO_HOME", ".cargo"),
    ("NVM_DIR", ".nvm"),
    ("PYENV_ROOT", ".pyenv"),
)
_HOME_KEYED_VARS = (r"\$\{?(?:" + "|".join(var for var, _ in _TOOLCHAIN_HOMES) + r")\b")
_HOME_ESCAPE_TARGET = r"(?:" + _ESCAPE_TARGET + r"|" + _HOME_KEYED_VARS + r")"
# git accepts global options (-C <path>, -c <key>=<value>, --<flag>[=value],
# -<x>) before the subcommand; every git-subcommand rule below is prefixed
# with this instead of a bare `\bgit\s+`.
# The loop steps over whole words (each step is atomic) but may give steps
# back, so a rule's subcommand is tried at every place an option could end:
# when a word may be an option's value or the subcommand, both readings are
# checked and the command is denied if either matches. The loop takes at most
# _GIT_MAX_OPTS option units; a command with more is denied by its own rule
# (_GIT_TOO_MANY_OPTS, the last rule). There is no exponential blow-up: the
# work per rule is bounded by the number of `git` words times _GIT_MAX_OPTS.
_GIT_OPT_UNIT = (r"(?:(?>(?:-[Cc]|--(?:git-dir|work-tree|namespace|config-env|attr-source|super-prefix))\s+)"
                 r"(?>(?!--\S|-[A-Za-z])\S+\s+)"
                 r"|(?>(?:--\S+|-[A-Za-z]\S*)\s+))")
_GIT_MAX_OPTS = 64
_GIT_OPTS = r"\bgit\s+" + _GIT_OPT_UNIT + "{0,%d}" % _GIT_MAX_OPTS
_GIT_TOO_MANY_OPTS = r"\bgit\s+" + _GIT_OPT_UNIT + "{%d}-" % _GIT_MAX_OPTS
# The file value of the config read exemption is an allowlist: a literal path
# that the shell cannot turn into several words.
_CONFIG_FILE_VALUE = r"(?!-)[A-Za-z0-9_./:@%+=~-]+"
_CONFIG_READ = (r"(?![ \t]+(?:(?:--(?:global|local|system|worktree|show-origin|show-scope|name-only|null"
                r"|includes|no-includes|bool|int|bool-or-int|path|expiry-date|no-type|type=[\w-]+)|-z"
                r"|--file=" + _CONFIG_FILE_VALUE + r"|(?:--file|-f)[ \t]+" + _CONFIG_FILE_VALUE + r")[ \t]+)*"
                r"(?:--get[\w-]*|--list|-l)(?![^\s;|&)`]))")
# After `git branch` or `git tag` the rule reads argument words until the
# command ends (at ; | & or a newline). The & or | of a redirection (2>&1,
# >&2, &>file, >|file) is part of a word, not an end. At most _REF_MAX_ARGS
# words are read; a branch or tag command with more is denied, so the rule
# stays linear in the length of the command.
_REF_MAX_ARGS = 64
_REF_CHAR = r"(?:[^\s;|&]|&(?=>)|(?<=[<>])&|(?<=>)\|)"
_REF_WORD = r"(?>" + _REF_CHAR + r"+)"
_REF_SEP = r"(?>[^\S\n]+)"
_REF_HEAD = r"\b(?>" + _REF_CHAR + r"*)"
_REF_ARGS = _REF_HEAD + r"(?:" + _REF_SEP + _REF_WORD + r"){0,%d}?" % _REF_MAX_ARGS + r"\s+"
_REF_TOO_MANY = _REF_HEAD + r"(?:" + _REF_SEP + _REF_WORD + r"){%d}" % (_REF_MAX_ARGS + 1)


@dataclass(frozen=True)
class ShellRule:
    """One denylist rule: `scope`, `pattern` and `legacy_reason` are copied
    by value from `guardrails._RULES[index]`; `capability` and `reason_code`
    are `guardrails.LEGACY_RULES[index]`'s (spec §5)."""

    index: int
    scope: str  # "always" | "host"
    pattern: str
    legacy_reason: str
    capability: Capability
    reason_code: ReasonCode


SHELL_RULES: "tuple[ShellRule, ...]" = (
    ShellRule(0, "always", r"\bsudo\b",
              "sudo is not allowed",
              Capability.PRIVILEGE, ReasonCode.PRIVILEGE_ESCALATION),
    ShellRule(1, "always", _GIT_OPTS + r"push\b",
              "git push is not allowed — leave changes uncommitted for review",
              Capability.REPO_PUBLISH, ReasonCode.REPO_PUBLISH),
    # A linked worktree SHARES refs/config/objects with the parent repo, so
    # these git subcommands mutate the parent's state from inside the
    # worktree. Denied: git config unless it is a plain read (--get*, --list,
    # -l, after optional scope or format flags), alias and include keys given
    # on the command line, remote add/set-url/remove/rm/rename, update-ref,
    # gc, filter-branch, reflog expire/delete, worktree add/remove/prune/move,
    # branch and tag flags that delete, move, copy, force or change the
    # upstream, every stash form except a plain list or show, and any
    # GIT_CONFIG* assignment except GIT_CONFIG_GLOBAL=/dev/null and
    # GIT_CONFIG_NOSYSTEM=1. Branch and tag flags are found anywhere among
    # the first _REF_MAX_ARGS argument words, also after a redirection; a
    # branch or tag command with more argument words is denied. A GIT_CONFIG
    # assignment written with = or += is denied; a bare mention of the name
    # is allowed. Creating a branch or tag is allowed. These rules read
    # plainly written commands only; they are not a complete list of what
    # git can write.
    ShellRule(2, "host",
              r"(?:" + _GIT_OPTS + r"(?:\S*(?:alias|include|includeif)\."
              r"|config\b" + _CONFIG_READ
              + r"|remote\s+(add|set-url|remove|rm|rename)\b"
              r"|(update-ref|gc|filter-branch)\b"
              r"|reflog\s+(expire|delete)\b"
              r"|worktree\s+(add|remove|prune|move)\b"
              r"|branch" + _REF_ARGS + r"(?:-[A-Za-z]*[dmcfu]|--(?:d|mo|cop|forc|se|u|e)[\w-]*\b)"
              r"|tag" + _REF_ARGS + r"(?:-[A-Za-z]*[df]|--(?:d|forc)[\w-]*\b)"
              r"|(?:branch|tag)" + _REF_TOO_MANY
              + r"|stash\b(?![ \t]+(?:list|show)(?:[ \t]+(?:-p|--patch|--stat|--oneline|--name-only|--name-status|-\d+|stash@\{\d+\}))*(?:[ \t]*(?:2>&1|[12]?>>?[ \t]*/dev/null(?![^\s;|)])))*[ \t]*(?:$|[;|\n)]|&&))"
              r")|\bGIT_CONFIG(?!_GLOBAL=/dev/null(?![^\s;|&)])|_NOSYSTEM=1(?![^\s;|&)]))\w*\+?=)",
              "git command that writes the parent repo's shared refs/config is not allowed",
              Capability.REPO_CONTROL, ReasonCode.REPO_CONTROL),
    ShellRule(3, "host",
              r"(?:^|[|;&])(?>[^|;&]*?\b(?:rm|mv|chmod|chown)\b)[^|;&]*\s['\"]?"
              + _HOME_ESCAPE_TARGET,
              "destructive command targeting a path outside the worktree",
              Capability.HOST_FS, ReasonCode.HOST_FS_DESTRUCTIVE),
    ShellRule(4, "always",
              r"\b(curl|wget)\b[^|;&]*\|\s*+['\"]?\w*\s*"
              r"((ba|z|da)?sh|python[0-9.]*|node|ruby|perl)\b",
              "piping a download into an interpreter is not allowed",
              Capability.REMOTE_CODE_EXEC, ReasonCode.REMOTE_CODE_EXEC),
    ShellRule(5, "always", r"\b(osascript|launchctl|shutdown|reboot|killall)\b",
              "system-control commands are not allowed",
              Capability.SYSTEM_CONTROL, ReasonCode.SYSTEM_CONTROL),
    ShellRule(6, "host",
              r">>?\s*['\"]?(?!/dev/null)" + _HOME_ESCAPE_TARGET,
              "redirecting output outside the worktree is not allowed",
              Capability.HOST_FS, ReasonCode.HOST_FS_REDIRECT),
    ShellRule(7, "host",
              r"\b(cd|pushd)\s+['\"]?" + _HOME_ESCAPE_TARGET,
              "changing directory out of the worktree is not allowed",
              Capability.HOST_FS, ReasonCode.HOST_FS_CHDIR),
    ShellRule(8, "always", _GIT_TOO_MANY_OPTS,
              f"more than {_GIT_MAX_OPTS} options before a git subcommand is not allowed",
              Capability.REPO_PUBLISH, ReasonCode.REPO_PUBLISH),
)

_COMPILED: "tuple[re.Pattern, ...]" = tuple(
    re.compile(rule.pattern, re.IGNORECASE) for rule in SHELL_RULES
)

ROOT_BOUNDARY = r"""(?=[/\s'"]|$)"""  # root must end at a path/word boundary


@dataclass(frozen=True)
class ShellMatch:
    """The first matching rule for a command (spec §5)."""

    index: int
    capability: Capability
    reason_code: ReasonCode
    legacy_reason: str


# A redirection: an optional file descriptor number or {name} at the start of
# a word, the operator, optional blanks, and the target word, which ends at
# white space or at ; | & < >.
_REDIRECTION = re.compile(
    r"(?:(?<![^\s;|&<>])(?:\d++|\{\w++\}))?"
    r"(?:&>>?|>>?&?|<<<|<<-?|<>|<&?)[|!]?"
    r"[ \t]*+"
    r"[^\s;|&<>]*+")


def command_readings(command: str) -> "tuple[str, ...]":
    """The texts the rules are run on, in order: the command as written, the
    same with continuation lines joined, and that with every redirection
    taken out. A reading equal to an earlier one is dropped. The rules read
    words; the shell lets a redirection or a line break stand between them.
    The command that runs is never changed."""
    joined = command.replace("\\\n", "")
    out = [command]
    for text in (joined, _REDIRECTION.sub(" ", joined)):
        if text not in out:
            out.append(text)
    return tuple(out)


def rewrite_worktree_refs(command: str, roots: "tuple[str, ...]") -> str:
    """Rewrite absolute references to a worktree root to a relative `.` form
    in the string being checked; the command that would actually execute is
    never touched (spec §5). `roots` must already be given longest first;
    this never sorts, never resolves, and never touches the filesystem."""
    checked = command
    for root in roots:
        checked = re.sub(re.escape(root) + ROOT_BOUNDARY, ".", checked)
    return checked


def analyze_command(
    command: str, *, mode: str, worktree_roots: "tuple[str, ...]"
) -> Optional[ShellMatch]:
    """Return the first matching rule for `command`, or None (spec §5).

    Host mode rewrites worktree references first, then scans every rule, in
    the original order (`guardrail_block.reason` is a documented transcript
    field an orchestrating agent may key on). Docker mode skips the rewrite
    (there is no worktree path for a container-scoped command to be
    rewritten against) and skips "host"-scoped rules, since the container
    itself is the boundary they would otherwise duplicate. Never raises on
    any `str` command; raises FirewallInternalError on an unknown mode or a
    non-str command, so unrecognized internal state fails closed instead of
    falling through to ALLOW.

    The rules run on each reading of the command (see command_readings), the
    command as written first, because the shell lets a redirection or a line
    break stand between the words the rules read.
    """
    if mode not in ("host", "docker"):
        raise FirewallInternalError(f"unknown mode: {mode!r}")
    if not isinstance(command, str):
        raise FirewallInternalError(f"command must be a str: {type(command)!r}")

    checked = rewrite_worktree_refs(command, worktree_roots) if mode == "host" else command

    for text in command_readings(checked):
        for i, rule in enumerate(SHELL_RULES):
            if mode == "docker" and rule.scope != "always":
                continue
            if _COMPILED[i].search(text):
                return ShellMatch(rule.index, rule.capability, rule.reason_code, rule.legacy_reason)
    return None
