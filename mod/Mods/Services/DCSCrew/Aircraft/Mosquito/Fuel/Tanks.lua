-- Fuel/Tanks.lua  v0.28 (MosquitoCrew mod)
-- v0.28: a tank only warns after its gauge has stayed below the limit for
--       10 s (config fuelTankLowDelay; low g makes the gauges dip to zero
--       for a moment), and only if it held fuel first: above its limit +
--       3 gal and at least 20 % of full scale (config fuelTankArmFraction)
--       for 10 s with the gauges powered. Empty long-range tanks stay quiet.
--       "Tanks: <name> armed / warning" lines go to MosquitoCrew.log.
-- Watches the Mosquito's fuel contents gauges, one per tank, and warns when
-- a tank runs low. Loaded by MosquitoCrew_hook.lua; returns make(ctx).
--
-- Gauges (cockpit arguments on device 0, from DCS-BIOS Mosquito.lua - NOT
-- yet checked in DCS):
--   92 port inner, 93 starboard inner, 96 port outer, 97 starboard outer,
--   94 centre, 95 long range.
-- Full scale from the DCS flight manual (Fuel Tank Gauges Mk. IV): inner
-- 0-146, centre 0-53, long range 0-63, outer 0-59 gallons.
-- ASSUMED: argument 0 = empty, 1 = full scale, linear in between. The raw
-- values are written to MosquitoCrew.log ("Tanks: raw ...") so the scale can
-- be corrected from a flight.
--
-- The gauges only read with the electrical services switch on; when every
-- gauge reads (near) zero they are taken as off and nothing is said.
-- A tank only warns after it has been seen above its limit (so empty or
-- unfitted tanks stay quiet), once per fall; it re-arms when it is refilled
-- (drop-tank transfer into the outers) by 3 gallons above the limit.
--
-- ctx: log, now, config, argument(n) -> number|nil, outText(msg, sec),
--      voice(file) (optional)

return function(ctx)
    local M = {}

    local TANKS = {
        { key = "portInner",  arg = 92, full = 146, kind = "inner",     name = "port inner" },
        { key = "stbdInner",  arg = 93, full = 146, kind = "inner",     name = "starboard inner" },
        { key = "portOuter",  arg = 96, full = 59,  kind = "outer",     name = "port outer" },
        { key = "stbdOuter",  arg = 97, full = 59,  kind = "outer",     name = "starboard outer" },
        { key = "centre",     arg = 94, full = 53,  kind = "centre",    name = "centre" },
        { key = "longRange",  arg = 95, full = 63,  kind = "longRange", name = "long-range" },
    }
    M.TANKS = TANKS
    local DEFAULT_LOW = { inner = 25, outer = 10, centre = 8, longRange = 8 }   -- gallons
    local REARM_GAL   = 3
    local POLL_S      = 2.0
    local RAW_LOG_S   = 60
    local OFF_EPS     = 0.005
    local HOLD_S      = 10      -- seconds a reading must last (low to warn, full to arm)
    local ARM_FRACTION = 0.20   -- "held fuel": at least this part of full scale too

    local state = {}         -- key -> { armed = bool, gal = number }
    local lastPoll, lastRawLog, lastRawText = -1e9, -1e9, nil
    M.powered = false

    local function cfg() return ctx.config or {} end
    local function enabled() return cfg().fuelTankWarnings ~= false end

    local function limit(t)
        local low = cfg().fuelTankLow
        local v = type(low) == "table" and tonumber(low[t.kind]) or nil
        return v or DEFAULT_LOW[t.kind]
    end

    function M.say(msg, sec)
        ctx.log("Tanks: " .. msg)
        ctx.outText(msg, sec or 10)
    end

    -- gallons per tank (nil where the gauge can't be read), raw values
    function M.read()
        local out, raw = {}, {}
        for _, t in ipairs(TANKS) do
            local v = ctx.argument(t.arg)
            raw[#raw + 1] = string.format("%d=%s", t.arg, v and string.format("%.3f", v) or "nil")
            if v then out[t.key] = math.max(0, math.min(1, v)) * t.full end
        end
        return out, table.concat(raw, " ")
    end

    local function allOff(gal)
        local any = false
        for _, t in ipairs(TANKS) do
            local g = gal[t.key]
            if g then
                any = true
                if g > OFF_EPS * t.full then return false end
            end
        end
        return any   -- every readable gauge at zero (or none readable: not "off", just unknown)
    end

    local function holdS()
        local v = tonumber(cfg().fuelTankLowDelay)
        return (v and v >= 0) and v or HOLD_S
    end
    local function armAt(t)
        local f = tonumber(cfg().fuelTankArmFraction) or ARM_FRACTION
        return math.max(limit(t) + REARM_GAL, f * t.full)
    end

    local function advice(t)
        if t.kind == "outer" then return " - change the " .. (t.key == "portOuter" and "port" or "starboard") .. " fuel cock to MAIN SUPPLY" end
        return ""
    end

    -- every gauge at zero (power off, or a moment of low g): nothing counts, the timers wait
    function M.check(gal, t0)
        t0 = t0 or ctx.now()
        if allOff(gal) then M.powered = false; return end
        M.powered = true
        local hold = holdS()
        for _, t in ipairs(TANKS) do
            local g, s = gal[t.key], state[t.key]
            if not s then s = { armed = false }; state[t.key] = s end
            if g then
                s.gal = g
                local lim = limit(t)
                if g >= armAt(t) then                       -- holding fuel
                    s.lowSince = nil
                    s.fullSince = s.fullSince or t0
                    if not s.armed and t0 - s.fullSince >= hold then
                        s.armed = true
                        ctx.log(string.format("Tanks: %s armed at %.1f gal (limit %d)", t.name, g, lim))
                    end
                elseif g < lim then                         -- low
                    s.fullSince = nil
                    if s.armed then
                        s.lowSince = s.lowSince or t0
                        if t0 - s.lowSince >= hold then
                            s.armed, s.lowSince = false, nil
                            M.say(string.format("Navigator: %s tank low, about %d gallons%s", t.name, math.floor(g + 0.5), advice(t)), 12)
                            if ctx.voice then pcall(ctx.voice, "fuel_low.ogg") end
                        end
                    end
                else                                         -- in between: neither
                    s.fullSince, s.lowSince = nil, nil
                end
            end
        end
    end

    -- "Tank contents" (F10 Status): one line for all tanks
    function M.report()
        local gal = M.read()
        if allOff(gal) then
            M.say("Navigator: the fuel gauges read nothing - is the electrical services switch on?", 8)
            return
        end
        local parts = {}
        for _, t in ipairs(TANKS) do
            local g = gal[t.key]
            parts[#parts + 1] = string.format("%s %s", t.name, g and string.format("%d", math.floor(g + 0.5)) or "?")
        end
        M.say("Navigator: tanks (gal) - " .. table.concat(parts, ", "), 12)
    end

    function M.frame(inMosquito)
        if not inMosquito then return end
        local t = ctx.now()
        if t - lastPoll < POLL_S then return end
        lastPoll = t
        local gal, raw = M.read()
        if t - lastRawLog >= RAW_LOG_S and raw ~= lastRawText then
            lastRawLog, lastRawText = t, raw
            ctx.log("Tanks: raw " .. raw)
        end
        if enabled() then M.check(gal, t) end
    end

    function M.missionStart()
        state, lastPoll, lastRawLog, lastRawText = {}, -1e9, -1e9, nil
        M.powered = false
    end

    M.state = function() return state end
    return M
end
