----------------------------------------------------------------
-- Common\Radio\MapRadio.lua  v1.04 (DCSCrew v1.24)
-- v1.04: R.ndbs() - the map's NDBs from Mods\terrains\<map>\Beacons.lua (same folder
--   search as Radio.lua: R.path(theatre, "Beacons.lua")), for the crew on a multiplayer
--   client, where no DF beacon can be put on the air: Nearest > Tune Radios > ADF / R1155
--   to Beacon tunes the closest NDB within 5 NM of the divert target instead.
-- v1.03: R.callsigns() - airfield id -> the Radio.lua callsign, used by the ATC
--   contact tracker (DCS ATC names the field by that callsign, e.g. MELODRAMA
--   for Damgarten on GermanyCW; Toni's DCS log, 7 Dec).
-- v1.02: new. One loader for the map's airfield radio table, shared by the
--   Mosquito R1155 / T1154 (Radio\R1155.lua) and the UH-1H radios
--   (Radio\HueyRadios.lua). Before v1.02 HueyRadios had its own copy without
--   the v1.01 R1155 fixes (terrain folder aliases, entry.lua match, the file's
--   dofile / require lines answered here).
--   Built-in Channel table: TheChannel's Radio.lua lists 13 airfields, all with
--   "frequency = {}". DCS assigns the ATC frequencies internally; on the Channel
--   they follow one pattern with a step k per airfield (V102_SPEC item 5):
--   HF 3.750 + 0.025k MHz, VHF FM 38.40 + 0.05k, VHF AM
--   118.00 + 0.05k, UHF 250.00 + 0.05k. That table is used only when the map's
--   Radio.lua gives no frequency at all (or can't be found / read). A map that
--   lists no frequencies and has no built-in table gives the error
--   "this map lists no airfield frequencies".
-- Not tested in DCS (offline tests: test\mosquito\terrain_radio_test.py,
--   test\huey\huey_radios_test.py).
--
-- make(ctx) -> R
--   ctx: log(msg), lfs (optional; io.open is used without it), installDir(),
--        getTheatre(), folder() -> config folder override (a terrains folder
--        or one map's folder; "" = none)
--   R.load() -> list, err, info
--     list[id] = { callsign = "...", sets = { { [band] = Hz, ... }, ... }, builtin = true|nil }
--       band: 0 HF, 1 VHF low (FM), 2 VHF high (AM), 3 UHF - as in Radio.lua;
--       one set per Radio.lua entry for that airfield id, in file order
--     info = { path = "...", builtin = bool, entries = n, freqs = n }
--   R.callsigns() -> { [id] = callsign } (v1.03, for Common\ATC\ATCContact.lua)
--   R.ndbs() -> list, err (v1.04)  list = { { name, callsign, hz, x, z }, ... } (Beacons.lua)
--   R.reset()   forget the cached map (mission start)
----------------------------------------------------------------
local NO_FREQS = "this map lists no airfield frequencies"

-- DCS map name (env.mission.theatre) -> Mods\terrains folder names to try, where they differ
local TERRAIN_FOLDERS = {
    GermanyCW = { "GermanyColdWar" },
    TheChannel = { "TheChannel", "Channel" },
    MarianaIslands = { "MarianaIslands" },
    MarianaIslandsWWII = { "MarianaIslandsWWII", "MarianasWWII" },
    SinaiMap = { "SinaiMap", "Sinai" },
}

-- built-in tables, by map name: airfield id -> { name, k }
local CHANNEL = {
    [1]  = { "Abbeville Drucat", 5 },
    [2]  = { "Merville Calonne", 6 },
    [3]  = { "Saint Omer Longuenesse", 7 },
    [4]  = { "Dunkirk Mardyck", 8 },
    [5]  = { "Manston", 9 },
    [6]  = { "Hawkinge", 10 },
    [7]  = { "Lympne", 11 },
    [8]  = { "Detling", 12 },
    [10] = { "Eastchurch", 1 },
    [12] = { "High Halden", 2 },
    [13] = { "Headcorn", 3 },
    [14] = { "Biggin Hill", 4 },
}
local function channelSet(k)
    local function hz(base, step) return math.floor((base + step * k) * 1e6 + 0.5) end
    return { [0] = hz(3.750, 0.025), [1] = hz(38.40, 0.05), [2] = hz(118.00, 0.05), [3] = hz(250.00, 0.05) }
end
local BUILTIN = { TheChannel = CHANNEL, Channel = CHANNEL }

return function(ctx)
    local R = { NO_FREQS = NO_FREQS, TERRAIN_FOLDERS = TERRAIN_FOLDERS, CHANNEL = CHANNEL, channelSet = channelSet }
    local cache = {}

    local function log(s) if ctx.log then pcall(ctx.log, s) end end
    local function getLfs()
        if ctx.lfs then return ctx.lfs end
        if type(lfs) == "table" then return lfs end
        local ok, l = pcall(require, "lfs")
        return ok and l or nil
    end
    local function isFile(p)
        local L = getLfs()
        if L and L.attributes then
            local ok, m = pcall(L.attributes, p, "mode")
            if ok then return m == "file" end
        end
        local f = io.open(p, "r")
        if f then f:close(); return true end
        return false
    end
    local function isDir(p)
        local L = getLfs()
        if not (L and L.attributes) then return false end
        local ok, m = pcall(L.attributes, p, "mode")
        return ok and m == "directory"
    end
    local function listDir(root)
        local L, dirs = getLfs(), {}
        if not (L and L.dir) then return dirs end
        local okD, iter, obj = pcall(L.dir, root)
        if okD and iter then
            for name in iter, obj do
                if name ~= "." and name ~= ".." then dirs[#dirs + 1] = name end
            end
        end
        return dirs
    end
    local function readText(path)
        local f = io.open(path, "rb")
        if not f then return nil end
        local t = f:read("*a"); f:close()
        return t
    end

    -- Tried in order: the config folder (a map folder itself, or a terrains folder),
    -- then <DCS>\Mods\terrains\ and Mods\terrains\: the map name, the known folder
    -- names, any folder whose name matches without case and spaces, then any
    -- folder whose entry.lua names the map.
    function R.path(theatre, file)
        file = file or "Radio.lua"
        local FILE = "\\" .. file
        local roots = {}
        local cfg = ctx.folder and ctx.folder() or nil
        if type(cfg) == "string" and cfg ~= "" then
            cfg = cfg:gsub("[\\/]+$", "")
            if isFile(cfg .. FILE) then return cfg .. FILE end
            roots[#roots + 1] = cfg .. "\\"
        end
        local cwd
        if ctx.installDir then local ok, d = pcall(ctx.installDir); cwd = ok and d or nil end
        if type(cwd) == "string" and cwd ~= "" then roots[#roots + 1] = (cwd:gsub("[\\/]+$", "")) .. [[\Mods\terrains\]] end
        roots[#roots + 1] = [[Mods\terrains\]]
        local names = { theatre }
        for _, n in ipairs(TERRAIN_FOLDERS[theatre] or {}) do names[#names + 1] = n end
        local want = theatre:lower():gsub("[%s_]", "")
        for _, root in ipairs(roots) do
            for _, n in ipairs(names) do
                local p = root .. n .. FILE
                if isFile(p) then return p end
            end
            if isDir(root) then
                local dirs = listDir(root)
                for _, name in ipairs(dirs) do
                    if name:lower():gsub("[%s_]", "") == want then
                        local p = root .. name .. FILE
                        if isFile(p) then return p end
                    end
                end
                for _, name in ipairs(dirs) do
                    local p = root .. name .. FILE
                    if isFile(p) then
                        local entry = readText(root .. name .. [[\entry.lua]]) or ""
                        if entry:find('"' .. theatre .. '"', 1, true) or entry:find("'" .. theatre .. "'", 1, true) then
                            return p
                        end
                    end
                end
            end
        end
    end

    local function firstString(v)
        if type(v) == "string" then return v end
        if type(v) == "table" then
            for _, x in pairs(v) do
                local s = firstString(x)
                if s then return s end
            end
        end
    end

    -- the file's radio table (raw), or nil, err
    local function loadTable(path)
        local src = readText(path)
        if not src then return nil, "Radio.lua: can't open " .. path end
        local chunk, err = loadstring(src, "@" .. path)
        if not chunk then return nil, "Radio.lua: " .. tostring(err) end
        local env = { HF = 0, VHF_LOW = 1, VHF_HI = 2, UHF = 3, MODULATIONTYPE_AM = 0, MODULATIONTYPE_FM = 1,
                      _ = function(s) return s end,
                      -- the file's own dofile / require lines (band and modulation
                      -- constants, i_18n) are answered here, so they can't stop the load
                      dofile = function() end,
                      require = function(name)
                          if name == "i_18n" then return { translate = function(s) return s end } end
                          return require(name)
                      end }
        setmetatable(env, { __index = _G })
        setfenv(chunk, env)
        local ok, perr = pcall(chunk)
        if not ok or type(env.radio) ~= "table" then return nil, "Radio.lua didn't load: " .. tostring(perr) end
        return env.radio
    end

    local function readFile(path)
        local radio, err = loadTable(path)
        if not radio then return nil, err end
        local env = { radio = radio }
        local list, entries, freqs = {}, 0, 0
        for _, r in ipairs(env.radio) do
            local id = type(r.radioId) == "string" and tonumber(r.radioId:match("^airfield(%d+)_"))
            if id and type(r.frequency) == "table" then
                entries = entries + 1
                local e = list[id] or { callsign = firstString(r.callsign), sets = {} }
                local set = {}
                for band, f in pairs(r.frequency) do
                    local hz = type(f) == "table" and tonumber(f[2]) or tonumber(f)
                    if type(band) == "number" and hz and hz > 0 then set[band] = hz; freqs = freqs + 1 end
                end
                e.sets[#e.sets + 1] = set
                list[id] = e
            end
        end
        return list, nil, entries, freqs
    end

    local function builtinFor(theatre)
        local t = BUILTIN[theatre]
        if not t then
            local want = tostring(theatre):lower():gsub("[%s_]", "")
            for k, v in pairs(BUILTIN) do if k:lower() == want then t = v end end
        end
        if not t then return nil end
        local list = {}
        for id, a in pairs(t) do list[id] = { callsign = a[1], sets = { channelSet(a[2]) }, builtin = true } end
        return list
    end

    function R.load()
        local theatre
        if ctx.getTheatre then local ok, th = pcall(ctx.getTheatre); theatre = ok and th or nil end
        if type(theatre) ~= "string" or theatre == "" then return nil, "map name unknown" end
        if cache.theatre == theatre then return cache.list, cache.err, cache.info end
        cache.theatre, cache.list, cache.err, cache.info = theatre, nil, nil, {}
        local path = R.path(theatre)
        local list, err, entries, freqs
        if path then
            list, err, entries, freqs = readFile(path)
            if err then log(err) end
        else
            err = "no Mods\\terrains\\" .. theatre .. "\\Radio.lua found"
            log(err .. " (DCS folder " .. tostring(ctx.installDir and ctx.installDir()) .. ")")
        end
        cache.info = { path = path, entries = entries or 0, freqs = freqs or 0 }
        if list and freqs > 0 then
            local n = 0; for _ in pairs(list) do n = n + 1 end
            log(n .. " airfield frequency sets read from " .. path)
            cache.list = list
            return list
        end
        if list then log(path .. ": " .. entries .. " airfield entries, " .. NO_FREQS) end
        local b = builtinFor(theatre)
        if b then
            local n = 0; for _ in pairs(b) do n = n + 1 end
            log("built-in " .. theatre .. " ATC table used (" .. n .. " airfields; HF 3.750+0.025k, VHF FM 38.40+0.05k, " ..
                "VHF AM 118.00+0.05k, UHF 250.00+0.05k MHz) - " .. (list and "the map's Radio.lua lists no frequencies"
                or tostring(err)))
            cache.list, cache.info.builtin = b, true
            return b, nil, cache.info
        end
        cache.err = list and NO_FREQS or err
        return nil, cache.err, cache.info
    end

    -- v1.03: airfield id -> ATC callsign as DCS speaks / writes it ("MELODRAMA" for
    -- GermanyCW Damgarten, radioId 'airfield10_0'), from every 'airfieldN_' entry
    -- of the map's Radio.lua, with or without frequencies; the built-in Channel
    -- table (airfield names) only when the file can't be read. Cached per map.
    -- -> { [id] = callsign } or nil, err
    local csCache = {}
    function R.callsigns()
        local theatre
        if ctx.getTheatre then local ok, th = pcall(ctx.getTheatre); theatre = ok and th or nil end
        if type(theatre) ~= "string" or theatre == "" then return nil, "map name unknown" end
        if csCache.theatre == theatre then return csCache.list, csCache.err end
        csCache = { theatre = theatre }
        local path = R.path(theatre)
        local radio, err
        if path then radio, err = loadTable(path) else err = "no Radio.lua for " .. theatre end
        if radio then
            local list, n = {}, 0
            for _, r in ipairs(radio) do
                local id = type(r) == "table" and type(r.radioId) == "string" and tonumber(r.radioId:match("^airfield(%d+)_"))
                local cs = id and firstString(r.callsign)
                if cs and cs ~= "" and not list[id] then list[id] = cs; n = n + 1 end
            end
            if n > 0 then csCache.list = list; return list end
            err = path .. ": no airfield callsigns"
        end
        local t = BUILTIN[theatre]
        if t then
            local list = {}
            for id, a in pairs(t) do list[id] = a[1] end
            csCache.list = list
            return list
        end
        csCache.err = err
        return nil, err
    end

    -- v1.04: the map's NDBs (Mods\terrains\<map>\Beacons.lua), for the crew on a multiplayer
    -- client. ASSUMED (no DCS here; format as in the DCS 2.9 terrain files, not checked):
    --   beacons = { { display_name = _('Kutaisi'), beaconId = 'airfield25_0', type = BEACON_TYPE_HOMER,
    --                 callsign = 'KT', frequency = 477000.0, position = { x, alt, z }, ... }, ... }
    --   with the BEACON_TYPE_* constants defined outside the file (here: each name answers its
    --   own string). An NDB = a HOMER type (HOMER, AIRPORT_HOMER(_WITH_MARKER), ILS far / near
    --   homer, NAUTICAL_HOMER) or BROADCAST_STATION, on 150 - 1750 kHz; a beacon whose type
    --   can't be read counts when its frequency is in that band.
    -- -> { { name, callsign, hz, x, z, kind }, ... } or nil, err. Cached per map.
    local ndbCache = {}
    R.NDB_LO, R.NDB_HI = 150e3, 1750e3
    function R.ndbs()
        local theatre
        if ctx.getTheatre then local ok, th = pcall(ctx.getTheatre); theatre = ok and th or nil end
        if type(theatre) ~= "string" or theatre == "" then return nil, "map name unknown" end
        if ndbCache.theatre == theatre then return ndbCache.list, ndbCache.err end
        ndbCache = { theatre = theatre }
        local path = R.path(theatre, "Beacons.lua")
        if not path then
            ndbCache.err = "no Mods\\terrains\\" .. theatre .. "\\Beacons.lua found"
            log(ndbCache.err)
            return nil, ndbCache.err
        end
        local src = readText(path)
        local chunk, err = src and loadstring(src, "@" .. path)
        if not chunk then
            ndbCache.err = "Beacons.lua: " .. tostring(err or ("can't open " .. path))
            log(ndbCache.err)
            return nil, ndbCache.err
        end
        local env = { _ = function(s) return s end, dofile = function() end,
                      require = function(name)
                          if name == "i_18n" then return { translate = function(s) return s end } end
                          return nil
                      end,
                      math = math, string = string, table = table, pairs = pairs, ipairs = ipairs,
                      tonumber = tonumber, tostring = tostring }
        setmetatable(env, { __index = function(_, k)
            if type(k) == "string" and k:match("^BEACON_TYPE_") then return k end
            return nil
        end })
        setfenv(chunk, env)
        local ok, perr = pcall(chunk)
        local list = rawget(env, "beacons")
        if not ok or type(list) ~= "table" then
            ndbCache.err = "Beacons.lua didn't load: " .. tostring(perr)
            log(ndbCache.err)
            return nil, ndbCache.err
        end
        local out = {}
        for _, b in ipairs(list) do
            if type(b) == "table" then
                local hz = tonumber(b.frequency)
                local t = b.type
                local isNdb
                if type(t) == "string" then
                    isNdb = (t:find("HOMER", 1, true) or t:find("BROADCAST", 1, true)) and true or false
                else
                    isNdb = true      -- a number or nothing: decided by the frequency
                end
                local p = b.position
                local x = type(p) == "table" and tonumber(p[1] or p.x)
                local z = type(p) == "table" and tonumber(p[3] or p.z)
                if isNdb and hz and hz >= R.NDB_LO and hz <= R.NDB_HI and x and z then
                    local cs = firstString(b.callsign) or ""
                    local name = firstString(b.display_name) or firstString(b.name) or cs
                    out[#out + 1] = { name = tostring(name), callsign = tostring(cs), hz = math.floor(hz + 0.5),
                                      x = x, z = z, kind = type(t) == "string" and t:gsub("^BEACON_TYPE_", "") or "" }
                end
            end
        end
        log(#out .. " NDB(s) read from " .. path)
        ndbCache.list = out
        return out
    end

    function R.reset() cache = {}; csCache = {}; ndbCache = {} end
    return R
end
