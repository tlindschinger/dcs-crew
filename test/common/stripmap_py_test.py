# DCSCrew v1.20 offline test: stripmap.py 0.40 (maps index, tile file chosen in Options).
# v1.21: stripmap.py 0.41 - a chosen file outside the map folders (Browse / path box) is in the index.
#   1. --index-only --maps-index: maps_index.txt lists every .mbtiles file with coverage,
#      bounds, max zoom and name match; status kind=index; no pictures
#   2. coverage from the 'bounds' metadata (full / part / none) and, without bounds,
#      from the tiles under each waypoint
#   3. pick_tiles: automatic = best cover; --mbtiles-force = that file whatever it covers;
#      a forced file that is gone -> automatic, with a note
#   4. full build with --mbtiles-force (needs Pillow): status tilesforced=1,
#      message "(chosen in Options)"; without it tilesforced=0
# Real stripmap.py and kneeboard_core.py, made-up tile files (sqlite, blank tiles).
import io, os, sqlite3, sys, tempfile, types
from env import check, done

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SMDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
sys.path.insert(0, SMDIR)
sys.dont_write_bytecode = True     # no __pycache__ in the mod folder
import stripmap  # noqa: E402

W = tempfile.mkdtemp(prefix="sm120py_")
MAPS = os.path.join(W, "Maps"); os.makedirs(MAPS)
OUT = os.path.join(W, "out")
ROUTE = [(42.10, 41.60), (42.20, 41.80), (42.30, 42.00), (42.40, 42.20)]


def png_tile():
    try:
        from PIL import Image
        b = io.BytesIO(); Image.new("RGB", (256, 256), (200, 210, 190)).save(b, "PNG"); return b.getvalue()
    except ImportError:
        return b"\x89PNG"


def mbtiles(name, bounds=None, maxzoom=9, tiles_for=None, around=1):
    p = os.path.join(MAPS, name)
    c = sqlite3.connect(p)
    c.execute("CREATE TABLE metadata (name text, value text)")
    c.execute("CREATE TABLE tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob)")
    c.execute("INSERT INTO metadata VALUES ('name', ?)", (name,))
    c.execute("INSERT INTO metadata VALUES ('maxzoom', ?)", (str(maxzoom),))
    c.execute("INSERT INTO metadata VALUES ('format', 'png')")
    if bounds: c.execute("INSERT INTO metadata VALUES ('bounds', ?)", (bounds,))
    import math
    for lat, lon in (tiles_for or []):
        for z in range(maxzoom + 1):
            n = 2 ** z
            x = int((lon + 180) / 360 * n)
            y = int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n)
            for dx in range(-around, around + 1):
                for dy in range(-around, around + 1):
                    c.execute("INSERT INTO tiles VALUES (?,?,?,?)", (z, x + dx, n - 1 - (y + dy), png_tile()))
    c.commit(); c.close()
    return p


full = mbtiles("caucasus_full.mbtiles", "40.0,41.0,46.0,44.0", 9, ROUTE)
part = mbtiles("caucasus_west.mbtiles", "40.0,41.0,41.9,44.0", 10)
none = mbtiles("syria.mbtiles", "34.0,32.0,38.0,37.0", 9)
nob = mbtiles("custom_nobounds.mbtiles", None, 12, ROUTE[:1], around=0)   # a tile under the first waypoint only

CSV = os.path.join(W, "route.csv")
with open(CSV, "w") as f:
    f.write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
    for i, (lat, lon) in enumerate(ROUTE):
        f.write(f"Viper-1,{i},{i * 1000},{i * 1000},{lat},{lon},W{i},{0 if i == 0 else 300},900,6.5\n")


def status():
    return dict(l.split("=", 1) for l in open(os.path.join(OUT, "status.txt")).read().splitlines() if "=" in l)


def index(path):
    lines = open(path).read().splitlines()
    head = dict(l.split("=", 1) for l in lines if "=" in l and not l.startswith("file="))
    files = {os.path.basename(l[5:].split("|")[0]): l[5:].split("|") for l in lines if l.startswith("file=")}
    return head, files


print("== 1. --index-only")
IDX = os.path.join(W, "maps_index.txt")
rc = stripmap.main(["--csv", CSV, "--out", OUT, "--build", "7", "--mbtiles-dir", MAPS, "--theatre", "Caucasus",
                    "--maps-index", IDX, "--index-only"])
st = status()
check("exit 0, status kind=index, state ok", rc == 0 and st.get("kind") == "index" and st.get("state") == "ok")
check("no pictures written", not [f for f in os.listdir(OUT) if f.endswith(".png")])
head, files = index(IDX)
print("    index:", head, {k: v[1:] for k, v in files.items()})
check("index head: version 0.42, build 7, theatre, 4 waypoints",
      head.get("version") == stripmap.VERSION == "0.42" and head.get("build") == "7"
      and head.get("theatre") == "Caucasus" and head.get("waypoints") == "4")
