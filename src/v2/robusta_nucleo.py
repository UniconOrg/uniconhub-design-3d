"""V2 robusta — part `nucleo` (same factory as V1 with config/v2/robusta.json merged)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cadgen import step, stl, threemf  # noqa: E402

from nucleo import build_nucleo
from lib.u_profile import load_letterform  # noqa: E402
from lib.params import load  # noqa: E402


@step(out="../../cad/v2/robusta/STEP/nucleo.step")
@stl(out="../../cad/v2/robusta/STL/nucleo.stl")
@threemf(out="../../cad/v2/robusta/3MF/nucleo.3mf")
def robusta_nucleo():
    P = load("robusta")
    return build_nucleo(P, load_letterform())


if __name__ == "__main__":
    robusta_nucleo()
