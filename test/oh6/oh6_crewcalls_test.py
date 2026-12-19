# Offline test for the OH-6A crew calls (Aircraft/OH-6A/Crew/CrewCalls.lua v0.01).
# Stand-ins only, not DCS: a flight-state model in Lua (oh6_crewcalls_harness.lua)
# that sets the cockpit arguments with the module's ASSUMED scales, plus Export
# functions in SI units. Python 3 + lupa (Lua 5.1).
import os
import re
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "OH-6A", "Crew", "CrewCalls.lua")
ok_all = True


def check(name, cond):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(("PASS " if cond else "FAIL ") + name)


lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().MODULE = MODULE
lua.globals().HOVERTQ_OFF = True   # the hover call has its own section (6)
lua.execute(open(os.path.join(HERE, "oh6_crewcalls_harness.lua"), encoding="utf-8").read())
g = lua.globals()


def run(code):
    lua.execute(code)


def said():
    return list(lua.eval("said()").values())


def texts():
    return list(lua.eval("texts()").values())


def whos():
    return list(lua.eval("whos()").values())


def fresh(extra=""):
    run("reset(); " + extra)


def ev(code):
    return lua.eval(code)


SRC = open(MODULE, encoding="utf-8").read()

print("== 1. Source, defaults, decoding")
check("no emojis / non-ASCII characters in the module", all(ord(c) < 128 for c in SRC))
body = SRC.split("return function(ctx)", 1)[1]
nloc = len(re.findall(r"^    local ", body, re.M)) + sum(
    len(m.group(1).split(",")) - 1 for m in re.finditer(r"^    local ([\w ,]+)=", body, re.M))
check("main chunk locals well under 200 (%d)" % nloc, nloc < 150)


def gauge_block(k):
    # the header lines of one gauge: its "--   NNN name" line up to the next gauge or the end of the list
    m = re.search(r"^--\s+%s\s.*\n(?:--\s{10,}.*\n)*" % k, SRC, re.M)
    return m.group(0) if m else ""


check("every unconfirmed cockpit scale marked ASSUMED in the header (TOT, N2, VSI)",
      all("ASSUMED" in gauge_block(k) for k in ("312 TOT", "309 N2", "303 VSI")))
check("v1.12: torque, N1 and rotor scales confirmed by Toni, no longer ASSUMED",
      all("Confirmed by Toni, 25 Nov 2026" in re.sub(r"\s*\n--\s+", " ", gauge_block(k))
          and "no longer ASSUMED" in gauge_block(k) for k in ("310 torque", "311 N1", "308 rotor")))
check("header says there is no radar altimeter and the sim's AGL is used",
      "no radar altimeter" in SRC and "LoGetAltitudeAboveGroundLevel" in SRC)
d = {k: ev("M.DEF." + k) for k in ("crewTorqueMaxPsi", "crewTotMaxC", "crewTotTransientC", "crewN1MaxPct",
                                   "crewRotorHighRpm", "crewRotorLowRpm", "crewHoverTqMinFt", "crewHoverTqMaxFt",
                                   "crewHoverTqFlownFt", "crewTorqueFullScalePsi", "crewN1PctAtFull",
                                   "crewRotorRpmAt100")}
print("    ", d)
check("manual limits: torque 80.3 psi, TOT 749 / 843 C (p.11), N1 104 % (p.11), rotor 514 / 465 rpm (p.12)",
      d["crewTorqueMaxPsi"] == 80.3 and d["crewTotMaxC"] == 749 and d["crewTotTransientC"] == 843
      and d["crewN1MaxPct"] == 104 and d["crewRotorHighRpm"] == 514 and d["crewRotorLowRpm"] == 465)
check("v1.13: no hover power height band (crewHoverTqMinFt / MaxFt gone), flown gate 50 ft, drift crewHoverMaxFt 15",
      d["crewHoverTqMinFt"] is None and d["crewHoverTqMaxFt"] is None and d["crewHoverTqFlownFt"] == 50
      and ev("M.DEF.crewHoverMaxFt") == 15 and "crewHoverTqMinFt =" not in SRC and "crewHoverTqMaxFt =" not in SRC)
check("scales: torque 120 psi full sweep, N1 120 % at arg 1, rotor 468 rpm at 100 %",
      d["crewTorqueFullScalePsi"] == 120 and d["crewN1PctAtFull"] == 120 and d["crewRotorRpmAt100"] == 468)
