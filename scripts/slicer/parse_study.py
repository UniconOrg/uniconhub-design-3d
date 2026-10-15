"""Summarise the exploratory slicing run (scripts/slicer/slice_all.sh) into slicer/study.json.

Reads, per part: slicer/logs/<name>.log (CLI console: --info, warnings, FEATURE STATS,
timings), slicer/NO_USAR_EN_IMPRESORA/<name>.gcode (header: estimated time, filament,
layers, max_layer_z, `; WARNING`, support toolpaths) and slicer/projects/<name>.3mf
(zip members, whether a print config is embedded). Only values actually present in
those files are written; anything missing is null.

usage: parse_study.py --repo DIR --profile INI --logs DIR --gcode DIR --projects DIR --out study.json
"""
from __future__ import annotations

import argparse
import configparser
import hashlib
import json
import os
import re
import zipfile
from datetime import datetime, timezone
from pathlib import Path

DISCLAIMER = (
    "Estudio FDM exploratorio. Ningún proveedor, impresora, material ni boquilla ha sido "
    "confirmado por el usuario. Perfil supuesto: Original Prusa MK4S 0.4 nozzle + Prusament PLA, "
    "'0.20mm STRUCTURAL @MK4S 0.4' (PrusaResearch.ini de PrusaSlicer 2.9.6). El G-code NO es "
    "para producción y no se envía a ninguna impresora."
)
TROPHY_PARTS = {"u_tile": 3, "nucleo": 1, "soporte": 1, "base": 1}
TIME_RE = re.compile(r"(?:(\d+)d\s*)?(?:(\d+)h\s*)?(?:(\d+)m\s*)?(?:(\d+)s)?")
MOVE_RE = re.compile(r"^G1\b(?=.*\bE(-?\d*\.?\d+))(?:.*\bX(-?\d*\.?\d+))?(?:.*\bY(-?\d*\.?\d+))?")


def to_seconds(s: str | None) -> int | None:
    if not s:
        return None
    m = TIME_RE.fullmatch(s.strip())
    if not m:
        return None
    d, h, mi, se = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def fmt_seconds(sec: int) -> str:
    h, r = divmod(sec, 3600)
    m, s = divmod(r, 60)
    return (f"{h}h " if h else "") + f"{m}m {s}s"


def md5(p: Path) -> str:
    return hashlib.md5(p.read_bytes()).hexdigest()


def parse_log(path: Path) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    out: dict = {"log": str(path), "stl": None, "stl_md5": None, "extra_args": None,
                 "info": {}, "steps": {}, "console_warnings": [], "feature_stats": {}}
    m = re.search(r"^# stl: (\S+)\s+md5=(\w+)\s+bytes=(\d+)", text, re.M)
    if m:
        out["stl"], out["stl_md5"], out["stl_bytes"] = m.group(1), m.group(2), int(m.group(3))
    m = re.search(r"^# extra args: (.*)$", text, re.M)
    if m:
        out["extra_args"] = m.group(1).strip()
    for sec in re.split(r"^## ", text, flags=re.M)[1:]:
        label, _, body = sec.partition("\n")
        label = label.strip()
        cmd = re.search(r"^\$ (.*)$", body, re.M)
        exit_m = re.search(r"^EXIT=(\d+) ELAPSED_S=([\d.]+)", body, re.M)
        out["steps"][label] = {
            "command": cmd.group(1) if cmd else None,
            "exit": int(exit_m.group(1)) if exit_m else None,
            "elapsed_s": float(exit_m.group(2)) if exit_m else None,
        }
        if label == "info":
            for k, v in re.findall(r"^(\w+)\s*=\s*(.+)$", body, re.M):
                v = v.strip()
                try:
                    out["info"][k] = int(v) if re.fullmatch(r"-?\d+", v) else float(v)
                except ValueError:
                    out["info"][k] = v
        # "print warning:" blocks (psAlertWhenSupportsNeeded etc.)
        for w in re.finditer(r"^print warning: (.*?)(?=^\d+ =>|^\[|^EXIT=|\Z)", body, re.M | re.S):
            txt = " ".join(l.strip() for l in w.group(1).splitlines() if l.strip())
            if txt not in out["console_warnings"]:
                out["console_warnings"].append(txt)
        for l in re.findall(r"^\[.*?\] \[(?:warning|error)\]\s+(.*)$", body, re.M):
            if l not in out["console_warnings"]:
                out["console_warnings"].append(l)
        if label == "export-gcode":
            for name, t, length in re.findall(r"\[info\]\s+(\w+):([\d.]+):([\d.]+)\s*$", body, re.M):
                out["feature_stats"][name] = {"time_s": float(t), "filament_m": float(length)}
    return out


