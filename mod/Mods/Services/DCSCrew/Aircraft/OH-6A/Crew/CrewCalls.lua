-- Crew/CrewCalls.lua  v0.01 (DCSCrew 1.10, OH-6A Cayuse community mod)
-- DCSCrew 1.13 (no module version bump): the hover power call (hovertq)
--        has no height limits any more (Toni: the OH-6 may hover below 5 ft, and
--        confined areas and external loads want the call higher up).
--        crewHoverTqMinFt / crewHoverTqMaxFt are removed (were 2 / 60 ft); the keys
--        in an old saved config are ignored. The call needs only: airborne (the
--        on-ground test, not a height), ground speed under crewHoverTqSlowKt and
--        |vertical speed| under crewHoverTqMaxVsFpm, held for crewHoverTqHoldS.
--        Unchanged: take-off and landing hover, the flown gate (crewHoverTqFlownFt /
--        FlownKt, arms the landing hover only) and the no-repeat rule (moved over
--        10 kt, or the height more than max(20 ft, 20 %) from the call height).
--        So a call at 5 ft, then a hover taxi to a 150 ft OGE hover, gives one new
--        call. The drift calls (crewHoverMaxFt) are unchanged.
-- Copilot voice calls for the OH-6A. Copilot only: no crew chief / flight engineer.
-- Toni's decision: the copilot makes the drift and "Skids down" calls with the UH-1H
-- crew chief's logic (new copilot clips cp_drift_*.ogg / cp_skids_down.ogg, text only
-- until they exist). Same voice as the UH-1H copilot (algenib).
-- Loaded by the OH-6A profile; returns make(ctx). Built from the UH-1H CrewCalls v0.05.
-- NOT checked in DCS. Every cockpit argument scale below is ASSUMED from the OH-6A
-- mainpanel_init.lua / Electric_System.lua and has to be confirmed from the raw-gauge
-- log lines ("CrewCalls: raw ...", every 60 s while airborne) - except the torque,
-- N1 and rotor scales, which Toni confirmed on 25 Nov 2026.
--
-- Height: the OH-6A has no radar altimeter (manual p.9 instrument list: barometric
-- altimeter only; no radar altimeter gauge in mainpanel_init.lua). All height calls
-- use the sim's height above ground instead: Export LoGetAltitudeAboveGroundLevel (m),
-- or LoGetRadarAltimeter (m) if that is not available ("AGL ... (sim)" in the status).
-- The value is for the aircraft reference point, not the skids: the reading on the
-- ground (on-ground flag set, under 15 ft) is learned as the skid offset and taken off
-- (config crewAglOffsetFt sets it by hand). ASSUMED: before the first ground contact
-- (air start) the offset is 0, so heights read a few ft high. Over a ship deck the
-- sim height is ASSUMED to be above the sea, not the deck (no offset learned there).
--
-- Features (each on by default; config key in brackets, M.set(name, on)):
--  approach [crewApproach]  "Five hundred", "Three hundred", "Two hundred", "One hundred",
--      "Fifty" when descending through those heights above ground; metric setting
--      (units = "metric"): 200 / 100 / 50 / 20 m. Only airborne and sinking more than
--      200 fpm; each line once per descent, re-armed above line + max(25 ft, 20 %).
--      If several lines are passed between two checks only the lowest is said.
--  vortex [crewVortex]  "Sink rate, watch your descent": descent over 800 fpm, airspeed
--      under 30 kt, power applied (torque 15 psi or more), above 20 ft, for 1 s; at most
--      every 8 s. ASSUMED: the UH-1H figures; the OH-6A manual gives no VRS figures.
--      Airspeed: Export true airspeed, else Export indicated, else ground speed.
--  hover [crewHover]  copilot: "Drifting left / right / forward / back" when airborne
--      below 15 ft above ground with ground speed under 10 kt and a drift of 2 kt or
--      more in body axes for 1 s (same direction at most every 6 s, a new direction
--      after 3 s). Only from an established hover: ground speed under 1 kt for 3 s
--      first; over 5 kt is taken as deliberate movement and needs a new hover.
--      "Skids down" at touchdown after at least 3 s airborne. The UH-1H crew chief's
--      figures (there 15 ft radar altitude; here the skid-corrected sim height).
--  limits [crewLimits]  once per exceedance, with hysteresis (manual pages in brackets):
--      torque over 80.3 psi (p.11, "should not exceed 80.3 PSI")      "Torque limit"
--        re-arm under 78 psi
--      TOT over 749 C (p.11, top of the 5 min caution range 693-749) with the rotor
--        over 400 rpm or airborne, or over 843 C at any time (p.11, 6 s transient
--        maximum)                                                      "TOT high"
--        re-arm under 735 C
--      N1 over 104 % (p.11, maximum continuous)                        "N-one high"
--        re-arm under 102.5 %
--      rotor over 514 rpm (p.12, "should not exceed 514 RPM")         "High rotor"
--        re-arm under 509 rpm
--      rotor under 465 rpm (p.12, normal operation 465-514)           "Low rotor, low rotor"
--        a second call under 445 rpm (ASSUMED: 95 %, the N2 level of the engine-out
--        warning, p.10, with the needles aligned); re-arm over 475 rpm. Only airborne
--        and after the rotor has been up (230 rpm, ASSUMED: about half of 468, as the
--        UH-1H's 160 of 324); not below 15 ft with under 5 psi (autorotative touchdown).
--      v1.12 (Toni): N2 under 95 % (p.10: the engine-out light and tone come
--        on below 95 %, Electric_System.lua:241 "N2:get() < 0.95")      "N2 low"
--        re-arm over 97 %. Only airborne and after the rotor has been up (as the low
--        rotor call), so never on the ground during start-up or shutdown. Clip
--        cp_n2_low.ogg (UH-1H copilot voice); text only while it is missing.
--  hovertq [hoverTorqueCall]  "Hovering at 62 psi" (cp_hovering_at.ogg + number clips +
--      w_psi.ogg; text only when cp_hovering_at.ogg is missing). Same rules as the UH-1H.
--      No height limits (v1.13; was 2-60 ft): take-off check after being on
--      the ground, airborne, ground speed under 5 kt and level (under 200 fpm) for 3 s
--      -> once, again only after the next landing. Landing hover: after real flight
--      (above 50 ft or over 30 kt) a slow, level hover at any height for 3 s -> once.
--      No repeat in the same hover: after a call the landing hover re-arms only once
--      the helicopter has moved (over 10 kt, or more than max(20 ft, 20 %) from the
--      call height). Never on the ground (flag 10717, or under 1 ft without it).
-- M.toggleAll() switches every call off / back on (not saved); M.set() switches one
-- group and saves it. All calls at least GAP_S (2 s) apart; waiting calls by priority
-- limits > vortex > approach > hovertq > hover; a waiting call expires (limits 8 s,
-- vortex 4 s, approach 3 s, hovertq 4 s, hover 2 s) or is dropped once its condition
-- is gone.
--
-- Gauges (device 0 arguments, mainpanel_init.lua; the module inverts output -> input):
--   310 torque   param TORQUE {0, 5983} -> {0, 32.5/36} (mainpanel_init.lua:177-181).
--                psi = arg / (32.5/36) * crewTorqueFullScalePsi (120): the dial reads
--                psi, about 27.3 deg per 10 psi from the label angles in the manual
--                p.11 picture, so the 325 deg sweep is about 120 psi. Confirmed by
--                Toni, 25 Nov 2026 (no longer ASSUMED).
--   312 TOT      param IND_TEMP {0, 1200} C -> {0, 28/36} (mainpanel_init.lua:184-188),
--                ASSUMED in deg C.
--   311 N1       param RPM_N1 {0, 1} -> {0, 1} (mainpanel_init.lua:164-168);
--                N1 % = arg * crewN1PctAtFull (120): Electric_System.lua:227 tests
--                "N1:get()*1.2 < 0.55" for the manual's "N1 below 55 %" (p.10), while
--                the N2 test at :241 uses the raw 0.95 for 95 %. Confirmed by Toni,
--                25 Nov 2026 (no longer ASSUMED).
--   309 N2       param RPM_N2 {0, 1.2} -> {0, 30/36} (mainpanel_init.lua:170-174); ASSUMED
--                N2 % = param * 100 (Electric_System.lua:241 "N2:get() < 0.95" with
--                manual p.10 "N2 below 95 %").
--   308 rotor    param RPM_R {0, 1.2} -> {0, 30/36} (mainpanel_init.lua:157-161), the
--                same scale as N2 (manual p.12: both needles usually aligned);
--                rotor rpm = param * 468 (100 % N2 = 468 rotor rpm, OH-6A test report
--                DTIC AD0753646; power-on 470-484 rpm, DTIC AD0775832). Confirmed by
--                Toni, 25 Nov 2026 (no longer ASSUMED).
--   303 VSI      {-6,-2,-1,-0.5,0,0.5,1,2,6} -> {-1,-9.5/18,-7/18,-4/18,0,4/18,7/18,9.5/18,1}
--                (mainpanel_init.lua:137-141); ASSUMED x 1000 fpm. Only a fallback.
-- Export first for vertical speed (LoGetVerticalVelocity m/s), airspeed
-- (LoGetTrueAirSpeed / LoGetIndicatedAirSpeed m/s), ground velocity
-- (LoGetVectorVelocity), height (above). LoGetEngineInfo only when N1 / TOT
-- can't be read from the gauges. Nothing here writes to Export callbacks (the
-- OH6GunnerDataExport hook is left alone).
--
-- ctx: log, now, config, saveConfig (optional), argument(n), getDevice(id),
--      selfData(), export(), voice(file, who), outText(msg, sec), onGround(),
--      soundExists(file) (optional: true when the clip is in a Sounds folder)

