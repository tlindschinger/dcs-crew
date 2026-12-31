# DCSCrew v1.54 (Toni, 27 Dec) offline test: strip map tiles from DCS's own raster charts.
#   - charts.py: tile names -> DCS map metres (the rule checked against Toni's Normandy / Caucasus F10 scans:
#     64maa00_x2_z0 = north 327,680-393,216 m / east 0-65,536 m as the AH-6L's Caucasus table; 32m_xab00_x1_z3
#     south of 0), a scale with another grid origin left out (Caucasus 0.5M "ag".."ak"), the tiles placed
#     through the hook's lat / lon -> metres grid, zoom range, nearest scale, a coarser scale where the
#     nearest has no tile, made once
#   - Relief.lua writeGeo: the grid file; stripmap.py --charts / --charts-geo ("DCS charts")
#   - the hook: Special page "DCS charts" (*charts*), Automatic -> charts before relief, the RasterCharts
#     folder found as Radio.lua (MapRadio R.path)
# Stand-ins only: made-up chart tiles (one colour each), a made-up projection.
import os, sys, io, zipfile, tempfile, subprocess, sqlite3
import lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, "../.."))
SM = os.path.join(TOP, "mod/Mods/Services/DCSCrew/Common/StripMap")
sys.dont_write_bytecode = True
sys.path.insert(0, SM)
import charts
from PIL import Image
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

print("== 1. Tile names -> map metres")
T64 = 65536
check("64maa00_x2_z0 -> column 0, row 5 (north 327,680 m, east 0; the AH-6L's Caucasus table)",
      charts.grid_index(*charts.parse_name("64maa00_x2_z0.tif.dds")) == (0, 5))
check("64maa00_x1_z6 -> column 6, row 6 (north 393,216, east 393,216)",
      charts.grid_index(*charts.parse_name("64maa00_x1_z6.tif.dds")) == (6, 6))
check("32maa-1_x0_z0 (Cold War Germany) -> column -8, row 7", charts.grid_index(*charts.parse_name("32maa-1_x0_z0.tif.dds")) == (-8, 7))
check("32m_xab00_x1_z3 (Normandy, south block) -> column 3, row -2", charts.grid_index(*charts.parse_name("32m_xab00_x1_z3.tif.dds")) == (3, -2))
check("16m_AA03_x6_z3 (Caucasus, upper case) -> column 27, row 1", charts.grid_index(*charts.parse_name("16m_AA03_x6_z3.tif.dds")) == (27, 1))
check("m16_xad-1_x2_z5 (Nevada's m<L>_ form) -> 16 m, column -3, row -19",
      charts.parse_name("m16_xad-1_x2_z5.tif.dds")[0] == 16 and charts.grid_index(*charts.parse_name("m16_xad-1_x2_z5.tif.dds")) == (-3, -19))
check("other files ignored", charts.parse_name("readme.txt") is None and charts.parse_name("tad/x.bmp.dds") is None)

print("== 2. A made-up RasterCharts folder")
work = tempfile.mkdtemp() + "/"
rc = work + "RasterCharts/"
os.makedirs(rc + "0.25M"); os.makedirs(rc + "1M"); os.makedirs(rc + "0.5M")
def dds(col):
    b = io.BytesIO(); Image.new("RGB", (1024, 1024), col).save(b, "DDS"); return b.getvalue()
COL = {}
with zipfile.ZipFile(rc + "0.25M/16m_AA00.zip", "w") as z:       # 16 m: block aa00, rows 6-7, columns 0-1
    for r in (6, 7):
        for c in (0, 1):
            col = (40 + 60 * c, 40 + 60 * (r - 6), 200)
            name = "16m_aa00_x%d_z%d.tif.dds" % (r, c); z.writestr(name, dds(col)); COL[(16,) + charts.grid_index(*charts.parse_name(name))] = col
