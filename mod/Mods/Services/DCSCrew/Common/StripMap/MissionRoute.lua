----------------------------------------------------------------
-- MissionRoute.lua  (DCSCrew v1.20) - the player's route read hook-side
-- For strip maps in ANY aircraft (no DCSCrew profile, or the crew script isn't
-- running, e.g. on someone else's multiplayer server). Builds the same route
-- text the crew scripts send as text key "route" (see StripMap.lua), from the
-- mission table the hook can see:
--   DCS.getCurrentMission()  -> mission.coalition[side].country[i][category].group[j]
--   the player's unit         -> DCS.getPlayerUnit() (mission unitId), else the MP slot
--                                (net.get_player_info(net.get_my_player_id(), "slot")), else
--                                Export.LoGetSelfData().UnitName / GroupName (if export allowed)
--   its group's route.points  -> x, y (= DCS x / z), alt (m), speed (m/s -> kt), name, type
-- Lat/lon of each point: Export.LoCoordsToLatLong(x, z), else the terrain module
-- (terrain.convertMetersToLatLon), else coord.LOtoLL through net.dostring_in("server")
-- when we are the server.
--
-- Text lines: "g,<group>", "t,<theatre>", "c,<category>" (plane / helicopter / ...),
-- "u,<unit name>", "s,mission", "a,0", then "w,<n>,<x>,<z>,<lat>,<lon>,<alt m>,<kt>,<name>".
--
-- Loaded by StripMap.lua (dofile, returns a table). Pure functions with the DCS
-- tables passed in, so the offline tests can give mission stand-ins.
-- ASSUMED (not tested in DCS): what DCS.getCurrentMission() holds on an MP client, what
-- DCS.getPlayerUnit() returns (the mission unitId), the slot id format, and that
-- LoCoordsToLatLong / terrain work in the hook (GUI) state.
----------------------------------------------------------------
local R = {}
R.MAX_WP = 30
R.MS_TO_KT = 1.943844
local CATEGORIES = { "helicopter", "plane", "vehicle", "ship" }
local SIDES = { "blue", "red", "neutrals" }

local function clean(s, n)
    s = tostring(s or ""):gsub("[,\n\r\1]", " "):gsub("^%s+", ""):gsub("%s+$", "")
    if n then s = s:sub(1, n) end
    return s
end

-- the mission part of DCS.getCurrentMission() (the hook gets { mission = {...}, ... })
function R.missionOf(m)
    if type(m) ~= "table" then return nil end
    if type(m.mission) == "table" then return m.mission end
    if type(m.coalition) == "table" then return m end
    return nil
end

-- "DictKey_..." names (older missions) looked up in the dictionary if DCS gives one
local function dictName(m, mis, s)
    if type(s) ~= "string" or not s:match("^DictKey_") then return s end
    for _, d in ipairs({ type(m) == "table" and m.dictionary, mis.dictionary,
                         type(m) == "table" and type(m.l10n) == "table" and type(m.l10n.DEFAULT) == "table" and m.l10n.DEFAULT.dictionary }) do
        if type(d) == "table" and type(d[s]) == "string" then return d[s] end
    end
    return ""
end

-- every group: calls fn(group, category, side, country); stops when fn returns true
function R.eachGroup(mis, fn)
    if type(mis) ~= "table" or type(mis.coalition) ~= "table" then return end
    for _, side in ipairs(SIDES) do
        local c = mis.coalition[side]
        for _, country in ipairs(type(c) == "table" and type(c.country) == "table" and c.country or {}) do
            for _, cat in ipairs(CATEGORIES) do
                local list = type(country[cat]) == "table" and country[cat].group
                for _, g in ipairs(type(list) == "table" and list or {}) do
                    if type(g) == "table" and fn(g, cat, side, country) then return end
                end
            end
        end
    end
end

-- who = { unitId = n, unitName = s, groupName = s } -> unit, group, category
function R.findUnit(mis, who)
    local uid = who.unitId and tonumber(who.unitId)
    local hit, hitG, hitC
    R.eachGroup(mis, function(g, cat)
        for _, u in ipairs(type(g.units) == "table" and g.units or {}) do
            if (uid and tonumber(u.unitId) == uid) or (who.unitName and u.name == who.unitName) then
                hit, hitG, hitC = u, g, cat
                return true
            end
        end
        if who.groupName and g.name == who.groupName and not uid and not who.unitName then
            hit, hitG, hitC = (g.units or {})[1], g, cat
            return true
        end
    end)
    return hit, hitG, hitC
end

-- the slot id of an MP client: "123" or "123_2" (2nd seat of a multicrew aircraft) -> 123.
-- Spectator / dynamic slots ("", "red", "blue", "instructor", "...") -> nil
function R.slotUnitId(slot)
    if type(slot) == "number" then return slot end
    if type(slot) ~= "string" then return nil end
    return tonumber(slot:match("^(%d+)_%d+$") or slot:match("^(%d+)$"))
end

local function pointName(m, mis, pt, i)
    local n = clean(dictName(m, mis, pt.name), 16)
    if n ~= "" then return n end
    local t = tostring(pt.type or ""):lower()
    if t:find("takeoff", 1, true) then
        if pt.linkUnit then
            local ship = R.findUnit(mis, { unitId = pt.linkUnit })
            if ship and ship.name then return clean(ship.name, 16) end
        end
        return "Takeoff"
    end
    if t:find("land", 1, true) then return "Land" end
    return ""
end

-- v1.38 (Toni's MP log, 17 Dec; NOT TESTED IN DCS): a dynamic slot isn't in the mission table, but the
-- route saved in the mission planner ("use on next spawn") is the aircraft's own. Export.LoGetRoute()
-- (Export.lua: { goto_point = ..., route = { { world_point = { x, y = alt, z }, speed_req, ... }, ... } })
-- gives it; returned as a mission-style group { name, route = { points = { x, y = z, alt, speed } } }.
-- ASSUMED: LoGetRoute works in the hook state on a client for helicopters without an FMS (the
-- log tells). nil + why when there's no route.
function R.exportGroup(env, name)
    env = env or _G
    local Ex = rawget(env, "Export")
    if not (Ex and Ex.LoGetRoute) then return nil, "no Export.LoGetRoute" end
    if Ex.LoIsOwnshipExportAllowed then
        local okA, a = pcall(Ex.LoIsOwnshipExportAllowed)
        if okA and a == false then return nil, "own-aircraft export not allowed on this server" end
    end
    local ok, r = pcall(Ex.LoGetRoute)
    if not ok or type(r) ~= "table" then return nil, "Export.LoGetRoute gave nothing" end
    local list = type(r.route) == "table" and r.route or r
    local pts = {}
    for i = 1, #list do
        local p = list[i]
        local w = type(p) == "table" and (p.world_point or p.point or p)
        local x, z = type(w) == "table" and tonumber(w.x), type(w) == "table" and tonumber(w.z)
        if x and z then
            pts[#pts + 1] = { x = x, y = z, alt = tonumber(w.y) or 0, speed = tonumber(p.speed_req) or 0,
                              name = "WP" .. (#pts + 1) }
        end
    end
    if #pts < 2 then return nil, "Export.LoGetRoute: " .. #pts .. " waypoint(s)" end
    return { name = name or "Player", route = { points = pts }, fromExport = true }, nil
end

-- v1.38 d (Toni, 17 Dec; NOT TESTED IN DCS): the F10-map route tool's saved routes,
-- <Saved Games>\Config\RouteToolPresets\<theatre>.lua: presets = { ["<name>"] = { { x, y (= DCS z), alt,
-- ETA, name, type, ... }, ... } } (Toni's Caucasus.lua). A fallback after the aircraft's own route.
-- Which preset: only "New route" (v1.56, below). g.presetWhy says so.
-- Speed from the ETAs (m/s), 0 if none. Returns a group like R.exportGroup, or nil + why.
-- v1.56 (Toni, 30 Dec: "this is getting too complicated. Let's keep it simple. Use the route saved as
-- 'New route' and that's all."): only the preset named "New route" (any case) is used - the route tool's own
-- name for a new route. The other presets are ignored. (The name rules of v1.38 d and the "newest saved" try
-- are gone.)
R.PRESET_NAME = "New route"
function R.presetGroup(env, theatre, prefer, typeName)
    env = env or _G
    local L = rawget(env, "lfs") or rawget(_G, "lfs")
    if not L then local okL, m = pcall(require, "lfs"); L = okL and type(m) == "table" and m or nil end
    if not (L and L.writedir) then return nil, "no lfs.writedir" end
    if not theatre or theatre == "" then return nil, "map name unknown" end
    local path = L.writedir() .. "Config\\RouteToolPresets\\" .. tostring(theatre) .. ".lua"
    local f = io.open(path, "r")
    if not f then return nil, "no route tool presets for " .. tostring(theatre) end
    local src = f:read("*a"); f:close()
    local box = {}
    local chunk, err
    if setfenv then
        chunk, err = loadstring(src, "RouteToolPresets")
        if chunk then setfenv(chunk, box) end
    else
        chunk, err = load(src, "RouteToolPresets", "t", box)
    end
    if not chunk then return nil, "route tool presets unreadable: " .. tostring(err) end
    local ok, e2 = pcall(chunk)
    if not ok then return nil, "route tool presets unreadable: " .. tostring(e2) end
    local presets = type(box.presets) == "table" and box.presets or {}
    local names = {}
    for n, v in pairs(presets) do
        if type(v) == "table" then names[#names + 1] = tostring(n) end
    end
    if #names == 0 then return nil, "no saved route in the route tool presets for " .. tostring(theatre) end
    table.sort(names)
    local pick, how
    for _, n in ipairs(names) do
        if not pick and n:lower() == R.PRESET_NAME:lower() then pick, how = n, "the route saved as \"New route\"" end
    end
    if not pick then
        return nil, "no route saved as \"" .. R.PRESET_NAME .. "\" in the route tool presets for " .. tostring(theatre)
            .. " (" .. #names .. " other(s))"
    end
    local list, pts = presets[pick], {}
    for i = 1, #list do
        local p = list[i]
        local x, y = type(p) == "table" and tonumber(p.x), type(p) == "table" and tonumber(p.y)
        if x and y then
            local nm = clean(p.name)
            pts[#pts + 1] = { x = x, y = y, alt = tonumber(p.alt) or 0, speed = 0, eta = tonumber(p.ETA),
                              name = nm ~= "" and nm or ("WP" .. (#pts + 1)) }
        end
    end
    for i = 1, #pts - 1 do
        local a, b = pts[i], pts[i + 1]
        if a.eta and b.eta and b.eta > a.eta then
            local v = math.sqrt((b.x - a.x) ^ 2 + (b.y - a.y) ^ 2) / (b.eta - a.eta)
            if v > 0 and v < 200 then a.speed = v; if i == #pts - 1 then b.speed = v end end
        end
    end
    if #pts < 2 then return nil, "route tool preset \"" .. pick .. "\": " .. #pts .. " waypoint(s)" end
    return { name = "route tool: " .. pick, route = { points = pts }, fromPreset = pick, presetCount = #names,
             presetWhy = how }, nil
end

-- route text for the player's group, or nil + the reason (shown in the map window)
--   m        DCS.getCurrentMission()
--   who      { unitId, unitName, groupName } (see whoAmI)
--   toLatLon function(x, z) -> lat, lon (or nil)
--   fallback (v1.38) function() -> group or nil, why: the route when the unit isn't in the mission (R.exportGroup)
function R.routeText(m, who, toLatLon, fallback)
    local mis = R.missionOf(m)
    if not mis then return nil, "The mission isn't readable here (DCS.getCurrentMission gave nothing)" end
    if not (who and (who.unitId or who.unitName or who.groupName)) then
        return nil, "No player unit (spectator, or not in an aircraft yet)"
    end
    local u, g, cat = R.findUnit(mis, who)
    local src = "mission"
    if not g then
        -- v1.38: dynamic slot - the aircraft's own route (mission planner), if Export gives it
        local eg, ewhy = nil, "no fallback"
        if fallback then eg, ewhy = fallback(mis) end
        if not eg then
            return nil, "Your unit isn't in the mission file (dynamic slot or spawned by a script?) and the aircraft " ..
                "gives no route (" .. tostring(ewhy) .. ") - no route"
        end
        g, src, cat = eg, eg.fromPreset and "preset" or "aircraft", who.category or "helicopter"
    end
    local pts = type(g.route) == "table" and type(g.route.points) == "table" and g.route.points or {}
    -- v1.57 (Toni, 30 Dec: "if there is a route for that unit in the mission, use that first. If not, then use
    -- 'New route'"): a group in the mission without a route (fewer than 2 waypoints) also takes the fallback
    if #pts < 2 and src == "mission" and fallback then
        local eg, ewhy = fallback(mis)
        if eg then
            g, src = eg, eg.fromPreset and "preset" or "aircraft"
            pts = type(g.route) == "table" and type(g.route.points) == "table" and g.route.points or {}
        else
            return nil, "Your group " .. clean(g.name) .. " has no route in the mission (fewer than 2 waypoints), and no " ..
                "saved route either (" .. tostring(ewhy) .. ")"
        end
    end
    if #pts < 2 then
        return nil, "Your group " .. clean(g.name) .. " has no route in the mission (fewer than 2 waypoints)"
    end
    local lines = { "g," .. clean(g.name), "s,mission" }   -- v1.38: also for the aircraft's route (same handling)
    if mis.theatre then lines[#lines + 1] = "t," .. clean(mis.theatre) end
    lines[#lines + 1] = "c," .. tostring(cat)
    if u and u.name then lines[#lines + 1] = "u," .. clean(u.name) end
    if g.lateActivation then lines[#lines + 1] = "l,1" end
    for i, pt in ipairs(pts) do
        if i > R.MAX_WP then break end
        local x, z = tonumber(pt.x), tonumber(pt.y)
        if not (x and z) then return nil, "Waypoint " .. i .. " of " .. clean(g.name) .. " has no position" end
        local lat, lon = toLatLon(x, z)
        if not (lat and lon) then
            return nil, "Can't convert the map position to lat/lon here (no Export / terrain / server coord)"
        end
        lines[#lines + 1] = string.format("w,%d,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s", i, x, z, lat, lon,
            tonumber(pt.alt) or 0, (tonumber(pt.speed) or 0) * R.MS_TO_KT, pointName(m, mis, pt, i))
    end
    lines[#lines + 1] = "a,0"
    return table.concat(lines, "\n"), nil, { group = g, unit = u, category = cat, source = src }
end

------------------------------------------------------------
-- DCS glue (globals of the hook state); each piece pcall'd
------------------------------------------------------------
-- { unitId, unitName, groupName, how } of the player
function R.whoAmI(env)
    env = env or _G
    local DCSt, netT, Ex = rawget(env, "DCS"), rawget(env, "net"), rawget(env, "Export")
    local who = {}
    if DCSt and DCSt.getPlayerUnit then
        local ok, id = pcall(DCSt.getPlayerUnit)
        if ok and tonumber(id) then who.unitId, who.how = tonumber(id), "DCS.getPlayerUnit" end
    end
    if not who.unitId and netT and netT.get_player_info and netT.get_my_player_id then
        local ok, slot = pcall(function() return netT.get_player_info(netT.get_my_player_id(), "slot") end)
        local id = ok and R.slotUnitId(slot)
        if id then who.unitId, who.how = id, "MP slot " .. tostring(slot) end
    end
    if not who.unitId and Ex and Ex.LoGetSelfData then
        local allowed = true
        if Ex.LoIsOwnshipExportAllowed then
            local okA, a = pcall(Ex.LoIsOwnshipExportAllowed); allowed = okA and a ~= false
        end
        if allowed then
            local ok, d = pcall(Ex.LoGetSelfData)
            if ok and type(d) == "table" and (type(d.UnitName) == "string" or type(d.GroupName) == "string") then
                who.unitName = d.UnitName ~= "" and d.UnitName or nil
                who.groupName = d.GroupName ~= "" and d.GroupName or nil
                who.how = "Export.LoGetSelfData"
            end
        end
    end
    return who
end

local function okLL(lat, lon)
    lat, lon = tonumber(lat), tonumber(lon)
    if not (lat and lon) or math.abs(lat) > 90 or math.abs(lon) > 180 or (lat == 0 and lon == 0) then return nil end
    return lat, lon
end

-- function(x, z) -> lat, lon; inServer = the core's net.dostring_in("server") wrapper (or nil)
function R.converter(env, inServer, log)
    env = env or _G
    local Ex = rawget(env, "Export")
    local terrain
    local ways = {
        { "Export.LoCoordsToLatLong", function(x, z)
            if not (Ex and Ex.LoCoordsToLatLong) then return nil end
            local t = Ex.LoCoordsToLatLong(x, z)
            if type(t) == "table" then return okLL(t.latitude or t.lat, t.longitude or t.lon) end
        end },
        { "terrain.convertMetersToLatLon", function(x, z)
            if terrain == nil then
                local ok, T = pcall(require, "terrain")
                terrain = (ok and type(T) == "table" and T.convertMetersToLatLon) and T or false
            end
            if not terrain then return nil end
            return okLL(terrain.convertMetersToLatLon(x, z))
        end },
        { "coord.LOtoLL (server)", function(x, z)
            if not inServer then return nil end
            local r = inServer(string.format("local a, b = coord.LOtoLL({x = %.1f, y = 0, z = %.1f}) return string.format('%%.7f,%%.7f', a, b)", x, z))
            local a, b = tostring(r or ""):match("^(%-?[%d%.]+),(%-?[%d%.]+)$")
            return okLL(a, b)
        end },
    }
    local chosen
    return function(x, z)
        if chosen then
            local ok, a, b = pcall(chosen[2], x, z)
            if ok and a then return a, b end
        end
        for _, w in ipairs(ways) do
            local ok, a, b = pcall(w[2], x, z)
            if ok and a then
                if chosen ~= w and log then log("strip map: lat/lon from " .. w[1]) end
                chosen = w
                return a, b
            end
        end
        return nil
    end
end

return R
