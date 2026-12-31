# DCSCrew v1.51 (Toni, 26 Dec) offline test: Aircraft/Mosquito/Engine/Limits.lua - George's engine limit calls.
# Limits from the FB VI Pilot's Notes (Merlin 25); gauge scales from the Mosquito's mainpanel_init.lua.
# Stand-ins only, not DCS: the cockpit arguments set by hand, the model clock stepped by hand.
import os, lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "../../mod/Mods/Services/DCSCrew/Aircraft/Mosquito/Engine/Limits.lua"), encoding="utf-8").read()
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

lua = L.LuaRuntime()
lua.execute('''
ARGS, T, AIR, TEXT, VOICE, CFG = {}, 0, true, {}, {}, {}
LIM = assert(loadstring(...))()({ log = function() end, config = CFG, now = function() return T end,
  argument = function(n) return ARGS[n] end, airborne = function() return AIR end,
  outText = function(m) TEXT[#TEXT + 1] = m end, voice = function(f) VOICE[#VOICE + 1] = f end })
function run(s) local t1 = T + s; while T < t1 do T = T + 0.1; LIM.frame(true) end end
-- a healthy cruise: 2,400 RPM, +4 lb, oil 70 C / 80 lb, coolant 95 C
function cruise(side)
  local base = side == "s" and 1 or 0
  ARGS[50 + 2 * base] = 2400 / 5000; ARGS[51 + 2 * base] = 0.4
  ARGS[54 + base] = 0.280 + (0.503 - 0.280) * 4 / 6
  ARGS[56 + base] = 70 / 120; ARGS[58 + base] = 80 / 150
  ARGS[60 + base] = 0.29 + (0.39 - 0.29) * 0.5
end
cruise("p"); cruise("s")
''', SRC)
g = lua.globals()
def texts(): return list(g.TEXT.values())
def voices(): return list(g.VOICE.values())
def clear(): lua.execute("TEXT, VOICE = {}, {}")

print("== 1. Gauge scales")
check("radiator arg 0.5 -> 110 C", abs(g.LIM.unmap(0.5, lua.eval("{39.0, 40.0, 60, 80, 90, 100, 110, 120, 140.0}"), lua.eval("{-1.0, 0.0, 0.08, 0.2, 0.29, 0.39, 0.5, 0.64, 1.0}")) - 110) < 0.01)
check("RPM from the needles: 0.48 / 0.4 -> 2400", abs(g.LIM.rpm(0.48, 0.4) - 2400) < 1)
check("RPM: thousands 0.6 / hundreds 0.05 -> 3050", abs(g.LIM.rpm(0.61, 0.05) - 3050) < 1)

print("== 2. Healthy cruise: nothing")
lua.execute("run(20)")
check("no calls", not texts() and not voices())

print("== 3. Port coolant 120 C: high after 3 s, again after 60 s; 138 C: over limit")
lua.execute("ARGS[60] = 0.64 + (1.0 - 0.64) * 0.0"); lua.execute("ARGS[60] = 0.64 + 0.36 * 0 + 0.0")
lua.execute("ARGS[60] = 0.64"); lua.execute("run(2)")
check("not before 3 s", not texts())
lua.execute("run(2)")
check("'Navigator: Port coolant temperature high (120 C)' + port_coolant_high.ogg",
      texts() == ["Navigator: Port coolant temperature high (120 C)"] and voices() == ["port_coolant_high.ogg"])
lua.execute("run(30)"); check("not again within 60 s", len(texts()) == 1)
lua.execute("run(31)"); check("again after 60 s", len(texts()) == 2)
clear(); lua.execute("ARGS[60] = 0.64 + 0.36 * 18 / 20; run(4)")
check("138 C: 'over limit' (starts its own 3 s)", voices() == ["port_coolant_over.ogg"] and "138 C" in texts()[0])
clear(); lua.execute("cruise('p'); run(70)"); check("back to normal: quiet", not texts())

