# Offline test for the reference altitude callouts (HueyCrew v0.32/v0.33, Altitude/RefAlt.lua; Copilot v3.16).
# v0.33: altitude from the altimeter pointers (arguments 68/69/70, scale ASSUMED as in RefAlt.lua).
# v1.07 (RefAlt v0.34): in the hook the Mi-8MT reads the pilot's AAU-7/A, args 180/179/178 (68/69/70 read 0 there).
# Stand-ins only, not DCS: altimeter pointers made from the test altitude with the assumed scale, true altitude
# (Export.LoGetAltitudeAboveSeaLevel) set 300 ft different, so a call on the wrong source shows, the hook + mission
# harness from crew_load_test.py. HueyCrew: no bomb run, the hook's ctx.bombRun is always false and flag 9717
# now means on the ground / in the air (crew calls); section 5 still covers the module's pause API, sections 7/8 check that nothing pauses the calls.
import os, re, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check
MODULE = HERE + "/../../mod/Mods/Services/DCSCrew/Common/Altitude/RefAlt.lua"

print("== 1. Module on its own: bands, crossings, parsing")
lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().MODULE = MODULE
lua.execute(r'''
T, ALT, BOMB, VOICE, TXT, LOGS = 0, 1000, false, {}, {}, {}
CFG = {}
TRUE_OFS = 300                -- true altitude = altimeter + 300 ft (e.g. a warm day)
function ptr(ft, n) if n == 68 then return (ft % 1000) / 1000 elseif n == 69 then return (ft % 10000) / 10000
  elseif n == 70 then return (ft % 100000) / 100000 end end
M = dofile(MODULE)({ log = function(m) LOGS[#LOGS+1] = m end, config = CFG, saveConfig = function() SAVED = true end,
  now = function() return T end, argument = function(n) if NOARGS then return nil end if ZERO then return 0 end return ptr(ALT, n) end,
  trueAltFt = function() return ALT + TRUE_OFS end, bombRun = function() return BOMB end,
  voice = function(f) VOICE[#VOICE+1] = f end, outText = function(m) TXT[#TXT+1] = m end })
function fly(to, sec)
  local from, t0 = ALT, T
  while T < t0 + sec - 1e-9 do T = T + 0.1; ALT = from + (to - from) * math.min(1, (T - t0) / sec); M.frame() end
end
function hold(sec) fly(ALT, sec) end
function said() local r = {}; for i, f in ipairs(VOICE) do r[i] = f end; VOICE = {}; return r end
''')
g = lua.globals()
def said(): return list(lua.eval("said()").values())
P = lambda s: tuple(lua.eval(f"(function() local a, b = M.parse({s!r}); return {{a or false, b or false}} end)()").values())
check("parse 5000 / '5,000' / '5000 ft' / ' 5000ft '", P("5000")[0] == 5000 and P("5,000")[0] == 5000
      and P("5000 ft")[0] == 5000 and P(" 5000ft ")[0] == 5000)
check("parse: empty -> 'empty', 'abc' and 50000 rejected", P("")[1] == "empty" and P("abc")[0] is False
      and P("50000")[0] is False and P("-200")[0] is False)
check("format 12500 -> '12,500'", lua.eval("M.format(12500)") == "12,500" and lua.eval("M.format(500)") == "500")
B = lambda d, p=0: lua.eval(f"M.bandFor({d}, {p})")
check("bands: 150 -> 0, 250 -> 200, -600 -> -500, 1200 -> 1000", B(150) == 0 and B(250) == 200 and B(-600) == -500 and B(1200) == 1000)
check("hysteresis: 470 stays 500 coming back, 440 drops to 200", B(470, 500) == 500 and B(440, 500) == 200)
C = lambda o, n: lua.eval(f"M.crossing({o}, {n})")
check("crossings: 0->200 says 200, 500->1000 says 1000, 1000->500 says 1000, 1000->0 says 200, 200->-200 says -200",
      C(0, 200) == 200 and C(500, 1000) == 1000 and C(1000, 500) == 1000 and C(1000, 0) == 200 and C(200, -200) == -200)
