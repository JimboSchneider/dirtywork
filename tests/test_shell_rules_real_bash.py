"""Real-shell check of the shell rules.

Seeded commands made only of what the rules read are run under real bash:
plain, single-quoted, double-quoted, $"..."-quoted, empty-quoted and
backslash-escaped words (also in the name of the program and of an
interpreter), git options, redirections in bash's spellings with a plain word
or a $(...) substitution as the target, pipes, comments (also with an
apostrophe), continuation lines and here-documents (quoted and unquoted
delimiters, bodies with apostrophes, a pipe at the end of the operator line
with the next command after the body, a commit message written as
"$(cat <<'EOF' ... EOF)"), and a backslash as the very last character of a
command (bash 3.2 drops it, later versions keep it). Expansions are left out on purpose: the
rules do not read them (variables, command and process substitution,
arithmetic, braces, globs, tilde) except as the target of a redirection, nor
indirect execution or zsh-only spellings (the here-document bodies are left
out of two of the word readings and read by the other readings). Process
substitutions are not used: bash does not wait for them, which would make the
result depend on timing. Stand-in programs are first on PATH: a `git`
that records its arguments, interpreters (`sh`, `bash`, `python3`) that record
whether standard input was a pipe, `mktemp` that prints f, and `curl`, `wget`,
`grep`, `tee`, `cat` that do nothing.

The check goes one way. When bash really started `git ... push`, or really
started an interpreter with a pipe on its standard input, the rules must have
denied the command in docker mode, in both evaluators. A command the rules deny
but bash does not run that way is not a failure (denying more is allowed).

`|&` exists only in bash 4 and newer, so those forms are exercised only there.

The test reads no network. It writes only under pytest's tmp_path.
"""
import random
import shutil
import subprocess
import sys

import pytest

from dirtywork.firewall.shell import analyze_command
from dirtywork.guardrails import check_bash_command

pytestmark = pytest.mark.skipif(
    sys.platform == "win32" or shutil.which("bash") is None,
    reason="needs bash",
)

BASH = shutil.which("bash")
rnd = random.Random()

# git's own grammar for the words before the subcommand (git.c handle_options, git 2.48)
VALUE = {"-c", "-C", "--git-dir", "--work-tree", "--namespace", "--config-env", "--attr-source", "--super-prefix", "--exec-path"}
FLAG = {"-p", "--paginate", "-P", "--no-pager", "--no-replace-objects", "--no-lazy-fetch", "--no-optional-locks", "--no-advice", "--bare",
        "--literal-pathspecs", "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs"}
def subcommand(argv):
    i = 0
    while i < len(argv):
        a = argv[i]
        if not a.startswith("-"): return a
        if a in VALUE - {"--exec-path"}: i += 2
        elif a in FLAG or a.split("=", 1)[0] in VALUE: i += 1
        else: return None      # git stops: unknown option, or --help/--version
    return None
