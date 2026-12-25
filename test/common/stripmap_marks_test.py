# DCSCrew v1.24 offline test: minute marks on the strip maps and the kneeboard pages
# (kneeboard_core.minute_marks / draw_minute_marks, stripmap.py window_map / build).
#   1. minute_marks: a tick every whole minute strictly inside the leg, every 5th big (labelled);
#      placed by time along the track; 1-minute ticks left out when closer than 4 px
#   2. route: the marks count up from the first waypoint at the planned leg speeds (the CUM
#      times: leg 2 starts at the end time of leg 1); divert: from 0 at the origin
#   3. the waypoint pixels kept through create_leg_map's crops / scales (last_leg_px) match the
#      1/12 layout the window map uses for the markers
#   4. real pictures: ticks drawn across the red track on the window map and the kneeboard page
#      (SM_SAMPLES=<folder> keeps samples as stripmap_v124_marks_*.png)
#   5. v1.25 small minute numbers beside the 1-minute ticks (1, 2, 3, 4, 6, ...): left of the
#      track like the 5-minute labels, clear of the track line, the waypoint circles, the
#      waypoint labels and each other (short legs: some left out, the ticks stay); steep
#      tracks too; on the window maps (route, divert) and the kneeboard pages
# Real stripmap.py and kneeboard_core.py, no tile files (grey background); Pillow needed.
import os, shutil, sys, tempfile
from env import check, done

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SMDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
sys.path.insert(0, SMDIR)
sys.dont_write_bytecode = True
try:
    import PIL  # noqa
except ImportError:
    print("    (Pillow missing - skipped)")
    done()
import stripmap  # noqa: E402
import kneeboard_core as KC  # noqa: E402

SAMPLES = os.environ.get("SM_SAMPLES", "")
W = tempfile.mkdtemp(prefix="sm124marks_")

print("== 1. minute_marks")
mk = KC.minute_marks(0, 300, (100, 1000), (100, 0))
check("0..5:00: ticks at 1, 2, 3, 4 (not at the ends)", [m[2] for m in mk] == [1, 2, 3, 4])
check("placed by time: minute 1 at 1/5 of the track", abs(mk[0][1] - 800) < 1e-6 and mk[0][0] == 100)
mk = KC.minute_marks(420, 934, (0, 500), (0, 0))
check("7:00..15:34: ticks 8..15, big at 10 and 15", [m[2] for m in mk] == list(range(8, 16))
      and [m[2] for m in mk if m[3]] == [10, 15])
check("minute 10 at (600 - 420) / 514 of the way", abs(mk[2][1] - (500 - 500 * 180 / 514)) < 1e-6)
mk = KC.minute_marks(0, 3600, (0, 100), (0, 0))
check("an hour in 100 px: only the 5-minute ticks (1-minute ones closer than 4 px)",
      [m[2] for m in mk] == [5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55])
check("no time or no length: no marks", KC.minute_marks(0, 0, (0, 0), (0, 9)) == [] and KC.minute_marks(0, 60, (5, 5), (5, 5)) == [])

from kneeboard_core import DCSKneeboardGenerator  # noqa: E402
G = DCSKneeboardGenerator(None)
NM_PER_DEG = G.meters_to_nm(G.calculate_distance(42.0, 41.0, 43.0, 41.0))


def route(name, legs, lat0=42.0, lon0=41.0):
    path = os.path.join(W, name + ".csv")
    lat, rows = lat0, [(lat0, 0)]
    for nm, kt in legs:
        lat += nm / NM_PER_DEG
        rows.append((lat, kt))
    with open(path, "w") as f:
        f.write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
        for i, (la, kt) in enumerate(rows):
            f.write(f"Viper-1,{i},{i * 1000},0,{la:.7f},{lon0},{'FIX' if name == 'div' and i == 0 else 'W' + str(i)},{kt},900,6\n")
    return path


CALLS, PAGES = [], []
real_wm, real_kb = stripmap.window_map, KC.DCSKneeboardGenerator.create_leg_kneeboard
def spy(leg_map, track, info, labels, width, height, var=0.0, marks=None, pts=None, turn=None):   # v1.46: turn
    CALLS.append((marks, pts, leg_map.size))
    img = real_wm(leg_map, track, info, labels, width, height, var, marks=marks, pts=pts, turn=turn)
    CALLS[-1] = CALLS[-1] + (img,)
    NUMS.append(dict(KC.draw_minute_marks.last))
    return img
NUMS, KNUMS = [], []
def kspy(self, *a, **kw):
    PAGES.append(kw.get("marks"))
    r = real_kb(self, *a, **kw)
    KNUMS.append(dict(KC.draw_minute_marks.last))
    return r
