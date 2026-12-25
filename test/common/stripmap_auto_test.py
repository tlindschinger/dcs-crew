# DCSCrew v1.12: automatic diversion strip map when the nav target changes
# (config stripMapAuto, Settings button BtnMapAuto). Part 1 drives
# Common\StripMap\StripMap.lua directly with a stand-in ctx (clock, flags);
# part 2 runs the hook (env.py) for the Settings button and the saved config.
# Stand-ins only, not DCS.
import os, shutil, tempfile, lupa.lua51 as L
from env import check, done, tree, make_root, Env

SM = os.path.join(tree.SRC, "Common", "StripMap", "StripMap.lua")
TMP = tempfile.mkdtemp()

def make(config=None):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.globals().WD = TMP + "\\"          # files written by the module go to a temp folder
    lua.execute(r'''
LOG, FLAGS, SAVES = {}, {}, 0
SELECTS, SELOK, SELWHY, MODE, OWNPOS = {}, true, nil, "crew", nil
NOW = 0
PROFILE = {divFlag = "8716", routeResend = "8728", crew = "Copilot"}
local lfs = {attributes=function() return nil end, mkdir=function() return true end, dir=function() return function() end end}
CONFIG = {stripMapAutoBuild = false, stripMapMapsFolder = "", stripMapMbtiles = "", stripMapMbtilesByMap = {}}
function newMap(src)
  local make = assert(loadstring(src, "@StripMap.lua"))()
  SM = make({lfs=lfs, log=function(m) LOG[#LOG+1] = m end, now=function() return NOW end, config=CONFIG,
             saveConfig=function() SAVES = SAVES + 1 end, writedir=WD, baseDir=WD .. "Mods\\Services\\DCSCrew\\Common\\",
             profile=function() return PROFILE end, getTheatre=function() return "Caucasus" end,
             setFlag=function(f, v) FLAGS[#FLAGS+1] = f .. "=" .. tostring(v) end, ownPos=function() return OWNPOS end,
             mode=function() return MODE end,
             selectRouteWaypoint=function(i) SELECTS[#SELECTS+1] = i; return SELOK, SELWHY end})   -- v1.27
end
function step(sec) local stop = NOW + sec; while NOW < stop - 1e-9 do NOW = NOW + 0.1; SM.frame() end end
''')
    for k, v in (config or {}).items(): lua.globals().CONFIG[k] = v
    lua.globals().newMap(open(SM, encoding="utf-8").read())
    lua.execute("SM.missionStart()")
    return lua

WPS = "w,1,-281000,647000,42.1,41.6,500,40,Takeoff\nw,2,-271000,640000,42.2,41.7,500,40,IP\nw,3,-261000,630000,42.3,41.8,500,40,Target\n"
def route(active=0, m=None, v=False):
    t = "g,Aerial-4\nt,Caucasus\na,%d\n" % active
    if m: t += "m,%s,%.0f,%.0f\n" % m
    if v: t += "v,1\n"
    return t + WPS

def send(lua, text): lua.globals().SM.onRoute(text)
def flags(lua): return list(lua.eval("FLAGS").values())
def logs(lua, s): return [l for l in lua.eval("LOG").values() if s in l]

print("== 1. First target of the mission is only remembered")
m = make()
send(m, route(1)); m.execute("step(10)")
check("no request for the first target", flags(m) == [])
check("remembered as WP1", m.eval("SM.state().auto.last.id") == "WP1")

print("== 2. Waypoint advanced (a,<idx>, older crew scripts): one request, flag 8716 = 2")
send(m, route(2)); m.execute("step(1)")
check("not before the 1.5 s delay", flags(m) == [])
m.execute("step(1)")
check("divert flag 8716 = 2", flags(m) == ["8716=2"])
check("log names the target", logs(m, "strip map: new target WP2") and logs(m, "requested (auto, flag 8716 = 2)"))
check("window not created (stays hidden)", m.eval("SM.isHidden()") is True and logs(m, "could not create window") == [])
send(m, route(2)); m.execute("step(10)")
check("same route again: nothing", flags(m) == ["8716=2"])

