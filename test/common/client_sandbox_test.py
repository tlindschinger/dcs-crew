# Offline test for DCSCrew v1.23: the crew on a multiplayer CLIENT (Common\Client).
# Each crew script (Navigator, UH-1H / Mi-8 / OH-6A copilots) runs unmodified in the
# client's world (Common\Client\ClientWorld.lua) inside the hook state, with fake Export
# data (a short flight), a fake terrain module and a mission table.
#   1. per profile: loaded into the client world, never net.dostring_in; menu arrives;
#      a short flight (own unit stand-ins); sounds through require('sound').playSound,
#      queued by clip length (no overlap); messages in the client box
#   2. no cockpit write before LoGetSelfData().Flags.Born (getDevice / Export view / MosquitoAuto)
#   3. own-aircraft export off: stand-down with a note, back when allowed again
#   4. slot change (own id) -> fresh world; another player's slot change -> nothing; mission stop
#   5. stand-ins: coord, land, atmosphere, airbases + runways, ATC "server" code, MagVar route
#   6. single player unchanged: the mission state through net.dostring_in, playPreview
# Stand-ins only, not DCS.
import shutil, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)
from env import check, done

CLIENT = r'''
DCS.isMultiplayer = function() return true end
DCS.isServer = function() return false end
UNIT_ID = "101"
DCS.getPlayerUnit = function() return UNIT_ID end
DOSTRING = {}
net.dostring_in = function(s, c) DOSTRING[#DOSTRING+1] = s; return "", false end
net.get_my_player_id = function() return 2 end
net.get_player_info = function(id, k) local t = {name = "Toni", side = 2, slot = UNIT_ID}; if k then return t[k] end; return t end
local function unit(id, name, typ, x, y)
  return { unitId = id, name = name, type = typ, x = x, y = y, payload = { fuel = 600 } }
end
MISSION = { mission = {
  theatre = "Caucasus", start_time = 43200, date = { Year = 1944, Month = 6, Day = 6 },
  weather = { season = { temperature = 15 }, qnh = 760,
              wind = { atGround = { speed = 2, dir = 90 }, at2000 = { speed = 10, dir = 90 }, at8000 = { speed = 20, dir = 90 } } },
  triggers = { zones = {} },
  coalition = {
    blue = { country = { { id = 2,
      plane = { group = { { name = "Own-1", groupId = 11, units = { unit(101, "Own-1-1", "MosquitoFBMkVI", -5000, 1000) },
        route = { points = { { x = -5000, y = 1000, alt = 300, type = "TakeOff", speed = 80, name = "Start" },
                             { x = 20000, y = 15000, alt = 900, type = "Turning Point", speed = 80, name = "WP1" },
                             { x = 40000, y = 30000, alt = 900, type = "Turning Point", speed = 80, name = "Target" } } } } } },
      helicopter = { group = { { name = "Heli-1", groupId = 12, units = { unit(102, "Heli-1-1", "UH-1H", -5000, 1000) },
        route = { points = { { x = -5000, y = 1000, alt = 300, type = "TakeOff", speed = 50 },
                             { x = 5000, y = 9000, alt = 300, type = "Turning Point", speed = 50, name = "LZ" } } } } } },
      static = { group = { { units = { { unitId = 301, name = "FARP London", type = "FARP", category = "Heliports", x = 3000, y = 3000 } } } } },
      ship = { group = { { route = { points = { { x = 0, y = 0, speed = 0 } } },
                           units = { { unitId = 401, name = "CVN Parked", type = "CVN_71", x = -90000, y = 0, heading = 0.5 } } },
                         { route = { points = { { x = 0, y = 0, speed = 10 }, { x = 9000, y = 0, speed = 10 } } },
                           units = { { unitId = 402, name = "CVN Moving", type = "Stennis", x = -80000, y = 0 } } } } },
    } } },
  },
} }
DCS.getCurrentMission = function() return MISSION end
DCS.getPlayerUnitType = function() return TYPE end
-- terrain (hook module): flat 100 m, one airdrome with a runway
TERRAIN_CALLS = 0
package.preload["terrain"] = function() return {
  GetHeight = function(x, z) TERRAIN_CALLS = TERRAIN_CALLS + 1; if x > 60000 then return 900 end; return 100 end,
  GetTerrainConfig = function(k) if k == "Airdromes" then return {
      [21] = { reference_point = { x = -1000, y = 2000 }, display_name = "Kutaisi", roadnet = "kutaisi.rn" } } end end,
  getRunwayList = function(rn) return { { course = -math.rad(75), length = 2500, width = 50, position = { x = -1000, y = 100, z = 2000 } } } end,
  convertMetersToLatLon = function(x, z) return 42 + x / 111000, 41 + z / 82000 end,
  convertLatLonToMeters = function(lat, lon) return (lat - 42) * 111000, (lon - 41) * 82000 end,
} end
-- the flight
FL = { x = -5000, y = 300, z = 1000, hdg = 0.6, vx = 50, vy = 0, vz = 30, agl = 200, fuel = 450, born = true, allow = true }
WRITES = {}
local function count(name) EXPORT_CALLS[name] = (EXPORT_CALLS[name] or 0) + 1 end
local device = setmetatable({}, { __index = function(_, k) return function() count("device:" .. k)
  if k == "performClickableAction" then WRITES[#WRITES+1] = { k = k, born = FL.born } end; return 0 end end })
local values = {
  LoGetSelfData = function() if not FL.allow then return nil end
    return { Name = TYPE, Heading = FL.hdg, Pitch = 0.02, Bank = 0.1, Position = { x = FL.x, y = FL.y, z = FL.z },
             LatLongAlt = { Lat = 42, Long = 41, Alt = FL.y }, Flags = { Born = FL.born } } end,
  LoIsOwnshipExportAllowed = function() return FL.allow end,
  LoGetVectorVelocity = function() return { x = FL.vx, y = FL.vy, z = FL.vz } end,
  LoGetAltitudeAboveGroundLevel = function() return FL.agl end,
  LoGetAltitudeAboveSeaLevel = function() return FL.y end,
  LoGetTrueAirSpeed = function() return 60 end, LoGetIndicatedAirSpeed = function() return 58 end,
  LoGetVectorWindVelocity = function() return { x = 1, y = 0, z = -3 } end,
  LoGetEngineInfo = function() return { fuel_internal = FL.fuel, RPM = { left = 80, right = 80 } } end,
  LoGetPayloadInfo = function() return { Stations = { { CLSID = "{BOMB_500}", count = 2, weapon = { level1 = 4, level2 = 5 } } } } end,
  GetDevice = function() return device end,
  LoSetCommand = function() WRITES[#WRITES+1] = { k = "LoSetCommand", born = FL.born } end,
}
Export = setmetatable({}, { __index = function(_, k)
  return function(...) count(k); local f = values[k]; if f then return f(...) end; return 0 end end })
-- sound module (require('sound')): playSound + getWaveInfo (1.0 s per clip here)
CPLAYED = {}
package.preload["sound"] = function() return {
  playSound = function(p) CPLAYED[#CPLAYED+1] = { t = T, name = p:match("[^\\]+$"), path = p } end,
  getWaveInfo = function(p) return { duration = 1.0 } end } end
-- dxgui stand-ins for the client message box
local function wdg() local w = { visible = false, text = "", kids = {} }
  function w:setBounds(x, y, ww, hh) self.b = { x, y, ww, hh } end
  function w:setText(t) self.text = t end
  function w:setVisible(v) self.visible = v end
  function w:getVisible() return self.visible end
  function w:getSkin() return { skinData = { params = {}, states = { released = { { text = {} } } } } } end
  function w:setSkin(s) self.skin = s end
  function w:setHasCursor() end
  function w:insertWidget(c) self.kids[#self.kids+1] = c end
  return w end
package.preload["Window"] = function() return { new = function() MSGWIN = wdg(); return MSGWIN end } end
package.preload["Static"] = function() return { new = function() return wdg() end } end
-- a short flight: the aircraft moves every frame
function py_tick(t) FL.x = FL.x + FL.vx * 0.1; FL.z = FL.z + FL.vz * 0.1; FL.y = FL.y + FL.vy * 0.1 end
function CORE() return DCSCREW_LOADER.state.core end
function CL() return CORE().client() end
function W() return CL().world end
function NSTR(t) local n = 0; for _ in pairs(t or {}) do n = n + 1 end; return n end
'''

