"""Every shell rule, in both rule tables, must evaluate in bounded time on
adversarial commands of the maximum length the firewall admits."""
import itertools
import json
import random
import re
import subprocess
import sys
import time

from dirtywork import guardrails
from dirtywork.firewall import shell
from dirtywork.firewall.shell import analyze_command

BUDGET_S = 5.0  # generous: the slowest rule takes about 0.3 s on a 32 KiB input (worst of three runs)

_CHILD = r"""
import json, signal, sys, time
from dirtywork import guardrails
from dirtywork.firewall import bounds, shell

n = bounds.MAX_COMMAND_CHARS
inputs = {
    "c_value": "git " + "-c x " * (n // 5),
    "c_dash_value": "git " + "-c -x " * (n // 6),
    "C_dash_value": "git " + "-C -x " * (n // 6),
    "mixed": "git " + "-c x -C y -z " * (n // 14),
    "long_opts": "git " + "--a " * (n // 5),
    "git_dash": "git -" * (n // 5),
    "git_config": "git config " * (n // 11),
    "git_spaces": "git" + " " * n,
    "config_spaces": "git config" + " " * n,
    "pipe_spaces": "curl |" + " " * n,
    "redirect_spaces": ">" + " " * n,
    "separators": "&|;" * (n // 3),
    "late_flag_c_config": ("git " + "-git -c config " * (n // 15 + 1))[:n - 7] + " --list",
    "late_flag_a_git": ("git " + "--a.git -c config " * (n // 18 + 1))[:n - 7] + " --list",
    "late_flag_global": ("git " + "-git -c config --global --global --global " * (n // 43 + 1))[:n - 7] + " --list",
    "git_c_newlines": "git -c\n" * (n // 7 + 1),
    "dash_git_newlines": "-git\n" * (n // 5 + 1),
    "git_c_spaces": "git -c " * (n // 7 + 1),
    "git_x_65": ("git " + "-x " * 65) * (n // 199 + 1),
    "git_x_repeat": ("git " + "-x ") * (n // 7 + 1),
    "git_cv_push": ("git " + "-c v " * (n // 5))[:n - 5] + " push",
    "git_branch_x": "git branch x " * (n // 13 + 1),
    "git_tag_x": "git tag x " * (n // 9 + 1),
    "git_stash_list": "git stash list " * (n // 15 + 1),
    "git_c_alias": "git -c alias" * (n // 12 + 1),
    "git_branch_dd": "git branch -" + "d" * (n - 14) + "_",
    "git_branch_dd_repeat": "git branch -dd_ " * (n // 15 + 1),
    "git_tag_ff_repeat": "git tag -ff_ " * (n // 12 + 1),
    "git_long_word": "git " + "x" * (n - 4),
    "git_branch_format": "git branch " + "--format=x " * (n // 10 + 1),
    "git_tag_dash": "git tag - " * (n // 9 + 1),
    "dash_git_tag": "-git tag " * (n // 9 + 1),
    "git_tag_tab_dash": "git tag\t- " * (n // 9 + 1),
    "tag_git_c_tag": "tag git -c tag " * (n // 14 + 1),
    "git_c_git_tag": "git -c git tag " * (n // 14 + 1),
    "ref_under_words": ("git tag " + "w " * 60 + "; ") * (n // 130 + 1),
    "ref_under_nested": ("git tag " * 32 + "; ") * (n // 258 + 1),
    "ref_under_c": ("git " + "-c tag " * 21 + "; ") * (n // 152 + 1),
    "ref_under_redirect": ("git branch " + ">&2 " * 62 + "\n") * (n // 260 + 1),
}
for word in ("rm", "mv", "curl", "cd", "sudo"):
    inputs["rep_" + word] = (word + " ") * (n // (len(word) + 1))
inputs["rm_options"] = "rm " + "-f " * (n // 3)
patterns = [("guardrails", i, p) for i, (_, _, p) in enumerate(guardrails._COMPILED)]
patterns += [("shell", r.index, p) for r, p in zip(shell.SHELL_RULES, shell._COMPILED)]

def _stop(signum, frame):
    raise TimeoutError

if hasattr(signal, "SIGALRM"):
    signal.signal(signal.SIGALRM, _stop)
    alarm = lambda seconds: signal.setitimer(signal.ITIMER_REAL, seconds)
else:  # Windows: only the timeout of the whole run stops a rule that never ends
    alarm = lambda seconds: None
worst = []
for table, index, pattern in patterns:
    for name, text in inputs.items():
        text = text[:n]
        start = time.perf_counter()
        alarm(10)
        try:
            pattern.search(text)
            took = time.perf_counter() - start
        except TimeoutError:
            took = 10.0
        alarm(0)
        worst.append((took, table, index, name))
        if took > 5:
            break
    else:
        continue
    break
worst.sort(reverse=True)
print(json.dumps(worst[:5]))
"""


