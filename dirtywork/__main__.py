# dirtywork/__main__.py
from __future__ import annotations

import argparse
import contextlib
import io
import json
import math
import os
import re
import shlex
import sys

if __name__ == "__main__":
    # `python -m dirtywork` executes this file as the module named "__main__";
    # `dirtywork.__main__` is NOT registered, so a later `import dirtywork.__main__`
    # (bench.run_once, lazily) would execute the file a SECOND time as another
    # module object. Alias the running module under its package name so that
    # import returns this one. The console-script entry point imports
    # dirtywork.__main__ normally and never hits this branch.
    sys.modules.setdefault("dirtywork.__main__", sys.modules[__name__])
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from . import __version__
from . import cancel
from .budget import DEFAULT_MAX_WORKTREE_FILES, DEFAULT_MAX_WORKTREE_MB
from .contract import AGENTS
from .firewall_gate import policy_context_for
from .llm import LLMError
from .providers import DEFAULT_BASE_URLS, PROVIDER_NAMES, get_provider
from .review import final_status
from .termtext import safe_line, safe_text, tell
from .rundir import (BATCH_NAME_RULE, RUNS_DIR, RunDirError, create_run_dir, ensure_runs_dir,
                     recorded_batch, run_dir_for, valid_batch_name, write_json_atomic,
                     write_run_json, update_run_json)
from .runner import (
    CHARS_PER_TOKEN,
    DEFAULT_MAX_TOKENS,
    DEFAULT_STALL_TURNS,
    DEFAULT_STUCK_REPEATS,
    DEFAULT_VERIFY_ROUNDS,
    DEFAULT_VERIFY_TIMEOUT,
    Runner,
    resolve_context_window,
)
from .sandbox import SandboxError, docker_args, docker_cli
from .sandbox.docker import DockerSandbox
from .sandbox.docker_args import DEFAULT_IMAGE, DockerConfig
from .sandbox.docker_cli import DockerError, docker_version, resolve_image, validate_objects_dir
from .sandbox.host import HostSandbox
from .builtin_tools import default_registry
from .transcript import Transcript
from .resume import (ResumeError, build_resume_task, check_resumable, load_prior_run,
                     preflight_run_worktree, render_transcript_tail, resolve_run_dir)
from .textfile import MAX_TEXT_CHARS, check_text_length, read_task_file, read_text_file
from .workspace import (
    WorkspaceError,
    commit_exists,
    create_worktree,
    ensure_worktrees_excluded,
    host_worktree_dirty,
    load_repo_context,
    make_slug,
    preflight_repo,
    remove_worktree,
    snapshot_worktree,
    worktree_base_commit,
)

DEFAULT_MODEL = "qwen/qwen3-coder-next"
DOCKER_WORKDIR = "/work"
USE_WSL2 = "Use dirtywork inside WSL2."
# Spec §2.1: a brief past this fraction of the window earns one stderr line.
# 20% is where SP3's 1,084-line brief started thrashing the prompt cache on a
# 65k window: every turn re-sent a task that large, the per-turn trim
# invalidated the cache, and two runs died `context_exhausted`.
TASK_WARN_FRACTION = 0.20


def build_system_prompt(display_root, repo_context: str | None, *, allow_commit: bool = False) -> str:
    """`display_root` is what the model is told its files live at: the host
    worktree path in host mode, or the fixed in-container mount point
    (DOCKER_WORKDIR) in docker mode -- the model never sees a host path it
    cannot `cd` to (docker.py's `_rel()` rejects absolute paths outside the
    container's own tree).

    `allow_commit` (host mode only, enforced in `_resolve_allow_commit`) swaps
    the leave-it-uncommitted rule for a commit-as-you-go rule. Nothing else
    changes: no guardrail ever blocked `git commit`, and `git push` stays
    blocked by the denylist in both modes."""
    if allow_commit:
        commit_rule = ("- Commit your work in small conventional commits as you go (git add + git commit); "
                       "stay on the current branch -- do not create branches and never run git push.")
    else:
        commit_rule = "- Do not run git commit or git branch commands; leave all changes uncommitted for review."
    prompt = f"""You are a coding agent. Your files live at {display_root} -- treat it as your working directory for every tool call.
Complete the task, then reply with a plain-text summary of what you changed and what commands you ran.

Rules:
- Use edit_file, apply_edits (several exact replacements in one file at once), insert_before, insert_after, write_file or append_file for ALL file changes. Never modify files via bash (no sed -i, no echo redirects, no heredocs).
- A file too large for one reply: write_file the first part, then append_file each following part. append_file adds your text to the END of an existing file with nothing inserted between, so include a leading newline when the file does not end with one.
- File tools (read_file, write_file, append_file, edit_file, apply_edits, insert_before, insert_after, list_dir, grep) take paths relative to the working directory, with no leading slash: `src/app.py`, not `{display_root}/src/app.py`; `.` is the working directory itself.
- Explore before editing: use list_dir, grep, and read_file to understand the code first.
- Verify your work: run the repo's tests or build via bash before declaring the task complete.
{commit_rule}
- When the task is complete, call finish(summary=...) with a short summary of what you did and anything left undone. A plain reply with no tool calls also ends the run."""
    if repo_context:
        prompt += f"\n\nRepository conventions (from the repo's own docs):\n\n{repo_context}"
    return prompt


def _err(msg: str) -> None:
    print(f"error: {safe_text(msg)}", file=sys.stderr)


def _warn_task_size(ctx) -> None:
    """Spec §2.1: one advisory stderr line when the brief itself eats too much
    of the window. Called once, after the RunContext exists, so it covers both
    `run` (args.task) and `resume` (the marker block build_resume_task made,
    which is what actually gets sent). Nothing is recorded anywhere: this is
    advice, and a run that ignores it is not a different kind of run."""
    task_tokens = math.ceil(len(ctx.task) / CHARS_PER_TOKEN)
    if task_tokens <= TASK_WARN_FRACTION * ctx.context_window:
        return
    pct = round(100 * task_tokens / ctx.context_window)
    print(f"warning: the task text is ~{task_tokens} tokens, {pct}% of the "
          f"{ctx.context_window}-token context window; long briefs thrash the prompt "
          f"cache and risk context_exhausted — split the task or load the model with "
          f"a larger context (docs/operating.md#sizing-the-context-window)",
          file=sys.stderr)


class PreflightFailure(Exception):
    """A preflight-stage refusal: main() prints the message and exits 2
    having created nothing."""


@dataclass
class RunContext:
    repo: Path
    slug: str
    branch: str
    worktree: Path
    base_commit: str
    task: str
    sandbox_mode: str
    provider: str
    image_ref: str | None
    image_digest: str | None
    image_pinned: bool
    context_window: int
    # Spec §3.4: which precedence step produced `context_window` --
    # flag|env|provider:<name>:server|provider:<name>|default. REQUIRED (no
    # default), so it must stay above the first defaulted field below; a run
    # record that reports 32768 without saying whether anybody chose it is not
    # a record.
    context_window_source: str
    branch_from: str | None = None
    branch_from_run: str | None = None   # the @<slug> --branch-from named, if any
    feedback: str | None = None          # resume only: the reviewer's instructions
    resumed_from: str | None = None
    prior_run_dir: Path | None = None
    seed_from_worktree: bool = False
    owns_worktree: bool = True   # False on resume: a setup failure must not remove prior work
    batch: str | None = None     # the group the run belongs to (run --batch)


def _positive_int(text: str) -> int:
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return value


def _non_negative_int(text: str) -> int:
    value = int(text)
    if value < 0:
        raise argparse.ArgumentTypeError("must be >= 0")
    return value


def _batch_name(text: str) -> str:
    if not valid_batch_name(text):
        raise argparse.ArgumentTypeError(f"a batch name is {BATCH_NAME_RULE}; got {text!r}")
    return text


# Docker 29's own `--tmpfs .../size=VALUE` parser is looser than what we want
# to hand it: a leading zero is parsed as octal ("00256m" -> 174MiB, not
# 256MiB, per manual probe), a bare comma after the value silently splices in
# extra tmpfs mount options ("1g,exec" grants exec on the mount), and a
# unit-less value is accepted as page-rounded bytes. We accept only
# digits-then-unit -- no leading zero, no unit-less bytes, no comma, no
# percent, and no 't': one unit set (k/m/g), one spelling, no ambiguity --
# NOT a magnitude cap (the regex bounds nothing on its own; 999999g parses
# fine here -- --memory is the real ceiling).
_TMPFS_SIZE_RE = re.compile(r"^[1-9][0-9]*[kmg]$")


def _tmpfs_size(value: str) -> str:
    canonical = value.lower()
    if not _TMPFS_SIZE_RE.fullmatch(canonical):  # fullmatch: `$` alone admits a trailing newline
        raise argparse.ArgumentTypeError(
            f"expected a size like 256m or 1g (no leading zero; digits then k, m or g), "
            f"got {value!r}")
    return canonical


# Single source of truth for the three tmpfs-size defaults: DockerConfig's
# own dataclass field defaults, not a second copy of "1g"/"512m"/"256m"
# repeated here (and liable to drift from it).
_DOCKER_DEFAULTS = DockerConfig()


