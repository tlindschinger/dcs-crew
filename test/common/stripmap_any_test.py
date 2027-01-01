# DCSCrew v1.20 offline test: strip maps for ANY aircraft (no DCSCrew profile, or the crew
# script not running). Part 1 drives Common\StripMap\MissionRoute.lua with mission stand-ins
# (single player, MP client slot, no route, speeds, ship / airfield takeoff, late activation,
# DictKey names, lat/lon converters). Part 2 runs the hook (env.py): an F-16 and a Gazelle
# without profiles, a Huey on someone else's server, a Huey with its crew script running.
# Stand-ins only, not DCS: what the real DCS.getCurrentMission() / getPlayerUnit() / slot ids
# hold on an MP client is ASSUMED (see MissionRoute.lua).
# v1.21: two button rows; Divert and Request / Cancel vectors in any aircraft (sections 12-15,
# with a stand-in vectors engine in place of Common\ATC\ATCVectors.lua - its own test is
# atc_vectors_test.py): the destination list in place of the map, runway pick, map back.
# v1.36 (section 16): a stale helper heartbeat at build start starts the helper again (at most
# every 30 s), a busy heartbeat is shown, request.txt is written again every 60 s while waiting.
import os, glob, time, lupa.lua51 as L
from env import check, done, tree, make_root, Env, put

MR = os.path.join(tree.SRC, "Common", "StripMap", "MissionRoute.lua")

MISSION = r'''
function pt(x, y, alt, spd, name, typ, extra)
  local p = {x = x, y = y, alt = alt, speed = spd, name = name, type = typ or "Turning Point"}
  for k, v in pairs(extra or {}) do p[k] = v end
  return p
end
MIS = {mission = {theatre = "Caucasus", date = {Year = 2005, Month = 6},
  coalition = {
    blue = {country = {
      {name = "USA",
       plane = {group = {
         {name = "Viper-1", groupId = 1, units = {{unitId = 12, name = "Viper-1-1", type = "F-16C_50"},
                                                  {unitId = 13, name = "Viper-1-2", type = "F-16C_50"}},
          route = {points = {
            pt(-281000, 647000, 20, 0, "", "TakeOffParking", {airdromeId = 22}),
            pt(-271000, 640000, 3000, 200, "PUSH"),
            pt(-261000, 630000, 3000, 220, "DictKey_WptName_7"),
            pt(-251000, 620000, 3000, 0, "TGT"),
            pt(-281000, 647000, 20, 100, "", "Land")}}},
         {name = "Hornet-1", units = {{unitId = 40, name = "Hornet-1-1"}}, lateActivation = true,
          route = {points = {
            pt(-300000, 600000, 0, 0, "", "TakeOffParkingHot", {linkUnit = 99}),
            pt(-310000, 610000, 5000, 250, "CAP")}}},
       }},
       helicopter = {group = {
         {name = "Gazelle-2", units = {{unitId = 34, name = "Gazelle-2-1"}},
          route = {points = {
            pt(-282000, 646000, 0, 0, "Base", "TakeOffGround"),
            pt(-275000, 641000, 150, 50, "LZ Alpha"),
            pt(-270000, 635000, 150, 0, "LZ Bravo")}}},
         {name = "Lonely", units = {{unitId = 35, name = "Lonely-1"}},
          route = {points = {pt(-282000, 646000, 0, 0, "Here", "TakeOffGround")}}},
       }},
       ship = {group = {
         {name = "CVN", units = {{unitId = 99, name = "CVN-71 Roosevelt"}},
          route = {points = {pt(-320000, 590000, 0, 10, ""), pt(-330000, 580000, 0, 10, "")}}}}},
      }}},
    red = {country = {}}},
  },
  dictionary = {DictKey_WptName_7 = "SPLIT"}}
function LL(x, z) return 42 + x / 1110000, 41 + z / 800000 end
'''

def mr():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(MISSION)
    lua.globals().R = lua.execute(open(MR, encoding="utf-8").read())
    return lua

def rt(args):
    r = m.eval("{R.routeText(" + args + ")}")
    return r[1], r[2]
def lines(text): return [l for l in (text or "").split("\n") if l]
def wps(text): return [l.split(",") for l in lines(text) if l.startswith("w,")]

print("== 1. Single player: DCS.getPlayerUnit -> the F-16's group, speeds m/s -> kt, names")
m = mr()
text, why = rt("MIS, {unitId = 12}, LL")
check("route text for Viper-1", text is not None and why is None)
ls = lines(text)
check("header lines g / s,mission / t / c,plane / u", ls[:5] == ["g,Viper-1", "s,mission", "t,Caucasus", "c,plane", "u,Viper-1-1"])
w = wps(text)
check("5 waypoints, a,0 last", len(w) == 5 and ls[-1] == "a,0")
check("speed 200 m/s -> 389 kt, 220 -> 428, 0 stays 0 (stripmap.py uses --speed)",
      [x[7] for x in w] == ["0", "389", "428", "0", "194"])
check("alt in m, x / z as DCS x / z (mission y)", w[1][2:4] == ["-271000", "640000"] and w[1][6] == "3000")
check("unnamed airfield takeoff -> 'Takeoff', DictKey looked up, land -> 'Land'",
      [x[8] for x in w] == ["Takeoff", "PUSH", "SPLIT", "TGT", "Land"])
lat, lon = m.eval("LL(-271000, 640000)")
check("lat/lon from the converter", abs(float(w[1][4]) - lat) < 1e-5 and abs(float(w[1][5]) - lon) < 1e-5)
text2, _ = rt("MIS, {unitId = 13}, LL")
check("the wingman (unit 13) gets the same group route", wps(text2) == w)

