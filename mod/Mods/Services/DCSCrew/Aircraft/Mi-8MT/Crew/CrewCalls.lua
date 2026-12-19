-- Crew/CrewCalls.lua  v0.01 (DCSCrew v1.08, Mi-8MT)
-- DCSCrew 1.20 (no module version bump): new group fuel [crewFuel270], flight
--        engineer "Fuel, two hundred seventy litres" (fe_fuel_270.ogg) when the
--        270 L FUEL warning light comes on (FM 5.3.13; details under Features).
--        Lamp arg 64 and check switch arg 150 are ASSUMED (see the gauge list).
-- DCSCrew 1.13 (no module version bump): the hover power call (hovertq)
--        has no height limits any more (Toni: the OH-6 may hover below 5 ft, and
--        confined areas and external loads want the call higher up).
--        crewHoverTqMinFt / crewHoverTqMaxFt are removed (were 6 / 60 ft); the keys
--        in an old saved config are ignored. The call needs only: airborne (the
--        on-ground test, not a height), ground speed under crewHoverTqSlowKt and
--        |vertical speed| under crewHoverTqMaxVsFpm, held for crewHoverTqHoldS.
--        Unchanged: take-off and landing hover, the flown gate (crewHoverTqFlownFt /
--        FlownKt, arms the landing hover only) and the no-repeat rule (moved over
--        10 kt, or the radar altitude more than max(20 ft, 20 %) from the call height).
--        So a call at 5 ft, then a hover taxi to a 150 ft OGE hover, gives one new
--        call. The drift calls (crewHoverMaxFt) are unchanged.
-- DCSCrew 1.09 (no module version bump): hover power call (hovertq) take-off
--        band upper limit raised to 60 ft (crewHoverTqMaxFt, was 16 ft; the lower
--        limit stays 6 ft; an internal threshold, the same in metric, about 18 m).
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
-- Copilot and flight engineer voice calls for the Mi-8MTV2, modelled on the
-- UH-1H Crew/CrewCalls.lua v0.05 (same structure, ctx and config key names).
-- Loaded by the DCSCrew hook profile; returns make(ctx).
-- NOT checked in DCS. Every cockpit argument and scale below is ASSUMED from the
-- Mi-8MTV2 mainpanel_init.lua gauge tables (line numbers given) and has to be
-- confirmed from the raw-gauge log lines ("CrewCalls: raw ...", every 60 s airborne).
-- Limits from the DCS Mi-8MTV2 flight manual (FM, printed page numbers).
-- Calls are in feet, knots and fpm; the metric gauges are converted.
--
-- Features (each on by default; config key in brackets, M.set(name, on)):
--  approach [crewApproach]  copilot: "Five hundred", "Three hundred", "Two hundred",
--      "One hundred", "Fifty" descending through those radar altitudes (feet).
--      Metric: 200 / 100 / 50 / 20 m ("Two hundred" ... "Twenty").
--      Only airborne and sinking more than 200 fpm. Each line once per descent;
--      it re-arms when the radar altitude is back above line + max(25 ft, 20 %).
--      If several lines are passed between two checks only the lowest is said.
--  vortex [crewVortex]  copilot: "Sink rate, watch your descent". FM 10.9 p.300:
--      the Mi-8 is susceptible to VRS in a vertical descent of more than 3 m/s
--      (590 fpm) or in a powered glide under 40 km/h (22 kt) sinking more than
--      4 m/s (790 fpm). Called when airspeed is under 22 kt and the sink rate is
--      over 790 fpm, or airspeed under 10 kt (taken as vertical, ASSUMED) and
--      over 590 fpm; with power applied (collective pitch 3 deg or more, ASSUMED;
--      both engines at or above 85 % N1 when the pitch can't be read), above
--      20 ft, for 1 s. Repeated at most every 8 s while it lasts. Airspeed: Export
--      true airspeed first, then the pilot IAS gauge, then ground speed.
--  hover [crewHover]  flight engineer: "Drifting left / right / forward / back"
--      when airborne below 20 ft radar altitude with ground speed under 10 kt and a
--      drift of 2 kt or more in body axes for 1 s (same direction at most every 6 s,
--      a new direction after 3 s), only from an established hover (ground speed
--      under 1 kt for 3 s; over 5 kt ends it). "Wheels down" at touchdown after at
--      least 3 s airborne.
--  limits [crewLimits]  copilot, once per exceedance with hysteresis:
--      rotor over 100 % (autorotation range 90-100 %, FM p.292; absolute limit
--        101 % above LTD cruise, FM Table 8.9 p.238)                 "High rotor"
--      rotor under 92 % with power on (FM p.274/p.300: keep the rotor above 92 %),
--        under 90 % with both engines under 85 % N1 (power off, autorotation
--        90-100 %, FM p.292-293; 85 % ASSUMED)       "Low rotor, ninety-one"
--        the figure is the rotor rpm rounded down at the moment of speaking (91,
--        90, 89, 88; under 88 %, the absolute minimum of FM Table 8.9 p.238, "Low
--        rotor, low rotor"); a new call each time it decays to a lower figure.
--        Only airborne and after the rotor has been up; not below 15 ft with the
--        power off (autorotative touchdown).
--      PTIT (EGT) over 990 C on either engine (FM Table 8.7 p.235, take-off /
--        max rated; the temperature limiter acts at 985 +-5 C, FM p.50)
--                                                    "Left / Right engine, EGT high"
--      N1 over 101.0 % on either engine (FM Table 8.7 p.235)
--                                                    "Left / Right engine, N-one high"
--      one engine's N1 under 85 % while the other is 10 % or more above it,
--        airborne with the rotor up (engine failure or rundown; both values
--        ASSUMED; FM Table 4.2 p.46: cruise N1 92 %)  "Left / Right engine RPM low"
--      Re-arm: rotor high under 98 %, rotor low over the threshold + 2 %,
--      EGT under 970 C, N1 under 99.5 %, engine low over 88 % or the split under 5 %.
--  hovertq [hoverTorqueCall]  copilot hover power call, same rules as the Huey
--      (3 s hold, ground speed under 5 kt, |vs| under 200 fpm). Take-off check:
--      after being on the ground, radar altitude 6-60 ft (v1.09, was 6-16 ft;
--      the IGE hover check is at 3 m, FM p.40 / p.270, higher hovers are also called). Landing hover: after real flight (above 50 ft or over 30 kt),
--      at any height. Once each.
--        OAT under 24 C: "Hovering at 9.7 EPR" - the higher of the two IR-117
--          per-engine indices (args 37/38), one decimal (FM 5.3.6 p.88: scaled
--          5-10, usable up to +24 C OAT).
--        OAT 24 C or more, or OAT / IR-117 not readable: "Hovering 98 percent" - the
--          higher engine N1 (args 40/41, FM 5.3.1 p.85).
--      OAT from ctx.oat() (copilot script, mission atmosphere at the unit), else
--      the RAM_Temp gauge (arg 904); the source is logged with each call.
--  fuel [crewFuel270]  flight engineer: "Fuel, two hundred seventy litres" when the
--      "OSTALOS 270 L" (270 L FUEL) light on the copilot's instrument panel, above
--      the fuel gauge, comes on: the low level transmitter in the service (feed)
--      tank cell trips at about 270 L remaining (FM 5.3.13 p.91; Fig. 5.3 p.67 item 14).
--      The light is on the flasher (MIGALKA) circuit, so it flashes rather than
--      burns steadily, it is not lit by the LAMPS check, and the FLASHER check
--      makes it flash (FM 7.8 light signalization p.205-206, Fig. 7.39 p.208). Hence:
--        lit = arg 64 at 0.5 or more (ASSUMED); the light counts as on from the
--        first lit sample, and the dark phases of the flashing do not end it.
--        Called once the lit samples span crewFuel270HoldS (1 s, ASSUMED), so a
--        single-frame flicker is not called.
--        Once per light-on: re-armed only after the light has been dark for more
--        than crewFuel270RearmS (5 s, ASSUMED) without a break.
--        Not on the ground (no call at start-up with a low tank); a light that is
--        already on at lift-off is called once airborne. Nothing while the
--        LAMPS / OFF / FLASHER check switch (arg 150) is out of OFF, nor for
--        crewFuel270RearmS after it is back at OFF.
--      Clip missing: the text only. Group switched off: tracked, not said (no
--      late call when it is switched on again during the same light-on).
-- M.toggleAll() switches every call off / back on (master switch, kept across
-- missions in one session, not saved); M.set() switches one group and saves it.
-- All calls at least GAP_S (2 s) apart; waiting calls by priority
-- limits > fuel > vortex > approach > hovertq > hover; a waiting call expires (limits
-- 8 s, fuel 15 s, vortex 4 s, approach 3 s, hovertq 4 s, hover 2 s) or is dropped once its
-- condition is gone. Model time (ctx.now) stops in pause, so nothing is checked
-- or said then.
--
-- Gauges (device 0 arguments, Mi-8MTV2 mainpanel_init.lua, output -> input inverted, ASSUMED):
--   34 A-036 radar altimeter needle {0,100,300,800} m -> {0,0.475,0.625,1}   (lines 395-398)
--   33 A-036 warning flag 0-1 (taken as 1 = flag shown, ASSUMED)             (lines 413-416)
--   16 pilot variometer {-30,-20,-10,-5,-2,-1,0,1,2,5,10,20,30} m/s
--        -> {-1,-0.71,-0.43,-0.23,-0.09,-0.05,0,0.05,0.09,0.23,0.43,0.71,1}  (lines 154-157)
--   24 pilot IAS {-10,0,13.889,27.78,41.67,55.56,69.44,83.33,97.22,111.1,125,129.2}
--        (m/s, ASSUMED; 13.889 m/s = 50 km/h) -> {0,0.034,0.07,0.199,0.306,0.418,
--        0.53,0.64,0.752,0.863,0.971,1}                                       (lines 166-169)
--   42 main rotor tachometer {0,110} % -> {0,1}                                (lines 371-374)
--   36 collective pitch indicator {1..15} deg -> {0..1} (table)                (lines 386-389)
--   40 / 41 left / right engine N1 (ITE-2T) {0,110} % -> {0,1}                 (lines 422-431)
--   43 / 45 left / right PTIT hundreds needle {0,1200} C -> {0,1}              (lines 449-452, 461-464)
--   44 / 46 left / right PTIT fine needle {0,100} C -> {0,1} (wraps each 100 C) (lines 455-458, 467-470)
--        combined as on a two-needle gauge: n = round((coarse - fine) / 100),
--        PTIT = n * 100 + fine (ASSUMED)
--   37 / 38 IR-117 left / right engine index 0-1 (per engine, FM 5.3.6 p.88)    (lines 481-490)
--   39 IR-117 mode scale 0-1 (the moving O/H/K scale, logged only)             (lines 475-478)
--        EPR = 5 + 5 * value (scale 5-10, linear, ASSUMED)
--   904 RAM_Temp {-50,0,70} C -> {-1,0,1} (OAT fallback, ASSUMED)              (lines 1119-1122)
--   64 270 L FUEL warning light 0-1, lit at 0.5 or more. ASSUMED: not in the
--        attached mainpanel_init.lua (the lamps come from Devices_specs/MainPanel/
--        lamps.lua, line 1160, not attached); the number and the 0.5 threshold are
--        from DCS-BIOS Mi-8MT.lua line 640, LMP_300_LEFT "300_Left (yellow)"
--        (DCS-Skunkworks/dcs-bios, aircraft_modules/Mi-8MT.lua, commit c19b9f8393),
--        next to the DISS fail light (65) and the fuel gauge (62) - the panel
--        layout of FM Fig. 5.3. The "300" name is taken to be the same light.
--   150 LAMPS / OFF / FLASHER check switch, 3 positions, OFF taken as 0, either
--        test position as |value| > 0.5 (ASSUMED; clickabledata.lua line 856,
--        PTR-APP-TMB-TEST, default_3_position_tumb).
-- Fallbacks (Export): LoGetRadarAltimeter (m), LoGetVerticalVelocity (m/s),
-- LoGetTrueAirSpeed (m/s), LoGetVectorVelocity (world m/s, x north, y up, z east),
-- LoGetEngineInfo (RPM.left / right %, Temperature.left / right C - only when the
-- gauges can't be read).
-- Radar altitude: the A-036 needle; if it can't be read, the flag is shown, it
-- is beyond the 800 m end of the scale, or it differs from LoGetRadarAltimeter by
-- more than 30 ft + 15 %, the Export value is used ("(sim ralt)" in the status).
-- config crewRaltSource = "export" uses the Export value only.
--
-- ctx: log, now, config, saveConfig (optional), argument(n), getDevice(id),
--      selfData(), export(), voice(fileOrList, who), outText(msg, sec), onGround(),
--      soundExists(file) (optional), oat() -> tempC, source | nil (optional)

return function(ctx)
    local M = {}
    local POLL_S, GAP_S, RAW_LOG_S = 0.2, 2.0, 60
    local MS_TO_FPM, MS_TO_KT, M_TO_FT = 196.850394, 1.94384449, 3.2808399
    M.GAP_S, M.POLL_S = GAP_S, POLL_S

    local DEF = {
        crewApproachSinkFpm = 200,
        crewVrsSinkFpm = 790, crewVrsSpeedKt = 22,          -- FM p.300: under 40 km/h, over 4 m/s
        crewVrsVertSinkFpm = 590, crewVrsVertKt = 10,       -- FM p.300: vertical, over 3 m/s (10 kt ASSUMED)
        crewVrsMinPitchDeg = 3, crewVrsMinFt = 20,          -- ASSUMED
        crewHoverMaxFt = 20, crewHoverMaxGsKt = 10, crewDriftKt = 2, crewDriftMaxKt = 5,
        crewEgtMaxC = 990, crewEgtRearmC = 970,             -- FM Table 8.7 p.235
        crewN1MaxPct = 101.0, crewN1RearmPct = 99.5,        -- FM Table 8.7 p.235
        crewRotorHighPct = 100, crewRotorHighRearmPct = 98, -- FM p.292, Table 8.9 p.238
        crewRotorLowPct = 92, crewRotorLowAutoPct = 90,     -- FM p.274 / p.300, p.292-293
        crewRotorMinPct = 88,                               -- FM Table 8.9 p.238
        crewPowerOffN1Pct = 85,                             -- ASSUMED: both engines under this = power off
        crewEngineLowN1Pct = 85, crewEngineSplitPct = 10,   -- ASSUMED
        crewRotorArmPct = 50,                               -- arms the low rotor / engine low calls (ASSUMED)
        crewHoverTqSlowKt = 5, crewHoverTqHoldS = 3,
        crewHoverTqFlownFt = 50, crewHoverTqFlownKt = 30, crewHoverTqMaxVsFpm = 200,
        crewHoverEprMaxOatC = 24,                           -- FM 5.3.6 p.88: IR-117 up to +24 C
        crewFuel270HoldS = 1.0, crewFuel270RearmS = 5,      -- ASSUMED (light on / dark times)
    }
    M.DEF = DEF
    local FEATURES = { "approach", "vortex", "hover", "limits", "hovertq", "fuel" }
    local CFGKEY = { approach = "crewApproach", vortex = "crewVortex", hover = "crewHover", limits = "crewLimits",
        hovertq = "hoverTorqueCall", fuel = "crewFuel270" }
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
    local PRIO = { limits = 1, fuel = 1.5, vortex = 2, approach = 3, hovertq = 4, hover = 5 }
    local EXPIRE = { limits = 8, fuel = 15, vortex = 4, approach = 3, hover = 2, hovertq = 4 }
    local LIMIT_ORDER = { rotorLow = 1, rotorHigh = 2, engineLowL = 3, engineLowR = 4, egtL = 5, egtR = 6,
        n1L = 7, n1R = 8 }
    local SIDE = { L = "left", R = "right" }
    local SIDE_WORD = { L = "Left", R = "Right" }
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
        ralt  = { arg = 34, input = { 0, 100, 300, 800 }, output = { 0, 0.475, 0.625, 1.0 } },
        vvi   = { arg = 16, input = { -30, -20, -10, -5, -2, -1, 0, 1, 2, 5, 10, 20, 30 },
                  output = { -1.0, -0.71, -0.43, -0.23, -0.09, -0.05, 0, 0.05, 0.09, 0.23, 0.43, 0.71, 1.0 } },
        ias   = { arg = 24, input = { -10.0, 0.0, 13.889, 27.78, 41.67, 55.56, 69.44, 83.33, 97.22, 111.1, 125.0, 129.2 },
                  output = { 0.0, 0.034, 0.07, 0.199, 0.306, 0.418, 0.530, 0.640, 0.752, 0.863, 0.971, 1.0 } },
        nr    = { arg = 42, input = { 0, 110 }, output = { 0, 1.0 } },
        pitch = { arg = 36, input = { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15 },
                  output = { 0.0, 0.07, 0.14, 0.21, 0.29, 0.35, 0.43, 0.5, 0.57, 0.64, 0.71, 0.79, 0.86, 0.93, 1.0 } },
        n1L   = { arg = 40, input = { 0, 110 }, output = { 0, 1.0 } },
        n1R   = { arg = 41, input = { 0, 110 }, output = { 0, 1.0 } },
        egtLc = { arg = 43, input = { 0, 1200 }, output = { 0, 1.0 } },
        egtLf = { arg = 44, input = { 0, 100 }, output = { 0, 1.0 } },
        egtRc = { arg = 45, input = { 0, 1200 }, output = { 0, 1.0 } },
        egtRf = { arg = 46, input = { 0, 100 }, output = { 0, 1.0 } },
        eprL  = { arg = 37, input = { 5, 10 }, output = { 0, 1.0 } },
        eprR  = { arg = 38, input = { 5, 10 }, output = { 0, 1.0 } },
        oat   = { arg = 904, input = { -50, 0, 70 }, output = { -1.0, 0, 1.0 } },
    }
    M.GAUGES = G
    local RALT_FLAG, IR117_MODE = 33, 39
    local FUEL270_LAMP, CHECK_SW = 64, 150          -- ASSUMED, see the header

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

    -- 2UT-6K: hundreds needle (0-1200 C) and fine needle (0-100 C, wraps) -> C.
    -- The coarse needle only has to be within +-50 C of the true value.
    function M.decodeEgt(coarseC, fineC)
        if coarseC == nil then return nil end
        if fineC == nil then return coarseC end
        fineC = fineC % 100
        local n = math.floor((coarseC - fineC) / 100 + 0.5)
        if n < 0 then n = 0 end
        return n * 100 + fineC
    end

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

    local lastRaltSrc
    local function radarAlt()
        local sim = exportNum("LoGetRadarAltimeter")
        if sim then sim = sim * M_TO_FT end
        local ft, src
        if cfg().crewRaltSource ~= "export" then
            local m = gauge("ralt")
            local flag = arg(RALT_FLAG)
            if m and not (flag and flag > 0.5) then
                local a = m * M_TO_FT
                if (sim and sim > 2600) or m >= 799 then
                    if sim then ft, src = sim, "sim" end          -- beyond the 800 m end of the A-036 scale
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
        if v then return v * MS_TO_FPM, "gauge" end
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

    -- OAT: ctx.oat() (copilot script, mission atmosphere) first, then the RAM_Temp gauge
    local lastOatSrc
    local function outsideAir()
        local t, src
        if ctx.oat then
            local ok, v, s = pcall(ctx.oat)
            if ok and type(v) == "number" and v == v then t, src = v, (type(s) == "string" and s or "ctx.oat") end
        end
        if t == nil then
            local g = gauge("oat")
            if g then t, src = g, "RAM_Temp arg 904" end
        end
        if src ~= lastOatSrc then
            lastOatSrc = src
            logf("OAT from %s", tostring(src or "nowhere"))
        end
        return t, src
    end

    -- flag 9717 first (true / false); not known: on the ground until the rotor
    -- has been up, then the radar altitude as the last fallback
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

    -- the rotor has been up (nr >= crewRotorArmPct) since the start / entering the Mi-8;
    -- cleared when the rotor rpm can't be read, or on the ground with the rotor under 15 %
    local function rotorLatch()
        local nr = S.nr
        if nr == nil then
            S.rotorUp = false
        elseif nr >= num("crewRotorArmPct") then
            if not S.rotorUp then logf("rotor up (%.0f %%) - low rotor calls armed", nr) end
            S.rotorUp = true
        elseif S.rotorUp and S.ground and nr < 15 then
            S.rotorUp = false
            logf("rotor stopped on the ground - low rotor calls off until the rotor is up again")
        end
    end

    local function maxOf(a, b)
        if a == nil then return b end
        if b == nil then return a end
        return math.max(a, b)
    end

    -- one snapshot of everything the calls need
    local function read()
        S.ralt, S.raltSrc, S.raltSim = radarAlt()
        S.vs, S.vsSrc = verticalFpm()
        local ias = gauge("ias")
        S.ias = ias and math.max(0, ias * MS_TO_KT) or nil
        local tas = exportNum("LoGetTrueAirSpeed")
        S.tas = tas and tas * MS_TO_KT or nil
        S.gs, S.fwd, S.right = groundVelocity()
        S.nr = gauge("nr")
        S.pitch = gauge("pitch")
        S.n1L, S.n1R = gauge("n1L"), gauge("n1R")
        S.egtL = M.decodeEgt(gauge("egtLc"), gauge("egtLf"))
        S.egtR = M.decodeEgt(gauge("egtRc"), gauge("egtRf"))
        if not (S.n1L and S.n1R and S.egtL and S.egtR) then
            local e = exportCall("LoGetEngineInfo")
            if type(e) == "table" then
                if type(e.RPM) == "table" then
                    S.n1L = S.n1L or tonumber(e.RPM.left)
                    S.n1R = S.n1R or tonumber(e.RPM.right)
                end
                if type(e.Temperature) == "table" then
                    S.egtL = S.egtL or tonumber(e.Temperature.left)
                    S.egtR = S.egtR or tonumber(e.Temperature.right)
                end
            end
        end
        S.n1Hi = maxOf(S.n1L, S.n1R)
        S.eprL, S.eprR = gauge("eprL"), gauge("eprR")
        S.eprHi = maxOf(S.eprL, S.eprR)
        S.oat, S.oatSrc = outsideAir()
        S.ground, S.groundSrc = onGround(S.ralt)
        rotorLatch()
    end

    -- power on: collective pitch at or above crewVrsMinPitchDeg; without the pitch
    -- gauge, the higher engine N1 at or above crewPowerOffN1Pct
    local function powerOn()
        if S.pitch then return S.pitch >= num("crewVrsMinPitchDeg") end
        if S.n1Hi then return S.n1Hi >= num("crewPowerOffN1Pct") end
        return true
    end
    -- power off for the low rotor threshold: both engines under crewPowerOffN1Pct
    local function powerOff()
        return S.n1Hi ~= nil and S.n1Hi < num("crewPowerOffN1Pct")
    end

    ---------------------------------------------------------------- speaking
    local lastCall = -1e9
    local pending = {}          -- list of { cat, key, t, make = fn -> file(s), words, who | nil }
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

    local function f0(v, p) return v and string.format(p or "%.0f", v) or "-" end

    local function speak(file, words, who)
        local t = ctx.now()
        lastCall = t
        M.lastWords = words
        if ctx.voice then
            if type(file) == "table" then                -- several clips as one line
                if #file > 0 then pcall(ctx.voice, file, who) end
            else
                pcall(ctx.voice, file, who)
            end
        end
        if type(file) == "table" then file = #file > 0 and table.concat(file, " ") or "text only" end
        local prefix = who == "Engineer" and "Engineer: " or "Copilot: "
        if ctx.outText then pcall(ctx.outText, prefix .. words, 4) end
        logf("%s \"%s\" (%s) ralt %s ft, vs %s fpm, ias %s, tas %s, gs %s, nr %s, n1 %s/%s, egt %s/%s, epr %s/%s, oat %s",
            who, words, file, f0(S.ralt), f0(S.vs), f0(S.ias), f0(S.tas), f0(S.gs, "%.1f"), f0(S.nr, "%.1f"),
            f0(S.n1L, "%.1f"), f0(S.n1R, "%.1f"), f0(S.egtL), f0(S.egtR), f0(S.eprL, "%.2f"), f0(S.eprR, "%.2f"),
            f0(S.oat, "%.1f"))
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

    ---------------------------------------------------------------- clip lists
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
    -- one decimal: 9.7 -> d_9 w_point d_7; 10.0 -> n_10 w_point d_0
    function M.decimalClips(x)
        local r = math.floor((tonumber(x) or 0) * 10 + 0.5)
        if r < 0 then r = 0 end
        local out = M.numberClips(math.floor(r / 10))
        out[#out + 1] = "w_point.ogg"
        out[#out + 1] = "d_" .. (r % 10) .. ".ogg"
        return out
    end

    local function has(file)
        if not ctx.soundExists then return true end
        local ok, h = pcall(ctx.soundExists, file)
        return ok and h and true or false
    end
    -- head clip + number clips + unit clip as one line. Head missing: text only ({}).
    -- A number clip missing: the head alone. Unit missing: without the unit.
    local function line(head, nums, unit)
        if not has(head) then
            logf("%s not in the Sounds folder - text only", head)
            return {}
        end
        local files = { head }
        if nums then
            for _, f in ipairs(nums) do
                if not has(f) then
                    logf("%s not in the Sounds folder - said without the figure", f)
                    return files
                end
            end
            for _, f in ipairs(nums) do files[#files + 1] = f end
        end
        if unit then
            if has(unit) then files[#files + 1] = unit
            else logf("%s not in the Sounds folder - said without the unit", unit) end
        end
        return files
    end
    M.line = line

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
                return file, LINE_WORDS[l.n], "Copilot"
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
        if not (airborne and S.vs ~= nil and spd ~= nil) then return false end
        local sink = -S.vs
        local glide = spd < num("crewVrsSpeedKt") and sink > num("crewVrsSinkFpm")
        local vert = spd < num("crewVrsVertKt") and sink > num("crewVrsVertSinkFpm")
        return (glide or vert) and powerOn() and (S.ralt == nil or S.ralt > num("crewVrsMinFt"))
    end
    local function vortex(airborne, t)
        if not (M.enabled.vortex and vrsCondition(airborne)) then vrsSince = nil; return end
        vrsSince = vrsSince or t
        if t - vrsSince >= 1.0 and t - lastVrs >= 8 then
            lastVrs = t
            queue("vortex", "vrs", function()
                if not vrsCondition(not S.ground) then return nil end
                return "cp_sinkrate.ogg", "Sink rate, watch your descent", "Copilot"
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
                        return "fe_wheels_down.ogg", "Wheels down", "Engineer"
                    end)
                end
            end
        end
        -- drift: only from an established hover (ground speed under 1 kt for 3 s
        -- inside the hover window); over 5 kt counts as deliberate movement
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
                    return "fe_drift_" .. d .. ".ogg", DRIFT_WORDS[d], "Engineer"
                end)
            end
        end
    end

    ---------------------------------------------------------------- limits
    local over = {}             -- key -> true while an exceedance has been called / queued
    local rotorSaid = nil       -- lowest rotor figure said in this low rotor exceedance
    local ONES = { [1] = "one", [2] = "two", [3] = "three", [4] = "four", [5] = "five", [6] = "six",
        [7] = "seven", [8] = "eight", [9] = "nine" }
    local TENS = { [80] = "eighty", [90] = "ninety" }

    -- rotor % -> figure to say (rounded down, at most threshold - 1), nil under the 88 % minimum
    function M.rotorFigure(nr, lo)
        lo = lo or num("crewRotorLowPct")
        local b = math.floor(nr + 1e-6)
        if b > lo - 1 then b = lo - 1 end
        if b < num("crewRotorMinPct") or cfg().crewRotorFigures == false then return nil end
        return b
    end
    local function figureWords(n)
        local tens = math.floor(n / 10) * 10
        local w = TENS[tens] or tostring(tens)
        if n % 10 > 0 then w = w .. "-" .. ONES[n % 10] end
        return w
    end
    M.figureWords = figureWords

    local function rotorLowThreshold()
        return powerOff() and num("crewRotorLowAutoPct") or num("crewRotorLowPct")
    end
    local function rotorLowActive(airborne)
        if not S.nr then return false end
        if not S.rotorUp then return false end
        if not airborne then return false end
        if S.ralt and S.ralt < 15 and powerOff() then return false end   -- autorotative touchdown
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

    local function engineLimits(side, airborne)
        local n1, egt = S["n1" .. side], S["egt" .. side]
        local other = S[side == "L" and "n1R" or "n1L"]
        local sw, sl = SIDE_WORD[side], SIDE[side]
        local egtMax, egtRearm = num("crewEgtMaxC"), num("crewEgtRearmC")
        limitCall("egt" .. side, egt and egt > egtMax, egt == nil or egt < egtRearm, function()
            local e = S["egt" .. side]
            if not (e and e > egtRearm) then return nil end
            return "cp_egt_high_" .. sl .. ".ogg", sw .. " engine, EGT high", "Copilot"
        end)
        local n1Max, n1Rearm = num("crewN1MaxPct"), num("crewN1RearmPct")
        limitCall("n1" .. side, n1 and n1 > n1Max, n1 == nil or n1 < n1Rearm, function()
            local v = S["n1" .. side]
            if not (v and v > n1Rearm) then return nil end
            return "cp_n1_high_" .. sl .. ".ogg", sw .. " engine, N-one high", "Copilot"
        end)
        local lo, split = num("crewEngineLowN1Pct"), num("crewEngineSplitPct")
        local function lowNow()
            local a, b = S["n1" .. side], S[side == "L" and "n1R" or "n1L"]
            return a ~= nil and b ~= nil and a < lo and b - a >= split
        end
        local cond = airborne and S.rotorUp and lowNow()
        local rearm = n1 == nil or other == nil or n1 > lo + 3 or other - n1 < split / 2
        limitCall("engineLow" .. side, cond, rearm, function()
            if not (lowNow() and not S.ground and S.rotorUp) then return nil end
            return "cp_engine_low_" .. sl .. ".ogg", sw .. " engine RPM low", "Copilot"
        end)
    end

    local function limits(airborne)
        if not M.enabled.limits then return end
        local nr = S.nr
        local hi, hiRearm = num("crewRotorHighPct"), num("crewRotorHighRearmPct")
        limitCall("rotorHigh", nr and nr > hi, nr == nil or nr < hiRearm, function()
            if not (S.nr and S.nr > hiRearm) then return nil end
            return "cp_rotor_high.ogg", "High rotor", "Copilot"
        end)
        -- low rotor: a call for each lower figure
        local lo = rotorLowThreshold()
        local active = rotorLowActive(airborne)
        if active and nr < lo then
            local fig = M.rotorFigure(nr, lo) or 0
            if not over.rotorLow or (rotorSaid and fig < rotorSaid) then
                over.rotorLow = true
                rotorSaid = fig
                queue("limits", "rotorLow", function()
                    local l2 = rotorLowThreshold()
                    if not (S.nr and S.nr < l2 + 1 and rotorLowActive(not S.ground)) then return nil end
                    local f = M.rotorFigure(S.nr, l2)
                    rotorSaid = math.min(rotorSaid or 999, f or 0)
                    if f then
                        return line("cp_lowrotor.ogg", M.numberClips(f)), "Low rotor, " .. figureWords(f), "Copilot"
                    end
                    local files = line("cp_lowrotor.ogg")
                    if #files > 0 then files[2] = "cp_lowrotor.ogg" end
                    return files, "Low rotor, low rotor", "Copilot"
                end)
            end
        elseif over.rotorLow and (nr == nil or nr > lo + 2 or not active) then
            over.rotorLow, rotorSaid = nil, nil
        end
        engineLimits("L", airborne)
        engineLimits("R", airborne)
    end

    ---------------------------------------------------------------- hover power call
    local HT = { takeoffArmed = false, flown = false, toSince = nil, slowSince = nil }
    M.HT = HT
    -- EPR below crewHoverEprMaxOatC (IR-117 range), N1 percent otherwise
    local function hoverMode()
        local oat = S.oat
        if oat ~= nil and oat < num("crewHoverEprMaxOatC") and S.eprHi ~= nil then return "epr" end
        if S.n1Hi ~= nil then return "percent" end
        return nil
    end
    M.hoverMode = function() return hoverMode() end
    local function hoverCallMake()
        if S.ground then return nil end
        local mode = hoverMode()
        if mode == nil then return nil end
        local oatTxt = S.oat and string.format("%.1f C from %s", S.oat, tostring(S.oatSrc)) or "not known"
        if mode == "epr" then
            local v = math.floor(S.eprHi * 10 + 0.5) / 10
            logf("hover call: OAT %s - EPR (IR-117 left %s, right %s)", oatTxt, f0(S.eprL, "%.2f"), f0(S.eprR, "%.2f"))
            return line("cp_hovering_at.ogg", M.decimalClips(v), "w_epr.ogg"),
                string.format("Hovering at %.1f EPR", v), "Copilot"
        end
        local pct = math.floor(S.n1Hi + 0.5)
        if pct < 0 then pct = 0 end
        logf("hover call: OAT %s - N1 percent (left %s, right %s)", oatTxt, f0(S.n1L, "%.1f"), f0(S.n1R, "%.1f"))
        return line("cp_hovering.ogg", M.numberClips(pct), "w_percent.ogg"),
            string.format("Hovering %d percent", pct), "Copilot"
    end
    local function hoverPower(airborne, t)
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
        local value = hoverMode() ~= nil
        local slow = gs ~= nil and gs < num("crewHoverTqSlowKt")
            and (S.vs == nil or math.abs(S.vs) < num("crewHoverTqMaxVsFpm"))
        local hold = num("crewHoverTqHoldS")
        if slow and value then HT.slowSince = HT.slowSince or t else HT.slowSince = nil end
        -- v1.13: no height band (crewHoverTqMinFt / crewHoverTqMaxFt removed;
        -- the keys in an old saved config are not read). Airborne, slow and level is enough.
        if HT.takeoffArmed and slow and value then HT.toSince = HT.toSince or t else HT.toSince = nil end
        if not M.enabled.hovertq then return end
        if HT.takeoffArmed and HT.toSince and t - HT.toSince >= hold then
            HT.takeoffArmed, HT.toSince, HT.callAlt = false, nil, r or 0
            queue("hovertq", "takeoff", hoverCallMake)
        elseif HT.flown and HT.slowSince and t - HT.slowSince >= hold then
            HT.flown, HT.slowSince, HT.callAlt = false, nil, r or 0
            queue("hovertq", "landing", hoverCallMake)
        end
    end

    ---------------------------------------------------------------- fuel
    -- 270 L FUEL light. FL.onSince: first lit sample of this light-on (nil = off);
    -- FL.lastLit / FL.darkSince: last lit sample / start of the current dark spell;
    -- FL.armed: a call is still due for this light-on; FL.checkUntil: check switch
    -- (LAMPS / FLASHER) in use until then.
    local FL = { armed = true, checkUntil = -1e9 }
    M.FL = FL
    local function fuelLampLit()
        local v = arg(FUEL270_LAMP)
        if v == nil then return nil end
        return v >= 0.5
    end
    local function checkSwitchOn()
        local v = arg(CHECK_SW)
        return v ~= nil and math.abs(v) > 0.5
    end
    local function fuel270(airborne, t)
        local rearm = num("crewFuel270RearmS")
        local lit = fuelLampLit()
        if checkSwitchOn() then
            if t >= FL.checkUntil then logf("lamp check switch (arg %d) out of OFF - 270 L call held", CHECK_SW) end
            FL.checkUntil = t + rearm
        end
        if lit then
            FL.lastLit, FL.darkSince = t, nil
        else
            FL.darkSince = FL.darkSince or t
            if FL.onSince and t - FL.darkSince > rearm then
                logf("270 L light off for more than %.0f s - fuel call re-armed", rearm)
                FL.onSince = nil
            end
            if not FL.onSince then FL.armed = true end
        end
        S.fuel270 = FL.lastLit ~= nil and t - FL.lastLit <= rearm     -- on, flashing included
        if t < FL.checkUntil or not airborne then
            if FL.armed then FL.onSince = nil end      -- start the 1 s again afterwards
            return
        end
        if lit and not FL.onSince then FL.onSince = t end
        if FL.armed and FL.onSince and FL.lastLit and FL.lastLit - FL.onSince >= num("crewFuel270HoldS") then
            FL.armed = false
            logf("270 L FUEL light on (arg %d = %.2f)", FUEL270_LAMP, arg(FUEL270_LAMP) or -1)
            if M.enabled.fuel then
                queue("fuel", "fuel270", function()
                    local now = ctx.now()
                    if S.ground or now < FL.checkUntil or not S.fuel270 then return nil end
                    return line("fe_fuel_270.ogg"), "Fuel, two hundred seventy litres", "Engineer"
                end)
            end
        end
    end

    ---------------------------------------------------------------- raw log
    local lastRaw = -1e9
    local function rawLog(t, airborne)
        if not airborne or t - lastRaw < RAW_LOG_S then return end
        lastRaw = t
        local function a(n) local v = arg(n); return v and string.format("%.4f", v) or "-" end
        logf("raw ralt34=%s flag33=%s -> %s ft (%s), sim %s ft; vario16=%s -> %s fpm (%s); ias24=%s -> %s kt, " ..
            "tas %s kt, gs %s kt; nr42=%s -> %s; pitch36=%s -> %s; n1 40=%s 41=%s -> %s/%s; " ..
            "egt 43=%s 44=%s 45=%s 46=%s -> %s/%s; ir117 37=%s 38=%s 39=%s -> %s/%s; ram904=%s; oat %s (%s); " ..
            "fuel270 lamp64=%s check150=%s",
            a(34), a(RALT_FLAG), f0(S.ralt), tostring(S.raltSrc), f0(S.raltSim), a(16), f0(S.vs), tostring(S.vsSrc),
            a(24), f0(S.ias), f0(S.tas), f0(S.gs, "%.1f"), a(42), f0(S.nr, "%.1f"), a(36), f0(S.pitch, "%.1f"),
            a(40), a(41), f0(S.n1L, "%.1f"), f0(S.n1R, "%.1f"), a(43), a(44), a(45), a(46), f0(S.egtL), f0(S.egtR),
            a(37), a(38), a(IR117_MODE), f0(S.eprL, "%.2f"), f0(S.eprR, "%.2f"), a(904), f0(S.oat, "%.1f"),
            tostring(S.oatSrc), a(FUEL270_LAMP), a(CHECK_SW))
    end

    ---------------------------------------------------------------- interface
    local lastPoll = -1e9

    function M.frame(active)
        if active == false then          -- left the Mi-8 / other slot: the rotor latch starts again
            if S.rotorUp then S.rotorUp = false end
            HT.takeoffArmed, HT.flown, HT.toSince, HT.slowSince, HT.callAlt = false, false, nil, nil, nil
            if FL.armed then FL.onSince = nil end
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
        hoverPower(airborne, t)
        fuel270(airborne, t)
        rawLog(t, airborne)
        dispatch()
    end

    -- name: "approach" / "vortex" / "hover" / "limits" / "hovertq" / "fuel" / "all"; on: true / false / "toggle"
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
        local off = {}
        for _, n in ipairs(FEATURES) do if not M.enabled[n] then off[#off + 1] = n end end
        return string.format("RA %s %s%s  VS %s  KT %s  NR %s  N1 %s/%s  EGT %s/%s  EPR %s/%s  OAT %s%s%s",
            f0(S.ralt and (metric() and S.ralt / M_TO_FT or S.ralt)), metric() and "m" or "ft",
            S.raltSrc == "sim" and " (sim ralt)" or "", f0(S.vs), f0(S.tas or S.ias),
            f0(S.nr), f0(S.n1L), f0(S.n1R), f0(S.egtL), f0(S.egtR), f0(S.eprL, "%.1f"), f0(S.eprR, "%.1f"),
            f0(S.oat), S.fuel270 and "  270 L" or "",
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
        lastRaltSrc, lastOatSrc, M.lastWords = nil, nil, nil
        FL.armed, FL.onSince, FL.lastLit, FL.darkSince, FL.checkUntil = true, nil, nil, nil, -1e9
        for k in pairs(S) do S[k] = nil end
        for _, f in ipairs(FEATURES) do M.enabled[f] = cfg()[CFGKEY[f]] ~= false end
    end
    M.missionStop = M.missionStart

    return M
end
