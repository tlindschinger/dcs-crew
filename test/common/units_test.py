# Offline test for the two units settings (v1.09, PENDING item 1, Toni's redesign) across
# the four aircraft (v1.10: + OH-6A):
#   1. "Units km / NM" is back as it was before be695f8 (distance only, per mission, NM default);
#      "Metric/Imperial" follows it in Settings, toggles UNITS and sends text key "units"
#   2. the same UNITS block in the three crew scripts (only FLAG differs), mission/ copies the same
#   3. UNITS in plain Lua: normalize / toggle / describe, altitude, weight, speed, the flag mirror
#   4. profiles: flag UNITS 7702 / 8702 / 9702 (each used once), configDefaults units = "imperial"
#   5. the mod: DCSCrewConfig.lua per aircraft (Mi-8 metric, Huey imperial in the same file), the
#      flag per aircraft, an invalid value set back to imperial and saved, kept for the next session
#   6. clips: metre reference calls, cp_20, w_kilograms with vol copies; the vol lookup picks the
#      Common volNN copies (atc_*, ref_*), the aircraft's own copies first (Mi-8 Dmitry)
# Stand-ins only (test/common/env.py, plain Lua), not DCS.
import os, re, shutil, tempfile, lupa.lua51 as L
from env import make_root, Env, check, done, put, MIST_STUB
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)
import tree

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
MOD = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew")
SCRIPTS = {"Mosquito": "Mosquito/Mosquito_NavigatorAI.lua", "UH-1H": "UH-1H/Huey_CopilotAI.lua",
           "Mi-8MT": "Mi-8MT/Mi8_CopilotAI.lua", "OH-6A": "OH-6A/OH6_CopilotAI.lua"}
FLAGS = {"Mosquito": "7702", "UH-1H": "8702", "Mi-8MT": "9702", "OH-6A": "10702"}
CREW = {"Mosquito": "Navigator", "UH-1H": "Copilot", "Mi-8MT": "Copilot", "OH-6A": "Copilot"}
def read(p): return open(p, encoding="utf-8").read()

print("== 1. Menu items")
START = "local UNITS = {"
END_RE = re.compile(r"function UNITS\.speedText\(kt\).*?\nend\n", re.S)
blocks, srcs = {}, {}
for ac, rel in SCRIPTS.items():
    src = srcs[ac] = read(os.path.join(MOD, "Aircraft", rel))
    old = ('    navMenu.addCommandForGroup(gid, "Units km / NM", menuSettings,\n'
           '        function()\n'
           '            USE_NAUTICAL_MILES = not USE_NAUTICAL_MILES\n'
           '            local mode = USE_NAUTICAL_MILES and "NM" or "km"\n'
           f'            outTextLocal("{CREW[ac]}: Distance units set to " .. mode, 5)\n'
           '        end\n'
           '    )\n')
    i = src.find(old)
    check(f"{ac}: 'Units km / NM' exactly as before be695f8", i >= 0)
    check(f"{ac}: local USE_NAUTICAL_MILES = true (NM default, per mission)", re.search(r"^local USE_NAUTICAL_MILES = true\b", src, re.M))
    nxt = src[i + len(old):i + len(old) + 400] if i >= 0 else ""
    check(f"{ac}: 'Metric/Imperial' right after it: toggle, text 'units', message",
          nxt.startswith('    navMenu.addCommandForGroup(gid, "Metric/Imperial", menuSettings,')
          and "UNITS.toggle()" in nxt and 'crewText(UNITS.mode, "units")' in nxt
          and f'"{CREW[ac]}: Units set to " .. UNITS.describe()' in nxt)
    code = "\n".join(l.split("--", 1)[0] for l in src.splitlines())
    check(f"{ac}: distance uses USE_NAUTICAL_MILES, not UNITS (no UNITS.distance)", "UNITS.distance" not in code
          and code.count("USE_NAUTICAL_MILES") >= 4)

print("== 2. The same UNITS block, mission copies")
for ac, rel in SCRIPTS.items():
    src = srcs[ac]
    i = src.find(START); m = END_RE.search(src, i if i >= 0 else 0)
    check(f"{ac}: UNITS block found, FLAG = \"{FLAGS[ac]}\"", i >= 0 and m and f'FLAG = "{FLAGS[ac]}"' in src[i:i + 200])
    blocks[ac] = re.sub(r'FLAG = "\d+"', 'FLAG = "x"', src[i:m.end()]) if i >= 0 and m else ""
    blocks[ac] = re.sub(r'config\["[^"]+"\]|config\.\w+(?=\.units)', "config[x]", blocks[ac])
    miz = read(os.path.join(TOP, "mission", os.path.basename(rel)))
    check(f"{ac}: mission/{os.path.basename(rel)} == the mod's copy", miz == src)
    check(f"{ac}: UNITS is one local (Lua 5.1: 200 locals in the main chunk)", src.count("local UNITS") == 1)
    check(f"{ac}: UNITS.mirror on a 0.5 s timer", re.search(r"timer\.scheduleFunction\(function\(_, time\)\s*pcall\(UNITS\.mirror\)\s*return time \+ 0\.5", src))
