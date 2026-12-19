-- SA342MagVar.lua  v1.3s (DCSCrew 1.30, Gazelle; OH6MagVar v1.3 with flags 11710-11714)
--   made by tools/port_sa342_from_oh6.py. SANDBOX-FIRST: the "server" code only goes
--   through DCSCREW_CLIENT_SERVER (the mod's client world); no net.dostring_in fallback.
-- Install: Saved Games\DCS\Mods\Services\DCSCrew\Aircraft\SA342\MagVar\SA342MagVar.lua
--          (loaded by Scripts\Hooks\DCSCrew_hook.lua)
--
-- Supplies the DCSCrew copilot script with DCS's own magnetic variation
-- for the mission date and the aircraft's position. Mission scripts can't
-- load DCS's magvar module (require is removed from the mission sandbox), but
-- hooks can.
--
-- Hooks can't see mission-script variables: net.dostring_in("server", ...)
-- reaches a separate Lua state. Mission flags are shared, so the exchange
-- uses flags (integers):
--   copilot script -> hook: LAT = (lat+90)*1e5, LON = (lon+180)*1e5, DATE = year*100+month
--   hook -> copilot script: DECL = decl*100 + 100000 (deg, east +), BEAT = counter
-- The flag numbers must match the copilot script's MAGVAR_FLAGS.
--
-- Needs "server" in net.allow_dostring_in in Saved Games\DCS\Config\autoexec.cfg
-- (the DCSCrew README covers it). Does nothing in missions without the
-- copilot script.
--
-- v1.1: flags instead of mission-script globals (v1.0 never received a request).

local FLAGS = { LAT = "11710", LON = "11711", DATE = "11712", DECL = "11713", BEAT = "11714" }
local DECL_OFFSET = 100000

-- v1.3 (DCSCrew 1.20): polls only while a mission runs (onSimulationStart ..
-- onSimulationStop) and, when DCSCrew loads this file, only while the player
-- is in this module's aircraft: DCSCrew sets DCSCREW_MAGVAR_ACTIVE (a function)
-- while it runs this file. A flag read that gives nil (no mission) no longer
-- breaks string.format.
local active = rawget(_G, "DCSCREW_MAGVAR_ACTIVE")
if type(active) ~= "function" then active = nil end
local running = false
local POLL_INTERVAL_S = 5

local magvar
local initYear, initMonth
local lastPoll = -1e9
local beat = 0
local lastLogged
local warnedNoReq, warnedDostring = false, false
local pollsWithoutReq = 0

local function info(msg)
    if log and log.write then
        log.write("SA342MagVar", log.INFO, msg)
    elseif net and net.log then
        net.log("SA342MagVar: " .. msg)
    end
end

local function now()
    if DCS and DCS.getRealTime then return DCS.getRealTime() end
    return os.clock()
end

-- net.dostring_in returns (result, success) in current DCS; older builds
-- returned only the result.
local function inServer(code)
    -- DCSCrew v1.23: on a multiplayer client the core runs this in the client's own world
    -- (Common\Client\ClientWorld.lua); elsewhere it answers handled = false
    local route = rawget(_G, "DCSCREW_CLIENT_SERVER")
    if type(route) == "function" then
        local okR, handled, r = pcall(route, code)
        if okR and handled then return r end
    end
    -- sandbox-first (Gazelle): no net.dostring_in - nothing until the client world is up
    if not warnedDostring then
        info("sandbox-first: the crew's client world is not up yet - no magnetic variation request")
        warnedDostring = true
    end
    return nil
end

local function loadMagvar()
    if magvar ~= nil then return magvar end
    local ok, m = pcall(require, "magvar")
    if ok and type(m) == "table" and m.init and m.get_mag_decl then
        magvar = m
        info("magvar module loaded")
    else
        magvar = false
        info("magvar module not available - copilot script will use its per-map estimate (" .. tostring(m) .. ")")
    end
    return magvar
end

local function poll()
    local res = inServer(string.format(
        "local g = trigger.misc.getUserFlag return string.format('%%d,%%d,%%d', g('%s') or 0, g('%s') or 0, g('%s') or 0)",
        FLAGS.LAT, FLAGS.LON, FLAGS.DATE))
    if type(res) ~= "string" then return end
    local la, lo, dt = res:match("^(%-?%d+),(%-?%d+),(%-?%d+)$")
    la, lo, dt = tonumber(la), tonumber(lo), tonumber(dt)
    if not (la and lo and dt) or la == 0 or dt == 0 then
        pollsWithoutReq = pollsWithoutReq + 1
        if pollsWithoutReq == 12 and not warnedNoReq then   -- ~1 min into a mission
            info("no position from the copilot script yet (flags " .. FLAGS.LAT .. "-" .. FLAGS.DATE ..
                 " are 0) - is copilot script v2.4+ loaded and a player in the aircraft?")
            warnedNoReq = true
        end
        return
    end
    pollsWithoutReq = 0
    local lat, lon = la / 1e5 - 90, lo / 1e5 - 180
    local year, month = math.floor(dt / 100), dt % 100

    local m = loadMagvar()
    if not m then return end
    if year ~= initYear or month ~= initMonth then
        local okInit, err = pcall(m.init, month, year)
        if not okInit then info("magvar.init failed: " .. tostring(err)); return end
        initYear, initMonth = year, month
    end

    local okDecl, declRad = pcall(m.get_mag_decl, lat, lon)
    if not okDecl or type(declRad) ~= "number" then
        info("magvar.get_mag_decl failed: " .. tostring(declRad)); return
    end
    local decl = math.deg(declRad)

    beat = beat % 1000000 + 1
    inServer(string.format(
        "trigger.action.setUserFlag('%s', %d); trigger.action.setUserFlag('%s', %d)",
        FLAGS.DECL, math.floor(decl * 100 + 0.5) + DECL_OFFSET, FLAGS.BEAT, beat))

    local key = string.format("%.1f", decl)
    if key ~= lastLogged then
        info(string.format("variation %.2f deg (%s) at %.3f, %.3f for %04d-%02d",
            decl, decl >= 0 and "E" or "W", lat, lon, year, month))
        lastLogged = key
    end
end

local handler = {}

function handler.onSimulationStart()
    lastLogged, lastPoll, pollsWithoutReq = nil, -1e9, 0
    warnedNoReq, warnedDostring = false, false
    running = true
end

function handler.onSimulationStop()
    running = false
end

function handler.onSimulationFrame()
    if not running then return end
    if active then
        local okA, on = pcall(active)
        if not (okA and on) then return end
    end
    local t = now()
    if t - lastPoll < POLL_INTERVAL_S then return end
    lastPoll = t
    local ok, err = pcall(poll)
    if not ok then info("error: " .. tostring(err)) end
end

DCS.setUserCallbacks(handler)
info("hook v1.3 loaded")
