from __future__ import annotations

import os
import re
import shutil
import subprocess
from pathlib import Path

from .firewall.paths import is_git_component
from .firewall.shell import command_readings


class GuardrailError(Exception):
    """Raised when a tool call violates a containment rule."""


def resolve_in_worktree(path_str: str, worktree: Path, writing: bool = False) -> Path:
    """Resolve a tool-supplied path and require it to land inside the worktree.

    Symlinks are followed (Path.resolve), so a link pointing outside is caught.
    For not-yet-existing paths, resolve() still normalizes .. components.
    """
    wt = worktree.resolve()
    raw = Path(path_str)
    candidate = raw if raw.is_absolute() else wt / raw
    resolved = candidate.resolve()

    if not (resolved == wt or wt in resolved.parents):
        raise GuardrailError(
            f"Path '{path_str}' resolves outside the worktree ({resolved}). "
            f"Use paths relative to the worktree root."
        )
    if writing:
        rel_parts = resolved.relative_to(wt).parts
        if rel_parts and is_git_component(rel_parts[0]):
            raise GuardrailError(
                f"Writing inside .git/ is not allowed (got '{path_str}')."
            )
    return resolved

# (reason, pattern) — case-insensitive. BEST-EFFORT accident guards, NOT a
# security boundary: bash is a general shell, so a determined or prompt-injected
# model can still read absolute host paths or obfuscate its way past these. The
# real containment is OS-level sandboxing (see SECURITY.md); these only raise the
# bar for a *confused* model. The escape-target rules match the natural accident
# forms — absolute (/), home (~), and parent-relative (..) — since a worktree at
# <repo>/.worktrees/dw-<slug> is escaped by `../..`. We deliberately do NOT match
# a blanket leading `$`: that would reject ordinary idioms like
# `rm -rf "$BUILD_DIR"`. The one place `$` IS matched is the small, closed list
# of toolchain roots build_env() passes through unredirected (_HOME_KEYED_VARS
# below: VOLTA_HOME/RUSTUP_HOME/CARGO_HOME/NVM_DIR/PYENV_ROOT). Those roots point
# at the OPERATOR's real home even though HOME itself is relocated into the
# worktree, so `rm -rf "$CARGO_HOME"` would otherwise reach outside the worktree
# undetected. `$HOME` itself is deliberately NOT matched: it resolves inside the
# worktree, so `rm -rf $HOME/.cache` is a legitimate in-worktree cleanup.
#
# WHY the cd/pushd and redirect rules below get a worktree-aware rewrite before
# they run: absolute paths INTO the worktree are legitimate — local models cd
# there by absolute path constantly (`cd /abs/repo/.worktrees/dw-slug && pytest`)
# — while everything else absolute (or parent-relative past the root) stays
# blocked. See check_bash_command().
#
# `(?:\./)*` prefix on the escape target: rewriting the worktree root to `.`
# can leave a real escape directly behind it, e.g. `cd /wt/../x` rewrites to
# `cd ./../x` — the target must still match the `..` past that leading `./`.
# NOTE ON SCOPE: none of this — including the git-subcommand rules below —
# blocks a model from writing outside the worktree via an *interpreter*, e.g.
# `python3 -c "open('/tmp/x','w').write('y')"`. Enumerating every interpreter's
# write primitive is not a regex-shaped problem. Host mode (`--sandbox none`)
# does not close that gap; the fix is a real OS process boundary (the Docker
# sandbox, sub-project 2), not a bigger denylist. Documented in
# docs/security.md and SECURITY.md.
#
# ONE ORDERED LIST, because the reported reason for a two-rule-match command
# is a documented transcript field (`guardrail_block.reason`) an orchestrating
# agent may key on — the scan ORDER IS THE CONTRACT, matching main's original
# order exactly (see git show 23a9c22:dirtywork/guardrails.py). Each entry is
# tagged with a scope instead of being split into separate lists, so adding
# docker-mode filtering never reorders anything:
#   - "always" is mode-independent POLICY (not containment): no push (leave
#     changes uncommitted for review), no sudo, no piping a download into an
#     interpreter, no system-control commands. These hold regardless of how
#     the command is contained, so they apply in both modes.
#   - "host" rules exist to protect the HOST filesystem and the host repo's
#     shared refs/config (the git config/remote/update-ref/gc/filter-branch/
#     reflog/worktree/branch -d|-D|-m|-M/tag -d rules, plus the
#     rm/mv/chmod/chown/redirect/cd/pushd escape-target rules). In docker
#     mode the container is its own filesystem with /gitdir discovered through
#     the gitfile at /work/.git (no GIT_DIR in environment) — there is no host
#     filesystem or shared parent repo
#     for a docker-mode command to reach, so these rules would just be false
#     positives there. The real boundary in docker mode is the container
#     itself (--network none, --read-only rootfs, --cap-drop ALL, no host
#     path mounted in but a read-only object store copy — see SECURITY.md);
#     check_bash_command(sandboxed=True) scans only the "always" subset (in
#     this same original order) and skips the worktree-rewrite step (there
#     is no worktree path for the container's commands to be rewritten against).
#
# The patterns read WORDS. The evaluators run them on several readings of the
# command (command_readings, imported from firewall/shell.py):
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
# The path part of the download rule is bounded, so that the rule stays linear.
# The line the rules stand on, between reading a command into words and
# expanding them. Read, the way bash reads them: words (split at space, tab and
# newline only), single quotes, double quotes, $'...' and $"..." (delimited;
# what an escape sequence stands for is not decoded), backslash escapes,
# comments, continuation lines, here-document delimiters and where a body ends,
# git's global options, redirections in bash's spellings, a pipe written |&.
# Not read: expansions of every kind (variables, command and process
# substitution, arithmetic, braces, globs, tilde), wherever they stand; the
# text of a here-document body (left out of the word reading, which skips it up
# to its delimiter line; the readings of the command as written still see it as
# plain text); indirect execution; zsh-only spellings. A quote mark or a
# here-document inside a substitution ("$(cat <<'EOF' ... EOF)", the usual way
# to write a commit message) can make the first word reading lose its place for
# the rest of the command; the second word reading then reads what follows each
# ; & | and newline afresh, which is wrong only when the protected command itself
# has one of those characters inside quotes, and the two that leave nothing out
# read the text the first two skip. The one thing done
# beyond that line: a redirection is also removed with a substitution that has
# no parentheses inside it taken as part of the target (git >$(mktemp) push).
# The spellings are bash's because the worker shell is bash.
# For a git config read whose file value is outside the allowlist, the
# shared-config rule now answers (before, a later rule answered or the
# command was allowed); this is deliberate.
# Because rules 4 and 6 and the config file value read more than they did, an
# earlier rule can now answer for a command that a later rule answered before;
# the command was denied before and is denied now.
_ESCAPE_TARGET = r"(?:\./)*(?:/|~|\.\.)"
# Toolchain managers that key their install root on $HOME unless told otherwise
# (see build_env() / _toolchain_homes() below for why these are passed through
# unredirected). Declared here, ahead of _RULES, so _HOME_KEYED_VARS below is
# built from the SAME list build_env() reads -- one source of truth for which
# vars point at the operator's real home.
_TOOLCHAIN_HOMES = (
    ("VOLTA_HOME", ".volta"),
    ("RUSTUP_HOME", ".rustup"),
    ("CARGO_HOME", ".cargo"),
    ("NVM_DIR", ".nvm"),
    ("PYENV_ROOT", ".pyenv"),
)
# $HOME plus the toolchain roots above: `$VAR` or `${VAR}` referencing any of
# these resolves to the OPERATOR's real home, not the worktree -- see the WHY
# comment above _RULES.
_HOME_KEYED_VARS = (r"\$\{?(?:" + "|".join(var for var, _ in _TOOLCHAIN_HOMES) + r")\b")
_HOME_ESCAPE_TARGET = r"(?:" + _ESCAPE_TARGET + r"|" + _HOME_KEYED_VARS + r")"
# git accepts global options (-C <path>, -c <key>=<value>, --<flag>[=value],
# -<x>) before the subcommand. The old \bgit\s+<subcommand> rules didn't skip
# these, so `git -C ../.. config ...` or `git -c core.hooksPath=x push` had the
# exact same effect as the plain form but slipped past the denylist. Every
# git-subcommand rule below is prefixed with this instead of a bare `\bgit\s+`.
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
_RULES: list[tuple[str, str, str]] = [  # (scope, reason, pattern) — ORDER IS THE CONTRACT
    ("always", "sudo is not allowed", r"\bsudo\b"),
    ("always", "git push is not allowed — leave changes uncommitted for review",
     _GIT_OPTS + r"push\b"),
    # A linked worktree SHARES refs/config/objects with the parent repo, so
    # these git subcommands mutate the parent's state from inside the
    # worktree. core.hooksPath in particular is a persistent
    # host-code-execution pivot. Denied: git config unless it is a plain read
    # (--get*, --list, -l, after optional scope or format flags), alias and
    # include keys given on the command line, remote add/set-url/remove/rm/
    # rename, update-ref, gc, filter-branch, reflog expire/delete, worktree
    # add/remove/prune/move, branch and tag flags that delete, move, copy,
    # force or change the upstream, every stash form except a plain list or
    # show, and any GIT_CONFIG* assignment except GIT_CONFIG_GLOBAL=/dev/null
    # and GIT_CONFIG_NOSYSTEM=1. Branch and tag flags are found anywhere
    # among the first _REF_MAX_ARGS argument words, also after a redirection;
    # a branch or tag command with more argument words is denied. A
    # GIT_CONFIG assignment written with = or += is denied; a bare mention of
    # the name is allowed. Creating a branch or tag is allowed. These rules
    # read plainly written commands only; they are not a complete list of
    # what git can write.
    ("host", "git command that writes the parent repo's shared refs/config is not allowed",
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
     r")|\bGIT_CONFIG(?!_GLOBAL=/dev/null(?![^\s;|&)])|_NOSYSTEM=1(?![^\s;|&)]))\w*\+?=)"),
    ("host", "destructive command targeting a path outside the worktree",
     r"(?:^|[|;&])(?>[^|;&]*?\b(?:rm|mv|chmod|chown)\b)[^|;&]*\s['\"]?"
     + _HOME_ESCAPE_TARGET),
    ("always", "piping a download into an interpreter is not allowed",
     r"\b(curl|wget)\b(?:(?!\b(?:curl|wget)\b)[^|;&])*+\|\s*+['\"]?(?:\S{1025}|(?:\S{0,1024}/)?\w*\s*"
     r"((ba|z|da)?sh|python[0-9.]*|node|ruby|perl)\b)"),
    ("always", "system-control commands are not allowed",
     r"\b(osascript|launchctl|shutdown|reboot|killall)\b"),
    ("host", "redirecting output outside the worktree is not allowed",
     r">>?[|&]?\s*['\"]?(?!/dev/null)" + _HOME_ESCAPE_TARGET),
    ("host", "changing directory out of the worktree is not allowed",
     r"\b(cd|pushd)\s+['\"]?" + _HOME_ESCAPE_TARGET),
    ("always", f"more than {_GIT_MAX_OPTS} options before a git subcommand is not allowed",
     _GIT_TOO_MANY_OPTS),
]

