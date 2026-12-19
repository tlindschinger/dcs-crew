----------------------------------------------------------------
-- Common\Client\MissionBridge.lua  v1 (DCSCrew Middle Way release 2, 16 Dec 2026)
-- HOOK SIDE of the single-player mission bridge. In any sandbox run (Special page "Crew runs in:
-- Sandbox", or v1.36 a sandbox-first aircraft: the Gazelle, also in Auto) the crew runs in the client sandbox (ClientWorld.lua) in single player and as the
-- host too. The few things only the mission scripting environment can do go through a small
-- mission-side agent (MissionBridgeAgent.lua, sent once per mission with net.dostring_in('server')):
--   F10 map marks (the crew reads the mark events and draws its own: Nearest, AUTO TARGET),
--   signal flares, DF beacons (radio transmitters).
-- No bridge on a multiplayer client (no mission state), in a protected mission (the 'mission'
-- state answers "Invalid state name"). Then those items stay "not available" (release 1).
-- v1.36 (Toni's v1.35 log): the Gazelle (sandbox-first) gets the bridge too in SP / as host - its
-- script now has the F10 marks, Divert Beacon, ADF to DF Mark and Signal Flares items. Client.lua
-- logs why the bridge is / isn't up ("mission bridge: ...").
--
-- make(ctx) -> B
--   ctx: log(msg), dostring(state, code) -> res, success (net.dostring_in), agentPath, now()
--   B.start(why) -> ok, reason   inject the agent (probe 'mission' first: protected = no bridge)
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

    -- ASSUMED (not tested in DCS): the 'mission' state answers "return 'ok'" in an unprotected
    -- mission and fails ("Invalid state name" / an error) in a protected one.
    function B.start(why)
        if on then return true end
        -- a protected (encrypted) mission blocks the 'mission' state: no bridge there (Toni, 16 Dec)
        local okP, resP, successP = pcall(ctx.dostring, "mission", "return 'ok'")
        if not okP or successP == false or tostring(resP):find("Invalid state name", 1, true) then
            log("not started - the mission state doesn't answer (protected mission?): " .. tostring(resP))
            return false, "protected"
        end
        local fh = io.open(ctx.agentPath, "r")
        if not fh then
            log("not started - agent file missing: " .. tostring(ctx.agentPath))
            return false, "agent missing"
        end
        local src = fh:read("*a"); fh:close()
        local res, err = server(src)
        if not (res and tostring(res):find("^DCSCrew bridge ")) then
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