PROFILES = [
    # key, type, crew, global, unit id, sound folder
    ("Mosquito", "MosquitoFBMkVI", "Navigator", "MOSQUITO_NAVIGATOR_LOADED", "101"),
    ("UH-1H", "UH-1H", "Copilot", "HUEY_COPILOT_LOADED", "102"),
    ("Mi-8MT", "Mi-8MT", "Copilot", "MI8_COPILOT_LOADED", "102"),
    ("OH-6A", "OH-6A", "Copilot", "OH6_COPILOT_LOADED", "102"),
]


def client_env(key, typ, uid, born=True):
    root = E.make_root([key], sounds={key: ["a1.ogg", "a2.ogg", "a3.ogg"]})
    e = E.Env(root, run_hook=False)
    e.run(CLIENT)
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"; FL.born = {"true" if born else "false"}')
    # the mission table's unit type follows the profile
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    return e


def errors(e):
    # v1.23 merge: the wheel is always built now (boxes removed); its picture methods are tried in
    # turn and a method that fails in these stand-ins is logged ("menu wheel: picture method N failed")
    # v1.28: the strip map's clock window shows at mission load; its picture methods likewise
    return [l for l in e.log() if (("error" in l.lower() and "env.error" not in l) or "attempt to" in l)
            and "menu wheel: picture method" not in l and "strip map: picture method" not in l]


