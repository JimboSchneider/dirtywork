# Security Policy

## Reporting a vulnerability

Please report vulnerabilities privately via
[GitHub security advisories](https://github.com/JimboSchneider/dirtywork/security/advisories/new)
rather than public issues. You should receive a response within a week.

## Scope worth knowing

As of 0.4, **Docker mode is the default** and is a real containment
boundary — see the [Security & trust](docs/security.md#security--trust)
section for the full containment description (network, filesystem,
capabilities, resource limits, the object-store mount, the validated
export). Escapes from docker mode — a container breakout, a way to write
outside the run's worktree or `~/.dirtywork/runs/<slug>/`, a way to reach
the network, a way for the export validator to write through a symlink or
a `.git`-named path — are in scope and taken seriously. Inside the
container, `bash` enforces only the mode-independent policy rules (no
`git push`/`sudo`/pipe-to-shell/system-control commands); the
host-filesystem and shared-repo rules from `--sandbox none` below are not
applied there, since the container is the boundary for everything else.

**Known, accepted exposures in docker mode** (see
[Security & trust](docs/security.md#security--trust) for the full list):
the worker can read the *entire* parent git object store (all branches, unreachable objects — not a
confidentiality boundary); total disk is a best-effort sampled bound, not
a kernel quota; escaping symlinks are created (not followed) inside the
worktree and reported; host git commands the *operator* runs afterward on
the exported tree use the operator's own config and can trigger a
worker-authored `.gitattributes`' configured filter.

**`--sandbox none`** keeps 0.2's guardrail-only behavior and its caveats —
see the [Safety model](docs/security.md#safety-model) section for the full
description. It is not a sandbox; it exists for operators who cannot or do
not want to run Docker.

In host mode, `bash` also runs with `HOME` redirected into the worktree;
as of 0.15 it also sets `GIT_CONFIG_GLOBAL=/dev/null`,
`GIT_CONFIG_NOSYSTEM=1` and `PYTHONNOUSERSITE=1`, so a `.gitconfig`
committed to the repo is not applied as git's global config and the Python
user site under the redirected `HOME` is not loaded. The worker's own
Python user-site packages are put on `PYTHONPATH`, and the
roots of HOME-keyed toolchain managers (`VOLTA_HOME`, `RUSTUP_HOME`,
`CARGO_HOME`, `NVM_DIR`, `PYENV_ROOT` — kept from your shell, or defaulted
to the conventional `~/.x` directory when it exists) are carried into the
worker's environment so shims don't re-download whole toolchains into the
worktree. Those roots point at the operator's *real* home even though
`HOME` itself does not, so the accident-grade denylist also matches
`$VAR`/`${VAR}` forms of exactly those five names in the
`rm`/`mv`/`chmod`/`chown`, redirect, and `cd` rules (`$HOME` itself is
deliberately not matched — it resolves inside the worktree). The shell
rules read a command the way bash splits it into words; they read nothing
that bash expands or that another program runs, and they are not a
complete list of what git can write. See
[How a command is read](docs/security.md#how-a-command-is-read) and
[What the rules do not read](docs/security.md#what-the-rules-do-not-read).
`--allow-commit` is host-mode only (it swaps the prompt's "leave changes
uncommitted" rule for one that lets the worker commit its own work; docker
export carries files, not commits) and does not change any guardrail — no
rule blocks `git commit`.

Reports that DO qualify: any docker-mode escape as described above,
guardrail bypasses reachable by a *well-intentioned* model in
`--sandbox none` mode (accident-grade escapes), anything that lets a run
touch the parent checkout's git state beyond dirtywork's own bookkeeping,
anything that lets a run reach the network in the default (`--network
none`) configuration, and violations of the documented machine contract
that could mislead an orchestrating agent.

## Supported versions

Only the latest release is supported.
