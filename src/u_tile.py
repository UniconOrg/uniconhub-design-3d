"""Master U tile: the single part that is printed three times (cyan, blue, purple).

Datum: centre of the outer envelope at XY origin, back face on Z=0, visible
face at Z=thickness, pegs growing into -Z.
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step, stl, threemf

from lib.params import load, tile_size
from lib.pegs import peg
from lib.u_profile import load_letterform, peg_points, u_face


def build_u_tile(P: dict, L: dict, colour_hex: str | None = None) -> bd.Solid:
    T = P["u_tile"]["thickness"]
    size = tile_size(P)
    face = u_face(L, size)
    body = bd.extrude(face, T)
    top = body.faces().sort_by(bd.Axis.Z)[-1]
    body = body.chamfer(P["u_tile"]["visible_chamfer"], None, top.edges())
    pt = P["u_tile"]
    for x, y in peg_points(L, size):
        p = peg(pt["peg_diameter"], pt["peg_length"], pt["peg_tip_chamfer"])
        # peg base on the back face, growing -Z
        p = p.moved(bd.Location((x, y, 0), (180, 0, 0)))
        body = body.fuse(p)
    body = body.clean()
    body.label = "u_tile"
    if colour_hex:
        body.color = srgb(colour_hex)
    return body


@step(out="../cad/STEP/u_tile.step")
@stl(out="../cad/STL/u_tile.stl")
@threemf(out="../cad/3MF/u_tile.3mf")
def u_tile():
    P, L = load(), load_letterform()
    return build_u_tile(P, L, P["colors"]["cyan"])


if __name__ == "__main__":
    u_tile()