for key, typ, crew, glob, uid in PROFILES:
    print(f"== 1. {key}: {crew} on a multiplayer client")
    e = client_env(key, typ, uid)
    e.frames(6)
    check(f"{key}: crew script loaded into the client world", e.logs(f"loading {crew} into this client's world"))
    check(f"{key}: crew script global set in the world ({glob})", e.ev(f"W().env and W().env.{glob} ~= nil"))
    check(f"{key}: no net.dostring_in on the client", e.ev("#DOSTRING") == 0)
    check(f"{key}: status says on this PC", e.logs("on this PC (multiplayer client)"))
    check(f"{key}: crew menu received through the flags", e.logs(f"{crew} menu received"))
    # v1.28: one key for the window and the menu on the client too
    e.press("Ctrl+v"); e.frames(0.3)
    check(f"{key}: v1.28 Window key shows the window on the menu with the keyboard highlight",
          e.shown() and e.ev("WINDOW.MenuBox.visible") and bool(e.ev("WINDOW.MenuBox.Menu1.text"))
          and e.ev("WINDOW.hot['d']") is not None and (e.press("d") or e.frames(0.2) or True)
          and e.logs("hotkey d pressed (navnext)") and e.ev("WINDOW.MenuBox.visible"))
    e.press("Ctrl+v"); e.frames(0.3)
    check(f"{key}: v1.28 pressed again it hides the window", not e.shown())
    check(f"{key}: world up, own unit = mission unit", e.ev("W().env.world.getPlayer():getName()") ==
          ("Own-1-1" if uid == "101" else "Heli-1-1"))
    check(f"{key}: client note shown (what isn't available)",
          any("multiplayer client" in r for r in e.ev("CL().messages.rows()").values()))
    check(f"{key}: timers running in the world", e.ev("W().timerCount()") > 0)
    # short flight: position follows Export, the crew keeps running
    e.frames(20)
    p = e.ev("W().env.world.getPlayer():getPoint()")
    check(f"{key}: own point follows LoGetSelfData", abs(p.x - e.ev("FL.x")) < 1e-6 and abs(p.z - e.ev("FL.z")) < 1e-6)
    check(f"{key}: in the air at 200 m AGL", e.ev("W().env.world.getPlayer():inAir()") is True)
    check(f"{key}: getFuel = 450 / 600 kg (payload fuel as full)", abs(e.ev("W().env.world.getPlayer():getFuel()") - 0.75) < 1e-6)
    check(f"{key}: route from the mission (mist.getGroupRoute)",
          e.ev(f"NSTR(W().env.mist.getGroupRoute('{'Own-1' if uid == '101' else 'Heli-1'}'))") >= 2)
    # sounds: outSound in the world -> hook queue -> require('sound').playSound, by clip length
    t0 = e.ev("T")
    e.run("for _, n in ipairs({'a1', 'a2', 'a3'}) do W().env.trigger.action.outSound('Sounds/Copilot/' .. n .. '.ogg') end")
    e.frames(5)
    played = [(p.t, p.name) for p in e.ev("CPLAYED").values() if p.t >= t0]
    names = [n for _, n in played if n.startswith("a")]
    check(f"{key}: three clips played through playSound {names}", names == ["a1.ogg", "a2.ogg", "a3.ogg"])
    ts = [t for t, n in played if n.startswith("a")]
    check(f"{key}: no overlap (>= 1.0 s getWaveInfo length apart)", len(ts) == 3 and all(b - a >= 1.0 - 1e-6 for a, b in zip(ts, ts[1:])))
    check(f"{key}: playPreview not used on the client", not [x for x in e.played() if x[1].startswith("a")])
    check(f"{key}: getWaveInfo result logged once", len(e.logs("client sound: getWaveInfo(")) == 1)
    # messages: the crew's outTextForUnit goes to the client box
    e.run("W().env.trigger.action.outTextForUnit(102, 'Copilot: test line', 5)")
    e.frames(0.3)
    check(f"{key}: outTextForUnit shown in the client box", "Copilot: test line" in " ".join(e.ev("CL().messages.rows()").values()))
    check(f"{key}: no errors in the log", not errors(e))
    if errors(e): print("    ", errors(e)[:5])

