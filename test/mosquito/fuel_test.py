# Offline test for the fuel tank watch (MosquitoCrew v0.23/v0.28, Fuel/Tanks.lua; Navigator v3.10).
# v0.28: a low reading must last 10 s, a tank arms only after holding fuel for 10 s.
# Stand-ins only, not DCS: gauge arguments 92-97 on device 0 set by hand (0 = empty,
# 1 = full scale, as the module assumes), the hook + mission harness from crew_load_test.py.
import os, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check

SIM = r'''
G = { [92] = 1.0, [93] = 1.0, [94] = 1.0, [95] = 0.0, [96] = 1.0, [97] = 1.0 }   -- no long-range tank
local cockpit = { get_argument_value = function(self, n) return G[n] or 0 end }
Export.GetDevice = function(id) if id == 0 then return cockpit end end
function gal(arg, g, full) G[arg] = g / full end
'''

root = make_root({"bombs_away.ogg": 1.0, "fuel_low.ogg": 1.0})

def env(config_lua="nil"):
    hook, mission = setup(root, config_lua=config_lua)
    hook.execute(SIM)
    mission.execute(TEXT_HELPER)
    mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
    hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(13)")   # 10 s to arm
    return hook, mission

def msgs(mission): return list(mission.eval("MSG").values())
def logs(hook, s): return [l for l in hook.eval("LOG").values() if s in l]
def played(hook): return [p.name for p in hook.eval("PLAYED").values()]

hook, mission = env()
check("tank watch loaded", logs(hook, "fuel tank watch loaded (warnings on)"))
check("raw gauge values logged", logs(hook, "Tanks: raw 92=1.000 93=1.000 96=1.000 97=1.000 94=1.000 95=0.000"))

lowmsgs = lambda: [x for x in msgs(mission) if "tank low" in x]
check("v0.28: full tanks armed after 10 s (logged), long-range not", logs(hook, "Tanks: port outer armed")
      and not logs(hook, "Tanks: long-range armed"))

print("== 1. Outer tank falls below 10 gal: warns after 10 s")
mission.execute("MSG = {}")
hook.execute("gal(96, 15, 59); frames(3)")
check("15 gal: nothing yet", not lowmsgs())
hook.execute("gal(96, 9, 59); frames(7)")
check("v0.28: 9 gal for 7 s: not yet", not lowmsgs())
hook.execute("frames(5)")
m = lowmsgs(); print("    ", m)
check("9 gal for 12 s: port outer warned once, with MAIN SUPPLY advice", len(m) == 1 and "port outer tank low, about 9 gallons" in m[0] and "port fuel cock to MAIN SUPPLY" in m[0])
check("fuel_low voice line queued", "fuel_low.ogg" in played(hook))
hook.execute("gal(96, 5, 59); frames(15)")
check("no repeat as it keeps falling", len(lowmsgs()) == 1)

print("== 2. Refilled by drop-tank transfer, falls again")
hook.execute("gal(96, 30, 59); frames(13); gal(96, 8, 59); frames(13)")
check("warned again after a refill", len([x for x in msgs(mission) if "port outer tank low" in x]) == 2)
hook.execute("gal(96, 12.5, 59); frames(13); gal(96, 9, 59); frames(13)")
check("small bounce (under limit + 3) doesn't re-arm", len([x for x in msgs(mission) if "port outer tank low" in x]) == 2)
hook.execute("gal(96, 30, 59); frames(5); gal(96, 8, 59); frames(13)")
check("v0.28: refilled for only 5 s doesn't re-arm", len([x for x in msgs(mission) if "port outer tank low" in x]) == 2)

print("== 2b. v0.28: low g - gauges dip to zero for a moment")
hook, mission = env()
mission.execute("MSG = {}")
hook.execute("gal(92, 0, 146); gal(94, 0, 53); frames(4); G[92] = 1; G[94] = 1; frames(13)")
check("one or two gauges at zero for 4 s: quiet", not lowmsgs())
hook.execute("for k in pairs(G) do G[k] = 0 end; frames(6); G[92]=1; G[93]=1; G[94]=1; G[96]=1; G[97]=1; frames(13)")
check("every gauge at zero for 6 s: quiet", not lowmsgs())
hook.execute("for _ = 1, 6 do gal(93, 0, 146); frames(4); G[93] = 1; frames(2) end")
check("repeated short dips (4 s each) don't add up", not lowmsgs())

