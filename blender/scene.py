"""Blender presentation stage of the UniconHub trophy (headless, Cycles CPU).

Everything starts from the cadgen export cad/GLB/trofeo.glb; no geometry is
modelled or altered here (only coincident vertices are welded so that the
merged black mesh can be split back into base / soporte / nucleo).

usage (from the repo root, one Blender process at a time):
    tools/blender-5.2.2-linux-x64/blender -b --python blender/scene.py -- --out renders
options:
    --out DIR        output directory for the PNGs (required)
    --blend PATH     where to save the scene (default blender/trofeo.blend)
    --glb PATH       input GLB (default cad/GLB/trofeo.glb)
    --quick          40 % resolution, 8 samples: for checking framing only
    --only LIST      comma list of: main,ortho,exploded,parts,compare
    --no-blend       do not save the .blend
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time

import bmesh
import bpy
from mathutils import Matrix, Vector

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# ---------------------------------------------------------------- arguments
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument("--out", required=True)
ap.add_argument("--blend", default=os.path.join(REPO, "blender", "trofeo.blend"))
ap.add_argument("--glb", default=os.path.join(REPO, "cad", "GLB", "trofeo.glb"))
ap.add_argument("--params", default=os.path.join(REPO, "config", "params.json"))
ap.add_argument("--quick", action="store_true")
ap.add_argument("--only", default="main,ortho,exploded,parts,compare")
ap.add_argument("--no-blend", action="store_true")
args = ap.parse_args(argv)
OUT = os.path.abspath(args.out)
os.makedirs(OUT, exist_ok=True)
ONLY = set(args.only.split(","))

with open(args.params, encoding="utf-8") as f:
    P = json.load(f)

# ---------------------------------------------------------------- helpers


def hex_to_linear(h: str) -> tuple[float, float, float, float]:
    r, g, b = (int(h.lstrip("#")[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (lin(r), lin(g), lin(b), 1.0)


def world_bbox(objs) -> tuple[Vector, Vector]:
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return mn, mx


def fmt(v) -> str:
    return "(" + ", ".join(f"{c:.2f}" for c in v) + ")"


def log(*a) -> None:
    print("[scene]", *a, flush=True)


# ---------------------------------------------------------------- scene reset + units
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 0.001
scene.unit_settings.length_unit = "MILLIMETERS"

# ---------------------------------------------------------------- import GLB
bpy.ops.import_scene.gltf(filepath=args.glb)
imported = [o for o in bpy.data.objects if o.type == "MESH"]
log("imported objects:", [o.name for o in imported])
mn, mx = world_bbox(imported)
log("raw bbox (import units):", fmt(mn), fmt(mx), "size", fmt(mx - mn))

# the glTF is nominally metres: bring it to 1 BU = 1 mm using the base width as reference
expected_w = P["base"]["width"]
factor = 10 ** round(math.log10(expected_w / (mx - mn).x))
log(f"scale factor applied to reach 1 BU = 1 mm: x{factor:g}")
for o in imported:
    o.select_set(True)
    o.scale = (factor, factor, factor)
bpy.context.view_layer.objects.active = imported[0]
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# ---------------------------------------------------------------- split the merged black mesh
# cadgen groups the solids by colour: the three black parts arrive as one mesh.
black = max(imported, key=lambda o: len(o.data.vertices))
bm = bmesh.new()
bm.from_mesh(black.data)
n_before = len(bm.verts)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)   # weld coincident verts (same positions)
bm.to_mesh(black.data)
bm.free()
log(f"welded {black.name}: {n_before} -> {len(black.data.vertices)} verts")
# the glTF custom normals no longer match the welded topology: drop them and let
# shade_smooth_by_angle (below) rebuild sharp/smooth edges from the geometry
if "custom_normal" in black.data.attributes:
    black.data.attributes.remove(black.data.attributes["custom_normal"])
bpy.ops.object.select_all(action="DESELECT")
black.select_set(True)
bpy.context.view_layer.objects.active = black
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="LOOSE")
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.select_all(action="DESELECT")

islands = [o for o in bpy.data.objects if o.type == "MESH" and o.data.materials and o.data.materials[0] == black.data.materials[0]]
if len(islands) != 3:
    raise RuntimeError(f"expected 3 black islands (base, soporte, nucleo), got {len(islands)}: "
                       + str([(o.name, fmt(world_bbox([o])[0]), fmt(world_bbox([o])[1])) for o in islands]))
islands.sort(key=lambda o: world_bbox([o])[1].z)      # by top Z: base < soporte < nucleo
PART = {"base": islands[0], "soporte": islands[1], "nucleo": islands[2]}

# tiles: identify by the GLB material colour
colours = {k: hex_to_linear(v) for k, v in P["colors"].items() if not k.startswith("_") and k != "assignment"}
face_of_colour = {c: f for f, c in P["colors"]["assignment"].items()}
tiles = [o for o in bpy.data.objects if o.type == "MESH" and o not in islands]
mat_colour_ok = True
for o in tiles:
    bsdf = next(n for n in o.data.materials[0].node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = Vector(bsdf.inputs["Base Color"].default_value[:3])
    name, dist = min(((k, (c - Vector(v[:3])).length) for k, v in colours.items()), key=lambda t: t[1])
    if dist > 0.02:
        mat_colour_ok = False
    face = face_of_colour[name]
    PART[f"u_tile_{face}_{name}"] = o
for name, o in PART.items():
    o.name = name
    o.data.name = name
    a, b = world_bbox([o])
    log(f"part {name:22s} verts={len(o.data.vertices):6d} bbox min {fmt(a)} max {fmt(b)} size {fmt(b - a)}")
amin, amax = world_bbox(list(PART.values()))
log("assembly bbox mm:", fmt(amin), fmt(amax), "size", fmt(amax - amin))
bmin, bmax = world_bbox([PART["base"]])
log("base size mm (incl. 0.6 mm front relief in Y):", fmt(bmax - bmin))

# ---------------------------------------------------------------- materials (PLA look)
for o in PART.values():
    m = o.data.materials[0]
    bsdf = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    c = Vector(bsdf.inputs["Base Color"].default_value[:3])
    cname, dist = min(((k, (c - Vector(v[:3])).length) for k, v in colours.items()), key=lambda t: t[1])
    if dist > 0.02:                       # GLB colour lost -> assign from params by part name
        mat_colour_ok = False
        cname = "black" if not o.name.startswith("u_tile") else o.name.split("_")[-1]
        bsdf.inputs["Base Color"].default_value = colours[cname]
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Coat Weight"].default_value = 0.0
    m.name = f"PLA_{cname}"
    # flat CAD facets -> smooth only across the tessellated curved faces (< 30 deg)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(30.0))
    except Exception:
        bpy.ops.object.shade_smooth()
    o.select_set(False)
log("GLB material colours match config/params.json:", mat_colour_ok)

# ---------------------------------------------------------------- tile frames (assembly pose from params)
# cube frame -> base frame: T = translate(nucleo centre) * Rx(pitch) * Rz(yaw)  (lib/frames.py)
K = P["cube"]["core_side"]
S = K - 2 * P["cube"]["face_margin"]
TH = P["u_tile"]["thickness"]
nmin, nmax = world_bbox([PART["nucleo"]])
nucleo_c = (nmin + nmax) / 2
R = Matrix.Rotation(math.radians(P["pose"]["pitch_deg"]), 4, "X") @ Matrix.Rotation(math.radians(P["pose"]["yaw_deg"]), 4, "Z")
T = Matrix.Translation(nucleo_c) @ R
FACE_BASIS = {"top": ((0, 0, 1), (1, 0, 0)), "front": ((0, -1, 0), (1, 0, 0)), "right": ((1, 0, 0), (0, 1, 0))}


def face_matrix(face: str) -> Matrix:
    n, x = Vector(FACE_BASIS[face][0]), Vector(FACE_BASIS[face][1])
    y = n.cross(x)
    a = math.radians(P["orientation_deg"][face])
    xr = x * math.cos(a) + y * math.sin(a)
    yr = n.cross(xr)
    o = n * K / 2
    return Matrix(((xr.x, yr.x, n.x, o.x), (xr.y, yr.y, n.y, o.y), (xr.z, yr.z, n.z, o.z), (0, 0, 0, 1)))


TILE_FRAME: dict[str, Matrix] = {}      # tile object name -> local(master tile) -> world
L = json.load(open(os.path.join(REPO, "config", "u_letterform.json"), encoding="utf-8"))
slot_u = (L["left_arm_width"] + L["slot_width"] / 2) * S - S / 2
H = L["height"] * S
for name, o in PART.items():
    if not name.startswith("u_tile"):
        continue
    face = name.split("_")[2]
    M = T @ face_matrix(face)
    Mi = M.inverted()
    loc = [Mi @ (o.matrix_world @ v.co) for v in o.data.vertices]
    lmin = Vector((min(p.x for p in loc), min(p.y for p in loc), min(p.z for p in loc)))
    lmax = Vector((max(p.x for p in loc), max(p.y for p in loc), max(p.z for p in loc)))
    exp_min, exp_max = Vector((-S / 2, -H / 2, -P["u_tile"]["peg_length"])), Vector((S / 2, H / 2, TH))
    ok_bbox = (lmin - exp_min).length < 0.5 and (lmax - exp_max).length < 0.5
    cen = [Mi @ (o.matrix_world @ p.center) for p in o.data.polygons]
    in_slot = sum(1 for c in cen if abs(c.x - slot_u) < 4 and c.y > 5)
    in_bar = sum(1 for c in cen if abs(c.x - slot_u) < 4 and c.y < -H / 2 + 12)
    ok_slot = in_slot == 0 and in_bar > 0
    tmin, tmax = world_bbox([o])
    n_geo = ((tmin + tmax) / 2 - nucleo_c).normalized()
    n_ana = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
    log(f"frame {name}: local bbox {fmt(lmin)}..{fmt(lmax)} ok={ok_bbox}; slot test ok={ok_slot} "
        f"(slot faces {in_slot}, bar faces {in_bar}); outward normal {fmt(n_ana)} vs geometric {fmt(n_geo)} "
        f"dot={n_ana.dot(n_geo):.3f}")
    if not (ok_bbox and ok_slot):
        raise RuntimeError(f"tile frame for {name} does not match the geometry")
    TILE_FRAME[name] = M

# ---------------------------------------------------------------- collections
col_trophy = bpy.data.collections.new("trofeo")
scene.collection.children.link(col_trophy)
for o in PART.values():
    for c in list(o.users_collection):
        c.objects.unlink(o)
    col_trophy.objects.link(o)
col_stage = bpy.data.collections.new("stage")
scene.collection.children.link(col_stage)
col_cams = bpy.data.collections.new("cameras")
scene.collection.children.link(col_cams)
col_cmp = bpy.data.collections.new("u_comparison")
scene.collection.children.link(col_cmp)

# ---------------------------------------------------------------- world + backdrop + lights
world = bpy.data.worlds.new("studio")
scene.world = world
world.use_nodes = True
nt = world.node_tree
nt.nodes.clear()
bg = nt.nodes.new("ShaderNodeBackground")
outn = nt.nodes.new("ShaderNodeOutputWorld")
lp = nt.nodes.new("ShaderNodeLightPath")
mix = nt.nodes.new("ShaderNodeMix")
mix.data_type = "RGBA"
sock = {s.identifier: s for s in mix.inputs}
sock["A_Color"].default_value = (0.30, 0.30, 0.30, 1)      # ambient seen by the model
sock["B_Color"].default_value = (0.86, 0.86, 0.86, 1)      # background seen by the camera
nt.links.new(lp.outputs["Is Camera Ray"], sock["Factor_Float"])
nt.links.new(next(s for s in mix.outputs if s.identifier == "Result_Color"), bg.inputs["Color"])
bg.inputs["Strength"].default_value = 1.0
nt.links.new(bg.outputs["Background"], outn.inputs["Surface"])

floor_z = amin.z
centre = Vector((0.0, (amin.y + amax.y) / 2, (amin.z + amax.z) / 2))
backdrop_mat = bpy.data.materials.new("backdrop_grey")
backdrop_mat.use_nodes = True
bb = next(n for n in backdrop_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
bb.inputs["Base Color"].default_value = (0.62, 0.62, 0.62, 1)
bb.inputs["Roughness"].default_value = 0.9
bb.inputs["Specular IOR Level"].default_value = 0.2


def add_plane(name: str, size: float, location, rotation=(0, 0, 0)):
    mesh = bpy.data.meshes.new(name)
    h = size / 2
    mesh.from_pydata([(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0)], [], [(0, 1, 2, 3)])
    o = bpy.data.objects.new(name, mesh)
    o.location, o.rotation_euler = location, rotation
    o.data.materials.append(backdrop_mat)
    col_stage.objects.link(o)
    return o


floor = add_plane("backdrop_floor", 6000, (0, 0, floor_z))
wall = add_plane("backdrop_wall", 6000, (0, amax.y + 450, floor_z), (math.radians(90), 0, 0))
STAGE = [floor, wall]


def add_area(name: str, pos: Vector, target: Vector, size: float, power: float):
    light = bpy.data.lights.new(name, "AREA")
    light.shape = "SQUARE"
    light.size = size
    light.energy = power
    o = bpy.data.objects.new(name, light)
    o.location = pos
    o.rotation_euler = (target - pos).to_track_quat("-Z", "Y").to_euler()
    col_stage.objects.link(o)
    return o


# 3-point setup, neutral white. Powers are large because 1 BU = 1 mm (inverse-square in BU).
add_area("key", centre + Vector((320, -420, 520)), centre, 450, 3.0e6)
add_area("fill", centre + Vector((-520, -380, 220)), centre, 600, 1.2e6)
add_area("rim", centre + Vector((-150, 380, 560)), centre, 300, 2.0e6)

# ---------------------------------------------------------------- cameras
PAD = 0.08


def new_camera(name: str, ortho: bool):
    cam = bpy.data.cameras.new(name)
    cam.type = "ORTHO" if ortho else "PERSP"
    cam.lens = 55.0
    cam.sensor_fit = "HORIZONTAL"
    cam.clip_start, cam.clip_end = 1.0, 100000.0
    o = bpy.data.objects.new(name, cam)
    col_cams.objects.link(o)
    return o


def corners(objs):
    return [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]


def fit_ortho(cam, objs, rotation, dist=1500.0):
    cam.rotation_euler = rotation
    rot = cam.rotation_euler.to_matrix()
    right, up, back = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0)), rot @ Vector((0, 0, 1))
    pts = corners(objs)
    xs = [p.dot(right) for p in pts]
    ys = [p.dot(up) for p in pts]
    w, h = max(xs) - min(xs), max(ys) - min(ys)
    aspect = scene.render.resolution_x / scene.render.resolution_y
    cam.data.ortho_scale = max(w, h * aspect) / (1 - 2 * PAD)
    mid = right * (max(xs) + min(xs)) / 2 + up * (max(ys) + min(ys)) / 2
    zs = [p.dot(back) for p in pts]
    cam.location = mid + back * (max(zs) + dist)


def fit_persp(cam, objs, azimuth_deg: float, elevation_deg: float):
    """Viewer at -Y; azimuth turns toward +X (right), elevation lifts the camera."""
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    back = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    cam.rotation_euler = back.to_track_quat("Z", "Y").to_euler()
    rot = cam.rotation_euler.to_matrix()
    right, up = rot @ Vector((1, 0, 0)), rot @ Vector((0, 1, 0))
    tx = (cam.data.sensor_width / 2) / cam.data.lens * (1 - 2 * PAD)
    ty = tx * scene.render.resolution_y / scene.render.resolution_x
    pts = corners(objs)
    target = sum(pts, Vector()) / len(pts)
    for _ in range(4):
        d = 0.0
        for p in pts:
            rel = p - target
            rz = rel.dot(back)
            d = max(d, rz + abs(rel.dot(right)) / tx, rz + abs(rel.dot(up)) / ty)
        # recentre: projected extents at distance d
        xs = [rel.dot(right) / (d - rel.dot(back)) for rel in (p - target for p in pts)]
        ys = [rel.dot(up) / (d - rel.dot(back)) for rel in (p - target for p in pts)]
        target += right * (max(xs) + min(xs)) / 2 * d + up * (max(ys) + min(ys)) / 2 * d
    cam.location = target + back * d


cam_main = new_camera("cam_main", False)
cam_expl = new_camera("cam_exploded", False)
cam_part = new_camera("cam_part", False)
cam_cmp = new_camera("cam_u_comparison", True)
ORTHO_VIEWS = {
    "front": (math.radians(90), 0, 0),
    "back": (math.radians(90), 0, math.radians(180)),
    "left": (math.radians(90), 0, math.radians(-90)),
    "right": (math.radians(90), 0, math.radians(90)),
    "top": (0, 0, 0),
    "bottom": (0, math.radians(180), 0),
}
cam_ortho = {v: new_camera(f"cam_ortho_{v}", True) for v in ORTHO_VIEWS}

# ---------------------------------------------------------------- render settings
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_adaptive_sampling = False
scene.cycles.use_denoising = True
scene.cycles.denoiser = "OPENIMAGEDENOISE"
scene.cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"
scene.cycles.max_bounces = 6
scene.cycles.diffuse_bounces = 3
scene.cycles.glossy_bounces = 3
scene.cycles.transmission_bounces = 0
scene.cycles.caustics_reflective = False
scene.cycles.caustics_refractive = False
scene.render.use_persistent_data = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGB"
scene.render.film_transparent = False
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
scene.render.resolution_percentage = 40 if args.quick else 100

TIMES: list[tuple[str, int, int, int, float]] = []
ALL_PARTS = list(PART.values())


def render(filename: str, cam, res: tuple[int, int], samples: int, visible, stage: bool):
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.cycles.samples = 8 if args.quick else samples
    for o in ALL_PARTS:
        o.hide_render = o not in visible
    for o in STAGE:
        o.hide_render = not stage
    path = os.path.join(OUT, filename)
    scene.render.filepath = path
    t = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t
    TIMES.append((filename, res[0], res[1], scene.cycles.samples, dt))
    log(f"rendered {filename} {res[0]}x{res[1]} @ {scene.cycles.samples} spp in {dt:.1f}s")


HERO_AZ, HERO_EL = 52.0, 20.0

# 1. hero three-quarter view
scene.render.resolution_x, scene.render.resolution_y = 1600, 1200
fit_persp(cam_main, ALL_PARTS, HERO_AZ, HERO_EL)
if "main" in ONLY:
    render("main_3q.png", cam_main, (1600, 1200), 128, ALL_PARTS, stage=True)

# 2. orthographic documentation views
scene.render.resolution_x, scene.render.resolution_y = 1280, 960
for view, rot in ORTHO_VIEWS.items():
    fit_ortho(cam_ortho[view], ALL_PARTS, rot)
    if "ortho" in ONLY:
        render(f"ortho_{view}.png", cam_ortho[view], (1280, 960), 64, ALL_PARTS, stage=False)

# 3. exploded view (tiles follow the nucleo and then move 35 mm along their outward normal)
EXPLODE = {"nucleo": Vector((0, 0, 40)), "soporte": Vector((0, 0, 20))}
for name, M in TILE_FRAME.items():
    EXPLODE[name] = EXPLODE["nucleo"] + (M.to_3x3() @ Vector((0, 0, 1))).normalized() * 35
for name, d in EXPLODE.items():
    PART[name].location += d
bpy.context.view_layer.update()          # refresh matrix_world before framing
scene.render.resolution_x, scene.render.resolution_y = 1600, 1200
fit_persp(cam_expl, ALL_PARTS, HERO_AZ, HERO_EL)
if "exploded" in ONLY:
    render("exploded.png", cam_expl, (1600, 1200), 64, ALL_PARTS, stage=True)
for name, d in EXPLODE.items():
    PART[name].location -= d
bpy.context.view_layer.update()

# 4. individual parts
scene.render.resolution_x, scene.render.resolution_y = 1024, 768
if "parts" in ONLY:
    for name, o in PART.items():
        fit_persp(cam_part, [o], 35.0 if name == "base" else HERO_AZ, 22.0)
        render(f"part_{name}.png", cam_part, (1024, 768), 64, [o], stage=True)
fit_persp(cam_part, ALL_PARTS, HERO_AZ, 22.0)

# 5. U comparison: the three tiles brought back to the master tile frame, ortho from +Z
label_mat = bpy.data.materials.new("label_black")
label_mat.use_nodes = True
next(n for n in label_mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = colours["black"]
cmp_objs = []
pitch = S + 20
order = ["cyan", "blue", "purple"]
for i, cname in enumerate(order):
    src = next(o for n, o in PART.items() if n.startswith("u_tile") and n.endswith(cname))
    dup = bpy.data.objects.new(f"cmp_{cname}", src.data)
    dup.matrix_world = Matrix.Translation(((i - 1) * pitch, 0, 0)) @ TILE_FRAME[src.name].inverted() @ src.matrix_world
    col_cmp.objects.link(dup)
    txt = bpy.data.curves.new(f"label_{cname}", "FONT")
    txt.body = cname
    txt.size = 9.0
    txt.align_x = "CENTER"
    txt.materials.append(label_mat)
    to = bpy.data.objects.new(f"label_{cname}", txt)
    to.location = ((i - 1) * pitch, -H / 2 - 16, 0)
    col_cmp.objects.link(to)
    cmp_objs += [dup, to]
cam_cmp.rotation_euler = (0, 0, 0)
scene.render.resolution_x, scene.render.resolution_y = 1600, 800
fit_ortho(cam_cmp, cmp_objs, (0, 0, 0))
if "compare" in ONLY:
    for o in cmp_objs:
        o.hide_render = False
    render("u_comparison.png", cam_cmp, (1600, 800), 64, [], stage=False)
col_cmp.hide_render = True
col_cmp.hide_viewport = True
for o in ALL_PARTS:
    o.hide_render = False
for o in STAGE:
    o.hide_render = False

# ---------------------------------------------------------------- report + save
print("\nRENDER_TIMES")
print("| file | size | samples | seconds |")
print("|---|---|---|---|")
for fn, w, h, s, dt in TIMES:
    print(f"| {fn} | {w}x{h} | {s} | {dt:.1f} |")
json.dump([{"file": fn, "width": w, "height": h, "samples": s, "seconds": round(dt, 1)} for fn, w, h, s, dt in TIMES],
          open(os.path.join(OUT, "render_times.json"), "w"), indent=1)
if not args.no_blend:
    scene.camera = cam_main
    scene.render.resolution_x, scene.render.resolution_y = 1600, 1200
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(args.blend), compress=True)
    log("saved", args.blend)
