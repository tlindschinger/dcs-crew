# DCSCrew v1.23 offline test: stripmap.py 0.42 - cumulative time ("CUM") in the leg header.
#   1. fmt_time: m:ss up to 59:59, h:mm:ss from 60 minutes
#   2. Toni's example: leg 1/2 "5:00 @ 240 kt  5:00 CUM", leg 2/2 "2:00 @ 180 kt  7:00 CUM"
#      (each leg at its own planned speed); status leg= lines get the cumulative minutes (11th field)
#   3. long route (hours): h:mm:ss CUM, the CUM is the sum of the shown leg times
#   4. divert map (one leg): no CUM, 10 status fields
#   5. the header fits the strip width: smaller font, then two lines; real PNGs rendered
#   6. v1.23 (Toni): the leg time is h:mm:ss from 60 minutes too; the kneeboard pages'
#      LEG TIME / CUMULATIVE use the same format and the same times as the strip header
#      (SM_SAMPLES=<folder> keeps samples there as stripmap_v123_cum_*.png)
# Real stripmap.py and kneeboard_core.py, no tile files (grey background), Pillow needed for 2-5.
import math, os, re, shutil, sys, tempfile
from env import check, done

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SMDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
sys.path.insert(0, SMDIR)
sys.dont_write_bytecode = True     # no __pycache__ in the mod folder
import stripmap  # noqa: E402

SAMPLES = os.environ.get("SM_SAMPLES", "")   # set it to keep the sample PNGs
W = tempfile.mkdtemp(prefix="sm123cum_")

print("== 1. fmt_time")
for secs, want in [(0, "0:00"), (59, "0:59"), (300, "5:00"), (420, "7:00"), (3599, "59:59"), (3600, "1:00:00"),
                   (3661, "1:01:01"), (4500, "1:15:00"), (36000 + 59, "10:00:59"), (299.6, "5:00")]:
    check(f"fmt_time({secs}) = {want}", stripmap.fmt_time(secs) == want)

try:
    import PIL  # noqa
    have_pil = True
except ImportError:
    have_pil = False
if not have_pil:
    print("    (Pillow missing - builds skipped)")
    done()
    sys.exit(0)

from kneeboard_core import DCSKneeboardGenerator  # noqa: E402
G = DCSKneeboardGenerator(None)
NM_PER_DEG = G.meters_to_nm(G.calculate_distance(42.0, 41.0, 43.0, 41.0))


def route(name, legs, lat0=42.0, lon0=41.0, var=6.5):
    """legs = [(nm, kt)] due north; the speed is the destination waypoint's planned speed"""
    path = os.path.join(W, name + ".csv")
    lat = lat0
    rows = [(lat, 0)]
    for nm, kt in legs:
        lat += nm / NM_PER_DEG
        rows.append((lat, kt))
    with open(path, "w") as f:
        f.write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
        for i, (la, kt) in enumerate(rows):
            f.write(f"Viper-1,{i},{i * 1000},0,{la:.7f},{lon0},{'FIX' if name == 'div' and i == 0 else 'W' + str(i)},{kt},900,{var}\n")
    return path


# record the header line of every window picture, still drawing the real picture
HEADERS = []
real_window_map = stripmap.window_map
def spy(leg_map, track, info, labels, width, height, var=0.0, **kw):
    HEADERS.append(info)
    return real_window_map(leg_map, track, info, labels, width, height, var, **kw)
stripmap.window_map = spy


def build(name, csv, kind="route", n=1):
    out = os.path.join(W, name)
    HEADERS.clear()
    a = ["--csv", csv, "--out", out, "--build", str(n), "--speed", "240"] + (["--kind", "divert"] if kind == "divert" else [])
    rc = stripmap.main(a)
    st = open(os.path.join(out, "status.txt")).read().splitlines()
    legs = [l[4:].split("|") for l in st if l.startswith("leg=")]
    return rc, list(HEADERS), legs, out


