# Offline test for "Copilot, take control" in the OH-6A (Aircraft/OH-6A/Autopilot/AltHold.lua v0.01,
# DCSCrew 1.11): altitude -> pitch target -> cyclic pitch (2001), bank -> 0 -> cyclic roll (2002),
# yaw damper on the pedals (2003); throttle stays the pilot's (Toni, 25 Nov 2026). v1.13: the
# collective is frozen at engage (2087 from arg 210, self-check, pilot override), faster gains with a
# pitch feed-forward, and the stand-in's pitch retuned to Toni's v1.12 log (0.04 of cyclic per deg).
# v1.14: the collective on 2004 (iCommandPlaneThrustCommon, -1 = full power: sign -1), 2087 tried next;
# the stand-in's collective answers AC.collCmd (2004) with AC.collSign (-1), both ASSUMED.
# Stand-ins only, not DCS: a crude "OH-6" (cyclic sets the pitch attitude, the pitch changes the climb
# rate and the equilibrium speed, a lightly damped yaw axis with weathercock stability, out-of-trim
# cyclic and pedals so the integral terms have work to do). v1.12: retuned to Toni's dcs.log of
# 25 Nov 2026 (lines 5639-5710): cruise trim about -0.25 of cyclic (arg 214 about +0.25: the arg shows
# minus the command), about 0.3 of cyclic gives about 20 deg of pitch within a second, and the pitch
# drives the vertical speed hard (37 m/s per rad, about 0.65 m/s per deg, 1 s lag; the log has -2.8 m/s
# at -4 deg and +4.75 m/s at +9 deg from the engage pitch). driven by Export.LoSetCommand and read back
# through LoGetSelfData / LoGetADIPitchBankYaw / LoGetIndicatedAirSpeed / LoGetVectorVelocity /
# LoGetVectorWindVelocity and the cockpit args (214/215 cyclic, 213 pedals, crew-call gauges), at 50
# frames a second, with the full hook and the mission harness from crew_load_test.py. The gains in
# AltHold.lua are ASSUMED and only tuned against this model.
import os, math
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check, HARNESS
KT, FT = 0.514444, 0.3048

FM = r'''
local CCmake = dofile(WD .. "Mods/Services/DCSCrew/Aircraft/OH-6A/Crew/CrewCalls.lua")
local CC = CCmake({ log = function() end, config = {} })
AC = { h = 300, V = 45, Vp = 45, vsPower = 0, vs = 0, theta = -0.035, q = 0, bank = 0, p = 0,
       psi = 0.5, r = 0, beta = 0, chi = 0.5, e = 0, a = 0.04, ped = 0.12, a0 = 0.04, ped0 = 0.12,
       thetaLevel = -0.035, agl = 5, torque = 60, tot = 650, n1 = 95, nr = 480, cmds = 0, MT = 0,
       frozen = false, frozenArgs = nil, dead = false, wind = { x = 3, y = 0, z = -2 }, sent = {},
       dLow = 0, coll = 0.45, coll0 = 0.45, collCmd = 2004, collSign = -1, collIgnore = false, pilotColl = nil }
function AC.eTrim() return -0.25 - 0.003 * (AC.V - 45) end   -- cyclic for thetaLevel; faster = more forward
AC.e = AC.eTrim()                                 -- trimmed: theta = thetaLevel + 1.2 (e - eTrim)
local function clamp(x) return math.max(-1, math.min(1, x)) end
Export.LoSetCommand = function(c, v)
  AC.sent[c] = (AC.sent[c] or 0) + 1
  if c == 2001 then AC.e = clamp(v) elseif c == 2002 then AC.a = clamp(v) elseif c == 2003 then AC.ped = clamp(v)
  elseif c == AC.collCmd and not AC.collIgnore and AC.pilotColl == nil then   -- arg 210 = (sign * v + 1) / 2
    AC.coll = math.max(0, math.min(1, (AC.collSign * clamp(v) + 1) / 2)) end
  AC.cmds = AC.cmds + 1
end
Export.LoGetSelfData = function() if AC.dead then return nil end
  return { Position = { x = 0, y = AC.h, z = 0 }, Heading = AC.psi, Name = "OH-6A", Flags = { Born = true } } end
Export.LoGetADIPitchBankYaw = function() return AC.theta, AC.bank, AC.psi end
Export.LoGetIndicatedAirSpeed = function() return AC.V end
Export.LoGetVerticalVelocity = function() return AC.vs end
Export.LoGetAltitudeAboveGroundLevel = function() return AC.agl end
-- ground velocity = air velocity (along chi, the nose + beta) + wind
Export.LoGetVectorVelocity = function()
  return { x = AC.V * math.cos(AC.chi) + AC.wind.x, y = AC.vs + AC.wind.y, z = AC.V * math.sin(AC.chi) + AC.wind.z } end
Export.LoGetVectorWindVelocity = function() return { x = AC.wind.x, y = AC.wind.y, z = AC.wind.z } end
local function args()
  return { [214] = -AC.e, [215] = AC.a, [213] = AC.ped,   -- arg 214 = minus the command (Toni's log)
           [210] = AC.coll,
           [310] = CC.encode("torque", AC.torque), [312] = CC.encode("tot", AC.tot),
           [311] = CC.encode("n1", AC.n1), [308] = CC.encode("nr", AC.nr), [309] = CC.encode("n2", 100) }
end
DEV = { get_argument_value = function(_, n)
  if AC.frozenArgs and AC.frozenArgs[n] then return AC.frozenArgs[n] end   -- the EFM ignoring LoSetCommand
  local v = args()[n]; if v == nil then return 0 end; return v end }
Export.GetDevice = function(id) if id == 0 then return DEV end end
DCS.getModelTime = function() return AC.MT end
function AC.step(dt)
  -- the pilot's collective (his axis wins over the copilot's 2004 while he moves it)
  if AC.pilotColl then AC.coll = AC.pilotColl end
  -- pitch (v1.13): the cyclic sets the attitude, steady 0.436 rad (25 deg) per unit = 0.04 of
  -- cyclic per deg (Toni's v1.12 log), plus a fast part that fades (0.3 rad per unit, washout 4 s):
  -- the v1.11 log's 0.58 jump -> about 20 deg within a second. omega 2.5 rad/s, damping 0.6
  local d = AC.e - AC.eTrim()
  AC.dLow = AC.dLow + dt * (d - AC.dLow) / 4
  AC.q = AC.q + dt * (6.25 * (AC.thetaLevel + 0.436 * d + 0.3 * (d - AC.dLow) - AC.theta) - 3 * AC.q)
  AC.theta = AC.theta + dt * AC.q
  -- nose up: climb (37 m/s per rad, lag 1 s), and the equilibrium speed falls (tau 5 s); climbing costs speed.
  -- Collective: 15 m/s of climb per unit of arg 210 off its trim 0.45 (0.1 -> 1.5 m/s, ASSUMED)
  local vsEq = 37 * (AC.theta - AC.thetaLevel) + AC.vsPower + 15 * (AC.coll - AC.coll0)
  AC.vs = AC.vs + dt * (vsEq - AC.vs) / 1.0
  local Veq = AC.Vp - 150 * (AC.theta - AC.thetaLevel)
  if not AC.fixV then AC.V = AC.V + dt * ((Veq - AC.V) / 5 - 0.3 * 9.81 * AC.vs / math.max(AC.V, 10)) end
  AC.h = AC.h + dt * AC.vs
  -- roll: out-of-trim cyclic rolls it (no restoring moment)
  AC.p = AC.p + dt * (3 * (AC.a - AC.a0) - 2.5 * AC.p)
  AC.bank = AC.bank + dt * AC.p
  -- yaw: pedals (+ = right, nose right), weak damping, weathercock (beta + = air from the right -> nose right)
  -- v1.35: + torque reaction, collYaw deg/s^2-ish per unit of arg 210 off its trim (+ = more collective yaws the
  -- nose RIGHT, so it needs LEFT pedal - Toni: the OH-6A); 0 = none (the tests before v1.35)
  -- (pedSign -1: an EFM taking 2003 reversed - arg 213 still shows the command, the nose goes the other way)
  AC.r = AC.r + dt * (2 * (AC.pedSign or 1) * (AC.ped - AC.ped0) - 0.2 * AC.r + 1.5 * AC.beta + (AC.collYaw or 0) * (AC.coll - AC.coll0))
  AC.psi = AC.psi + dt * AC.r
  AC.chi = AC.chi + dt * 9.81 * math.tan(AC.bank) / math.max(AC.V, 10)
  AC.beta = AC.chi - AC.psi
end
-- 50 frames/s; the mission side ticks every 0.1 s
function fly(sec)
  local stop = T + sec; local nextTick = T
  while T < stop - 1e-9 do
    T = T + 0.02
    if not AC.frozen then AC.MT = AC.MT + 0.02; AC.step(0.02) end
    if T >= nextTick then py_tick(T); nextTick = T + 0.1 end
    HANDLER.onSimulationFrame()
  end
end
'''

