"""Placement frames shared by the core, the tiles and the assembly.

Cube frame: core cube centred at the origin, faces at ±core_side/2.
Tile frame: u → +X, v → +Y, visible face toward +Z, back face on Z=0.
`face_frame` maps the tile frame onto a cube face (outward normal = +Z of
the frame) with the in-plane orientation chosen in config.
"""
from __future__ import annotations

import math

from cadgen import build123d as bd

FACES = ("top", "front", "right")

# outward normal and the direction the tile's +u takes before the in-plane turn
_FACE_BASIS = {
    "top": ((0, 0, 1), (1, 0, 0)),     # +Z face, u → +X (so v → +Y)
    "front": ((0, -1, 0), (1, 0, 0)),  # -Y face, u → +X (so v → +Z)
    "right": ((1, 0, 0), (0, 1, 0)),   # +X face, u → +Y (so v → +Z)
}


def face_plane(face: str, core_side: float, orientation_deg: float) -> bd.Plane:
    normal, x_dir = _FACE_BASIS[face]
    origin = tuple(c * core_side / 2 for c in normal)
    plane = bd.Plane(origin=origin, x_dir=x_dir, z_dir=normal)
    return plane.rotated((0, 0, orientation_deg))


def face_location(face: str, core_side: float, orientation_deg: float) -> bd.Location:
    return face_plane(face, core_side, orientation_deg).location


def cube_pose(yaw_deg: float, pitch_deg: float) -> bd.Location:
    """Display pose: yaw about world Z first, then pitch (lean toward the
    viewer at -Y) about world X. Rotation only; translation is set by the
    assembly from the lowest point."""
    return bd.Rotation(pitch_deg, 0, 0) * bd.Rotation(0, 0, yaw_deg)


def lowest_z(shape: bd.Shape) -> float:
    return shape.bounding_box().min.Z


def tilt_axis_check(yaw_deg: float, pitch_deg: float) -> dict:
    """Numbers useful for the report: the cube's body-diagonal direction after posing."""
    pose = cube_pose(yaw_deg, pitch_deg)
    d = bd.Vector(1, -1, 1).normalized()
    v = pose.to_axis().direction if False else (pose * bd.Vertex(d.X, d.Y, d.Z)).to_tuple()
    return {"display_corner_dir": [round(c, 4) for c in v],
            "elevation_deg": round(math.degrees(math.asin(v[2])), 2)}