print("== 2. MP client: slot id '34' / '34_2' (multicrew seat) -> unit 34 (ASSUMED slot format)")
check("slotUnitId('34') = 34, ('34_2') = 34", m.eval("R.slotUnitId('34')") == 34 and m.eval("R.slotUnitId('34_2')") == 34)
check("spectator / dynamic slots -> nil", all(m.eval(f"R.slotUnitId('{s}')") is None for s in ["", "red", "blue", "instructor", "artillery_commander"]))
m.execute('''ENV = {net = {get_my_player_id = function() return 3 end,
                           get_player_info = function(id, k) if id == 3 and k == "slot" then return "34_2" end end},
                    DCS = {getPlayerUnit = function() return nil end}, Export = {}}''')
who = m.eval("R.whoAmI(ENV)")
check("whoAmI: unit 34 from the MP slot", who.unitId == 34 and "MP slot" in who.how)
text, why = rt("MIS, R.whoAmI(ENV), LL")
check("helicopter group Gazelle-2, c,helicopter", text and "g,Gazelle-2" in lines(text) and "c,helicopter" in lines(text))
check("named takeoff point keeps its name", wps(text)[0][8] == "Base")
m.execute('''ENV2 = {DCS = {}, net = {get_my_player_id = function() return 3 end, get_player_info = function() return "" end},
                     Export = {LoIsOwnshipExportAllowed = function() return true end,
                               LoGetSelfData = function() return {UnitName = "Gazelle-2-1", GroupName = "Gazelle-2"} end}}''')
who = m.eval("R.whoAmI(ENV2)")
check("no unit id: Export.LoGetSelfData UnitName", who.unitName == "Gazelle-2-1" and who.how == "Export.LoGetSelfData")
check("... finds the same group", "g,Gazelle-2" in lines(rt("MIS, R.whoAmI(ENV2), LL")[0]))
m.execute("ENV2.Export.LoIsOwnshipExportAllowed = function() return false end")
check("export not allowed: nobody", m.eval("R.whoAmI(ENV2)").unitName is None)

print("== 3. No route / no unit / dynamic slot: nil + a reason for the window")
t, why = rt("MIS, {unitId = 35}, LL")
check("one waypoint: no route", t is None and "no route in the mission" in why and "Lonely" in why)
t, why = rt("MIS, {}, LL")
check("no player unit (spectator)", t is None and why.startswith("No player unit"))
t, why = rt("MIS, {unitId = 777}, LL")
check("unit not in the mission file (dynamic slot)", t is None and "isn't in the mission file" in why)
# v1.38 (Toni's MP log, 17 Dec): dynamic slot - the route saved in the mission planner, from Export.LoGetRoute
m.execute('''ENVR = {Export = {LoIsOwnshipExportAllowed = function() return true end,
  LoGetRoute = function() return {goto_point = {world_point = {x = -270000, y = 500, z = 641000}},
    route = {{world_point = {x = -271000, y = 300, z = 640000}, speed_req = 50},
             {world_point = {x = -270000, y = 500, z = 641000}, speed_req = 60},
             {world_point = {x = -265000, y = 500, z = 650000}, speed_req = 60}}} end}}''')
t, why = rt("MIS, {unitId = 777, groupName = 'Player UH-1H'}, LL, function() return R.exportGroup(ENVR, 'Player UH-1H') end")
w = wps(t)
check("v1.38: dynamic slot + Export.LoGetRoute -> the planner route (3 waypoints, x / z, alt m, m/s -> kt)",
      t is not None and len(w) == 3 and w[0][2:4] == ["-271000", "640000"] and w[1][6] == "500" and w[1][7] == "117"
      and "g,Player UH-1H" in lines(t) and "s,mission" in lines(t) and "c,helicopter" in lines(t))
check("v1.38: the info says the route came from the aircraft",
      m.eval("select(3, R.routeText(MIS, {unitId = 777}, LL, function() return R.exportGroup(ENVR) end)).source") == "aircraft")
m.execute("ENVR.Export.LoGetRoute = function() return {route = {}} end")
t, why = rt("MIS, {unitId = 777}, LL, function() return R.exportGroup(ENVR) end")
check("v1.38: no route in the aircraft either -> nil, the reason says so", t is None and "gives no route" in why and "0 waypoint" in why)
m.execute("ENVR.Export.LoIsOwnshipExportAllowed = function() return false end")
check("v1.38: own-aircraft export off -> no route", "not allowed" in m.eval("select(2, R.exportGroup(ENVR))"))
check("v1.38: a unit in the mission still uses the mission route (fallback not used)",
      m.eval("select(3, R.routeText(MIS, {unitId = 12}, LL, function() return R.exportGroup(ENVR) end)).source") == "mission")
# v1.38 d (Toni, 17 Dec): the F10 route tool's saved route, Config\RouteToolPresets\<theatre>.lua (Toni's file)
import tempfile, shutil
PD = tempfile.mkdtemp() + "/"
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures_route_presets_caucasus.lua"),
            PD + "Config\\RouteToolPresets\\Caucasus.lua")   # the backslash path is one file name on Linux
m.execute('ENVP = {lfs = {writedir = function() return "%s" end}}' % PD)

g = m.eval("(R.presetGroup(ENVP, 'Caucasus', {'Player UH-1H'}))")
pp = g.route.points if g else None
check("v1.38 d: Toni's Caucasus.lua: preset \"New route\", 5 waypoints, x / y, alt 2000 m, WP1..",
      g is not None and g.fromPreset == "New route" and len(list(pp.values())) == 5 and pp[1].x == -356145.90625
      and pp[1].y == 618158.1875 and pp[1].alt == 2000 and pp[1].name == "WP1" and pp[5].name == "WP5")
