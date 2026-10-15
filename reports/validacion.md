# Validación geométrica y de fabricación aditiva

Fecha: 2026-10-15. Todo se mide sobre la **geometría guardada** del ensamble (`cad/STEP/trofeo.step` y las
STL de `cad/STL/`), no sobre intención de diseño. Scripts: `tests/check_geometry.py` (resultados en
`reports/validation.json`) y `dfam_tool.py` de text-to-cad (`reports/dfam/*.json`). Reproducir:

```bash
source scripts/env.sh
PYTHONPATH=src cadpy -I tests/check_geometry.py
for p in u_tile nucleo soporte base probeta_encaje; do "$PY_DFAM" -I "$DFAM_TOOL" measure cad/STL/$p.stl --angle-limit 45 > reports/dfam/$p.json; done
```

Leyenda: **calculado** = medido numéricamente sobre el B-rep/malla; **visual** = inspección de snapshot;
**estimación** = cálculo con supuestos declarados; **no comprobado** = pendiente.

## 1. Sólidos, escala y dimensiones (calculado)

| Pieza | Sólidos | Válido | Volumen | Envolvente en pose (mm) | Envolvente propia (mm) |
|---|---|---|---|---|---|
| u_tile (×3, mismo archivo) | 1 | ✔ | 48.3 cm³ | — | 70.0 × 68.46 × 18.0 (12 cuerpo + 6 pernos) |
| nucleo | 1 | ✔ | 438.2 cm³ | 104.7 × 125.6 × 109.7 | 76 × 76 × 76 |
| soporte | 1 | ✔ | 84.5 cm³ | 77.2 × 87.5 × 39.4 | ídem (se modela en su marco final) |
| base | 1 | ✔ | 256.9 cm³ | 150.0 × 78.6 × 28.0 | 150 × 78 × 22 (+0.6 relieve, +6 pernos) |
| probeta_encaje | 3 (cuerpo + 2 pernos) | ✔ | 25.8 cm³ | — | 102 × 24 × 24 |

Todos los sólidos son válidos y cerrados (volumen positivo); `dfam_tool` confirma mallas **estancas** en las
cinco STL tras afinar la teselación de la probeta (`mesh_tolerance=4e-4`) y corregir la fusión del relieve de la
base (los trazados del isotipo se solapaban y producían 87 cuerpos; ahora 1). Escala: `scale.units_suspect =
false` en todas; la base mide 150.0 × 78.6 × 28.0 en STL = CAD.

## 2. Congruencia de las tres U (calculado, en coordenadas locales)

Las tres ocurrencias del ensamble se llevaron a su marco local invirtiendo su `Location` y se compararon con la
pieza maestra por volumen de intersección exacto (`cadgen.geometry.overlap_volume`):

| Ocurrencia | Volumen | Intersección con la maestra | Diferencia simétrica |
|---|---|---|---|
| u_tile:top_cyan | 48 321.6 mm³ | 48 321.6 mm³ | **0.000 mm³** |
| u_tile:front_blue | 48 321.6 | 48 321.6 | **0.000** |
| u_tile:right_purple | 48 321.6 | 48 321.6 | **0.000** |
| pares entre sí | — | — | 0.000 |

Son la misma pieza (`src/u_tile.py`) enlazada tres veces; solo cambian color y colocación (`lib/frames.py`).
No se comparan cajas envolventes de piezas giradas: la comparación es volumétrica en el marco local.

## 3. Interferencias y separaciones (calculado)

- Volumen de solape entre todos los pares de cuerpos en la pose de exhibición: **0.000 mm³** en los 15 pares
  (tolerancia 0.01 mm³).
- Distancia mínima entre U adyacentes (marco negro visible): cian–azul 4.82 mm, cian–morada 5.33 mm,
  azul–morada 4.24 mm (margen de cara 3 mm + geometría de la U).

## 4. Uniones por pernos (calculado + no comprobado físicamente)

Sistema único: pernos Ø4 × 6 mm integrados con punta achaflanada 0.6, agujeros Ø4 + 2·0.15 de holgura radial,
7 mm de profundidad.

| Unión | Dónde están los pernos | Volumen de perno dentro de la envolvente de la pieza receptora | Esperado (2 pernos) | Asentado |
|---|---|---|---|---|
| U → núcleo (×3) | cara trasera de cada U | 146.725 mm³ | 146.725 | ✔ |
| soporte → núcleo | cara superior inclinada del soporte | 146.725 | 146.725 | ✔ |
| base → soporte | cara superior de la base | 146.725 | 146.725 | ✔ |

"Asentado" = cada perno queda íntegramente dentro de la envolvente de la pieza receptora **y** el solape real con
esa pieza es 0 (está dentro del agujero, no del material). **La holgura 0.15 mm radial NO está validada**: PLA FDM
contrae y los agujeros horizontales (caras frontal/derecha del núcleo) salen ligeramente ovalados. Para eso existe
`cad/STL/probeta_encaje.stl`: seis agujeros verticales y seis horizontales con holguras 0.05–0.30 (rotuladas) y
dos pernos de muestra idénticos a los de las U. **Imprimir y probar la probeta antes que cualquier otra pieza**;
el valor que entre con ajuste firme a mano se escribe en `config/params.json → joints.peg_hole_radial_clearance`
y se regenera todo.