print("== 2. Toni's example: 20 NM @ 240 kt, then 6 NM @ 180 kt")
rc, hd, legs, out = build("ex", route("ex", [(20, 240), (6, 180)]))
for h in hd: print("   ", h)
check("build ok, 2 legs", rc == 0 and len(hd) == 2 and len(legs) == 2)
check("leg 1/2 ends '5:00 @ 240 kt  5:00 CUM'", hd[0].startswith("LEG 1/2  ") and hd[0].endswith("5:00 @ 240 kt  5:00 CUM"))
check("leg 2/2 ends '2:00 @ 180 kt  7:00 CUM'", hd[1].startswith("LEG 2/2  ") and hd[1].endswith("2:00 @ 180 kt  7:00 CUM"))
check("status leg= lines: 11th field = cumulative minutes 5.0 / 7.0", [l[10] for l in legs] == ["5.0", "7.0"])
check("status: leg fields 1-10 as before (minutes 5.0 / 2.0, speed 240 / 180)",
      [l[8] for l in legs] == ["5.0", "2.0"] and [l[9] for l in legs] == ["240", "180"])
SAMPLES and shutil.copy(os.path.join(out, "win_leg2_b1.png"), os.path.join(SAMPLES, "stripmap_v123_cum_leg2.png"))


def secs_of(t):
    p = [int(x) for x in t.split(":")]
    return p[0] * 3600 + p[1] * 60 + p[2] if len(p) == 3 else p[0] * 60 + p[1]


def parse(h):
    m = re.search(r"([\d:]+) @ \d+ kt(?:  ([\d:]+) CUM)?$", h)
    return secs_of(m.group(1)), (secs_of(m.group(2)) if m.group(2) else None), m.group(2)


print("== 3. Long route: 5 legs, different speeds, over an hour")
plan = [(37.3, 240), (61.7, 120), (88.1, 90), (12.4, 300), (45.0, 140)]
rc, hd, legs, out = build("long", route("long", plan))
for h in hd: print("   ", h)
check("build ok, 5 legs", rc == 0 and len(hd) == 5)
run, ok_sum, ok_plan, fmts = 0, True, True, []
for i, h in enumerate(hd):
    leg, cum, txt = parse(h)
    run += leg
    ok_sum &= cum == run
    ok_plan &= abs(cum - sum(nm / kt * 3600 for nm, kt in plan[:i + 1])) <= i + 1   # rounding, 1 s per leg
    fmts.append(txt)
check("CUM = the sum of the shown leg times, every leg", ok_sum)
check("CUM = sum of each leg's distance at its own speed (to the second per leg)", ok_plan)
check("m:ss below an hour, h:mm:ss from an hour", re.fullmatch(r"\d{1,2}:\d\d", fmts[0]) is not None
      and re.fullmatch(r"\d:\d\d:\d\d", fmts[-1]) is not None)
SAMPLES and shutil.copy(os.path.join(out, "win_leg5_b1.png"), os.path.join(SAMPLES, "stripmap_v123_cum_long.png"))

print("== 4. Divert map: no CUM")
rc, hd, legs, out = build("div", route("div", [(30, 200)]), kind="divert")
print("   ", hd[0] if hd else None)
check("divert: one header 'DIVERT ...' without CUM", rc == 0 and len(hd) == 1 and hd[0].startswith("DIVERT  ") and "CUM" not in hd[0])
check("divert: status leg= has the 10 fields (no cumulative)", len(legs) == 1 and len(legs[0]) == 10)

