----------------------------------------------------------------
-- Aircraft\UH-1H\profile.lua  (DCSCrew v1.07)
-- v1.23: Copilot v0.14 (Vectors Final QFE in mmHg too, spoken in mmHg with Metric).
-- v1.21: Copilot v0.13 (radar vectors need an ATC contact instead of the radio check).
-- v1.19: Copilot v0.12 (LZ brief QNH also in mmHg).
-- v1.12: slipBall (cockpit slip-ball arg) -> flags BALL 8704 / BALL_CFG 8705 for the
--        copilot's sideslip calls, config ballThreshold (default 0.25).
-- v1.11: sound ids 30 cp_pedal_right.ogg, 31 cp_pedal_left.ogg (sideslip monitor).
-- v1.09: flag UNITS = 8702 (Settings > Metric/Imperial: 1 imperial, 2 metric),
--        config units (default "imperial").
-- v1.07: Copilot v0.07.
-- v1.05: Copilot v0.06.
-- v1.06: reference altitude reads the pilot's AAU-7/A altimeter
--        (altimeterArgs 180/179/178).
-- v1.04: Copilot v0.05.
-- v1.03: vectors radio check for ships / FARPs / helipads by the mission frequency
--        (flag 8719 >= 10000000), crew-call clip lists queued as one line, Copilot v0.04.
-- v1.02: RESCAN flag 8715, sound id 29 we_hit.ogg, radios get Common\Radio\MapRadio.lua,
--        crew calls get soundExists (hover torque call), Copilot v0.03.
-- UH-1H Huey: copilot, crew chief and ATC voices. Everything here is what
-- HueyCrew v0.02 did; the shared core (Scripts\Hooks\DCSCrew_hook.lua) calls
-- it through the fields and the instance functions below.
--
-- Modules (this folder): Huey_CopilotAI.lua (mission script, v0.02),
--   Radio\HueyRadios.lua (VHF AM / UHF / VHF FM / VOR / ADF tuning and the
--   radar-vectors radio check), Crew\CrewCalls.lua (approach, vortex ring,
--   hover, torque / EGT / rotor calls), MagVar\HueyMagVar.lua (stand-alone hook).
-- Flags 8701-9531 (MosquitoCrew + 1000; see the HueyCrew v0.02 hook header).
----------------------------------------------------------------
local P = {
    key           = "UH-1H",               -- config["UH-1H"], log tag [UH-1H]
    label         = "Huey",                -- "Aircraft: ... (Huey)", "not in a Huey"
    order         = 2,                     -- v1.08: profile order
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
    missionVersion = "0.14",
    loadErrorLabel = "copilot script",
    oldName       = "HueyCrew",
    oldHook       = "HueyCrew_hook.lua",
    oldConfig     = "HueyCrewConfig.lua",
    voiceGlobal   = "HUEYCREW_VOICE",
    dfGlobal      = "HUEYCREW_DF",
    dfUnitType    = "M 818",
    missionGlobal = "HUEY_COPILOT_LOADED",
    verFormat     = "v%d.%02d ",           -- 1 -> v0.01
    flags = { SOUND = "8720", MIST = "8722", NAV = "8723", PRESENT = "8725", NAVVER = "8726",
              TEXT_ACK = "8729", TEXT_SEQ = "8730", TEXT_LEN = "8731",
              MENU_CMD = "8721", MENU_RESEND = "8724",
              VEC_TUNED = "8718", VEC_AF = "8719", RESCAN = "8715", UNITS = "8702", GROUND = "8717", BALL = "8704", BALL_CFG = "8705" },   -- no drop cue, no bomb run
    textData      = 8732,
    flagTest      = { id = 26, expect = "fuel low" },
    only          = { key = "onlyInHuey", missionOnly = true },
    -- v1.05: pilot's AAU-7/A altimeter pointers (100 / 1000 / 10,000 ft) for the
    -- reference-altitude calls (mainpanel_init.lua; not yet checked in DCS)
    altimeterArgs = { 180, 179, 178 },
    -- v1.12: the slip ball (mainpanel_init.lua SideSlip, arg 133: input -1..1 -> output -1..1).
    -- signs: arg * sign > 0 = ball to the right. ASSUMED +1 (the gauge passes its input straight
    -- through; input + taken as ball right). Not yet checked in DCS: see the "ball raw" log lines.
    slipBall      = { args = { 133 }, signs = { 1 } },
    stripMap      = { kneeboard = "UH-1H", speed = 90, routeResend = "8728", divFlag = "8716",
                      crew = "Copilot", noRouteText = "No route yet (the Copilot sends it when you are in your aircraft)" },
    hotkeys       = {},
}

