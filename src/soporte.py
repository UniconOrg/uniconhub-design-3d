"""Inclined support between the base and the core.

Shape: the core's neck square extruded along the cube's own axis down to the
base plane (so its walls read as the cube sinking into the base). Pegs on
top go into the core's bottom-face holes; holes underneath take the base's pegs.
Datum: BASE frame (base top = Z=0), same frame as the assembly.
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step, stl, threemf

from lib.display import display_transform, support_solid
from lib.params import load
from lib.pegs import hole_tool, peg


def build_soporte(P: dict) -> bd.Solid:
    T, info = display_transform(P)
    fx, fy = info["support_footprint_centre_mm"]
    body = support_solid(P, T)
    if P["support"].get("edge_chamfer", 0) > 0:
        # the four side edges: the ones that are neither on the top face nor on the base plane
        top = body.faces().sort_by(bd.Axis.Z)[-1]
        bottom = body.faces().sort_by(bd.Axis.Z)[0]
        side = [e for e in body.edges() if e not in top.edges() and e not in bottom.edges()]
        body = body.chamfer(P["support"]["edge_chamfer"], None, side)
    pt, K, pitch = P["u_tile"], P["cube"]["core_side"], P["support"]["peg_pitch"]
    # pegs up into the core's bottom face, centred on the neck square
    # (cube frame: bottom face at z=-K/2, pegs grow +Z)
    ox, oy = info["neck_offset_local_xy"]
    for x in (-pitch / 2, pitch / 2):
        p = peg(pt["peg_diameter"], pt["peg_length"], pt["peg_tip_chamfer"])
        body = body.fuse(p.moved(T * bd.Location((ox + x, oy, -K / 2))))
    # holes in the flat bottom for the base's pegs (bottom prints on the bed: vertical holes)
    J = P["joints"]
    tool = hole_tool(pt["peg_diameter"], J["peg_hole_radial_clearance"], pt["peg_length"] + J["peg_hole_extra_depth"])
    for x in (-pitch / 2, pitch / 2):
        body = body.cut(tool.moved(bd.Location((fx + x, fy, 0), (180, 0, 0))))
    body = body.clean()
    body.label = "soporte"
    body.color = srgb(P["colors"]["black"])
    return body


@step(out="../cad/STEP/soporte.step")
@stl(out="../cad/STL/soporte.stl")
@threemf(out="../cad/3MF/soporte.3mf")
def soporte():
    return build_soporte(load())


if __name__ == "__main__":
    soporte()
