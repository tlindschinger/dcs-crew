# Offline test for the Mi-8MT crew calls (Aircraft/Mi-8MT/Crew/CrewCalls.lua v0.02).
# v1.20: section "270 L fuel light" (flight engineer fe_fuel_270.ogg, lamp arg 64 ASSUMED).
# Stand-ins only, not DCS: a simple flight-state model in Lua that sets the cockpit
# arguments with the ASSUMED Mi-8MTV2 mainpanel_init.lua scales (the same tables the
# module inverts), plus Export functions in SI units. Python 3 + lupa (Lua 5.1).
import os
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "Mi-8MT", "Crew", "CrewCalls.lua")
ok_all = True


def check(name, cond):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().MODULE = MODULE
lua.globals().HOVERTQ_OFF = True   # the hover power call has its own section (9)
lua.execute(open(os.path.join(HERE, "mi8_crewcalls_harness.lua"), encoding="utf-8").read())
g = lua.globals()


def run(code):
    lua.execute(code)


def lst(t):
    return [] if t is None else list(t.values())


def said():
    return lst(lua.eval("said()"))


def texts():
    return lst(lua.eval("texts()"))


def whos():
    return lst(lua.eval("whos()"))


def fresh(extra=""):
    run("reset(); " + extra)


def log_has(s):
    return bool(lua.eval("logHas(%r)" % s))


print("== 0. Module shape")
src = open(MODULE, encoding="utf-8").read()
check("module file has no tabs and no non-ASCII characters", "\t" not in src and all(ord(c) < 128 for c in src))
check("no 'verified in DCS' claim in the module", "verified in dcs" not in src.lower())
for fn in ("frame", "missionStart", "missionStop", "toggleAll", "status", "set"):
    check("M.%s is a function" % fn, lua.eval("type(M.%s)" % fn) == "function")
nloc = lua.eval("""(function()
  local n = 0
  local f = assert(loadfile(MODULE))
  return 0 end)()""")
check("module compiles under Lua 5.1", nloc == 0)

print("== 1. Decoding")
rt = lua.eval("""(function()
  local worst = 0
  for _, n in ipairs({'ralt','vvi','ias','nr','pitch','n1L','n1R','eprL','eprR','oat'}) do
    local gg = M.GAUGES[n]
    local lo, hi = gg.input[1], gg.input[#gg.input]
    for i = 0, 20 do
      local x = lo + (hi - lo) * i / 20
      local y = M.decode(n, enc(n, x))
      worst = math.max(worst, math.abs(y - x))
    end
  end
  return worst end)()""")
check("gauge round trip (argument -> units) for A-036, variometer, IAS, NR, pitch, N1, IR-117, RAM temp within 0.01", rt < 0.01)
check("A-036: 100 m = 0.475, 300 m = 0.625; rotor 95 % = 0.8636; IR-117 9.7 = 0.94",
      abs(lua.eval("enc('ralt', 100)") - 0.475) < 1e-6 and abs(lua.eval("enc('ralt', 300)") - 0.625) < 1e-6
      and abs(lua.eval("enc('nr', 95)") - 95 / 110) < 1e-6 and abs(lua.eval("enc('eprL', 9.7)") - 0.94) < 1e-6)
egt_ok = all(abs(lua.eval("M.decodeEgt(%r, %r)" % (e + err, e % 100)) - e) < 1e-6
             for e in (0, 45, 350, 780, 849.5, 850, 899, 900, 955, 990, 1000, 1050)
             for err in (-45, -20, 0, 20, 45))
check("PTIT two-needle decode: true value with the coarse needle within +-45 C", egt_ok)
check("PTIT decode without the fine needle = coarse value", lua.eval("M.decodeEgt(870, nil)") == 870)
nc = lambda n: lst(lua.eval("M.numberClips(%r)" % n))
dc = lambda x: lst(lua.eval("M.decimalClips(%r)" % x))
check("number clips: 98 -> n_90 d_8; 102 -> d_1 n_hundred w_and d_2; 15 -> n_15",
      nc(98) == ["n_90.ogg", "d_8.ogg"] and nc(102) == ["d_1.ogg", "n_hundred.ogg", "w_and.ogg", "d_2.ogg"]
      and nc(15) == ["n_15.ogg"])
check("decimal clips: 9.7 -> d_9 w_point d_7; 10.0 -> n_10 w_point d_0; 7.04 -> d_7 w_point d_0",
      dc(9.7) == ["d_9.ogg", "w_point.ogg", "d_7.ogg"] and dc(10.0) == ["n_10.ogg", "w_point.ogg", "d_0.ogg"]
      and dc(7.04) == ["d_7.ogg", "w_point.ogg", "d_0.ogg"])
check("rotor figure (threshold 92): 91.8 -> 91, 90.2 -> 90, 88.0 -> 88, 87.9 -> none",
      [lua.eval("M.rotorFigure(%r, 92)" % v) for v in (91.8, 90.2, 88.0, 87.9)] == [91, 90, 88, None])
check("figure words: 91 ninety-one, 90 ninety, 88 eighty-eight",
      [lua.eval("M.figureWords(%d)" % v) for v in (91, 90, 88)] == ["ninety-one", "ninety", "eighty-eight"])

print("== 2. Normal approach 800 ft to a hover and touchdown")
fresh("S.ralt = 800; S.ias = 60; S.tas = 60; S.fwd = 60; hold(3)")
check("cruise at 800 ft: nothing said", said() == [])
run("descend(800, 8, 500, function(f) S.ias = 60 * (1 - f); S.tas = S.ias; S.fwd = S.ias end)")
s = said(); print("    ", s)
check("descending 800 -> 8 ft at 500 fpm: 500, 300, 200, 100, 50 in order, once each",
      s == ["cp_500.ogg", "cp_300.ogg", "cp_200.ogg", "cp_100.ogg", "cp_50.ogg"])
