----------------------------------------------------------------
-- DCSCrew SA342Viviane.lua  v0.03 (DCSCrew v1.41; v0.02 v1.40, Toni 19 Dec 2026; v0.01 v1.39)
-- v0.03 (Toni's v1.40 test, 19 Dec: SA342L then SA342M in one mission): the SA342M part stopped after 20 s - a
--   new run needed 30 s without changes, and the Viviane kept moving things. Now a change after a run starts a new
--   run at once, and a new model (LoGetSelfData().Name, read every 5 s) is logged and starts a new run.
--   From the Gazelle's own cockpit files (Toni's install, 19 Dec): 218 = ArtVisVhfDop, the ADI source selector
--   (FLIGHT_CONTROLS device 9, command 3007; 0 ART, 0.33 VIS = the sight, 0.66 VHF, 0.99 DOP); 118 / 119 =
--   HA_barre_Verticale / Horizontale, the ADI bars (-1..1); 594 / 595 = PCB_stick, the sight control stick;
--   548-553 = the pilot / copilot mic lamp (they follow the head - not the sight). 118 / 119 move on their own,
--   so v0.02 left them out: now WATCH args are logged with every change, whatever moved at the start.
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
-- the id), vivianeProbe = true (v1.43: on; off by default - the data for Follow Viviane / Athos is in).
-- Hooks/GUI environment (sandbox): list_indication only, nothing in the mission.
--
-- v0.02 (Toni's v1.39 test: one "ids with text: none" line at spawn, then nothing; the SA342M has the Viviane,
-- the SA342L the Athos periscope sight - an optical sight, probably no text page):
--   * logs once which list_indication readers exist (Export.list_indication, the global, and
--     net.dostring_in("export", ...)); if the direct ones give no text but "export" does, it switches to it;
--   * the id summary (ids with text and their first names) every SUM_S = 30 s for the first SUM_FOR_S = 3 min;
--   * each id whose text changes: its first 300 characters (one id at most every 5 s, MAX_CHG lines a mission);
--   * cockpit arguments 0..3000 (ctx.argument), once a second: those that changed by more than 0.01 since the
--     last sample, for ARG_RUN_S = 2 min after the first change (a new run after 30 s quiet). Arguments that
--     move in the first 10 s (gauges, rotor) are left out. So slewing the Athos / Viviane, or turning the ADI
--     selector to CAM, shows which argument holds the bearing / the bars;
--   * the model (LoGetSelfData().Name): SA342M = Viviane, SA342L = Athos.
-- make(ctx) -> V. ctx: log, now, config, Export (table or function), argument(n), dostring(state, code).
-- V.frame() - every frame in the Gazelle; V.missionStart(); V.missionStop();
-- V.parse(text) -> { name = value }; V.compact(text) -> "name=value; ...".
-- NOT TESTED IN DCS. ASSUMED: the TV page is one list_indication id in 0..20 and
-- its element names contain "hgisement" or "_caz" (Toni, 18 Dec).
----------------------------------------------------------------
return function(ctx)
    local V = { VERSION = "0.03" }
    local cfg = ctx.config or {}
    local SCAN_S, LOG_S, RUN_S, CHANGE_S, MAX_LEN = 5, 1, 120, 0.1, 600
    local SUM_S, SUM_FOR_S, CHG_S, CHG_LEN, MAX_CHG = 30, 180, 5, 300, 150          -- v0.02
    local WATCH = { [118] = "VerBar", [119] = "HorBar", [218] = "ADI source", [594] = "stick H", [595] = "stick V" }   -- v0.03
    local IGNORE = { [548] = true, [549] = true, [550] = true, [551] = true, [552] = true, [553] = true }   -- v0.03: mic lamps
    local ARG_MAX, ARG_STEP, ARG_BASE_S, ARG_RUN_S, ARG_QUIET_S, ARG_EPS, ARG_ITEMS = 3000, 1, 10, 120, 0, 0.01, 40   -- v0.03: quiet 0 (was 30)
    local PREFIX = "Gazelle: viviane probe: "
    local st

    local function log(m) pcall(ctx.log, PREFIX .. tostring(m)) end
    local function now() local ok, t = pcall(ctx.now); return ok and tonumber(t) or 0 end
    local function E()
        local Ex = ctx.Export
        if type(Ex) == "function" then local ok, t = pcall(Ex); Ex = ok and t or nil end
        return type(Ex) == "table" and Ex or nil
    end
    local function direct(i)
        local Ex = E()
        local fn = (Ex and type(Ex.list_indication) == "function" and Ex.list_indication)
            or (type(list_indication) == "function" and list_indication) or nil
        if not fn then return nil end
        local ok, s = pcall(fn, i)
        return (ok and type(s) == "string" and s ~= "") and s or nil
    end
    -- v0.02: the fallback reader, the export state
    local function dostr(state, code)
        local f = ctx.dostring
        if type(f) ~= "function" then
            local n = rawget(_G, "net")
            if type(n) == "table" and type(n.dostring_in) == "function" then f = n.dostring_in end
        end
        if not f then return nil, "no net.dostring_in" end
        local ok, res, success = pcall(f, state, code)
        if not ok or success == false then return nil, tostring(res) end
        return res
    end
    local function viaExport(i)
        local s = dostr("export", "local f = rawget(_G, 'list_indication'); return f and f(" .. tonumber(i) .. ") or ''")
        return (type(s) == "string" and s ~= "") and s or nil
    end
    local function get(i)
        if st and st.useExport then return viaExport(i) end
        return direct(i)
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
               on = false, onAt = nil, logAt = -1e9, changeAt = -1e9, last = nil, doneLogged = false,
               -- v0.02
               t0 = nil, readersLogged = false, useExport = false, sumAt = -1e9, texts = {}, chgAt = {}, nChg = 0,
               argAt = -1e9, args = nil, noisy = {}, argRunAt = nil, argLastChange = -1e9, modelLogged = false }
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

    -- v0.02: which readers exist (once a mission); switch to "export" if only it gives text
    local function readers()
        st.readersLogged = true
        local Ex = E()
        local nd, ne, firstE = 0, 0, nil
        for i = 0, 20 do
            if direct(i) then nd = nd + 1 end
            if viaExport(i) then ne = ne + 1; firstE = firstE or i end
        end
        local _, why = dostr("export", "return 'ok'")
        log(string.format("readers: Export.list_indication %s, global list_indication %s, net.dostring_in('export') %s;" ..
            " ids with text now: direct %d, export %d",
            (Ex and type(Ex.list_indication) == "function") and "yes" or "no",
            type(rawget(_G, "list_indication")) == "function" and "yes" or "no",
            why and ("no (" .. tostring(why) .. ")") or "yes", nd, ne))
        if nd == 0 and ne > 0 then
            st.useExport = true
            log("using net.dostring_in('export') to read the indicators (the direct reader gives no text)")
        end
    end
    local function model()
        local Ex = E()
        local ok, d = pcall(function() return Ex and Ex.LoGetSelfData and Ex.LoGetSelfData() end)
        local name = ok and type(d) == "table" and tostring(d.Name or "") or ""
        st.modelLogged, st.modelAt = true, now()
        if name == st.model then return end
        st.model = name
        local sight = (name == "SA342L" and "the Athos periscope sight")
            or (name == "SA342M" and "the Viviane") or "the sight (model not known)"
        log("model " .. (name ~= "" and name or "?") .. ": watching " .. sight ..
            " - indicators (list_indication) and cockpit arguments 0.." .. ARG_MAX)
    end
    -- v0.02: the id summary every SUM_S s for SUM_FOR_S s; any id whose text changes (first CHG_LEN characters)
    local function indicators(t)
        local summary = t - st.t0 <= SUM_FOR_S and t - st.sumAt >= SUM_S
        if summary then st.sumAt = t end
        local seen = {}
        for i = 0, 20 do
            local s = get(i) or ""
            if summary and s ~= "" then
                local _, order = V.parse(s)
                seen[#seen + 1] = i .. " (" .. table.concat({ order[1] or "?", order[2], order[3] }, ", ") .. ")"
            end
            local old = st.texts[i]
            if old ~= nil and s ~= old and st.nChg < MAX_CHG and t - (st.chgAt[i] or -1e9) >= CHG_S then
                st.chgAt[i], st.nChg = t, st.nChg + 1
                local c = s:gsub("\n", " / ")
                log(string.format("t+%.0f list_indication(%d) changed: %s%s", t - st.t0, i,
                    c ~= "" and c:sub(1, CHG_LEN) or "(empty)", #c > CHG_LEN and " ..." or ""))
                if st.nChg == MAX_CHG then log(MAX_CHG .. " change lines - no more this mission") end
            end
            st.texts[i] = s
        end
        if summary then
            log(string.format("t+%.0f ids with text: %s", t - st.t0, #seen > 0 and table.concat(seen, "; ") or "none"))
        end
    end
    -- v0.02: cockpit arguments that moved (ctx.argument; the gauges moving in the first ARG_BASE_S s are left out)
    local function arguments(t)
        if type(ctx.argument) ~= "function" or t - st.argAt < ARG_STEP then return end
        st.argAt = t
        local cur = {}
        for n = 0, ARG_MAX do
            local ok, v = pcall(ctx.argument, n)
            if ok and type(v) == "number" then cur[n] = v end
        end
        local prev = st.args
        st.args = cur
        if not prev then return end
        local base = t - st.t0 <= ARG_BASE_S
        local moved = {}
        for n = 0, ARG_MAX do
            local a, b = prev[n], cur[n]
            if a and b and math.abs(b - a) > ARG_EPS and not IGNORE[n] then
                if WATCH[n] and not base then moved[#moved + 1] = n           -- v0.03: always
                elseif base then st.noisy[n] = true
                elseif not st.noisy[n] then moved[#moved + 1] = n end
            end
        end
        if base then
            if t - st.t0 + ARG_STEP > ARG_BASE_S then
                local nn = 0
                for _ in pairs(st.noisy) do nn = nn + 1 end
                log(string.format("arguments: %d move on their own (left out); watching the others", nn))
            end
            return
        end
        if #moved == 0 then return end
        if st.argRunAt and t - st.argRunAt > ARG_RUN_S then
            if t - st.argLastChange < ARG_QUIET_S then st.argLastChange = t; return end
            st.argRunAt = nil
        end
        st.argLastChange = t
        if not st.argRunAt then
            st.argRunAt = t
            log("arguments: first change - logging changes for " .. ARG_RUN_S .. " s")
        end
        local items = {}
        for k = 1, math.min(#moved, ARG_ITEMS) do
            local n = moved[k]
            items[k] = string.format("%d%s=%.3f (was %.3f)", n, WATCH[n] and ("[" .. WATCH[n] .. "]") or "", cur[n], prev[n])
        end
        log(string.format("t+%.0f arguments: %s%s", t - st.t0, table.concat(items, "; "),
            #moved > ARG_ITEMS and string.format(" ... (%d more)", #moved - ARG_ITEMS) or ""))
    end

    function V.frame()
        if cfg.vivianeProbe ~= true then return end   -- v1.43: off unless vivianeProbe = true (the data for Follow is in)
        local t = now()
        -- v0.02
        if not st.t0 then st.t0 = t end
        if not st.readersLogged then readers() end
        if not st.modelLogged then model()
        elseif t - (st.modelAt or -1e9) >= 5 then             -- v0.03: another Gazelle in the same mission
            local old = st.model
            model()
            if st.model ~= old then
                st.argRunAt, st.argLastChange = nil, -1e9
                log("new model - a new run of argument changes starts with the next change")
            else
                st.modelLogged = true
            end
        end
        indicators(t)
        arguments(t)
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