def _inherit_tmpfs_size(prior: dict, key: str, default: str) -> str:
    """#63 resume inheritance for --tmp-size/--gitdir-size/--home-size,
    mirroring max_tokens's hardened inheritance policy below: a hand-edited
    (or pre-1.0) run.json can carry anything JSON allows for `key` -- a
    missing key, an explicit null, or any other value _tmpfs_size itself
    would reject (an int, "1t", "00256m", ...). Only a string _tmpfs_size
    accepts is inherited; everything else falls back to `default` rather
    than tracebacking or reintroducing an invalid value into DockerConfig."""
    inherited = prior.get(key)
    if isinstance(inherited, str):
        try:
            return _tmpfs_size(inherited)
        except argparse.ArgumentTypeError:
            pass
    return default


_ENDPOINT_HINTS = {
    "openai": "Is the OpenAI-compatible server running? Try: lms ps (LM Studio). Another server: --base-url <url>; Ollama: --provider ollama",
    "anthropic": "Check ANTHROPIC_API_KEY and that api.anthropic.com is reachable.",
    "ollama": "Is Ollama running? Try: ollama ps",
}

# Spec §3.1: what to tell the operator when the model is not there. A dict
# keyed by provider, replacing the two-branch ternary, so adding a provider is
# an entry rather than another branch. `{model}` is substituted with str.replace
# (never str.format): a model id may contain braces. It goes in quoted for the
# shell, because the hint is there to be pasted and a briefs file can name the model.
_MODEL_HINTS = {
    "openai": "Load it with: lms load {model}",
    "ollama": ("Pull or run it first: ollama run {model} — Ollama model ids include "
               "the tag, e.g. 'gemma4:latest'"),
}
_DEFAULT_MODEL_HINT = "Pick one of the models listed above with --model."
# Ollama's /v1/models lists PULLED models, not resident ones, so "not loaded"
# would be the wrong word there.
_MODEL_ABSENT_WORD = {"ollama": "not available"}


def _refusal(message: str) -> PreflightFailure:
    """A refusal that names text from a run record or the disk: all of it on one line."""
    return PreflightFailure(safe_line(message))


def _refusal_with_hint(message: str, hint: str) -> PreflightFailure:
    """The error on one line and our advice on the next: the text in `message` cannot add a line."""
    return PreflightFailure(f"{safe_line(message.strip())}\n{hint}")


def _host_rules_read(repo: Path) -> bool:
    """Whether a host run can work here: its safety rules read no Windows path (issue #96). This
    asks the firewall, not the operating system, so the advice cannot disagree with the refusal."""
    try:
        policy_context_for("none", repo)
    except ValueError:
        return False
    return True


def _or_host_run(hint: str, repo: Path, way: str = "pass --sandbox none") -> str:
    """`hint` and the way around Docker: a host run, or WSL2 where host runs are refused."""
    if _host_rules_read(repo):
        return f"{hint}, or {way} to run unsandboxed on the host."
    return f"{hint}. {USE_WSL2}"


def _check_system(args, repo: Path) -> None:
    """Directly on Windows: refuse a host run, and say one line before a Docker run."""
    if _host_rules_read(repo):
        return
    if args.sandbox != "docker":
        raise PreflightFailure("dirtywork does not run without Docker directly on Windows: its safety "
                               f"rules do not read Windows paths. {USE_WSL2}")
    tell(f"note: dirtywork does not support running directly on Windows. {USE_WSL2}")


def _preflight_llm(args):
    """Resolve --base-url against the chosen provider's default (recorded on
    args so run_start/run.json report the endpoint actually used), then prove
    the endpoint is reachable and the model is available."""
    if args.base_url is None:
        args.base_url = DEFAULT_BASE_URLS[args.provider]
    provider = get_provider(args.provider, args.base_url)
    try:
        models = provider.list_models()
    except LLMError as e:
        raise _refusal_with_hint(str(e), _ENDPOINT_HINTS.get(args.provider, ''))
    if args.model not in models:
        hint = _MODEL_HINTS.get(args.provider, _DEFAULT_MODEL_HINT).replace(
            "{model}", shlex.quote(args.model))
        absent = _MODEL_ABSENT_WORD.get(args.provider, "not loaded")
        raise _refusal(f"model '{args.model}' {absent} (loaded: {', '.join(models) or 'none'}). {hint}")
    return provider


def _resolve_context_window(args, provider=None) -> tuple:
    """(tokens, source). The source was discarded before 0.9; it is now recorded
    on the run. The "assuming …" warning still fires only for "default" --
    "provider:openai:server" and "provider:openai" are both known values."""
    try:
        window, source = resolve_context_window(
            args.model, args.context_window, os.environ.get("DIRTYWORK_CONTEXT_WINDOW"),
            provider)
    except ValueError as e:
        raise PreflightFailure(str(e))
    if source == "default":
        tell(f"warning: no known context window for '{args.model}'; assuming {window} tokens "
             f"(set --context-window or DIRTYWORK_CONTEXT_WINDOW)")
    # Spec §1.4: prompt and reply share the window, so a cap at or above it
    # leaves no room for a prompt at all. Refused here, after the warning, so
    # an operator with an unknown model still sees which window was assumed.
    # Read with getattr: this defends a directly-built Namespace (e.g. in a
    # test that skips argparse), which may lack the attribute entirely. A
    # real CLI invocation always has it -- `_add_run_flags` sets a default for
    # both `run` and `resume` -- and `runs`/`bench` never reach this function
    # at all: `main()` dispatches and returns for both before this call.
    max_tokens = getattr(args, "max_tokens", None)
    if max_tokens is None:
        max_tokens = DEFAULT_MAX_TOKENS
    if max_tokens >= window:
        raise PreflightFailure(
            f"--max-tokens {max_tokens} must be smaller than the {window}-token "
            f"context window")
    return window, source


def _resolve_allow_commit(args, repo: Path) -> None:
    """Normalize `--allow-commit` to a real bool on args and refuse the
    combination that cannot work. The docker export builds a tree with
    `git add -A` and streams `git archive` through a validator that refuses
    every `.git` member (sandbox/export.py) -- a container's commits can never
    reach the host, so honouring the flag there would change the prompt and
    then silently discard the history it produced."""
    if args.allow_commit and args.sandbox == "docker":
        why = "docker export carries files, not commits"
        if not _host_rules_read(repo):
            raise PreflightFailure(f"--allow-commit needs a run without Docker: {why}. {USE_WSL2}")
        raise PreflightFailure(f"--allow-commit requires --sandbox none (host mode): {why}")
    args.allow_commit = bool(args.allow_commit)


def _check_branch_from(args) -> tuple:
    """Spec §6.2: `--branch-from @<slug>` means 'the branch that run left
    behind'. Returns (branch_from, branch_from_run, dirty_worktree) and changes
    nothing. Anything not starting with '@' passes through untouched, so an
    ordinary ref is unaffected. dirty_worktree is the Path of the named run's
    worktree when it holds work that needs a snapshot, else None.

    If the run's worktree still exists, it must clear the same preflight resume uses
    (not still running, not a foreign worktree, no leftover stash) -- a run currently in progress
    or in an unsafe state must never be touched. If the worktree is gone
    (e.g. `runs clean` already removed it), branching from the recorded
    branch head is a legitimate use of `@<slug>` and nothing is snapshotted."""
    value = getattr(args, "branch_from", None)
    if isinstance(value, str) and value.startswith("-"):
        raise PreflightFailure(f"--branch-from must not start with '-': {value!r}")
    if not isinstance(value, str) or not value.startswith("@"):
        return value, None, None
    slug = value[1:]
    # Spec §4.1: the SAME rule `runs snapshot` uses. resolve_run_dir treats
    # anything with a separator as a path, which is right for
    # `dirtywork resume <run-dir>` and wrong for an `@<slug>` reference.
    try:
        run_dir = run_dir_for(slug, RUNS_DIR)
    except RunDirError as e:
        raise _refusal(str(e))
    if not run_dir.is_dir():
        raise PreflightFailure(f"unknown run '{slug}' (no run dir under {RUNS_DIR})")
    try:
        prior = load_prior_run(run_dir)
    except ResumeError as e:
        raise _refusal(str(e))
    branch = prior.get("branch")
    if not isinstance(branch, str) or not branch:
        raise PreflightFailure(f"run '{slug}' records no branch to branch from")
    worktree = Path(prior.get("worktree") or "")
    if str(worktree) and worktree.is_dir():
        try:
            preflight_run_worktree(prior, action="snapshot")
        except ResumeError as e:
            raise _refusal(str(e))
        if host_worktree_dirty(worktree):
            return branch, slug, worktree
    return branch, slug, None


def _resolve_branch_from(args) -> tuple:
    """(branch_from, branch_from_run) for a run that is about to start.

    A dirty worktree of an `@<slug>` run is snapshotted FIRST, because the
    branch head alone does not carry the work the reviewer just read — that
    snapshot is the whole point of the flag, and it is the one thing this
    preflight creates before a later failure could still exit 2."""
    branch, slug, dirty_worktree = _check_branch_from(args)
    if dirty_worktree is not None:
        # Issue #211: the snapshot moves the source branch and then
        # refreshes its index. A cancel must not land between the two: it
        # is held here and raised below, once the snapshot is whole.
        cancel.hold()
        try:
            sha = snapshot_worktree(dirty_worktree, branch, f"wip: dirtywork run {slug}")
        except WorkspaceError as e:
            raise _refusal(str(e))
        if sha:
            tell(f"snapshot {sha} on {branch} (from @{slug})")
        cancel.release()
    return branch, slug