check("texts start with 'Copilot: ', voice who = Copilot",
      all(t.startswith("Copilot: ") for t in texts()) and set(whos()) == {"Copilot"})
run("S.vs = 0; S.fwd = 0; S.right = 0; S.ias = 0; S.tas = 0; hold(10)")
check("steady 8 ft hover for 10 s: nothing said", said() == [])
run("S.ralt = 0; S.ground = true; hold(3)")
t = texts(); s = said(); w = whos(); print("    ", s, t)
check("touchdown: flight engineer 'Wheels down' once", s == ["fe_wheels_down.ogg"] and t == ["Engineer: Wheels down"]
      and w == ["Engineer"])
run("hold(10)")
check("on the ground afterwards: nothing more", said() == [])

print("== 3. Hysteresis and descent-only")
fresh("S.ralt = 400; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2)")
run("descend(400, 280, 600)")
check("400 -> 280: 300 once", said() == ["cp_300.ogg"])
run("climb(280, 340, 600); descend(340, 260, 600)")
check("back up to 340 (below re-arm 360) and down again: no second 300", said() == [])
run("climb(260, 380, 600); descend(380, 250, 600)")
check("up to 380 (above re-arm) and down again: 300 again", said() == ["cp_300.ogg"])
run("descend(250, 150, 120)")
check("through 200 at 120 fpm (not a descent for the calls): nothing", said() == [])

print("== 4. Hover taxi, ground taxi, fast descent, radar altimeter source")
fresh("S.ralt = 8; S.fwd = 8; hold(2)")
run("for i = 1, 80 do S.ralt = 8 + ((i % 2 == 0) and -4 or 4); S.vs = (i % 2 == 0) and -250 or 250; hold(0.5) end")
check("hover taxi at 4 - 12 ft, 8 kt forward, bobbing at 250 fpm: nothing", said() == [])
fresh("S.ralt = 0; S.ground = true; S.fwd = 15; hold(20)")
check("ground taxi at 15 kt: nothing", said() == [])
fresh("S.ralt = 520; S.ias = 40; S.tas = 40; S.fwd = 40; S.vs = -2000; hold(1); S.ralt = 180; hold(4)")
check("520 -> 180 ft between two checks: only 'Two hundred'", said() == ["cp_200.ogg"])
fresh("RALT_FLAG_SHOWN = true; SIM_OFS_FT = 0; S.ralt = 400; S.ias = 50; S.tas = 50; S.fwd = 50; hold(1); descend(400, 250, 600)")
check("A-036 flag shown: Export radar altitude used, 300 called, '(sim ralt)' in the status",
      said() == ["cp_300.ogg"] and "(sim ralt)" in g.M.status() and log_has("radar altitude from sim"))
fresh("S.ralt = 400; S.ias = 50; S.tas = 50; S.fwd = 50; hold(1); descend(400, 250, 600)")
check("flag hidden: cockpit A-036 used", said() == ["cp_300.ogg"] and log_has("radar altitude from cockpit"))
fresh("NO_ARGS = true; S.ralt = 400; S.vs = -600; S.ias = 50; S.tas = 50; hold(1); descend(400, 250, 600)")
check("no cockpit arguments at all: Export fallbacks, 300 still called", said() == ["cp_300.ogg"])

print("== 5. Vortex ring state (FM 10.9 p.300)")
fresh("S.ralt = 400; S.vs = -900; S.ias = 10; S.tas = 15; S.fwd = 15; S.pitch = 6; hold(1.6)")
s = said(); print("    ", s, texts())
check("900 fpm down at 15 kt, pitch 6 deg: 'Sink rate, watch your descent' within 1.6 s", s == ["cp_sinkrate.ogg"])
run("S.ralt = 1400; hold(20)")
check("continuing for 20 s: repeated at most every 8 s (2 more)", said() == ["cp_sinkrate.ogg", "cp_sinkrate.ogg"])
fresh("S.ralt = 600; S.vs = -700; S.ias = 15; S.tas = 15; S.fwd = 15; hold(5)")
check("700 fpm at 15 kt (glide needs over 790 fpm): nothing", said() == [])
fresh("S.ralt = 600; S.vs = -700; S.ias = 3; S.tas = 3; S.fwd = 3; hold(2)")
check("700 fpm at 3 kt (vertical, over 590 fpm): called", said() == ["cp_sinkrate.ogg"])
fresh("S.ralt = 600; S.vs = -1500; S.ias = 10; S.tas = 10; S.pitch = 1.5; hold(5)")
check("1500 fpm at 10 kt with flat pitch 1.5 deg (power off): nothing", said() == [])
fresh("S.ralt = 600; S.vs = -1500; S.ias = 60; S.tas = 60; S.fwd = 60; hold(5)")
check("1500 fpm at 60 kt: nothing", said() == [])
fresh("S.ralt = 15; S.vs = -900; S.ias = 5; S.tas = 5; hold(5)")
check("900 fpm below 20 ft: nothing", "cp_sinkrate.ogg" not in said())
fresh("S.pitch = nil; S.n1L = 70; S.n1R = 70; S.ralt = 600; S.vs = -1500; S.tas = 10; hold(5)")
check("no pitch gauge, both N1 70 % (power off): nothing", said() == [])

