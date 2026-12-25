-- Crew/CrewCalls.lua  v1.00 (DCSCrew 1.30, Polychop SA342 Gazelle, all variants)
-- Copilot voice calls for the Gazelle, made from the OH-6A CrewCalls (same
-- interface: GAUGES / decode / encode / status / set / toggleAll / frame /
-- missionStart / missionStop; same call logic, priorities and timing).
-- Same voice as the OH-6A copilot (algenib): the OH-6A clips are reused where the
-- words are the same; new words ("T4 high", "NG high") have their own clips since v1.40 (cp_t4_high, cp_ng_high)
-- exist; "Hovering at NN percent" is built from the Common number clips + w_percent.
-- NOT TESTED IN DCS. Every gauge scale below comes from the Gazelle's
-- Cockpit\Scripts\mainpanel_init.lua tables and every limit from the SA342 manual /
-- Chuck's guide (ASSUMED); the "CrewCalls: raw ..." lines (every 60 s airborne) show them.
--
-- Height: the sim's height above ground (LoGetAltitudeAboveGroundLevel, else
-- LoGetRadarAltimeter), skid offset learned on the ground, as the OH-6A. The
-- Gazelle's own radar altimeter needle (arg 94, metres) is only logged (it can
-- be switched off and reads to 850 m).
--
-- Calls (config key in brackets):
--  approach [crewApproach]  500 / 300 / 200 / 100 / 50 ft (metric 200 / 100 / 50 / 20 m)
--  vortex   [crewVortex]    descent over 800 fpm under 30 kt with torque 20 % or more,
--                           above 20 ft (ASSUMED, the UH-1H / OH-6A figures)
--  hover    [crewHover]     drift calls below 15 ft, "Skids down"
--  limits   [crewLimits]    each once, with hysteresis (ASSUMED from the manual / guide):
--      torque over 95 % (the torque lamp blinks at 95 %, steady at 100 %)   "Torque limit"
--        re-arm under 92 %
--      T4 over 550 C (red line) with the rotor over 360 rpm or airborne, or over
--        750 C at any time (ASSUMED)                                        "T4 high" (cp_t4_high.ogg)
--        re-arm under 540 C
--      NG over 44300 rpm (the NG alarm; maximum 45000)                      "NG high" (cp_ng_high.ogg)
--        re-arm under 44000
--      rotor over 430 rpm (red)                                             "High rotor"
--        re-arm under 420
--      rotor under 360 rpm (bottom of the green arc 360-400), a second call
--        under 330 rpm; re-arm over 370. Only airborne, after the rotor was
--        up (200 rpm), not below 15 ft with torque under 5 %              "Low rotor, low rotor"
--      (no N2 call: the Astazou is a single-shaft turbine)
--  hovertq  [hoverTorqueCall]  "Hovering at 62 percent" (cp_hovering_at.ogg + numbers +
--      w_percent.ogg), the OH-6A rules.
--
-- Gauges (device 0 arguments, mainpanel_init.lua tables, output -> input):
--   16 torque %, 15 T4 C, 135 NG rpm (key "n1"), 52 rotor rpm, 94 radar altimeter m.
--   Vertical speed, airspeed and ground speed come from Export only.
--
-- ctx: log, now, config, saveConfig (optional), argument(n), getDevice(id),
--      selfData(), export(), voice(file, who), outText(msg, sec), onGround(),
--      soundExists(file) (optional)