D = lambda a, b, c: lua.eval(f"M.decodeAltimeter({a}, {b}, {c})")
enc = lambda ft: (lua.eval(f"ptr({ft}, 68)"), lua.eval(f"ptr({ft}, 69)"), lua.eval(f"ptr({ft}, 70)"))
check("v0.33: altimeter decode 0 / 450 / 5000 / 12,340 / 29,990 / -20 ft",
      all(abs(D(*enc(ft)) - ft) < 0.5 for ft in (0, 450, 5000, 12340, 29990, -20)))
check("v0.33: decode with the 1000 / 10,000 ft pointers lagging 150 ft (4,950 shown as 4,800 on them)",
      abs(D(0.95, 0.48, 0.048) - 4950) < 0.5 and abs(D(0.05, 0.495, 0.0495) - 5050) < 0.5)
check("toggle with no reference refused", "first" in lua.eval("M.set('toggle')") and lua.eval("M.on") is False)

print("== 2. Climb from 1000 ft to a 5000 ft reference, overshoot, settle")
lua.execute("M.setRef(5000); M.set('on'); TXT = {}")
check("reference saved to config", g.CFG.refAltFt == 5000 and g.SAVED)
lua.execute("hold(3)")
check("on, 4000 ft below: nothing said at the start", said() == [])
lua.execute("fly(4600, 120)")        # 1000 ft/min
s = said(); print("    ", s)
lua.execute("fly(4900, 20)")
s2 = said(); print("    ", s2)
# v1.13: a band must hold 1 s before its call, so "five hundred" may come in the second leg
check("climbing: a thousand, five hundred, two hundred feet below, in order",
      s + s2 == ["ref_1000_below.ogg", "ref_500_below.ogg", "ref_200_below.ogg"] and s[:1] == ["ref_1000_below.ogg"])
check("...and two hundred below once (4800 crossed)", (s + s2).count("ref_200_below.ogg") == 1)
lua.execute("fly(5300, 30); hold(3)")
s = said(); print("    ", s)
check("overshoot to +300: two hundred feet above", s == ["ref_200_above.ogg"])
lua.execute("fly(5050, 20); hold(5)")
s = said(); print("    ", s)
check("back inside 200 ft: two hundred feet above (approaching)", s == ["ref_200_above.ogg"])
txt = list(g.TXT.values())
check("text shown with each call", any("Two hundred feet above (reference 5,000 ft)" in m for m in txt))
lua.execute("for i = 1, 40 do ALT = 5000 + ((i % 2 == 0) and 190 or 215); hold(0.5) end")
s = said(); print("    ", s)
check("hovering on the 200 ft line (190 / 215): one call, no chatter", len(s) <= 1)

print("== 3. Deviating and coming back on the other side")
lua.execute("ALT = 5000; hold(3); said(); fly(3800, 60); hold(3)")
s = said(); print("    ", s)
check("descending to -1200: 200, 500, 1000 below", s == ["ref_200_below.ogg", "ref_500_below.ogg", "ref_1000_below.ogg"])
lua.execute("fly(4980, 60); hold(3)")
s = said(); print("    ", s)
check("climbing back: 1000, 500, 200 below", s == ["ref_1000_below.ogg", "ref_500_below.ogg", "ref_200_below.ogg"])

print("== 4. Fast change: lines crossed between checks, calls spaced")
lua.execute("ALT = 5000; hold(3); said(); fly(6500, 2); hold(6)")
s = said(); print("    ", s)
check("1500 ft in 2 s: the last line said (no backlog of three)", s[-1] == "ref_1000_above.ogg" and len(s) <= 2)
lua.execute("ALT = 5000; hold(3); said()")

print("== 5. Module pause API (ctx.bombRun; always false in the Huey hook): no calls, nothing saved up")
lua.execute("BOMB = true; fly(6200, 30); hold(3)")
check("bomb run: climbing 1200 ft says nothing", said() == [] and "(bomb run)" in g.M.status)
check("paused logged", any("paused (bomb run)" in l for l in g.LOGS.values()))
lua.execute("BOMB = false; hold(3)")
check("bomb run over at +1200: nothing said for the lines passed during it", said() == [])
lua.execute("fly(5000, 60); hold(3)")
s = said(); print("    ", s)
check("after it: coming back calls 1000, 500, 200 above", s == ["ref_1000_above.ogg", "ref_500_above.ogg", "ref_200_above.ogg"])

