-- Engine/Limits.lua  v1.51 (DCSCrew, Toni 26 Dec)
-- The Navigator (George) calls the Merlin 25 engine limits, per engine (port / starboard).
-- Limits from the Mosquito FB VI Pilot's Notes (A.P. 2019E-P.N., Merlin 25 table):
--   coolant      high > 115 C (max continuous 105, 115 for short periods), over limit > 135 C (5 min limit)
--   oil temp     high > 90 C (max continuous), over limit > 105 C (5 min limit)
--   oil pressure low < 30 lb/sq.in. (minimum in flight) - in flight only
--   overspeed    > 3,000 RPM, overboost > +18 lb (the 5 min limit)
--   combat power 5 min above the max continuous rating (2,650 RPM or +7 lb): "... combat power five minutes"
-- Gauges (cockpit arguments on device 0) and their scales from the Mosquito's
-- Cockpit\Scripts\mainpanel_init.lua (read 26 Dec): tachometers 50 / 52 (thousands, 0-5000 RPM = 0-1)
-- with 51 / 53 (hundreds, one turn = 1000 RPM); boost 54 / 55; oil temperature 56 / 57 (0-120 C linear);
-- oil pressure 58 / 59 (0-150 lb linear); radiator (coolant) temperature 60 / 61. Not yet checked in DCS.
-- A reading must stay out of limits for HOLD_S before the call; the call comes again every REPEAT_S
-- while it stays out (oil pressure at zero: once); "over limit" replaces "high". The engine must be running (above 500 RPM).
-- Config: engineLimitCalls = false turns them off.
-- ctx: log, now, config, argument(n) -> number|nil, airborne() -> bool, outText(msg, sec), voice(file)

