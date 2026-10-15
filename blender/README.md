# Etapa de presentación en Blender

Renders del trofeo a partir **exclusivamente** de `cad/GLB/trofeo.glb` (exportado por
cadgen desde `src/trofeo.py`). Aquí no se modela ni se altera geometría: Blender solo
importa, clasifica piezas, asigna materiales, ilumina y renderiza.

## Reconstruir todo

Desde la raíz del repo, con un solo proceso de Blender a la vez (Cycles **CPU**, sin GPU):

```bash
tools/blender-5.2.2-linux-x64/blender -b --python blender/scene.py -- --out renders
```

Produce los 15 PNG de `renders/`, `renders/render_times.json` y guarda la escena real en
`blender/trofeo.blend`. Opciones útiles:

| Opción | Efecto |
|---|---|
| `--quick` | 40 % de resolución y 8 muestras (solo para revisar encuadres; ~20 s en total) |
| `--only main,ortho,exploded,parts,compare` | subconjunto de renders |
| `--no-blend` | no sobrescribe `trofeo.blend` |
| `--glb`, `--params`, `--blend` | rutas alternativas (por defecto las del repo) |

Blender 5.2.2 LTS portable en `tools/` (ver `reports/hardware.md`).

## Qué hace `scene.py`

1. Escena vacía con unidades en **milímetros** (`METRIC`, `scale_length = 0.001`,
   `MILLIMETERS`): 1 unidad de Blender = 1 mm.
2. Importa el GLB. Como el glTF declara metros y la escena ya está en mm, el importador
   entrega directamente mm (el script comprueba el ancho de la base contra `params.json`
   y aplicaría un factor ×10ⁿ si hiciera falta; en esta corrida el factor fue **×1**).
3. El GLB **no conserva las etiquetas** de las piezas (todos los nodos se llaman `trofeo`)
   y cadgen agrupa los sólidos por color: las tres piezas negras llegan como una sola malla.
   El script suelda vértices coincidentes (distancia 1e-4 mm, no cambia la forma), separa
   por islas conectadas y clasifica por altura: `base` < `soporte` < `nucleo`. Las tres U se
   identifican por el color de su material (cian → `top`, azul → `front`, morado → `right`).