def parse_gcode(path: Path) -> dict:
    out: dict = {"gcode": str(path), "bytes": path.stat().st_size, "warning_lines": [],
                 "layer_changes": 0, "support_extrusion_moves": 0, "support_interface_moves": 0,
                 "support_z_range": None, "support_xy_bbox": None, "feature_types": {}}
    header_keys = {
        "estimated printing time (normal mode)": "time_normal",
        "estimated printing time (silent mode)": "time_silent",
        "estimated first layer printing time (normal mode)": "time_first_layer",
        "filament used [mm]": "filament_mm", "filament used [cm3]": "filament_cm3",
        "filament used [g]": "filament_g", "total filament used [g]": "total_filament_g",
        "filament cost": "filament_cost", "max_layer_z": "max_layer_z",
        "printer_model": "printer_model", "layer_height": "layer_height",
        "first_layer_height": "first_layer_height", "support_material": "support_material",
        "support_material_auto": "support_material_auto",
        "support_material_buildplate_only": "support_material_buildplate_only",
        "support_material_threshold": "support_material_threshold", "fill_density": "fill_density",
        "perimeters": "perimeters", "binary_gcode": "binary_gcode", "brim_width": "brim_width",
        "skirts": "skirts", "overhangs": "overhangs", "thin_walls": "thin_walls",
    }
    cur_type, z, sup_z, sup_xy = None, None, [None, None], [None, None, None, None]
    with path.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line.startswith("; "):
                k, sep, v = line[2:].partition(" = ")
                if sep and k in header_keys:
                    out[header_keys[k]] = v.strip()
                if "WARNING" in line.upper():
                    out["warning_lines"].append(line)
                continue
            if line.startswith(";LAYER_CHANGE"):
                out["layer_changes"] += 1
            elif line.startswith(";Z:"):
                z = float(line[3:])
            elif line.startswith(";TYPE:"):
                cur_type = line[6:]
                out["feature_types"][cur_type] = out["feature_types"].get(cur_type, 0) + 1
            elif cur_type and cur_type.startswith("Support material") and line.startswith("G1"):
                m = MOVE_RE.match(line)
                if m and float(m.group(1)) > 0:
                    if cur_type == "Support material":
                        out["support_extrusion_moves"] += 1
                    else:
                        out["support_interface_moves"] += 1
                    if z is not None:
                        sup_z[0] = z if sup_z[0] is None else min(sup_z[0], z)
                        sup_z[1] = z if sup_z[1] is None else max(sup_z[1], z)
                    for i, g in ((0, m.group(2)), (1, m.group(3))):
                        if g is not None:
                            v = float(g)
                            sup_xy[i] = v if sup_xy[i] is None else min(sup_xy[i], v)
                            sup_xy[i + 2] = v if sup_xy[i + 2] is None else max(sup_xy[i + 2], v)
    out["time_normal_s"] = to_seconds(out.get("time_normal"))
    try:  # nominal object layers; LAYER_CHANGE count also includes separate support layers
        out["layers_nominal"] = round(float(out["max_layer_z"]) / float(out["layer_height"]))
    except (KeyError, ValueError):
        out["layers_nominal"] = None
    for k in ("filament_mm", "filament_cm3", "filament_g", "total_filament_g", "filament_cost", "max_layer_z"):
        if k in out:
            out[k] = float(out[k])
    if sup_z[0] is not None:
        out["support_z_range"] = sup_z
        out["support_xy_bbox"] = {"min_x": sup_xy[0], "min_y": sup_xy[1], "max_x": sup_xy[2], "max_y": sup_xy[3]}
    out["supports_in_gcode"] = out["support_extrusion_moves"] + out["support_interface_moves"] > 0
    return out


