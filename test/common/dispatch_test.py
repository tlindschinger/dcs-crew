# DCSCrew v1.00 offline test (v1.02: loader + core file, versions 3.22 / 0.03): one hook, profiles by aircraft type.
#   - profiles found in Aircraft\, picked by the player's aircraft type
#   - the core registers its callbacks once (DCS.setUserCallbacks)
#   - one crew window, retitled per profile (Navigator / Copilot)
#   - Mosquito -> UH-1H -> Mosquito in one session switches cleanly
# Stand-ins only (test/common/env.py), not DCS.
import os, lupa.lua51 as L
from env import make_root, Env, check, done, put, tree
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

SND = {"Mosquito": ["greeting.ogg", "bombs_away.ogg", "Turn Left for Track.ogg"],
       "UH-1H": ["greeting.ogg", "fuel_low.ogg", "Left Pedal Boss.ogg"],
       "Mi-8MT": ["greeting.ogg", "fuel_low.ogg"],
       "OH-6A": ["greeting.ogg", "fuel_low.ogg"]}

print("== 1. Profile match functions (profile.lua on its own)")
lua = L.LuaRuntime(unpack_returned_tuples=True)
def profile(a):
    return lua.execute(open(os.path.join(tree.SRC, "Aircraft", a, "profile.lua"), encoding="utf-8").read())
M, H = profile("Mosquito"), profile("UH-1H")
check("Mosquito: type contains 'mosquito' (any case)",
      all(M.match(t) for t in ["MosquitoFBMkVI", "mosquito_fb_vi", "DH98 MOSQUITO"]) and not M.match("UH-1H"))
check("UH-1H: type contains 'UH-1H' (any case)", all(H.match(t) for t in ["UH-1H", "uh-1h", "UH-1H_mod"])
      and not H.match("MosquitoFBMkVI"))
check("other types match no profile", not any(P.match(t) for P in (M, H)
                                                for t in ["F-16C_50", "SpitfireLFMkIX", "UH-60L", "Mi-8MT", "", None]))
check("profile keys, crew and versions", (M.key, M.crew, M.missionVersion, H.key, H.crew, H.missionVersion)
      == ("Mosquito", "Navigator", "3.30", "UH-1H", "Copilot", "0.14"))
# v1.08: Mi-8MTV2 profile
I = profile("Mi-8MT")
check("v1.08 Mi-8MT: type contains 'Mi-8MT' (any case), not the others",
      all(I.match(t) for t in ["Mi-8MT", "mi-8mt", "MI-8MT_mod"]) and not any(I.match(t) for t in ["UH-1H", "MosquitoFBMkVI", "Mi-24P", "", None])
      and not M.match("Mi-8MT") and not H.match("Mi-8MT"))
check("v1.08 Mi-8MT: key, label, crew, version, order after the Mosquito and the Huey",
      (I.key, I.label, I.crew, I.missionVersion) == ("Mi-8MT", "Mi-8", "Copilot", "0.08") and M.order < H.order < I.order)
check("v1.08 Mi-8MT: VD-10K altimeter args 20/19 in metres", (I.altimeterArgs[1], I.altimeterArgs[2], I.altimeterArgs.metres) == (20, 19, True))
# v1.10: OH-6A Cayuse profile (community mod, type "OH-6A")
O = profile("OH-6A")
check("OH-6A: type contains 'OH-6A' (any case), not the others; no other profile takes it",
      all(O.match(t) for t in ["OH-6A", "oh-6a", "OH-6A_mod"]) and not any(O.match(t) for t in ["UH-1H", "MosquitoFBMkVI", "Mi-8MT", "OH-58D", "", None])
      and not any(P.match("OH-6A") for P in (M, H, I)))
check("OH-6A: key, label, crew, version, order after the Mi-8MT",
      (O.key, O.label, O.crew, O.missionVersion) == ("OH-6A", "OH-6", "Copilot", "0.10") and M.order < H.order < I.order < O.order)
check("OH-6A: counter-pointer altimeter args 304/325/326 in feet (ASSUMED)",
      (O.altimeterArgs[1], O.altimeterArgs[2], O.altimeterArgs[3], O.altimeterArgs.metres) == (304, 325, 326, None))