_COMPILED = [(scope, reason, re.compile(pat, re.IGNORECASE)) for scope, reason, pat in _RULES]


_ROOT_BOUNDARY = r"""(?=[/\s'"]|$)"""  # root must end at a path/word boundary


def _rewrite_worktree_refs(command: str, worktree: Path) -> str:
    """Rewrite absolute references to the worktree root to a relative `.` form.

    Tries both str(worktree) and str(worktree.resolve()) as roots (they can
    differ, e.g. macOS /tmp vs /private/tmp) so a caller-supplied symlinked
    worktree path and its resolved form are both recognized. Only rewrites
    the STRING BEING CHECKED, never the command that actually executes.
    """
    roots = []
    for root in (str(worktree), str(worktree.resolve())):
        if root not in roots:
            roots.append(root)
    roots.sort(key=len, reverse=True)  # longer (more specific) root first

    checked = command
    for root in roots:
        checked = re.sub(re.escape(root) + _ROOT_BOUNDARY, ".", checked)
    return checked


def check_bash_command(
    command: str, worktree: Path | None = None, *, sandboxed: bool = False
) -> str | None:
    """Return a rejection reason if the command matches the denylist, else None.

    When `worktree` is given, absolute references to the worktree root are
    rewritten to a relative `.` form before the denylist runs, so cd-ing or
    redirecting INTO the worktree by absolute path is allowed while escapes
    past the root are still blocked. See the WHY comment above _RULES.

    When `sandboxed=True` (docker mode), only the "always"-scoped rules are
    checked (in the same original relative order) and the worktree rewrite
    is skipped — the container is the boundary that makes the "host"-scoped
    rules meaningless (there is no host filesystem or shared parent repo for
    a docker-mode command to reach). See the WHY comment above _RULES.

    Host mode (sandboxed=False, the default) scans every rule in the
    ORIGINAL order (matching main's pre-docker-mode order exactly), because
    `guardrail_block.reason` is a documented transcript field an
    orchestrating agent may key on — which rule matches first for a
    two-rule-match command must not change.

    The rules run on each reading of the command (see command_readings in
    firewall/shell.py), the command as written first, because the shell lets
    a redirection or a line break stand between the words the rules read.
    """
    checked = command if (sandboxed or worktree is None) else _rewrite_worktree_refs(command, worktree)
    for text in command_readings(checked):
        for scope, reason, rx in _COMPILED:
            if sandboxed and scope != "always":
                continue
            if rx.search(text):
                return f"BLOCKED: {reason}. Rework the command to stay inside the worktree."
    return None


