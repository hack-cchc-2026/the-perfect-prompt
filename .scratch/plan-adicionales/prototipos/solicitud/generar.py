"""PROTOTIPO DESCARTABLE. Uso: uv run --with python-docx python generar.py"""
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT as VA
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

# --- Caso ficticio ---
SUB, CONS, OBRA = "Pinturas Quillay SpA", "Constructora Los Litres Ltda.", "Edificio Los Aromos, Ñuñoa"
ATT, FIRMA, NUM, FECHA = "Marcela Soto, administradora de obra", "Héctor Pino, representante legal", "SM-001", "19 de diciembre de 2026"
CONTRATO = 18_001_500
DOC_C, DOC_P = "contrato-pintura.xlsx", "Correo de la constructora, 15-12-2026"
T = [
    dict(n="1", partida="3.12.2.4", desc="Esmalte sintético en puertas y protecciones metálicas", clase="Cantidad extra", un="m²",
         cant=120, precio=5_500, origen="Precio unitario del contrato", dias=3,
         motivo="El contrato cubre 120 m² y la petición sube el total a 240 m². Se cobran los 120 m² adicionales.",
         cp="Con eso, el esmalte sintético queda en un total de 240 m².",
         cc="3.12.2.4 | Esmalte sintético en puertas y protecciones metálicas | m² | 120 | $5.500"),
    dict(n="2", partida="Nueva", desc="Revestimiento texturado de grano grueso en muro nuevo del frente", clase="Partida nueva", un="m²",
         cant=36, precio=14_000, origen="Precio propuesto por el subcontratista", dias=2,
         motivo="El muro reemplaza a la reja y su revestimiento no figura en el contrato. El precio es una propuesta por acordar.",
         cp="Ese muro va con revestimiento texturado de grano grueso, no con látex. Son 36 m².",
         cc=None),
]
for t in T: t["monto"] = t["cant"] * t["precio"]
TOTAL, DIAS = sum(t["monto"] for t in T), sum(t["dias"] for t in T)
PCT = f"{TOTAL / CONTRATO * 100:.1f}".replace(".", ",") + " %"
def clp(v): return "$" + f"{v:,}".replace(",", ".")
SIN = "Sin partida equivalente en el contrato."
PEDIDO = "Solicitamos su aprobación por escrito antes de ejecutar estos trabajos."

# --- Ayudas ---
GRIS, TINTA = RGBColor(0x55, 0x5B, 0x63), RGBColor(0x1F, 0x3A, 0x4D)
def nuevo():
    d = Document(); s = d.sections[0]
    s.page_width, s.page_height = Cm(21.59), Cm(27.94)   # carta
    s.left_margin = s.right_margin = Cm(2.2); s.top_margin = s.bottom_margin = Cm(2)
    for nom, tam, antes, desp in (("Normal", 11, 0, 6), ("Title", 18, 0, 4), ("Heading 1", 13, 14, 5)):
        st = d.styles[nom]; st.font.name = "Arial"; st.font.size = Pt(tam)
        rf = st.element.get_or_add_rPr().get_or_add_rFonts()
        for a in list(rf.attrib):
            if "theme" in a.lower(): del rf.attrib[a]
        for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): rf.set(qn(a), "Arial")
        st.paragraph_format.space_before, st.paragraph_format.space_after = Pt(antes), Pt(desp)
        if nom != "Normal":
            st.font.bold = True; st.font.color.rgb = TINTA;
            c = st.element.rPr.find(qn("w:color"))
            for k in [k for k in c.attrib if "theme" in k]: del c.attrib[k]
            st.paragraph_format.keep_with_next = True
            st.element.remove(st.element.find(qn("w:link")))
            b = st.element.pPr.find(qn("w:pBdr"))
            if b is not None: st.element.pPr.remove(b)
    base = d.styles.element.find(".//" + qn("w:rPrDefault")).find(".//" + qn("w:rFonts"))
    base.attrib.clear()
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"): base.set(qn(a), "Arial")
    d.styles["Normal"].element.get_or_add_rPr().append(_el("w:lang", val="es-CL"))
    d.core_properties.title = f"Solicitud de modificación {NUM}"; d.core_properties.author = SUB
    return d
def _el(tag, **kw):
    e = OxmlElement(tag)
    for k, v in kw.items(): e.set(qn("w:" + k), str(v))
    return e
def par(c, *partes, al=None, desp=None, tam=None, color=None, sigue=False):
    """partes: texto normal, o ('texto', 'b'|'i')"""
    p = c.add_paragraph(); return llenar(p, *partes, al=al, desp=desp, tam=tam, color=color, sigue=sigue)
