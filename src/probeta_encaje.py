"""Fit test coupon for the peg/hole joint, at real scale.

An L-shaped coupon: the horizontal leg has one hole per clearance variant
(holes printed vertically, as in the core's top face and the base); the
vertical leg repeats them as horizontal holes (as in the core's front/right
faces). Two sample pegs, identical to the tile pegs, are printed beside it.
Each hole is labelled by its clearance in hundredths of a mm.
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import step, stl, threemf

from lib.params import load, repo_path
from lib.pegs import hole_tool, peg

LEG_THICKNESS = 8.0
PITCH = 12.0
LABEL_DEPTH = 0.5


def build_probeta(P: dict) -> bd.Compound:
    pt, J = P["u_tile"], P["joints"]
    clearances = J["probeta_clearances"]
    n = len(clearances)
    length = PITCH * (n + 1)
    depth = pt["peg_length"] + J["peg_hole_extra_depth"]

    flat = bd.Box(length, 24, LEG_THICKNESS, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
    wall = bd.Box(length, LEG_THICKNESS, 24, align=(bd.Align.MIN, bd.Align.MIN, bd.Align.MIN))
    body = flat.fuse(wall.moved(bd.Location((0, 24 - LEG_THICKNESS, 0))))
    font = repo_path(P["base"]["font_title"])
    for i, c in enumerate(clearances):
        x = PITCH * (i + 1)
        tool = hole_tool(pt["peg_diameter"], c, depth)
        # vertical hole in the flat leg (from the top face)
        body = body.cut(tool.moved(bd.Location((x, 8, LEG_THICKNESS))))
        # horizontal hole in the wall (from the front face of the wall)
        body = body.cut(tool.moved(bd.Location((x, 24 - LEG_THICKNESS, 16), (90, 0, 0))))
        label = bd.Text(f"{int(round(c * 100)):02d}", font_size=4, font_path=font)
        label = bd.extrude(label, LABEL_DEPTH)
        body = body.cut(label.moved(bd.Location((x, 2.5, LEG_THICKNESS - LABEL_DEPTH))))
    body = body.clean()
    body.label = "probeta"

    pegs = []
    for k in range(2):
        p = peg(pt["peg_diameter"], pt["peg_length"], pt["peg_tip_chamfer"])
        p = p.moved(bd.Location((length + 8 + k * 8, 6, 0)))
        p.label = f"peg_sample:{k}"
        pegs.append(p)
    return bd.Compound(children=[body, *pegs], label="probeta_encaje")


@step(out="../cad/STEP/probeta_encaje.step")
@stl(out="../cad/STL/probeta_encaje.stl", mesh_tolerance=4e-4)
@threemf(out="../cad/3MF/probeta_encaje.3mf")
def probeta_encaje():
    return build_probeta(load())


if __name__ == "__main__":
    probeta_encaje()
