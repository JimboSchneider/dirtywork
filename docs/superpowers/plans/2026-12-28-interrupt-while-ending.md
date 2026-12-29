# A Ctrl-C at the very end of a run, and `runs end`: plan

> Built on 2026-12-28 by dirtywork 0.14.1 with a local worker, one brief per run. Design: `docs/superpowers/specs/2026-12-28-interrupt-while-ending-design.md`. Ledger: `docs/superpowers/bench/2026-12-28-interrupt-while-ending-ledger.md`.

**Goal:** a run's end is in `run.json` before its container and volume are removed, so a Ctrl-C there costs nothing but one line. A new command, `dirtywork runs end`, closes runs whose process is gone.

**Where the rules live:**

- `cancel.py` decides who may raise on a Ctrl-C. From `hold_interrupts()` on it is counted, not raised.
- `_finish_run` in `__main__.py` is the one way every run ends: record, clean up, print.
- `resume.py` holds what is said about a volume that may be left.
- `review.py` says which status a recorded end means (`final_status`), what a dead run becomes (`closed_status`) and whether its process is alive (`process_state`).

**Decisions:**

1. The hold begins at the end of the export, because Python can raise KeyboardInterrupt between any two bytecodes, also inside an `except` block. It covers file writes and a git rollback, never a Docker call, which can hang.
2. The first Ctrl-C since the hold stops the clean-up. The second ends the command with 130. The line about the volume is printed in both cases.
3. A launcher that watches `run.json` can now see a run's end while the process still cleans up. The machine contract says to wait for the process or the result file.
4. `runs end` changes the status, the end time and a missing export status, nothing else. It asks whether an export or a clean of the run is at work, but does not wait for it.
5. `ended` becomes the time of the last transcript entry, not the present: a later time would make the run look like the last one that came into a shared worktree.
6. Exit codes of `runs end`: 0 when every run whose process is gone was closed, 2 when one could not be closed. A run that still works is skipped with `--all`.

**Added during the build:** a Ctrl-C also ends the export of a run that has failed, where it was a traceback before. The timers that limit the export's steps no longer keep a finished command waiting for up to 300 seconds after an error; that fault is older than this change and has its own commit.

**Left for later:** `runs end` and `runs clean` of the same run at the same moment can bring a removed run's record back (the guide warns). `runs list` and `runs clean` still end in a traceback when a `run.json` holds a field of the wrong type.

## The worker briefs, word for word

Each brief is the task text of one run. They build on each other in this order, and the full suite passes after each.

### Brief C01: feat(signals): a Ctrl-C can be counted while a run's end is recorded

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C01 of 22. This brief: the signal gate can count a Ctrl-C while a run's end is recorded: after that the first one stops the clean-up and the second one ends the command; no command uses this yet.

Touch ONLY these files: `dirtywork/cancel.py`, `dirtywork/procs.py`, `tests/test_cancel.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/cancel.py`, not `/work/dirtywork/cancel.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 14-16 at the base.

OLD:
`````text
in-process. A signal that arrives ignored (as under nohup) stays ignored.

The run consumes the signal. A caller that runs main() in-process and has its
`````

NEW:
`````text
in-process. A signal that arrives ignored (as under nohup) stays ignored.

Ctrl-C (SIGINT) goes through the gate too, by a rule of its own. While the run
works it raises KeyboardInterrupt, as without a gate. From hold_interrupts() on,
when the export has finished and the run's end is being recorded, it is only
counted. Once the end is recorded the first one stops the clean-up
(first_interrupt_raises) and the second one ends the command
(release_second_interrupt), as RunCancelled with exit code 130.

The run consumes the signal. A caller that runs main() in-process and has its
`````

## PAIR 2
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 43-45 at the base; the nearest definition above the change is `__init__` (line 40).

OLD:
`````text
        self.first = None       # the first signal this gate received at all

    def on_signal(self, signum, frame):
`````

NEW:
`````text
        self.first = None       # the first signal this gate received at all
        self.interrupts = None  # Ctrl-C's counted since hold_interrupts(); None before it
        self.first_raises = False
        self.first_raised = False   # the first is raised once, however often the block is entered
        self.second_raises = False

    def on_signal(self, signum, frame):
`````

## PAIR 3
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 52-55 at the base; the nearest definition above the change is `on_signal` (line 45).

OLD:
`````text
        self.held = True
        raise RunCancelled(signum)

    def take(self):
`````

NEW:
`````text
        self.held = True
        raise RunCancelled(signum)

    def on_interrupt(self, signum, frame):
        if self.interrupts is None:
            signal.default_int_handler(signum, frame)   # raises KeyboardInterrupt
        self.interrupts += 1
        self.raise_due_interrupt()

    def raise_due_interrupt(self):
        """Raise what the counted Ctrl-C's are due, each at most once."""
        if self.interrupts >= 2 and self.second_raises:
            self.first_raised, self.second_raises = True, False
            if self.first is None:
                self.first = signal.SIGINT      # for redeliver_received(): bench must stop too
            raise RunCancelled(signal.SIGINT)
        if self.interrupts >= 1 and self.first_raises and not self.first_raised:
            self.first_raised = True
            raise KeyboardInterrupt

    def close(self):
        """Nothing raises any more: the handlers are about to be put back."""
        self.held = True
        self.interrupts = self.interrupts or 0
        self.first_raises = self.second_raises = False

    def take(self):
`````

## PAIR 4
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 98-101 at the base; the nearest definition above the change is `release` (line 85).

OLD:
`````text
        raise RunCancelled(signum)


def redeliver_received() -> None:
`````

NEW:
`````text
        raise RunCancelled(signum)


def hold_interrupts() -> None:
    """From now on a Ctrl-C is counted, not raised; inside first_interrupt_raises() too."""
    gate = _gate()
    if gate is not None:
        if gate.interrupts is None:
            gate.interrupts = 0
        gate.first_raises = False


def release_second_interrupt() -> None:
    """From now on the second Ctrl-C since hold_interrupts() raises
    RunCancelled, here if it has already come. For after the record of the
    run's end, and where a volume that may be left still gets named."""
    gate = _gate()
    if gate is not None and gate.interrupts is not None:
        gate.second_raises = True
        gate.raise_due_interrupt()


@contextmanager
def first_interrupt_raises():
    """Inside this block the first Ctrl-C since hold_interrupts() raises
    KeyboardInterrupt, on entry if it has already come."""
    gate = _gate()
    if gate is None or gate.interrupts is None:
        yield                   # no held interrupts: a Ctrl-C raises as always
        return
    gate.first_raises = True
    try:
        gate.raise_due_interrupt()
        yield
    finally:
        gate.first_raises = False


def redeliver_received() -> None:
`````

## PAIR 5
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 129-130 at the base; the nearest definition above the change is `signals_cancel_run` (line 114).

OLD:
`````text
            previous[signum] = signal.signal(signum, gate.on_signal)
        yield
`````

NEW:
`````text
            previous[signum] = signal.signal(signum, gate.on_signal)
        if signal.getsignal(signal.SIGINT) is signal.default_int_handler:
            previous[signal.SIGINT] = signal.signal(signal.SIGINT, gate.on_interrupt)
        yield
`````

## PAIR 6
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 131-133 at the base; the nearest definition above the change is `signals_cancel_run` (line 114).

OLD:
`````text
    finally:
        gate.held = True
        for signum, handler in previous.items():
`````

NEW:
`````text
    finally:
        gate.close()
        for signum, handler in previous.items():
`````

## PAIR 7
FILE: dirtywork/procs.py
KIND: edit_file
old is lines 191-194 at the base; the nearest definition above the change is `run_capped` (line 181).

OLD:
`````text
    # in its own session or job, would outlive the run. Hold it across the
    # handoff; it is raised inside the try, where the tree is killed. A
    # Ctrl-C does not go through the gate, so it is not held here.
    reopen = cancel.hold()
`````

NEW:
`````text
    # in its own session or job, would outlive the run. Hold it across the
    # handoff; it is raised inside the try, where the tree is killed.
    # hold() does not hold a Ctrl-C.
    reopen = cancel.hold()
`````

## PAIR 8
FILE: tests/test_cancel.py
KIND: edit_file
old is line 265 at the base; the nearest definition above the change is `signal_then_restore` (line 253).

OLD:
`````text
    assert sentinel.seen == [signal.SIGTERM]            # the first of the two, handed on
`````

NEW:
`````text
    assert sentinel.seen == [signal.SIGTERM]            # the first of the two, handed on


# ---- Ctrl-C (SIGINT): raised as always until the run's end is being recorded ----

@pytest.fixture
def ctrl_c():
    """Send SIGINT, with Python's own handler installed for the test (a
    background start or a test runner may have SIGINT ignored)."""
    previous = signal.signal(signal.SIGINT, signal.default_int_handler)
    yield lambda *_args, **_kwargs: signal.raise_signal(signal.SIGINT)
    signal.signal(signal.SIGINT, previous)


