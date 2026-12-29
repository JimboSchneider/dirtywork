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
# The patterns read WORDS. The evaluators run them on several readings of the
# command (command_readings, below):
# the command as written and, when it holds white space that bash does not
# split words at, a copy with that white space replaced by _; for each, six
# line forms (as written, with continuation lines joined, the word reading
# _as_bash_words, that reading with an open quote ended at a newline or at
# one of ; & |, and two word readings that leave nothing out: a here-document
# body and a comment are read like any other text, the second also ending an
# open quote at a newline), each also with its redirections
# taken out in two ways. A command is denied if any reading is denied; the
# first reading is tried against all rules before the next, so the rule that
# answers for a command denied as written does not change.
# The line the rules stand on, between reading a command into words and
# expanding them. Read, the way bash reads them: words (split at space, tab and
# newline only), single quotes, double quotes, $'...' and $"..." (delimited;
# what an escape sequence stands for is not decoded), backslash escapes,
# comments, continuation lines, here-document delimiters and where a body ends,
# git's global options, redirections in bash's spellings, a pipe written |&.
# Not read: expansions of every kind (variables, command and process
# substitution, arithmetic, braces, globs, tilde), wherever they stand; the
# text of a here-document body (left out of the first two word readings, which
# skip it up to its delimiter line; the other readings still see it as plain
# text); indirect execution; zsh-only spellings. A quote mark or a
# here-document inside a substitution ("$(cat <<'EOF' ... EOF)", the usual way
# to write a commit message) can make the first word reading lose its place for
# the rest of the command; the second word reading then reads what follows each
# ; & | and newline afresh, which is wrong only when the protected command itself
# has one of those characters inside quotes, and the two that leave nothing out
# read the text the first two skip. The path part of the download rule is
# bounded, so that the rule stays linear. The one thing done
# beyond that line: a redirection is also removed with a substitution that has
# no parentheses inside it taken as part of the target (git >$(mktemp) push).
# The spellings are bash's because the worker shell is bash.
# For a git config read whose file value is outside the allowlist, the
# shared-config rule now answers (before, a later rule answered or the
# command was allowed); this is deliberate.
# Because rules 4 and 6 and the config file value read more than they did, an
# earlier rule can now answer for a command that a later rule answered before;
# the command was denied before and is denied now.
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
              r"\b(curl|wget)\b(?:(?!\b(?:curl|wget)\b)[^|;&])*+\|\s*+['\"]?(?:\S{1025}|(?:\S{0,1024}/)?\w*\s*"
              r"((ba|z|da)?sh|python[0-9.]*|node|ruby|perl)\b)",
              "piping a download into an interpreter is not allowed",
              Capability.REMOTE_CODE_EXEC, ReasonCode.REMOTE_CODE_EXEC),
    ShellRule(5, "always", r"\b(osascript|launchctl|shutdown|reboot|killall)\b",
              "system-control commands are not allowed",
              Capability.SYSTEM_CONTROL, ReasonCode.SYSTEM_CONTROL),
    ShellRule(6, "host",
              r">>?[|&]?\s*['\"]?(?!/dev/null)" + _HOME_ESCAPE_TARGET,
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


# Readings. The rules read words; the shell lets a redirection, a comment, a
# line break or quotes stand between them. command_readings gives the texts: the
# command as written and, when it holds white space that bash does not split
# words at, a copy with that white space replaced by _; for each of the two,
# six line forms (as written; continuation lines joined, nothing else
# resolved; the command as bash splits it into words, _as_bash_words; the same
# with an open quote ended at a newline or at ; & |; and two that leave nothing
# out, one of them also ending an open quote at a newline), and for each form
# the text itself and the text with every redirection taken out in two ways. A reading equal to an earlier one is
# dropped; the command as written is always first.
#
# A redirection is: an optional descriptor (digits or a {name} word) at the
# start of a word; one of bash's operators (&> is not an operator right after |
# or &: bash reads |& and && first); then the target. After >& and <& a dash is
# the whole target, also after blanks, and bash reads what follows as the next
# word; if that is another redirection, glued on, it belongs to the same match.
# Otherwise the target is the next word: it ends at white space or at one of
# ; | & < > ( ). A substitution written as a target is an expansion and is not
# read. The redirections are taken out in two ways: with the target ending at
# its parenthesis (the text inside a substitution stays), and with a
# substitution that has no parentheses inside it taken as part of the target.
#
# A backslash-newline joins two lines unless the backslash is itself escaped
# (an even run of backslashes).
#
# The second line form (continuation lines joined, nothing else resolved) and
# the word readings after the first stay as fallbacks for text the one-pass
# reading loses its place in. The word reading leaves here-document bodies and
# comments out (a pipe at the end of the operator line then stands next to the
# command after the body); the second also follows here-documents and ends an
# open quote at a newline or at one of ; & |. The last two leave nothing out: a
# here-document body is not skipped and a comment is not dropped, so a mistake
# about where one of them starts or ends cannot hide a command.
#
# |& is a pipe plus a redirection, so the reading without redirections keeps
# the pipe. The command that runs is never changed.
_FD = r"(?:\d++|\{[^\s{}]*+\})"
_OP = r"(?:(?<![|&])&>>?|>>|>[&|]?|<<<|<<-?|<>|<&?)"
_CLOSE = r"(?<=[<>]&)[ \t]*+-"
# The next word, ending at white space or at one of ; | & < > ( ).
_TARGET = r"[ \t]*+[^\s;|&<>()]*+"
# The same, with a substitution that has no parentheses inside it taken as part of the word.
_GROUP_TARGET = r"[ \t]*+(?:[$<>]\([^()]*+\)|[^\s;|&<>()])*+"


def _redirection(target: str) -> "re.Pattern[str]":
    """The redirection pattern, with the given pattern for the target word."""
    return re.compile(
        r"(?:(?<![^\s;|&<>()])" + _FD + r")?" + _OP
        + r"(?:" + _CLOSE + _FD + r"?" + _OP + r")*+"
        + r"(?:" + _CLOSE + r"|" + target + r")")


_REDIRECTION = _redirection(_TARGET)
_GROUP_REDIRECTION = _redirection(_GROUP_TARGET)
# White space that bash does not split words at (anything but space, tab and newline).
_OTHER_WHITE_SPACE = re.compile(r"[^\S \t\n]")
# A backslash-newline joins two lines unless the backslash is itself escaped.
_CONTINUATION = re.compile(r"(?<!\\)((?:\\\\)*+)\\\n")
_WORD_BREAK = frozenset(" \t\n;|&()<>")
# Unquoted text with nothing in it that the scanner has to look at.
_ORDINARY = re.compile(r"[^\\'\"$#\s;|&()<>]++")
# Inside quotes these would be read as white space or syntax; there they are plain characters.
_QUOTED_SINGLE = re.compile(r"[\s;|&()<>#\"\\`$]")
_QUOTED_DOUBLE = re.compile(r"[\s;|&()<>#']")
_DOUBLE_RUN = re.compile(r"[^\"\\\n]++")
# The word readings that do not keep a quote open the way bash does: the
# characters at which they end one, as a string, a pattern, and the pattern
# for a run inside double quotes.
_RESTART = {
    "": ("", None, _DOUBLE_RUN),
    "command": ("\n;&|", re.compile(r"[\n;&|]"), re.compile(r"[^\"\\\n;&|]++")),
    "line": ("\n", re.compile(r"\n"), _DOUBLE_RUN),
}
# A reading stops following here-documents after this many whose delimiter
# line was not found. Each such search runs to the end of the command, and
# bash itself can run at most one here-document that has no delimiter line.
_HEREDOC_MISSES = 8


def _past_joins(command: str, pos: int) -> int:
    """pos, moved past any backslash-newline pairs that start there."""
    while command.startswith("\\\n", pos):
        pos += 2
    return pos


def _heredoc_delimiter(command: str, pos: int) -> tuple[str, bool, bool, int]:
    """The delimiter of a here-document whose "<<" ends at pos, as
    (delimiter, strip_tabs, quoted, where the word ends), with quotes and
    escapes resolved."""
    end = len(command)
    pos = _past_joins(command, pos)
    strip = command.startswith("-", pos)
    pos = _past_joins(command, pos + strip)
    while command.startswith((" ", "\t"), pos):
        pos = _past_joins(command, pos + 1)
    word = []
    quoted = False
    while pos < end and command[pos] not in _WORD_BREAK:
        char = command[pos]
        after = _past_joins(command, pos + 1)
        if char == "\\":
            if command.startswith("\n", pos + 1):
                pos += 2
                continue
            word.append(command[pos + 1:pos + 2])
            quoted = True
            pos += 2
        elif char == "'":
            stop = command.find("'", pos + 1)
            if stop < 0:
                stop = end
            word.append(command[pos + 1:stop])
            quoted = True
            pos = stop + 1
        elif char == "$" and command.startswith("$", after):
            word.append("$$")
            pos = after + 1
        elif char == '"' or (char == "$" and command.startswith(("'", '"'), after)):
            mark = '"' if char == '"' else command[after]
            pos = pos + 1 if char == '"' else after + 1
            quoted = True
            while pos < end and command[pos] != mark:
                follows = command[pos + 1:pos + 2]
                if command[pos] != "\\" or not follows:
                    word.append(command[pos])
                    pos += 1
                    continue
                if follows == mark or follows == "\\" or (mark == '"' and follows in "$`"):
                    word.append(follows)
                elif follows != "\n" or mark != '"':
                    word.append("\\" + follows)
                pos += 2
            pos += 1
        else:
            word.append(char)
            pos += 1
    return "".join(word), strip, quoted, pos


def _heredoc_end(command: str, pos: int, delimiter: str, strip: bool, joins: bool) -> int:
    """Where a here-document body that starts at pos ends, its delimiter line
    included, or -1 if no line is the delimiter. joins: the delimiter was
    written without quotes, so bash joins continuation lines in the body
    before it looks for the delimiter."""
    end = len(command)
    while pos < end:
        line = []
        while True:
            stop = command.find("\n", pos)
            if stop < 0:
                stop = end
            part = command[pos:stop]
            pos = stop + 1
            if joins and stop < end and (len(part) - len(part.rstrip("\\"))) % 2:
                line.append(part[:-1])
            else:
                line.append(part)
                break
        text = "".join(line)
        if text == delimiter or (strip and text.lstrip("\t") == delimiter):
            return min(pos, end)
    return -1


def _as_bash_words(command: str, restart: str = "", whole: bool = False) -> str:
    """The command as bash splits it into words, written so that the rules can
    read it: continuation lines joined, comments dropped, quotes and backslash
    escapes resolved. A character that bash takes literally and that the rules
    could mistake for white space or syntax becomes an underscore, and so does
    a word made of empty quotes only. A here-document body is left out, up to
    and including its delimiter line; where no line is the delimiter, the text
    is read on as commands. Expansions are left as they are written.

    restart: where a quote that is still open ends. "" is bash's own reading:
    at its closing mark. "command": also at a newline and at one of ; & |.
    "line": also at a newline. The last two are wrong for a quote that spans
    those characters and right for whatever follows text the first reading
    lost its place in.

    whole: nothing is left out. Here-document bodies and comments are read
    like any other text, so a mistake about where one of them starts or ends
    cannot hide a command."""
    ends, quote_end, double_run = _RESTART[restart]
    follow = not whole
    out = []
    mark = 0  # where in out the current word starts
    in_word = False
    quote = ""
    pending = []  # here-documents whose bodies start after the next newline
    misses = 0  # here-documents whose delimiter line was not found
    pos, end = 0, len(command)
    while pos < end:
        char = command[pos]
        if quote == "'":
            stop = command.find("'", pos)
            if stop < 0:
                stop = end
            line_end = quote_end.search(command, pos, stop) if quote_end else None
            if line_end:
                stop = line_end.start()
            out.append(_QUOTED_SINGLE.sub("_", command[pos:stop]))
            quote = ""
            pos = stop if line_end else stop + 1
        elif quote == "$'":
            if char == "'":
                quote = ""
                pos += 1
            elif char in ends:
                quote = ""
            elif char == "\\":
                out.append("_")
                pos += 1 if command.startswith(tuple(ends), pos + 1) else 2
            else:
                out.append("_" if _QUOTED_SINGLE.match(char) else char)
                pos += 1
        elif char == "\\" and command.startswith("\n", pos + 1):
            pos += 2
        elif quote == '"':
            if char == '"':
                quote = ""
                pos += 1
            elif char == "\\":
                out.append("_")
                pos += 2 if command[pos + 1:pos + 2] in ('"', "\\", "$", "`") else 1
            elif char in ends:
                quote = ""
            elif char == "\n":
                out.append("_")
                pos += 1
            else:
                run = double_run.match(command, pos)
                out.append(_QUOTED_DOUBLE.sub("_", run.group()))
                pos = run.end()
        elif char == "\\":
            escaped = command[pos + 1:pos + 2]
            # A backslash that ends the command: bash 3.2 drops it, later versions keep it.
            out.append("" if not escaped else "_" if escaped == "'" or _QUOTED_SINGLE.match(escaped) else escaped)
            in_word = True
            pos += 2
        elif char == "'" or char == '"':
            quote = char
            in_word = True
            pos += 1
        elif char == "$":
            after = _past_joins(command, pos + 1)
            follows = command[after:after + 1]
            if follows == "'" or follows == '"':
                quote = "$'" if follows == "'" else '"'
                pos = after + 1
            elif follows == "$":
                out.append("$$")
                pos = after + 1
            else:
                out.append("$")
                pos += 1
            in_word = True
        elif char == "#" and not in_word and not whole:
            stop = command.find("\n", pos)
            pos = end if stop < 0 else stop
        elif char in _WORD_BREAK:
            if in_word and not any(out[mark:]):
                out.append("_")
            in_word = False
            out.append(char)
            pos += 1
            if char == "<" and out[-2:-1] == ["<"] and out[-3:-2] != ["<"]:
                after = _past_joins(command, pos)
                if not command.startswith("<", after):
                    delimiter, strip, quoted, stop = _heredoc_delimiter(command, after)
                    if delimiter or quoted:
                        # The operator and its delimiter, written as one plain word
                        # that cannot be taken for the dash of "<<-".
                        plain = _QUOTED_SINGLE.sub("_", delimiter).replace("'", "_") or "_"
                        out.append("-" + plain if strip else "_" + plain[1:] if plain[0] == "-" else plain)
                        pos = stop
                        if follow:
                            pending.append((delimiter, strip, not quoted))
            elif char == "\n" and pending:
                for delimiter, strip, joins in pending:
                    if misses >= _HEREDOC_MISSES:
                        break
                    body_end = _heredoc_end(command, pos, delimiter, strip, joins)
                    if body_end < 0:
                        misses += 1
                    else:
                        pos = body_end
                pending = []
            mark = len(out)
        else:
            run = _ORDINARY.match(command, pos)
            if run:
                out.append(run.group())
                pos = run.end()
            else:
                out.append("_" if char.isspace() else char)
                pos += 1
            in_word = True
    if in_word and not any(out[mark:]):
        out.append("_")
    return "".join(out)


def _without_redirections(text: str) -> tuple[str, ...]:
    """The text with its redirections removed in the two ways (see _GROUP_TARGET)."""
    plain = _REDIRECTION.sub(" ", text).replace("|&", "|")
    if "(" not in text:
        return (plain,)
    return (plain, _GROUP_REDIRECTION.sub(" ", text).replace("|&", "|"))


def command_readings(command: str) -> "tuple[str, ...]":
    """The texts the rules are run on, in order. They are built from the
    command as written and, when it holds white space that bash does not
    split words at (anything \\s matches other than space, tab and newline),
    from a copy in which each such character is replaced by _, so that the
    word stays one word as it does for bash. For each of the two: six line
    forms (as written; continuation lines joined and nothing else resolved;
    _as_bash_words, which leaves here-document bodies and comments out; the
    same with a quote that is still open ended at a newline or at one of
    ; & |; and two that leave nothing out, the second also ending an open
    quote at a newline), each also with every redirection taken out in two
    ways (the target as one plain word, and with a substitution that has no
    parentheses inside it taken as part of the target), |& keeping its pipe.
    The first two readings follow bash; the last two are the safety net:
    wherever the first two leave text out, a mistake about bash could hide a
    command, and these read it. A reading equal to an earlier one is dropped;
    the command as written is always first. The command that runs is never
    changed."""
    out = [command]
    for source in (command, _OTHER_WHITE_SPACE.sub("_", command)):
        for lines in (source, _CONTINUATION.sub(r"\1", source), _as_bash_words(source),
                      _as_bash_words(source, "command"), _as_bash_words(source, whole=True),
                      _as_bash_words(source, "line", whole=True)):
            for text in (lines, *_without_redirections(lines)):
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
