#!/usr/bin/env bash
# Build AutoClicker.app from src/autoclicker/__main__.py using py2app.
# Run from the project root: `./build.sh`
set -euo pipefail

cd "$(dirname "$0")"

echo "==> Installing build dependencies (py2app, pynput)"
python3 -m pip install --user py2app pynput

echo "==> Cleaning previous build"
rm -rf build dist

echo "==> Building AutoClicker.app"
python3 setup.py py2app

APP="dist/AutoClicker.app"

if [[ ! -d "$APP" ]]; then
  echo "Build failed: $APP not found" >&2
  exit 1
fi

echo "==> Ad-hoc codesigning"
# An ad-hoc signature keeps Gatekeeper from refusing to launch. Replace
# with a Developer ID identity (`--sign "Developer ID Application: …"`)
# before distributing.
codesign --force --deep --sign - "$APP" || true

echo
echo "Build complete."
echo "  App bundle: $APP"
echo "  Launch with: open \"$APP\""
echo
echo "Local use"
echo "  - On macOS, grant Accessibility permission to the bundled binary"
echo "    so the global hotkey works:"
echo "      System Settings → Privacy & Security → Accessibility"
echo "    (the bundle path is /Applications/AutoClicker.app or ./$APP)"
echo "  - If macOS still warns about an unidentified developer, run:"
echo "      xattr -dr com.apple.quarantine \"$APP\""
echo
echo "Distribution (optional)"
echo "  Ad-hoc codesigning only satisfies Gatekeeper on *this* machine. To"
echo "  ship the .app to other Macs, sign with a Developer ID Application"
echo "  identity and submit for notarization:"
echo "      export DEVELOPER_ID=\"Developer ID Application: Your Name (TEAMID)\""
echo "      codesign --force --deep \\"
echo "               --options runtime \\"
echo "               --entitlements entitlements.plist \\"
echo "               --sign \"\$DEVELOPER_ID\" \"$APP\""
echo "      xcrun notarytool submit \"$APP\" --keychain-profile <profile> \\"
echo "               --wait"
echo "  The Hardened Runtime ('--options runtime') is required by notarization"
echo "  but can interfere with pynput's CGEventTap. An entitlements.plist with"
echo "  at least the following is typically needed:"
echo "      com.apple.security.cs.allow-jit"
echo "      com.apple.security.cs.allow-unsigned-executable-memory"
echo "  See https://developer.apple.com/documentation/security/hardened_runtime"
