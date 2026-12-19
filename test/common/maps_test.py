# DCSCrew v1.00 offline test: strip-map folders.
# Maps from Saved Games\DCS\DCSCrew\Maps, then the old MosquitoCrew\Maps and
# HueyCrew\Maps folders if they still exist (logged); per-aircraft kneeboard
# folder, speed and crew name from the profile. Common\StripMap\StripMap.lua is
# driven directly with a stand-in ctx; stand-ins only, not DCS.
import os, tempfile, lupa.lua51 as L
from env import check, done, tree

SM = os.path.join(tree.SRC, "Common", "StripMap", "StripMap.lua")
PROF = {"Mosquito": {"kneeboard": "MosquitoFBMkVI", "speed": 240, "routeResend": "7728", "divFlag": "7716", "crew": "Navigator"},
        "UH-1H": {"kneeboard": "UH-1H", "speed": 90, "routeResend": "8728", "divFlag": "8716", "crew": "Copilot"}}

def make(root, config=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    g = lua.globals()
    g.py_isdir = lambda p: os.path.isdir(p.replace("\\", "/"))
    g.py_isfile = lambda p: os.path.isfile(p.replace("\\", "/"))
    g.py_mkdir = lambda p: (os.makedirs(p.replace("\\", "/"), exist_ok=True), True)[1]
    g.WD = root + "\\"
    lua.execute(r'''
LOG = {}
PROFILE = {}
local lfs = {attributes=function(p, k) local m = py_isdir(p) and "directory" or (py_isfile(p) and "file" or nil)
               if not m then return nil end; if k then return m end; return {mode=m} end,
             mkdir=function(p) return py_mkdir(p) end, dir=function() return function() end end}
CONFIG = {stripMapMapsFolder = "", stripMapMbtiles = "", stripMapMbtilesByMap = {}}
function newMap(src)
  local make = assert(loadstring(src, "@StripMap.lua"))()
  SM = make({lfs=lfs, log=function(m) LOG[#LOG+1] = m end, now=function() return 0 end, config=CONFIG,
             saveConfig=function() end, writedir=WD, baseDir=WD .. "Mods\\Services\\DCSCrew\\Common\\",
             profile=function() return PROFILE end, getTheatre=function() return "Caucasus" end,
             setFlag=function() end, ownPos=function() return nil end})
end
function dirs() local _, _, d = SM.mbtilesArgs(); return d end
function args() return table.concat(SM.buildArgs(1), " ") end
''')
    for k, v in (config or {}).items(): lua.globals().CONFIG[k] = v
    lua.globals().newMap(open(SM, encoding="utf-8").read())
    return lua

def dirs(lua): return list(lua.eval("dirs()").values())
def logs(lua, s): return [l for l in lua.eval("LOG").values() if s in l]

root = tempfile.mkdtemp().replace("/", "\\")
real = root.replace("\\", "/")

print("== 1. Only DCSCrew\\Maps")
m = make(root)
d = dirs(m); print("    dirs:", d)
check("DCSCrew\\Maps searched", d == [root + "\\DCSCrew\\Maps"])
check("log: map folders DCSCrew\\Maps", logs(m, "strip map: map folders DCSCrew\\Maps") == ["strip map: map folders DCSCrew\\Maps"])

print("== 2. Old MosquitoCrew\\Maps still there")
os.makedirs(real + "/MosquitoCrew/Maps")
d = dirs(m); print("    dirs:", d)
check("DCSCrew\\Maps first, then MosquitoCrew\\Maps", d == [root + "\\DCSCrew\\Maps", root + "\\MosquitoCrew\\Maps"])
check("log names the old folder", logs(m, "strip map: map folders DCSCrew\\Maps + old MosquitoCrew\\Maps"))

print("== 3. Both old folders")
os.makedirs(real + "/HueyCrew/Maps")
d = dirs(m)
check("then HueyCrew\\Maps", d == [root + "\\DCSCrew\\Maps", root + "\\MosquitoCrew\\Maps", root + "\\HueyCrew\\Maps"])
check("log: + old MosquitoCrew\\Maps + HueyCrew\\Maps", logs(m, "map folders DCSCrew\\Maps + old MosquitoCrew\\Maps + HueyCrew\\Maps"))
n = len(m.eval("LOG"))
dirs(m)
check("logged only when the folders change", len(m.eval("LOG")) == n)

print("== 4. Only the old HueyCrew\\Maps, and stripMapMapsFolder")
os.rmdir(real + "/MosquitoCrew/Maps")
m2 = make(root, {"stripMapMapsFolder": "E:\\MyMaps\\"})
d = dirs(m2)
check("own folder first, DCSCrew\\Maps, HueyCrew\\Maps", d == ["E:\\MyMaps", root + "\\DCSCrew\\Maps", root + "\\HueyCrew\\Maps"])
check("log: + old HueyCrew\\Maps", logs(m2, "map folders DCSCrew\\Maps + old HueyCrew\\Maps"))

print("== 5. Per-aircraft kneeboard folder, speed (stripmap.py arguments)")
for key, p in PROF.items():
    for k, v in p.items(): m2.eval("PROFILE")[k] = v
    m2.execute("CONFIG.stripMapKneeboard = true")
    a = m2.eval("args()")
    check(f"{key}: --speed {p['speed']}", f"--speed {p['speed']}" in a)
    check(f"{key}: --kneeboard Kneeboard\\{p['kneeboard']}", f"--kneeboard {root}\\Kneeboard\\{p['kneeboard']}" in a)
    check(f"{key}: work folder DCSCrew\\StripMap", f"--out {root}\\DCSCrew\\StripMap" in a)
m2.execute("CONFIG.stripMapSpeed = 120")
check("stripMapSpeed setting wins over the profile's", "--speed 120" in m2.eval("args()"))

done()
