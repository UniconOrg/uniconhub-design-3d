# uniconhub-design-3d

Figura 3D imprimible del **símbolo cúbico de UniconHub**: tres U idénticas sobre un
núcleo negro, presentadas inclinadas sobre una base con el isotipo. Flujo:

```
text-to-cad (cadgen) → CAD paramétrico → validaciones → Blender → PrusaSlicer
```

Todo deriva de un solo modelo CAD en `src/`. Nada aquí se envía a una impresora.

![Trofeo UniconHub — V2 robusta](renders/v2/robusta_hero.png)

Comparativa V1 / V2: `renders/v2/comparison_sheet.png`.

## Estado (2026-10-15)

**Versión elegida: V2 robusta** (`config/v2/robusta.json`, `src/v2/robusta*.py`, salidas en `cad/v2/robusta/`,
informes `reports/v2/validacion_robusta.md` y `reports/v2/fabricacion_robusta.md`). V1 se conserva íntegra;
las variantes intermedia y minimal quedan como ensambles comparables (`reports/v2-variantes.md`).

| Etapa | Estado |
|---|---|
| Hardware / entorno | diagnosticado, 4 etapas viables (`reports/hardware.md`) |
| Referencias y color | seleccionadas y documentadas (`reports/referencias.md`) |
| CAD paramétrico | **validado** geométricamente (`reports/validacion.md`) |
| Blender | escena y renders generados (`blender/`, `renders/`) |
| PrusaSlicer | **estudio preliminar FDM** con perfil MK4S/PLA, no confirmado con proveedor (`reports/fabricacion.md`) |
| Prueba física | **pendiente**: imprimir `cad/STL/probeta_encaje.stl` y fijar la holgura de los pernos |
| Tamaño final | **provisional** (propuesta de ChatGPT), no aprobado |

## Estructura

| Carpeta | Contenido |
|---|---|
| `references/original/` | Material de entrada tal cual se recibió (intacto). |
| `references/derived/` | Hoja de contacto, vectores extraídos de los `.ai`, análisis de la U, isotipo SVG. |
| `config/` | `params.json` (dimensiones, holguras, pose, colores) y `u_letterform.json` (la U canónica). |
| `src/` | Modelos cadgen/build123d: `u_tile.py` (U maestra), `nucleo.py`, `soporte.py`, `base.py`, `probeta_encaje.py`, `trofeo.py` (ensamble); `lib/` compartido. |
| `cad/` | Salidas CAD generadas: `STEP/`, `STL/`, `3MF/`, `GLB/`, `snapshots/` de revisión. |
| `blender/` | `scene.py` (escena reproducible), `trofeo.blend`. |
| `renders/` | Imágenes generadas por Blender (Cycles CPU). |
| `slicer/` | `profiles/` (perfil aplanado), `projects/` (3MF), `NO_USAR_EN_IMPRESORA/` (G-code exploratorio, git-ignored), `logs/`. |
| `reports/` | `hardware.md`, `referencias.md`, `validacion.md`, `fabricacion.md`, `validation.json`, `dfam/`, `manifest.json`. |
| `tests/` | Pruebas de humo de cada etapa y `check_geometry.py`. |
| `scripts/` | `env.sh`, análisis de referencias (`refs/`), laminado (`slicer/`), `manifest.py`. |
| `tools/` | Instalaciones portables, venvs y fuentes (git-ignored salvo `fonts/`). |

## Piezas

Archivos de la **V2 robusta** en `cad/v2/robusta/STL/` (mismos nombres); los de V1 en `cad/STL/`.

| Pieza | Archivo | Color | Cantidad | Impresión |
|---|---|---|---|---|
| U (tile) | `cad/STL/u_tile.stl` | cian / azul / morado | 3 (misma geometría) | cara vista **abajo** (girar 180° en X); pernos arriba |
| Núcleo | `cad/STL/nucleo.stl` | negro | 1 | como está (cara inferior en cama) |
| Soporte inclinado | `cad/STL/soporte.stl` | negro | 1 | como está (base plana en cama) |
| Base | `cad/STL/base.stl` | negro | 1 | como está |
| Probeta de encaje | `cad/STL/probeta_encaje.stl` | cualquiera | 1 | como está; **imprimir primero** |

Uniones: pernos Ø4 × 6 integrados + agujeros con holgura radial 0.15 mm (sin validar) + adhesivo.

## Entorno

Ver `reports/hardware.md`. Versiones fijadas: **cadgen 0.7.21** (text-to-cad), **Blender 5.2.2 LTS**,
**PrusaSlicer 2.9.6**. Antes de cualquier comando:

```bash
source scripts/env.sh        # telemetría de cadgen apagada + rutas de herramientas
export PYTHONPATH="$REPO/src"
```

### Reproducir la instalación

```bash
# cadgen (se descarga a la caché de uv la primera vez)
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 cadgen telemetry off
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 cadgen doctor ../text-to-cad/skills/cad

# venvs auxiliares
uv venv --python 3.12 tools/.venv-tools && uv pip install --python tools/.venv-tools/bin/python pillow pymupdf numpy shapely matplotlib
uv venv --python 3.12 tools/.venv-dfam  && uv pip install --python tools/.venv-dfam/bin/python -r ../text-to-cad/skills/dfam-check/requirements.txt

# Blender 5.2.2 LTS portable (verificar sha256 contra blender-5.2.2.sha256 oficial)
curl -L -o /tmp/b.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.2-linux-x64.tar.xz
tar -xJf /tmp/b.tar.xz -C tools/

# PrusaSlicer 2.9.6 portable en C:\Users\troni\tools (zip oficial del release de GitHub)
gh release download version_2.9.6 -R prusa3d/PrusaSlicer -p 'PrusaSlicer-2.9.6.zip' -D /mnt/c/Users/troni/tools
```