print("== 3. m,<id>,<x>,<z> line wins over a,<idx>; < 100 m is the same target, > 100 m is new")
m = make()
send(m, route(1, ("TGT:5", -250000, 620000))); m.execute("step(10)")
# v1.48 (Toni, 23 Dec: an "lz" marker picked first drew no map until Divert): a first target that is not a route
# waypoint (WP...) is a new target - its map is drawn; only a route waypoint is only remembered (section 1)
check("v1.48 first target a marker (TGT:5): map requested", m.eval("SM.state().auto.last.id") == "TGT:5" and flags(m) == ["8716=2"])
send(m, route(3, ("TGT:5", -250060, 620060))); m.execute("step(10)")
check("85 m move, same id (a,3 ignored): nothing", flags(m) == ["8716=2"])
send(m, route(3, ("TGT:5", -250000, 620200))); m.execute("step(10)")
check("200 m move: request", flags(m) == ["8716=2", "8716=2"])
send(m, route(3, ("NEAREST:12", -250000, 620200))); m.execute("step(10)")
check("same place, new id: request", flags(m) == ["8716=2", "8716=2", "8716=2"])
send(m, route(0)); m.execute("step(10)")
check("target gone: nothing", len(flags(m)) == 3)
m = make()
send(m, route(1, ("WP1:1", -281000, 647000))); m.execute("step(10)")
check("v1.48 first target the route's WP1 (m,WP1:1): only remembered", flags(m) == [] and m.eval("SM.state().auto.last.id") == "WP1:1")

print("== 4. Debounce: at most one request per 5 s, the latest target after that")
m = make()
send(m, route(1)); m.execute("step(2)")
send(m, route(2)); m.execute("step(2)")
check("WP2 requested", len(flags(m)) == 1)
send(m, route(3)); m.execute("step(0.5)")
send(m, route(1, ("TGT:7", -200000, 600000))); m.execute("step(2)")
check("two more changes inside 5 s: still one", len(flags(m)) == 1)
m.execute("step(2.2)")
check("after 5 s: one request, for the latest target", len(flags(m)) == 2 and m.eval("SM.state().auto.last.id") == "TGT:7"
      and logs(m, "new target TGT:7") and logs(m, "new target WP3") == [])
send(m, route(1)); m.execute("step(2)")
check("next change right after: waits for the 5 s", len(flags(m)) == 2)
m.execute("step(4.2)")
check("then sent (WP1)", len(flags(m)) == 3 and m.eval("SM.state().auto.last.id") == "WP1")

print("== 5. v,1 (crew already drew the map for this target): no request")
m = make()
send(m, route(1)); m.execute("step(2)")
send(m, route(1, ("NEAREST:3", -230000, 610000), v=True)); m.execute("step(10)")
check("divert pick with v,1: no flag", flags(m) == [])
check("logged as already drawn", logs(m, "NEAREST:3 - diversion map already drawn"))
send(m, route(1, ("NEAREST:3", -230000, 610000), v=True)); m.execute("step(10)")
check("not asked later either", flags(m) == [])

print("== 6. The answer: hidden window stays hidden, the divert map is built; a running build queues one")
m = make()
DIV = "t,Caucasus\nf,FIX\nw,1,-281000,647000,42.1,41.6,500,40,FIX\nw,2,-230000,610000,42.4,41.9,500,40,Kutaisi\n"
st = m.eval("SM.state()")
st.build.state = "running"; st.build.kind = "route"
m.globals().SM.onDivert(DIV); m.globals().SM.onDivert(DIV)
check("divert build waits for the running build (queued once)", m.eval("SM.state().queued.divert") is not None
      and len([k for k in m.eval("SM.state().queued")]) == 1)
check("map follows the diversion once built", m.eval("SM.state().view.follow") is True)
check("window still hidden", m.eval("SM.isHidden()") is True)

print("== 7. stripMapAuto = false: nothing; Settings toggle saves")
m = make({"stripMapAuto": False})
send(m, route(1)); m.execute("step(2)"); send(m, route(2)); m.execute("step(10)")
check("off: no request", flags(m) == [])
msg = m.eval("SM.toggleAuto()")
check("toggle on: saved, message", m.eval("CONFIG.stripMapAuto") is True and m.eval("SAVES") == 1 and "on (saved)" in msg)
send(m, route(3)); m.execute("step(3)")
check("on again: request for the change", flags(m) == ["8716=2"])
send(m, route(1)); m.execute("step(0.5)")
msg = m.eval("SM.toggleAuto()")
check("toggle off drops the waiting one", "off (saved)" in msg and m.eval("SM.state().auto.dueAt") is None)
m.execute("step(10)")
check("nothing sent after off", flags(m) == ["8716=2"])

