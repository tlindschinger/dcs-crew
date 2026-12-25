# Offline test for DCSCrew v1.24: the crew on a multiplayer CLIENT, the new parts
#   1. object export allowed (LoIsObjectExportAllowed): moving ships listed with live position,
#      heading from the object, speed from two samples; other aircraft through coalition.getGroups
#      -> the copilot's "Enemy aircraft" call; a missile closing on us -> "Taking fire"
#   2. object export not allowed: v1.23 behaviour (no moving ships, no other units), reason logged
#   3. airfield starting sides from the mission file (minizip "warehouses"), captures note
#   4. Mosquito bomb panel on a client: the Navigator's request goes straight to MosquitoAuto,
#      switches pressed from the hook with GetDevice():performClickableAction in the
#      mosquito_bomb_panel.lua order, nothing before Flags.Born, voice through the client queue
#   5. stood down (own-aircraft export off): no greeting, crew commands answer
#      "Crew stood down on this server", strip map key still works
#   6. single player unchanged (flag 7701 route)
# Stand-ins only, not DCS. Reuses the client stand-ins of client_sandbox_test.py.
import os, sys, re
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
from env import check, done

_src = open(os.path.join(HERE, "client_sandbox_test.py"), encoding="utf-8").read()
exec(_src.split("\nfor key, typ, crew, glob, uid in PROFILES:")[0])   # CLIENT, client_env, errors

EXTRA = r'''
-- world objects (LoGetWorldObjects) and object export switch
OBJ = { allow = true, list = {} }
WDEV = {}
local base = Export
local dev = {}
function dev:performClickableAction(c, v) WDEV[#WDEV+1] = { dev = CUR_DEV, cmd = c, val = v, born = FL.born, t = T } end
OVR = {
  LoIsObjectExportAllowed = function() return OBJ.allow end,
  LoGetWorldObjects = function() OBJ.reads = (OBJ.reads or 0) + 1; return OBJ.list end,
  LoGetPlayerPlaneId = function() return 1000 end,
  GetDevice = function(id) CUR_DEV = id; return dev end,
}
Export = setmetatable({}, { __index = function(_, k) if OVR[k] then return OVR[k] end; return base[k] end })
-- objects move every tick
function obj_tick()
  for _, o in pairs(OBJ.list) do
    if o.v then o.Position.x = o.Position.x + o.v.x * 0.1; o.Position.y = o.Position.y + (o.v.y or 0) * 0.1
                o.Position.z = o.Position.z + o.v.z * 0.1 end
  end
end
local oldtick = py_tick
py_tick = function(t) oldtick(t); obj_tick() end
-- every registered handler (the core's dispatcher + the stand-alone hooks: MosquitoAuto)
function allframes(sec) local stop = T + sec; while T < stop - 1e-9 do T = T + 0.1; py_tick(T)
  for _, h in ipairs(CALLBACKS) do if h.onSimulationFrame then h.onSimulationFrame() end end end end
function allstart() for _, h in ipairs(CALLBACKS) do if h.onSimulationStart then h.onSimulationStart() end end end
'''


def env2(key, typ, uid, sounds=None, allow_obj=True, allow_own=True, born=True, objects=None, minizip=None):
    root = E.make_root([key], sounds={key: sounds or ["a1.ogg"]})
    e = E.Env(root, run_hook=False)
    e.run(CLIENT)
    e.run(EXTRA)
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"; FL.born = {"true" if born else "false"}; '
          f'OBJ.allow = {"true" if allow_obj else "false"}; FL.allow = {"true" if allow_own else "false"}')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    if objects: e.run(objects)
    if minizip: e.run(minizip)
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd(); allstart()")
    return e


SHIP = '''OBJ.list[501] = { Name = "Stennis", UnitName = "CVN Moving", GroupName = "CVG", CoalitionID = 2,
  Position = { x = -80000, y = 0, z = 0 }, Heading = math.rad(90), Pitch = 0, Bank = 0,
  Type = { level1 = 3, level2 = 12 }, v = { x = 0, z = 10 } }'''