# HOME is the worktree, so these files of the repository would be git's global config.
_WORKTREE_GIT_CONFIGS = (".gitconfig", ".config/git/config")
# What git is given as its global config instead: a path below a device. git reads it as "no such
# file" and can never create it. Never the device itself: as root, `git config --global` in a
# script would replace /dev/null with a regular file.
_NO_GIT_CONFIG = "/dev/null/gitconfig"


def build_env(home: str | Path) -> dict:
    """Environment for bash subprocesses.

    Env-var secrets from the parent shell (API keys, tokens) are NOT inherited —
    only PATH/TERM/LANG/TMPDIR are kept so tools stay runnable. HOME is redirected
    to ``home`` (the worktree) so ``~`` and ``$HOME`` resolve INSIDE the worktree
    instead of the operator's home directory — closing the easy secret-read/exfil
    path (``~/.ssh``, ``~/.aws``, ``~/.netrc``). Build caches that key on ``$HOME``
    land in the worktree as a result, which is the intended, more-hermetic trade.

    The per-user site-packages of the worker's own ``python3`` (``pip install
    --user`` — where pytest usually lives), as computed by that interpreter
    under the operator's HOME, is put on PYTHONPATH so it stays importable
    under the redirected HOME; writes still go to the worktree because ``pip
    --user`` keys on HOME, not PYTHONPATH. Likewise the roots of HOME-keyed
    toolchain managers (VOLTA_HOME, RUSTUP_HOME, CARGO_HOME, NVM_DIR,
    PYENV_ROOT) are carried over — kept when the operator's shell sets them,
    else defaulted to the conventional ``~/.volta``-style directory when it
    exists — so their shims do not re-download toolchains into the worktree.

    This is NOT a sandbox: bash is a general shell and can still reference absolute
    host paths (``cat /etc/...``). See SECURITY.md for the real containment story.
    """
    keep = ("PATH", "TERM", "LANG", "TMPDIR")
    env = {k: os.environ[k] for k in keep if k in os.environ}
    env["HOME"] = str(home)
    # A git config in the worktree must not become trusted git config. Without one git keeps its
    # normal behaviour, which the repository's own tests and scripts may rely on.
    if any(os.path.lexists(os.path.join(home, name)) for name in _WORKTREE_GIT_CONFIGS):
        env["GIT_CONFIG_GLOBAL"] = _NO_GIT_CONFIG
    env["PYTHONNOUSERSITE"] = "1"  # no usercustomize.py or .pth from the user site under the redirected HOME
    user_site = _operator_user_site(env.get("PATH"))
    if user_site is not None:
        env["PYTHONPATH"] = user_site
    env.update(_toolchain_homes(os.environ))
    return env