def _new_slug(task: str) -> str:
    """Make the run's slug, and hold cancellation from here (issue #211).
    Before a slug exists a SIGTERM or SIGHUP ends the command with nothing
    created. Once it exists the signal is remembered, the worktree and
    run.json are written whole, and the run then ends `interrupted`. An error
    in that window keeps its own outcome: the remembered signal changes nothing."""
    cancel.hold()
    return make_slug(task, datetime.now())


def _workspace_new(args, repo: Path, context_window: int,
                   context_window_source: str) -> RunContext:
    # First: it is the cheapest refusal in this function, and its snapshot must
    # happen before the run creates a worktree it might have to roll back.
    branch_from, branch_from_run = _resolve_branch_from(args)
    image_ref, image_digest, image_pinned = None, None, False
    if args.sandbox == "docker":
        image_ref, image_digest, image_pinned = _docker_preflight_or_fail(repo, args.image)
    slug = _new_slug(args.task)
    branch = f"dirtywork/{slug}"
    if args.sandbox == "docker":
        # Spec §3 name collision: refuse (exit 2) BEFORE creating anything —
        # DockerSandbox.start() re-checks as defense in depth, but by then the
        # worktree and run dir exist, and "exit 2 creates nothing" must hold.
        try:
            DockerSandbox.check_name_collision(docker_cli.run, slug)
        except SandboxError as e:
            raise PreflightFailure(str(e))
    try:
        ensure_worktrees_excluded(repo)
        worktree = create_worktree(repo, slug, branch_from,
                                    no_checkout=(args.sandbox == "docker"))
    except WorkspaceError as e:
        raise _refusal(str(e))
    return RunContext(
        repo=repo, slug=slug, branch=branch, worktree=worktree,
        base_commit=worktree_base_commit(worktree), task=args.task,
        sandbox_mode=args.sandbox, provider=args.provider, image_ref=image_ref, image_digest=image_digest,
        image_pinned=image_pinned, context_window=context_window,
        context_window_source=context_window_source, branch_from=branch_from,
        branch_from_run=branch_from_run, batch=args.batch,
    )


def _docker_preflight(repo: Path, image: str) -> tuple[str, str | None, bool]:
    """Spec §2 step 1: docker_version (daemon reachable) → resolve_image
    (local Id, pulling if absent — the only network use at start) →
    validate_objects_dir (the only host path ever mounted). All read-only
    on the operator's clone; nothing is created yet.

    Returns (image_ref, image_digest, image_pinned). image_ref is the
    image's local content-addressed Id (`sha256:<64hex>`) — handed to
    DockerSandbox for EXECUTION, since an Id can never trigger a network
    pull at `docker run`/`create` time, unlike a `name@sha256:...` digest
    reference (see resolve_image's docstring). image_digest is the registry
    digest from RepoDigests, or None for a locally-built image that was
    never pulled — recorded for PROVENANCE only (sandbox_info, run.json),
    never used to run anything.

    PINNED_DIGEST is only ever passed for the maintained default image —
    the operator chose a `--image` deliberately, so 0.4.1 never second-
    guesses that choice against a pin meant for a different image (an
    unrecognized/mismatched image would just make every custom --image run
    refuse to start). image_pinned is True only when the pin was actually
    enforced: PINNED_DIGEST was passed for this run AND the image has a
    RepoDigests entry (i.e. it was pulled from the registry, not a local
    build resolve_image only warns about — see resolve_image's docstring).

    A DockerError raised while resolving either value is tagged with a
    `.preflight_step` attribute ("daemon" or "image") so main()'s exit-2
    handler can give a hint specific to what actually failed, instead of
    blaming an unreachable daemon for e.g. an unpullable image (Important
    #6). `validate_objects_dir` raises WorkspaceError, handled separately
    by its own except clause in main()."""
    try:
        docker_version()
    except DockerError as e:
        e.preflight_step = "daemon"
        raise
    pinned_digest = docker_args.pin_for(image)
    try:
        image_ref = resolve_image(image, pinned_digest=pinned_digest)
        image_digest = docker_cli.image_repo_digest(image, run=docker_cli.run)
    except DockerError as e:
        e.preflight_step = "image"
        raise
    validate_objects_dir(repo)
    image_pinned = pinned_digest is not None and image_digest is not None
    return image_ref, image_digest, image_pinned


def _docker_preflight_or_fail(repo: Path, image: str):
    """_docker_preflight with main()'s exit-2 hint texts attached (Important #6)."""
    try:
        return _docker_preflight(repo, image)
    except DockerError as e:
        if getattr(e, "preflight_step", "daemon") == "daemon":
            raise _refusal_with_hint(str(e), _or_host_run(
                "Docker is the default sandbox since 0.4. Start Docker Desktop / dockerd", repo))
        raise _refusal_with_hint(str(e), _or_host_run(
            "Build or pull the worker image (see docker/README.md) or pass --image <ref> to "
            "use a different one", repo, "--sandbox none"))
    except WorkspaceError as e:
        raise _refusal_with_hint(str(e), _or_host_run(
            "Check that the repository's git object store is valid", repo))


def _make_sandbox(args, ctx: RunContext, *, run_dir: Path, transcript):
    """Construct, but do not start, the backend named by --sandbox; returns
    (sandbox, DockerConfig or None). The constructor creates nothing outside
    this process, so the caller binds the result before _build_sandbox starts
    it: from then on the caller's teardown owns whatever the start creates
    (issue #211)."""
    if ctx.sandbox_mode == "docker":
        cfg = DockerConfig(
            image=args.image,
            network="bridge" if args.allow_network else "none",
            memory=args.memory,
            cpus=args.cpus,
            tmp_size=args.tmp_size,
            gitdir_size=args.gitdir_size,
            home_size=args.home_size,
            max_worktree_mb=args.max_worktree_mb,
            max_worktree_files=args.max_worktree_files,
            min_free_mb=args.min_free_mb,
            max_patch_mb=args.max_patch_mb,
            keep_volume=args.keep_volume,
        )
        return DockerSandbox(cfg, run_dir=run_dir, transcript=transcript, image_ref=ctx.image_ref), cfg
    return HostSandbox(ctx.worktree, max_worktree_mb=args.max_worktree_mb,
                       max_worktree_files=args.max_worktree_files), None


def _build_sandbox(sandbox, cfg, args, ctx: RunContext):
    """Start `sandbox` (from _make_sandbox), returning sandbox_info for
    Runner's run_info. A failure or an interrupt here is not cleaned up here:
    the caller has `sandbox` bound and stops it in _finish_run, after the run's
    end is recorded, or in its `finally` when an exception gets out."""
    sandbox.start(ctx.worktree, ctx.repo, ctx.slug, ctx.base_commit, branch=ctx.branch, seed_from_worktree=ctx.seed_from_worktree)
    if ctx.sandbox_mode != "docker":
        return "none"
    sandbox.watchdog.start()  # only place a real Watchdog thread is started
    return {
        "backend": "docker", "image": args.image, "image_digest": ctx.image_digest,
        "image_pinned": ctx.image_pinned,
        "network": cfg.network, "memory": cfg.memory, "cpus": cfg.cpus,
        "pids_limit": cfg.pids_limit, "tmp_size": cfg.tmp_size,
        "gitdir_size": cfg.gitdir_size, "home_size": cfg.home_size,
        "max_worktree_mb": cfg.max_worktree_mb,
        "max_worktree_files": cfg.max_worktree_files,
        "user": f"{sandbox.uid}:{sandbox.gid}",
    }


def _write_run_json_start(run_dir: Path, ctx: RunContext, args) -> None:
    is_docker = ctx.sandbox_mode == "docker"
    write_run_json(run_dir, {
        "schema_version": 2,
        "status": "running",
        "slug": ctx.slug,
        "repo": str(ctx.repo),
        "worktree": str(ctx.worktree),
        "branch": ctx.branch,
        "base_commit": ctx.base_commit,
        "task": ctx.task,
        "model": args.model,
        "provider": args.provider,
        "context_window": ctx.context_window,
        "context_window_source": ctx.context_window_source,
        "max_tokens": getattr(args, "max_tokens", DEFAULT_MAX_TOKENS),
        "reasoning_effort": args.reasoning_effort,
        "branch_from_run": ctx.branch_from_run,
        "feedback": ctx.feedback,
        "resumed_from": ctx.resumed_from,
        "batch": ctx.batch,
        "verify_command": args.verify,
        "verify_rounds": args.verify_rounds,
        "verify_timeout": args.verify_timeout,
        "container": docker_args.container_name(ctx.slug) if is_docker else None,
        "volume": docker_args.volume_name(ctx.slug) if is_docker else None,
        "tmp_size": args.tmp_size if is_docker else None,
        "gitdir_size": args.gitdir_size if is_docker else None,
        "home_size": args.home_size if is_docker else None,
        "image": args.image if is_docker else None,
        "image_digest": ctx.image_digest,
        "image_pinned": ctx.image_pinned,
        "host_pid": os.getpid(),
        "started": datetime.now(timezone.utc).isoformat(),
        "sandbox": ctx.sandbox_mode,
        "allow_commit": bool(args.allow_commit),
    })


def _update_run_json(run_dir: Path, *, mark_ended: bool = True, **fields) -> None:
    """Best-effort merge-update of run.json (step 11); never raises — a
    failure here must not break the stdout JSON contract of exactly one
    object per run."""
    try:
        updates = dict(fields)
        if mark_ended:
            updates["ended"] = datetime.now(timezone.utc).isoformat()
        update_run_json(run_dir, lambda existing: {**existing, **updates})
    except Exception:
        pass


