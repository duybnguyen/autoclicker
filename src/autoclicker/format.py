"""Hotkey string format and display helpers.

Converts pynput key events to/from pynput's GlobalHotKeys string syntax
(e.g. ``<cmd>+<shift>+h``) and renders them in a human-friendly form.

This module has no tkinter dependency.
"""

from __future__ import annotations

import sys
from typing import Optional

from pynput import keyboard


IS_MAC = sys.platform == "darwin"


# pynput Key instances that act as modifiers in GlobalHotKeys syntax. Each maps
# to its canonical modifier name. Left/right variants collapse to the same
# name so "<ctrl>+h" and "<ctrl_l>+h" are equivalent to the user.
_MODIFIER_TO_NAME: dict = {
    keyboard.Key.ctrl:    "ctrl",
    keyboard.Key.ctrl_l:  "ctrl",
    keyboard.Key.ctrl_r:  "ctrl",
    keyboard.Key.shift:   "shift",
    keyboard.Key.shift_l: "shift",
    keyboard.Key.shift_r: "shift",
    keyboard.Key.alt:     "alt",
    keyboard.Key.alt_l:   "alt",
    keyboard.Key.alt_r:   "alt",
    keyboard.Key.alt_gr:  "alt",
    keyboard.Key.cmd:     "cmd",
    keyboard.Key.cmd_l:   "cmd",
    keyboard.Key.cmd_r:   "cmd",
}
_MODIFIER_KEYS = frozenset(_MODIFIER_TO_NAME.keys())

# Canonical order so a recorded "<cmd>+<shift>+h" displays consistently.
_MODIFIER_ORDER = ("ctrl", "shift", "alt", "cmd")


def _single_key_to_pynput(key) -> Optional[str]:
    """Convert a single pynput key (non-modifier) into the part that goes after
    the last '+' in a pynput GlobalHotKeys string."""
    if isinstance(key, keyboard.Key):
        if key in _MODIFIER_KEYS:
            return None  # should not reach here
        # Special keys (f-keys, arrows, escape, media, etc.) wrap in <>.
        return f"<{key.name}>"
    if isinstance(key, keyboard.KeyCode):
        if key.char:
            return key.char
        if key.vk is not None:
            return f"<vk_{key.vk}>"
    return None


def _build_pynput_hotkey_str(modifiers, main_key) -> Optional[str]:
    """Build a pynput GlobalHotKeys string from a sorted list of modifier
    names plus a main key. Returns None if the main key can't be encoded."""
    key_part = _single_key_to_pynput(main_key)
    if key_part is None:
        return None
    parts = [f"<{m}>" for m in modifiers] + [key_part]
    return "+".join(parts)


def _format_hotkey_for_display(hk_str: str) -> str:
    """Render a pynput hotkey string in a human-friendly form."""
    parts = hk_str.split("+")
    rendered: list = []
    for p in parts:
        if p in ("ctrl", "<ctrl>"):
            rendered.append("⌃" if IS_MAC else "Ctrl")
        elif p in ("shift", "<shift>"):
            rendered.append("⇧" if IS_MAC else "Shift")
        elif p in ("alt", "<alt>"):
            rendered.append("⌥" if IS_MAC else "Alt")
        elif p in ("cmd", "<cmd>"):
            if IS_MAC:
                rendered.append("⌘")
            elif sys.platform.startswith("win"):
                rendered.append("Win")
            else:
                rendered.append("Cmd")
        elif p.startswith("<") and p.endswith(">"):
            inner = p[1:-1]
            if inner.startswith("vk_"):
                rendered.append(f"[VK {inner[3:]}]")
            elif inner.startswith("f") and inner[1:].isdigit():
                rendered.append(inner.upper())
            elif inner in {"esc", "tab", "space", "enter", "backspace", "delete",
                           "home", "end", "page_up", "page_down", "caps_lock",
                           "up", "down", "left", "right", "insert", "menu",
                           "num_lock", "scroll_lock", "pause", "print_screen"}:
                pretty = inner.replace("_", " ").title()
                rendered.append(pretty)
            else:
                rendered.append(inner)
        else:
            # A printable character, keep as-is or uppercase single chars.
            rendered.append(p.upper() if len(p) == 1 else p)
    return " + ".join(rendered) if IS_MAC else " + ".join(
        s.replace("Ctrl+Ctrl+", "Ctrl+").replace("Shift+Shift+", "Shift+") for s in [" + ".join(rendered)]
    )


def _format_hotkey_compact(hk_str: str) -> str:
    """Like _format_hotkey_for_display but without spaces (for status bar)."""
    pretty = _format_hotkey_for_display(hk_str)
    return pretty.replace(" + ", " ")
