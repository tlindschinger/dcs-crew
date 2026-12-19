#!/usr/bin/env python3
"""DCSCrew 1.10 (re-run for 1.11, 1.12, 1.13, 1.14, 1.15 and 1.16): the OH-6A Cayuse copy of the UH-1H mission files.

  Aircraft/UH-1H/Huey_CopilotAI.lua    -> Aircraft/OH-6A/OH6_CopilotAI.lua (+ mission/OH6_CopilotAI.lua)
  Aircraft/UH-1H/MagVar/HueyMagVar.lua -> Aircraft/OH-6A/MagVar/OH6MagVar.lua

Unlike port_mi8_from_huey.py (one-off), this one can be re-run after a change to
the Huey files: the mechanical part (flags + 2000, names) is followed by the hand
edits in FIXES, and each fix must still apply (else it stops, nothing written).

Flags: the Huey's 8701-9531 block + 2000 = 10701-11531 (Mosquito 7701-8531,
UH-1H 8701-9531, Mi-8MT 9701-10531).
Use: python3 tools/port_oh6_from_huey.py
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, ".."))
AC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Aircraft")   # v1.23: the mod moved
OUT = os.path.join(AC, "OH-6A")


def flags(s):
    s = re.sub(r"\b87(\d\d)\b", r"107\1", s)          # 8701-8799 -> 10701-10799
    return re.sub(r"\b9531\b", "11531", s)           # end of the text-data block


COPILOT = [
    ("HUEY_COPILOT_LOADED", "OH6_COPILOT_LOADED"),
    ("HUEYCREW_DF", "OH6CREW_DF"),
    ("HueyCrew_DF_", "OH6Crew_DF_"),
    ("Scripts\\\\HueyCrew\\\\Tools\\\\", "Scripts\\\\DCSCrew\\\\Common\\\\Tools\\\\"),
    ("HueyMagVar", "OH6MagVar"),
    ("Scripts\\Hooks\\HueyCrew_hook.lua", "Scripts\\Hooks\\DCSCrew_hook.lua"),
    ("HueyCrew_hook.lua", "DCSCrew_hook.lua"),
    ("HueyCrew", "DCSCrew"),
    ('MATCH = "UH-1H"', 'MATCH = "OH-6A"'),
    ("in the Huey", "in the OH-6"),
    ("the Huey's", "the OH-6's"),
    ("a UH-1H", "an OH-6A"),
    ('config["UH-1H"]', 'config["OH-6A"]'),
    ('DCSCREW_WPT["UH-1H"]', 'DCSCREW_WPT["OH-6A"]'),   # v1.30 (PENDING 8): was hand-fixed in the output
]
MAGVAR = [
    ("HueyMagVar", "OH6MagVar"),
    ("Scripts\\HueyCrew\\MagVar\\", "Mods\\Services\\DCSCrew\\Aircraft\\OH-6A\\MagVar\\"),
    ("Scripts\\Hooks\\HueyCrew_hook.lua", "Scripts\\Hooks\\DCSCrew_hook.lua"),
    ("HueyCrew", "DCSCrew"),
]

HEADER = """\
-- OH6_CopilotAI.lua v0.10 (DCSCrew 1.23; ported from Huey_CopilotAI v0.14
--   by tools/port_oh6_from_huey.py - edit the Huey file and re-run the tool, not this file)
-- v0.10 (DCSCrew 1.23): Vectors Final QFE text adds mmHg, spoken in mmHg with Settings > Metric
--   (from Huey_CopilotAI v0.14); the "Add beacon sound" hint names Mods\\Services\\DCSCrew\\Common\\Tools\\ (the mod moved).
-- v0.09 (DCSCrew 1.21): radar vectors need an ATC contact instead of a radio on the field's frequency
--   (from Huey_CopilotAI v0.13): the mod's ATC contact tracker (Common/ATC/ATCContact.lua) passes
--   DCSCREW_ATC / flags 6741-6744; otherwise "Contact ATC to enable vectors", with the radio-tuning
--   hint (flags 10719 / 10718, as before). Stop Vectors also ends the contact.
-- v0.08 (DCSCrew 1.19): LZ brief QNH line also in mmHg, whole numbers (from Huey_CopilotAI v0.12):
--   "QNH 29.92 in (1013 hPa, 760 mmHg), OAT ...".
-- v0.07 (DCSCrew 1.16): version only (the OH-6A autopilot's "too slow" clip).
-- v0.06 (DCSCrew 1.15): version only (the OH-6A autopilot texts and its "level it out" clip).
-- v0.05 (DCSCrew 1.14): version only (the OH-6A profile's collective hold moved to 2004).
-- v0.04 (DCSCrew 1.13): slip-ball threshold 0.12 here (Toni's dcs.log of 25 Nov 2026: arg 302 moves only
--   0.2-0.4 for 5-8 deg of slip); a call needs the ball beyond it for 2 s in a row; the calls say
--   "Right pedal please, Boss" / "Left pedal please, Boss".
-- v0.03 (DCSCrew 1.12): sideslip calls from the cockpit slip ball (mod flags 10704 / 10705, profile slipBall,
--   config ballThreshold 0.25); beta only without a ball reading or with the ball stuck at 0.
-- v0.03 (DCSCrew 1.12): route text line "m,<tag>:<id>,<x>,<z>" (the active target, for the mod's automatic strip map);
--   divert flag value 2 = the mod's automatic map request (no texts), 1 = the window's Divert button.
-- v0.02 (DCSCrew 1.11): sideslip monitor back (as in the Huey v0.09): Settings > Sideslip Calls (ON),
--   "Copilot: Right pedal" / "Left pedal" (cp_pedal_right / cp_pedal_left.ogg, ids 30 / 31) for more
--   than 3 deg of sideslip, every 10 s, only at 60 kt TAS or more and 10 ft AGL or more.
-- v0.02 (DCSCrew 1.11): F10 Copilot > Control - the copilot takes / gives back control (the DCSCrew mod's
--   Autopilot\\AltHold.lua: altitude, wings level, yaw damper); sideslip calls quiet while he
--   has control (flag 10703 = 1 from the mod).
-- The copilot of the OH-6A Cayuse community mod (DCS type name "OH-6A", entry.lua
-- make_flyable): bearing and range to the selected F10 mark, mission waypoint or
-- divert landing site, ground track, groundspeed, ETE/ETA, fuel in lb or kg with
-- endurance, weather, LZ/PZ briefs, divert (airfields, ships, helipads, FARPs) with
-- radar vectors, DF beacons, threat calls, "We're hit", Status > Damage (health only),
-- turn cues (off while radar vectors are on) and sideslip calls. Radio tuning (UHF AN/ARC-51,
-- FM AN/ARC-54, ADF AN/ARC-83), the copilot's crew calls and the window come from
-- the DCSCrew mod (Scripts\\Hooks\\DCSCrew_hook.lua, profile Aircraft\\OH-6A\\profile.lua),
-- which also loads this file into missions by itself. Mission flags 10701-11531
-- (the Huey's 8701-9531 + 2000, so the Mosquito, UH-1H, Mi-8 and OH-6 scripts can
-- all run in one mission). Requires MIST loaded first (the mod loads it).
-- NOT yet checked in DCS.
--
-- v0.01: first version, the UH-1H copilot v0.08 with:
--   acts only in a type containing "OH-6A"; flags + 2000; Radio menu for the
--   OH-6A's sets (UHF AN/ARC-51 225-399.95 MHz, FM AN/ARC-54 30-69.95 MHz,
--   ADF AN/ARC-83; no VHF AM set); transmit selector UHF / FM; divert "Tune
--   Radios" puts the UHF or the FM set on the site's frequency; fuel low warning
--   at FUEL_LOW_LB 80 (20 % of the 400 lb tank, before the FUEL LOW light at
--   about 35 lb, OH-6A manual p.14-15; ASSUMED at first, confirmed by Toni on
--   25 Nov 2026). Globals OH6_COPILOT_LOADED,
--   OH6CREW_DF; DF beacon transmitters OH6Crew_DF_*.
-- History of the shared code: see Huey_CopilotAI.lua.

"""
GUARD = "----------------------------------------------------------------\n-- Duplicate-load guard"

# (old, new): hand edits after the mechanical port, in order; each must apply
FIXES = [
    # v1.13: the OH-6A ADI ball (arg 302) moves little - 0.12 when the mod sends no threshold
    # (the mod's own default is profile.lua configDefaults ballThreshold)
    ("BALL_THRESH = 0.25, STUCK_S = 60,", "BALL_THRESH = 0.12, STUCK_S = 60,"),
    ('local NAV_VERSION = "0.14"', 'local NAV_VERSION = "0.10"'),
    # radio sets (Aircraft\OH-6A\Radio\OH6Radios.lua SETS = UHF, FM, ADF)
    ("""CREW_TEXT.RADIO.NAMES = { VHF = "VHF AM", UHF = "UHF", FM = "VHF FM", VOR = "VOR/LOC", ADF = "ADF" }""",
     """CREW_TEXT.RADIO.NAMES = { UHF = "UHF", FM = "FM", ADF = "ADF" }   -- OH-6A: no VHF AM, no VOR
CREW_TEXT.RADIO.ENTER = { "UHF", "FM", "ADF" }   -- Radio > Enter ... (OH6Radios SETS order)
CREW_TEXT.RADIO.TX    = { "UHF", "FM" }          -- Radio > Transmit on (pilot intercom selector; the ADF only receives)"""),
    ("""            for _, k in ipairs({ "VHF", "UHF", "FM" }) do
                local bb = S.BANDS[k]""",
     """            for _, k in ipairs({ "UHF", "FM" }) do
                local bb = S.BANDS[k]"""),
    # uhf_radio.lua GUI range 225-399.95 MHz AM; fm_radio.lua 29-70 MHz FM (the ARC-54 tunes 30-69.95)
    ("""    BANDS = { VHF = { 116e6, 150e6, 0 }, UHF = { 225e6, 400e6, 0 }, FM = { 30e6, 76e6, 1 } } }   -- set: lo, hi, modulation""",
     """    BANDS = { UHF = { 225e6, 400e6, 0 }, FM = { 30e6, 70e6, 1 } } }   -- set: lo, hi, modulation (OH-6A: no VHF AM)"""),
    ("""    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "VHF AM to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("VHF") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "UHF to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("UHF") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "VHF FM to ATC", divertTune,""",
     """    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "UHF to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("UHF") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "FM to ATC", divertTune,"""),
    ("""local FUEL_LOW_LB            = 300    -- "fuel low" warning below this (lb); the 20-minute light comes on later""",
     """local FUEL_LOW_LB            = 80     -- "fuel low" warning below this (lb). OH-6A: 20 % of the 400 lb
                                      -- tank, before the FUEL LOW light at about 35 lb (manual p.14-15);
                                      -- confirmed by Toni, 25 Nov 2026"""),
    ("""-- status from the mod (bits 1 VHF AM, 2 UHF, 4 VHF FM; 0 none, 9 no""",
     """-- status from the mod (bits 2 UHF, 4 FM - the OH-6A has no VHF AM, bit 1; 0 none, 9 no"""),
    ("""            " sets VHF AM, UHF or VHF FM to it"     -- the radio-tuning help""",
     """            " sets UHF or FM to it"     -- the radio-tuning help"""),           # DCSCrew 1.21: in VEC.noContactText
    ("""    for _, set in ipairs({ "VHF", "UHF", "FM", "VOR", "ADF" }) do
        navMenu.addCommandForGroup(gid, "Enter " .. CREW_TEXT.RADIO.NAMES[set], menuRadio,""",
     """    for _, set in ipairs(CREW_TEXT.RADIO.ENTER) do
        navMenu.addCommandForGroup(gid, "Enter " .. CREW_TEXT.RADIO.NAMES[set], menuRadio,"""),
    ("""    for _, set in ipairs({ "VHF", "UHF", "FM" }) do
        navMenu.addCommandForGroup(gid, CREW_TEXT.RADIO.NAMES[set], menuTx,""",
     """    for _, set in ipairs(CREW_TEXT.RADIO.TX) do
        navMenu.addCommandForGroup(gid, CREW_TEXT.RADIO.NAMES[set], menuTx,"""),
    ('-- set = "VHF", "UHF" or "FM": the divert airfield\'s frequency on that set',
     '-- set = "UHF" or "FM": the divert airfield\'s frequency on that set'),
    # v0.02 (DCSCrew 1.11): the copilot flies (the mod's Autopilot\\AltHold.lua, OH-6A only)
    ("""--     DCT Waypoint    >
--     Divert          >""",
     """--     DCT Waypoint    >
--     Control            (the copilot takes / gives back control: DCSCrew's autopilot)
--     Divert          >"""),
    ("""    -- 4. Divert
    buildDivertMenu()""",
     """    -- 3b. Copilot flies (DCSCrew, OH-6A only): the mod holds the altitude, wings level, yaw damped
    navMenu.addCommandForGroup(gid, "Control", menuRoot,
        function()
            if not crewModPresent() then
                outTextLocal("Copilot: taking control needs the DCSCrew mod", 6)
                return
            end
            crewText("toggle", "ap")
        end
    )

    -- 4. Divert
    buildDivertMenu()"""),
    ("""    local S = CREW_TEXT.SLIP
    if not S.on then return end
""",
     """    local S = CREW_TEXT.SLIP
    if not S.on then return end
    local okF, apF = pcall(trigger.misc.getUserFlag, "10703")   -- the mod: 1 = the copilot has control
    if okF and tonumber(apF) == 1 then return end                -- (his yaw damper holds the slip)
"""),
]
MAGVAR_FIXES = [
    ("-- OH6MagVar.lua  v1.3 (DCSCrew; from MosquitoMagVar v1.2, flags 10710-10714)",
     "-- OH6MagVar.lua  v1.3 (DCSCrew 1.10, OH-6A; HueyMagVar v1.3 with flags 10710-10714; from MosquitoMagVar v1.2)\n"
     "--   made by tools/port_oh6_from_huey.py"),
]


