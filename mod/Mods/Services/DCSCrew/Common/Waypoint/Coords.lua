----------------------------------------------------------------
-- Common\Waypoint\Coords.lua  v1.0 (DCSCrew v1.24) - coordinate text -> position
-- Plain Lua 5.1, no DCS calls (the map conversions are done by the caller, Waypoint.lua),
-- so the same file works in the hook, the mission and the client sandbox, and offline.
--
-- C.parse(text) -> r or nil, why
--   Reads the F10 map Alt+click copy block (every format at once, Toni 13 Dec, Germany):
--     Metric: X-00210739 Z-00717980
--     Lat Long Standard: N 52°17'15"   E  9°56'12"
--     Lat Long Precise: N 52°17'15.68"   E  9°56'12.78"
--     Lat Long Decimal Minutes: N 52°17.261'   E  9°56.213'
--     MGRS GRID: 32 U NC 63903 93450
--     Altitude: 81 m / 267 feet
--   with or without the line breaks (a one-line edit box may join the lines), any single line
--   of it, and hand-typed forms: N4155.2 E04151.5, N41 55.2 E41 51.5, 41 55 12N 41 51 30E,
--   52.2877 9.9369, -33.95 151.18, 32U NC 63903 93450, 32UNC6390393450, x -210739 z -717980.
--   Picks: the Metric line (DCS's own x / z: exact on every map, no conversion), then lat / long
--   Precise, Decimal minutes, Standard (most to least precise), then MGRS. Altitude -> elev (m).
--   Text before the coordinates (or after them) that is not a coordinate = the label
--   ("Bridge N4155.2 E04151.5" -> label "Bridge").
--   r = { src = "metric" | "precise" | "dm" | "std" | "ll" | "dd" | "mgrs",
--         x, z (metric only), lat, lon (degrees, + = N / E; MGRS: from the UTM math here),
--         mgrs = "32U NC 63903 93450", elev (m) or nil, label or nil }
-- C.mgrsToLL(zone, band, col, row, e, n, digits) -> lat, lon or nil, why   (WGS84, UTM math)
-- C.utmToLL(zone, south, E, N) / C.llToUTM(lat, lon, zone) -> E, N
-- C.fmtLL(lat, lon) -> "N52°17.261' E009°56.213'"
-- C.gcBearingDist(lat1, lon1, lat2, lon2) -> true bearing (deg), distance (m)
-- C.gridBearingDist(x1, z1, x2, z2) -> grid bearing (deg, DCS x = north), distance (m)
----------------------------------------------------------------
local C = { VERSION = "1.0" }

local floor, abs, sqrt, sin, cos, tan, rad, deg = math.floor, math.abs, math.sqrt, math.sin, math.cos, math.tan, math.rad, math.deg

local function trim(s) return (tostring(s or ""):gsub("^[%s%p]+", ""):gsub("[%s%p]+$", "")) end
-- label: printable ASCII and UTF-8, no control characters, at most 24 characters
local function cleanLabel(s)
    s = tostring(s or ""):gsub("[%c]", " "):gsub("%s+", " ")
    s = s:gsub("^[%s:;,%-=/|]+", ""):gsub("[%s:;,%-=/|]+$", "")
    if s == "" or not s:match("%w") then return nil end
    if #s > 24 then s = s:sub(1, 24):gsub("%s+$", "") end
    return s
end
C.cleanLabel = cleanLabel

------------------------------------------------------------
-- UTM / MGRS (WGS84; Snyder's series - well under a metre inside a zone)
------------------------------------------------------------
local A_WGS, F_WGS, K0 = 6378137.0, 1 / 298.257223563, 0.9996
local E2 = F_WGS * (2 - F_WGS)
local EP2 = E2 / (1 - E2)

local function central(zone) return (zone - 1) * 6 - 180 + 3 end

local function meridianArc(phi)
    local e4, e6 = E2 * E2, E2 * E2 * E2
    return A_WGS * ((1 - E2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * phi
        - (3 * E2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * sin(2 * phi)
        + (15 * e4 / 256 + 45 * e6 / 1024) * sin(4 * phi)
        - (35 * e6 / 3072) * sin(6 * phi))
end

function C.llToUTM(lat, lon, zone)
    zone = zone or (floor((lon + 180) / 6) % 60 + 1)
    local phi, lam = rad(lat), rad(lon - central(zone))
    local sp, cp = sin(phi), cos(phi)
    local N = A_WGS / sqrt(1 - E2 * sp * sp)
    local T = tan(phi) ^ 2
    local Cc = EP2 * cp * cp
    local A = cp * lam
    local M = meridianArc(phi)
    local east = K0 * N * (A + (1 - T + Cc) * A ^ 3 / 6 + (5 - 18 * T + T * T + 72 * Cc - 58 * EP2) * A ^ 5 / 120) + 500000
    local north = K0 * (M + N * tan(phi) * (A * A / 2 + (5 - T + 9 * Cc + 4 * Cc * Cc) * A ^ 4 / 24
        + (61 - 58 * T + T * T + 600 * Cc - 330 * EP2) * A ^ 6 / 720))
    if lat < 0 then north = north + 10000000 end
    return east, north, zone
end

function C.utmToLL(zone, south, east, north)
    local x, y = east - 500000, south and (north - 10000000) or north
    local M = y / K0
    local mu = M / (A_WGS * (1 - E2 / 4 - 3 * E2 * E2 / 64 - 5 * E2 ^ 3 / 256))
    local e1 = (1 - sqrt(1 - E2)) / (1 + sqrt(1 - E2))
    local phi1 = mu + (3 * e1 / 2 - 27 * e1 ^ 3 / 32) * sin(2 * mu)
        + (21 * e1 * e1 / 16 - 55 * e1 ^ 4 / 32) * sin(4 * mu)
        + (151 * e1 ^ 3 / 96) * sin(6 * mu) + (1097 * e1 ^ 4 / 512) * sin(8 * mu)
    local s1, c1 = sin(phi1), cos(phi1)
    local N1 = A_WGS / sqrt(1 - E2 * s1 * s1)
    local T1 = tan(phi1) ^ 2
    local C1 = EP2 * c1 * c1
    local R1 = A_WGS * (1 - E2) / (1 - E2 * s1 * s1) ^ 1.5
    local D = x / (N1 * K0)
    local lat = phi1 - (N1 * tan(phi1) / R1) * (D * D / 2
        - (5 + 3 * T1 + 10 * C1 - 4 * C1 * C1 - 9 * EP2) * D ^ 4 / 24
        + (61 + 90 * T1 + 298 * C1 + 45 * T1 * T1 - 252 * EP2 - 3 * C1 * C1) * D ^ 6 / 720)
    local lon = (D - (1 + 2 * T1 + C1) * D ^ 3 / 6
        + (5 - 2 * C1 + 28 * T1 - 3 * C1 * C1 + 8 * EP2 + 24 * T1 * T1) * D ^ 5 / 120) / c1
    return deg(lat), central(zone) + deg(lon)
end

local BANDS = "CDEFGHJKLMNPQRSTUVWX"            -- 8 degrees each from 80 S (X: 72-84 N)
local COLS = { "ABCDEFGH", "JKLMNPQR", "STUVWXYZ" }
local ROWS = "ABCDEFGHJKLMNPQRSTUV"              -- 20 letters, 100 km each, repeats every 2000 km

function C.mgrsToLL(zone, band, col, row, e, n, digits)
    zone = tonumber(zone)
    if not zone or zone < 1 or zone > 60 then return nil, "MGRS zone must be 1-60" end
    band, col, row = tostring(band):upper(), tostring(col):upper(), tostring(row):upper()
    local bi = BANDS:find(band, 1, true)
    if not bi then return nil, "MGRS band " .. band .. " (polar areas are not supported)" end
    local ci = COLS[(zone - 1) % 3 + 1]:find(col, 1, true)
    if not ci then return nil, "MGRS square " .. col .. row .. " does not exist in zone " .. zone end
    local ri = ROWS:find(row, 1, true)
    if not ri then return nil, "MGRS square " .. col .. row .. " does not exist" end
    digits = digits or 5
    local unit = 10 ^ (5 - digits)
    -- centre of the square the digits give (5 digits = 1 m: no offset worth having)
    local half = digits < 5 and unit / 2 or 0
    local east = ci * 100000 + (tonumber(e) or 0) * unit + half
    local rowOff = (zone % 2 == 0) and 5 or 0
    local north = ((ri - 1 - rowOff) % 20) * 100000 + (tonumber(n) or 0) * unit + half
    local south = bi <= 10                          -- C..M = southern hemisphere
    local latBottom = -80 + (bi - 1) * 8
    local _, minN = C.llToUTM(latBottom, central(zone), zone)
    if south and latBottom >= 0 then minN = minN + 10000000 end
    if latBottom == -80 then minN = 1000000 end      -- band C bottom: well below any real row
    local guard = 0
    while north < minN - 500000 and guard < 10 do north = north + 2000000; guard = guard + 1 end
    local lat, lon = C.utmToLL(zone, south, east, north)
    if lat < latBottom - 1 or lat > latBottom + (band == "X" and 12 or 8) + 1 then
        return nil, "MGRS square " .. col .. row .. " is not in band " .. band
    end
    return lat, lon
end

------------------------------------------------------------
-- Bearing / distance, formatting
------------------------------------------------------------
local R_EARTH = 6371008.8

function C.gcBearingDist(lat1, lon1, lat2, lon2)
    local p1, p2, dl = rad(lat1), rad(lat2), rad(lon2 - lon1)
    local y = sin(dl) * cos(p2)
    local x = cos(p1) * sin(p2) - sin(p1) * cos(p2) * cos(dl)
    local brg = (deg(math.atan2(y, x)) + 360) % 360
    local a = sin((p2 - p1) / 2) ^ 2 + cos(p1) * cos(p2) * sin(dl / 2) ^ 2
    return brg, 2 * R_EARTH * math.atan2(sqrt(a), sqrt(1 - a))
end

function C.gridBearingDist(x1, z1, x2, z2)
    local dx, dz = x2 - x1, z2 - z1
    return (deg(math.atan2(dz, dx)) + 360) % 360, sqrt(dx * dx + dz * dz)
end

local function dm(v, wDeg)
    local a = abs(v)
    local d = floor(a)
    local m = (a - d) * 60
    if m >= 59.9995 then d, m = d + 1, 0 end
    return string.format("%0" .. wDeg .. "d°%06.3f'", d, m)
end
function C.fmtLL(lat, lon)
    return (lat < 0 and "S" or "N") .. dm(lat, 2) .. " " .. (lon < 0 and "W" or "E") .. dm(lon, 3)
end

------------------------------------------------------------
-- Pieces of the parser. Each finder returns value(s) and the span (s, e) it used.
------------------------------------------------------------
-- X / Z (DCS metric): "X-00210739 Z-00717980", "x -210739 z -717980", "X:+123 Z:456"
local function findMetric(s)
    local init = 1
    while true do
        local p, _, sx, nx, sz, nz, e = s:find("[Xx]%s*[:=]?%s*([%+%-]?)%s*(%d+%.?%d*)[%s,;/]*[Zz]%s*[:=]?%s*([%+%-]?)%s*(%d+%.?%d*)()", init)
        if not p then return nil end
        local before = p > 1 and s:sub(p - 1, p - 1) or ""
        if not before:match("%a") then
            local x = tonumber(nx) * (sx == "-" and -1 or 1)
            local z = tonumber(nz) * (sz == "-" and -1 or 1)
            return { x = x, z = z }, p, e - 1
        end
        init = p + 1
    end
end

-- MGRS: "32 U NC 63903 93450", "32UNC6390393450", "32U NC 639 934"
local function findMGRS(s)
    local u = s:upper()
    local init = 1
    while true do
        local p, _, zone, band, col, row, d1, d2, e =
            u:find("(%d%d?)%s*([C-HJ-NP-X])%s*([A-HJ-NP-Z])([A-HJ-NP-V])%s*(%d+)%s*(%d*)()", init)
        if not p then
            -- also "32 U N C ..." is not a form DCS writes; only the col/row pair may be split by nothing
            return nil
        end
        local before = p > 1 and u:sub(p - 1, p - 1) or ""
        local after = u:sub(e, e)
        if not before:match("[%w%.]") and not after:match("[%d%.]") then
            local de, dn
            if d2 == "" then
                if #d1 % 2 ~= 0 or #d1 > 10 then return nil, "MGRS digits: an even number, up to 10 (e.g. 63903 93450)" end
                de, dn = d1:sub(1, #d1 / 2), d1:sub(#d1 / 2 + 1)
            else
                if #d1 ~= #d2 then return nil, "MGRS easting and northing need the same number of digits" end
                if #d1 > 5 then return nil, "MGRS digits: up to 5 each" end
                de, dn = d1, d2
            end
            local lat, lon = C.mgrsToLL(zone, band, col, row, tonumber(de), tonumber(dn), #de)
            if not lat then return nil, lon end
            return { lat = lat, lon = lon, mgrs = string.format("%d%s %s%s %s %s", tonumber(zone), band, col, row, de, dn) }, p, e - 1
        end
        init = p + 1
    end
end

-- tokens of a lat / long text: { k = "H", v = "N" } hemisphere letters, { k = "num", v, raw, int }
-- numbers (int = digits before the point), { k = "word" } anything else with letters
local function tokens(s)
    local out, i, n = {}, 1, #s
    while i <= n do
        local c = s:sub(i, i)
        if c:match("%a") then
            local w = s:match("^%a+", i)
            local up = w:upper()
            if #w == 1 and (up == "N" or up == "S" or up == "E" or up == "W") then
                out[#out + 1] = { k = "H", v = up, s = i, e = i }
            else
                out[#out + 1] = { k = "word", v = w, s = i, e = i + #w - 1 }
            end
            i = i + #w
        elseif c:match("%d") or (c == "." and s:sub(i + 1, i + 1):match("%d"))
            or (c:match("[%+%-]") and s:sub(i + 1, i + 1):match("[%d%.]")) then
            local raw = s:match("^[%+%-]?%d*%.?%d*", i)
            local digits = raw:gsub("^[%+%-]", "")
            out[#out + 1] = { k = "num", v = tonumber(raw), raw = raw, int = #(digits:match("^%d*")),
                              neg = raw:sub(1, 1) == "-", s = i, e = i + #raw - 1 }
            i = i + #raw
        else
            i = i + 1
        end
    end
    return out
end

-- one axis from its numbers: { nums } -> degrees (unsigned) or nil, why
local function axisValue(nums, isLon)
    local function int(t) return t.raw:find(".", 1, true) == nil end
    local d, m, s
    if #nums == 1 then
        local t = nums[1]
        local v = math.abs(t.v)
        local frac = t.raw:match("%.(%d*)$") or ""
        local whole = floor(v)
        local f = tonumber("0." .. (frac ~= "" and frac or "0"))
        if t.int <= 3 then d = v
        elseif t.int == 4 or t.int == 5 then d, m = floor(whole / 100), whole % 100 + f          -- DDMM.m / DDDMM.m
        elseif t.int == 6 or t.int == 7 then d, m, s = floor(whole / 10000), floor(whole / 100) % 100, whole % 100 + f   -- DDMMSS(.s)
        else return nil, "can't read " .. t.raw end
    elseif #nums == 2 then
        if not int(nums[1]) then return nil, "degrees with decimals and minutes too (" .. nums[1].raw .. ")" end
        d, m = math.abs(nums[1].v), nums[2].v
    elseif #nums == 3 then
        if not int(nums[1]) or not int(nums[2]) then return nil, "degrees / minutes with decimals and seconds too" end
        d, m, s = math.abs(nums[1].v), nums[2].v, nums[3].v
    else
        return nil, (#nums == 0) and "a number is missing" or "too many numbers"
    end
    if m and (m < 0 or m >= 60) then return nil, "minutes must be under 60" end
    if s and (s < 0 or s >= 60) then return nil, "seconds must be under 60" end
    local v = d + (m or 0) / 60 + (s or 0) / 3600
    if v > (isLon and 180 or 90) then return nil, (isLon and "longitude" or "latitude") .. " out of range" end
    return v
end

local function numsBetween(tk, i, j)   -- numbers in tk[i..j]; nil when a word is in between
    local out = {}
    for k = i, j do
        if tk[k].k == "num" then out[#out + 1] = tk[k]
        elseif tk[k].k == "word" then return nil end
    end
    return out
end

-- lat / long with hemisphere letters, leading (N52 17.2 E9 56.2) or trailing (52 17.2N 9 56.2E)
local function findHemi(s)
    local tk = tokens(s)
    local firstWhy
    local function pair(h1, n1, h2, n2, span1, span2)
        local isLat1 = (h1 == "N" or h1 == "S")
        local isLat2 = (h2 == "N" or h2 == "S")
        if isLat1 == isLat2 then return nil, "one N/S and one E/W value needed" end
        local latH, latN, lonH, lonN = h1, n1, h2, n2
        if not isLat1 then latH, latN, lonH, lonN = h2, n2, h1, n1 end
        local lat, why = axisValue(latN, false)
        if not lat then return nil, "latitude: " .. why end
        local lon, why2 = axisValue(lonN, true)
        if not lon then return nil, "longitude: " .. why2 end
        if latH == "S" then lat = -lat end
        if lonH == "W" then lon = -lon end
        return { lat = lat, lon = lon }, span1, span2
    end
    -- leading: H nums H nums
    for i = 1, #tk do
        if tk[i].k == "H" and tk[i + 1] and tk[i + 1].k == "num" then
            local j = i + 1
            while tk[j + 1] and tk[j + 1].k == "num" do j = j + 1 end
            local h2 = tk[j + 1]
            if h2 and h2.k == "H" and tk[j + 2] and tk[j + 2].k == "num" then
                local k = j + 2
                while tk[k + 1] and tk[k + 1].k == "num" do k = k + 1 end
                local r, a, b = pair(tk[i].v, numsBetween(tk, i + 1, j), h2.v, numsBetween(tk, j + 2, k), tk[i].s, tk[k].e)
                if r then return r, a, b end
                firstWhy = firstWhy or a
            end
        end
    end
    -- trailing: nums H nums H
    for i = 1, #tk do
        if tk[i].k == "num" and (i == 1 or tk[i - 1].k ~= "num") then
            local j = i
            while tk[j + 1] and tk[j + 1].k == "num" do j = j + 1 end
            local h1 = tk[j + 1]
            if h1 and h1.k == "H" and tk[j + 2] and tk[j + 2].k == "num" then
                local k = j + 2
                while tk[k + 1] and tk[k + 1].k == "num" do k = k + 1 end
                local h2 = tk[k + 1]
                if h2 and h2.k == "H" then
                    local r, a, b = pair(h1.v, numsBetween(tk, i, j), h2.v, numsBetween(tk, j + 2, k), tk[i].s, h2.e)
                    if r then return r, a, b end
                    firstWhy = firstWhy or a
                end
            end
        end
    end
    return nil, firstWhy
end

-- numbers only: 2 = decimal degrees (signed) or two packed values, 4 = d m d m, 6 = d m s d m s
local function findPlain(s)
    local tk = tokens(s)
    local nums, first, last = {}, nil, nil
    for _, t in ipairs(tk) do
        if t.k == "num" then
            nums[#nums + 1] = t
            first, last = first or t.s, t.e
        elseif t.k == "H" then
            return nil
        elseif first then
            break        -- a word after the numbers: the label
        end
    end
    local n = #nums
    if n ~= 2 and n ~= 4 and n ~= 6 then
        if n == 0 then return nil end
        return nil, "give latitude and longitude (e.g. 52.2877 9.9369 or N4155.2 E04151.5)"
    end
    local h = n / 2
    local a, b = {}, {}
    for i = 1, h do a[#a + 1] = nums[i]; b[#b + 1] = nums[h + i] end
    if n == 2 and (a[1].int > 3 or b[1].int > 3) and not (a[1].int > 3 and b[1].int > 3) then
        return nil, "can't read " .. a[1].raw .. " " .. b[1].raw
    end
    local lat, why = axisValue(a, false)
    if not lat then return nil, "latitude: " .. why end
    local lon, why2 = axisValue(b, true)
    if not lon then return nil, "longitude: " .. why2 end
    if a[1].neg then lat = -lat end
    if b[1].neg then lon = -lon end
    return { lat = lat, lon = lon }, first, last
end

local function findAlt(s)
    local v, u = s:match("([%+%-]?%d+%.?%d*)%s*(%a*)")
    if not v then return nil end
    u = u:lower()
    if u == "ft" or u == "feet" or u == "foot" then return tonumber(v) * 0.3048 end
    return tonumber(v)                              -- "81 m / 267 feet": the metres come first
end

------------------------------------------------------------
-- C.parse
------------------------------------------------------------
-- F10 copy headers (lower case) -> kind; longest first so "lat long precise" isn't "lat long"
local HEADS = {
    { "lat long decimal minutes", "dm" }, { "lat long precise", "precise" }, { "lat long standard", "std" },
    { "mgrs grid", "mgrs" }, { "metric", "metric" }, { "altitude", "alt" },
}
local PREF = { "metric", "precise", "dm", "std", "mgrs" }

local function freeform(s)
    -- one coordinate in a typed / single text: metric, MGRS, hemisphere lat/long, plain numbers
    local finders = { { "metric", findMetric }, { "mgrs", findMGRS }, { "ll", findHemi }, { "dd", findPlain } }
    local why
    for _, f in ipairs(finders) do
        local r, a, b = f[2](s)
        if r then
            r.src = f[1]
            local before, after = cleanLabel(s:sub(1, a - 1)), cleanLabel(s:sub(b + 1))
            r.label = before or after
            return r
        end
        why = why or a
    end
    return nil, why
end

function C.parse(text)
    local s = tostring(text or ""):gsub("\r", "\n"):gsub("\t", " ")
    if not s:match("%S") then return nil, "empty - paste the F10 Alt+click copy or type a position" end
    local low = s:lower()
    local found = {}
    for _, h in ipairs(HEADS) do
        local init = 1
        while true do
            local p, e = low:find(h[1] .. "%s*:", init)
            if not p then break end
            local taken = false
            for _, f in ipairs(found) do if p >= f.p and p <= f.e then taken = true end end
            if not taken then found[#found + 1] = { p = p, e = e, kind = h[2] } end
            init = e + 1
        end
    end
    if #found == 0 then
        local r, why = freeform(s)
        if not r then return nil, why or "no position found (lat/long, MGRS or x/z)" end
        return r
    end
    table.sort(found, function(a, b) return a.p < b.p end)
    local got, alt, why = {}, nil, nil
    for i, f in ipairs(found) do
        local sec = s:sub(f.e + 1, (found[i + 1] and found[i + 1].p - 1) or #s)
        if f.kind == "alt" then
            alt = findAlt(sec)
        elseif f.kind == "metric" then
            local r = findMetric(sec); if r then r.src = "metric"; got.metric = r end
        elseif f.kind == "mgrs" then
            local r, w = findMGRS(sec); if r then r.src = "mgrs"; got.mgrs = r else why = why or w end
        else
            local r, w = findHemi(sec); if r then r.src = f.kind; got[f.kind] = r else why = why or w end
        end
    end
    local best
    for _, k in ipairs(PREF) do if got[k] then best = got[k]; break end end
    if not best then return nil, why or "no position in the F10 text" end
    -- the Metric line has no lat / long: take them from the best lat / long line for the display
    if best.src == "metric" then
        for _, k in ipairs({ "precise", "dm", "std", "mgrs" }) do
            if got[k] then best.lat, best.lon = got[k].lat, got[k].lon; break end
        end
    end
    if got.mgrs then best.mgrs = got.mgrs.mgrs end
    best.elev = alt
    best.label = cleanLabel(s:sub(1, found[1].p - 1))
    return best
end

return C