print("== 6. Off, new reference")
lua.execute("M.set('off'); fly(7000, 60)")
check("off: nothing said", said() == [])
lua.execute("M.setRef(8000); M.set('on'); hold(3)")
check("on again 1000 below a new reference: starts silent", said() == [])
lua.execute("fly(7900, 60); hold(3)")
check("then the lines: 1000, 500, 200 below", said() == ["ref_1000_below.ogg", "ref_500_below.ogg", "ref_200_below.ogg"])
lua.execute("M.missionStart()")
check("new mission: callouts off, reference kept", g.M.on is False and g.M.ref == 8000)

print("== 6b. v0.33: altimeter, not true altitude; fallbacks")
lua.execute("M.setRef(5000); M.set('on'); ALT = 4950; hold(3); said(); LOGS = {}")
check("altimeter 4950 (true 5250): within 200, nothing said", said() == [] and g.M.source == "altimeter" and g.M.dev == -50)
lua.execute("fly(5250, 20); hold(3)")
check("altimeter 5250: two hundred feet above (true would be 5550)", said() == ["ref_200_above.ogg"])
lua.execute("hold(61)")
check("raw pointer values logged (every 60 s)", any("altimeter raw 68=" in l for l in g.LOGS.values()))
lua.execute("NOARGS = true; hold(3)")
check("pointers unreadable: true altitude used, '(true alt)' shown, logged", g.M.source == "true alt"
      and "(true alt)" in g.M.status and any("altitude from true alt" in l for l in g.LOGS.values()))
lua.execute("NOARGS = false; TRUE_OFS = 5000; hold(3)")
check("altimeter 5000 ft from true: taken as wrong scale, true altitude used", g.M.source == "true alt")
lua.execute("TRUE_OFS = 300; CFG.refAltSource = 'true'; hold(3)")
check("config refAltSource = 'true': true altitude", g.M.source == "true alt" and abs(g.M.dev - 550) < 1)
lua.execute("CFG.refAltSource = nil; hold(3)")
check("back to the altimeter", g.M.source == "altimeter")
lua.execute("ZERO = true; hold(3)")
check("v0.34: all three pointers 0 at 5000 ft true: not readable, true altitude", g.M.source == "true alt")
lua.execute("ZERO = false; hold(3)")
check("  pointers back: altimeter again", g.M.source == "altimeter")
lua.execute("M.missionStart()")

print("== 7. In the hook: window row, Set, Calls ON, voice; flag 9717 unused")
names = ["ref_200_above.ogg", "ref_200_below.ogg", "ref_500_above.ogg", "ref_500_below.ogg",
         "ref_1000_above.ogg", "ref_1000_below.ogg"]
root = make_root({n: 1.0 for n in names})
hook, mission = setup(root)
hook.execute("""ALT_M = 1500 * 0.3048
Export.LoGetAltitudeAboveSeaLevel = function() return ALT_M + 250 * 0.3048 end   -- true = altimeter + 250 ft
local function ft() return ALT_M / 0.3048 end
Export.GetDevice = function(id) if id == 0 then return { get_argument_value = function(self, n)
  local m = ft() * 0.3048
  if n == 20 then return (m % 1000) / 1000 elseif n == 19 then return (m % 10000) / 10000 end
  return 0 end } end end""")   # v1.08: VD-10K pointers in metres, args 20/19 (scale ASSUMED)
mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
mission.execute("MSG = MSG or {}")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'Mi-8MT'; frames(3)")
def logs(s): return [l for l in hook.eval("LOG").values() if s in l]
def played(): return [p.name for p in hook.eval("PLAYED").values()]
check("hook v1.50, RefAlt loaded", logs("DCSCrew hook v1.50 loaded") and logs("reference altitude loaded"))
hook.execute("WINDOW.hot['Ctrl+Shift+n']()")
mb = "WINDOW.MenuBox"
check("row under the radio row: Ref ft, box, Set, Calls OFF, info",
      hook.eval(f"{mb}.EditRefAlt.y") == 480 and hook.eval(f"{mb}.RadioInfo.y") == 454   # v1.23: wheel rows
      and hook.eval(f"{mb}.BtnRefCall.text") == "Calls OFF" and hook.eval(f"{mb}.LblRefAlt.text") == "Ref ft")
check("bottom bar at 560, window 610 high (v1.24: waypoint rows) (v1.23: always the wheel; menu panel at y 0, no status box)", hook.eval("WINDOW.Box.y") == 560 and hook.eval("WINDOW.h") == 610
      and hook.eval("WINDOW.MenuBox.y") == 0 and hook.eval("WINDOW.NavText.visible") is False)
