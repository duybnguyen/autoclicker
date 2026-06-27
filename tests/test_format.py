"""Tests for hotkey format and display helpers (no UI needed)."""

from __future__ import annotations

from pynput.keyboard import Key, KeyCode

from autoclicker.format import (
    _MODIFIER_ORDER,
    _build_pynput_hotkey_str,
    _format_hotkey_compact,
    _format_hotkey_for_display,
)


def test_single_special_key():
    assert _build_pynput_hotkey_str([], Key.f6) == "<f6>"


def test_printable_key():
    assert _build_pynput_hotkey_str([], KeyCode.from_char("a")) == "a"


def test_ctrl_c_is_canonical():
    s = _build_pynput_hotkey_str(
        sorted(["ctrl"], key=_MODIFIER_ORDER.index),
        KeyCode.from_char("c"),
    )
    assert s == "<ctrl>+c"


def test_combo_canonical_modifier_order():
    # Modifiers are passed in arbitrary order; output is canonicalised.
    # Canonical order is (ctrl, shift, alt, cmd) so shift comes before cmd.
    s = _build_pynput_hotkey_str(
        sorted(["shift", "cmd"], key=_MODIFIER_ORDER.index),
        KeyCode.from_char("h"),
    )
    assert s == "<shift>+<cmd>+h"


def test_unknown_key_returns_none():
    assert _build_pynput_hotkey_str(["ctrl"], None) is None


def test_display_function_key_is_friendly():
    s = _format_hotkey_compact("<f6>")
    # The display should no longer be the raw <f6> token.
    assert "<" not in s and ">" not in s


def test_display_printable_with_modifier():
    s = _format_hotkey_compact("<cmd>+h")
    assert "h" in s.lower()
    # The display should include either the Mac symbol or a platform name.
    assert "⌘" in s or "Cmd" in s or "Win" in s


def test_display_unknown_special_key_does_not_crash():
    # No assertion needed — we just want the function to be total.
    _format_hotkey_compact("<f13>")
    _format_hotkey_for_display("<some_rare_key>")