print("== 6. Drift calls (flight engineer)")
fresh("S.ralt = 10; hold(4)")
run("S.right = 3; hold(1.6)")
s = said(); t = texts(); w = whos(); print("    ", s, t)
check("established 10 ft hover, 3 kt right drift: 'Drifting right' by the flight engineer",
      s == ["fe_drift_right.ogg"] and t == ["Engineer: Drifting right"] and w == ["Engineer"])
run("hold(5)")
check("same drift 5 s later: nothing more yet (6 s gap)", said() == [])
run("S.right = 0; S.fwd = -3; hold(3.5)")
check("new direction back: 'Drifting back'", said() == ["fe_drift_back.ogg"])
fresh("S.ralt = 10; S.fwd = 3; hold(10)")
check("3 kt from the start (no established hover): nothing", said() == [])
fresh("S.ralt = 30; hold(4); S.right = 3; hold(5)")
check("at 30 ft (above the 20 ft window): nothing", said() == [])

print("== 7. Limits")
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); S.nr = 101; hold(3)")
check("rotor 101 %: 'High rotor' once", said() == ["cp_rotor_high.ogg"] and texts() == ["Copilot: High rotor"])
run("hold(10); S.nr = 99; hold(3); S.nr = 101; hold(3)")
check("down to 99 % (re-arm under 98) and up again: no second call", said() == [])
run("S.nr = 96; hold(1); S.nr = 101; hold(3)")
check("down to 96 % and up again: called again", said() == ["cp_rotor_high.ogg"])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); S.nr = 91.5; hold(3)")
s = said(); t = texts(); print("    ", s, t)
check("rotor 91.5 %: 'Low rotor, ninety-one' (cp_lowrotor n_90 d_1)",
      s == ["cp_lowrotor.ogg", "n_90.ogg", "d_1.ogg"] and t == ["Copilot: Low rotor, ninety-one"] and g.LINES == 1)
run("S.nr = 91.2; hold(5)")
check("steady at 91 %: nothing more", said() == [])
run("S.nr = 89.5; hold(3)")
check("decay to 89.5 %: 'Low rotor, eighty-nine'", said() == ["cp_lowrotor.ogg", "n_80.ogg", "d_9.ogg"])
run("texts(); S.nr = 86; hold(3)")
s = said(); t = texts()
check("under 88 %: 'Low rotor, low rotor'", s == ["cp_lowrotor.ogg", "cp_lowrotor.ogg"] and t == ["Copilot: Low rotor, low rotor"])
run("S.nr = 95; hold(3); S.nr = 91.5; hold(3)")
check("recovered to 95 % and down again: called again", said() == ["cp_lowrotor.ogg", "n_90.ogg", "d_1.ogg"])
fresh("S.ralt = 0; S.ground = true; hold(1); S.nr = 85; S.pitch = 10; hold(5)")
check("rotor 85 % on the ground, pitch pulled: nothing", said() == [])
fresh("S.nr = 0; S.ralt = 60; S.ground = nil; hold(3)")
check("load at 60 ft with the rotor stopped (onGround unknown): nothing", said() == [])
fresh("S.ralt = 500; S.tas = 70; S.fwd = 70; S.n1L = 72; S.n1R = 72; S.pitch = 1.5; hold(1); S.nr = 91; hold(3)")
check("autorotation (both N1 72 %), rotor 91 %: nothing (90-100 % range)", said() == [])
run("S.nr = 89.5; hold(3)")
check("autorotation, rotor 89.5 %: 'Low rotor, eighty-nine'", said() == ["cp_lowrotor.ogg", "n_80.ogg", "d_9.ogg"])
fresh("S.ralt = 500; S.tas = 70; S.fwd = 70; S.n1L = 72; S.n1R = 72; hold(1); S.ralt = 10; S.nr = 85; hold(3)")
check("autorotative touchdown at 10 ft, rotor 85 %: nothing", said() == [])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); S.egtL = 995; hold(3)")
s = said(); t = texts()
check("left PTIT 995 C: 'Left engine, EGT high'", s == ["cp_egt_high_left.ogg"] and t == ["Copilot: Left engine, EGT high"])
run("S.egtL = 980; hold(3); S.egtL = 995; hold(3)")
check("980 C (re-arm under 970) and up again: no second call", said() == [])
run("S.egtL = 900; hold(1); S.egtR = 1000; hold(3)")
check("right PTIT 1000 C: 'Right engine, EGT high'", said() == ["cp_egt_high_right.ogg"])
fresh("S.ralt = 0; S.ground = true; S.egtL = 960; hold(3)")
check("PTIT 960 C on the ground: nothing", said() == [])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); S.n1R = 101.5; hold(3)")
check("right N1 101.5 %: 'Right engine, N-one high'", said() == ["cp_n1_high_right.ogg"]
      and texts() == ["Copilot: Right engine, N-one high"])
run("S.n1R = 100.5; hold(3); S.n1R = 101.5; hold(3)")
check("100.5 % (re-arm under 99.5) and up again: no second call", said() == [])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; S.n1L = 92; S.n1R = 92; hold(1); S.n1L = 60; S.n1R = 98; hold(3)")
s = said(); t = texts()
check("left N1 60 %, right 98 %: 'Left engine RPM low'", s == ["cp_engine_low_left.ogg"]
      and t == ["Copilot: Left engine RPM low"])
run("hold(10)")
check("staying failed: no repeat", said() == [])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); S.n1L = 75; S.n1R = 78; hold(5)")
check("both engines 75-78 % (flat pitch descent): no engine low", said() == [])
fresh("S.ralt = 0; S.ground = true; S.n1L = 0; S.n1R = 75; hold(5)")
check("one engine running on the ground: no engine low", said() == [])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); S.n1L = 60; S.n1R = 98; S.nr = 89.5; hold(5)")
s = said(); print("    ", s)
check("engine failure with rotor decay: low rotor first, then the engine call",
      s == ["cp_lowrotor.ogg", "n_80.ogg", "d_9.ogg", "cp_engine_low_left.ogg"])
