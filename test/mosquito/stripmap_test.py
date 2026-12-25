# v1.12: section 14, automatic diversion map on a new nav target.
# Offline test for the v0.8 strip map (Navigator v2.9 + MosquitoCrew hook v0.8 +
# StripMap.lua + stripmap.py). Same stand-ins as crew_load_test.py: the
# mission is a Lua state running harness.lua, the hook reaches it only through
# net.dostring_in. os.execute is captured; the captured command is then run
# here with python3 (paths turned into Linux paths). Blank map tiles.
import os, re, shlex, shutil, subprocess, sys, tempfile, csv

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "crew_load_test.py"), encoding="utf-8").read()
src = src[:src.index("LENGTHS = {")]
# widgets keep the skin they are given (the picture is set through the skin)
src = src.replace('for _, f in ipairs{"setSkin","setHasCursor","addPositionCallback","setPosition"}',
                  'for _, f in ipairs{"setHasCursor","addPositionCallback","setPosition"}')
src = src.replace('function w:getSkin() return "default" end',
                  'function w:getSkin() return self.skin or {skinData={states={released={{}}}}} end\n'
                  '  function w:setSkin(s) self.skin = s end')
src = src.replace('package.preload["Skin"] = function() return {windowSkinChatMin=function() return "hidden" end} end',
                  'package.preload["Skin"] = function() return {windowSkinChatMin=function() return "hidden" end,\n'
                  '  getPicture=function(f) return {file=f, via="Skin.getPicture"} end} end\n'
                  'package.preload["SkinUtils"] = function() return {setStaticPicture=function(f, skin)\n'
                  '  if SKINUTILS_FAIL then error("no such function") end\n'
                  '  skin.skinData.states.released[1].picture = {file=f, via="SkinUtils"}; return skin end} end')
src = src.replace('local lfs = {writedir=function() return WD end,',
                  'local lfs = {writedir=function() return WD end, mkdir=function(p) return py_mkdir(p) end,')
src = src.replace('attributes=function(p, k) local m =',
                  'attributes=function(p, k) if k == "modification" then return py_mtime(p) end; local m =')
src = src.replace('g.py_dostring_in = dostring_in',
                  'g.py_dostring_in = dostring_in\n    g.py_mkdir = lambda p: os.makedirs(p.replace("\\\\", "/"), exist_ok=True) or True')
src = src.replace('g.py_dostring_in = dostring_in',
                  'g.py_dostring_in = dostring_in\n    g.py_mtime = lambda p: (lambda q: os.path.getmtime(q) if os.path.isfile(q) else None)(p.replace(chr(92), "/"))')
exec(compile(src, "crew_load_test.py", "exec"))

SAMPLE = os.path.expanduser("~/.perplexity/attachments/acbc11ac4737480cbad64711d1a6fe45/waypoint_export.csv")
if not os.path.isfile(SAMPLE):                     # v0.30: made-up Caucasus route kept with the tests
    SAMPLE = os.path.join(HERE, "data", "waypoint_export.csv")
rows = [r for r in csv.DictReader(open(SAMPLE)) if r["GroupName"] == "Aerial-4"]
NAMES = ["Takeoff", "IP", "Target", "", "Home", "Land"]
route_lua = "{" + ",".join(
    "{x=%s,y=%s,alt=1500,speed=%s,name=%r}" % (r["DCS_X"], r["DCS_Z"], 0 if i == 0 else 133.8, NAMES[i])
    for i, r in enumerate(rows)) + "}"
ll_lua = "{" + ",".join("[%d]={%s,%s}" % (round(float(r["DCS_X"])), r["Latitude"], r["Longitude"]) for r in rows) + "}"

def linux(p):
    return p.replace("\\", "/")

def run_captured(cmd, python="python3", env=None):
    """Run the hook's 'start "" /MIN <py> <script> args' with python3 here."""
    parts = shlex.split(cmd.replace("\\", "/"))
    assert parts[:3] == ["start", "", "/MIN"], parts[:3]
    args = [python] + [linux(p) for p in parts[4:] if not p.startswith("2>")]
    return subprocess.run(args, env=env, capture_output=True, text=True, timeout=300)

root = make_root({})
with open(root + "/Mods/Services/DCSCrew/Common/mist_4_5_127.lua", "a") as f:   # the stand-in MIST the mod loads
    f.write("\nmist.getGroupRoute = function() return " + route_lua + " end\n")
hook, mission = setup(root)
mission.execute("env.mission = {theatre = 'Caucasus'}")   # what DCS gives mission scripts
mission.execute("local LL = " + ll_lua + "\ncoord = {LOtoLL=function(p) local v = LL[math.floor(p.x + 0.5)] or {0, 0}; return v[1], v[2], 0 end}")
hook.execute("""CMDS = {}
os.execute = function(c) CMDS[#CMDS + 1] = c; return 0 end
OWN = nil
Export.LoGetSelfData = function() return OWN and {Position = OWN} end""")
# magvar stand-in (DCS's module gives radians, east +): 6.5 deg E, records init
hook.execute("""MAGINIT = nil
package.preload["magvar"] = function() return {init=function(mo, y) MAGINIT = {mo, y} end,
  get_mag_decl=function(lat, lon) return math.rad(6.5) end} end
local gcm = DCS.getCurrentMission
DCS.getCurrentMission = function() local m = gcm and gcm() or {}; m.mission = m.mission or {}
  m.mission.date = {Year=1944, Month=6, Day=6}; return m end""")

