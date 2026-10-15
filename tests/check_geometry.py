"""Geometric checks on the SAVED assembly geometry (cad/STEP/trofeo.step via the
model tree): validity, dimensions, U congruence in local coordinates,
interference, peg seating and static stability (uniform-density estimate).

Run from the repo root:  source scripts/env.sh; PYTHONPATH=src cadpy -I tests/check_geometry.py
Writes reports/validation.json and prints a summary. Thresholds are design
decisions and are recorded in the JSON.
"""
from __future__ import annotations

import itertools
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cadgen import build123d as bd  # noqa: E402
from cadgen.geometry import overlap_volume  # noqa: E402

from lib.display import display_transform, support_solid  # noqa: E402
from lib.params import load, tile_size  # noqa: E402
from lib.pegs import peg  # noqa: E402
from trofeo import trofeo  # noqa: E402
from u_tile import u_tile  # noqa: E402

OVERLAP_TOL_MM3 = 0.01      # anything above this is an interference
CONGRUENCE_TOL_MM3 = 0.01   # symmetric-difference volume tolerance between tiles
PEG_SEAT_TOL_MM3 = 0.5


def solids_of(shape: bd.Shape) -> list[bd.Solid]:
    return list(shape.solids())


def bbox_mm(shape: bd.Shape) -> list[float]:
    bb = shape.bounding_box()
    return [round(bb.size.X, 3), round(bb.size.Y, 3), round(bb.size.Z, 3)]


