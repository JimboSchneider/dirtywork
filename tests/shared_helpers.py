"""Small helpers that several test files need (no test_ prefix: imported, never collected)."""
from __future__ import annotations

import subprocess


def git(repo, *args) -> str:
    """What `git` says in `repo`; it fails loudly."""
    return subprocess.run(["git", "-C", str(repo), "-c", "user.email=t@t", "-c", "user.name=t",
                           *args], capture_output=True, text=True, check=True).stdout.strip()