print("== 2. No cockpit write before Flags.Born")
e = client_env("UH-1H", "UH-1H", "102", born=False)
e.frames(5)
check("not born: no GetDevice / LoSetCommand reached Export", e.ev("(EXPORT_CALLS.GetDevice or 0) + (EXPORT_CALLS.LoSetCommand or 0)") == 0)
check("not born: getDevice gives nil", e.ev("(CORE().cockpit())(25) == nil"))
e.run("local _, ex = CORE().cockpit(); ex.LoSetCommand(2001, 0.5); ex.GetDevice(25)")
check("not born: Export view calls go nowhere", e.ev("#WRITES") == 0 and e.ev("(EXPORT_CALLS.GetDevice or 0)") == 0)
check("not born: waiting logged", e.logs("cockpit writes wait until the aircraft is born"))
e.run("FL.born = true")
e.frames(0.3)
check("born: getDevice gives the device", e.ev("(CORE().cockpit())(25) ~= nil"))
e.run("local _, ex = CORE().cockpit(); ex.LoSetCommand(2001, 0.5)")
check("born: LoSetCommand reaches Export", e.ev("#WRITES") == 1 and e.ev("WRITES[1].born") is True)
# MosquitoAuto clicks: skipped before Born (all modes)
em = client_env("Mosquito", "MosquitoFBMkVI", "101", born=False)
src = open(os.path.join(E.TOP, "mod/Mods/Services/DCSCrew/Aircraft/Mosquito/MosquitoAuto/MosquitoAuto.lua"), encoding="utf-8").read()
check("MosquitoAuto: click() checks Flags.Born first", "if not born() then" in src and "Flags.Born" in src)

