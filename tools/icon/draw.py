import cairocffi as cairo, math, sys
from PIL import Image
S = 344                     # 4 x 86, drawn large then scaled down
NAVY1, NAVY2 = (0.04, 0.16, 0.30), (0.02, 0.09, 0.19)
AMBER = (1.0, 0.66, 0.15)
WHITE = (0.95, 0.96, 0.98)

def rr(c, x, y, w, h, r):
    c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()

def base(c, state):
    m = 14
    rr(c, m, m, S - 2 * m, S - 2 * m, 40)
    g = cairo.LinearGradient(0, 0, 0, S)
    lift = 0.06 if state == "active" else 0
    g.add_color_stop_rgb(0, *[v + lift for v in NAVY1]); g.add_color_stop_rgb(1, *[v + lift for v in NAVY2])
    c.set_source(g); c.fill_preserve()
    if state == "select":
        c.set_source_rgb(0.62, 0.80, 0.90); c.set_line_width(10); c.stroke()
    else:
        c.new_path()

def headset(c, cx, cy, s, mic=True):
    c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.set_source_rgb(*WHITE); c.set_line_width(13 * s)
    c.arc(cx, cy + 6 * s, 62 * s, math.pi * 1.08, math.pi * 1.92); c.stroke()            # band
    for sx in (-1, 1):                                                                   # ear cups
        rr(c, cx + sx * 62 * s - 17 * s, cy - 8 * s, 34 * s, 58 * s, 14 * s); c.fill()
    if mic:                                                                              # boom mic
        c.set_source_rgb(*AMBER); c.set_line_width(9 * s)
        c.move_to(cx - 60 * s, cy + 46 * s); c.curve_to(cx - 58 * s, cy + 82 * s, cx - 30 * s, cy + 92 * s, cx - 4 * s, cy + 90 * s); c.stroke()
        c.arc(cx + 4 * s, cy + 90 * s, 11 * s, 0, 2 * math.pi); c.fill()

def wheel(c, cx, cy, r1, r2, n=8, gap=7):
    c.set_source_rgb(*AMBER)
    for i in range(n):
        a0 = math.radians(i * 360 / n - 90 - 180 / n + gap / 2); a1 = math.radians((i + 1) * 360 / n - 90 - 180 / n - gap / 2)
        c.new_path(); c.arc(cx, cy, r2, a0, a1); c.arc_negative(cx, cy, r1, a1, a0); c.close_path(); c.fill()

def text(c, t, cx, y, size, rgb):
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    xb, yb, w, h, _, _ = c.text_extents(t); c.move_to(cx - w / 2 - xb, y); c.set_source_rgb(*rgb); c.show_text(t)

def draw(variant, state):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(surf)
    base(c, state)
    if variant == "A":                       # headset over CREW
        headset(c, S / 2, 112, 1.25)
        text(c, "CREW", S / 2, 300, 74, AMBER)
    elif variant == "B":                     # wheel ring round a headset
        wheel(c, S / 2, S / 2, 112, 150)
        headset(c, S / 2, S / 2 - 22, 0.95)
    else:                                    # wheel ring, CREW inside
        wheel(c, S / 2, S / 2, 118, 152)
        text(c, "DCS", S / 2, S / 2 - 12, 50, WHITE)
        text(c, "CREW", S / 2, S / 2 + 52, 62, AMBER)
    return Image.frombuffer("RGBA", (S, S), bytes(surf.get_data()), "raw", "BGRA", 0, 1)

if __name__ == "__main__":
    out = sys.argv[1]
    for v in "ABC":
        for st in ("normal", "active", "select"):
            big = draw(v, st)
            big.resize((86, 86), Image.LANCZOS).save(f"{out}/{v}_{st}.png")
        draw(v, "normal").resize((38, 38), Image.LANCZOS).save(f"{out}/{v}_38.png")
