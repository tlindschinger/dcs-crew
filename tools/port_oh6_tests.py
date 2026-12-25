#!/usr/bin/env python3
"""DCSCrew 1.10: derive test/oh6 from test/huey (offline tests only, not DCS).
Made from tools/port_mi8_tests.py.

Mechanical replacements (UH-1H -> OH-6A, flags 87xx -> 107xx, 9531 -> 11531,
names, radio labels); the hand-made fixes after the port are in FIXES below, so the tool
can be re-run and gives the same files. It never writes the files the radio
and crew-call developers own (oh6_radios_test.py, oh6_crewcalls_test.py,
oh6_crewcalls_harness.lua) and skips the Huey-only tests of those modules
(huey_radios_test.py, crewcalls_test.py, crewcalls_harness.lua).
Use: python3 tools/port_oh6_tests.py
"""
import os, re, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.normpath(os.path.join(HERE, "..", "test", "huey"))
DST = os.path.normpath(os.path.join(HERE, "..", "test", "oh6"))
SKIP = {"huey_radios_test.py", "crewcalls_test.py", "crewcalls_harness.lua", "__pycache__"}
OWNED = {"oh6_radios_test.py", "oh6_crewcalls_test.py", "oh6_crewcalls_harness.lua"}

# plain replacements, in order
REPL = [
    ("Huey_CopilotAI", "OH6_CopilotAI"),
    ("HueyRadios.lua", "OH6Radios.lua"),
    ("HueyMagVar", "OH6MagVar"),
    ("HUEY_COPILOT_LOADED", "OH6_COPILOT_LOADED"),
    ("HUEYCREW_DF", "OH6CREW_DF"),
    ("HUEYCREW_VOICE", "OH6CREW_VOICE"),
    ("HueyCrew_DF_", "OH6Crew_DF_"),
    ("onlyInHuey", "onlyInOH6"),
    ("(Huey)", "(OH-6)"),
    ("HueyCrew mod", "DCSCrew mod"),
    ("HueyCrew window", "DCSCrew window"),
    ('"UH-1H"', '"OH-6A"'),
    ("'UH-1H'", "'OH-6A'"),
    ("/UH-1H/", "/OH-6A/"),
    ("\\\\UH-1H\\\\", "\\\\OH-6A\\\\"),
    ("UH-1H", "OH-6A"),
    ("VHF FM to ATC", "FM to ATC"),
    ("VHF FM", "FM"),
]
# copilot version (Huey_CopilotAI v0.14 -> OH6_CopilotAI v0.10)
VER = [("v0.14 loaded", "v0.10 loaded"), ('"0.14"', '"0.10"'), ("loaded once, v0.14", "loaded once, v0.10"),
       ("Copilot v0.14", "Copilot v0.10")]
# flag numbers: 87xx -> 107xx, 9531 -> 11531 (end of the text-data block)
FLAG_RE = re.compile(r"(?<![0-9.])(87[0-9]{2}|9531)(?![0-9])")   # not 9000 / 9260 (distances in the tests)


def flag(m):
    return str(int(m.group(1)) + 2000)


def port(text):
    for a, b in REPL + VER:
        text = text.replace(a, b)
    text = text.replace('"MagVar: ', '"OH6MagVar hook: ')   # the OH-6 profile's MagVar log lines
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
    print("test/oh6:", ", ".join(out))


