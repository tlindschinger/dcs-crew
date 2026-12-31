# Offline test for the v0.30 diversion strip map (Navigator v3.14 + hook v0.30 + StripMap.lua +
# stripmap.py --kind divert). Stand-ins only, not DCS: the stripmap_test.py set-up (mission harness,
# captured os.execute run here with python3, no map tiles = grey background), two made-up airfields,
# a straight-line lat/lon for coord.LOtoLL.
import os, re, csv
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "stripmap_test.py"), encoding="utf-8").read()
exec(compile(SRC[:SRC.index('print("== 1.')], "stripmap_test.py", "exec"))

mission.execute("""coord = {LOtoLL=function(p) return 42 + (p.x + 300000) / 111000, 42 + (p.z - 650000) / 82600, 0 end}
local function ab(id, name, x, z) return {getID=function() return id end, getName=function() return name end,
  getDesc=function() return {category=0} end, getRunways=function() return {{length=2400}} end,
  getPoint=function() return {x=x, y=50, z=z} end} end
coalition.getAirbases = function() return {ab(22, 'Kutaisi', -280464, 689813), ab(23, 'Senaki-Kolkhi', -281000, 648000)} end
PLAYER.getPoint = function() return {x=-270000, y=1500, z=740000} end""")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(4); SAVED_CONFIG.stripMapKneeboard = true")
work = root + "/DCSCrew/StripMap/"
def cmds(): return list(hook.eval("CMDS").values())
def msgs(): return list(mission.eval("MSG").values())
hook.execute("frames(2)")
check("route build started", len(cmds()) == 1)
r = run_captured(cmds()[0]); hook.execute("frames(2)")
check("route maps built", "state=ok" in open(work + "status.txt").read())
route_maps = sorted(f for f in os.listdir(work) if f.startswith("win_leg"))
MAIN = hook.eval("WINDOW"); MAIN.hot["Ctrl+Shift+v"](); W = hook.eval("WINDOW")

print("== 1. Divert menu has Strip Map; window has a Divert button")
nav = mission.eval("find(nil, 'Navigator')").id
div = mission.eval(f"find({nav}, 'Nearest')").id
items = [c.name for c in mission.eval(f"children({div})").values()]
print("    Divert:", items)
check("Nearest > Strip Map", "Strip Map" in items)
check("Divert button in the strip-map window", W.MapBox.BtnDivert is not None)

print("== 2. No active target: told to pick one, nothing sent")
mission.execute("MSG = {}"); mission.execute(f"find({div}, 'Strip Map').cmd()"); hook.execute("frames(3)")
check("message: select one first", any("No active waypoint or mark" in m for m in msgs()))
check("no diversion build", len(cmds()) == 1)

print("== 3. Picking a divert airfield builds the diversion map on its own")
sel = mission.eval(f"find({div}, 'Airfields')").id
mission.execute(f"find({sel}, 'Refresh List').cmd()")
kids = list(mission.eval(f"children({sel})").values())
ki = [i for i, c in enumerate(kids) if c.name.startswith("Kutaisi")][0] + 1
mission.execute(f"MSG = {{}}; children({sel})[{ki}].cmd()"); hook.execute("frames(3)")
print("    " + " | ".join(m for m in msgs() if "map" in m))
check("Navigator: Folding the map - FIX 10:00 to Kutaisi", any("Folding the map - FIX 10:00 to Kutaisi" in m for m in msgs()))
c = cmds()[-1]
print("    " + c)
check("second build, --kind divert, divert.csv", len(cmds()) == 2 and '--kind "divert"' in c and "divert.csv" in c)
check("no --kneeboard for the diversion (kneeboard on)", "--kneeboard" not in c)
rows = list(csv.DictReader(open(work + "divert.csv")))
check("divert.csv: FIX 10:00 at the aircraft, then Kutaisi", len(rows) == 2 and rows[0]["Name"] == "FIX 10:00"
      and rows[1]["Name"] == "Kutaisi" and abs(float(rows[0]["DCS_X"]) + 270000) < 1 and abs(float(rows[1]["DCS_X"]) + 280464) < 1)
