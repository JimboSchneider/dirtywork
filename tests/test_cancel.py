"""dirtywork.cancel: the SIGTERM/SIGHUP gate (issue #211). POSIX only."""
from __future__ import annotations

import functools
import os
import signal
import threading

import pytest

from dirtywork import cancel

pytestmark = pytest.mark.skipif(os.name == "nt", reason="POSIX signals")


@pytest.fixture
def sentinel():
    """Catch SIGTERM and SIGHUP while a test runs. A signal the code under
    test fails to handle lands here instead of killing pytest, and the
    handler's identity proves the previous handlers were put back."""
    seen = []

    def handler(signum, frame):
        seen.append(signum)

    handler.seen = seen
    previous = {s: signal.signal(s, handler) for s in (signal.SIGTERM, signal.SIGHUP)}
    yield handler
    for signum, old in previous.items():
        signal.signal(signum, old)


def no_escape(call):
    """Wrap a test, or a call such as main(): an interrupt that gets out of it
    becomes an AssertionError. pytest would take a KeyboardInterrupt for the
    user's own Ctrl-C and abort the whole session, naming no test."""
    @functools.wraps(call)
    def guarded(*args, **kwargs):
        try:
            return call(*args, **kwargs)
        except KeyboardInterrupt as e:
            raise AssertionError(f"{type(e).__name__} escaped: {e}") from None
    return guarded


@pytest.mark.parametrize("name,code", [("SIGTERM", 143), ("SIGHUP", 129)])
@no_escape
def test_released_gate_raises_run_cancelled_once(sentinel, name, code):
    signum = getattr(signal, name)
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled) as caught:
            signal.raise_signal(signum)
        assert isinstance(caught.value, KeyboardInterrupt)
        assert (caught.value.signum, caught.value.exit_code) == (signum, code)
        assert str(caught.value) == f"cancelled by {name}"
        signal.raise_signal(signum)          # the gate raised once: now only remembered
    assert sentinel.seen == []


@no_escape
def test_gate_starts_held_and_release_raises_the_first_remembered_signal(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)
        signal.raise_signal(signal.SIGHUP)
        with pytest.raises(cancel.RunCancelled) as caught:
            cancel.release()
        assert caught.value.signum == signal.SIGTERM
        signal.raise_signal(signal.SIGTERM)   # still held after raising


@no_escape
def test_release_raises_a_held_signal_once(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)   # held: remembered
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
        cancel.release()                      # forgotten: nothing to raise a second time
    assert sentinel.seen == []


@no_escape
def test_hold_defers_and_a_clean_release_reopens_the_gate(sentinel):
    with cancel.signals_cancel_run():
        cancel.release()
        cancel.hold()
        signal.raise_signal(signal.SIGTERM)
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
    with cancel.signals_cancel_run():
        cancel.release()
        cancel.hold()
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            signal.raise_signal(signal.SIGTERM)


@no_escape
def test_previous_handlers_are_restored_even_when_the_body_raises(sentinel):
    with pytest.raises(RuntimeError):
        with cancel.signals_cancel_run():
            assert signal.getsignal(signal.SIGTERM) is not sentinel
            assert signal.getsignal(signal.SIGHUP) is not sentinel
            raise RuntimeError("boom")
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
    cancel.hold()
    cancel.release()                          # no gate: both do nothing


@no_escape
def test_nested_gates_restore_the_outer_gate(sentinel):
    with cancel.signals_cancel_run():
        outer = signal.getsignal(signal.SIGTERM)
        with cancel.signals_cancel_run():
            cancel.release()
            with pytest.raises(cancel.RunCancelled):
                signal.raise_signal(signal.SIGTERM)
        assert signal.getsignal(signal.SIGTERM) == outer
        signal.raise_signal(signal.SIGTERM)   # the outer gate is still held
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
    assert signal.getsignal(signal.SIGTERM) is sentinel


def _use_a_gate_in_another_thread():
    """Enter a gate and call its functions off the main thread; return what
    went wrong there."""
    problems = []

    def body():
        installed = signal.getsignal(signal.SIGTERM)
        try:
            with cancel.signals_cancel_run():
                cancel.release()
                cancel.hold()
                if signal.getsignal(signal.SIGTERM) is not installed:
                    problems.append("handler replaced")
        except BaseException as e:
            problems.append(repr(e))

    thread = threading.Thread(target=body)
    thread.start()
    thread.join()
    return problems


