"""보이지 않는 계단 — 최종 보고서 v2: 원고.md → docx (python-docx).

사용: python make_docx.py 원고.md "<출력>.docx"
원고 문법: %TITLE / %SUBTITLE / %META (표지), # / ## (제목), - (글머리표), | (표),
%FIG 경로 | 캡션 (그림), %EQ 식 (가운데 수식 줄), > (회색 메모), 빈 줄 = 문단 구분.
"""
import os
import sys

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

SRC, OUT = sys.argv[1], sys.argv[2]
BASE = os.path.dirname(os.path.abspath(SRC))
KO = "맑은 고딕"
GRAY = RGBColor(0x55, 0x5B, 0x63)
HEAD_FILL = "E8ECF1"

doc = Document()
sec = doc.sections[0]
sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.3)
sec.top_margin = sec.bottom_margin = Cm(2.2)


def set_font(style, size, bold=False, color=None):
    style.font.name = KO
    style.font.size = Pt(size)
    style.font.bold = bold
    if color is not None:
        style.font.color.rgb = color
    rpr = style.element.get_or_add_rPr()
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.append(rf)
    for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rf.set(qn(a), KO)


st = doc.styles
set_font(st["Normal"], 10.5)
st["Normal"].paragraph_format.space_after = Pt(6)
st["Normal"].paragraph_format.line_spacing = 1.4
for name, size, before, after in (("Title", 26, 0, 8), ("Heading 1", 15, 20, 8), ("Heading 2", 12, 12, 6)):
    set_font(st[name], size, True, RGBColor(0x1F, 0x2A, 0x37))
    pf = st[name].paragraph_format
    pf.space_before, pf.space_after, pf.keep_with_next = Pt(before), Pt(after), True
set_font(st["List Bullet"], 10.5)
st["List Bullet"].paragraph_format.space_after = Pt(3)
st["List Bullet"].paragraph_format.line_spacing = 1.35
set_font(st["Caption"], 9, False, GRAY)
st["Caption"].font.italic = False


def field(paragraph, instr):
    r = paragraph.add_run()
    for tag, txt in (("begin", None), (None, instr), ("separate", None), ("end", None)):
        if tag:
            e = OxmlElement("w:fldChar")
            e.set(qn("w:fldCharType"), tag)
        else:
            e = OxmlElement("w:instrText")
            e.set(qn("xml:space"), "preserve")
            e.text = txt
        r._r.append(e)


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    s = OxmlElement("w:shd")
    s.set(qn("w:val"), "clear")
    s.set(qn("w:color"), "auto")
    s.set(qn("w:fill"), fill)
    tcPr.append(s)


def add_text(p, text, size=None, bold=False, color=None):
    r = p.add_run(text)
    if size:
        r.font.size = Pt(size)
    r.bold = bold
    if color is not None:
        r.font.color.rgb = color
    return r


lines = open(SRC, encoding="utf-8").read().splitlines()

# ---- 표지 -------------------------------------------------------------------
title = next(l[7:] for l in lines if l.startswith("%TITLE "))
subtitle = next(l[10:] for l in lines if l.startswith("%SUBTITLE "))
metas = [l[6:] for l in lines if l.startswith("%META ")]
for _ in range(6):
    doc.add_paragraph()
p = doc.add_paragraph(style="Title")
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_text(p, title)
p = doc.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_text(p, subtitle, 13, False, GRAY)
for _ in range(10):
    doc.add_paragraph()
for m in metas:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    add_text(p, m, 11)

# 본문 구역: 쪽 번호
body = doc.add_section(WD_SECTION.NEW_PAGE)
body.footer.is_linked_to_previous = False
fp = body.footer.paragraphs[0]
fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
field(fp, "PAGE")
sec.footer.is_linked_to_previous = False

# 목차
p = doc.add_paragraph()
add_text(p, "목차", 15, True, RGBColor(0x1F, 0x2A, 0x37))
field(doc.add_paragraph(), 'TOC \\o "1-2" \\h \\z \\u')
doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

# ---- 본문 -------------------------------------------------------------------
fig_w = {"world1_위에서.jpg": 11.0, "한칸_사람_추락_602.png": 16.0}


def flush_table(rows):
    cells = [[c.strip() for c in r.strip().strip("|").split("|")] for r in rows]
    sep = cells[1]
    right = [s.endswith(":") for s in sep]
    data = [cells[0]] + cells[2:]
    t = doc.add_table(rows=len(data), cols=len(data[0]))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(data):
        for j, txt in enumerate(row):
            c = t.cell(i, j)
            c.text = ""
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.15
            if right[j] and i > 0:
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
            add_text(p, txt, 9, bold=(i == 0))
            if i == 0:
                shade(c, HEAD_FILL)
    # 열 너비: 글자 수에 비례 (최소 1.6 cm), 본문 폭 16.4 cm
    ncol = len(data[0])
    lens = [max(min(len(r[j]), 40) for r in data) + 4 for j in range(ncol)]
    tot = sum(lens)
    widths = [max(Cm(1.6), int(Cm(16.4) * L / tot)) for L in lens]
    t.autofit = False
    for row in t.rows:
        for j, c in enumerate(row.cells):
            c.width = widths[j]
    for row in t.rows:  # 행이 쪽 경계에서 갈라지지 않게
        cs = OxmlElement("w:cantSplit")
        cs.set(qn("w:val"), "true")
        row._tr.get_or_add_trPr().append(cs)
    # 머리글 행 반복
    trPr = t.rows[0]._tr.get_or_add_trPr()
    h = OxmlElement("w:tblHeader")
    h.set(qn("w:val"), "true")
    trPr.append(h)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


para, table = [], []
for raw in lines + [""]:
    line = raw.rstrip()
    if table and not line.startswith("|"):
        flush_table(table)
        table = []
    if line.startswith("%TITLE") or line.startswith("%SUBTITLE") or line.startswith("%META"):
        continue
    if line.startswith("|"):
        table.append(line)
        continue
    if not line:
        if para:
            doc.add_paragraph(" ".join(para))
            para = []
        continue
    if line.startswith("# "):
        doc.add_heading(line[2:], level=1)
    elif line.startswith("## "):
        doc.add_heading(line[3:], level=2)
    elif line.startswith("- "):
        doc.add_paragraph(line[2:], style="List Bullet")
    elif line.startswith("> "):
        p = doc.add_paragraph()
        add_text(p, line[2:], 9, color=GRAY)
    elif line.startswith("%EQ "):
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(8)
        r = add_text(p, line[4:], 10.5)
        r.font.name = "Cambria Math"
        r._r.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), KO)
    elif line.startswith("%FIG "):
        path, cap = [x.strip() for x in line[5:].split("|", 1)]
        full = os.path.normpath(os.path.join(BASE, path))
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.add_run().add_picture(full, width=Cm(fig_w.get(os.path.basename(full), 12.5)))
        c = doc.add_paragraph(cap, style="Caption")
        c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.space_after = Pt(10)
    else:
        para.append(line)

# 큰 세로 그림이 한 쪽을 넘지 않게: 비교 그림은 높이 기준으로 줄인다
for shape in doc.inline_shapes:
    if shape.height > Cm(19):
        ratio = Cm(19) / shape.height
        shape.width = int(shape.width * ratio)
        shape.height = Cm(19)

doc.save(OUT)
print("saved")
