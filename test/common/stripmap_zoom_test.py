# DCSCrew v1.34 offline test: strip map zoom from the levels that really have tiles (Toni: all grey
# tiles for a very close waypoint with SYRIA_ESRI_LVL12.mbtiles). Synthetic tile files around Marka
# (31.97N 35.99E), tiles zoom 8-12; each tile pixel's colour gives its place (R, G = zoom-12 pixel
# column / row, mod 256, B = field pattern), so the test can check where things land, not only
# that they are not grey.
#   1. MBTilesReader: metadata maxzoom 16 / none / minzoom off -> clamped to the real levels, note
#   2. create_leg_map, 0.3-2 NM legs: z12, terrain pixels (no lightgray), found/missing counted,
#      scaled-up overzoom 1200 px wide at most, the route drawn at page size
#   3. geometry after overzoom: the map under the start waypoint and 300 px right of it is where
#      it should be (last_leg_px and the scale both right) - so the minute marks stay right
#   4. partial top zoom: z12 tiles only east of 36.10E -> a Marka leg drops to z11 (real terrain);
#      a leg in the east keeps z12
#   5. no tile file / a file outside the leg: as before (deepest zoom that fits, grey)
#   6. stripmap.py: coverage() scores at the real deepest zoom; a full divert build writes zoom=
#      (logged by the hook); window picture has terrain
#   7. StripMap.lua logs " | zoom: ..." with the build lines
# Optional: STRIPMAP_ZOOM_PNG=<dir> saves the short-leg window pictures (before/after demo).
import importlib.util, math, os, re, shutil, sqlite3, sys, tempfile, io