check("the same UNITS block in all four scripts (only FLAG differs)", len(set(blocks.values())) == 1 and blocks["UH-1H"])

print("== 3. UNITS in plain Lua")
lua = L.LuaRuntime()
lua.execute("FLAGS = {}; trigger = {misc = {getUserFlag = function(f) return FLAGS[f] or 0 end}}")
lua.execute(re.sub(r"^local UNITS", "UNITS", srcs["UH-1H"][srcs["UH-1H"].find(START):END_RE.search(srcs["UH-1H"], srcs["UH-1H"].find(START)).end()]))
U = lua.globals().UNITS
def ev(e):
    r = lua.eval(e)
    return r[0] if isinstance(r, tuple) else r
check("default imperial", U.mode == "imperial" and ev("UNITS.imperial()") is True)
for v, want in [("'metric'", "metric"), ("'Imperial'", "imperial"), ("'m'", "metric"), ("'ft'", "imperial"),
                ("'kg'", "metric"), ("'lb'", "imperial"), ("'km/h'", "metric"), ("'kt'", "imperial")]:
    check(f"normalize({v}) = {want}", ev(f"UNITS.normalize({v})") == want)
check("normalize('km' / 'NM' / nil / 'furlongs') = nil (distance is not this setting)",
      all(ev(f"UNITS.normalize({v})") is None for v in ("'km'", "'NM'", "nil", "'furlongs'")))
check("toggle: imperial -> metric -> imperial", ev("UNITS.toggle()") == "metric" and ev("UNITS.toggle()") == "imperial")
check("describe: 'imperial (ft, lb, kt)'", ev("UNITS.describe()") == "imperial (ft, lb, kt)")
check("altText(9842.5) = '9842 ft' (cut, as the old %d ft)", ev("UNITS.altText(9842.5)") == "9842 ft")
check("altText(7499, 100, 10) = '7500 ft'", ev("UNITS.altText(7499, 100, 10)") == "7500 ft")
check("weightText(631 * 0.9) = '1252 lb', speedText(90) = '90 kt'", ev("UNITS.weightText(631 * 0.9)") == "1252 lb"
      and ev("UNITS.speedText(90)") == "90 kt")
check("weight word w_pounds, speed word w_knots", ev("select(3, UNITS.weight(100))") == "w_pounds" and ev("select(3, UNITS.speed(90))") == "w_knots")
lua.execute("UNITS.set('metric')")
check("describe: 'metric (m, kg, km/h)'", ev("UNITS.describe()") == "metric (m, kg, km/h)")
check("altText(9843) = '3000 m', altText(7500, 100, 10) = '2290 m'", ev("UNITS.altText(9843)") == "3000 m"
      and ev("UNITS.altText(7500, 100, 10)") == "2290 m")
check("weightText(631 * 0.9) = '568 kg', weightFromLb(300) = 136 kg", ev("UNITS.weightText(631 * 0.9)") == "568 kg"
      and abs(ev("UNITS.weightFromLb(300)") - 300 / 2.20462) < 1e-9)
check("speed(90 kt) = 166.68 km/h, 'w_kilometres_per_hour' (for future speed calls)", abs(ev("UNITS.speed(90)") - 166.68) < 1e-9
      and ev("select(3, UNITS.speed(90))") == "w_kilometres_per_hour" and ev("UNITS.speedText(90)") == "167 km/h")
lua.execute("UNITS.mirror()")
check("mirror, flag 0 (no mod): mode kept", U.mode == "metric")
lua.execute("FLAGS[UNITS.FLAG] = 1; UNITS.mirror()")
check("mirror, flag 1: imperial", U.mode == "imperial")
lua.execute("UNITS.toggle(); UNITS.mirror()")
check("local toggle, flag unchanged at 1: stays metric", U.mode == "metric")
lua.execute("FLAGS[UNITS.FLAG] = 2; UNITS.mirror(); UNITS.toggle(); UNITS.mirror()")
check("flag 2 -> metric; local toggle to imperial not undone by the old 2", U.mode == "imperial")
lua.execute("FLAGS[UNITS.FLAG] = 1; UNITS.mirror(); FLAGS[UNITS.FLAG] = 2; UNITS.mirror()")
check("flag 1 then 2: metric", U.mode == "metric")

