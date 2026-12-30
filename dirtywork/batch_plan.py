"""The first step of `dirtywork batch` (issue #110): read and check everything, and say which
runs to start. It creates nothing. The checks are those of `run`, called in __main__."""
from __future__ import annotations

import argparse
import itertools
import secrets
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from . import rundir, workspace
from .briefs import Brief, BriefError, read_briefs
from .termtext import safe_line

TASK_FILE = "task.md"
# The flags of `run` that a brief may set. A briefs file can come from someone else, so a brief
# says what to do and how long to try, and the command line says where the work goes and what
# protects the machine. A new flag is closed to a brief until it is added here. base_url and
# provider say where the code and the API key from the environment are sent.
BRIEF_KEYS = (
    "model", "reasoning_effort", "temperature", "context_window", "max_tokens", "branch_from",
    "max_turns", "timeout", "stall_turns", "stuck_repeats", "verify", "verify_rounds",
    "verify_timeout")
# The flags that batch fills in for each brief.
PER_BRIEF_FLAGS = ("repo", "branch_from", "model", "batch", "task_file", "run_info_file",
                   "result_file")


class Refused(Exception):
    """The batch cannot start. `problems` are the messages, one per `error:` line."""

    def __init__(self, *problems: str):
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Job:
    number: int
    task: str
    model: str
    argv: list[str]     # ["run", ...], with all but the files of the launch


@dataclass(frozen=True)
class Plan:
    name: str
    repo: Path
    folder: Path            # does not exist yet
    jobs: list[Job]
    snapshots: list[str]    # "@<slug>" start points whose worktree holds unsaved work

    def job_folder(self, number: int) -> Path:
        return _job_folder(self.folder, number)


def _job_folder(folder: Path, number: int) -> Path:
    return folder / str(number)


def prepare(args) -> Plan:
    """Everything that can refuse a batch, in the order of `run`. Raises Refused."""
    try:
        return _prepare(args)
    except OSError as e:      # no process left for git, for example
        raise Refused(safe_line(str(e)))


def _prepare(args) -> Plan:
    from . import __main__ as cli     # lazy: __main__ imports batch
    flags = cli.run_flags()
    try:
        briefs, problems = read_briefs(args.files, set(BRIEF_KEYS), set(flags))
    except BriefError as e:
        raise Refused(safe_line(str(e)))
    name = args.name or f"{datetime.now():%Y%m%d-%H%M%S}-{secrets.token_hex(3)}"
    # What stops the whole batch is listed beside the problems of the briefs, not in their place.
    batch_problems = []
    if rundir.batch_name_taken(name):
        batch_problems.append(f"a batch named '{name}' already exists; pick another --name")
    repo = args.repo.expanduser().resolve()
    usable = True
    try:
        workspace.preflight_repo(repo)
    except workspace.WorkspaceError as e:
        usable = False
        batch_problems.append(safe_line(str(e)))
    problems = [(number, safe_line(text)) for number, text in problems]
    folder = rundir.BATCHES_DIR / name
    checks = _Checks(cli, args, flags, repo, name, folder)
    jobs = []
    for brief in briefs:
        try:
            jobs.append(checks.job(brief, usable))
        except (ValueError, OSError) as e:
            problems.append((brief.number, safe_line(str(e))))
        except cli.PreflightFailure as e:     # already safe, and it may hold a hint line
            problems.append((brief.number, str(e)))
    if batch_problems or problems:
        raise Refused(*batch_problems, *_problem_lines(problems))
    if args.sandbox == "docker":
        try:
            cli._docker_preflight_or_fail(repo, args.image)
        except cli.PreflightFailure as e:
            raise Refused(str(e))
    return Plan(name, repo, folder, jobs, checks.snapshots)


class _Checks:
    """The checks of one brief. What several briefs share is asked once."""

    def __init__(self, cli, args, flags: dict, repo: Path, name: str, folder: Path):
        self.cli, self.args, self.flags = cli, args, flags
        self.repo, self.name, self.folder = repo, name, folder
        self.snapshots = []       # found on the way: the start points to snapshot at set up
        # For the briefs that name no model, in turn.
        self.models = itertools.cycle(args.model or [cli.DEFAULT_MODEL])
        self.batch_values = {
            dest: getattr(args, dest) for dest, action in flags.items()
            if dest not in PER_BRIEF_FLAGS and getattr(args, dest) != action.default}
        self.asked = {}

    def job(self, brief: Brief, usable_repo: bool) -> Job | None:
        """ValueError or PreflightFailure with the first problem of the brief. Without a usable
        repository only its flags are checked, and there is no job."""
        # Without a sandbox the command goes to the host's shell, past the firewall.
        if "verify" in brief.flags and self.args.sandbox == "none":
            raise ValueError("'verify' cannot be set by a brief with --sandbox none")
        model = brief.flags["model"] if "model" in brief.flags else next(self.models)
        argv = self._command_line(brief, model)
        parsed = self.cli.parse_run(argv[1:])
        if not usable_repo:
            return None
        server = (parsed.model, parsed.context_window, parsed.max_tokens)
        self._once(server, lambda: self.cli._preflight(parsed, self.repo))
        ref = brief.flags.get("branch_from", self.args.branch_from)
        start = self._once(("start", ref), lambda: self._start_point(ref))
        return Job(brief.number, brief.task, model, [*argv, f"--branch-from={start}"])

    def _command_line(self, brief: Brief, model: str) -> list[str]:
        """The `run` of one brief, but for its start point."""
        values = {**self.batch_values, **brief.flags}
        values.pop("branch_from", None)
        values.update(repo=self.repo, model=model, batch=self.name,
                      task_file=_job_folder(self.folder, brief.number) / TASK_FILE)
        return ["run", *(_flag(self.flags[dest], value) for dest, value in values.items())]

    def _once(self, key, check):
        """What `check` gave the first time it was asked for `key`, also when it refused."""
        if key not in self.asked:
            try:
                self.asked[key] = (check(), None)
            except self.cli.PreflightFailure as e:
                self.asked[key] = (None, e)
        value, refusal = self.asked[key]
        if refusal is not None:
            raise refusal
        return value

    def _start_point(self, ref: str | None) -> str:
        """The --branch-from that the runs get: the commit that `ref` names now, so that all start
        at the same one, or `@<slug>` itself, so that a run records where it came from."""
        branch, slug, dirty = self.cli._check_branch_from(argparse.Namespace(branch_from=ref))
        commit = workspace.resolve_commit(self.repo, branch or "HEAD")
        if commit is None:
            raise self.cli._refusal(f"--branch-from '{ref}' names no commit")
        if slug is None:
            return commit
        if dirty is not None:
            self.snapshots.append(ref)
        return ref


def _flag(action: argparse.Action, value) -> str:
    """One flag as one argument, so that a value that starts with a dash stays a value."""
    option = action.option_strings[0]
    return option if action.nargs == 0 else f"{option}={value}"


def _problem_lines(problems: list) -> list[str]:
    """One line for each different problem, with the numbers of the briefs that have it."""
    numbers = {}
    for number, text in sorted(problems):
        numbers.setdefault(text, []).append(number)
    return [f"brief{'s' if len(found) > 1 else ''} {', '.join(map(str, found))}: {text}"
            for text, found in numbers.items()]
