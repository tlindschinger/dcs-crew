----------------------------------------------------------------
-- SpecialDefs.lua  v1.1 (DCSCrew v1.24; v1.0 v1.23)
-- The DCS Options > Special > DCSCrew page: one list of its settings, used by
--   Options\optionsDb.lua   (DCS, when it loads the options: the option db, with the
--                            values from Config\DCSCrewConfig.lua as defaults = migration)
--   Options\options.dlg     (the page layout; it has its own copy of the names, the
--                            test checks that both match)
--   Common\Options\SpecialPage.lua (the hook: reads the page, keeps DCSCrewConfig.lua in step)
-- Plain Lua 5.1, no DCS modules (lfs is passed in where a folder is read).
--
-- Keys: one row per aircraft, one column per key.
--   "All aircraft" row: the keys every aircraft uses (none = no key; the window and the
--   four menu keys can't be empty). v1.28 (DCSCrew): no Menu column - the Window key shows
--   the crew window on its menu (keyboard highlight) and hides it.
--   An aircraft row: empty = as "All aircraft", none = no key for this aircraft (the
--   menu keys can't be none), Autopilot empty = the aircraft's default (Ctrl+Shift+a).
--   "Other aircraft": the strip-map keys in aircraft without a DCSCrew crew.
-- Option names: "k" .. column .. row, e.g. kMapMosquito, kBackDefault.
-- Tiles: "tiles" .. theatre, e.g. tilesCaucasus = "caucasus.mbtiles" ("" = Automatic).
-- unitsOther: "imperial" / "metric" for aircraft without a crew profile (top-level
-- units in DCSCrewConfig.lua, read by the radar vectors; nil there = imperial).
-- v1.24: crew on/off per aircraft: crewMosquito, crewUH1H, crewMi8MT, crewOH6A, crewSA342 (check
-- boxes, default on; config[<profile key>].crewOn = false: that crew isn't loaded).
-- Middle Way release 1: runsIn = drop-down "Crew runs in" - removed in v1.39 (Sandbox only).
-- v1.37 (Toni, 17 Dec): crew call settings, all aircraft (top-level config, read at mission start):
--   slipSense drop-down "Sideslip call sensitivity" Low / Med / High = ballThresholdTime 10 / 4 / 2 s,
--   slipOff check box "Sideslip calls off" = sideslipCalls false, turnDeg drop-down "Turn for track"
--   10 / 20 / 30 deg = turnForTrackDeg, turnOff check box "Turn for track calls off" = turnForTrackCalls false.
----------------------------------------------------------------
local D = { VERSION = "1.1", PLUGIN = "DCSCrew" }

-- kind: "hotkey" (needs a modifier) or "nav" (a menu key, single keys allowed)
D.COLS = {
    { id = "Window",    label = "Window",     kind = "hotkey", cfg = "hotkey" },
    { id = "Map",       label = "Map on/off", kind = "hotkey", cfg = "stripMapHotkey", field = "map" },
    { id = "Prev",      label = "Prev leg",   kind = "hotkey", cfg = "stripMapKeyPrev", field = "prev" },
    { id = "Next",      label = "Next leg",   kind = "hotkey", cfg = "stripMapKeyNext", field = "next" },
    { id = "Autopilot", label = "Control",    kind = "hotkey", cfg = "autopilotHotkey" },   -- v1.40 (Toni, 19 Dec): shown as "Control" - it hands control to / takes it from the crew; id and config key unchanged
    { id = "MPrev",     label = "Prev item",  kind = "nav",    cfg = "navKeyPrev" },
    { id = "MNext",     label = "Next item",  kind = "nav",    cfg = "navKeyNext" },
    { id = "Back",      label = "Back",  kind = "nav",    cfg = "navKeyBack" },
    { id = "Select",    label = "Select",     kind = "nav",    cfg = "navKeySelect" },
}

-- profile = the config table (config[<profile key>]); unitType = the DCS unit type the
-- strip-map keys are saved under (stripMapKeysByAircraft, as the strip map's
-- "Apply: This Aircraft" did in v1.20-v1.22; = the profile's stripMap.kneeboard)
D.ROWS = {
    { id = "Default",  label = "All aircraft", kind = "default" },
    { id = "Mosquito", label = "Mosquito",     kind = "profile", profile = "Mosquito", unitType = "MosquitoFBMkVI", autopilot = true },
    { id = "UH1H",     label = "UH-1H",        kind = "profile", profile = "UH-1H",    unitType = "UH-1H" },
    { id = "Mi8MT",    label = "Mi-8MTV2",     kind = "profile", profile = "Mi-8MT",   unitType = "Mi-8MT" },
    -- ASSUMED: the OH-6A mod's unit type is "OH-6A" (the profile matches any type with
    -- "OH-6A" in it; its stripMap.kneeboard folder name is "OH-6A")
    { id = "OH6A",     label = "OH-6A",        kind = "profile", profile = "OH-6A",    unitType = "OH-6A", autopilot = true },
    -- Gazelle project: one profile for every SA342 variant; strip-map keys saved under "SA342M" (its
    -- stripMap.kneeboard); no Autopilot key (Toni: the hover hold is "Control" from the wheel / menu only)
    { id = "SA342",    label = "SA342 Gazelle", kind = "profile", profile = "SA342",    unitType = "SA342M" },
    { id = "Other",    label = "Other aircraft", kind = "other" },
}

D.DEFAULTS = {
    hotkey = "Ctrl+v", stripMapHotkey = "Ctrl+Shift+v", stripMapKeyPrev = "Ctrl+Shift+[",
    stripMapKeyNext = "Ctrl+Shift+]", autopilotHotkey = "Ctrl+Shift+a",
    navKeyPrev = "a", navKeyNext = "d", navKeyBack = "s", navKeySelect = "w",
    crosshairHotkey = "Alt+v",   -- v1.58 (Toni, 31 Dec): nil = this default, "" = off
}

-- does the page have this cell?
function D.hasCell(row, col)
    if row.kind == "other" then return col.field ~= nil end
    if col.id == "Autopilot" then return row.autopilot == true end
    return true
end

function D.keyName(row, col) return "k" .. col.id .. row.id end

-- every key cell, in page order: { key, row, col }
function D.cells()
    local out = {}
    for _, row in ipairs(D.ROWS) do
        for _, col in ipairs(D.COLS) do
            if D.hasCell(row, col) then out[#out + 1] = { key = D.keyName(row, col), row = row, col = col } end
        end
    end
    return out
end

------------------------------------------------------------
-- Maps (theatres): the page lists the installed ones (Mods\terrains folders) if
-- that folder can be read when DCS loads the options, else this fixed list.
------------------------------------------------------------
D.TERRAINS = {
    { id = "Caucasus",           label = "Caucasus" },
    { id = "Nevada",             label = "Nevada" },
    { id = "Normandy",           label = "Normandy 2" },
    { id = "PersianGulf",        label = "Persian Gulf" },
    { id = "TheChannel",         label = "The Channel" },
    { id = "Syria",              label = "Syria" },
    { id = "MarianaIslands",     label = "Marianas" },
    { id = "MarianaIslandsWWII", label = "Marianas WWII" },
    { id = "Falklands",          label = "South Atlantic" },
    { id = "SinaiMap",           label = "Sinai" },
    { id = "Kola",               label = "Kola" },
    { id = "Afghanistan",        label = "Afghanistan" },
    { id = "Iraq",               label = "Iraq" },
    { id = "GermanyCW",          label = "Cold War Germany" },
    { id = "Balkans",            label = "Balkans" },   -- v1.47 (Toni, 22 Dec): due 2027; ASSUMED map / folder name "Balkans"
}
-- Mods\terrains folder name -> map name (the mission's theatre) where they differ.
-- ASSUMED: folder names as in DCS 2.9 (GermanyColdWar = GermanyCW is in Toni's log,
-- 7 Dec; the others from the DCS install layout, not checked here)
D.FOLDER_TO_ID = {
    germanycoldwar = "GermanyCW", channel = "TheChannel", thechannel = "TheChannel",
    marianaswwii = "MarianaIslandsWWII", marianaislandswwii = "MarianaIslandsWWII",
    marianas = "MarianaIslands", marianaislands = "MarianaIslands",
    sinai = "SinaiMap", sinaimap = "SinaiMap", southatlantic = "Falklands", falklands = "Falklands",
    persiangulf = "PersianGulf", caucasus = "Caucasus", nevada = "Nevada", normandy = "Normandy",
    syria = "Syria", kola = "Kola", afghanistan = "Afghanistan", iraq = "Iraq", balkans = "Balkans",
}

function D.tileKey(id) return "tiles" .. id end

local function lower(s) return tostring(s or ""):lower() end

-- the installed maps: { ids, source } with source "installed" (Mods\terrains read)
-- or "fixed" (folder not readable: the whole fixed list). Only maps of D.TERRAINS are
-- listed (the page has a row for each of them; other maps: the in-game chooser).
-- installDir: the DCS install folder ("" / nil = the current folder; ASSUMED: DCS
-- runs with its install folder as the current folder when it loads the options).
function D.terrains(lfs, installDir)
    local ids, have = {}, {}
    local dir = (installDir and installDir ~= "") and (installDir:gsub("[\\/]+$", "") .. "\\") or ""
    dir = dir .. "Mods\\terrains\\"
    local ok, iter, obj = false, nil, nil
    if lfs and lfs.dir then ok, iter, obj = pcall(lfs.dir, dir) end
    if ok and iter then
        for name in iter, obj do
            if name ~= "." and name ~= ".." then
                local id = D.FOLDER_TO_ID[lower(name)]
                local okA, mode = pcall(lfs.attributes, dir .. name, "mode")
                if id and okA and mode == "directory" then have[id] = true end
            end
        end
    end
    for _, t in ipairs(D.TERRAINS) do if have[t.id] then ids[#ids + 1] = t.id end end
    if #ids == 0 then
        for _, t in ipairs(D.TERRAINS) do ids[#ids + 1] = t.id end
        return ids, "fixed"
    end
    return ids, "installed"
end

function D.terrainLabel(id)
    for _, t in ipairs(D.TERRAINS) do if t.id == id then return t.label end end
    return id
end

-- .mbtiles file names in the folders (no paths: the page stores a name, the strip map
-- looks for it in the same folders); sorted, no doubles
function D.mapFiles(lfs, dirs)
    local out, seen = {}, {}
    for _, d in ipairs(dirs or {}) do
        if d and d ~= "" and lfs and lfs.dir then
            d = d:gsub("[\\/]+$", "") .. "\\"
            local ok, iter, obj = pcall(lfs.dir, d)
            if ok and iter then
                for name in iter, obj do
                    if lower(name):match("%.mbtiles$") and not seen[lower(name)] then
                        seen[lower(name)] = true
                        out[#out + 1] = name
                    end
                end
            end
        end
    end
    table.sort(out, function(a, b) return lower(a) < lower(b) end)
    return out
end

-- the files for one map's drop-down: names that look like the map first
local NAME_HINTS = {
    Caucasus = { "caucasus" }, Nevada = { "nevada", "nttr" }, Normandy = { "normandy" },
    PersianGulf = { "persian", "gulf", "pg" }, TheChannel = { "channel" }, Syria = { "syria" },
    MarianaIslands = { "mariana" }, MarianaIslandsWWII = { "mariana" }, Falklands = { "falkland", "southatlantic", "atlantic" },
    SinaiMap = { "sinai" }, Kola = { "kola" }, Afghanistan = { "afghan" }, Iraq = { "iraq" },
    GermanyCW = { "germany", "gcw", "coldwar" }, Balkans = { "balkan" },
}
function D.filesFor(id, files)
    local hints = NAME_HINTS[id] or { lower(id) }
    local first, rest = {}, {}
    for _, f in ipairs(files or {}) do
        local n, hit = lower(f):gsub("[^%w]", ""), false
        for _, h in ipairs(hints) do if n:find(h, 1, true) then hit = true end end
        if hit then first[#first + 1] = f else rest[#rest + 1] = f end
    end
    for _, f in ipairs(rest) do first[#first + 1] = f end
    return first
end

------------------------------------------------------------
-- Config <-> page values
-- store: the whole DCSCrewConfig.lua table (top level + config[<profile key>])
------------------------------------------------------------
local function trim(v) return (tostring(v or ""):gsub("^%s+", ""):gsub("%s+$", "")) end
D.trim = trim

-- "" in the config = no key: shown as "none"
local function shownKey(v)
    if v == nil then return "" end
    v = tostring(v)
    if v == "" then return "none" end
    return v
end

local function stripPair(store, row)
    if row.kind == "other" then
        return type(store.stripMapKeysOther) == "table" and store.stripMapKeysOther or nil
    end
    local by = store.stripMapKeysByAircraft
    return type(by) == "table" and type(by[row.unitType]) == "table" and by[row.unitType] or nil
end

-- the page text for a cell, from the config
function D.get(store, row, col)
    store = store or {}
    if row.kind == "default" then
        local v = store[col.cfg]
        if v == nil then v = D.DEFAULTS[col.cfg] end
        if col.kind == "nav" or col.id == "Window" then return tostring(v or "") end
        return shownKey(v)
    end
    if col.field then
        local o = stripPair(store, row)
        return shownKey(o and o[col.field])
    end
    local own = type(store[row.profile]) == "table" and store[row.profile] or {}
    if col.id == "Autopilot" then return shownKey(own.autopilotHotkey) end
    return tostring(own[col.cfg] or "")
end

-- units for aircraft without a crew profile (the crews have their own Settings item)
D.UNITS_KEY = "unitsOther"
D.UNITS = { { value = "imperial", label = "Imperial" }, { value = "metric", label = "Metric" } }
function D.units(store)
    return ((store or {}).units == "metric") and "metric" or "imperial"
end
function D.setUnits(store, text)
    local v = trim(text):lower()
    if v ~= "imperial" and v ~= "metric" then return nil, "not Imperial / Metric" end
    store.units = v
    return true
end

-- v1.24: the strip map's elapsed-time clock (all aircraft): knob key ("" = none) and shown / hidden
D.CLOCK_KEY, D.CLOCK_SHOW = "stripMapClockKey", "stripMapClockShow"
D.CLOCK_SHOWS = { { value = "show", label = "Shown" }, { value = "hide", label = "Hidden" } }
function D.clockKey(store)
    local v = (store or {}).stripMapClockKey
    return shownKey(v == nil and "" or v)
end
function D.setClockKey(store, text, chk)
    local v = trim(text)
    if v == "" or v:lower() == "none" then store.stripMapClockKey = ""; return true end
    local norm, why = chk.hotkey(v)
    if not norm then return nil, why end
    store.stripMapClockKey = norm
    return true
end
-- v1.49 (Toni, 23 Dec): Show/Hide Stopwatch key (all aircraft, top-level stripMapClockShowKey, "" = none)
D.CLOCKSHOW_KEY = "stripMapClockShowKey"
function D.clockShowKey(store)
    local v = (store or {}).stripMapClockShowKey
    return shownKey(v == nil and "" or v)
end
function D.setClockShowKey(store, text, chk)
    local v = trim(text)
    if v == "" or v:lower() == "none" then store.stripMapClockShowKey = ""; return true end
    local norm, why = chk.hotkey(v)
    if not norm then return nil, why end
    store.stripMapClockShowKey = norm
    return true
end
function D.clockShow(store)
    return ((store or {}).stripMapClockShow == false) and "hide" or "show"
end
function D.setClockShow(store, text)
    local v = trim(text):lower()
    if v ~= "show" and v ~= "hide" then return nil, "not Shown / Hidden" end
    store.stripMapClockShow = (v == "show")
    return true
end

function D.mapsFolder(store) return tostring((store or {}).stripMapMapsFolder or "") end
function D.tile(store, id)
    local t = (store or {}).stripMapSpecialTiles
    return tostring(type(t) == "table" and t[id] or "")
end

------------------------------------------------------------
-- v1.24: crew on/off per aircraft (check boxes, default on). Off = the crew isn't loaded
-- at mission start (no voices, wheel items, Mosquito auto bomb panel); the strip map stays.
-- Page value "true" / "false"; config[<profile key>].crewOn = true / false.
------------------------------------------------------------
D.CREWS = {
    { id = "Mosquito", label = "Mosquito Navigator", profile = "Mosquito" },
    { id = "UH1H",     label = "UH-1H Copilot",      profile = "UH-1H" },
    { id = "Mi8MT",    label = "Mi-8 Copilot",       profile = "Mi-8MT" },
    { id = "OH6A",     label = "OH-6 Copilot",       profile = "OH-6A" },
    { id = "SA342",    label = "Gazelle Copilot",    profile = "SA342" },
}
function D.crewKey(c) return "crew" .. c.id end
-- "true" / "false" (nil / anything but false in the config = on)
function D.crewOn(store, c)
    local own = type((store or {})[c.profile]) == "table" and store[c.profile] or {}
    return own.crewOn == false and "false" or "true"
end
function D.setCrew(store, c, text)
    local v = trim(text):lower()
    local on
    if v == "true" or v == "1" or v == "yes" or v == "on" then on = true
    elseif v == "false" or v == "0" or v == "no" or v == "off" then on = false
    else return nil, "not on / off" end
    if type(store[c.profile]) ~= "table" then store[c.profile] = {} end
    store[c.profile].crewOn = on
    return true
end

-- v1.39 (Toni, 18 Dec): the "Crew runs in" selector (Middle Way release 1, option runsIn) is gone -
-- Sandbox with the mission bridge is the only mode. A crewRunsIn left in the config is ignored (hook).

-- v1.37 (Toni, 17 Dec 2026; not tested in DCS): crew call settings, all aircraft (top-level config;
-- an aircraft's own value in DCSCrewConfig.lua, e.g. config["OH-6A"].ballThresholdTime, still wins
-- for that aircraft). Read when the crew script loads (mission start): a change applies from the
-- next mission; the wheel's Settings > Sideslip Calls / Turn Cues switch them in flight.
--   ballThresholdTime  s the slip ball must stay off centre before a sideslip call (default 4; was 2)
--   sideslipCalls      false = the sideslip calls start off (default true)
--   turnForTrackDeg    deg between the bearing to the target and the track before "Turn left / right
--                      for track" (default 10 = the value before v1.37)
--   turnForTrackCalls  false = the turn cues start off (default true)
D.SLIP_SENSE, D.SLIP_OFF, D.TURN_DEG, D.TURN_OFF = "slipSense", "slipOff", "turnDeg", "turnOff"
D.SLIP_SENSES = { { value = "low", label = "Low (10 s)", s = 10 }, { value = "med", label = "Med (4 s)", s = 4 },
                  { value = "high", label = "High (2 s)", s = 2 } }
D.TURN_DEGS = { { value = "10", label = "10 deg", deg = 10 }, { value = "20", label = "20 deg", deg = 20 },
                { value = "30", label = "30 deg", deg = 30 } }
D.BEACON_SND = "beaconSnd"   -- v1.38
D.WHEEL_LOCK = "wheelLock"   -- v1.41
D.CALL_DEFAULTS = { ballThresholdTime = 4, sideslipCalls = true, turnForTrackDeg = 10, turnForTrackCalls = true }
local function onOff(text)
    local v = trim(text):lower()
    if v == "true" or v == "1" or v == "yes" or v == "on" then return true end
    if v == "false" or v == "0" or v == "no" or v == "off" then return false end
    return nil
end
-- the page entries: key -> { label, combo = list or check = true, get(store) -> text, set(store, text) }
D.CALLS = {
    { key = D.SLIP_SENSE, label = "Sideslip call sensitivity", combo = D.SLIP_SENSES,
      get = function(store)
          local t = tonumber((store or {}).ballThresholdTime) or D.CALL_DEFAULTS.ballThresholdTime
          if t >= 7 then return "low" elseif t >= 3 then return "med" end
          return "high"                               -- a value set by hand shows as the nearest step
      end,
      set = function(store, text)
          local v = trim(text):lower()
          for _, o in ipairs(D.SLIP_SENSES) do
              if v == o.value or v == o.label:lower() then store.ballThresholdTime = o.s; return true end
          end
          return nil, "not Low / Med / High"
      end },
    { key = D.SLIP_OFF, label = "Sideslip calls off", check = true,
      get = function(store) return ((store or {}).sideslipCalls == false) and "true" or "false" end,
      set = function(store, text)
          local off = onOff(text)
          if off == nil then return nil, "not on / off" end
          store.sideslipCalls = not off
          return true
      end },
    { key = D.TURN_DEG, label = "Turn for track", combo = D.TURN_DEGS,
      get = function(store)
          local d = tonumber((store or {}).turnForTrackDeg) or D.CALL_DEFAULTS.turnForTrackDeg
          if d < 15 then return "10" elseif d < 25 then return "20" end
          return "30"
      end,
      set = function(store, text)
          local v = trim(text):lower():gsub("%s*deg$", "")
          for _, o in ipairs(D.TURN_DEGS) do
              if v == o.value then store.turnForTrackDeg = o.deg; return true end
          end
          return nil, "not 10 / 20 / 30 deg"
      end },
    { key = D.TURN_OFF, label = "Turn for track calls off", check = true,
      get = function(store) return ((store or {}).turnForTrackCalls == false) and "true" or "false" end,
      set = function(store, text)
          local off = onOff(text)
          if off == nil then return nil, "not on / off" end
          store.turnForTrackCalls = not off
          return true
      end },
    -- v1.38 (Toni, 17 Dec; not tested in DCS): "Add beacon sound" (default ticked) = beaconSoundAuto:
    -- a mission without a beacon sound gets Common\Tools\Y_morse_code.ogg at load (the .miz is not changed)
    { key = D.BEACON_SND, label = "Add beacon sound", check = true,
      get = function(store) return ((store or {}).beaconSoundAuto == false) and "false" or "true" end,
      set = function(store, text)
          local on = onOff(text)
          if on == nil then return nil, "not on / off" end
          store.beaconSoundAuto = on
          return true
      end },
    -- v1.41 (Toni, 19 Dec: the wheel's D also turned the Gazelle's missile station selector): "Wheel Menu locks
    -- key presses" (default unticked) = navKeysLockDCS: while the wheel is open with the menu keys, DCS gets no
    -- keyboard input. Read when the wheel opens, so it applies at once.
    { key = D.WHEEL_LOCK, label = "Wheel Menu locks key presses", check = true,
      get = function(store) return ((store or {}).navKeysLockDCS == true) and "true" or "false" end,
      set = function(store, text)
          local on = onOff(text)
          if on == nil then return nil, "not on / off" end
          store.navKeysLockDCS = on
          return true
      end },
}

-- every page value the config gives: key -> text
function D.values(store)
    local out = {}
    for _, c in ipairs(D.cells()) do out[c.key] = D.get(store, c.row, c.col) end
    out.mapsFolder = D.mapsFolder(store)
    out[D.UNITS_KEY] = D.units(store)
    out[D.XHAIR_KEY] = D.xhair(store)
    out[D.CLOCK_KEY] = D.clockKey(store)                -- v1.24
    out[D.CLOCK_SHOW] = D.clockShow(store)
    out[D.HEAD_KEY] = D.head(store)                     -- v1.43
    out[D.CLOCKSHOW_KEY] = D.clockShowKey(store)        -- v1.49
    for _, t in ipairs(D.TERRAINS) do out[D.tileKey(t.id)] = D.tile(store, t.id) end
    for _, c in ipairs(D.CREWS) do out[D.crewKey(c)] = D.crewOn(store, c) end   -- v1.24
    for _, c in ipairs(D.CALLS) do out[c.key] = c.get(store) end                -- v1.37
    return out
end

-- writes a page text into the config. chk = { hotkey = f, nav = f } (the core's
-- checkHotkey / checkNavKey: text -> normalised or nil, why). Returns true or nil, why.
function D.set(store, row, col, text, chk)
    local v = trim(text)
    local none = v:lower() == "none"
    local norm, why
    if v ~= "" and not none then
        local f = (col.kind == "nav") and chk.nav or chk.hotkey
        norm, why = f(v)
        if not norm then return nil, why end
    end
    if row.kind == "default" then
        if col.kind == "nav" or col.id == "Window" then
            if not norm then return nil, "can't be empty or none" end
            store[col.cfg] = norm
        else
            store[col.cfg] = norm or ""
        end
        return true
    end
    if col.field then
        local o
        if row.kind == "other" then
            if type(store.stripMapKeysOther) ~= "table" then store.stripMapKeysOther = {} end
            o = store.stripMapKeysOther
        else
            if type(store.stripMapKeysByAircraft) ~= "table" then store.stripMapKeysByAircraft = {} end
            local by = store.stripMapKeysByAircraft
            if type(by[row.unitType]) ~= "table" then by[row.unitType] = {} end
            o = by[row.unitType]
        end
        if none then o[col.field] = "" else o[col.field] = norm end   -- nil = as All aircraft
        if next(o) == nil then
            if row.kind == "other" then store.stripMapKeysOther = nil else store.stripMapKeysByAircraft[row.unitType] = nil end
        end
        return true
    end
    if type(store[row.profile]) ~= "table" then store[row.profile] = {} end
    local own = store[row.profile]
    if col.id == "Autopilot" then
        if none then own.autopilotHotkey = ""
        else own.autopilotHotkey = norm or D.DEFAULTS.autopilotHotkey end
        return true
    end
    if none then return nil, "can't be none here (empty = as All aircraft)" end
    own[col.cfg] = norm      -- nil = as All aircraft
    return true
end

function D.setMapsFolder(store, text)
    local v = trim(text)
    store.stripMapMapsFolder = v
    return true
end

function D.setTile(store, id, text)
    local v = trim(text)
    if type(store.stripMapSpecialTiles) ~= "table" then store.stripMapSpecialTiles = {} end
    store.stripMapSpecialTiles[id] = (v ~= "") and v or nil
    return true
end

-- v1.24: the F10 crosshair key (Common\Waypoint; one for all aircraft, top-level
-- crosshairHotkey, default Alt+v since v1.58). A hotkey like the window key (needs a modifier); "" = off
D.XHAIR_KEY = "xhairKey"
function D.xhair(store)
    local v = (store or {}).crosshairHotkey
    if v == nil then v = D.DEFAULTS.crosshairHotkey end
    return tostring(v)
end
function D.setXhair(store, text, chk)
    local v = trim(text)
    if v == "" or v:lower() == "none" then store.crosshairHotkey = ""; return true end
    if chk and chk.hotkey then
        local norm, why = chk.hotkey(v)
        if not norm then return nil, why end
        v = norm
    end
    store.crosshairHotkey = v
    return true
end

-- v1.43 (Toni, 19 Dec): the head-select key (wheel slices by head movement; top-level headSelectHotkey,
-- default none). A hotkey like the window key (needs a modifier); "" = off
D.HEAD_KEY = "headKey"
function D.head(store) return tostring((store or {}).headSelectHotkey or "") end
function D.setHead(store, text, chk)
    local v = trim(text)
    if v == "" or v:lower() == "none" then store.headSelectHotkey = ""; return true end
    if chk and chk.hotkey then
        local norm, why = chk.hotkey(v)
        if not norm then return nil, why end
        v = norm
    end
    store.headSelectHotkey = v
    return true
end

-- key -> { kind = "cell" / "folder" / "tile" / "units" / "xhair" / "clockkey" / "clockshow" / "crew" /
-- "calls" (v1.37), ... }
function D.index()
    local ix = {}
    for _, c in ipairs(D.cells()) do ix[c.key] = { kind = "cell", row = c.row, col = c.col } end
    ix.mapsFolder = { kind = "folder" }
    ix[D.UNITS_KEY] = { kind = "units" }
    ix[D.XHAIR_KEY] = { kind = "xhair" }
    ix[D.CLOCK_KEY] = { kind = "clockkey" }             -- v1.24
    ix[D.CLOCK_SHOW] = { kind = "clockshow" }
    ix[D.HEAD_KEY] = { kind = "headkey" }               -- v1.43
    ix[D.CLOCKSHOW_KEY] = { kind = "clockshowkey" }    -- v1.49
    for _, t in ipairs(D.TERRAINS) do ix[D.tileKey(t.id)] = { kind = "tile", id = t.id } end
    for _, c in ipairs(D.CREWS) do ix[D.crewKey(c)] = { kind = "crew", crew = c } end   -- v1.24
    for _, c in ipairs(D.CALLS) do ix[c.key] = { kind = "calls", call = c } end   -- v1.37
    return ix
end

-- every option name of the page, in page order
function D.keys()
    local out = {}
    for _, c in ipairs(D.cells()) do out[#out + 1] = c.key end
    out[#out + 1] = "mapsFolder"
    out[#out + 1] = D.UNITS_KEY
    out[#out + 1] = D.XHAIR_KEY
    out[#out + 1] = D.CLOCK_KEY                         -- v1.24
    out[#out + 1] = D.CLOCK_SHOW
    out[#out + 1] = D.HEAD_KEY                          -- v1.43
    out[#out + 1] = D.CLOCKSHOW_KEY                     -- v1.49
    for _, t in ipairs(D.TERRAINS) do out[#out + 1] = D.tileKey(t.id) end
    for _, c in ipairs(D.CREWS) do out[#out + 1] = D.crewKey(c) end   -- v1.24
    for _, c in ipairs(D.CALLS) do out[#out + 1] = c.key end           -- v1.37
    return out
end

return D
