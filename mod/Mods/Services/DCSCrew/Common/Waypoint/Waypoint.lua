----------------------------------------------------------------
-- Common\Waypoint\Waypoint.lua  v1.0 (DCSCrew v1.24) - the hook side of the waypoint box
-- (crew window and strip map) and the F10 crosshair.
--
-- Box (widgets by name in any panel: WptEdit, WptTag, WptCheck, WptUse, WptInfo):
--   paste the F10 Alt+click copy (Ctrl+V) or type lat/long, MGRS or x/z (Coords.lua), pick a tag
--   (None / TGT / IP / LZ / PZ / HOME, the button cycles), Check (or Enter) shows the position,
--   bearing (magnetic; T if no variation) / distance / time from the aircraft; Use sends it:
--     * a crew runs here: to the crew script (DCSCREW_WPT, added in v1.24 to all four scripts)
--       through a_do_script - it becomes an F10 mark with the tag (or the label / "WPT n") and
--       the active marker (Direct to); the crew's route line then moves the strip map;
--     * no crew (any aircraft, strip map from the mission): a diversion strip map from the
--       present position to the point (as the Divert list does).
-- Crosshair (Crosshair.dlg, TheWay-style): a key toggles a small window with a crosshair at the
--   screen centre; Capture reads Export.LoGetCameraPosition() (the F10 view: the map point under
--   the crosshair) and LoGetAltitude(x, z) -> "MARK n" into every box and the crosshair's own
--   info line; Use there works as in the box. Needs own-aircraft export.
--
-- make(ctx) -> WP. ctx: log, now, dir (this folder), config, addClick, lockKeyboard,
--   unlockKeyboard, Export() (the Export table or nil), inServer(code) (nil where we may not),
--   crewOn() -> crew name ("Navigator") when a crew script runs for this aircraft, toCrew(code)
--   -> ok, why, units() -> "metric" / "imperial", stripMap() -> StripMap module or nil,
--   generic() -> true when the strip map is the any-aircraft one, clock() -> seconds of the day
--   (mission time), theatre(), magVar(lat, lon) -> deg east + or nil (v1.24), status(text) (crew window title line), DialogLoader, dxgui, Skin.
--
-- ASSUMED (not tested in DCS; offline stand-ins only):
--   * Export.LoGeoCoordinatesToLoCoordinates(lon, lat) -> { x, z } (Export.lua lists it with the
--     longitude first) and Export.LoLoCoordinatesToGeoCoordinates(x, z) -> { latitude, longitude }
--     (TheWay uses it) work in the hook state; else terrain.convertLatLonToMeters(lat, lon) ->
--     x, z / terrain.convertMetersToLatLon(x, z) -> lat, lon; else coord.LLtoLO / LOtoLL on the
--     server (SP / own server only). The first that answers is kept (chain(), WP.toXZ / WP.toLL);
--   * in the F10 view LoGetCameraPosition().p is the map point at the screen centre (TheWay's
--     crosshair relies on this) and LoGetAltitude(x, z) is the ground height there;
--   * LoGetCameraPosition / LoGetSelfData need LoIsOwnshipExportAllowed() on an MP server;
--   * the Crosshair.dlg window (transparent body, 22 px title bar) shows the map through it, and
--     thin read-only EditBoxes with a red bkg draw the crosshair lines.
----------------------------------------------------------------
return function(ctx)
    local log = ctx.log or function() end
    local C = ctx.Coords or dofile(ctx.dir .. "Coords.lua")
    local WP = { VERSION = "1.0", C = C }
    WP.TAGS = { "None", "TGT", "IP", "LZ", "PZ", "HOME" }
    local MARK_ID0, MARK_IDN = 903000, 904000
    local nWpt, nMark, nId = 0, 0, 0
    local boxes = {}
    local NM, FT = 1852, 0.3048

    local function E() return ctx.Export and ctx.Export() or nil end
    local function exportAllowed()
        local Ex = E()
        if not Ex then return false end
        if Ex.LoIsOwnshipExportAllowed then
            local ok, v = pcall(Ex.LoIsOwnshipExportAllowed)
            if ok and v == false then return false end
        end
        return true
    end
    local function okLL(lat, lon)
        lat, lon = tonumber(lat), tonumber(lon)
        if not (lat and lon) or math.abs(lat) > 90 or math.abs(lon) > 180 then return nil end
        return lat, lon
    end
    local function okXZ(x, z)
        x, z = tonumber(x), tonumber(z)
        if not (x and z) or x ~= x or z ~= z or math.abs(x) > 5e6 or math.abs(z) > 5e6 then return nil end
        return x, z
    end
    local terrainMod
    local function terrain()
        if terrainMod == nil then
            local ok, T = pcall(require, "terrain")
            terrainMod = (ok and type(T) == "table") and T or false
        end
        return terrainMod or nil
    end
    local function server(code)
        if not ctx.inServer then return nil end
        local ok, r = pcall(ctx.inServer, code)
        return ok and r or nil
    end

    -- the first way that answers is kept (logged once)
    local function chain(name, ways)
        local chosen
        return function(a, b)
            if chosen then
                local ok, p, q = pcall(chosen[2], a, b)
                if ok and p then return p, q end
            end
            for _, w in ipairs(ways) do
                local ok, p, q = pcall(w[2], a, b)
                if ok and p then
                    if chosen ~= w then log("waypoint: " .. name .. " from " .. w[1]) end
                    chosen = w
                    return p, q
                end
            end
            return nil
        end
    end
    WP.toXZ = chain("x/z", {
        { "Export.LoGeoCoordinatesToLoCoordinates", function(lat, lon)
            local Ex = E()
            if not (Ex and Ex.LoGeoCoordinatesToLoCoordinates) then return nil end
            local t = Ex.LoGeoCoordinatesToLoCoordinates(lon, lat)     -- ASSUMED: longitude first
            if type(t) == "table" then return okXZ(t.x, t.z) end
        end },
        { "terrain.convertLatLonToMeters", function(lat, lon)
            local T = terrain()
            if not (T and T.convertLatLonToMeters) then return nil end
            return okXZ(T.convertLatLonToMeters(lat, lon))              -- ASSUMED: -> x, z
        end },
        { "coord.LLtoLO (server)", function(lat, lon)
            local r = server(string.format("local p = coord.LLtoLO(%.8f, %.8f, 0) return string.format('%%.1f,%%.1f', p.x, p.z)", lat, lon))
            local x, z = tostring(r or ""):match("^(%-?[%d%.]+),(%-?[%d%.]+)$")
            return okXZ(x, z)
        end },
    })
    WP.toLL = chain("lat/long", {
        { "Export.LoLoCoordinatesToGeoCoordinates", function(x, z)
            local Ex = E()
            local f = Ex and (Ex.LoLoCoordinatesToGeoCoordinates or Ex.LoCoordsToLatLong)
            if not f then return nil end
            local t = f(x, z)
            if type(t) == "table" then return okLL(t.latitude or t.lat, t.longitude or t.lon) end
        end },
        { "terrain.convertMetersToLatLon", function(x, z)
            local T = terrain()
            if not (T and T.convertMetersToLatLon) then return nil end
            return okLL(T.convertMetersToLatLon(x, z))
        end },
        { "coord.LOtoLL (server)", function(x, z)
            local r = server(string.format("local a, b = coord.LOtoLL({x = %.1f, y = 0, z = %.1f}) return string.format('%%.7f,%%.7f', a, b)", x, z))
            local a, b = tostring(r or ""):match("^(%-?[%d%.]+),(%-?[%d%.]+)$")
            return okLL(a, b)
        end },
    })
    function WP.ground(x, z)
        local Ex = E()
        if Ex and Ex.LoGetAltitude then
            local ok, h = pcall(Ex.LoGetAltitude, x, z)
            if ok and tonumber(h) then return tonumber(h) end
        end
        local T = terrain()
        if T and T.GetHeight then
            local ok, h = pcall(T.GetHeight, x, z)
            if ok and tonumber(h) then return tonumber(h) end
        end
        return nil
    end

    -- own aircraft: { x, z, y, lat, lon, gs (m/s) } or nil
    function WP.self()
        local Ex = E()
        if not (Ex and Ex.LoGetSelfData) or not exportAllowed() then return nil end
        local ok, d = pcall(Ex.LoGetSelfData)
        if not ok or type(d) ~= "table" or type(d.Position) ~= "table" then return nil end
        local s = { x = d.Position.x, z = d.Position.z, y = d.Position.y }
        if type(d.LatLongAlt) == "table" then s.lat, s.lon = okLL(d.LatLongAlt.Lat, d.LatLongAlt.Long) end
        if not s.lat then s.lat, s.lon = WP.toLL(s.x, s.z) end
        if Ex.LoGetVectorVelocity then
            local okV, v = pcall(Ex.LoGetVectorVelocity)
            if okV and type(v) == "table" and v.x and v.z then s.gs = math.sqrt(v.x * v.x + v.z * v.z) end
        end
        return s
    end

    local function metric() return ctx.units and ctx.units() == "metric" end
    local function tagOf(t) if t and t ~= "" and t ~= "None" then return t end end

    -- text + tag -> pv { x, z, y, lat, lon, label, name, tag, src, info } or nil, why
    function WP.check(text, tag)
        local r, why = C.parse(text)
        if not r then return nil, why end
        local pv = { src = r.src, label = r.label, tag = tagOf(tag), mgrs = r.mgrs }
        if r.x then
            pv.x, pv.z = r.x, r.z
            pv.lat, pv.lon = WP.toLL(r.x, r.z)
        else
            pv.lat, pv.lon = r.lat, r.lon
            pv.x, pv.z = WP.toXZ(r.lat, r.lon)
            local hint = WP.hemisphereHint(r.lat, r.lon, pv.x, pv.z)   -- v1.38 e
            if hint then return nil, hint end
            if not pv.x then return nil, "no lat/long conversion on this map here (paste the Metric line)" end
        end
        pv.y = r.elev or WP.ground(pv.x, pv.z) or 0
        pv.name = r.label or ("WPT " .. (nWpt + 1))
        pv.info = WP.infoText(pv)
        return pv
    end

    -- v1.38 e (Toni, 17 Dec: typed W for E on the Caucasus): a point far off the map (no conversion, or
    -- more than 1500 km from the aircraft / x or z beyond 3000 km without one) that lands near with N/S or
    -- E/W swapped -> "W041°50.100' is off this map - did you mean E041°50.100'?"; else nil
    local FAR_M, FAR_XZ = 1500000, 3000000
    local function away(x, z)   -- distance from the aircraft, else from the map origin (m); huge without x
        if not x then return math.huge end
        local me = WP.self()
        if me and me.x then return math.sqrt((x - me.x) ^ 2 + (z - me.z) ^ 2), FAR_M end
        return math.max(math.abs(x), math.abs(z)), FAR_XZ
    end
    local function far(x, z) local d, lim = away(x, z); return d > (lim or 0) end
    function WP.hemisphereHint(lat, lon, x, z)
        if not far(x, z) then return nil end
        local tries = { { lat, -lon, 2 }, { -lat, lon, 1 }, { -lat, -lon, 0 } }
        local t, bestD
        for _, c in ipairs(tries) do     -- the nearest swap that lands on the map
            if (c[3] ~= 2 or lon ~= 0) and (c[3] ~= 1 or lat ~= 0) then
                local fx, fz = WP.toXZ(c[1], c[2])
                if fx and not far(fx, fz) and (not bestD or away(fx, fz) < bestD) then t, bestD = c, away(fx, fz) end
            end
        end
        if not t then return nil end
        local was, want = C.fmtLL(lat, lon), C.fmtLL(t[1], t[2])
        if t[3] > 0 then              -- only the swapped half (2 = longitude, 1 = latitude)
            local a1, a2 = was:match("^(%S+) (%S+)$")
            local b1, b2 = want:match("^(%S+) (%S+)$")
            if a1 then was, want = (t[3] == 2) and a2 or a1, (t[3] == 2) and b2 or b1 end
        end
        return was .. " is off this map - did you mean " .. want .. "?"
    end

    function WP.infoText(pv)
        local m = metric()
        local parts = { pv.name .. (pv.tag and (" (" .. pv.tag .. ")") or "") .. ":" }
        parts[#parts + 1] = pv.lat and C.fmtLL(pv.lat, pv.lon) or string.format("X%.0f Z%.0f", pv.x, pv.z)
        if pv.y then parts[#parts + 1] = m and string.format("%.0f m", pv.y) or string.format("%.0f ft", pv.y / FT) end
        local s = WP.self()
        if s then
            local brg, dist, sym
            if s.lat and pv.lat then brg, dist = C.gcBearingDist(s.lat, s.lon, pv.lat, pv.lon); sym = "T"
            else brg, dist = C.gridBearingDist(s.x, s.z, pv.x, pv.z); sym = "G" end
            -- v1.24 (merge): magnetic, as the rest of the mod (variation at the aircraft, east +,
            -- from the strip map's magvar: DCS magvar module, else the per-map estimate);
            -- true (T) only when no variation is available
            if sym == "T" and ctx.magVar then
                local okV, var = pcall(ctx.magVar, s.lat, s.lon)
                if okV and type(var) == "number" then brg, sym = brg - var, "M" end
            end
            local b = math.floor(brg + 0.5) % 360
            if b == 0 then b = 360 end
            local d = m and string.format("%.1f km", dist / 1000) or string.format("%.1f NM", dist / NM)
            local t = (s.gs and s.gs > 15) and string.format(" %d min", math.floor(dist / s.gs / 60 + 0.5)) or ""
            parts[#parts + 1] = string.format("- %03d°%s %s%s", b, sym, d, t)
        end
        return table.concat(parts, " ")
    end

    -- the diversion text for the any-aircraft strip map (as ATCVectors.divertText)
    local function clean(s) return (tostring(s or ""):gsub("[,\n\r\1]", " ")) end
    function WP.divertText(pv)
        local s = WP.self()
        if not s then return nil, "no own position (export off?)" end
        local t = (ctx.clock and ctx.clock() or 0) % 86400
        local fix = string.format("FIX %02d:%02d", math.floor(t / 3600), math.floor((t % 3600) / 60))
        local gs = (s.gs or 0) * 3600 / NM
        local lines = { "g,Divert" }
        local th = ctx.theatre and ctx.theatre()
        if th then lines[#lines + 1] = "t," .. clean(th) end
        lines[#lines + 1] = "f," .. fix
        lines[#lines + 1] = string.format("w,1,%.0f,%.0f,%.6f,%.6f,%.0f,0,%s", s.x, s.z, s.lat or 0, s.lon or 0, s.y or 0, fix)
        lines[#lines + 1] = string.format("w,2,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s", pv.x, pv.z, pv.lat or 0, pv.lon or 0,
            pv.y or 0, gs >= 40 and gs or 0, clean(pv.tag or pv.name):sub(1, 24))
        return table.concat(lines, "\n")
    end

    function WP.crewCode(pv, idx)
        local text = pv.tag or pv.name
        return string.format(
            "local e = { id = world.event.S_EVENT_MARK_ADDED, idx = %d, text = %q, wptTag = %s, wptLabel = %s, " ..
            "pos = { x = %.1f, y = %.1f, z = %.1f }, coalition = -1, groupID = -1, time = timer.getTime() } " ..
            "for _, f in pairs(DCSCREW_WPT or {}) do pcall(f, e) end",
            idx, text, pv.tag and string.format("%q", pv.tag) or "nil", pv.label and string.format("%q", pv.label) or "nil",
            pv.x, pv.y or 0, pv.z)
    end

    -- send a checked point: -> message
    function WP.use(pv)
        if not pv or not pv.x then return "Nothing to use - Check first" end
        if not pv.label and pv.name == ("WPT " .. (nWpt + 1)) then nWpt = nWpt + 1 end
        local what = pv.name
        if pv.tag and pv.name:upper():sub(1, #pv.tag) ~= pv.tag then what = pv.tag .. " " .. pv.name end
        local crew = ctx.crewOn and ctx.crewOn()
        if crew then
            nId = nId % (MARK_IDN - MARK_ID0) + 1
            local ok, why = ctx.toCrew(WP.crewCode(pv, MARK_ID0 + nId))
            if ok then
                log(string.format("waypoint: %s to the %s (x %.0f z %.0f, %s)", what, crew, pv.x, pv.z, pv.src or "?"))
                local sm = ctx.stripMap and ctx.stripMap()   -- v1.26: and the diversion strip map
                if sm and sm.crewDivertFor then pcall(sm.crewDivertFor, what) end
                return "Direct to " .. what .. " - sent to the " .. crew, true
            end
            log("waypoint: could not reach the crew script: " .. tostring(why))
        end
        local sm = ctx.stripMap and ctx.stripMap()
        if sm and sm.onDivert then
            local text, why = WP.divertText(pv)
            if not text then return "No strip map to " .. what .. ": " .. tostring(why) end
            log("waypoint: strip-map diversion to " .. what)
            if sm.wptDivert then sm.wptDivert(text)
            else pcall(sm.showMap); sm.onDivert(text) end
            return "Strip map: diversion to " .. what, true
        end
        return "No crew and no strip map for this aircraft"
    end

    ------------------------------------------------------------
    -- the boxes
    ------------------------------------------------------------
    local function set(w, text) if w and w.setText then pcall(w.setText, w, text) end end
    local function get(w)
        if not (w and w.getText) then return "" end
        local ok, t = pcall(w.getText, w)
        return ok and tostring(t or "") or ""
    end
    local function say(b, msg)
        set(b.c.WptInfo or b.c.XhInfo, msg)
        if ctx.status and b.where == "crew" then pcall(ctx.status, msg) end
    end

    function WP.boxCheck(b, text)
        text = text or get(b.c.WptEdit)
        local pv, why = WP.check(text, WP.TAGS[b.tag])
        b.pv, b.pvText, b.pvTag = pv, text, b.tag
        if not pv then say(b, "No position: " .. tostring(why)); return nil end
        say(b, pv.info .. " - Use?")
        return pv
    end
    function WP.boxUse(b)
        local text = b.c.WptEdit and get(b.c.WptEdit) or b.pvText
        if not b.pv or text ~= b.pvText or b.tag ~= b.pvTag then
            -- the confirm step: show first, Use again sends
            WP.boxCheck(b, text)
            return
        end
        local msg, sent = WP.use(b.pv)
        b.pv = nil
        -- v1.34 (Toni): clear the box once it's been used, ready for the next point
        if sent and b.c.WptEdit then set(b.c.WptEdit, ""); b.pvText = nil end
        say(b, msg)
    end
    local function cycle(b)
        b.tag = b.tag % #WP.TAGS + 1
        set(b.c.WptTag or b.c.XhTag, WP.TAGS[b.tag])
        if b.pv then b.pv.tag = tagOf(WP.TAGS[b.tag]); b.pvTag = b.tag; say(b, WP.infoText(b.pv) .. " - Use?") end
    end

    -- c = a panel with WptEdit / WptTag / WptCheck / WptUse / WptInfo; where = "crew" / "stripmap"
    function WP.attach(c, where, sm)
        if type(c) ~= "table" or not c.WptEdit then return nil end
        for _, o in ipairs(boxes) do if o.c == c then return o end end
        local b = { c = c, where = where, tag = 1, sm = sm }
        boxes[#boxes + 1] = b
        local add = ctx.addClick
        if c.WptTag then set(c.WptTag, "None"); add(c.WptTag, function() cycle(b) end) end
        if c.WptCheck then add(c.WptCheck, function() WP.boxCheck(b) end) end
        if c.WptUse then add(c.WptUse, function() WP.boxUse(b) end) end
        local edit = c.WptEdit
        local ok, err = pcall(function()
            edit:addFocusCallback(function(self)
                if self:getFocused() then ctx.lockKeyboard() else ctx.unlockKeyboard() end
            end)
            edit:addKeyDownCallback(function(self, keyName)
                if keyName == "escape" then
                    pcall(self.setFocused, self, false); ctx.unlockKeyboard()
                elseif keyName == "return" or keyName == "enter" then
                    local okC, errC = pcall(WP.boxCheck, b)
                    if not okC then log("waypoint: check error: " .. tostring(errC)) end
                end
            end)
        end)
        if not ok then log("waypoint: box setup failed (typing may move the aircraft): " .. tostring(err)) end
        log("waypoint: box in the " .. tostring(where) .. " window")
        return b
    end

    ------------------------------------------------------------
    -- the F10 crosshair
    ------------------------------------------------------------
    local XH = { W = 260, H = 118, TITLE = 22, CX = 130, CY = 48 }   -- Crosshair.dlg; the cross at CX, CY below the title
    WP.XH = XH
    local function xhBox()
        if XH.b then return XH.b end
        XH.b = { c = XH.win, where = "crosshair", tag = 1 }
        return XH.b
    end
    function WP.capture()
        local Ex = E()
        if not (Ex and Ex.LoGetCameraPosition) then return nil, "no camera position here" end
        if not exportAllowed() then return nil, "needs own-aircraft export (off on this server)" end
        local ok, cp = pcall(Ex.LoGetCameraPosition)
        local p = ok and type(cp) == "table" and cp.p
        if type(p) ~= "table" or not okXZ(p.x, p.z) then return nil, "no camera position" end
        local h = WP.ground(p.x, p.z)
        nMark = nMark + 1
        local text = string.format("MARK %d Metric: X%.0f Z%.0f", nMark, p.x, p.z) ..
            (h and string.format(" Altitude: %.0f m", h) or "")
        log("waypoint: crosshair " .. text)
        return text
    end
    function WP.captureToBoxes()
        local text, why = WP.capture()
        local xb = XH.win and xhBox() or nil
        if not text then
            local msg = "Crosshair: " .. tostring(why)
            if xb then say(xb, msg) end
            for _, b in ipairs(boxes) do say(b, msg) end
            return nil, why
        end
        for _, b in ipairs(boxes) do set(b.c.WptEdit, text); WP.boxCheck(b, text) end
        if xb then WP.boxCheck(xb, text) end
        return text
    end
    local function makeCrosshair()
        if XH.win ~= nil then return XH.win end
        XH.win = false
        if not (ctx.DialogLoader and ctx.dxgui) then log("waypoint: no dialog loader - no crosshair"); return false end
        local ok, w = pcall(ctx.DialogLoader.spawnDialogFromFile, ctx.dir .. "Crosshair.dlg")
        if not ok or not w then log("waypoint: Crosshair.dlg: " .. tostring(w)); return false end
        XH.win = w
        local b = xhBox()
        b.c = w
        if w.XhTag then ctx.addClick(w.XhTag, function() cycle(b) end) end
        if w.XhCapture then ctx.addClick(w.XhCapture, function() WP.captureToBoxes() end) end
        if w.XhUse then ctx.addClick(w.XhUse, function() WP.boxUse(b) end) end
        if w.XhClose then ctx.addClick(w.XhClose, function() WP.hideCrosshair() end) end
        return w
    end
    function WP.placeCrosshair()
        local w = XH.win
        if not w then return end
        local ok, sw, sh = pcall(ctx.dxgui.GetScreenSize)
        if not ok or type(sw) ~= "number" then return end
        pcall(w.setBounds, w, math.floor(sw / 2 - XH.CX), math.floor(sh / 2 - XH.TITLE - XH.CY), XH.W, XH.H)
    end
    function WP.crosshairShown() return XH.shown == true end
    function WP.hideCrosshair()
        if XH.win then pcall(XH.win.setVisible, XH.win, false) end
        XH.shown = false
    end
    function WP.toggleCrosshair()
        if XH.shown then WP.hideCrosshair(); return "Crosshair off" end
        local w = makeCrosshair()
        if not w then return "Crosshair not available (see DCSCrew.log)" end
        WP.placeCrosshair()
        pcall(w.setVisible, w, true)
        XH.shown = true
        local b = xhBox()
        if not exportAllowed() then say(b, "Needs own-aircraft export (off on this server)")
        else say(b, "F10 map: put the point under the cross, then Capture") end
        return "Crosshair on"
    end

    -- mission end: the boxes stay, the crosshair goes, the counters start again
    function WP.reset()
        WP.hideCrosshair()
        nWpt, nMark = 0, 0
        for _, b in ipairs(boxes) do b.pv = nil end
    end
    function WP.forget(c)   -- a window was destroyed
        for i = #boxes, 1, -1 do if boxes[i].c == c then table.remove(boxes, i) end end
    end
    WP.boxes = boxes
    return WP
end
