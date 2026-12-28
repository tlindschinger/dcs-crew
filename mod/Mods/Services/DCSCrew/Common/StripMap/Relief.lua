----------------------------------------------------------------
-- Relief.lua  (DCSCrew v1.53, Toni 27 Dec) - terrain samples for the strip map's relief map.
-- For a map with no MBTiles file (or "Terrain relief" chosen on DCS Options > Special), the hook
-- reads DCS's own terrain along the route and the StripMap helper draws a shaded-relief map from it
-- (stripmap.py --relief, relief.py). The terrain module answers in the hook (v1.52 probe, Toni's
-- PC: GetHeight / GetSurfaceType yes, 10,000 calls of each in 7 ms).
--   grid    lat / lon, the route's box + MARGIN_KM on each side (30 km: the widest strip and its corners); spacing so that the grid has at
--           most MAX_POINTS points (never finer than MIN_STEP_M)
--   x / z   Terrain.convertLatLonToMeters on a coarse lattice (every COARSE-th point), bilinear
--           in between (the projection is smooth over a few km)
--   work    sliced: step(budget_s) samples until budget_s of Lua time is used (2 ms a frame)
--   file    "DCSRLF1\n", a header line "lat0 lon0 dlat dlon nlat nlon theatre\n", then per point
--           (rows south to north, each west to east) int16 little-endian height (m) + uint8 class:
--           0 land, 1 sea / lake / shallow water, 2 river
--   cache   the same box and spacing again (Rebuild, the next leg map) reuses the file
--   places  (v1.53, Toni 27 Dec) relief_<key>.txt beside it: towns from the map's Map\towns.lua (read as
--           text, not run: ["NAME"] = { latitude = .., longitude = .., display_name = _("..")} - the format
--           of Toni's Caucasus, Syria, Nevada and Marianas WWII files, 22-1,759 entries) and
--           airfields from Terrain.GetTerrainConfig('Airdromes') with their runways (getRunwayList:
--           edge1x / edge1y / edge2x / edge2y - the keys seen in Toni's log), inside the grid:
--             T|lat|lon|name     A|lat|lon|name     R|lat1|lon1|lat2|lon2
-- ASSUMED (not tested in DCS): convertLatLonToMeters(lat, lon) returns x, z and convertMetersToLatLon(x, z)
-- returns lat, lon (as ClientWorld uses them); towns.lua in <DCS>\Mods\terrains\<theatre>\Map\.
----------------------------------------------------------------
return function(ctx)
    local R = {}
    R.MARGIN_KM, R.MAX_POINTS, R.MIN_STEP_M, R.COARSE = 30, 400000, 150, 8
    local log = ctx.log or function() end

    local function terrain()
        local T = rawget(_G, "Terrain")
        if type(T) ~= "table" then
            local ok, m = pcall(require, "terrain")
            T = ok and type(m) == "table" and m or nil
        end
        return T
    end
    R.terrain = terrain

    local CLASS = { land = 0, sea = 1, lake = 1, shallow_water = 1, water = 1, river = 2 }
    local function classify(s)
        if s == nil then return 0 end
        local v = CLASS[s]
        if v then return v end
        if type(s) == "string" then
            local l = s:lower()
            v = (l:find("sea") or l:find("lake") or l:find("water")) and 1 or (l:find("river") and 2) or 0
        elseif type(s) == "number" then
            v = (s == 2 or s == 3) and 1 or 0
        else
            v = 0
        end
        CLASS[s] = v
        return v
    end
    R.classify = classify

    -- the grid for a list of { lat, lon } points
    function R.grid(pts)
        local la0, la1, lo0, lo1 = 90, -90, 180, -180
        for _, p in ipairs(pts) do
            la0, la1 = math.min(la0, p.lat), math.max(la1, p.lat)
            lo0, lo1 = math.min(lo0, p.lon), math.max(lo1, p.lon)
        end
        local mid = math.rad((la0 + la1) / 2)
        local mLat = R.MARGIN_KM / 111.32
        local mLon = R.MARGIN_KM / (111.32 * math.max(0.2, math.cos(mid)))
        la0, la1, lo0, lo1 = la0 - mLat, la1 + mLat, lo0 - mLon, lo1 + mLon
        local hKm = (la1 - la0) * 111.32
        local wKm = (lo1 - lo0) * 111.32 * math.cos(mid)
        local step = math.max(R.MIN_STEP_M, math.sqrt(hKm * wKm * 1e6 / R.MAX_POINTS))
        local dlat = step / 111320
        local dlon = step / (111320 * math.max(0.2, math.cos(mid)))
        local nlat = math.floor((la1 - la0) / dlat) + 1
        local nlon = math.floor((lo1 - lo0) / dlon) + 1
        return { lat0 = la0, lon0 = lo0, dlat = dlat, dlon = dlon, nlat = nlat, nlon = nlon, step = step }
    end

    function R.key(g, theatre)
        return string.format("%s_%.3f_%.3f_%d_%d_%.0f", (tostring(theatre or ""):gsub("[^%w]", "")),
            g.lat0, g.lon0, g.nlat, g.nlon, g.step)
    end

    -- v1.53: towns.lua text -> { {name, lat, lon} }
    function R.parseTowns(text)
        local out = {}
        -- names can hold the other quote ("KRASNAYA POL'ANA"), so each quote kind separately
        local function scan(q)
            for name, body in tostring(text or ""):gmatch("%[%s*" .. q .. "(.-)" .. q .. "%s*%]%s*=%s*(%b{})") do
                local lat = tonumber(body:match("latitude%s*=%s*(%-?[%d%.]+)"))
                local lon = tonumber(body:match("longitude%s*=%s*(%-?[%d%.]+)"))
                local disp = body:match('display_name%s*=%s*_%(%s*"(.-)"%s*%)') or body:match("display_name%s*=%s*_%(%s*'(.-)'%s*%)") or name
                if lat and lon then out[#out + 1] = { name = disp, lat = lat, lon = lon } end
            end
        end
        scan('"'); scan("'")
        return out
    end
    local function nameCase(s)
        s = tostring(s or ""):gsub("[|\r\n]", " ")
        if not s:find("%l") then s = s:lower():gsub("(%a)([%w']*)", function(a, b) return a:upper() .. b end) end
        return s
    end
    -- v1.53: write relief_<key>.txt (towns, airfields, runways inside the grid); returns the count.
    -- townsPath: the map's towns.lua (StripMap finds it as the R1155 finds Radio.lua), or nil
    function R.writePlaces(job, townsPath)
        local g, T = job.g, job.T or terrain()
        local la1, lo1 = g.lat0 + (g.nlat - 1) * g.dlat, g.lon0 + (g.nlon - 1) * g.dlon
        local function inside(lat, lon) return lat >= g.lat0 and lat <= la1 and lon >= g.lon0 and lon <= lo1 end
        local lines, nT, nA = {}, 0, 0
        local th = tostring(job.theatre or "")
        do
            local f = townsPath and io.open(townsPath, "r")
            if f then
                local txt = f:read("*a"); f:close()
                for _, t in ipairs(R.parseTowns(txt)) do
                    if inside(t.lat, t.lon) then
                        lines[#lines + 1] = string.format("T|%.6f|%.6f|%s", t.lat, t.lon, nameCase(t.name)); nT = nT + 1
                    end
                end
            else
                log("strip map: relief - no towns list for " .. th .. " (Map\\towns.lua)")
            end
        end
        local function ll(x, z)
            if not (T and T.convertMetersToLatLon) then return nil end
            local ok, a, b = pcall(T.convertMetersToLatLon, x, z)
            if ok and tonumber(a) and tonumber(b) then return tonumber(a), tonumber(b) end
        end
        local okA, ads = false, nil
        if T and T.GetTerrainConfig then okA, ads = pcall(T.GetTerrainConfig, "Airdromes") end
        for _, a in pairs(okA and type(ads) == "table" and ads or {}) do
            local rp = type(a) == "table" and a.reference_point
            if rp and tonumber(rp.x) and tonumber(rp.y) and a.abandoned ~= true then
                local lat, lon = ll(tonumber(rp.x), tonumber(rp.y))
                if lat and inside(lat, lon) then
                    lines[#lines + 1] = string.format("A|%.6f|%.6f|%s", lat, lon,
                        nameCase(a.display_name or (a.names and a.names.en) or a.id or "")); nA = nA + 1
                    local raw = nil
                    if T.getRunwayList and a.roadnet then
                        local ok, r = pcall(T.getRunwayList, a.roadnet); if ok and type(r) == "table" then raw = r end
                    end
                    for _, r in pairs(raw or {}) do
                        local x1, z1 = tonumber(type(r) == "table" and r.edge1x), tonumber(type(r) == "table" and r.edge1y)
                        local x2, z2 = tonumber(type(r) == "table" and r.edge2x), tonumber(type(r) == "table" and r.edge2y)
                        if x1 and z1 and x2 and z2 then
                            local a1, b1 = ll(x1, z1); local a2, b2 = ll(x2, z2)
                            if a1 and a2 then lines[#lines + 1] = string.format("R|%.6f|%.6f|%.6f|%.6f", a1, b1, a2, b2) end
                        end
                    end
                end
            end
        end
        local path = job.path:gsub("%.bin$", ".txt")
        local f = io.open(path, "w")
        if not f then return 0 end
        f:write(table.concat(lines, "\n"), "\n"); f:close()
        log(string.format("strip map: relief - %d town(s), %d airfield(s) on the map", nT, nA))
        return nT + nA
    end

    -- a job: path = the .bin to write; returns nil, why when the terrain can't be read
    function R.start(pts, theatre, dir)
        local T = terrain()
        if not (T and T.GetHeight and T.GetSurfaceType and T.convertLatLonToMeters) then
            return nil, "the terrain module can't be read here"
        end
        if #pts < 2 then return nil, "no route" end
        local g = R.grid(pts)
        local path = dir .. "relief_" .. R.key(g, theatre) .. ".bin"
        local job = { g = g, path = path, theatre = theatre, T = T, row = 0, col = 0, out = {}, n = 0,
                      coarse = {}, done = false, t0 = os.clock(), used = 0 }
        if lfs and lfs.attributes(path, "mode") == "file" then
            job.done, job.cached = true, true
            log(string.format("strip map: relief - terrain samples cached (%s)", path:match("([^\\/]+)$")))
        else
            log(string.format("strip map: relief - reading the terrain, %d x %d points every %.0f m", g.nlon, g.nlat, g.step))
        end
        return job
    end

    -- x, z of grid point (r, c) from the coarse lattice
    local function xz(job, r, c)
        local K, T, g = R.COARSE, job.T, job.g
        local function at(rr, cc)
            local key = rr * 100000 + cc
            local v = job.coarse[key]
            if not v then
                local lat, lon = g.lat0 + rr * g.dlat, g.lon0 + cc * g.dlon
                local ok, x, z = pcall(T.convertLatLonToMeters, lat, lon)
                v = { ok and tonumber(x) or 0, ok and tonumber(z) or 0 }
                job.coarse[key] = v
            end
            return v
        end
        local r0, c0 = math.floor(r / K) * K, math.floor(c / K) * K
        local fr, fc = (r - r0) / K, (c - c0) / K
        local a, b, cc, d = at(r0, c0), at(r0, c0 + K), at(r0 + K, c0), at(r0 + K, c0 + K)
        local x = (a[1] * (1 - fc) + b[1] * fc) * (1 - fr) + (cc[1] * (1 - fc) + d[1] * fc) * fr
        local z = (a[2] * (1 - fc) + b[2] * fc) * (1 - fr) + (cc[2] * (1 - fc) + d[2] * fc) * fr
        return x, z
    end
    R.xz = xz

    local char, floor = string.char, math.floor
    local function rec(h, cls)
        h = floor((tonumber(h) or 0) + 0.5)
        if h < -500 then h = -500 elseif h > 9000 then h = 9000 end
        if h < 0 then h = h + 65536 end
        return char(h % 256, floor(h / 256), cls)
    end
    R.rec = rec

    -- sample until budget_s of Lua time is used; true when the file is written
    function R.step(job, budget_s)
        if job.done then return true end
        local g, T = job.g, job.T
        local GH, GS = T.GetHeight, T.GetSurfaceType
        local t1 = os.clock() + (budget_s or 0.002)
        local out = job.out
        while job.row < g.nlat do
            local x, z = xz(job, job.row, job.col)
            local okH, h = pcall(GH, x, z)
            local okS, s = pcall(GS, x, z)
            out[#out + 1] = rec(okH and h or 0, okS and classify(s) or 0)
            job.col = job.col + 1
            if job.col >= g.nlon then job.col, job.row = 0, job.row + 1 end
            job.n = job.n + 1
            if job.n % 64 == 0 and os.clock() > t1 then break end
        end
        job.used = job.used + math.max(0, os.clock() - (t1 - (budget_s or 0.002)))
        if job.row < g.nlat then return false end
        local tmp = job.path .. ".tmp"
        local f = io.open(tmp, "wb")
        if not f then job.done, job.err = true, "could not write " .. tmp; return true end
        f:write("DCSRLF1\n")
        f:write(string.format("%.9f %.9f %.9f %.9f %d %d %s\n", g.lat0, g.lon0, g.dlat, g.dlon, g.nlat, g.nlon,
            (tostring(job.theatre or ""):gsub("%s", "_"))))
        local CH = 4096
        for i = 1, #out, CH do f:write(table.concat(out, "", i, math.min(#out, i + CH - 1))) end
        f:close()
        os.remove(job.path)
        os.rename(tmp, job.path)
        job.out, job.done = nil, true
        log(string.format("strip map: relief - %d terrain samples in %.2f s of Lua time (%.1f s on the clock)",
            job.n, job.used, os.clock() - job.t0))
        return true
    end

    -- v1.54 (Toni, 27 Dec): DCS charts (charts.py) - a lat / lon grid over the route (the relief box) with
    -- its DCS map metres: charts_<key>.geo = "DCSGEO1" / "lat0 lon0 lat1 lon1 nlat nlon theatre" / nlat * nlon
    -- lines "x z" (rows south to north). Written once per box; returns the path, or nil, why.
    R.GEO_N = 24
    function R.writeGeo(pts, theatre, dir)
        local T = terrain()
        if not (T and T.convertLatLonToMeters) then return nil, "the terrain module can't be read here" end
        if #pts < 2 then return nil, "no route" end
        local g = R.grid(pts)
        local la1 = g.lat0 + (g.nlat - 1) * g.dlat
        local lo1 = g.lon0 + (g.nlon - 1) * g.dlon
        local path = dir .. "charts_" .. R.key(g, theatre) .. ".geo"
        if lfs and lfs.attributes(path, "mode") == "file" then return path end
        local n, out = R.GEO_N, { "DCSGEO1", string.format("%.6f %.6f %.6f %.6f %d %d %s", g.lat0, g.lon0, la1, lo1,
            R.GEO_N, R.GEO_N, (tostring(theatre or ""):gsub("%s", ""))) }
        for i = 0, n - 1 do
            for j = 0, n - 1 do
                local lat = g.lat0 + (la1 - g.lat0) * i / (n - 1)
                local lon = g.lon0 + (lo1 - g.lon0) * j / (n - 1)
                local ok, x, z = pcall(T.convertLatLonToMeters, lat, lon)
                if not ok or not tonumber(x) or not tonumber(z) then return nil, "convertLatLonToMeters failed" end
                out[#out + 1] = string.format("%.1f %.1f", x, z)
            end
        end
        local f = io.open(path, "w")
        if not f then return nil, "can't write " .. path end
        f:write(table.concat(out, "\n"), "\n"); f:close()
        return path
    end

    return R
end
