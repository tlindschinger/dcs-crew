-- Stand-ins for crewcalls_test.py (not DCS). A flight state S in instrument
-- units; cockpit arguments made from it with the ASSUMED mainpanel_init.lua
-- scales; Export functions in SI units. MODULE is set by the test.
local KT, FPM = 1.94384449, 196.850394
local ARGMAP = { [134] = "vvi", [117] = "ias", [124] = "torque", [121] = "egt", [122] = "n2", [123] = "nr", [119] = "n1" }

function enc(name, x)
    local g = M.GAUGES[name]
    return M.interp(x, g.input, g.output)
end

-- radar altimeter digit k (1 = thousands ... 4 = units) as a 0-1 argument
function digit(alt, k, mode)
    alt = math.max(0, alt)
    local place = 10 ^ (4 - k)
    if k == 4 then return (alt % 10) / 10 end
    if mode == "rolling" then return (alt % (place * 10)) / (place * 10) end
    return (math.floor(alt / place) % 10) / 10
end
function decodeAt(ft, mode)
    return M.decodeRadarDigits(digit(ft, 1, mode), digit(ft, 2, mode), digit(ft, 3, mode), digit(ft, 4, mode))
end

local function value(name)
    if name == "vvi" then return S.vs elseif name == "ias" then return S.ias elseif name == "torque" then return S.tq
    elseif name == "egt" then return S.egt elseif name == "n2" then return S.n2 elseif name == "nr" then return S.nr
    elseif name == "n1" then return S.n1 end
end

local function boom() if DCS_ERRORS then error("simulated DCS error") end end

function argument(n)
    boom()
    if NO_ARGS then return nil end
    local name = ARGMAP[n]
    if name then local v = value(name); if v == nil then return nil end; return enc(name, v) end   -- v0.03: nil = unreadable
    if n == 467 then return RALT_MODE == "off" and 1 or 0 end
    if n >= 468 and n <= 471 then return digit(S.ralt, n - 467, RALT_MODE) end
    if n == 443 then return 0.5 end
    return 0
end

EXPORT = {
    LoGetRadarAltimeter = function() boom(); if NO_RALT_SIM then return nil end return (S.ralt + SIM_OFS_FT) * 0.3048 end,
    LoGetVerticalVelocity = function() boom(); return S.vs / FPM end,
    LoGetTrueAirSpeed = function() boom(); if NO_TAS then return nil end return S.tas / KT end,
    LoGetVectorVelocity = function()
        boom()
        if WORLD then return { x = WORLD.x, y = 0, z = WORLD.z } end
        local h, f, r = S.hdg, S.fwd / KT, S.right / KT
        return { x = f * math.cos(h) - r * math.sin(h), y = S.vs / FPM, z = f * math.sin(h) + r * math.cos(h) }
    end,
}

function reset(keepCfg)
    T = 0
    CFG = {}
    if HOVERTQ_OFF then CFG.hoverTorqueCall = false end   -- v0.03: sections 1-12 test the other calls
    LOGS, VOICE, TXT, WHO, TIMES, LINES = {}, {}, {}, {}, {}, 0
    NO_ARGS, NO_TAS, NO_RALT_SIM, DCS_ERRORS, WORLD = false, false, false, false, nil
    RALT_MODE, SIM_OFS_FT, SAVED = "stepped", 0, false
    S = { ralt = 0, vs = 0, ias = 0, tas = 0, fwd = 0, right = 0, hdg = 0, ground = false,
          tq = 30, egt = 500, n2 = 6600, nr = 324, n1 = 90 }
    M = dofile(MODULE)({
        log = function(m) LOGS[#LOGS + 1] = m end,
        now = function() return T end,
        config = CFG,
        saveConfig = function() SAVED = true end,
        argument = argument,
        getDevice = function() boom(); return nil end,
        selfData = function() boom(); return { Heading = S.hdg } end,
        export = function() return EXPORT end,
        voice = function(f, who) boom()
            if type(f) == "table" then LINES = (LINES or 0) + 1 end   -- v0.04: a clip list = one queued line
            for _, x in ipairs(type(f) == "table" and f or { f }) do VOICE[#VOICE + 1] = x; WHO[#WHO + 1] = who; TIMES[#TIMES + 1] = T end
        end,
        outText = function(m, sec) boom(); TXT[#TXT + 1] = m end,
        onGround = function() boom(); return S.ground end,
        soundExists = function(f) return not (MISSING or {})[f] end,
    })
end

local DT = 0.05
function hold(sec)
    local t1 = T + sec
    while T < t1 - 1e-9 do T = T + DT; M.frame(true) end
end
local function move(from, to, fpm, fn)
    local sign = to < from and -1 or 1
    S.vs = sign * fpm
    local dur = math.abs(to - from) / fpm * 60
    local t0 = T
    while T < t0 + dur - 1e-9 do
        T = T + DT
        local f = math.min(1, (T - t0) / dur)
        S.ralt = from + (to - from) * f
        if fn then fn(f) end
        M.frame(true)
    end
    S.ralt = to
end
function descend(from, to, fpm, fn) move(from, to, fpm, fn) end
function climb(from, to, fpm, fn) move(from, to, fpm, fn) end

function said() local r = VOICE; VOICE, WHO_LAST, TXT_LAST = {}, WHO, TXT; return r end
function texts() local r = TXT; TXT = {}; return r end
function whos() local r = WHO; WHO = {}; return r end
function times() local r = TIMES; TIMES = {}; return r end

reset()