print("== 8. Mission start forgets the target")
m = make()
send(m, route(1)); m.execute("step(2)"); m.execute("SM.missionStop(); SM.missionStart()")
send(m, route(2)); m.execute("step(10)")
check("new mission: first target only remembered", flags(m) == [])

print("== 8b. v1.27: Prev Leg / Next Leg set the leg's end waypoint; only that change skips the diversion map (v1.30: no time window)")
WP4 = WPS + "w,4,-251000,620000,42.4,41.9,500,40,Home\nw,5,-241000,610000,42.5,42.0,500,40,Land\n"
XZ = {1: (-281000, 647000), 2: (-271000, 640000), 3: (-261000, 630000), 4: (-251000, 620000), 5: (-241000, 610000)}
def route4(active=0, m=None, v=False, extra=""):
    t = "g,Aerial-4\nt,Caucasus\na,%d\n" % active + extra
    if m: t += "m,%s,%.0f,%.0f\n" % m
    if v: t += "v,1\n"
    return t + WP4
def wp(n): return ("WP%d:%d" % (n, n),) + XZ[n]
def with_legs(lua):
    lua.execute("""local st = SM.state()
for i = 1, 4 do st.legs[i] = {n = i, file = "leg" .. i .. ".png", fromIdx = i, toIdx = i + 1, from = "WP" .. i, to = "WP" .. (i + 1)} end""")
def sel(lua): return list(lua.eval("SELECTS").values())
def leg(lua): return lua.eval("SM.state().view.leg")
m = make()
send(m, route4(2, wp(2))); m.execute("step(10)"); with_legs(m)
m.execute("SM.state().view.leg = 1")
m.globals().SM.step(1)
check("Next Leg: leg 2, the crew's DCT Waypoint 3 asked for", leg(m) == 2 and sel(m) == [3] and logs(m, "Next Leg: leg 1 -> leg 2/4, Copilot DCT WP3 sent"))
send(m, route4(3, wp(3))); m.execute("step(10)")
check("the crew's new target WP3: no diversion map, leg followed", flags(m) == [] and logs(m, "new target WP3:3 from Prev / Next Leg")
      and m.eval("SM.state().view.follow") is True)
m.globals().SM.step(-1)
check("Prev Leg: leg 1, DCT Waypoint 2", leg(m) == 1 and sel(m) == [3, 2])
send(m, route4(2, wp(2))); m.execute("step(10)")
check("WP2 from Prev Leg: no diversion map", flags(m) == [])
m.globals().SM.step(-1)
check("Prev Leg at leg 1: stays, WP2 already the target - nothing sent", leg(m) == 1 and sel(m) == [3, 2] and logs(m, "WP2 already the Copilot's target"))
send(m, route4(4, wp(4))); m.execute("step(10)")
check("DCT Waypoint 4 picked in the wheel (not Prev / Next Leg): diversion map as before", flags(m) == ["8716=2"])
m.execute("SM.state().view.leg = 1"); m.globals().SM.step(1)
check("v1.30: Next Leg sent: WP3 is the strip map's target at once (route WP3's place), logged",
      m.eval("SM.state().auto.last.id") == "WP3:3" and m.eval("SM.state().auto.last.x") == -261000
      and m.eval("SM.state().auto.pending") is None and logs(m, "WP3:3 is the target now (Prev / Next Leg"))
m.execute("step(120)"); send(m, route4(3, wp(3))); m.execute("step(10)")
check("v1.30: the crew's answer 120 s later: no diversion map (no time window any more)", flags(m) == ["8716=2"]
      and logs(m, "new target WP3:3 from Prev / Next Leg"))
m.execute("step(600)"); send(m, route4(3, wp(3))); m.execute("step(10)")
check("v1.30: no remnant: no auto.expect, no LEG_EXPECT_S", m.eval("SM.state().auto.expect") is None
      and "LEG_EXPECT" not in open(SM, encoding="utf-8").read() and flags(m) == ["8716=2"])