print("== 4. Profiles")
everything = ""
for root_, _, files in os.walk(MOD):
    for f in files:
        if f.endswith(".lua"): everything += read(os.path.join(root_, f))
for ac, fl in FLAGS.items():
    prof = read(os.path.join(MOD, "Aircraft", ac, "profile.lua"))
    check(f"{ac}: profile flag UNITS = \"{fl}\"", f'UNITS = "{fl}"' in prof)
    check(f"{ac}: configDefaults units = \"imperial\"", re.search(r'^\s*units\s*=\s*"imperial",', prof, re.M))
    check(f"{ac}: flag {fl} used only by the profile and the crew script's UNITS",
          everything.count(f'"{fl}"') == 2 and everything.count(f"'{fl}'") == 0)
core = read(os.path.join(MOD, "Common", "DCSCrew_core.lua"))
check("core: text key 'units' saved, flag written in the poll", 'key == "units"' in core and "F.UNITS" in core)

print("== 5. The mod: DCSCrewConfig.lua per aircraft, flags, persistence")
r = make_root()
put(r + "/Config/DCSCrewConfig.lua",
    'config = { ["Mi-8MT"] = { units = "metric" }, ["UH-1H"] = { units = "imperial" }, Mosquito = { units = "Metric" } }\n')
e = Env(r); e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'Mi-8MT'"); e.frames(3)
cf = e.config_file()
check("loaded: Mi-8MT metric, UH-1H imperial kept", e.ev("SAVED_CONFIG and SAVED_CONFIG['Mi-8MT'].units") == "metric"
      and e.ev("SAVED_CONFIG['UH-1H'].units") == "imperial")
check("Mosquito 'Metric' (not exactly imperial / metric): imperial, logged, saved",
      e.ev("SAVED_CONFIG.Mosquito.units") == "imperial" and e.logs("[Mosquito] units = Metric is not imperial / metric - imperial"))
check("no top-level units in the file", e.ev("SAVED_CONFIG.units") is None)
check("in the Mi-8: flag 9702 = 2", e.mission.eval("trigger.misc.getUserFlag('9702')") == 2)
e.run("TYPE = 'UH-1H'"); e.frames(3)
check("in the Huey (same session, same file): flag 8702 = 1", e.mission.eval("trigger.misc.getUserFlag('8702')") == 1)
e.run("SAVED_CONFIG['UH-1H'].units = 'metric'"); e.frames(2)
check("Huey set to metric in the mod: flag 8702 = 2", e.mission.eval("trigger.misc.getUserFlag('8702')") == 2)
e.run("SAVED_CONFIG['UH-1H'].units = 'imperial'"); e.frames(2)
cf = e.config_file() or ""
fl = L.LuaRuntime(); fl.execute(cf)
check("file: units per aircraft table (Mi-8MT metric, UH-1H and Mosquito imperial)",
      fl.eval("config['Mi-8MT'].units") == "metric" and fl.eval("config['UH-1H'].units") == "imperial"
      and fl.eval("config.Mosquito.units") == "imperial" and fl.eval("config.units") is None)
e2 = Env(r); e2.frames(1)
e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'Mi-8MT'"); e2.frames(3)
check("next session: Mi-8 still metric, flag 9702 = 2", e2.ev("SAVED_CONFIG and SAVED_CONFIG['Mi-8MT'].units or 'metric'") == "metric"
      and e2.mission.eval("trigger.misc.getUserFlag('9702')") == 2)
r3 = make_root()
e3 = Env(r3); e3.frames(1)
e3.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e3.frames(3)
check("first run: units = \"imperial\" for every aircraft in the new file",
      all(e3.ev(f"SAVED_CONFIG[{k!r}].units") == "imperial" for k in FLAGS) and e3.mission.eval("trigger.misc.getUserFlag('8702')") == 1)

print("== 6. Clips and the vol lookup")
SND = {"Common": os.path.join(MOD, "Common", "Sounds")}
for ac in FLAGS: SND[ac] = os.path.join(MOD, "Aircraft", ac, "Sounds")
VOLS = ("vol80", "vol60", "vol40", "vol20")
def have_all(d, n): return os.path.isfile(os.path.join(d, n)) and all(os.path.isfile(os.path.join(d, v, n)) for v in VOLS)
ref_m = [f"ref_{n}m_{s}.ogg" for n in (100, 300) for s in ("above", "below")]
check("Common: ref_100m / ref_300m above / below with vol copies (Huey, Mosquito)", all(have_all(SND["Common"], n) for n in ref_m))
check("Mi-8MT: its own ref_100m / ref_300m (Dmitry) with vol copies", all(have_all(SND["Mi-8MT"], n) for n in ref_m))
check("UH-1H and Mi-8MT: cp_20.ogg with vol copies", have_all(SND["UH-1H"], "cp_20.ogg") and have_all(SND["Mi-8MT"], "cp_20.ogg"))
for ac in ("UH-1H", "Mi-8MT", "OH-6A"):
    check(f"{ac}: w_kilograms.ogg with vol copies", have_all(SND[ac], "w_kilograms.ogg"))
