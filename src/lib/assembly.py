"""Assembly factory shared by V1 (`src/trofeo.py`, linked part models) and the
V2 variants (`src/v2/*.py`, parts built inline from the same factories).
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import srgb

from lib.display import display_transform
from lib.frames import FACES, face_location
from lib.u_profile import load_letterform


def place_tiles(P: dict, tile: bd.Shape, T: bd.Location) -> list[bd.Shape]:
    K = P["cube"]["core_side"]
    tiles = []
    for face in FACES:
        t = tile.moved(T * face_location(face, K, P["orientation_deg"][face]))
        colour = P["colors"]["assignment"][face]
        t.label = f"u_tile:{face}_{colour}"
        t.color = srgb(P["colors"][colour])
        tiles.append(t)
    return tiles


def build_trofeo_inline(P: dict) -> bd.Compound:
    """Whole trophy from the part factories (no linked child models)."""
    from base import build_base
    from nucleo import build_nucleo
    from soporte import build_soporte
    from u_tile import build_u_tile

    L = load_letterform()
    T, _ = display_transform(P)
    children = [build_base(P)]
    if P["support"].get("enabled", True):
        children.append(build_soporte(P))
    core = build_nucleo(P, L).moved(T)
    core.label = "nucleo"
    children.append(core)
    children += place_tiles(P, build_u_tile(P, L), T)
    return bd.Compound(children=children, label=f"trofeo_uniconhub_{P.get('variant', 'v1')}")
