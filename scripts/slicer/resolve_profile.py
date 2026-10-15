"""Flatten PrusaSlicer vendor-bundle presets (with `inherits` chains) into one
config .ini that `prusa-slicer-console --load` accepts.

usage: resolve_profile.py BUNDLE.ini OUT.ini --print "NAME" --filament "NAME" --printer "NAME"
       resolve_profile.py BUNDLE.ini --list "@MK4S 0.4"
"""
import argparse, configparser, sys

DROP = {"inherits", "renamed_from", "alias", "compatible_printers", "compatible_printers_condition",
        "compatible_prints", "compatible_prints_condition"}


def load_bundle(path):
    cp = configparser.RawConfigParser(strict=False, delimiters=("=",), comment_prefixes=("#", ";"), interpolation=None)
    cp.optionxform = str
    with open(path, encoding="utf-8", errors="replace") as f:
        cp.read_file(f)
    return cp


def resolve(cp, kind, name, seen=None):
    seen = seen or []
    sec = f"{kind}:{name}"
    if sec not in cp:
        raise SystemExit(f"preset not found: [{sec}]")
    if sec in seen:
        raise SystemExit(f"inheritance loop at {sec}")
    merged = {}
    raw = dict(cp[sec])
    for parent in [p.strip() for p in raw.get("inherits", "").split(";") if p.strip()]:
        merged.update(resolve(cp, kind, parent, seen + [sec]))
    merged.update({k: v for k, v in raw.items() if k not in DROP})
    return merged


ap = argparse.ArgumentParser()
ap.add_argument("bundle"); ap.add_argument("out", nargs="?")
ap.add_argument("--print"); ap.add_argument("--filament"); ap.add_argument("--printer")
ap.add_argument("--list")
ap.add_argument("--set", action="append", default=[], help="KEY=VALUE override (e.g. binary_gcode=0)")
a = ap.parse_args()
cp = load_bundle(a.bundle)
if a.list:
    for s in cp.sections():
        if a.list in s and not s.split(":", 1)[1].startswith("*"):
            print(s)
    sys.exit(0)
flat = {}
prov = []
for kind, name in (("print", a.print), ("filament", a.filament), ("printer", a.printer)):
    if not name:
        raise SystemExit(f"--{kind} required")
    flat.update(resolve(cp, kind, name)); prov.append(f"# {kind}: {name}")
for kv in a.set:
    k, v = kv.split("=", 1); flat[k] = v; prov.append(f"# override: {k} = {v}")
ver = cp["vendor"].get("config_version", "?") if "vendor" in cp else "?"
with open(a.out, "w", encoding="utf-8") as f:
    f.write(f"# flattened from {a.bundle} (config_version {ver}) by scripts/slicer/resolve_profile.py\n")
    f.write("\n".join(prov) + "\n")
    for k in sorted(flat):
        f.write(f"{k} = {flat[k]}\n")
print(f"wrote {a.out}: {len(flat)} keys")