def test_every_rule_is_fast_on_adversarial_maximum_length_commands():
    try:
        done = subprocess.run([sys.executable, "-c", _CHILD], capture_output=True,
                              text=True, timeout=600)
    except subprocess.TimeoutExpired:
        raise AssertionError("a shell rule did not finish on an adversarial command")
    assert done.returncode == 0, done.stderr
    took, table, index, name = json.loads(done.stdout)[0]
    assert took < BUDGET_S, f"{table} rule {index} took {took:.1f}s on {name}"


def _denied(command):
    return analyze_command(command, mode="docker", worktree_roots=()) is not None


def test_many_git_options_still_reach_the_subcommand():
    assert _denied("git " + "-c x " * 40 + "push")
    assert _denied("git " + "-c -x " * 40 + "push")
    assert _denied("git -C a -c b --no-pager -p push origin")


def test_a_word_that_may_be_a_value_or_the_subcommand_is_denied():
    # The word after -c / -C is that option's value, unless an earlier option
    # took the -c itself as ITS value: then the word is the subcommand. A text
    # rule cannot tell the two apart, so it denies both readings.
    assert _denied("git -c push origin")
    assert _denied("git -C push origin")
    assert _denied("git --namespace -c push origin")
    assert _denied("git -c user.name=a\\ -c push")


# The option prefix as it was before it was made fast (it took exponential time).
_ORIGINAL_GIT_OPTS = r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*"
_WORDS = ("-c", "-C", "--x", "--", "-x", "-", "-1", "x", "push", "config",
          "a\\", "--list", "-cx", "push.default=1", "tag", "-d")
_TAILS = (r"push\b",
          r"(?:config\b(?![^;|&]*\s(?:--get\S*|--list|-l)\b)|tag\s+(-d\b|--delete\b))")


def test_the_fast_option_prefix_denies_exactly_what_the_original_did():
    # Every command of up to three words from _WORDS, with one or two spaces
    # between the words, with and without a trailing space.
    assert guardrails._GIT_OPTS == shell._GIT_OPTS
    for tail in _TAILS:
        old = re.compile(_ORIGINAL_GIT_OPTS + tail)
        new = re.compile(shell._GIT_OPTS + tail)
        for count in range(4):
            for words in itertools.product(_WORDS, repeat=count):
                for sep in (" ", "  "):
                    for end in ("", " "):
                        command = "git" + "".join(sep + word for word in words) + end
                        assert bool(new.search(command)) == bool(old.search(command)), command


# The push rule and the host git rule as they were at 60289a8, printed from that
# commit's guardrails._RULES (both are compiled with IGNORECASE).
_ORIGINAL_PUSH = r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*push\b"
_ORIGINAL_HOST = (
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*config\b(?![^;|&]*\s(?:--get\S*|--list|-l)\b)|"
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*remote\s+(add|set-url|remove|rm|rename)\b|"
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*(update-ref|gc|filter-branch)\b|"
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*reflog\s+(expire|delete)\b|"
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*worktree\s+(add|remove|prune|move)\b|"
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*branch\s+(-[dDmM]\b|--(delete|move)\b)|"
    r"\bgit\s+(?:(?:-C\s+\S+|-c\s+\S+|--\S+|-[A-Za-z]\S*)\s+)*tag\s+(-d\b|--delete\b)"
)
_ORIGINAL_WORDS = ("-c", "-C", "--x", "--", "-x", "x", "push", "config", "--list",
                   "--get", "-l", "--global", "--file", "f", "remote", "add",
                   "reflog", "expire", "worktree", "branch", "-D", "tag", "-d",
                   "update-ref", ";", "#", "--add", "--unset", "--replace-all", "--del",
                   "--forc", "stash", "alias.x=y", "--git-dir",
                   "2>&1", ">&2", "&>/dev/null", ">|f", "0<&3", "-fm1", "-uup2",
                   "GIT_CONFIG_COUNT+=1", ">", "2>", "&>", ">x", ">&|f", "<<<", "\\\n",
                   ">|", ">&", "../x", "/bin/sh", "|&", "#", "\\\\\n")


