# DCSCrew v1.02 offline test: reload without restarting DCS (item 1) and the hook side of RESCAN (item 10).
#   - Scripts\Hooks\DCSCrew_hook.lua is a loader; Common\DCSCrew_core.lua is the reloadable core
#   - reload several times -> exactly one live window, one hotkey set, one callback set
#   - a file that doesn't compile / a broken profile: the old version keeps running, with a message
#   - files changed under Scripts\DCSCrew -> reload at the next mission load (config reloadOnChange)
#   - Settings > "Reload DCSCrew" button and the crew menu's Settings > "Reload DCSCrew": two presses
#   - slot change into another aircraft: RESCAN flag of every crew script loaded this mission + 1
# Stand-ins only (test/common/env.py), not DCS: real DCS widget kill / removeHotKeyCallback,
# DCS.setUserCallbacks behaviour and lfs file times are NOT tested here.
import os
from env import make_root, Env, check, done, put
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

SND = {"Mosquito": ["greeting.ogg"], "UH-1H": ["greeting.ogg"]}
HOT = ["Ctrl+Shift+n", "Ctrl+Shift+j"]   # v1.18: no sound-test key

root = make_root(sounds=SND)
e = Env(root)
e.frames(2)
D = root + "/Mods/Services/DCSCrew/"

def windows(): return list((e.ev("WINDOWS") or {}).values())
def live(): return [w for w in windows() if not w.killed]
def reloads(): return e.ev("DCSCREW_LOADER.state.reloads") or 0
def reload(why="test"):
    r = e.ev(f"DCSCREW_LOADER.reload('{why}')"); e.frames(1); return r
def hot_live(): return sorted(k for k in dict(live()[-1].hot).keys()) if live() else []

print("== 1. Loader + core")
check("loader exposes DCSCREW_LOADER v1.49", e.ev("DCSCREW_LOADER and DCSCREW_LOADER.version") == "1.49")
check("one callback set: 7 handlers (dispatcher + MosquitoAuto + MosquitoMagVar + HueyMagVar + Mi8MagVar + OH6MagVar + SA342MagVar)", len(e.ev("CALLBACKS")) == 7)
check("one window", len(windows()) == 1 and len(live()) == 1)
hot0 = hot_live(); print("    hotkeys:", hot0)
check("window hotkeys set", all(k in hot0 for k in HOT))

print("== 2. Reload three times in the main menu")
for i in range(3): reload("main menu %d" % i)
check("3 reloads, each logged 'DCSCrew v1.49 reloaded'", reloads() == 3 and len(e.logs("DCSCrew v1.49 reloaded")) >= 3)
check("DCS.setUserCallbacks not called again (still 7)", len(e.ev("CALLBACKS")) == 7)
print("    windows spawned:", len(windows()), "killed:", e.ev("KILLED"))
check("exactly one live window, the old ones killed and hidden",
      len(live()) == 1 and all(w.killed and not w.visible for w in windows()[:-1]))
check("old windows have no hotkeys left", all(not dict(w.hot) for w in windows()[:-1]))
check("one hotkey set on the live window", hot_live() == hot0)
e.press("Ctrl+Shift+n"); e.frames(0.5)
check("hotkey opens the new window", e.shown())
e.press("Ctrl+Shift+n"); e.frames(0.5)

print("== 3. Reload in a mission (Mosquito)")
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(4)
sent = len(e.scripts_sent())
check("Navigator loaded once", sent == 1)
for i in range(2): reload("in mission %d" % i)
e.frames(3)
check("Navigator not sent again after two reloads", len(e.scripts_sent()) == sent)
check("still one live window, callbacks 7", len(live()) == 1 and len(e.ev("CALLBACKS")) == 7)
check("status keeps 'Navigator: v3.30 loaded by mod'", "Navigator: v3.30 loaded by mod" in e.text() or
      "Navigator: v3.30" in e.text())
