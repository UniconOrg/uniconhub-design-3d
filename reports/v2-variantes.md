# V2 — tres variantes estéticas

Fecha: 2026-10-15. **V1 se conserva intacta** (commit `1757c63`, `config/params.json`, `src/trofeo.py`).
V2 son *overlays* de parámetros (`config/v2/<variante>.json`) sobre V1 con entrypoints propios
(`src/v2/<variante>.py` → `cad/v2/<variante>/trofeo.{step,glb}`). Misma U canónica, misma lógica de
ensamble, mismas comprobaciones (`tests/check_geometry.py --variant <variante>` →
`reports/v2/validation_<variante>.json`). Las tres **pasan** todas las comprobaciones.

## Qué cambia respecto a V1 (respuesta al feedback)

| Observación | Cambio en V2 |
|---|---|
| Base grande y pesada | Bases compactas (136×70×18 / 124×82×16 / 116×78×12 frente a 150×78×22), esquinas verticales redondeadas r 8–10 |
| Cubo negro tosco | Aristas del núcleo redondeadas (r 2.5–4), marco negro más fino (2–2.5 mm) y, en dos variantes, el cubo se **hunde** en la base: desaparece el soporte visible |
| U gruesas | Espesor 12 → 10 / 8 / 6 mm, chaflán visible más fino |
| Integración símbolo–soporte | Robusta: cuello más esbelto (44 mm) con aristas achaflanadas 4 mm. Intermedia/minimal: bolsillo en la base con la forma exacta del cubo (holgura 0.2 mm), sin soporte |
| Texto poco visible | Rótulo movido a un **bisel frontal a 45°** (11–14 mm) que mira al espectador; relieve 1.0 mm (antes 0.6) y Roboto Bold |
| Colores | Tonos oscuros de la imagen de referencia (`references/v2/referencia-tonos-oscuros.png`): cian `#0F8AD0`, azul `#1020C0`, morado `#9818B8`, negro `#141416` |
| Render plano | Preset *premium* en `blender/scene.py` (luz de estudio, suelo reflectante, DOF, AgX) — ver `renders/v2/` |

## Comparativa (calculado sobre la geometría guardada, densidad uniforme)

| | V1 | V2 robusta | V2 intermedia | V2 minimal |
|---|---|---|---|---|
| Carácter | fiel al boceto | fiel/robusta refinada | intermedia | elegante/minimal |
| Soporte | cuello inclinado 56 mm | cuello 44 mm achaflanado | **cubo hundido 14 mm** | **cubo hundido 12 mm** |
| U: espesor / chaflán | 12 / 1.0 | 10 / 1.0 | 8 / 1.0 | 6 / 0.8 |
| Núcleo | 76, aristas vivas | 76, r 3 | 76, r 4 | 74, r 2.5 |
| Marco negro | 3.0 mm | 2.5 | 2.5 | 2.0 |
| Base (mm) | 150 × 78 × 22 | 136 × 70 × 18 | 124 × 82 × 16 | 116 × 78 × 12 |
| Rótulo | cara frontal, 0.6 mm | bisel 14, 1.0 mm | bisel 13, 1.0 mm | bisel 11, 1.0 mm |
| Pose (yaw / pitch) | 32° / 22° | 32° / 22° | 32° / 20° | 30° / 18° |
| Volumen total | 924 cm³ | 766 cm³ | 675 cm³ | 568 cm³ |
| Altura del CM sobre la mesa | 63.2 mm | 66.5 mm | **47.3 mm** | **44.9 mm** |
| Ángulo mínimo de vuelco | 31.5° | **27.2°** | 31.9° | 31.9° |
| Margen CM–borde (mín.) | 38.7 mm (atrás) | 34.2 (atrás) | 29.4 (atrás) | 27.9 (atrás) |
| Separación mínima entre U | 4.2 mm | 3.5 | 3.5 | 2.8 |
| Unión cubo–base | pernos + adhesivo | pernos + adhesivo | bolsillo + adhesivo | bolsillo + adhesivo |
| Interferencias | 0 | 0 | 0 | 0 |

Notas:
- En las variantes hundidas el cubo se desplaza hacia atrás para que no sobresalga más de 10 mm por
  delante de la base (`pose.max_front_overhang_mm`), lo que deja el rótulo a la vista; el CM baja tanto
  por el hundimiento que el vuelco se mantiene en ~32° pese al margen trasero menor.
- Robusta pierde 4° de vuelco frente a V1 por la base más corta (70 mm de fondo); sigue siendo razonable
  para un objeto de escritorio. Si se quiere recuperar: `base.depth` 76.
- El bolsillo hundido se comprobó que **no atraviesa** las paredes de la base (`pocket_breakthrough`).
- Pernos: en robusta igual que V1 (misma probeta). En las hundidas no hay pernos cubo–base: el bolsillo
  con forma de esquina de cubo fija la posición en todas las direcciones; la holgura 0.2 mm del bolsillo
  **no está validada físicamente** (misma recomendación: imprimir la probeta y, para el bolsillo, una
  esquina de prueba si se elige esta variante).

## Fabricación (diferencias)

- U más delgadas imprimen más rápido (aprox. proporcional al espesor) y con el mismo esquema cara-abajo.
- Base con bisel: imprime plana; el bisel a 45° y sus letras en relieve no necesitan soporte.
- Bolsillo hundido: cavidad abierta hacia arriba con paredes inclinadas hacia fuera (18–20° + 30–32°):
  sin voladizos. Aumenta algo el tiempo de la base por el volumen retirado = menos material.
- Núcleo con aristas redondeadas: la cara inferior apoya en cama igual; los redondeos de 2.5–4 mm en la
  primera capa reducen la superficie de adhesión (añadir brim).

## Cómo elegir y continuar

1. Comparar `renders/v2/comparison_sheet.png` (V1 y las tres V2 con el mismo preset premium).
2. Al elegir una, promoverla a pipeline completo (piezas sueltas STL/3MF, DfAM, laminado):
   `python src/v2/<variante>.py` ya genera el ensamble; las piezas individuales se exportan con los
   mismos factories (pendiente de crear los entrypoints por pieza de la variante elegida).
3. Ajustes finos (grosor de U, tamaño de base, ángulo) son un número en `config/v2/<variante>.json`.
