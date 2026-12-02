import sys, datetime as dt, calendar, copy
from pptx import Presentation
from pptx.util import Inches, Pt, Emu
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION, XL_MARKER_STYLE, XL_LABEL_POSITION, XL_TICK_LABEL_POSITION
from pptx.oxml.ns import qn
from lxml import etree

FONT = "맑은 고딕"
def rgb(h): return RGBColor.from_string(h)
NAVY, BLUE, LIGHT, DARK, GRAY, LINE = rgb("0C447C"), rgb("185FA5"), rgb("E6F1FB"), rgb("2C2C2A"), rgb("5F5E5A"), rgb("B4B2A9")
WHITE, RED, ORANGE = rgb("FFFFFF"), rgb("C00000"), rgb("E46C0A")
PLAN_C, DONE_C, DELAY_C = rgb("BDD7EE"), rgb("185FA5"), rgb("E06666")
SIG = {"지연": ("F8D7DA", "C00000"), "주의": ("FFF3CD", "9C6500"), "정상": ("D4EDDA", "1E7B34"), "완료": ("D6E4F0", "0C447C")}

prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BL = prs.slide_layouts[6]
PAGE = [0]

# ---------------- helpers ----------------
def para(tf, text, size, color, bold=False, align=PP_ALIGN.LEFT, first=False, space=0):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    p.alignment = align; p.space_before = Pt(space)
    r = p.add_run(); r.text = text
    f = r.font; f.name, f.size, f.bold, f.color.rgb = FONT, Pt(size), bold, color
    return p

def textbox(slide, x, y, w, h, anchor=None):
    tb = slide.shapes.add_textbox(x, y, w, h)
    tf = tb.text_frame; tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.02)
    if anchor: tf.vertical_anchor = anchor
    return tf

def new_slide(title, notes=None):
    s = prs.slides.add_slide(BL); PAGE[0] += 1
    tf = textbox(s, Inches(0.4), Inches(0.25), Inches(12.53), Inches(0.95), MSO_ANCHOR.MIDDLE)
    lines = title if isinstance(title, list) else [title]
    for i, ln in enumerate(lines):
        para(tf, ln, 18, DARK, bold=True, align=PP_ALIGN.CENTER, first=(i == 0))
    ln = s.shapes.add_connector(1, Inches(0.4), Inches(1.3), Inches(12.93), Inches(1.3))
    ln.line.color.rgb = LINE; ln.line.width = Pt(0.75)
    pg = textbox(s, Inches(12.2), Inches(7.12), Inches(0.75), Inches(0.3))
    para(pg, str(PAGE[0]), 9, GRAY, align=PP_ALIGN.RIGHT, first=True)
    if notes: s.notes_slide.notes_text_frame.text = notes
    return s

def heading(slide, x, y, w, text):
    hb = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, x, y, w, Inches(0.45))
    hb.adjustments[0] = 0.15
    hb.fill.solid(); hb.fill.fore_color.rgb = LIGHT
    hb.line.color.rgb = BLUE; hb.line.width = Pt(0.75)
    tf = hb.text_frame; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(tf, text, 14, NAVY, bold=True, align=PP_ALIGN.CENTER, first=True)

def sub3(slide, x, y, w, sub, detail=None, result=None, h=Inches(0.8)):
    tf = textbox(slide, x, y, w, h)
    para(tf, sub, 12, DARK, bold=True, first=True)
    if detail: para(tf, detail, 11, GRAY, space=2)
    if result: para(tf, result if result.startswith("—>") else "—> " + result, 11, BLUE, space=1)
    return tf

def vbox(slide, x, y, w, h, label):
    vb = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x, y, w, h)
    vb.fill.background(); vb.line.color.rgb = LINE; vb.line.width = Pt(0.75)
    vb.line.dash_style = MSO_LINE_DASH_STYLE.DASH
    t = vb.text_frame; t.word_wrap = True; t.vertical_anchor = MSO_ANCHOR.MIDDLE
    para(t, "[그림] " + label, 9, GRAY, align=PP_ALIGN.CENTER, first=True)

def box(slide, x, y, w, h, fill, line=None, shape=MSO_SHAPE.RECTANGLE):
    b = slide.shapes.add_shape(shape, x, y, w, h)
    if fill is None: b.fill.background()
    else: b.fill.solid(); b.fill.fore_color.rgb = fill
    if line is None: b.line.fill.background()
    else: b.line.color.rgb = line; b.line.width = Pt(0.75)
    b.shadow.inherit = False
    tf = b.text_frame; tf.word_wrap = True; tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.05); tf.margin_top = tf.margin_bottom = Inches(0.02)
    return b