check("mission told 'DCSCrew v1.49 reloaded'", any("DCSCrew v1.49 reloaded" in x for x in e.out()))
n_frame = len(e.logs("onSimulationFrame error"))
e.frames(2)
check("no frame errors after the reload", len(e.logs("onSimulationFrame error")) == n_frame == 0)
check("no 'error' in the log so far", not [l for l in e.log() if "error" in l.lower() and "reload" not in l.lower()])

print("== 4. Failed reload keeps the old version")
bad = D + "Common/StripMap/StripMap.lua"
good = open(bad, encoding="utf-8").read()
open(bad, "w", encoding="utf-8").write(good + "\nthis is not lua (\n")
w_before = live()[-1]; e.run("WINDOWS[#WINDOWS].tag = 'before'")
def is_before(lst): return len(lst) == 1 and lst[0].tag == "before"
r = reload("syntax error")
check("reload returns false", r is False)
check("log: does not compile + reload failed", e.logs("reload: does not compile") and e.logs("DCSCrew: reload failed"))
check("message in the mission: old version keeps running", any("reload failed" in x and "old version keeps running" in x for x in e.out()))
check("old window still live, not killed", is_before(live()) and not w_before.killed and dict(w_before.hot))
open(bad, "w", encoding="utf-8").write(good)
prof = D + "Aircraft/UH-1H/profile.lua"
pgood = open(prof, encoding="utf-8").read()
open(prof, "w", encoding="utf-8").write('error("broken on purpose")\n' + pgood)
r = reload("broken profile")
check("broken profile (runtime error): reload refused, UH-1H named", r is False
      and any("UH-1H profile did not load" in l for l in e.logs("reload failed")))
check("old window still live", is_before(live()))
open(prof, "w", encoding="utf-8").write(pgood)
r = reload("fixed")
check("fixed again: reload works", r is True and len(live()) == 1 and live()[-1].tag != "before")

print("== 5. Files changed -> reload at the next mission load")
k = reloads()
e.run("HANDLER.onSimulationStop()"); e.frames(1)
e.run("HANDLER.onMissionLoadEnd()"); e.frames(1)
check("nothing changed: no reload at mission load", reloads() == k)
e.run("HANDLER.onSimulationStop()"); e.frames(1)
open(bad, "a", encoding="utf-8").write("\n-- edited\n")
e.run("HANDLER.onMissionLoadEnd()"); e.frames(2)
check("StripMap.lua edited: reloaded at mission load", reloads() == k + 1
      and any("files changed" in l and "StripMap.lua" in l for l in e.log()))
check("mission loaded once into the new core", e.logs("mission loaded") and len(live()) == 1)
e.run("HANDLER.onSimulationStop()"); e.frames(1)
cfg = root + "/Config/DCSCrewConfig.lua"
txt = open(cfg, encoding="utf-8").read()
check("config file has reloadOnChange = true", "reloadOnChange = true" in txt)
open(cfg, "w", encoding="utf-8").write(txt.replace("reloadOnChange = true", "reloadOnChange = false"))
reload("config"); e.run("HANDLER.onSimulationStop()"); k = reloads()
open(bad, "a", encoding="utf-8").write("\n-- edited again\n")
e.run("HANDLER.onMissionLoadEnd()"); e.frames(2)
check("reloadOnChange = false: no reload at mission load", reloads() == k)
open(cfg, "w", encoding="utf-8").write(open(cfg, encoding="utf-8").read().replace("reloadOnChange = false", "reloadOnChange = true"))
open(bad, "w", encoding="utf-8").write(good)

