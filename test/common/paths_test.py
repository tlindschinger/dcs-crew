# DCSCrew v1.23 offline test: the mod root (PENDING "Next version" item 1; phase 2: the mod
# moved to mod/Mods/Services/DCSCrew, Scripts\Hooks\DCSCrew_hook.lua is a small loader).
#   1. Mods\Services\DCSCrew\ (v1.23 place): the hook finds the core there, DCSCREW_LOADER.root /
#      rootRel point there, the crew script sent to the mission and the voice clips come from there
#   2. Scripts\DCSCrew\ (v1.22 place) still works, no warning
#   3. both there: Mods\Services wins; WARNING in the log, once per mission on screen, a line in
#      the crew window; the old folder's files are not loaded
#   4. the change check (reload) skips Python\ (the bundled Python) like Sounds\
#   5. StripMap: the bundled Python (<root>Python\pythonw.exe) comes first; the helper finds
#      Saved Games\DCS from either place
#   6. phase 2: the hook runs Common\DCSCrew_loader.lua from the root (version passed on); no
#      loader (a v1.22 Scripts\DCSCrew only, or a half-copied install): one log line that says
#      to copy the zip's Mods and Scripts folders, nothing else runs
# Stand-ins only (test/common/env.py), not DCS.
import os, sys, tempfile, importlib.util
from env import make_root, Env, check, done, put, TOP
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

SND = {"Mosquito": ["greeting.ogg", "bombs_away.ogg"]}

print("== 1. Mods\\Services\\DCSCrew")
root = make_root(sounds=SND, layout="services")
check("test tree: no Scripts\\DCSCrew", not os.path.isdir(root + "/Scripts/DCSCrew") and os.path.isfile(root + "/Mods/Services/DCSCrew/Common/DCSCrew_core.lua"))
e = Env(root); e.frames(2)
check("DCSCREW_LOADER.root = <WD>Mods\\Services\\DCSCrew\\", e.ev("DCSCREW_LOADER.root") == root + "/Mods\\Services\\DCSCrew\\")
check("rootRel = Mods\\Services\\DCSCrew\\, no old folder", e.ev("DCSCREW_LOADER.rootRel") == "Mods\\Services\\DCSCrew\\" and e.ev("DCSCREW_LOADER.oldRoot") is None)
check("crew window created", e.window() is not None)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(4)
sent = [c for c in e.scripts_sent() if "Mosquito_NavigatorAI.lua" in c]
check("navigator script sent to the mission from Mods\\Services\\DCSCrew", len(sent) == 1 and "Mods/Services/DCSCrew" in sent[0].replace("\\", "/").replace("//", "/"))
check("navigator loaded in the mission", e.mission.eval("MOSQUITO_NAVIGATOR_LOADED") is not None)
check("greeting played from Mods\\Services\\DCSCrew\\Aircraft\\Mosquito\\Sounds",
      any(n == "greeting.ogg" and "Mods\\Services\\DCSCrew\\Aircraft\\Mosquito\\Sounds" in p for _, n, p in e.played()))
check("no old-folder warning", not e.logs("old folder") and not [t for t in e.out() if "old Scripts" in t])
check("no load errors", not [m for m in e.log() if "error" in m.lower() and "Special page" not in m])

print("== 2. Scripts\\DCSCrew (v1.22 place)")
r2 = make_root(sounds=SND, layout="scripts")
e2 = Env(r2); e2.frames(2)
check("rootRel = Scripts\\DCSCrew\\", e2.ev("DCSCREW_LOADER.rootRel") == "Scripts\\DCSCrew\\" and e2.ev("DCSCREW_LOADER.oldRoot") is None)
e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e2.frames(4)
check("greeting played from Scripts\\DCSCrew", any(n == "greeting.ogg" and "Scripts\\DCSCrew\\Aircraft\\Mosquito" in p for _, n, p in e2.played()))
check("no old-folder warning", not e2.logs("old folder"))

