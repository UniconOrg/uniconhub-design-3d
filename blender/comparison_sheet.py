"""Compose the four premium heroes (V1 + V2 variants) into one labelled 2x2 sheet.

usage (from the repo root):
    tools/.venv-tools/bin/python blender/comparison_sheet.py --dir renders/v2 --out renders/v2/comparison_sheet.png
Only PIL is used: the PNGs are scaled to half size (960x720), placed on a dark sheet and
labelled with Roboto Bold from tools/fonts. Nothing in the renders is retouched.
"""
from __future__ import annotations

import argparse
import os

from PIL import Image, ImageDraw, ImageFont

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PANELS = [("v1_hero.png", "V1"), ("robusta_hero.png", "V2 robusta"),
          ("intermedia_hero.png", "V2 intermedia"), ("minimal_hero.png", "V2 minimal")]

ap = argparse.ArgumentParser()
ap.add_argument("--dir", default=os.path.join(REPO, "renders", "v2"))
ap.add_argument("--out", default=None)
ap.add_argument("--panel-width", type=int, default=960)
args = ap.parse_args()
out = args.out or os.path.join(args.dir, "comparison_sheet.png")

PW = args.panel_width
PH = PW * 3 // 4
GAP, LABEL_H, MARGIN = 24, 56, 24
font = ImageFont.truetype(os.path.join(REPO, "tools", "fonts", "Roboto-Bold.ttf"), 30)
cols, rows = 2, 2
W = MARGIN * 2 + cols * PW + (cols - 1) * GAP
Hh = MARGIN * 2 + rows * (PH + LABEL_H) + (rows - 1) * GAP
sheet = Image.new("RGB", (W, Hh), (16, 16, 18))
draw = ImageDraw.Draw(sheet)
for i, (fname, label) in enumerate(PANELS):
    r, c = divmod(i, cols)
    x = MARGIN + c * (PW + GAP)
    y = MARGIN + r * (PH + LABEL_H + GAP)
    path = os.path.join(args.dir, fname)
    if not os.path.exists(path):
        raise SystemExit(f"missing {path}")
    img = Image.open(path).convert("RGB").resize((PW, PH), Image.LANCZOS)
    draw.rectangle([x, y, x + PW, y + LABEL_H], fill=(28, 28, 32))
    tw = draw.textlength(label, font=font)
    draw.text((x + (PW - tw) / 2, y + (LABEL_H - 30) / 2 - 4), label, font=font, fill=(235, 235, 240))
    sheet.paste(img, (x, y + LABEL_H))
sheet.save(out, optimize=True)
print("wrote", out, sheet.size)
