#!/usr/bin/env python3
"""DCSCrew 1.30 (Gazelle project): the SA342 Gazelle copies of the OH-6A files.

  Aircraft/OH-6A/OH6_CopilotAI.lua      -> Aircraft/SA342/SA342_CopilotAI.lua   (no mission/ copy:
                                           the Gazelle is sandbox-first, the copilot only runs in
                                           the mod's client world)
  Aircraft/OH-6A/MagVar/OH6MagVar.lua   -> Aircraft/SA342/MagVar/SA342MagVar.lua

Like port_oh6_from_huey.py it can be re-run after a change to the OH-6A files: the
mechanical part (flags + 1000, names) is followed by the hand edits in FIXES, and
each fix must still apply (else it stops, nothing written).

Flags: the OH-6A's 10701-11531 block + 1000 = 11701-12531.
Use: python3 tools/port_sa342_from_oh6.py
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, ".."))
AC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Aircraft")
SRC = os.path.join(AC, "OH-6A")
OUT = os.path.join(AC, "SA342")


def flags(s):
    s = re.sub(r"\b11531\b", "12531", s)             # end of the text-data block
    return re.sub(r"\b107(\d\d)\b", r"117\1", s)     # 10701-10799 -> 11701-11799


COPILOT = [
    ("OH6_COPILOT_LOADED", "SA342_COPILOT_LOADED"),
    ("OH6CREW_DF", "SA342CREW_DF"),
    ("OH6Crew_DF_", "SA342Crew_DF_"),
    ("OH6MagVar", "SA342MagVar"),
    ('MATCH = "OH-6A"', 'MATCH = "SA342"'),
    ("in the OH-6", "in the Gazelle"),
    ("the OH-6's", "the Gazelle's"),
    ("an OH-6A", "a Gazelle"),
    ('config["OH-6A"]', 'config["SA342"]'),
    ('DCSCREW_WPT["OH-6A"]', 'DCSCREW_WPT["SA342"]'),
    ("DCSCREW_MENU_TREE_OH6", "DCSCREW_MENU_TREE_SA342"),
]
MAGVAR = [
    ("OH6MagVar", "SA342MagVar"),
    ("Aircraft\\OH-6A\\MagVar\\", "Aircraft\\SA342\\MagVar\\"),
]

HEADER = """\
-- SA342_CopilotAI.lua v1.00 (DCSCrew 1.30, Gazelle project; ported from OH6_CopilotAI v0.10
--   by tools/port_sa342_from_oh6.py - edit the OH-6A file and re-run the tool, not this file)
-- The copilot of the Polychop SA342 Gazelle (every variant: DCS types SA342M, SA342L,
-- SA342Mistral, SA342Minigun - the script acts in any type containing "SA342").
-- SANDBOX-FIRST (Toni, 15 Dec 2026): this script only runs in the DCSCrew mod's client world
-- (Common\\Client\\ClientWorld.lua), in single player, as host and as a multiplayer client
-- alike - never in the mission scripting environment. No F10 menu (the crew window / wheel
-- has it). v1.36 (Toni's v1.35 log): in single player / as host the mod's mission bridge
-- (Common\\Client\\MissionBridge.lua) is up for the Gazelle too, so F10 marks (TGT / LZ / DF),
-- Nearest > Divert Beacon, Radio > ADF to DF Mark, Nearest > Signal Flares and "We're hit" /
-- "Taking fire" (hit / shot events) work through the client-world API as in the OH-6A. Without
-- the bridge (MP client, protected mission) those items answer "not available ..." (DF.notHere).
-- ASSUMED (not tested in DCS): the bridge's calls and events behave as in the OH-6A.
-- Nearest > Tune Radios > ADF to Beacon tunes the nearest NDB to the divert field (the
-- client path of v1.24).
-- Radio sets (Aircraft\\SA342\\Radio\\SA342Radios.lua): VHF AM, UHF, FM (PR4G presets), ADF.
-- Hover hold (Aircraft\\SA342\\Hover\\HoverHold.lua): menu "Hover" (Hover Control / Move Up /
-- Move Down / Turn Left / Turn Right) and a top-level "Control - Level Flt" (v1.32) - text key "hover".
-- NADIR (Aircraft\\SA342\\Nav\\SA342Nadir.lua, v1.35): Radio > NADIR to Current - text key "nadir".
-- Mod flags 11701-12531 (the OH-6A's 10701-11531 + 1000).
-- NOT TESTED IN DCS.
-- History of the shared code: see OH6_CopilotAI.lua and Huey_CopilotAI.lua.

"""
GUARD = "----------------------------------------------------------------\n-- Duplicate-load guard"

FIXES = [
    ('local NAV_VERSION = "0.10"', 'local NAV_VERSION = "1.00"'),
    # radio sets (SA342Radios SETS = VHF, UHF, FM, ADF)
    ("""CREW_TEXT.RADIO.NAMES = { UHF = "UHF", FM = "FM", ADF = "ADF" }   -- OH-6A: no VHF AM, no VOR
CREW_TEXT.RADIO.ENTER = { "UHF", "FM", "ADF" }   -- Radio > Enter ... (OH6Radios SETS order)
CREW_TEXT.RADIO.TX    = { "UHF", "FM" }          -- Radio > Transmit on (pilot intercom selector; the ADF only receives)""",
     """CREW_TEXT.RADIO.NAMES = { VHF = "VHF AM", UHF = "UHF", FM = "FM", ADF = "ADF" }   -- Gazelle: no VOR
CREW_TEXT.RADIO.ENTER = { "VHF", "UHF", "FM", "ADF" }   -- Radio > Enter ... (SA342Radios SETS order)
CREW_TEXT.RADIO.TX    = { "VHF", "UHF", "FM" }          -- Radio > Transmit on (pilot intercom push buttons; the ADF only receives)"""),
    ("""            for _, k in ipairs({ "UHF", "FM" }) do
                local bb = S.BANDS[k]""",
     """            for _, k in ipairs({ "VHF", "UHF", "FM" }) do
                local bb = S.BANDS[k]"""),
    # TRAP 138A 118-143.975 AM, TRA 6031 225-399.975 AM, PR4G 30-87.975 FM (the module's Radio\\Device\\*.lua GUI ranges)
    ("""    BANDS = { UHF = { 225e6, 400e6, 0 }, FM = { 30e6, 70e6, 1 } } }   -- set: lo, hi, modulation (OH-6A: no VHF AM)""",
     """    BANDS = { VHF = { 118e6, 144e6, 0 }, UHF = { 225e6, 400e6, 0 }, FM = { 30e6, 88e6, 1 } } }   -- set: lo, hi, modulation (Gazelle)"""),
    ("""    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "UHF to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("UHF") end)""",
     """    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "VHF AM to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("VHF") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "UHF to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("UHF") end)"""),
    # COMB light below 50 l usable; 150 lb is about 85 l, roughly 20 % of the 445 l tank (ASSUMED)
    ("""local FUEL_LOW_LB            = 80     -- "fuel low" warning below this (lb). OH-6A: 20 % of the 400 lb
                                      -- tank, before the FUEL LOW light at about 35 lb (manual p.14-15);
                                      -- confirmed by Toni, 25 Nov 2026""",
     """local FUEL_LOW_LB            = 150    -- "fuel low" warning below this (lb). Gazelle: about 85 l, some 20 %
                                      -- of the 445 l tank, before the COMB light (under 50 l usable).
                                      -- ASSUMED - not tested in DCS"""),
    ("""-- status from the mod (bits 2 UHF, 4 FM - the OH-6A has no VHF AM, bit 1; 0 none, 9 no""",
     """-- status from the mod (bits 1 VHF AM, 2 UHF, 4 FM; 0 none, 9 no"""),
    ("""            " sets UHF or FM to it\"""",
     """            " sets VHF AM, UHF or FM to it\""""),
    ('-- set = "UHF" or "FM": the divert airfield\'s frequency on that set',
     '-- set = "VHF", "UHF" or "FM": the divert airfield\'s frequency on that set'),
    # v1.36: Divert Beacon, ADF to DF Mark and Signal Flares stay (the mission bridge; DF.notHere without it)
    # the hover clicks add up: a waiting "hover" text is not replaced by the next one
    ("""    if key and key ~= "" and key ~= "say" then   -- a newer menu replaces a waiting one""",
     """    if key and key ~= "" and key ~= "say" and key ~= "hover" then   -- a newer menu replaces a waiting one (Gazelle: hover clicks add up)"""),
    # (Status > Damage: gone from every crew script, Middle Way 16 Dec 2026)
    # menu: Hover > (Hover Control / Move Up / Move Down / Turn Left / Turn Right / Move Left / Move Right (v1.44); v1.38: Hover Control first) and a top-level Control - Level Flt
    ("""    -- 3b. Copilot flies (DCSCrew, OH-6A only): the mod holds the altitude, wings level, yaw damped
    navMenu.addCommandForGroup(gid, "Control", menuRoot,
        function()
            if not crewModPresent() then
                outTextLocal("Copilot: taking control needs the DCSCrew mod", 6)
                return
            end
            crewText("toggle", "ap")
        end
    )
""",
     """    -- 3b. Hover hold (DCSCrew, Gazelle): the copilot holds the hover - position, height, heading.
    -- Every click is one text to the mod (key "hover"); the clicks add up there.
    -- "Hover Control" (in the Hover menu) or "Control - Level Flt" (top level, v1.32) is the only way control goes
    -- back to the pilot; either one hands back whichever hold is on.
    local function hoverCmd(what)
        return function()
            if not crewModPresent() then
                outTextLocal("Copilot: the hover hold needs the DCSCrew mod", 6)
                return
            end
            crewText(what, "hover")
        end
    end
    local menuHover = navMenu.addSubMenuForGroup(gid, "Hover", menuRoot)
    -- v1.38 (Toni, 17 Dec): Hover Control first - the top of the wheel and the item already highlighted
    -- when the Hover menu opens, so it is the next Select press after Hover
    navMenu.addCommandForGroup(gid, "Hover Control", menuHover, hoverCmd("toggle"))
    navMenu.addCommandForGroup(gid, "Move Up", menuHover, hoverCmd("up"))
    navMenu.addCommandForGroup(gid, "Move Down", menuHover, hoverCmd("down"))
    navMenu.addCommandForGroup(gid, "Turn Left", menuHover, hoverCmd("left"))
    navMenu.addCommandForGroup(gid, "Turn Right", menuHover, hoverCmd("right"))
    navMenu.addCommandForGroup(gid, "Move Left", menuHover, hoverCmd("moveleft"))     -- v1.44 (Toni): the hover point 10 ft sideways
    navMenu.addCommandForGroup(gid, "Move Right", menuHover, hoverCmd("moveright"))
    -- v1.43 (Toni, 19 Dec): Follow Viviane (SA342M) / Follow Athos (SA342L) - not in the Mistral / Minigun
    do
        local okT, tn = pcall(function() local u = getPlayerUnit(); return u and u:getTypeName() end)
        local sight = okT and ((tn == "SA342M" and "Viviane") or (tn == "SA342L" and "Athos")) or nil
        if sight then navMenu.addCommandForGroup(gid, "Follow " .. sight, menuHover, hoverCmd("follow")) end
    end
    -- v1.32: the top-level item is Level Flt (Control - Level Flt: altitude on the cyclic, wings level, collective
    -- frozen, yaw damper); either item hands back whichever hold is on
    navMenu.addCommandForGroup(gid, "Control - Level Flt", menuRoot, hoverCmd("level"))
"""),
    # v1.32: "Control - Level Flt" (19 characters) as one wheel line
    ("""    if #name <= max then return name end
    local rwy, len = name:match""", """    if #name <= max then return name end
    -- v1.32: Toni's "Control - Level Flt" (19 characters) on one wheel line
    local SHORT = { ["Control - Level Flt"] = "Control Lvl Flt" }
    if SHORT[name] and #SHORT[name] <= max then return SHORT[name] end
    local rwy, len = name:match"""),
    # v1.35: Radio > NADIR to Current (Aircraft\\SA342\\Nav\\SA342Nadir.lua keys the point into the NADIR as BUT 9)
    (r"""-- set = "VHF", "UHF" or "FM": the divert airfield's frequency on that set
""", r"""-- v1.35: Radio > NADIR to Current - the active point's lat / long to the DCSCrew mod (text key "nadir"),
-- which keys it into the NADIR as BUT 9 (Aircraft\SA342\Nav\SA342Nadir.lua). Never called on a DCT change.
CREW_TEXT.NADIR = {}
function CREW_TEXT.NADIR.toCurrent(m)
    if not crewModPresent() then
        outTextLocal("Copilot: the NADIR entry needs the DCSCrew mod", 6)
        return false
    end
    if not (m and m.pos) then
        outTextLocal("Copilot: No current point - select a DCT Marker, DCT Waypoint or Divert first", 8)
        return false
    end
    local ok, lat, lon = pcall(coord.LOtoLL, { x = m.pos.x, y = m.pos.y or 0, z = m.pos.z })
    if not (ok and tonumber(lat) and tonumber(lon)) then
        outTextLocal("Copilot: No current point - I can't get the lat / long of " .. tostring(m.txt or m.tag or "it"), 8)
        return false
    end
    local name = tostring(m.txt or m.tag or "point"):gsub("[\r\n|]", " "):sub(1, 40)
    crewText(string.format("set|%.6f|%.6f|%s", lat, lon, name), "nadir")
    return true
end

-- set = "VHF", "UHF" or "FM": the divert airfield's frequency on that set
"""),
    ("""    local SHORT = { ["Control - Level Flt"] = "Control Lvl Flt" }""",
     """    local SHORT = { ["Control - Level Flt"] = "Control Lvl Flt", ["NADIR to Current"] = "NADIR->Current" }"""),
    ("""            function() CREW_TEXT.RADIO.request("tx|" .. set) end)
    end
""", """            function() CREW_TEXT.RADIO.request("tx|" .. set) end)
    end
    -- v1.35 (Toni): the copilot keys the current point (DCT Marker / DCT Waypoint / Divert) into the NADIR as
    -- BUT 9 - only when this item is selected, never on a DCT change (wheel name "NADIR->Current")
    navMenu.addCommandForGroup(gid, "NADIR to Current", menuRadio, function() CREW_TEXT.NADIR.toCurrent(activeMarker) end)
"""),
    # v1.35: the client world stand-in (and DCS before the export) can give the player unit no point yet
    # (hook_dev: "SA342_CopilotAI.lua:1218: attempt to index local 'p' (a nil value)")
    ("""        if u and okP and q then
            local p = u:getPoint()
""", """        local p = u and okP and q and u:getPoint() or nil
        if p and p.x then
"""),
    # v1.37 (Toni): the Gazelle's sideslip calls trigger at double the OH-6A's - "very sensitive and difficult to
    # fly accurately compared to the other helicopters, so we'll be more lenient": beta 3 -> 6 deg, ball 0.12 -> 0.24
    ("""CREW_TEXT.SLIP = { on = true, UPDATE = 10, MIN_TAS = 60, THRESH = 3, MIN_AGL_FT = 10,
                   BALL_FLAG = "11704", BALL_CFG = "11705", BALL_THRESH = 0.12, STUCK_S = 60,""",
     """-- v1.37 (Toni): the Gazelle's thresholds are double the OH-6A's (THRESH 6 deg, BALL_THRESH 0.24) - \"very sensitive
-- and difficult to fly accurately compared to the other helicopters, so we'll be more lenient\"
CREW_TEXT.SLIP = { on = true, UPDATE = 10, MIN_TAS = 60, THRESH = 6, MIN_AGL_FT = 10,
                   BALL_FLAG = "11704", BALL_CFG = "11705", BALL_THRESH = 0.4, STUCK_S = 60,   -- v1.44 0.4 (Toni; v1.37 0.24)"""),
    ("""    local now = timer.getTime()
    local p = u:getPoint()
    if not p then return end   -- v1.43: no own point yet (client / sandbox world)
    local eye = { x = p.x, y = p.y + 2, z = p.z }""", """    local now = timer.getTime()
    local okP, p = pcall(function() return u:getPoint() end)
    if not (okP and p and p.x) then return end   -- v1.35: no own position yet (client world stand-in / before the export)
    local eye = { x = p.x, y = p.y + 2, z = p.z }"""),
]