return function(ctx)
    local M = {}
    local POLL_S, GAP_S, RAW_LOG_S = 0.2, 2.0, 60
    local MS_TO_FPM, MS_TO_KT, M_TO_FT = 196.850394, 1.94384449, 3.2808399
    M.GAP_S, M.POLL_S = GAP_S, POLL_S

    local DEF = {
        crewApproachSinkFpm = 200,
        crewVrsSinkFpm = 800, crewVrsSpeedKt = 30, crewVrsMinTorquePsi = 15, crewVrsMinFt = 20,   -- ASSUMED (UH-1H)
        crewTorqueMaxPsi = 80.3, crewTorqueRearmPsi = 78,         -- p.11
        crewTotMaxC = 749, crewTotRearmC = 735, crewTotTransientC = 843, crewTotRotorRpm = 400,   -- p.11 / p.12
        crewN1MaxPct = 104, crewN1RearmPct = 102.5,               -- p.11
        crewN2LowPct = 95, crewN2RearmPct = 97,                   -- p.10 (engine-out warning); 97 Toni
        crewRotorHighRpm = 514, crewRotorHighRearmRpm = 509,      -- p.12
        crewRotorLowRpm = 465, crewRotorLow2Rpm = 445, crewRotorLowRearmRpm = 475,   -- p.12; 445 ASSUMED
        crewRotorArmRpm = 230,                                    -- ASSUMED
        crewTorqueFullScalePsi = 120,                             -- confirmed by Toni, 25 Nov 2026
        crewN1PctAtFull = 120,                                    -- confirmed by Toni, 25 Nov 2026
        crewRotorRpmAt100 = 468,                                  -- confirmed by Toni, 25 Nov 2026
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
    local LIMIT_ORDER = { rotorLow = 1, rotorHigh = 2, torque = 3, tot = 4, n1 = 5, n2Low = 6 }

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
    local G = {
        torque = { arg = 310, input = { 0, 1 }, output = { 0, 32.5 / 36 } },   -- x crewTorqueFullScalePsi
        tot    = { arg = 312, input = { 0, 1200 }, output = { 0, 28 / 36 } },
        n1     = { arg = 311, input = { 0, 1 }, output = { 0, 1.0 } },        -- x crewN1PctAtFull
        n2     = { arg = 309, input = { 0, 120 }, output = { 0, 30 / 36 } },
        nr     = { arg = 308, input = { 0, 1.2 }, output = { 0, 30 / 36 } },   -- x crewRotorRpmAt100
        vvi    = { arg = 303, input = { -6000, -2000, -1000, -500, 0, 500, 1000, 2000, 6000 },
                   output = { -1.0, -9.5 / 18, -7 / 18, -4 / 18, 0, 4 / 18, 7 / 18, 9.5 / 18, 1.0 } },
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
    -- argument value -> instrument units (torque in psi, rotor in rpm)
    function M.decode(name, v)
        local g = G[name]
        if not g or type(v) ~= "number" then return nil end
        local x = M.interp(v, g.output, g.input)
        if name == "torque" then return x * num("crewTorqueFullScalePsi") end
        if name == "nr" then return x * num("crewRotorRpmAt100") end
        if name == "n1" then return x * num("crewN1PctAtFull") end
        return x
    end
    -- instrument units -> argument value (the tests use it)
    function M.encode(name, x)
        local g = G[name]
        if name == "torque" then x = x / num("crewTorqueFullScalePsi") end
        if name == "nr" then x = x / num("crewRotorRpmAt100") end
        if name == "n1" then x = x / num("crewN1PctAtFull") end
        return M.interp(x, g.input, g.output)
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
            logf("height above ground from %s (no radar altimeter in the OH-6A)",
                src == "agl" and "LoGetAltitudeAboveGroundLevel" or src == "ralt" and "LoGetRadarAltimeter" or "nowhere")
        end
        S.agl = raw and math.max(0, raw - offsetFt()) or nil
        local vs = exportNum("LoGetVerticalVelocity")
        if vs then S.vs, S.vsSrc = vs * MS_TO_FPM, "sim" else S.vs, S.vsSrc = gauge("vvi"), "gauge" end
        if S.vs == nil then S.vsSrc = nil end
        local tas, ias = exportNum("LoGetTrueAirSpeed"), exportNum("LoGetIndicatedAirSpeed")
        S.tas = tas and tas * MS_TO_KT or nil
        S.ias = ias and ias * MS_TO_KT or nil
        S.gs, S.fwd, S.right = groundVelocity()
        S.torque = gauge("torque")
        S.tot = gauge("tot")
        S.n1 = gauge("n1")
        S.n2 = gauge("n2")
        S.nr = gauge("nr")
        if not (S.tot and S.n1) then
            local e = exportCall("LoGetEngineInfo")
            if type(e) == "table" then
                if not S.n1 and type(e.RPM) == "table" then S.n1 = tonumber(e.RPM.left) end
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
        logf("copilot \"%s\" (%s) agl %s ft (%s), vs %s fpm, ias %s, tas %s, gs %s, tq %s, tot %s, nr %s, n1 %s, n2 %s",
            words, file, f0(S.agl), tostring(S.hgtSrc), f0(S.vs), f0(S.ias), f0(S.tas), f0(S.gs, "%.1f"),
            f0(S.torque, "%.1f"), f0(S.tot), f0(S.nr), f0(S.n1, "%.1f"), f0(S.n2, "%.1f"))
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
            and (S.torque == nil or S.torque >= num("crewVrsMinTorquePsi"))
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
        local tqMax, tqRe = num("crewTorqueMaxPsi"), num("crewTorqueRearmPsi")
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
            return clip("cp_tot_high.ogg"), "TOT high"
        end)
        local n1, n1Re = S.n1, num("crewN1RearmPct")
        limitCall("n1", n1 and n1 > num("crewN1MaxPct"), n1 == nil or n1 < n1Re, function()
            if not (S.n1 and S.n1 > n1Re) then return nil end
            return "cp_n1_high.ogg", "N-one high"
        end)
        -- v1.12: N2 low (engine-out level), airborne with the rotor up only
        local n2, n2Re = S.n2, num("crewN2RearmPct")
        limitCall("n2Low", n2 and n2 < num("crewN2LowPct") and airborne and S.rotorUp, n2 == nil or n2 > n2Re, function()
            if not (S.n2 and S.n2 < n2Re and S.rotorUp and not S.ground) then return nil end
            return clip("cp_n2_low.ogg"), "N2 low"
        end)
        local hiRe = num("crewRotorHighRearmRpm")
        limitCall("rotorHigh", nr and nr > num("crewRotorHighRpm"), nr == nil or nr < hiRe, function()
            if not (S.nr and S.nr > hiRe) then return nil end
            return "cp_rotor_high.ogg", "High rotor"
        end)
        -- low rotor: a call under 465 rpm, a second one under 445 rpm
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
        local psi = math.floor(S.torque + 0.5)
        if psi < 0 then psi = 0 end
        local words = "Hovering at " .. psi .. " psi"
        if not hasSound("cp_hovering_at.ogg") then
            logf("cp_hovering_at.ogg not in the Sounds folder - text only")
            return {}, words
        end
        local files = { "cp_hovering_at.ogg" }
        for _, f in ipairs(M.numberClips(psi)) do files[#files + 1] = f end
        if hasSound("w_psi.ogg") then files[#files + 1] = "w_psi.ogg"
        else logf("w_psi.ogg not in the Sounds folder - said without the unit") end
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
        logf("raw height %s ft (%s) - offset %s ft = %s ft; vsi303=%s, vs %s fpm (%s); ias %s, tas %s, gs %s kt; " ..
            "tq310=%s -> %s psi; tot312=%s -> %s C; n1_311=%s -> %s %%; n2_309=%s -> %s %%; nr308=%s -> %s rpm",
            f0(S.hgtRaw, "%.1f"), tostring(S.hgtSrc), f0(offsetFt(), "%.1f"), f0(S.agl, "%.1f"),
            a(303), f0(S.vs), tostring(S.vsSrc), f0(S.ias), f0(S.tas), f0(S.gs, "%.1f"),
            a(310), f0(S.torque, "%.1f"), a(312), f0(S.tot), a(311), f0(S.n1, "%.1f"),
            a(309), f0(S.n2, "%.1f"), a(308), f0(S.nr))
    end

    ---------------------------------------------------------------- interface
    local lastPoll = -1e9

    function M.frame(inAircraft)
        if inAircraft == false then          -- left the OH-6A / other slot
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
        return string.format("AGL %s %s (sim, no radar alt)  VS %s  KT %s  TQ %s  TOT %s  NR %s  N1 %s%s",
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
