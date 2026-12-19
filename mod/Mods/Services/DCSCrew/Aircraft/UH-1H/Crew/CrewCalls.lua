-- Crew/CrewCalls.lua  v0.05 (DCSCrew v1.04, UH-1H)
-- DCSCrew 1.13 (no module version bump): the hover power call (hovertq)
--        has no height limits any more (Toni: the OH-6 may hover below 5 ft, and
--        confined areas and external loads want the call higher up).
--        crewHoverTqMinFt / crewHoverTqMaxFt are removed (were 5 / 60 ft); the keys
--        in an old saved config are ignored. The call needs only: airborne (the
--        on-ground test, not a height), ground speed under crewHoverTqSlowKt and
--        |vertical speed| under crewHoverTqMaxVsFpm, held for crewHoverTqHoldS.
--        Unchanged: take-off and landing hover, the flown gate (crewHoverTqFlownFt /
--        FlownKt, arms the landing hover only) and the no-repeat rule (moved over
--        10 kt, or the radar altitude more than max(20 ft, 20 %) from the call height).
--        So a call at 5 ft, then a hover taxi to a 150 ft OGE hover, gives one new
--        call. The drift calls (crewHoverMaxFt) are unchanged.
-- DCSCrew 1.09 (no module version bump): hover power call (hovertq) take-off
--        band upper limit raised to 60 ft (crewHoverTqMaxFt, was 10 ft; the lower
--        limit stays 5 ft; an internal threshold, the same in metric, about 18 m).
--        The 50 ft "flown" gate (crewHoverTqFlownFt) is unchanged: climbing above
--        50 ft still ends the take-off check, and the landing-hover rule then gives
--        the one call in a 50-60 ft hover. Fix: a slow, level hover above 50 ft no
--        longer repeats the call every 3 s - after a call the landing hover re-arms
--        only once the helicopter has moved (over 10 kt, or the radar altitude more
--        than max(20 ft, 20 %) from where the call was made), then as before.
-- DCSCrew 1.09 (no module version bump): units setting (config units =
--        "imperial" default / "metric", read live each check). Metric approach
--        callouts at 200 / 100 / 50 / 20 m radar altitude (656 / 328 / 164 / 66 ft;
--        cp_200 / cp_100 / cp_50 and the new cp_20.ogg, "Twenty"; text only when a
--        clip is missing); a units change in flight re-arms the lines silently from
--        the current height. M.status() shows "RA 12 m" in metric. Vertical speed,
--        speed, log lines and internal thresholds stay in ft / fpm / kt.
-- v0.05: hover torque call after 3 s of hover (crewHoverTqHoldS, was 5).
-- v0.04: hover = also level (|vertical speed| under crewHoverTqMaxVsFpm, 200) - Toni's
--        log: "Hovering at 40 psi" at 51 ft climbing 348 fpm; the clips go to the
--        sound queue as one line (n_40 / w_psi were dropped as stale behind a readout).
-- v0.03: no "Low rotor" / "Engine RPM low" before the rotor has been up (rotor rpm
--        crewRotorArmRpm, default 160, since the mission start / entering the Huey);
--        on the ground / in the air from flag 8717 (copilot script, Unit:inAir()),
--        flag 0 = not known yet: radar altitude only once the rotor has been up
--        (Toni's log: "Low rotor" at load on the CV Essex deck, ralt 61 ft, nr 0).
-- v0.03: hover torque call [hoverTorqueCall], copilot "Hovering at 38 psi"
--        (cp_hovering_at.ogg + the number clips d_X / n_XX + w_psi.ogg; text only when
--        cp_hovering_at.ogg is missing). Take-off check: after being on the ground,
--        radar altitude 5-10 ft (v1.09: 5-60 ft) and ground speed under 5 kt for 5 s -> once, again only
--        after the next landing. Landing hover: after real flight (above 50 ft or over
--        30 kt since the last call), ground speed under 5 kt for 5 s at any height ->
--        once, again after climbing / speeding up past those figures. Never on the
--        ground (same on-ground logic as the low rotor call), never without torque.
-- v0.02: no "Low rotor" call on the ground (even with pitch pulled).
-- Copilot and crew chief voice calls. Loaded by the HueyCrew hook; returns make(ctx).
-- NOT yet checked in DCS. Every cockpit argument scale below is ASSUMED from
-- the UH-1H mainpanel_init.lua gauge tables and has to be confirmed from the
-- raw-gauge log lines ("CrewCalls: raw ...", every 60 s while airborne).
--
-- Features (each on by default; config key in brackets, M.set(name, on)):
--  approach [crewApproach]  copilot: "Five hundred", "Three hundred", "Two hundred",
--      "One hundred", "Fifty" when descending through those radar altitudes.
--      Metric: 200 / 100 / 50 / 20 m ("Two hundred" ... "Twenty").
--      Only airborne and sinking more than 200 fpm. Each line once per descent;
--      it re-arms when the radar altitude is back above line + max(25 ft, 20 %).
--      If several lines are passed between two checks only the lowest is said.
--  vortex [crewVortex]  copilot: "Sink rate, watch your descent" when the rate of
--      descent is over 800 fpm with airspeed under 30 kt and power applied
--      (torque 15 psi or more), for 1 s, above 20 ft radar altitude. Repeated at
--      most every 8 s while it lasts. Airspeed: Export true airspeed when it is
--      available (air-relative, usable at low speed, so a tailwind approach with
--      a high ground speed still counts); otherwise the pilot airspeed indicator
--      (reads low / zero below about 20 kt, i.e. errs towards a warning);
--      ground speed only if neither can be read.
--  hover [crewHover]  crew chief: "Drifting left / right / forward / back" when
--      airborne below 15 ft radar altitude with ground speed under 10 kt and a
--      drift of 2 kt or more in body axes for 1 s (same direction at most every
--      6 s, a new direction after 3 s). Only from an established hover: ground
--      speed under 1 kt for 3 s first; over 5 kt is taken as deliberate movement
--      (hover taxi, an approach still decelerating) and needs a new hover.
--      "Skids down" at touchdown after at least 3 s airborne.
--  limits [crewLimits]  copilot, once per exceedance with hysteresis:
--      torque over 50 psi (data plate torque, manual 5.1.27)    "Torque limit"
--      EGT over 625 C (30 min limit, manual 5.1.24) with the rotor turning
--        over 290 rpm, or over 760 C at any time (start limit)  "EGT high"
--      N1 (gas producer) over 101.5 % (manual 5.1.25)           "N-one high"
--      rotor over 335 rpm (high warning band 329-339, 5.1.2)    "High rotor"
--      rotor under 305 rpm (low warning band 300-310, 5.1.2)    "Low rotor, three-oh-five"
--        the figure is the rotor rpm rounded to 5 at the moment of speaking
--        (305, 300, 295, 290, 285; below that "Low rotor, low rotor"); a new
--        call each time it decays to a lower figure. Only airborne (v0.02: no
--        longer on the ground, even pulling pitch). Not called below 15 ft
--        with under 5 psi torque (autorotative touchdown, expected decay).
--      engine (N2) under 6200 rpm (low warning 6100-6300) airborne, only while
--        the rotor is not low (the low rotor call covers both)  "Engine RPM low"
--      Re-arm: torque under limit - 2 psi, EGT under 610 C, N1 under 100 %,
--      rotor high under 330, rotor low over 315, engine over 6400.
-- M.toggleAll() switches every call off / back on (master switch, kept across
-- missions in one session, not saved); M.set() switches one group and saves it.
-- All calls at least GAP_S (2 s) apart; waiting calls by priority
-- limits > vortex > approach > hover; a waiting call expires (limits 8 s,
-- vortex 4 s, approach 3 s, hover 2 s) or is dropped once its condition is gone.
-- Model time (ctx.now) stops in pause, so nothing is checked or said then.
--
-- Gauges (device 0 arguments, mainpanel_init.lua, output -> input inverted, ASSUMED):
--   468/469/470/471 radar altimeter digits, thousands/hundreds/tens/units,
--     each 0-1 = digit 0-10 (RALT_Digit_1..4); 467 OFF flag (1 = shown);
--     443 radar altimeter needle (logged only, scale unknown)
--   134 pilot VSI   {-4000,-3000,-1500,-1000,1000,1500,3000,4000} fpm
--                -> {-1,-0.81,-0.54,-0.36,0.36,0.54,0.81,1}, + = climb
--   117 pilot IAS   {0,20,30,40,50,60,80,120,150} kt -> {0,0.075,0.19,0.32,0.395,0.44,0.55,0.825,1}
--   124 torque      {-3,0,100} psi -> {0,0.029,1}
--   121 EGT         {0,500,600,900,1000} C -> {0,0.508,0.604,0.904,1}
--   122 engine tach {0,7200} rpm -> {0,1}
--   123 rotor tach  {0,360} rpm -> {0,1}
--   119 gas producer {0,50,100,109} % -> {0,0.45,0.91,1}
-- Fallbacks (Export, may or may not work for the Huey): LoGetRadarAltimeter (m),
-- LoGetVerticalVelocity (m/s), LoGetTrueAirSpeed (m/s), LoGetIndicatedAirSpeed (m/s),
-- LoGetVectorVelocity (world m/s, x north, y up, z east), LoGetEngineInfo
-- (RPM.left %, Temperature.left C - used only when the gauge can't be read).
-- Radar altitude: the cockpit digits; if they can't be read, the OFF flag is
-- shown, or they differ from LoGetRadarAltimeter by more than 30 ft + 15 %, the
-- Export value is used ("(sim ralt)" in the status, logged on each change).
-- config crewRaltSource = "export" uses the Export value only.
--
-- ctx: log, now, config, saveConfig (optional), argument(n), getDevice(id),
--      selfData(), export(), voice(file, who), outText(msg, sec), onGround(),
--      soundExists(file) (v0.03, optional: true when the clip is in a Sounds folder)

return function(ctx)
    local M = {}
    local POLL_S, GAP_S, RAW_LOG_S = 0.2, 2.0, 60
    local MS_TO_FPM, MS_TO_KT, M_TO_FT = 196.850394, 1.94384449, 3.2808399
    M.GAP_S, M.POLL_S = GAP_S, POLL_S

    local DEF = {
        crewApproachSinkFpm = 200,
        crewVrsSinkFpm = 800, crewVrsSpeedKt = 30, crewVrsMinTorquePsi = 15, crewVrsMinFt = 20,
        crewHoverMaxFt = 15, crewHoverMaxGsKt = 10, crewDriftKt = 2, crewDriftMaxKt = 5,
        crewTorqueMaxPsi = 50, crewEgtMaxC = 625, crewEgtRearmC = 610, crewEgtStartMaxC = 760,
        crewN1MaxPct = 101.5, crewRotorHighRpm = 335, crewRotorLowRpm = 305, crewEngineLowRpm = 6200,
        crewRotorArmRpm = 160,      -- v0.03: rotor rpm that arms the low rotor / engine low calls
        crewHoverTqSlowKt = 5, crewHoverTqHoldS = 3,
        crewHoverTqFlownFt = 50, crewHoverTqFlownKt = 30,   -- v0.03: hover torque call
        crewHoverTqMaxVsFpm = 200,                          -- v0.04: a hover is also level (not a vertical climb)
    }
    local FEATURES = { "approach", "vortex", "hover", "limits", "hovertq" }
    local CFGKEY = { approach = "crewApproach", vortex = "crewVortex", hover = "crewHover", limits = "crewLimits",
        hovertq = "hoverTorqueCall" }   -- v0.03
    local LINES = { 500, 300, 200, 100, 50 }
    local LINE_WORDS = { [500] = "Five hundred", [300] = "Three hundred", [200] = "Two hundred",
        [100] = "One hundred", [50] = "Fifty", [20] = "Twenty" }
    -- v1.09: units setting. Approach lines per setting, in ft
    -- internally: imperial 500/300/200/100/50 ft, metric 200/100/50/20 m (new trigger
    -- points, not conversions of the ft lines). The clip says only the number.
    local LINESETS = { imperial = {}, metric = {} }
    for _, n in ipairs(LINES) do
        LINESETS.imperial[#LINESETS.imperial + 1] = { ft = n, n = n, unit = "ft" }
    end
    for _, n in ipairs({ 200, 100, 50, 20 }) do
        LINESETS.metric[#LINESETS.metric + 1] = { ft = n * M_TO_FT, n = n, unit = "m" }
    end
    M.LINESETS = LINESETS
    local ROTOR_WORDS = { [305] = "three-oh-five", [300] = "three hundred", [295] = "two-ninety-five",
        [290] = "two-ninety", [285] = "two-eighty-five" }
    local PRIO = { limits = 1, vortex = 2, approach = 3, hovertq = 4, hover = 5 }
    local EXPIRE = { limits = 8, vortex = 4, approach = 3, hover = 2, hovertq = 4 }
    local LIMIT_ORDER = { rotorLow = 1, rotorHigh = 2, engineLow = 3, torque = 4, egt = 5, n1 = 6 }
    M.LINES = LINES

    local function cfg() return ctx.config or {} end
    local function num(key)
        local v = tonumber(cfg()[key])
        if v == nil then return DEF[key] end
        return v
    end
    local function logf(fmt, ...)
        local ok, s = pcall(string.format, fmt, ...)
        if ctx.log then pcall(ctx.log, "CrewCalls: " .. (ok and s or tostring(fmt))) end
    end
    -- v1.09: units = "metric" / "imperial" (default), read live
    local function metric() return cfg().units == "metric" end
    M.metric = metric

    M.enabled = {}
    for _, f in ipairs(FEATURES) do M.enabled[f] = cfg()[CFGKEY[f]] ~= false end

    ---------------------------------------------------------------- gauges
    local G = {
        vvi    = { arg = 134, input = { -4000, -3000, -1500, -1000, 1000, 1500, 3000, 4000 },
                   output = { -1.0, -0.81, -0.54, -0.36, 0.36, 0.54, 0.81, 1.0 } },
        ias    = { arg = 117, input = { 0, 20, 30, 40, 50, 60, 80, 120, 150 },
                   output = { 0, 0.075, 0.19, 0.32, 0.395, 0.44, 0.55, 0.825, 1.0 } },
        torque = { arg = 124, input = { -3, 0, 100 }, output = { 0, 0.029, 1.0 } },
        egt    = { arg = 121, input = { 0, 500, 600, 900, 1000 }, output = { 0, 0.508, 0.604, 0.904, 1.0 } },
        n2     = { arg = 122, input = { 0, 7200 }, output = { 0, 1.0 } },
        nr     = { arg = 123, input = { 0, 360 }, output = { 0, 1.0 } },
        n1     = { arg = 119, input = { 0, 50, 100, 109 }, output = { 0, 0.45, 0.91, 1.0 } },
    }
    M.GAUGES = G
    local RALT_DIGITS, RALT_FLAG, RALT_NEEDLE = { 468, 469, 470, 471 }, 467, 443

    -- piecewise linear y(x) over xs (ascending), clamped at the ends
    function M.interp(x, xs, ys)
        if x <= xs[1] then return ys[1] end
        for i = 2, #xs do
            if x <= xs[i] then
                local f = (x - xs[i - 1]) / (xs[i] - xs[i - 1])
                return ys[i - 1] + f * (ys[i] - ys[i - 1])
            end
        end
        return ys[#ys]
    end
    -- argument value -> instrument units
    function M.decode(name, v)
        local g = G[name]
        if not g or type(v) ~= "number" then return nil end
        return M.interp(v, g.output, g.input)
    end

    local function arg(n)
        if not ctx.argument then return nil end
        local ok, v = pcall(ctx.argument, n)
        if ok and type(v) == "number" and v == v then return v end
        return nil
    end
    local function gauge(name) return M.decode(name, arg(G[name].arg)) end

    local function exportCall(fname)
        if not ctx.export then return nil end
        local ok, E = pcall(ctx.export)
        if not ok or type(E) ~= "table" or type(E[fname]) ~= "function" then return nil end
        local ok2, v = pcall(E[fname])
        if ok2 then return v end
        return nil
    end
    local function exportNum(fname)
        local v = exportCall(fname)
        if type(v) == "number" and v == v then return v end
        return nil
    end

    -- radar altimeter digits (each 0-1 = 0-10) -> feet. floor() is right for
    -- both stepped and continuously rolling drums; the units drum is taken as is.
    -- The 1e-4 allows for single-precision argument values (0.7 -> 0.6999999);
    -- with rolling drums it reads up to 0.1 ft early at a thousand-foot roll-over.
    function M.decodeRadarDigits(d1, d2, d3, d4)
        local function dig(v) return math.floor(v * 10 + 1e-4) % 10 end
        return dig(d1) * 1000 + dig(d2) * 100 + dig(d3) * 10 + (d4 * 10) % 10
    end

    local lastRaltSrc
    local function radarAlt()
        local sim = exportNum("LoGetRadarAltimeter")
        if sim then sim = sim * M_TO_FT end
        local ft, src
        if cfg().crewRaltSource ~= "export" then
            local d = {}
            for i, n in ipairs(RALT_DIGITS) do d[i] = arg(n) end
            local flag = arg(RALT_FLAG)
            if d[1] and d[2] and d[3] and d[4] and not (flag and flag > 0.5) then
                local a = M.decodeRadarDigits(d[1], d[2], d[3], d[4])
                if sim and sim > 1550 then
                    ft, src = sim, "sim"                         -- above the APN-209 range
                elseif not sim or math.abs(a - sim) <= 30 + 0.15 * sim then
                    ft, src = a, "cockpit"
                end
            end
        end
        if not ft and sim then ft, src = sim, "sim" end
        if src ~= lastRaltSrc then
            lastRaltSrc = src
            logf("radar altitude from %s", tostring(src or "nowhere"))
        end
        return ft, src, sim
    end

    local function verticalFpm()
        local v = gauge("vvi")
        if v then return v, "gauge" end
        local e = exportNum("LoGetVerticalVelocity")
        if e then return e * MS_TO_FPM, "sim" end
        return nil
    end

    local function groundVelocity()
        local vel = exportCall("LoGetVectorVelocity")
        local sd
        if ctx.selfData then
            local ok, s = pcall(ctx.selfData)
            if ok and type(s) == "table" then sd = s end
        end
        if type(vel) ~= "table" and sd and type(sd.Velocity) == "table" then vel = sd.Velocity end
        if type(vel) ~= "table" or type(vel.x) ~= "number" or type(vel.z) ~= "number" then return nil end
        local gs = math.sqrt(vel.x * vel.x + vel.z * vel.z) * MS_TO_KT
        local h = sd and tonumber(sd.Heading)
        if not h then return gs end
        local fwd = (vel.x * math.cos(h) + vel.z * math.sin(h)) * MS_TO_KT
        local right = (-vel.x * math.sin(h) + vel.z * math.cos(h)) * MS_TO_KT
        return gs, fwd, right
    end

    -- v0.03: flag 8717 first (true / false); not known (flag 0): on the ground until the
    -- rotor has been up, then the radar altitude as the last fallback
    local S = {}
    M.S = S
    local function onGround(ralt)
        if ctx.onGround then
            local ok, g = pcall(ctx.onGround)
            if ok and type(g) == "boolean" then return g, "flag" end
        end
        if not S.rotorUp then return true, "rotor not up" end
        return ralt ~= nil and ralt < 1, "ralt"
    end

    -- v0.03: the rotor has been up (nr >= crewRotorArmRpm) since the start / entering the Huey;
    -- cleared when the rotor rpm can't be read, or on the ground with the rotor under 50 rpm
    local function rotorLatch()
        local nr = S.nr
        if nr == nil then
            S.rotorUp = false
        elseif nr >= num("crewRotorArmRpm") then
            if not S.rotorUp then logf("rotor up (%.0f rpm) - low rotor calls armed", nr) end
            S.rotorUp = true
        elseif S.rotorUp and S.ground and nr < 50 then
            S.rotorUp = false
            logf("rotor stopped on the ground - low rotor calls off until the rotor is up again")
        end
    end

    -- one snapshot of everything the calls need
    local function read()
        S.ralt, S.raltSrc, S.raltSim = radarAlt()
        S.vs, S.vsSrc = verticalFpm()
        S.ias = gauge("ias")
        local tas = exportNum("LoGetTrueAirSpeed")
        S.tas = tas and tas * MS_TO_KT or nil
        S.gs, S.fwd, S.right = groundVelocity()
        S.torque = gauge("torque")
        S.egt = gauge("egt")
        S.n2 = gauge("n2")
        S.nr = gauge("nr")
        S.n1 = gauge("n1")
        if not (S.egt and S.n1) then
            local e = exportCall("LoGetEngineInfo")
            if type(e) == "table" then
                if not S.n1 and type(e.RPM) == "table" then S.n1 = tonumber(e.RPM.left) end
                if not S.egt and type(e.Temperature) == "table" then S.egt = tonumber(e.Temperature.left) end
            end
        end
        S.ground, S.groundSrc = onGround(S.ralt)
        rotorLatch()
    end

    ---------------------------------------------------------------- speaking
    local lastCall = -1e9
    local pending = {}          -- list of { cat, key, t, make = fn -> file, words, who | nil }
    M.lastWords = nil

    M.allOn = true              -- master switch (M.toggleAll), not saved
    local function queue(cat, key, make)
        if not M.allOn then return end
        for i = #pending, 1, -1 do
            local p = pending[i]
            if p.cat == cat and (cat ~= "limits" or p.key == key) then table.remove(pending, i) end
        end
        pending[#pending + 1] = { cat = cat, key = key, t = ctx.now(), make = make }
    end

    local function speak(file, words, who)
        local t = ctx.now()
        lastCall = t
        M.lastWords = words
        if ctx.voice then
            if type(file) == "table" then                -- v0.03: several clips in a row
                if #file > 0 then pcall(ctx.voice, file, who) end   -- v0.04: as one line
            else
                pcall(ctx.voice, file, who)
            end
        end
        if type(file) == "table" then file = #file > 0 and table.concat(file, " ") or "text only" end
        local prefix = who == "crewchief" and "Crew chief: " or "Copilot: "
        if ctx.outText then pcall(ctx.outText, prefix .. words, 4) end
        logf("%s \"%s\" (%s) ralt %s ft, vs %s fpm, ias %s, tas %s, gs %s, tq %s, egt %s, nr %s, n2 %s",
            who, words, file,
            S.ralt and string.format("%.0f", S.ralt) or "-", S.vs and string.format("%.0f", S.vs) or "-",
            S.ias and string.format("%.0f", S.ias) or "-", S.tas and string.format("%.0f", S.tas) or "-",
            S.gs and string.format("%.1f", S.gs) or "-", S.torque and string.format("%.1f", S.torque) or "-",
            S.egt and string.format("%.0f", S.egt) or "-", S.nr and string.format("%.0f", S.nr) or "-",
            S.n2 and string.format("%.0f", S.n2) or "-")
    end

    local function dispatch()
        local t = ctx.now()
        for i = #pending, 1, -1 do
            local p = pending[i]
            if t - p.t > EXPIRE[p.cat] or not M.enabled[p.cat] then table.remove(pending, i) end
        end
        if #pending == 0 or t - lastCall < GAP_S then return end
        table.sort(pending, function(a, b)
            if PRIO[a.cat] ~= PRIO[b.cat] then return PRIO[a.cat] < PRIO[b.cat] end
            if a.cat == "limits" then return (LIMIT_ORDER[a.key] or 9) < (LIMIT_ORDER[b.key] or 9) end
            return a.t < b.t
        end)
        while #pending > 0 do
            local p = table.remove(pending, 1)
            local file, words, who = p.make()
            if file then speak(file, words, who); return end     -- nil: condition gone, try the next
        end
    end

    ---------------------------------------------------------------- approach
    local armed, prevRalt, lineUnits = {}, nil, nil
    local function rearmFt(ft) return ft + math.max(25, 0.2 * ft) end

    local function approach(airborne)
        local units = metric() and "metric" or "imperial"
        if units ~= lineUnits then              -- setting changed: re-arm silently from here
            if lineUnits ~= nil then logf("approach lines now %s", units) end
            lineUnits, prevRalt, armed = units, nil, {}
        end
        local set = LINESETS[units]
        local r = S.ralt
        if not r then prevRalt = nil; return end
        if prevRalt == nil then
            for i, l in ipairs(set) do armed[i] = r > l.ft end
            prevRalt = r
            return
        end
        local crossed
        for i, l in ipairs(set) do
            if armed[i] and prevRalt > l.ft and r <= l.ft then
                armed[i] = false
                crossed = l                         -- lines descending: last one is the lowest
            elseif not armed[i] and r > rearmFt(l.ft) then
                armed[i] = true
            end
        end
        prevRalt = r
        if crossed and airborne and M.enabled.approach and S.vs and S.vs < -num("crewApproachSinkFpm") then
            local l = crossed
            queue("approach", l.n, function()
                local file = string.format("cp_%d.ogg", l.n)
                if ctx.soundExists then
                    local ok, has = pcall(ctx.soundExists, file)
                    if not (ok and has) then
                        logf("%s not in the Sounds folder - text only", file)
                        file = {}
                    end
                end
                return file, LINE_WORDS[l.n], "copilot"
            end)
        end
    end

    ---------------------------------------------------------------- vortex ring
    local vrsSince, lastVrs = nil, -1e9
    local function vrsSpeed()
        if S.tas then return S.tas end
        if S.ias then return S.ias end
        return S.gs
    end
    local function vrsCondition(airborne)
        local spd = vrsSpeed()
        return airborne and S.vs ~= nil and S.vs < -num("crewVrsSinkFpm")
            and spd ~= nil and spd < num("crewVrsSpeedKt")
            and (S.torque == nil or S.torque >= num("crewVrsMinTorquePsi"))
            and (S.ralt == nil or S.ralt > num("crewVrsMinFt"))
    end
    local function vortex(airborne, t)
        if not (M.enabled.vortex and vrsCondition(airborne)) then vrsSince = nil; return end
        vrsSince = vrsSince or t
        if t - vrsSince >= 1.0 and t - lastVrs >= 8 then
            lastVrs = t
            queue("vortex", "vrs", function()
                if not vrsCondition(not S.ground) then return nil end
                return "cp_sinkrate.ogg", "Sink rate, watch your descent", "copilot"
            end)
        end
    end

    ---------------------------------------------------------------- hover / touchdown
    local driftSince, driftDir, lastDriftCall, lastDriftDir = nil, nil, -1e9, nil
    local airSince, groundSince, touchArmed = nil, nil, false
    local hoverEstablished, stillSince = false, nil
    local DRIFT_WORDS = { left = "Drifting left", right = "Drifting right", forward = "Drifting forward", back = "Drifting back" }

    local function currentDrift()
        if not (S.fwd and S.right) then return nil end
        local lim = num("crewDriftKt")
        local af, ar = math.abs(S.fwd), math.abs(S.right)
        if math.max(af, ar) < lim then return nil end
        if ar >= af then return S.right > 0 and "right" or "left" end
        return S.fwd > 0 and "forward" or "back"
    end
    local function hoverWindow(airborne)
        return airborne and S.ralt ~= nil and S.ralt <= num("crewHoverMaxFt")
            and S.gs ~= nil and S.gs < num("crewHoverMaxGsKt")
    end

    local function hover(airborne, t)
        -- touchdown
        if airborne then
            groundSince = nil
            airSince = airSince or t
            if t - airSince >= 3 then touchArmed = true end
        else
            airSince = nil
            groundSince = groundSince or t
            if touchArmed and t - groundSince >= 0.4 then
                touchArmed = false
                if M.enabled.hover then
                    queue("hover", "touchdown", function()
                        if not S.ground then return nil end
                        return "cc_skids_down.ogg", "Skids down", "crewchief"
                    end)
                end
            end
        end
        -- drift: only from an established hover (ground speed under 1 kt for 3 s
        -- inside the hover window); over 5 kt counts as deliberate movement
        -- (hover taxi, approach still decelerating) and ends the hover.
        local inWin = M.enabled.hover and hoverWindow(airborne)
        if not inWin or S.gs > num("crewDriftMaxKt") then
            hoverEstablished, stillSince = false, nil
        elseif S.gs < 1 then
            stillSince = stillSince or t
            if t - stillSince >= 3 then hoverEstablished = true end
        else
            stillSince = nil
        end
        local dir = hoverEstablished and currentDrift() or nil
        if dir ~= driftDir then driftDir, driftSince = dir, dir and t or nil end
        if dir and t - driftSince >= 1.0 then
            local gap = (dir == lastDriftDir) and 6 or 3
            if t - lastDriftCall >= gap then
                lastDriftCall, lastDriftDir = t, dir
                queue("hover", "drift", function()
                    local d = hoverEstablished and hoverWindow(not S.ground) and currentDrift()
                    if not d then return nil end
                    return "cc_drift_" .. d .. ".ogg", DRIFT_WORDS[d], "crewchief"
                end)
            end
        end
    end

    ---------------------------------------------------------------- limits
    local over = {}             -- key -> true while an exceedance has been called / queued
    local rotorSaid = nil       -- lowest rotor figure said in this low rotor exceedance

    function M.rotorFigure(nr)
        local b = math.floor(nr / 5 + 0.5) * 5
        if b > 305 then b = 305 end
        if b < 285 or cfg().crewRotorFigures == false then return nil end
        return b
    end

    local function rotorLowActive(airborne)
        if not S.nr then return false end
        if not S.rotorUp then return false end      -- v0.03: not before the rotor has been up
        if not airborne then return false end        -- v0.02 (DCSCrew v1.01): never on the ground
        if S.ralt and S.ralt < 15 and S.torque and S.torque < 5 then return false end
        return true
    end

    local function limitCall(key, cond, rearm, make)
        if cond and not over[key] then
            over[key] = true
            queue("limits", key, make)
        elseif over[key] and rearm then
            over[key] = nil
        end
    end

    local function limits(airborne)
        if not M.enabled.limits then return end
        local tqMax = num("crewTorqueMaxPsi")
        local tq = S.torque
        limitCall("torque", tq and tq > tqMax, tq == nil or tq < tqMax - 2, function()
            if not (S.torque and S.torque > tqMax - 2) then return nil end
            return "cp_torque.ogg", "Torque limit", "copilot"
        end)
        local egt, nr = S.egt, S.nr
        local egtMax, egtStart = num("crewEgtMaxC"), num("crewEgtStartMaxC")
        local egtOver = egt and ((egt > egtMax and (airborne or (nr and nr > 290))) or egt > egtStart)
        limitCall("egt", egtOver, egt == nil or egt < num("crewEgtRearmC"), function()
            if not (S.egt and S.egt > num("crewEgtRearmC")) then return nil end
            return "cp_egt_high.ogg", "EGT high", "copilot"
        end)
        local n1 = S.n1
        local n1Max = num("crewN1MaxPct")
        limitCall("n1", n1 and n1 > n1Max, n1 == nil or n1 < n1Max - 1.5, function()
            if not (S.n1 and S.n1 > n1Max - 1.5) then return nil end
            return "cp_n1_high.ogg", "N-one high", "copilot"
        end)
        local hi = num("crewRotorHighRpm")
        limitCall("rotorHigh", nr and nr > hi, nr == nil or nr < hi - 5, function()
            if not (S.nr and S.nr > hi - 5) then return nil end
            return "cp_rotor_high.ogg", "High rotor", "copilot"
        end)
        -- low rotor: a call for each lower figure
        local lo = num("crewRotorLowRpm")
        local active = rotorLowActive(airborne)
        if active and nr < lo then
            local fig = M.rotorFigure(nr) or 0
            if not over.rotorLow or (rotorSaid and fig < rotorSaid) then
                over.rotorLow = true
                rotorSaid = fig
                queue("limits", "rotorLow", function()
                    if not (S.nr and S.nr < lo + 5 and rotorLowActive(not S.ground)) then return nil end
                    local f = M.rotorFigure(S.nr)
                    rotorSaid = math.min(rotorSaid or 999, f or 0)
                    if f then return string.format("cp_lowrotor_%d.ogg", f), "Low rotor, " .. ROTOR_WORDS[f], "copilot" end
                    return "cp_lowrotor.ogg", "Low rotor, low rotor", "copilot"
                end)
            end
        elseif over.rotorLow and (nr == nil or nr > lo + 10 or not active) then
            over.rotorLow, rotorSaid = nil, nil
        end
        local n2 = S.n2
        local eLo = num("crewEngineLowRpm")
        local rotorOk = nr == nil or nr >= lo
        limitCall("engineLow", airborne and S.rotorUp and n2 and n2 < eLo and rotorOk, n2 == nil or n2 > eLo + 200, function()
            if not (S.n2 and S.n2 < eLo + 200 and (S.nr == nil or S.nr >= lo) and not S.ground and S.rotorUp) then return nil end
            return "cp_engine_low.ogg", "Engine RPM low", "copilot"
        end)
    end

    ---------------------------------------------------------------- hover torque (v0.03)
    -- number clips as the copilot readouts use them: d_0-9, n_10-19, n_20-90, n_hundred, w_and
    function M.numberClips(n)
        local out = {}
        n = math.floor((tonumber(n) or 0) + 0.5)
        if n < 0 then n = 0 end
        if n > 999 then n = 999 end
        if n >= 100 then
            out[#out + 1] = "d_" .. math.floor(n / 100) .. ".ogg"
            out[#out + 1] = "n_hundred.ogg"
            n = n % 100
            if n == 0 then return out end
            out[#out + 1] = "w_and.ogg"
        end
        if n < 10 then out[#out + 1] = "d_" .. n .. ".ogg"
        elseif n < 20 then out[#out + 1] = "n_" .. n .. ".ogg"
        else
            out[#out + 1] = "n_" .. (math.floor(n / 10) * 10) .. ".ogg"
            if n % 10 > 0 then out[#out + 1] = "d_" .. (n % 10) .. ".ogg" end
        end
        return out
    end

    local HT = { takeoffArmed = false, flown = false, toSince = nil, slowSince = nil }
    M.HT = HT
    local function hoverTorqueMake()
        if not (S.torque and not S.ground) then return nil end
        local psi = math.floor(S.torque + 0.5)
        if psi < 0 then psi = 0 end
        local words = "Hovering at " .. psi .. " psi"
        local okE, has = true, true
        if ctx.soundExists then okE, has = pcall(ctx.soundExists, "cp_hovering_at.ogg") end
        if not (okE and has) then
            logf("cp_hovering_at.ogg not in the Sounds folder - text only")
            return {}, words, "copilot"
        end
        local files = { "cp_hovering_at.ogg" }
        for _, f in ipairs(M.numberClips(psi)) do files[#files + 1] = f end
        local okP, hasP = true, true
        if ctx.soundExists then okP, hasP = pcall(ctx.soundExists, "w_psi.ogg") end
        if okP and hasP then files[#files + 1] = "w_psi.ogg"
        else logf("w_psi.ogg not in the Sounds folder - said without the unit") end
        return files, words, "copilot"
    end
    local function hoverTorque(airborne, t)
        if not airborne then                     -- on the ground: take-off check armed, flight over
            HT.takeoffArmed, HT.flown, HT.toSince, HT.slowSince, HT.callAlt = true, false, nil, nil, nil
            return
        end
        local r, gs = S.ralt, S.gs
        -- v1.09: after a call the flown gate stays shut until the helicopter has
        -- moved (ground speed over 2 x crewHoverTqSlowKt, or the radar altitude more than
        -- max(20 ft, 20 %) from the call height) - no repeat every 3 s in a hover above 50 ft
        if HT.callAlt then
            local moved = (gs and gs > 2 * num("crewHoverTqSlowKt"))
                or (r and math.abs(r - HT.callAlt) > math.max(20, 0.2 * HT.callAlt))
            if moved then HT.callAlt = nil end
        end
        if not HT.callAlt and ((r and r > num("crewHoverTqFlownFt")) or (gs and gs > num("crewHoverTqFlownKt"))) then
            HT.flown, HT.takeoffArmed = true, false
        end
        local slow = gs ~= nil and gs < num("crewHoverTqSlowKt")
            and (S.vs == nil or math.abs(S.vs) < num("crewHoverTqMaxVsFpm"))   -- v0.04
        local hold = num("crewHoverTqHoldS")
        if slow and S.torque then HT.slowSince = HT.slowSince or t else HT.slowSince = nil end
        -- v1.13: no height band (crewHoverTqMinFt / crewHoverTqMaxFt removed;
        -- the keys in an old saved config are not read). Airborne, slow and level is enough.
        if HT.takeoffArmed and slow and S.torque then HT.toSince = HT.toSince or t else HT.toSince = nil end
        if not M.enabled.hovertq then return end
        if HT.takeoffArmed and HT.toSince and t - HT.toSince >= hold then
            HT.takeoffArmed, HT.toSince, HT.callAlt = false, nil, r or 0
            queue("hovertq", "takeoff", hoverTorqueMake)
        elseif HT.flown and HT.slowSince and t - HT.slowSince >= hold then
            HT.flown, HT.slowSince, HT.callAlt = false, nil, r or 0
            queue("hovertq", "landing", hoverTorqueMake)
        end
    end

    ---------------------------------------------------------------- raw log
    local lastRaw = -1e9
    local function rawLog(t, airborne)
        if not airborne or t - lastRaw < RAW_LOG_S then return end
        lastRaw = t
        local function a(n) local v = arg(n); return v and string.format("%.4f", v) or "-" end
        local function f(v, p) return v and string.format(p or "%.0f", v) or "-" end
        logf("raw ralt 468=%s 469=%s 470=%s 471=%s flag467=%s needle443=%s -> %s ft (%s), sim %s ft; " ..
            "vsi134=%s -> %s fpm (%s); ias117=%s -> %s kt, tas %s kt, gs %s kt; tq124=%s -> %s psi; " ..
            "egt121=%s -> %s C; n2_122=%s -> %s; nr123=%s -> %s; n1_119=%s -> %s %%",
            a(468), a(469), a(470), a(471), a(467), a(443), f(S.ralt), tostring(S.raltSrc), f(S.raltSim),
            a(134), f(S.vs), tostring(S.vsSrc), a(117), f(S.ias), f(S.tas), f(S.gs, "%.1f"),
            a(124), f(S.torque, "%.1f"), a(121), f(S.egt), a(122), f(S.n2), a(123), f(S.nr), a(119), f(S.n1, "%.1f"))
    end

    ---------------------------------------------------------------- interface
    local lastPoll = -1e9

    function M.frame(inHuey)
        if inHuey == false then          -- v0.03: left the Huey / other slot: the rotor latch starts again
            if S.rotorUp then S.rotorUp = false end
            HT.takeoffArmed, HT.flown, HT.toSince, HT.slowSince, HT.callAlt = false, false, nil, nil, nil
            return
        end
        local ok, t = pcall(ctx.now)
        if not ok or type(t) ~= "number" then return end
        if t - lastPoll < POLL_S then
            if t > lastPoll then dispatch() end
            return
        end
        lastPoll = t
        read()
        local airborne = not S.ground
        limits(airborne)
        vortex(airborne, t)
        approach(airborne)
        hover(airborne, t)
        hoverTorque(airborne, t)
        rawLog(t, airborne)
        dispatch()
    end

    -- name: "approach" / "vortex" / "hover" / "limits" / "all"; on: true / false / "toggle"
    function M.set(name, on)
        local list = name == "all" and FEATURES or { name }
        for _, f in ipairs(list) do
            if CFGKEY[f] == nil then return "unknown crew call group: " .. tostring(name) end
            local want = on
            if on == "toggle" then want = not M.enabled[f] end
            want = want and true or false
            M.enabled[f] = want
            cfg()[CFGKEY[f]] = want
            if not want then
                for i = #pending, 1, -1 do if pending[i].cat == f then table.remove(pending, i) end end
            end
        end
        if ctx.saveConfig then pcall(ctx.saveConfig) end
        local parts = {}
        for _, f in ipairs(FEATURES) do parts[#parts + 1] = f .. (M.enabled[f] and " on" or " off") end
        local msg = "Crew calls: " .. table.concat(parts, ", ")
        logf("%s", msg)
        return msg
    end

    -- Settings > Crew Calls: all calls off, or back on with the configured groups.
    -- Returns true when the calls are on afterwards. State tracking goes on while
    -- off, so nothing piles up and nothing is said for what happened meanwhile.
    function M.toggleAll()
        M.allOn = not M.allOn
        if not M.allOn then pending = {} end
        logf("all crew calls %s", M.allOn and "on" or "off")
        if ctx.outText then pcall(ctx.outText, "Copilot: crew calls " .. (M.allOn and "ON" or "OFF"), 4) end
        return M.allOn
    end

    function M.status()
        local function f(v, p) return v and string.format(p or "%.0f", v) or "-" end
        local off = {}
        for _, n in ipairs(FEATURES) do if not M.enabled[n] then off[#off + 1] = n end end
        return string.format("RA %s %s%s  VS %s  KT %s  TQ %s  EGT %s  NR %s  N2 %s%s",
            f(S.ralt and (metric() and S.ralt / M_TO_FT or S.ralt)), metric() and "m" or "ft",
            S.raltSrc == "sim" and " (sim ralt)" or "", f(S.vs),
            f(S.tas or S.ias), f(S.torque), f(S.egt), f(S.nr), f(S.n2),
            M.allOn and (#off > 0 and ("  off: " .. table.concat(off, ",")) or "") or "  crew calls OFF")
    end

    function M.missionStart()
        pending, armed, prevRalt, over, rotorSaid = {}, {}, nil, {}, nil
        lineUnits = nil
        lastCall, lastPoll, lastRaw, lastVrs, vrsSince = -1e9, -1e9, -1e9, -1e9, nil
        driftSince, driftDir, lastDriftCall, lastDriftDir = nil, nil, -1e9, nil
        airSince, groundSince, touchArmed = nil, nil, false
        hoverEstablished, stillSince = false, nil
        HT.takeoffArmed, HT.flown, HT.toSince, HT.slowSince, HT.callAlt = false, false, nil, nil, nil
        lastRaltSrc, M.lastWords = nil, nil
        for k in pairs(S) do S[k] = nil end
        for _, f in ipairs(FEATURES) do M.enabled[f] = cfg()[CFGKEY[f]] ~= false end
    end
    M.missionStop = M.missionStart

    return M
end
