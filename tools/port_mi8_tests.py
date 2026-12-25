#!/usr/bin/env python3
"""DCSCrew v1.08: derive test/mi8 from test/huey (offline tests only, not DCS).

Mechanical replacements (UH-1H -> Mi-8MT, flags 87xx -> 97xx, names, radio
labels); the hand-made fixes after the port are in FIXES below, so the tool
can be re-run and gives the same files. It never writes the files the radio
and crew-call developers own (mi8_radios_test.py, mi8_crewcalls_test.py,
mi8_crewcalls_harness.lua) and skips the Huey-only tests of those modules
(huey_radios_test.py, crewcalls_test.py, crewcalls_harness.lua).
Use: python3 tools/port_mi8_tests.py
"""
import os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "test", "huey"))
DST = os.path.normpath(os.path.join(HERE, "..", "test", "mi8"))
SKIP = {"huey_radios_test.py", "crewcalls_test.py", "crewcalls_harness.lua", "__pycache__"}
OWNED = {"mi8_radios_test.py", "mi8_crewcalls_test.py", "mi8_crewcalls_harness.lua"}

# plain replacements, in order
REPL = [
    ("pedal please, Boss", "pedal"),          # v1.13: the Mi-8 copilot keeps "Right pedal" / "Left pedal"
    ("Huey_CopilotAI", "Mi8_CopilotAI"),
    ("HueyRadios.lua", "Mi8Radios.lua"),
    ("HueyMagVar", "Mi8MagVar"),
    ("HUEY_COPILOT_LOADED", "MI8_COPILOT_LOADED"),
    ("HUEYCREW_DF", "MI8CREW_DF"),
    ("HUEYCREW_VOICE", "MI8CREW_VOICE"),
    ("HueyCrew_DF_", "Mi8Crew_DF_"),
    ("HueyCrewText", "Mi8CrewText"),
    ("onlyInHuey", "onlyInMi8"),
    ("(Huey)", "(Mi-8)"),
    ("HueyCrew mod", "DCSCrew mod"),
    ("HueyCrew window", "DCSCrew window"),
    ('"UH-1H"', '"Mi-8MT"'),
    ("'UH-1H'", "'Mi-8MT'"),
    ("/UH-1H/", "/Mi-8MT/"),
    ("\\\\UH-1H\\\\", "\\\\Mi-8MT\\\\"),
    ("UH-1H", "Mi-8MT"),
    ("VHF AM to ATC", "VHF ATC (R-863)"),
    ("UHF to ATC", "UHF ATC (R-863)"),
    ("VHF FM to ATC", "FM ATC (R-828)"),
    ("VHF AM", "R-863"),
    ("VHF FM", "R-828"),
]
# copilot version (Huey_CopilotAI v0.14 -> Mi8_CopilotAI v0.08)
VER = [("v0.14 loaded", "v0.08 loaded"), ('"0.14"', '"0.08"'), ("loaded once, v0.14", "loaded once, v0.08"),
       ("Copilot v0.14", "Copilot v0.08")]
# flag numbers: 87xx -> 97xx, 9531 -> 10531 (end of the text-data block)
FLAG_RE = re.compile(r"(?<![0-9.])(87[0-9]{2}|9531)(?![0-9])")   # not 9000 / 9260 (distances in the tests)


def flag(m):
    return str(int(m.group(1)) + 1000)


def port(text):
    for a, b in REPL + VER:
        text = text.replace(a, b)
    text = text.replace('"MagVar: ', '"Mi8MagVar hook: ')   # the Mi-8 profile's MagVar log lines
    return FLAG_RE.sub(flag, text)


def main():
    os.makedirs(DST, exist_ok=True)
    out = []
    for f in sorted(os.listdir(SRC)):
        if f in SKIP:
            continue
        s, d = os.path.join(SRC, f), os.path.join(DST, f)
        if os.path.basename(d) in OWNED:
            continue
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True); out.append(f + "/"); continue
        if not f.endswith((".py", ".lua")):
            shutil.copy(s, d); out.append(f); continue
        text = port(open(s, encoding="utf-8").read())
        for name, a, b in FIXES:
            if name == f:
                if a not in text:
                    raise SystemExit(f"fix not applicable in {f}: {a[:60]!r}")
                text = text.replace(a, b)
        open(d, "w", encoding="utf-8").write(text); out.append(f)
    print("test/mi8:", ", ".join(out))


