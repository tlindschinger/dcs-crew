# DCSCrew v1.23 offline test: the strip map with DCS Options > Special > DCSCrew (PENDING
# "Next version" items 2 and 3).
#   1. keys: the page's "Other aircraft" row (stripMapKeysOther) in an aircraft without a crew;
#      an own pair saved in-game for that type wins; each unset key of an own pair = the shared one
#   2. an aircraft with a crew: the row saved under the profile's type (stripMap.kneeboard,
#      e.g. "OH-6A") also applies to a unit type that only contains it
#   3. tiles: the Special page's file for the map (second maps folder first, then DCSCrew\Maps)
#      is passed as --mbtiles-force; missing -> automatic, logged once; an in-game pick wins;
#      the in-game "Automatic" (M.AUTO_PICK) wins too
# Stand-ins only (test/common/env.py, the F-16 mission of stripmap_any_test.py), not DCS.
import os
from env import make_root, Env, check, done, put

HERE = os.path.dirname(os.path.abspath(__file__))
any_src = open(os.path.join(HERE, "stripmap_any_test.py"), encoding="utf-8").read()
ns_any = {}
exec(any_src[any_src.index("MISSION = r'''"):any_src.index('print("== 1.')], ns_any)


def strip_env(config, type_="F-16C_50", files=(), open_map=True):
    root = make_root(layout="services")
    if callable(config): config = config(root)
    put(root + "/Config/DCSCrewConfig.lua", "config = " + config + "\n")
    for f in files: put(root + "/" + f, "x")
    e = Env(root)
    e.run(ns_any["MISSION"])
    e.run('''CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end
DCS.getCurrentMission = function() return MIS end
DCS.getPlayerUnit = function() return 12 end
rawset(Export, "LoCoordsToLatLong", function(x, z) local a, b = LL(x, z); return {latitude = a, longitude = b} end)''')
    e.frames(2)
    e.run(f"HANDLER.onMissionLoadEnd(); TYPE = '{type_}'"); e.frames(3)
    if open_map:
        k = e.ev("SAVED_CONFIG.stripMapHotkey") or "Ctrl+Shift+j"
        if k in e.hot(): e.press(k); e.frames(2)
    return e


def acts(e, key):
    n = len(e.logs(f"hotkey {key} pressed"))
    if key not in e.hot(): return None
    e.press(key); e.frames(0.1)
    l = e.logs(f"hotkey {key} pressed")
    return l[-1].split("(")[-1].rstrip(")") if len(l) > n else None


def request(e):
    p = e.root + "/DCSCrew/StripMap/request.txt"
    return open(p, encoding="utf-8").read().split("\n") if os.path.isfile(p) else []


def arg(e, name):
    r = request(e)
    for i, l in enumerate(r):
        if l == "arg=" + name and i + 1 < len(r): return r[i + 1][4:]
    return None


print("== 1. Other aircraft row")
e = strip_env('{ stripMapKeysOther = { prev = "Ctrl+Alt+1", map = "Ctrl+Alt+m" } }', open_map=False)
check("F-16: Other row's map key opens the strip map, its prev key is bound",
      acts(e, "Ctrl+Alt+m") == "stripmap" and "Ctrl+Alt+1" in e.hot())
check("... next not set in the row: the shared Ctrl+Shift+]", acts(e, "Ctrl+Shift+]") == "smnext")
check("... the shared map key is quiet", acts(e, "Ctrl+Shift+j") is None)
e = strip_env('{ stripMapKeysOther = { prev = "Ctrl+Alt+1" }, stripMapKeysByAircraft = { ["F-16C_50"] = { prev = "Ctrl+Alt+2" } } }', open_map=False)
check("an own pair saved in-game for the F-16 wins over the Other row", "Ctrl+Alt+2" in e.hot() and acts(e, "Ctrl+Alt+1") is None)
e = strip_env('{ stripMapKeysOther = { prev = "Ctrl+Alt+1" } }', type_="UH-1H", open_map=False)
check("UH-1H (a crew aircraft): the Other row does not apply", acts(e, "Ctrl+Alt+1") is None and acts(e, "Ctrl+Shift+[") is not None)

print("== 2. Crew aircraft: the profile's row")
e = strip_env('{ stripMapKeysByAircraft = { ["OH-6A"] = { map = "Ctrl+Alt+o" } } }', type_="OH-6A_variant", open_map=False)
check("unit type OH-6A_variant uses the OH-6A row's map key", acts(e, "Ctrl+Alt+o") == "stripmap")
check("... the prev / next keys not in the row stay the shared ones", "Ctrl+Shift+[" in e.hot() and "Ctrl+Shift+]" in e.hot())

print("== 3. Tiles from the Special page")
e = strip_env('{ stripMapSpecialTiles = { Caucasus = "cau.mbtiles" } }', files=["DCSCrew/Maps/cau.mbtiles"])
f = arg(e, "--mbtiles-force") or ""
check("page file in DCSCrew\\Maps -> --mbtiles-force", f.replace("\\", "/").endswith("/DCSCrew/Maps/cau.mbtiles"))
e = strip_env(lambda root: '{ stripMapSpecialTiles = { Caucasus = "cau.mbtiles" }, stripMapMapsFolder = %r }' % (root + "/Tiles2"),
              files=["DCSCrew/Maps/cau.mbtiles", "Tiles2/cau.mbtiles"])
f = arg(e, "--mbtiles-force") or ""
check("the second maps folder comes before DCSCrew\\Maps", f.replace("\\", "/").endswith("/Tiles2/cau.mbtiles"))
e = strip_env('{ stripMapSpecialTiles = { Caucasus = "gone.mbtiles" } }')
check("page file missing: automatic (no --mbtiles-force)", request(e) and arg(e, "--mbtiles-force") is None)
check("... logged once", len(e.logs("(DCS Options > Special): gone.mbtiles not found")) == 1)
e.run("HANDLER.onMissionLoadEnd()"); e.frames(2); e.press("Ctrl+Shift+j"); e.frames(1); e.press("Ctrl+Shift+j"); e.frames(2)
check("... not again", len(e.logs("(DCS Options > Special): gone.mbtiles not found")) == 1)
e = strip_env('{ stripMapSpecialTiles = { Caucasus = "cau.mbtiles" }, stripMapMbtilesForced = { Caucasus = "D:\\\\Other\\\\mine.mbtiles" } }',
              files=["DCSCrew/Maps/cau.mbtiles"])
check("an in-game pick wins over the page", arg(e, "--mbtiles-force") == "D:\\Other\\mine.mbtiles")
e = strip_env('{ stripMapSpecialTiles = { Caucasus = "cau.mbtiles" }, stripMapMbtilesForced = { Caucasus = "*automatic*" } }',
              files=["DCSCrew/Maps/cau.mbtiles"])
check("in-game Automatic (*automatic*) wins over the page too", request(e) and arg(e, "--mbtiles-force") is None)
e = strip_env('{ stripMapSpecialTiles = { Syria = "cau.mbtiles" } }', files=["DCSCrew/Maps/cau.mbtiles"])
check("a page file for another map: not used here", request(e) and arg(e, "--mbtiles-force") is None)
done()