print("== 1. Route reaches the mod and is written as CSV")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(4)")
MAIN = hook.eval("WINDOW")
work = root + "/DCSCrew/StripMap/"
check("route.csv written", os.path.isfile(work + "route.csv"))
got = list(csv.DictReader(open(work + "route.csv")))
check("6 waypoints, group Mossie", len(got) == 6 and got[0]["GroupName"] == "Mossie")
check("lat/lon from coord.LOtoLL", abs(float(got[2]["Latitude"]) - 42.194489) < 1e-5)
check("names and planned speed (133.8 m/s = 260 kt)", got[2]["Name"] == "Target" and got[1]["Speed_kts"] == "260")

print("== 2. Build started in the background with pyw")
hook.execute("frames(2)")
cmds = list(hook.eval("CMDS").values())
print("    " + (cmds[0] if cmds else "(none)"))
check("one build command", len(cmds) == 1)
check("start /MIN (no /B) pyw stripmap.py", cmds and cmds[0].startswith('start "" /MIN "pyw" "') and "StripMap\\stripmap.py" in cmds[0] and " /B " not in cmds[0])
check("map name from the Navigator: --theatre Caucasus", cmds and '--theatre "Caucasus"' in cmds[0])
check("no --kneeboard by default", cmds and "--kneeboard" not in cmds[0])

print("== 3. Map window before the maps exist shows the test picture")
MAIN.hot["Ctrl+Shift+j"]()
W = hook.eval("WINDOW")
pic = W.MapPic.skin.skinData.states.released[1].picture
check("test_pattern.png via SkinUtils (method 1)", pic.file.endswith("StripMap\\test_pattern.png") and pic.via == "SkinUtils")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("info says building", "Building maps" in W.MapInfo.text)

print("== 4. Python builds the maps; the window shows the leg being flown")
r = run_captured(cmds[0])
check("stripmap.py exit 0", r.returncode == 0)
st = open(work + "status.txt").read()
check("status ok, 5 legs", "state=ok" in st and st.count("\nleg=") == 5)
bid = re.search(r"build=(\d+)", st).group(1)
import math
def brg(a, b):
    la1, lo1, la2, lo2 = map(math.radians, (float(a["Latitude"]), float(a["Longitude"]), float(b["Latitude"]), float(b["Longitude"])))
    y = math.sin(lo2 - lo1) * math.cos(la2)
    x = math.cos(la1) * math.sin(la2) - math.sin(la1) * math.cos(la2) * math.cos(lo2 - lo1)
    return math.degrees(math.atan2(y, x)) % 360
check("MagVar column 6.50 from DCS magvar", all(r.get("MagVar") == "6.50" for r in got))
check("magvar initialised for mission month 6/1944", list(hook.eval("MAGINIT").values()) == [6, 1944])
legs = [l.split("=", 1)[1].split("|") for l in st.splitlines() if l.startswith("leg=")]
tr = [round((brg(got[i], got[i + 1]) - 6.5) % 360) % 360 for i in range(5)]
check("leg tracks magnetic (true - 6.5)", [int(L[6]) % 360 for L in legs] == tr)
print("    magnetic tracks", tr)
x = (float(rows[2]["DCS_X"]) + float(rows[3]["DCS_X"])) / 2
z = (float(rows[2]["DCS_Z"]) + float(rows[3]["DCS_Z"])) / 2
hook.execute("OWN = {x=%f, y=1500, z=%f}; frames(3)" % (x, z))
pic = W.MapPic.skin.skinData.states.released[1].picture
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("nearest leg = 3 (WP3 Target > WP4)", pic.file.endswith("win_leg3_b%s.png" % bid) and "Leg 3/5" in W.MapInfo.text)
check("picture file exists", os.path.isfile(linux(pic.file)))

