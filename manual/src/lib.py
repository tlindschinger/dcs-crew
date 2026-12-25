"""Small helper layer over python-docx for the DCSCrew manual."""
import re, os
from docx import Document
from docx.shared import Pt, Cm, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
from PIL import Image

SHOTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "screenshots")
ACCENT = RGBColor(0x1F, 0x3A, 0x5F)      # dark navy
GREY = RGBColor(0x55, 0x55, 0x55)
BODY = "Arial"
MONO = "Courier New"


def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    sh = OxmlElement("w:shd")
    sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcolor)
    tcPr.append(sh)


def cell_borders(cell, color="000000", sz=8, sides=("top", "left", "bottom", "right")):
    tcPr = cell._tc.get_or_add_tcPr()
    b = OxmlElement("w:tcBorders")
    for s in ("top", "left", "bottom", "right"):
        e = OxmlElement("w:" + s)
        if s in sides:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), color)
        else:
            e.set(qn("w:val"), "nil")
        b.append(e)
    tcPr.append(b)


def table_borders(tbl, color="808080", sz=4, inside=True):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for s in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + s)
        if s.startswith("inside") and not inside:
            e.set(qn("w:val"), "nil")
        else:
            e.set(qn("w:val"), "single"); e.set(qn("w:sz"), str(sz)); e.set(qn("w:color"), color)
        b.append(e)
    tblPr.append(b)


def no_borders(tbl):
    tblPr = tbl._tbl.tblPr
    b = OxmlElement("w:tblBorders")
    for s in ("top", "left", "bottom", "right", "insideH", "insideV"):
        e = OxmlElement("w:" + s); e.set(qn("w:val"), "nil"); b.append(e)
    tblPr.append(b)


def keep_next(p):
    p.paragraph_format.keep_with_next = True


def repeat_header(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:tblHeader"); e.set(qn("w:val"), "true"); trPr.append(e)


def cant_split(row):
    trPr = row._tr.get_or_add_trPr()
    e = OxmlElement("w:cantSplit"); e.set(qn("w:val"), "true"); trPr.append(e)


TOKEN = re.compile(r"(\*\*.+?\*\*|`.+?`|https?://\S+)")


def hyperlink(p, url, size=None):
    part = p.part
    rid = part.relate_to(url, "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink", is_external=True)
    h = OxmlElement("w:hyperlink"); h.set(qn("r:id"), rid)
    r = OxmlElement("w:r"); rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color"); c.set(qn("w:val"), "1F5FAF"); rPr.append(c)
    u = OxmlElement("w:u"); u.set(qn("w:val"), "single"); rPr.append(u)
    if size:
        sz = OxmlElement("w:sz"); sz.set(qn("w:val"), str(int(size * 2))); rPr.append(sz)
    r.append(rPr); t = OxmlElement("w:t"); t.text = url; t.set(qn("xml:space"), "preserve"); r.append(t)
    h.append(r); p._p.append(h)


def add_runs(p, text, size=None, color=None, bold=False):
    for part in TOKEN.split(text):
        if not part:
            continue
        if part.startswith("http"):
            hyperlink(p, part, size); continue
        if part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2]); r.bold = True
        elif part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1]); r.font.name = MONO
            r._element.rPr.rFonts.set(qn("w:eastAsia"), MONO)
            r.font.size = Pt((size or 10) - 0.5)
        else:
            r = p.add_run(part)
            if bold: r.bold = True
        if size and not part.startswith("`"): r.font.size = Pt(size)
        if color is not None: r.font.color.rgb = color
    return p


