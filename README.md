# uniconhub-design-3d

Figura 3D imprimible del **símbolo cúbico de UniconHub**: tres U idénticas sobre un
núcleo oscuro, presentadas inclinadas sobre una base. Flujo:

```
text-to-cad (cadgen) → CAD paramétrico → validaciones → Blender → PrusaSlicer
```

Todo deriva de un solo modelo CAD en `src/`. Nada aquí se envía a una impresora.

## Estructura

| Carpeta | Contenido |
|---|---|
| `references/original/` | Material de entrada tal cual se recibió (intacto). |
| `references/derived/` | Hoja de contacto, vectores extraídos de los `.ai`, análisis de la U. |
| `config/` | Parámetros (dimensiones, holguras, colores) que alimentan el CAD. |
| `src/` | Modelos cadgen/build123d (una U maestra, núcleo, soporte, base, ensamble, probeta). |
| `cad/` | Salidas CAD: `STEP/`, `STL/`, `3MF/`, `GLB/`, snapshots de revisión. |
| `blender/` | Script de escena, `.blend` generado. |
| `renders/` | Imágenes generadas por Blender. |
| `slicer/` | Perfiles aplanados, proyectos 3MF, estudio de laminado (`NO_USAR_EN_IMPRESORA/` para G-code exploratorio). |
| `reports/` | `hardware.md`, `referencias.md`, `validacion.md`, `fabricacion.md`, `manifest.json`. |
| `tests/` | Pruebas de humo de cada etapa y comprobaciones geométricas. |
| `scripts/` | Utilidades: `env.sh`, análisis de referencias, Blender headless, laminado. |
| `tools/` | Instalaciones portables y venvs (git-ignored). |

## Entorno

Ver `reports/hardware.md`. Versiones fijadas: **cadgen 0.7.21** (text-to-cad), **Blender 5.2.2 LTS**,
**PrusaSlicer 2.9.6**. Antes de cualquier comando:

```bash
source scripts/env.sh        # telemetría de cadgen apagada + rutas de herramientas
```

### Reproducir la instalación

```bash
# cadgen (se descarga a la caché de uv la primera vez)
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 cadgen telemetry off
uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 cadgen doctor ../text-to-cad/skills/cad

# venvs auxiliares
uv venv --python 3.12 tools/.venv-tools && uv pip install --python tools/.venv-tools/bin/python pillow pymupdf numpy
uv venv --python 3.12 tools/.venv-dfam  && uv pip install --python tools/.venv-dfam/bin/python -r ../text-to-cad/skills/dfam-check/requirements.txt

# Blender 5.2.2 LTS portable (verificar sha256 contra blender-5.2.2.sha256 oficial)
curl -L -o /tmp/b.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.2-linux-x64.tar.xz
tar -xJf /tmp/b.tar.xz -C tools/

# PrusaSlicer 2.9.6 portable en C:\Users\troni\tools (zip oficial del release de GitHub)
gh release download version_2.9.6 -R prusa3d/PrusaSlicer -p 'PrusaSlicer-2.9.6.zip' -D /mnt/c/Users/troni/tools
```

### Pruebas de humo (comandos probados)

```bash
source scripts/env.sh
cadpy tests/smoke/smoke_box.py                                   # CAD → STEP + STL
cadgen step snapshot tests/smoke/out/smoke_box.step tests/smoke/out/smoke_box.png
"$PY_DFAM" -I "$DFAM_TOOL" measure tests/smoke/out/smoke_box.stl --angle-limit 45
"$BLENDER" -b --python tests/smoke/blender/smoke_render.py -- tests/smoke/blender/out
"$PY_TOOLS" -I scripts/slicer/resolve_profile.py "$PRUSA_BUNDLE" slicer/profiles/mk4s-0.4-pla-0.20structural.ini \
    --print "0.20mm STRUCTURAL @MK4S 0.4" --filament "Prusament PLA @MK4S" \
    --printer "Original Prusa MK4S 0.4 nozzle" --set binary_gcode=0 --set support_material=0
"$PRUSA_CLI" --load "$(wpath slicer/profiles/mk4s-0.4-pla-0.20structural.ini)" \
    --export-gcode -o "$(wpath tests/smoke/slicer)/smoke_box.gcode" "$(wpath tests/smoke/out/smoke_box.stl)"
```

## Referencias

Análisis de referencias (`scripts/refs/`): colores exactos del logo, extracción de vectores
de los `.ai` y hoja de contacto en `references/derived/`. Conclusiones en `reports/referencias.md`.
