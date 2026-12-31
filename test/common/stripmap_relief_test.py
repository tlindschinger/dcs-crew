# DCSCrew v1.53 (Toni, 27 Dec) offline test: the strip map's relief map from DCS's terrain.
#   - Relief.lua (hook): samples heights / land-water on a lat-lon grid around the route, sliced (2 ms a
#     step), writes relief_<key>.bin; the same box again = the cached file
#   - relief.py (helper): .bin -> relief_<key>.mbtiles (shaded relief, water); stripmap.py --relief builds
#     the legs from it ("terrain relief from DCS", no maps index)
#   - the hook: Special page "Terrain relief" (*relief*) or Automatic with no tile file -> relief; --relief
#     passed, no --maps-index; the Special page lists "Terrain relief"
#   - the strip map's Divert button reads "Refold/Divert" (v1.54, 112 px), the row-2 buttons moved right
#   - towns (Map\towns.lua, read as text) and airfields with runways (Airdromes / getRunwayList) ->
#     relief_<key>.txt -> drawn on the tiles at a fixed size, decluttered
# Stand-ins only, not DCS: a made-up terrain (hills, a coast, a river).
import os, sys, subprocess, tempfile, sqlite3
import lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.abspath(os.path.join(HERE, "../.."))
SM = os.path.join(TOP, "mod/Mods/Services/DCSCrew/Common/StripMap")
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

work = tempfile.mkdtemp() + "/"
lua = L.LuaRuntime()
lua.execute('''
lfs = { attributes = function(p, m) local f = io.open(p, "rb"); if f then f:close(); return "file" end return nil end }
CALLS = 0
Terrain = {
  convertLatLonToMeters = function(lat, lon) return (lat - 43) * 111320, (lon - 41) * 81400 end,
  GetHeight = function(x, z) CALLS = CALLS + 1
    if z < -20000 + 6000 * math.sin(x / 15000) then return -5 end
    return math.max(1, 400 + 900 * math.sin(x / 9000) * math.cos(z / 7000) + z / 40) end,
  GetSurfaceType = function(x, z) if z < -20000 + 6000 * math.sin(x / 15000) then return "sea" end
    if math.abs(x - 2000 * math.sin(z / 5000)) < 160 then return "river" end return "land" end }''')
LOG = []
Rm = lua.execute(open(os.path.join(SM, "Relief.lua"), encoding="utf-8").read())(lua.table_from({"log": lambda m: LOG.append(m)}))
pts = lua.table_from([lua.table_from({"lat": 43.0, "lon": 40.9}), lua.table_from({"lat": 43.4, "lon": 41.4}),
                      lua.table_from({"lat": 43.2, "lon": 41.9})])

print("== 1. Relief.lua: the terrain samples")
check("classify: land 0, sea / lake 1, river 2", [Rm.classify(s) for s in ("land", "sea", "lake", "river", "road", "shallow_water")] == [0, 1, 1, 2, 0, 1])
job = Rm.start(pts, "Caucasus", work)
check("a job, not cached the first time", job and not job.done)
steps = 0
while not Rm.step(job, 0.002): steps += 1
g = job.g
check("several 2 ms steps (sliced)", steps > 20)
check(f"grid about 400,000 points at most ({g.nlon} x {g.nlat}), spacing {g.step:.0f} m (>= 150)", g.nlon * g.nlat <= 404000 and g.step >= 150)
raw = open(job.path, "rb").read()
check("file: DCSRLF1 header + 3 bytes a point", raw.startswith(b"DCSRLF1\n") and len(raw) - raw.index(b"\n", 8) - 1 == g.nlon * g.nlat * 3)
check("log: samples and Lua time", any("terrain samples in" in m for m in LOG))
calls = lua.eval("CALLS")
job2 = Rm.start(pts, "Caucasus", work)
check("same box again: the cached file, no terrain calls", job2.done and job2.cached and lua.eval("CALLS") == calls)
lua.execute("Terrain.GetSurfaceType = nil")
j3, why = Rm.start(pts, "Caucasus2", work)
check("no GetSurfaceType: no job, a reason", j3 is None and "terrain" in str(why))

