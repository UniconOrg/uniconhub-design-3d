"""V2 robusta — part `u_tile` (same factory as V1 with config/v2/robusta.json merged)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cadgen import step, stl, threemf  # noqa: E402

from u_tile import build_u_tile
from lib.u_profile import load_letterform  # noqa: E402
from lib.params import load  # noqa: E402


@step(out="../../cad/v2/robusta/STEP/u_tile.step")
@stl(out="../../cad/v2/robusta/STL/u_tile.stl")
@threemf(out="../../cad/v2/robusta/3MF/u_tile.3mf")
def robusta_u_tile():
    P = load("robusta")
    return build_u_tile(P, load_letterform(), P['colors']['cyan'])


if __name__ == "__main__":
    robusta_u_tile()