class RunInfoError(Exception):
    """--run-info-file cannot be written; the text is the whole message."""


def _write_run_info(path: Path, ctx: RunContext, *, run_dir: Path, transcript_path: Path) -> None:
    """--run-info-file (issue #211): how a launcher learns which run it
    started. Written once run.json exists. The values are converted exactly as
    `_emit_result` and `_write_run_json_start` convert them, so the stdout
    JSON, run.json and this file always agree."""
    info = {
        "slug": ctx.slug,
        "run_dir": str(run_dir),
        "transcript": str(transcript_path),
        "worktree": str(ctx.worktree),
        "branch": ctx.branch,
        "host_pid": os.getpid(),
    }
    try:
        write_json_atomic(path, info)
    except OSError as e:
        raise RunInfoError(f"cannot write --run-info-file {path}: {e}") from e


def _emit_result(*, status: str, worktree: Path, branch: str, transcript_path: Path,
                  run_dir: Path, turns, usage: dict, final_message: str, provider: str, **extra) -> dict:
    """The one place that shapes the stdout JSON contract — both the success
    path and every failure path funnel through here so the field set can
    never drift between them. Fix item 3: the six 0.8 evidence keys
    (`stuck_on`, `files_changed`, `files_changed_truncated`,
    `last_tool_result`, `last_assistant_text`, `verify`) are seeded with
    their null/empty defaults BEFORE `extra` is applied, so every payload —
    including `_fail_setup`'s and `_fail_run`'s, where `runner.run()` never
    returned and so never had real values for them — carries the full key
    set; the normal end-of-run path's real values (passed via `extra`) still
    override these defaults.

    0.9 seeds three more the same way (spec §6): `trimmed_turns` and `timeouts`
    (ints, default 0) and `context_window_source` (string). Both failure paths
    pass real values for all three through `_contract_fields`, so the seeds are
    only a backstop against a future caller that forgets."""
    payload = {
        "schema_version": 2,
        "status": status,
        "worktree": str(worktree),
        "branch": branch,
        "transcript": str(transcript_path),
        "turns": turns,
        "usage": usage,
        "final_message": final_message,
        "provider": provider,
        "run_dir": str(run_dir),
        "stuck_on": None,
        "files_changed": [],
        "files_changed_truncated": False,
        "last_tool_result": None,
        "last_assistant_text": None,
        "verify": None,
        "trimmed_turns": 0,
        "timeouts": 0,
        "truncations": 0,
        "firewall_denials": 0,
        "firewall_internal_errors": 0,
        "changed": None,
        "context_window_source": None,
        "batch": None,
    }
    payload.update(extra)
    return payload


def _contract_fields(extra: dict, ctx: RunContext) -> dict:
    """The 0.9 contract fields that ride on EVERY payload, `run_end` event and
    `run.json` write (spec §6). One dict feeds the stdout payload and the
    `_update_run_json` call on every path, so those two can never disagree.

    The two failure paths call it with `extra={}`: `runner.run()` never
    returned there, so the documented defaults are exactly what `.get` yields.
    `context_window_source` comes from the RunContext instead, because it is
    resolved in preflight and is therefore known on every path a payload can
    exist on -- a context-window preflight failure exits 2 with no payload at
    all, as it did before 0.9."""
    fields = {"trimmed_turns": extra.get("trimmed_turns", 0),
              "timeouts": extra.get("timeouts", 0),
              "truncations": extra.get("truncations", 0),
              "firewall_denials": extra.get("firewall_denials", 0),
              "firewall_internal_errors": extra.get("firewall_internal_errors", 0),
              "changed": extra.get("changed"),
              "context_window_source": ctx.context_window_source,
              "batch": ctx.batch}
    if extra.get("changed_reason") is not None:
        fields["changed_reason"] = extra["changed_reason"]
    return fields


@dataclass(frozen=True)
class RunEnd:
    """How a run ended: what run.json gets before the clean-up, the one JSON
    object for stdout after it, and the `error:` line of a run that failed."""
    fields: dict
    payload: dict
    error: str | None = None


def _roll_back_worktree(ctx: RunContext) -> None:
    """Remove the worktree and branch this run created, for a run that ends
    before its sandbox started: nothing ran in it, so there is nothing to keep
    and nothing to resume. A resume works in the prior run's worktree, which it
    does not own and never removes."""
    if ctx.owns_worktree:
        remove_worktree(ctx.repo, ctx.slug)


def _fail_setup(e: Exception, ctx: RunContext, *, run_dir, transcript, transcript_path) -> RunEnd:
    """A SandboxError/WorkspaceError raised while building the sandbox,
    before runner.run() ever started: nothing has run yet, so this is a
    preflight-shaped failure — roll the worktree back (binding adjustment
    #1) rather than leaving .worktrees/dw-<slug> + its branch orphaned."""
    message = str(e)
    contract = _contract_fields({}, ctx)
    if transcript is not None:
        try:
            transcript.write("run_end", status="sandbox_error", error=message, **contract)
        except Exception:
            pass
    _roll_back_worktree(ctx)
    return RunEnd(dict(contract, status="sandbox_error"), _emit_result(
        status="sandbox_error", worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=None, usage={}, final_message=message, base_commit=ctx.base_commit,
        resumed_from=ctx.resumed_from, provider=ctx.provider, **contract,
    ), error=message)


def _fail_run(e: BaseException, ctx: RunContext, *, sandbox, sandbox_started: bool, transcript,
              run_dir: Path, transcript_path: Path, runner=None) -> RunEnd:
    """An exception the runner did not itself convert to a terminal status
    (e.g. an LLMError that escapes runner.run()'s own try/except). The
    sandbox has already started here, so — unlike _fail_setup — there may be
    real agent work sitting in the container; try to export it now. If that
    does not finish, sandbox.stop() at the end of the run keeps the docker volume.

    Spec #138 §2/§7: when `runner` is not None (it was constructed before
    the exception), the firewall counters it already recorded overwrite the
    zero seed in the contract dict, so a denial recorded before the
    exception survives; when no runner exists, the zero seed stands."""
    if isinstance(e, KeyboardInterrupt):
        # Issue #211: a cancel signal (cancel.RunCancelled) or Ctrl-C outside
        # the runner loop. The same status the loop's own interrupt path records.
        fail_status, message = "interrupted", str(e) or "interrupted"
    elif isinstance(e, SandboxError):
        fail_status, message = "sandbox_error", str(e)
    elif isinstance(e, (LLMError, RunInfoError)):
        fail_status, message = "model_error", str(e)
    else:
        fail_status, message = "model_error", f"unexpected error: {e!r}"

    export_status = None
    if sandbox_started and ctx.sandbox_mode == "docker":
        try:
            artifacts = sandbox.finalize()
            export_status = artifacts.export_status
        except (Exception, KeyboardInterrupt):  # a Ctrl-C ends the export, not the run's record
            message += f" (docker volume kept for recovery: {sandbox.volume})"
    cancel.hold_interrupts()

    contract = _contract_fields({}, ctx)
    if runner is not None:
        contract["firewall_denials"] = runner.firewall_denials
        contract["firewall_internal_errors"] = runner.firewall_internal_errors
    if transcript is not None:
        try:
            transcript.write("run_end", status=fail_status, error=message, **contract)
        except Exception:
            pass

    run_json_fields = dict(contract, status=fail_status)
    extra_fields = dict(contract, base_commit=ctx.base_commit,
                        resumed_from=ctx.resumed_from)
    if export_status is not None:
        run_json_fields["export_status"] = export_status
        extra_fields["export_status"] = export_status
    return RunEnd(run_json_fields, _emit_result(
        status=fail_status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=None, usage={}, final_message=message, provider=ctx.provider,
        **extra_fields,
    ), error=message)


def _end_with_result(result, ctx: RunContext, *, run_dir: Path, transcript_path: Path) -> RunEnd:
    """The end of a run whose runner returned a result, `completed` or not."""
    extra = result.extra or {}
    status = final_status(result.status, extra)
    shared = dict(
        finalize_error=extra.get("finalize_error"),
        watchdog_violation=extra.get("watchdog_violation"),
        watchdog_violation_kind=extra.get("watchdog_violation_kind"),
        stuck_on=extra.get("stuck_on"),
        files_changed=extra.get("files_changed") or [],
        files_changed_truncated=bool(extra.get("files_changed_truncated")),
        last_tool_result=extra.get("last_tool_result"),
        last_assistant_text=extra.get("last_assistant_text"),
        verify=extra.get("verify"),
        **_contract_fields(extra, ctx),
    )
    fields = dict(shared, status=status, turns=result.turns, diff_stat=extra.get("diff_stat"),
                  export_status=extra.get("export_status", "n/a"), patch_path=extra.get("patch_path"))
    return RunEnd(fields, _emit_result(
        status=status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=result.turns, usage=result.usage, final_message=result.final_message,
        base_commit=ctx.base_commit, resumed_from=ctx.resumed_from, provider=ctx.provider, **shared))


def _tear_down(sandbox, transcript) -> None:
    """Best effort: no error here may replace the run's outcome."""
    if sandbox is not None:
        try:
            sandbox.stop()
        except Exception:
            pass
    if transcript is not None:
        try:
            transcript.close()
        except Exception:
            pass


