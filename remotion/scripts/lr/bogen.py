"""Lay the stills written by bogen.mjs out on one contact sheet: <out>/bogen.jpg (5 per row, label under each)."""
import json
import os
import sys
import textwrap

from PIL import Image, ImageDraw, ImageFont

out = sys.argv[1]
shots = json.load(open(os.path.join(out, "bogen.json"), encoding="utf-8"))
W = 300                       # width of one still on the sheet (the stills are 540 x 960)
H = int(W * 16 / 9)
LAB = 64
COLS = 5
rows = (len(shots) + COLS - 1) // COLS
sheet = Image.new("RGB", (COLS * (W + 12) + 12, rows * (H + LAB + 12) + 12), (24, 24, 24))
d = ImageDraw.Draw(sheet)
try:
    font = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 14)
except OSError:
    font = ImageFont.load_default()
for n, sh in enumerate(shots):
    x, y = 12 + (n % COLS) * (W + 12), 12 + (n // COLS) * (H + LAB + 12)
    im = Image.open(os.path.join(out, sh["file"])).convert("RGB").resize((W, H))
    sheet.paste(im, (x, y))
    for k, line in enumerate(textwrap.wrap(sh["label"], 40)[:3]):
        d.text((x, y + H + 4 + k * 18), line, fill=(230, 230, 230), font=font)
sheet.save(os.path.join(out, "bogen.jpg"), quality=88)
print("BOGEN %s (%d Bilder)" % (os.path.join(out, "bogen.jpg"), len(shots)))
