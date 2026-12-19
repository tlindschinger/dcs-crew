----------------------------------------------------------------
-- Common\Client\ClientObjects.lua  v1.00 (DCSCrew v1.24)
-- Other objects on a multiplayer CLIENT, from Export.LoGetWorldObjects() (as
-- Tacview reads them), only while the server allows object export
-- (Export.LoIsObjectExportAllowed() true). Used by ClientWorld.lua for
--   * threat calls: other aircraft (coalition.getGroups), missiles in flight
--     (a stand-in S_EVENT_SHOT when one closes on us)
--   * moving ships: live position, heading from the object, speed from two
--     samples a few seconds apart (moving-deck divert vectors)
-- Single player and the host don't use it (the mission environment has all this).
-- ASSUMED (not checked in DCS; Export.lua comments / Tacview):
--   * LoGetWorldObjects() -> { [id] = { Name = type name, UnitName, GroupName, CoalitionID
--     (1 red, 2 blue, 0 neutral), Position = { x, y, z } (world metres), Heading (rad, true),
--     Pitch, Bank, Type = { level1, level2, level3, level4 } (wsType: level1 1 air
--     (level2 1 airplane, 2 helicopter), 2 ground, 3 navy, 4 weapon (level2 4 missile)) } }
--   * missiles in flight are in the default list and carry the shooter's CoalitionID
--   * the own aircraft is in the list under LoGetPlayerPlaneId()
-- Not tested in DCS (offline: test\common\client_objects_test.py).
--
-- make(ctx) -> O
--   ctx: log(msg), Export() -> the Export table, modelTime()
--   O.allowed() -> true | false, why      (checked at most every CHECK_S)
--   O.sample(force)                        read the objects (at most every POLL_S)
--   O.all() -> { entry, ... }              entries seen in the last sample
--   O.byUnitName(name) -> entry | nil
--   O.reset()
--   entry: id, unitName, groupName, type, coa, l1, l2, p = { x, y, z }, hdg, pitch, bank,
--          vel = { x, y, z } (nil until two samples SPEED_DT apart), seen (model time),
--          first = { x, y, z } (where it was first seen), firstAt
----------------------------------------------------------------
local POLL_S = 1          -- object read
local CHECK_S = 5         -- LoIsObjectExportAllowed re-check
local SPEED_DT = 2        -- speed from samples at least this far apart (s) ...
local KEEP_S = 10         -- ... and at most this old
local GONE_S = 5          -- not seen for this long: dropped

return function(ctx)
    local O = {}
    local byId, list = {}, {}
    local st = { pollAt = -1e9, checkAt = -1e9, allowed = false, why = "not checked yet", logged = {} }

    local function log(m) if ctx.log then pcall(ctx.log, "client objects: " .. tostring(m)) end end
    local function once(k, m) if not st.logged[k] then st.logged[k] = true; log(m) end end
    local function E()
        local ok, e = pcall(ctx.Export)
        return ok and type(e) == "table" and e or nil
    end
    local function mtime()
        local ok, t = pcall(ctx.modelTime)
        return ok and tonumber(t) or 0
    end

    function O.allowed()
        local t = mtime()
        if t - st.checkAt < CHECK_S and st.checkAt > -1e9 then return st.allowed, st.why end
        st.checkAt = t
        local e = E()
        local was = st.allowed
        if not (e and type(e.LoIsObjectExportAllowed) == "function") then
            st.allowed, st.why = false, "no LoIsObjectExportAllowed in this DCS"
        else
            local ok, a = pcall(e.LoIsObjectExportAllowed)
            if not ok then st.allowed, st.why = false, "LoIsObjectExportAllowed failed: " .. tostring(a)
            elseif a ~= true then st.allowed, st.why = false, "this server doesn't allow object export"
            elseif type(e.LoGetWorldObjects) ~= "function" then st.allowed, st.why = false, "no LoGetWorldObjects in this DCS"
            else st.allowed, st.why = true, nil end
        end
        if st.allowed ~= was or not st.logged.first then
            st.logged.first = true
            log(st.allowed and "object export allowed - other units, missiles and moving ships from LoGetWorldObjects"
                or ("off: " .. tostring(st.why)))
        end
        if not st.allowed then byId, list = {}, {} end
        return st.allowed, st.why
    end

    local function num(v) return tonumber(v) end

    local function speed(en, t)
        -- the oldest sample at least SPEED_DT old (and not older than KEEP_S)
        local h = en.hist
        while #h > 0 and t - h[1].t > KEEP_S do table.remove(h, 1) end
        local ref
        for i = 1, #h do if t - h[i].t >= SPEED_DT then ref = h[i] end end
        if ref then
            local dt = t - ref.t
            en.vel = { x = (en.p.x - ref.x) / dt, y = (en.p.y - ref.y) / dt, z = (en.p.z - ref.z) / dt }
        end
        h[#h + 1] = { t = t, x = en.p.x, y = en.p.y, z = en.p.z }
        if #h > 12 then table.remove(h, 1) end
    end

    function O.sample(force)
        if not O.allowed() then return end
        local t = mtime()
        if not force and t - st.pollAt < POLL_S then return end
        st.pollAt = t
        local e = E()
        local ok, objs = pcall(e.LoGetWorldObjects)
        if not ok or type(objs) ~= "table" then once("read", "LoGetWorldObjects gave nothing: " .. tostring(objs)); return end
        local okP, own = pcall(function() return e.LoGetPlayerPlaneId and e.LoGetPlayerPlaneId() end)
        own = okP and own or nil
        local n = 0
        for id, o in pairs(objs) do
            local p = type(o) == "table" and o.Position
            if type(p) == "table" and num(p.x) and num(p.z) and (own == nil or tostring(id) ~= tostring(own)) then
                if not st.logged.keys then
                    local keys = {}
                    for k in pairs(o) do keys[#keys + 1] = tostring(k) end
                    table.sort(keys)
                    once("keys", "first object's keys: " .. table.concat(keys, ","))
                end
                local en = byId[id]
                if not en then
                    en = { id = id, hist = {}, firstAt = t, first = { x = num(p.x), y = num(p.y) or 0, z = num(p.z) } }
                    byId[id] = en
                end
                local ty = type(o.Type) == "table" and o.Type or {}
                en.unitName = o.UnitName and tostring(o.UnitName) or nil
                en.groupName = o.GroupName and tostring(o.GroupName) or nil
                en.type = tostring(o.Name or "")
                en.coa = num(o.CoalitionID) or 0
                en.l1, en.l2 = num(ty.level1), num(ty.level2)
                en.p = { x = num(p.x), y = num(p.y) or 0, z = num(p.z) }
                en.hdg, en.pitch, en.bank = num(o.Heading) or 0, num(o.Pitch) or 0, num(o.Bank) or 0
                en.seen = t
                speed(en, t)
                n = n + 1
            end
        end
        list = {}
        for id, en in pairs(byId) do
            if t - en.seen > GONE_S then byId[id] = nil
            elseif en.seen == t then list[#list + 1] = en end
        end
        table.sort(list, function(a, b) return tostring(a.id) < tostring(b.id) end)
        if not st.logged.count then once("count", n .. " object(s) in the first read") end
    end

    function O.all() return list end

    function O.byUnitName(name)
        if name == nil then return nil end
        for _, en in ipairs(list) do if en.unitName == name then return en end end
        return nil
    end

    function O.reset()
        byId, list = {}, {}
        st.pollAt, st.checkAt, st.allowed, st.why, st.logged = -1e9, -1e9, false, "not checked yet", {}
    end

    return O
end
