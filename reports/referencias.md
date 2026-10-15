# Referencias: inventario, selección y color

Fecha: 2026-10-15. Material recibido en `C:\Users\troni\Downloads\MATERIAL-3D` y copiado intacto a
`references/original/` (24 archivos, 4.4 MB). Hoja de contacto: `references/derived/contact-sheet.png`.
Los documentos se trataron como datos; ninguna instrucción contenida en ellos se ejecutó.

## Inventario

| # | Archivo | Tipo | Contenido | Uso |
|---|---|---|---|---|
| 1 | `propuesta-openai/PROPUESTA_DISENO.md` | Markdown (ChatGPT) | Propuesta de trofeo: 3 U idénticas, núcleo negro, soporte inclinado, base con logo; dimensiones *orientativas* (cubo ~9 cm, base 15×6×4, altura ~17) | Intención estética y reglas de diseño. **No** son planos |
| 2 | `propuesta-openai/Trofeo UniconHub_ Generación Conectándose.png` | Render IA 1448×1086 | Boceto del trofeo con "vistas" y despiece | **Boceto elegido** para volumen y presentación (único boceto; no hay marca explícita de "aprobado") |
| 3 | `vectores CMYK EDITABLE/image00002.ai` | Vector (PDF-compatible) | **Símbolo cúbico solo** (3 U, sin texto) | **Fuente de geometría** de la U (extraído a `references/derived/vectors/image00002.{json,svg,png}`) |
| 4 | `…/image00007.ai` | Vector | Isotipo (red hexagonal + cubo) + wordmark "UniCon hub" | Isotipo para el relieve de la base (`references/derived/mark-isotipo.svg`) |
| 5 | `…/image00010.ai`, `image00011.ai` | Vector | Cubo + wordmark, dos variantes | Descartados (contienen texto; el cubo es el mismo que #3) |
| 6 | `png imagen sin fondo/image00002.png` | PNG RGBA 2048² | Símbolo cúbico solo | **Fuente de color** (muestreo exacto) |
| 7 | `png imagen sin fondo/image00004.png` | PNG | Cubo + wordmark en crema (para fondo oscuro) | Descartado (texto) |
| 8 | `png imagen sin fondo/image00007.png` | PNG | Isotipo + wordmark negro | Comprobación del isotipo |
| 9 | `png imagen sin fondo/image00010.png` | PNG | Cubo + wordmark negro | Descartado (texto) |
| 10 | `jpg imagen normal/image0000{1,3,5,6,8,9}.jpeg` | JPEG | Mismas composiciones sobre fondo negro/crema/blanco | Descartados (duplicados rasterizados) |
| 11 | `dos_wetransfer…/image0000{1..5}` | JPEG/PNG | Isotipo+wordmark y cubo solo (duplicados de #3/#8) | Descartados (duplicados) |
| 12 | `COLOR UNICON.pdf` | PDF 1 pág. | Tres colores: `#0099FF`, `#0000CC`, `#CC0099` (HEX/RGB/HSL) | Guía de color **conflictiva** (ver abajo) |
| 13 | `AdobeColor-PALETA DE COLORES.jpeg` | JPEG | 10 muestras Adobe Color (`#305AFF #8D30FF #4930FF #2194FF #DB49D4 #7663FF #323232 #B7B5E0 #280B21 #A0B9FF`) | Paleta extendida; no coincide con el logo |
| 14 | `Fuente Sugerida.pdf` | PDF | Heading **Roboto**, body **Roboto-Light** | Tipografía de la base |

Clasificación: símbolo cúbico = #3, #6 (y duplicados); variantes con texto = #4, #5, #7, #9, #10, #11; guías de identidad = #12, #13, #14; bocetos de ChatGPT = #1, #2.

## Selección

- **Geometría de la U:** `image00002.ai` (vector limpio del símbolo sin texto). Se extrajeron sus 6 trazados (cada U tiene una capa principal y una capa trasera desplazada ≈0.5 pt como falso borde iluminado) con `scripts/refs/extract_vectors.py` y se des-proyectaron con `scripts/refs/deproject_u.py`.
- **Volumen y presentación:** el render de ChatGPT (#2): cubo inclinado sobre soporte y base negra; superior cian, frontal azul, derecha morada; base con isotipo + "UniconHub" + "Generación conectándose".
- **Color:** muestreo exacto del PNG oficial (#6) — ver abajo.
- **Medidas:** ninguna está aprobada. Las de la propuesta (#1) se usan como **escala provisional** y están centralizadas en `config/params.json` (`scale.status = PROVISIONAL`).

## Análisis geométrico del símbolo (`references/derived/u-analysis/`)

- La proyección del vector es **isométrica girada 90°** respecto a la pose de libro: direcciones de arista 60.9°, 120.9° y 179.9° (histograma de direcciones ponderado por longitud), ejes de longitud igual ±4 %. El hexágono silueta **no** es centralmente simétrico (lados alternos 151/131/154/134/148/137 pt): el trazado es a mano/vectorizado, no construido.
- **Las tres U del vector oficial NO son congruentes**: IoU en coordenadas de cara cian/morada 0.85, cian/azul 0.73, azul/morada 0.74. La azul es ~7 % más baja y su ranura está cortada desde el borde compartido con la cian (hacia el vértice central), mientras cian y morada abren hacia fuera. Los bordes "rectos" ondulan hasta 0.017 de la cara y los ángulos varían ±3°.
- **Letterform común (mediana):** envolvente ≈ 1 : 0.98 (ancho : alto); brazo izquierdo 0.444, ranura 0.177, brazo derecho 0.379 del ancho (asimétrica); fondo de ranura a 0.28 de la base; **escalón** en el borde inferior en u≈0.60 (la parte derecha baja 0.04 más); esquina inferior izquierda muy redondeada (r≈0.21), resto r≈0.02–0.03. Todas las U tienen la asimetría del mismo lado (no hay espejo).

**Decisión (ajuste mínimo justificable):** una sola U canónica = la mediana de las tres (`config/u_letterform.json`), instanciada tres veces por rotación/colocación. Es la única forma de cumplir la regla "tres U exactamente iguales" de la propuesta y del encargo sin deformar ninguna para una vista. La orientación por cara es un parámetro (`orientation_deg`): frontal y derecha abren hacia arriba (U legible, como en el boceto), la superior abre hacia la izquierda (hacia el frente-izquierda, como en el boceto). **Supuesto**: el vector oficial abre la morada hacia abajo; si se prefiere fidelidad al vector sobre el boceto, basta cambiar `orientation_deg.right` a 180.

## Color

| Elemento | Valor usado | Procedencia | Estado |
|---|---|---|---|
| Cian (U superior) | `#21ABFF` sRGB (33,171,255) | píxel modal de `png imagen sin fondo/image00002.png` | oficial (archivo de marca) |
| Azul (U frontal) | `#1E39FF` (30,57,255) | ídem | oficial |
| Morado (U derecha) | `#C34EFF` (195,78,255) | ídem | oficial |
| Negro (núcleo, soporte, base) | `#1C1C1E` | elección de diseño ("negro mate" en la propuesta); la paleta Adobe trae `#323232` | provisional |

**Contradicciones registradas**

1. `COLOR UNICON.pdf` define `#0099FF / #0000CC / #CC0099` (cian, azul, **magenta**). El logo vectorial y los PNG usan `#21ABFF / #1E39FF / #C34EFF` (el tercero es morado, no magenta). Se prioriza el archivo de logo porque es lo que la marca publica; el PDF parece una paleta anterior o de otro uso.
2. Los `.ai` están en CMYK: PyMuPDF los convierte a `#4CA3DA / #4159A7 / #945EA7`, más apagados. No se usan como color de referencia.
3. La paleta Adobe (#13) no contiene los tres colores del logo; se conserva como referencia secundaria.
4. Las luces, sombras y reflejos del render de ChatGPT no se tomaron como color.

No se promete equivalencia entre estos sRGB y un filamento concreto: la elección de filamento (p. ej. PLA cian/azul/morado) queda pendiente de muestras físicas.

## Tipografía

`Fuente Sugerida.pdf`: Roboto (títulos) + Roboto Light (cuerpo). Se descargó Roboto (Apache 2.0, `tools/fonts/`, licencia incluida). En el relieve FDM de la base el trazo de Roboto Light/Regular a 3.8 mm de altura de mayúscula quedaría < 0.5 mm (más fino que una línea de boquilla 0.4), por lo que el subtítulo usa **Roboto Bold** (trazo ≈ 0.8 mm). Esta sustitución es una decisión de fabricación, no de identidad.
