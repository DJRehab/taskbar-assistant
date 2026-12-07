#!/bin/zsh
# Builds a self-contained "dist/Taskbar Assistant.app" with PyInstaller (no Python needed
# on the Mac running it) + dist/Taskbar-Assistant-<version>-macos.zip. This is what the
# GitHub release ships and what the in-app Update installs. Unsigned (ad-hoc signature):
# the first open of a downloaded copy needs right-click > Open, or System Settings >
# Privacy & Security > Open Anyway. Updates from inside the app don't ask again.
#   ./build_mac.sh            -> build only
#   ./build_mac.sh --install  -> build + replace /Applications/Taskbar Assistant.app + launch
# (build_app.sh is the quick from-source build for development.)
set -euo pipefail
cd "$(dirname "$0")"

NAME="Taskbar Assistant"
APP="dist/$NAME.app"
PY="${PYTHON:-$(command -v python3.13 || command -v python3)}"
VER=$(sed -n 's/^__version__ = "\(.*\)"/\1/p' ta/__init__.py)

[[ -d .venv-build-mac ]] || "$PY" -m venv .venv-build-mac
VPY=.venv-build-mac/bin/python
"$VPY" -m pip install -q --disable-pip-version-check -r requirements.txt pyinstaller
"$VPY" tools/make_icon.py build/icon.icns

"$VPY" -m PyInstaller --noconfirm --clean --windowed \
    --name "$NAME" \
    --icon build/icon.icns \
    --osx-bundle-identifier local.taskbar-assistant \
    --hidden-import ta.mac \
    --exclude-module ta.win \
    assistant.py

# Finish the bundle in a temp folder: iCloud-synced folders (like ~/Desktop) keep adding
# Finder attributes, and codesign refuses a bundle that has them
STAGE=$(mktemp -d)
trap 'rm -rf "$STAGE"' EXIT
SAPP="$STAGE/$NAME.app"
ditto --norsrc --noextattr "$APP" "$SAPP"

# Menu bar app (no Dock icon) + the real version
PLIST="$SAPP/Contents/Info.plist"
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$PLIST" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Set :LSUIElement true" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $VER" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleVersion $VER" "$PLIST" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Add :CFBundleVersion string $VER" "$PLIST"

# Sign again (editing the plist broke PyInstaller's signature; Apple Silicon won't run
# unsigned code). Ad-hoc, but the app is identified by its bundle id, not by the build's
# hash: macOS keeps Accessibility / Screen Recording granted across updates. Nested code
# first, then the bundle with the id-based requirement (with --deep it'd break the rest).
xattr -cr "$SAPP"
codesign --force --deep --sign - "$SAPP"
codesign --force --sign - -r='designated => identifier "local.taskbar-assistant"' "$SAPP"
codesign --verify --deep --strict "$SAPP"

ZIP="dist/Taskbar-Assistant-$VER-macos.zip"
rm -f dist/Taskbar-Assistant-*-macos.zip(N)
ditto -c -k --norsrc --noextattr --keepParent "$SAPP" "$ZIP"   # keeps the frameworks' symlinks
rm -rf "$APP"
ditto "$SAPP" "$APP"
echo "✓ Built $APP and $ZIP ($(uname -m))"

if [[ "${1:-}" == "--install" ]]; then
  pkill -f "$NAME.app/Contents/" 2>/dev/null || true
  sleep 1
  rm -rf "/Applications/$NAME.app"
  ditto "$SAPP" "/Applications/$NAME.app"
  open "/Applications/$NAME.app"
  echo "✓ Installed to /Applications and launched"
fi