print("== 3. Inner and centre limits; long-range tank empty at take-off")
mission.execute("MSG = {}")
hook.execute("gal(93, 24, 146); gal(94, 7, 53); frames(13)")
m = msgs(mission)
check("starboard inner at 24 gal warned, no cock advice", any("starboard inner tank low, about 24 gallons" in x and "MAIN" not in x for x in m))
check("centre at 7 gal warned", any("centre tank low, about 7 gallons" in x for x in m))
check("long-range (always empty) quiet", not any("long-range" in x for x in m))
hook, mission = env()
mission.execute("MSG = {}")
hook.execute("gal(95, 11.5, 63); frames(30); gal(95, 2, 63); frames(13)")
check("v0.28: long-range gauge showing a little (11.5 gal, under 20 %) never arms, so never warns",
      not any("long-range" in x for x in msgs(mission)))
hook.execute("for _ = 1, 5 do gal(95, 40, 63); frames(4); gal(95, 0, 63); frames(13) end")
check("v0.28: empty long-range needle bouncing to 40 gal for 4 s (low g) doesn't arm or warn",
      not any("long-range" in x for x in msgs(mission)) and not logs(hook, "Tanks: long-range armed"))
hook.execute("gal(95, 63, 63); frames(13); gal(95, 6, 63); frames(13)")
check("long-range that was filled warns when low", any("long-range tank low, about 6 gallons" in x for x in msgs(mission)))

print("== 4. Gauges off (electrical services switch off): quiet")
mission.execute("MSG = {}")
hook.execute("for k in pairs(G) do G[k] = 0 end; frames(30)")
check("all zero: no warnings", not lowmsgs())
hook.execute("G[92]=1; G[93]=1; G[94]=1; G[96]=1; G[97]=1; frames(13)")
check("back on full: still quiet", not lowmsgs())

print("== 5. Status > Tank contents")
hook.execute("gal(92, 120, 146); gal(97, 40, 59); frames(1)")
mission.execute("MSG = {}")
nav = mission.eval("find(nil, 'Navigator')")
st = mission.eval(f"find({nav.id}, 'Status')")
item = mission.eval(f"find({st.id}, 'Tank contents')")
check("menu item there", item is not None)
item.cmd(); hook.execute("frames(2)")
m = [x for x in msgs(mission) if "tanks (gal)" in x]
print("    ", m)
check("report lists every tank", m and all(s in m[0] for s in ["port inner 120", "starboard inner 146", "port outer 59", "starboard outer 40", "centre 53", "long-range 0"]))
hook.execute("for k in pairs(G) do G[k] = 0 end")
mission.execute("MSG = {}"); item.cmd(); hook.execute("frames(2)")
check("gauges off: says so", any("electrical services switch" in x for x in msgs(mission)))

print("== 6. Not in a Mosquito / warnings off")
hook, mission = env("{config={fuelTankWarnings=false}}")
mission.execute("MSG = {}"); hook.execute("frames(3); gal(96, 5, 59); frames(13)")
check("fuelTankWarnings = false: quiet", not any("tank low" in x for x in msgs(mission)))
hook, mission = env("{config={fuelTankLow={outer=20}}}")
mission.execute("MSG = {}"); hook.execute("gal(96, 18, 59); frames(13)")
check("fuelTankLow.outer = 20: warns at 18", any("port outer tank low, about 18" in x for x in msgs(mission)))
hook, mission = env()
hook.execute("TYPE = 'SpitfireLFMkIX'; frames(3)")
mission.execute("MSG = {}"); hook.execute("gal(96, 5, 59); frames(13)")
check("other aircraft: quiet", not any("tank low" in x for x in msgs(mission)))

hook, mission = env("{config={fuelTankLowDelay=30}}")
mission.execute("MSG = {}"); hook.execute("frames(20); gal(96, 5, 59); frames(20)")
check("v0.28: fuelTankLowDelay = 30: not after 20 s", not lowmsgs())
hook.execute("frames(12)")
check("... warns after 30 s", any("port outer tank low" in x for x in msgs(mission)))

print("ALL PASS" if ok_all else "SOME FAILED")
