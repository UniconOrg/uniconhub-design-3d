# Diagnóstico de hardware y entorno

Fecha: 2026-10-15. Todo lo medido aquí se midió en **esta máquina**; nada se evaluó en un servidor remoto.

## Equipo

| Aspecto | Valor | Cómo se obtuvo |
|---|---|---|
| Equipo físico | Acer Swift SFG14-72, Windows 11 Home 10.0.26200 | `Get-CimInstance Win32_ComputerSystem/Win32_OperatingSystem` desde WSL |
| CPU | Intel Core Ultra 7 155H, 9 núcleos / 18 hilos expuestos a WSL, x86_64, AVX2 | `lscpu` |
| RAM física del host | 16.8 GB (15.7 GiB) | `Win32_ComputerSystem.TotalPhysicalMemory` |
| RAM asignada a WSL | **9.7 GiB** (`.wslconfig`: `memory=10GB`, `swap=8GB`, `processors=18`) | `free -h`, `/mnt/c/Users/troni/.wslconfig` |
| GPU | Intel Arc Graphics **integrada** (Meteor Lake). WMI reporta 1 GB de `AdapterRAM`: es memoria compartida, **no VRAM dedicada** | `Win32_VideoController` |
| GPU dentro de WSL | `/dev/dxg` y `libd3d12.so` presentes (WSLg), pero **no hay `/dev/dri`** ni `glxinfo`. Blender reporta `MESA: ZINK failed to choose pdev` y cae a GL por software | `ls /dev/dri`, salida de Blender |
| Disco | WSL `/`: 858 GB libres de 1 TB. `C:`: 653 GB libres de 952 GB | `df -h` |
| Entorno | **WSL2** (kernel 6.6.87.2-microsoft-standard), Ubuntu 24.04.4 LTS, glibc 2.39, systemd activo | `uname -a`, `/etc/os-release`, `ldd --version` |
| Permisos | Usuario `ronihdzz` sin sudo sin contraseña (`sudo -n` falla). Todo lo instalado aquí es **portable o en entornos aislados**, sin tocar el sistema | `sudo -n true` |

### Herramientas preexistentes

`python3 3.12.3`, `uv 0.10.6`, `bun 1.3.10`, `node 24.11.0`, `docker 29.1.3`, `gh 2.45.0`, `git 2.43.0`. **No** había Blender, PrusaSlicer, OrcaSlicer, Bambu Studio, `pdftotext`, Pillow ni FUSE (`libfuse.so.2` ausente → los AppImage no corren sin extraer).

## Requisitos oficiales consultados

- **Blender 5.2 LTS** (`blender.org/download/requirements`, 2026-10-15): mínimo 4 núcleos SSE4.2, 8 GB RAM, GPU con 2 GB VRAM y OpenGL 4.3 / Vulkan 1.3; Linux con glibc ≥ 2.28. Este equipo cumple CPU/RAM/glibc; **no cumple la GPU** desde WSL. Blender 5.2 es la LTS vigente (lista oficial de LTS: 4.5, 5.2).
- **cadgen 0.7.21** (text-to-cad): Python 3.13 gestionado por `uv`; build123d 0.11 / OCP; Chromium headless de Playwright para los snapshots.
- **PrusaSlicer 2.9.6** (release estable "Latest" en GitHub, 2026-06-25): el release **no publica binario Linux** (solo `setup.exe`, `.dmg`, `.zip` portable de Windows). El último AppImage publicado es 2.8.1 (2024-09).

## Instalación realizada (sin cambios de sistema)

