"""Makes the strip map's elapsed-time clock pictures (DCSCrew v1.24).

After the aircraft ELAPSED TIME clock (black face, white minute marks 0-60, sweep
seconds hand, minute hand, knob at the lower left):
  clock_face.png         face, bezel and knob (opaque)
  clock_min_00..59.png   minute hand at minute 0..59 (transparent, laid over the face)
  clock_sec_00..59.png   sweep seconds hand at second 0..59, with the centre hub (transparent, on top)
All the same size (--size, default 160 px; must match CLOCK_PX in tools/make_stripmap_dlg.py).
The knob's centre / radius here must match KNOB_X / KNOB_Y / KNOB_R in the generator.
Run again to change the look:  py make_clock.py      (needs Pillow)
"""
import argparse, math, os
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument("--size", type=int, default=160)
p.add_argument("--out", default=os.path.dirname(os.path.abspath(__file__)))
a = p.parse_args()

S = 4                                   # supersampling for smooth edges
D = a.size * S
C = D / 2
R = 70 / 160 * D                        # dial radius
KNOB = (19 / 160 * D, 141 / 160 * D, 15 / 160 * D)   # knob centre x, y, radius (lower left corner)
WHITE = (240, 240, 232, 255)
BEZEL = (34, 36, 38, 255)


def font(px):
    for name in ("DejaVuSans-Bold.ttf", "arialbd.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, px)
        except OSError:
            pass
    return ImageFont.load_default()


def polar(r, minute):
    ang = math.radians(minute * 6 - 90)          # 0 = top, clockwise
    return C + r * math.cos(ang), C + r * math.sin(ang)


def face():
    im = Image.new("RGBA", (D, D), BEZEL)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, D - 1, D - 1], radius=14 * S, fill=BEZEL, outline=(70, 72, 74, 255), width=2 * S)
    for sx, sy in ((12, 12), (148, 12), (148, 148)):                  # three screws (the knob takes the fourth corner)
        x, y, r = sx * S, sy * S, 5 * S
        d.ellipse([x - r, y - r, x + r, y + r], fill=(90, 92, 94, 255))
        d.line([x - r * 0.7, y - r * 0.7, x + r * 0.7, y + r * 0.7], fill=(30, 30, 30, 255), width=S)
    d.ellipse([C - R - 3 * S, C - R - 3 * S, C + R + 3 * S, C + R + 3 * S], fill=(60, 62, 64, 255))   # rim
    d.ellipse([C - R, C - R, C + R, C + R], fill=(8, 8, 8, 255))
    for m in range(60):                                                # minute marks
        big = m % 5 == 0
        d.line([polar(R - 2 * S, m), polar(R - (11 if big else 6) * S, m)], fill=WHITE, width=(3 if big else 1) * S)
    f = font(11 * S)
    for m in range(5, 61, 5):
        x, y = polar(R - 20 * S, m % 60)
        d.text((x, y), str(m), fill=WHITE, font=f, anchor="mm")
    small = font(8 * S)
    d.text((C, C - 22 * S), "ELAPSED", fill=WHITE, font=small, anchor="mm")
    d.text((C, C + 24 * S), "TIME", fill=WHITE, font=small, anchor="mm")
    kx, ky, kr = KNOB                                                   # knob, grip ridges
    d.ellipse([kx - kr - S, ky - kr - S, kx + kr + S, ky + kr + S], fill=(16, 16, 16, 255))
    d.ellipse([kx - kr, ky - kr, kx + kr, ky + kr], fill=(58, 60, 62, 255))
    for k in range(16):
        ang = math.radians(k * 360 / 16)
        d.line([kx + kr * 0.55 * math.cos(ang), ky + kr * 0.55 * math.sin(ang),
                kx + kr * 0.95 * math.cos(ang), ky + kr * 0.95 * math.sin(ang)], fill=(28, 28, 28, 255), width=S)
    d.ellipse([kx - kr * 0.45, ky - kr * 0.45, kx + kr * 0.45, ky + kr * 0.45], fill=(80, 82, 84, 255))
    return im.resize((a.size, a.size), Image.LANCZOS)


def hand(minute, length, tail, width, colour, hub=False):
    im = Image.new("RGBA", (D, D), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    tip, back = polar(length * S, minute), polar(-tail * S, minute)
    d.line([back, tip], fill=colour, width=int(width * S))
    if hub:
        r = 5 * S
        d.ellipse([C - r, C - r, C + r, C + r], fill=colour)
        r = 2 * S
        d.ellipse([C - r, C - r, C + r, C + r], fill=(40, 40, 40, 255))
    return im.resize((a.size, a.size), Image.LANCZOS)


face().save(os.path.join(a.out, "clock_face.png"), optimize=True)
for k in range(60):
    hand(k, 46, 8, 5, WHITE).save(os.path.join(a.out, f"clock_min_{k:02d}.png"), optimize=True)
    hand(k, 64, 14, 1.6, (250, 226, 160, 255), hub=True).save(os.path.join(a.out, f"clock_sec_{k:02d}.png"), optimize=True)
print("wrote clock_face.png, clock_min_00..59.png, clock_sec_00..59.png to", a.out)