print("== 3. Own-aircraft export off: stand-down, then back")
e = client_env("UH-1H", "UH-1H", "102")
e.frames(5)
check("crew running", e.ev("W().up()") is True)
e.run("FL.allow = false")
e.frames(4)
check("export off: world down", e.ev("W().up()") is False)
check("export off: stand-down logged", e.logs("crew stood down - this server doesn't allow own-aircraft export"))
check("export off: crew-window note", any("stood down" in r for r in e.ev("CL().messages.rows()").values()))
check("export off: no crew script load while down", len(e.logs("loading Copilot into this client's world")) == 1)
e.frames(6)
check("export off: stays down", e.ev("W().up()") is False)
e.run("FL.allow = true")
e.frames(6)
check("export allowed again: world up, crew loaded again",
      e.ev("W().up()") is True and len(e.logs("loading Copilot into this client's world")) == 2)
check("export allowed again: logged", e.logs("crew starts again (own-aircraft export allowed again)"))
check("still no net.dostring_in", e.ev("#DOSTRING") == 0)

print("== 4. Slot change, mission stop")
e.run("ENV1 = W().env")
e.run("HANDLER.onPlayerChangeSlot(7)")        # another player
e.frames(1)
check("another player's slot change: same world", e.ev("W().env == ENV1"))
e.run("HANDLER.onPlayerChangeSlot(2)")        # us
e.frames(5)
check("own slot change: fresh world, crew loaded again",
      e.ev("W().up() and W().env ~= ENV1") and len(e.logs("loading Copilot into this client's world")) == 3)
check("fresh world: old flags gone, new PRESENT flag set", e.ev("W().flags['8725']") == 1)
e.run("ENV2 = W().env; UNIT_ID = '101'; TYPE = 'MosquitoFBMkVI'")
e.frames(4)
check("player unit changed without a callback: fresh world", e.ev("W().env ~= ENV2") and e.logs("player unit 102 -> 101"))
e.run("HANDLER.onSimulationStop()")
e.frames(1)
check("mission stop: world down", e.ev("W().up()") is False)
check("mission stop: no errors", not errors(e))

print("== 5. Stand-ins")
e = client_env("UH-1H", "UH-1H", "102")
e.frames(4)
r = lambda code: e.ev(f'W().run([[{code}]])')
check("coord.LOtoLL / LLtoLO round trip",
      r("local lat, lon = coord.LOtoLL({x = 1110, y = 0, z = 820}); local p = coord.LLtoLO(lat, lon); "
        "return string.format('%.3f,%.3f,%.1f,%.1f', lat, lon, p.x, p.z)") == "42.010,41.010,1110.0,820.0")
check("land.getHeight = Terrain.GetHeight", r("return land.getHeight({x = 0, y = 0})") == "100")
check("land.isVisible blocked by a ridge", r("return tostring(land.isVisible({x=50000,y=150,z=0},{x=70000,y=150,z=0}))") == "false")
check("land.isVisible clear", r("return tostring(land.isVisible({x=0,y=150,z=0},{x=5000,y=150,z=0}))") == "true")
check("land.getIP hits the ground", r("local p = land.getIP({x=0,y=300,z=0},{x=1,y=-1,z=0},1000); return p and string.format('%.0f', p.y)") == "100")
check("atmosphere: 1000 m = 8.5 C (lapse rate)",
      r("local t, p = atmosphere.getTemperatureAndPressure({x=0,y=1000,z=0}); return string.format('%.2f', t - 273.15)") == "8.50")
check("atmosphere: QNH 760 mmHg at sea level",
      r("local t, p = atmosphere.getTemperatureAndPressure({x=0,y=0,z=0}); return string.format('%.0f', p)") == "101325")
check("atmosphere.getWind at the aircraft = LoGetVectorWindVelocity",
      r("local w = atmosphere.getWind(world.getPlayer():getPoint()); return w.x .. ',' .. w.z") == "1,-3")
check("atmosphere.getWind far away = mission wind layers",
      r("local w = atmosphere.getWind({x=-200000,y=2000,z=0}); return string.format('%.1f,%.1f', w.x, w.z)") == "0.0,10.0")