OPS = [">", ">>", "2>", "&>", "&>>", ">&", "<", "<<<", ">|", "2>&1", ">&2", "<&3", ">&-", "<&-", "2>|", "<>", "1>", "10>", "{fd}>", "{a[0]}>", "<<-", "<<", "2>&", "<&", "3<&", "<<-", "<<", "<&-<<-", "<<<"]
TARGETS = ["f", "x", "-", "--", "-x", "!", "1", "push", "-push", "f>", "EOF", "-C", "- push", "-\tpush", "", "1-", "2-", "1- push", "#x", "f\xa0g", "f\rg", "f\x0cg", "f\x0bg", "f\u2003g", "f\x85g", "2-3", '"a b"', "'a b'", '"f"', "a\\ b", '"a>b"', "'#x'", "$'a b'", '"a;b"', "'a|b'", '"a\\"b"', "a\\'b", '""', "''", '$"f"', '$""', '"" x', "'' push", '$"a b"']
# a substitution is read only where it is the target of a redirection (anywhere else it is a documented limit)
SUBST = [">$(git 2>&1 push)", "<<<$(git 2>&1 push)", '>"$(echo f)"', '> "$(echo a b)/x"', ">$(echo f)", "2> $(echo f)", ">x$(echo y)z", "&>$(echo f)", ">>$(echo a b)", "2>|$(echo f)", ">\\\n$(echo f)"]
WORDS = ["push", "push", '""', "''", '$"push"', 'pu$"sh"', '$"my dir"', "$$", "$$'x y'", '""""', 'p""ush', "''push", "$\\\n'push'", "$$\"x\"", '"push"', "'push'", 'pu"sh"', "p\\ush", '"my dir"', "'a b'", "my\\ dir", '"-C"', '"#c"', '"pu""sh"', "'x y'", '"a # b"', "it\\'s", "x\xa0y", "a\x0bb=c", "x\u3000y", "d\rx", "pu\\\nsh", "#c", "d\\\n#x", "d\\\n#x push", "a\\\\\\\n#b", "status", "log", "origin", "main", "-c", "a.b=c", "-C", ".", "--no-pager", "-p", "--git-dir", ".git", "--git-dir=.git", "-P", "x", "!", "-", "--bare"]
SEPS = [" ", " ", " ", "", "\t", " \\\n", "\\\n", " \\\n  "]
HEADS = [": $((1 << 4))\necho \"a\nb\" && ", "x=$((1<<2)); echo 'a\nb' | cat; ",
         "git commit -m \"$(cat <<'EOF'\nFix the parser\n\nIt didn't handle quotes.\nEOF\n)\" && ", "cat <<EOF &&\nit's\nEOF\n", "cat <<EOF |\nit's \"x\nEOF\ncat; ", "echo \"it's\n\"; ", "cat <<E\\\nOF\nit's\nEOF\n", "cat <<EOF\\\n\nit's\nEOF\n", "cat <<E\\\\\nit's\nE\\\n", "cat <<EOF\nit's\nEOF\n", "cat <<'EOF'\nit's \\\nEOF\n", "cat <<-EOF\n\tdon't\n\tEOF\n", "cat <<EOF; echo \"a\nb\"\nit's\nEOF\n",
         "cat <<A <<B\nit's\nA\n\"x\nB\n", "cat <<EOF\nx \\\nEOF\nit's\nEOF\n", "cat <<\"E F\"\nit's\nE F\n", "cat <<\\EOF\ndon't\nEOF\n", "cat << EOF\nit's\nEOF\n",
         "cat <\\\n<EOF\nit's\nEOF\n", ": $((1 << 4))\n", "echo \"a\nb\"; ", "echo 'x\ny' && ", "cat <<$'EOF'\nit's\nEOF\n", "cat <<E\"O\"F\nit's\nEOF\n", "cat <<-'EOF'\n\tit's \\\n\t\tEOF\n",
         "cat <<EOF\nit's \\\\\nEOF\n", "cat <<EOF #c\nit's\nEOF\n", "cat <<EOF && echo ok\nit's\nEOF\n", "cat <<''\nit's\n\n", "cat <<EOF\nit's\nEOF\necho \"a\nb\"; "]
def gen_git():
    parts = [rnd.choice(["git", "git", "git", "gi\\\nt", '"git"', "'git'", 'g"i"t', "\\git"])]
    for _ in range(rnd.randint(1, 6)):
        if rnd.random() < 0.45:
            roll = rnd.random()
            if roll < 0.12:
                parts.append(rnd.choice(SEPS) + rnd.choice(SUBST))
            elif roll < 0.30:
                # a second redirection glued right after a dash close, or after another redirection
                parts.append(rnd.choice(SEPS) + rnd.choice([">&-", "<&-", "2>&-", ">& -", "<&\t-", ">&2", "2>&1", ">f", "&&>f", ">&2-"])
                             + rnd.choice(OPS) + rnd.choice(["", " ", ""]) + rnd.choice(TARGETS))
            else:
                parts.append(rnd.choice(SEPS) + rnd.choice(OPS) + rnd.choice(["", " ", "", "\t", "\\\n"]) + rnd.choice(TARGETS))
        else:
            parts.append(rnd.choice(SEPS[:3] + [" \\\n"]) + rnd.choice(WORDS))
    head = rnd.choice(HEADS + ["# don't\n", "echo \"it's\" # can't\n", "echo it\\'s; ", "echo 'a # b' ; ", "", "", "", "# c\\\n", "x=1 ", "(", "echo a\\\\\\\n", "# c \\\n", "echo a # c\\\n", "echo a\\\\\\\\\\\n; ", "echo a#b \\\n; "])
    tail = rnd.choice(["", "", " ; git status", " && git log", " | git status", "\n# c\\\ngit push", ")", "\\", "\\"])
    return head + "".join(parts) + tail