def port(src, reps, fixes, header=None):
    s = open(src, encoding="utf-8", newline="").read()
    s = flags(s)
    for a, b in reps:
        s = s.replace(a, b)
    if header is not None:
        i = s.find(GUARD)
        if i < 0:
            sys.exit(f"{src}: duplicate-load guard not found")
        s = header + s[i:]
    for a, b in fixes:
        if a not in s:
            sys.exit(f"fix not applicable in {os.path.basename(src)}: {a[:70]!r}")
        s = s.replace(a, b, 1)
    return s


def write(dst, s):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "w", encoding="utf-8", newline="").write(s)
    left = [l for l in s.splitlines() if re.search(r"Huey|HUEY|UH-1H|\b87\d\d\b|\bVHF AM\b", l) and not l.lstrip().startswith("--")]
    print(dst, "-", len(left), "code lines still naming the Huey / 87xx / VHF AM:")
    for l in left:
        print("   ", l.strip()[:120])


cop = port(os.path.join(AC, "UH-1H", "Huey_CopilotAI.lua"), COPILOT, FIXES, HEADER)
mag = port(os.path.join(AC, "UH-1H", "MagVar", "HueyMagVar.lua"), MAGVAR, MAGVAR_FIXES)
write(os.path.join(OUT, "OH6_CopilotAI.lua"), cop)
write(os.path.join(TOP, "mission", "OH6_CopilotAI.lua"), cop)
write(os.path.join(OUT, "MagVar", "OH6MagVar.lua"), mag)