## 5. Montaje (visual + calculado)

Secuencia y accesos: (1) pegar/insertar las tres U en el núcleo (cada una entra por su normal de cara; los pernos
guían la posición; la U es asimétrica, no se puede montar girada sin que se note); (2) pegar el soporte al núcleo
por la cara inferior (2 pernos); (3) encajar el conjunto sobre los dos pernos de la base. Cada pieza entra
en línea recta por una dirección libre de obstáculos: la comprobación de solape 0 en posición final **más** la
inserción axial garantizan que "encaja" equivale a "se puede ensamblar" en este diseño (no hay encajes a
contrapelo). Adhesivo recomendado para PLA: cianoacrilato; los pernos son de alineación, no de retención.

## 6. Estabilidad en la pose inclinada (estimación, densidad uniforme)

Supuesto: todas las piezas con la misma densidad (geometría pura). Volumen total 924 cm³ → ~1.15 kg si fuera
PLA macizo; con relleno 15 % y 2 perímetros la masa real será ~1/3, y la relación de momentos no cambia si
todas las piezas comparten relleno.

| Magnitud | Valor |
|---|---|
| Centro de masa del trofeo (marco base, Z=0 en la cara superior de la base) | (−0.5, 0.4, 41.2) mm → 63.2 mm sobre la mesa |
| Margen del CM al borde de la base | −X 74.5 · +X 75.5 · −Y 39.4 · +Y 38.7 mm |
| **Ángulo de vuelco** (atan(margen/altura)) | −X 49.7° · +X 50.1° · −Y 31.9° · **+Y 31.5° (mínimo)** |
| CM del grupo cubo+soporte respecto al centro de la huella del soporte | 14.2 mm (unión pegada en ligero voladizo) |
| Huella del soporte sobre la base | 3 353 mm² (≈ 58 × 58) |

Cómo se logró: `lib/display.py` desplaza el grupo cubo+soporte en XY para que su CM (cubo + U aproximadas
como cajas + soporte) caiga sobre el centro de la base, y desliza el cuello sobre la cara inferior del cubo
(límite: que no sobresalga del cubo) para acercar la huella al CM. Antes de esto el ángulo mínimo era 17.8° y el
voladizo 26 mm. Si se quiere más reserva: base más profunda (`base.depth`), menor `pose.pitch_deg`, o relleno
100 % solo en la base (baja el CM). **No se declara demostrada** sin pesar las piezas reales.

## 7. Fabricación aditiva (dfam_tool, límite 45°, calculado sobre STL)

| Pieza | Estanca | Pared mín. / p05 | Área con voladizo < 45° | Lectura |
|---|---|---|---|---|
| u_tile | ✔ | 3.98 / 12.0 mm | 4 012 mm² (32.6 %) | **Artefacto de orientación**: la STL lleva la cara vista arriba y los pernos abajo; impresa **cara vista abajo** (girar 180° en X) la única cara descendente es el chaflán de 1 mm a 45° (imprimible) y los pernos quedan arriba. Ver `reports/fabricacion.md` |
| nucleo | ✔ | 14.2 / 76 mm | 123 mm² (0.3 %) | techos de los 12 agujeros horizontales Ø4.3 (puentes cortos, sin soporte) |
| soporte | ✔ | 3.98 / 19.4 mm | 29 mm² (0.2 %) | puntas achaflanadas de los pernos; paredes inclinadas 22° (< 45°) |
| base | ✔ | **0.32** / 22 mm | 96 mm² (0.3 %) | el mínimo es una astilla del isotipo en relieve (0.6 mm de altura): se funde/ignora al laminar, no afecta la estructura. **Revisar** si el relieve se ve limpio en la vista de capas |
| probeta_encaje | ✔ | 0.50 / 4.0 mm | 143 mm² (1.4 %) | el mínimo es el grabado de los rótulos (0.5 mm); techos de los agujeros horizontales |

Orientación de capas vs uniones: las U se imprimen con las capas paralelas a la cara vista (pernos
perpendiculares a capas → cizalla entre capas solo en los pernos, que son de alineación). El núcleo apoya su
cara inferior; los agujeros de las caras laterales son horizontales (ovalización ≈ 0.1–0.2 mm en FDM: por eso la
probeta incluye agujeros horizontales). Soporte y base, planas sobre la cama.

## 8. Lo que NO se comprobó

- Holgura real perno/agujero (requiere la probeta impresa).
- Masa real, centro de masa real y estabilidad con relleno: estimación con densidad uniforme.
- Resistencia de la unión pegada soporte–núcleo (voladizo 14 mm): no calculada; para un objeto de escritorio de
  < 500 g con 58 × 58 mm de superficie pegada se considera suficiente, sin demostración.
- Aspecto del relieve de 0.6 mm y de los chaflanes tras imprimir.
- Equivalencia de color filamento ↔ sRGB.
- Tamaño final: la escala es **provisional** (propuesta de ChatGPT), no aprobada.