root = make_root({})
hook, mission = setup(root)
hook.execute(FM)
mission.execute(TEXT_HELPER)
mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; fly(3)")
def msgs(): return list(mission.eval("MSG").values())
def clear(): mission.execute("MSG = {}")
def played(): return [p.name for p in hook.eval("PLAYED").values()]
def logs(s): return [l for l in hook.eval("LOG").values() if s in l]
def ac(k): return hook.eval("AC." + k)
def deg(x): return math.degrees(x)
def hot(): hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.5)")
def said(s): return any(s in m for m in msgs())
def flag(n): return mission.eval(f"trigger.misc.getUserFlag('{n}')")
def level(V=45):
    hook.execute(f"""AC.dead = false; AC.frozenArgs = nil; AC.h = 300; AC.V = {V}; AC.Vp = {V}; AC.vsPower = 0; AC.vs = 0;
      AC.theta = AC.thetaLevel; AC.q = 0; AC.bank = 0; AC.p = 0; AC.r = 0; AC.beta = 0; AC.chi = AC.psi;
      AC.e = AC.eTrim(); AC.dLow = 0; AC.a = AC.a0; AC.ped = AC.ped0;
      AC.coll = AC.coll0; AC.collCmd = 2004; AC.collSign = -1; AC.collIgnore = false; AC.pilotColl = nil;
      AC.torque = 60; AC.tot = 650; AC.n1 = 95; AC.nr = 480""")
def engaged(): return "Copilot has control" in window()
def window():
    if hook.eval("WINDOW.Box.visible") is not True: hook.execute("WINDOW.hot['Ctrl+Shift+n'](); fly(0.2)")
    else: hook.execute("fly(0.2)")
    return hook.eval("WINDOW.NavText.text")
def off():
    if engaged(): hot(); hook.execute("fly(2.5)")

A = open(HERE + "/../../mod/Mods/Services/DCSCrew/Aircraft/OH-6A/Autopilot/AltHold.lua", encoding="utf-8").read()
P = open(HERE + "/../../mod/Mods/Services/DCSCrew/Aircraft/OH-6A/profile.lua", encoding="utf-8").read()

print("== 0. Source: ASSUMED notes, config keys, collective ASSUMED, no throttle")
check("autopilot module loaded", logs("control key: hold (altitude + wings level + yaw damper) loaded, hotkey Ctrl+Shift+a"))
check("no emojis / non-ASCII characters in AltHold.lua", all(ord(c) < 128 for c in A))
check("v1.15: cp_level_first.ogg named once in AltHold.lua, with the 'level it out' reason",
      A.count("cp_level_first.ogg") == 1 and '"level it out a bit first - then I\'ll take it", "cp_level_first.ogg"' in A)
