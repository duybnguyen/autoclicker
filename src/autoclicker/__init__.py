"""AutoClicker — a polished desktop autoclicker with a tkinter GUI.

Run with::

    python -m autoclicker
"""

from __future__ import annotations

__version__ = "1.0.0"

from .engine import AutoClicker
from .gui import App

__all__ = [
    "App",
    "AutoClicker",
    "__version__",
]
