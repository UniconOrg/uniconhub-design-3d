# Fabricación

## Estudio preliminar FDM (exploratorio, perfil MK4S/PLA 0.20 STRUCTURAL — NO confirma compatibilidad con el proveedor)

Fecha: 2026-10-15. **Ningún proveedor, impresora, material ni boquilla ha sido confirmado por el
usuario.** Todo lo que sigue es un estudio exploratorio con un perfil *supuesto* y documentado; sirve
para dimensionar tiempos, gramos y problemas de orientación, no para fabricar. El G-code generado vive
en `slicer/NO_USAR_EN_IMPRESORA/` (git-ignored), **no es para producción y no se envía a ninguna
impresora**.

### Perfil supuesto (procedencia)

| Elemento | Valor |
|---|---|
| Laminador | PrusaSlicer **2.9.6**, `prusa-slicer-console.exe` portable de Windows invocado desde WSL (ver `reports/hardware.md`) |
| Bundle de origen | `resources/profiles/PrusaResearch.ini` del propio 2.9.6, `config_version = 2.4.14` |
| Impresora | `Original Prusa MK4S 0.4 nozzle` (cama 250×210 mm) |
| Filamento | `Prusament PLA @MK4S` (densidad 1.24 g/cm³, 225 °C / cama 60 °C) |
| Perfil de impresión | `0.20mm STRUCTURAL @MK4S 0.4` — capa 0.20, 2 perímetros, 5 capas sup. / 4 inf., relleno 15 % grid |
| Aplanado | `scripts/slicer/resolve_profile.py` → `slicer/profiles/mk4s-0.4-pla-0.20structural.ini` (md5 `1d89fc1e…`), con `binary_gcode=0` (G-code ASCII legible) y `support_material=0` |
| Soportes | desactivados en el perfil; solo se activan por línea de comandos en las variantes `*_sup` (`support_material_threshold = 40`, `brim_width = 0`, `skirts = 0`) |

### Geometría de entrada (lo que reportó `--info`)

El CAD se regeneró varias veces durante la sesión; este estudio corresponde a los STL con estos md5
(también guardados en `slicer/study.json` y en cada `slicer/logs/<pieza>.log`). Si `cad/STL/` cambia,
hay que volver a ejecutar el script (avisa si los STL cambian mientras corre).

| STL | md5 | Caja (mm) | Facetas | Manifold | Partes |
|---|---|---|---|---|---|
| `u_tile.stl` | `06995a0d…` | 70.0 × 68.46 × 18.0 (Z −6…12) | 2112 | sí | 1 |
| `nucleo.stl` | `e74b3166…` | 76 × 76 × 76 | 1036 | sí | 1 |
| `soporte.stl` | `b5d9e2c9…` | 77.17 × 87.48 × 39.44 (Z 0…39.44) | 1060 | sí | 1 |
| `base.stl` | `e43646e1…` | 150 × 78.6 × 28 (Z −22…6: base 22 + pernos 6) | 21578 | sí | 1 |
| `probeta_encaje.stl` | `7cd5915d…` | 102 × 24 × 24 | 14140 | sí | 3 (probeta + 2 pernos sueltos) |

Nota: la versión de `soporte.stl` que existía al inicio de la sesión (11:36) tenía 4 pernos hacia −Z
(1596 facetas, Z −6…42.4). Las versiones posteriores —incluida la estudiada— ya llevan **agujeros ciegos
en la cara plana inferior** y los pernos solo en la cara inclinada superior (`src/soporte.py`), es decir,
la alternativa "agujeros + pernos aparte" para la unión con la base ya está adoptada en el CAD.

### Resultados por pieza

Tiempo = `estimated printing time (normal mode)` del encabezado del G-code; gramos = `filament used [g]`;
capas = `max_layer_z / 0.2` (con soportes, el G-code tiene más líneas `;LAYER_CHANGE` porque las capas
de soporte van separadas; ambas cuentas están en `study.json`).

