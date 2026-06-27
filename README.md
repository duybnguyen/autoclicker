# AutoClicker

A polished desktop autoclicker with a tkinter GUI.

## Features

- Adjustable click interval with presets (10 ms … 1 hour)
- Mouse button (left/right/middle), single or double click
- Click at the current cursor or at a fixed (x, y) — with a hover-pick capture
- Repeat indefinitely or stop after N clicks
- Configurable global hotkey (default F6) with an in-app key-combination recorder
- macOS .app packaging via py2app

## Install (runtime)

```sh
python3 -m pip install -r requirements.txt
```

## Run

```sh
# As a module
python3 -m autoclicker

# Or install as a script and run it
python3 -m pip install -e .
autoclicker
```

## Test

```sh
python3 -m pip install -r requirements-dev.txt
pytest
```

## Build a macOS `.app`

```sh
./build.sh
open dist/AutoClicker.app
```

## Project layout

```
autoclicker/
├── pyproject.toml          # PEP 517 build-system + pytest config
├── setup.py                # package + py2app
├── requirements.txt        # runtime deps
├── requirements-dev.txt    # runtime + pytest + py2app
├── build.sh                # builds AutoClicker.app
├── src/autoclicker/        # the package
│   ├── __init__.py         # public API + __version__
│   ├── __main__.py         # `python -m autoclicker` entry
│   ├── theme.py            # color palette
│   ├── engine.py           # AutoClicker (pynput only)
│   ├── format.py           # hotkey format/display helpers
│   ├── dialogs.py          # HoverCapture + HotkeyRecorder
│   └── gui.py              # App + main()
└── tests/                  # pytest tests
    ├── test_format.py
    └── test_engine.py
```

## Notes

On macOS, the global hotkey requires Accessibility permission
(System Settings → Privacy & Security → Accessibility). The click
delivery itself does not require this on modern macOS.