check("v1.38 d: leg speed from the ETAs (WP1-2: ~70 m/s)", g is not None and 60 < pp[1].speed < 80 and pp[5].speed > 0)
t, why = rt("MIS, {unitId = 777, groupName = 'Player UH-1H'}, LL, function(mis) return R.presetGroup(ENVP, mis.theatre or 'Caucasus') end")
check("v1.38 d: routeText from the preset: 5 waypoints, source preset",
      t is not None and len(wps(t)) == 5 and m.eval("select(3, R.routeText(MIS, {unitId = 777}, LL, function() return R.presetGroup(ENVP, 'Caucasus') end)).source") == "preset")
# v1.57 (Toni, 30 Dec): the unit's mission route first; a group in the mission without one -> "New route"
check("v1.57 a group in the mission with a route: the mission's, even with a saved New route",
      m.eval("select(3, R.routeText(MIS, {unitId = 12}, LL, function(mis) return R.presetGroup(ENVP, 'Caucasus') end)).source") == "mission")
m.execute("MIS1 = {mission = {theatre = 'Caucasus', coalition = {blue = {country = {{helicopter = {group = {{name = 'Rotary-6', groupId = 9, "
          "units = {{unitId = 66, name = 'Rotary-6-1', type = 'UH-1H'}}, route = {points = {{x = 1, y = 2}}}}}}}}}}}}")
t, why = rt("MIS1, {unitId = 66}, LL, function(mis) return R.presetGroup(ENVP, 'Caucasus') end")
check("v1.57 a group in the mission with no route (1 waypoint, Toni's Rotary-6): the saved New route (5 waypoints, source preset)",
      t is not None and len(wps(t)) == 5 and m.eval("select(3, R.routeText(MIS1, {unitId = 66}, LL, function(mis) return R.presetGroup(ENVP, 'Caucasus') end)).source") == "preset")
t, why = rt("MIS1, {unitId = 66}, LL, function(mis) return nil, 'no route saved as New route' end")
check("  and no saved route either: none, with both reasons", t is None and "fewer than 2 waypoints" in why and "no route saved as New route" in why)
m.execute('ENVP2 = {lfs = {writedir = function() return "%s" end}}' % PD)
# v1.56 (Toni, 30 Dec: "Use the route saved as 'New route' and that's all")
with open(PD + "Config\\RouteToolPresets\\Caucasus.lua") as f: src = f.read()
with open(PD + "Config\\RouteToolPresets\\Caucasus.lua", "w") as f:
    f.write(src.replace('presets = \n{', 'presets = \n{\n\t["Alpha"] = { {x = 1, y = 2, alt = 100}, {x = 1000, y = 2000, alt = 100} },\n\t["DCSCrew"] = { {x = 1, y = 2, alt = 100}, {x = 3000, y = 2000, alt = 100} },\n\t["UH-1H Batumi"] = { {x = 1, y = 2, alt = 100}, {x = 3000, y = 4000, alt = 100} },', 1))
check("v1.56: several presets (Alpha, DCSCrew, UH-1H Batumi, New route): always \"New route\", and says so",
      m.eval("(R.presetGroup(ENVP, 'Caucasus', {'Player UH-1H'}, 'UH-1H')).fromPreset") == "New route"
      and m.eval("(R.presetGroup(ENVP, 'Caucasus', {'DCSCrew'}, 'UH-1H')).presetWhy") == 'the route saved as "New route"')
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures_route_presets_caucasus2.lua"),
            PD + "Config\\RouteToolPresets\\Caucasus.lua")
with open(PD + "Config\\RouteToolPresets\\Caucasus.lua") as f: src = f.read()
with open(PD + "Config\\RouteToolPresets\\Caucasus.lua", "w") as f: f.write(src.replace('["New route"]', '["new ROUTE"]'))
check("v1.56: any case (\"new ROUTE\")", m.eval("(R.presetGroup(ENVP, 'Caucasus')).fromPreset") == "new ROUTE")
with open(PD + "Config\\RouteToolPresets\\Caucasus.lua", "w") as f: f.write(src.replace('["New route"]', '["Player UH-1H"]'))
w = m.eval("select(2, R.presetGroup(ENVP, 'Caucasus', {'Player UH-1H'}, 'UH-1H'))")
check(f"v1.56: no \"New route\" (only 'Player UH-1H', 'Gel route'): none, and why ({w})",
      m.eval("(R.presetGroup(ENVP, 'Caucasus', {'Player UH-1H'}, 'UH-1H'))") is None and 'no route saved as "New route"' in w and "2 other(s)" in w)
check("v1.38 d: no file for the map -> nil + why", "no route tool presets for Syria" in m.eval("select(2, R.presetGroup(ENVP, 'Syria'))"))
shutil.rmtree(PD)
t, why = rt("nil, {unitId = 12}, LL")
check("no mission table", t is None and "isn't readable" in why)
t, why = rt("MIS, {unitId = 12}, function() return nil end")
check("no lat/lon converter worked", t is None and "lat/lon" in why)

print("== 4. Ship takeoff (linkUnit), late activation")
t, _ = rt("MIS, {unitId = 40}, LL")
check("takeoff from the carrier: point named after the ship", wps(t)[0][8] == "CVN-71 Roosevelt")
check("late activation: l,1", "l,1" in lines(t))
check("max 30 waypoints", m.eval("R.MAX_WP") == 30)