BANDIT = '''OBJ.list[601] = { Name = "Bf-109K-4", UnitName = "Bandit-1", GroupName = "Bandits", CoalitionID = 1,
  Position = { x = FL.x + 3000, y = FL.y + 50, z = FL.z }, Heading = math.pi, Type = { level1 = 1, level2 = 1 },
  v = { x = 0, z = 0 } }
OBJ.list[1000] = { Name = TYPE, UnitName = "Heli-1-1", CoalitionID = 2, Position = { x = 0, y = 0, z = 0 },
  Type = { level1 = 1, level2 = 2 } }'''

print("== 1. Object export allowed: moving ships, other aircraft, missiles")
e = env2("UH-1H", "UH-1H", "102", objects=SHIP + "\n" + BANDIT)
e.frames(6)
r = lambda code: e.ev(f'W().run([[{code}]])')
check("world up", e.ev("W().up()") is True)
check("object export allowed logged", e.logs("object export allowed - other units, missiles and moving ships"))
names = r("local t = {}; for _, ab in ipairs(coalition.getAirbases(2)) do t[#t+1] = ab:getName() end; return table.concat(t, ',')")
check(f"moving carrier listed as an airbase ({names})", "CVN Moving" in names.split(",") and "CVN Parked" in names.split(","))
check("moving ship listing logged", e.logs("moving ship CVN Moving listed - position, heading and speed from object export"))
p = r("local p = Airbase.getByName('CVN Moving'):getPoint(); return string.format('%.0f,%.0f', p.x, p.z)")
zs = e.ev("OBJ.list[501].Position.z")
check(f"ship position live from the object ({p})", p.split(",")[0] == "-80000" and abs(float(p.split(",")[1]) - zs) < 15)
hd = r("local q = Airbase.getByName('CVN Moving'):getPosition(); return string.format('%.0f', math.deg(math.atan2(q.x.z, q.x.x)))")
check(f"ship heading from the object ({hd} deg)", hd == "90")
v = r("local v = Airbase.getByName('CVN Moving'):getVelocity(); return string.format('%.1f,%.1f', v.x, v.z)")
check(f"ship speed from two samples ({v} m/s)", v == "0.0,10.0")
check("parked ship: zero velocity", r("local v = Airbase.getByName('CVN Parked'):getVelocity(); return v.x .. ',' .. v.z") == "0,0")
g = r("local t = {}; for _, g in ipairs(coalition.getGroups(1, Group.Category.AIRPLANE)) do for _, u in ipairs(g:getUnits()) do t[#t+1] = u:getName() .. ':' .. u:getTypeName() .. ':' .. tostring(u:inAir()) end end; return table.concat(t, ',')")
check(f"enemy aircraft through coalition.getGroups ({g})", g == "Bandit-1:Bf-109K-4:true")
check("own aircraft not among the objects' groups",
      r("local n = 0; for _, g in ipairs(coalition.getGroups(2)) do for _, u in ipairs(g:getUnits()) do if u:getName() == 'Heli-1-1' then n = n + 1 end end end; return n") == "1")
check("Unit.getByName finds another unit", r("return Unit.getByName('Bandit-1'):getCoalition()") == "1")
e.frames(6)
msgs = " | ".join(e.ev("CL().messages.rows()").values())
check(f"copilot calls the enemy aircraft", e.logs("Copilot: Enemy aircraft, 11 o'clock"))
# a missile from the red side, aimed at us
e.run('''local me = FL
OBJ.list[701] = { Name = "SA-2 V-750", UnitName = "", CoalitionID = 1, Position = { x = me.x + 6000, y = me.y, z = me.z },
  Heading = math.pi, Type = { level1 = 4, level2 = 4 }, v = { x = -600 + FL.vx, y = 0, z = FL.vz } }''')
e.frames(4)
msgs = " | ".join(e.ev("CL().messages.rows()").values())
check("missile closing on us: shot event logged", e.logs("closing on us"))
check(f"copilot: Taking fire", e.logs("Copilot: Taking fire"))
n1 = len(e.logs("closing on us"))
e.frames(3)
check("each missile only once", len(e.logs("closing on us")) == n1 == 1)
# a friendly missile (own side) is not a threat
e.run('''OBJ.list[702] = { Name = "AIM-9", CoalitionID = 2, Position = { x = FL.x + 4000, y = FL.y, z = FL.z },
  Type = { level1 = 4, level2 = 4 }, v = { x = -700 + FL.vx, y = 0, z = FL.vz } }''')