| Pieza | Orientación en cama | Soportes | Tiempo | Gramos | mm fil. | Capas (máx. Z) | Avisos de la CLI |
|---|---|---|---|---|---|---|---|
| `u_tile` (×3 necesarias: cian, azul, morado) | `--rotate-x 180`: cara vista sobre la lámina, pernos Ø4×6 hacia arriba | no | 43m 28s | 20.65 | 6923 | 90 (18.0) | ninguno |
| `u_tile_x3` (placa con 3 copias, `--duplicate 3`) | ídem | no | 2h 9m 38s | 61.83 | 20731 | 90 (18.0) | ninguno |
| `nucleo` | como se modeló, cara inferior en cama; agujeros de las caras verticales se imprimen horizontales | no | 3h 43m 19s | 117.42 | 39371 | 380 (76.0) | ninguno |
| **`soporte`** (orientación **a**, elegida) | como se modeló: fondo plano con 2 agujeros ciegos en cama, 2 pernos en la cara inclinada | **no** | 1h 1m 34s | 28.11 | 9423 | 197 (39.4) | ninguno |
| `soporte_a_sup` (a + soportes automáticos desde cama) | ídem | sí (27 mm de filamento, 16.6 s) | 1h 2m 1s | 28.19 | 9450 | 197 (39.4) | ninguno |
| `soporte_b_sup` (orientación **b**: `--rotate-x 180`, cara inclinada y pernos hacia abajo) | volteado 180° sobre X | sí (3.61 m de filamento, 29 min) | 1h 38m 32s | 39.29 | 13173 | 197 (39.4) | ninguno |
| `base` | como se modeló: fondo plano en cama, relieve 0.6 mm en la pared −Y, 2 pernos arriba | no | 2h 21m 42s | 79.59 | 26684 | 140 (28.0) | ninguno |
| `probeta_encaje` | como se modeló (L + 2 pernos sueltos) | no | 43m 39s | 14.31 | 4798 | 120 (24.0) | `Detected print stability issues: Low bed adhesion. Consider enabling supports. Also consider enabling brim.` |

Observaciones por pieza (solo lo que se vio en las salidas de la CLI y en el G-code):

- **u_tile**: el chaflán de 1.0 mm a 45° de la cara vista queda en las primeras capas como voladizo de
  45°. PrusaSlicer **no emitió ningún aviso** y las estadísticas por tipo de extrusión no contienen
  `Overhangperimeter` para esta pieza (sí `Bridgeinfill`, que en este perfil aparece también en
  piezas sin voladizos por la función "bridge over infill"). Los pernos hacia arriba no necesitan soporte.
- **u_tile_x3**: con 2.9.6, `STL + --duplicate 3 + --export-gcode` produjo un 3MF con 3 instancias pero
  un G-code de **una** sola pieza (mismo tiempo que `u_tile`). Por eso el G-code de la placa se exporta
  desde ese 3MF (`--load` del perfil + 3MF como entrada), y entonces sí contiene las 3 instancias
  (`u_tile.stl (Instance 1..3)`). Como las tres U van en colores distintos, la placa solo sirve de
  estimación de lote de un mismo color; el total del trofeo usa 3 × `u_tile`.
- **nucleo**: sin avisos. `Overhangperimeter` 0.002 m (techos de los agujeros horizontales de las caras
  verticales, Ø4.3 mm, se puentean).
- **soporte**: ver decisión más abajo.
- **base**: el relieve de 0.6 mm (isotipo + "UniconHub" + subtítulo en Roboto Bold) sobre la pared −Y
  no generó avisos; `Overhangperimeter` 0.003 m (6 s). No se puede afirmar desde la CLI cómo se ven las
  letras capa a capa: hay que mirarlas en la GUI.
