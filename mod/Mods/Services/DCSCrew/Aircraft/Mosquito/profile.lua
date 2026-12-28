----------------------------------------------------------------
-- Aircraft\Mosquito\profile.lua  (DCSCrew v1.07)
-- v1.09: flag UNITS = 7702 (Settings > Metric/Imperial: 1 imperial, 2 metric),
--        config units (default "imperial").
-- v1.23: Navigator v3.30 (the "Add beacon sound" hint names the new Mods\Services path).
-- v1.21: Navigator v3.29 (radar vectors need an ATC contact instead of the radio check).
-- v1.19: Navigator v3.28 (TGT marks: also with the word inside; best rank, then newest; the script's own marks never count).
-- v1.17: T1154 v0.27 gets ctx.voice (radio_warming_up.ogg with the warm-up texts); Navigator v3.27 unchanged.
-- v1.16: Navigator v3.27 (Bomb Run keeps the target you're steering to; "Target..."/"TGT..." names for markers and waypoints).
-- v1.12: Navigator v3.26 (route line "m" for the automatic strip map, divert flag value 2).
-- v1.07: Navigator v3.24.
-- v1.05: Navigator v3.23.
-- v1.02: RESCAN flag 7715, sound id 29 we_hit.ogg, "Enter R1155" sets the
--   window's frequency box back to the R1155, R1155 gets Common\Radio\MapRadio.lua.
-- DH.98 Mosquito FB Mk VI: the AI navigator. Everything here is what
-- MosquitoCrew v0.44 did; the shared core (Scripts\Hooks\DCSCrew_hook.lua)
-- calls it through the fields and the instance functions below.
--
-- Modules (this folder): Mosquito_NavigatorAI.lua (mission script, v3.21),
--   Radio\R1155.lua + Radio\T1154.lua (radio tuning), Autopilot\AltHold.lua
--   (navigator takes control), Fuel\Tanks.lua (tank warnings),
--   MosquitoAuto\ (bomb panel + magnetic variation, stand-alone hooks).
-- Flags 7701-8531 (see the MosquitoCrew v0.44 hook header).
----------------------------------------------------------------
local P = {
    key           = "Mosquito",            -- config.Mosquito, log tag [Mosquito]
    label         = "Mosquito",            -- "Aircraft: ... (Mosquito)", "not in a Mosquito"
    order         = 1,                     -- v1.08: profile order (default profile before entering an aircraft)
    crew          = "Navigator",           -- menu title, log lines ("Navigator menu received")
    -- Middle Way release 1 (15 Dec 2026, not yet tested in DCS): what single player / the host loses when
    -- DCS Options > Special > DCSCrew "Crew runs in" is Sandbox (the crew in the client world, Common\Client).
    -- Shown once in the crew window (status line) and the message box when the mode starts, and logged.
    -- short = the crew-window status line, text = the message / log. Checked against the crew script's
    -- mission-only calls (trigger.action.markTo* / radioTransmission / signalFlare, S_EVENT_HIT / SHOT /
    -- SHOOTING_START / MARK_*, Unit.getLife, mist.dynAdd) and Common\Client\ClientWorld.lua's stand-ins.
    -- Middle Way release 2 (16 Dec 2026): bridge = true: back with the single-player mission bridge (release 2), left out of the note then.
    -- Toni, 16 Dec: hit / shot events go through the bridge too; crew texts in the DCSCrew message box are not a loss (no entry).
    sandboxLosses = {
        { bridge = true, short = "F10 marks", text = "F10 map marks: DCT Marker (IP / TGT / LZ / PZ / HOME marks), DF<freq> marks, and the marks the Navigator draws (Nearest, AUTO TARGET). The waypoint box and the F10 point key still work" },
        { bridge = true, short = "DF beacons", text = "DF beacons: Nearest > Divert Beacon and Radio > R1155 to DF Mark (Nearest > Tune Radios > R1155 to Beacon tunes the map's NDB within 5 NM of the divert field instead)" },
        { bridge = true, short = "flares", text = "Nearest > Signal Flares" },
        { bridge = true, short = "hit call", text = "the \"We're hit\" call (no hit events)" },
        { bridge = true, short = "gunfire calls", text = "\"Taking fire\" for gunfire, AAA and hits (missiles closing on you are still called while object export is on)" },
        { bridge = true, short = "bomb reports", text = "bomb impact reports (no shot event for your bombs)" },
        { short = "captures", text = "airfields captured during the mission (sides as at mission start)" },
    },
    windowTitle   = "Navigator",
    missionVersion = "3.30",
    loadErrorLabel = "Navigator",
    oldName       = "MosquitoCrew",
    oldHook       = "MosquitoCrew_hook.lua",
    oldConfig     = "MosquitoCrewConfig.lua",
    voiceGlobal   = "MOSQUITOCREW_VOICE",  -- MosquitoAuto says "bomb panel set up complete" through it
    dfGlobal      = "MOSQUITOCREW_DF",
    dfUnitType    = "Bedford_MWD",
    missionGlobal = "MOSQUITO_NAVIGATOR_LOADED",
    verFormat     = "v%d.%d ",
    flags = { SOUND = "7720", MIST = "7722", NAV = "7723", PRESENT = "7725", NAVVER = "7726",
              TEXT_ACK = "7729", TEXT_SEQ = "7730", TEXT_LEN = "7731",
              MENU_CMD = "7721", MENU_RESEND = "7724", CUE = "7727", BOMBRUN = "7717",
              VEC_TUNED = "7718", VEC_AF = "7719", RESCAN = "7715", UNITS = "7702",
              BOMBS_AWAY = "7703" },   -- v1.51: 1 = the bomb count dropped (bombs released)
    textData      = 7732,
    flagTest      = { id = 1, expect = "bombs away" },
    only          = { key = "onlyInMosquito", missionOnly = false },
    stripMap      = { kneeboard = "MosquitoFBMkVI", speed = 240, routeResend = "7728", divFlag = "7716",
                      crew = "Navigator", noRouteText = "No route yet (Navigator v2.9 sends it when you are in your aircraft)" },
    hotkeys       = { { config = "autopilotHotkey", action = "autopilot", label = "control" } },
}

-- player aircraft type -> this profile
function P.match(t)
    return type(t) == "string" and t:lower():find("mosquito", 1, true) ~= nil
end

-- Sound IDs for the flag bridge (flag 7720 = id). Append new lines at the end.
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
    "prepare_to_drop.ogg",       -- 24 (drop cue, normally timed via flag 7727)
    "drop_now_short.ogg",        -- 25
    "fuel_low.ogg",              -- 26
    "fuel_short.ogg",            -- 27
    "fuel_calc.ogg",             -- 28
    "we_hit.ogg",                -- 29 (v1.02: "we're hit")
}

-- Mosquito settings (config.Mosquito in DCSCrewConfig.lua). The shared ones
-- (hotkeys, volume, menu keys, strip-map files, DF beacon sound...) are in the core.
P.configDefaults = {
    units            = "imperial",        -- v1.09: Settings > Metric/Imperial (this aircraft): "imperial"
                                          -- (ft, lb, kt) or "metric" (m, kg, km/h); distance has its own km / NM
    onlyInMosquito   = false,            -- true = window and keys only in a Mosquito
    autoLoadNavigator = true,            -- load MIST + Navigator into missions when in a Mosquito
    navigatorFile    = "Mosquito_NavigatorAI.lua",  -- in Mods\Services\DCSCrew\Aircraft\Mosquito
    loadMosquitoAuto = true,             -- bomb panel + magnetic variation (Aircraft\Mosquito\MosquitoAuto)
    stripMapSpeed    = 240,              -- kt, for legs without a planned speed
    r1155SeatSwitch  = true,             -- move to the navigator's seat while tuning the R1155 (its controls need it)
    fuelTankWarnings = true,             -- warn when a fuel tank runs low (from the cockpit gauges)
    fuelTankLow      = { inner = 25, outer = 10, centre = 8, longRange = 8 },   -- gallons per tank
    fuelTankLowDelay = 10,               -- seconds a tank must read low before the warning
    fuelTankArmFraction = 0.2,           -- a tank must first hold this part of full scale (10 s)
    t1154PowerAndMode = true,            -- T1154: L.T./H.T. ON and S5 STD-BI -> TUNE before tuning, R/T after; false = leave them
    t1154WarmUpS     = 95,               -- T1154 warm-up from L.T./H.T. ON, seconds (0 = don't wait)
    r1155TerrainsFolder = "",            -- only if airfield frequencies aren't found: e.g. [[D:\DCS World\Mods\terrains]]
    dfBeaconUnitType = "Bedford_MWD",    -- DF<freq> marks spawn a Bedford truck
    dfDivertFrequency = 5.5,             -- divert airfield beacon: kc/s (72 and up) or Mc/s (up to 19.1)
    autopilotHotkey  = "Ctrl+Shift+a",   -- navigator takes / gives back control ("" = no key)
}

-- a fresh install (no old MosquitoCrewConfig.lua): the v0.25 key change is already done
function P.freshConfig(own)
    own.keysV25 = true
end

-- the MosquitoCrew v0.25 / v0.11 one-time fixes, on this aircraft's settings
function P.fixConfig(view, own)
    local changed = false
    if not view.keysV25 then   -- v0.25, once: the old default Space becomes W (a later "space" is kept)
        if view.navKeySelect == "space" then own.navKeySelect = "w" end
        own.keysV25, changed = true, true
    end
    if view.dfDivertFrequency == 350 then own.dfDivertFrequency = 5.5; changed = true end   -- v0.11 default
    return changed
end

-- divert beacon frequency (config) -> Hz: Mc/s up to 19.1, kc/s from 72
function P.divertHz(f)
    f = f or 5.5
    return (f <= 19.1) and f * 1e6 or ((f >= 72 and f < 1e5) and f * 1e3 or f)
end

-- after the Navigator answered: an old one in the mission plays its own voice lines
function P.loadNote(n, v, ver, log)
    if n == 2 and v and v > 0 and v < 205 then   -- older than 2.5
        log("note: the mission loaded an older Navigator (" .. ver .. ") - voice lines still come from the .miz;" ..
            " replace Scripts\\Mosquito_NavigatorAI.lua with v2.5 or remove the mission's DO SCRIPT")
    end
end

------------------------------------------------------------
-- Stand-alone hooks, at hook load: MosquitoAuto (bomb panel, flag 7701) and
-- MosquitoMagVar (flags 7710-7714) from Aircraft\Mosquito\MosquitoAuto\. If the
-- old Hooks\MosquitoAuto_Loader.lua (or the old MosquitoCrew hook, which loads
-- them too) is installed, that one is left in charge so the bomb panel
-- switches aren't pressed twice.
------------------------------------------------------------
P.autoStatus = "not loaded"
function P.standalone(C, oldHookFile)
    local lfs, log = C.lfs, C.log
    if C.peekConfig("loadMosquitoAuto") == false then
        P.autoStatus = "off (config)"
        log("MosquitoAuto: not loaded (loadMosquitoAuto = false)")
        return
    end
    local OLD_LOADER = C.writedir .. [[Scripts\Hooks\MosquitoAuto_Loader.lua]]
    if lfs.attributes(OLD_LOADER, "mode") == "file" then
        P.autoStatus = "old MosquitoAuto hook"
        log("MosquitoAuto: the old " .. OLD_LOADER .. " is installed - leaving it in charge," ..
            " built-in copy not loaded. Delete it (and Hooks\\MosquitoAuto) to use the built-in one.")
        return
    end
    if oldHookFile then
        P.autoStatus = "old MosquitoCrew hook"
        log("MosquitoAuto: the old MosquitoCrew hook is installed and loads its own copy - built-in copy not loaded")
        return
    end
    local AUTO_DIR = C.dir .. [[MosquitoAuto\]]
    -- v1.20: the module polls only in a running mission with the player in this aircraft
    local function active() return C.inMission() and C.inAircraft() end
    -- (handed over in a global while the file runs: the file is run with dofile)
    local function run(path)
        DCSCREW_MAGVAR_ACTIVE = active
        local ok, err = pcall(dofile, path)
        DCSCREW_MAGVAR_ACTIVE = nil
        if not ok then error(err, 0) end
    end
    local missing = {}
    for _, name in ipairs({ "MosquitoAuto.lua", "MosquitoMagVar.lua" }) do
        local path = AUTO_DIR .. name
        if lfs.attributes(path, "mode") ~= "file" then
            missing[#missing + 1] = name
            log("MosquitoAuto: file not found: " .. path)
        else
            local ok, err = pcall(run, path)
            if ok then
                log("MosquitoAuto: loaded " .. name)
            else
                missing[#missing + 1] = name .. " (error)"
                log("MosquitoAuto: " .. name .. " failed: " .. tostring(err))
            end
        end
    end
    P.autoStatus = (#missing == 0) and "built in" or ("missing " .. table.concat(missing, ", "))
end

------------------------------------------------------------
-- The instance: the aircraft modules and their glue
------------------------------------------------------------
function P.create(C)
    local lfs, log, mlog, config = C.lfs, C.log, C.mlog, C.config
    local I = {}
    local radio                  -- Radio\R1155.lua module, false if missing
    local radioSet = { tx = nil, sel = "R1155", pending = nil, vecAt = -1e9 }
    local autopilot              -- Autopilot\AltHold.lua, false if missing
    local RADIO_KEEP_S = 30      -- v1.51: radio voice lines may wait this long behind a read-back (not dropped as stale)
    local tanks                  -- Fuel\Tanks.lua, false if missing
    local limits                 -- v1.51: Engine\Limits.lua (George's engine limit calls), false if missing
    local F = P.flags

    -- Drop cue (flag 7727 = release time in model ms). Started so that its
    -- final "now" coincides with release; jumps ahead of anything queued.
    -- A "<file>.cue" text file next to the sound overrides the lead.
    local DROP_CUE       = { file = "prepare_to_drop.ogg", lead = 5.01 }
    local DROP_CUE_SHORT = { file = "drop_now_short.ogg", lead = 1.76 }
    local CUE_LATE_S     = 0.4  -- start a cue up to this late, else use the short one
    local cueLeads = {}
    local function cueLead(c)
        if cueLeads[c.file] then return cueLeads[c.file] end
        local lead = c.lead
        local snd = C.findSound(c.file)
        local f = io.open((snd or (C.dir .. [[Sounds\]] .. c.file)) .. ".cue", "r")
        if f then
            local v = tonumber((f:read("*l") or ""):match("[%d%.]+"))
            f:close()
            if v and v > 0 and v < 20 then lead = v end
        end
        cueLeads[c.file] = lead
        return lead
    end

    local cue = { release = nil, state = "idle" }   -- idle / wait / short / done
    local function setCueRelease(ms)
        ms = tonumber(ms) or 0
        if ms <= 0 then
            cue.release, cue.state = nil, "idle"
        elseif cue.state == "idle" or cue.state == "wait" or cue.state == "short" then
            cue.release = ms / 1000
            if cue.state == "idle" then
                cue.state = "wait"
                log(string.format("drop cue armed: release at model time %.2f", cue.release))
            end
        end
    end
    local function playCue(c, left)
        C.stopSound()
        C.play(c.file)
        log(string.format("drop cue %s started %.2f s before release (final word at %.2f s)",
            c.file, left, cueLead(c)))
    end
    local function serviceCue()
        if not cue.release or cue.state == "done" or cue.state == "idle" then return end
        local mt = DCS.getModelTime and DCS.getModelTime()
        if not mt then return end
        local left = cue.release - mt
        if cue.state == "wait" then
            local lead = cueLead(DROP_CUE)
            if left <= lead then
                if left >= lead - CUE_LATE_S then
                    cue.state = "done"; playCue(DROP_CUE, left)
                else
                    cue.state = "short"
                end
            end
        end
        if cue.state == "short" then
            local lead = cueLead(DROP_CUE_SHORT)
            if left <= lead then
                cue.state = "done"
                if left >= lead - CUE_LATE_S then
                    playCue(DROP_CUE_SHORT, left)
                else
                    log(string.format("drop cue skipped: only %.2f s to release", left))
                end
            end
        end
    end
    I.onExtraFlag = setCueRelease          -- flag 7727, read with every poll

    -- v1.51 (Toni, 26 Dec): "Bombs away" when the bombs have really gone - the only trigger is the
    -- bomb count on the stations (Export.LoGetPayloadInfo, own-aircraft data, in every mode: no mission
    -- bridge needed). When it drops: "Navigator: Bombs away!" + bombs_away.ogg, once per stick (no
    -- new call within GAP_S of the last drop), and flag 7703 = 1 for the Navigator (bomb run: the
    -- corrections stop). A count that goes up (rearming) is just taken. ASSUMED (not tested in DCS): the
    -- bombs are stations with weapon.level1 = 4 (weapon), level2 = 5 (bomb), and a multiplayer client
    -- gets this data; a server that blocks own-aircraft export gives none (logged once, no call).
    local BA = { GAP_S = 3, STEP_S = 0.1, count = nil, lastDrop = -1e9, at = -1e9, noData = false }
    P.bombsAway = BA
    function BA.countBombs()
        local Ex = C.Export and C.Export() or nil
        if not (Ex and Ex.LoGetPayloadInfo) then return nil end
        local ok, pl = pcall(Ex.LoGetPayloadInfo)
        if not ok or type(pl) ~= "table" or type(pl.Stations) ~= "table" then return nil end
        local n = 0
        for _, st in pairs(pl.Stations) do
            local w = type(st) == "table" and st.weapon
            if type(w) == "table" and tonumber(w.level1) == 4 and tonumber(w.level2) == 5 then
                n = n + (tonumber(st.count) or 0)
            end
        end
        return n
    end
    function BA.step(mt)
        if mt - BA.at < BA.STEP_S then return end
        BA.at = mt
        if not (C.inAircraft and C.inAircraft()) then BA.count = nil; return end
        local n = BA.countBombs()
        if not n then
            if not BA.noData then
                BA.noData = true
                log("bombs away: no payload data (Export.LoGetPayloadInfo) - no 'Bombs away' calls (does the server block own-aircraft export?)")
            end
            return
        end
        if BA.count and n < BA.count then
            if mt - BA.lastDrop > BA.GAP_S then
                C.outText("Navigator: Bombs away!", 5)
                if C.soundExists("bombs_away.ogg") then C.enqueue("bombs_away.ogg") end
                pcall(C.setFlag, F.BOMBS_AWAY, 1)
                log(string.format("bombs away: bomb count %d -> %d", BA.count, n))
            end
            BA.lastDrop = mt
        end
        BA.count = n
    end
    function I.everyFrame()
        local ok, err = pcall(serviceCue)
        if not ok then log("drop cue error: " .. tostring(err)) end
        local mt = DCS.getModelTime and DCS.getModelTime()
        if mt then
            local okB, errB = pcall(BA.step, mt)
            if not okB then log("bombs away error: " .. tostring(errB)) end
        end
    end

    ------------------------------------------------------------
    -- module loading (the MosquitoCrew v0.44 log lines)
    ------------------------------------------------------------
    local function loadRadio()
        local path = C.dir .. [[Radio\R1155.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("R1155: " .. path .. " not found - radio tuning off")
            radio = false
            return
        end
        local make = dofile(path)
        radio = make({
            lfs = lfs, log = mlog, now = C.now, config = config,
            Export = C.Export,
            installDir = C.installDir,
            outText = C.outText,
            getTheatre = C.getTheatre,
            mapRadioPath = C.commonDir .. [[Radio\MapRadio.lua]],
            tunedVoicePath = C.commonDir .. [[Radio\TunedVoice.lua]],   -- v1.29: "R1155 tuned to ..." read-back
            down = C.down,
            voice = function(files)               -- v1.29: several clips as one line
                local names = {}
                for _, f in ipairs(files) do
                    if C.soundExists(f) then names[#names + 1] = f else mlog("R1155: " .. f .. " not in Sounds - skipped") end
                end
                if #names > 0 then C.enqueueList(names, RADIO_KEEP_S) end
            end,
        })
        radio.say = function(msg, sec)
            mlog("R1155: " .. msg)
            C.outText(msg, sec or 6)
        end
        log("R1155 tuning loaded (seat switch " .. (config.r1155SeatSwitch == false and "off" or "on") .. ")")
        -- T1154 (uses the R1155 module for typed frequencies and airfields)
        local tpath = C.dir .. [[Radio\T1154.lua]]
        if lfs.attributes(tpath, "mode") ~= "file" then
            log("T1154: " .. tpath .. " not found - transmitter tuning off")
            return
        end
        local okT, makeT = pcall(dofile, tpath)
        local okM, txm = false, nil
        if okT then okM, txm = pcall(makeT, {
            lfs = lfs, log = mlog, now = C.now, config = config, rx = radio,
            Export = C.Export,
            inMosquito = C.inAircraft,
            outText = C.outText,
            tunedVoicePath = C.commonDir .. [[Radio\TunedVoice.lua]],   -- v1.29: "Radio tuned to ..." read-back
            down = C.down,
            voice = function(file)                -- v1.17: queued like the other voice lines
                if type(file) == "table" then     -- v1.29: several clips as one line
                    local names = {}
                    for _, f in ipairs(file) do
                        if C.soundExists(f) then names[#names + 1] = f else mlog("T1154: " .. f .. " not in Sounds - skipped") end
                    end
                    if #names > 0 then C.enqueueList(names, RADIO_KEEP_S) end
                    return
                end
                if C.soundExists(file) then C.enqueue(file, RADIO_KEEP_S)
                else mlog("T1154: " .. file .. " not in Sounds - text only") end
            end,
        }) end
        if okT and okM and type(txm) == "table" then
            radioSet.tx = txm
            log("T1154 tuning loaded")
        else
            log("T1154 load error: " .. tostring(okT and txm or makeT))
        end
    end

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
            voice = function(file)                -- queued like the other voice lines
                if C.soundExists(file) then C.enqueue(file)
                else mlog("AltHold: " .. file .. " not in Sounds - text only") end
            end,
            now = C.modelTime,                    -- stops in pause
            Export = C.Export,
            outText = C.outText,
        })
        log("control key: hold (altitude + wings level) loaded, hotkey " .. tostring(config.autopilotHotkey))
    end

    local function loadTanks()
        local path = C.dir .. [[Fuel\Tanks.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("Tanks: " .. path .. " not found - tank warnings off")
            tanks = false
            return
        end
        local make = dofile(path)
        tanks = make({
            log = mlog, config = config,
            now = C.modelTime,
            argument = C.cockpitArg,
            voice = function(file)
                if C.soundExists(file) then C.enqueue(file) end
            end,
            outText = C.outText,
        })
        log("fuel tank watch loaded (warnings " .. (config.fuelTankWarnings == false and "off" or "on") .. ")")
    end

    local function loadLimits()
        local path = C.dir .. [[Engine\Limits.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("EngineLimits: " .. path .. " not found - engine limit calls off")
            limits = false
            return
        end
        limits = dofile(path)({
            log = mlog, config = config,
            now = C.modelTime,
            argument = C.cockpitArg,
            airborne = function()
                local Ex = C.Export and C.Export() or nil
                if not (Ex and Ex.LoGetAltitudeAboveGroundLevel) then return false end
                local ok, h = pcall(Ex.LoGetAltitudeAboveGroundLevel)
                return ok and tonumber(h) ~= nil and tonumber(h) > 10
            end,
            voice = function(file)
                if C.soundExists(file) then C.enqueue(file) end
            end,
            outText = C.outText,
        })
        log("engine limit calls loaded (" .. (config.engineLimitCalls == false and "off" or "on") .. ")")
    end

    function I.load()
        local ok, err = pcall(loadRadio)
        if not ok then radio = false; log("R1155 load error: " .. tostring(err)) end
        ok, err = pcall(loadAutopilot)
        if not ok then autopilot = false; log("AltHold load error: " .. tostring(err)) end
        ok, err = pcall(loadTanks)
        if not ok then tanks = false; log("Tanks load error: " .. tostring(err)) end
        ok, err = pcall(loadLimits)
        if not ok then limits = false; log("EngineLimits load error: " .. tostring(err)) end
    end

    ------------------------------------------------------------
    -- autopilot requests (hotkey, text key "ap")
    ------------------------------------------------------------
    local function autopilotRequest(what)
        if not autopilot then
            log("control request ignored: AltHold module not loaded")
            if C.inMission() then
                C.outText("Navigator: autopilot not available (Autopilot\\AltHold.lua missing - see DCSCrew.log)", 6)
            end
            return
        end
        if what == "off" or (what == "toggle" and autopilot.engaged) then
            autopilot.disengage()
        elseif not C.inMission() then
            log("control: needs a running mission")
        elseif not C.inAircraft() then
            autopilot.say("Navigator: I can only fly the Mosquito", 6)
        else
            autopilot.engage()
        end
        if not C.isHidden() then C.updateWindow() end
    end
    function I.hotkey(action)
        if action == "autopilot" then autopilotRequest("toggle") end
    end

    ------------------------------------------------------------
    -- text keys from the Navigator: "ap", "fuel", "radio"
    ------------------------------------------------------------
    function I.onText(key, text)
        if key == "ap" then
            log("control request: " .. text)
            autopilotRequest(text)
        elseif key == "fuel" then
            log("fuel request: " .. text)
            if not tanks then
                C.outText("Navigator: tank contents not available (Fuel\\Tanks.lua missing - see DCSCrew.log)", 6)
            elseif text == "report" then
                tanks.report()
            end
        elseif key == "radio" then
            log("radio request: " .. text)
            if not radio then log("radio request ignored: R1155 module not loaded"); return end
            local cmd, a, b = text:match("^(%w+)|?([^|]*)|?(.*)$")
            if cmd == "open" then
                C.radioOpen("R1155")     -- v1.02: also sets the box back to the R1155
            elseif cmd == "read" then
                local hz = radio.read()
                radio.say(hz and ("Navigator: R1155 is on " .. radio.format(hz) ..
                    " (" .. (radio.bandFor(hz) and radio.bandFor(hz).label or "between bands") .. ")")
                    or "Navigator: can't read the R1155", 6)
            elseif cmd == "tune" then
                radio.tune(tonumber(a), b ~= "" and b or nil)
            elseif cmd == "af" then
                radio.tuneAirfield(tonumber(a), b)
            elseif cmd and (cmd:sub(1, 1) == "t" or cmd:sub(1, 1) == "b") then
                -- T1154 / both sets
                local tx = radioSet.tx
                if not tx then
                    radio.say("Navigator: T1154 tuning not available (Radio\\T1154.lua missing - see DCSCrew.log)", 8)
                    return
                end
                if cmd == "topen" then
                    C.radioOpen("T1154")
                elseif cmd == "tread" then
                    local hz = tx.read()
                    local r = hz and tx.rangeFor(hz)
                    tx.say(hz and ("Navigator: T1154 is on " .. tx.format(hz) .. " (" .. (r and r.label or "outside its ranges") .. ")")
                        or "Navigator: can't read the T1154 (is it switched on?)", 6)
                elseif cmd == "ttune" then
                    tx.tune(tonumber(a), b ~= "" and b or nil)
                elseif cmd == "taf" then
                    tx.tuneAirfield(tonumber(a), b)
                elseif cmd == "tnet" then
                    if radio.busy() then radioSet.pending = { net = true } else tx.tuneToReceiver() end
                elseif cmd == "baf" then
                    if radio.tuneAirfield(tonumber(a), b) then radioSet.pending = { af = tonumber(a), name = b } end
                elseif cmd == "btune" then
                    if radio.tune(tonumber(a), b ~= "" and b or nil) then
                        radioSet.pending = { hz = tonumber(a), label = b ~= "" and b or nil }
                    end
                end
            end
        end
    end

    ------------------------------------------------------------
    -- radar vectors: is a radio on the divert airfield's HF (ATC) frequency?
    -- Flag 7719 (Navigator) = airfield id; answer in 7718 = id * 10 + status:
    -- bits 1 = R1155 and 2 = T1154 within 3 kc/s of the airfield's HF, 4 = VHF
    -- channel within 5 kc/s of its VHF (vhfHi); 0 = none, 9 = neither frequency.
    ------------------------------------------------------------
    -- SCR-522 VHF (device 24, as in DCS-SRS FBMkVI.lua): get_frequency gives
    -- the selected crystal channel (A-D, 100-156 MHz); is_on false with the
    -- channel switch OFF. nil when off or not readable.
    function radioSet.vhfRead()
        local d = C.getDevice(24)
        if not d then return nil end
        local okOn, on = pcall(d.is_on, d)
        if okOn and on == false then return nil end
        local okF, hz = pcall(d.get_frequency, d)
        hz = okF and tonumber(hz) or nil
        return (hz and hz > 0) and hz or nil
    end

    function radioSet.vecCheck()
        local id = tonumber(C.getFlag(F.VEC_AF)) or 0
        if id <= 0 or not radio then return end
        local list = radio.airfieldList and radio.airfieldList() or nil
        local e = list and list[id]
        local st = 9
        -- the SCR-522 covers 100-156 MHz only (Chuck's guide, part 11 section 3)
        local vhf = e and e.vhfHi and e.vhfHi >= 100e6 and e.vhfHi <= 156e6 and e.vhfHi or nil
        if e and (e.hf or vhf) then
            st = 0
            if e.hf then
                local hz = radio.read()
                if hz and math.abs(hz - e.hf) <= 3000 then st = st + 1 end
                local th = radioSet.tx and radioSet.tx.read() or nil
                if th and math.abs(th - e.hf) <= 3000 then st = st + 2 end
            end
            if vhf then
                local vh = radioSet.vhfRead()
                if vh and math.abs(vh - vhf) <= 5000 then st = st + 4 end
            end
        end
        local v = id * 10 + st
        if v ~= radioSet.vecLast then log("vectors: airfield " .. id .. " radio status " .. st) end
        radioSet.vecLast = v
        C.setFlag(F.VEC_TUNED, v)
    end
    I.vecCheck = radioSet.vecCheck

    ------------------------------------------------------------
    -- per frame, in a mission (active = in a Mosquito)
    ------------------------------------------------------------
    function I.frame(t, active)
        if autopilot and autopilot.engaged then
            if not active then
                autopilot.disengage("left the Mosquito")
            else
                local okAP, errAP = pcall(autopilot.frame)
                if not okAP then log("control error: " .. tostring(errAP)); pcall(autopilot.disengage, "control error") end
            end
        end
        if tanks then
            local okF, errF = pcall(tanks.frame, active)
            if not okF then log("Tanks error: " .. tostring(errF)) end
        end
        if limits then
            local okL, errL = pcall(limits.frame, active)
            if not okL then log("EngineLimits error: " .. tostring(errL)) end
        end
        if radio then radio.frame() end
        if radio and active and t - radioSet.vecAt >= 1 then
            radioSet.vecAt = t
            local okV, errV = pcall(radioSet.vecCheck)
            if not okV then log("vectors radio check error: " .. tostring(errV)) end
        end
        local tx = radioSet.tx
        if tx then
            tx.frame()
            -- a T1154 job waiting for the R1155 ("Both", or net while it tunes)
            local p = radioSet.pending
            if p and radio and not radio.busy() and not tx.busy() then
                radioSet.pending = nil
                local okP, errP = pcall(function()
                    if p.net then tx.tuneToReceiver()
                    elseif p.af then tx.tuneAirfield(p.af, p.name)
                    elseif p.hz then
                        if tx.rangeFor(p.hz) then tx.tune(p.hz, p.label)
                        else tx.say("Navigator: " .. tx.format(p.hz) .. " is outside the T1154's ranges - transmitter not tuned", 8) end
                    end
                end)
                if not okP then log("T1154 pending job error: " .. tostring(errP)) end
            end
        end
    end

    -- in a mission, in an aircraft no DCSCrew profile is for: no cockpit reads
    function I.leave()
        if autopilot and autopilot.engaged then autopilot.disengage("left the Mosquito") end
    end

    function I.missionStart()
        cue.release, cue.state = nil, "idle"
        BA.count, BA.lastDrop, BA.at, BA.noData = nil, -1e9, -1e9, false
        if radio then pcall(radio.missionStart) end
        if radioSet.tx then pcall(radioSet.tx.missionStart) end
        if autopilot then pcall(autopilot.missionStart) end
        if tanks then pcall(tanks.missionStart) end
        if limits then pcall(limits.missionStart) end
        radioSet.pending, radioSet.vecLast, radioSet.vecAt = nil, nil, -1e9
    end

    function I.missionStop()
        cue.release, cue.state = nil, "idle"
        if radio then pcall(radio.missionStop) end
        if radioSet.tx then pcall(radioSet.tx.missionStop) end
        if autopilot then pcall(autopilot.missionStop) end
        radioSet.pending = nil
    end

    ------------------------------------------------------------
    -- window
    ------------------------------------------------------------
    function I.statusExtra() return "Bomb panel: " .. P.autoStatus end
    function I.settingsInfo() return "Bomb panel: " .. P.autoStatus end
    function I.statusLines()
        if autopilot and autopilot.engaged then return { "Navigator has control: " .. autopilot.status } end
        return {}
    end

    function I.radioInfo(active)
        local tx = radioSet.tx
        if radio and radio.busy() then
            return radio.status
        elseif tx and tx.busy() then
            return tx.status
        elseif radio then
            -- both sets' frequencies (R = receiver, T = transmitter)
            local rhz = active and radio.read() or nil
            local thz = (active and tx) and tx.read() or nil
            if rhz or thz then
                return "R " .. (rhz and radio.format(rhz) or "-") .. (tx and ("  T " .. (thz and tx.format(thz) or "-")) or "")
            end
            return radio.status
        end
        return "R1155 module not loaded"
    end
    function I.radioSelLabel() return radioSet.sel end
    function I.radioSelect(which) radioSet.sel = which end
    function I.radioCycle()
        local nextSel = { R1155 = "T1154", T1154 = "Both", Both = "R1155" }
        radioSet.sel = nextSel[radioSet.sel] or "R1155"
        return "Frequency box tunes: " .. (radioSet.sel == "Both" and "R1155 and T1154" or radioSet.sel)
    end
    function I.radioOpenHint()
        return radioSet.sel .. ": type the frequency (e.g. 4250 or 4.25), then Enter"
    end
    -- the window's frequency box: returns the status line and the new box text
    function I.tuneFromBox(text, inMission)
        if not radio then return "R1155 module not loaded (see DCSCrew.log)" end
        local sel, tx = radioSet.sel, radioSet.tx
        if sel ~= "R1155" and not tx then return "T1154 module not loaded (see DCSCrew.log)" end
        local parser = sel == "R1155" and radio or tx
        local hz, err = parser.parse(text)
        if not hz then return sel .. ": " .. err end
        if not inMission then return sel .. ": needs a running mission" end
        local boxText = parser.format(hz)
        if sel == "R1155" then
            radio.tune(hz)
        elseif sel == "T1154" then
            if radio.busy() then radioSet.pending = { hz = hz } else tx.tune(hz) end
        elseif radio.tune(hz) then
            radioSet.pending = { hz = hz }
        end
        return "", boxText
    end

    -- for the tests
    function I.modules() return { radio = radio, tx = radioSet.tx, autopilot = autopilot, tanks = tanks, radioSet = radioSet, cue = cue } end
    return I
end

return P