stripmap.window_map = spy
KC.DCSKneeboardGenerator.create_leg_kneeboard = kspy


def build(name, csv, kind="route", kb=False):
    out = os.path.join(W, name)
    CALLS.clear(); PAGES.clear(); NUMS.clear(); KNUMS.clear()
    a = ["--csv", csv, "--out", out, "--build", "1", "--speed", "240"] + (["--kind", "divert"] if kind == "divert" else [])
    if kb: a += ["--kneeboard", os.path.join(W, name + "_kb"), "--prefix", "kb"]
    return stripmap.main(a), out


print("== 2. Route: from the first waypoint (CUM times); divert: from the origin")
rc, out = build("r", route("r", [(20, 240), (6, 180), (60, 420)]), kb=True)
check("built", rc == 0 and len(CALLS) == 3)
check("leg marks (0, 300), (300, 420), (420, 934) = the CUM times", [c[0] for c in CALLS] == [(0, 300), (300, 420), (420, 934)])
check("the kneeboard pages get the same marks", PAGES == [(0, 300), (300, 420), (420, 934)])
rc, out = build("div", route("div", [(30, 0)]), kind="divert")
check("divert: marks from 0 to its header time (30 NM at 240 kt = 7:30)", rc == 0 and [c[0] for c in CALLS] == [(0, 450)])

print("== 3. Waypoint pixels kept through the crops and scales")
rc, out = build("r2", route("r2", [(20, 240), (3, 240), (80, 400)]))
for k, (marks, pts, (mw, mh), img) in enumerate(CALLS):
    (x1, y1), (x2, y2) = pts
    check(f"leg {k + 1}: start {x1:.0f},{y1:.0f} / end {x2:.0f},{y2:.0f} on the centre line, 11/12 and 1/12 of {mh} px",
          abs(x1 - mw / 2) < 3 and abs(x2 - mw / 2) < 3 and abs(y1 - mh * 11 / 12) < 4 and abs(y2 - mh / 12) < 4)

print("== 4. Ticks drawn across the track")
rc, out = build("r3", route("r3", [(60, 420)]), kb=True)
marks, pts, (mw, mh), img = CALLS[0]
px = img.load()
# the window map: the track is at x = width / 2; a tick goes 6 px to each side (black on white)
top = 30
h = img.height - top
scale = min(img.width / mw, h / mh)
oy = top + (h - mh * scale) / 2
y1, y2 = oy + pts[0][1] * scale, oy + pts[1][1] * scale
def dark(p): return sum(p[:3]) < 150
for m in (1, 5, 8):
    y = y1 + (y2 - y1) * (m * 60) / 514
    x = img.width / 2 + (9 if m == 5 else 4)
    hit = any(dark(px[int(x), int(round(y)) + d]) for d in (-1, 0, 1))
    check(f"window map: tick at minute {m} beside the track (x {x:.0f}, y {y:.0f})", hit)
page = os.path.join(W, "r3_kb", "kb_leg1.png")
from PIL import Image
kp = Image.open(page).convert("RGB")
check("kneeboard page written", os.path.isfile(page) and kp.width > 0)
if SAMPLES:
    os.makedirs(SAMPLES, exist_ok=True)
    shutil.copy(os.path.join(out, "win_leg1_b1.png"), os.path.join(SAMPLES, "stripmap_v124_marks_window.png"))
    shutil.copy(page, os.path.join(SAMPLES, "stripmap_v124_marks_kneeboard.png"))

print("== 5. v1.25: small minute numbers")
from PIL import Image, ImageDraw
def overlap(a, b):
    return not (a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1])
def seg_hits_box(p1, p2, box, n=400):
    for k in range(n + 1):
        x = p1[0] + (p2[0] - p1[0]) * k / n; y = p1[1] + (p2[1] - p1[1]) * k / n
        if box[0] <= x <= box[2] and box[1] <= y <= box[3]:
            return True
    return False
big_f, small_f = KC.mark_font(11), KC.mark_font(9)
img = Image.new("RGB", (420, 560), "grey"); dr = ImageDraw.Draw(img)
p1, p2 = (210, 520), (210, 40)
KC.draw_minute_marks(dr, 0, 660, p1, p2, size=1.0, font=big_f, small_font=small_f)
nums = KC.draw_minute_marks.last["numbers"]
check("0..11:00 vertical: numbers 1-4, 6-9 (5, 10 keep their own labels), none at the ends",
      [m for m, _ in nums] == [1, 2, 3, 4, 6, 7, 8, 9])
check("all left of the track and clear of it", all(b[2] < 210 - 6 for _, b in nums))
check("beside their tick (box centre at the tick's height)",
      all(abs((b[1] + b[3]) / 2 - (520 - 480 * m / 11)) < 1.5 for m, b in nums))