| Herramienta | Versión | Dónde | Cómo |
|---|---|---|---|
| cadgen (text-to-cad) | 0.7.21, Python 3.13.12 | caché de `uv` (`~/.cache/uv/archive-v0/…`) | `uvx --no-config --managed-python --python 3.13 --from cadgen==0.7.21 …` (mismo comando que fija `skills/cad/SKILL.md`; `cadgen doctor` confirma `pin OK`) |
| Telemetría cadgen | **apagada** | `~/.local/state/cadgen/settings.json` + variables | `cadgen telemetry off` y `DO_NOT_TRACK=1 CADGEN_TELEMETRY=0 CADGEN_UPDATE_CHECK=0` (ver `scripts/env.sh`) |
| Chromium headless (snapshots) | descargado por Playwright en el primer `cadgen step snapshot` | caché de Playwright | automático; primer snapshot 31 s, siguientes ~3 s |
| Blender | **5.2.2 LTS** (build 2026-09-15), tarball oficial `linux-x64` | `tools/blender-5.2.2-linux-x64/` (1.2 GB, git-ignored) | `curl` + verificación `sha256` contra `blender-5.2.2.sha256` oficial: `84098912…6a168` ✔ |
| PrusaSlicer | **2.9.6** portable Windows (`PrusaSlicer-2.9.6.zip`, 101 MB) | `C:\Users\troni\tools\PrusaSlicer-2.9.6\` (carpeta de usuario, sin instalador ni registro) | `gh release download version_2.9.6`; se invoca `prusa-slicer-console.exe` desde WSL por interoperabilidad. Acepta rutas `\\wsl.localhost\…` |
| DfAM tool (text-to-cad `dfam-check`) | trimesh + rtree + scipy + networkx + lxml | `tools/.venv-dfam/` | `uv venv` + `uv pip install -r skills/dfam-check/requirements.txt` |
| Utilidades de referencias | Pillow 12.3, PyMuPDF 1.28.2, NumPy 2.5.4 | `tools/.venv-tools/` | `uv venv` + `uv pip install` |

Decisión sobre PrusaSlicer: se eligió la 2.9.6 portable de Windows en vez del AppImage 2.8.1 porque es la estable vigente, no requiere FUSE ni sudo, y el usuario puede abrir la misma versión con interfaz gráfica en Windows para inspeccionar capas. Es la única pieza que vive fuera del repo (`C:\Users\troni\tools`).

## Pruebas acotadas por etapa

Todas las pruebas usan un solo sólido pequeño (caja 20×20×10 mm con redondeo r=2), en serie, sin procesos pesados en paralelo.

| Etapa | Prueba | Duración | Memoria pico | Resultado |
|---|---|---|---|---|
| CAD (cadgen) | `tests/smoke/smoke_box.py` → STEP + STL | 11.9 s total (1.07 s de build; el resto arranque del daemon) | 75 MB | ✔ `smoke_box.step` 65 KB, `smoke_box.stl` 142 KB |
| CAD (snapshot) | `cadgen step snapshot` 1600×1200 | 31.1 s (incluye descarga de Chromium) | 211 MB | ✔ PNG revisado visualmente |
| CAD (exports) | `cadgen glb build`, `cadgen 3mf build` | < 2 s c/u | — | ✔ GLB 53 KB, 3MF 248 KB |
| DfAM | `dfam_tool.py measure smoke_box.stl --angle-limit 45` | < 5 s | — | ✔ watertight, bbox 20×20×10 mm, unidades mm |
| Blender Cycles **CPU** | cubo + sol, 320×240, 16 muestras | **0.92 s** | 2.1 GB (proceso Blender completo) | ✔ |
| Blender EEVEE | igual, 8 muestras | **13.7 s** (GL por software, avisos EGL/ZINK) | — | ✔ funciona pero lento: usar solo si hace falta |
| Blender Workbench | igual | 0.48 s | — | ✔ |
| Laminado | `prusa-slicer-console.exe --load … --export-gcode` | **0.6–1.0 s** | — | ✔ G-code ASCII; 2.14 g, 6 m 54 s estimados con perfil MK4S |

Script y resultados: `tests/smoke/` (los `out/` están git-ignored; se regeneran con los comandos del README).

## Clasificación

| Etapa | Estado | Ajustes |
|---|---|---|
| CAD paramétrico (text-to-cad / cadgen) | **VIABLE** | ninguno |
| Validaciones (cadgen + dfam_tool) | **VIABLE** | ninguno |
| Presentación en Blender | **VIABLE CON AJUSTES** | Motor **Cycles CPU** (no hay GPU usable desde WSL). Empezar en 1280×960 y 64–128 muestras con denoiser OpenImageDenoise (CPU); subir solo si el tiempo lo permite. EEVEE queda como alternativa lenta; no usar GPU compute. Mantener un render a la vez: el proceso ocupa ~2 GB y WSL tiene 9.7 GB |
| Laminado (PrusaSlicer) | **VIABLE** | CLI desde WSL vía exe de Windows. La **inspección visual de capas** requiere abrir el proyecto en la GUI de Windows (`prusa-slicer.exe`), que el usuario puede hacer; desde WSL solo se registran salidas de la CLI |
| Impresión física | **NO APLICA** | no se envía nada a ninguna impresora |

## Limitaciones a tener presentes

- La RAM útil es la de WSL (9.7 GiB), no los 16 GB del host. Blender + cadgen daemon + Chromium caben, pero no conviene lanzarlos simultáneamente con escenas grandes.
- Sin GPU en WSL: cualquier render "exigente" se hará por CPU y se medirá antes de subir calidad. No se promete que CPU resuelva escenas pesadas.
- `cadgen` corre el Python de los modelos sin sandbox y con los permisos del usuario (ver auditoría previa). Solo se ejecutan modelos escritos en este repo.
- PrusaSlicer 2.9.6 corre en Windows: las rutas se convierten con `wslpath -w`; las salidas de G-code binario (`binary_gcode=1` en perfiles MK4S) se fuerzan a ASCII con `--set binary_gcode=0` para poder leerlas.
