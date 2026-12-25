----------------------------------------------------------------
-- Aircraft\OH-6A\profile.lua  (DCSCrew 1.21)
-- v1.23: Copilot v0.10 (Vectors Final QFE in mmHg too, spoken in mmHg with Metric, from the UH-1H).
-- v1.21: Copilot v0.09 (radar vectors need an ATC contact instead of the radio check, from the UH-1H).
-- v1.19: Copilot v0.08 (LZ brief QNH also in mmHg, from the UH-1H).
-- v1.16: version only (AltHold plays cp_too_slow.ogg for "too slow", in knots with crewApMinEngageKt 40 only).
-- v1.15: version only (AltHold texts without the throttle, cp_level_first.ogg for "level it out").
-- v1.14: collective hold on 2004 (the OH-6A's Collective axis), sign -1, 2087 tried next;
--   P.fixConfig moves saved v1.13 collective defaults (2087 / 1) to 2004 / -1 once (apCollRev = 2).
-- v1.13: autopilot gains faster, crewApPitchFF, collective hold (crewApCollective*);
--   P.fixConfig moves saved v1.12 default gains and ballThreshold 0.25 to the new defaults once.
-- v1.12: slipBall (cockpit slip-ball arg) -> flags BALL 10704 / BALL_CFG 10705 for the
--        copilot's sideslip calls, config ballThreshold (default 0.12; 0.25 in v1.12).
-- v1.11: sound ids 30 cp_pedal_right.ogg, 31 cp_pedal_left.ogg (sideslip monitor).
-- v1.11: Autopilot\AltHold.lua - the copilot holds the altitude (cyclic pitch),
--   keeps the wings level (cyclic roll) and damps the yaw (pedals); hotkey autopilotHotkey, menu
--   "Control" (text key "ap"); flag 10703 = 1 while he has control (his sideslip calls are quiet).
-- OH-6A Cayuse community mod (DCS type name "OH-6A": entry.lua make_flyable, and
-- Toni's dcs.log of 25 Nov 2026 "player aircraft: OH-6A"): a copilot only (no crew
-- chief / flight engineer voice), Gemini "algenib" like the Huey copilot. The same
-- feature set as the UH-1H (Toni's brief): copilot nav, marks, divert (airfields,
-- ships, FARPs), radar vectors, strip map, radio tuning, reference altitude,
-- "We're hit", turn cues, fuel, km/NM and Metric/Imperial, crew calls.
-- Made from the Mi-8MT profile (no old mod: no oldName / oldHook / oldConfig).
-- NOT yet checked in DCS.
--
-- Modules (this folder): OH6_CopilotAI.lua (mission script v0.01, made from the
--   Huey's by tools/port_oh6_from_huey.py), Radio\OH6Radios.lua (UHF AN/ARC-51,
--   FM AN/ARC-54, ADF AN/ARC-83 and the radar-vectors radio check),
--   Crew\CrewCalls.lua (copilot calls: height (no radar altimeter - the sim's AGL),
--   limits, hover torque call), MagVar\OH6MagVar.lua (stand-alone hook),
--   Autopilot\AltHold.lua (the copilot flies: altitude + wings level + yaw damper).
-- Flags 10701-11531 (the UH-1H's 8701-9531 + 2000; Mosquito 7701-8531, Mi-8MT
-- 9701-10531).
-- Toni's OH6GunnerDataExport hook (Scripts\Hooks\gunner_export_hook.lua + DLL) is
-- not touched: DCSCrew uses its own flags, callbacks and files only.
----------------------------------------------------------------
local P = {
    key           = "OH-6A",               -- config["OH-6A"], log tag [OH-6A]
    label         = "OH-6",                -- "Aircraft: ... (OH-6)", "not in an OH-6"
    order         = 4,                     -- after the Mosquito (1), the UH-1H (2) and the Mi-8MT (3)
    crew          = "Copilot",             -- menu title, log lines ("Copilot menu received")
    -- Middle Way release 1 (15 Dec 2026, not yet tested in DCS): what single player / the host loses when
    -- DCS Options > Special > DCSCrew "Crew runs in" is Sandbox (the crew in the client world, Common\Client).
    -- Shown once in the crew window (status line) and the message box when the mode starts, and logged.
    -- short = the crew-window status line, text = the message / log. Checked against the crew script's
    -- mission-only calls (trigger.action.markTo* / radioTransmission / signalFlare, S_EVENT_HIT / SHOT /
    -- SHOOTING_START / MARK_*, Unit.getLife, mist.dynAdd) and Common\Client\ClientWorld.lua's stand-ins.
    -- Middle Way release 2 (16 Dec 2026): bridge = true: back with the single-player mission bridge (release 2), left out of the note then.
    -- Toni, 16 Dec: hit / shot events go through the bridge too; crew texts in the DCSCrew message box are not a loss (no entry).
    sandboxLosses = {
        { bridge = true, short = "F10 marks", text = "F10 map marks: DCT Marker (IP / TGT / LZ / PZ / HOME marks), DF<freq> marks, and the marks the Copilot draws (Nearest); LZ Brief for waypoints only. The waypoint box and the F10 point key still work" },
        { bridge = true, short = "DF beacons", text = "DF beacons: Nearest > Divert Beacon and Radio > ADF to DF Mark (Nearest > Tune Radios > ADF to Beacon tunes the map's NDB within 5 NM of the divert field instead)" },
        { bridge = true, short = "flares", text = "Nearest > Signal Flares" },
        { bridge = true, short = "hit call", text = "the \"We're hit\" call (no hit events)" },
        { bridge = true, short = "gunfire calls", text = "\"Taking fire\" for gunfire, AAA and hits (missiles closing on you are still called while object export is on)" },
        { short = "captures", text = "airfields captured during the mission (sides as at mission start)" },
    },
    windowTitle   = "Copilot",
    missionVersion = "0.10",
    loadErrorLabel = "copilot script",
    voiceGlobal   = "OH6CREW_VOICE",
    dfGlobal      = "OH6CREW_DF",
    dfUnitType    = "M 818",
    missionGlobal = "OH6_COPILOT_LOADED",
    verFormat     = "v%d.%02d ",           -- 1 -> v0.01
    flags = { SOUND = "10720", MIST = "10722", NAV = "10723", PRESENT = "10725", NAVVER = "10726",
              TEXT_ACK = "10729", TEXT_SEQ = "10730", TEXT_LEN = "10731",
              MENU_CMD = "10721", MENU_RESEND = "10724",
              VEC_TUNED = "10718", VEC_AF = "10719", RESCAN = "10715", UNITS = "10702", GROUND = "10717", BALL = "10704", BALL_CFG = "10705",
              AP = "10703" },   -- v1.11: 1 = the copilot has control (his sideslip calls are quiet)
    textData      = 10732,
    flagTest      = { id = 26, expect = "fuel low" },
    only          = { key = "onlyInOH6", missionOnly = true },
    -- the pilot's counter-pointer barometric altimeter, FEET (manual p.13 picture:
    -- a 0-9 pointer, one turn = 1000 ft, and a three-drum counter). mainpanel_init.lua:
    -- altind arg 304 (l.151-155, 0-1), altNxx 326 / altxNx 325 / altxxN 324 (l.257-273,
    -- 0-1; 320-323 are the four Kollsman-window digits). ASSUMED: 304 = the pointer
    -- (0-1 per 1000 ft), 325 = the thousands drum and 326 = the ten-thousands drum,
    -- each 0-1 per ten digits (1000 ft / 10,000 ft / 100,000 ft per turn), and the
    -- hook reads these gauge outputs on device 0.
    -- v1.12 (Toni: the drums read right but RefAlt's reading jumps 1000 ft): drums =
    -- "auto" - RefAlt learns in flight whether the drums turn smoothly with the pointer
    -- or stay on their digit and roll at x900 -> x000 like an odometer (with the smooth
    -- decode an odometer drum reads 1000 ft low from x500 to x899), logs "RefAlt: altimeter
    -- drums look smooth / odometer", and logs the raw values once a minute even with the
    -- callouts off ("RefAlt: altimeter raw 304=... 325=... 326=... (drums ...)").
    altimeterArgs = { 304, 325, 326, drums = "auto" },
    -- v1.12: the slip ball (mainpanel_init.lua ADIslip, arg 302, parameter ADI_SLIP: input -pi..pi
    -- -> output -1..1; what ADI_SLIP is in, and so the arg per degree, is unknown). signs: arg * sign > 0 =
    -- ball to the right. ASSUMED +1 (straight through, input + taken as ball right). Not yet checked in
    -- DCS: the "ball raw" log lines show the arg, for ballThreshold.
    slipBall      = { args = { 302 }, signs = { 1 } },
    stripMap      = { kneeboard = "OH-6A", speed = 90, routeResend = "10728", divFlag = "10716",
                      crew = "Copilot", noRouteText = "No route yet (the Copilot sends it when you are in your aircraft)" },
    hotkeys       = { { config = "autopilotHotkey", action = "autopilot", label = "control" } },   -- v1.11
}

-- player aircraft type -> this profile
function P.match(t)
    return type(t) == "string" and t:upper():find("OH-6A", 1, true) ~= nil
end

-- Sound IDs for the flag bridge (flag 10720 = id), the same numbers as the
-- Mosquito's so the copilot script keeps them. Ids 1, 24 and 25 (bomb run) are unused.
P.soundIds = {
    "bombs_away.ogg",            --  1
    "Turn Left for Track.ogg",   --  2
    "Turn Right for Track.ogg",  --  3
    "Left Pedal Boss.ogg",       --  4
    "Right Pedal Boss.ogg",      --  5
    "alt_on.ogg",                --  6
    "alt_50_high.ogg",           --  7
    "alt_100_high.ogg",          --  8
    "alt_200_high.ogg",          --  9
    "alt_over200_high_1.ogg",    -- 10
    "alt_50_low.ogg",            -- 11
    "alt_100_low.ogg",           -- 12
    "alt_200_low.ogg",           -- 13
    "alt_over200_low_1.ogg",     -- 14
    "spd_on.ogg",                -- 15
    "spd_10_fast.ogg",           -- 16
    "spd_20_fast.ogg",           -- 17
    "spd_over20_fast_1.ogg",     -- 18
    "spd_10_slow.ogg",           -- 19
    "spd_20_slow.ogg",           -- 20
    "spd_over20_slow_1.ogg",     -- 21
    "10_height above.ogg",       -- 22
    "5_height above.ogg",        -- 23
    "prepare_to_drop.ogg",       -- 24
    "drop_now_short.ogg",        -- 25
    "fuel_low.ogg",              -- 26
    "fuel_short.ogg",            -- 27
    "fuel_calc.ogg",             -- 28
    "we_hit.ogg",                -- 29 (v1.02: "we're hit")
    "cp_pedal_right.ogg",        -- 30 (v1.11: sideslip monitor)
    "cp_pedal_left.ogg",         -- 31 (v1.11: sideslip monitor)
}

-- Cockpit device ids (devices.lua of the OH-6A mod: the counter order).
-- v1.35: the ids of the mod in Toni's dcs.log of 16 Dec 2026 ("lua state still
-- active ...": GNS430 1, GNS430_Radio 3, COM1 13 ... AN_ARC_83 17, INTERCOM 18,
-- INTERCOM_INTERFACE 19, SUNVISOR 22). His log of 25 Nov 2026 had an older mod
-- with every radio one higher (COM1 14 ... AN_ARC_83 18, INTERCOM_INTERFACE 20):
-- those ids sent the v1.34 ADF and UHF commands to the wrong devices.
-- ELECTRIC_SYSTEM / EFM_HELPER / KNEEBOARD / HELMET_DEVICE are not in that log
-- and are left out (nothing here drives them).
-- These are only the fallback: the radios read the installed mod's own
-- devices.lua / command_defs.lua at load (Radio\OH6ModDefs.lua) and overwrite
-- this table with them. One table, passed to the radio and the crew-call
-- modules as ctx.devices.
P.devices = {
    WEAPON_SYSTEM = 2, BASIC_INDICATORS = 4,
    ENGINE_INTERFACE = 5, FUEL_INTERFACE = 6, LIGHT_INTERFACE = 7, GUNSIGHT = 8,
    COMPASS = 9, GUNNER = 10, SPECIAL_GEAR = 11, DOORS = 12,
    COM1 = 13, COM2 = 14, AN_ARC_51 = 15, AN_ARC_54 = 16, AN_ARC_83 = 17,
    INTERCOM = 18, INTERCOM_INTERFACE = 19, SUNVISOR = 22,
}

-- OH-6 settings (config["OH-6A"] in DCSCrewConfig.lua)
P.configDefaults = {
    units            = "imperial",        -- v1.10: Settings > Metric/Imperial (this aircraft): "imperial"
                                          -- (ft, lb, kt) or "metric" (m, kg, km/h); distance has its own km / NM
    onlyInOH6        = true,              -- in a mission: window only in an OH-6
    autoLoadNavigator = true,             -- load MIST + the copilot script into missions when in an OH-6
    navigatorFile    = "OH6_CopilotAI.lua",   -- in Mods\Services\DCSCrew\Aircraft\OH-6A
    loadMagVar       = true,              -- magnetic variation hook (Aircraft\OH-6A\MagVar\OH6MagVar.lua)
    stripMapSpeed    = 90,                -- kt, for legs without a planned speed (ASSUMED: normal 40-120 kt, manual p.12)
    terrainsFolder   = "",                -- only if airfield frequencies aren't found: e.g. [[D:\DCS World\Mods\terrains]]
    dfBeaconUnitType = "M 818",
    dfDivertFrequency = 350,              -- divert airfield beacon, kHz (the AN/ARC-83 covers 190-1799 kHz, anarc_83.lua)
    ballThreshold    = 0.12,              -- v1.13: 0.12 (v1.12: 0.25). Toni's dcs.log of 25 Nov 2026: arg 302 only moves 0.2-0.4 for 5-8 deg of slip; slip-ball call threshold, part of the arg's full deflection (0.01-0.99)
    autopilotHotkey  = "Ctrl+Shift+a",   -- v1.11: copilot takes / gives back control ("" = no key)
    -- v1.11: the autopilot (Autopilot\AltHold.lua; its file lists every setting and what is
    -- ASSUMED). Gates (Toni's spec): engage at 40 kt or more, let go below 30 kt; bank 30, pitch 20 deg.
    crewApMinEngageKt = 40, crewApLetGoKt = 30, crewApMaxBankDeg = 30, crewApMaxPitchDeg = 20,
    crewApPitchRangeDeg = 8,              -- pitch target within +-8 deg of the pitch at engage
    crewApLowSpeedKt = 45,                -- below this the nose isn't raised further
    -- gains: ASSUMED, tuned on the stand-in model of test/oh6/autopilot_test.py only.
    -- v1.12 (Toni's first flight: "needs smoothing"): new loops, new keys (the v1.11
    -- crewApAltP ... crewApCyclicRate are removed from the config by P.fixConfig).
    -- Outer: pitch target (deg) = AltKh * alt error (m) - AltKv * vs (m/s) + small integral,
    -- moving 2 deg/s (v1.13; v1.12: 1 deg/s)
    crewApAltKh = 0.3, crewApAltKv = 2.0, crewApAltKi = 0.005, crewApAltIMaxDeg = 2, crewApAltTauS = 1.5,
    crewApPitchTargetRate = 2.0,
    -- Inner: cyclic offset = FF + Kp * error (deg) - Kd * rate (deg/s) + I, +-Authority, CyclicRate per s.
    -- v1.13 (Toni's v1.12 flight: "responding extremely slowly"; the cyclic sat at the
    -- +-0.08 / +-0.05 limits): faster, and FF = PitchFF * (pitch target - engage pitch, deg), about
    -- the 0.04 of cyclic per degree in his log, so the integral only trims. v1.12 values: pitch
    -- 0.012 / 0.012 / 0.003, +-0.08, 0.04/s; roll 0.01 / 0.01 / 0.002, +-0.05, 0.04/s (saved copies
    -- of those defaults are moved to these once by P.fixConfig; values changed by hand are kept)
    crewApPitchKp = 0.03, crewApPitchKd = 0.02, crewApPitchKi = 0.008,
    crewApPitchAuthority = 0.20, crewApPitchCyclicRate = 0.10, crewApPitchFF = 0.04,
    crewApRollKp = 0.02, crewApRollKd = 0.015, crewApRollKi = 0.004,
    crewApRollAuthority = 0.12, crewApRollCyclicRate = 0.10,
    -- v1.13: the copilot freezes the collective at engage (Toni: "maybe the copilot should
    -- take the collective as well and just freeze it in place"); cockpit arg 210 (0..1) sent as
    -- Sign * (2 * arg - 1) on Cmd - ASSUMED (AltHold.lua AXES 8). false = collective stays yours.
    -- v1.14: Cmd 2004 (the OH-6A's Collective axis, iCommandPlaneThrustCommon, its
    -- Input/joystick/default.lua l.405), Sign -1 (thrust axis: -1 = full power, ASSUMED); 2087 /
    -- sign 1 is tried next if 2004 doesn't follow. v1.13: 2087 / 1 (saved copies moved once, below)
    crewApCollectiveHold = true, crewApCollectiveCmd = 2004, crewApCollectiveSign = -1,
    -- v1.35 (Toni, 16 Dec): engaged climbing / sinking faster than CaptureFpm the copilot levels off,
    -- moving the collective for the level-off only (down for a climb, up for a sink; CollRate arg 210/s,
    -- within +-CollAuthority of the engage setting, Kv arg/s per m/s of VS), then freezes it again once
    -- level (|VS| < DoneFpm for LevelS s, or after MaxS s). Pedal feed-forward CollYawFF per arg 210 of
    -- lever move (- = LEFT pedal for more collective, Toni; the size ASSUMED). 0 / false = v1.34.
    crewApCaptureFpm = 200, crewApCaptureDoneFpm = 50, crewApCaptureMaxS = 30, crewApCaptureLevelS = 2,
    crewApCaptureColl = true, crewApCaptureCollKv = 0.02, crewApCaptureCollRate = 0.05,
    crewApCaptureCollAuthority = 0.15, crewApCollYawFF = -0.6,
    -- yaw damper on the pedals (not a heading hold): +-15 % around the pedals at engage
    crewApYawDamper = true, crewApYawBetaP = 0.5, crewApYawBetaI = 0.3, crewApYawDamp = 1.0,
    crewApYawAuthority = 0.15, crewApYawRateLimit = 0.3,
    -- axes: ASSUMED (the OH-6A EFM taking Export axis commands like a joystick)
    crewApPitchCmd = 2001, crewApRollCmd = 2002, crewApYawCmd = 2003,
    crewApPitchSign = 1, crewApRollSign = 1, crewApYawSign = 1,
    -- cockpit arg -> command units: arg 214 shows minus the 2001 command (Toni's dcs.log of
    -- 25 Nov 2026, lines 5639-5710; ASSUMED from that one log)
    crewApPitchArgSign = -1, crewApRollArgSign = 1, crewApYawArgSign = 1,
    crewApSeedFromCockpit = true, crewApResponseCheck = true,
}

-- v1.12: the v1.11 autopilot gains had other meanings; saved copies would
-- override nothing now, so they are taken out of config["OH-6A"]
local OLD_AP_KEYS = { "crewApAltP", "crewApAltD", "crewApAltI", "crewApAltRate", "crewApPitchP", "crewApPitchD",
                      "crewApPitchI", "crewApRollP", "crewApRollD", "crewApRollI", "crewApCyclicRate" }
-- v1.13: the v1.12 default gains (saved into config["OH-6A"] by loadConfig)
-- would keep the v1.12 slowness, so once, each one still at its v1.12 default moves to the
-- new default; a value changed by hand is kept (marker apGainsRev = 2)
local AP_GAINS_V112 = { crewApPitchTargetRate = 1.0, crewApPitchKp = 0.012, crewApPitchKd = 0.012,
                        crewApPitchKi = 0.003, crewApPitchAuthority = 0.08, crewApPitchCyclicRate = 0.04,
                        crewApRollKp = 0.01, crewApRollKd = 0.01, crewApRollKi = 0.002,
                        crewApRollAuthority = 0.05, crewApRollCyclicRate = 0.04 }
function P.fixConfig(view, own)
    local changed = false
    for _, k in ipairs(OLD_AP_KEYS) do
        if own[k] ~= nil then own[k] = nil; changed = true end
    end
    if own.apGainsRev ~= 2 then
        for k, v in pairs(AP_GAINS_V112) do
            if own[k] == v then own[k] = P.configDefaults[k] end
        end
        own.apGainsRev = 2; changed = true
    end
    -- v1.13: the v1.12 default 0.25 was too high for the OH-6A ball (arg 302); once, 0.25 -> 0.12
    if own.ballThresholdRev ~= 2 then
        if own.ballThreshold == 0.25 then own.ballThreshold = 0.12 end
        own.ballThresholdRev = 2; changed = true
    end
    -- v1.14: the v1.13 collective defaults (2087, sign 1; Toni's v1.13 log: 2087 doesn't move the
    -- OH-6A collective) -> 2004, sign -1, once; values changed by hand are kept (marker apCollRev = 2)
    if own.apCollRev ~= 2 then
        if own.crewApCollectiveCmd == 2087 then own.crewApCollectiveCmd = 2004 end
        if own.crewApCollectiveSign == 1 then own.crewApCollectiveSign = -1 end
        own.apCollRev = 2; changed = true
    end
    return changed
end

-- divert beacon frequency (config, kHz) -> Hz
function P.divertHz(f)
    f = f or 350
    return (f < 1e5) and f * 1e3 or f
end

------------------------------------------------------------
-- Stand-alone hook, at hook load: magnetic variation (flags 10710-10714).
------------------------------------------------------------
P.magStatus = "not loaded"
function P.standalone(C, oldHookFile)
    local lfs, log = C.lfs, C.log
    -- log lines say "OH6MagVar hook:" (the UH-1H's say "MagVar:")
    if C.peekConfig("loadMagVar") == false then
        P.magStatus = "off (config)"; log("OH6MagVar hook: not loaded (loadMagVar = false)"); return
    end
    local path = C.dir .. [[MagVar\OH6MagVar.lua]]
    if lfs.attributes(path, "mode") ~= "file" then
        P.magStatus = "missing"; log("OH6MagVar hook: file not found: " .. path); return
    end
    -- v1.20: the module polls only in a running mission with the player in this aircraft
    local function active() return C.inMission() and C.inAircraft() end
    -- (handed over in a global while the file runs: the file is run with dofile)
    local function run(path)
        DCSCREW_MAGVAR_ACTIVE = active
        local ok, err = pcall(dofile, path)
        DCSCREW_MAGVAR_ACTIVE = nil
        if not ok then error(err, 0) end
    end
    local ok, err = pcall(run, path)
    P.magStatus = ok and "loaded" or "error"
    log(ok and "OH6MagVar hook: loaded" or ("OH6MagVar hook: failed: " .. tostring(err)))
end

------------------------------------------------------------
-- The instance: the aircraft modules and their glue
------------------------------------------------------------
function P.create(C)
    local lfs, log, mlog, config = C.lfs, C.log, C.mlog, C.config
    local I = {}
    local radio                  -- Radio\OH6Radios.lua, false if missing
    local radioSet = { sel = "UHF", vecAt = -1e9 }   -- which set the window's frequency box tunes
    local crewCalls              -- Crew\CrewCalls.lua, false if missing
    local autopilot              -- Autopilot\AltHold.lua, false if missing (v1.11)
    local apFlagSent             -- last value of flag 10703 (1 = copilot has control) sent to the mission
    local F = P.flags

    local function voiceFile(file, tag)
        if type(file) == "table" then             -- v1.03: several clips as one line (not dropped half-way)
            local names = {}
            for _, f in ipairs(file) do
                if C.soundExists(f) then names[#names + 1] = f
                else mlog((tag or "voice") .. ": " .. f .. " not in the Sounds folder - skipped") end
            end
            if #names == 0 then return end
            if C.enqueueList then C.enqueueList(names) else for _, f in ipairs(names) do C.enqueue(f) end end
            return
        end
        if C.soundExists(file) then C.enqueue(file)
        else mlog((tag or "voice") .. ": " .. file .. " not in the Sounds folder - text only") end
    end

    local function loadRadio()
        local path = C.dir .. [[Radio\OH6Radios.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("radios: " .. path .. " not found - radio tuning off")
            radio = false
            return
        end
        -- v1.35: the installed mod's own device ids and command numbers
        local defs
        local dpath = C.dir .. [[Radio\OH6ModDefs.lua]]
        if lfs.attributes(dpath, "mode") == "file" then
            local okD, R = pcall(function() return dofile(dpath)({ lfs = lfs, writedir = C.writedir,
                installDir = C.installDir, config = config }) end)
            if okD and type(R) == "table" then
                defs = R
                if R.devices then
                    local moved = {}
                    for name, id in pairs(R.devices) do
                        if P.devices[name] ~= nil and P.devices[name] ~= id then moved[#moved + 1] = name .. " " .. P.devices[name] .. "->" .. id end
                        P.devices[name] = id
                    end
                    table.sort(moved)
                    log("radios: AN_ARC_83 is device " .. tostring(P.devices.AN_ARC_83) .. ", AN_ARC_51 " .. tostring(P.devices.AN_ARC_51)
                        .. (#moved > 0 and (" (built-in ids changed: " .. table.concat(moved, ", ") .. ")") or ""))
                end
                log("radios: " .. tostring(R.note))
            else
                log("radios: OH6ModDefs failed: " .. tostring(R) .. " - built-in device ids used")
            end
        end
        local make = dofile(path)
        radio = make({
            keys = defs and defs.keys, commands = defs and defs.commands,
            lfs = lfs, log = mlog, config = config,
            now = C.modelTime,
            getDevice = C.getDevice, argument = C.cockpitArg,
            Export = C.Export,
            devices = P.devices,
            installDir = C.installDir,
            getTheatre = C.getTheatre,
            mapRadioPath = C.commonDir .. [[Radio\MapRadio.lua]],
            voice = function(file) voiceFile(file, "radios") end,
            tunedVoicePath = C.commonDir .. [[Radio\TunedVoice.lua]],   -- v1.29: "Radio tuned to ..." read-back
            down = C.down,                                               -- v1.29: none when stood down
            say = function(msg, sec) mlog("radios: " .. tostring(msg)); C.outText(msg, sec) end,
            outText = C.outText,
        })
        if not radio.say then radio.say = function(msg, sec) mlog("radios: " .. tostring(msg)); C.outText(msg, sec) end end
        if not radio.label then
            local L = { UHF = "UHF", FM = "FM", ADF = "ADF" }
            radio.label = function(set) return (radio.LABELS and radio.LABELS[set]) or L[set] or tostring(set) end
        end
        log("radio tuning loaded")
    end

    local groundCache = {}
    local function loadCrewCalls()
        local path = C.dir .. [[Crew\CrewCalls.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("crew calls: " .. path .. " not found - crew calls off")
            crewCalls = false
            return
        end
        local make = dofile(path)
        crewCalls = make({
            log = mlog, config = config, saveConfig = C.saveConfig,
            now = C.modelTime,
            argument = C.cockpitArg, getDevice = C.getDevice,
            devices = P.devices,
            selfData = function()
                local E = C.Export()
                if not (E and E.LoGetSelfData) then return nil end
                local ok, d = pcall(E.LoGetSelfData)
                return ok and d or nil
            end,
            export = C.Export,
            voice = function(file, who) voiceFile(file, who or "crew calls") end,
            soundExists = function(file) return C.soundExists(file) end,
            outText = C.outText,
            -- on the ground: the copilot script sets flag 10717 (1 = on the ground,
            -- 2 = in the air, 0 = no unit) every 0.5 s; read at most every 0.5 s
            onGround = function()
                local t = C.now()
                if not groundCache.at or t - groundCache.at >= 0.5 then
                    groundCache.at = t
                    local ok, v = pcall(C.getFlag, F.GROUND)
                    groundCache.v = ok and tonumber(v) or nil
                end
                if groundCache.v == 1 then return true elseif groundCache.v == 2 then return false end
                return nil
            end,
        })
        log("crew calls loaded")
    end

    -- v1.11: the copilot flies (altitude + wings level on the cyclic, yaw damper on the pedals)
    local function loadAutopilot()
        local path = C.dir .. [[Autopilot\AltHold.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("AltHold: " .. path .. " not found - control key off")
            autopilot = false
            return
        end
        local make = dofile(path)
        autopilot = make({
            log = mlog, config = config,
            voice = function(file) voiceFile(file, "AltHold") end,
            now = C.modelTime,                    -- stops in pause
            Export = C.Export,
            argument = C.cockpitArg,              -- cyclic args 214 / 215, pedals 213
            outText = C.outText,
            -- torque / TOT / N1 / rotor in instrument units, from the crew calls' decode
            gauge = function(name)
                if not (crewCalls and crewCalls.decode and crewCalls.GAUGES and crewCalls.GAUGES[name]) then return nil end
                local okA, v = pcall(C.cockpitArg, crewCalls.GAUGES[name].arg)
                if not okA then return nil end
                return crewCalls.decode(name, v)
            end,
        })
        log("control key: hold (altitude + wings level + yaw damper) loaded, hotkey " .. tostring(config.autopilotHotkey))
    end

    function I.load()
        local ok, err = pcall(loadRadio)
        if not ok then radio = false; log("radio load error: " .. tostring(err)) end
        ok, err = pcall(loadCrewCalls)
        if not ok then crewCalls = false; log("crew calls load error: " .. tostring(err)) end
        ok, err = pcall(loadAutopilot)
        if not ok then autopilot = false; log("AltHold load error: " .. tostring(err)) end
    end

    ------------------------------------------------------------
    -- autopilot requests (hotkey, text key "ap"), as the Mosquito's
    ------------------------------------------------------------
    local function autopilotRequest(what)
        if not autopilot then
            log("control request ignored: AltHold module not loaded")
            if C.inMission() then
                C.outText("Copilot: autopilot not available (Autopilot\\AltHold.lua missing - see DCSCrew.log)", 6)
            end
            return
        end
        if what == "off" or (what == "toggle" and autopilot.engaged) then
            autopilot.disengage()
        elseif not C.inMission() then
            log("control: needs a running mission")
        elseif not C.inAircraft() then
            autopilot.say("Copilot: I can only fly the OH-6", 6)
        else
            autopilot.engage()
        end
        if not C.isHidden() then C.updateWindow() end
    end
    function I.hotkey(action)
        if action == "autopilot" then autopilotRequest("toggle") end
    end

    ------------------------------------------------------------
    -- text keys from the copilot script: "radio", "crew", "ap" (v1.11)
    ------------------------------------------------------------
    function I.onText(key, text)
        if key == "ap" then
            log("control request: " .. text)
            autopilotRequest(text)
        elseif key == "radio" then
            log("radio request: " .. text)
            if not radio then
                C.outText("Copilot: radio tuning not available (Radio\\OH6Radios.lua missing - see DCSCrew.log)", 6)
                return
            end
            local cmd, set, a, b = text:match("^(%w+)|?([^|]*)|?([^|]*)|?(.*)$")
            if set == "" then set = radioSet.sel end
            if cmd == "open" then
                C.radioOpen(set)
            elseif cmd == "read" then
                local sets = (set == "ALL") and radio.SETS or { set }
                local parts = {}
                for _, st in ipairs(sets) do
                    local hz = radio.read(st)
                    parts[#parts + 1] = radio.label(st) .. " " .. (hz and radio.format(st, hz) or "off / unreadable")
                end
                radio.say("Copilot: " .. table.concat(parts, ", "), 8)
            elseif cmd == "tune" then
                radio.tune(set, tonumber(a), b ~= "" and b or nil)
            elseif cmd == "af" then
                radio.tuneAirfield(set, tonumber(a), b)
            elseif cmd == "tx" then
                radio.setTransmit(set)
            end
        elseif key == "crew" then
            if crewCalls and crewCalls.toggleAll then
                local on = crewCalls.toggleAll()
                C.outText("Crew calls " .. (on and "ON" or "OFF"), 5)
            else
                C.outText("Copilot: crew calls not available (Crew\\CrewCalls.lua missing - see DCSCrew.log)", 6)
            end
        end
    end

    ------------------------------------------------------------
    -- radar vectors: flag 10719 (copilot script) = airfield id; answer in 10718 =
    -- id * 10 + bits 2 = UHF, 4 = FM (no VHF AM set, bit 1 is never set);
    -- 9 = the airfield has none
    ------------------------------------------------------------
    -- id >= SITE_BASE = a ship / FARP / helipad: the copilot script sends
    -- the mission frequency (kHz above SITE_BASE; 0 = none known -> 9).
    local SITE_BASE = 10000000
    local function siteTuned(khz)
        if khz <= 0 then return 9 end
        local hz, bits = khz * 1000, 0
        for _, it in ipairs({ { "UHF", 2 }, { "FM", 4 } }) do
            local okR, cur = pcall(radio.read, it[1])
            local okO, on = pcall(radio.isOn, it[1])
            if okR and cur and math.abs(cur - hz) <= 5000 and not (okO and on == false) then bits = bits + it[2] end
        end
        return bits
    end
    function radioSet.vecCheck()
        local id = tonumber(C.getFlag(F.VEC_AF)) or 0
        if id <= 0 or not radio then return end
        local st
        if id >= SITE_BASE then st = siteTuned(id - SITE_BASE)
        else st = tonumber(radio.tunedTo(id)) or 9 end
        local v = id * 10 + st
        if v ~= radioSet.vecLast then
            log(id >= SITE_BASE and ("vectors: site on " .. string.format("%.3f", (id - SITE_BASE) / 1000) .. " MHz radio status " .. st)
                or ("vectors: airfield " .. id .. " radio status " .. st))
        end
        radioSet.vecLast = v
        C.setFlag(F.VEC_TUNED, v)
    end
    I.vecCheck = radioSet.vecCheck

    ------------------------------------------------------------
    -- per frame, in a mission (active = in an OH-6)
    ------------------------------------------------------------
    -- flag 10703 for the copilot script: 1 while the copilot has control (sideslip calls quiet)
    local function apFlag()
        local v = (autopilot and autopilot.engaged) and 1 or 0
        if v ~= apFlagSent then
            apFlagSent = v
            pcall(C.setFlag, F.AP, v)
        end
    end

    ------------------------------------------------------------
    -- v1.12: the slip ball for the copilot's sideslip calls. About once a
    -- second (in the aircraft): the first slipBall arg that is off 0 (else the
    -- first readable one) -> flag BALL = 10000 + round(arg * 1000), flag
    -- BALL_CFG = 10000 (sign +1) / 20000 (sign -1) + round(ballThreshold * 1000).
    -- The copilot script reads BALL every 10 s and sets it back to 0.
    ------------------------------------------------------------
    local ball = { at = -1e9 }
    local function ballSend(t, active)
        local B = P.slipBall
        if not (active and B and F.BALL and C.cockpitArg) or t - ball.at < 1 then return end
        ball.at = t
        local raw, sign, arg
        for i, n in ipairs(B.args) do
            local v = C.cockpitArg(n)
            if v then
                if not raw or math.abs(v) > 0.0005 then raw, sign, arg = v, B.signs[i] or 1, n end
                if math.abs(v) > 0.0005 then break end
            end
        end
        if not raw then return end
        if arg ~= ball.arg then
            mlog("slip ball: arg " .. arg .. " (sign " .. sign .. ")"); ball.arg = arg
        end
        raw = math.max(-1, math.min(1, raw))
        local thr = tonumber(config.ballThreshold) or 0.12
        thr = math.max(0.01, math.min(0.99, thr))
        C.inServer(string.format("trigger.action.setUserFlag('%s', %d) trigger.action.setUserFlag('%s', %d)",
            F.BALL, 10000 + math.floor(raw * 1000 + 0.5), F.BALL_CFG, (sign < 0 and 20000 or 10000) + math.floor(thr * 1000 + 0.5)))
    end
    I.ballSend = ballSend

    function I.frame(t, active)
        local okB, errB = pcall(ballSend, t, active)
        if not okB then log("slip ball error: " .. tostring(errB)) end
        if autopilot and autopilot.engaged then
            if not active then
                autopilot.disengage("left the OH-6")
            else
                local okAP, errAP = pcall(autopilot.frame)
                if not okAP then log("control error: " .. tostring(errAP)); pcall(autopilot.disengage, "control error") end
            end
        end
        if autopilot then apFlag() end
        if radio and radio.frame then
            local okRF, errRF = pcall(radio.frame)
            if not okRF then log("radio error: " .. tostring(errRF)) end
        end
        if crewCalls then
            local okC, errC = pcall(crewCalls.frame, active)
            if not okC then log("crew calls error: " .. tostring(errC)) end
        end
        if radio and active and t - radioSet.vecAt >= 1 then
            radioSet.vecAt = t
            local okV, errV = pcall(radioSet.vecCheck)
            if not okV then log("vectors radio check error: " .. tostring(errV)) end
        end
    end

    -- in a mission, in an aircraft no DCSCrew profile is for: no cockpit reads
    function I.leave()
        if autopilot and autopilot.engaged then autopilot.disengage("left the OH-6") end
        if autopilot then apFlag() end
    end

    function I.missionStart()
        ball.at, ball.arg = -1e9, nil
        if radio then pcall(radio.missionStart) end
        if autopilot then pcall(autopilot.missionStart) end
        apFlagSent = nil
        if crewCalls then pcall(crewCalls.missionStart) end
        radioSet.vecLast, radioSet.vecAt = nil, -1e9
    end

    function I.missionStop()
        if radio then pcall(radio.missionStop) end
        if autopilot then pcall(autopilot.missionStop) end
        apFlagSent = nil
        if crewCalls then pcall(crewCalls.missionStop) end
    end

    ------------------------------------------------------------
    -- window
    ------------------------------------------------------------
    function I.statusExtra() return "Mag var: " .. P.magStatus end
    function I.settingsInfo() return "Magnetic variation: " .. P.magStatus end
    function I.statusLines()
        if autopilot and autopilot.engaged then return { "Copilot has control: " .. autopilot.status } end   -- v1.11
        if crewCalls and crewCalls.status then
            local okC, cs = pcall(crewCalls.status)
            if okC and cs and cs ~= "" then return { "Crew calls: " .. cs } end
        end
        return {}
    end

    function I.radioInfo(active)
        if radio and radio.busy() then
            return radio.status
        elseif radio then
            local hz = active and radio.read(radioSet.sel) or nil
            return hz and (radio.label(radioSet.sel) .. " " .. radio.format(radioSet.sel, hz)) or radio.status
        end
        return "radio module not loaded"
    end
    function I.radioSelLabel() return radio and radio.label(radioSet.sel) or radioSet.sel end
    function I.radioSelect(which) radioSet.sel = which end
    function I.radioCycle()
        local sets = radio and radio.SETS or { "UHF", "FM", "ADF" }
        local k = 1
        for i, v in ipairs(sets) do if v == radioSet.sel then k = i end end
        radioSet.sel = sets[k % #sets + 1]
        return "Frequency box tunes: " .. (radio and radio.label(radioSet.sel) or radioSet.sel)
    end
    function I.radioOpenHint()
        return (radio and radio.label(radioSet.sel) or radioSet.sel) .. ": type the frequency (e.g. 251, 30.5, 305) or UHF channel (ch 3), then Enter"
    end
    function I.tuneFromBox(text, inMission)
        if not radio then return "Radio module not loaded (see DCSCrew.log)" end
        local sel = radioSet.sel
        local hz, err = radio.parse(sel, text)
        if not hz then return radio.label(sel) .. ": " .. tostring(err) end
        if not inMission then return radio.label(sel) .. ": needs a running mission" end
        local boxText = radio.format(sel, hz)
        radio.tune(sel, hz)
        return "", boxText
    end

    -- for the tests
    function I.modules() return { radio = radio, crewCalls = crewCalls, radioSet = radioSet, autopilot = autopilot } end
    return I
end

return P
