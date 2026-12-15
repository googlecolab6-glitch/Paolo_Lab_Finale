"""Elementi grafici della presentazione: colori del sito, testi, riquadri, frecce, tabelle. Tutto nativo e modificabile in PowerPoint."""
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

NOTTE, ADRIATICO, ORO, CIELO = "12305A", "1F5FA8", "E3B23C", "EEF3F7"
TENUE, ORO_TENUE, BIANCO, TESTO, GRIGIO, BORDO, ROSSO = "E3EDF8", "FBF1D6", "FFFFFF", "1A2433", "566273", "C9D4E0", "A4372A"
FONT = "Segoe UI"


def colore(c):
    return RGBColor.from_string(c)


def nuova():
    p = Presentation()
    p.slide_width, p.slide_height = Inches(13.333), Inches(7.5)
    tema = next(r.target_part for r in p.slide_master.part.rels.values() if r.reltype.endswith("/theme"))
    x = etree.fromstring(tema.blob)
    a = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
    for f in x.iter(a + "majorFont", a + "minorFont"):
        f.find(a + "latin").set("typeface", FONT)
    for nome, c in (("dk2", NOTTE), ("lt2", CIELO), ("accent1", ADRIATICO), ("accent2", ORO), ("accent3", NOTTE), ("hlink", ADRIATICO)):
        n = next(x.iter(a + nome))
        for figlio in list(n):
            n.remove(figlio)
        etree.SubElement(n, a + "srgbClr").set("val", c)
    tema._blob = etree.tostring(x, xml_declaration=True, encoding="UTF-8", standalone=True)
    titolo = next(s for s in p.slide_layouts[5].placeholders if s.placeholder_format.type == 1)
    titolo.left, titolo.top, titolo.width, titolo.height = Inches(.6), Inches(.38), Inches(12.1), Inches(.95)
    titolo.text_frame.margin_left = titolo.text_frame.margin_right = 0
    for s in list(p.slide_layouts[5].placeholders):
        if s.placeholder_format.type != 1:
            s._element.getparent().remove(s._element)
    return p


def _corre(par, testo, dim, col, grassetto):
    """«**parola**» nel testo = grassetto."""
    for i, pezzo in enumerate(testo.split("**")):
        if pezzo:
            r = par.add_run()
            r.text = pezzo
            r.font.size, r.font.bold, r.font.color.rgb = Pt(dim), grassetto or i % 2 == 1, colore(col)


def scrivi(tf, righe, dim=18, col=TESTO, grassetto=False, al=PP_ALIGN.LEFT, spazio=6, punti=False, interlinea=None):
    tf.word_wrap = True
    for i, riga in enumerate([righe] if isinstance(righe, str) else righe):
        par = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        par.alignment, par.space_after = al, Pt(spazio)
        if interlinea:
            par.line_spacing = interlinea
        _corre(par, riga, dim, col, grassetto)
        if punti:
            pr = par._p.get_or_add_pPr()
            pr.set("marL", "228600")
            pr.set("indent", "-228600")
            for tag, att in (("a:buClr", None), ("a:buFont", {"typeface": "Arial"}), ("a:buChar", {"char": "•"})):
                e = etree.SubElement(pr, qn(tag), att or {})
                if att is None:
                    etree.SubElement(e, qn("a:srgbClr")).set("val", ADRIATICO)