print("== 4. Oil: starboard oil 95 C high, 108 C over; oil pressure 25 lb only in flight")
lua.execute("ARGS[57] = 95 / 120; run(4)"); check("starboard_oil_temp_high", voices() == ["starboard_oil_temp_high.ogg"])
clear(); lua.execute("ARGS[57] = 108 / 120; run(4)"); check("starboard_oil_temp_over", voices() == ["starboard_oil_temp_over.ogg"])
clear(); lua.execute("cruise('s'); AIR = false; ARGS[58] = 25 / 150; run(10)"); check("on the ground: no oil pressure call", not voices())
lua.execute("AIR = true; run(4)"); check("in flight: port_oil_press_low (25 lb)", voices() == ["port_oil_press_low.ogg"] and "25 lb" in texts()[0])
lua.execute("run(70)"); check("25 lb: repeated after a minute", voices().count("port_oil_press_low.ogg") == 2)
clear(); lua.execute("cruise('p'); run(5); ARGS[58] = 0; run(4)"); check("zero: port_oil_press_low (0 lb)", voices() == ["port_oil_press_low.ogg"] and "0 lb" in texts()[0])
lua.execute("run(200)"); check("zero: only once, not every minute", voices() == ["port_oil_press_low.ogg"])
clear(); lua.execute("cruise('p'); run(5)")

print("== 5. Overspeed 3,100 RPM; overboost +19 lb; engine stopped: quiet")
lua.execute("ARGS[50] = 0.62; ARGS[51] = 0.1; run(4)"); check("port_overspeed", "port_overspeed.ogg" in voices())
clear(); lua.execute("cruise('p'); run(40); ARGS[55] = 0.834 + (0.887 - 0.834) * 0.5; run(4)"); print("    ", voices(), texts()); check("starboard_overboost (+19 lb)", voices() == ["starboard_overboost.ogg"] and "+19.0 lb" in texts()[0])
clear(); lua.execute("cruise('s'); AIR = false; ARGS[50] = 0; ARGS[51] = 0; ARGS[58] = 0; ARGS[56] = 10/120; run(10)")
check("port engine stopped on the ground (0 RPM, no oil pressure): quiet", not voices())
lua.execute("cruise('p'); AIR = true; run(5)")
# v1.57 (Toni, 30 Dec: ground fire, the engine lost its oil and stopped, no oil pressure call)
LOGS = []
lua.execute("ARGS[50] = 0; ARGS[51] = 0; ARGS[58] = 0; run(10)")
print("    ", voices(), texts())
check("v1.57 in flight, the engine stops: 'Navigator: Left engine failure. Emergency procedures, boss.' + port_engine_failure.ogg",
      voices()[:1] == ["port_engine_failure.ogg"] and texts()[0] == "Navigator: Left engine failure. Emergency procedures, boss.")
check("v1.57 and the oil at zero as it stops: port_oil_press_low (0 lb), once", voices()[1:] == ["port_oil_press_low.ogg"] and "0 lb" in texts()[1])
lua.execute("run(200)"); check("  both once", voices() == ["port_engine_failure.ogg", "port_oil_press_low.ogg"])
clear(); lua.execute("cruise('p'); run(5); ARGS[50] = 0; ARGS[51] = 0; run(25); ARGS[58] = 0; run(10)")
check("v1.57 oil pressure falling only after 20 s stopped: only the engine failure call", voices() == ["port_engine_failure.ogg"])
clear(); lua.execute("cruise('p'); run(5); ARGS[52] = 0; ARGS[53] = 0; run(5)")
check("v1.57 starboard stops: 'Right engine failure...' + starboard_engine_failure.ogg",
      voices() == ["starboard_engine_failure.ogg"] and texts()[0].startswith("Navigator: Right engine failure."))
lua.execute("cruise('s'); run(5)")
lua.execute("cruise('p'); run(5)")

print("== 6. Combat power: 5 min above 2,650 RPM / +7 lb")
clear(); lua.execute("cruise('s'); run(40); ARGS[52] = 2850 / 5000; ARGS[53] = 0.85; run(290)"); check("not before 5 min", not voices())
lua.execute("run(15)"); check("starboard_combat_5min once", voices() == ["starboard_combat_5min.ogg"])
lua.execute("run(300)"); check("only once while it stays there", voices() == ["starboard_combat_5min.ogg"])
clear(); lua.execute("cruise('s'); run(40); ARGS[52] = 2850 / 5000; ARGS[53] = 0.85; run(305)")
check("after 30 s back at continuous power: counts again", voices() == ["starboard_combat_5min.ogg"])

print("== 7. engineLimitCalls = false: off")
clear(); lua.execute("cruise('s'); CFG.engineLimitCalls = false; ARGS[60] = 1.0; run(10)"); check("no calls", not voices())

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
