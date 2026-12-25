import cairocffi as cairo, math, sys, random
sys.path.insert(0, "/tmp/icon")
from draw import S, rr, AMBER, WHITE
from PIL import Image
NAVY = (0.02, 0.09, 0.19)

def map_bg(c, state):
    m = 14
    rr(c, m, m, S - 2 * m, S - 2 * m, 40); c.save(); c.clip()
    c.set_source_rgb(0.80, 0.76, 0.60); c.paint()                       # land
    random.seed(4)
    c.set_source_rgba(0.55, 0.68, 0.45, 0.55)                          # woods
    for cx, cy, r in ((70, 90, 55), (270, 60, 45), (250, 250, 60), (60, 280, 40)):
        c.new_path(); 
        for i in range(12):
            a = i / 12 * 2 * math.pi; rr_ = r * (0.8 + 0.3 * random.random())
            (c.move_to if i == 0 else c.line_to)(cx + rr_ * math.cos(a), cy + rr_ * math.sin(a))
        c.close_path(); c.fill()
    c.set_source_rgba(0.55, 0.40, 0.25, 0.45); c.set_line_width(2.5)  # contours
    for k in range(5):
        c.new_path(); r = 40 + k * 26
        c.save(); c.translate(250, 120); c.scale(1.3, 0.8); c.arc(0, 0, r, 0, 2 * math.pi); c.restore(); c.stroke()
    c.set_source_rgba(0.35, 0.35, 0.40, 0.25); c.set_line_width(2)      # grid
    for v in range(0, S, 86):
        c.move_to(v, 0); c.line_to(v, S); c.move_to(0, v); c.line_to(S, v); c.stroke()
    c.set_source_rgb(0.25, 0.50, 0.78); c.set_line_width(9)            # river
    c.move_to(-10, 210); c.curve_to(80, 170, 120, 260, 200, 220); c.curve_to(260, 190, 300, 230, 360, 200); c.stroke()
    c.set_source_rgb(0.80, 0.15, 0.45); c.set_line_width(7)            # route
    pts = [(40, 320), (120, 230), (230, 290), (310, 180)]
    c.move_to(*pts[0]); [c.line_to(*p) for p in pts[1:]]; c.stroke()
    for p in pts:
        c.arc(*p, 11, 0, 2 * math.pi); c.set_source_rgb(1, 1, 1); c.fill_preserve(); c.set_source_rgb(0.80, 0.15, 0.45); c.set_line_width(5); c.stroke()
    g = cairo.LinearGradient(0, 0, 0, S)                                # darken for contrast
    g.add_color_stop_rgba(0, *NAVY, 0.55); g.add_color_stop_rgba(0.55, *NAVY, 0.25); g.add_color_stop_rgba(1, *NAVY, 0.60)
    c.set_source(g); c.paint()
    if state == "active":
        c.set_source_rgba(1, 1, 1, 0.10); c.paint()
    c.restore()
    rr(c, m, m, S - 2 * m, S - 2 * m, 40)
    if state == "select":
        c.set_source_rgb(0.62, 0.80, 0.90); c.set_line_width(10); c.stroke()
    else:
        c.set_source_rgb(*NAVY); c.set_line_width(4); c.stroke()

def headset(c, cx, cy, s):
    def shape(lw, rgb, mic_rgb):
        c.set_line_cap(cairo.LINE_CAP_ROUND); c.set_line_join(cairo.LINE_JOIN_ROUND)
        c.set_source_rgb(*rgb); c.set_line_width((13 + lw) * s)
        c.new_path(); c.arc(cx, cy + 6 * s, 62 * s, math.pi * 1.08, math.pi * 1.92); c.stroke()
        for sx in (-1, 1):
            c.new_path(); rr(c, cx + sx * 62 * s - 17 * s - lw / 2 * s, cy - 8 * s - lw / 2 * s, (34 + lw) * s, (58 + lw) * s, 14 * s); c.fill()
        c.set_source_rgb(*mic_rgb); c.set_line_width((9 + lw) * s)
        c.new_path(); c.move_to(cx - 60 * s, cy + 46 * s); c.curve_to(cx - 58 * s, cy + 82 * s, cx - 30 * s, cy + 92 * s, cx - 4 * s, cy + 90 * s); c.stroke()
        c.new_path(); c.arc(cx + 4 * s, cy + 90 * s, (11 + lw / 2) * s, 0, 2 * math.pi); c.fill()
    shape(10, NAVY, NAVY)                                               # outline so it stands off the map
    shape(0, WHITE, AMBER)

def label(c, t, cx, y, size):
    c.select_font_face("DejaVu Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD); c.set_font_size(size)
    xb, yb, w, h, _, _ = c.text_extents(t); c.new_path(); c.move_to(cx - w / 2 - xb, y); c.text_path(t)
    c.set_source_rgb(*NAVY); c.set_line_width(12); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*AMBER); c.fill()

def draw(state):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(surf)
    map_bg(c, state)
    headset(c, S / 2, 112, 1.25)
    label(c, "CREW", S / 2, 300, 74)
    return Image.frombuffer("RGBA", (S, S), bytes(surf.get_data()), "raw", "BGRA", 0, 1)

SHRINK = 0.90    # v1.46 (Toni, 21 Dec): the tile matches the other modules' tiles in the DCS list (was 10% bigger)


def sized(img, n):
    """the icon at SHRINK of an n x n canvas, centred, transparent round it"""
    k = max(1, round(n * SHRINK))
    out = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    out.paste(img.resize((k, k), Image.LANCZOS), ((n - k) // 2, (n - k) // 2))
    return out


if __name__ == "__main__":
    for st in ("normal", "active", "select"):
        sized(draw(st), 86).save(f"/tmp/icon/M_{st}.png")
    sized(draw("normal"), 38).save("/tmp/icon/M_38.png")
    draw("normal").save("/tmp/icon/M_big.png")