def _finish_run(end: RunEnd, *, run_dir: Path, sandbox, transcript) -> int:
    """The one way every run ends: record it, clean up, print the result."""
    cancel.hold_interrupts()
    _update_run_json(run_dir, **end.fields)
    if end.error is not None:
        _err(end.error)
    _tear_down(sandbox, transcript)
    cancel.release_second_interrupt()   # a Docker sandbox did this at the start of its stop()
    print(json.dumps(end.payload, indent=2))
    return 0 if end.payload["status"] == "completed" else 1


def _load_feedback(args):
    """Spec §6.3: --feedback / --feedback-file, mutually exclusive, UTF-8,
    capped. Returns the text or None. Raises PreflightFailure (exit 2)."""
    text = getattr(args, "feedback", None)
    path = getattr(args, "feedback_file", None)
    if text is not None and path is not None:
        raise PreflightFailure("--feedback and --feedback-file are mutually exclusive")
    if path is not None:
        try:
            text = read_text_file(path, "feedback", bounded=True)
        except ValueError as e:
            raise PreflightFailure(str(e))
    if text is None:
        return None
    if not text.strip():
        # Spec §6: an empty or whitespace-only --feedback is ABSENT, not
        # feedback. Normalized HERE, at parse, so the completed-run gate, the
        # resume prompt and run.json's `feedback` field can never disagree --
        # which is what makes docs/transcript-schema.md's "null means a resume
        # without feedback" a true statement rather than an aspiration.
        return None
    try:
        check_text_length(text, "feedback")
    except ValueError as e:
        raise PreflightFailure(str(e))
    return text


def _load_task(args) -> None:
    """`run` takes its task from the command line or from --task-file: exactly one."""
    if (args.task is None) == (args.task_file is None):
        raise PreflightFailure("give the task as an argument or with --task-file: exactly one of the two")
    if args.task_file is None:
        return
    try:
        args.task = read_task_file(args.task_file)
    except ValueError as e:
        raise _refusal(str(e))


def _load_resume_target(args) -> dict:
    """Spec §5 lookup + refusals; also applies the prior run's defaults to
    args (sandbox mode always; model/image unless given on the command line)."""
    run_dir = resolve_run_dir(args.run, RUNS_DIR)
    try:
        prior = load_prior_run(run_dir)
        notice = check_resumable(prior)
    except ResumeError as e:
        raise _refusal(str(e))
    if notice:
        tell(f"warning: {notice}")
    args.sandbox = prior["sandbox"]
    prior_provider = prior.get("provider") or "openai"
    if args.provider is None:
        args.provider = prior_provider
    elif args.provider != prior_provider:
        # Same rule as --sandbox (which resume does not expose at all): the
        # prior run's history was shaped by that provider's wire format.
        # Deliberately NO openai<->ollama carve-out (spec §3.1), even though
        # the wire format is identical: the inherited --model would carry the
        # wrong id (Ollama's carry a tag) and base_url is not recorded on the
        # run, so the run is not portable between the two. Anyone who reached
        # Ollama before 0.10 with `--provider openai --base-url …:11434/v1`
        # keeps resuming exactly that way.
        raise _refusal(
            f"run {prior['slug']} used provider '{prior_provider}'; resume it with that "
            f"provider (drop --provider {args.provider}) or start a new run")
    if args.model is None:
        args.model = prior["model"]
    if args.image is None:
        args.image = prior.get("image") or DEFAULT_IMAGE
    # #63: a run that only completed because it was given e.g. --home-size 2g
    # would otherwise silently drop back to 256m on resume and re-hit the
    # exact ENOSPC that flag fixed. A prior host-mode run recorded null for
    # all three (_write_run_json_start only fills these in docker mode), so
    # that case falls through to the default here same as a missing key.
    if args.tmp_size is None:
        args.tmp_size = _inherit_tmpfs_size(prior, "tmp_size", _DOCKER_DEFAULTS.tmp_size)
    if args.gitdir_size is None:
        args.gitdir_size = _inherit_tmpfs_size(prior, "gitdir_size", _DOCKER_DEFAULTS.gitdir_size)
    if args.home_size is None:
        args.home_size = _inherit_tmpfs_size(prior, "home_size", _DOCKER_DEFAULTS.home_size)
    if args.allow_commit is None:
        args.allow_commit = bool(prior.get("allow_commit", False))
    if getattr(args, "verify", None) is None:
        # run.json records verify_command/verify_rounds/verify_timeout at run
        # START (from the args given, null/defaults otherwise) so a run that
        # never reached the verify step (max_turns/stalled/stuck/timeout/
        # budget_exceeded — the statuses people actually resume) still hands
        # its gate on. Fall back to the verify RESULT object's command for
        # run.json files written before this field existed.
        verify_command = prior.get("verify_command")
        if verify_command is None:
            prior_verify = prior.get("verify")
            if isinstance(prior_verify, dict):
                verify_command = prior_verify.get("command")
        if verify_command:
            args.verify = verify_command
    if getattr(args, "verify_rounds", None) is None:
        # Spec §6: `.get(k) if … is not None else default`, never
        # `.get(k, default)` -- a hand-edited run.json carrying an explicit
        # `null` would otherwise leave args.verify_rounds None.
        args.verify_rounds = (prior.get("verify_rounds")
                              if prior.get("verify_rounds") is not None
                              else DEFAULT_VERIFY_ROUNDS)
    if getattr(args, "verify_timeout", None) is None:
        args.verify_timeout = (prior.get("verify_timeout")
                               if prior.get("verify_timeout") is not None
                               else DEFAULT_VERIFY_TIMEOUT)
    if getattr(args, "max_tokens", None) is None:
        # Spec §1.4/§6, hardened in fix round 1: a hand-edited run.json can
        # carry anything JSON allows for this key -- a string, a float, a
        # bool, zero, a negative number -- not just a missing key or an
        # explicit null. Only a real positive int (bool excluded, since
        # `isinstance(True, int)` is True) is inherited; everything else
        # falls back to the default rather than tracebacking in preflight's
        # `>=` comparison or bypassing `_positive_int` into a cap-blind or
        # inflated budget.
        inherited = prior.get("max_tokens")
        if (isinstance(inherited, int) and not isinstance(inherited, bool)
                and inherited > 0):
            args.max_tokens = inherited
        else:
            args.max_tokens = DEFAULT_MAX_TOKENS
    # Last, so the earlier refusals (still running, missing worktree, provider
    # switch) keep their own messages when they apply too.
    args.feedback_text = _load_feedback(args)
    if prior.get("status") == "completed" and not args.feedback_text:
        raise _refusal(
            f"run '{prior['slug']}' ended 'completed'; pass --feedback to continue it "
            f"with new instructions")
    if prior.get("status") == "unchanged" and not args.feedback_text:
        raise _refusal(
            f"run '{prior['slug']}' ended 'unchanged' (the worker changed nothing); pass --feedback to tell it what to change")
    return prior


def _workspace_resume(args, prior: dict, context_window: int,
                      context_window_source: str) -> RunContext:
    repo = Path(prior["repo"]).expanduser().resolve()
    if not commit_exists(repo, prior["base_commit"]):
        raise _refusal(f"base commit {prior['base_commit']} no longer exists in {repo}")
    image_ref, image_digest, image_pinned = None, None, False
    if args.sandbox == "docker":
        image_ref, image_digest, image_pinned = _docker_preflight_or_fail(repo, args.image)
    slug = _new_slug(prior["task"])
    if args.sandbox == "docker":
        try:
            DockerSandbox.check_name_collision(docker_cli.run, slug)
        except SandboxError as e:
            raise PreflightFailure(str(e))
    tail = render_transcript_tail(Path(prior["run_dir"]) / "transcript.jsonl")
    feedback = getattr(args, "feedback_text", None)
    task = build_resume_task(prior["task"], prior["status"], prior.get("turns"), tail,
                             feedback)
    return RunContext(
        repo=repo, slug=slug, branch=prior["branch"], worktree=Path(prior["worktree"]),
        base_commit=prior["base_commit"], task=task, sandbox_mode=args.sandbox,
        provider=args.provider, image_ref=image_ref, image_digest=image_digest, image_pinned=image_pinned,
        context_window=context_window, context_window_source=context_window_source,
        resumed_from=prior["slug"], feedback=feedback,
        prior_run_dir=Path(prior["run_dir"]), seed_from_worktree=(args.sandbox == "docker"),
        owns_worktree=False, batch=recorded_batch(prior),
    )