class Pagina:
    def __init__(self, prs, titolo, chi, sfondo=BIANCO):
        self.s = prs.slides.add_slide(prs.slide_layouts[5])
        self.s.background.fill.solid()
        self.s.background.fill.fore_color.rgb = colore(sfondo)
        t = self.s.shapes.title.text_frame
        t.vertical_anchor = MSO_ANCHOR.MIDDLE
        scrivi(t, titolo, 28, NOTTE, True, spazio=0, interlinea=.92)
        self.testo(.6, 7.02, 8, .3, chi, 12, GRIGIO)
        self.testo(11.7, 7.02, 1.03, .3, str(len(prs.slides)), 12, GRIGIO, al=PP_ALIGN.RIGHT)

    def testo(self, x, y, w, h, righe, dim=18, col=TESTO, grassetto=False, al=PP_ALIGN.LEFT, centro=False, **k):
        b = self.s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
        tf = b.text_frame
        tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
        if centro:
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        scrivi(tf, righe, dim, col, grassetto, al, **k)
        return b

    def riquadro(self, x, y, w, h, righe="", dim=16, fondo=TENUE, col=TESTO, bordo=None, grassetto=False, al=PP_ALIGN.CENTER,
                 alto=False, forma=MSO_SHAPE.ROUNDED_RECTANGLE, margine=.14, **k):
        r = self.s.shapes.add_shape(forma, Inches(x), Inches(y), Inches(w), Inches(h))
        if forma == MSO_SHAPE.ROUNDED_RECTANGLE:
            r.adjustments[0] = min(.09 / min(w, h), .5)
        r.shadow.inherit = False
        r.fill.solid()
        r.fill.fore_color.rgb = colore(fondo)
        if bordo:
            r.line.color.rgb, r.line.width = colore(bordo), Pt(1.25)
        else:
            r.line.fill.background()
        tf = r.text_frame
        tf.margin_left = tf.margin_right = Inches(margine)
        tf.margin_top = tf.margin_bottom = Inches(.07)
        tf.vertical_anchor = MSO_ANCHOR.TOP if alto else MSO_ANCHOR.MIDDLE
        if righe:
            scrivi(tf, righe, dim, col, grassetto, al, **({"spazio": 2} | k))
        return r

    def freccia(self, a, b, lato_a=3, lato_b=1, col=GRIGIO, spesso=1.75, doppia=False, dritta=True):
        """Lati: 0 sopra, 1 sinistra, 2 sotto, 3 destra. Il connettore resta agganciato se si spostano i riquadri."""
        c = self.s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT if dritta else MSO_CONNECTOR.ELBOW, 0, 0, 0, 0)
        c.begin_connect(a, lato_a)
        c.end_connect(b, lato_b)
        c.line.color.rgb, c.line.width = colore(col), Pt(spesso)
        ln = c.line._get_or_add_ln()
        if doppia:
            etree.SubElement(ln, qn("a:headEnd")).set("type", "triangle")
        etree.SubElement(ln, qn("a:tailEnd")).set("type", "triangle")
        return c

    def immagine(self, file, x, y, w, descrizione, bordo=True):
        i = self.s.shapes.add_picture(str(file), Inches(x), Inches(y), width=Inches(w))
        i._element.nvPicPr.cNvPr.set("descr", descrizione)
        if bordo:
            i.line.color.rgb, i.line.width = colore(BORDO), Pt(1)
        return i

    def tabella(self, x, y, larghezze, righe, dim=14, alt=.5, testa=True, colori=None):
        g = self.s.shapes.add_table(len(righe), len(larghezze), Inches(x), Inches(y), Inches(sum(larghezze)), Inches(.5 * len(righe)))
        t = g.table
        g._element.graphic.graphicData.tbl.tblPr.find(qn("a:tableStyleId")).text = "{2D5ABB26-0587-4C30-8999-92F81FD0307C}"
        t.first_row, t.horz_banding = testa, False
        for j, w in enumerate(larghezze):
            t.columns[j].width = Inches(w)
        for i, riga in enumerate(righe):
            t.rows[i].height = Inches(min(alt, .5) if testa and i == 0 else alt)
            for j, v in enumerate(riga):
                c = t.cell(i, j)
                c.vertical_anchor = MSO_ANCHOR.MIDDLE
                c.margin_left = c.margin_right = Inches(.1)
                c.margin_top = c.margin_bottom = Inches(.04)
                c.fill.solid()
                intesta = testa and i == 0
                c.fill.fore_color.rgb = colore(NOTTE if intesta else BIANCO)
                scrivi(c.text_frame, v, dim, BIANCO if intesta else (colori or {}).get((i, j), TESTO), intesta, spazio=0)
                pr = c._tc.get_or_add_tcPr()
                ln = etree.Element(qn("a:lnB"), w="9525")
                etree.SubElement(etree.SubElement(ln, qn("a:solidFill")), qn("a:srgbClr")).set("val", BORDO)
                pr.insert(0, ln)
        return t

    def note(self, testo):
        self.s.notes_slide.notes_text_frame.text = testo


def poligono(pagina, punti, x, y, scala, col):
    """Disegno a punti (il profilo dei monti e del mare del sito)."""
    f = pagina.s.shapes.build_freeform(int(punti[0][0] * 1000), int(punti[0][1] * 1000), scale=scala * 914.4)
    f.add_line_segments([(int(a * 1000), int(b * 1000)) for a, b in punti[1:]], close=True)
    s = f.convert_to_shape(Inches(x), Inches(y))
    s.fill.solid()
    s.fill.fore_color.rgb = colore(col)
    s.line.fill.background()
    s.shadow.inherit = False
    return s
