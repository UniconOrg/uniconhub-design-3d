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


def neck_prism(P: dict, offset_xy=(0.0, 0.0)) -> bd.Solid:
    """Square neck under the core's bottom face, in the CUBE frame, extruded
    along local -Z far enough to cross the base plane after posing. `offset_xy`
    slides the neck square across the bottom face (cube-local X/Y)."""
    K, N = P["cube"]["core_side"], P["support"]["neck_side"]
    return bd.Box(N, N, NECK_EXTRA, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)).moved(
        bd.Location((offset_xy[0], offset_xy[1], -K / 2)))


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
    # slide the neck across the cube's bottom face until the support footprint
    # sits under the group's centre of mass (reduces the glue joint's cantilever);
    # a few fixed-point iterations are enough for this smooth problem
    offset = tuple(P["support"].get("neck_offset_xy", [0.0, 0.0]))
    has_support = P["support"].get("enabled", True)
    for _ in range(6 if (has_support and P["support"].get("auto_center_neck", True)) else 1):
        sup = support_solid(P, lift, offset) if has_support else None
        parts = group + ([sup] if has_support else [])
        vol = sum(g.volume for g in parts)
        com = bd.Vector(0, 0, 0)
        for g in parts:
            com += g.center(bd.CenterOf.MASS) * g.volume
        com = com / vol
        if not has_support:
            break
        fc = sup.faces().sort_by(bd.Axis.Z)[0].center()
        if not P["support"].get("auto_center_neck", True):
            break
        d_world = bd.Vector(com.X - fc.X, com.Y - fc.Y, 0)
        if d_world.length < 0.05:
            break
        d_local = (lift.inverse() * bd.Vertex(fc.X + d_world.X, fc.Y + d_world.Y, fc.Z)).to_tuple()
        o_local = (lift.inverse() * bd.Vertex(fc.X, fc.Y, fc.Z)).to_tuple()
        offset = (offset[0] + d_local[0] - o_local[0], offset[1] + d_local[1] - o_local[1])
        # keep the whole neck square inside the cube's bottom face
        lim = (K - P["support"]["neck_side"]) / 2
        offset = (max(-lim, min(lim, offset[0])), max(-lim, min(lim, offset[1])))
    shift = bd.Vector(-com.X, -com.Y, 0)
    max_ov = pose.get("max_front_overhang_mm")
    if max_ov is not None:
        # slide the group back until its front extreme overhangs the base's front
        # face by at most max_ov (costs stability: see reports)
        front = min(c.Y for c in corners) + shift.Y
        limit = -P["base"]["depth"] / 2 - max_ov
        if front < limit:
            shift = shift + bd.Vector(0, limit - front, 0)
    T = bd.Location(tuple(shift)) * lift
    if has_support:
        footprint = support_solid(P, T, offset).faces().sort_by(bd.Axis.Z)[0]     # the face on Z=0
        fc, fa = footprint.center(), footprint.area
    else:
        fc, fa = bd.Vector(0, 0, 0), 0.0
    info = {
        "yaw_deg": pose["yaw_deg"], "pitch_deg": pose["pitch_deg"],
        "cube_centre_height": round(zc, 3), "xy_shift": [round(shift.X, 3), round(shift.Y, 3)],
        "com_offset_from_base_centre_mm": [round(com.X + shift.X, 3), round(com.Y + shift.Y, 3)],
        "lowest_point_above_base": pose["cube_lowest_point_above_base"],
        "group_com_height_mm": round(com.Z, 3),
        "neck_offset_local_xy": [round(offset[0], 3), round(offset[1], 3)],
        "support_footprint_centre_mm": [round(fc.X, 3), round(fc.Y, 3)],
        "support_footprint_area_mm2": round(fa, 1),
        "support_enabled": has_support,
        "sunk_mm": round(max(0.0, -pose["cube_lowest_point_above_base"]), 3),
    }
    return T, info


def support_solid(P: dict, T: bd.Location, offset_xy=None) -> bd.Solid:
    """The inclined support in the BASE frame: neck prism cut at the base plane.
    With no offset given, the solved one from `display_transform` is used."""
    if offset_xy is None:
        offset_xy = tuple(display_transform(P)[1]["neck_offset_local_xy"])
    prism = neck_prism(P, offset_xy).moved(T)
    below = bd.Box(1000, 1000, 1000, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
    return prism.cut(below)
