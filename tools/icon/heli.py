import cairocffi as cairo, math, sys
sys.path.insert(0, "/tmp/icon")
from draw import S, rr, base, AMBER, WHITE
from PIL import Image
HELI = (0.72, 0.82, 0.92)
OUT = (0.02, 0.09, 0.19)

def helicopter(c, ox, oy, k):
    P = lambda x, y: (ox + x * k, oy + y * k)
    c.set_source_rgb(*HELI)
    # fuselage: rounded cabin on the left, tapering into the tail boom
    c.new_path()
    c.move_to(*P(-95, 10)); c.curve_to(*P(-100, -25), *P(-80, -42), *P(-45, -44))
    c.line_to(*P(25, -44)); c.curve_to(*P(45, -44), *P(55, -32), *P(58, -20))
    c.line_to(*P(150, -14)); c.line_to(*P(150, -4)); c.line_to(*P(55, 6))
    c.curve_to(*P(40, 22), *P(20, 26), *P(0, 26)); c.line_to(*P(-60, 26))
    c.curve_to(*P(-85, 26), *P(-94, 20), *P(-95, 10)); c.close_path(); c.fill()
    # tail fin and tail rotor
    c.new_path(); c.move_to(*P(140, -12)); c.line_to(*P(160, -46)); c.line_to(*P(168, -46)); c.line_to(*P(156, -6)); c.close_path(); c.fill()
    c.set_line_width(4 * k); c.arc(*P(160, -30), 16 * k, 0, 2 * math.pi); c.stroke()
    # mast and main rotor
    c.rectangle(*P(-8, -58), 10 * k, 16 * k); c.fill()
    c.set_line_width(6 * k); c.set_line_cap(cairo.LINE_CAP_ROUND)
    c.move_to(*P(-150, -60)); c.line_to(*P(150, -60)); c.stroke()
    # skids
    c.set_line_width(5 * k)
    for x in (-50, 20):
        c.move_to(*P(x, 24)); c.line_to(*P(x - 6, 44)); c.stroke()
    c.move_to(*P(-95, 44)); c.line_to(*P(55, 44)); c.curve_to(*P(65, 44), *P(70, 40), *P(72, 34)); c.stroke()
    # window (cut-out tint)
    c.set_source_rgba(0.04, 0.16, 0.30, 0.55)
    c.new_path(); c.move_to(*P(-88, 0)); c.curve_to(*P(-88, -22), *P(-72, -34), *P(-48, -34)); c.line_to(*P(-30, -34)); c.line_to(*P(-30, 0)); c.close_path(); c.fill()

def pilot(c, x, y, k, helmet_side):
    """A pilot seen from behind, standing; one hand holds a helmet at his side."""
    P = lambda dx, dy: (x + dx * k, y + dy * k)
    def body():
        c.new_path()
        c.arc(*P(0, -76), 11 * k, 0, 2 * math.pi)                       # head
        c.new_sub_path()                                                 # torso: shoulders to waist
        c.move_to(*P(-19, -58)); c.curve_to(*P(-21, -50), *P(-19, -34), *P(-15, -12))
        c.line_to(*P(15, -12)); c.curve_to(*P(19, -34), *P(21, -50), *P(19, -58))
        c.curve_to(*P(9, -64), *P(-9, -64), *P(-19, -58)); c.close_path()
        c.new_sub_path()                                                 # legs
        c.move_to(*P(-15, -14)); c.line_to(*P(-13, 40)); c.line_to(*P(-3, 40)); c.line_to(*P(0, 2))
        c.line_to(*P(3, 40)); c.line_to(*P(13, 40)); c.line_to(*P(15, -14)); c.close_path()
        for sx in (-1, 1):                                               # arms hanging down
            c.new_sub_path()
            c.move_to(*P(sx * 20, -58)); c.line_to(*P(sx * 27, -51)); c.line_to(*P(sx * 30, -16))
            c.line_to(*P(sx * 23, -16)); c.line_to(*P(sx * 22, -42)); c.close_path()
        hx = helmet_side * 31                                            # helmet in the hand
        c.new_sub_path(); c.arc(*P(hx, -2), 13 * k, math.pi, 2 * math.pi); c.line_to(*P(hx + 14, 8)); c.line_to(*P(hx - 14, 8)); c.close_path()
    body(); c.set_source_rgb(*OUT); c.set_line_width(7 * k); c.set_line_join(cairo.LINE_JOIN_ROUND); c.stroke_preserve()
    c.set_source_rgb(*AMBER); c.fill()
    # visor band across the helmet, so it reads as a helmet
    hx = helmet_side * 31
    c.set_source_rgb(*OUT); c.set_line_width(4 * k); c.new_path()
    c.move_to(*P(hx - 11, 0)); c.line_to(*P(hx + 11, 0)); c.stroke()

def draw(state):
    surf = cairo.ImageSurface(cairo.FORMAT_ARGB32, S, S); c = cairo.Context(surf)
    base(c, state)
    c.save(); rr(c, 14, 14, S - 28, S - 28, 40); c.clip()
    helicopter(c, 150, 138, 0.80)
    pilot(c, 132, 262, 1.10, -1)
    pilot(c, 214, 262, 1.10, 1)
    c.restore()
    return Image.frombuffer("RGBA", (S, S), bytes(surf.get_data()), "raw", "BGRA", 0, 1)

if __name__ == "__main__":
    for st in ("normal", "active", "select"):
        draw(st).resize((86, 86), Image.LANCZOS).save(f"/tmp/icon/H_{st}.png")
    draw("normal").resize((38, 38), Image.LANCZOS).save("/tmp/icon/H_38.png")
    draw("normal").save("/tmp/icon/H_big.png")
