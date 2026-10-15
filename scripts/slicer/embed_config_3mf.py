"""Make a copy of each CLI-exported 3MF with the effective print configuration embedded.

`prusa-slicer-console --export-3mf` (2.9.6) writes the geometry, placement and
per-object metadata (Metadata/Slic3r_PE_model.config) but NOT the print/filament/
printer configuration (no Metadata/Slic3r_PE.config), even when --load was given.
Opening such a 3MF in the GUI therefore uses whatever presets are selected there.

This script takes the *effective* configuration from the matching G-code
(`; prusaslicer_config = begin … end` block, which already includes CLI overrides
such as the support flags) and stores it as Metadata/Slic3r_PE.config in
<name>.config.3mf. Each result is verified by re-slicing it through the CLI
WITHOUT --load and comparing printer_model, estimated time and grams against the
original G-code (grams and printer must match exactly; the time estimate is allowed
to differ by a few seconds — PrusaSlicer's seam placer samples visibility randomly,
so two slices of the same input are not byte-identical). GUI loading is not verified (headless).

usage: embed_config_3mf.py PROFILE.ini PROJECTS_DIR LOGS_DIR
env:   PRUSA_CLI (from scripts/env.sh), GCODE_DIR (default slicer/NO_USAR_EN_IMPRESORA)
"""
from __future__ import annotations

import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

CONFIG_MEMBER = "Metadata/Slic3r_PE.config"
CHECK_KEYS = ("; printer_model = ", "; estimated printing time (normal mode) = ", "; filament used [g] = ")
TIME_TOLERANCE_S = 10
TIME_RE = re.compile(r"(?:(\d+)d\s*)?(?:(\d+)h\s*)?(?:(\d+)m\s*)?(?:(\d+)s)?")


def to_seconds(s: str | None) -> int | None:
    if not s:
        return None
    m = TIME_RE.fullmatch(s.strip())
    if not m:
        return None
    d, h, mi, se = (int(x) if x else 0 for x in m.groups())
    return d * 86400 + h * 3600 + mi * 60 + se


def wpath(p: Path) -> str:
    return subprocess.run(["wslpath", "-w", str(p)], check=True, capture_output=True, text=True).stdout.strip()


def gcode_config_block(gcode: Path) -> str:
    lines, inside = [], False
    with gcode.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            line = line.rstrip("\r\n")
            if line == "; prusaslicer_config = begin":
                inside = True
                continue
            if line == "; prusaslicer_config = end":
                break
            if inside:
                lines.append(line)
    if not lines:
        raise SystemExit(f"no prusaslicer_config block in {gcode}")
    return "\n".join(lines) + "\n"


def header_values(gcode: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    with gcode.open(encoding="utf-8", errors="replace") as f:
        for line in f:
            for k in CHECK_KEYS:
                if line.startswith(k):
                    out[k] = line[len(k):].strip()
    return out


def main() -> int:
    profile, projects, logs = (Path(a) for a in sys.argv[1:4])
    gcode_dir = Path(os.environ.get("GCODE_DIR", "slicer/NO_USAR_EN_IMPRESORA"))
    cli = os.environ.get("PRUSA_CLI")
    if not cli or not Path(cli).exists():
        print("PRUSA_CLI not set (source scripts/env.sh)", file=sys.stderr)
        return 1
    verify_dir = gcode_dir / "verify-embedded-3mf"
    verify_dir.mkdir(parents=True, exist_ok=True)
    log = logs / "embed_config_3mf.log"
    failed = 0
    with log.open("w", encoding="utf-8") as lf:
        lf.write(f"# embed_config_3mf.py — profile source: {profile}\n\n")
        for p3mf in sorted(projects.glob("*.3mf")):
            if p3mf.name.endswith(".config.3mf"):
                continue
            name = p3mf.stem
            gcode = gcode_dir / f"{name}.gcode"
            if not gcode.exists():
                lf.write(f"{name}: no G-code, skipped\n")
                continue
            with zipfile.ZipFile(p3mf) as z:
                members = z.namelist()
            had_config = CONFIG_MEMBER in members
            lf.write(f"## {name}\nCLI 3MF members: {members}\n{CONFIG_MEMBER} present in CLI export: {had_config}\n")
            out = projects / f"{name}.config.3mf"
            cfg = gcode_config_block(gcode)
            with zipfile.ZipFile(p3mf) as zi, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zo:
                for info in zi.infolist():
                    if info.filename != CONFIG_MEMBER:
                        zo.writestr(info, zi.read(info.filename))
                zo.writestr(CONFIG_MEMBER, cfg)
            # verification: slice the embedded 3MF with no --load at all
            vg = verify_dir / f"{name}.gcode"
            cmd = [cli, "--export-gcode", "-o", wpath(vg), wpath(out)]
            res = subprocess.run(cmd, capture_output=True, text=True)
            lf.write("$ " + " ".join(cmd) + "\n" + res.stdout.replace("\r", "") + res.stderr.replace("\r", ""))
            ok = res.returncode == 0 and vg.exists()
            if ok:
                a, b = header_values(gcode), header_values(vg)
                ta, tb = to_seconds(a.get(CHECK_KEYS[1])), to_seconds(b.get(CHECK_KEYS[1]))
                ok = (a.get(CHECK_KEYS[0]) == b.get(CHECK_KEYS[0]) and a.get(CHECK_KEYS[2]) == b.get(CHECK_KEYS[2])
                      and ta is not None and tb is not None and abs(ta - tb) <= TIME_TOLERANCE_S)
                lf.write(f"original: {a}\nre-slice: {b}\ntime delta: {None if ta is None or tb is None else tb - ta} s (tolerance {TIME_TOLERANCE_S} s)\n")
            lf.write(f"VERIFIED={ok} -> {out}\n\n")
            print(f"{name:16s} {'embedded config verified' if ok else 'EMBED/VERIFY FAILED'} -> {out}")
            failed |= not ok
    return failed


if __name__ == "__main__":
    sys.exit(main())