with zipfile.ZipFile(rc + "1M/64mAA00.zip", "w") as z:           # 64 m: the whole of block aa00's corner
    name = "64maa00_x7_z0.tif.dds"; z.writestr(name, dds((200, 160, 40))); COL[(64, 0, 0)] = (200, 160, 40)
with zipfile.ZipFile(rc + "0.5M/32M_AG00.zip", "w") as z:        # another origin: left out
    z.writestr("32m_ag00_x0_z0.tif.dds", dds((0, 0, 0)))
LOG = []
lv = charts.index(rc, LOG.append)
check(f"index: 16 m and 64 m scales ({sorted(lv)}), 4 + 1 tiles", sorted(lv) == [16, 64] and len(lv[16]) == 4 and len(lv[64]) == 1)
check("the 32 m 'ag' blocks left out and logged", any("32 m tiles left out" in m for m in LOG))

print("== 3. Tiles through the hook's grid")
# made-up projection: x (north) = (lat - 45) * 111,000; z (east) = (lon - 34) * 78,000
def xz(lat, lon): return (lat - 45) * 111000.0, (lon - 34) * 78000.0
lat0, lat1, lon0, lon1 = 45.02, 45.28, 34.02, 34.80
with open(work + "charts_t.geo", "w") as f:
    f.write("DCSGEO1\n%.6f %.6f %.6f %.6f 6 6 Test\n" % (lat0, lon0, lat1, lon1))
    for i in range(6):
        for j in range(6):
            x, z = xz(lat0 + (lat1 - lat0) * i / 5, lon0 + (lon1 - lon0) * j / 5); f.write("%.1f %.1f\n" % (x, z))
g = charts.read_geo(work + "charts_t.geo")
x, z = charts.to_xz(g, 45.1, 34.2)
ex, ez = xz(45.1, 34.2)
check(f"lat / lon -> metres from the grid ({x:.0f}, {z:.0f})", abs(x - ex) < 1 and abs(z - ez) < 1)
zmin, zmax = charts.zoom_range(lv, 45.15)
check(f"zooms {zmin}-{zmax}: deepest pixel about the finest chart's 16 m (z13), five above", (zmin, zmax) == (8, 13))
check("scale order at 20 m/px: 16, 64; at 70 m/px: 64, 16", charts.level_order(lv, 20) == [16, 64] and charts.level_order(lv, 70) == [64, 16])
mb = charts.build_mbtiles(rc, work + "charts_t.geo", log=LOG.append)
con = sqlite3.connect(mb)
meta = dict(con.execute("SELECT name, value FROM metadata"))
check(f"mbtiles: name '{meta.get('name')}', jpg, zoom {meta.get('minzoom')}-{meta.get('maxzoom')}",
      meta.get("name") == "DCS charts - Test" and meta.get("format") == "jpg" and meta.get("maxzoom") == "13")