check("no reference yet", hook.eval(f"{mb}.RefInfo.text") == "no reference set")
hook.execute(f"{mb}.BtnRefCall:click()")
check("Calls OFF with no reference: asks for one", "reference altitude first" in hook.eval("WINDOW.NavText.text"))
hook.execute(f"{mb}.EditRefAlt:setFocused(true)")
check("typing in the box locks the DCS keyboard", hook.eval("LOCKED") is True)
hook.execute(f"{mb}.EditRefAlt:setText('3,000'); {mb}.EditRefAlt.keycb({mb}.EditRefAlt, 'return')")
check("Enter: reference 3,000 ft, box unfocused, keyboard unlocked", hook.eval("SAVED_CONFIG['Mi-8MT'].refAltFt") == 3000
      and hook.eval("LOCKED") is False and hook.eval(f"{mb}.EditRefAlt.text") == "3000")
hook.execute(f"{mb}.EditRefAlt:setText(''); {mb}.BtnRefSet:click()")
check("empty box + Set: altimeter reading to the nearest 100 ft (1500, true 1750)", hook.eval("SAVED_CONFIG['Mi-8MT'].refAltFt") == 1500)
hook.execute(f"{mb}.EditRefAlt:setText('3000'); {mb}.BtnRefCall:click(); frames(1)")
check("typed 3000 then Calls: reference 3000, Calls ON", hook.eval("SAVED_CONFIG['Mi-8MT'].refAltFt") == 3000
      and hook.eval(f"{mb}.BtnRefCall.text") == "Calls ON")
check("on-screen 'Copilot: altitude callouts ON - reference 3,000 ft'", any("Copilot: altitude callouts ON - reference 3,000 ft" in m for m in mission.eval("MSG").values()))
hook.execute("for i = 1, 600 do ALT_M = (1500 + i * 2.5) * 0.3048; frames(0.2) end; frames(4)")   # to 3000 ft
p = [n for n in played() if n.startswith("ref_")]; print("    ", p)
check("climb 1500 -> 3000: a thousand, five hundred, two hundred feet below played",
      p == ["ref_1000_below.ogg", "ref_500_below.ogg", "ref_200_below.ogg"])
check("v1.07: calls named 'Copilot: ... (reference 3,000 ft)'", any(m.startswith("Copilot: Two hundred feet below") for m in mission.eval("MSG").values())
      and not any(m.startswith("Navigator:") for m in mission.eval("MSG").values()))
check("v1.08: altimeter read from the VD-10K args 20/19 in metres (no fallback to true alt)", logs("altitude from altimeter") and not logs("altitude from true alt"))
check("window info shows the deviation", hook.eval(f"{mb}.RefInfo.text").startswith(("+", "-")))
# no bomb run in the Huey: flag 9717 = 1 now means "on the ground" (crew calls) and must not pause the calls
mission.execute("trigger.action.setUserFlag('9717', 1)")
hook.execute("frames(2); for i = 1, 200 do ALT_M = (3000 + i * 6) * 0.3048; frames(0.2) end; frames(4)")
p2 = [n for n in played() if n.startswith("ref_")][len(p):]; print("    ", p2)
check("flag 9717 = 1 ignored: climbing 1200 ft above calls 200, 500, 1000 above", p2 == ["ref_200_above.ogg", "ref_500_above.ogg", "ref_1000_above.ogg"]
      and not logs("paused (bomb run)"))
mission.execute("trigger.action.setUserFlag('9717', 0)")
hook.execute("frames(3); for i = 1, 200 do ALT_M = (4200 - i * 6) * 0.3048; frames(0.2) end; frames(4)")
p3 = [n for n in played() if n.startswith("ref_")][len(p) + len(p2):]; print("    ", p3)
check("coming back: 1000, 500, 200 above", p3 == ["ref_1000_above.ogg", "ref_500_above.ogg", "ref_200_above.ogg"])
hook.execute("HANDLER.onSimulationStop(); HANDLER.onMissionLoadEnd(); frames(1)")
check("next mission: Calls OFF, reference kept", hook.eval(f"{mb}.BtnRefCall.text") == "Calls OFF" and "3,000" in hook.eval(f"{mb}.RefInfo.text"))

