----------------------------------------------------------------
-- StripMapOptions.lua  (DCSCrew v1.28; v1.24, v1.23, v1.21, v1.20) - the strip map's Options panel
-- Shown in place of the picture (OptBox in StripMapWindow.dlg) by the Options button;
-- the same button reads "Back" and returns to the map.
--   v1.28: the Clock: shown / hidden button is gone (Show/Hide Stopwatch on the map page, row 2);
--     OptInfo moved up into its place.
--   v1.24: the map list is a column of clickable rows (MapRow1..8: Use Special page setting,
--     Automatic, every .mbtiles file; with more than 8 choices row 8 is "More... (page n/m)").
--     Click a row = choose it ("> " in front), "Use and rebuild" saves. Each click is logged
--     ("strip map: map row n ..."). The read-only MapList label, the drop-down button
--     (BtnMapChoice + DropItem rows) and Browse... are gone (no file dialog in the hook,
--     Toni's v1.23 log); the path box + Use stay (Ctrl+V pastes). Clock: shown / hidden button
--     (stripMapClockShow, also on the Special page). KeysInfo has a third line: the clock key.
--   v1.23: the keys and their Apply buttons moved to DCS Options > Special > DCSCrew (per
--     aircraft); this panel only shows the keys in use (KeysInfo). The v1.21 text below is
--     history. The tile drop-down's first entry is "Use Special page setting" (clears the
--     in-game pick for this map: the Special page's file, or automatic); "Automatic" chosen
--     here is saved as M.AUTO_PICK and overrides the Special page for this map, like a file.
--   Keys (v1.21-v1.22): Map on/off (show / hide the window, stripMapHotkey - the same key as the crew
--     window's Strip map box), Prev leg, Next leg (Ctrl/Shift/Alt + a key, empty = no key).
--     v1.21: two buttons instead of the scope toggle + Apply: "Apply: All Aircraft" saves the
--     three keys shared by every aircraft (stripMapHotkey, stripMapKeyPrev, stripMapKeyNext),
--     "Apply: This Aircraft" saves them for this unit type only (stripMapKeysByAircraft[<type>]
--     = { prev, next, map }), which wins over the shared ones. While this aircraft has its own
--     keys, "Clear own keys" shows. Defaults puts the default keys in the boxes (then Apply).
--     Enter in a box applies with the scope the keys now come from. Same checks as the crew
--     Options keys: a modifier is needed, the three must differ, none may be another DCSCrew
--     key (window, profile hotkeys, menu keys - of every aircraft for "all", this one for "this").
--   Map tiles (v1.21): a drop-down (a button; its list opens as rows of buttons in the panel)
--     with "Automatic (best cover)" and every .mbtiles file found (coverage from maps_index.txt
--     when stripmap.py has checked it); "Use and rebuild" saves the choice for this map
--     (stripMapMbtilesForced[<theatre>]) and builds again. (v1.21-v1.23: "Browse..." tried the DCS
--     file dialog - removed in v1.24.) Type / paste the full path of an .mbtiles file in any
--     folder in the box and press "Use".
--     v1.23: the Automatic choice reads "Auto: <file in use>" (or "Auto: best cover" before a
--     build) so the file name fits the 404 px button; a name still too long is cut in the middle
--     ("caucasus_...z12.mbtiles"), keeping its end and the [saved] / [in use] marks.
--   Picture method: tries the next way of showing the picture.
-- Loaded by StripMap.lua (dofile, returns a constructor): make(ctx, M, box) -> panel.
-- Only Button / EditBox widgets (no ComboList: not used in the hook so far).
----------------------------------------------------------------
return function(ctx, M, box)
    local O = {}
    local log = ctx.log
    local MAP_ROWS = 8
    local list, theatre = {}, ""   -- map choices (M.mapChoices)
    local choice = -1              -- v1.23: -1 = Use Special page setting, 0 = Automatic (in-game), i = list[i]
    local note = ""                -- result line of the last action
    local open = false
    local page = 1                 -- v1.24: page of the map rows

    local function setText(w, t) if w and w.setText then w:setText(t) end end
    -- shortened to what fits (the window layout rule: labels 7 px per character + 6, buttons 8 + 8)
    local function fit(t, px, button)
        local n = math.floor((px - (button and 8 or 6)) / (button and 8 or 7))
        t = tostring(t)
        if #t > n then t = t:sub(1, n - 3) .. "..." end
        return t
    end
    O.fit = fit
    -- ASSUMED (v1.23, not measured in DCS): the button skin fits about 8 px per character, so a
    -- 404 px button holds 49 characters; only the offline mock-up font was checked.
    -- v1.23: cut the middle of a name to n characters ("abcdef...uvwxyz"), keeping both ends
    local function midCut(name, n)
        name = tostring(name)
        if #name <= n then return name end
        if n < 5 then return name:sub(1, math.max(0, n)) end
        local tail = math.floor((n - 3) / 2)
        local head = n - 3 - tail
        return name:sub(1, head) .. "..." .. name:sub(-tail)
    end
    O.midCut = midCut
    -- pre .. name .. post in px (same rule as fit): the name is cut in the middle first,
    -- the whole line at the end only if pre + post alone don't fit
    local function fitName(pre, name, post, px, button)
        local n = math.floor((px - (button and 8 or 6)) / (button and 8 or 7))
        local room = n - #pre - #post
        if #pre + #name + #post <= n then return pre .. name .. post end
        if room >= 5 then return pre .. midCut(name, room) .. post end
        return fit(pre .. name .. post, px, button)
    end
    O.fitName = fitName
    local function setVisible(w, v) if w and w.setVisible then w:setVisible(v) end end
    local function getText(w) return (w and w.getText) and tostring(w:getText() or "") or "" end

    local function aircraft()
        if ctx.aircraft then return ctx.aircraft() end
        return nil
    end

    local function covText(e)
        if e.missing then return "file not found" end
        if e.cov == nil then return "coverage ?" end
        return string.format("covers %d%%", math.floor(e.cov * 100 + 0.5))
    end

    local function choicePath() return choice > 0 and list[choice] and list[choice].path or nil end

    -- v1.23: the keys in use (set on DCS Options > Special > DCSCrew)
    local function keysText()
        local p, n, src, m = M.keys()
        local function k(v) return (v and v ~= "") and v or "none" end
        return string.format("Map on/off %s, Prev leg %s, Next leg %s", k(m), k(p), k(n)),
            (src == "aircraft" and ("own keys of the " .. tostring(aircraft())) or "all aircraft")
    end
    -- v1.23: what the Special page sets for this map (a file name, or automatic)
    local function specialName()
        if M.specialCharts and M.specialCharts(theatre) then return "DCS charts" end
        if M.specialRelief and M.specialRelief(theatre) then return "Terrain relief" end
        local sp = M.specialFor and M.specialFor(theatre)
        return sp and M.baseName(sp) or "Automatic"
    end
    -- v1.23: the in-game pick saved for this map: -1 none (Special page), 0 Automatic, else the path
    local function ingame()
        local v = M.ingameFor and M.ingameFor(theatre)
        if v == nil then return -1 end
        if v == M.AUTO_PICK then return 0 end
        return v
    end

    -- one line per choice (0 = Automatic), with the in use / saved marks:
    -- returns pre, name, post (the name part may be cut in the middle) and the marks
    local function choiceParts(i)
        local used, forced = M.tilesInUse()
        local saved = ingame()
        local m = {}
        if i == -1 then
            if saved == -1 then m[#m + 1] = "saved" end
            return "Use Special page setting", "", "", m      -- what it is: OptInfo (Special page for this map)
        end
        if i == 0 then
            if saved == 0 then m[#m + 1] = "saved" end
            if used ~= "" and not forced then return "Auto: ", M.baseName(used), "", m end
            return "Auto: ", "best cover", "", m
        end
        local e = list[i]
        if e.special then                                  -- v1.56: DCS charts / Terrain relief
            local tag = (e.path == M.CHARTS) and "charts_" or "relief_"
            if used ~= "" and M.baseName(used):lower():sub(1, #tag) == tag then m[#m + 1] = "in use" end
            if saved == e.path then m[#m + 1] = "saved" end
            return "", e.special, (e.path == M.CHARTS) and " - the map's own charts" or " - drawn from DCS's terrain", m
        end
        if M.samePath(used, e.path) then m[#m + 1] = "in use" end
        if type(saved) == "string" and M.samePath(saved, e.path) then m[#m + 1] = "saved" end
        return "", M.baseName(e.path), " - " .. covText(e) .. (e.zoom and e.zoom > 0 and (", z" .. e.zoom) or ""), m
    end
    local function marksText(m) return #m > 0 and ("  [" .. table.concat(m, ", ") .. "]") or "" end
    -- the choice fitted into a 404 px button with sel (before) and the marks + tail (after)
    local function choiceLine(i, sel, tail)
        local a, b, c, m = choiceParts(i)
        local mk = marksText(m)
        return sel .. fitName(a, b, c, 404 - 8 * (#sel + #mk + #tail), true) .. mk .. tail
    end
    O.choiceLine = choiceLine

    -- v1.24: #list + 2 choices (-1 Special page setting, 0 Automatic, the files); with more than
    -- MAP_ROWS, MAP_ROWS - 1 per page and the last row is More...
    local function multi() return #list + 2 > MAP_ROWS end
    local function per() return multi() and (MAP_ROWS - 1) or MAP_ROWS end
    local function pages() return math.max(1, math.ceil((#list + 2) / per())) end
    local function rowChoice(r)           -- choice index of row r on this page, or nil
        if r > per() then return nil end
        local i = (page - 1) * per() + r - 2
        if i <= #list then return i end
        return nil
    end
    O.rowChoice = rowChoice
    local function showChoice()           -- the page with the current choice on it
        page = math.min(pages(), math.floor((choice + 1) / per()) + 1)
    end

    local function refreshRows()
        if page > pages() then page = 1 end
        for r = 1, MAP_ROWS do
            local w = box["MapRow" .. r]
            local i = rowChoice(r)
            if multi() and r == MAP_ROWS then
                setText(w, string.format("More... (page %d/%d)", page, pages())); setVisible(w, true)
            elseif i then
                setText(w, choiceLine(i, choice == i and "> " or "  ", "")); setVisible(w, true)
            else
                setVisible(w, false)
            end
        end
    end

    function O.refresh()
        local keys, from = keysText()
        setText(box.LblKeys, fit("Strip-map keys: DCS Options > Special > DCSCrew", 404))
        local p, n, _, m = M.keys()
        local function k(v) return (v and v ~= "") and v or "none" end
        local ck = M.clockKey and M.clockKey() or ""
        setText(box.KeysInfo, fit("Map on/off: " .. k(m) .. "   Prev leg: " .. k(p), 404) .. "\n" ..
            fit("Next leg: " .. k(n) .. "   (" .. from .. ")", 404) .. "\n" ..
            fit("Clock knob: " .. k(ck) .. " (all aircraft)", 404))
        local nf = 0
        for _, e in ipairs(list) do if not e.special then nf = nf + 1 end end
        setText(box.LblMaps, fit("Map tiles for " .. (theatre ~= "" and theatre or "this map") ..
            (nf == 0 and " - no .mbtiles files found" or " - click a row"), 404))
        local used = M.tilesInUse()
        local _, how = M.forcedFor(theatre)
        local sv = ingame()
        local src = (how == "special") and "Special page" or (how == "ingame" and (sv == 0 and "Automatic, chosen here" or "chosen here"))
            or "automatic"
        setText(box.OptInfo, (note ~= "" and (note .. "\n") or "") ..
            "Keys now: " .. keys .. " (" .. from .. ") - set on DCS Options > Special > DCSCrew" ..
            "\nTiles in use: " .. (used ~= "" and M.baseName(used) or "none yet") .. " (" .. src .. ")" ..
            "\nSpecial page for this map: " .. specialName() ..
            ((sv ~= -1) and " - overridden here until you choose Use Special page setting" or ""))
        refreshRows()
    end

    function O.open()
        open = true
        note = ""
        list, theatre = M.mapChoices()
        local saved = ingame()
        choice = (type(saved) == "number") and saved or 0
        if type(saved) == "string" then
            for i, e in ipairs(list) do if M.samePath(saved, e.path) then choice = i end end
        end
        setText(box.EditMapPath, (type(saved) == "string" and saved ~= M.CHARTS and saved ~= M.RELIEF) and saved or "")
        showChoice()
        O.refresh()
    end

    local function blur()
        if box.EditMapPath and box.EditMapPath.setFocused then pcall(box.EditMapPath.setFocused, box.EditMapPath, false) end
        if ctx.unlockKeyboard then ctx.unlockKeyboard() end
    end

    function O.close()
        if open then blur() end
        open = false
    end
    function O.isOpen() return open end

    -- v1.24: a click on map row r: choose that setting, or the next page (More...)
    local function what(i)
        return (i == -1 and "Use Special page setting") or (i == 0 and "Automatic")
            or (list[i] and list[i].special) or M.baseName(list[i] and list[i].path or "?")
    end
    function O.mapRow(r)
        if multi() and r == MAP_ROWS then
            page = page % pages() + 1
            log(string.format("strip map: map row %d (More..., page %d/%d)", r, page, pages()))
            O.refresh(); return
        end
        local i = rowChoice(r)
        if not i then log("strip map: map row " .. r .. " (empty)"); return end
        choice = i
        note = "Chosen: " .. what(i) .. " - Use and rebuild saves it"
        log("strip map: map row " .. r .. " (" .. what(i) .. ")")
        O.refresh()
    end
    O.choose = function(i) if i >= -1 and i <= #list then choice = i end; O.refresh() end
    function O.stepMap(d)                                   -- v1.20 stepper, kept for tests / keys
        choice = (choice + 1 + d) % (#list + 2) - 1
        O.refresh()
    end

    -- v1.23: path = a file, M.AUTO_PICK (Automatic, chosen here) or nil (Use Special page setting)
    local function useForced(path, how)
        M.setForced(path)
        local what = (path == nil and ("Special page setting (" .. specialName() .. ")"))
            or (path == M.AUTO_PICK and "automatic") or (path == M.CHARTS and "DCS charts")
            or (path == M.RELIEF and "Terrain relief") or M.baseName(path)
        note = "Map tiles: " .. what .. (path and (" (saved for " .. (theatre ~= "" and theatre or "this map") .. ")") or "") ..
            (how or "") .. " - rebuilding"
        M.startBuild("map tiles chosen in Options", "route")
        list, theatre = M.mapChoices()
        choice = (path == nil and -1) or (path == M.AUTO_PICK and 0) or 0
        if path and path ~= M.AUTO_PICK then
            for i, e in ipairs(list) do if M.samePath(path, e.path) then choice = i end end
        end
        showChoice()
        O.refresh()
    end
    function O.useMap()
        useForced((choice == -1 and nil) or (choice == 0 and M.AUTO_PICK) or choicePath())
    end

    local function isFile(p)
        local f = io.open(p, "rb")
        if f then f:close(); return true end
        return false
    end
    -- "Use" next to the path box: any .mbtiles file, in any folder
    function O.usePath(p)
        p = tostring(p or getText(box.EditMapPath)):gsub("^%s+", ""):gsub("%s+$", ""):gsub('^"(.*)"$', "%1")
        blur()
        if p == "" then note = "Type or paste the full path of an .mbtiles file in the box first"; O.refresh(); return false end
        if not p:lower():match("%.mbtiles$") then note = "Not an .mbtiles file: " .. M.baseName(p); O.refresh(); return false end
        if not isFile(p) then note = "File not found: " .. p; O.refresh(); return false end
        setText(box.EditMapPath, p)
        useForced(p, " from " .. (p:match("^(.*)[\\/][^\\/]+$") or "?"))
        return true
    end

    function O.method()
        M.nextMethod()
        note = M.methodNote or ""
        M.methodNote = nil
        O.refresh()
    end
    function O.state() return { choice = choice, list = list, note = note, theatre = theatre, page = page, pages = pages() } end

    local function click(w, fn) if w then ctx.addClick(w, fn) end end
    for r = 1, MAP_ROWS do click(box["MapRow" .. r], function() O.mapRow(r) end) end
    click(box.BtnPathUse, function() O.usePath() end)
    click(box.BtnMapUse, O.useMap)
    click(box.BtnMethod, O.method)
    local function editKeys(edit, onEnter)
        if not edit then return end
        local ok, err = pcall(function()
            edit:addFocusCallback(function(self)
                if self:getFocused() then
                    if ctx.lockKeyboard then ctx.lockKeyboard() end
                elseif ctx.unlockKeyboard then ctx.unlockKeyboard() end
            end)
            edit:addKeyDownCallback(function(self, keyName)
                if keyName == "escape" then
                    pcall(self.setFocused, self, false)
                    if ctx.unlockKeyboard then ctx.unlockKeyboard() end
                elseif keyName == "return" or keyName == "enter" then
                    local okA, errA = pcall(onEnter)
                    if not okA then log("strip map options error: " .. tostring(errA)) end
                end
            end)
        end)
        if not ok then log("strip map: key box setup failed (typing may move the aircraft): " .. tostring(err)) end
    end
    editKeys(box.EditMapPath, function() O.usePath() end)
    return O
end