print("== 6. Options panel button: two presses within 5 s")
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3)
k = reloads()
e.press("Ctrl+Shift+n"); e.frames(0.5)
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.3)
check("button in Settings: 'Reload DCSCrew'", e.ev("WINDOW.SetBox.BtnReload.text") == "Reload DCSCrew")
e.run("WINDOW.SetBox.BtnReload:click()"); e.frames(1)
check("first press: asks to confirm, no reload", reloads() == k and "again to confirm" in e.ev("WINDOW.SetBox.SetInfo.text"))
e.run("WINDOW.SetBox.BtnReload:click()"); e.frames(1)
check("second press within 5 s: reloaded", reloads() == k + 1 and any("Options button" in l for l in e.logs("reload (")))
e.press("Ctrl+Shift+n"); e.frames(0.5)
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.3)
e.run("WINDOW.SetBox.BtnReload:click()"); e.frames(6)
e.run("WINDOW.SetBox.BtnReload:click()"); e.frames(1)
check("two presses 6 s apart: no reload (asks again)", reloads() == k + 1)
e.run("WINDOW.Box.BtnSettings:click()"); e.press("Ctrl+Shift+n"); e.frames(0.5)

print("== 7. Crew menu: Settings > Reload DCSCrew (local item)")
def buttons(): return [e.ev(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10)
                       if e.ev(f"WINDOW.MenuBox.Menu{i}") and e.ev(f"WINDOW.MenuBox.Menu{i}.visible")]
def press(label):
    for i in range(1, 10):
        b = e.ev(f"WINDOW.MenuBox.Menu{i}")
        if b and b.visible and b.text.replace(" >", "").strip() == label:   # v1.23: wheel labels ("Settings >")
            e.run(f"WINDOW.MenuBox.Menu{i}:click()"); e.frames(0.3); return True
    return False
if not e.shown(): e.press("Ctrl+Shift+n"); e.frames(0.5)
k = reloads()
check("open Settings", press("Settings"))
sett = [b.replace("> ", "") for b in buttons()]; print("    Settings:", sett)
check("'Reload DCSCrew' is the last Settings item", sett and sett[-1] == "Reload DCSCrew")
cmd = e.mission.eval("trigger.misc.getUserFlag('7713')")
press("Reload DCSCrew")
check("first select: asks again, nothing sent to the mission, no reload",
      reloads() == k and "Select again to reload DCSCrew" in e.text())
press("Reload DCSCrew"); e.frames(1)
check("second select: reloaded", reloads() == k + 1 and any("crew menu" in l for l in e.logs("reload (")))
check("no menu command id 900001 sent to the mission", not [c for c in e.mission_calls if "900001" in c]
      and "900001" not in " ".join(str(l) for l in e.log() if "menu command" in l))

print("== 8. RESCAN on slot change (hook side)")
def flag(f): return e.mission.eval(f"trigger.misc.getUserFlag('{f}')") or 0
m0, h0 = flag("7715"), flag("8715")
e.run("TYPE = 'UH-1H'"); e.frames(4)
check("Mosquito -> UH-1H: Navigator (loaded) gets RESCAN", flag("7715") == m0 + 1)
c_loaded = any("Huey_CopilotAI.lua" in c for c in e.scripts_sent())
check("Copilot loaded for the Huey (first time: no RESCAN for it yet)", c_loaded and flag("8715") == h0)
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3)
check("UH-1H -> Mosquito: both loaded scripts get RESCAN", flag("7715") == m0 + 2 and flag("8715") == h0 + 1)
check("log names the rescan", e.logs("rescan for the player unit"))
e.run("HANDLER.onSimulationStop()"); e.run("HANDLER.onMissionLoadEnd(); TYPE = nil"); e.frames(1)
m1 = flag("7715")
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3)
check("new mission, first aircraft: no RESCAN (nothing loaded yet)", flag("7715") == m1)

print("== 9. After all that")
check("one live window, 7 callbacks, one hotkey set", len(live()) == 1 and len(e.ev("CALLBACKS")) == 7 and hot_live() == hot0)
errs = [l for l in e.log() if "error" in l.lower() and "reload" not in l.lower() and "broken on purpose" not in l]
print("    errors:", errs[:5])
check("no script errors", not errs)
done()