print("== 5. Lat/lon: Export.LoCoordsToLatLong, then terrain, then coord.LOtoLL on the server")
m.execute('''LOGS = {}
E1 = {Export = {LoCoordsToLatLong = function(x, z) return {latitude = 43.5, longitude = 41.25} end}}
C1 = R.converter(E1, nil, function(s) LOGS[#LOGS+1] = s end)''')
check("Export.LoCoordsToLatLong", tuple(m.eval("{C1(0, 0)}").values()) == (43.5, 41.25) and "Export.LoCoordsToLatLong" in m.eval("LOGS[1]"))
m.execute('''package.preload.terrain = function() return {convertMetersToLatLon = function(x, z) return 44.1, 40.9 end} end
C2 = R.converter({Export = {LoCoordsToLatLong = function() return 0 end}}, nil, function(s) LOGS[#LOGS+1] = s end)''')
check("Export gives nothing: terrain.convertMetersToLatLon", tuple(m.eval("{C2(0, 0)}").values()) == (44.1, 40.9))
m.execute('''package.preload.terrain = nil; package.loaded.terrain = nil
C3 = R.converter({}, function(code) SENT = code; return "45.0000000,39.5000000" end, nil)''')
check("no Export / terrain: coord.LOtoLL through the server", tuple(m.eval("{C3(1, 2)}").values()) == (45.0, 39.5) and "coord.LOtoLL" in m.eval("SENT"))
C4 = m.eval("R.converter({}, nil, nil)")
check("nothing at all: nil", C4(1, 2) is None)

# ---------------------------------------------------------------- the hook
FAKEV = r'''
FV = {avail = true, why = nil, act = nil, calls = {}, n = 14, reqOk = true}
local function rec(s) FV.calls[#FV.calls + 1] = s end
FAKEV = {}
function FAKEV.available() return FV.avail, FV.why end
function FAKEV.destinations(max)
  rec("destinations " .. tostring(max))
  local l = {}
  local kinds = {"airfield", "farp", "ship", "carrier"}
  for i = 1, FV.n do
    l[i] = {id = 100 + i, name = (i == 1 and "Kobuleti" or (i == 3 and "A very long airfield name that does not fit at all" or ("Site " .. i))),
            kind = kinds[(i - 1) % 4 + 1], distNm = i * 3.4, brg = i * 25, atc = (i == 1) or nil}
  end
  return l
end
function FAKEV.runways(id)
  rec("runways " .. id)
  if id == 101 then return {{name = "07", hdg = 68, wind = true}, {name = "25", hdg = 248}} end
  return {}
end
function FAKEV.divertText(id)
  rec("divertText " .. id)
  return "g,Viper-1\nt,Caucasus\nf,FIX 12:34\nw,1,-272000,641000,42.1,41.8,900,0,FIX 12:34\nw,2,-317000,636000,41.9,41.8,18,200,Kobuleti"
end
function FAKEV.request(id, rwy)
  rec("request " .. id .. " " .. tostring(rwy))
  if not FV.reqOk then return false, "Contact ATC to enable vectors" end
  FV.act = {id = id, name = "Kobuleti", runway = rwy}
  return true, "Vectors to Kobuleti runway " .. tostring(rwy)
end
function FAKEV.cancel() rec("cancel"); FV.act = nil; return "Vectors cancelled" end
function FAKEV.active() return FV.act end
function FAKEV.status() return FV.act and ("Vectors: Kobuleti " .. tostring(FV.act.runway) .. ", 12 NM") or nil end
function FAKEV.frame() end
function FAKEV.reset() end
local od = dofile
dofile = function(p, ...)
  if tostring(p):find("ATCVectors%.lua$") then return function(c) VCTX = c; return FAKEV end end
  return od(p, ...)
end
'''

def env_with(type_, unit=12, mp=False, server=False, export_pos=False, fake=False, export_off=False, pythonw=False):
    r = make_root()
    if pythonw: put(r + "/Mods/Services/DCSCrew/Python/pythonw.exe", "stand-in")    # v1.36: the bundled Python
    e = Env(r)
    e.run(MISSION)
    if fake: e.run(FAKEV)
    e.run('''CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end
DCS.getCurrentMission = function() return MIS end
rawset(Export, "LoCoordsToLatLong", function(x, z) local a, b = LL(x, z); return {latitude = a, longitude = b} end)''')
    e.run(f"DCS.getPlayerUnit = function() return {unit if unit else 'nil'} end")
    if mp:
        e.run(f"DCS.isMultiplayer = function() return true end; DCS.isServer = function() return {str(server).lower()} end")
    if export_off:   # v1.23: the server doesn't allow own-aircraft export
        e.run('rawset(Export, "LoIsOwnshipExportAllowed", function() return false end)')
    if export_pos:
        e.run('rawset(Export, "LoGetSelfData", function() return {Position = {x = -272000, z = 641000}, UnitName = "x"} end)')
    e.frames(2)
    e.run(f"HANDLER.onMissionLoadEnd(); TYPE = '{type_}'"); e.frames(2)
    return e

def sm(e, code): return e.ev("SMWINDOW." + code)
def request(e):
    p = e.root + "/DCSCrew/StripMap/request.txt"
    return open(p, encoding="utf-8").read().split("\n") if os.path.isfile(p) else []
def arg(e, name):
    r = request(e)
    for i, l in enumerate(r):
        if l == "arg=" + name and i + 1 < len(r): return r[i + 1][4:]
    return None
def csv(e):
    p = e.root + "/DCSCrew/StripMap/route.csv"
    return open(p, encoding="utf-8").read().split("\n") if os.path.isfile(p) else []

print("== 5b. v1.58: Saved Games\\DCS\\DCSCrew\\Maps made at DCS start (before any mission or strip map)")
_r0 = make_root(); _e0 = Env(_r0); _e0.frames(1)
check("v1.58: DCSCrew, DCSCrew\\Maps and DCSCrew\\StripMap exist after DCS start",
      all(os.path.isdir(_r0 + "/DCSCrew/" + d) for d in ("", "Maps", "StripMap")))
print("== 6. F-16 (no profile), single player: Ctrl+Shift+v opens the strip map with the mission route")
e = env_with("F-16C_50")
check("nothing of the crew loaded (no crew script sent)", e.scripts_sent() == [])
check("no crew-script flag polls in the F-16 (strip map only)", not e.logs("sound flag error"))
e.press("Ctrl+Shift+v"); e.frames(1)
check("strip map window shown, crew window hidden", sm(e, "MapBox.visible") is True and not e.shown())
check("log: route read from the mission via DCS.getPlayerUnit", e.logs("strip map: route read from the mission (window opened, player via DCS.getPlayerUnit)"))
check("route.csv: 5 waypoints of Viper-1 with the planned speeds",
      len([l for l in csv(e) if l.startswith("Viper-1,")]) == 5 and ",PUSH,389," in csv(e)[2])
