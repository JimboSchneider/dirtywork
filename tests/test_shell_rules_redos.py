"""Every shell rule, in both rule tables, must evaluate in bounded time on
adversarial commands of the maximum length the firewall admits."""
import json
import subprocess
import sys

from dirtywork.firewall.shell import analyze_command

BUDGET_S = 5.0  # generous: the slowest fixed rule is ~1 s on a 32 KiB input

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
}
for word in ("rm", "mv", "curl", "cd", "sudo"):
    inputs["rep_" + word] = (word + " ") * (n // (len(word) + 1))
inputs["rm_options"] = "rm " + "-f " * (n // 3)
patterns = [("guardrails", i, p) for i, (_, _, p) in enumerate(guardrails._COMPILED)]
patterns += [("shell", r.index, p) for r, p in zip(shell.SHELL_RULES, shell._COMPILED)]

def _stop(signum, frame):
    raise TimeoutError

signal.signal(signal.SIGALRM, _stop)
worst = []
for table, index, pattern in patterns:
    for name, text in inputs.items():
        text = text[:n]
        start = time.perf_counter()
        signal.setitimer(signal.ITIMER_REAL, 10)
        try:
            pattern.search(text)
            took = time.perf_counter() - start
        except TimeoutError:
            took = 10.0
        signal.setitimer(signal.ITIMER_REAL, 0)
        worst.append((took, table, index, name))
        if took > 5:
            break
    else:
        continue
    break
worst.sort(reverse=True)
print(json.dumps(worst[:3]))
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


def test_value_of_dash_c_is_not_a_subcommand():
    # git takes the argument after -c / -C as that option's value, so the
    # subcommand here is `origin`, not `push`.
    assert not _denied("git -c push origin")
    assert not _denied("git -C push origin")