send(m, route4(4, wp(4))); m.execute("step(10)")
check("v1.30: afterwards DCT Waypoint 4 in the wheel: diversion map as before", flags(m) == ["8716=2", "8716=2"])

print("== 8b2. v1.30: a failed send changes nothing; the next new target still gets its map")
m = make()
send(m, route4(2, wp(2))); m.execute("step(10)"); with_legs(m)
m.execute("SELOK, SELWHY = false, 'crew stood down'")
m.execute("SM.state().view.leg = 1"); m.globals().SM.step(1)
check("select refused: logged, the strip map's target stays WP2, nothing noted", logs(m, "DCT WP3 not sent (crew stood down)")
      and m.eval("SM.state().auto.last.id") == "WP2:2" and m.eval("SM.state().auto.legQ") is None
      and not logs(m, "WP3:3 is the target now"))
m.execute("SELOK, SELWHY = true, nil")
send(m, route4(3, wp(3))); m.execute("step(10)")
check("then WP3 picked in the wheel (not from Prev / Next Leg): diversion map", flags(m) == ["8716=2"])
m.execute("SM.state().view.leg = 3"); m.execute("SELOK, SELWHY = false, 'no menu'"); m.globals().SM.step(1)
m.execute("SELOK, SELWHY = true, nil")
send(m, route4(0, ("TGT:9", -200000, 600000))); m.execute("step(10)")
check("failed Next Leg, then a DCT Marker: its diversion map", flags(m) == ["8716=2", "8716=2"])

print("== 8b3. v1.30: quick Prev / Next clicks: the last one wins, no map for any of them")
m = make()
send(m, route4(2, wp(2))); m.execute("step(10)"); with_legs(m)
m.execute("SM.state().view.leg = 1")
for d in (1, 1, 1, -1): m.globals().SM.step(d)
check("Next, Next, Next, Prev: leg 3, DCT WP3, WP4, WP5, WP4 sent; WP4 the strip map's target",
      leg(m) == 3 and sel(m) == [3, 4, 5, 4] and m.eval("SM.state().auto.last.id") == "WP4:4")
for n in (3, 4, 5, 4):
    send(m, route4(n, wp(n))); m.execute("step(3)")
m.execute("step(30)")
check("the crew's answers WP3, WP4, WP5, WP4 (in order, slow): no diversion map, target WP4", flags(m) == []
      and m.eval("SM.state().auto.last.id") == "WP4:4" and m.eval("SM.state().auto.legQ") is None)
send(m, route4(5, wp(5))); m.execute("step(10)")
check("after the last answer, WP5 from the wheel: diversion map again", flags(m) == ["8716=2"])
m = make()
send(m, route4(2, wp(2))); m.execute("step(10)"); with_legs(m)
m.execute("SM.state().view.leg = 1")
m.globals().SM.step(1); m.globals().SM.step(-1)
check("Next then Prev before the answer: WP3 then WP2 sent again (the last click wins, not 'already the target')",
      sel(m) == [3, 2] and leg(m) == 1 and m.eval("SM.state().auto.last.id") == "WP2:2")
send(m, route4(3, wp(3))); m.execute("step(5)"); send(m, route4(2, wp(2))); m.execute("step(20)")
check("answers WP3, WP2: no diversion map", flags(m) == [])

print("== 8c. v1.27: Prev Leg / Next Leg from the diversion map")
def from_div(lua, d, target, active=0):
    send(lua, route4(active, target, v=True)); lua.execute("step(10)")
    lua.execute("SM.state().view.div = true; SELECTS = {}")
    lua.globals().SM.step(d)
    return leg(lua), sel(lua)
m = make()
send(m, route4(2, wp(2))); m.execute("step(10)"); with_legs(m)
check("diversion toward route WP3, Next Leg: leg 3 (WP3 > WP4), DCT WP4", from_div(m, 1, wp(3), 3) == (3, [4]) and logs(m, "diversion to WP3"))
check("diversion toward route WP3, Prev Leg: leg 2 (WP2 > WP3), WP3 already the target", from_div(m, -1, wp(3), 3) == (2, [])
      and m.eval("SM.state().view.div") is False)
