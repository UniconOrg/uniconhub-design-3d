"""Root assembly: base + inclined support + core + three placements of the
one U tile, in the display pose. Base frame (base top = Z=0, viewer at -Y).
"""
from __future__ import annotations

from cadgen import build123d as bd
from cadgen import glb, srgb, step

from base import base
from lib.display import display_transform
from lib.frames import FACES, face_location
from lib.params import load
from nucleo import nucleo
from soporte import soporte
from u_tile import u_tile


@step(out="../cad/STEP/trofeo.step")
@glb(out="../cad/GLB/trofeo.glb")
def trofeo():
    P = load()
    T, _ = display_transform(P)
    K = P["cube"]["core_side"]

    b = base()
    b.label = "base"
    s = soporte()
    s.label = "soporte"
    core = nucleo().moved(T)
    core.label = "nucleo"

    tile = u_tile()
    tiles = []
    for face in FACES:
        t = tile.moved(T * face_location(face, K, P["orientation_deg"][face]))
        colour = P["colors"]["assignment"][face]
        t.label = f"u_tile:{face}_{colour}"
        t.color = srgb(P["colors"][colour])
        tiles.append(t)
    return bd.Compound(children=[b, s, core, *tiles], label="trofeo_uniconhub")


if __name__ == "__main__":
    trofeo()
