# Source this before running any stage:  source scripts/env.sh
# Pins every tool to the audited versions and keeps cadgen's telemetry off.

export DO_NOT_TRACK=1
export CADGEN_TELEMETRY=0
export CADGEN_UPDATE_CHECK=0

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export REPO

# text-to-cad / cadgen, exactly as skills/cad/SKILL.md (0.7.21) pins it
export CADGEN_UVX="uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21"
cadgen() { $CADGEN_UVX cadgen "$@"; }
cadpy()  { $CADGEN_UVX python "$@"; }

# Blender 5.2.2 LTS portable (tools/ is git-ignored; see reports/hardware.md)
export BLENDER="$REPO/tools/blender-5.2.2-linux-x64/blender"

# PrusaSlicer 2.9.6 portable (Windows side, called through WSL interop)
export PRUSA_DIR="/mnt/c/Users/troni/tools/PrusaSlicer-2.9.6/PrusaSlicer-2.9.6"
export PRUSA_CLI="$PRUSA_DIR/prusa-slicer-console.exe"
export PRUSA_BUNDLE="$PRUSA_DIR/resources/profiles/PrusaResearch.ini"
wpath() { wslpath -w "$1"; }

# helper venvs
export PY_TOOLS="$REPO/tools/.venv-tools/bin/python"
export PY_DFAM="$REPO/tools/.venv-dfam/bin/python"
export DFAM_TOOL="$REPO/../text-to-cad/skills/dfam-check/scripts/dfam_tool.py"