print("== 8. Copilot v0.02: no Bomb Run item; flag 9717 is now on-ground/in-air for the crew calls")
m = L.LuaRuntime()
m.execute(open('harness.lua').read())
m.execute('''
atmosphere.getTemperatureAndPressure=function(p) local h=p.y; local T=288.15-0.0065*h; return T, 101325*(T/288.15)^5.2559 end
atmosphere.getWind=function() return {x=0,y=0,z=0} end
land.getHeight=function() return 0 end
PLAYER.getPoint=function() return {x=20000+120*timer.getTime(), y=3048, z=0} end
PLAYER.getVelocity=function() return {x=120,y=0,z=0} end
mist.getGroupRoute=function() return {{x=0,y=0,alt=3048,name="Start"},{x=90000,y=0,alt=0,name="Target"}} end
''')
m.execute(open('../../mission/Mi8_CopilotAI.lua', encoding='utf-8').read())
m.execute("runUntil(3)")
mg = m.globals()
nav = mg.find(None, "Copilot").id
check("no Bomb Run menu item", mg.find(nav, "Bomb Run") is None)
m.execute("runUntil(30)")
check("9717 = 2 (in the air), never the old bomb-run 1", m.eval("trigger.misc.getUserFlag('9717')") == 2)
# v0.02 (Mi-8): flag 9727 = round((OAT C + 100) * 10); test air at 3048 m: 288.15 - 0.0065 * 3048 K = -4.81 C -> 952
print("    flag 9727:", m.eval("trigger.misc.getUserFlag('9727')"))
check("v0.02: flag 9727 = OAT at the aircraft, (C + 100) * 10 (-4.8 C -> 952)", m.eval("trigger.misc.getUserFlag('9727')") == 952)
m.execute("atmosphere.getTemperatureAndPressure = nil; runUntil(40)")
check("v0.02: no atmosphere -> flag 9727 = 0 (not known)", m.eval("trigger.misc.getUserFlag('9727')") == 0)

print("== 9. v1.08 RefAlt metric mode (VD-10K, two pointers in metres)")
mm = L.LuaRuntime(unpack_returned_tuples=True)
mm.globals().MODULE = MODULE
mm.execute(r'''
ALTM = 0
local function ctx(args) return { log = function() end, config = {}, saveConfig = function() end, now = function() return 0 end,
  altArgs = args, argument = function(n) if n == 20 then return (ALTM % 1000) / 1000 elseif n == 19 then return (ALTM % 10000) / 10000
  elseif n == 68 then return 0.5 elseif n == 69 then return 0.15 elseif n == 70 then return 0.015 end end,
  trueAltFt = function() return ALTM / 0.3048 end, voice = function() end, outText = function() end } end
MM = dofile(MODULE)(ctx({ 20, 19, metres = true }))
M3 = dofile(MODULE)(ctx(nil))
''')
def dm(f, c): return mm.eval(f"select(2, MM.decodeMetric({f}, {c}))")
check("decodeMetric: 0 m, 457 m, 1500 m, 4999 m", abs(dm(0, 0)) < 1e-6 and abs(dm(0.457, 0.0457) - 457) < 1e-6
      and abs(dm(0.5, 0.15) - 1500) < 1e-6 and abs(dm(0.999, 0.4999) - 999 - 4000) < 1e-6)
check("decodeMetric: coarse pointer read near the next 1000 m (999 m with coarse 0.1001) -> 999 m", abs(dm(0.999, 0.1001) - 999) < 1e-6)
check("decodeMetric: below sea level (-50 m: fine 0.95, coarse 0.995) -> -50 m", abs(dm(0.95, 0.995) + 50) < 1e-6)
check("decodeMetric returns feet first (1500 m = 4921 ft)", abs(mm.eval("(MM.decodeMetric(0.5, 0.15))") - 1500 / 0.3048) < 1e-6)
mm.execute("ALTM = 1500")
check("metric module: altitude() from the altimeter, 4921 ft", abs(mm.eval("(MM.altitude())") - 1500 / 0.3048) < 0.01 and mm.eval("MM.source") == "altimeter")
check("three-pointer default unchanged: args 68/69/70 = 0.5/0.15/0.015 -> 1500 ft", mm.eval("M3.ARGS.metres") is None
      and abs(mm.eval("M3.decode({0.5, 0.15, 0.015})") - 1500) < 1e-6 and mm.eval("#M3.ARGS") == 3)