SND = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "OH-6A", "Sounds")
check("v1.15: cp_level_first.ogg in Aircraft/OH-6A/Sounds with vol80/60/40/20 copies, all real Ogg",
      all(os.path.isfile(os.path.join(SND, d, "cp_level_first.ogg"))
          and open(os.path.join(SND, d, "cp_level_first.ogg"), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20")))
check("v1.16: cp_too_slow.ogg named once in AltHold.lua, only in knots with crewApMinEngageKt 40",
      A.count("cp_too_slow.ogg") == 1
      and '(not metric() and num("crewApMinEngageKt") == 40) and "cp_too_slow.ogg" or nil' in A)
check("v1.16: cp_too_slow.ogg in Aircraft/OH-6A/Sounds with vol80/60/40/20 copies, all real Ogg",
      all(os.path.isfile(os.path.join(SND, d, "cp_too_slow.ogg"))
          and open(os.path.join(SND, d, "cp_too_slow.ogg"), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20")))
check("v1.15: no 'throttle' in the 'I have control' texts", not any("hrottle" in l for l in A.splitlines() if "I have control" in l
      or l.strip().startswith('.. " ') and "yours" in l))
check("AXES list marks the EFM taking 2001/2002/2003, the signs, args 214/215/213, beta and force trim ASSUMED",
      "ALL ASSUMED" in A and "2003 (iCommandPlaneRudder)" in A and "positive = RIGHT pedal" in A
      and "arg 213" in A and "TRIMMING_METHOD" in A and "CREW_TEXT.SLIP.beta" in A and "every gain is a guess" in A)
check("v1.14: the collective (2004, sign -1, then 2087; arg 210, 2 * arg - 1) is in AXES 8, ASSUMED, with its source lines",
      "8. Collective (v1.14): crewApCollectiveCmd 2004 (iCommandPlaneThrustCommon" in A
      and "Input/joystick/default.lua l.405" in A and "-1 = full power" in A and "Then 2087" in A
      and "iCommandHelicopterCollective" in A and "mainpanel_init.lua l.32-36" in A
      and "command_defs.lua l.254-255" in A and "2 * arg - 1" in A and "All of it" in A and "ASSUMED for this EFM" in A
      and "COLL_CANDIDATES = { { cmd = 2004, sign = -1 }, { cmd = 2087, sign = 1 } }" in A
      and "crewApCollectiveCmd = 2004, crewApCollectiveSign = -1" in A)
check("no throttle commands in the module (v1.14: 2004 is the OH-6A's collective, its throttle Keys.throttleAxis is never sent)",
      "Torque cap" not in A and "Keys.throttleAxis, default.lua l.406) is never" in A
      and "2004 \"Collective\"" in A and "iCommandPlaneThrust" not in A.replace("iCommandPlaneThrustCommon", ""))
check("no height gates left (Toni: low-level and over water)", "AglFt" not in A and "LoGetAltitudeAboveGroundLevel" not in A)
keys = ["crewApMinEngageKt", "crewApLetGoKt", "crewApMaxBankDeg", "crewApMaxPitchDeg", "crewApPitchRangeDeg",
        "crewApLowSpeedKt", "crewApAltKh", "crewApAltKv", "crewApAltKi", "crewApAltIMaxDeg", "crewApAltTauS",
        "crewApPitchTargetRate", "crewApPitchKp", "crewApPitchKd", "crewApPitchKi", "crewApPitchAuthority",
        "crewApPitchCyclicRate", "crewApRollKp", "crewApRollKd", "crewApRollKi", "crewApRollAuthority",
        "crewApRollCyclicRate", "crewApPitchArgSign", "crewApRollArgSign", "crewApYawArgSign",
        "crewApYawDamper", "crewApYawBetaP",
        "crewApYawBetaI", "crewApYawDamp", "crewApYawAuthority", "crewApYawRateLimit", "crewApYawCmd", "crewApYawSign",
        "crewApPitchFF", "crewApCollectiveHold", "crewApCollectiveCmd", "crewApCollectiveSign",
        "crewApCaptureFpm", "crewApCaptureDoneFpm", "crewApCaptureMaxS", "crewApCaptureLevelS", "crewApCaptureColl",
        "crewApCaptureCollKv", "crewApCaptureCollRate", "crewApCaptureCollAuthority", "crewApCollYawFF"]
check("every crewAp* key in the module defaults and in the profile's configDefaults",
      all(k + " = " in A and k + " = " in P for k in keys))
check("profile: hotkey autopilotHotkey Ctrl+Shift+a in P.hotkeys", 'autopilotHotkey  = "Ctrl+Shift+a"' in P
      and '{ config = "autopilotHotkey", action = "autopilot", label = "control" }' in P)

print("== 1. Engage gates")
hook.execute("fly(10)")                              # the greeting is over: the sound queue is empty
level()
hook.execute("AC.V = 18; AC.Vp = 18")                # 35 kt
LF, TS = "cp_level_first.ogg", "cp_too_slow.ogg"
def lf(n0): return played()[n0:].count(LF)
def ts(n0): return played()[n0:].count(TS)
clear(); n0 = len(played()); hot()
check("35 kt: refused, 'too slow ... 40 kt or more'", said("Copilot: too slow for me to hold it - 40 kt or more") and not engaged())
hook.execute("fly(3)")                               # the clip is over
check("v1.16: 35 kt, knots, crewApMinEngageKt 40: cp_too_slow.ogg played once, in the copilot's voice",
      ts(n0) == 1 and "cp_i_have_control.ogg" not in played()[n0:]
      and any(p.name == TS and "\\Aircraft\\OH-6A\\Sounds\\" in p.path for p in hook.eval("PLAYED").values()))
check("v1.16: no 'cp_too_slow.ogg not in the Sounds folder' log", not logs("cp_too_slow.ogg not in the Sounds folder"))
check("v1.15: the 35 kt refusal has no cp_level_first", lf(0) == 0)
hook.execute("SAVED_CONFIG['OH-6A'].crewApMinEngageKt = 50"); clear(); n0 = len(played()); hot(); hook.execute("fly(3)")
check("v1.16: crewApMinEngageKt 50: refused, '50 kt or more', text only (no cp_too_slow: the clip says 40)",
      said("Copilot: too slow for me to hold it - 50 kt or more") and not engaged() and ts(n0) == 0)
hook.execute("SAVED_CONFIG['OH-6A'].crewApMinEngageKt = nil")
level(); hook.execute("AC.bank = math.rad(35)"); clear(); n0 = len(played()); hot()
check("35 deg bank: refused, 'level it out'", said("level it out a bit first") and not engaged())
hook.execute("fly(4)")                               # the 3.3 s clip is over
check("v1.15: 35 deg bank: cp_level_first.ogg played once, in the copilot's voice (no 'I have control')",
      lf(n0) == 1 and "cp_i_have_control.ogg" not in played()[n0:]
      and any(p.name == LF and "\\Aircraft\\OH-6A\\Sounds\\" in p.path for p in hook.eval("PLAYED").values()))
hook.execute("AC.bank = 0; AC.theta = math.rad(25)"); clear(); n0 = len(played()); hot()
check("25 deg pitch: refused", said("level it out a bit first") and not engaged())
hook.execute("fly(4)")
check("v1.15: 25 deg pitch: cp_level_first.ogg played once", lf(n0) == 1)
check("v1.15: no 'cp_level_first.ogg not in the Sounds folder' log", not logs("cp_level_first.ogg not in the Sounds folder"))
level(); hook.execute("AC.torque = 85"); clear(); hot()
check("torque 85 psi: refused, 'not with the torque'", said("Copilot: not with the torque 85.0 psi, over 80.3") and not engaged())
level(); hook.execute("AC.dead = true"); clear(); hot()
check("no flight data: refused", said("no flight data") and not engaged())
check("v1.15: the torque and no-data refusals have no clip either", lf(0) == 2 and ts(0) == 1)
level(); hook.execute("AC.agl = 3; AC.h = 300")    # 10 ft above the water
n0 = len(played()); clear(); hot()
check("10 ft AGL, 87 kt: takes it (no height gate) - 'I have control - holding 980 ft, wings level, collective frozen,"
      " damping the yaw.' (v1.15: the throttle isn't named)",
      said("Copilot: I have control - holding 980 ft, wings level, collective frozen, damping the yaw.")
      and not any("hrottle" in m for m in msgs()))
hook.execute("fly(1)")
check("says 'I have control' (cp_i_have_control.ogg, the copilot's voice)", "cp_i_have_control.ogg" in played()[n0:])
check("v1.15: no cp_level_first.ogg when it takes control", lf(n0) == 0)
check("v1.16: no cp_too_slow.ogg when it takes control", ts(n0) == 0)
check("window: 'Copilot has control: holding 980 ft'", "Copilot has control: holding 980 ft" in window())
check("flag 10703 = 1 for the copilot script (sideslip calls quiet)", flag("10703") == 1)
check("engage logged with the cyclic / pedal start positions",
      logs("cyclic starts at pitch -0.25 roll 0.04, pedals 0.12 (commands 2001/2002/2003); collective frozen at arg 210"
           " 0.450 (command 2004, sign -1, then 2087 if it doesn't follow)"))

print("== 2. Holds the altitude after a 100 ft drop, pitch target within +-8 deg of the engage pitch")
p0 = ac("thetaLevel")
hook.execute("AC.h = AC.h - 30; AC.bank = math.rad(-12)")
worst_p, err = 0, []
for i in range(90):
    hook.execute("fly(1)")
    worst_p = max(worst_p, abs(deg(ac("theta") - p0)))
    err.append(ac("h") - 300)
print("    after 90 s: alt err %.1f m, max |pitch - engage| %.1f deg, bank %.2f deg, V %.1f kt"
      % (err[-1], worst_p, deg(ac("bank")), ac("V") / KT))
check("back within 30 ft in 60 s and stays there", all(abs(e) < 30 * FT for e in err[60:]))
check("overshoot under 30 ft", max(err) < 30 * FT)
check("pitch within the +-8 deg clamp (+1 deg lag) throughout", worst_p < 9)
check("wings level within 1 deg", abs(deg(ac("bank"))) < 1)
check("settled: within 10 ft, speed back near 87 kt", abs(err[-1]) < 10 * FT and abs(ac("V") / KT - 87.5) < 5)

print("== 2b. v1.12: smooth - a disturbance gives a smooth recovery (Toni: 'it needs smoothing')")
off(); level(); hot(); hook.execute("fly(20)")
p0 = ac("theta"); worst_p, worst_vs, lim_hit = 0, 0, len(logs("authority limit"))
hook.execute("AC.q = AC.q - 0.05")                 # a 3 deg/s nose-down kick
for i in range(150):                                 # and a 1 m/s downdraft from 5 s to 15 s
    if i == 25: hook.execute("AC.vsPower = -1")
    if i == 75: hook.execute("AC.vsPower = 0")
    hook.execute("fly(0.2)")
    worst_p = max(worst_p, abs(deg(ac("theta") - p0))); worst_vs = max(worst_vs, abs(ac("vs")))
print("    kick + downdraft: max pitch change %.2f deg, max |vs| %.0f fpm, alt err %.1f ft"
      % (worst_p, worst_vs / FT * 60, (ac("h") - 300) / FT))
check("pitch change within about 2 deg (%.2f)" % worst_p, worst_p <= 2.2)
check("vertical speed within +-300 fpm (%.0f)" % (worst_vs / FT * 60), worst_vs / FT * 60 <= 300)
check("no let-go", engaged())
check("the cyclic stayed inside its authority (no limit logged)", len(logs("authority limit")) == lim_hit)
check("back within 15 ft", abs(ac("h") - 300) < 15 * FT)
hook.execute("fly(30)")
w = []
for i in range(20):
    hook.execute("fly(0.5)"); w.append(deg(ac("theta")))
check("steady: no hunting (pitch spread %.2f deg over 10 s)" % (max(w) - min(w)), max(w) - min(w) < 0.3)

print("== 2c. v1.12: the stand-in reproduces Toni's log, and the v1.11 let-go was our own input")
off(); level(); hook.execute("fly(1); AC.e = AC.eTrim() + 0.58; fly(1)")
d1 = deg(ac("theta") - ac("thetaLevel"))
check("stand-in (v1.13): the v1.11 jump, 0.58 of cyclic -> about 20 deg of pitch within a second (%.1f)" % d1,
      15 < d1 < 25)
level(); hook.execute("fly(1); AC.e = AC.eTrim() - 0.045; fly(5)")
d1 = deg(ac("theta") - ac("thetaLevel"))
check("stand-in (v1.13): 0.045 forward -> about 1 deg nose down in 5 s (Toni's v1.12 log, run 2) (%.2f)" % d1,
      -2.0 < d1 < -0.8)
level(); hook.execute("AC.fixV = true; AC.e = AC.eTrim() + 0.08; fly(30)")
d1 = deg(ac("theta") - ac("thetaLevel")); hook.execute("AC.fixV = nil")
check("stand-in (v1.13): steady about 0.04 of cyclic per deg (0.08 -> %.2f deg at a fixed speed)" % d1,
      1.6 < d1 < 2.4)
level(); hook.execute("AC.theta = AC.thetaLevel + math.rad(-4); AC.e = AC.eTrim() - 4 / 57.3 / 0.436;"
                      " AC.dLow = AC.e - AC.eTrim(); fly(4)")
check("stand-in: 4 deg nose down -> -2 to -3 m/s (log: -2.8 m/s at -4 deg) (%.2f)" % ac("vs"), -3.2 < ac("vs") < -1.8)
# the v1.11 start with the v1.12 inner gains (the v1.11 / v1.12 cyclic authority was small)
V112 = ("crewApPitchKp = 0.012, crewApPitchKd = 0.012, crewApPitchKi = 0.003, crewApPitchAuthority = 0.08,"
        " crewApPitchCyclicRate = 0.04, crewApPitchFF = 0, crewApPitchTargetRate = 1.0")
def cfg_set(kv): hook.execute("local c = SAVED_CONFIG['OH-6A']; " + "; ".join("c." + x.strip() for x in kv.split(",")))
def cfg_clear(kv): cfg_set(", ".join(x.split("=")[0].strip() + " = nil" for x in kv.split(",")))
# at the log's cruise trim, -0.29 (58.3 m/s = 113 kt in the stand-in): the wrong start jumps 0.58, as in the log
level(58.3); hook.execute("SAVED_CONFIG['OH-6A'].crewApPitchArgSign = 1"); cfg_set(V112)   # v1.11: arg 214 taken as the command
n0 = len(logs("let go at")); clear(); hot(); hook.execute("fly(2)")
m = [x for x in msgs() if "you have control" in x]
check("v1.11 start (arg 214 taken as the command): lets go within 2.5 s at 20 deg pitch, as in the log",
      m and "deg bank, 20 deg pitch" in m[0] and not engaged())
ll = logs("let go at")[n0:]
print("    " + (ll[0][ll[0].index("let go"):] if ll else "no let-go log"))
check("the let-go log shows our cyclic far from the cockpit position (the jump was ours)",
      ll and "my cyclic pitch 0.2" in ll[0] and "(engage 0.290" in ll[0] and "in command units -0.2" in ll[0])
check("the reversed-arg warning names crewApPitchArgSign", logs("arg 214) reads") and logs("Check crewApPitchArgSign"))
hook.execute("SAVED_CONFIG['OH-6A'].crewApPitchArgSign = nil"); cfg_clear(V112); off(); level()
clear(); hot(); e0 = ac("e"); hook.execute("fly(0.3)")
check("v1.12 (arg sign -1): the first command is the stick where it was (%.3f -> %.3f; v1.13: the 1 %%"
      " collective probe moves it a little)" % (e0, ac("e")), abs(ac("e") - e0) < 0.01)
p0 = ac("theta"); hook.execute("fly(5)")
check("and the pitch stays put on engaging (%.2f deg)" % deg(ac("theta") - p0), abs(deg(ac("theta") - p0)) < 0.5)
n0 = len(logs("AltHold: raw +"))
hook.execute("fly(10)")
check("raw log every 1 s in the first 30 s (%d lines in 10 s)" % (len(logs("AltHold: raw +")) - n0),
      9 <= len(logs("AltHold: raw +")) - n0 <= 11)
hook.execute("fly(20)"); n0 = len(logs("AltHold: raw +")); hook.execute("fly(20)")
check("then every 5 s (%d lines in 20 s)" % (len(logs("AltHold: raw +")) - n0), 3 <= len(logs("AltHold: raw +")) - n0 <= 5)
r = logs("AltHold: raw +")[-1]
print("    " + r[r.index("raw +"):][:400])
check("raw line has the pitch rate, the target and every loop term",
      all(x in r for x in ("rate ", "target ", "[alt ", " vs ", " int ", "[P ", " D ", " I ", "cyclic roll", "engage")))
off(); level(); hot(); hook.execute("fly(5)")      # section 3 starts with the copilot flying

print("== 3. Yaw damper: a yaw-rate kick decays, a constant sideslip trims out, heading not held")
hook.execute("AC.r = 0.2")
peak = []
for i in range(10):
    hook.execute("fly(1)"); peak.append(abs(ac("r")))
print("    yaw rate after 1..10 s:", " ".join("%.3f" % x for x in peak), " pedal %.3f" % ac("ped"))
# the bare model (damping 0.2, weathercock 1.5) decays as exp(-0.1 t): still 0.07 rad/s after 10 s
check("yaw rate 0.2 rad/s -> under 0.01 within 10 s (bare model: about 0.07)", max(peak[7:]) < 0.01)
psi1 = ac("psi"); hook.execute("fly(10)")
check("not a heading hold: the heading isn't brought back (%.1f deg off the engage heading)" % deg(ac("psi") - 0.5),
      abs(ac("psi") - psi1) < math.radians(1))
# the pilot's pedals were off: engage again with a pedal 0.04 short of trim -> beta about +3 deg
off(); level(); hook.execute("AC.ped = 0.08; fly(15)")
b0 = deg(ac("beta")); print("    pedals 0.04 left of trim: beta %.1f deg before engaging" % b0)
check("stand-in: constant sideslip of about +3 deg (air from the right)", 2 < b0 < 4)
clear(); hot()
bmax = 0
for i in range(40):
    hook.execute("fly(1)")
    if i >= 30: bmax = max(bmax, abs(deg(ac("beta"))))
print("    after 40 s: beta %.2f deg, pedal %.3f (engage 0.08, trim 0.12)" % (deg(ac("beta")), ac("ped")))
check("sideslip trimmed out: under 0.5 deg after 30 s", bmax < 0.5)
check("pedal moved right towards trim, within +-0.15 of the engage position", 0.10 < ac("ped") < 0.08 + 0.15 + 1e-9)
hook.execute("AC.ped0 = 0.6; fly(30)")              # far out of trim: the authority caps it
print("    pedal trim 0.6: pedal %.3f" % ac("ped"))
check("authority: pedal never beyond engage + 0.15 (%.3f)" % ac("ped"), abs(ac("ped") - (0.08 + 0.15)) < 1e-6)
hook.execute("AC.ped0 = 0.12; fly(1)")
p1 = ac("ped"); hook.execute("fly(0.5)")
check("rate limit: at most 0.3 per second (%.3f in 0.5 s)" % abs(ac("ped") - p1), abs(ac("ped") - p1) <= 0.15 + 0.01)
hook.execute("fly(30)")

print("== 4. Low-speed guard: power off, the nose doesn't come up below 45 kt")
off(); level(); hot(); lim4 = len(logs("AltHold: cyclic pitch at the"))
hook.execute("AC.vsPower = -3; AC.Vp = 22")
rise, minV, slow_seen, ref = 0, 99, False, None
for i in range(400):
    hook.execute("fly(0.2)")
    v = ac("V") / KT; minV = min(minV, v)
    if v < 45:   # each stretch below 45 kt: the nose stays at or below where it was (1 deg for the lag)
        if ref is None: ref = ac("theta")
        rise = max(rise, deg(ac("theta") - ref))
    else:
        ref = None
    if i % 25 == 0 and "slow: nose held" in window(): slow_seen = True
print("    min IAS %.1f kt, alt err %.0f ft, pitch %.1f deg, max nose rise below 45 kt %.2f deg"
      % (minV, (ac("h") - 300) / FT, deg(ac("theta")), rise))
check("got below 45 kt (the stand-in can't hold height on that power)", minV < 45)
check("v1.13: in this power-off case the cyclic reached its +0.20 authority (v1.12: +0.08), logged with the FF term",
      [l for l in logs("AltHold: cyclic pitch at the +0.200 authority limit")[0:] if " FF +" in l]
      and len(logs("AltHold: cyclic pitch at the")) > lim4)
check("below 45 kt the nose never rose more than 1 deg", rise < 1)
check("status says 'slow: nose held'", slow_seen)
check("still flying it (not slowed to the 30 kt let-go)", engaged() and minV > 30)
hook.execute("AC.vsPower = 0; AC.Vp = 45; fly(120)")
print("    power back: alt err %.0f ft, %.0f kt" % ((ac("h") - 300) / FT, ac("V") / KT))
check("power back: climbs back to within 50 ft", abs(ac("h") - 300) < 50 * FT)

print("== 5. Pause: model time stops, no jolt")
hook.execute("AC.frozen = true; fly(5)")
e1, y1 = ac("e"), ac("ped"); hook.execute("AC.frozen = false; fly(1)")
check("cyclic and pedals continuous over the pause (%.3f -> %.3f, %.3f -> %.3f)" % (e1, ac("e"), y1, ac("ped")),
      abs(ac("e") - e1) < 0.05 and abs(ac("ped") - y1) < 0.05)
check("commands sent: cyclic pitch 2001, roll 2002, pedals 2003, collective 2004 only (no throttle, no 2087)",
      sorted(k for k in hook.eval("AC.sent").keys()) == [2001, 2002, 2003, 2004])

print("== 6. Let-go cases: each says 'You have control' and that the controls stay put")
CASES = [
    ("below 30 kt", "AC.V = 14; AC.Vp = 14", "you have control - below 30 kt"),
    ("bank 35 deg", "AC.bank = math.rad(35)", "you have control - it's at 35 deg bank"),
    ("pitch 22 deg", "AC.theta = math.rad(22)", "deg bank, 22 deg pitch"),
    ("torque 82 psi", "AC.torque = 82", "you have control - torque 82.0 psi, over 80.3"),
    ("TOT 760 C", "AC.tot = 760", "you have control - TOT 760 C, over 749"),
    ("N1 105 %", "AC.n1 = 105", "you have control - N1 105.0 %, over 104"),
    ("rotor 520 rpm", "AC.nr = 520", "you have control - rotor 520 rpm, over 514"),
    ("rotor 460 rpm", "AC.nr = 460", "you have control - rotor 460 rpm, under 465"),
    ("flight data lost", "AC.dead = true", "you have control - lost the flight data"),
]
for name, code, want in CASES:
    off(); level(); hot(); hook.execute("fly(2)")
    ok_on = engaged()
    n0 = len(played()); clear()
    hook.execute(code + "; fly(0.5)")
    hook.execute("fly(5)")             # the voice queue may still be busy with another call
    m = [x for x in msgs() if "you have control" in x]
    check(f"{name}: lets go ('{want}')", ok_on and m and want in m[0] and not engaged())
    check(f"{name}: 'The cyclic, collective and pedals stay where I left them until you move them.', cp_you_have_control.ogg",
          m and "The cyclic, collective and pedals stay where I left them until you move them." in m[0]
          and "cp_you_have_control.ogg" in played()[n0:])
check("flag 10703 back to 0 after the let-go", flag("10703") == 0)
c0 = ac("cmds"); hook.execute("fly(2)")
check("no inputs sent once it has let go", ac("cmds") == c0)

off(); level(); hot(); hook.execute("fly(1)")
hook.execute("AC.frozenArgs = { [214] = AC.e, [215] = AC.a, [213] = AC.ped }; AC.bank = math.rad(20)")
clear(); hook.execute("fly(9)")
check("cockpit cyclic frozen (EFM ignores LoSetCommand): lets go 'the cyclic doesn't answer my inputs'",
      said("you have control - the cyclic doesn't answer my inputs (see DCSCrew.log)") and not engaged())
check("logged which arg / command", logs("doesn't follow LoSetCommand 2002 - does the OH-6A EFM take export axis commands?"))
hook.execute("AC.frozenArgs = nil")

print("== 7. Hotkey, F10 menu, text key, leave, mission stop")
level(); clear(); hot()
check("hotkey on", said("I have control"))
clear(); hot()
check("hotkey off -> 'you have control'", said("Copilot: you have control. The cyclic, collective and pedals stay"))
cp = mission.eval("find(nil, 'Copilot')").id
item = mission.eval(f"find({cp}, 'Control')")
check("F10 Copilot > Control", item is not None)
clear(); item.cmd(); hook.execute("fly(1)")
check("menu toggle -> on", said("I have control"))
clear(); item.cmd(); hook.execute("fly(1)")
check("menu toggle -> off", said("you have control"))
clear(); mission.execute("sendText('ap\\1on')"); hook.execute("fly(1)")
check("text key ap on", said("I have control"))
clear(); mission.execute("sendText('ap\\1off')"); hook.execute("fly(1)")
check("text key ap off", said("you have control") and not engaged())
level(); hot(); clear(); hook.execute("TYPE = 'SpitfireLFMkIX'; fly(1.5)")
check("lets go when you leave the OH-6 ('left the OH-6')", said("you have control - left the OH-6"))
clear(); hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.5)")
check("another type: the hotkey does nothing", not said("I have control"))
hook.execute("TYPE = 'OH-6A'; fly(1.5)"); level(); hot()
check("back in the OH-6: on again", engaged())
hook.execute("HANDLER.onSimulationStop(); fly(0.5)")
c0 = ac("cmds"); hook.execute("fly(1)")
check("mission stop: off, no inputs after", ac("cmds") == c0)

print("== 8. Metric")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; fly(3)"); level()
st = mission.eval(f"find(find(nil, 'Copilot').id, 'Settings').id")
mission.eval(f"find({st}, 'Metric/Imperial')").cmd(); hook.execute("fly(3)")
clear(); hot()
check("metric: 'holding 300 m'", said("I have control - holding 300 m, wings level"))
off(); hook.execute("fly(3); AC.V = 18; AC.Vp = 18"); clear(); n0 = len(played()); hot(); hook.execute("fly(3)")
check("metric: 'too slow ... 74 km/h or more'", said("too slow for me to hold it - 74 km/h or more"))
check("v1.16: metric: text only, no cp_too_slow.ogg (the clip says knots)", played()[n0:].count("cp_too_slow.ogg") == 0)

print("== 9. Copilot script: sideslip calls quiet while the copilot has control (flag 10703)")
import lupa.lua51 as L
m = L.LuaRuntime()
m.execute(HARNESS)
m.execute("SND = {}; trigger.action.outSound = function(f) SND[#SND + 1] = f end;"
          "atmosphere.getWind = function() return {x = 0, y = 0, z = 0} end; trigger.action.setUserFlag('10725', 1)")
m.execute(open(HERE + "/../../mission/OH6_CopilotAI.lua", encoding="utf-8").read())
m.execute("runUntil(3)")
v = 90 * KT
m.execute(f"VEL = {{x = {v * math.cos(math.radians(8))}, y = 0, z = {v * math.sin(math.radians(8))}}}")
def pedal(): return [x for x in m.eval("MSG").values() if "pedal" in x.lower() and "Sideslip" not in x]
m.execute("MSG = {}; trigger.action.setUserFlag('10703', 1); runUntil(timer.getTime() + 25)")
check("flag 10703 = 1: no 'Right pedal' at 90 kt, beta +8", pedal() == [])
m.execute("MSG = {}; trigger.action.setUserFlag('10703', 0); runUntil(timer.getTime() + 25)")
check("flag 10703 = 0: 'Copilot: Right pedal' again", any("Copilot: Right pedal" in x for x in pedal()))

print("== 11. v1.13: collective hold - frozen at engage, self-check, pilot override (v1.14: on 2004, sign -1)")
def sent(c): return hook.eval(f"AC.sent[{c}] or 0")
def coll(): return ac("coll")
off(); level(); hook.execute("fly(2)")
clear(); n0 = len(logs("AltHold:")); c87 = sent(2087); hook.execute("WINDOW.hot['Ctrl+Shift+a']()")
dev = 0
for i in range(50):
    hook.execute("fly(0.02)"); dev = max(dev, abs(coll() - 0.45))
check("self-check probe: arg 210 moved at most 1 %% of travel in the first second (%.4f)" % dev, 0.005 < dev <= 0.0101)
hook.execute("fly(0.5)")
check("logged 'collective follows LoSetCommand 2004 (sign -1); holding arg 210 0.450 (command 0.100)'",
      logs("AltHold: collective follows LoSetCommand 2004 (sign -1); holding arg 210 0.450 (command 0.100)"))
check("2087 never tried when 2004 follows", sent(2087) == c87 and not logs("LoSetCommand 2087"))
c0 = sent(2004); hook.execute("fly(1)")
check("2004 sent every frame like the cyclic (%d in 1 s at 50 frames/s)" % (sent(2004) - c0), 45 <= sent(2004) - c0 <= 51)
hook.execute("fly(10)")
check("collective frozen: arg 210 stays 0.450 (%.4f)" % coll(), abs(coll() - 0.45) < 1e-6)
r = logs("AltHold: raw +")[-1]
check("raw line has 'coll arg 0.450 / sent 0.100 (hold 0.450 on 2004)'", "coll arg 0.450 / sent 0.100 (hold 0.450 on 2004)" in r)
# jitter under the 0.03 tolerance: not an override
hook.execute("AC.pilotColl = 0.47; fly(1); AC.pilotColl = nil; fly(1)")
check("a 0.02 nudge for 1 s is not taken as the pilot's (still holding 0.450, %.3f)" % coll(),
      abs(coll() - 0.45) < 1e-6 and not logs("the pilot moved the collective"))
hook.execute("AC.pilotColl = 0.50; fly(0.2)")
check("pilot raises it 0.05: not yet after 0.2 s", not logs("the pilot moved the collective"))
hook.execute("fly(0.2)")
check("after 0.3 s: 'the pilot moved the collective (arg 210 0.500, I held 0.450)'",
      logs("AltHold: the pilot moved the collective (arg 210 0.500, I held 0.450) - not sending it until it is steady"))
c0 = sent(2004)
for v in (0.52, 0.54, 0.57, 0.55):                 # still moving it
    hook.execute(f"AC.pilotColl = {v}; fly(0.3)")
check("no 2004 sent while the pilot moves it", sent(2004) == c0)
n1, p1 = len(msgs()), len(played())
hook.execute("fly(0.6)")                            # 0.55 for 0.9 s so far
check("not frozen again before 1 s steady", not logs("new collective setting"))
hook.execute("fly(0.3)")
check("steady 1 s: 'new collective setting, holding arg 210 0.550 (command -0.100)'",
      logs("AltHold: new collective setting, holding arg 210 0.550 (command -0.100)"))
check("text 'Copilot: New collective setting, holding it.', no voice clip", said("Copilot: New collective setting, holding it.")
      and played()[p1:] == [])
hook.execute("AC.pilotColl = nil; fly(5)")
check("held at the new setting after the pilot lets go of his axis (%.3f)" % coll(), abs(coll() - 0.55) < 1e-6 and sent(2004) > c0)
check("still flying it", engaged())
off()
check("let go: 'The cyclic, collective and pedals stay where I left them'", said("The cyclic, collective and pedals stay where I left them"))
c0 = sent(2004); hook.execute("fly(2)")
check("no 2004 after the let-go (all four axes released)", sent(2004) == c0)

print("== 11b. collective reversed: the sign is flipped once; the mirror lasts one probe frame")
def first_second(trace=None):
    """engage and fly the first 1.5 s frame by frame; returns arg 210 after each frame"""
    clear(); hot_frames = []
    hook.execute("WINDOW.hot['Ctrl+Shift+a']()")
    for i in range(75):
        hook.execute("fly(0.02)"); hot_frames.append(coll())
    return hot_frames
level(); hook.execute("AC.collSign = 1; fly(1)")
tr = first_second()
far = [x for x in tr if abs(x - 0.45) > 0.0101]
rv = logs("AltHold: collective reversed?")
print("    " + (rv[0][rv[0].index("collective"):] if rv else "no reversed log"))
print("    arg 210 off by more than the probe in %d frame(s): %s" % (len(far), ", ".join("%.3f" % x for x in far)))
check("logged 'collective reversed? ... on LoSetCommand 2004 ... mirror is 0.560 - a mirror jump for 1 frame(s), 0.02 s ...;"
      " set crewApCollectiveSign = 1'",
      rv and "for my 0.440 on LoSetCommand 2004" in rv[0] and "the mirror is 0.560" in rv[0]
      and "a mirror jump for 1 frame(s), 0.02 s" in rv[0] and "set crewApCollectiveSign = 1" in rv[0])
check("the mirror (0.560) shows in one frame only, then back within the probe", len(far) == 1 and abs(far[0] - 0.56) < 1e-6)
hook.execute("fly(1)")
check("then it follows and holds 0.450 (%.3f)" % coll(), abs(coll() - 0.45) < 1e-6
      and logs("AltHold: collective follows LoSetCommand 2004 (sign 1); holding arg 210 0.450"))
check("flipped once only; 2087 not tried", len(logs("AltHold: collective reversed?")) == 1 and not logs("LoSetCommand 2087"))
hook.execute("fly(10)")
check("still holding after 10 s (%.3f), still flying it" % coll(), abs(coll() - 0.45) < 1e-6 and engaged())
off()
# every collective position: a right sign never jumps; a wrong one jumps for one frame, then holds
rows, good = [], True
for h in (0.0, 0.005, 0.2, 0.44, 0.495, 0.5, 0.505, 0.56, 0.8, 0.995, 1.0):
    for wrong in (False, True):
        level(); hook.execute(f"AC.coll0 = {h}; AC.coll = {h}; AC.collSign = {1 if wrong else -1}; fly(0.5)")
        nrv = len(logs("AltHold: collective reversed?"))
        tr = first_second(); hook.execute("fly(1)")
        far = [x for x in tr if abs(x - h) > 0.0101]
        flips = len(logs("AltHold: collective reversed?")) - nrv
        held = abs(coll() - h) < 1e-6 and logs("holding arg 210 %.3f" % h)
        ok_h = held and flips == (1 if wrong else 0) and len(far) <= (1 if wrong else 0)
        good = good and bool(ok_h)
        rows.append("%.3f %s: %d far frame(s)%s" % (h, "wrong" if wrong else "right", len(far), "" if ok_h else " FAIL"))
        off(); hook.execute("AC.coll0 = 0.45")
print("    " + "; ".join(rows))
check("arg 210 at 0 .. 1 (ends and mid included): right sign - no jump; wrong sign - one flip, the mirror in one frame"
      " at most, then held", good)
# the flip didn't help (the pilot moving it, or arg 210 stuck at the mirror): nothing more sent
level(); hook.execute("AC.collSign = 1; fly(1)"); clear(); hook.execute("WINDOW.hot['Ctrl+Shift+a']()")
for i in range(50):
    hook.execute("fly(0.02)")
    if logs("AltHold: collective reversed?"): break
hook.execute("AC.collIgnore = true; fly(0.5)")     # arg 210 stays at the mirror
nb = logs("AltHold: collective doesn't come back")
print("    " + (nb[0][nb[0].index("collective"):] if nb else "no 'doesn't come back' log"))
c0 = sent(2004); hook.execute("fly(2)")
check("arg 210 stuck at the mirror after the flip: 'collective doesn't come back ... Not sending the collective any more',"
      " no more 2004, the pitch-only text, still flying", nb and sent(2004) == c0 and not logs("LoSetCommand 2087")
      and said("Copilot: I can't hold the collective - it's yours. Altitude hold is on pitch only.") and engaged())
off()

print("== 11c. collective follows neither 2004 nor 2087: carries on without the collective hold, on pitch only")
level(); hook.execute("AC.collIgnore = true; fly(1)"); clear(); hot(); hook.execute("fly(1.0)")
check("logged 'collective doesn't follow LoSetCommand 2004 (arg 210 0.450, my probe to 0.440) - trying LoSetCommand 2087'",
      logs("AltHold: collective doesn't follow LoSetCommand 2004 (arg 210 0.450, my probe to 0.440) - trying LoSetCommand 2087"))
check("no text yet while 2087 is tried", not said("I can't hold the collective"))
hook.execute("fly(1.2)")
check("logged 'collective doesn't follow LoSetCommand 2087 ... carrying on without the collective hold (altitude hold on"
      " pitch only)'",
      logs("AltHold: collective doesn't follow LoSetCommand 2087 (arg 210 0.450, my probe to 0.440) - carrying on without"
           " the collective hold (altitude hold on pitch only)"))
check("text 'Copilot: I can't hold the collective - it's yours. Altitude hold is on pitch only.'",
      said("Copilot: I can't hold the collective - it's yours. Altitude hold is on pitch only."))
c0, c1 = sent(2004), sent(2087); hook.execute("fly(5)")
check("no more 2004 / 2087 sent; still flying the cyclic and pedals", sent(2004) == c0 and sent(2087) == c1 and engaged())
w = window(); print("    window: " + w.replace("\n", " | ")[-120:])
check("window: 'Copilot has control: holding ... on pitch only'", any(l.startswith("Copilot has control: holding ") and l.rstrip().endswith("on pitch only")
      for l in w.split("\n")))   # v1.28: the menu-key hint may follow on its own line
r = logs("AltHold: raw +")[-1]
check("raw line: 'coll arg 0.450 / sent - (off)'", "coll arg 0.450 / sent - (off)" in r)
clear(); off()
check("let go: 'The cyclic and pedals stay' (collective wasn't held)", said("The cyclic and pedals stay where I left them"))

print("== 11e. v1.14: the collective follows 2087, not 2004: falls back to 2087 and says which")
level(); hook.execute("AC.collCmd = 2087; AC.collSign = 1; fly(1)"); clear(); hot(); hook.execute("fly(2.5)")
fb = logs("AltHold: collective follows LoSetCommand")
print("    " + (fb[-1][fb[-1].index("collective"):] if fb else "no follows log"))
check("logged 'doesn't follow LoSetCommand 2004 ... - trying LoSetCommand 2087'",
      logs("AltHold: collective doesn't follow LoSetCommand 2004 (arg 210 0.450, my probe to 0.440) - trying LoSetCommand 2087"))
check("logged 'collective follows LoSetCommand 2087 (sign 1) - not 2004; set crewApCollectiveCmd = 2087,"
      " crewApCollectiveSign = 1; holding arg 210 0.450 (command -0.100)'",
      logs("AltHold: collective follows LoSetCommand 2087 (sign 1) - not 2004; set crewApCollectiveCmd = 2087,"
           " crewApCollectiveSign = 1; holding arg 210 0.450 (command -0.100)"))
check("no 'can't hold' text", not said("I can't hold the collective"))
c0, c1 = sent(2004), sent(2087); hook.execute("fly(1)")
check("2087 every frame now (%d in 1 s), no more 2004" % (sent(2087) - c1), 45 <= sent(2087) - c1 <= 51 and sent(2004) == c0)
hook.execute("AC.pilotColl = 0.50; fly(0.5); AC.pilotColl = nil; fly(1.5)")
check("pilot override and re-freeze work on 2087 too (holding 0.500, %.3f)" % coll(), abs(coll() - 0.5) < 1e-6
      and logs("AltHold: new collective setting, holding arg 210 0.500 (command 0.000)"))
hook.execute("fly(1.1)"); r = logs("AltHold: raw +")[-1]
check("raw line: '(hold 0.500 on 2087)'", "(hold 0.500 on 2087)" in r)
off()
# set by hand to 2087 / 1 (the log's advice): 2087 first, then 2004 / -1
level(); hook.execute("AC.collCmd = 2087; AC.collSign = 1; fly(1)")
cfg_set("crewApCollectiveCmd = 2087, crewApCollectiveSign = 1"); clear(); n87 = len(logs("collective doesn't follow")); hot(); hook.execute("fly(2)")
check("crewApCollectiveCmd = 2087 by hand: tried first ('frozen at arg 210 0.450 (command 2087, sign 1, then 2004 if it"
      " doesn't follow)')", logs("(command 2087, sign 1, then 2004 if it doesn't follow)"))
fl = [l for l in logs("AltHold: collective follows LoSetCommand")][-1]
print("    " + fl[fl.index("collective"):])
check("... and it follows at once: 'collective follows LoSetCommand 2087 (sign 1); holding arg 210 0.450'",
      "AltHold: collective follows LoSetCommand 2087 (sign 1); holding arg 210 0.450" in fl and len(logs("collective doesn't follow")) == n87)
off(); cfg_clear("crewApCollectiveCmd = 2087, crewApCollectiveSign = 1")

print("== 11d. crewApCollectiveHold = false: the collective stays the pilot's")
level(); hook.execute("SAVED_CONFIG['OH-6A'].crewApCollectiveHold = false"); clear(); c0, c1 = sent(2004), sent(2087); hot(); hook.execute("fly(3)")
check("engage text: '... damping the yaw on the pedals. Collective is yours.' (v1.15: no throttle)",
      said("wings level, damping the yaw on the pedals. Collective is yours.") and not any("hrottle" in m for m in msgs()))
check("no 2004 / 2087 sent", sent(2004) == c0 and sent(2087) == c1)
off(); hook.execute("SAVED_CONFIG['OH-6A'].crewApCollectiveHold = nil")

print("== 12. v1.13: Toni's v1.12 flight - the collective moved under the copilot")
def climb_case(saved, hold_on):
    off(); level()
    if saved: cfg_set(saved)
    if not hold_on: hook.execute("SAVED_CONFIG['OH-6A'].crewApCollectiveHold = false")
    hot(); hook.execute("fly(5)")
    n0 = len(logs("authority limit"))
    hook.execute("AC.pilotColl = 0.58; fly(60)")      # run 2: collective up 0.13 -> about +2 m/s
    hook.execute("AC.pilotColl = nil; fly(30)")
    e = (ac("h") - 300) / FT
    lim = logs("authority limit")[n0:]
    off()
    if saved: cfg_clear(saved)
    hook.execute("SAVED_CONFIG['OH-6A'].crewApCollectiveHold = nil")
    return e, lim
e112, l112 = climb_case(V112 + ", crewApRollKp = 0.01", False)
print("    v1.12 gains, collective raised 0.13: alt err %.0f ft after 90 s, limit logs %d" % (e112, len(l112)))
check("v1.12 gains reproduce the log: the cyclic sits at -0.080 and it climbs away (> 150 ft)",
      e112 > 150 and l112 and "at the -0.080 authority limit" in l112[0])
e113, l113 = climb_case(None, False)
print("    v1.13, collective hold off, raised 0.13: alt err %.0f ft, limit logs %d" % (e113, len(l113)))
check("v1.13, collective hold off: stays within 50 ft (%.0f), no limit logged" % e113, abs(e113) < 50 and not l113)
# run 1: the pilot lowers the collective at +13 s; with the hold on it's frozen again at the new setting
off(); level(); hot(); hook.execute("fly(13)")
n0, worst = len(logs("authority limit")), 0
for v in (0.43, 0.41, 0.39, 0.37, 0.35):
    hook.execute(f"AC.pilotColl = {v}; fly(0.3)")
hook.execute("fly(1.5); AC.pilotColl = nil")
for i in range(60):
    hook.execute("fly(1)"); worst = max(worst, abs(ac("h") - 300) / FT)
print("    run 1: collective down 0.10 at +13 s: worst alt err %.0f ft, now %.0f ft, %.0f kt, pitch %.1f deg"
      % (worst, (ac("h") - 300) / FT, ac("V") / KT, deg(ac("theta"))))
check("run 1 case: frozen again at 0.350 (%.3f)" % coll(), abs(coll() - 0.35) < 1e-6 and logs("holding arg 210 0.350"))
check("run 1 case: altitude kept within 60 ft (worst %.0f; v1.12 lost 160 m+), no limit logged" % worst,
      worst < 60 and len(logs("authority limit")) == n0)
check("still flying it", engaged())
off()

print("== 13. v1.35: level-off on the collective (Toni, 16 Dec: the Gazelle's 983 fpm log; the OH-6A had no capture)")
import re as _re
FPM_ = FT / 60
hook.execute(r"""
function lvl135(sec)
  R = { cmin = AC.coll, cmax = AC.coll, rate = 0, hmax = AC.h, hmin = AC.h, frozenDev = 0, pedMin = 1e9, pedMax = -1e9 }
  local stop, w = T + sec, { t = AC.MT, c = AC.coll }
  while T < stop - 1e-9 do
    fly(0.02)
    R.cmin, R.cmax = math.min(R.cmin, AC.coll), math.max(R.cmax, AC.coll)
    R.hmax, R.hmin = math.max(R.hmax, AC.h), math.min(R.hmin, AC.h)
    if AC.MT - w.t >= 1 - 1e-9 then R.rate = math.max(R.rate, math.abs(AC.coll - w.c) / (AC.MT - w.t)); w = { t = AC.MT, c = AC.coll } end
    if FROZEN_AT then R.frozenDev = math.max(R.frozenDev, math.abs(AC.coll - FROZEN_AT)) end
  end
end
""")
def R(k): return hook.eval("R.%s" % k)
def ffs(): return [float(m.group(1)) for l in logs("AltHold: raw +") for m in [_re.search(r"pedal FF ([+-][0-9.]+)", l)] if m]
def levelled():
    l = logs("AltHold: levelled off after")
    m = l and _re.search(r"levelled off after ([0-9.]+) s at [0-9.]+ m \(([+-][0-9.]+) m", l[-1])
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)
def climb(vs, extra=""):
    off(); level(); hook.execute("AC.vsPower = %g; AC.vs = %g; AC.collYaw = 1.2; FROZEN_AT = nil; %s" % (vs, vs, extra))
    hook.execute("LOG = {}"); clear(); hook.execute("WINDOW.hot['Ctrl+Shift+a']()")
check("defaults: crewApCaptureFpm 200, done 50 fpm / 2 s, 30 s, collective on, Kv 0.02, 0.05 arg/s, +-0.15, pedal FF -0.6 (left for more)",
      'crewApCaptureFpm = 200, crewApCaptureDoneFpm = 50, crewApCaptureMaxS = 30, crewApCaptureLevelS = 2,' in A
      and 'crewApCaptureColl = true, crewApCaptureCollKv = 0.02, crewApCaptureCollRate = 0.05,' in A
      and 'crewApCaptureCollAuthority = 0.15, crewApCollYawFF = -0.6,' in A and 'crewApCollYawFF = -0.6,' in P)
# engaged climbing 984 fpm (5 m/s) with the collective at climb power
climb(5.0)
hook.execute("fly(3)"); w_ = window()
check("climbing: window status 'levelling off on the collective' during the level-off (%r)" % w_[-80:], "levelling off on the collective" in w_)
hook.execute("lvl135(37)")
s_, gain = levelled()
check("climbing 984 fpm: logged 'level-off - engaged climbing at 984 fpm ... lowering it', text 'levelling off, using the collective, then freezing it'",
      logs("AltHold: level-off - engaged climbing at 984 fpm (> 200): the collective moves for the level-off only (lowering it, at most 0.050 arg 210/s, within 0.15 of arg 210 0.450)")
      and said("Copilot: I have control - levelling off, using the collective, then freezing it; wings level, damping the yaw."))
check("... levelled off after %s s (< 30), %+.1f m, VS now %.2f m/s, still flying it" % (s_, gain or 0, ac("vs")),
      s_ is not None and s_ < 30 and 0 < gain < 40 and abs(ac("vs")) < 0.3 and engaged() and not logs("time limit"))
check("... lever DOWN %.3f (rate %.4f arg/s <= 0.05, within 0.15)" % (R("cmin") - 0.45, R("rate")),
      R("cmin") < 0.45 - 0.05 and R("cmin") >= 0.45 - 0.15 - 1e-9 and R("cmax") <= 0.45 + 0.0101 and R("rate") <= 0.05 * 1.1)
fz = [l for l in logs("AltHold: collective frozen again at arg 210")]
check("... 'collective frozen again at arg 210 X ... cyclic only from here', text 'levelled off, holding X ft, collective frozen.'",
      len(fz) == 1 and "cyclic only from here" in fz[0] and any(m.startswith("Copilot: levelled off, holding ") and m.endswith(", collective frozen.") for m in msgs()))
ff = ffs()
check("... lever DOWN -> RIGHT pedal feed-forward on the 2003 command (+ = right; FF %+.3f .. %+.3f)" % (min(ff or [0]), max(ff or [0])),
      ff and max(ff) > 0.02 and min(ff) >= 0)
hook.execute("FROZEN_AT = AC.coll; lvl135(30)")
check("... frozen after the level-off: arg 210 moved %.2g in 30 s, altitude held within %.1f m" % (R("frozenDev"), max(R("hmax") - R("hmin"), 0)),
      R("frozenDev") < 1e-9 and R("hmax") - R("hmin") < 3 and engaged())
w_ = window()
check("... window status after the level-off: 'holding', not 'levelling off' (%r)" % w_[-80:], "levelling off" not in w_ and "holding" in w_ and engaged())
# sinking: the lever goes UP, LEFT pedal
climb(-5.0)
hook.execute("lvl135(40)")
s_, gain = levelled(); ff = ffs()
check("sinking 984 fpm: 'raising it', lever UP %+.3f, levelled after %s s %+.1f m" % (R("cmax") - 0.45, s_, gain or 0),
      logs("(raising it,") and R("cmax") > 0.45 + 0.05 and R("cmax") <= 0.45 + 0.15 + 1e-9 and s_ is not None and s_ < 30 and -40 < gain < 0 and engaged())
check("... lever UP -> LEFT pedal feed-forward (Toni: more collective needs left pedal; FF %+.3f .. %+.3f)" % (min(ff or [0]), max(ff or [0])),
      ff and min(ff) < -0.02 and max(ff) <= 0)
# the feed-forward against the torque yaw: heading excursion with / without
def psi_run(extra):
    climb(-5.0, extra); hook.execute("P0 = AC.psi; PM = 0; for i = 1, 1000 do fly(0.02); PM = math.max(PM, math.abs(AC.psi - P0)) end")
    return math.degrees(hook.eval("PM"))
cfg_set("crewApCollYawFF = 0"); p0 = psi_run(""); cfg_clear("crewApCollYawFF = 0")
p1 = psi_run("")
check("... the feed-forward helps the yaw damper: heading excursion %.2f deg with FF -0.6, %.2f without" % (p1, p0), p1 < p0)
# reversed pedal axis (an EFM taking 2003 reversed, crewApYawSign -1): the command flips, the pedal still goes LEFT
cfg_set("crewApYawSign = -1, crewApCollYawFF = 0"); p0r = psi_run("AC.pedSign = -1"); cfg_clear("crewApCollYawFF = 0")
p1r = psi_run("AC.pedSign = -1"); ff = ffs()
check("... reversed pedal axis (crewApYawSign -1): FF still LEFT in pedal terms (%+.3f), heading excursion %.2f deg with FF, %.2f without" % (min(ff or [0]), p1r, p0r),
      ff and min(ff) < -0.02 and max(ff) <= 0 and p1r < p0r and engaged())
cfg_clear("crewApYawSign = -1"); off(); hook.execute("AC.pedSign = nil")
# limits configurable, the authority reached -> the pitch takes the rest
cfg_set("crewApCaptureCollRate = 0.02, crewApCaptureCollAuthority = 0.05"); climb(5.0); hook.execute("lvl135(40)")
s_, gain = levelled()
check("configurable: rate 0.02 / authority 0.05 -> %.4f arg/s, %.3f; 'at its limit ... the pitch takes the rest'; levelled after %s s" % (R("rate"), 0.45 - R("cmin"), s_),
      R("rate") <= 0.02 * 1.1 and abs(0.45 - R("cmin") - 0.05) < 1e-6 and logs("level-off: the collective at its limit (-0.050") and s_ is not None and engaged())
cfg_clear("crewApCaptureCollRate = 0.02, crewApCaptureCollAuthority = 0.05")
# torque guard: not raising past 95 % of the torque limit
climb(-5.0, "AC.torque = 78"); hook.execute("lvl135(10)")
check("torque 78 psi (over 95 %% of 80.3): 'not raising the collective', the lever stays (%.4f)" % (R("cmax") - 0.45),
      logs("level-off: torque 78.0 psi (over 76.3) - not raising the collective") and R("cmax") <= 0.45 + 0.0101 and engaged())
off(); hook.execute("AC.torque = 60")
# the pilot moves his collective during the level-off: the v1.13 rule - his setting, the level-off ends
climb(5.0); hook.execute("lvl135(2); AC.pilotColl = 0.40; lvl135(2.5)")
check("pilot moves the collective during the level-off: 'levelled off ... (the pilot moved the collective)', his setting frozen once steady",
      logs("(the pilot moved the collective) - holding it") and logs("AltHold: new collective setting, holding arg 210 0.400") and engaged())
hook.execute("AC.pilotColl = nil; lvl135(5)")
check("... held at his setting afterwards (%.3f), still flying" % ac("coll"), abs(ac("coll") - 0.40) < 1e-6 and engaged())
off()
# engaged level (or slow VS): nothing moves
climb(0.76); hook.execute("lvl135(20)")
check("150 fpm (below 200): no level-off, the collective frozen (%.4f off after the probe), old engage text" % (R("cmax") - R("cmin")),
      not logs("level-off") and R("cmax") - R("cmin") <= 0.0101 + 1e-9 and abs(ac("coll") - 0.45) < 1e-6
      and said("Copilot: I have control - holding ") and not said("using the collective"))
off(); level(); hook.execute("AC.collYaw = 0"); hot(); hook.execute("FROZEN_AT = nil; fly(2); FROZEN_AT = AC.coll; lvl135(20)")
check("engaged level: the collective never moves (%.2g), no pedal FF in the raw lines" % R("frozenDev"),
      R("frozenDev") < 1e-9 and not ffs() and engaged())
off()
cfg_set("crewApCaptureColl = false"); climb(5.0); hook.execute("lvl135(15)")
check("crewApCaptureColl false: v1.34 behaviour - holds the engage altitude, the lever frozen (%.4f), no level-off text" % (0.45 - R("cmin")),
      not logs("level-off") and 0.45 - R("cmin") <= 0.0101 and not said("levelling off"))
cfg_clear("crewApCaptureColl = false"); off()
cfg_set("crewApCollectiveHold = false"); climb(5.0); hook.execute("lvl135(5)")
check("collective hold off: no level-off on the collective (the lever is the pilot's)", not logs("level-off") and not said("levelling off"))
cfg_clear("crewApCollectiveHold = false"); off(); hook.execute("AC.collYaw = 0; AC.vsPower = 0")

print("== 10. v1.12: the v1.11 gain keys are taken out of a saved config")
hook2, _ = setup(make_root({}), config_lua="{config={['OH-6A']={crewApPitchP=1.0, crewApAltP=0.003, crewApCyclicRate=0.8,"
                 " crewApMaxBankDeg=25}}}")
hook2.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook2.eval("SAVED_CONFIG['OH-6A']")
check("old crewApPitchP / crewApAltP / crewApCyclicRate removed, new keys added, other settings kept",
      own["crewApPitchP"] is None and own["crewApAltP"] is None and own["crewApCyclicRate"] is None
      and own["crewApPitchKp"] == 0.03 and own["crewApAltKv"] == 2.0 and own["crewApMaxBankDeg"] == 25)

print("== 10b. v1.13: saved v1.12 default gains move to the new ones once; hand-set values are kept")
V112_SAVED = ("crewApPitchTargetRate=1.0, crewApPitchKp=0.012, crewApPitchKd=0.012, crewApPitchKi=0.003,"
              " crewApPitchAuthority=0.08, crewApPitchCyclicRate=0.04, crewApRollKp=0.01, crewApRollKd=0.01,"
              " crewApRollKi=0.002, crewApRollAuthority=0.05, crewApRollCyclicRate=0.04")
root3 = make_root({})
hook3, _ = setup(root3, config_lua="{config={['OH-6A']={" + V112_SAVED + ", crewApRollKi=0.005, crewApPitchKd=0.03,"
                 " ballThreshold=0.25, crewApAltKh=0.4}}}")
hook3.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook3.eval("SAVED_CONFIG['OH-6A']")
NEW = dict(crewApPitchTargetRate=2.0, crewApPitchKp=0.03, crewApPitchKi=0.008, crewApPitchAuthority=0.20,
           crewApPitchCyclicRate=0.10, crewApRollKp=0.02, crewApRollKd=0.015, crewApRollAuthority=0.12,
           crewApRollCyclicRate=0.10)
print("    " + ", ".join("%s %s" % (k, own[k]) for k in NEW))
check("v1.12 defaults -> new defaults (pitch Kp 0.03, Ki 0.008, +-0.20, 0.10/s, roll 0.02 / 0.015, +-0.12, 2 deg/s)",
      all(abs(own[k] - v) < 1e-9 for k, v in NEW.items()))
check("values changed by hand are kept (roll Ki 0.005, pitch Kd 0.03, AltKh 0.4); FF / collective keys added",
      own["crewApRollKi"] == 0.005 and own["crewApPitchKd"] == 0.03 and own["crewApAltKh"] == 0.4
      and own["crewApPitchFF"] == 0.04 and own["crewApCollectiveHold"] is True and own["crewApCollectiveCmd"] == 2004
      and own["crewApCollectiveSign"] == -1)
check("marker apGainsRev = 2; ballThreshold 0.25 -> 0.12 (ballThresholdRev = 2)",
      own["apGainsRev"] == 2 and own["ballThreshold"] == 0.12 and own["ballThresholdRev"] == 2)
# once only: someone going back to the v1.12 gains by hand keeps them
hook4, _ = setup(make_root({}), config_lua="{config={['OH-6A']={crewApPitchKp=0.012, apGainsRev=2, ballThreshold=0.25,"
                 " ballThresholdRev=2}}}")
hook4.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook4.eval("SAVED_CONFIG['OH-6A']")
check("once only: after the marker, a hand-set 0.012 / 0.25 stays", own["crewApPitchKp"] == 0.012 and own["ballThreshold"] == 0.25)

print("== 10c. v1.14: saved v1.13 collective defaults (2087, sign 1) move to 2004, sign -1 once")
hook5, _ = setup(make_root({}), config_lua="{config={['OH-6A']={crewApCollectiveHold=true, crewApCollectiveCmd=2087,"
                 " crewApCollectiveSign=1, apGainsRev=2, ballThresholdRev=2, crewApPitchKp=0.05}}}")
hook5.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook5.eval("SAVED_CONFIG['OH-6A']")
check("2087 -> 2004, sign 1 -> -1, marker apCollRev = 2; other settings kept (pitch Kp 0.05)",
      own["crewApCollectiveCmd"] == 2004 and own["crewApCollectiveSign"] == -1 and own["apCollRev"] == 2
      and own["crewApPitchKp"] == 0.05 and own["crewApCollectiveHold"] is True)
hook6, _ = setup(make_root({}), config_lua="{config={['OH-6A']={crewApCollectiveCmd=2087, crewApCollectiveSign=-1}}}")
hook6.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook6.eval("SAVED_CONFIG['OH-6A']")
check("each key on its own: 2087 -> 2004, a sign of -1 stays -1", own["crewApCollectiveCmd"] == 2004 and own["crewApCollectiveSign"] == -1)
hook7, _ = setup(make_root({}), config_lua="{config={['OH-6A']={crewApCollectiveCmd=2087, crewApCollectiveSign=1, apCollRev=2}}}")
hook7.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook7.eval("SAVED_CONFIG['OH-6A']")
check("once only: after the marker, 2087 / 1 set by hand stay", own["crewApCollectiveCmd"] == 2087 and own["crewApCollectiveSign"] == 1)
hook8, _ = setup(make_root({}), config_lua="{config={['OH-6A']={crewApCollectiveCmd=3000, crewApCollectiveSign=-1}}}")
hook8.execute("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'; frames(1)")
own = hook8.eval("SAVED_CONFIG['OH-6A']")
check("a hand-set command other than 2087 is kept (3000)", own["crewApCollectiveCmd"] == 3000 and own["apCollRev"] == 2)

print("ALL PASS" if ok_all else "SOME FAILED")
