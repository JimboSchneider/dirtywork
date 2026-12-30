"""Cancellation by signal for `dirtywork run`, `resume` and `batch` (issue #211).

SIGTERM, and SIGHUP where the platform has it, become RunCancelled, a
KeyboardInterrupt, so every path that already handles Ctrl-C (the runner loop,
subprocess.run's child cleanup) handles a cancel the same way. A gate decides
when the handler may raise:

  held      the handler only remembers the first signal; release() raises it
  raising   the handler holds the gate and raises RunCancelled, once

The gate starts held. Handlers are installed for the length of one main() call
and only from the main thread (signal.signal refuses any other); the previous
handlers are put back afterwards, because `dirtywork bench` calls main()
in-process. A signal that arrives ignored (as under nohup) stays ignored.

Ctrl-C (SIGINT) goes through the gate too, by a rule of its own. While the run
works it raises KeyboardInterrupt, as without a gate. From hold_interrupts() on,
when the export has finished and the run's end is being recorded, it is only
counted. Once the end is recorded the first one stops the clean-up
(first_interrupt_raises) and the second one ends the command
(release_second_interrupt), as RunCancelled with exit code 130.
The loop of `batch` runs with it counted: at the first one stop_requested() is
true and the runs are told to stop, and the second one ends the command.

The run consumes the signal. A caller that runs main() in-process and has its
own reason to react to it (run_once, for `dirtywork bench`) calls
redeliver_received() afterwards.
"""
from __future__ import annotations

import signal
import threading
from contextlib import contextmanager

SIGNAL_NAMES = ("SIGTERM", "SIGHUP")


class RunCancelled(KeyboardInterrupt):
    """A cancel signal arrived. `exit_code` is the shell convention, 128 plus
    the signal number (143 for SIGTERM), used when nothing was created yet."""

    def __init__(self, signum: int):
        super().__init__(f"cancelled by {signal.Signals(signum).name}")
        self.signum = signum
        self.exit_code = 128 + signum


class _Gate:
    def __init__(self):
        self.held = True
        self.pending = None     # remembered while held; release() raises it
        self.first = None       # the first signal this gate received at all
        self.interrupts = None  # Ctrl-C's counted since hold_interrupts(); None before it
        self.first_raises = False
        self.first_raised = False   # the first is raised once, however often the block is entered
        self.second_raises = False

    def on_signal(self, signum, frame):
        if self.first is None:
            self.first = signum
        if self.held:
            if self.pending is None:
                self.pending = signum
            return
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
        """Return the signal remembered while held, and forget it."""
        signum, self.pending = self.pending, None
        return signum


_active = None          # the gate of the innermost main() call on the main thread
_last_received = None   # what the gate that finished last received, for redeliver_received()


def _gate():
    """The active gate, for the main thread only. Signal handlers run there,
    so no other thread may hold, open or empty the gate."""
    if threading.current_thread() is threading.main_thread():
        return _active
    return None


def hold() -> bool:
    """From now on a cancel signal is remembered, not raised. Return whether
    the gate was open, so a caller that holds only for a short section knows
    to release() after it (and not to open a gate someone else held)."""
    gate = _gate()
    if gate is None:
        return False
    was_open = not gate.held
    gate.held = True
    return was_open


def release() -> None:
    """Let a cancel signal raise. One remembered while the gate was held is
    raised here, and the gate stays held afterwards."""
    gate = _gate()
    if gate is None:
        return
    # Open first, then take. A signal that lands between the two is raised by
    # the handler; in the other order it would stay remembered behind an open
    # gate and nothing would raise it.
    gate.held = False
    signum = gate.take()
    if signum is not None:
        gate.held = True
        raise RunCancelled(signum)


def raise_pending() -> None:
    """Raise a signal remembered while held, and leave the gate as it is otherwise: for a wait
    that a signal must end while the gate holds it."""
    gate = _gate()
    if gate is not None and gate.pending is not None:
        release()


def hold_interrupts() -> None:
    """From now on a Ctrl-C is counted, not raised; inside first_interrupt_raises() too."""
    gate = _gate()
    if gate is not None:
        if gate.interrupts is None:
            gate.interrupts = 0
        gate.first_raises = False


def stop_requested() -> bool:
    """Whether a cancel signal or a counted Ctrl-C has arrived: for a loop that stops
    by itself while the gate holds them (`dirtywork batch`)."""
    gate = _gate()
    return gate is not None and (gate.first is not None or bool(gate.interrupts))


def release_second_interrupt() -> None:
    """From now on the second Ctrl-C since hold_interrupts() raises
    RunCancelled, here if it has already come. For after the record of the
    run's end, where a volume that may be left still gets named, and for the loop of
    `dirtywork batch`."""
    gate = _gate()
    if gate is not None and gate.interrupts is not None:
        gate.second_raises = True
        gate.raise_due_interrupt()


@contextmanager
def second_interrupt_held():
    """Inside this block the second Ctrl-C does not raise; one that is due raises on leaving.
    For a step of `dirtywork batch` that must not stop half way. Nothing in it may block."""
    gate = _gate()
    if gate is None or not gate.second_raises:
        yield
        return
    gate.second_raises = False
    try:
        yield
    finally:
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
    """Send this process, once more, the first signal that the gate which
    finished last received; do nothing if it received none. The handlers that
    were there before the run are back by now, so the signal meets them (by
    default it ends the process). For run_once: a SIGTERM must still stop
    `dirtywork bench`, after the case in flight has ended and cleaned up."""
    global _last_received
    signum, _last_received = _last_received, None
    if signum is not None:
        signal.raise_signal(signum)


@contextmanager
def signals_cancel_run():
    """Install the cancel handlers for one run, held; restore on exit."""
    global _active, _last_received
    if threading.current_thread() is not threading.main_thread():
        yield
        return
    gate = _Gate()
    previous_gate, _active = _active, gate
    _last_received = None
    previous = {}
    try:
        for name in SIGNAL_NAMES:
            signum = getattr(signal, name, None)
            if signum is None or signal.getsignal(signum) is signal.SIG_IGN:
                continue
            previous[signum] = signal.signal(signum, gate.on_signal)
        if signal.getsignal(signal.SIGINT) is signal.default_int_handler:
            previous[signal.SIGINT] = signal.signal(signal.SIGINT, gate.on_interrupt)
        yield
    finally:
        try:
            gate.close()
        finally:        # a second Ctrl-C can still raise in close(): the handlers go back all the same
            for signum, handler in previous.items():
                if handler is not None:
                    signal.signal(signum, handler)
            _active = previous_gate
            _last_received = gate.first