def pixel(lat, lon, zz):
    import math
    n = 256 * 2 ** zz
    px = (lon + 180) / 360 * n; r = math.radians(lat)
    py = (1 - math.log(math.tan(r) + 1 / math.cos(r)) / math.pi) / 2 * n
    tx, ty = int(px // 256), int(py // 256)
    row = con.execute("SELECT tile_data FROM tiles WHERE zoom_level=? AND tile_column=? AND tile_row=?", (zz, tx, 2 ** zz - 1 - ty)).fetchone()
    if not row: return None
    return Image.open(io.BytesIO(row[0])).convert("RGB").getpixel((int(px % 256), int(py % 256)))
def near(a, b, tol=12): return a is not None and all(abs(p - q) <= tol for p, q in zip(a, b))
def where(x, z):    # metres -> lat / lon in the made-up projection
    return 45 + x / 111000.0, 34 + z / 78000.0
T16 = 16384
for (col, row) in [(0, 0), (1, 0), (0, 1), (1, 1)]:
    la, lo = where((row + 0.5) * T16, (col + 0.5) * T16)
    if lat0 < la < lat1 and lon0 < lo < lon1:
        got = pixel(la, lo, 13)
        check(f"z13: the middle of 16 m tile column {col} row {row} shows its colour {COL[(16, col, row)]} (got {got})", near(got, COL[(16, col, row)]))
la, lo = where(10000, 45000)      # inside the 64 m tile, outside the 16 m ones
check(f"z13 outside the 16 m tiles: the 64 m tile's colour (got {pixel(la, lo, 13)})", near(pixel(la, lo, 13), (200, 160, 40)))
la, lo = where(20000, 20000)
check(f"z9 (about 210 m/px): the 64 m scale ({pixel(la, lo, 9)})", near(pixel(la, lo, 9), (200, 160, 40)))
check("log: tiles, zooms, scales used", any("charts:" in m and "scales used" in m for m in LOG))
t0 = os.path.getmtime(mb)
check("made once: the same file again", charts.build_mbtiles(rc, work + "charts_t.geo") == mb and os.path.getmtime(mb) == t0)

print("== 4. The hook: Relief.lua writeGeo")
lua = L.LuaRuntime()
lua.execute('''
lfs = { attributes = function(p, m) local f = io.open(p, "rb"); if f then f:close(); return "file" end return nil end }
Terrain = { convertLatLonToMeters = function(lat, lon) return (lat - 45) * 111000, (lon - 34) * 78000 end }''')
Rm = lua.execute(open(os.path.join(SM, "Relief.lua"), encoding="utf-8").read())(lua.table_from({"log": lambda m: None}))
pts = lua.table_from([lua.table_from({"lat": 45.10, "lon": 34.10}), lua.table_from({"lat": 45.20, "lon": 34.30})])
path = Rm.writeGeo(pts, "Test Map", work)
gg = charts.read_geo(path)
check(f"charts_<key>.geo: DCSGEO1, 24 x 24 points, theatre without spaces ({os.path.basename(path)})",
      os.path.basename(path).startswith("charts_TestMap_") and gg["nlat"] == 24 and len(gg["pts"]) == 576 and gg["theatre"] == "TestMap")
check("the box: the route plus 30 km", gg["lat0"] < 45.10 - 0.25 and gg["lat1"] > 45.20 + 0.25)
x, z = charts.to_xz(gg, 45.15, 34.2)
check("its metres are the terrain's", abs(x - 0.15 * 111000) < 2 and abs(z - 0.2 * 78000) < 2)
lua.execute("Terrain = nil")
p2, why = Rm.writeGeo(pts, "Other", work)
check("no terrain module: nil and a reason", p2 is None and "terrain" in str(why))

import shutil
src_pre = open(os.path.join(SM, "StripMap.lua"), encoding="utf-8").read()
print("== 5. stripmap.py --charts")
csv = work + "route.csv"
open(csv, "w").write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n"
                     "T,1,0,0,45.06,34.06,Start,120,500,6\nT,2,0,0,45.12,34.25,End,120,500,6\n")
