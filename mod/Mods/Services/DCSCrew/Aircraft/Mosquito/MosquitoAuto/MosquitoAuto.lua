----------------------------------------------------------------
-- MosquitoAuto.lua  v1.2  (Scripts\DCSCrew\Aircraft\Mosquito\MosquitoAuto; DCSCrew v1.00: panel file
--   looked for here first, then in the old MosquitoCrew and Hooks folders)
-- Replaces the Mosquito block that used to live in Export.lua.
--
-- v1.2: part of the MosquitoCrew mod - loaded by Scripts\Hooks\MosquitoCrew_hook.lua
--       (v0.6+) from Scripts\MosquitoCrew\MosquitoAuto. The bomb-panel file is
--       looked for there first, then in the old Scripts\Hooks\MosquitoAuto.
--
-- How it works:
--   1. Mosquito_NavigatorAI.lua ("Start Bomb Run") sets mission flag 7701 = 1
--   2. This hook (GUI state) checks that flag a few times per second
--   3. When it sees 1, it resets the flag to 0, checks you are in a
--      Mosquito, loads mosquito_bomb_panel.lua and runs the sequence,
--      pressing each switch in the cockpit.
--
-- v1.1: no longer depends on the "export" state (net.dostring_in('export')
--       returned nil in DCS 2.9.18+). Aircraft check uses the "server"
--       state; switches use the "mission" state (same function as the ME
--       action X: COCKPIT PERFORM CLICKABLE ACTION). Self-test at mission
--       start logs which states respond.
--
-- No MosquitoTrigger.txt / MosquitoReload.txt, and no changes to
-- MissionScripting.lua are needed.
-- Single player / mission host: the flag (the host owns the mission flags).
-- DCSCrew v1.24, multiplayer client: no mission flags reach a client, so the
--   Navigator (in the client world, Common\Client) calls
--   DCSCREW_CLIENT_BOMB_PANEL -> DCSCREW_MOSQUITO_BOMB_PANEL() here, and the
--   switches are pressed from the hook with Export.GetDevice(id):
--   performClickableAction(cmd, value) (as Edward's EdwardControls.lua does on a
--   client), one step at a time, same mosquito_bomb_panel.lua, never before
--   LoGetSelfData().Flags.Born and only in a Mosquito.
-- DCSCrew v1.45 (Toni, 20 Dec): flag 7701 = 2 (client: DCSCREW_MOSQUITO_BOMB_PANEL("close")) closes the bomb
--   doors when the Navigator's bomb run is stopped: device 17 / 3001 / +1 (bomb doors lever up). ASSUMED: device 17 is
--   the three-way selector (the input file's bomb_doors_lever_push_up, Button_1 = 3001), the same one the panel
--   file's last steps push down (-1) to open them. v1.45 fix (Toni, 20 Dec: the doors stayed open): it is a rocker,
--   one notch per push with a 0 release, so both open and close push twice with releases. A close asked for while the panel sequence runs waits for it.
-- Errors and status go to Saved Games\DCS\Logs\dcs.log, tag "MosquitoAuto".
----------------------------------------------------------------

local lfs = require("lfs")

local CFG = {
    FLAG          = "7701",       -- must match BOMB_PANEL_FLAG in the Navigator
    POLL_INTERVAL = 0.25,         -- seconds between flag checks
    PANEL_FILES   = {              -- first one that exists is used
        -- DCSCrew v1.23: the mod root from the hook (Mods\Services\DCSCrew\ or Scripts\DCSCrew\)
        (DCSCREW_LOADER and DCSCREW_LOADER.root or (lfs.writedir() .. [[Mods\Services\DCSCrew\]])) ..
            [[Aircraft\Mosquito\MosquitoAuto\mosquito_bomb_panel.lua]],
        lfs.writedir() .. [[Scripts\DCSCrew\Aircraft\Mosquito\MosquitoAuto\mosquito_bomb_panel.lua]],   -- DCSCrew v1.00
        lfs.writedir() .. [[Scripts\MosquitoCrew\MosquitoAuto\mosquito_bomb_panel.lua]],
        lfs.writedir() .. [[Scripts\Hooks\MosquitoAuto\mosquito_bomb_panel.lua]],
    },
    AIRCRAFT_TYPE = "MosquitoFBMkVI",
    -- "auto"    = try "mission", fall back to "export" if mission state fails
    -- "mission" = a_cockpit_perform_clickable_action(d, c, v) (same as ME trigger action)
    -- "export"  = GetDevice(d):performClickableAction(c, v)   (same as old Export.lua)
    CLICK_METHOD  = "auto",
    SHOW_MESSAGES = true,         -- on-screen confirmation in the sim
}

local automation = nil
local isBusy     = false
local busyKind   = nil     -- v1.45: "panel" or "close"
local pendingClose = false   -- v1.45: a close asked for while the panel sequence ran

-- v1.45: bomb doors lever up (close). The lever is a rocker (clickabledata BOMB_DOORS, mcabin_rocker): each push
-- (+1 up / -1 down) moves it one notch and 0 releases it, as in the game's own autostart (Macro_sequencies.lua:
-- 1, 1, -1, 0 = neutral). Release, up, release, up, release: fully up (doors closed) from down or neutral.
local CLOSE_STEPS = { { 0.00, 0 }, { 0.10, 1 }, { 0.20, 0 }, { 0.30, 1 }, { 0.40, 0 } }
local DOORS_CLOSE = { t0 = nil, i = 1 }
function DOORS_CLOSE.update(now, clickFn)
    if not DOORS_CLOSE.t0 then DOORS_CLOSE.t0, DOORS_CLOSE.i = now, 1 end
    while CLOSE_STEPS[DOORS_CLOSE.i] and now - DOORS_CLOSE.t0 >= CLOSE_STEPS[DOORS_CLOSE.i][1] do
        clickFn(17, 3001, CLOSE_STEPS[DOORS_CLOSE.i][2])
        DOORS_CLOSE.i = DOORS_CLOSE.i + 1
    end
    if CLOSE_STEPS[DOORS_CLOSE.i] then return false end
    DOORS_CLOSE.t0 = nil
    return true