check("build started (request.txt) with --speed 240 (plane, no stripMapSpeed)", arg(e, "--speed") == "240")
check("--maps-index for the Options chooser", (arg(e, "--maps-index") or "").endswith("maps_index.txt"))
check("v1.21: Divert and Request vectors shown (the vectors engine is there), Follow hidden (no own position), Options shown",
      sm(e, "MapBox.BtnDivert.visible") is True and sm(e, "MapBox.BtnVectors.visible") is True
      and sm(e, "MapBox.BtnFollow.visible") is False and sm(e, "MapBox.BtnOptions.visible") is True)
xs = [(n, sm(e, f"MapBox.{n}.x")) for n in ["BtnPrev", "BtnNext", "BtnRebuild", "BtnOptions"]]
check("row 1: visible buttons packed from the left, 3 px gaps", [x for _, x in xs] == [3, 78, 153, 220]   # v1.27: Prev Leg / Next Leg 72 px
      and all(sm(e, f"MapBox.{n}.y") == 2 for n, _ in xs))
check("Close at the right edge of row 1", sm(e, "MapBox.BtnClose.x") == 373 and sm(e, "MapBox.BtnClose.y") == 2)
check("v1.28 row 2 (y 30): Refold/Divert 3 (v1.54, 112 px), Show/Hide Stopwatch 118, Request vectors 281; row 3 (y 56): label 3 to 421",
      [sm(e, f"MapBox.{n}.x") for n in ["BtnDivert", "BtnClock", "BtnVectors", "LblRow2"]] == [3, 118, 281, 3]
      and all(sm(e, f"MapBox.{n}.y") == 30 for n in ["BtnDivert", "BtnClock", "BtnVectors"])
      and sm(e, "MapBox.LblRow2.y") == 56 and sm(e, "MapBox.LblRow2.x") + sm(e, "MapBox.LblRow2.w") == 421)
check("label: no ATC contact yet", sm(e, "MapBox.LblRow2.text") == "No ATC contact")
check("no crew divert flag in the F-16", not e.logs("Divert button - flag"))

print("== 7. Leg keys Ctrl+Shift+[ / ] in the F-16; status with legs and tiles")
check("leg keys bound on the crew window", "Ctrl+Shift+[" in e.hot() and "Ctrl+Shift+]" in e.hot())
build_id = [l for l in request(e) if l.startswith("build=")][0][6:]
legs = "\n".join(f"leg={i}|StripMap_{i:02d}.png|{i}|A{i}|{i+1}|A{i+1}|90|10|5|240" for i in range(1, 5))
os.makedirs(e.root + "/DCSCrew/StripMap", exist_ok=True)
for i in range(1, 5): open(e.root + f"/DCSCrew/StripMap/StripMap_{i:02d}.png", "w").write("png")
open(e.root + "/DCSCrew/StripMap/status.txt", "w").write(
    f"build={build_id}\nversion=0.40\nstate=ok\nkind=route\nmessage=4 maps\ngroup=Viper-1\ntheatre=Caucasus\n"
    f"tiles=C:\\Maps\\cauc.mbtiles\ntilesforced=0\ntilesnote=cauc.mbtiles (covers 100%)\n{legs}\n")
e.frames(2)
check("maps ready, leg 1 of 4", "Leg 1/4" in sm(e, "MapInfo.text") and "(mission route)" in sm(e, "MapInfo.text"))
e.press("Ctrl+Shift+]"); e.press("Ctrl+Shift+]"); e.frames(1)
check("Next key twice -> leg 3", "Leg 3/4" in sm(e, "MapInfo.text"))
e.press("Ctrl+Shift+["); e.frames(1)
check("Prev key -> leg 2", "Leg 2/4" in sm(e, "MapInfo.text"))
e.press("Ctrl+Shift+v"); e.frames(1)
check("hidden again", sm(e, "MapBox.visible") is False)
e.press("Ctrl+Shift+]"); e.frames(1)
check("a leg key with the window hidden opens it (no step)", sm(e, "MapBox.visible") is True and "Leg 2/4" in sm(e, "MapInfo.text"))

print("== 8. Slot change to another group (Hornet-1): mission route read again")
e.run("DCS.getPlayerUnit = function() return 40 end"); e.frames(2)
check("slot change: route dropped and read again (window open)", e.logs("strip map: slot change - mission route dropped")
      and len(e.logs("strip map: route read from the mission (slot change")) == 1)
check("new group Hornet-1, late activation noted", any("Hornet-1," in l for l in csv(e)))

print("== 9. Ka-50 (no profile, helicopter; was the Gazelle before it got its profile, v1.30): 90 kt default; no route -> message; export position -> Follow")
e = env_with("Ka-50", unit=34, export_pos=True)
e.press("Ctrl+Shift+v"); e.frames(1)
check("helicopter: --speed 90", arg(e, "--speed") == "90")
check("Follow shown (own position allowed), Divert shown (v1.21)", sm(e, "MapBox.BtnFollow.visible") is True and sm(e, "MapBox.BtnDivert.visible") is True)
e.run("SMWINDOW.MapBox.BtnClose:click()")
e = env_with("Ka-50", unit=35)
e.press("Ctrl+Shift+v"); e.frames(1)
check("no route: the reason in the window", "has no route in the mission" in sm(e, "MapInfo.text"))
check("no route resend flag for a crew script", not e.logs("asking the"))
e = env_with("Ka-50", unit=None)
e.press("Ctrl+Shift+v"); e.frames(1)
check("spectator / no unit: says so", "No player unit" in sm(e, "MapInfo.text") or "isn't in the mission" in sm(e, "MapInfo.text"))
e.run("TYPE = 'Ka-50'; DCS.getPlayerUnit = function() return 34 end"); e.frames(2)
check("unit appears (slot taken), window open: route read", e.logs("strip map: route read from the mission (slot change"))

