----------------------------------------------------------------
-- StripMapClock.lua  v1.0 (DCSCrew v1.24, v1.28) - the strip map's elapsed-time clock
-- v1.28: in its own window (StripMap\ClockWindow.dlg, ClockBox panel; made, shown and placed by
--   StripMap.lua), not a strip above the map. Pictures are drawn only while that window is shown
--   (M.clockVisible); the time keeps running while it is hidden.
-- After the aircraft ELAPSED TIME clock: black face, minute marks 0-60, sweep seconds hand,
-- minute hand (one turn an hour), knob at the lower left.
--   * Pictures (Clock\, made by Clock\make_clock.py): clock_face.png, clock_min_00..59.png,
--     clock_sec_00..59.png, all 160 px, laid over each other (ClockFace, ClockMin, ClockSec in
--     the ClockBox panel of ClockWindow.dlg). A hand picture is swapped only when its
--     position changes (seconds hand once a second, minute hand once a minute), as the wheel does.
--   * The knob (ClockKnob button) and the clock key (Special page, default none) step
--     reset -> running -> stopped -> reset. Each press is logged.
--   * Runs on DCS model time (ctx.modelTime): stops while the sim is paused, right at
--     accelerated time. Keeps running while the window is hidden. Reset at mission start / stop.
-- ASSUMED (not tested in DCS): Static widgets of the same size and position are drawn in zindex
--   order with the PNG transparency kept, so the hands show over the face (v1.28: also in the
--   separate clock window) (the wheel's transparent
--   picture over the game is the nearest thing known to work); the knob button lies over the knob
--   drawn in the face and its click area is that 30 x 30 px square.
-- Loaded by StripMap.lua (dofile, returns a constructor): make(ctx, M, box) -> clock.
----------------------------------------------------------------
return function(ctx, M, box)
    local K = { VERSION = "1.0" }
    local log = ctx.log or function() end
    local DIR = ctx.baseDir .. [[StripMap\Clock\]]
    local st = { mode = "reset", acc = 0, since = nil }     -- mode: reset / running / stopped
    local shown = { face = nil, min = nil, sec = nil, read = nil, state = nil, hint = nil }
    local bases = {}

    local function mt()
        if ctx.modelTime then
            local ok, t = pcall(ctx.modelTime)
            if ok and tonumber(t) then return tonumber(t) end
        end
        return ctx.now()
    end
    K.modelTime = mt

    function K.elapsed()
        local e = st.acc
        if st.mode == "running" and st.since then e = e + math.max(0, mt() - st.since) end
        return e
    end
    function K.mode() return st.mode end

    -- "m:ss", "h:mm:ss" from an hour (the strip header's format)
    function K.fmt(secs)
        secs = math.max(0, math.floor(secs or 0))
        local h, m, s = math.floor(secs / 3600), math.floor(secs / 60) % 60, secs % 60
        if h > 0 then return string.format("%d:%02d:%02d", h, m, s) end
        return string.format("%d:%02d", m, s)
    end

    -- minute / seconds hand positions 0..59
    function K.hands(e)
        e = math.floor(e or K.elapsed())
        return math.floor(e / 60) % 60, e % 60
    end

    local NEXT = { reset = "start", running = "stop", stopped = "reset" }
    local STATE = { reset = "Reset", running = "Running", stopped = "Stopped" }

    -- knob / key: reset -> running -> stopped -> reset
    function K.press(source)
        local t = mt()
        if st.mode == "reset" then
            st.mode, st.acc, st.since = "running", 0, t
        elseif st.mode == "running" then
            st.acc = st.acc + math.max(0, t - (st.since or t))
            st.mode, st.since = "stopped", nil
        else
            st.mode, st.acc, st.since = "reset", 0, nil
        end
        log(string.format("strip map clock: %s (%s), elapsed %s", STATE[st.mode]:lower(), tostring(source or "knob"),
            K.fmt(K.elapsed())))
        K.update(true)
        return st.mode
    end

    function K.reset(why)
        if st.mode ~= "reset" then log("strip map clock: reset (" .. tostring(why) .. ")") end
        st.mode, st.acc, st.since = "reset", 0, nil
        K.update(true)
    end

    local function setText(w, t, key)
        if w and w.setText and shown[key] ~= t then w:setText(t); shown[key] = t end
    end

    local function pic(name, file, key)
        local w = box and box[name]
        if not w or shown[key] == file then return end
        if bases[name] == nil then
            local ok, sk = pcall(function() return w:getSkin() end)
            bases[name] = ok and sk or false
        end
        if M.setPicture and M.setPicture(w, bases[name] or nil, DIR .. file, true) then shown[key] = file end
    end

    function K.hintText()
        local k = M.clockKey and M.clockKey() or ""
        return "Knob: start, stop, reset\n" ..
            "Key: " .. (k ~= "" and k or "none") .. " (Special page)\n" ..
            "DCS time: stops when paused\n" ..
            "Map marks: minutes from first WP"
    end

    -- pictures and texts; force = after a press / show (else only when something changed)
    function K.update(force)
        if not box or (M.clockVisible and not M.clockVisible()) then return end
        if force then shown.read, shown.state = nil, nil end
        local e = K.elapsed()
        local m, s = K.hands(e)
        pic("ClockFace", "clock_face.png", "face")
        pic("ClockMin", string.format("clock_min_%02d.png", m), "min")
        pic("ClockSec", string.format("clock_sec_%02d.png", s), "sec")
        setText(box.ClockRead, K.fmt(e), "read")
        setText(box.ClockState, STATE[st.mode] .. " - knob: " .. NEXT[st.mode], "state")
        setText(box.ClockHint, K.hintText(), "hint")
    end
    -- pictures set again (a new skin after the window was shown / the method changed)
    function K.repaint()
        shown.face, shown.min, shown.sec, shown.read, shown.state, shown.hint = nil, nil, nil, nil, nil, nil
        K.update(true)
    end
    function K.frame() K.update(false) end

    function K.state() return { mode = st.mode, acc = st.acc, since = st.since, elapsed = K.elapsed(), shown = shown } end

    if box and box.ClockKnob and ctx.addClick then
        ctx.addClick(box.ClockKnob, function() K.press("knob") end)
    end
    return K
end