check("small: box height under 14 px at size 1", all(b[3] - b[1] < 14 for _, b in nums))
check("no two numbers overlap", all(not overlap(a[1], b[1]) for i, a in enumerate(nums) for b in nums[i + 1:]))
check("the 1-minute ticks unchanged: drawn right of the track too (ticks cross it)",
      sum(img.getpixel((214, int(520 - 480 * 1 / 11) + d)) == (0, 0, 0) for d in (-1, 0, 1)) >= 1)
img2 = Image.new("RGB", (420, 560), "grey"); dr2 = ImageDraw.Draw(img2)
KC.draw_minute_marks(dr2, 0, 660, p1, p2, size=1.0, font=big_f, small_font=None)
diff = [(x, y) for x in range(420) for y in range(560) if img.getpixel((x, y)) != img2.getpixel((x, y))]
check("without small_font: as v1.24 (the numbers are the only change, all left of the track)",
      diff and max(x for x, _ in diff) < 210 - 6)
KC.draw_minute_marks(ImageDraw.Draw(Image.new("RGB", (420, 560))), 0, 660, p1, p2, font=big_f, small_font=small_f,
                     avoid=[(150, 335, 209, 355)])
check("avoid box (a waypoint label): number under it left out, the others drawn",
      [m for m, _ in KC.draw_minute_marks.last["numbers"]] == [1, 2, 3, 6, 7, 8, 9] and KC.draw_minute_marks.last["skipped"] == [4])
# short leg: 1-minute ticks 10 px apart - a number would touch the next
KC.draw_minute_marks(ImageDraw.Draw(Image.new("RGB", (420, 560))), 0, 900, (210, 300), (210, 150),
                     font=big_f, small_font=small_f)
L5 = KC.draw_minute_marks.last
check("short leg (15 min in 150 px): every 2nd number left out, the rest don't overlap",
      L5["skipped"] and len(L5["numbers"]) >= 3 and all(not overlap(a[1], b[1]) for i, a in enumerate(L5["numbers"]) for b in L5["numbers"][i + 1:]))
KC.draw_minute_marks(ImageDraw.Draw(Image.new("RGB", (420, 560))), 0, 1200, (210, 300), (210, 200),
                     font=big_f, small_font=small_f)
check("very short (20 min in 100 px): no room between the 5-minute labels - numbers left out, ticks stay",
      KC.draw_minute_marks.last["numbers"] == [] and len(KC.minute_marks(0, 1200, (210, 300), (210, 200))) == 19)
for (q1, q2, what) in (((60, 500), (360, 60), "steep, to the upper right"), ((360, 500), (60, 80), "to the upper left"),
                       ((40, 300), (380, 280), "almost across")):
    KC.draw_minute_marks(ImageDraw.Draw(Image.new("RGB", (420, 560))), 0, 600, q1, q2, font=big_f, small_font=small_f)
    nn = KC.draw_minute_marks.last["numbers"]
    check(f"{what}: numbers drawn, none on the track line, all on one side", nn
          and not any(seg_hits_box(q1, q2, b) for _, b in nn)
          and len({((q2[0] - q1[0]) * ((b[1] + b[3]) / 2 - q1[1]) - (q2[1] - q1[1]) * ((b[0] + b[2]) / 2 - q1[0])) > 0 for _, b in nn}) == 1)

rc, out = build("r5", route("r5", [(30, 240), (60, 420)]), kb=True)
check("route window maps: numbers drawn on every leg", rc == 0 and len(NUMS) == 2 and all(n["numbers"] for n in NUMS))
check("route leg 2 numbers continue from the CUM time (first number > 7)", NUMS[1]["numbers"][0][0] > 7)
check("kneeboard pages: numbers drawn", len(KNUMS) == 2 and all(n["numbers"] for n in KNUMS))
ok = True
for (marks, pts, (mw, mh), img), n in zip(CALLS, NUMS):
    top = 0
    for m, b in n["numbers"]:
        ok &= b[2] < img.width / 2 - 6                          # left of the centre-line track
check("window maps: all numbers left of the track", ok)
rc, out = build("d5", route("div", [(30, 0)]), kind="divert")
check("divert window map: numbers drawn (1-4, 6, ...)", rc == 0 and NUMS and [m for m, _ in NUMS[0]["numbers"]][:4] == [1, 2, 3, 4])
if SAMPLES:
    shutil.copy(os.path.join(out, "win_div_b1.png"), os.path.join(SAMPLES, "stripmap_v125_numbers_divert_grey.png"))
shutil.rmtree(W, ignore_errors=True)
done()
