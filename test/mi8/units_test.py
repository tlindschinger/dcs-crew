# Offline test for the two units settings (v1.09, PENDING item 1, Toni's redesign):
#   Settings > "Units km / NM"   - distance only, per mission, NM by default (as before be695f8)
#   Settings > "Metric/Imperial" - kg / m / km/h or lb / ft / kt; distance does NOT follow it.
#     Saved by the mod in DCSCrewConfig.lua per aircraft (config[<profile>].units, default
#     "imperial"); the mission mirrors it through flag UNITS (1 imperial, 2 metric).
#   1. defaults: NM, imperial; the hook writes the flag, config units = "imperial"
#   2. distance toggle alone: km in the texts and speech; fuel lb and altitude ft unchanged
#   3. Metric/Imperial: fuel kg (text and speech), the hook saves units = "metric" for this
#      aircraft only, flag 2; distance still follows Units km / NM
#   4. the fuel-low limit stays in lb inside
#   5. altitude texts in metres: WX True Alt, cloud base / tops / fog, LZ brief elevation and
#      density altitude
#   6. hook side: config units changed in the mod -> the mission follows (flag mirror);
#      without the mod a toggle lasts for the mission; it is not undone by an old flag value
#   7. persistence: a new mission / hook start reads units = "metric" from the config and the
#      mission starts metric; an invalid value is set back to "imperial" and saved
#   8. back to imperial: lb / ft again
# Stand-ins only, not DCS: hook + mission harness from crew_load_test.py, radio stand-in from radio_stub.py.
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(HERE + "/radio_stub.py", encoding="utf-8").read())   # make_root, setup, check, env(), msgs() ...
_B = open(HERE + "/beacon_test.py", encoding="utf-8").read()
exec(_B[_B.index("STANDINS = "):_B.index("def mark(")])       # radioTransmission / mist.dynAdd stand-ins

SRC = open(HERE + "/../../mission/Mi8_CopilotAI.lua", encoding="utf-8").read()
LIMIT_LB = int(re.search(r"local FUEL_LOW_LB\s*=\s*(\d+)", SRC).group(1))
MAX_KG, KG_TO_LB = 631, 2.20462                                  # harness: fuelMassMax = 631
PROFILE, OTHER = "Mi-8MT", "Mosquito"                             # this aircraft's config key / another one
FLAG = re.search(r'local UNITS = \{[^}]*FLAG = "(\d+)"', SRC).group(1)

def start(config_lua="nil"):
    global hook, mission, nav, st, settings
    hook, mission = env(config_lua=config_lua)
    mission.execute(STANDINS)
    mission.execute("MSG = {}")
    nav = mission.eval("find(nil, 'Copilot')").id
    st, settings = sub(nav, "Status"), sub(nav, "Settings")
def sub(parent, name):
    it = mission.eval(f"find({parent}, {name!r})")
    return it.id if it else None
def names(parent): return [c.name for c in mission.eval(f"children({parent})").values()]
def click(parent, name):
    it = mission.eval(f"find({parent}, {name!r})")
    assert it, f"no menu item {name!r} in {names(parent)}"
    it.cmd()
def clear(): mission.execute("MSG = {}"); hook.execute("PLAYED = {}; LOG = {}")
def played(): return [p.name for p in hook.eval("PLAYED").values()]
def hlogs(s): return [l for l in hook.eval("LOG").values() if s in l]
def readouts():   # word pieces the Copilot sent as "say" (the hook logs them before playing)
    return [[w for w in l.split("readout: ", 1)[1].split(",") if w != "/"]
            for l in hook.eval("LOG").values() if "readout: " in l]
def fuel_text():
    fl = [x for x in msgs(mission) if x.startswith("Copilot Fuel\n")]
    return fl[0] if fl else ""
def flag(): return mission.eval(f"trigger.misc.getUserFlag('{FLAG}')")
def saved(key=PROFILE):
    c = hook.eval("SAVED_CONFIG")
    return c and c[key] and c[key].units
