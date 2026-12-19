"""Makes the Navigator menu wheel pictures (MosquitoCrew v0.26; v0.27: 9 slices, 420 px).

wheel_0.png = no slice highlighted, wheel_1..9.png = slice 1..9 highlighted
(clockwise from the top, the same order as the menu buttons).
Run again to change the look:  py make_wheel.py --opacity 10
Needs Pillow (py -m pip install pillow).
"""
import argparse, math, os
from PIL import Image, ImageDraw

p = argparse.ArgumentParser()
p.add_argument("--opacity", type=float, default=10, help="slice fill, percent (default 10)")
p.add_argument("--lines", type=float, default=30, help="rim and divider lines, percent (default 30)")
p.add_argument("--highlight", type=float, default=30, help="highlighted slice, percent (default 30)")
p.add_argument("--size", type=int, default=420, help="must match WH.D in the hook")
p.add_argument("--slices", type=int, default=9, help="must match WHEEL_SLOTS in the hook")
p.add_argument("--hub", type=int, default=64, help="hub radius, px")
p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
a = p.parse_args()

S = 4                                   # supersampling for smooth edges
N, D = a.slices, a.size * S
R, HUB, LINE, RIM = D / 2 - 2 * S, a.hub * S, 3 * S, 5 * S
C = D / 2
alpha = lambda pct: max(0, min(255, round(255 * pct / 100)))
FILL = (30, 34, 26, alpha(a.opacity))      # dark olive, like the Jester wheel
HUBC = (8, 8, 10, alpha(a.opacity))
LINEC = (8, 8, 10, alpha(a.lines))
HL = (224, 160, 0, alpha(a.highlight))     # amber, same as the box-layout highlight

def wheel(hl):
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    box = [C - R, C - R, C + R, C + R]
    d.ellipse(box, fill=FILL)
    if hl:
        # slice hl is centred on (hl-1)*360/N deg clockwise from the top; PIL angles: 0 = 3 o'clock, clockwise
        mid = (hl - 1) * 360 / N - 90
        d.pieslice(box, mid - 180 / N, mid + 180 / N, fill=HL)
    for k in range(N):                      # dividers between slices
        ang = math.radians((k + 0.5) * 360 / N - 90)
        d.line([(C + HUB * math.cos(ang), C + HUB * math.sin(ang)),
                (C + R * math.cos(ang), C + R * math.sin(ang))], fill=LINEC, width=LINE)
    d.ellipse(box, outline=LINEC, width=RIM)
    hb = [C - HUB, C - HUB, C + HUB, C + HUB]
    d.ellipse(hb, fill=(0, 0, 0, 0))
    d.ellipse(hb, fill=HUBC, outline=LINEC, width=LINE)
    return im.resize((a.size, a.size), Image.LANCZOS)

# the hub is cleared before it is filled so its opacity doesn't add to the slice fill
for hl in range(N + 1):
    wheel(hl).save(os.path.join(a.out, f"wheel_{hl}.png"), optimize=True)
print(f"wrote wheel_0..{N}.png to", a.out)