e.frames(4)
check("own-side missile: no shot event", len(e.logs("closing on us")) == 1)
notes = " ".join(e.ev("W().notes()").values())
check(f"client note: threat calls aircraft and missiles only", "aircraft and missiles" in notes)
check("objects read about once a second (not every frame)", e.ev("OBJ.reads") < 30)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:5])

print("== 2. Object export not allowed: as v1.23, and why")
e = env2("UH-1H", "UH-1H", "102", allow_obj=False, objects=SHIP + "\n" + BANDIT)
e.frames(6)
r = lambda code: e.ev(f'W().run([[{code}]])')
names = r("local t = {}; for _, ab in ipairs(coalition.getAirbases(2)) do t[#t+1] = ab:getName() end; return table.concat(t, ',')")
check(f"moving ship not listed ({names})", "CVN Moving" not in names)
check("reason logged (server doesn't allow object export)",
      e.logs("moving ships not listed (this server doesn't allow object export): CVN Moving"))
check("no enemy groups", r("return #coalition.getGroups(1)") == "0")
check("no-threat reason logged", e.logs("other units not visible (this server doesn't allow object export) - no threat calls"))
check("LoGetWorldObjects never read", not e.ev("OBJ.reads"))
notes = " ".join(e.ev("W().notes()").values())
check(f"client note says why", "no threat calls, moving ships not listed (this server doesn't allow object export)" in notes)
check("no errors", not errors(e))

print("== 3. Airfield starting sides from the mission file")
MZ = r'''MIZ_OPENED = {}
DCS.getMissionFilename = function() return "C:/Temp/DCS/Mission/net.miz" end
package.preload["minizip"] = function() return { unzOpen = function(p)
  MIZ_OPENED[#MIZ_OPENED+1] = p
  local files = { "mission", "warehouses", "options" }
  local i = 1
  return { unzGoToFirstFile = function() i = 1; return true end,
           unzGetCurrentFileName = function() return files[i] end,
           unzGoToNextFile = function() i = i + 1; return files[i] ~= nil end,
           unzReadAllCurrentFile = function() if files[i] == "warehouses" then
             return 'warehouses = { airports = { [21] = { coalition = "RED" } }, warehouses = {} }' end; return "" end,
           unzClose = function() end } end } end'''
e = env2("UH-1H", "UH-1H", "102", minizip=MZ)
e.frames(5)
r = lambda code: e.ev(f'W().run([[{code}]])')
check("Kutaisi red from the mission file", r("return Airbase.getByName('Kutaisi'):getCoalition()") == "1")
check("not in our divert list (blue airbases)", "Kutaisi" not in r("local t = {}; for _, ab in ipairs(coalition.getAirbases(2)) do t[#t+1] = ab:getName() end; return table.concat(t, ',')"))
check("source + captures note logged", e.logs("airfield starting sides from the mission file (captures during the mission are not seen on a client)"))
check("mission file opened with minizip", e.ev("MIZ_OPENED[1]") == "C:/Temp/DCS/Mission/net.miz")
notes = " ".join(e.ev("W().notes()").values())
check("client note: sides as at mission start", "airfield sides as at mission start (captures not seen)" in notes)
e = env2("UH-1H", "UH-1H", "102")
e.frames(5)
check("no minizip: logged, fields listed as ours", e.logs("airfield sides: not in the mission file")
      and e.logs("airfield sides unknown on this client"))