check("OH-6A: device ids table (v1.35: the updated mod of Toni's 16 Dec 2026 dcs.log; read from the mod at load)",
      (O.devices.AN_ARC_51, O.devices.AN_ARC_54, O.devices.AN_ARC_83, O.devices.INTERCOM_INTERFACE) == (15, 16, 17, 19))

print("== 2. Hook load: profiles listed, callbacks registered once by the core")
root = make_root(sounds=SND)
e = Env(root)
check("log: DCSCrew hook v1.53 loaded", e.logs("DCSCrew hook v1.53 loaded") == ["DCSCrew hook v1.53 loaded"])
check("log: Mosquito profile: Navigator v3.30", "Mosquito profile: Navigator v3.30" in e.log())
check("log: UH-1H profile: Copilot v0.14", "UH-1H profile: Copilot v0.14" in e.log())
check("v1.08 log: Mi-8MT profile: Copilot v0.08", "Mi-8MT profile: Copilot v0.08" in e.log())
check("log: OH-6A profile: Copilot v0.10", "OH-6A profile: Copilot v0.10" in e.log())
cbs = list(e.ev("CALLBACKS").values())
core = [h for h in cbs if h.onSimulationFrame and h.onMissionLoadEnd and h.onSimulationStop]
check("first handler is the core's, with frame/mission/stop callbacks", e.ev("CALLBACKS[1] == HANDLER") and len(core) >= 1)
print("    handlers registered:", len(cbs), "(core + MosquitoAuto + MosquitoMagVar + HueyMagVar + Mi8MagVar + OH6MagVar + SA342MagVar)")
check("the other handlers are the stand-alone hooks (MosquitoAuto, MosquitoMagVar, HueyMagVar, Mi8MagVar, OH6MagVar, SA342MagVar)", len(cbs) == 7)

root0 = make_root(sounds=SND)
put(root0 + "/Config/DCSCrewConfig.lua",
    'config = { Mosquito = { loadMosquitoAuto = false }, ["UH-1H"] = { loadMagVar = false }, ["Mi-8MT"] = { loadMagVar = false },\n'
    '  ["OH-6A"] = { loadMagVar = false }, SA342 = { loadMagVar = false } }\n')
e0 = Env(root0)
check("stand-alone hooks off: DCS.setUserCallbacks called exactly once", len(e0.ev("CALLBACKS")) == 1)
check("... and the logs say why", e0.logs("MagVar: not loaded (loadMagVar = false)") != [])

print("== 3. Main menu (no aircraft): window opens as before")
e.frames(2)
check("one crew window created", [p for p in e.ev("SPAWNS").values() if "CrewWindow" in p] and
      len([p for p in e.ev("SPAWNS").values() if "CrewWindow" in p]) == 1)
check("titled for the first profile (Mosquito: Navigator)", e.window().text == "Navigator")
e.press("Ctrl+Shift+n"); e.frames(0.5)
check("hotkey opens it", e.shown())
e.press("Ctrl+Shift+n"); e.frames(0.5)

print("== 4. Mosquito")
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(4)
check("log: player aircraft ... (Mosquito)", "player aircraft: MosquitoFBMkVI (Mosquito)" in e.log())
check("greeting from Aircraft\\Mosquito\\Sounds", any(n == "greeting.ogg" and "Aircraft\\Mosquito\\Sounds" in p for _, n, p in e.played()))
check("Navigator v3.30 loaded into the mission", e.mission.eval("MOSQUITO_NAVIGATOR_LOADED") is not None
      and len([c for c in e.scripts_sent() if "Mosquito_NavigatorAI.lua" in c]) == 1)
check("autopilot hotkey bound", "Ctrl+Shift+a" in e.hot())
e.press("Ctrl+Shift+n"); e.frames(1.2)
txt = e.text(); print("    " + txt.replace("\n", "\n    "))
check("window: Aircraft line, Navigator status, Bomb panel", "Aircraft: MosquitoFBMkVI (Mosquito)" in txt
      and "Navigator: v3.30 loaded by mod" in txt and "Bomb panel:" in txt and "Mag var" not in txt)
e.mission.execute("trigger.action.setUserFlag('7720', 1)"); e.frames(1.5)
check("flag 7720 = 1 -> bombs_away.ogg from the Mosquito folder",
      any(n == "bombs_away.ogg" and "Aircraft\\Mosquito\\Sounds" in p for _, n, p in e.played()))

