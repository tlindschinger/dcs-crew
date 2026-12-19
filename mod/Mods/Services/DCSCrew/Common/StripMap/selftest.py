#!/usr/bin/env python3
r"""selftest.py - DCSCrew strip-map self-test (DCSCrew v1.23)

Checks that a Python can build strip maps: the modules stripmap.py needs (PIL, sqlite3,
kneeboard_core), then one small build from a made-up route and a made-up tile file in a
temporary folder. Nothing in Saved Games is changed.

  "Install Python for DCSCrew.bat" runs it with the installed Python and with the one
  that comes with DCSCrew (Mods\Services\DCSCrew\Python\python.exe). By hand:
      py selftest.py            or      <...>\Python\python.exe selftest.py

Prints one line per check and "SELFTEST OK" or "SELFTEST FAILED"; exit code 0 / 1.
"""
import io
import math
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.dont_write_bytecode = True     # no __pycache__ in the mod folder
ROUTE = [(42.0, 41.6), (42.2, 41.9)]   # one leg


def say(ok, text):
    print(("ok    " if ok else "FAIL  ") + text)
    return ok


def tile_png(Image):
    b = io.BytesIO()
    Image.new("RGB", (256, 256), (200, 210, 190)).save(b, "PNG")
    return b.getvalue()


def tile_xy(lat, lon, z):
    n = 2 ** z
    x = int((lon + 180) / 360 * n)
    y = int((1 - math.log(math.tan(math.radians(lat)) + 1 / math.cos(math.radians(lat))) / math.pi) / 2 * n)
    return x, y


def make_mbtiles(sqlite3, path, png, zooms=(11,)):
    """tiles over the whole route (+2 around) at zooms where a leg is 1000+ px long (fast build)"""
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE metadata (name text, value text)")
    c.execute("CREATE TABLE tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob)")
    for k, v in (("name", "selftest"), ("format", "png"), ("minzoom", str(zooms[0])), ("maxzoom", str(zooms[-1])),
                 ("bounds", "41.0,41.5,43.0,43.0")):
        c.execute("INSERT INTO metadata VALUES (?, ?)", (k, v))
    for z in zooms:
        n = 2 ** z
        xs, ys = zip(*[tile_xy(lat, lon, z) for lat, lon in ROUTE])
        for x in range(min(xs) - 2, max(xs) + 3):
            for y in range(min(ys) - 2, max(ys) + 3):
                c.execute("INSERT INTO tiles VALUES (?,?,?,?)", (z, x, n - 1 - y, png))
    c.commit()
    c.close()


def main():
    print("DCSCrew strip-map self-test: Python %s (%s)" % (sys.version.split()[0], sys.executable))
    ok = True
    ok &= say(sys.version_info >= (3, 8), "Python 3.8 or newer")
    try:
        import sqlite3
        ok &= say(True, "sqlite3 (SQLite %s)" % sqlite3.sqlite_version)
    except Exception as e:      # noqa: BLE001
        sqlite3 = None
        ok &= say(False, "sqlite3: %s" % e)
    try:
        import PIL
        from PIL import Image, ImageDraw, ImageFont   # noqa: F401
        ok &= say(True, "Pillow %s" % getattr(PIL, "__version__", "?"))
    except Exception as e:      # noqa: BLE001
        Image = None
        ok &= say(False, "Pillow: %s - run: py -m pip install --user pillow" % e)
    sys.path.insert(0, HERE)
    try:
        import kneeboard_core   # noqa: F401
        import stripmap
        ok &= say(True, "stripmap.py %s and kneeboard_core.py" % stripmap.VERSION)
    except Exception as e:      # noqa: BLE001
        stripmap = None
        ok &= say(False, "stripmap.py / kneeboard_core.py: %s" % e)
    if not (sqlite3 and Image and stripmap):
        print("SELFTEST FAILED")
        return 1
    work = tempfile.mkdtemp(prefix="dcscrew_selftest_")
    try:
        maps, out = os.path.join(work, "Maps"), os.path.join(work, "out")
        os.makedirs(maps)
        make_mbtiles(sqlite3, os.path.join(maps, "selftest.mbtiles"), tile_png(Image))
        csv_path = os.path.join(work, "route.csv")
        with open(csv_path, "w") as f:
            f.write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
            for i, (lat, lon) in enumerate(ROUTE):
                f.write("Test-1,%d,%d,%d,%s,%s,W%d,%d,900,6.5\n" % (i, i * 1000, i * 1000, lat, lon, i, 0 if i == 0 else 200))
        rc = stripmap.main(["--csv", csv_path, "--out", out, "--build", "1", "--mbtiles-dir", maps,
                            "--theatre", "Caucasus", "--speed", "200"])
        st = {}
        sp = os.path.join(out, "status.txt")
        if os.path.isfile(sp):
            with open(sp, encoding="utf-8") as f:
                st = dict(l.split("=", 1) for l in f.read().splitlines() if "=" in l)
        pngs = [n for n in os.listdir(out) if n.endswith(".png")] if os.path.isdir(out) else []
        ok &= say(rc == 0 and st.get("state") == "ok", "build: %s" % (st.get("message") or ("exit %s" % rc)))
        ok &= say(len(pngs) >= 1, "%d leg picture(s) written" % len(pngs))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print("SELFTEST OK" if ok else "SELFTEST FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