print("== 5. Select Waypoint in the Navigator: window follows that leg")
nav = mission.eval("find(nil, 'Navigator')").id
sel = mission.eval(f"find({nav}, 'DCT Waypoint')").id
mission.eval(f"find({sel}, 'Home (index 5)')").cmd()
hook.execute("frames(4)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("leg 4 (WP4 > WP5 Home)", "Leg 4/5" in W.MapInfo.text and "WP5 Home" in W.MapInfo.text)
check("no rebuild for a waypoint change", len(hook.eval("CMDS")) == 1)

print("== 6. v1.27: Prev Leg / Next Leg: the leg page and the Navigator's DCT Waypoint (no diversion map)")
def hlog(): return list(hook.eval("LOG").values())
L6 = len(hlog())
def log6(t): return [l for l in hlog()[L6:] if t in l]
check("buttons read Prev Leg / Next Leg", W.MapBox.BtnPrev.text == "Prev Leg" and W.MapBox.BtnNext.text == "Next Leg")
W.MapBox.BtnNext.click(W.MapBox.BtnNext)
check("Next Leg: leg 5, not following", "Leg 5/5" in W.MapInfo.text and "following" not in W.MapInfo.text)
check("Next Leg sends the Navigator's DCT Waypoint > Land (index 6)", log6("DCT Waypoint > Land (index 6) (menu command"))
hook.execute("frames(4)")
check("Navigator steers to WP6 Land", any("Land" in str(m) for m in (mission.eval("MSG") or {}).values()) or log6("new target WP6:6 from Prev / Next Leg"))
check("its target change: no diversion map, leg 5 followed", log6("new target WP6:6 from Prev / Next Leg") and not log6("diversion map requested")
      and "Leg 5/5" in W.MapInfo.text and "following" in W.MapInfo.text)
W.MapBox.BtnNext.click(W.MapBox.BtnNext)
check("Next Leg at the last leg: stays, WP6 already the target (nothing sent)", "Leg 5/5" in W.MapInfo.text and log6("WP6 already the Navigator's target")
      and len(log6("(menu command")) == 1)
W.MapBox.BtnPrev.click(W.MapBox.BtnPrev)
check("Prev Leg: leg 4, DCT Waypoint > Home (index 5)", "Leg 4/5" in W.MapInfo.text and log6("DCT Waypoint > Home (index 5)"))
W.MapBox.BtnPrev.click(W.MapBox.BtnPrev); W.MapBox.BtnPrev.click(W.MapBox.BtnPrev); W.MapBox.BtnPrev.click(W.MapBox.BtnPrev); W.MapBox.BtnPrev.click(W.MapBox.BtnPrev)
check("Prev Leg stops at leg 1 (WP2 IP sent)", "Leg 1/5" in W.MapInfo.text and log6("DCT Waypoint > IP (index 2)"))
hook.execute("frames(8)")
check("fast clicks: still no diversion map", not log6("diversion map requested"))
check("Navigator ends on WP2: leg 1 followed", "Leg 1/5" in W.MapInfo.text and "following" in W.MapInfo.text)
W.MapBox.BtnNext.click(W.MapBox.BtnNext); W.MapBox.BtnNext.click(W.MapBox.BtnNext); W.MapBox.BtnNext.click(W.MapBox.BtnNext)
hook.execute("frames(4)")
# v1.45 (Toni, 20 Dec): the crew's answer already turned Follow on - the button says so; it toggles
check("v1.45 after the crew's answer the button reads 'Following'", W.MapBox.BtnFollow.text == "Following")
W.MapBox.BtnFollow.click(W.MapBox.BtnFollow)
check("v1.45 Follow clicked while following: off, the button reads 'Follow'", W.MapBox.BtnFollow.text == "Follow"
      and "following" not in W.MapInfo.text)
W.MapBox.BtnFollow.click(W.MapBox.BtnFollow)
check("v1.45 clicked again: 'Following'", W.MapBox.BtnFollow.text == "Following")
check("Next Leg x3 then Follow: leg 4 (WP5 Home is the target)", "Leg 4/5" in W.MapInfo.text and "following" in W.MapInfo.text
      and not log6("diversion map requested"))

# v1.44 (Toni, 20 Dec): flying past the target waypoint turns the page (the crew's DCT choice stays WP5)
def _at(i, f):
    return (float(rows[i]["DCS_X"]) + f * (float(rows[i + 1]["DCS_X"]) - float(rows[i]["DCS_X"])),
            float(rows[i]["DCS_Z"]) + f * (float(rows[i + 1]["DCS_Z"]) - float(rows[i]["DCS_Z"])))
hook.execute("OWN = {x=%f, y=1500, z=%f}; frames(3)" % _at(3, 0.8))
check("v1.44 80% along leg 4 (to the target WP5): still leg 4", "Leg 4/5" in W.MapInfo.text and "following" in W.MapInfo.text)
hook.execute("OWN = {x=%f, y=1500, z=%f}; frames(3)" % _at(4, 0.2))
check("v1.44 past WP5, 20% along leg 5: the page turns to leg 5 by itself, still following",
      "Leg 5/5" in W.MapInfo.text and "following" in W.MapInfo.text and log6("past the end of leg 4 - following leg 5"))
check("v1.45 ... and WP6 is sent as the crew's DCT Waypoint (steering cues follow the page)", log6("Follow: ") and log6("DCT WP6 sent")
      and "Leg 5/5" in W.MapInfo.text)
hook.execute("OWN = {x=%f, y=1500, z=%f}; frames(3)" % (x, z))
W.MapBox.BtnPrev.click(W.MapBox.BtnPrev); hook.execute("frames(4)")
if W.MapBox.BtnFollow.text == "Follow": W.MapBox.BtnFollow.click(W.MapBox.BtnFollow)
hook.execute("frames(3)")
check("v1.44 a new target (Prev Leg -> WP5) starts again from its leg", "Leg 4/5" in W.MapInfo.text and "following" in W.MapInfo.text)

print("== 7. Options > Picture method cycles the picture methods and saves the choice (v1.20: the map redraws on Back)")
def method_via_options():
    W.MapBox.BtnOptions.click(W.MapBox.BtnOptions)
    W.OptBox.BtnMethod.click(W.OptBox.BtnMethod)
    note = W.OptBox.OptInfo.text
    W.MapBox.BtnOptions.click(W.MapBox.BtnOptions)          # Back
    return note
seen, notes = [], []
for _ in range(4):
    notes.append(method_via_options())
    st1 = W.MapPic.skin.skinData.states.released[1]
    seen.append((hook.eval("SAVED_CONFIG.stripMapPicMethod"),
                 (st1.picture.via or "table") if st1.picture else ("bkg" if st1.bkg and st1.bkg.file else None)))
print("    ", seen)
check("methods 2,3,4,1", [s[0] for s in seen] == [2, 3, 4, 1])
check("after Back: 2 Skin.getPicture, 3 picture table, 4 background file", [s[1] for s in seen] == ["Skin.getPicture", "table", "bkg", "SkinUtils"])
check("Options info asks if the picture is visible", all("is the picture visible" in n for n in notes))
check("Back shows the map again", W.MapPic.visible and not W.OptBox.visible and W.MapBox.BtnOptions.text == "Options")
hook.execute("SKINUTILS_FAIL = true")
for _ in range(4): method_via_options()   # back to 1
hook.execute("frames(1)")
check("after Back: a method that errors is logged", any("picture method 1 (SkinUtils.setStaticPicture) failed" in l for l in hook.eval("LOG").values()))
hook.execute("SKINUTILS_FAIL = false; SAVED_CONFIG.stripMapPicMethod = 0")

print("== 8. Route change in flight: rebuilt, new file names, old ones deleted")
mission.execute("local r = mist.getGroupRoute(); mist.getGroupRoute = function() local t = {}; for i = 1, 4 do t[i] = r[i] end; return t end")
hook.execute("frames(5)")
cmds = list(hook.eval("CMDS").values())
check("second build started", len(cmds) == 2)
r = run_captured(cmds[1]); hook.execute("frames(2)")
st = open(work + "status.txt").read(); bid2 = re.search(r"build=(\d+)", st).group(1)
files = sorted(f for f in os.listdir(work) if f.endswith(".png"))
print("    ", files)
check("3 legs, only the new build's files", bid2 != bid and files == ["win_leg%d_b%s.png" % (i, bid2) for i in (1, 2, 3)])
check("window shows the new build", "_b%s.png" % bid2 in W.MapPic.skin.skinData.states.released[1].picture.file)

print("== 9. Pillow missing: clear message in the window")
nopil = tempfile.mkdtemp(); os.makedirs(nopil + "/PIL")
open(nopil + "/PIL/__init__.py", "w").write("raise ImportError('No module named PIL')\n")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
cmds = list(hook.eval("CMDS").values())
env = dict(os.environ, PYTHONPATH=nopil)
r = run_captured(cmds[-1], env=env); hook.execute("frames(2)")
cmds = list(hook.eval("CMDS").values())
check("Pillow missing: another Python is tried (pythonw)", cmds[-1].startswith('start "" /MIN "pythonw"'))
hook.execute("frames(21)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("'py -m pip install pillow' shown", "py -m pip install pillow" in W.MapInfo.text)
check("old maps still shown", "win_leg" in W.MapPic.skin.skinData.states.released[1].picture.file)

print("== 10. Python not installed: pyw, then pythonw, then a message")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
hook.execute("frames(21)")
cmds = list(hook.eval("CMDS").values())
check("retried with pythonw", cmds[-1].startswith('start "" /MIN "pythonw"'))
hook.execute("frames(21)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("'Python didn't start' message names both", "Python didn't start (pyw: no answer in 20 s; pythonw: no answer in 20 s)" in W.MapInfo.text)

print("== 10b. pythonw.exe found in the install folders; Windows error and missing Pillow move on")
la = root + "/LocalApp"
for d in ("Programs/Python/Launcher", "Programs/Python/Python311", "Programs/Python/Python313", "Python/pythoncore-3.14-64"):
    os.makedirs(la + "/" + d, exist_ok=True)
for f in ("Programs/Python/Launcher/pyw.exe", "Programs/Python/Python311/pythonw.exe",
          "Programs/Python/Python313/pythonw.exe", "Python/pythoncore-3.14-64/pythonw.exe"):
    open(la + "/" + f, "w").close()
hook.execute("REAL_GETENV = os.getenv; os.getenv = function(n) if n == 'LOCALAPPDATA' then return [[%s]] end end" % la)
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
cmds = list(hook.eval("CMDS").values())
first = cmds[-1]
check("1st: the launcher by full path", first.startswith('start "" /MIN "%s\\Programs\\Python\\Launcher\\pyw.exe"' % la))
check("stderr kept in launch_<build>_1.txt", re.search(r'2>"[^"]*launch_\d+_1\.txt"$', first) is not None)
errf = linux(re.search(r'2>"([^"]*)"$', first).group(1))
open(errf, "w").write("The system cannot find the file C:\\...\\pyw.exe.\n")
hook.execute("frames(3.5)")                     # v1.27: > 2 s plus one 1 s poll, whatever the poll phase
cmds = list(hook.eval("CMDS").values())
check("Windows error: next one after ~2 s, newest Python first (3.14 install manager)",
      len(cmds) and "pythoncore-3.14-64\\pythonw.exe" in cmds[-1])
r = run_captured(cmds[-1], env=dict(os.environ, PYTHONPATH=nopil)); hook.execute("frames(2)")
cmds = list(hook.eval("CMDS").values())
check("Pillow missing in that one: tries Python313 next", "Python313\\pythonw.exe" in cmds[-1])
r = run_captured(cmds[-1]); hook.execute("frames(2)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("built with Python313", "Maps ready" in W.MapInfo.text)
log = open(root + "/Logs/DCSCrew.log").read() if os.path.isfile(root + "/Logs/DCSCrew.log") else ""
check("log lists the Pythons tried", "Python to try:" in log and "Windows: The system cannot find the file" in log)
hook.execute("os.getenv = REAL_GETENV")

print("== 10c. DCS doesn't start programs: io.popen, then the StripMap helper builds the maps")
hook.execute("""REAL_EXECUTE = os.execute; REAL_POPEN = io.popen; POPENS = {}
os.execute = function(c) CMDS[#CMDS + 1] = c end          -- like Toni's DCS: returns nothing, runs nothing
io.popen = function(c) POPENS[#POPENS + 1] = c; return {close = function() end} end""")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
req = open(work + "request.txt").read()
check("request.txt written with the build", req.startswith("build=") and "arg=--csv" in req and req.endswith("end\n"))
hook.execute("frames(3)")
check("os.execute did nothing: io.popen tried", len(list(hook.eval("POPENS").values())) == 1)
hook.execute("frames(3)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("window asks for the helper (v1.36: 'Strip map helper isn't running - double-click ...')", "Strip map helper isn't running - double-click StripMap helper.pyw (" in W.MapInfo.text)
n_before = len(list(hook.eval("CMDS").values()))
hook.execute("frames(25)")
check("no more attempts while waiting", len(list(hook.eval("CMDS").values())) == n_before)
import importlib.util, importlib.machinery, threading
spec = importlib.util.spec_from_file_location("helper", root + "/Mods/Services/DCSCrew/Common/StripMap/StripMap helper.pyw",
                                              loader=importlib.machinery.SourceFileLoader("helper", root + "/Mods/Services/DCSCrew/Common/StripMap/StripMap helper.pyw"))
helper = importlib.util.module_from_spec(spec); spec.loader.exec_module(helper)
check("helper finds the work folder from its own place", os.path.samefile(helper.WORK, work))
_rr = helper.read_request
helper.read_request = lambda: (lambda b_a: (b_a[0], [linux(x) for x in b_a[1]] if b_a[1] else b_a[1]))(_rr())
threading.Thread(target=helper.main, daemon=True).start()
import time as _t
for _ in range(120):
    _t.sleep(0.5)
    if "Maps ready" in hook.eval("(function() frames(1); return WINDOW.MapInfo.text end)()"): break
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("helper built the waiting request", "Maps ready" in W.MapInfo.text)
check("helper_alive.txt fresh", os.path.isfile(work + "helper_alive.txt"))
n_before = len(list(hook.eval("CMDS").values()))
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
check("helper running: no os.execute for the next build", len(list(hook.eval("CMDS").values())) == n_before)
for _ in range(120):
    _t.sleep(0.5)
    if "Maps ready" in hook.eval("(function() frames(1); return WINDOW.MapInfo.text end)()"): break
check("next build done by the helper", "Maps ready" in W.MapInfo.text and "helper" in open(work + "helper_log.txt").read())
helper.IDLE_QUIT_S = -1; helper.dcs_running = lambda: False
_t.sleep(1.5)
hook.execute("os.execute = REAL_EXECUTE; io.popen = REAL_POPEN")
for f in os.listdir(work):
    if f == "helper_alive.txt": os.remove(work + f)

print("== 11. Options: kneeboard pages and map tiles path")
hook.execute(r"SAVED_CONFIG.stripMapKneeboard = true; SAVED_CONFIG.stripMapMbtiles = [[E:\Maps\caucasus.mbtiles]]")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
c = list(hook.eval("CMDS").values())[-1]
check("--kneeboard Kneeboard\\MosquitoFBMkVI", '--kneeboard "' in c and ('Kneeboard\\MosquitoFBMkVI" 2>' in c))
check("--mbtiles path", '--mbtiles "E:\\Maps\\caucasus.mbtiles"' in c)
r = run_captured(c); hook.execute("frames(2)")
kb = root + "/Kneeboard/MosquitoFBMkVI"
check("3 kneeboard pages 1200x1600", sorted(os.listdir(kb)) == ["StripMap_leg%d.png" % i for i in (1, 2, 3)])
from PIL import Image
check("page size", Image.open(kb + "/StripMap_leg1.png").size == (1200, 1600))
check("missing .mbtiles: grey background note", "no map tiles" in W.MapInfo.text)

print("== 11b. Map detected, tile file picked from the Maps folder")
import sqlite3, math as _m
def make_mbtiles(path, bounds=None, tiles_at=(), zoom=10):
    c = sqlite3.connect(path)
    c.execute("CREATE TABLE metadata (name text, value text)")
    c.execute("CREATE TABLE tiles (zoom_level int, tile_column int, tile_row int, tile_data blob)")
    c.execute("INSERT INTO metadata VALUES ('maxzoom', ?)", (str(zoom),))
    if bounds: c.execute("INSERT INTO metadata VALUES ('bounds', ?)", (bounds,))
    for lat, lon in tiles_at:
        n = 2 ** zoom; x = int((lon + 180) / 360 * n); la = _m.radians(lat)
        y = int((1 - _m.log(_m.tan(la) + 1 / _m.cos(la)) / _m.pi) / 2 * n)
        c.execute("INSERT INTO tiles VALUES (?,?,?,?)", (zoom, x, n - 1 - y, b""))
    c.commit(); c.close()
maps = root + "/DCSCrew/Maps"
check("Maps folder created by the mod", os.path.isdir(maps))
make_mbtiles(maps + "/caucasus_z10.mbtiles", "36.0,40.0,47.0,46.0")
make_mbtiles(maps + "/syria_z12.mbtiles", "32.0,31.0,39.0,38.0", zoom=12)
hook.execute("SAVED_CONFIG.stripMapKneeboard = false; SAVED_CONFIG.stripMapMbtiles = ''")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
c = list(hook.eval("CMDS").values())[-1]
print("    " + c)
check("--theatre Caucasus", '--theatre "Caucasus"' in c)
check("--mbtiles-dir Saved Games DCSCrew\\Maps", '--mbtiles-dir "' in c and 'DCSCrew\\Maps"' in c)
r = run_captured(c); hook.execute("frames(2)")
st = open(work + "status.txt").read()
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("caucasus file chosen", "tiles=" in st and "caucasus_z10.mbtiles" in st and "caucasus_z10.mbtiles" in W.MapInfo.text)

# file name doesn't matter: a file without bounds is found by its tiles
other = tempfile.mkdtemp()
shutil.move(maps + "/caucasus_z10.mbtiles", other + "/caucasus_z10.mbtiles")
pts = [(float(x["Latitude"]), float(x["Longitude"])) for x in csv.DictReader(open(work + "route.csv"))]
make_mbtiles(other + "/my_tiles_z13.mbtiles", None, tiles_at=pts, zoom=13)
hook.execute("SAVED_CONFIG.stripMapMapsFolder = [[%s]]" % other)
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
c = list(hook.eval("CMDS").values())[-1]
r = run_captured(c); hook.execute("frames(2)")
check("misnamed file without bounds found by its tiles", "my_tiles_z13.mbtiles" in open(work + "status.txt").read())

# per-map choice in the config wins a tie
os.remove(other + "/my_tiles_z13.mbtiles")
hook.execute("SAVED_CONFIG.stripMapMapsFolder = ''; SAVED_CONFIG.stripMapMbtilesByMap = {caucasus = [[%s/caucasus_z10.mbtiles]]}" % other)
make_mbtiles(maps + "/caucasus_z14.mbtiles", "36.0,40.0,47.0,46.0", zoom=14)
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
c = list(hook.eval("CMDS").values())[-1]
check("stripMapMbtilesByMap (any case) passed as --mbtiles", ('--mbtiles "%s/caucasus_z10.mbtiles"' % other) in c)
r = run_captured(c); hook.execute("frames(2)")
check("configured file used over the z14 one", (other + "/caucasus_z10.mbtiles") in open(work + "status.txt").read())

# nothing covers the route: grey background, says why
hook.execute("SAVED_CONFIG.stripMapMbtilesByMap = {}")
os.remove(maps + "/caucasus_z14.mbtiles")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
r = run_captured(list(hook.eval("CMDS").values())[-1]); hook.execute("frames(2)")
print("    info: " + W.MapInfo.text.replace("\n", " | "))
check("only syria file: grey, 'none of 1 .mbtiles files cover this route'",
      "none of 1 .mbtiles files cover this route" in W.MapInfo.text)
shutil.rmtree(other)

print("== 12. Hotkeys: third box in Settings, Map button, Close")
MAIN.Box.BtnSettings.click(MAIN.Box.BtnSettings)
check("box shows Ctrl+Shift+j", MAIN.SetBox.EditHk3.text == "Ctrl+Shift+j")
MAIN.SetBox.EditHk3.text = "Ctrl+Shift+n"; MAIN.SetBox.BtnApply.click(MAIN.SetBox.BtnApply)
check("duplicate refused", "must be different" in MAIN.SetBox.SetInfo.text)
MAIN.SetBox.EditHk3.text = "Ctrl+Alt+k"; MAIN.SetBox.BtnApply.click(MAIN.SetBox.BtnApply)
check("new key saved", hook.eval("SAVED_CONFIG.stripMapHotkey") == "Ctrl+Alt+k" and "strip map Ctrl+Alt+k" in MAIN.SetBox.SetInfo.text)
check("Map window open before", not hook.eval("WINDOW.MapPic.visible") is False)
MAIN.hot["Ctrl+Alt+k"]()
check("new hotkey hides the map window", W.skin == "hidden" and W.MapPic.visible is False)
MAIN.hot["Ctrl+Shift+j"]()
check("old hotkey does nothing now", W.skin == "hidden")
MAIN.Box.BtnMap.click(MAIN.Box.BtnMap)
check("Map button shows it", W.MapPic.visible is True)
W.MapBox.BtnClose.click(W.MapBox.BtnClose)
check("Close hides it", W.skin == "hidden")

print("== 13. Mission end hides the window and forgets the route")
MAIN.Box.BtnMap.click(MAIN.Box.BtnMap)
hook.execute("HANDLER.onSimulationStop(); HANDLER.onMissionLoadEnd()")
check("hidden after mission end", W.skin == "hidden")
W.MapBox.BtnRebuild.click(W.MapBox.BtnRebuild)
check("Rebuild without a route asks the Navigator (flag 7728)", mission.eval("FLAGS['7728']") == 1)


print("== 14. v1.01: no helper_alive.txt and DCS's lfs gives nothing back for a missing file")
# DCS's lfs.attributes(missing, "modification") returns no value at all, so
# tonumber() raised "value expected" and the build stuck at "waits for the running build".
hook.execute("local l = require('lfs'); local a = l.attributes; "
             "l.attributes = function(p, k) local r = a(p, k); if r == nil then return end; return r end")
if os.path.exists(work + "helper_alive.txt"): os.remove(work + "helper_alive.txt")
n0 = len(list(hook.eval("CMDS").values())); L0 = len(list(hook.eval("LOG").values()))
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(6)")
new = list(hook.eval("LOG").values())[L0:]
bad = [l for l in new if "tonumber" in l or "strip map error" in l or "decode error" in l]
print("    " + " | ".join(l for l in new if "strip map" in l)[:400])
check("no tonumber / strip map error", not bad)
check("build went on to start Python", len(list(hook.eval("CMDS").values())) > n0)


print("== 14. v1.12: new nav target -> diversion map built by itself (stripMapAuto)")
hook.execute("frames(4)")                       # route back after the mission restart (first target only remembered)
L0, M0 = len(hook.eval("LOG")), len(mission.eval("MSG") or {})
def newlog(s): return [l for l in list(hook.eval("LOG").values())[L0:] if s in l]
nav = mission.eval("find(nil, 'Navigator')").id
sel = mission.eval(f"find({nav}, 'DCT Waypoint')").id
mission.eval(f"find({sel}, 'Target (index 3)')").cmd()
for _ in range(40):                             # route resent within 2 s, request 1.5 s later, then the answer
    hook.execute("frames(0.2)")
    if newlog("diversion strip map:"): break
check("DCT Waypoint 3: diversion map requested (flag 7716 = 2)", newlog("strip map: new target WP3:3") and newlog("(auto, flag 7716 = 2)"))
check("the Navigator answered with the diversion route to WP3", newlog("diversion strip map:") and "WP3 Target" in newlog("diversion strip map:")[0])
check("no 'Folding the map' message (quiet)", not [m for m in list((mission.eval("MSG") or {}).values())[M0:] if "Folding the map" in str(m)])
check("map window not opened", W.skin == "hidden")
check("divert build waits for the running route build (queued)", newlog("divert build waits for the running route build"))
mission.eval(f"find({sel}, 'IP (index 2)')").cmd()
hook.execute("frames(1)")
check("second pick within 5 s: no request yet", len(newlog("diversion map requested (auto")) == 1)
hook.execute("frames(7)")
check("after 5 s: one request for WP2", len(newlog("diversion map requested (auto")) == 2 and newlog("new target WP2:2"))
C1 = len(hook.eval("CMDS"))
check("still one divert build queued, the route build still running", len(newlog("divert build waits")) == 2
      and "--kind" not in list(hook.eval("CMDS").values())[-1])
r = run_captured(list(hook.eval("CMDS").values())[-1]); hook.execute("frames(2)")
cmds = list(hook.eval("CMDS").values())
check("queued divert build started after the route build", len(cmds) == C1 + 1 and "--kind divert" in cmds[-1].replace('"', ''))
check("divert.csv: own position > WP2 IP", "IP" in open(work + "divert.csv").read())
r = run_captured(cmds[-1]); hook.execute("frames(2)")
check("map ready, window still hidden", W.skin == "hidden" and "state=ok" in open(work + "status.txt").read())
MAIN.Box.BtnMap.click(MAIN.Box.BtnMap)
pic = W.MapPic.skin.skinData.states.released[1].picture
check("opened: shows the diversion map", W.MapPic.visible is True and "win_div_b" in pic.file)
old = pic.file
mission.eval(f"find({sel}, 'Home (index 5)')").cmd()
hook.execute("frames(8)")
cmds = list(hook.eval("CMDS").values())
check("window open: new request and build for WP5", newlog("new target WP5:5") and len(cmds) == C1 + 2)
r = run_captured(cmds[-1]); hook.execute("frames(2)")
pic = W.MapPic.skin.skinData.states.released[1].picture
check("updated in place (new diversion picture, window open)", W.MapPic.visible is True and "win_div_b" in pic.file and pic.file != old)
n = len(newlog("diversion map requested (auto"))
hook.execute("SAVED_CONFIG.stripMapAuto = false")
mission.eval(f"find({sel}, 'IP (index 2)')").cmd()
hook.execute("frames(8)")
check("stripMapAuto = false: no request", n == 3 and len(newlog("diversion map requested (auto")) == n)
hook.execute("SAVED_CONFIG.stripMapAuto = nil")


print("== 15. v1.27: Prev Leg / Next Leg from a diversion map")
def divert_to(pick):
    """pick a new target, wait for the auto request, build the diversion map, show it"""
    n0 = len(newlog("diversion map requested (auto"))
    pick()
    for _ in range(60):
        hook.execute("frames(0.2)")
        if len(newlog("diversion map requested (auto")) > n0 and len(newlog("diversion strip map:")) > n0 - 0: break
    hook.execute("frames(1)")
    cmds = list(hook.eval("CMDS").values())
    if "--kind divert" in cmds[-1].replace('"', ''):
        run_captured(cmds[-1]); hook.execute("frames(2)")
    return len(newlog("diversion map requested (auto")) > n0
def shown(): return W.MapPic.skin.skinData.states.released[1].picture.file
hook.execute("frames(8)")
check("diversion to WP3 Target (DCT Waypoint still builds one)", divert_to(lambda: mission.eval(f"find({sel}, 'Target (index 3)')").cmd()) and "win_div_b" in shown())
L15 = len(hook.eval("LOG"))
def log15(t): return [l for l in list(hook.eval("LOG").values())[L15:] if t in l]
W.MapBox.BtnNext.click(W.MapBox.BtnNext)
print("    info: " + W.MapInfo.text.replace("\n", " | ")); print("   ", log15("Leg: diversion"))
check("Next Leg: leg 3 (WP3 > WP4), DCT Waypoint > WP4 (index 4)", "Leg 3/" in W.MapInfo.text and "win_leg3_" in shown()
      and log15("diversion to WP3") and log15("DCT Waypoint > WP4 (index 4)"))
hook.execute("frames(8)")
check("no diversion map for WP4", log15("new target WP4:4 from Prev / Next Leg") and not log15("diversion map requested"))
check("diversion to WP3 again", divert_to(lambda: mission.eval(f"find({sel}, 'Target (index 3)')").cmd()) and "win_div_b" in shown())
L15 = len(hook.eval("LOG"))
W.MapBox.BtnPrev.click(W.MapBox.BtnPrev)
check("Prev Leg: leg 2 (WP2 > WP3) - rejoin on that leg, WP3 already the target", "Leg 2/" in W.MapInfo.text
      and log15("WP3 already the Navigator's target") and not log15("(menu command"))
mk = mission.eval("find(nil, 'Navigator')").id
mkr = mission.eval(f"find({mk}, 'DCT Marker')").id
x3 = float(rows[2]["DCS_X"]) + 4000; z3 = float(rows[2]["DCS_Z"]) + 3000
mission.execute(f"fire({{id=25, idx=77, text='', pos={{x={x3}, y=0, z={z3}}}, coalition=2, groupID=-1, initiator=nil}})")
mission.execute(f"fire({{id=26, idx=77, text='TGT', pos={{x={x3}, y=0, z={z3}}}, coalition=2, groupID=-1, initiator=nil}})")
hook.execute("frames(8)")
check("diversion to a TGT marker (off the route)", divert_to(lambda: mission.eval(f"find({mkr}, 'TGT')").cmd()) and "win_div_b" in shown())
L15 = len(hook.eval("LOG"))
W.MapBox.BtnNext.click(W.MapBox.BtnNext)
check("Next Leg: resumes at the leg toward the last route WP (WP3: leg 2), DCT Waypoint > WP3", "Leg 2/" in W.MapInfo.text
      and log15("last route WP3") and log15("DCT Waypoint > WP3 Target"))
hook.execute("frames(8)")
check("no diversion map for the rejoin", not log15("diversion map requested") and "following" in W.MapInfo.text)

print("\nALL PASS" if ok_all else "\nSOME FAILED")
shutil.rmtree(root); shutil.rmtree(nopil)
