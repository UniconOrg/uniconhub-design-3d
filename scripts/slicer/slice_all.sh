#!/usr/bin/env bash
# Exploratory FDM slicing study for the UniconHub trophy — PrusaSlicer 2.9.6 CLI
# driven from WSL (prusa-slicer-console.exe, see reports/hardware.md).
#
#   source scripts/env.sh && scripts/slicer/slice_all.sh
#
# NOTHING produced here goes to a printer. No printer, material or nozzle has
# been confirmed by the user; the profile is a documented *assumption*:
#   printer  "Original Prusa MK4S 0.4 nozzle"
#   filament "Prusament PLA @MK4S"
#   print    "0.20mm STRUCTURAL @MK4S 0.4"
# flattened from PrusaResearch.ini (config_version 2.4.14, shipped with 2.9.6)
# by scripts/slicer/resolve_profile.py into slicer/profiles/mk4s-0.4-pla-0.20structural.ini
# with the overrides binary_gcode=0 (ASCII G-code we can read) and support_material=0.
#
# For every part this script runs the CLI three times:
#   1. --info                     geometry report of the raw STL (bbox, facets, manifold)
#   2. --export-3mf               slicer/projects/<name>.3mf  (object + placement; see note)
#   3. --export-gcode --loglevel 3  slicer/NO_USAR_EN_IMPRESORA/<name>.gcode (git-ignored)
# and captures console output + wall-clock timing into slicer/logs/<name>.log.
# Afterwards scripts/slicer/parse_study.py summarises everything into slicer/study.json.
#
# CLI options used (all listed by `"$PRUSA_CLI" --help` / `--help-fff`):
#   --load FILE            load the flattened .ini (print+filament+printer in one file)
#   --loglevel 3           info level: prints "print warning:" alerts and the per-feature
#                          "FEATURE STATS" (time + filament length per feature, incl. support)
#   --center 125,105       centre the print on the MK4S 250x210 bed
#   --ensure-on-bed        (default; passed explicitly) lift parts whose min Z < 0 onto the bed
#   --rotate-x 180         flip about X (u_tile: visible face down, pegs up; soporte variant b)
#   --duplicate 3          three copies of u_tile on one plate (arranged automatically)
#   --support-material, --support-material-auto, --support-material-buildplate-only
#                          enable automatic supports growing only from the bed (soporte variants)
#   --export-3mf / --export-gcode / --info   actions;  -o OUT  output path
#   --threads 8            bounded thread count (WSL has 9.7 GiB; keep it predictable)
#
# Orientation per part (bed orientation, not display pose):
#   u_tile           modelled visible face +Z, pegs -Z  -> --rotate-x 180 (face on the sheet, pegs up)
#   u_tile_x3        same, --duplicate 3 (3 tiles are needed, but in 3 colours: this plate is
#                    only a same-colour batch estimate). Observed with 2.9.6: STL + --duplicate 3
#                    + --export-gcode yields a 3-instance 3MF but a ONE-tile G-code, so the
#                    G-code of this plate is exported from the 3MF instead (--load still applied).
#   nucleo           as modelled (76 mm cube, bottom face on bed; side holes print horizontally)
#   soporte          as modelled (flat bottom with 2 blind holes on the bed, 2 pegs on the
#                    inclined top), no supports — orientation (a)
#   soporte_a_sup    orientation (a) + automatic supports from the bed
#   soporte_b_sup    orientation (b): --rotate-x 180 (inclined face + pegs down) + supports
#   base             as modelled (flat bottom; 0.6 mm relief on the -Y wall, 2 pegs on top)
#   probeta_encaje   as modelled (L coupon + 2 loose pegs)
#
# Paths handed to the Windows exe are converted with wpath (wslpath -w).
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=../env.sh
source "$HERE/../env.sh"
cd "$REPO"

PROFILE="slicer/profiles/mk4s-0.4-pla-0.20structural.ini"
# Override these (env) to slice another revision, e.g. V2 robusta:
#   STL_DIR=cad/v2/robusta/STL OUT_3MF=slicer/v2/robusta/projects OUT_GCODE=slicer/v2/robusta/NO_USAR_EN_IMPRESORA \
#   LOGS=slicer/v2/robusta/logs STUDY=slicer/v2/robusta/study.json scripts/slicer/slice_all.sh
STL_DIR="${STL_DIR:-cad/STL}"
OUT_3MF="${OUT_3MF:-slicer/projects}"
OUT_GCODE="${OUT_GCODE:-slicer/NO_USAR_EN_IMPRESORA}"
LOGS="${LOGS:-slicer/logs}"
STUDY="${STUDY:-slicer/study.json}"
CENTER="125,105"
THREADS="${SLICE_THREADS:-8}"
COMMON=(--load "$(wpath "$PROFILE")" --center "$CENTER" --ensure-on-bed --threads "$THREADS")
SUPPORTS=(--support-material --support-material-auto --support-material-buildplate-only)