print("== 5. Switch to the UH-1H (same mission)")
n_played = len(e.played())
e.run("TYPE = 'UH-1H'"); e.frames(4)
check("log: profile: Mosquito -> UH-1H", "profile: Mosquito -> UH-1H" in e.log())
check("same window, retitled Copilot", len([p for p in e.ev("SPAWNS").values() if "CrewWindow" in p]) == 1
      and e.window().text == "Copilot")
check("greeting from Aircraft\\UH-1H\\Sounds",
      any(n == "greeting.ogg" and "Aircraft\\UH-1H\\Sounds" in p for _, n, p in e.played()[n_played:]))
check("Copilot v0.14 loaded into the mission", e.mission.eval("HUEY_COPILOT_LOADED") == "0.14"
      and len([c for c in e.scripts_sent() if "Huey_CopilotAI.lua" in c]) == 1)
e.press("Ctrl+Shift+a"); e.frames(0.3)
check("autopilot hotkey does nothing in the Huey", not e.logs("pressed (autopilot)") and "Ctrl+Shift+a" not in e.logs("hotkeys:")[-1])
check("window closed by the switch (DCSCrew v1.00), hotkey opens it again", not e.shown())
e.press("Ctrl+Shift+n"); e.frames(1.2)
txt = e.text(); print("    " + txt.replace("\n", "\n    "))
check("window: Huey line, Copilot status, Mag var, no bomb panel", "Aircraft: UH-1H (Huey)" in txt
      and "Copilot: v0.14 loaded by mod" in txt and "Mag var:" in txt and "Bomb panel" not in txt)
check("UH-1H modules loaded once, when first used", e.logs("radio tuning loaded") == ["radio tuning loaded"]
      and e.logs("crew calls loaded") == ["crew calls loaded"])
e.mission.execute("trigger.action.setUserFlag('8720', 26)"); e.frames(1.5)
check("flag 8720 = 26 -> fuel_low.ogg from the UH-1H folder",
      any(n == "fuel_low.ogg" and "Aircraft\\UH-1H\\Sounds" in p for _, n, p in e.played()))
e.mission.execute("trigger.action.setUserFlag('7720', 2)"); e.frames(1.5)
check("the Mosquito's flag 7720 is not read in the Huey", not any(n == "Turn Left for Track.ogg" for _, n, _ in e.played()))
check("Huey module log lines tagged [UH-1H]", any(l.startswith("[UH-1H] ") for l in e.log()))

print("== 6. Back to the Mosquito")
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(4)
check("log: profile: UH-1H -> Mosquito", "profile: UH-1H -> Mosquito" in e.log())
check("retitled Navigator, still one window", e.window().text == "Navigator"
      and len([p for p in e.ev("SPAWNS").values() if "CrewWindow" in p]) == 1)
check("control hotkey back (v1.40: logged as control)", "control Ctrl+Shift+a" in e.logs("hotkeys:")[-1])
e.press("Ctrl+Shift+a"); e.frames(0.3)
check("... and it works", e.logs("pressed (autopilot)") != [])
check("Navigator not loaded a second time", len([c for c in e.scripts_sent() if "Mosquito_NavigatorAI.lua" in c]) == 1)
check("Mosquito modules not loaded again", e.logs("T1154 tuning loaded") == ["T1154 tuning loaded"])
e.press("Ctrl+Shift+n"); e.frames(1.2)
check("window: Mosquito again", "Aircraft: MosquitoFBMkVI (Mosquito)" in e.text() and "Navigator: v3.30" in e.text())
e.mission.execute("trigger.action.setUserFlag('7720', 2)"); e.frames(2.5)
check("flag 7720 read again -> Turn Left for Track.ogg (Mosquito folder)",
      any(n == "Turn Left for Track.ogg" and "Aircraft\\Mosquito\\Sounds" in p for _, n, p in e.played()))
check("no errors in the log", not [l for l in e.log() if "error" in l.lower() and "MagVar" not in l])
print("    errors:", [l for l in e.log() if "error" in l.lower()])