-- player aircraft type -> this profile
function P.match(t)
    return type(t) == "string" and t:upper():find("UH-1H", 1, true) ~= nil
end

-- Sound IDs for the flag bridge (flag 8720 = id), the same numbers as the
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

-- UH-1H settings (config["UH-1H"] in DCSCrewConfig.lua)
P.configDefaults = {
    units            = "imperial",        -- v1.09: Settings > Metric/Imperial (this aircraft): "imperial"
                                          -- (ft, lb, kt) or "metric" (m, kg, km/h); distance has its own km / NM
    onlyInHuey       = true,              -- in a mission: window only in a Huey
    autoLoadNavigator = true,             -- load MIST + the copilot script into missions when in a Huey
    navigatorFile    = "Huey_CopilotAI.lua",  -- in Mods\Services\DCSCrew\Aircraft\UH-1H
    loadMagVar       = true,              -- magnetic variation hook (Aircraft\UH-1H\MagVar\HueyMagVar.lua)
    stripMapSpeed    = 90,                -- kt, for legs without a planned speed
    terrainsFolder   = "",                -- only if airfield frequencies aren't found: e.g. [[D:\DCS World\Mods\terrains]]
    dfBeaconUnitType = "M 818",
    dfDivertFrequency = 350,              -- divert airfield beacon, kHz (the ADF covers 190-1750 kHz)
    ballThreshold    = 0.25,              -- v1.12: slip-ball call threshold, part of the arg's full deflection (0.01-0.99)
}

-- divert beacon frequency (config, kHz) -> Hz
function P.divertHz(f)
    f = f or 350
    return (f < 1e5) and f * 1e3 or f
end

------------------------------------------------------------
-- Stand-alone hook, at hook load: magnetic variation (flags 8710-8714).
-- Not loaded when the old HueyCrew hook is installed (it loads its own copy).
------------------------------------------------------------
P.magStatus = "not loaded"
function P.standalone(C, oldHookFile)
    local lfs, log = C.lfs, C.log
    if C.peekConfig("loadMagVar") == false then
        P.magStatus = "off (config)"; log("MagVar: not loaded (loadMagVar = false)"); return
    end
    if oldHookFile then
        P.magStatus = "old HueyCrew hook"
        log("MagVar: the old HueyCrew hook is installed and loads its own copy - built-in copy not loaded")
        return
    end
    local path = C.dir .. [[MagVar\HueyMagVar.lua]]
    if lfs.attributes(path, "mode") ~= "file" then
        P.magStatus = "missing"; log("MagVar: file not found: " .. path); return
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
    log(ok and "MagVar: loaded" or ("MagVar: failed: " .. tostring(err)))
end

