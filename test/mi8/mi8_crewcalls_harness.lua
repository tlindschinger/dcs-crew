-- Stand-ins for mi8_crewcalls_test.py (not DCS). A flight state S in feet, knots,
-- fpm, percent and C; cockpit arguments made from it with the ASSUMED Mi-8MTV2
-- mainpanel_init.lua scales (metric where the gauge is metric); Export functions
-- in SI units. MODULE is set by the test.
local KT, FPM, FT = 1.94384449, 196.850394, 3.2808399

function enc(name, x)
    local g = M.GAUGES[name]
    return M.interp(x, g.input, g.output)
end

local function boom() if DCS_ERRORS then error("simulated DCS error") end end

local function egtArgs(egt)
    if egt == nil then return nil, nil end
    return math.min(1, (egt + (COARSE_ERR or 0)) / 1200), (egt % 100) / 100
end

function argument(n)
    boom()
    if NO_ARGS then return nil end
    if n == 34 then return enc("ralt", math.max(0, S.ralt) / FT) end
    if n == 33 then return RALT_FLAG_SHOWN and 1 or 0 end
    if n == 16 then return enc("vvi", S.vs / FPM) end
    if n == 24 then return enc("ias", S.ias / KT) end
    if n == 42 then return S.nr and enc("nr", S.nr) end
    if n == 36 then return S.pitch and enc("pitch", S.pitch) end
    if n == 40 then return S.n1L and enc("n1L", S.n1L) end
    if n == 41 then return S.n1R and enc("n1R", S.n1R) end
    if n == 43 then return (egtArgs(S.egtL)) end
    if n == 44 then local _, f = egtArgs(S.egtL); return f end
    if n == 45 then return (egtArgs(S.egtR)) end
    if n == 46 then local _, f = egtArgs(S.egtR); return f end
    if n == 37 then return S.eprL and enc("eprL", S.eprL) end
    if n == 38 then return S.eprR and enc("eprR", S.eprR) end
    if n == 39 then return 0.5 end
    if n == 904 then return S.ram and enc("oat", S.ram) end
    if n == 64 then return LAMP270 end               -- 270 L FUEL light (ASSUMED arg)
    if n == 150 then return CHECK_SW end             -- LAMPS / OFF / FLASHER check switch (ASSUMED arg)
    return 0
end

EXPORT = {
    LoGetRadarAltimeter = function() boom(); if NO_RALT_SIM then return nil end return (S.ralt + SIM_OFS_FT) / FT end,
    LoGetVerticalVelocity = function() boom(); return S.vs / FPM end,
    LoGetTrueAirSpeed = function() boom(); if NO_TAS then return nil end return S.tas / KT end,
    LoGetVectorVelocity = function()
        boom()
        local h, f, r = S.hdg, S.fwd / KT, S.right / KT
        return { x = f * math.cos(h) - r * math.sin(h), y = S.vs / FPM, z = f * math.sin(h) + r * math.cos(h) }
    end,
    LoGetEngineInfo = function()
        boom()
        return { RPM = { left = S.n1L, right = S.n1R }, Temperature = { left = S.egtL, right = S.egtR } }
    end,
}

function reset()
    T = 0
    CFG = {}
    if HOVERTQ_OFF then CFG.hoverTorqueCall = false end
    LOGS, VOICE, TXT, WHO, LINES = {}, {}, {}, {}, 0
    NO_ARGS, NO_TAS, NO_RALT_SIM, DCS_ERRORS, RALT_FLAG_SHOWN = false, false, false, false, false
    SIM_OFS_FT, SAVED, MISSING, COARSE_ERR, NO_CTX_OAT = 0, false, {}, 0, false
    LAMP270, CHECK_SW = 0, 0
    S = { ralt = 0, vs = 0, ias = 0, tas = 0, fwd = 0, right = 0, hdg = 0, ground = false,
          nr = 95, pitch = 6, n1L = 90, n1R = 90, egtL = 750, egtR = 750, eprL = 8.0, eprR = 8.0,
          oat = 15, oatSrc = "mission atmosphere", ram = 15 }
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
            if type(f) == "table" then LINES = LINES + 1 end
            for _, x in ipairs(type(f) == "table" and f or { f }) do VOICE[#VOICE + 1] = x; WHO[#WHO + 1] = who end
        end,
        outText = function(m, sec) boom(); TXT[#TXT + 1] = m end,
        onGround = function() boom(); return S.ground end,
        soundExists = function(f) return not MISSING[f] end,
        oat = function() boom(); if NO_CTX_OAT or S.oat == nil then return nil end return S.oat, S.oatSrc end,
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

-- the 270 L light flashing (flasher circuit) for sec seconds, lit / dark half periods
function flash(sec, period)
    local t1, half = T + sec, (period or 1.0) / 2
    while T < t1 - 1e-9 do
        LAMP270 = (math.floor((T + 1e-6) / half) % 2 == 0) and 1 or 0
        T = T + DT; M.frame(true)
    end
end

function said() local r = VOICE; VOICE = {}; return r end
function texts() local r = TXT; TXT = {}; return r end
function whos() local r = WHO; WHO = {}; return r end
function logHas(s) for _, l in ipairs(LOGS) do if l:find(s, 1, true) then return true end end return false end

reset()
