"""Draws the app icon (amber rounded tile with an 'A') as a Windows .ico."""
import os
import sys
from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1] if len(sys.argv) > 1 else "icon.ico"
os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
S = 256
img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([S * .05, S * .05, S * .95, S * .95], radius=S * .2, fill=(217, 115, 77, 255))
try:
    f = ImageFont.truetype("segoeuib.ttf", int(S * .55))
except OSError:
    f = ImageFont.load_default(size=int(S * .55))
d.text((S / 2, S / 2), "A", font=f, fill="white", anchor="mm")
img.save(out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