def table(slide, x, y, w, colw, rows, row_h=0.36, font=10, hdr_fill=NAVY, aligns=None):
    nr, nc = len(rows), len(rows[0])
    gs = slide.shapes.add_table(nr, nc, x, y, w, Inches(row_h * nr))
    tbl = gs.table
    tblPr = gs._element.graphic.graphicData.tbl.tblPr
    tblPr.set("bandRow", "0"); tblPr.set("firstRow", "1")
    tot = sum(colw)
    for j, cw in enumerate(colw): tbl.columns[j].width = int(w * cw / tot)
    for i in range(nr):
        tbl.rows[i].height = Inches(row_h)
        for j in range(nc):
            c = tbl.cell(i, j); v = rows[i][j]
            c.margin_left = c.margin_right = Inches(0.04); c.margin_top = c.margin_bottom = Inches(0.01)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = c.text_frame; tf.word_wrap = True
            txt = "" if v is None else str(v)
            al = PP_ALIGN.CENTER
            if aligns and i > 0 and aligns[j] == "l": al = PP_ALIGN.LEFT
            p = tf.paragraphs[0]; p.alignment = al
            r = p.add_run(); r.text = txt
            r.font.name = FONT; r.font.size = Pt(font)
            c.fill.solid()
            if i == 0:
                c.fill.fore_color.rgb = hdr_fill; r.font.bold = True; r.font.color.rgb = WHITE
            else:
                c.fill.fore_color.rgb = WHITE; r.font.color.rgb = DARK
    return tbl

def set_cell(tbl, i, j, fill=None, color=None, bold=None, text=None, size=None):
    c = tbl.cell(i, j)
    if fill is not None: c.fill.solid(); c.fill.fore_color.rgb = fill if isinstance(fill, RGBColor) else rgb(fill)
    r = c.text_frame.paragraphs[0].runs
    if text is not None:
        if r: r[0].text = text
    for run in c.text_frame.paragraphs[0].runs:
        if color is not None: run.font.color.rgb = color if isinstance(color, RGBColor) else rgb(color)
        if bold is not None: run.font.bold = bold
        if size is not None: run.font.size = Pt(size)

def sig_cell(tbl, i, j, sig):
    if sig in SIG:
        set_cell(tbl, i, j, fill=SIG[sig][0], color=SIG[sig][1], bold=True)

def style_chart(ch, size=9, legend=True):
    ch.font.name = FONT; ch.font.size = Pt(size); ch.font.color.rgb = GRAY
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.BOTTOM; ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(size)

def chart_title(ch, text, size=11):
    ch.has_title = True
    tf = ch.chart_title.text_frame; tf.text = text
    r = tf.paragraphs[0].runs[0]; r.font.size = Pt(size); r.font.bold = True; r.font.name = FONT; r.font.color.rgb = DARK

def tick_skip(ch, n):
    cat = ch._chartSpace.find(".//" + qn("c:catAx"))
    el = etree.SubElement(cat, qn("c:tickLblSkip")); el.set("val", str(n))
    nm = cat.find(qn("c:noMultiLvlLbl"))
    if nm is not None: nm.addprevious(el)

def axis_max(ch):
    va = ch._chartSpace.find(".//" + qn("c:valAx"))
    va.find(qn("c:crosses")).set("val", "max")

def fmt(v):
    if v is None or v == "": return ""
    if isinstance(v, float):
        if abs(v) < 1: return f"{v:.2f}".rstrip("0").rstrip(".") if v else "0"
        return f"{v:.2f}".rstrip("0").rstrip(".")
    return str(v)


def save(OUT):
    prs.save(OUT)
    # thumbnail
    import subprocess, tempfile, os, zipfile, shutil, glob
    d = tempfile.mkdtemp()
    try:
        subprocess.run([sys.executable, "/root/.claude/skills/synced/5296dd1d-8ee1-4968-870b-206aa46652b6_42df8ede-18d5-4e97-9ed9-3d81346ba374/pptx/scripts/office/soffice.py",
                        "--headless", "--convert-to", "pdf", "--outdir", d, OUT], capture_output=True, timeout=180)
        pdf = glob.glob(os.path.join(d, "*.pdf"))
        if pdf:
            subprocess.run(["pdftoppm", "-jpeg", "-r", "30", "-f", "1", "-l", "1", "-singlefile", pdf[0], os.path.join(d, "t")])
            thumb = open(os.path.join(d, "t.jpg"), "rb").read()
            tmp = OUT + ".tmp"
            with zipfile.ZipFile(OUT) as zi, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zo:
                for itm in zi.infolist():
                    zo.writestr(itm, thumb if itm.filename == "docProps/thumbnail.jpeg" else zi.read(itm.filename))
            shutil.move(tmp, OUT)
    finally:
        shutil.rmtree(d, ignore_errors=True)
