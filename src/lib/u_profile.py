"""The master U letterform as a 2D face, built from config/u_letterform.json.

One function, one U: every tile is this face extruded; the three tiles differ
only by colour and placement (see frames.py).
"""
from __future__ import annotations

import json

from cadgen import build123d as bd

from lib.params import ROOT

LETTERFORM_FILE = ROOT / "config" / "u_letterform.json"


def load_letterform() -> dict:
    with open(LETTERFORM_FILE, encoding="utf-8") as f:
        return json.load(f)


def u_outline_points(L: dict, size: float) -> list[tuple[float, float]]:
    """Sharp-cornered outline in mm, counter-clockwise, origin at the bottom-left
    of the outer envelope (u=0, v=0). Corners are rounded afterwards."""
    s = size
    H = L["height"] * s
    la, sw = L["left_arm_width"] * s, L["slot_width"] * s
    su0, su1 = la, la + sw                     # slot sides
    vf = L["slot_floor_v"] * s                 # slot floor
    xs = L["base_step_u"] * s                  # base step position
    hs = L["base_step_height"] * s             # left part of base sits this much higher
    return [
        (0.0, hs),          # bottom-left (big round corner)
        (xs, hs),           # step inner corner
        (xs, 0.0),          # step outer corner
        (s, 0.0),           # bottom-right
        (s, H),             # top-right
        (su1, H),           # slot top-right
        (su1, vf),          # slot floor right
        (su0, vf),          # slot floor left
        (su0, H),           # slot top-left
        (0.0, H),           # top-left
    ]


def _nearest_vertex(face: bd.Face, x: float, y: float) -> bd.Vertex:
    return min(face.vertices(), key=lambda v: (v.X - x) ** 2 + (v.Y - y) ** 2)


def u_face(L: dict, size: float, centered: bool = True) -> bd.Face:
    """The U as a planar face in XY (mm). `centered` puts the outer envelope's
    centre at the origin, which is the tile's datum."""
    pts = u_outline_points(L, size)
    face = bd.make_face(bd.Polyline(*pts, close=True)).faces()[0]
    s = size
    H = L["height"] * s
    la, sw = L["left_arm_width"] * s, L["slot_width"] * s
    vf, xs, hs = L["slot_floor_v"] * s, L["base_step_u"] * s, L["base_step_height"] * s
    r = L["corner_radii"]
    rounds = [
        (r["bottom_left"], (0.0, hs)),
        (r["step_inner"], (xs, hs)),
        (r["step_outer"], (xs, 0.0)),
        (r["bottom_right"], (s, 0.0)),
        (r["top_right"], (s, H)),
        (r["slot_top_right"], (la + sw, H)),
        (L["slot_floor_radius"], (la + sw, vf)),
        (L["slot_floor_radius"], (la, vf)),
        (r["slot_top_left"], (la, H)),
        (r["top_left"], (0.0, H)),
    ]
    for radius, (x, y) in rounds:
        face = face.fillet_2d(radius * s, [_nearest_vertex(face, x, y)])
    if centered:
        face = face.moved(bd.Location((-s / 2, -H / 2, 0)))
    return face


def peg_points(L: dict, size: float) -> list[tuple[float, float]]:
    """Peg centres in the centred tile frame (mm)."""
    H = L["height"] * size
    return [(u * size - size / 2, v * size - H / 2) for u, v in L["peg_positions_uv"]]