def range_words():
    clear(); click(st, "Say BRG/RNG"); hook.execute("frames(6)")
    r = readouts()
    if not r or "w_range" not in r[-1]: return []
    w = r[-1][r[-1].index("w_range") + 1:]
    return w[:next((i + 1 for i, x in enumerate(w) if x in ("w_miles", "w_kilometres")), len(w))]
def fuel_state():
    clear(); click(st, "Fuel State"); hook.execute("frames(15)")
    return fuel_text()
def wx(lua=None):
    if lua: mission.execute("env.mission = env.mission or {}; env.mission.weather = " + lua)
    clear(); click(st, "Weather"); hook.execute("frames(6)")
    m = [x for x in msgs(mission) if "Copilot WX" in x]
    return m[-1] if m else ""
def target():
    wp = sub(nav, "DCT Waypoint")
    click(wp, "Refresh WPTs")
    click(wp, [n for n in names(wp) if n.startswith("Target")][0])
    hook.execute("frames(2)")

start(f"{{ config = {{ ['{OTHER}'] = {{ units = 'imperial' }} }} }}")   # another aircraft's table in the file
print("== 1. Defaults: NM, imperial")
sett = names(settings)
print("    Settings:", sett)
check("Settings: 'Units km / NM' then 'Metric/Imperial'", "Units km / NM" in sett and "Metric/Imperial" in sett
      and sett.index("Metric/Imperial") == sett.index("Units km / NM") + 1)
check("USE_NAUTICAL_MILES back, true by default", re.search(r"^local USE_NAUTICAL_MILES = true", SRC, re.M))
check(f"hook config [{PROFILE}].units = 'imperial' (default), flag {FLAG} = 1", saved() == "imperial" and flag() == 1)
target()
check("Say BRG/RNG: 'twenty seven miles' (50 km)", range_words() == ["n_20", "d_7", "w_miles"])
ft = fuel_state()
check("Fuel State: 'Fuel: 1252 lb (90%)'", "Fuel: 1252 lb (90%)" in ft)
t = wx()
check("WX: 'True Alt: 9842 ft' (3000 m)", "True Alt: 9842 ft" in t)

print("== 2. Units km / NM: distance only")
clear(); click(settings, "Units km / NM")
check("message 'Copilot: Distance units set to km'", "Copilot: Distance units set to km" in msgs(mission))
hook.execute("frames(3)")
check("no units text to the hook, config and flag unchanged", not hlogs("units: ") and saved() == "imperial" and flag() == 1)
check("Say BRG/RNG: 'fifty kilometres'", range_words() == ["n_50", "w_kilometres"])
ft = fuel_state()
check("fuel still lb: 'Fuel: 1252 lb (90%)'", "Fuel: 1252 lb (90%)" in ft and " kg" not in ft)
t = wx()
check("WX True Alt still ft", "True Alt: 9842 ft" in t)
check("WX visibility in km", "Visibility:" not in t or " km" in t)

print("== 3. Metric/Imperial -> metric (distance stays km / NM)")
clear(); click(settings, "Metric/Imperial")
check("message 'Copilot: Units set to metric (m, kg, km/h)'", "Copilot: Units set to metric (m, kg, km/h)" in msgs(mission))
hook.execute("frames(3)")
print("   ", hlogs("units: "))
check(f"hook: 'units: metric [{PROFILE}] (crew menu), saved'", hlogs(f"units: metric [{PROFILE}] (crew menu), saved"))
check(f"DCSCrewConfig.lua: [{PROFILE}].units = 'metric', [{OTHER}] stays imperial", saved() == "metric" and saved(OTHER) == "imperial")
check("no top-level units key", hook.eval("SAVED_CONFIG.units") is None)
check(f"flag {FLAG} = 2", flag() == 2)
ft = fuel_state()
print("   ", ft.replace("\n", " | "))
check("Fuel State: 90% of 631 kg = 'Fuel: 568 kg (90%)'", "Fuel: 568 kg (90%)" in ft and " lb" not in ft)
r = readouts()
check("spoken: w_fuel d_5 n_hundred w_and n_70 w_kilograms (568 -> 570)",
      r and r[-1][:6] == ["w_fuel", "d_5", "n_hundred", "w_and", "n_70", "w_kilograms"])