class Manual:
    def __init__(self):
        self.d = Document()
        self.fig = 0
        self.headings = []   # (level, text)
        self.figures = []    # (num, file, caption)
        self._setup()

    # ---------- setup ----------
    def _setup(self):
        d = self.d
        sec = d.sections[0]
        sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
        sec.left_margin = sec.right_margin = Cm(2.2)
        sec.top_margin = Cm(2.2); sec.bottom_margin = Cm(2.0)
        sec.header_distance = Cm(1.0); sec.footer_distance = Cm(1.0)
        st = d.styles
        n = st["Normal"]; n.font.name = BODY; n.font.size = Pt(10)
        n.element.rPr.rFonts.set(qn("w:eastAsia"), BODY)
        n.paragraph_format.space_after = Pt(5); n.paragraph_format.line_spacing = 1.12
        for lvl, size, before, after in ((1, 17, 0, 10), (2, 13, 14, 5), (3, 11, 10, 4)):
            h = st["Heading %d" % lvl]
            h.font.name = BODY; h.font.size = Pt(size); h.font.bold = True
            h.font.color.rgb = ACCENT; h.font.italic = False
            rpr = h.element.get_or_add_rPr(); rf = rpr.find(qn("w:rFonts"))
            if rf is None:
                rf = OxmlElement("w:rFonts"); rpr.append(rf)
            for a in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
                rf.set(qn(a), BODY)
            for a in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
                if rf.get(qn(a)) is not None: del rf.attrib[qn(a)]
            pf = h.paragraph_format
            pf.space_before = Pt(before); pf.space_after = Pt(after); pf.keep_with_next = True
        for name in ("List Bullet", "List Number"):
            s = st[name]; s.font.name = BODY; s.font.size = Pt(10)
            s.paragraph_format.space_after = Pt(3)

    def header_footer(self, sec):
        sec.different_first_page_header_footer = True
        from docx.shared import Inches
        hp = sec.header.paragraphs[0]; hp.text = ""
        hp.paragraph_format.tab_stops.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CLEAR)
        hp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.CLEAR)
        hp.paragraph_format.tab_stops.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT)
        add_runs(hp, "DCSCrew User Manual\tVersion 1.0 Public Release", size=8, color=GREY)
        self._bottom_rule(hp)
        fp = sec.footer.paragraphs[0]; fp.text = ""
        fp.paragraph_format.tab_stops.add_tab_stop(Inches(3.25), WD_TAB_ALIGNMENT.CLEAR)
        fp.paragraph_format.tab_stops.add_tab_stop(Inches(6.5), WD_TAB_ALIGNMENT.CLEAR)
        fp.paragraph_format.tab_stops.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT)
        add_runs(fp, "Applies to DCSCrew 1.0\tPage ", size=8, color=GREY)
        self._field(fp, "PAGE", size=8)

    def _bottom_rule(self, p):
        pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr"); e = OxmlElement("w:bottom")
        e.set(qn("w:val"), "single"); e.set(qn("w:sz"), "4"); e.set(qn("w:color"), "808080"); e.set(qn("w:space"), "2")
        b.append(e); pPr.append(b)

    def _field(self, p, code, size=8, result="1"):
        def fc(t):
            r = p.add_run(); r.font.size = Pt(size); e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e); return r
        fc("begin")
        r = p.add_run(); r.font.size = Pt(size); it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = " %s " % code; r._r.append(it)
        fc("separate")
        r = p.add_run(result); r.font.size = Pt(size); r.font.color.rgb = GREY
        fc("end")

    # ---------- text ----------
    def h(self, level, text, page_break=None):
        if page_break is None: page_break = (level == 1)
        if page_break and self.d.paragraphs:
            self.pagebreak()
        p = self.d.add_heading(text, level)
        self.headings.append((level, text))
        return p

    def pagebreak(self):
        p = self.d.add_paragraph(); p.paragraph_format.space_after = Pt(0)
        p.add_run().add_break(WD_BREAK.PAGE)

    def p(self, text, **kw):
        p = self.d.add_paragraph(); add_runs(p, text, **kw); return p

    def bullets(self, items):
        for t in items:
            p = self.d.add_paragraph(style="List Bullet"); add_runs(p, t)

    def steps(self, items, intro=None):
        """Numbered procedure steps, numbered by hand so every procedure restarts at 1."""
        if intro:
            keep_next(self.p("**" + intro + "**"))
        for i, t in enumerate(items, 1):
            p = self.d.add_paragraph()
            pf = p.paragraph_format; pf.left_indent = Cm(0.9); pf.first_line_indent = Cm(-0.6)
            pf.space_after = Pt(3)
            pf.tab_stops.add_tab_stop(Cm(0.9))
            add_runs(p, "%d.\t%s" % (i, t))

    def mono(self, lines, size=8.5):
        t = self.d.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = t.rows[0].cells[0]; shade(c, "F2F4F7"); cell_borders(c, "B0B8C4", 4)
        cant_split(t.rows[0])
        c.paragraphs[0].text = ""
        first = True
        for ln in lines:
            p = c.paragraphs[0] if first else c.add_paragraph(); first = False
            p.paragraph_format.space_after = Pt(0); p.paragraph_format.line_spacing = 1.0
            r = p.add_run(ln); r.font.name = MONO; r.font.size = Pt(size)
            r._element.rPr.rFonts.set(qn("w:eastAsia"), MONO)
        self.spacer()

    def spacer(self, pt=4):
        p = self.d.add_paragraph(); p.paragraph_format.space_after = Pt(0)
        r = p.add_run(""); p.paragraph_format.line_spacing = Pt(pt)

    def box(self, kind, text):
        colors = {"NOTE": ("1F3A5F", "EEF2F7"), "CAUTION": ("B26B00", "FFF6E5"), "WARNING": ("B00020", "FDECEE")}
        line, fill = colors[kind]
        t = self.d.add_table(rows=2, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        no_borders(t)
        hc, bc = t.rows[0].cells[0], t.rows[1].cells[0]
        for c in (hc, bc): cell_borders(c, line, 12)
        shade(hc, line); shade(bc, fill)
        for r in t.rows: cant_split(r)
        hp = hc.paragraphs[0]; hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        hp.paragraph_format.space_after = Pt(1); hp.paragraph_format.space_before = Pt(1)
        keep_next(hp)
        rr = hp.add_run(kind); rr.bold = True; rr.font.size = Pt(10); rr.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        paras = text if isinstance(text, list) else [text]
        for i, tx in enumerate(paras):
            bp = bc.paragraphs[0] if i == 0 else bc.add_paragraph()
            bp.paragraph_format.space_after = Pt(3); bp.paragraph_format.space_before = Pt(2)
            add_runs(bp, tx)
        self.spacer(6)

    def table(self, header, rows, widths, size=9, head_fill="1F3A5F"):
        t = self.d.add_table(rows=1, cols=len(header)); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        table_borders(t)
        hr = t.rows[0]; repeat_header(hr); cant_split(hr)
        for i, txt in enumerate(header):
            c = hr.cells[i]; shade(c, head_fill); c.paragraphs[0].text = ""
            p = c.paragraphs[0]; p.paragraph_format.space_after = Pt(1); keep_next(p)
            r = p.add_run(txt); r.bold = True; r.font.size = Pt(size); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        for ri, row in enumerate(rows):
            cells = t.add_row().cells; cant_split(t.rows[-1])
            for i, txt in enumerate(row):
                c = cells[i]
                if ri % 2 == 1: shade(c, "F3F5F8")
                for j, part in enumerate(str(txt).split("\n")):
                    p = c.paragraphs[0] if j == 0 else c.add_paragraph()
                    p.paragraph_format.space_after = Pt(1); p.paragraph_format.line_spacing = 1.0
                    add_runs(p, part, size=size)
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Cm(w)
        self.spacer(6)
        return t

    # ---------- figures ----------
    def _img_size(self, fn, width_cm, max_h_cm):
        im = Image.open(os.path.join(SHOTS, fn)); w, h = im.size
        hc = width_cm * h / w
        if hc > max_h_cm:
            width_cm = max_h_cm * w / h
        return width_cm

    def _caption(self, par_container, text):
        p = par_container.add_paragraph() if par_container is not None else self.d.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(8)
        add_runs(p, text, size=8.5, color=GREY)
        return p

    def figure(self, fn, caption, width=15.5, max_h=11.5):
        self.fig += 1; num = self.fig
        self.figures.append((num, fn, caption))
        p = self.d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(2); keep_next(p)
        p.add_run().add_picture(os.path.join(SHOTS, fn), width=Cm(self._img_size(fn, width, max_h)))
        self._caption(None, "**Figure %d** - %s" % (num, caption))
        return num

    def placeholder(self, caption, height=6):
        self.fig += 1; num = self.fig
        self.figures.append((num, None, caption))
        t = self.d.add_table(rows=1, cols=1); t.alignment = WD_TABLE_ALIGNMENT.CENTER
        c = t.rows[0].cells[0]; cell_borders(c, "808080", 6); shade(c, "F7F7F7")
        c.width = Cm(12)
        tr = t.rows[0]._tr.get_or_add_trPr(); hh = OxmlElement("w:trHeight")
        hh.set(qn("w:val"), str(int(height * 567))); hh.set(qn("w:hRule"), "exact"); tr.append(hh)
        p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(height * 12)
        add_runs(p, "Screenshot to follow", size=10, color=GREY)
        self._caption(None, "**Figure %d** - %s" % (num, caption))
        return num

    def figures_row(self, items, total=16.0, max_h=9.0):
        """items: list of (file, caption). Side-by-side figures in a borderless table."""
        n = len(items)
        t = self.d.add_table(rows=1, cols=n); t.alignment = WD_TABLE_ALIGNMENT.CENTER; no_borders(t)
        cant_split(t.rows[0])
        nums = []
        for i, (fn, cap) in enumerate(items):
            self.fig += 1; num = self.fig; nums.append(num)
            self.figures.append((num, fn, cap))
            c = t.rows[0].cells[i]; c.width = Cm(total / n)
            p = c.paragraphs[0]; p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.space_after = Pt(2)
            w = self._img_size(fn, total / n - 0.6, max_h)
            p.add_run().add_picture(os.path.join(SHOTS, fn), width=Cm(w))
            self._caption(c, "**Figure %d** - %s" % (num, cap))
        self.spacer(4)
        return nums

    # ---------- TOC ----------
    def toc(self, pages):
        """Static TOC inside a Word TOC field (Word can update it; the cached text shows in any viewer)."""
        entries = [(l, t) for (l, t) in self.headings_plan if l <= 2]
        first = True
        paras = []
        for i, (lvl, text) in enumerate(entries):
            p = self.d.add_paragraph()
            pf = p.paragraph_format
            pf.tab_stops.add_tab_stop(Cm(16.5), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            pf.space_after = Pt(0); pf.space_before = Pt(4 if lvl == 1 else 0); pf.line_spacing = 1.0
            pf.left_indent = Cm(0 if lvl == 1 else 0.8)
            if i == 0:
                self._fld(p, "begin"); r = p.add_run(); it = OxmlElement("w:instrText")
                it.set(qn("xml:space"), "preserve"); it.text = ' TOC \\o "1-2" \\h \\z \\u '; r._r.append(it)
                self._fld(p, "separate")
            r = p.add_run("%s\t%s" % (text, pages.get(text, ""))); r.font.size = Pt(9.5 if lvl == 1 else 9)
            if lvl == 1: r.bold = True
            paras.append(p)
        self._fld(paras[-1], "end")

    def _fld(self, p, t):
        r = p.add_run(); e = OxmlElement("w:fldChar"); e.set(qn("w:fldCharType"), t); r._r.append(e)