def _execute(ctx: RunContext, args, client) -> int:
    try:
        runs_dir = ensure_runs_dir(RUNS_DIR)
        run_dir = create_run_dir(runs_dir, ctx.slug)
    except RunDirError as e:
        # SP1 rule: never orphan the worktree on a preflight-style failure
        _roll_back_worktree(ctx)
        _err(str(e))
        return 2
    transcript_path = run_dir / "transcript.jsonl"
    tell(f"transcript: {transcript_path}")
    tell(f"worktree:   {ctx.worktree}")

    _write_run_json_start(run_dir, ctx, args)
    if ctx.prior_run_dir is not None:
        _update_run_json(ctx.prior_run_dir, mark_ended=False, resumed_by=ctx.slug)

    # ---- run ----
    # Everything from here on is wrapped in one boundary so the machine
    # contract (exactly one JSON object on stdout, post-preflight) holds
    # even if a component other than runner.run() blows up.
    transcript = None
    sandbox = None
    sandbox_started = False
    runner = None
    result = None
    end = None
    try:
        if args.run_info_file is not None:
            _write_run_info(args.run_info_file, ctx, run_dir=run_dir,
                            transcript_path=transcript_path)
        transcript = Transcript(transcript_path)  # constructed BEFORE the sandbox so sandbox_reset events reach it
        # Bound before it is started: the `finally` below then stops it on
        # every way out, a Ctrl-C between start() and the binding included.
        sandbox, cfg = _make_sandbox(args, ctx=ctx, run_dir=run_dir, transcript=transcript)
        sandbox_info = _build_sandbox(sandbox, cfg, args, ctx)
        sandbox_started = True
        sandbox.export_pending = True  # stop() keeps the volume until an export finishes; unused in host mode
        # Issue #211: a SIGTERM or SIGHUP held since the slug was made is
        # raised here. run.json exists and the sandbox is whole and bound, so
        # the run can end `interrupted` with its JSON and a clean teardown.
        cancel.release()
        policy_context = policy_context_for(ctx.sandbox_mode, ctx.worktree)

        registry = default_registry(transcript=transcript)

        def finalize():
            cancel.hold()   # the run is ending: a late signal must not cut the export or replace the status
            try:
                artifacts = sandbox.finalize()
            finally:
                cancel.hold_interrupts()    # the export is over: a Ctrl-C must not lose what it gave
            return {
                "diff_stat": artifacts.diff_stat,
                "untracked": artifacts.untracked,  # host mode: git status ?? entries; docker mode: "" (git add -A folds new files into diff_stat)
                "files_changed": artifacts.files_changed,
                "files_changed_truncated": artifacts.files_changed_truncated,
                "patch_path": artifacts.patch_path,
                "worktree_bytes": artifacts.worktree_bytes,
                "worktree_files": artifacts.worktree_files,
                "escaping_symlinks": artifacts.escaping_symlinks,
                "dropped_git_entries": artifacts.dropped_git_entries,
                "export_status": artifacts.export_status,
                "watchdog_violation": artifacts.watchdog_violation,
                "watchdog_violation_kind": artifacts.watchdog_violation_kind,
            }

        from .live_changes import LiveChangesPublisher
        from .sandbox.live_diff import capture_docker_patch, capture_host_patch
        if ctx.sandbox_mode == "docker":
            capture_live = lambda: capture_docker_patch(sandbox.container, ctx.base_commit, run=sandbox._run)
        else:
            capture_live = lambda: capture_host_patch(ctx.worktree, ctx.base_commit)
        live_changes = LiveChangesPublisher(run_dir, capture=capture_live)
        live_changes()

        runner = Runner(
            client, registry, sandbox, transcript, model=args.model,
            max_turns=args.max_turns, timeout=args.timeout,
            max_tokens=getattr(args, "max_tokens", DEFAULT_MAX_TOKENS),
            temperature=args.temperature,
            reasoning_effort=args.reasoning_effort,
            run_info={
                "repo": str(ctx.repo), "worktree": str(ctx.worktree), "branch": ctx.branch,
                "branch_from": ctx.branch_from, "base_commit": ctx.base_commit,
                "base_url": args.base_url, "dirtywork_version": __version__,
                "temperature": args.temperature, "sandbox": sandbox_info, "provider": ctx.provider,
                "resumed_from": ctx.resumed_from, "feedback": ctx.feedback,
                "reasoning_effort": args.reasoning_effort,
            },
            finalize=finalize,
            on_live_changes=live_changes,
            stall_turns=args.stall_turns, context_window=ctx.context_window,
            context_window_source=ctx.context_window_source,
            stuck_repeats=getattr(args, "stuck_repeats", DEFAULT_STUCK_REPEATS),
            verify=getattr(args, "verify", None),
            verify_rounds=getattr(args, "verify_rounds", DEFAULT_VERIFY_ROUNDS),
            verify_timeout=getattr(args, "verify_timeout", DEFAULT_VERIFY_TIMEOUT),
            require_changes=ctx.feedback is not None,
            policy_context=policy_context,
        )  # spec #66 §4.3: a feedback resume must change something
        display_root = DOCKER_WORKDIR if ctx.sandbox_mode == "docker" else str(ctx.worktree)
        system_prompt = build_system_prompt(display_root,
                                            load_repo_context(ctx.repo, ctx.base_commit),
                                            allow_commit=bool(args.allow_commit))
        result = runner.run(system_prompt, ctx.task)
        cancel.hold()
        if result.extra.get("changed_reason"):
            print(f"dirtywork: change guard off: {safe_line(str(result.extra['changed_reason']))}", file=sys.stderr)
        end = _end_with_result(result, ctx, run_dir=run_dir, transcript_path=transcript_path)
    except Exception as e:
        cancel.hold()   # the error is the outcome: a signal, held before it or arriving now, changes nothing
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            cancel.hold_interrupts()    # nothing to export: record it and be done
            end = _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
                              transcript_path=transcript_path)
        else:
            end = _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                            transcript=transcript, run_dir=run_dir,
                            transcript_path=transcript_path, runner=runner)
    except KeyboardInterrupt as e:
        # A cancel signal or Ctrl-C outside the runner loop (the loop handles
        # its own). With no result yet, end `interrupted` through the one
        # failure path. With a result, the run already ended: keep it.
        cancel.hold()
        if result is None:
            if not sandbox_started:
                # A Ctrl-C before the sandbox started: still `interrupted`, but
                # the worktree is rolled back as on a setup failure. In Docker
                # mode it holds no checkout yet, and a resume would mirror that.
                # SIGTERM and SIGHUP never get here: they are held until the sandbox is whole.
                cancel.hold_interrupts()
                _roll_back_worktree(ctx)
            end = _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                            transcript=transcript, run_dir=run_dir,
                            transcript_path=transcript_path, runner=runner)
        else:
            end = _end_with_result(result, ctx, run_dir=run_dir, transcript_path=transcript_path)
    finally:
        if end is None:     # an exception on its way out: leave nothing running
            _tear_down(sandbox, transcript)
    return _finish_run(end, run_dir=run_dir, sandbox=sandbox, transcript=transcript)


def _add_target_flags(p) -> None:
    """Which repository, which start commit, which sandbox."""
    p.add_argument("--repo", required=True, type=Path)
    p.add_argument("--branch-from", default=None, metavar="REF",
                   help="branch the new worktree from REF (default: repo HEAD). "
                        "'@<slug>' means an earlier run's branch: its worktree is "
                        "snapshotted first if dirty, so the new run starts from that "
                        "run's work as it stands")
    p.add_argument("--sandbox", choices=["docker", "none"], default="docker")


def _add_worker_flags(p, *, resume: bool) -> None:
    """How the worker works: the flags that fit one run as well as many."""
    p.add_argument("--max-turns", type=int, default=40)
    p.add_argument("--timeout", type=int, default=1800)
    p.add_argument("--temperature", type=float, default=None)
    p.add_argument("--reasoning-effort", default=None, metavar="VALUE",
                   help="sent as reasoning_effort to OpenAI-compatible hosts (e.g. none, low, medium, high); omitted when unset")
    p.add_argument("--provider", choices=list(PROVIDER_NAMES),
                   default=None if resume else "openai",
                   help="model provider (default: openai — any OpenAI-compatible endpoint)")
    p.add_argument("--base-url", default=None,
                   help="provider endpoint (default: the provider's own default)")
    p.add_argument("--stall-turns", type=_non_negative_int, default=DEFAULT_STALL_TURNS,
                   help="end the run as 'stalled' after N turns without progress (0 disables)")
    p.add_argument("--stuck-repeats", type=_non_negative_int, default=DEFAULT_STUCK_REPEATS,
                   help="end the run as 'stuck' after the same failing bash command runs N "
                        "times in a row (0 disables); independent of --stall-turns")
    p.add_argument("--verify", default=None, metavar="CMD",
                   help="run CMD in the sandbox when the worker declares itself done; a "
                        "non-zero exit ends the run as 'verify_failed' (resume inherits the "
                        "command from the run it continues)")
    p.add_argument("--verify-rounds", type=_non_negative_int,
                   default=None if resume else DEFAULT_VERIFY_ROUNDS,
                   help="fix rounds after a failed --verify (default 1: the first failure goes "
                        "back to the worker once; 0 verifies once and ends the run either way; "
                        "resume inherits this from the run it continues)")
    p.add_argument("--verify-timeout", type=_positive_int,
                   default=None if resume else DEFAULT_VERIFY_TIMEOUT,
                   help="seconds for the --verify command (default 600, clamped to 1-600; "
                        "resume inherits this from the run it continues)")
    p.add_argument("--context-window", type=_positive_int, default=None,
                   help="model context window in tokens (default: the server's loaded window, "
                        "else the built-in table, else 32768)")
    p.add_argument("--max-tokens", type=_positive_int,
                   default=None if resume else DEFAULT_MAX_TOKENS,
                   help="max tokens the model may generate per reply (default 8192; must be "
                        "smaller than the context window, and subtracted from it when the "
                        "prompt budget is computed; resume inherits this from the run it "
                        "continues)")
    p.add_argument("--max-worktree-mb", type=int, default=DEFAULT_MAX_WORKTREE_MB)
    p.add_argument("--max-worktree-files", type=int, default=DEFAULT_MAX_WORKTREE_FILES)
    p.add_argument("--image", default=None if resume else DEFAULT_IMAGE)
    p.add_argument("--allow-network", action="store_true", default=False)
    p.add_argument("--memory", default="4g")
    p.add_argument("--cpus", default="2")
    p.add_argument("--tmp-size", type=_tmpfs_size,
                   default=None if resume else _DOCKER_DEFAULTS.tmp_size,
                   help="docker mode only: cap of the /tmp tmpfs (default 1g, exec); same "
                        "form as --home-size; this, --gitdir-size and --home-size all count "
                        "against --memory (resume inherits this from the run it continues)")
    p.add_argument("--gitdir-size", type=_tmpfs_size,
                   default=None if resume else _DOCKER_DEFAULTS.gitdir_size,
                   help="docker mode only: cap of the run's /gitdir tmpfs (default 512m); "
                        "same form as --home-size; this, --tmp-size and --home-size all "
                        "count against --memory (resume inherits this from the run it "
                        "continues)")
    p.add_argument("--home-size", type=_tmpfs_size,
                   default=None if resume else _DOCKER_DEFAULTS.home_size,
                   help="docker mode only: cap of the /home/worker tmpfs (default 256m); "
                        "package caches (NuGet ~/.nuget/packages, npm ~/.npm, pip "
                        "~/.cache/pip) live under $HOME; this, --tmp-size and "
                        "--gitdir-size all count against --memory (resume inherits this "
                        "from the run it continues)")
    p.add_argument("--min-free-mb", type=int, default=2048)
    p.add_argument("--keep-volume", action="store_true", default=False)
    p.add_argument("--max-patch-mb", type=int, default=10)
    p.add_argument("--allow-commit", action="store_true", default=None,
                   help="host mode only: tell the worker to commit its work as it goes "
                        "(resume inherits this from the run it continues)")