rt = ev("""(function()
  local worst = 0
  local R = { torque = {0, 120}, tot = {0, 1200}, n1 = {0, 120}, n2 = {0, 120}, nr = {0, 561}, vvi = {-6000, 6000} }
  for n, r in pairs(R) do
    for i = 0, 20 do
      local x = r[1] + (r[2] - r[1]) * i / 20
      worst = math.max(worst, math.abs(M.decode(n, M.encode(n, x)) - x))
    end
  end
  return worst end)()""")
check("gauge round trip (argument -> units) for torque, TOT, N1, N2, rotor, VSI within 0.01", rt < 0.01)
check("arguments: 80.3 psi = 0.6042, 749 C = 0.4855, N1 104 % = 0.8667, rotor 514 = 0.7627, N2 100 % = 0.6944",
      abs(ev("M.encode('torque', 80.3)") - 0.6042) < 1e-3 and abs(ev("M.encode('tot', 749)") - 0.4855) < 1e-3
      and abs(ev("M.encode('n1', 104)") - 0.8667) < 1e-3 and abs(ev("M.encode('nr', 514)") - 0.7627) < 1e-3
      and abs(ev("M.encode('n2', 100)") - 0.6944) < 1e-3)
check("crewN1PctAtFull = 100 (if the dial says so): arg 0.9 decodes to 90 %",
      abs(ev("(function() CFG.crewN1PctAtFull = 100; local v = M.decode('n1', 0.9); CFG.crewN1PctAtFull = nil; return v end)()") - 90) < 1e-6)
check("copilot only: no crew chief clips (cc_*) or 'Crew chief' text in the module", "cc_" not in SRC and "Crew chief" not in SRC)
check("unknown group name rejected", ev("M.set('drift', false)").startswith("unknown crew call group"))

print("== 2. Height above ground (no radar altimeter)")
fresh("S.ground = true; S.agl = 0; hold(2)")
check("skid offset learned on the ground (sim 4 ft -> 0 ft)", abs(ev("M.offsetFt()") - 4) < 0.01 and ev("M.S.agl") < 0.01)
check("log: height from LoGetAltitudeAboveGroundLevel, no radar altimeter",
      ev("logHas('height above ground from LoGetAltitudeAboveGroundLevel (no radar altimeter')"))
run("S.ground = false; S.agl = 30; hold(1)")
check("airborne at 30 ft skid height: height 30 ft", abs(ev("M.S.agl") - 30) < 0.01)
check("status: 'AGL 30 ft (sim, no radar alt)'", ev("M.status()").startswith("AGL 30 ft (sim, no radar alt)"))
run("CFG.units = 'metric'; hold(0.4)")
check("status in metric: 'AGL 9 m'", ev("M.status()").startswith("AGL 9 m"))
fresh("NO_AGL = true; S.ground = true; hold(1); S.ground = false; S.agl = 100; hold(1)")
check("no AGL function: LoGetRadarAltimeter used", abs(ev("M.S.agl") - 100) < 0.01 and ev("M.S.hgtSrc") == "ralt")
fresh("CFG.crewAglOffsetFt = 6; S.ground = false; S.agl = 50; hold(1)")
check("crewAglOffsetFt set by hand (6 ft): 50 + 4 - 6 = 48 ft", abs(ev("M.S.agl") - 48) < 0.01)
fresh("S.ground = true; S.agl = 60; hold(2)")
check("on the ground at 60 ft sim height (deck): no offset learned", ev("M.offsetFt()") == 0)
fresh("S.agl = 100; hold(2)")
check("air start (never on the ground): offset 0, heights read 4 ft high (104 ft)", abs(ev("M.S.agl") - 104) < 0.01)

print("== 3. Height callouts")
fresh("lift(0); S.agl = 800; S.tas = 60; S.ias = 60; S.fwd = 60; hold(3)")
said()
run("descend(800, 3, 500, function(f) S.tas = 60 * (1 - f); S.ias = S.tas; S.fwd = S.tas end)")
s = said(); print("    ", s)
check("descending 800 -> 3 ft at 500 fpm: 500, 300, 200, 100, 50 in order, once each",
      s == ["cp_500.ogg", "cp_300.ogg", "cp_200.ogg", "cp_100.ogg", "cp_50.ogg"])
