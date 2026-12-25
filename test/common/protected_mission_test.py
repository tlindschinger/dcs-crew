# Offline test for DCSCrew v1.25: a protected (encrypted) single-player mission. The mission Lua
# state is blocked (net.dostring_in('mission') -> "Invalid state name", success = false, as in
# Toni's Freeman's Folly log); the 'server' and 'export' states answer. The crew then runs in
# client mode (Common\Client) for this mission:
#   1. Mosquito: log lines (no autoexec.cfg hint), Navigator in the client world, wheel menu
#      received, no further 'mission' state calls, voices through playPreview, the client note
#      through the 'server' state's outText, MagVar gets its position from the client world,
#      no stand-down in single player, bomb panel from the hook (no flag 7701)
#   2. hook reload keeps client mode (no new 'mission' try); mission stop + a normal mission:
#      back to the mission state
#   3. UH-1H copilot the same way
#   4. another 'mission' failure: client mode too, the log keeps the autoexec.cfg hint;
#      the 'server' state blocked: its log line doesn't blame autoexec.cfg
#   5. multiplayer host: no forced client mode
# Stand-ins only, not DCS. Reuses the client stand-ins of client_sandbox_test.py.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)
from env import check, done

_src = open(os.path.join(HERE, "client_sandbox_test.py"), encoding="utf-8").read()
exec(_src.split("\nfor key, typ, crew, glob, uid in PROFILES:")[0])   # CLIENT, errors

SP = r'''
DCS.isMultiplayer = function() return MP == true end
DCS.isServer = function() return HOST == true end
MISSION_ERR = "Invalid state name"
SERVER_ERR = nil
DOSTRING = {}
net.dostring_in = function(s, c)
  DOSTRING[#DOSTRING+1] = s
  if s == "mission" and MISSION_ERR then return MISSION_ERR, false end
  if s == "server" and SERVER_ERR then return SERVER_ERR, false end
  if s == "export" then return "function", true end
  return py_dostring_in(s, c)
end
function count_state(s) local n = 0; for _, v in ipairs(DOSTRING) do if v == s then n = n + 1 end end; return n end
-- hook-side cockpit clicks (MosquitoAuto, client mode)
WDEV = {}
local base = Export
local dev = {}
function dev:performClickableAction(c, v) WDEV[#WDEV+1] = { dev = CUR_DEV, cmd = c, val = v, t = T } end
OVR = { GetDevice = function(id) CUR_DEV = id; return dev end,
        LoIsObjectExportAllowed = function() return true end,
        LoGetWorldObjects = function() return {} end }
Export = setmetatable({}, { __index = function(_, k) if OVR[k] then return OVR[k] end; return base[k] end })
function allframes(sec) local stop = T + sec; while T < stop - 1e-9 do T = T + 0.1; py_tick(T)
  for _, h in ipairs(CALLBACKS) do if h.onSimulationFrame then h.onSimulationFrame() end end end end
function allstart() for _, h in ipairs(CALLBACKS) do if h.onSimulationStart then h.onSimulationStart() end end end
'''


def sp_env(key, typ, uid, sounds=None, mp=False, host=False, mission_err="Invalid state name"):
    root = E.make_root([key], sounds={key: sounds or ["greeting.ogg", "a1.ogg"]})
    e = E.Env(root, run_hook=False)
    e.run(CLIENT)
    e.run(SP)
    e.run(f'MP = {"true" if mp else "false"}; HOST = {"true" if host else "false"}')
    e.run("MISSION_ERR = " + ("nil" if mission_err is None else repr(mission_err).replace("'", '"')))
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    e.run("allstart()")
    return e


print("== 1. Mosquito, protected single-player mission")
e = sp_env("Mosquito", "MosquitoFBMkVI", "101", sounds=["greeting.ogg", "bomb_panel_set.ogg", "a1.ogg"])
e.run("allframes(8)")
check("protected mission logged", e.logs("protected mission - crew in client mode (mission scripting blocked)"))
check("no autoexec.cfg hint for 'mission'", not [l for l in e.log() if "autoexec" in l and "mission" in l])
check("client mode on, forced for this mission", e.ev("CL().on()") is True and e.ev("CL().forced()") == "protected mission")
check("Navigator loaded into the client world", e.logs("loading Navigator into this client's world (Common\\Client, protected mission, no mission bridge)"))   # v1.36: says the bridge
check("v1.36: protected mission: 'mission bridge: not started - protected mission' logged", e.logs("mission bridge: not started - protected mission"))
check("Navigator global set in the world", e.ev("W().env and W().env.MOSQUITO_NAVIGATOR_LOADED ~= nil"))
check("status: on this PC (protected mission)", e.logs("on this PC (protected mission)"))
check("wheel menu received from the Navigator", e.logs("Navigator menu received"))
menu = e.ev("(CORE().menu())")
check("wheel menu has items", menu is not None and len(list(menu.values() if hasattr(menu, "values") else [])) > 0)
m1 = e.ev("count_state('mission')")
check(f"'mission' state tried twice only (MosquitoAuto self-test + the load) ({m1})", m1 == 2)
check("greeting through playPreview (single player)", [x for x in e.played() if x[1] == "greeting.ogg"])
note_out = " ".join(e.out())
check("client note through the 'server' state outText", "protected mission - crew running in client mode" in note_out)
check("client note not in the own box", not any("client mode" in r for r in e.ev("CL().messages.rows()").values()))
# a crew voice from the world goes through playPreview, not require('sound')
e.run("W().env.trigger.action.outSound('Sounds/Navigator/a1.ogg')")
e.run("allframes(2)")
check("crew voice through playPreview", [x for x in e.played() if x[1] == "a1.ogg"]
      and not [p for p in e.ev("CPLAYED").values() if p.name == "a1.ogg"])
