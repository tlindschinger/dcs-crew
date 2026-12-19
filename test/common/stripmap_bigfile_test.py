# DCSCrew v1.36 offline test: big / unindexed .mbtiles (Toni's v1.35 log: a 9 GB Caucasus z14 file he
# made by accident in DCSCrew\Maps; the helper rebuilt yesterday's Caucasus request at start and never
# finished; today's Afghanistan builds never finished either). v1.34 read every candidate file's whole
# tiles table each build (SELECT DISTINCT zoom_level, before looking at its bounds), and without the
# usual index every tile lookup is a scan of the whole file too.
# Measured on this test PC with a 2.6 GB unindexed z14 Caucasus stand-in (page cache warm): v1.35 code
# 457 s for a 4-leg Batumi route, its file scoring 26 s for an Afghanistan route; v1.36: 3.5 s / 0.0 s.
# This test uses a smaller stand-in (about 40 MB) and scaled-down time budgets:
#   1. indexed z14 Caucasus stand-in: a full build; every query on the tiles table is index-bound
#      (EXPLAIN QUERY PLAN: SEARCH, never SCAN), no DISTINCT / COUNT over the table; tiles drawn
#   2. the same without the index: the v1.35 queries would scan it (plan SCAN); now the file is
#      skipped within the time budget and logged "file ... too slow - skipped (no tiles index)"
#   3. chosen in Options (forced) without the index: tile reads time-limited, the build finishes
#   4. an Afghanistan route: the Caucasus file (no bounds, named for Caucasus) and a file whose bounds
#      miss the route get no tile query at all
#   5. the chain, each fix on its own: stale Caucasus request skipped at start; a build that hangs on
#      the file stopped by the time limit (state=error, next request built); heartbeat fresh with
#      "busy" all along
# Stand-ins only, not DCS or Toni's file: whether his file has the index is ASSUMED unknown.
import importlib.machinery, importlib.util, io, math, os, shutil, sqlite3, sys, tempfile, threading, time
from env import check, done

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SMDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
sys.path.insert(0, SMDIR)
import kneeboard_core as K   # noqa: E402
import stripmap as S         # noqa: E402
from PIL import Image        # noqa: E402

TMP = tempfile.mkdtemp(prefix="sm136big_")
MAPS = os.path.join(TMP, "Maps")
os.makedirs(MAPS)


def tile_xy(lat, lon, z):
    n = 2 ** z
    la = math.radians(lat)
    return int((lon + 180) / 360 * n), int((1 - math.log(math.tan(la) + 1 / math.cos(la)) / math.pi) / 2 * n)


def png_blob(colour, pad=2500):
    b = io.BytesIO()
    Image.new("RGB", (256, 256), colour).save(b, "PNG")
    return b.getvalue() + b"\0" * pad          # PNG readers stop at IEND; the padding makes the file big


def make_big(path, index=True, box=(41.0, 40.8, 42.4, 42.6), levels=range(8, 15), bounds=None, name="Caucasus Georgia"):
    c = sqlite3.connect(path)
    c.execute("PRAGMA journal_mode=OFF"); c.execute("PRAGMA synchronous=OFF")
    c.execute("CREATE TABLE metadata (name text, value text)")
    c.execute("CREATE TABLE tiles (zoom_level integer, tile_column integer, tile_row integer, tile_data blob)")
    meta = [("name", name), ("format", "png"), ("minzoom", str(levels[0])), ("maxzoom", str(levels[-1]))]
    if bounds:
        meta.append(("bounds", bounds))
    c.executemany("INSERT INTO metadata VALUES (?,?)", meta)
    blobs = [png_blob((90 + 20 * z, 140, 90)) for z in range(25)]
    rows = 0
    for z in levels:
        x0, y1 = tile_xy(box[0], box[1], z)
        x1, y0 = tile_xy(box[2], box[3], z)
        def gen():
            for x in range(x0, x1 + 1):
                for y in range(y0, y1 + 1):
                    yield (z, x, 2 ** z - 1 - y, blobs[z])
        c.executemany("INSERT INTO tiles VALUES (?,?,?,?)", gen())
        rows += (x1 - x0 + 1) * (y1 - y0 + 1)
    if index:
        c.execute("CREATE UNIQUE INDEX tile_index ON tiles (zoom_level, tile_column, tile_row)")
    c.commit(); c.close()
    return rows