out = work + "out"
idx = work + "maps_index.txt"
r = subprocess.run([sys.executable, os.path.join(SM, "stripmap.py"), "--csv", csv, "--out", out, "--build", "3",
                    "--theatre", "Test", "--charts", rc, "--charts-geo", work + "charts_t.geo", "--maps-index", idx],
                   capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
st = open(os.path.join(out, "status.txt")).read()
print("    " + [l for l in st.splitlines() if l.startswith("message=")][0])
check("state ok, ', DCS charts', tilesnote DCS charts", "state=ok" in st and ", DCS charts" in st and "tilesnote=DCS charts" in st)
check("no maps index for a charts build", not os.path.exists(idx))
shutil.copy(work + "charts_t.geo", work + "charts_u.geo")
r = subprocess.run([sys.executable, os.path.join(SM, "stripmap.py"), "--csv", csv, "--out", out + "2", "--build", "4",
                    "--theatre", "Test", "--charts", work + "nothing", "--charts-geo", work + "charts_u.geo"],
                   capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
st2 = open(os.path.join(out + "2", "status.txt")).read()
print("    " + " | ".join(l for l in st2.splitlines() if l.startswith(("state=", "message=", "tilesnote="))))
check("no chart tiles: 'DCS charts failed' in the tiles note, the build still made", "state=ok" in st2 and "DCS charts failed" in st2)

print("== 5b. v1.55 Automatic: --charts-fallback - charts only when no tile file covers the route (Toni, Falklands)")
shutil.copy(work + "charts_t.geo", work + "charts_v.geo")
emptyd = work + "nomaps"; os.makedirs(emptyd, exist_ok=True)
r = subprocess.run([sys.executable, os.path.join(SM, "stripmap.py"), "--csv", csv, "--out", out + "3", "--build", "5",
                    "--theatre", "Test", "--mbtiles-dir", emptyd, "--charts", rc, "--charts-geo", work + "charts_v.geo",
                    "--charts-fallback", "--kind", "divert"],
                   capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
st3 = open(os.path.join(out + "3", "status.txt")).read()
print("    " + " | ".join(l for l in st3.splitlines() if l.startswith(("state=", "tilesnote="))) + (r.stderr[-300:] if "state=ok" not in st3 else ""))
check("no tile file covers it (a divert map): the charts, tiles note 'DCS charts (no tile file covers the route)', the 32 m 'ag' left out noted",
      "state=ok" in st3 and "tilesnote=DCS charts (no tile file covers the route)" in st3 and "32 m tiles left out" in st3)
# a tile file that covers the route: the charts are not used (and not made)
import charts as C2
cover = emptyd + "/cover.mbtiles"
shutil.copy(charts.build_mbtiles(rc, work + "charts_t.geo"), cover)
shutil.copy(work + "charts_t.geo", work + "charts_w.geo")
r = subprocess.run([sys.executable, os.path.join(SM, "stripmap.py"), "--csv", csv, "--out", out + "4", "--build", "6",
                    "--theatre", "Test", "--mbtiles-dir", emptyd, "--charts", rc, "--charts-geo", work + "charts_w.geo", "--charts-fallback"],
                   capture_output=True, text=True, timeout=120, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
st4 = open(os.path.join(out + "4", "status.txt")).read()
check("a tile file covers it: that file, no charts made", "state=ok" in st4 and "cover.mbtiles" in st4 and "DCS charts" not in st4
      and not os.path.exists(work + "charts_w.mbtiles"))

print("== 6. The hook and the Special page (static)")
check("v1.55 StripMap.lua: Automatic passes the charts as a fallback (--charts-fallback), maps index kept",
      "function M.chartsAutoFallback" in src_pre and '"--charts-fallback"' in src_pre and "(not build.chartsGeo or build.chartsFallback)" in src_pre)
src = open(os.path.join(SM, "StripMap.lua"), encoding="utf-8").read()
check("StripMap.lua: *charts*, chartsWanted (Special page; Automatic with no tile file, before relief)",
      'M.CHARTS = "*charts*"' in src and "function M.chartsWanted" in src and "if M.chartsWanted(th) then return false end" in src)
check("StripMap.lua: RasterCharts folder found by MapRadio R.path (rasterCharts.sup5 / .zip)",
      "[[RasterCharts\\rasterCharts.sup5]]" in src and "function M.terrainPath" in src)
check("StripMap.lua: --charts / --charts-geo, no --maps-index; failed charts -> noChartsFor, rebuild",
      '"--charts"' in src and '"--charts-geo"' in src and "M.noChartsFor[M.theatre()] = true" in src)
db = open(os.path.join(TOP, "mod/Mods/Services/DCSCrew/Options/optionsDb.lua"), encoding="utf-8").read()
check("Special page: 'DCS charts' (*charts*) after Automatic", "Item(plain('DCS charts')):Value(\"*charts*\")" in db)
check("no __pycache__ left in the mod", not any("__pycache__" in d for d, _, _ in os.walk(SM)))

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
