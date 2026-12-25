-- SA342_CopilotAI.lua v1.00 (DCSCrew 1.30, Gazelle project; ported from OH6_CopilotAI v0.10
--   by tools/port_sa342_from_oh6.py - edit the OH-6A file and re-run the tool, not this file)
-- The copilot of the Polychop SA342 Gazelle (every variant: DCS types SA342M, SA342L,
-- SA342Mistral, SA342Minigun - the script acts in any type containing "SA342").
-- SANDBOX-FIRST (Toni, 15 Dec 2026): this script only runs in the DCSCrew mod's client world
-- (Common\Client\ClientWorld.lua), in single player, as host and as a multiplayer client
-- alike - never in the mission scripting environment. No F10 menu (the crew window / wheel
-- has it). v1.36 (Toni's v1.35 log): in single player / as host the mod's mission bridge
-- (Common\Client\MissionBridge.lua) is up for the Gazelle too, so F10 marks (TGT / LZ / DF),
-- Nearest > Divert Beacon, Radio > ADF to DF Mark, Nearest > Signal Flares and "We're hit" /
-- "Taking fire" (hit / shot events) work through the client-world API as in the OH-6A. Without
-- the bridge (MP client, protected mission) those items answer "not available ..." (DF.notHere).
-- ASSUMED (not tested in DCS): the bridge's calls and events behave as in the OH-6A.
-- Nearest > Tune Radios > ADF to Beacon tunes the nearest NDB to the divert field (the
-- client path of v1.24).
-- Radio sets (Aircraft\SA342\Radio\SA342Radios.lua): VHF AM, UHF, FM (PR4G presets), ADF.
-- Hover hold (Aircraft\SA342\Hover\HoverHold.lua): menu "Hover" (Hover Control / Move Up /
-- Move Down / Turn Left / Turn Right) and a top-level "Control - Level Flt" (v1.32) - text key "hover".
-- NADIR (Aircraft\SA342\Nav\SA342Nadir.lua, v1.35): Radio > NADIR to Current - text key "nadir".
-- Mod flags 11701-12531 (the OH-6A's 10701-11531 + 1000).
-- NOT TESTED IN DCS.
-- History of the shared code: see OH6_CopilotAI.lua and Huey_CopilotAI.lua.

----------------------------------------------------------------
-- Duplicate-load guard (v1.7)
----------------------------------------------------------------
local NAV_VERSION = "1.00"
local FUEL_SHORT_MIN_KTS = 50     -- v0.02: fuel-at-target estimate and "insufficient fuel" only at or above this ground speed
if SA342_COPILOT_LOADED then
    env.info("Copilot: v" .. NAV_VERSION .. " already loaded in this mission (v"
        .. tostring(SA342_COPILOT_LOADED) .. ") - skipping duplicate load")
    return
end
SA342_COPILOT_LOADED = NAV_VERSION
env.info("Copilot: v" .. NAV_VERSION .. " loaded")

local UPDATE_INTERVAL   = 12
local MARKER_TAGS       = { "IP", "TGT", "LZ", "PZ", "HOME", "NEAREST" }
local UPDATE_INTERVAL_NAV = 12
local UPDATE_PAUSE_NAV = 2

local BombCalcState = { active = false }   -- no bomb run in the Gazelle (always off)

local M_TO_FT           = 3.28084
local FT_TO_M           = 0.3048
local MPS_TO_KTS        = 1.94384
local M_PER_NM          = 1852

local DIVERT_MIN_RWY_OPTIONS_FT = { 0, 2000, 4000 }   -- 0 = all landing sites (helipads, FARPs)

local USE_NAUTICAL_MILES = true

-- Settings > "Metric/Imperial" (DCSCrew 1.09, PENDING item 1, Toni's redesign; NOT the
-- distance setting: "Units km / NM" above is distance only, as before). Toni's name
-- "Units metric/imperial" is 21 characters; F10 / wheel labels must fit 15 (labels_test.py).
--   imperial (the default, the old behaviour): altitude ft, weight lb, speed kt
--   metric: altitude m, weight kg (fuel texts and spoken fuel), speed km/h (UNITS.speed is
--     there for speed calls; none use it yet - shown speeds stay kt)
-- Thresholds and calculations stay in internal units (ft, kg / lb, kt); only what is shown
-- and said changes. The setting is kept by the DCSCrew mod in Config\DCSCrewConfig.lua per
-- aircraft (config["SA342"].units = "imperial" / "metric"), so the reference-altitude and
-- crew calls in the mod follow it too. The mod writes it to flag UNITS.FLAG on every poll
-- (1 = imperial, 2 = metric, 0 = no mod) and this script follows each change of that flag
-- (UNITS.mirror, every 0.5 s). The menu item switches here at once and sends the new value
-- to the mod (text key "units"), which saves it. Without the mod it lasts for this mission.
-- (One table, not new locals: Lua 5.1 allows 200 locals in the main chunk.)
local UNITS = { mode = "imperial", FLAG = "11702", seen = 0, KG_TO_LB = 2.20462, KT_TO_KMH = 1.852,
                M_PER_FT = 0.3048 }
function UNITS.normalize(v)
    local s = string.lower(tostring(v or ""))
    if s == "metric" or s == "m" or s == "kg" or s == "km/h" then return "metric" end
    if s == "imperial" or s == "ft" or s == "lb" or s == "kt" then return "imperial" end
    return nil
end
function UNITS.set(v)
    UNITS.mode = UNITS.normalize(v) or UNITS.mode
    return UNITS.mode
end
function UNITS.toggle() return UNITS.set(UNITS.mode == "metric" and "imperial" or "metric") end
function UNITS.imperial() return UNITS.mode ~= "metric" end
function UNITS.describe() return UNITS.imperial() and "imperial (ft, lb, kt)" or "metric (m, kg, km/h)" end
-- the mod's flag: follow it when it changes (a toggle here is not undone by the old value)
function UNITS.mirror()
    local ok, v = pcall(trigger.misc.getUserFlag, UNITS.FLAG)
    v = ok and tonumber(v) or 0
    if v == UNITS.seen then return end
    UNITS.seen = v
    if v == 1 then UNITS.mode = "imperial" elseif v == 2 then UNITS.mode = "metric" end
end
-- altitude in ft -> value, "ft" / "m"
function UNITS.altitude(ft)
    if UNITS.imperial() then return ft, "ft" end
    return ft * UNITS.M_PER_FT, "m"
end
-- "1500 ft" / "457 m": rounded to stepFt / stepM, or cut to a whole number without them
-- (as the old "%d ft")
function UNITS.altText(ft, stepFt, stepM)
    local v, u = UNITS.altitude(ft)
    local step = (u == "ft") and stepFt or stepM
    if step then v = math.floor(v / step + 0.5) * step end
    return string.format("%d %s", v, u)
end
-- weight in kg -> value, "lb" / "kg", the spoken unit's word clip
function UNITS.weight(kg)
    if UNITS.imperial() then return kg * UNITS.KG_TO_LB, "lb", "w_pounds" end
    return kg, "kg", "w_kilograms"
end
function UNITS.weightFromLb(lb) return UNITS.weight(lb / UNITS.KG_TO_LB) end
function UNITS.weightText(kg)                       -- "820 lb" / "372 kg"
    local v, u = UNITS.weight(kg)
    return string.format("%.0f %s", v, u)
end
-- speed in kt -> value, "kt" / "km/h", the spoken unit's word clip (for speed calls)
function UNITS.speed(kt)
    if UNITS.imperial() then return kt, "kt", "w_knots" end
    return kt * UNITS.KT_TO_KMH, "km/h", "w_kilometres_per_hour"
end
function UNITS.speedText(kt)                        -- "90 kt" / "167 km/h"
    local v, u = UNITS.speed(kt)
    return string.format("%.0f %s", v, u)
end

local markers           = {}
local activeMarker      = nil
local NAV_ACTIVE        = false
local PLAYER_UNIT_NAME  = nil
local PLAYER_GROUP_NAME = nil
local PLAYER_GROUP_ID   = nil

local menuRoot              = nil
local menuSelectRoot        = nil
local menuSelectWpRoot      = nil
local markerMenuItems       = {}
local waypointMenuItems     = {}
local menuBuilt             = false

local divertMinRwyFt       = 0
local divertMenuRoot       = nil
local divertLenMenu        = nil
local divertChoiceMenu     = nil
local divertLenItems       = {}
local divertAirfieldItems  = {}

local nearestMarkIdCounter = 900001
local lastNearestMarkId    = nil

local lastFuelSampleFrac   = nil
local lastFuelSampleTime   = nil
local fuelBurnFracPerHour  = nil

local HEADING_MAGNETIC = true  -- Settings > True / Magnetic (v2.3)

-- "Turn left / right for track" cues (one table: Lua 5.1 allows 200 locals here)
local TURN_CUE = {
    on = true,        -- Settings > Turn Cues (v3.0)
    interval = 20,    -- s between calls (v3.0, was 10)
    last = -1e9,      -- time of the last call; first cue can play at once
    deg = 10,         -- v1.37: deg between the bearing and the track before a cue (config turnForTrackDeg)
}

local AGL_FT_PER_M = 3.28084
local aglWasInAir = false
local lastAgl_ft = nil

local LANDING_LOOP_INTERVAL = 0.25 -- seconds (adjust as desired)

local KG_TO_LB              = 2.20462
local MENU_GROUP_ID         = nil  -- group the current Navigator menu belongs to

local updateFuelDisplay            -- forward declaration (defined after fuel helpers)
markerMenuItems = {}
waypointMenuItems = {}
divertLenItems = {}
divertAirfieldItems = {}

-- "LZ", "lz alpha", "PZ-2": the first line of the text as written (v0.01)
local function isLZName(text)
    return type(text) == "string" and text:match("^%s*[LlPp][Zz]") ~= nil
end

local function normalizeTag(text)
    if not text or type(text) ~= "string" then return nil end
    if isLZName(text) then
        local t = (text:match("^[^\r\n]*") or ""):gsub("^%s+", ""):gsub("%s+$", "")
        return t:sub(1, 24)
    end
    local up = text:upper()
    if up:sub(1, 7) == "NEAREST" then return "NEAREST" end   -- v3.20: "Nearest RWY 25" etc.
    for _, tag in ipairs(MARKER_TAGS) do
        if up == tag then
            return tag
        end
    end
    return nil
end

local rebuildWaypointMenu
local rebuildMarkerMenu
local stopBombRunSilent
local buildNavigatorMenu   -- v0.03: local (was global; the Navigator defines the same name)

local function getPlayerUnit()
    if not PLAYER_UNIT_NAME then return nil end
    local u = Unit.getByName(PLAYER_UNIT_NAME)
    if not u or not u:isExist() then return nil end
    return u
end

local function getPlayerPos()
    local u = getPlayerUnit()
    if not u then return nil end
    return u:getPoint()
end

local function getPlayerCoalition()
    local u = getPlayerUnit()
    if not u then return nil end
    return u:getCoalition()
end

local function getPlayerUnitId()
    local u = getPlayerUnit()
    if not u then return nil end
    return u:getID()
end

----------------------------------------------------------------
-- Messages to the DCSCrew window (v2.6). Hooks can only read mission
-- flags (numbers), so text is packed three bytes per flag:
--   11732.. data, 11731 length, 11730 sequence number (written last),
--   11729 the mod's ack (= last sequence it read). One message per slot.
-- Optional key: a message with the same key replaces the old one in the
-- window (for repeating displays). Must match DCSCrew_hook.lua.
----------------------------------------------------------------
local CREW_TEXT = { ACK = "11729", SEQ = "11730", LEN = "11731", DATA = 11732, MAXLEN = 750, MENU_MAXLEN = 2400,
                    LONG_KEYS = { menu = true, route = true },
                    PRESENT = "11725" }   -- data flags 11732-12531
local crewTextQueue, crewTextSeq, crewTextSentAt = {}, 0, -1e9

local function crewModPresent()
    local ok, v = pcall(trigger.misc.getUserFlag, CREW_TEXT.PRESENT)
    return ok and (tonumber(v) or 0) > 0
end

local function crewText(msg, key)
    if not crewModPresent() then return end
    msg = tostring(msg)
    local body = (key and key ~= "") and (key .. "\1" .. msg) or msg
    local maxlen = (key and CREW_TEXT.LONG_KEYS[key]) and CREW_TEXT.MENU_MAXLEN or CREW_TEXT.MAXLEN
    if #body > maxlen then body = body:sub(1, maxlen - 3) .. "..." end
    if key and key ~= "" and key ~= "say" and key ~= "hover" then   -- a newer menu replaces a waiting one (Gazelle: hover clicks add up)
        for i = #crewTextQueue, 1, -1 do
            if crewTextQueue[i].key == key then table.remove(crewTextQueue, i) end
        end
    end
    crewTextQueue[#crewTextQueue + 1] = { body = body, key = key }
    while #crewTextQueue > 8 do table.remove(crewTextQueue, 1) end
end

local function crewTextSend()
    if not crewTextQueue[1] then return end
    local ok, ack = pcall(trigger.misc.getUserFlag, CREW_TEXT.ACK)
    ack = ok and tonumber(ack) or 0
    if crewTextSeq > 0 and ack ~= crewTextSeq and timer.getTime() - crewTextSentAt < 2 then return end
    local body = table.remove(crewTextQueue, 1).body
    local n = 0
    for i = 1, #body, 3 do
        local a, b, c = body:byte(i, i + 2)
        trigger.action.setUserFlag(tostring(CREW_TEXT.DATA + n), a * 65536 + (b or 0) * 256 + (c or 0))
        n = n + 1
    end
    trigger.action.setUserFlag(CREW_TEXT.LEN, #body)
    crewTextSeq = crewTextSeq % 1000000 + 1
    trigger.action.setUserFlag(CREW_TEXT.SEQ, crewTextSeq)
    crewTextSentAt = timer.getTime()
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(crewTextSend)
    if not ok then env.error("Copilot: window text error: " .. tostring(err)) end
    return t + 0.2
end, nil, timer.getTime() + 1)

local function outTextLocal(msg, time, key)
    local uid = getPlayerUnitId()
    if not uid then return end
    trigger.action.outTextForUnit(uid, msg, time or 5, false)
end

----------------------------------------------------------------
-- Radio tuning. The knobs can only be turned from the Hooks environment,
-- so the request goes to the DCSCrew mod (text key "radio"); the mod
-- tunes, and the copilot reads the frequency back. One table (Lua 5.1
-- allows 200 locals in this chunk and it is full, so it lives in CREW_TEXT).
----------------------------------------------------------------
CREW_TEXT.RADIO = { divert = nil }
-- v0.03: aircraft type check and re-scan. The Copilot acts only in a type
-- containing MATCH; in any other type it removes its menu and stays idle.
-- The hook bumps flag RESCAN on a slot change; we then look for the player
-- again (polled once a second; the first value read is only a baseline).
CREW_TEXT.SLOT = { MATCH = "SA342", RESCAN = "11715", NAME = "Copilot", last = nil, pending = nil, idle = nil, idleType = nil }
-- v3.11: Nav Updates off after landing (state kept here: the chunk is at its local limit)
CREW_TEXT.GROUND = { navOff = true, SETTLE_S = 3, since = nil, done = true }   -- done until first airborne   -- divert = { id = airbase id, name = }

-- Radio sets in the mod: VHF (ARC-134 VHF AM), UHF (ARC-51), FM (ARC-131
-- VHF FM), VOR (ARN-82 VOR/LOC), ADF (ARN-83). Requests: "open|SET",
-- "read|SET", "tune|SET|Hz|label", "af|SET|airbase id|name", "tx|SET".
CREW_TEXT.RADIO.NAMES = { VHF = "VHF AM", UHF = "UHF", FM = "FM", ADF = "ADF" }   -- Gazelle: no VOR
CREW_TEXT.RADIO.ENTER = { "VHF", "UHF", "FM", "ADF" }   -- Radio > Enter ... (SA342Radios SETS order)
CREW_TEXT.RADIO.TX    = { "VHF", "UHF", "FM" }          -- Radio > Transmit on (pilot intercom push buttons; the ADF only receives)

function CREW_TEXT.RADIO.request(body)
    if not crewModPresent() then
        outTextLocal("Copilot: radio tuning needs the DCSCrew mod", 6)
        return false
    end
    crewText(body, "radio")
    return true
end

function CREW_TEXT.RADIO.enterFrequency(set)
    if CREW_TEXT.RADIO.request("open|" .. set) then
        outTextLocal("Copilot: type the " .. CREW_TEXT.RADIO.NAMES[set] .. " frequency in the DCSCrew window, then Enter", 8)
    end
end

-- v1.35: Radio > NADIR to Current - the active point's lat / long to the DCSCrew mod (text key "nadir"),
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
function CREW_TEXT.RADIO.tuneDivert(set)
    local d = CREW_TEXT.RADIO.divert
    if not d or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Copilot: No divert landing site selected. Use Nearest > Airfields first.", 6)
        return
    end
    if d.freq then   -- v0.03: ship / FARP with a frequency in the mission: tune that
        local S = CREW_TEXT.SITES
        local b = S.BANDS[set]
        if b and d.freq.hz >= b[1] and d.freq.hz <= b[2] and (d.freq.mod or 0) == b[3] then
            outTextLocal("Copilot: " .. tostring(d.name) .. " " .. S.fmt(d.freq) .. " - " .. CREW_TEXT.RADIO.NAMES[set], 8)
            CREW_TEXT.RADIO.request("tune|" .. set .. "|" .. d.freq.hz .. "|" .. tostring(d.name):gsub("|", "/"))
        else
            local fit
            for _, k in ipairs({ "VHF", "UHF", "FM" }) do
                local bb = S.BANDS[k]
                if d.freq.hz >= bb[1] and d.freq.hz <= bb[2] and (d.freq.mod or 0) == bb[3] then fit = k end
            end
            outTextLocal("Copilot: " .. tostring(d.name) .. " is on " .. S.fmt(d.freq) .. " - not a " ..
                CREW_TEXT.RADIO.NAMES[set] .. " frequency" .. (fit and (", use " .. CREW_TEXT.RADIO.NAMES[fit]) or ""), 8)
        end
        return
    end
    CREW_TEXT.RADIO.request("af|" .. set .. "|" .. tostring(d.id) .. "|" .. tostring(d.name):gsub("|", "/"))
end

----------------------------------------------------------------
-- DF beacons (v3.2). Everything lives in CREW_TEXT.DF (no new locals - the
-- chunk is at Lua's 200-local limit). Settings come from the DCSCrew
-- mod in the global SA342CREW_DF (sound = file in the .miz, or false if
-- the mod found none; truck, unitType, power, divertHz); defaults otherwise.
-- Mark beacons: a truck as in Toni's DCS_DF_Beacon_MIST.lua
-- (SetFrequency + TransmitMessage on its controller), else a point
-- transmitter (trigger.action.radioTransmission). Divert beacon: point
-- transmitter at the divert flare point. DCS only plays sound files that
-- are packed in the mission, so a mission without one stays silent.
----------------------------------------------------------------
CREW_TEXT.DF = { beacons = {}, last = nil, divert = nil, DEFAULT_SOUND = "l10n/DEFAULT/Y_morse_code.ogg" }

function CREW_TEXT.DF.settings()
    local c = (type(SA342CREW_DF) == "table") and SA342CREW_DF or {}
    local snd = c.sound
    return { sound = (type(snd) == "string" and snd ~= "") and snd or CREW_TEXT.DF.DEFAULT_SOUND,
             noSound = (snd == false),
             truck = c.truck ~= false, unitType = c.unitType or "M 818",
             power = tonumber(c.power) or 100, divertHz = tonumber(c.divertHz) or 350000,
             client = c.client == true, sandbox = c.sandbox == true, bridge = c.bridge == true, ndbs = (type(c.ndbs) == "table") and c.ndbs or {}, ndbErr = c.ndbErr }
end

-- Middle Way release 1 (Toni, 15 Dec 2026; not tested in DCS): the answer of a menu item the
-- client world can't do - "<what> not available in Sandbox mode" (Special page "Crew runs in:
-- Sandbox", the core sets sandbox = true) or "... on a multiplayer client"; nil = it works here.
-- Middle Way release 2: with the single-player mission bridge (the core sets bridge = true) F10
-- marks, flares and DF beacons work; needsEvents = the item needs mission events the bridge
-- doesn't forward - still "not available in Sandbox mode" (none since 16 Dec: shots / hits go too).
function CREW_TEXT.DF.notHere(what, needsEvents)
    local st = CREW_TEXT.DF.settings()
    if st.bridge then return needsEvents and (tostring(what) .. " not available in Sandbox mode") or nil end
    if st.sandbox then return tostring(what) .. " not available in Sandbox mode" end
    if st.client then return tostring(what) .. " not available on a multiplayer client" end
    return nil
end

-- "DF350" / "DF 350" / "DF350KHZ" -> 350000 Hz (the ADF ARN-83 covers 190-1750 kHz)
function CREW_TEXT.DF.parse(text)
    if type(text) ~= "string" then return nil end
    local s = text:upper():gsub(",", "."):gsub("%s+", "")
    local num, unit = s:match("^DF([%d%.]+)([%a/]*)$")
    local v = tonumber(num or "")
    if not v or v <= 0 then return nil end
    -- v1.40 (Toni, 19 Dec): MHz and FM beacons for homing radios. No unit: 30.00-75.00 = MHz FM ("DF30.30"),
    -- else kHz ("DF350"); "MHZ" = MHz ("DF251.0MHZ" = 251.000 MHz AM); "FM" at the end is optional
    -- ("DF30.30FM"). Anything from 30 to 75 MHz is FM. Returns hz, modulation (0 AM, 1 FM)
    local fm = unit:find("FM$") ~= nil
    if fm then unit = unit:gsub("FM$", "") end
    if unit == "" and (fm or (v >= 30 and v <= 75)) then unit = "M" end
    unit = unit:gsub("/S$", ""):gsub("HZ$", "")
    if unit == "M" or unit == "MC" then v = v * 1e6
    elseif unit == "K" or unit == "KC" or unit == "" then v = v * 1e3
    else return nil end
    if v < 100e3 or v > 2e9 then return nil end
    if v >= 30e6 and v <= 75e6 then fm = true end
    return math.floor(v + 0.5), fm and 1 or 0
end

function CREW_TEXT.DF.format(hz, mod)
    if mod == 1 then return CREW_TEXT.DF.format(hz) .. " FM" end
    if hz >= 1e6 then return string.format("%.3f MHz", hz / 1e6) end
    return string.format("%d kHz", math.floor(hz / 1e3 + 0.5))
end

function CREW_TEXT.DF.say(msg)
    env.info("Copilot: " .. msg)
    if getPlayerUnitId() then outTextLocal(msg, 10)
    else pcall(trigger.action.outText, msg, 10) end
end

function CREW_TEXT.DF.soundNote()
    if CREW_TEXT.DF.settings().noSound then
        return "\n(No beacon sound in this mission - it will be silent. Add one with" ..
               " Mods\\Services\\DCSCrew\\Common\\Tools\\Add beacon sound.pyw)"
    end
    return ""
end

-- vehicle-free transmitter 10 m above the ground at pos
function CREW_TEXT.DF.transmit(name, pos, hz, mod)
    local st = CREW_TEXT.DF.settings()
    local okH, h = pcall(land.getHeight, { x = pos.x, y = pos.z })
    local p = { x = pos.x, y = (okH and h or pos.y or 0) + 10, z = pos.z }
    pcall(trigger.action.stopRadioTransmission, name)
    return pcall(trigger.action.radioTransmission, st.sound, p, mod == 1 and 1 or 0, true, hz, st.power, name)
end

-- truck with a radio (from Toni's DCS_DF_Beacon_MIST script); returns the unit name or nil
function CREW_TEXT.DF.spawnTruck(id, pos, hz, coa, mod)
    local st = CREW_TEXT.DF.settings()
    if not (mist and mist.dynAdd) then return nil end
    local u = getPlayerUnit()
    local okC, cntry = pcall(function() return u and u:getCountry() end)
    if not okC or not cntry then cntry = (coa == 1) and "RUSSIA" or "USA" end
    local gname = "DF_Beacon_Marker_" .. tostring(id)
    local uname = gname .. "_Unit_1"
    local ok = pcall(mist.dynAdd, { country = cntry, category = "vehicle", groupName = gname, name = gname,
        units = { { type = st.unitType, name = uname, x = pos.x, y = pos.z, alt = 0, speed = 0, heading = 0 } } })
    local unit = ok and Unit.getByName(uname)
    if not unit then return nil end
    local okR = pcall(function()
        local ctl = unit:getGroup():getController()
        ctl:setCommand({ id = "SetFrequency", params = { frequency = hz, modulation = mod == 1 and 1 or 0, power = st.power } })
        ctl:setCommand({ id = "TransmitMessage", params = { file = st.sound, subtitle = "", duration = 10, loop = true } })
    end)
    if not okR then pcall(function() unit:destroy() end); return nil end
    return uname
end

function CREW_TEXT.DF.start(id, pos, hz, label, coa, mod)
    local D, st = CREW_TEXT.DF, CREW_TEXT.DF.settings()
    mod = mod == 1 and 1 or 0
    local b = { id = id, hz = hz, label = label, pos = pos, mod = mod }
    if st.truck then b.unit = D.spawnTruck(id, pos, hz, coa, mod) end
    if not b.unit then
        b.tx = "SA342Crew_DF_" .. tostring(id)
        local ok, err = D.transmit(b.tx, pos, hz, mod)
        if not ok then
            D.say("Copilot: DF beacon " .. tostring(label) .. " failed: " .. tostring(err))
            return
        end
    end
    D.beacons[id] = b
    D.last = { hz = hz, mod = mod, label = "DF beacon " .. tostring(label) }
    D.lastMark = D.last          -- v1.24: Radio > ADF to DF Mark tunes this one only
    D.say(string.format("Copilot: DF beacon set on %s (%s)%s", D.format(hz, mod),
        b.unit and "truck" or "no vehicle", D.soundNote()))
end

function CREW_TEXT.DF.stop(b, why)
    if not b then return end
    CREW_TEXT.DF.beacons[b.id] = nil
    if b.tx then pcall(trigger.action.stopRadioTransmission, b.tx) end
    if b.unit then
        local u = Unit.getByName(b.unit)
        if u and u:isExist() then
            pcall(function() u:getGroup():getController():setCommand({ id = "StopTransmission", params = {} }) end)
            pcall(function() u:destroy() end)
        end
    end
    if why then CREW_TEXT.DF.say("Copilot: DF beacon on " .. CREW_TEXT.DF.format(b.hz, b.mod) .. " " .. why) end
end

function CREW_TEXT.DF.onEvent(e)
    local D = CREW_TEXT.DF
    if e.id == world.event.S_EVENT_MARK_ADDED or e.id == world.event.S_EVENT_MARK_CHANGE then
        local hz, mod = D.parse(e.text)
        local old = D.beacons[e.idx]
        if old and old.hz == hz and (old.mod or 0) == (mod or 0) then return end
        if old then D.stop(old, "stopped") end
        if hz and e.pos then D.start(e.idx, e.pos, hz, e.text, e.coalition, mod) end
    elseif e.id == world.event.S_EVENT_MARK_REMOVED then
        D.stop(D.beacons[e.idx], "stopped (mark removed)")
    end
end

world.addEventHandler({ onEvent = function(_, e)
    local ok, err = pcall(CREW_TEXT.DF.onEvent, e)
    if not ok then env.error("Copilot: DF beacon error: " .. tostring(err)) end
end })

-- trucks can be destroyed: drop them (and say so) every 5 s
timer.scheduleFunction(function(_, t)
    for _, b in pairs(CREW_TEXT.DF.beacons) do
        if b.unit then
            local u = Unit.getByName(b.unit)
            if not u or not u:isExist() or (u.getLife and u:getLife() < 1) then
                b.unit = nil
                CREW_TEXT.DF.stop(b, "off the air (truck destroyed)")
            end
        end
    end
    return t + 5
end, nil, timer.getTime() + 5)

function CREW_TEXT.DF.stopDivert(quiet)
    local dv = CREW_TEXT.DF.divert
    if not dv then return end
    pcall(trigger.action.stopRadioTransmission, dv.tx)
    CREW_TEXT.DF.divert = nil
    if not quiet then CREW_TEXT.DF.say("Copilot: DF beacon at " .. tostring(dv.name) .. " off") end
end

function CREW_TEXT.DF.startDivert()
    local D, d = CREW_TEXT.DF, CREW_TEXT.RADIO.divert
    if D.settings().client then        -- v1.24: no transmitters on a multiplayer client
        outTextLocal(D.settings().sandbox and "Copilot: DF beacon not available in Sandbox mode - Nearest > Tune Radios > ADF to Beacon tunes the nearest NDB instead."
            or "Copilot: No DF beacon on a multiplayer client - Nearest > Tune Radios > ADF to Beacon tunes the nearest NDB instead.", 8)
        return
    end
    if not d or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Copilot: No divert airfield selected. Use Nearest > Airfields first.", 6)
        return
    end
    local hz = D.settings().divertHz
    local tx = "SA342Crew_DF_divert_" .. tostring(PLAYER_GROUP_ID or 0)
    local ok, err = D.transmit(tx, activeMarker.pos, hz)
    if not ok then D.say("Copilot: DF beacon failed: " .. tostring(err)); return end
    D.divert = { hz = hz, name = d.name, tx = tx }
    D.last = { hz = hz, label = "DF beacon " .. tostring(d.name) }
    D.say(string.format("Copilot: DF beacon on at %s, %s%s", tostring(d.name), D.format(hz), D.soundNote()))
end

function CREW_TEXT.DF.toggleDivert()
    if CREW_TEXT.DF.divert then CREW_TEXT.DF.stopDivert() else CREW_TEXT.DF.startDivert() end
end

-- Nearest > Tune Radios > ADF to Beacon: the divert DF beacon's frequency (SP / host). v1.24: not
-- tuned when the beacon is off (v1.23 tuned the frequency anyway); on a multiplayer client (no
-- transmitters there) the closest NDB within 5 NM of the divert target, from the map's
-- Beacons.lua (the mod passes the list in the DF settings), none -> not tuned and said so.
CREW_TEXT.DF.NDB_RANGE_M = 5 * 1852

function CREW_TEXT.DF.nearestNdb(pos)
    local best, bestD
    for _, n in ipairs(CREW_TEXT.DF.settings().ndbs) do
        local dx, dz = (tonumber(n.x) or 0) - pos.x, (tonumber(n.z) or 0) - pos.z
        local dist = math.sqrt(dx * dx + dz * dz)
        if tonumber(n.hz) and dist <= CREW_TEXT.DF.NDB_RANGE_M and (not bestD or dist < bestD) then best, bestD = n, dist end
    end
    return best, bestD
end

function CREW_TEXT.DF.tuneNdb(name, pos)
    local D, st = CREW_TEXT.DF, CREW_TEXT.DF.settings()
    if #st.ndbs == 0 and st.ndbErr then
        D.say("Copilot: No NDB list for this map (" .. tostring(st.ndbErr) .. ") - ADF not tuned.")
        return
    end
    local n, dist = D.nearestNdb(pos)
    if not n then
        D.say("Copilot: No NDB within 5 NM of " .. tostring(name) .. " - ADF not tuned.")
        return
    end
    local id = (n.cs and n.cs ~= "") and n.cs or tostring(n.name)
    D.say(string.format("Copilot: Nearest NDB to %s: %s, %s, %s from the field - tuning the ADF.", tostring(name), id,
        D.format(n.hz), string.format("%.1f NM", dist / 1852)))
    CREW_TEXT.RADIO.request("tune|ADF|" .. tostring(n.hz) .. "|" .. ("NDB " .. id):gsub("|", "/"))
end

function CREW_TEXT.DF.tuneDivert()
    local D, d = CREW_TEXT.DF, CREW_TEXT.RADIO.divert
    if not d or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Copilot: No divert landing site selected. Use Nearest > Airfields first.", 6)
        return
    end
    if D.settings().client then return D.tuneNdb(d.name, activeMarker.pos) end
    if not D.divert then
        outTextLocal("Copilot: DF beacon at " .. tostring(d.name) .. " is off - use Nearest > Divert Beacon first. ADF not tuned.", 8)
        return
    end
    CREW_TEXT.RADIO.request("tune|ADF|" .. tostring(D.divert.hz) .. "|" .. ("DF beacon " .. tostring(d.name)):gsub("|", "/"))
end

-- Radio > ADF to DF Mark (v1.24, was "ADF to Beacon"): the last DF<freq> F10 mark only
-- (the divert beacon: Nearest > Tune Radios > ADF to Beacon)
function CREW_TEXT.DF.tuneLast()
    local l = CREW_TEXT.DF.lastMark
    if not l then
        if CREW_TEXT.DF.settings().client then
            outTextLocal(CREW_TEXT.DF.settings().sandbox and "Copilot: No DF mark - F10 marks not available in Sandbox mode."
                or "Copilot: No DF mark - F10 marks don't reach a multiplayer client.", 8)
        else
            outTextLocal("Copilot: No DF mark yet. Put a DF mark on the map (e.g. DF350, DF251.0MHz, DF30.30).", 8)
        end
        return
    end
    -- v1.40 (Toni, 19 Dec): a MHz or FM beacon is for a homing radio, not the ADF - the pilot says which radio
    if l.mod == 1 or l.hz > 2000000 then
        outTextLocal("Copilot: DF beacon on " .. CREW_TEXT.DF.format(l.hz, l.mod) .. " is not for the ADF - tune your homing radio" ..
            " with the Radio menu.", 8)
        return
    end
    CREW_TEXT.RADIO.request("tune|ADF|" .. tostring(l.hz) .. "|" .. l.label:gsub("|", "/"))
end

----------------------------------------------------------------
-- Navigator menu mirror (v2.7). All Navigator F10 calls go through
-- navMenu, which keeps the crew-window copy (id, parent,
-- name, function). The copy is sent to the DCSCrew window as text
-- (key "menu", one "id,parent,type,name" line per item); the window sets
-- flag 11721 = id when a button is pressed and we run that item here.
-- Flag 11724 = 1 from the mod asks for the menu to be sent again.
----------------------------------------------------------------
local CREW_MENU = { CMD = "11721", RESEND = "11724" }
local crewMenuItems, crewMenuNextId, crewMenuDirty, crewMenuSentAt = {}, 0, true, -1e9

local function crewMenuAdd(parent, name, isSub, fn, args)
    crewMenuNextId = crewMenuNextId + 1
    crewMenuItems[crewMenuNextId] = { id = crewMenuNextId, parent = parent and parent.crewId or 0,
        name = tostring(name), sub = isSub, fn = fn, args = args }
    crewMenuDirty = true
    return crewMenuNextId
end

local function crewMenuRemove(id)
    if not id or not crewMenuItems[id] then return end
    for cid, it in pairs(crewMenuItems) do
        if it.parent == id then crewMenuRemove(cid) end
    end
    crewMenuItems[id] = nil
    crewMenuDirty = true
end

-- DCSCrew v1.28: no F10 radio menu any more (Other > F10 entries); the crew window / wheel
-- is the menu. navMenu keeps only the window copy above - same tree, same functions, built
-- and rebuilt as before. Middle Way (16 Dec 2026): no F10 calls at all; the tests read the
-- tree through DCSCREW_MENU_TREE_SA342() (test/*/harness.lua; nobody calls it in DCS).
local navMenu = {}
function navMenu.addSubMenuForGroup(gid, name, parent)
    return { crewId = crewMenuAdd(parent, name, true) }
end
function navMenu.addCommandForGroup(gid, name, parent, fn, ...)
    return { crewId = crewMenuAdd(parent, name, false, fn, { ... }) }
end
function navMenu.removeItemForGroup(gid, path)
    if type(path) == "table" then crewMenuRemove(path.crewId) end
end
function DCSCREW_MENU_TREE_SA342() return crewMenuItems end

-- v0.03: the window / wheel name of a menu item, one wheel line: commands up to 15
-- characters, submenus 13 (the hook adds " >"). The menu tree keeps the full label.
-- "Kutaisi (360M 10.8 NM, ...)" -> "Kutaisi 11", "Target (index 2)" -> "WP2 Target",
-- "RWY 09 6600ft (wind)" -> "RWY 09 6600 wnd"; anything else longer is cut with "..".
function CREW_TEXT.wheelName(name, isSub)
    local max = isSub and 13 or 15
    local function cut(s, n)
        if #s <= n then return s end
        local c = n - 2
        while c > 1 and (s:byte(c + 1) or 0) >= 0x80 and (s:byte(c + 1) or 0) < 0xC0 do c = c - 1 end   -- whole UTF-8 characters
        return s:sub(1, c) .. ".."
    end
    if #name <= max then return name end
    -- v1.32: Toni's "Control - Level Flt" (19 characters) on one wheel line
    local SHORT = { ["Control - Level Flt"] = "Control Lvl Flt", ["NADIR to Current"] = "NADIR->Current" }
    if SHORT[name] and #SHORT[name] <= max then return SHORT[name] end
    local rwy, len = name:match("^RWY (%d+) (%d+)ft")           -- "RWY 09 6600ft (wind)" -> "RWY 09 6600 wnd"
    if rwy then return cut("RWY " .. rwy .. " " .. len .. (name:find("(wind)", 1, true) and " wnd" or ""), max) end
    local wp, idx = name:match("^(.-) %(index (%d+)%)$")
    if wp then
        local pre = "WP" .. idx
        if wp == pre then return pre end
        return pre .. " " .. cut(wp, max - #pre - 1)
    end
    local base, inner = name:match("^(.-) %((.*)%)$")
    local d = inner and (inner:match("([%d%.]+) NM") or inner:match("([%d%.]+) km"))
    if base and d and tonumber(d) then
        base = base:gsub(" %[%a+%]$", "")
        local ds = string.format("%d", math.floor(tonumber(d) + 0.5))
        return cut(base, max - #ds - 1) .. " " .. ds
    end
    return cut(name, max)
end

local function crewMenuText()
    local ids = {}
    for id in pairs(crewMenuItems) do ids[#ids + 1] = id end
    table.sort(ids)
    local lines = {}
    for _, id in ipairs(ids) do
        local it = crewMenuItems[id]
        lines[#lines + 1] = string.format("%d,%d,%s,%s", it.id, it.parent, it.sub and "s" or "c",
            (CREW_TEXT.wheelName((it.name:gsub("[\r\n]", " ")), it.sub)))
    end
    return table.concat(lines, "\n")
end

local function crewMenuService()
    if not crewModPresent() then crewMenuDirty = true; return end
    local ok, want = pcall(trigger.misc.getUserFlag, CREW_MENU.RESEND)
    if ok and (tonumber(want) or 0) ~= 0 then
        trigger.action.setUserFlag(CREW_MENU.RESEND, 0)
        crewMenuDirty = true
    end
    local now = timer.getTime()
    if crewMenuDirty and not CREW_TEXT.SLOT.idle and now - crewMenuSentAt >= 1 then   -- v0.03: nothing while idle
        crewMenuDirty, crewMenuSentAt = false, now
        crewText(crewMenuText(), "menu")
    end
    local okc, cmd = pcall(trigger.misc.getUserFlag, CREW_MENU.CMD)
    cmd = okc and tonumber(cmd) or 0
    if cmd ~= 0 then
        trigger.action.setUserFlag(CREW_MENU.CMD, 0)
        local it = crewMenuItems[cmd]
        if CREW_TEXT.SLOT.idle then return end   -- v0.03: not our aircraft
        if it and not it.sub and it.fn then
            env.info("Copilot: window command " .. it.name)
            local okr, err = pcall(it.fn, unpack(it.args or {}))
            if not okr then env.error("Copilot: window command '" .. it.name .. "' failed: " .. tostring(err)) end
        else
            outTextLocal("Copilot: that menu item is no longer available", 4)
        end
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(crewMenuService)
    if not ok then env.error("Copilot: window menu error: " .. tostring(err)) end
    return t + 0.2
end, nil, timer.getTime() + 1.1)

----------------------------------------------------------------
-- Player detection / initialization (event-driven AND late-load-safe)
----------------------------------------------------------------
-- initPlayerFromUnit() holds the shared setup that used to live only
-- inside the S_EVENT_PLAYER_ENTER_UNIT handler. It is now called from
-- BOTH the event handler (for slot changes/respawns after this script is
-- running) AND from scanForExistingPlayer() below (for a player already
-- seated in a unit at the moment this script is loaded -- e.g. a late
-- DO SCRIPT FILE call, a delayed load trigger, or a mid-mission load
-- order).
-- v0.03: true for our own type; a unit without a readable type counts as ours (as before)
function CREW_TEXT.SLOT.typeOf(unit)
    local ok, t = pcall(function() return unit:getTypeName() end)
    return (ok and type(t) == "string") and t or nil
end
function CREW_TEXT.SLOT.isOwnType(unit)
    local t = CREW_TEXT.SLOT.typeOf(unit)
    return t == nil or t:upper():find(CREW_TEXT.SLOT.MATCH, 1, true) ~= nil
end

-- v0.03: the player is in another type: menu off, no player, no calls
function CREW_TEXT.SLOT.goIdle(unit)
    local S = CREW_TEXT.SLOT
    local t = tostring(S.typeOf(unit) or "?")
    if CREW_TEXT.VEC and CREW_TEXT.VEC.on then pcall(CREW_TEXT.VEC.stop, "aircraft changed") end
    if menuRoot and MENU_GROUP_ID then
        pcall(navMenu.removeItemForGroup, MENU_GROUP_ID, menuRoot)
    end
    S.clearMenuState()
    PLAYER_UNIT_NAME, PLAYER_GROUP_NAME, PLAYER_GROUP_ID = nil, nil, nil
    NAV_ACTIVE = false
    if not S.idle or S.idleType ~= t then
        env.info(S.NAME .. ": player in a " .. t .. ", not a " .. S.MATCH .. " - menu removed, idle")
    end
    S.idle, S.idleType = true, t
end

local function initPlayerFromUnit(unit)
    if not unit or not unit:isExist() then return end
    if not CREW_TEXT.SLOT.isOwnType(unit) then CREW_TEXT.SLOT.goIdle(unit); return end   -- v0.03
    CREW_TEXT.SLOT.idle, CREW_TEXT.SLOT.idleType = false, nil

    PLAYER_UNIT_NAME = unit:getName()
    local g = unit:getGroup()
    PLAYER_GROUP_NAME = g and g:getName() or nil
    PLAYER_GROUP_ID   = g and g:getID() or nil

    outTextLocal("Copilot: Player unit = " .. PLAYER_UNIT_NAME, 3)

    -- Remove the previous Navigator menu (respawn / slot change) so we
    -- don't end up with two "Navigator" entries in F10.
    if menuRoot and MENU_GROUP_ID then
        pcall(navMenu.removeItemForGroup, MENU_GROUP_ID, menuRoot)
    end
    CREW_TEXT.SLOT.clearMenuState()

    buildNavigatorMenu()

    if menuSelectRoot and rebuildMarkerMenu then
        rebuildMarkerMenu()
    end
    if menuSelectWpRoot and rebuildWaypointMenu then
        rebuildWaypointMenu()
    end
end

-- menu handles forgotten (the F10 items are already removed)
function CREW_TEXT.SLOT.clearMenuState()
    menuRoot = nil
    menuSelectRoot = nil
    menuSelectWpRoot = nil
    divertMenuRoot = nil
    divertLenMenu = nil
    divertChoiceMenu = nil
    markerMenuItems = {}
    waypointMenuItems = {}
    divertLenItems = {}
    divertAirfieldItems = {}
    if CREW_TEXT.VEC then CREW_TEXT.VEC.menu, CREW_TEXT.VEC.items = nil, {} end   -- v3.21
    menuBuilt = false
    MENU_GROUP_ID = nil
    activeMarker = nil
    -- markers{} is kept: F10 map marks survive a respawn.
end

local PlayerHandler = {}

function PlayerHandler:onEvent(event)
    if event.id == world.event.S_EVENT_PLAYER_ENTER_UNIT then
        local unit = event.initiator
        if unit and unit:isExist() then
            initPlayerFromUnit(unit)
        end

    elseif event.id == world.event.S_EVENT_PLAYER_LEAVE_UNIT then
        PLAYER_UNIT_NAME  = nil
        PLAYER_GROUP_NAME = nil
        PLAYER_GROUP_ID   = nil
        NAV_ACTIVE        = false
        if stopBombRunSilent then stopBombRunSilent() end

        env.info("Copilot: Player left unit")
    end
end

world.addEventHandler(PlayerHandler)

----------------------------------------------------------------
-- Late-load player scan (MIST-based)
----------------------------------------------------------------
-- If this script loads AFTER the player has already spawned into a unit,
-- S_EVENT_PLAYER_ENTER_UNIT already fired (before we were listening) and
-- will not fire again for that same occupancy, so PLAYER_UNIT_NAME would
-- otherwise stay nil for the rest of the mission. MIST maintains
-- mist.DBs.humansByName, a live table keyed by unit name containing every
-- unit currently occupied by a human player, kept current by MIST's own
-- internal scheduler. We scan that table once, shortly after load, to
-- pick up a player who is already seated.
-- v0.03: world.getPlayer() first (single player), then MIST's list; a unit
-- of our own type wins, else the first human unit of another type (-> idle).
local function findExistingPlayerUnit()
    local cands = {}
    local okW, wp = pcall(function() return world.getPlayer and world.getPlayer() end)
    if okW and wp then cands[#cands + 1] = wp end
    if mist and mist.DBs and mist.DBs.humansByName then
        for unitName, _ in pairs(mist.DBs.humansByName) do
            cands[#cands + 1] = Unit.getByName(unitName)
        end
    end
    local other
    for _, u in ipairs(cands) do
        local ok, human = pcall(function() return u and u:isExist() and u:getPlayerName() end)
        if ok and human then
            if CREW_TEXT.SLOT.isOwnType(u) then return u end
            other = other or u
        end
    end
    return other
end

-- force (v0.03, re-scan): look again even if a player unit is known; true when one was found
local function scanForExistingPlayer(force)
    -- Don't clobber a player who already entered via the event handler
    -- (e.g. if S_EVENT_PLAYER_ENTER_UNIT happened to fire between load
    -- and this scan running).
    if PLAYER_UNIT_NAME and not force then return true end

    local u = findExistingPlayerUnit()
    if u then
        initPlayerFromUnit(u)
        return true
    end
    return false
end

-- MIST's humansByName table is populated by MIST's own scheduler shortly
-- after MIST itself loads, so we give it a brief delay before scanning
-- rather than checking on the very same frame this script executes.
timer.scheduleFunction(function(_, time)
    scanForExistingPlayer()
    return nil -- run once, do not reschedule
end, nil, timer.getTime() + 2)

-- v0.03: re-scan when the hook bumps the RESCAN flag (slot change); retried
-- once a second for up to 10 s until a human unit is found
function CREW_TEXT.SLOT.poll(t)
    local S = CREW_TEXT.SLOT
    local ok, v = pcall(trigger.misc.getUserFlag, S.RESCAN)
    v = ok and tonumber(v) or 0
    if S.last == nil then
        S.last = v
    elseif v ~= S.last then
        S.last, S.pending = v, t + 10
        env.info(S.NAME .. ": re-scan for the player (flag " .. S.RESCAN .. " = " .. v .. ")")
    end
    if S.pending then
        local found = scanForExistingPlayer(true)
        if found or t >= S.pending then S.pending = nil end
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(CREW_TEXT.SLOT.poll, t)
    if not ok then env.error("Copilot: re-scan error: " .. tostring(err)) end
    return t + 1
end, nil, timer.getTime() + 1.5)

----------------------------------------------------------------
-- Voice lines (v2.5): through the DCSCrew mod if it's running,
-- otherwise from the .miz (Sounds/Navigator/...).
-- Ids must match SOUND_IDS in DCSCrew_hook.lua.
----------------------------------------------------------------
local CREW_FLAGS = { SOUND = "11720", PRESENT = "11725" }
local CREW_SOUND_IDS = {
    ["bombs_away.ogg"] = 1, ["Turn Left for Track.ogg"] = 2, ["Turn Right for Track.ogg"] = 3,
    ["Left Pedal Boss.ogg"] = 4, ["Right Pedal Boss.ogg"] = 5,
    ["alt_on.ogg"] = 6, ["alt_50_high.ogg"] = 7, ["alt_100_high.ogg"] = 8, ["alt_200_high.ogg"] = 9,
    ["alt_over200_high_1.ogg"] = 10, ["alt_50_low.ogg"] = 11, ["alt_100_low.ogg"] = 12,
    ["alt_200_low.ogg"] = 13, ["alt_over200_low_1.ogg"] = 14,
    ["spd_on.ogg"] = 15, ["spd_10_fast.ogg"] = 16, ["spd_20_fast.ogg"] = 17, ["spd_over20_fast_1.ogg"] = 18,
    ["spd_10_slow.ogg"] = 19, ["spd_20_slow.ogg"] = 20, ["spd_over20_slow_1.ogg"] = 21,
    ["10_height above.ogg"] = 22, ["5_height above.ogg"] = 23,
    ["prepare_to_drop.ogg"] = 24, ["drop_now_short.ogg"] = 25,
    ["fuel_low.ogg"] = 26, ["fuel_short.ogg"] = 27, ["fuel_calc.ogg"] = 28,
    ["we_hit.ogg"] = 29,   -- v0.03
    ["cp_pedal_right.ogg"] = 30, ["cp_pedal_left.ogg"] = 31,   -- DCSCrew 1.11: sideslip monitor
}
local CREW_QUEUE_MAX = 3      -- older lines are dropped if more pile up
local CREW_STALE_S   = 6      -- a line not sent within 6 s is dropped
local crewQueue = {}

local function crewPresent()
    local ok, v = pcall(trigger.misc.getUserFlag, CREW_FLAGS.PRESENT)
    return ok and (tonumber(v) or 0) > 0
end

local function navSound(file)
    local id = CREW_SOUND_IDS[file]
    if id and crewPresent() then
        crewQueue[#crewQueue + 1] = { id = id, t = timer.getTime() }
        while #crewQueue > CREW_QUEUE_MAX do table.remove(crewQueue, 1) end
    else
        trigger.action.outSound("Sounds/Copilot/" .. file)
    end
end

----------------------------------------------------------------
-- v0.03: damage. S_EVENT_HIT on the player unit: "We're hit" (sound id 29,
-- we_hit.ogg), at most once per HIT_GAP s (Settings > Threat Calls).
-- v0.06: the failure-event list in Status > Damage was removed. DCS's
-- failure events give no failure name (only "human failure"), so the
-- list told the crew nothing.
----------------------------------------------------------------
CREW_TEXT.DMG = { HIT_GAP = 10, lastHit = -1e9 }

-- S_EVENT_HIT on us (called from the threat handler): true when "We're hit"
-- was called or was called less than HIT_GAP s ago (no "Taking fire" then)
function CREW_TEXT.DMG.weHit()
    local D = CREW_TEXT.DMG
    local now = timer.getTime()
    if now - D.lastHit < D.HIT_GAP then return true end
    D.lastHit = now
    outTextLocal("Copilot: We're hit", 5)
    navSound("we_hit.ogg")
    env.info("Copilot: we're hit")
    return true
end

----------------------------------------------------------------
-- Sideslip monitor (DCSCrew 1.11; back from Mosquito_NavigatorAI):
-- every UPDATE s, at MIN_TAS kt true airspeed or more and MIN_AGL_FT ft above
-- the ground or more (never on the ground or in the hover band), a sideslip
-- gets "Copilot: Right pedal please, Boss" (cp_pedal_right.ogg) or "Copilot: Left pedal please, Boss"
-- (cp_pedal_left.ogg). Settings > Sideslip Calls (ON by default). Without the
-- clips the call is text only.
-- DCSCrew 1.12: the cockpit slip ball first. The mod reads the ball's cockpit
-- arg (profile slipBall) about once a second and writes
--   flag BALL_FLAG = 10000 + round(arg * 1000)   (0 = no reading; read and set back to 0 here)
--   flag BALL_CFG  = 10000 (sign +1) or 20000 (sign -1) + round(ballThreshold * 1000)
-- ball = arg * sign, + = ball to the right (ASSUMED per aircraft, see profile.lua).
-- Step on the ball: ball > threshold -> right pedal, < -threshold -> left pedal.
-- Back to beta (Mosquito math: + = air from the right, > THRESH deg -> right
-- pedal) when there is no fresh reading, or when the ball has stood at 0 for
-- STUCK_S s while beta was beyond THRESH (until the ball moves again).
-- Log every UPDATE s above MIN_TAS: "Copilot: ball raw <arg> beta <deg>" (calibration).
-- DCSCrew 1.13: the flag is read every SAMPLE s (sample()); a ball call needs the ball
-- beyond the threshold on the same side for HOLD_S s in a row (before: one reading at
-- the 10 s step, no hold). A reading older than FRESH_S s counts as none.
----------------------------------------------------------------
-- v1.37 (Toni): the Gazelle's thresholds are double the OH-6A's (THRESH 6 deg, BALL_THRESH 0.24) - "very sensitive
-- and difficult to fly accurately compared to the other helicopters, so we'll be more lenient"
CREW_TEXT.SLIP = { on = true, UPDATE = 10, MIN_TAS = 60, THRESH = 6, MIN_AGL_FT = 10,
                   BALL_FLAG = "11704", BALL_CFG = "11705", BALL_THRESH = 0.4, STUCK_S = 60,   -- v1.44 0.4 (Toni; v1.37 0.24)
                   SAMPLE = 0.5, HOLD_S = 4, FRESH_S = 3,   -- v1.37: HOLD_S 4 (was 2), config ballThresholdTime
                   TEXT = { right = "Right pedal please, Boss", left = "Left pedal please, Boss" } }

-- v1.37 (Toni, 17 Dec 2026; not tested in DCS): the crew call settings from DCS Options > Special >
-- DCSCrew, set by the mod before this script loads: DCSCREW_CALLS = { slipOn, slipHold (s, Low 10 /
-- Med 4 / High 2), turnOn, turnDeg (10 / 20 / 30) }. None (script run alone, older mod) = the
-- defaults above. Off here = off at mission start; Settings > Sideslip Calls / Turn Cues switch
-- them back on in flight.
function CREW_TEXT.SLIP.config(c)
    if type(c) ~= "table" then return end
    local S = CREW_TEXT.SLIP
    local h = tonumber(c.slipHold)
    if h and h >= 0.5 and h <= 60 then S.HOLD_S = h end
    if c.slipOn == false then S.on = false end
    local d = tonumber(c.turnDeg)
    if d and d >= 5 and d <= 90 then TURN_CUE.deg = d end
    if c.turnOn == false then TURN_CUE.on = false end
    env.info(string.format("%s: sideslip calls %s (ball held %.1f s), turn cues %s (%.0f deg)", "Copilot",
        S.on and "on" or "off", S.HOLD_S, TURN_CUE.on and "on" or "off", TURN_CUE.deg))
end
CREW_TEXT.SLIP.config(DCSCREW_CALLS)

-- beta (deg, + = air from the right) and TAS (kt) of a unit; beta 0 below MIN_TAS
function CREW_TEXT.SLIP.beta(unit)
    local pos = unit:getPosition()
    local p, f, u, r = pos.p, pos.x, pos.y, pos.z
    local vg = unit:getVelocity()
    if not vg then return nil end
    local w = atmosphere.getWind(p) or { x = 0, y = 0, z = 0 }
    local va = { x = vg.x - w.x, y = vg.y - w.y, z = vg.z - w.z }
    local v_fwd   = va.x * f.x + va.y * f.y + va.z * f.z
    local v_up    = va.x * u.x + va.y * u.y + va.z * u.z
    local v_right = va.x * r.x + va.y * r.y + va.z * r.z
    local tas_kts = math.sqrt(v_fwd * v_fwd + v_up * v_up + v_right * v_right) * 1.94384
    if tas_kts < CREW_TEXT.SLIP.MIN_TAS then return 0, tas_kts end
    local denom = math.sqrt(v_fwd * v_fwd + v_up * v_up)
    if denom < 0.1 then return 0, tas_kts end
    return math.deg(math.atan2(v_right, denom)), tas_kts
end

-- the mod's latest ball reading: ball (+ = right), raw arg, threshold; nil = none since the last step
function CREW_TEXT.SLIP.ball()
    local S = CREW_TEXT.SLIP
    local ok, v = pcall(trigger.misc.getUserFlag, S.BALL_FLAG)
    v = ok and tonumber(v) or 0
    if v == 0 then return nil end
    trigger.action.setUserFlag(S.BALL_FLAG, 0)             -- used; the mod writes a new one
    local raw = (v - 10000) / 1000
    local okC, c = pcall(trigger.misc.getUserFlag, S.BALL_CFG)
    c = okC and tonumber(c) or 0
    local sign, thr = 1, S.BALL_THRESH
    if c >= 10000 then
        sign = (c >= 20000) and -1 or 1
        local t = (c % 10000) / 1000
        if t > 0 then thr = t end
    end
    return raw * sign, raw, thr
end

-- DCSCrew 1.13: every SAMPLE s - the latest reading (S.last) and how long the ball
-- has been beyond the threshold on one side (S.holdDir since S.holdSince)
function CREW_TEXT.SLIP.sample()
    local S = CREW_TEXT.SLIP
    local now = timer.getTime()
    local ball, raw, thr = S.ball()
    if ball then
        S.last = { ball = ball, raw = raw, thr = thr, t = now }
        local dir = (ball > thr and "right") or (ball < -thr and "left") or nil
        if dir ~= S.holdDir then S.holdDir, S.holdSince = dir, now end
    elseif S.last and now - S.last.t > S.FRESH_S then
        S.last, S.holdDir, S.holdSince = nil, nil, nil             -- no fresh reading: beta
    end
end

function CREW_TEXT.SLIP.step()
    local S = CREW_TEXT.SLIP
    if not S.on then return end
    local okF, apF = pcall(trigger.misc.getUserFlag, "11703")   -- the mod: 1 = the copilot has control
    if okF and tonumber(apF) == 1 then return end                -- (his yaw damper holds the slip)
    local unit = getPlayerUnit()
    if not unit then return end
    local okA, air = pcall(function() return unit:inAir() end)
    if okA and air == false then return end                      -- on the ground / deck
    local p = unit:getPoint()
    local okH, h = pcall(land.getHeight, { x = p.x, y = p.z })
    if okH and type(h) == "number" and (p.y - h) * M_TO_FT < S.MIN_AGL_FT then return end
    local beta, tas = S.beta(unit)
    if not beta or (tas or 0) < S.MIN_TAS then return end
    local L = S.last
    local ball, raw, thr
    if L then ball, raw, thr = L.ball, L.raw, L.thr end
    env.info(string.format("Copilot: ball raw %s beta %+.1f", raw and string.format("%+.3f", raw) or "none", beta))
    local src = ball and "ball" or "beta"
    if ball then
        if math.abs(raw) >= 0.001 then
            S.zeroAt, S.stuck = nil, nil                             -- the ball moves: it works
        elseif S.stuck then
            src = "beta"
        elseif math.abs(beta) > S.THRESH then
            local now = timer.getTime()
            S.zeroAt = S.zeroAt or now
            if now - S.zeroAt >= S.STUCK_S then S.stuck, src = true, "beta" end
        else
            S.zeroAt = nil
        end
    end
    if src ~= S.src then
        env.info("Copilot: sideslip from " .. (src == "ball" and "the slip ball"
            or (ball and "beta (ball stuck at 0 while beta > " .. S.THRESH .. " deg)" or "beta (no ball reading from the mod)")))
        S.src = src
    end
    local side
    if src == "ball" then
        local held = S.holdDir and (timer.getTime() - (S.holdSince or 0)) or 0
        if S.holdDir and held >= S.HOLD_S then side = S.holdDir end   -- beyond the threshold HOLD_S s in a row
    else
        if beta > S.THRESH then side = "right" elseif beta < -S.THRESH then side = "left" end
    end
    if not side then return end
    outTextLocal("Copilot: " .. S.TEXT[side], 5)
    navSound("cp_pedal_" .. side .. ".ogg")
    if src == "ball" then
        env.info(string.format("Copilot: ball %+.3f (threshold %.2f, %.0f s) at %.0f kt TAS - %s pedal", ball, thr,
            timer.getTime() - (S.holdSince or 0), tas or 0, side))
    else
        env.info(string.format("Copilot: sideslip %+.1f deg at %.0f kt TAS - %s pedal", beta, tas or 0, side))
    end
end

----------------------------------------------------------------
-- Threat call-outs (v3.4): "Taking fire" and "Enemy aircraft at our
-- N o'clock (high/low)". One table (the main chunk is at Lua's 200-local
-- limit). Settings > Toggle Threat Calls. Spotting is an approximation:
-- enemy aircraft in the air within SPOT_RANGE with terrain line of sight
-- (land.isVisible); clouds, sun and the AI's real detection are not used.
----------------------------------------------------------------
CREW_TEXT.THREAT = {
    on = true,
    SPOT_RANGE = 6000,     -- m, enemy aircraft closer than this are called
    SPOT_POLL = 2,         -- s between scans
    SPOT_GAP = 8,          -- s, no two aircraft calls closer together
    SPOT_REPEAT = 30,      -- s, a contact is called again if its clock moved 2+ hours
    SPOT_LOST = 60,        -- s out of sight before it counts as a new contact
    FIRE_RANGE = 5000,     -- m, an enemy that starts shooting this close = taking fire
    FIRE_GAP = 20,         -- s between "Taking fire" calls
    HIGH_LOW_DEG = 7,      -- elevation angle for "high" / "low"
    contacts = {}, lastSpot = -1e9, lastFire = -1e9,
}

function CREW_TEXT.THREAT.voice(name)
    if crewModPresent() then
        crewText(name, "say")
    else
        trigger.action.outSound("Sounds/Copilot/" .. name .. ".ogg")
    end
end

-- clock position (1-12) and "high"/"low"/nil of point q seen from unit u
function CREW_TEXT.THREAT.clock(u, q)
    local pos = u:getPosition()
    local p = pos.p
    local hdg = math.atan2(pos.x.z, pos.x.x)
    local dx, dz, dy = q.x - p.x, q.z - p.z, q.y - p.y
    local rel = (math.deg(math.atan2(dz, dx) - hdg)) % 360
    local c = math.floor(rel / 30 + 0.5) % 12
    if c == 0 then c = 12 end
    local horiz = math.sqrt(dx * dx + dz * dz)
    local elev = math.deg(math.atan2(dy, math.max(horiz, 1)))
    local T = CREW_TEXT.THREAT
    local level = (elev > T.HIGH_LOW_DEG and "high") or (elev < -T.HIGH_LOW_DEG and "low") or nil
    return c, level, math.sqrt(horiz * horiz + dy * dy)
end

function CREW_TEXT.THREAT.distText(m)
    if USE_NAUTICAL_MILES then return string.format("%.1f miles", m / M_PER_NM) end
    return string.format("%.1f km", m / 1000)
end

function CREW_TEXT.THREAT.isEnemy(obj)
    local mine = getPlayerCoalition()
    if not obj or not mine then return false end
    local ok, c = pcall(function() return obj:getCoalition() end)
    return ok and c ~= nil and c ~= 0 and c ~= mine
end

function CREW_TEXT.THREAT.takingFire(src)
    local T = CREW_TEXT.THREAT
    local now = timer.getTime()
    if not T.on or now - T.lastFire < T.FIRE_GAP then return end
    local u = getPlayerUnit()
    if not u then return end
    T.lastFire = now
    local where = ""
    local okP, q = pcall(function() return src and src:getPoint() end)
    if okP and q then
        local c, level = T.clock(u, q)
        where = string.format(" - %d o'clock%s", c, level and (" " .. level) or "")
    end
    outTextLocal("Copilot: Taking fire" .. where .. "!", 6)
    T.voice("taking_fire")
end

function CREW_TEXT.THREAT.onEvent(e)
    local T = CREW_TEXT.THREAT
    if not T.on or not PLAYER_UNIT_NAME or not e then return end
    local function isMe(obj)
        local ok, n = pcall(function() return obj and obj:getName() end)
        return ok and n == PLAYER_UNIT_NAME
    end
    local ev = world.event
    if e.id == ev.S_EVENT_SHOT and T.isEnemy(e.initiator) and e.weapon then
        local ok, tgt = pcall(function() return e.weapon:getTarget() end)
        if ok and isMe(tgt) then T.takingFire(e.initiator) end
    elseif e.id == ev.S_EVENT_HIT and isMe(e.target) then
        if CREW_TEXT.DMG.weHit() then return end   -- v0.03: "We're hit" covers the hit
        if not e.initiator or T.isEnemy(e.initiator) then T.takingFire(e.initiator) end
    elseif e.id == ev.S_EVENT_SHOOTING_START and T.isEnemy(e.initiator) then
        local u = getPlayerUnit()
        local okP, q = pcall(function() return e.initiator:getPoint() end)
        local p = u and okP and q and u:getPoint() or nil
        if p and p.x then
            local dx, dy, dz = q.x - p.x, q.y - p.y, q.z - p.z
            if dx * dx + dy * dy + dz * dz <= T.FIRE_RANGE * T.FIRE_RANGE then T.takingFire(e.initiator) end
        end
    end
end

world.addEventHandler({ onEvent = function(_, e)
    local ok, err = pcall(CREW_TEXT.THREAT.onEvent, e)
    if not ok then env.error("Copilot: threat call error: " .. tostring(err)) end
end })

-- Scan for enemy aircraft and call the nearest new (or moved) one.
function CREW_TEXT.THREAT.scan()
    local T = CREW_TEXT.THREAT
    local u = getPlayerUnit()
    local mine = getPlayerCoalition()
    if not T.on or not u or not mine or not (coalition.getGroups and land.isVisible and Group) then return end
    local now = timer.getTime()
    local okP, p = pcall(function() return u:getPoint() end)
    if not (okP and p and p.x) then return end   -- v1.35: no own position yet (client world stand-in / before the export)
    local eye = { x = p.x, y = p.y + 2, z = p.z }
    local best
    for _, coa in ipairs({ 1, 2 }) do
        if coa ~= mine then
            for _, cat in ipairs({ Group.Category.AIRPLANE, Group.Category.HELICOPTER }) do
                for _, g in ipairs(coalition.getGroups(coa, cat) or {}) do
                    for _, eu in ipairs(g:getUnits() or {}) do
                        local okS, name, q, air = pcall(function()
                            if not eu:isExist() or (eu.isActive and not eu:isActive()) then return nil end
                            return eu:getName(), eu:getPoint(), eu:inAir()
                        end)
                        if okS and name and q and air then
                            local dx, dy, dz = q.x - p.x, q.y - p.y, q.z - p.z
                            local d2 = dx * dx + dy * dy + dz * dz
                            if d2 <= T.SPOT_RANGE * T.SPOT_RANGE and land.isVisible(eye, q) then
                                local c, level, dist = T.clock(u, q)
                                local k = T.contacts[name]
                                if not k or now - k.seen > T.SPOT_LOST then
                                    k = { said = nil, clock = nil }
                                    T.contacts[name] = k
                                end
                                k.seen = now
                                local moved = k.clock and math.min((c - k.clock) % 12, (k.clock - c) % 12) >= 2
                                local due = not k.said or (moved and now - k.said >= T.SPOT_REPEAT)
                                if due and (not best or dist < best.dist) then
                                    best = { k = k, c = c, level = level, dist = dist }
                                end
                            end
                        end
                    end
                end
            end
        end
    end
    if best and now - T.lastSpot >= T.SPOT_GAP then
        T.lastSpot = now
        best.k.said, best.k.clock = now, best.c
        outTextLocal(string.format("Copilot: Enemy aircraft, %d o'clock%s, %s", best.c,
            best.level and (" " .. best.level) or "", T.distText(best.dist)), 6)
        T.voice("bandit_" .. best.c .. (best.level and ("_" .. best.level) or ""))
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(CREW_TEXT.THREAT.scan)
    if not ok then env.error("Copilot: aircraft spotting error: " .. tostring(err)) end
    return t + CREW_TEXT.THREAT.SPOT_POLL
end, nil, timer.getTime() + 3)

-- Sends one queued line at a time; the mod clears flag 11720 when it has
-- taken the request, so nothing is overwritten.
timer.scheduleFunction(function(_, t)
    while crewQueue[1] and t - crewQueue[1].t > CREW_STALE_S do table.remove(crewQueue, 1) end
    if crewQueue[1] then
        local ok, cur = pcall(trigger.misc.getUserFlag, CREW_FLAGS.SOUND)
        if ok and (tonumber(cur) or 0) == 0 then
            trigger.action.setUserFlag(CREW_FLAGS.SOUND, table.remove(crewQueue, 1).id)
        end
    end
    return t + 0.2
end, nil, timer.getTime() + 1)

----------------------------------------------------------------
-- Heading reference (v2.3): grid -> true -> magnetic
----------------------------------------------------------------
-- DCS x/z axes point to map-grid north/east. Grid north differs from true
-- north by the map's convergence angle, which we measure with coord.LOtoLL /
-- coord.LLtoLO. Magnetic variation comes from DCS's magvar model via the
-- SA342MagVar.lua hook (v1.1+). Hooks can't see mission-script variables,
-- so both sides talk through mission flags (integers):
--   Navigator -> hook: LAT = (lat+90)*1e5, LON = (lon+180)*1e5, DATE = year*100+month
--   hook -> Navigator: DECL = decl*100 + 100000 (deg, east +), BEAT = counter
-- The flag numbers must match SA342MagVar.lua.
local MAGVAR_FLAGS = { LAT = "11710", LON = "11711", DATE = "11712", DECL = "11713", BEAT = "11714" }
local MAGVAR_DECL_OFFSET = 100000

-- Fallback variation (deg, east +) if the hook is not installed. Values as
-- used by MOOSE UTILS.GetMagneticDeclination; one number per map.
local MAGVAR_FALLBACK = {
    Normandy = -10, TheChannel = -10, Caucasus = 6, Nevada = 12,
    PersianGulf = 2, Syria = 5, MarianaIslands = 2, Falklands = 12,
    SinaiMap = 4.8, Sinai = 4.8, Kola = 15, Afghanistan = 3, Iraq = 4.4,
    GermanyCW = 0.1,
}
local MAGVAR_HOOK_MAX_AGE_S = 120   -- older hook values are treated as stale
local MAGVAR_REQ_INTERVAL_S = 10

local function getMissionDate()
    local d = env and env.mission and env.mission.date
    if type(d) == "table" then return d.Year or 1944, d.Month or 6, d.Day or 1 end
    return 1944, 6, 1
end

-- Angle (deg) to ADD to a grid bearing to get a true bearing at pos.
local function getGridToTrueDeg(pos)
    if not (pos and coord and coord.LOtoLL and coord.LLtoLO) then return 0 end
    local ok, corr = pcall(function()
        local lat, lon = coord.LOtoLL(pos)
        local n = coord.LLtoLO(lat + 0.1, lon, 0)
        -- grid bearing of true north; true = grid - that
        return -math.deg(math.atan2(n.z - pos.z, n.x - pos.x))
    end)
    if ok and corr then return corr end
    return 0
end

-- Hook heartbeat: the hook bumps the BEAT flag each time it answers.
local magBeatLast, magBeatTime = 0, nil
local function checkMagBeat()
    local ok, beat = pcall(trigger.misc.getUserFlag, MAGVAR_FLAGS.BEAT)
    beat = ok and tonumber(beat) or 0
    if beat ~= 0 and beat ~= magBeatLast then
        magBeatLast, magBeatTime = beat, timer.getTime()
    end
end

-- Variation in deg (east +), plus a short description of where it came from.
local function getMagVar()
    checkMagBeat()
    if magBeatTime and (timer.getTime() - magBeatTime) <= MAGVAR_HOOK_MAX_AGE_S then
        local ok, raw = pcall(trigger.misc.getUserFlag, MAGVAR_FLAGS.DECL)
        raw = ok and tonumber(raw) or 0
        if raw ~= 0 then
            return (raw - MAGVAR_DECL_OFFSET) / 100,
                   string.format("DCS model, %d", (getMissionDate()))
        end
    end
    local theatre = env and env.mission and env.mission.theatre or "?"
    local fb = MAGVAR_FALLBACK[theatre]
    if fb then return fb, "map estimate - no data from SA342MagVar hook" end
    return 0, "unknown map - no data from SA342MagVar hook"
end

local function formatVar(decl)
    if math.abs(decl) < 0.05 then return "0.0°" end
    return string.format("%.1f°%s", math.abs(decl), decl >= 0 and "E" or "W")
end

-- Grid bearing (deg) -> displayed bearing (deg) and its suffix ("T"/"M").
local function toDisplayBearing(gridDeg, pos)
    local b = gridDeg + getGridToTrueDeg(pos)
    local suffix = "T"
    if HEADING_MAGNETIC then
        local decl = getMagVar()
        b = b - decl                      -- magnetic = true - east variation
        suffix = "M"
    end
    return (b % 360 + 360) % 360, suffix
end

local function fmtBearing(gridDeg, pos)
    local b, sfx = toDisplayBearing(gridDeg, pos)
    local r = math.floor(b + 0.5) % 360
    if r == 0 then r = 360 end
    return string.format("%03d°%s", r, sfx)
end

-- Publish our position for the hook every few seconds.
timer.scheduleFunction(function(_, t)
    local ok = pcall(function()
        local u = getPlayerUnit()
        if u and coord and coord.LOtoLL then
            local lat, lon = coord.LOtoLL(u:getPoint())
            local y, mo = getMissionDate()
            trigger.action.setUserFlag(MAGVAR_FLAGS.LAT,  math.floor((lat + 90)  * 1e5 + 0.5))
            trigger.action.setUserFlag(MAGVAR_FLAGS.LON,  math.floor((lon + 180) * 1e5 + 0.5))
            trigger.action.setUserFlag(MAGVAR_FLAGS.DATE, y * 100 + mo)
        end
        checkMagBeat()
    end)
    return t + MAGVAR_REQ_INTERVAL_S
end, nil, timer.getTime() + 3)

----------------------------------------------------------------
-- Position / velocity helpers
----------------------------------------------------------------
local function getPlayerGroundTrackAndSpeed()
    local u = getPlayerUnit()
    if not u then return nil, nil end
    local v = u:getVelocity()

    local vx = v.x
    local vz = v.z

    local speed_mps = math.sqrt(vx * vx + vz * vz)
    local speed_kts = speed_mps * MPS_TO_KTS

    local track_deg = math.deg(math.atan2(vz, vx))
    if track_deg < 0 then track_deg = track_deg + 360 end

    return track_deg, speed_kts
end

------Player AGL----
local function getPlayerAGL_ft()
  local p = getPlayerPos()
  if not p then return nil end
  local ground_msl = land.getHeight({ x = p.x, y = p.z }) -- terrain height MSL [web:88]
  return (p.y - ground_msl) * AGL_FT_PER_M
end

----------------------------------------------------------------
-- Weather: wind & OAT at player
----------------------------------------------------------------
local function getWindAndOATAtPlayer()
    local p = getPlayerPos()
    if not p then
        outTextLocal("Copilot WX: No player unit detected", 5)
        return
    end

    local windVec = atmosphere.getWind(p)
    local windSpeed_mps = math.sqrt(windVec.x^2 + windVec.y^2 + windVec.z^2)
    local windSpeed_kts = windSpeed_mps * MPS_TO_KTS

    local windDirFrom = math.deg(math.atan2(windVec.z, windVec.x))
    if windDirFrom < 0 then windDirFrom = windDirFrom + 360 end
    windDirFrom = (windDirFrom + 180) % 360

    local tempK, pressurePa = atmosphere.getTemperatureAndPressure(p)
    local tempC = tempK - 273.15
    local alt_ft = p.y * M_TO_FT

    local _, qnhPa = atmosphere.getTemperatureAndPressure({x=p.x, y=0, z=p.z})
    local qnh_hPa = qnhPa * 0.01
    local qnh_inHg = qnh_hPa * 0.02953
    local magDecl, magSrc = getMagVar()

    local msg = string.format(
        "Copilot WX\nTrue Alt: %s\nWind: %s / %.0f kt\nOAT: %.1f °C\nQNH: %.1f hPa / %.2f inHg / %.0f mmHg\nVar: %s (%s)",
        UNITS.altText(alt_ft),             -- DCSCrew 1.09: ft / m (Metric/Imperial)
        fmtBearing(windDirFrom, p),
        windSpeed_kts,
        tempC,
        qnh_hPa,
        qnh_inHg,
        qnh_hPa * 0.750062,
        formatVar(magDecl),
        magSrc
    )

    -- v3.13 cloud and visibility. DCS gives scripts no in-flight reading of
    -- either, so this is the mission's weather (env.mission.weather), which
    -- is the same everywhere on the map; "above ground" uses the terrain
    -- under the aircraft. Preset layers (hundreds of ft, at the preset's own
    -- base) from DCS Real Weather's preset table; the whole stack is assumed
    -- to move with the mission's cloud base.
    local wx = env and env.mission and env.mission.weather
    if type(wx) == "table" then
        local PRESETS = {
            Preset1 = "FEW070", Preset2 = "FEW080 SCT230", Preset3 = "SCT080 FEW210", Preset4 = "SCT080 SCT240",
            Preset5 = "SCT140 FEW270 BKN400", Preset6 = "SCT080 FEW400", Preset7 = "BKN075 SCT210 SCT400",
            Preset8 = "SCT180 FEW360 FEW400", Preset9 = "BKN075 SCT200 FEW410", Preset10 = "SCT180 FEW360 FEW400",
            Preset11 = "BKN180 BKN320 FEW410", Preset12 = "BKN120 SCT220 FEW410", Preset13 = "BKN120 BKN260 FEW410",
            Preset14 = "BKN070 FEW410", Preset15 = "SCT140 BKN240 FEW400", Preset16 = "BKN140 BKN280 FEW400",
            Preset17 = "BKN070 BKN200 BKN320", Preset18 = "BKN130 BKN250 BKN380", Preset19 = "OVC090 BKN230 BKN310",
            Preset20 = "BKN130 BKN280 FEW380", Preset21 = "BKN070 OVC170", Preset22 = "OVC070 BKN170",
            Preset23 = "OVC110 BKN180 SCT320", Preset24 = "OVC030 OVC170 BKN340", Preset25 = "OVC120 OVC220 OVC400",
            Preset26 = "OVC090 BKN230 SCT320", Preset27 = "OVC080 BKN250 BKN340",
            RainyPreset1 = "OVC030 OVC280 FEW400 RA", RainyPreset2 = "OVC030 SCT180 FEW400 RA",
            RainyPreset3 = "OVC060 OVC190 SCT340 RA", RainyPreset4 = "SCT080 FEW360 -RA",
            RainyPreset5 = "BKN070 BKN200 BKN320 -RA", RainyPreset6 = "OVC090 BKN230 BKN310 -RA",
            NEWRAINPRESET4 = "SCT080 SCT120 RA",
        }
        local okG, gH = pcall(land.getHeight, { x = p.x, y = p.z })
        local ground_ft = (okG and type(gH) == "number" and gH or 0) * M_TO_FT
        local function ft(n) return UNITS.altText(n, 100, 10) end   -- nearest 100 ft / 10 m
        local function dist(m)
            if m >= 50000 then return USE_NAUTICAL_MILES and "27 NM+" or "50 km+" end
            if USE_NAUTICAL_MILES then return string.format("%.1f NM", m / M_PER_NM) end
            return m < 5000 and string.format("%.1f km", m / 1000) or string.format("%.0f km", m / 1000)
        end
        local cl = type(wx.clouds) == "table" and wx.clouds or {}
        local base_ft = (tonumber(cl.base) or 0) * M_TO_FT
        local layers, precip = {}, nil
        local preset = cl.preset and PRESETS[cl.preset]
        if preset then
            local shift
            for cov, h, rain in preset:gmatch("(%u%u%u)(%d%d%d)") do
                local hft = tonumber(h) * 100
                shift = shift or (base_ft - hft)
                layers[#layers + 1] = { cov = cov, base = hft + shift }
            end
            precip = preset:match("%-RA") and "light rain" or (preset:match(" RA") and "rain") or nil
        else
            local d = tonumber(cl.density) or 0
            if d > 0 then
                local cov = d <= 2 and "FEW" or (d <= 5 and "SCT" or (d <= 8 and "BKN" or "OVC"))
                layers[1] = { cov = cov, base = base_ft, top = base_ft + (tonumber(cl.thickness) or 0) * M_TO_FT }
            end
            local pr = tonumber(cl.iprecptns) or 0
            precip = ({ [1] = "rain", [2] = "thunderstorm", [3] = "snow", [4] = "snowstorm" })[pr]
        end
        local cloudLine
        if #layers == 0 and cl.preset and not preset then
            cloudLine = string.format("Cloud: preset %s, base %s (%s above ground here)", tostring(cl.preset),
                ft(base_ft), ft(math.max(0, base_ft - ground_ft)))
        elseif #layers == 0 then
            cloudLine = "Cloud: clear"
        else
            local low = layers[1]
            cloudLine = string.format("Cloud: %s %s (%s above ground here%s)", low.cov, ft(low.base),
                ft(math.max(0, low.base - ground_ft)),
                low.base > alt_ft and string.format(", %s above you", ft(low.base - alt_ft))
                    or string.format(", %s below you", ft(alt_ft - low.base)))
            local ceil
            for _, l in ipairs(layers) do if l.cov == "BKN" or l.cov == "OVC" then ceil = l; break end end
            cloudLine = cloudLine .. "\nCeiling: " .. (ceil and string.format("%s (%s above ground)", ft(ceil.base),
                ft(math.max(0, ceil.base - ground_ft))) or "none")
            if #layers > 1 then
                local more = {}
                for i = 2, #layers do more[#more + 1] = layers[i].cov .. " " .. ft(layers[i].base) end
                cloudLine = cloudLine .. "\nAbove: " .. table.concat(more, ", ")
            elseif low.top then
                cloudLine = cloudLine .. "\nTops: " .. ft(low.top)
            end
        end
        local visM = type(wx.visibility) == "table" and tonumber(wx.visibility.distance) or nil
        local visLine = "Visibility: " .. (visM and dist(visM) or "?")
        local fog = type(wx.fog) == "table" and wx.fog or nil
        if wx.enable_fog and fog and (tonumber(fog.visibility) or 0) > 0 then
            local top_ft = (tonumber(fog.thickness) or 0) * M_TO_FT
            visLine = visLine .. string.format("; fog up to %s, %s in it%s", ft(top_ft), dist(tonumber(fog.visibility)),
                (alt_ft - ground_ft) <= top_ft and " (you are in it)" or "")
        end
        if wx.enable_dust and tonumber(wx.dust_density) then
            visLine = visLine .. "; dust, " .. dist(tonumber(wx.dust_density))
        end
        if precip then visLine = visLine .. "; " .. precip end
        msg = msg .. "\n" .. cloudLine .. "\n" .. visLine .. "\n(mission weather)"
    end

    outTextLocal(msg, 10)

end

----------------------------------------------------------------
-- Fuel helpers
----------------------------------------------------------------
local function sampleFuelBurn()
    local u = getPlayerUnit()
    if not u then
        lastFuelSampleFrac  = nil
        lastFuelSampleTime  = nil
        fuelBurnFracPerHour = nil
        return
    end

    local now = timer.getTime()
    local f   = u:getFuel()

    if lastFuelSampleFrac and lastFuelSampleTime then
        local dt = now - lastFuelSampleTime
        if dt >= 180 then
            local df = lastFuelSampleFrac - f
            if df > 0 then
                local fracPerSec      = df / dt
                fuelBurnFracPerHour   = fracPerSec * 3600
            end
            lastFuelSampleFrac = f
            lastFuelSampleTime = now
            return
        end
    end

    if not lastFuelSampleFrac or not lastFuelSampleTime then
        lastFuelSampleFrac = f
        lastFuelSampleTime = now
    end
end

local function estimateFuelAtTargetFraction(dist_m, gs_kts)
    local u = getPlayerUnit()
    if not u then return nil end

    local fNow = u:getFuel()
    if not fNow then return nil end
    if not fuelBurnFracPerHour or fuelBurnFracPerHour <= 0 then return nil end
    if not gs_kts or gs_kts <= 1 then return nil end

    local dist_nm = dist_m / M_PER_NM
    local ete_hr  = dist_nm / gs_kts

    local burnFrac = fuelBurnFracPerHour * ete_hr
    local fAtTgt   = fNow - burnFrac

    return fAtTgt, ete_hr
end

local function estimateEnduranceHours()
    local u = getPlayerUnit()
    if not u then return nil end

    local fNow = u:getFuel()
    if not fNow then return nil end
    if not fuelBurnFracPerHour or fuelBurnFracPerHour <= 0 then return nil end

    return fNow / fuelBurnFracPerHour
end


----------------------------------------------------------------
-- Weapons / ammo helper
----------------------------------------------------------------
local function showPlayerAmmo()
    local u = getPlayerUnit()
    if not u then
        outTextLocal("Copilot Weapons: No player aircraft detected", 5)
        return
    end

    local ammo = u:getAmmo()
    if not ammo or #ammo == 0 then
        outTextLocal("Copilot Weapons: No ammo data available", 5)
        return
    end

    local lines = {}
    lines[#lines+1] = "Copilot Weapons"

    for _, entry in ipairs(ammo) do
        local count = entry.count or 0
        local desc  = entry.desc or {}
        local typeName = desc.typeName or "UNKNOWN"
        lines[#lines+1] = string.format("%d x %s", count, typeName)
    end

    local msg = table.concat(lines, "\n")
    outTextLocal(msg, 10)
end

----------------------------------------------------------------
-- Airfield / divert helpers
----------------------------------------------------------------
local function getMaxRunwayLengthM(airbase)
    local runways = airbase:getRunways()
    if not runways then return 0 end
    local maxLen = 0
    for i = 1, #runways do
        local rw = runways[i]
        if rw.length and rw.length > maxLen then
            maxLen = rw.length
        end
    end
    return maxLen
end

----------------------------------------------------------------
-- v0.03: ships and FARPs / helipads in the divert list. Radio frequency
-- from the mission file (env.mission): ship units' "frequency" (Hz, or MHz
-- in old files), FARP / helipad statics' "heliport_frequency" (MHz), with
-- the modulation (0 AM, 1 FM). Looked up by unit name, then unit id.
----------------------------------------------------------------
CREW_TEXT.SITES = { idx = nil,
    BANDS = { VHF = { 118e6, 144e6, 0 }, UHF = { 225e6, 400e6, 0 }, FM = { 30e6, 88e6, 1 } } }   -- set: lo, hi, modulation (Gazelle)

function CREW_TEXT.SITES.toHz(v)
    local n = tonumber(v)
    if not n or n <= 0 then return nil end
    if n < 1000 then n = n * 1e6 elseif n < 1e6 then n = n * 1e3 end   -- MHz / kHz / Hz
    return math.floor(n + 0.5)
end

function CREW_TEXT.SITES.fmt(f)
    if not f or not f.hz then return "" end
    local mhz = string.format("%.3f", f.hz / 1e6):gsub("0+$", ""):gsub("%.$", "")
    return mhz .. " MHz" .. (f.mod == 1 and " FM" or " AM")
end

function CREW_TEXT.SITES.index()
    local S = CREW_TEXT.SITES
    if S.idx then return S.idx end
    local idx = {}
    local m = env and env.mission
    local function name(v)
        local okD, n = pcall(CREW_TEXT.ROUTE.dict, v)
        return (okD and type(n) == "string" and n) or (type(v) == "string" and v) or nil
    end
    local function put(u, hz, mod)
        if not hz then return end
        local e = { hz = hz, mod = tonumber(mod) or 0 }
        local n = name(u.name)
        if n then idx[n] = e end
        if u.unitId then idx["id:" .. tostring(u.unitId)] = e end
    end
    for _, side in pairs((type(m) == "table" and type(m.coalition) == "table") and m.coalition or {}) do
        for _, c in ipairs(type(side) == "table" and side.country or {}) do
            for _, g in ipairs((type(c.ship) == "table" and c.ship.group) or {}) do
                for _, u in ipairs(g.units or {}) do
                    put(u, S.toHz(u.frequency) or S.toHz(g.frequency), u.modulation or g.modulation)
                end
            end
            for _, g in ipairs((type(c.static) == "table" and c.static.group) or {}) do
                for _, u in ipairs(g.units or {}) do
                    put(u, S.toHz(u.heliport_frequency), u.heliport_modulation)
                end
            end
        end
    end
    S.idx = idx
    local n = 0
    for _ in pairs(idx) do n = n + 1 end
    env.info("Copilot: " .. n .. " ship / FARP radio frequencies read from the mission")
    return idx
end

-- { hz =, mod = } for a ship / FARP / helipad airbase, or nil
function CREW_TEXT.SITES.freq(ab)
    local idx = CREW_TEXT.SITES.index()
    local okN, n = pcall(function() return ab:getName() end)
    if okN and n and idx[n] then return idx[n] end
    local okI, id = pcall(function() return ab:getID() end)
    return okI and id and idx["id:" .. tostring(id)] or nil
end

-- "pad" (helipad / FARP), "ship", or nil (airfield)
function CREW_TEXT.SITES.kind(ab)
    local ok, desc = pcall(function() return ab:getDesc() end)
    local cat = ok and desc and desc.category
    if cat == Airbase.Category.HELIPAD then return "pad" end
    if Airbase.Category.SHIP and cat == Airbase.Category.SHIP then return "ship" end
    return nil
end

local function findNearestFriendlyAirfields(minRunwayFt, maxCount)
    local result = {}

    local playerPos = getPlayerPos()
    if not playerPos then return result end

    local coa = getPlayerCoalition()
    if not coa then return result end

    local minRwyM = minRunwayFt * FT_TO_M
    -- v0.03: airfields of our coalition; ships and FARPs / helipads of ours and neutral ones
    local lists = { { coa = coa, list = coalition.getAirbases(coa) or {} } }
    if coa ~= 0 then
        local okN, neutral = pcall(coalition.getAirbases, 0)
        if okN and type(neutral) == "table" then lists[2] = { coa = 0, list = neutral } end
    end
    local seen = {}

    for _, L in ipairs(lists) do
      for _, ab in ipairs(L.list) do
        local desc = ab:getDesc()
        local cat = desc and desc.category
        local kind = CREW_TEXT.SITES.kind(ab)
        local okN, abName = pcall(function() return ab:getName() end)
        local key = okN and abName or tostring(ab)
        local want = (cat == Airbase.Category.AIRDROME and L.coa == coa) or (kind and minRwyM <= 0)
        if want and not seen[key] then
            seen[key] = true
            local maxLenM = kind and 0 or getMaxRunwayLengthM(ab)
            if maxLenM >= minRwyM then
                local abPos = ab:getPoint()
                local dx = abPos.z - playerPos.z
                local dz = abPos.x - playerPos.x
                local dist = math.sqrt(dx*dx + dz*dz)
                table.insert(result, {
                    airbase = ab,
                    pos     = abPos,
                    dist    = dist,
                    pad     = kind ~= nil,
                    kind    = kind,
                    brg     = (math.deg(math.atan2(dx, dz)) + 360) % 360,
                    freq    = kind and CREW_TEXT.SITES.freq(ab) or nil,
                })
            end
        end
      end
    end

    table.sort(result, function(a, b) return a.dist < b.dist end)

    local trimmed = {}
    local limit = math.min(maxCount or 5, #result)
    for i = 1, limit do
        trimmed[i] = result[i]
    end
    return trimmed
end

local function clearDivertAirfieldEntries()
    if divertChoiceMenu then
        for _, path in pairs(divertAirfieldItems) do
            navMenu.removeItemForGroup(PLAYER_GROUP_ID, path)
        end
        divertAirfieldItems = {}
    end
end

local function setDivertTarget(airbase, pos, entry)
    if not pos then
        outTextLocal("Copilot: Divert error (no airfield position)", 5)
        return
    end

    nearestMarkIdCounter = nearestMarkIdCounter + 1
    local markId = nearestMarkIdCounter

    if lastNearestMarkId then
        trigger.action.removeMark(lastNearestMarkId)
    end

    if PLAYER_GROUP_ID then
        trigger.action.markToGroup(markId, "Nearest", pos, PLAYER_GROUP_ID, false, "")
    else
        trigger.action.markToAll(markId, "Nearest", pos, true, "")
    end

    lastNearestMarkId = markId
    local okId, abId = pcall(function() return airbase:getID() end)
    local okD, dsc = pcall(function() return airbase:getDesc() end)
    local kind = CREW_TEXT.SITES.kind(airbase)   -- v0.03: ships count as pads (four approach directions)
    local pad = kind ~= nil or (okD and dsc and dsc.category == Airbase.Category.HELIPAD) or false
    local freq = (entry and entry.freq) or (kind and CREW_TEXT.SITES.freq(airbase)) or nil
    CREW_TEXT.RADIO.divert = { id = okId and abId or nil, name = airbase:getName(), ab = airbase, pad = pad,
                               kind = kind, freq = freq }

    activeMarker = {
        id  = markId,
        pos = pos,
        txt = "Nearest",
        tag = "NEAREST"
    }
    if CREW_TEXT.DF.divert then   -- v3.2: the divert DF beacon moves with the divert
        CREW_TEXT.DF.stopDivert(true)
        CREW_TEXT.DF.startDivert()
    end

    NAV_ACTIVE = true

    local nhMark = CREW_TEXT.DF.notHere("F10 marks")   -- Middle Way r1: no Nearest mark in the client world
    outTextLocal(nhMark and string.format("Copilot: Divert set on %s – BRG/RNG ACTIVE (no Nearest mark - %s)", airbase:getName(), nhMark)
        or string.format("Copilot: Divert mark set on %s (Nearest) – BRG/RNG ACTIVE", airbase:getName()),
        7
    )
    if CREW_TEXT.VEC and CREW_TEXT.VEC.buildMenu then pcall(CREW_TEXT.VEC.buildMenu) end   -- v3.21
    if CREW_TEXT.DIVMAP then                                          -- v3.14: fold the map
        local okM, errM = pcall(CREW_TEXT.DIVMAP.request, true)
        if not okM then env.error("Copilot: diversion strip map error: " .. tostring(errM)) end
    end
end

local function buildDivertAirfieldMenu()
    if not divertChoiceMenu then return end

    clearDivertAirfieldEntries()

    local list = findNearestFriendlyAirfields(divertMinRwyFt, 6)
    if #list == 0 then
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            "None found",
            divertChoiceMenu,
            function()
                outTextLocal("Copilot: No suitable divert airfields found", 5)
            end
        )
        divertAirfieldItems[1] = path
        return
    end

    for i, entry in ipairs(list) do
        local ab  = entry.airbase
        local dist_nm = entry.dist / M_PER_NM
        -- v0.03: bearing and distance from here, the ship's / FARP's frequency if the mission sets one
        local brgStr = fmtBearing(entry.brg, getPlayerPos()):gsub("°", "")
        local label = string.format("%s%s (%s %.1f NM%s)", ab:getName(),
            entry.kind == "ship" and " [ship]" or (entry.pad and " [pad]" or ""), brgStr, dist_nm,
            entry.freq and (", " .. CREW_TEXT.SITES.fmt(entry.freq)) or "")
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            divertChoiceMenu,
            function()
                setDivertTarget(ab, entry.pos, entry)
            end
        )
        divertAirfieldItems[i] = path
    end
end

local function setDivertMinRunway(ft)
    divertMinRwyFt = ft
    outTextLocal(ft == 0 and "Copilot: Divert list: all landing sites (airfields, helipads, FARPs)"
        or string.format("Copilot: Divert list: airfields with %d ft of runway or more", ft), 5)
    buildDivertAirfieldMenu()
end

local function buildDivertMenu()
    if divertMenuRoot or not PLAYER_GROUP_ID then return end

    divertMenuRoot = navMenu.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Nearest",
        menuRoot
    )
    divertLenMenu = navMenu.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "RWY Length",
        divertMenuRoot
    )

    for _, ft in ipairs(DIVERT_MIN_RWY_OPTIONS_FT) do
        local label = ft == 0 and "All Sites" or string.format("%d ft RWY", ft)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            divertLenMenu,
            function() setDivertMinRunway(ft) end
        )
        divertLenItems[ft] = path
    end

    divertChoiceMenu = navMenu.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Airfields",
        divertMenuRoot
    )

    buildDivertAirfieldMenu()

    local divertTune = navMenu.addSubMenuForGroup(PLAYER_GROUP_ID, "Tune Radios", divertMenuRoot)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "VHF AM to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("VHF") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "UHF to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("UHF") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "FM to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("FM") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "ADF to Beacon", divertTune,
        function() CREW_TEXT.DF.tuneDivert() end)
    if CREW_TEXT.VEC then                                                         -- v3.21 runway choice
        CREW_TEXT.VEC.menu = navMenu.addSubMenuForGroup(PLAYER_GROUP_ID, "Vectors Final", divertMenuRoot)
        CREW_TEXT.VEC.items = {}
        CREW_TEXT.VEC.buildMenu()
    end
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "Divert Beacon", divertMenuRoot,
        function() CREW_TEXT.DF.toggleDivert() end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "Strip Map", divertMenuRoot,       -- v3.14
        function() CREW_TEXT.DIVMAP.request(false) end)

    navMenu.addCommandForGroup(
        PLAYER_GROUP_ID,
        "Refresh List",
        divertChoiceMenu,
        function()
            buildDivertAirfieldMenu()
            outTextLocal("Copilot: Divert list refreshed", 3)
        end
    )

    navMenu.addCommandForGroup(
        PLAYER_GROUP_ID,
        "Signal Flares",
        divertMenuRoot,
        function()
            local nh = CREW_TEXT.DF.notHere("Signal flares")   -- Middle Way r1: no flares in the client world
            if nh then outTextLocal("Copilot: " .. nh .. ".", 5); return end
            if not activeMarker or activeMarker.tag ~= "NEAREST" then
                outTextLocal("Copilot: No divert airfield selected. Use Nearest > Airfields first.", 5)
                return
            end
            local pos = activeMarker.pos
            local color = trigger.flareColor.Green
            local now = timer.getTime()

            for i = 0, 4 do
                timer.scheduleFunction(
                    function()
                        trigger.action.signalFlare(pos, color, 0)
                    end,
                    {},
                    now + i * 2
                )
            end
            outTextLocal("Copilot: Signal flares fired at divert airfield", 5)
        end
    )
end

----------------------------------------------------------------
-- BR helpers
----------------------------------------------------------------
local function getGridBearingAndRange(fromPt, toPt)
    local dx = toPt.z - fromPt.z
    local dz = toPt.x - fromPt.x
    local dist = math.sqrt(dx*dx + dz*dz)
    local headingTrue = math.deg(math.atan2(dx, dz))
    if headingTrue < 0 then headingTrue = headingTrue + 360 end
    return headingTrue, dist
end

local function formatBR(bearingGrid, dist_m, pos)
    local brgStr = fmtBearing(bearingGrid, pos)

    local distStr
    if USE_NAUTICAL_MILES then
        local dist_nm = dist_m / M_PER_NM
        distStr = string.format("%.1f NM", dist_nm)
    else
        if dist_m < 1000 then
            distStr = string.format("%.0f m", dist_m)
        else
            distStr = string.format("%.1f km", dist_m / 1000)
        end
    end

    return brgStr, distStr
end

----------------------------------------------------------------
-- Fuel display (needs BR helpers above)
----------------------------------------------------------------
local function formatHoursHM(hours)
    if not hours or hours < 0 then return "---" end
    local totalMin = math.floor(hours * 60 + 0.5)
    return string.format("%d:%02d", math.floor(totalMin / 60), totalMin % 60)
end

-- Fuel readout (Status > Fuel State; v3.13: no periodic display any more)
updateFuelDisplay = function()

    local u = getPlayerUnit()
    if not u then
        outTextLocal("Copilot Fuel: No player aircraft detected", 5)
        return
    end

    local f = u:getFuel()          -- fraction of internal capacity (>1 with drop tanks)
    if not f then
        outTextLocal("Copilot Fuel: Fuel data unavailable", 5)
        return
    end

    local desc = u:getDesc() or {}
    local maxKg = desc.fuelMassMax
    local lines = { "Copilot Fuel" }

    if maxKg and maxKg > 0 then
        lines[#lines+1] = string.format("Fuel: %s (%.0f%%)", UNITS.weightText(f * maxKg), f * 100)
    else
        lines[#lines+1] = string.format("Fuel: %.0f%%", f * 100)
    end

    if fuelBurnFracPerHour and fuelBurnFracPerHour > 0 then
        if maxKg and maxKg > 0 then
            lines[#lines+1] = string.format("Burn: %s/hr", UNITS.weightText(fuelBurnFracPerHour * maxKg))
        else
            lines[#lines+1] = string.format("Burn: %.0f%%/hr", fuelBurnFracPerHour * 100)
        end
        lines[#lines+1] = "Endurance: " .. formatHoursHM(estimateEnduranceHours())

        local p = getPlayerPos()
        if p and activeMarker and activeMarker.pos then
            local _, dist_m = getGridBearingAndRange(p, activeMarker.pos)
            local _, gs_kts = getPlayerGroundTrackAndSpeed()
            local fAtTgt, ete_hr = estimateFuelAtTargetFraction(dist_m, gs_kts)
            if not gs_kts or gs_kts < FUEL_SHORT_MIN_KTS then
                lines[#lines+1] = string.format("At %s: - (below %d kt)", activeMarker.tag or "TGT", FUEL_SHORT_MIN_KTS)
            elseif fAtTgt then
                local atStr = (maxKg and maxKg > 0) and UNITS.weightText(math.max(0, fAtTgt) * maxKg)
                    or string.format("%.0f%%", fAtTgt * 100)
                lines[#lines+1] = string.format("At %s: %s (ETE %s)%s",
                    activeMarker.tag or "TGT", atStr, formatHoursHM(ete_hr),
                    fAtTgt < 0 and "  ** INSUFFICIENT FUEL **" or "")
            end
        end
    else
        lines[#lines+1] = "Burn rate: calculating (needs ~3 min of flight)"
    end

    outTextLocal(table.concat(lines, "\n"), 10, "fuel")
end

----------------------------------------------------------------
-- Spoken readouts (v2.8). Sentences are built from word pieces in the
-- mod's Sounds folder (w_*, d_0-9, n_10-19, n_20-90, n_hundred) and sent
-- to the mod as text key "say". Needs the DCSCrew mod.
----------------------------------------------------------------
local VOICE_READOUTS         = true   -- Settings > Voice Readouts
local VOICE_BEARING_INTERVAL = 180    -- s between automatic bearing calls (nav updates on, no bomb run)
local VOICE_FUEL_INTERVAL    = 900    -- s between automatic fuel calls (once the burn rate is known)
local FUEL_LOW_FRAC          = 0.25   -- "fuel low" warning below this (fraction), if the capacity is unknown
local FUEL_LOW_LB            = 150    -- "fuel low" warning below this (lb). Gazelle: about 85 l, some 20 %
                                      -- of the 445 l tank, before the COMB light (under 50 l usable).
                                      -- ASSUMED - not tested in DCS
local lastBearingSay, lastFuelSay = -1e9, -1e9
local lastSayMarker          = nil
local fuelLowWarned          = false
local fuelShortWarnedFor     = nil    -- marker the "not enough fuel" warning was given for

-- Minor fix 9 (Toni, 13 Dec): while radar vectors are on, no automatic steering cues (the
-- "Steer ..., range ..., ... minutes to run" call and "Turn left / right for track"); the
-- controller's headings are the only steering. Vectors are the crew's own (CREW_TEXT.VEC.on,
-- wheel / menu) or the strip map's (Common\ATC\ATCVectors.lua in the hook, which sets the
-- global DCSCREW_VEC = { on = true|false } here - in the mission or, on an MP client, the
-- client sandbox; ASSUMED: same route as DCSCREW_ATC, core RL.vecToCrew). Requested
-- calls (wheel / menu "Bearing") still answer. Cues resume when the vectors end.
-- Returns true = keep quiet; logs one line per kind and minute while it does.
CREW_TEXT.CUES_QUIET = { LOG_S = 60, last = {}, n = 0 }
function CREW_TEXT.cuesQuiet(what)
    if not ((CREW_TEXT.VEC and CREW_TEXT.VEC.on) or (type(DCSCREW_VEC) == "table" and DCSCREW_VEC.on == true)) then return false end
    local q, t = CREW_TEXT.CUES_QUIET, timer.getTime()
    q.n = q.n + 1
    if not q.last[what] or t - q.last[what] >= q.LOG_S then
        q.last[what] = t
        env.info("Copilot: vectors on - automatic " .. tostring(what) .. " cue suppressed (" .. q.n .. " so far)")
    end
    return true
end

-- 0-999 as word pieces ("one hundred and twenty five")
local function numberPieces(n, out)
    out = out or {}
    n = math.floor((tonumber(n) or 0) + 0.5)
    if n < 0 then n = 0 end
    if n > 9999 then n = 9999 end
    if n >= 1000 then
        out[#out + 1] = "d_" .. math.floor(n / 1000)
        out[#out + 1] = "n_thousand"
        n = n % 1000
        if n == 0 then return out end
        if n < 100 then out[#out + 1] = "w_and" end
    end
    if n >= 100 then
        out[#out + 1] = "d_" .. math.floor(n / 100)
        out[#out + 1] = "n_hundred"
        n = n % 100
        if n == 0 then return out end
        out[#out + 1] = "w_and"
    end
    if n < 10 then
        out[#out + 1] = "d_" .. n
    elseif n < 20 then
        out[#out + 1] = "n_" .. n
    else
        out[#out + 1] = "n_" .. (math.floor(n / 10) * 10)
        if n % 10 > 0 then out[#out + 1] = "d_" .. (n % 10) end
    end
    return out
end

local function addAll(list, more)
    for _, v in ipairs(more) do list[#list + 1] = v end
    return list
end

-- "/" in the list = short pause (GROUP_GAP_S in the mod) between word groups
local GROUP_BREAK = { w_range = true, w_endurance = true, fuel_calc = true, fuel_short = true, w_at_target = true }
local function sayPieces(list)
    if not crewModPresent() then return false end
    local out = {}
    for i, v in ipairs(list) do
        if i > 1 and GROUP_BREAK[v] and out[#out] ~= "/" then out[#out + 1] = "/" end
        out[#out + 1] = v
    end
    crewText(table.concat(out, ","), "say")
    return true
end

-- "Steer one two five, range twenty four miles, six minutes to run"
local function bearingPieces()
    local p = getPlayerPos()
    if not p or not activeMarker or not activeMarker.pos then return nil end
    local brg, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local disp = toDisplayBearing(brg, p)
    local deg = math.floor(disp + 0.5) % 360
    if deg == 0 then deg = 360 end
    local str = string.format("%03d", deg)
    local list = { "w_steer", "d_" .. str:sub(1, 1), "d_" .. str:sub(2, 2), "d_" .. str:sub(3, 3) }
    local dist = USE_NAUTICAL_MILES and dist_m / M_PER_NM or dist_m / 1000
    local d = math.floor(dist + 0.5)
    if d >= 1 then
        list[#list + 1] = "w_range"
        addAll(list, numberPieces(d))
        if USE_NAUTICAL_MILES then
            list[#list + 1] = (d == 1) and "w_mile" or "w_miles"
        else
            list[#list + 1] = (d == 1) and "w_kilometre" or "w_kilometres"
        end
    end
    local _, gs_kts = getPlayerGroundTrackAndSpeed()
    if gs_kts and gs_kts > 30 then
        local m = math.floor((dist_m / M_PER_NM) / gs_kts * 60 + 0.5)
        if m >= 1 and m <= 999 then
            list[#list + 1] = "/"
            addAll(list, numberPieces(m))
            list[#list + 1] = (m == 1) and "w_minute_to_run" or "w_minutes_to_run"
        end
    end
    return list
end

local function sayBearing(manual)
    local list = bearingPieces()
    if not list then
        if manual then outTextLocal("Copilot: No active marker selected", 3) end
        return false
    end
    lastBearingSay = timer.getTime()
    if not sayPieces(list) then
        if manual then outTextLocal("Copilot: spoken readouts need the DCSCrew mod", 5) end
        return false
    end
    return true
end

-- fuel as word pieces: "eight hundred and twenty pounds" / "... kilograms" (Settings >
-- Metric/Imperial), or "sixty percent"; to the nearest 10
local function fuelAmountPieces(list, frac, maxKg)
    if maxKg and maxKg > 0 then
        local w, _, word = UNITS.weight(math.max(0, frac) * maxKg)
        addAll(list, numberPieces(math.floor(w / 10 + 0.5) * 10))
        list[#list + 1] = word
    else
        addAll(list, numberPieces(frac * 100))
        list[#list + 1] = "w_percent"
    end
end

-- "Fuel eight hundred and twenty pounds, endurance one hour ten minutes, at the target five hundred pounds"
local function fuelPieces()
    local u = getPlayerUnit()
    if not u then return nil end
    local f = u:getFuel()
    if not f then return nil end
    local maxKg = (u:getDesc() or {}).fuelMassMax
    local list = { "w_fuel" }
    fuelAmountPieces(list, f, maxKg)
    if not (fuelBurnFracPerHour and fuelBurnFracPerHour > 0) then
        list[#list + 1] = "fuel_calc"
        return list, f
    end
    local hours = estimateEnduranceHours()
    if hours then
        local totalMin = math.floor(hours * 60 + 0.5)
        local h, m = math.floor(totalMin / 60), totalMin % 60
        list[#list + 1] = "w_endurance"
        if h > 0 then
            addAll(list, numberPieces(h))
            list[#list + 1] = (h == 1) and "w_hour" or "w_hours"
        end
        if m > 0 or h == 0 then
            addAll(list, numberPieces(m))
            list[#list + 1] = (m == 1) and "w_minute" or "w_minutes"
        end
    end
    local p = getPlayerPos()
    if p and activeMarker and activeMarker.pos then
        local _, dist_m = getGridBearingAndRange(p, activeMarker.pos)
        local _, gs_kts = getPlayerGroundTrackAndSpeed()
        local fAtTgt = estimateFuelAtTargetFraction(dist_m, gs_kts)
        if fAtTgt and gs_kts and gs_kts >= FUEL_SHORT_MIN_KTS then   -- v0.02
            if fAtTgt < 0 then
                list[#list + 1] = "fuel_short"
            else
                list[#list + 1] = "w_at_target"
                fuelAmountPieces(list, fAtTgt, maxKg)
            end
        end
    end
    return list, f
end

local function sayFuel(manual)
    local list = fuelPieces()
    if not list then
        if manual then outTextLocal("Copilot Fuel: No player aircraft detected", 5) end
        return false
    end
    lastFuelSay = timer.getTime()
    if not sayPieces(list) then
        if manual then outTextLocal("Copilot: spoken readouts need the DCSCrew mod", 5) end
        return false
    end
    return true
end

-- Called from the main loop: automatic bearing/fuel calls and fuel warnings.
local function voiceReadoutsStep()
    if not VOICE_READOUTS then return end
    local now = timer.getTime()
    local u = getPlayerUnit()
    if not u then return end

    -- fuel warnings (also from the .miz without the mod, via navSound)
    local f = u:getFuel()
    if f then
        local maxKg = (u:getDesc() or {}).fuelMassMax
        local lowFrac = (maxKg and maxKg > 0) and FUEL_LOW_LB / (maxKg * KG_TO_LB) or FUEL_LOW_FRAC
        if f < lowFrac and not fuelLowWarned then
            fuelLowWarned = true
            navSound("fuel_low.ogg")
            outTextLocal((maxKg and maxKg > 0) and ("Copilot Fuel: LOW - " .. UNITS.weightText(f * maxKg))
                or string.format("Copilot Fuel: LOW - %.0f%%", f * 100), 8)
        elseif f > lowFrac + 0.05 then
            fuelLowWarned = false              -- refuelled / new sortie
        end
        local p = getPlayerPos()
        if p and activeMarker and activeMarker.pos and fuelShortWarnedFor ~= activeMarker then
            local _, dist_m = getGridBearingAndRange(p, activeMarker.pos)
            local _, gs_kts = getPlayerGroundTrackAndSpeed()
            local fAtTgt = estimateFuelAtTargetFraction(dist_m, gs_kts)
            if fAtTgt and fAtTgt < 0 and gs_kts and gs_kts >= FUEL_SHORT_MIN_KTS then   -- v0.02
                fuelShortWarnedFor = activeMarker
                navSound("fuel_short.ogg")
                outTextLocal("Copilot Fuel: ** INSUFFICIENT FUEL to reach " .. tostring(activeMarker.tag) .. " **", 8)
            end
        end
    end

    if not crewModPresent() then return end
    if NAV_ACTIVE and not BombCalcState.active and activeMarker and activeMarker.pos then
        if activeMarker ~= lastSayMarker or now - lastBearingSay >= VOICE_BEARING_INTERVAL then
            if not CREW_TEXT.cuesQuiet("steer") then   -- minor fix 9: not while vectors are on
                lastSayMarker = activeMarker
                sayBearing(false)
            else   -- the held call is dropped, not saved up: the cues resume one interval after the vectors end
                lastSayMarker = activeMarker
                lastBearingSay = now
            end
        end
    end
    if fuelBurnFracPerHour and fuelBurnFracPerHour > 0 and not BombCalcState.active
       and now - lastFuelSay >= VOICE_FUEL_INTERVAL then
        sayFuel(false)
    end
end

----------------------------------------------------------------
-- Mission waypoint helpers (MIST)
----------------------------------------------------------------
-- v3.6: read env.mission directly first (MIST only as a fallback), finding the group by name or by
-- the player's unit name. Waypoint names stored as dictionary keys are
-- resolved, and Vec2 "point" waypoints get x / y. CREW_TEXT.ROUTE.source
-- says where the route came from (for the bomb-run message).
CREW_TEXT.ROUTE = { source = nil }

function CREW_TEXT.ROUTE.dict(v)
    if type(v) ~= "string" then return v end
    if v:match("^DictKey_") and env.getValueDictByKey then
        local ok, r = pcall(env.getValueDictByKey, v)
        if ok and type(r) == "string" and r ~= "" then return r end
    end
    return v
end

function CREW_TEXT.ROUTE.fix(points)
    local out = {}
    for i, pt in ipairs(points or {}) do
        local p = {}
        for k, v in pairs(pt) do p[k] = v end
        if (not p.x or not p.y) and type(p.point) == "table" then p.x, p.y = p.point.x, p.point.y end
        p.name = CREW_TEXT.ROUTE.dict(p.name)
        if p.x and p.y then out[#out + 1] = p end
    end
    return out
end

function CREW_TEXT.ROUTE.fromMission()
    local R = CREW_TEXT.ROUTE
    if not (env.mission and env.mission.coalition) then return nil end
    for _, side in pairs(env.mission.coalition) do
        for _, cntry in pairs(type(side) == "table" and side.country or {}) do
            for _, cat in ipairs({ "plane", "helicopter" }) do
                for _, g in pairs(type(cntry[cat]) == "table" and cntry[cat].group or {}) do
                    local hit = R.dict(g.name) == PLAYER_GROUP_NAME
                    if not hit and PLAYER_UNIT_NAME then
                        for _, u in pairs(g.units or {}) do
                            if R.dict(u.name) == PLAYER_UNIT_NAME then hit = true end
                        end
                    end
                    if hit and g.route and g.route.points then return g.route.points end
                end
            end
        end
    end
    return nil
end

local function getPlayerRoutePoints()
    if not PLAYER_GROUP_NAME then return {} end
    local R = CREW_TEXT.ROUTE
    local route
    -- v3.6: the mission file first, MIST only as a fallback (a second, older
    -- MIST loaded by the mission broke the MIST lookup)
    do
        local ok, r = pcall(R.fromMission)
        if ok and type(r) == "table" and #r > 0 then route, R.source = r, "mission file" end
    end
    if not route and mist and mist.getGroupRoute then
        local ok, r = pcall(mist.getGroupRoute, PLAYER_GROUP_NAME, false)
        if ok and type(r) == "table" and #r > 0 then route, R.source = r, "MIST" end
    end
    if not route then
        R.source = nil
        return {}
    end
    return R.fix(route)
end

local function clearWaypointMenu()
    if not menuSelectWpRoot then return end
    for _, path in pairs(waypointMenuItems) do
        navMenu.removeItemForGroup(PLAYER_GROUP_ID, path)
    end
    waypointMenuItems = {}
end

local function selectWaypointFunc(idx, pos, name)
    return function()
        if not pos then
            outTextLocal("Copilot: Waypoint position invalid", 5)
            return
        end
        activeMarker = {
            id  = idx,
            pos = { x = pos.x, y = pos.y or 0, z = pos.z },
            txt = name or ("WP" .. tostring(idx)),
            tag = "WP" .. tostring(idx)
        }
        outTextLocal(
            string.format("Copilot: Selected waypoint %s", activeMarker.txt),
            5
        )
        if isLZName(activeMarker.txt) and CREW_TEXT.LZ then pcall(CREW_TEXT.LZ.brief, activeMarker, true) end
    end
end

rebuildWaypointMenu = function()
    if not menuSelectWpRoot or not PLAYER_GROUP_ID then return end

    clearWaypointMenu()
    local pts = getPlayerRoutePoints()
    if not pts or #pts == 0 then
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            "No WPTs",
            menuSelectWpRoot,
            function()
                outTextLocal("Copilot: No mission waypoints available for this aircraft", 5)
            end
        )
        waypointMenuItems["none"] = path
        return
    end

    for i, pt in ipairs(pts) do
        local pos = { x = pt.x, y = pt.alt or 0, z = pt.y }
        local wpName = (pt.name and pt.name ~= "") and pt.name or ("WP" .. tostring(i))
        local label = string.format("%s (index %d)", wpName, i)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            menuSelectWpRoot,
            selectWaypointFunc(i, pos, wpName)
        )
        waypointMenuItems[i] = path
    end
end

----------------------------------------------------------------
-- Strip map route (v2.9). Sent to the DCSCrew window as text key
-- "route": "g,<group>", "t,<map>" (env.mission.theatre), then one "w,<idx>,<x>,<z>,<lat>,<lon>,<alt m>,
-- <speed kt>,<name>" line per waypoint and "a,<idx>" for the waypoint
-- chosen in DCT Waypoint (0 = none). The mod writes it to a CSV and
-- builds the leg maps. Flag 11728 = 1 from the mod asks for a resend.
----------------------------------------------------------------
local CREW_ROUTE = { RESEND = "11728", POLL_S = 2, MAX_WP = 30 }
local crewRouteLast, crewRouteSentAt = nil, -1e9

local function crewRouteText()
    if not PLAYER_GROUP_NAME then return nil end
    local pts = getPlayerRoutePoints()
    if not pts or #pts < 2 then return nil end
    local lines = { "g," .. (PLAYER_GROUP_NAME:gsub("[,\n\r]", " ")) }
    local theatre = env.mission and env.mission.theatre
    if theatre then lines[#lines + 1] = "t," .. tostring(theatre):gsub("[,\n\r]", " ") end
    for i, pt in ipairs(pts) do
        if i > CREW_ROUTE.MAX_WP then break end
        local okLL, lat, lon = pcall(coord.LOtoLL, { x = pt.x, y = 0, z = pt.y })
        if not okLL then lat, lon = 0, 0 end
        local name = (pt.name and pt.name ~= "") and tostring(pt.name) or ""
        name = name:gsub("[,\n\r\1]", " "):sub(1, 16)
        lines[#lines + 1] = string.format("w,%d,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s",
            i, pt.x, pt.y, lat, lon, tonumber(pt.alt) or 0, (tonumber(pt.speed) or 0) * 1.943844, name)
    end
    local active = 0
    if activeMarker and activeMarker.id and activeMarker.tag == ("WP" .. tostring(activeMarker.id)) then
        active = tonumber(activeMarker.id) or 0
    end
    lines[#lines + 1] = "a," .. active
    -- DCSCrew 1.12: "m,<id>,<x>,<z>" = the active target (any kind), so the mod can draw a
    -- strip map by itself when it changes. id = "<tag>:<mark id or text>", e.g. "WP3:3", "NEAREST:12"
    if activeMarker and activeMarker.pos and activeMarker.pos.x and activeMarker.pos.z then
        local mid = tostring(activeMarker.tag or "?") .. ":" .. tostring(activeMarker.id or activeMarker.txt or "")
        lines[#lines + 1] = string.format("m,%s,%.0f,%.0f", (mid:gsub("[,\n\r\1]", " ")), activeMarker.pos.x, activeMarker.pos.z)
    end
    lines[#lines + 1] = "v," .. ((CREW_TEXT.DIVMAP.forMarker and CREW_TEXT.DIVMAP.forMarker == activeMarker) and 1 or 0)
    return table.concat(lines, "\n")
end

-- v3.14 diversion strip map: text key "divert" = "g,<group>", "t,<map>",
-- "f,FIX hh:mm", then two "w," lines as in "route" (your position now, the
-- active target). auto = from picking a divert airfield (quiet without the mod).
CREW_TEXT.DIVMAP = { FLAG = "11716", forMarker = nil }
-- quiet (DCSCrew 1.12) = the mod's automatic map on a new target (flag value 2): no texts at all
function CREW_TEXT.DIVMAP.request(auto, quiet)
    if not crewModPresent() then
        if not auto then outTextLocal("Copilot: strip maps need the DCSCrew mod", 5) end
        return false
    end
    local p = getPlayerPos()
    if not p then if not quiet then outTextLocal("Copilot: No player aircraft for a strip map", 5) end; return false end
    local m = activeMarker
    if not m or not m.pos then
        if not quiet then outTextLocal("Copilot: No active waypoint or mark - select one first (Nearest > Airfields)", 5) end
        return false
    end
    local t = (timer.getAbsTime() or 0) % 86400
    local fix = string.format("FIX %02d:%02d", math.floor(t / 3600), math.floor((t % 3600) / 60))
    local dest
    if m.tag == "NEAREST" and CREW_TEXT.RADIO.divert and CREW_TEXT.RADIO.divert.name then
        dest = CREW_TEXT.RADIO.divert.name
    elseif m.tag and m.tag:match("^WP%d+$") then
        dest = (m.txt and m.txt ~= m.tag) and (m.tag .. " " .. m.txt) or m.tag
    else
        dest = m.txt or m.tag or "Target"
    end
    dest = tostring(dest):gsub("[,\n\r\1]", " "):sub(1, 24)
    local _, gs = getPlayerGroundTrackAndSpeed()
    local spd = (gs and gs >= 40) and gs or 0
    local function wline(i, pos, alt, name)
        local okLL, lat, lon = pcall(function() return coord.LOtoLL({ x = pos.x, y = 0, z = pos.z }) end)
        if not okLL or type(lat) ~= "number" then lat, lon = 0, 0 end
        return string.format("w,%d,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s", i, pos.x, pos.z, lat, lon, alt, i == 2 and spd or 0, name)
    end
    local lines = { "g," .. tostring(PLAYER_GROUP_NAME or ""):gsub("[,\n\r]", " ") }
    local theatre = env.mission and env.mission.theatre
    if theatre then lines[#lines + 1] = "t," .. tostring(theatre):gsub("[,\n\r]", " ") end
    lines[#lines + 1] = "f," .. fix
    lines[#lines + 1] = wline(1, p, p.y or 0, fix)
    lines[#lines + 1] = wline(2, m.pos, m.pos.y or 0, dest)
    crewText(table.concat(lines, "\n"), "divert")
    CREW_TEXT.DIVMAP.forMarker = m
    crewRouteLast = nil                       -- resend the route with "v,1"
    if not quiet then outTextLocal(string.format("Copilot: Folding the map - %s to %s (strip-map window)", fix, dest), 6) end
    return true
end

local function crewRouteService()
    if not crewModPresent() then crewRouteLast = nil; return end
    local ok, want = pcall(trigger.misc.getUserFlag, CREW_ROUTE.RESEND)
    if ok and (tonumber(want) or 0) ~= 0 then
        trigger.action.setUserFlag(CREW_ROUTE.RESEND, 0)
        crewRouteLast = nil
    end
    local okD, wantD = pcall(trigger.misc.getUserFlag, CREW_TEXT.DIVMAP.FLAG)   -- v3.14: window's Divert button
    if okD and (tonumber(wantD) or 0) ~= 0 then
        trigger.action.setUserFlag(CREW_TEXT.DIVMAP.FLAG, 0)
        if tonumber(wantD) == 2 then CREW_TEXT.DIVMAP.request(true, true)   -- DCSCrew 1.12: the mod's auto map (new target)
        else CREW_TEXT.DIVMAP.request(false) end                            -- 1 = the window's Divert button
    end
    local text = crewRouteText()
    if text and text ~= crewRouteLast then
        crewRouteLast, crewRouteSentAt = text, timer.getTime()
        crewText(text, "route")
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(crewRouteService)
    if not ok then env.error("Copilot: strip map route error: " .. tostring(err)) end
    return t + CREW_ROUTE.POLL_S
end, nil, timer.getTime() + 3)

-- No bomb run in the Gazelle; kept so the shared code paths stay simple.
stopBombRunSilent = function() end
----------------------------------------------------------------
-- Radar vectors: Nearest > Vectors to Final (you pick the runway, or the
-- approach direction for a helipad / FARP). A controller (Ada, atc_*.ogg
-- in the mod's Sounds folder) vectors you to a three-mile final, arriving
-- at the final approach point at 1,000 ft above the field (QFE). Available
-- while a divert landing site is selected and there is an ATC contact
-- with it (DCSCrew 1.21; before: a radio on its ATC frequency).
-- Flags: 11719 = divert airfield id (copilot -> mod), 11718 = id * 10 +
-- status from the mod (bits 1 VHF AM, 2 UHF, 4 FM; 0 none, 9 no
-- frequency known) - now only for the radio-tuning hint. ATC contact:
-- global DCSCREW_ATC, flags 6741-6744 (CREW_TEXT.VEC.contact). All in CREW_TEXT.VEC (the chunk is
-- at Lua's 200-local limit). Geometry in map-grid metres; headings
-- spoken magnetic.
----------------------------------------------------------------
CREW_TEXT.VEC = {
    FLAG_TUNED = "11718", FLAG_AF = "11719",
    POLL_S = 1, NM = 1852,
    FAP_NM = 3, JOIN_NM = 6, ICPT_DEG = 30, ICPT_LEG_NM = 3, PATTERN_NM = 3.5,
    GATE_FT = 1000, ALT_TOL_FT = 300, DESCENT_FT_PER_NM = 300,
    GAP_S = 8, LEG_GAP_S = 3, DETUNE_S = 5, GAIN_DEG_PER_NM = 30,
    on = false,
}

-- signed angle b - a in (-180, 180]
function CREW_TEXT.VEC.angDiff(a, b)
    local d = (b - a) % 360
    if d > 180 then d = d - 360 end
    return d
end

-- grid bearing (deg) from p to q (x north, z east)
function CREW_TEXT.VEC.brg(p, q)
    return (math.deg(math.atan2(q.z - p.z, q.x - p.x)) + 360) % 360
end

function CREW_TEXT.VEC.dist(p, q)
    local dx, dz = q.x - p.x, q.z - p.z
    return math.sqrt(dx * dx + dz * dz)
end

-- Runway ends (landing directions) from Airbase:getRunways(): grid heading
-- (deg; DCS course is minus the heading, in radians), threshold, length.
function CREW_TEXT.VEC.runwayEnds(ab)
    local ok, rws = pcall(function() return ab:getRunways() end)
    local ends = {}
    if CREW_TEXT.SITES.kind(ab) then return CREW_TEXT.VEC.padEnds(ab) end   -- v0.04: ships, FARPs, pads
    if not ok or type(rws) ~= "table" or #rws == 0 then return CREW_TEXT.VEC.padEnds(ab) end
    for _, rw in ipairs(rws) do
        local c, len = rw.position, tonumber(rw.length) or 0
        if c and rw.course and len > 0 then
            local h0 = (-math.deg(rw.course)) % 360
            for _, h in ipairs({ h0, (h0 + 180) % 360 }) do
                local ux, uz = math.cos(math.rad(h)), math.sin(math.rad(h))
                ends[#ends + 1] = { hdg = h, len = len,
                    thr = { x = c.x - ux * len / 2, z = c.z - uz * len / 2 } }
            end
        end
    end
    if #ends == 0 then return CREW_TEXT.VEC.padEnds(ab) end   -- v0.04: runway entries without data
    return ends
end

-- v0.05: a ship's grid heading (deg) from its orientation, or nil (not a ship)
function CREW_TEXT.VEC.shipHeading(ab)
    if CREW_TEXT.SITES.kind(ab) ~= "ship" then return nil end
    local okP, pos = pcall(function() return ab:getPosition() end)
    if not okP or not pos or not pos.x then return nil end
    return (math.deg(math.atan2(pos.x.z, pos.x.x)) + 360) % 360
end

-- Helipad / FARP (or an airfield without runway data): four approach
-- directions to the pad point, the first into wind (calm: from north).
function CREW_TEXT.VEC.padEnds(ab)
    local ends = {}
    local okP, c = pcall(function() return ab:getPoint() end)
    if not okP or not c then return ends end
    local windFrom, windKt = CREW_TEXT.VEC.wind(ab)
    local base = windKt >= 3 and windFrom or 0
    local shipHdg = CREW_TEXT.VEC.shipHeading(ab)   -- v0.05: a ship: its heading first
    if shipHdg then base = shipHdg end
    for k = 0, 3 do
        ends[#ends + 1] = { hdg = (base + k * 90) % 360, len = 0, pad = true,
                            intoWind = (not shipHdg and k == 0 and windKt >= 3), ship = (shipHdg ~= nil and k == 0),
                            thr = { x = c.x, z = c.z } }
    end
    return ends
end

-- Runway most into wind (headwind component); calm (< 3 kt): the end whose
-- final approach point is nearest to the aircraft.
function CREW_TEXT.VEC.pickRunway(ends, windFrom, windKt, p)
    local V, best, bestScore = CREW_TEXT.VEC, nil, -math.huge
    for _, e in ipairs(ends) do
        local score
        if windKt >= 3 then
            score = math.cos(math.rad(e.hdg - windFrom)) * windKt + e.len * 1e-6
        else
            local h = math.rad(e.hdg)
            local fap = { x = e.thr.x - math.cos(h) * V.FAP_NM * V.NM, z = e.thr.z - math.sin(h) * V.FAP_NM * V.NM }
            score = -(p and V.dist(p, fap) or 0) + e.len * 1e-3
        end
        if score > bestScore then best, bestScore = e, score end
    end
    return best
end

-- runway frame: a = distance out along the final approach (nm, + on the
-- approach side), c = lateral offset (nm, + to the right looking inbound)
function CREW_TEXT.VEC.toRwy(rw, p)
    local h = math.rad(rw.hdg)
    local ux, uz = math.cos(h), math.sin(h)
    local dx, dz = p.x - rw.thr.x, p.z - rw.thr.z
    return -(dx * ux + dz * uz) / CREW_TEXT.VEC.NM, (dz * ux - dx * uz) / CREW_TEXT.VEC.NM
end

function CREW_TEXT.VEC.fromRwy(rw, a, c)
    local h = math.rad(rw.hdg)
    local ux, uz = math.cos(h), math.sin(h)
    local NM = CREW_TEXT.VEC.NM
    return { x = rw.thr.x - ux * a * NM - uz * c * NM, z = rw.thr.z - uz * a * NM + ux * c * NM }
end

-- Points to fly through to the final approach point, from aircraft p:
-- straight in when inside 30 deg of the joining point, else a 30-degree
-- intercept leg, from a base leg (and downwind) when close in or beyond.
function CREW_TEXT.VEC.plan1(rw, p, ext)
    local V = CREW_TEXT.VEC
    local a, c = V.toRwy(rw, p)
    local s = c >= 0 and 1 or -1
    local J = V.JOIN_NM + (ext or 0)
    local wa = J + V.ICPT_LEG_NM * math.cos(math.rad(V.ICPT_DEG))
    local wc = s * V.ICPT_LEG_NM * math.sin(math.rad(V.ICPT_DEG))
    local pts, kind = {}, nil
    local function add(pa, pc, tag) pts[#pts + 1] = { p = V.fromRwy(rw, pa, pc), tag = tag } end
    if a >= J + 1 and math.abs(c) <= (a - J) * math.tan(math.rad(V.ICPT_DEG)) then
        kind = "straight in"
    elseif a >= wa then
        kind = "intercept"
        add(wa, wc, "w")
    else
        kind = "pattern"
        if a < 0.5 then add(0, s * V.PATTERN_NM, "downwind") end
        add(wa, s * V.PATTERN_NM, "base")
        add(wa, wc, "w")
    end
    add(J, 0, "join")
    add(V.FAP_NM, 0, "fap")
    return pts, kind
end

function CREW_TEXT.VEC.pathNm(p, pts)
    local V, d, from = CREW_TEXT.VEC, 0, p
    for _, q in ipairs(pts) do d = d + V.dist(from, q.p); from = q.p end
    return d / V.NM
end

-- High for the distance: a longer final (and so a longer pattern) until
-- there is room to descend at DESCENT_FT_PER_NM with 2 nm to spare.
function CREW_TEXT.VEC.plan(rw, p)
    local V = CREW_TEXT.VEC
    local above = p.y * M_TO_FT - (V.elevFt or 0) - V.GATE_FT
    local need = math.max(0, above) / V.DESCENT_FT_PER_NM + 2
    local pts, kind
    for ext = 0, 30 do
        pts, kind = V.plan1(rw, p, ext)
        if V.pathNm(p, pts) >= need then
            if ext > 0 then kind = kind .. string.format(", final extended to %d nm for the descent", V.JOIN_NM + ext) end
            break
        end
    end
    return pts, kind
end

-- magnetic heading (deg) for a grid heading at the airfield
function CREW_TEXT.VEC.toMag(gridDeg)
    local V = CREW_TEXT.VEC
    return (gridDeg + (V.g2t or 0) - (V.decl or 0)) % 360
end

-- "atc_2,atc_4,atc_0" for 240 (headings 001-360), runway "atc_2,atc_7"
function CREW_TEXT.VEC.digits(n, width)
    local s = string.format("%0" .. width .. "d", n)
    local out = {}
    for ch in s:gmatch("%d") do out[#out + 1] = "atc_" .. ch end
    return out
end

function CREW_TEXT.VEC.rwyNumber(rw)
    local n = math.floor(CREW_TEXT.VEC.toMag(rw.hdg) / 10 + 0.5) % 36
    return n == 0 and 36 or n
end

-- spoken / written name of the landing direction: runway "27" or pad approach "270"
function CREW_TEXT.VEC.dirPieces(rw)
    local V = CREW_TEXT.VEC
    local n = V.rwyNumber(rw)
    if rw.pad then return V.digits(n * 10, 3), string.format("landing direction %03d", n * 10) end
    return V.digits(n, 2), string.format("runway %02d", n)
end

-- voice pieces (one queued line) and the on-screen text
function CREW_TEXT.VEC.say(pieces, text)
    outTextLocal("Controller: " .. text, 10)
    env.info("Copilot: vectors - " .. text)
    if #pieces > 0 and crewModPresent() then crewText(table.concat(pieces, ","), "say") end
end

-- tuned status for the divert airfield from the mod: 0-3, 9, or nil (no answer for this airfield)
-- v0.04: the value for flag 11719. Airfields: the airbase id (the mod looks
-- it up in the map's Radio.lua). Ships / FARPs / helipads: SITE_BASE + the
-- mission frequency in kHz (SITE_BASE alone: none known -> status 9).
CREW_TEXT.VEC.SITE_BASE = 10000000
function CREW_TEXT.VEC.key(d)
    if not d then return 0 end
    if d.kind then
        local khz = (d.freq and d.freq.hz) and math.floor(d.freq.hz / 1000 + 0.5) or 0
        return CREW_TEXT.VEC.SITE_BASE + khz
    end
    return tonumber(d.id) or 0
end

function CREW_TEXT.VEC.tuned(id)
    local ok, v = pcall(trigger.misc.getUserFlag, CREW_TEXT.VEC.FLAG_TUNED)
    v = ok and tonumber(v) or 0
    local d = CREW_TEXT.RADIO.divert
    if d and id and d.id == id then id = CREW_TEXT.VEC.key(d) end   -- v0.04
    if not id or v <= 0 or math.floor(v / 10) ~= id then return nil end
    return v % 10
end

-- DCSCrew 1.21: the ATC contact from the mod (Common/ATC/ATCContact.lua):
-- the global DCSCREW_ATC, or flags 6741 id (0 none, -1 name not resolved),
-- 6742 kind (1 airfield, 2 carrier), 6743 seq, 6744 time when the global is
-- missing or older than the flags. -> { id, kind, name } or nil.
CREW_TEXT.VEC.ATC_FLAGS = { ID = "6741", KIND = "6742", SEQ = "6743" }
function CREW_TEXT.VEC.contact()
    local F = CREW_TEXT.VEC.ATC_FLAGS
    local function flag(n)
        local ok, v = pcall(trigger.misc.getUserFlag, n)
        return ok and tonumber(v) or 0
    end
    local fseq = flag(F.SEQ)
    local g = DCSCREW_ATC
    if type(g) == "table" and (tonumber(g.seq) or 0) >= fseq then
        if tonumber(g.id) == nil or tonumber(g.id) == 0 then return nil end
        return { id = tonumber(g.id), kind = g.kind == "carrier" and "carrier" or "airfield", name = g.name and tostring(g.name) }
    end
    local id = flag(F.ID)
    if id == 0 then return nil end
    return { id = id, kind = flag(F.KIND) == 2 and "carrier" or "airfield" }
end
-- rule from Common/ATC/ATCContact.lua: lower case, letters / digits and bytes >= 128 only
function CREW_TEXT.VEC.atcNorm(s)
    return (string.lower(tostring(s or "")):gsub("[^%w\128-\255]", ""))
end
-- true when contact c is with divert site d: the same airbase id; id -1 (the
-- tracker could not resolve the name): the same name, or a carrier contact
-- ("Marshal" or a ship name) for a ship divert
function CREW_TEXT.VEC.contactWith(c, d)
    if not c or not d then return false end
    if d.id and c.id == d.id then return true end
    if c.id ~= -1 then return false end
    local n = CREW_TEXT.VEC.atcNorm(c.name)
    if c.kind == "carrier" then
        return d.kind == "ship" and (n == "" or n == "marshal" or n == CREW_TEXT.VEC.atcNorm(d.name))
    end
    return n ~= "" and n == CREW_TEXT.VEC.atcNorm(d.name)
end
-- Stop Vectors from the menu ends the contact; the mod reads the flags back
function CREW_TEXT.VEC.contactClear()
    local F = CREW_TEXT.VEC.ATC_FLAGS
    local ok, seq = pcall(trigger.misc.getUserFlag, F.SEQ)
    pcall(trigger.action.setUserFlag, F.ID, 0)
    pcall(trigger.action.setUserFlag, F.KIND, 0)
    pcall(trigger.action.setUserFlag, F.SEQ, ((ok and tonumber(seq)) or 0) + 1)
    if type(DCSCREW_ATC) == "table" then DCSCREW_ATC = { seq = ((ok and tonumber(seq)) or 0) + 1 } end
    env.info("Copilot: vectors cancelled - ATC contact ended")
end
-- "Contact ATC to enable vectors" plus why / what to do
function CREW_TEXT.VEC.noContactText(d, c)
    local why
    if c then
        why = " - the ATC contact is with " .. tostring(c.name or (c.kind == "carrier" and "Marshal") or ("airbase " .. tostring(c.id)))
    elseif d.kind == "ship" then
        why = " - check in with Marshal / the ship's ATC"
    else
        why = " - call " .. tostring(d.name) .. " inbound"
    end
    local st = CREW_TEXT.VEC.tuned(d.id)
    if st == 0 then
        why = why .. "; no radio on " .. tostring(d.name) .. "'s ATC frequency - Nearest > Tune Radios" ..
            " sets VHF AM, UHF or FM to it"     -- the radio-tuning help (flag 11718 status 0)
    elseif st == 9 and not c then
        -- no frequency known (a FARP / ship / strip without ATC in the mission): no contact possible there
        why = why .. "; no ATC frequency known for " .. tostring(d.name)
    end
    return "Copilot: Contact ATC to enable vectors" .. why
end

-- v3.19: the divert reference point (activeMarker, the "Nearest" mark) to
-- the threshold of the runway in use while vectors are on, and back.
-- v3.20: the mark events DCS fires for this replacement are ignored
-- (NEAREST_MOVING); the reference table itself is listed under the new
-- mark id, so DCT Marker > NEAREST picks the same reference.
local NEAREST_MOVING = false
local function vecMoveMark(keep, pos, label, activate)
    nearestMarkIdCounter = nearestMarkIdCounter + 1
    local markId = nearestMarkIdCounter
    local oldId = lastNearestMarkId
    NEAREST_MOVING = true
    if oldId then pcall(trigger.action.removeMark, oldId) end
    if PLAYER_GROUP_ID then
        pcall(trigger.action.markToGroup, markId, label, pos, PLAYER_GROUP_ID, false, "")
    else
        pcall(trigger.action.markToAll, markId, label, pos, true, "")
    end
    NEAREST_MOVING = false
    lastNearestMarkId = markId
    if oldId and markers[oldId] then markers[oldId] = nil end
    if keep.id and keep.id ~= oldId and markers[keep.id] == keep then markers[keep.id] = nil end
    keep.pos, keep.txt, keep.id = pos, label, markId
    markers[markId] = keep
    if activate then activeMarker = keep end
    if rebuildMarkerMenu then pcall(rebuildMarkerMenu) end
    return markId
end

function CREW_TEXT.VEC.refToThreshold(rw, elevM, num)
    local V = CREW_TEXT.VEC
    if not activeMarker or activeMarker.tag ~= "NEAREST" then return end
    if not V.ref or V.ref.marker ~= activeMarker then
        V.ref = { marker = activeMarker, pos = activeMarker.pos, txt = activeMarker.txt }
    end
    local pos = { x = rw.thr.x, y = elevM, z = rw.thr.z }
    if rw.pad then return end                     -- a pad: the reference already is the pad
    local label = string.format("Nearest RWY %02d", num)
    vecMoveMark(activeMarker, pos, label, true)
    outTextLocal(string.format("Copilot: reference point moved to the runway %02d threshold", num), 6)
end

function CREW_TEXT.VEC.refRestore(quiet)
    local V = CREW_TEXT.VEC
    local r = V.ref
    V.ref = nil
    if not r or r.marker.id ~= lastNearestMarkId then return end   -- divert mark replaced since: leave it
    -- the mark goes back; the reference only if it is still the active one
    vecMoveMark(r.marker, r.pos, r.txt or "Nearest", activeMarker == r.marker)
    if not quiet then outTextLocal("Copilot: reference point back to the airfield", 6) end
end

-- surface wind at the airfield: from (deg grid), kt; and the field elevation (m)
function CREW_TEXT.VEC.wind(ab)
    local c = ab:getPoint()
    local elev = (land and land.getHeight) and land.getHeight({ x = c.x, y = c.z }) or c.y or 0
    local okW, w = pcall(atmosphere.getWind, { x = c.x, y = elev + 10, z = c.z })
    w = (okW and type(w) == "table") and w or { x = 0, y = 0, z = 0 }
    local windKt = math.sqrt(w.x * w.x + w.z * w.z) * MPS_TO_KTS
    local windFrom = (math.deg(math.atan2(w.z, w.x)) + 180) % 360
    return windFrom, windKt, elev, c
end

-- v3.21: Nearest > Vectors to Final: "RWY nn" per runway end of the divert
-- airfield (sorted; "(into wind)" on the one most into a wind of 3 kt or
-- more; the length added when two ends share a number), then "Stop Vectors".
-- Rebuilt when an airfield is selected and when vectors start or stop.
function CREW_TEXT.VEC.buildMenu()
    local V = CREW_TEXT.VEC
    if not V.menu or not PLAYER_GROUP_ID then return end
    for _, path in ipairs(V.items or {}) do pcall(navMenu.removeItemForGroup, PLAYER_GROUP_ID, path) end
    V.items = {}
    local function add(label, fn)
        V.items[#V.items + 1] = navMenu.addCommandForGroup(PLAYER_GROUP_ID, label, V.menu, fn)
    end
    local d = CREW_TEXT.RADIO.divert
    local ends = (d and d.ab) and V.runwayEnds(d.ab) or {}
    if not d or not d.ab then
        add("No Divert Set", function() CREW_TEXT.VEC.start(nil) end)
    elseif #ends == 0 then
        add("No runway data", function() CREW_TEXT.VEC.start(nil) end)
    elseif ends[1].pad then
        local _, _, _, c = V.wind(d.ab)
        local g2t, decl = getGridToTrueDeg(c), getMagVar()
        for i, e in ipairs(ends) do
            local n = math.floor(((e.hdg + (g2t or 0) - (decl or 0)) % 360) / 10 + 0.5) % 36
            if n == 0 then n = 36 end
            local label = string.format("Appr %03d", n * 10) .. (e.intoWind and " (wind)" or (e.ship and " (ship)" or ""))   -- v0.03: short wheel labels
            local id, idx = d.id, i
            add(label, function() CREW_TEXT.VEC.start(idx, id) end)
        end
    else
        local windFrom, windKt, _, c = V.wind(d.ab)
        local best = windKt >= 3 and V.pickRunway(ends, windFrom, windKt, nil) or nil
        local g2t, decl = getGridToTrueDeg(c), getMagVar()
        local list, count = {}, {}
        for i, e in ipairs(ends) do
            local n = math.floor(((e.hdg + (g2t or 0) - (decl or 0)) % 360) / 10 + 0.5) % 36
            if n == 0 then n = 36 end
            list[#list + 1] = { i = i, n = n, e = e }
            count[n] = (count[n] or 0) + 1
        end
        table.sort(list, function(a, b) if a.n ~= b.n then return a.n < b.n end return a.i < b.i end)
        for _, it in ipairs(list) do
            local label = string.format("RWY %02d", it.n)
            if count[it.n] > 1 then label = label .. string.format(" %dft", math.floor(it.e.len * M_TO_FT / 100 + 0.5) * 100) end
            if it.e == best then label = label .. " (wind)" end   -- v0.03: short wheel labels
            local id, idx = d.id, it.i
            add(label, function() CREW_TEXT.VEC.start(idx, id) end)
        end
    end
    add("Stop Vectors", function()
        if CREW_TEXT.VEC.on then
            CREW_TEXT.VEC.stop(nil, true)
            CREW_TEXT.VEC.contactClear()              -- DCSCrew 1.21: cancel ends the ATC contact
        else outTextLocal("Copilot: vectors are not on", 4) end
    end)
end

function CREW_TEXT.VEC.stop(why, voice)
    local V = CREW_TEXT.VEC
    if not V.on then return end
    V.on = false
    V.refRestore()
    pcall(V.buildMenu)
    if voice then V.say({ "atc_off" }, "Vectors discontinued" .. (why and (" (" .. why .. ")") or ""))
    else outTextLocal("Copilot: vectors stopped" .. (why and (" - " .. why) or ""), 8) end
end

-- v3.21: idx = the runway end picked in the menu (V.runwayEnds order), abId
-- = the airfield the menu was built for
function CREW_TEXT.VEC.start(idx, abId)
    local V = CREW_TEXT.VEC
    local d = CREW_TEXT.RADIO.divert
    if not d or not d.ab or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Copilot: No divert airfield selected. Use Nearest > Airfields first.", 6)
        return false
    end
    if not crewModPresent() then
        outTextLocal("Copilot: Contact ATC to enable vectors - the ATC contact needs the DCSCrew mod", 6)
        return false
    end
    -- DCSCrew 1.21: an ATC contact with the divert site instead of the radio check
    local c = V.contact()
    if not V.contactWith(c, d) then
        outTextLocal(V.noContactText(d, c), 10)
        return false
    end
    local u = getPlayerUnit()
    if not u then outTextLocal("Copilot: No player aircraft", 5); return false end
    local p = u:getPoint()
    local ends = V.runwayEnds(d.ab)
    if #ends == 0 then
        outTextLocal("Copilot: no runway data for " .. tostring(d.name) .. " - vectors not available", 8)
        return false
    end
    if abId and abId ~= d.id then
        outTextLocal("Copilot: the divert airfield has changed - pick the runway again under Vectors Final", 6)
        pcall(V.buildMenu)
        return false
    end
    local rw = idx and ends[idx]
    if not rw then
        outTextLocal("Copilot: pick a runway under Nearest > Vectors Final", 6)
        return false
    end
    if V.on then                                      -- another runway while on: switch
        V.on = false
        V.refRestore(true)
    end
    local windFrom, windKt, elev, c = V.wind(d.ab)
    local okP, _, pa = pcall(atmosphere.getTemperatureAndPressure, { x = rw.thr.x, y = elev, z = rw.thr.z })
    V.g2t = getGridToTrueDeg(c)
    V.decl = getMagVar()
    V.rw, V.elevFt, V.id, V.name = rw, elev * M_TO_FT, d.id, d.name
    V.qfe = math.floor(((okP and tonumber(pa)) or 101325) / 100 + 0.5)
    V.pts, V.kind = V.plan(rw, p)
    V.leg, V.lastHdg, V.lastCall, V.tunedAt = 1, nil, -1e9, timer.getTime()
    V.descended, V.climbed, V.icptSaid = false, false, nil
    V.on = true
    local num = V.rwyNumber(rw)
    local dirP, dirT = V.dirPieces(rw)
    local pieces = { rw.pad and "atc_vectors_pad" or "atc_vectors" }
    for _, x in ipairs(dirP) do pieces[#pieces + 1] = x end
    -- QFE (v1.23, Toni 12 Dec): text in inches, hPa and mmHg (hPa x 0.750062, rounded);
    -- spoken in mmHg with Settings > Metric ("seven six zero millimetres"), else in
    -- inches as four digits ("two niner eight five")
    local inHg = math.floor(V.qfe * 100 / 33.8639 + 0.5)
    local mmHg = math.floor(V.qfe * 0.750062 + 0.5)
    pieces[#pieces + 1] = "/"; pieces[#pieces + 1] = "atc_qfe"
    if not UNITS.imperial() then
        for _, x in ipairs(V.digits(mmHg, 3)) do pieces[#pieces + 1] = x end
        pieces[#pieces + 1] = "atc_millimetres"
    else
        for _, x in ipairs(V.digits(inHg, 4)) do pieces[#pieces + 1] = x end
    end
    V.intro = { pieces = pieces, text = string.format("Vectors for a three mile final, %s, QFE %.2f inches (%d hPa, %d mmHg)", dirT, inHg / 100, V.qfe, mmHg) }
    env.info(string.format("Copilot: vectors %s rwy %02d (grid %.0f, %s), elev %.0f ft, wind %.0f/%.0f kt, QFE %d",
        tostring(d.name), num, rw.hdg, V.kind, V.elevFt, windFrom, windKt, V.qfe))
    V.refToThreshold(rw, elev, num)
    pcall(V.buildMenu)
    V.service(true)
    return true
end

function CREW_TEXT.VEC.toggle()
    if CREW_TEXT.VEC.on then CREW_TEXT.VEC.stop(nil, true) else CREW_TEXT.VEC.start() end
end

-- once a second while on: leg, heading, altitude calls
function CREW_TEXT.VEC.service(first)
    local V = CREW_TEXT.VEC
    if not V.on then return end
    local u = getPlayerUnit()
    if not u then V.stop("no aircraft"); return end
    local okA, air = pcall(u.inAir, u)
    if okA and air == false then V.stop("on the ground"); return end
    local d = CREW_TEXT.RADIO.divert
    if not d or d.id ~= V.id then V.stop("divert airfield changed", true); return end
    if V.ref and activeMarker and activeMarker.tag == "NEAREST" and activeMarker ~= V.ref.marker
       and activeMarker.id == lastNearestMarkId then
        V.ref = nil                                   -- v3.19: same airfield picked again: threshold again
        V.refToThreshold(V.rw, V.elevFt / M_TO_FT, V.rwyNumber(V.rw))
    end
    local t = timer.getTime()
    if V.contactWith(V.contact(), d) then V.tunedAt = t   -- DCSCrew 1.21: the ATC contact, not the radio
    elseif t - (V.tunedAt or t) > V.DETUNE_S then
        V.stop("no ATC contact with " .. tostring(V.name))
        return
    end
    local p = u:getPoint()
    local vel = u:getVelocity()
    local gs = math.sqrt(vel.x * vel.x + vel.z * vel.z)
    local okPos, pos = pcall(u.getPosition, u)
    local nose = (okPos and pos and pos.x) and (math.deg(math.atan2(pos.x.z, pos.x.x)) + 360) % 360 or nil
    local track = gs > 5 and (math.deg(math.atan2(vel.z, vel.x)) + 360) % 360 or nose or 0
    nose = nose or track
    local drift = gs > 30 and math.max(-25, math.min(25, V.angDiff(track, nose))) or 0
    local NM = V.NM
    -- legs: the first is direct to its point, later ones are tracked (cross-track steering)
    local leg = V.pts[V.leg]
    local function legCourse(i)
        local from = i > 1 and V.pts[i - 1].p or nil
        return from and V.brg(from, V.pts[i].p) or nil
    end
    local want, legChanged
    for _ = 1, #V.pts do
        leg = V.pts[V.leg]
        local course = legCourse(V.leg) or V.brg(p, leg.p)
        local toGo = V.dist(p, leg.p)
        local along = toGo * math.cos(math.rad(V.angDiff(course, V.brg(p, leg.p))))
        local nxt = V.pts[V.leg + 1]
        if leg.tag == "fap" then
            local a, c = V.toRwy(V.rw, p)
            if a <= V.FAP_NM then
                if math.abs(c) <= 1 and math.abs(V.angDiff(V.rw.hdg, track)) <= 45 then
                    local dirP, dirT = V.dirPieces(V.rw)
                    local pieces = { V.rw.pad and "atc_final_pad" or "atc_final" }
                    for _, x in ipairs(dirP) do pieces[#pieces + 1] = x end
                    pieces[#pieces + 1] = "/"; pieces[#pieces + 1] = "atc_complete"
                    V.say(pieces, string.format("Three miles final, %s. Vectors complete.", dirT))
                    V.on = false
                    pcall(V.buildMenu)
                    return
                end
                V.pts, V.kind = V.plan(V.rw, p)     -- missed the gate: round again
                V.leg, legChanged = 1, true
                env.info("Copilot: vectors - missed the final approach point, re-planned (" .. V.kind .. ")")
            else
                break
            end
        else
            local lead = 0
            if nxt then
                local turn = math.abs(V.angDiff(course, V.brg(leg.p, nxt.p)))
                local r = gs / math.rad(3)                         -- rate-one turn radius
                lead = r * math.tan(math.rad(math.min(turn, 150) / 2)) + gs * 4
            end
            if along <= math.min(lead, 3 * NM) or along <= 0 then
                V.leg, legChanged = V.leg + 1, true
            else
                break
            end
        end
    end
    leg = V.pts[V.leg]
    local course = legCourse(V.leg)
    if course and V.leg > 1 then
        -- cross-track error (m, + right of course), steer back at up to 30 deg
        local from = V.pts[V.leg - 1].p
        local b = V.brg(from, p)
        local xtk = V.dist(from, p) * math.sin(math.rad(V.angDiff(course, b)))
        if math.abs(xtk) > 3 * NM and leg.tag ~= "fap" then
            V.pts, V.kind = V.plan(V.rw, p)
            V.leg, legChanged = 1, true
            env.info("Copilot: vectors - well off the leg, re-planned (" .. V.kind .. ")")
            leg, course = V.pts[1], nil
            want = V.brg(p, leg.p)
        else
            want = course - math.max(-V.ICPT_DEG, math.min(V.ICPT_DEG, xtk / NM * V.GAIN_DEG_PER_NM))
        end
    else
        want = V.brg(p, leg.p)
    end
    local final = leg.tag == "fap"
    local step = final and 5 or 10
    local raw = V.toMag(want + drift)
    local hdg = math.floor(raw / step + 0.5) * step % 360
    if hdg == 0 then hdg = 360 end
    local pieces, text = {}, nil
    local gap = legChanged and V.LEG_GAP_S or V.GAP_S
    -- a new heading only when the wanted one is a full step away from the
    -- last one (no see-saw between two values), and not while the aircraft
    -- is still turning onto the last one unless it is 30 deg or more out
    local off = V.lastHdg and math.abs(V.angDiff(V.lastHdg, raw)) or 999
    local turning = V.lastHdg and math.abs(V.angDiff(V.toMag(nose), V.lastHdg)) > 10
    local change = off >= step and (not turning or off >= 30 or legChanged)
    if first or (change and t - V.lastCall >= gap) then
        local turn = V.angDiff(V.toMag(nose), hdg)
        local word = math.abs(turn) < 5 and "fly" or (turn > 0 and "right" or "left")
        pieces = { word == "fly" and "atc_fly_heading" or ("atc_turn_" .. word) }
        for _, x in ipairs(V.digits(hdg, 3)) do pieces[#pieces + 1] = x end
        text = (word == "fly" and "Fly heading " or ("Turn " .. word .. " heading ")) .. string.format("%03d", hdg)
        if leg.tag == "join" and V.leg > 1 and V.pts[V.leg - 1].tag == "w" and V.icptSaid ~= V.pts[V.leg] then
            pieces[#pieces + 1] = "atc_intercept"; text = text .. " to intercept final"
            V.icptSaid = V.pts[V.leg]
        end
        V.lastHdg, V.lastCall = hdg, t
    end
    -- altitude: descend when the distance left gets short, climb if low
    local above = p.y * M_TO_FT - V.elevFt - V.GATE_FT
    local remain = V.dist(p, leg.p)
    for i = V.leg + 1, #V.pts do remain = remain + V.dist(V.pts[i - 1].p, V.pts[i].p) end
    local altPiece, altText
    if not V.descended and above > V.ALT_TOL_FT and remain / NM <= above / V.DESCENT_FT_PER_NM + 3 then
        V.descended, altPiece, altText = true, "atc_descend", "Descend to 1,000 feet."
    elseif not V.climbed and above < -V.ALT_TOL_FT then
        V.climbed, altPiece, altText = true, "atc_climb", "Climb to 1,000 feet."
    end
    if altPiece then
        if #pieces > 0 then pieces[#pieces + 1] = "/" end
        pieces[#pieces + 1] = altPiece
        text = text and (text .. ". " .. altText) or altText
    end
    if first and V.intro then
        local all = {}
        for _, x in ipairs(V.intro.pieces) do all[#all + 1] = x end
        if #pieces > 0 then all[#all + 1] = "/" end
        for _, x in ipairs(pieces) do all[#all + 1] = x end
        pieces, text = all, V.intro.text .. (text and (". " .. text) or "")
        V.intro = nil
    end
    if text then V.say(pieces, text) end
end

-- v0.05: follow a ship divert. Every SHIP_TRACK_S the Nearest mark (and the
-- reference kept for it), the divert DF beacon and a running vector plan
-- move by the distance the ship has moved (50 m or more).
CREW_TEXT.VEC.SHIP_TRACK_S, CREW_TEXT.VEC.SHIP_MOVE_M = 60, 50
function CREW_TEXT.VEC.trackShip()
    local V, d = CREW_TEXT.VEC, CREW_TEXT.RADIO.divert
    if not d or d.kind ~= "ship" or not d.ab then return end
    local okE, alive = pcall(function() return d.ab:isExist() end)
    if okE and alive == false then return end
    local okP, c = pcall(function() return d.ab:getPoint() end)
    if not okP or not c then return end
    local m = activeMarker
    local mk = (m and m.tag == "NEAREST" and m.id == lastNearestMarkId) and m
        or (V.ref and V.ref.marker and V.ref.marker.id == lastNearestMarkId and V.ref.marker) or nil
    local old = (V.ref and V.ref.pos) or (mk and mk.pos)
    if not old then return end
    local dx, dz = c.x - old.x, c.z - old.z
    if math.sqrt(dx * dx + dz * dz) < V.SHIP_MOVE_M then return end
    local pos = { x = c.x, y = c.y or old.y or 0, z = c.z }
    if V.ref then V.ref.pos = pos end
    if mk then vecMoveMark(mk, pos, mk.txt or "Nearest", activeMarker == mk) end
    if V.on and V.rw and V.rw.pad and V.id == d.id then
        V.rw.thr = { x = V.rw.thr.x + dx, z = V.rw.thr.z + dz }
        for _, pt in ipairs(V.pts or {}) do
            if pt.p then pt.p = { x = pt.p.x + dx, y = pt.p.y, z = pt.p.z + dz } end
        end
    end
    local D = CREW_TEXT.DF
    if D.divert and D.divert.tx then
        pcall(trigger.action.stopRadioTransmission, D.divert.tx)
        local okT = pcall(D.transmit, D.divert.tx, pos, D.divert.hz)
        if not okT then env.error("Copilot: divert DF beacon could not move with the ship") end
    end
    if not V.on then pcall(V.buildMenu) end          -- the headings follow the ship's course
    env.info(string.format("Copilot: ship %s moved %.0f m - divert mark updated", tostring(d.name), math.sqrt(dx * dx + dz * dz)))
end
timer.scheduleFunction(function(_, t)
    local ok, err = pcall(CREW_TEXT.VEC.trackShip)
    if not ok then env.error("Copilot: ship tracking error: " .. tostring(err)) end
    return t + CREW_TEXT.VEC.SHIP_TRACK_S
end, nil, timer.getTime() + CREW_TEXT.VEC.SHIP_TRACK_S)

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(function()
        local d = CREW_TEXT.RADIO.divert
        trigger.action.setUserFlag(CREW_TEXT.VEC.FLAG_AF, CREW_TEXT.VEC.key(d))   -- v0.04
        CREW_TEXT.VEC.service(false)
    end)
    if not ok then env.error("Copilot: vectors error: " .. tostring(err)) end
    return t + CREW_TEXT.VEC.POLL_S
end, nil, timer.getTime() + 1)
----------------------------------------------------------------
-- LZ / PZ brief (v0.01): for a mark or waypoint whose name starts with LZ
-- or PZ (any case). Elevation, surface wind, the approach heading into
-- wind, QNH, OAT and density altitude at the site, and bearing / range
-- from the aircraft. Status > LZ Brief, and on its own when such a mark or
-- waypoint is selected.
----------------------------------------------------------------
CREW_TEXT.LZ = {}

function CREW_TEXT.LZ.find()
    if activeMarker and activeMarker.pos and (isLZName(activeMarker.txt) or isLZName(activeMarker.tag)) then
        return activeMarker
    end
    -- else the nearest LZ / PZ mark
    local p, best, bestD = getPlayerPos(), nil, math.huge
    for _, m in pairs(markers) do
        if m.pos and isLZName(m.tag) then
            local d = p and ((m.pos.x - p.x) ^ 2 + (m.pos.z - p.z) ^ 2) or 0
            if d < bestD then best, bestD = m, d end
        end
    end
    return best
end

function CREW_TEXT.LZ.brief(m, quiet)
    m = m or CREW_TEXT.LZ.find()
    if not m or not m.pos then
        if not quiet then outTextLocal(CREW_TEXT.DF.notHere("F10 marks") and ("Copilot: no LZ or PZ selected - select a waypoint named LZ... or PZ... (" ..
            CREW_TEXT.DF.notHere("F10 marks") .. ")") or "Copilot: no LZ or PZ selected - select a mark or waypoint named LZ... or PZ...", 6) end
        return false
    end
    CREW_TEXT.LZ.nBriefs = (CREW_TEXT.LZ.nBriefs or 0) + 1   -- minor fix 10: DCSCREW_WPT briefs only if none was given
    local pos = m.pos
    local elevM = land.getHeight({ x = pos.x, y = pos.z }) or 0
    local gp = { x = pos.x, y = elevM, z = pos.z }
    local okW, w = pcall(atmosphere.getWind, { x = pos.x, y = elevM + 10, z = pos.z })
    w = (okW and type(w) == "table") and w or { x = 0, y = 0, z = 0 }
    local windKt = math.sqrt(w.x * w.x + w.z * w.z) * MPS_TO_KTS
    local windFrom = (math.deg(math.atan2(w.z, w.x)) + 180) % 360        -- grid
    local okT, tK, pPa = pcall(atmosphere.getTemperatureAndPressure, gp)
    local name = (m.txt and m.txt ~= "" and (m.txt:match("^[^\r\n]*") or m.txt)) or m.tag or "LZ"
    local lines = { "Copilot: " .. tostring(name):sub(1, 24) .. " brief" }
    lines[#lines + 1] = "Elevation " .. UNITS.altText(elevM * M_TO_FT, 1, 1)
    if windKt >= 3 then
        lines[#lines + 1] = string.format("Wind %s / %.0f kt", fmtBearing(windFrom, gp), windKt)
        lines[#lines + 1] = string.format("Approach heading %s (into wind)", fmtBearing(windFrom, gp))
    else
        lines[#lines + 1] = string.format("Wind calm (%.0f kt) - any approach heading", windKt)
    end
    if okT and tonumber(tK) and tonumber(pPa) then
        local oat = tK - 273.15
        local qfe = pPa / 100
        local qnh = qfe / (1 - 0.0065 * elevM / 288.15) ^ 5.255
        local pa = (1 - (qfe / 1013.25) ^ 0.190284) * 145366.45
        local da = pa + 118.8 * (oat - (15 - 1.98 * pa / 1000))
        lines[#lines + 1] = string.format("QNH %.2f in (%d hPa, %d mmHg), OAT %+.0f C, density altitude %s",
            qnh / 33.8639, math.floor(qnh + 0.5), math.floor(qnh * 0.750062 + 0.5), oat, UNITS.altText(da, 10, 10))
    end
    local p = getPlayerPos()
    if p then
        local brg, dist_m = getGridBearingAndRange(p, pos)
        local brStr, distStr = formatBR(brg, dist_m, p)
        lines[#lines + 1] = string.format("From us: BRG %s RNG %s", brStr, distStr)
    end
    outTextLocal(table.concat(lines, "\n"), 20, "lz")
    env.info("Copilot: LZ brief - " .. table.concat(lines, " | "))
    return true
end

----------------------------------------------------------------
-- F10 menu construction and maintenance (per-group)
----------------------------------------------------------------
local function clearMarkerMenu()
    if not menuSelectRoot or not PLAYER_GROUP_ID then return end
    for markerId, path in pairs(markerMenuItems) do
        navMenu.removeItemForGroup(PLAYER_GROUP_ID, path)
        markerMenuItems[markerId] = nil
    end
end
local function selectMarkerFunc(markerId)
    return function()
        local m = markers[markerId]
        if m then
            activeMarker = m
            outTextLocal(
                string.format("Copilot: Selected %s marker", m.tag),
                5
            )
            if isLZName(m.tag) then pcall(CREW_TEXT.LZ.brief, m, true) end
        else
            outTextLocal("Copilot: Marker no longer valid", 5)
        end
    end
end

rebuildMarkerMenu = function()
    if not menuSelectRoot or not PLAYER_GROUP_ID then return end

    clearMarkerMenu()

    for id, m in pairs(markers) do
        local label = string.format("%s", m.tag)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            menuSelectRoot,
            selectMarkerFunc(id)
        )
        markerMenuItems[id] = path
    end

    if not next(markers) then
        activeMarker = nil
        local nh = CREW_TEXT.DF.notHere("F10 map marks")   -- Middle Way r1: the item answers in the client world
        if nh then
            markerMenuItems.none = navMenu.addCommandForGroup(PLAYER_GROUP_ID, "No F10 marks", menuSelectRoot,
                function() outTextLocal("Copilot: " .. nh .. " - use the waypoint box or the F10 point key.", 6) end)
        end
    end
end

-- F10 layout:
--   Copilot
--     Nav Updates
--     DCT Marker      >
--     DCT Waypoint    >
--     Control            (the copilot takes / gives back control: DCSCrew's autopilot)
--     Divert          >  RWY Length / Select Airfield / Tune Radios /
--                        Vectors to Final / DF beacon / Strip Map / Flares
--     Radio           >  Enter VHF AM / UHF / VHF FM / VOR-LOC / ADF frequency,
--                        ADF to DF beacon, Say frequencies, Transmit on >
--     Status          >  Ammo / Damage / Weather / Fuel State / Say bearing & range / LZ Brief
--     Settings        >  Distance units / Metric/Imperial / True-Magnetic / Sideslip Calls / Turn Cues / Threat Calls /
--                        Voice Readouts / Crew Calls
function buildNavigatorMenu()   -- v0.03: assigns the local declared at the top
    if menuBuilt or not PLAYER_GROUP_ID then return end
    local gid = PLAYER_GROUP_ID

    menuRoot = navMenu.addSubMenuForGroup(gid, "Copilot", nil)
    MENU_GROUP_ID = gid

    -- 1. Nav updates
    navMenu.addCommandForGroup(gid, "Nav Updates", menuRoot,
        function()
            NAV_ACTIVE = not NAV_ACTIVE
            local status = NAV_ACTIVE and "STARTED" or "STOPPED"
            outTextLocal("Copilot: BRG/RNG " .. status, 5)
        end
    )

    -- 2. Markers
    menuSelectRoot = navMenu.addSubMenuForGroup(gid, "DCT Marker", menuRoot)
    if CREW_TEXT.DF.notHere("F10 map marks") and rebuildMarkerMenu then rebuildMarkerMenu() end   -- Middle Way r1: "No F10 marks"

    -- 3. Waypoints
    menuSelectWpRoot = navMenu.addSubMenuForGroup(gid, "DCT Waypoint", menuRoot)
    navMenu.addCommandForGroup(gid, "Refresh WPTs", menuSelectWpRoot,
        function() rebuildWaypointMenu() end
    )

    -- 3b. Hover hold (DCSCrew, Gazelle): the copilot holds the hover - position, height, heading.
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

    -- 4. Divert
    buildDivertMenu()

    -- 5. Radio: the DCSCrew mod turns the knobs
    local menuRadio = navMenu.addSubMenuForGroup(gid, "Radio", menuRoot)
    for _, set in ipairs(CREW_TEXT.RADIO.ENTER) do
        navMenu.addCommandForGroup(gid, "Enter " .. CREW_TEXT.RADIO.NAMES[set], menuRadio,
            function() CREW_TEXT.RADIO.enterFrequency(set) end)
    end
    navMenu.addCommandForGroup(gid, "ADF to DF Mark", menuRadio, function() CREW_TEXT.DF.tuneLast() end)
    navMenu.addCommandForGroup(gid, "Say frequencies", menuRadio, function() CREW_TEXT.RADIO.request("read|ALL") end)
    local menuTx = navMenu.addSubMenuForGroup(gid, "Transmit on", menuRadio)
    for _, set in ipairs(CREW_TEXT.RADIO.TX) do
        navMenu.addCommandForGroup(gid, CREW_TEXT.RADIO.NAMES[set], menuTx,
            function() CREW_TEXT.RADIO.request("tx|" .. set) end)
    end
    -- v1.35 (Toni): the copilot keys the current point (DCT Marker / DCT Waypoint / Divert) into the NADIR as
    -- BUT 9 - only when this item is selected, never on a DCT change (wheel name "NADIR->Current")
    navMenu.addCommandForGroup(gid, "NADIR to Current", menuRadio, function() CREW_TEXT.NADIR.toCurrent(activeMarker) end)

    -- 6. Status (fuel commands live here since v2.2)
    local menuStatus = navMenu.addSubMenuForGroup(gid, "Status", menuRoot)
    navMenu.addCommandForGroup(gid, "Ammo",    menuStatus, showPlayerAmmo)
    navMenu.addCommandForGroup(gid, "Weather", menuStatus, getWindAndOATAtPlayer)
    navMenu.addCommandForGroup(gid, "Fuel State", menuStatus,      -- v3.13: spoken + one-time readout
        function()
            updateFuelDisplay()
            if crewModPresent() then sayFuel(false) end   -- quiet without the mod (the readout is there)
        end
    )
    navMenu.addCommandForGroup(gid, "Say BRG/RNG", menuStatus,
        function() sayBearing(true) end
    )
    navMenu.addCommandForGroup(gid, "LZ Brief", menuStatus,
        function() CREW_TEXT.LZ.brief(nil, false) end
    )

    -- 7. Settings
    local menuSettings = navMenu.addSubMenuForGroup(gid, "Settings", menuRoot)
    navMenu.addCommandForGroup(gid, "Units km / NM", menuSettings,
        function()
            USE_NAUTICAL_MILES = not USE_NAUTICAL_MILES
            local mode = USE_NAUTICAL_MILES and "NM" or "km"
            outTextLocal("Copilot: Distance units set to " .. mode, 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Metric/Imperial", menuSettings,   -- DCSCrew 1.09 (PENDING item 1)
        function()
            UNITS.toggle()
            crewText(UNITS.mode, "units")          -- the mod saves it (DCSCrewConfig.lua)
            outTextLocal("Copilot: Units set to " .. UNITS.describe(), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "True / Magnetic", menuSettings,
        function()
            HEADING_MAGNETIC = not HEADING_MAGNETIC
            if HEADING_MAGNETIC then
                local d, src = getMagVar()
                outTextLocal(string.format("Copilot: headings MAGNETIC (°M) - var %s (%s)", formatVar(d), src), 8)
            else
                outTextLocal("Copilot: headings TRUE (°T)", 5)
            end
        end
    )
    navMenu.addCommandForGroup(gid, "Sideslip Calls", menuSettings,   -- DCSCrew 1.11
        function()
            CREW_TEXT.SLIP.on = not CREW_TEXT.SLIP.on
            outTextLocal("Copilot: Sideslip calls (left / right pedal above " .. CREW_TEXT.SLIP.MIN_TAS .. " kt) "
                .. (CREW_TEXT.SLIP.on and "ON" or "OFF"), 5)
            env.info("Copilot: sideslip calls " .. (CREW_TEXT.SLIP.on and "ON" or "OFF"))
        end
    )
    navMenu.addCommandForGroup(gid, "Turn Cues", menuSettings,
        function()
            TURN_CUE.on = not TURN_CUE.on
            outTextLocal("Copilot: Turn cues (turn left / right for track) " .. (TURN_CUE.on and "ON" or "OFF"), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Threat Calls", menuSettings,
        function()
            CREW_TEXT.THREAT.on = not CREW_TEXT.THREAT.on
            outTextLocal("Copilot: Threat calls (taking fire, enemy aircraft) " ..
                (CREW_TEXT.THREAT.on and "ON" or "OFF"), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Voice Readouts", menuSettings,
        function()
            VOICE_READOUTS = not VOICE_READOUTS
            outTextLocal("Copilot: Voice readouts (bearing, fuel) " .. (VOICE_READOUTS and "ON" or "OFF") ..
                (VOICE_READOUTS and not crewModPresent() and " - needs the DCSCrew mod for bearing/fuel calls" or ""), 5)
        end
    )

    navMenu.addCommandForGroup(gid, "Crew Calls", menuSettings,
        function()
            if not crewModPresent() then
                outTextLocal("Copilot: crew calls need the DCSCrew mod", 5)
                return
            end
            crewText("toggle", "crew")
        end
    )

    menuBuilt = true
    outTextLocal("Copilot: menu ready (crew window)", 5)
end

local function updateNavDisplay()
    if not NAV_ACTIVE then return end

    local p = getPlayerPos()
    if not p then
        outTextLocal("Copilot: No player unit detected", 3)
        return
    end

    if not activeMarker or not activeMarker.pos then
        outTextLocal("Copilot: No active marker selected", 3)
        return
    end

    local brgTrue, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local brStr, distStr  = formatBR(brgTrue, dist_m, p)
    local track_deg, gs_kts = getPlayerGroundTrackAndSpeed()

    -- Turn cues: own 1 s loop since v3.0 (TURN_CUE.step, below)

    local trackStr = track_deg and fmtBearing(track_deg, p) or "---"
    local gsStr    = gs_kts   and string.format("%.0f kt", gs_kts)    or "---"
    local eteStr = "---"
    local ete_min = nil

    if gs_kts and gs_kts > 1 then
        local dist_nm = dist_m / M_PER_NM
        ete_min = (dist_nm / gs_kts) * 60
        eteStr = string.format("%.1f min", ete_min)
    end

    local label = activeMarker.tag

    if not BombCalcState.active then
        local etaStr = "---"
        if ete_min then
            local nowSec = timer.getAbsTime()
            local etaSec = nowSec + ete_min * 60
            etaSec = etaSec % 86400
            local etaH = math.floor(etaSec / 3600)
            local etaM = math.floor((etaSec % 3600) / 60)
            local etaS = math.floor(etaSec % 60)
            etaStr = string.format("%02d:%02d:%02d", etaH, etaM, etaS)
        end

        local msg = string.format(
            "NAV TO %s: BRG %s RNG %s ETA %s\nOUR CURRENT TRK %s GS %s ETE %s",
            label, brStr, distStr, etaStr, trackStr, gsStr, eteStr
        )
        outTextLocal(msg, UPDATE_INTERVAL - UPDATE_PAUSE_NAV, "nav")

    end
end

-----------------------LANDING ALTITUDE CALLOUT----------------------
local function landingCalloutLoop(_, time)
  local unit = getPlayerUnit()
  if not unit or not unit:isExist() then
    -- No player yet; keep polling
    aglWasInAir = false
    lastAgl_ft = nil
    return time + 1.0
  end

  local inAir = unit:inAir() == true  -- airborne state [web:101]
  local agl_ft = getPlayerAGL_ft()

  -- the 10 / 5 ft calls are the crew chief's now (mod: Crew\CrewCalls.lua)
  -- v3.11: Nav Updates off once settled on the ground (re-armed in the air)
  local G = CREW_TEXT.GROUND
  if inAir then
    G.since, G.done = nil, false
  elseif G.navOff and not G.done then
    G.since = G.since or time
    if time - G.since >= G.SETTLE_S then
      G.done = true
      if NAV_ACTIVE and not BombCalcState.active then
        NAV_ACTIVE = false
        outTextLocal("Copilot: on the ground - BRG/RNG STOPPED", 5)
      end
    end
  end
  aglWasInAir = inAir

  return time + LANDING_LOOP_INTERVAL
end

----------------------------------------------------------------
-- Marker handler (global marks, but menu/use is per-player)
----------------------------------------------------------------
local MarkerHandler = {}

-- v3.9: was this mark placed by the player? DCS gives the unit that placed
-- it as event.initiator. Compared by unit name.
-- v3.15: DCS often sends player marks with no initiator (seen in single
-- player: a "JU88" mark was never listed). A mark with no initiator now
-- counts as yours when you can see it (all / your coalition / your group)
-- and it isn't one of this script's own marks (AUTO TARGET).
function MarkerHandler.isOwn(event)
    local u = getPlayerUnit()
    if not u then return false end
    local ini = event.initiator
    if ini then
        local ok, name = pcall(function() return ini:getName() end)
        return ok and name ~= nil and name == u:getName()
    end
    if type(event.text) == "string" and event.text:upper() == "AUTO TARGET" then return false end
    local okC, coa = pcall(function() return u:getCoalition() end)
    local c, g = tonumber(event.coalition), tonumber(event.groupID)
    if c and c >= 0 and okC and coa and c ~= coa then return false end
    if g and g >= 0 and PLAYER_GROUP_ID and g ~= PLAYER_GROUP_ID then return false end
    return true
end

-- Label for one of the player's own marks: first line of its text, trimmed,
-- or "Mark <idx>" when it has none.
function MarkerHandler.ownLabel(event)
    local t = type(event.text) == "string" and event.text or ""
    t = (t:match("^[^\r\n]*") or ""):gsub("^%s+", ""):gsub("%s+$", "")
    if t == "" then return "Mark " .. tostring(event.idx) end
    if #t > 24 then t = t:sub(1, 24) end
    if t:upper():match("^WP%d+$") then t = t .. " mark" end   -- not a waypoint tag
    return t
end

function MarkerHandler.isDF(text)
    local ok, hz = pcall(function() return CREW_TEXT.DF.parse(text) end)
    return ok and hz ~= nil
end

function MarkerHandler:onEvent(event)
    if NEAREST_MOVING then return end   -- v3.20: the vectors threshold mark being replaced
    if event.id == world.event.S_EVENT_MARK_CHANGE
       or event.id == world.event.S_EVENT_MARK_ADDED then
        local tag, own = normalizeTag(event.text), false
        if not tag and not MarkerHandler.isDF(event.text) and MarkerHandler.isOwn(event) then
            tag, own = MarkerHandler.ownLabel(event), true
        end
        local old = markers[event.idx]
        env.info(string.format("Copilot: mark %s %q initiator=%s coalition=%s group=%s -> %s",
            tostring(event.idx), tostring(event.text), event.initiator and "unit" or "none",
            tostring(event.coalition), tostring(event.groupID), tag and ("listed as " .. tag) or "not listed"))
        if tag then
            if old and old.tag == tag then
                old.pos, old.txt = event.pos or old.pos, event.text
                return
            end
            local m = {
                id  = event.idx,
                pos = event.pos,
                txt = event.text,
                tag = tag,
                own = own
            }
            markers[event.idx] = m

            buildNavigatorMenu()
            rebuildMarkerMenu()

            if not activeMarker or (old and activeMarker == old) then
                activeMarker = m
                -- v1.40 (Toni, 19 Dec: the brief came twice): no LZ brief when a mark is placed, only when it is selected
            end

            outTextLocal(
                string.format("Copilot: %s marker set", tag),
                5
            )
        elseif old then
            -- renamed to something that is neither a named marker nor ours
            markers[event.idx] = nil
            if activeMarker == old then activeMarker = nil end
            rebuildMarkerMenu()
            outTextLocal(
                string.format("Copilot: %s marker removed", old.tag),
                5
            )
        end

    elseif event.id == world.event.S_EVENT_MARK_REMOVED then
        if markers[event.idx] then
            local removedTag = markers[event.idx].tag
            markers[event.idx] = nil

            if activeMarker and activeMarker.id == event.idx then
                activeMarker = nil
            end

            rebuildMarkerMenu()

            outTextLocal(
                string.format("Copilot: %s marker removed", removedTag),
                5
            )
        end
    end
end

world.addEventHandler(MarkerHandler)

-- v1.24: a waypoint typed / pasted in the crew window or the strip map, or taken with the F10
-- crosshair (Common\Waypoint\Waypoint.lua). The hook calls DCSCREW_WPT[...](e) through
-- a_do_script; e looks like an S_EVENT_MARK_ADDED (text = the tag, or the label / "WPT n").
-- The point becomes an F10 mark of the player's group (not on an MP client: no marks there) and
-- the active marker, so it counts like a mark with that tag (Direct to, bomb run, LZ brief).
-- ASSUMED (not tested in DCS): markToGroup sends S_EVENT_MARK_ADDED at once (as the NEAREST
-- marks expect); if not, the event is handed to MarkerHandler here.
DCSCREW_WPT = DCSCREW_WPT or {}
DCSCREW_WPT["SA342"] = function(e)
    if CREW_TEXT.SLOT.idle or not getPlayerUnit() or type(e) ~= "table" or not e.pos then return false end
        if (e.wptTag == "LZ" or e.wptTag == "PZ") and e.wptLabel then   -- "LZ Bravo" (not "LZ LZ Bravo")
            e.text = (e.wptLabel:upper():sub(1, 2) == e.wptTag) and e.wptLabel or (e.wptTag .. " " .. e.wptLabel)
        end
    -- minor fix 10 / v1.40: Direct to is a selection, so it briefs an LZ (the mark handler no longer does; nBriefs
    -- still keeps it to one brief)
    local briefs0 = CREW_TEXT.LZ.nBriefs or 0
    if not markers[e.idx] and not (mist and mist.client) and PLAYER_GROUP_ID then
        pcall(trigger.action.markToGroup, e.idx, e.text, e.pos, PLAYER_GROUP_ID, false, "")
    end
    if not markers[e.idx] then MarkerHandler:onEvent(e) end
    local m = markers[e.idx]
    if not m then return false end
    activeMarker, NAV_ACTIVE = m, true
    if isLZName(m.tag) and (CREW_TEXT.LZ.nBriefs or 0) == briefs0 then pcall(CREW_TEXT.LZ.brief, m, true) end
    outTextLocal("Copilot: Direct to " .. tostring(m.tag), 7)
    return true
end

-- "Turn left / right for track" (v3.0): checked every second in its own loop
-- so the spacing is TURN_CUE.interval (the display loop runs every 12 s);
-- only with nav updates on, Settings > Toggle Turn Cues on and in the air.
function TURN_CUE.step()
    if not (NAV_ACTIVE and TURN_CUE.on and activeMarker and activeMarker.pos) then return end
    local now = timer.getTime()
    if (now - TURN_CUE.last) < TURN_CUE.interval then return end
    local u = getPlayerUnit()
    if not u then return end
    local okA, inAir = pcall(u.inAir, u)
    if not (okA and inAir == true) then return end
    local p = getPlayerPos()
    if not p then return end
    local brgTrue, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local track_deg, gs_kts = getPlayerGroundTrackAndSpeed()
    if not (brgTrue and track_deg and gs_kts and dist_m) then return end
    if gs_kts <= 30 or dist_m <= 1000 then return end
    -- signed smallest diff: + means bearing is to the right of current track
    local diff = (brgTrue - track_deg + 540) % 360 - 180
    -- v0.07 / minor fix 9: quiet while vectors are on (also the strip map's, DCSCREW_VEC)
    if math.abs(diff) > TURN_CUE.deg and CREW_TEXT.cuesQuiet("turn") then TURN_CUE.last = now; return end
    if diff > TURN_CUE.deg then
        navSound("Turn Right for Track.ogg")
        TURN_CUE.last = now
    elseif diff < -TURN_CUE.deg then
        navSound("Turn Left for Track.ogg")
        TURN_CUE.last = now
    end
end

----------------------------------------------------------------
-- Main update
----------------------------------------------------------------
local function updateNavigator()
    sampleFuelBurn()
    updateNavDisplay()
    local ok, err = pcall(voiceReadoutsStep)
    if not ok then env.error("Copilot: voice readout error: " .. tostring(err)) end
end

-----------LOOPS--------------
local function mainLoop(arg, time)
    pcall(updateNavigator)
    return time + UPDATE_INTERVAL
end

timer.scheduleFunction(mainLoop, {}, timer.getTime() + 2)

timer.scheduleFunction(function(_, time)
    local ok, err = pcall(TURN_CUE.step)
    if not ok then env.error("Copilot: turn cue error: " .. tostring(err)) end
    return time + 1
end, nil, timer.getTime() + 2)

timer.scheduleFunction(landingCalloutLoop, nil, timer.getTime() + 1.0)

-- DCSCrew 1.11: sideslip monitor, every CREW_TEXT.SLIP.UPDATE s
timer.scheduleFunction(function(_, time)
    local ok, err = pcall(CREW_TEXT.SLIP.step)
    if not ok then env.error("Copilot: sideslip error: " .. tostring(err)) end
    return time + CREW_TEXT.SLIP.UPDATE
end, nil, timer.getTime() + 1)
timer.scheduleFunction(function(_, time)                -- DCSCrew 1.13: the ball reading every SAMPLE s
    local ok, err = pcall(CREW_TEXT.SLIP.sample)
    if not ok then env.error("Copilot: slip ball error: " .. tostring(err)) end
    return time + CREW_TEXT.SLIP.SAMPLE
end, nil, timer.getTime() + 0.75)

-- Flag 11717 for the mod's crew calls: 1 = on the ground, 2 = in the air, 0 = no unit
timer.scheduleFunction(function(_, time)
    pcall(function()
        local u = getPlayerUnit()
        local v = 0
        if u and u:isExist() then v = u:inAir() and 2 or 1 end
        trigger.action.setUserFlag("11717", v)
    end)
    return time + 0.5
end, nil, timer.getTime() + 1.0)


-- DCSCrew 1.09 (PENDING item 1): follow the mod's Metric/Imperial setting (flag UNITS.FLAG)
timer.scheduleFunction(function(_, time)
    pcall(UNITS.mirror)
    return time + 0.5
end, nil, timer.getTime() + 0.5)

outTextLocal(
    "Copilot LOADED – Enter aircraft, place LZ/PZ/IP/HOME markers or use mission waypoints",
    7
)