# MagVar: position from the client world (flags 7710-7712), not "no position"
e.run("allframes(70)")
check("MosquitoMagVar loaded", e.logs("MosquitoMagVar") or e.logs("hook v1.3 loaded"))
check("MagVar got a position (magvar module tried)", e.logs("magvar module"))
check("no 'no position from the Navigator' warning", not e.logs("no position from the Navigator yet"))
check("Navigator position flag set in the client world", (e.ev("W().flags['7710']") or 0) != 0)
check("still no further 'mission' state call", e.ev("count_state('mission')") == m1)
# no stand-down in single player, even if LoIsOwnshipExportAllowed says false
e.run("FL.allow = false")
e.run("allframes(6)")
check("own-aircraft export off: no stand-down in single player", e.ev("W().up()") is True and e.ev("CL().down()") is False
      and not e.logs("stood down"))
e.run("FL.allow = true")
# bomb panel: the Navigator's request goes to MosquitoAuto, switches from the hook
res = e.ev("W().run([[local ok, why = DCSCREW_CLIENT_BOMB_PANEL(); return tostring(ok) .. ',' .. tostring(why)]])")
check(f"bomb panel request accepted ({res})", res == "true,nil")
e.run("allframes(4)")
check("switches pressed from the hook", e.ev("#WDEV") > 3)
check("bomb panel: client-mode start logged", e.logs("Bomb panel sequence started (client mode, protected mission"))
check("bomb panel: complete logged", e.logs("client mode (protected mission)"))
check("bomb panel: no 'mission' state click", e.ev("count_state('mission')") == m1)
check("flag 7701 not used", (e.ev("W().flags['7701']") or 0) == 0)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:5])

print("== 2. Hook reload, mission stop, a normal mission")
e.run("DCSCREW_LOADER.reload('test')")
e.run("allframes(6)")
check("after a reload: still client mode", e.ev("CL().forced()") == "protected mission")
check("after a reload: no new 'mission' try", e.ev("count_state('mission')") == m1)
check("after a reload: Navigator loaded again into the world", len(e.logs("loading Navigator into this client's world")) == 2)
e.run("HANDLER.onSimulationStop()")
check("mission stop: client mode off", e.ev("CL().forced()") is None and e.ev("CL().on()") is False)
e.run("MISSION_ERR = nil; HANDLER.onMissionLoadEnd()")
e.run("allframes(6)")
check("normal mission: crew script into the mission state", len(e.scripts_sent()) == 1 and e.ev("CL().on()") is False)

print("== 3. UH-1H copilot, protected single-player mission")
e = sp_env("UH-1H", "UH-1H", "102")
e.run("allframes(8)")
check("UH-1H: protected mission logged", e.logs("protected mission - crew in client mode (mission scripting blocked)"))
check("UH-1H: copilot in the client world", e.ev("W().env and W().env.HUEY_COPILOT_LOADED ~= nil"))
check("UH-1H: wheel menu received", e.logs("Copilot menu received"))
check("UH-1H: no errors", not errors(e))

print("== 4. Other failures")
e = sp_env("UH-1H", "UH-1H", "102", mission_err="not allowed")
e.run("allframes(8)")
check("other 'mission' failure: autoexec.cfg hint kept, client mode",
      e.logs("check autoexec.cfg allows \"mission\"; crew in client mode for this mission") and e.ev("CL().on()") is True)
check("other failure: copilot runs in the world", e.ev("W().env and W().env.HUEY_COPILOT_LOADED ~= nil"))
root = E.make_root(["UH-1H"], sounds={"UH-1H": ["a1.ogg"]})
e = E.Env(root, run_hook=False)
e.run(CLIENT); e.run(SP)
e.run('MP = false; HOST = false; SERVER_ERR = "Invalid state name"; TYPE = "UH-1H"; UNIT_ID = "102"')
e.load_hook()
e.run("HANDLER.onMissionLoadEnd()")
e.run("allframes(4)")
srv = e.logs("net.dostring_in('server') failed")
check(f"'server' blocked: no autoexec.cfg hint ({srv[:1]})", srv and "this mission blocks the 'server' state" in srv[0]
      and "autoexec" not in srv[0])

print("== 5. Multiplayer host: no forced client mode")
e = sp_env("UH-1H", "UH-1H", "102", mp=True, host=True)
e.run("allframes(6)")
check("host: client mode not forced", e.ev("CL().on()") is False and not e.logs("protected mission - crew in client mode"))
check("host: not loaded logged, no autoexec hint for Invalid state name",
      e.logs("Copilot not loaded: net.dostring_in('mission') failed: Invalid state name")
      and not [l for l in e.logs("Copilot not loaded") if "autoexec" in l])

done()