print("== 5. Header fits the strip width")
from PIL import Image, ImageDraw  # noqa: E402
D = ImageDraw.Draw(Image.new("RGB", (1, 1)))
for width in (420, 360, 300, 240):
    for info in ["LEG 2/2  012M  6.0 NM  2:00 @ 180 kt  7:00 CUM",
                 "LEG 12/14  359M  123.4 NM  45:00 @ 240 kt  10:23:45 CUM", "DIVERT  270M  30.0 NM  9:00 @ 200 kt"]:
        f, lines, top = stripmap.fit_header(D, info, width, max(13, width // 28))
        fits = all(D.textlength(t, font=f) <= width - 12 for t in lines)
        size = getattr(f, "size", "?")
        print(f"    {width} px: {len(lines)} line(s), font {size}, strip {top} px: {lines}")
        check(f"{width} px '{info[:12]}...': fits ({len(lines)} line(s))", fits and "".join(lines).replace(" ", "") == info.replace(" ", ""))
        if len(lines) > 1 and "CUM" in info:
            check(f"{width} px: wrapped, CUM part on a line of its own, strip taller", lines[-1].endswith("CUM") and top > 30)
        check(f"{width} px: font not below 11 px, one line at 12 px or more", size >= 11 and (len(lines) > 1 or size >= 12))
f, lines, top = stripmap.fit_header(D, "LEG 2/2  012M  6.0 NM  2:00 @ 180 kt  7:00 CUM", 420, 15)
check("default 420 px window: one line", len(lines) == 1 and top == 30)
# a narrow window really drawn (wrapped header): pixels in the second header row
narrow_csv = route("narrow", [(88.1, 90), (100.0, 60)])
out = os.path.join(W, "narrow")
HEADERS.clear()
rc = stripmap.main(["--csv", narrow_csv, "--out", out, "--build", "1", "--width", "240", "--height", "320"])
f, lines, top = stripmap.fit_header(D, HEADERS[1], 240, 13)
print("   ", HEADERS[1], "->", lines)
img = Image.open(os.path.join(out, "win_leg2_b1.png")).convert("RGB")
dark = lambda y0, y1: sum(1 for x in range(240) for y in range(y0, y1) if sum(img.getpixel((x, y))) < 200)
check("240 px window: built, header on two lines, text in both rows", rc == 0 and len(lines) == 2
      and dark(3, top // 2) > 20 and dark(top // 2, top - 2) > 20)
SAMPLES and shutil.copy(os.path.join(out, "win_leg2_b1.png"), os.path.join(SAMPLES, "stripmap_v123_cum_narrow.png"))
check("leg of 100 min: '1:40:00 @ 60 kt' (h:mm:ss from 60 min)", "  1:40:00 @ 60 kt  " in HEADERS[1])

print("== 6. Kneeboard pages: LEG TIME / CUMULATIVE like the strip header")
import kneeboard_core  # noqa: E402
for secs, want in [(300, "5:00"), (3599, "59:59"), (3600, "1:00:00"), (4500, "1:15:00")]:
    check(f"kneeboard_core.fmt_time({secs}) = {want}", kneeboard_core.fmt_time(secs) == want)
TIMES = []
real_fmt = kneeboard_core.fmt_time
kneeboard_core.fmt_time = lambda secs: TIMES.append(real_fmt(secs)) or TIMES[-1]
kb = os.path.join(W, "kb")
HEADERS.clear()
rc = stripmap.main(["--csv", route("kb", [(20, 240), (100.0, 60)]), "--out", os.path.join(W, "kbout"), "--build", "1",
                    "--kneeboard", kb, "--prefix", "T"])
kneeboard_core.fmt_time = real_fmt
print("    headers:", HEADERS)
print("    kneeboard times (leg, cum per page):", TIMES)
check("kneeboard build ok, two pages", rc == 0 and sorted(os.listdir(kb)) == ["T_leg1.png", "T_leg2.png"])
check("page 1: LEG TIME 5:00, CUMULATIVE 5:00 (was '05:00')", TIMES[:2] == ["5:00", "5:00"])
check("page 2: LEG TIME 1:40:00, CUMULATIVE 1:45:00 (h:mm:ss, was '100:00' / '105:00')", TIMES[2:4] == ["1:40:00", "1:45:00"])
check("the pages show the strip header's times", all(f"{TIMES[2 * i]} @ " in HEADERS[i] and HEADERS[i].endswith(f"{TIMES[2 * i + 1]} CUM")
                                                     for i in range(2)))
shutil.rmtree(W, ignore_errors=True)
done()
