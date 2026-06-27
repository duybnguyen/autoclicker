"""Clicker engine — runs the click loop on a background thread.

This module has no tkinter dependency, so it can be tested in headless
environments (e.g. CI) without a display.
"""

from __future__ import annotations

import threading
import time
from typing import Optional, Tuple

from pynput.mouse import Button, Controller as MouseController


class AutoClicker:
    """Runs the click loop on a background thread."""

    def __init__(self) -> None:
        self.mouse = MouseController()
        self._running = False
        self._stop_event = threading.Event()
        self.clicks_done = 0
        self.max_clicks: Optional[int] = None

    @property
    def running(self) -> bool:
        return self._running

    def start(
        self,
        interval_s: float,
        button: Button,
        double: bool,
        fixed_pos: Optional[Tuple[int, int]],
        max_clicks: Optional[int],
    ) -> None:
        if self._running:
            return
        self.clicks_done = 0
        self.max_clicks = max_clicks
        self._stop_event.clear()
        self._running = True
        threading.Thread(
            target=self._loop,
            args=(interval_s, button, double, fixed_pos),
            daemon=True,
        ).start()

    def stop(self) -> None:
        if not self._running:
            return
        self._stop_event.set()
        # The loop's _stop_event.wait() returns True on set(), so this returns
        # the moment the loop exits without polling.
        self._stop_event.wait(timeout=2.0)
        self._running = False

    def _loop(
        self,
        interval_s: float,
        button: Button,
        double: bool,
        fixed_pos: Optional[Tuple[int, int]],
    ) -> None:
        per_cycle = 2 if double else 1
        try:
            while not self._stop_event.is_set():
                if self.max_clicks is not None and self.clicks_done >= self.max_clicks:
                    break
                try:
                    if fixed_pos is not None:
                        self.mouse.position = (fixed_pos[0], fixed_pos[1])
                    self.mouse.click(button, per_cycle)
                except Exception:
                    # If the click fails (e.g. permission revoked) just keep looping.
                    pass
                self.clicks_done += per_cycle
                if self._stop_event.wait(interval_s):
                    break
                if self.max_clicks is not None and self.clicks_done >= self.max_clicks:
                    break
        finally:
            self._running = False