end
local nextPoll   = 0
local simRunning = false
local clickState = nil   -- state that worked for clicks this mission

----------------------------------------------------------------
-- Helpers
----------------------------------------------------------------
local function logInfo(msg)  log.write("MosquitoAuto", log.INFO,  msg) end
local function logError(msg) log.write("MosquitoAuto", log.ERROR, msg) end

-- Run Lua code in another DCS state; returns result string or nil
local function runIn(state, code)
    local ok, res, success = pcall(net.dostring_in, state, code)
    if not ok then
        logError("dostring_in('" .. state .. "') blocked/failed: " .. tostring(res))
        return nil
    end
    if success == false then
        logError("dostring_in('" .. state .. "') error: " .. tostring(res))
        return nil
    end
    return res
end

-- "server" = the mission scripting state (where trigger.* lives)
local function getFlag()
    local res = runIn("server",
        "return tostring(trigger.misc.getUserFlag('" .. CFG.FLAG .. "') or 0)")
    return tonumber(res) or 0
end

local function setFlag(v)
    runIn("server",
        "trigger.action.setUserFlag('" .. CFG.FLAG .. "', " .. tostring(v) .. ")")
end

-- DCSCrew v1.24: a multiplayer client (someone else's server)
local function onClient()
    local okM, mp = pcall(function() return DCS.isMultiplayer() end)
    local okS, srv = pcall(function() return DCS.isServer() end)
    return okM and mp == true and not (okS and srv == true)
end

-- DCSCrew v1.25: client mode - a multiplayer client, or a protected single-player mission whose
-- crew runs in client mode (the core's DCSCREW_CLIENT_MODE; the 'mission' state is blocked there)
local function clientMode()
    if onClient() then return true end
    local f = rawget(_G, "DCSCREW_CLIENT_MODE")
    if type(f) ~= "function" then return false end
    local ok, on = pcall(f)
    return ok and on == true
end

local function showMessage(msg, t)
    if not CFG.SHOW_MESSAGES then return end
    if clientMode() then                                  -- v1.24: the client message box (v1.25: client mode)
        local L = rawget(_G, "DCSCREW_LOADER")
        local core = L and L.state and L.state.core
        local cl = core and core.client and core.client()
        if cl and cl.showText then pcall(cl.showText, msg, t or 5) end
        return
    end
    msg = msg:gsub("'", "\\'")
    runIn("server",
        "trigger.action.outText('" .. msg .. "', " .. tostring(t or 5) .. ", false)")
end

-- Player aircraft type via the mission scripting ("server") state.
-- Returns typeName string, or nil if it can't be determined.
local function getPlayerType()
    local res = runIn("server", [[
        local u = world.getPlayer and world.getPlayer()
        if u and u.isExist and u:isExist() then return u:getTypeName() end
        for _, side in ipairs({2, 1, 0}) do
            for _, p in ipairs(coalition.getPlayers(side) or {}) do
                return p:getTypeName()
            end
        end
        return ""
    ]])
    if res == nil or res == "" then return nil end
    return res
end

local function clickMission(device, command, value)
    local code = string.format(
        "_G.a_cockpit_perform_clickable_action(%d, %d, %s, '') return 'ok'",
        device, command, tostring(value))
    return runIn("mission", code) == "ok"
end

local function clickExport(device, command, value)
    local code = string.format(
        "local d = GetDevice(%d) if d then d:performClickableAction(%d, %s) return 'ok' end return 'nodev'",
        device, command, tostring(value))
    local r = runIn("export", code)
    if r == "nodev" then logError("export: GetDevice(" .. device .. ") is nil") end
    return r == "ok"
end

local function selfData()
    local ok, d = pcall(function() return Export and Export.LoGetSelfData and Export.LoGetSelfData() end)
    return ok and type(d) == "table" and d or nil
end

-- DCSCrew v1.24: straight from the hook (client): Export.GetDevice(d):performClickableAction(c, v).
-- ASSUMED (to check in DCS): this moves the Mosquito bomb-panel switches on a client, as
-- Edward's EdwardControls.lua does for its controls (devices 3 / 4 / 5); device 17 (last step)
-- not tried by Edward.
local function clickHook(device, command, value)
    local d = selfData()
    if not d or d.Name ~= CFG.AIRCRAFT_TYPE then
        logError("hook click " .. device .. "/" .. command .. " skipped - not in a Mosquito")
        return false
    end
    local E = rawget(_G, "Export")
    if not (E and E.GetDevice) then logError("hook click: no Export.GetDevice"); return false end
    local okD, dev = pcall(E.GetDevice, device)
    if not okD or not dev then logError("hook click: GetDevice(" .. device .. ") is nil"); return false end
    local okC, err = pcall(function() dev:performClickableAction(command, value) end)
    if not okC then logError("hook click " .. device .. "/" .. command .. " failed: " .. tostring(err)) end
    return okC
end

local CLICKERS = { mission = clickMission, export = clickExport, hook = clickHook }

-- DCSCrew v1.23: no cockpit write before the aircraft is born (LoGetSelfData().Flags.Born);
-- earlier writes crash DCS (Edward author's finding). All modes, single player included.
local function born()
    local ok, d = pcall(function() return Export and Export.LoGetSelfData and Export.LoGetSelfData() end)
    return ok and type(d) == "table" and type(d.Flags) == "table" and d.Flags.Born == true
end

local function click(device, command, value)
    if not born() then
        logError("click " .. device .. "/" .. command .. " skipped - the aircraft isn't born yet (Flags.Born)")
        return
    end
    local order
    if onClient() then
        order = { "hook" }                -- v1.24: no mission / export state on a client
    elseif clientMode() then
        order = { "hook", "export" }      -- v1.25: protected mission - never the blocked 'mission' state
    elseif CFG.CLICK_METHOD == "mission" or CFG.CLICK_METHOD == "export" then
        order = { CFG.CLICK_METHOD }
    elseif clickState then
        order = { clickState }            -- reuse what worked earlier
    else
        order = { "mission", "export" }   -- auto
    end
    for _, st in ipairs(order) do
        if CLICKERS[st](device, command, value) then
            clickState = st
            return
        end
    end
    logError(string.format("click %d/%d/%s failed (tried %s)",
        device, command, tostring(value), table.concat(order, ", ")))
end

-- Logs which DCS states answer net.dostring_in, for troubleshooting
local function selfTest()
    local function probe(state, code)
        local ok, res, success = pcall(net.dostring_in, state, code)
        return string.format("%s -> ok=%s res=%s success=%s",
            state, tostring(ok), tostring(res), tostring(success))
    end
    logInfo("Self-test " .. probe("server",  "return 'alive'"))
    logInfo("Self-test " .. probe("mission", "return type(_G.a_cockpit_perform_clickable_action)"))
    logInfo("Self-test " .. probe("export",  "return type(GetDevice)"))
end

-- Fresh load every bomb run, so edits to the panel file apply immediately
local function panelFile()
    for _, p in ipairs(CFG.PANEL_FILES) do
        if lfs.attributes(p, "mode") == "file" then return p end
    end
    return CFG.PANEL_FILES[1]
end

local function loadAutomation()
    local path = panelFile()
    local ok, result = pcall(dofile, path)
    if ok and type(result) == "table" then
        automation = result
        return true
    end
    logError("Error loading " .. path .. ": " .. tostring(result))
    automation = nil
    return false
end

----------------------------------------------------------------
-- Callbacks
----------------------------------------------------------------
local handler = {}

function handler.onSimulationStart()
    isBusy, automation, nextPoll, clickState = false, nil, 0, nil
    busyKind, pendingClose = nil, false
    simRunning = true
    if onClient() then          -- v1.24: no states to probe on a client; the Navigator calls in directly
        logInfo("Ready (multiplayer client: the Navigator's request comes straight in, switches from the hook)")
        return
    end
    if clientMode() then        -- v1.25: protected mission in client mode (e.g. after a reload): no 'mission' probe
        logInfo("Ready (client mode, protected mission: the Navigator's request comes straight in, switches from the hook)")
        return
    end
    pcall(selfTest)
    -- make sure a stale flag from a previous run can't fire
    if not DCS.isMultiplayer() or DCS.isServer() then
        setFlag(0)
    end
    logInfo("Ready (watching flag " .. CFG.FLAG .. ")")
end

function handler.onSimulationStop()
    isBusy, automation, simRunning = false, nil, false
    busyKind, pendingClose = nil, false
end

function handler.onSimulationFrame()
    if not simRunning then return end   -- no mission loaded yet (main menu)
    local now = DCS.getModelTime()

    -- Run an active sequence every frame
    if isBusy then
        local ok, done = pcall(automation.update, now, click)
        if not ok then
            logError("Sequence error: " .. tostring(done))
            isBusy = false
        elseif done then
            isBusy = false
            if busyKind == "close" then
                logInfo("Bomb doors lever up - doors closing (clicks via " .. tostring(clickState) .. ")")
            else
                logInfo("Bomb panel sequence complete (clicks via " .. tostring(clickState) .. ")" ..
                    (onClient() and " - multiplayer client" or (clientMode() and " - client mode (protected mission)" or "")))
                showMessage("Navigator: Bomb panel setup complete", 5)
                -- spoken by the MosquitoCrew mod (v0.13) when it loaded this file
                if type(MOSQUITOCREW_VOICE) == "function" then pcall(MOSQUITOCREW_VOICE, "bomb_panel_set.ogg") end
            end
            busyKind = nil
            if pendingClose then                -- v1.45: the run was stopped while the panel was being set up
                pendingClose = false
                automation, busyKind, isBusy = DOORS_CLOSE, "close", true
            end
        end
        return
    end

    -- Otherwise poll the flag a few times per second
    if now < nextPoll then return end
    nextPoll = now + CFG.POLL_INTERVAL

    if clientMode() then return end   -- v1.24 client / v1.25 protected mission: the Navigator calls in directly
    local req = getFlag()
    if req ~= 1 and req ~= 2 then return end

    setFlag(0)  -- consume the request (like clearFile() did)

    if req == 2 then                    -- v1.45: bomb run stopped - close the bomb doors
        if getPlayerType() == CFG.AIRCRAFT_TYPE then
            automation, busyKind, isBusy = DOORS_CLOSE, "close", true
            logInfo("Bomb run stopped - closing the bomb doors")
        end
        return
    end

    local typeName = getPlayerType()
    if typeName == nil then
        logInfo("Aircraft type unknown - running bomb panel sequence anyway")
    elseif typeName ~= CFG.AIRCRAFT_TYPE then
        logInfo("Request ignored - aircraft is '" .. typeName .. "'")
        showMessage("Navigator: Bomb panel automation is Mosquito only", 5)
        return
    end

    if loadAutomation() and automation.start and automation.update then
        automation.start(now)
        isBusy, busyKind = true, "panel"
        logInfo("Bomb panel sequence started")
    else
        showMessage("Navigator: Bomb panel script failed to load - see dcs.log", 8)
    end
end

-- DCSCrew v1.24: the client Navigator's request (DCSCREW_CLIENT_BOMB_PANEL in the client world).
-- Returns true when the sequence starts (or already runs), else false, reason.
function DCSCREW_MOSQUITO_BOMB_PANEL(what)
    if not simRunning then return false, "no mission running" end
    if what == "close" then                -- v1.45: bomb run stopped - close the bomb doors
        if isBusy then pendingClose = (busyKind == "panel"); return true end
        local d = selfData()
        if not (d and d.Name == CFG.AIRCRAFT_TYPE and type(d.Flags) == "table" and d.Flags.Born == true) then
            return false, "not in a Mosquito"
        end
        automation, busyKind, isBusy = DOORS_CLOSE, "close", true
        logInfo("Bomb run stopped - closing the bomb doors (multiplayer client / client mode)")
        return true
    end
    if isBusy then return true end
    local d = selfData()
    if not (d and type(d.Flags) == "table" and d.Flags.Born == true) then
        logInfo("Client bomb panel request: the aircraft isn't born yet (Flags.Born) - nothing pressed")
        return false, "the aircraft isn't ready yet"
    end
    if d.Name ~= CFG.AIRCRAFT_TYPE then
        logInfo("Client bomb panel request ignored - aircraft is '" .. tostring(d.Name) .. "'")
        return false, "Mosquito only"
    end
    if not (loadAutomation() and automation.start and automation.update) then
        return false, "bomb panel script failed to load - see dcs.log"
    end
    automation.start(DCS.getModelTime())
    isBusy, busyKind = true, "panel"
    logInfo("Bomb panel sequence started (" .. (onClient() and "multiplayer client" or "client mode, protected mission") ..
        ", switches from the hook)")
    return true
end

DCS.setUserCallbacks(handler)
logInfo("MosquitoAuto v1.2 loaded (panel file: " .. panelFile() .. ")")
