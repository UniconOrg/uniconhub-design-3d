"""Blender hardware smoke test: minimal scene, one render per engine, timings.
usage: blender -b --python smoke_render.py -- OUTDIR"""
import bpy, sys, time, json, os
out = sys.argv[sys.argv.index("--") + 1]
os.makedirs(out, exist_ok=True)
res = {}
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y = 320, 240
sc.render.resolution_percentage = 100
bpy.ops.mesh.primitive_cube_add(size=1)
bpy.ops.object.light_add(type="SUN"); bpy.context.object.data.energy = 3
for engine, setup in [("CYCLES", lambda: (setattr(sc.cycles, "samples", 16), setattr(sc.cycles, "device", "CPU"))),
                      ("BLENDER_EEVEE", lambda: setattr(sc.eevee, "taa_render_samples", 8)),
                      ("BLENDER_WORKBENCH", lambda: None)]:
    try:
        sc.render.engine = engine; setup()
        sc.render.filepath = os.path.join(out, f"{engine.lower()}.png")
        t = time.time(); bpy.ops.render.render(write_still=True)
        res[engine] = {"ok": os.path.exists(sc.render.filepath), "seconds": round(time.time() - t, 2)}
    except Exception as e:
        res[engine] = {"ok": False, "error": str(e)[:200]}
res["cpu_threads"] = sc.render.threads
res["blender"] = bpy.app.version_string
res["gpu_backend"] = getattr(bpy.app, "gpu_backend", None) if hasattr(bpy.app, "gpu_backend") else None
print("SMOKE_RESULT " + json.dumps(res))
json.dump(res, open(os.path.join(out, "result.json"), "w"), indent=1)