t = texts()
check("texts 'Copilot: Five hundred' ... 'Copilot: Fifty', voice who = copilot",
      t == ["Copilot: Five hundred", "Copilot: Three hundred", "Copilot: Two hundred", "Copilot: One hundred",
            "Copilot: Fifty"] and set(whos()) == {"copilot"})
fresh("lift(0); S.agl = 600; hold(1)"); said()
run("descend(600, 40, 150)")
check("descending at 150 fpm (under 200): nothing", said() == [])
fresh("lift(0); S.agl = 600; hold(1)"); said()
run("descend(600, 280, 600); S.vs = 0; hold(3); climb(280, 400, 500); descend(400, 250, 600)")
check("300 again after climbing back above 360 ft (300 + 20 %)", said() == ["cp_500.ogg", "cp_300.ogg", "cp_300.ogg"])
fresh("CFG.units = 'metric'; lift(0); S.agl = 900; hold(1)"); said()
run("descend(900, 3, 600)")
check("metric: 200 / 100 / 50 / 20 m (cp_200 cp_100 cp_50 cp_20)",
      said() == ["cp_200.ogg", "cp_100.ogg", "cp_50.ogg", "cp_20.ogg"])
fresh("MISSING = { ['cp_20.ogg'] = true }; CFG.units = 'metric'; lift(0); S.agl = 120; hold(1)"); said(); texts()
run("descend(120, 3, 600)")
check("cp_20.ogg missing: text only 'Copilot: Twenty'", said() == [] and texts() == ["Copilot: Twenty"])
fresh("lift(0); S.agl = 600; hold(1); CFG.units = 'metric'"); said()
run("hold(1); descend(600, 400, 600)")
check("units change in flight: re-armed silently, no 200 ft-line call from the switch", said() == [])

print("== 4. Sink rate")
fresh("lift(0); S.agl = 400; S.tas = 10; S.ias = 10; S.tq = 40; hold(1)"); said()
run("S.vs = -1000; hold(2.5)")
check("1000 fpm down, 10 kt, 40 psi at 400 ft: 'Sink rate, watch your descent' once",
      said() == ["cp_sinkrate.ogg"] and texts() == ["Copilot: Sink rate, watch your descent"])
run("hold(9)")
check("still sinking: repeated after 8 s", said() == ["cp_sinkrate.ogg"])
fresh("lift(0); S.agl = 400; S.tas = 10; S.tq = 10; hold(1)"); said()
run("S.vs = -1000; hold(3)")
check("torque 10 psi (no power applied): nothing", said() == [])
fresh("lift(0); S.agl = 400; S.tas = 45; S.ias = 45; hold(1)"); said()
run("S.vs = -1000; hold(3)")
check("45 kt: nothing", said() == [])
fresh("lift(0); S.agl = 15; S.tas = 5; hold(1)"); said()
run("S.vs = -1000; hold(3)")
check("below 20 ft: nothing", said() == [])