def route(path, pts):
    with open(path, "w", encoding="utf-8") as f:
        f.write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
        for i, (la, lo) in enumerate(pts):
            f.write(f"Huey,{i},0,0,{la},{lo},WP{i},{0 if i == 0 else 90},300,6.5\n")
    return path


BATUMI = route(os.path.join(TMP, "batumi.csv"), [(41.61, 41.60), (41.65, 41.70), (41.656, 41.708), (41.70, 41.85)])
AFG = route(os.path.join(TMP, "afg.csv"), [(34.404260, 70.490878), (34.414509, 70.524494)])   # Toni's divert leg

# every statement run on a tile file, by file
STMTS = []
_connect = sqlite3.connect
def traced(*a, **kw):
    c = _connect(*a, **kw)
    db = str(a[0] if a else kw.get("database"))
    try:
        c.set_trace_callback(lambda sql: STMTS.append((db, sql)))
    except Exception:
        pass
    return c
sqlite3.connect = traced


def plans(path, sqls):
    """EXPLAIN QUERY PLAN of each statement on the tiles table: [(sql, plan text)]"""
    c = _connect(path)
    out = []
    for q in sorted(set(sqls)):
        if " tiles" not in q or q.startswith("PRAGMA") or "sqlite_master" in q:
            continue
        try:
            p = " / ".join(r[3] for r in c.execute("EXPLAIN QUERY PLAN " + q).fetchall())
        except Exception as e:
            p = f"error {e}"
        out.append((q, p))
    c.close()
    return out


def build(csv, out, *extra, theatre="Caucasus"):
    os.makedirs(out, exist_ok=True)
    STMTS.clear()
    t0 = time.time()
    rc = S.main(["--csv", csv, "--out", out, "--build", "7", "--mbtiles-dir", MAPS, "--theatre", theatre,
                 "--speed", "90"] + list(extra))
    st = dict(l.rstrip("\n").split("=", 1) for l in open(os.path.join(out, "status.txt"), encoding="utf-8") if "=" in l)
    return rc, st, time.time() - t0


print("== 1. Indexed z14 Caucasus stand-in: every query index-bound")
BIG = os.path.join(MAPS, "Caucasus_Georgia_z14.mbtiles")
t0 = time.time()
rows = make_big(BIG, index=True)
print(f"    stand-in: {rows} tiles, {os.path.getsize(BIG) / 1e6:.0f} MB, made in {time.time() - t0:.1f} s")
check("stand-in made (z8-14, > 8000 tiles, > 30 MB)", rows > 8000 and os.path.getsize(BIG) > 30e6)
check("tile_index: the usual index found", K.tile_index(_connect(BIG)) is True and S.tile_index(_connect(BIG)) is True)
rc, st, el = build(BATUMI, os.path.join(TMP, "out1"))
mine = [q for db, q in STMTS if os.path.basename(BIG) in db]
pl = plans(BIG, mine)
print(f"    {len(mine)} statements on the file, {len(pl)} distinct on tiles, {el:.1f} s")
check("build ok with the file, z14", rc == 0 and st["state"] == "ok" and st["tiles"].endswith("Caucasus_Georgia_z14.mbtiles")
      and "z14" in st.get("zoom", ""))
check("tiles drawn (found, none missing on leg 1)", "0 tiles found" not in st["zoom"].split(";")[0]
      and " 0 missing" in st["zoom"].split(";")[0])
check("every query on tiles is an index SEARCH, none a SCAN", pl and all("SEARCH" in p and "SCAN" not in p for _, p in pl))
check("no DISTINCT, no COUNT without a zoom_level / column range",
      not any("DISTINCT" in q.upper() for q in mine)
      and all("zoom_level=" in q.replace(" ", "") or "COUNT" not in q.upper() for q in mine))

