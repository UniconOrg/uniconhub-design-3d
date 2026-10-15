"""Write reports/manifest.json: every delivered artifact with its sha256, the
source files and parameters it derives from, tool versions and the git
revision of the CAD sources that produced it.

usage (repo root): tools/.venv-tools/bin/python -I scripts/manifest.py
"""
from __future__ import annotations

import hashlib
import json
import pathlib
import subprocess
import time

ROOT = pathlib.Path(__file__).resolve().parents[1]

SOURCES = {
    "parameters": ["config/params.json", "config/u_letterform.json", "config/v2/robusta.json", "config/v2/intermedia.json", "config/v2/minimal.json"],
    "cad_sources": sorted(str(p.relative_to(ROOT)) for p in (ROOT / "src").rglob("*.py")),
    "references_used": [
        "references/original/unicon-logo/wetransfer_unicon_2024-09-18_0343/vectores CMYK EDITABLE/image00002.ai",
        "references/original/unicon-logo/wetransfer_unicon_2024-09-18_0343/vectores CMYK EDITABLE/image00007.ai",
        "references/original/unicon-logo/wetransfer_unicon_2024-09-18_0343/png imagen sin fondo/image00002.png",
        "references/original/propuesta-openai/PROPUESTA_DISENO.md",
        "references/original/propuesta-openai/Trofeo UniconHub_ Generación Conectándose.png",
        "references/derived/mark-isotipo.svg",
        "references/derived/u-analysis/u_canonical.json",
    ],
}

ARTIFACT_GLOBS = {
    "cad_step": "cad/STEP/*.step",
    "cad_stl": "cad/STL/*.stl",
    "cad_3mf": "cad/3MF/*.3mf",
    "cad_glb": "cad/GLB/*.glb",
    "cad_snapshots": "cad/snapshots/*.png",
    "blender": "blender/*.blend",
    "renders": "renders/*.png",
    "slicer_projects": "slicer/projects/*.3mf",
    "slicer_profiles": "slicer/profiles/*.ini",
    "slicer_gcode_exploratory": "slicer/NO_USAR_EN_IMPRESORA/*.gcode",
    "reports": "reports/*.md",
    "dfam": "reports/dfam/*.json",
    "v2_cad": "cad/v2/*/trofeo.*",
    "v2_robusta_step": "cad/v2/robusta/STEP/*.step",
    "v2_robusta_stl": "cad/v2/robusta/STL/*.stl",
    "v2_robusta_3mf": "cad/v2/robusta/3MF/*.3mf",
    "v2_renders": "renders/v2/*.png",
    "v2_slicer_projects": "slicer/v2/robusta/projects/*.3mf",
    "v2_reports": "reports/v2/*.*",
    "v2_dfam": "reports/v2/dfam_robusta/*.json",
}

TOOLS = {
    "cadgen": "0.7.21 (text-to-cad, uvx pinned; python 3.13.12)",
    "build123d": "0.11 (via cadgen)",
    "blender": "5.2.2 LTS linux-x64 (tools/blender-5.2.2-linux-x64)",
    "prusaslicer": "2.9.6 portable Windows (C:/Users/troni/tools/PrusaSlicer-2.9.6), PrusaResearch bundle config_version 2.4.14",
    "dfam_tool": "text-to-cad skills/dfam-check/scripts/dfam_tool.py @ text-to-cad 24573128c",
}


def sha256(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()


def main() -> None:
    rev = git("rev-parse", "HEAD")
    dirty = git("status", "--porcelain", "--", "src", "config") != ""
    manifest = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "cad_revision": rev,
        "cad_sources_uncommitted_changes": dirty,
        "units": "mm",
        "tools": TOOLS,
        "sources": {k: [{"path": s, "sha256": sha256(ROOT / s)} for s in v if (ROOT / s).exists()]
                    for k, v in SOURCES.items()},
        "artifacts": {},
    }
    for kind, pattern in ARTIFACT_GLOBS.items():
        files = sorted(ROOT.glob(pattern))
        manifest["artifacts"][kind] = [
            {"path": str(f.relative_to(ROOT)), "bytes": f.stat().st_size, "sha256": sha256(f),
             "mtime": time.strftime("%Y-%m-%dT%H:%M:%S", time.localtime(f.stat().st_mtime))}
            for f in files]
    out = ROOT / "reports" / "manifest.json"
    out.write_text(json.dumps(manifest, indent=1, ensure_ascii=False))
    n = sum(len(v) for v in manifest["artifacts"].values())
    print(f"wrote {out} — {n} artifacts at CAD revision {rev[:9]}{' (+uncommitted)' if dirty else ''}")


if __name__ == "__main__":
    main()