# Under HOME=worktree the toolchain shims above (volta's `node`, rustup's
# `cargo`, ...) would otherwise see an empty root and re-download whole
# toolchains INTO the worktree on every run (minutes per run; SP3 measured a
# 120 s `node` call). Point them back at the operator's real root: keep the
# variable when the operator's shell sets it, else default it to the
# conventional directory when that exists. (_TOOLCHAIN_HOMES itself is
# declared above _RULES so _HOME_KEYED_VARS can be built from it.)


def _toolchain_homes(operator_env) -> dict:
    """The toolchain-root variables to carry into the worker env (see
    _TOOLCHAIN_HOMES). Values are paths, not secrets; they only make already
    installed toolchains resolvable under the redirected HOME."""
    out = {}
    real_home = operator_env.get("HOME")
    for var, default_dir in _TOOLCHAIN_HOMES:
        value = operator_env.get(var)
        if not value and real_home:
            candidate = os.path.join(real_home, default_dir)
            value = candidate if os.path.isdir(candidate) else None
        if value:
            out[var] = value
    return out


_USER_SITE_CACHE: dict = {}


def _operator_user_site(path_env: str | None) -> str | None:
    """The per-user site-packages directory of the WORKER's interpreter — the
    `python3` that `path_env` (the PATH the worker's bash inherits) resolves —
    computed by that interpreter itself under the operator's HOME, so it is
    the directory it will actually import from (dirtywork itself may run
    under a different Python, e.g. pipx's). None when the operator opted out
    (PYTHONNOUSERSITE), python3 is not on PATH, the query fails, or the
    directory does not exist. Cached per interpreter path for the process."""
    if os.environ.get("PYTHONNOUSERSITE"):
        return None
    python3 = shutil.which("python3", path=path_env)
    if python3 is None:
        return None
    if python3 in _USER_SITE_CACHE:
        return _USER_SITE_CACHE[python3]
    try:
        proc = subprocess.run(
            [python3, "-c", "import site; print(site.getusersitepackages())"],
            capture_output=True, text=True, timeout=10, check=False,
        )
        found = proc.stdout.strip() if proc.returncode == 0 else ""
    except (OSError, subprocess.SubprocessError):
        found = ""
    result = found if found and os.path.isdir(found) else None
    _USER_SITE_CACHE[python3] = result
    return result