fresh("S.ralt = 500; S.tas = 80; S.fwd = 80; hold(1); MISSING = { ['n_90.ogg'] = true }; S.nr = 91.5; hold(3)")
check("number clip missing: 'Low rotor' only, full text", said() == ["cp_lowrotor.ogg"]
      and texts() == ["Copilot: Low rotor, ninety-one"])

print("== 8. Spacing, switches, pause, frame(false), errors")
fresh("S.ralt = 400; S.ias = 50; S.tas = 50; S.fwd = 50; hold(1); S.nr = 101; S.egtL = 995")
run("descend(400, 280, 600)")
s = said(); print("    ", s)
check("several calls at once: all said, limits first", s[:2] == ["cp_rotor_high.ogg", "cp_egt_high_left.ogg"])
fresh("S.ralt = 400; hold(1); M.set('limits', false); S.nr = 101; hold(3)")
check("M.set('limits', false): no high rotor call, saved", said() == [] and g.SAVED and g.CFG.crewLimits is False)
fresh("S.ralt = 400; hold(2); S.nr = 101; for i = 1, 100 do T = T + 0.05; M.frame(false) end")
check("M.frame(false) (not in the Mi-8): nothing", said() == [])
fresh("S.ralt = 400; hold(2); S.nr = 101; for i = 1, 100 do M.frame(true) end")
check("pause (model time stopped): nothing", said() == [])
run("hold(3)")
check("after the pause: the call comes", said() == ["cp_rotor_high.ogg"])
fresh("S.ralt = 400; S.ias = 50; S.tas = 50; S.fwd = 50; hold(1)")
r1 = lua.eval("M.toggleAll()")
run("S.nr = 101; descend(400, 250, 600)")
check("M.toggleAll(): returns false (off), nothing said, status says OFF", r1 is False and said() == []
      and "crew calls OFF" in g.M.status())
r2 = lua.eval("M.toggleAll()")
run("hold(5)")
check("M.toggleAll() again: returns true, nothing said for what happened while off", r2 is True and said() == [])
fresh("DCS_ERRORS = true; S.ralt = 300; hold(3)")
check("every DCS call raising errors: no Lua error, nothing said", said() == [])
fresh("S.ralt = 300; S.tas = 70; S.nr = 95; S.n1L = 91; S.n1R = 92; S.egtL = 801; S.egtR = 812; hold(1); M.set('hover', false)")
st = g.M.status(); print("    ", st)
check("status shows RA, NR, N1, EGT, EPR, OAT and switched-off groups",
      "RA 300 ft" in st and "NR 95" in st and "N1 91/92" in st and "EGT 801/812" in st and "EPR 8.0/8.0" in st
      and "OAT 15" in st and "off: hover" in st)
fresh("S.ralt = 300; hold(61)")
check("raw log line after 60 s airborne lists args 34 33 16 24 42 36 40 41 43-46 37 38 39 904",
      log_has("raw ralt34=") and log_has("ir117 37=") and log_has("ram904="))
fresh("S.ralt = 400; hold(1); S.nr = 101; hold(0.1); M.missionStop(); M.missionStart(); hold(1)")
check("missionStop / missionStart: no Lua error", True)

print("== 9. Hover power call")
run("HOVERTQ_OFF = false")


def takeoff(extra=""):
    fresh("S.ground = true; S.ralt = 0; hold(2); " + extra + "; S.ground = false; climb(0, 10, 300); S.vs = 0; hold(3.5)")


takeoff("S.oat = 15; S.eprL = 9.4; S.eprR = 9.7")
s = said(); t = texts(); print("    ", s, t)
check("take-off check, OAT 15 C: 'Hovering at 9.7 EPR' (higher engine), one line",
      s == ["cp_hovering_at.ogg", "d_9.ogg", "w_point.ogg", "d_7.ogg", "w_epr.ogg"]
      and t == ["Copilot: Hovering at 9.7 EPR"] and g.LINES == 1)
check("log says the OAT source (mission atmosphere) and EPR", log_has("OAT 15.0 C from mission atmosphere - EPR"))
run("hold(20)")
check("staying in the hover: said once", said() == [])
takeoff("S.oat = 30; S.n1L = 97.6; S.n1R = 96.0")
s = said(); t = texts(); print("    ", s, t)
check("OAT 30 C: 'Hovering 98 percent' from the higher N1",
      s == ["cp_hovering.ogg", "n_90.ogg", "d_8.ogg", "w_percent.ogg"] and t == ["Copilot: Hovering 98 percent"])
takeoff("S.oat = 24; S.n1L = 95; S.n1R = 95")
check("OAT exactly 24 C: percent", said() == ["cp_hovering.ogg", "n_90.ogg", "d_5.ogg", "w_percent.ogg"])
takeoff("NO_CTX_OAT = true; S.ram = 10; S.eprL = 8.3; S.eprR = 8.1")
check("no mission OAT, RAM_Temp 10 C: EPR, source RAM_Temp arg 904 logged",
      said() == ["cp_hovering_at.ogg", "d_8.ogg", "w_point.ogg", "d_3.ogg", "w_epr.ogg"]
      and log_has("from RAM_Temp arg 904 - EPR"))