check("OH-6A: cp_20.ogg with vol copies", have_all(SND["OH-6A"], "cp_20.ogg"))
oh6 = sorted(f for f in os.listdir(SND["OH-6A"]) if f.endswith(".ogg"))
check(f"OH-6A: every clip ({len(oh6)}) has vol80/60/40/20 copies", oh6 and all(have_all(SND["OH-6A"], n) for n in oh6))
common = sorted(f for f in os.listdir(SND["Common"]) if f.endswith(".ogg"))
check(f"every Common clip ({len(common)}) has vol80/60/40/20 copies", all(have_all(SND["Common"], n) for n in common))
shadow = [n for n in os.listdir(SND["Mi-8MT"]) if n in common]
check(f"every Mi-8MT clip with a Common name ({len(shadow)}) has its own vol copies (Dmitry wins)",
      shadow and all(have_all(SND["Mi-8MT"], n) for n in shadow))
# the real lookup with the real clips, volume 60
rr = tempfile.mkdtemp()
for d in ["Scripts/Hooks", "Config", "Logs"]: os.makedirs(rr + "/" + d)
tree.install(rr, None, real_sounds=True)
open(rr + "/Mods/Services/DCSCrew/Common/mist_4_5_127.lua", "w").write(MIST_STUB + "\nenv.info('Mist version 4.5.127 loaded.')\n")
ev_ = Env(rr); ev_.frames(1)
ev_.run("HANDLER.onMissionLoadEnd(); TYPE = 'Mi-8MT'"); ev_.frames(3)
ev_.run("SAVED_CONFIG.volume = 60")
def path_of(e, name):
    hits = [p for _, n, p in e.played() if n == name]
    return hits[-1] if hits else ""
def say(e, fn, name): e.run(f"{fn}('{name[:-4]}')"); e.frames(4); return path_of(e, name)
LOOKUP = [("Mi-8MT", "MI8CREW_VOICE", "atc_climb.ogg", "Common\\Sounds\\vol60\\"),
          ("Mi-8MT", "MI8CREW_VOICE", "ref_200_above.ogg", "Aircraft\\Mi-8MT\\Sounds\\vol60\\"),
          ("Mi-8MT", "MI8CREW_VOICE", "ref_100m_above.ogg", "Aircraft\\Mi-8MT\\Sounds\\vol60\\"),
          ("Mi-8MT", "MI8CREW_VOICE", "cp_20.ogg", "Aircraft\\Mi-8MT\\Sounds\\vol60\\"),
          ("UH-1H", "HUEYCREW_VOICE", "ref_300m_below.ogg", "Common\\Sounds\\vol60\\"),
          ("UH-1H", "HUEYCREW_VOICE", "atc_climb.ogg", "Aircraft\\UH-1H\\Sounds\\vol60\\"),
          ("UH-1H", "HUEYCREW_VOICE", "cp_20.ogg", "Aircraft\\UH-1H\\Sounds\\vol60\\"),
          ("OH-6A", "OH6CREW_VOICE", "ref_300m_below.ogg", "Common\\Sounds\\vol60\\"),
          ("OH-6A", "OH6CREW_VOICE", "atc_climb.ogg", "Common\\Sounds\\vol60\\"),
          ("OH-6A", "OH6CREW_VOICE", "cp_20.ogg", "Aircraft\\OH-6A\\Sounds\\vol60\\"),
          ("OH-6A", "OH6CREW_VOICE", "atc_vectors_pad.ogg", "Aircraft\\OH-6A\\Sounds\\vol60\\"),
          ("MosquitoFBMkVI", "MOSQUITOCREW_VOICE", "ref_100m_below.ogg", "Aircraft\\Mosquito\\Sounds\\vol60\\"),   # v1.45: George has his own set
          ("MosquitoFBMkVI", "MOSQUITOCREW_VOICE", "Turn Left for Track.ogg", "Sounds\\vol60\\")]
for t, fn, name, want in LOOKUP:
    ev_.run(f"TYPE = '{t}'"); ev_.frames(8)
    p = say(ev_, fn, name)
    check(f"{t} at 60 %: {name} from ...{want}", want + name in p)
    if want + name not in p: print("     got", p, ev_.logs("sound")[-3:])
done()
