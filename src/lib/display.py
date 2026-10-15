"""Display pose of the cube over the base, and the inclined support's geometry.

Base frame: base top face is Z=0, centre at the origin, viewer at -Y.
`display_transform` returns the Location that takes the cube frame (core
centred at the origin) into the base frame, computed only from params and a
corner-based lowest-point estimate, so the support and the assembly agree.
"""
from __future__ import annotations

import itertools

from cadgen import build123d as bd

from lib.frames import cube_pose, face_plane, FACES
from lib.params import tile_size

NECK_EXTRA = 200.0  # how far the neck prism is extruded past the base plane before cutting


def _posed_corners(P: dict, R: bd.Location) -> list[bd.Vector]:
    """Corners of the core and of the three tile envelopes after rotation R."""
    K, T, S = P["cube"]["core_side"], P["u_tile"]["thickness"], tile_size(P)
    pts = [bd.Vector(x, y, z) for x, y, z in itertools.product((-K / 2, K / 2), repeat=3)]
    for face in FACES:
        pl = face_plane(face, K, P["orientation_deg"][face])
        for u, v, w in itertools.product((-S / 2, S / 2), (-S / 2, S / 2), (0.0, T)):
            pts.append(pl.from_local_coords((u, v, w)))
    return [bd.Vector((R * bd.Vertex(p.X, p.Y, p.Z)).to_tuple()) for p in pts]


def neck_prism(P: dict) -> bd.Solid:
    """Square neck under the core's bottom face, in the CUBE frame, extruded
    along local -Z far enough to cross the base plane after posing."""
    K, N = P["cube"]["core_side"], P["support"]["neck_side"]
    return bd.Box(N, N, NECK_EXTRA, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)).moved(
        bd.Location((0, 0, -K / 2)))


def display_transform(P: dict) -> tuple[bd.Location, dict]:
    pose = P["pose"]
    R = cube_pose(pose["yaw_deg"], pose["pitch_deg"])
    corners = _posed_corners(P, R)
    min_z = min(c.Z for c in corners)
    zc = pose["cube_lowest_point_above_base"] - min_z
    lift = bd.Location((0, 0, zc)) * R
    # place the cube group so that its centre of mass (uniform density; tiles
    # approximated as full boxes) projects onto the base centre: that is what
    # keeps the trophy stable, not the support's footprint
    K, T_tile, S = P["cube"]["core_side"], P["u_tile"]["thickness"], tile_size(P)
    group = [bd.Box(K, K, K).moved(lift)]
    for face in FACES:
        pl = face_plane(face, K, P["orientation_deg"][face])
        box = bd.Box(S, S, T_tile, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
        group.append(box.moved(lift * pl.location))
    group.append(support_solid(P, lift))
    vol = sum(g.volume for g in group)
    com = bd.Vector(0, 0, 0)
    for g in group:
        com += g.center(bd.CenterOf.MASS) * g.volume
    com = com / vol
    T = bd.Location((-com.X, -com.Y, 0)) * lift
    footprint = support_solid(P, T).faces().sort_by(bd.Axis.Z)[0]     # the face on Z=0
    fc = footprint.center()
    info = {
        "yaw_deg": pose["yaw_deg"], "pitch_deg": pose["pitch_deg"],
        "cube_centre_height": round(zc, 3), "xy_shift": [round(-com.X, 3), round(-com.Y, 3)],
        "lowest_point_above_base": pose["cube_lowest_point_above_base"],
        "group_com_height_mm": round(com.Z, 3),
        "support_footprint_centre_mm": [round(fc.X, 3), round(fc.Y, 3)],
        "support_footprint_area_mm2": round(footprint.area, 1),
    }
    return T, info


def support_solid(P: dict, T: bd.Location) -> bd.Solid:
    """The inclined support in the BASE frame: neck prism cut at the base plane."""
    prism = neck_prism(P).moved(T)
    below = bd.Box(1000, 1000, 1000, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return prism.cut(below)
