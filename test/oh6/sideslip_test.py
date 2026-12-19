# Offline test for the sideslip monitor in the OH-6A copilot (v1.11; back from the Mosquito Navigator):
# Settings > "Sideslip Calls" (ON by default), every 10 s, sideslip beyond 3 deg at 60 kt TAS or more and
# 10 ft AGL or more -> "Copilot: Right pedal please, Boss" (beta > 0, sound id 30 cp_pedal_right.ogg) / "Copilot: Left pedal please, Boss"
# (beta < 0, id 31 cp_pedal_left.ogg). Same beta sign as Mosquito_NavigatorAI.
# Stand-ins only, not DCS: harness.lua (player frame: x forward, y up, z right), no wind unless set here.
import os, math, lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = HERE + "/../../mission/OH6_CopilotAI.lua"
ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: ok_all = False

FLAGLOG = """
FLAGLOG = {}
local set = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v) FLAGLOG[#FLAGLOG + 1] = {f = tostring(f), v = v, t = timer.getTime()}; set(f, v) end
SND = {}
trigger.action.outSound = function(f) SND[#SND + 1] = f end
atmosphere.getWind = function() return WIND or {x = 0, y = 0, z = 0} end
coord = {LOtoLL = function(p) return 42 + p.x / 111000, 42 + p.z / 82600, 0 end}
-- the mod takes each sound id: flag 10720 back to 0 (not logged)
timer.scheduleFunction(function(_, t) set("10720", 0); return t + 0.5 end, nil, 0.25)
"""
def new(present=True):
    m = L.LuaRuntime()
    m.execute(open(HERE + "/harness.lua", encoding="utf-8").read())
    m.execute(FLAGLOG)
    if present: m.execute("trigger.action.setUserFlag('10725', 1)")
    m.execute(open(SCRIPT, encoding="utf-8").read())
    m.execute("runUntil(3)")
    return m

KT = 0.514444
def fly(m, kt, beta_deg):
    """ground speed kt along the nose, sideways so that beta = beta_deg (no wind)"""
    v = kt * KT
    m.execute(f"VEL = {{x = {v * math.cos(math.radians(beta_deg))}, y = 0, z = {v * math.sin(math.radians(beta_deg))}}}")
def run(m, dt): m.execute(f"runUntil(timer.getTime() + {dt})")
def pedal(m): return [x for x in m.eval("MSG").values() if "pedal" in x.lower() and "Sideslip" not in x]
def ids(m, since):
    return [e.v for e in m.eval("FLAGLOG").values() if e.f == "10720" and e.t >= since and e.v in (30, 31)]
def logs(m): return list(m.eval("LOG").values())
def now(m): return m.eval("timer.getTime()")
def setting(m):
    root = m.eval("find(nil, 'Copilot')").id
    st = m.eval(f"find({root}, 'Settings')").id
    return m.eval(f"find({st}, 'Sideslip Calls')")

print("== 1. Menu")
m = new()
sett = [c.name for c in m.eval(f"children(find(find(nil, 'Copilot').id, 'Settings').id)").values()]
print("    Settings:", sett)
check("Settings > Sideslip Calls, after True / Magnetic", "Sideslip Calls" in sett and sett.index("Sideslip Calls") == sett.index("True / Magnetic") + 1)

print("== 2. Below 60 kt: silent")
m.execute("MSG = {}"); fly(m, 55, 10); t0 = now(m); run(m, 25)
check("55 kt, beta +10: no call", pedal(m) == [] and ids(m, t0) == [])

print("== 3. Above 60 kt, beta +5: right pedal")
m.execute("MSG = {}"); fly(m, 100, 5); t0 = now(m); run(m, 10.5)
print("   ", pedal(m))
check("'Copilot: Right pedal please, Boss'", pedal(m) == ["Copilot: Right pedal please, Boss"])
check("  sound id 30 (cp_pedal_right.ogg) on flag 10720", ids(m, t0) == [30])
check("  log: sideslip +5.0 deg ... right pedal", any("sideslip +5.0 deg at 100 kt TAS - right pedal" in l for l in logs(m)))
m.execute("MSG = {}"); run(m, 20)
check("  every 10 s while it lasts (2 more in 20 s)", len(pedal(m)) == 2)

print("== 4. Beta -5: left pedal")
m.execute("MSG = {}"); fly(m, 100, -5); t0 = now(m); run(m, 10.5)
check("'Copilot: Left pedal please, Boss', sound id 31", pedal(m) == ["Copilot: Left pedal please, Boss"] and ids(m, t0) == [31])
m.execute("MSG = {}"); fly(m, 100, 2.5); run(m, 20)
check("beta +2.5 (inside 3 deg): no call", pedal(m) == [])

print("== 5. Wind counts (air-relative velocity)")
m.execute("MSG = {}; WIND = {x = 0, y = 0, z = -5}"); fly(m, 100, 0); run(m, 10.5)
check("nose and track the same, wind 5 m/s blowing to the left: right pedal", pedal(m) == ["Copilot: Right pedal please, Boss"])
m.execute("WIND = nil")

print("== 6. Toggle off: silent")
m.execute("MSG = {}"); setting(m).cmd()
check("toggle message: OFF", any("Sideslip calls" in x and x.endswith("OFF") for x in m.eval("MSG").values()))
check("  log: sideslip calls OFF", any("sideslip calls OFF" in l for l in logs(m)))
m.execute("MSG = {}"); fly(m, 100, 8); t0 = now(m); run(m, 30)
check("off, beta +8: no call", pedal(m) == [] and ids(m, t0) == [])
setting(m).cmd(); m.execute("MSG = {}"); run(m, 10.5)
check("on again: right pedal", pedal(m) == ["Copilot: Right pedal please, Boss"])

print("== 7. On the ground / below 10 ft AGL: silent")
m.execute("MSG = {}; land.getHeight = function() return 3000 - 2.5 end"); run(m, 30)   # 8 ft above the ground
check("8 ft AGL, 100 kt, beta +8: no call", pedal(m) == [])
m.execute("MSG = {}; land.getHeight = function() return 3000 - 3.5 end"); run(m, 10.5)  # 11 ft
check("11 ft AGL: call", pedal(m) == ["Copilot: Right pedal please, Boss"])
m.execute("MSG = {}; land.getHeight = function() return 100 end; PLAYER.inAir = function() return false end"); run(m, 30)
check("inAir() false (deck, ground run): no call", pedal(m) == [])
m.execute("PLAYER.inAir = function() return true end")

print("== 8. Without the mod: the .miz clip, text as well")
m2 = new(present=False); fly(m2, 100, -6); run(m2, 11)
check("outSound Sounds/Copilot/cp_pedal_left.ogg + text", "Sounds/Copilot/cp_pedal_left.ogg" in list(m2.eval("SND").values())
      and "Copilot: Left pedal please, Boss" in pedal(m2))

print("== 9. Another aircraft type: idle, no call")
m3 = L.LuaRuntime(); m3.execute(open(HERE + "/harness.lua", encoding="utf-8").read()); m3.execute(FLAGLOG)
m3.execute("PLAYER_TYPE = 'P-51D'"); m3.execute(open(SCRIPT, encoding="utf-8").read()); fly(m3, 150, 8); m3.execute("runUntil(40)")
check("P-51D: no call", pedal(m3) == [])
check("no script errors", not any(l.startswith("ERR") or l.startswith("SCHEDERR") for l in logs(m) + logs(m2) + logs(m3)))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