def main() -> int:
    P = load()
    asm = trofeo()
    parts = {c.label: c for c in asm.children}
    report: dict = {"assembly": asm.label, "parts": {}, "checks": {}}
    ok_all = True

    # 1. validity, closedness, volume, bbox
    for label, part in parts.items():
        sols = solids_of(part)
        valid = all(s.is_valid for s in sols)
        closed = all(s.volume > 0 for s in sols)
        report["parts"][label] = {
            "solids": len(sols), "valid": valid, "positive_volume": closed,
            "volume_mm3": round(part.volume, 2), "bbox_mm": bbox_mm(part),
            "centre_of_mass_mm": [round(c, 3) for c in tuple(part.center(bd.CenterOf.MASS))],
        }
        ok_all &= valid and closed and len(sols) == 1

    # 2. U congruence in LOCAL coordinates: undo each placement, compare with the master
    master = u_tile()
    vm = master.volume
    cong = {}
    tiles = {k: v for k, v in parts.items() if k.startswith("u_tile")}
    local = {}
    for label, t in tiles.items():
        back = t.moved(t.location.inverse())
        local[label] = back
        inter = overlap_volume(back.solids()[0], master.solids()[0])
        symdiff = back.volume + vm - 2 * inter
        cong[label] = {"volume_mm3": round(back.volume, 3), "intersection_with_master_mm3": round(inter, 3),
                       "symmetric_difference_mm3": round(symdiff, 4), "congruent": symdiff < CONGRUENCE_TOL_MM3}
        ok_all &= symdiff < CONGRUENCE_TOL_MM3
    for a, b in itertools.combinations(local, 2):
        inter = overlap_volume(local[a].solids()[0], local[b].solids()[0])
        cong[f"{a} vs {b}"] = {"symmetric_difference_mm3": round(local[a].volume + local[b].volume - 2 * inter, 4)}
    report["checks"]["u_congruence_local_frame"] = cong

    # 3. interference between every pair of bodies in the display pose
    inter = {}
    for a, b in itertools.combinations(parts, 2):
        v = overlap_volume(parts[a].solids()[0], parts[b].solids()[0])
        inter[f"{a} | {b}"] = round(v, 4)
        ok_all &= v < OVERLAP_TOL_MM3
    report["checks"]["interference_mm3"] = inter
    report["checks"]["interference_tolerance_mm3"] = OVERLAP_TOL_MM3

    # 4. peg seating: pegs lie inside the mating body's envelope (holes) with no overlap
    T, info = display_transform(P)
    K = P["cube"]["core_side"]
    pt = P["u_tile"]
    v_peg = peg(pt["peg_diameter"], pt["peg_length"], pt["peg_tip_chamfer"]).volume
    cube_env = bd.Box(K, K, K).moved(T).solids()[0]
    B = P["base"]
    seat = {}
    for label, t in tiles.items():
        v = overlap_volume(t.solids()[0], cube_env)
        seat[label] = {"volume_inside_core_envelope_mm3": round(v, 3), "expected_2_pegs_mm3": round(2 * v_peg, 3),
                       "seated": abs(v - 2 * v_peg) < PEG_SEAT_TOL_MM3}
        ok_all &= seat[label]["seated"]
    s = parts["soporte"].solids()[0]
    v_top = overlap_volume(s, cube_env)
    sup_env = support_solid(P, T).solids()[0]           # support without holes/pegs
    v_bot = overlap_volume(parts["base"].solids()[0], sup_env)
    seat["soporte→nucleo"] = {"volume_inside_core_envelope_mm3": round(v_top, 3), "expected_2_pegs_mm3": round(2 * v_peg, 3),
                              "seated": abs(v_top - 2 * v_peg) < PEG_SEAT_TOL_MM3}
    seat["base→soporte"] = {"base_volume_inside_support_envelope_mm3": round(v_bot, 3), "expected_2_pegs_mm3": round(2 * v_peg, 3),
                            "seated": abs(v_bot - 2 * v_peg) < PEG_SEAT_TOL_MM3}
    ok_all &= seat["soporte→nucleo"]["seated"] and seat["base→soporte"]["seated"]
    report["checks"]["peg_seating"] = seat
    report["checks"]["peg_hole_radial_clearance_mm"] = P["joints"]["peg_hole_radial_clearance"]

    # 5. gaps between tiles (black frame) and tile/core
    gaps = {}
    tl = list(tiles.values())
    for a, b in itertools.combinations(tiles, 2):
        gaps[f"{a} | {b}"] = round(tiles[a].distance_to(tiles[b]), 3)
    report["checks"]["tile_to_tile_min_distance_mm"] = gaps
    report["checks"]["face_margin_mm"] = P["cube"]["face_margin"]

    # 6. static stability, uniform density (geometry only; infill makes real parts lighter)
    vol_tot = sum(p.volume for p in parts.values())
    com = bd.Vector(0, 0, 0)
    for p in parts.values():
        com += p.center(bd.CenterOf.MASS) * p.volume
    com = com / vol_tot
    half_w, half_d = B["width"] / 2, B["depth"] / 2
    h_above_floor = com.Z + B["height"]
    margins = {"-X": half_w + com.X, "+X": half_w - com.X, "-Y": half_d + com.Y, "+Y": half_d - com.Y}
    tip = {k: round(math.degrees(math.atan2(m, h_above_floor)), 2) for k, m in margins.items()}
    # the glued cube group over the support footprint
    group = [parts[k] for k in parts if k != "base"]
    vg = sum(p.volume for p in group)
    comg = bd.Vector(0, 0, 0)
    for p in group:
        comg += p.center(bd.CenterOf.MASS) * p.volume
    comg = comg / vg
    foot = s.faces().sort_by(bd.Axis.Z)[0]          # support face on the base plane
    fc = foot.center()
    report["checks"]["stability_uniform_density"] = {
        "assumption": "densidad uniforme en todas las piezas; base y cubo con el mismo relleno. Sin validación física.",
        "total_volume_cm3": round(vol_tot / 1000, 2),
        "mass_estimate_g_at_solid_PLA": round(vol_tot / 1000 * P["material"]["density_g_cm3_solid"], 1),
        "centre_of_mass_mm_base_frame": [round(c, 2) for c in tuple(com)],
        "com_height_above_floor_mm": round(h_above_floor, 2),
        "base_footprint_half_mm": [half_w, half_d],
        "margin_to_base_edge_mm": {k: round(v, 2) for k, v in margins.items()},
        "tipping_angle_deg": tip,
        "min_tipping_angle_deg": min(tip.values()),
        "cube_group_com_mm": [round(c, 2) for c in tuple(comg)],
        "support_footprint_centre_mm": [round(fc.X, 2), round(fc.Y, 2)],
        "support_footprint_area_mm2": round(foot.area, 1),
        "cube_group_com_offset_from_footprint_centre_mm": round(math.hypot(comg.X - fc.X, comg.Y - fc.Y), 2),
        "display_transform": info,
    }
    report["overall_pass"] = bool(ok_all)
    out = ROOT / "reports" / "validation.json"
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report["checks"]["stability_uniform_density"], indent=1, ensure_ascii=False))
    print("congruence:", {k: v.get("symmetric_difference_mm3") for k, v in cong.items()})
    print("max interference mm3:", max(inter.values()))
    print("seating:", {k: v["seated"] for k, v in seat.items()})
    print("OVERALL", "PASS" if ok_all else "FAIL", "->", out)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