return function(ctx)
    local M = {}
    M.HOLD_S, M.REPEAT_S, M.STEP_S = 3, 60, 0.5
    M.COMBAT_S, M.COMBAT_RESET_S = 300, 30
    M.ZERO_LB = 5          -- oil pressure below this counts as zero: one call only

    -- piecewise-linear: arg (output) -> value (input)
    local function unmap(v, input, output)
        if not v then return nil end
        if v <= output[1] then return input[1] end
        for i = 2, #output do
            if v <= output[i] then
                local f = (v - output[i - 1]) / (output[i] - output[i - 1])
                return input[i - 1] + f * (input[i] - input[i - 1])
            end
        end
        return input[#input]
    end
    M.unmap = unmap
    local BOOST_IN  = { -7.0, -6.0, 0.0, 6.0, 10.0, 14.0, 16.0, 18.0, 20.0, 22.0, 24.0, 25.0 }
    local BOOST_OUT = { 0.000, 0.035, 0.280, 0.503, 0.629, 0.723, 0.778, 0.834, 0.887, 0.929, 0.980, 1.000 }
    local RAD_IN    = { 39.0, 40.0, 60, 80, 90, 100, 110, 120, 140.0 }
    local RAD_OUT   = { -1.0, 0.0, 0.08, 0.2, 0.29, 0.39, 0.5, 0.64, 1.0 }

    local ENGINES = {
        { side = "port",      name = "Port",      tachoK = 50, tachoH = 51, boost = 54, oilT = 56, oilP = 58, rad = 60 },
        { side = "starboard", name = "Starboard", tachoK = 52, tachoH = 53, boost = 55, oilT = 57, oilP = 59, rad = 61 },
    }

    -- RPM from the two needles: the thousands needle gives the thousand, the hundreds needle the rest
    function M.rpm(k, h)
        if not k then return nil end
        local coarse = k * 5000
        if not h then return coarse end
        local rest = (h % 1) * 1000
        local th = math.floor((coarse - rest) / 1000 + 0.5)
        return math.max(0, th * 1000 + rest)
    end

    function M.read(e)
        local a = ctx.argument
        return {
            rpm = M.rpm(a(e.tachoK), a(e.tachoH)),
            boost = unmap(a(e.boost), BOOST_IN, BOOST_OUT),
            oilT = (function(v) return v and v * 120 end)(a(e.oilT)),
            oilP = (function(v) return v and v * 150 end)(a(e.oilP)),
            coolant = unmap(a(e.rad), RAD_IN, RAD_OUT),
        }
    end

    -- the checks, worst first within a group (one call per group at a time)
    local CHECKS = {
        { group = "coolant", key = "coolant_over",  text = "%s coolant temperature over limit (%.0f C)", test = function(r) return r.coolant and r.coolant > 135, r.coolant end },
        { group = "coolant", key = "coolant_high",  text = "%s coolant temperature high (%.0f C)",       test = function(r) return r.coolant and r.coolant > 115, r.coolant end },
        { group = "oilT",    key = "oil_temp_over", text = "%s oil temperature over limit (%.0f C)",     test = function(r) return r.oilT and r.oilT > 105, r.oilT end },
        { group = "oilT",    key = "oil_temp_high", text = "%s oil temperature high (%.0f C)",           test = function(r) return r.oilT and r.oilT > 90, r.oilT end },
        { group = "oilP",    key = "oil_press_low", text = "%s oil pressure low (%.0f lb)", flight = true, test = function(r) return r.oilP and r.oilP < 30, r.oilP end },
        { group = "rpm",     key = "overspeed",     text = "%s engine overspeed (%.0f RPM)",             test = function(r) return r.rpm and r.rpm > 3000 + 25, r.rpm end },
        { group = "boost",   key = "overboost",     text = "%s engine overboost (%+.1f lb)",             test = function(r) return r.boost and r.boost > 18 + 0.75, r.boost end },
    }
    M.CHECKS = CHECKS

    local state = {}       -- [side] = { [group] = { key, since, said }, combat = { since, below, said } }
    local nextAt = 0
    local function st(side) state[side] = state[side] or { combat = {} }; return state[side] end

    local function call(e, key, msg)
        ctx.log("EngineLimits: " .. msg)
        ctx.outText("Navigator: " .. msg, 6)
        if ctx.voice then pcall(ctx.voice, e.side .. "_" .. key .. ".ogg") end
    end

    -- v1.57 (Toni, 30 Dec: engine hit by ground fire, oil pressure to zero, no call): an engine that loses its oil
    -- stops soon after, and the checks only ran above 500 RPM - so the oil pressure call never came. Now the
    -- oil pressure check keeps going for RUN_GRACE_S after the engine drops below 500 RPM in flight, and an
    -- engine stopping in flight is logged with its readings (for checking the gauge arguments in DCS).
    M.RUN_GRACE_S = 20
    function M.check(e, r, t, airborne)
        local s = st(e.side)
        local running = r.rpm and r.rpm > 500
        if running then
            s.lastRun, s.stopLogged = t, nil
        elseif airborne and s.lastRun and not s.stopLogged then
            s.stopLogged = true
            ctx.log(string.format("EngineLimits: %s engine below 500 RPM in flight (rpm %s, oil %s lb, oil %s C, coolant %s C)",
                e.name, tostring(r.rpm and math.floor(r.rpm)), tostring(r.oilP and math.floor(r.oilP)),
                tostring(r.oilT and math.floor(r.oilT)), tostring(r.coolant and math.floor(r.coolant))))
            -- v1.57 (Toni, 30 Dec): "Right/Left Engine failure. Emergency procedures, boss." - once per stop
            call(e, "engine_failure", string.format("%s engine failure. Emergency procedures, boss.",
                e.side == "port" and "Left" or "Right"))
        end
        local justStopped = not running and airborne and s.lastRun and t - s.lastRun <= M.RUN_GRACE_S
        local groups = {}
        for _, c in ipairs(CHECKS) do
            if not groups[c.group] then
                local out, v = false, nil
                if running and (airborne or not c.flight) then out, v = c.test(r)
                elseif justStopped and c.group == "oilP" then out, v = c.test(r) end     -- v1.57
                if out then groups[c.group] = { c = c, v = v } end
            end
        end
        for _, g in ipairs({ "coolant", "oilT", "oilP", "rpm", "boost" }) do
            local hit, gs = groups[g], s[g]
            if not hit then
                s[g] = nil
            else
                if not gs or gs.key ~= hit.c.key then
                    gs = { key = hit.c.key, since = t, said = nil }   -- new, or "high" became "over limit"
                    s[g] = gs
                end
                -- v1.51 (Toni, 26 Dec): oil pressure at zero (under ZERO_LB) is called once, not every minute
                local once = hit.c.key == "oil_press_low" and hit.v and hit.v < M.ZERO_LB
                if t - gs.since >= M.HOLD_S and (not gs.said or (not once and t - gs.said >= M.REPEAT_S)) then
                    gs.said = t
                    call(e, hit.c.key, string.format(hit.c.text, e.name, hit.v))
                end
            end
        end
        -- combat power: above the max continuous rating (2,650 RPM or +7 lb) for 5 min
        local cs = s.combat
        local above = running and ((r.rpm and r.rpm > 2650 + 25) or (r.boost and r.boost > 7 + 0.25))
        if above then
            cs.below = nil
            cs.since = cs.since or t
            if not cs.said and t - cs.since >= M.COMBAT_S then
                cs.said = true
                call(e, "combat_5min", string.format("%s engine's been at combat power five minutes", e.name))
            end
        elseif cs.since then
            cs.below = cs.below or t
            if t - cs.below >= M.COMBAT_RESET_S then cs.since, cs.below, cs.said = nil, nil, nil end
        end
    end

    function M.frame(inMosquito)
        if (ctx.config or {}).engineLimitCalls == false then return end
        local t = ctx.now()
        if t < nextAt then return end
        nextAt = t + M.STEP_S
        if not inMosquito then state = {}; return end
        local airborne = ctx.airborne and ctx.airborne() or false
        for _, e in ipairs(ENGINES) do M.check(e, M.read(e), t, airborne) end
    end

    function M.missionStart() state = {}; nextAt = 0 end
    M.ENGINES = ENGINES
    return M
end