check("w_kilograms.ogg played", "w_kilograms.ogg" in played() and "w_pounds.ogg" not in played())
check("distance still km: 'fifty kilometres'", range_words() == ["n_50", "w_kilometres"])
clear(); click(settings, "Units km / NM")
check("Units km / NM back to NM while metric: 'Distance units set to NM'", "Copilot: Distance units set to NM" in msgs(mission))
check("metric + NM: 'twenty seven miles'", range_words() == ["n_20", "d_7", "w_miles"])
check("Units km / NM did not touch Metric/Imperial", saved() == "metric" and "Fuel: 568 kg (90%)" in fuel_state())

print("== 4. Low-fuel limit stays %d lb inside" % LIMIT_LB)
above = (LIMIT_LB + 40) / (MAX_KG * KG_TO_LB)
below = (LIMIT_LB - 20) / (MAX_KG * KG_TO_LB)
mission.execute(f"FUEL = {above}"); clear(); hook.execute("frames(14)")
check(f"{LIMIT_LB + 40} lb: no low warning", not any("LOW" in x for x in msgs(mission)))
mission.execute(f"FUEL = {below}"); clear(); hook.execute("frames(14)")
low = [x for x in msgs(mission) if "Copilot Fuel: LOW" in x]
want = "Copilot Fuel: LOW - %.0f kg" % (below * MAX_KG)
print("   ", low, "want", want)
check(f"{LIMIT_LB - 20} lb: '{want}' once", low == [want])
mission.execute("FUEL = 0.9"); hook.execute("frames(14)")

print("== 5. Altitude texts in metres")
t = wx("{ visibility = { distance = 80000 }, clouds = { preset = 'Preset7', base = 2286 } }")
print("    " + t.replace("\n", " | "))
check("WX: 'True Alt: 3000 m'", "True Alt: 3000 m" in t and " ft" not in t)
check("cloud base 'BKN 2290 m', ceiling in m, above ground in m (terrain 100 m)",
      "Cloud: BKN 2290 m" in t and "Ceiling: 2290 m" in t and "2190 m above ground here" in t)
check("QNH line kept (hPa / inHg / mmHg)", "hPa /" in t and "inHg /" in t and "mmHg" in t)
t = wx("{ visibility = { distance = 9000 }, clouds = { density = 9, base = 300, thickness = 600, iprecptns = 1 },"
       " enable_fog = true, fog = { visibility = 800, thickness = 5000 } }")
print("    " + t.replace("\n", " | "))
check("legacy clouds: 'OVC 300 m', 'Tops: 900 m'; fog 'up to 5000 m'",
      "Cloud: OVC 300 m" in t and "Tops: 900 m" in t and "fog up to 5000 m" in t)
mission.execute("env.mission.weather = nil")
mission.execute("land.getHeight = function(p) if p.x == 30000 then return 250 end return 100 end")
clear()
mission.execute("fire({id=25, idx=40, text='', pos={x=30000, y=0, z=5000}, coalition=2, groupID=-1})")
mission.execute("fire({id=26, idx=40, text='LZ Alpha', pos={x=30000, y=0, z=5000}, coalition=2, groupID=-1})")
click(sub(nav, "DCT Marker"), "LZ Alpha")
b = [m for m in msgs(mission) if re.match(r"Copilot: .* brief\n", m)]
print("   ", b[0].replace("\n", " | ") if b else "(no brief)")
check("LZ brief: 'Elevation 250 m'", b and "Elevation 250 m" in b[0] and "Elevation 820 ft" not in b[0])
da = re.search(r"density altitude (-?\d+) (\w+)", b[0]) if b else None
check("LZ brief: density altitude in m (a multiple of 10)", da and da.group(2) == "m" and int(da.group(1)) % 10 == 0)

print("== 6. Hook side: the mission follows the mod's setting")
hook.execute(f"SAVED_CONFIG['{PROFILE}'].units = 'imperial'; frames(3)")
check(f"config changed in the mod: flag {FLAG} = 1, Fuel State in lb again", flag() == 1 and "Fuel: 1252 lb (90%)" in fuel_state())
hook.execute(f"SAVED_CONFIG['{PROFILE}'].units = 'metric'; frames(3)")
check("and back to metric from the mod", flag() == 2 and "Fuel: 568 kg (90%)" in fuel_state())

