"""Build a clean SVG of the UniconHub isotype (hexagonal network + cube) from the
paths extracted out of image00007.ai, dropping the page background and the wordmark.
usage: make_mark_svg.py image00007.json OUT.svg [--max-x 180]"""
import json, sys, argparse
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("out"); ap.add_argument("--max-x", type=float, default=180.0)
a = ap.parse_args()
paths = json.load(open(a.src))
def is_paper(fill):
    return fill is None or all(int(fill[i:i+2], 16) >= 0xF0 for i in (1, 3, 5))
keep = [p for p in paths if p["i"] != 0 and p["bbox"][0] < a.max_x and not is_paper(p["fill"])]
x0 = min(p["bbox"][0] for p in keep); y0 = min(p["bbox"][1] for p in keep)
x1 = max(p["bbox"][2] for p in keep); y1 = max(p["bbox"][3] for p in keep)
def d_of(p):
    d = []
    for it in p["items"]:
        k, pts = it[0], it[1:]
        if k == "l":
            if not d: d.append(f"M{pts[0][0]-x0:.3f},{pts[0][1]-y0:.3f}")
            d.append(f"L{pts[1][0]-x0:.3f},{pts[1][1]-y0:.3f}")
        elif k == "c":
            if not d: d.append(f"M{pts[0][0]-x0:.3f},{pts[0][1]-y0:.3f}")
            d.append("C" + " ".join(f"{q[0]-x0:.3f},{q[1]-y0:.3f}" for q in pts[1:]))
    d.append("Z"); return " ".join(d)
w, h = x1 - x0, y1 - y0
body = "".join(f'<path id="p{p["i"]}" d="{d_of(p)}" fill="{p["fill"]}"/>' for p in keep)
open(a.out, "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w:.3f} {h:.3f}" width="{w:.3f}" height="{h:.3f}">{body}</svg>')
print(f"kept {len(keep)} paths: {[p['i'] for p in keep]}  size {w:.1f}x{h:.1f} pt")