takeoff("NO_CTX_OAT = true; S.ram = nil; S.n1L = 94; S.n1R = 93")
check("no OAT at all: percent", said() == ["cp_hovering.ogg", "n_90.ogg", "d_4.ogg", "w_percent.ogg"]
      and log_has("OAT not known - N1 percent"))
takeoff("S.eprL = nil; S.eprR = nil; S.n1L = 94; S.n1R = 93")
check("OAT 15 C but IR-117 not readable: percent", said() == ["cp_hovering.ogg", "n_90.ogg", "d_4.ogg", "w_percent.ogg"])
takeoff("S.eprL = 10; S.eprR = 9.2")
check("EPR 10.0: n_10 w_point d_0", said() == ["cp_hovering_at.ogg", "n_10.ogg", "w_point.ogg", "d_0.ogg", "w_epr.ogg"])
fresh("S.ground = true; hold(2); S.ground = false; climb(0, 10, 300); S.vs = 0; hold(2.5)")
check("only 2.5 s in the hover: nothing yet", said() == [])
fresh("S.ground = true; hold(2); S.ground = false; climb(0, 10, 300); S.vs = 300; hold(5)")
check("climbing at 300 fpm through the band: nothing (not level)", said() == [])
fresh("S.ground = true; hold(2); S.ground = false; climb(0, 30, 300); S.vs = 0; hold(5)")
check("hover at 30 ft after take-off: called once", said()[:1] == ["cp_hovering_at.ogg"])
takeoff("MISSING = { ['cp_hovering_at.ogg'] = true }")
check("cp_hovering_at.ogg missing: text only", said() == [] and texts() == ["Copilot: Hovering at 8.0 EPR"])
takeoff("MISSING = { ['w_epr.ogg'] = true }")
check("w_epr.ogg missing: said without the unit", said() == ["cp_hovering_at.ogg", "d_8.ogg", "w_point.ogg", "d_0.ogg"])
fresh("S.ralt = 300; S.tas = 60; S.fwd = 60; S.ias = 60; hold(2); descend(300, 40, 500, function(f) S.fwd = 60 * (1 - f); S.tas = S.fwd; S.ias = S.fwd end); S.vs = 0; S.fwd = 0; S.tas = 0; S.ias = 0; hold(3.5)")
s = [x for x in said() if not x.startswith("cp_") or x.startswith("cp_hover")]
check("landing hover at 40 ft after flight: hover call once", s[:1] == ["cp_hovering_at.ogg"])
run("hold(20)")
check("landing hover continues: no repeat", said() == [])
takeoff("M.set('hovertq', false)")
check("M.set('hovertq', false): no hover call", said() == [] and g.CFG.hoverTorqueCall is False)

print("== Units setting: metric approach callouts (v1.09)")
g.HOVERTQ_OFF = True
FT = 3.2808399
check("metric trigger points in ft: 200 m = 656.2, 100 m = 328.1, 50 m = 164.0, 20 m = 65.6",
      [round(lua.eval("M.LINESETS.metric[%d].ft" % i), 1) for i in (1, 2, 3, 4)] == [656.2, 328.1, 164.0, 65.6])
fresh("S.ralt = 800; S.ias = 60; S.tas = 60; S.fwd = 60; hold(3)")
run("descend(800, 8, 500, function(f) S.ias = 60 * (1 - f); S.tas = S.ias; S.fwd = S.ias end)")
check("imperial (units not set): 500, 300, 200, 100, 50 ft unchanged",
      said() == ["cp_500.ogg", "cp_300.ogg", "cp_200.ogg", "cp_100.ogg", "cp_50.ogg"])
fresh("CFG.units = 'imperial'; S.ralt = 800; S.ias = 60; S.tas = 60; S.fwd = 60; hold(3)")
run("descend(800, 8, 500)")
check("units = 'imperial': the ft lines", said() == ["cp_500.ogg", "cp_300.ogg", "cp_200.ogg", "cp_100.ogg", "cp_50.ogg"])
fresh("CFG.units = 'metric'; S.ralt = 800; S.ias = 60; S.tas = 60; S.fwd = 60; hold(3); texts()")
run("descend(800, 8, 500, function(f) S.ias = 60 * (1 - f); S.tas = S.ias; S.fwd = S.ias end)")
s = said(); t = texts(); w = list(lua.eval("whos()").values()); print("    ", s, t)
check("metric: 800 -> 8 ft at 500 fpm: cp_200, cp_100, cp_50, cp_20 (200 / 100 / 50 / 20 m) in order, once each",
      s == ["cp_200.ogg", "cp_100.ogg", "cp_50.ogg", "cp_20.ogg"])
check("metric texts: Two hundred, One hundred, Fifty, Twenty, by the copilot",
      t == ["Copilot: Two hundred", "Copilot: One hundred", "Copilot: Fifty", "Copilot: Twenty"]
      and set(w) == {"Copilot"})