# (file, old, new): hand fixes after the mechanical port
FIXES = [
    # v1.13: OH-6A slip-ball threshold 0.12 (profile ballThreshold, hook fallback, mission BALL_THRESH)
    ("slipball_test.py", """configDefaults ballThreshold 0.25\",""", """configDefaults ballThreshold 0.12\","""),
    ("slipball_test.py", "P.configDefaults.ballThreshold == 0.25)", "P.configDefaults.ballThreshold == 0.12)"),
    ("slipball_test.py", "def want(raw, sign, thr=0.25):", "def want(raw, sign, thr=0.12):"),
    ("slipball_test.py", """BALL_THRESH = 0.25\", \"BALL_THRESH = 0.25,\" in""", """BALL_THRESH = 0.12\", \"BALL_THRESH = 0.12,\" in"""),
    # fuel low at FUEL_LOW_LB 80 (ASSUMED, 20 % of the 400 lb tank) instead of 300; the test tank stays 631 kg (1391 lb)
    ("copilot_features_test.py", "#   4. fuel in lb (low warning below 300 lb;", "#   4. fuel in lb (low warning below 80 lb, OH-6;"),
    ("copilot_features_test.py", """mission.execute("FUEL = 0.25")      # 348 lb: not yet low (the main loop runs every 12 s)""",
     """mission.execute("FUEL = 0.065")     # 90 lb: not yet low (the main loop runs every 12 s)"""),
    ("copilot_features_test.py", """check("348 lb: no low warning (limit 300 lb)",""", """check("90 lb: no low warning (limit 80 lb)","""),
    ("copilot_features_test.py", """mission.execute("FUEL = 0.2")       # 278 lb""", """mission.execute("FUEL = 0.04")      # 56 lb"""),
    ("copilot_features_test.py", """check("278 lb: 'Copilot Fuel: LOW - 278 lb' once, fuel_low.ogg", low == ["Copilot Fuel: LOW - 278 lb"]""",
     """check("56 lb: 'Copilot Fuel: LOW - 56 lb' once, fuel_low.ogg", low == ["Copilot Fuel: LOW - 56 lb"]"""),
    # OH-6 Radio menu (CREW_TEXT.RADIO.ENTER / TX): Enter UHF / FM / ADF; Transmit on UHF / FM
    ("copilot_features_test.py", """for set_, label in [("VHF", "VHF AM"), ("UHF", "UHF"), ("FM", "FM"), ("VOR", "VOR/LOC"), ("ADF", "ADF")]:""",
     """for set_, label in [("UHF", "UHF"), ("FM", "FM"), ("ADF", "ADF")]:"""),
    ("copilot_features_test.py", """hook.execute("RADIO_STUB.FREQ.VHF = 134000000; RADIO_STUB.FREQ.ADF = 350000")
r = radio_req("Say frequencies")
said = [x for x in msgs(mission) if x.startswith("Copilot: VHF AM")]""",
     """hook.execute("RADIO_STUB.FREQ.UHF = 251000000; RADIO_STUB.FREQ.ADF = 350000")
r = radio_req("Say frequencies")
said = [x for x in msgs(mission) if x.startswith("Copilot: UHF")]"""),
    ("copilot_features_test.py", """check("Say frequencies -> 'read|ALL' -> all five sets read out", r == ["read|ALL"] and said and
      said[0] == "Copilot: VHF AM 134.000 MHz, UHF off / unreadable, FM off / unreadable, VOR/LOC off / unreadable, ADF 350 kHz")""",
     """check("Say frequencies -> 'read|ALL' -> all three sets read out", r == ["read|ALL"] and said and
      said[0] == "Copilot: UHF 251.000 MHz, FM off / unreadable, ADF 350 kHz")"""),
    ("copilot_features_test.py", """for set_, label in [("VHF", "VHF AM"), ("UHF", "UHF"), ("FM", "FM")]:
    r = radio_req("Transmit on", label)""", """for set_, label in [("UHF", "UHF"), ("FM", "FM")]:
    r = radio_req("Transmit on", label)"""),
    # Nearest > Tune Radios: UHF / FM to ATC (no VHF AM set) -> bits 2 + 4
    ("copilot_features_test.py", """for set_, item in [("VHF", "VHF AM to ATC"), ("UHF", "UHF to ATC"), ("FM", "FM to ATC")]:""",
     """for set_, item in [("UHF", "UHF to ATC"), ("FM", "FM to ATC")]:"""),
    ("copilot_features_test.py", """check("all three on Kutaisi -> 10718 = 227", mission.eval("trigger.misc.getUserFlag('10718')") == 227)""",
     """check("UHF + FM on Kutaisi -> 10718 = 226", mission.eval("trigger.misc.getUserFlag('10718')") == 226)"""),
    # the test ship works on UHF 251.0 MHz AM here (the OH-6 has no VHF AM set)
    ("copilot_features_test.py", """units = { { name = 'CV Essex', unitId = 40, frequency = 127500000, modulation = 0 } }""",
     """units = { { name = 'CV Essex', unitId = 40, frequency = 251000000, modulation = 0 } }"""),
    ("copilot_features_test.py", r"""check("ship: [ship], bearing ~090, 5.0 NM, mission frequency 127.5 MHz AM",
      e is not None and re.match(r"CV Essex \[ship\] \((0[89]\d|1[01]\d)[MT] 5\.0 NM, 127\.5 MHz AM\)$", e))""",
     r"""check("ship: [ship], bearing ~090, 5.0 NM, mission frequency 251 MHz AM",
      e is not None and re.match(r"CV Essex \[ship\] \((0[89]\d|1[01]\d)[MT] 5\.0 NM, 251(\.0)? MHz AM\)$", e))"""),
    ("copilot_features_test.py", """mission.eval("CT.RADIO.divert.freq.hz") == 127500000)""", """mission.eval("CT.RADIO.divert.freq.hz") == 251000000)"""),
    ("copilot_features_test.py", """click(tr, "VHF AM to ATC"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
print("    VHF AM to ATC (ship):", reqs, [x for x in msgs(mission) if "CV Essex" in x][:2])
check("ship VHF AM to ATC -> 'tune|VHF|127500000|CV Essex' (mission frequency, not the map's list)", reqs == ["tune|VHF|127500000|CV Essex"]
      and freq(hook, "VHF") == 127500000)
hook.execute("RADIO_CALLS = {}; LOG = {}"); clear()
click(tr, "UHF to ATC"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
check("ship UHF to ATC: no request, 'not a UHF frequency, use VHF AM'", reqs == []
      and any("CV Essex is on 127.5 MHz AM - not a UHF frequency, use VHF AM" in x for x in msgs(mission)))""",
     """click(tr, "UHF to ATC"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
print("    UHF to ATC (ship):", reqs, [x for x in msgs(mission) if "CV Essex" in x][:2])
check("ship UHF to ATC -> 'tune|UHF|251000000|CV Essex' (mission frequency, not the map's list)", reqs == ["tune|UHF|251000000|CV Essex"]
      and freq(hook, "UHF") == 251000000)
hook.execute("RADIO_CALLS = {}; LOG = {}"); clear()
click(tr, "FM to ATC"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
print("    FM to ATC (ship):", reqs, [x for x in msgs(mission) if "CV Essex" in x][:2])
check("ship FM to ATC: no request, 'not a FM frequency, use UHF'", reqs == []
      and any("CV Essex is on " in x and " - not a FM frequency, use UHF" in x for x in msgs(mission)))"""),
    ("copilot_features_test.py", """check("ship vectors: radio checked against the mission frequency (10719 = 10127500, VHF AM on it -> status 1), vectors on",
      mission.eval("trigger.misc.getUserFlag('10719')") == 10127500 and mission.eval("trigger.misc.getUserFlag('10718')") == 101275001""",
     """check("ship vectors: radio checked against the mission frequency (10719 = 10251000, UHF on it -> status 2), vectors on",
      mission.eval("trigger.misc.getUserFlag('10719')") == 10251000 and mission.eval("trigger.misc.getUserFlag('10718')") == 102510002"""),
    ("copilot_features_test.py", """hook.execute("RADIO_STUB.FREQ['VHF'] = 118450000"); hook.execute("frames(3)")""",
     """hook.execute("RADIO_STUB.FREQ['UHF'] = 243000000"); hook.execute("frames(3)")"""),
    ("copilot_features_test.py", """check("ship vectors, VHF AM on Manston's 118.45 instead: 'no radio on CV Essex's ATC frequency', vectors off",""",
     """check("ship vectors, UHF on guard 243.0 instead: 'no radio on CV Essex's ATC frequency', vectors off","""),
    ("copilot_features_test.py", """hook.execute("RADIO_STUB.FREQ['VHF'] = 127500000"); hook.execute("frames(3)")""",
     """hook.execute("RADIO_STUB.FREQ['UHF'] = 251000000"); hook.execute("frames(3)")"""),
    ("copilot_features_test.py", """click(tr, "VHF AM to ATC"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
check("FARP without a mission frequency -> map list request 'af|VHF|42|Neutral FARP' (as v0.02)", reqs == ["af|VHF|42|Neutral FARP"])""",
     """click(tr, "UHF to ATC"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
check("FARP without a mission frequency -> map list request 'af|UHF|42|Neutral FARP' (as v0.02)", reqs == ["af|UHF|42|Neutral FARP"])"""),
    # radio stand-in with the OH-6 sets (OH6Radios.lua SETS): UHF (AN/ARC-51), FM (AN/ARC-54), ADF (AN/ARC-83);
    # tunedTo bit 2 = UHF, 4 = FM (no VHF AM set: an airfield with only a VHF frequency -> 9)
    ("radio_stub.py", """local M = { SETS = { "VHF", "UHF", "FM", "VOR", "ADF" }, status = "stub radios", FREQ = {}, TX = nil }""",
     """local M = { SETS = { "UHF", "FM", "ADF" }, status = "stub radios", FREQ = {}, TX = nil }"""),
    ("radio_stub.py", """    if not a or not (a.VHF or a.UHF or a.FM) then return 9 end
    local b = 0
    if a.VHF and M.FREQ.VHF == a.VHF then b = b + 1 end
""", """    if not a or not (a.UHF or a.FM) then return 9 end
    local b = 0
"""),
    ("radio_stub.py", "(huey_radios_test.py, owned", "(oh6_radios_test.py, owned"),
    ("radio_stub.py", "# RADIO_AF[id] = {VHF = Hz, UHF = Hz, FM = Hz}:", "# RADIO_AF[id] = {VHF = Hz, UHF = Hz, FM = Hz} (VHF unused by the OH-6):"),
    # radio stand-in: the OH-6 folder has no Radio\ folder until OH6Radios.lua exists
    ("radio_stub.py", 'def install_radio_stub(root):\n',
     'def install_radio_stub(root):\n    os.makedirs(root + "/Mods/Services/DCSCrew/Aircraft/OH-6A/Radio", exist_ok=True)\n'),
    # OH-6 Radio menu and Nearest > Tune Radios
    ("beacon_test.py", """check("Radio menu: Enter VHF AM/UHF/FM/VOR/LOC/ADF, ADF to DF beacon, Say frequencies, Transmit on",
      ritems == ["Enter VHF AM", "Enter UHF", "Enter FM", "Enter VOR/LOC",
                 "Enter ADF", "ADF to DF Mark", "Say frequencies", "Transmit on"])""",
     """check("Radio menu: Enter UHF/FM/ADF, ADF to DF beacon, Say frequencies, Transmit on",
      ritems == ["Enter UHF", "Enter FM", "Enter ADF", "ADF to DF Mark", "Say frequencies", "Transmit on"])"""),
    ("beacon_test.py", """check("Nearest > Tune Radios: VHF AM / UHF / FM to ATC Freq, ADF to DF Beacon",
      [c.name for c in mission.eval(f"children({dtune})").values()] == ["VHF AM to ATC", "UHF to ATC", "FM to ATC", "ADF to Beacon"])""",
     """check("Nearest > Tune Radios: UHF / FM to ATC Freq, ADF to DF Beacon",
      [c.name for c in mission.eval(f"children({dtune})").values()] == ["UHF to ATC", "FM to ATC", "ADF to Beacon"])"""),
    ("beacon_test.py", """for name, set_, want in [("VHF AM to ATC", "VHF", 134000000), ("UHF to ATC", "UHF", 263000000), ("FM to ATC", "FM", 41300000)]:""",
     """for name, set_, want in [("UHF to ATC", "UHF", 263000000), ("FM to ATC", "FM", 41300000)]:"""),
    # vectors: the radio check with UHF (bit 2) and FM (bit 4) only
    ("vectors_test.py", "# from radio_stub.py: VHF AM / UHF / FM, flag 10718 bits 1 / 2 / 4)", "# from radio_stub.py: UHF / FM, flag 10718 bits 2 / 4)"),
    ("vectors_test.py", "Nearest > Tune Radios sets VHF AM, UHF or FM to it", "Nearest > Tune Radios sets UHF or FM to it"),
    ("vectors_test.py", """mission.execute(f"find({tune}, 'VHF AM to ATC').cmd()"); hook.execute("frames(12)")
print("    radio calls:", radio_calls(hook), "; 10718 =", mission.eval("trigger.misc.getUserFlag('10718')"))
check("Tune Radios > VHF AM to ATC Freq -> radio.tuneAirfield('VHF', 22, 'Kutaisi')", "af|VHF|22|Kutaisi" in radio_calls(hook))
check("VHF AM on Kutaisi -> 10718 = 221", mission.eval("trigger.misc.getUserFlag('10718')") == 221)
check("hook logged the status", any("vectors: airfield 22 radio status 1" in l for l in hook.eval("LOG").values()))
mission.execute(f"find({tune}, 'UHF to ATC').cmd()"); hook.execute("frames(12)")
check("UHF too -> 10718 = 223", mission.eval("trigger.misc.getUserFlag('10718')") == 223)
hook.execute("RADIO_STUB.FREQ.VHF = 121500000; RADIO_STUB.FREQ.UHF = 243000000"); mission.execute(f"find({tune}, 'FM to ATC').cmd()"); hook.execute("frames(12)")""",
     """mission.execute(f"find({tune}, 'UHF to ATC').cmd()"); hook.execute("frames(12)")
print("    radio calls:", radio_calls(hook), "; 10718 =", mission.eval("trigger.misc.getUserFlag('10718')"))
check("Tune Radios > UHF to ATC Freq -> radio.tuneAirfield('UHF', 22, 'Kutaisi')", "af|UHF|22|Kutaisi" in radio_calls(hook))
check("UHF on Kutaisi -> 10718 = 222", mission.eval("trigger.misc.getUserFlag('10718')") == 222)
check("hook logged the status", any("vectors: airfield 22 radio status 2" in l for l in hook.eval("LOG").values()))
mission.execute(f"find({tune}, 'FM to ATC').cmd()"); hook.execute("frames(12)")
check("FM too -> 10718 = 226", mission.eval("trigger.misc.getUserFlag('10718')") == 226)
hook.execute("RADIO_STUB.FREQ.UHF = 243000000"); mission.execute(f"find({tune}, 'FM to ATC').cmd()"); hook.execute("frames(12)")"""),
    ("vectors_test.py", """mission.execute("CT.RADIO.divert.id = 22"); hook.execute("RADIO_STUB.FREQ.VHF = 134000000; frames(2.5)")
check("back on Kutaisi, VHF AM on it -> 221", mission.eval("trigger.misc.getUserFlag('10718')") == 221)""",
     """mission.execute("CT.RADIO.divert.id = 22"); hook.execute("RADIO_STUB.FREQ.UHF = 263000000; frames(2.5)")
check("back on Kutaisi, UHF on it -> 222", mission.eval("trigger.misc.getUserFlag('10718')") == 222)"""),
    # version flag: major*100 + minor of Copilot v0.09
    ("crew_load_test.py", 'F["10726"] == 14)', 'F["10726"] == 10)'),
    ("crew_load_test.py", "no 'older Copilot' note for v0.14", "no 'older Copilot' note for v0.10"),
    ("crew_load_test.py", "log/window: v0.14 already loaded", "log/window: v0.10 already loaded"),
    # flag map: the OH-6 block is 10701-11531
    ("crew_load_test.py", "# flag map: nothing may sit inside the text block 10732-8531",
     "# flag map: nothing may sit inside the text block 10732-11531"),
    ("crew_load_test.py", r"""re.findall(r'"(87\d\d|9[0-5]\d\d)"',""", r"""re.findall(r'"(10[7-9]\d\d|11[0-5]\d\d)"',"""),
    ("crew_load_test.py", r"""check("flags in the HueyCrew range (MosquitoCrew + 1000), none left at 77xx", used and min(used) >= 10700
      and not re.search(r'"77\d\d"',""",
     r"""check("flags in the OH-6 range (UH-1H + 2000), none left at 77xx/87xx/97xx", used and min(used) >= 10700
      and not re.search(r'"[789]7\d\d"',"""),
    # the pilot's counter-pointer altimeter: pointer arg 304 (0-1 per 1000 ft), drums 325 / 326 read as
    # pointers of 10,000 / 100,000 ft (scale ASSUMED, see profile.lua)
    ("refalt_test.py", "# v1.07 (RefAlt v0.34): in the hook the OH-6A reads the pilot's AAU-7/A, args 180/179/178 (68/69/70 read 0 there).",
     "# OH-6A: in the hook RefAlt reads the counter-pointer altimeter, args 304/325/326 (scale ASSUMED, see profile.lua)."),
    ("refalt_test.py", """  if n == 180 then return (ft() % 1000) / 1000 elseif n == 179 then return (ft() % 10000) / 10000
  elseif n == 178 then return (ft() % 100000) / 100000 end return 0 end } end end\"\"\")   # v1.07: pilot AAU-7/A; 68/69/70 read 0""",
     """  if n == 304 then return (ft() % 1000) / 1000 elseif n == 325 then return (ft() % 10000) / 10000
  elseif n == 326 then return (ft() % 100000) / 100000 end return 0 end } end end\"\"\")   # OH-6A: pointer 304, drums 325/326 (ASSUMED)"""),
    ("refalt_test.py", 'check("v1.07: altimeter read from args 180/179/178 (no fallback to true alt)"',
     'check("OH-6A: altimeter read from args 304/325/326 (no fallback to true alt)"'),
    # v1.11: the OH-6A copilot flies (Autopilot\\AltHold.lua, F10 Copilot > Control before Divert)
    ("wheel_test.py", """check("all 7 copilot top items on one page, no More", len(top) == 7 and vis(7) and not vis(8) and not vis(9)""",
     """check("all 8 copilot top items on one page, no More", len(top) == 8 and vis(8) and not vis(9)"""),
    ("wheel_test.py", """check("copilot items: Divert, Radio, Status, Settings; no Bomb Run / Control", [b.replace(" >", "") for b in top]
      == ["Nav Updates", "DCT Marker", "DCT Waypoint", "Divert", "Radio", "Status", "Settings"]
      and not any("Bomb" in b or "Control" in b for b in top))""",
     """check("copilot items: Control (the autopilot), Divert, Radio, Status, Settings; no Bomb Run", [b.replace(" >", "") for b in top]
      == ["Nav Updates", "DCT Marker", "DCT Waypoint", "Control", "Divert", "Radio", "Status", "Settings"]
      and not any("Bomb" in b for b in top))"""),
    ("wheel_test.py", """check("A from the first wraps to the last item (slot 7)", marked() == [buttons()[6]] and picfile().endswith("wheel_7.png"))
key("d"); check("D from slot 7 wraps to slot 1", marked() == [buttons()[0]])""",
     """check("A from the first wraps to the last item (slot 8)", marked() == [buttons()[7]] and picfile().endswith("wheel_8.png"))
key("d"); check("D from slot 8 wraps to slot 1", marked() == [buttons()[0]])"""),
    ("run.py", """check("top level: no Bomb Run / Control", "Bomb Run" not in top and "Control" not in top)""",
     """check("top level: no Bomb Run; Control (the autopilot)", "Bomb Run" not in top and "Control" in top)"""),
    ("vectors_test.py", """check("top level: Nav Updates, Divert, Radio; no Control (removed)", "Nav Updates" in top and "Divert" in top and "Radio" in top and "Control" not in top)""",
     """check("top level: Nav Updates, Control (the autopilot), Divert, Radio", "Nav Updates" in top and "Divert" in top and "Radio" in top and "Control" in top)"""),
    ("crew_test.py", """check("no removed modules loaded (MosquitoAuto, R1155, AltHold, Tanks)", not any(x in l for l in _L for x in ["MosquitoAuto", "R1155", "AltHold", "Tanks"]))""",
     """check("no removed modules loaded (MosquitoAuto, R1155, Tanks); the missing autopilot logged",
      not any(x in l for l in _L for x in ["MosquitoAuto", "R1155", "Tanks"])
      and any("AltHold load error" in l and "OH-6A" in l for l in _L))"""),
]

if __name__ == "__main__":
    main()