PKEY = "Mi-8MT"

print("== Units. v1.09: Metric/Imperial = metric - lines 100 / 300 m, box in metres (PENDING item 1)")
# module (runtime from section 1): the same logic, the metric lines are new trigger points
lua.execute("M.set('off'); M.missionStart(); CFG.units = 'metric'; TXT = {}; LOGS = {}")
check("units 'metric': unit m, show 5000 ft as '1,524 m'", lua.eval("M.units()") == "metric" and lua.eval("M.unit()") == "m"
      and lua.eval("M.show(5000)") == "1,524 m")
check("metric set: lines 100 / 300 m, hysteresis 50 ft = 15.24 m, files ref_<n>m_<side>.ogg",
      list(lua.eval("M.SETS.metric.lines").values()) == [100, 300] and abs(lua.eval("M.SETS.metric.hyst") - 15.24) < 1e-9
      and lua.eval("M.SETS.metric.file") == "ref_%dm_%s.ogg")
check("parse in metres: '1500' / '1,500 m' / '1500 metres' / '1500m' -> 4921.26 ft",
      all(abs(P(s)[0] - 1500 / 0.3048) < 0.01 for s in ("1500", "1,500 m", "1500 metres", "1500m", " 1500 meters ")))
check("parse in metres: 13000 m (over 12,192 m) and 'abc' rejected, 'empty' kept",
      P("13000")[0] is False and P("abc")[0] is False and P("")[1] == "empty")
print("    parse('abc'):", P("abc"))
check("parse error asks for metres", "metres" in str(P("abc")[1]))
check("bands (m): 90 -> 0, 120 -> 100, 350 -> 300, -150 -> -100", B(90) == 0 and B(120) == 100 and B(350) == 300 and B(-150) == -100)
check("hysteresis 15.24 m: 90 stays 100, 80 drops to 0; 290 stays 300, 280 drops to 100",
      B(90, 100) == 100 and B(80, 100) == 0 and B(290, 300) == 300 and B(280, 300) == 100)
check("crossings (m): 0->100 says 100, 100->300 says 300, 300->100 says 300, 300->0 says 100",
      C(0, 100) == 100 and C(100, 300) == 300 and C(300, 100) == 300 and C(300, 0) == 100)
lua.execute("ALT = 3000; M.setRef(5000); M.set('on'); hold(3); said(); TXT = {}")
check("on 610 m below the reference (1,524 m): nothing said at the start", said() == [])
lua.execute("fly(4800, 120)")
s = said(); print("    ", s)
check("climbing to -61 m: three hundred, one hundred metres below (no ft lines)", s == ["ref_300m_below.ogg", "ref_100m_below.ogg"])
lua.execute("fly(5400, 30); hold(3)")
s = said(); print("    ", s)
check("overshoot to +122 m: one hundred metres above", s == ["ref_100m_above.ogg"])
lua.execute("fly(5100, 20); hold(5)")
s = said(); print("    ", s)
check("back inside 100 m: one hundred metres above (approaching)", s == ["ref_100m_above.ogg"])
txt = list(g.TXT.values())
check("text 'One hundred metres above (reference 1,524 m)', 'Three hundred metres below'",
      any("One hundred metres above (reference 1,524 m)" in m for m in txt) and any("Three hundred metres below" in m for m in txt))
print("    status:", g.M.status)
check("status: deviation in metres ('+30 m')", re.match(r"^[+-]\d+ m", g.M.status) and " ft" not in g.M.status)
lua.execute("for i = 1, 40 do ALT = 5000 + ((i % 2 == 0) and 320 or 335); hold(0.5) end")   # 97.5 / 102.1 m
s = said(); print("    ", s)
check("hovering on the 100 m line (97.5 / 102.1 m): one call at most, no chatter", len(s) <= 1)
lua.execute("ALT = 5400; hold(3); said(); LOGS = {}; CFG.units = 'imperial'; hold(3)")
check("switch to imperial at +400 ft (band 100 m): nothing said, logged", said() == []
      and any("units imperial - bands start again" in l for l in g.LOGS.values()))
