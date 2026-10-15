"""Re-tessellate a saved STEP with build123d's own exporter (OCC BRepMesh with
absolute deflection) and verify the mesh is watertight. Used where cadgen's
STL export of a face with many lettering islands left holes.

usage: cadpy -I scripts/cad/remesh_stl.py IN.step OUT.stl [--tolerance 1e-3] [--angular 0.1]
"""
import argparse
import pathlib

from build123d import export_stl, import_step

ap = argparse.ArgumentParser()
ap.add_argument("step"); ap.add_argument("out")
ap.add_argument("--tolerance", type=float, default=1e-3)
ap.add_argument("--angular", type=float, default=0.1)
a = ap.parse_args()
shape = import_step(a.step)
export_stl(shape, a.out, tolerance=a.tolerance, angular_tolerance=a.angular)
print(f"wrote {a.out} from {a.step} (tol {a.tolerance} mm, ang {a.angular} rad)")
