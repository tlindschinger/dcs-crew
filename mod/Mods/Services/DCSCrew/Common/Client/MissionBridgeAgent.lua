----------------------------------------------------------------
-- Common\Client\MissionBridgeAgent.lua  v1 (DCSCrew Middle Way release 2, 16 Dec 2026)
-- MISSION SIDE. This file is not run in the hooks state: MissionBridge.lua (hook side) reads it
-- and sends it once per mission with net.dostring_in('server', <this file>) - the mission
-- scripting environment (trigger / world / timer), in single player and as the host only, and
-- only in a sandbox run (Special page "Crew runs in: Sandbox", v1.36 also a sandbox-first
-- aircraft - the Gazelle, in Auto too). Never in a protected mission and
-- never on a multiplayer client (no mission state there). The crew itself stays in the client
-- sandbox (Common\Client\ClientWorld.lua); this agent only does what the sandbox can't:
--   commands (hook -> mission):  DCSCREW_BRIDGE.call(name, args) - a fixed list (CALLS below):
--     F10 marks (markToAll / markToGroup / markToCoalition / removeMark), signal flares
--     (signalFlare), DF beacons (radioTransmission / stopRadioTransmission).
--   events (mission -> hook):   world events of the ids in FORWARD are queued and read with
--     DCSCREW_BRIDGE.poll() (Lua table text, at most POLL_MAX per call).
--     Release 2: the mark events (25 added, 26 change, 27 removed); Toni, 16 Dec: also shot (1),
--     hit (2) and shooting start (23) for "We're hit", "Taking fire" and the Mosquito's bomb impact
--     reports (the hook sends the list to DCSCREW_BRIDGE.start). Units go across as plain data
--     { name, coalition, p = point }; a weapon as { k, type, category, target = unit data }.
--   weapons (hook -> mission):  DCSCREW_BRIDGE.weapon(k) - is the weapon of a forwarded event
--     still there, and where: { x = exists, p = point, v = velocity } (the Mosquito follows its
--     bomb to the ground). Kept WEAPON_KEEP_S s or until it is gone, at most WEAPON_MAX.
-- Plain Lua 5.1, no MIST. No crew logic here. Not tested in DCS.
-- ASSUMED (not tested in DCS): net.dostring_in('server', code) runs code in the mission
-- scripting environment and keeps its globals between calls (the core's flag reads rely on the
-- same state); world.addEventHandler works there as in a mission script.
-- ASSUMED: a weapon object kept from an event answers isExist / getPoint / getVelocity until it
-- is gone (isExist false after impact), as when a mission script keeps it.
----------------------------------------------------------------
do
    local B = rawget(_G, "DCSCREW_BRIDGE")
    if type(B) == "table" and B.stop then pcall(B.stop) end      -- a second injection replaces the first
end

