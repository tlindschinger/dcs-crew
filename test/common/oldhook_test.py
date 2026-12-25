# DCSCrew v1.00 offline test: old MosquitoCrew / HueyCrew hooks still installed.
#   - hook file found: WARNING in the log at load, one on-screen message per mission
#   - old hook actually running (it replaced its voice global after DCSCrew loaded):
#     DCSCrew leaves that aircraft to it - no second window, no second crew script
# Stand-ins only (test/common/env.py), not DCS.
from env import make_root, Env, check, done, put
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

SND = {"Mosquito": ["greeting.ogg"], "UH-1H": ["greeting.ogg"]}
MSG_M = "old MosquitoCrew hook found - delete it, DCSCrew replaces it"
MSG_H = "old HueyCrew hook found - delete it, DCSCrew replaces it"

print("== 1. Old MosquitoCrew_hook.lua file in Scripts\\Hooks")
r = make_root(sounds=SND)
put(r + "/Scripts/Hooks/MosquitoCrew_hook.lua", "-- old hook (not run in this test)\n")
e = Env(r)
check("WARNING in the log at hook load", e.logs("WARNING: old MosquitoCrew hook found (Scripts\\Hooks\\MosquitoCrew_hook.lua)"))
check("no warning for HueyCrew", not e.logs("old HueyCrew hook found"))
check("built-in MosquitoAuto not loaded (the old hook loads its own)", not e.logs("MosquitoAuto: loaded MosquitoAuto.lua"))
e.frames(2)
check("no on-screen message outside a mission", e.out() == [])
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(20)
check("one on-screen message in the mission", e.out().count(MSG_M) == 1)
print("    on screen:", e.out())
e.run("TYPE = 'UH-1H'"); e.frames(5); e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(5)
check("still one after switching aircraft", e.out().count(MSG_M) == 1)
e.run("HANDLER.onSimulationStop(); HANDLER.onMissionLoadEnd()"); e.frames(5)
check("one more in the next mission", e.out().count(MSG_M) == 2)
check("Navigator still loaded by DCSCrew (the old hook's file is only a warning)",
      any("Mosquito_NavigatorAI.lua" in c for c in e.scripts_sent()))

print("== 2. Old HueyCrew_hook.lua file")
r = make_root(sounds=SND)
put(r + "/Scripts/Hooks/HueyCrew_hook.lua", "-- old hook\n")
e = Env(r)
check("WARNING for HueyCrew", e.logs("WARNING: old HueyCrew hook found (Scripts\\Hooks\\HueyCrew_hook.lua)"))
check("built-in MagVar not loaded (the old hook loads its own)", e.logs("MagVar: the old HueyCrew hook is installed")
      and not e.logs("MagVar: loaded"))
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(10)
check("one on-screen message", e.out().count(MSG_H) == 1 and MSG_M not in e.out())

print("== 3. Both old hooks: two messages per mission")
r = make_root(sounds=SND)
put(r + "/Scripts/Hooks/HueyCrew_hook.lua", "-- old\n"); put(r + "/Scripts/Hooks/MosquitoCrew_hook.lua", "-- old\n")
e = Env(r)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); e.frames(10)
check("both messages, once each (also in an aircraft with no profile)", e.out().count(MSG_H) == 1 and e.out().count(MSG_M) == 1)

print("== 4. Old MosquitoCrew hook running (loaded after DCSCrew, took MOSQUITOCREW_VOICE)")
r = make_root(sounds=SND)
put(r + "/Scripts/Hooks/MosquitoCrew_hook.lua", "-- old\n")
e = Env(r)
e.run("MOSQUITOCREW_VOICE = function() end")      # what MosquitoCrew_hook.lua does at load
e.frames(2)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(5)
check("log: the Mosquito is left to the old hook",
      e.logs("the old MosquitoCrew hook is running - the Mosquito is left to it (no DCSCrew window or crew script for it)"))
check("no Navigator sent by DCSCrew (no second copy)", e.scripts_sent() == [])
e.press("Ctrl+Shift+n"); e.frames(1)
check("no second window: hotkey ignored", not e.shown() and e.logs("ignored (the old MosquitoCrew hook is running for the Mosquito)"))
n = len(e.played()); e.mission.execute("trigger.action.setUserFlag('7720', 1)"); e.frames(2)
check("its sound flag left to the old hook", len(e.played()) == n)
check("on-screen message still shown", e.out().count(MSG_M) == 1)
e.run("TYPE = 'UH-1H'"); e.frames(4)
check("the UH-1H still works: Copilot loaded", any("Huey_CopilotAI.lua" in c for c in e.scripts_sent()))
e.press("Ctrl+Shift+n"); e.frames(1)
check("... window opens for the Huey", e.shown() and e.window().text.split(" - ")[0] == "Copilot")   # v1.28: the menu-key hint may flash in the title bar

done()
