----------------------------------------------------------------
-- Common\Client\ClientMessages.lua  v1.00 (DCSCrew v1.23)
-- On-screen crew messages on a multiplayer client. The crew script's
-- trigger.action.outText / outTextForUnit (status pages, calls, the core's
-- own notes) can't reach DCS's message window from the Hooks state, so they
-- are shown in a small window of our own (dxgui Window + Static rows, the
-- method of Edward's client message box), newest at the bottom, each for its
-- seconds. Every message is also written to Logs\DCSCrew.log.
-- The window is never hidden once made (an empty box is a 1 px strip) and has
-- no cursor, so it never takes a click from the cockpit.
-- ASSUMED: Window.new / Static.new / setBounds / setText as in DCS's dxgui
-- (Edward's mod uses them on a client); not tested in DCS.
--
-- make(ctx) -> MB
--   ctx: log(msg), now()
--   MB.show(text, sec, clear)   clear = drop the rows shown before
--   MB.frame()                  expire rows, redraw when changed
--   MB.clear()                  no rows (mission stop)
--   MB.rows() -> { "text", ... } (tests)
----------------------------------------------------------------
local BOX_W, ROW_H = 640, 22
local WRAP = 84
local MAX_ROWS = 14
local TOP_Y = 60
local TEXT_COLOR, BKG_COLOR = "0xf0f0f0ff", "0x101010c8"

return function(ctx)
    local MB = {}
    local rows = {}                 -- { text, untilT }
    local win, labels, dirty, failed = nil, {}, false, false

    local function log(m) if ctx.log then pcall(ctx.log, m) end end

    local function wrap(line, out)
        if #line <= WRAP then out[#out + 1] = line; return end
        local cur = ""
        for word in line:gmatch("%S+") do
            if cur == "" then cur = word
            elseif #cur + 1 + #word <= WRAP then cur = cur .. " " .. word
            else out[#out + 1] = cur; cur = "  " .. word end
        end
        if cur ~= "" then out[#out + 1] = cur end
    end

    local function ensure()
        if win or failed then return win end
        local ok, err = pcall(function()
            local Window = require("Window")
            win = Window.new(0, 0, BOX_W, 1)
            local okS, Skin = pcall(require, "Skin")
            if okS and type(Skin) == "table" and Skin.getSkin then
                local okT, sk = pcall(Skin.getSkin, "windowSkinTransparent")
                if okT and sk then pcall(win.setSkin, win, sk) end
            end
            local okG, sk = pcall(win.getSkin, win)
            if okG and type(sk) == "table" and type(sk.skinData) == "table" then
                sk.skinData.params = sk.skinData.params or {}
                sk.skinData.params.headerHeight = 0                -- no title bar over the rows
                pcall(win.setSkin, win, sk)
            end
            if win.setHasCursor then win:setHasCursor(false) end
        end)
        if not ok then
            failed = true
            win = nil
            log("client message box: could not be made (" .. tostring(err) .. ") - messages go to the log only")
        end
        return win
    end

    local function label(i)
        if labels[i] then return labels[i] end
        local Static = require("Static")
        local l = Static.new("")
        local okG, sk = pcall(l.getSkin, l)
        local st = okG and type(sk) == "table" and sk.skinData and sk.skinData.states and sk.skinData.states.released
        if type(st) == "table" and type(st[1]) == "table" then
            if type(st[1].text) == "table" then st[1].text.color = TEXT_COLOR end
            st[1].bkg = { center_center = BKG_COLOR }
            pcall(l.setSkin, l, sk)
        end
        win:insertWidget(l)
        labels[i] = l
        return l
    end

    local function screenW()
        local ok, dx = pcall(require, "dxgui")
        if ok and type(dx) == "table" then
            for _, f in ipairs({ "GetScreenSize", "GetWindowSize" }) do
                if dx[f] then
                    local okS, w = pcall(dx[f])
                    if okS and tonumber(w) then return tonumber(w) end
                end
            end
        end
        return 1920
    end

    local function draw()
        dirty = false
        if not ensure() then return end
        local ok, err = pcall(function()
            local x = math.max(0, math.floor((screenW() - BOX_W) / 2))
            local n = #rows
            win:setBounds(x, TOP_Y, BOX_W, math.max(1, n * ROW_H))
            for i = 1, math.max(n, #labels) do
                if i <= n then
                    local l = label(i)
                    l:setBounds(0, (i - 1) * ROW_H, BOX_W, ROW_H)
                    l:setText(" " .. rows[i].text)
                    l:setVisible(true)
                elseif labels[i] then
                    labels[i]:setText("")
                    labels[i]:setVisible(false)
                end
            end
            if win.getVisible and not win:getVisible() then win:setVisible(true)
            elseif not win.getVisible then win:setVisible(true) end
        end)
        if not ok then log("client message box: draw failed: " .. tostring(err)) end
    end

    function MB.show(text, sec, clear)
        text = tostring(text or ""):gsub("\r", "")
        log("client message (" .. tostring(sec) .. " s): " .. text:gsub("\n", " | "))
        if clear then rows = {} end
        local untilT = ctx.now() + math.max(1, tonumber(sec) or 10)
        local lines = {}
        for line in (text .. "\n"):gmatch("([^\n]*)\n") do wrap(line, lines) end
        while #lines > 0 and lines[#lines] == "" do lines[#lines] = nil end
        for _, l in ipairs(lines) do rows[#rows + 1] = { text = l, untilT = untilT } end
        while #rows > MAX_ROWS do table.remove(rows, 1) end
        dirty = true
    end

    function MB.frame()
        local t = ctx.now()
        for i = #rows, 1, -1 do
            if rows[i].untilT <= t then table.remove(rows, i); dirty = true end
        end
        if dirty then draw() end
    end

    function MB.clear()
        if #rows > 0 then rows = {}; draw() end
    end

    function MB.rows()
        local t = {}
        for i, r in ipairs(rows) do t[i] = r.text end
        return t
    end

    return MB
end
