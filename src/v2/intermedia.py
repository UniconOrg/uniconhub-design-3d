"""V2 variant "intermedia": whole trophy built inline from the shared part factories
with config/v2/intermedia.json merged over config/params.json."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cadgen import glb, step  # noqa: E402

from lib.assembly import build_trofeo_inline  # noqa: E402
from lib.params import load  # noqa: E402


@step(out="../../cad/v2/intermedia/trofeo.step")
@glb(out="../../cad/v2/intermedia/trofeo.glb")
def trofeo_intermedia():
    return build_trofeo_inline(load("intermedia"))


if __name__ == "__main__":
    trofeo_intermedia()
