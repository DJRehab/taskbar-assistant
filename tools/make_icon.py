"""Draws the app icon (amber rounded tile with an 'A') as a Windows .ico or a macOS .icns
(picked by the output file's extension)."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1] if len(sys.argv) > 1 else "icon.ico"
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
icns = out.lower().endswith(".icns")
S = 1024 if icns else 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([S * .05, S * .05, S * .95, S * .95], radius=S * .2, fill=(217, 115, 77, 255))
for name in ("segoeuib.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf"):
    try:
        f = ImageFont.truetype(name, int(S * .55))
        break
    except OSError:
        continue
else:
    f = ImageFont.load_default(size=int(S * .55))
d.text((S / 2, S / 2), "A", font=f, fill="white", anchor="mm")
if icns:
    img.save(out)  # Pillow writes every .icns size from the 1024 px image
else:
    img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
