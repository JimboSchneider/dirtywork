"""Cancellation by signal for `dirtywork run` and `dirtywork resume` (issue #211).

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

    def on_signal(self, signum, frame):
        if self.first is None:
            self.first = signum
        if self.held:
            if self.pending is None:
                self.pending = signum
            return
        self.held = True
        raise RunCancelled(signum)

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
        yield
    finally:
        gate.held = True
        for signum, handler in previous.items():
            if handler is not None:
                signal.signal(signum, handler)
        _active = previous_gate
        _last_received = gate.first