print("== 10. UH-1H on someone else's server (MP client), own-aircraft export off: crew stood down -> mission route (ASSUMED)")
e = env_with("UH-1H", unit=34, mp=True, server=False, export_off=True)
check("v1.23: Copilot stood down (export off), nothing sent to the server",
      e.logs("crew stood down - this server doesn't allow own-aircraft export") and e.scripts_sent() == []
      and not e.logs("into this client's world"))
e.press("Ctrl+Shift+v"); e.frames(1)
check("strip map from the mission in the Huey", e.logs("strip map: route read from the mission"))
check("v1.21: someone else's server - Divert / vectors hidden, the label says why",
      sm(e, "MapBox.BtnDivert.visible") is False and sm(e, "MapBox.BtnVectors.visible") is False
      and sm(e, "MapBox.LblRow2.visible") is True and "single player or your own server" in sm(e, "MapBox.LblRow2.text"))
check("profile speed (Huey stripMapSpeed 90)", arg(e, "--speed") == "90")
check("no server lat/lon on someone else's server (Export used)", not any("coord.LOtoLL" in c for c in e.mission_calls))

print("== 10b. v1.23: MP client with export allowed: the Copilot runs in this PC's world")
e = env_with("UH-1H", unit=34, mp=True, server=False)
check("Copilot loaded into this client's world, nothing sent to the server",
      e.logs("loading Copilot into this client's world") and e.scripts_sent() == [])

print("== 11. UH-1H single player with the Copilot running: crew behaviour unchanged")
e = env_with("UH-1H", unit=34)
e.frames(3)
check("Copilot loaded", e.crew_loads() == 1)
e.press("Ctrl+Shift+v"); e.frames(1)
check("no mission route read (crew mode)", not e.logs("route read from the mission"))
check("Divert shown (row 2), Follow shown", sm(e, "MapBox.BtnDivert.visible") is True and sm(e, "MapBox.BtnFollow.visible") is True
      and sm(e, "MapBox.BtnDivert.y") == 30)
check("crew aircraft: no Request vectors button, no label (the crew has its own)", sm(e, "MapBox.BtnVectors.visible") is False
      and sm(e, "MapBox.LblRow2.visible") is False)
check("v1.28 crew aircraft: Show/Hide Stopwatch beside Refold/Divert (x 118, y 30)", sm(e, "MapBox.BtnClock.visible") is True
      and sm(e, "MapBox.BtnClock.x") == 118 and sm(e, "MapBox.BtnClock.y") == 30)
check("row 1 fits: Close ends at 421, Options ends before it", sm(e, "MapBox.BtnClose.x") + sm(e, "MapBox.BtnClose.w") == 421
      and sm(e, "MapBox.BtnOptions.x") + sm(e, "MapBox.BtnOptions.w") <= 370)
e.run("SMWINDOW.MapBox.BtnDivert:click()"); e.frames(1)
check("crew Divert still asks the crew (flag), no list", e.logs("Divert button - flag") and sm(e, "DestBox.visible") is False)

def items(e):
    return [sm(e, f"DestBox.DestItem{i}.text") for i in range(1, 13) if sm(e, f"DestBox.DestItem{i}.visible")]

print("== 12. v1.21 Divert in the F-16: the list in place of the map, pick -> diversion strip map")
e = env_with("F-16C_50", fake=True)
e.press("Ctrl+Shift+v"); e.frames(1)
e.run("SMWINDOW.MapBox.BtnDivert:click()"); e.frames(0.2)
check("list shown, map hidden", sm(e, "DestBox.visible") is True and sm(e, "MapPic.visible") is False)
check("engine asked for 36", e.ev("FV.calls[#FV.calls]") == "destinations 36")
it = items(e)
check("12 rows on page 1, nearest first", len(it) == 12 and it[0].startswith("Kobuleti"))
check("row text: name, kind, NM, bearing", it[0] == "Kobuleti  AF   3 NM 025" and it[1].startswith("Site 2  FARP"))
check("long name cut with ... to fit 404 px", it[2].endswith("CV")is False and "..." in it[2] and len(it[2]) <= 49)
check("no ATC mark in the Divert list", not any("ATC" in t for t in it))
check("title / info", sm(e, "DestBox.LblDest.text").startswith("Divert:") and "from your position" in sm(e, "DestBox.DestInfo.text"))
check("row 1: only Back + Close; row 2 hidden", sm(e, "MapBox.BtnOptions.text") == "Back" and sm(e, "MapBox.BtnPrev.visible") is False
      and sm(e, "MapBox.BtnDivert.visible") is False and sm(e, "MapBox.BtnVectors.visible") is False and sm(e, "MapBox.LblRow2.visible") is False)
check("More... page 1/2", sm(e, "DestBox.BtnDestMore.visible") is True and sm(e, "DestBox.BtnDestMore.text") == "More... (page 1/2)")
# v1.58: rows are not set again while the list stays open (a refresh reset the button's pressed state)
e.run("""SETS = 0; local b = SMWINDOW.DestBox.DestItem1; local o1, o2 = b.setText, b.setVisible
  b.setText = function(...) SETS = SETS + 1; return o1(...) end
  b.setVisible = function(...) SETS = SETS + 1; return o2(...) end""")
