# Offline test for "Navigator, take control" (MosquitoCrew v0.17-v0.18 / Navigator v3.8).
# Stand-ins only, not DCS: a crude point-mass "Mosquito" (pitch/roll dynamics,
# out-of-trim elevator and a heavy wing so the integral terms have work to do)
# driven by Export.LoSetCommand(2001/2002) and read back through LoGetSelfData /
# LoGetADIPitchBankYaw / LoGetIndicatedAirSpeed, at 50 frames a second, plus
# the mission harness from crew_load_test.py.
import os, math
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check

FM = r'''
AC = { h = 2500, V = 110, gamma = 0, theta = 0.05, q = 0, bank = 0, p = 0, e = 0.04, a = 0.03,
       e0 = 0.04, a0 = 0.03, Vtrim = 110, cmds = 0, MT = 0, frozen = false }
local function clamp(x) return math.max(-1, math.min(1, x)) end
Export.LoSetCommand = function(c, v)
  if c == 2001 then AC.e = clamp(v); AC.cmds = AC.cmds + 1 elseif c == 2002 then AC.a = clamp(v); AC.cmds = AC.cmds + 1 end
end
Export.LoGetSelfData = function() if AC.dead then return nil end
  return { Position = { x = 0, y = AC.h, z = 0 }, Heading = 0, Name = "Mosquito", Flags = { Born = true } } end
Export.LoGetADIPitchBankYaw = function() return AC.theta, AC.bank, 0 end
Export.LoGetIndicatedAirSpeed = function() return AC.V end
DCS.getModelTime = function() return AC.MT end
function AC.step(dt)
  local alphaTrim = 0.05 * (110 / AC.V) ^ 2
  local alpha = AC.theta - AC.gamma
  -- full stick ~0.25 rad of alpha (~6 g at 110 m/s), short period ~2 rad/s, well damped
  AC.q = AC.q + dt * (1.0 * (AC.e - AC.e0) - 3 * AC.q - 4 * (alpha - alphaTrim))
  AC.theta = AC.theta + dt * AC.q
  AC.gamma = AC.gamma + dt * (1.8 * (alpha - alphaTrim) * math.cos(AC.bank))
  AC.V = AC.V + dt * (0.02 * (AC.Vtrim - AC.V) - 9.81 * math.sin(AC.gamma))
  AC.h = AC.h + dt * AC.V * math.sin(AC.gamma)
  AC.p = AC.p + dt * (2.5 * (AC.a - AC.a0) - 2 * AC.p)
  AC.bank = AC.bank + dt * AC.p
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

root = make_root({"bombs_away.ogg": 1.0, "i_have_control.ogg": 2.3, "you_have_control.ogg": 2.0})
hook, mission = setup(root)
hook.execute(FM)
mission.execute(TEXT_HELPER)
mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; fly(3)")
def msgs(): return list(mission.eval("MSG").values())
def played(): return [p.name for p in hook.eval("PLAYED").values()]
def ac(k): return hook.eval("AC." + k)
def deg(x): return math.degrees(x)
check("autopilot module loaded", any("control key: hold (altitude + wings level) loaded" in l for l in hook.eval("LOG").values()))

print("== 1. Engage from a 20 deg bank by hotkey: wings level, height held")
hook.execute("AC.bank = math.rad(20); AC.h = 2500")
mission.execute("MSG = {}")
hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.5)")
check("'I have control - holding 8,200 ft'", any("I have control - holding 8,200 ft" in m for m in msgs()))
check("says 'I have control' (i_have_control.ogg)", played()[-1:] == ["i_have_control.ogg"])
worst = 0
for _ in range(30):
    hook.execute("fly(1)"); worst = max(worst, abs(ac("h") - 2500))
print("    after 30 s: bank %.1f deg, alt err %.1f m, worst %.1f m, elev %.3f, ail %.3f" % (deg(ac("bank")), ac("h") - 2500, worst, ac("e"), ac("a")))
check("wings level within 1 deg after 30 s", abs(deg(ac("bank"))) < 1)
check("height within 15 m throughout", worst < 15)
hook.execute("fly(90)")
print("    after 120 s: bank %.2f deg, alt err %.2f m, pitch %.2f deg" % (deg(ac("bank")), ac("h") - 2500, deg(ac("theta"))))
check("settled: within 5 m and 0.5 deg (trim offsets found)", abs(ac("h") - 2500) < 5 and abs(deg(ac("bank"))) < 0.5)
hook.execute("WINDOW.hot['Shift+q']() ; fly(0.2)") if hook.eval("WINDOW.hot['Shift+q'] ~= nil") else hook.execute("WINDOW.hot['Ctrl+Shift+n'](); fly(0.2)")
check("window line 'Navigator has control: holding 8,200 ft'", "Navigator has control: holding 8,200 ft" in hook.eval("WINDOW.NavText.text"))

print("== 2. Gust: 60 m down and a wing drop")
hook.execute("AC.h = AC.h - 60; AC.bank = math.rad(-15)")
over = 0
for i in range(60):
    hook.execute("fly(1)")
    if i > 5: over = max(over, ac("h") - 2500)
print("    after 60 s: alt err %.1f m, max overshoot %.1f m, bank %.2f deg" % (ac("h") - 2500, over, deg(ac("bank"))))
check("back within 10 m in 60 s, overshoot under 20 m", abs(ac("h") - 2500) < 10 and over < 20 and abs(deg(ac("bank"))) < 1)

print("== 3. Power off: stall guard keeps the nose down")
hook.execute("AC.Vtrim = 35")
minV = 999
for _ in range(60):
    hook.execute("fly(1)"); minV = min(minV, ac("V"))
print("    min IAS %.1f m/s, alt %.0f m, pitch %.1f deg" % (minV, ac("h"), deg(ac("theta"))))
check("IAS held near 60 m/s, no stall (min %.1f)" % minV, minV > 55)
hook.execute("AC.Vtrim = 110; fly(120)")
print("    power back: IAS %.1f, alt %.0f m" % (ac("V"), ac("h")))
check("climbs back towards 8,200 ft with power", ac("h") > 2400 or abs(ac("h") - 2500) < 20)

print("== 4. Pause: model time stops, no jolt")
hook.execute("AC.frozen = true; fly(5)")
e1 = ac("e"); hook.execute("AC.frozen = false; fly(1)")
check("inputs continuous over the pause (%.3f -> %.3f)" % (e1, ac("e")), abs(ac("e") - e1) < 0.2)

print("== 5. F10 menu toggles, text key, safety lets go")
nav = mission.eval("find(nil, 'Navigator')").id
item = mission.eval(f"find({nav}, 'Control')")
check("F10 Navigator > Control", item is not None)
mission.execute("MSG = {}"); item.cmd(); hook.execute("fly(0.5)")
check("menu toggle -> 'you have control'", any("you have control" in m for m in msgs()))
hook.execute("fly(2.5)")
check("says 'You have control' (you_have_control.ogg)", played()[-1:] == ["you_have_control.ogg"])
c0 = ac("cmds"); hook.execute("fly(2)")
check("no inputs sent once off", ac("cmds") == c0)
mission.execute("MSG = {}"); item.cmd(); hook.execute("fly(0.5)")
check("menu toggle -> on again", any("I have control" in m for m in msgs()))
hook.execute("AC.bank = math.rad(75); fly(0.3)")
check("lets go past 60 deg bank, says so", any("you have control - she's at 7" in m for m in msgs()))
hook.execute("AC.bank = 0; AC.p = 0")
mission.execute("MSG = {}; sendText('ap\\1on')"); hook.execute("fly(0.5)")
check("text key ap on", any("I have control" in m for m in msgs()))
mission.execute("MSG = {}"); hook.execute("TYPE = 'SpitfireLFMkIX'; fly(1.5)")
check("lets go when you leave the Mosquito", any("left the Mosquito" in m for m in msgs()))
mission.execute("MSG = {}"); hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.5)")
check("another type (no DCSCrew profile): the autopilot hotkey does nothing", not msgs() and any("ignored (no DCSCrew profile for SpitfireLFMkIX)" in l for l in hook.eval("LOG").values()))
hook.execute("TYPE = 'MosquitoFBMkVI'; fly(1.5); AC.bank = math.rad(50)")
mission.execute("MSG = {}"); hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.5)")
check("takes it at 50 deg bank (limit is 60)", any("I have control" in m for m in msgs()))
hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.2); AC.bank = math.rad(65); AC.p = 0; AC.a = AC.a0")
mission.execute("MSG = {}"); hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(0.5)")
check("refuses past 60 deg bank", any("level her out" in m for m in msgs()))
hook.execute("AC.bank = 0; WINDOW.hot['Ctrl+Shift+a'](); fly(0.5); HANDLER.onSimulationStop(); fly(0.5)")
check("mission stop: off, no inputs after", (lambda c: (hook.execute("fly(1)"), ac("cmds") == c)[1])(ac("cmds")))

print("== 6. Voice files missing: text only")
os.remove(root + "/Mods/Services/DCSCrew/Aircraft/Mosquito/Sounds/i_have_control.ogg")
hook.execute("TYPE = 'MosquitoFBMkVI'; HANDLER.onMissionLoadEnd(); fly(2); AC.bank = 0; AC.p = 0")
# (the stand-in mission replays its old text keys after a reload, so make sure it's off first)
mission.execute("MSG = {}"); hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(2.5)")
if any("I have control" in m for m in msgs()): hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(2.5)")
n0 = len(played()); mission.execute("MSG = {}"); hook.execute("WINDOW.hot['Ctrl+Shift+a'](); fly(2.5)")
check("no sound, message still shown, logged", len(played()) == n0 and any("I have control" in m for m in msgs())
      and any("i_have_control.ogg not in Sounds" in l for l in hook.eval("LOG").values()))

print("== 7. Without the mod")
import lupa.lua51 as L
m3 = L.LuaRuntime(); m3.execute(HARNESS); m3.execute(open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read()); m3.execute("runUntil(3)")
n3 = m3.eval("find(nil, 'Navigator')").id
m3.execute(f"find({n3}, 'Control').cmd()")
check("needs-the-mod message", any("needs the MosquitoCrew mod" in x for x in m3.eval("MSG").values()))
print("ALL PASS" if ok_all else "SOME FAILED")