@no_escape
def test_ctrl_c_raises_as_always_before_the_hold(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        for _ in range(2):
            with pytest.raises(KeyboardInterrupt) as caught:
                ctrl_c()
            assert not isinstance(caught.value, cancel.RunCancelled)


@no_escape
def test_held_ctrl_c_is_counted_then_raised_in_the_block(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        ctrl_c()
        with pytest.raises(KeyboardInterrupt):
            with cancel.first_interrupt_raises():
                raise AssertionError("the block ran")


@no_escape
def test_the_first_raises_once_and_only_inside_the_block(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        with pytest.raises(KeyboardInterrupt):
            with cancel.first_interrupt_raises():
                ctrl_c()
        cancel.hold_interrupts()                # a second call keeps the count
        with cancel.first_interrupt_raises():
            pass
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        with cancel.first_interrupt_raises():
            pass
        ctrl_c()


@no_escape
def test_a_hold_inside_the_block_ends_it(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        with cancel.first_interrupt_raises():
            cancel.hold_interrupts()
            ctrl_c()


@no_escape
def test_the_second_ends_the_command(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        cancel.release_second_interrupt()
        ctrl_c()
        with pytest.raises(cancel.RunCancelled) as caught:
            ctrl_c()
        assert caught.value.exit_code == 130
        ctrl_c()


@no_escape
def test_two_held_ctrl_c_raise_at_the_release(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        ctrl_c()
        ctrl_c()
        with pytest.raises(cancel.RunCancelled):
            cancel.release_second_interrupt()
`````

## PAIR 9
FILE: tests/test_cancel.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
        with pytest.raises(cancel.RunCancelled):
            cancel.release_second_interrupt()
`````

NEW:
`````text
        with pytest.raises(cancel.RunCancelled):
            cancel.release_second_interrupt()


@no_escape
def test_the_second_wins_while_the_first_unwinds(sentinel, ctrl_c):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        cancel.release_second_interrupt()
        with pytest.raises(cancel.RunCancelled):
            with cancel.first_interrupt_raises():
                try:
                    ctrl_c()
                finally:
                    ctrl_c()


@no_escape
def test_a_ctrl_c_while_the_handlers_are_put_back_is_ignored(sentinel, ctrl_c, monkeypatch):
    real = signal.signal

    def restoring(signum, handler):
        if handler is sentinel or handler is signal.default_int_handler:
            signal.raise_signal(signal.SIGINT)
        return real(signum, handler)

    with cancel.signals_cancel_run():
        monkeypatch.setattr(signal, "signal", restoring)
    monkeypatch.undo()
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel


@pytest.mark.parametrize("handler", [signal.SIG_IGN, lambda *_: None], ids=["ignored", "foreign"])
@no_escape
def test_a_foreign_or_ignored_sigint_handler_is_left_alone(sentinel, ctrl_c, handler):
    signal.signal(signal.SIGINT, handler)       # ctrl_c puts the old one back
    with cancel.signals_cancel_run():
        assert signal.getsignal(signal.SIGINT) is handler
    assert signal.getsignal(signal.SIGINT) is handler


@pytest.mark.parametrize("presses", [1, 2])
@no_escape
def test_redeliver_hands_on_only_a_second_ctrl_c(sentinel, ctrl_c, presses):
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        cancel.release_second_interrupt()
        ctrl_c()
        if presses == 2:
            with pytest.raises(cancel.RunCancelled):
                ctrl_c()
    seen = []
    signal.signal(signal.SIGINT, lambda signum, frame: seen.append(signum))
    cancel.redeliver_received()
    assert seen == ([signal.SIGINT] if presses == 2 else [])


@no_escape
def test_interrupt_functions_do_nothing_off_the_main_thread(sentinel, ctrl_c):
    errors = []

    def use():
        try:
            cancel.hold_interrupts()
            cancel.release_second_interrupt()
            with cancel.first_interrupt_raises():
                pass
        except BaseException as e:
            errors.append(e)

    with cancel.signals_cancel_run():
        thread = threading.Thread(target=use)
        thread.start()
        thread.join()
        with pytest.raises(KeyboardInterrupt):  # the main thread's gate holds nothing
            ctrl_c()
    assert errors == []
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_cancel.py` (expect `30 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C02: refactor(review): the rule for a run's final status moves to review.py

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C02 of 22. Brief C01 is already in this tree. This brief: the rule for a run's final status moves from `__main__.py` to `review.py` and becomes `final_status(status, extra)`; what it decides does not change.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `dirtywork/sandbox/__init__.py`, `tests/test_docker_sandbox.py`, `tests/test_main.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the section sign (§), which is not ASCII; copy it as that same character. A few lines hold the long dash (—), which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
6 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 31-32 at the base.

OLD:
`````text
from .providers import DEFAULT_BASE_URLS, PROVIDER_NAMES, get_provider
from .rundir import (RUNS_DIR, RunDirError, create_run_dir, ensure_runs_dir,
`````

NEW:
`````text
from .providers import DEFAULT_BASE_URLS, PROVIDER_NAMES, get_provider
from .review import final_status
from .rundir import (RUNS_DIR, RunDirError, create_run_dir, ensure_runs_dir,
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 660-708 at the base; the nearest definition above the change is `_contract_fields` (line 640). NEW is 45 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    return fields


def _final_status(result) -> str:
    """Spec: an export failure must be visible in the final status even
    though it is not one of Runner's own terminal states. `finalize_error`
    (Runner.finish() catching an exception out of `finalize()`) and an
    export_status the sandbox itself reported as failed both mean the
    worker's changes never safely reached the host — either way the run did
    not deliver what its own status claims. However, export_failed should
    only replace 'completed'; other statuses (budget_exceeded, timeout, etc.)
    are the actual cause of the run ending and should be preserved.

    A `watchdog_violation` (Fix item 1: a disk-floor or fail-closed kill
    that fired after the model's last tool call, with no bash call left to
    surface it via BudgetExceeded) is checked before export_status and
    takes precedence over it — the budget breach is the actual cause of the
    run ending, same as a BudgetExceeded raised mid-run already is; an
    export failure downstream of that kill is a secondary symptom. Same
    only-replaces-'completed' rule applies.

    D1: `watchdog_violation_kind` (RunArtifacts.watchdog_violation_kind,
    threaded through by DockerSandbox.finalize()) picks which status the
    violation maps to -- "sandbox_error" for a watchdog-thread sample()
    failure (spec §6's second-failure case), "budget_exceeded" (the
    default kind, "budget") for every other watchdog kill."""
    extra = result.extra or {}
    if extra.get("finalize_error"):
        # Only replace completed with export_failed; keep other statuses as-is
        if result.status == "completed":
            return "export_failed"
        # For non-completed statuses, keep the original status
        return result.status
    if extra.get("watchdog_violation"):
        if result.status == "completed":
            mapped = "sandbox_error" if extra.get("watchdog_violation_kind") == "sandbox_error" else "budget_exceeded"
            return mapped
        return result.status
    export_status = extra.get("export_status", "")
    if isinstance(export_status, str) and export_status.startswith("export_failed"):
        # Only replace completed with export_failed; keep other statuses as-is
        if result.status == "completed":
            return "export_failed"
        # For non-completed statuses, keep the original status
        return result.status
    return result.status


def _roll_back_worktree(ctx: RunContext) -> None:
`````

NEW:
`````text
    return fields


def _roll_back_worktree(ctx: RunContext) -> None:
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1091-1093 at the base; the nearest definition above the change is `finalize` (line 996).

OLD:
`````text
    extra = result.extra or {}
    final_status = _final_status(result)
    finalize_error = extra.get("finalize_error")
`````

NEW:
`````text
    extra = result.extra or {}
    status = final_status(result.status, extra)
    finalize_error = extra.get("finalize_error")
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1096-1098 at the base; the nearest definition above the change is `finalize` (line 996).

OLD:
`````text
        run_dir,
        status=final_status,
        diff_stat=extra.get("diff_stat"),
`````

NEW:
`````text
        run_dir,
        status=status,
        diff_stat=extra.get("diff_stat"),
`````

## PAIR 5
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1114-1116 at the base; the nearest definition above the change is `finalize` (line 996).

OLD:
`````text
    print(json.dumps(_emit_result(
        status=final_status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=result.turns, usage=result.usage, final_message=result.final_message,
`````

NEW:
`````text
    print(json.dumps(_emit_result(
        status=status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=result.turns, usage=result.usage, final_message=result.final_message,
`````

## PAIR 6
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1128-1129 at the base; the nearest definition above the change is `finalize` (line 996).

OLD:
`````text
    ), indent=2))
    return 0 if final_status == "completed" else 1
`````

NEW:
`````text
    ), indent=2))
    return 0 if status == "completed" else 1
`````

## PAIR 7
FILE: dirtywork/review.py
KIND: edit_file
old is lines 43-46 at the base; the nearest definition above the change is `_terminal_event` (line 15).

OLD:
`````text
    return end


def effective_run_status(data, end=None, *, run_dir=None):
`````

NEW:
`````text
    return end


def final_status(status, extra) -> str:
    """Spec: an export failure must be visible in the final status even
    though it is not one of Runner's own terminal states. `finalize_error`
    (Runner.finish() catching an exception out of `finalize()`) and an
    export_status the sandbox itself reported as failed both mean the
    worker's changes never safely reached the host — either way the run did
    not deliver what its own status claims. However, export_failed should
    only replace 'completed'; other statuses (budget_exceeded, timeout, etc.)
    are the actual cause of the run ending and should be preserved.

    A `watchdog_violation` (Fix item 1: a disk-floor or fail-closed kill
    that fired after the model's last tool call, with no bash call left to
    surface it via BudgetExceeded) is checked before export_status and
    takes precedence over it — the budget breach is the actual cause of the
    run ending, same as a BudgetExceeded raised mid-run already is; an
    export failure downstream of that kill is a secondary symptom. Same
    only-replaces-'completed' rule applies.

    D1: `watchdog_violation_kind` (RunArtifacts.watchdog_violation_kind,
    threaded through by DockerSandbox.finalize()) picks which status the
    violation maps to -- "sandbox_error" for a watchdog-thread sample()
    failure (spec §6's second-failure case), "budget_exceeded" (the
    default kind, "budget") for every other watchdog kill."""
    if extra.get("finalize_error"):
        # Only replace completed with export_failed; keep other statuses as-is
        if status == "completed":
            return "export_failed"
        # For non-completed statuses, keep the original status
        return status
    if extra.get("watchdog_violation"):
        if status == "completed":
            mapped = "sandbox_error" if extra.get("watchdog_violation_kind") == "sandbox_error" else "budget_exceeded"
            return mapped
        return status
    export_status = extra.get("export_status", "")
    if isinstance(export_status, str) and export_status.startswith("export_failed"):
        # Only replace completed with export_failed; keep other statuses as-is
        if status == "completed":
            return "export_failed"
        # For non-completed statuses, keep the original status
        return status
    return status


def effective_run_status(data, end=None, *, run_dir=None):
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 202-204 at the base; the nearest definition above the change is `_export_status_update` (line 202).

OLD:
`````text
def _export_status_update(data: dict, run_dir: Path, export_status: str) -> str:
    """What `status` becomes after a re-export, mirroring `__main__._final_status`:
    an export result only ever replaces a status that was ABOUT the export. A run
`````

NEW:
`````text
def _export_status_update(data: dict, run_dir: Path, export_status: str) -> str:
    """What `status` becomes after a re-export, mirroring `review.final_status`:
    an export result only ever replaces a status that was ABOUT the export. A run
`````

## PAIR 9
FILE: dirtywork/sandbox/__init__.py
KIND: edit_file
old is lines 24-26 at the base; the nearest definition above the change is `RunArtifacts` (line 16).

OLD:
`````text
    only meaningful (non-None) when watchdog_violation itself is set;
    _final_status uses it to report "sandbox_error" instead of the default
    "budget_exceeded" for a watchdog-thread sample failure."""
`````

NEW:
`````text
    only meaningful (non-None) when watchdog_violation itself is set;
    final_status uses it to report "sandbox_error" instead of the default
    "budget_exceeded" for a watchdog-thread sample failure."""
`````

## PAIR 10
FILE: tests/test_docker_sandbox.py
KIND: edit_file
old is lines 1761-1763 at the base; the nearest definition above the change is `test_finalize_reports_watchdog_violation_kind_sandbox_error` (line 1761).

OLD:
`````text
def test_finalize_reports_watchdog_violation_kind_sandbox_error(started, monkeypatch):
    # D1: finalize() must also consume the kind so _final_status can map a
    # watchdog-thread sample failure to "sandbox_error" instead of the
`````

NEW:
`````text
def test_finalize_reports_watchdog_violation_kind_sandbox_error(started, monkeypatch):
    # D1: finalize() must also consume the kind so final_status can map a
    # watchdog-thread sample failure to "sandbox_error" instead of the
`````

## PAIR 11
FILE: tests/test_main.py
KIND: edit_file
old is lines 834-836 at the base; the nearest definition above the change is `test_main_docker_export_failed_status_from_finalize_result` (line 832).

OLD:
`````text
    # (called inside Runner.finish()) returns an export_status that starts
    # with "export_failed" -- _final_status() must override the terminal
    # status to "export_failed" even though Runner itself reported
`````

NEW:
`````text
    # (called inside Runner.finish()) returns an export_status that starts
    # with "export_failed" -- final_status() must override the terminal
    # status to "export_failed" even though Runner itself reported
`````

## PAIR 12
FILE: tests/test_main.py
KIND: edit_file
old is lines 874-876 at the base; the nearest definition above the change is `test_main_docker_watchdog_violation_status_from_finalize_result` (line 870).

OLD:
`````text
    # tool call, so there was no bash call left to surface it via
    # _after_bash's BudgetExceeded raise. _final_status() must override the
    # terminal status to "budget_exceeded", not let it report "completed".
`````

NEW:
`````text
    # tool call, so there was no bash call left to surface it via
    # _after_bash's BudgetExceeded raise. final_status() must override the
    # terminal status to "budget_exceeded", not let it report "completed".
`````

## PAIR 13
FILE: tests/test_main.py
KIND: edit_file
old is lines 959-961 at the base; the nearest definition above the change is `test_main_docker_export_failed_status_from_finalize_exception` (line 957).

OLD:
`````text
    # catches it and puts finalize_error into result.extra instead of
    # export_status -- _final_status() must treat a present finalize_error
    # the same as an export_failed export_status.
`````

NEW:
`````text
    # catches it and puts finalize_error into result.extra instead of
    # export_status -- final_status() must treat a present finalize_error
    # the same as an export_failed export_status.
`````

## PAIR 14
FILE: tests/test_main.py
KIND: edit_file
old is lines 1000-1002 at the base; the nearest definition above the change is `test_main_docker_export_failed_with_budget_exceeded_status` (line 995).

OLD:
`````text
    # Runner.finish() calls finalize(), which here reports an export_failed
    # export_status. _final_status() must keep "budget_exceeded" (the actual
    # cause), not let the export failure overwrite it.
`````

NEW:
`````text
    # Runner.finish() calls finalize(), which here reports an export_failed
    # export_status. final_status() must keep "budget_exceeded" (the actual
    # cause), not let the export failure overwrite it.
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_docker_sandbox.py tests/test_main.py` (expect `341 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C03: test(run): a fake Docker for the tests of how a run ends

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C03 of 22. Briefs C01 to C02 are already in this tree. This brief: tests only: a fake Docker for the tests of how a run ends, and the first tests that use it.

Touch ONLY these files: `tests/ending_doubles.py`, `tests/test_run_ending.py`.
Use paths relative to the working directory, with no leading slash: `tests/ending_doubles.py`, not `/work/tests/ending_doubles.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files are new (`tests/ending_doubles.py`, `tests/test_run_ending.py`): write each with ONE write_file call holding the whole CONTENT of its pair, never in pieces and never with append_file.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/ending_doubles.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""A `dirtywork run` in docker mode through main(), on a fake Docker: the real
DockerSandbox with a start() that only sets names, a replaced export, and every
docker call recorded. Shared by the tests of how a run ends."""
from __future__ import annotations

from unittest.mock import MagicMock

from dirtywork.procs import Captured
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.docker import DockerSandbox
from dirtywork.sandbox.export import RunArtifacts

from .provider_doubles import patch_provider
from .test_main import _ScriptedClient, _docker_mode_scaffold, _read_only_run_json as run_json  # noqa: F401

OK = Captured(0, b"", False, False)


def exported(cfg=None, **kw):
    return RunArtifacts(export_status="ok")


def is_container_rm(argv) -> bool:
    return argv[:2] == ["rm", "-f"]


def is_volume_rm(argv) -> bool:
    return argv[:2] == ["volume", "rm"]


def docker_run(tmp_path, monkeypatch, *, at=None, export=exported, start=None):
    """(module, argv for main(), the docker calls so far). `at(argv, calls)` runs
    at each docker call and may raise, or return the reply; `start()` runs at the
    end of the sandbox's start and may raise."""
    m, repo = _docker_mode_scaffold(tmp_path, monkeypatch)
    patch_provider(monkeypatch, m, _ScriptedClient)
    calls = []

    def run(argv, **kw):
        calls.append(list(argv))
        return (at(list(argv), calls) if at else None) or OK

    class Sandbox(DockerSandbox):
        def __init__(self, cfg, **kw):
            super().__init__(cfg, run=run, popen=None, **kw)

        def start(self, worktree, repo, slug, base_commit, **kw):
            self.volume, self.container = f"dw-{slug}-work", f"dw-{slug}"
            self._worktree, self._slug, self._repo = worktree, slug, repo
            self.watchdog = MagicMock(**{"is_alive.return_value": False, "take_violation.return_value": None})
            if start:
                start()

        def bash(self, command, timeout):
            return "exit_code: 1"

    monkeypatch.setattr(m.docker_cli, "run", lambda argv, **kw: Captured(1, b"", False, False))
    monkeypatch.setattr(m, "DockerSandbox", Sandbox)
    monkeypatch.setattr(docker_mod.export, "export_run", export)
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda wt: None)
    return m, ["run", "--repo", str(repo), "some task"], calls
`````

## PAIR 2
FILE: tests/test_run_ending.py
KIND: write_file (NEW file; it does not exist at the base)

CONTENT:
`````text
"""How a run ends, whatever its path."""
from __future__ import annotations

import json

import pytest

from dirtywork.llm import LLMError
from dirtywork.runner import RunResult

from .ending_doubles import docker_run, is_volume_rm, run_json


def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")


@pytest.mark.parametrize("result", [RunResult("completed", 1, "done", {}),
                                    RunResult("max_turns", 3, "", {}), None],
                         ids=["completed", "max_turns", "failed"])
def test_run_json_and_the_result_agree(tmp_path, monkeypatch, capsys, result):
    m, argv, _ = docker_run(tmp_path, monkeypatch)
    monkeypatch.setattr(m.Runner, "run", _boom if result is None else lambda *a: result)
    m.main(argv)
    payload, data = json.loads(capsys.readouterr().out), run_json(tmp_path)
    shared = set(payload) & set(data)
    assert "status" in shared
    assert {k: payload[k] for k in shared} == {k: data[k] for k in shared}


@pytest.mark.parametrize("where", ["worker", "ending"])
def test_an_exception_that_gets_out_still_stops_the_sandbox(tmp_path, monkeypatch, capsys, where):
    def escapes(*_args, **_kwargs):
        raise SystemExit("gets out")

    m, argv, calls = docker_run(tmp_path, monkeypatch)
    monkeypatch.setattr(m.Runner, "run", escapes if where == "worker" else _boom)
    if where == "ending":
        monkeypatch.setattr(m, "_fail_run", escapes)
    with pytest.raises(SystemExit, match="gets out"):
        m.main(argv)
    data = run_json(tmp_path)
    assert calls.count(["rm", "-f", data["container"]]) == 1
    assert f"docker volume {data['volume']} kept: the export did not finish." in capsys.readouterr().err
    assert not any(map(is_volume_rm, calls))
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes each new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/ending_doubles.py', 'tests/test_run_ending.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_run_ending.py` (expect `5 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C04: fix(run): a run's end is recorded before its container and volume are removed

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C04 of 22. Briefs C01 to C03 are already in this tree. This brief: the end of a run is written to run.json before its container and volume are removed, on every path, and the JSON result is printed after that.

Touch ONLY these files: `dirtywork/__main__.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. A few lines hold the long dash (—), which is not ASCII; copy it as that same character. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 501-527 at the base; the nearest definition above the change is `_build_sandbox` (line 500). NEW is 9 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    """Start `sandbox` (from _make_sandbox), returning sandbox_info for
    Runner's run_info. A failure or an interrupt anywhere in the setup
    (start(), the watchdog thread, sandbox_info) is cleaned up here
    (best-effort stop(), so a half-created container/volume is not left
    running) before the exception propagates — callers only need to decide
    what to report, not what to tear down."""
    try:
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
    except BaseException:
        try:
            sandbox.stop()
        except Exception:
            pass
        raise
`````

NEW:
`````text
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
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 661-664 at the base; the nearest definition above the change is `_contract_fields` (line 641).

OLD:
`````text
    return fields


def _roll_back_worktree(ctx: RunContext) -> None:
`````

NEW:
`````text
    return fields


@dataclass(frozen=True)
class RunEnd:
    """How a run ended: what run.json gets before the clean-up, the one JSON
    object for stdout after it, and the `error:` line of a run that failed."""
    fields: dict
    payload: dict
    error: str | None = None


def _roll_back_worktree(ctx: RunContext) -> None:
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 673-674 at the base; the nearest definition above the change is `_fail_setup` (line 673).

OLD:
`````text
def _fail_setup(e: Exception, ctx: RunContext, *, run_dir, transcript, transcript_path) -> int:
    """A SandboxError/WorkspaceError raised while building the sandbox,
`````

NEW:
`````text
def _fail_setup(e: Exception, ctx: RunContext, *, run_dir, transcript, transcript_path) -> RunEnd:
    """A SandboxError/WorkspaceError raised while building the sandbox,
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 685-689 at the base; the nearest definition above the change is `_fail_setup` (line 673). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    _roll_back_worktree(ctx)
    _update_run_json(run_dir, status="sandbox_error", **contract)
    _err(message)
    print(json.dumps(_emit_result(
        status="sandbox_error", worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
`````

NEW:
`````text
    _roll_back_worktree(ctx)
    return RunEnd(dict(contract, status="sandbox_error"), _emit_result(
        status="sandbox_error", worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
`````

## PAIR 5
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 691-693 at the base; the nearest definition above the change is `_fail_setup` (line 673). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        resumed_from=ctx.resumed_from, provider=ctx.provider, **contract,
    ), indent=2))
    return 1
`````

NEW:
`````text
        resumed_from=ctx.resumed_from, provider=ctx.provider, **contract,
    ), error=message)
`````

## PAIR 6
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 696-698 at the base; the nearest definition above the change is `_fail_run` (line 696).

OLD:
`````text
def _fail_run(e: BaseException, ctx: RunContext, *, sandbox, sandbox_started: bool, transcript,
              run_dir: Path, transcript_path: Path, runner=None) -> int:
    """An exception the runner did not itself convert to a terminal status
`````

NEW:
`````text
def _fail_run(e: BaseException, ctx: RunContext, *, sandbox, sandbox_started: bool, transcript,
              run_dir: Path, transcript_path: Path, runner=None) -> RunEnd:
    """An exception the runner did not itself convert to a terminal status
`````

## PAIR 7
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 701-702 at the base; the nearest definition above the change is `_fail_run` (line 696).

OLD:
`````text
    real agent work sitting in the container; try to export it now. If that
    does not finish, `finally`'s sandbox.stop() keeps the docker volume.
`````

NEW:
`````text
    real agent work sitting in the container; try to export it now. If that
    does not finish, sandbox.stop() at the end of the run keeps the docker volume.
`````

## PAIR 8
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 742-747 at the base; the nearest definition above the change is `_fail_run` (line 696). NEW is 3 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
        extra_fields["export_status"] = export_status
    _update_run_json(run_dir, **run_json_fields)
    _err(message)

    print(json.dumps(_emit_result(
        status=fail_status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
`````

NEW:
`````text
        extra_fields["export_status"] = export_status
    return RunEnd(run_json_fields, _emit_result(
        status=fail_status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
`````

## PAIR 9
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 749-751 at the base; the nearest definition above the change is `_fail_run` (line 696).

OLD:
`````text
        **extra_fields,
    ), indent=2))
    return 1
`````

NEW:
`````text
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
    _update_run_json(run_dir, **end.fields)
    if end.error is not None:
        _err(end.error)
    _tear_down(sandbox, transcript)
    print(json.dumps(end.payload, indent=2))
    return 0 if end.payload["status"] == "completed" else 1
`````

## PAIR 10
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 932-933 at the base; the nearest definition above the change is `_execute` (line 907).

OLD:
`````text
    result = None
    try:
`````

NEW:
`````text
    result = None
    end = None
    try:
`````

## PAIR 11
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1011-1012 at the base; the nearest definition above the change is `finalize` (line 952).

OLD:
`````text
            print(f"dirtywork: change guard off: {result.extra['changed_reason']}", file=sys.stderr)
    except Exception as e:
`````

NEW:
`````text
            print(f"dirtywork: change guard off: {result.extra['changed_reason']}", file=sys.stderr)
        end = _end_with_result(result, ctx, run_dir=run_dir, transcript_path=transcript_path)
    except Exception as e:
`````

## PAIR 12
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1014-1020 at the base; the nearest definition above the change is `finalize` (line 952).

OLD:
`````text
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            return _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
                                transcript_path=transcript_path)
        return _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                          transcript=transcript, run_dir=run_dir,
                          transcript_path=transcript_path, runner=runner)
    except KeyboardInterrupt as e:
`````

NEW:
`````text
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            end = _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
                              transcript_path=transcript_path)
        else:
            end = _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                            transcript=transcript, run_dir=run_dir,
                            transcript_path=transcript_path, runner=runner)
    except KeyboardInterrupt as e:
`````

## PAIR 13
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1031-1085 at the base; the nearest definition above the change is `finalize` (line 952). NEW is 45 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
                _roll_back_worktree(ctx)
            return _fail_run(e, ctx=ctx, sandbox=sandbox, sandbox_started=sandbox_started,
                              transcript=transcript, run_dir=run_dir,
                              transcript_path=transcript_path, runner=runner)
    finally:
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

    extra = result.extra or {}
    status = final_status(result.status, extra)
    finalize_error = extra.get("finalize_error")

    _update_run_json(
        run_dir,
        status=status,
        diff_stat=extra.get("diff_stat"),
        export_status=extra.get("export_status", "n/a"),
        patch_path=extra.get("patch_path"),
        finalize_error=finalize_error,
        watchdog_violation=extra.get("watchdog_violation"),
        watchdog_violation_kind=extra.get("watchdog_violation_kind"),
        stuck_on=extra.get("stuck_on"),
        files_changed=extra.get("files_changed") or [],
        files_changed_truncated=bool(extra.get("files_changed_truncated")),
        last_tool_result=extra.get("last_tool_result"),
        last_assistant_text=extra.get("last_assistant_text"),
        verify=extra.get("verify"),
        turns=result.turns,
        **_contract_fields(extra, ctx),
    )

    print(json.dumps(_emit_result(
        status=status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
        run_dir=run_dir, turns=result.turns, usage=result.usage, final_message=result.final_message,
        base_commit=ctx.base_commit, finalize_error=finalize_error,
        watchdog_violation=extra.get("watchdog_violation"),
        watchdog_violation_kind=extra.get("watchdog_violation_kind"),
        stuck_on=extra.get("stuck_on"),
        files_changed=extra.get("files_changed") or [],
        files_changed_truncated=bool(extra.get("files_changed_truncated")),
        last_tool_result=extra.get("last_tool_result"),
        last_assistant_text=extra.get("last_assistant_text"),
        verify=extra.get("verify"),
        resumed_from=ctx.resumed_from, provider=ctx.provider,
        **_contract_fields(extra, ctx),
    ), indent=2))
    return 0 if status == "completed" else 1
`````

NEW:
`````text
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
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_run_ending.py tests/test_main.py` (expect `160 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of C04

~~~~~~~~text
Almost done. The other files are right. 1 edit(s) are still missing or not exact. Make exactly these, one edit_file call each, in order, with the arguments path, old_string (the OLD block) and new_string (the NEW block). Where NEW has fewer lines than OLD, the other lines go away. Copy every character as shown. Change nothing else, then run the full test suite once and finish.

## EDIT 1
path: `dirtywork/__main__.py`

OLD:
`````text
        run_json_fields["export_status"] = export_status
        extra_fields["export_status"] = export_status
    _update_run_json(run_dir, **run_json_fields)
    return RunEnd(run_json_fields, _emit_result(
        status=fail_status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
`````

NEW:
`````text
        run_json_fields["export_status"] = export_status
        extra_fields["export_status"] = export_status
    return RunEnd(run_json_fields, _emit_result(
        status=fail_status, worktree=ctx.worktree, branch=ctx.branch, transcript_path=transcript_path,
`````
~~~~~~~~

### Brief C05: test(run): the order in which a run ends

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C05 of 22. Briefs C01 to C04 are already in this tree. This brief: tests only: the order in which a run ends, also for a failed run and for a setup failure.

Touch ONLY these files: `tests/test_run_ending.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_run_ending.py`, not `/work/tests/test_run_ending.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_run_ending.py
KIND: edit_file
old is lines 1-2 at the base.

OLD:
`````text
"""How a run ends, whatever its path."""
from __future__ import annotations
`````

NEW:
`````text
"""The order in which a run ends: run.json has the end before the container and
the volume are removed, on every path, and the one JSON object follows."""
from __future__ import annotations
`````

## PAIR 2
FILE: tests/test_run_ending.py
KIND: edit_file
old is lines 4-6 at the base.

OLD:
`````text
import json

import pytest
`````

NEW:
`````text
import json
import shutil
from pathlib import Path

import pytest
`````

## PAIR 3
FILE: tests/test_run_ending.py
KIND: edit_file
old is lines 9-11 at the base.

OLD:
`````text
from dirtywork.runner import RunResult

from .ending_doubles import docker_run, is_volume_rm, run_json
`````

NEW:
`````text
from dirtywork.runner import RunResult
from dirtywork.sandbox import SandboxError

from .ending_doubles import docker_run, is_container_rm, is_volume_rm, run_json


def _watch(tmp_path, capsys, where):
    """An `at` hook that notes, at each call `where` accepts, the record and
    what is on stdout by then."""
    seen, out = [], []

    def at(argv, calls):
        if where(argv, calls):
            out.append(capsys.readouterr().out)
            seen.append((run_json(tmp_path), "".join(out)))

    return at, seen, out


def _stop_calls(argv, calls):
    """The two clean-up calls of stop(). finalize() removes the container once
    before, so stop()'s own `rm -f` is the second."""
    return is_volume_rm(argv) or (is_container_rm(argv) and sum(map(is_container_rm, calls)) == 2)
`````

## PAIR 4
FILE: tests/test_run_ending.py
KIND: edit_file
old is lines 15-18 at the base; the nearest definition above the change is `_boom` (line 14).

OLD:
`````text
    raise LLMError("the model server went away")


@pytest.mark.parametrize("result", [RunResult("completed", 1, "done", {}),
`````

NEW:
`````text
    raise LLMError("the model server went away")


def test_the_end_is_recorded_before_the_clean_up(tmp_path, monkeypatch, capsys):
    at, seen, _ = _watch(tmp_path, capsys, _stop_calls)
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    assert m.main(argv) == 0
    assert [(d["status"], d["export_status"], bool(d["ended"])) for d, _ in seen] == [("completed", "ok", True)] * 2


def test_a_failed_run_ends_in_the_same_order(tmp_path, monkeypatch, capsys):
    at, seen, out = _watch(tmp_path, capsys, lambda argv, calls: is_volume_rm(argv))
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    monkeypatch.setattr(m.Runner, "run", _boom)
    assert m.main(argv) == 1
    assert [(d["status"], text) for d, text in seen] == [("model_error", "")]
    assert json.loads("".join(out) + capsys.readouterr().out)["status"] == "model_error"


def test_a_setup_failure_ends_in_the_same_order(tmp_path, monkeypatch, capsys):
    at, seen, out = _watch(tmp_path, capsys, lambda argv, calls: is_container_rm(argv))

    def start():
        raise SandboxError("the container did not start")

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at, start=start)
    assert m.main(argv) == 1
    assert [(d["status"], Path(d["worktree"]).exists(), text) for d, text in seen] == [("sandbox_error", False, "")]
    assert json.loads("".join(out) + capsys.readouterr().out)["status"] == "sandbox_error"


@pytest.mark.parametrize("result", [RunResult("completed", 1, "done", {}),
`````

## PAIR 5
FILE: tests/test_run_ending.py
KIND: edit_file
old is line 45 at the base; the nearest definition above the change is `escapes` (line 33).

OLD:
`````text
    assert not any(map(is_volume_rm, calls))
`````

NEW:
`````text
    assert not any(map(is_volume_rm, calls))


def test_the_run_writes_nothing_into_its_folder_after_the_record(tmp_path, monkeypatch, capsys):
    def at(argv, calls):
        if is_volume_rm(argv):
            shutil.rmtree(tmp_path / "runs")

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    assert m.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    assert not (tmp_path / "runs").exists()


def test_a_record_that_cannot_be_written_still_ends_with_a_result_and_a_clean_up(tmp_path, monkeypatch, capsys):
    m, argv, calls = docker_run(tmp_path, monkeypatch)

    def full_disk(*_args, **_kwargs):
        raise OSError(28, "No space left on device")

    monkeypatch.setattr(m, "update_run_json", full_disk)
    assert m.main(argv) == 0
    assert json.loads(capsys.readouterr().out)["status"] == "completed"
    assert any(map(is_volume_rm, calls)) and sum(map(is_container_rm, calls)) == 2
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_run_ending.py` (expect `10 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C06: fix(docker): a volume that may be left after a run is named, also after a Ctrl-C

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C06 of 22. Briefs C01 to C05 are already in this tree. This brief: when a run is over and its volume may still exist, one line names the volume and says how to remove it, also after a Ctrl-C during the clean-up.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/sandbox/docker.py`, `tests/test_docker_lifecycle.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 59-62 at the base; the nearest definition above the change is `occupied_ways_on` (line 52).

OLD:
`````text
            f"{volume_in_use_note(slug)}")


def finish_by_hand_note(worktree: Path, slug: str, volume: str | None) -> str:
`````

NEW:
`````text
            f"{volume_in_use_note(slug)}")


def volume_left_note(slug: str, volume: str, worktree: Path | None) -> str:
    """The run has ended, but its volume was not seen to go. `worktree` holds the exported work;
    None when the sandbox never started, so there is no work."""
    head = (f"the run is finished and its work is in {worktree}" if worktree
            else "the worker never started")
    return (f"{head}, but docker volume {volume} may still exist. Remove it with: docker volume rm {volume}. "
            f"{volume_in_use_note(slug)}.")


def finish_by_hand_note(worktree: Path, slug: str, volume: str | None) -> str:
`````

## PAIR 2
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 12-14 at the base.

OLD:
`````text
from pathlib import Path

from ..budget import BudgetExceeded
`````

NEW:
`````text
from pathlib import Path

from .. import cancel
from ..budget import BudgetExceeded
`````

## PAIR 3
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 49-51 at the base.

OLD:
`````text
from ..workspace import host_read_tree
from ..resume import earlier_content_note, finish_by_hand_note, stash_dir_for, worker_never_started
from . import strays
`````

NEW:
`````text
from ..workspace import host_read_tree
from ..resume import (earlier_content_note, finish_by_hand_note, stash_dir_for, volume_left_note,
                      worker_never_started)
from . import strays
`````

## PAIR 4
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 241-243 at the base; the nearest definition above the change is `__init__` (line 209).

OLD:
`````text
        # came up holds no work) and finalize() sets it again; only
        # _finish_export clears it. stop() (via _stop_volume) is the only place
        # a run's volume is removed; export_run never removes it.
`````

NEW:
`````text
        # came up holds no work) and finalize() sets it again; only
        # _finish_export clears it. stop() (via _remove_volume) is the only place
        # a run's volume is removed; export_run never removes it.
`````

## PAIR 5
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 246-247 at the base; the nearest definition above the change is `__init__` (line 209).

OLD:
`````text
        self._exported = None  # (artifacts, aside) of an export that came back ok
        self._reset_this_call = False  # Track if reset happened in current bash call
`````

NEW:
`````text
        self._exported = None  # (artifacts, aside) of an export that came back ok
        self._volume_gone = False  # docker removed the volume, or said that there is none
        self._reset_this_call = False  # Track if reset happened in current bash call
`````

## PAIR 6
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 415-418 at the base; the nearest definition above the change is `_stop_volume` (line 415).

OLD:
`````text
    def _stop_volume(self) -> None:
        if self.volume is None:
            return
        if self.export_pending:
`````

NEW:
`````text
    def _remove_volume(self) -> None:
        if self.volume is None or self.export_pending or self.cfg.keep_volume:
            return
        try:
            removed = self._run(["volume", "rm", self.volume], timeout=docker_cli.T_QUERY)
        except docker_cli.DockerError:
            return
        self._volume_gone = removed.returncode == 0 or bool(
            docker_cli.DOCKER_ABSENT_RE.search(removed.output.decode("utf-8", "replace")))

    def _volume_note(self) -> str | None:
        """What to tell the user about the volume once stop() is over; None when there is nothing to say."""
        if self.volume is None or self._volume_gone:
            return None
        if self.export_pending:
`````

## PAIR 7
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 428-436 at the base; the nearest definition above the change is `_stop_volume` (line 415). NEW is 4 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
                why = finish_by_hand_note(self._worktree, self._slug, unwanted)
            print(f"docker volume {self.volume} kept: {why}", file=sys.stderr)
            return
        if self.cfg.keep_volume:
            return
        try:
            self._run(["volume", "rm", self.volume], timeout=docker_cli.T_QUERY)
        except docker_cli.DockerError:
            pass
`````

NEW:
`````text
                why = finish_by_hand_note(self._worktree, self._slug, unwanted)
            return f"docker volume {self.volume} kept: {why}"
        if self.cfg.keep_volume:
            return None
        return volume_left_note(self._slug, self.volume, self._worktree if self._exported else None)
`````

## PAIR 8
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 438-439 at the base; the nearest definition above the change is `stop` (line 438).

OLD:
`````text
    def stop(self) -> None:
        if self._stopped:
`````

NEW:
`````text
    def stop(self) -> None:
        """Remove the container, and the volume unless it is to stay. The first
        Ctrl-C stops this and goes no further; a second one (RunCancelled)
        does. Either way the user is told about a volume that may be left."""
        if self._stopped:
`````

## PAIR 9
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 441-443 at the base; the nearest definition above the change is `stop` (line 438).

OLD:
`````text
        self._stopped = True
        self._stop_container()
        self._stop_volume()
`````

NEW:
`````text
        self._stopped = True
        try:
            cancel.release_second_interrupt()   # in here, so that two that came before still get the line
            with cancel.first_interrupt_raises():
                self._stop_container()
                self._remove_volume()
        except cancel.RunCancelled:
            raise
        except KeyboardInterrupt:
            pass
        finally:
            note = self._volume_note()
            if note:
                print(note, file=sys.stderr)
`````

## PAIR 10
FILE: tests/test_docker_lifecycle.py
KIND: edit_file
old is lines 266-268 at the base; the nearest definition above the change is `test_docker_lifecycle_container_killed_during_exec_run_continues_after_reset` (line 236).

OLD:
`````text
        # Completed run with keep_volume=False (default) and no export
        # failure removes its volume (docker.py's _stop_volume) -- absence
        # here proves housekeeping/export ran cleanly even after the
`````

NEW:
`````text
        # Completed run with keep_volume=False (default) and no export
        # failure removes its volume (docker.py's _remove_volume) -- absence
        # here proves housekeeping/export ran cleanly even after the
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_docker_finalize_keeps_volume.py tests/test_docker_sandbox.py` (expect `200 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C07: test(docker): the line about a volume that may be left

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C07 of 22. Briefs C01 to C06 are already in this tree. This brief: tests only: the line about a volume that may be left.

Touch ONLY these files: `tests/ending_doubles.py`, `tests/test_docker_finalize_keeps_volume.py`.
Use paths relative to the working directory, with no leading slash: `tests/ending_doubles.py`, not `/work/tests/ending_doubles.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/ending_doubles.py
KIND: edit_file
old is lines 4-6 at the base.

OLD:
`````text
from __future__ import annotations

from unittest.mock import MagicMock
`````

NEW:
`````text
from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock
`````

## PAIR 2
FILE: tests/ending_doubles.py
KIND: edit_file
old is lines 6-8 at the base.

OLD:
`````text
from unittest.mock import MagicMock

from dirtywork.procs import Captured
`````

NEW:
`````text
from unittest.mock import MagicMock

from dirtywork import resume
from dirtywork.procs import Captured
`````

## PAIR 3
FILE: tests/ending_doubles.py
KIND: edit_file
old is lines 28-31 at the base; the nearest definition above the change is `is_volume_rm` (line 27).

OLD:
`````text
    return argv[:2] == ["volume", "rm"]


def docker_run(tmp_path, monkeypatch, *, at=None, export=exported, start=None):
`````

NEW:
`````text
    return argv[:2] == ["volume", "rm"]


def left_line(data: dict, *, worktree: bool = True) -> str:
    """The line about a volume that may be left, for this run.json."""
    return resume.volume_left_note(data["slug"], data["volume"],
                                   Path(data["worktree"]) if worktree else None)


def docker_run(tmp_path, monkeypatch, *, at=None, export=exported, start=None):
`````

## PAIR 4
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is lines 3-5 at the base.

OLD:
`````text
from __future__ import annotations

import pytest
`````

NEW:
`````text
from __future__ import annotations

import dataclasses
import os

import pytest
`````

## PAIR 5
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is lines 7-9 at the base.

OLD:
`````text
from dirtywork.resume import stash_dir_for
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.export import RunArtifacts
`````

NEW:
`````text
from dirtywork import cancel
from dirtywork.procs import Captured
from dirtywork.resume import stash_dir_for, volume_left_note
from dirtywork.sandbox import docker as docker_mod
from dirtywork.sandbox.docker_cli import DockerError
from dirtywork.sandbox.export import RunArtifacts
`````

## PAIR 6
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is lines 11-15 at the base.

OLD:
`````text
    docker, started, _fake_repo,
)


def _volume_rms(fake):
`````

NEW:
`````text
    docker, started, _fake_repo,
)
from tests.test_cancel import ctrl_c, no_escape, sentinel  # noqa: F401  (fixtures)


def _volume_rms(fake):
`````

## PAIR 7
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is line 152 at the base; the nearest definition above the change is `test_export_failed_still_keeps_volume` (line 146).

OLD:
`````text
    assert f"dirtywork runs export {sb._slug}" in capsys.readouterr().err
`````

NEW:
`````text
    assert f"dirtywork runs export {sb._slug}" in capsys.readouterr().err


# ---- stop() says when a volume that should have gone may still be there ----

def _is_volume_rm(argv):
    return argv[:2] == ["volume", "rm"]


def _reply_once_to_volume_rm(sb, reply):
    real = sb._run

    def run(argv, *, timeout, stdin=None):
        done = real(argv, timeout=timeout, stdin=stdin)
        if not _is_volume_rm(argv):
            return done
        if isinstance(reply, BaseException):
            raise reply
        return reply

    sb._run = run


def _exported_sandbox(started, monkeypatch, status="ok"):
    sb, fake, _ = started
    _stub_export(monkeypatch, status)
    sb.finalize()
    return sb, fake


def test_volume_left_note_text(tmp_path):
    advice = ("If docker says that the volume is in use, first remove the leftover containers with "
              "'docker rm -f dw-s dw-s-export'.")
    rest = f"but docker volume dw-s-work may still exist. Remove it with: docker volume rm dw-s-work. {advice}"
    assert volume_left_note("s", "dw-s-work", tmp_path) == f"the run is finished and its work is in {tmp_path}, {rest}"
    assert volume_left_note("s", "dw-s-work", None) == f"the worker never started, {rest}"


@pytest.mark.parametrize("reply", [
    Captured(1, b"Error response from daemon: remove x: volume is in use - [abc]", False, False),
    DockerError("docker volume rm timed out", timed_out=True),
], ids=["refused", "no-answer"])
def test_a_volume_docker_does_not_remove_is_named(started, monkeypatch, capsys, reply):
    sb, _ = _exported_sandbox(started, monkeypatch)
    _reply_once_to_volume_rm(sb, reply)
    capsys.readouterr()
    sb.stop()
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, sb._worktree) + "\n"


def test_a_volume_that_is_already_gone_is_not_named(started, monkeypatch, capsys):
    sb, _ = _exported_sandbox(started, monkeypatch)
    _reply_once_to_volume_rm(sb, Captured(1, b"Error: No such volume: x", False, False))
    capsys.readouterr()
    sb.stop()
    assert capsys.readouterr().err == ""


@pytest.mark.parametrize("pred", [_is_container_rm, _is_volume_rm], ids=["at-container", "at-volume"])
def test_ctrl_c_in_stop_ends_it_with_one_line(started, monkeypatch, capsys, pred):
    sb, fake = _exported_sandbox(started, monkeypatch)
    _raise_once_on(sb, pred, KeyboardInterrupt())
    fake.calls.clear()
    capsys.readouterr()
    no_escape(sb.stop)()
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, sb._worktree) + "\n"
    assert _volume_rms(fake) == []      # the interrupted call never reached docker, and none followed


def test_ctrl_c_in_stop_without_a_finished_export_gives_the_recovery_text(started, monkeypatch, capsys):
    sb, fake = _exported_sandbox(started, monkeypatch, "export_failed: x")
    _raise_once_on(sb, _is_container_rm, KeyboardInterrupt())
    capsys.readouterr()
    no_escape(sb.stop)()
    err = capsys.readouterr().err
    assert err.startswith(f"docker volume {sb.volume} kept: the export did not finish.") and err.count("\n") == 1
    assert _volume_rms(fake) == []
`````

## PAIR 8
FILE: tests/test_docker_finalize_keeps_volume.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
    assert err.startswith(f"docker volume {sb.volume} kept: the export did not finish.") and err.count("\n") == 1
    assert _volume_rms(fake) == []
`````

NEW:
`````text
    assert err.startswith(f"docker volume {sb.volume} kept: the export did not finish.") and err.count("\n") == 1
    assert _volume_rms(fake) == []


def test_ctrl_c_in_stop_with_keep_volume_says_nothing(started, monkeypatch, capsys):
    sb, _ = _exported_sandbox(started, monkeypatch)
    sb.cfg = dataclasses.replace(sb.cfg, keep_volume=True)
    _raise_once_on(sb, _is_container_rm, KeyboardInterrupt())
    capsys.readouterr()
    no_escape(sb.stop)()
    assert capsys.readouterr().err == ""


@pytest.mark.skipif(os.name == "nt", reason="POSIX signals")
def test_a_second_ctrl_c_in_stop_gets_out_after_the_line(started, monkeypatch, capsys, ctrl_c, sentinel):
    sb, _ = _exported_sandbox(started, monkeypatch)
    real = sb._run

    def run(argv, *, timeout, stdin=None):
        if _is_volume_rm(argv):
            try:
                ctrl_c()
            finally:
                ctrl_c()
        return real(argv, timeout=timeout, stdin=stdin)

    sb._run = run
    capsys.readouterr()
    with cancel.signals_cancel_run():
        cancel.hold_interrupts()
        cancel.release_second_interrupt()
        with pytest.raises(cancel.RunCancelled) as caught:
            sb.stop()
    assert caught.value.exit_code == 130
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, sb._worktree) + "\n"


def test_a_never_started_sandbox_names_its_volume_without_a_worktree(started, capsys):
    sb, _, _ = started
    assert not sb.export_pending
    _reply_once_to_volume_rm(sb, Captured(1, b"Error response from daemon: cannot connect", False, False))
    capsys.readouterr()
    sb.stop()
    assert capsys.readouterr().err == volume_left_note(sb._slug, sb.volume, None) + "\n"
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_docker_finalize_keeps_volume.py` (expect `24 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C08: fix(run): a Ctrl-C while a run is ending keeps its result; a second one gives 130

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C08 of 22. Briefs C01 to C07 are already in this tree. This brief: a Ctrl-C while a run is ending keeps the run's status and its JSON result, and a second one ends the command with exit code 130; with the first tests of this.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/sandbox/docker.py`, `tests/test_interrupt_while_ending.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_interrupt_while_ending.py`): write it with ONE write_file call holding the whole CONTENT of its pair, never in pieces and never with append_file. A later pair that adds to a new file is an edit_file call like every other; never write that file a second time.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 722-724 at the base; the nearest definition above the change is `_fail_run` (line 693).

OLD:
`````text
            message += f" (docker volume kept for recovery: {sandbox.volume})"

    contract = _contract_fields({}, ctx)
`````

NEW:
`````text
            message += f" (docker volume kept for recovery: {sandbox.volume})"
    cancel.hold_interrupts()

    contract = _contract_fields({}, ctx)
`````

## PAIR 2
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 786-787 at the base; the nearest definition above the change is `_finish_run` (line 785).

OLD:
`````text
    """The one way every run ends: record it, clean up, print the result."""
    _update_run_json(run_dir, **end.fields)
`````

NEW:
`````text
    """The one way every run ends: record it, clean up, print the result."""
    cancel.hold_interrupts()
    _update_run_json(run_dir, **end.fields)
`````

## PAIR 3
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 790-791 at the base; the nearest definition above the change is `_finish_run` (line 785).

OLD:
`````text
    _tear_down(sandbox, transcript)
    print(json.dumps(end.payload, indent=2))
`````

NEW:
`````text
    _tear_down(sandbox, transcript)
    cancel.release_second_interrupt()   # a Docker sandbox did this at the start of its stop()
    print(json.dumps(end.payload, indent=2))
`````

## PAIR 4
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 995-997 at the base; the nearest definition above the change is `finalize` (line 994).

OLD:
`````text
            cancel.hold()   # the run is ending: a late signal must not cut the export or replace the status
            artifacts = sandbox.finalize()
            return {
`````

NEW:
`````text
            cancel.hold()   # the run is ending: a late signal must not cut the export or replace the status
            try:
                artifacts = sandbox.finalize()
            finally:
                cancel.hold_interrupts()    # the export is over: a Ctrl-C must not lose what it gave
            return {
`````

## PAIR 5
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1057-1058 at the base; the nearest definition above the change is `finalize` (line 994).

OLD:
`````text
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            end = _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
`````

NEW:
`````text
        if not sandbox_started and isinstance(e, (SandboxError, WorkspaceError)):
            cancel.hold_interrupts()    # nothing to export: record it and be done
            end = _fail_setup(e, ctx=ctx, run_dir=run_dir, transcript=transcript,
`````

## PAIR 6
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1074-1075 at the base; the nearest definition above the change is `finalize` (line 994).

OLD:
`````text
                # SIGTERM and SIGHUP never get here: they are held until the sandbox is whole.
                _roll_back_worktree(ctx)
`````

NEW:
`````text
                # SIGTERM and SIGHUP never get here: they are held until the sandbox is whole.
                cancel.hold_interrupts()
                _roll_back_worktree(ctx)
`````

## PAIR 7
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 576-577 at the base; the nearest definition above the change is `_finish_export` (line 570).

OLD:
`````text
        host_read_tree(self._worktree)
        self.export_pending = False
`````

NEW:
`````text
        host_read_tree(self._worktree)
        # The volume is let go: a Ctrl-C from here on must not lose the result.
        cancel.hold_interrupts()
        self.export_pending = False
`````

## PAIR 8
FILE: tests/test_interrupt_while_ending.py
KIND: write_file (NEW file; it does not exist at the base; this is its first part, and the next pairs add the rest with edit_file)

CONTENT:
`````text
"""One Ctrl-C while a run is ending keeps its record and its one JSON object; a
second one ends the command with 130, the record complete."""
from __future__ import annotations

import json
import os
import shutil
import signal
import sys
from pathlib import Path

import pytest

from dirtywork import cancel, rundir
from dirtywork.llm import LLMError
from dirtywork.runner import RunResult
from dirtywork.sandbox import SandboxError, docker as docker_mod, docker_args
from dirtywork.sandbox.docker import DockerSandbox
from dirtywork.sandbox.export import RunArtifacts
from dirtywork.transcript import Transcript

from .ending_doubles import OK, docker_run, is_container_rm, is_volume_rm, left_line, run_json
from .test_cancel import ctrl_c, no_escape, sentinel  # noqa: F401  (fixtures)
from .test_main import _host_repo, _install_host_harness

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")

PACKAGE = str(Path(cancel.__file__).parent)


def _press(times):
    """A Ctrl-C, or two: the second while the first unwinds."""
    try:
        signal.raise_signal(signal.SIGINT)
    finally:
        if times == 2:
            signal.raise_signal(signal.SIGINT)


def _before(monkeypatch, obj, name, then):
    real = getattr(obj, name)

    def wrapped(*args, **kwargs):
        then()
        return real(*args, **kwargs)

    monkeypatch.setattr(obj, name, wrapped)


def _complete(data, status="completed", export="ok"):
    assert (data["status"], data["export_status"], bool(data["ended"])) == (status, export, True)


def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")
`````

## PAIR 9
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")
`````

NEW:
`````text
def _boom(*_args, **_kwargs):
    raise LLMError("the model server went away")


@pytest.mark.parametrize("times", [1, 2])
@pytest.mark.parametrize("step", ["record", "container", "volume", "transcript", "print"])
@no_escape
def test_ctrl_c_at_each_step(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, step, times):
    def at(argv, calls):
        if ((step == "container" and is_container_rm(argv) and sum(map(is_container_rm, calls)) == 2)
                or (step == "volume" and is_volume_rm(argv))):
            _press(times)

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at)
    if step == "record":
        _before(monkeypatch, m, "_update_run_json", lambda: _press(times))
    if step == "transcript":
        _before(monkeypatch, Transcript, "close", lambda: _press(times))
    if step == "print":
        class Json:
            def __getattr__(self, name):
                return getattr(json, name)

            def dumps(self, *args, **kwargs):
                _press(times)
                return json.dumps(*args, **kwargs)

        monkeypatch.setattr(m, "json", Json())
    result = tmp_path / "result.json"
    code = m.main(argv + ["--result-file", str(result)])
    out, data = capsys.readouterr(), run_json(tmp_path)
    _complete(data)
    if times == 1:
        assert code == 0 and json.loads(out.out)["status"] == "completed" and result.exists()
    else:
        assert (code, out.out) == (130, "") and not result.exists()
    assert (left_line(data) in out.err) == (step in ("record", "container", "volume"))


@no_escape
def test_a_second_ctrl_c_after_the_first_was_handled(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if is_volume_rm(argv) else None)
    _before(monkeypatch, Transcript, "close", lambda: _press(1))
    assert m.main(argv) == 130
    out, data = capsys.readouterr(), run_json(tmp_path)
    _complete(data)
    assert out.out == "" and left_line(data) in out.err


@pytest.mark.parametrize("mode,status", [("host", "completed"), ("docker", "completed"),
                                         ("export-failed", "export_failed")])
@no_escape
def test_ctrl_c_at_run_end_keeps_the_status(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, mode, status):
    if mode == "host":
        m = _install_host_harness(monkeypatch, tmp_path)
        argv = ["run", "--repo", str(_host_repo(tmp_path)), "--sandbox", "none", "t"]
    else:
        export = RunArtifacts(export_status="export_failed: too big" if mode == "export-failed" else "ok")
        m, argv, _ = docker_run(tmp_path, monkeypatch, export=lambda cfg, **kw: export)
    real = Transcript.write

    def write(self, event, **fields):
        record = real(self, event, **fields)
        if event == "run_end":
            ctrl_c()
        return record

    monkeypatch.setattr(Transcript, "write", write)
    assert m.main(argv) == (0 if status == "completed" else 1)
    assert run_json(tmp_path)["status"] == status == json.loads(capsys.readouterr().out)["status"]
`````

## PAIR 10
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
    assert m.main(argv) == (0 if status == "completed" else 1)
    assert run_json(tmp_path)["status"] == status == json.loads(capsys.readouterr().out)["status"]
`````

NEW:
`````text
    assert m.main(argv) == (0 if status == "completed" else 1)
    assert run_json(tmp_path)["status"] == status == json.loads(capsys.readouterr().out)["status"]


@pytest.mark.parametrize("times", [1, 2])
@no_escape
def test_ctrl_c_at_the_record_of_a_run_that_never_finalized(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, times):
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.Runner, "run", lambda *a: RunResult("completed", 1, "ok", {}))
    _before(monkeypatch, m, "_update_run_json", lambda: _press(times))
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == (0 if times == 1 else 130)
    assert run_json(tmp_path)["status"] == "completed"


@pytest.mark.parametrize("step", ["after-export", "volume"])
@no_escape
def test_ctrl_c_while_a_failed_run_is_ending(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, step):
    m, argv, _ = docker_run(
        tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if step == "volume" and is_volume_rm(argv) else None)
    monkeypatch.setattr(m.Runner, "run", _boom)
    if step == "after-export":
        real = DockerSandbox.finalize

        def finalize(self):
            artifacts = real(self)
            ctrl_c()
            return artifacts

        monkeypatch.setattr(DockerSandbox, "finalize", finalize)
    assert m.main(argv) == 1
    data = run_json(tmp_path)
    _complete(data, "model_error")
    assert json.loads(capsys.readouterr().out)["status"] == "model_error"
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_interrupt_while_ending.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_interrupt_while_ending.py` (expect `18 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C09: test(run): more cases of a Ctrl-C while a run is ending

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C09 of 22. Briefs C01 to C08 are already in this tree. This brief: tests only: more cases of a Ctrl-C while a run is ending, one of them at every bytecode of the function that ends a run.

Touch ONLY these files: `tests/test_interrupt_while_ending.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_interrupt_while_ending.py`, not `/work/tests/test_interrupt_while_ending.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is line 155 at the base; the nearest definition above the change is `finalize` (line 146).

OLD:
`````text
    assert json.loads(capsys.readouterr().out)["status"] == "model_error"
`````

NEW:
`````text
    assert json.loads(capsys.readouterr().out)["status"] == "model_error"


@pytest.mark.parametrize("cause", ["setup-failure", "ctrl-c-before-the-start"])
@no_escape
def test_ctrl_c_during_a_rollback_is_recorded(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, cause):
    def start():
        if cause == "setup-failure":
            raise SandboxError("the container did not start")
        ctrl_c()

    m, argv, _ = docker_run(tmp_path, monkeypatch, start=start)
    _before(monkeypatch, m, "_roll_back_worktree", ctrl_c)
    assert m.main(argv) == 1
    data = run_json(tmp_path)
    status = "sandbox_error" if cause == "setup-failure" else "interrupted"
    assert data["status"] == status == json.loads(capsys.readouterr().out)["status"]
    assert not Path(data["worktree"]).exists()


@pytest.mark.parametrize("times", [1, 2])
@no_escape
def test_ctrl_c_in_the_clean_up_of_a_setup_failure(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, times):
    def start():
        raise SandboxError("the container did not start")

    m, argv, _ = docker_run(tmp_path, monkeypatch, start=start,
                            at=lambda argv, calls: _press(times) if is_volume_rm(argv) else None)
    assert m.main(argv) == (1 if times == 1 else 130)
    out, data = capsys.readouterr(), run_json(tmp_path)
    assert data["status"] == "sandbox_error" and data["ended"]
    assert left_line(data, worktree=False) in out.err
    assert bool(out.out) == (times == 1)


@pytest.mark.parametrize("presses", [1, 2])
@no_escape
def test_run_once_stops_the_bench_only_on_a_second_ctrl_c(tmp_path, monkeypatch, sentinel, ctrl_c, presses):
    m, argv, _ = docker_run(tmp_path, monkeypatch,
                            at=lambda argv, calls: _press(presses) if is_volume_rm(argv) else None)
    if presses == 1:
        assert m.run_once(argv)["status"] == "completed"
    else:
        with pytest.raises(AssertionError, match="KeyboardInterrupt escaped"):
            no_escape(m.run_once)(argv)


@pytest.mark.parametrize("presses", [1, 2])
@no_escape
def test_the_handlers_are_back_afterwards(tmp_path, monkeypatch, capsys, sentinel, ctrl_c, presses):
    m, argv, _ = docker_run(tmp_path, monkeypatch,
                            at=lambda argv, calls: _press(presses) if is_volume_rm(argv) else None)
    assert m.main(argv) == (0 if presses == 1 else 130)
    assert signal.getsignal(signal.SIGINT) is signal.default_int_handler
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
`````

## PAIR 2
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
`````

NEW:
`````text
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel


class _CtrlCAtBytecode:
    """A tracer that sends SIGINT, once or twice, at the n-th bytecode run in dirtywork's files."""

    def __init__(self, n, times=1):
        self.n, self.times, self.count = n, times, 0

    def __call__(self, frame, event, arg):
        if not frame.f_code.co_filename.startswith(PACKAGE):
            return None
        frame.f_trace_opcodes = True
        if event == "opcode":
            self.count += 1
            if self.count == self.n:
                _press(self.times)
        return self

    def run(self, call):
        # Set before settrace: Python 3.12 gives no opcode event at all without it.
        sys._getframe().f_trace_opcodes = True
        sys.settrace(self)
        try:
            return call()
        finally:
            sys.settrace(None)


@pytest.mark.parametrize("times", [1, 2])
@no_escape
def test_ctrl_c_at_every_bytecode_of_finish_run(tmp_path, capsys, sentinel, ctrl_c, times):
    import dirtywork.__main__ as m

    def one(n):
        run_dir = tmp_path / f"r{n}"
        run_dir.mkdir()
        rundir.write_run_json(run_dir, {"status": "running", "slug": "s"})
        calls = []
        sandbox = DockerSandbox(docker_args.DockerConfig(image="i"), run_dir=run_dir,
                                run=lambda argv, **kw: calls.append(argv) or OK, popen=None)
        sandbox.container, sandbox.volume, sandbox._slug = "dw-s", "dw-s-work", "s"
        sandbox._worktree, sandbox._exported = run_dir, (RunArtifacts(), None)
        transcript = Transcript(run_dir / "transcript.jsonl")
        end = m.RunEnd({"status": "completed"}, {"status": "completed"})
        tracer = _CtrlCAtBytecode(n, times)
        with cancel.signals_cancel_run():
            cancel.hold_interrupts()
            try:
                code = tracer.run(lambda: m._finish_run(end, run_dir=run_dir, sandbox=sandbox, transcript=transcript))
            except cancel.RunCancelled as e:
                code = e.exit_code
        out, data = capsys.readouterr(), rundir.read_run_json(run_dir)
        assert code == (130 if n and times == 2 else 0), n
        assert code or json.loads(out.out)["status"] == "completed", n
        assert data["status"] == "completed" and data["ended"], n
        assert ["volume", "rm", "dw-s-work"] in calls or "docker volume dw-s-work may still exist" in out.err, n
        shutil.rmtree(run_dir)
        return tracer.count

    total = one(0)
    assert total > 300
    for n in range(1, total + 1):
        one(n)


@no_escape
def test_ctrl_c_while_a_failed_host_run_is_ending(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    # No export here, so _fail_run's own hold is what keeps the record.
    m = _install_host_harness(monkeypatch, tmp_path)
    repo = _host_repo(tmp_path)
    monkeypatch.setattr(m.Runner, "run", _boom)
    _before(monkeypatch, m, "_contract_fields", ctrl_c)
    assert m.main(["run", "--repo", str(repo), "--sandbox", "none", "t"]) == 1
    assert run_json(tmp_path)["status"] == "model_error" == json.loads(capsys.readouterr().out)["status"]
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_interrupt_while_ending.py` (expect `29 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C10: fix(run): a Ctrl-C ends the export of a failed run, a second export too

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C10 of 22. Briefs C01 to C09 are already in this tree. This brief: a Ctrl-C during the export of a failed run ends that export and the run's end is still recorded; when a failed export is tried again, the first Ctrl-C ends the second export too.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/sandbox/docker.py`, `tests/test_interrupt_while_ending.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 720-722 at the base; the nearest definition above the change is `_fail_run` (line 693).

OLD:
`````text
            export_status = artifacts.export_status
        except Exception:
            message += f" (docker volume kept for recovery: {sandbox.volume})"
`````

NEW:
`````text
            export_status = artifacts.export_status
        except (Exception, KeyboardInterrupt):  # a Ctrl-C ends the export, not the run's record
            message += f" (docker volume kept for recovery: {sandbox.volume})"
`````

## PAIR 2
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 511-514 at the base; the nearest definition above the change is `finalize` (line 469).

OLD:
`````text
            return self._finalized
        if self._exported is not None:
            return self._finish_export(*self._exported)
        self.export_pending = True
`````

NEW:
`````text
            return self._finalized
        # A second export, after a failed one, runs while a Ctrl-C is only counted.
        # Docker can keep it waiting for minutes, so the first Ctrl-C ends it too.
        with cancel.first_interrupt_raises():
            return self._finish_export(*self._exported) if self._exported is not None else self._export()

    def _export(self) -> export.RunArtifacts:
        """The body of finalize(): sweep, stop the worker container, export."""
        self.export_pending = True
`````

## PAIR 3
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is lines 155-158 at the base; the nearest definition above the change is `finalize` (line 146).

OLD:
`````text
    assert json.loads(capsys.readouterr().out)["status"] == "model_error"


@pytest.mark.parametrize("cause", ["setup-failure", "ctrl-c-before-the-start"])
`````

NEW:
`````text
    assert json.loads(capsys.readouterr().out)["status"] == "model_error"


@no_escape
def test_ctrl_c_in_the_export_of_a_failed_run(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    m, argv, calls = docker_run(tmp_path, monkeypatch, export=lambda cfg, **kw: ctrl_c())
    monkeypatch.setattr(m.Runner, "run", _boom)
    assert m.main(argv) == 1
    out, data = capsys.readouterr(), run_json(tmp_path)
    assert data["status"] == "model_error" == json.loads(out.out)["status"]
    assert f"docker volume {data['volume']} kept: the export did not finish." in out.err
    assert not any(map(is_volume_rm, calls))


def _full_disk_at_run_end(monkeypatch, then=lambda: None):
    """The first run_end line is not written, so a run that was exported ends in _fail_run, which exports again."""
    real, failed = Transcript.write, []

    def write(self, event, **fields):
        if event == "run_end" and not failed:
            failed.append(event)
            then()
            raise OSError(28, "No space left on device")
        return real(self, event, **fields)

    monkeypatch.setattr(Transcript, "write", write)


@pytest.mark.parametrize("times", [1, 2])
@pytest.mark.parametrize("when,exports", [("before", 1), ("during", 2)])
@no_escape
def test_ctrl_c_ends_the_second_export_of_a_failed_run(
        tmp_path, monkeypatch, capsys, sentinel, ctrl_c, when, exports, times):
    started = []

    def export(cfg, **kw):
        started.append(cfg)
        if len(started) == 2 and when == "during":
            _press(times)
        return RunArtifacts(export_status="export_failed: x")

    m, argv, calls = docker_run(tmp_path, monkeypatch, export=export)
    _full_disk_at_run_end(monkeypatch, (lambda: _press(times)) if when == "before" else lambda: None)
    assert m.main(argv) == (1 if times == 1 else 130)
    out, data = capsys.readouterr(), run_json(tmp_path)
    assert len(started) == exports
    assert data["status"] == "model_error" and data["ended"]
    assert json.loads(out.out)["status"] == "model_error" if times == 1 else out.out == ""
    assert "export_status" not in data      # the second export gave no result
    assert f"docker volume {data['volume']} kept: the export did not finish." in out.err
    assert not any(map(is_volume_rm, calls))


@no_escape
def test_ctrl_c_after_a_finished_export_of_a_failed_run_keeps_its_result(
        tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch)
    _full_disk_at_run_end(monkeypatch, ctrl_c)
    assert m.main(argv) == 1
    out, data = capsys.readouterr(), run_json(tmp_path)
    _complete(data, "model_error")
    assert "kept" not in json.loads(out.out)["final_message"] and left_line(data) in out.err


@pytest.mark.parametrize("cause", ["setup-failure", "ctrl-c-before-the-start"])
`````

## PAIR 4
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is lines 236-239 at the base; the nearest definition above the change is `run` (line 229).

OLD:
`````text
            sys.settrace(None)


@pytest.mark.parametrize("times", [1, 2])
`````

NEW:
`````text
            sys.settrace(None)


@pytest.mark.parametrize("held", [False, True], ids=["first-export", "second-export"])
@no_escape
def test_finalize_never_lets_go_and_raises(tmp_path, monkeypatch, sentinel, ctrl_c, held):
    monkeypatch.setattr(docker_mod, "host_read_tree", lambda worktree: None)

    def one(n):
        sandbox = DockerSandbox(docker_args.DockerConfig(image="i"), run_dir=tmp_path, run=None, popen=None)
        sandbox.export_pending, sandbox._worktree = True, tmp_path
        artifacts, got, tracer = RunArtifacts(), None, _CtrlCAtBytecode(n)
        sandbox._exported = (artifacts, None)       # the export came back; the steps after it are left
        with cancel.signals_cancel_run():
            if held:
                cancel.hold_interrupts()
            try:
                got = tracer.run(sandbox.finalize)
            except KeyboardInterrupt:
                pass
        return (sandbox.export_pending, got is artifacts), tracer.count

    total = one(0)[1]
    assert total > 20
    # Either it raised with the volume still pending, or it returned the result.
    assert {one(n)[0] for n in range(1, total + 1)} == {(True, False), (False, True)}


@pytest.mark.parametrize("times", [1, 2])
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_interrupt_while_ending.py` (expect `37 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C11: fix(docker): a second Ctrl-C just before the line about the volume does not lose it

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C11 of 22. Briefs C01 to C10 are already in this tree. This brief: a second Ctrl-C just before the line about the volume is printed does not lose that line.

Touch ONLY these files: `dirtywork/sandbox/docker.py`, `tests/test_interrupt_while_ending.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/sandbox/docker.py`, not `/work/dirtywork/sandbox/docker.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/sandbox/docker.py
KIND: edit_file
old is lines 464-467 at the base; the nearest definition above the change is `stop` (line 448).

OLD:
`````text
        finally:
            note = self._volume_note()
            if note:
                print(note, file=sys.stderr)
`````

NEW:
`````text
        finally:
            # The second Ctrl-C is raised once, so the line that it cut off gets out on the second try.
            try:
                self._say_volume_note()
            except cancel.RunCancelled:
                self._say_volume_note()
                raise

    def _say_volume_note(self) -> None:
        note = self._volume_note()
        if note:
            print(note, file=sys.stderr)
`````

## PAIR 2
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is line 370 at the base; the nearest definition above the change is `test_ctrl_c_while_a_failed_host_run_is_ending` (line 363).

OLD:
`````text
    assert run_json(tmp_path)["status"] == "model_error" == json.loads(capsys.readouterr().out)["status"]
`````

NEW:
`````text
    assert run_json(tmp_path)["status"] == "model_error" == json.loads(capsys.readouterr().out)["status"]


@no_escape
def test_a_second_ctrl_c_just_before_the_volume_line_does_not_lose_it(tmp_path, monkeypatch, capsys, sentinel,
                                                                     ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if is_volume_rm(argv) else None)
    real, pressed = DockerSandbox._volume_note, []

    def note(self):
        if not pressed:
            pressed.append(True)
            ctrl_c()
        return real(self)

    monkeypatch.setattr(DockerSandbox, "_volume_note", note)
    assert m.main(argv) == 130
    assert left_line(run_json(tmp_path)) in capsys.readouterr().err
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_interrupt_while_ending.py` (expect `38 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Feedback for the resumed run of C11

~~~~~~~~text
Almost done. The other files are right. 1 edit(s) are still missing or not exact. Make exactly these, one edit_file call each, in order, with the arguments path, old_string (the OLD block) and new_string (the NEW block). Where NEW has fewer lines than OLD, the other lines go away. Copy every character as shown. Change nothing else, then run the full test suite once and finish.

## EDIT 1
path: `tests/test_interrupt_while_ending.py`

OLD:
`````text
    assert run_json(tmp_path)["status"] == "model_error" == json.loads(capsys.readouterr().out)["status"]


@no_escape
def test_a_second_ctrl_c_just_before_the_volume_line_does_not_lose_it(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if is_volume_rm(argv) else None)
    real, pressed = DockerSandbox._volume_note, []

    def note(self):
`````

NEW:
`````text
    assert run_json(tmp_path)["status"] == "model_error" == json.loads(capsys.readouterr().out)["status"]


@no_escape
def test_a_second_ctrl_c_just_before_the_volume_line_does_not_lose_it(tmp_path, monkeypatch, capsys, sentinel,
                                                                     ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=lambda argv, calls: _press(1) if is_volume_rm(argv) else None)
    real, pressed = DockerSandbox._volume_note, []

    def note(self):
`````
~~~~~~~~

### Brief C12: fix(run): two Ctrl-C at the very end of a command give 130, not a traceback

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C12 of 22. Briefs C01 to C11 are already in this tree. This brief: two Ctrl-C at the very end of a command give exit code 130 and no traceback, and the signal handlers are put back all the same.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/cancel.py`, `tests/test_interrupt_while_ending.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
3 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1417-1424 at the base; the nearest definition above the change is `main` (line 1401).

OLD:
`````text
    with contextlib.redirect_stderr(_TolerantStream(sys.stderr)):
        with cancel.signals_cancel_run():
            try:
                return _with_result_file(args)
            except cancel.RunCancelled as e:
                # Last resort: the signal landed in one of the few-instruction
                # windows no phase owns. Never let it out of main() as a traceback.
                return e.exit_code
`````

NEW:
`````text
    with contextlib.redirect_stderr(_TolerantStream(sys.stderr)):
        try:
            with cancel.signals_cancel_run():
                return _with_result_file(args)
        except cancel.RunCancelled as e:
            # Last resort: the signal landed in one of the few-instruction windows
            # no phase owns, or the second Ctrl-C came while the gate was closing.
            # Never let it out of main() as a traceback.
            return e.exit_code
`````

## PAIR 2
FILE: dirtywork/cancel.py
KIND: edit_file
old is lines 202-208 at the base; the nearest definition above the change is `signals_cancel_run` (line 183).

OLD:
`````text
    finally:
        gate.close()
        for signum, handler in previous.items():
            if handler is not None:
                signal.signal(signum, handler)
        _active = previous_gate
        _last_received = gate.first
`````

NEW:
`````text
    finally:
        try:
            gate.close()
        finally:        # a second Ctrl-C can still raise in close(): the handlers go back all the same
            for signum, handler in previous.items():
                if handler is not None:
                    signal.signal(signum, handler)
            _active = previous_gate
            _last_received = gate.first
`````

## PAIR 3
FILE: tests/test_interrupt_while_ending.py
KIND: edit_file
old is line 387 at the base; the nearest definition above the change is `note` (line 379).

OLD:
`````text
    assert left_line(run_json(tmp_path)) in capsys.readouterr().err
`````

NEW:
`````text
    assert left_line(run_json(tmp_path)) in capsys.readouterr().err


@no_escape
def test_two_ctrl_c_while_the_gate_closes_give_130(tmp_path, monkeypatch, capsys, sentinel, ctrl_c):
    m, argv, _ = docker_run(tmp_path, monkeypatch)
    _before(monkeypatch, cancel._Gate, "close", lambda: _press(2))
    result = tmp_path / "result.json"
    assert m.main(argv + ["--result-file", str(result)]) == 130
    assert signal.getsignal(signal.SIGINT) is signal.default_int_handler
    out = capsys.readouterr().out
    assert json.loads(out)["status"] == "completed"
    assert json.loads(result.read_text()) == {"exit_code": 0, "stdout": out}    # written before the gate closes
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_interrupt_while_ending.py` (expect `39 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C13: test(run): what other commands may do while a finished run cleans up

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C13 of 22. Briefs C01 to C12 are already in this tree. This brief: tests only: what other commands may do while a finished run removes its container and volume.

Touch ONLY these files: `tests/test_cleanup_window.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_cleanup_window.py`, not `/work/tests/test_cleanup_window.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file is new (`tests/test_cleanup_window.py`): write it with ONE write_file call holding the whole CONTENT of its pair, never in pieces and never with append_file. A later pair that adds to a new file is an edit_file call like every other; never write that file a second time.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_cleanup_window.py
KIND: write_file (NEW file; it does not exist at the base; this is its first part, and the next pairs add the rest with edit_file)

CONTENT:
`````text
"""run.json shows the end while the process still removes the container and the
volume. Each test acts from inside that `volume rm`, with the run's own process
alive, and pins what another command may do in those seconds."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from dirtywork import __main__ as cli, resume, rundir, runs
from dirtywork.procs import Captured
from dirtywork.sandbox.docker_args import repo_label
from dirtywork.sandbox.export import RunArtifacts

from .ending_doubles import docker_run, exported, is_volume_rm, run_json


def _during_volume_rm(tmp_path, monkeypatch, act, *, export=exported):
    """Run to the end, calling `act(data, run_dir)` at the run's `volume rm`;
    docker then says the volume is gone. Returns the run's exit code."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")

    def at(argv, calls):
        if not is_volume_rm(argv):
            return None
        data = run_json(tmp_path)
        assert resume.pid_alive(data["host_pid"])
        act(data, tmp_path / "runs" / data["slug"])
        return Captured(1, b"Error: No such volume: x", False, False)

    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at, export=export)
    return m.main(argv)


def _docker_for_clean(monkeypatch, data, removal: bytes):
    """What `runs clean` sees: its own resources, and `removal` for each rm."""
    def run(argv, **kw):
        if "inspect" in argv:
            labels = f"{data['slug']}\t{repo_label(Path(data['repo']))}"
            return Captured(0, labels.encode(), False, False)
        return Captured(1, removal, False, False)

    monkeypatch.setattr(runs.docker_cli, "run", run)


def _docker_has_nothing(monkeypatch):
    monkeypatch.setattr(runs.docker_cli, "run",
                        lambda argv, **kw: Captured(1, b"Error: No such object: x", False, False))


def _clean(data):
    return cli.main(["runs", "clean", data["slug"]])


def test_resume_is_accepted_after_a_finished_export(tmp_path, monkeypatch):
    def act(data, run_dir):
        prior = resume.load_prior_run(run_dir)
        assert resume.check_resumable(prior, volume_exists=lambda v: True) is None

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0


def test_resume_is_refused_while_an_unexported_volume_exists(tmp_path, monkeypatch, capsys):
    seen = []

    def at(argv, calls):
        if argv[:2] != ["rm", "-f"] or sum(c[:2] == ["rm", "-f"] for c in calls) != 2:
            return None
        data = run_json(tmp_path)
        prior = resume.load_prior_run(tmp_path / "runs" / data["slug"])
        with pytest.raises(resume.ResumeError) as caught:
            resume.check_resumable(prior, volume_exists=lambda v: True)
        seen.append((data["volume"] in str(caught.value), "runs export" in str(caught.value)))

    # An unexported volume is never removed, so the hook is stop()'s `rm -f`.
    m, argv, _ = docker_run(tmp_path, monkeypatch, at=at,
                            export=lambda cfg, **kw: RunArtifacts(export_status="export_failed: x"))
    assert m.main(argv) == 1
    assert seen == [(True, True)]
`````

## PAIR 2
FILE: tests/test_cleanup_window.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
    assert m.main(argv) == 1
    assert seen == [(True, True)]
`````

NEW:
`````text
    assert m.main(argv) == 1
    assert seen == [(True, True)]


def test_runs_export_refuses_the_full_worktree(tmp_path, monkeypatch, capsys):
    codes = []

    def act(data, run_dir):
        (Path(data["worktree"]) / "work.txt").write_text("work")

        def no_docker(*a, **k):
            raise AssertionError("docker was asked")

        monkeypatch.setattr(runs.docker_cli, "run", no_docker)
        capsys.readouterr()
        codes.append(cli.main(["runs", "export", data["slug"]]))
        assert "is not empty" in capsys.readouterr().err

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0
    assert codes == [2]


def test_runs_clean_can_be_repeated_when_docker_is_busy(tmp_path, monkeypatch, capsys):
    def act(data, run_dir):
        _docker_for_clean(monkeypatch, data,
                          b"Error response from daemon: removal of x is already in progress")
        assert _clean(data) == 1
        assert run_dir.exists() and Path(data["worktree"]).exists()
        _docker_has_nothing(monkeypatch)
        assert _clean(data) == 0
        assert not run_dir.exists()

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0


def test_a_run_cleaned_away_meanwhile_still_ends_well(tmp_path, monkeypatch, capsys):
    def act(data, run_dir):
        _docker_has_nothing(monkeypatch)
        assert _clean(data) == 0
        capsys.readouterr()

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0
    out = capsys.readouterr()
    assert json.loads(out.out)["status"] == "completed"
    assert "may still exist" not in out.err
    assert list((tmp_path / "runs").iterdir()) == []


def test_a_verdict_given_meanwhile_stays(tmp_path, monkeypatch, capsys):
    def act(data, run_dir):
        capsys.readouterr()
        assert cli.main(["runs", "verdict", data["slug"], "reject", "--note", "no", "--review-seconds", "5"]) == 0
        capsys.readouterr()

    assert _during_volume_rm(tmp_path, monkeypatch, act) == 0
    assert (run_json(tmp_path)["verdict"], run_json(tmp_path)["note"]) == ("reject", "no")
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_cleanup_window.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_cleanup_window.py` (expect `6 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C14: fix(review): one rule says what a dead run's recorded end means

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C14 of 22. Briefs C01 to C13 are already in this tree. This brief: one function says what a run that is recorded as running becomes when its process is gone, and `runs export` uses it; a run.json that is nested too deeply counts as unreadable.

Touch ONLY these files: `dirtywork/review.py`, `dirtywork/rundir.py`, `dirtywork/runs.py`, `tests/test_review_status.py`, `tests/test_rundir.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/review.py
KIND: edit_file
old is lines 15-18 at the base; the nearest definition above the change is `_terminal_event` (line 15).

OLD:
`````text
def _terminal_event(run_dir):
    """Read complete transcript records; a partial final write is not evidence."""
    end = None
    try:
`````

NEW:
`````text
def transcript_end(run_dir):
    """(the last run_end record or None, the time of the last record or None). Only complete
    records count; a partial final write is not evidence. Raises OSError when there is a
    transcript that cannot be read."""
    end = last = None
    try:
`````

## PAIR 2
FILE: dirtywork/review.py
KIND: edit_file
old is lines 22-24 at the base; the nearest definition above the change is `_terminal_event` (line 15).

OLD:
`````text
            os.close(fd)
            return None
        with os.fdopen(fd, "rb") as source:
`````

NEW:
`````text
            os.close(fd)
            raise OSError("transcript.jsonl is not a regular file")
        with os.fdopen(fd, "rb") as source:
`````

## PAIR 3
FILE: dirtywork/review.py
KIND: edit_file
old is lines 38-43 at the base; the nearest definition above the change is `_terminal_event` (line 15).

OLD:
`````text
                    continue
                if isinstance(event, dict) and event.get("event") == "run_end":
                    end = event
    except OSError:
        pass
    return end
`````

NEW:
`````text
                    continue
                if not isinstance(event, dict):
                    continue
                if event.get("event") == "run_end":
                    end = event
                try:
                    review_timestamp(event.get("ts"))
                except ValueError:
                    continue
                last = event["ts"]
    except FileNotFoundError:
        pass
    return end, last


def _terminal_event(run_dir):
    """The recorded end; None also when the transcript cannot be read, so that a list goes on."""
    try:
        return transcript_end(run_dir)[0]
    except OSError:
        return None
`````

## PAIR 4
FILE: dirtywork/review.py
KIND: edit_file
old is lines 101-103 at the base; the nearest definition above the change is `effective_run_status` (line 90).

OLD:
`````text
            terminal_status = end.get("status")
            status = (terminal_status if isinstance(terminal_status, str)
                      and terminal_status and terminal_status != "running" else "ended")
`````

NEW:
`````text
            terminal_status = end.get("status")
            status = (final_status(terminal_status, end) if isinstance(terminal_status, str)
                      and terminal_status and terminal_status != "running" else "ended")
`````

## PAIR 5
FILE: dirtywork/review.py
KIND: edit_file
old is lines 110-113 at the base; the nearest definition above the change is `effective_run_status` (line 90).

OLD:
`````text
    return status, activity


def review_eligible(status, activity_state):
`````

NEW:
`````text
    return status, activity


def closed_status(data, end=None, *, run_dir=None) -> str:
    """What a run recorded as running becomes when its process is gone: the status its recorded
    end stands for, else `interrupted`. The one rule for `runs end` and `runs export`."""
    status, _ = effective_run_status(data, end, run_dir=run_dir)
    return "interrupted" if status in ("running", "ended") else status


def review_eligible(status, activity_state):
`````

## PAIR 6
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 239-240 at the base; the nearest definition above the change is `read_run_json` (line 238).

OLD:
`````text
    with open(run_dir / "run.json", "r", encoding="utf-8") as fh:
        return json.load(fh)
`````

NEW:
`````text
    with open(run_dir / "run.json", "r", encoding="utf-8") as fh:
        try:
            return json.load(fh)
        except RecursionError:
            raise ValueError("it is nested too deeply") from None
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 25-27 at the base.

OLD:
`````text
from . import rundir, workspace
from .review import effective_run_status, record_note, record_verdict, start_review
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
`````

NEW:
`````text
from . import rundir, workspace
from .review import closed_status, effective_run_status, record_note, record_verdict, start_review
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 210-215 at the base; the nearest definition above the change is `_export_status_update` (line 202). NEW is 3 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    if previous == "running":
        status, _ = effective_run_status(data, run_dir=run_dir)
        if status == "running":
            return "interrupted"
        previous = status
    if export_status == "ok":
`````

NEW:
`````text
    if previous == "running":
        previous = closed_status(data, run_dir=run_dir)
    if export_status == "ok":
`````

## PAIR 9
FILE: tests/test_review_status.py
KIND: edit_file
old is line 165 at the base; the nearest definition above the change is `test_verdict_without_a_note_keeps_the_existing_note` (line 161).

OLD:
`````text
    assert review.record_verdict({"status": "completed"}, "accept", None, 1, NOW)["note"] is None
`````

NEW:
`````text
    assert review.record_verdict({"status": "completed"}, "accept", None, 1, NOW)["note"] is None


T1, T2, T3 = "2026-12-01T10:00:00+00:00", "2026-12-01T10:05:00+00:00", "2026-12-01T10:06:00+00:00"


def _transcript(run_dir, *records, tail=""):
    (run_dir / "transcript.jsonl").write_text("".join(json.dumps(r) + "\n" for r in records) + tail)


@pytest.mark.parametrize("end,means", [
    ({"status": "completed", "export_status": "export_failed: x"}, "export_failed"),
    ({"status": "completed", "finalize_error": "OSError: x"}, "export_failed"),
    ({"status": "completed", "watchdog_violation": "disk", "watchdog_violation_kind": "budget"}, "budget_exceeded"),
    ({"status": "completed", "watchdog_violation": "x", "watchdog_violation_kind": "sandbox_error"}, "sandbox_error"),
    ({"status": "max_turns", "export_status": "export_failed: x"}, "max_turns"),
])
def test_a_recorded_end_means_what_the_run_would_have_written(end, means):
    record = {"event": "run_end", **end}
    assert review.effective_run_status({"status": "running"}, record) == (means, "ended")


def test_transcript_end_gives_the_last_end_and_the_last_time(tmp_path):
    _transcript(tmp_path, {"event": "run_end", "ts": T1, "status": "completed"},
                {"event": "run_end", "ts": T2, "status": "timeout"}, {"event": "note", "ts": T3})
    end, last = review.transcript_end(tmp_path)
    assert (end["status"], last) == ("timeout", T3)


def test_transcript_end_ignores_what_is_not_a_complete_record(tmp_path):
    assert review.transcript_end(tmp_path) == (None, None)     # no file
    _transcript(tmp_path)
    assert review.transcript_end(tmp_path) == (None, None)     # empty
    _transcript(tmp_path, {"event": "a", "ts": T1}, {"event": "b"}, {"event": "c", "ts": "soon"}, [1],
                tail=json.dumps({"event": "run_end", "ts": T2, "status": "completed"}))   # cut off
    assert review.transcript_end(tmp_path) == (None, T1)
    link = tmp_path / "link"
    link.mkdir()
    try:
        (link / "transcript.jsonl").symlink_to(tmp_path / "transcript.jsonl")
    except OSError:
        pytest.skip("symlinks are not available")
    with pytest.raises(OSError):
        review.transcript_end(link)


# ---- closing a run whose process is gone ----

DEAD = {"status": "running", "host_pid": 102}
`````

## PAIR 10
FILE: tests/test_rundir.py
KIND: edit_file
old is line 308 at the base; the nearest definition above the change is `test_iter_run_dirs_is_in_name_order_and_skips_a_folder_without_run_json` (line 303).

OLD:
`````text
    assert [d.name for d in iter_run_dirs(tmp_path)] == ["a", "b"]
`````

NEW:
`````text
    assert [d.name for d in iter_run_dirs(tmp_path)] == ["a", "b"]


def test_run_json_that_is_nested_too_deeply_is_a_value_error(tmp_path: Path):
    (tmp_path / "run.json").write_text("[" * 200_000)
    with pytest.raises(ValueError):
        read_run_json(tmp_path)
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_review_status.py tests/test_rundir.py` (expect `91 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C15: fix(runs): every command judges a process id alike

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C15 of 22. Briefs C01 to C14 are already in this tree. This brief: every command judges a recorded process id by one rule, and a number too large for a process id is not alive.

Touch ONLY these files: `dirtywork/resume.py`, `dirtywork/review.py`, `dirtywork/runs.py`, `tests/test_resume.py`, `tests/test_review_status.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/resume.py`, not `/work/dirtywork/resume.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
5 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 274-277 at the base; the nearest definition above the change is `load_prior_run` (line 245).

OLD:
`````text
    return data


def pid_alive(pid, *, win=None) -> bool:
`````

NEW:
`````text
    return data


def usable_pid(pid) -> bool:
    """Whether `pid` can be the id of a process: a positive integer that the operating system takes."""
    return isinstance(pid, int) and not isinstance(pid, bool) and 0 < pid <= 2 ** 31 - 1


def pid_alive(pid, *, win=None) -> bool:
`````

## PAIR 2
FILE: dirtywork/resume.py
KIND: edit_file
old is lines 281-282 at the base; the nearest definition above the change is `pid_alive` (line 277).

OLD:
`````text
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
`````

NEW:
`````text
    if not usable_pid(pid):
        return False
`````

## PAIR 3
FILE: dirtywork/review.py
KIND: edit_file
old is lines 10-12 at the base.

OLD:
`````text
from .osfs import open_nofollow
from .resume import pid_alive
from datetime import datetime, timezone
`````

NEW:
`````text
from .osfs import open_nofollow
from .resume import pid_alive, usable_pid
from datetime import datetime, timezone
`````

## PAIR 4
FILE: dirtywork/review.py
KIND: edit_file
old is lines 104-107 at the base; the nearest definition above the change is `final_status` (line 63).

OLD:
`````text
    return status


def effective_run_status(data, end=None, *, run_dir=None):
`````

NEW:
`````text
    return status


def process_state(data):
    """"running", "inactive" (gone) or "unconfirmed" (no usable process id) for the run's host process."""
    pid = data.get("host_pid")
    if not usable_pid(pid):
        return "unconfirmed"
    return "running" if pid_alive(pid) else "inactive"


def effective_run_status(data, end=None, *, run_dir=None):
`````

## PAIR 5
FILE: dirtywork/review.py
KIND: edit_file
old is lines 121-125 at the base; the nearest definition above the change is `effective_run_status` (line 107). NEW is 2 lines shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
    if status == "running":
        pid = data.get("host_pid")
        valid_pid = type(pid) is int and 0 < pid <= 2 ** 31 - 1
        activity = "unconfirmed" if not valid_pid else "running" if pid_alive(pid) else "inactive"
    else:
`````

NEW:
`````text
    if status == "running":
        activity = process_state(data)
    else:
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 25-29 at the base.

OLD:
`````text
from . import rundir, workspace
from .review import closed_status, effective_run_status, record_note, record_verdict, start_review
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
                     load_prior_run, no_finished_export, pid_alive, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo, worktree_state_and_later,
`````

NEW:
`````text
from . import rundir, workspace
from .review import (closed_status, effective_run_status, process_state, record_note,
                     record_verdict, start_review)
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
                     load_prior_run, no_finished_export, preflight_run_worktree, stash_dir_for,
                     worktree_belongs_to_repo, worktree_state_and_later,
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 696-698 at the base; the nearest definition above the change is `cmd_export` (line 673).

OLD:
`````text
        return 2
    if data.get("status") == "running" and pid_alive(data.get("host_pid")):
        print(f"error: run '{args.slug}' is still running (pid {data.get('host_pid')}); "
`````

NEW:
`````text
        return 2
    if data.get("status") == "running" and process_state(data) == "running":
        print(f"error: run '{args.slug}' is still running (pid {data.get('host_pid')}); "
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1041-1047 at the base; the nearest definition above the change is `_staleness` (line 1037).

OLD:
`````text
        return True, None
    host_pid = data.get("host_pid")
    if not isinstance(host_pid, int) or isinstance(host_pid, bool):
        return False, "status is 'running' and no host_pid is recorded to check"
    if pid_alive(host_pid):
        return False, f"status is 'running' and its host process ({host_pid}) is alive"
    if force:
`````

NEW:
`````text
        return True, None
    state = process_state(data)
    if state == "unconfirmed":
        return False, "status is 'running' and no usable process id is recorded to check"
    if state == "running":
        return False, f"status is 'running' and its host process ({data['host_pid']}) is alive"
    if force:
`````

## PAIR 9
FILE: tests/test_resume.py
KIND: edit_file
old is line 433 at the base; the nearest definition above the change is `test_build_resume_task_strips_both_markers_so_blocks_never_stack` (line 423).

OLD:
`````text
    assert back_to_plain.startswith("Fix the bug\n\n--- RESUMED RUN ---")
`````

NEW:
`````text
    assert back_to_plain.startswith("Fix the bug\n\n--- RESUMED RUN ---")


def test_a_number_too_large_for_a_process_id_is_not_alive():
    assert pid_alive(2 ** 40) is False
`````

## PAIR 10
FILE: tests/test_review_status.py
KIND: edit_file
old is lines 184-187 at the base; the nearest definition above the change is `test_a_recorded_end_means_what_the_run_would_have_written` (line 182).

OLD:
`````text
    assert review.effective_run_status({"status": "running"}, record) == (means, "ended")


def test_transcript_end_gives_the_last_end_and_the_last_time(tmp_path):
`````

NEW:
`````text
    assert review.effective_run_status({"status": "running"}, record) == (means, "ended")


@pytest.mark.parametrize("pid,state", [
    (101, "running"), (102, "inactive"), (None, "unconfirmed"), (0, "unconfirmed"), (True, "unconfirmed"),
    ("123", "unconfirmed"), (2 ** 31, "unconfirmed")])
def test_process_state(monkeypatch, pid, state):
    monkeypatch.setattr(review, "pid_alive", lambda p: p == 101)
    assert review.process_state({"host_pid": pid}) == state


def test_transcript_end_gives_the_last_end_and_the_last_time(tmp_path):
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_resume.py tests/test_review_status.py` (expect `100 passed, 1 skipped`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C16: feat(review): a run whose process is gone can be closed

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C16 of 22. Briefs C01 to C15 are already in this tree. This brief: a function closes the record of a run that is recorded as running although its process is gone; no command calls it yet.

Touch ONLY these files: `dirtywork/review.py`, `tests/test_review_status.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/review.py`, not `/work/dirtywork/review.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/review.py
KIND: edit_file
old is lines 177-180 at the base; the nearest definition above the change is `start_review` (line 170).

OLD:
`````text
    return {**data, "review_started_at": now.isoformat()}


VERDICTS = ("accept", "reject", "cleanup")
`````

NEW:
`````text
    return {**data, "review_started_at": now.isoformat()}


class NotRunning(ValueError):
    """The record does not say running."""


class StillRunning(ValueError):
    """The run's process is alive."""


def end_dead_run(data, *, run_dir):
    """Close a run that is recorded as running although its process is gone. Changes the status, the
    end time and a missing export status, nothing else."""
    if data.get("status") != "running":
        raise NotRunning(f"it is not recorded as running (status: {data.get('status') or 'none'})")
    state = process_state(data)
    if state == "running":
        raise StillRunning(f"process {data['host_pid']} is alive. If that is not dirtywork, another program "
                           f"may have taken over the number")
    if state == "unconfirmed":
        raise ValueError("no usable process id is recorded, so dirtywork cannot tell whether it still works")
    try:
        end, last = transcript_end(run_dir)
    except OSError as e:
        raise ValueError(f"its transcript cannot be read, so dirtywork cannot tell how it ended: {e}")
    data = {**data, "status": closed_status(data, end)}
    if last:
        data["ended"] = last
    if end and data.get("export_status") is None and isinstance(end.get("export_status"), str):
        data["export_status"] = end["export_status"]
    return data


VERDICTS = ("accept", "reject", "cleanup")
`````

## PAIR 2
FILE: tests/test_review_status.py
KIND: edit_file
old is line 221 at the base; the nearest definition above the change is `test_transcript_end_ignores_what_is_not_a_complete_record` (line 202).

OLD:
`````text
DEAD = {"status": "running", "host_pid": 102}
`````

NEW:
`````text
DEAD = {"status": "running", "host_pid": 102}


def _end(monkeypatch, run_dir, data, *records):
    monkeypatch.setattr(review, "pid_alive", lambda p: p == 101)
    if records:
        _transcript(run_dir, *records)
    return review.end_dead_run(data, run_dir=run_dir)


def test_a_dead_run_becomes_interrupted_at_its_last_entry(tmp_path, monkeypatch):
    data = dict(DEAD, task="t")
    ended = _end(monkeypatch, tmp_path, data, {"event": "run_start", "ts": T1}, {"event": "assistant", "ts": T2})
    assert ended == {**data, "status": "interrupted", "ended": T2}
    assert data == dict(DEAD, task="t")


def test_a_recorded_end_is_taken_over(tmp_path, monkeypatch):
    ended = _end(monkeypatch, tmp_path, DEAD,
                 {"event": "run_end", "ts": T2, "status": "completed", "export_status": "ok"})
    assert ended == {**DEAD, "status": "completed", "ended": T2, "export_status": "ok"}


@pytest.mark.parametrize("recorded", [{}, {"export_status": "export_failed: x"}])
def test_an_export_status_in_the_record_is_kept(tmp_path, monkeypatch, recorded):
    ended = _end(monkeypatch, tmp_path, dict(DEAD, export_status="ok"),
                 {"event": "run_end", "ts": T2, "status": "completed", **recorded})
    assert ended["export_status"] == "ok"


def test_a_run_end_without_a_status_is_not_an_end(tmp_path, monkeypatch):
    assert _end(monkeypatch, tmp_path, DEAD, {"event": "run_end", "ts": T2})["status"] == "interrupted"


def test_a_live_process_wins_over_a_recorded_end(tmp_path, monkeypatch):
    with pytest.raises(review.StillRunning, match="process 101 is alive"):
        _end(monkeypatch, tmp_path, dict(DEAD, host_pid=101), {"event": "run_end", "ts": T2, "status": "completed"})


def test_a_run_without_a_process_id_is_refused(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="no usable process id is recorded") as caught:
        _end(monkeypatch, tmp_path, {"status": "running"})
    assert not isinstance(caught.value, review.StillRunning)


@pytest.mark.parametrize("data,said", [({"status": "completed"}, "status: completed"),
                                       ({"status": "interrupted"}, "status: interrupted"), ({}, "status: none")])
def test_only_running_can_be_ended(tmp_path, monkeypatch, data, said):
    with pytest.raises(ValueError, match=said):
        _end(monkeypatch, tmp_path, data)


def test_a_transcript_that_cannot_be_read_is_not_one_without_an_end(tmp_path, monkeypatch):
    (tmp_path / "transcript.jsonl").mkdir()
    with pytest.raises(ValueError, match="its transcript cannot be read, so .* how it ended"):
        _end(monkeypatch, tmp_path, DEAD)
    assert review.effective_run_status(DEAD, run_dir=tmp_path) == ("running", "inactive")    # `runs list` goes on


def test_verdict_note_and_review_stay(tmp_path, monkeypatch):
    kept = {"verdict": "reject", "note": "n", "verdict_at": T3, "review_started_at": T1, "review_seconds": 5,
            "review_seconds_source": "explicit", "time_to_verdict_s": 9, "worktree": "/w",
            "container": "dw-s", "volume": "dw-s-work"}
    ended = _end(monkeypatch, tmp_path, {**DEAD, **kept}, {"event": "a", "ts": T1})
    assert {k: ended[k] for k in kept} == kept


def test_no_transcript_time_leaves_ended_unset(tmp_path, monkeypatch):
    assert _end(monkeypatch, tmp_path, DEAD, {"event": "a"}) == {**DEAD, "status": "interrupted"}
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_review_status.py` (expect `79 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C17: fix(rundir): the export lock waits a moment, and can be asked about

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C17 of 22. Briefs C01 to C16 are already in this tree. This brief: the export lock waits 0.2 s before it refuses, and a new function says whether the lock is held.

Touch ONLY these files: `dirtywork/rundir.py`, `tests/test_rundir.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/rundir.py`, not `/work/dirtywork/rundir.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 171-173 at the base; the nearest definition above the change is `export_lock` (line 171).

OLD:
`````text
def export_lock(run_dir: Path):
    """Exclusive, non-waiting lock for one `runs export` or `runs clean` of a run at a time.
    A different file from the run.json lock, which update_run_json takes while
`````

NEW:
`````text
def export_lock(run_dir: Path):
    """Exclusive lock for one `runs export` or `runs clean` of a run at a time. It waits 0.2 s, so
    that `runs end`, which only asks whether it is held, does not make another command refuse.
    A different file from the run.json lock, which update_run_json takes while
`````

## PAIR 2
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 174-175 at the base; the nearest definition above the change is `export_lock` (line 171).

OLD:
`````text
    this one is held."""
    return _file_lock(run_dir / ".export.lock", 0, ExportInProgress, "export is in progress")
`````

NEW:
`````text
    this one is held."""
    return _file_lock(run_dir / ".export.lock", 0.2, ExportInProgress, "export is in progress")
`````

## PAIR 3
FILE: dirtywork/rundir.py
KIND: edit_file
old is lines 180-183 at the base; the nearest definition above the change is `export_busy_text` (line 178).

OLD:
`````text
    return f"another 'runs export' or a 'runs clean' of '{slug}' is in progress; wait for it to finish"


def write_json_atomic(path: Path, data) -> None:
`````

NEW:
`````text
    return f"another 'runs export' or a 'runs clean' of '{slug}' is in progress; wait for it to finish"


def export_lock_held(run_dir: Path) -> bool:
    """Whether a `runs export` or `runs clean` of this run is at work. The question takes the lock for
    a moment; False when it cannot be taken for another reason, for then both refuse too."""
    try:
        with export_lock(run_dir):
            return False
    except ExportInProgress:
        return True
    except OSError:
        return False


def write_json_atomic(path: Path, data) -> None:
`````

## PAIR 4
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 4-5 at the base.

OLD:
`````text
import stat
from pathlib import Path
`````

NEW:
`````text
import stat
import threading
import time
from pathlib import Path
`````

## PAIR 5
FILE: tests/test_rundir.py
KIND: edit_file
old is lines 9-10 at the base.

OLD:
`````text
from dirtywork.rundir import (RunDirError, create_run_dir, ensure_bench_dir, ensure_runs_dir,
                              iter_run_dirs, read_run_json, write_run_json)
`````

NEW:
`````text
from dirtywork.rundir import (RunDirError, create_run_dir, ensure_bench_dir, ensure_runs_dir,
                              iter_run_dirs, read_run_json, write_run_json,
                              export_lock)
`````

## PAIR 6
FILE: tests/test_rundir.py
KIND: edit_file
old is line 314 at the base; the nearest definition above the change is `test_run_json_that_is_nested_too_deeply_is_a_value_error` (line 311).

OLD:
`````text
        read_run_json(tmp_path)
`````

NEW:
`````text
        read_run_json(tmp_path)


def test_the_export_lock_waits_a_moment_for_a_holder_that_lets_go(tmp_path: Path):
    held = threading.Event()

    def hold_briefly():
        with export_lock(tmp_path):
            held.set()
            time.sleep(0.05)

    holder = threading.Thread(target=hold_briefly)
    holder.start()
    try:
        assert held.wait(5)
        with export_lock(tmp_path):
            pass
    finally:
        holder.join()
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_rundir.py` (expect `33 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C18: fix(runs): the note on a first run that never started names the whole command

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C18 of 22. Briefs C01 to C17 are already in this tree. This brief: the note on a first run whose worker never started names the whole `runs clean` command, and with files in the worktree it says to look at them or move them first.

Touch ONLY these files: `dirtywork/runs.py`, `tests/test_worker_never_started.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/runs.py`, not `/work/dirtywork/runs.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1489-1491 at the base; the nearest definition above the change is `_keep_volume_why` (line 1470).

OLD:
`````text
            way_on = never_started_way_on(rundir.RUNS_DIR, data, slug)
            return f"{head}; {way_on or 'this run may be removed with --force'}"
    if state in EXPORT_ACCEPTS:
`````

NEW:
`````text
            way_on = never_started_way_on(rundir.RUNS_DIR, data, slug)
            look = "" if state == "pristine" else ", but the worktree is not empty: look at it or move it first"
            return f"{head}; " + (way_on or f"this run may be removed with 'dirtywork runs clean {slug} --force'{look}")
    if state in EXPORT_ACCEPTS:
`````

## PAIR 2
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 20-23 at the base.

OLD:
`````text
LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"


def _transcript(run_dir, *events):
`````

NEW:
`````text
LOOK = " (look at it or move it first: it can hold the only copy of a run's work)"
MAY_GO = "this run may be removed with 'dirtywork runs clean slug1 --force'"


def _transcript(run_dir, *events):
`````

## PAIR 3
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 229-231 at the base; the nearest definition above the change is `test_a_plain_clean_keeps_the_volume_of_a_first_run_that_never_started` (line 225).

OLD:
`````text
    assert rc == 1
    assert f"skip-volume: 'dw-slug1-work': {_copy_of()}; this run may be removed with --force\n" in out
    assert "runs export" not in out
`````

NEW:
`````text
    assert rc == 1
    assert f"skip-volume: 'dw-slug1-work': {_copy_of()}; {MAY_GO}\n" in out
    assert "runs export" not in out
`````

## PAIR 4
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 235-238 at the base; the nearest definition above the change is `test_a_plain_clean_keeps_the_volume_of_a_first_run_that_never_started` (line 225).

OLD:
`````text
    assert len(_volume_rms(fake)) == 1 and not run_dir.exists()


@pytest.mark.parametrize("run_between", [False, True])
`````

NEW:
`````text
    assert len(_volume_rms(fake)) == 1 and not run_dir.exists()


def test_with_files_in_the_worktree_of_such_a_run_the_advice_is_to_look_first(tmp_path, repo, monkeypatch, capsys):
    wt, _, fake = _run(tmp_path, repo, monkeypatch)
    (wt / "mine.txt").write_text("put there by hand\n")
    rc, out = _clean(capsys)
    assert rc == 1 and _volume_rms(fake) == []
    assert f"{_copy_of()}; {MAY_GO}, but the worktree is not empty: look at it or move it first\n" in out


@pytest.mark.parametrize("run_between", [False, True])
`````

## PAIR 5
FILE: tests/test_worker_never_started.py
KIND: edit_file
old is lines 267-269 at the base; the nearest definition above the change is `test_a_dead_run_that_never_started_is_not_sent_to_export` (line 264).

OLD:
`````text
    assert (f"skip: 'slug1': status is 'running' with a dead host process; docker volume "
            f"dw-slug1-work still exists: {_copy_of()}; this run may be removed with --force (--force "
            f"confirms the cleanup; it skips the check") in out
`````

NEW:
`````text
    assert (f"skip: 'slug1': status is 'running' with a dead host process; docker volume "
            f"dw-slug1-work still exists: {_copy_of()}; {MAY_GO} (--force "
            f"confirms the cleanup; it skips the check") in out
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_worker_never_started.py` (expect `58 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C19: feat(runs): runs end closes a run whose process is gone

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C19 of 22. Briefs C01 to C18 are already in this tree. This brief: the new command `runs end` closes a run that is recorded as running although its process is gone, and deletes nothing; with the first tests of it.

Touch ONLY these files: `dirtywork/__main__.py`, `dirtywork/runs.py`, `tests/test_runs_end.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/__main__.py`, not `/work/dirtywork/__main__.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below. One file is new (`tests/test_runs_end.py`): write it with ONE write_file call holding the whole CONTENT of its pair, never in pieces and never with append_file. A later pair that adds to a new file is an edit_file call like every other; never write that file a second time.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/__main__.py
KIND: edit_file
old is lines 1203-1205 at the base; the nearest definition above the change is `_add_runs_parsers` (line 1174).

OLD:
`````text
    clean_p.add_argument("--force", action="store_true", default=False)

    review_p = runs_sub.add_parser("review-start", help="start timing review of a finished run")
`````

NEW:
`````text
    clean_p.add_argument("--force", action="store_true", default=False)

    end_p = runs_sub.add_parser(
        "end", help="close a run that is recorded as running although its process is gone; deletes nothing")
    end_p.add_argument("slug", nargs="?", default=None, help="the run to close")
    end_p.add_argument("--all", action="store_true", default=False,
                       help="close every such run; skips a run whose process is alive")

    review_p = runs_sub.add_parser("review-start", help="start timing review of a finished run")
`````

## PAIR 2
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 25-28 at the base.

OLD:
`````text
from . import rundir, workspace
from .review import (closed_status, effective_run_status, process_state, record_note,
                     record_verdict, start_review)
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
`````

NEW:
`````text
from . import rundir, workspace
from .review import (NotRunning, StillRunning, closed_status, effective_run_status, end_dead_run, process_state,
                     record_note, record_verdict, start_review)
from .resume import (EXPORT_ACCEPTS, ResumeError, earlier_content_note, find_stashes, finish_by_hand_note,
`````

## PAIR 3
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1017-1021 at the base; the nearest definition above the change is `dispatch` (line 1015).

OLD:
`````text
    entry to this table and one parser block in `__main__._add_runs_parsers`."""
    if args.runs_cmd == "clean":
        if not args.all and not args.slug:
            print("error: 'runs clean' needs a slug or --all", file=sys.stderr)
            return 2
`````

NEW:
`````text
    entry to this table and one parser block in `__main__._add_runs_parsers`."""
    if args.runs_cmd in ("clean", "end"):
        if not args.all and not args.slug:
            print(f"error: 'runs {args.runs_cmd}' needs a slug or --all", file=sys.stderr)
            return 2
`````

## PAIR 4
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1022-1024 at the base; the nearest definition above the change is `dispatch` (line 1015).

OLD:
`````text
        if args.all and args.slug:
            print("error: 'runs clean' takes a slug or --all, not both", file=sys.stderr)
            return 2
`````

NEW:
`````text
        if args.all and args.slug:
            print(f"error: 'runs {args.runs_cmd}' takes a slug or --all, not both", file=sys.stderr)
            return 2
`````

## PAIR 5
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1029-1030 at the base; the nearest definition above the change is `dispatch` (line 1015).

OLD:
`````text
        "clean": cmd_clean,
        "verdict": cmd_verdict,
`````

NEW:
`````text
        "clean": cmd_clean,
        "end": cmd_end,
        "verdict": cmd_verdict,
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1505-1508 at the base; the nearest definition above the change is `_keep_volume_why` (line 1470).

OLD:
`````text
            f"-- run it to see why")


def _clean_one(slug: str, *, keep_transcript: bool, force: bool) -> list:
`````

NEW:
`````text
            f"-- run it to see why")


def _chosen_slugs(args) -> list:
    """The runs a command that takes a slug or --all is about."""
    return [d.name for d in rundir.iter_run_dirs(rundir.RUNS_DIR)] if args.all else [args.slug]


def cmd_end(args) -> int:
    """Close runs that are recorded as running although their process is gone. Deletes nothing, asks
    Docker nothing, and does not wait for an export of the same run: that writes other fields, and the
    status comes out the same whichever is first (closed_status)."""
    failed = said = False
    for slug in _chosen_slugs(args):
        try:
            run_dir, data = _open_run(slug)
            if args.all and data.get("status") != "running":
                continue
            # Asked first: an export that finishes before run.json is read again has closed the run itself.
            busy = rundir.export_lock_held(run_dir)
            data = rundir.update_run_json(run_dir, lambda current: end_dead_run(current, run_dir=run_dir))
        except (RunsError, OSError, ValueError) as e:
            if args.all and isinstance(e, NotRunning):
                continue                # it ended between the look and the write: nothing to close
            if args.all and isinstance(e, StillRunning):
                print(f"skip: '{slug}': {e}")
                said = True
                continue
            print(f"error: cannot end '{slug}': {e}", file=sys.stderr)
            failed = True
            continue
        said = True
        print(f"ended '{slug}' as {data['status']}")
        if busy:
            print(f"note: '{slug}': {rundir.export_busy_text(slug)} before you do anything with the "
                  f"volume or the worktree")
        elif no_finished_export(data):
            print(f"note: '{slug}': if docker volume {data['volume']} still exists: "
                  f"{_keep_volume_why(slug, data)}")
    if args.all and not said and not failed:
        print("no run to end")
    return 2 if failed else 0


def _clean_one(slug: str, *, keep_transcript: bool, force: bool) -> list:
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1574-1578 at the base; the nearest definition above the change is `cmd_clean` (line 1574). NEW is 1 line shorter than OLD: the lines of OLD that are not in NEW go away; do not keep them.

OLD:
`````text
def cmd_clean(args) -> int:
    slugs = ([d.name for d in rundir.iter_run_dirs(rundir.RUNS_DIR)] if args.all else [args.slug])
    any_skipped = False
    for slug in slugs:
        for action, detail in _clean_one(slug, keep_transcript=args.keep_transcript,
`````

NEW:
`````text
def cmd_clean(args) -> int:
    any_skipped = False
    for slug in _chosen_slugs(args):
        for action, detail in _clean_one(slug, keep_transcript=args.keep_transcript,
`````

## PAIR 8
FILE: tests/test_runs_end.py
KIND: write_file (NEW file; it does not exist at the base; this is its first part, and the next pairs add the rest with edit_file)

CONTENT:
`````text
"""`dirtywork runs end`: close a run that is recorded as running although its
process is gone. It deletes nothing and never asks Docker."""
from __future__ import annotations

import json
import os
import shutil

import pytest

from dirtywork import __main__ as cli, review, rundir, runs
from dirtywork.dashboard_data import RunStore

DEAD, ALIVE = 4242, 777
T1, T2 = "2026-12-01T10:00:00+00:00", "2026-12-01T10:05:00+00:00"
EVENTS = ({"event": "run_start", "ts": T1}, {"event": "assistant", "ts": T2})


@pytest.fixture
def store(tmp_path, monkeypatch):
    """add(slug, events=, **run_json_fields) -> (run_dir, data). Pid 777 is alive."""
    monkeypatch.setattr(rundir, "RUNS_DIR", tmp_path / "runs")
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == ALIVE)

    def no_docker(*a, **k):
        raise AssertionError("docker was asked")

    monkeypatch.setattr(runs.docker_cli, "run", no_docker)

    def add(slug, events=EVENTS, **fields):
        run_dir = tmp_path / "runs" / slug
        run_dir.mkdir(parents=True)
        worktree = tmp_path / "wt" / slug
        worktree.mkdir(parents=True)
        (worktree / ".git").write_text("gitdir: x")
        data = {"slug": slug, "status": "running", "host_pid": DEAD, "started": T1, "repo": str(tmp_path),
                "worktree": str(worktree), "sandbox": "docker", "volume": f"dw-{slug}-work",
                "container": f"dw-{slug}", **fields}
        (run_dir / "run.json").write_text(json.dumps(data))
        (run_dir / "transcript.jsonl").write_text("".join(json.dumps(e) + "\n" for e in events))
        return run_dir, data

    return add


def _record(run_dir):
    return json.loads((run_dir / "run.json").read_text())


def _end(*args):
    return cli.main(["runs", "end", *args])


def _tree(path):
    return sorted(str(p.relative_to(path)) for p in path.rglob("*"))


def test_end_closes_a_dead_run_and_deletes_nothing(tmp_path, store, capsys):
    run_dir, data = store("a")
    before = [p for p in _tree(tmp_path) if not p.endswith(".lock")]
    assert _end("a") == 0
    assert _record(run_dir) == {**data, "status": "interrupted", "ended": T2}
    assert set(before) <= set(_tree(tmp_path))
    assert capsys.readouterr().out.startswith("ended 'a' as interrupted\n")
`````

## PAIR 9
FILE: tests/test_runs_end.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
    assert set(before) <= set(_tree(tmp_path))
    assert capsys.readouterr().out.startswith("ended 'a' as interrupted\n")
`````

NEW:
`````text
    assert set(before) <= set(_tree(tmp_path))
    assert capsys.readouterr().out.startswith("ended 'a' as interrupted\n")


@pytest.mark.parametrize("content", ["empty", "full", "missing"])
def test_the_volume_line_names_the_next_command(tmp_path, store, capsys, content):
    _, data = store("a")
    worktree = tmp_path / "wt" / "a"
    if content == "full":
        (worktree / "work.txt").write_text("work")
    if content == "missing":
        shutil.rmtree(worktree)
    assert _end("a") == 0
    lines = capsys.readouterr().out.splitlines()
    assert len(lines) == 2
    note = lines[1]
    assert note.startswith("note: 'a': if docker volume dw-a-work still exists: ")
    assert "may hold the only copy" in note and "runs export a" in note
    if content == "full":
        assert "move everything except the .git file" in note and "remove the volume" in note
    if content == "missing":
        assert "docker run --rm" in note


@pytest.mark.parametrize("fields,events", [
    ({"export_status": "ok"}, EVENTS),
    ({}, ({"event": "run_end", "ts": T2, "status": "completed", "export_status": "ok"},)),
    ({"sandbox": "none", "volume": None, "container": None}, EVENTS),
], ids=["record", "transcript", "host"])
def test_no_volume_line_after_a_finished_export(store, capsys, fields, events):
    store("a", events=events, **fields)
    assert _end("a") == 0
    assert len(capsys.readouterr().out.splitlines()) == 1


@pytest.mark.parametrize("case,said", [
    ("alive", f"process {ALIVE} is alive"), ("no-pid", "no usable process id is recorded"),
    ("ended", "it is not recorded as running (status: completed)"), ("unknown", "nope"),
    ("broken", "cannot read run.json")])
def test_end_refuses(store, capsys, case, said):
    fields = {"alive": {"host_pid": ALIVE}, "no-pid": {"host_pid": None}, "ended": {"status": "completed"}}
    run_dir, _ = store("a", **fields.get(case, {}))
    if case == "broken":
        (run_dir / "run.json").write_text("{")
    before = (run_dir / "run.json").read_bytes()
    assert _end("nope" if case == "unknown" else "a") == 2
    out = capsys.readouterr()
    assert out.out == "" and out.err.count("\n") == 1
    assert out.err.startswith("error: ") and said in out.err
    assert (run_dir / "run.json").read_bytes() == before
`````

## VERIFY
1. Run exactly this command with the bash tool. It makes the new file end with exactly one newline character and changes nothing else:

`````text
python3 -c "import pathlib; [p.write_bytes(p.read_bytes().rstrip() + bytes([10])) for p in map(pathlib.Path, ['tests/test_runs_end.py'])]"
`````

2. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_runs_end.py` (expect `12 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C20: test(runs): more cases of runs end

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C20 of 22. Briefs C01 to C19 are already in this tree. This brief: tests only: more cases of `runs end`.

Touch ONLY these files: `tests/test_runs_end.py`.
Use paths relative to the working directory, with no leading slash: `tests/test_runs_end.py`, not `/work/tests/test_runs_end.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
One file exists: NEVER write_file or append_file on it; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: tests/test_runs_end.py
KIND: edit_file
old is line 112 at the base; the nearest definition above the change is `test_end_refuses` (line 102).

OLD:
`````text
    assert (run_dir / "run.json").read_bytes() == before
`````

NEW:
`````text
    assert (run_dir / "run.json").read_bytes() == before


def test_a_verdict_stays_and_the_acceptance_rate_does_not_move(tmp_path, store):
    run_dir, _ = store("a", verdict="reject", note="n", review_seconds=5)

    def outcome():
        summary = RunStore(tmp_path / "runs").snapshot()["summary"]
        return {k: summary[k] for k in ("reviewed", "accepted", "rejected", "acceptance_rate")}

    before = outcome()
    assert before["rejected"] == 1
    assert _end("a") == 0
    assert outcome() == before
    assert (_record(run_dir)["verdict"], _record(run_dir)["note"], _record(run_dir)["review_seconds"]) == (
        "reject", "n", 5)


def test_end_of_a_resumed_and_of_a_resuming_run(store):
    first, a = store("a", resumed_by="b")
    second, b = store("b", resumed_from="a")
    assert _end("a") == 0
    assert _record(first) == {**a, "status": "interrupted", "ended": T2}
    assert _record(second) == b
    assert _end("b") == 0
    assert _record(second)["resumed_from"] == "a"


def test_end_all_closes_every_dead_run(store, capsys):
    a, _ = store("a")
    b, live = store("b", host_pid=ALIVE)
    c, done = store("c", status="completed")
    d, _ = store("d")
    assert _end("--all") == 0
    out = capsys.readouterr()
    assert [_record(a)["status"], _record(d)["status"]] == ["interrupted"] * 2
    assert (_record(b), _record(c)) == (live, done)
    assert out.out.count("ended '") == 2 and f"skip: 'b': process {ALIVE} is alive" in out.out
    assert "'c'" not in out.out + out.err


@pytest.mark.parametrize("text", ["{", "[" * 200_000], ids=["cut-off", "nested"])
def test_end_all_goes_on_after_a_broken_record(store, capsys, text):
    broken, _ = store("a")
    (broken / "run.json").write_text(text)
    other, _ = store("b")
    assert _end("--all") == 2
    assert _record(other)["status"] == "interrupted"
    assert capsys.readouterr().err.count("error: cannot end 'a': cannot read run.json") == 1


@pytest.mark.parametrize("runs_there", [False, True])
def test_end_all_with_nothing_to_do(store, capsys, runs_there):
    if runs_there:
        store("a", status="completed")
    assert _end("--all") == 0
    assert capsys.readouterr().out == "no run to end\n"


def test_end_needs_a_slug_or_all_not_both(store, capsys):
    assert _end() == 2
    assert "'runs end' needs a slug or --all" in capsys.readouterr().err
    assert _end("a", "--all") == 2
    assert "'runs end' takes a slug or --all, not both" in capsys.readouterr().err
    assert cli.main(["runs", "clean"]) == 2
    assert capsys.readouterr().err == "error: 'runs clean' needs a slug or --all\n"


def test_the_help_explains_slug_and_all(capsys):
    with pytest.raises(SystemExit):
        _end("--help")
    text = " ".join(capsys.readouterr().out.split())
    assert "slug the run to close" in text and "skips a run whose process is alive" in text
`````

## PAIR 2
FILE: tests/test_runs_end.py
KIND: edit_file
old is the end of the text that the pair before this one added; NEW repeats it and goes on after it.

OLD:
`````text
    text = " ".join(capsys.readouterr().out.split())
    assert "slug the run to close" in text and "skips a run whose process is alive" in text
`````

NEW:
`````text
    text = " ".join(capsys.readouterr().out.split())
    assert "slug the run to close" in text and "skips a run whose process is alive" in text


@pytest.mark.parametrize("pid", [None, "4242", 4242.0, True, 0, -5, 2 ** 40])
def test_end_and_clean_judge_a_process_id_alike(store, capsys, pid):
    run_dir, data = store("a", host_pid=pid)
    assert _end("a") == 2
    assert cli.main(["runs", "clean", "a", "--force"]) == 1
    out = capsys.readouterr()
    assert "no usable process id is recorded" in out.err and "no usable process id is recorded" in out.out
    assert _record(run_dir) == data


@pytest.mark.parametrize("target,code", [("a", 2), ("--all", 0)])
def test_a_run_that_writes_its_own_end_meanwhile_keeps_it(store, monkeypatch, capsys, target, code):
    run_dir, _ = store("a")

    def finishing(pid):
        rundir.update_run_json(run_dir, lambda c: {**c, "status": "completed", "ended": "its own"})
        return False

    monkeypatch.setattr(review, "pid_alive", finishing)
    assert _end(target) == code
    assert (_record(run_dir)["status"], _record(run_dir)["ended"]) == ("completed", "its own")
    out = capsys.readouterr()
    assert "ended '" not in out.out and ("not recorded as running" in out.err) == (code == 2)


def test_a_run_that_is_just_starting_is_left_alone(tmp_path, store, monkeypatch, capsys):
    empty = tmp_path / "runs" / "starting"
    empty.mkdir(parents=True)
    assert _end("--all") == 0
    assert capsys.readouterr().out == "no run to end\n"
    monkeypatch.setattr(review, "pid_alive", lambda pid: pid == os.getpid())
    run_dir, _ = store("a", host_pid=os.getpid())
    before = (run_dir / "run.json").read_bytes()
    assert _end("a") == 2
    assert (run_dir / "run.json").read_bytes() == before


@pytest.mark.parametrize("fields", [{}, {"resumed_from": "b"}], ids=["first-run", "resume"])
def test_the_note_during_an_export_says_only_to_wait(tmp_path, store, capsys, fields):
    run_dir, _ = store("a", **fields)
    (tmp_path / "wt" / "a" / "part1.txt").write_text("half of the export")
    with rundir.export_lock(run_dir):
        assert _end("a") == 0
    assert capsys.readouterr().out.splitlines() == [
        "ended 'a' as interrupted",
        f"note: 'a': {rundir.export_busy_text('a')} before you do anything with the volume or the worktree"]


@pytest.mark.parametrize("end_first", [True, False])
@pytest.mark.parametrize("export", ["ok", "export_failed: x"])
@pytest.mark.parametrize("recorded", [{"status": "completed"}, {}, None], ids=["completed", "no-status", "no-end"])
def test_end_and_export_agree_in_either_order(store, end_first, export, recorded):
    events = EVENTS if recorded is None else ({"event": "run_end", "ts": T2, **recorded},)
    run_dir, _ = store("a", events=events)

    def export_writes(current):     # what `runs export` writes when it finishes
        return {**current, "status": runs._export_status_update(current, run_dir, export),
                "export_status": export}

    with rundir.export_lock(run_dir):       # `runs end` must not wait for it
        if end_first:
            assert _end("a") == 0
            rundir.update_run_json(run_dir, export_writes)
        else:
            rundir.update_run_json(run_dir, export_writes)
            assert _end("a") == 2       # the export closed the run already
    expected = {"ok": "completed", "export_failed: x": "export_failed"}[export] if recorded else "interrupted"
    assert _record(run_dir)["status"] == expected
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_runs_end.py` (expect `45 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C21: fix(runs): runs end never ends in a traceback; the contract describes it

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C21 of 22. Briefs C01 to C20 are already in this tree. This brief: `runs end` prints an error line instead of a traceback when the runs cannot be listed or a record has a field of the wrong type, its note does not name `runs export` for a run that never started, and the contract describes `runs end` and a Ctrl-C while a run is ending.

Touch ONLY these files: `dirtywork/contract/machine-contract.md`, `dirtywork/runs.py`, `tests/test_contract.py`, `tests/test_runs_end.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/contract/machine-contract.md`, not `/work/dirtywork/contract/machine-contract.md`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and Markdown and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
4 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 70-72 at the base.

OLD:
`````text
`main`, on a Ctrl-C before `run.json` exists, or on the last-resort exit path
of `main` (see "Exit codes"). A SIGTERM or SIGHUP before the run has a slug
does write it, with `exit_code` 143 or 129 and an empty `stdout`. If stdout can
`````

NEW:
`````text
`main`, on a Ctrl-C before `run.json` exists, or on the last-resort exit path
of `main`, which a second Ctrl-C while a run is ending takes (a file written
before it stays; see "Exit codes"). A SIGTERM or SIGHUP before the run has a slug
does write it, with `exit_code` 143 or 129 and an empty `stdout`. If stdout can
`````

## PAIR 2
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 76-78 at the base.

OLD:
`````text
exit code stay as they were.

`dirtywork runs review-start <slug>` starts review timing for a non-running run
`````

NEW:
`````text
exit code stay as they were.

`run.json` can show a run's end before this file exists and before the process
has ended: the container and the volume are removed after the end is recorded,
and that can take minutes when Docker does not answer. Wait for the process to
end or for this file, not for `run.json`.

`dirtywork runs review-start <slug>` starts review timing for a non-running run
`````

## PAIR 3
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 115-117 at the base.

OLD:
`````text
shows the same value in an `ACTIVITY_STATE` column.

`dashboard` runs until Ctrl-C (exit 0), prints its local URL and records directory
`````

NEW:
`````text
shows the same value in an `ACTIVITY_STATE` column.

`dirtywork runs end <slug>`, or `dirtywork runs end --all`, closes a run that is
recorded as `running` although its process is gone (after a hard kill or a power
cut, for example). It deletes nothing and does not ask Docker. The status
becomes the end the transcript records, else `interrupted`; `ended` becomes the
time of the last transcript entry and stays unset when there is none;
`export_status` is taken from the recorded end when `run.json` has none.
Verdict, note, review times, worktree, container and volume stay as they are.
It prints `ended '<slug>' as <status>`, and for a run that names a volume and
has no finished export one `note:` line, which says that the volume may hold
work and what to do next. While a `runs export` or a `runs clean` of the run is at
work, the line only says to wait for it. Exit 0: the run was closed; with `--all`, every run
whose process is gone was closed, and runs whose process is alive were skipped with
a `skip:` line; `no run to end` when there was neither. Exit 2: no slug and no
`--all`, or both; there is no run with that slug; the run's process is alive, no usable process id is
recorded, the run is not recorded as `running`, its transcript is there but
cannot be read, a `run.json` cannot be read or written, or what to do with the
volume of a closed run cannot be worked out (`--all` goes on with the other
runs); or the runs cannot be listed, and none is closed. A process id that another program has
taken over counts as alive, and the message names it.

`dashboard` runs until Ctrl-C (exit 0), prints its local URL and records directory
`````

## PAIR 4
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 565-569 at the base.

OLD:
`````text
  `interrupted`, with the same JSON, from the moment `run.json` exists until the
  run has its result. The container is removed and the worktree is kept. Two
  cases remove the worktree and branch a new run created: a Ctrl-C before the
  sandbox has started, and a sandbox that fails to start (`sandbox_error`). Any
  other error before the
`````

NEW:
`````text
  `interrupted`, with the same JSON, from the moment `run.json` exists until the
  run has its result. The worktree is kept and the container is removed. Two
  cases remove the worktree and branch a new run created: a Ctrl-C before the
  sandbox has started, and a sandbox that fails to start (`sandbox_error`). A
  Ctrl-C while git removes them can leave them behind. Any
  other error before the
`````

## PAIR 5
FILE: dirtywork/contract/machine-contract.md
KIND: edit_file
old is lines 571-576 at the base.

OLD:
`````text
  refusal while a signal is held still exits `2`. A Ctrl-C is still a traceback
  with no JSON in two short windows, and `run.json` then stays `running`: just
  after `run.json` is first written, and after the run has its result, while the
  container is removed and the final `run.json` update is written. A Ctrl-C
  after that update, while the JSON is printed, is a traceback too.
- `128 + N` (`143` for SIGTERM, `129` for SIGHUP): the signal came before the
`````

NEW:
`````text
  refusal while a signal is held still exits `2`. A Ctrl-C is still a traceback
  with no JSON in two very short windows: just after `run.json` is first written,
  and when an error has just ended the run and its export has not started.
  `run.json` then stays `running`.
- A Ctrl-C while a run is ending, which is after its export: the run's end is
  written to `run.json` first, then the container and the volume are removed,
  then the JSON is printed. The first Ctrl-C changes neither the status nor the
  exit code. It stops the removal, so the container and the volume may be left;
  one stderr line names a volume that may be left (not with `--keep-volume`
  after a finished export). The same line appears when Docker refuses to remove
  the volume or does not answer. After a finished export, `dirtywork runs clean
  <slug>` removes what is left; otherwise it keeps the volume and says why. The
  JSON of a failed run is also printed after the removal. In the last moment of
  the process, when the JSON and the `--result-file` are complete, a Ctrl-C can
  still end it by the signal or with a traceback.
- `130`: a second Ctrl-C while a run is ending. The command ends at once, without
  a traceback; a volume that may be left is named as above. The record in
  `run.json` is complete, except in the unlikely case that it could not be
  written. stdout may be empty or cut short, and the `--result-file` may be
  missing. One that this command wrote before the second Ctrl-C stays: it is
  complete and holds the exit code the run had earned.
- `128 + N` (`143` for SIGTERM, `129` for SIGHUP): the signal came before the
`````

## PAIR 6
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1483-1485 at the base; the nearest definition above the change is `_keep_volume_why` (line 1471).

OLD:
`````text
            pass
    if worker_never_started(Path(rundir.RUNS_DIR) / slug, data):
        earlier = data.get("resumed_from")
`````

NEW:
`````text
            pass
    never_started = worker_never_started(Path(rundir.RUNS_DIR) / slug, data)
    if never_started:
        earlier = data.get("resumed_from")
`````

## PAIR 7
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1488-1490 at the base; the nearest definition above the change is `_keep_volume_why` (line 1471).

OLD:
`````text
        head = f"the worker of this run never started, so this volume can hold {holds}"
        if state not in (None, "missing"):  # the worktree is there
            way_on = never_started_way_on(rundir.RUNS_DIR, data, slug)
`````

NEW:
`````text
        head = f"the worker of this run never started, so this volume can hold {holds}"
        if state is None:  # no worktree to look at, and `runs export` refuses this run anyway
            return head
        if state != "missing":  # the worktree is there
            way_on = never_started_way_on(rundir.RUNS_DIR, data, slug)
`````

## PAIR 8
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1498-1501 at the base; the nearest definition above the change is `_keep_volume_why` (line 1471).

OLD:
`````text
    if state == "missing":
        return (f"{head}. The worktree is gone, so 'dirtywork runs export {slug}' has nothing to export "
                f"into; the volume can be looked into with 'docker run --rm -v {data['volume']}:/work:ro "
                f"{data.get('image') or docker_args.DEFAULT_IMAGE} ls -la /work'")
`````

NEW:
`````text
    if state == "missing":
        no_export = "" if never_started else f", so 'dirtywork runs export {slug}' has nothing to export into"
        return (f"{head}. The worktree is gone{no_export}; the volume can be looked into with 'docker run --rm -v {data['volume']}:/work:ro "
                f"{data.get('image') or docker_args.DEFAULT_IMAGE} ls -la /work'")
`````

## PAIR 9
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1518-1520 at the base; the nearest definition above the change is `cmd_end` (line 1514).

OLD:
`````text
    failed = said = False
    for slug in _chosen_slugs(args):
        try:
`````

NEW:
`````text
    failed = said = False
    try:
        slugs = _chosen_slugs(args)
    except OSError as e:
        print(f"error: cannot list the runs: {e}", file=sys.stderr)
        return 2
    for slug in slugs:
        try:
`````

## PAIR 10
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1526-1528 at the base; the nearest definition above the change is `cmd_end` (line 1514).

OLD:
`````text
            data = rundir.update_run_json(run_dir, lambda current: end_dead_run(current, run_dir=run_dir))
        except (RunsError, OSError, ValueError) as e:
            if args.all and isinstance(e, NotRunning):
`````

NEW:
`````text
            data = rundir.update_run_json(run_dir, lambda current: end_dead_run(current, run_dir=run_dir))
        except (RunsError, OSError, TypeError, ValueError) as e:
            if args.all and isinstance(e, NotRunning):
`````

## PAIR 11
FILE: dirtywork/runs.py
KIND: edit_file
old is lines 1538-1545 at the base; the nearest definition above the change is `cmd_end` (line 1514).

OLD:
`````text
        print(f"ended '{slug}' as {data['status']}")
        if busy:
            print(f"note: '{slug}': {rundir.export_busy_text(slug)} before you do anything with the "
                  f"volume or the worktree")
        elif no_finished_export(data):
            print(f"note: '{slug}': if docker volume {data['volume']} still exists: "
                  f"{_keep_volume_why(slug, data)}")
    if args.all and not said and not failed:
`````

NEW:
`````text
        print(f"ended '{slug}' as {data['status']}")
        try:
            if busy:
                print(f"note: '{slug}': {rundir.export_busy_text(slug)} before you do anything with the "
                      f"volume or the worktree")
            elif no_finished_export(data):
                print(f"note: '{slug}': if docker volume {data['volume']} still exists: "
                      f"{_keep_volume_why(slug, data)}")
        except (OSError, TypeError) as e:   # a field with a wrong type, a folder that cannot be read
            print(f"error: '{slug}' is ended, but what to do with docker volume {data.get('volume')} cannot "
                  f"be worked out; it may hold work: {e}", file=sys.stderr)
            failed = True
    if args.all and not said and not failed:
`````

## PAIR 12
FILE: tests/test_contract.py
KIND: edit_file
old is lines 364-365 at the base.

OLD:
`````text
    for needle in needles:
        assert needle in text, needle
`````

NEW:
`````text
    for needle in needles:
        assert needle in text, needle


def test_machine_contract_names_runs_end_and_130():
    text = contract.read("machine-contract.md")
    assert "`dirtywork runs end <slug>`" in text and "- `130`: a second Ctrl-C" in text
    assert "two short windows" not in text
    assert "no `--result-file` is written" not in text      # one that came before the second Ctrl-C stays
`````

## PAIR 13
FILE: tests/test_runs_end.py
KIND: edit_file
old is line 254 at the base; the nearest definition above the change is `export_writes` (line 242).

OLD:
`````text
    assert _record(run_dir)["status"] == expected
`````

NEW:
`````text
    assert _record(run_dir)["status"] == expected


def test_the_lock_is_asked_before_the_record_is_written(store, monkeypatch, capsys):
    run_dir, _ = store("a")

    def an_export_that_just_finishes(d):
        rundir.update_run_json(d, lambda c: {**c, "status": "completed", "export_status": "ok"})
        return True

    monkeypatch.setattr(rundir, "export_lock_held", an_export_that_just_finishes)
    assert _end("a") == 2
    assert capsys.readouterr().out == ""
    assert _record(run_dir)["status"] == "completed"


def test_end_all_leaves_no_lock_file_for_a_run_that_is_not_running(store):
    done, _ = store("a", status="completed")
    assert _end("--all") == 0
    assert not (done / ".export.lock").exists()


@pytest.mark.parametrize("fields", [{}, {"resumed_from": "s0"}], ids=["first-run", "resume"])
@pytest.mark.parametrize("there", [True, False], ids=["worktree", "gone"])
def test_the_note_of_a_run_that_never_started_does_not_name_runs_export(tmp_path, store, capsys, fields, there):
    store("a", events=(), **fields)
    if not there:
        shutil.rmtree(tmp_path / "wt" / "a")
    assert _end("a") == 0
    note = capsys.readouterr().out.splitlines()[1]
    assert note.startswith("note: 'a': if docker volume dw-a-work still exists: the worker of this run never started")
    assert "runs export" not in note
    assert "--force" not in note.replace("'dirtywork runs clean a --force'", "")     # runs end has no --force


def test_the_note_of_a_run_that_never_started_and_names_no_worktree(store, capsys):
    store("a", events=(), worktree="")
    assert _end("a") == 0
    assert capsys.readouterr().out == (
        "ended 'a' as interrupted\nnote: 'a': if docker volume dw-a-work still exists: the worker of this run "
        "never started, so this volume can hold only a copy of the repository\n")


@pytest.mark.parametrize("target", ["a", "--all"])
def test_runs_that_cannot_be_listed_give_one_error_line(store, monkeypatch, capsys, target):
    def denied(*_args):
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(runs, "_chosen_slugs", denied)
    assert _end(target) == 2
    out = capsys.readouterr()
    assert out.out == "" and out.err.startswith("error: cannot list the runs: ") and out.err.count("\n") == 1


def test_end_all_goes_on_after_a_field_with_a_wrong_type(store, capsys):
    store("a", worktree=7)
    other, _ = store("b")
    assert _end("--all") == 2
    assert _record(other)["status"] == "interrupted"
    out = capsys.readouterr()
    assert "ended 'a' as interrupted" in out.out
    assert out.err.count("\n") == 1
    assert out.err.startswith("error: 'a' is ended, but what to do with docker volume dw-a-work cannot be worked out")
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_contract.py tests/test_runs_end.py` (expect `100 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~

### Brief C22: fix(export): a kill timer no longer keeps a finished command waiting

~~~~~~~~text
A Ctrl-C while a run is ending, and the new command runs end, brief C22 of 22. Briefs C01 to C21 are already in this tree. This brief: after an error in an export, the timers that limit its steps no longer keep the finished command waiting.

Touch ONLY these files: `dirtywork/sandbox/export.py`, `tests/test_volume_outlives_export.py`.
Use paths relative to the working directory, with no leading slash: `dirtywork/sandbox/export.py`, not `/work/dirtywork/sandbox/export.py`.
Copy every backslash and quote character exactly as written in the blocks below and do not re-escape anything: the lines are Python source and a backslash or quote must arrive as shown. Do not "fix" or reword any comment or docstring.
Apply the pairs one at a time, in order, each with its own edit_file call; never batch several pairs into one call; never use append_file for a pair.
edit_file takes exactly three arguments: `path`, `old_string` (the text of the OLD block) and `new_string` (the text of the NEW block).
2 files exist: NEVER write_file or append_file on them; use edit_file with the exact text of the blocks below.
Do not change anything else. Each "old" text occurs exactly once in its file when its turn comes. Line numbers are the base file's; they shift as earlier pairs in the same file are applied, so find each block by its text.

Fenced blocks are exact file text. Within each block the first and last lines are real content (nothing blank at either end). Blank lines inside a block are real and must be kept.

## PAIR 1
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 558-559 at the base; the nearest definition above the change is `_fail` (line 386).

OLD:
`````text
        diff_timer = threading.Timer(docker_cli.T_EXPORT_STEP, diff_proc.kill)
        diff_timer.start()
`````

NEW:
`````text
        diff_timer = threading.Timer(docker_cli.T_EXPORT_STEP, diff_proc.kill)
        diff_timer.daemon = True   # an error before the cancel() below must not keep the process
        diff_timer.start()
`````

## PAIR 2
FILE: dirtywork/sandbox/export.py
KIND: edit_file
old is lines 594-595 at the base; the nearest definition above the change is `_fail` (line 386).

OLD:
`````text
        archive_timer = threading.Timer(docker_cli.T_EXPORT_STEP, archive_proc.kill)
        archive_timer.start()
`````

NEW:
`````text
        archive_timer = threading.Timer(docker_cli.T_EXPORT_STEP, archive_proc.kill)
        archive_timer.daemon = True   # an error before the cancel() below must not keep the process
        archive_timer.start()
`````

## PAIR 3
FILE: tests/test_volume_outlives_export.py
KIND: edit_file
old is line 196 at the base; the nearest definition above the change is `test_cmd_export_failed_removal_warns_and_still_returns_0` (line 192).

OLD:
`````text
            "remove it with: docker volume rm dw-slug1-work") in capsys.readouterr().err
`````

NEW:
`````text
            "remove it with: docker volume rm dw-slug1-work") in capsys.readouterr().err


@pytest.mark.parametrize("fails, count", [(True, 1), (False, 2)], ids=["diff.patch-cannot-be-opened", "whole-export"])
def test_no_kill_timer_of_an_export_can_hold_the_process(tmp_path, monkeypatch, fails, count):
    wt, run_dir = tmp_path / "wt", tmp_path / "rundir"
    wt.mkdir()
    (wt / ".git").write_text("gitdir: /somewhere\n")
    (run_dir / "diff.patch" if fails else run_dir).mkdir(parents=True)     # a folder cannot be opened for writing
    fake = FakeDocker()
    _script_export(fake, XNAME, _tar(("a.txt", b"A")))
    timers, real = [], export_mod.threading.Timer

    def timer(*args):
        timers.append(real(*args))
        return timers[-1]

    monkeypatch.setattr(export_mod.threading, "Timer", timer)
    try:
        artifacts = export_run(
            DockerConfig(), slug=SLUG, base_commit=BASE, worktree=wt, run_dir=run_dir,
            objects_dir=Path("/repo/.git/objects"), image_ref="dirtywork/worker@sha256:" + "a" * 64,
            uid=501, gid=20, repo_label="deadbeef", run=fake.run, popen=fake.popen)
        assert artifacts.export_status.startswith("export_failed") == fails
    except OSError:
        pass
    finally:
        for t in timers:
            t.cancel()
    assert [t.daemon for t in timers] == [True] * count
`````

## VERIFY
1. Touched test files: `python3 -m pytest -q -p no:cacheprovider tests/test_volume_outlives_export.py` (expect `10 passed`).
Do not run the full suite: the verify gate runs it once after you finish.
If the count differs, report it; do not edit tests to make it match.

If a file you edited does not parse or import, do not experiment and do not write the block another way: read that pair's NEW block again and compare it with the file character by character. The usual cause is a closing parenthesis, bracket or quote that was dropped.

Then call finish.
~~~~~~~~
