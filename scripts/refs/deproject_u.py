"""De-project the three "U" letterforms of the UniconHub cube logo into face coordinates.

usage: deproject_u.py [VECTORS.json] [OUTDIR]
  default VECTORS = references/derived/vectors/image00002.json
  default OUTDIR  = references/derived/u-analysis

Steps: flatten paths 4/5/6 (main layers), find the projected cube axes from the edge-direction
histogram and the hexagon silhouette, invert the per-face affine map to (u, v) in the unit square,
compare the three outlines (IoU, bbox, slot, arms, corner radii) and write a canonical U.
"""
import json
import math
import pathlib
import sys

import numpy as np
from shapely.geometry import LineString, MultiPoint, Point, Polygon
from shapely.ops import unary_union

ROOT = pathlib.Path(__file__).resolve().parents[2]
SRC = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "references/derived/vectors/image00002.json"
OUT = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else ROOT / "references/derived/u-analysis"
OUT.mkdir(parents=True, exist_ok=True)

FACES = {  # path index -> (name, colour, back-layer path index)
    6: ("top_cyan", "#4CA3DA", 3),
    5: ("left_blue", "#4159A7", 2),
    4: ("right_purple", "#945EA7", 1),
}
BEZ_SAMPLES = 8


# --------------------------------------------------------------------------- geometry helpers
def bezier(p0, c1, c2, p3, n=BEZ_SAMPLES):
    t = np.linspace(0.0, 1.0, n + 1)[1:, None]
    p0, c1, c2, p3 = (np.asarray(p, float) for p in (p0, c1, c2, p3))
    return (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t ** 2 * c2 + t ** 3 * p3


def flatten(path):
    """Polygon (N,2) in y-UP coordinates, plus the raw items with y flipped (beziers kept)."""
    pts, items = [], []
    for it in path["items"]:
        kind, ps = it[0], [np.array([p[0], -p[1]]) for p in it[1:]]
        if not pts:
            pts.append(ps[0])
        if kind == "l":
            pts.append(ps[1])
        elif kind == "c":
            pts.extend(bezier(*ps))
        items.append((kind, ps))
    poly = np.array(pts)
    keep = np.r_[True, np.linalg.norm(np.diff(poly, axis=0), axis=1) > 1e-6]
    poly = poly[keep]
    if np.linalg.norm(poly[0] - poly[-1]) < 1e-6:
        poly = poly[:-1]
    return poly, items


def seg_dirs(poly):
    d = np.roll(poly, -1, axis=0) - poly
    L = np.linalg.norm(d, axis=1)
    ang = np.degrees(np.arctan2(d[:, 1], d[:, 0])) % 180.0
    return ang, L, d


def direction_histogram(polys, bin_deg=1.0):
    nb = int(180 / bin_deg)
    hist = np.zeros(nb)
    for poly in polys:
        ang, L, _ = seg_dirs(poly)
        for a, l in zip(ang, L):
            hist[int(a / bin_deg) % nb] += l
    # circular smoothing (mod 180) with a 5-bin box
    k = np.ones(5) / 5
    sm = np.convolve(np.r_[hist[-2:], hist, hist[:2]], k, mode="valid")
    return hist, sm


def find_peaks(sm, n=3, min_sep=30):
    order = np.argsort(sm)[::-1]
    peaks = []
    for i in order:
        if all(min(abs(i - p), 180 - abs(i - p)) >= min_sep for p in peaks):
            peaks.append(int(i))
        if len(peaks) == n:
            break
    return sorted(peaks)


def refine_angle(polys, centre, halfwidth=8):
    """Length-weighted circular mean (period 180) of segment directions within +-halfwidth."""
    sx = sy = 0.0
    for poly in polys:
        ang, L, _ = seg_dirs(poly)
        dd = (ang - centre + 90) % 180 - 90
        m = np.abs(dd) < halfwidth
        sx += np.sum(L[m] * np.cos(np.radians(2 * ang[m])))
        sy += np.sum(L[m] * np.sin(np.radians(2 * ang[m])))
    return (math.degrees(math.atan2(sy, sx)) / 2) % 180


def line_intersect(p1, d1, p2, d2):
    A = np.array([d1, -d2]).T
    s = np.linalg.solve(A, p2 - p1)
    return p1 + s[0] * d1


def hexagon_from_hull(all_pts, axis_angles, min_len=8.0, tol_deg=6.0):
    """Fit the 6 silhouette edges (two per axis direction) and intersect them -> 6 vertices."""
    hull = MultiPoint([tuple(p) for p in all_pts]).convex_hull
    hp = np.array(hull.exterior.coords)[:-1]
    if Polygon(hp).exterior.is_ccw is False:
        hp = hp[::-1]
    ctr = hp.mean(axis=0)
    lines = []  # (normal_angle, point, direction)
    for a in axis_angles:
        d = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
        nrm = np.array([-d[1], d[0]])
        for sign in (+1, -1):
            n = sign * nrm
            best_off, wsum, pts_w = 0.0, 0.0, []
            for i in range(len(hp)):
                p, q = hp[i], hp[(i + 1) % len(hp)]
                e = q - p
                L = np.linalg.norm(e)
                if L < min_len:
                    continue
                ea = math.degrees(math.atan2(e[1], e[0])) % 180
                if abs((ea - a + 90) % 180 - 90) > tol_deg:
                    continue
                mid = (p + q) / 2
                if np.dot(mid - ctr, n) <= 0:
                    continue
                best_off += L * np.dot(mid, n)
                wsum += L
            if wsum == 0:
                raise RuntimeError(f"no hull edge for axis {a:.1f} side {sign}")
            off = best_off / wsum
            lines.append((math.degrees(math.atan2(n[1], n[0])) % 360, ctr + (off - np.dot(ctr, n)) * n, d))
    lines.sort(key=lambda l: l[0])
    verts = []
    for i in range(6):
        _, p1, d1 = lines[i]
        _, p2, d2 = lines[(i + 1) % 6]
        verts.append(line_intersect(p1, d1, p2, d2))
    return np.array(verts), hull, lines


def cube_frame_from_lines(lines, axis_angles):
    """Parallel-projection frame consistent with the six silhouette lines.
    Axis directions = histogram directions (A ~60, B ~180, C ~300 deg). The distance between the two
    silhouette lines parallel to one axis is |n . (sum of the other two axes with their signs)|, which gives a
    3x3 linear system for the three axis lengths; the centre is the least-squares meeting point of the three
    mid-lines."""
    dirs = {}
    for a in axis_angles:
        for label, target in (("A", 60), ("B", 180), ("C", 300)):
            if abs((a - target + 90) % 180 - 90) < 20:
                dirs[label] = np.array([math.cos(math.radians(a)), math.sin(math.radians(a))])
                if np.dot(dirs[label], [math.cos(math.radians(target)), math.sin(math.radians(target))]) < 0:
                    dirs[label] = -dirs[label]
    # group lines into the three parallel pairs
    pairs = {}
    for label, d in dirs.items():
        pr = [l for l in lines if abs(abs(np.dot(l[2], d)) - 1) < 0.02]
        assert len(pr) == 2, (label, len(pr))
        pairs[label] = pr
    # unknown lengths a, b, c; the hexagon vertices are O +- (A+B), etc.  For the pair parallel to B the far
    # points are O + A + B and O + A (both on one line) vs O + C and O + B + C on the other: separation = |n_B.(A - C)|.
    others = {"A": ("B", "C", +1, -1), "B": ("A", "C", +1, -1), "C": ("A", "B", +1, -1)}
    # sign conventions: line pair parallel to X is spanned by the other two axes Y,Z with separation |n_X.(Y - Z)|
    # where the sign pattern follows the 120-degree arrangement: A-C for B, A-B for C, B-C for A... derive generically:
    M, rhs = [], []
    for X in ("A", "B", "C"):
        nX = np.array([-dirs[X][1], dirs[X][0]])
        l1, l2 = pairs[X]
        sep = abs(np.dot(l1[1] - l2[1], nX))
        row = np.zeros(3)
        for k, Y in enumerate(("A", "B", "C")):
            if Y != X:
                row[k] = np.dot(dirs[Y], nX)
        # the two extreme points differ by +-Y -+Z; take abs on both sides consistently by orienting the row
        M.append(row)
        rhs.append(sep)
    M, rhs = np.array(M), np.array(rhs)
    # each row has two non-zero entries of opposite sign (the three axes alternate sides); solve for |lengths|
    # by taking the absolute value pattern: sep = |len_Y * (dY.nX)| + |len_Z * (dZ.nX)| when they point to opposite sides
    Mabs = np.abs(M)
    lengths = np.linalg.solve(Mabs, rhs)
    axes = {k: lengths[i] * dirs[k] for i, k in enumerate(("A", "B", "C"))}
    # centre: least squares intersection of the three mid-lines
    AtA, Atb = np.zeros((2, 2)), np.zeros(2)
    for X in ("A", "B", "C"):
        nX = np.array([-dirs[X][1], dirs[X][0]])
        l1, l2 = pairs[X]
        mid = (np.dot(l1[1], nX) + np.dot(l2[1], nX)) / 2
        AtA += np.outer(nX, nX)
        Atb += nX * mid
    O = np.linalg.solve(AtA, Atb)
    return axes, O


def turning_radius(items_uv, min_turn=25.0, max_r=0.3):
    """Rounded corners from the (affine-mapped) beziers: consecutive curvy beziers are merged,
    radius ~ chord / (2 sin(turn/2)). Gentle bends of long edges (big radius) are dropped."""
    bez = [ps for k, ps in items_uv if k == "c"]
    turns = []
    for p0, c1, c2, p3 in bez:
        t_in, t_out = c1 - p0, p3 - c2
        if np.linalg.norm(t_in) < 1e-9 or np.linalg.norm(t_out) < 1e-9:
            turns.append(0.0)
            continue
        a_in, a_out = math.atan2(t_in[1], t_in[0]), math.atan2(t_out[1], t_out[0])
        turns.append(math.degrees((a_out - a_in + math.pi) % (2 * math.pi) - math.pi))
    n = len(bez)
    curvy = [abs(t) >= 10 for t in turns]
    # rotate so we start on a non-curvy bezier
    start = next((i for i in range(n) if not curvy[i]), 0)
    out, i = [], 0
    while i < n:
        k = (start + i) % n
        if not curvy[k]:
            i += 1
            continue
        j = i
        while j < n and curvy[(start + j) % n]:
            j += 1
        idxs = [(start + m) % n for m in range(i, j)]
        total = sum(turns[m] for m in idxs)
        p_first, p_last = bez[idxs[0]][0], bez[idxs[-1]][3]
        chord = float(np.linalg.norm(p_last - p_first))
        if abs(total) >= min_turn and 0 < abs(total) < 175 and chord > 1e-6:
            r = chord / (2 * math.sin(math.radians(abs(total) / 2)))
            if r <= max_r:
                out.append({"at_uv": [round(float(x), 4) for x in (p_first + p_last) / 2], "turn_deg": round(total, 1),
                            "chord": round(chord, 4), "radius_est": round(float(r), 4), "n_beziers": len(idxs)})
        i = j
    return out


def profile(poly, axis, n=400, side="min"):
    """Lower/upper (axis='v') or left/right (axis='u') boundary profile of a shapely polygon."""
    minx, miny, maxx, maxy = poly.bounds
    xs = np.linspace(minx + 1e-4, maxx - 1e-4, n) if axis == "v" else np.linspace(miny + 1e-4, maxy - 1e-4, n)
    res = []
    for x in xs:
        ln = LineString([(x, miny - 1), (x, maxy + 1)]) if axis == "v" else LineString([(minx - 1, x), (maxx + 1, x)])
        inter = ln.intersection(poly)
        if inter.is_empty:
            res.append(np.nan)
            continue
        cs = np.array([c for g in getattr(inter, "geoms", [inter]) for c in g.coords])
        vals = cs[:, 1] if axis == "v" else cs[:, 0]
        res.append(vals.min() if side == "min" else vals.max())
    return xs, np.array(res)


# --------------------------------------------------------------------------- 1. flatten
raw = json.loads(SRC.read_text())
faces = {}
for idx, (name, colour, back_idx) in FACES.items():
    poly, items = flatten(raw[idx])
    back_poly, _ = flatten(raw[back_idx])
    faces[name] = {"idx": idx, "colour": colour, "poly": poly, "items": items, "back_poly": back_poly}
    print(f"[flatten] {name:13s} path {idx}: {len(poly)} pts, area {Polygon(poly).area:.1f} pt^2, "
          f"back layer path {back_idx}: centroid offset {np.array(Polygon(back_poly).centroid.coords[0]) - np.array(Polygon(poly).centroid.coords[0])}")

polys = [f["poly"] for f in faces.values()]
all_pts = np.vstack(polys)

# --------------------------------------------------------------------------- 2. axes + hexagon
hist, sm = direction_histogram(polys)
peaks = find_peaks(sm)
axis_angles = [refine_angle(polys, p) for p in peaks]
print(f"[axes] histogram peaks (deg, mod 180): {peaks} -> refined {[round(a, 2) for a in axis_angles]}")
tot = hist.sum()
for p, a in zip(peaks, axis_angles):
    m = sum(hist[(p + k) % 180] for k in range(-5, 6))
    print(f"       {a:7.2f} deg : {100 * m / tot:5.1f}% of outline length within +-5 deg")

hex_verts, hull, hull_lines = hexagon_from_hull(all_pts, axis_angles)
centre = hex_verts.mean(axis=0)
vang = np.degrees(np.arctan2(*(hex_verts - centre)[:, ::-1].T)) % 360
order = np.argsort(vang)
hex_verts, vang = hex_verts[order], vang[order]
print("[hexagon] vertices (y-up) and angle from centre:")
for v, a in zip(hex_verts, vang):
    print(f"       ({v[0]:7.2f}, {v[1]:8.2f})  {a:6.1f} deg  r={np.linalg.norm(v - centre):6.2f}")


def vertex_near(angle):
    i = int(np.argmin(np.abs((vang - angle + 180) % 360 - 180)))
    return hex_verts[i]


# projected cube axes, first guess: centre -> alternate vertices (60, 180, 300 deg)
A0, B0, C0 = vertex_near(60) - centre, vertex_near(180) - centre, vertex_near(300) - centre
print("[axes] raw hexagon-vertex vectors: " + ", ".join(f"{nm} {math.degrees(math.atan2(v[1], v[0])) % 360:.2f} deg |{nm}|={np.linalg.norm(v):.2f}" for nm, v in (("A", A0), ("B", B0), ("C", C0))))
# the silhouette is not centrally symmetric (alternating long/short edges), so use the drawn edge directions
# and derive lengths + centre from the three pairs of parallel silhouette lines (affine-regular fit)
cube_axes, O = cube_frame_from_lines(hull_lines, axis_angles)
A, B, C = cube_axes["A"], cube_axes["B"], cube_axes["C"]


def ang(v):
    return math.degrees(math.atan2(v[1], v[0])) % 360


print(f"[axes] O (central vertex / hexagon centre) = ({O[0]:.2f}, {O[1]:.2f})")
for nm, v in (("A", A), ("B", B), ("C", C)):
    print(f"       {nm} = ({v[0]:7.2f}, {v[1]:7.2f})  |{nm}|={np.linalg.norm(v):6.2f}  angle={ang(v):6.2f}")
print(f"       angle A-B {ang(B) - ang(A):.2f}, B-C {ang(C) - ang(B):.2f}, C-A {(ang(A) - ang(C)) % 360:.2f}")
# parallel-projection consistency: the other three vertices must be O+A+B, O+B+C, O+C+A
hex_resid = {}
for nm, pred, target in (("A", O + A, 60), ("B", O + B, 180), ("C", O + C, 300), ("A+B", O + A + B, 120), ("B+C", O + B + C, 240), ("C+A", O + C + A, 0)):
    d = float(np.linalg.norm(pred - vertex_near(target)))
    hex_resid[nm] = round(d, 2)
    print(f"       hull hexagon vertex at {target:3d} deg vs O+{nm}: residual {d:.2f} pt")
hex_edge_len = [float(np.linalg.norm(hex_verts[(i + 1) % 6] - hex_verts[i])) for i in range(6)]
print(f"       hull hexagon edge lengths (from vertex 0 deg CCW): {[round(x, 1) for x in hex_edge_len]}")

# --------------------------------------------------------------------------- 3. de-project
FACE_AXES = {"top_cyan": ("A", "B"), "left_blue": ("B", "C"), "right_purple": ("C", "A")}
AX = {"A": A, "B": B, "C": C}


def to_st(P, X, Y):
    M = np.array([X, Y]).T
    return np.linalg.solve(M, (np.asarray(P) - O).T).T


results = {}
for name, f in faces.items():
    xn, yn = FACE_AXES[name]
    X, Y = AX[xn], AX[yn]
    st = to_st(f["poly"], X, Y)
    P = Polygon(st)
    hullP = P.convex_hull
    diff = hullP.difference(P)
    pieces = sorted(getattr(diff, "geoms", [diff]), key=lambda g: g.area, reverse=True)
    slot_st = pieces[0]
    sb, pb = slot_st.bounds, P.bounds
    # which side of the bbox does the slot region touch? that is the opening
    touches = {"s=0": abs(sb[0] - pb[0]), "s=1": abs(sb[2] - pb[2]), "t=0": abs(sb[1] - pb[1]), "t=1": abs(sb[3] - pb[3])}
    opening = min(touches, key=touches.get)
    # v runs along the slot, opening at v = 1; u is the other axis, sign so (u_vec, v_vec) is right-handed on screen
    if opening[0] == "s":
        v_from, v_flip, u_from = 0, opening == "s=0", 1
        v_vec = X if not v_flip else -X
        u_cands = [(1, Y), (-1, -Y)]
    else:
        v_from, v_flip, u_from = 1, opening == "t=0", 0
        v_vec = Y if not v_flip else -Y
        u_cands = [(1, X), (-1, -X)]
    u_sign, u_vec = next((s, vec) for s, vec in u_cands if (vec[0] * v_vec[1] - vec[1] * v_vec[0]) > 0)

    def st_to_uv(st_arr):
        st_arr = np.asarray(st_arr)
        v = st_arr[:, v_from]
        u = st_arr[:, u_from]
        if v_flip:
            v = 1 - v
        if u_sign < 0:
            u = 1 - u
        return np.column_stack([u, v])

    uv = st_to_uv(st)
    items_uv = [(k, [st_to_uv(to_st(p[None, :], X, Y))[0] for p in ps]) for k, ps in f["items"]]
    O_uv = st_to_uv(np.array([[0.0, 0.0]]))[0]
    rule = (f"face axes (s,t)=({xn},{yn}); slot opens at {opening} -> v={'1-' if v_flip else ''}{'s' if v_from == 0 else 't'}, "
            f"u={'1-' if u_sign < 0 else ''}{'t' if u_from == 1 else 's'} (right-handed on screen); "
            f"central vertex O lands at (u,v)=({O_uv[0]:.0f},{O_uv[1]:.0f})")
    print(f"[deproject] {name}: {rule}")
    results[name] = {"uv": uv, "items_uv": items_uv, "rule": rule, "O_uv": O_uv, "u_vec": u_vec, "v_vec": v_vec,
                     "X": X, "Y": Y, "x_name": xn, "y_name": yn}

# --------------------------------------------------------------------------- 4. measure + compare
def measure(uv, items_uv):
    P = Polygon(uv)
    if not P.is_valid:
        P = P.buffer(0)
    hullP = P.convex_hull
    slot = max(getattr(hullP.difference(P), "geoms", [hullP.difference(P)]), key=lambda g: g.area)
    b, s = P.bounds, slot.bounds
    # slot walls: measure width at mid depth, depth from the top of the arms down to the slot floor
    mid_v = (s[1] + s[3]) / 2
    cut = LineString([(b[0] - 1, mid_v), (b[2] + 1, mid_v)]).intersection(slot)
    slot_w = cut.length
    # real slot walls: the gap in the polygon along horizontal cuts at several depths
    walls = []
    for frac in (0.25, 0.5, 0.75):
        vv = s[1] + frac * (b[3] - s[1])
        c = LineString([(b[0] - 1, vv), (b[2] + 1, vv)]).intersection(P)
        segs_ = sorted(getattr(c, "geoms", [c]), key=lambda g: g.bounds[0])
        if len(segs_) >= 2:
            walls.append((round(vv, 4), round(segs_[0].bounds[2], 4), round(segs_[1].bounds[0], 4)))
    slot_u0 = float(np.median([w[1] for w in walls])) if walls else s[0]
    slot_u1 = float(np.median([w[2] for w in walls])) if walls else s[2]
    # slot floor = lowest v of the slot region, arm tops = max v of each arm
    left_arm = P.intersection(Polygon([(b[0] - 1, b[1] - 1), (s[0] + slot_w * 0.1, b[1] - 1), (s[0] + slot_w * 0.1, b[3] + 1), (b[0] - 1, b[3] + 1)]))
    right_arm = P.intersection(Polygon([(s[2] - slot_w * 0.1, b[1] - 1), (b[2] + 1, b[1] - 1), (b[2] + 1, b[3] + 1), (s[2] - slot_w * 0.1, b[3] + 1)]))
    # arm widths at mid slot depth
    cutP = LineString([(b[0] - 1, mid_v), (b[2] + 1, mid_v)]).intersection(P)
    segs = sorted(getattr(cutP, "geoms", [cutP]), key=lambda g: g.bounds[0])
    arm_w = [g.length for g in segs]
    # base thickness: from the bbox bottom to the slot floor at the slot centre line
    uc = (s[0] + s[2]) / 2
    vcut = LineString([(uc, b[1] - 1), (uc, b[3] + 1)]).intersection(P)
    vsegs = sorted(getattr(vcut, "geoms", [vcut]), key=lambda g: g.bounds[1])
    base_t = vsegs[0].length if vsegs else float("nan")
    us, vmin = profile(P, "v", side="min")
    _, vmax = profile(P, "v", side="max")
    vs, umin = profile(P, "u", side="min")
    _, umax = profile(P, "u", side="max")
    return {
        "bbox_uv": [round(x, 4) for x in b],
        "size_uv": [round(b[2] - b[0], 4), round(b[3] - b[1], 4)],
        "area": round(P.area, 5),
        "centroid": [round(c, 4) for c in P.centroid.coords[0]],
        "slot_bbox_hull_diff": [round(x, 4) for x in s],
        "slot_walls_u": [round(slot_u0, 4), round(slot_u1, 4)],
        "slot_wall_samples_v_u0_u1": walls,
        "slot_width_mid": round(slot_w, 4),
        "slot_depth": round(b[3] - s[1], 4),
        "slot_floor_v": round(s[1], 4),
        "arm_widths_mid": [round(w, 4) for w in arm_w],
        "base_thickness": round(base_t, 4),
        "corners": turning_radius(items_uv),
        "_P": P, "_profiles": (us, vmin, vmax, vs, umin, umax),
    }


for name, r in results.items():
    r["m"] = measure(r["uv"], r["items_uv"])
    m = r["m"]
    print(f"[measure] {name}: bbox u[{m['bbox_uv'][0]:.3f},{m['bbox_uv'][2]:.3f}] v[{m['bbox_uv'][1]:.3f},{m['bbox_uv'][3]:.3f}] "
          f"size {m['size_uv']} area {m['area']:.4f}")
    print(f"          slot walls u[{m['slot_walls_u'][0]:.3f},{m['slot_walls_u'][1]:.3f}] floor v={m['slot_floor_v']:.3f} width(mid)={m['slot_width_mid']:.3f} depth={m['slot_depth']:.3f}; "
          f"arms(mid) {m['arm_widths_mid']}; base {m['base_thickness']:.3f}")
    for c in m["corners"]:
        print(f"          corner at {c['at_uv']} turn {c['turn_deg']:+.0f} deg  r~{c['radius_est']:.3f}")

names = list(results)
def iou(P, Q):
    return P.intersection(Q).area / P.union(Q).area

from shapely.affinity import translate, scale

ious = {}
for i in range(3):
    for j in range(i + 1, 3):
        a, b = names[i], names[j]
        P, Q = results[a]["m"]["_P"], results[b]["m"]["_P"]
        ca, cb = results[a]["m"]["centroid"], results[b]["m"]["centroid"]
        Qt = translate(Q, ca[0] - cb[0], ca[1] - cb[1])
        Qm = scale(Q, xfact=-1, origin=(0.5, 0.0))  # mirror u -> 1-u
        cm = Qm.centroid.coords[0]
        Qmt = translate(Qm, ca[0] - cm[0], ca[1] - cm[1])
        ious[f"{a}|{b}"] = {"in_place": round(iou(P, Q), 4), "centroid_aligned": round(iou(P, Qt), 4),
                            "mirrored_u_in_place": round(iou(P, Qm), 4), "mirrored_u_centroid_aligned": round(iou(P, Qmt), 4)}
        print(f"[iou] {a} vs {b}: {ious[f'{a}|{b}']}")

# straightness / wobble of the long edges in (u,v): deviation of sampled points from the best line
for name, r in results.items():
    uv = r["uv"]
    ang_, L, d = seg_dirs(uv)
    devs = []
    i = 0
    # group consecutive segments with nearly equal direction into "edges"
    n = len(uv)
    grp_start, groups = 0, []
    for k in range(1, n + 1):
        prev, cur = ang_[(k - 1) % n], ang_[k % n]
        if abs((cur - prev + 90) % 180 - 90) > 4 or k == n:
            groups.append((grp_start, k))
            grp_start = k
    for s0, s1 in groups:
        idx = [k % n for k in range(s0, s1 + 1)]
        pts = uv[idx]
        if len(pts) < 4:
            continue
        c = pts.mean(axis=0)
        u_, s_, vt = np.linalg.svd(pts - c)
        dirv = vt[0]
        nrm = np.array([-dirv[1], dirv[0]])
        dev = np.abs((pts - c) @ nrm).max()
        length = np.linalg.norm(pts[-1] - pts[0])
        if length > 0.15:
            devs.append((round(float(length), 3), round(math.degrees(math.atan2(dirv[1], dirv[0])) % 180, 1), round(float(dev), 4)))
    r["edges"] = devs
    print(f"[edges] {name}: (length, angle in uv, max deviation) " + ", ".join(str(x) for x in devs))

# base-edge profile: where is the step? two-level piecewise-constant fit of the lower edge v_min(u)
for name, r in results.items():
    us, vmin, vmax, vs, umin, umax = r["m"]["_profiles"]
    b = r["m"]["bbox_uv"]
    m = (us > b[0] + 0.28) & (us < b[2] - 0.04) & np.isfinite(vmin)
    uu, vv = us[m], vmin[m]
    best = None
    for k in range(10, len(uu) - 10):
        l, rr = vv[:k], vv[k:]
        sse = ((l - np.median(l)) ** 2).sum() + ((rr - np.median(rr)) ** 2).sum()
        if best is None or sse < best[0]:
            best = (sse, k)
    k = best[1]
    r["base_step"] = {"u": round(float(uu[k]), 4), "v_left": round(float(np.median(vv[:k])), 4), "v_right": round(float(np.median(vv[k:])), 4),
                      "dv": round(float(np.median(vv[k:]) - np.median(vv[:k])), 4),
                      "note": "lower edge level left/right of the step (v_right < v_left means the right part of the base sticks out further down)"}
    print(f"[base] {name}: step of the lower edge {r['base_step']}")

# hull-only comparison (outer parallelogram ignoring the slot) and comparison in the raw (s,t) frame
from shapely.affinity import translate, scale
hull_ious, st_ious = {}, {}
for i in range(3):
    for j in range(i + 1, 3):
        a, b = names[i], names[j]
        P, Q = results[a]["m"]["_P"], results[b]["m"]["_P"]
        hull_ious[f"{a}|{b}"] = round(iou(P.convex_hull, Q.convex_hull), 4)
        Ps = Polygon(to_st(faces[a]["poly"], results[a]["X"], results[a]["Y"])).buffer(0)
        Qs = Polygon(to_st(faces[b]["poly"], results[b]["X"], results[b]["Y"])).buffer(0)
        st_ious[f"{a}|{b}"] = {"full": round(iou(Ps, Qs), 4), "hull": round(iou(Ps.convex_hull, Qs.convex_hull), 4)}
        print(f"[iou-hull] {a} vs {b}: uv-hull {hull_ious[f'{a}|{b}']}, (s,t) frame full {st_ious[f'{a}|{b}']['full']} hull {st_ious[f'{a}|{b}']['hull']}")

# --------------------------------------------------------------------------- 5a. u_faces.json
def rnd(a):
    return [[round(float(x), 5) for x in p] for p in a]

out_faces = {
    "source": str(SRC.relative_to(ROOT)),
    "coordinates": "image coords are PDF points, y UP (y negated from the source JSON)",
    "axis_angles_deg_mod180": [round(a, 3) for a in axis_angles],
    "hexagon_vertices_yup": rnd(hex_verts),
    "central_vertex_O": [round(float(x), 3) for x in O],
    "axes_yup": {"A": [round(float(x), 3) for x in A], "B": [round(float(x), 3) for x in B], "C": [round(float(x), 3) for x in C]},
    "axis_lengths": {k: round(float(np.linalg.norm(v)), 3) for k, v in AX.items()},
    "axis_angles_deg": {k: round(ang(v), 3) for k, v in AX.items()},
    "hexagon_vertex_residuals_pt": hex_resid,
    "hexagon_edge_lengths_pt_from_0deg_ccw": [round(x, 2) for x in hex_edge_len],
    "raw_hexagon_vertex_vectors": {k: [round(float(x), 3) for x in v] for k, v in (("A", A0), ("B", B0), ("C", C0))},
    "face_map": "image point P = O + s*X + t*Y with (X,Y) the two axes of the face; (u,v) per face as described in 'rule'",
    "faces": {},
    "iou_uv": ious,
    "iou_uv_convex_hull": hull_ious,
    "iou_st_frame": st_ious,
}
for name, r in results.items():
    m = r["m"]
    out_faces["faces"][name] = {
        "path_index": faces[name]["idx"], "fill": faces[name]["colour"], "axes": [r["x_name"], r["y_name"]], "rule": r["rule"],
        "O_uv": [round(float(x), 3) for x in r["O_uv"]],
        "u_vec_image": [round(float(x), 3) for x in r["u_vec"]], "v_vec_image": [round(float(x), 3) for x in r["v_vec"]],
        "outline_uv": rnd(r["uv"]),
        "beziers_uv": [[k] + rnd(ps) for k, ps in r["items_uv"]],
        "outline_image_yup": rnd(faces[name]["poly"]),
        "measures": {k: v for k, v in m.items() if not k.startswith("_")},
        "straight_edges_uv": r["edges"],
        "base_step": r["base_step"],
    }
(OUT / "u_faces.json").write_text(json.dumps(out_faces, indent=1))

# --------------------------------------------------------------------------- 5c. canonical U
def med(key, sub=None):
    vals = []
    for r in results.values():
        v = r["m"][key]
        vals.append(v[sub] if sub is not None else v)
    return float(np.median(vals))

u0, v0, u1, v1 = (med("bbox_uv", i) for i in range(4))
su0, su1 = med("slot_walls_u", 0), med("slot_walls_u", 1)
slot_floor = med("slot_floor_v")
# the slot floor is rounded: the slot region bbox bottom is the apex of the rounding
step_u = float(np.median([r["base_step"]["u"] for r in results.values()]))
step_dv = float(np.median([r["base_step"]["dv"] for r in results.values()]))
base_v_left = float(np.median([r["base_step"]["v_left"] for r in results.values()]))
base_v_right = float(np.median([r["base_step"]["v_right"] for r in results.values()]))
corner_rs = [c for r in results.values() for c in r["m"]["corners"]]


def arc(cx, cy, r, a0, a1, n=8):
    return [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in np.linspace(a0, a1, n)]


# per-corner radii (median over faces) by location: slot floor corners, outer corners
def corner_r_near(u, v, default, win=0.08, min_turn=0):
    rs = [c["radius_est"] for c in corner_rs
          if abs(c["at_uv"][0] - u) < win and abs(c["at_uv"][1] - v) < win and abs(c["turn_deg"]) >= min_turn]
    return float(np.median(rs)) if rs else default


r_floor = corner_r_near((su0 + su1) / 2, slot_floor + 0.03, 0.03, win=0.12)
r_bl = corner_r_near(u0 + 0.08, v0 + 0.08, 0.0, win=0.14)
r_br = corner_r_near(u1, v0, 0.0)
r_tl = corner_r_near(u0, v1, 0.0)
r_tr = corner_r_near(u1, v1, 0.0)
r_slot_tl = corner_r_near(su0, v1, 0.0)
r_slot_tr = corner_r_near(su1, v1, 0.0)

canon = []
# start bottom-left, go counter-clockwise: base (with step), right side, right arm top, slot, left arm top, left side
canon += arc(u0 + r_bl, base_v_left + r_bl, r_bl, 180, 270) if r_bl > 0.005 else [(u0, base_v_left)]
canon += [(step_u, base_v_left), (step_u, base_v_right)]
canon += arc(u1 - r_br, base_v_right + r_br, r_br, 270, 360) if r_br > 0.005 else [(u1, base_v_right)]
canon += arc(u1 - r_tr, v1 - r_tr, r_tr, 0, 90) if r_tr > 0.005 else [(u1, v1)]
canon += [(su1, v1)]
sw = su1 - su0
rf = min(r_floor, sw / 2)
canon += [(su1, slot_floor + rf)]
canon += arc(su1 - rf, slot_floor + rf, rf, 0, -90)[1:] if rf > 0.002 else [(su1, slot_floor)]
canon += arc(su0 + rf, slot_floor + rf, rf, -90, -180)[1:] if rf > 0.002 else [(su0, slot_floor)]
canon += [(su0, v1)]
canon += arc(u0 + r_tl, v1 - r_tl, r_tl, 90, 180) if r_tl > 0.005 else [(u0, v1)]
canon_poly = Polygon(canon).buffer(0)
if canon_poly.geom_type != "Polygon":
    canon_poly = max(canon_poly.geoms, key=lambda g: g.area)
canon_ious = {name: round(iou(canon_poly, r["m"]["_P"]), 4) for name, r in results.items()}
print(f"[canonical] bbox u[{u0:.3f},{u1:.3f}] v[{v0:.3f},{v1:.3f}], slot u[{su0:.3f},{su1:.3f}] floor {slot_floor:.3f}, "
      f"step at u={step_u:.3f} dv={step_dv:+.3f} (base v {base_v_left:.3f} left / {base_v_right:.3f} right); IoU vs faces {canon_ious}")
print(f"            radii: floor {r_floor:.3f} bl {r_bl:.3f} br {r_br:.3f} tl {r_tl:.3f} tr {r_tr:.3f}")

canonical = {
    "description": (
        "Idealised U in face coordinates (u right, v up, slot opening at +v). Built from the median of the three de-projected "
        "outlines; edges within ~3 deg of an axis were straightened; the base step and the rounded corners were kept."
    ),
    "frame": "unit square = one cube face; u along the face edge across the U, v along the slot",
    "outer_rect": {"u0": round(u0, 4), "u1": round(u1, 4), "v0": round(min(base_v_left, base_v_right), 4), "v1": round(v1, 4)},
    "slot": {"u0": round(su0, 4), "u1": round(su1, 4), "width": round(sw, 4), "v_floor": round(slot_floor, 4), "v_open": round(v1, 4),
             "depth": round(v1 - slot_floor, 4), "floor_corner_radius": round(rf, 4)},
    "arms": {"left_width": round(su0 - u0, 4), "right_width": round(u1 - su1, 4)},
    "base": {"thickness_left": round(slot_floor - base_v_left, 4), "thickness_right": round(slot_floor - base_v_right, 4),
             "step_u": round(step_u, 4), "step_dv": round(step_dv, 4),
             "note": "the base edge has a small step: for u < step_u the bottom edge is at v=base_v_left, for u > step_u at v=base_v_right"},
    "base_v_left": round(base_v_left, 4), "base_v_right": round(base_v_right, 4),
    "corner_radii": {"bottom_left": round(r_bl, 4), "bottom_right": round(r_br, 4), "top_left": round(r_tl, 4), "top_right": round(r_tr, 4),
                     "slot_floor": round(rf, 4), "slot_top_left": round(r_slot_tl, 4), "slot_top_right": round(r_slot_tr, 4)},
    "corner_observations_per_face": {name: r["m"]["corners"] for name, r in results.items()},
    "iou_vs_each_face": canon_ious,
    "outline_uv": rnd(np.array(canon_poly.exterior.coords)[:-1]),
}
(OUT / "u_canonical.json").write_text(json.dumps(canonical, indent=1))

# --------------------------------------------------------------------------- 5b. overlay plot
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

fig, axes = plt.subplots(1, 3, figsize=(19, 6.5))
ax = axes[0]
for name, r in results.items():
    uv = np.vstack([r["uv"], r["uv"][:1]])
    ax.plot(uv[:, 0], uv[:, 1], color=faces[name]["colour"], lw=1.6, label=f"{name} (path {faces[name]['idx']})")
    ax.plot(*r["O_uv"], "o", color=faces[name]["colour"], ms=9, mfc="none", mew=2)
cp = np.array(canon_poly.exterior.coords)
ax.plot(cp[:, 0], cp[:, 1], "k--", lw=1, label="canonical (median)")
ax.set_xticks(np.linspace(0, 1, 11)); ax.set_yticks(np.linspace(0, 1, 11)); ax.grid(True, alpha=0.3)
ax.set_xlim(-0.05, 1.05); ax.set_ylim(-0.05, 1.05); ax.set_aspect("equal")
ax.set_title("de-projected U outlines in face coords (u,v); ring = central vertex O")
ax.legend(loc="lower left", fontsize=8)

ax = axes[1]
for name, f in faces.items():
    p = np.vstack([f["poly"], f["poly"][:1]])
    ax.fill(p[:, 0], p[:, 1], color=f["colour"], alpha=0.35)
    ax.plot(p[:, 0], p[:, 1], color=f["colour"], lw=1)
    bp = np.vstack([f["back_poly"], f["back_poly"][:1]])
    ax.plot(bp[:, 0], bp[:, 1], color=f["colour"], lw=0.6, ls=":")
hx = np.vstack([hex_verts, hex_verts[:1]])
ax.plot(hx[:, 0], hx[:, 1], "k-", lw=1, alpha=0.7)
hp = np.array(hull.exterior.coords)
ax.plot(hp[:, 0], hp[:, 1], color="gray", lw=0.6, ls="--")
for nm, v, col in (("A", A, "red"), ("B", B, "green"), ("C", C, "blue")):
    ax.annotate("", xy=O + v, xytext=O, arrowprops=dict(arrowstyle="->", color=col, lw=2))
    ax.text(*(O + v * 1.08), f"{nm} {ang(v):.1f}°  |{nm}|={np.linalg.norm(v):.1f}", color=col, fontsize=9)
ax.plot(*O, "k+", ms=12, mew=2)
ax.set_aspect("equal"); ax.grid(True, alpha=0.3)
ax.set_title("source polygons (y up), fitted hexagon, projected axes; dotted = back layer")

ax = axes[2]
th = np.arange(180)
ax.bar(th, hist, width=1, color="gray")
for a in axis_angles:
    ax.axvline(a, color="red", lw=1); ax.text(a + 1, hist.max() * 0.9, f"{a:.1f}°", color="red", fontsize=9)
ax.set_xlabel("edge direction (deg, mod 180)"); ax.set_ylabel("outline length (pt)")
ax.set_title("edge-direction histogram, length weighted")
fig.tight_layout()
fig.savefig(OUT / "u_overlay.png", dpi=130)
print(f"[write] {OUT / 'u_faces.json'}\n[write] {OUT / 'u_canonical.json'}\n[write] {OUT / 'u_overlay.png'}")