- **probeta_encaje**: único aviso de estabilidad del estudio (`Low bed adhesion`). El aviso nombra el
  archivo completo; la hipótesis es que lo provocan los dos pernos sueltos Ø4 de pie (huella ~13 mm²),
  no la probeta en L. Para imprimirla de verdad convendría brim (el perfil tiene `brim_width = 0`) —
  no se cambió nada en el perfil para este estudio.

### Decisión de orientación del `soporte`

Se evaluaron las dos orientaciones pedidas, ambas con soportes automáticos solo desde la cama
(`--support-material --support-material-auto --support-material-buildplate-only`), más la (a) sin soportes:

| Variante | Tiempo | Gramos | Filamento de soporte (FEATURE STATS) | Dónde cae el soporte (análisis del G-code) |
|---|---|---|---|---|
| (a) como se modeló, sin soportes | 1h 1m 34s | 28.11 | — | — (sin aviso de estabilidad) |
| (a) + soportes | 1h 2m 1s | 28.19 | 0.022 m + 0.005 m de interfaz (16.6 s) | Z 0.2–6.8 mm, XY 109.4–140.6 × 105.4–108.6: **dentro de los dos agujeros ciegos** de la base (Ø4.3, paso 28 mm, techo a 7 mm) |
| (b) volteado 180° sobre X + soportes | 1h 38m 32s | 39.29 | 3.016 m + 0.590 m de interfaz (29.3 min) | Z 0.2–28.4 mm, XY 83.9–167.3 × 74.6–151.6 (bajo toda la cara inclinada y los pernos) |

**Elegida: (a) como se modeló, sin soportes.** Motivos observados: (b) cuesta +37 min y +11.2 g, casi
todo soporte (3.6 m) bajo la cara inclinada —que además es la cara visible de unión con el núcleo— y
genera 0.196 m de perímetros en voladizo; en (a) el único "voladizo" son los techos de los dos agujeros
ciegos de Ø4.3 mm, que el laminador resuelve como puente (`Bridgeinfill` 5 mm) sin aviso. Activar
soportes en (a) solo mete 27 mm de material **dentro de los agujeros de encaje**, que habría que
extraer y estropearía la holgura: no conviene. Los dos pernos de la cara inclinada apuntan hacia arriba
y no necesitan soporte. (El fondo plano de (a) es también la mayor cara de adhesión.)

### Totales

| Conjunto | Tiempo (modo normal) | Gramos | mm de filamento |
|---|---|---|---|
| **Trofeo** = 3 × `u_tile` + `nucleo` + `soporte` (a, sin soportes) + `base` | **9h 16m 59s** | **287.07 g** | 96 247 |
| Trofeo usando la placa `u_tile_x3` en lugar de 3 tiles sueltos | 9h 16m 13s | 286.95 g | 96 209 |
| **Probeta** `probeta_encaje` (aparte) | **43m 39s** | **14.31 g** | 4 798 |

Son sumas de estimaciones del laminador por pieza (sin cambios de filamento, sin purgas, sin fallos).
A 27.99 €/kg (coste del perfil Prusament) el trofeo ronda 8 € de filamento; dato orientativo.

### Contenido de los 3MF exportados

`--export-3mf` de la CLI 2.9.6, aun con `--load` del perfil, escribe solo:
`[Content_Types].xml`, `_rels/.rels`, `3D/3dmodel.model`, `Metadata/Prusa_Slicer_wipe_tower_information.xml`
y `Metadata/Slic3r_PE_model.config` (nombre del objeto, matriz de colocación, estadísticas de reparación de
malla). **No contiene `Metadata/Slic3r_PE.config`: son 3MF de geometría + colocación, no proyectos con
perfiles.** Abiertos en la GUI usarán los presets que estén seleccionados allí.