def parse_3mf(path: Path) -> dict:
    with zipfile.ZipFile(path) as z:
        members = {i.filename: i.file_size for i in z.infolist()}
    return {
        "file": str(path), "bytes": path.stat().st_size, "members": members,
        "has_print_config": "Metadata/Slic3r_PE.config" in members,
        "has_model_config": "Metadata/Slic3r_PE_model.config" in members,
        "kind": "project-with-profiles" if "Metadata/Slic3r_PE.config" in members else "geometry-only (object + placement, no print/filament/printer config)",
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    for a in ("--repo", "--profile", "--logs", "--gcode", "--projects", "--out"):
        ap.add_argument(a, required=True)
    ap.add_argument("--soporte-variant", default="soporte", help="log/gcode name used for the trophy total")
    args = ap.parse_args()
    repo = Path(args.repo)
    rel = lambda p: os.path.relpath(p, repo)

    profile = Path(args.profile)
    cp = configparser.RawConfigParser(strict=False, delimiters=("=",), interpolation=None)
    cp.optionxform = str
    cp.read_string("[p]\n" + profile.read_text(encoding="utf-8", errors="replace"))
    pr = cp["p"]
    bundle = Path(os.environ.get("PRUSA_BUNDLE", ""))
    bundle_version = None
    if bundle.exists():
        m = re.search(r"^config_version\s*=\s*(\S+)", bundle.read_text(encoding="utf-8", errors="replace"), re.M)
        bundle_version = m.group(1) if m else None

    parts: dict[str, dict] = {}
    for log in sorted(Path(args.logs).glob("*.log")):
        if log.stem == "embed_config_3mf":
            continue
        name = log.stem
        entry = parse_log(log)
        entry["log"] = rel(log)
        g = Path(args.gcode) / f"{name}.gcode"
        p = Path(args.projects) / f"{name}.3mf"
        pc = Path(args.projects) / f"{name}.config.3mf"
        entry["gcode"] = parse_gcode(g) if g.exists() else None
        if entry["gcode"]:
            entry["gcode"]["gcode"] = rel(g)
        entry["project_3mf"] = parse_3mf(p) if p.exists() else None
        if entry["project_3mf"]:
            entry["project_3mf"]["file"] = rel(p)
        entry["project_3mf_with_config"] = parse_3mf(pc) if pc.exists() else None
        if entry["project_3mf_with_config"]:
            entry["project_3mf_with_config"]["file"] = rel(pc)
        parts[name] = entry

    def tot(names: dict[str, int]) -> dict:
        t = {"time_normal_s": 0, "filament_g": 0.0, "filament_mm": 0.0, "parts": names, "complete": True}
        for n, q in names.items():
            g = (parts.get(n) or {}).get("gcode")
            if not g or g.get("time_normal_s") is None:
                t["complete"] = False
                continue
            t["time_normal_s"] += q * g["time_normal_s"]
            t["filament_g"] += q * g["filament_g"]
            t["filament_mm"] += q * g["filament_mm"]
        t["time_normal"] = fmt_seconds(t["time_normal_s"])
        t["filament_g"] = round(t["filament_g"], 2)
        t["filament_mm"] = round(t["filament_mm"], 1)
        return t

    trophy = dict(TROPHY_PARTS)
    trophy[args.soporte_variant] = trophy.pop("soporte")
    study = {
        "disclaimer": DISCLAIMER,
        "generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "slicer": "PrusaSlicer 2.9.6 (prusa-slicer-console.exe, Windows portable, run from WSL)",
        "profile": {
            "file": rel(profile), "md5": md5(profile),
            "source_bundle": str(bundle) if bundle.exists() else None,
            "bundle_config_version": bundle_version,
            "presets": {"printer": "Original Prusa MK4S 0.4 nozzle", "filament": "Prusament PLA @MK4S",
                        "print": "0.20mm STRUCTURAL @MK4S 0.4"},
            "overrides": {"binary_gcode": pr.get("binary_gcode"), "support_material": pr.get("support_material")},
            "key_values": {k: pr.get(k) for k in (
                "layer_height", "first_layer_height", "perimeters", "top_solid_layers", "bottom_solid_layers",
                "fill_density", "fill_pattern", "support_material", "support_material_auto",
                "support_material_threshold", "support_material_buildplate_only", "overhangs", "thin_walls",
                "brim_width", "skirts", "bed_shape", "nozzle_diameter", "filament_density", "filament_cost",
                "temperature", "bed_temperature", "printer_model", "gcode_flavor", "binary_gcode")},
        },
        "parts": parts,
        "totals": {
            "trofeo (3 u_tile + nucleo + soporte + base)": tot(trophy),
            "trofeo usando la placa u_tile_x3 en vez de 3 tiles sueltos": tot({"u_tile_x3": 1, "nucleo": 1, args.soporte_variant: 1, "base": 1}),
            "probeta_encaje": tot({"probeta_encaje": 1}),
        },
        "soporte_variant_for_totals": args.soporte_variant,
        "observations": [
            "u_tile_x3: con 2.9.6, STL + --duplicate 3 + --export-gcode produjo un 3MF con 3 instancias pero un G-code de UNA sola pieza; el G-code de la placa se exporta desde ese 3MF (ver slice_all.sh).",
            "layer_changes cuenta líneas ;LAYER_CHANGE del G-code (con soportes incluye capas de soporte separadas); layers_nominal = max_layer_z / layer_height.",
        ],
        "not_checked_headless": [
            "inspección visual de capas / vista previa del G-code",
            "colocación de costuras (seam) — solo se ve en la GUI",
            "vista previa de la primera capa y adherencia real",
            "carga de los .config.3mf en la GUI (solo verificado re-laminando por CLI)",
        ],
    }
    Path(args.out).write_text(json.dumps(study, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for n, e in parts.items():
        g = e["gcode"] or {}
        print(f"{n:16s} {g.get('time_normal', '-'):>12s} {g.get('filament_g', 0):7.2f} g  layers={g.get('layer_changes', '-')}"
              f"  supports={'yes' if g.get('supports_in_gcode') else 'no'}  warnings={len(e['console_warnings']) + len(g.get('warning_lines', []))}")
    print(f"-> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
