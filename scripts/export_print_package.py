"""Build the hand-off package for the print shop: one folder per version with
print-oriented STLs, 3MF/STEP, parts list, design images, reports, and a PDF
overview explaining where every file comes from.

usage: tools/.venv-tools/bin/python -I scripts/export_print_package.py OUT_DIR
"""
from __future__ import annotations

import csv
import datetime as dt
import json
import pathlib
import shutil
import subprocess
import sys

import numpy as np
import trimesh
from PIL import Image
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (Image as RLImage, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table,
                                TableStyle)

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1]).resolve()
# --print-shop: only V2 robusta, flat folder, no V1/comparison/reports/repo references
PRINT_SHOP = "--print-shop" in sys.argv[2:]
# --v1: with --print-shop, package V1 instead of V2 robusta
SEL = "V1" if "--v1" in sys.argv[2:] else "V2"
TODAY = dt.date.today().isoformat()
REV = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()

P1 = json.loads((ROOT / "config/params.json").read_text())
sys.path.insert(0, str(ROOT / "src"))
from lib.params import load  # noqa: E402

P2 = load("robusta")

# part -> (quantity, colour key or 'black', bed orientation note, flip about X for printing?)
PARTS = [
    ("u_tile", 3, "colour", "Cara vista sobre la lámina, pernos hacia arriba (la STL ya viene girada así)", True),
    ("nucleo", 1, "black", "Como está: cara inferior (sin agujeros de U) sobre la cama. Brim recomendado", False),
    ("soporte", 1, "black", "Como está: fondo plano sobre la cama; pernos en la cara inclinada hacia arriba", False),
    ("base", 1, "black", "Como está: fondo plano sobre la cama; pernos y rótulo hacia arriba/frente", False),
    ("probeta_encaje", 1, "any", "Como está. IMPRIMIR PRIMERO para elegir la holgura de los pernos", False),
]

VERSIONS = {
    "V2-robusta_RECOMENDADA": {
        "label": "V2 robusta (recomendada)",
        "P": P2,
        "stl": ROOT / "cad/v2/robusta/STL", "step": ROOT / "cad/v2/robusta/STEP", "mf3": ROOT / "cad/v2/robusta/3MF",
        "assembly_step": ROOT / "cad/v2/robusta/trofeo.step", "assembly_glb": ROOT / "cad/v2/robusta/trofeo.glb",
        "projects": ROOT / "slicer/v2/robusta/projects", "study": ROOT / "slicer/v2/robusta/study.json",
        "images": {"hero (render)": ROOT / "renders/v2/robusta_hero.png", "frontal": ROOT / "renders/v2/robusta_front.png",
                   "lateral derecha": ROOT / "renders/v2/robusta_right.png", "comparativa V1-V2": ROOT / "renders/v2/comparison_sheet.png",
                   "pieza U": ROOT / "cad/v2/robusta/snapshots/u_tile_iso.png", "pieza U (dorso con pernos)": ROOT / "cad/v2/robusta/snapshots/u_tile_back.png",
                   "nucleo": ROOT / "cad/v2/robusta/snapshots/nucleo_iso.png", "soporte": ROOT / "cad/v2/robusta/snapshots/soporte_iso.png",
                   "base": ROOT / "cad/v2/robusta/snapshots/base_iso.png", "probeta": ROOT / "cad/snapshots/probeta_iso.png"},
        "reports": [ROOT / "reports/v2/validacion_robusta.md", ROOT / "reports/v2/fabricacion_robusta.md", ROOT / "reports/v2-variantes.md"],
        "validation": ROOT / "reports/v2/validation_robusta.json",
    },
    "V1": {
        "label": "V1",
        "P": P1,
        "stl": ROOT / "cad/STL", "step": ROOT / "cad/STEP", "mf3": ROOT / "cad/3MF",
        "assembly_step": ROOT / "cad/STEP/trofeo.step", "assembly_glb": ROOT / "cad/GLB/trofeo.glb",
        "projects": ROOT / "slicer/projects", "study": ROOT / "slicer/study.json",
        "images": {"hero (render)": ROOT / "renders/main_3q.png", "despiece": ROOT / "renders/exploded.png",
                   "frontal": ROOT / "renders/ortho_front.png", "trasera": ROOT / "renders/ortho_back.png",
                   "lateral derecha": ROOT / "renders/ortho_right.png", "lateral izquierda": ROOT / "renders/ortho_left.png",
                   "superior": ROOT / "renders/ortho_top.png", "inferior": ROOT / "renders/ortho_bottom.png",
                   "las tres U iguales": ROOT / "renders/u_comparison.png",
                   "pieza U": ROOT / "renders/part_u_tile_front_blue.png", "nucleo": ROOT / "renders/part_nucleo.png",
                   "soporte": ROOT / "renders/part_soporte.png", "base": ROOT / "renders/part_base.png",
                   "probeta": ROOT / "cad/snapshots/probeta_iso.png"},
        "reports": [ROOT / "reports/validacion.md", ROOT / "reports/fabricacion.md", ROOT / "reports/referencias.md"],
        "validation": ROOT / "reports/validation.json",
    },
}

