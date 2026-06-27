"""Modal-style dialogs: hover position capture and hotkey combo capture."""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from pynput import keyboard
from pynput.mouse import Controller as MouseController

from .format import (
    _MODIFIER_KEYS,
    _MODIFIER_TO_NAME,
    _MODIFIER_ORDER,
    _build_pynput_hotkey_str,
)
from .theme import ACCENT, BG, BORDER, SURFACE_HI, TEXT


# Default countdown for the hover-pick dialog.
PICK_DELAY_MS = 2500


class HoverCapture:
    """A small always-on-top dialog that captures the cursor position after
    a short countdown so the user can move to the target."""

    def __init__(self, root: tk.Misc) -> None:
        self.root = root
        self._top: Optional[tk.Toplevel] = None
        self._after_id: Optional[str] = None
        self._remaining = 0

    def open(self, on_captured: Callable[[int, int], None]) -> None:
        if self._top is not None:
            return
        top = tk.Toplevel(self.root)
        top.title("Pick position")
        top.configure(bg=BG)
        top.attributes("-topmost", True)
        top.resizable(False, False)
        w, h = 380, 170
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        top.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        self._top = top
        label = tk.Label(
            top,
            text="",
            font=("Segoe UI", 14, "bold"),
            fg=ACCENT,
            bg=BG,
            padx=20,
            pady=20,
        )
        label.pack(expand=True, fill="both")
        cancel = tk.Button(
            top,
            text="Cancel",
            command=self.close,
            bg=SURFACE_HI,
            fg=TEXT,
            font=("Segoe UI", 11),
            relief="flat",
            activebackground=BORDER,
            activeforeground=TEXT,
            padx=20,
            pady=6,
        )
        cancel.pack(pady=(0, 14))
        self._remaining = PICK_DELAY_MS
        self._tick(label, on_captured)

    def _tick(self, label: tk.Label, on_captured: Callable[[int, int], None]) -> None:
        if self._top is None:
            return
        if self._remaining <= 0:
            try:
                x, y = MouseController().position
            except Exception:
                x, y = 0, 0
            self.close()
            on_captured(int(x), int(y))
            return
        label.config(text=f"Hover over the target...\n{self._remaining / 1000:.1f}s")
        self._remaining -= 100
        self._after_id = self.root.after(100, lambda: self._tick(label, on_captured))

    def close(self) -> None:
        if self._after_id is not None:
            try:
                self.root.after_cancel(self._after_id)
            except Exception:
                pass
            self._after_id = None
        # Same pattern as HotkeyRecorder: null out _top before destroy so any
        # in-flight tick on the main loop sees the absence first.
        top_ref = self._top
        self._top = None
        if top_ref is not None:
            try:
                top_ref.destroy()
            except Exception:
                pass


class HotkeyRecorder:
    """A modal-ish dialog that runs a transient keyboard.Listener and
    captures the next non-modifier key combo the user types."""

    def __init__(
        self,
        root: tk.Misc,
        on_captured: Callable[[str], None],
        on_cancelled: Callable[[], None],
    ) -> None:
        self.root = root
        self.on_captured = on_captured
        self.on_cancelled = on_cancelled
        self._top: Optional[tk.Toplevel] = None
        self._listener: Optional[keyboard.Listener] = None
        self._held_modifiers: set = set()
        self._destroying = False

    def _safe_after(self, fn) -> None:
        try:
            self.root.after(0, fn)
        except (tk.TclError, RuntimeError):
            pass

    def open(self) -> None:
        if self._top is not None:
            return
        top = tk.Toplevel(self.root)
        top.title("Press a key combination")
        top.configure(bg=BG)
        top.attributes("-topmost", True)
        top.resizable(False, False)
        w, h = 460, 220
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        top.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")
        self._top = top
        self._label = tk.Label(
            top,
            text="Press the keys you want to use…\n(Esc to cancel)",
            font=("Segoe UI", 14, "bold"),
            fg=ACCENT,
            bg=BG,
            padx=20,
            pady=20,
            justify="center",
        )
        self._label.pack(expand=True, fill="both")
        cancel = tk.Button(
            top,
            text="Cancel",
            command=self.cancel,
            bg=SURFACE_HI,
            fg=TEXT,
            font=("Segoe UI", 11),
            relief="flat",
            activebackground=BORDER,
            activeforeground=TEXT,
            padx=20,
            pady=6,
        )
        cancel.pack(pady=(0, 14))
        self._held_modifiers = set()
        # Suppress=False so the rest of the system behaves normally.
        self._listener = keyboard.Listener(
            on_press=self._on_press,
            on_release=self._on_release,
        )
        self._listener.daemon = True
        self._listener.start()

    def _on_press(self, key):
        if self._top is None:
            return False
        if key == keyboard.Key.esc:
            self._safe_after(self.cancel)
            return False
        if key in _MODIFIER_KEYS:
            self._held_modifiers.add(_MODIFIER_TO_NAME[key])
            return  # keep listening
        # Non-modifier key — build the hotkey string and bail out.
        hk_str = _build_pynput_hotkey_str(
            sorted(self._held_modifiers, key=_MODIFIER_ORDER.index),
            key,
        )
        if hk_str is None:
            return  # unsupported, keep waiting
        self._safe_after(lambda hk=hk_str: self._finalize_capture(hk))
        return False

    def _on_release(self, key):
        if key in _MODIFIER_KEYS:
            self._held_modifiers.discard(_MODIFIER_TO_NAME[key])

    def _finalize_capture(self, hk_str: str) -> None:
        self.close()
        self.on_captured(hk_str)

    def cancel(self) -> None:
        self.close()
        self.on_cancelled()

    def close(self) -> None:
        # Set _top to None first so an in-flight on_press (from another
        # queued key event before listener.stop() completes) early-returns
        # instead of touching a destroyed widget.
        self._top = None
        self._held_modifiers = set()
        if self._listener is not None:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._listener = None