print("== 3. Both")
r3 = make_root(sounds=SND, layout="services")
os.makedirs(r3 + "/Scripts/DCSCrew/Common")
put(r3 + "/Scripts/DCSCrew/Common/DCSCrew_core.lua", "error('old core loaded')\n")
e3 = Env(r3); e3.frames(2)
check("Mods\\Services wins", e3.ev("DCSCREW_LOADER.rootRel") == "Mods\\Services\\DCSCrew\\" and e3.window() is not None)
check("the old core is not loaded", not e3.logs("old core loaded"))
check("oldRoot = <WD>Scripts\\DCSCrew\\", e3.ev("DCSCREW_LOADER.oldRoot") == r3 + "/Scripts\\DCSCrew\\")
check("log WARNING names the old folder", len([m for m in e3.log() if m.startswith("WARNING: old folder") and "Scripts\\DCSCrew" in m]) == 1)
e3.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e3.frames(4)
def warned(env): return [t for t in env.out() if "old Scripts\\DCSCrew folder" in t]
check("on screen once in the mission", len(warned(e3)) == 1)
e3.frames(6)
check("... not again in the same mission", len(warned(e3)) == 1)
e3.run("HANDLER.onMissionLoadEnd()"); e3.frames(4)
check("... once more in the next mission", len(warned(e3)) == 2)
e3.press("Ctrl+Shift+n"); e3.frames(1.2)
check("crew window line", "Old Scripts\\DCSCrew folder found - delete it" in e3.text())

print("== 4. Change check skips Python\\")
r4 = make_root(layout="services")
e4 = Env(r4); e4.frames(2)
put(r4 + "/Mods/Services/DCSCrew/Python/Lib/site-packages/x.lua", "this is not lua (")
e4.run("HANDLER.onMissionLoadEnd()"); e4.frames(3)
check("a .lua file under Python\\ is not a change (no reload at mission load)", not e4.logs("x.lua") and not [m for m in e4.log() if "reload" in m and "changed" in m])
e4.run("RL_OK, RL_ERR = DCSCREW_LOADER.reload('test')"); e4.frames(1)
check("... and not compiled by a reload (the reload works)", e4.ev("RL_OK") and not e4.logs("does not compile"))
put(r4 + "/Mods/Services/DCSCrew/Common/broken.lua", "this is not lua (")
e4.run("RL_OK, RL_ERR = DCSCREW_LOADER.reload('test')"); e4.frames(1)
check("(control: the same file under Common\\ stops the reload)", not e4.ev("RL_OK") and e4.logs("does not compile"))

print("== 5. StripMap: bundled Python first; helper's Saved Games\\DCS")
# the F-16 mission of stripmap_any_test.py (its MISSION stand-in)
any_src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stripmap_any_test.py"), encoding="utf-8").read()
ns_any = {}
exec(any_src[any_src.index("MISSION = r'''"):any_src.index('print("== 1.')], ns_any)
def strip_env(root):
    e = Env(root)
    e.run(ns_any["MISSION"])
    e.run('''CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end
DCS.getCurrentMission = function() return MIS end
DCS.getPlayerUnit = function() return 12 end
rawset(Export, "LoCoordsToLatLong", function(x, z) local a, b = LL(x, z); return {latitude = a, longitude = b} end)''')
    e.frames(2)
    e.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); e.frames(2)
    e.press("Ctrl+Shift+j"); e.frames(2)
    # v1.36: with the bundled Python the build first goes to the helper (re)started at build start;
    # after its 20 s start time-out the hook launches Python itself with the list below
    e.frames(22)
    return e
r5 = make_root(layout="services")
put(r5 + "/Mods/Services/DCSCrew/Python/pythonw.exe", "stand-in")
e5 = strip_env(r5)
tries = e5.logs("strip map: Python to try: ")
check("Python to try: the bundled pythonw.exe first", tries and tries[-1].split("Python to try: ")[1].split(" ; ")[0] == r5 + "/Mods\\Services\\DCSCrew\\Python\\pythonw.exe")
check("v1.36: first the helper started at build start, Python only after it didn't answer",
      e5.logs("strip map: helper heartbeat was stale at build start - restart: started")
      and e5.logs("strip map: helper didn't answer - starting Python"))