def test_rules_only_deny_more_than_the_originals():
    # Nothing the original rules denied may be allowed by the compiled rules of
    # either table (denying more is fine). Every command of up to three words,
    # separated by one space, two spaces, a line break between spaces, or a tab.
    originals = {1: re.compile(_ORIGINAL_PUSH, re.IGNORECASE),
                 2: re.compile(_ORIGINAL_HOST, re.IGNORECASE)}
    tables = {"guardrails": {i: guardrails._COMPILED[i][2] for i in originals},
              "shell": {i: shell._COMPILED[i] for i in originals}}
    for count in range(4):
        for words in itertools.product(_ORIGINAL_WORDS, repeat=count):
            for sep in (" ", "  ", " \n ", "\t"):
                command = "git" + "".join(sep + word for word in words)
                for index, old in originals.items():
                    if old.search(command):
                        for table, rules in tables.items():
                            assert rules[index].search(command), (table, index, command)
                        # The evaluators run the rules on every reading.
                        assert guardrails.check_bash_command(command) is not None, command
                        assert analyze_command(command, mode="host", worktree_roots=()) is not None, command


# The push rule and the host git rule as they were at 75b6be3 (the uncapped
# option loop), printed from that commit's guardrails._RULES[1] and [2].
_UNCAPPED_PUSH = (
    '\\bgit\\s+(?:(?>-[Cc]\\s+)(?>(?!--\\S|-[A-Za-z])\\S+\\s+)|(?>(?:--\\S+|-[A-Za-z]\\S*)\\s+))*push\\'
    'b'
)
_UNCAPPED_HOST = (
    '\\bgit\\s+(?:(?>-[Cc]\\s+)(?>(?!--\\S|-[A-Za-z])\\S+\\s+)|(?>(?:--\\S+|-[A-Za-z]\\S*)\\s+))*(?:co'
    'nfig\\b(?![ \\t]+(?:(?:--(?:global|local|system|worktree|show-origin|show-scope|name-only|'
    'null|includes|no-includes|bool|int|bool-or-int|path|expiry-date|no-type|type=[\\w-]+)|-z|'
    '--file=[^\\s;|&\'\\"$`()\\\\]+|(?:--file|-f)[ \\t]+[^\\s;|&\'\\"$`()\\\\]+)[ \\t]+)*(?:--get[\\w-]*|-'
    '-list|-l)(?![^\\s;|&)`]))|remote\\s+(add|set-url|remove|rm|rename)\\b|(update-ref|gc|filter'
    '-branch)\\b|reflog\\s+(expire|delete)\\b|worktree\\s+(add|remove|prune|move)\\b|branch\\s+(-[d'
    'DmM]\\b|--(delete|move)\\b)|tag\\s+(-d\\b|--delete\\b))'
)
_OPTION_WORDS = ("-c", "-C", "-x", "--x", "-c v", "-C d", "--git-dir", "-cx", "--a=b",
                 "-c -x", "-C --y")
_SEPARATORS = (" ", "  ", "\t", "\n")
_SUBCOMMAND_TAILS = ("push", "config a.b c", "config --list", "status", "tag -d v",
                     "branch -D x", "remote add o u", "update-ref x y", "x", "-", "--", "-1")


def test_the_option_cap_only_denies_more_than_the_uncapped_rules():
    # Nothing the uncapped rules (75b6be3) deny may be allowed by the real
    # compiled rules of either table, in the same mode (denying more is fine).
    uncapped = {"docker": [re.compile(_UNCAPPED_PUSH, re.IGNORECASE)],
                "host": [re.compile(_UNCAPPED_PUSH, re.IGNORECASE),
                         re.compile(_UNCAPPED_HOST, re.IGNORECASE)]}
    real = {"guardrails": [(scope, rx) for scope, _, rx in guardrails._COMPILED],
            "shell": [(rule.scope, rx) for rule, rx in zip(shell.SHELL_RULES, shell._COMPILED)]}
    rng = random.Random(20260101)
    for _ in range(1500):
        count = rng.choice((0, 1, 5, 62, 63, 64, 65, 66, 100, 139, rng.randrange(140)))
        command = "git"
        for _ in range(count):
            command += rng.choice(_SEPARATORS) + rng.choice(_OPTION_WORDS)
        command += rng.choice(_SEPARATORS) + rng.choice(_SUBCOMMAND_TAILS)
        for mode, old_rules in uncapped.items():
            if any(old.search(command) for old in old_rules):
                for table, rules in real.items():
                    assert any(rx.search(command) for scope, rx in rules
                               if mode == "host" or scope == "always"), (table, mode, command)