check("ground speed for the leg (233 kt)", rows[1]["Speed_kts"] == "233")
check("window says folding", "Folding the map" in W.MapInfo.text)
r = run_captured(c); hook.execute("frames(3)")
st = open(work + "status.txt").read()
print("    status: " + st.replace("\n", " | ")[:300])
check("status ok, kind=divert, one leg", "state=ok" in st and "kind=divert" in st and st.count("\nleg=") == 1)
dfile = [f for f in os.listdir(work) if f.startswith("win_div_b")]
check("one win_div_b*.png", len(dfile) == 1)
check("route maps kept", sorted(f for f in os.listdir(work) if f.startswith("win_leg")) == route_maps)
check("no kneeboard diversion page", not any("div" in f.lower() for f in os.listdir(root + "/Kneeboard/MosquitoFBMkVI"))
      if os.path.isdir(root + "/Kneeboard/MosquitoFBMkVI") else True)
hook.execute("frames(3)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
pic = W.MapPic.skin.skinData.states.released[1].picture
check("window shows the diversion map, following", pic.file.endswith(dfile[0]) and "Diversion  FIX 10:00 > Kutaisi  (following)" in W.MapInfo.text)
leg = [l for l in st.splitlines() if l.startswith("leg=")][0].split("|")
check("leg labels without WP numbers", leg[3] == "FIX 10:00" and leg[5] == "Kutaisi")
from PIL import Image
im = Image.open(work + dfile[0]); check("picture 420x560", im.size == (420, 560))
im.save("/tmp/divert_map.png")

print("== 4. v1.27: Prev Leg / Next Leg leave the diversion (airfield, off the route) for the route legs")
L4 = len(hook.eval("LOG"))
def log4(t): return [l for l in list(hook.eval("LOG").values())[L4:] if t in l]
W.MapBox.BtnPrev.click(W.MapBox.BtnPrev)
k = re.search(r"Leg (\d+)/(\d+)", W.MapInfo.text)
check("Prev Leg: a route leg, the one nearest the aircraft (no route waypoint steered to yet)", k is not None
      and log4("Prev Leg: diversion map (diversion off the route, nearest leg)") and log4("DCT WP"))
W.MapBox.BtnNext.click(W.MapBox.BtnNext)
check("Next Leg: the next route leg, not the diversion map (not following)", not W.MapInfo.text.startswith("Diversion")
      and "following" not in W.MapInfo.text and ("Leg %d/" % min(int(k.group(1)) + 1, int(k.group(2)))) in W.MapInfo.text)
W.MapBox.BtnFollow.click(W.MapBox.BtnFollow)
check("Follow: diversion while still steering to Kutaisi", "Diversion" in W.MapInfo.text and "following" in W.MapInfo.text)

print("== 5. Divert button: flag 7716 -> Navigator -> new fold from where you are now")
mission.execute("PLAYER.getPoint = function() return {x=-275000, y=1500, z=720000} end; local g = timer.getAbsTime; timer.getAbsTime = function() return g() + 600 end")
W.MapBox.BtnDivert.click(W.MapBox.BtnDivert)
check("window: asking the Navigator", "Asking the Navigator" in W.MapInfo.text)
check("flag 7716 set", mission.eval("FLAGS['7716']") == 1)
mission.execute("MSG = {}"); hook.execute("frames(4)")
check("flag cleared", (mission.eval("FLAGS['7716']") or 0) == 0)
c = cmds()[-1]
check("third build, diversion", len(cmds()) == 3 and '--kind "divert"' in c)
rows = list(csv.DictReader(open(work + "divert.csv")))
print("    fix:", rows[0]["Name"])
check("new FIX time and position", rows[0]["Name"] != "FIX 10:00" and abs(float(rows[0]["DCS_X"]) + 275000) < 1)
r = run_captured(c); hook.execute("frames(3)")
check("old diversion picture removed, new one shown",
      [f for f in os.listdir(work) if f.startswith("win_div_b")] != dfile and "Diversion  " + rows[0]["Name"] in W.MapInfo.text)

print("== 6. Selecting a route waypoint: Follow goes back to the route legs")
# v1.12: with stripMapAuto on, a new waypoint gets its own diversion map
# (stripmap_test.py section 14); sections 6-7 check the manual behaviour, so it is off here
hook.execute("SAVED_CONFIG.stripMapAuto = false")
sw = mission.eval(f"find({nav}, 'DCT Waypoint')").id
wk = [c for c in mission.eval(f"children({sw})").values() if "index 3" in c.name]
wk[0].cmd(); hook.execute("frames(4)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("route leg shown (Follow)", W.MapInfo.text.startswith("Leg 2/5"))

print("== 7. Strip Map on a waypoint target; queued behind a running build")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
n = len(cmds())
check("route rebuild running", '--kind' not in cmds()[-1])
mission.execute(f"find({div}, 'Strip Map').cmd()"); hook.execute("frames(3)")
check("diversion waits for the route build", len(cmds()) == n)
r = run_captured(cmds()[-1]); hook.execute("frames(3)")
check("diversion starts after the route build", len(cmds()) == n + 1 and '--kind "divert"' in cmds()[-1])
rows = list(csv.DictReader(open(work + "divert.csv")))
print("    dest:", rows[1]["Name"])
check("destination = the selected waypoint", rows[1]["Name"].startswith("WP3"))

hook.execute("SAVED_CONFIG.stripMapAuto = nil")   # v1.12: back to the default (on)

print("== 8. Without the mod: auto build quiet, menu item explains")
mission.execute("trigger.action.setUserFlag('7725', 0); MSG = {}")
mission.execute(f"find({div}, 'Strip Map').cmd()")
check("needs the mod message", any("strip maps need the MosquitoCrew mod" in m for m in msgs()))

print("== 9. v0.31: an old StripMap helper (before 0.31) is running")
import importlib.util, importlib.machinery, threading, time
mission.execute("trigger.action.setUserFlag('7725', 1)")
r = run_captured(cmds()[-1]); hook.execute("frames(3)")          # finish the section 7 diversion build
hpath = root + "/Mods/Services/DCSCrew/Common/StripMap/StripMap helper.pyw"
spec = importlib.util.spec_from_file_location("helper", hpath, loader=importlib.machinery.SourceFileLoader("helper", hpath))
helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
alive = work + "helper_alive.txt"
open(alive, "w").write("4242 %d\n" % time.time())              # old heartbeat: no version
n = len(cmds())
W.MapBox.BtnDivert.click(W.MapBox.BtnDivert); hook.execute("frames(4)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("no Python started (helper alive)", len(cmds()) == n)
check("window: old helper, double-click to replace", "older copy" in W.MapInfo.text and "StripMap helper.pyw" in W.MapInfo.text)
req = open(work + "request.txt").read()
check("request written with --kind divert", "arg=--kind" in req and "arg=divert" in req)
hook.execute("frames(25)")
check("still waiting after 25 s (no Python fallback)", "older copy" in W.MapInfo.text and len(cmds()) == n)
# double-click: the new helper sees the old heartbeat, stops pid 4242, builds the waiting request
open(alive, "w").write("4242 %d\n" % time.time())
STOPPED = []
helper.stop_pid = lambda pid: STOPPED.append(pid) or True
_rr = helper.read_request
helper.read_request = lambda: (lambda b_a: (b_a[0], [linux(x) for x in b_a[1]] if b_a[1] else b_a[1]))(_rr())
threading.Thread(target=helper.main, daemon=True).start()
for _ in range(120):
    time.sleep(0.5); hook.execute("frames(1)")
    if "Diversion map ready" in W.MapInfo.text: break
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("old helper stopped", STOPPED == [4242])
check("new heartbeat has the version", open(alive).read().split()[2] == "v" + helper.HELPER_VERSION)
check("diversion map built by the new helper", "Diversion map ready" in W.MapInfo.text)
n = len(cmds()); b0 = open(work + "status.txt").read().split()[0]
W.MapBox.BtnDivert.click(W.MapBox.BtnDivert); hook.execute("frames(4)")
for _ in range(120):
    time.sleep(0.5); hook.execute("frames(1)")
    st = open(work + "status.txt").read()
    if st.split()[0] != b0 and "Diversion map ready" in W.MapInfo.text: break
check("next diversion map by the new helper, no Python started", open(work + "status.txt").read().split()[0] != b0 and "Diversion map ready" in W.MapInfo.text and len(cmds()) == n)
# a second double-click with the new one running: quits at once
helper.other_copy = lambda: (9999, helper.HELPER_VERSION)   # v1.25: the current version (0.32)
check("same-version copy running: second helper quits", helper.main() == 0)
helper.IDLE_QUIT_S = -1; helper.dcs_running = lambda: False
