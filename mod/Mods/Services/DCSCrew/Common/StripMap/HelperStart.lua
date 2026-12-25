----------------------------------------------------------------
-- HelperStart.lua  v1.0 (DCSCrew v1.24) - starts "StripMap helper.pyw" when DCS starts
-- Toni's v1.23 MP client log: while connected to a server os.execute does nothing and io.popen
-- is nil in the hook, so a strip map build on a client waited until the helper was started by
-- hand. The hook therefore starts the helper once at DCS start-up (hook load, in the main menu,
-- before any server join) with the bundled Python (<mod root>\Python\pythonw.exe). One copy: if
-- a helper's heartbeat (DCSCrew\StripMap\helper_alive.txt) is fresh nothing is started, and the
-- helper itself quits when another up-to-date copy runs; it quits 15 minutes after DCS closes.
-- The strip map's own fallbacks (Python started per build, then the helper) stay as they were.
-- ASSUMED (not tested in DCS): os.execute works in the hook at DCS start-up (not connected to a
-- server; Toni's SP log shows builds started from the hook), and 'start' returns at once.
-- v1.1 (DCSCrew v1.25): Toni's v1.24 log - a v0.31 helper left running from the previous DCS
-- session ("helper already running at DCS start") failed every build (old kneeboard_core). The
-- heartbeat says "<pid> <time> v<ver>"; when the running helper is older than the bundled one
-- (HELPER_VERSION read from the .pyw, else H.HELPER_VERSION) the bundled one is started anyway:
-- it stops the older copy (taskkill) and takes over. Log "strip map: older helper vX running -
-- starting vY". A heartbeat without a version is a helper from before v0.31.
-- DCSCrew v1.29: Toni's v1.28 screenshot - an empty cmd.exe window stayed open from DCS
-- start. 'start "" /B' made pythonw share the console that os.execute's cmd.exe opened, so that
-- console lived as long as the helper (closing it probably killed the helper). Now 'start "" /MIN'
-- (no /B): the helper gets no console of its own (pythonw), cmd.exe exits at once and its console
-- closes. ASSUMED (not tested in DCS): a brief console flash from os.execute itself may remain.
-- DCSCrew v1.30: Toni's v1.29 log - with Windows Terminal as the default terminal the empty cmd.exe tab
-- still stayed open (start "" /MIN did not help). Helper v0.33 starts itself again detached and the
-- first copy quits at once (see StripMap helper.pyw); HELPER_VERSION 0.33 so a running v0.32 is replaced.
-- DCSCrew v1.36: Toni's v1.35 SP log - in a mission os.execute ran nothing on his PC (as on an MP
-- client), so the helper is the only way maps get built there, and it had died / hung. HELPER_VERSION
-- 0.34 (a running 0.33 is replaced). v1.37: 0.35 (closes the cmd.exe tab DCS left open; a running 0.34 is replaced). v1.41: 0.36 (stops within 5 s when DCS closes). ctx.why says when it is called: nil = "DCS start" (as before),
-- or "build start" / "mission load" / "mission stop" (StripMap.lua M.ensureHelper, for a helper whose
-- heartbeat is stale); the log lines say "at <why>". ASSUMED (not tested in DCS): os.execute works
-- at mission load / back in the menu where it does nothing in the mission; the log tells.
-- Called by DCSCrew_core.lua core.start (not after a reload).
--   start(ctx) ctx = { lfs, log, writedir, modRoot, execute (os.execute), now (os.time),
--                      open (io.open), why (v1.36) }
--   returns "running" / "started" / "replaced" / "no python" / "no helper" / "failed"
----------------------------------------------------------------
local H = { VERSION = "1.1", HELPER_VERSION = "0.36" }   -- = HELPER_VERSION in StripMap helper.pyw

local function q(s) return '"' .. tostring(s) .. '"' end

function H.command(python, helper)
    return 'start "" /MIN ' .. q(python) .. " " .. q(helper)   -- v1.29: no /B (see header)
end

local function readAll(open, path)
    local ok, f = pcall(open, path, "r")
    if not ok or not f then return nil end
    local ok2, text = pcall(function() return f:read("*a") end)
    pcall(function() f:close() end)
    return ok2 and text or nil
end

-- "0.31" -> {0, 31}; a < b numerically per part
function H.older(a, b)
    local pa, pb = {}, {}
    for n in tostring(a or ""):gmatch("%d+") do pa[#pa + 1] = tonumber(n) end
    for n in tostring(b or ""):gmatch("%d+") do pb[#pb + 1] = tonumber(n) end
    for i = 1, math.max(#pa, #pb) do
        local x, y = pa[i] or 0, pb[i] or 0
        if x ~= y then return x < y end
    end
    return false
end

-- the running helper's version from the heartbeat text ("" = before v0.31, nil = unreadable)
function H.aliveVersion(text)
    if type(text) ~= "string" then return nil end
    local pid = text:match("^%s*(%d+)")
    if not pid then return nil end
    return text:match("^%s*%d+%s+%d+%s+v([%d%.]+)") or ""
end

-- the bundled helper's version (HELPER_VERSION = "x.y" in the .pyw), else H.HELPER_VERSION
function H.bundledVersion(text)
    return type(text) == "string" and text:match('\nHELPER_VERSION%s*=%s*"([%d%.]+)"') or H.HELPER_VERSION
end

function H.start(ctx)
    local lfs, log = ctx.lfs, ctx.log or function() end
    local at = "at " .. tostring(ctx.why or "DCS start")                 -- v1.36
    local root = ctx.modRoot or ""
    local python = root .. [[Python\pythonw.exe]]
    local helper = root .. [[Common\StripMap\StripMap helper.pyw]]
    local alive = (ctx.writedir or "") .. [[DCSCrew\StripMap\helper_alive.txt]]
    local function isFile(p)
        local ok, m = pcall(lfs.attributes, p, "mode")
        return ok and m == "file"
    end
    local okM, m = pcall(lfs.attributes, alive, "modification")
    m = okM and tonumber(m) or nil
    local t = (ctx.now or os.time)()
    local replacing
    if m and math.abs(t - m) <= 10 then
        local open = ctx.open or io.open
        local running = H.aliveVersion(readAll(open, alive))
        local bundled = H.bundledVersion(readAll(open, helper))
        if running == nil or not H.older(running, bundled) then
            log("strip map: helper already running " .. at .. (running and running ~= "" and (" (v" .. running .. ")") or ""))
            return "running"
        end
        replacing = true
        log("strip map: older helper " .. (running ~= "" and ("v" .. running) or "(before v0.31)") .. " running - starting v" .. bundled)
    end
    if not isFile(helper) then
        log("strip map: helper not started " .. at .. " - " .. helper .. " not found")
        return "no helper"
    end
    if not isFile(python) then
        log("strip map: helper not started " .. at .. " - no bundled Python (" .. python ..
            "); the strip map starts Python per build as before")
        return "no python"
    end
    local cmd = H.command(python, helper)
    local ok, res = pcall(ctx.execute or os.execute, cmd)
    if not ok then
        log("strip map: helper start " .. at .. " failed: " .. tostring(res) .. " (" .. cmd .. ")")
        return "failed"
    end
    log("strip map: helper started " .. at .. " (" .. cmd .. " -> " .. tostring(res) .. ")")
    return replacing and "replaced" or "started"
end

return H
