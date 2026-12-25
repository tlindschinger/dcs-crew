# DCSCrew v1.46 offline test (Toni, 20 Dec): the turn arrow on the strip map.
#   From the leg's end waypoint toward the next leg, about 2 cm (76 px on the 420 px window page, the same share
#   of the 1200 px kneeboard page), dashed red stem as wide as the track line, filled head.
#   1. turn_angle: degrees right of the track, -180 .. 180
#   2. draw_turn_arrow: tip where expected, dashed stem, shortened to stay inside the map box
#   3. a real build (no tiles): legs 1-3 have an arrow on the side of the turn, the last leg none,
#      a diversion map none; the end label moves left when the arrow goes right; kneeboard pages too
import math, os, shutil, sys, tempfile
from env import check, done

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SMDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
sys.path.insert(0, SMDIR)
sys.dont_write_bytecode = True
import stripmap  # noqa: E402
import kneeboard_core as K  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

print("== 1. turn_angle")
for t, n, want in [(30, 81, 51), (81, 152, 71), (152, 31, -121), (350, 10, 20), (10, 350, -20), (0, 180, -180)]:
    check(f"turn_angle({t}, {n}) = {want}", abs(K.turn_angle(t, n) - want) < 1e-9)

print("== 2. draw_turn_arrow")
img = Image.new("RGB", (400, 400), "white"); d = ImageDraw.Draw(img)
tip = K.draw_turn_arrow(d, (200, 200), 90, 76, 2, start_r=9)
check(f"right turn: tip 76 px to the right ({tip[0]:.1f}, {tip[1]:.1f})", abs(tip[0] - 276) < 0.01 and abs(tip[1] - 200) < 0.01)
row = [img.getpixel((x, 200)) for x in range(200, 280)]
red = [x for x, p in zip(range(200, 280), row) if p[0] > 200 and p[1] < 80]
check("nothing inside the waypoint circle (start_r 9)", not [x for x in red if x < 209])
gaps = [x for x in range(212, 260) if x not in red]
check(f"stem dashed: gaps along it ({len(gaps)} px)", 6 <= len(gaps) <= 30)
check("head filled near the tip", all(img.getpixel((x, 200))[1] < 80 for x in range(268, 275)))
img = Image.new("RGB", (400, 400), "white"); d = ImageDraw.Draw(img)
tip = K.draw_turn_arrow(d, (200, 40), 0, 76, 2, box=(0, 10, 400, 400))
check(f"straight on near the top: shortened to the box ({tip[1]:.1f})", abs(tip[1] - 10) < 0.01)
tip = K.draw_turn_arrow(d, (200, 12), 0, 76, 2, box=(0, 10, 400, 400))
check("never below a third of its length", abs(tip[1] - (12 - 76 / 3)) < 0.01)
img = Image.new("RGB", (400, 400), "white"); d = ImageDraw.Draw(img)
tip = K.draw_turn_arrow(d, (200, 200), -135, 76, 2)
check(f"left turn back: tip down-left ({tip[0]:.0f}, {tip[1]:.0f})", tip[0] < 150 and tip[1] > 250)

print("== 3. real build")
W = tempfile.mkdtemp(prefix="sm146turn_")
csv = os.path.join(W, "r.csv")
with open(csv, "w", encoding="utf-8") as f:
    f.write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
    for i, (la, lo) in enumerate([(42.00, 41.60), (42.30, 41.90), (42.32, 42.40), (42.05, 42.55), (42.06, 42.56)]):
        f.write(f"G,{i},0,0,{la},{lo},{'ABCDE'[i]},250,1000,6\n")
out, kb = os.path.join(W, "out"), os.path.join(W, "kb")
os.makedirs(out)
rc = stripmap.main(["--csv", csv, "--out", out, "--build", "3", "--theatre", "Caucasus", "--kneeboard", kb])
check("build ok", rc == 0)


def reds(path, box):
    im = Image.open(path).convert("RGB")
    x0, y0, x1, y1 = box
    return [(x, y) for y in range(y0, y1) for x in range(x0, x1)
            if (lambda p: p[0] > 200 and p[1] < 60 and p[2] < 60)(im.getpixel((x, y)))]


# the window page: end waypoint near the top centre (x 210); the arrow is the only red off the centre line above it
def side(n):
    r = reds(os.path.join(out, f"win_leg{n}_b3.png"), (0, 32, 420, 140))
    right = len([p for p in r if p[0] > 222])
    left = len([p for p in r if p[0] < 198])
    return left, right


for n, want in [(1, "right"), (2, "right"), (3, "left")]:
    l, r = side(n)
    check(f"leg {n}: arrow to the {want} (red px left {l}, right {r})", (r > 40 and l < 5) if want == "right" else (l > 40 and r < 5))
l, r = side(4)
check(f"last leg: no arrow ({l}, {r})", l == 0 and r == 0)
im = Image.open(os.path.join(out, "win_leg2_b3.png")).convert("RGB")
dark = [x for y in range(66, 82) for x in range(100, 200) if im.getpixel((x, y))[0] > 100 and im.getpixel((x, y))[1] < 30 and im.getpixel((x, y))[2] < 30 and im.getpixel((x, y))[0] < 170]
check(f"leg 2 (right turn): the end label moved left of the waypoint ({len(dark)} label px)", len(dark) > 20)
for n, want in [(1, "right"), (3, "left")]:
    r = reds(os.path.join(kb, f"StripMap_leg{n}.png"), (0, 90, 1200, 400))
    cx = sum(p[0] for p in r) / max(1, len(r))
    lp = [p for p in r if abs(p[0] - cx) > 0]
    check(f"kneeboard leg {n}: arrow drawn to the {want}", len(r) > 200 and (max(p[0] for p in r) > 500 if want == "right" else min(p[0] for p in r) < 300))
r = reds(os.path.join(kb, "StripMap_leg4.png"), (0, 90, 1200, 300))
xs = sorted({p[0] for p in r})
check("kneeboard last leg: only the track line", not xs or xs[-1] - xs[0] <= 8)

dv = os.path.join(W, "dv"); os.makedirs(dv)
rc = stripmap.main(["--csv", csv, "--out", dv, "--build", "4", "--theatre", "Caucasus", "--kind", "divert"])
r = reds(os.path.join(dv, "win_div_b4.png"), (0, 32, 420, 140))
check(f"diversion map: no arrow (rc {rc})", rc == 0 and not [p for p in r if abs(p[0] - 210) > 8])

shutil.rmtree(W, ignore_errors=True)
done()
