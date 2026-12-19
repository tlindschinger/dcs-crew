----------------------------------------------------------------
-- DCSCrew SA342Viviane.lua  v0.01 (DCSCrew v1.39, Toni 18 Dec 2026)
-- Gazelle Viviane heading probe: LOG ONLY, no crew action, no voice, no text.
-- Purpose: find out whether the Viviane sight's bearing can be read, for a later
-- "Follow Viviane" item in the Hover menu.
--
-- The TV display's indicator id is not known, so list_indication(0..20) is scanned
-- (every SCAN_S s until found) for the TV strings: W_hgisement / B_hgisement
-- (relative bearing, e.g. "D045") and W_caz / B_caz. The first scan of each mission
-- logs which ids hold any text (their first element names). When an id holds the TV
-- strings it is kept for the mission ("TV display found at list_indication(N)").
-- "Viviane on" = that indicator shows the TV strings. From then on, for RUN_S s
-- (2 min), its text is logged once a second, plus each change (at most every
-- CHANGE_S s). Off and on again starts a new 2 min. Config: vivianeIndication (fix
-- the id), vivianeProbe = false (off).
-- Hooks/GUI environment (sandbox): list_indication only, nothing in the mission.
--
-- make(ctx) -> V. ctx: log, now, config, Export (table or function).
-- V.frame() - every frame in the Gazelle; V.missionStart(); V.missionStop();
-- V.parse(text) -> { name = value }; V.compact(text) -> "name=value; ...".
-- NOT TESTED IN DCS. ASSUMED: the TV page is one list_indication id in 0..20 and
-- its element names contain "hgisement" or "_caz" (Toni, 18 Dec).
----------------------------------------------------------------
return function(ctx)
    local V = { VERSION = "0.01" }
    local cfg = ctx.config or {}
    local SCAN_S, LOG_S, RUN_S, CHANGE_S, MAX_LEN = 5, 1, 120, 0.1, 600
    local PREFIX = "Gazelle: viviane probe: "
    local st

    local function log(m) pcall(ctx.log, PREFIX .. tostring(m)) end
    local function now() local ok, t = pcall(ctx.now); return ok and tonumber(t) or 0 end
    local function E()
        local Ex = ctx.Export
        if type(Ex) == "function" then local ok, t = pcall(Ex); Ex = ok and t or nil end
        return type(Ex) == "table" and Ex or nil
    end
    local function get(i)
        local Ex = E()
        local fn = (Ex and type(Ex.list_indication) == "function" and Ex.list_indication)
            or (type(list_indication) == "function" and list_indication) or nil
        if not fn then return nil end
        local ok, s = pcall(fn, i)
        return (ok and type(s) == "string" and s ~= "") and s or nil
    end

    -- list_indication text -> { name = value } (blocks "-----\nname\nvalue\n")
    function V.parse(s)
        local t, order = {}, {}
        if type(s) ~= "string" then return t, order end
        for name, val in s:gmatch("%-%-%-+\n([^\n]+)\n([^\n]*)") do
            if t[name] == nil then order[#order + 1] = name end
            t[name] = val
        end
        return t, order
    end
    -- the TV strings first, then the rest: "W_hgisement=D045; W_caz=123; ..."
    function V.compact(s)
        local t, order = V.parse(s)
        local first, rest = {}, {}
        for _, n in ipairs(order) do
            local item = n .. "=" .. tostring(t[n])
            if n:find("hgisement", 1, true) or n:find("_caz", 1, true) then first[#first + 1] = item
            else rest[#rest + 1] = item end
        end
        local out = table.concat(first, "; ")
        if #rest > 0 then out = out .. (out ~= "" and " | " or "") .. table.concat(rest, "; ") end
        if out == "" then out = (s or ""):gsub("\n", " / ") end
        if #out > MAX_LEN then out = out:sub(1, MAX_LEN) .. " ..." end
        return out
    end
    local function isTV(s)
        return type(s) == "string" and (s:find("hgisement", 1, true) ~= nil or s:find("_caz", 1, true) ~= nil)
    end

    function V.reset()
        st = { idx = tonumber(cfg.vivianeIndication), scanAt = -1e9, scanned = false,
               on = false, onAt = nil, logAt = -1e9, changeAt = -1e9, last = nil, doneLogged = false }
        V.idx = st.idx
    end
    V.reset()
    if st.idx then log("indicator fixed by config: list_indication(" .. st.idx .. ")") end

    local function scan(t)
        st.scanAt = t
        local seen = {}
        for i = 0, 20 do
            local s = get(i)
            if s then
                if isTV(s) then
                    st.idx, V.idx = i, i
                    log("TV display found at list_indication(" .. i .. ")")
                    return true
                end
                if not st.scanned then
                    local _, order = V.parse(s)
                    seen[#seen + 1] = i .. " (" .. table.concat({ order[1] or "?", order[2], order[3] }, ", ") .. ")"
                end
            end
        end
        if not st.scanned then
            st.scanned = true
            log("scan 0..20: no TV strings yet (switch the Viviane on); ids with text: " ..
                (#seen > 0 and table.concat(seen, "; ") or "none"))
        end
        return false
    end

    function V.frame()
        if cfg.vivianeProbe == false then return end
        local t = now()
        if not st.idx then
            if t - st.scanAt < SCAN_S then return end
            if not scan(t) then return end
        end
        if t - st.changeAt < CHANGE_S then return end
        st.changeAt = t
        local s = get(st.idx)
        local on = isTV(s)
        if on and not st.on then
            st.on, st.onAt, st.logAt, st.last, st.doneLogged = true, t, -1e9, nil, false
            log("Viviane on (list_indication(" .. st.idx .. ")) - logging for " .. RUN_S .. " s")
        elseif not on and st.on then
            st.on = false
            log("Viviane off (no TV strings at list_indication(" .. st.idx .. "))")
            return
        end
        if not st.on then
            -- the other page may sit on another id: look again now and then (not with a config id)
            if not cfg.vivianeIndication and t - st.scanAt >= SCAN_S then
                local old = st.idx
                st.idx = nil
                if not scan(t) then st.idx, V.idx = old, old end
            end
            return
        end
        if t - st.onAt > RUN_S then
            if not st.doneLogged then
                st.doneLogged = true
                log(RUN_S .. " s done - switch the Viviane off and on for another run")
            end
            return
        end
        local c = V.compact(s)
        if c ~= st.last then
            st.last, st.logAt = c, t
            log(string.format("t+%.1f change: %s", t - st.onAt, c))
        elseif t - st.logAt >= LOG_S then
            st.logAt = t
            log(string.format("t+%.1f: %s", t - st.onAt, c))
        end
    end

    function V.missionStart() V.reset() end
    function V.missionStop() V.reset() end
    return V
end