print("== 2. relief.py: the .mbtiles")
sys.dont_write_bytecode = True   # no __pycache__ in the mod folder
sys.path.insert(0, SM)
import relief
mb = relief.build_mbtiles(job.path)
con = sqlite3.connect(mb)
meta = dict(con.execute("SELECT name, value FROM metadata"))
zs = [r[0] for r in con.execute("SELECT DISTINCT zoom_level FROM tiles ORDER BY 1")]
n = con.execute("SELECT COUNT(*) FROM tiles").fetchone()[0]
check(f"metadata: name / format jpg / zoom {meta.get('minzoom')}-{meta.get('maxzoom')}", meta.get("format") == "jpg" and meta.get("name", "").startswith("Terrain relief"))
check(f"{n} tiles at zoom {zs}", n > 50 and len(zs) == 6)
from io import BytesIO
from PIL import Image
blob = con.execute("SELECT tile_data FROM tiles WHERE zoom_level=? LIMIT 1", (zs[-1],)).fetchone()[0]
check("a tile is a 256 px picture", Image.open(BytesIO(blob)).size == (256, 256))
con.close()
pic, rng = relief.picture(relief.read_bin(job.path))
px = pic.getpixel((5, pic.size[1] // 2))        # west edge, middle: the sea
check(f"the sea is light blue {px}", px == relief.WATER)
check("v1.53 contours: interval 25-500 m for 10-25 lines (span 3,500 m -> 200 m)", relief.contour_interval(3500) == 200 and relief.contour_interval(400) == 25 and relief.contour_interval(9000) == 500)
gg = relief.read_bin(job.path); pic2, _ = relief.picture(gg)
cols = pic2.getcolors(2 ** 22) or []
dark = sum(c for c, (r, g_, b) in cols if r < 150 and g_ < 120 and b < 90)
check(f"contour lines drawn ({dark} dark brown pixels), picture {relief.UPSCALE}x the grid", dark > 1000 and pic2.size[0] == gg["nlon"] * relief.UPSCALE)
t0 = os.path.getmtime(mb)
check("made once: the same file again", relief.build_mbtiles(job.path) == mb and os.path.getmtime(mb) == t0)

print("== 3. stripmap.py --relief")
csv = work + "route.csv"
open(csv, "w").write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n"
                     "T,1,0,0,43.0,40.9,Start,240,1000,6\nT,2,0,0,43.4,41.4,Target,240,1000,6\nT,3,0,0,43.2,41.9,Home,240,1000,6\n")
out = work + "out"
idx = work + "maps_index.txt"
r = subprocess.run([sys.executable, os.path.join(SM, "stripmap.py"), "--csv", csv, "--out", out, "--build", "5",
                    "--theatre", "Caucasus", "--relief", job.path, "--maps-index", idx], capture_output=True, text=True, timeout=120,
                   env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
st = open(os.path.join(out, "status.txt")).read()
print("    " + [l for l in st.splitlines() if l.startswith("message=")][0])
check("state ok, 2 legs, 'terrain relief from DCS'", "state=ok" in st and "terrain relief from DCS" in st and st.count("leg=") == 2)
check("tilesnote=Terrain relief (from DCS)", "tilesnote=Terrain relief (from DCS)" in st)
check("no tiles missing on the legs (30 km margin)", " 0 missing" in st and "missing; leg" in st and st.count(" 0 missing") == 2)
check("no maps index written for a relief build", not os.path.exists(idx))

print("== 4. The hook and the Special page (static)")
src = open(os.path.join(SM, "StripMap.lua"), encoding="utf-8").read()
check("StripMap.lua: reliefWanted (Special *relief*, Automatic with no tile file / none covering)",
      'M.RELIEF = "*relief*"' in src and "function M.reliefWanted" in src and "M.noTilesFor[th]" in src)
check("StripMap.lua: --relief to the helper, no --maps-index then", '"--relief"' in src and "not divert and not build.reliefPath and (not build.chartsGeo or build.chartsFallback) then" in src)
check("StripMap.lua: sampling 2 ms a frame, then launchBuild", 'build.reliefMod.step, build.reliefJob, 0.002' in src and "function M.launchBuild" in src)
db = open(os.path.join(TOP, "mod/Mods/Services/DCSCrew/Options/optionsDb.lua"), encoding="utf-8").read()
check("Special page: 'Terrain relief' (*relief*) after Automatic in each map's list", "Item(plain('Terrain relief')):Value(\"*relief*\")" in db)

print("== 5. Refold Map")
dlg = open(os.path.join(SM, "StripMapWindow.dlg"), encoding="utf-8").read()
i = dlg.index('["BtnDivert"]')
check("BtnDivert text 'Refold/Divert' (v1.54; 'Refold Map' in v1.53), 112 px wide", '"Refold/Divert"' in dlg[i:i + 900] and '["w"] = 112, ["x"] = 3' in dlg[i:i + 900])
check("Show/Hide Stopwatch at x 118, Request vectors at x 281", '["w"] = 160, ["x"] = 118' in dlg and '["w"] = 128, ["x"] = 281' in dlg)

print("== 6. Towns and airfields")
real = open(os.path.join(HERE, "data/towns_MarianasWWII.lua"), encoding="utf-8").read()   # Toni's file, 27 Dec
rt = Rm.parseTowns(real)
check(f"DCS's own towns.lua (Marianas WWII): all 22 towns read ({rt[1].name}, {rt[2].name}, ...)", len(rt) == 22 and rt[1].name == "San Jose")
towns_lua = """local gettext = require("i_18n")
local       _ = gettext.translate

towns = {
["GUDAUTA"] = { latitude = 43.103, longitude = 40.628, display_name = _("GUDAUTA")},
["KRASNAYA POL'ANA"] = { latitude = 43.0, longitude = 41.02, display_name = _("KRASNAYA POL'ANA")},
['NOVY AFON'] = { latitude = 43.09, longitude = 40.81 },
["FAR AWAY"] = { latitude = 45.5, longitude = 38.0, display_name = _("Far Away")},
}"""
tp = Rm.parseTowns(towns_lua)
names = [tp[k].name for k in range(1, len(tp) + 1)]
check(f"towns.lua parsed: 4 towns, a name with an apostrophe, display name or the key {names}",
      len(tp) == 4 and "GUDAUTA" in names and "KRASNAYA POL'ANA" in names and "NOVY AFON" in names)
inst = work + "DCS/"
os.makedirs(inst + "Mods/terrains/Caucasus/Map", exist_ok=True)
open(inst + "Mods/terrains/Caucasus/Map/towns.lua", "w").write(towns_lua)
lua.execute('''
Terrain.GetSurfaceType = function() return "land" end
Terrain.convertMetersToLatLon = function(x, z) return 43 + x / 111320, 41 + z / 81400 end
Terrain.GetTerrainConfig = function(k) if k ~= "Airdromes" then return nil end return {
  [1] = { display_name = "Sukhumi-Babushara", reference_point = { x = 9000, y = 9000 }, roadnet = "a1" },
  [2] = { display_name = "Old Strip", reference_point = { x = 5000, y = 5000 }, abandoned = true, roadnet = "a2" },
  [3] = { display_name = "Far Field", reference_point = { x = 900000, y = 900000 }, roadnet = "a3" } } end
Terrain.getRunwayList = function(r) if r == "a1" then return { { edge1x = 8000, edge1y = 8000, edge2x = 10000, edge2y = 10500 } } end return {} end''')
jp = Rm.start(pts, "Caucasus", work)
tpath = inst + "Mods/terrains/Caucasus/Map/towns.lua"

n = Rm.writePlaces(jp, tpath)
pl = open(jp.path[:-4] + ".txt", encoding="utf-8").read().splitlines()
check(f"places file: towns inside the map, active airfields, runway ends ({n}: {[l[:1] for l in pl]})",
      sum(l.startswith("T|") for l in pl) == 3 and sum(l.startswith("A|") for l in pl) == 1 and sum(l.startswith("R|") for l in pl) == 1)
check("upper-case names in title case (NOVY AFON -> Novy Afon, KRASNAYA POL'ANA -> Krasnaya Pol'ana)",
      any(l.endswith("|Novy Afon") for l in pl) and any(l.endswith("|Krasnaya Pol'ana") for l in pl))
check("log: towns / airfields count", any("3 town(s), 1 airfield(s)" in m for m in LOG))
n2 = Rm.writePlaces(jp, None)
check("no towns.lua: airfields only, logged", n2 == 1 and any("no towns list" in m for m in LOG))
Rm.writePlaces(jp, tpath)
towns, fields, rws = relief.load_places(jp.path)
check("relief.py reads it back", len(towns) == 3 and fields[0][2] == "Sukhumi-Babushara" and len(rws) == 1)
zmax = relief.place_labels((towns, fields, rws), 11, 6, 11)
check("deepest zoom: 3 towns + 1 airfield placed, the runway", len(zmax[0]) == 4 and len(zmax[1]) == 1)
low = relief.place_labels((towns, fields, rws), 7, 6, 11)
check("zoom 7: the airfield only (no towns above the 3 deepest), none at the lowest", [i["kind"] for i in low[0]] == ["A"] and not relief.place_labels((towns, fields, rws), 6, 6, 11)[0])
crowd = ([(43.0, 41.0 + i * 0.0001, f"Town {i}") for i in range(20)], [], [])
check("crowded towns decluttered (labels don't overlap)", len(relief.place_labels(crowd, 11, 6, 11)[0]) < 5)
mb2 = relief.build_mbtiles(jp.path)
check("tiles made again after the places file changed", os.path.getmtime(mb2) >= os.path.getmtime(jp.path[:-4] + ".txt"))
src = open(os.path.join(SM, "StripMap.lua"), encoding="utf-8").read()
check("StripMap.lua writes the places after the samples; towns.lua found by MapRadio's R.path (as Radio.lua)",
      "function M.reliefPlaces" in src and src.count("M.reliefPlaces(") >= 3 and "R.path, tostring(theatre" in src and "[[Map\\towns.lua]]" in src)
lua.execute("local o = io.open; io.open = function(p, m) return o((tostring(p):gsub([[\\]], '/')), m) end")   # Windows paths offline
MR = lua.execute(open(os.path.join(TOP, "mod/Mods/Services/DCSCrew/Common/Radio/MapRadio.lua"), encoding="utf-8").read())
rad = MR(lua.table_from({"log": lambda m: None, "installDir": lambda: "", "getTheatre": lambda: "Caucasus",
                         "folder": lambda: inst + "Mods/terrains"}))
found = str(rad.path("Caucasus", "Map/towns.lua")).replace("\\", "/")
check(f"MapRadio R.path finds Map/towns.lua under a set terrains folder (Toni's are on G:) -> ...{found[-22:]}", found.endswith("Caucasus/Map/towns.lua"))

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
