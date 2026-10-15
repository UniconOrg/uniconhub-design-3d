"""Black core cube: carries the three U tiles (peg holes on top/front/right)
and the inclined support (peg holes on the bottom face).

Datum: cube centre at the origin.
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb, step, stl, threemf

from lib.display import display_transform
from lib.frames import FACES, face_location
from lib.params import load, tile_size
from lib.pegs import hole_tool
from lib.u_profile import load_letterform, peg_points


def build_nucleo(P: dict, L: dict) -> bd.Solid:
    K = P["cube"]["core_side"]
    body = bd.Box(K, K, K)
    if P["cube"].get("edge_fillet", 0) > 0:
        body = body.fillet(P["cube"]["edge_fillet"], body.edges())
    pt, J = P["u_tile"], P["joints"]
    depth = pt["peg_length"] + J["peg_hole_extra_depth"]
    tool = hole_tool(pt["peg_diameter"], J["peg_hole_radial_clearance"], depth)
    # tile holes: same frame the assembly uses to place the tiles
    for face in FACES:
        loc = face_location(face, K, P["orientation_deg"][face])
        for x, y in peg_points(L, tile_size(P)):
            body = body.cut(tool.moved(loc * bd.Location((x, y, 0))))
    # support holes on the bottom face, along X, centred on the neck square
    # (none when the cube sinks into the base instead of sitting on a support)
    if P["support"].get("enabled", True):
        pitch = P["support"]["peg_pitch"]
        ox, oy = display_transform(P)[1]["neck_offset_local_xy"]
        bottom = bd.Plane(origin=(0, 0, -K / 2), x_dir=(1, 0, 0), z_dir=(0, 0, -1)).location
        for x in (-pitch / 2, pitch / 2):
            # the bottom plane's x runs along +X and its y along -Y (right-handed with z down)
            body = body.cut(tool.moved(bottom * bd.Location((ox + x, -oy, 0))))
    body = body.clean()
    body.label = "nucleo"
    body.color = srgb(P["colors"]["black"])
    return body


@step(out="../cad/STEP/nucleo.step")
@stl(out="../cad/STL/nucleo.stl")
@threemf(out="../cad/3MF/nucleo.3mf")
def nucleo():
    return build_nucleo(load(), load_letterform())


if __name__ == "__main__":
    nucleo()
