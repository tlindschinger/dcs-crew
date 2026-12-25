# Offline test for the Gazelle crew calls (Aircraft/SA342/Crew/CrewCalls.lua v1.00).
# Stand-ins only, not DCS: the flight-state model of the OH-6A test (sa342_crewcalls_harness.lua)
# with the Gazelle gauges (args 16 torque, 15 T4, 135 NG, 52 rotor) made with the module's
# ASSUMED scales (mainpanel_init.lua tables), plus Export functions in SI units.
# The sound folder is the real one (Aircraft/SA342/Sounds + Common/Sounds): calls without a
# clip must come out as text only. Python 3 + lupa (Lua 5.1).
import os, re
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
DC = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew")
MODULE = os.path.join(DC, "Aircraft", "SA342", "Crew", "CrewCalls.lua")
SOUNDS = set(os.listdir(os.path.join(DC, "Aircraft", "SA342", "Sounds"))) | set(os.listdir(os.path.join(DC, "Common", "Sounds")))
ok_all = True
def check(name, cond):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(("PASS " if cond else "FAIL ") + name)

lua = L.LuaRuntime(unpack_returned_tuples=True)
g = lua.globals()
g.MODULE = MODULE
g.HOVERTQ_OFF = True
lua.execute("SOUNDS = {}")
for f in SOUNDS: lua.eval("SOUNDS")[f] = True
lua.execute(open(os.path.join(HERE, "sa342_crewcalls_harness.lua"), encoding="utf-8").read())
def run(c): lua.execute(c)
def ev(c): return lua.eval(c)
def said(): return list(ev("said()").values())
def texts(): return list(ev("texts()").values())
def fresh(extra=""): run("reset(); " + extra)
ALLV = []
def collect(v): ALLV.extend(v); return v

SRC = open(MODULE, encoding="utf-8").read()
print("== 1. Source and gauges")
check("ASCII only", all(ord(c) < 128 for c in SRC))
check("marked NOT TESTED IN DCS / ASSUMED", "NOT TESTED IN DCS" in SRC and "ASSUMED" in SRC)
check("gauge args 16 / 15 / 135 / 52 / 94", [ev(f"M.GAUGES.{k}.arg") for k in ("torque", "tot", "n1", "nr", "ralt")] == [16, 15, 135, 52, 94])
for name, x in (("torque", 95), ("tot", 550), ("n1", 44300), ("nr", 387)):
    back = ev(f"M.decode('{name}', M.encode('{name}', {x}))")
    check(f"decode(encode({name} {x})) = {x}", abs(back - x) < 1e-6 * max(1, x))
check("nr 0.802 (the gauge's 387 rpm mark) decodes to 387", abs(ev("M.decode('nr', 0.802)") - 387) < 0.01)
check("no N2 gauge (single-shaft Astazou)", ev("M.GAUGES.n2") is None)

print("== 2. Approach callouts (imperial)")
fresh(); run("lift(700); S.ias = 40; S.tas = 40; S.fwd = 40; hold(1); descend(700, 30, 500)")
v = collect(said())
calls = [x for x in v if re.match(r"cp_\d+\.ogg", x)]
check("500 / 300 / 200 / 100 / 50 in order: %s" % calls, calls == ["cp_500.ogg", "cp_300.ogg", "cp_200.ogg", "cp_100.ogg", "cp_50.ogg"])

print("== 3. Limits")
fresh(); run("lift(300); S.ias = 60; S.tas = 60; S.fwd = 60; hold(3)"); said(); texts()
run("S.tq = 96; hold(3)"); v = collect(said())
check("torque 96 %: 'Torque limit' once", v.count("cp_torque.ogg") == 1)
run("hold(5)"); check("not repeated while still over", "cp_torque.ogg" not in collect(said()))
run("S.tq = 93; hold(3); S.tq = 96; hold(3)"); check("93 % does not re-arm", "cp_torque.ogg" not in collect(said()))
run("S.tq = 90; hold(3); S.tq = 96; hold(3)"); check("re-armed under 92 %: called again", collect(said()).count("cp_torque.ogg") == 1)
run("S.tq = 40; hold(3)"); said(); texts()
run("S.tot = 560; hold(3)"); v, t = collect(said()), texts()
check("T4 560 C airborne: 'T4 high' text and cp_t4_high.ogg (v1.40 clip) %s" % t, any("T4 high" in x for x in t) and "cp_t4_high.ogg" in v)
check("v1.40: no 'not in the Sounds folder' line for cp_t4_high", not ev("logHas('cp_t4_high.ogg not in the Sounds folder')"))
run("S.tot = 450; hold(3); S.n1 = 44500; hold(3)"); v, t = collect(said()), texts()
check("NG 44500 rpm: 'NG high' text and cp_ng_high.ogg (v1.40 clip) %s" % t, any("NG high" in x for x in t) and "cp_ng_high.ogg" in v)
run("S.n1 = 43000; hold(3); S.nr = 440; hold(3)"); v = collect(said())
check("rotor 440 rpm: 'High rotor'", "cp_rotor_high.ogg" in v)
run("S.nr = 387; hold(3); S.nr = 350; hold(3)"); v = collect(said())
check("rotor 350 rpm airborne: 'Low rotor'", v.count("cp_lowrotor.ogg") == 1)
run("S.nr = 320; hold(3)"); check("under 330 rpm: called a second time", collect(said()).count("cp_lowrotor.ogg") == 1)
run("S.nr = 387; hold(3)"); said(); texts()
fresh(); run("S.ground = true; S.nr = 0; S.tq = 0; hold(5); S.nr = 300; hold(5)")
check("rotor running up on the ground: no low-rotor call", "cp_lowrotor.ogg" not in collect(said()))
fresh(); run("lift(300); hold(2); S.tot = 600; S.n2 = 120; hold(3)"); t = texts(); collect(said())
check("no N2 call in the Gazelle", not any("N2" in x for x in t))

print("== 4. Hover calls")
fresh(); run("lift(8); hold(4)"); said(); texts()
run("S.right = -3; hold(4)"); v = collect(said())
check("drifting left at 8 ft: 'Drifting left' %s" % v, "cp_drift_left.ogg" in v)
run("S.right = 0; S.fwd = 3; hold(4)"); check("drifting forward", "cp_drift_forward.ogg" in collect(said()))
run("S.fwd = 0; hold(2); descend(8, 0, 150); S.ground = true; hold(2)"); v = collect(said())
check("'Skids down' on touchdown %s" % v, "cp_skids_down.ogg" in v)

print("== 5. Hover torque call")
g.HOVERTQ_OFF = False
fresh(); run("S.ground = true; hold(2); S.ground = false; S.tq = 62; climb(0, 60, 500); S.ias = 40; S.tas = 40; S.fwd = 40; hold(15)")
run("S.ias = 0; S.tas = 0; S.fwd = 0; descend(60, 10, 300); S.vs = 0; hold(8)")
v = collect(said())
check("'Hovering at sixty-two percent' %s" % v[-5:], v[-4:] == ["cp_hovering_at.ogg", "n_60.ogg", "d_2.ogg", "w_percent.ogg"] or v[-3:] == ["cp_hovering_at.ogg", "n_60.ogg", "d_2.ogg"])

print("== 6. Every clip played exists in the Gazelle or Common Sounds folder")
missing = sorted(set(x for x in ALLV if x not in SOUNDS))
check("no missing clip %s" % missing, not missing)
check("no Lua errors logged", not ev("logHas('error')"))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