print("== 2. The same file without the index")
NOIDX = os.path.join(TMP, "noidx.mbtiles")
shutil.copy(BIG, NOIDX)
c = _connect(NOIDX); c.execute("DROP INDEX tile_index"); c.commit(); c.close()
os.remove(BIG); shutil.copy(NOIDX, BIG)
check("tile_index: none", K.tile_index(_connect(BIG)) is False)
old = plans(BIG, ["SELECT DISTINCT zoom_level FROM tiles",
                  "SELECT tile_data FROM tiles WHERE zoom_level=14 AND tile_column=10105 AND tile_row=10267"])
check("v1.35's queries on it: SCAN of the whole table (DISTINCT and each tile)", all("SCAN tiles" in p for _, p in old))
S.SCORE_BUDGET_S = 0.02                     # the 9 GB file takes minutes a scan, this one milliseconds
os.environ["DCSCREW_HELPER_CHILD"] = "1"
err = io.StringIO(); real_err = sys.stderr; sys.stderr = err
try:
    rc, st, el = build(BATUMI, os.path.join(TMP, "out2"))
finally:
    sys.stderr = real_err
    del os.environ["DCSCREW_HELPER_CHILD"]
print(f"    {el:.2f} s, note: {st.get('tilesnote')}")
check("unindexed file skipped (too slow), the build finishes ok", rc == 0 and st["state"] == "ok" and st.get("tiles", "") == ""
      and "too slow, skipped: Caucasus_Georgia_z14.mbtiles (no tiles index)" in st["tilesnote"])
check("logged for helper_log.txt: 'stripmap: file ... too slow - skipped (no tiles index)'",
      "stripmap: file Caucasus_Georgia_z14.mbtiles too slow - skipped (no tiles index)" in err.getvalue())
check("not written to stderr when the hook started the build (its launch-error file)",
      "stripmap:" not in (lambda e: (build(BATUMI, os.path.join(TMP, "out2b")), e.getvalue())[1])(io.StringIO()))
S.SCORE_BUDGET_S = 1.0

print("== 3. Chosen in Options without the index: reads time-limited")
K.READ_BUDGET_S = 0.3
rc, st, el = build(BATUMI, os.path.join(TMP, "out3"), "--mbtiles-force", BIG)
print(f"    {el:.2f} s, zoom: {st.get('zoom', '')[:200]}")
check("forced unindexed file: build finishes ok with it", rc == 0 and st["state"] == "ok" and st["tilesforced"] == "1")
check("zoom line says: no index, file too slow - the rest of the tiles not read",
      "no index on (zoom_level, tile_column, tile_row)" in st["zoom"] and "the rest of the tiles not read" in st["zoom"])
K.READ_BUDGET_S = 45.0

print("== 4. Afghanistan route: no tile queries on other theatres' files")
OTHER = os.path.join(MAPS, "esri_world_part.mbtiles")
make_big(OTHER, index=True, box=(41.0, 40.8, 41.2, 41.0), levels=range(8, 11), bounds="40.8,41.0,41.0,41.2", name="part")
rc, st, el = build(AFG, os.path.join(TMP, "out4"), theatre="Afghanistan")
on_big = [q for db, q in STMTS if os.path.basename(BIG) in db]
on_other = [q for db, q in STMTS if os.path.basename(OTHER) in db]
check("build ok, no file covers it (grey)", rc == 0 and st["state"] == "ok" and "cover this route" in st["tilesnote"])
check("Caucasus-named file without bounds: metadata read only, no query on tiles",
      on_big and all(" tiles" not in q for q in on_big))
check("file whose bounds miss the route: metadata only", on_other and all(" tiles" not in q for q in on_other))
check("other_theatre: Caucasus file on Afghanistan named, not on Caucasus", S.other_theatre(BIG, "Afghanistan") == "caucasus"
      and S.other_theatre(BIG, "Caucasus") is None and S.other_theatre(OTHER, "Afghanistan") is None)