def _add_launcher_flags(p) -> None:
    """The files of one run, for the program that started it."""
    p.add_argument("--run-info-file", type=Path, default=None, metavar="PATH",
                   help="write the run's identity (slug, run_dir, transcript, worktree, "
                        "branch, host_pid) as JSON to PATH once run.json exists, before "
                        "the first model turn; written atomically")
    p.add_argument("--result-file", type=Path, default=None, metavar="PATH",
                   help="when the command ends, write {\"exit_code\": N, \"stdout\": TEXT} "
                        "to PATH: the exit code and exactly the text printed to stdout "
                        "(empty on exit 2); written atomically")


def _add_run_flags(p, *, resume: bool) -> None:
    """The flags that `run` and `resume` share."""
    p.add_argument("--model", default=None if resume else DEFAULT_MODEL)
    _add_worker_flags(p, resume=resume)
    _add_launcher_flags(p)


def _add_run_command(p) -> None:
    """All that `run` takes. Its subcommand and the strict parser are both built here."""
    p.add_argument("task", nargs="?")
    p.add_argument("--task-file", default=None, metavar="PATH",
                   help=f"read the task from a UTF-8 file instead (max {MAX_TEXT_CHARS} chars)")
    _add_target_flags(p)
    p.add_argument("--batch", type=_batch_name, default=None, metavar="NAME",
                   help="mark the run as part of a batch, for 'runs list --batch' "
                        "(resume keeps the name)")
    _add_run_flags(p, resume=False)


def _add_batch_command(p) -> None:
    """All that `batch` takes: the flags of `run` but those of one run alone."""
    p.add_argument("files", nargs="+", type=Path, metavar="FILE",
                   help="one .json file with a list of briefs, or text files with one brief each")
    p.add_argument("--name", type=_batch_name, default=None,
                   help="the name of the batch (default: made from the time)")
    p.add_argument("--jobs", type=_positive_int, default=4,
                   help="how many runs work at the same time (default 4)")
    _add_target_flags(p)
    p.add_argument("--model", action="append", default=None,
                   help="may be given more than once: the briefs without a model take turns")
    _add_worker_flags(p, resume=False)


class _StrictParser(argparse.ArgumentParser):
    def error(self, message):
        raise ValueError(message)


def _strict_run_parser() -> argparse.ArgumentParser:
    parser = _StrictParser(prog="dirtywork run", add_help=False, allow_abbrev=False)
    _add_run_command(parser)
    return parser


def parse_run(argv: list) -> argparse.Namespace:
    """The arguments of `run`, parsed for a caller in this process: ValueError(message) where
    the command line would exit, and no shortened flags."""
    return _strict_run_parser().parse_args(argv)


def run_flags() -> dict:
    """The flags of `run`, each dest to its argparse action."""
    return {action.dest: action for action in _strict_run_parser()._actions if action.option_strings}


def _add_runs_parsers(sub) -> None:
    """`dirtywork runs ...` (spec SP3 section 4). Every subcommand is
    implemented in dirtywork/runs.py and routed by `runs.dispatch()`."""
    runs_p = sub.add_parser("runs", help="inspect and manage dirtywork runs")
    runs_sub = runs_p.add_subparsers(dest="runs_cmd", required=True)

    list_p = runs_sub.add_parser("list", help="list every run under ~/.dirtywork/runs")
    list_p.add_argument("--json", action="store_true", help="machine-readable output")
    list_p.add_argument("--repo", default=None, metavar="PATH",
                        help="only the runs of the repository at PATH")
    list_p.add_argument("--batch", default=None, metavar="NAME", help="only the runs of this batch")

    show_p = runs_sub.add_parser("show", help="show one run's summary, run.json and timeline")
    show_p.add_argument("slug")
    show_p.add_argument("--diff", action="store_true", help="also print the run's diff.patch")
    show_p.add_argument("--markdown", action="store_true",
                        help="render the run as a Markdown document (header, one section per "
                             "turn, collapsible tool results) instead of the JSON dump")
    show_p.add_argument("--out", default=None, metavar="FILE",
                        help="with --markdown, write the document to FILE instead of stdout")

    export_p = runs_sub.add_parser("export", help="re-run the export flow for a run")
    export_p.add_argument("slug")
    export_p.add_argument("--max-patch-mb", type=int, default=10)
    export_p.add_argument("--keep-volume", action="store_true", default=False)
    export_p.add_argument("--max-worktree-mb", type=int, default=DEFAULT_MAX_WORKTREE_MB)
    export_p.add_argument("--max-worktree-files", type=int, default=DEFAULT_MAX_WORKTREE_FILES)

    clean_p = runs_sub.add_parser("clean", help="remove a run's container/volume/worktree/run dir")
    clean_p.add_argument("slug", nargs="?", default=None)
    clean_p.add_argument("--all", action="store_true", default=False)
    clean_p.add_argument("--keep-transcript", action="store_true", default=False)
    clean_p.add_argument("--force", action="store_true", default=False)

    end_p = runs_sub.add_parser(
        "end", help="close a run that is recorded as running although its process is gone; deletes nothing")
    end_p.add_argument("slug", nargs="?", default=None, help="the run to close")
    end_p.add_argument("--all", action="store_true", default=False,
                       help="close every such run; skips a run whose process is alive")

    review_p = runs_sub.add_parser("review-start", help="start timing review of a finished run")
    review_p.add_argument("slug")
    verdict_p = runs_sub.add_parser("verdict", help="record accept/reject/cleanup and stop a review timer")
    verdict_p.add_argument("slug")
    verdict_p.add_argument("verdict", choices=["accept", "reject", "cleanup"])
    verdict_p.add_argument("--note", default=None)
    verdict_p.add_argument("--review-seconds", type=float, default=None,
                           help="explicit review duration; overrides the review-start timer")
    note_p = runs_sub.add_parser("note", help="record a note on a run without a verdict")
    note_p.add_argument("slug")
    note_p.add_argument("text", help="the note, at most 2,000 characters; replaces an earlier note")

    snapshot_p = runs_sub.add_parser(
        "snapshot", help="commit the run worktree's current content onto its branch")
    snapshot_p.add_argument("slug")