check("... then the others (pyw, pythonw last)", tries and tries[-1].endswith("pyw ; pythonw"))
e6 = strip_env(make_root(layout="services"))
tries = e6.logs("strip map: Python to try: ")
check("no bundled Python: not in the list", tries and "DCSCrew\\Python" not in tries[-1])
helper = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "StripMap helper.pyw")
sys.dont_write_bytecode = True
code = open(helper, encoding="utf-8").read()
fw = code[code.index("def find_writedir"):]
fw = fw[:fw.index("\n\n\n") if "\n\n\n" in fw else len(fw)]
ns = {"os": os}
exec(fw, ns)
t = tempfile.mkdtemp()
for rel in ["Mods/Services/DCSCrew/Common/StripMap", "Scripts/DCSCrew/Common/StripMap", "Config"]:
    os.makedirs(os.path.join(t, rel))
check("helper: Saved Games\\DCS from Mods\\Services\\DCSCrew\\Common\\StripMap",
      os.path.normpath(ns["find_writedir"](os.path.join(t, "Mods/Services/DCSCrew/Common/StripMap"))) == os.path.normpath(t))
check("helper: Saved Games\\DCS from Scripts\\DCSCrew\\Common\\StripMap",
      os.path.normpath(ns["find_writedir"](os.path.join(t, "Scripts/DCSCrew/Common/StripMap"))) == os.path.normpath(t))
print("== 6. Phase 2: the hook is a small loader")
HOOKSRC = open(os.path.join(TOP, "mod", "Scripts", "Hooks", "DCSCrew_hook.lua"), encoding="utf-8").read()
import re as _re
hv = _re.search(r'^local VERSION = "([^"]+)"', HOOKSRC, _re.M).group(1)
r6 = make_root(layout="services")
e6b = Env(r6); e6b.frames(1)
check("the loader gets the hook's VERSION", e6b.ev("DCSCREW_LOADER.version") == hv)
check("the loader is the root's Common\\DCSCrew_loader.lua", os.path.isfile(r6 + "/Mods/Services/DCSCrew/Common/DCSCrew_loader.lua")
      and e6b.window() is not None)
r7 = make_root(layout="services")
os.remove(r7 + "/Mods/Services/DCSCrew/Common/DCSCrew_loader.lua")
e7 = Env(r7)
miss = [m for m in e7.log() if "can't load" in m]
check("no loader: one log line naming it and saying to copy Mods and Scripts", len(miss) == 1
      and "Mods\\Services\\DCSCrew\\Common\\DCSCrew_loader.lua" in miss[0] and "copy the zip's Mods and Scripts folders" in miss[0])
check("... in Logs\\DCSCrew.log too", "can't load" in open(r7 + "/Logs/DCSCrew.log", encoding="utf-8").read())
check("... nothing else runs (no window, no DCSCREW_LOADER)", e7.window() is None and e7.ev("DCSCREW_LOADER") is None)
r8 = make_root(layout="scripts")
os.remove(r8 + "/Scripts/DCSCrew/Common/DCSCrew_loader.lua")      # a v1.22 install: core, no loader
e8 = Env(r8)
check("only a v1.22 Scripts\\DCSCrew (no loader): not used, the log says to copy Mods and Scripts",
      e8.window() is None and len([m for m in e8.log() if "can't load" in m and "Mods\\Services\\DCSCrew" in m]) == 1)
r9 = make_root(layout="services")
put(r9 + "/Mods/Services/DCSCrew/Common/DCSCrew_loader.lua", "this is not lua\n")
e9 = Env(r9)
check("a broken loader: logged, no crash", e9.window() is None and len([m for m in e9.log() if "can't load" in m]) == 1)
check("the hook has no callbacks / core code of its own", "setUserCallbacks(" not in HOOKSRC.split("-" * 64)[-1]
      and "DCSCrew_core.lua" not in HOOKSRC.split("-" * 64)[-1].replace("[[Common\\DCSCrew_core.lua]]", ""))
done()
