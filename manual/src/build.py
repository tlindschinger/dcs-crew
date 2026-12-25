import sys, json, subprocess, os, re
sys.path.insert(0, os.path.dirname(__file__))
from lib import Manual
import content_a as A, content_b as B, content_c as C
OUT = os.environ.get("MANUAL_OUT", "/tmp/manual_build"); os.makedirs(OUT, exist_ok=True)
DOCX = OUT + "/DCSCrew_Manual_1.0.docx"

def build(plan, pages):
    m = Manual(); m.headings_plan = plan
    m.header_footer(m.d.sections[0])
    A.cover(m); A.revision(m)
    m.pagebreak()
    from lib import Pt, ACCENT
    p = m.d.add_paragraph(); r = p.add_run("Contents"); r.bold = True; r.font.size = Pt(15); r.font.color.rgb = ACCENT
    if plan: m.toc(pages)
    for f in (A.ch1, A.ch2, A.ch3, A.ch4, B.ch5, C.ch6, C.ch7, C.appendices): f(m)
    m.d.core_properties.title = "DCSCrew User Manual - Version 1.0 Public Release"
    m.d.core_properties.author = "Toni"
    m.d.save(DOCX)
    return m

def render():
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", OUT, DOCX], check=True, capture_output=True)
    return OUT + "/DCSCrew_Manual_1.0.pdf"

def find_pages(pdf, plan):
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    texts = [subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"], capture_output=True, text=True).stdout for i in range(1, n + 1)]
    pages, start = {}, 0
    # skip front matter: first chapter heading page
    for i, t in enumerate(texts):
        if re.search(r"^\s*1 Introduction\s*$", t, re.M) and "Contents" not in t: start = i; break
    cur = start
    for lvl, h in plan:
        if lvl > 2: continue
        pat = re.compile(r"^\s*" + re.escape(h) + r"\s*$", re.M)
        for i in range(cur, n):
            if pat.search(texts[i]): pages[h] = str(i + 1); cur = i; break
    return pages, n

m = build([], {})
plan = m.headings
build(plan, {h: "00" for _, h in plan})
pdf = render(); pages, n = find_pages(pdf, plan)
build(plan, pages); pdf = render(); pages2, n2 = find_pages(pdf, plan)
missing = [h for l, h in plan if l <= 2 and h not in pages2]
print("pages", n2, "stable", pages == pages2, "missing", missing)
json.dump(pages2, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "pages.json"), "w"), indent=0)
