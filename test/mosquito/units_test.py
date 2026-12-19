# Offline test for the two units settings in the Mosquito (v1.09, PENDING item 1, Toni's redesign):
#   Settings > "Units km / NM"   - distance only, per mission, NM by default (as before be695f8)
#   Settings > "Metric/Imperial" - kg / m / km/h or lb / ft / kt; distance does NOT follow it.
#     Saved by the mod in DCSCrewConfig.lua (config.Mosquito.units, default "imperial"); the
#     mission mirrors it through flag UNITS = 7702 (1 imperial, 2 metric).
# The Navigator's fuel readout is percent with the weight in brackets: "(~2976 lb)" imperial,
# "(~1350 kg)" metric. Spoken fuel stays in percent (no weight word). The tank watch in the mod
# (Fuel\Tanks.lua, gallons per tank) is not changed.
#   1. defaults; 2. distance toggle alone; 3. metric (fuel, saved per aircraft, flag);
#   4. altitude texts in m (WX True Alt, clouds); 5. hook side -> mission; mission alone;
#   6. persistence, invalid value; 7. back to imperial.
# Stand-ins only, not DCS: the hook + mission harness from crew_load_test.py (fuelMassMax = 1500 kg).
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
SRC0 = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC0[:SRC0.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check
exec(SRC0[SRC0.index("LENGTHS = "):SRC0.index("}", SRC0.index("LENGTHS = ")) + 1])   # LENGTHS
exec(SRC0[SRC0.index("PIECES = "):SRC0.index("root2 = make_root(L2)")])           # voice pieces -> L2

SRC = open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read()
PROFILE, OTHER = "Mosquito", "UH-1H"
FLAG = re.search(r'local UNITS = \{[^}]*FLAG = "(\d+)"', SRC).group(1)
root = make_root(L2)

def start(config_lua="nil"):
    global hook, mission, nav, st, settings
    hook, mission = setup(root, config_lua=config_lua)
    mission.execute(TEXT_HELPER)
    mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
    hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(5)")
    nav = mission.eval("find(nil, 'Navigator')").id
    st, settings = sub(nav, "Status"), sub(nav, "Settings")
def sub(parent, name):
    it = mission.eval(f"find({parent}, {name!r})")
    return it.id if it else None
def names(parent): return [c.name for c in mission.eval(f"children({parent})").values()]
def click(parent, name):
    it = mission.eval(f"find({parent}, {name!r})")
    assert it, f"no menu item {name!r} in {names(parent)}"
    it.cmd()
def msgs(): return list(mission.eval("MSG").values())
def clear(): mission.execute("MSG = {}"); hook.execute("PLAYED = {}; LOG = {}")
def hlogs(s): return [l for l in hook.eval("LOG").values() if s in l]
def readouts():
    return [[w for w in l.split("readout: ", 1)[1].split(",") if w != "/"]
            for l in hook.eval("LOG").values() if "readout: " in l]
def flag(): return mission.eval(f"trigger.misc.getUserFlag('{FLAG}')")
def saved(key=PROFILE):
    c = hook.eval("SAVED_CONFIG")
    return c and c[key] and c[key].units
def fuel_state():
    clear(); click(st, "Fuel State"); hook.execute("frames(20)")
    fl = [x for x in msgs() if x.startswith("Navigator Fuel\n")]
    return fl[0] if fl else ""
def range_words():
    clear(); click(st, "Say BRG/RNG"); hook.execute("frames(20)")
    r = readouts()
    if not r or "w_range" not in r[-1]: return []
    w = r[-1][r[-1].index("w_range") + 1:]
    return w[:next((i + 1 for i, x in enumerate(w) if x in ("w_miles", "w_kilometres")), len(w))]
def wx(lua=None):
    if lua: mission.execute("env.mission = env.mission or {}; env.mission.weather = " + lua)
    clear(); click(st, "Weather"); hook.execute("frames(6)")
    m = [x for x in msgs() if "Navigator WX" in x]
    return m[-1] if m else ""
def target():
    wp = sub(nav, "DCT Waypoint")
    click(wp, "Refresh WPTs")
    click(wp, [n for n in names(wp) if n.startswith("Target")][0])
    hook.execute("frames(20)")

start(f"{{ config = {{ ['{OTHER}'] = {{ units = 'imperial' }} }} }}")   # another aircraft's table in the file
print("== 1. Defaults: NM, imperial")
sett = names(settings)
print("    Settings:", sett)
check("Settings: 'Units km / NM' then 'Metric/Imperial'", "Units km / NM" in sett and "Metric/Imperial" in sett
      and sett.index("Metric/Imperial") == sett.index("Units km / NM") + 1)
check("USE_NAUTICAL_MILES back, true by default", re.search(r"^local USE_NAUTICAL_MILES = true", SRC, re.M))
check(f"hook config Mosquito.units = 'imperial' (default), flag {FLAG} = 1", saved() == "imperial" and flag() == 1)
target()
check("Say BRG/RNG: 'twenty seven miles' (50 km)", range_words() == ["n_20", "d_7", "w_miles"])
ft = fuel_state()
print("   ", ft.replace("\n", " | "))
check("imperial: 'Fuel: 90% (~2976 lb)'", "Fuel: 90% (~2976 lb)" in ft)
check("WX: 'True Alt: 9842 ft' (3000 m)", "True Alt: 9842 ft" in wx())

print("== 2. Units km / NM: distance only")
clear(); click(settings, "Units km / NM")
check("message 'Navigator: Distance units set to km'", "Navigator: Distance units set to km" in msgs())
hook.execute("frames(3)")
check("no units text to the hook, config and flag unchanged", not hlogs("units: ") and saved() == "imperial" and flag() == 1)
check("Say BRG/RNG: 'fifty kilometres'", range_words() == ["n_50", "w_kilometres"])
check("fuel still lb", "Fuel: 90% (~2976 lb)" in fuel_state())
check("WX True Alt still ft", "True Alt: 9842 ft" in wx())

print("== 3. Metric/Imperial -> metric")
clear(); click(settings, "Metric/Imperial")
check("message 'Navigator: Units set to metric (m, kg, km/h)'", "Navigator: Units set to metric (m, kg, km/h)" in msgs())
hook.execute("frames(3)")
print("   ", hlogs("units: "))
check("hook: 'units: metric [Mosquito] (crew menu), saved'", hlogs("units: metric [Mosquito] (crew menu), saved"))
check(f"DCSCrewConfig.lua: Mosquito.units = 'metric', [{OTHER}] stays imperial", saved() == "metric" and saved(OTHER) == "imperial")
check(f"flag {FLAG} = 2", flag() == 2)
ft = fuel_state()
print("   ", ft.replace("\n", " | "))
check("metric: 'Fuel: 90% (~1350 kg)'", "Fuel: 90% (~1350 kg)" in ft and " lb" not in ft)
r = readouts()
check("spoken fuel still in percent (no weight word)", r and "w_percent" in r[-1]
      and "w_kilograms" not in r[-1] and "w_pounds" not in r[-1])
check("distance still km: 'fifty kilometres'", range_words() == ["n_50", "w_kilometres"])
clear(); click(settings, "Units km / NM")
check("Units km / NM back to NM while metric", "Navigator: Distance units set to NM" in msgs())
check("metric + NM: 'twenty seven miles'", range_words() == ["n_20", "d_7", "w_miles"])
check("Units km / NM did not touch Metric/Imperial", saved() == "metric" and "(~1350 kg)" in fuel_state())

print("== 4. Altitude texts in metres")
t = wx("{ visibility = { distance = 80000 }, clouds = { preset = 'Preset7', base = 2286 } }")
print("    " + t.replace("\n", " | "))
check("WX: 'True Alt: 3000 m'", "True Alt: 3000 m" in t and " ft" not in t)
check("cloud base 'BKN 2290 m', ceiling in m", "Cloud: BKN 2290 m" in t and "Ceiling: 2290 m" in t)
check("QNH line kept (hPa / inHg / mmHg)", "hPa /" in t and "inHg /" in t and "mmHg" in t)
t = wx("{ visibility = { distance = 9000 }, clouds = { density = 9, base = 300, thickness = 600, iprecptns = 1 },"
       " enable_fog = true, fog = { visibility = 800, thickness = 5000 } }")
check("legacy clouds: 'OVC 300 m', 'Tops: 900 m'; fog 'up to 5000 m'",
      "Cloud: OVC 300 m" in t and "Tops: 900 m" in t and "fog up to 5000 m" in t)
mission.execute("env.mission.weather = nil")

print("== 5. Hook side: the mission follows the mod's setting")
hook.execute("SAVED_CONFIG.Mosquito.units = 'imperial'; frames(3)")
check(f"config changed in the mod: flag {FLAG} = 1, fuel in lb", flag() == 1 and "(~2976 lb)" in fuel_state())
hook.execute("SAVED_CONFIG.Mosquito.units = 'metric'; frames(3)")
check("and back to metric from the mod", flag() == 2 and "(~1350 kg)" in fuel_state())

print("== 5b. Mission alone (no mod, flag 0)")
m = L.LuaRuntime(unpack_returned_tuples=True)
m.execute(open(HERE + "/harness.lua", encoding="utf-8").read())
m.execute("MSG = {}; trigger.action.outText = function(t) MSG[#MSG+1] = t end")
m.execute(SRC)
m.execute("runUntil(3)")
mg = m.globals()
mnav = mg.find(None, "Navigator").id
mst, mset = mg.find(mnav, "Status").id, mg.find(mnav, "Settings").id
def m_fuel():
    m.execute("MSG = {}"); mg.find(mst, "Fuel State").cmd(); m.execute("runUntil(timer.getTime() + 1)")
    f = [x for x in m.eval("MSG").values() if x.startswith("Navigator Fuel\n")]
    return f[0] if f else ""
check("no mod: imperial", "(~2976 lb)" in m_fuel())
mg.find(mset, "Metric/Imperial").cmd(); m.execute("runUntil(timer.getTime() + 5)")
check("no mod: toggled to metric, stays metric (flag 0)", "(~1350 kg)" in m_fuel())
m.execute(f"trigger.action.setUserFlag('{FLAG}', 1); runUntil(timer.getTime() + 2)")
check(f"flag {FLAG} set to 1: imperial", "(~2976 lb)" in m_fuel())
mg.find(mset, "Metric/Imperial").cmd(); m.execute("runUntil(timer.getTime() + 5)")
check("menu toggle to metric is not undone by the old flag value 1", "(~1350 kg)" in m_fuel())

print("== 6. Persistence and invalid values")
start(f"{{ config = {{ Mosquito = {{ units = 'metric' }}, ['{OTHER}'] = {{ units = 'imperial' }} }} }}")
hook.execute("frames(3)")
check(f"new start with Mosquito.units = 'metric': flag 2, fuel in kg", flag() == 2 and "(~1350 kg)" in fuel_state())
target()
check("metric start, distance NM by default: 'twenty seven miles'", range_words() == ["n_20", "d_7", "w_miles"])
start("{ config = { Mosquito = { units = 'stone' } } }")
check("invalid units: set to 'imperial' and saved, logged", saved() == "imperial"
      and any("[Mosquito] units = stone is not imperial / metric" in l for l in hook.eval("LOG").values()))
check("invalid units: flag 1, fuel in lb", flag() == 1 and "(~2976 lb)" in fuel_state())

print("== 7. Back to imperial from the menu")
start("{ config = { Mosquito = { units = 'metric' } } }")
hook.execute("frames(3)")
clear(); click(settings, "Metric/Imperial"); hook.execute("frames(3)")
check("message 'Navigator: Units set to imperial (ft, lb, kt)'", "Navigator: Units set to imperial (ft, lb, kt)" in msgs())
check("saved imperial, flag 1", saved() == "imperial" and flag() == 1 and hlogs("units: imperial [Mosquito]"))
check("fuel in lb, WX True Alt in ft", "(~2976 lb)" in fuel_state() and "True Alt: 9842 ft" in wx())
check("tank watch (Fuel\\Tanks.lua) unchanged: gallons", "about %d gallons" in
      open(HERE + "/../../mod/Mods/Services/DCSCrew/Aircraft/Mosquito/Fuel/Tanks.lua", encoding="utf-8").read())

print("\nALL PASS" if ok_all else "\nSOME FAILED")