MAGVAR_FIXES = [
    ("-- SA342MagVar.lua  v1.3 (DCSCrew 1.10, OH-6A; HueyMagVar v1.3 with flags 11710-11714; from MosquitoMagVar v1.2)\n"
     "--   made by tools/port_oh6_from_huey.py",
     "-- SA342MagVar.lua  v1.3s (DCSCrew 1.30, Gazelle; OH6MagVar v1.3 with flags 11710-11714)\n"
     "--   made by tools/port_sa342_from_oh6.py. SANDBOX-FIRST: the \"server\" code only goes\n"
     "--   through DCSCREW_CLIENT_SERVER (the mod's client world); no net.dostring_in fallback."),
    ("""    local ok, res, success = pcall(net.dostring_in, "server", code)
    if not ok or success == false then
        if not warnedDostring then
            info("net.dostring_in('server') failed: " .. tostring(res))
            warnedDostring = true
        end
        return nil
    end
    return res""",
     """    -- sandbox-first (Gazelle): no net.dostring_in - nothing until the client world is up
    if not warnedDostring then
        info("sandbox-first: the crew's client world is not up yet - no magnetic variation request")
        warnedDostring = true
    end
    return nil"""),
]


def port(src, reps, fixes, header=None, cut=None):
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
    if cut:
        a, b = cut
        i = s.find(a)
        j = s.find(b, i)
        if i < 0 or j < 0:
            sys.exit(f"cut not applicable in {os.path.basename(src)}: {a[:60]!r}")
        s = s[:i] + s[j + len(b):]
    return s


def write(dst, s, pat=r"OH6|OH-6|\b107\d\d\b"):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "w", encoding="utf-8", newline="").write(s)
    left = [l for l in s.splitlines() if re.search(pat, l) and not l.lstrip().startswith("--")]
    print(dst, "-", len(left), "code lines still naming the OH-6 / 107xx:")
    for l in left:
        print("   ", l.strip()[:120])


cop = port(os.path.join(SRC, "OH6_CopilotAI.lua"), COPILOT, FIXES, HEADER)   # v1.36: no cut (Signal Flares stays)
mag = port(os.path.join(SRC, "MagVar", "OH6MagVar.lua"), MAGVAR, MAGVAR_FIXES)
write(os.path.join(OUT, "SA342_CopilotAI.lua"), cop)
write(os.path.join(OUT, "MagVar", "SA342MagVar.lua"), mag)