lua.execute("fly(5600, 20); hold(3)")
check("then imperial lines again: +600 ft says five hundred feet above", said() == ["ref_500_above.ogg"])
lua.execute("CFG.units = 'metric'; hold(3)")
check("switch back to metric at +183 m: nothing said", said() == [])
lua.execute("fly(5000, 60); hold(3)")
check("coming back in metric: one hundred metres above", said() == ["ref_100m_above.ogg"])
lua.execute("CFG.units = nil; M.set('off')")
check("units unset: imperial", lua.eval("M.units()") == "imperial" and lua.eval("M.show(5000)") == "5,000 ft")

# hook (from section 7): the mod's setting, the window row in metres, the metre clips played
hook.execute("if not WINDOW.Box.visible then WINDOW.hot['Ctrl+Shift+n']() end")
hook.execute(f"SAVED_CONFIG[{PKEY!r}].units = 'metric'; ALT_M = 3000 * 0.3048; frames(2)")
print("    ", hook.eval(f"{mb}.LblRefAlt.text"), "|", hook.eval(f"{mb}.BtnRefCall.tip"), "|", hook.eval(f"{mb}.RefInfo.text"))
check("window: 'Ref m', Calls tooltip '100 / 300 m'", hook.eval(f"{mb}.LblRefAlt.text") == "Ref m"
      and "100 / 300 m" in (hook.eval(f"{mb}.BtnRefCall.tip") or ""))
hook.execute(f"{mb}.EditRefAlt:setText('1500'); {mb}.EditRefAlt.keycb({mb}.EditRefAlt, 'return'); frames(1)")
check("Enter '1500': reference 1,500 m saved as feet, box '1500', info in m",
      abs(hook.eval(f"SAVED_CONFIG[{PKEY!r}].refAltFt") - 1500 / 0.3048) < 0.01 and hook.eval(f"{mb}.EditRefAlt.text") == "1500"
      and "1,500 m" in hook.eval(f"{mb}.RefInfo.text"))
hook.execute(f"{mb}.EditRefAlt:setText(''); {mb}.BtnRefSet:click(); frames(1)")
check("empty box + Set: altimeter 914 m to the nearest 10 m (910 m)",
      abs(hook.eval(f"SAVED_CONFIG[{PKEY!r}].refAltFt") - 910 / 0.3048) < 0.01 and hook.eval(f"{mb}.EditRefAlt.text") == "910")
hook.execute(f"{mb}.EditRefAlt:setText('abc'); {mb}.BtnRefSet:click(); frames(1)")
check("bad text: 'type it in metres'", "metres" in hook.eval("WINDOW.NavText.text"))
mission.execute("MSG = {}")
hook.execute(f"{mb}.EditRefAlt:setText('1500'); {mb}.BtnRefCall:click(); frames(1)")
check("Calls ON - reference 1,500 m", hook.eval(f"{mb}.BtnRefCall.text") == "Calls ON"
      and any("callouts ON - reference 1,500 m" in m for m in mission.eval("MSG").values()))
n0 = len(played())
hook.execute("for i = 1, 600 do ALT_M = 914.4 + i * (1480 - 914.4) / 600; frames(0.2) end; frames(4)")
p = [n for n in played()[n0:] if n.startswith("ref_")]; print("    ", p)
check("climb 914 -> 1480 m: three hundred, one hundred metres below played", p == ["ref_300m_below.ogg", "ref_100m_below.ogg"])
paths = [x.path for x in hook.eval("PLAYED").values() if x.name.startswith("ref_") and "m_" in x.name]
print("    ", paths[-1:] if paths else None)
check("metre clips found in the mod's Sounds", paths and not any("ref_" in l for l in logs("sound not found: ")))
check("text 'One hundred metres below (reference 1,500 m)'",
      any("One hundred metres below (reference 1,500 m)" in m for m in mission.eval("MSG").values()))
hook.execute(f"SAVED_CONFIG[{PKEY!r}].units = 'imperial'; frames(2)")
print("    ", hook.eval(f"{mb}.RefInfo.text"))
check("back to imperial in the mod: 'Ref ft', info in ft", hook.eval(f"{mb}.LblRefAlt.text") == "Ref ft"
      and hook.eval(f"{mb}.RefInfo.text").endswith(" ft"))
hook.execute(f"{mb}.BtnRefCall:click(); frames(1)")

print("\nALL PASS" if ok_all else "\nSOME FAILED")
