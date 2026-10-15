"""Shared peg / hole geometry so every joint in the trophy uses one system."""
from __future__ import annotations

from cadgen import build123d as bd


def peg(diameter: float, length: float, tip_chamfer: float) -> bd.Solid:
    """Integrated alignment peg, base at z=0 growing +Z, chamfered tip."""
    cyl = bd.Cylinder(diameter / 2, length, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MIN))
    top_edges = cyl.edges().filter_by(bd.GeomType.CIRCLE).sort_by(bd.Axis.Z)[-1]
    return cyl.chamfer(tip_chamfer, None, [top_edges])


def hole_tool(diameter: float, radial_clearance: float, depth: float) -> bd.Solid:
    """Blind-hole cutter, from z=0 going -Z (apply on a face after locating)."""
    r = diameter / 2 + radial_clearance
    return bd.Cylinder(r, depth, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX))