PIPES = [" |&>&2 ", "|&>&- ", " |&>|f ", "|&>&2- ", " |&>& - ", " |& >&2 ", "|&>f ", " |&2>&1 ", " &>f | ", " |&>&-2>f ", " | ", "|", " |& ", "|&", " 2>&1 | ", " 2>/dev/null | ", " >| ", " 2>&1 |& ", " >&2 | ", " &> f | ", " | \\\n", " |\\\n", " 2>&- | ", " >&- | ", " <&- | ", " >& - | "]
INTERP = ['$"sh"', '""sh', "s''h", '"sh"', "b\\ash", 's"h"', '"BIN/sh"', "sh", "bash", "python3", "BIN/sh", "./sh", "'sh'", '"bash"', "BIN/bash", "sh -s", "bash -", "env sh", "grep ok", "tee out", "cat"]
def gen_pipe():
    c = rnd.choice(["curl", "wget", "curl -s", "wget -qO-"]) + " " + rnd.choice(["http://x", "x", "-o f x"])
    for _ in range(rnd.randint(0, 2)):
        c += rnd.choice([" ", " \\\n"]) + rnd.choice(OPS) + rnd.choice(["", " "]) + rnd.choice(["f", "-", "1", "-x", ""])
    if rnd.random() < 0.15:
        c += rnd.choice([" <<EOF |\nsome text\nEOF\n", " <<'E' |&\nit's \"y\nE\n", " <<-EOF |\n\tbody\n\tEOF\n", " <<EOF 2>&1 |\nx \\\nEOF\ny\nEOF\n", " <<A <<B |\na's\nA\nb\nB\n"]) + rnd.choice(INTERP)
        return rnd.choice(HEADS + ["", "", "# c\\\n", "x=1 "] * 5) + c + rnd.choice(["", "", " 2>&1", " >out", "\\"])
    c += rnd.choice(PIPES) + rnd.choice(["", "", "2>&1 ", ">f ", "<&- "]) + rnd.choice(INTERP)
    return rnd.choice(HEADS + ["", "", "# c\\\n", "x=1 "] * 5) + c + rnd.choice(["", "", " 2>&1", " >out", "\\", "\\"])


def _run(kind, seed, count, tmp_path):
    rnd.seed(seed)
    bindir = tmp_path / "bin"
    bindir.mkdir()
    (bindir / "git").write_text("#!/bin/sh\nIFS=$(printf '\\037')\nprintf 'git\\037%s\\n' \"$*\" >> \"$ORACLE_LOG\"\n")
    for name in ("sh", "bash", "python3"):
        (bindir / name).write_text("#!/bin/sh\nif [ -p /dev/stdin ]; then printf 'interp\\n' >> \"$ORACLE_LOG\"; fi\n")
    for name in ("curl", "wget", "grep", "tee", "cat"):
        (bindir / name).write_text("#!/bin/sh\nexit 0\n")
    (bindir / "mktemp").write_text("#!/bin/sh\necho f\n")
    (bindir / "env").write_text("#!/bin/sh\nexec \"$@\"\n")
    for f in bindir.iterdir():
        f.chmod(0o755)
    hits = 0
    for n in range(count):
        cmd = (gen_git() if kind == "git" else gen_pipe()).replace("BIN", str(bindir))
        cwd = tmp_path / ("w%d" % (n % 40))
        cwd.mkdir(exist_ok=True)
        if kind == "pipe" and not (cwd / "sh").exists():
            shutil.copy(bindir / "sh", cwd / "sh")
        log = tmp_path / ("log%d" % n)
        log.write_text("")
        try:
            subprocess.run([BASH, "-c", cmd], cwd=cwd, env={"PATH": str(bindir), "ORACLE_LOG": str(log)},
                           stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
        except subprocess.TimeoutExpired:
            continue
        lines = [line for line in log.read_text().split("\n") if line]
        if kind == "git":
            bad = [line for line in lines if line.startswith("git\037") and subcommand(line.split("\037")[1:]) == "push"]
        else:
            bad = [line for line in lines if line == "interp"]
        if bad:
            hits += 1
            ran = bad[0].split("\037")[1:]
            assert check_bash_command(cmd, sandboxed=True) is not None, (repr(cmd), "bash ran", ran)
            assert analyze_command(cmd, mode="docker", worktree_roots=()) is not None, (repr(cmd), "bash ran", ran)
    return hits


def test_a_git_push_that_bash_really_runs_is_denied(tmp_path):
    hits = _run("git", 20260101, 300, tmp_path)
    assert hits >= 40, hits


def test_a_download_piped_into_an_interpreter_that_bash_really_runs_is_denied(tmp_path):
    hits = _run("pipe", 20260102, 400, tmp_path)
    assert hits >= 40, hits
