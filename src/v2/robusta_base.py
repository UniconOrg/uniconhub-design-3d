"""V2 robusta — part `base` (same factory as V1 with config/v2/robusta.json merged)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cadgen import step, stl, threemf  # noqa: E402

from base import build_base  # noqa: E402
from lib.params import load  # noqa: E402


@step(out="../../cad/v2/robusta/STEP/base.step")
@stl(out="../../cad/v2/robusta/STL/base.stl", mesh_tolerance=4e-4)
@threemf(out="../../cad/v2/robusta/3MF/base.3mf")
def robusta_base():
    P = load("robusta")
    return build_base(P)


if __name__ == "__main__":
    robusta_base()