# --- the download-into-an-interpreter rule (rule 4)
# The rule as it was before the stretch before the pipe stopped at the next
# curl/wget word and the interpreter could carry a path (compiled with IGNORECASE).
_ORIGINAL_PIPE = (r"\b(curl|wget)\b[^|;&]*\|\s*+['\"]?\w*\s*"
                  r"((ba|z|da)?sh|python[0-9.]*|node|ruby|perl)\b")
_PIPE_WORDS = ("curl", "wget", "CURL", "xcurl", "curlx", "curl-wget", "-s", "http://x", "|", "||",
               ";", "&", "&&", "sh", "bash", "zsh", "python3", "node", "grep", "sudo", "'sh'",
               '"bash"', "env", "x", "\n", "\t", "sh/x", "a/sh", "/bin/sh", "tee")
_PIPE_JOINERS = (" ", "", "  ", "\t", "\n")


def test_the_new_download_rule_without_its_path_part_says_what_the_original_said():
    original = re.compile(_ORIGINAL_PIPE, re.IGNORECASE)
    no_path = re.compile(guardrails._RULES[4][2].replace(r"\S{1025}|(?:\S{0,1024}/)?", ""), re.IGNORECASE)
    assert no_path.pattern != guardrails._RULES[4][2]
    full = {"guardrails": guardrails._COMPILED[4][2], "shell": shell._COMPILED[4]}
    rng = random.Random(20260112)
    denied = 0
    for _ in range(200_000):
        joiner = rng.choice(_PIPE_JOINERS)
        command = joiner.join(rng.choice(_PIPE_WORDS) for _ in range(rng.randint(1, 12)))
        old = bool(original.search(command))
        denied += old
        assert bool(no_path.search(command)) == old, repr(command)
        if old:
            for table, rx in full.items():
                assert rx.search(command), (table, repr(command))
    assert denied > 1000, denied


_PIPE_SHAPES = {
    "curl_repeat": "curl " * 8192,
    "curl_then_path": ("curl " * 3000 + "|" + "a/" * 20000),
    "curl_pipe_path": "curl |" + "/a" * 20000,
    "curl_pipe_slash": "curl|/" * 6000,
    "curl_pipe_word_slash": "curl|x/" * 5000,
    "wget_pipe_slash": "wget|/" * 6000,
    "curl_pipe_backslash_w_slash": "curl|\\w/" * 4500,
}


def test_the_download_rule_is_fast_on_long_inputs():
    for name, text in _PIPE_SHAPES.items():
        text = text[:32768]
        assert len(text) == 32768, name
        for table, rx in (("guardrails", guardrails._COMPILED[4][2]), ("shell", shell._COMPILED[4])):
            start = time.perf_counter()
            rx.search(text)
            assert time.perf_counter() - start < BUDGET_S, (table, name)
        start = time.perf_counter()
        guardrails.check_bash_command(text)
        analyze_command(text, mode="host", worktree_roots=())
        assert time.perf_counter() - start < BUDGET_S, name


def test_the_download_rule_bounds_its_path_part():
    for table, check in (("guardrails", lambda c: guardrails.check_bash_command(c, sandboxed=True)),
                         ("shell", lambda c: analyze_command(c, mode="docker", worktree_roots=()))):
        assert check("curl x | " + "a" * 1024) is None, table
        assert check("curl x | " + "a" * 1025) is not None, table
        assert check("curl x | /" + "a" * 1023 + "/sh") is not None, table
    for command in ("curl x | " + "a" * 1024, "curl x | " + "a" * 1025, "curl x | /" + "a" * 1023 + "/sh"):
        assert (guardrails.check_bash_command(command) is None) == (analyze_command(
            command, mode="host", worktree_roots=()) is None), command
