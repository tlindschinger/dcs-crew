----------------------------------------------------------------
-- Common\Client\MissionBridge.lua  v1 (DCSCrew Middle Way release 2, 16 Dec 2026)
-- HOOK SIDE of the single-player mission bridge. In any sandbox run (Special page "Crew runs in:
-- Sandbox", or v1.36 a sandbox-first aircraft: the Gazelle, also in Auto) the crew runs in the client sandbox (ClientWorld.lua) in single player and as the
-- host too. The few things only the mission scripting environment can do go through a small
-- mission-side agent (MissionBridgeAgent.lua, sent once per mission with net.dostring_in('server')):
--   F10 map marks (the crew reads the mark events and draws its own: Nearest, AUTO TARGET),
--   signal flares, DF beacons (radio transmitters).
-- No bridge on a multiplayer client (no mission state). v1.40: protected missions have the bridge too
-- (Toni's test, 19 Dec). Without it those items stay "not available" (release 1).
-- v1.36 (Toni's v1.35 log): the Gazelle (sandbox-first) gets the bridge too in SP / as host - its
-- script now has the F10 marks, Divert Beacon, ADF to DF Mark and Signal Flares items. Client.lua
-- logs why the bridge is / isn't up ("mission bridge: ...").
--
-- make(ctx) -> B
--   ctx: log(msg), dostring(state, code) -> res, success (net.dostring_in), agentPath, now()
--   B.start(why) -> ok, reason   inject the agent; reason "autoexec" (B.missing) / "no answer" / "agent missing"
--   B.up() -> bool
--   B.call(name, ...) -> ok, err  one of the agent's CALLS (marks, flares, transmitters)
--   B.poll() -> list of events   plain tables { id, time, idx, text, pos, coalition, groupID,
--                                 initiator = unit name, target = unit name, weapon = {...} }
--   B.stop(why)
--   B.FEATURES                   what the bridge gives back: marks, flares, df
--   B.FORWARD                    event ids the agent forwards: shot 1, hit 2, shooting start 23, marks 25-27
--   B.weapon(k) -> { x, p, v }   a forwarded event's weapon now (exists, point, velocity) or nil
-- Not tested in DCS (offline: test\common\mission_bridge_test.py).
----------------------------------------------------------------
local POLL_S = 0.2   -- ASSUMED (not tested in DCS): one dostring_in every 0.2 s is cheap in the hook frame

return function(ctx)
    local B = { FEATURES = { marks = true, flares = true, df = true, hits = true, shots = true },
                FORWARD = { 1, 2, 23, 25, 26, 27 } }   -- Toni, 16 Dec: shots / hits / shooting start too
    local on, pollAt, errors = false, -1e9, 0
    local function log(m) pcall(ctx.log, "mission bridge: " .. tostring(m)) end

    local function ser(v, depth)
        local t = type(v)
        if t == "number" then
            if v ~= v or v == math.huge or v == -math.huge then return "0" end
            return string.format("%.17g", v)
        elseif t == "string" then return string.format("%q", v)
        elseif t == "boolean" then return tostring(v)
        elseif t == "table" and (depth or 0) < 4 then
            local out = {}
            for k, x in pairs(v) do
                local tk = type(k)
                if (tk == "number" or tk == "string") and (type(x) == "number" or type(x) == "string"
                        or type(x) == "boolean" or type(x) == "table") then
                    out[#out + 1] = "[" .. ser(k, 9) .. "]=" .. ser(x, (depth or 0) + 1)
                end
            end
            return "{" .. table.concat(out, ",") .. "}"
        end
        return "nil"
    end
    B.ser = ser

    local function parse(s)
        if type(s) ~= "string" or s == "" then return nil end
        local f = loadstring("return " .. s)
        if not f then return nil end
        setfenv(f, {})                                      -- data only
        local ok, v = pcall(f)
        return ok and v or nil
    end
    B.parse = parse

    local function server(code)
        local ok, res, success = pcall(ctx.dostring, "server", code)
        if not ok then return nil, tostring(res) end
        if success == false then return nil, tostring(res) end
        return res
    end

    function B.up() return on end

    -- v1.40 (Toni's v1.39 test, 19 Dec): autoexec.cfg holds LISTS since DCS 2.9.18 (as in Toni's file):
    --     net.allow_unsafe_api = { "userhooks", }
    --     net.allow_dostring_in = { "server", ... }
    -- The bridge needs "userhooks" in the first and "server" in the second - nothing else (Toni: bridge,
    -- DF beacons and the Mosquito bomb panel all work with "mission" removed, also in a protected mission).
    -- When the agent doesn't answer, the file itself is read (ctx.autoexecPath: a path or a function
    -- returning one) to name what is missing. B.autoexecMissing(text) -> list of { list, value } not
    -- there ("--" comments don't count; table.insert(net.allow_..., "x") counts too); no file (nil) = both.
    B.NEEDED = { { list = "allow_unsafe_api", value = "userhooks" }, { list = "allow_dostring_in", value = "server" } }
    function B.autoexecMissing(text)
        local have = {}
        if type(text) == "string" then
            local code = {}
            for line in (text .. "\n"):gmatch("([^\n]*)\n") do code[#code + 1] = (line:gsub("%-%-.*$", "")) end
            code = table.concat(code, "\n")
            for _, need in ipairs(B.NEEDED) do
                local l = need.list
                local function add(block)
                    for v in block:gmatch("[\"']([%w_]+)[\"']") do have[l .. "/" .. v:lower()] = true end
                end
                for block in code:gmatch(l .. "%s*=%s*(%b{})") do add(block) end
                for v in code:gmatch("table%.insert%s*%(%s*net%." .. l .. "%s*,%s*[\"']([%w_]+)[\"']") do
                    have[l .. "/" .. v:lower()] = true
                end
            end
        end
        local miss = {}
        for _, need in ipairs(B.NEEDED) do
            if not have[need.list .. "/" .. need.value] then miss[#miss + 1] = need end
        end
        return miss
    end
    -- -> list of missing entries (empty = all there), the path, found; nil when the file can't be located
    local function autoexecCheck()
        local p = ctx.autoexecPath
        if type(p) == "function" then local okF, r = pcall(p); p = okF and r or nil end
        if type(p) ~= "string" or p == "" then return nil end
        local txt
        local fh = io.open(p, "r")
        if fh then txt = fh:read("*a"); fh:close() end
        return B.autoexecMissing(txt), p, txt ~= nil
    end
    B.autoexecCheck = autoexecCheck
    -- '"server" in net.allow_dostring_in and "userhooks" in net.allow_unsafe_api' (log and on-screen note)
    function B.linesText(miss)
        local parts = {}
        for _, m in ipairs(miss or {}) do
            parts[#parts + 1] = string.format("%q in net.%s", tostring(m.value), tostring(m.list))
        end
        return table.concat(parts, " and ")
    end
    local function missingLines(res)
        local miss, p, found = autoexecCheck()
        if miss and #miss > 0 then
            B.missing = miss
            log("not started - autoexec.cfg " .. (found and "has no " or "not found, needs ") .. B.linesText(miss) ..
                " (" .. tostring(p) .. "); run \"Set up autoexec.cfg for DCSCrew.bat\" or add it, then restart DCS" ..
                " (the server state answered: " .. tostring(res) .. ")")
            return true
        end
        return false
    end

    -- v1.40: no 'mission' probe any more (it answered without "mission" allowed, and protected missions
    -- don't block the bridge - Toni, 19 Dec). The agent goes to the 'server' state; if it doesn't
    -- answer: reason "autoexec" (B.missing = what the file lacks) or "no answer".
    function B.start(why)
        if on then return true end
        B.missing = nil
        local fh = io.open(ctx.agentPath, "r")
        if not fh then
            log("not started - agent file missing: " .. tostring(ctx.agentPath))
            return false, "agent missing"
        end
        local src = fh:read("*a"); fh:close()
        local res, err = server(src)
        if not (res and tostring(res):find("^DCSCrew bridge ")) then
            if missingLines(res or err) then return false, "autoexec" end
            log("not started - the agent didn't answer: " .. tostring(res or err))
            return false, "no answer"
        end
        local okS = server("return DCSCREW_BRIDGE.start(" .. ser(B.FORWARD) .. ")")
        on, pollAt, errors = true, -1e9, 0
        log("up (" .. tostring(res) .. ", " .. tostring(why) .. ") - F10 marks, signal flares, DF beacons and hit / shot events" ..
            " through the mission; events " .. table.concat(B.FORWARD, ", ") .. (okS == "ok" and "" or " (start: " .. tostring(okS) .. ")"))
        return true
    end

    function B.stop(why)
        if not on then return end
        on = false
        server("if DCSCREW_BRIDGE then return DCSCREW_BRIDGE.stop() end")
        log("down (" .. tostring(why or "stop") .. ")")
    end

    local function failed(what, err)
        errors = errors + 1
        if errors <= 5 then log(what .. " failed: " .. tostring(err)) end
    end

    function B.call(name, ...)
        if not on then return false, "no mission bridge" end
        local args = { n = select("#", ...), ... }
        local res, err = server(string.format("return DCSCREW_BRIDGE and DCSCREW_BRIDGE.call(%q, %s) or 'error: no agent'",
            tostring(name), ser(args)))
        if res == "ok" then return true end
        failed(tostring(name), res or err)
        return false, tostring(res or err)
    end

    -- a forwarded event's weapon now (one call to the mission state each time - the Mosquito asks
    -- a few times a second while a bomb falls). ASSUMED (not tested in DCS): cheap enough.
    function B.weapon(k)
        if not on then return nil end
        local res, err = server(string.format("return DCSCREW_BRIDGE and DCSCREW_BRIDGE.weapon(%d) or ''", tonumber(k) or -1))
        if not res then failed("weapon", err); return nil end
        local w = parse(res)
        return type(w) == "table" and w or nil
    end

    -- the queued events, at most every POLL_S s (now = model time)
    function B.poll(now)
        if not on then return {} end
        now = tonumber(now) or 0
        if now - pollAt < POLL_S then return {} end
        pollAt = now
        local res, err = server("return DCSCREW_BRIDGE and DCSCREW_BRIDGE.poll() or ''")
        if not res then failed("poll", err); return {} end
        local list = parse(res)
        if type(list) ~= "table" then return {} end
        local out = {}
        for _, e in ipairs(list) do
            if type(e) == "table" and e.id == -1 then log(tostring(e.dropped) .. " event(s) dropped (queue full)")
            elseif type(e) == "table" then out[#out + 1] = e end
        end
        return out
    end

    return B
end