fresh("CFG.units = 'metric'; S.ralt = 700; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2)")
run("descend(700, 658, 500)")
check("metric: 700 -> 658 ft (above 200 m = 656.2 ft): nothing", said() == [])
run("descend(658, 640, 500)")
check("metric: through 656 ft: 'Two hundred' (200 m)", said() == ["cp_200.ogg"])
fresh("CFG.units = 'metric'; S.ralt = 540; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2)")
run("descend(540, 470, 500)")
check("metric: through 500 ft: nothing (no ft line)", said() == [])
print("   metric re-arm (200 m line: 656.2 ft + 131.2 = 787.4 ft)")
fresh("CFG.units = 'metric'; S.ralt = 700; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2)")
run("descend(700, 600, 600)")
check("700 -> 600 ft: 200 m once", said() == ["cp_200.ogg"])
run("climb(600, 780, 600); descend(780, 600, 600)")
check("back up to 780 ft (below the 787 ft re-arm) and down again: no second call", said() == [])
run("climb(600, 800, 600); descend(800, 600, 600)")
check("up to 800 ft (above re-arm) and down again: 200 m again", said() == ["cp_200.ogg"])
fresh("CFG.units = 'metric'; S.ralt = 400; S.ias = 40; S.tas = 40; S.fwd = 40; S.vs = -2000; hold(1); S.ralt = 40; hold(4)")
check("metric: 400 -> 40 ft between two checks: only the lowest line, 'Twenty'", said() == ["cp_20.ogg"])
fresh("CFG.units = 'metric'; S.ralt = 400; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2); descend(400, 300, 120)")
check("metric: through 100 m at 120 fpm: nothing (same sink-rate gate)", said() == [])
print("   mid-flight units change")
fresh("S.ralt = 600; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2)")
run("descend(600, 520, 500); CFG.units = 'metric'; hold(2); descend(520, 480, 500)")
s = said(); print("    ", s)
check("imperial -> metric at 520 ft while descending, on through 500 ft: nothing", s == [])
check("the change is logged ('approach lines now metric')", any("approach lines now metric" in l for l in g.LOGS.values()))
run("descend(480, 300, 500)")
check("then through 100 m (328 ft): 'One hundred' only", said() == ["cp_100.ogg"])
run("CFG.units = 'imperial'; hold(2); descend(300, 290, 500)")
check("metric -> imperial at 300 ft, then through 290 ft: nothing (300 ft not re-armed)", said() == [])
run("descend(290, 190, 500)")
check("then through 200 ft: 'Two hundred'", said() == ["cp_200.ogg"])
fresh("S.ralt = 340; S.ias = 50; S.tas = 50; S.fwd = 50; hold(2)")
run("for i = 1, 20 do CFG.units = (i % 2 == 0) and 'metric' or 'imperial'; hold(0.5) end")
check("switching units 20 times while level at 340 ft: nothing said", said() == [])
fresh("CFG.units = 'metric'; MISSING = { ['cp_20.ogg'] = true }; S.ralt = 120; S.ias = 40; S.tas = 40; S.fwd = 40; hold(2); texts()")
run("descend(120, 40, 500)")
check("cp_20.ogg missing: text only 'Copilot: Twenty'", said() == [] and texts() == ["Copilot: Twenty"])
run("MISSING = nil")
print("   status")
fresh("S.ralt = 300; S.tas = 70; hold(1)")
check("imperial status: 'RA 300 ft'", g.M.status().startswith("RA 300 ft "))
run("CFG.units = 'metric'; hold(0.5)")
st = g.M.status(); print("    ", st)
check("metric status: 'RA 91 m', VS and KT as before", st.startswith("RA 91 m ") and "VS 0" in st and "KT 70" in st)
fresh("CFG.units = 'metric'; RALT_FLAG_SHOWN = true; S.ralt = 400; S.tas = 50; hold(1)")
st = g.M.status(); print("    ", st)
check("metric status from the sim radar altitude: 'RA 122 m (sim ralt)'", st.startswith("RA 122 m (sim ralt)"))

print("== Hover power call: no height limits (v1.13)")
g.HOVERTQ_OFF = False
SRC = open(MODULE, encoding="utf-8").read()
run("""function lift(h)
  S.ground = true; S.ralt = 0; hold(2); said(); texts()
  S.ground = false; S.ralt = h; S.vs = 0; S.fwd = 0; S.right = 0; S.ias = 0; S.tas = 0
end""")
def heads():
    return [x for x in said() if x == "cp_hovering_at.ogg"]
check("defaults: no crewHoverTqMinFt / crewHoverTqMaxFt; crewHoverTqFlownFt 50, crewHoverMaxFt 20 (drift) unchanged",
      "crewHoverTqMinFt =" not in SRC and "crewHoverTqMaxFt =" not in SRC
      and g.M.DEF.crewHoverTqMinFt is None and g.M.DEF.crewHoverTqMaxFt is None
      and g.M.DEF.crewHoverTqFlownFt == 50 and g.M.DEF.crewHoverMaxFt == 20)
