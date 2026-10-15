"""Single source of parameters for every model: config/params.json.

Models call `P = load()` inside their body (cadgen tracks the file as an input).
Paths inside the JSON are relative to the repo root.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARAMS_FILE = ROOT / "config" / "params.json"


VARIANTS_DIR = ROOT / "config" / "v2"


def _deep_merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        out[k] = _deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else v
    return out


def load(variant: str | None = None) -> dict:
    """V1 parameters, or V1 with a `config/v2/<variant>.json` overlay merged on top."""
    with open(PARAMS_FILE, encoding="utf-8") as f:
        P = json.load(f)
    if variant:
        with open(VARIANTS_DIR / f"{variant}.json", encoding="utf-8") as f:
            P = _deep_merge(P, json.load(f))
        P["variant"] = variant
    return P


def repo_path(rel: str) -> str:
    return str(ROOT / rel)


def tile_size(P: dict) -> float:
    """U tile square = core side minus the visible black margin on both sides."""
    return P["cube"]["core_side"] - 2 * P["cube"]["face_margin"]
