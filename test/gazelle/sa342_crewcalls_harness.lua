-- Stand-ins for sa342_crewcalls_test.py (not DCS; made from the OH-6A harness). A flight state S in instrument
-- units; cockpit arguments made from it with the module's own ASSUMED scales
-- (M.encode); Export functions in SI units. MODULE is set by the test.
-- S.agl is the true skid height (ft); the sim height is S.agl + S.ofs (reference
-- point above the skids, ft).
local KT, FPM = 1.94384449, 196.850394
local ARGMAP = { [16] = "torque", [15] = "tot", [135] = "n1", [52] = "nr" }   -- Gazelle device-0 args (n1 = NG rpm)

local function value(name)
    if name == "torque" then return S.tq elseif name == "tot" then return S.tot elseif name == "n1" then return S.n1
    elseif name == "n2" then return S.n2 elseif name == "nr" then return S.nr elseif name == "vvi" then return S.vs end
end

local function boom() if DCS_ERRORS then error("simulated DCS error") end end

function argument(n)
    boom()
    if NO_ARGS then return nil end
    local name = ARGMAP[n]
    if name then local v = value(name); if v == nil then return nil end; return M.encode(name, v) end
    return 0
end

local function simH() return (S.agl + S.ofs) * 0.3048 end
EXPORT = {
    LoGetAltitudeAboveGroundLevel = function() boom(); if NO_AGL or NO_HEIGHT then return nil end return simH() end,
    LoGetRadarAltimeter = function() boom(); if NO_HEIGHT then return nil end return simH() end,
    LoGetVerticalVelocity = function() boom(); if NO_VS_EXPORT then return nil end return S.vs / FPM end,
    LoGetTrueAirSpeed = function() boom(); if NO_TAS then return nil end return S.tas / KT end,
    LoGetIndicatedAirSpeed = function() boom(); if NO_TAS then return nil end return S.ias / KT end,
    LoGetVectorVelocity = function()
        boom()
        local h, f, r = S.hdg, S.fwd / KT, S.right / KT
        return { x = f * math.cos(h) - r * math.sin(h), y = S.vs / FPM, z = f * math.sin(h) + r * math.cos(h) }
    end,
}

function reset()
    T = 0
    CFG = {}
    if HOVERTQ_OFF then CFG.hoverTorqueCall = false end
    LOGS, VOICE, TXT, WHO, LINES = {}, {}, {}, {}, 0
    NO_ARGS, NO_TAS, NO_AGL, NO_HEIGHT, NO_VS_EXPORT, DCS_ERRORS, FLAG_UNKNOWN = false, false, false, false, false, false, false
    MISSING, SAVED = nil, false
    S = { agl = 0, ofs = 4, vs = 0, ias = 0, tas = 0, fwd = 0, right = 0, hdg = 0, ground = false,
          tq = 40, tot = 450, n1 = 43000, n2 = 0, nr = 387 }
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
        onGround = function() boom(); if FLAG_UNKNOWN then return nil end return S.ground end,
        soundExists = function(f) return not (MISSING or {})[f] and (SOUNDS == nil or SOUNDS[f] == true) end,
        oat = function() return 15 end,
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
        S.agl = from + (to - from) * f
        if fn then fn(f) end
        M.frame(true)
    end
    S.agl = to
end
function descend(from, to, fpm, fn) move(from, to, fpm, fn) end
function climb(from, to, fpm, fn) move(from, to, fpm, fn) end
-- on the ground (learns the skid offset), then lifted to h ft, slow and level
function lift(h)
    S.ground = true; S.agl = 0; S.vs = 0; hold(2); said(); texts()
    S.ground = false; S.agl = h; S.vs = 0; S.fwd = 0; S.right = 0; S.ias = 0; S.tas = 0
end

function said() local r = VOICE; VOICE = {}; return r end
function texts() local r = TXT; TXT = {}; return r end
function whos() local r = WHO; WHO = {}; return r end
function logHas(p) for _, l in ipairs(LOGS) do if l:find(p, 1, true) then return true end end return false end

reset()