def llenar(p, *partes, al=None, desp=None, tam=None, color=None, sigue=False):
    for x in partes:
        x, f = x if isinstance(x, tuple) else (x, "")
        r = p.add_run(x); r.bold = "b" in f or None; r.italic = "i" in f or None
        if tam: r.font.size = Pt(tam)
        if color is not None: r.font.color.rgb = color
    if al is not None: p.alignment = al
    if desp is not None: p.paragraph_format.space_after = Pt(desp)
    p.paragraph_format.keep_with_next = sigue
    return p
def tabla(d, anchos, filas, der=(), cab=True, total=False, tam=10, bordes="BFC5CB"):
    t = d.add_table(rows=len(filas), cols=len(anchos)); t.autofit = False; t.alignment = WD_TABLE_ALIGNMENT.CENTER
    pr = t._tbl.tblPr; b = _el("w:tblBorders")
    for l in ("top", "left", "bottom", "right", "insideH", "insideV"): b.append(_el("w:" + l, val="single", sz=4, space=0, color=bordes))
    (pr.find(qn("w:tblLayout"))).addprevious(b); m = _el("w:tblCellMar")
    for l, w in (("top", 70), ("left", 100), ("bottom", 70), ("right", 100)): m.append(_el("w:" + l, w=w, type="dxa"))
    pr.find(qn("w:tblLayout")).addnext(m)
    for i, a in enumerate(anchos): t.columns[i].width = Cm(a)
    for i, f in enumerate(filas):
        t.rows[i]._tr.get_or_add_trPr().append(_el("w:cantSplit"))
        for j, x in enumerate(f):
            c = t.cell(i, j); c.width = Cm(anchos[j]); c.vertical_alignment = VA.CENTER
            es_cab, es_tot = cab and i == 0, total and i == len(filas) - 1
            partes = x if isinstance(x, list) else [x]
            if es_cab or es_tot: partes = [(q, "b") if isinstance(q, str) else q for q in partes]
            llenar(c.paragraphs[0], *partes, tam=tam, desp=0, al=AL.RIGHT if j in der else None, sigue=i < len(filas) - 1)
            if es_cab or es_tot: c._tc.get_or_add_tcPr().find(qn("w:vAlign")).addprevious(_el("w:shd", val="clear", color="auto", fill="E6ECF0"))
    if cab: t.rows[0]._tr.get_or_add_trPr().append(_el("w:tblHeader"))
    return t
def unir(t, fila, a, b):
    txt = t.cell(fila, a); m = txt.merge(t.cell(fila, b))
    for p in m.paragraphs[1:]: p._p.getparent().remove(p._p)
def aire(d, pt=6):
    p = par(d, desp=0); p.paragraph_format.line_spacing = Pt(pt); return p

# --- Presupuesto ---
def presupuesto():
    d = nuevo()
    d.add_paragraph("Solicitud de modificación de contrato", style="Title")
    par(d, f"N.º {NUM}  ·  {FECHA}", color=GRIS, desp=10)
    tabla(d, [3.2, 14], [[("De", "b"), SUB], [("Para", "b"), f"{CONS}, at. {ATT}"], [("Obra", "b"), OBRA], [("Responde a", "b"), DOC_P]], cab=False)
    d.add_paragraph("Presupuesto", style="Heading 1")
    f = [["Ítem", "Partida", "Descripción", "Un.", "Cant.", "Precio unit. neto", "Total neto", "Plazo"]]
    for t in T: f.append([t["n"], t["partida"], t["desc"] + f" [{t['n']}]", t["un"], str(t["cant"]), clp(t["precio"]), clp(t["monto"]), f"+{t['dias']} días"])
    f.append(["Total neto, sin IVA", "", "", "", "", "", clp(TOTAL), f"+{DIAS} días"])
    t = tabla(d, [1.1, 1.9, 4.8, 1.0, 1.3, 2.6, 2.5, 2.0], f, der=(4, 5, 6, 7), total=True, tam=9.5); unir(t, 3, 0, 5)
    aire(d)
    par(d, f"Equivale al {PCT} del monto neto del contrato original ({clp(CONTRATO)}). Plazo en días hábiles. El precio del ítem 2 es una propuesta del subcontratista.", tam=10, color=GRIS)
    par(d, PEDIDO)
    d.add_paragraph("Respaldo", style="Heading 1")
    for t in T:
        par(d, (f"[{t['n']}] Petición: ", "b"), (f"“{t['cp']}” ", "i"), f"({DOC_P}). ", ("Contrato: ", "b"), (f"{t['cc']} ({DOC_C})." if t["cc"] else SIN), tam=10)
    d.add_paragraph("Firmas", style="Heading 1")
    tabla(d, [8.6, 8.6], [["Subcontratista", "Respuesta de la constructora"],
        [[f"{FIRMA}\n{SUB}\n\n\nFirma: ____________________"], ["☐ Aprueba    ☐ Rechaza    ☐ Observa\nOrden de cambio N.º: ____________\nNombre y fecha: ________________\n\nFirma: ____________________"]]])
    d.save("presupuesto.docx")

presupuesto()
