#!/bin/zsh
# Builds "Taskbar Assistant.app" into ./dist (and optionally installs it).
#   ./build_app.sh            -> build only
#   ./build_app.sh --install  -> build + copy to /Applications + launch
set -euo pipefail
cd "$(dirname "$0")"

NAME="Taskbar Assistant"
APP="dist/$NAME.app"
BUNDLE_ID="local.taskbar-assistant"
PY="${PYTHON:-$(command -v python3)}"

echo "→ Building $APP"
rm -rf "$APP"
mkdir -p "$APP/Contents/MacOS" "$APP/Contents/Resources"

# Python environment lives inside the bundle
"$PY" -m venv "$APP/Contents/Resources/venv"
"$APP/Contents/Resources/venv/bin/pip" install -q --disable-pip-version-check -r requirements.txt
chflags -R nohidden "$APP/Contents/Resources/venv"   # Qt skips hidden files (its plugins)
cp assistant.py "$APP/Contents/Resources/"
rsync -a --exclude __pycache__ ta "$APP/Contents/Resources/"

# Launcher
cat > "$APP/Contents/MacOS/TaskbarAssistant" <<'EOF'
#!/bin/zsh
RES="$(cd "$(dirname "$0")/../Resources" && pwd)"
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/usr/sbin:/sbin"
mkdir -p "$HOME/Library/Logs"
# already running? do nothing
pgrep -f "$RES/assistant.py" >/dev/null && exit 0
# detach Python from the launcher so macOS shows its menu bar item
nohup "$RES/venv/bin/python" "$RES/assistant.py" >> "$HOME/Library/Logs/TaskbarAssistant.log" 2>&1 &
disown
exit 0
EOF
chmod +x "$APP/Contents/MacOS/TaskbarAssistant"

# Icon: render a big "◎" into an .icns
ICONSET="$(mktemp -d)/AppIcon.iconset"
mkdir -p "$ICONSET"
"$APP/Contents/Resources/venv/bin/python" - "$ICONSET" <<'EOF'
import sys
from AppKit import (NSImage, NSBitmapImageRep, NSColor, NSBezierPath, NSFont,
                    NSString, NSFontAttributeName, NSForegroundColorAttributeName,
                    NSPNGFileType, NSMakeRect, NSGraphicsContext)
out = sys.argv[1]
for s in (16, 32, 64, 128, 256, 512, 1024):
    rep = NSBitmapImageRep.alloc().initWithBitmapDataPlanes_pixelsWide_pixelsHigh_bitsPerSample_samplesPerPixel_hasAlpha_isPlanar_colorSpaceName_bytesPerRow_bitsPerPixel_(
        None, s, s, 8, 4, True, False, "NSCalibratedRGBColorSpace", 0, 0)
    NSGraphicsContext.saveGraphicsState()
    NSGraphicsContext.setCurrentContext_(NSGraphicsContext.graphicsContextWithBitmapImageRep_(rep))
    NSColor.colorWithCalibratedRed_green_blue_alpha_(0.85, 0.45, 0.30, 1).set()
    NSBezierPath.bezierPathWithRoundedRect_xRadius_yRadius_(NSMakeRect(s*.05, s*.05, s*.9, s*.9), s*.2, s*.2).fill()
    attrs = {NSFontAttributeName: NSFont.boldSystemFontOfSize_(s*.55),
             NSForegroundColorAttributeName: NSColor.whiteColor()}
    t = NSString.stringWithString_("A")
    sz = t.sizeWithAttributes_(attrs)
    t.drawAtPoint_withAttributes_(((s-sz.width)/2, (s-sz.height)/2), attrs)
    NSGraphicsContext.restoreGraphicsState()
    png = rep.representationUsingType_properties_(NSPNGFileType, None)
    if s <= 512: png.writeToFile_atomically_(f"{out}/icon_{s}x{s}.png", True)
    if s >= 32: png.writeToFile_atomically_(f"{out}/icon_{s//2}x{s//2}@2x.png", True)
EOF
iconutil -c icns "$ICONSET" -o "$APP/Contents/Resources/AppIcon.icns"

cat > "$APP/Contents/Info.plist" <<EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>CFBundleName</key><string>$NAME</string>
  <key>CFBundleDisplayName</key><string>$NAME</string>
  <key>CFBundleIdentifier</key><string>$BUNDLE_ID</string>
  <key>CFBundleExecutable</key><string>TaskbarAssistant</string>
  <key>CFBundleIconFile</key><string>AppIcon</string>
  <key>CFBundlePackageType</key><string>APPL</string>
  <key>CFBundleShortVersionString</key><string>2.9.1</string>
  <key>CFBundleVersion</key><string>16</string>
  <key>LSUIElement</key><true/>
  <key>LSMinimumSystemVersion</key><string>12.0</string>
  <key>NSHighResolutionCapable</key><true/>
</dict></plist>
EOF

codesign --force --deep --sign - "$APP" 2>/dev/null || true
echo "✓ Built $APP"

if [[ "${1:-}" == "--install" ]]; then
  pkill -f "Taskbar Assistant.app/Contents/Resources/assistant.py" 2>/dev/null || true
  rm -rf "/Applications/$NAME.app"
  mv "$APP" /Applications/   # move, not copy: keeps a single app on disk
  rmdir dist 2>/dev/null || true
  open "/Applications/$NAME.app"
  echo "✓ Installed to /Applications and launched"
fi
