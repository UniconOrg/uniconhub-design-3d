"""Dominant opaque colours of PNG/JPEG references (quantised, alpha-aware).
usage: sample_colors.py IMG [IMG...]"""
import sys
from collections import Counter
from PIL import Image

for path in sys.argv[1:]:
    im = Image.open(path).convert("RGBA")
    px = im.getdata()
    c = Counter()
    for r, g, b, a in px:
        if a < 250:
            continue
        if max(r, g, b) > 235 and min(r, g, b) > 235:  # white paper
            continue
        c[(r // 4 * 4, g // 4 * 4, b // 4 * 4)] += 1
    total = sum(c.values()) or 1
    print(f"== {path}  ({im.size[0]}x{im.size[1]}, {total} coloured px)")
    for (r, g, b), n in c.most_common(8):
        print(f"   #{r:02X}{g:02X}{b:02X}  {100*n/total:5.1f}%")