check("timer.getAbsTime = start_time + model time", r("return tostring(timer.getAbsTime() - timer.getTime())") == "43200")
check("airbases: Kutaisi, FARP, parked carrier (moving one not listed)",
      r("local t = {}; for _, ab in ipairs(coalition.getAirbases(2)) do t[#t+1] = ab:getName() end; return table.concat(t, ',')")
      == "Kutaisi,FARP London,CVN Parked")
check("moving ship logged (v1.24: with the reason)", e.logs("moving ships not listed (this server doesn't allow object export): CVN Moving"))
check("Kutaisi runway from the terrain",
      r("local rw = Airbase.getByName('Kutaisi'):getRunways(); return #rw .. ',' .. rw[1].length") == "1,2500")
check("Airbase categories", r("return Airbase.getByName('FARP London'):getDesc().category .. Airbase.getByName('CVN Parked'):getDesc().category") == "12")
check("radioTransmission fails (DF beacons)", r("return tostring(pcall(trigger.action.radioTransmission, 'x', {x=0,y=0,z=0}, 0, true, 1, 1, 'n'))") == "false")
check("markToAll is a no-op", r("trigger.action.markToAll(1, 'x', {x=0,y=0,z=0}); return 'ok'") == "ok")
check("missionCommands give a handle, no menu", r("return type(missionCommands.addSubMenuForGroup(1, 'x'))") == "table")
check("missionCommands stand-in is silent (no F10 menu in any mode)", not e.logs("no F10 menu on a client"))
check("getAmmo from LoGetPayloadInfo (bomb category)", r("local a = world.getPlayer():getAmmo(); return a[1].count .. ',' .. a[1].desc.category") == "2,3")
check("getDesc: helicopter, fuelMassMax", r("local d = world.getPlayer():getDesc(); return d.category .. ',' .. d.fuelMassMax") == "1,600")
check("coalition.getGroups of another side is empty (no threat data)", r("return #coalition.getGroups(1)") == "0")
check("ATC 'server' code: player line via coalition.getPlayers",
      r("for _, u in ipairs(coalition.getPlayers(2)) do return u:getTypeName() end") == "UH-1H")
check("MagVar route: the stand-alone hooks' server code runs in the world",
      e.ev("select(2, DCSCREW_CLIENT_SERVER('return trigger.misc.getUserFlag(\"8725\")'))") == "1")
e.run("FL.agl = 1.0; FL.vx = 0; FL.vy = 0; FL.vz = 0")
e.frames(0.3)
check("inAir false sitting on the ground", r("return tostring(world.getPlayer():inAir())") == "false")
check("no errors", not errors(e))

print("== 5b. Minor fix 9: the strip map's vectors (core engine) reach the crew in the client world")
# The engine is stood in: VEC.active() says on / off; the core then sets DCSCREW_VEC in the world
# (CL.dostringIn, as the crew menu commands) so the crew keeps its automatic steering cues quiet.
root = E.make_root(["UH-1H"], sounds={"UH-1H": ["a1.ogg"]})
e = E.Env(root, run_hook=False)
e.run(CLIENT)
e.run('TYPE = "UH-1H"; UNIT_ID = "102"; FL.born = true')
e.run('MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "UH-1H"')
e.run('''local d0 = dofile
dofile = function(p) local r = d0(p)
  if tostring(p):find("ATCVectors", 1, true) then
    return function(c) VEC = r(c); VEC.active = function() return VEC_ON end; return VEC end
  end
  return r end''')
e.load_hook()
e.run("HANDLER.onMissionLoadEnd()")
e.frames(6)
check("client: crew script in the world, no 'cues' global yet", e.ev("W().env.HUEY_COPILOT_LOADED ~= nil")
      and e.ev("W().env.DCSCREW_VEC == nil"))
