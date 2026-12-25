----------------------------------------------------------------
-- Aircraft\SA342\profile.lua  (DCSCrew 1.30, Gazelle project - NOT yet tested in DCS)
-- Polychop SA342 Gazelle (DCS type names SA342M, SA342L, SA342Mistral, SA342Minigun: one
-- profile for every variant). A copilot only, the OH-6A's voice (Gemini "algenib"; a French
-- accent was not easy, ASSUMED fine for Toni) and the OH-6A's clips where the words are the same.
-- SANDBOX-FIRST (Toni, 15 Dec 2026): sandboxFirst = true - the crew always runs in the
-- Common\Client sandbox (LoGet* / LoSetCommand / GetDevice tuning / Export world objects /
-- onRadioMessage ATC contact), in single player and as the host as well as an MP client.
-- No mission-environment code of its own: no net.dostring_in('mission') crew, no F10 menu or
-- trigger text. v1.36 (Toni's v1.35 log): in single player / as host the mission bridge
-- (Common\Client\MissionBridge.lua) is up for the Gazelle too - F10 marks (TGT / LZ / DF),
-- Divert Beacon, ADF to DF Mark, Signal Flares and "We're hit" / "Taking fire" work through it.
-- MP client / protected mission: no bridge, those items say "not available". ASSUMED, not tested in DCS.
-- Made from the OH-6A profile. Features as the OH-6A: copilot nav, DCT Waypoint / Marker, divert,
-- radar vectors, strip map, radio tuning with the v1.29 read-back, magnetic variation, crew calls
-- (radar-altimeter height callouts, drift / hover calls, torque / T4 / NG / rotor limits), km/NM
-- and Metric/Imperial. NEW: hover hold (Hover\HoverHold.lua, Toni's spec of 15 Dec 2026) - the
-- copilot holds the ground position, the height above the ground at the hover point and the
-- heading; wheel / menu "Hover" (Hover Control / Move Up / Move Down / Turn Left / Turn Right; v1.38: Hover Control first) and a
-- top-level "Control". "Control" is the only way control comes back (no hotkey, no pilot-override).
--
-- Modules (this folder): SA342_CopilotAI.lua (copilot script, run in the client sandbox; made from
--   the OH-6A's by tools/port_sa342_from_oh6.py), Radio\SA342Radios.lua (VHF AM TRA 6031,
--   UHF TRT/TRA 6032, FM TRC 9600 / PR4G presets, ADF / radio compass), Crew\CrewCalls.lua,
--   MagVar\SA342MagVar.lua (stand-alone hook, client route only), Hover\HoverHold.lua.
-- v1.31 (Toni's first hover-hold test, not yet tested in DCS): hover gates GS < 6 kt, |VS| <
--   200 fpm (were 3 / 100); P.fixConfig moves saved copies of 3 / 100 to 6 / 200 once (hoverRev = 1).
-- v1.32 (not yet tested in DCS): the Hover submenu item is "Hover Control", the top level is
--   "Control - Level Flt" (wheel: "Control Lvl Flt") - the copilot's Level Flt (altitude + wings
--   level, the OH-6A AltHold port). Either item hands back whichever hold is active. The magnetic
--   brake (FMAG) is switched off at engage / back on at handback (the hover ctx gets C.getDevice).
-- Flags 11701-12531 (the OH-6A's 10701-11531 + 1000); in the sandbox they are client-world flags.
----------------------------------------------------------------
local P = {
    key           = "SA342",               -- config["SA342"], log tag [SA342]
    label         = "Gazelle",             -- "Aircraft: ... (Gazelle)", "not in a Gazelle"
    order         = 5,                     -- after the OH-6A (4)
    crew          = "Copilot",
    windowTitle   = "Copilot",
    sandboxFirst  = true,                  -- Toni, 15 Dec 2026: client/sandbox mode in SP / host / client
    missionVersion = "1.00",
    loadErrorLabel = "copilot script",
    voiceGlobal   = "SA342CREW_VOICE",
    dfGlobal      = "SA342CREW_DF",
    dfUnitType    = "M 818",
    missionGlobal = "SA342_COPILOT_LOADED",
    verFormat     = "v%d.%02d ",
    flags = { SOUND = "11720", MIST = "11722", NAV = "11723", PRESENT = "11725", NAVVER = "11726",
              TEXT_ACK = "11729", TEXT_SEQ = "11730", TEXT_LEN = "11731",
              MENU_CMD = "11721", MENU_RESEND = "11724",
              VEC_TUNED = "11718", VEC_AF = "11719", RESCAN = "11715", UNITS = "11702", GROUND = "11717", BALL = "11704", BALL_CFG = "11705",
              AP = "11703" },   -- 1 = the copilot has control (hover hold; his sideslip calls are quiet)
    textData      = 11732,
    flagTest      = { id = 26, expect = "fuel low" },
    only          = { key = "onlyInSA342", missionOnly = true },
    -- no altimeterArgs: the Gazelle's height callouts use the radar altimeter (Crew\CrewCalls.lua)
    -- the slip ball: HA_bille, arg 20 (arg_int.lua l.25, mainpanel_init.lua Bille_HA -1..1). ASSUMED
    -- + = ball right (sign 1); the "ball raw" log lines show the arg, for ballThreshold.
    slipBall      = { args = { 20 }, signs = { 1 } },
    stripMap      = { kneeboard = "SA342M", speed = 100, routeResend = "11728", divFlag = "11716",
                      crew = "Copilot", noRouteText = "No route yet (the Copilot sends it when you are in your aircraft)" },
    hotkeys       = {},   -- Toni: "Control" from the wheel / menu only
}

-- player aircraft type -> this profile (SA342M, SA342L, SA342Mistral, SA342Minigun)
function P.match(t)
    return type(t) == "string" and t:upper():find("SA342", 1, true) ~= nil
end

-- Sound IDs for the flag bridge (flag 11720 = id): the OH-6A's list (the copilot script keeps them)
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

-- Cockpit device ids (the Gazelle's devices.lua; the ones DCSCrew uses)
P.devices = {
    AM_RADIO = 5, AUTOPILOT = 7, CONTROLS = 8, FLIGHT_CONTROLS = 9, TORQUE = 16,
    RADAR_ALTIMETER = 17, ADF = 20, FM_RADIO = 27, UHF_RADIO = 30, SYNC_CONTROLS = 35,
}

-- Gazelle settings (config["SA342"] in DCSCrewConfig.lua)
P.configDefaults = {
    units            = "imperial",        -- Settings > Metric/Imperial (this aircraft): as the OH-6A (ft, lb, kt);
                                          -- the Gazelle's own gauges are metric: one click in Settings
    onlyInSA342      = true,              -- in a mission: window only in a Gazelle
    autoLoadNavigator = true,             -- load the copilot script into the client sandbox when in a Gazelle
    navigatorFile    = "SA342_CopilotAI.lua",   -- in Mods\Services\DCSCrew\Aircraft\SA342
    loadMagVar       = true,              -- magnetic variation (Aircraft\SA342\MagVar\SA342MagVar.lua)
    stripMapSpeed    = 100,               -- kt, for legs without a planned speed (ASSUMED Gazelle cruise ~110-120 kt)
    terrainsFolder   = "",
    dfBeaconUnitType = "M 818",           -- unused: through the mission bridge the beacon is a point transmitter (no truck)
    dfDivertFrequency = 350,              -- kHz, v1.36: the divert beacon through the mission bridge (Gazelle ADF: ASSUMED < 1000 kHz fine)
    ballThreshold    = 0.4,               -- slip-ball call threshold, part of arg 20's full deflection. v1.44 (Toni): 0.4. v1.37: 0.24, double the
                                          -- OH-6A's 0.12 - "very sensitive and difficult to fly accurately ... more lenient"
    -- hover hold (Hover\HoverHold.lua: its header lists every setting and what is ASSUMED);
    -- crewHover* keys left out here take the module's defaults
    crewHoverMaxGsKt = 6, crewHoverMaxVsFpm = 200, crewHoverMaxAglFt = 700,   -- v1.31 (v1.30: 3 / 100); v1.35: 700 ft (was 150, Toni: beside a hill, cliff or building)
    crewHoverMaxTargetFt = 700,           -- v1.35 (was 200)
    crewHoverStepFt = 10, crewHoverStepDeg = 10,
}

-- v1.31, once: the v1.30 hover gates 3 kt / 100 fpm saved in the config become 6 / 200 (Toni);
-- values changed by hand are kept
-- v1.35, once: the hover height limits 150 / 200 ft saved in the config become 700 / 700 ft (Toni)
-- v1.37, once: the slip-ball threshold 0.12 saved in the config (the v1.30-v1.36 default) becomes 0.24 (Toni:
-- more lenient for the Gazelle); any other value is kept (marker ballThresholdRev = 1)
-- v1.44, once: a saved 0.12 or 0.24 becomes 0.4 (Toni, 20 Dec); any other value is kept (ballThresholdRev = 2)
function P.fixConfig(view, own)
    local changed = false
    local rev = tonumber(own.hoverRev) or 0
    if rev < 2 then
        if rev < 1 then
            if view.crewHoverMaxGsKt == 3 then own.crewHoverMaxGsKt = 6 end
            if view.crewHoverMaxVsFpm == 100 then own.crewHoverMaxVsFpm = 200 end
        end
        if view.crewHoverMaxAglFt == 150 then own.crewHoverMaxAglFt = 700 end
        if view.crewHoverMaxTargetFt == 200 then own.crewHoverMaxTargetFt = 700 end
        own.hoverRev = 2
        changed = true
    end
    if (tonumber(own.ballThresholdRev) or 0) < 2 then
        if view.ballThreshold == 0.12 or view.ballThreshold == 0.24 then own.ballThreshold = 0.4 end
        own.ballThresholdRev = 2
        changed = true
    end
    return changed
end

-- divert beacon frequency (config, kHz) -> Hz (v1.36: the divert beacon through the mission bridge)
function P.divertHz(f)
    f = f or 350
    return (f < 1e5) and f * 1e3 or f
end

------------------------------------------------------------
-- Stand-alone hook, at hook load: magnetic variation (client route only, no mission code)
------------------------------------------------------------
P.magStatus = "not loaded"
function P.standalone(C, oldHookFile)
    local lfs, log = C.lfs, C.log
    if C.peekConfig("loadMagVar") == false then
        P.magStatus = "off (config)"; log("SA342MagVar hook: not loaded (loadMagVar = false)"); return
    end
    local path = C.dir .. [[MagVar\SA342MagVar.lua]]
    if lfs.attributes(path, "mode") ~= "file" then
        P.magStatus = "missing"; log("SA342MagVar hook: file not found: " .. path); return
    end
    local function active() return C.inMission() and C.inAircraft() end
    local function run(path)
        DCSCREW_MAGVAR_ACTIVE = active
        local ok, err = pcall(dofile, path)
        DCSCREW_MAGVAR_ACTIVE = nil
        if not ok then error(err, 0) end
    end
    local ok, err = pcall(run, path)
    P.magStatus = ok and "loaded" or "error"
    log(ok and "SA342MagVar hook: loaded" or ("SA342MagVar hook: failed: " .. tostring(err)))
end

------------------------------------------------------------
-- The instance: the aircraft modules and their glue
------------------------------------------------------------
function P.create(C)
    local lfs, log, mlog, config = C.lfs, C.log, C.mlog, C.config
    local I = {}
    local radio                  -- Radio\SA342Radios.lua, false if missing
    local radioSet = { sel = "VHF", vecAt = -1e9 }   -- which set the window's frequency box tunes
    local crewCalls              -- Crew\CrewCalls.lua, false if missing
    local hover                  -- Hover\HoverHold.lua, false if missing
    local nadir                  -- Nav\SA342Nadir.lua (v1.35: Radio > NADIR to Current), false if missing
    local viviane                -- Nav\SA342Viviane.lua (v1.39: Viviane heading probe, log only), false if missing
    local apFlagSent             -- last value of flag 11703 (1 = copilot has control) sent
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
        local path = C.dir .. [[Radio\SA342Radios.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("radios: " .. path .. " not found - radio tuning off")
            radio = false
            return
        end
        local make = dofile(path)
        radio = make({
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
            local L = { VHF = "VHF AM", UHF = "UHF", FM = "FM", ADF = "ADF" }
            radio.label = function(set) return (radio.LABELS and radio.LABELS[set]) or L[set] or tostring(set) end
        end
        log("radio tuning loaded")
    end

    -- v1.35: Radio > NADIR to Current (text key "nadir": set|lat|lon|name) - the copilot keys BUT 9
    local function loadNadir()
        local path = C.dir .. [[Nav\SA342Nadir.lua]]
        if lfs.attributes(path, "mode") ~= "file" then log("NADIR: " .. path .. " not found - NADIR to Current off"); nadir = false; return end
        nadir = dofile(path)({
            log = mlog, config = config, now = C.modelTime, getDevice = C.getDevice, argument = C.cockpitArg,
            Export = C.Export, devices = P.devices,
            say = function(msg, sec) mlog("NADIR: " .. tostring(msg)); C.outText(msg, sec) end,
            voice = function(file) voiceFile(file, "NADIR") end,
        })
        log("NADIR to Current loaded")
    end

    -- v1.39 (Toni, 18 Dec): the Viviane heading probe - log lines only ("Gazelle: viviane probe:")
    local function loadViviane()
        local path = C.dir .. [[Nav\SA342Viviane.lua]]
        if lfs.attributes(path, "mode") ~= "file" then log("Viviane probe: " .. path .. " not found - probe off"); viviane = false; return end
        viviane = dofile(path)({ log = mlog, config = config, now = C.modelTime, Export = C.Export,
            argument = C.cockpitArg })   -- v1.40: probe v0.02 also watches the cockpit arguments
        log("Viviane / Athos probe v" .. tostring(viviane.VERSION) .. " loaded (log only)")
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
            -- on the ground: the copilot script sets flag 11717 (1 = on the ground,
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

    -- the hover hold (Toni's spec, 15 Dec 2026)
    local function loadHover()
        local path = C.dir .. [[Hover\HoverHold.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("HoverHold: " .. path .. " not found - hover hold off")
            hover = false
            return
        end
        local make = dofile(path)
        hover = make({
            log = mlog, config = config,
            voice = function(file) voiceFile(file, "HoverHold") end,
            now = C.modelTime,                    -- stops in pause
            Export = C.Export,
            argument = C.cockpitArg,              -- stick 74 / 71, pedals 266, collective 104
            getDevice = C.getDevice,              -- trimmer branch: CONTROLS (8) trimmer, AUTOPILOT (7) FMAG
            outText = C.outText,
            -- torque %, T4, NG ("n1"), rotor rpm, radar altimeter, from the crew calls' decode
            gauge = function(name)
                if not (crewCalls and crewCalls.decode and crewCalls.GAUGES and crewCalls.GAUGES[name]) then return nil end
                local okA, v = pcall(C.cockpitArg, crewCalls.GAUGES[name].arg)
                if not okA then return nil end
                return crewCalls.decode(name, v)
            end,
            onGround = function()
                local okG, v = pcall(C.getFlag, F.GROUND)
                v = okG and tonumber(v) or nil
                if v == 1 then return true elseif v == 2 then return false end
                return nil
            end,
        })
        log("hover hold loaded (wheel / menu Hover, Hover Control and Control - Level Flt)")
    end

    function I.load()
        local ok, err = pcall(loadRadio)
        if not ok then radio = false; log("radio load error: " .. tostring(err)) end
        ok, err = pcall(loadCrewCalls)
        if not ok then crewCalls = false; log("crew calls load error: " .. tostring(err)) end
        ok, err = pcall(loadHover)
        if not ok then hover = false; log("HoverHold load error: " .. tostring(err)) end
        ok, err = pcall(loadNadir)
        if not ok then nadir = false; log("NADIR load error: " .. tostring(err)) end
        ok, err = pcall(loadViviane)
        if not ok then viviane = false; log("Viviane probe load error: " .. tostring(err)) end
    end

    ------------------------------------------------------------
    -- hover requests (text key "hover": toggle / up / down / left / right)
    ------------------------------------------------------------
    local function hoverRequest(what)
        if not hover then
            log("hover request ignored: HoverHold module not loaded")
            if C.inMission() then
                C.outText("Copilot: hover hold not available (Hover\\HoverHold.lua missing - see DCSCrew.log)", 6)
            end
            return
        end
        -- v1.39 (Toni, 18 Dec): "request" = Hover in the main menu - Hover Control's request when the
        -- copilot hasn't got control; when he has, nothing (the Hover page just opens)
        if what == "request" then
            if hover.engaged then log("hover: main menu Hover - copilot already has control, page only"); return end
            what = "toggle"
        end
        local ctl = what == "toggle" or what == "level"   -- Hover Control / Control - Level Flt (v1.32)
        if ctl and hover.engaged then
            hover.command(what)
        elseif not C.inMission() then
            log("hover: needs a running mission")
        elseif ctl and not C.inAircraft() then
            hover.say("Copilot: I can only fly the Gazelle", 6)
        else
            hover.command(what)
        end
        if not C.isHidden() then C.updateWindow() end
    end
    function I.hotkey(action) end   -- no hotkeys (Toni: Control from the wheel / menu only)

    -- v1.39 (Toni, 18 Dec): Hover in the main menu = Hover Control's request (same gates and calls), and
    -- the Hover page opens in the same step (the core opens it). Handing back stays on the Control menu.
    function I.onSubmenu(name, top)
        if top and name == "Hover" then
            log("hover request: request (main menu Hover)")
            hoverRequest("request")
        end
    end

    ------------------------------------------------------------
    -- text keys from the copilot script: "radio", "crew", "hover"
    ------------------------------------------------------------
    function I.onText(key, text)
        if key == "hover" then
            log("hover request: " .. text)
            hoverRequest(text)
        elseif key == "radio" then
            log("radio request: " .. text)
            if not radio then
                C.outText("Copilot: radio tuning not available (Radio\\SA342Radios.lua missing - see DCSCrew.log)", 6)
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
        elseif key == "nadir" then                     -- v1.35: only from the menu item, never automatic
            log("NADIR request: " .. text)
            if not nadir then C.outText("Copilot: NADIR to Current not available (Nav\\SA342Nadir.lua missing - see DCSCrew.log)", 6); return end
            local lat, lon, name = text:match("^set|([^|]*)|([^|]*)|?(.*)$")
            if not C.inMission() or not C.inAircraft() then log("NADIR: needs a running mission in the Gazelle"); return end
            nadir.request(tonumber(lat), tonumber(lon), name)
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
    -- radar vectors: flag 11719 (copilot script) = airfield id; answer in 11718 =
    -- id * 10 + bits 1 = VHF AM, 2 = UHF, 4 = FM; 9 = the airfield has none
    ------------------------------------------------------------
    -- id >= SITE_BASE = a ship / FARP / helipad: the copilot script sends
    -- the mission frequency (kHz above SITE_BASE; 0 = none known -> 9).
    local SITE_BASE = 10000000
    local function siteTuned(khz)
        if khz <= 0 then return 9 end
        local hz, bits = khz * 1000, 0
        for _, it in ipairs({ { "VHF", 1 }, { "UHF", 2 }, { "FM", 4 } }) do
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
    -- per frame, in a mission (active = in a Gazelle)
    ------------------------------------------------------------
    -- flag 11703 for the copilot script: 1 while the copilot has control (sideslip calls quiet)
    local function apFlag()
        local v = (hover and hover.engaged) and 1 or 0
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
        local thr = tonumber(config.ballThreshold) or 0.4    -- v1.44 (Toni): 0.4 (v1.37: 0.24)
        thr = math.max(0.01, math.min(0.99, thr))
        C.inServer(string.format("trigger.action.setUserFlag('%s', %d) trigger.action.setUserFlag('%s', %d)",
            F.BALL, 10000 + math.floor(raw * 1000 + 0.5), F.BALL_CFG, (sign < 0 and 20000 or 10000) + math.floor(thr * 1000 + 0.5)))
    end
    I.ballSend = ballSend

    function I.frame(t, active)
        local okB, errB = pcall(ballSend, t, active)
        if not okB then log("slip ball error: " .. tostring(errB)) end
        if hover and (hover.engaged or hover.watching) then
            if not active then
                hover.disengage("you left the Gazelle", true)
            else
                local okH, errH = pcall(hover.frame)
                if not okH then log("hover hold error: " .. tostring(errH)); pcall(hover.disengage, "hover hold error (see DCSCrew.log)") end
            end
        end
        if hover then apFlag() end
        if nadir and active then
            local okN, errN = pcall(nadir.frame)
            if not okN then log("NADIR error: " .. tostring(errN)); pcall(nadir.missionStop) end
        end
        if viviane and active then
            local okV, errV = pcall(viviane.frame)
            if not okV then log("Viviane probe error: " .. tostring(errV)); viviane = false end
        end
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
        if hover and (hover.engaged or hover.watching) then hover.disengage("you left the Gazelle", true) end
        if hover then apFlag() end
    end

    function I.missionStart()
        ball.at, ball.arg = -1e9, nil
        if radio then pcall(radio.missionStart) end
        if nadir then pcall(nadir.missionStart) end
        if viviane then pcall(viviane.missionStart) end
        if hover then pcall(hover.missionStart) end
        apFlagSent = nil
        if crewCalls then pcall(crewCalls.missionStart) end
        radioSet.vecLast, radioSet.vecAt = nil, -1e9
    end

    function I.missionStop()
        if radio then pcall(radio.missionStop) end
        if nadir then pcall(nadir.missionStop) end
        if viviane then pcall(viviane.missionStop) end
        if hover then pcall(hover.missionStop) end
        apFlagSent = nil
        if crewCalls then pcall(crewCalls.missionStop) end
    end

    ------------------------------------------------------------
    -- window
    ------------------------------------------------------------
    function I.statusExtra() return "Mag var: " .. P.magStatus end
    function I.settingsInfo() return "Magnetic variation: " .. P.magStatus end
    function I.statusLines()
        if hover and hover.engaged then return { "Copilot has control: " .. hover.status } end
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
        local sets = radio and radio.SETS or { "VHF", "UHF", "FM", "ADF" }
        local k = 1
        for i, v in ipairs(sets) do if v == radioSet.sel then k = i end end
        radioSet.sel = sets[k % #sets + 1]
        return "Frequency box tunes: " .. (radio and radio.label(radioSet.sel) or radioSet.sel)
    end
    function I.radioOpenHint()
        return (radio and radio.label(radioSet.sel) or radioSet.sel) .. ": type the frequency (e.g. 124.5, 251, 30.5, 305) or FM preset (ch 3), then Enter"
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
    function I.modules() return { radio = radio, crewCalls = crewCalls, radioSet = radioSet, hover = hover } end
    return I
end

return P
