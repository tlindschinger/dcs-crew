----------------------------------------------------------------
-- SpecialPage.lua  v1.2 (DCSCrew v1.40: page = default at mission start; v1.1 v1.24: crew check boxes; v1.0 v1.23)
-- The hook side of DCS Options > Special > DCSCrew: reads the page and keeps
-- Config\DCSCrewConfig.lua in step with it. The settings are listed in SpecialDefs.lua.
--
-- How the two stay in step (config.specialPage = { page = {}, cfg = {} }: the last page
-- value and the last config value seen for each option):
--   * first run (no specialPage yet): both are set to the config's values. The page's
--     defaults come from DCSCrewConfig.lua too (Options\optionsDb.lua), so this is the
--     one-time migration of the keys; a value already changed on the page then wins.
--   * a page value that differs from the last one seen: changed on the page -> it is
--     checked (key names as in the crew window) and written to the config. From then on
--     the page is the source of truth.
--   * else a config value that differs from the last one seen: changed in the crew
--     window's Settings boxes (or the strip map) -> written to the page.
--   * v1.40 (Toni's v1.39 test, 19 Dec: stopwatch shown at spawn with Clock: Hidden on the page): when the
--     page can't be written (Options.Data has no setPlugin - Toni's DCS - or the write fails), an in-game change can't reach the
--     page and the page never "changed" again, so it lost for good. Now the page is the default at each
--     mission start (S.missionStart(), and when the hook loads): any page value that differs from the config
--     is applied at the first sync; in-game changes then last for that flight. Logged per entry.
-- Called from the core every 2 s in a mission (and at mission load).
--
-- ASSUMED (not tested in DCS):
--   * require("Options.Data") works in the hooks (GUI) state, and getPlugin("DCSCrew", name)
--     gives the page's current value (the DCS-ROLEX hook reads its page this way; l.38);
--   * setPlugin("DCSCrew", name, value) + saveChanges() write a value to the page and
--     Saved Games\DCS\Config\options.lua (fdsprod/twitch2dcs does this; l.44, l.147).
--     If they fail, the config keeps the value and the page shows the old one (logged once).
----------------------------------------------------------------
return function(ctx)
    local log = ctx.log or function() end
    local D = ctx.defs or dofile(ctx.defsPath)
    local OD = ctx.optionsData
    if OD == nil then
        local ok, m = pcall(require, "Options.Data")       -- ASSUMED (see the header)
        OD = ok and type(m) == "table" and m or false
    end
    local S = { D = D, version = "1.2" }
    local ix = D.index()
    local noData, pushFailLogged = false, false
    local atStart = true          -- v1.40: the next sync is a mission start (also the first one after loading)
    function S.missionStart() atStart = true end

    local function getPage(key)
        local ok, v = pcall(OD.getPlugin, D.PLUGIN, key)
        if ok and v ~= nil then return tostring(v) end
        return nil
    end
    local function setPage(key, v)
        if type(OD.setPlugin) ~= "function" then return false, "no setPlugin" end
        if ix[key] and (ix[key].kind == "crew" or (ix[key].kind == "calls" and ix[key].call.check)) then
            v = (v == "true")                                   -- v1.24: a check box holds a boolean (v1.37: call boxes too)
        end
        local ok, err = pcall(OD.setPlugin, D.PLUGIN, key, v)    -- ASSUMED (see the header)
        return ok, err
    end

    local function label(e, key)
        if e.kind == "cell" then return e.row.label .. " " .. e.col.label end
        if e.kind == "tile" then return "map tiles " .. D.terrainLabel(e.id) end
        if e.kind == "folder" then return "second maps folder" end
        if e.kind == "units" then return "units (aircraft without a crew)" end
        if e.kind == "crew" then return "crew on " .. e.crew.label end    -- v1.24
        if e.kind == "xhair" then return "F10 point key" end
        if e.kind == "clockkey" then return "strip map clock key" end          -- v1.24
        if e.kind == "clockshow" then return "strip map clock" end
        if e.kind == "clockshowkey" then return "Show/Hide Stopwatch key" end   -- v1.49
        if e.kind == "headkey" then return "head select key" end              -- v1.43
        if e.kind == "calls" then return e.call.label end                       -- v1.37
        return key
    end
    local function cfgValue(store, e)
        if e.kind == "cell" then return D.get(store, e.row, e.col) end
        if e.kind == "tile" then return D.tile(store, e.id) end
        if e.kind == "units" then return D.units(store) end
        if e.kind == "crew" then return D.crewOn(store, e.crew) end      -- v1.24
        if e.kind == "xhair" then return D.xhair(store) end
        if e.kind == "clockkey" then return D.clockKey(store) end              -- v1.24
        if e.kind == "clockshow" then return D.clockShow(store) end
        if e.kind == "clockshowkey" then return D.clockShowKey(store) end   -- v1.49
        if e.kind == "headkey" then return D.head(store) end                   -- v1.43
        if e.kind == "calls" then return e.call.get(store) end                  -- v1.37
        return D.mapsFolder(store)
    end
    local CHK = { hotkey = function(v) return ctx.checkHotkey(v) end, nav = function(v) return ctx.checkNavKey(v) end }
    local PROFILE_TYPES = {}
    for _, r in ipairs(D.ROWS) do if r.unitType then PROFILE_TYPES[r.unitType] = true end end

    local function apply(store, e, v)
        if e.kind == "cell" then
            local ok, why = D.set(store, e.row, e.col, v, CHK)
            if ok and e.row.kind == "other" and type(store.stripMapKeysByAircraft) == "table" then
                -- own keys of other aircraft types saved in the strip map (v1.20-v1.22): the
                -- page's "Other aircraft" row replaces them
                for t in pairs(store.stripMapKeysByAircraft) do
                    if not PROFILE_TYPES[t] then
                        store.stripMapKeysByAircraft[t] = nil
                        log("Special page: the strip-map keys saved in-game for the " .. tostring(t) ..
                            " are replaced by the Other aircraft row")
                    end
                end
            end
            return ok, why
        end
        if e.kind == "tile" then return D.setTile(store, e.id, v) end
        if e.kind == "units" then return D.setUnits(store, v) end
        if e.kind == "crew" then return D.setCrew(store, e.crew, v) end  -- v1.24
        if e.kind == "xhair" then return D.setXhair(store, v, CHK) end
        if e.kind == "clockkey" then return D.setClockKey(store, v, CHK) end   -- v1.24
        if e.kind == "clockshow" then return D.setClockShow(store, v) end
        if e.kind == "clockshowkey" then return D.setClockShowKey(store, v, CHK) end   -- v1.49
        if e.kind == "headkey" then return D.setHead(store, v, CHK) end        -- v1.43
        if e.kind == "calls" then return e.call.set(store, v) end               -- v1.37
        return D.setMapsFolder(store, v)
    end

    -- returns nil (page not readable) or { keys = true if a key changed, tiles = ..., units = ...,
    -- crew = ... (v1.24: applies from the next mission / aircraft), n = changes }
    function S.sync()
        if not OD or type(OD.getPlugin) ~= "function" then
            if not noData then
                noData = true
                log("Special page: Options.Data not available - DCSCrewConfig.lua stays the only source of the keys")
            end
            return nil
        end
        local store = ctx.store()
        if type(store) ~= "table" then return nil end
        local sp = store.specialPage
        local first = type(sp) ~= "table" or type(sp.page) ~= "table" or type(sp.cfg) ~= "table"
        if first then
            sp = { page = {}, cfg = {} }
            store.specialPage = sp
        end
        local res = { keys = false, tiles = false, units = false, crew = false, n = 0 }
        local dirty, pushed = first, false
        -- v1.40: the page is the default at each mission start. A config value that differs from an
        -- unchanged page value can only come from an in-game change the page didn't take (no setPlugin,
        -- or the write failed): the page's value comes back.
        local restore = atStart
        atStart = false
        for _, key in ipairs(D.keys()) do
            local e = ix[key]
            local cv = cfgValue(store, e)
            if sp.cfg[key] == nil then sp.cfg[key] = cv; dirty = true end
            if sp.page[key] == nil then sp.page[key] = cv; dirty = true end
            local pv = getPage(key)
            local back = restore and pv ~= nil and pv == sp.page[key] and pv ~= cv
            if pv ~= nil and (pv ~= sp.page[key] or back) then
                -- changed on the page: the page wins (v1.40: or a mission start, page not writable)
                sp.page[key] = pv
                dirty = true
                local ok, why = apply(store, e, pv)
                local now = cfgValue(store, e)
                if ok then
                    if now ~= cv then
                        log("Special page: " .. label(e, key) .. " = " .. (now ~= "" and now or "(empty)") ..
                            " (was " .. (cv ~= "" and cv or "empty") .. ")" ..
                            (back and " - the page's value at mission start; the in-game change was for one flight" or ""))
                        res.n = res.n + 1
                        if e.kind == "cell" or e.kind == "xhair" or e.kind == "clockkey" or e.kind == "headkey" or e.kind == "clockshowkey" then res.keys = true
                        elseif e.kind == "clockshow" then res.clock = true     -- v1.24: the strip map re-reads it
                        elseif e.kind == "units" then res.units = true
                        elseif e.kind == "crew" then res.crew = true   -- from the next mission
                        elseif e.kind == "calls" then res.calls = true          -- v1.37: from the next mission
                        else res.tiles = true end
                    end
                else
                    log("Special page: " .. label(e, key) .. " '" .. pv .. "' - " .. tostring(why) .. "; kept " ..
                        (cv ~= "" and cv or "(empty)"))
                end
                sp.cfg[key] = now
            elseif cv ~= sp.cfg[key] then
                -- changed in-game (crew window / strip map): to the page
                sp.cfg[key] = cv
                dirty = true
                local ok, err = setPage(key, cv)
                if ok then
                    sp.page[key] = cv
                    pushed = true
                elseif not pushFailLogged then
                    pushFailLogged = true
                    log("Special page: could not write " .. key .. " to the page (" .. tostring(err) ..
                        ") - the config keeps the value, the page shows the old one")
                end
            end
        end
        if pushed and type(OD.saveChanges) == "function" then
            local ok, err = pcall(OD.saveChanges)              -- ASSUMED (see the header)
            if not ok then log("Special page: saveChanges: " .. tostring(err)) end
        end
        if first then
            log("Special page: first run - the page starts with the keys from DCSCrewConfig.lua (from now on" ..
                " DCS Options > Special > DCSCrew sets them)")
        end
        if dirty then ctx.saveConfig() end
        return res
    end

    return S
end