[ -x "$PRUSA_CLI" ] || { echo "PRUSA_CLI not found: $PRUSA_CLI" >&2; exit 1; }
[ -f "$PROFILE" ]  || { echo "profile not found: $PROFILE" >&2; exit 1; }
mkdir -p "$OUT_3MF" "$OUT_GCODE" "$LOGS"

# run NAME LOG -- CLI ARGS...   (captures stdout+stderr, strips CR, records exit code + seconds)
run() {
    local label="$1" log="$2"; shift 2
    local t0 t1 rc
    {
        echo "## $label"
        printf '$ "$PRUSA_CLI"'; printf ' %q' "$@"; echo
    } >> "$log"
    t0=$EPOCHREALTIME
    "$PRUSA_CLI" "$@" 2>&1 | tr -d '\r' >> "$log"
    rc=${PIPESTATUS[0]}
    t1=$EPOCHREALTIME
    printf 'EXIT=%s ELAPSED_S=%.3f\n\n' "$rc" "$(echo "$t1 - $t0" | bc -l)" >> "$log"
    return "$rc"
}

# slice [--gcode-from-3mf] NAME STL [extra CLI args...]
slice() {
    local from3mf=0
    [ "$1" = "--gcode-from-3mf" ] && { from3mf=1; shift; }
    local name="$1" stl="$STL_DIR/$2"; shift 2
    local log="$LOGS/$name.log" gcode="$OUT_GCODE/$name.gcode" p3mf="$OUT_3MF/$name.3mf"
    local rc=0
    rm -f "$log" "$gcode" "$p3mf"
    {
        echo "# $name — exploratory FDM study, NOT for printing"
        echo "# date: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
        echo "# stl: $stl  md5=$(md5sum "$stl" | cut -d' ' -f1)  bytes=$(stat -c %s "$stl")"
        echo "# profile: $PROFILE  md5=$(md5sum "$PROFILE" | cut -d' ' -f1)"
        echo "# extra args: $*"
        echo
    } > "$log"
    run "info" "$log" --info "$(wpath "$stl")" || rc=$?
    run "export-3mf" "$log" "${COMMON[@]}" "$@" --export-3mf -o "$(wpath "$p3mf")" "$(wpath "$stl")" || rc=$?
    if [ "$from3mf" -eq 1 ]; then
        run "export-gcode" "$log" --loglevel 3 "${COMMON[@]}" --export-gcode -o "$(wpath "$gcode")" "$(wpath "$p3mf")" || rc=$?
    else
        run "export-gcode" "$log" --loglevel 3 "${COMMON[@]}" "$@" --export-gcode -o "$(wpath "$gcode")" "$(wpath "$stl")" || rc=$?
    fi
    if [ "$rc" -eq 0 ] && [ -s "$gcode" ] && [ -s "$p3mf" ]; then
        printf '%-16s ok   %s   %s\n' "$name" \
            "$(grep -m1 '^; estimated printing time (normal mode)' "$gcode" | sed 's/.*= //')" \
            "$(grep -m1 '^; filament used \[g\]' "$gcode" | sed 's/.*= //') g"
    else
        printf '%-16s FAILED (see %s)\n' "$name" "$log"; FAILED=1
    fi
}

FAILED=0
echo "PrusaSlicer: $("$PRUSA_CLI" --help 2>/dev/null | tr -d '\r' | head -1)"
echo "profile: $PROFILE"
echo
# the CAD stage may regenerate cad/STL while this runs: record the inputs and re-check at the end
STL_SUMS_BEFORE="$(md5sum "$STL_DIR"/*.stl)"

slice u_tile         u_tile.stl         --rotate-x 180
slice --gcode-from-3mf u_tile_x3 u_tile.stl --rotate-x 180 --duplicate 3
slice nucleo         nucleo.stl
slice soporte        soporte.stl
slice soporte_a_sup  soporte.stl        "${SUPPORTS[@]}"
slice soporte_b_sup  soporte.stl        --rotate-x 180 "${SUPPORTS[@]}"
slice base           base.stl
slice probeta_encaje probeta_encaje.stl

echo
if [ "$(md5sum "$STL_DIR"/*.stl)" != "$STL_SUMS_BEFORE" ]; then
    echo "WARNING: cad/STL changed while slicing; re-run for a consistent study" >&2; FAILED=1
fi
# 3MF with the print configuration embedded (the CLI export carries none, see parse_study.py);
# each one is verified by re-slicing it through the CLI without --load.
GCODE_DIR="$OUT_GCODE" "${PYTHON:-python3}" -I scripts/slicer/embed_config_3mf.py "$PROFILE" "$OUT_3MF" "$LOGS" || FAILED=1
echo
"${PYTHON:-python3}" -I scripts/slicer/parse_study.py --repo "$REPO" --profile "$PROFILE" \
    --logs "$LOGS" --gcode "$OUT_GCODE" --projects "$OUT_3MF" --out "$STUDY" || FAILED=1

exit "$FAILED"