def _add_bench_parsers(sub) -> None:
    """`dirtywork bench ...` (spec SP3 section 5). --provider/--base-url are
    passed straight through to `dirtywork run`; leaving them unset means `run`'s
    own defaults apply, and a per-model override uses the
    `model[@provider][=base_url]` spec syntax."""
    bench_p = sub.add_parser("bench", help="benchmark models against the fixture tasks")
    bench_p.add_argument("--models", default=None,
                         help="comma-separated model[@provider][=base_url] specs")
    bench_p.add_argument("--provider", default=None, help="default provider for every model")
    bench_p.add_argument("--base-url", default=None, help="default base URL for every model")
    bench_p.add_argument("--repeats", type=_positive_int, default=1)
    bench_p.add_argument("--tasks", default=None,
                         help="comma-separated fixture names (default: all of bench/repos)")
    bench_p.add_argument("--out", default=None,
                         help="results JSONL path (default: ~/.dirtywork/bench/<stamp>.jsonl)")
    bench_p.add_argument("--max-turns", type=_positive_int, default=40)
    bench_p.add_argument("--timeout", type=_positive_int, default=1800)

    bench_sub = bench_p.add_subparsers(dest="bench_cmd")
    summarize_p = bench_sub.add_parser("summarize", help="summarize a bench results file")
    summarize_p.add_argument("file")
    summarize_p.add_argument("--compare", default=None, metavar="FILE",
                             help="second results file: print two paired 'A -> B (delta)' "
                                  "tables instead of the usual summary -- the per-(model, task) "
                                  "table and the paired per-model summary")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dirtywork",
        description="Driving it from an agent? `dirtywork init` installs the orchestrator skill (Claude Code by default; --agent for Codex, Gemini CLI, Cursor, Copilot, Grok Build); "
                    "`dirtywork contract` prints the reference.")
    parser.add_argument("--version", action="version", version=f"dirtywork {__version__}")
    sub = parser.add_subparsers(dest="cmd", required=True)
    run_p = sub.add_parser("run", help="run one task in an isolated worktree")
    _add_run_command(run_p)
    batch_p = sub.add_parser("batch", help="run several briefs at once and report on them together")
    _add_batch_command(batch_p)
    resume_p = sub.add_parser("resume", help="continue an earlier run on its worktree")
    resume_p.add_argument("run", help="run slug (under ~/.dirtywork/runs) or a run directory path")
    resume_p.add_argument("--feedback", default=None, metavar="TEXT",
                          help="reviewer instructions for this resume; the resumed task tells "
                               "the worker to inspect the earlier work and apply exactly this "
                               "and nothing else. Required to resume a 'completed' run")
    resume_p.add_argument("--feedback-file", default=None, metavar="PATH",
                          help=f"read --feedback from a UTF-8 file instead (max {MAX_TEXT_CHARS} chars)")
    _add_run_flags(resume_p, resume=True)
    _add_runs_parsers(sub)
    _add_bench_parsers(sub)
    dashboard_p = sub.add_parser("dashboard", help="view live run activity and outcomes in a local dashboard")
    dashboard_p.add_argument("--port", type=int, default=8765,
                             help="loopback port (default: 8765; 0 selects an available port)")
    dashboard_p.add_argument("--runs-dir", type=Path, default=None,
                             help="run records directory (default: ~/.dirtywork/runs)")
    dashboard_p.add_argument("--open", action="store_true", help="open the dashboard in your browser")
    contract_p = sub.add_parser("contract", help="print the machine contract (the operator reference) to stdout")
    init_p = sub.add_parser("init", help="install the skill that teaches an orchestrating agent to drive dirtywork (Claude Code by default; --agent for Codex, Gemini CLI, Cursor, Copilot, Grok Build)")
    init_p.add_argument("--agent", choices=AGENTS, default="claude",
                        help="whose skills directory to write: claude -> .claude/skills (default); codex, gemini, cursor, copilot, grok -> .agents/skills")
    init_p.add_argument("--repo", type=Path, default=None,
                        help="also write the skill into this project (<PATH>/<agent dir>/skills/dirtywork/SKILL.md)")
    init_p.add_argument("--no-user", action="store_true", default=False,
                        help="do not write the home copy (~/<agent dir>/skills/dirtywork/SKILL.md)")
    init_p.add_argument("--force", action="store_true", default=False,
                        help="overwrite a locally modified copy")
    init_p.add_argument("--stdout", action="store_true", default=False,
                        help="print the rendered skill to stdout instead of writing files")
    return parser


def _parse_args(argv):
    return _build_parser().parse_args(argv)


class _TolerantStream:
    """A pass-through for a text stream whose writes never fail the run. If the
    stream can no longer be written (the launcher closed its pipe, the terminal
    hung up, the stream is closed) or is absent (the standard stream is None
    when its fd was closed at start), the text is dropped and the run goes on.
    Everything else (isatty, fileno, encoding) is the inner stream's."""

    def __init__(self, inner):
        self._inner = inner

    def write(self, text):
        if self._inner is not None:
            try:
                self._inner.write(text)
            except (OSError, ValueError):
                pass
        return len(text)

    def flush(self):
        if self._inner is not None:
            try:
                self._inner.flush()
            except (OSError, ValueError):
                pass

    def __getattr__(self, name):
        return getattr(self._inner, name)


class _StdoutTee(_TolerantStream):
    """_TolerantStream for sys.stdout that also keeps what was written, so
    --result-file can hold exactly the text this invocation printed: that is
    the case the file exists for when stdout is gone."""

    def __init__(self, inner):
        super().__init__(inner)
        self._parts = []

    def write(self, text):
        self._parts.append(text)
        return super().write(text)

    def text(self) -> str:
        return "".join(self._parts)


def _write_result_file(path: Path, exit_code: int, stdout_text: str) -> None:
    """--result-file (issue #211). Best effort: by now the run has ended and
    printed its JSON, so a file that cannot be written must not change the
    exit code. The launcher then falls back to the process's own exit status."""
    try:
        write_json_atomic(path, {"exit_code": exit_code, "stdout": stdout_text})
    except OSError as e:
        _err(f"cannot write --result-file {path}: {e}")


def _with_result_file(args) -> int:
    """Run `run`/`resume`; with --result-file, tee stdout and write the file
    when the command returns. The ONE place the result file is written: every
    return of _run_or_resume (exit 0, 1 and the preflight 2) passes through
    here, and no emit site knows the file exists. sys.stdout is looked up at
    call time, so this works under run_once's redirect too."""
    if args.result_file is None:
        return _run_or_resume(args)
    tee = _StdoutTee(sys.stdout)
    with contextlib.redirect_stdout(tee):
        code = _run_or_resume(args)
    _write_result_file(args.result_file, code, tee.text())
    return code


def run_once(argv: list) -> dict:
    """Run one dirtywork invocation in-process and return its stdout JSON.
    Relies on the machine contract -- exactly one JSON object on stdout after
    preflight -- so `dirtywork bench` can drive many runs without paying for a
    subprocess (and a fresh interpreter) per run. stderr is captured too, so a
    preflight refusal shows up in the raised error rather than vanishing."""
    out_buf, err_buf = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out_buf), contextlib.redirect_stderr(err_buf):
        try:
            rc = main(argv)
        except SystemExit as e:
            # argparse calls sys.exit() on a bad flag (e.g. an invalid --provider
            # choice). SystemExit is a BaseException, not an Exception, so left
            # uncaught it would escape run_one_bench_case's `except Exception` and
            # abort the whole bench sweep instead of recording one bench_error row.
            raise RuntimeError(f"dirtywork exited via SystemExit({e.code}): "
                               f"{err_buf.getvalue().strip()}") from None
    # Issue #211: the run consumed a SIGTERM or SIGHUP to end cleanly. This
    # caller is `dirtywork bench`, which that signal must still stop: send it
    # again now that the case has cleaned up and the old handlers are back.
    cancel.redeliver_received()
    text = out_buf.getvalue()
    if not text.strip():
        raise RuntimeError(f"dirtywork produced no stdout JSON (exit {rc}): "
                           f"{err_buf.getvalue().strip()}")
    return json.loads(text)


def main(argv: list | None = None) -> int:
    args = _parse_args(argv)
    if args.cmd == "dashboard":
        from . import dashboard
        return dashboard.dispatch(args)
    if args.cmd in ("contract", "init"):
        from . import contract as contract_mod
        return contract_mod.dispatch(args)
    if args.cmd == "runs":
        from . import runs as runs_mod
        return runs_mod.dispatch(args)
    if args.cmd == "bench":
        from . import bench as bench_mod
        return bench_mod.dispatch(args)
    # A run survives SIGHUP (issue #211), so on a terminal that is gone every
    # stderr write raises: for the whole of run, resume and batch the stream is tolerant.
    with contextlib.redirect_stderr(_TolerantStream(sys.stderr)):
        try:
            with cancel.signals_cancel_run():
                if args.cmd == "batch":
                    try:
                        from . import batch
                        return batch.dispatch(args)
                    except KeyboardInterrupt as e:   # a signal that ended the checks or set up
                        return getattr(e, "exit_code", 130)
                return _with_result_file(args)
        except cancel.RunCancelled as e:
            # Last resort: the signal landed in one of the few-instruction windows
            # no phase owns, or the second Ctrl-C came while the gate was closing.
            # Never let it out of main() as a traceback.
            return e.exit_code


def _preflight(args, repo: Path) -> tuple:
    """The checks that create nothing, in order: system, repo, allow-commit, model server, model,
    context window. Returns (client, context_window, window_source)."""
    _check_system(args, repo)
    try:
        preflight_repo(repo)
    except WorkspaceError as e:
        raise _refusal(str(e))      # on a resume the path comes from run.json
    _resolve_allow_commit(args, repo)
    client = _preflight_llm(args)
    context_window, window_source = _resolve_context_window(args, client)
    return client, context_window, window_source


def _run_or_resume(args) -> int:
    """The body of `run` and `resume`: preflight (exit 2), then _execute."""
    try:
        cancel.release()        # handlers were installed held; from here a cancel raises
        prior = None
        if args.cmd == "resume":
            prior = _load_resume_target(args)
        else:
            _load_task(args)
        repo = Path(prior["repo"]) if prior else args.repo
        repo = repo.expanduser().resolve()
        client, context_window, window_source = _preflight(args, repo)
        ctx = (_workspace_resume(args, prior, context_window, window_source) if prior
               else _workspace_new(args, repo, context_window, window_source))
    except (PreflightFailure, WorkspaceError) as e:
        cancel.hold()
        _err(str(e))
        return 2
    except cancel.RunCancelled as e:
        # Before a slug exists: nothing was created and nothing is printed.
        return e.exit_code
    _warn_task_size(ctx)
    return _execute(ctx, args, client)


if __name__ == "__main__":
    sys.exit(main())
