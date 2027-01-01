----------------------------------------------------------------
-- StripMap.lua  (DCSCrew v1.02, from MosquitoCrew v0.31) - strip-map window
-- v1.20: strip maps for ANY aircraft. With no DCSCrew profile for the aircraft, or its crew
--   script not running (someone else's server, load failed / no answer), ctx.mode() is
--   "mission": the route is read hook-side from the mission (MissionRoute.lua: the player's
--   group, route.points), lazily when the window opens, on Rebuild, and again after a slot
--   change. Divert is hidden (no auto diversion maps), Follow only shows when own-position
--   export is allowed; kneeboard folder = the unit type, crew name "Strip map", default speed
--   90 kt (helicopter) / 240 kt. A route from a running crew script always wins.
--   Prev/Next leg hotkeys (M.keys: stripMapKeyPrev / stripMapKeyNext, or the aircraft's own
--   pair in stripMapKeysByAircraft[<unit type>]); a key with the window hidden opens it.
--   Options button: StripMapOptions.lua (keys, scope, map tiles, picture method); the
--   chosen tile file per map (stripMapMbtilesForced[<theatre>]) goes to stripmap.py as
--   --mbtiles-force, which also writes maps_index.txt (--maps-index) for the chooser.
--   The bottom row is packed from the left with the buttons that apply (M.layoutRow).
-- v1.28: the elapsed-time clock is its own window (StripMap\ClockWindow.dlg, 424 x 186), draggable on its
--   own, position in stripMapClockPosition (kept on the screen; default just below the strip map, else
--   beside it). Its own show / hide only (stripMapClockShow: Show/Hide Stopwatch in row 2, its Hide button,
--   the Special page), independent of the strip map window; shown in a mission only, hidden at mission
--   stop (the setting stays), shown again at the next mission. The strip map window is 424 x 758:
--   row 2 = Divert, Show/Hide Stopwatch, Request / Cancel vectors; row 3 = the status label (full width).
-- v1.29: an arrow on the clock face (lower right, ClockArrow) hides / shows the text panel (title, Hide,
--   readout, state, hint); collapsed, the window is 164 x 186 (just the face). stripMapClockPanel (default
--   true) is saved; the left edge stays, kept on the screen. The text boxes have a 30 % background.
-- v1.21: two button rows (window 424x678). Row 2: Divert, Request / Cancel vectors and a label.
--   In any aircraft both use the vectors engine (Common\ATC\ATCVectors.lua, ctx.vectors()):
--   the picture is replaced by the nearest airfields / FARPs / ships (DestBox, 12 a page);
--   Divert picks one and draws the strip map from PPOS to it (E.divertText -> M.onDivert);
--   Request vectors picks one, then the runway, and asks E.request (needs an ATC contact -
--   the engine says so). The map comes back after the pick and when the vectors end.
--   Single player / own server only: otherwise the buttons are hidden and the label says why.
--   Crew aircraft keep their Divert (ask the crew script). Map on/off key per aircraft
--   (M.mapKey, see StripMapOptions.lua), kept in step with the crew Settings key box.
-- v1.18: the auto-map toggle's log line says "(Options)", the crew window panel's new name.
-- v1.12: automatic diversion map on a new nav target (config stripMapAuto,
--   Settings button). The route text may carry "m,<id>,<x>,<z>" (the active target; without it the
--   "a,<idx>" waypoint is used). A target with a new id or moved > 100 m asks the crew script for a
--   diversion map (divert flag = 2, "automatic"), as the Divert button does (flag = 1): at most one
--   request per 5 s, none while the route says "v,1" (already drawn for this target), the first
--   target of a mission is only remembered (v1.48: only when it is a route waypoint, WP...). The window is not opened; an open one updates in place.
-- DCSCrew v1.02: M.destroy() closes the window for good ("Reload DCSCrew").
-- DCSCrew v1.01: no "helper_alive.txt" yet (StripMap helper never started) no longer
--   stops the build with a tonumber error and leaves it stuck at "waits for the
--   running build"; it goes on to start Python / ask for the helper as before.
-- DCSCrew v1.00: one strip map for all aircraft. The kneeboard folder, default
--   speed, route-resend and divert flags and the crew name in the texts come
--   from the current aircraft profile (ctx.profile()). Work folder
--   Saved Games\DCS\DCSCrew\StripMap; maps from DCSCrew\Maps, then the old
--   MosquitoCrew\Maps and HueyCrew\Maps folders if they exist.
-- v0.31: an old StripMap helper (before 0.31, no version in its heartbeat)
--   can't draw the diversion map: the window says so and waits; a new
--   helper replaces the old one and builds the waiting request.
-- v0.30: diversion map. The Navigator (v3.14) sends text key "divert" (your
--   position as "FIX hh:mm" and the active target); we build one extra map
--   (divert.csv, stripmap.py --kind divert) shown after the last leg. Divert
--   button = flag 7716, the Navigator answers with "divert". Follow shows
--   the diversion map while the Navigator still steers to that target
--   (route line "v,1"). One build at a time; a second one waits its turn.
--
-- Loaded by DCSCrew_hook.lua (dofile, returns a constructor).
-- 1. The Navigator (v2.9+) sends your group's route as text key "route".
-- 2. We write it to Saved Games\DCS\DCSCrew\StripMap\route.csv
--    (waypoint_export.csv columns + Name, Speed_kts, Alt_m).
-- 3. We start stripmap.py with Python (pyw, no console) in the background.
--    It draws one track-up map per leg and writes status.txt last.
-- 4. We read status.txt once a second and show the leg you are flying in
--    the map window (hotkey Ctrl+Shift+v by default). Prev/Next page
--    through the legs; Follow goes back to the leg you are flying.
--
-- DCS has no documented call for "show this picture file in a window", so
-- four known skin methods are tried (config stripMapPicMethod, 0 = first
-- one that doesn't raise an error). The Method button cycles through them
-- and saves the one you pick; the log says which one is used.
----------------------------------------------------------------
return function(ctx)
    local lfs, log, now = ctx.lfs, ctx.log, ctx.now
    local M = {}

    local MAP_W, MAP_H   = 424, 758            -- must match StripMapWindow.dlg (v1.28: no clock strip, 3 button rows)
    local CLOCK_W, CLOCK_H = 424, 186          -- v1.28: must match ClockWindow.dlg
    local CLOCK_SMALL_W = 164                  -- v1.29: text panel hidden: just the face (make_stripmap_dlg.py CLOCK_SMALL_W)
    local CLOCK_PANEL = { "ClockTitle", "ClockHide", "ClockRead", "ClockState", "ClockHint" }   -- v1.29: the text panel
    local DLG_PATH       = ctx.baseDir .. [[StripMap\StripMapWindow.dlg]]
    local CLOCK_DLG      = ctx.baseDir .. [[StripMap\ClockWindow.dlg]]   -- v1.28
    local SCRIPT_PATH    = ctx.baseDir .. [[StripMap\stripmap.py]]
    local TEST_PICTURE   = ctx.baseDir .. [[StripMap\test_pattern.png]]
    local WORK_DIR       = ctx.writedir .. [[DCSCrew\StripMap\]]
    local CSV_PATH       = WORK_DIR .. "route.csv"
    local STATUS_PATH    = WORK_DIR .. "status.txt"
    local REQUEST_PATH   = WORK_DIR .. "request.txt"
    local HELPER_ALIVE   = WORK_DIR .. "helper_alive.txt"
    local HELPER_PATH    = ctx.baseDir .. [[StripMap\StripMap helper.pyw]]
    local START_TIMEOUT  = 20     -- s without status.txt for our build = Python didn't start
    -- v1.36 (Toni's v1.35 SP log: the helper hung / died, builds waited forever): a stale heartbeat at
    -- build start, mission load and mission stop tries HelperStart.lua again (M.ensureHelper); while
    -- waiting for the helper request.txt is written again every REQUEST_REFRESH_S (a helper started
    -- later skips requests older than 10 min); a helper busy with a build ("busy <id> <s>" in its
    -- heartbeat) is waited for instead of timing out. ASSUMED (not tested in DCS): whether os.execute
    -- starts it at mission load / stop; the log says what it returned.
    local REQUEST_REFRESH_S = 60
    local ENSURE_MIN_S = 30       -- v1.36: HelperStart at most every 30 s at build start
    local BUILD_DELAY    = 1.5    -- s after a route change (several may arrive together)
    local POLL_S         = 1.0
    local FOLLOW_S       = 2.0
    local DIV_CSV        = WORK_DIR .. "divert.csv"
    local AUTO_MIN_S     = 5      -- v1.12: auto diversion maps at most every 5 s
    local AUTO_MOVE_M    = 100    -- a target moved more than this counts as new
    -- per aircraft (DCSCrew v1.00): Mosquito 7728 / 7716 / Kneeboard\MosquitoFBMkVI / 240 kt / "Navigator",
    -- UH-1H 8728 / 8716 / Kneeboard\UH-1H / 90 kt / "Copilot"
    local route = nil             -- { group, wps = { {idx,x,z,lat,lon,alt,spd,name} }, active, key, source }
    local missionWhy = nil        -- v1.20: why there is no mission route (shown in the window)
    -- v1.20: "mission" = route from the mission file (no profile / crew script not running);
    -- a route the crew script sent keeps the crew behaviour
    local function generic()
        if route and route.source ~= "mission" then return false end
        return ctx.mode ~= nil and ctx.mode() == "mission"
    end
    M.generic = generic
    local function aircraftName()
        if ctx.aircraft then return ctx.aircraft() end
        return nil
    end
    local GENERIC_PROFILE = { crew = "Strip map",
        noRouteText = "No route yet - Rebuild reads your group's route from the mission" }
    -- true when the aircraft has a DCSCrew profile (its crew script just isn't running)
    local function hasProfile()
        if not ctx.aircraft then return false end
        local _, has = ctx.aircraft()
        return has == true
    end
    local function P()
        if generic() then
            local own = hasProfile() and ctx.profile and ctx.profile() or {}
            GENERIC_PROFILE.kneeboard = own.kneeboard or aircraftName() or "DCSCrew"
            return GENERIC_PROFILE
        end
        return (ctx.profile and ctx.profile()) or {}
    end
    local function ROUTE_RESEND() return P().routeResend or "7728" end
    local function DIV_FLAG() return P().divFlag or "7716" end
    local function KNEEBOARD_DIR() return ctx.writedir .. [[Kneeboard\]] .. (P().kneeboard or "MosquitoFBMkVI") end
    local function CREW() return P().crew or "Navigator" end

    local build = { id = nil, state = "idle", startedAt = 0, python = nil, tried = {}, message = "" }
    local legs = {}               -- from the last build that worked (kept while a new one runs or fails)
    local buildDueAt = nil
    local view = { leg = 1, follow = true, shownFile = nil, div = false }
    local div, divLeg = nil, nil  -- v0.30: diversion route (2 points) and its built map
    local queued = {}             -- kinds waiting for the running build
    local auto = { last = nil, pending = nil, dueAt = nil, lastAt = -1e9 }   -- v1.12: auto maps
    local win, winDefaultSkin, pic, picBaseSkin, info, mbox
    -- v1.24: clock, waypoint row; v1.28: win = the clock window (false: could not be made), vis = shown now
    local CK = { win = nil, box = nil, clock = nil, wpt = nil, vis = false, inMission = false }
    local extras                                    -- v1.24: (below) waypoint row visibility
    local hidden = true
    local lastPoll, lastFollow = -1e9, -1e9
    local winSkinHidden
    local optBox, opts            -- v1.20: options panel (OptBox) and its module (StripMapOptions.lua)
    local inOptions = false
    local rowW = {}               -- v1.20: button widths from the .dlg (layoutRow)
    local destBox                 -- v1.21: destination / runway list (DestBox) for Divert and Request vectors
    local destView = nil          -- v1.21: nil, or { mode = "divert"|"vectors", step = "dest"|"runway", page, items, dest, note }
    local genDiv = false          -- v1.21: a diversion picked from the list (any aircraft) is the one to follow
    local vec = { was = false, note = nil, nextRow2 = 0 }   -- v1.21: vectors state seen last frame, last message
    local DEST_ROWS, DEST_MAX = 12, 36
    local MAPS_INDEX     = WORK_DIR .. "maps_index.txt"
    M.KEY_DEFAULTS = { prev = "Ctrl+Shift+[", next = "Ctrl+Shift+]", map = "Ctrl+Shift+v" }   -- v1.21: map = show / hide

    ------------------------------------------------------------
    -- helpers
    ------------------------------------------------------------
    local function deepcopy(t)
        if type(t) ~= "table" then return t end
        local c = {}
        for k, v in pairs(t) do c[k] = deepcopy(v) end
        return c
    end

    local function mkdirs()
        for _, d in ipairs({ ctx.writedir .. "DCSCrew", ctx.writedir .. [[DCSCrew\StripMap]],
                             ctx.writedir .. [[DCSCrew\Maps]] }) do
            if lfs.attributes(d, "mode") ~= "directory" then lfs.mkdir(d) end
        end
    end

    local function q(s) return '"' .. tostring(s) .. '"' end

    ------------------------------------------------------------
    -- route from the Navigator
    ------------------------------------------------------------
    local function parseRoute(text)
        local r = { wps = {}, active = 0 }
        for line in (text .. "\n"):gmatch("([^\n]*)\n") do
            local kind, rest = line:match("^(%a),(.*)$")
            if kind == "g" then
                r.group = rest
            elseif kind == "t" then
                r.theatre = rest
            elseif kind == "a" then
                r.active = tonumber(rest) or 0
            elseif kind == "v" then
                r.divActive = rest == "1"
            elseif kind == "f" then
                r.fix = rest
            elseif kind == "s" then                  -- v1.20: "s,mission" = read from the mission file
                r.source = rest
            elseif kind == "c" then
                r.category = rest
            elseif kind == "u" then
                r.unit = rest
            elseif kind == "l" then
                r.late = rest == "1"
            elseif kind == "m" then                  -- v1.12: active target "m,<id>,<x>,<z>"
                local id, x, z = rest:match("^(.-),([%-%d%.]+),([%-%d%.]+)$")
                if id and tonumber(x) and tonumber(z) then r.target = { id = id, x = tonumber(x), z = tonumber(z) } end
            elseif kind == "w" then
                local f = {}
                for v in (rest .. ","):gmatch("([^,]*),") do f[#f + 1] = v end
                local wp = { idx = tonumber(f[1]), x = tonumber(f[2]), z = tonumber(f[3]), lat = tonumber(f[4]),
                             lon = tonumber(f[5]), alt = tonumber(f[6]) or 0, spd = tonumber(f[7]) or 0,
                             name = f[8] or "" }
                if wp.idx and wp.x and wp.z and wp.lat and wp.lon then r.wps[#r.wps + 1] = wp end
            end
        end
        local parts = { r.group or "" }
        for _, wp in ipairs(r.wps) do
            parts[#parts + 1] = string.format("%d,%.0f,%.0f,%.0f,%s", wp.idx, wp.x, wp.z, wp.spd, wp.name)
        end
        r.key = table.concat(parts, ";")
        r.source = r.source or "crew"
        return r
    end

    -- Magnetic variation (deg, east +) at each waypoint, for magnetic tracks on
    -- the maps (v0.9). Same DCS magvar model as MosquitoMagVar.lua, for the
    -- mission's month; per-map estimate (as in the Navigator) if it fails.
    local MAGVAR_FALLBACK = {
        Normandy = -10, TheChannel = -10, Caucasus = 6, Nevada = 12,
        PersianGulf = 2, Syria = 5, MarianaIslands = 2, MarianaIslandsWWII = 2, Falklands = 12,
        SinaiMap = 4.8, Sinai = 4.8, Kola = 15, Afghanistan = 3, Iraq = 4.4, GermanyCW = 0.1,
    }
    local magModule, magInitFor
    local function magVarAt(lat, lon)
        if magModule == nil then
            local ok, m = pcall(require, "magvar")
            magModule = (ok and type(m) == "table" and m.init and m.get_mag_decl) and m or false
            if not magModule then log("strip map: magvar module not available - per-map variation used") end
        end
        if magModule then
            local y, mo = ctx.getMissionDate and ctx.getMissionDate()
            y, mo = y or 2000, mo or 6
            local key = y * 100 + mo
            if magInitFor ~= key then
                if pcall(magModule.init, mo, y) then magInitFor = key end
            end
            local ok, rad = pcall(magModule.get_mag_decl, lat, lon)
            if ok and type(rad) == "number" then return math.deg(rad), "DCS" end
        end
        return MAGVAR_FALLBACK[M.theatre()] or 0, "map estimate"
    end
    M.magVarAt = magVarAt
    M.parseRoute = parseRoute

    ------------------------------------------------------------
    -- v1.20: the route from the mission (any aircraft)
    ------------------------------------------------------------
    local modules = {}
    local function loadModule(name)
        if modules[name] ~= nil then return modules[name] or nil end
        local path = ctx.baseDir .. [[StripMap\]] .. name
        if lfs.attributes(path, "mode") ~= "file" then
            log("strip map: " .. path .. " not found")
            modules[name] = false; return nil
        end
        local ok, m = pcall(dofile, path)
        if not ok then log("strip map: " .. name .. " load error: " .. tostring(m)); m = false end
        modules[name] = m or false
        return m or nil
    end

    -- read the player's route from the mission; true if there is one now
    function M.loadMissionRoute(reason)
        local R = loadModule("MissionRoute.lua")
        if not R then missionWhy = "MissionRoute.lua missing - reinstall DCSCrew"; return false end
        local env = ctx.env or _G
        local who = R.whoAmI(env)
        local mis = ctx.getMission and ctx.getMission()
        if mis == nil and env.DCS and env.DCS.getCurrentMission then
            local ok, m = pcall(env.DCS.getCurrentMission); mis = ok and m or nil
        end
        local text, why, info = R.routeText(mis, who, R.converter(env, ctx.inServer, log),
            function(mis)   -- v1.38: dynamic slot - the aircraft's route, else (d) the F10 route tool's saved route
                local g, why = R.exportGroup(env, who.groupName)
                if g then return g end
                local g2, why2 = R.presetGroup(env, mis and mis.theatre, { who.groupName, who.unitName },
                    (function() local okT, t = pcall(function() return env.DCS.getPlayerUnitType() end)
                        return okT and t or nil end)())
                if g2 then return g2 end
                return nil, tostring(why) .. "; " .. tostring(why2)
            end)
        if not text then
            missionWhy = why
            log("strip map: no route from the mission (" .. tostring(reason) .. "): " .. tostring(why) ..
                " [player " .. tostring(who.how or "not found") .. "]")
            return false
        end
        missionWhy = nil
        local src = info and info.source
        log("strip map: route read from " .. ((src == "aircraft") and "the aircraft (Export.LoGetRoute, dynamic slot)"
            or (src == "preset") and ("the F10 route tool's saved route \"" .. tostring(info.group.fromPreset) ..
                "\" (Config\\RouteToolPresets, dynamic slot, " .. tostring(info.group.presetWhy) .. ", " ..
                tostring(info.group.presetCount) .. " saved)")
            or "the mission") .. " (" .. tostring(reason) .. ", player via " .. tostring(who.how) .. ")")
        M.onRoute(text)
        return route ~= nil and #route.wps >= 2
    end

    -- the default leg speed (kt) for legs without a planned speed
    -- (an aircraft without a profile: a top-level stripMapSpeed in DCSCrewConfig.lua, else
    -- 90 kt for a helicopter, 240 kt for anything else)
    function M.defaultSpeed()
        if generic() and not hasProfile() then
            local s = ctx.sharedValue and tonumber(ctx.sharedValue("stripMapSpeed"))
            if s then return s end
            return (route and route.category == "helicopter") and 90 or 240
        end
        local own = (ctx.profile and ctx.profile()) or {}
        return tonumber(ctx.config.stripMapSpeed) or own.speed or 240
    end

    ------------------------------------------------------------
    -- v1.20: Prev/Next leg keys (shared, or this aircraft's own pair)
    ------------------------------------------------------------
    local function keysTable()
        local by = ctx.config.stripMapKeysByAircraft
        if type(by) ~= "table" then by = {}; ctx.config.stripMapKeysByAircraft = by end
        return by
    end
    -- the shared show / hide key (stripMapHotkey, also the crew window's Strip map box)
    local function sharedMapKey()
        local m = ctx.config.stripMapHotkey
        if m == nil then m = M.KEY_DEFAULTS.map end
        return tostring(m)
    end
    -- v1.23: this aircraft's own keys: stripMapKeysByAircraft[<unit type>]; in an aircraft
    -- with a DCSCrew crew also the entry under the profile's unit type (DCS Options >
    -- Special > DCSCrew, its aircraft row); in any other aircraft stripMapKeysOther (the
    -- page's "Other aircraft" row). nil = the shared keys.
    local function ownPair(name, explicit)
        local by = keysTable()
        local o = name and by[name]
        if type(o) == "table" or explicit then return type(o) == "table" and o or nil end
        if hasProfile() then
            local k = ((ctx.profile and ctx.profile()) or {}).kneeboard
            o = k and by[k]
        elseif name and ctx.sharedValue then
            o = ctx.sharedValue("stripMapKeysOther")
        end
        return type(o) == "table" and o or nil
    end
    -- prev, next ("" = no key), "aircraft" / "all", map (v1.21: the show / hide key; an own
    -- pair saved by v1.20 has no map key - then the shared one applies). v1.23: each key of
    -- an own pair that isn't set (nil) is the shared one.
    function M.keys(name)
        local explicit = name ~= nil
        if name == nil then name = aircraftName() end
        local p, n = ctx.config.stripMapKeyPrev, ctx.config.stripMapKeyNext
        if p == nil then p = M.KEY_DEFAULTS.prev end
        if n == nil then n = M.KEY_DEFAULTS.next end
        local m = sharedMapKey()
        local o = ownPair(name, explicit)
        if o then
            if o.prev ~= nil then p = o.prev end
            if o.next ~= nil then n = o.next end
            if o.map ~= nil then m = o.map end
            return tostring(p), tostring(n), "aircraft", tostring(m)
        end
        return tostring(p), tostring(n), "all", m
    end
    -- v1.21: the show / hide key that applies now (this aircraft's own, else the shared one)
    function M.mapKey(name) return (select(4, M.keys(name))) end
    -- v1.21: the crew window's Strip map box saved a key: it goes where the key now comes from
    -- (this aircraft's own keys if it has them, else the shared stripMapHotkey). No save here.
    function M.setMapKeyFromCrew(k)
        local o = ownPair(aircraftName(), false)
        if o and o.map ~= nil then o.map = k; return "aircraft" end
        ctx.config.stripMapHotkey = k
        return "all"
    end
    -- v1.23: the keys are set on DCS Options > Special > DCSCrew (Common\Options\SpecialPage.lua
    -- checks them); the panel's Apply / Clear own keys (checkKeys, saveKeys, clearOverride) are gone.

    local function writeCsv(kind)
        mkdirs()
        local r = kind == "divert" and div or route
        local f, err = io.open(kind == "divert" and DIV_CSV or CSV_PATH, "w")
        if not f then return false, err end
        f:write("GroupName,WaypointNumber,DCS_X,DCS_Z,Latitude,Longitude,Name,Speed_kts,Alt_m,MagVar\n")
        local src
        for _, wp in ipairs(r.wps) do
            local var
            var, src = magVarAt(wp.lat, wp.lon)
            f:write(string.format("%s,%d,%.1f,%.1f,%.6f,%.6f,%s,%.0f,%.0f,%.2f\n", r.group or "", wp.idx,
                wp.x, wp.z, wp.lat, wp.lon, wp.name, wp.spd, wp.alt, var))
        end
        if src then log("strip map: magnetic variation from " .. src) end
        f:close()
        return true
    end

    ------------------------------------------------------------
    -- build (Python, in the background)
    ------------------------------------------------------------
    -- Which Python to start (v0.8.1). DCS doesn't always see the same PATH
    -- as a command prompt, so pythonw.exe is also looked for in the usual
    -- install folders and started by its full path. Order: stripMapPython if
    -- you changed it, the Python launcher (pyw.exe, uses your default
    -- Python), installed pythonw.exe (newest first), then plain names.
    local function exists(path)
        return lfs.attributes(path, "mode") == "file"
    end

    local function findPythons()
        local found, seen = {}, {}
        local function add(path)
            if path and path ~= "" and not seen[path:lower()] then
                seen[path:lower()] = true; found[#found + 1] = path
            end
        end
        local function env(name) local ok, v = pcall(os.getenv, name); return ok and v or nil end
        local localApp = env("LOCALAPPDATA")
        local winDir = env("SystemRoot") or env("windir") or [[C:\Windows]]
        -- the Python launcher (python.org installer, legacy and per-user)
        for _, p in ipairs({ localApp and (localApp .. [[\Programs\Python\Launcher\pyw.exe]]),
                             winDir .. [[\pyw.exe]] }) do
            if p and exists(p) then add(p) end
        end
        -- installed Pythons: folders named Python3NN / pythoncore-3.NN-64
        local roots = {}
        if localApp then
            roots[#roots + 1] = localApp .. [[\Programs\Python]]   -- python.org, "just for me"
            roots[#roots + 1] = localApp .. [[\Python]]             -- Python install manager (3.14+)
        end
        for _, v in ipairs({ "ProgramFiles", "ProgramW6432", "ProgramFiles(x86)" }) do
            if env(v) then roots[#roots + 1] = env(v) end            -- python.org, "all users"
        end
        roots[#roots + 1] = "C:"                                     -- old C:\Python3NN installs
        local pys = {}
        for _, root in ipairs(roots) do
            local ok, iter, dirObj = pcall(lfs.dir, root .. "\\")
            if ok and iter then
                for name in iter, dirObj do
                    local maj, minor = name:lower():match("^python%-?(3)%.?(%d+)")
                    if not maj then maj, minor = name:lower():match("^pythoncore%-(3)%.(%d+)") end
                    if maj then
                        local exe = root .. "\\" .. name .. [[\pythonw.exe]]
                        if exists(exe) then pys[#pys + 1] = { exe = exe, v = tonumber(minor) or 0 } end
                    end
                end
            end
        end
        table.sort(pys, function(a, b) return a.v > b.v end)
        for _, p in ipairs(pys) do add(p.exe) end
        -- Microsoft Store / install-manager aliases
        if localApp then
            for _, n in ipairs({ "pyw.exe", "pythonw.exe" }) do
                local p = localApp .. [[\Microsoft\WindowsApps\]] .. n
                if exists(p) then add(p) end
            end
        end
        return found
    end

    -- v1.23: <mod root>\Python\pythonw.exe (nil if it isn't there)
    function M.bundledPython()
        local root = ctx.modRoot or (ctx.baseDir:gsub("[Cc]ommon\\$", ""))
        local p = root .. [[Python\pythonw.exe]]
        if lfs.attributes(p, "mode") == "file" then return p end
        return nil
    end

    -- v1.23: the StripMap folder for messages, e.g. Mods\Services\DCSCrew\Common\StripMap
    function M.stripMapFolder() return (ctx.rootRel or [[Scripts\DCSCrew\]]) .. [[Common\StripMap]] end

    local function pythonCandidates()
        if build.candidates then return build.candidates end
        local list, seen = {}, {}
        local function add(p)
            if p and p ~= "" and not seen[p:lower()] then seen[p:lower()] = true; list[#list + 1] = p end
        end
        local cfg = ctx.config.stripMapPython or ""
        if cfg ~= "" and cfg:lower() ~= "pyw" then add(cfg) end
        -- v1.23: the Python that comes with DCSCrew (Python\pythonw.exe in the mod folder,
        -- 3.12 with Pillow) first, then the system Python
        local bundled = M.bundledPython()
        if bundled then add(bundled) end
        local ok, found = pcall(findPythons)
        if ok then for _, p in ipairs(found) do add(p) end
        else log("strip map: looking for Python failed: " .. tostring(found)) end
        add("pyw"); add("pythonw")
        build.candidates = list
        log("strip map: Python to try: " .. table.concat(list, " ; "))
        return list
    end

    -- Tile files: per-map entry in stripMapMbtilesByMap, else stripMapMbtiles,
    -- plus every .mbtiles in the map folders; stripmap.py checks which one
    -- covers the route (bounds / tiles under the waypoints).
    function M.theatre()
        local t = (route and route.theatre) or (div and div.theatre)
        if (not t or t == "") and ctx.getTheatre then t = ctx.getTheatre() end
        return t or ""
    end

    -- v1.21: where Browse... starts (Options)
    function M.mapsFolder()
        local f = ctx.config.stripMapMapsFolder
        if f and f ~= "" then return f end
        return ctx.writedir .. [[DCSCrew\Maps]]
    end

    function M.mbtilesArgs()
        local th = M.theatre()
        local byMap = type(ctx.config.stripMapMbtilesByMap) == "table" and ctx.config.stripMapMbtilesByMap or {}
        local preferred = byMap[th] or ""
        if preferred == "" then
            local want = th:lower():gsub("[^%w]", "")
            for k, v in pairs(byMap) do
                if tostring(k):lower():gsub("[^%w]", "") == want then preferred = v end
            end
        end
        if preferred == "" then preferred = ctx.config.stripMapMbtiles or "" end
        local dirs, seen = {}, {}
        local function addDir(d)
            if d and d ~= "" then
                d = d:gsub("[\\/]+$", "")
                if not seen[d:lower()] then seen[d:lower()] = true; dirs[#dirs + 1] = d end
            end
        end
        addDir(ctx.config.stripMapMapsFolder)
        addDir(ctx.writedir .. [[DCSCrew\Maps]])
        -- the old mods' map folders, if they are still there (DCSCrew v1.00)
        local used = {}
        for _, old in ipairs({ [[MosquitoCrew\Maps]], [[HueyCrew\Maps]] }) do
            local d = ctx.writedir .. old
            if lfs.attributes(d, "mode") == "directory" then addDir(d); used[#used + 1] = old end
        end
        local usedKey = table.concat(used, ",")
        if usedKey ~= M.oldMapsLogged then
            M.oldMapsLogged = usedKey
            log("strip map: map folders DCSCrew\\Maps" .. (#used > 0 and (" + old " .. table.concat(used, " + ")) or ""))
        end
        for _, v in pairs(byMap) do addDir(tostring(v):match("^(.*)[\\/][^\\/]+$")) end
        addDir((ctx.config.stripMapMbtiles or ""):match("^(.*)[\\/][^\\/]+$"))
        return th, preferred, dirs
    end

    -- v1.23: the tile file set on DCS Options > Special > DCSCrew for this map (a file name,
    -- looked for in the second maps folder, then DCSCrew\Maps; a full path is used as it
    -- is). nil = Automatic, or the file is not there (logged once; then Automatic).
    M.specialMissing = {}
    M.RELIEF = "*relief*"                    -- v1.53: "Terrain relief" on the Special page
    M.CHARTS = "*charts*"                    -- v1.54: "DCS charts" on the Special page
    -- v1.56: "Automatic" chosen in the strip map Options overrides the Special page here too
    local function specialRaw(th)
        th = th or M.theatre()
        if M.ingameFor and M.ingameFor(th) == M.AUTO_PICK then return nil end
        local t = ctx.sharedValue and ctx.sharedValue("stripMapSpecialTiles")
        return type(t) == "table" and t[th] or nil
    end
    function M.specialRelief(th) return specialRaw(th) == M.RELIEF end
    function M.specialCharts(th) return specialRaw(th) == M.CHARTS end
    -- v1.56 (Toni, 30 Dec): DCS charts / Terrain relief can be chosen in the strip map Options too
    local function fileCount(list)
        local n = 0
        for _, e in ipairs(type(list) == "table" and list or {}) do if not e.special then n = n + 1 end end
        return n
    end
    -- v1.54 (Toni, 27 Dec): DCS's own raster charts (the F10 map's Map-mode artwork on Normandy and Caucasus):
    -- the map's RasterCharts folder, found as the R1155 finds Radio.lua (rasterCharts.sup5 is in every one)
    M.noChartsFor, M.chartsDirCache = {}, {}
    function M.chartsDir(th)
        th = th or M.theatre()
        if M.chartsDirCache[th] ~= nil then return M.chartsDirCache[th] or nil end
        local p = M.terrainPath(th, [[RasterCharts\rasterCharts.sup5]]) or M.terrainPath(th, [[RasterCharts\rasterCharts.zip]])
        local d = p and p:match("^(.*)[\\/][^\\/]+$") or nil
        M.chartsDirCache[th] = d or false
        return d
    end
    -- v1.55: Automatic (nothing chosen for this map) with the map's charts there -> passed as a fallback
    function M.chartsAutoFallback(th)
        th = th or M.theatre()
        local ig = M.ingameFor(th)
        if ig and ig ~= M.AUTO_PICK then return false end                 -- a file, DCS charts or relief chosen in Options
        if M.specialCharts(th) or M.specialRelief(th) or M.forcedFor(th) or M.noChartsFor[th] then return false end
        return M.chartsDir(th) ~= nil
    end
    function M.chartsWanted(th)
        th = th or M.theatre()
        local ig = M.ingameFor(th)
        if ig == M.CHARTS then
            if M.chartsDir(th) and not M.noChartsFor[th] then return true, "DCS charts chosen in the strip map Options" end
            return false
        end
        if ig and ig ~= M.AUTO_PICK then return false end
        if M.specialCharts(th) then
            if M.chartsDir(th) and not M.noChartsFor[th] then return true, "DCS charts chosen on the Special page" end
            return false
        end
        if M.specialRelief(th) or M.forcedFor(th) or M.noChartsFor[th] then return false end
        if not M.chartsDir(th) then return false end
        if M.noTilesFor[th] then return true, "no map tiles cover the route" end
        local ok, list = pcall(M.mapChoices)
        if ok and type(list) == "table" and fileCount(list) == 0 then return true, "no map tiles for this map" end
        return false
    end
    -- v1.53 (Toni, 27 Dec): draw the relief map from the terrain? "Terrain relief" chosen for this map
    -- on the Special page, or Automatic and no tile file for it (none listed, or the last build found
    -- none covering the route). A tile file picked in-game (strip map > Options) wins.
    M.noTilesFor = {}
    -- can the hook read the terrain here (Relief.lua and the terrain module with heights / surface types)?
    function M.reliefPossible()
        local Rf = loadModule("Relief.lua")
        local ok, Rm = pcall(function() return Rf and Rf({ log = function() end }) end)
        local T = ok and Rm and Rm.terrain()
        return T ~= nil and T.GetHeight ~= nil and T.GetSurfaceType ~= nil and T.convertLatLonToMeters ~= nil
    end
    function M.reliefWanted(th)
        th = th or M.theatre()
        local ig = M.ingameFor(th)
        if ig == M.RELIEF then
            if M.reliefPossible() then return true, "Terrain relief chosen in the strip map Options" end
            return false
        end
        if ig == M.CHARTS then                                   -- relief only when the charts failed
            if M.noChartsFor[th] and M.reliefPossible() then return true, "DCS charts failed" end
            return false
        end
        if ig and ig ~= M.AUTO_PICK then return false end
        if M.specialRelief(th) then return true, "Terrain relief chosen on the Special page" end
        if M.forcedFor(th) then return false end
        if not M.reliefPossible() then return false end
        if M.chartsWanted(th) then return false end                     -- v1.54: Automatic - charts before relief
        if M.specialCharts(th) and M.chartsDir(th) and not M.noChartsFor[th] then return false end
        if M.noTilesFor[th] then return true, "no map tiles cover the route" end
        local ok, list = pcall(M.mapChoices)
        if ok and type(list) == "table" and fileCount(list) == 0 then return true, "no map tiles for this map" end
        return false
    end
    function M.specialFor(th)
        th = th or M.theatre()
        local t = ctx.sharedValue and ctx.sharedValue("stripMapSpecialTiles")
        local v = type(t) == "table" and t[th]
        if type(v) ~= "string" or v == "" or v == M.RELIEF or v == M.CHARTS then return nil end
        local cands = {}
        if v:find("[\\/:]") then cands[1] = v
        else
            local f = ctx.config.stripMapMapsFolder
            if f and f ~= "" then cands[#cands + 1] = f:gsub("[\\/]+$", "") .. "\\" .. v end
            cands[#cands + 1] = ctx.writedir .. [[DCSCrew\Maps\]] .. v
        end
        for _, c in ipairs(cands) do
            if lfs.attributes(c, "mode") == "file" then return c end
        end
        if not M.specialMissing[th .. "|" .. v] then
            M.specialMissing[th .. "|" .. v] = true
            log("strip map: map tiles for " .. th .. " (DCS Options > Special): " .. v .. " not found in " ..
                table.concat(cands, " or ") .. " - automatic")
        end
        return nil
    end
    -- the in-game pick (strip map > Options) for this map: a path, M.AUTO_PICK (Automatic,
    -- chosen in-game: it overrides the Special page too) or nil (use the Special page setting)
    M.AUTO_PICK = "*automatic*"
    function M.ingameFor(th)
        th = th or M.theatre()
        local t = ctx.config.stripMapMbtilesForced
        local v = type(t) == "table" and t[th]
        if type(v) == "string" and v ~= "" then return v end
        return nil
    end
    -- v1.20: the tile file chosen for this map (nil = automatic). v1.23: the in-game pick
    -- wins, then the Special page; 2nd value: "ingame" / "special" / nil (automatic)
    function M.forcedFor(th)
        th = th or M.theatre()
        local v = M.ingameFor(th)
        if v == M.AUTO_PICK or v == M.CHARTS or v == M.RELIEF then return nil, "ingame" end   -- v1.56: charts / relief
        if v then return v, "ingame" end
        local sp = M.specialFor(th)
        if sp then return sp, "special" end
        return nil
    end
    function M.setForced(path)
        local th = M.theatre()
        local t = ctx.config.stripMapMbtilesForced
        if type(t) ~= "table" then t = {}; ctx.config.stripMapMbtilesForced = t end
        t[th] = (path and path ~= "") and path or nil
        ctx.saveConfig()
        log("strip map: map tiles for " .. (th ~= "" and th or "this map") .. ": " ..
            ((t[th] == nil and "the Special page setting") or (t[th] == M.AUTO_PICK and "automatic")
             or (t[th] == M.CHARTS and "DCS charts") or (t[th] == M.RELIEF and "Terrain relief") or t[th]) .. " (Options), saved")
    end
    -- the file the last build used ("" = none) and whether it was the chosen one
    function M.tilesInUse() return build.tilesPath or "", build.tilesForced == true end

    local function baseName(p) return tostring(p):match("([^\\/]+)$") or tostring(p) end
    M.baseName = baseName
    -- same file? (case and / or \ do not matter on Windows)
    function M.samePath(a, b)
        if not a or not b or a == "" or b == "" then return false end
        return (tostring(a):lower():gsub("/", "\\")) == (tostring(b):lower():gsub("/", "\\"))
    end
    -- the maps index stripmap.py wrote (v1.20): { theatre, used, files = { {path, cov, bounds, zoom, name} } }
    function M.readIndex()
        local f = io.open(MAPS_INDEX, "r")
        if not f then return nil end
        local ix = { files = {} }
        for line in f:lines() do
            line = line:gsub("\r", "")
            local k, v = line:match("^(%w+)=(.*)$")
            if k == "file" then
                local p = {}
                for x in (v .. "|"):gmatch("([^|]*)|") do p[#p + 1] = x end
                ix.files[#ix.files + 1] = { path = p[1], cov = tonumber(p[2]), bounds = p[3] or "",
                                            zoom = tonumber(p[4]), name = tonumber(p[5]) or 0 }
            elseif k then
                ix[k] = v
            end
        end
        f:close()
        return ix
    end
    -- the choices for this map: files that cover the route (index), or that the index doesn't
    -- know yet (coverage "?"); the chosen file is always listed. Best coverage first.
    function M.mapChoices()
        local th, _, dirs = M.mbtilesArgs()
        local list, seen = {}, {}
        local function key(path) return (path:lower():gsub("/", "\\")) end   -- one spelling per file
        local ix = M.readIndex()
        if ix and (ix.theatre or "") == th then
            for _, e in ipairs(ix.files) do
                if not seen[key(e.path)] and (e.cov == nil or e.cov > 0) then
                    seen[key(e.path)] = true; list[#list + 1] = e
                end
            end
            for _, e in ipairs(ix.files) do seen[key(e.path)] = true end   -- known, covers nothing
        end
        for _, d in ipairs(dirs) do
            local ok, iter, dirObj = pcall(lfs.dir, d .. "\\")
            if ok and iter then
                for name in iter, dirObj do
                    if name:lower():match("%.mbtiles$") then
                        local full = d .. "\\" .. name
                        if not seen[key(full)] then seen[key(full)] = true; list[#list + 1] = { path = full, bounds = "" } end
                    end
                end
            end
        end
        local forced = M.forcedFor(th)
        local hasForced = false
        for _, e in ipairs(list) do if forced and key(e.path) == key(forced) then hasForced = true end end
        if forced and not hasForced then list[#list + 1] = { path = forced, bounds = "", missing = not (lfs.attributes(forced, "mode") == "file") } end
        -- v1.56 (Toni, 30 Dec): DCS charts (when the map has them) and Terrain relief (when the terrain can be read)
        if M.chartsDir(th) then list[#list + 1] = { path = M.CHARTS, special = "DCS charts", order = 1, bounds = "" } end
        local okR, canR = pcall(M.reliefPossible)
        if okR and canR then list[#list + 1] = { path = M.RELIEF, special = "Terrain relief", order = 2, bounds = "" } end
        table.sort(list, function(a, b)
            if (a.order or 9) ~= (b.order or 9) then return (a.order or 9) < (b.order or 9) end
            local ca, cb = a.cov or -1, b.cov or -1
            if ca ~= cb then return ca > cb end
            return baseName(a.path):lower() < baseName(b.path):lower()
        end)
        return list, th
    end

    -- stripmap.py arguments (also written to request.txt for the helper)
    function M.buildArgs(id)
        local divert = build.kind == "divert"
        local a = { "--csv", divert and DIV_CSV or CSV_PATH, "--out", WORK_DIR:sub(1, -2), "--build", tostring(id),
                    "--speed", tostring(M.defaultSpeed()) }
        local th, preferred, dirs = M.mbtilesArgs()
        if th ~= "" then a[#a + 1] = "--theatre"; a[#a + 1] = th end
        if preferred ~= "" then a[#a + 1] = "--mbtiles"; a[#a + 1] = preferred end
        for _, d in ipairs(dirs) do a[#a + 1] = "--mbtiles-dir"; a[#a + 1] = d end
        local forced = M.forcedFor(th)                       -- v1.20: Options > map tiles
        if build.chartsGeo then                              -- v1.54: DCS's raster charts
            a[#a + 1] = "--charts"; a[#a + 1] = build.chartsDir
            a[#a + 1] = "--charts-geo"; a[#a + 1] = build.chartsGeo
            if build.chartsFallback then a[#a + 1] = "--charts-fallback" end     -- v1.55
        elseif build.reliefPath then                         -- v1.53: relief map from the terrain samples
            a[#a + 1] = "--relief"; a[#a + 1] = build.reliefPath
        elseif forced then a[#a + 1] = "--mbtiles-force"; a[#a + 1] = forced end
        if not divert and not build.reliefPath and (not build.chartsGeo or build.chartsFallback) then   -- v1.53: not for relief / charts
            a[#a + 1] = "--maps-index"; a[#a + 1] = MAPS_INDEX
        end
        if divert then
            a[#a + 1] = "--kind"; a[#a + 1] = "divert"        -- no kneeboard: DCS reads it only at spawn
        elseif ctx.config.stripMapKneeboard then
            a[#a + 1] = "--kneeboard"; a[#a + 1] = KNEEBOARD_DIR()
        end
        return a
    end

    function M.buildCommand(python, id)
        -- 2> keeps Windows' own message ("cannot find the file ...") for the window;
        -- the file only appears if cmd.exe really ran (cmd.exe still writes it without /B)
        -- v1.29: 'start "" /MIN', not /B - with /B Python shared cmd.exe's console, which then
        -- stayed open while it ran; /MIN keeps a configured console python.exe minimised.
        -- ASSUMED (not tested in DCS): a brief console flash from os.execute itself may remain.
        local parts = { 'start "" /MIN', q(python), q(SCRIPT_PATH) }
        for i, v in ipairs(M.buildArgs(id)) do parts[#parts + 1] = (i % 2 == 1) and v or q(v) end
        return table.concat(parts, " ") .. " 2>" .. q(build.errFile or (WORK_DIR .. "launch_error.txt"))
    end

    -- request.txt: the newest build wanted, for "StripMap helper.pyw" (v0.8.2).
    -- Some DCS installs don't start programs from hooks (os.execute returns
    -- nil and nothing runs); the helper, started by you, builds from this file.
    function M.writeRequest(id)
        mkdirs()
        local f = io.open(REQUEST_PATH, "w")
        if not f then return false end
        f:write("build=" .. tostring(id) .. "\n")
        for _, v in ipairs(M.buildArgs(id)) do f:write("arg=" .. v .. "\n") end
        f:write("end\n")
        f:close()
        return true
    end

    -- helper version from its heartbeat ("pid time v0.31"); "" = before v0.31,
    -- which can't draw the diversion map (no --kind)
    function M.helperVersion()
        local f = io.open(HELPER_ALIVE, "r")
        if not f then return nil end
        local text = f:read("*a") or ""
        f:close()
        return text:match("%sv([%d%.]+)") or ""
    end

    function M.helperCurrent()
        local v = M.helperVersion() or ""
        local a, b = v:match("^(%d+)%.(%d+)")
        a, b = tonumber(a) or 0, tonumber(b) or 0
        return a > 0 or b >= 31
    end

    function M.helperAlive()
        -- v1.01: no heartbeat file yet (helper never ran here) gives nil, not an error
        local m = lfs.attributes(HELPER_ALIVE, "modification")
        m = m and tonumber(m)
        return m ~= nil and math.abs(os.time() - m) <= 10
    end

    -- v1.36: "pid time v0.34 busy <build id> <seconds>" while the helper builds; nil when idle / old helper
    function M.helperBusy()
        local f = io.open(HELPER_ALIVE, "r")
        if not f then return nil end
        local text = f:read("*a") or ""
        f:close()
        local id, secs = text:match("%sbusy%s+(%S+)%s+(%d+)")
        if id and M.helperAlive() then return id, tonumber(secs) end
        return nil
    end

    function M.waitingText()
        return "Strip map helper isn't running - double-click StripMap helper.pyw (" .. M.stripMapFolder() .. ")"
    end

    -- v1.36: (re)start a helper whose heartbeat is stale, as at DCS start (HelperStart.lua). Returns
    -- HelperStart's result ("started", "replaced", "running", "failed", ...) or nil (skipped).
    function M.ensureHelper(why)
        why = why or "build start"
        if M.helperAlive() then
            if why ~= "build start" then log("strip map: helper running at " .. why) end
            return "running"
        end
        if why == "build start" and build.ensureAt and now() - build.ensureAt < ENSURE_MIN_S then return nil end
        build.ensureAt = now()
        local okH, HS = pcall(dofile, ctx.baseDir .. [[StripMap\HelperStart.lua]])
        if not (okH and type(HS) == "table" and HS.start) then
            log("strip map: HelperStart.lua not loaded at " .. why .. ": " .. tostring(HS)); return nil
        end
        local okS, res = pcall(HS.start, { lfs = lfs, log = log, writedir = ctx.writedir, why = why,
            modRoot = ctx.modRoot or (ctx.baseDir:gsub("[Cc]ommon\\$", "")) })
        if not okS then log("strip map: helper start error at " .. why .. ": " .. tostring(res)); return nil end
        log("strip map: helper heartbeat was stale at " .. why .. " - restart: " .. tostring(res))
        return res
    end

    local function newAttempt(python)
        build.python, build.startedAt = python, now()
        build.tried[#build.tried + 1] = python
        -- own file per attempt: a Python still running keeps its file open
        build.errFile = WORK_DIR .. "launch_" .. tostring(build.id) .. "_" .. #build.tried .. ".txt"
        build.runId = tostring(build.id) .. #build.tried     -- each attempt answers with its own number
        M.writeRequest(build.runId)
    end

    local function run(method)
        build.method = method
        local cmd = M.buildCommand(build.python, build.runId)
        log("strip map: build " .. build.runId .. " (" .. method .. "): " .. cmd)
        local ok, res
        if method == "popen" then
            ok, res = pcall(function()
                local f = io.popen(cmd)
                if not f then return nil end
                f:close(); return "opened"
            end)
        else
            ok, res = pcall(os.execute, cmd)
        end
        build.execResult = ok and res or nil
        log("strip map: " .. method .. " -> " .. tostring(ok) .. ", " .. tostring(res))
        if not ok then log("strip map: " .. method .. " error: " .. tostring(res)) end
    end

    local function launch(python)
        newAttempt(python)
        run(build.method == "popen" and "popen" or "execute")
    end

    function M.startBuild(reason, kind)
        kind = kind or "route"
        if kind == "route" then buildDueAt = nil end
        if build.state == "starting" or build.state == "running" or build.state == "sampling" then    -- one at a time (one status.txt); v1.53: sampling

            if build.kind ~= kind or kind == "divert" then
                queued[kind] = reason
                log("strip map: " .. kind .. " build waits for the running " .. tostring(build.kind) .. " build")
                return
            end
        end
        if kind == "divert" and (not div or #div.wps < 2) then
            build.message = "No diversion yet - Nearest > Strip Map in the " .. CREW() .. " menu"
            M.refresh(); return
        end
        if kind == "route" and generic() and (not route or #route.wps < 2 or route.source == "mission") then
            -- v1.20: any aircraft - (re)read the route from the mission; onRoute builds it
            if not M.loadMissionRoute(reason) then
                build.message = tostring(missionWhy or "No route in the mission for your group")
                M.refresh(); return
            end
            buildDueAt = nil                         -- built now, not again after BUILD_DELAY
        end
        if kind == "route" and (not route or #route.wps < 2) then
            build.message = "No route yet - asking the " .. CREW() .. " for it"
            pcall(ctx.setFlag, ROUTE_RESEND(), 1)
            M.refresh()
            return
        end
        if lfs.attributes(SCRIPT_PATH, "mode") ~= "file" then
            build.state, build.message = "error", "stripmap.py missing: " .. SCRIPT_PATH
            log("strip map: " .. build.message); M.refresh(); return
        end
        local ok, err = writeCsv(kind)
        if not ok then
            build.state, build.message = "error", "could not write " .. kind .. ".csv: " .. tostring(err)
            log("strip map: " .. build.message); M.refresh(); return
        end
        build.id = tostring(os.time()) .. tostring(math.random(10, 99))
        build.kind = kind
        build.state, build.message, build.tried = "starting", kind == "divert" and "Folding the map..." or "Building maps...", {}
        build.errors, build.candidates, build.pillowMissing = {}, nil, nil
        build.method, build.blocked = nil, nil
        local okD, iter, dirObj = pcall(lfs.dir, WORK_DIR)          -- old launch_*.txt files
        if okD and iter then
            for name in iter, dirObj do
                if name:match("^launch_.*%.txt$") then os.remove(WORK_DIR .. name) end
            end
        end
        if kind == "divert" then
            log("strip map: diversion map (" .. tostring(reason) .. "), " .. tostring(div.wps[1].name) .. " > " .. tostring(div.wps[2].name))
        else
            log("strip map: building (" .. tostring(reason) .. "), " .. #route.wps .. " waypoints, group " .. tostring(route.group))
        end
        -- v1.53 (Toni, 27 Dec): relief map - read the terrain first (a few frames), then start the helper
        build.reliefPath, build.reliefJob, build.chartsGeo, build.chartsDir, build.chartsFallback = nil, nil, nil, nil, nil
        local th = M.theatre()
        local wantC, whyC = M.chartsWanted(th)                -- v1.54: DCS charts first (a grid of 576 points, instant)
        -- v1.55 (Toni, 27 Dec, Falklands: "no map tiles" with 19 files for other maps): on Automatic the charts go
        -- along as a fallback - the helper uses them only when no tile file covers the route (route and divert)
        local fallbackC = false
        if not wantC and M.chartsAutoFallback(th) then wantC, whyC, fallbackC = true, "fallback when no tile file covers the route", true end
        if wantC then
            local Rf = loadModule("Relief.lua")
            local Rm = Rf and Rf({ log = log })
            local pts = {}
            for _, wp in ipairs((kind == "divert" and div or route).wps) do
                if tonumber(wp.lat) and tonumber(wp.lon) then pts[#pts + 1] = { lat = wp.lat, lon = wp.lon } end
            end
            local geo, err = nil, "Relief.lua missing"
            if Rm then
                local ok, a, b = pcall(Rm.writeGeo, pts, th, WORK_DIR)
                if ok then geo, err = a, b else err = tostring(a) end
            end
            if geo then
                build.chartsGeo, build.chartsDir, build.chartsFallback = geo, M.chartsDir(th), fallbackC
                log("strip map: DCS charts for " .. (th ~= "" and th or "this map") .. " (" .. tostring(whyC) .. ") from " .. tostring(build.chartsDir))
                M.launchBuild(kind)
                return
            end
            log("strip map: DCS charts not possible (" .. tostring(err) .. ")")
            M.noChartsFor[th] = true
        end
        local want, why = M.reliefWanted(th)
        if want then
            local Rf = loadModule("Relief.lua")
            local Rm = Rf and Rf({ log = log })
            local pts = {}
            for _, wp in ipairs((kind == "divert" and div or route).wps) do
                if tonumber(wp.lat) and tonumber(wp.lon) then pts[#pts + 1] = { lat = wp.lat, lon = wp.lon } end
            end
            local job, err = nil, "Relief.lua missing"
            if Rm then job, err = Rm.start(pts, th, WORK_DIR) end
            if job then
                log("strip map: relief map for " .. (th ~= "" and th or "this map") .. " (" .. tostring(why) .. ")")
                build.reliefJob, build.reliefMod = job, Rm
                if job.done then M.reliefPlaces(job) end
                if not job.done then
                    build.state, build.message = "sampling", "Reading the terrain for the relief map..."
                    M.refresh()
                    return
                end
                build.reliefPath = job.path
            else
                log("strip map: relief map not possible (" .. tostring(err) .. ") - map tiles as usual")
            end
        end
        M.launchBuild(kind)
    end

    -- v1.53: towns / airfields / runways for the relief map (relief_<key>.txt; cheap, always rewritten)
    -- towns.lua found as the R1155 finds Radio.lua (Common\Radio\MapRadio.lua R.path: <DCS>\Mods\terrains
    -- with folder aliases, or the profile's terrainsFolder)
    function M.townsPath(theatre) return M.terrainPath(theatre, [[Map\towns.lua]]) end
    -- v1.54: any file of the map's terrains folder, the same way
    function M.terrainPath(theatre, rel)
        local path = ctx.baseDir .. [[Radio\MapRadio.lua]]
        if lfs.attributes(path, "mode") ~= "file" then return nil end
        local ok, make = pcall(dofile, path)
        if not ok or type(make) ~= "function" then return nil end
        local okR, R = pcall(make, { log = log, lfs = lfs,
            installDir = function() return lfs.currentdir and lfs.currentdir() or "" end,
            getTheatre = function() return theatre end,
            folder = function() local okF, f = pcall(function() return ctx.config.terrainsFolder end); return okF and f or nil end })
        if not okR or type(R) ~= "table" or not R.path then return nil end
        local okP, p = pcall(R.path, tostring(theatre or ""), rel)
        return okP and p or nil
    end
    function M.reliefPlaces(job)
        local ok, err = pcall(build.reliefMod.writePlaces, job, M.townsPath(job.theatre))
        if not ok then log("strip map: relief - towns / airfields: " .. tostring(err)) end
    end

    -- v1.53: the helper / Python part of a build (after the terrain samples, if any)
    function M.launchBuild(kind)
        local hs = not M.helperAlive() and M.ensureHelper("build start")      -- v1.36
        if M.helperAlive() or hs == "started" or hs == "replaced" then
            build.tried[1] = "helper"
            build.python, build.startedAt, build.runId = "helper", now(), tostring(build.id) .. "0"
            M.writeRequest(build.runId)
            build.requestAt = now()
            log("strip map: StripMap helper is " .. (hs and "(re)started" or "running") .. " - request " .. build.runId)
            if kind == "divert" and not M.helperCurrent() then          -- v0.31
                build.state = "waiting"
                build.message = "The StripMap helper running is an older copy that can't draw the diversion map. " ..
                    "Double-click StripMap helper.pyw (" .. M.stripMapFolder() .. ") - it replaces the old one"
                log("strip map: helper version '" .. tostring(M.helperVersion()) .. "' is older than 0.31 - waiting for a new one")
            end
        else
            launch(pythonCandidates()[1])
        end
        M.refresh()
    end

    function M.runQueued()
        local kind = queued.divert and "divert" or (queued.route and "route") or nil
        if not kind then return end
        local reason = queued[kind]; queued[kind] = nil
        M.startBuild(reason, kind)
    end

    local function shortName(p)
        return tostring(p):match("([^\\/]+\\[^\\/]+)$") or tostring(p)
    end

    -- first line Windows wrote to stderr when start failed, or nil
    local function readLaunchError()
        local f = build.errFile and io.open(build.errFile, "r")
        if not f then return nil end
        local text = f:read("*a") or ""
        f:close()
        text = text:gsub("[\r\n]+", " "):gsub("^%s+", ""):gsub("%s+$", "")
        if text == "" then return nil end
        return text:sub(1, 120)
    end

    -- start the next Python in the list (same build id); false if none left
    function M.tryNext()
        local list = pythonCandidates()
        local nextPy = list[#build.tried + 1 - ((build.tried[1] == "helper") and 1 or 0)]
        if not nextPy then return false end
        log("strip map: trying '" .. nextPy .. "'")
        build.state = "starting"
        launch(nextPy)
        return true
    end

    local function readStatus()
        local f = io.open(STATUS_PATH, "r")
        if not f then return nil end
        local s = { legs = {} }
        for line in f:lines() do
            line = line:gsub("\r", "")
            local k, v = line:match("^(%w+)=(.*)$")
            if k == "leg" then
                local p = {}
                for x in (v .. "|"):gmatch("([^|]*)|") do p[#p + 1] = x end
                s.legs[#s.legs + 1] = { n = tonumber(p[1]), file = p[2], fromIdx = tonumber(p[3]), from = p[4],
                    toIdx = tonumber(p[5]), to = p[6], track = tonumber(p[7]), dist = tonumber(p[8]),
                    mins = tonumber(p[9]), speed = tonumber(p[10]),
                    cum = tonumber(p[11]) }                 -- v1.23: minutes from the route start (CUM), nil on a divert
            elseif k then
                s[k] = v
            end
        end
        f:close()
        return s
    end

    local function pollBuild()
        if build.state ~= "starting" and build.state ~= "running" and build.state ~= "waiting" then return end
        local s = readStatus()
        if s and build.runId and s.build == build.runId then
            if s.state == "running" and build.state == "waiting" and not M.helperAlive() then
                -- v1.36: status.txt left at running by a helper that died: stay waiting
            elseif s.state == "running" then
                build.state = "running"
                build.message = build.kind == "divert" and "Folding the map..." or "Building maps..."
            elseif s.state == "ok" and build.kind == "divert" then
                build.state, divLeg = "ok", s.legs[1]
                build.message = "Diversion map ready: " .. tostring(s.message or "")
                build.tiles = s.tilesnote
                view.div, view.follow = divLeg ~= nil, true
                log("strip map: diversion build " .. build.runId .. " ok - " .. tostring(s.message) ..
                    " | tiles: " .. tostring(s.tilesnote) .. (s.zoom and (" | zoom: " .. s.zoom) or ""))   -- v1.34
            elseif s.state == "ok" then
                build.state, legs = "ok", s.legs
                build.message = "Maps ready: " .. tostring(s.message or "")
                build.tiles = s.tilesnote
                build.tilesPath, build.tilesForced = s.tiles or "", s.tilesforced == "1"   -- v1.20 (Options)
                if build.chartsGeo and not build.chartsFallback and not tostring(s.tilesnote or ""):find("^DCS charts") then
                    M.noChartsFor[M.theatre()] = true                     -- v1.54: charts failed -> relief / tiles next
                    log("strip map: DCS charts failed (" .. tostring(s.tilesnote) .. ") - the next build goes without them")
                    buildDueAt = buildDueAt or (now() + 1)
                elseif (s.tiles or "") == "" and not build.reliefPath and (not build.chartsGeo or build.chartsFallback) and not M.noTilesFor[M.theatre()]
                    and (M.reliefPossible() or M.chartsDir(M.theatre())) then
                    M.noTilesFor[M.theatre()] = true                      -- v1.53: Automatic -> relief next time
                    log("strip map: no map tiles covered the route - the next build uses DCS charts or the relief map")
                    buildDueAt = buildDueAt or (now() + 1)
                end
                log("strip map: build " .. build.runId .. " ok - " .. tostring(s.message) ..
                    " | map " .. tostring(s.theatre) .. ", tiles: " .. tostring(s.tilesnote) ..
                    (s.zoom and (" | zoom: " .. s.zoom) or ""))     -- v1.34: zoom chosen, real / metadata, tiles
                if view.leg > #legs then view.leg = math.max(1, #legs) end
            elseif s.state == "error" then
                log("strip map: build " .. build.runId .. " with '" .. build.python .. "' failed - " .. tostring(s.message))
                -- another installed Python may have Pillow
                if tostring(s.message):find("Pillow not installed", 1, true) and not build.blocked
                   and build.python ~= "helper" and M.tryNext() then
                    build.pillowMissing = build.pillowMissing or s.message
                    M.refresh(); return
                end
                build.state, build.message = "error", tostring(build.pillowMissing or s.message or "error")
            end
            M.refresh()
            if build.state == "ok" or build.state == "error" then M.runQueued() end
            -- v1.36: a helper build still running / waiting goes on below (busy text, heartbeat, request refresh)
            if not (build.state == "waiting" or (build.state == "running" and build.python == "helper")) then return end
        end
        if build.state == "waiting" or (build.python == "helper" and build.state == "running") then
            -- v1.36: keep the request fresh for a helper started later; say when it is busy / gone
            if build.state == "waiting" and (not build.requestAt or now() - build.requestAt >= REQUEST_REFRESH_S) then
                M.writeRequest(build.runId); build.requestAt = now()
            end
            local bid, secs = M.helperBusy()
            local msg = build.message
            if bid then
                msg = "Strip map helper busy (build " .. bid .. ", " .. tostring(secs) .. " s) - waiting"
            elseif build.state == "running" and not M.helperAlive() then
                build.state = "waiting"
                log("strip map: helper heartbeat stopped during build " .. tostring(build.runId))
                M.ensureHelper("build start")
                msg = M.waitingText()
            elseif build.state == "waiting" and build.blocked and not M.helperAlive() then
                msg = M.waitingText()
            end
            if msg ~= build.message then build.message = msg; M.refresh() end
            return
        end
        if build.state == "starting" and build.python == "helper" and M.helperBusy() then
            build.startedAt = now()                    -- v1.36: busy helper - its own time limit applies
            local bid, secs = M.helperBusy()
            local msg = "Strip map helper busy (build " .. bid .. ", " .. tostring(secs) .. " s) - waiting"
            if msg ~= build.message then build.message = msg; M.refresh() end
            return
        end
        -- cmd.exe never ran (no 2> file) and os.execute gave nothing back: DCS
        -- doesn't start programs here. Try io.popen once, then ask for the helper.
        if build.state == "starting" and build.python ~= "helper" and now() - build.startedAt > 2
           and (build.execResult == nil or build.method == "popen")
           and not (build.errFile and lfs.attributes(build.errFile, "mode")) then
            if build.method ~= "popen" then
                log("strip map: os.execute didn't run anything - trying io.popen")
                build.startedAt = now(); run("popen"); return
            end
            build.blocked = true
            build.state = "waiting"
            build.message = M.waitingText()                    -- v1.36 (was "DCS won't start Python here ...")
            build.requestAt = now()
            log("strip map: io.popen didn't run anything either - waiting for " .. HELPER_PATH)
            M.refresh(); return
        end
        local winErr = build.state == "starting" and now() - build.startedAt > 2 and readLaunchError()
        if build.state == "starting" and (winErr or now() - build.startedAt > START_TIMEOUT) then
            local why = winErr and ("Windows: " .. winErr) or ("no answer in " .. START_TIMEOUT .. " s")
            build.errors[#build.errors + 1] = shortName(build.python) .. ": " .. why
            log("strip map: '" .. build.python .. "' - " .. why)
            if build.python == "helper" then
                log("strip map: helper didn't answer - starting Python")
                launch(pythonCandidates()[1]); M.refresh(); return
            end
            if not M.tryNext() then
                build.state = "error"
                build.message = build.pillowMissing or "Python didn't start (" .. table.concat(build.errors, "; ") ..
                    ") - double-click StripMap helper.pyw in " .. M.stripMapFolder() .. ", or see its README"
                log("strip map: " .. build.message)
            end
            M.refresh()
            if build.state == "error" then queued = {} end    -- the next one would fail the same way
        end
    end

    ------------------------------------------------------------
    -- which leg to show
    ------------------------------------------------------------
    local function nearestLeg()
        local p = ctx.ownPos and ctx.ownPos()
        if not p or not route or #route.wps < 2 then return nil end
        local best, bestD
        for i = 1, #route.wps - 1 do
            local a, b = route.wps[i], route.wps[i + 1]
            local dx, dz = b.x - a.x, b.z - a.z
            local len2 = dx * dx + dz * dz
            local t = len2 > 0 and math.max(0, math.min(1, ((p.x - a.x) * dx + (p.z - a.z) * dz) / len2)) or 0
            local ex, ez = a.x + t * dx - p.x, a.z + t * dz - p.z
            -- prefer the later leg when two meet at a waypoint (t = 1 on the first)
            local d = ex * ex + ez * ez + (t >= 1 and 1 or 0)
            if not bestD or d < bestD then best, bestD = i, d end
        end
        return best
    end

    -- v1.44 (Toni, 20 Dec: in a crew aircraft the page didn't turn after the waypoint, because nothing moves the
    -- DCT Waypoint choice on). With a route waypoint as the crew's target, Follow starts on the leg to it and then
    -- goes by your position like the aircraft without a crew: once the leg after the shown one is the nearest
    -- (you flew past its end), the page turns, one leg at a time, and keeps going down the route. A new target
    -- (DCT Waypoint, Prev / Next Leg) starts again from its leg. No route target: the nearest leg, as before.
    function M.followLeg()
        if not route or #route.wps < 2 then return view.leg end
        local n = #route.wps - 1
        local near = nearestLeg()
        if route.active and route.active >= 1 then
            local aLeg
            for i, wp in ipairs(route.wps) do
                if wp.idx == route.active then aLeg = math.max(1, math.min(n, i - 1)); break end
            end
            if aLeg then
                local L = aLeg
                if view.passFrom ~= route.active then view.passSeen = false end   -- v1.45: a new target starts over
                if view.passFrom == route.active and view.leg and view.leg > aLeg and view.leg <= n then L = view.leg end
                -- v1.45: only a real passage counts - we must have been seen on the shown leg first, so choosing
                -- a waypoint behind you (or one you are already past) doesn't turn the page by itself
                if near == L then view.passSeen = true end
                if near and near == L + 1 and view.passSeen then
                    log(string.format("strip map: past the end of leg %d - following leg %d", L, near))
                    L = near
                    -- v1.45 (Toni, 20 Dec): the new leg's end waypoint becomes the crew's steering point too
                    -- (DCT Waypoint, as Next Leg sends it), so the steering cues follow the page
                    local leg = legs[near]
                    local idx = leg and leg.toIdx
                    if idx and not generic() and ctx.selectRouteWaypoint and auto.legLast ~= ("WP" .. idx .. ":" .. idx) then
                        local ok, sent, why = pcall(ctx.selectRouteWaypoint, idx)
                        log("strip map: Follow: " .. CREW() .. " DCT WP" .. idx ..
                            ((ok and sent) and " sent" or (" not sent (" .. tostring(ok and (why or "no menu item") or sent) .. ")")))
                        if ok and sent and M.legTarget then M.legTarget(idx) end
                    end
                end
                view.passFrom = route.active
                return L
            end
        end
        return near or view.leg
    end

    ------------------------------------------------------------
    -- picture in the window
    ------------------------------------------------------------
    local METHODS = {
        { name = "SkinUtils.setStaticPicture", fn = function(skin, path)
            local SkinUtils = require("SkinUtils")
            return SkinUtils.setStaticPicture(path, skin) or skin
        end },
        { name = "Skin.getPicture", fn = function(skin, path)
            local state = skin.skinData.states.released[1]
            state.picture = ctx.Skin.getPicture(path)
            return skin
        end },
        { name = "picture table", fn = function(skin, path)
            local state = skin.skinData.states.released[1]
            state.picture = { file = path, horzAlign = { type = "middle" }, vertAlign = { type = "middle" } }
            return skin
        end },
        { name = "background file", fn = function(skin, path)
            local state = skin.skinData.states.released[1]
            state.bkg = { file = path }
            return skin
        end },
    }
    M.METHODS = METHODS

    -- v1.24: any picture widget (the map, the clock face and hands): base = the widget's own skin
    -- from the .dlg. The map tries the methods in order (as before); the clock (lastFirst) tries
    -- the one that worked for the map first, so a failing method is not logged at every tick
    function M.setPicture(w, base, path, lastFirst)
        if not w then return false end
        local want = tonumber(ctx.config.stripMapPicMethod) or 0
        local order = {}
        if want >= 1 and want <= #METHODS then order = { want }
        else
            local first = lastFirst and M.method or nil
            if first then order[1] = first end
            for i = 1, #METHODS do if i ~= first then order[#order + 1] = i end end
        end
        for _, i in ipairs(order) do
            local ok, err = pcall(function()
                local sk = type(base) == "table" and deepcopy(base) or {}
                sk.skinData = sk.skinData or {}
                sk.skinData.states = sk.skinData.states or {}
                sk.skinData.states.released = sk.skinData.states.released or {}
                sk.skinData.states.released[1] = sk.skinData.states.released[1] or {}
                w:setSkin(METHODS[i].fn(sk, path))
            end)
            if ok then
                if M.method ~= i then log("strip map: picture method " .. i .. " (" .. METHODS[i].name .. ")") end
                M.method = i
                return true
            end
            log("strip map: picture method " .. i .. " (" .. METHODS[i].name .. ") failed: " .. tostring(err))
        end
        return false
    end
    local function applyPicture(path)
        if not pic then return false end
        if M.setPicture(pic, picBaseSkin, path) then view.shownFile = path; return true end
        return false
    end

    -- the diversion map is shown while the Navigator still steers to its
    -- target ("v,1"), or when there is no route at all
    function M.divFollowed()
        if generic() then return divLeg ~= nil and genDiv end   -- v1.21: picked in the Divert list
        return divLeg ~= nil and (route == nil or route.divActive == true)
    end

    function M.currentPicture()
        if view.div and divLeg and divLeg.file and lfs.attributes(WORK_DIR .. divLeg.file, "mode") == "file" then
            return WORK_DIR .. divLeg.file, divLeg
        end
        local leg = legs[view.leg]
        if inOptions then return TEST_PICTURE, leg end
        if leg and leg.file and lfs.attributes(WORK_DIR .. leg.file, "mode") == "file" then
            return WORK_DIR .. leg.file, leg
        end
        return TEST_PICTURE, nil
    end

    function M.infoText()
        local _, leg = M.currentPicture()
        local l1
        if leg and leg == divLeg then
            l1 = string.format("Diversion  %s > %s%s", leg.from or "FIX", leg.to or "?",
                view.follow and "  (following)" or "")
        elseif leg then
            l1 = string.format("Leg %d/%d  %s > %s%s", view.leg, #legs, leg.from or "?", leg.to or "?",
                view.follow and "  (following)" or "")
        elseif route then
            l1 = string.format("Route %s, %d waypoints%s - test picture shown", tostring(route.group), #route.wps,
                M.theatre() ~= "" and (", " .. M.theatre()) or "")
        elseif generic() and missionWhy then
            l1 = "No route: " .. missionWhy                  -- v1.20
        else
            l1 = (P().noRouteText or "No route yet (Navigator v2.9 sends it when you are in your aircraft)")
        end
        if route and route.source == "mission" and leg then
            l1 = l1 .. (route.late and "  (mission route, late activation)" or "  (mission route)")
        end
        local l2 = build.message ~= "" and build.message or "Rebuild draws the maps"
        if M.method and M.methodNote then l2 = M.methodNote end
        return l1 .. "\n" .. l2
    end

    -- v1.20: Follow needs your position (Export) in "mission" mode - there is no selected waypoint
    function M.followAvailable()
        if not generic() then return true end
        return ctx.ownPos ~= nil and ctx.ownPos() ~= nil
    end

    ------------------------------------------------------------
    -- v1.21: Divert and vectors in any aircraft (the engine is Common\ATC\ATCVectors.lua,
    -- ctx.vectors(); world data, so single player / own server only - it says why not)
    ------------------------------------------------------------
    local function engine()
        if not ctx.vectors then return nil end
        local ok, E = pcall(ctx.vectors)
        return ok and type(E) == "table" and E or nil
    end
    M.engine = engine
    -- nil = can use it, else the reason (for the row-2 label)
    function M.engineWhy()
        local E = engine()
        if not E then return "Divert and vectors: not available in this version" end
        if not E.available then return "Divert and vectors: not available" end
        local ok, yes, why = pcall(E.available)
        if not ok then return "Divert and vectors: error (see DCSCrew.log)" end
        if yes then return nil end
        return tostring(why or "Divert and vectors need single player or your own server")
    end
    function M.vectorsActive()
        local E = engine()
        if not (E and E.active) then return nil end
        local ok, a = pcall(E.active)
        return ok and a or nil
    end
    local function contactText()
        local c = ctx.atcContact and ctx.atcContact()
        if type(c) == "table" and c.field then
            -- v1.54 (Toni, 27 Dec): the state from the call's request ("ATC contact: Naval-1-1 (inbound)"); a ship
            -- contact with no ship yet says so
            local req = tostring(c.request or ""):lower()
            local ship = c.kind == "carrier" or c.kind == "ship"
            local name = tostring(c.field)
            if ship and (tonumber(c.id) or -1) <= 0 then
                return "ATC contact: ship" .. (req ~= "" and " (" .. req .. ")" or "") .. " - pick it in Refold/Divert"
            end
            if req ~= "" then return "ATC contact: " .. name .. " (" .. req .. ")" end
            return "ATC contact: " .. name .. (c.kind == "carrier" and " (Marshal)" or "")
        end
        return "No ATC contact"
    end
    M.contactText = contactText
    -- the text right of the row-2 buttons. ASSUMED: DCS fonts fit about 7 px per character in a
    -- Static (the cut-to-fit estimate); setText on it once a second is cheap (M.frame).
    function M.row2Text()
        local why = generic() and M.engineWhy() or nil
        if why then return why end
        local E = engine()
        if vec.note then return vec.note end
        if M.vectorsActive() and E and E.status then
            local ok, t = pcall(E.status)
            if ok and t and t ~= "" then return tostring(t) end
        end
        return contactText()
    end

    -- v1.20: the bottom row - the buttons that apply, packed from the left, Close at the right
    -- v1.21: two rows; row 2 = Divert, Request / Cancel vectors (any aircraft) and a label
    local ROW = { "BtnPrev", "BtnNext", "BtnFollow", "BtnRebuild", "BtnOptions" }
    -- v1.28: row 2 = Divert, Show/Hide Stopwatch, Request / Cancel vectors; row 3 = LblRow2, full width
    local ROW2 = { "BtnDivert", "BtnClock", "BtnVectors" }
    local function layoutRow2(on)
        local want = {}
        if on then
            want.BtnClock = true                     -- v1.28: any aircraft
            if not generic() then
                want.BtnDivert = true                -- crew aircraft: ask the crew, as before
            else
                local why = M.engineWhy()
                want.BtnDivert, want.BtnVectors = why == nil, why == nil
                want.LblRow2 = true
            end
        end
        local x = 3
        for _, n in ipairs(ROW2) do
            local b = mbox[n]
            if b then
                if want[n] then
                    local w = rowW[n] or 64
                    b:setBounds(x, 30, w, 24); b:setVisible(true); x = x + w + 3
                else
                    b:setVisible(false)
                end
            end
        end
        if mbox.LblRow2 then
            if want.LblRow2 then mbox.LblRow2:setBounds(3, 56, MAP_W - 6, 24) end
            mbox.LblRow2:setVisible(want.LblRow2 == true)
        end
        if mbox.BtnVectors then mbox.BtnVectors:setText(M.vectorsActive() and "Cancel vectors" or "Request vectors") end
        if want.LblRow2 and mbox.LblRow2 then
            local _, _, lw = mbox.LblRow2:getBounds()
            local n = math.floor(((lw or 418) - 6) / 7)
            local t = M.row2Text()
            if #t > n then t = t:sub(1, n - 3) .. "..." end
            mbox.LblRow2:setText(t)
        end
    end
    function M.layoutRow()
        if not mbox then return end
        local want = {}
        if inOptions or destView then
            want.BtnOptions = true                   -- reads Back
        else
            for _, n in ipairs(ROW) do want[n] = true end
            want.BtnFollow = M.followAvailable()
            want.BtnOptions = M.optionsAvailable()
        end
        layoutRow2(not (inOptions or destView))
        local x = 3
        for _, n in ipairs(ROW) do
            local b = mbox[n]
            if b then
                local w = rowW[n] or 56
                if want[n] then
                    b:setBounds(x, 2, w, 24); b:setVisible(true); x = x + w + 3
                else
                    b:setVisible(false)
                end
            end
        end
        if mbox.BtnOptions then mbox.BtnOptions:setText((inOptions or destView) and "Back" or "Options") end
        if mbox.BtnFollow then mbox.BtnFollow:setText(view.follow and "Following" or "Follow") end   -- v1.45
        if mbox.BtnClose then
            local w = rowW.BtnClose or 48
            mbox.BtnClose:setBounds(MAP_W - 3 - w, 2, w, 24); mbox.BtnClose:setVisible(true)
        end
        if not want.BtnFollow and not inOptions and not destView and view.follow and generic() then view.follow = false end
    end

    function M.refresh()
        if not win or hidden then return end
        M.layoutRow()
        extras()
        if destView then
            if info then info:setText(M.infoText()) end
            M.refreshDest()
            return
        end
        if inOptions then
            if info then info:setText(M.infoText()) end
            if opts and opts.refresh then pcall(opts.refresh) end
            return
        end
        if view.follow then
            view.div = M.divFollowed()
            if not view.div then view.leg = M.followLeg() end
        end
        local path = M.currentPicture()
        if path ~= view.shownFile then applyPicture(path) end
        if info then info:setText(M.infoText()) end
    end

    ------------------------------------------------------------
    -- window
    ------------------------------------------------------------
    local create
    ------------------------------------------------------------
    -- v1.24: elapsed-time clock (StripMapClock.lua); v1.28: in its own window (ClockWindow.dlg)
    ------------------------------------------------------------
    function M.clockShown() return ctx.config.stripMapClockShow ~= false end
    -- v1.29: the text panel right of the face (stripMapClockPanel, default shown); the window width with it
    function M.clockPanel() return ctx.config.stripMapClockPanel ~= false end
    function M.clockW() return M.clockPanel() and CLOCK_W or CLOCK_SMALL_W end
    function M.clockVisible() return CK.win and CK.vis == true or false end
    function M.winH() return MAP_H end
    function M.clockKey()
        local k = ctx.config.stripMapClockKey
        return (k == nil) and "" or tostring(k)
    end
    function M.clock() return CK.clock end
    local function inMission()
        if ctx.inMission then
            local ok, v = pcall(ctx.inMission)
            if ok then return v == true end
        end
        return CK.inMission
    end
    -- v1.28: shown = its own setting, in a mission only (not tied to the strip map window)
    function M.clockWanted() return M.clockShown() and inMission() end

    local function screen()
        local ok, sw, sh = pcall(ctx.dxgui.GetScreenSize)
        if not ok or type(sw) ~= "number" or type(sh) ~= "number" then return 1920, 1080 end
        return sw, sh
    end
    local function clampClock(x, y)
        local sw, sh = screen()
        return math.floor(math.max(0, math.min(tonumber(x) or 0, sw - M.clockW()))),
               math.floor(math.max(0, math.min(tonumber(y) or 0, sh - CLOCK_H)))
    end
    -- v1.28: no saved place yet: just below the strip map (same x), else left of it, else right of it
    function M.clockDefaultPos()
        local sw, sh = screen()
        local pos = ctx.config.stripMapPosition or { x = 600, y = 60 }
        local mx = math.floor(math.max(0, math.min(tonumber(pos.x) or 600, sw - MAP_W)))
        local my = math.floor(math.max(0, math.min(tonumber(pos.y) or 60, sh - MAP_H)))
        local x, y
        if my + MAP_H + 2 + CLOCK_H <= sh then x, y = mx, my + MAP_H + 2
        elseif mx - 2 - M.clockW() >= 0 then x, y = mx - 2 - M.clockW(), my
        else x, y = mx + MAP_W + 2, my end
        return clampClock(x, y)
    end
    function M.clockPos()
        local p = ctx.config.stripMapClockPosition
        if type(p) == "table" and tonumber(p.x) and tonumber(p.y) then return clampClock(p.x, p.y) end
        return M.clockDefaultPos()
    end
    local function placeClock()
        if not CK.win then return end
        local x, y = M.clockPos()
        CK.win:setBounds(x, y, M.clockW(), CLOCK_H)
    end
    -- v1.29: text panel widgets and the arrow as the setting says ("<" = hide it, ">" = show it)
    local function layoutPanel()
        if not CK.box then return end
        local on = M.clockPanel()
        for _, n in ipairs(CLOCK_PANEL) do
            local w = CK.box[n]
            if w and w.setVisible then pcall(w.setVisible, w, on) end
        end
        if CK.box.ClockArrow and CK.box.ClockArrow.setText then pcall(CK.box.ClockArrow.setText, CK.box.ClockArrow, on and "<" or ">") end
        if CK.box.setBounds then pcall(CK.box.setBounds, CK.box, 0, 0, M.clockW(), CLOCK_H - 22) end
    end
    -- v1.29: arrow on the face: text panel shown / hidden, saved and logged. The window keeps its left
    -- edge (that place is saved, so a default place doesn't move with the width) and stays on the screen.
    -- Collapsed, the Hide button goes with the panel: the arrow brings it back; Show/Hide Stopwatch on the
    -- strip map and the Special page still hide the window.
    function M.setClockPanel(on, why)
        on = on and true or false
        local x, y
        if CK.win and CK.vis and CK.win.getPosition then
            local ok, px, py = pcall(CK.win.getPosition, CK.win)
            if ok and tonumber(px) and tonumber(py) then x, y = px, py end
        end
        if not x then x, y = M.clockPos() end
        ctx.config.stripMapClockPanel = on
        local cx, cy = clampClock(x, y)
        ctx.config.stripMapClockPosition = { x = cx, y = cy }
        if ctx.saveConfig then ctx.saveConfig() end
        layoutPanel()
        if CK.win then CK.win:setBounds(cx, cy, M.clockW(), CLOCK_H) end
        log("strip map: clock text panel " .. (on and "shown" or "hidden") .. " (" .. tostring(why or "arrow") ..
            "), window " .. M.clockW() .. " x " .. CLOCK_H .. " at " .. cx .. ", " .. cy)
        return on
    end
    function M.toggleClockPanel(why) return M.setClockPanel(not M.clockPanel(), why) end
    -- v1.28: the clock window was dragged: kept on the screen, saved
    function M.clockMoved(x, y)
        local cx, cy = clampClock(x, y)
        if CK.win and CK.win.setPosition then CK.win:setPosition(cx, cy) end
        ctx.config.stripMapClockPosition = { x = cx, y = cy }
        if ctx.saveConfig then ctx.saveConfig() end
        return cx, cy
    end
    -- ASSUMED (not tested in DCS, v1.29): the arrow button (zindex 3, as the knob) takes clicks over the face
    --   picture; setBounds on the window and its ClockBox panel narrows them (the face stays at x 2).
    -- ASSUMED (not tested in DCS): the hand PNGs keep their transparency over the face in this separate
    --   window; a shown clock window (hasCursor, as the strip map when shown) does not block cockpit clicks
    --   outside it; setVisible(false) / (true) on it is safe (no hotkeys are bound to it, as the crosshair).
    local function createClock()
        if CK.win ~= nil then return CK.win end
        if lfs.attributes(CLOCK_DLG, "mode") ~= "file" then
            log("strip map: clock window layout not found: " .. CLOCK_DLG)
            CK.win = false
            return false
        end
        local ok, w = pcall(ctx.DialogLoader.spawnDialogFromFile, CLOCK_DLG)
        if not ok or not w then log("strip map: clock window: " .. tostring(w)); CK.win = false; return false end
        CK.win, CK.box = w, w.ClockBox
        local make = loadModule("StripMapClock.lua")
        local okK, k = pcall(function() return make and CK.box and make(ctx, M, CK.box) end)
        if okK and k then CK.clock = k else log("strip map: clock not available: " .. tostring(k)) end
        if CK.box and CK.box.ClockHide then
            ctx.addClick(CK.box.ClockHide, function() M.setClockShown(false, "clock window Hide") end)
        end
        if CK.box and CK.box.ClockArrow then                                      -- v1.29
            ctx.addClick(CK.box.ClockArrow, function() M.toggleClockPanel("arrow") end)
        end
        layoutPanel()
        if w.addPositionCallback then
            w:addPositionCallback(function(self)
                local x, y = self:getPosition()
                M.clockMoved(x, y)
            end)
        end
        placeClock()
        w:setVisible(false)
        CK.vis = false
        log("strip map: clock window created")
        return w
    end
    -- v1.28: the clock window shown / hidden as M.clockWanted() says (made the first time it is wanted)
    function M.applyClock()
        if M.clockWanted() then
            if CK.win == nil then pcall(createClock) end
            if CK.win and not CK.vis then
                placeClock()
                CK.win:setVisible(true)
                CK.vis = true
                local x, y = M.clockPos()
                log("strip map: clock window shown at " .. x .. ", " .. y)
                if CK.clock then CK.clock.repaint() end
            end
        elseif CK.win and CK.vis then
            CK.win:setVisible(false)
            CK.vis = false
            log("strip map: clock window hidden" .. (M.clockShown() and " (no mission)" or ""))
        end
    end
    function M.clockPress(source)
        if not CK.clock then pcall(createClock) end    -- the key works before the clock was shown
        if not CK.clock then log("strip map clock: not available (" .. tostring(source) .. ")"); return nil end
        return CK.clock.press(source or "key")
    end
    function M.setClockShown(on, why)
        ctx.config.stripMapClockShow = on and true or false
        if ctx.saveConfig then ctx.saveConfig() end
        log("strip map: clock " .. (on and "on" or "off") .. " (" .. tostring(why or "Show/Hide Stopwatch") .. ")")
        M.applyClock()
    end
    function M.toggleClock() M.setClockShown(not M.clockShown(), "Show/Hide Stopwatch") end
    -- the waypoint row: in the map view only
    function extras()
        if not win then return end
        local on = not hidden
        if CK.wpt then CK.wpt:setVisible(on and not inOptions and not destView) end
    end

    local function placeWin()
        local sw, sh = ctx.dxgui.GetScreenSize()
        local pos = ctx.config.stripMapPosition or { x = 600, y = 60 }
        local h = M.winH()
        local x = math.floor(math.max(0, math.min(pos.x or 600, sw - MAP_W)))
        local y = math.floor(math.max(0, math.min(pos.y or 60, sh - h)))
        win:setBounds(x, y, MAP_W, h)
    end
    -- v1.24 (v1.28: the window height no longer changes)
    function M.relayout()
        if not win or hidden then return end
        placeWin(); extras()
    end

    function create()
        if win ~= nil then return end
        if lfs.attributes(DLG_PATH, "mode") ~= "file" then
            log("strip map: window layout not found: " .. DLG_PATH)
            win = false
            return
        end
        win = ctx.DialogLoader.spawnDialogFromFile(DLG_PATH)
        winDefaultSkin = win:getSkin()
        winSkinHidden = ctx.Skin.windowSkinChatMin()
        pic, info, mbox = win.MapPic, win.MapInfo, win.MapBox
        picBaseSkin = deepcopy(pic:getSkin())
        optBox = win.OptBox
        destBox = win.DestBox                        -- v1.21
        -- v1.24 (waypoint): the waypoint box (Common\Waypoint\Waypoint.lua); its Use without a crew
        -- draws a diversion map to the point and follows it (as a pick from the Divert list)
        M.wptDivert = function(text) genDiv = true; M.showMap(); M.onDivert(text) end
        if win.WptBox and ctx.waypoint and ctx.waypoint() then ctx.waypoint().attach(win.WptBox, "stripmap", M) end
        CK.wpt = win.WptBox                          -- v1.24 (nil with an older .dlg); v1.28: no clock here
        for _, n in ipairs({ "BtnPrev", "BtnNext", "BtnFollow", "BtnRebuild", "BtnDivert", "BtnOptions", "BtnClose",
                             "BtnVectors", "LblRow2", "BtnClock" }) do
            local b = mbox[n]
            if b and b.getBounds then local _, _, w = b:getBounds(); rowW[n] = w end
        end
        ctx.addClick(mbox.BtnPrev, function() M.step(-1) end)
        ctx.addClick(mbox.BtnNext, function() M.step(1) end)
        -- v1.45 (Toni, 20 Dec): the button toggles - "Following" while on, click again to stop following
        ctx.addClick(mbox.BtnFollow, function()
            view.follow = not view.follow; M.methodNote = nil
            log("strip map: Follow " .. (view.follow and "on" or "off (button)"))
            M.refresh()
        end)
        ctx.addClick(mbox.BtnRebuild, function()
            M.methodNote = nil
            M.startBuild("Rebuild button", (view.div and div) and "divert" or "route")
        end)
        if mbox.BtnDivert then
            ctx.addClick(mbox.BtnDivert, function() M.requestDivert() end)
        end
        if mbox.BtnMethod then ctx.addClick(mbox.BtnMethod, function() M.nextMethod() end) end   -- before v1.20
        if mbox.BtnOptions then
            ctx.addClick(mbox.BtnOptions, function() if inOptions or destView then M.showMap() else M.showOptions() end end)
        end
        if mbox.BtnVectors then ctx.addClick(mbox.BtnVectors, function() M.vectorsButton() end) end   -- v1.21
        if mbox.BtnClock then ctx.addClick(mbox.BtnClock, function() M.toggleClock() end) end        -- v1.28
        if destBox then
            for r = 1, DEST_ROWS do
                local b = destBox["DestItem" .. r]
                if b then ctx.addClick(b, function() M.destRow(r) end) end
            end
            if destBox.BtnDestMore then ctx.addClick(destBox.BtnDestMore, function() M.destMore() end) end
        end
        ctx.addClick(mbox.BtnClose, function() M.hide() end)
        win:addPositionCallback(function(self)
            local x, y = self:getPosition()
            local sw, sh = ctx.dxgui.GetScreenSize()
            x = math.max(0, math.min(x, sw - MAP_W)); y = math.max(0, math.min(y, sh - M.winH()))
            self:setPosition(x, y)
            ctx.config.stripMapPosition = { x = x, y = y }
            ctx.saveConfig()
        end)
        placeWin()
        win:setVisible(true)
        M.hide()
        log("strip map: window created (hotkey " .. tostring(M.mapKey()) .. ")")
    end

    -- Divert button: the Navigator knows the target, so ask it (flag 7716);
    -- it answers with text key "divert"
    function M.requestDivert()
        if generic() then return M.openDest("divert") end   -- v1.21: the list, from the vectors engine
        M.methodNote = nil
        pcall(ctx.setFlag, DIV_FLAG(), 1)
        build.message = "Asking the " .. CREW() .. " for a diversion map..."
        log("strip map: Divert button - flag " .. DIV_FLAG() .. " set")
        M.refresh()
    end

    -- v1.26: a waypoint box point sent to the crew (Use): ask the crew for its diversion map now
    -- (flag value 2 = quiet, as the automatic map). On a multiplayer client there is often no
    -- mission route, so the automatic map on a new target never sees the change (Toni, 13 Dec).
    function M.crewDivertFor(what)
        if generic() then return false end
        M.methodNote = nil
        pcall(ctx.setFlag, DIV_FLAG(), 2)
        build.message = "Asking the " .. CREW() .. " for a diversion map..."
        log("strip map: waypoint " .. tostring(what) .. " - diversion map asked from the " .. CREW() .. " (flag " .. DIV_FLAG() .. " = 2)")
        M.refresh()
        return true
    end

    function M.nextMethod()
        local cur = tonumber(ctx.config.stripMapPicMethod) or 0
        if cur < 1 or cur > #METHODS then cur = M.method or 0 end
        local m = cur % #METHODS + 1
        ctx.config.stripMapPicMethod = m
        ctx.saveConfig()
        view.shownFile = nil
        M.methodNote = string.format("Picture method %d/%d (%s) - is the picture visible?", m, #METHODS, METHODS[m].name)
        log("strip map: picture method set to " .. m .. " by the Method button")
        M.refresh()
    end

    function M.show()
        if win == nil then
            local ok, err = pcall(create)
            if not ok then log("strip map: could not create window: " .. tostring(err)); win = false end
        end
        if not win then return end
        placeWin()
        win:setVisible(true)
        win:setSkin(winDefaultSkin)
        inOptions, destView = false, nil
        pic:setVisible(true); info:setVisible(true); mbox:setVisible(true)
        if optBox then optBox:setVisible(false) end
        if destBox then destBox:setVisible(false) end
        win:setHasCursor(true)
        hidden = false
        view.shownFile = nil
        extras()
        -- v1.20: any aircraft - read the mission route the first time the window opens
        if generic() and (not route or #route.wps < 2) and build.state ~= "starting" and build.state ~= "running" then
            M.startBuild("window opened")
        end
        M.refresh()
    end

    function M.hide()
        if not win then return end
        if opts and opts.close then pcall(opts.close) end
        inOptions, destView = false, nil
        win:setSkin(winSkinHidden)
        pic:setVisible(false); info:setVisible(false); mbox:setVisible(false)
        if optBox then optBox:setVisible(false) end
        if destBox then destBox:setVisible(false) end
        win:setHasCursor(false)
        hidden = true
        extras()
    end

    -- v1.12: the crew's nav target in a route (moved up in v1.27: M.step uses it)
    local function targetOf(r)
        if r.target then return r.target end
        if (r.active or 0) > 0 then                  -- older crew scripts: the selected waypoint
            for _, wp in ipairs(r.wps) do
                if wp.idx == r.active then return { id = "WP" .. wp.idx, x = wp.x, z = wp.z } end
            end
        end
        return nil
    end

    -- Prev Leg / Next Leg (buttons and leg keys)
    -- v1.27: the route's leg pages (crew aircraft: no step onto the diversion map; Follow shows it
    -- while the crew still steers to that target), and the shown
    -- leg's end waypoint becomes the crew's nav target - the crew's own DCT Waypoint item, sent as
    -- a wheel command (ctx.selectRouteWaypoint), so it works the same on a multiplayer client.
    -- That target change builds no diversion map. v1.30 (Toni, 14 Dec): no wait for the crew's
    -- answer - once sent, that waypoint is the strip map's target at once (M.legTarget).
    -- From the diversion map (Toni, 13 Dec), diversion toward route waypoint n: Next Leg = leg
    -- n -> n+1 (target WP n+1), Prev Leg = leg (n-1) -> n (target WP n: rejoin the route on that
    -- leg); at the route's ends the first / last leg. Diversion toward anything else (marker,
    -- NEAREST, pasted waypoint): both resume at the leg toward the crew's current / last route
    -- waypoint (the first leg if that was WP1), or else the leg nearest the aircraft, or leg 1.
    -- Aircraft without a crew (route from the mission file): the page only, as before v1.27 - Next
    -- Leg after the last leg opens the map picked in the Divert list (Follow needs your position
    -- there, so it may be hidden), Prev Leg from it the last leg, Next Leg from it the nearest leg.
    local function legTo(idx)                    -- leg number ending at route waypoint idx
        for k, leg in ipairs(legs) do if leg.toIdx == idx then return k end end
        if route then
            for i, wp in ipairs(route.wps) do if wp.idx == idx and i > 1 then return i - 1 end end
        end
        return nil
    end
    local function legFrom(idx)                  -- leg number starting at route waypoint idx
        for k, leg in ipairs(legs) do if leg.fromIdx == idx then return k end end
        if route then
            for i, wp in ipairs(route.wps) do if wp.idx == idx then return i end end
        end
        return nil
    end
    local function legFromDiversion(d)
        local t = targetOf(route) or auto.last
        local n = t and tonumber(tostring(t.id):match("^WP(%d+):%d+$"))
        if n and n == tonumber(tostring(t.id):match(":(%d+)$")) and (legTo(n) or legFrom(n)) then
            if d > 0 then return legFrom(n) or legTo(n), "diversion to WP" .. n end
            return legTo(n) or legFrom(n), "diversion to WP" .. n
        end
        local last = (route and route.active and route.active > 0 and route.active) or auto.lastWp
        local k = last and (legTo(last) or legFrom(last))   -- WP1: the first leg
        if k then return k, "diversion off the route, last route WP" .. last end
        return nearestLeg() or 1, "diversion off the route, nearest leg"
    end
    function M.step(d)
        view.follow = false; M.methodNote = nil
        if inOptions or destView then M.showMap() end
        local n = #legs
        if n < 1 then M.refresh(); return end
        local from = view.div and "diversion map" or ("leg " .. tostring(view.leg))
        if view.div and generic() then               -- no crew: back one page / the nearest leg
            view.div = false
            view.leg = d < 0 and n or math.max(1, math.min(n, nearestLeg() or 1))
        elseif view.div then
            local k, why = legFromDiversion(d)
            from = from .. " (" .. why .. ")"
            view.div = false
            view.leg = math.max(1, math.min(n, k))
        elseif d > 0 and view.leg >= n and generic() and divLeg and genDiv then
            view.div = true                          -- no crew: the Divert-list map stays after the last leg
            log("strip map: Next Leg: leg " .. n .. " -> diversion map (page only)")
            M.refresh(); return
        else
            view.leg = math.max(1, math.min(n, view.leg + (d < 0 and -1 or 1)))
        end
        local leg = legs[view.leg]
        local idx = leg and leg.toIdx
        local what = (d < 0 and "Prev" or "Next") .. " Leg: " .. from .. " -> leg " .. view.leg .. "/" .. n
        local cur = route and targetOf(route)
        if generic() or not ctx.selectRouteWaypoint then
            log("strip map: " .. what .. " (page only)")
        elseif not idx then
            log("strip map: " .. what .. " (no end waypoint in the leg list)")
        elseif (auto.legLast or (cur and tostring(cur.id))) == ("WP" .. idx .. ":" .. idx) then   -- v1.30: a click not answered yet counts
            log("strip map: " .. what .. ", WP" .. idx .. " already the " .. CREW() .. "'s target")
        else
            local ok, sent, why = pcall(ctx.selectRouteWaypoint, idx)
            log("strip map: " .. what .. ", " .. CREW() .. " DCT WP" .. idx ..
                ((ok and sent) and " sent" or (" not sent (" .. tostring(ok and (why or "no menu item") or sent) .. ")")))
            if ok and sent then M.legTarget(idx) end   -- v1.30: the strip map's target now; not sent: nothing changes
        end
        M.refresh()
    end

    -- v1.20: the leg keys; with the window hidden they open it (no step)
    function M.keyStep(d)
        if hidden then M.show() return end
        M.step(d)
    end

    -- v1.20: options panel (StripMapOptions.lua) in place of the picture
    function M.optionsAvailable()
        return optBox ~= nil and lfs.attributes(ctx.baseDir .. [[StripMap\StripMapOptions.lua]], "mode") == "file"
    end
    function M.showOptions()
        if not win or hidden or not optBox then return end
        if not opts then
            local make = loadModule("StripMapOptions.lua")
            local ok, o = pcall(function() return make and make(ctx, M, optBox) end)
            if not ok or not o then log("strip map: options panel not available: " .. tostring(o)); return end
            opts = o
        end
        inOptions, destView = true, nil
        pic:setVisible(false); optBox:setVisible(true)
        if destBox then destBox:setVisible(false) end
        if opts.open then pcall(opts.open) end
        M.refresh()
    end
    function M.showMap()
        if opts and opts.close then pcall(opts.close) end
        inOptions, destView = false, nil
        if optBox then optBox:setVisible(false) end
        if destBox then destBox:setVisible(false) end
        if pic then pic:setVisible(true) end
        view.shownFile = nil
        M.refresh()
    end
    function M.inOptions() return inOptions end
    function M.destView() return destView end

    ------------------------------------------------------------
    -- v1.21: the destination list (Divert / Request vectors) in place of the picture
    ------------------------------------------------------------
    local KIND_TAG = { airfield = "AF", farp = "FARP", ship = "ship", carrier = "CV" }
    local function call(fn, ...)
        local ok, a, b = pcall(fn, ...)
        if not ok then log("strip map: vectors engine error: " .. tostring(a)); return nil, "error in the vectors engine (see DCSCrew.log)" end
        return a, b
    end
    function M.openDest(mode)
        if not win or hidden or not destBox then return end
        local why = M.engineWhy()
        if why then build.message = why; M.refresh(); return end
        local E = engine()
        local items, err = call(E.destinations, DEST_MAX)
        if opts and opts.close then pcall(opts.close) end
        inOptions = false
        destView = { mode = mode, step = "dest", page = 1, items = type(items) == "table" and items or {},
                     note = (type(items) ~= "table" or #items == 0) and tostring(err or "Nothing found nearby") or "" }
        vec.note = nil
        pic:setVisible(false); if optBox then optBox:setVisible(false) end
        destBox:setVisible(true)
        log("strip map: " .. mode .. " list, " .. #destView.items .. " destinations")
        M.refresh()
    end
    local function rowsOf(dv) return dv.step == "runway" and dv.runways or dv.items end
    local function destPages(dv) return math.max(1, math.ceil(#rowsOf(dv) / DEST_ROWS)) end
    local function destLine(e)
        local tag = KIND_TAG[e.kind] or tostring(e.kind or "")
        local tail = string.format("  %s %3.0f NM %03.0f%s", tag, tonumber(e.distNm) or 0, (tonumber(e.brg) or 0) % 360,
            (destView.mode == "vectors" and e.atc) and "  ATC" or "")
        local n = math.floor((404 - 8) / 8) - #tail
        local name = tostring(e.name or "?")
        if #name > n then name = name:sub(1, n - 3) .. "..." end
        return name .. tail
    end
    local function runwayLine(r)
        return string.format("Runway %s  (%03.0f)%s", tostring(r.name or "?"), (tonumber(r.hdg) or 0) % 360, r.wind and "  into wind" or "")
    end
    function M.refreshDest()
        local dv = destView
        if not (dv and destBox) then return end
        local rows = rowsOf(dv)
        local title
        if dv.step == "runway" then title = "Runway at " .. tostring(dv.dest.name)
        elseif dv.mode == "divert" then title = "Divert: strip map from here to..."
        else title = "Vectors to final: nearest airfields, FARPs and ships" end
        if destBox.LblDest then
            local n = math.floor((404 - 6) / 7)
            destBox.LblDest:setText(#title > n and (title:sub(1, n - 3) .. "...") or title)
        end
        for r = 1, DEST_ROWS do
            local b = destBox["DestItem" .. r]
            local e = rows[(dv.page - 1) * DEST_ROWS + r]
            if b then
                -- v1.58 (Toni, 31 Dec: clicks missed in the list): only touch a row whose text or
                -- visibility changed. setText / setVisible on every refresh (once a second with Follow)
                -- reset the button's hover / pressed state, so a click across a refresh was lost.
                local text = e and (dv.step == "runway" and runwayLine(e) or destLine(e)) or false
                dv.shown = dv.shown or {}
                if dv.shown[r] ~= text then
                    dv.shown[r] = text
                    if text then b:setText(text); b:setVisible(true) else b:setVisible(false) end
                end
            end
        end
        if destBox.BtnDestMore then
            local more = destPages(dv) > 1
            local text = more and string.format("More... (page %d/%d)", dv.page, destPages(dv)) or false
            dv.shown = dv.shown or {}
            if dv.shown.more ~= text then
                dv.shown.more = text
                destBox.BtnDestMore:setVisible(more)
                if more then destBox.BtnDestMore:setText(text) end
            end
        end
        if destBox.DestInfo then
            local lines = {}
            if dv.note ~= "" then lines[#lines + 1] = dv.note end
            if dv.mode == "vectors" then
                lines[#lines + 1] = contactText() .. (ctx.atcContact and ctx.atcContact() and "" or
                    " - call ATC (comms menu: inbound) to enable vectors")
                lines[#lines + 1] = dv.step == "runway" and "Pick the runway for the three-mile final." or
                    "Pick the destination. ATC = vectors allowed now."
            else
                lines[#lines + 1] = "Pick the destination: the strip map is drawn from your position to it."
            end
            lines[#lines + 1] = "Back returns to the map."
            destBox.DestInfo:setText(table.concat(lines, "\n"))
        end
    end
    function M.destMore()
        if not destView then return end
        destView.page = destView.page % destPages(destView) + 1
        M.refresh()
    end
    local function requestVectors(dest, rwy)
        local E = engine()
        local ok, msg = call(E.request, dest.id, rwy)
        log("strip map: Request vectors " .. tostring(dest.name) .. (rwy and (" rwy " .. rwy) or "") .. " -> " ..
            tostring(ok) .. ", " .. tostring(msg))
        if ok then
            vec.note = msg and tostring(msg) or nil
            vec.noteAt = now()
            M.showMap()
        else
            destView.note = tostring(msg or "Vectors not available")
            M.refresh()
        end
    end
    function M.destRow(r)
        local dv = destView
        if not dv then return end
        local e = rowsOf(dv)[(dv.page - 1) * DEST_ROWS + r]
        if not e then return end
        local E = engine()
        if not E then M.showMap(); return end
        if dv.step == "runway" then return requestVectors(dv.dest, e.name) end
        if dv.mode == "divert" then
            local text, why = call(E.divertText, e.id)
            if type(text) ~= "string" or text == "" then
                dv.note = "No diversion to " .. tostring(e.name) .. ": " .. tostring(why or "?"); M.refresh(); return
            end
            log("strip map: Divert to " .. tostring(e.name) .. " (list)")
            genDiv = true
            M.showMap()
            M.onDivert(text)
            return
        end
        local rw = E.runways and call(E.runways, e.id) or nil
        if type(rw) == "table" and #rw > 0 then
            dv.step, dv.dest, dv.runways, dv.page, dv.note = "runway", e, rw, 1, ""
            M.refresh()
        else
            requestVectors(e, nil)
        end
    end
    -- Request vectors / Cancel vectors
    function M.vectorsButton()
        local E = engine()
        if not E then return end
        if M.vectorsActive() then
            local msg = call(E.cancel)
            vec.note, vec.noteAt = tostring(msg or "Vectors cancelled"), now()
            log("strip map: Cancel vectors -> " .. vec.note)
            M.refresh()
        else
            M.openDest("vectors")
        end
    end
    function M.buildState() return build end
    function M.missionWhy() return missionWhy end

    function M.toggle()
        if hidden then M.show() else M.hide() end
    end

    function M.isHidden() return hidden end

    ------------------------------------------------------------
    -- v1.12: automatic diversion map when the nav target changes
    ------------------------------------------------------------
    local function sameTarget(a, b)
        if not a or not b then return a == b end
        return a.id == b.id and math.sqrt((a.x - b.x) ^ 2 + (a.z - b.z) ^ 2) <= AUTO_MOVE_M
    end
    function M.autoOn() return ctx.config.stripMapAuto ~= false end
    -- v1.27: Prev Leg / Next Leg set the shown leg's end waypoint as the crew's target (M.step); that
    -- change builds no diversion map. v1.30 (Toni, 14 Dec: "remove the requirement to confirm"): no time
    -- window any more. Once the wheel command is sent, M.legTarget makes that waypoint ("WP<n>:<n>", the
    -- route waypoint's place) the strip map's last target at once and drops any pending map, so the crew's
    -- "m,WP<n>:<n>" whenever it comes is the same target. Quick clicks: auto.legQ holds the ids sent, in
    -- order; each crew answer takes its id and those before it off the queue (answers come in order, some
    -- may be skipped) with no map; the last click wins (auto.last = its waypoint from the start). Any other
    -- new target (DCT Waypoint or DCT Marker in the wheel, NEAREST, a pasted or manual waypoint) still gets
    -- the diversion map - the aircraft may be off route, cutting a corner or skipping legs (Toni, 13 Dec) -
    -- and ends the queue. Host and multiplayer client alike: only the wheel command differs
    -- (ctx.selectRouteWaypoint); nothing here depends on how long the crew takes.
    function M.legTarget(idx)
        local id = "WP" .. idx .. ":" .. idx
        local wp
        for _, w in ipairs(route and route.wps or {}) do if w.idx == idx then wp = w; break end end
        auto.legQ = auto.legQ or {}
        auto.legQ[#auto.legQ + 1] = id
        auto.legLast = id
        if wp then auto.last = { id = id, x = wp.x, z = wp.z } end
        auto.seen, auto.pending, auto.dueAt = true, nil, nil
        log("strip map: " .. id .. " is the target now (Prev / Next Leg, no diversion map)")
    end
    local function legAnswer(t)                  -- v1.30: the crew's answer to a Prev / Next Leg click
        local q, id = auto.legQ, t and tostring(t.id)
        if not q or not id then return false end
        if id == auto.legSeen then return true end   -- the same answer resent
        local i
        for k, v in ipairs(q) do if v == id then i = k; break end end
        if not i then return false end
        for _ = 1, i do table.remove(q, 1) end
        auto.legSeen = id
        auto.pending, auto.dueAt = nil, nil
        view.follow = true
        log("strip map: new target " .. id .. " from Prev / Next Leg - route leg shown (no diversion map)")
        if #q == 0 then auto.last, auto.legQ, auto.legSeen, auto.legLast = t, nil, nil, nil end   -- the last click answered
        return true
    end
    local function autoCheck(r)
        local t = targetOf(r)
        if not t then return end
        -- the mission's first target is only remembered when it is a route waypoint (the crew starts on WP1);
        -- v1.48 (Toni, 23 Dec: an "lz" marker picked as the first target drew no map until Divert): a marker,
        -- NEAREST or pasted point picked by the pilot is a new target like any other
        if not auto.seen then
            auto.seen = true
            if tostring(t.id or ""):match("^WP") then auto.last = t; return end
        end
        if not M.autoOn() then auto.last, auto.pending, auto.dueAt = t, nil, nil; return end   -- off: only follow it
        if legAnswer(t) then return end              -- v1.30: Prev / Next Leg's own target, any delay
        if sameTarget(auto.pending or auto.last, t) then return end
        auto.legQ, auto.legSeen, auto.legLast = nil, nil, nil   -- v1.30: another new target: leg answers are over
        auto.pending = t
        auto.dueAt = math.max(now() + BUILD_DELAY, auto.lastAt + AUTO_MIN_S)
    end
    local function autoFire()
        auto.dueAt = nil
        local t = auto.pending
        auto.pending = nil
        if not t or not M.autoOn() or sameTarget(auto.last, t) then return end
        auto.last = t
        if route and route.divActive then
            log("strip map: new target " .. t.id .. " - diversion map already drawn for it")
            return
        end
        auto.lastAt = now()
        pcall(ctx.setFlag, DIV_FLAG(), 2)
        log(string.format("strip map: new target %s (%.0f, %.0f) - diversion map requested (auto, flag %s = 2)", t.id, t.x, t.z, DIV_FLAG()))
    end
    -- Settings button "Auto strip map: On/Off"; returns the Settings text
    function M.toggleAuto()
        ctx.config.stripMapAuto = not M.autoOn()
        ctx.saveConfig()
        if not M.autoOn() then auto.pending, auto.dueAt = nil, nil end
        log("strip map: automatic maps on a new target " .. (M.autoOn() and "on" or "off") .. " (Options), saved")
        return "Automatic strip map on a new nav target: " .. (M.autoOn() and "on" or "off") .. " (saved)"
    end

    ------------------------------------------------------------
    -- hook calls
    ------------------------------------------------------------
    function M.onRoute(text)
        local r = parseRoute(text)
        if #r.wps < 2 then return end
        local changed = (not route) or route.key ~= r.key
        local activeChanged = route and (route.active ~= r.active or route.divActive ~= r.divActive)
        route = r
        if r.active and r.active > 0 then auto.lastWp = r.active end   -- v1.27: last route waypoint steered to
        if activeChanged then view.follow = true end
        if changed then
            log("strip map: route " .. tostring(r.group) .. ", " .. #r.wps .. " waypoints" ..
                (r.source == "mission" and " (from the mission)" or ""))
            pcall(writeCsv)
            if ctx.config.stripMapAutoBuild then buildDueAt = now() + BUILD_DELAY end
        end
        if r.source ~= "mission" then autoCheck(r) end   -- v1.20: no auto diversion maps from the mission
        M.refresh()
    end

    function M.onDivert(text)
        local r = parseRoute(text)
        if #r.wps < 2 then log("strip map: diversion text without two points"); return end
        if not r.theatre and route then r.theatre = route.theatre end
        div = r
        view.follow = true
        M.startBuild("diversion " .. tostring(r.fix or ""), "divert")
    end

    function M.frame()
        local t = now()
        if CK.vis ~= (M.clockWanted() and CK.win ~= false) then M.applyClock() end   -- v1.28: Special page, mission
        if CK.clock then CK.clock.frame() end    -- v1.24: hands, once their position changes (only drawn when shown)
        -- v1.21: vectors ended (landed, cancelled, out of range): the map comes back, the button resets
        if generic() and (win and not hidden) then
            local act = M.vectorsActive() ~= nil
            if vec.was and not act then
                log("strip map: vectors ended")
                if destView and destView.mode == "vectors" then M.showMap() end
                vec.nextRow2 = 0
            end
            vec.was = act
            if vec.note and vec.noteAt and t - vec.noteAt > 10 then vec.note = nil end
            if t >= (vec.nextRow2 or 0) then
                vec.nextRow2 = t + 1
                if not destView and not inOptions and mbox then pcall(layoutRow2, true) end
            end
        end
        if build.state == "sampling" and build.reliefJob then      -- v1.53: relief map, 2 ms a frame
            local okR, done = pcall(build.reliefMod.step, build.reliefJob, 0.002)
            if not okR then
                log("strip map: relief - terrain read error: " .. tostring(done) .. " - map tiles as usual")
                build.reliefJob = nil; M.launchBuild(build.kind)
            elseif done then
                if build.reliefJob.err then log("strip map: relief - " .. build.reliefJob.err .. " - map tiles as usual")
                else build.reliefPath = build.reliefJob.path; M.reliefPlaces(build.reliefJob) end
                build.reliefJob = nil
                build.state, build.message = "starting", build.kind == "divert" and "Folding the map..." or "Building maps..."
                M.launchBuild(build.kind)
            end
        end
        if buildDueAt and t >= buildDueAt then M.startBuild("new route") end
        if auto.dueAt and t >= auto.dueAt then autoFire() end
        -- the helper was started after a failed build: build again with it
        if build.state == "error" and build.python ~= "helper" and route
           and t - (build.helperCheck or 0) >= 2 then
            build.helperCheck = t
            if M.helperAlive() then M.startBuild("StripMap helper started", build.kind) end
        end
        if t - lastPoll >= POLL_S then
            lastPoll = t
            pollBuild()
        end
        -- v1.58: not while the destination list is open (nothing in it follows the aircraft; see refreshDest)
        if not hidden and view.follow and not destView and t - lastFollow >= FOLLOW_S then
            lastFollow = t
            M.refresh()
        end
    end

    -- v1.20: the player changed aircraft / slot. A route read from the mission belongs to the
    -- old unit: forget it and read the new one if the window is open. Crew routes are kept
    -- (the crew script sends its own after its rescan).
    function M.slotChange()
        if route and route.source == "mission" then
            M.missionStart()
            log("strip map: slot change - mission route dropped")
        end
        missionWhy = nil
        if not hidden then
            if generic() then M.startBuild("slot change") else M.refresh() end
        end
    end

    function M.missionStart()
        CK.inMission = true                          -- v1.28 (ctx.inMission, when given, decides)
        if CK.clock then CK.clock.reset("mission start") end
        route, buildDueAt, missionWhy = nil, nil, nil
        build.state, build.message, build.id, build.runId = "idle", "", nil, nil
        legs = {}
        div, divLeg, queued = nil, nil, {}
        auto = { last = nil, pending = nil, dueAt = nil, lastAt = -1e9 }
        view.leg, view.follow, view.shownFile, view.div = 1, true, nil, false
        build.tilesPath, build.tilesForced = nil, nil
    end

    function M.missionStop()
        CK.inMission = false
        pcall(M.ensureHelper, "mission stop")       -- v1.36: back in the menu os.execute may work
        if CK.clock then CK.clock.reset("mission stop") end
        buildDueAt, auto.dueAt, auto.pending = nil, nil, nil
        M.hide()
        if CK.win and CK.vis then                    -- v1.28: the clock window goes too (the setting stays)
            CK.win:setVisible(false); CK.vis = false
            log("strip map: clock window hidden (mission stop)")
        end
    end

    -- v1.02 reload: the window goes away for good (the new core makes its own)
    function M.destroy()
        buildDueAt = nil
        if win then
            pcall(M.hide)
            pcall(win.setVisible, win, false)
            if win.kill then pcall(win.kill, win) end
        end
        win = false
        if CK.win then                               -- v1.28
            pcall(CK.win.setVisible, CK.win, false)
            if CK.win.kill then pcall(CK.win.kill, CK.win) end
        end
        CK.win, CK.vis, CK.clock, CK.box = false, false, nil, nil
    end

    -- for tests and the log
    function M.state() return { route = route, build = build, view = view, legs = legs, div = div, divLeg = divLeg, auto = auto, queued = queued,
        destView = destView, genDiv = genDiv, vec = vec,
        missionWhy = missionWhy, inOptions = inOptions, generic = generic(), win = win, opts = opts,
        clock = CK.clock and CK.clock.state() or nil, clockShown = M.clockShown(), winH = M.winH(),
        clockWin = CK.vis, clockMade = CK.win and true or false, clockPanel = M.clockPanel(), clockW = M.clockW() } end

    -- v1.58 (Toni, 31 Dec): Saved Games\DCS\DCSCrew\Maps (and StripMap) at DCS start, so map files can go
    -- in before the first strip map is built
    pcall(mkdirs)
    return M
end