DCSCREW_BRIDGE = { V = 1, q = {}, dropped = 0 }
do
    local B = DCSCREW_BRIDGE
    local QUEUE_MAX, POLL_MAX = 200, 40
    local WEAPON_MAX, WEAPON_KEEP_S = 64, 200
    B.w, B.wn = {}, 0           -- k -> { o = weapon object, t = model time }
    local FORWARD = { [25] = true, [26] = true, [27] = true }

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
                if (tk == "number" or tk == "string") and type(x) ~= "function" and type(x) ~= "userdata" then
                    out[#out + 1] = "[" .. ser(k, 9) .. "]=" .. ser(x, (depth or 0) + 1)
                end
            end
            return "{" .. table.concat(out, ",") .. "}"
        end
        return "nil"
    end
    B.ser = ser

    local function name(o)
        if not o then return nil end
        local ok, n = pcall(function() return o:getName() end)
        return ok and n or nil
    end
    local function vec(p)
        if type(p) ~= "table" then return nil end
        return { x = tonumber(p.x) or 0, y = tonumber(p.y) or 0, z = tonumber(p.z) or 0 }
    end

    -- a unit / static / weapon as plain data (nil when there is none or it has no name)
    local function obj(o)
        local n = name(o)
        if not n then return nil end
        local okC, c = pcall(function() return o:getCoalition() end)
        local okP, p = pcall(function() return o:getPoint() end)
        return { name = n, coalition = okC and c or nil, p = okP and vec(p) or nil }
    end

    local function now() local ok, t = pcall(timer.getTime); return ok and t or 0 end
    local function keepWeapon(w)
        local t = now()
        for k, x in pairs(B.w) do if t - x.t > WEAPON_KEEP_S then B.w[k] = nil end end
        local n = 0
        for _ in pairs(B.w) do n = n + 1 end
        if n >= WEAPON_MAX then
            local old
            for k in pairs(B.w) do if not old or k < old then old = k end end
            B.w[old] = nil
        end
        B.wn = B.wn + 1
        B.w[B.wn] = { o = w, t = t }
        return B.wn
    end

    -- one world event as plain data (no DCS objects cross the bridge)
    local function plain(e)
        local r = { id = e.id, time = e.time, idx = e.idx, text = e.text, pos = vec(e.pos),
                    coalition = e.coalition, groupID = e.groupID,
                    initiator = obj(e.initiator), target = obj(e.target) }
        if e.weapon then
            local okD, d = pcall(function() return e.weapon:getDesc() end)
            local okT, t = pcall(function() return e.weapon:getTarget() end)
            r.weapon = { k = keepWeapon(e.weapon), type = (okD and d and d.typeName) or nil,
                         category = (okD and d and d.category) or nil, target = okT and obj(t) or nil }
        end
        return r
    end

    -- a forwarded event's weapon now: { x = true, p, v } or { x = false } (gone / unknown)
    function B.weapon(k)
        local x = B.w[tonumber(k) or -1]
        if not x then return ser({ x = false }) end
        local okE, ex = pcall(function() return x.o:isExist() end)
        if not (okE and ex) then B.w[tonumber(k)] = nil; return ser({ x = false }) end
        local okP, p = pcall(function() return x.o:getPoint() end)
        local okV, v = pcall(function() return x.o:getVelocity() end)
        return ser({ x = true, p = okP and vec(p) or nil, v = okV and vec(v) or nil })
    end

    B.handler = { onEvent = function(_, e)
        if not B.handler or type(e) ~= "table" or not FORWARD[e.id] then return end
        if #B.q >= QUEUE_MAX then table.remove(B.q, 1); B.dropped = B.dropped + 1 end
        local ok, r = pcall(plain, e)
        if ok then B.q[#B.q + 1] = r end
    end }
    world.addEventHandler(B.handler)

    -- forward: optional list of event ids (default the mark events)
    function B.start(forward)
        if type(forward) == "table" then
            FORWARD = {}
            for _, id in ipairs(forward) do FORWARD[tonumber(id) or -1] = true end
        end
        return "ok"
    end

    function B.stop()
        if B.handler then pcall(world.removeEventHandler, B.handler) end
        B.handler, B.q, B.w = nil, {}, {}
        return "ok"
    end

    function B.poll()
        local out = {}
        for i = 1, math.min(#B.q, POLL_MAX) do out[#out + 1] = table.remove(B.q, 1) end
        if B.dropped > 0 then out[#out + 1] = { id = -1, dropped = B.dropped }; B.dropped = 0 end
        return ser(out)
    end

    -- the only calls the hook can make (trigger.action.<name>, looked up at call time)
    local CALLS = { markToAll = true, markToGroup = true, markToCoalition = true, removeMark = true,
                    signalFlare = true, radioTransmission = true, stopRadioTransmission = true }
    -- name, { n = count, ... }: "ok" or "error: ..."
    function B.call(fname, args)
        local f = CALLS[fname] and trigger.action[fname]
        if type(f) ~= "function" then return "error: not a bridge call: " .. tostring(fname) end
        args = type(args) == "table" and args or {}
        local ok, err = pcall(f, unpack(args, 1, tonumber(args.n) or #args))
        if not ok then return "error: " .. tostring(err) end
        return "ok"
    end
end
return "DCSCrew bridge " .. tostring(DCSCREW_BRIDGE.V)
