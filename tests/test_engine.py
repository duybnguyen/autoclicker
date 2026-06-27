"""Tests for the clicker engine (no UI needed)."""

from __future__ import annotations

import time

from pynput.mouse import Button

from autoclicker.engine import AutoClicker


def test_engine_stops_at_max_clicks():
    c = AutoClicker()
    c.start(0.02, Button.left, False, None, 3)
    deadline = time.time() + 2.0
    while c.running and time.time() < deadline:
        time.sleep(0.02)
    assert c.clicks_done == 3
    assert not c.running


def test_engine_stop_interrupts_loop():
    c = AutoClicker()
    c.start(0.05, Button.left, False, None, 1_000_000)
    time.sleep(0.1)
    assert c.running
    c.stop()
    assert not c.running


def test_double_click_counts_two_per_cycle():
    c = AutoClicker()
    # max_clicks counts OS clicks, not cycles. With double-click, 4 cycles
    # produces 8 OS clicks.
    c.start(0.02, Button.left, True, None, 8)
    deadline = time.time() + 2.0
    while c.running and time.time() < deadline:
        time.sleep(0.02)
    assert c.clicks_done == 8
    assert not c.running


def test_second_start_is_a_noop():
    c = AutoClicker()
    c.start(0.05, Button.left, False, None, 1000)
    # While the loop is running, clicks_done should be > 0. Capture it
    # before the second start so we can prove the second call doesn't reset
    # it (the second start is supposed to be ignored entirely).
    time.sleep(0.1)
    pre_second = c.clicks_done
    assert pre_second > 0
    c.start(0.05, Button.left, False, None, 1000)  # ignored
    time.sleep(0.05)
    # The counter is monotonically increasing; it never resets to 0 during
    # a run, and a second start() doesn't touch it.
    assert c.clicks_done >= pre_second
    c.stop()
    assert not c.running