print("== 5. The chain, each fix on its own")
HROOT = os.path.join(TMP, "SG")
HD = os.path.join(HROOT, "Mods", "Services", "DCSCrew", "Common", "StripMap")
os.makedirs(HD)
shutil.copy(os.path.join(SMDIR, "StripMap helper.pyw"), HD)
# v1.35's behaviour on the 9 GB file: the build never ends (stand-in: sleeps, writes "running")
with open(os.path.join(HD, "stripmap.py"), "w") as f:
    f.write("import os, sys, time\na = sys.argv[1:]\nout, b = a[a.index('--out') + 1], a[a.index('--build') + 1]\n"
            "open(os.path.join(out, 'status.txt'), 'w').write('build=%s\\nstate=running\\n' % b)\n"
            "if '--csv' in a and 'afg' in a[a.index('--csv') + 1]:\n"
            "    open(os.path.join(out, 'status.txt'), 'w').write('build=%s\\nstate=ok\\nmessage=1 leg\\n' % b); sys.exit(0)\n"
            "time.sleep(300)\n")
p = os.path.join(HD, "StripMap helper.pyw")
spec = importlib.util.spec_from_file_location("h136", p, loader=importlib.machinery.SourceFileLoader("h136", p))
H = importlib.util.module_from_spec(spec); spec.loader.exec_module(H)
os.makedirs(H.WORK, exist_ok=True)
LOGS = []
H.log = LOGS.append
H.dcs_running = lambda: True
OUT = H.WORK
def req(bid, csv, age):
    with open(H.REQUEST, "w") as f:
        f.write(f"build={bid}\narg=--csv\narg={csv}\narg=--out\narg={OUT}\narg=--build\narg={bid}\nend\n")
    t = time.time() - age
    os.utime(H.REQUEST, (t, t))
def status():
    return dict(l.rstrip("\n").split("=", 1) for l in open(os.path.join(OUT, "status.txt")) if "=" in l)
# a) stale skip alone: yesterday's Caucasus request at start is not built; today's Afghanistan one is
req("1797388954480", BATUMI, 20 * 3600)
REAL_SLEEP = time.sleep
n = [0]
def sl(s):
    if s != H.POLL_S:
        return REAL_SLEEP(s)
    n[0] += 1
    if n[0] == 1:
        req("1797465082321", AFG, 0)               # the hook writes today's request
    if n[0] >= 3:
        raise KeyboardInterrupt
H.time.sleep = sl
try:
    H.main([])
except KeyboardInterrupt:
    pass
H.time.sleep = REAL_SLEEP
check("stale skip: yesterday's Caucasus request not built at start, today's Afghanistan one built at once",
      any(l.startswith("skipped stale request 1797388954480") for l in LOGS) and not any(l == "build 1797388954480" for l in LOGS)
      and any(l == "build 1797465082321 finished (0)" for l in LOGS) and status()["state"] == "ok")
# b) time limit alone: the Caucasus build that never ends is stopped; the next request is built
os.environ["DCSCREW_STRIPMAP_TIMEOUT_S"] = "2"
hb = H.Heartbeat(period=0.25)
beats = []
th = threading.Thread(target=lambda: H.build_isolated("1797388954480", ["--csv", BATUMI, "--out", OUT, "--build", "1797388954480"], hb))
t0 = time.time(); th.start()
while th.is_alive():
    time.sleep(0.3)
    try:
        beats.append((time.time() - os.path.getmtime(H.ALIVE), open(H.ALIVE).read()))
    except OSError:
        pass
th.join()
st = status()
check("time limit: the hanging Caucasus build stopped after 2 s, state=error with the reason", time.time() - t0 < 15
      and st["build"] == "1797388954480" and st["state"] == "error" and "stopped after 2 s" in st["message"])
check("heartbeat thread: fresh and 'busy 1797388954480' all through it (the hook sees a busy helper, not a dead one)",
      len(beats) >= 4 and all(a < 2 and " busy 1797388954480 " in t for a, t in beats[:-1]))
rc = H.build_isolated("1797465244111", ["--csv", AFG, "--out", OUT, "--build", "1797465244111"], hb)
check("the next (Afghanistan) request built by the same helper", rc == 0 and status()["state"] == "ok"
      and status()["build"] == "1797465244111")
del os.environ["DCSCREW_STRIPMAP_TIMEOUT_S"]
# c) the query fix alone: shown in sections 2 and 4 (the build itself no longer hangs on the file)

sqlite3.connect = _connect
shutil.rmtree(TMP, ignore_errors=True)
done()