Por eso el script genera además `slicer/projects/<pieza>.config.3mf`: el mismo 3MF más
`Metadata/Slic3r_PE.config` tomado del bloque `; prusaslicer_config` del G-code correspondiente (la
configuración *efectiva*, incluidas las banderas de soporte de cada variante). Cada uno se verificó
re-laminándolo por CLI **sin `--load`**: mismo `printer_model = MK4S`, mismos gramos y tiempo igual
±1 s (`slicer/logs/embed_config_3mf.log`). La carga en la GUI no se ha verificado (sin cabeza).

### Comandos exactos

```bash
source scripts/env.sh
scripts/slicer/slice_all.sh          # ~30 s en total; escribe projects/, NO_USAR_EN_IMPRESORA/, logs/, study.json
```

Por pieza, el script ejecuta (rutas convertidas con `wslpath -w`; `P` = perfil aplanado):

```bash
"$PRUSA_CLI" --info "$(wpath cad/STL/<pieza>.stl)"
"$PRUSA_CLI" --load "$(wpath $P)" --center 125,105 --ensure-on-bed --threads 8 [extras] \
    --export-3mf  -o "$(wpath slicer/projects/<pieza>.3mf)"             "$(wpath cad/STL/<pieza>.stl)"
"$PRUSA_CLI" --loglevel 3 --load "$(wpath $P)" --center 125,105 --ensure-on-bed --threads 8 [extras] \
    --export-gcode -o "$(wpath slicer/NO_USAR_EN_IMPRESORA/<pieza>.gcode)" "$(wpath cad/STL/<pieza>.stl)"
```

`[extras]`: `u_tile` → `--rotate-x 180`; `u_tile_x3` → `--rotate-x 180 --duplicate 3` (G-code desde el 3MF);
`soporte_a_sup` → `--support-material --support-material-auto --support-material-buildplate-only`;
`soporte_b_sup` → `--rotate-x 180` + las mismas tres banderas; el resto sin extras. `--loglevel 3` es lo que
hace que la consola muestre los avisos `print warning:` y las `FEATURE STATS` (tiempo y metros por tipo de
extrusión, de donde salen los metros de soporte). Todas las opciones figuran en `--help` / `--help-fff`.
Cada laminado tardó entre 0.8 y 2.0 s de CLI.

### Lo que NO se pudo comprobar sin cabeza

- Inspección visual de capas y vista previa del G-code (voladizos reales del chaflán de la U, legibilidad
  del relieve de la base capa a capa, calidad del puente en los techos de los agujeros).
- Colocación de costuras (seam): solo se ve en la GUI.
- Vista previa de la primera capa y adherencia real (el aviso de la probeta, los pernos de pie).
- Que los `.config.3mf` carguen con sus perfiles en la GUI (solo verificado re-laminando por CLI).
- Ajuste real perno/agujero (eso es lo que mide la probeta, físicamente).

Para inspeccionar capas, abrir `slicer/projects/*.3mf` (o `*.config.3mf`, que llevan el perfil) en la GUI de
PrusaSlicer 2.9.6 en Windows:
`C:\Users\troni\tools\PrusaSlicer-2.9.6\PrusaSlicer-2.9.6\prusa-slicer.exe`. Con los `.3mf` sin perfil hay
que importar antes `slicer\profiles\mk4s-0.4-pla-0.20structural.ini` (File → Import → Import Config).

### Archivos

- `scripts/slicer/slice_all.sh` — script reproducible (opciones documentadas en su cabecera).
- `scripts/slicer/parse_study.py` — parsea logs + G-code + 3MF → `slicer/study.json`.
- `scripts/slicer/embed_config_3mf.py` — genera y verifica los `*.config.3mf`.
- `slicer/projects/<pieza>.3mf` y `<pieza>.config.3mf` — proyectos para la GUI.
- `slicer/logs/<pieza>.log` — salida completa de la CLI (`--info`, comandos, avisos, FEATURE STATS, tiempos).
- `slicer/NO_USAR_EN_IMPRESORA/<pieza>.gcode` — G-code exploratorio, git-ignored, **no imprimir**.
- `slicer/study.json` — todos los números de este informe, por pieza y totales.