check("diversion toward the last WP5, Next Leg: the last leg (4), WP5 already the target", from_div(m, 1, wp(5), 5) == (4, []))
check("diversion toward WP1 (route start), Prev Leg: leg 1, DCT WP2", from_div(m, -1, wp(1), 1) == (1, [2]))
send(m, route4(4, wp(4))); m.execute("step(10)")
check("diversion toward a marker, crew last steered to WP4: Next Leg = leg 3 toward WP4", from_div(m, 1, ("TGT:9", -200000, 600000)) == (3, [4])
      and logs(m, "last route WP4"))
check("same for Prev Leg (resume, not step back)", from_div(m, -1, ("TGT:9", -200000, 600000)) == (3, [4]))
m = make()
send(m, route4(0, ("NEAREST:3", -230000, 610000))); m.execute("step(10)"); with_legs(m)
m.execute("OWNPOS = {x = -256000, z = 625000}")
check("no route waypoint steered to yet: the leg nearest the aircraft (3)", from_div(m, 1, ("NEAREST:3", -230000, 610000)) == (3, [4])
      and logs(m, "nearest leg"))
check("no flag for any of it (v1.48: only the setup's own map for the first target NEAREST:3)", flags(m) == ["8716=2"])

print("== 8d. v1.27: aircraft without a crew (route from the mission): the page only")
m = make(); m.execute("MODE = 'mission'")
send(m, "s,mission\n" + route4(0)); m.execute("step(10)"); with_legs(m)
m.globals().SM.step(1)
check("Next Leg: leg 2, no crew select", leg(m) == 2 and sel(m) == [] and logs(m, "(page only)"))
m.execute("SM.state().view.leg = 4"); m.globals().SM.step(1)
check("Next Leg at the last leg: stays (no step onto a diversion page)", leg(m) == 4 and m.eval("SM.state().view.div") is False)

print("== 9. Settings layout: BtnMapAuto fits 'Auto strip map: Off' (8 px/char + 8), inside, no overlap")
d = L.LuaRuntime(); d.execute(open(os.path.join(tree.SRC, "Common", "CrewWindow.dlg"), encoding="utf-8").read())
sb = d.eval("dialog.children.SetBox"); pw = sb.params.bounds.w
R = {k: (v.params.bounds.x, v.params.bounds.y, v.params.bounds.w, v.params.bounds.h) for k, v in sb.children.items()}
bx, by, bw, bh = R.get("BtnMapAuto", (0, 0, 0, 0))
check("BtnMapAuto width >= 19*8+8 = 160", bw >= 19 * 8 + 8)
check("ends at least 10 px before the right edge", bx + bw <= pw - 10)
check("no overlap with other Settings widgets", not [k for k, (x, y, w, h) in R.items() if k != "BtnMapAuto"
      and x < bx + bw and bx < x + w and y < by + bh and by < y + h])

print("== 10. Hook: Options panel button BtnMapAuto, default on, saved in DCSCrewConfig.lua")
root = make_root(["UH-1H"])
e = Env(root)
e.run("TYPE = 'UH-1H'; HANDLER.onMissionLoadEnd(); HANDLER.onSimulationStart()"); e.frames(1)
check("default stripMapAuto = true", e.ev("SAVED_CONFIG == nil or SAVED_CONFIG.stripMapAuto ~= false"))
w = e.window()
w.Box.BtnSettings.click(w.Box.BtnSettings)
b = w.SetBox.BtnMapAuto
check("button shows 'Auto strip map: On'", b is not None and b.text == "Auto strip map: On")
b.click(b)
check("click: Off, saved", b.text == "Auto strip map: Off" and e.ev("SAVED_CONFIG.stripMapAuto") is False
      and "stripMapAuto = false" in (e.config_file() or ""))
check("Settings info says so", "on a new nav target: off (saved)" in w.SetBox.SetInfo.text)
b.click(b)
check("click again: On", b.text == "Auto strip map: On" and e.ev("SAVED_CONFIG.stripMapAuto") is True)
check("logged", e.logs("automatic maps on a new target on (Options), saved"))
shutil.rmtree(root); shutil.rmtree(TMP)

done()
