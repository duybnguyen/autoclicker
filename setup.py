"""py2app build script for AutoClicker.

Project metadata lives in this file (rather than pyproject.toml)
because py2app's dependency analysis still relies on ``install_requires``
being set on the distribution. Running ``python3 setup.py py2app``
without [build-system] in pyproject.toml avoids the setuptools 75+
deprecation that errors out with "install_requires is no longer
supported".

Usage
-----
    python3 -m pip install --user py2app
    python3 setup.py py2app

This produces ``dist/AutoClicker.app`` — a double-clickable macOS
application bundle that ships its own copy of pynput and tkinter.

If you also run ``./build.sh`` from this directory, the bundle will be
ad-hoc code-signed so macOS will launch it without an "unidentified
developer" prompt.
"""

from setuptools import find_packages, setup

APP = ["src/autoclicker/__main__.py"]

PLIST = {
    "CFBundleName":                      "AutoClicker",
    "CFBundleDisplayName":               "AutoClicker",
    "CFBundleIdentifier":                "com.local.autoclicker",
    "CFBundleVersion":                   "1.0.0",
    "CFBundleShortVersionString":        "1.0.0",
    "LSMinimumSystemVersion":            "10.13",
    "NSHighResolutionCapable":           True,
    "NSHumanReadableCopyright":          "",
    # LSUIElement=True would make it a menu-bar-only app (no Dock icon).
    "LSUIElement":                       False,
    "NSAppleScriptEnabled":              False,
}

OPTIONS = {
    "argv_emulation": False,
    # py2app traces pynput.mouse / pynput.keyboard and pulls in the
    # pyobjc-framework-* packages transitively on macOS, so we don't
    # need to list them explicitly. "tkinter" is a stdlib C-extension;
    # listing it lets py2app bundle the right `_tkinter` next to the
    # matching Python interpreter.
    "packages": ["pynput", "pynput.mouse", "pynput.keyboard", "tkinter"],
    "includes": ["tkinter"],
    "plist": PLIST,
}

setup(
    name="autoclicker",
    version="1.0.0",
    description="A polished desktop autoclicker with a tkinter GUI.",
    long_description="A polished desktop autoclicker with a tkinter GUI.",
    author="",
    python_requires=">=3.10",
    packages=find_packages(where="src"),
    package_dir={"": "src"},
    # Note: install_requires was removed in setuptools 75+ and is no longer
    # accepted here. The runtime dependency is declared in requirements.txt
    # and in py2app's `packages` option below. py2app uses modulegraph to
    # trace imports, so it picks up pynput transitively from the entry
    # script's `from pynput.mouse import Button, …` imports.
    app=APP,
    options={"py2app": OPTIONS},
    setup_requires=["py2app"],
    entry_points={
        "console_scripts": [
            "autoclicker=autoclicker.__main__:main",
        ],
    },
)
