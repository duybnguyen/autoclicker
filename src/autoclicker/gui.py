"""Main tkinter application: AutoClicker GUI."""

from __future__ import annotations

import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Optional, Tuple

from pynput import keyboard
from pynput.mouse import Button

from .dialogs import HoverCapture, HotkeyRecorder
from .engine import AutoClicker
from .format import _format_hotkey_compact
from .theme import (
    ACCENT, BG, BORDER, DANGER, SUCCESS, SURFACE, SURFACE_HI,
    TEXT, TEXT_DIM, WARNING,
)


SLIDER_MAX_DEFAULT = 2000
DEFAULT_HOTKEY = "<f6>"


class App:
    PRESETS_MS = (50, 100, 250, 500, 1000, 2000)

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        root.title("AutoClicker")
        root.configure(bg=BG)
        root.geometry("560x820")
        root.minsize(540, 780)

        self.clicker = AutoClicker()
        self._pick = HoverCapture(root)
        self._recorder = HotkeyRecorder(
            root,
            on_captured=self._on_hotkey_recorded,
            on_cancelled=self._on_hotkey_cancelled,
        )

        self._hotkey_str: str = DEFAULT_HOTKEY
        self._recording = False
        self._hotkey_thread: Optional[threading.Thread] = None
        self._hotkey_stop: threading.Event = threading.Event()
        self._hotkey_error: Optional[str] = None
        self._hotkey_active = False
        # Set to True in _on_close. Background threads consult this (via
        # _safe_after) so they don't trip Tk's "main thread is not in main
        # loop" guard after root.destroy().
        self._destroyed = False

        self._init_vars()
        self._init_styles()
        self._build_ui()
        self._wire_callbacks()
        self._start_hotkey_listener(hk_str=self._hotkey_str)
        root.protocol("WM_DELETE_WINDOW", self._on_close)
        root.bind("<Destroy>", self._on_destroy)
        self._refresh_status()

    # ---- variables ----
    def _init_vars(self) -> None:
        self.interval_ms = tk.IntVar(value=500)
        self.mouse_button = tk.StringVar(value="left")
        self.click_type = tk.StringVar(value="single")
        self.position_mode = tk.StringVar(value="cursor")
        self.fixed_x = tk.IntVar(value=0)
        self.fixed_y = tk.IntVar(value=0)
        self.repeat_indefinite = tk.BooleanVar(value=True)
        self.repeat_n = tk.BooleanVar(value=False)
        self.repeat_n_value = tk.IntVar(value=10)

    # ---- styling ----
    def _init_styles(self) -> None:
        s = ttk.Style()
        s.theme_use("clam")
        cfg = s.configure

        cfg(".", background=BG, foreground=TEXT)
        cfg("TFrame", background=BG)
        cfg("Card.TFrame", background=SURFACE)

        cfg("TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 10))
        cfg("Card.TLabel", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10))
        cfg("Dim.TLabel", background=BG, foreground=TEXT_DIM, font=("Segoe UI", 9))
        cfg("CardDim.TLabel", background=SURFACE, foreground=TEXT_DIM, font=("Segoe UI", 9))
        cfg("Title.TLabel", background=BG, foreground=TEXT, font=("Segoe UI", 18, "bold"))
        cfg("Sub.TLabel", background=BG, foreground=TEXT_DIM, font=("Segoe UI", 10))

        cfg(
            "TLabelframe",
            background=SURFACE,
            foreground=ACCENT,
            bordercolor=BORDER,
            lightcolor=BORDER,
            darkcolor=BORDER,
        )
        cfg(
            "TLabelframe.Label",
            background=SURFACE,
            foreground=ACCENT,
            font=("Segoe UI", 10, "bold"),
        )

        cfg("TRadiobutton", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10), focuscolor=SURFACE)
        s.map(
            "TRadiobutton",
            background=[("selected", SURFACE), ("active", SURFACE)],
            foreground=[("disabled", TEXT_DIM)],
        )
        cfg("TCheckbutton", background=SURFACE, foreground=TEXT, font=("Segoe UI", 10), focuscolor=SURFACE)
        s.map(
            "TCheckbutton",
            background=[("active", SURFACE)],
            foreground=[("disabled", TEXT_DIM)],
        )

        cfg(
            "TButton",
            background=SURFACE_HI,
            foreground=TEXT,
            font=("Segoe UI", 10),
            padding=(10, 6),
            borderwidth=0,
        )
        s.map("TButton", background=[("active", BORDER)], foreground=[("disabled", TEXT_DIM)])

        cfg(
            "Small.TButton",
            background=SURFACE_HI,
            foreground=TEXT,
            font=("Segoe UI", 9),
            padding=(8, 4),
            borderwidth=0,
        )
        s.map("Small.TButton", background=[("active", BORDER)])

        cfg(
            "Start.TButton",
            background=SUCCESS,
            foreground="#0f1117",
            font=("Segoe UI", 13, "bold"),
            padding=(16, 12),
            borderwidth=0,
        )
        s.map(
            "Start.TButton",
            background=[("active", "#b8e88c"), ("disabled", SURFACE_HI)],
            foreground=[("disabled", TEXT_DIM)],
        )

        cfg(
            "Stop.TButton",
            background=DANGER,
            foreground="#0f1117",
            font=("Segoe UI", 13, "bold"),
            padding=(16, 12),
            borderwidth=0,
        )
        s.map(
            "Stop.TButton",
            background=[("active", "#ffa1ad"), ("disabled", SURFACE_HI)],
            foreground=[("disabled", TEXT_DIM)],
        )

    # ---- build UI ----
    def _build_ui(self) -> None:
        # Header
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=20, pady=(20, 8))
        ttk.Label(header, text="AutoClicker", style="Title.TLabel").pack(side="left")
        self.header_sub = ttk.Label(header, text="", style="Sub.TLabel")
        self.header_sub.pack(side="right", pady=4)

        # Card 1 — Click interval
        interval_card = ttk.LabelFrame(self.root, text="  Click interval  ", padding=14)
        interval_card.pack(fill="x", padx=20, pady=(8, 10))
        row = ttk.Frame(interval_card)
        row.pack(fill="x")
        ttk.Label(row, text="milliseconds between clicks", style="Card.TLabel").pack(side="left")
        self.interval_entry = ttk.Spinbox(
            row,
            from_=10,
            to=3600000,
            increment=10,
            textvariable=self.interval_ms,
            width=9,
            justify="right",
        )
        self.interval_entry.pack(side="right")
        self.interval_slider = ttk.Scale(
            interval_card,
            from_=10,
            to=SLIDER_MAX_DEFAULT,
            orient="horizontal",
            variable=self.interval_ms,
        )
        self.interval_slider.pack(fill="x", pady=(10, 6))
        presets = ttk.Frame(interval_card)
        presets.pack(fill="x")
        for ms in self.PRESETS_MS:
            ttk.Button(
                presets,
                text=f"{ms} ms",
                style="Small.TButton",
                command=lambda m=ms: self._set_interval(m),
            ).pack(side="left", padx=(0, 6))
        ttk.Label(
            interval_card,
            text="Min 10 ms. Longer intervals reduce CPU usage.",
            style="CardDim.TLabel",
        ).pack(anchor="w", pady=(8, 0))

        # Card 2 — Mouse button
        button_card = ttk.LabelFrame(self.root, text="  Mouse button  ", padding=14)
        button_card.pack(fill="x", padx=20, pady=(0, 10))
        for label, val in (("Left", "left"), ("Right", "right"), ("Middle", "middle")):
            ttk.Radiobutton(
                button_card, text=label, value=val, variable=self.mouse_button
            ).pack(side="left", padx=(0, 16))

        # Card 3 — Click type
        type_card = ttk.LabelFrame(self.root, text="  Click type  ", padding=14)
        type_card.pack(fill="x", padx=20, pady=(0, 10))
        ttk.Radiobutton(type_card, text="Single click", value="single", variable=self.click_type).pack(
            side="left", padx=(0, 16)
        )
        ttk.Radiobutton(type_card, text="Double click", value="double", variable=self.click_type).pack(
            side="left"
        )

        # Card 4 — Position
        pos_card = ttk.LabelFrame(self.root, text="  Click position  ", padding=14)
        pos_card.pack(fill="x", padx=20, pady=(0, 10))
        ttk.Radiobutton(
            pos_card,
            text="Current cursor position",
            value="cursor",
            variable=self.position_mode,
            command=self._update_position_state,
        ).pack(anchor="w")
        fixed_row = ttk.Frame(pos_card)
        fixed_row.pack(fill="x", pady=(6, 0))
        ttk.Radiobutton(
            fixed_row,
            text="Fixed position",
            value="fixed",
            variable=self.position_mode,
            command=self._update_position_state,
        ).pack(side="left", padx=(0, 12))
        ttk.Label(fixed_row, text="X", style="CardDim.TLabel").pack(side="left")
        self.pos_x_entry = ttk.Spinbox(
            fixed_row, from_=-100000, to=100000, textvariable=self.fixed_x, width=8, justify="right"
        )
        self.pos_x_entry.pack(side="left", padx=(4, 12))
        ttk.Label(fixed_row, text="Y", style="CardDim.TLabel").pack(side="left")
        self.pos_y_entry = ttk.Spinbox(
            fixed_row, from_=-100000, to=100000, textvariable=self.fixed_y, width=8, justify="right"
        )
        self.pos_y_entry.pack(side="left", padx=(4, 12))
        self.pick_btn = ttk.Button(
            fixed_row, text="Pick position", style="Small.TButton", command=self._open_pick
        )
        self.pick_btn.pack(side="left")

        # Card 5 — Repeat
        rep_card = ttk.LabelFrame(self.root, text="  Repeat  ", padding=14)
        rep_card.pack(fill="x", padx=20, pady=(0, 10))
        ttk.Checkbutton(
            rep_card,
            text="Repeat indefinitely",
            variable=self.repeat_indefinite,
            command=self._update_repeat_state,
        ).pack(anchor="w")
        limit_row = ttk.Frame(rep_card)
        limit_row.pack(fill="x", pady=(6, 0))
        self.n_check = ttk.Checkbutton(
            limit_row,
            text="Stop after",
            variable=self.repeat_n,
            command=self._update_repeat_state,
        )
        self.n_check.pack(side="left")
        self.n_spin = ttk.Spinbox(
            limit_row,
            from_=1,
            to=10_000_000,
            textvariable=self.repeat_n_value,
            width=10,
            justify="right",
        )
        self.n_spin.pack(side="left", padx=(8, 8))
        ttk.Label(limit_row, text="clicks", style="CardDim.TLabel").pack(side="left")

        # Card 6 — Hotkey
        hotkey_card = ttk.LabelFrame(self.root, text="  Hotkey  ", padding=14)
        hotkey_card.pack(fill="x", padx=20, pady=(0, 10))
        ttk.Label(
            hotkey_card,
            text="Toggle start / stop from anywhere.",
            style="CardDim.TLabel",
        ).pack(anchor="w")
        hk_row = ttk.Frame(hotkey_card)
        hk_row.pack(fill="x", pady=(8, 0))
        # "Key chip" display
        self.hotkey_chip_frame = tk.Frame(
            hk_row, bg=SURFACE, highlightthickness=1, highlightbackground=BORDER
        )
        self.hotkey_chip = tk.Label(
            self.hotkey_chip_frame,
            text="F6",
            bg=SURFACE,
            fg=TEXT,
            font=("SF Mono", 12, "bold"),
            padx=14,
            pady=4,
        )
        self.hotkey_chip.pack()
        self.hotkey_chip_frame.pack(side="left")
        ttk.Button(
            hk_row, text="Record…", style="Small.TButton", command=self._open_recorder
        ).pack(side="left", padx=(12, 6))
        ttk.Button(
            hk_row, text="Reset", style="Small.TButton", command=self._reset_hotkey
        ).pack(side="left")
        ttk.Label(
            hotkey_card,
            text="On macOS the global hotkey needs Accessibility permission.",
            style="CardDim.TLabel",
        ).pack(anchor="w", pady=(8, 0))

        # Toggle button
        self.toggle_btn = ttk.Button(
            self.root, text="Start clicking", style="Start.TButton", command=self._toggle_clicking
        )
        self.toggle_btn.pack(fill="x", padx=20, pady=(8, 12), ipady=4)

        # Status bar
        status = tk.Frame(self.root, bg=SURFACE, height=46)
        status.pack(fill="x", side="bottom")
        status.pack_propagate(False)
        self.status_dot = tk.Label(
            status, text="●", fg=TEXT_DIM, bg=SURFACE, font=("Segoe UI", 13)
        )
        self.status_dot.pack(side="left", padx=(16, 6), pady=10)
        self.status_label = tk.Label(
            status, text="Idle", fg=TEXT_DIM, bg=SURFACE, font=("Segoe UI", 10, "bold")
        )
        self.status_label.pack(side="left", pady=12)
        self.clicks_label = tk.Label(
            status, text="0 clicks", fg=TEXT_DIM, bg=SURFACE, font=("Segoe UI", 10)
        )
        self.clicks_label.pack(side="left", padx=(16, 0), pady=12)
        self.hk_label = tk.Label(
            status, text="Hotkey: F6", fg=TEXT_DIM, bg=SURFACE, font=("Segoe UI", 9)
        )
        self.hk_label.pack(side="right", padx=16, pady=12)

    # ---- callbacks ----
    def _wire_callbacks(self) -> None:
        # The interval trace keeps the slider's max in sync with the spinbox
        # value; everything else just refreshes the status bar.
        self.interval_ms.trace_add("write", self._on_interval_change)
        for var in (
            self.position_mode,
            self.repeat_indefinite,
            self.repeat_n,
            self.repeat_n_value,
        ):
            var.trace_add("write", lambda *_: self._refresh_status())

    def _on_interval_change(self, *_args) -> None:
        try:
            val = int(self.interval_ms.get())
        except Exception:
            return
        # Grow the slider's range so the thumb stays visible for large values.
        if float(self.interval_slider.cget("to")) < val:
            self.interval_slider.configure(to=max(SLIDER_MAX_DEFAULT, val))

    def _set_interval(self, ms: int) -> None:
        self.interval_ms.set(ms)
        # _on_interval_change handles slider widening and thumb position.

    def _update_position_state(self) -> None:
        state = "normal" if self.position_mode.get() == "fixed" else "disabled"
        self.pos_x_entry.configure(state=state)
        self.pos_y_entry.configure(state=state)
        self.pick_btn.configure(state=state)
        self._refresh_status()

    def _update_repeat_state(self) -> None:
        ind = self.repeat_indefinite.get()
        n_en = self.repeat_n.get()
        self.n_check.configure(state="disabled" if ind else "normal")
        self.n_spin.configure(state="normal" if (n_en and not ind) else "disabled")
        self._refresh_status()

    def _open_pick(self) -> None:
        self._pick.open(self._on_position_picked)

    def _on_position_picked(self, x: int, y: int) -> None:
        self.fixed_x.set(x)
        self.fixed_y.set(y)

    # ---- hotkey ----
    def _open_recorder(self) -> None:
        self._recording = True
        # Tear down the global hotkey so it can't fire while the user is
        # choosing a new combination.
        self._start_hotkey_listener(hk_str=None)
        self._refresh_status()
        try:
            self._recorder.open()
        except Exception as e:  # pragma: no cover - unlikely
            self._on_hotkey_cancelled()
            messagebox.showerror("Could not open recorder", str(e))

    def _on_hotkey_recorded(self, hk_str: str) -> None:
        self._hotkey_str = hk_str
        self._recording = False
        self._refresh_status()
        self._start_hotkey_listener(hk_str=self._hotkey_str)

    def _on_hotkey_cancelled(self) -> None:
        self._recording = False
        self._refresh_status()
        # Restore the existing listener with the previously saved hotkey.
        self._start_hotkey_listener(hk_str=self._hotkey_str)

    def _reset_hotkey(self) -> None:
        self._hotkey_str = DEFAULT_HOTKEY
        self._refresh_status()
        self._start_hotkey_listener(hk_str=self._hotkey_str)

    def _start_hotkey_listener(self, hk_str: Optional[str]) -> None:
        """Start (or restart) the global hotkey listener.

        If ``hk_str`` is None, only tear down the existing listener (used
        while the user is recording a new hotkey).
        """
        # Tear down any existing runner first.
        if self._hotkey_thread is not None and self._hotkey_thread.is_alive():
            self._hotkey_stop.set()
            self._hotkey_thread.join(timeout=1.5)
        # Important: build a brand-new Event for the new runner so it
        # doesn't accidentally observe the previously-set stop flag.
        self._hotkey_active = False
        self._hotkey_error = None
        self._hotkey_thread = None
        if hk_str is None:
            self._hotkey_stop = threading.Event()
            return

        stop_event = threading.Event()
        self._hotkey_stop = stop_event

        def runner(_stop: threading.Event, _hk_str: str) -> None:
            try:
                def on_activate() -> None:
                    self._safe_after(self._toggle_clicking)

                with keyboard.GlobalHotKeys({_hk_str: on_activate}) as _h:
                    self._hotkey_active = True
                    self._safe_after(self._refresh_status)
                    while not _stop.is_set():
                        time.sleep(0.2)
            except Exception as exc:  # pragma: no cover
                self._hotkey_active = False
                self._hotkey_error = str(exc)
                self._safe_after(self._refresh_status)

        t = threading.Thread(target=runner, args=(stop_event, hk_str), daemon=True)
        t.start()
        self._hotkey_thread = t

    # ---- start / stop ----
    def _toggle_clicking(self) -> None:
        if self.clicker.running:
            self._stop()
        else:
            self._start()

    def _start(self) -> None:
        interval_ms = self._validated_interval()
        if interval_ms is None:
            return
        button = {"left": Button.left, "right": Button.right, "middle": Button.middle}[
            self.mouse_button.get()
        ]
        double = self.click_type.get() == "double"
        fixed: Optional[Tuple[int, int]] = None
        if self.position_mode.get() == "fixed":
            fixed = (int(self.fixed_x.get()), int(self.fixed_y.get()))
        max_clicks: Optional[int] = None
        if not self.repeat_indefinite.get() and self.repeat_n.get():
            try:
                max_clicks = max(1, int(self.repeat_n_value.get()))
            except Exception:
                max_clicks = 10
        self.clicker.start(interval_ms / 1000.0, button, double, fixed, max_clicks)
        self._refresh_status()
        self.root.after(120, self._refresh_status)
        self.root.after(400, self._refresh_status)

    def _stop(self) -> None:
        self.clicker.stop()
        self._refresh_status()

    def _validated_interval(self) -> Optional[int]:
        try:
            ms = int(self.interval_ms.get())
        except Exception:
            messagebox.showerror("Invalid interval", "Please enter a whole number of milliseconds.")
            return None
        if ms < 10:
            messagebox.showerror("Interval too small", "Minimum interval is 10 ms.")
            return None
        return ms

    # ---- status ----
    def _refresh_status(self) -> None:
        # Clicker state
        if self.clicker.running:
            self.toggle_btn.configure(text="Stop clicking", style="Stop.TButton")
            self.status_dot.configure(fg=SUCCESS)
            self.status_label.configure(text="Running", fg=SUCCESS)
        else:
            self.toggle_btn.configure(text="Start clicking", style="Start.TButton")
            if self.clicker.clicks_done > 0:
                self.status_dot.configure(fg=WARNING)
                self.status_label.configure(text="Stopped", fg=WARNING)
            else:
                self.status_dot.configure(fg=TEXT_DIM)
                self.status_label.configure(text="Idle", fg=TEXT_DIM)

        # Click count
        if self.repeat_indefinite.get() or not self.repeat_n.get():
            self.clicks_label.configure(text=f"{self.clicker.clicks_done} clicks")
        else:
            mx = max(1, int(self.repeat_n_value.get()))
            self.clicks_label.configure(
                text=f"{self.clicker.clicks_done} / {mx} clicks"
            )

        # Hotkey state
        display = _format_hotkey_compact(self._hotkey_str)
        self.hotkey_chip.configure(text=display)
        self.header_sub.configure(text=f"press {display} to toggle")
        if self._hotkey_error:
            self.hk_label.configure(text="Hotkey unavailable (grant Accessibility)", fg=WARNING)
        elif self._recording:
            self.hk_label.configure(text="Recording new hotkey…", fg=ACCENT)
        elif self._hotkey_active:
            self.hk_label.configure(text=f"Hotkey: {display}", fg=TEXT_DIM)
        else:
            self.hk_label.configure(text="Hotkey: initialising…", fg=TEXT_DIM)

        if self.clicker.running:
            self.root.after(150, self._refresh_status)

    # ---- close ----
    def _safe_after(self, fn) -> None:
        if self._destroyed:
            return
        try:
            self.root.after(0, fn)
        except (tk.TclError, RuntimeError):
            self._destroyed = True

    def _on_destroy(self, event: tk.Event) -> None:
        if event.widget is self.root:
            # Make sure both transient helper dialogs are torn down.
            try:
                self._recorder.close()
            except Exception:
                pass
            try:
                self._pick.close()
            except Exception:
                pass
            self._hotkey_stop.set()

    def _on_close(self) -> None:
        self._destroyed = True
        try:
            self.clicker.stop()
        except Exception:
            pass
        try:
            self._recorder.close()
        except Exception:
            pass
        try:
            self._pick.close()
        except Exception:
            pass
        self._hotkey_stop.set()
        self.root.destroy()


def main() -> None:
    root = tk.Tk()
    try:
        App(root)
    except tk.TclError as exc:
        # If no display is available (e.g. running on a headless host), exit cleanly.
        print(f"AutoClicker: cannot create window ({exc})")
        return
    root.mainloop()