return function(ctx)
    local M = {}
    local POLL_S, GAP_S, RAW_LOG_S = 0.2, 2.0, 60
    local MS_TO_FPM, MS_TO_KT, M_TO_FT = 196.850394, 1.94384449, 3.2808399
    M.GAP_S, M.POLL_S = GAP_S, POLL_S

    local DEF = {
        crewApproachSinkFpm = 200,
        crewVrsSinkFpm = 800, crewVrsSpeedKt = 30, crewVrsMinTorquePct = 20, crewVrsMinFt = 20,   -- ASSUMED (UH-1H)
        crewTorqueMaxPct = 95, crewTorqueRearmPct = 92,           -- torque lamp blinks at 95 %
        crewTotMaxC = 550, crewTotRearmC = 540, crewTotTransientC = 750, crewTotRotorRpm = 360,   -- T4 red 550 C; 750 ASSUMED
        crewNgMaxRpm = 44300, crewNgRearmRpm = 44000,             -- NG alarm over 44300 rpm
        crewRotorHighRpm = 430, crewRotorHighRearmRpm = 420,      -- NR red 430
        crewRotorLowRpm = 360, crewRotorLow2Rpm = 330, crewRotorLowRearmRpm = 370,   -- green 360-400; 330 ASSUMED
        crewRotorArmRpm = 200,                                    -- ASSUMED
        crewHoverTqSlowKt = 5, crewHoverTqHoldS = 3,
        crewHoverTqFlownFt = 50, crewHoverTqFlownKt = 30, crewHoverTqMaxVsFpm = 200,
        crewAglLearnMaxFt = 15,
        crewHoverMaxFt = 15, crewHoverMaxGsKt = 10, crewDriftKt = 2, crewDriftMaxKt = 5,   -- UH-1H crew chief
    }
    M.DEF = DEF
    local FEATURES = { "approach", "vortex", "hover", "limits", "hovertq" }
    local CFGKEY = { approach = "crewApproach", vortex = "crewVortex", hover = "crewHover", limits = "crewLimits",
        hovertq = "hoverTorqueCall" }
    local LINE_WORDS = { [500] = "Five hundred", [300] = "Three hundred", [200] = "Two hundred",
        [100] = "One hundred", [50] = "Fifty", [20] = "Twenty" }
    local LINESETS = { imperial = {}, metric = {} }
    for _, n in ipairs({ 500, 300, 200, 100, 50 }) do
        LINESETS.imperial[#LINESETS.imperial + 1] = { ft = n, n = n, unit = "ft" }
    end
    for _, n in ipairs({ 200, 100, 50, 20 }) do
        LINESETS.metric[#LINESETS.metric + 1] = { ft = n * M_TO_FT, n = n, unit = "m" }
    end
    M.LINESETS = LINESETS
    local PRIO = { limits = 1, vortex = 2, approach = 3, hovertq = 4, hover = 5 }
    local EXPIRE = { limits = 8, vortex = 4, approach = 3, hovertq = 4, hover = 2 }
    local LIMIT_ORDER = { rotorLow = 1, rotorHigh = 2, torque = 3, tot = 4, n1 = 5 }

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
    local function metric() return cfg().units == "metric" end
    M.metric = metric
    local function hasSound(file)
        if not ctx.soundExists then return true end
        local ok, has = pcall(ctx.soundExists, file)
        return ok and has and true or false
    end

    M.enabled = {}
    for _, f in ipairs(FEATURES) do M.enabled[f] = cfg()[CFGKEY[f]] ~= false end

    ---------------------------------------------------------------- gauges
    local function steps(a, b, d) local t = {}; for x = a, b, d do t[#t + 1] = x end; return t end
    local RALT_IN = { 0, 5, 10, 20 }
    for _, x in ipairs(steps(30, 150, 10)) do RALT_IN[#RALT_IN + 1] = x end
    for _, x in ipairs(steps(200, 850, 50)) do RALT_IN[#RALT_IN + 1] = x end
    local G = {
        -- "n1" is the Gazelle's NG (gas generator rpm), kept under the OH-6A key
        torque = { arg = 16, input = steps(0, 110, 5),
                   output = { 0.085, 0.13, 0.172, 0.214, 0.253, 0.289, 0.326, 0.362, 0.395, 0.43, 0.466, 0.501,
                              0.537, 0.573, 0.607, 0.639, 0.676, 0.71, 0.746, 0.785, 0.826, 0.865, 0.908 } },
        tot    = { arg = 15, input = steps(0, 800, 100),
                   output = { 0.1575, 0.228, 0.3, 0.3845, 0.473, 0.577, 0.676, 0.772, 0.8625 } },
        n1     = { arg = 135, input = { 0, 5000, 10000, 15000, 20000, 25000, 29000, 35000, 40000, 43500, 45000, 50000 },
                   output = { 0.095, 0.181, 0.263, 0.346, 0.424, 0.505, 0.572, 0.665, 0.748, 0.802, 0.828, 0.909 } },
        nr     = { arg = 52, input = { 0, 50, 100, 150, 200, 250, 262, 316.29, 361.05, 387, 400, 450 },
                   output = { 0.096, 0.191, 0.283, 0.374, 0.461, 0.549, 0.57, 0.665, 0.748, 0.802, 0.811, 0.904 } },
        ralt   = { arg = 94, input = RALT_IN,
                   output = { 0, 0.019, 0.035, 0.072, 0.109, 0.147, 0.18, 0.214, 0.247, 0.283, 0.316, 0.345, 0.376,
                              0.407, 0.438, 0.469, 0.501, 0.564, 0.606, 0.648, 0.676, 0.706, 0.732, 0.756, 0.775,
                              0.794, 0.811, 0.829, 0.843, 0.858, 0.87 } },
    }
    M.GAUGES = G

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
    -- argument value -> instrument units (torque %, T4 C, NG rpm, rotor rpm, radar alt m)
    function M.decode(name, v)
        local g = G[name]
        if not g or type(v) ~= "number" then return nil end
        return M.interp(v, g.output, g.input)
    end
    -- instrument units -> argument value (the tests use it)
    function M.encode(name, x)
        return M.interp(x, G[name].input, G[name].output)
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

    ---------------------------------------------------------------- height above ground
    local S = {}
    M.S = S
    local aglOffset, lastHgtSrc = nil, nil      -- learned skid offset (ft)

    local function heightRaw()
        local v = exportNum("LoGetAltitudeAboveGroundLevel")
        if v then return v * M_TO_FT, "agl" end
        v = exportNum("LoGetRadarAltimeter")
        if v then return v * M_TO_FT, "ralt" end
        return nil, nil
    end
    local function offsetFt()
        local c = tonumber(cfg().crewAglOffsetFt)
        if c then return c end
        return aglOffset or 0
    end
    M.offsetFt = offsetFt

    local function onGround(h)
        if ctx.onGround then
            local ok, g = pcall(ctx.onGround)
            if ok and type(g) == "boolean" then return g, "flag" end
        end
        if not S.rotorUp then return true, "rotor not up" end
        return h ~= nil and h < 1, "agl"
    end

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

    local function read()
        local raw, src = heightRaw()
        S.hgtRaw, S.hgtSrc = raw, src
        if src ~= lastHgtSrc then
            lastHgtSrc = src
            logf("height above ground from %s (the radar altimeter needle, arg 94, is only logged)",
                src == "agl" and "LoGetAltitudeAboveGroundLevel" or src == "ralt" and "LoGetRadarAltimeter" or "nowhere")
        end
        S.agl = raw and math.max(0, raw - offsetFt()) or nil
        local vs = exportNum("LoGetVerticalVelocity")
        if vs then S.vs, S.vsSrc = vs * MS_TO_FPM, "sim" else S.vs, S.vsSrc = nil, nil end
        if S.vs == nil then S.vsSrc = nil end
        local tas, ias = exportNum("LoGetTrueAirSpeed"), exportNum("LoGetIndicatedAirSpeed")
        S.tas = tas and tas * MS_TO_KT or nil
        S.ias = ias and ias * MS_TO_KT or nil
        S.gs, S.fwd, S.right = groundVelocity()
        S.torque = gauge("torque")
        S.tot = gauge("tot")
        S.n1 = gauge("n1")
        S.ralt = gauge("ralt")
        S.nr = gauge("nr")
        if not (S.tot and S.n1) then
            local e = exportCall("LoGetEngineInfo")
            if type(e) == "table" then
                -- LoGetEngineInfo RPM is in % - taken as % of the 43500 rpm nominal NG (ASSUMED)
                if not S.n1 and type(e.RPM) == "table" and tonumber(e.RPM.left) then S.n1 = tonumber(e.RPM.left) * 435 end
                if not S.tot and type(e.Temperature) == "table" then S.tot = tonumber(e.Temperature.left) end
            end
        end
        S.ground, S.groundSrc = onGround(S.agl)
        -- learn the skid offset on the ground (flag only, low readings only: not a deck)
        if S.ground and S.groundSrc == "flag" and raw and raw >= 0 and raw <= num("crewAglLearnMaxFt") then
            if aglOffset == nil then
                aglOffset = raw
                logf("skid offset %.1f ft (sim height on the ground)", raw)
            else
                aglOffset = aglOffset + 0.2 * (raw - aglOffset)
            end
            S.agl = math.max(0, raw - offsetFt())
        end
        rotorLatch()
    end

    ---------------------------------------------------------------- speaking
    local lastCall = -1e9
    local pending = {}
    M.lastWords = nil
    M.allOn = true
    local function queue(cat, key, make)
        if not M.allOn then return end
        for i = #pending, 1, -1 do
            local p = pending[i]
            if p.cat == cat and (cat ~= "limits" or p.key == key) then table.remove(pending, i) end
        end
        pending[#pending + 1] = { cat = cat, key = key, t = ctx.now(), make = make }
    end

    local function f0(v, p) return v and string.format(p or "%.0f", v) or "-" end
    local function speak(file, words)
        lastCall = ctx.now()
        M.lastWords = words
        if ctx.voice then
            if type(file) == "table" then
                if #file > 0 then pcall(ctx.voice, file, "copilot") end
            else
                pcall(ctx.voice, file, "copilot")
            end
        end
        if type(file) == "table" then file = #file > 0 and table.concat(file, " ") or "text only" end
        if ctx.outText then pcall(ctx.outText, "Copilot: " .. words, 4) end
        logf("copilot \"%s\" (%s) agl %s ft (%s), vs %s fpm, ias %s, tas %s, gs %s, tq %s %%, t4 %s, nr %s, ng %s",
            words, file, f0(S.agl), tostring(S.hgtSrc), f0(S.vs), f0(S.ias), f0(S.tas), f0(S.gs, "%.1f"),
            f0(S.torque, "%.1f"), f0(S.tot), f0(S.nr), f0(S.n1))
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
            local file, words = p.make()
            if file then speak(file, words); return end
        end
    end
    -- a single clip, or text only ({}) when it is missing
    local function clip(file)
        if hasSound(file) then return file end
        logf("%s not in the Sounds folder - text only", file)
        return {}
    end

    ---------------------------------------------------------------- approach
    local armed, prevHgt, lineUnits = {}, nil, nil
    local function rearmFt(ft) return ft + math.max(25, 0.2 * ft) end

    local function approach(airborne)
        local units = metric() and "metric" or "imperial"
        if units ~= lineUnits then
            if lineUnits ~= nil then logf("height lines now %s", units) end
            lineUnits, prevHgt, armed = units, nil, {}
        end
        local set = LINESETS[units]
        local h = S.agl
        if not h then prevHgt = nil; return end
        if prevHgt == nil then
            for i, l in ipairs(set) do armed[i] = h > l.ft end
            prevHgt = h
            return
        end
        local crossed
        for i, l in ipairs(set) do
            if armed[i] and prevHgt > l.ft and h <= l.ft then
                armed[i] = false
                crossed = l
            elseif not armed[i] and h > rearmFt(l.ft) then
                armed[i] = true
            end
        end
        prevHgt = h
        if crossed and airborne and M.enabled.approach and S.vs and S.vs < -num("crewApproachSinkFpm") then
            local l = crossed
            queue("approach", l.n, function()
                return clip(string.format("cp_%d.ogg", l.n)), LINE_WORDS[l.n]
            end)
        end
    end

    ---------------------------------------------------------------- vortex ring
    local vrsSince, lastVrs = nil, -1e9
    local function vrsCondition(airborne)
        local spd = S.tas or S.ias or S.gs
        return airborne and S.vs ~= nil and S.vs < -num("crewVrsSinkFpm")
            and spd ~= nil and spd < num("crewVrsSpeedKt")
            and (S.torque == nil or S.torque >= num("crewVrsMinTorquePct"))
            and (S.agl == nil or S.agl > num("crewVrsMinFt"))
    end
    local function vortex(airborne, t)
        if not (M.enabled.vortex and vrsCondition(airborne)) then vrsSince = nil; return end
        vrsSince = vrsSince or t
        if t - vrsSince >= 1.0 and t - lastVrs >= 8 then
            lastVrs = t
            queue("vortex", "vrs", function()
                if not vrsCondition(not S.ground) then return nil end
                return "cp_sinkrate.ogg", "Sink rate, watch your descent"
            end)
        end
    end

    ---------------------------------------------------------------- drift / touchdown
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
        return airborne and S.agl ~= nil and S.agl <= num("crewHoverMaxFt")
            and S.gs ~= nil and S.gs < num("crewHoverMaxGsKt")
    end

    local function hover(airborne, t)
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
                        return clip("cp_skids_down.ogg"), "Skids down"
                    end)
                end
            end
        end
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
                    return clip("cp_drift_" .. d .. ".ogg"), DRIFT_WORDS[d]
                end)
            end
        end
    end

    ---------------------------------------------------------------- limits
    local over = {}
    local lowStage = nil        -- 1 after the first low rotor call, 2 after the second

    local function rotorLowActive(airborne)
        if not S.nr or not S.rotorUp or not airborne then return false end
        if S.agl and S.agl < 15 and S.torque and S.torque < 5 then return false end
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
        local tqMax, tqRe = num("crewTorqueMaxPct"), num("crewTorqueRearmPct")
        local tq = S.torque
        limitCall("torque", tq and tq > tqMax, tq == nil or tq < tqRe, function()
            if not (S.torque and S.torque > tqRe) then return nil end
            return "cp_torque.ogg", "Torque limit"
        end)
        local tot, nr = S.tot, S.nr
        local totRe = num("crewTotRearmC")
        local totOver = tot and ((tot > num("crewTotMaxC") and (airborne or (nr and nr > num("crewTotRotorRpm"))))
            or tot > num("crewTotTransientC"))
        limitCall("tot", totOver, tot == nil or tot < totRe, function()
            if not (S.tot and S.tot > totRe) then return nil end
            return clip("cp_t4_high.ogg"), "T4 high"
        end)
        local n1, n1Re = S.n1, num("crewNgRearmRpm")
        limitCall("n1", n1 and n1 > num("crewNgMaxRpm"), n1 == nil or n1 < n1Re, function()
            if not (S.n1 and S.n1 > n1Re) then return nil end
            return clip("cp_ng_high.ogg"), "NG high"
        end)
        local hiRe = num("crewRotorHighRearmRpm")
        limitCall("rotorHigh", nr and nr > num("crewRotorHighRpm"), nr == nil or nr < hiRe, function()
            if not (S.nr and S.nr > hiRe) then return nil end
            return "cp_rotor_high.ogg", "High rotor"
        end)
        -- low rotor: a call under 360 rpm, a second one under 330 rpm
        local lo, lo2, loRe = num("crewRotorLowRpm"), num("crewRotorLow2Rpm"), num("crewRotorLowRearmRpm")
        local active = rotorLowActive(airborne)
        if active and nr < lo then
            local stage = nr < lo2 and 2 or 1
            if not lowStage or stage > lowStage then
                lowStage = stage
                queue("limits", "rotorLow", function()
                    if not (S.nr and S.nr < loRe and rotorLowActive(not S.ground)) then return nil end
                    return "cp_lowrotor.ogg", "Low rotor, low rotor"
                end)
            end
        elseif lowStage and (nr == nil or nr > loRe or not active) then
            lowStage = nil
        end
    end

    ---------------------------------------------------------------- hover torque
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

    local HT = { takeoffArmed = false, flown = false, toSince = nil, slowSince = nil, callAlt = nil }
    M.HT = HT
    local function hoverTorqueMake()
        if not (S.torque and not S.ground) then return nil end
        local pct = math.floor(S.torque + 0.5)
        if pct < 0 then pct = 0 end
        local words = "Hovering at " .. pct .. " percent"
        if not hasSound("cp_hovering_at.ogg") then
            logf("cp_hovering_at.ogg not in the Sounds folder - text only")
            return {}, words
        end
        local files = { "cp_hovering_at.ogg" }
        for _, f in ipairs(M.numberClips(pct)) do files[#files + 1] = f end
        if hasSound("w_percent.ogg") then files[#files + 1] = "w_percent.ogg"
        else logf("w_percent.ogg not in the Sounds folder - said without the unit") end
        return files, words
    end
    local function hoverTorque(airborne, t)
        if not airborne then
            HT.takeoffArmed, HT.flown, HT.toSince, HT.slowSince, HT.callAlt = true, false, nil, nil, nil
            return
        end
        local h, gs = S.agl, S.gs
        -- after a call the flown gate stays shut until the helicopter has moved
        if HT.callAlt then
            local moved = (gs and gs > 2 * num("crewHoverTqSlowKt"))
                or (h and math.abs(h - HT.callAlt) > math.max(20, 0.2 * HT.callAlt))
            if moved then HT.callAlt = nil end
        end
        if not HT.callAlt and ((h and h > num("crewHoverTqFlownFt")) or (gs and gs > num("crewHoverTqFlownKt"))) then
            HT.flown, HT.takeoffArmed = true, false
        end
        local slow = gs ~= nil and gs < num("crewHoverTqSlowKt")
            and (S.vs == nil or math.abs(S.vs) < num("crewHoverTqMaxVsFpm"))
        local hold = num("crewHoverTqHoldS")
        if slow and S.torque then HT.slowSince = HT.slowSince or t else HT.slowSince = nil end
        -- v1.13: no height band (crewHoverTqMinFt / crewHoverTqMaxFt removed;
        -- the keys in an old saved config are not read). Airborne, slow and level is enough.
        if HT.takeoffArmed and slow and S.torque then HT.toSince = HT.toSince or t else HT.toSince = nil end
        if not M.enabled.hovertq then return end
        if HT.takeoffArmed and HT.toSince and t - HT.toSince >= hold then
            HT.takeoffArmed, HT.toSince, HT.callAlt = false, nil, h or 0
            queue("hovertq", "takeoff", hoverTorqueMake)
        elseif HT.flown and HT.slowSince and t - HT.slowSince >= hold then
            HT.flown, HT.slowSince, HT.callAlt = false, nil, h or 0
            queue("hovertq", "landing", hoverTorqueMake)
        end
    end

    ---------------------------------------------------------------- raw log
    local lastRaw = -1e9
    local function rawLog(t, airborne)
        if not airborne or t - lastRaw < RAW_LOG_S then return end
        lastRaw = t
        local function a(n) local v = arg(n); return v and string.format("%.4f", v) or "-" end
        logf("raw height %s ft (%s) - offset %s ft = %s ft; ralt94=%s -> %s m; vs %s fpm (%s); ias %s, tas %s, gs %s kt; " ..
            "tq16=%s -> %s %%; t4_15=%s -> %s C; ng135=%s -> %s rpm; nr52=%s -> %s rpm",
            f0(S.hgtRaw, "%.1f"), tostring(S.hgtSrc), f0(offsetFt(), "%.1f"), f0(S.agl, "%.1f"),
            a(94), f0(S.ralt, "%.1f"), f0(S.vs), tostring(S.vsSrc), f0(S.ias), f0(S.tas), f0(S.gs, "%.1f"),
            a(16), f0(S.torque, "%.1f"), a(15), f0(S.tot), a(135), f0(S.n1), a(52), f0(S.nr))
    end

    ---------------------------------------------------------------- interface
    local lastPoll = -1e9

    function M.frame(inAircraft)
        if inAircraft == false then          -- left the Gazelle / other slot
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

    -- name: "approach" / "vortex" / "hover" / "limits" / "hovertq" / "all"; on: true / false / "toggle"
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

    function M.toggleAll()
        M.allOn = not M.allOn
        if not M.allOn then pending = {} end
        logf("all crew calls %s", M.allOn and "on" or "off")
        if ctx.outText then pcall(ctx.outText, "Copilot: crew calls " .. (M.allOn and "ON" or "OFF"), 4) end
        return M.allOn
    end

    function M.status()
        local off = {}
        for _, n in ipairs(FEATURES) do if not M.enabled[n] then off[#off + 1] = n end end
        return string.format("AGL %s %s (sim)  VS %s  KT %s  TQ %s%%  T4 %s  NR %s  NG %s%s",
            f0(S.agl and (metric() and S.agl / M_TO_FT or S.agl)), metric() and "m" or "ft",
            f0(S.vs), f0(S.tas or S.ias), f0(S.torque), f0(S.tot), f0(S.nr), f0(S.n1),
            M.allOn and (#off > 0 and ("  off: " .. table.concat(off, ",")) or "") or "  crew calls OFF")
    end

    function M.missionStart()
        pending, armed, prevHgt, over, lowStage, lineUnits = {}, {}, nil, {}, nil, nil
        lastCall, lastPoll, lastRaw, lastVrs, vrsSince = -1e9, -1e9, -1e9, -1e9, nil
        driftSince, driftDir, lastDriftCall, lastDriftDir = nil, nil, -1e9, nil
        airSince, groundSince, touchArmed = nil, nil, false
        hoverEstablished, stillSince = false, nil
        HT.takeoffArmed, HT.flown, HT.toSince, HT.slowSince, HT.callAlt = false, false, nil, nil, nil
        aglOffset, lastHgtSrc, M.lastWords = nil, nil, nil
        for k in pairs(S) do S[k] = nil end
        for _, f in ipairs(FEATURES) do M.enabled[f] = cfg()[CFGKEY[f]] ~= false end
    end
    M.missionStop = M.missionStart

    return M
end
