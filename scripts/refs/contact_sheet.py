"""Contact sheet of raster references. usage: contact_sheet.py OUT.png IMG..."""
import sys, pathlib
from PIL import Image, ImageDraw
out, files = sys.argv[1], sys.argv[2:]
cell, cols = 420, 4
rows = (len(files) + cols - 1) // cols
sheet = Image.new("RGB", (cols * cell, rows * (cell + 40)), "#DDDDDD")
dr = ImageDraw.Draw(sheet)
for k, f in enumerate(files):
    im = Image.open(f).convert("RGBA")
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255)); bg.alpha_composite(im); im = bg.convert("RGB")
    im.thumbnail((cell - 10, cell - 10))
    x, y = (k % cols) * cell, (k // cols) * (cell + 40)
    sheet.paste(im, (x + 5, y + 5))
    label = f"{k}: " + "/".join(pathlib.Path(f).parts[-2:])
    dr.text((x + 5, y + cell + 2), label[:60], fill="black"); dr.text((x + 5, y + cell + 16), label[60:120], fill="black")
sheet.save(out); print("wrote", out, sheet.size)
