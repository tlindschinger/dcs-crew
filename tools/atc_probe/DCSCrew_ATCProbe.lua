----------------------------------------------------------------
-- DCSCrew_ATCProbe.lua  v0.01  (diagnostic only, not part of DCSCrew)
-- Logs what DCS reports about radio/ATC traffic, so we can tell whether
-- an "Inbound" call and ATC's heading/QFE reply can be detected.
-- Writes lines tagged "DCSCrewProbe" to Saved Games\DCS\Logs\dcs.log.
-- Changes nothing in the game. Delete this file to remove it.
--
-- Three routes are logged:
--   A. hook callbacks onRadioCommand / onRadioMessage / onShowRadioMenu
--   B. the comms-menu module (any loaded table with onMsgStart), wrapped
--      read-only: onMsgStart / onMsgFinish / onMsgEvent
--   C. onGameEvent (everything except frequent ones), for context
----------------------------------------------------------------
local TAG = "DCSCrewProbe"
local MAXLINES = 1500
local lines = 0

local function out(msg)
    if lines >= MAXLINES then return end
    lines = lines + 1
    if lines == MAXLINES then msg = msg .. "  [line limit reached, probe now silent]" end
    pcall(function() log.write(TAG, log.INFO, msg) end)
end

local function ser(v, depth, seen)
    depth = depth or 0
    seen = seen or {}
    local t = type(v)
    if t == "string" then return string.format("%q", #v > 300 and (v:sub(1, 300) .. "...") or v) end
    if t ~= "table" then return tostring(v) end
    if seen[v] then return "<seen>" end
    if depth >= 3 then return "{...}" end
    seen[v] = true
    local parts, n = {}, 0
    for k, x in pairs(v) do
        n = n + 1
        if n > 40 then parts[#parts + 1] = "..."; break end
        if type(x) ~= "function" then
            parts[#parts + 1] = tostring(k) .. "=" .. ser(x, depth + 1, seen)
        end
    end
    return "{" .. table.concat(parts, ", ") .. "}"
end

local function args(...)
    local n = select("#", ...)
    local p = {}
    for i = 1, n do
        local ok, s = pcall(ser, (select(i, ...)))
        p[#p + 1] = ok and s or "<?>"
    end
    return table.concat(p, " | ")
end

local function now()
    local ok, t = pcall(function() return DCS.getModelTime() end)
    return ok and t and string.format("t=%.1f", t) or "t=?"
end

-- B. wrap the comms-menu module once it exists
local wrapped = {}
local WRAP = { "onMsgStart", "onMsgFinish", "onMsgEvent" }

local function wrapTable(name, tbl)
    if wrapped[tbl] then return false end
    wrapped[tbl] = true
    local done = {}
    for _, fn in ipairs(WRAP) do
        local orig = rawget(tbl, fn)
        if type(orig) == "function" then
            tbl[fn] = function(...)
                out(string.format("B %s %s.%s: %s", now(), name, fn, args(...)))
                return orig(...)
            end
            done[#done + 1] = fn
        end
    end
    out("B wrapped " .. name .. ": " .. table.concat(done, ", "))
    return true
end

local function findPanel()
    local found = 0
    for name, tbl in pairs(package.loaded) do
        if type(tbl) == "table" and type(rawget(tbl, "onMsgStart")) == "function" then
            if wrapTable(tostring(name), tbl) then found = found + 1 end
        end
    end
    return found
end

local probe = {}
local searchUntil = nil
local frames = 0

-- A. hook callbacks
function probe.onRadioCommand(...)   out("A " .. now() .. " onRadioCommand: " .. args(...)) end
function probe.onRadioMessage(...)   out("A " .. now() .. " onRadioMessage: " .. args(...)) end
function probe.onShowRadioMenu(...)  out("A " .. now() .. " onShowRadioMenu: " .. args(...)) end

-- C. game events
function probe.onGameEvent(ev, ...)
    if ev == "mission_end" or ev == "takeoff" or ev == "landing" or ev == "change_slot"
        or ev == "crash" or ev == "eject" or ev == "pilot_death" then
        out("C " .. now() .. " onGameEvent " .. tostring(ev) .. ": " .. args(...))
    end
end

function probe.onSimulationStart()
    lines = 0
    local unit = "?"
    pcall(function() unit = tostring(DCS.getPlayerUnitType and DCS.getPlayerUnitType()) end)
    out("probe v0.01 simulation start, player unit type " .. unit)
    local names = {}
    for name in pairs(package.loaded) do
        local s = tostring(name)
        if s:lower():find("radio") or s:lower():find("command") or s:lower():find("dialog") then
            names[#names + 1] = s
        end
    end
    table.sort(names)
    out("loaded modules with radio/command/dialog in the name: " .. table.concat(names, ", "))
    findPanel()
    searchUntil = 30   -- keep looking for the comms-menu module for 30 s of model time
end

function probe.onSimulationFrame()
    if not searchUntil then return end
    frames = frames + 1
    if frames % 60 ~= 0 then return end
    findPanel()
    local ok, t = pcall(DCS.getModelTime)
    if ok and t and t > searchUntil then
        searchUntil = nil
        local n = 0
        for _ in pairs(wrapped) do n = n + 1 end
        out("comms-menu search done, wrapped tables: " .. n)
    end
end

function probe.onSimulationStop()
    out("probe simulation stop, " .. lines .. " lines this mission")
    searchUntil = nil
end

DCS.setUserCallbacks(probe)
out("probe v0.01 loaded")