e.frames(5)
check("v1.58: list open 5 s: row 1 not set again", e.ev("SETS") == 0 and items(e)[0].startswith("Kobuleti"))
e.run("SMWINDOW.DestBox.BtnDestMore:click()"); e.frames(0.1)
check("page 2: rows 13, 14", len(items(e)) == 2 and items(e)[0].startswith("Site 13") and sm(e, "DestBox.BtnDestMore.text") == "More... (page 2/2)")
e.run("SMWINDOW.DestBox.BtnDestMore:click()"); e.frames(0.1)
check("More again: page 1", len(items(e)) == 12)
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.1)
check("Back: the map again, Options text back", sm(e, "DestBox.visible") is False and sm(e, "MapPic.visible") is True
      and sm(e, "MapBox.BtnOptions.text") == "Options" and sm(e, "MapBox.BtnDivert.visible") is True)
bid = [l for l in request(e) if l.startswith("build=")][0][6:]          # the route maps first
for i in range(1, 5): open(e.root + f"/DCSCrew/StripMap/StripMap_{i:02d}.png", "w").write("png")
open(e.root + "/DCSCrew/StripMap/status.txt", "w").write(
    f"build={bid}\nversion=0.40\nstate=ok\nkind=route\nmessage=4 maps\ngroup=Viper-1\ntheatre=Caucasus\n{legs}\n")
e.frames(2)
e.run("SMWINDOW.MapBox.BtnDivert:click()"); e.frames(0.1)
e.run("SMWINDOW.DestBox.DestItem1:click()"); e.frames(0.5)
check("pick: engine divertText(101), map back", e.ev("FV.calls[#FV.calls]") == "divertText 101" and sm(e, "DestBox.visible") is False
      and sm(e, "MapPic.visible") is True)
check("diversion build started (divert.csv, PPOS > Kobuleti)", e.logs("strip map: diversion map (diversion FIX 12:34), FIX 12:34 > Kobuleti")
      and os.path.isfile(e.root + "/DCSCrew/StripMap/divert.csv"))
bid = [l for l in request(e) if l.startswith("build=")][0][6:]
open(e.root + "/DCSCrew/StripMap/StripMap_DIV.png", "w").write("png")
open(e.root + "/DCSCrew/StripMap/status.txt", "w").write(
    f"build={bid}\nversion=0.40\nstate=ok\nkind=divert\nmessage=1 map\nleg=1|StripMap_DIV.png|1|FIX 12:34|2|Kobuleti|200|45|13|200\n")
e.frames(2)
check("diversion map shown and followed", sm(e, "MapInfo.text").startswith("Diversion  FIX 12:34 > Kobuleti"))
e.press("Ctrl+Shift+["); e.frames(0.2)
check("Prev leaves the diversion map", not sm(e, "MapInfo.text").startswith("Diversion"))
e.press("Ctrl+Shift+]"); e.frames(0.2)
check("Next from the last leg goes back to the diversion map (no crew: page only, kept in v1.27)", sm(e, "MapInfo.text").startswith("Diversion")
      and e.logs("-> diversion map (page only)"))
e.press("Ctrl+Shift+["); e.frames(0.2)
check("v1.27: Prev Leg from it: a route leg, page only (no crew to steer)", sm(e, "MapInfo.text").startswith("Leg ")
      and e.logs("Prev Leg: diversion map") and not e.logs("DCT WP"))