sys.dont_write_bytecode = True          # no __pycache__ in the mod tree (layout_test)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
SMDIR = os.path.join(ROOT, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
FAILS = []


def check(name, ok):
    print(("PASS " if ok else "FAIL ") + name)
    if not ok:
        FAILS.append(name)


try:
    from PIL import Image
except ImportError:
    print("Pillow missing - skipped"); print("\nALL PASS"); sys.exit(0)

sys.path.insert(0, SMDIR)
import kneeboard_core as K          # noqa: E402

LAT0, LON0 = 31.97, 35.99            # Marka (Amman civil)
TMP = tempfile.mkdtemp()


def gpx(lat, lon, z=12):
    """global pixel (float) at zoom z"""
    n = 2.0 ** z
    x = (lon + 180.0) / 360.0 * n * 256
    y = (1.0 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2.0 * n * 256
    return x, y


GX0, GY0 = [int(v) - 128 for v in gpx(LAT0, LON0)]   # colour wrap 128 z12 px (~2 NM) from Marka


def tile_png(z, x, y):
    f = 2 ** (12 - z)                        # zoom-12 pixels per pixel at this zoom
    img = Image.new("RGB", (256, 256))
    px = img.load()
    for j in range(256):
        gy = int((y * 256 + j + 0.5) * f)
        for i in range(256):
            gx = int((x * 256 + i + 0.5) * f)
            px[i, j] = ((gx - GX0) % 256, (gy - GY0) % 256, 40 + 30 * ((gx // 64 + gy // 64) % 2))
    b = io.BytesIO(); img.save(b, "PNG"); return b.getvalue()


def make(name, meta_max="16", meta_min="8", levels=range(8, 13), box=(31.5, 35.5, 32.5, 36.5), keep=None):
    p = os.path.join(TMP, name)
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE metadata (name text, value text)")
    c.execute("CREATE TABLE tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob)")
    c.execute("CREATE UNIQUE INDEX tile_index on tiles (zoom_level, tile_column, tile_row)")
    for k, v in (("name", name), ("format", "png"), ("maxzoom", meta_max), ("minzoom", meta_min)):
        if v is not None:
            c.execute("INSERT INTO metadata VALUES (?, ?)", (k, v))
    for z in levels:
        n = 2 ** z
        x0, y0 = [int(v // 256) for v in gpx(box[2], box[1], z)]
        x1, y1 = [int(v // 256) for v in gpx(box[0], box[3], z)]
        for x in range(x0, x1 + 1):
            for y in range(y0, y1 + 1):
                if keep and not keep(z, x, y):
                    continue
                c.execute("INSERT INTO tiles VALUES (?,?,?,?)", (z, x, n - 1 - y, tile_png(z, x, y)))
    c.commit(); c.close()
    return p


def dest(lat, lon, brg, nm):
    d = nm * 1852.0 / 6371000.0
    la, lo, b = math.radians(lat), math.radians(lon), math.radians(brg)
    la2 = math.asin(math.sin(la) * math.cos(d) + math.cos(la) * math.sin(d) * math.cos(b))
    lo2 = lo + math.atan2(math.sin(b) * math.sin(d) * math.cos(la), math.cos(d) - math.sin(la) * math.sin(la2))
    return math.degrees(la2), math.degrees(lo2)


def wp(lat, lon, n):
    return {"lat": lat, "lon": lon, "number": n, "x": 0, "z": 0, "name": f"WP{n}"}


def grey_share(img, colours=((211, 211, 211), (173, 216, 230))):
    """share of lightgray / lightblue (no tile / outside) pixels"""
    hist = img.convert("RGB").getcolors(img.width * img.height)
    bad = sum(c for c, rgb in hist if rgb in colours)
    return bad / (img.width * img.height)


def leg(path, nm, brg=60.0, lat=LAT0, lon=LON0):
    g = K.DCSKneeboardGenerator(path)
    a = wp(lat, lon, 1)
    b = wp(*dest(lat, lon, brg, nm), 2)
    track = g.calculate_bearing(a["lat"], a["lon"], b["lat"], b["lon"])
    m = g.create_leg_map(a, b, track)
    return g, a, b, track, m


meta16 = make("syria_esri_lvl12.mbtiles", "16")
nomax = make("syria_nomax.mbtiles", None, None)
east = make("syria_partial.mbtiles", "12", "8",
            keep=lambda z, x, y: z < 12 or (x + 1) * 256 / 2 ** 12 * 360 / 256 - 180 > 36.10)

print("== 1. MBTilesReader zoom range")
r = K.MBTilesReader(meta16)
check("metadata maxzoom 16, tiles 8-12: max_zoom 12, min 8, zooms 8..12",
      (r.min_zoom, r.max_zoom, r.zooms) == (8, 12, [8, 9, 10, 11, 12]))
check("note: metadata maxzoom 16 but tiles to 12; meta_text 8-16",
      r.zoom_note == "metadata maxzoom 16 but tiles to 12" and r.meta_text() == "8-16")
r.close()
r = K.MBTilesReader(nomax)
check("no maxzoom metadata (was 18): max_zoom 12, note says so",
      r.max_zoom == 12 and r.zoom_note == "no maxzoom in metadata, tiles to 12" and r.meta_text() == "?-?")
r.close()
low = make("meta_low.mbtiles", "10", "9")
r = K.MBTilesReader(low)
check("metadata 9-10 with tiles 8-12: clamped to 9-10 (metadata honoured inside the real levels), no note",
      (r.min_zoom, r.max_zoom, r.zooms, r.zoom_note) == (9, 10, [9, 10], ""))
r.close()
empty = make("empty.mbtiles", "14", "0", levels=[])
r = K.MBTilesReader(empty)
check("no tiles at all: metadata range kept (0-14), note 'no tiles in the file'",
      (r.min_zoom, r.max_zoom, r.zooms, r.zoom_note) == (0, 14, [], "no tiles in the file"))
r.close()
conn = sqlite3.connect(meta16)
key = [k for k in K._ZOOM_CACHE if k[0] == os.path.abspath(meta16)]
check("zoom levels cached per file (path, size, mtime)", len(key) == 1 and K._ZOOM_CACHE[key[0]] == [8, 9, 10, 11, 12])
K._ZOOM_CACHE[key[0]] = [8, 9, 10, 11, 12, 13]
check("cache used (no second query)", K.real_zoom_levels(conn, meta16)[-1] == 13)
K._ZOOM_CACHE[key[0]] = [8, 9, 10, 11, 12]
check("no tiles table: [] (no error)", K.real_zoom_levels(sqlite3.connect(":memory:")) == [])
conn.close()

print("== 2. Short legs at Marka, tiles to 12, metadata 16")
SHOTS = {}
for nm in (0.3, 0.7, 2.0):
    g, a, b, track, m = leg(meta16, nm)
    i = g.last_zoom_info
    gs = grey_share(m)
    check(f"{nm} NM: zoom 12 (was 15/16: no tiles), tiles 8-12, metadata 8-16",
          i["zoom"] == 12 and i["real"] == "8-12" and i["meta"] == "8-16")
    check(f"{nm} NM: all assembled tiles found ({i['found']}), none missing", i["found"] > 0 and i["missing"] == 0)
    check(f"{nm} NM: real terrain, grey/blue share {gs:.3f} < 2 %", gs < 0.02)
    check(f"{nm} NM: map at most 1200 x 1200 px ({m.width}x{m.height})", m.width <= 1200 and m.height <= 1200)
    SHOTS[nm] = (g, a, b, track, m)
g, a, b, track, m = SHOTS[0.3]
check("0.3 NM: overzoom logged (scaled x>10)", g.last_zoom_info["overzoom"] > 10)
zt = g.zoom_text()
check("zoom_text: 'z12 (tiles 8-12, metadata 8-16), N tiles found, 0 missing, scaled xNN - metadata maxzoom 16 but tiles to 12'",
      re.match(r"z12 \(tiles 8-12, metadata 8-16\), \d+ tiles found, 0 missing, scaled x\d+\.\d - metadata maxzoom 16 but tiles to 12$", zt) is not None)
print("   ", zt)
p1, p2 = g.last_leg_px
print("    last_leg_px", p1, p2, m.size)
check("0.3 NM: track up, 1000 px long, start below destination", abs(p1[0] - p2[0]) < 1 and abs((p1[1] - p2[1]) - 1000) < 1)
check("0.3 NM: track on the centre line (window_map draws its circles there), 100 px padding",
      abs(p1[0] - m.width / 2) < 1 and abs(p2[1] - 100) < 1 and abs(p1[1] - 1100) < 1 and m.size == (1200, 1200))
# route drawn at page size: red line ~6 px wide at the leg's middle (was 6 px x the scale before)
mid = int((p1[1] + p2[1]) / 2)
row = [m.getpixel((x, mid)) for x in range(m.width)]
red = [x for x, c in enumerate(row) if c[0] > 200 and c[1] < 40 and c[2] < 40]
check(f"route line drawn after the scaling: {len(red)} px wide (5..8)", 5 <= len(red) <= 8)
ring = m.getpixel((int(p2[0]) + 15, int(p2[1])))
check("destination circle (darkred, r 15) at last_leg_px", ring[0] > 100 and ring[1] < 40 and ring[2] < 40)

print("== 3. Geometry after overzoom (marks / scale)")
for nm in (0.3, 0.7, 2.0):
    g, a, b, track, m = SHOTS[nm]
    p1, p2 = g.last_leg_px
    ppnm = math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / nm
    for off in (60, 300):
        la, lo = dest(a["lat"], a["lon"], track + 90, off / ppnm)        # 'off' px right of the start (track up)
        ex, ey = gpx(la, lo)
        c = m.getpixel((int(p1[0] + off), int(p1[1])))
        dx = (c[0] - (int(ex) - GX0)) % 256; dx = min(dx, 256 - dx)
        dy = (c[1] - (int(ey) - GY0)) % 256; dy = min(dy, 256 - dy)
        check(f"{nm} NM: map {off} px right of the start is the right place (within {dx},{dy} z12 px <= 3)", dx <= 3 and dy <= 3)

print("== 4. Partial top zoom (z12 only east of 36.10E)")
g, a, b, track, m = leg(east, 0.5)
i = g.last_zoom_info
check("Marka leg: drops to z11 (z12 too few tiles there), terrain", i["zoom"] == 11 and grey_share(m) < 0.02)
check("zoom_text names z12 as too few tiles", "too few tiles at z12" in g.zoom_text())
g, a, b, track, m = leg(east, 0.5, lat=31.97, lon=36.30)
check("leg at 36.30E: keeps z12, terrain", g.last_zoom_info["zoom"] == 12 and grey_share(m) < 0.02)

print("== 5. Before v1.34 cases kept")
g, a, b, track, m = leg(None, 0.5)
check("no tile file: deepest zoom that fits (17/18 range), grey map as before",
      g.last_zoom_info["zoom"] is not None and g.last_zoom_info["zoom"] >= 15 and g.last_zoom_info["real"] == "no file"
      and grey_share(m) > 0.9)
g, a, b, track, m = leg(meta16, 0.5, lat=40.0, lon=44.0)
check("tile file that doesn't cover the leg: deepest real zoom (12), grey, all missing",
      g.last_zoom_info["zoom"] == 12 and g.last_zoom_info["found"] == 0 and grey_share(m) > 0.9)
g, a, b, track, m = leg(meta16, 40.0, brg=10)
check("40 NM leg: a zoom that fits 8192 px (<= 12) with tiles, nothing scaled", g.last_zoom_info["zoom"] <= 12
      and g.last_zoom_info["overzoom"] == 1.0)

print("== 5b. v1.36: picture size caps (Toni's MemoryError)")
try:
    K.check_size(20000, 20000, "rotated map"); raised = None
except K.ImageTooBig as ex:
    raised = str(ex)
check("check_size: 20000 x 20000 raises ImageTooBig with the size, not a MemoryError", raised is not None
      and "20000 x 20000" in raised and "limit 80 MP" in raised)
try:
    K.check_size(4000, 4000, "map"); ok_small = True
except K.ImageTooBig:
    ok_small = False
check("check_size: 4000 x 4000 passes", ok_small)
old = K.MAX_MAP_PIXELS
K.MAX_MAP_PIXELS = 65536 * 3                       # 3 tiles (z12 needs 4): deep levels too big for the 2 NM leg
try:
    g, a, b, track, m = leg(meta16, 2.0)
    i = g.last_zoom_info
    zt = g.zoom_text()
finally:
    K.MAX_MAP_PIXELS = old
check(f"MAX_MAP_PIXELS cap: lower zoom picked (z{i['zoom']} < 12), levels over it listed", i["zoom"] < 12 and i.get("too_big")
      and 12 in i["too_big"])
check("zoom_text logs it: 'too big at z12...'", "too big at z12" in zt)
print("   ", zt)
check("the map still made (page size)", m is not None and m.width <= 1200)
SRC_K = open(K.__file__, encoding="utf-8").read()
check("check_size before Image.new, rotate, the affine transform and resize in create_leg_map",
      SRC_K.count("check_size(") >= 5)

print("== 6. stripmap.py")
spec = importlib.util.spec_from_file_location("sm_zoom", os.path.join(SMDIR, "stripmap.py"))
SM = importlib.util.module_from_spec(spec); spec.loader.exec_module(SM)
wps = [{"lat": LAT0, "lon": LON0}]
check("coverage() of metadata-16 file without bounds: checked and scored at z12 -> (1.0, 12)", SM.coverage(meta16, wps) == (1.0, 12))
check("no maxzoom metadata: (1.0, 12)", SM.coverage(nomax, wps) == (1.0, 12))
check("metadata 9-10 inside tiles 8-12: 10", SM.coverage(low, wps)[1] == 10)
check("no tiles: the metadata maxzoom (14)", SM.coverage(empty, wps)[1] == 14)
OUT = os.path.join(TMP, "out"); os.makedirs(OUT)
csvp = os.path.join(TMP, "divert.csv")
b2 = dest(LAT0, LON0, 60, 0.3)
with open(csvp, "w", encoding="utf-8") as f:
    f.write("GroupName,WaypointNumber,Name,DCS_X,DCS_Z,Latitude,Longitude,Speed_kts,Alt_m,MagVar\n")
    f.write(f"G,0,FIX 12:00,0,0,{LAT0},{LON0},120,300,5\nG,1,WP2,0,0,{b2[0]},{b2[1]},120,300,5\n")
rc = SM.main(["--csv", csvp, "--out", OUT, "--build", "5", "--kind", "divert", "--mbtiles-force", meta16])
st = open(os.path.join(OUT, "status.txt"), encoding="utf-8").read()
zl = re.search(r"^zoom=(.*)$", st, re.M)
check("divert build ok, status has zoom=z12 (tiles 8-12, metadata 8-16) ... found, 0 missing",
      rc == 0 and "state=ok" in st and zl and zl.group(1).startswith("z12 (tiles 8-12, metadata 8-16), ") and ", 0 missing" in zl.group(1))
win = Image.open(os.path.join(OUT, "win_div_b5.png")).convert("RGB")
gw = grey_share(win, ((211, 211, 211),))
check(f"window picture 0.3 NM: terrain, no lightgray tiles ({gw:.4f}; the light blue bands above/below are the fit, as before)", gw < 0.005)
if os.environ.get("STRIPMAP_ZOOM_PNG"):
    os.makedirs(os.environ["STRIPMAP_ZOOM_PNG"], exist_ok=True)
    win.save(os.path.join(os.environ["STRIPMAP_ZOOM_PNG"], "after_win_div_0.3nm.png"))
    SHOTS[0.3][4].save(os.path.join(os.environ["STRIPMAP_ZOOM_PNG"], "after_legmap_0.3nm.png"))
    shutil.copy(meta16, os.path.join(os.environ["STRIPMAP_ZOOM_PNG"], "syria_esri_lvl12.mbtiles"))
    with open(os.path.join(os.environ["STRIPMAP_ZOOM_PNG"], "divert.csv"), "w") as f:
        f.write(open(csvp).read())

print("== 7. StripMap.lua logs the zoom")
lua = open(os.path.join(SMDIR, "StripMap.lua"), encoding="utf-8").read()
check("build ok and diversion build ok lines append ' | zoom: ' .. s.zoom",
      lua.count('(s.zoom and (" | zoom: " .. s.zoom) or "")') == 2)

shutil.rmtree(TMP, ignore_errors=True)
print("\nALL PASS" if not FAILS else f"\n{len(FAILS)} FAILED")
sys.exit(1 if FAILS else 0)