print("== 4. Mosquito bomb panel on a client")
e = env2("Mosquito", "MosquitoFBMkVI", "101", sounds=["bomb_panel_set.ogg", "a1.ogg"])
e.run("allframes(6)")
check("Navigator up in the client world", e.ev("W().env and W().env.MOSQUITO_NAVIGATOR_LOADED ~= nil"))
check("world gives DCSCREW_CLIENT_BOMB_PANEL", e.ev("type(W().env.DCSCREW_CLIENT_BOMB_PANEL)") == "function")
check("MosquitoAuto published DCSCREW_MOSQUITO_BOMB_PANEL", e.ev("type(DCSCREW_MOSQUITO_BOMB_PANEL)") == "function")
res = e.ev("W().run([[local ok, why = DCSCREW_CLIENT_BOMB_PANEL(); return tostring(ok) .. ',' .. tostring(why)]])")
check(f"request accepted ({res})", res == "true,nil")
e.run("allframes(3)")
seq = [(w.dev, w.cmd, w.val) for w in e.ev("WDEV").values()]
PANEL = os.path.join(E.TOP, "mod/Mods/Services/DCSCrew/Aircraft/Mosquito/MosquitoAuto/mosquito_bomb_panel.lua")
want_s = e.ev(f"(function() local M = dofile([[{PANEL}]]); local t = {{}}; for _, st in ipairs(M.sequence) do t[#t+1] = st[2] .. '/' .. st[3] .. '/' .. st[4] end; return table.concat(t, ',') end)()")
want = [tuple(int(x) for x in st.split("/")) for st in want_s.split(",")]
check(f"switches pressed from the hook in the panel file's order ({len(seq)} of {len(want)})", seq == want)
ts = [w.t for w in e.ev("WDEV").values()]
check("one step at a time (not all in one frame)", len(set(ts)) > 3)
check("all pressed after Born", all(w.born for w in e.ev("WDEV").values()))
check("no net.dostring_in (no mission / export state)", e.ev("#DOSTRING") == 0)
check("ready line for a client logged", e.logs("Ready (multiplayer client"))
check("flag 7701 not used", (e.ev("W().flags['7701']") or 0) == 0)
check("sequence complete logged (client)", [l for l in e.ev("LOG").values() if "Bomb panel sequence complete" in l and "multiplayer client" in l])
check("'bomb panel set up complete' through the client sound queue",
      any(p.name == "bomb_panel_set.ogg" for p in e.ev("CPLAYED").values()))
check("setup-complete text in the client box", "Bomb panel setup complete" in " ".join(e.ev("CL().messages.rows()").values()))
# v1.45 (Toni, 20 Dec): Stop Bomb Run closes the bomb doors - on a client through the same request, "close"
n0 = e.ev("#WDEV")
res = e.ev("W().run([[local ok, why = DCSCREW_CLIENT_BOMB_PANEL('close'); return tostring(ok) .. ',' .. tostring(why)]])")
e.run("allframes(3)")
last = [(w.dev, w.cmd, w.val) for w in e.ev("WDEV").values()][n0:]
check(f"v1.45 close request accepted ({res}): bomb doors lever release, up, release, up, release on 17 / 3001 ({last})", res == "true,nil" and last == [(17, 3001, 0), (17, 3001, 1), (17, 3001, 0), (17, 3001, 1), (17, 3001, 0)])
check("v1.45 doors closing logged, no 'bomb panel set up' this time", e.logs("Bomb doors lever up - doors closing")
      and len([p for p in e.ev("CPLAYED").values() if p.name == "bomb_panel_set.ogg"]) == 1)
# a close asked for while the panel sequence still runs: after it
e.run("W().run([[DCSCREW_CLIENT_BOMB_PANEL()]])"); n1 = e.ev("#WDEV")
res = e.ev("W().run([[local ok = DCSCREW_CLIENT_BOMB_PANEL('close'); return tostring(ok)]])")
e.run("allframes(4)")
after = [(w.dev, w.cmd, w.val) for w in e.ev("WDEV").values()][n1:]
check(f"v1.45 close during the panel sequence: waits, then lever down x2 (open) and up x2 (close) last ({len(after)} clicks)", res == "true"
      and after[-5:] == [(17, 3001, 0), (17, 3001, 1), (17, 3001, 0), (17, 3001, 1), (17, 3001, 0)] and after.count((17, 3001, 1)) == 2 and after.count((17, 3001, -1)) == 2)
navsrc = open(os.path.join(E.TOP, "mod/Mods/Services/DCSCrew/Aircraft/Mosquito/Mosquito_NavigatorAI.lua"), encoding="utf-8").read()
check("v1.45 Navigator: Stop Bomb Run asks for the close (client 'close', flag 7701 = 2 otherwise)",
      'pcall(direct, "close")' in navsrc and "trigger.action.setUserFlag(BOMB_PANEL_FLAG, 2)" in navsrc)
