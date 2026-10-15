"""Black rectangular base with the UniconHub isotype and lettering in low relief
on the front face (-Y), and two pegs on top for the inclined support.

Datum: centre of the top face at the origin (base occupies Z in [-height, 0]).
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step, stl, threemf

from lib.display import display_transform
from lib.params import load, repo_path
from lib.pegs import peg


def _front_relief(P: dict) -> bd.Solid:
    """Isotype + title + subtitle as one raised solid on the XZ plane (Y=0),
    extruding toward -Y by relief_height. Laid out centred on X=0."""
    B = P["base"]
    h_rel = B["front_relief_height"]
    mark_h, cap_t, cap_s = B["mark_height"], B["title_cap_height"], B["subtitle_cap_height"]
    gap = 4.0

    # isotype from the brand vector (SVG units are PDF points; scale to mark_h)
    mark_faces = [f for f in bd.import_svg(repo_path(B["mark_svg"])) if isinstance(f, bd.Face)]
    mark = bd.Compound(mark_faces)
    bb = mark.bounding_box()
    scale = mark_h / bb.size.Y
    mark = mark.scale(scale)
    bb = mark.bounding_box()
    mark = mark.moved(bd.Location((-bb.min.X, -bb.min.Y, 0)))      # bottom-left at origin
    mark_w = bb.size.X

    # text: Roboto per the brand guide; font_size is the em size, cap height ≈ 0.711 em in Roboto
    title = bd.Text(B["title_text"], font_size=cap_t / 0.711, font_path=repo_path(B["font_title"]),
                    align=(bd.Align.MIN, bd.Align.MIN))
    sub = bd.Text(B["subtitle_text"], font_size=cap_s / 0.711, font_path=repo_path(B["font_subtitle"]),
                  align=(bd.Align.MIN, bd.Align.MIN))
    tb, sb = title.bounding_box(), sub.bounding_box()
    text_w = max(tb.size.X, sb.size.X)
    block_h = tb.size.Y + 2.0 + sb.size.Y
    total_w = mark_w + gap + text_w

    x0 = -total_w / 2
    y_mark = -mark_h / 2
    mark = mark.moved(bd.Location((x0, y_mark, 0)))
    tx = x0 + mark_w + gap
    sub = sub.moved(bd.Location((tx - sb.min.X, -block_h / 2 - sb.min.Y, 0)))
    title = title.moved(bd.Location((tx - tb.min.X, -block_h / 2 + sb.size.Y + 2.0 - tb.min.Y, 0)))

    # extrude every face on its own and fuse: the mark's paths overlap each other
    solid = None
    for f in [*mark.faces(), *title.faces(), *sub.faces()]:
        s = bd.extrude(f, h_rel)
        solid = s if solid is None else solid.fuse(s)
    solid = solid.clean()
    # drawn in XY (y up); stand it on the front face: X stays X, Y→Z, extrusion → -Y
    return solid.moved(bd.Location((0, 0, 0), (90, 0, 0)))


def build_base(P: dict) -> bd.Solid:
    B, pt = P["base"], P["u_tile"]
    W, D, H = B["width"], B["depth"], B["height"]
    body = bd.Box(W, D, H, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    top = body.faces().sort_by(bd.Axis.Z)[-1]
    body = body.chamfer(B["top_chamfer"], None, top.edges())
    # pegs up into the support, centred on the support's footprint (the base
    # prints top-up, so pegs grow +Z cleanly)
    _, info = display_transform(P)
    fx, fy = info["support_footprint_centre_mm"]
    pitch = P["support"]["peg_pitch"]
    for x in (-pitch / 2, pitch / 2):
        p = peg(pt["peg_diameter"], pt["peg_length"], pt["peg_tip_chamfer"])
        body = body.fuse(p.moved(bd.Location((fx + x, fy, 0))))
    # front relief, centred on the front face
    relief = _front_relief(P).moved(bd.Location((0, -D / 2, -H / 2)))
    body = body.fuse(relief).clean()
    body.label = "base"
    body.color = srgb(P["colors"]["black"])
    return body


@step(out="../cad/STEP/base.step")
@stl(out="../cad/STL/base.stl")
@threemf(out="../cad/3MF/base.3mf")
def base():
    return build_base(load())


if __name__ == "__main__":
    base()