@no_escape
def test_gate_is_not_installed_off_the_main_thread(sentinel):
    assert _use_a_gate_in_another_thread() == []
    assert signal.getsignal(signal.SIGTERM) is sentinel


@no_escape
def test_another_thread_leaves_the_main_threads_gate_alone(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)             # remembered by the main thread's gate
        assert _use_a_gate_in_another_thread() == []    # not raised there, not taken there
        signal.raise_signal(signal.SIGHUP)              # and the gate is still held
        with pytest.raises(cancel.RunCancelled) as caught:
            cancel.release()                            # still the main thread's to raise
        assert caught.value.signum == signal.SIGTERM
    with cancel.signals_cancel_run():
        cancel.release()
        assert _use_a_gate_in_another_thread() == []
        with pytest.raises(cancel.RunCancelled):
            signal.raise_signal(signal.SIGTERM)         # the other thread's hold() did not close the gate


@no_escape
def test_gate_skips_a_signal_the_platform_lacks(sentinel, monkeypatch):
    hup = signal.SIGHUP
    monkeypatch.delattr(signal, "SIGHUP")
    with cancel.signals_cancel_run():
        assert signal.getsignal(signal.SIGTERM) is not sentinel
        assert signal.getsignal(hup) is sentinel      # untouched


@no_escape
def test_gate_leaves_an_ignored_signal_ignored(sentinel):
    signal.signal(signal.SIGHUP, signal.SIG_IGN)       # as under nohup
    with cancel.signals_cancel_run():
        cancel.release()
        assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN
        signal.raise_signal(signal.SIGHUP)             # ignored: nothing raised
    assert signal.getsignal(signal.SIGHUP) is signal.SIG_IGN


@no_escape
def test_redeliver_received_sends_the_first_signal_to_the_previous_handler_once(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGHUP)              # held, never raised, dropped by the run
        signal.raise_signal(signal.SIGTERM)
    assert sentinel.seen == []
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGHUP]             # the first one, to the handler that was there before
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGHUP]             # once
    with cancel.signals_cancel_run():
        pass
    cancel.redeliver_received()                         # a gate that received nothing hands nothing on
    assert sentinel.seen == [signal.SIGHUP]


@no_escape
def test_redeliver_received_also_covers_a_signal_that_was_raised(sentinel):
    with cancel.signals_cancel_run():
        cancel.release()
        with pytest.raises(cancel.RunCancelled):
            signal.raise_signal(signal.SIGTERM)
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGTERM]


@pytest.mark.parametrize("when", ["before", "after"])
@no_escape
def test_release_does_not_lose_a_signal_that_lands_inside_it(sentinel, monkeypatch, when):
    take = cancel._Gate.take

    def take_with_a_signal_beside_it(gate):
        if when == "before":
            signal.raise_signal(signal.SIGTERM)
        signum = take(gate)
        if when == "after":
            signal.raise_signal(signal.SIGTERM)
        return signum

    with cancel.signals_cancel_run():
        monkeypatch.setattr(cancel._Gate, "take", take_with_a_signal_beside_it)
        with pytest.raises(cancel.RunCancelled):
            cancel.release()
        monkeypatch.undo()
        signal.raise_signal(signal.SIGTERM)             # raised once: held again
        with pytest.raises(cancel.RunCancelled):
            cancel.release()                            # and that one was remembered
    assert sentinel.seen == []


@no_escape
def test_a_new_gate_forgets_what_an_earlier_gate_received(sentinel):
    with cancel.signals_cancel_run():
        signal.raise_signal(signal.SIGTERM)             # received, and nobody asked for it again
    with cancel.signals_cancel_run():
        cancel.redeliver_received()                     # nothing to hand on: it was the earlier run's
        cancel.release()                                # and nothing is remembered: the gate just opens
    assert sentinel.seen == []


@no_escape
def test_a_signal_while_the_handlers_are_put_back_is_only_remembered(sentinel, monkeypatch):
    restore = signal.signal

    def signal_then_restore(signum, handler):
        signal.raise_signal(signum)                     # meets the gate's handler just before it goes
        return restore(signum, handler)

    with cancel.signals_cancel_run():
        cancel.release()                                # the gate is raising when the body ends
        monkeypatch.setattr(signal, "signal", signal_then_restore)
    monkeypatch.undo()
    assert signal.getsignal(signal.SIGTERM) is sentinel
    assert signal.getsignal(signal.SIGHUP) is sentinel
    assert sentinel.seen == []
    cancel.redeliver_received()
    assert sentinel.seen == [signal.SIGTERM]            # the first of the two, handed on