------------------------------------------------------------
-- The instance: the aircraft modules and their glue
------------------------------------------------------------
function P.create(C)
    local lfs, log, mlog, config = C.lfs, C.log, C.mlog, C.config
    local I = {}
    local radio                  -- Radio\HueyRadios.lua, false if missing
    local radioSet = { sel = "VHF", vecAt = -1e9 }   -- which set the window's frequency box tunes
    local crewCalls              -- Crew\CrewCalls.lua, false if missing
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
        local path = C.dir .. [[Radio\HueyRadios.lua]]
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
            local L = { VHF = "VHF AM", UHF = "UHF", FM = "VHF FM", VOR = "VOR/LOC", ADF = "ADF" }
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
            selfData = function()
                local E = C.Export()
                if not (E and E.LoGetSelfData) then return nil end
                local ok, d = pcall(E.LoGetSelfData)
                return ok and d or nil
            end,
            export = C.Export,
            voice = function(file, who) voiceFile(file, who or "crew calls") end,
            soundExists = function(file) return C.soundExists(file) end,   -- v1.02: hover torque call
            outText = C.outText,
            -- on the ground: the copilot script sets flag 8717 (1 = on the ground,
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

    function I.load()
        local ok, err = pcall(loadRadio)
        if not ok then radio = false; log("radio load error: " .. tostring(err)) end
        ok, err = pcall(loadCrewCalls)
        if not ok then crewCalls = false; log("crew calls load error: " .. tostring(err)) end
    end

    ------------------------------------------------------------
    -- text keys from the copilot script: "radio", "crew"
    ------------------------------------------------------------
    function I.onText(key, text)
        if key == "radio" then
            log("radio request: " .. text)
            if not radio then
                C.outText("Copilot: radio tuning not available (Radio\\HueyRadios.lua missing - see DCSCrew.log)", 6)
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
    -- radar vectors: flag 8719 (copilot script) = airfield id; answer in 8718 =
    -- id * 10 + bits 1 = VHF AM, 2 = UHF, 4 = VHF FM; 9 = the airfield has none
    ------------------------------------------------------------
    -- v1.03: id >= SITE_BASE = a ship / FARP / helipad: the copilot script sends
    -- the mission frequency (kHz above SITE_BASE; 0 = none known -> 9)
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
    -- per frame, in a mission (active = in a Huey)
    ------------------------------------------------------------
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
        local thr = tonumber(config.ballThreshold) or 0.25
        thr = math.max(0.01, math.min(0.99, thr))
        C.inServer(string.format("trigger.action.setUserFlag('%s', %d) trigger.action.setUserFlag('%s', %d)",
            F.BALL, 10000 + math.floor(raw * 1000 + 0.5), F.BALL_CFG, (sign < 0 and 20000 or 10000) + math.floor(thr * 1000 + 0.5)))
    end
    I.ballSend = ballSend

    function I.frame(t, active)
        local okB, errB = pcall(ballSend, t, active)
        if not okB then log("slip ball error: " .. tostring(errB)) end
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

    function I.missionStart()
        ball.at, ball.arg = -1e9, nil
        if radio then pcall(radio.missionStart) end
        if crewCalls then pcall(crewCalls.missionStart) end
        radioSet.vecLast, radioSet.vecAt = nil, -1e9
    end

    function I.missionStop()
        if radio then pcall(radio.missionStop) end
        if crewCalls then pcall(crewCalls.missionStop) end
    end

    ------------------------------------------------------------
    -- window
    ------------------------------------------------------------
    function I.statusExtra() return "Mag var: " .. P.magStatus end
    function I.settingsInfo() return "Magnetic variation: " .. P.magStatus end
    function I.statusLines()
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
        local sets = radio and radio.SETS or { "VHF", "UHF", "FM", "VOR", "ADF" }
        local k = 1
        for i, v in ipairs(sets) do if v == radioSet.sel then k = i end end
        radioSet.sel = sets[k % #sets + 1]
        return "Frequency box tunes: " .. (radio and radio.label(radioSet.sel) or radioSet.sel)
    end
    function I.radioOpenHint()
        return (radio and radio.label(radioSet.sel) or radioSet.sel) .. ": type the frequency (e.g. 121.5, 243, 305), then Enter"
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
    function I.modules() return { radio = radio, crewCalls = crewCalls, radioSet = radioSet } end
    return I
end

return P