print("== 5. Limits")
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.tq = 80; hold(3)")
check("torque 80 psi (under 80.3): nothing", said() == [])
run("S.tq = 81; hold(3)")
check("torque 81 psi: 'Torque limit' once", said() == ["cp_torque.ogg"] and texts() == ["Copilot: Torque limit"])
run("S.tq = 79; hold(2); S.tq = 81; hold(3)")
check("down to 79 and back to 81: no new call (re-arm under 78)", said() == [])
run("S.tq = 77; hold(2); S.tq = 81; hold(3)")
check("down to 77 and back to 81: called again", said() == ["cp_torque.ogg"])
run("S.tq = 40; S.tot = 745; hold(3)")
check("TOT 745 C airborne: nothing", said() == [])
texts(); run("S.tot = 755; hold(3)")
check("TOT 755 C airborne: 'TOT high' (cp_tot_high.ogg)", said() == ["cp_tot_high.ogg"] and texts() == ["Copilot: TOT high"])
run("S.tot = 740; hold(2); S.tot = 755; hold(3)")
check("740 and back to 755: no new call (re-arm under 735)", said() == [])
fresh("MISSING = { ['cp_tot_high.ogg'] = true }; lift(0); S.agl = 300; hold(1)"); said(); texts()
run("S.tot = 760; hold(3)")
check("cp_tot_high.ogg missing: text only 'Copilot: TOT high'", said() == [] and texts() == ["Copilot: TOT high"])
fresh("S.ground = true; S.nr = 475; hold(1); S.tot = 760; hold(3)")
check("on the ground, rotor 475 rpm, TOT 760 C: 'TOT high'", said() == ["cp_tot_high.ogg"])
fresh("S.ground = true; S.nr = 150; hold(1); S.tot = 800; hold(3)")
check("start (rotor 150 rpm), TOT 800 C: nothing", said() == [])
run("S.tot = 850; hold(3)")
check("start, TOT 850 C (over the 843 C transient): 'TOT high'", said() == ["cp_tot_high.ogg"])
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.n1 = 103.9; hold(3)")
check("N1 103.9 %: nothing", said() == [])
run("S.n1 = 104.5; hold(3)")
check("N1 104.5 %: 'N-one high'", said() == ["cp_n1_high.ogg"] and texts() == ["Copilot: N-one high"])
run("S.n1 = 95; S.nr = 513; hold(3)")
check("rotor 513 rpm: nothing", said() == [])
run("S.nr = 516; hold(3)")
check("rotor 516 rpm: 'High rotor'", said() == ["cp_rotor_high.ogg"] and texts() == ["Copilot: High rotor"])
run("S.nr = 475; hold(3)"); said()
run("S.nr = 467; hold(3)")
check("rotor 467 rpm: nothing", said() == [])
run("S.nr = 462; hold(3)")
check("rotor 462 rpm: 'Low rotor, low rotor'", said() == ["cp_lowrotor.ogg"] and texts() == ["Copilot: Low rotor, low rotor"])
run("S.nr = 450; hold(3)")
check("decaying to 450: no second call yet", said() == [])
run("S.nr = 440; hold(3)")
check("under 445: the second 'Low rotor, low rotor'", said() == ["cp_lowrotor.ogg"])
run("S.nr = 470; hold(2); S.nr = 460; hold(3)")
check("470 (not over 475) and down again: nothing new", said() == [])
run("S.nr = 480; hold(2); S.nr = 460; hold(3)")
check("over 475 and down again: called again", said() == ["cp_lowrotor.ogg"])
fresh("S.ground = true; hold(1); S.nr = 300; hold(3)")
check("on the ground, rotor 300: no low rotor", said() == [])
fresh("S.nr = 0; S.ground = false; S.agl = 300; FLAG_UNKNOWN = true; hold(2); S.nr = 200; hold(3)")
check("rotor never up (200 rpm, under 230): no low rotor", said() == [])
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.agl = 8; S.tq = 3; S.nr = 440; hold(3)")
check("autorotative touchdown (8 ft, 3 psi), rotor 440: no low rotor", said() == [])
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.tq = 85; S.n1 = 105; S.nr = 460; hold(8)")
check("three at once: low rotor first, then torque, then N1 (2 s apart)",
      said() == ["cp_lowrotor.ogg", "cp_torque.ogg", "cp_n1_high.ogg"])

print("== 5b. N2 low (v1.12, Toni: below 95 % airborne, re-armed above 97 %)")
check("defaults crewN2LowPct 95, crewN2RearmPct 97", ev("M.DEF.crewN2LowPct") == 95 and ev("M.DEF.crewN2RearmPct") == 97)
check("arg 309 keeps the existing scale (95 %% = %.4f)" % ev("M.encode('n2', 95)"),
      abs(ev("M.encode('n2', 95)") - 95 / 120 * 30 / 36) < 1e-6)
fresh("lift(0); S.agl = 300; hold(1)"); said(); texts()
run("S.n2 = 95.5; hold(3)")
check("N2 95.5 % airborne: nothing", said() == [])
run("S.n2 = 94; hold(3)")
check("N2 94 % airborne: 'N2 low' (cp_n2_low.ogg)", said() == ["cp_n2_low.ogg"] and texts() == ["Copilot: N2 low"])
run("S.n2 = 90; hold(3)")
check("N2 down to 90 %: no repeat", said() == [])
run("S.n2 = 96.5; hold(2); S.n2 = 94; hold(3)")
check("back to 96.5 % (not over 97) and down again: nothing new", said() == [])
run("S.n2 = 98; hold(2); S.n2 = 94; hold(3)")
check("over 97 % and down again: called again", said() == ["cp_n2_low.ogg"])
fresh("MISSING = { ['cp_n2_low.ogg'] = true }; lift(0); S.agl = 300; hold(1)"); said(); texts()
run("S.n2 = 93; hold(3)")
check("cp_n2_low.ogg missing: text only 'Copilot: N2 low'", said() == [] and texts() == ["Copilot: N2 low"])
fresh("S.ground = true; S.n2 = 0; S.nr = 0; hold(1)")
for n2, nr in ((20, 90), (50, 230), (80, 380), (94, 440), (101, 475)):
    run("S.n2 = %d; S.nr = %d; hold(1)" % (n2, nr))