## Reconstruir todo (comandos probados)

```bash
source scripts/env.sh; export PYTHONPATH="$REPO/src"

# 1. CAD: piezas + ensamble (STEP/STL/3MF/GLB). Un modelo sin cambios es un no-op.
for m in u_tile nucleo soporte base probeta_encaje trofeo; do cadpy src/$m.py; done          # V1
for m in robusta_u_tile robusta_nucleo robusta_soporte robusta_base robusta; do cadpy src/v2/$m.py; done   # V2 robusta
cadpy src/v2/intermedia.py; cadpy src/v2/minimal.py                                         # otras variantes (solo ensamble)
# 1b. La STL de la base se re-tesela desde su STEP (el exportador de cadgen deja huecos en la cara del rótulo):
cadpy -I scripts/cad/remesh_stl.py cad/STEP/base.step cad/STL/base.stl --tolerance 3e-3 --angular 0.2
cadpy -I scripts/cad/remesh_stl.py cad/v2/robusta/STEP/base.step cad/v2/robusta/STL/base.stl --tolerance 3e-3 --angular 0.2
cadgen step snapshot --job cad/snapshots/parts.job.json
cadgen step snapshot --job cad/snapshots/trofeo.job.json --display render

# 2. Validación geométrica + DfAM
cadpy -I tests/check_geometry.py                     # → reports/validation.json (V1)
cadpy -I tests/check_geometry.py --variant robusta   # → reports/v2/validation_robusta.json
for p in u_tile nucleo soporte base probeta_encaje; do
  "$PY_DFAM" -I "$DFAM_TOOL" measure cad/STL/$p.stl --angle-limit 45 > reports/dfam/$p.json; done

# 3. Blender (Cycles CPU): escena, .blend y renders
"$BLENDER" -b --python blender/scene.py -- --out renders   # V1, preset default (~8 min); --quick para encuadres
"$BLENDER" -b --python blender/scene.py -- --preset premium --glb cad/v2/robusta/trofeo.glb --variant robusta --samples 128 --out renders/v2

# 4. PrusaSlicer: proyectos 3MF + G-code exploratorio + estudio
bash scripts/slicer/slice_all.sh                     # V1
STL_DIR=cad/v2/robusta/STL OUT_3MF=slicer/v2/robusta/projects OUT_GCODE=slicer/v2/robusta/NO_USAR_EN_IMPRESORA \
LOGS=slicer/v2/robusta/logs STUDY=slicer/v2/robusta/study.json bash scripts/slicer/slice_all.sh   # V2 robusta

# 5. Manifiesto de trazabilidad
"$PY_TOOLS" -I scripts/manifest.py                   # → reports/manifest.json
```

Cambiar una medida = editar `config/params.json` (o `config/u_letterform.json`) y repetir 1–5. Nunca se
corrige geometría en Blender ni en el laminador.

### Pruebas de humo

```bash
cadpy tests/smoke/smoke_box.py
"$BLENDER" -b --python tests/smoke/blender/smoke_render.py -- tests/smoke/blender/out
"$PY_TOOLS" -I scripts/slicer/resolve_profile.py "$PRUSA_BUNDLE" slicer/profiles/mk4s-0.4-pla-0.20structural.ini \
    --print "0.20mm STRUCTURAL @MK4S 0.4" --filament "Prusament PLA @MK4S" \
    --printer "Original Prusa MK4S 0.4 nozzle" --set binary_gcode=0 --set support_material=0
"$PRUSA_CLI" --load "$(wpath slicer/profiles/mk4s-0.4-pla-0.20structural.ini)" \
    --export-gcode -o "$(wpath tests/smoke/slicer)/smoke_box.gcode" "$(wpath tests/smoke/out/smoke_box.stl)"
```

## Decisiones clave

- **Una sola U** (`config/u_letterform.json`): mediana de las tres U del vector oficial, que **no** son
  congruentes entre sí (IoU 0.73–0.85). Ver `reports/referencias.md`.
- **Colores** del PNG oficial del logo (`#21ABFF`, `#1E39FF`, `#C34EFF`), no del `COLOR UNICON.pdf`, que
  contradice al logo.
- **Pernos** siempre en la pieza que se imprime con esa cara hacia arriba (U cara abajo → pernos arriba;
  base → pernos arriba; soporte → pernos solo en la cara inclinada superior).
- **Estabilidad**: el grupo cubo+soporte se coloca con su centro de masa sobre el centro de la base
  (ángulo de vuelco mínimo 31.5°, densidad uniforme).
- Compartimento oculto, imanes y tapa: **no incluidos** (la propuesta los menciona como opcionales).
- **V2** (tras revisión de diseño): tonos oscuros de la imagen de referencia, U más delgadas, núcleo con aristas
  redondeadas, base compacta con el rótulo en un bisel frontal a 45°, y en dos variantes el cubo hundido en la
  base sin soporte visible. Todo son overlays de parámetros sobre V1.
