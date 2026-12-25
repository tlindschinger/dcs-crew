# Toni's edited manual -> cautions in boxes, 1970s look, nothing under 10 pt. Usage: seventies.py UNPACKED_DIR
import re, sys, os, copy
D = sys.argv[1]; W = os.path.join(D, "word")
def rd(p): return open(os.path.join(W, p), encoding="utf-8").read()
def wr(p, s): open(os.path.join(W, p), "w", encoding="utf-8").write(s)

doc = rd("document.xml")
# ---------------------------------------------------------------- 1. loose cautions -> CAUTION boxes
# template: the first CAUTION box table in the document + its spacer paragraph
i = doc.index(">CAUTION<"); t0 = doc.rindex("<w:tbl>", 0, i); t1 = doc.index("</w:tbl>", i) + len("</w:tbl>")
TBL = doc[t0:t1]
sp = re.match(r"<w:p [^>]*>(?:(?!</w:p>).)*?w:line=\"120\" w:lineRule=\"exact\".*?</w:p>", doc[t1:], re.S)
SPACER = sp.group(0) if sp else ""
body_p = re.findall(r"<w:p [^>]*>(?:(?!</w:p>).)*?</w:p>", TBL, re.S)[-1]        # the text paragraph in row 2
def esc(s): return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
def box(texts):
    paras = []
    for t in texts:
        paras.append(re.sub(r"<w:r>.*</w:r>", "<w:r><w:t xml:space=\"preserve\">%s</w:t></w:r>" % esc(t), body_p, flags=re.S))
    nt = TBL.replace(body_p, "".join(paras))
    nt = re.sub(r' w14:paraId="[0-9A-F]+"', "", nt)                                # fresh ids from Word
    return nt + SPACER
def para_text(p): return "".join(re.findall(r"<w:t(?: [^>]*)?>([^<]*)</w:t>", p)).replace("&amp;", "&")
PARA = re.compile(r"<w:p [^>]*>(?:(?!<w:p[ >]).)*?</w:p>|<w:p>(?:(?!<w:p[ >]).)*?</w:p>", re.S)
paras = [(m.start(), m.end(), para_text(m.group(0))) for m in PARA.finditer(doc)]
edits = []
for k, (a, b, t) in enumerate(paras):
    s = t.strip()
    if re.match(r"(?i)^caution\s*:\s*$", s):                                          # "Caution:" then the text
        a2, b2, t2 = paras[k + 1]
        edits.append((a, b2, box([t2.strip()])))
    elif re.match(r"(?i)^caution\s*:\s*\S", s):
        rest = re.sub(r"(?i)^caution\s*:\s*", "", s); rest = rest[0].upper() + rest[1:]
        edits.append((a, b, box([rest])))
for a, b, new in sorted(edits, reverse=True):
    doc = doc[:a] + new + doc[b:]
print("caution boxes made:", len(edits))

# ---------------------------------------------------------------- 2. 1970s palette (earth tones)
PAL = {
    "1F3A5F": "5A3A22",   # navy -> walnut brown (heading text, table headers, cover)
    "1F5FAF": "8C4A1E",   # link / accent blue -> burnt sienna
    "D0DAE8": "E6D5B3",
    "F3F5F8": "F7F0DF",   # pale table rows -> cream
    "EEF2F7": "F1E6CC", "F2F4F7": "F3EAD5", "F7F7F7": "F7F0DF",
    "B00020": "A8321A",   # WARNING red -> 70s red-orange
    "FDECEE": "F8E1D6",
    "B26B00": "C88A12",   # CAUTION amber -> harvest gold
    "FFF6E5": "FAF0D4",
    "808080": "8A7860",   # grey rules -> warm grey
    "B0B8C4": "C8B596",
    "555555": "5C4A38",   # grey small text -> brown-grey
    "4F81BD": "8C4A1E", "17365D": "5A3A22", "1F497D": "5A3A22", "365F91": "5A3A22", "243F60": "5A3A22",
}
def recolor(s):
    return re.sub(r'(w:(?:color|fill|val)=")([0-9A-Fa-f]{6})(")', lambda m: m.group(1) + PAL.get(m.group(2).upper(), m.group(2)) + m.group(3), s)
# CAUTION label: dark text on gold (white on gold is hard to read)
doc = recolor(doc)
doc = re.sub(r'(<w:shd w:val="clear" w:color="auto" w:fill="C88A12"/></w:tcPr>.*?)<w:color w:val="FFFFFF"/>(</w:rPr><w:t>CAUTION</w:t>)',
             r'\1<w:color w:val="2B1A0C"/>\2', doc, flags=re.S)

# ---------------------------------------------------------------- 3. nothing under 10 pt
def min10(s):
    return re.sub(r'<w:(sz|szCs) w:val="(\d+)"/>', lambda m: '<w:%s w:val="%d"/>' % (m.group(1), max(20, int(m.group(2)))), s)
doc = min10(doc)
wr("document.xml", doc)
for part in os.listdir(W):
    if re.match(r"(header|footer)\d*\.xml$", part):
        wr(part, min10(recolor(rd(part))))

# ---------------------------------------------------------------- 4. fonts and heading style
st = recolor(min10(rd("styles.xml")))
BODY, HEAD = "Century Schoolbook", "Franklin Gothic Medium"
st = st.replace('<w:rFonts w:ascii="Arial" w:eastAsia="Arial" w:hAnsi="Arial"/>',
                '<w:rFonts w:ascii="%s" w:eastAsia="%s" w:hAnsi="%s" w:cs="%s"/>' % ((BODY,) * 4))
def restyle(sid, f):
    global st
    m = re.search(r'<w:style [^>]*w:styleId="%s".*?</w:style>' % sid, st, re.S)
    if m: st = st[:m.start()] + f(m.group(0)) + st[m.end():]
def head(s, caps=False, rule=False):
    s = re.sub(r'<w:rFonts [^>]*/>', '<w:rFonts w:ascii="%s" w:hAnsi="%s" w:cs="%s"/>' % ((HEAD,) * 3), s, count=1)
    s = s.replace("<w:b/><w:bCs/>", "")                       # the Medium weight is the heading weight
    if caps: s = s.replace("<w:color ", "<w:caps/><w:spacing w:val=\"10\"/><w:color ", 1)
    if rule and "<w:pBdr>" not in s:
        s = s.replace("<w:keepLines/>", '<w:keepLines/><w:pBdr><w:bottom w:val="single" w:sz="12" w:space="2" w:color="C88A12"/></w:pBdr>', 1)
    return s
restyle("Heading1", lambda s: head(s, caps=True, rule=True))
restyle("Heading2", head); restyle("Heading3", head); restyle("Title", head)
wr("styles.xml", st)
th = rd("theme/theme1.xml")
th = re.sub(r'(<a:majorFont>\s*<a:latin typeface=")[^"]*', r'\1' + HEAD, th)
th = re.sub(r'(<a:minorFont>\s*<a:latin typeface=")[^"]*', r'\1' + BODY, th)
wr("theme/theme1.xml", th)
print("done")

# ---------------------------------------------------------------- 5. cover: no blank page 2
doc = rd("document.xml")
m = re.search(r'(aircraft modules\.</w:t></w:r>)(</w:p>)(<w:p [^>]*><w:pPr><w:spacing w:after="0"/></w:pPr><w:r><w:br w:type="page"/></w:r></w:p>)', doc)
if m:
    doc = doc[:m.start()] + m.group(1) + '<w:r><w:br w:type="page"/></w:r>' + m.group(2) + doc[m.end():]
    wr("document.xml", doc); print("cover page break moved into the last cover paragraph")