4. Materiales: se conservan los del GLB (sus colores coinciden con `config/params.json`:
   #21ABFF, #1E39FF, #C34EFF, #1C1C1E) y se ajustan a aspecto PLA mate: Principled BSDF,
   roughness 0.5, metallic 0, sin coat. Sombreado suave solo entre caras con menos de 30°
   (cilindros de pernos/agujeros); aristas y chaflanes quedan nítidos.
5. Marcos de las U: se reconstruyen desde `params.json` (yaw 32°, pitch 22°, orientación
   por cara) igual que `src/lib/frames.py`, y se **verifican contra la geometría**: en el
   marco local cada U debe medir 70 × 68.5 mm, de −6 (pernos) a +12 mm (cara vista), con la
   ranura abriendo hacia +v. Si falla, el script aborta.
6. Escenario: suelo y pared gris neutro (solo en vistas en perspectiva), mundo gris claro
   para la cámara, 3 luces de área (key 450 mm / 3.0e6 W, fill 600 mm / 1.2e6 W, rim
   300 mm / 2.0e6 W; potencias altas porque la escena está en mm). Sin trucos que oculten
   juntas ni aristas.
7. Cámaras: perspectiva 55 mm (héroe: 52° a la derecha del frente, 20° de elevación) y
   ortográficas con 8 % de margen, encuadradas automáticamente desde las cajas envolventes.
8. Vista explosionada: el `nucleo` sube 40 mm, el `soporte` 20 mm, cada U acompaña al
   núcleo (+40 mm) y se aleja 35 mm más a lo largo de su normal saliente; la base no se mueve.
   Es una transformación temporal: el `.blend` queda en pose de exhibición.
9. `u_comparison`: duplicados de las tres U llevados al marco de la pieza maestra
   (inversa de su matriz de colocación), en fila cian / azul / morado bajo cámara ortográfica
   desde +Z, con etiquetas de texto. La colección `u_comparison` queda oculta en el `.blend`.

## Medidas tras la importación (mm, corrida 2026-10-15 con el GLB de las 11:47)

| Pieza | Vértices | Caja envolvente (min → max) | Tamaño |
|---|---|---|---|
| base | 10785 | (−75.0, −39.6, −22.0) → (75.0, 39.0, 6.0) | 150.0 × 78.6 × 28.0 (cuerpo 150 × 78 × 22 + relieve frontal 0.6 + pernos 6) |
| soporte | 532 | (−46.1, −32.9, 0.0) → (31.1, 54.6, 39.4) | 77.2 × 87.5 × 39.4 |
| nucleo | 520 | (−57.1, −61.6, 10.4) → (47.6, 64.0, 120.1) | 104.7 × 125.6 × 109.7 |
| u_tile_front_blue | 1982 | (−14.3, −67.0, 16.3) → (50.9, 0.7, 91.6) | 65.2 × 67.7 × 75.3 |
| u_tile_top_cyan | 1982 | (−51.6, −60.8, 82.9) → (34.8, 30.4, 128.8) | 86.4 × 91.2 × 45.9 |
| u_tile_right_purple | 1982 | (8.9, −19.9, 36.5) → (55.7, 64.9, 117.4) | 46.7 × 84.8 × 80.8 |
| **conjunto** | | (−75.0, −67.0, −22.0) → (75.0, 64.9, 128.8) | **150.0 × 131.9 × 150.8** |

Las tres U miden exactamente 70 × 68.5 × 18 mm en su marco local (una sola pieza, tres
colocaciones). Si el GLB se regenera, estas cifras se vuelven a imprimir en la consola.

## Ajustes de render

Cycles CPU, OpenImageDenoise (albedo + normal), muestreo adaptativo **desactivado** (las
muestras son reales), 6 rebotes máx. (3 difusos, 3 brillantes), sin cáusticas, datos
persistentes entre renders, gestión de color *Standard* (colores de marca sin remapear),
PNG RGB 8 bit.

## Tiempos medidos (Intel Core Ultra 7 155H, 18 hilos en WSL2, sin GPU)

| Archivo | Tamaño | Muestras | Segundos |
|---|---|---|---|
| main_3q.png | 1600×1200 | 128 | 106.3 |
| ortho_front.png | 1280×960 | 64 | 17.5 |
| ortho_back.png | 1280×960 | 64 | 20.6 |
| ortho_left.png | 1280×960 | 64 | 19.3 |
| ortho_right.png | 1280×960 | 64 | 21.3 |
| ortho_top.png | 1280×960 | 64 | 26.6 |
| ortho_bottom.png | 1280×960 | 64 | 15.2 |
| exploded.png | 1600×1200 | 64 | 91.9 |
| part_base.png | 1024×768 | 64 | 26.7 |
| part_soporte.png | 1024×768 | 64 | 22.2 |
| part_nucleo.png | 1024×768 | 64 | 25.1 |
| part_u_tile_front_blue.png | 1024×768 | 64 | 32.4 |
| part_u_tile_top_cyan.png | 1024×768 | 64 | 30.0 |
| part_u_tile_right_purple.png | 1024×768 | 64 | 22.7 |
| u_comparison.png | 1600×800 | 64 | 16.3 |

Total ≈ 8.3 min de render (≈ 9 min de proceso con importación y guardado). Ningún render
superó los 3 minutos, así que no se redujeron muestras. Memoria del proceso ≈ 2 GB.

## V2 — preset `premium` y variantes (corrida 2026-10-15, GLB de las 12:26–12:32)

`scene.py` acepta ahora `--preset premium`, `--glb RUTA` y `--variant NOMBRE` (fusiona
`config/v2/<nombre>.json` sobre `config/params.json` con *deep merge*; sin `--variant` se
usa V1). El preset `default` y sus 15 PNG no cambian.

Lo que hace el preset `premium` (solo iluminación, materiales y cámara; la geometría del
GLB no se toca ni se tapa):

- **Set de estudio**: key suave grande (560 mm, 5.0e6 W, ligeramente cálida) delante-arriba-
  izquierda; rim/contraluz frío (240 mm, 4.5e6 W) detrás del hombro izquierdo; fill ancho
  (900 mm, 0.8e6 W) del lado de la cámara; tira baja de 60 × 520 mm que rasa el rótulo de la
  base desde la derecha; y un foco de 320 mm (spread 50°) que forma un charco de luz en el
  suelo detrás del trofeo para separar la base negra del suelo.
- **Mundo procedural** (sin archivos externos): la dirección del rayo alimenta dos rampas:
  una que ve el modelo (suelo oscuro, horizonte gris, techo claro → reflejos graduados en el
  plástico satinado) y otra que ve la cámara. En las ortográficas la cámara ve gris neutro.
- **Suelo** gris oscuro brillante (albedo 0.022, roughness 0.32): reflejos suaves y sombras
  de contacto. Sin pared.
- **Materiales PLA satinado**: U roughness 0.42, negro 0.34 (un poco más brillante para que
  el relieve del rótulo atrape la luz), specular 0.5, coat 0.1 / coat roughness 0.15.
- **Cámara héroe** 55 mm, tres cuartos desde el frente-derecha (azimut 38°, elevación 21°),
  margen 10 %, profundidad de campo ligera con el foco en la cara frontal del cubo. Cycles
  ignora `scale_length` al dimensionar el diafragma, así que un f/5.6 fotográfico en esta
  escena en mm se obtiene con `aperture_fstop = 5.6/1000` (comprobado: con 4.0 real no hay
  desenfoque alguno). `--fstop` cambia el f fotográfico.
- **Gestión de color** Filmic + *Medium High Contrast*, exposición +0.25 (AgX apagaba el
  cian y el morado de marca; se probó y se descartó; `--view AgX --look Punchy` lo recupera).
- 1920 × 1440, OIDN (albedo + normal), 8 rebotes (4 brillantes).

Importación por variante (el GLB trae los colores V2 #0F8AD0 / #1020C0 / #9818B8 / #141416
y coinciden con el overlay; las tres U miden 71 × 69.4 (robusta/intermedia) o 70 × 68.5 mm
(minimal) × 10 / 8 / 6 mm en su marco local y pasan la verificación de marco y ranura):

| Variante | Piezas negras | Caja envolvente del conjunto (mm) | Base (mm) |
|---|---|---|---|
| robusta | base, soporte, nucleo | (−68, −65.1, −18) → (68, 65.3, 127.2) = 136 × 130.3 × 145.2 | 136 × 70 × 18 (+6 pernos) |
| intermedia | base, nucleo (sin soporte: el cubo se hunde en la base) | (−62, −49.6, −16) → (62, 77.4, 98.8) = 124 × 127 × 114.8 | 124 × 82 × 16 |
| minimal | base, nucleo (sin soporte) | (−58, −47.8, −12) → (58, 72.7, 93.8) = 116 × 120.6 × 105.8 | 116 × 78 × 12 |

Con `support.enabled=false` se esperan 2 islas grandes en vez de 3. Las islas menores de
15 mm (p. ej. un resto de 2 vértices del rótulo en minimal; pernos del cajeado o puntos de
las íes en otras exportaciones) no son piezas: se unen a la pieza que tocan (distancia
mínima por BVH).

### Comandos exactos

```bash
B=tools/blender-5.2.2-linux-x64/blender
# prueba rápida de encuadre (40 %, 8 muestras, ~15 s)
$B -b --python blender/scene.py -- --preset premium --glb cad/v2/robusta/trofeo.glb --variant robusta --quick --no-blend --out /tmp/q
# finales (uno a la vez)
$B -b --python blender/scene.py -- --preset premium --glb cad/v2/robusta/trofeo.glb    --variant robusta    --samples 128 --out renders/v2
$B -b --python blender/scene.py -- --preset premium --glb cad/v2/intermedia/trofeo.glb --variant intermedia --samples 128 --out renders/v2
$B -b --python blender/scene.py -- --preset premium --glb cad/v2/minimal/trofeo.glb    --variant minimal    --samples 128 --out renders/v2
$B -b --python blender/scene.py -- --preset premium --samples 128 --only hero --no-blend --out renders/v2   # V1 con el mismo preset
tools/.venv-tools/bin/python blender/comparison_sheet.py --dir renders/v2 --out renders/v2/comparison_sheet.png
```

Cada corrida guarda `blender/trofeo_v2_<variante>.blend` (la de V1 usa `--no-blend` para no
pisar `trofeo.blend`) y `renders/v2/<nombre>_render_times.json`.

### Tiempos (mismo equipo: Core Ultra 7 155H, 18 hilos, WSL2, CPU)

| Archivo | Tamaño | Muestras | Segundos |
|---|---|---|---|
| robusta_hero.png | 1920×1440 | 128 | 233.7 |
| robusta_front.png | 1280×960 | 64 | 31.1 |
| robusta_right.png | 1280×960 | 64 | 26.7 |
| intermedia_hero.png | 1920×1440 | 128 | 226.2 |
| intermedia_front.png | 1280×960 | 64 | 34.1 |
| intermedia_right.png | 1280×960 | 64 | 28.2 |
| minimal_hero.png | 1920×1440 | 128 | 239.6 |
| minimal_front.png | 1280×960 | 64 | 34.4 |
| minimal_right.png | 1280×960 | 64 | 31.2 |
| v1_hero.png | 1920×1440 | 128 | 224.7 |
| comparison_sheet.png (PIL, 1992×1624) | — | — | < 1 |

**Muestras reducidas**: el preset pide 256 muestras por defecto, pero el héroe de robusta a
256 tardó 437.6 s (> 4 min), así que los cuatro héroes se rindieron con `--samples 128`
(≈ 3.8–4 min cada uno, sin ruido visible tras OIDN). Sin `--samples` vuelve a 256.
