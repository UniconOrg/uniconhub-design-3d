"""Single source of parameters for every model: config/params.json.

Models call `P = load()` inside their body (cadgen tracks the file as an input).
Paths inside the JSON are relative to the repo root.
"""
from __future__ import annotations

import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[2]
PARAMS_FILE = ROOT / "config" / "params.json"


def load() -> dict:
    with open(PARAMS_FILE, encoding="utf-8") as f:
        return json.load(f)


def repo_path(rel: str) -> str:
    return str(ROOT / rel)


def tile_size(P: dict) -> float:
    """U tile square = core side minus the visible black margin on both sides."""
    return P["cube"]["core_side"] - 2 * P["cube"]["face_margin"]