for h in (2, 20, 45, 55, 60, 150, 300):
    fresh(); run("lift(%d); hold(4)" % h)
    check("hover at %d ft after lift-off, 4 s: one hover call" % h, heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(2); hold(4)"); heads(); run("hold(30)")
check("2 ft hover continues 30 s: no repeat", heads() == [])
fresh(); run("lift(150); hold(4)"); heads(); run("hold(30)")
check("150 ft OGE hover continues 30 s: no repeat", heads() == [])
fresh(); run("lift(55); hold(4)"); heads(); run("hold(30)")
check("55 ft hover continues 30 s: no repeat", heads() == [])
run("for i = 1, 30 do S.ralt = 55 + ((i % 2 == 0) and -8 or 8); S.vs = (i % 2 == 0) and -150 or 150; hold(0.5) end")
check("55 ft hover bobbing +-8 ft at 150 fpm: no repeat", heads() == [])
print("   the take-off check alone (flown gate moved out of the way: crewHoverTqFlownFt = 1000)")
for h in (1, 2, 5, 6, 60, 61, 150, 300):
    fresh("CFG.crewHoverTqFlownFt = 1000"); run("lift(%d); hold(5)" % h)
    check("take-off check at %d ft: called" % h, heads() == ["cp_hovering_at.ogg"])
fresh("CFG.crewHoverTqMinFt = 6; CFG.crewHoverTqMaxFt = 60"); run("lift(2); hold(4)")
check("old saved config crewHoverTqMinFt 6 / MaxFt 60: ignored, 2 ft hover called", heads() == ["cp_hovering_at.ogg"])
fresh("CFG.crewHoverTqMinFt = 6; CFG.crewHoverTqMaxFt = 60; CFG.crewHoverTqFlownFt = 1000"); run("lift(150); hold(4)")
check("old saved config keys: ignored, 150 ft take-off check called", heads() == ["cp_hovering_at.ogg"]
      and not any("crewHoverTqM" in l for l in g.LOGS.values()))
print("   hover taxi from 5 ft to a 150 ft OGE hover (confined area)")
fresh(); run("lift(5); hold(4)")
check("5 ft take-off hover: called", heads() == ["cp_hovering_at.ogg"])
run("S.fwd = 3; S.ias = 3; S.tas = 3; climb(5, 150, 300); S.vs = 0; S.fwd = 0; S.ias = 0; S.tas = 0; hold(2.5)")
check("slow climb (3 kt, 300 fpm) to 150 ft: nothing during the climb or before 3 s level", heads() == [])
run("hold(1)")
check("150 ft hover after the 5 ft call: called again once", heads() == ["cp_hovering_at.ogg"])
run("hold(30)")
check("150 ft hover continues: no repeat", heads() == [])
fresh(); run("lift(5); hold(4)"); heads(); run("S.fwd = 3; climb(5, 20, 300); S.vs = 0; S.fwd = 0; hold(10)")
check("unchanged: 5 ft call, then a 20 ft hover (not above the 50 ft flown gate): no second call", heads() == [])
print("   above 50 ft (landing-hover rule, as before)")
fresh(); run("lift(100); hold(4)")
check("hover at 100 ft after lift-off: one call", heads() == ["cp_hovering_at.ogg"])
run("hold(30)")
check("v1.09 fix: 100 ft hover continues 30 s: no repeat (was every 3 s)", heads() == [])
run("descend(100, 30, 300); S.vs = 0; hold(4)")
check("then down to a 30 ft hover: called again (moved more than 20 ft, was above 50 ft)", heads() == ["cp_hovering_at.ogg"])
run("hold(20)")
check("30 ft hover continues: no repeat", heads() == [])
fresh(); run("lift(300); S.fwd = 3; S.ias = 3; S.tas = 3; hold(4)")
check("300 ft slow hover (3 kt): one call", heads() == ["cp_hovering_at.ogg"])
fresh("CFG.units = 'metric'"); run("lift(150); hold(4)")
check("metric setting: the same (150 ft hover called)", heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(150); hold(4); said(); S.ground = true; S.ralt = 0; hold(2); S.ground = false; S.ralt = 0.5; hold(5)")
check("flag 9717 airborne at 0.5 ft: called (only the on-ground test gates it)", heads() == ["cp_hovering_at.ogg"])
fresh(); run("S.ground = true; S.ralt = 0; hold(10)")
check("on the ground (flag 9717): no call", heads() == [])
print("   drift calls unchanged (crewHoverMaxFt 20)")
fresh("CFG.hoverTorqueCall = false"); run("lift(150); hold(5); said(); S.right = 3; hold(8)")
check("150 ft hover drifting right 3 kt: no drift call (above crewHoverMaxFt 20)",
      not any("drift" in x for x in said()))
fresh("CFG.hoverTorqueCall = false"); run("lift(10); hold(5); said(); S.right = 3; hold(8)")
check("10 ft hover drifting right 3 kt: flight engineer 'Drifting right' as before", "fe_drift_right.ogg" in said())
g.HOVERTQ_OFF = True

print("== 270 L fuel light, flight engineer (v1.20)")
FUEL = "fe_fuel_270.ogg"
FUEL_TXT = "Engineer: Fuel, two hundred seventy litres"
def fuel_said():
    return [x for x in said() if x == FUEL]
def fuel_texts():
    return [x for x in texts() if x == FUEL_TXT]
cruise = "S.ralt = 1000; S.ias = 100; S.tas = 100; S.fwd = 100; hold(1); said(); texts(); "
check("defaults: crewFuel270HoldS 1, crewFuel270RearmS 5; group 'fuel', config key crewFuel270",
      g.M.DEF.crewFuel270HoldS == 1.0 and g.M.DEF.crewFuel270RearmS == 5 and 'fuel = "crewFuel270"' in SRC
      and "ASSUMED" in SRC.split("--   64 270 L FUEL")[1][:200])
fresh(cruise + "LAMP270 = 1; hold(0.9)")
check("light on in cruise: nothing before 1 s", fuel_said() == [])
run("hold(0.6)")
w = whos()
check("light on 1 s: flight engineer 'Fuel, two hundred seventy litres' once", fuel_said() == [FUEL])
run("LAMP270 = 1; hold(1)")
check("text 'Engineer: Fuel, two hundred seventy litres'", fuel_texts() == [FUEL_TXT])
fresh(cruise + "LAMP270 = 1; hold(2)"); whos_l = whos(); said()
check("speaker is the engineer", "Engineer" in whos_l)
run("hold(120)")
check("light stays on 2 min: no repeat", fuel_said() == [])
check("status shows '270 L' while the light is on", "270 L" in g.M.status())
fresh(cruise + "flash(30, 1.0)")
check("light flashing (flasher, 1 s period) 30 s: one call", fuel_said() == [FUEL])
fresh(cruise + "flash(30, 3.0)")
check("light flashing slowly (3 s period, 1.5 s dark) 30 s: one call", fuel_said() == [FUEL])
fresh(cruise + "LAMP270 = 1; hold(3); said(); LAMP270 = 0; hold(4); LAMP270 = 1; hold(3)")
check("off 4 s (under the 5 s re-arm), on again: no repeat", fuel_said() == [])
run("LAMP270 = 0; hold(6); LAMP270 = 1; hold(3)")
check("off 6 s (over 5 s), on again: called again once", fuel_said() == [FUEL])
fresh(cruise + "LAMP270 = 1; hold(0.1); LAMP270 = 0; hold(10)")
check("single-sample flicker: no call", fuel_said() == [])
fresh(cruise + "LAMP270 = 0.4; hold(5)")
check("lamp arg 0.4 (under 0.5): not taken as lit", fuel_said() == [])
fresh(cruise + "LAMP270 = 0.9; hold(2)")
check("lamp arg 0.9: lit, called", fuel_said() == [FUEL])
print("   on the ground / start-up")
fresh("S.ground = true; S.ralt = 0; S.nr = 0; S.n1L = 0; S.n1R = 0; LAMP270 = 1; hold(60)")
check("cold start on the ground with a low tank, light on 60 s: no call", fuel_said() == [] and fuel_texts() == [])
run("S.nr = 95; S.n1L = 90; S.n1R = 90; hold(30)")
check("rotor up on the ground, light on: still no call", fuel_said() == [])
run("S.ground = false; S.ralt = 5; hold(0.8)")
check("lift-off with the light on: nothing in the first 0.8 s", fuel_said() == [])
run("hold(1)")
check("lift-off with the light on: called once airborne (after 1 s)", fuel_said() == [FUEL])
run("S.ralt = 1000; hold(60)")
check("and not again in flight", fuel_said() == [])
fresh("S.ground = true; S.ralt = 0; LAMP270 = 1; hold(5); LAMP270 = 0; hold(10)")
check("light on at start-up then off on the ground: no call", fuel_said() == [])
fresh(cruise + "LAMP270 = 1; hold(3); said(); S.ground = true; S.ralt = 0; hold(20); S.ground = false; S.ralt = 5; hold(5)")
check("called in flight, landed and lifted again with the light still on: no repeat", fuel_said() == [])
print("   lamp check switch (FLASHER test makes the light flash, FM p.206)")
fresh(cruise + "CHECK_SW = 1; flash(10, 1.0); CHECK_SW = 0; LAMP270 = 0; hold(10)")
check("FLASHER check (switch arg 150 = 1) 10 s in flight: no call", fuel_said() == [])
fresh(cruise + "CHECK_SW = -1; flash(10, 1.0); CHECK_SW = 0; LAMP270 = 0; hold(10)")
check("check switch the other way (-1): no call", fuel_said() == [])
fresh(cruise + "CHECK_SW = 1; flash(5, 1.0); CHECK_SW = 0; flash(4, 1.0)")
check("real light flashing on after the check: nothing within 5 s of the switch back at OFF", fuel_said() == [])
run("flash(4, 1.0)")
check("then called once", fuel_said() == [FUEL])
check("check switch logged", log_has("lamp check switch (arg 150) out of OFF"))
print("   switches, clip missing, errors")
fresh(cruise + "MISSING['fe_fuel_270.ogg'] = true; LAMP270 = 1; hold(3)")
check("clip missing: text only", fuel_said() == [] and fuel_texts() == [FUEL_TXT]
      and log_has("fe_fuel_270.ogg not in the Sounds folder - text only"))
fresh("CFG.crewFuel270 = false; M.missionStart(); " + cruise + "LAMP270 = 1; hold(5)")
check("crewFuel270 = false: nothing", fuel_said() == [] and fuel_texts() == [])
run("M.set('fuel', true); hold(5)")
check("switched on during the same light-on: no late call", fuel_said() == [])
fresh(cruise)
msg = lua.eval("M.set('fuel', false)")
check("M.set('fuel', false): saved, listed in the set message", g.CFG.crewFuel270 is False and g.SAVED
      and "fuel off" in msg)
run("LAMP270 = 1; hold(5)")
check("group off: nothing, status lists fuel as off", fuel_said() == [] and "fuel" in g.M.status().split("off: ")[-1])
fresh(cruise + "M.toggleAll(); LAMP270 = 1; hold(5)")
check("all crew calls off: nothing", fuel_said() == [])
fresh(cruise + "S.nr = 101; LAMP270 = 1; hold(6)")
s1 = said()
check("high rotor and the light together: rotor first, then the fuel call 2 s later",
      "cp_rotor_high.ogg" in s1 and FUEL in s1 and s1.index("cp_rotor_high.ogg") < s1.index(FUEL))
fresh(cruise + "LAMP270 = nil; hold(5)")
check("lamp arg not readable: no call, no error", fuel_said() == [])
fresh(cruise + "LAMP270 = 1; DCS_ERRORS = true; hold(3); DCS_ERRORS = false; hold(0.5)")
check("DCS errors while the light is on: no Lua error", True)
fresh(cruise + "LAMP270 = 1; hold(3); said(); M.missionStop(); M.missionStart(); " + cruise + "LAMP270 = 1; hold(3)")
check("new mission with the light on in flight: called again", fuel_said() == [FUEL])
fresh(cruise + "LAMP270 = 1; hold(0.5); M.frame(false); hold(0.8)")
check("frame(false) (left the Mi-8) half-way: the 1 s starts again", fuel_said() == [])
run("hold(1)")
check("then called", fuel_said() == [FUEL])
fresh("S.ralt = 300; LAMP270 = 1; CHECK_SW = 0; hold(61)")
check("raw log line has lamp64 and check150", log_has("fuel270 lamp64=1.0000 check150=0.0000"))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