COLOUR_NAMES = {"cyan": "cian", "blue": "azul", "purple": "morado"}


def colour_of(P, key):
    return P["colors"][key]


def export_stl(src: pathlib.Path, dst: pathlib.Path, flip_x: bool):
    m = trimesh.load(src, force="mesh")
    if flip_x:
        m.apply_transform(trimesh.transformations.rotation_matrix(np.pi, [1, 0, 0]))
        m.apply_translation([0, 0, -m.bounds[0][2]])     # rest on Z=0
    m.export(dst)
    return m


def build_version(folder: pathlib.Path, V: dict):
    P = V["P"]
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "01-STL-para-imprimir").mkdir(exist_ok=True)
    (folder / "02-3MF").mkdir(exist_ok=True)
    (folder / "03-STEP-CAD").mkdir(exist_ok=True)
    (folder / "04-imagenes").mkdir(exist_ok=True)
    (folder / "05-informes").mkdir(exist_ok=True)
    rows = []
    for name, qty, ck, orient, flip in PARTS:
        src = V["stl"] / f"{name}.stl"
        if not src.exists():
            src = ROOT / "cad/STL" / f"{name}.stl"      # probeta is shared with V1
        dst = folder / "01-STL-para-imprimir" / f"{name}.stl"
        m = export_stl(src, dst, flip)
        ext = m.extents
        if ck == "colour":
            for face, key in P["colors"]["assignment"].items():
                rows.append([f"{name}.stl", f"U {COLOUR_NAMES[key]} ({face})", 1, f"{COLOUR_NAMES[key]} {colour_of(P, key)}",
                             f"{ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f}", orient])
        else:
            col = "negro mate " + colour_of(P, "black") if ck == "black" else "cualquiera (pieza de prueba)"
            rows.append([f"{name}.stl", name, qty, col, f"{ext[0]:.1f} × {ext[1]:.1f} × {ext[2]:.1f}", orient])
        for d, ext_ in ((V["mf3"], ".3mf"), (V["step"], ".step")):
            s2 = d / f"{name}{ext_}"
            if not s2.exists():
                s2 = (ROOT / "cad/3MF" if ext_ == ".3mf" else ROOT / "cad/STEP") / f"{name}{ext_}"
            if s2.exists():
                shutil.copy2(s2, folder / ("02-3MF" if ext_ == ".3mf" else "03-STEP-CAD") / s2.name)
    shutil.copy2(V["assembly_step"], folder / "03-STEP-CAD" / "trofeo_ensamble.step")
    shutil.copy2(V["assembly_glb"], folder / "03-STEP-CAD" / "trofeo_ensamble.glb")
    pj = folder / "02-3MF" / "proyectos-PrusaSlicer-con-perfil-MK4S"
    pj.mkdir(exist_ok=True)
    for f in V["projects"].glob("*.config.3mf"):
        if "_sup" not in f.name:
            shutil.copy2(f, pj / f.name)
    for label, img in V["images"].items():
        if PRINT_SHOP and label == "comparativa V1-V2":
            continue
        if img.exists():
            shutil.copy2(img, folder / "04-imagenes" / (label.replace(" ", "_").replace("(", "").replace(")", "") + img.suffix))
    if not PRINT_SHOP:
        for r in V["reports"]:
            shutil.copy2(r, folder / "05-informes" / r.name)
    else:
        (folder / "05-informes").rmdir()
    with open(folder / "lista-de-piezas.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["archivo", "pieza", "cantidad", "color", "tamaño mm (x × y × z, orientada en cama)", "orientación / notas"])
        w.writerows(rows)
    return rows


def study_totals(V):
    s = json.loads(V["study"].read_text())
    t = s["totals"]
    key = next(k for k in t if k.startswith("trofeo (3"))
    return t[key]["time_normal"], t[key]["filament_g"], t["probeta_encaje"]["time_normal"], t["probeta_encaje"]["filament_g"], s["parts"]


def img(path, width_mm):
    im = Image.open(path); w, h = im.size
    tmp = OUT / "_tmp" / (path.stem + ".jpg"); tmp.parent.mkdir(exist_ok=True)
    im.convert("RGB").resize((1400, int(1400 * h / w))).save(tmp, quality=85)
    return RLImage(str(tmp), width=width_mm * mm, height=width_mm * mm * h / w)


def build_pdf(path: pathlib.Path, rows_by_version: dict):
    ss = getSampleStyleSheet()
    H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=18, spaceAfter=6)
    H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, spaceBefore=10, spaceAfter=4)
    B = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9.5, leading=12.5)
    S = ParagraphStyle("s", parent=B, fontSize=8, leading=10, textColor=colors.HexColor("#555555"))
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=16 * mm, rightMargin=16 * mm, topMargin=14 * mm, bottomMargin=14 * mm,
                            title="Trofeo UniconHub — paquete de impresión 3D", author="UniconHub")
    st = []
    st += [Paragraph("Trofeo UniconHub — paquete para impresión 3D", H1),
           Paragraph((f"Generado el {TODAY}. " if PRINT_SHOP else f"Generado el {TODAY} desde el repositorio <b>UniconOrg/uniconhub-design-3d</b> (revisión <b>{REV}</b>). ") +
                     "Todo lo que hay en estas carpetas sale de un único modelo CAD paramétrico; las imágenes son renders de ese mismo modelo, "
                     "no bocetos.", B), Spacer(1, 4),
           img(next(iter(VERSIONS.values()))["images"]["hero (render)"], 120), Spacer(1, 2),
           Paragraph(f"{next(iter(VERSIONS.values()))['label']}. Render Blender/Cycles del modelo CAD." if PRINT_SHOP else "V2 robusta (versión recomendada). Render Blender/Cycles del modelo CAD.", S)]
    st += [Paragraph("Qué es", H2),
           Paragraph("Figura de escritorio del símbolo cúbico de UniconHub: tres piezas en forma de U (cian, azul, morado) montadas sobre un "
                     "núcleo negro, presentado inclinado sobre un soporte y una base negra con el isotipo y el texto "
                     "“UniconHub — Generación conectándose” en relieve. Se imprime en FDM por piezas y se ensambla con pernos integrados y adhesivo.", B),
           (Paragraph("Versión: <b>V2 robusta</b>. U de 10 mm, núcleo con aristas redondeadas, base compacta con el rótulo en un bisel a 45°." if SEL == "V2" else
                      "Versión: <b>V1</b>. U de 12 mm, núcleo de aristas vivas, base de 150 × 78 mm con el rótulo en la cara frontal y colores del logo original.", B)
            if PRINT_SHOP else
            Paragraph("Hay dos versiones en el paquete. <b>V2 robusta</b> es la elegida: U más finas (10 mm), núcleo con aristas redondeadas, base "
                     "compacta con el rótulo en un bisel a 45° y colores más oscuros. <b>V1</b> se incluye como referencia (misma arquitectura, "
                     "base mayor, colores del logo original).", B))]
    st += [Paragraph("Estructura de carpetas", H2)]
    pre = "" if PRINT_SHOP else "<versión>/"
    tree = [["Carpeta / archivo", "Qué contiene y de dónde sale"],
            ["00-LEEME-overview.pdf", "Este documento"],
            [pre + "01-STL-para-imprimir/", "Una STL por pieza, en milímetros y YA ORIENTADA como se apoya en la cama (la U va con la cara vista hacia abajo y los pernos arriba). Es lo que se carga en el laminador"],
            [pre + "02-3MF/", "Las mismas piezas en 3MF (geometría + color). Subcarpeta proyectos-PrusaSlicer-con-perfil-MK4S: proyectos con un perfil de ejemplo (Prusa MK4S, PLA, 0.20 mm) SOLO orientativo"],
            [pre + "03-STEP-CAD/", "CAD en STEP por pieza y el ensamble completo (trofeo_ensamble.step / .glb) para ver cómo va montado"],
            [pre + "04-imagenes/", "Renders y vistas del modelo: hero, vistas ortográficas, despiece, cada pieza y comparación de las tres U" if SEL == "V1" else "Renders y vistas del modelo: hero, frontal, lateral y cada pieza"]]
    if not PRINT_SHOP:
        tree.append(["<versión>/05-informes/", "Informes técnicos (Markdown): validación geométrica, estudio de laminado, referencias de marca"])
    tree.append([pre + "lista-de-piezas.csv", "Tabla de piezas: archivo, cantidad, color, tamaño, orientación"])
    t = Table([[Paragraph(c, B) for c in r] for r in tree], colWidths=[58 * mm, 120 * mm])
    t.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8EE")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
    st += [t]
    for key, V in VERSIONS.items():
        P = V["P"]
        rows = rows_by_version[key]
        tt, tg, pt, pg, parts = study_totals(V)
        val = json.loads(V["validation"].read_text())["checks"]["stability_uniform_density"]
        st += [PageBreak(), Paragraph(f"{V['label']} — piezas y datos de impresión" if PRINT_SHOP else f"{V['label']} — carpeta <b>{key}/</b>", H1)]
        hero = V["images"]["hero (render)"]
        st += [img(hero, 95), Spacer(1, 4)]
        st += [Paragraph("Lista de piezas", H2)]
        data = [["Archivo STL", "Pieza", "Cant.", "Color (hex sRGB)", "Tamaño mm en cama", "Orientación / notas"]] + rows
        tp = Table([[Paragraph(str(c), S) for c in r] for r in data], colWidths=[26 * mm, 24 * mm, 11 * mm, 30 * mm, 30 * mm, 57 * mm], repeatRows=1)
        tp.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E8E8EE")), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
        st += [tp, Spacer(1, 4)]
        st += [Paragraph("Material y acabado", H2),
               Paragraph(f"Sugerido: PLA (o PETG) mate. Colores de referencia: cian <b>{colour_of(P,'cyan')}</b>, azul <b>{colour_of(P,'blue')}</b>, "
                         f"morado <b>{colour_of(P,'purple')}</b>, negro <b>{colour_of(P,'black')}</b>. Son valores sRGB de pantalla: elegir el filamento más "
                         "parecido; no existe equivalencia exacta. Las tres U son la MISMA geometría: solo cambia el color.", B)]
        st += [Paragraph("Parámetros de impresión (orientativos)", H2),
               Paragraph("Unidades: milímetros (no escalar). Capa 0.15–0.20 mm, boquilla 0.4, 2–3 perímetros, relleno 15–20 % (base al 100 % si se "
                         "quiere más peso abajo). <b>Sin soportes</b> en ninguna pieza con la orientación dada. Brim recomendado en el núcleo y en la probeta. "
                         "La U se imprime con la cara vista contra la lámina (lámina lisa o texturizada según el acabado deseado).", B),
               Paragraph(f"Estimación con un perfil de ejemplo (Prusa MK4S, PLA, 0.20 mm STRUCTURAL): trofeo completo <b>{tt}</b> y <b>{tg:.0f} g</b>; "
                         f"probeta {pt} y {pg:.0f} g. Son cifras de un laminador concreto, no una cotización.", B)]
        st += [Paragraph("Encaje y montaje", H2),
               Paragraph("Todas las uniones usan pernos integrados Ø4 × 6 mm que entran en agujeros Ø4.3 (holgura radial 0.15 mm, SIN validar "
                         "físicamente). Por eso la pieza <b>probeta_encaje.stl</b> debe imprimirse PRIMERO: trae seis agujeros verticales y seis horizontales "
                         "rotulados 05…30 (centésimas de mm de holgura) y dos pernos de muestra. El agujero que entre firme a mano es la holgura correcta; "
                         "si no es 15, avisar para regenerar las piezas con ese valor.", B),
               Paragraph("Orden de montaje: (1) las tres U en el núcleo (cada una entra recta por su cara; la U es asimétrica, así que solo encaja en su "
                         "posición); (2) el soporte en la cara inferior del núcleo; (3) el conjunto sobre los pernos de la base. Adhesivo: cianoacrilato "
                         "para PLA. Los pernos alinean, el adhesivo retiene.", B)]
        st += [Paragraph("Tamaño y estabilidad", H2),
               Paragraph(f"Base {P['base']['width']:.0f} × {P['base']['depth']:.0f} × {P['base']['height']:.0f} mm; cubo {P['cube']['core_side']:.0f} mm "
                         f"(≈ {P['cube']['core_side'] + P['u_tile']['thickness']:.0f} mm con las U). Centro de masa centrado sobre la base por diseño; "
                         f"ángulo mínimo de vuelco calculado {val['min_tipping_angle_deg']:.1f}° (densidad uniforme). El tamaño es provisional y se puede "
                         "escalar en el CAD, no en el laminador (los pernos dejarían de encajar).", B)]
        st += [Paragraph("Imágenes de esta versión", H2)]
        pics = [(l, p) for l, p in V["images"].items() if p.exists() and l != "hero (render)"
                and not (PRINT_SHOP and l == "comparativa V1-V2")]
        cells = []
        for l, p in pics:
            cells.append([img(p, 80), Paragraph(l, S)])
        grid = [[cells[i][0], cells[i + 1][0] if i + 1 < len(cells) else ""] for i in range(0, len(cells), 2)]
        labels = [[cells[i][1], cells[i + 1][1] if i + 1 < len(cells) else ""] for i in range(0, len(cells), 2)]
        for g, lb in zip(grid, labels):
            st += [Table([g, lb], colWidths=[88 * mm, 88 * mm]), Spacer(1, 3)]
    st += [PageBreak(), Paragraph("Procedencia y advertencias", H1),
           Paragraph("<b>Diseño:</b> símbolo cúbico de UniconHub (vector oficial image00002.ai) + propuesta de trofeo. Las tres U del vector original no "
                     "son idénticas; se construyó una U canónica (mediana) y se repite tres veces, como exige el diseño. Isotipo y textos de la base "
                     "vienen del vector oficial y de la fuente Roboto (guía de marca).", B),
           Paragraph("<b>Herramientas:</b> CAD paramétrico (build123d); renders Blender (Cycles); estudio de laminado con PrusaSlicer." if PRINT_SHOP else
                     "<b>Herramientas:</b> CAD paramétrico con cadgen/build123d (text-to-cad 0.7.21); renders Blender 5.2.2 LTS (Cycles); estudio de "
                     "laminado PrusaSlicer 2.9.6 por línea de comandos. Trazabilidad completa (sha256 de cada archivo) en reports/manifest.json del repositorio.", B),
           Paragraph("<b>Lo que NO está validado:</b> holgura real de los pernos (probeta), peso y estabilidad reales, color de filamento, tamaño final. "
                     "El G-code del estudio no se incluye y no debe usarse: el laminado se hace con el perfil de la impresora real.", B),
           Paragraph(f"UniconHub · {TODAY}" if PRINT_SHOP else f"Repositorio: github.com/UniconOrg/uniconhub-design-3d · revisión {REV} · {TODAY}", S)]
    doc.build(st)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = {}
    versions = {k: v for k, v in VERSIONS.items() if not PRINT_SHOP or k.startswith(SEL)}
    VERSIONS.clear(); VERSIONS.update(versions)
    for key, V in VERSIONS.items():
        rows[key] = build_version(OUT if PRINT_SHOP else OUT / key, V)
    build_pdf(OUT / "00-LEEME-overview.pdf", rows)
    shutil.rmtree(OUT / "_tmp", ignore_errors=True)
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    size = sum(f.stat().st_size for f in OUT.rglob("*") if f.is_file()) / 1e6
    print(f"package: {OUT}  ({n} files, {size:.1f} MB)")


if __name__ == "__main__":
    main()
