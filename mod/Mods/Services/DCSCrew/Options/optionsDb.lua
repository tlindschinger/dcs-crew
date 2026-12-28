-- DCSCrew v1.23 (v1.24: crew check boxes): the option db of DCS Options > Special > DCSCrew.
-- DCS saves the values in Saved Games\DCS\Config\options.lua (plugins.DCSCrew); the hook
-- reads them (Common\Options\SpecialPage.lua). The list of options: Common\Options\SpecialDefs.lua.
-- Defaults = the values in Config\DCSCrewConfig.lua: the page starts with the keys you had
-- (the one-time migration; from then on the page sets them).
-- Pattern: DCS-ROLEX (DbOption editbox / combo); the dynamic tile drop-downs as in LotAtc's
-- optionsDb.lua (lfs.writedir(), lfs.dir, string values).
-- ASSUMED (not tested in DCS):
--   * DCS runs this file when it loads the options, i.e. at DCS start-up (so new .mbtiles
--     files and a changed config show after a restart);
--   * lfs, loadfile, setfenv and io work here (LotAtc's optionsDb uses lfs and loadfile);
--   * the current folder is the DCS install folder here (Mods\terrains is read relative to it;
--     if it can't be read, all maps of the fixed list are shown);
--   * callbackOnShowDialog(dialog) is called with the page and its widgets by name, and
--     setVisible / setBounds work on them (DSMC's optionsDb uses callbackOnShowDialog).
local DbOption = require('Options.DbOption')
local Item = DbOption.Item
-- v1.36 (Toni's v1.35 log): no DCS gettext (_ / tr) on our labels. DCS's dictionary changes short
-- generic words - "Sandbox" showed as "Bunker 1" in a drop-down (v1.35). The mod is English
-- only, so every label here is the literal string (Options\optionsData.lua too).
local function plain(s) return tostring(s) end

local okLfs, lfs = pcall(require, 'lfs')
if not okLfs then lfs = nil end
local WD = (lfs and lfs.writedir and lfs.writedir()) or ""
-- the mod root: Saved Games\DCS\Mods\Services\DCSCrew\ (DCSCREW_OPTIONS_ROOT: offline tests)
local ROOT = DCSCREW_OPTIONS_ROOT or (WD .. [[Mods\Services\DCSCrew\]])

local function logLine(msg)
    pcall(function() log.write("DCSCrew", log.INFO, "options: " .. tostring(msg)) end)
end

local D
do
    local f = loadfile(ROOT .. [[Common\Options\SpecialDefs.lua]])
    if f then
        local ok, d = pcall(f)
        if ok and type(d) == "table" then D = d end
    end
end
if not D then
    logLine("Common\\Options\\SpecialDefs.lua not found under " .. ROOT .. " - no DCSCrew options page")
    return {}
end

-- Config\DCSCrewConfig.lua (read only; nil the first time DCSCrew runs)
local function readConfig()
    local f = loadfile(WD .. [[Config\DCSCrewConfig.lua]])
    if not f then return {} end
    local env = {}
    if setfenv then setfenv(f, env) end
    local ok = pcall(f)
    if ok and type(env.config) == "table" then return env.config end
    return {}
end
local store = readConfig()
local vals = D.values(store)

local db = {}
for _i, c in ipairs(D.cells()) do
    db[c.key] = DbOption.new():setValue(vals[c.key] or ""):editbox()
end
db.mapsFolder = DbOption.new():setValue(vals.mapsFolder or ""):editbox()
db[D.XHAIR_KEY] = DbOption.new():setValue(vals[D.XHAIR_KEY] or ""):editbox()   -- v1.24: F10 point key
if D.HEAD_KEY then db[D.HEAD_KEY] = DbOption.new():setValue(vals[D.HEAD_KEY] or ""):editbox() end   -- v1.43: head select key
if D.CLOCKSHOW_KEY then db[D.CLOCKSHOW_KEY] = DbOption.new():setValue(vals[D.CLOCKSHOW_KEY] or ""):editbox() end   -- v1.49: Show/Hide Stopwatch key
-- units for aircraft without a crew profile (top-level units; default Imperial)
do
    local items = {}
    for _i, u in ipairs(D.UNITS) do items[#items + 1] = Item(plain(u.label)):Value(u.value) end
    db[D.UNITS_KEY] = DbOption.new():setValue(vals[D.UNITS_KEY] or "imperial"):combo(items)
end
-- v1.24: the strip map's clock knob key (none = no key) and shown / hidden
db[D.CLOCK_KEY] = DbOption.new():setValue(vals[D.CLOCK_KEY] or "none"):editbox()
do
    local items = {}
    for _i, c in ipairs(D.CLOCK_SHOWS) do items[#items + 1] = Item(plain(c.label)):Value(c.value) end
    db[D.CLOCK_SHOW] = DbOption.new():setValue(vals[D.CLOCK_SHOW] or "show"):combo(items)
end

-- v1.24: crew on/off per aircraft (check boxes, default on). Pattern: DCS-ROLEX /
-- other mods' DbOption.new():setValue(true):checkbox(). ASSUMED: checkbox() exists in
-- the DCS version in use and the page value comes back as a boolean.
for _i, c in ipairs(D.CREWS or {}) do
    db[D.crewKey(c)] = DbOption.new():setValue(vals[D.crewKey(c)] ~= "false"):checkbox()
end

-- v1.37 (Toni, 17 Dec): crew call settings, all aircraft - Sideslip call sensitivity (Low 10 s /
-- Med 4 s / High 2 s), Sideslip calls off, Turn for track (10 / 20 / 30 deg), Turn for track calls
-- off. Literal labels (no gettext, see above). ASSUMED as the other combos / check boxes (not tested in DCS).
for _i, c in ipairs(D.CALLS or {}) do
    if c.check then
        db[c.key] = DbOption.new():setValue(vals[c.key] == "true"):checkbox()
    else
        local items = {}
        for _j, o in ipairs(c.combo) do items[#items + 1] = Item(plain(o.label)):Value(o.value) end
        db[c.key] = DbOption.new():setValue(vals[c.key] or c.combo[1].value):combo(items)
    end
end

-- the tile drop-downs: "Automatic" first, then the .mbtiles files of DCSCrew\Maps and the
-- second maps folder (names like the map first)
local files = D.mapFiles(lfs, { store.stripMapMapsFolder, WD .. [[DCSCrew\Maps]] })
for _i, t in ipairs(D.TERRAINS) do
    -- v1.53: "Terrain relief" = a shaded-relief map from DCS's own terrain (no tile file needed)
    -- v1.54: "DCS charts" = the map's own raster charts (the F10 map's Map-mode artwork)
    local items = { Item(plain('Automatic')):Value(""), Item(plain('DCS charts')):Value("*charts*"),
                    Item(plain('Terrain relief')):Value("*relief*") }
    local cur, listed = vals[D.tileKey(t.id)] or "", false
    if cur == "*relief*" or cur == "*charts*" then listed = true end
    for _i, name in ipairs(D.filesFor(t.id, files)) do
        items[#items + 1] = Item(name):Value(name)
        if name == cur then listed = true end
    end
    if cur ~= "" and not listed then items[#items + 1] = Item(cur .. " (not found)"):Value(cur) end
    db[D.tileKey(t.id)] = DbOption.new():setValue(cur):combo(items)
end

-- maps that aren't installed: their rows are hidden, the others move up (2 columns)
local installed, source = D.terrains(lfs, "")
logLine(#files .. " tile file(s); maps " .. source .. ": " .. table.concat(installed, ", "))
db.callbackOnShowDialog = function(dialog)
    if source ~= "installed" then return end
    local show = {}
    for _i, id in ipairs(installed) do show[id] = true end
    local slots = {}
    for _i, t in ipairs(D.TERRAINS) do
        local lbl, cmb = dialog[D.tileKey(t.id) .. "Label"], dialog[D.tileKey(t.id) .. "ComboList"]
        if lbl and cmb then
            local ok, x, y = pcall(function() local a, b = lbl:getBounds(); return a, b end)
            if ok then slots[#slots + 1] = { x = x, y = y } end
        end
    end
    local n = 0
    for _i, t in ipairs(D.TERRAINS) do
        local lbl, cmb = dialog[D.tileKey(t.id) .. "Label"], dialog[D.tileKey(t.id) .. "ComboList"]
        if lbl and cmb then
            if show[t.id] then
                n = n + 1
                local s = slots[n]
                if s then
                    pcall(function()
                        local lx, ly, lw, lh = lbl:getBounds()
                        local cx, cy, cw, ch = cmb:getBounds()
                        local dx, dy = s.x - lx, s.y - ly
                        lbl:setBounds(lx + dx, ly + dy, lw, lh)
                        cmb:setBounds(cx + dx, cy + dy, cw, ch)
                    end)
                end
            else
                pcall(function() lbl:setVisible(false) end)
                pcall(function() cmb:setVisible(false) end)
            end
        end
    end
    -- v1.47: the 15th map row (Balkans) is only needed when 15 maps are installed; otherwise the rows
    -- below the maps move up into it, as before
    if n <= 14 then
        for _i, name in ipairs({ "crewOnLabel", "crewMosquitoCheckbox", "crewUH1HCheckbox", "crewMi8MTCheckbox",
                "crewOH6ACheckbox", "crewSA342Checkbox", "slipSenseLabel", "slipSenseComboList", "slipOffCheckbox",
                "turnDegLabel", "turnDegComboList", "turnOffCheckbox", "headKeyLabel", "headKeyEditBox", "headHelpLabel",
                "stripMapClockShowKeyLabel", "stripMapClockShowKeyEditBox" }) do
            local w = dialog[name]
            if w then
                pcall(function() local x, y, ww, hh = w:getBounds(); w:setBounds(x, y - 28, ww, hh) end)
            end
        end
    end
end

return db
