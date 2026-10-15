"""Geometric checks on the SAVED assembly geometry (cad/STEP/trofeo.step via the
model tree): validity, dimensions, U congruence in local coordinates,
interference, peg seating and static stability (uniform-density estimate).

Run from the repo root:  source scripts/env.sh; PYTHONPATH=src cadpy -I tests/check_geometry.py [--variant NAME]
Writes reports/validation.json (or reports/v2/validation_<variant>.json) and prints a summary. Thresholds are design
decisions and are recorded in the JSON.
"""
from __future__ import annotations

import argparse
import itertools
import json
import math
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from cadgen import build123d as bd  # noqa: E402
from cadgen.geometry import overlap_volume  # noqa: E402

from lib.assembly import build_trofeo_inline  # noqa: E402
from lib.display import display_transform, support_solid  # noqa: E402
from lib.params import load, tile_size  # noqa: E402
from lib.pegs import peg  # noqa: E402
from lib.u_profile import load_letterform  # noqa: E402
from u_tile import build_u_tile  # noqa: E402

OVERLAP_TOL_MM3 = 0.01      # anything above this is an interference
CONGRUENCE_TOL_MM3 = 0.01   # symmetric-difference volume tolerance between tiles
PEG_SEAT_TOL_MM3 = 0.5


def solids_of(shape: bd.Shape) -> list[bd.Solid]:
    return list(shape.solids())


def bbox_mm(shape: bd.Shape) -> list[float]:
    bb = shape.bounding_box()
    return [round(bb.size.X, 3), round(bb.size.Y, 3), round(bb.size.Z, 3)]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--variant", default=None, help="V2 overlay name (config/v2/<name>.json); default = V1 linked models")
    args = ap.parse_args()
    if args.variant:
        P = load(args.variant)
        asm = build_trofeo_inline(P)
    else:
        from trofeo import trofeo
        P = load()
        asm = trofeo()
    parts = {c.label: c for c in asm.children}
    has_support = "soporte" in parts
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
    if args.variant:
        master = build_u_tile(P, load_letterform())
    else:
        from u_tile import u_tile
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
    if has_support:
        s = parts["soporte"].solids()[0]
        v_top = overlap_volume(s, cube_env)
        sup_env = support_solid(P, T).solids()[0]           # support without holes/pegs
        v_bot = overlap_volume(parts["base"].solids()[0], sup_env)
        seat["soporte→nucleo"] = {"volume_inside_core_envelope_mm3": round(v_top, 3), "expected_2_pegs_mm3": round(2 * v_peg, 3),
                                  "seated": abs(v_top - 2 * v_peg) < PEG_SEAT_TOL_MM3}
        seat["base→soporte"] = {"base_volume_inside_support_envelope_mm3": round(v_bot, 3), "expected_2_pegs_mm3": round(2 * v_peg, 3),
                                "seated": abs(v_bot - 2 * v_peg) < PEG_SEAT_TOL_MM3}
        ok_all &= seat["soporte→nucleo"]["seated"] and seat["base→soporte"]["seated"]
    else:
        # sunk cube: no pegs; the pocket must clear the core by the configured
        # clearance (interference 0 is checked above) and hold a meaningful volume
        seat["base pocket"] = {"clearance_mm": B.get("sink_clearance", 0.0), "note": "unión por bolsillo + adhesivo, sin pernos"}
        # the pocket must stay inside the base block (not break through its walls)
        below = bd.Box(1000, 1000, 1000, align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)).solids()[0]
        block = bd.Box(B["width"], B["depth"], B["height"], align=(bd.Align.CENTER, bd.Align.CENTER, bd.Align.MAX)).solids()[0]
        group_env = cube_env
        for t in tiles.values():
            group_env = group_env.fuse(t.solids()[0])
        group_env = group_env.solids()[0] if len(group_env.solids()) == 1 else group_env
        sunk = sum(overlap_volume(g, below) for g in group_env.solids())
        inside = sum(overlap_volume(g, block) for g in group_env.solids())
        seat["pocket_breakthrough"] = {"sunk_volume_mm3": round(sunk, 2), "inside_base_block_mm3": round(inside, 2),
                                       "outside_mm3": round(sunk - inside, 2), "ok": (sunk - inside) < 1.0}
        ok_all &= seat["pocket_breakthrough"]["ok"]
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
    if has_support:
        foot = parts["soporte"].solids()[0].faces().sort_by(bd.Axis.Z)[0]          # support face on the base plane
        fc, fa = foot.center(), foot.area
    else:
        fc, fa = bd.Vector(0, 0, 0), 0.0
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
        "support_footprint_area_mm2": round(fa, 1),
        "cube_group_com_offset_from_footprint_centre_mm": round(math.hypot(comg.X - fc.X, comg.Y - fc.Y), 2),
        "display_transform": info,
    }
    report["overall_pass"] = bool(ok_all)
    out = ROOT / "reports" / (f"v2/validation_{args.variant}.json" if args.variant else "validation.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    report["variant"] = args.variant or "v1"
    out.write_text(json.dumps(report, indent=1, ensure_ascii=False))
    print(json.dumps(report["checks"]["stability_uniform_density"], indent=1, ensure_ascii=False))
    print("congruence:", {k: v.get("symmetric_difference_mm3") for k, v in cong.items()})
    print("max interference mm3:", max(inter.values()))
    print("seating:", {k: v.get("seated", v.get("ok")) for k, v in seat.items()})
    print("OVERALL", "PASS" if ok_all else "FAIL", "->", out)
    return 0 if ok_all else 1


if __name__ == "__main__":
    sys.exit(main())