check("start-up on the ground (N2 0 -> 101 %): nothing", said() == [] and texts() == [])
run("S.n2 = 70; S.nr = 330; hold(2); S.n2 = 10; S.nr = 40; hold(2); S.n2 = 0; S.nr = 0; hold(2)")
check("shutdown on the ground (N2 101 -> 0 %): nothing", said() == [] and texts() == [])
fresh("S.n2 = 0; S.nr = 0; S.ground = false; S.agl = 300; FLAG_UNKNOWN = true; hold(2); S.n2 = 40; S.nr = 190; hold(3)")
check("airborne but the rotor never up (190 rpm): no N2 low", said() == [])
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.tq = 85; hold(0.4); S.n2 = 85; hold(0.4); S.ground = true; S.agl = 0; hold(4)")
check("N2 85 % waiting behind 'Torque limit', on the ground before its turn: dropped",
      [c for c in said() if c != "cp_skids_down.ogg"] == ["cp_torque.ogg"])
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.n2 = 80; hold(3); S.agl = 0; S.ground = true; S.n2 = 60; hold(3); S.n2 = 20; hold(3)")
check("engine out: 'N2 low' once in the air, nothing more after touchdown",
      [c for c in said() if c != "cp_skids_down.ogg"] == ["cp_n2_low.ogg"])
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("S.n2 = 90; S.nr = 455; hold(6)")
check("with low rotor: 'Low rotor, low rotor' first, then 'N2 low'", said() == ["cp_lowrotor.ogg", "cp_n2_low.ogg"])
fresh("M.set('limits', false); lift(0); S.agl = 300; hold(1); S.n2 = 90; hold(3)")
check("limits off: no N2 low", said() == [])

print("== 6. Hover power call (no height limits, v1.13; UH-1H rules)")
g.HOVERTQ_OFF = False


def heads():
    return [x for x in said() if x == "cp_hovering_at.ogg"]


fresh(); run("lift(4); S.tq = 62; hold(4)")
s = said(); t = texts(); print("    ", s, t)
check("4 ft hover after lift-off, 62 psi: 'Hovering at 62 psi' (cp_hovering_at n_60 d_2 w_psi)",
      s == ["cp_hovering_at.ogg", "n_60.ogg", "d_2.ogg", "w_psi.ogg"] and t == ["Copilot: Hovering at 62 psi"])
