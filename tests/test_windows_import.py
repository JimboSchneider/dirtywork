"""Directly on Windows the refusal (test_windows_refused.py) is only reached when the package can be
imported there (issue #96)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from .test_windows_refused import REFUSAL

# The standard library needs some of the names itself while it is imported, so what dirtywork imports
# from it comes first, and only then is Windows imitated.
PROBE = """
import sys
import argparse, contextlib, dataclasses, datetime, difflib, http.server, json, pathlib, secrets
import shutil, subprocess, tarfile, tempfile, threading, urllib.request, webbrowser
import os, select, signal
from types import SimpleNamespace

for name in ("fcntl", "grp", "posix", "pty", "pwd", "readline", "resource", "syslog", "termios", "tty"):
    sys.modules[name] = None
for module, names in ((os, ("getuid", "geteuid", "getgid", "getegid", "fork", "setsid", "getpgid", "killpg",
                            "mkfifo", "fwalk", "WNOHANG", "O_NOFOLLOW", "O_CLOEXEC", "O_NONBLOCK",
                            "O_DIRECTORY", "O_NOCTTY")),
                      (select, ("poll",)),
                      (signal, ("SIGHUP", "SIGKILL", "SIGALRM", "SIGCHLD", "SIGPIPE", "SIGQUIT", "SIGUSR1",
                                "SIGUSR2", "alarm", "pthread_sigmask", "setitimer"))):
    for name in names:
        if hasattr(module, name):
            delattr(module, name)

import dirtywork.__main__ as m

m.os = SimpleNamespace(name="nt")
sys.exit(m.main(["runs", "list"]))
"""


def test_the_refusal_reaches_a_system_without_what_windows_lacks():
    root = Path(__file__).resolve().parent.parent
    result = subprocess.run([sys.executable, "-c", PROBE], cwd=str(root), capture_output=True,
                            text=True, timeout=60)
    assert (result.returncode, result.stdout, result.stderr) == (2, "", REFUSAL)
