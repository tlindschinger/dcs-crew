----------------------------------------------------------------
-- Common\Client\ClientWorld.lua  v1.00 (DCSCrew v1.23)
-- The crew scripts' world on a multiplayer CLIENT (someone else's server).
-- A client has no mission scripting environment, so the unmodified crew script
-- (Navigator, UH-1H / Mi-8 / OH-6A copilots) runs here, in a sandbox table in
-- the Hooks state (setfenv), with stand-ins for the mission API it uses:
--   own unit   Export.LoGetSelfData / LoGetVectorVelocity / LoGetAltitudeAboveGroundLevel /
--              LoGetEngineInfo / LoGetPayloadInfo; unit, group and side from the mission table
--   timer      DCS.getModelTime(), functions run from the hook frame (W.frame)
--   land       Terrain.GetHeight; line of sight and getIP marched over the terrain heights
--   coord      terrain.convertMetersToLatLon / convertLatLonToMeters, else the Export calls
--   airbases   Terrain.GetTerrainConfig('Airdromes'); FARPs and parked ships from the mission
--   atmosphere wind at the aircraft from Export, else the mission's wind layers;
--              temperature / pressure: mission sea-level values and the standard lapse rate
--   flags      in memory, shared with the hook (the core's flag polls run in here too)
--   text       ctx.showText (the client message box), sounds ctx.playSound (hook voice queue)
--   mist       the few calls the crew scripts make (DBs.humansByName, getGroupRoute)
-- Not reproduced on a client (no data reaches it), each logged once when used:
--   F10 map marks (TGT / LZ / DF marks), F10 menus (the crew window has the menu), radio
--   transmitters (DF beacons), flares / smoke, damage (getLife = 1), spawning (mist.dynAdd),
--   mission events (no S_EVENT_* is raised, except the v1.24 missile stand-in below).
-- v1.24, only while the server allows object export (Export.LoIsObjectExportAllowed(),
-- ClientObjects.lua reads Export.LoGetWorldObjects()); otherwise as v1.23 (logged why):
--   other aircraft and ground units: coalition.getGroups / Unit.getByName (threat calls);
--   missiles in flight: a stand-in S_EVENT_SHOT (weapon:getTarget() = us) when an enemy
--   missile closes on us -> "Taking fire"; gunfire / AAA is not seen (no shot events);
--   moving ships: listed as airbases, live position, heading from the object, speed from
--   two samples (moving-deck vectors).
-- v1.24: airfield starting sides from the mission file (the .miz "warehouses" entry);
--   captures during the mission are not seen on a client.
-- v1.24: DCSCREW_CLIENT_BOMB_PANEL() in the world (ctx.bombPanel): the Navigator's bomb-panel
--   request, run by MosquitoAuto from the hook (no flag 7701 on a client).
-- Not tested in DCS (offline: test\common\client_sandbox_test.py).
--
-- make(ctx) -> W
--   ctx: log(msg), Export() -> the Export table, modelTime(), showText(text, sec, clear),
--        playSound(file), myPlayerId(), isBorn() (optional),
--        objects (optional, v1.24: ClientObjects.lua), bombPanel() (optional, v1.24)
--   W.start() -> true | false, why     build a fresh world (own unit, sites, flags)
--   W.stop(why)                        forget it (timers, handlers, flags)
--   W.up() -> bool
--   W.run(code) -> string              like net.dostring_in: first result as a string ("" for none)
--   W.dostringIn(state, code) -> res, success   net.dostring_in stand-in ("server" / "mission")
--   W.dofile(path)                     a file run in the world (the crew script, MIST is not needed)
--   W.frame()                          scheduled functions that are due
--   W.env, W.flags                     (tests)
--   W.notes()                          list of what can't be reproduced (crew-window note)
--   W.deliver(events) -> n            Middle Way r2: mission-bridge events to the crew's handlers
--   W.objectsOn() -> bool, why         Middle Way r1: object export allowed now (the Sandbox note)
----------------------------------------------------------------
local SIDES = { red = 1, blue = 2, neutrals = 0, neutral = 0 }
local LAPSE = 0.0065                 -- K per m (ISA)
local BARO_EXP = 5.25588             -- g / (R * L)
local MMHG_TO_PA = 133.322
local NEAR_M = 3000                  -- the Export wind is used this close to the aircraft
local HELI_TYPES = { ["UH-1H"] = true, ["Mi-8MT"] = true, ["OH-6A"] = true, ["Mi-24P"] = true, ["Ka-50"] = true,
                     ["Ka-50_3"] = true, ["SA342M"] = true, ["SA342L"] = true, ["SA342Mistral"] = true, ["SA342Minigun"] = true, ["AH-64D_BLK_II"] = true,
                     ["OH58D"] = true, ["CH-47Fbl1"] = true }
-- ships that are airbases in DCS (deck / helipad). ASSUMED: type-name fragments (lower case)
local DECK_SHIPS = { "cvn", "stennis", "forrestal", "kuznecow", "kuznetsov", "lha", "tarawa", "hermes", "invincible",
                     "essex", "vinson", "truman", "lincoln", "washington", "nimitz", "america", "perry", "ticonderog" }
local FARP_TYPES = { farp = true, single_helipad = true, ["invisible farp"] = true, farp_single_01 = true,
                     farp_t = true, ["helipad"] = true }

-- Middle Way (16 Dec 2026): no F10 menu and no damage report in any mode any more, so not listed.
-- bridge = true: back with the single-player mission bridge (any sandbox run - v1.36 also the
-- sandbox-first Gazelle - SP / host)
local NOTES = {
    { bridge = true, text = "F10 map marks (TGT / LZ / DF) can't be read" },
    { bridge = true, text = "no DF beacons (no radio transmitters)" },
}
-- v1.24: missile stand-in event
local MISSILE_RANGE = 20000          -- m, a missile closer than this is looked at
local MISSILE_MISS = 500             -- m, predicted closest approach for "at us"
local MISSILE_CLOSE = 50             -- m/s, closing at least this fast
local MISSILE_TCA = 60               -- s, closest approach within this

local function copy(t)
    if type(t) ~= "table" then return t end
    local c = {}
    for k, v in pairs(t) do c[k] = copy(v) end
    return c
end

return function(ctx)
    local W = {}
    local S                       -- the current world, nil when down
    local O = ctx.objects         -- v1.24: ClientObjects.lua (or nil)
    local function objectsOn()
        if not O then return false, "no object reader" end
        return O.allowed()
    end
    local said = {}               -- "not on a client" lines logged once per world

    local function log(m) if ctx.log then pcall(ctx.log, "client: " .. tostring(m)) end end
    local function once(key, m)
        if said[key] then return end
        said[key] = true
        log(m)
    end
    local function E()
        local ok, e = pcall(ctx.Export)
        return ok and e or nil
    end
    -- an Export call, nil when missing / blocked / failing
    local function X(name, ...)
        local e = E()
        local f = e and e[name]
        if type(f) ~= "function" then return nil end
        local ok, r = pcall(f, ...)
        if ok then return r end
        return nil
    end
    local function mtime()
        local ok, t = pcall(ctx.modelTime)
        return ok and tonumber(t) or 0
    end
    -- v1.38: the aircraft's route (mission planner, dynamic slot) as mission route points
    -- { x, y = z, alt, speed }, or nil. Export.LoGetRoute: { route = { { world_point = { x, y, z }, speed_req } } }.
    -- Logged once per world (how many points, or why none).
    local exportRouteLogged = false
    local presetLogged = false          -- v1.38 d
    local function exportRoutePoints()
        if X("LoIsOwnshipExportAllowed") == false then
            if not exportRouteLogged then exportRouteLogged = true; log("dynamic slot: own-aircraft export not allowed - no route") end
            return nil
        end
        local r = X("LoGetRoute")
        local list = type(r) == "table" and (type(r.route) == "table" and r.route or r) or {}
        local pts = {}
        for i = 1, #list do
            local p = list[i]
            local w = type(p) == "table" and (p.world_point or p.point or p)
            local x, z = type(w) == "table" and tonumber(w.x), type(w) == "table" and tonumber(w.z)
            if x and z then
                pts[#pts + 1] = { x = x, y = z, alt = tonumber(w.y) or 0, alt_type = "BARO",
                                  speed = tonumber(p.speed_req) or 0, type = "Turning Point", action = "Turning Point" }
            end
        end
        if not exportRouteLogged then
            exportRouteLogged = true
            log("dynamic slot: route from the aircraft (Export.LoGetRoute): " .. #pts .. " waypoint(s)" ..
                (#pts < 2 and " - no route" or ""))
        end
        if #pts < 2 then return nil end
        return pts
    end
    local function mission()
        local ok, m = pcall(DCS.getCurrentMission)
        return ok and type(m) == "table" and m or nil
    end
    local function terrain()
        local T = rawget(_G, "Terrain")
        if type(T) ~= "table" then
            local ok, t = pcall(require, "terrain")
            T = ok and type(t) == "table" and t or nil
        end
        return T
    end
    local function groundHeight(x, z)
        local T = terrain()
        if T and T.GetHeight then
            local ok, h = pcall(T.GetHeight, x, z)              -- ASSUMED: GetHeight(x, z) (Edward's client nav uses it)
            if ok and tonumber(h) then return tonumber(h) end
        end
        return 0
    end

    ------------------------------------------------------------
    -- coordinates
    ------------------------------------------------------------
    local function toLL(x, z)
        local T = terrain()
        if T and T.convertMetersToLatLon then                     -- as Common\StripMap\MissionRoute.lua
            local ok, lat, lon = pcall(T.convertMetersToLatLon, x, z)
            if ok and tonumber(lat) and tonumber(lon) then return lat, lon end
        end
        local g = X("LoCoordinatesToGeoCoordinates", x, z)
        if type(g) == "table" and g.latitude then return g.latitude, g.longitude end
        return 0, 0
    end
    local function toLO(lat, lon)
        local T = terrain()
        if T and T.convertLatLonToMeters then                     -- ASSUMED: returns x, z
            local ok, x, z = pcall(T.convertLatLonToMeters, lat, lon)
            if ok and tonumber(x) and tonumber(z) then return x, z end
        end
        local p = X("LoGeoCoordinatesToLoCoordinates", lon, lat)  -- ASSUMED: (longitude, latitude) -> { x, z }
        if type(p) == "table" and p.x then return p.x, p.z or p.y end
        return 0, 0
    end

    ------------------------------------------------------------
    -- the own unit, from Export (one read per model-time step)
    ------------------------------------------------------------
    local cache = { t = -1 }
    local function sd()
        local t = mtime()
        if cache.t ~= t then
            cache.t, cache.d, cache.v = t, X("LoGetSelfData"), nil
        end
        return cache.d
    end
    local function vel()
        sd()
        if not cache.v then
            local v = X("LoGetVectorVelocity")
            cache.v = (type(v) == "table" and v.x) and { x = v.x, y = v.y or 0, z = v.z or 0 } or { x = 0, y = 0, z = 0 }
        end
        return cache.v
    end
    local function point()
        local d = sd()
        local p = d and d.Position
        if type(p) ~= "table" then return nil end
        return { x = p.x, y = p.y, z = p.z }
    end
    local function attitude()
        local d = sd() or {}
        local h, p, b = tonumber(d.Heading) or 0, tonumber(d.Pitch) or 0, tonumber(d.Bank) or 0
        local ch, sh, cp, sp, cb, sb = math.cos(h), math.sin(h), math.cos(p), math.sin(p), math.cos(b), math.sin(b)
        local f = { x = cp * ch, y = sp, z = cp * sh }
        local r0 = { x = -sh, y = 0, z = ch }
        local u0 = { x = -sp * ch, y = cp, z = -sp * sh }
        local r = { x = r0.x * cb - u0.x * sb, y = r0.y * cb - u0.y * sb, z = r0.z * cb - u0.z * sb }
        local u = { x = u0.x * cb + r0.x * sb, y = u0.y * cb + r0.y * sb, z = u0.z * cb + r0.z * sb }
        return { p = point() or { x = 0, y = 0, z = 0 }, x = f, y = u, z = r }
    end
    -- ASSUMED: no weight-on-wheels reaches a client; "on the ground" = height above ground no more
    -- than 0.6 m over the lowest one seen while standing still (or 2.5 m before one is seen) and
    -- hardly any climb or sink
    local function inAir()
        local agl = tonumber(X("LoGetAltitudeAboveGroundLevel"))
        if not agl then return true end
        local v = vel()
        local spd = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
        if spd < 0.3 and agl < 6 and (S.groundRef == nil or agl < S.groundRef) then S.groundRef = agl end
        local ref = S.groundRef and (S.groundRef + 0.6) or 2.5
        return not (agl <= ref and math.abs(v.y) < 1.0)
    end
    local function maxFuelKg()
        if S.maxFuel ~= nil then return S.maxFuel or nil end
        local v
        pcall(function() v = tonumber(DCS.getUnitTypeAttribute(S.me.type, "MaxFuelWeight")) end)   -- ASSUMED hook API
        if not v or v <= 0 then
            local pl = S.me.unit and S.me.unit.payload
            v = pl and tonumber(pl.fuel) or nil          -- the fuel loaded at the start (a full tank assumed)
            if v then once("fuelmax", "max fuel unknown - the fuel loaded at the start (" .. v .. " kg) is taken as full") end
        end
        S.maxFuel = (v and v > 0) and v or false
        return S.maxFuel or nil
    end
    local function fuelFraction()
        local e = X("LoGetEngineInfo")
        local kg = type(e) == "table" and tonumber(e.fuel_internal)
        if not kg then once("fuel", "no fuel data (LoGetEngineInfo) - fuel reads full"); return 1 end
        local max = maxFuelKg()
        if kg <= 1.0001 and (not max or max > 50) then return kg end   -- ASSUMED: a fraction when <= 1
        if not max then return 1 end
        return math.max(0, math.min(1, kg / max))               -- ASSUMED: fuel_internal in kg
    end
    -- ASSUMED: LoGetPayloadInfo().Stations[i] = { CLSID, count, weapon = { level1..level4 } };
    -- wsType level2 5 = bomb. Names are the stores' CLSIDs, not the mission typeName.
    local function ammo()
        local pl = X("LoGetPayloadInfo")
        local out, by = {}, {}
        for _, st in ipairs(type(pl) == "table" and type(pl.Stations) == "table" and pl.Stations or {}) do
            local n = tonumber(st.count) or 0
            if n > 0 and type(st.CLSID) == "string" then
                local key = st.CLSID
                if not by[key] then
                    local lv2 = type(st.weapon) == "table" and tonumber(st.weapon.level2)
                    local cat = (lv2 == 5) and 3 or (lv2 == 4 and 1) or 0
                    by[key] = { count = 0, desc = { typeName = key:gsub("[{}]", ""), displayName = key:gsub("[{}]", ""),
                                                    category = cat } }
                    out[#out + 1] = by[key]
                end
                by[key].count = by[key].count + n
            end
        end
        return out
    end

    ------------------------------------------------------------
    -- mission table: the own unit / group / side
    ------------------------------------------------------------
    local function findUnit(m, unitId)
        local mm = m and m.mission
        for sideName, side in pairs(type(mm) == "table" and type(mm.coalition) == "table" and mm.coalition or {}) do
            for _, c in ipairs(type(side) == "table" and side.country or {}) do
                for _, cat in ipairs({ "plane", "helicopter" }) do
                    for _, g in ipairs(type(c[cat]) == "table" and c[cat].group or {}) do
                        for _, u in ipairs(g.units or {}) do
                            if tonumber(u.unitId) == unitId then
                                return { unit = u, group = g, coa = SIDES[tostring(sideName):lower()] or 0,
                                         country = tonumber(c.id) or 0, heli = (cat == "helicopter") }
                            end
                        end
                    end
                end
            end
        end
        return nil
    end

    local function playerUnitId()
        local ok, u = pcall(function() return DCS.getPlayerUnit() end)
        local id = ok and tonumber(tostring(u or ""):match("^(%d+)"))
        if id then return id end
        ok, u = pcall(function() return net.get_player_info(ctx.myPlayerId(), "slot") end)
        return ok and tonumber(tostring(u or ""):match("^(%d+)")) or nil
    end

    local function playerName()
        local ok, n = pcall(function() return net.get_player_info(ctx.myPlayerId(), "name") end)
        return (ok and type(n) == "string" and n ~= "") and n or "Player"
    end

    ------------------------------------------------------------
    -- objects: unit, group, controller, airbase
    ------------------------------------------------------------
    local function noop() end
    local CONTROLLER = { setCommand = noop, setTask = noop, pushTask = noop, popTask = noop, resetTask = noop,
                         setOption = noop, setOnOff = noop, hasTask = function() return false end,
                         getDetectedTargets = function() return {} end }
    local function controller() return setmetatable({}, { __index = CONTROLLER }) end

    local function makeOwn()
        local me = S.me
        local U, G = {}, {}
        local UM, GM = { __index = {} }, { __index = {} }
        local u, g = UM.__index, GM.__index
        u.isExist = function() return sd() ~= nil end
        u.isActive = function() return true end
        u.getName = function() return me.name end
        u.getTypeName = function() return me.type end
        u.getPlayerName = function() return playerName() end
        u.getID = function() return me.unitId end
        u.getObjectID = function() return me.unitId end
        u.getCoalition = function() return me.coa end
        u.getCountry = function() return me.country end
        u.getCategory = function() return 1 end                -- Object.Category.UNIT
        u.getGroup = function() return G end
        u.getController = function() return controller() end
        u.getPoint = function() return point() end
        u.getPosition = function() return attitude() end
        u.getVelocity = function() return vel() end
        u.inAir = function() return inAir() end
        u.getFuel = function() return fuelFraction() end
        u.getLife = function() once("life", "no damage data on a client - life reads 1"); return 1 end
        u.getLife0 = function() return 1 end
        u.getAmmo = function() return ammo() end
        u.getNumber = function() return 1 end
        u.getCallsign = function() return me.name end
        u.hasSensors = function() return false end
        u.getSensors = function() return {} end
        u.getRadar = function() return false end
        u.getDesc = function()
            return { typeName = me.type, displayName = me.type, category = me.heli and 1 or 0,
                     fuelMassMax = maxFuelKg(), life = 1, attributes = {} }
        end
        setmetatable(U, UM)
        g.isExist = function() return sd() ~= nil end
        g.getName = function() return me.groupName end
        g.getID = function() return me.groupId end
        g.getCoalition = function() return me.coa end
        g.getCategory = function() return me.heli and 1 or 0 end
        g.getUnits = function() return { U } end
        g.getUnit = function(_, i) if i == 1 then return U end return nil end
        g.getSize = function() return 1 end
        g.getInitialSize = function() return 1 end
        g.getController = function() return controller() end
        setmetatable(G, GM)
        S.U, S.G = U, G
    end

    -- runways of one terrain airdrome. ASSUMED: Terrain.getRunwayList(roadnet) (or the config's
    -- runways table) gives { course, length, position } like Airbase:getRunways, or the two
    -- ends (edge1x/y, edge2x/y); the first entry's keys are logged once.
    local function runwaysOf(a)
        local T, raw = terrain(), nil
        if T and T.getRunwayList and a.roadnet then
            local ok, r = pcall(T.getRunwayList, a.roadnet)
            if ok and type(r) == "table" then raw = r end
        end
        if not raw and type(a.runways) == "table" then raw = a.runways end
        local out = {}
        for _, r in pairs(raw or {}) do
            if type(r) == "table" then
                if not said.rwkeys then
                    local keys = {}
                    for k in pairs(r) do keys[#keys + 1] = tostring(k) end
                    table.sort(keys)
                    once("rwkeys", "terrain runway entry keys: " .. table.concat(keys, ","))
                end
                local p = r.position or r.pos
                if r.course and type(p) == "table" then
                    out[#out + 1] = { course = r.course, length = tonumber(r.length) or 0, width = tonumber(r.width) or 0,
                                      Name = r.Name or r.name, position = { x = p.x, y = p.y or 0, z = p.z or p.y } }
                else
                    local x1, z1 = tonumber(r.edge1x or r.x1), tonumber(r.edge1y or r.z1)
                    local x2, z2 = tonumber(r.edge2x or r.x2), tonumber(r.edge2y or r.z2)
                    if x1 and z1 and x2 and z2 then
                        local hd = math.atan2(z2 - z1, x2 - x1)
                        local mx, mz = (x1 + x2) / 2, (z1 + z2) / 2
                        out[#out + 1] = { course = -hd, length = math.sqrt((x2 - x1) ^ 2 + (z2 - z1) ^ 2),
                                          width = tonumber(r.width) or 0, Name = r.Name or r.name,
                                          position = { x = mx, y = groundHeight(mx, mz), z = mz } }
                    end
                end
            end
        end
        return out
    end

    -- v1.24: a moving ship's live data (the world object with the mission unit name);
    -- ASSUMED: the object's UnitName is the mission unit name. Not seen yet: the mission start point.
    local function live(s)
        if not s.live then return end
        local en = O and O.byUnitName(s.name)
        if not en then
            once("unseen" .. s.name, "moving ship " .. s.name .. " not in the world objects yet - mission start point used")
            return
        end
        s.x, s.y, s.z, s.hdg = en.p.x, en.p.y or 0, en.p.z, en.hdg
        s.vel = en.vel
    end

    local function makeSite(s)
        local B = {}
        local b = {}
        b.isExist = function() return true end
        b.getName = function() return s.name end
        b.getCallsign = function() return s.name end
        b.getID = function() return s.id end
        b.getCoalition = function() return s.coa end
        b.getCountry = function() return 0 end
        b.getCategory = function() return 4 end                -- Object.Category.BASE
        b.getTypeName = function() return s.type end
        b.getLife = function() return 1 end
        b.getPoint = function() live(s); return { x = s.x, y = s.y, z = s.z } end
        b.getPosition = function()
            live(s)
            local h = s.hdg or 0
            return { p = { x = s.x, y = s.y, z = s.z }, x = { x = math.cos(h), y = 0, z = math.sin(h) },
                     y = { x = 0, y = 1, z = 0 }, z = { x = -math.sin(h), y = 0, z = math.cos(h) } }
        end
        b.getVelocity = function()
            live(s)
            local v = s.vel
            return v and { x = v.x, y = 0, z = v.z } or { x = 0, y = 0, z = 0 }
        end
        b.getDesc = function() return { category = s.cat, typeName = s.type, displayName = s.name, life = 1 } end
        b.getRunways = function()
            if s.cat ~= 0 then return {} end
            if not s.runways then s.runways = runwaysOf(s.cfg or {}) end
            return copy(s.runways)
        end
        b.getUnit = function() return nil end
        b.getWorldID = function() return s.id end
        b.getController = function() return controller() end
        return setmetatable(B, { __index = b })
    end

    -- ASSUMED: DCS.getCurrentMission() has the .miz "warehouses" table on a client
    -- (airports[id].coalition = "RED" / "BLUE" / "NEUTRAL"); without it every field is
    -- given the player's side, so the copilot still has a divert list (logged).
    -- v1.24: else the "warehouses" entry of the mission file (DCS.getMissionFilename(), read with
    -- the hook's minizip as Edward's EdwardNavPoints.lua does). ASSUMED: on a client the file
    -- name is the downloaded mission and minizip loads in the hook state. Starting sides only:
    -- captures during the mission are not seen on a client.
    local mizCache = {}
    local function mizWarehouses()
        local okP, path = pcall(function() return DCS.getMissionFilename() end)
        if not okP or type(path) ~= "string" or path == "" then return nil, "no mission file name" end
        if mizCache.path == path then return mizCache.t, mizCache.why end
        mizCache.path, mizCache.t, mizCache.why = path, nil, nil
        local okZ, mz = pcall(require, "minizip")
        if not okZ or type(mz) ~= "table" or type(mz.unzOpen) ~= "function" then
            mizCache.why = "no minizip in the hook"
            return nil, mizCache.why
        end
        local okO, zip = pcall(mz.unzOpen, path, "rb")
        if not okO or not zip then mizCache.why = "can't open " .. path; return nil, mizCache.why end
        local text
        pcall(function()
            zip:unzGoToFirstFile()
            while true do
                local name = tostring(zip:unzGetCurrentFileName() or "")
                if name == "warehouses" then text = zip:unzReadAllCurrentFile(false); break end
                if not zip:unzGoToNextFile() then break end
            end
        end)
        pcall(function() zip:unzClose() end)
        if type(text) ~= "string" then mizCache.why = "no warehouses entry in the mission file"; return nil, mizCache.why end
        local f = loadstring(text, "=warehouses")
        local env = {}
        if f then setfenv(f, env) end
        if not (f and pcall(f) and type(env.warehouses) == "table") then
            mizCache.why = "warehouses entry doesn't load"
            return nil, mizCache.why
        end
        mizCache.t = env.warehouses
        return mizCache.t
    end

    local function airfieldSides(m)
        local wh = m and (m.warehouses or (m.mission and m.mission.warehouses))
        local src = "mission table"
        if type(wh) ~= "table" then
            local why
            wh, why = mizWarehouses()
            src = "mission file"
            if not wh then once("mizsides", "airfield sides: not in the mission file (" .. tostring(why) .. ")") end
        end
        local ap = type(wh) == "table" and (wh.airports or (wh.warehouses and wh.warehouses.airports))
        if type(ap) ~= "table" then return nil end
        local t = {}
        for id, a in pairs(ap) do
            if type(a) == "table" and type(a.coalition) == "string" and tonumber(id) then
                t[tonumber(id)] = SIDES[a.coalition:lower()] or 0
            end
        end
        once("sidesrc", "airfield starting sides from the " .. src .. " (captures during the mission are not seen on a client)")
        return t
    end

    local function isDeckShip(tn)
        tn = tostring(tn or ""):lower()
        for _, k in ipairs(DECK_SHIPS) do if tn:find(k, 1, true) then return true end end
        return false
    end
    local function groupMoves(g)
        local pts = g.route and g.route.points
        if type(pts) ~= "table" or #pts <= 1 then return false end
        for _, p in ipairs(pts) do if (tonumber(p.speed) or 0) > 0.1 then return true end end
        return false
    end

    local function buildSites()
        local list, byName = {}, {}
        local m = mission()
        local sides = airfieldSides(m)
        if not sides then once("sides", "airfield sides unknown on this client - every field is listed as ours") end
        local T = terrain()
        local okA, ads = false, nil
        if T and T.GetTerrainConfig then okA, ads = pcall(T.GetTerrainConfig, "Airdromes") end
        local ids = {}
        for id in pairs(okA and type(ads) == "table" and ads or {}) do if tonumber(id) then ids[#ids + 1] = id end end
        table.sort(ids, function(a, b) return tonumber(a) < tonumber(b) end)
        for _, id in ipairs(ids) do
            local a = ads[id]
            local rp = type(a) == "table" and a.reference_point
            if rp and tonumber(rp.x) and tonumber(rp.y) and a.abandoned ~= true then
                local x, z = tonumber(rp.x), tonumber(rp.y)
                local name = tostring(a.display_name or a.names and a.names.en or a.id or id)
                list[#list + 1] = { id = tonumber(id), name = name, cat = 0, type = "Airdrome", x = x, z = z,
                                    y = groundHeight(x, z), coa = sides and (sides[tonumber(id)] or 0) or S.me.coa, cfg = a }
            end
        end
        if #list == 0 then once("noairdromes", "Terrain.GetTerrainConfig('Airdromes') gave no airfields") end
        -- FARPs (static) and ships that don't move, from the mission
        local mm = m and m.mission
        local moving = {}
        for sideName, side in pairs(type(mm) == "table" and type(mm.coalition) == "table" and mm.coalition or {}) do
            local coa = SIDES[tostring(sideName):lower()] or 0
            for _, c in ipairs(type(side) == "table" and side.country or {}) do
                for _, g in ipairs(type(c.static) == "table" and c.static.group or {}) do
                    for _, u in ipairs(g.units or {}) do
                        local tn = tostring(u.type or ""):lower()
                        if (u.category == "Heliports" or FARP_TYPES[tn]) and tonumber(u.x) and tonumber(u.y) then
                            list[#list + 1] = { id = tonumber(u.unitId) or 0, name = tostring(u.name or tn), cat = 1,
                                                type = tostring(u.type), x = u.x, z = u.y, y = groundHeight(u.x, u.y),
                                                coa = coa, hdg = tonumber(u.heading) or 0 }
                        end
                    end
                end
                for _, g in ipairs(type(c.ship) == "table" and c.ship.group or {}) do
                    for _, u in ipairs(g.units or {}) do
                        if isDeckShip(u.type) and tonumber(u.x) and tonumber(u.y) then
                            if groupMoves(g) and not objectsOn() then moving[#moving + 1] = tostring(u.name)
                            elseif groupMoves(g) then          -- v1.24: live from the world objects
                                list[#list + 1] = { id = tonumber(u.unitId) or 0, name = tostring(u.name), cat = 2,
                                                    type = tostring(u.type), x = u.x, z = u.y, y = 0, coa = coa,
                                                    hdg = tonumber(u.heading) or 0, live = true }
                                once("live" .. tostring(u.name), "moving ship " .. tostring(u.name) ..
                                    " listed - position, heading and speed from object export")
                            else
                                list[#list + 1] = { id = tonumber(u.unitId) or 0, name = tostring(u.name), cat = 2,
                                                    type = tostring(u.type), x = u.x, z = u.y, y = 0, coa = coa,
                                                    hdg = tonumber(u.heading) or 0 }
                            end
                        end
                    end
                end
            end
        end
        if #moving > 0 then
            local _, why = objectsOn()
            once("moving", "moving ships not listed (" .. tostring(why or "no positions reach a client") .. "): " ..
                table.concat(moving, ", "))
        end
        for _, s in ipairs(list) do
            s.obj = makeSite(s)
            byName[s.name] = s
        end
        S.sites, S.siteByName = list, byName
        log(#list .. " airbase(s) from the terrain / mission")
    end
    local function sites()
        if not S.sites then buildSites() end
        return S.sites
    end

    ------------------------------------------------------------
    -- weather
    ------------------------------------------------------------
    local function weather()
        local m = mission()
        local w = m and m.mission and m.mission.weather
        return type(w) == "table" and w or {}
    end
    -- ASSUMED: the mission's wind "dir" is the direction the wind blows TO (degrees true);
    -- layers atGround (10 m), at2000, at8000 m
    local function missionWind(alt)
        local wd = weather().wind
        if type(wd) ~= "table" then return { x = 0, y = 0, z = 0 } end
        local layers = { { 10, wd.atGround }, { 2000, wd.at2000 }, { 8000, wd.at8000 } }
        local function vec(l)
            local s, d = tonumber(l and l.speed) or 0, math.rad(tonumber(l and l.dir) or 0)
            return s * math.cos(d), s * math.sin(d)
        end
        local lo, hi = layers[1], layers[3]
        for i = 1, 2 do
            if alt >= layers[i][1] and alt <= layers[i + 1][1] then lo, hi = layers[i], layers[i + 1] end
        end
        if alt <= layers[1][1] then hi = layers[1] end
        if alt >= layers[3][1] then lo = layers[3] end
        local x1, z1 = vec(lo[2])
        local x2, z2 = vec(hi[2])
        local f = (hi[1] == lo[1]) and 0 or (alt - lo[1]) / (hi[1] - lo[1])
        return { x = x1 + (x2 - x1) * f, y = 0, z = z1 + (z2 - z1) * f }
    end
    local function windAt(p)
        if type(p) ~= "table" then return { x = 0, y = 0, z = 0 } end
        local me = point()
        if me and math.sqrt((p.x - me.x) ^ 2 + ((p.z or 0) - me.z) ^ 2) < NEAR_M and math.abs((p.y or me.y) - me.y) < 300 then
            local v = X("LoGetVectorWindVelocity")
            if type(v) == "table" and v.x then return { x = v.x, y = v.y or 0, z = v.z or 0 } end
        end
        return missionWind(tonumber(p.y) or 0)
    end
    -- ASSUMED: DCS's static weather model - sea-level temperature (season.temperature, C) and
    -- QNH (qnh, mmHg) with the standard lapse rate; no Export call gives the outside air temperature
    local function tempPress(p)
        local w = weather()
        local seaK = (tonumber(w.season and w.season.temperature) or 15) + 273.15
        local qnh = (tonumber(w.qnh) or 760) * MMHG_TO_PA
        local h = tonumber(p and p.y) or 0
        local tk = seaK - LAPSE * h
        local pa = qnh * math.max(0.01, 1 - LAPSE * h / seaK) ^ BARO_EXP
        return tk, pa
    end

    ------------------------------------------------------------
    -- terrain line of sight / ray
    ------------------------------------------------------------
    local function visible(a, b)
        if type(a) ~= "table" or type(b) ~= "table" then return false end
        local n = 40
        for i = 1, n - 1 do
            local f = i / n
            local x, y, z = a.x + (b.x - a.x) * f, a.y + (b.y - a.y) * f, a.z + (b.z - a.z) * f
            if groundHeight(x, z) > y then return false end
        end
        return true
    end
    local function rayHit(o, d, dist)
        if type(o) ~= "table" or type(d) ~= "table" then return nil end
        local len = math.sqrt(d.x * d.x + d.y * d.y + d.z * d.z)
        if len <= 0 then return nil end
        local step = 10
        local n = math.min(5000, math.ceil((tonumber(dist) or 0) / step))
        for i = 1, n do
            local s = i * step
            local x, y, z = o.x + d.x / len * s, o.y + d.y / len * s, o.z + d.z / len * s
            local gh = groundHeight(x, z)
            if y <= gh then return { x = x, y = gh, z = z } end
        end
        return nil
    end

    ------------------------------------------------------------
    -- v1.24: other units from the world objects (ClientObjects.lua)
    ------------------------------------------------------------
    -- group category of an object: 0 airplane, 1 helicopter, 2 ground, 3 ship, nil other
    local function objCat(en)
        if en.l1 == 1 then return (en.l2 == 2) and 1 or 0 end
        if en.l1 == 2 then return 2 end
        if en.l1 == 3 then return 3 end
        return nil
    end
    local function objUnit(en)
        S.objUnits = S.objUnits or {}
        local U = S.objUnits[en.id]
        if U then U.en = en; return U end
        U = { en = en }
        local u = {}
        local function E0() return U.en end
        u.isExist = function() local e = E0(); return e.seen ~= nil and mtime() - e.seen <= 5 end
        u.isActive = function() return true end
        u.getName = function() return E0().unitName or ("object " .. tostring(E0().id)) end
        u.getTypeName = function() return E0().type end
        u.getCoalition = function() return E0().coa end
        u.getCountry = function() return 0 end
        u.getCategory = function() return 1 end
        u.getID = function() return E0().id end
        u.getPlayerName = function() return nil end
        u.getLife = function() return 1 end
        u.getLife0 = function() return 1 end
        u.getPoint = function() local p = E0().p; return { x = p.x, y = p.y, z = p.z } end
        u.getVelocity = function() local v = E0().vel; return v and { x = v.x, y = v.y, z = v.z } or { x = 0, y = 0, z = 0 } end
        u.getPosition = function()
            local e = E0()
            local h, pt = e.hdg or 0, e.pitch or 0
            return { p = u.getPoint(), x = { x = math.cos(pt) * math.cos(h), y = math.sin(pt), z = math.cos(pt) * math.sin(h) },
                     y = { x = 0, y = 1, z = 0 }, z = { x = -math.sin(h), y = 0, z = math.cos(h) } }
        end
        -- ASSUMED: an aircraft object more than 5 m above the ground or faster than 25 m/s is airborne
        u.inAir = function()
            local e = E0()
            if e.l1 ~= 1 then return false end
            local v = e.vel
            local spd = v and math.sqrt(v.x * v.x + v.z * v.z) or 0
            return (e.p.y - groundHeight(e.p.x, e.p.z)) > 5 or spd > 25
        end
        u.getDesc = function()
            local c = objCat(E0())
            return { typeName = E0().type, displayName = E0().type, category = (c == 2 and 2) or (c == 3 and 3) or c or 4,
                     life = 1, attributes = {} }
        end
        u.getController = function() return controller() end
        u.getGroup = function() local g = S.objGroups and S.objGroups[E0().groupName or u.getName()]; return g end
        setmetatable(U, { __index = u })
        S.objUnits[en.id] = U
        return U
    end
    -- groups of other units (not the own one) by side and category, rebuilt per sample
    local function objGroups(side, cat)
        if not objectsOn() then
            once("objoff", "other units not visible (" .. tostring(select(2, objectsOn())) .. ") - no threat calls")
            return {}
        end
        O.sample()
        local byName, out = {}, {}
        S.objGroups = S.objGroups or {}
        for _, en in ipairs(O.all()) do
            local c = objCat(en)
            if c ~= nil and en.coa == side and (cat == nil or cat == c) and en.unitName ~= S.me.name then
                local gname = en.groupName or en.unitName or ("object " .. tostring(en.id))
                local g = byName[gname]
                if not g then
                    local units = {}
                    local G = {}
                    local gm = {}
                    gm.isExist = function() return true end
                    gm.getName = function() return gname end
                    gm.getCoalition = function() return side end
                    gm.getCategory = function() return c end
                    gm.getUnits = function() return units end
                    gm.getUnit = function(_, i) return units[i] end
                    gm.getSize = function() return #units end
                    gm.getInitialSize = function() return #units end
                    gm.getController = function() return controller() end
                    setmetatable(G, { __index = gm })
                    g = { G = G, units = units }
                    byName[gname] = g
                    out[#out + 1] = G
                    S.objGroups[gname] = G
                end
                g.units[#g.units + 1] = objUnit(en)
            end
        end
        return out
    end
    local function objUnitByName(n)
        if not objectsOn() then return nil end
        O.sample()
        local en = O.byUnitName(n)
        return en and objUnit(en) or nil
    end

    -- a missile closing on us -> S_EVENT_SHOT to the crew script's handlers (each missile once).
    -- ASSUMED: the missile object carries the shooter's coalition; the shooter itself isn't
    -- known on a client (initiator = a stand-in at the point where the missile was first seen).
    local function missileCheck()
        if not (O and #S.handlers > 0 and objectsOn()) then return end
        -- Middle Way release 2: the mission bridge forwards the real shot events - no stand-in then
        local Bm = ctx.bridge and ctx.bridge()
        if Bm and Bm.up() then return end
        local me, mv = point(), vel()
        if not me then return end
        S.missiles = S.missiles or {}
        for _, en in ipairs(O.all()) do
            if en.l1 == 4 and en.l2 == 4 and en.vel and not S.missiles[en.id] and en.coa ~= 0 and en.coa ~= S.me.coa then
                local dx, dy, dz = en.p.x - me.x, en.p.y - me.y, en.p.z - me.z
                local d = math.sqrt(dx * dx + dy * dy + dz * dz)
                if d <= MISSILE_RANGE then
                    local rx, ry, rz = en.vel.x - mv.x, en.vel.y - mv.y, en.vel.z - mv.z
                    local rr = rx * rx + ry * ry + rz * rz
                    local dot = dx * rx + dy * ry + dz * rz
                    local rate = dot / math.max(d, 1)
                    local tca = rr > 0 and -dot / rr or 0
                    local mx, my, mz = dx + rx * tca, dy + ry * tca, dz + rz * tca
                    local miss = math.sqrt(mx * mx + my * my + mz * mz)
                    if rate <= -MISSILE_CLOSE and tca > 0 and tca <= MISSILE_TCA and miss <= MISSILE_MISS then
                        S.missiles[en.id] = true
                        local first = en.first
                        local coa = en.coa
                        local initiator = setmetatable({}, { __index = {
                            isExist = function() return true end, getCoalition = function() return coa end,
                            getName = function() return "unknown launcher" end, getTypeName = function() return "unknown" end,
                            getPoint = function() return { x = first.x, y = first.y, z = first.z } end,
                            getCategory = function() return 1 end } })
                        local weapon = setmetatable({}, { __index = {
                            isExist = function() return true end, getTarget = function() return S.U end,
                            getTypeName = function() return en.type end, getCoalition = function() return coa end,
                            getPoint = function() local p = en.p; return { x = p.x, y = p.y, z = p.z } end,
                            getDesc = function() return { category = 1, typeName = en.type, displayName = en.type } end,
                            getCategory = function() return 2 end } })
                        local e = { id = 1, time = mtime(), initiator = initiator, weapon = weapon }   -- S_EVENT_SHOT
                        log(string.format("missile %s (%s) closing on us: %.0f m, %.0f m/s, miss %.0f m in %.0f s - shot event",
                            tostring(en.id), en.type, d, -rate, miss, tca))
                        for _, h in ipairs(S.handlers) do
                            if type(h) == "table" and type(h.onEvent) == "function" then
                                local ok, err = pcall(h.onEvent, h, e)
                                if not ok then log("shot event handler error: " .. tostring(err)) end
                            end
                        end
                    end
                end
            end
        end
    end

    -- Middle Way release 2: events from the mission bridge (plain tables, MissionBridge.poll) to the
    -- crew script's handlers. Units are named only: the own unit by name, others as name-only stand-ins.
    -- a unit from the bridge: { name, coalition, p } (an older agent: just the name)
    local function named(o)
        if o == nil then return nil end
        local d = type(o) == "table" and o or { name = o }
        local n = d.name
        if n == nil then return nil end
        if S and S.U and n == S.me.name then return S.U end
        local p = type(d.p) == "table" and d.p or nil
        return setmetatable({}, { __index = {
            isExist = function() return true end, getName = function() return n end,
            getCoalition = function() return tonumber(d.coalition) or 0 end, getTypeName = function() return "unknown" end,
            getPoint = function() return p and { x = p.x, y = p.y, z = p.z } or nil end } })
    end
    -- a weapon from the bridge: type / category / target from the event; isExist / getPoint /
    -- getVelocity ask the mission state (MissionBridge B.weapon, once per model time step)
    -- ASSUMED (not tested in DCS): no Weapon.Category here, so the Mosquito tells a bomb by its type
    -- name ("..._Bomb_..."), as before on a client.
    local function weaponOf(w)
        local at, st = nil, nil
        local function now()
            local t = mtime()
            if at ~= t then
                at = t
                local B = ctx.bridge and ctx.bridge()
                st = (w.k and B and B.up() and B.weapon) and B.weapon(w.k) or nil
            end
            return st
        end
        local function v3(v) return type(v) == "table" and { x = v.x, y = v.y, z = v.z } or nil end
        return setmetatable({}, { __index = {
            isExist = function() local x = now(); return (x and x.x) and true or false end,
            getPoint = function() local x = now(); return x and v3(x.p) or nil end,
            getVelocity = function() local x = now(); return x and v3(x.v) or nil end,
            getTypeName = function() return w.type end,
            getDesc = function() return { typeName = w.type, displayName = w.type, category = w.category } end,
            getTarget = function() return named(w.target) end,
            getCategory = function() return 2 end } })            -- Object.Category.WEAPON
    end
    function W.deliver(list)
        if not S or type(list) ~= "table" then return 0 end
        local n = 0
        for _, p in ipairs(list) do
            local e = { id = p.id, time = p.time or mtime(), idx = p.idx, text = p.text, pos = p.pos,
                        coalition = p.coalition, groupID = p.groupID,
                        initiator = named(p.initiator), target = named(p.target) }
            if type(p.weapon) == "table" then e.weapon = weaponOf(p.weapon) end   -- shot / hit events
            for _, h in ipairs(S.handlers) do
                if type(h) == "table" and type(h.onEvent) == "function" then
                    local ok, err = pcall(h.onEvent, h, e)
                    if not ok then log("bridge event " .. tostring(e.id) .. " handler error: " .. tostring(err)) end
                end
            end
            n = n + 1
        end
        return n
    end
    W.objectsOn = objectsOn        -- Middle Way r1: object export now (true / false, why) - the Sandbox note
    -- Middle Way release 2: the single-player mission bridge (Client.lua CL.bridge) when it is up
    local function bridged()
        local B = ctx.bridge and ctx.bridge()
        return (B and B.up()) and B or nil
    end
    -- what can't be reproduced on this client now (the crew-window note)
    function W.notes()
        local n = {}
        local br = bridged()
        for _, v in ipairs(NOTES) do
            if not (br and v.bridge) then n[#n + 1] = v.text end
        end
        local on, why = objectsOn()
        if on and br then
            -- Middle Way release 2: gunfire / AAA come as shot / hit events through the bridge
        elseif on then
            n[#n + 1] = "threat calls only for aircraft and missiles (no gunfire / AAA)"
        else
            n[#n + 1] = "no threat calls, moving ships not listed (" .. tostring(why) .. ")"
        end
        local m = mission()
        local sides = S and airfieldSides(m)
        n[#n + 1] = sides and "airfield sides as at mission start (captures not seen)" or "airfield sides unknown"
        return n
    end

    ------------------------------------------------------------
    -- the sandbox
    ------------------------------------------------------------
    local function addTimer(fn, arg, t)
        S.nextId = S.nextId + 1
        S.timers[S.nextId] = { fn = fn, arg = arg, t = tonumber(t) or mtime() }
        return S.nextId
    end

    local function notHere(name, ret)
        return function()
            once(name, name .. ": not available in client mode")
            return ret
        end
    end

    -- Middle Way release 2: the single-player mission bridge (MissionBridge.lua; any sandbox run -
    -- Special page Sandbox or v1.36 sandbox-first - in SP / as host only).
    -- These trigger.action calls go through it while it is up, else as before.
    local function viaBridge(name, otherwise)
        return function(...)
            local B = bridged()
            if not B then return otherwise(...) end
            local ok, err = B.call(name, ...)
            if not ok and name == "radioTransmission" then error(tostring(err), 0) end
        end
    end

    local function newEnv()
        local env = {}
        for _, k in ipairs({ "pairs", "ipairs", "type", "tostring", "tonumber", "pcall", "xpcall", "error", "assert",
                             "select", "unpack", "next", "rawget", "rawset", "rawequal", "setmetatable",
                             "getmetatable", "string", "table", "math", "coroutine", "setfenv", "getfenv" }) do
            env[k] = _G[k]
        end
        env.os = { time = os.time, date = os.date, clock = os.clock, difftime = os.difftime }
        env._G = env
        env.print = function(...)
            local t = {}
            for i = 1, select("#", ...) do t[#t + 1] = tostring((select(i, ...))) end
            log("print: " .. table.concat(t, " "))
        end
        env.loadstring = function(src, name)
            local f, err = loadstring(src, name)
            if f then setfenv(f, env) end
            return f, err
        end
        env.dofile = function(p) return W.dofile(p) end
        env.a_do_script = function(code)                     -- the hook's mission-state loader call
            local f = assert(env.loadstring(code, "=a_do_script"))
            return f()
        end

        local flags = S.flags
        env.trigger = {
            misc = {
                getUserFlag = function(n) return flags[tostring(n)] or 0 end,
                getZone = function(name)
                    local m = mission()
                    for _, z in ipairs(m and m.mission and m.mission.triggers and m.mission.triggers.zones or {}) do
                        if z.name == name then return { point = { x = z.x, y = 0, z = z.y }, radius = z.radius } end
                    end
                    return nil
                end,
            },
            action = setmetatable({
                setUserFlag = function(n, v)
                    if v == true then v = 1 elseif v == false or v == nil then v = 0 end
                    flags[tostring(n)] = tonumber(v) or 0
                end,
                outText = function(t, s, c) ctx.showText(tostring(t), tonumber(s) or 10, c) end,
                outTextForUnit = function(_, t, s, c) ctx.showText(tostring(t), tonumber(s) or 10, c) end,
                outTextForGroup = function(_, t, s, c) ctx.showText(tostring(t), tonumber(s) or 10, c) end,
                outTextForCoalition = function(_, t, s, c) ctx.showText(tostring(t), tonumber(s) or 10, c) end,
                outTextForCountry = function(_, t, s, c) ctx.showText(tostring(t), tonumber(s) or 10, c) end,
                outSound = function(f) ctx.playSound(tostring(f)) end,
                outSoundForUnit = function(_, f) ctx.playSound(tostring(f)) end,
                outSoundForGroup = function(_, f) ctx.playSound(tostring(f)) end,
                outSoundForCoalition = function(_, f) ctx.playSound(tostring(f)) end,
                outSoundForCountry = function(_, f) ctx.playSound(tostring(f)) end,
                radioTransmission = viaBridge("radioTransmission", function()
                    once("radioTransmission", "trigger.action.radioTransmission: not available in client mode")
                    error("radio transmitters are not available in client mode", 0)
                end),
                stopRadioTransmission = viaBridge("stopRadioTransmission", noop),
                markToAll = viaBridge("markToAll", notHere("trigger.action.markToAll")),
                markToGroup = viaBridge("markToGroup", notHere("trigger.action.markToGroup")),
                markToCoalition = viaBridge("markToCoalition", notHere("trigger.action.markToCoalition")),
                removeMark = viaBridge("removeMark", noop),
                signalFlare = viaBridge("signalFlare", notHere("trigger.action.signalFlare")),
            }, { __index = function(_, k) return notHere("trigger.action." .. tostring(k)) end }),
            flareColor = { Green = 0, Red = 1, White = 2, Yellow = 3 },
            smokeColor = { Green = 0, Red = 1, White = 2, Orange = 3, Blue = 4 },
        }

        env.timer = {
            getTime = mtime,
            getAbsTime = function()
                local m = mission()
                return (tonumber(m and m.mission and m.mission.start_time) or 0) + mtime()
            end,
            getTime0 = function()
                local m = mission()
                return tonumber(m and m.mission and m.mission.start_time) or 0
            end,
            scheduleFunction = function(fn, arg, t) return addTimer(fn, arg, t) end,
            removeFunction = function(id) S.timers[id] = nil end,
            setFunctionTime = function(id, t) if S.timers[id] then S.timers[id].t = tonumber(t) or mtime() end end,
        }

        local m = mission() or {}
        env.env = {
            info = function(s) log("env.info: " .. tostring(s)) end,
            warning = function(s) log("env.warning: " .. tostring(s)) end,
            error = function(s) log("env.error: " .. tostring(s)) end,
            setErrorMessageBoxEnabled = noop,
            mission = m.mission or {},
            getValueDictByKey = function(k)
                local d = m.dictionary or (m.mission and m.mission.dictionary)
                local dk = type(d) == "table" and (d.DEFAULT or d)
                return (type(dk) == "table" and dk[k]) or k
            end,
        }

        env.coord = {
            LOtoLL = function(p) local lat, lon = toLL(p.x, p.z); return lat, lon, p.y or 0 end,
            LLtoLO = function(lat, lon, alt) local x, z = toLO(lat, lon); return { x = x, y = alt or 0, z = z } end,
            LLtoMGRS = notHere("coord.LLtoMGRS", nil), MGRStoLL = notHere("coord.MGRStoLL", nil),
        }

        env.land = {
            SurfaceType = { LAND = 1, SHALLOW_WATER = 2, WATER = 3, ROAD = 4, RUNWAY = 5 },
            getHeight = function(p) return groundHeight(p.x, p.y) end,                -- vec2: y = z
            getSurfaceHeightWithSeabed = function(p) return groundHeight(p.x, p.y), 0 end,
            getSurfaceType = function(p) return groundHeight(p.x, p.y) <= 0 and 3 or 1 end,   -- ASSUMED: height 0 = sea
            isVisible = visible,
            getIP = rayHit,
            getClosestPointOnRoads = notHere("land.getClosestPointOnRoads", nil),
        }

        env.atmosphere = {
            getWind = windAt, getWindWithTurbulence = windAt,
            getTemperatureAndPressure = tempPress,
        }

        local function airbases(side)
            local out = {}
            for _, s in ipairs(sites()) do if side == nil or s.coa == side then out[#out + 1] = s.obj end end
            return out
        end
        env.coalition = {
            side = { NEUTRAL = 0, RED = 1, BLUE = 2 },
            service = { ATC = 0, AWACS = 1, TANKER = 2, FAC = 3 },
            getAirbases = airbases,
            getPlayers = function(side) if S.U and side == S.me.coa and sd() then return { S.U } end return {} end,
            getGroups = function(side, cat)
                local out = objGroups(side, cat)              -- v1.24: other units (object export)
                if not (S.G and side == S.me.coa and sd()) then return out end
                if cat ~= nil and cat ~= (S.me.heli and 1 or 0) then return out end
                table.insert(out, 1, S.G)
                return out
            end,
            getStaticObjects = function() return {} end,
            getServiceProviders = function() return {} end,
            getCountryCoalition = function() return S.me.coa end,
            addGroup = notHere("coalition.addGroup", nil),
            addStaticObject = notHere("coalition.addStaticObject", nil),
        }
        env.country = { id = setmetatable({}, { __index = function() return 0 end }) }

        env.world = {
            event = setmetatable({
                S_EVENT_INVALID = 0, S_EVENT_SHOT = 1, S_EVENT_HIT = 2, S_EVENT_TAKEOFF = 3, S_EVENT_LAND = 4,
                S_EVENT_CRASH = 5, S_EVENT_EJECTION = 6, S_EVENT_REFUELING = 7, S_EVENT_DEAD = 8,
                S_EVENT_PILOT_DEAD = 9, S_EVENT_BASE_CAPTURED = 10, S_EVENT_MISSION_START = 11,
                S_EVENT_MISSION_END = 12, S_EVENT_TOOK_CONTROL = 13, S_EVENT_REFUELING_STOP = 14, S_EVENT_BIRTH = 15,
                S_EVENT_HUMAN_FAILURE = 16, S_EVENT_DETAILED_FAILURE = 17, S_EVENT_ENGINE_STARTUP = 18,
                S_EVENT_ENGINE_SHUTDOWN = 19, S_EVENT_PLAYER_ENTER_UNIT = 20, S_EVENT_PLAYER_LEAVE_UNIT = 21,
                S_EVENT_PLAYER_COMMENT = 22, S_EVENT_SHOOTING_START = 23, S_EVENT_SHOOTING_END = 24,
                S_EVENT_MARK_ADDED = 25, S_EVENT_MARK_CHANGE = 26, S_EVENT_MARK_REMOVED = 27,
                S_EVENT_KILL = 28, S_EVENT_SCORE = 29, S_EVENT_UNIT_LOST = 30, S_EVENT_LANDING_AFTER_EJECTION = 31,
            }, { __index = function() return -1 end }),
            getPlayer = function() if S.U and sd() then return S.U end return nil end,
            addEventHandler = function(h)
                S.handlers[#S.handlers + 1] = h
                if bridged() then
                    once("events", "mission events through the mission bridge: F10 marks, shots, hits, shooting start (takeoff / landing from the own unit only)")
                else
                    once("events", "no mission events on a client (marks, shots, takeoff / landing come from the own unit only)")
                end
            end,
            removeEventHandler = function(h)
                for i = #S.handlers, 1, -1 do if S.handlers[i] == h then table.remove(S.handlers, i) end end
            end,
            getAirbases = function(side) return airbases(side) end,
            getMarkPanels = function() return {} end,
            searchObjects = function() return 0 end,
            removeJunk = function() return 0 end,
        }

        env.Object = { Category = { UNIT = 1, WEAPON = 2, STATIC = 3, BASE = 4, SCENERY = 5, CARGO = 6 } }
        env.Unit = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND_UNIT = 2, SHIP = 3, STRUCTURE = 4 },
            getByName = function(n)
                if S.U and n == S.me.name and sd() then return S.U end
                return objUnitByName(n)                       -- v1.24
            end,
        }
        env.Group = {
            Category = { AIRPLANE = 0, HELICOPTER = 1, GROUND = 2, SHIP = 3, TRAIN = 4 },
            getByName = function(n) if S.G and n == S.me.groupName then return S.G end return nil end,
        }
        env.StaticObject = { getByName = function() return nil end }
        env.Airbase = {
            Category = { AIRDROME = 0, HELIPAD = 1, SHIP = 2 },
            getByName = function(n) sites(); local s = S.siteByName[n]; return s and s.obj or nil end,
        }
        env.Weapon = { Category = { SHELL = 0, MISSILE = 1, ROCKET = 2, BOMB = 3, TORPEDO = 4 } }
        local function deep() return setmetatable({}, { __index = function(t, k) local v = deep(); rawset(t, k, v); return v end }) end
        env.AI = deep()
        env.radio = { modulation = { AM = 0, FM = 1 } }
        -- v1.24: the Navigator's bomb panel on a client (MosquitoAuto runs it from the hook)
        if ctx.bombPanel then
            env.DCSCREW_CLIENT_BOMB_PANEL = function(what)            -- v1.45: what "close" = close the bomb doors
                local ok, started, why = pcall(ctx.bombPanel, what)
                if not ok then return false, tostring(started) end
                return started, why
            end
        end

        -- Middle Way (16 Dec 2026): no F10 menu in any mode (the crew scripts make none since v1.28);
        -- a silent stand-in for an old script copy that still calls missionCommands
        env.missionCommands = setmetatable({}, { __index = function(_, k)
            return function() return { "client", tostring(k) } end
        end })

        -- MIST: only what the crew scripts use
        local humans = {}
        if S.me.inMissionTable then
            humans[S.me.name] = { unitName = S.me.name, groupName = S.me.groupName, type = S.me.type,
                                  unitId = S.me.unitId, groupId = S.me.groupId, coalition = S.me.coa }
        end
        env.mist = {
            majorVersion = 4, minorVersion = 5, build = 127, client = true,
            DBs = { humansByName = humans, humansById = {}, unitsByName = {}, groupsByName = {} },
            getGroupRoute = function(name)
                if name == S.me.groupName and S.me.group and S.me.group.route
                    and type(S.me.group.route.points) == "table" and #S.me.group.route.points >= 2 then
                    return copy(S.me.group.route.points)
                end
                -- v1.38 (Toni's MP log, 17 Dec; NOT TESTED IN DCS): a dynamic slot isn't in the mission table -
                -- the route saved in the mission planner is the aircraft's own (Export.LoGetRoute)
                -- v1.57 (Toni, 30 Dec): also a group in the mission with no route of its own - "New route" then
                if name == S.me.groupName then
                    local pts = exportRoutePoints()
                    if pts then return copy(pts) end
                    -- v1.38 d: else the F10 route tool's saved route (Config\RouteToolPresets\<map>.lua)
                    if ctx.presetRoute then
                        local m = mission()
                        local th = m and ((type(m.mission) == "table" and m.mission.theatre) or m.theatre)
                        local okP, g, why = pcall(ctx.presetRoute, th, { S.me.groupName, S.me.name }, S.me.type)
                        if not presetLogged then
                            presetLogged = true
                            local tag = S.me.inMissionTable and "no route in the mission" or "dynamic slot"
                            log(okP and g and (tag .. ": route from the F10 route tool's saved route \"" ..
                                tostring(g.fromPreset) .. "\" (" .. #g.route.points .. " waypoints, " .. tostring(g.presetWhy) .. ", " ..
                                tostring(g.presetCount) .. " saved for " .. tostring(th) .. ")")
                                or (tag .. ": no route tool preset either: " .. tostring(okP and why or g)))
                        end
                        if okP and g then return copy(g.route.points) end
                    end
                end
                return nil
            end,
            dynAdd = notHere("mist.dynAdd", nil),
            scheduleFunction = function(fn, vars, t, rep)
                return addTimer(function(_, now)
                    fn(unpack(vars or {}))
                    if rep then return now + rep end
                    return nil
                end, nil, t)
            end,
            removeFunction = function(id) S.timers[id] = nil end,
        }
        return env
    end

    ------------------------------------------------------------
    -- life cycle
    ------------------------------------------------------------
    function W.up() return S ~= nil end

    function W.start()
        said = {}; exportRouteLogged = false; presetLogged = false   -- v1.38
        if O then O.reset() end                               -- v1.24
        local d = X("LoGetSelfData")
        if type(d) ~= "table" then return false, "no own-aircraft data yet" end
        local m = mission()
        local uid = playerUnitId()
        local f = uid and findUnit(m, uid)
        local okT, tn = pcall(function() return DCS.getPlayerUnitType() end)
        local typeName = (okT and type(tn) == "string" and tn ~= "") and tn or tostring(d.Name or "")
        local okS, side = pcall(function() return net.get_player_info(ctx.myPlayerId(), "side") end)
        S = {
            flags = {}, timers = {}, handlers = {}, nextId = 0,
            me = {
                type = typeName, unitId = uid or 0,
                name = f and tostring(f.unit.name) or ("Player " .. typeName),
                groupName = f and tostring(f.group.name) or ("Player " .. typeName),
                groupId = f and tonumber(f.group.groupId) or 0,
                coa = f and f.coa or (okS and tonumber(side)) or 0,
                country = f and f.country or 0,
                heli = f and f.heli or (f == nil and HELI_TYPES[typeName] == true),
                unit = f and f.unit, group = f and f.group, inMissionTable = f ~= nil,
            },
        }
        cache.t = -1
        makeOwn()
        S.env = newEnv()
        W.env, W.flags = S.env, S.flags
        log(string.format("world up: %s, unit %s (%s), group %s, side %s%s", typeName, tostring(S.me.name),
            tostring(S.me.unitId), tostring(S.me.groupName), tostring(S.me.coa),
            f and "" or " - unit not in the mission table (dynamic slot?): route from the aircraft if it has one, no MIST entry"))
        return true
    end

    function W.stop(why)
        if not S then return end
        log("world down (" .. tostring(why) .. "), " .. (function() local n = 0; for _ in pairs(S.timers) do n = n + 1 end; return n end)()
            .. " scheduled function(s) dropped")
        S, W.env, W.flags = nil, nil, nil
    end

    local function pack(...) return select("#", ...), { ... } end

    function W.run(code)
        if not S then return nil end
        local f, err = loadstring(code, "=client")
        if not f then log("code error: " .. tostring(err)); return nil end
        setfenv(f, S.env)
        local n, r = pack(pcall(f))
        if not r[1] then log("run error: " .. tostring(r[2])); return nil end
        local v = r[2]
        if v == nil then return "" end
        return tostring(v)
    end

    function W.dostringIn(state, code)
        if not S then return "no client world", false end
        local f, err = loadstring(code, "=" .. tostring(state))
        if not f then return tostring(err), false end
        setfenv(f, S.env)
        local ok, r = pcall(f)
        if not ok then log(tostring(state) .. " error: " .. tostring(r)); return tostring(r), false end
        return r == nil and "" or tostring(r), true
    end

    function W.dofile(path)
        if not S then error("no client world", 0) end
        local fh = io.open(path, "rb")
        if not fh then error("cannot open " .. tostring(path), 0) end
        local src = fh:read("*a")
        fh:close()
        local f, err = loadstring(src, "@" .. tostring(path))
        if not f then error(err, 0) end
        setfenv(f, S.env)
        return f()
    end

    -- scheduled functions that are due; each runs at most once per frame
    function W.frame()
        if not S then return end
        if O and objectsOn() then                             -- v1.24: samples for speeds, missiles
            O.sample()
            local okM, errM = pcall(missileCheck)
            if not okM then log("missile check error: " .. tostring(errM)) end
        end
        if not S then return end
        local t = mtime()
        local due = {}
        for id, e in pairs(S.timers) do if e.t <= t then due[#due + 1] = id end end
        table.sort(due, function(a, b) return S.timers[a].t < S.timers[b].t or (S.timers[a].t == S.timers[b].t and a < b) end)
        for _, id in ipairs(due) do
            if not S then return end
            local e = S.timers[id]
            if e then
                local ok, r = pcall(e.fn, e.arg, t)
                if S and S.timers[id] == e then
                    if ok and type(r) == "number" then e.t = r
                    else
                        S.timers[id] = nil
                        if not ok then log("scheduled function error: " .. tostring(r)) end
                    end
                end
            end
        end
    end

    function W.timerCount()
        if not S then return 0 end
        local n = 0
        for _ in pairs(S.timers) do n = n + 1 end
        return n
    end

    return W
end