check("all 4 files listed", sorted(files) == sorted(os.path.basename(p) for p in [full, part, none, nob]))
check("used = the best file (caucasus_full)", os.path.basename(head.get("used", "")) == "caucasus_full.mbtiles")
check("forced empty", head.get("forced") == "")

print("== 2. coverage")
check("full bounds: coverage 1.000, bounds kept, zoom 9, name match",
      files["caucasus_full.mbtiles"][1:4] == ["1.000", "40.0,41.0,46.0,44.0", "9"] and int(files["caucasus_full.mbtiles"][4]) > 0)
check("part bounds: coverage 0.500 (2 of 4 waypoints west of 41.9)", files["caucasus_west.mbtiles"][1] == "0.500")
check("other map: coverage 0.000, no name match", files["syria.mbtiles"][1] == "0.000" and files["syria.mbtiles"][4] == "0")
check("no bounds: from the tiles (1 of 4 waypoints has a tile at z12) = 0.250, bounds empty, zoom 12",
      files["custom_nobounds.mbtiles"][1:4] == ["0.250", "", "12"])
check("index without a route: coverage ?", stripmap.main(["--out", OUT, "--mbtiles-dir", MAPS, "--maps-index", IDX, "--index-only"]) == 0
      and all(v[1] == "?" for v in index(IDX)[1].values()))

print("== 3. pick_tiles")
wps = stripmap.load_route(CSV)
A = lambda **k: types.SimpleNamespace(**{**dict(mbtiles="", mbtiles_dir=[MAPS], theatre="Caucasus", mbtiles_force="",
                                                  maps_index="", build="1"), **k})
p, note, forced = stripmap.pick_tiles(A(), wps)
check("automatic: caucasus_full, not forced", os.path.basename(p) == "caucasus_full.mbtiles" and not forced)
p, note, forced = stripmap.pick_tiles(A(mbtiles_force=none), wps)
check("forced syria.mbtiles (covers nothing) is used, note '(chosen in Options)'",
      p == none and forced and note == "syria.mbtiles (chosen in Options)")
p, note, forced = stripmap.pick_tiles(A(mbtiles_force=os.path.join(MAPS, "gone.mbtiles"), maps_index=IDX), wps)
print("    note:", note)
check("forced file gone: automatic choice, note says so",
      os.path.basename(p) == "caucasus_full.mbtiles" and not forced and note.startswith("chosen file gone.mbtiles not found - automatic:"))
check("index records the forced name", index(IDX)[0].get("forced", "").endswith("gone.mbtiles"))

print("== 3b. v0.41: forced file in another folder (Options > Browse / path box)")
import shutil
ELSE = os.path.join(W, "elsewhere"); os.makedirs(ELSE, exist_ok=True)
far = os.path.join(ELSE, "my_own.mbtiles"); shutil.copy(full, far)
p, note, forced = stripmap.pick_tiles(A(mbtiles_force=far, maps_index=IDX), wps)
head, files = index(IDX)
check("used and forced, note '(chosen in Options)'", p == far and forced and note == "my_own.mbtiles (chosen in Options)")
check("index lists it with its coverage (1.000) beside the folder's 4", files.get("my_own.mbtiles", [None, None])[1] == "1.000"
      and len(files) == 5 and head.get("used") == far)
p, note, forced = stripmap.pick_tiles(A(mbtiles_force=full, maps_index=IDX), wps)
check("a forced file already in the folder is not listed twice", len(index(IDX)[1]) == 4)

print("== 4. full build")
try:
    import PIL  # noqa
    have_pil = True
except ImportError:
    have_pil = False
if have_pil:
    rc = stripmap.main(["--csv", CSV, "--out", OUT, "--build", "8", "--mbtiles-dir", MAPS, "--theatre", "Caucasus",
                        "--mbtiles-force", part, "--maps-index", IDX])
    st = status()
    print("    status:", {k: st[k] for k in ("state", "message", "tilesforced") if k in st})
    check("forced build: ok, tiles = caucasus_west, tilesforced=1, message '(chosen in Options)'",
          rc == 0 and st.get("state") == "ok" and st.get("tiles") == part and st.get("tilesforced") == "1"
          and "(chosen in Options)" in st.get("message", ""))
    check("3 leg pictures for build 8", len([f for f in os.listdir(OUT) if f.endswith("_b8.png")]) == 3)
    check("maps index written by the build too (build=8, forced)", index(IDX)[0].get("build") == "8"
          and index(IDX)[0].get("forced") == part)
    rc = stripmap.main(["--csv", CSV, "--out", OUT, "--build", "9", "--mbtiles-dir", MAPS, "--theatre", "Caucasus"])
    st = status()
    check("automatic build: tilesforced=0, no '(chosen in Options)'",
          rc == 0 and st.get("tilesforced") == "0" and "chosen in Options" not in st.get("message", "")
          and os.path.basename(st.get("tiles", "")) == "caucasus_full.mbtiles")
else:
    print("    (Pillow missing - full build skipped)")
done()
