----------------------------------------------------------------
-- ATCVectors.lua  (DCSCrew v1.23; v1.21) - Divert list and radar vectors to a three-mile final
-- for ANY aircraft (no DCSCrew profile needed), from the strip-map window.
--
-- Hook-side module: dofile returns make(ctx) -> E. World data (airbases, runways, your
-- unit, wind, pressure) is read through ctx.inServer = net.dostring_in("server", ...), so
-- it only works in single player or on your own server (E.available()). The divert list
-- and the planner are the UH-1H copilot's (Huey_CopilotAI.lua v0.12: findNearestFriendlyAirfields,
-- CREW_TEXT.VEC.*), moved here unchanged in their geometry: a three-mile final, arriving at
-- the final approach point at 1,000 ft above the field (QFE), headings spoken magnetic by
-- the controller (Ada, Common\Sounds\atc_*.ogg) through the core's voice queue.
--
-- Gate (Toni, 1 Dec): vectors need an ATC contact (ctx.atcContact(), from the hook's
-- onRadioMessage tracker, Common\ATC\ATCContact.lua): an "ATC (<field>): ... fly heading ...
-- QFE ..." reply for that field, or the carrier Marshal reply for a carrier. No time limit.
-- Matched by airbase id (the tracker resolves the field name); a name match (same norm as
-- ATCContact.lua) only when the tracker could not resolve it (id = -1).
-- Without one: "Contact ATC to enable vectors". Divert (the strip map to a site) needs none.
--
-- Interface (StripMap.lua, aircraft without a DCSCrew profile):
--   E.available()          -> true | false, why
--   E.destinations(max)    -> list | nil, why     {id, name, kind = airfield|farp|ship|carrier,
--                                                    distNm, brg (mag), atc (contact matches)}
--   E.runways(id)          -> { {name = "07", hdg = <mag deg>, wind = true|nil}, ... } ({} = no pick)
--   E.divertText(id)       -> text | nil, why     strip-map "divert" text (StripMap.onDivert)
--   E.request(id, runway)  -> ok, msg
--   E.cancel()             -> msg
--   E.active()             -> nil | {id, name, runway}
--   E.status()             -> short line | nil
--   E.frame()              -> call every hook frame (services vectors once a second)
--   E.reset()              -> mission stop / slot change
-- ctx: log, now, modelTime, inServer, outText, enqueueList(names), atcContact, atcClear(why), isOwn,
--      inMission, getMission, playerUnit, units() "metric"|"imperial", unitType() (v1.23)
--      (all optional; missing ones count as absent).
-- v1.23: the intro's QFE also in mmHg: "QFE 29.92 inches (1013 hPa, 760 mmHg)"; spoken in
--   mmHg (+ atc_millimetres) with Metric and always in a Mi-8, else in inches (V.qfeParts).
-- Geometry in map-grid metres (x north, z east).
----------------------------------------------------------------
return function(ctx)
    ctx = ctx or {}
    local E = {}
    local log = ctx.log or function() end
    local function now()
        if ctx.modelTime then local ok, t = pcall(ctx.modelTime); if ok and tonumber(t) then return t end end
        return ctx.now and ctx.now() or os.clock()
    end

    local M_TO_FT, FT_TO_M, MPS_TO_KTS = 3.28084, 0.3048, 1.94384
    local V = {
        POLL_S = 1, NM = 1852,
        FAP_NM = 3, JOIN_NM = 6, ICPT_DEG = 30, ICPT_LEG_NM = 3, PATTERN_NM = 3.5,
        GATE_FT = 1000, ALT_TOL_FT = 300, DESCENT_FT_PER_NM = 300,
        GAP_S = 8, LEG_GAP_S = 3, GAIN_DEG_PER_NM = 30,
        SHIP_MOVE_M = 50, LOST_S = 5,
        on = false,
    }
    E.V = V
    E.NO_CONTACT = "Contact ATC to enable vectors"

    ------------------------------------------------------------
    -- Geometry (from the copilot, CREW_TEXT.VEC)
    ------------------------------------------------------------
    function V.angDiff(a, b)                  -- signed b - a in (-180, 180]
        local d = (b - a) % 360
        if d > 180 then d = d - 360 end
        return d
    end
    function V.brg(p, q) return (math.deg(math.atan2(q.z - p.z, q.x - p.x)) + 360) % 360 end
    function V.dist(p, q)
        local dx, dz = q.x - p.x, q.z - p.z
        return math.sqrt(dx * dx + dz * dz)
    end

    -- site = { kind, x, z, runways = {{course, length, x, z}}, shipHdg, windFrom, windKt }
    -- Runway ends (landing directions): grid heading (DCS course = minus the heading, rad).
    function V.runwayEnds(site)
        if site.kind ~= "airfield" then return V.padEnds(site) end
        local ends = {}
        for _, rw in ipairs(site.runways or {}) do
            local len = tonumber(rw.length) or 0
            if rw.course and rw.x and len > 0 then
                local h0 = (-math.deg(rw.course)) % 360
                for _, h in ipairs({ h0, (h0 + 180) % 360 }) do
                    local ux, uz = math.cos(math.rad(h)), math.sin(math.rad(h))
                    ends[#ends + 1] = { hdg = h, len = len, thr = { x = rw.x - ux * len / 2, z = rw.z - uz * len / 2 } }
                end
            end
        end
        if #ends == 0 then return V.padEnds(site) end
        return ends
    end

    -- ship / FARP / pad (or an airfield without runway data): four directions to the pad,
    -- the first the ship's heading, or into a wind of 3 kt or more (calm: from north)
    function V.padEnds(site)
        local ends = {}
        if not site.x then return ends end
        local windKt = site.windKt or 0
        local base = windKt >= 3 and (site.windFrom or 0) or 0
        local shipHdg = site.shipHdg
        if shipHdg then base = shipHdg end
        for k = 0, 3 do
            ends[#ends + 1] = { hdg = (base + k * 90) % 360, len = 0, pad = true,
                intoWind = (not shipHdg and k == 0 and windKt >= 3), ship = (shipHdg ~= nil and k == 0),
                thr = { x = site.x, z = site.z } }
        end
        return ends
    end

    -- runway most into wind; calm (< 3 kt): the one whose final approach point is nearest
    function V.pickRunway(ends, windFrom, windKt, p)
        local best, bestScore = nil, -math.huge
        for _, e in ipairs(ends) do
            local score
            if windKt >= 3 then
                score = math.cos(math.rad(e.hdg - windFrom)) * windKt + e.len * 1e-6
            else
                local h = math.rad(e.hdg)
                local fap = { x = e.thr.x - math.cos(h) * V.FAP_NM * V.NM, z = e.thr.z - math.sin(h) * V.FAP_NM * V.NM }
                score = -(p and V.dist(p, fap) or 0) + e.len * 1e-3
            end
            if score > bestScore then best, bestScore = e, score end
        end
        return best
    end

    function V.toRwy(rw, p)
        local h = math.rad(rw.hdg)
        local ux, uz = math.cos(h), math.sin(h)
        local dx, dz = p.x - rw.thr.x, p.z - rw.thr.z
        return -(dx * ux + dz * uz) / V.NM, (dz * ux - dx * uz) / V.NM
    end
    function V.fromRwy(rw, a, c)
        local h = math.rad(rw.hdg)
        local ux, uz = math.cos(h), math.sin(h)
        return { x = rw.thr.x - ux * a * V.NM - uz * c * V.NM, z = rw.thr.z - uz * a * V.NM + ux * c * V.NM }
    end

    function V.plan1(rw, p, ext)
        local a, c = V.toRwy(rw, p)
        local s = c >= 0 and 1 or -1
        local J = V.JOIN_NM + (ext or 0)
        local wa = J + V.ICPT_LEG_NM * math.cos(math.rad(V.ICPT_DEG))
        local wc = s * V.ICPT_LEG_NM * math.sin(math.rad(V.ICPT_DEG))
        local pts, kind = {}, nil
        local function add(pa, pc, tag) pts[#pts + 1] = { p = V.fromRwy(rw, pa, pc), tag = tag } end
        if a >= J + 1 and math.abs(c) <= (a - J) * math.tan(math.rad(V.ICPT_DEG)) then
            kind = "straight in"
        elseif a >= wa then
            kind = "intercept"
            add(wa, wc, "w")
        else
            kind = "pattern"
            if a < 0.5 then add(0, s * V.PATTERN_NM, "downwind") end
            add(wa, s * V.PATTERN_NM, "base")
            add(wa, wc, "w")
        end
        add(J, 0, "join")
        add(V.FAP_NM, 0, "fap")
        return pts, kind
    end

    function V.pathNm(p, pts)
        local d, from = 0, p
        for _, q in ipairs(pts) do d = d + V.dist(from, q.p); from = q.p end
        return d / V.NM
    end

    function V.plan(rw, p)
        local above = (p.y or 0) * M_TO_FT - (V.elevFt or 0) - V.GATE_FT
        local need = math.max(0, above) / V.DESCENT_FT_PER_NM + 2
        local pts, kind
        for ext = 0, 30 do
            pts, kind = V.plan1(rw, p, ext)
            if V.pathNm(p, pts) >= need then
                if ext > 0 then kind = kind .. string.format(", final extended to %d nm for the descent", V.JOIN_NM + ext) end
                break
            end
        end
        return pts, kind
    end

    -- grid -> magnetic, with V.g2t (grid to true) and V.decl (variation east +)
    function V.toMag(gridDeg, g2t, decl)
        return (gridDeg + (g2t or V.g2t or 0) - (decl or V.decl or 0)) % 360
    end
    function V.digits(n, width)
        local out = {}
        for ch in string.format("%0" .. width .. "d", n):gmatch("%d") do out[#out + 1] = "atc_" .. ch end
        return out
    end
    function V.rwyNumber(rw, g2t, decl)
        local n = math.floor(V.toMag(rw.hdg, g2t, decl) / 10 + 0.5) % 36
        return n == 0 and 36 or n
    end
    function V.dirPieces(rw)
        local n = V.rwyNumber(rw)
        if rw.pad then return V.digits(n * 10, 3), string.format("landing direction %03d", n * 10) end
        return V.digits(n, 2), string.format("runway %02d", n)
    end

    -- v1.23 (Toni, 12 Dec): QFE in mmHg. hPa (whole) -> spoken pieces after atc_qfe, text
    -- "29.92 inches (1013 hPa, 760 mmHg)". Spoken in mmHg ("seven six zero millimetres",
    -- atc_millimetres) when mm is true, else in inches as before ("two niner niner two").
    -- mmHg = hPa x 0.750062, inches = hPa / 33.8639, both rounded.
    function V.qfeParts(hPa, mm)
        local inHg = math.floor(hPa * 100 / 33.8639 + 0.5)
        local mmHg = math.floor(hPa * 0.750062 + 0.5)
        local pieces
        if mm then
            pieces = V.digits(mmHg, 3); pieces[#pieces + 1] = "atc_millimetres"
        else
            pieces = V.digits(inHg, 4)
        end
        return pieces, string.format("%.2f inches (%d hPa, %d mmHg)", inHg / 100, hPa, mmHg), inHg, mmHg
    end

    -- spoken QFE in mmHg: the aircraft's Metric/Imperial setting is Metric (ctx.units(); an
    -- aircraft without a profile: top-level units in DCSCrewConfig.lua), and always in a Mi-8
    -- (its altimeters set in mmHg; ctx.unitType() = DCS type name, "Mi-8MT")
    function E.qfeInMm()
        if ctx.unitType then
            local ok, t = pcall(ctx.unitType)
            if ok and type(t) == "string" and t:upper():find("^MI%-8") then return true end
        end
        if ctx.units then
            local ok, u = pcall(ctx.units)
            return ok and u == "metric"
        end
        return false
    end

    ------------------------------------------------------------
    -- Voice and text
    ------------------------------------------------------------
    E.said = {}                               -- last lines (tests, status)
    function V.say(pieces, text)
        E.said[#E.said + 1] = text
        if #E.said > 20 then table.remove(E.said, 1) end
        E.lastSaid = text
        log("vectors - " .. text)
        if ctx.outText then pcall(ctx.outText, "Controller: " .. text, 10) end
        if ctx.enqueueList and #pieces > 0 then
            local names = { pause = {} }
            for _, x in ipairs(pieces) do
                if x == "/" then
                    if #names > 0 then names.pause[#names] = true end
                else
                    names[#names + 1] = x .. ".ogg"
                end
            end
            pcall(ctx.enqueueList, names)
        end
    end

    ------------------------------------------------------------
    -- Magnetic variation (hook side, as StripMap.lua): DCS "magvar" module, else per map
    ------------------------------------------------------------
    local MAGVAR_FALLBACK = {
        Normandy = -10, TheChannel = -10, Caucasus = 6, Nevada = 12,
        PersianGulf = 2, Syria = 5, MarianaIslands = 2, MarianaIslandsWWII = 2, Falklands = 12,
        SinaiMap = 4.8, Sinai = 4.8, Kola = 15, Afghanistan = 3, Iraq = 4.4, GermanyCW = 0.1,
    }
    local function mission()
        local m = ctx.getMission and ctx.getMission()
        return type(m) == "table" and m.mission or nil
    end
    local function theatre() local m = mission(); return m and m.theatre or nil end
    local magModule, magInitFor
    function E.magVarAt(lat, lon)
        if magModule == nil then
            local ok, mm = pcall(require, "magvar")      -- ASSUMED: the hook state has DCS's magvar module (as StripMap.lua uses)
            magModule = (ok and type(mm) == "table" and mm.init and mm.get_mag_decl) and mm or false
        end
        if magModule and lat and lon then
            local d = mission() and mission().date
            local y, mo = 2000, 6
            if type(d) == "table" then y, mo = tonumber(d.Year) or y, tonumber(d.Month) or mo end
            if magInitFor ~= y * 100 + mo and pcall(magModule.init, mo, y) then magInitFor = y * 100 + mo end
            local ok, rad = pcall(magModule.get_mag_decl, lat, lon)
            if ok and type(rad) == "number" then return math.deg(rad) end
        end
        return MAGVAR_FALLBACK[theatre() or ""] or 0
    end

    ------------------------------------------------------------
    -- World data through net.dostring_in("server") (single player / own server)
    -- ASSUMED: the "server" state has the mission scripting API (coalition, Airbase, world,
    -- coord, atmosphere, land) - the copilots' MagVar hooks and the core read flags there.
    ------------------------------------------------------------
    local function server(code)
        if not ctx.inServer then return nil end
        local ok, res = pcall(ctx.inServer, code)
        if not ok then return nil end
        return res
    end

    -- Lua run in the server state: finds the player's unit. ASSUMED: world.getPlayer() is the
    -- local player in single player and the host on its own server; else the unit id from the
    -- hook (DCS.getPlayerUnit) is matched against coalition.getPlayers().
    local FIND_PLAYER = [[
local function _dcsFindPlayer(id)
  local ok, u = pcall(world.getPlayer)
  if ok and u and u.isExist and u:isExist() then return u end
  if id then
    for s = 0, 2 do
      local okP, list = pcall(coalition.getPlayers, s)
      for _, v in ipairs(okP and list or {}) do
        local okI, vid = pcall(function() return v:getID() end)
        if okI and tostring(vid) == tostring(id) then return v end
      end
    end
  end
  return nil
end
local function _dcsClean(s) return (tostring(s or ""):gsub("[,\n\r]", " ")) end
local function _dcsPlayerLine(u)
  if not u then return "P,none" end
  local p = u:getPoint(); local v = u:getVelocity() or {x = 0, y = 0, z = 0}
  local okO, o = pcall(u.getPosition, u)
  local hx, hz = 1, 0
  if okO and o and o.x then hx, hz = o.x.x, o.x.z end
  local okA, air = pcall(u.inAir, u)
  local okC, coa = pcall(u.getCoalition, u)
  local lat, lon = 0, 0
  pcall(function() lat, lon = coord.LOtoLL(p) end)
  local okG, gn = pcall(function() return u:getGroup():getName() end)
  return string.format("P,%.1f,%.1f,%.1f,%.2f,%.2f,%.4f,%.4f,%d,%d,%.6f,%.6f,%s,%s", p.x, p.y, p.z, v.x, v.z, hx, hz,
    (okA and air == false) and 0 or 1, okC and tonumber(coa) or 0, lat, lon, _dcsClean(u:getTypeName()), okG and _dcsClean(gn) or "")
end
]]

    -- list: every airbase of side 0..2 with its kind, point, runways and ship heading
    local QUERY_SITES = FIND_PLAYER:gsub("%%", "%%%%") .. [[
local out = { _dcsPlayerLine(_dcsFindPlayer(%s)) }
local n = 0
for s = 0, 2 do
  local okL, list = pcall(coalition.getAirbases, s)
  for _, ab in ipairs(okL and list or {}) do
    local okD, d = pcall(ab.getDesc, ab)
    local cat = okD and d and d.category or 0
    local okP, c = pcall(ab.getPoint, ab)
    if okP and c then
      n = n + 1
      local hdg = ""
      if Airbase.Category.SHIP and cat == Airbase.Category.SHIP then
        local okO, o = pcall(ab.getPosition, ab)
        if okO and o and o.x then hdg = string.format("%%.2f", (math.deg(math.atan2(o.x.z, o.x.x)) + 360) %% 360) end
      end
      local kind = (cat == Airbase.Category.AIRDROME and "a") or (cat == Airbase.Category.HELIPAD and "h")
                   or ((Airbase.Category.SHIP and cat == Airbase.Category.SHIP) and "s") or "a"
      local okT, tn = pcall(ab.getTypeName, ab)
      local okC, coa = pcall(ab.getCoalition, ab)
      local okI, abId = pcall(ab.getID, ab)
      out[#out + 1] = string.format("S,%%d,%%s,%%d,%%.1f,%%.1f,%%.1f,%%s,%%s,%%s,%%s", n, kind, okC and tonumber(coa) or s,
        c.x, c.y or 0, c.z, hdg, _dcsClean(okT and tn or ""), okI and tostring(abId) or "", _dcsClean(ab:getName()))
      if kind == "a" then
        local okR, rws = pcall(ab.getRunways, ab)
        for _, rw in ipairs(okR and type(rws) == "table" and rws or {}) do
          if rw.position and rw.course then
            out[#out + 1] = string.format("R,%%d,%%.6f,%%.1f,%%.1f,%%.1f", n, rw.course, tonumber(rw.length) or 0, rw.position.x, rw.position.z)
          end
        end
      end
    end
  end
end
return table.concat(out, "\n")
]]

    -- one site's weather: wind (from, kt), field elevation, pressure (Pa) at the field,
    -- grid-to-true, lat / lon; and its point / ship heading now
    local QUERY_WX = [[
local ab = Airbase.getByName(%q)
if not ab then return "X" end
local c = ab:getPoint()
local elev = (land and land.getHeight) and land.getHeight({ x = c.x, y = c.z }) or c.y or 0
if ab.getDesc and Airbase.Category.SHIP and ab:getDesc().category == Airbase.Category.SHIP then elev = c.y or 0 end
local okW, w = pcall(atmosphere.getWind, { x = c.x, y = elev + 10, z = c.z })
w = (okW and type(w) == "table") and w or { x = 0, y = 0, z = 0 }
local okP, _, pa = pcall(atmosphere.getTemperatureAndPressure, { x = c.x, y = elev, z = c.z })
local lat, lon, g2t = 0, 0, 0
pcall(function()
  lat, lon = coord.LOtoLL(c)
  local n = coord.LLtoLO(lat + 0.1, lon, 0)
  g2t = -math.deg(math.atan2(n.z - c.z, n.x - c.x))
end)
local hdg = ""
local okO, o = pcall(ab.getPosition, ab)
if okO and o and o.x then hdg = string.format("%%.2f", (math.deg(math.atan2(o.x.z, o.x.x)) + 360) %% 360) end
return string.format("W,%%.2f,%%.2f,%%.1f,%%.0f,%%.4f,%%.6f,%%.6f,%%.1f,%%.1f,%%s", w.x, w.z, elev, (okP and tonumber(pa)) or 101325,
  g2t, lat, lon, c.x, c.z, hdg)
]]

    -- the player only (vectors service), plus one site's point (a moving ship)
    local QUERY_PLAYER = FIND_PLAYER:gsub("%%", "%%%%") .. [[
local out = _dcsPlayerLine(_dcsFindPlayer(%s))
local name = %s
if name then
  local ab = Airbase.getByName(name)
  local okP, c = pcall(function() return ab:getPoint() end)
  if okP and c then out = out .. string.format("\nQ,%%.1f,%%.1f", c.x, c.z) end
end
return out
]]

    local function num(v) return tonumber(v) end
    local function split(line)
        local f = {}
        for v in (line .. ","):gmatch("([^,]*),") do f[#f + 1] = v end
        return f
    end
    local function parsePlayer(f)
        if f[2] == "none" or not num(f[2]) then return nil end
        local hx, hz = num(f[7]) or 1, num(f[8]) or 0
        return { p = { x = num(f[2]), y = num(f[3]) or 0, z = num(f[4]) }, vel = { x = num(f[5]) or 0, z = num(f[6]) or 0 },
                 nose = (math.deg(math.atan2(hz, hx)) + 360) % 360, inAir = f[9] ~= "0", coa = num(f[10]) or 0,
                 lat = num(f[11]), lon = num(f[12]), type = f[13], group = f[14] }
    end

    local function playerUnitId()
        if not ctx.playerUnit then return "nil" end
        local ok, u = pcall(ctx.playerUnit)
        return (ok and u ~= nil) and string.format("%q", tostring(u)) or "nil"
    end

    -- carrier-type ships (the Marshal contact): ASSUMED type names of the DCS carriers / LHAs
    local CARRIER_TYPES = { "cvn", "stennis", "forrestal", "kuznecow", "kuznetsov", "lha", "tarawa", "hermes",
                            "invincible", "essex", "cv_", "vinson", "truman", "lincoln", "washington", "nimitz", "america" }
    function E.isCarrierType(tn)
        tn = tostring(tn or ""):lower()
        for _, k in ipairs(CARRIER_TYPES) do if tn:find(k, 1, true) then return true end end
        return false
    end

    -- { player = {...}, sites = { {id, name, kind, coa, x, y, z, runways, shipHdg, type} } } or nil, why
    function E.readWorld()
        local res = server(string.format(QUERY_SITES, playerUnitId()))
        if type(res) ~= "string" or res == "" then return nil, "No world data (net.dostring_in \"server\" not allowed?)" end
        local w = { sites = {} }
        local byN = {}
        for line in (res .. "\n"):gmatch("([^\n]*)\n") do
            local f = split(line)
            if f[1] == "P" then w.player = parsePlayer(f)
            elseif f[1] == "S" then
                local k = ({ a = "airfield", h = "farp", s = "ship" })[f[3]] or "airfield"
                if k == "ship" and E.isCarrierType(f[9]) then k = "carrier" end
                local s = { n = num(f[2]), kind = k, coa = num(f[4]) or 0, x = num(f[5]), y = num(f[6]) or 0, z = num(f[7]),
                            shipHdg = num(f[8]), type = f[9], abId = num(f[10]), name = f[11] or "", runways = {} }
                s.id = s.name
                byN[s.n] = s
                w.sites[#w.sites + 1] = s
            elseif f[1] == "R" then
                local s = byN[num(f[2])]
                if s then s.runways[#s.runways + 1] = { course = num(f[3]), length = num(f[4]), x = num(f[5]), z = num(f[6]) } end
            end
        end
        return w
    end

    function E.readWx(name)
        local res = server(string.format(QUERY_WX, name))
        local f = split(tostring(res or ""))
        if f[1] ~= "W" then return nil end
        local wx, wz = num(f[2]) or 0, num(f[3]) or 0
        return { windKt = math.sqrt(wx * wx + wz * wz) * MPS_TO_KTS, windFrom = (math.deg(math.atan2(wz, wx)) + 180) % 360,
                 elev = num(f[4]) or 0, pa = num(f[5]) or 101325, g2t = num(f[6]) or 0, lat = num(f[7]), lon = num(f[8]),
                 x = num(f[9]), z = num(f[10]), shipHdg = num(f[11]) }
    end

    function E.readPlayer(siteName)
        local res = server(string.format(QUERY_PLAYER, playerUnitId(), siteName and string.format("%q", siteName) or "nil"))
        if type(res) ~= "string" then return nil end
        local pl, q
        for line in (res .. "\n"):gmatch("([^\n]*)\n") do
            local f = split(line)
            if f[1] == "P" then pl = parsePlayer(f)
            elseif f[1] == "Q" then q = { x = num(f[2]), z = num(f[3]) } end
        end
        if pl then pl.site = q end
        return pl
    end

    ------------------------------------------------------------
    -- ATC contact (hook_dev's tracker): field-name match, carrier via Marshal
    ------------------------------------------------------------
    local function norm(s)
        s = tostring(s or ""):lower():gsub("[%c%p%s]+", " ")   -- bytes >= 128 (other languages) stay
        return (s:gsub("^ +", ""):gsub(" +$", ""))
    end
    E.norm = norm
    function E.nameMatch(field, name)
        local a, b = norm(field), norm(name)
        if a == "" or b == "" then return false end
        if a == b then return true end
        local function within(x, y)                 -- x as whole words inside y
            local s, e = (" " .. y .. " "):find(" " .. x .. " ", 1, true)
            return s ~= nil
        end
        if within(a, b) or within(b, a) then return true end
        local fa, fb = a:match("^(%S+)"), b:match("^(%S+)")
        return fa ~= nil and fa == fb and #fa >= 4
    end

    function E.contact()
        if not ctx.atcContact then return nil end
        local ok, c = pcall(ctx.atcContact)
        return (ok and type(c) == "table") and c or nil
    end

    -- does the contact allow vectors to site { abId, name, kind }? (hook_dev's ATCContact.lua v1.21:
    -- .id = the airbase id it resolved, -1 = heard but no airbase matched; then the name, and a
    -- carrier contact enables any carrier-type ship)
    function E.contactFor(site, c)
        c = c or E.contact()
        if not c or not site then return false end
        local id = tonumber(c.id)
        if id and id > 0 then return site.abId ~= nil and site.abId == id end
        -- v1.54: a ship / carrier contact with no ship yet - any ship can still be picked (the pick binds it)
        if c.kind == "carrier" or c.kind == "ship" then
            return (site.kind == "ship" or site.kind == "carrier") and site.abId ~= nil
        end
        local field = c.field or c.name or c.raw
        return field ~= nil and E.nameMatch(field, site.name)
    end

    ------------------------------------------------------------
    -- Availability and the destination list
    ------------------------------------------------------------
    local probe = { at = -1e9, ok = nil, why = nil }
    function E.available()
        if ctx.inMission and not ctx.inMission() then return false, "Not in a mission" end
        if ctx.isOwn then
            local ok, own = pcall(ctx.isOwn)
            if ok and not own then return false, "Divert and vectors need single player or your own server" end
        end
        local t = now()
        if probe.ok == nil or t - probe.at > 10 then
            probe.at = t
            probe.ok = server("return 'ok'") == "ok"
            probe.why = (not probe.ok) and "No world data - allow \"server\" in net.allow_dostring_in (autoexec.cfg)" or nil
        end
        return probe.ok, probe.why
    end

    local cache = { sites = nil, world = nil }

    -- the copilot's list: airfields of our coalition; ships and FARPs of ours and neutral ones
    function E.destinations(max)
        local okA, why = E.available()
        if not okA then return nil, why end
        local w, err = E.readWorld()
        if not w then return nil, err end
        if not w.player then return nil, "No player aircraft" end
        local p, coa = w.player.p, w.player.coa
        local decl = E.magVarAt(w.player.lat, w.player.lon)
        local c = E.contact()
        local list = {}
        for _, s in ipairs(w.sites) do
            local want = (s.kind == "airfield" and s.coa == coa) or (s.kind ~= "airfield" and (s.coa == coa or s.coa == 0))
            if want and s.x then
                local d = V.dist(p, s)
                s.distNm = d / V.NM
                -- ASSUMED: grid ~ true near the aircraft for the list bearing (the planner uses the field's own g2t)
                s.brg = (V.brg(p, s) - decl) % 360
                s.atc = E.contactFor(s, c)
                list[#list + 1] = s
            end
        end
        table.sort(list, function(a, b) return a.distNm < b.distNm end)
        cache.sites, cache.world = {}, w
        local out = {}
        for i = 1, math.min(max or 10, #list) do
            local s = list[i]
            cache.sites[s.id] = s
            out[i] = { id = s.id, name = s.name, kind = s.kind, distNm = s.distNm, brg = s.brg, atc = s.atc }
        end
        for _, s in ipairs(list) do cache.sites[s.id] = cache.sites[s.id] or s end
        return out
    end

    local function siteFor(id)
        if not (cache.sites and cache.sites[id]) then E.destinations(1000) end
        return cache.sites and cache.sites[id] or nil
    end

    -- runway choice: "07" per runway end (sorted; the length added when two ends share a number),
    -- wind = true on the one most into a wind of 3 kt or more. {} for ships / FARPs / no data.
    function E.runwayList(site, wx)
        if site.kind ~= "airfield" then return {} end
        local s = { kind = site.kind, x = site.x, z = site.z, runways = site.runways, windFrom = wx.windFrom, windKt = wx.windKt }
        local ends = V.runwayEnds(s)
        if #ends == 0 or ends[1].pad then return {}, ends end
        local decl = E.magVarAt(wx.lat, wx.lon)
        local best = wx.windKt >= 3 and V.pickRunway(ends, wx.windFrom, wx.windKt, nil) or nil
        local list, count = {}, {}
        for i, e in ipairs(ends) do
            local n = V.rwyNumber(e, wx.g2t, decl)
            list[#list + 1] = { i = i, n = n, e = e }
            count[n] = (count[n] or 0) + 1
        end
        table.sort(list, function(a, b) if a.n ~= b.n then return a.n < b.n end return a.i < b.i end)
        local out = {}
        for _, it in ipairs(list) do
            local name = string.format("%02d", it.n)
            if count[it.n] > 1 then name = name .. string.format(" %dft", math.floor(it.e.len * M_TO_FT / 100 + 0.5) * 100) end
            out[#out + 1] = { name = name, hdg = V.toMag(it.e.hdg, wx.g2t, decl), wind = (it.e == best) or nil, e = it.e }
        end
        return out, ends
    end

    function E.runways(id)
        local site = siteFor(id)
        if not site then return {} end
        local wx = E.readWx(site.name)
        if not wx then return {} end
        local list = E.runwayList(site, wx)
        local out = {}
        for i, r in ipairs(list) do out[i] = { name = r.name, hdg = r.hdg, wind = r.wind } end
        return out
    end

    ------------------------------------------------------------
    -- Divert: the strip-map diversion text (present position -> the site), as the copilot sends it
    ------------------------------------------------------------
    local function clean(s) return (tostring(s or ""):gsub("[,\n\r\1]", " ")) end
    function E.divertText(id)
        local okA, why = E.available()
        if not okA then return nil, why end
        local site = siteFor(id)
        if not site then return nil, "Unknown destination" end
        local w = cache.world
        local pl = E.readPlayer(site.name) or (w and w.player)
        if not pl then return nil, "No player aircraft" end
        local dest = pl.site or site
        local wx = E.readWx(site.name) or {}
        local gs = math.sqrt(pl.vel.x ^ 2 + pl.vel.z ^ 2) * MPS_TO_KTS
        local t = (now() + ((mission() and tonumber(mission().start_time)) or 0)) % 86400
        local fix = string.format("FIX %02d:%02d", math.floor(t / 3600), math.floor((t % 3600) / 60))
        local lines = { "g," .. clean(pl.group ~= "" and pl.group or "Divert") }
        if theatre() then lines[#lines + 1] = "t," .. clean(theatre()) end
        lines[#lines + 1] = "f," .. fix
        lines[#lines + 1] = string.format("w,1,%.0f,%.0f,%.6f,%.6f,%.0f,0,%s", pl.p.x, pl.p.z, pl.lat or 0, pl.lon or 0, pl.p.y or 0, fix)
        lines[#lines + 1] = string.format("w,2,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s", dest.x, dest.z, wx.lat or 0, wx.lon or 0,
            site.y or 0, gs >= 40 and gs or 0, clean(site.name):sub(1, 24))
        log(string.format("divert strip map: %s to %s", fix, site.name))
        -- v1.54 (Toni, 27 Dec): the divert choice names the station of a call with none ("PLAYER: , 016, inbound")
        E.lastDivert = { abId = site.abId, name = site.name, kind = site.kind }
        if ctx.bindShip then pcall(ctx.bindShip, site) end    -- v1.54: Divert after the call binds the ship contact
        return table.concat(lines, "\n")
    end

    ------------------------------------------------------------
    -- Vectors
    ------------------------------------------------------------
    function E.active()
        if not V.on then return nil end
        return { id = V.id, name = V.name, runway = V.rwName }
    end

    function E.status()
        if not V.on then return nil end
        return string.format("Vectors: %s %s%s", tostring(V.name), V.rw.pad and "appr " or "rwy ", tostring(V.rwName))
            .. (V.lastHdg and string.format(", heading %03d", V.lastHdg) or "")
    end

    function V.stop(why, voice)
        if not V.on then return end
        V.on = false
        if voice then V.say({ "atc_off" }, "Vectors discontinued" .. (why and (" (" .. why .. ")") or ""))
        else log("vectors stopped" .. (why and (" - " .. why) or "")) end
        V.stopWhy = why
    end

    -- Cancel vectors (the strip-map button) also ends the ATC contact (Toni, 1 Dec: the contact
    -- holds "until landing, cancel, or a new inbound elsewhere"); a new request needs a new contact
    function E.cancel()
        if not V.on then return "Vectors are not on" end
        V.stop(nil, true)
        if ctx.atcClear then pcall(ctx.atcClear, "cancel") end
        return "Vectors discontinued"
    end

    -- id = destination id, runway = a name from E.runways(id), or nil (into wind / ship heading)
    function E.request(id, runway)
        local okA, why = E.available()
        if not okA then return false, why end
        local site = siteFor(id)
        if not site then return false, "Unknown destination" end
        if ctx.bindShip then pcall(ctx.bindShip, site) end    -- v1.54: a ship contact with no ship yet takes this one
        if not E.contactFor(site) then return false, E.NO_CONTACT end
        local pl = E.readPlayer(site.name)
        if not pl then return false, "No player aircraft" end
        if not pl.inAir then return false, "Vectors only in the air" end
        local wx = E.readWx(site.name)
        if not wx then return false, "No data for " .. tostring(site.name) end
        if site.kind ~= "airfield" then                 -- the ship / FARP where it is now
            site.x, site.z = wx.x or site.x, wx.z or site.z
            site.shipHdg = wx.shipHdg or site.shipHdg
            if site.kind == "farp" then site.shipHdg = nil end
        end
        local decl = E.magVarAt(wx.lat, wx.lon)
        local list, ends = E.runwayList(site, wx)
        local rw
        if runway and #list > 0 then
            for _, r in ipairs(list) do if r.name == runway then rw = r.e end end
            if not rw then return false, "Pick a runway again" end
        else
            local s = { kind = site.kind, x = site.x, z = site.z, runways = site.runways,
                        windFrom = wx.windFrom, windKt = wx.windKt, shipHdg = (site.kind == "ship" or site.kind == "carrier") and site.shipHdg or nil }
            ends = ends or V.runwayEnds(s)
            if #ends == 0 then return false, "No runway data for " .. tostring(site.name) end
            rw = ends[1].pad and ends[1] or V.pickRunway(ends, wx.windFrom, wx.windKt, pl.p)
        end
        V.on = false
        V.g2t, V.decl = wx.g2t, decl
        V.rw, V.elevFt, V.id, V.name, V.site = rw, wx.elev * M_TO_FT, site.id, site.name, site
        V.moving = site.kind ~= "airfield"
        V.qfe = math.floor((wx.pa or 101325) / 100 + 0.5)
        V.pts, V.kind = V.plan(rw, pl.p)
        V.leg, V.lastHdg, V.lastCall, V.seenAt = 1, nil, -1e9, now()
        V.descended, V.climbed, V.icptSaid, V.stopWhy = false, false, nil, nil
        V.rwName = rw.pad and string.format("%03d", V.rwyNumber(rw) * 10) or string.format("%02d", V.rwyNumber(rw))
        V.on = true
        local dirP, dirT = V.dirPieces(rw)
        local pieces = { rw.pad and "atc_vectors_pad" or "atc_vectors" }
        for _, x in ipairs(dirP) do pieces[#pieces + 1] = x end
        local qP, qT = V.qfeParts(V.qfe, E.qfeInMm())    -- v1.23: mmHg (Metric / Mi-8)
        pieces[#pieces + 1] = "/"; pieces[#pieces + 1] = "atc_qfe"
        for _, x in ipairs(qP) do pieces[#pieces + 1] = x end
        V.intro = { pieces = pieces, text = string.format("Vectors for a three mile final, %s, QFE %s", dirT, qT) }
        log(string.format("vectors %s %s (grid %.0f, %s), elev %.0f ft, wind %.0f/%.0f kt, QFE %d",
            tostring(site.name), dirT, rw.hdg, V.kind, V.elevFt, wx.windFrom, wx.windKt, V.qfe))
        V.lastPoll = now()
        V.service(true, pl)
        return true, string.format("Vectors to %s, %s", tostring(site.name), dirT)
    end

    -- one step with a player sample pl = { p, vel, nose, inAir, site }
    function V.service(first, pl)
        if not V.on then return end
        local t = now()
        if not pl then
            if t - (V.seenAt or t) > V.LOST_S then V.stop("no aircraft") end
            return
        end
        V.seenAt = t
        if not pl.inAir then V.stop("on the ground"); return end
        if not first and ctx.atcContact and not E.contactFor(V.site) then
            V.stop("no ATC contact", true); return
        end
        if V.moving and pl.site and V.rw.pad then      -- a ship moved: move the plan with it
            local dx, dz = pl.site.x - V.rw.thr.x, pl.site.z - V.rw.thr.z
            if math.sqrt(dx * dx + dz * dz) >= V.SHIP_MOVE_M then
                V.rw.thr = { x = pl.site.x, z = pl.site.z }
                for _, pt in ipairs(V.pts or {}) do pt.p = { x = pt.p.x + dx, z = pt.p.z + dz } end
            end
        end
        local p, vel = pl.p, pl.vel
        local gs = math.sqrt(vel.x * vel.x + vel.z * vel.z)
        local nose = pl.nose
        local track = gs > 5 and (math.deg(math.atan2(vel.z, vel.x)) + 360) % 360 or nose or 0
        nose = nose or track
        local drift = gs > 30 and math.max(-25, math.min(25, V.angDiff(track, nose))) or 0
        local NM = V.NM
        local leg = V.pts[V.leg]
        local function legCourse(i)
            local from = i > 1 and V.pts[i - 1].p or nil
            return from and V.brg(from, V.pts[i].p) or nil
        end
        local want, legChanged
        for _ = 1, #V.pts do
            leg = V.pts[V.leg]
            local course = legCourse(V.leg) or V.brg(p, leg.p)
            local toGo = V.dist(p, leg.p)
            local along = toGo * math.cos(math.rad(V.angDiff(course, V.brg(p, leg.p))))
            local nxt = V.pts[V.leg + 1]
            if leg.tag == "fap" then
                local a, c = V.toRwy(V.rw, p)
                if a <= V.FAP_NM then
                    if math.abs(c) <= 1 and math.abs(V.angDiff(V.rw.hdg, track)) <= 45 then
                        local dirP, dirT = V.dirPieces(V.rw)
                        local pieces = { V.rw.pad and "atc_final_pad" or "atc_final" }
                        for _, x in ipairs(dirP) do pieces[#pieces + 1] = x end
                        pieces[#pieces + 1] = "/"; pieces[#pieces + 1] = "atc_complete"
                        V.say(pieces, string.format("Three miles final, %s. Vectors complete.", dirT))
                        V.on, V.stopWhy = false, "complete"
                        return
                    end
                    V.pts, V.kind = V.plan(V.rw, p)
                    V.leg, legChanged = 1, true
                    log("vectors - missed the final approach point, re-planned (" .. V.kind .. ")")
                else
                    break
                end
            else
                local lead = 0
                if nxt then
                    local turn = math.abs(V.angDiff(course, V.brg(leg.p, nxt.p)))
                    local r = gs / math.rad(3)
                    lead = r * math.tan(math.rad(math.min(turn, 150) / 2)) + gs * 4
                end
                if along <= math.min(lead, 3 * NM) or along <= 0 then
                    V.leg, legChanged = V.leg + 1, true
                else
                    break
                end
            end
        end
        leg = V.pts[V.leg]
        local course = legCourse(V.leg)
        if course and V.leg > 1 then
            local from = V.pts[V.leg - 1].p
            local b = V.brg(from, p)
            local xtk = V.dist(from, p) * math.sin(math.rad(V.angDiff(course, b)))
            if math.abs(xtk) > 3 * NM and leg.tag ~= "fap" then
                V.pts, V.kind = V.plan(V.rw, p)
                V.leg, legChanged = 1, true
                log("vectors - well off the leg, re-planned (" .. V.kind .. ")")
                leg = V.pts[1]
                want = V.brg(p, leg.p)
            else
                want = course - math.max(-V.ICPT_DEG, math.min(V.ICPT_DEG, xtk / NM * V.GAIN_DEG_PER_NM))
            end
        else
            want = V.brg(p, leg.p)
        end
        local final = leg.tag == "fap"
        local step = final and 5 or 10
        local raw = V.toMag(want + drift)
        local hdg = math.floor(raw / step + 0.5) * step % 360
        if hdg == 0 then hdg = 360 end
        local pieces, text = {}, nil
        local gap = legChanged and V.LEG_GAP_S or V.GAP_S
        local off = V.lastHdg and math.abs(V.angDiff(V.lastHdg, raw)) or 999
        local turning = V.lastHdg and math.abs(V.angDiff(V.toMag(nose), V.lastHdg)) > 10
        local change = off >= step and (not turning or off >= 30 or legChanged)
        if first or (change and t - V.lastCall >= gap) then
            local turn = V.angDiff(V.toMag(nose), hdg)
            local word = math.abs(turn) < 5 and "fly" or (turn > 0 and "right" or "left")
            pieces = { word == "fly" and "atc_fly_heading" or ("atc_turn_" .. word) }
            for _, x in ipairs(V.digits(hdg, 3)) do pieces[#pieces + 1] = x end
            text = (word == "fly" and "Fly heading " or ("Turn " .. word .. " heading ")) .. string.format("%03d", hdg)
            if leg.tag == "join" and V.leg > 1 and V.pts[V.leg - 1].tag == "w" and V.icptSaid ~= V.pts[V.leg] then
                pieces[#pieces + 1] = "atc_intercept"; text = text .. " to intercept final"
                V.icptSaid = V.pts[V.leg]
            end
            V.lastHdg, V.lastCall = hdg, t
        end
        local above = (p.y or 0) * M_TO_FT - V.elevFt - V.GATE_FT
        local remain = V.dist(p, leg.p)
        for i = V.leg + 1, #V.pts do remain = remain + V.dist(V.pts[i - 1].p, V.pts[i].p) end
        local altPiece, altText
        if not V.descended and above > V.ALT_TOL_FT and remain / NM <= above / V.DESCENT_FT_PER_NM + 3 then
            V.descended, altPiece, altText = true, "atc_descend", "Descend to 1,000 feet."
        elseif not V.climbed and above < -V.ALT_TOL_FT then
            V.climbed, altPiece, altText = true, "atc_climb", "Climb to 1,000 feet."
        end
        if altPiece then
            if #pieces > 0 then pieces[#pieces + 1] = "/" end
            pieces[#pieces + 1] = altPiece
            text = text and (text .. ". " .. altText) or altText
        end
        if first and V.intro then
            local all = {}
            for _, x in ipairs(V.intro.pieces) do all[#all + 1] = x end
            if #pieces > 0 then all[#all + 1] = "/" end
            for _, x in ipairs(pieces) do all[#all + 1] = x end
            pieces, text = all, V.intro.text .. (text and (". " .. text) or "")
            V.intro = nil
        end
        if text then V.say(pieces, text) end
    end

    function E.frame()
        if not V.on then return end
        local t = now()
        if t - (V.lastPoll or -1e9) < V.POLL_S then return end
        V.lastPoll = t
        if ctx.inMission and not ctx.inMission() then V.stop("mission stopped"); return end
        local ok, err = pcall(function() V.service(false, E.readPlayer(V.moving and V.name or nil)) end)
        if not ok then log("vectors error: " .. tostring(err)) end
    end

    function E.reset()
        V.on, V.intro, V.stopWhy = false, nil, nil
        cache.sites, cache.world = nil, nil
        probe.ok = nil
    end

    return E
end
