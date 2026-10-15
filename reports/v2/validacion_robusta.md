# V2 robusta — validación geométrica y DfAM

Fecha: 2026-10-15. Variante elegida por el usuario. Mismo método que `reports/validacion.md` (V1):
`tests/check_geometry.py --variant robusta` → `reports/v2/validation_robusta.json`;
`dfam_tool.py measure` sobre `cad/v2/robusta/STL/*.stl` → `reports/v2/dfam_robusta/*.json`.

## Piezas (calculado)

| Pieza | Archivo | Volumen | Envolvente propia (mm) | Sólido válido / STL estanca |
|---|---|---|---|---|
| U (×3) | `cad/v2/robusta/{STEP,STL,3MF}/u_tile.*` | 41.4 cm³ | 71.0 × 69.44 × 16.0 (10 cuerpo + 6 pernos) | ✔ / ✔ |
| Núcleo | `…/nucleo.*` | 436.4 cm³ | 76 × 76 × 76, aristas r 3 | ✔ / ✔ |
| Soporte | `…/soporte.*` | 47.0 cm³ | 56.4 × 65.8 × 33.5, aristas laterales chaflán 4 | ✔ / ✔ |
| Base | `…/base.*` | 157.8 cm³ | 136 × 70 × 24 (18 + 6 pernos), esquinas r 8, bisel frontal 14 | ✔ / ✔ (re-teselada, ver abajo) |
| Probeta de encaje | `cad/STL/probeta_encaje.stl` (idéntica a V1: mismos pernos y holguras) | 25.8 cm³ | 102 × 24 × 24 | ✔ / ✔ |

**Re-teselado de la base.** El exportador STL de cadgen dejaba 42 aristas abiertas en la cara del bisel (la
cara plana con las ~40 islas del rótulo), con cualquier tolerancia probada; el B-rep es válido. La STL de la
base se genera por eso con `scripts/cad/remesh_stl.py` (exportador de build123d sobre el **mismo STEP**,
deflexión 0.003 mm / 0.2 rad) y se verifica estanca (0 aristas abiertas, 74 734 caras). El paso está en el
README y aplica también a la base de V1 (que presentaba 6 aristas abiertas tras unificar la construcción).

## Congruencia, interferencias, uniones (calculado)

- Tres U = una pieza enlazada tres veces: diferencia simétrica en el marco local **0.000 mm³** en las tres.
- Solape entre los 15 pares de cuerpos en la pose: **0.000 mm³**.
- Separación mínima entre U (marco negro 2.5 mm): cian–azul 4.13, cian–morada 4.64, azul–morada 3.54 mm.
- Pernos asentados (volumen de perno dentro de la pieza receptora = 2 × 73.36 mm³ exactos): U→núcleo ×3,
  soporte→núcleo, base→soporte. Holgura radial 0.15 mm **sin validar físicamente** → imprimir primero la
  probeta (misma que V1).
- Montaje: igual que V1 (U por su normal, soporte por la cara inferior del cubo, conjunto sobre los pernos de
  la base). Sin encajes a contrapelo.

## Estabilidad (estimación, densidad uniforme)

| Magnitud | V2 robusta | V1 (ref.) |
|---|---|---|
| Volumen total | 766 cm³ (~950 g si fuera PLA macizo; ~1/3 con relleno) | 924 cm³ |
| Altura del CM sobre la mesa | 66.5 mm | 63.2 mm |
| Margen CM–borde | −X 67.5 · +X 68.5 · −Y 35.8 · +Y 34.2 mm | 74.5 / 75.5 / 39.4 / 38.7 |
| Ángulo de vuelco | 45.4° / 45.9° / 28.3° / **27.2° (mín.)** | 31.5° mín. |
| CM del grupo cubo+soporte vs huella del soporte | 8.6 mm (huella 2 025 mm²) | 14.2 mm |

La base más corta (70 mm de fondo) cuesta ~4° de vuelco respecto a V1; 27° sigue siendo adecuado para un objeto
de escritorio. Si se quiere más reserva sin cambiar la estética: `base.depth` 76 (≈ 30°) o base con relleno 100 %.

## DfAM (dfam_tool, límite 45°)

| Pieza | Estanca | Pared mín. / p05 | Área < 45° | Lectura |
|---|---|---|---|---|
| u_tile | ✔ | 3.98 / 10.0 | 4 127 mm² (34.8 %) | artefacto de orientación (STL con cara vista arriba); impresa cara-abajo solo queda el chaflán 1 mm a 45° |
| nucleo | ✔ | 13.9 / 76 | 611 mm² (1.8 %) | los redondeos r 3 de las 4 aristas inferiores empiezan tangentes a la cama: primeras capas en voladizo suave. **Usar brim**; o poner `cube.edge_fillet` solo en aristas no inferiores si molesta |
| soporte | ✔ | 3.98 / 13.8 | 29 mm² (0.3 %) | puntas de pernos; paredes a 22° |
| base | ✔ | **0.52** / 9.5 | 18 mm² (0.1 %) | mínimo = astilla del isotipo en el bisel; relieve 1.0 mm. Letras en plano a 45°: sin soporte |

## No comprobado

Igual que V1: holgura real de pernos (probeta), masa y estabilidad reales, aspecto del relieve en el bisel tras
imprimir, equivalencia filamento↔sRGB (tonos oscuros `#0F8AD0 / #1020C0 / #9818B8`), tamaño final (provisional).