print("== 7. New mission straight into the UH-1H")
e.run("HANDLER.onSimulationStop(); HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(4)
check("Copilot loaded again for the new mission", len([c for c in e.scripts_sent() if "Huey_CopilotAI.lua" in c]) == 2)
check("title Copilot", e.window().text == "Copilot")

print("== 8. v1.08: switch to the Mi-8MT (same mission)")
n_played = len(e.played())
e.run("TYPE = 'Mi-8MT'"); e.frames(4)
check("log: profile: UH-1H -> Mi-8MT", "profile: UH-1H -> Mi-8MT" in e.log())
check("same window, titled Copilot", len([p for p in e.ev("SPAWNS").values() if "CrewWindow" in p]) == 1 and e.window().text == "Copilot")
check("greeting from Aircraft\\Mi-8MT\\Sounds",
      any(n == "greeting.ogg" and "Aircraft\\Mi-8MT\\Sounds" in p for _, n, p in e.played()[n_played:]))
check("Mi-8 Copilot v0.08 loaded into the mission, next to the Huey's", e.mission.eval("MI8_COPILOT_LOADED") == "0.08"
      and len([c for c in e.scripts_sent() if "Mi8_CopilotAI.lua" in c]) == 1)
e.press("Ctrl+Shift+n"); e.frames(1.2)
txt = e.text(); print("    " + txt.replace("\n", "\n    "))
check("window: Mi-8 line, Copilot status, Mag var, no bomb panel", "Aircraft: Mi-8MT (Mi-8)" in txt
      and "Copilot: v0.08 loaded by mod" in txt and "Mag var:" in txt and "Bomb panel" not in txt)
e.mission.execute("trigger.action.setUserFlag('9720', 26)"); e.frames(1.5)
check("flag 9720 = 26 -> fuel_low.ogg from the Mi-8MT folder",
      any(n == "fuel_low.ogg" and "Aircraft\\Mi-8MT\\Sounds" in p for _, n, p in e.played()))
n2 = len(e.played())
e.mission.execute("trigger.action.setUserFlag('8720', 26)"); e.frames(1.5)
check("the Huey's flag 8720 is not read in the Mi-8", not any("UH-1H" in p for _, n, p in e.played()[n2:]))
check("Mi-8 module log lines tagged [Mi-8MT]", any(l.startswith("[Mi-8MT] ") for l in e.log()))

print("== 9. v1.10: switch to the OH-6A (same mission)")
n_played = len(e.played())
e.run("TYPE = 'OH-6A'"); e.frames(4)
check("log: profile: Mi-8MT -> OH-6A", "profile: Mi-8MT -> OH-6A" in e.log())
check("same window, titled Copilot", len([p for p in e.ev("SPAWNS").values() if "CrewWindow" in p]) == 1 and e.window().text == "Copilot")
check("greeting from Aircraft\\OH-6A\\Sounds",
      any(n == "greeting.ogg" and "Aircraft\\OH-6A\\Sounds" in p for _, n, p in e.played()[n_played:]))
check("OH-6 Copilot v0.10 loaded into the mission, next to the others", e.mission.eval("OH6_COPILOT_LOADED") == "0.10"
      and len([c for c in e.scripts_sent() if "OH6_CopilotAI.lua" in c]) == 1)
e.press("Ctrl+Shift+n"); e.frames(1.2)
txt = e.text(); print("    " + txt.replace("\n", "\n    "))
check("window: OH-6 line, Copilot status, Mag var, no bomb panel", "Aircraft: OH-6A (OH-6)" in txt
      and "Copilot: v0.10 loaded by mod" in txt and "Mag var:" in txt and "Bomb panel" not in txt)
e.mission.execute("trigger.action.setUserFlag('10720', 26)"); e.frames(1.5)
check("flag 10720 = 26 -> fuel_low.ogg from the OH-6A folder",
      any(n == "fuel_low.ogg" and "Aircraft\\OH-6A\\Sounds" in p for _, n, p in e.played()))
n2 = len(e.played())
e.mission.execute("trigger.action.setUserFlag('9720', 26)"); e.frames(1.5)
check("the Mi-8's flag 9720 is not read in the OH-6", not any("Mi-8MT" in p for _, n, p in e.played()[n2:]))
check("OH-6 module log lines tagged [OH-6A]", any(l.startswith("[OH-6A] ") for l in e.log()))

done()
