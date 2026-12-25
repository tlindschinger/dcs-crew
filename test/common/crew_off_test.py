# DCSCrew v1.24 offline test: crew on/off per aircraft (DCS Options > Special > DCSCrew,
# check boxes crewMosquito / crewUH1H / crewMi8MT / crewOH6A, default on).
#   A. SpecialDefs: the four options, config[<profile>].crewOn <-> "true" / "false"
#   B. SpecialPage: a page untick goes to the config (logged); a config change goes to the
#      page as a boolean (a check box)
#   C. in the hook: unticked -> at mission start the crew isn't loaded (no crew script, no
#      greeting, no cockpit reads, crew keys ignored with "crew off"), logged
#      "crew off for <type> (Special page)"; the strip map still opens on its key; the other
#      aircraft keep their crew; ticked again -> loaded from the next mission
#   D. a multiplayer client: the crew isn't loaded into the client's world either
# Stand-ins only (env.py, a stand-in Options.Data), not DCS.
import os
import lupa.lua51 as L
import env as E
from env import make_root, Env, check, done, TOP

MOD = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew")
DEFS = os.path.join(MOD, "Common", "Options", "SpecialDefs.lua")
PAGE = os.path.join(MOD, "Common", "Options", "SpecialPage.lua")

print("== A. SpecialDefs")
l = L.LuaRuntime(unpack_returned_tuples=True)
l.execute(f"D = dofile({DEFS!r})")
keys = list(l.eval("D.keys()").values())
CREWK = [k for k in keys if k.startswith("crew") and k != "crewEnv"]   # v1.37: the crew call options come after them
check("crew options at the end of the page (v1.30: five, + Gazelle; v1.37: then the four call options; v1.38: + Add beacon sound; v1.41: + Wheel Menu locks key presses)",
      keys[-11:-6] == ["crewMosquito", "crewUH1H", "crewMi8MT", "crewOH6A", "crewSA342"] and keys[-11:-6] == CREWK[-5:])
v = l.eval("D.values({})")
check("empty config: every crew on", all(v[k] == "true" for k in keys[-11:-6]))
l.execute("S = { ['UH-1H'] = { units = 'metric' } }")
ok = l.eval("(function() local c = D.CREWS[2]; return D.setCrew(S, c, 'false') end)()")
check("setCrew false -> config['UH-1H'].crewOn = false, other settings kept",
      ok and l.eval("S['UH-1H'].crewOn") is False and l.eval("S['UH-1H'].units") == "metric" and l.eval("D.values(S).crewUH1H") == "false")
check("setCrew true -> crewOn = true; profile table created when missing",
      l.eval("D.setCrew(S, D.CREWS[2], ' TRUE ')") and l.eval("S['UH-1H'].crewOn") is True
      and l.eval("D.setCrew(S, D.CREWS[4], 'false')") and l.eval("S['OH-6A'].crewOn") is False)
check("anything else refused", l.eval("(D.setCrew(S, D.CREWS[1], 'maybe'))") is None and l.eval("S.Mosquito") is None)
check("index: kind crew", l.eval("D.index().crewMi8MT.kind") == "crew" and l.eval("D.index().crewMi8MT.crew.profile") == "Mi-8MT")

print("== B. SpecialPage")
l.execute(r'''
STORE = { hotkey = "Ctrl+Shift+n" }
PAGEV, SETS, LOGS, SAVES = {}, {}, {}, 0
OD = { getPlugin = function(p, k) return PAGEV[k] end, setPlugin = function(p, k, v) SETS[#SETS + 1] = { k, v }; PAGEV[k] = v end,
       saveChanges = function() end }
SP = dofile(PAGEPATH)({ log = function(m) LOGS[#LOGS + 1] = m end, defs = D, optionsData = OD,
  store = function() return STORE end, saveConfig = function() SAVES = SAVES + 1 end,
  checkHotkey = function(v) return v end, checkNavKey = function(v) return v end })
function logs(s) local n = 0 for _, m in ipairs(LOGS) do if m:find(s, 1, true) then n = n + 1 end end return n end
'''.replace("PAGEPATH", repr(PAGE)))
l.execute("SP.sync()")
l.execute("PAGEV.crewMosquito = false"); r = l.eval("SP.sync()")
check("page untick (boolean false) -> config Mosquito.crewOn = false, res.crew", l.eval("STORE.Mosquito.crewOn") is False and r.crew and r.n == 1)
check("logged", l.eval("logs('Special page: crew on Mosquito Navigator = false (was true)')") == 1)
l.execute("STORE['Mi-8MT'] = { crewOn = false }"); l.eval("SP.sync()")
sets = [(t[1], t[2]) for t in l.eval("SETS").values()]
check("config crewOn = false -> written to the page as a boolean", sets == [("crewMi8MT", False)])
l.execute("PAGEV.crewMosquito = true"); l.eval("SP.sync()")
check("page tick again -> crewOn = true", l.eval("STORE.Mosquito.crewOn") is True)