# (file, old, new): hand fixes after the mechanical port
FIXES = [
    # NAMES.UHF = "R-863 UHF" (the R-863 on a UHF frequency)
    ("copilot_features_test.py", """"CV Essex is on 127.5 MHz AM - not a UHF frequency, use R-863" in x""",
     """"CV Essex is on 127.5 MHz AM - not a R-863 UHF frequency, use R-863" in x"""),
    # fuel low at FUEL_LOW_LB 700 (ASSUMED) instead of 300; the test tank stays 631 kg (1391 lb)
    ("copilot_features_test.py", "#   4. fuel in lb (low warning below 300 lb;", "#   4. fuel in lb (low warning below 700 lb, Mi-8;"),
    ("copilot_features_test.py", """mission.execute("FUEL = 0.5"); clear(); click(st, "Fuel State"); hook.execute("frames(6)")""",
     """mission.execute("FUEL = 0.54"); clear(); click(st, "Fuel State"); hook.execute("frames(6)")"""),
    ("copilot_features_test.py", """check("696 lb -> 700: 'fuel seven hundred pounds' (no thousand, no 'and')", i >= 0 and said[i:i + 4] == ["w_fuel.ogg", "d_7.ogg", "n_hundred.ogg", "w_pounds.ogg"])""",
     """check("751 lb -> 750: 'fuel seven hundred and fifty pounds' (no thousand)", i >= 0 and said[i:i + 6] == ["w_fuel.ogg", "d_7.ogg", "n_hundred.ogg", "w_and.ogg", "n_50.ogg", "w_pounds.ogg"])"""),
    ("copilot_features_test.py", """mission.execute("FUEL = 0.25")      # 348 lb: not yet low (the main loop runs every 12 s)""",
     """mission.execute("FUEL = 0.52")      # 723 lb: not yet low (the main loop runs every 12 s)"""),
    ("copilot_features_test.py", """check("348 lb: no low warning (limit 300 lb)",""", """check("723 lb: no low warning (limit 700 lb)","""),
    ("copilot_features_test.py", """mission.execute("FUEL = 0.2")       # 278 lb""", """mission.execute("FUEL = 0.48")      # 668 lb"""),
    ("copilot_features_test.py", """check("278 lb: 'Copilot Fuel: LOW - 278 lb' once, fuel_low.ogg", low == ["Copilot Fuel: LOW - 278 lb"]""",
     """check("668 lb: 'Copilot Fuel: LOW - 668 lb' once, fuel_low.ogg", low == ["Copilot Fuel: LOW - 668 lb"]"""),
    # Mi-8 Radio menu: Enter R-863 / R-828 / ARK-9 / ARK-UD; Transmit on R-863 / R-828
    ("copilot_features_test.py", """for set_, label in [("VHF", "R-863"), ("UHF", "UHF"), ("FM", "R-828"), ("VOR", "VOR/LOC"), ("ADF", "ADF")]:""",
     """for set_, label in [("VHF", "R-863"), ("FM", "R-828"), ("HF", "Jadro"), ("ADF", "ARK-9"), ("ARKUD", "ARK-UD")]:"""),
    ("copilot_features_test.py", """type the ADF frequency in the DCSCrew window""", """type the ARK-UD frequency in the DCSCrew window"""),
    ("copilot_features_test.py", """check("Say frequencies -> 'read|ALL' -> all five sets read out", r == ["read|ALL"] and said and
      said[0] == "Copilot: R-863 134.000 MHz, UHF off / unreadable, R-828 off / unreadable, VOR/LOC off / unreadable, ADF 350 kHz")""",
     """check("Say frequencies -> 'read|ALL' -> all five sets read out", r == ["read|ALL"] and said and
      said[0] == "Copilot: R-863 134.000 MHz, R-828 off / unreadable, Jadro off / unreadable, ARK-9 350 kHz, ARK-UD off / unreadable")"""),
    ("copilot_features_test.py", """for set_, label in [("VHF", "R-863"), ("UHF", "UHF"), ("FM", "R-828")]:
    r = radio_req("Transmit on", label)""", """for set_, label in [("VHF", "R-863"), ("FM", "R-828"), ("HF", "Jadro")]:
    r = radio_req("Transmit on", label)"""),
    # one R-863 for VHF and UHF: after VHF, UHF, FM the R-863 is on the UHF frequency -> bits 2 + 4
    ("copilot_features_test.py", """check("all three on Kutaisi -> 9718 = 227",""", """check("R-863 (last tuned to UHF) + R-828 on Kutaisi -> 9718 = 226","""),
    ("copilot_features_test.py", """mission.eval("trigger.misc.getUserFlag('9718')") == 227)""", """mission.eval("trigger.misc.getUserFlag('9718')") == 226)"""),
    ("vectors_test.py", """check("UHF too -> 9718 = 223", mission.eval("trigger.misc.getUserFlag('9718')") == 223)""",
     """check("R-863 retuned to the UHF frequency (one set) -> 9718 = 222", mission.eval("trigger.misc.getUserFlag('9718')") == 222)"""),
    ("vectors_test.py", "Nearest > Tune Radios sets R-863, UHF or R-828 to it", "Nearest > Tune Radios sets the R-863 or R-828 to it"),
    # radio stand-in with the Mi-8 sets (Mi8Radios.lua SETS): R-863 (VHF, "UHF" = the same set on a UHF
    # frequency), R-828 (FM), Jadro (HF), ARK-9 (ADF), ARK-UD (ARKUD); tunedTo bit 1 = R-863 on the VHF, 2 = R-863 on the UHF frequency, 4 = R-828
    ("radio_stub.py", """local M = { SETS = { "VHF", "UHF", "FM", "VOR", "ADF" }, status = "stub radios", FREQ = {}, TX = nil }""",
     """local M = { SETS = { "VHF", "FM", "HF", "ADF", "ARKUD" }, status = "stub radios", FREQ = {}, TX = nil }"""),
    ("radio_stub.py", """  function M.read(set) return M.FREQ[set] end""",
     """  local function put(set, hz) M.FREQ[set] = hz; if set == "VHF" or set == "UHF" then M.FREQ.VHF, M.FREQ.UHF = hz, hz end end
  function M.read(set) return M.FREQ[set == "UHF" and "VHF" or set] end"""),
    ("radio_stub.py", """tostring(label)); M.FREQ[set] = hz""", """tostring(label)); put(set, hz)"""),
    ("radio_stub.py", """if a and a[set] then M.FREQ[set] = a[set];""", """if a and a[set] then put(set, a[set]);"""),
    ("radio_stub.py", """    if a.UHF and M.FREQ.UHF == a.UHF then b = b + 2 end""", """    if a.UHF and M.FREQ.VHF == a.UHF then b = b + 2 end"""),
    ("radio_stub.py", "(huey_radios_test.py, owned", "(mi8_radios_test.py, owned"),
    # Mi-8 Radio menu (CREW_TEXT.RADIO.ENTER / TX)
    ("beacon_test.py", """check("Radio menu: Enter R-863/UHF/R-828/VOR/LOC/ADF, ADF to DF beacon, Say frequencies, Transmit on",
      ritems == ["Enter R-863", "Enter UHF", "Enter R-828", "Enter VOR/LOC",
                 "Enter ADF", "ADF to DF Mark", "Say frequencies", "Transmit on"])""",
     """check("Radio menu: Enter R-863/R-828/Jadro/ARK-9/ARK-UD, ADF to DF beacon, Say frequencies, Transmit on",
      ritems == ["Enter R-863", "Enter R-828", "Enter Jadro", "Enter ARK-9", "Enter ARK-UD", "ADF to DF Mark", "Say frequencies", "Transmit on"])"""),
    # radio stand-in: the Mi-8 folder has no Radio\ folder until Mi8Radios.lua exists
    ("radio_stub.py", 'def install_radio_stub(root):\n',
     'def install_radio_stub(root):\n    os.makedirs(root + "/Mods/Services/DCSCrew/Aircraft/Mi-8MT/Radio", exist_ok=True)\n'),
    # version flag: major*100 + minor of Copilot v0.07
    ("crew_load_test.py", 'F["9726"] == 14)', 'F["9726"] == 8)'),
    ("crew_load_test.py", "no 'older Copilot' note for v0.14", "no 'older Copilot' note for v0.08"),
    ("crew_load_test.py", "log/window: v0.14 already loaded", "log/window: v0.08 already loaded"),
    # flag map: the Mi-8 block is 9701-10531
    ("crew_load_test.py", "# flag map: nothing may sit inside the text block 9732-8531",
     "# flag map: nothing may sit inside the text block 9732-10531"),
    ("crew_load_test.py", r"""re.findall(r'"(87\d\d|9[0-5]\d\d)"',""", r"""re.findall(r'"(97\d\d|10[0-5]\d\d)"',"""),
    ("crew_load_test.py", r"""check("flags in the HueyCrew range (MosquitoCrew + 1000), none left at 77xx", used and min(used) >= 9700
      and not re.search(r'"77\d\d"',""",
     r"""check("flags in the Mi-8 range (UH-1H + 1000), none left at 77xx/87xx", used and min(used) >= 9700
      and not re.search(r'"[78]7\d\d"',"""),
    # flag 9727 is the outside air temperature now (the Huey's 8727 was the old drop cue)
    ("crew_load_test.py", 'print("== 12. Drop cue removed: flag 9727 is not read")',
     'print("== 12. Drop cue removed: flag 9727 (now the OAT for the hover call) plays nothing")'),
    ("crew_load_test.py", """check("no drop cue played, flag left alone", not any(p.name in ("drop_now_short.ogg", "prepare_to_drop.ogg") for p in hook.eval("PLAYED").values())
      and mission.eval("FLAGS['9727']") != 0)""",
     """check("no drop cue played", not any(p.name in ("drop_now_short.ogg", "prepare_to_drop.ogg") for p in hook.eval("PLAYED").values()))"""),
    # the VD-10K: two pointers in metres (args 20 = 0-1000 m, 19 = 0-10000 m; scale ASSUMED, see profile.lua)
    ("refalt_test.py", """  if n == 180 then return (ft() % 1000) / 1000 elseif n == 179 then return (ft() % 10000) / 10000
  elseif n == 178 then return (ft() % 100000) / 100000 end return 0 end } end end\"\"\")   # v1.07: pilot AAU-7/A; 68/69/70 read 0""",
     """  local m = ft() * 0.3048
  if n == 20 then return (m % 1000) / 1000 elseif n == 19 then return (m % 10000) / 10000 end
  return 0 end } end end\"\"\")   # v1.08: VD-10K pointers in metres, args 20/19 (scale ASSUMED)"""),
    ("refalt_test.py", 'check("v1.07: altimeter read from args 180/179/178 (no fallback to true alt)"',
     'check("v1.08: altimeter read from the VD-10K args 20/19 in metres (no fallback to true alt)"'),
    ("refalt_test.py", """check("9717 = 2 (in the air), never the old bomb-run 1", m.eval("trigger.misc.getUserFlag('9717')") == 2)
""", """check("9717 = 2 (in the air), never the old bomb-run 1", m.eval("trigger.misc.getUserFlag('9717')") == 2)
# v0.02 (Mi-8): flag 9727 = round((OAT C + 100) * 10); test air at 3048 m: 288.15 - 0.0065 * 3048 K = -4.81 C -> 952
print("    flag 9727:", m.eval("trigger.misc.getUserFlag('9727')"))
check("v0.02: flag 9727 = OAT at the aircraft, (C + 100) * 10 (-4.8 C -> 952)", m.eval("trigger.misc.getUserFlag('9727')") == 952)
m.execute("atmosphere.getTemperatureAndPressure = nil; runUntil(40)")
check("v0.02: no atmosphere -> flag 9727 = 0 (not known)", m.eval("trigger.misc.getUserFlag('9727')") == 0)

print("== 9. v1.08 RefAlt metric mode (VD-10K, two pointers in metres)")
mm = L.LuaRuntime(unpack_returned_tuples=True)
mm.globals().MODULE = MODULE
mm.execute(r\'\'\'
ALTM = 0
local function ctx(args) return { log = function() end, config = {}, saveConfig = function() end, now = function() return 0 end,
  altArgs = args, argument = function(n) if n == 20 then return (ALTM % 1000) / 1000 elseif n == 19 then return (ALTM % 10000) / 10000
  elseif n == 68 then return 0.5 elseif n == 69 then return 0.15 elseif n == 70 then return 0.015 end end,
  trueAltFt = function() return ALTM / 0.3048 end, voice = function() end, outText = function() end } end
MM = dofile(MODULE)(ctx({ 20, 19, metres = true }))
M3 = dofile(MODULE)(ctx(nil))
\'\'\')
def dm(f, c): return mm.eval(f"select(2, MM.decodeMetric({f}, {c}))")
check("decodeMetric: 0 m, 457 m, 1500 m, 4999 m", abs(dm(0, 0)) < 1e-6 and abs(dm(0.457, 0.0457) - 457) < 1e-6
      and abs(dm(0.5, 0.15) - 1500) < 1e-6 and abs(dm(0.999, 0.4999) - 999 - 4000) < 1e-6)
check("decodeMetric: coarse pointer read near the next 1000 m (999 m with coarse 0.1001) -> 999 m", abs(dm(0.999, 0.1001) - 999) < 1e-6)
check("decodeMetric: below sea level (-50 m: fine 0.95, coarse 0.995) -> -50 m", abs(dm(0.95, 0.995) + 50) < 1e-6)
check("decodeMetric returns feet first (1500 m = 4921 ft)", abs(mm.eval("(MM.decodeMetric(0.5, 0.15))") - 1500 / 0.3048) < 1e-6)
mm.execute("ALTM = 1500")
check("metric module: altitude() from the altimeter, 4921 ft", abs(mm.eval("(MM.altitude())") - 1500 / 0.3048) < 0.01 and mm.eval("MM.source") == "altimeter")
check("three-pointer default unchanged: args 68/69/70 = 0.5/0.15/0.015 -> 1500 ft", mm.eval("M3.ARGS.metres") is None
      and abs(mm.eval("M3.decode({0.5, 0.15, 0.015})") - 1500) < 1e-6 and mm.eval("#M3.ARGS") == 3)
"""),
    # v1.23: the Mi-8 speaks the vectors QFE in mmHg always (its altimeters set in mmHg)
    ("vectors_test.py", "QFE_ALWAYS_MM = False     # v1.23", "QFE_ALWAYS_MM = True      # v1.23"),
]

if __name__ == "__main__":
    main()
