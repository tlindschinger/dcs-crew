# Offline test for the v3.13 Status submenu (HueyCrew v0.29 / Copilot v3.13).
# Stand-ins only, not DCS: the hook + mission harness from crew_load_test.py, a hand-made
# env.mission.weather table, terrain at 100 m (harness land.getHeight).
import os
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check
exec(SRC[SRC.index("LENGTHS = "):SRC.index("}", SRC.index("LENGTHS = ")) + 1])   # LENGTHS
exec(SRC[SRC.index("PIECES = "):SRC.index("root2 = make_root(L2")])           # voice pieces -> L2

root = make_root(L2)
hook, mission = setup(root)
mission.execute(TEXT_HELPER)
mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'; frames(5)")

nav = mission.eval("find(nil, 'Copilot')").id
status = mission.eval(f"find({nav}, 'Status')").id
names = [c.name for c in mission.eval(f"children({status})").values()]
print("  Status:", names)
check("Status items in order", names == ["Ammo", "Weather", "Fuel State", "Say BRG/RNG", "LZ Brief"])
for old in ["Start Fuel Display", "Stop Fuel Display", "Fuel Status (one-time)", "Say fuel state",
            "Weapons: Current ammo", "Damage: Airframe status", "Damage", "Wind, Temp, QNH"]:   # Damage: gone 16 Dec 2026
    check("gone: " + old, old not in names)
src = open(HERE + "/../../mission/Huey_CopilotAI.lua", encoding="utf-8").read()
check("periodic fuel display code removed", "FUEL_ACTIVE" not in src and "FUEL_DISPLAY_INTERVAL" not in src)

def msgs(): return list(mission.eval("MSG").values())
def run(item):
    mission.execute("MSG = {}"); hook.execute("PLAYED = {}")
    mission.execute(f"find({status}, '{item}').cmd()")
    hook.execute("frames(6)")
    return msgs()

m = run("Fuel State")
print("  Fuel State ->", [x.splitlines()[0] for x in m])
check("Fuel State shows the fuel readout in lb (with %)", any("Fuel" in x and " lb (" in x and "%)" in x for x in m))
fl = [x for x in m if "Copilot Fuel" in x]
print("  ", fl[0].replace("\n", " | ") if fl else "-")
check("fuel 90% of 631 kg = 1252 lb", fl and "Fuel: 1252 lb (90%)" in fl[0])
check("Fuel State no 'need the mod' text", not any("need the HueyCrew mod" in x for x in m))
said = [p.name for p in hook.eval("PLAYED").values()]
print("  spoken:", said)
check("Fuel State spoken via mod", len(said) > 0)
check("spoken: fuel one thousand two hundred and fifty pounds", said[:8] == ["w_fuel.ogg", "d_1.ogg", "n_thousand.ogg", "d_2.ogg",
      "n_hundred.ogg", "w_and.ogg", "n_50.ogg", "w_pounds.ogg"] and "w_percent.ogg" not in said)

def wx(lua):
    mission.execute("env.mission = env.mission or {}; env.mission.weather = " + lua)
    m = [x for x in run("Weather") if "Copilot WX" in x]
    print("  " + m[-1].replace("\n", "\n  ") if m else "  (none)")
    return m[-1] if m else ""

t = wx("{ visibility = { distance = 80000 }, clouds = { preset = 'Preset7', base = 2286 } }")
check("preset: lowest layer BKN 7500 ft", "Cloud: BKN 7500 ft" in t)
check("preset: above ground uses terrain 100 m", "7200 ft above ground here" in t)
check("preset: ceiling = first BKN", "Ceiling: 7500 ft" in t)
check("preset: upper layers shown", "Above: SCT" in t)
check("visibility max", "Visibility: 27 NM+" in t)
check("wind/QNH kept", "Wind:" in t and "QNH:" in t)

t = wx("{ visibility = { distance = 20000 }, clouds = { preset = 'Preset3', base = 1000 } }")
check("SCT only: no ceiling", "Cloud: SCT 3300 ft" in t and "Ceiling: none" in t)

t = wx("{ visibility = { distance = 9000 }, clouds = { density = 9, base = 300, thickness = 600, iprecptns = 1 },"
       " enable_fog = true, fog = { visibility = 800, thickness = 5000 } }")
check("legacy: OVC 1000 ft, tops", "Cloud: OVC 1000 ft" in t and "Tops: 3000 ft" in t)
check("legacy: rain", "rain" in t)
check("fog shown, aircraft in it", "fog up to 16400 ft" in t and "(you are in it)" in t)

t = wx("{ visibility = { distance = 80000 }, clouds = { density = 0, base = 300 } }")
check("clear", "Cloud: clear" in t)

t = wx("{ clouds = { preset = 'NoSuchPreset', base = 1000 } }")
check("unknown preset: base shown", "Cloud: preset NoSuchPreset, base 3300 ft" in t)
mission.execute("env.mission.weather = nil")
t = [x for x in run("Weather") if "Copilot WX" in x]
check("no weather table: WX still shown", t and "Cloud" not in t[-1])
check("WX QNH line shows hPa / inHg / mmHg", t and any("hPa /" in l and "inHg /" in l and l.rstrip().endswith("mmHg") for l in t[-1].split("\n")))

print("ALL PASS" if ok_all else "SOME FAILED")