print("== 13. v1.21 Request vectors: list (ATC mark), runway pick, request, Cancel vectors, map back")
e.run("SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.2)
it = items(e)
check("vectors list: ATC mark on the contacted field", it[0] == "Kobuleti  AF   3 NM 025  ATC" and "ATC" not in it[1])
check("no contact: the info says how to enable vectors", "No ATC contact - call ATC" in sm(e, "DestBox.DestInfo.text"))
check("title", sm(e, "DestBox.LblDest.text").startswith("Vectors to final"))
e.run("SMWINDOW.DestBox.DestItem2:click()"); e.frames(0.2)
check("FARP (no runways): request at once, map back", e.ev("FV.calls[#FV.calls]") == "request 102 nil" and sm(e, "DestBox.visible") is False)
check("button reads Cancel vectors, label = engine message", sm(e, "MapBox.BtnVectors.text") == "Cancel vectors"
      and sm(e, "MapBox.LblRow2.text").startswith("Vectors to Kobuleti"))
e.run("SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.2)
check("Cancel vectors -> engine cancel, button back", e.ev("FV.calls[#FV.calls]") == "cancel"
      and sm(e, "MapBox.BtnVectors.text") == "Request vectors" and sm(e, "MapBox.LblRow2.text") == "Vectors cancelled")
e.frames(11)
check("the message goes after 10 s", sm(e, "MapBox.LblRow2.text") == "No ATC contact")
e.run("SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.1)
e.run("SMWINDOW.DestBox.DestItem1:click()"); e.frames(0.1)
check("airfield: runway step in place of the list", sm(e, "DestBox.visible") is True and sm(e, "DestBox.LblDest.text") == "Runway at Kobuleti"
      and items(e) == ["Runway 07  (068)  into wind", "Runway 25  (248)"] and sm(e, "DestBox.BtnDestMore.visible") is False)
e.run("SMWINDOW.DestItem1 = nil; SMWINDOW.DestBox.DestItem2:click()"); e.frames(0.2)
check("runway 25 requested, map back", e.ev("FV.calls[#FV.calls]") == "request 101 25" and sm(e, "DestBox.visible") is False)
e.frames(11)
check("while active: label = engine status", sm(e, "MapBox.LblRow2.text") == "Vectors: Kobuleti 25, 12 NM")
e.run("SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.1)
check("active: the button cancels (no list)", e.ev("FV.calls[#FV.calls]") == "cancel" and sm(e, "DestBox.visible") is False)

print("== 14. Vectors refused (no ATC contact): the list stays with the reason; vectors end by themselves")
e.run("FV.reqOk = false; SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.1)
e.run("SMWINDOW.DestBox.DestItem2:click()"); e.frames(0.1)
check("refused: list stays, reason on top of the info", sm(e, "DestBox.visible") is True
      and sm(e, "DestBox.DestInfo.text").startswith("Contact ATC to enable vectors"))
e.run("FV.reqOk = true; SMWINDOW.DestBox.DestItem2:click()"); e.frames(0.3)
check("then accepted", sm(e, "MapBox.BtnVectors.text") == "Cancel vectors")
e.run("FV.act = nil"); e.frames(1.5)
check("engine ends the vectors: button back, map shown", sm(e, "MapBox.BtnVectors.text") == "Request vectors"
      and e.logs("strip map: vectors ended") and sm(e, "DestBox.visible") is False)
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.1)
check("Options and the list never show together", sm(e, "OptBox.visible") is True and sm(e, "DestBox.visible") is False)
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.1)

print("== 15. Engine says no / no engine / nothing nearby")
e.run("FV.avail, FV.why = false, 'No world data - allow \"server\" in net.allow_dostring_in (autoexec.cfg)'"); e.frames(1.2)
check("not available: buttons hidden (Show/Hide Stopwatch stays, at x 3), label says why (cut to fit)", sm(e, "MapBox.BtnDivert.visible") is False
      and sm(e, "MapBox.BtnClock.visible") is True and sm(e, "MapBox.BtnClock.x") == 3
      and sm(e, "MapBox.LblRow2.text").startswith("No world data") and sm(e, "MapBox.LblRow2.text").endswith("...")
      and sm(e, "MapBox.LblRow2.x") == 3)
e.run("FV.avail = true; FV.n = 0"); e.frames(1.2)
e.run("SMWINDOW.MapBox.BtnDivert:click()"); e.frames(0.1)
check("empty list: says so", items(e) == [] and sm(e, "DestBox.DestInfo.text").startswith("Nothing found nearby"))
e.run("SMWINDOW.MapBox.BtnClose:click()")
check("Close hides the list too", sm(e, "DestBox.visible") is False and sm(e, "MapBox.visible") is False)
e.press("Ctrl+Shift+v"); e.frames(0.1)
check("reopened on the map, not the list", sm(e, "DestBox.visible") is False and sm(e, "MapPic.visible") is True)
check("the core passed the stand-in the hook ctx (atcContact, inServer)", e.ev("type(VCTX.atcContact)") == "function"
      and e.ev("type(VCTX.inServer)") == "function")

print("== 16. v1.36: helper (re)started at build start; busy heartbeat; request kept fresh")
e = env_with("F-16C_50", pythonw=True)
e.run('MTIME_FOR = "helper_alive"')                 # real heartbeat age (env.py v1.36)
ALIVE = e.root + "/DCSCrew/StripMap/helper_alive.txt"
n0 = len(e.ev("CMDS"))
e.press("Ctrl+Shift+v"); e.frames(0.5)
cm = list(e.ev("CMDS").values())
check("build start, no heartbeat: helper start command sent (bundled pythonw + StripMap helper.pyw)",
      any(c.startswith('start "" /MIN "') and c.endswith('StripMap helper.pyw"') for c in cm[n0:]))
check("logged: 'helper started at build start (...)' and 'heartbeat was stale at build start - restart: started'",
      e.logs("strip map: helper started at build start (") and e.logs("strip map: helper heartbeat was stale at build start - restart: started"))
check("the build goes to the helper (request.txt), logged '(re)started - request'",
      request(e) and e.logs("strip map: StripMap helper is (re)started - request"))
n1 = len([c for c in e.ev("CMDS").values() if c.endswith('StripMap helper.pyw"')])
e.run("SMWINDOW.MapBox.BtnRebuild:click()"); e.frames(0.5)
n2 = len([c for c in e.ev("CMDS").values() if c.endswith('StripMap helper.pyw"')])
check("Rebuild within 30 s: no second start command (rate limit)", n2 == n1)
e.frames(31)
e.run("SMWINDOW.MapBox.BtnRebuild:click()"); e.frames(0.5)
n3 = len([c for c in e.ev("CMDS").values() if c.endswith('StripMap helper.pyw"')])
check("Rebuild after 30 s, heartbeat still stale: started again", n3 == n2 + 1)
rid = [l[6:] for l in request(e) if l.startswith("build=")]
put(e.root + "/DCSCrew/StripMap/status.txt", f"build={rid[0] if rid else ''}\nversion=0.42\nstate=running\nkind=route\n")
put(ALIVE, "4242 1797179400 v0.34\n")
e.frames(1.5)
check("status.txt state=running from the helper: 'Building maps...'", rid and "Building maps..." in sm(e, "MapInfo.text"))
put(ALIVE, "4242 1797179400 v0.34 busy 1797388954480 5\n")
e.frames(1.5)
check("busy heartbeat: 'Strip map helper busy (build 1797388954480, 5 s) - waiting' in the window",
      "Strip map helper busy (build 1797388954480, 5 s) - waiting" in sm(e, "MapInfo.text"))
put(ALIVE, "4242 1797179400 v0.34\n")
t = time.time() - 600
os.utime(ALIVE, (t, t))                             # the helper died mid-build
e.frames(1.5)
check("heartbeat stops during the build: logged, waiting text with the folder",
      e.logs("strip map: helper heartbeat stopped during build")
      and "Strip map helper isn't running - double-click StripMap helper.pyw (" in sm(e, "MapInfo.text"))
rq = e.root + "/DCSCrew/StripMap/request.txt"
os.remove(rq)
e.frames(30)
check("waiting: request.txt not written again before 60 s", not os.path.isfile(rq))
e.frames(32)
check("waiting: request.txt written again after 60 s (for a helper started later)", os.path.isfile(rq) and request(e))
check("status.txt still says running (dead helper): logged once, not flipped back to running",
      len(e.logs("strip map: helper heartbeat stopped during build")) == 1 and "isn't running" in sm(e, "MapInfo.text"))

done()
