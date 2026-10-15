"""V2 robusta — part `soporte` (same factory as V1 with config/v2/robusta.json merged)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cadgen import step, stl, threemf  # noqa: E402

from soporte import build_soporte  # noqa: E402
from lib.params import load  # noqa: E402


@step(out="../../cad/v2/robusta/STEP/soporte.step")
@stl(out="../../cad/v2/robusta/STL/soporte.stl")
@threemf(out="../../cad/v2/robusta/3MF/soporte.3mf")
def robusta_soporte():
    P = load("robusta")
    return build_soporte(P)


if __name__ == "__main__":
    robusta_soporte()