OD_LUA = r'''PAGEV = {}
package.loaded["Options.Data"] = { getPlugin = function(p, k) return PAGEV[k] end,
  setPlugin = function(p, k, v) PAGEV[k] = v end, saveChanges = function() end }'''
SND = {"Mosquito": ["greeting.ogg"], "UH-1H": ["greeting.ogg"], "Mi-8MT": ["greeting.ogg"], "OH-6A": ["greeting.ogg"]}

print("== C. In the hook (single player)")
e = Env(make_root(sounds=SND))
e.run(OD_LUA)
e.run("PAGEV.crewUH1H = false")
e.frames(3)
check("the page untick reaches DCSCrewConfig.lua", e.ev("SAVED_CONFIG['UH-1H'].crewOn") is False)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(1)
x0, p0 = e.export_calls(), len(e.played())
e.frames(8)
check("logged: crew off for UH-1H (Special page)", len(e.logs("crew off for UH-1H (Special page)")) == 1)
check("not logged as an aircraft without a profile", not e.logs("no DCSCrew profile for UH-1H"))
check("no crew script or MIST sent to the mission", e.scripts_sent() == [])
check("no greeting, no sound", len(e.played()) == p0 and not any(n == "greeting.ogg" for _, n, _ in e.played()))
check("no cockpit reads (radio, RefAlt, crew calls)", e.export_calls() == x0)
e.press("Ctrl+Shift+n"); e.frames(1)
check("window key ignored: crew off", not e.shown() and e.logs("hotkey Ctrl+Shift+n ignored (crew off for UH-1H (Special page))"))
e.press("Ctrl+Shift+j"); e.frames(1)
check("the strip map still opens on its key", e.ev("SMWINDOW ~= nil and SMWINDOW.MapBox.visible") is True)
e.press("Ctrl+Shift+j"); e.frames(1)
e.run("TYPE = 'Mi-8MT'"); e.frames(5)
check("another aircraft (Mi-8, ticked) keeps its crew", e.crew_loads() == 1 and not e.logs("crew off for Mi-8MT"))
e.run("PAGEV.crewUH1H = true"); e.frames(3)
check("ticked again on the page -> config crewOn = true", e.ev("SAVED_CONFIG['UH-1H'].crewOn") is True)
e.run("HANDLER.onSimulationStop()"); e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(6)
check("next mission: the Copilot loads again", e.crew_loads() == 2
      and len([m for m in e.log() if m.endswith("crew off for UH-1H (Special page)")]) == 1)

print("== C2. Mosquito unticked: no Navigator, no MosquitoAuto (auto bomb panel)")
e = Env(make_root(sounds=SND))
e.run(OD_LUA); e.run("PAGEV.crewMosquito = false"); e.frames(3)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(1)
x0 = e.export_calls(); e.frames(8)
check("crew off for MosquitoFBMkVI logged, no Navigator sent",
      e.logs("crew off for MosquitoFBMkVI (Special page)") and e.scripts_sent() == [])
check("no cockpit reads (MosquitoAuto idle: it runs only with the player in a Mosquito with a crew)", e.export_calls() == x0)

print("== D. Multiplayer client")
_S = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "client_sandbox_test.py"), encoding="utf-8").read()
exec(_S[_S.index("CLIENT = r'''"):_S.index("\nfor key, typ, crew, glob, uid in PROFILES:")])   # CLIENT, PROFILES, errors()
for key, typ, crew_, glob, uid in PROFILES:
    if key != "OH-6A": continue
    root = E.make_root([key], sounds={key: ["a1.ogg"]})
    e = E.Env(root, run_hook=False)
    e.run(CLIENT)
    e.run(OD_LUA); e.run("PAGEV.crewOH6A = false")
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    e.frames(6)
    check(f"client {typ}: crew off logged, Copilot not loaded into the client's world",
          e.logs(f"crew off for {typ} (Special page)") and not e.logs("into this client's world"))
done()