check("Navigator: client request first, flag 7701 otherwise",
      'rawget(_G, "DCSCREW_CLIENT_BOMB_PANEL")' in navsrc and "trigger.action.setUserFlag(BOMB_PANEL_FLAG, 1)" in navsrc)
check("mission copy of the Navigator identical",
      navsrc == open(os.path.join(E.TOP, "mission/Mosquito_NavigatorAI.lua"), encoding="utf-8").read())
# not born: nothing pressed
e = env2("Mosquito", "MosquitoFBMkVI", "101", sounds=["bomb_panel_set.ogg"], born=False)
e.run("allframes(6)")
res = e.ev("W() and W().up() and W().run([[local ok, why = DCSCREW_CLIENT_BOMB_PANEL(); return tostring(ok) .. ',' .. tostring(why)]])")
e.run("allframes(3)")
check(f"not born: refused ({res}), nothing pressed", res == "false,the aircraft isn't ready yet" and e.ev("#WDEV") == 0)
check("not born: logged", e.logs("aircraft isn't born yet (Flags.Born) - nothing pressed"))
# another aircraft type reported by Export: refused
e = env2("Mosquito", "MosquitoFBMkVI", "101", sounds=["a1.ogg"])
e.run("allframes(6)")
e.run("TYPE_SAVE = TYPE; OVR.LoGetSelfData = function() return { Name = 'P-51D', Flags = { Born = true }, Position = { x = 0, y = 0, z = 0 } } end")
res = e.ev("W().run([[local ok, why = DCSCREW_CLIENT_BOMB_PANEL(); return tostring(ok) .. ',' .. tostring(why)]])")
check(f"not a Mosquito: refused ({res})", res == "false,Mosquito only" and e.ev("#WDEV") == 0)

print("== 5. Stood down (own-aircraft export off): no greeting, commands answer")
e = env2("UH-1H", "UH-1H", "102", sounds=["greeting.ogg", "a1.ogg"], allow_own=False)
e.frames(6)
check("stood down", e.ev("CL().blocked()") is not None)
check("no greeting played", not any(p.name == "greeting.ogg" for p in e.ev("CPLAYED").values())
      and not [x for x in e.played() if x[1] == "greeting.ogg"])
check("greeting skipped logged", e.logs("greeting skipped - crew stood down on this server"))
# window commands: tune box, reference altitude Set, a menu slice
e.run("WINDOW.MenuBox.EditFreq:setText('5.5'); WINDOW.MenuBox.BtnTune:click()")
check("tune: logged as not run", e.logs("crew command (tune) not run: crew stood down on this server"))
check("tune: no cockpit access", (e.ev("EXPORT_CALLS.GetDevice") or 0) == 0)
check("client box: Crew stood down on this server", "Crew stood down on this server" in " ".join(e.ev("CL().messages.rows()").values()))
if e.ev("WINDOW.MenuBox.BtnRefSet"):
    e.run("WINDOW.MenuBox.BtnRefSet:click()")
    check("reference altitude Set: not run", e.logs("crew command (reference altitude) not run"))
# strip map key still works (not a crew command)
check("hotkeys for the strip map aren't gated (code path)",
      "if why and (sm or xh) and prof" in open(os.path.join(E.TOP, "mod/Mods/Services/DCSCrew/Common/DCSCrew_core.lua"), encoding="utf-8").read())
e.run("FL.allow = true")
e.frames(6)
check("export allowed again: crew back", e.ev("W().up()") is True)
e.run("WINDOW.MenuBox.BtnTune:click()")
check("commands run again (no new stand-down reply)", len(e.logs("crew command (tune) not run")) == 1)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:5])

print("== 6. Single player unchanged")
root = E.make_root(["Mosquito"], sounds={"Mosquito": ["greeting.ogg"]})
s = E.Env(root)
s.run('TYPE = "MosquitoFBMkVI"; HANDLER.onMissionLoadEnd()')
s.frames(4)
check("SP: greeting plays", [x for x in s.played() if x[1] == "greeting.ogg"])
check("SP: no DCSCREW_CLIENT_BOMB_PANEL in the mission", s.mission.eval("DCSCREW_CLIENT_BOMB_PANEL") is None)
check("SP: client down() false", s.ev("DCSCREW_LOADER.state.core.client().down()") is False)

done()