e.run("VEC_ON = { id = 24, name = 'Kobuleti', runway = '24' }"); e.frames(1)
check("client: vectors on -> DCSCREW_VEC.on true in the client world", e.ev("W().env.DCSCREW_VEC and W().env.DCSCREW_VEC.on") is True)
check("client: still no net.dostring_in", e.ev("#DOSTRING") == 0)
check("client: log 'vectors on - crew steering cues quiet'", len(e.logs("vectors on - crew steering cues quiet")) == 1)
e.run("VEC_ON = nil"); e.frames(1)
check("client: vectors off -> DCSCREW_VEC.on false", e.ev("W().env.DCSCREW_VEC.on") is False
      and len(e.logs("vectors off - crew steering cues back")) == 1)
check("client: no errors", not errors(e))

print("== 7. v1.38: dynamic slot (unit not in the mission) - the planner route from Export.LoGetRoute")
e = client_env("UH-1H", "UH-1H", "555")
e.run("rawset(Export, 'LoGetRoute', function() return { route = { { world_point = { x = -5000, y = 300, z = 1000 }, speed_req = 40 },"
      " { world_point = { x = 5000, y = 400, z = 9000 }, speed_req = 50 }, { world_point = { x = 9000, y = 400, z = 20000 }, speed_req = 50 } } } end)")
e.frames(6)
check("v1.38: world up says unit not in the mission table", e.logs("unit not in the mission table"))
r = e.ev("(function() local w = W(); if not (w and w.env) then return nil end; local g = w.env.world.getPlayer():getGroup():getName(); return w.env.mist.getGroupRoute(g) end)()")
check("v1.38: mist.getGroupRoute(own group) = the aircraft's 3 waypoints (x, y = z, alt, speed)",
      r is not None and len(list(r.values())) == 3 and r[2].x == 5000 and r[2].y == 9000 and r[2].alt == 400 and r[2].speed == 50)
check("v1.38: logged once: route from the aircraft, 3 waypoints", len(e.logs("route from the aircraft (Export.LoGetRoute): 3 waypoint(s)")) == 1)
check("v1.38: dynamic slot, no errors", not errors(e))

print("== 8. v1.38 d: dynamic slot, no route in the aircraft - the F10 route tool's saved route (Toni's Caucasus.lua)")
e = client_env("UH-1H", "UH-1H", "555")
os.makedirs(e.root + "/Config/RouteToolPresets", exist_ok=True)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures_route_presets_caucasus.lua"),
            e.root + "/Config/RouteToolPresets/Caucasus.lua")
e.run("rawset(Export, 'LoGetRoute', function() return { route = {} } end)")
e.frames(6)
r = e.ev("(function() local w = W(); if not (w and w.env) then return nil end; local g = w.env.world.getPlayer():getGroup():getName(); return w.env.mist.getGroupRoute(g) end)()")
check("v1.38 d: mist.getGroupRoute(own group) = the preset's 5 waypoints",
      r is not None and len(list(r.values())) == 5 and r[1].x == -356145.90625 and r[1].y == 618158.1875 and r[1].alt == 2000)
check("v1.38 d: logged once: route tool's saved route \"New route\", 5 waypoints, 1 saved for Caucasus",
      len(e.logs("route from the F10 route tool's saved route \"New route\" (5 waypoints, the route saved as \"New route\", 1 saved for Caucasus)")) == 1)
check("v1.38 d: no errors", not errors(e))

print("== 6. Single player unchanged")
root = E.make_root(["UH-1H"], sounds={"UH-1H": ["greeting.ogg"]})
s = E.Env(root)
s.run('TYPE = "UH-1H"; HANDLER.onMissionLoadEnd()')
s.frames(4)
check("SP: crew script sent to the mission through net.dostring_in", len(s.scripts_sent()) == 1)
check("SP: no client world", s.ev("DCSCREW_LOADER.state.core.client().on()") is False
      and s.ev("DCSCREW_LOADER.state.core.client().world.up()") is False)
check("SP: greeting through playPreview", [x for x in s.played() if x[1] == "greeting.ogg"])
check("SP: MagVar route says not handled", s.ev("DCSCREW_CLIENT_SERVER('return 1')") is False)

done()
