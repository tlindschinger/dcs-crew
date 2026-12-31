----------------------------------------------------------------
-- Common\DCSCrew_core.lua  v1.02 - the DCSCrew core (window, menu, voice queue,
-- flags, profiles). Loaded by Scripts\Hooks\DCSCrew_hook.lua (the loader); up to
-- v1.01 this was the body of the hook file itself.
-- v1.02: moved out of the hook so "Reload DCSCrew" can load it again. Split into
--   build (this function: no window, no callbacks, no globals), start(handoff)
--   and stop(). The loader registers the DCS callbacks once and forwards them to
--   the current core's handler. Wheel labels on one line (no "> " in the wheel).
--   RESCAN flags of every loaded crew script are raised on a slot change.
--   Injected crew-menu item "Reload DCSCrew" under the crew menu's Settings.
-- v1.08: profiles sorted by their order field (then folder name); a profile
--   without an old mod (Mi-8MT) has no oldName.
-- v1.09 (PENDING item 1): Settings > Metric/Imperial. config[<profile>].units
--   = "imperial" (default) / "metric", per aircraft. The core writes it to the profile's
--   flags.UNITS on every poll (1 = imperial, 2 = metric); the crew script follows that flag,
--   and its menu item sends text key "units" ("metric" / "imperial"), which the core saves.
--   RefAlt and the crew calls read config.units themselves. Window: the reference-altitude
--   row (label, box, info, tooltip) and the Own-aircraft ALT follow it.
-- v1.10: Settings > menu keys. Boxes EditNavMenu/Prev/Next/Back/Select and
--   button BtnNavKeys ("Keyboard menu: On/Off"). Saved per aircraft in config[<profile>]
--   (read order: the aircraft's value, the top level, the defaults); Apply keys checks them
--   (format, duplicates, DCS refusing a key) and they work at once; Default keys = this
--   aircraft's defaults. Re-applied on a profile change. OH-6A profile (no core change);
--   "not in an OH-6" (the article follows the label).
-- v1.12: stripMapAuto = true (diversion strip map when the nav target
--   changes, see StripMap.lua) and Settings button BtnMapAuto "Auto strip map: On/Off".
-- v1.18 (window clean-up): the panel with keys, volume and tests is now "Options" (button
--   BtnSettings reads Options / Navigate; the crew menu's Settings submenu keeps its name).
--   The status box (NavText) shows only with Options; without it the menu panel moves up
--   (window 480 x 256 boxes, 480 x 558 wheel, 480 x 306 Options). Sound test and Stop buttons,
--   the sound-test hotkey box and its hotkey are gone; an old hotkeySoundTest entry in
--   DCSCrewConfig.lua is dropped on load. Bottom row Map / Navigate / Close, even widths.
-- v1.20 (strip maps for any aircraft): the strip-map hotkey, and the new Prev/Next leg keys
--   (stripMapKeyPrev / stripMapKeyNext, or stripMapKeysByAircraft[<unit type>]; set in the
--   strip map's own Options panel), work in every aircraft. ctx.mode() for StripMap.lua is
--   "mission" (route read from the mission file) in an aircraft without a profile, or when
--   the crew script isn't running (someone else's server, load failed, no answer); else
--   "crew". In an aircraft without a profile nothing else of DCSCrew runs: no crew-script
--   flag polls, no profile instance is loaded for it (only the strip map). The crew
--   Options keys can't take a strip-map leg key and the other way round.
-- v1.21: Common\ATC (ATCContact / ATCVectors). 7 Dec: ATCContact gets the map's Radio.lua
--   callsigns (ctx.radioCallsigns, Common\Radio\MapRadio.lua R.callsigns(); folder override
--   = the profile's terrainsFolder) - DCS ATC names fields by callsign (MELODRAMA = Damgarten).
-- v1.23: the wheel is the only crew-menu layout. The boxes (list) layout, its Options button
--   BtnMenuStyle, config.menuStyle and the boxes-only highlight (menuHighlightBkg / Text) are gone;
--   a saved menuStyle (shared or per aircraft) is dropped on load. CrewWindow.dlg has 9 menu buttons
--   (no Menu10, no Prev / Next page buttons); long menus page with the More slice. Window 480 x 558
--   on the menu, 480 x 306 with Options.
-- v1.23: crew on a multiplayer client (Common\Client\Client.lua, table CL): on someone else's
--   server inServer / the crew-script loader / the ATC calls run in the client's own world
--   (ClientWorld.lua stand-ins) instead of net.dostring_in; voices through
--   require('sound').playSound; stand-down while own-aircraft export is off; a fresh world
--   on a slot change. Single player and the host are unchanged. Cockpit devices
--   (getDevice, the modules' Export GetDevice / LoSetCommand) only after
--   LoGetSelfData().Flags.Born, in every mode (earlier writes crash DCS).
--   core.client() / core.cockpit() for the tests.
-- v1.28: one key for the window and the menu. The Window key (hotkey) shows the window on the
--   menu with the keyboard highlight (as the Menu key did) and hides it again; the Menu key
--   (navKeyMenu, its Options box and Special page column) is gone. Saved navKeyMenu values are
--   dropped at load (RL.migrateMenuKey: where no Window key was saved, a Menu key with a
--   modifier becomes the Window key). Prev / Next / Back / Select are unchanged.
-- v1.35: LESS / MORE button (BtnLess) at the bottom right of the wheel. LESS hides the rows below
--   the wheel, the status line and the Map / Options / Close bar; the window becomes 480 x 474
--   (top-left kept). Saved as wheelCompact (shared key; default false = full view). See WH.applyLess.
-- Not tested in DCS: offline tests only (test\run_all.sh). History: see the
--   loader's header.
--
-- make(H) -> core
--   H.log(msg), H.version, H.requestReload(why), H.runStandalone(key, fn, ...)
--   core.handler          DCS callbacks (onSimulationFrame, onMissionLoadEnd, onSimulationStop, ...)
--   core.start(handoff, reloaded)   globals, stand-alone hooks, the "loaded" log lines
--   core.stop()           window(s) closed, hotkeys removed, sounds stopped, modules stopped
--   core.handoff()        state a reloaded core takes over (in a mission, crew script load state)
--   core.profileKeys()    { [key] = true } of the profiles that loaded
--   core.outText(msg, s)  on-screen message (in a mission)
--   core.getConfig(key)   a shared setting (nil before the config is loaded)
----------------------------------------------------------------
return function(H)
    package.path = package.path .. ";.\\Scripts\\?.lua;.\\Scripts\\UI\\?.lua;"

    local lfs          = require("lfs")
    local DialogLoader = require("DialogLoader")
    local Skin         = require("Skin")
    local dxgui        = require("dxgui")
    local Tools        = require("tools")
    local U            = require("me_utilities")

    local VERSION      = H.version or "1.02"
    local WIN_W, WIN_H = 480, 306   -- must match CrewWindow.dlg
    local WD           = lfs.writedir()
    -- v1.23: the mod root from the loader (Mods\Services\DCSCrew\, or the old Scripts\DCSCrew\)
    local BASE_DIR     = H.root or (WD .. [[Scripts\DCSCrew\]])
    local COMMON_DIR   = BASE_DIR .. [[Common\]]
    local AIRCRAFT_DIR = BASE_DIR .. [[Aircraft\]]
    local DLG_PATH     = COMMON_DIR .. "CrewWindow.dlg"
    local CONFIG_PATH  = WD .. [[Config\DCSCrewConfig.lua]]
    local LEGACY_SOUNDS = { Mosquito = "MosquitoCrew", ["UH-1H"] = "HueyCrew" }   -- profile key -> old mod folder
    local FLAG_POLL_S  = 0.2
    local QUEUE_MAX    = 3      -- older voice lines are dropped if more pile up
    local STALE_S      = 6      -- a voice line waiting longer than this is dropped
    local LINE_GAP_S   = 0.15   -- pause between queued lines
    local TEXT_MAXLEN  = 2400   -- bytes (800 flags; menus can be long, messages are cut at 750)
    local PIECE_GAP_S  = 0.0    -- pause between the word pieces of a spoken readout
    local GROUP_GAP_S  = 0.2    -- pause at a "/" (between word groups)
    local VOLUME_STEPS = { 0, 20, 40, 60, 80, 100 }   -- Sounds\volNN\ holds the quieter copies
    local TYPE_POLL_S  = 1.0

    ------------------------------------------------------------
    -- Logging
    ------------------------------------------------------------
    -- v1.02: the loader (Scripts\Hooks\DCSCrew_hook.lua) owns Logs\DCSCrew.log, so a
    -- reload doesn't empty it
    local log = H.log
    -- v1.02 reload state, one table (Lua 5.1 allows 200 locals in this function)
    local RL = { dead = false, hotkeyFns = {}, confirmAt = -1e9, menuConfirmAt = -1e9,
                 rootRel = H.rootRel or [[Scripts\DCSCrew\]], oldRoot = H.oldRoot,   -- v1.23: where the mod is
                 special = nil, specialAt = -1e9 }                                      -- v1.23: DCS Options > Special page

    local function now()
        if DCS and DCS.getRealTime then return DCS.getRealTime() end
        return os.clock()
    end
    local function modelTime() return DCS.getModelTime and DCS.getModelTime() or now() end

    local function deepcopy(t)
        if type(t) ~= "table" then return t end
        local c = {}
        for k, v in pairs(t) do c[k] = deepcopy(v) end
        return c
    end
    local function same(a, b)
        if type(a) ~= type(b) then return false end
        if type(a) ~= "table" then return a == b end
        for k, v in pairs(a) do if not same(v, b[k]) then return false end end
        for k in pairs(b) do if a[k] == nil then return false end end
        return true
    end

    ------------------------------------------------------------
    -- Profiles: Scripts\DCSCrew\Aircraft\<name>\profile.lua
    ------------------------------------------------------------
    local PROFILES = {}
    do
        local names = {}
        if lfs.attributes(AIRCRAFT_DIR, "mode") == "directory" then
            for name in lfs.dir(AIRCRAFT_DIR) do
                if name ~= "." and name ~= ".." and lfs.attributes(AIRCRAFT_DIR .. name .. [[\profile.lua]], "mode") == "file" then
                    names[#names + 1] = name
                end
            end
        else
            log("aircraft folder not found: " .. AIRCRAFT_DIR)
        end
        table.sort(names, function(a, b) return a:lower() < b:lower() end)
        for _, name in ipairs(names) do
            local path = AIRCRAFT_DIR .. name .. [[\profile.lua]]
            -- read with io.open + loadstring (same as dofile, one error path for all)
            local ok, P = pcall(function()
                local fh = assert(io.open(path, "rb"))
                local src = fh:read("*a"); fh:close()
                return assert(loadstring(src, "@" .. path))()
            end)
            if ok and type(P) == "table" and type(P.match) == "function" and type(P.create) == "function" then
                P.key = P.key or name
                P.dir = AIRCRAFT_DIR .. name .. "\\"
                P.soundDirs = { P.dir .. [[Sounds\]], COMMON_DIR .. [[Sounds\]] }
                -- v1.01: last, the old mod's Sounds folder (voice-set clips installed
                -- there, e.g. i_have_control.ogg, the pedal calls, w_at_target.ogg)
                local old = LEGACY_SOUNDS[P.key]
                if old then P.soundDirs[#P.soundDirs + 1] = WD .. [[Scripts\]] .. old .. [[\Sounds\]] end
                PROFILES[#PROFILES + 1] = P
            else
                log("profile " .. path .. " not loaded: " .. tostring(ok and "not a profile table" or P))
            end
        end
        -- v1.08: profiles with an order field first (Mosquito 1, UH-1H 2, Mi-8MT 3),
        -- then the rest by folder name, so a new folder sorting before "Mosquito"
        -- (e.g. Mi-8MT) doesn't change the default profile or the migration order
        local pos = {}
        for i, P in ipairs(PROFILES) do pos[P] = i end
        table.sort(PROFILES, function(a, b)
            local oa, ob = tonumber(a.order) or math.huge, tonumber(b.order) or math.huge
            if oa ~= ob then return oa < ob end
            return pos[a] < pos[b]
        end)
    end

    local function profileFor(t)
        if type(t) ~= "string" or t == "" then return nil end
        for _, P in ipairs(PROFILES) do
            local ok, m = pcall(P.match, t)
            if ok and m then return P end
        end
        return nil
    end

    ------------------------------------------------------------
    -- Config: shared keys at the top level, the rest in config[<profile key>].
    -- A profile reads its own table first, then the top level; it writes a key to
    -- its own table if it has it there, else shared keys to the top level and the
    -- others to its own table.
    ------------------------------------------------------------
    local SHARED_DEFAULTS = {
        hotkey          = "Ctrl+v",         -- show/hide the crew window (v1.56: as Jester / George / Petrovich)
        windowPosition  = { x = 80, y = 200 },
        wheelCompact    = false,            -- v1.35: LESS = only the wheel (rows below it and the bottom bar hidden); MORE = full
        greetingSound   = "greeting.ogg",   -- played on entering the aircraft, if the file exists
        mistFile        = "mist_4_5_127.lua",          -- in the root's Common (Mods\Services\DCSCrew\Common)
        volume          = 100,              -- voice volume %, 0-100 in 20 % steps
        stripMapHotkey   = "Ctrl+Shift+v",  -- show/hide the strip-map window (v1.56)
        stripMapPython   = "pyw",           -- "pyw" = find Python automatically; or a full path, e.g. [[C:\Python312\pythonw.exe]]
        stripMapMbtiles  = "",              -- a tile file to try first on any map, e.g. [[E:\Maps\caucasus.mbtiles]]
        stripMapMapsFolder = "",            -- folder of .mbtiles files; the one covering your route is used
                                            -- (Saved Games\DCS\DCSCrew\Maps is always searched too)
        stripMapMbtilesByMap = {},          -- optional, per map: { Caucasus = [[E:\Maps\cauc.mbtiles]], Syria = ... }
        stripMapAutoBuild = true,           -- build the maps when the route arrives / changes
        stripMapAuto     = true,            -- v1.12: diversion map when the nav target changes (Options button)
        stripMapKneeboard = false,          -- also write 1200x1600 kneeboard pages (seen after respawn)
        stripMapPicMethod = 0,              -- how the picture is shown (0 = automatic; Method button cycles 1-4)
        stripMapPosition = { x = 600, y = 60 },
        stripMapKeyPrev  = "Ctrl+Shift+[",  -- v1.20: previous / next leg in the strip map (all aircraft;
        stripMapKeyNext  = "Ctrl+Shift+]",  --   "" = no key; set in the strip map's Options)
        stripMapKeysByAircraft = {},        -- v1.20: own pair per aircraft type: { ["F-16C_50"] = { prev = ..., next = ... } }
        stripMapMbtilesForced = {},         -- v1.20: tile file chosen in the strip map's Options, per map
        stripMapClockShow = true,           -- v1.24: elapsed-time clock (v1.28: its own window; Special page / Show/Hide Stopwatch)
        stripMapClockKey = "",              -- v1.24: clock knob key (start / stop / reset), "" = none (Special page)
        stripMapClockShowKey = "",          -- v1.49: Show/Hide Stopwatch key, "" = none (Special page)
        stripMapClockPosition = false,      -- v1.28: clock window place { x = , y = } (dragged); false = just below the strip map
        stripMapClockPanel = true,          -- v1.29: clock window text panel (arrow on the face); false = just the clock
        beaconSoundAuto  = true,            -- v1.38: no beacon sound in the mission - copy Common\Tools\Y_morse_code.ogg into the loaded mission (Special page "Add beacon sound")
        dfBeaconSound    = "Y_morse_code.ogg", -- beacon sound packed in the mission (l10n\DEFAULT); others with "morse"/"beacon" in the name are found too
        dfBeaconTruck    = true,            -- DF<freq> marks spawn a truck; false = vehicle-free transmitter
        dfBeaconPower    = 100,             -- W
        navKeys          = true,            -- keyboard control of the crew menu
        navKeyPrev       = "a",             -- previous item
        navKeyNext       = "d",             -- next item
        navKeyBack       = "s",             -- back (closes the menu at the top)
        navKeySelect     = "w",             -- select the highlighted item
        wheelLabelLines  = 1,               -- v1.02: wheel labels are always one line (narrow boxes, up to 15
                                            -- characters); the old value 2 (two-line labels) is set back to 1
        reloadOnChange   = true,            -- v1.02: at mission load, reload DCSCrew when a .lua / .dlg file
                                            -- under Scripts\DCSCrew changed since it was loaded
        -- v1.37 (Toni, 17 Dec 2026; Special page, all aircraft; read at mission start). Missing in a
        -- saved config = these defaults (Toni: 4 s; it was a fixed 2 s before).
        ballThresholdTime = 4,              -- s the slip ball must stay off centre before a sideslip call (Low 10 / Med 4 / High 2)
        sideslipCalls    = true,            -- false = sideslip calls start off (wheel Settings > Sideslip Calls turns them on)
        turnForTrackDeg  = 10,              -- deg off track before "Turn left / right for track" (10 / 20 / 30; 10 = as before)
        turnForTrackCalls = true,           -- false = turn cues start off (wheel Settings > Turn Cues turns them on)
        navKeysLockDCS   = false,           -- true = DCS gets no keyboard input while the menu is open
    }
    local SHARED = { wheelPicMethod = true }
    for k in pairs(SHARED_DEFAULTS) do SHARED[k] = true end

    local store                -- the whole saved table
    local prof = PROFILES[1]   -- current profile
    -- v1.58 (Toni, 31 Dec): the F10 point key defaults to Alt+v (nil = default, "" = off; as SpecialDefs)
    local XHAIR_DEFAULT = "Alt+v"
    local function xhairKey()
        local v = store and store.crosshairHotkey
        if v == nil then v = XHAIR_DEFAULT end
        return tostring(v)
    end
    local function ownTable(P)
        if not store then return {} end
        if type(store[P.key]) ~= "table" then store[P.key] = {} end
        return store[P.key]
    end
    local function makeView(getP)
        return setmetatable({}, {
            __index = function(_, k)
                if not store then return nil end
                local P = getP()
                local own = P and ownTable(P)
                local v = own and own[k]
                if v == nil then v = store[k] end
                return v
            end,
            __newindex = function(_, k, v)
                if not store then store = {} end
                local P = getP()
                local own = P and ownTable(P)
                if own and (own[k] ~= nil or not SHARED[k]) then own[k] = v else store[k] = v end
            end,
        })
    end
    local config = makeView(function() return prof end)   -- the current profile's view
    local configLoaded = false

    local function saveConfig()
        local ok, err = pcall(U.saveInFile, store, "config", CONFIG_PATH)
        if not ok then log("could not save config: " .. tostring(err)) end
    end

    local function loadConfig()
        local tbl = Tools.safeDoFile(CONFIG_PATH, false)
        local changed = false
        if tbl and type(tbl.config) == "table" then
            store = tbl.config
        else
            -- first run: take the old mods' settings (the old files are left in place)
            store, changed = {}, true
            for _, P in ipairs(PROFILES) do
                local own = ownTable(P)
                local oldPath = P.oldConfig and (WD .. [[Config\]] .. P.oldConfig)
                local old = oldPath and Tools.safeDoFile(oldPath, false)
                if old and type(old.config) == "table" then
                    for k, v in pairs(old.config) do
                        if SHARED[k] then
                            if store[k] == nil then store[k] = deepcopy(v)
                            elseif not same(store[k], v) then own[k] = deepcopy(v) end   -- keeps this aircraft's value
                        else
                            own[k] = deepcopy(v)
                        end
                    end
                    log("config: migrated Config\\" .. P.oldConfig .. " into Config\\DCSCrewConfig.lua ([" .. P.key ..
                        "] settings; the old file is left in place)")
                elseif P.freshConfig then
                    P.freshConfig(own)
                end
            end
        end
        -- v1.28: the Menu key is gone (the Window key opens the menu); before the defaults, so a
        -- Window key that was never saved can be told apart
        if RL.migrateMenuKey(store) then changed = true end
        for k, v in pairs(SHARED_DEFAULTS) do
            if store[k] == nil then store[k] = deepcopy(v); changed = true end
        end
        for _, P in ipairs(PROFILES) do
            if type(store[P.key]) ~= "table" then store[P.key] = {}; changed = true end
            local own = store[P.key]
            for k, v in pairs(P.configDefaults or {}) do
                if own[k] == nil and store[k] == nil then own[k] = deepcopy(v); changed = true end
            end
            if P.fixConfig then
                local view = makeView(function() return P end)
                if P.fixConfig(view, own) then changed = true end
            end
            -- v1.09: Settings > Metric/Imperial, one per aircraft (anything else = imperial)
            if own.units ~= "imperial" and own.units ~= "metric" then
                if own.units ~= nil then log("config: [" .. P.key .. "] units = " .. tostring(own.units) .. " is not imperial / metric - imperial") end
                own.units = "imperial"; changed = true
            end
        end
        -- v1.23: the wheel is the only menu layout; menuStyle ("boxes" / "wheel") and the boxes-only
        -- highlight colours are dropped, shared or per aircraft (also tables of profiles not installed)
        local dropped = {}
        for _, t in pairs(store) do
            if type(t) == "table" then
                for _, k in ipairs{ "menuStyle", "menuHighlightBkg", "menuHighlightText" } do
                    if t[k] ~= nil then t[k] = nil; dropped[k] = true; changed = true end
                end
            end
        end
        for _, k in ipairs{ "menuStyle", "menuHighlightBkg", "menuHighlightText" } do
            if store[k] ~= nil then store[k] = nil; dropped[k] = true; changed = true end
        end
        if next(dropped) then log("config: menuStyle / menu highlight settings dropped (v1.23: the wheel is the only menu layout)") end
        if tonumber(store.wheelLabelLines) ~= 1 then store.wheelLabelLines = 1; changed = true end   -- v1.02: one line only
        for _, P in ipairs(PROFILES) do
            local own = store[P.key]
            if type(own) == "table" and own.wheelLabelLines ~= nil then own.wheelLabelLines = nil; changed = true end
            -- v1.18: the sound-test hotkey is gone; an old hotkeySoundTest entry is dropped (never bound)
            if type(own) == "table" and own.hotkeySoundTest ~= nil then own.hotkeySoundTest = nil; changed = true end
        end
        if store.hotkeySoundTest ~= nil then
            log("config: hotkeySoundTest = " .. tostring(store.hotkeySoundTest) .. " dropped (v1.18: no sound-test hotkey)")
            store.hotkeySoundTest = nil; changed = true
        end
        configLoaded = true
        if changed then saveConfig() end
        log("config loaded (hotkey " .. tostring(config.hotkey) .. ")")
    end

    -- a setting read before the config is loaded (standalone hooks at hook load)
    local function peekConfig(P, key)
        local tbl = Tools.safeDoFile(CONFIG_PATH, false)
        if tbl and type(tbl.config) == "table" then
            local own = tbl.config[P.key]
            if type(own) == "table" and own[key] ~= nil then return own[key] end
            return tbl.config[key]
        end
        local old = P.oldConfig and Tools.safeDoFile(WD .. [[Config\]] .. P.oldConfig, false)
        if old and type(old.config) == "table" then return old.config[key] end
        return nil
    end

    -- v1.23: Common\Client\Client.lua - the crew on a multiplayer client (filled in after the flag helpers; one table: Lua's local limit)
    local CL = { on = function() return false end, ready = function() return false end,
                 down = function() return false end,     -- v1.24: down = stood down on a client
                 label = function() return "multiplayer client" end }   -- v1.25

    ------------------------------------------------------------
    -- Sounds (played from disk, not from the .miz): aircraft Sounds\, then Common\Sounds\
    ------------------------------------------------------------
    local soundFiles = {}   -- sorted list of file names (both folders)

    local function findSound(P, name)
        for _, d in ipairs(P.soundDirs) do
            if lfs.attributes(d .. name, "mode") == "file" then return d .. name end
        end
        return nil
    end

    local function scanSounds()
        soundFiles = {}
        local seen, found = {}, {}
        for _, d in ipairs(prof and prof.soundDirs or {}) do
            if lfs.attributes(d, "mode") == "directory" then
                found[#found + 1] = d
                for name in lfs.dir(d) do
                    local ext = name:match("%.(%w+)$")
                    ext = ext and ext:lower()
                    if (ext == "ogg" or ext == "wav") and not seen[name] and lfs.attributes(d .. name, "mode") == "file" then
                        seen[name] = true
                        soundFiles[#soundFiles + 1] = name
                    end
                end
            end
        end
        table.sort(soundFiles, function(a, b) return a:lower() < b:lower() end)
        if #found == 0 then log("sound folder not found: " .. tostring(prof and prof.soundDirs[1])) return end
        log(#soundFiles .. " sound file(s) in " .. table.concat(found, " + "))
    end

    -- Length of an .ogg (last page granule / sample rate) or .wav (data size /
    -- byte rate), so queued lines can follow each other without cutting off.
    local durations = {}
    local function le(str, i, n)
        local v = 0
        for k = n, 1, -1 do v = v * 256 + (str:byte(i + k - 1) or 0) end
        return v
    end
    local function soundLength(path)
        if durations[path] then return durations[path] end
        local len = 3
        local f = io.open(path, "rb")
        if f then
            local data = f:read("*a"); f:close()
            if data:sub(1, 4) == "OggS" then
                local id = data:find("\1vorbis", 1, true)
                local rate = id and le(data, id + 12, 4) or 0
                local last, pos = nil, 1
                while true do
                    local i = data:find("OggS", pos, true)
                    if not i then break end
                    last, pos = i, i + 4
                end
                if rate > 0 and last then
                    local granule = le(data, last + 6, 6)
                    if granule > 0 then len = granule / rate end
                end
            elseif data:sub(1, 4) == "RIFF" and data:sub(9, 12) == "WAVE" then
                local byteRate = le(data, 29, 4)
                local d = data:find("data", 13, true)
                if byteRate > 0 and d then len = le(data, d + 4, 4) / byteRate end
            end
        end
        durations[path] = len
        return len
    end

    -- Voice volume: DCS can't set the volume of a single sound, so the voice
    -- sets ship quieter copies in Sounds\vol20, vol40, vol60, vol80. A file
    -- without a copy plays at full volume; 0 % plays nothing.
    local function volumeLevel()
        local v = tonumber(configLoaded and config.volume) or 100
        local best = 100
        for _, step in ipairs(VOLUME_STEPS) do
            if math.abs(step - v) < math.abs(best - v) then best = step end
        end
        return best
    end

    local function soundPath(P, name, base)
        local vol = volumeLevel()
        if vol <= 0 then return nil end
        if vol < 100 then
            for _, d in ipairs(P.soundDirs) do
                local p = d .. "vol" .. vol .. "\\" .. name
                if lfs.attributes(p, "mode") == "file" then return p end
            end
        end
        return base
    end

    local lastSound = "-"
    local busyUntil = 0
    local queue = {}        -- { names = {...}, t = time queued, P = profile }
    local current = nil     -- item being played: { names, i }
    local function play(name, gap, P)
        P = P or prof
        local path = findSound(P, name)
        if not path then
            log("sound not found: " .. P.soundDirs[1] .. name)
            lastSound = name .. " (missing)"
            return false
        end
        local playPath = soundPath(P, name, path)
        if not playPath then                    -- volume 0: keep the timing, play nothing
            lastSound = name .. " (muted)"
            busyUntil = now() + soundLength(path) + (gap or LINE_GAP_S)
            return true
        end
        -- v1.23: a client: require('sound').playSound, one clip at a time. v1.25: not in forced client
        -- mode (protected single-player mission) - playPreview works there (greeting in Toni's log)
        if CL.on() and not (CL.forced and CL.forced()) then
            local okC, errC = CL.play(playPath)
            if not okC then
                log("client: playSound failed for " .. name .. ": " .. tostring(errC))
                lastSound = name .. " (error)"
                return false
            end
            local len = CL.length(playPath)
            lastSound = name
            busyUntil = now() + len + (gap or LINE_GAP_S)
            log(string.format("played %s (%.1f s, volume %d%%, client)", name, len, volumeLevel()))
            return true
        end
        if not (sound and sound.playPreview) then
            log("sound.playPreview not available in this DCS build")
            lastSound = name .. " (no player)"
            return false
        end
        pcall(sound.stopPreview)
        local ok, err = pcall(sound.playPreview, playPath)
        if not ok then
            log("playPreview failed for " .. name .. ": " .. tostring(err))
            lastSound = name .. " (error)"
            return false
        end
        lastSound = name
        busyUntil = now() + soundLength(path) + (gap or LINE_GAP_S)
        log(string.format("played %s (%.1f s, volume %d%%)", name, soundLength(path), volumeLevel()))
        return true
    end

    local function stopSound()
        queue, current, busyUntil = {}, nil, 0
        if CL.on() and not (CL.forced and CL.forced()) then pcall(CL.sound.stop) return end   -- v1.23: no stopSound; the clip plays out
        if sound and sound.stopPreview then pcall(sound.stopPreview) end
    end

    -- v1.51: keep = seconds the line may wait before it is dropped as stale (default STALE_S); the
    -- radio status lines ("Tuning the T eleven fifty-four, stand by", "warming up") wait longer, as
    -- they come while a long read-back plays (Toni, 26 Dec: both were dropped after an R1155 read-back)
    local function enqueueList(names, P, keep)
        if #names == 0 then return end
        queue[#queue + 1] = { names = names, t = now(), P = P or prof, keep = tonumber(keep) }
        while #queue > QUEUE_MAX do
            log("queue full, dropped " .. table.concat(table.remove(queue, 1).names, ","))
        end
    end
    local function enqueue(name, P, keep) enqueueList({ name }, P, keep) end

    -- "w_steer,d_1,d_2,d_5" -> { "w_steer.ogg", ... } (plain names only)
    local function parseSay(text)
        local names = { pause = {} }
        for item in tostring(text):gmatch("[^,]+") do
            item = item:match("^%s*(.-)%s*$")
            if item == "/" then
                if #names > 0 then names.pause[#names] = true end
            elseif item:match("^[%w_%- ]+$") then
                names[#names + 1] = item .. ".ogg"
            elseif item:match("^[%w_%- ]+%.[Oo][Gg][Gg]$") or item:match("^[%w_%- ]+%.[Ww][Aa][Vv]$") then
                names[#names + 1] = item
            end
        end
        return names
    end

    -- plays the next piece of the current item, or the next queued item
    local function playNextPiece()
        while current and current.i < #current.names do
            current.i = current.i + 1
            local last = current.i == #current.names
            local gap = last and LINE_GAP_S
                or (current.names.pause and current.names.pause[current.i] and GROUP_GAP_S) or PIECE_GAP_S
            if play(current.names[current.i], gap, current.P) then return end
        end
        current = nil
    end

    local function serviceQueue()
        local t = now()
        if t < busyUntil then return end
        if current then playNextPiece(); if current then return end end
        while queue[1] and t - queue[1].t > (queue[1].keep or STALE_S) do
            log("dropped stale line " .. table.concat(table.remove(queue, 1).names, ","))
        end
        if queue[1] then
            current = table.remove(queue, 1)
            current.i = 0
            playNextPiece()
        end
    end

    ------------------------------------------------------------
    -- Mission access (flags only - hooks can't see mission variables)
    ------------------------------------------------------------
    local warnedDostring = false
    local function inServer(code)
        if CL.on() then return CL.run(code) end     -- v1.23: a client's world (Common\Client\ClientWorld.lua)
        if not (net and net.dostring_in) then return nil end
        local ok, res, success = pcall(net.dostring_in, "server", code)
        if not ok or success == false then
            if not warnedDostring then
                -- v1.25: "Invalid state name" = the state is blocked (protected mission), not autoexec.cfg
                log("net.dostring_in('server') failed: " .. tostring(res) ..
                    (tostring(res):find("Invalid state name", 1, true) and " - this mission blocks the 'server' state"
                     or " - check autoexec.cfg allows \"server\""))
                warnedDostring = true
            end
            return nil
        end
        return res
    end

    local function getFlag(flag)
        return tonumber(inServer("return tostring(trigger.misc.getUserFlag('" .. flag .. "'))"))
    end

    local function setFlag(flag, value)
        inServer(string.format("trigger.action.setUserFlag('%s', %d)", flag, value))
    end

    local function outText(msg, sec)
        inServer(string.format("trigger.action.outText(%q, %d)", tostring(msg), sec or 6))
    end

    -- v1.23: crew on a multiplayer client (Common\Client). Single player and the host don't use it.
    do
        local dir = COMMON_DIR .. [[Client\]]
        if lfs.attributes(dir .. "Client.lua", "mode") == "file" then
            local ok, made = pcall(function()
                return dofile(dir .. "Client.lua")({
                    log = log, now = now, modelTime = modelTime, dir = dir, soundLength = soundLength,
                    inMission = function() return RL.inMission and RL.inMission() or false end,
                    playMissionSound = function(file)          -- the crew script's trigger.action.outSound
                        local name = tostring(file):match("[^/\\]+$") or tostring(file)
                        if prof and findSound(prof, name) then enqueue(name, prof)
                        else log("client: outSound " .. tostring(file) .. " - not in the Sounds folders") end
                    end,
                    onStandDown = function(msg) if RL.clientDown then RL.clientDown(msg) end end,
                    onResume = function(why) if RL.clientResume then RL.clientResume(why) end end,
                    setStatus = function(msg) if RL.setStatus then RL.setStatus(msg) end end,
                })
            end)
            if ok and type(made) == "table" then
                for k, v in pairs(made) do CL[k] = v end
            else
                log("client support not loaded: " .. tostring(made))
            end
        else
            log("client support not found: " .. dir .. "Client.lua - the crew can't run on a multiplayer client")
        end
    end

    ------------------------------------------------------------
    -- Per-profile state
    ------------------------------------------------------------
    local PS = {}               -- [P] = { inst, refAlt, loadState, loadSentAt, navStatus, lastTextSeq, ... }
    for _, P in ipairs(PROFILES) do
        PS[P] = { loadState = "idle", loadSentAt = 0, navStatus = "not loaded yet", lastTextSeq = 0 }
    end
    local function S() return PS[prof] or {} end
    local function inst() return S().inst end
    local function curRefAlt() return S().refAlt end

    local textCount = 0
    local bridgeCount = 0
    local statusLine = ""
    local stripMap              -- Common\StripMap\StripMap.lua module, nil until loaded, false if missing
    -- v1.21: Common\ATC: .contact = ATCContact.lua (the player's ATC contact, from onRadioMessage),
    -- .vectors = ATCVectors.lua (divert list / vectors for any aircraft); nil until loaded, false if missing
    local ATC = {}

    local function decodeText(len, list)
        local bytes = {}
        for v in list:gmatch("%-?%d+") do
            v = tonumber(v) or 0
            if v < 0 then v = 0 end
            bytes[#bytes + 1] = string.char(math.floor(v / 65536) % 256, math.floor(v / 256) % 256, v % 256)
        end
        return table.concat(bytes):sub(1, len)
    end

    -- crew menu (copy of the F10 items, sent with key "menu")
    local menu = { items = {}, kids = {}, root = 0, cur = 0, page = 1, received = false,
                   keys = false, sel = 1, selFor = nil }   -- keys = opened with the Window key (v1.28)
    local updateMenu   -- forward
    local function crewName() return prof and prof.crew or "Crew" end

    local function resetMenu()
        menu.items, menu.kids, menu.root, menu.cur, menu.page, menu.received = {}, {}, 0, 0, 1, false
    end

    local RELOAD_ITEM = 900001          -- v1.02: id of the injected "Reload DCSCrew" item
    local function parseMenu(text)
        local items, kids = {}, {}
        for line in (text .. "\n"):gmatch("([^\n]*)\n") do
            local id, parent, kind, name = line:match("^(%d+),(%d+),([sc]),(.*)$")
            if id then
                id, parent = tonumber(id), tonumber(parent)
                items[id] = { id = id, parent = parent, sub = (kind == "s"), name = name }
                kids[parent] = kids[parent] or {}
                table.insert(kids[parent], id)
            end
        end
        for _, list in pairs(kids) do table.sort(list) end
        -- open straight into the crew submenu when it's the only top-level item
        local top = kids[0] or {}
        local root = (#top == 1 and items[top[1]].sub) and top[1] or 0
        -- v1.02: "Reload DCSCrew" at the end of the crew's main Settings submenu (a local item,
        -- never sent to the mission; two selections within 5 s reload, see menuPress)
        local settings
        for _, kid in ipairs(kids[root] or {}) do
            if items[kid].sub and items[kid].name == "Settings" then settings = kid; break end
        end
        if settings then
            items[RELOAD_ITEM] = { id = RELOAD_ITEM, parent = settings, sub = false, name = "Reload DCSCrew", localItem = true }
            kids[settings] = kids[settings] or {}
            table.insert(kids[settings], RELOAD_ITEM)
        end
        menu.items, menu.kids, menu.received = items, kids, true
        if menu.root ~= root or not (menu.cur == root or items[menu.cur]) then
            menu.cur, menu.page = root, 1
        end
        menu.root = root
        local n = 0; for _ in pairs(items) do n = n + 1 end
        log(crewName() .. " menu received (" .. n .. " items)")
        if updateMenu then updateMenu() end
    end

    local function addMessage(body)
        textCount = textCount + 1
        local key, text = body:match("^([%w_]+)\1(.*)$")
        if not key then return end
        text = text:gsub("\r", "")
        if key == "menu" then parseMenu(text)
        elseif key == "route" then
            if stripMap then stripMap.onRoute(text) end
        elseif key == "divert" then                       -- diversion strip map
            log("diversion strip map: " .. text:gsub("\n", " | "))
            if stripMap then stripMap.onDivert(text) end
        elseif key == "say" then
            local names = parseSay(text)
            bridgeCount = bridgeCount + 1
            log("readout: " .. text)
            enqueueList(names)
        elseif key == "units" then                        -- v1.09: Settings > Metric/Imperial
            local u = text:match("^%s*(%a+)%s*$")
            if u == "metric" or u == "imperial" then
                if config.units ~= u then config.units = u; saveConfig() end
                log("units: " .. u .. " [" .. prof.key .. "] (crew menu), saved")
                if prof.flags.UNITS then setFlag(prof.flags.UNITS, u == "metric" and 2 or 1) end
            else
                log("units: ignored " .. tostring(text))
            end
        else
            local I = inst()
            if I and I.onText then I.onText(key, text) end
        end
    end

    -- One call per poll: take a sound request (and clear it), read the profile's
    -- extra flag (Mosquito: drop cue), take a new crew message (and ack it), and
    -- tell the crew script the mod is here.
    local function pollSoundFlag()
        local P, st = prof, S()
        local F = P.flags
        local res = inServer(string.format(
            "local g, s = trigger.misc.getUserFlag, trigger.action.setUserFlag; " ..
            "local v = g('%s'); if v ~= 0 then s('%s', 0) end; s('%s', 1); %s" ..
            "local out = tostring(v) .. ',' .. tostring(g('%s')); local q = g('%s'); " ..
            "if q ~= 0 and q ~= %d then " ..
            "  local n = g('%s'); if n > %d then n = %d end; local t = {}; " ..
            "  for i = 0, math.ceil(n / 3) - 1 do t[#t + 1] = tostring(g(tostring(%d + i))) end; " ..
            "  s('%s', q); out = out .. '|' .. tostring(q) .. '|' .. tostring(n) .. '|' .. table.concat(t, ',') " ..
            "end; return out",
            F.SOUND, F.SOUND, F.PRESENT,
            F.UNITS and string.format("s('%s', %d); ", F.UNITS, config.units == "metric" and 2 or 1) or "",   -- v1.09
            F.CUE or F.PRESENT, F.TEXT_SEQ, st.lastTextSeq,
            F.TEXT_LEN, TEXT_MAXLEN, TEXT_MAXLEN, P.textData, F.TEXT_ACK))
        if not res then return end
        local idStr, extraStr, rest = tostring(res):match("^(%-?[%d%.e%+]+),(%-?[%d%.e%+]+)(.*)$")
        local I = st.inst
        if extraStr and F.CUE and I and I.onExtraFlag then I.onExtraFlag(tonumber(extraStr)) end
        local seq, len, list
        if rest then seq, len, list = rest:match("^|(%d+)|(%d+)|(.*)$") end
        if seq then
            st.lastTextSeq = tonumber(seq)
            local ok, err = pcall(function() addMessage(decodeText(tonumber(len), list)) end)
            if not ok then log("message decode error: " .. tostring(err)) end
        end
        local id = tonumber(idStr)
        if not id or id == 0 then return end
        local name = P.soundIds[id]
        bridgeCount = bridgeCount + 1
        if name then
            log("flag " .. F.SOUND .. " = " .. id .. " -> " .. name)
            enqueue(name)
        else
            log("flag " .. F.SOUND .. " = " .. id .. ": no sound with that id")
            lastSound = "id " .. id .. " (unknown)"
        end
    end

    ------------------------------------------------------------
    -- Own-aircraft data (Export API)
    ------------------------------------------------------------
    local function ownshipText()
        if not (Export and Export.LoGetSelfData) then return "Export API not available" end
        if Export.LoIsOwnshipExportAllowed and not Export.LoIsOwnshipExportAllowed() then
            return "Own-aircraft data blocked by this server"
        end
        local d = Export.LoGetSelfData()
        if not d then return "No aircraft data (not in a cockpit?)" end
        local magHdg = Export.LoGetMagneticYaw and Export.LoGetMagneticYaw()
        local ias    = Export.LoGetIndicatedAirSpeed and Export.LoGetIndicatedAirSpeed()
        local alt    = Export.LoGetAltitudeAboveSeaLevel and Export.LoGetAltitudeAboveSeaLevel()
        local hdgT   = d.Heading and (math.deg(d.Heading) % 360)
        local parts = {}
        if hdgT   then parts[#parts + 1] = string.format("HDG %03.0f°T", hdgT) end
        if magHdg then parts[#parts + 1] = string.format("%03.0f°M", math.deg(magHdg) % 360) end
        if alt    then parts[#parts + 1] = (configLoaded and config.units == "metric") and string.format("ALT %.0f m", alt)
                                         or string.format("ALT %.0f ft", alt * 3.28084) end   -- v1.09: Metric/Imperial
        if ias    then parts[#parts + 1] = string.format("IAS %.0f mph", ias * 2.23694) end
        if d.LatLongAlt then
            parts[#parts + 1] = string.format("\n    POS %.4f, %.4f", d.LatLongAlt.Lat, d.LatLongAlt.Long)
        end
        return table.concat(parts, "  ")
    end

    ------------------------------------------------------------
    -- Load MIST + the crew script into the mission (net.dostring_in("mission",
    -- 'a_do_script(...)') reaches the mission scripting environment).
    ------------------------------------------------------------
    local function luaPath(p) return (p:gsub("\\", "/")) end

    -- DF beacon sound: DCS plays only sounds packed in the mission, so look for
    -- one in the .miz (zip names are stored as plain text in the file).
    -- Returns "l10n/DEFAULT/<name>", false (none) or nil (unknown).
    local function findBeaconSound()
        local okP, path = pcall(function() return DCS.getMissionFilename and DCS.getMissionFilename() end)
        if not okP or type(path) ~= "string" or path == "" then return nil end
        local f = io.open(path, "rb")
        if not f then log("DF beacon: can't open the mission file " .. path); return nil end
        -- file:seek isn't there in the DCS hook environment - read the whole file when it's missing
        local data
        if type(f.seek) == "function" then
            local size = f:seek("end") or 0
            local tail = 8 * 1024 * 1024    -- the zip directory is at the end
            f:seek("set", math.max(0, size - tail))
            data = f:read("*a") or ""
        else
            data = f:read("*a") or ""
            if #data > 8 * 1024 * 1024 then data = data:sub(-8 * 1024 * 1024) end
        end
        f:close()
        local want = tostring(config.dfBeaconSound or ""):lower()
        local other
        for name in data:gmatch("l10n/DEFAULT/([%w%s_%-%.%(%)]-%.[oO][gG][gG])") do
            local low = name:lower()
            if low == want then return "l10n/DEFAULT/" .. name end
            if not other and (low:find("morse", 1, true) or low:find("beacon", 1, true)) then other = name end
        end
        return other and ("l10n/DEFAULT/" .. other) or false
    end

    -- v1.24: on a multiplayer client no DF beacon can be put on the air, so the crew gets the
    -- map's NDBs (Common\Radio\MapRadio.lua R.ndbs: Mods\terrains\<map>\Beacons.lua) and
    -- Nearest > Tune Radios > ADF / R1155 to Beacon tunes the closest one within 5 NM of the
    -- divert target. Returns the extra fields of the crew's DF settings global.
    -- ASSUMED: lfs.currentdir() is the DCS install folder in the hooks state on a client
    -- (Mods\terrains is read relative to it; else "No NDB list for this map").
    local function clientNdbs()
        local pathR = COMMON_DIR .. [[Radio\MapRadio.lua]]
        local okR, mk = pcall(dofile, pathR)
        if not okR or type(mk) ~= "function" then
            log("client NDBs: " .. pathR .. " didn't load: " .. tostring(mk))
            return string.format(", client = true, ndbs = {}, ndbErr = %q", "MapRadio.lua missing")
        end
        local R = mk({ log = log, lfs = lfs,
            getTheatre = function() local m = DCS.getCurrentMission(); return m and m.mission and m.mission.theatre end,
            installDir = function() return lfs.currentdir and lfs.currentdir() or nil end,
            folder = function() return config.terrainsFolder end })
        local list, err = R.ndbs()
        local rows = {}
        for _, n in ipairs(list or {}) do
            rows[#rows + 1] = string.format("{ name = %q, cs = %q, hz = %d, x = %.0f, z = %.0f }",
                n.name, n.callsign, n.hz, n.x, n.z)
        end
        log("client: " .. #rows .. " NDB(s) for Nearest > Tune Radios" .. (err and (" (" .. tostring(err) .. ")") or ""))
        return ", client = true, ndbs = { " .. table.concat(rows, ", ") .. " }" ..
            (err and string.format(", ndbErr = %q", tostring(err)) or "")
    end

    -- v1.38 (Toni, 17 Dec; NOT TESTED IN DCS): a mission without a beacon sound gets one at load,
    -- without touching the .miz. DCS unpacks the loaded mission into <temp>\Mission\ (MOOSE uses
    -- lfs.tempdir() .. "Mission\\l10n\\DEFAULT" for its sound path); the crew's transmitters play
    -- "l10n/DEFAULT/<name>", so Common\Tools\Y_morse_code.ogg is copied there. ASSUMED: DCS reads the
    -- sound from that folder (not only from the .miz) - the log line tells. Not on a multiplayer
    -- client (no transmitters there). Special page "Add beacon sound" (config beaconSoundAuto).
    -- Returns "l10n/DEFAULT/<name>" or nil.
    local function autoBeaconSound()
        if config.beaconSoundAuto == false then return nil end
        local okMp, mp = pcall(function() return DCS.isMultiplayer() end)
        local okS, srv = pcall(function() return DCS.isServer() end)
        if okMp and mp and not (okS and srv) then return nil end
        local name = "Y_morse_code.ogg"
        local src = COMMON_DIR .. [[Tools\]] .. name
        local okT, tmp = pcall(function() return lfs.tempdir() end)
        if not okT or type(tmp) ~= "string" or tmp == "" then log("DF beacon: no temp folder - beacon sound not added"); return nil end
        if not tmp:find("[\\/]$") then tmp = tmp .. "\\" end
        local dir = tmp .. [[Mission\l10n\DEFAULT\]]
        if lfs.attributes(dir, "mode") ~= "directory" then
            log("DF beacon: " .. dir .. " not there - beacon sound not added"); return nil
        end
        local dst = dir .. name
        if lfs.attributes(dst, "mode") ~= "file" then
            local fi = io.open(src, "rb")
            if not fi then log("DF beacon: " .. src .. " missing - beacon sound not added"); return nil end
            local data = fi:read("*a"); fi:close()
            local fo = io.open(dst, "wb")
            if not fo then log("DF beacon: can't write " .. dst .. " - beacon sound not added"); return nil end
            fo:write(data); fo:close()
        end
        log("DF beacon: no beacon sound in the mission - added " .. name .. " to the loaded mission (" .. dst ..
            "); if the beacons stay silent, use " .. RL.rootRel .. [[Common\Tools\Add beacon sound.pyw]])
        return "l10n/DEFAULT/" .. name
    end

    local function beaconSettings(P)
        local snd = findBeaconSound()
        if snd == false then snd = autoBeaconSound() or false end
        if snd then log("DF beacon sound in the mission: " .. snd)
        elseif snd == false then log("DF beacon: no beacon sound in this mission (" .. tostring(config.dfBeaconSound) ..
            ") - beacons will be silent; add one with " .. RL.rootRel .. [[Common\Tools\Add beacon sound.pyw]]) end
        local hz = P.divertHz(tonumber(config.dfDivertFrequency))
        -- Middle Way r2: the mission bridge is up (Sandbox mode, SP / host) - transmitters and marks
        -- work through the mission, so neither client nor sandbox: bridge = true (only what needs
        -- mission events the bridge doesn't forward stays "not available"), no DF truck (no MIST
        -- mist.dynAdd in the client world: a point transmitter).
        local bridge = CL.bridgeOn and CL.bridgeOn()
        local extra = ""
        if bridge then
            extra = ", bridge = true" .. (clientNdbs():gsub("^, client = true", ""))
        elseif CL.on() then
            extra = clientNdbs() .. ((CL.sandbox and CL.sandbox()) and ", sandbox = true" or "")   -- Middle Way r1: sandbox = "not available in Sandbox mode"
        end
        return string.format("%s = { sound = %s, truck = %s, unitType = %q, power = %s, divertHz = %d%s }", P.dfGlobal,
            snd and string.format("%q", snd) or tostring(snd), tostring(config.dfBeaconTruck ~= false and not bridge),
            tostring(config.dfBeaconUnitType or P.dfUnitType), tostring(tonumber(config.dfBeaconPower) or 100),
            math.floor(hz + 0.5), extra)
    end

    -- v1.37 (Toni, 17 Dec 2026; not tested in DCS): the crew call settings for the crew script, set
    -- before it loads (mission state and client world alike): DCSCREW_CALLS = { slipOn, slipHold,
    -- turnOn, turnDeg }. A script without it (older mod) keeps its own defaults.
    function RL.callSettings()
        local c = config or {}
        local hold = tonumber(c.ballThresholdTime) or 4
        if hold ~= hold or hold < 0.5 then hold = 0.5 elseif hold > 60 then hold = 60 end
        local deg = tonumber(c.turnForTrackDeg) or 10
        if deg ~= deg or deg < 5 then deg = 5 elseif deg > 90 then deg = 90 end
        return string.format("DCSCREW_CALLS = { slipOn = %s, slipHold = %s, turnOn = %s, turnDeg = %s }",
            tostring(c.sideslipCalls ~= false), tostring(hold), tostring(c.turnForTrackCalls ~= false), tostring(deg))
    end

    local function buildLoader(P, mistPath, navPath)
        local okB, df = pcall(beaconSettings, P)
        if not okB then log("DF beacon settings error: " .. tostring(df)); df = "" end
        local okC, calls = pcall(RL.callSettings)
        if not okC then log("crew call settings error: " .. tostring(calls)); calls = "" end
        local F, G, C = P.flags, P.missionGlobal, P.crew
        return table.concat({
            df,
            calls,
            "trigger.action.setUserFlag('" .. F.PRESENT .. "', 1)",
            "if mist then trigger.action.setUserFlag('" .. F.MIST .. "', 2) else",
            "  local ok, err = pcall(dofile, " .. string.format("%q", mistPath) .. ")",
            "  if ok and mist then trigger.action.setUserFlag('" .. F.MIST .. "', 1)",
            "  else trigger.action.setUserFlag('" .. F.MIST .. "', -1); env.error('DCSCrew: MIST failed: ' .. tostring(err)) end",
            "end",
            "if " .. G .. " then trigger.action.setUserFlag('" .. F.NAV .. "', 2)",
            "elseif not mist then trigger.action.setUserFlag('" .. F.NAV .. "', -1); env.error('DCSCrew: " .. C .. " not loaded - MIST missing')",
            "else",
            "  local ok, err = pcall(dofile, " .. string.format("%q", navPath) .. ")",
            "  if ok and " .. G .. " then trigger.action.setUserFlag('" .. F.NAV .. "', 1)",
            "  else trigger.action.setUserFlag('" .. F.NAV .. "', -1); env.error('DCSCrew: " .. C .. " failed: ' .. tostring(err)) end",
            "end",
            "do local a, b = tostring(" .. G .. " or ''):match('^(%d+)%.(%d+)'); trigger.action.setUserFlag('" .. F.NAVVER .. "', a and (tonumber(a) * 100 + tonumber(b)) or 0) end",   -- major*100 + minor, so 3.10 isn't 3.1
        }, "\n")
    end

    -- v1.30: sandbox-first profiles (P.sandboxFirst, the SA342 Gazelle; Toni, 15 Dec 2026). The crew
    -- runs in the client sandbox (Common\Client: LoGet* / LoSetCommand / GetDevice / Export objects /
    -- onRadioMessage ATC) in single player and as the host as well, even when the mission state
    -- answers - so it runs the same in SP, as host and as an MP client. One log line per mission.
    -- Another aircraft whose profile isn't sandbox-first: back to the mission state (CL.unforce).
    -- Middle Way release 1 (15 Dec 2026, not yet tested in DCS): DCS Options > Special > DCSCrew
    -- "Crew runs in: Auto / Mission scripting / Sandbox" (top-level crewRunsIn = "auto" / "mission" /
    -- "sandbox"; nil = auto). Auto = as before (mission state in SP / host, client world on an MP
    -- client, client mode in a protected mission). Mission scripting = the same in release 1 (it only
    -- fixes the choice for later releases). Sandbox = every crew runs in the client world in single
    -- player and as the host too, the same way as the Gazelle (CL.force(.., true)). The Gazelle is
    -- always Sandbox. The setting is read once per mission (at the first aircraft check): a change
    -- applies from the next mission.
    -- ASSUMED (not tested in DCS): the client world's Export data (LoGetSelfData, LoGetWorldObjects, GetDevice)
    -- is all there in single player / as the host, as on an MP client with export allowed.
    -- v1.39 (Toni, 18 Dec: "Having sandbox and mission scripting modes is confusing for new users"):
    -- one mode only - Sandbox with the mission bridge. The "Crew runs in" selector is gone; a
    -- crewRunsIn = "mission" left in DCSCrewConfig.lua by an older version is ignored (one log line).
    function RL.crewEnv()
        if not RL.crewEnvNoted and type(store) == "table" and tostring(store.crewRunsIn or ""):lower() == "mission" then
            RL.crewEnvNoted = true
            log("Crew runs in: Mission scripting (DCSCrewConfig.lua, older version) ignored - v1.39 has Sandbox mode only")
        end
        RL.crewEnvM = "sandbox"
        return "sandbox"
    end
    function RL.wantsSandbox(P)
        if not P then return false end
        RL.crewEnv()
        -- the offline tests only (test/*/harness.lua stand-ins run the crew scripts in a stand-in mission
        -- state); never set in DCS
        if not P.sandboxFirst and rawget(_G, "DCSCREW_DEFAULT_CREW_ENV") == "mission" then return false end
        return true
    end
    -- the note shown once when Sandbox mode starts for an aircraft: what single player loses
    -- (P.sandboxLosses: { { short = "F10 marks", text = "..." }, ... }); nil for the Gazelle.
    -- Toni, 15 Dec 2026 ("some servers might have aircraft export but not object export"): the
    -- note is built when it is shown (Client.lua CL.ready) from what this mission allows:
    -- note.build({ own = aircraft export allowed, obj = object export allowed, objWhy = why not }).
    -- Object export off: the missile / threat calls and the moving ships are added; aircraft
    -- export off: said too. note.log / text / status are the build with both allowed.
    -- Middle Way r2: av.bridge = the single-player mission bridge is up - the losses tagged
    -- bridge = true (F10 marks, DF beacons, flares; 16 Dec: hit / gunfire calls, bomb reports) are left out.
    function RL.sandboxNote(P)
        if not (P and not P.sandboxFirst and type(P.sandboxLosses) == "table" and #P.sandboxLosses > 0) then return nil end
        local note = {}
        function note.build(av)
            av = type(av) == "table" and av or {}
            local short, long, back = {}, {}, {}
            if av.own == false then
                short[#short + 1] = "aircraft export"
                long[#long + 1] = "aircraft export is off in this mission - no own-aircraft data (position, speed, fuel, ammo), so the crew can't navigate or call"
            end
            for _, l in ipairs(P.sandboxLosses) do
                if not (av.bridge and l.bridge) then   -- Middle Way r2: back through the mission bridge
                    short[#short + 1] = tostring(l.short or l.text)
                    long[#long + 1] = tostring(l.text or l.short)
                else
                    back[#back + 1] = tostring(l.short or l.text)
                end
            end
            if av.obj == false then
                short[#short + 1] = "threat calls"
                long[#long + 1] = "missile and threat calls, and moving ships in the divert list (object export is off in this mission" ..
                    (av.objWhy and (": " .. tostring(av.objWhy)) or "") .. ")"
            end
            return {
                log = P.label .. ": Sandbox mode - not available in single player here: " .. table.concat(long, "; ") ..
                    ((av.bridge and #back > 0) and (" (" .. table.concat(back, ", ") .. " work through the mission bridge)") or ""),
                text = "DCSCrew: Sandbox mode - the " .. tostring(P.crew) .. " runs on this PC. Not available here: " ..
                    table.concat(long, "; ") .. ".",
                status = "Sandbox mode - off here: " .. table.concat(short, ", "),
            }
        end
        local full = note.build({ own = true, obj = true })
        note.log, note.text, note.status = full.log, full.text, full.status
        return note
    end
    local function sandboxMode(P)
        if not (CL.force and CL.on) then return end
        if RL.wantsSandbox(P) then
            local okMp, mp = pcall(function() return DCS.isMultiplayer() end)
            local okS, srv = pcall(function() return DCS.isServer() end)
            local where = (okMp and mp == true) and ((okS and srv == true) and "host" or "multiplayer client") or "single player"
            local first = P.sandboxFirst
            if where ~= "multiplayer client" then
                CL.force((first and "sandbox-first: " or "sandbox: ") .. P.key, true, RL.sandboxNote(P))
            end
            if RL.sandboxLogged ~= P.key then
                RL.sandboxLogged = P.key
                if first then
                    log(P.label .. ": sandbox-first - crew runs in client/sandbox mode (" .. where ..
                        "), mission environment not used")
                else
                    log(P.label .. ": crew runs in client/sandbox mode (" .. where ..
                        "), mission environment not used")
                end
            end
        elseif CL.sandbox and CL.sandbox() and CL.unforce then
            if CL.unforce("aircraft " .. tostring(P and P.key or "without a profile") .. " doesn't run in Sandbox") then
                RL.sandboxLogged = nil
                if RL.clientResume then RL.clientResume("sandbox off") end
            end
        end
    end
    RL.sandboxMode = sandboxMode

    local function canLoadHere()
        local mp = DCS.isMultiplayer and DCS.isMultiplayer()
        local server = DCS.isServer and DCS.isServer()
        return (not mp) or server or CL.ready()   -- v1.23: or a client's own world (Common\Client)
    end

    local function tryLoadNavigator()
        local P, st = prof, S()
        if st.loadState ~= "idle" or not config.autoLoadNavigator then return end
        local C = P.crew
        if RL.wantsSandbox(P) and not CL.on() then sandboxMode(P) end   -- v1.30 / Middle Way r1 (before the aircraft check)
        if CL.on() then                    -- v1.23: a client - into its own world, once that is up
            if not CL.ready() then
                local why = CL.blocked()
                if why then
                    st.loadState, st.navStatus = "skipped", why
                    log(C .. " not loaded: " .. why)
                end
                return
            end
        elseif not canLoadHere() then
            st.loadState, st.navStatus = "skipped", "not loaded - someone else's server"
            log(C .. " not loaded: multiplayer on someone else's server")
            return
        end
        local mistPath = COMMON_DIR .. config.mistFile
        local navPath  = P.dir .. config.navigatorFile
        if lfs.attributes(navPath, "mode") ~= "file" then
            st.loadState, st.navStatus = "skipped", "not loaded - file missing"
            log(C .. " not loaded: file not found: " .. navPath)
            return
        end
        if lfs.attributes(mistPath, "mode") ~= "file" then
            log("MIST file not found: " .. mistPath .. " - relying on the mission's own MIST")
        end
        -- clear old status, then load
        inServer(string.format("trigger.action.setUserFlag('%s', 0); trigger.action.setUserFlag('%s', 0)",
            P.flags.MIST, P.flags.NAV))
        local code = "a_do_script(" .. string.format("%q", buildLoader(P, luaPath(mistPath), luaPath(navPath))) .. ")"
        local client = CL.on()
        local ok, res, success = pcall(client and CL.dostringIn or net.dostring_in, "mission", code)
        if not ok or success == false then
            local blocked = tostring(res):find("Invalid state name", 1, true) ~= nil
            -- v1.25: single player with the mission state blocked - a protected
            -- (encrypted) mission: this mission's crew runs in client mode (Common\Client), as on
            -- someone else's server; tryLoadNavigator tries again there (loadState stays idle).
            -- ASSUMED: "Invalid state name" (Toni's protected-campaign log, 13 Dec) is what DCS
            -- answers for a protected mission; any other failure here falls back the same way.
            local okMp, mp = pcall(function() return DCS.isMultiplayer() end)
            if not client and CL.force and not (okMp and mp == true) then   -- single player only
                if blocked then
                    log("protected mission - crew in client mode (mission scripting blocked)")
                else
                    log(C .. ": net.dostring_in('mission') failed: " .. tostring(res) ..
                        " - check autoexec.cfg allows \"mission\"; crew in client mode for this mission")
                end
                CL.force(blocked and "protected mission" or ("'mission' state: " .. tostring(res)))
                st.navStatus = blocked and "protected mission - starting in client mode" or "starting in client mode"
                return
            end
            st.loadState, st.navStatus = "skipped", "not loaded - no 'mission' access"
            log(C .. " not loaded: net.dostring_in('mission') failed: " .. tostring(res) ..
                ((blocked or client) and "" or " - check autoexec.cfg allows \"mission\""))
            return
        end
        st.loadState, st.loadSentAt, st.crewN = "sent", now(), nil
        st.navStatus = "loading..."
        -- v1.36 (Toni's v1.35 log): say which client mode - the Gazelle's sandbox-first said "protected mission"
        local how = ""
        if CL.forced and CL.forced() then
            local okL, lab = pcall(CL.label)
            how = ", " .. tostring(okL and lab or "protected mission")
            if CL.bridgeOn then
                local okB, b = pcall(CL.bridgeOn)
                how = how .. ((okB and b) and ", mission bridge up" or ", no mission bridge")
            end
        end
        log(client and ("loading " .. C .. " into this client's world (Common\\Client" .. how .. ")")
            or ("loading MIST + " .. C .. " into the mission"))
    end

    local MIST_TEXT = { [1] = "MIST loaded by mod", [2] = "mission's own MIST", [-1] = "MIST failed (see dcs.log)" }
    local NAV_TEXT  = { [1] = "loaded by mod", [2] = "already loaded by the mission", [-1] = "failed (see dcs.log)" }

    local function checkLoadResult()
        local P, st = prof, S()
        if st.loadState ~= "sent" then return end
        local res = inServer(string.format(
            "return string.format('%%d,%%d,%%d', trigger.misc.getUserFlag('%s'), trigger.misc.getUserFlag('%s'), trigger.misc.getUserFlag('%s'))",
            P.flags.MIST, P.flags.NAV, P.flags.NAVVER))
        local m, n, v = tostring(res):match("^(%-?%d+),(%-?%d+),(%-?%d+)$")
        m, n, v = tonumber(m), tonumber(n), tonumber(v)
        if n and n ~= 0 then
            st.loadState, st.crewN = "done", n         -- v1.20: 1 / 2 = the crew script runs (strip-map mode)
            local ver = (v and v > 0) and string.format(P.verFormat, math.floor(v / 100), v % 100) or ""
            st.navStatus = ver .. (NAV_TEXT[n] or tostring(n)) .. ", " ..
                (CL.on() and ("on this PC (" .. CL.label() .. ")") or (MIST_TEXT[m] or "MIST ?"))   -- v1.23
            log(P.crew .. " " .. st.navStatus)
            if P.loadNote then P.loadNote(n, v, ver, log) end
        elseif now() - st.loadSentAt > 10 then
            st.loadState, st.navStatus, st.crewN = "done", "no answer from the mission (see dcs.log)", 0
            log(P.crew .. " load: no status after 10 s - is a_do_script available in this DCS version?")
        end
    end

    ------------------------------------------------------------
    -- Aircraft detection
    ------------------------------------------------------------
    local inMission = false
    local unitType
    local unitProf             -- profile matching the player's aircraft, nil if none
    local function inAircraft(P) return unitProf ~= nil and unitProf == P end
    -- in a mission, in an aircraft no profile is for
    local function otherAircraft() return inMission and unitType ~= nil and unitProf == nil end
    -- an old MosquitoCrew / HueyCrew hook is running for this aircraft (it replaced its voice global)
    local function oldRunning(P)
        P = P or prof
        local st = PS[P]
        return st and st.voiceFn and P.voiceGlobal and rawget(_G, P.voiceGlobal) ~= st.voiceFn or false
    end

    local updateWindow -- forward
    local switchProfile -- forward
    local hide          -- forward

    -- v1.02 (item 10): tell every crew script loaded this mission to look for its player unit
    -- again (flag RESCAN += 1) after a slot change / aircraft change. Not at load: a script the
    -- mission already runs keeps its selections.
    local function rescan(why)
        if not inMission then return end
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            if P.flags and P.flags.RESCAN and st and (st.loadState == "done" or st.loadState == "sent") then
                inServer(string.format("trigger.action.setUserFlag('%s', trigger.misc.getUserFlag('%s') + 1) return 'ok'",
                    P.flags.RESCAN, P.flags.RESCAN))
                if st.inst and st.inst.slotChange then pcall(st.inst.slotChange) end
                log(P.crew .. ": rescan for the player unit (" .. tostring(why) .. ")")
            end
        end
    end
    RL.rescan = rescan

    local function checkAircraft()
        -- v1.20: only in a running mission (onMissionLoadEnd .. onSimulationStop). After the
        -- stop DCS still reports the last aircraft in the main menu (greeting replayed there);
        -- onSimulationStop clears unitType, so the next mission detects and greets again.
        if not inMission then return end
        local t = DCS.getPlayerUnitType and DCS.getPlayerUnitType() or nil
        if t == "" then t = nil end
        local u = DCS.getPlayerUnit and DCS.getPlayerUnit() or nil
        if t == unitType then
            if u ~= RL.playerUnit then              -- same type, other unit (slot change)
                local old = RL.playerUnit
                RL.playerUnit = u
                if old ~= nil and u ~= nil then rescan("player unit " .. tostring(old) .. " -> " .. tostring(u)) end
                if stripMap and stripMap.slotChange then pcall(stripMap.slotChange) end   -- v1.20: mission route
            end
            return
        end
        RL.playerUnit = u
        if unitType ~= nil or t ~= nil then rescan("aircraft " .. tostring(unitType) .. " -> " .. tostring(t)) end
        unitType = t
        local was = unitProf
        unitProf = profileFor(t)
        log("player aircraft: " .. tostring(t) .. (unitProf and (" (" .. unitProf.label .. ")") or ""))
        -- v1.52 probe (Toni, 27 Dec): can the hook read the terrain for a strip map fallback (contours / water,
        -- as the Su-25A phone mod draws its map)? Logs, once per DCS session: which terrain functions exist,
        -- a few heights and surface types near the aircraft, and the time for 10,000 GetHeight calls.
        if not RL.terrainProbed then
            RL.terrainProbed = true
            pcall(function()
                local T = rawget(_G, "Terrain")
                if type(T) ~= "table" then local ok, m = pcall(require, "terrain"); T = ok and type(m) == "table" and m or nil end
                if not T then log("terrain probe: no terrain module in the hook"); return end
                local has = {}
                for _, f in ipairs({ "GetHeight", "GetSurfaceType", "GetSurfaceHeightWithSeabed", "isVisible", "getRunwayList", "GetTerrainConfig" }) do
                    has[#has + 1] = f .. (type(T[f]) == "function" and "=yes" or "=no")
                end
                log("terrain probe: " .. table.concat(has, " "))
                local Ex = rawget(_G, "Export")
                local me = Ex and Ex.LoGetSelfData and Ex.LoGetSelfData()
                local x0, z0 = 0, 0
                if type(me) == "table" and type(me.Position) == "table" then x0, z0 = me.Position.x or 0, me.Position.z or 0 end
                local out = {}
                for i = 0, 4 do
                    local x, z = x0 + i * 2000, z0 + i * 2000
                    local okH, h = pcall(T.GetHeight, x, z)
                    local st = "-"
                    if type(T.GetSurfaceType) == "function" then local okS, v = pcall(T.GetSurfaceType, x, z); st = okS and tostring(v) or ("err " .. tostring(v)) end
                    out[#out + 1] = string.format("(%.0f,%.0f) h=%s s=%s", x, z, okH and string.format("%.1f", tonumber(h) or -1) or "err", st)
                end
                log("terrain probe: " .. table.concat(out, " | "))
                if type(T.GetHeight) == "function" then
                    local c0 = os.clock()
                    for i = 1, 10000 do T.GetHeight(x0 + (i % 100) * 150, z0 + math.floor(i / 100) * 150) end
                    log(string.format("terrain probe: 10,000 GetHeight calls in %.1f ms", (os.clock() - c0) * 1000))
                end
                if type(T.GetSurfaceType) == "function" then
                    local c0 = os.clock()
                    for i = 1, 10000 do T.GetSurfaceType(x0 + (i % 100) * 150, z0 + math.floor(i / 100) * 150) end
                    log(string.format("terrain probe: 10,000 GetSurfaceType calls in %.1f ms", (os.clock() - c0) * 1000))
                end
            end)
        end
        -- v1.24: crew unticked on DCS Options > Special > DCSCrew (config[<profile>].crewOn = false):
        -- this aircraft is handled like one without a profile - no crew script (SP, host or
        -- client), voices, wheel items or Mosquito auto bomb panel; the strip map stays
        RL.crewOffType = nil
        if unitProf and type(store) == "table" and type(store[unitProf.key]) == "table" and store[unitProf.key].crewOn == false then
            log("crew off for " .. tostring(t) .. " (Special page)")
            RL.crewOffType, unitProf = t, nil
        end
        sandboxMode(unitProf)                     -- v1.30: sandbox-first profile -> client mode (SP / host too)
        local switched = unitProf and unitProf ~= prof
        if switched then switchProfile(unitProf) end
        if unitProf and unitProf ~= was then
            if CL.down() then                     -- v1.24: no greeting from a crew that is stood down
                log("greeting skipped - crew stood down on this server")
            elseif config.greetingSound and config.greetingSound ~= "" and findSound(prof, config.greetingSound) then
                play(config.greetingSound)
            end
        end
        if otherAircraft() and hide then
            if not RL.crewOffType then
                log("no DCSCrew profile for " .. tostring(t) .. " - window, keys and crew off (strip map only)")
            end
            hide()
        end
        if updateWindow then updateWindow() end
        -- v1.20: this aircraft's strip-map leg keys (switchProfile re-applies them itself);
        -- a route read from the mission belongs to the old unit
        if not switched and RL.applyHotkeys then RL.applyHotkeys() end
        if stripMap and stripMap.slotChange then pcall(stripMap.slotChange) end
    end

    ------------------------------------------------------------
    -- Crew window (one window, retitled per profile)
    ------------------------------------------------------------
    local window, windowDefaultSkin, textBox, box, menuBox, setBox
    local menuHLOn = {}                      -- per menu button: wheel skin set (false / true; nil = .dlg skin)
    local WH = { skin = {}, skinHL = {} }    -- wheel: layout, skins, picture (one table: Lua's local limit)

    local function skinCopy(t)
        if type(t) ~= "table" then return t end
        local c = {}
        for k, v in pairs(t) do c[k] = skinCopy(v) end
        return c
    end

    -- wheel buttons: no background (the picture shows through), amber text; white when hot (highlighted:
    -- the gold wedge behind it). v1.40 (Toni, 19 Dec: the mouse hover made the text vanish): the hover / pressed
    -- states keep the amber text - white on the light-grey wheel couldn't be seen; the mouse hover highlights the
    -- wedge instead (WH.hover, below)
    function WH.makeSkin(skin, hot)
        local c = skinCopy(skin)
        if type(c) ~= "table" then return nil end
        c.skinData = c.skinData or {}
        c.skinData.states = c.skinData.states or {}
        local states = c.skinData.states
        states.released = states.released or { {} }
        for name, st in pairs(states) do
            if type(st) == "table" then
                if #st == 0 then st[1] = {} end
                for _, e in pairs(st) do
                    if type(e) == "table" then
                        e.bkg = { center_center = "0x00000000" }
                        e.text = e.text or {}
                        e.text.color = hot and WH.TEXT_HOT or WH.TEXT
                    end
                end
            end
        end
        return c
    end

    local function setMenuHighlight(i, b, on)
        local sk = on and WH.skinHL[i] or WH.skin[i]
        if not sk or menuHLOn[i] == on then return end
        local ok = pcall(b.setSkin, b, sk)
        if ok then menuHLOn[i] = on end
    end

    -- v1.40 (Toni, 19 Dec): the mouse over a wedge highlights it as the keys do (gold wedge, white text);
    -- leaving it goes back to the key selection. ASSUMED (not tested in DCS): dxgui buttons have
    -- addMouseEnterCallback / addMouseLeaveCallback; without them the hover keeps the amber text (logged once).
    -- v1.41: the widget the mouse is on (b) - a slice's text button or one of its WheelHit cells.
    -- v1.42 (Toni's v1.41 video: moving off the wheel jumped back to the last key selection): the mouse
    -- selects - entering a slice moves the menu selection there (WH.selectSlot) and it stays when the mouse
    -- leaves; the menu keys carry on from it. A leave changes nothing; a menu key clears the mouse slot.
    function WH.hover(i, on, b)
        if not on then return end
        if WH.hoverSlot == i and WH.hoverOwner == b then return end
        WH.hoverSlot, WH.hoverOwner = i, b
        if WH.selectSlot then pcall(WH.selectSlot, i) end
        if updateMenu then pcall(updateMenu) end
    end
    function WH.addHover(i, b, quiet)
        if not b then return end
        local okE = type(b.addMouseEnterCallback) == "function" and pcall(b.addMouseEnterCallback, b, function()
            if RL.dead then return end
            local ok, err = pcall(WH.hover, i, true, b)
            if not ok then log("menu wheel hover error: " .. tostring(err)) end
        end)
        local okL = type(b.addMouseLeaveCallback) == "function" and pcall(b.addMouseLeaveCallback, b, function()
            if RL.dead then return end
            local ok, err = pcall(WH.hover, i, false, b)
            if not ok then log("menu wheel hover error: " .. tostring(err)) end
        end)
        if i == 1 and not quiet then
            log("menu wheel: mouse hover " .. ((okE and okL) and "highlights the wedge (enter / leave callbacks)"
                or "keeps the amber text (no mouse enter / leave callbacks on this DCS)"))
        end
    end
    local windowSkinHidden = Skin.windowSkinChatMin()
    local isHidden = true
    local panel = "menu"        -- "menu" or "settings"
    local setInfo = ""

    local function volumeText()
        local v = volumeLevel()
        return "Voice volume: " .. (v == 0 and "off" or (v .. "%"))
    end

    local function updateSettings()
        if not setBox then return end
        setBox.LblVol:setText(volumeText())
        local I = inst()
        local defaultInfo = "Keys: type e.g. Ctrl+v, or w / Ctrl+w for the menu keys (names: DCS World\\dxgui\\bind\\KeyNames.txt), " ..
            "then Apply or Enter. Esc leaves the box. Menu keys are saved for this aircraft." .. ((I and I.settingsInfo) and (" " .. I.settingsInfo()) or "")
        setBox.SetInfo:setText(setInfo ~= "" and setInfo or defaultInfo)
    end

    function updateWindow()
        if not textBox then return end
        local I, st = inst(), S()
        local active = inAircraft(prof)
        local lines = {
            "Aircraft: " .. (unitType or "none") ..
                (active and (" (" .. prof.label .. ")") or "") ..
                "   Sounds: " .. #soundFiles .. "   Volume " .. (volumeLevel() == 0 and "off" or (volumeLevel() .. "%")),
            crewName() .. ": " .. tostring(st.navStatus) .. ((I and I.statusExtra) and ("   " .. I.statusExtra()) or ""),
            "Voice: " .. bridgeCount .. " line(s)" ..
                (#queue > 0 and (", " .. #queue .. " waiting") or "") .. "   Last: " .. lastSound,
        }
        if I and I.statusLines then
            for _, l in ipairs(I.statusLines() or {}) do lines[#lines + 1] = l end
        end
        if statusLine ~= "" then lines[#lines + 1] = statusLine end
        if RL.warnLine then lines[#lines + 1] = RL.warnLine end   -- v1.23: e.g. the old Scripts\DCSCrew folder
        textBox:setText(table.concat(lines, "\n"))
        if statusLine ~= WH.stText then WH.stText, WH.stAt = statusLine, now() end
        WH.showTitle()
        if menuBox and menuBox.RadioInfo then
            menuBox.RadioInfo:setText(I and I.radioInfo and I.radioInfo(active) or "radio module not loaded")
            if menuBox.BtnRadioSel and I and I.radioSelLabel then menuBox.BtnRadioSel:setText(I.radioSelLabel()) end
        end
        if menuBox and menuBox.RefInfo then
            local r = curRefAlt()
            menuBox.RefInfo:setText(not r and "RefAlt module not loaded"
                or not r.ref and "no reference set"
                or (r.on and (r.status ~= "" and r.status or "on")) or ("ref " .. (r.show and r.show(r.ref) or (r.format(r.ref) .. " ft"))))
            if menuBox.BtnRefCall then menuBox.BtnRefCall:setText((r and r.on) and "Calls ON" or "Calls OFF") end
            -- v1.09: Metric/Imperial - the row's label and tooltip in the unit of the box
            local metric = r and r.units and r.units() == "metric"
            if menuBox.LblRefAlt then menuBox.LblRefAlt:setText(metric and "Ref m" or "Ref ft") end
            if menuBox.BtnRefCall and menuBox.BtnRefCall.setTooltipText then
                pcall(menuBox.BtnRefCall.setTooltipText, menuBox.BtnRefCall, metric
                    and "Altitude callouts 100 / 300 m above or below the reference"
                    or "Altitude callouts 200 / 500 / 1000 ft above or below the reference")
            end
        end
        updateMenu()
        updateSettings()
    end

    -- Jester-style wheel. Picture (Common\Wheel\wheel_<k>.png, slice k amber,
    -- 0 = none) behind the menu buttons, which go transparent with amber
    -- text; slot i of 9 clockwise from the top; Back / Close in the hub.
    local WHEEL_SLOTS = 9
    -- v1.01: R2 / BW2 / BH2 / LINE2 = narrower slice labels, a little further out (r 168), up to 15
    -- characters; the boxes no longer run into each other. v1.02: always these boxes, one line of text
    for k, v in pairs{ D = 420, X = 30, Y = 28, R = 150, BW = 150, BH = 24, HUB_W = 100, R2 = 168, BW2 = 114, BH2 = 34, LINE2 = 15,
                       MENU_H = 558, RADIO_Y = 454, ALT_Y = 480, WPT_Y = 506, WPTI_Y = 532, TOP = 50, TITLE = 22,
                       TEXT = "0xd8b030ff", TEXT_HOT = "0xffffffff", DIR = COMMON_DIR .. [[Wheel\]] } do WH[k] = v end
    WH.CX, WH.CY = WH.X + WH.D / 2, WH.Y + WH.D / 2
    -- v1.18: the status box is hidden with the menu, so a new status line ("Sent: ...", radio and
    -- reference-altitude replies, the menu-key hint) shows in the window title bar for STATUS_S seconds
    -- ("Navigator - Sent: Units km"); the menu title row keeps the menu path
    WH.STATUS_S = 8
    function WH.showTitle()
        if menuBox and menuBox.MenuTitle and WH.title then menuBox.MenuTitle:setText(WH.title) end
        if not (window and prof) then return end
        local flash = panel == "menu" and (WH.stText or "") ~= "" and now() - (WH.stAt or -1e9) < WH.STATUS_S
        local cap = tostring(prof.windowTitle or prof.crew) .. (flash and (" - " .. WH.stText) or "")
        if cap ~= WH.cap then WH.cap = cap; pcall(window.setText, window, cap) end
    end
    local WHEEL_POS = {}
    -- slot boxes, centred on the ring (v1.02: always the narrow boxes)
    function WH.slot(i)
        local w, h, r = WH.BW2, WH.BH2, WH.R2
        local a = math.rad((i - 1) * 360 / WHEEL_SLOTS)
        return math.floor(WH.CX + r * math.sin(a) - w / 2 + 0.5), math.floor(WH.CY - r * math.cos(a) - h / 2 + 0.5), w, h
    end
    for i = 1, WHEEL_SLOTS do
        local a = math.rad((i - 1) * 360 / WHEEL_SLOTS)
        WHEEL_POS[i] = { x = math.floor(WH.CX + WH.R * math.sin(a) - WH.BW / 2 + 0.5),
                         y = math.floor(WH.CY - WH.R * math.cos(a) - WH.BH / 2 + 0.5) }
    end
    local WHEEL_W, WHEEL_H = WH.BW, WH.BH
    local WHEEL_HUB = { x = WH.CX - WH.HUB_W / 2, y = WH.CY - WH.BH / 2, w = WH.HUB_W, h = WH.BH }
    WH.RADIO_ROW = { "BtnRadioSel", "EditFreq", "BtnTune", "RadioInfo" }
    WH.ALT_ROW = { "LblRefAlt", "EditRefAlt", "BtnRefSet", "BtnRefCall", "RefInfo" }
    WH.WPT_ROW = { "LblWpt", "WptEdit", "WptTag", "WptCheck", "WptUse" }     -- v1.24: waypoint box (Common\Waypoint); v1.26: label "Manual WP:"
    -- v1.35 (Toni, 16 Dec): LESS / MORE (BtnLess, bottom right of the wheel). LESS hides everything
    -- below the wheel - the radio, Ref ft and Manual WP rows, the status line (WptInfo) and the
    -- Map / Options / Close bar - and the window shrinks to the wheel (COMPACT_H panel + title bar),
    -- top-left corner kept. The controls are only hidden: their texts keep updating, MORE shows
    -- them as they are. Saved as wheelCompact (shared, like windowPosition); default MORE.
    WH.COMPACT_H = 452
    WH.LESS_HIDE = { "WptInfo" }
    for _, row in ipairs({ WH.RADIO_ROW, WH.ALT_ROW, WH.WPT_ROW }) do
        for _, n in ipairs(row) do WH.LESS_HIDE[#WH.LESS_HIDE + 1] = n end
    end
    function WH.compact() return panel == "menu" and config.wheelCompact == true end

    -- window, panels and bottom bar. v1.18: the status box (NavText, 48 px) shows only with the
    -- Options panel; without it the menu panel moves up to y 0, so there is no gap. Heights:
    -- menu (wheel) 558, Options panel 306 (the .dlg layout). v1.23: the wheel is the only menu layout
    function WH.layout()
        local tall = (panel == "menu")
        local top = (panel == "settings") and WH.TOP or 0
        if WH.compact() then return tall, top, WH.COMPACT_H, top + WH.COMPACT_H + 2, top + WH.COMPACT_H + WH.TITLE end   -- v1.35: no bar
        local ph = tall and WH.MENU_H or ((WH.menuB and WH.menuB[4]) or 204)
        local by = top + ph + 2
        return tall, top, ph, by, by + ((WH.boxB and WH.boxB[4]) or 28) + WH.TITLE
    end
    -- v1.35: show / hide the block below the wheel for LESS / MORE (every call: show() and hide() set the bar)
    function WH.applyLess()
        local c = WH.compact()
        if menuBox then
            for _, n in ipairs(WH.LESS_HIDE) do
                local w = menuBox[n]
                if w then
                    if c and w.getFocused and w.setFocused then      -- a hidden box can't keep the keyboard
                        local okF, f = pcall(w.getFocused, w)
                        if okF and f then pcall(w.setFocused, w, false) end
                    end
                    pcall(w.setVisible, w, not c)
                end
            end
            local b = menuBox.BtnLess
            if b then
                local t = (config.wheelCompact == true) and "MORE" or "LESS"
                if WH.lessText ~= t then WH.lessText = t; pcall(b.setText, b, t) end
            end
        end
        if box then pcall(box.setVisible, box, not isHidden and not c) end
    end
    function WH.fit()
        if not window then return end
        local function get(w)
            local ok, x, y, ww, hh = pcall(w.getBounds, w)
            if ok and type(x) == "number" then return { x, y, ww, hh } end
        end
        WH.menuB = WH.menuB or (menuBox and get(menuBox)) or { 0, 50, WIN_W, 204 }
        WH.boxB  = WH.boxB  or (box and get(box)) or { 0, 256, WIN_W, 28 }
        WH.applyLess()
        local tall, top, ph, by, h = WH.layout()
        if WH.h == h and WH.top == top then return end
        WH.tall, WH.top, WH.h = tall, top, h
        local wb = get(window) or { config.windowPosition.x or 80, config.windowPosition.y or 200 }
        local x, y = wb[1], wb[2]
        local okS, sw, sh = pcall(dxgui.GetScreenSize)
        if okS and type(sh) == "number" then y = math.max(0, math.min(y, sh - h)) end
        pcall(window.setBounds, window, x, y, WIN_W, h)
        if menuBox then pcall(menuBox.setBounds, menuBox, WH.menuB[1], top, WH.menuB[3], ph) end
        if setBox then pcall(setBox.setBounds, setBox, WH.menuB[1], WH.TOP, WH.menuB[3], (WH.menuB and WH.menuB[4]) or 204) end
        if box then pcall(box.setBounds, box, WH.boxB[1], by, WH.boxB[3], WH.boxB[4]) end
        log(string.format("window layout: %dx%d at %s,%s (%s, status box %s)", WIN_W, h, tostring(x), tostring(y),
            panel == "settings" and "options" or (WH.compact() and "wheel LESS" or (tall and "wheel" or "menu")),
            top > 0 and "shown" or "hidden"))
    end

    -- the wheel picture: Wheel\wheel_<k>.png (k = highlighted slice, 0 none). DCS has no documented
    -- "show a picture" call, so the strip map's four ways are tried in turn (config wheelPicMethod = 1..4 fixes one)
    WH.methods = {
        function(skin, path) return require("SkinUtils").setStaticPicture(path, skin) or skin end,
        function(skin, path) skin.skinData.states.released[1].picture = Skin.getPicture(path); return skin end,
        function(skin, path) skin.skinData.states.released[1].picture =
            { file = path, horzAlign = { type = "middle" }, vertAlign = { type = "middle" } }; return skin end,
        function(skin, path) skin.skinData.states.released[1].bkg = { file = path }; return skin end,
    }
    function WH.setPic(k)
        local pic = menuBox and menuBox.WheelPic
        if not pic then return end
        local file = WH.DIR .. "wheel_" .. tostring(k) .. ".png"
        if WH.shown == file then return end
        local fixed = tonumber(config.wheelPicMethod)
        local order = (fixed and WH.methods[fixed]) and { fixed } or { 1, 2, 3, 4 }
        for _, m in ipairs(order) do
            local ok, err = pcall(function()
                local sk = skinCopy(WH.picBase) or {}
                sk.skinData = sk.skinData or {}
                sk.skinData.states = sk.skinData.states or {}
                sk.skinData.states.released = sk.skinData.states.released or {}
                sk.skinData.states.released[1] = sk.skinData.states.released[1] or {}
                pic:setSkin(WH.methods[m](sk, file))
            end)
            if ok then
                if WH.method ~= m then log("menu wheel: picture method " .. m .. " (" .. file .. ")") end
                WH.method, WH.shown = m, file
                return
            end
            log("menu wheel: picture method " .. m .. " failed: " .. tostring(err))
        end
    end
    local boxBounds = {}          -- the .dlg x / width of the radio and altitude rows
    local layoutNow = nil         -- true once the buttons are placed on the wheel

    -- items per page: 9, or 8 + "More" when there are more than 9 (v1.23: wheel only)
    local function perPage(n)
        return (n or 0) > WHEEL_SLOTS and WHEEL_SLOTS - 1 or WHEEL_SLOTS
    end

    -- v1.42: the mouse's slice becomes the menu selection (see WH.hover)
    function WH.selectSlot(i)
        local list = menu.kids[menu.cur] or {}
        local per = perPage(#list)
        local id = i <= per and list[(menu.page - 1) * per + i]
        if id then menu.sel, menu.selFor, menu.onMore = (menu.page - 1) * per + i, menu.cur, false
        elseif i == WHEEL_SLOTS and per < WHEEL_SLOTS then menu.onMore = true end
    end
    local function menuShown()
        local list = menu.kids[menu.cur] or {}
        if menu.selFor ~= menu.cur then menu.sel, menu.selFor, menu.onMore = 1, menu.cur, false end
        if #list <= WHEEL_SLOTS then menu.onMore = false end
        if menu.sel > #list then menu.sel = math.max(1, #list) end
        local per = perPage(#list)
        local pages = math.max(1, math.ceil(#list / per))
        if menu.page > pages then menu.page = pages end
        if menu.page < 1 then menu.page = 1 end
        local shown = {}
        for i = 1, per do shown[i] = list[(menu.page - 1) * per + i] end
        return shown, pages, per
    end

    -- put the item buttons (and the Back / Close hub) on the wheel, once per window
    local function placeMenuButtons()
        if not menuBox then return end
        if layoutNow then return end
        -- setBounds, else setPosition + setSize; log what DCS reports back (Menu1, BtnBack)
        local function bounds(w, x, y, ww, hh, name)
            if not w then return end
            local ok, err = false, "no setBounds"
            if w.setBounds then ok, err = pcall(w.setBounds, w, x, y, ww, hh) end
            if not ok then
                local ok1, e1 = pcall(w.setPosition, w, x, y)
                local ok2, e2 = pcall(w.setSize, w, ww, hh)
                if name then log("menu layout: " .. name .. " setBounds failed (" .. tostring(err) .. "); setPosition "
                    .. (ok1 and "ok" or tostring(e1)) .. ", setSize " .. (ok2 and "ok" or tostring(e2))) end
            end
            if name and w.getBounds then
                local okb, bx, by, bw, bh = pcall(w.getBounds, w)
                log(string.format("menu layout: %s asked %d,%d %dx%d, now %s", name, x, y, ww, hh,
                    okb and (type(bx) == "table" and ("table " .. tostring(bx.x) .. "," .. tostring(bx.y))
                        or (tostring(bx) .. "," .. tostring(by) .. " " .. tostring(bw) .. "x" .. tostring(bh))) or tostring(bx)))
            end
        end
        local function remember(name)
            local w = menuBox[name]
            if w and w.getBounds and not boxBounds[name] then
                local ok, x, y, ww, hh = pcall(w.getBounds, w)
                if ok and type(x) == "table" then x, y, ww, hh = x.x, x.y, x.w or x.width, x.h or x.height end
                if ok and x then boxBounds[name] = { x, y, ww, hh }
                else log("menu layout: getBounds(" .. name .. ") gave " .. tostring(x)) end
            end
        end
        for _, n in ipairs(WH.RADIO_ROW) do remember(n) end
        for _, n in ipairs(WH.ALT_ROW) do remember(n) end
        for _, n in ipairs(WH.WPT_ROW) do remember(n) end
        remember("WptInfo")
        log("menu layout: wheel")
        for i = 1, WHEEL_SLOTS do
            local x, y, w, h = WH.slot(i)
            bounds(menuBox["Menu" .. i], x, y, w, h, i == 1 and "Menu1" or nil)
        end
        bounds(menuBox.BtnBack, WHEEL_HUB.x, WHEEL_HUB.y, WHEEL_HUB.w, WHEEL_HUB.h, "BtnBack")
        for _, n in ipairs(WH.RADIO_ROW) do
            local b = boxBounds[n]; if b then bounds(menuBox[n], b[1], WH.RADIO_Y, b[3], b[4]) end
        end
        for _, n in ipairs(WH.ALT_ROW) do
            local b = boxBounds[n]; if b then bounds(menuBox[n], b[1], WH.ALT_Y, b[3], b[4]) end
        end
        for _, n in ipairs(WH.WPT_ROW) do
            local b = boxBounds[n]; if b then bounds(menuBox[n], b[1], WH.WPT_Y, b[3], b[4]) end
        end
        if boxBounds.WptInfo then local b = boxBounds.WptInfo; bounds(menuBox.WptInfo, b[1], WH.WPTI_Y, b[3], b[4]) end
        if menuBox.WheelPic then bounds(menuBox.WheelPic, WH.X, WH.Y, WH.D, WH.D, "WheelPic"); menuBox.WheelPic:setVisible(true) end
        for _, h in ipairs(WH.hits or {}) do pcall(h.b.setVisible, h.b, true) end      -- v1.41
        layoutNow = true
        if WH.backWheel and menuBox.BtnBack then pcall(menuBox.BtnBack.setSkin, menuBox.BtnBack, WH.backWheel) end
        WH.fit()
    end

    -- keep labels on one button line (about 32 characters); don't cut a UTF-8 character
    local function shortLabel(name, max)
        if #name <= max then return name end
        local cut = max - 2
        while cut > 1 and (name:byte(cut + 1) or 0) >= 0x80 and (name:byte(cut + 1) or 0) < 0xC0 do cut = cut - 1 end
        return name:sub(1, cut) .. ".."
    end

    -- v1.02: the wheel text of a menu item (one line, cut with ".." past 15 characters)
    function WH.label(it)
        local n = WH.LINE2
        if it.sub then return shortLabel(it.name, n - 2) .. " >" end
        return shortLabel(it.name, n)
    end
    -- v1.23: the full name of a cut label as the slot's tooltip (the boxes showed 32 characters);
    -- the crew scripts send names that fit (CREW_TEXT.wheelName), so this is a fallback.
    -- ASSUMED: DCS shows a button tooltip set at run time (setTooltipText, as for the window buttons)
    WH.tips = {}
    function WH.tip(i, b, it)
        local tip = (it and WH.label(it):find("..", 1, true) and it.name) or ""
        if WH.tips[i] == tip or not b.setTooltipText then return end
        if pcall(b.setTooltipText, b, tip) then WH.tips[i] = tip end
    end

    function updateMenu()
        if not menuBox then return end
        placeMenuButtons()
        local shown, pages, per = menuShown()
        -- v1.40: a hovered slot counts only while it shows an item or More; else the key selection shows
        local hv = WH.hoverSlot
        if hv and not ((hv <= per and shown[hv]) or (hv == WHEEL_SLOTS and per < WHEEL_SLOTS)) then hv = nil end
        local title
        local C = crewName()
        if not menu.received then
            title = inMission and (C .. " menu: waiting for the " .. C) or (C .. " menu: no mission")
        else
            local path, id = {}, menu.cur
            while id and id ~= 0 and menu.items[id] do
                table.insert(path, 1, menu.items[id].name); id = menu.items[id].parent
            end
            title = (#path > 0 and table.concat(path, " > ") or C) ..
                (pages > 1 and string.format("  (%d/%d)", menu.page, pages) or "")
        end
        WH.title = title
        WH.showTitle()
        for i = 1, WHEEL_SLOTS do
            local b, id = menuBox["Menu" .. i], shown[i]
            local it = i <= per and id and menu.items[id]
            if it then
                local hl = menu.keys and not menu.onMore and menu.sel == (menu.page - 1) * per + i
                if hv then hl = (hv == i) end                       -- v1.40: the mouse wins while it is on a wedge
                -- v1.02: one line of up to WH.LINE2 (15) characters; a submenu ends in " >";
                -- the highlight is the slice picture and white text, no "> " in front
                b:setText(WH.label(it))
                WH.tip(i, b, it)
                setMenuHighlight(i, b, hl and true or false)
                b:setVisible(true)
            elseif i == WHEEL_SLOTS and per < WHEEL_SLOTS then
                -- "More" slice pages through a long menu (A / D stop on it, W turns the page)
                local hl = menu.keys and menu.onMore and true or false
                if hv then hl = (hv == i) end                       -- v1.40
                setMenuHighlight(i, b, hl)
                b:setText(string.format("More (%d/%d)", menu.page, pages))
                WH.tip(i, b, nil)
                b:setVisible(true)
            else
                setMenuHighlight(i, b, false)
                b:setText("")
                WH.tip(i, b, nil)
                b:setVisible(false)
            end
        end
        local k = 0
        if menu.keys and menu.received then
            local s = menu.sel - (menu.page - 1) * per
            if menu.onMore and per < WHEEL_SLOTS then k = WHEEL_SLOTS
            elseif s >= 1 and s <= per and shown[s] then k = s end
        end
        if hv then k = hv end                      -- v1.40: the wedge under the mouse
        WH.setPic(k)
        -- v1.48 (Toni, 23 Dec): while a frequency / reference altitude entry is open (Radio > Enter ... with the
        -- box hidden in the wheel-only view) the hub button reads "Cancel Entry" and closes it
        local entry = WH.freqBoxFocused and WH.freqBoxFocused()
        menuBox.BtnBack:setText(entry and "Cancel Entry" or (menu.cur ~= menu.root and "Back" or "Close"))
        menuBox.BtnBack:setVisible((menu.received or entry) and true or false)
    end

    local function menuPress(i)
        -- v1.44 (Toni, 20 Dec): head select stays on through submenus; each selection restarts its 20 s
        if WH.head then WH.head.at = now(); WH.head.pressSlot = WH.head.slot; WH.head.slot = nil; WH.head.pressAt = now() end
        local shown, pages, per = menuShown()
        if i == WHEEL_SLOTS and per < WHEEL_SLOTS then   -- "More"
            menu.page = menu.page % pages + 1
            menu.sel, menu.onMore = (menu.page - 1) * per + 1, false
            updateMenu()
            return
        end
        local id = i <= per and shown[i]
        local it = id and menu.items[id]
        if not it then return end
        if it.sub then
            local top = it.parent == menu.root
            menu.cur, menu.page = it.id, 1
            -- v1.39 (Toni, 18 Dec): a profile may act when a submenu opens (Gazelle: main menu Hover
            -- requests hover control at once); the page opens either way
            local I = inst()
            if I and I.onSubmenu and inMission and not (CL.down and CL.down()) then
                local okS, errS = pcall(I.onSubmenu, it.name, top)
                if not okS then log("submenu " .. tostring(it.name) .. ": " .. tostring(errS)) end
            end
        elseif it.id == RELOAD_ITEM then   -- v1.02: local item, select twice within 5 s
            local t = now()
            if t - RL.menuConfirmAt <= 5 then
                RL.menuConfirmAt = -1e9
                statusLine = "Reloading DCSCrew"
                log("menu: Reload DCSCrew confirmed")
                H.requestReload("crew menu")
            else
                RL.menuConfirmAt = t
                statusLine = "Select again to reload DCSCrew"
            end
        elseif not inMission then
            statusLine = "Menu needs a running mission"
        elseif RL.downReply("menu " .. tostring(it.name)) then   -- v1.24: stood down on a client
        else
            setFlag(prof.flags.MENU_CMD, it.id)
            statusLine = "Sent: " .. it.name
            log("menu command " .. it.id .. " " .. it.name)
        end
        updateMenu()
        updateWindow()
    end

    -- v1.27: strip map Prev Leg / Next Leg - the crew's own "DCT Waypoint > WP<n>" wheel item, sent
    -- like a wheel press (MENU_CMD), so host and multiplayer client take the same path. The wheel
    -- names come from CREW_TEXT.wheelName: "<name> (index n)" when it fits, else "WP<n> <name>" or
    -- "WP<n>". Returns true, name when sent; false, why otherwise.
    function RL.selectRouteWaypoint(idx)
        idx = tonumber(idx)
        if not idx then return false, "no waypoint" end
        if not menu.received then return false, "no crew menu yet" end
        local parents = {}
        for id, it in pairs(menu.items) do
            if it.sub and (it.name == "DCT Waypoint" or it.name == "Select WPT") then parents[id] = true end
        end
        local found, byPrefix
        local tail, pre = "(index " .. idx .. ")", "WP" .. idx
        for _, it in pairs(menu.items) do
            if not it.sub and parents[it.parent] then
                local nm = tostring(it.name)
                if nm:sub(-#tail) == tail then found = it; break end
                if not nm:find("(index ", 1, true) and (nm == pre or nm:sub(1, #pre + 1) == pre .. " ") then byPrefix = it end
            end
        end
        found = found or byPrefix
        if not found then return false, "no DCT Waypoint item for WP" .. idx end
        if not inMission then return false, "no running mission" end
        if RL.downReply("strip map " .. found.name) then return false, "crew stood down" end
        setFlag(prof.flags.MENU_CMD, found.id)
        statusLine = "Sent: " .. found.name
        log("strip map: Prev/Next Leg - DCT Waypoint > " .. found.name .. " (menu command " .. found.id .. ")")
        return true, found.name
    end

    ------------------------------------------------------------
    -- Typing in the hotkey boxes: DCS keys are locked while a box has
    -- focus, so typing doesn't fly the aircraft (same as DCS-Scratchpad).
    ------------------------------------------------------------
    local keyboardLocked = false
    local function unlockKeyboardInput()
        if keyboardLocked then
            pcall(DCS.unlockKeyboardInput, true)
            keyboardLocked = false
        end
    end
    -- v1.42 (Toni, 19 Dec): only = a list of DCS key names (the wheel's menu keys) - only those are locked,
    -- every other key still reaches DCS. DCS locks a key, not a combination: "w" also stops Shift+w etc.
    -- Without only: everything but the chat keys (typing in a box). keyboardLocked = "menu" / "all".
    local function lockKeyboardInput(only)
        local mode = only and "menu" or "all"
        if keyboardLocked == mode or keyboardLocked == "all" then return end
        if keyboardLocked then pcall(DCS.unlockKeyboardInput, true); keyboardLocked = false end
        local ok, err = pcall(function()
            local Input = _G.Input or require("Input")
            local keyboardEvents = Input.getDeviceKeys(Input.getKeyboardDeviceName())
            if only then
                local want, keep = {}, {}
                for _, k in ipairs(only) do want[tostring(k):lower()] = true end
                for _, ev in ipairs(keyboardEvents or {}) do
                    if want[tostring(ev):lower()] then keep[#keep + 1] = ev end
                end
                -- v1.43 (Toni's v1.42 log: "(no key matched)"): DCS's key list doesn't use the key names we
                -- know. Toni (19 Dec): lock nothing until only Prev / Next / Back / Select can be locked. The
                -- list is logged once (a sample + which Input name / code functions exist) to find them.
                if #keep == 0 then
                    if not WH.keyListLogged then
                        WH.keyListLogged = true
                        local smp = {}
                        for k = 1, math.min(#(keyboardEvents or {}), 120) do
                            local ev = keyboardEvents[k]
                            smp[#smp + 1] = tostring(ev) .. (type(ev) ~= "string" and ("(" .. type(ev) .. ")") or "")
                        end
                        log("wheel menu: DCS key list (" .. #(keyboardEvents or {}) .. " keys, first " .. #smp .. "): " ..
                            table.concat(smp, " "))
                        local names = {}
                        for _, fn in ipairs({ "getKeyName", "getKeyNameByCode", "getKeyCode", "getKeyCodeByName" }) do
                            names[#names + 1] = fn .. (type(Input[fn]) == "function" and " yes" or " no")
                        end
                        log("wheel menu: Input functions: " .. table.concat(names, ", "))
                    end
                    log("wheel menu: menu keys not found in DCS's key list - no key locked (Wheel Menu locks key presses has no effect yet)")
                    return false
                else
                    keyboardEvents = keep
                    log("wheel menu: locked for DCS while open: " .. table.concat(keep, ", "))
                end
            end
            local actions = Input.getEnvTable().Actions
            -- leave the chat keys alone (as Scratchpad / mul_chat.lua do)
            local function removeCommandEvents(commandEvents)
                for _, ev in ipairs(commandEvents or {}) do
                    for k = #keyboardEvents, 1, -1 do
                        if keyboardEvents[k] == ev then table.remove(keyboardEvents, k); break end
                    end
                end
            end
            removeCommandEvents(Input.getUiLayerCommandKeyboardKeys(actions.iCommandChat))
            removeCommandEvents(Input.getUiLayerCommandKeyboardKeys(actions.iCommandAllChat))
            removeCommandEvents(Input.getUiLayerCommandKeyboardKeys(actions.iCommandFriendlyChat))
            removeCommandEvents(Input.getUiLayerCommandKeyboardKeys(actions.iCommandChatShowHide))
            DCS.lockKeyboardInput(keyboardEvents)
        end)
        if ok and err ~= false then keyboardLocked = mode elseif not ok then log("could not lock keyboard input: " .. tostring(err)) end
    end

    ------------------------------------------------------------
    -- Hotkeys. Each key gets one DCS callback that looks up what the key
    -- does now, so a changed hotkey works at once and the old one goes quiet.
    -- Rebuilt when the profile changes (profile hotkeys, e.g. the Mosquito autopilot).
    ------------------------------------------------------------
    local hotkeyAction = {}     -- key text -> "toggle" / "stripmap" / ...
    local hotkeyRegistered = {}
    local runHotkey             -- forward

    local MODIFIERS = { ctrl = true, shift = true, alt = true, lctrl = true, rctrl = true, lshift = true,
                        rshift = true, lalt = true, ralt = true, lwin = true, rwin = true }

    local function checkHotkey(text)
        text = tostring(text or ""):gsub("%s+", "")
        if text == "" then return nil, "empty" end
        local parts = {}
        for part in (text .. "+"):gmatch("([^+]*)%+") do parts[#parts + 1] = part end
        if #parts < 2 then return nil, "needs a modifier, e.g. Ctrl+v" end
        for k = 1, #parts - 1 do
            if not MODIFIERS[parts[k]:lower()] then return nil, "'" .. parts[k] .. "' is not Ctrl, Shift, Alt or Win" end
        end
        local key = parts[#parts]
        if key == "" or MODIFIERS[key:lower()] then return nil, "no key after the modifiers" end
        if not key:match("^[%w_%-%.,;'/\\=%[%]`]+$") then return nil, "'" .. key .. "' is not a DCS key name" end
        return text
    end

    -- v1.28: drops navKeyMenu (shared and per aircraft, also of profiles not installed) and the
    -- Special page's Menu column (specialPage kMenu*). The Window key saved in the same place is
    -- kept; where there is none, an old Menu key that can be a Window key (with a modifier, not
    -- another DCSCrew key there) becomes it. Called by loadConfig before the defaults are filled in.
    function RL.migrateMenuKey(st)
        local changed = false
        local function low(v) return tostring(v or ""):lower() end
        local OTHER = { "stripMapHotkey", "stripMapKeyPrev", "stripMapKeyNext", "stripMapClockKey", "stripMapClockShowKey",
                        "crosshairHotkey", "autopilotHotkey", "navKeyPrev", "navKeyNext", "navKeyBack", "navKeySelect" }
        local scopes = { { t = st, name = "all aircraft" } }
        for k, t in pairs(st) do
            if type(t) == "table" and t.navKeyMenu ~= nil then scopes[#scopes + 1] = { t = t, name = tostring(k), own = true } end
        end
        for _, sc in ipairs(scopes) do
            local t, m = sc.t, sc.t.navKeyMenu
            if m ~= nil then
                t.navKeyMenu, changed = nil, true
                local function get(k)
                    local v = sc.own and t[k]
                    if v == nil then v = st[k] end
                    if v == nil then v = SHARED_DEFAULTS[k] end
                    return v
                end
                local eff = get("hotkey")
                local norm = checkHotkey(m)
                local taken
                for _, k in ipairs(OTHER) do
                    local v = get(k)
                    if norm and v and v ~= "" and low(v) == low(norm) then taken = k end
                end
                local what = "config [" .. sc.name .. "]: the Menu key " .. tostring(m) .. " is gone (v1.28)"
                if t.hotkey ~= nil or (norm and low(norm) == low(eff)) then
                    log(what .. " - the Window key " .. tostring(eff) .. " now shows the window and the menu")
                elseif not norm then
                    log(what .. " - not a Window key (needs Ctrl/Shift/Alt); the Window key " .. tostring(eff) ..
                        " now shows the window and the menu")
                elseif taken then
                    log(what .. " - already " .. taken .. "; the Window key " .. tostring(eff) .. " now shows the window and the menu")
                else
                    t.hotkey = norm
                    log(what .. " - it is now the Window key" .. (sc.own and (" of the " .. sc.name) or "") ..
                        " (was " .. tostring(eff) .. "): shows the window and the menu")
                end
            end
        end
        local sp = type(st.specialPage) == "table" and st.specialPage
        for _, part in ipairs(sp and { sp.page, sp.cfg } or {}) do
            if type(part) == "table" then
                for k in pairs(part) do
                    if type(k) == "string" and k:match("^kMenu") then part[k], changed = nil, true end
                end
            end
        end
        return changed
    end

    -- v1.10: the crew-menu keys (Settings boxes, per aircraft); v1.28: four - the Window key
    -- (hotkey) opens the menu, there is no Menu key any more
    local NAV_KEYS = {
        { key = "navKeyPrev",   action = "navprev",   box = "EditNavPrev",   label = "Prev" },
        { key = "navKeyNext",   action = "navnext",   box = "EditNavNext",   label = "Next" },
        { key = "navKeyBack",   action = "navback",   box = "EditNavBack",   label = "Back" },
        { key = "navKeySelect", action = "navselect", box = "EditNavSelect", label = "Select" },
    }
    -- a menu key: a key name (w, space, F5) with optional modifiers (Ctrl+w); one letter -> lower case
    local function checkNavKey(text)
        text = tostring(text or ""):gsub("%s+", "")
        if text == "" then return nil, "empty" end
        local parts = {}
        for part in (text .. "+"):gmatch("([^+]*)%+") do parts[#parts + 1] = part end
        for k = 1, #parts - 1 do
            if not MODIFIERS[parts[k]:lower()] then return nil, "'" .. parts[k] .. "' is not Ctrl, Shift, Alt or Win" end
        end
        local key = parts[#parts]
        if key == "" or MODIFIERS[key:lower()] then return nil, "no key after the modifiers" end
        if not key:match("^[%w_%-%.,;'/\\=%[%]`]+$") then return nil, "'" .. key .. "' is not a DCS key name" end
        if #key == 1 then parts[#parts] = key:lower() end
        return table.concat(parts, "+")
    end
    -- default menu key of the current aircraft (its configDefaults, else the shared default)
    local function navDefault(k)
        local d = prof and prof.configDefaults and prof.configDefaults[k]
        if d == nil then d = SHARED_DEFAULTS[k] end
        return d
    end
    -- write a menu-key setting for the current aircraft only (config[<profile>]); an unchanged
    -- value inherited from the top level is not copied down, so existing configs stay as they are
    local function setOwnKey(k, v)
        local own = ownTable(prof)
        if own[k] ~= nil or config[k] ~= v then own[k] = v end
    end

    local function bindHotkey(key, action)
        if not hotkeyRegistered[key] then
            local fn = function()
                if RL.dead then return end      -- v1.02: a reloaded-away core's key does nothing
                local ok2, err2 = pcall(runHotkey, key)
                if not ok2 then log("hotkey error: " .. tostring(err2)) end
            end
            local ok, err = pcall(window.addHotKeyCallback, window, key, fn)
            if not ok then return false, tostring(err) end
            hotkeyRegistered[key] = true
            RL.hotkeyFns[key] = fn
        end
        hotkeyAction[key] = action
        return true
    end

    -- returns the keys DCS refused (or that were already taken), as "key (reason)" texts
    local function applyHotkeys()
        if not window then return {} end
        hotkeyAction = {}
        local refused = {}
        local okA, errA = bindHotkey(config.hotkey, "toggle")
        if not okA then log("hotkey " .. config.hotkey .. " not accepted by DCS: " .. errA); refused[#refused + 1] = config.hotkey .. " (" .. errA .. ")" end
        -- v1.21: the show / hide key may be this aircraft's own (strip map > Options)
        local smKey = (stripMap and stripMap.mapKey) and stripMap.mapKey() or config.stripMapHotkey
        if smKey and smKey ~= "" and hotkeyAction[smKey] then
            refused[#refused + 1] = smKey .. " (already a DCSCrew key)"
        elseif smKey and smKey ~= "" then
            local okC, errC = bindHotkey(smKey, "stripmap")
            if not okC then log("hotkey " .. smKey .. " not accepted by DCS: " .. errC); refused[#refused + 1] = smKey .. " (" .. errC .. ")" end
        end
        local extra = ""
        if stripMap and stripMap.keys then             -- v1.20: strip-map Prev / Next leg (every aircraft)
            local kp, kn = stripMap.keys()
            for _, kv in ipairs({ { kp, "smprev" }, { kn, "smnext" } }) do
                local key = kv[1]
                if key ~= "" and hotkeyAction[key] then
                    refused[#refused + 1] = key .. " (already a DCSCrew key)"
                elseif key ~= "" then
                    local okL, errL = bindHotkey(key, kv[2])
                    if not okL then log("hotkey " .. key .. " not accepted by DCS: " .. errL); refused[#refused + 1] = key .. " (" .. errL .. ")" end
                end
            end
            extra = ", strip-map legs " .. (kp ~= "" and kp or "none") .. " / " .. (kn ~= "" and kn or "none")
            -- v1.24: the strip map's clock knob key (all aircraft, default none)
            local kc = stripMap.clockKey and stripMap.clockKey() or ""
            if kc ~= "" and hotkeyAction[kc] then
                refused[#refused + 1] = kc .. " (already a DCSCrew key)"
                log("strip map clock key " .. kc .. " not used - already the " .. tostring(hotkeyAction[kc]) .. " key")
                extra = extra .. ", clock none (" .. kc .. " taken)"
            elseif kc ~= "" then
                local okK, errK = bindHotkey(kc, "smclock")
                if not okK then log("hotkey " .. kc .. " not accepted by DCS: " .. errK); refused[#refused + 1] = kc .. " (" .. errK .. ")" end
                extra = extra .. ", clock " .. kc
            end
            -- v1.49 (Toni, 23 Dec): Show/Hide Stopwatch key (all aircraft, default none)
            local ks = tostring(config.stripMapClockShowKey or "")
            if ks ~= "" and hotkeyAction[ks] then
                refused[#refused + 1] = ks .. " (already a DCSCrew key)"
                log("stopwatch show/hide key " .. ks .. " not used - already the " .. tostring(hotkeyAction[ks]) .. " key")
            elseif ks ~= "" then
                local okS, errS = bindHotkey(ks, "smclockshow")
                if not okS then log("hotkey " .. ks .. " not accepted by DCS: " .. errS); refused[#refused + 1] = ks .. " (" .. errS .. ")" end
                extra = extra .. ", stopwatch show/hide " .. ks
            end
        end
        -- v1.43: the head-select key (Special page, default none)
        local hk = tostring(store and store.headSelectHotkey or "")
        if hk ~= "" and hotkeyAction[hk] then
            refused[#refused + 1] = hk .. " (already a DCSCrew key)"
        elseif hk ~= "" then
            local okH, errH = bindHotkey(hk, "headsel")
            if not okH then log("hotkey " .. hk .. " not accepted by DCS: " .. errH); refused[#refused + 1] = hk .. " (" .. errH .. ")" end
            extra = extra .. ", head select " .. hk
        end
        -- v1.24: the F10 crosshair key (Special page; every aircraft). v1.58: default Alt+v (nil), "" = off
        local xk = xhairKey()   -- top level of DCSCrewConfig.lua
        if xk ~= "" and hotkeyAction[xk] then
            refused[#refused + 1] = xk .. " (already a DCSCrew key)"
        elseif xk ~= "" then
            local okX, errX = bindHotkey(xk, "xhair")
            if not okX then log("hotkey " .. xk .. " not accepted by DCS: " .. errX); refused[#refused + 1] = xk .. " (" .. errX .. ")" end
            extra = extra .. ", F10 point " .. xk
        end
        for _, h in ipairs(prof and prof.hotkeys or {}) do
            local key = config[h.config]
            if key and key ~= "" then
                local okD, errD = bindHotkey(key, h.action)
                if not okD then log("hotkey " .. key .. " not accepted by DCS: " .. errD); refused[#refused + 1] = key .. " (" .. errD .. ")" end
            end
            extra = extra .. ", " .. h.label .. " " .. tostring(key)
        end
        if config.navKeys then
            for _, k in ipairs(NAV_KEYS) do
                local key = config[k.key]
                if key and key ~= "" then
                    if hotkeyAction[key] then
                        log("navigator key " .. key .. " (" .. k.key .. ") is already a hotkey - not used")
                        refused[#refused + 1] = key .. " (already a DCSCrew key)"
                    else
                        local ok, err = bindHotkey(key, k.action)
                        if not ok then log("navigator key " .. key .. " not accepted by DCS: " .. err); refused[#refused + 1] = key .. " (" .. err .. ")" end
                    end
                end
            end
        end
        log("hotkeys: window " .. config.hotkey .. ", strip map " .. tostring(smKey) .. extra ..
            (config.navKeys and string.format(", menu keys %s/%s/%s/%s",
                tostring(config.navKeyPrev), tostring(config.navKeyNext), tostring(config.navKeyBack),
                tostring(config.navKeySelect)) or ", menu keys off"))
        return refused
    end
    RL.applyHotkeys = applyHotkeys     -- v1.20: checkAircraft (defined earlier) re-applies the leg keys

    local function fillHotkeyBoxes()
        if not setBox then return end
        setBox.EditHk1:setText(config.hotkey or "")
        if setBox.EditHk3 then   -- v1.21: the key in use (this aircraft's own one if it has one)
            setBox.EditHk3:setText(((stripMap and stripMap.mapKey) and stripMap.mapKey() or config.stripMapHotkey) or "")
        end
        for _, k in ipairs(NAV_KEYS) do
            local b = setBox[k.box]
            if b then b:setText(tostring(config[k.key] or "")) end
        end
        if setBox.BtnNavKeys then setBox.BtnNavKeys:setText(config.navKeys and "Keyboard menu: On" or "Keyboard menu: Off") end
        if setBox.BtnMapAuto then setBox.BtnMapAuto:setText(config.stripMapAuto ~= false and "Auto strip map: On" or "Auto strip map: Off") end
    end

    local function blurHotkeyBoxes()
        if setBox then
            pcall(setBox.EditHk1.setFocused, setBox.EditHk1, false)
            if setBox.EditHk3 then pcall(setBox.EditHk3.setFocused, setBox.EditHk3, false) end
            for _, k in ipairs(NAV_KEYS) do
                local b = setBox[k.box]
                if b then pcall(b.setFocused, b, false) end
            end
        end
        if menuBox and menuBox.EditFreq then pcall(menuBox.EditFreq.setFocused, menuBox.EditFreq, false) end
        if menuBox and menuBox.EditRefAlt then pcall(menuBox.EditRefAlt.setFocused, menuBox.EditRefAlt, false) end
        unlockKeyboardInput()
    end

    local function applyHotkeysFromBoxes()
        local k1, e1 = checkHotkey(setBox.EditHk1:getText())
        if not k1 then setInfo = "Show/hide window: " .. e1; updateSettings(); return end
        local optional = { { box = setBox.EditHk3, label = "Strip map" } }
        local keys = { k1 }
        for i, o in ipairs(optional) do
            local raw = o.box and tostring(o.box:getText() or ""):gsub("%s+", "") or ""
            local k, e = "", nil
            if raw ~= "" then k, e = checkHotkey(raw) end
            if not k then setInfo = o.label .. ": " .. e; updateSettings(); return end
            keys[i + 1] = k
        end
        for i = 1, 2 do
            for j = i + 1, 2 do
                if keys[i] ~= "" and keys[i]:lower() == keys[j]:lower() then
                    setInfo = "The hotkeys must be different"; updateSettings(); return
                end
            end
        end
        -- v1.10: the menu keys (this aircraft); all needed, none may be another DCSCrew key
        -- (v1.28: four; the Window key opens the menu)
        local nav, navNew = {}, false
        local taken = { { k = keys[1], what = "the window hotkey" }, { k = keys[2], what = "the strip-map hotkey" } }
        if stripMap and stripMap.keys then              -- v1.20: the strip-map leg keys (its Options)
            local kp, kn = stripMap.keys()
            for i = 1, 2 do
                for _, lk in ipairs({ { kp, "the strip-map Prev leg key" }, { kn, "the strip-map Next leg key" } }) do
                    if keys[i] ~= "" and lk[1] ~= "" and keys[i]:lower() == lk[1]:lower() then
                        setInfo = (i == 1 and "Show/hide window: " or "Strip map: ") .. keys[i] .. " is already " .. lk[2] ..
                            " (strip map > Options)"
                        updateSettings(); return
                    end
                end
            end
            taken[#taken + 1] = { k = kp, what = "the strip-map Prev leg key" }
            taken[#taken + 1] = { k = kn, what = "the strip-map Next leg key" }
        end
        for _, h in ipairs(prof and prof.hotkeys or {}) do
            taken[#taken + 1] = { k = tostring(config[h.config] or ""), what = "the " .. h.label .. " hotkey" }
        end
        for _, k in ipairs(NAV_KEYS) do
            local b = setBox[k.box]
            if b then
                local v, e = checkNavKey(b:getText())
                if not v then setInfo = "Menu key " .. k.label .. ": " .. e; updateSettings(); return end
                for _, t in ipairs(taken) do
                    if t.k ~= "" and t.k:lower() == v:lower() then
                        setInfo = "Menu key " .. k.label .. ": " .. v .. " is already " .. t.what; updateSettings(); return
                    end
                end
                taken[#taken + 1] = { k = v, what = "the " .. k.label .. " menu key", nav = k.key }
                nav[k.key] = v
                if v ~= config[k.key] then navNew = true end
            end
        end
        config.hotkey = keys[1]
        if stripMap and stripMap.setMapKeyFromCrew then stripMap.setMapKeyFromCrew(keys[2])   -- v1.21: same key as strip map > Options
        else config.stripMapHotkey = keys[2] end
        for k, v in pairs(nav) do setOwnKey(k, v) end
        saveConfig()
        local refused = applyHotkeys()
        blurHotkeyBoxes()
        fillHotkeyBoxes()
        if navNew then log("menu keys [" .. prof.key .. "]: " .. table.concat({ tostring(config.navKeyPrev),
            tostring(config.navKeyNext), tostring(config.navKeyBack), tostring(config.navKeySelect) }, "/") .. " (Options), saved") end
        setInfo = "Keys saved and active: window " .. keys[1] ..
            (keys[2] ~= "" and (", strip map " .. keys[2]) or ", no strip-map key") ..
            (config.navKeys and string.format("; menu keys (%s) %s/%s/%s/%s", prof.label,
                tostring(config.navKeyPrev), tostring(config.navKeyNext), tostring(config.navKeyBack), tostring(config.navKeySelect))
                or string.format("; keyboard menu off (%s)", prof.label))
        if #refused > 0 then   -- saved, but not all of them work
            setInfo = "DCS did not accept: " .. table.concat(refused, ", ") .. ". Saved anyway; " .. setInfo:gsub("^Keys saved and active: ", "now: ")
        end
        updateSettings()
    end

    -- v1.10: Settings > "Keyboard menu: On/Off" (navKeys, this aircraft)
    local function toggleNavKeys()
        setOwnKey("navKeys", not config.navKeys)
        saveConfig()
        if not config.navKeys and menu.keys then
            menu.keys = false
            if config.navKeysLockDCS then unlockKeyboardInput() end
        end
        local refused = applyHotkeys()
        fillHotkeyBoxes()
        log("menu keys [" .. prof.key .. "]: " .. (config.navKeys and "on" or "off") .. " (Options), saved")
        setInfo = "Keyboard menu " .. (config.navKeys and "on" or "off") .. " for the " .. prof.label .. " (saved)" ..
            (#refused > 0 and (". DCS did not accept: " .. table.concat(refused, ", ")) or "")
        updateWindow()
    end
    -- v1.12: Settings > "Auto strip map: On/Off" (shared stripMapAuto)
    function NAV_KEYS.mapAuto()
        if not stripMap then setInfo = "Strip map not loaded (see DCSCrew.log)"; updateSettings(); return end
        setInfo = stripMap.toggleAuto()
        fillHotkeyBoxes()
        updateWindow()
    end
    NAV_KEYS.toggle, NAV_KEYS.default = toggleNavKeys, navDefault   -- one upvalue for the window setup (Lua 5.1: 60 max)

    local function setVolume(v)
        v = math.max(0, math.min(100, v))
        config.volume = v
        saveConfig()
        statusLine = volumeText()
        updateWindow()
    end

    local function stepVolume(dir)
        local cur = volumeLevel()
        for k, step in ipairs(VOLUME_STEPS) do
            if step == cur then
                local n = VOLUME_STEPS[math.max(1, math.min(#VOLUME_STEPS, k + dir))]
                setVolume(n)
                return
            end
        end
        setVolume(100)
    end

    local function showPanel()
        if menuBox then menuBox:setVisible(not isHidden and panel == "menu") end
        if setBox then setBox:setVisible(not isHidden and panel == "settings") end
        if textBox then textBox:setVisible(not isHidden and panel == "settings") end   -- v1.18: status box only with Options
        if box and box.BtnSettings then box.BtnSettings:setText(panel == "menu" and "Options" or "Navigate") end
        if panel ~= "settings" then blurHotkeyBoxes() end
        WH.fit()
    end

    local function placeWindow()
        local sw, sh = dxgui.GetScreenSize()
        local x = math.floor(math.max(0, math.min(config.windowPosition.x or 80, sw - WIN_W)))
        local h = WH.h or select(5, WH.layout())
        local y = math.floor(math.max(0, math.min(config.windowPosition.y or 200, sh - h)))
        window:setBounds(x, y, WIN_W, h)
        return x, y, sw, sh
    end

    -- v1.10: "not in a Huey" / "not in an OH-6" (the article follows the label's first letter)
    local function notInText(p)
        local label = tostring(p.label)
        return "not in " .. (label:match("^[AEIOUaeiou]") and "an " or "a ") .. label
    end

    -- why the window / keys are off now, or nil
    local function blockedReason()
        if not prof then return "no aircraft profiles installed" end
        if oldRunning(prof) then return "the old " .. tostring(prof.oldName or prof.key) .. " hook is running for the " .. prof.label end
        if otherAircraft() then
            if RL.crewOffType == unitType then return "crew off for " .. tostring(unitType) .. " (Special page)" end   -- v1.24
            return "no DCSCrew profile for " .. tostring(unitType)
        end
        local only = prof.only
        if only and config[only.key] and (inMission or not only.missionOnly) and not inAircraft(prof) then
            return notInText(prof)
        end
        return nil
    end

    local function show()
        if not window then
            log("window not opened: it was never created (see earlier lines)")
            return
        end
        local why = blockedReason()
        if why then
            log("window not opened: " .. why)
            return
        end
        scanSounds()
        local x, y, sw, sh = placeWindow()
        window:setVisible(true)
        window:setSkin(windowDefaultSkin)
        textBox:setVisible(true)
        box:setVisible(true)
        window:setHasCursor(true)
        isHidden = false
        showPanel()
        fillHotkeyBoxes()
        updateWindow()
        local bx, by, bw, bh = window:getBounds()
        log(string.format("window shown at %s,%s size %sx%s (screen %sx%s)",
            tostring(bx), tostring(by), tostring(bw), tostring(bh), tostring(sw), tostring(sh)))
    end

    function hide()
        if not window then return end
        -- hiding with setVisible(false) destroys the window, so swap to an
        -- invisible skin instead (same as Scratchpad / Walkman)
        blurHotkeyBoxes()
        if menu.keys then
            menu.keys = false
            if config.navKeysLockDCS then unlockKeyboardInput() end
        end
        window:setSkin(windowSkinHidden)
        textBox:setVisible(false)
        isHidden = true
        showPanel()
        box:setVisible(false)
        window:setHasCursor(false)
    end

    -- show the window with the frequency box focused (crew script "open" commands)
    local function radioOpen(which)
        local I = inst()
        if which and I and I.radioSelect then I.radioSelect(which) end
        if isHidden then show() end
        if not window or isHidden then return end
        panel = "menu"
        showPanel()
        if menuBox and menuBox.EditFreq then
            menuBox.EditFreq:setText("")
            pcall(menuBox.EditFreq.setFocused, menuBox.EditFreq, true)
            lockKeyboardInput()
        end
        statusLine = (I and I.radioOpenHint) and I.radioOpenHint() or ""
        updateWindow()
    end

    -- menu keys: the Window key opens the window on the menu with a highlight (v1.28; was the
    -- Menu key); the others only act while that menu is showing, so they don't fire menu items
    -- while you fly.
    local function navMenuOpen()
        return menu.keys and not isHidden and panel == "menu"
    end
    -- v1.42 (Toni, 19 Dec: head tracking to pick wheel slices) - step 1, log only: while the wheel shows,
    -- once a second, where the cockpit camera looks compared with the aircraft's nose (TrackIR / VR move the
    -- camera; so do mouse-look and snap views). Export.LoGetCameraPosition().x = the view direction (world:
    -- x north, y up, z east), LoGetSelfData() Heading / Pitch in radians. At most HEAD_LOG_MAX lines a mission.
    -- Config headLog = false turns it off.
    -- v1.43: the log is off unless config headLog = true (Toni's v1.42 log gave what step 2 needed)
    WH.HEAD_LOG_S, WH.HEAD_LOG_MAX = 1, 300
    -- view direction vs the nose: right +, up + (deg); nil when the export can't give it
    function WH.headRead()
        local Ex = rawget(_G, "Export")
        if not (Ex and Ex.LoGetCameraPosition and Ex.LoGetSelfData) then return nil end
        local okC, cp = pcall(Ex.LoGetCameraPosition)
        local okS, sd = pcall(Ex.LoGetSelfData)
        if not (okC and type(cp) == "table" and type(cp.x) == "table" and okS and type(sd) == "table") then return nil end
        local f = cp.x
        local yaw = math.deg(math.atan2(tonumber(f.z) or 0, tonumber(f.x) or 1))
        local pitch = math.deg(math.asin(math.max(-1, math.min(1, tonumber(f.y) or 0))))
        return (yaw - math.deg(tonumber(sd.Heading) or 0) + 540) % 360 - 180, pitch - math.deg(tonumber(sd.Pitch) or 0)
    end
    function WH.headLog()
        if config.headLog ~= true or isHidden or panel ~= "menu" then return end
        local t = now()
        if t - (WH.headAt or -1e9) < WH.HEAD_LOG_S or (WH.headN or 0) >= WH.HEAD_LOG_MAX then return end
        WH.headAt = t
        local ry, rp = WH.headRead()
        if not ry then
            if not WH.headNoted then WH.headNoted = true; log("head: no camera / own data here (export off?)") end
            return
        end
        WH.headN = (WH.headN or 0) + 1
        log(string.format("head: view %.1f deg %s, %.1f deg %s of the nose (camera vs aircraft)",
            math.abs(ry), ry >= 0 and "right" or "left", math.abs(rp), rp >= 0 and "up" or "down"))
    end
    -- v1.43 (Toni, 19 Dec): head select. The head-select key (Special page, top-level headSelectHotkey, default
    -- none) opens the wheel if needed and takes the present view as the centre. Turning the head HEAD_DEAD..
    -- HEAD_MAX deg from it toward a slice's clock position (up = slot 1, right = slot 3 ...) highlights that
    -- slice and makes it the menu selection; the Select key runs it. The key again, any other menu key, the
    -- wheel closing or HEAD_TIMEOUT s with no selection end it (v1.44; v1.43: any menu key ended it). Samples that jump more than HEAD_JUMP deg since the last one
    -- (snap views, mouse-look) or look more than 120 deg off the nose are skipped. Where the wheel sits on the
    -- screen doesn't matter - only the head's movement from the centre counts.
    WH.HEAD_DEAD, WH.HEAD_MAX, WH.HEAD_JUMP, WH.HEAD_TIMEOUT = 5, 45, 25, 20
    function WH.headEnd(why)
        if not WH.head then return end
        WH.head = nil
        log("head select: off (" .. tostring(why) .. ")")
    end
    function WH.headToggle()
        if WH.head then WH.headEnd("key again"); statusLine = ""; if updateWindow then updateWindow() end; return end
        if (isHidden or panel ~= "menu" or not menu.keys) and WH.navKey then WH.navKey("navmenu") end
        if isHidden then return end
        local ry, rp = WH.headRead()
        if not ry then
            log("head select: no camera data (export off on this server?)")
            statusLine = "Head select: no head / camera data here"
            if updateWindow then updateWindow() end
            return
        end
        WH.head = { y0 = ry, p0 = rp, ly = ry, lp = rp, at = now() }
        log(string.format("head select: on, centre %.1f / %.1f deg", ry, rp))
        statusLine = "Head select: turn your head toward a slice, then Select (head key again = cancel)"
        if updateWindow then updateWindow() end
    end
    function WH.headFrame()
        local Hd = WH.head
        if not Hd then return end
        if isHidden or panel ~= "menu" then WH.headEnd("wheel closed"); return end
        if now() - Hd.at > WH.HEAD_TIMEOUT then
            WH.headEnd("timeout"); statusLine = ""; if updateWindow then updateWindow() end; return
        end
        local ry, rp = WH.headRead()
        if not ry then return end
        local jump = math.max(math.abs((ry - Hd.ly + 540) % 360 - 180), math.abs(rp - Hd.lp))
        Hd.ly, Hd.lp = ry, rp
        if jump > WH.HEAD_JUMP or math.abs(ry) > 120 then return end
        local dy, dp = (ry - Hd.y0 + 540) % 360 - 180, rp - Hd.p0
        local mag = math.sqrt(dy * dy + dp * dp)
        if mag < WH.HEAD_DEAD or mag > WH.HEAD_MAX then return end
        local ang = math.deg(math.atan2(dy, dp)) % 360
        local slot = math.floor(ang / (360 / WHEEL_SLOTS) + 0.5) % WHEEL_SLOTS + 1
        if Hd.pressAt and slot == Hd.pressSlot then return end   -- v1.44: still on the slice just selected
        Hd.pressAt = nil
        if slot ~= Hd.slot then
            Hd.slot = slot
            log(string.format("head select: slot %d (%.1f deg %s, %.1f deg %s)", slot, math.abs(dy), dy >= 0 and "right" or "left",
                math.abs(dp), dp >= 0 and "up" or "down"))
            WH.hover(slot, true, "head")
        end
    end
    local function freqBoxFocused()   -- or the reference altitude box
        for _, n in ipairs({ "EditFreq", "EditRefAlt" }) do
            local e = menuBox and menuBox[n]
            if e then
                local ok, f = pcall(e.getFocused, e)
                if ok and f then return true end
            end
        end
        return false
    end
    WH.freqBoxFocused = freqBoxFocused
    -- v1.48: close an open frequency / reference altitude entry: unfocus, unlock the keyboard, empty the
    -- frequency box (Cancel Entry on the hub, or the Back key while it is open)
    function WH.cancelEntry(how)
        for _, n in ipairs({ "EditFreq", "EditRefAlt" }) do
            local e = menuBox and menuBox[n]
            if e then pcall(e.setFocused, e, false) end
        end
        if menuBox and menuBox.EditFreq then pcall(menuBox.EditFreq.setText, menuBox.EditFreq, "") end
        unlockKeyboardInput()
        statusLine = ""
        log("entry cancelled (" .. tostring(how) .. ")")
        updateWindow()
    end
    local function navKey(action)
        if freqBoxFocused() then                     -- typing a frequency
            if action == "navback" then WH.cancelEntry("Back key") end   -- v1.48: the Back key cancels it
            return
        end
        WH.hoverSlot, WH.hoverOwner = nil, nil       -- v1.42: a menu key takes over from the mouse
        -- v1.44 (Toni, 20 Dec): menu keys no longer end head select - only the head key again, the wheel
        -- closing or HEAD_TIMEOUT s with no selection
        if action == "navmenu" then                  -- v1.28: the Window key, window hidden
            if isHidden then show() end
            if isHidden then return end              -- window could not open
            panel = "menu"
            showPanel()
            if not menu.received then setFlag(prof.flags.MENU_RESEND, 1) end
            if config.navKeys then                   -- Keyboard menu: Off = the wheel without a highlight
                menu.keys = true
                if config.navKeysLockDCS then           -- v1.42: only the menu keys (their key, without modifiers)
                    local only = {}
                    for _, n in ipairs({ "navKeyPrev", "navKeyNext", "navKeyBack", "navKeySelect" }) do
                        local k = tostring(config[n] or ""):match("([^+]+)$")
                        if k and k ~= "" then only[#only + 1] = k end
                    end
                    lockKeyboardInput(only)
                end
                -- the key hint only replaces an empty line or an older hint: a crew status
                -- ("Copilot has control: ...") opened with the Window key is kept
                local old = tostring(statusLine or "")
                if old == "" or old:sub(1, 10) == "Menu keys:" then statusLine = "Menu keys: " .. string.format("%s / %s move, %s select, %s back (at the top: close), %s close",
                    tostring(config.navKeyPrev), tostring(config.navKeyNext), tostring(config.navKeySelect),
                    tostring(config.navKeyBack), tostring(config.hotkey)) end
            elseif tostring(statusLine):sub(1, 10) == "Menu keys:" then
                statusLine = ""                          -- no stale key hint with the keyboard menu off
            end
            updateMenu(); updateWindow()
            return
        end
        if not navMenuOpen() or not menu.received then return end
        local list = menu.kids[menu.cur] or {}
        menuShown()                                   -- keeps menu.sel in range
        if (action == "navnext" or action == "navprev") and #list > WHEEL_SLOTS then
            -- wheel with pages: A / D go round this page's items and the More slice
            local per = perPage(#list)
            local first = (menu.page - 1) * per
            local c = math.min(per, #list - first)
            local n = c + 1
            local pos = menu.onMore and n or (menu.sel - first)
            pos = (action == "navnext") and (pos % n + 1) or ((pos - 2) % n + 1)
            menu.onMore = (pos == n)
            if not menu.onMore then menu.sel = first + pos end
            updateMenu()
            return
        end
        if action == "navselect" and menu.onMore then
            local per = perPage(#list)
            local pages = math.max(1, math.ceil(#list / per))
            menu.page = menu.page % pages + 1
            menu.sel, menu.onMore = (menu.page - 1) * per + 1, false
            updateMenu()
            return
        end
        if action == "navnext" or action == "navprev" then
            if #list == 0 then return end
            local per = perPage(#list)
            menu.sel = (action == "navnext") and (menu.sel % #list + 1) or ((menu.sel - 2) % #list + 1)
            menu.page = math.ceil(menu.sel / per)
            updateMenu()
        elseif action == "navselect" then
            local id = list[menu.sel]
            if not id then return end
            local per = perPage(#list)
            menu.page = math.ceil(menu.sel / per)
            menuPress(menu.sel - (menu.page - 1) * per)
        elseif action == "navback" then
            if menu.cur == menu.root then hide(); return end
            local from = menu.cur
            local it = menu.items[menu.cur]
            menu.cur = (it and it.parent ~= 0 and menu.items[it.parent]) and it.parent or menu.root
            local up = menu.kids[menu.cur] or {}
            menu.sel, menu.selFor, menu.onMore = 1, menu.cur, false
            for i, v in ipairs(up) do if v == from then menu.sel = i end end
            menu.page = math.ceil(menu.sel / perPage(#up))
            updateMenu()
        end
    end
    WH.navKey = navKey                                 -- v1.43: head select opens the wheel

    function runHotkey(key)
        local action = hotkeyAction[key]
        if not action then return end      -- an old hotkey that was changed
        local why = blockedReason()
        -- v1.20: the strip-map keys work in every aircraft (not while an old hook runs this one)
        local sm = action == "stripmap" or action == "smprev" or action == "smnext" or action == "smclock" or action == "smclockshow"
        local xh = action == "xhair"       -- v1.24: the F10 crosshair, every aircraft too
        if why and (sm or xh) and prof and not (oldRunning(prof) and not otherAircraft()) then why = nil end
        if why and not (prof and prof.only and why == notInText(prof)) then
            log("hotkey " .. key .. " ignored (" .. why .. ")")
            return
        end
        log("hotkey " .. key .. " pressed (" .. action .. ")")
        if action == "toggle" then         -- v1.28: shows the window on the menu (keys on), or hides it
            if isHidden then navKey("navmenu") else hide() end
        elseif action == "headsel" then    -- v1.43
            WH.headToggle()
        elseif xh then
            if RL.wpt then statusLine = RL.wpt.toggleCrosshair() or ""; if updateWindow then updateWindow() end
            else log("waypoint module not loaded (see earlier lines)") end
        elseif sm then
            if not stripMap then log("strip map not loaded (see earlier lines)")
            elseif action == "stripmap" then stripMap.toggle()
            elseif action == "smclock" then stripMap.clockPress("key " .. key)   -- v1.24
            elseif action == "smclockshow" then stripMap.toggleClock()   -- v1.49: Show/Hide Stopwatch
            else stripMap.keyStep(action == "smprev" and -1 or 1) end
        elseif action:sub(1, 3) == "nav" then
            navKey(action)
        elseif RL.downReply("hotkey " .. tostring(action)) then   -- v1.24: stood down on a client
        else                               -- a profile hotkey (Mosquito: autopilot)
            local I = inst()
            if I and I.hotkey then I.hotkey(action) end
        end
    end

    local function addClick(widget, fn)
        widget:addMouseUpCallback(function()
            if RL.dead then return end
            local ok, err = pcall(fn)
            if not ok then log("button error: " .. tostring(err)) end
        end)
    end

    local function setupHotkeyBox(edit)
        edit:addFocusCallback(function(self)
            if self:getFocused() then lockKeyboardInput() else unlockKeyboardInput() end
        end)
        edit:addKeyDownCallback(function(self, keyName)
            if keyName == "escape" then
                fillHotkeyBoxes(); blurHotkeyBoxes(); setInfo = ""; updateSettings()
            elseif keyName == "return" or keyName == "enter" then
                local ok, err = pcall(applyHotkeysFromBoxes)
                if not ok then log("hotkey apply error: " .. tostring(err)) end
            end
        end)
    end

    -- window title, menu title and tooltips for the current profile
    local titledFor
    local function retitle()
        if not window or not prof or titledFor == prof then return end
        titledFor = prof
        pcall(window.setText, window, prof.windowTitle or prof.crew)
        WH.cap = tostring(prof.windowTitle or prof.crew)      -- v1.18: see WH.showTitle
        local tips = {
            { setBox and setBox.BtnBridge, string.format("Set flag %s = %d; the mod should play %s",
                prof.flags.SOUND, prof.flagTest.id, prof.soundIds[prof.flagTest.id]) },
            { box and box.BtnSettings, "Options: keys, volume and tests; Navigate: back to the " .. prof.crew .. " menu" },
        }
        for _, t in ipairs(tips) do
            if t[1] and t[1].setTooltipText then pcall(t[1].setTooltipText, t[1], t[2]) end
        end
        log("window title: " .. tostring(prof.windowTitle or prof.crew))
    end

    local function createWindow()
        if window then return end
        if lfs.attributes(DLG_PATH, "mode") ~= "file" then
            log("window layout not found: " .. DLG_PATH)
            window = false
            return
        end
        window = DialogLoader.spawnDialogFromFile(DLG_PATH)
        windowDefaultSkin = window:getSkin()
        textBox = window.NavText
        menuBox = window.MenuBox
        setBox  = window.SetBox
        box     = window.Box
        if menuBox then
            for i = 1, WHEEL_SLOTS do
                local n, b = i, menuBox["Menu" .. i]
                addClick(b, function() menuPress(n) end)
                WH.addHover(n, b)                                   -- v1.40
                if b and b.getSkin then
                    local ok, sk = pcall(b.getSkin, b)
                    if ok and type(sk) == "table" then
                        WH.skin[i], WH.skinHL[i] = WH.makeSkin(sk, false), WH.makeSkin(sk, true)
                        menuHLOn[i] = nil
                    end
                end
            end
            -- v1.41 (Toni, 19 Dec: hover / click only over the text box): invisible WheelHit<k> cells tile the ring
            -- (tools/make_wheel_hits.py); each takes the slice its centre is in - hover highlights it, a click runs it
            WH.hits = {}
            for k = 1, 400 do
                local hb = menuBox["WheelHit" .. k]
                if not hb then break end
                local okB, bx, by, bw, bh = pcall(hb.getBounds, hb)
                if okB and type(bx) == "table" then bx, by, bw, bh = bx.x, bx.y, bx.w or bx.width, bx.h or bx.height end
                if okB and type(bx) == "number" then
                    local dx, dy = bx + bw / 2 - WH.CX, by + bh / 2 - WH.CY
                    local ang = math.deg(math.atan2(dx, -dy)) % 360          -- clockwise from the top
                    local slot = math.floor(ang / (360 / WHEEL_SLOTS) + 0.5) % WHEEL_SLOTS + 1
                    WH.hits[#WH.hits + 1] = { b = hb, slot = slot }
                    if hb.getSkin then
                        local okS, sk = pcall(hb.getSkin, hb)
                        local tsk = okS and type(sk) == "table" and WH.makeSkin(sk, false) or nil
                        if tsk then pcall(hb.setSkin, hb, tsk) end
                    end
                    pcall(hb.setText, hb, "")
                    addClick(hb, function() menuPress(slot) end)
                    WH.addHover(slot, hb, true)
                end
            end
            log("menu wheel: " .. #WH.hits .. " hit cells - the whole slice takes the mouse")
            if menuBox.WheelPic and menuBox.WheelPic.getSkin then
                local ok, sk = pcall(menuBox.WheelPic.getSkin, menuBox.WheelPic)
                WH.picBase = ok and type(sk) == "table" and skinCopy(sk) or nil
            end
            if menuBox.BtnBack and menuBox.BtnBack.getSkin then    -- hub button: transparent too, in the wheel
                local ok, sk = pcall(menuBox.BtnBack.getSkin, menuBox.BtnBack)
                if ok and type(sk) == "table" then WH.backWheel = WH.makeSkin(sk, false) end
            end
            addClick(menuBox.BtnLess, function()            -- v1.35: LESS / MORE
                config.wheelCompact = not (config.wheelCompact == true)
                saveConfig()
                log("crew window: " .. (config.wheelCompact and "LESS (wheel only)" or "MORE (full view)"))
                WH.fit()
            end)
            addClick(menuBox.BtnBack, function()
                if WH.freqBoxFocused and WH.freqBoxFocused() then WH.cancelEntry("Cancel Entry"); return end   -- v1.48
                if menu.cur == menu.root then hide(); return end   -- hub: Close
                local it = menu.items[menu.cur]
                menu.cur, menu.page = (it and it.parent ~= 0 and menu.items[it.parent]) and it.parent or menu.root, 1
                updateMenu()
            end)
            if menuBox.EditFreq and menuBox.BtnTune then
                local function tuneFromBox()
                    local edit = menuBox.EditFreq
                    pcall(edit.setFocused, edit, false)
                    unlockKeyboardInput()
                    if RL.downReply("tune") then return end   -- v1.24
                    local I = inst()
                    if not (I and I.tuneFromBox) then statusLine = "Radio module not loaded (see DCSCrew.log)"; updateWindow(); return end
                    local status, boxText = I.tuneFromBox(edit:getText(), inMission)
                    if boxText then edit:setText(boxText) end
                    statusLine = status or ""
                    updateWindow()
                end
                addClick(menuBox.BtnTune, tuneFromBox)
                if menuBox.BtnRadioSel then
                    addClick(menuBox.BtnRadioSel, function()
                        if RL.downReply("radio select") then return end   -- v1.24
                        local I = inst()
                        if I and I.radioCycle then statusLine = I.radioCycle() or "" end
                        updateWindow()
                    end)
                end
                local edit = menuBox.EditFreq
                local okF, errF = pcall(function()
                    edit:addFocusCallback(function(self)
                        if self:getFocused() then lockKeyboardInput() else unlockKeyboardInput() end
                        pcall(updateMenu)                   -- v1.48: hub "Cancel Entry" / "Back"
                    end)
                    edit:addKeyDownCallback(function(self, keyName)
                        if keyName == "escape" then
                            pcall(self.setFocused, self, false); unlockKeyboardInput()
                        elseif keyName == "return" or keyName == "enter" then
                            local ok, err = pcall(tuneFromBox)
                            if not ok then log("tune error: " .. tostring(err)) end
                        end
                    end)
                end)
                if not okF then log("frequency box setup failed (typing may move the aircraft): " .. tostring(errF)) end
            end
            -- reference altitude row. Set (or Enter) takes the box; an empty box = present altitude
            -- to the nearest 100 ft (metric: 10 m). Calls ON / OFF toggles the deviation callouts.
            if menuBox.EditRefAlt and menuBox.BtnRefSet then
                local edit = menuBox.EditRefAlt
                local function setRefFromBox()
                    pcall(edit.setFocused, edit, false)
                    unlockKeyboardInput()
                    if RL.downReply("reference altitude") then return end   -- v1.24
                    local refAlt = curRefAlt()
                    if not refAlt then statusLine = "RefAlt module not loaded (see DCSCrew.log)"; updateWindow(); return end
                    local ft, err = refAlt.parse(edit:getText())
                    -- v1.09: in metres with Settings > Metric/Imperial = metric (ft stays inside)
                    local metric = refAlt.units and refAlt.units() == "metric"
                    if not ft and err == "empty" then
                        local alt = refAlt.altitude()   -- what the altimeter shows
                        if not alt then statusLine = "Reference altitude: type it in " .. (metric and "metres" or "feet") ..
                            " (no altitude to take)"; updateWindow(); return end
                        ft = refAlt.roundPresent and refAlt.roundPresent(alt) or math.floor(alt / 100 + 0.5) * 100
                    elseif not ft then
                        statusLine = "Reference altitude: " .. err; updateWindow(); return
                    end
                    refAlt.setRef(ft)
                    edit:setText(refAlt.boxText and refAlt.boxText(ft) or tostring(ft))
                    statusLine = "Reference altitude " .. (refAlt.show and refAlt.show(ft) or (refAlt.format(ft) .. " ft")) ..
                        (refAlt.on and "" or " - press Calls OFF to turn the callouts on")
                    updateWindow()
                end
                addClick(menuBox.BtnRefSet, setRefFromBox)
                if menuBox.BtnRefCall then
                    addClick(menuBox.BtnRefCall, function()
                        if RL.downReply("reference altitude calls") then return end   -- v1.24
                        local refAlt = curRefAlt()
                        if not refAlt then statusLine = "RefAlt module not loaded (see DCSCrew.log)"; updateWindow(); return end
                        local typed = refAlt.parse(edit:getText())
                        if typed and typed ~= refAlt.ref then refAlt.setRef(typed) end   -- typed but not Set yet
                        statusLine = refAlt.set("toggle")
                        updateWindow()
                    end)
                end
                local okA, errA = pcall(function()
                    edit:addFocusCallback(function(self)
                        if self:getFocused() then lockKeyboardInput() else unlockKeyboardInput() end
                        pcall(updateMenu)                   -- v1.48: hub "Cancel Entry" / "Back"
                    end)
                    edit:addKeyDownCallback(function(self, keyName)
                        if keyName == "escape" then
                            pcall(self.setFocused, self, false); unlockKeyboardInput()
                        elseif keyName == "return" or keyName == "enter" then
                            local ok, err = pcall(setRefFromBox)
                            if not ok then log("reference altitude error: " .. tostring(err)) end
                        end
                    end)
                end)
                if not okA then log("reference altitude box setup failed (typing may move the aircraft): " .. tostring(errA)) end
            end
        end
        if menuBox and RL.wpt then RL.wpt.attach(menuBox, "crew") end   -- v1.24: waypoint box
        if setBox then
            addClick(setBox.BtnVolDown, function() stepVolume(-1) end)
            addClick(setBox.BtnVolUp, function() stepVolume(1) end)
            addClick(setBox.BtnVolTest, function()
                stopSound()
                local name = (config.greetingSound ~= "" and findSound(prof, config.greetingSound))
                    and config.greetingSound or soundFiles[1]
                if name then play(name) end
                statusLine = volumeText() .. (name and (" - " .. name) or " - no sound files")
                updateWindow()
            end)
            addClick(setBox.BtnApply, applyHotkeysFromBoxes)
            addClick(setBox.BtnDefaults, function()
                setBox.EditHk1:setText("Ctrl+v")
                if setBox.EditHk3 then setBox.EditHk3:setText("Ctrl+Shift+v") end
                for _, k in ipairs(NAV_KEYS) do         -- v1.10: this aircraft's default menu keys
                    local b = setBox[k.box]
                    if b then b:setText(tostring(NAV_KEYS.default(k.key) or "")) end
                end
                applyHotkeysFromBoxes()
            end)
            if setBox.BtnNavKeys then addClick(setBox.BtnNavKeys, NAV_KEYS.toggle) end
            if setBox.BtnMapAuto then addClick(setBox.BtnMapAuto, NAV_KEYS.mapAuto) end   -- v1.12
            if setBox.BtnReload then        -- v1.02: reload all DCSCrew files, two presses within 5 s
                addClick(setBox.BtnReload, function()
                    local t = now()
                    if t - RL.confirmAt <= 5 then
                        RL.confirmAt = -1e9
                        setInfo = "Reloading DCSCrew ..."
                        updateSettings()
                        log("Options: Reload DCSCrew confirmed")
                        H.requestReload("Options button")
                    else
                        RL.confirmAt = t
                        setInfo = "Press Reload DCSCrew again to confirm"
                        updateSettings()
                    end
                end)
            end
            addClick(setBox.BtnBridge, function()
                if not inMission then
                    statusLine = "Flag test needs a running mission"
                else
                    local ft = prof.flagTest
                    setFlag(prof.flags.SOUND, ft.id)
                    statusLine = "Flag " .. prof.flags.SOUND .. " set to " .. ft.id .. " - expect '" .. ft.expect .. "'"
                end
                updateWindow()
            end)
            addClick(setBox.BtnOwnship, function()
                statusLine = "Own a/c: " .. ownshipText()
                updateWindow()
            end)
            local edits = { setBox.EditHk1, setBox.EditHk3 }
            for _, k in ipairs(NAV_KEYS) do edits[#edits + 1] = setBox[k.box] end   -- v1.10: menu keys
            for _, edit in pairs(edits) do
                local ok, err = pcall(setupHotkeyBox, edit)
                if not ok then log("hotkey box setup failed (typing may move the aircraft): " .. tostring(err)) end
            end
        end

        -- v1.18: the Sound test and Stop buttons are gone; BtnSettings reads Options / Navigate
        addClick(box.BtnSettings, function()
            panel = (panel == "menu") and "settings" or "menu"
            setInfo = ""
            showPanel()
            fillHotkeyBoxes()
            updateWindow()
        end)
        addClick(box.BtnClose, hide)
        if box.BtnMap then
            addClick(box.BtnMap, function()
                if stripMap then stripMap.toggle() else statusLine = "Strip map not loaded (see DCSCrew.log)"; updateWindow() end
            end)
        end

        applyHotkeys()

        window:addPositionCallback(function(self)
            local x, y = self:getPosition()
            local w, h = self:getSize()
            local sw, sh = dxgui.GetScreenSize()
            x = math.max(0, math.min(x, sw - w))
            y = math.max(0, math.min(y, sh - h))
            self:setPosition(x, y)
            config.windowPosition = { x = x, y = y }
            saveConfig()
        end)

        placeWindow()
        window:setVisible(true)
        hide()
        retitle()
        log(crewName() .. " window created (hotkey " .. config.hotkey .. ")")
    end

    ------------------------------------------------------------
    -- Helpers for the modules
    ------------------------------------------------------------
    local function ownPos()
        if not (Export and Export.LoGetSelfData) then return nil end
        if Export.LoIsOwnshipExportAllowed and not Export.LoIsOwnshipExportAllowed() then return nil end
        local d = Export.LoGetSelfData()
        return d and d.Position and { x = d.Position.x, z = d.Position.z } or nil
    end

    -- v1.23: no cockpit device (clicks) before LoGetSelfData().Flags.Born - earlier writes crash DCS
    -- (the Edward author's finding); all modes, single player and the host included
    RL.born = function()
        local t = now()
        if RL.bornAt ~= t then
            RL.bornAt = t
            local ok, d = pcall(function() return Export and Export.LoGetSelfData and Export.LoGetSelfData() end)
            local b = ok and type(d) == "table" and type(d.Flags) == "table" and d.Flags.Born == true
            if not b and RL.bornNow ~= false then log("cockpit writes wait until the aircraft is born (Flags.Born)") end
            RL.bornNow = b
        end
        return RL.bornNow
    end
    -- the Export table the modules get: GetDevice / LoSetCommand do nothing before Born
    RL.exportView = setmetatable({}, { __index = function(_, k)
        local v = Export and Export[k]
        if v ~= nil and (k == "GetDevice" or k == "LoSetCommand" or k == "LoSetCommandEx") then
            return function(...) if RL.born() then return v(...) end return nil end
        end
        return v
    end })

    local function getDevice(id)
        if not (Export and Export.GetDevice) then return nil end
        if not RL.born() then return nil end
        local ok, d = pcall(Export.GetDevice, id)
        if ok and (type(d) == "table" or type(d) == "userdata") then return d end
        return nil
    end

    -- cockpit argument n on device 0, or nil
    local function cockpitArg(n)
        local d = getDevice(0)
        if not (d and d.get_argument_value) then return nil end
        local okV, v = pcall(d.get_argument_value, d, n)
        return okV and tonumber(v) or nil
    end

    -- own true altitude above sea level in feet (Export), or nil
    local function ownAltFt()
        if not (Export and Export.LoGetAltitudeAboveSeaLevel) then return nil end
        if Export.LoIsOwnshipExportAllowed and not Export.LoIsOwnshipExportAllowed() then return nil end
        local ok, m = pcall(Export.LoGetAltitudeAboveSeaLevel)
        return (ok and tonumber(m)) and m / 0.3048 or nil
    end

    local function getTheatre()
        local ok, m = pcall(DCS.getCurrentMission)
        return ok and type(m) == "table" and m.mission and m.mission.theatre or nil
    end

    ------------------------------------------------------------
    -- v1.21: Common\ATC (ATC contact tracker, vectors / divert for any aircraft)
    ------------------------------------------------------------
    local function loadATC()
        ATC.contact, ATC.vectors = false, false
        local own = function() return canLoadHere() end
        local pathC = COMMON_DIR .. [[ATC\ATCContact.lua]]
        -- v1.22: the map's Radio.lua callsigns (DCS ATC says "MELODRAMA" for GermanyCW Damgarten)
        local mapRadio
        local pathR = COMMON_DIR .. [[Radio\MapRadio.lua]]
        if lfs.attributes(pathR, "mode") == "file" then
            local okR, mk = pcall(dofile, pathR)
            if okR and type(mk) == "function" then
                mapRadio = mk({ log = log, lfs = lfs, getTheatre = getTheatre,
                    installDir = function() return lfs.currentdir and lfs.currentdir() or nil end,
                    folder = function() local ok, f = pcall(function() return config.terrainsFolder end); return ok and f or nil end })
            else
                log("ATC contact: " .. pathR .. " didn't load: " .. tostring(mk))
            end
        end
        if lfs.attributes(pathC, "mode") == "file" then
            ATC.contact = dofile(pathC)({
                log = log, now = modelTime,
                inServer = function(code) if own() then return inServer(code) end end,
                toMission = function(code)               -- the crew scripts' env (as the crew script loader)
                    if not (own() and net and net.dostring_in) then return nil end
                    return pcall(CL.on() and CL.dostringIn or net.dostring_in, "mission", "a_do_script(" .. string.format("%q", code) .. ")")
                end,
                playerKey = function() return tostring(unitType) .. "|" .. tostring(RL.playerUnit) end,
                divertTarget = function() return ATC.vectors and ATC.vectors.lastDivert or nil end,   -- v1.54: ship contact
                playerUnitName = function()              -- ASSUMED: DCS.getUnitProperty / DCS.UNIT_NAME (hook API)
                    local ok, n = pcall(function() return DCS.getUnitProperty(DCS.getPlayerUnit(), DCS.UNIT_NAME) end)
                    return ok and type(n) == "string" and n or ""
                end,
                myPlayerId = function()
                    local ok, id = pcall(function() return net.get_my_player_id() end)
                    return ok and id or nil
                end,
                radioCallsigns = function()              -- cached per map in MapRadio
                    if not mapRadio then return nil end
                    local ok, t = pcall(mapRadio.callsigns)
                    return ok and t or nil
                end,
            })
        else
            log("ATC contact: " .. pathC .. " not found - vectors need a contact, so they stay off")
        end
        local pathV = COMMON_DIR .. [[ATC\ATCVectors.lua]]
        if lfs.attributes(pathV, "mode") == "file" then
            ATC.vectors = dofile(pathV)({
                log = log, now = now, modelTime = modelTime, inServer = inServer, outText = outText,
                enqueueList = function(names) enqueueList(names) end,
                atcContact = function() return ATC.contact and ATC.contact.contact() or nil end,
                atcClear = function(why) if ATC.contact then ATC.contact.clear(why or "cancel") end end,
                bindShip = function(site) return ATC.contact and ATC.contact.bindShip and ATC.contact.bindShip(site) or false end,
                getMission = function() local ok, m = pcall(DCS.getCurrentMission); return ok and m or nil end,
                isOwn = canLoadHere, inMission = function() return inMission end,
                otherAircraft = function() return otherAircraft() end, playerUnit = function() return RL.playerUnit end,
                -- v1.23: spoken QFE in mmHg with Metric: the player's aircraft's own setting
                -- (config[<profile>].units); an aircraft without a profile: a top-level
                -- units = "metric" in DCSCrewConfig.lua (set by DCS Options > Special > DCSCrew,
                -- "Units for aircraft without a crew profile"), else imperial
                units = function()
                    local u
                    if unitProf then u = ownTable(unitProf).units elseif store then u = store.units end
                    return u == "metric" and "metric" or "imperial"
                end,
                unitType = function() return unitType end,
            })
        end
        RL.vecSent = nil
    end

    -- Minor fix 9 (Toni, 13 Dec): while the strip map's vectors (ATC.vectors) run, the crew
    -- script keeps its automatic steering cues quiet (CREW_TEXT.cuesQuiet in the crew scripts).
    -- It learns that from the global DCSCREW_VEC = { on = true|false } in its env: the mission,
    -- or the client sandbox in client mode (same route as the crew menu commands / DCSCREW_ATC).
    -- Sent when the state changes and every 10 s while on (a crew script loaded mid-vectors).
    -- ASSUMED: a_do_script in the crew's env sets a global the crew script reads (as DCSCREW_ATC).
    function RL.vecToCrew()
        if not ATC.vectors or not ATC.vectors.active then return end
        local okA, a = pcall(ATC.vectors.active)
        local on = okA and a ~= nil
        local tm = now()
        local sent = RL.vecSent or false          -- nil (nothing sent yet) = off: nothing to undo
        if on == sent and (not on or tm - (RL.vecAt or -1e9) < 10) then return end
        if not (inMission and canLoadHere() and net and net.dostring_in) then return end
        local code = string.format("DCSCREW_VEC = { on = %s, t = %d }", tostring(on), math.floor(tm))
        local ok, res, success = pcall(CL.on() and CL.dostringIn or net.dostring_in, "mission",
            "a_do_script(" .. string.format("%q", code) .. ")")
        if on ~= sent then
            log("vectors " .. (on and "on" or "off") .. " - crew steering cues " .. (on and "quiet" or "back") ..
                ((ok and success ~= false) and "" or (" (not sent: " .. tostring(res) .. ")")))
        end
        RL.vecSent, RL.vecAt = on, tm
    end

    ------------------------------------------------------------
    -- v1.23: DCS Options > Special > DCSCrew (Common\Options\SpecialPage.lua). The page is
    -- read every 2 s in a mission; a value changed there goes into DCSCrewConfig.lua, a key
    -- changed in the crew window or the strip map goes to the page.
    ------------------------------------------------------------
    function RL.loadSpecial()
        RL.special = false
        local path = COMMON_DIR .. [[Options\SpecialPage.lua]]
        if lfs.attributes(path, "mode") ~= "file" then log("Special page: " .. path .. " not found - off"); return end
        local okL, make = pcall(dofile, path)
        if not okL or type(make) ~= "function" then log("Special page load error: " .. tostring(make)); return end
        local okM, sp = pcall(make, {
            log = log, defsPath = COMMON_DIR .. [[Options\SpecialDefs.lua]],
            store = function() return store end, saveConfig = saveConfig,
            checkHotkey = checkHotkey, checkNavKey = checkNavKey,
        })
        if not okM or type(sp) ~= "table" then log("Special page load error: " .. tostring(sp)); return end
        RL.special = sp
    end
    function RL.syncSpecial()
        local okS, changed = pcall(RL.special.sync)
        if not okS then log("Special page error: " .. tostring(changed)); RL.special = false; return end
        if changed and changed.keys then
            pcall(applyHotkeys)
            pcall(fillHotkeyBoxes)
        end
        -- Middle Way r1: Crew runs in changed on the page during a mission: logged, applies next mission
        if changed and changed.crew and RL.crewEnvM ~= nil and RL.crewEnv then pcall(RL.crewEnv) end
        -- v1.37: crew call settings changed on the page: they apply from the next mission
        if changed and changed.calls then
            log("crew call settings (Special page) apply from the next mission; the wheel's Settings > Sideslip Calls / Turn Cues switch them now")
        end
    end

    ------------------------------------------------------------
    -- v1.24: waypoint box (crew window + strip map) and F10 crosshair: Common\Waypoint\Waypoint.lua
    ------------------------------------------------------------
    function RL.loadWpt()
        RL.wpt = false
        local dir = COMMON_DIR .. [[Waypoint\]]
        if lfs.attributes(dir .. "Waypoint.lua", "mode") ~= "file" then
            log("waypoint: " .. dir .. "Waypoint.lua not found - no waypoint box"); return
        end
        RL.wpt = dofile(dir .. "Waypoint.lua")({
            log = log, now = now, dir = dir, config = config, addClick = addClick,
            lockKeyboard = lockKeyboardInput, unlockKeyboard = unlockKeyboardInput,
            DialogLoader = DialogLoader, dxgui = dxgui, Skin = Skin,
            Export = function() return rawget(_G, "Export") end,      -- reads only (camera, self, ground)
            inServer = function(code) if canLoadHere() then return inServer(code) end end,
            crewOn = function()                        -- a crew script runs for this aircraft (as mode())
                if not (inMission and unitProf and prof) or otherAircraft() then return nil end
                local st = PS[unitProf]
                if st and st.loadState == "done" and (st.crewN == 1 or st.crewN == 2) then return prof.crew end
            end,
            toCrew = function(code)                    -- SP / host: the mission; MP client: its own world (ASSUMED: as the crew menu commands, CL.dostringIn)
                if not canLoadHere() then return false, "not here (MP client without its own world)" end
                local ok, res, success = pcall(CL.on() and CL.dostringIn or net.dostring_in, "mission",
                    "a_do_script(" .. string.format("%q", code) .. ")")
                if not ok then return false, res end
                return success ~= false, res
            end,
            units = function()
                local u
                if unitProf then u = ownTable(unitProf).units elseif store then u = store.units end
                return u == "metric" and "metric" or "imperial"
            end,
            stripMap = function() return stripMap or nil end,
            magVar = function(lat, lon)               -- v1.24: deg east +, as the strip map (nil = none)
                if stripMap and stripMap.magVarAt then return (stripMap.magVarAt(lat, lon)) end
            end,
            theatre = getTheatre,
            clock = function()
                local okM, m = pcall(DCS.getCurrentMission)
                local st = okM and type(m) == "table" and m.mission and tonumber(m.mission.start_time) or 0
                local okT, t = pcall(DCS.getModelTime)
                return st + ((okT and tonumber(t)) or 0)
            end,
            status = function(text) statusLine = text or ""; if updateWindow then updateWindow() end end,
        })
        if menuBox then RL.wpt.attach(menuBox, "crew") end
        log("waypoint box loaded (F10 point key " .. (xhairKey() ~= "" and xhairKey() or "none") .. ")")
    end

    ------------------------------------------------------------
    -- Strip map: Common\StripMap\StripMap.lua (one window for all aircraft;
    -- flags, kneeboard folder and texts come from the current profile)
    ------------------------------------------------------------
    local function loadStripMap()
        local path = COMMON_DIR .. [[StripMap\StripMap.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("strip map: " .. path .. " not found - strip map off")
            stripMap = false
            return
        end
        local make = dofile(path)
        stripMap = make({
            lfs = lfs, log = log, now = now, config = config, saveConfig = saveConfig,
            modelTime = modelTime,                        -- v1.24: the elapsed-time clock
            writedir = WD, baseDir = COMMON_DIR, DialogLoader = DialogLoader,
            modRoot = BASE_DIR, rootRel = RL.rootRel,     -- v1.23: bundled Python, messages
            waypoint = function() return RL.wpt or nil end,  -- v1.24: the waypoint box in the strip map window
            selectRouteWaypoint = function(idx) return RL.selectRouteWaypoint(idx) end,   -- v1.27: Prev / Next Leg
            inMission = function() return inMission == true end,   -- v1.28: the clock window shows in a mission only
            Skin = Skin, dxgui = dxgui, addClick = addClick, setFlag = setFlag, ownPos = ownPos,
            profile = function() return prof and prof.stripMap or {} end,
            getMissionDate = function()  -- year, month of the mission (magnetic variation)
                local ok, m = pcall(DCS.getCurrentMission)
                local d = ok and type(m) == "table" and m.mission and m.mission.date
                if type(d) == "table" then return tonumber(d.Year), tonumber(d.Month) end
            end,
            getTheatre = getTheatre,     -- fallback if the route came without the map name
            -- v1.20: strip maps for any aircraft
            mode = function()            -- "mission": route from the mission file; "crew": from the crew script
                if not inMission then return "crew" end
                if otherAircraft() then return "mission" end
                local st = unitProf and PS[unitProf]
                if st and (st.loadState == "skipped" or (st.loadState == "done" and st.crewN ~= 1 and st.crewN ~= 2)) then
                    return "mission"
                end
                return "crew"
            end,
            aircraft = function() return unitType, unitProf ~= nil end,   -- unit type (keys, kneeboard), has a profile
            sharedValue = function(k) return store and store[k] end,     -- top level of DCSCrewConfig.lua only
            getMission = function()
                local ok, m = pcall(DCS.getCurrentMission)
                return ok and type(m) == "table" and m or nil
            end,
            inServer = function(code)                      -- only where we may (SP / our own server)
                if canLoadHere() then return inServer(code) end
                return nil
            end,
            checkHotkey = checkHotkey,
            -- v1.23: takenKeys / keysChanged (the panel's Apply) gone: the keys come from the Special page
            lockKeyboard = lockKeyboardInput, unlockKeyboard = unlockKeyboardInput,
            -- v1.21 (hook_dev): vectors / divert engine and the ATC contact (nil when off)
            vectors = function() return ATC.vectors or nil end,
            atcContact = function() return ATC.contact and ATC.contact.contact() or nil end,
        })
        log("strip map loaded (hotkey " .. tostring(stripMap and stripMap.mapKey and stripMap.mapKey() or config.stripMapHotkey) .. ")")
        if window then applyHotkeys() end   -- v1.20: the leg keys (the window was made first)
    end

    ------------------------------------------------------------
    -- Profile instances: the aircraft modules, loaded when the profile is first used
    ------------------------------------------------------------
    local function coreFor(P)
        local tag = "[" .. P.key .. "] "
        local view = makeView(function() return P end)
        local C = {
            P = P, lfs = lfs, log = log, now = now, modelTime = modelTime, config = view,
            mlog = function(msg) log(tag .. tostring(msg)) end,
            saveConfig = saveConfig, writedir = WD, dir = P.dir, commonDir = COMMON_DIR,
            inServer = inServer, getFlag = getFlag, setFlag = setFlag, outText = outText,
            enqueue = function(name, keep) enqueue(name, P, keep) end,
            enqueueList = function(names, keep) enqueueList(names, P, keep) end,   -- v1.03: one line, several clips; v1.51: keep (s)
            play = function(name, gap) return play(name, gap, P) end,
            stopSound = stopSound,
            findSound = function(name) return findSound(P, name) end,
            soundExists = function(name) return findSound(P, name) ~= nil end,
            getDevice = getDevice, cockpitArg = cockpitArg, ownAltFt = ownAltFt, getTheatre = getTheatre,
            installDir = function() return lfs.currentdir and lfs.currentdir() or nil end,
            Export = function() return Export and RL.exportView or nil end,   -- v1.23: Born-gated writes
            inMission = function() return inMission end,
            inAircraft = function() return inAircraft(P) end,
            isCurrent = function() return prof == P end,
            isHidden = function() return isHidden end,
            updateWindow = function() if updateWindow then updateWindow() end end,
            setStatus = function(s) statusLine = s or "" end,
            radioOpen = function(which) if prof == P then radioOpen(which) end end,
            peekConfig = function(key) return peekConfig(P, key) end,
            -- v1.21: the player's ATC contact (Common\ATC\ATCContact.lua): nil or { id, kind, field, time, seq, callsign }
            atcContact = function() return ATC.contact and ATC.contact.contact() or nil end,
            atcClear = function(why) if ATC.contact then ATC.contact.clear(why or "cancel") end end,
            down = function() return CL.down() end,   -- v1.29: crew stood down on an MP client (no radio read-back)
        }
        return C
    end

    local function loadRefAlt(P, st, C)
        local path = COMMON_DIR .. [[Altitude\RefAlt.lua]]
        if lfs.attributes(path, "mode") ~= "file" then
            log("RefAlt: " .. path .. " not found - altitude callouts off")
            st.refAlt = false
            return
        end
        local make = dofile(path)
        local F = P.flags
        st.refAlt = make({
            log = C.mlog, config = C.config, saveConfig = saveConfig,
            now = modelTime,
            argument = cockpitArg, trueAltFt = ownAltFt,
            altArgs = P.altimeterArgs, crew = P.crew,     -- v1.06
            bombRun = function() return F.BOMBRUN and (tonumber(getFlag(F.BOMBRUN)) or 0) > 0 or false end,
            voice = function(file)
                if findSound(P, file) then enqueue(file, P)
                else C.mlog("RefAlt: " .. file .. " not in the Sounds folder - text only") end
            end,
            outText = function(msg, sec) outText(msg, sec or 5) end,
        })
        log("reference altitude loaded" .. (st.refAlt.ref and (" (reference " .. st.refAlt.ref .. " ft)") or ""))
    end

    local function ensureInstance(P)
        local st = PS[P]
        if not st or st.inst ~= nil then return end
        st.core = st.core or coreFor(P)
        local ok, I = pcall(P.create, st.core)
        if ok and type(I) == "table" then
            st.inst = I
            if I.load then
                local okL, errL = pcall(I.load)
                if not okL then log(P.key .. " modules load error: " .. tostring(errL)) end
            end
        else
            st.inst = false
            log(P.key .. " profile error: " .. tostring(I))
        end
        if st.refAlt == nil then
            local okR, errR = pcall(loadRefAlt, P, st, st.core)
            if not okR then st.refAlt = false; log("RefAlt load error: " .. tostring(errR)) end
        end
    end

    function switchProfile(P)
        if P == prof then return end
        local old = prof
        log("profile: " .. (old and old.key or "none") .. " -> " .. P.key)
        local ost = old and PS[old]
        if ost and inMission then
            if ost.inst and ost.inst.missionStop then pcall(ost.inst.missionStop) end
            if ost.refAlt then pcall(ost.refAlt.missionStop) end
        end
        if not isHidden then hide() end
        prof = P
        ensureInstance(P)
        local st = PS[P]
        if inMission then
            if st.inst and st.inst.missionStart then pcall(st.inst.missionStart) end
            if st.refAlt then pcall(st.refAlt.missionStart) end
        end
        resetMenu()
        menu.keys = false
        statusLine = ""
        if stripMap then pcall(stripMap.missionStart) end
        retitle()
        if window then applyHotkeys(); fillHotkeyBoxes() end   -- v1.10: menu keys per aircraft
        scanSounds()
    end

    ------------------------------------------------------------
    -- Old MosquitoCrew / HueyCrew hooks
    ------------------------------------------------------------
    for _, P in ipairs(PROFILES) do
        local st = PS[P]
        if P.oldHook and lfs.attributes(WD .. [[Scripts\Hooks\]] .. P.oldHook, "mode") == "file" then
            st.oldHookFile = true
            log("WARNING: old " .. P.oldName .. " hook found (Scripts\\Hooks\\" .. P.oldHook ..
                ") - delete it, DCSCrew replaces it (also delete Scripts\\" .. P.oldName .. "\\)")
        end
        -- voice line requests from other hook code (MosquitoAuto "Bomb panel set up complete")
        if P.voiceGlobal then
            st.voiceFn = function(name)
                name = tostring(name or "")
                if not name:match("%.%w+$") then name = name .. ".ogg" end
                log("voice line requested: " .. name)
                enqueue(name, P)
            end
        end
    end
    -- v1.23: an old Scripts\DCSCrew\ folder next to Mods\Services\DCSCrew\ (not loaded)
    if RL.oldRoot then
        RL.warnLine = "Old Scripts\\DCSCrew folder found - delete it (DCSCrew is now in Mods\\Services\\DCSCrew)"
        log("WARNING: old folder " .. RL.oldRoot .. " found - delete it; DCSCrew now runs from " .. BASE_DIR ..
            " (the old folder's files are not loaded)")
    end
    local function warnOldHooks()
        if RL.oldRoot and not RL.oldRootWarned then
            RL.oldRootWarned = true
            outText("DCSCrew: old Scripts\\DCSCrew folder found - delete it, DCSCrew is now in Mods\\Services\\DCSCrew", 15)
        end
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            if st.oldHookFile and not st.oldWarned then
                st.oldWarned = true
                outText("old " .. P.oldName .. " hook found - delete it, DCSCrew replaces it", 15)
            end
        end
    end

    ------------------------------------------------------------
    -- DCS callbacks
    ------------------------------------------------------------
    local lastTypePoll, lastFlagPoll, lastMenuAsk = -1e9, -1e9, -1e9
    local handler = {}
    local oldLogged = {}

    -- v1.23: hooks for Common\Client\Client.lua (a multiplayer client)
    RL.inMission = function() return inMission end
    RL.setStatus = function(msg) statusLine = msg or "" end
    RL.clientDown = function(msg)              -- export off: every crew stands down, strip map from the mission
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            st.loadState, st.navStatus, st.crewN, st.lastTextSeq = "skipped", msg, nil, 0
        end
        resetMenu()
        statusLine = "Crew " .. tostring(msg)
        if stripMap and stripMap.slotChange then pcall(stripMap.slotChange) end
        if updateWindow and not isHidden then pcall(updateWindow) end
    end
    -- v1.24: a crew command while the crew is stood down on a client: answer, do nothing.
    -- Returns true when stood down (the caller stops). The strip map isn't a crew command.
    RL.downReply = function(what)
        if not CL.down() then return false end
        statusLine = CL.DOWN_REPLY or "Crew stood down on this server"
        log("crew command (" .. tostring(what) .. ") not run: crew stood down on this server")
        if CL.showText then pcall(CL.showText, "DCSCrew: " .. statusLine, 5) end
        if updateWindow and not isHidden then pcall(updateWindow) end
        return true
    end
    RL.clientResume = function(why)            -- a fresh world: load the crew script again
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            st.loadState, st.navStatus, st.crewN, st.lastTextSeq = "idle", "not loaded yet", nil, 0
        end
        resetMenu()
        statusLine = ""
        lastMenuAsk = -1e9
        if updateWindow and not isHidden then pcall(updateWindow) end
    end

    function handler.onSimulationFrame()
        if RL.dead then return end
        if not configLoaded then
            loadConfig()
            scanSounds()
        end
        if window == nil then
            local ok, err = pcall(createWindow)
            if not ok then
                log("could not create window: " .. tostring(err))
                window = false
            end
        end
        if ATC.contact == nil then
            local okA, errA = pcall(loadATC)
            if not okA then ATC.contact, ATC.vectors = false, false; log("ATC load error: " .. tostring(errA)) end
        end
        if RL.wpt == nil then                   -- v1.24: before the strip map (its window takes a box)
            local okW, errW = pcall(RL.loadWpt)
            if not okW then RL.wpt = false; log("waypoint load error: " .. tostring(errW)) end
        end
        if stripMap == nil then
            local okS, errS = pcall(loadStripMap)
            if not okS then stripMap = false; log("strip map load error: " .. tostring(errS)) end
        end
        if CL.frame then                        -- v1.23: a client's world (timers, stand-down, slot change)
            local okC, errC = pcall(CL.frame)
            if not okC then log("client error: " .. tostring(errC)) end
        end
        if RL.special == nil then RL.loadSpecial() end    -- v1.23: DCS Options > Special > DCSCrew
        if inMission and WH.headLog then pcall(WH.headLog) end   -- v1.42: head tracking probe (log only)
        if WH.head and WH.headFrame then                          -- v1.43: head select
            local okH, errH = pcall(WH.headFrame)
            if not okH then log("head select error: " .. tostring(errH)); WH.head = nil end
        end
        local t = now()
        if RL.special and t - RL.specialAt >= 2 then
            RL.specialAt = t
            RL.syncSpecial()
        end
        if t - lastTypePoll >= TYPE_POLL_S then      -- v1.20: before the instance, so another aircraft loads none
            lastTypePoll = t
            local ok, err = pcall(checkAircraft)
            if not ok then log("aircraft check error: " .. tostring(err)) end
        end
        if prof and not otherAircraft() then ensureInstance(prof) end
        if not prof then return end
        local st = S()
        local I = st.inst
        local active = inAircraft(prof)
        local old = oldRunning(prof)
        if old and not oldLogged[prof] then
            oldLogged[prof] = true
            log("the old " .. tostring(prof.oldName or prof.key) .. " hook is running - the " .. prof.label .. " is left to it (no DCSCrew window or crew script for it)")
            if not isHidden then hide() end
        end
        if inMission and active and not old and st.loadState == "idle" then
            local ok, err = pcall(tryLoadNavigator)
            if not ok then st.loadState = "skipped"; log(prof.loadErrorLabel .. " load error: " .. tostring(err)) end
        end
        if inMission and t - lastFlagPoll >= FLAG_POLL_S then
            lastFlagPoll = t
            pcall(warnOldHooks)
            if not old and not otherAircraft() then    -- v1.20: another aircraft: strip map only
                local ok, err = pcall(pollSoundFlag)
                if not ok then log("sound flag error: " .. tostring(err)) end
                ok, err = pcall(checkLoadResult)
                if not ok then st.loadState = "done"; log("load check error: " .. tostring(err)) end
                -- no menu yet (e.g. the crew script started before the mod): ask for it
                if not menu.received and t - lastMenuAsk >= 3 then
                    lastMenuAsk = t
                    pcall(setFlag, prof.flags.MENU_RESEND, 1)
                end
            end
            if not isHidden then updateWindow() end
        end
        if I and I.everyFrame and not old then
            local okE, errE = pcall(I.everyFrame)
            if not okE then log(prof.key .. " error: " .. tostring(errE)) end
        end
        if ATC.contact then pcall(ATC.contact.frame, inMission) end        -- v1.21
        if ATC.vectors and ATC.vectors.frame then pcall(ATC.vectors.frame) end
        if RL.vecToCrew then pcall(RL.vecToCrew) end                          -- minor fix 9
        local ok, err = pcall(serviceQueue)
        if not ok then log("voice queue error: " .. tostring(err)) end
        if stripMap then
            ok, err = pcall(stripMap.frame)
            if not ok then log("strip map error: " .. tostring(err)) end
        end
        if inMission and I and not old and not otherAircraft() then
            if I.frame then I.frame(t, active) end
        elseif inMission and I and I.leave then
            I.leave()                    -- other aircraft: modules off, no cockpit reads
        end
        local refAlt = st.refAlt
        if refAlt and inMission and active and not old then
            local okRA, errRA = pcall(refAlt.frame)
            if not okRA then log("RefAlt error: " .. tostring(errRA)) end
        end
    end

    -- v1.36: restart a dead StripMap helper while os.execute may still work (before the mission runs)
    function handler.onMissionLoadBegin()
        if stripMap and stripMap.ensureHelper then pcall(stripMap.ensureHelper, "mission load")
        elseif stripMap == nil then                 -- not loaded yet (no frame since DCS start)
            local okH, errH = pcall(function()
                local HS = dofile(COMMON_DIR .. [[StripMap\HelperStart.lua]])
                log("strip map: helper at mission load (strip map not loaded yet): " .. tostring(HS.start(
                    { lfs = lfs, log = log, writedir = WD, modRoot = BASE_DIR, why = "mission load" })))
            end)
            if not okH then log("strip map: helper start error at mission load: " .. tostring(errH)) end
        end
    end

    function handler.onMissionLoadEnd()
        inMission = true
        bridgeCount, statusLine = 0, ""
        textCount = 0
        resetMenu()
        warnedDostring = false
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            st.lastTextSeq = 0
            st.loadState, st.navStatus = "idle", "not loaded yet"
            st.oldWarned = false
            if st.inst and st.inst.missionStart then pcall(st.inst.missionStart) end
            if st.refAlt then pcall(st.refAlt.missionStart) end
        end
        if stripMap then pcall(stripMap.missionStart) end
        if ATC.contact then pcall(ATC.contact.reset, "mission load") end      -- v1.21
        if CL.missionLoad then pcall(CL.missionLoad) end                       -- v1.23
        RL.sandboxLogged = nil                                                 -- v1.30: one sandbox-first line per mission
        RL.crewEnvM, RL.crewEnvNoted = nil, nil                               -- Middle Way r1: Crew runs in, read per mission
        RL.oldRootWarned = false                                              -- v1.23: once per mission
        RL.specialAt = -1e9                                                   -- v1.23: read the Special page now
        WH.headN, WH.headNoted = 0, nil                                       -- v1.42: head log, per mission
        if RL.special and RL.special.missionStart then pcall(RL.special.missionStart) end   -- v1.40: page = default
        log("mission loaded")
    end

    function handler.onSimulationStop()
        inMission = false
        unitType, unitProf, RL.playerUnit, RL.crewOffType = nil, nil, nil, nil
        stopSound()
        if window then hide() end
        if stripMap then pcall(stripMap.missionStop) end
        if RL.wpt then pcall(RL.wpt.reset) end                                -- v1.24
        if ATC.contact then pcall(ATC.contact.reset, "mission stop") end      -- v1.21
        if ATC.vectors and ATC.vectors.reset then pcall(ATC.vectors.reset) end
        RL.vecSent = nil                                                      -- minor fix 9: new mission env
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            if st.inst and st.inst.missionStop then pcall(st.inst.missionStop) end
            if st.refAlt then pcall(st.refAlt.missionStop) end
        end
        unlockKeyboardInput()
        if CL.stop then pcall(CL.stop, "mission stop") end                     -- v1.23
        RL.sandboxLogged = nil                                                 -- v1.30
        RL.crewEnvM, RL.crewEnvNoted = nil, nil                               -- Middle Way r1
        log("simulation stopped")
    end

    -- v1.21: radio messages (player calls and ATC replies; Toni's probe, 1 Dec: onRadioMessage(text,
    -- duration, ...) in the hook state) and the landing event -> the ATC contact
    function handler.onRadioMessage(text)
        if CL.radioMessage then pcall(CL.radioMessage) end   -- v1.23: logs once that it fires on a client
        if ATC.contact and inMission then ATC.contact.message(text) end
    end
    -- v1.23: a slot change on a multiplayer client starts a fresh crew world (Common\Client)
    function handler.onPlayerChangeSlot(id)
        if CL.slotChange and inMission then
            local ok, err = pcall(CL.slotChange, id)
            if not ok then log("client slot change error: " .. tostring(err)) end
        end
    end
    function handler.onGameEvent(ev, ...)
        if ATC.contact and inMission then ATC.contact.gameEvent(ev, ...) end
    end

    ------------------------------------------------------------
    -- v1.02: start / stop / handoff (the loader calls these; see the header)
    ------------------------------------------------------------
    local core = { handler = handler, version = VERSION }
    function core.profileKeys()
        local t = {}
        for _, P in ipairs(PROFILES) do t[P.key] = true end
        return t
    end
    function core.outText(msg, sec) return outText(msg, sec) end
    function core.getConfig(key) if configLoaded then return config[key] end return nil end
    function core.inMission() return inMission end
    -- v1.23 (tests): the client support table and the Born-gated cockpit access the modules get
    function core.client() return CL end
    function core.cockpit() return getDevice, RL.exportView end
    -- v1.24 (tests): the crew menu as received, and a press of one of its items by id
    function core.menu() return menu, function(id) setFlag(prof.flags.MENU_CMD, id) end end

    function core.handoff()
        local h = { inMission = inMission, profiles = {},
                    clientForced = CL.forced and CL.forced() or nil,    -- v1.25: client mode goes on after a reload
                    clientSandbox = CL.sandbox and CL.sandbox() or nil,   -- v1.30: and stays sandbox-first
                    crewEnv = RL.crewEnvM }                                -- Middle Way r1: this mission's Crew runs in
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            h.profiles[P.key] = { lastTextSeq = st.lastTextSeq, loadState = st.loadState, navStatus = st.navStatus,
                                  loadSentAt = st.loadSentAt }
            -- v1.23: a client's world goes with the old core - the new one loads the crew script again
            if CL.on() then h.profiles[P.key].loadState, h.profiles[P.key].lastTextSeq = "idle", 0 end
        end
        return h
    end

    function core.start(handoff, reloaded)
        if type(handoff) == "table" then
            inMission = handoff.inMission and true or false
            for _, P in ipairs(PROFILES) do
                local h, st = handoff.profiles and handoff.profiles[P.key], PS[P]
                if h then
                    st.lastTextSeq = h.lastTextSeq or 0
                    -- a crew script already in the mission isn't loaded twice
                    if inMission and h.loadState and h.loadState ~= "idle" then
                        st.loadState, st.navStatus, st.loadSentAt = h.loadState, h.navStatus, h.loadSentAt or 0
                    end
                end
            end
        end
        if type(handoff) == "table" and handoff.inMission and handoff.clientForced and CL.force then
            CL.force(handoff.clientForced, handoff.clientSandbox)   -- v1.25: no new try of the 'mission' state
        end
        if type(handoff) == "table" and handoff.inMission and handoff.crewEnv then RL.crewEnvM = handoff.crewEnv end
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            if P.voiceGlobal and st.voiceFn then _G[P.voiceGlobal] = st.voiceFn end
        end
        -- v1.25: client mode (an MP client or a protected mission) for MosquitoAuto
        RL.clientMode = function() return CL.on() end
        _G.DCSCREW_CLIENT_MODE = RL.clientMode
        -- v1.23: the stand-alone MagVar hooks send their "server" code here first; on a client
        -- it runs in the client's world (handled = true), else they use net.dostring_in as before
        RL.serverRoute = function(code)
            if CL.on() then return true, CL.run(code) end
            return false
        end
        _G.DCSCREW_CLIENT_SERVER = RL.serverRoute
        log(reloaded and ("DCSCrew v" .. VERSION .. " reloaded") or ("DCSCrew hook v" .. VERSION .. " loaded"))
        -- v1.24: start the StripMap helper at DCS start-up (before any server join: on a client
        -- the hook can't start programs); not again after a reload
        if not reloaded and type(handoff) ~= "table" then
            local okH, HS = pcall(dofile, COMMON_DIR .. [[StripMap\HelperStart.lua]])
            if okH and type(HS) == "table" and HS.start then
                local okS, errS = pcall(HS.start, { lfs = lfs, log = log, writedir = WD, modRoot = BASE_DIR })
                if not okS then log("strip map: helper start error: " .. tostring(errS)) end
            else
                log("strip map: HelperStart.lua not loaded: " .. tostring(HS))
            end
        end
        if #PROFILES == 0 then log("no aircraft profiles found in " .. AIRCRAFT_DIR) end
        for _, P in ipairs(PROFILES) do
            log(P.key .. " profile: " .. P.crew .. " v" .. tostring(P.missionVersion))
            -- stand-alone hooks of a profile (Mosquito: MosquitoAuto; UH-1H: magnetic variation)
            if P.standalone then
                local st = PS[P]
                st.core = st.core or coreFor(P)
                local okS, errS
                if H.runStandalone then okS, errS = H.runStandalone(P.key, P.standalone, st.core, st.oldHookFile)
                else okS, errS = pcall(P.standalone, st.core, st.oldHookFile) end
                if not okS then log(P.key .. " stand-alone hooks error: " .. tostring(errS)) end
            end
        end
    end

    -- everything this core put on screen or into DCS goes away; the loader then
    -- starts the new core. Errors are logged, never raised.
    function core.stop()
        local function try(what, fn, ...)
            local ok, err = pcall(fn, ...)
            if not ok then log("reload: " .. what .. ": " .. tostring(err)) end
        end
        try("sounds", stopSound)
        for _, P in ipairs(PROFILES) do
            local st = PS[P]
            if st.inst and st.inst.missionStop then try(P.key .. " missionStop", st.inst.missionStop) end
            if st.inst and st.inst.unload then try(P.key .. " unload", st.inst.unload) end
            if st.refAlt and st.refAlt.missionStop then try("RefAlt missionStop", st.refAlt.missionStop) end
            if P.voiceGlobal and st.voiceFn and rawget(_G, P.voiceGlobal) == st.voiceFn then _G[P.voiceGlobal] = nil end
        end
        if stripMap then
            if stripMap.destroy then try("strip map", stripMap.destroy) else try("strip map", stripMap.missionStop) end
        end
        if RL.wpt then try("waypoint", RL.wpt.destroy or RL.wpt.reset) end          -- v1.24
        if window then
            try("keyboard", unlockKeyboardInput)
            for key, fn in pairs(RL.hotkeyFns) do
                if window.removeHotKeyCallback then try("hotkey " .. key, window.removeHotKeyCallback, window, key, fn) end
            end
            try("window hide", hide)
            try("window close", window.setVisible, window, false)
            if window.kill then try("window kill", window.kill, window) end
        end
        RL.hotkeyFns, hotkeyAction = {}, {}
        if rawget(_G, "DCSCREW_CLIENT_SERVER") == RL.serverRoute then _G.DCSCREW_CLIENT_SERVER = nil end   -- v1.23
        if rawget(_G, "DCSCREW_CLIENT_MODE") == RL.clientMode then _G.DCSCREW_CLIENT_MODE = nil end       -- v1.25
        if CL.stop then try("client", CL.stop, "reload") end
        RL.dead = true
        window = false
        log("old core stopped")
    end

    return core
end