check("one queued line, voice who = copilot", ev("LINES") == 1 and set(whos()) == {"copilot"})
fresh(); run("lift(4); hold(2)")
check("2 s of hover: not yet (3 s hold)", heads() == [])
for h in (1.5, 2, 3, 20, 45, 55, 60, 150, 300):
    fresh(); run("lift(%s); hold(4)" % h)
    check("hover at %s ft after lift-off, 4 s: one hover call" % h, heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(2); hold(4)"); heads(); run("hold(30)")
check("2 ft hover continues 30 s: no repeat", heads() == [])
fresh(); run("lift(150); hold(4)"); heads(); run("hold(30)")
check("150 ft OGE hover continues 30 s: no repeat", heads() == [])
fresh(); run("lift(55); hold(4)"); heads(); run("hold(30)")
check("55 ft hover continues 30 s: no repeat", heads() == [])
run("for i = 1, 30 do S.agl = 55 + ((i % 2 == 0) and -8 or 8); S.vs = (i % 2 == 0) and -150 or 150; hold(0.5) end")
check("55 ft hover bobbing +-8 ft at 150 fpm: no repeat", heads() == [])
print("   the take-off check alone (flown gate moved out of the way: crewHoverTqFlownFt = 1000)")
for h in (1, 1.5, 2, 58, 60.5, 65, 150, 300):
    fresh("CFG.crewHoverTqFlownFt = 1000"); run("lift(%s); hold(5)" % h)
    check("take-off check at %s ft: called" % h, heads() == ["cp_hovering_at.ogg"])
fresh("CFG.crewHoverTqMinFt = 2; CFG.crewHoverTqMaxFt = 60"); run("lift(1.5); hold(4)")
check("old saved config crewHoverTqMinFt 2 / MaxFt 60: ignored, 1.5 ft hover called", heads() == ["cp_hovering_at.ogg"])
fresh("CFG.crewHoverTqMinFt = 2; CFG.crewHoverTqMaxFt = 60; CFG.crewHoverTqFlownFt = 1000"); run("lift(150); hold(4)")
check("old saved config keys: ignored, 150 ft take-off check called", heads() == ["cp_hovering_at.ogg"]
      and not ev("logHas('crewHoverTqM')"))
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
fresh(); run("lift(300); S.fwd = 3; S.ias = 3; S.tas = 3; hold(4)")
check("300 ft slow hover (3 kt): one call", heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(100); hold(4)")
check("hover at 100 ft after lift-off: one call (landing-hover rule, above 50 ft)", heads() == ["cp_hovering_at.ogg"])
run("hold(30)")
check("100 ft hover continues 30 s: no repeat", heads() == [])
run("descend(100, 30, 300); S.vs = 0; hold(4)")
check("then down to a 30 ft hover: called again (moved more than 20 ft)", heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(4); hold(4)"); heads()
run("S.fwd = 60; S.tas = 60; climb(4, 300, 800); S.vs = 0; hold(5)")
check("climb-out to 300 ft at 60 kt: nothing", heads() == [])
run("descend(300, 5, 500, function(f) S.fwd = 60 * (1 - f); S.tas = S.fwd end); S.fwd = 0; S.tas = 0; S.vs = 0; hold(4)")
check("approach to a 5 ft hover: landing hover called once", heads() == ["cp_hovering_at.ogg"])
run("S.ground = true; S.agl = 0; hold(5)")
check("on the ground: nothing", heads() == [])
fresh(); run("lift(4); S.fwd = 3; S.vs = 250; hold(5)")
check("climbing 250 fpm at 4 ft: not a hover, nothing", heads() == [])
fresh("MISSING = { ['w_psi.ogg'] = true }"); run("lift(4); S.tq = 45; hold(4)")
check("w_psi.ogg missing: said without the unit", said() == ["cp_hovering_at.ogg", "n_40.ogg", "d_5.ogg"])
fresh("MISSING = { ['cp_hovering_at.ogg'] = true }"); run("lift(4); hold(4)")
check("cp_hovering_at.ogg missing: text only", said() == [] and texts() == ["Copilot: Hovering at 40 psi"])
fresh("M.set('hovertq', false)"); run("lift(4); hold(5)")
check("hoverTorqueCall = false: nothing", said() == [])
fresh("CFG.units = 'metric'"); run("lift(150); hold(4)")
check("metric setting: the same (150 ft hover called)", heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(0.5); hold(5)")
check("flag 10717 airborne at 0.5 ft skid height: called (only the on-ground test gates it)", heads() == ["cp_hovering_at.ogg"])
fresh(); run("lift(0); S.ground = true; hold(10)")
check("on the ground (flag 10717): no call", heads() == [])
fresh("CFG.hoverTorqueCall = false"); run("lift(150); hold(5); said(); S.right = 3; hold(8)")
check("drift calls unchanged: 150 ft hover drifting right 3 kt, no drift call (above crewHoverMaxFt 15)",
      not any("drift" in x for x in said()))
fresh("NO_ARGS = true"); run("lift(4); hold(5)")
check("torque not readable: no hover call", said() == [])
g.HOVERTQ_OFF = True

print("== 6b. Drift and 'Skids down' (copilot, UH-1H crew chief logic)")
fresh(); run("lift(5); hold(4)"); said(); texts()
run("S.right = 3; hold(2)")
check("established 5 ft hover, 3 kt to the right: copilot 'Drifting right' (cp_drift_right.ogg)",
      said() == ["cp_drift_right.ogg"] and texts() == ["Copilot: Drifting right"] and set(whos()) == {"copilot"})
run("hold(10)")
check("still drifting right 10 s: repeated at most every 6 s", said() == ["cp_drift_right.ogg"])
run("S.right = 0; S.fwd = -3; hold(4)")
check("3 kt backwards: 'Drifting back'", said() == ["cp_drift_back.ogg"])
run("S.fwd = 0; S.hdg = math.pi / 2; S.fwd = 0; S.right = -3; hold(4)")
check("3 kt to the left: 'Drifting left'", said() == ["cp_drift_left.ogg"])
fresh(); run("lift(25); hold(4); S.fwd = 3; hold(4)")
check("drifting forward at 25 ft (above 15 ft): nothing", [x for x in said() if "drift" in x] == [])
fresh(); run("lift(8); hold(4)"); said()
run("for i = 1, 40 do S.fwd = 8 * i / 40; hold(0.05) end; hold(2)")
check("from a steady hover, accelerating to 8 kt (hover taxi): no drift call", said() == [])
fresh(); run("lift(8); hold(4)"); said()
run("S.fwd = 4; hold(2)")
check("4 kt forward at 8 ft: 'Drifting forward'", said() == ["cp_drift_forward.ogg"])
fresh("MISSING = { ['cp_drift_left.ogg'] = true }"); run("lift(5); hold(4)"); said(); texts()
run("S.right = -3; hold(2)")
check("cp_drift_left.ogg missing: text only 'Copilot: Drifting left'", said() == [] and texts() == ["Copilot: Drifting left"])
fresh(); run("lift(5); hold(5); S.ground = true; S.agl = 0; hold(2)")
check("touchdown after 5 s airborne: copilot 'Skids down' (cp_skids_down.ogg)",
      said() == ["cp_skids_down.ogg"] and texts() == ["Copilot: Skids down"])
run("S.ground = false; S.agl = 2; hold(1); S.ground = true; S.agl = 0; hold(2)")
check("1 s bounce: no second 'Skids down'", said() == [])
fresh("MISSING = { ['cp_skids_down.ogg'] = true }"); run("lift(5); hold(5); S.ground = true; S.agl = 0; hold(2)")
check("cp_skids_down.ogg missing: text only", said() == [] and texts() == ["Copilot: Skids down"])
fresh("M.set('hover', false)"); run("lift(5); hold(4); S.right = 3; hold(3); S.ground = true; S.agl = 0; hold(2)")
check("crewHover off: no drift, no 'Skids down'", said() == [])

print("== 7. Robustness and interface")
fresh("lift(0); S.agl = 300; hold(1); DCS_ERRORS = true")
try:
    run("hold(3)")
    check("DCS errors in every ctx call: no Lua error", True)
except Exception as e:
    check("DCS errors in every ctx call: no Lua error (%s)" % e, False)
fresh("NO_HEIGHT = true; lift(0); S.agl = 600; hold(1); descend(600, 5, 600)")
check("no height at all: no height callouts, no error", said() == [])
fresh("NO_VS_EXPORT = true; lift(0); S.agl = 600; hold(1)"); said()
run("descend(600, 250, 600)")
check("no Export vertical speed: VSI gauge (arg 303) used, 500 and 300 called",
      said() == ["cp_500.ogg", "cp_300.ogg"] and ev("M.S.vsSrc") == "gauge")
fresh("lift(0); S.agl = 300; hold(1)"); said()
check("M.toggleAll(): off, 'Copilot: crew calls OFF'", ev("M.toggleAll()") is False and texts() == ["Copilot: crew calls OFF"])
run("S.tq = 85; hold(3)")
check("all off: torque 85 psi says nothing", said() == [])
check("status shows 'crew calls OFF'", "crew calls OFF" in ev("M.status()"))
fresh()
msg = ev("M.set('limits', false)")
check("M.set('limits', false): saved, message lists the five groups",
      ev("SAVED") and msg == "Crew calls: approach on, vortex on, hover on, limits off, hovertq off"
      and ev("CFG.crewLimits") is False)
run("lift(0); S.agl = 300; S.tq = 85; hold(3)")
check("limits off: nothing", said() == [])
fresh("S.ground = true; hold(1); M.missionStart()")
check("missionStart: skid offset forgotten", ev("M.offsetFt()") == 0)
fresh("lift(0); S.agl = 300; hold(1)"); said()
run("M.frame(false); S.tq = 85; hold(3)")
check("M.frame(false) then back: still works (torque limit)", said() == ["cp_torque.ogg"])

print("\nALL PASS" if ok_all else "\nSOME FAILED")
