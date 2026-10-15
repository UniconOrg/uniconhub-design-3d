# V2 robusta — fabricación

## Estudio preliminar FDM (exploratorio, perfil MK4S/PLA 0.20 STRUCTURAL — NO confirma compatibilidad con el proveedor)

Fecha: 2026-10-15. Mismo método, perfil y script que `reports/fabricacion.md` (V1): PrusaSlicer 2.9.6 CLI,
`Original Prusa MK4S 0.4 nozzle` + `Prusament PLA @MK4S` + `0.20mm STRUCTURAL @MK4S 0.4` (bundle
`config_version 2.4.14`), aplanado en `slicer/profiles/mk4s-0.4-pla-0.20structural.ini`. **Ningún proveedor,
impresora ni material está confirmado.** El G-code vive en `slicer/v2/robusta/NO_USAR_EN_IMPRESORA/`
(git-ignored) y no es para producción.

Comando (desde la raíz, tras `source scripts/env.sh`):

```bash
STL_DIR=cad/v2/robusta/STL OUT_3MF=slicer/v2/robusta/projects OUT_GCODE=slicer/v2/robusta/NO_USAR_EN_IMPRESORA \
LOGS=slicer/v2/robusta/logs STUDY=slicer/v2/robusta/study.json bash scripts/slicer/slice_all.sh
```

### Resultados por pieza (`slicer/v2/robusta/study.json`)

| Pieza | Orientación en cama | Soportes | Tiempo | Gramos | Capas (máx. Z) | Avisos |
|---|---|---|---|---|---|---|
| `u_tile` (×3: cian, azul, morado) | `--rotate-x 180`: cara vista en la lámina, pernos arriba | no | 39m 30s | 18.85 | 80 (16.0) | ninguno |
| `u_tile_x3` (placa con 3) | ídem | no | 1h 57m 37s | 56.45 | 80 | ninguno |
| `nucleo` | como se modeló (cara inferior en cama) | no | 3h 40m 33s | 116.31 | 380 (76.0) | ninguno |
| **`soporte`** (orientación a, elegida) | fondo plano con 2 agujeros en cama, 2 pernos en la cara inclinada | no | 39m 36s | 16.76 | 167 (33.4) | ninguno |
| `soporte_a_sup` | a + soportes automáticos | sí (solo rellena los agujeros) | 40m 4s | 16.84 | — | ninguno |
| `soporte_b_sup` | volteado 180° (cara inclinada abajo) | sí | 59m 44s | 22.27 | — | ninguno |
| `base` | como se modeló: fondo plano, bisel con rótulo a 45°, 2 pernos arriba | no | 1h 42m 33s | 54.37 | 120 (24.0) | ninguno |
| `probeta_encaje` | como se modeló | no | 43m 39s | 14.31 | 120 (24.0) | "Low bed adhesion… consider brim" (pernos sueltos) |

**Totales (perfil supuesto):** trofeo completo (3 U + núcleo + soporte + base) **8 h 01 min, 244 g**
(V1: 9 h 17 min, 287 g). Probeta: 43 min, 14 g.

### Proyectos 3MF

`slicer/v2/robusta/projects/<pieza>.3mf` (geometría + colocación, como exporta la CLI) y
`<pieza>.config.3mf` (misma geometría con la configuración efectiva embebida y verificada re-laminando: mismos
gramos, tiempo ±1 s) para `base`, `nucleo`, `soporte`, `u_tile`, `u_tile_x3`, `probeta_encaje`, `soporte_b_sup`.
La verificación de `soporte_a_sup.config.3mf` falló (variante de estudio con soportes; no es entregable).

### Pendiente de inspección visual (no posible headless)

Vista de capas, costura, primera capa y el relieve del rótulo en el bisel: abrir los `*.config.3mf` en
`C:\Users\troni\tools\PrusaSlicer-2.9.6\PrusaSlicer-2.9.6\prusa-slicer.exe`. Recomendaciones derivadas del
DfAM: brim en el núcleo (redondeos r 3 en la base) y en la probeta.

### Secuencia sugerida

1. Imprimir `probeta_encaje` → elegir la holgura que entre firme → `joints.peg_hole_radial_clearance` → regenerar.
2. U ×3 (una por color; o la placa `u_tile_x3` si es un solo color), núcleo, soporte, base en negro.
3. Montaje: U → núcleo (pernos + cianoacrilato), soporte → núcleo, conjunto → base.