print("== 6b. Mission alone (no mod, flag 0): the toggle lasts; a flag change is followed, an old value is not")
m = L.LuaRuntime(unpack_returned_tuples=True)
m.execute(open(HERE + "/harness.lua", encoding="utf-8").read())
m.execute("MSG = {}; trigger.action.outText = function(t) MSG[#MSG+1] = t end")
m.execute(SRC)
m.execute("runUntil(3)")
mg = m.globals()
mnav = mg.find(None, "Copilot").id
mst, mset = mg.find(mnav, "Status").id, mg.find(mnav, "Settings").id
def m_fuel():
    m.execute("MSG = {}"); mg.find(mst, "Fuel State").cmd(); m.execute(f"runUntil(timer.getTime() + 1)")
    f = [x for x in m.eval("MSG").values() if x.startswith("Copilot Fuel\n")]
    return f[0] if f else ""
check("no mod: imperial", "Fuel: 1252 lb (90%)" in m_fuel())
mg.find(mset, "Metric/Imperial").cmd(); m.execute("runUntil(timer.getTime() + 5)")
check("no mod: toggled to metric, stays metric (flag 0)", "Fuel: 568 kg (90%)" in m_fuel())
m.execute(f"trigger.action.setUserFlag('{FLAG}', 1); runUntil(timer.getTime() + 2)")
check(f"flag {FLAG} set to 1: imperial", "Fuel: 1252 lb (90%)" in m_fuel())
mg.find(mset, "Metric/Imperial").cmd(); m.execute("runUntil(timer.getTime() + 5)")
check("menu toggle to metric is not undone by the old flag value 1", "Fuel: 568 kg (90%)" in m_fuel())
m.execute(f"trigger.action.setUserFlag('{FLAG}', 2); runUntil(timer.getTime() + 2); trigger.action.setUserFlag('{FLAG}', 1); runUntil(timer.getTime() + 2)")
check("flag 2 then 1: imperial", "Fuel: 1252 lb (90%)" in m_fuel())

print("== 7. Persistence and invalid values")
start(f"{{ config = {{ ['{PROFILE}'] = {{ units = 'metric' }}, ['{OTHER}'] = {{ units = 'imperial' }} }} }}")
hook.execute("frames(3)")
check(f"new start with [{PROFILE}].units = 'metric': flag 2", flag() == 2)
target()
check("metric start: 'twenty seven miles'", range_words() == ["n_20", "d_7", "w_miles"])
ft = fuel_state()
check("metric start: 'Fuel: 568 kg (90%)'", "Fuel: 568 kg (90%)" in ft)
start(f"{{ config = {{ ['{PROFILE}'] = {{ units = 'furlongs' }} }} }}")
check("invalid units: set to 'imperial' and saved, logged", saved() == "imperial"
      and any(f"[{PROFILE}] units = furlongs is not imperial / metric" in l for l in hook.eval("LOG").values()))
check("invalid units: flag 1, Fuel State in lb", flag() == 1 and "Fuel: 1252 lb (90%)" in fuel_state())

print("== 8. Back to imperial from the menu")
start(f"{{ config = {{ ['{PROFILE}'] = {{ units = 'metric' }} }} }}")
hook.execute("frames(3)")
clear(); click(settings, "Metric/Imperial"); hook.execute("frames(3)")
check("message 'Copilot: Units set to imperial (ft, lb, kt)'", "Copilot: Units set to imperial (ft, lb, kt)" in msgs(mission))
check("saved imperial, flag 1", saved() == "imperial" and flag() == 1 and hlogs(f"units: imperial [{PROFILE}]"))
ft = fuel_state()
check("Fuel State in lb, burn in lb", "Fuel: 1252 lb (90%)" in ft and " kg" not in ft)
check("WX True Alt in ft", "True Alt: 9842 ft" in wx())

print("\nALL PASS" if ok_all else "\nSOME FAILED")
