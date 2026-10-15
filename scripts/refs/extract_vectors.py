"""Dump the vector paths of a PDF-compatible .ai file: JSON + SVG + per-colour summary.
usage: extract_vectors.py FILE.ai OUTDIR"""
import json, sys, pathlib
import pymupdf

src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
doc = pymupdf.open(src)
page = doc[0]
print(f"== {src.name}: page {page.rect.width:.1f}x{page.rect.height:.1f} pt, {len(doc)} page(s)")
paths = page.get_drawings()
summary = []
svg_parts = []
for i, p in enumerate(paths):
    fill = p.get("fill")
    hexfill = "#%02X%02X%02X" % tuple(int(round(v * 255)) for v in fill) if fill else None
    d, pts = [], []
    for it in p["items"]:
        kind = it[0]
        if kind == "l":
            a, b = it[1], it[2]
            if not d: d.append(f"M{a.x:.3f},{a.y:.3f}")
            d.append(f"L{b.x:.3f},{b.y:.3f}"); pts += [(a.x, a.y), (b.x, b.y)]
        elif kind == "c":
            a, c1, c2, b = it[1], it[2], it[3], it[4]
            if not d: d.append(f"M{a.x:.3f},{a.y:.3f}")
            d.append(f"C{c1.x:.3f},{c1.y:.3f} {c2.x:.3f},{c2.y:.3f} {b.x:.3f},{b.y:.3f}"); pts += [(a.x, a.y), (b.x, b.y)]
        elif kind == "re":
            r = it[1]; d.append(f"M{r.x0},{r.y0}H{r.x1}V{r.y1}H{r.x0}Z"); pts += [(r.x0, r.y0), (r.x1, r.y1)]
        elif kind == "qu":
            q = it[1]; d.append(f"M{q.ul.x},{q.ul.y}L{q.ur.x},{q.ur.y}L{q.lr.x},{q.lr.y}L{q.ll.x},{q.ll.y}Z")
            pts += [(q.ul.x, q.ul.y), (q.lr.x, q.lr.y)]
    if p.get("closePath"): d.append("Z")
    rect = p["rect"]
    summary.append({"i": i, "fill": hexfill, "stroke": p.get("color"), "n_items": len(p["items"]),
                    "bbox": [round(rect.x0, 2), round(rect.y0, 2), round(rect.x1, 2), round(rect.y1, 2)],
                    "items": [[it[0]] + [[round(v.x, 3), round(v.y, 3)] for v in it[1:] if hasattr(v, "x")] for it in p["items"]]})
    svg_parts.append(f'<path d="{" ".join(d)}" fill="{hexfill or "none"}" stroke="{"#000" if p.get("color") else "none"}" stroke-width="0.3"/>')
(out / f"{src.stem}.json").write_text(json.dumps(summary, indent=1))
w, h = page.rect.width, page.rect.height
(out / f"{src.stem}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">' + "".join(svg_parts) + "</svg>")
pix = page.get_pixmap(dpi=300); pix.save(out / f"{src.stem}.png")
for s in summary:
    print(f"  path {s['i']:3d} fill={s['fill']} items={s['n_items']:3d} bbox={s['bbox']}")
print(f"  text: {page.get_text().strip()[:200]!r}")
