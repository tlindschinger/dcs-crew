# Offline test for the Gazelle hover hold (Aircraft/SA342/Hover/HoverHold.lua, Gazelle project).
# Stand-in only, not DCS: a crude hovering "Gazelle" in Lua. v1.31 (Toni's first DCS test: the roll
# swung 3, -1.7, 8.1, -10.6 deg ... past 30 deg in ~5 s, period ~2-3 s): every control reaches the
# helicopter 0.15 s late and then with a 0.08 s response; the cyclic sets the roll / pitch ACCELERATION
# (rate-type), with a weak attitude spring - fast and lightly damped in roll (natural ~2.5 rad/s,
# damping ratio ~0.2), slower and better damped in pitch; the collective also rolls it (torque). With
# the v1.30 gains this stand-in swings in roll with a growing ~2-3 s period, like the log (section 0).
# The attitude tilts the rotor thrust (ground acceleration g * tan(tilt)), the collective sets the
# vertical acceleration and yaws it (torque), the pedals set the yaw acceleration. The hover trim is
# off-centre on every axis and the hover attitude is 4 deg nose up / 2 deg left wing down. Axis
# commands come in through Export.LoSetCommand (2013 / 2014 / 2015 / 2087) and show on the cockpit args
# 74 / 71 / 266 / 104 as arg = k * command + c - by default as Toni's log measured: 74 = -command,
# 71 / 266 = command, 104 = -0.5 * command + 0.5 - and in the Gazelle + collective command = lever DOWN
# (true sign -1). "sens" scales every control's effect (x0.3 .. x3 tested). 50 frames a second.
# Python 3 + lupa (Lua 5.1). Every gain in HoverHold.lua is ASSUMED and tuned against this model only.
import os, math
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew"))
HOVER = os.path.join(MOD, "Aircraft", "SA342", "Hover", "HoverHold.lua")
FT, KT = 0.3048, 0.514444

ok_all = True
def check(name, cond):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(("PASS " if cond else "FAIL ") + name)

SIM = r'''
local D2R = math.pi / 180
function newAC(o)
  o = o or {}
  local A = { x = 100, y = 250 + 20 * 0.3048, z = -50, vx = 0, vy = 0, vz = 0,
              th = 4, q = 0, ph = -2, p = 0, psi = 90, r = 0, th0 = 4, ph0 = -2,
              ground = 250, t = 0, dead = false, nr = 385, ng = 43000, torque = 55,
              -- the pilot's trim on each axis (command units) and arg = k * u + c
              trim = { [2013] = 0.12, [2014] = -0.05, [2015] = 0.2, [2087] = 0.1 },
              k = { [2013] = -1, [2014] = 1, [2015] = 1, [2087] = -0.5 },   -- Toni's log (v1.30 probe)
              c = { [2013] = -0.09, [2014] = -0.09, [2015] = 0, [2087] = 0.5 },   -- v1.32: Toni's cyclic trim offset
              sign = { [2013] = 1, [2014] = 1, [2015] = 1, [2087] = -1 },  -- the true signs (+ coll = DOWN)
              eff = {}, buf = {},
              ignore = {}, sent = {}, nsent = 0, sens = 1, gust = { f = 0, r = 0 }, noArg = {},
              -- v1.32: the cockpit arg shows the command argLag frames late, after an argTau s first-order move
              argLag = 1, argTau = 0, abuf = {}, shown = {},
              -- v1.32: the brake switch (FMAG arg 65, 1 = ON), the trimmer button (arg 50), cockpit clicks;
              -- trimBlocks = the cyclic ignores LoSetCommand while the trimmer is held; noDevice = no GetDevice
              fmag = 0, trimBtn = 0, trimBlocks = false, noDevice = false,
              -- v1.32 Level Flt: cruise = the trimmed airspeed (m/s) of a forward-flight stand-in, else nil (hover)
              cruise = nil, Nb = 1.0, Yv = 0.5, gammaTau = 1.0 }
  for k, v in pairs(o) do
    if type(v) == "table" and type(A[k]) == "table" then for k2, v2 in pairs(v) do A[k][k2] = v2 end else A[k] = v end
  end
  A.u = {}; for c, v in pairs(A.trim) do A.u[c] = v; A.shown[c] = v; A.buf[c] = { { t = -10, u = v } } end
  A.prevShown = {}; for c, v in pairs(A.shown) do A.prevShown[c] = v end
  return A
end
AC = newAC()
ARGMAP = { [74] = 2013, [71] = 2014, [266] = 2015, [104] = 2087 }
local function clamp(x, a, b) return math.max(a, math.min(b, x)) end
Export = {
  LoSetCommand = function(c, v)
    AC.nsent = AC.nsent + 1; AC.sent[c] = v
    if not AC.ignore[c] and not (AC.trimBlocks and AC.trimBtn > 0.5 and (c == 2013 or c == 2014)) then AC.u[c] = clamp(v, -1, 1) end
  end,
  LoGetIndicatedAirSpeed = function() return math.sqrt(AC.vx * AC.vx + AC.vz * AC.vz) end,
  LoGetVectorWindVelocity = function() return { x = 0, y = 0, z = 0 } end,
  LoGetSelfData = function()
    if AC.dead then return nil end
    return { Position = { x = AC.x, y = AC.y, z = AC.z }, Heading = AC.psi * D2R, Pitch = AC.th * D2R, Bank = AC.ph * D2R, Name = "SA342M" }
  end,
  LoGetVectorVelocity = function() return { x = AC.vx, y = AC.vy, z = AC.vz } end,
  LoGetAltitudeAboveGroundLevel = function() return AC.y - AC.ground end,
}
function argument(n)
  local c = ARGMAP[n]
  if c then
    if AC.noArg[n] then return nil end
    local b = AC.abuf[#AC.abuf - AC.argLag + 1]
    local u = (AC.argLag > 0 and b) and b[c] or (AC.argLag > 0 and AC.trim[c]) or AC.u[c]
    -- v1.34 argDelay[c] = N: from now on a NEW command shows only N frames after it was sent (Toni's 16 Dec probe)
    if AC.argDelay and AC.argDelay[c] and AC.dly and AC.dly[c] then u = AC.dly[c].shown end
    -- v1.34: argSent[c] = the arg shows the copilot's command although the helicopter flies the pilot's (ignore[c])
    if AC.argSent and AC.argSent[c] and AC.sent[c] then u = AC.sent[c] end
    return AC.k[c] * u + AC.c[c]
  end
  if n == 65 then return AC.fmag elseif n == 50 then return AC.trimBtn end
  return 0
end
CLICKS = {}
function getDevice(n)
  if AC.noDevice then return nil end
  return { performClickableAction = function(self, cmd, v)
    CLICKS[#CLICKS + 1] = string.format("%d:%d=%g", n, cmd, v)
    if n == 7 and cmd == 3007 then AC.fmag = v end
    if n == 8 and cmd == 3007 then AC.trimBtn = 1 elseif n == 8 and cmd == 3008 then AC.trimBtn = 0 end
  end }
end
function gauge(name)
  if name == "nr" then return AC.nr elseif name == "n1" then return AC.ng elseif name == "torque" then return AC.torque
  elseif name == "ralt" then return (AC.y - AC.ground) / 0.3048 end
end
-- the stand-in's response. v1.32: roll and pitch FITTED to Toni's v1.31 log (engage 1, 10 s: the sent
-- commands replayed, least squares on bank / pitch and their rates): roll acceleration 500 deg/s2 per unit
-- of roll command, damping 2.2 /s, attitude spring 2.7, sliding right rolls it left (8.9 deg/s2 per m/s),
-- 0.19 s late; pitch 184 deg/s2 per unit,
-- 0.28 s late (pitch damping 2.8, spring 1.3, moving forward pitches it up 1.9). Replayed open loop with his logged
-- velocities, the log's commands give his bank within 0.5 deg RMS and his pitch within 0.15 deg RMS over 10 s (section 0). V131M = the v1.31 stand-in (guessed, not fitted); MODEL.old = v1.30's.
MODEL = { lagP = 0.28, lagR = 0.19, lag = 0.15, tau = 0.03, Ld = 500, Lp = 2.24, Kph = 2.7, Lv = 8.9,
          Md = 184, Mq = 2.79, Kth = 1.3, Mv = -1.92, collRoll = 30 }
MODEL0 = {}; for k, v in pairs(MODEL) do MODEL0[k] = v end
V131M = { lagP = 0.15, lagR = 0.15, lag = 0.15, tau = 0.08, Ld = 500, Lp = 1.0, Kph = 6, Lv = 0, Md = 100, Mq = 3, Kth = 3, Mv = 0, collRoll = 30 }
function setModel(m) for k in pairs(MODEL) do MODEL[k] = nil end; for k, v in pairs(m) do MODEL[k] = v end end
-- a control as the helicopter feels it: LAG s late, then a TAU s first-order response
local function lagged(c, dt)
  local b = AC.buf[c] or {}; AC.buf[c] = b
  b[#b + 1] = { t = AC.t, u = AC.u[c] }
  local lag = (c == 2013 and MODEL.lagP) or (c == 2014 and MODEL.lagR) or MODEL.lag
  while #b > 1 and b[2].t <= AC.t - lag + 1e-9 do table.remove(b, 1) end
  local ud = b[1].u
  local e = AC.eff[c] or AC.trim[c]
  e = e + (ud - e) * math.min(1, dt / MODEL.tau)
  AC.eff[c] = e
  return e
end
function dev(c, dt) return AC.sens * AC.sign[c] * (lagged(c, dt) - AC.trim[c]) end
function step(dt)
  -- the cockpit args (v1.32): what the args show this frame
  local snap = {}
  for c, u in pairs(AC.u) do
    AC.shown[c] = AC.argTau > 0 and AC.shown[c] + (u - AC.shown[c]) * math.min(1, dt / AC.argTau) or u
    -- v1.33: Toni's v1.32 cruise log - the stick arg moves at most ~0.15 per frame (argSlew, command units)
    if AC.argSlew and AC.prevShown and AC.prevShown[c] then
      AC.shown[c] = clamp(AC.shown[c], AC.prevShown[c] - AC.argSlew, AC.prevShown[c] + AC.argSlew)
    end
    snap[c] = AC.shown[c]
  end
  AC.abuf[#AC.abuf + 1] = snap
  if AC.argDelay then
    AC.dly = AC.dly or {}
    for c, n in pairs(AC.argDelay) do
      local d = AC.dly[c]
      if not d then d = { shown = AC.u[c], pend = AC.u[c], since = 0 }; AC.dly[c] = d end
      if math.abs(AC.u[c] - d.pend) > 1e-9 then d.pend, d.since = AC.u[c], 0 end
      d.since = d.since + 1
      if d.since > n then d.shown = d.pend end
    end
  end
  AC.prevShown = snap
  if #AC.abuf > 10 then table.remove(AC.abuf, 1) end
  -- attitude: stick back (+ pitch command, true sign) -> nose up; roll + -> right
  local dp, dr, dc = dev(2013, dt), dev(2014, dt), dev(2087, dt)
  local h0 = AC.psi * D2R
  local vf0, vr0 = AC.vx * math.cos(h0) + AC.vz * math.sin(h0), -AC.vx * math.sin(h0) + AC.vz * math.cos(h0)
  if MODEL.old then
    AC.q = AC.q + dt * (9 * (AC.th0 + 50 * dp - AC.th) - 5 * AC.q)
    AC.p = AC.p + dt * (9 * (AC.ph0 + 50 * dr - AC.ph) - 5 * AC.p)
  else
    local V0 = AC.cruise or 0
    AC.q = AC.q + dt * (MODEL.Md * dp - MODEL.Mq * AC.q - MODEL.Kth * (AC.th - AC.th0) - MODEL.Mv * (vf0 - V0))
    -- cruise: no roll spring (roughly neutral in roll in forward flight)
    AC.p = AC.p + dt * (MODEL.Ld * dr - MODEL.Lp * AC.p - (AC.cruise and 0 or MODEL.Kph) * (AC.ph - AC.ph0) - MODEL.collRoll * dc - MODEL.Lv * vr0)
  end
  AC.th = AC.th + dt * AC.q
  AC.ph = AC.ph + dt * AC.p
  -- translation: tilt from the hover attitude accelerates
  local h = AC.psi * D2R
  local ch, sh = math.cos(h), math.sin(h)
  local vf, vr = AC.vx * ch + AC.vz * sh, -AC.vx * sh + AC.vz * ch
  local dy = dev(2015, dt)
  if AC.cruise then
    -- forward flight (v1.32 Level Flt): nose up -> climb (the flight path follows the pitch change, gammaTau
    -- late) and slows down; bank -> a coordinated turn; a yaw (pedal) swings the nose off the flight path ->
    -- sideslip, which the weathercock (Nb) and side force (Yv) take out
    local dth = (AC.th - AC.th0) * D2R
    local af
    if AC.energy then
      -- v1.35 energy stand-in (Toni's v1.34 log 16:56:46, 983 fpm / 84 kt, collective frozen at climb power): the
      -- power sets the total energy rate Ps = vy + V * dV/dt / g (ps0 at the pilot's lever, 12 m/s per unit of collective, less kV per m/s of
      -- speed gained: his climb power was level at ~115 kt); the pitch only splits it - nose down accelerates
      -- (g sin, less kd per m/s of extra speed, the attitude a faster trim needs) and the climb takes the rest
      local dv = vf - AC.cruise
      af = -9.81 * math.sin(dth) - AC.energy.kd * dv + AC.gust.f
      local ps = (AC.energy.ps0 or 0) + (AC.energy.kc or 12) * AC.gammaTau * dc - AC.energy.kV * dv
      AC.vy = AC.vy + dt * (ps - vf * af / 9.81 - AC.vy) / AC.gammaTau
    else
    AC.vy = AC.vy + dt * ((vf * math.sin(dth) - AC.vy) / AC.gammaTau + 12 * dc)
    af = -9.81 * math.sin(dth) - 0.06 * (vf - AC.cruise) + AC.gust.f
    end
    local beta = math.atan2(vr, math.max(vf, 1)) / D2R
    AC.r = AC.r + dt * (40 * dy - 1.5 * AC.r - 20 * dc + AC.Nb * beta)
    vf = vf + dt * af
    vr = vr + dt * (-AC.Yv * vr - vf * AC.r * D2R + AC.gust.r)
    local turn = 9.81 * math.tan(AC.ph * D2R) / math.max(vf, 5) / D2R
    AC.psi = (AC.psi + dt * (AC.r + turn)) % 360
    local h2 = AC.psi * D2R
    AC.vx, AC.vz = vf * math.cos(h2) - vr * math.sin(h2), vf * math.sin(h2) + vr * math.cos(h2)
    AC.torque = 55 + 150 * dc
  else
  local af = -9.81 * math.tan((AC.th - AC.th0) * D2R) - 0.06 * vf + AC.gust.f
  local ar = 9.81 * math.tan((AC.ph - AC.ph0) * D2R) - 0.06 * vr + AC.gust.r
  AC.vx = AC.vx + dt * (af * ch - ar * sh)
  AC.vz = AC.vz + dt * (af * sh + ar * ch)
  -- vertical: collective up -> climb; ground effect-free; ground stops it
  AC.vy = AC.vy + dt * (12 * dc - 0.6 * AC.vy)
  AC.torque = 55 + 150 * dc
  -- yaw: right pedal -> nose right, the collective (torque) yaws it left
  AC.r = AC.r + dt * (40 * dy - 1.5 * AC.r - 20 * dc)
  AC.psi = (AC.psi + dt * AC.r) % 360
  end
  AC.x = AC.x + dt * AC.vx; AC.z = AC.z + dt * AC.vz; AC.y = AC.y + dt * AC.vy
  if AC.y < AC.ground + 0.5 then AC.y = AC.ground + 0.5; if AC.vy < 0 then AC.vy = 0 end end
  AC.t = AC.t + dt
end
LOG, TEXTS, VOICE = {}, {}, {}
CONFIG = {}
function makeHover()
  local make = dofile(HOVERPATH)
  return make({
    log = function(s) LOG[#LOG + 1] = s end, config = CONFIG,
    now = function() return AC.t end, Export = function() return Export end,
    argument = argument, gauge = gauge, getDevice = function(n) return getDevice(n) end,
    outText = function(s) TEXTS[#TEXTS + 1] = s end, voice = function(f) VOICE[#VOICE + 1] = f end,
  })
end
-- run n seconds at 50 Hz; record stats
DT = 0.02
function run(H, sec, hook)
  local dt = DT
  local st = { maxPos = 0, maxH = -1e9, minH = 1e9, maxBank = 0, maxPitch = 0, maxTq = 0, minTq = 1e9 }
  local n = math.floor(sec / dt + 0.5)
  for i = 1, n do
    if hook then hook(i * dt) end
    step(dt)
    H.frame()
    local d = math.sqrt((AC.x - 100) ^ 2 + (AC.z + 50) ^ 2)
    if d > st.maxPos then st.maxPos = d end
    local h = AC.y - AC.ground
    if h > st.maxH then st.maxH = h end
    if h < st.minH then st.minH = h end
    if math.abs(AC.ph) > st.maxBank then st.maxBank = math.abs(AC.ph) end
    if H.engaged and math.abs(AC.ph) > (st.maxBankEng or 0) then st.maxBankEng = math.abs(AC.ph) end
    if math.abs(AC.th) > st.maxPitch then st.maxPitch = math.abs(AC.th) end
    if AC.torque > st.maxTq then st.maxTq = AC.torque end
    if AC.torque < st.minTq then st.minTq = AC.torque end
  end
  st.pos = math.sqrt((AC.x - 100) ^ 2 + (AC.z + 50) ^ 2)
  st.h = AC.y - AC.ground
  return st
end
function fresh(o)
  AC = newAC(o); LOG, TEXTS, VOICE, CLICKS = {}, {}, {}, {}; DT = 0.02
  for k in pairs(CONFIG) do CONFIG[k] = nil end
  return makeHover()
end
function lastText() return TEXTS[#TEXTS] or "" end
function allText() return table.concat(TEXTS, "\n") end
function allLog() return table.concat(LOG, "\n") end
function allVoice()
  local o = {}
  for _, v in ipairs(VOICE) do o[#o + 1] = type(v) == "table" and table.concat(v, "+") or tostring(v) end
  return table.concat(o, ",")
end
function allClicks() return table.concat(CLICKS, ",") end
-- a Level Flt stand-in: cruise at kt, 200 m above the ground, wings level
function cruiseAC(kt, o)
  -- v1.33: the cyclic as in Toni's v1.32 cruise log (l.1280-1403): his joystick near centre (pitch -0.016, roll
  -- +0.012), the magnetic brake's trim in the arg offset (arg 74 c +0.367, arg 71 c -0.126)
  local c = { cruise = kt * 0.5144, ph = 0, ph0 = 0, th = 2, th0 = 2, y = 450, ground = 250, psi = 90,
              trim = { [2013] = -0.016, [2014] = 0.012 }, c = { [2013] = 0.367, [2014] = -0.126 } }
  for k, v in pairs(o or {}) do
    if type(v) == "table" and type(c[k]) == "table" then for k2, v2 in pairs(v) do c[k][k2] = v2 end else c[k] = v end
  end
  local A = fresh(c)
  AC.vx, AC.vz = 0, AC.cruise   -- heading 90 = +z
  return A
end
'''

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().HOVERPATH = HOVER
lua.globals().PROFPATH = os.path.join(MOD, "Aircraft", "SA342", "profile.lua")
lua.execute(SIM)
G = lua.globals()
ev = lua.eval
def ex(code): lua.execute(code)

def engaged(): return bool(ev("H.engaged"))

# --- 0. before / after: Toni's v1.30 roll oscillation ---------------------
print("== v1.30 gains vs v1.32 defaults on the Gazelle-like stand-in")
# Toni's v1.31 log, engage 1 (4 Hz rows: t, sent pitch / roll command, bank, pitch, forward / right speed m/s):
# the sent commands and his speeds replayed open loop into the stand-in must give his bank and pitch
ex(r"""
TONIROWS = {
  { 0.02, -0.145, 0.247, 3.8, 4.2, 0.37, 1.03 },
  { 0.27, -0.073, 0.18, 7.6, 3.4, 0.18, 1.13 },
  { 0.52, -0.028, 0.121, 13.9, 1.7, 0.07, 1.34 },
  { 0.77, 0.002, 0.057, 19.4, 0.3, 0.03, 1.83 },
  { 1.02, 0.018, 0.051, 21.9, -0.6, 0.01, 2.46 },
  { 1.27, 0.02, 0.049, 21.4, -0.9, 0.01, 3.11 },
  { 1.52, 0.022, 0.051, 19.3, -0.8, 0.02, 3.72 },
  { 1.77, 0.021, 0.051, 15.9, -0.4, 0.03, 4.23 },
  { 2.02, 0.018, 0.048, 11.9, 0, 0.03, 4.58 },
  { 2.27, 0.011, 0.049, 7.5, 0.6, -0, 4.74 },
  { 2.52, 0.006, 0.055, 3.6, 1.1, -0.05, 4.69 },
  { 2.77, 0.004, 0.056, 0.8, 1.4, -0.13, 4.5 },
  { 3.02, 0.001, 0.053, -0.7, 1.6, -0.21, 4.22 },
  { 3.27, -0.002, 0.048, -1, 1.7, -0.31, 3.92 },
  { 3.52, -0.005, 0.048, -0.8, 1.7, -0.4, 3.66 },
  { 3.77, -0.008, 0.048, -0.4, 1.7, -0.49, 3.42 },
  { 4.02, -0.012, 0.048, 0.1, 1.6, -0.59, 3.21 },
  { 4.27, -0.015, 0.048, 0.7, 1.4, -0.67, 3.04 },
  { 4.52, -0.016, 0.048, 1.4, 1.2, -0.76, 2.9 },
  { 4.77, -0.016, 0.048, 2.1, 0.9, -0.83, 2.79 },
  { 5.02, -0.017, 0.048, 2.8, 0.6, -0.9, 2.71 },
  { 5.27, -0.017, 0.048, 3.4, 0.3, -0.96, 2.66 },
  { 5.52, -0.016, 0.048, 3.8, -0, -1, 2.62 },
  { 5.77, -0.017, 0.048, 4.1, -0.3, -1.04, 2.6 },
  { 6.02, -0.017, 0.048, 4.4, -0.6, -1.06, 2.59 },
  { 6.27, -0.017, 0.048, 4.6, -0.8, -1.07, 2.59 },
  { 6.52, -0.018, 0.048, 4.7, -1, -1.08, 2.6 },
  { 6.77, -0.018, 0.048, 4.8, -1.2, -1.07, 2.61 },
  { 7.02, -0.018, 0.048, 4.9, -1.4, -1.06, 2.63 },
  { 7.27, -0.019, 0.048, 5, -1.5, -1.04, 2.64 },
  { 7.52, -0.016, 0.048, 5, -1.6, -1.02, 2.66 },
  { 7.77, -0.015, 0.048, 5.1, -1.7, -0.99, 2.68 },
  { 8.02, -0.013, 0.048, 5.1, -1.8, -0.96, 2.69 },
  { 8.27, -0.012, 0.048, 5, -1.8, -0.93, 2.71 },
  { 8.52, -0.012, 0.048, 5, -1.8, -0.9, 2.72 },
  { 8.77, -0.011, 0.048, 5, -1.8, -0.86, 2.74 },
  { 9.02, -0.01, 0.048, 5, -1.8, -0.83, 2.75 },
  { 9.27, -0.01, 0.048, 5, -1.8, -0.8, 2.75 },
  { 9.52, -0.01, 0.048, 4.9, -1.8, -0.76, 2.76 },
  { 9.77, -0.01, 0.048, 4.9, -1.8, -0.74, 2.77 },
}

AC = newAC({ ph = 3.8, ph0 = 3.8, th = 4.2, th0 = 4.2, trim = { [2013] = 0.018, [2014] = -0.004 } })
local function at(t, i) local a, b = TONIROWS[1], TONIROWS[#TONIROWS]
  if t <= a[1] then return a[i] end
  for j = 1, #TONIROWS - 1 do if TONIROWS[j][1] <= t and t <= TONIROWS[j + 1][1] then a, b = TONIROWS[j], TONIROWS[j + 1] end end
  return a[i] + (t - a[1]) / (b[1] - a[1]) * (b[i] - a[i]) end
-- the probe had already sent the first command before the first row
for _, c in ipairs({ 2013, 2014 }) do local u0 = at(0.02, c == 2013 and 2 or 3); AC.buf[c] = { { t = -10, u = u0 } }; AC.eff[c] = u0; AC.u[c] = u0 end
local t, n, sb, sp, pk = 0.02, 0, 0, 0, 0
local h = AC.psi * math.pi / 180
while t < TONIROWS[#TONIROWS][1] do
  AC.u[2013] = at(t, 2); AC.u[2014] = at(t, 3)
  local f, r = at(t, 6), at(t, 7); AC.vx = f * math.cos(h) - r * math.sin(h); AC.vz = f * math.sin(h) + r * math.cos(h)
  step(0.01); t = t + 0.01
  for _, row in ipairs(TONIROWS) do if math.abs(row[1] - t) < 0.005 then
    n = n + 1; sb = sb + (AC.ph - row[4]) ^ 2; sp = sp + (AC.th - row[5]) ^ 2 end end
  pk = math.max(pk, AC.ph)
end
VAL = { b = math.sqrt(sb / n), p = math.sqrt(sp / n), pk = pk, n = n }
""")
check("the stand-in replays Toni's engage 1 (%d rows): bank %.2f deg RMS, pitch %.2f deg RMS, peak bank %.1f (his 21.9)"
      % (ev("VAL.n"), ev("VAL.b"), ev("VAL.p"), ev("VAL.pk")), ev("VAL.b") < 0.6 and ev("VAL.p") < 0.2 and abs(ev("VAL.pk") - 21.9) < 1.5)
V130 = {"crewHoverPosK": 0.25, "crewHoverMaxSpeedMs": 2.0, "crewHoverVelK": 0.6, "crewHoverVelKi": 0.08, "crewHoverMaxTiltDeg": 8,
        "crewHoverTiltRateDeg": 6, "crewHoverPitchKp": 0.06, "crewHoverPitchKd": 0.012, "crewHoverPitchKi": 0.03, "crewHoverRollKp": 0.06,
        "crewHoverRollKd": 0.012, "crewHoverRollKi": 0.03, "crewHoverCyclicAuthority": 0.25, "crewHoverCyclicRate": 0.4,
        "crewHoverYawKp": 0.1, "crewHoverYawKi": 0.02}
G.V130 = lua.table_from(V130)
def swings(cfg, sens=1.0, sec=12):
    ex("H = fresh({ sens = %g }); for k, v in pairs(%s) do CONFIG[k] = v end; AC.gust.r = 0.3; H.command('toggle'); PK = {}; LASTS = 0; CUR = 0" % (sens, cfg))
    # half-swing peaks of the bank about its hover attitude, while engaged
    ex("""S = run(H, %g, function() if H.engaged then local d = AC.ph - AC.ph0; local sg = d > 0 and 1 or -1
          if math.abs(d) > 0.5 then if sg ~= LASTS then if LASTS ~= 0 then PK[#PK + 1] = CUR end; LASTS = sg; CUR = 0 end
          if math.abs(d) > math.abs(CUR) then CUR = d end end end end)""" % sec)
    return [round(ev("PK[%d]" % i), 1) for i in range(1, ev("#PK") + 1)]
ex("V130NG = {}; for k, v in pairs(V130) do V130NG[k] = v end; V130NG.crewHoverOscGuard = false; V130NG.crewHoverEarlyS = 0; V130NG.crewHoverExitBankDeg = 30")
pk = swings("V130NG")
check("v1.30 gains: the bank swings and grows like Toni's log (peaks %s), the hold ends" % pk,
      len(pk) >= 3 and abs(pk[-1]) > 2 * abs(pk[0]) and not engaged())
pk = swings("{}", 1.0, 30)
check("v1.32 defaults: no growing swing (peaks %s), still holding" % pk,
      engaged() and all(abs(p) < 4 for p in pk) and "oscillat" not in ev("allLog()"))
ex("MODEL.old = true"); pk = swings("V130", 1.0, 30); ex("MODEL.old = nil")
check("why v1.30 passed its tests: on the old (attitude-type, no lag) stand-in the v1.30 gains held (peaks %s)" % pk, engaged())

# --- 1. gates -------------------------------------------------------------
print("== engage gates")
cases = [
    ("moving 7.8 kt (gate 6 kt)", "vx = 4", "still moving"),
    ("sinking 236 fpm (gate 200 fpm)", "vy = -1.2", "sinking"),
    ("climbing 236 fpm", "vy = 1.2", "climbing"),
    ("too high", "y = 250 + 800 * 0.3048", "too high"),   # v1.35: limit 700 ft
    ("on the ground", "y = 250 + 0.5", "on the ground"),
    ("banked", "ph = 15", "level it out"),
    ("low rotor", "nr = 330", "rotor is low"),
]
for name, init, want in cases:
    ex("H = fresh({ %s }); H.command('toggle')" % init)
    t = ev("lastText()")
    check("declines when %s: %r" % (name, t), not engaged() and want in t and "can't take control" in t and ev("AC.nsent") == 0)
ex("H = fresh(); Export.LoIsOwnshipExportAllowed = function() return false end; H.command('toggle')")
check("declines when the server blocks own-ship export", not engaged() and "blocks own-aircraft data" in ev("lastText()"))
ex("Export.LoIsOwnshipExportAllowed = nil")
# v1.31 (Toni): GS < 6 kt, |VS| < 200 fpm - his v1.30 declines (4 kt, 107 / 125 fpm) now engage
for name, init in [("drifting 5 kt", "vx = 2.6"), ("climbing 177 fpm", "vy = 0.9"), ("sinking 177 fpm", "vy = -0.9")]:
    ex("H = fresh({ %s }); H.command('toggle')" % init)
    check("engages when %s (v1.30 declined)" % name, engaged())
check("defaults: crewHoverMaxGsKt 6, crewHoverMaxVsFpm 200", ev("H.DEFAULTS.crewHoverMaxGsKt") == 6 and ev("H.DEFAULTS.crewHoverMaxVsFpm") == 200)
ex("H = fresh(); H.command('up')")
check("a Move Up click without control: 'use Hover Control first'", "use Hover Control first" in ev("lastText()") and not engaged())

# --- 2. engage, probe, steady hold --------------------------------------
print("== engage and hold")
ex("H = fresh(); H.command('toggle')")
check("engages in a stable hover (probe phase)", engaged() and ev("H.state") == "probe")
first = ev("AC.sent[2013]")
check("first pitch command off the pilot's stick by at most the trim offset |c| 0.09 (%.3f, pilot 0.12)" % first, abs(first - 0.12) <= 0.09 + 1e-6)
ex("S = run(H, 1)")
check("probe done: holding, 'I have control' said and played",
      ev("H.state") == "hold" and "I have control" in ev("allText()") and ev("VOICE[1]") == "cp_i_have_control.ogg")
check("probe logged the axes and the offsets", "probe pitch: LoSetCommand 2013 ok" in ev("allLog()") and "probe coll: LoSetCommand 2087 ok" in ev("allLog()")
      and "offsets c pitch -0.090, roll -0.090, yaw +0.000, coll +0.500" in ev("allLog()"))
ex("S = run(H, 60)")
check("60 s steady: within 0.5 m of the hover point (max %.2f)" % ev("S.maxPos"), ev("S.maxPos") < 0.5)
check("60 s steady: height within 1 ft (%.2f..%.2f m)" % (ev("S.minH"), ev("S.maxH")),
      ev("S.maxH") - 20 * FT < FT and 20 * FT - ev("S.minH") < FT)
check("60 s steady: heading within 1 deg (%.2f)" % ev("AC.psi"), abs(ev("AC.psi") - 90) < 1)
check("status line", "hovering 20 ft, heading 090" in ev("H.status"))

# --- 3. step targets ------------------------------------------------------
print("== Move Up / Down, Turn Left / Right")
ex("H.command('up'); H.command('up'); H.command('up')")
check("three Move Up clicks add up: target 50 ft at once, the call waits for the quiet period", abs(ev("H.hold().hTarget") - 50 * FT) < 0.01 and "up to 50 ft" not in ev("allText()"))
ex("S = run(H, 40)")
check("then 'moving up to 50 ft' once", ev("allText()").count("moving up to 50 ft") == 1)
over = ev("S.maxH") / FT - 50
check("climbs to 50 ft smoothly: overshoot %.2f ft, now %.1f ft" % (over, ev("S.h") / FT), over < 1.0 and abs(ev("S.h") / FT - 50) < 1)
check("position held during the climb (max %.2f m)" % ev("S.maxPos"), ev("S.maxPos") < 1.0)
# climb rate limited: in the first 5 s of a new 30 ft step it climbs no more than ~12 ft
ex("H.command('up'); H.command('up'); H.command('up'); MAXVS = 0; S = run(H, 35, function() if AC.vy > MAXVS then MAXVS = AC.vy end end)")
check("rate-limited climb: at most ~2 ft/s (max %.2f ft/s), 80 ft reached" % (ev("MAXVS") / FT), 1.5 < ev("MAXVS") / FT < 2.3 and abs(ev("S.h") / FT - 80) < 1)
ex("for i = 1, 4 do H.command('down') end; S = run(H, 40)")
under = 40 - ev("S.minH") / FT
check("four Move Down clicks: 80 -> 40 ft, undershoot %.2f ft" % under, abs(ev("S.h") / FT - 40) < 1 and under < 1.0)
ex("H.command('left'); H.command('left')")
check("two Turn Left clicks: heading target 070", abs(ev("H.hold().hdgTarget") - 70) < 0.01)
# heading never passes 70 by more than 1.5 deg (no overshoot)
ex("MINPSI = 360; S = run(H, 30, function() if AC.psi < MINPSI then MINPSI = AC.psi end end)")
check("turns left to 070, overshoot under 1.5 deg (now %.2f, min %.2f)" % (ev("AC.psi"), ev("MINPSI")),
      abs(ev("AC.psi") - 70) < 1 and ev("MINPSI") > 68.5)
check("position held in the turn (max %.2f m)" % ev("S.maxPos"), ev("S.maxPos") < 1.0)
ex("for i = 1, 3 do H.command('right') end; S = run(H, 30)")
check("three Turn Right clicks: 070 -> 100", abs(ev("AC.psi") - 100) < 1)
ex("for i = 1, 5 do H.command('down') end")
check("Move Down stops at 5 ft", abs(ev("H.hold().hTarget") - 5 * FT) < 0.01 and "as low as I go" in ev("allText()"))
ex("for i = 1, 3 do H.command('up') end; S = run(H, 40)")

# --- 4. gust and return ---------------------------------------------------
print("== gust")
ex("""S = run(H, 40, function(t) if t < 3 then AC.gust.f = 0.6; AC.gust.r = -0.3 else AC.gust.f = 0; AC.gust.r = 0 end end)""")
disp = ev("S.maxPos")
check("gust pushes it off (%.2f m) and it comes back (%.2f m)" % (disp, ev("S.pos")), disp > 1 and ev("S.pos") < 0.5)
# no oscillation: after the return, the distance doesn't swing back out
ex("""RET = {}; S = run(H, 30, function(t) RET[#RET+1] = math.sqrt((AC.x-100)^2 + (AC.z+50)^2) end)""")
check("no oscillation after the gust (max %.2f m in the next 30 s)" % ev("S.maxPos"), ev("S.maxPos") < 0.5)
check("still engaged, no sign flip", engaged() and "looks reversed" not in ev("allLog()"))
ex("""S = run(H, 60, function(t) AC.gust.f = 0.4 end)""")
check("steady wind: the integral holds the point (%.2f m)" % ev("S.pos"), ev("S.pos") < 1.0)
ex("AC.gust.f = 0; S = run(H, 30)")
# v1.44 (Toni's v1.43 test: after a turn the crosswind needed more than 6 deg of bank - drifted 15 m, handed back)
ex("""S = run(H, 90, function(t) AC.gust.r = 1.6 * math.min(1, t / 20) end)""")   # the crosswind builds as he turns
check("v1.44 strong crosswind building over 20 s (needs ~9 deg of bank): held (%.2f m now, max %.2f m), still engaged" % (ev("S.pos"), ev("S.maxPos")),
      ev("S.pos") < 1.5 and ev("S.maxPos") < 10 and engaged())
ex("AC.gust.r = 0; S = run(H, 40)")
ex("""S = run(H, 90, function(t) AC.gust.r = 1.6 end)""")
check("v1.44 the same crosswind all at once: pushed off (max %.2f m) but held below the 15 m hand-back, back on the point (%.2f m)" % (ev("S.maxPos"), ev("S.pos")),
      ev("S.maxPos") < 15 and ev("S.pos") < 1.5 and engaged())
check("v1.45 crewHoverMaxTiltDeg 15, crewHoverCyclicAuthority 0.35", ev("H.DEFAULTS.crewHoverMaxTiltDeg") == 15 and ev("H.DEFAULTS.crewHoverCyclicAuthority") == 0.35)
ex("AC.gust.r = 0; S = run(H, 40)")

# --- 5. stick moves ignored, Control hands back ---------------------------
print("== pilot inputs ignored")
ex("""S = run(H, 10, function(t) if t > 1 and t < 1.1 then AC.u[2013] = -0.4; AC.u[2087] = 0.6; AC.u[2015] = -0.5 end end)""")
check("the pilot's stick / collective / pedals moving: still engaged, held (%.2f m)" % ev("S.pos"),
      engaged() and ev("S.maxPos") < 2 and "you have control" not in ev("allText()").lower())
ex("H.command('toggle')")
check("Control hands back: 'You have control'", not engaged() and "you have control" in ev("lastText()").lower() and ev("VOICE[#VOICE]") == "cp_you_have_control.ogg")
n = ev("AC.nsent")
ex("S = run(H, 2)")
check("nothing sent after the hand-back", ev("AC.nsent") == n)

# --- 6. safety exits ------------------------------------------------------
print("== safety exits")
def engage_hold(o=""):
    ex("H = fresh({ %s }); H.command('toggle'); S = run(H, 3)" % o)
    return engaged() and ev("H.state") == "hold"
for name, act, want in [
    ("aircraft destroyed / crew dead / ejected", "AC.dead = true", "lost our own-aircraft data"),
    ("rotor rpm low", "AC.nr = 300", "rotor rpm low"),
    ("engine failure (NG)", "AC.ng = 20000", "engine NG low"),
    ("extreme bank", "AC.ph = 35", "attitude is beyond my limits"),
    ("far from the hover point", "AC.x = AC.x + 40", "drifted"),
    ("far off the height", "AC.y = AC.y + 20", "too far off the height"),
]:
    ok = engage_hold()
    ex(act + "; S = run(H, 2)")
    t = ev("lastText()")
    check("exit on %s: %r" % (name, t[:90]), ok and not engaged() and want in t and "you have control" in t.lower()
          and ("hands back: " in ev("allLog()")))
ok = engage_hold()
ex("H.missionStop()")
check("mission stop: hands back (quietly)", ok and not engaged())

# --- 7. probe (v1.32): fixed slopes, only the trim offset c is found -------
print("== probe")
def back_on_pilot(a0s):
    """every arg within 0.01 of the pilot's arg at engage (after a decline)"""
    return all(abs(ev("argument(%d)" % n) - v) <= 0.01 for n, v in a0s.items())
def a0s_now(): return {n: ev("argument(%d)" % n) for n in (74, 71, 266, 104)}
ex("H = fresh({ ignore = { [2087] = true } }); H.command('toggle'); S = run(H, 1)")
check("collective doesn't follow LoSetCommand: declines", not engaged() and "collective doesn't answer" in ev("allText()"))
ex("H = fresh({ ignore = { [2013] = true } }); H.command('toggle'); S = run(H, 1)")
check("cyclic doesn't follow: declines with the trimmer hint", not engaged() and "cyclic (pitch) doesn't answer" in ev("allText()") and "trimmer" in ev("allText()"))
ex("H = fresh({ c = { [2013] = 0.15 } }); H.command('toggle'); S = run(H, 1)")
base = ev("H.hold().base.pitch")
check("trimmer offset +0.15 on the pitch arg: the probe finds the pilot's 0.12 (%.3f), c logged" % base,
      abs(base - 0.12) < 0.005 and "probe pitch: offset c +0.150" in ev("allLog()"))
ex("S = run(H, 30)")
check("... and holds (%.2f m)" % ev("S.pos"), engaged() and ev("S.pos") < 0.5)
# v1.33: C_MAX 0.35 -> 0.6 (Toni's v1.32 cruise trim offset on arg 74 was ~+0.36)
ex("H = fresh({ c = { [2014] = 0.65 } }); A0 = {}; H.command('toggle'); S = run(H, 1)")
check("roll trim offset +0.65 (more than 0.60): declines with the reason (%r)" % ev("lastText()")[:90],
      not engaged() and "offset c +0.650 - more than 0.60" in ev("allLog()") and "cyclic (roll) sits too far off" in ev("lastText()"))
ex("H = fresh({ c = { [2013] = 0.367 } }); H.command('toggle'); S = run(H, 1)")
check("pitch trim offset +0.367 (Toni's cruise): accepted (%r)" % ev("lastText()")[:60], engaged() and "probe pitch: LoSetCommand 2013 ok" in ev("allLog()"))
# v1.33 SAFETY: an axis whose readings disagree with the fixed slope is put back on its FIRST command (the best
# estimate) and never moved more than 0.05 from it - no secant, no chasing; the others go back on the pilot's
# position; the text tells him to move that control to take it back
def restore_cmds_ok(cmds, failing):
    """every command sent after the decline started within 0.05 of that axis's restore anchor; the failing axis's
    anchor = its first command"""
    ok = True
    for n, c in cmds:
        anchor, u1 = ev("H.hold().P.%s.ranchor" % n), ev("H.hold().P.%s.u1" % n)
        sent = [ev("RC[%d][2]" % i) for i in range(1, ev("#RC") + 1) if ev("RC[%d][1]" % i) == c]
        ok = ok and anchor is not None and all(abs(v - anchor) <= 0.05 + 1e-9 for v in sent)
        if n == failing: ok = ok and abs(anchor - u1) < 1e-9
    return ok
G_HOOK = """RC = {}; ORIG_LS = ORIG_LS or Export.LoSetCommand; local ls = ORIG_LS; Export.LoSetCommand = function(c, v) if H.hold().phase == 'restore' then RC[#RC + 1] = { c, v } end; ls(c, v) end"""
AXN = {266: ("yaw", 2015), 104: ("coll", 2087), 74: ("pitch", 2013), 71: ("roll", 2014)}
for nm, n, o, take in [("pedal", 266, "k = { [2015] = -1 }", "pedals"), ("collective (the v1.30 guess)", 104, "k = { [2087] = 0.5 }", "collective"),
                 ("pitch (arg = + command)", 74, "k = { [2013] = 1 }", "cyclic"), ("roll (arg = - command)", 71, "k = { [2014] = -1 }", "cyclic")]:
    ex("H = fresh({ %s })" % o); a0 = a0s_now()
    ex(G_HOOK)
    ex("MAXOFF = 0; H.command('toggle'); S = run(H, 1)")
    ex("Export.LoSetCommand = ORIG_LS")
    t = ev("lastText()")
    others = {k: v for k, v in a0.items() if k != n}
    check("%s arg runs the other way: declines (%r), that axis left within 0.05 of its first command (no chasing), the others back on the pilot's position (arg now / at engage: %s), 'move your %s to take it back'"
          % (nm, t[30:80], ", ".join("%d %.3f/%.3f" % (k, ev("argument(%d)" % k), v) for k, v in a0.items()), take),
          not engaged() and ("move the wrong way" in t or "moves the wrong way" in t or "too far off" in t) and back_on_pilot(others)
          and restore_cmds_ok([AXN[k] for k in a0], AXN[n][0]) and ("move your " + take + " to take it back") in t
          and "mirror" not in ev("allLog()"))
ex("H = fresh({ k = { [2014] = 3 } })"); a0 = a0s_now(); ex("H.command('toggle'); S = run(H, 1)")
check("roll arg moves 3x the expected: declines (%r), the roll left on its first command, the rest back on the pilot's position" % ev("lastText()")[30:90],
      not engaged() and ("moves more than I expect" in ev("lastText()") or "too far off" in ev("lastText()"))
      and back_on_pilot({k: v for k, v in a0.items() if k != 71}) and abs(ev("AC.sent[2014]") - ev("H.hold().P.roll.u1")) < 1e-9)
ex("H = fresh({ k = { [2015] = -1 } }); H.command('toggle'); S = run(H, 1)")
check("pedals: 'the pedals sit / move' (plural): %r" % ev("lastText()")[30:80], "the pedals sit" in ev("lastText()") or "the pedals move" in ev("lastText()"))
for n in (266, 104, 74):
    ex("H = fresh({ noArg = { [%d] = true } }); H.command('toggle')" % n)
    check("arg %d unreadable: declines before sending anything (%r)" % (n, ev("lastText()")[:70]),
          not engaged() and "can't see where the" in ev("lastText()") and ev("AC.nsent") == 0)
ex("H = fresh(); H.command('toggle'); S = run(H, 0.06); H.command('toggle'); S = run(H, 0.5)")
check("Control during the probe: hands back with every control on the pilot's position",
      not engaged() and abs(ev("AC.sent[2013]") - 0.12) < 0.005 and abs(ev("AC.sent[2014]") + 0.05) < 0.005 and "put back where the pilot had them" in ev("allLog()"))

# the first frames: off by at most |c - c_last| (c_last 0 on the first engage: |c_trim| = 0.09), on the
# pilot's position within 100 ms, then only the 0.02 step; never a mirror, never a bogus base
def probe_trace(o, cmd, pilot, dt=0.02):
    # WR: what was sent at each frame's time (the hook runs before the next frame, so AC.t - T0 = the last frame's time)
    ex("H = fresh({ %s }); DT = %g; WR = {}; H.command('toggle'); WR[#WR + 1] = { 0, AC.sent[%d] }" % (o, dt, cmd))
    ex("T0 = AC.t; S = run(H, 0.6, function() WR[#WR + 1] = { AC.t - T0, AC.sent[%d] } end)" % cmd)
    vals = [(ev("WR[%d][1]" % i), ev("WR[%d][2]" % i)) for i in range(1, ev("#WR") + 1)]
    first = abs(vals[0][1] - pilot)
    ok_at = next((t for t, v in vals if abs(v - pilot) <= 0.005), None)
    worst = max(abs(v - pilot) for t, v in vals)
    return first, ok_at, worst
for o, cmd, pilot, nm in [("", 2087, 0.1, "collective"), ("", 2013, 0.12, "pitch"), ("", 2014, -0.05, "roll"), ("", 2015, 0.2, "pedals")]:
    first, ok_at, worst = probe_trace(o, cmd, pilot)
    cl = 0.0 if cmd in (2087, 2015) else 0.09
    check("%s: the first command is off by %.3f (<= |c_trim| %.2f), on the pilot's position at %.0f ms (<= 100), never more than %.3f off"
          % (nm, first, cl, (ok_at or 9) * 1000, worst),
          first <= cl + 1e-6 and ok_at is not None and ok_at <= 0.1 + 1e-6 and worst <= max(cl, 0.02) + 1e-6)

# --- 7a. collective sign from the probe ---------------------------------
print("== collective sign")
ex("H = fresh(); H.command('toggle'); S = run(H, 1)")
check("arg 104 runs against the command: collective sign -1 from the probe (logged)",
      ev("H.hold().sign.coll") == -1 and "probe coll: sign -1 from the probe" in ev("allLog()"))
check("pitch / roll / yaw signs: not derived, logged as ASSUMED", "probe pitch: sign 1 from the default (ASSUMED, not derived" in ev("allLog()")
      and "probe roll: sign 1 from the default" in ev("allLog()") and "probe yaw: sign 1 from the default" in ev("allLog()"))
ex("TQ = {}; S = run(H, 30)")
check("no collective surge: torque %.0f..%.0f %% in the first 30 s (Toni's v1.30: 55..92)" % (ev("S.minTq"), ev("S.maxTq")),
      ev("S.maxTq") - ev("S.minTq") < 10 and "looks reversed" not in ev("allLog()"))
ex("MN, MX = 999, 0; S = run(H, 30, function() MN = math.min(MN, AC.psi); MX = math.max(MX, AC.psi) end)")
check("pedals stable with the collective right: heading %.2f..%.2f (Toni's log: within 0.6 deg)" % (ev("MN"), ev("MX")), ev("MX") - ev("MN") < 0.6)
ex("H = fresh({ sign = { [2087] = 1 } }); CONFIG.crewHoverCollSign = 1; H.command('toggle'); S = run(H, 1)")
check("an explicit crewHoverCollSign in the config wins over the probe (logged)",
      ev("H.hold().sign.coll") == 1 and "probe coll: sign 1 from the config crewHoverCollSign (set by hand" in ev("allLog()"))
check("default crewHoverCollSign -1", ev("H.DEFAULTS.crewHoverCollSign") == -1)

# --- 7c. Toni's v1.31 test replayed (dcs.log l.1619-1705) ---------------------------------------
# Engage 1: AGL 3.5 m, GS 2.2 kt, VS -11 fpm, pitch 3.5, bank 3.6; arg 74 -0.127 / arg 71 -0.089 at
# engage, trim offsets c -0.114 / -0.093 (what v1.31's misfired mirror saw: -0.241 / -0.182 for its
# first commands). v1.31: mirrored both, base roll +0.248 with the pilot at ~0, 22 deg of bank, slid 30 m.
# Engage 2 (l.1717): 11.7 m, GS 2.8 kt, VS +47 fpm, pitch -0.4, bank 2.8, the v1.31 bogus values reused.
print("== Toni's v1.31 engages replayed")
TONI1 = ("y = 250 + 3.5, th = 3.5, th0 = 3.5, ph = 3.6, ph0 = 3.6, psi = 196, vy = -0.056, "
         "trim = { [2013] = 0.013, [2014] = 0.004, [2015] = 0.355, [2087] = -0.075 }, c = { [2013] = -0.114, [2014] = -0.093 }")
TONI2 = ("y = 250 + 11.7, th = -0.4, th0 = -0.4, ph = 2.8, ph0 = 2.8, psi = 169, vy = 0.24, "
         "trim = { [2013] = -0.04, [2014] = -0.006, [2015] = 0.459, [2087] = -0.203 }, c = { [2013] = -0.08, [2014] = -0.10 }")
def set_drift(gs_kt, vf, vr):
    ex("local h = AC.psi * math.pi / 180; AC.vx = %g * math.cos(h) - %g * math.sin(h); AC.vz = %g * math.sin(h) + %g * math.cos(h)" % (vf, vr, vf, vr))
def replay(init, vf, vr, dt, lag, tau, keep=False, sec=20):
    if keep:   # same HoverHold (c_last from the engage before), a new helicopter state
        ex("AC = newAC({ %s, argLag = %d, argTau = %g }); DT = %g; LOG = {}; TEXTS = {}" % (init, lag, tau, dt))
    else:
        ex("H = fresh({ %s, argLag = %d, argTau = %g }); DT = %g" % (init, lag, tau, dt))
    set_drift(0, vf, vr)
    pil = {c: ev("AC.trim[%d]" % c) for c in (2013, 2014, 2015, 2087)}
    ex("BANK0, PITCH0 = AC.ph, AC.th; WR = {}; H.command('toggle'); WR[1] = { 0, AC.sent[2013], AC.sent[2014] }")
    ex("T0 = AC.t; MB = 0; S = run(H, %g, function() WR[#WR + 1] = { AC.t - T0, AC.sent[2013], AC.sent[2014] }; MB = math.max(MB, math.abs(AC.ph - BANK0), math.abs(AC.th - PITCH0)) end)" % sec)
    rows = [(ev("WR[%d][1]" % i), ev("WR[%d][2]" % i), ev("WR[%d][3]" % i)) for i in range(1, ev("#WR") + 1)]
    probe = [r for r in rows if r[0] <= 0.6]
    r = {"first": max(abs(rows[0][1] - pil[2013]), abs(rows[0][2] - pil[2014])),
         "ok_at": next((t for t, p, q in rows if abs(p - pil[2013]) <= 0.005 and abs(q - pil[2014]) <= 0.005), None),
         "worst": max(max(abs(p - pil[2013]), abs(q - pil[2014])) for t, p, q in probe),
         "base": max(abs(ev("H.hold().base.%s" % n) - pil[c]) for n, c in (("pitch", 2013), ("roll", 2014), ("yaw", 2015), ("coll", 2087)))
                 if ev("H.hold().base and H.hold().base.coll") else 9,
         "att": ev("MB"), "pos": ev("S.maxPos"), "eng": engaged(), "log": ev("allLog()")}
    return r
cases = [(1 / 30, 1, 0, "30 fps, arg 1 frame late"), (1 / 30, 2, 0, "30 fps, arg 2 frames late"), (1 / 30, 1, 0.03, "30 fps, arg 1 frame + 30 ms move"),
         (1 / 20, 1, 0, "20 fps, arg 1 frame late"), (1 / 60, 3, 0, "60 fps, arg 3 frames late"), (1 / 30, 3, 0, "30 fps, arg 3 frames late")]
for dt, lag, tau, nm in cases:
    r = replay(TONI1, 0.37, 1.03, dt, lag, tau)
    lim_ok = 0.1 + 1e-6
    check("engage 1, %s: first command off by %.3f (<= |c_trim| 0.114), on the pilot's position at %.0f ms (<= %.0f), base within %.4f of the pilot's, "
          "no mirror; attitude within %.1f deg, %.2f m off, holding"
          % (nm, r["first"], (r["ok_at"] or 9) * 1000, lim_ok * 1000, r["base"], r["att"], r["pos"]),
          r["first"] <= 0.114 + 1e-6 and r["ok_at"] is not None and r["ok_at"] <= lim_ok and r["worst"] <= 0.114 + 1e-6 and r["base"] < 0.005
          and "mirror" not in r["log"] and r["eng"] and r["att"] < 6 and r["pos"] < 3)
r1 = replay(TONI1, 0.37, 1.03, 1 / 30, 1, 0)
ex("H.command('toggle')")
cl = ev("H.cLast().hover.roll")
r = replay(TONI2, 0.6, 1.3, 1 / 30, 1, 0, keep=True)
check("engage 2 after a good engage 1: c_last %+.3f used - first command off by %.3f (<= |c - c_last| 0.034), base within %.4f, holding (%.1f deg, %.2f m)"
      % (cl, r["first"], r["base"], r["att"], r["pos"]),
      abs(cl + 0.093) < 0.003 and r["first"] <= 0.034 + 1e-6 and r["base"] < 0.005 and r["eng"] and r["att"] < 6 and "mirror" not in r["log"])
# engage 1 fails (the roll doesn't answer, like a server blocking it): nothing is kept for engage 2
ex("H = fresh({ %s, ignore = { [2014] = true } }); DT = 1 / 30; H.command('toggle'); S = run(H, 1)" % TONI1)
fail1 = not engaged() and "doesn't answer" in ev("lastText()")
kept = ev("H.cLast().hover.roll")
r = replay(TONI2, 0.6, 1.3, 1 / 30, 1, 0, keep=True)
check("engage 2 after a FAILED engage 1: nothing kept (c_last %s), first command off by %.3f (<= |c_trim| 0.10), base within %.4f, holding"
      % (kept, r["first"], r["base"]),
      fail1 and kept is None and r["first"] <= 0.10 + 1e-6 and r["base"] < 0.005 and r["eng"] and "mirror" not in r["log"])
# v1.31's failure, forced: if anything ever left a bogus +0.25 roll base, the new exits hand back early
ex("H = fresh({ %s }); DT = 1 / 30; H.command('toggle'); S = run(H, 0.5)" % TONI1)
set_drift(0, 0.37, 1.03)
ex("H.hold().base.roll = H.hold().base.roll + 0.245; BANK0 = AC.ph; MB, PE = 0, 0; S = run(H, 10, function() if H.engaged then MB = math.max(MB, math.abs(AC.ph - BANK0)); PE = math.sqrt((AC.x - 100) ^ 2 + (AC.z + 50) ^ 2) end end)")
check("a bogus +0.245 roll base (v1.31's) forced in: hands back early - %r - with the bank %.1f deg off (Toni's v1.31: 22 deg), %.1f m off when it hands back (v1.31: 30 m)"
      % (ev("lastText()")[:70], ev("MB"), ev("PE")),
      not engaged() and "diverging" in ev("lastText()") and ev("MB") < 10)

# --- 7d. the v1.32 early-divergence and saturation exits ----------------------------------
print("== early-divergence and saturation exits")
ex("H = fresh(); H.command('toggle'); S = run(H, 1); AC.p = 20; S = run(H, 0.5)")
check("in the first 3 s a 20 deg/s roll: hands back %r" % ev("lastText()")[:70], not engaged() and "diverging - it rolls at" in ev("lastText()"))
ex("H = fresh(); H.command('toggle'); S = run(H, 1); AC.q = -24; S = run(H, 0.5)")
check("in the first 3 s a 24 deg/s pitch: hands back %r" % ev("lastText()")[:70], not engaged() and "diverging - it pitches at" in ev("lastText()"))
ex("H = fresh(); H.command('toggle'); S = run(H, 1); AC.ph = AC.ph + 9; S = run(H, 0.2)")
check("in the first 3 s the bank 9 deg off the engage attitude: hands back %r" % ev("lastText()")[:70], not engaged() and "the bank moved 9 deg" in ev("lastText()"))
ex("H = fresh(); H.command('toggle'); S = run(H, 5); AC.p = 12; S = run(H, 5)")
check("after 3 s a 12 deg/s roll kick is the hold's job: still holding", engaged())
ex("""H = fresh(); H.command('toggle'); S = run(H, 5); TR0 = AC.trim[2014]; T5 = AC.t; MB, PE = 0, 0
      S = run(H, 20, function() AC.trim[2014] = TR0 - math.min(0.42, 0.03 * (AC.t - T5))
        if H.engaged then MB = math.max(MB, math.abs(AC.ph - AC.ph0)); PE = math.sqrt((AC.x - 100) ^ 2 + (AC.z + 50) ^ 2) end end)""")
check("v1.45 the roll trim drifts past the 0.35 authority (0.03 a second to 0.42): hands back %r, %.1f m off, bank within %.1f deg"
      % (ev("lastText()")[:90], ev("PE"), ev("MB")),
      not engaged() and "cyclic (roll) is at my control limit" in ev("lastText()") and ev("PE") < 15 and ev("MB") < 10
      and "roll at the authority limit" in ev("allLog()"))
ex("H = fresh(); H.command('toggle'); S = run(H, 5); AC.trim[2014] = AC.trim[2014] - 0.5; MB = 0; S = run(H, 5, function() if H.engaged then MB = math.max(MB, math.abs(AC.ph)) end end)")
check("v1.45 a sudden 0.5 roll trim jump (more than the 0.35 authority): hands back (%r, bank %.1f while holding)" % (ev("lastText()")[:70], ev("MB")),
      not engaged() and ("beyond my limits" in ev("lastText()") or "diverging" in ev("lastText()") or "control limit" in ev("lastText()")) and ev("MB") < 35)
check("exit defaults: bank 30, pitch 25 (v1.45), position 15 m; early 3 s / 8 deg / 15 deg/s; saturation 1 s",
      (ev("H.DEFAULTS.crewHoverExitBankDeg"), ev("H.DEFAULTS.crewHoverExitPitchDeg"), ev("H.DEFAULTS.crewHoverExitPosM"),
       ev("H.DEFAULTS.crewHoverEarlyS"), ev("H.DEFAULTS.crewHoverEarlyDeg"), ev("H.DEFAULTS.crewHoverEarlyRateDeg"), ev("H.DEFAULTS.crewHoverSatS")) == (30, 25, 15, 3, 8, 15, 1))

# --- 7b. a more / less sensitive helicopter than the stand-in's tuning ---
print("== sensitivity")
for sens in (0.3, 1.0, 3.0):
    ex("H = fresh({ sens = %g }); H.command('toggle'); S = run(H, 20)" % sens)
    ex("S = run(H, 40, function(t) if t < 3 then AC.gust.f = 0.6; AC.gust.r = -0.3 else AC.gust.f = 0; AC.gust.r = 0 end end)")
    gm = ev("S.maxBank")
    ex("H.command('up'); H.command('up'); H.command('right'); S = run(H, 40)")
    p1 = ev("S.pos")
    ex("S = run(H, 20)")
    lim = 3.0 if sens < 0.5 else 0.5
    check("controls x%g as sensitive: returns from the gust (bank <= %.1f), climbs, turns, steady (pos %.2f / %.2f m, h %.1f ft, hdg %.1f, %s)"
          % (sens, gm, p1, ev("S.maxPos"), ev("S.h") / FT, ev("AC.psi"), "flipped / oscillating" if ("looks reversed" in ev("allLog()") or "oscillat" in ev("allLog()")) else "no flip"),
          engaged() and ev("S.maxPos") < lim and abs(ev("S.h") / FT - 40) < 1 and abs(ev("AC.psi") - 100) < 1 and gm < 8
          and "looks reversed" not in ev("allLog()") and "oscillat" not in ev("allLog()"))

# --- 8. wrong signs --------------------------------------------------------
print("== reversed axes")
for c, nm, wrong in [(2013, "pitch", -1), (2014, "roll", -1), (2087, "coll", 1), (2015, "yaw", -1)]:
    ex("H = fresh({ sign = { [%d] = %d } }); H.command('toggle'); S = run(H, 3)" % (c, wrong))
    ex("AC.gust.f = 2; AC.gust.r = 2; AC.vy = -0.8; AC.r = 5; S = run(H, 2); AC.gust.f = 0; AC.gust.r = 0; S = run(H, 70)")
    lg = ev("allLog()")
    # v1.32: with the 15 m / 20 deg exits a reversed cyclic after a hard push may hand back before it settles - safe either way
    held = engaged() and ev("S.pos") < 1.0 and abs(ev("S.h") / FT - 20) < 1.5 and abs(ev("AC.psi") - 90) < 2
    back = not engaged() and "you have control" in ev("lastText()").lower() and nm in ("pitch", "roll")
    check("%s reversed after a hard push: flipped once and %s" % (nm, "holds (pos %.2f m, h %.1f ft, hdg %.1f)" % (ev("S.pos"), ev("S.h") / FT, ev("AC.psi"))
          if held else "hands back: %r" % ev("lastText()")[:70]),
          (nm + " looks reversed") in lg and (held or back))
ex("H = fresh(); CONFIG.crewHoverPitchSign = -1; H.command('toggle'); S = run(H, 3)")
ex("AC.gust.f = 1; S = run(H, 2); AC.gust.f = 0; S = run(H, 70)")
check("a wrong config sign is found and flipped; with the v1.32 15 deg pitch exit it then holds or hands back (%s)"
      % ("holds %.2f m" % ev("S.pos") if engaged() else ev("lastText()")[:60]),
      "pitch looks reversed" in ev("allLog()") and ((engaged() and ev("S.pos") < 1.0) or "you have control" in ev("lastText()")))

# --- v1.45 Toni's v1.44 log (20 Dec): small swings and a slow saturation no longer hand back ----------
import os as _os
OSC_SRC = open(_os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../mod/Mods/Services/DCSCrew/Aircraft/SA342/Hover/HoverHold.lua")).read()
check("v1.45 oscillation guard: OSC_MIN 4, OSC_GROW 1.35, hand back at 25 deg (Toni's 0.5 / -0.7 / 2.5 and 3.0 / -4.1 / 4.9 no longer count)",
      "local OSC_MIN, OSC_GROW, OSC_DEAD, OSC_HANDBACK = 4, 1.35, 0.5, 25" in OSC_SRC)
check("v1.45 saturation exit needs 2 deg / 3 m of growth (Toni's 0.6 -> 1.1 deg no longer hands back)",
      ev("H.DEFAULTS.crewHoverSatGrowDeg") == 2 and ev("H.DEFAULTS.crewHoverSatGrowM") == 3)

# --- 8b. oscillation guard -------------------------------------------------
print("== oscillation guard")
ex("H = fresh({ sens = 5 }); H.command('toggle'); S = run(H, 60)")
lg = ev("allLog()")
check("roll far too sensitive (x5): the guard halves the roll gains (logged), bank max %.1f, then holds (%.2f m)" % (ev("S.maxBank"), ev("S.pos")),
      "roll oscillating (bank error peaks" in lg and "roll gains halved" in lg and engaged() and ev("S.maxBank") < 20 and ev("S.pos") < 1)
ex("H = fresh(); for k, v in pairs(V130) do CONFIG[k] = v end; AC.gust.r = 0.3; H.command('toggle'); S = run(H, 30)")
check("Toni's case (v1.30 gains) with the guard: hands back early (v1.45: the early-divergence exit gets there first): %r (bank max %.1f while holding, < 30)"
      % (ev("lastText()")[:60], ev("S.maxBankEng or 0")),
      not engaged() and ("the roll is oscillating" in ev("lastText()") or "diverging" in ev("lastText()")) and ev("S.maxBankEng or 0") < 30
      and "you have control" in ev("lastText()").lower())

# --- 8c. the raw log: 4 a second for 20 s, with the rates and the P / D / I terms --------
print("== raw log")
ex("H = fresh(); H.command('toggle'); S = run(H, 40)")
raws = [l for l in ev("LOG").values() if l.startswith("HoverHold: raw ")]
first = [l for l in raws if float(l.split()[2]) < 20]
later = [l for l in raws if float(l.split()[2]) >= 20]
check("raw lines: %d in the first 20 s (4 Hz), %d in the next 20 s (every 5 s)" % (len(first), len(later)), 78 <= len(first) <= 82 and 3 <= len(later) <= 5)
check("raw line has pitch rate q, bank rate p and P/D/I per axis: %s" % first[5][:160],
      " q " in first[5] and " p " in first[5] and "P/D/I p " in first[5] and " r " in first[5] and " c " in first[5] and "gain p 1.00 r 1.00" in first[5])

# --- 9. pause --------------------------------------------------------------
print("== pause")
ex("H = fresh(); H.command('toggle'); S = run(H, 5)")
ex("for i = 1, 50 do H.frame() end")   # model time stopped
check("paused: still engaged, commands repeated", engaged())
ex("AC.t = AC.t + 5; S = run(H, 10)")
check("after a 5 s gap: filters restarted, holds (%.2f m)" % ev("S.pos"), engaged() and "frame gap" in ev("allLog()") and ev("S.pos") < 0.5)

# --- 10. the profile moves saved v1.30 gates (3 kt / 100 fpm) to 6 / 200 once -------------
print("== config")
ex("PROF = dofile(PROFPATH)")
for saved, want in [("{ crewHoverMaxGsKt = 3, crewHoverMaxVsFpm = 100 }", (6, 200, None, None)),
                    ("{ crewHoverMaxGsKt = 4, crewHoverMaxVsFpm = 150 }", (4, 150, None, None)),
                    ("{ crewHoverMaxGsKt = 3, crewHoverMaxVsFpm = 100, hoverRev = 1 }", (3, 100, None, None)),
                    ("{ crewHoverMaxAglFt = 150, crewHoverMaxTargetFt = 200, hoverRev = 1 }", (None, None, 700, 700)),
                    ("{ crewHoverMaxAglFt = 300, crewHoverMaxTargetFt = 400 }", (None, None, 300, 400)),
                    ("{ crewHoverMaxAglFt = 150, crewHoverMaxTargetFt = 200, hoverRev = 2 }", (None, None, 150, 200))]:
    ex("OWN = %s; CH = PROF.fixConfig(OWN, OWN)" % saved)
    got = (ev("OWN.crewHoverMaxGsKt"), ev("OWN.crewHoverMaxVsFpm"), ev("OWN.crewHoverMaxAglFt"), ev("OWN.crewHoverMaxTargetFt"))
    check("saved %s -> %s (%s)" % (saved, got, "changed" if ev("CH") else "unchanged"), got == want and ev("OWN.hoverRev") == 2)
check("v1.35 profile defaults: hover height limits 700 / 700 ft",
      ev("PROF.configDefaults.crewHoverMaxAglFt") == 700 and ev("PROF.configDefaults.crewHoverMaxTargetFt") == 700)
check("profile defaults: 6 kt / 200 fpm", ev("PROF.configDefaults.crewHoverMaxGsKt") == 6 and ev("PROF.configDefaults.crewHoverMaxVsFpm") == 200)

# --- 11. v1.32 brake: FMAG the default, the trimmer opt-in (untested in DCS) -----------------------
print("== magnetic brake (FMAG) and trimmer")
def T(): return ev("allText()")
def V(): return ev("allVoice()")
def K(): return ev("allClicks()")
ex("H = fresh({ fmag = 1 }); H.command('toggle'); S = run(H, 3)")
check("default method fmag: %s" % ev("H.DEFAULTS.crewHoverBrakeMethod"), ev("H.DEFAULTS.crewHoverBrakeMethod") == "fmag")
check("FMAG on at engage: switched OFF (clicks %s), 'I have control, turning off the magnetic brake', clips %s" % (K(), V()),
      engaged() and K() == "7:3007=0" and ev("AC.fmag") == 0 and "I have control, turning off the magnetic brake" in T()
      and "cp_i_have_control.ogg+cp_magbrake_off.ogg" in V())
ex("TEXTS, VOICE = {}, {}; H.command('toggle'); S = run(H, 2)")
check("handback: FMAG back ON (clicks %s), 'you have control, magnetic brake is back on', clips %s" % (K(), V()),
      not engaged() and K() == "7:3007=0,7:3007=1" and ev("AC.fmag") == 1 and "you have control, magnetic brake is back on" in T()
      and V() == "cp_you_have_control.ogg+cp_magbrake_on.ogg")
check("1 s after the handback the stick args are logged", "after the handback (fmag), 1 s:" in ev("allLog()"))
ex("H = fresh({ fmag = 0 }); H.command('toggle'); S = run(H, 3); H.command('toggle')")
check("FMAG already off: no clicks (%r), 'the magnetic brake is already off' / 'stays off, as you had it'" % K(),
      K() == "" and "the magnetic brake is already off" in T() and "the magnetic brake stays off, as you had it" in T() and ev("AC.fmag") == 0)
ex("H = fresh({ fmag = 1 }); H.command('toggle'); S = run(H, 3); H.disengage('the pilot left the Gazelle', true)")
check("left the aircraft: no click back (%s)" % K(), not engaged() and K() == "7:3007=0" and "cockpit isn't the Gazelle's" in ev("allLog()"))
ex("H = fresh({ fmag = 1, noDevice = true }); H.command('toggle'); S = run(H, 3); H.command('toggle')")
check("no cockpit device: FMAG left on, plain calls, still holds then hands back (clicks %r)" % K(),
      K() == "" and ev("AC.fmag") == 1 and "can't be switched" in ev("allLog()") and "Copilot: I have control - holding" in T())
# a decline after the brake went off: it goes back on and the text says so
ex("H = fresh({ fmag = 1, ignore = { [2015] = true } }); H.command('toggle'); S = run(H, 6)")
check("probe decline after FMAG off: back on, text ends 'Magnetic brake is back on.' (%r)" % ev("lastText()")[-60:],
      not engaged() and ev("AC.fmag") == 1 and ev("lastText()").endswith("Magnetic brake is back on."))
check("probe decline after FMAG off voices cp_you_have_control + cp_magbrake_on (%r)" % V(),
      "cp_you_have_control.ogg+cp_magbrake_on.ogg" in V())
# opt-in trimmer
ex("H = fresh({ fmag = 1 }); CONFIG.crewHoverBrakeMethod = 'trimmer'; H.command('toggle'); S = run(H, 3)")
check("trimmer opt-in: pressed and held (3007 = 1 on device 8), FMAG untouched (%s)" % K(),
      engaged() and K() == "8:3007=1" and ev("AC.fmag") == 1 and ev("H.brake().method") == "trimmer")
ex("H.command('toggle'); S = run(H, 2)")
check("trimmer opt-in: released at handback (3008 = 0) (%s)" % K(), not engaged() and K() == "8:3007=1,8:3008=0" and ev("AC.trimBtn") == 0)
ex("H = fresh({ fmag = 1, trimBlocks = true }); CONFIG.crewHoverBrakeMethod = 'trimmer'; H.command('toggle'); S = run(H, 8)")
check("the cyclic ignores us with the trimmer held: probe fails, trimmer let go, FMAG off, probed again, holding (%s)" % K(),
      engaged() and K().startswith("8:3007=1,8:3008=0,7:3007=0") and ev("H.brake().method") == "fmag"
      and "the probe failed with the trimmer held" in ev("allLog()"))
ex("H.command('toggle'); CLICKS = {}; H.command('toggle'); S = run(H, 3)")
check("next engage this flight goes straight to FMAG (%s)" % K(), engaged() and K() == "7:3007=0")
ex("H.command('toggle'); H.missionStart(); CLICKS = {}; AC.trimBlocks = false; H.command('toggle'); S = run(H, 3)")
check("a new mission tries the trimmer again (%s)" % K(), engaged() and K() == "8:3007=1")
# the response check: the cyclic stops answering after the probe
ex("""H = fresh({ fmag = 1 }); CONFIG.crewHoverBrakeMethod = 'trimmer'; H.command('toggle')
MODEL.Kph = 0; MODEL.Lv = 0   -- nothing in the stand-in rights it: only the cyclic could
S = run(H, 5, function(t) if H.hold() and H.hold().phase == 'hold' and t - H.hold().hold0 > 1 and not KICK then KICK = true; AC.trimBlocks = true; AC.p = 10 end end)
KICK = nil; MODEL.Kph = MODEL0.Kph; MODEL.Lv = MODEL0.Lv""")
check("trimmer response check: no answer with the trimmer held -> hands back, trimmer released (%s): %r" % (K(), ev("lastText()")[:80]),
      not engaged() and "isn't answering with the trimmer held" in ev("lastText()") and K().endswith("8:3008=0"))
ex("CLICKS = {}; AC = newAC({ fmag = 1 }); H.command('toggle'); S = run(H, 3)")
check("after the response check: fmag for the rest of the flight (%s)" % K(), engaged() and K() == "7:3007=0")

# --- 12. v1.32 Control - Level Flt (the OH-6A AltHold port) ---------------------------------------
print("== Level Flt")
ex("H = cruiseAC(35); H.command('level')")
check("declines below 40 kt: %r, clip %s" % (ev("lastText()"), V()), not engaged() and "too slow" in ev("lastText()") and V() == "cp_too_slow.ogg"
      and "declined (Level Flt)" in ev("allLog()"))
ex("H = cruiseAC(60, { ph = 35, ph0 = 35 }); H.command('level')")
check("declines past 30 deg bank: %r, clip %s" % (ev("lastText()"), V()), not engaged() and "level it out a bit first" in ev("lastText()") and V() == "cp_level_first.ogg")
ex("H = cruiseAC(60, { th = 22, th0 = 22 }); H.command('level')")
check("declines past 20 deg pitch", not engaged() and "level it out a bit first" in ev("lastText()"))
ex("H = fresh(); H.command('level')")
check("declines in a hover (too slow): %r" % ev("lastText()"), not engaged() and "too slow" in ev("lastText()"))
ex("H = cruiseAC(60, { y = 250.5 }); H.command('level')")
check("declines on the ground", not engaged() and "on the ground" in ev("lastText()"))
ex("H = cruiseAC(60, { fmag = 1 }); H.command('level'); S = run(H, 3); A0 = H.hold().alt0; C0 = AC.sent[2087]")
check("engages at 60 kt: %r" % ev("lastText()")[:110], engaged() and ev("H.hold().mode") == "level" and "turning off the magnetic brake - holding 1,480 ft, wings level, collective frozen" in T())
check("status: %r" % ev("H.status"), ev("H.status") == "Level Flt, holding 1,480 ft, wings level")
ex("""MAXE, CMAX = 0, 0
S = run(H, 60, function(t) MAXE = math.max(MAXE, math.abs(AC.y - A0)); CMAX = math.max(CMAX, math.abs(AC.sent[2087] - C0)) end)""")
check("60 s: altitude within %.2f m, collective frozen (moved %.4f), wings level %.2f deg" % (ev("MAXE"), ev("CMAX"), ev("AC.ph")),
      engaged() and ev("MAXE") < 1.5 and ev("CMAX") < 1e-9 and abs(ev("AC.ph")) < 1)
ex("""AC.vy = 3; MAXE = 0; S = run(H, 40, function(t) MAXE = math.max(MAXE, math.abs(AC.y - A0)) end)""")
check("a 3 m/s updraft: off by %.1f m, back within %.2f m in 40 s" % (ev("MAXE"), ev("AC.y - A0")), engaged() and ev("MAXE") < 8 and abs(ev("AC.y - A0")) < 1.5)
ex("H.command('up')")
check("Move Up in Level Flt: 'for the hover hold'", "are for the hover hold" in ev("lastText()") and engaged())
ex("TEXTS, VOICE = {}, {}; H.command('toggle'); S = run(H, 1)")
check("'Hover Control' hands back the Level Flt (and doesn't start a hover), FMAG back on", not engaged() and ev("AC.fmag") == 1 and "magnetic brake is back on" in T())
ex("H = fresh(); H.command('toggle'); S = run(H, 3); H.command('level')")
check("'Control - Level Flt' hands back the hover", not engaged() and "you have control" in ev("lastText()").lower())
for sens in (0.5, 1, 2):
    for b in (10, 20, 29):   # v1.33: not 30.0 - the exit limit itself; the probe's 0.02 step (right, in the Toni-like cruise stand-in) tips it to 30.0x
        ex("H = cruiseAC(60, { ph = %d, sens = %g }); H.command('level'); A0 = AC.y; S = run(H, 25)" % (b, sens))
        check("wings level from %d deg bank (x%g): bank %.2f after 25 s, altitude off %.1f m" % (b, sens, ev("AC.ph"), ev("AC.y - A0")),
              engaged() and abs(ev("AC.ph")) < 1.5 and abs(ev("AC.y - A0")) < 6)
for sens in (0.5, 2):
    ex("H = cruiseAC(60, { sens = %g }); H.command('level'); S = run(H, 3); A0 = AC.y; AC.vy = 3; S = run(H, 45)" % sens)
    check("updraft at x%g sensitivity: back within %.2f m" % (sens, ev("AC.y - A0")), engaged() and abs(ev("AC.y - A0")) < 2)
def slip(damper):
    ex("H = cruiseAC(60); %s H.command('level'); S = run(H, 3); AC.r = 6; SB = 0; S = run(H, 15, function() SB = SB + math.abs(math.atan2(-AC.vx * math.sin(AC.psi * math.pi / 180) + AC.vz * math.cos(AC.psi * math.pi / 180), 30)) * DT end)"
       % ("" if damper else "CONFIG.crewLevelYawDamper = false;"))
    return ev("SB") * 57.3
on, off = slip(True), slip(False)
check("yaw damper (modest on this stand-in: 0.15 pedal authority): a 6 deg/s yaw kick, integrated sideslip %.1f deg.s with it vs %.1f without" % (on, off), on < 0.9 * off)
ex("MODEL.Mv = 0; H = cruiseAC(60); H.command('level'); S = run(H, 3); AC.gust.f = -1; S = run(H, 90); MODEL.Mv = MODEL0.Mv")
check("lets go below 30 kt: %r" % ev("lastText()")[:90], not engaged() and "below 30 kt" in ev("lastText()"))
ex("H = cruiseAC(60); H.command('level'); S = run(H, 3); AC.ph = 33; S = run(H, 0.1)")
check("lets go past 30 deg bank: %r" % ev("lastText()")[:90], not engaged() and "deg bank" in ev("lastText()"))
ex("H = cruiseAC(60); H.command('level'); S = run(H, 3); AC.sign[2014] = -1; AC.p = 4; S = run(H, 20)")
check("roll reversed under him: hands back, bank while holding stayed under 31 (%.1f): %r" % (ev("S.maxBankEng or 0"), ev("lastText()")[:70]), not engaged() and ev("S.maxBankEng or 0") < 31)
SNDD = os.path.join(MOD, "Aircraft", "SA342", "Sounds")
check("cp_too_slow.ogg in Aircraft/SA342/Sounds with vol80/60/40/20 copies, real Ogg",
      all(open(os.path.join(SNDD, d, "cp_too_slow.ogg"), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20")))
RD = open(os.path.join(SNDD, "README.txt")).read()
check("cp_magbrake_off / _on in Aircraft/SA342/Sounds with vol80/60/40/20 copies, real Ogg, listed in Sounds/README.txt",
      all(open(os.path.join(SNDD, d, n), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20")
          for n in ("cp_magbrake_off.ogg", "cp_magbrake_on.ogg")) and "cp_magbrake_off.ogg" in RD and "cp_magbrake_on.ogg" in RD)
check("Level Flt raw log", "Level Flt raw " in ev("allLog()") and "Level Flt holding: altitude" in ev("allLog()"))

# --- 13. v1.32 firmer position hold: Toni's 2.7 m/s engage drift ------------------------------------
print("== firmer position hold")
ex("""H = fresh({ vx = 2.7 }); H.command('toggle'); PEAK, T1 = 0, nil
S = run(H, 40, function(t) local d = math.sqrt((AC.x - 100) ^ 2 + (AC.z + 50) ^ 2); PEAK = math.max(PEAK, d)
  if t > 3 and d < 1 and not T1 then T1 = t end end)""")
check("2.7 m/s engage drift: peak %.1f m (Toni's DCS log 7.5), under 1 m at %.1f s (v1.31 gains ~10.5 s on this stand-in), holding"
      % (ev("PEAK"), ev("T1 or 99")), engaged() and ev("PEAK") < 6 and ev("T1 or 99") < 9.5)
ex("""H = fresh({ vx = 2.7 }); H.command('toggle'); S = run(H, 60, function() AC.gust.r = 0.4 end); AC.gust.r = 0""")
check("with a steady side load: standing error %.2f m (v1.31 gains 0.22)" % ev("S.pos"), engaged() and ev("S.pos") < 0.1)

# --- 14. v1.33: Toni's v1.32 cruise engages replayed (dcs.log l.1280-1403) ---------------------------
# 100-110 kt, FMAG ON at engages 1-3 (OFF already at 4). His joystick near centre; the magnetic brake's trim in the arg
# offset c (arg 74 = -command + c): engage 1 arg 0.383 / c +0.367, 2 0.375 / +0.367, 3 0.347 / +0.359, 4 0.318 / +0.334
# (the steady verify reads); arg 71 c -0.126 / -0.144 / -0.146 / -0.137. The hover's c_last (-0.083 / -0.098) was 0.45
# off on the pitch, the stick arg moved at most 0.15 per frame, so v1.32's "first read that moved" saw c +0.067 every
# time, the verify read "ran the wrong way", and the secant restore drove the pitch command to -1.000 (full forward).
print("== v1.33: Toni's v1.32 cruise engages replayed")
TONIC = [(1, 0.383, 0.367, -0.126, 1), (2, 0.375, 0.367, -0.144, 1), (3, 0.347, 0.359, -0.146, 1), (4, 0.318, 0.334, -0.137, 0)]
RCHOOK = ("RC, PC = {}, {}; ORIG_LS = ORIG_LS or Export.LoSetCommand; local ls = ORIG_LS; Export.LoSetCommand = function(c, v) "
          "local ph = H.hold() and H.hold().phase; if ph == 'restore' then RC[#RC + 1] = { c, v } elseif ph == 'probe' then PC[#PC + 1] = { c, v } end; ls(c, v) end")
def cruise(n, a0p, cp, cr, fm, extra=""):
    u0p, u0r = cp - a0p, 0.012
    ex("H = cruiseAC(105, { fmag = %d, argSlew = 0.15, argLag = 1, trim = { [2013] = %g, [2014] = %g }, c = { [2013] = %g, [2014] = %g }%s }); DT = 1 / 60"
       % (fm, -u0p if False else (a0p - cp) / -1, u0r, cp, cr, extra))
    ex("H.cLast().hover.pitch = -0.083; H.cLast().hover.roll = -0.098")   # the hover engage before (l.1093)
    ex(RCHOOK)
    return (a0p - cp) / -1, u0r
def sent(tab, c): return [ev("%s[%d][2]" % (tab, i)) for i in range(1, ev("#%s" % tab) + 1) if ev("%s[%d][1]" % (tab, i)) == c]
def unhook(): ex("Export.LoSetCommand = ORIG_LS")
# (v1.34: these replay his v1.32 spring-stick setup with the v1.33 default crewLevelProbeGuess "centered", set here)
for n, a0p, cp, cr, fm in TONIC:
    u0p, u0r = cruise(n, a0p, cp, cr, fm)
    ex("CONFIG.crewLevelProbeGuess = 'centered'; H.command('level'); S = run(H, 3)")
    unhook()
    ps = sent("PC", 2013)
    check("cruise engage %d (arg 74 %.3f, c %+.3f, FMAG %s): probe ok, pitch base %.4f (pilot %.3f), every probe pitch command within 0.05 of his (worst %.3f), never full forward"
          % (n, a0p, cp, "ON" if fm else "off", ev("H.hold().base.pitch or 9"), u0p, max(abs(v - u0p) for v in ps)),
          engaged() and abs(ev("H.hold().base.pitch") - u0p) < 0.005 and max(abs(v - u0p) for v in ps) <= 0.05 + 1e-9
          and min(ps) > -0.9 and ev("#RC") == 0 and "runs the wrong way" not in ev("allLog()"))
    if fm:
        check("cruise engage %d: Level Flt waited for a steady cyclic after FMAG off (logged), then probed" % n,
              "Level Flt - arg 74 / 71 steady for" in ev("allLog()"))
# the v1.32 situation itself: the hover's c_last used for the first command (crewLevelProbeGuess = "last")
for n, a0p, cp, cr, fm in TONIC:
    u0p, u0r = cruise(n, a0p, cp, cr, fm)
    ex("H.cLast().level.pitch = -0.083; H.cLast().level.roll = -0.098; CONFIG.crewLevelProbeGuess = 'last'; H.command('level'); S = run(H, 3)")
    unhook()
    ps = sent("PC", 2013)
    check("cruise engage %d with v1.32's first command (0.45 off): the 0.15-per-frame arg is waited for (c %+.3f found, not +0.067), probe ok, base %.4f (pilot %.3f), no restore"
          % (n, cp, ev("H.hold().base.pitch or 9"), u0p),
          engaged() and abs(ev("H.hold().base.pitch") - u0p) < 0.005 and ("probe pitch: offset c %+.3f" % cp) in ev("allLog()")
          and ev("#RC") == 0 and min(ps) >= ps[0] - 1e-9)
    tr = [l for l in ev("LOG").values() if "HoverHold: trace +" in l]
    check("... the stand-in shows Toni's first moved read: arg 74 %.3f (= his %.3f + 0.150, as in his log) in the trace" % (a0p + 0.15, a0p),
          any(("arg 74 %.3f" % (a0p + 0.15)) in l for l in tr))
# SAFETY (root's fix 1): force a decline in each replayed engage - no restore command may differ from the first
# estimate by more than 0.05, and none goes towards full forward
for n, a0p, cp, cr, fm in TONIC:
    u0p, u0r = cruise(n, a0p, cp, cr, fm, ", ignore = { [2015] = true }")
    ex("CONFIG.crewLevelProbeGuess = 'centered'; H.command('level'); S = run(H, 3)")
    unhook()
    rs = sent("RC", 2013)
    u1, anc = ev("H.hold().P.pitch.u1"), ev("H.hold().P.pitch.ranchor")
    check("cruise engage %d, forced decline (pedals don't answer): %d restore pitch commands, all within 0.05 of the first command %.3f and of the pilot's %.3f (worst %.3f), none past -0.5; arg 74 back on %.3f"
          % (n, len(rs), u1, u0p, max([abs(v - u1) for v in rs] + [0]), ev("argument(74)")),
          not engaged() and len(rs) > 0 and all(abs(v - u1) <= 0.05 + 1e-9 and abs(v - u0p) <= 0.05 + 1e-9 and v > -0.5 for v in rs)
          and abs(ev("argument(74)") - a0p) <= 0.01 and abs(anc - u0p) <= 0.005)
    # the v1.32 first command (hover c_last), forced decline: the anchor is the fixed-slope estimate from a SETTLED read
    u0p, u0r = cruise(n, a0p, cp, cr, fm, ", ignore = { [2015] = true }")
    ex("H.cLast().level.pitch = -0.083; CONFIG.crewLevelProbeGuess = 'last'; H.command('level'); S = run(H, 3)")
    unhook()
    rs = sent("RC", 2013)
    anc = ev("H.hold().P.pitch.ranchor")
    check("... with v1.32's first command %.3f (0.45 off): every restore pitch command within 0.05 of the estimate %.3f (pilot %.3f), none past -0.5, arg 74 back on the pilot's"
          % (ev("H.hold().P.pitch.u1"), anc, u0p),
          not engaged() and len(rs) > 0 and all(abs(v - anc) <= 0.05 + 1e-9 and v > -0.5 for v in rs) and abs(anc - u0p) <= 0.005
          and abs(ev("argument(74)") - a0p) <= 0.01)
# an arg that keeps running away from us (worse than Toni's): the axis is inconsistent - he leaves it on the first
# command, never chases, and tells the pilot to move the cyclic to take it back
u0p, u0r = cruise(1, 0.383, 0.367, -0.126, 1)
ex("CONFIG.crewLevelProbeGuess = 'centered'; H.command('level'); S = run(H, 3, function() local P = H.hold().P and H.hold().P.pitch; if P and #P.pts >= 1 and H.hold().phase == 'probe' then AC.k[2013] = 1 end end)")
unhook()
rs = sent("RC", 2013)
u1 = ev("H.hold().P.pitch.u1")
check("pitch arg turns against us mid-probe: declines, %d restore pitch commands all = the first command %.3f (no chasing; v1.32: -1.000), text 'move your cyclic to take it back' (%r)"
      % (len(rs), u1, ev("lastText()")[-90:]),
      not engaged() and len(rs) > 0 and all(abs(v - u1) <= 1e-9 for v in rs) and "move your cyclic to take it back" in ev("lastText()")
      and "NOT exactly back" in ev("allLog()"))
# the same bound in the hover: a decline puts the cyclic on the estimate, never more than 0.05 from it
ex("H = fresh({ argSlew = 0.15, ignore = { [2015] = true } }); DT = 1 / 60; H.cLast().hover.pitch = 0.4"); ex(RCHOOK)
ex("H.command('toggle'); S = run(H, 2)"); unhook()
rs = sent("RC", 2013)
anc = ev("H.hold().P.pitch.ranchor")
check("hover, forced decline with a 0.49-off first pitch command: restore within 0.05 of the estimate %.3f (pilot 0.120), arg 74 back"
      % anc, not engaged() and len(rs) > 0 and all(abs(v - anc) <= 0.05 + 1e-9 for v in rs) and abs(anc - 0.12) <= 0.005
      and abs(ev("argument(74)") + 0.21) <= 0.01)
# Control during the probe: the same estimate, never a secant
u0p, u0r = cruise(1, 0.383, 0.367, -0.126, 1)
ex("H.cLast().level.pitch = -0.083; CONFIG.crewLevelProbeGuess = 'last'; H.command('level'); S = run(H, 0.4)")
ex("H.command('level'); S = run(H, 0.5)"); unhook()
check("Control during the Level Flt probe: pitch command %.3f (pilot %.3f), never past -0.5" % (ev("AC.sent[2013]"), u0p),
      not engaged() and abs(ev("AC.sent[2013]") - u0p) <= 0.05 and min(sent("PC", 2013) + sent("RC", 2013) + [0]) > -0.5)
# the hover: no brake wait (Toni: "perfect"), probe timing as v1.32
ex("H = fresh({ fmag = 1 }); H.command('toggle'); S = run(H, 1)")
check("hover: no steady-cyclic wait after FMAG off, holding", engaged() and "steady for" not in ev("allLog()"))
# Level Flt: a cyclic that keeps moving after FMAG off - declines after 1.5 s, nothing sent, FMAG back on
ex("H = cruiseAC(105, { fmag = 1 }); NS = AC.nsent; H.command('level'); S = run(H, 2.5, function() if AC.fmag == 0 then AC.c[2013] = AC.c[2013] + 0.002 end end)")
check("Level Flt: the cyclic keeps moving after FMAG off: declines (%r), nothing sent, FMAG back on" % ev("lastText()")[:80],
      not engaged() and "keeps moving after the magnetic brake went off" in ev("lastText()") and ev("AC.nsent") == 0 and ev("AC.fmag") == 1)
# the trace: arg 74 / 71 and the commands every frame for the first 1 s of every engage
u0p, u0r = cruise(1, 0.383, 0.367, -0.126, 1)
ex("H.command('level'); S = run(H, 2)"); unhook()
tr = [l for l in ev("LOG").values() if "HoverHold: trace +" in l]
check("trace: %d frame lines in the first 1 s of the engage (60 fps), with the sent commands, arg 74 / 71 and FMAG (%r)" % (len(tr), tr[1][:120] if len(tr) > 1 else ""),
      58 <= len(tr) <= 63 and all("pitch sent" in l and "arg 74" in l and "arg 71" in l and "FMAG arg 65" in l for l in tr))
ex("H = fresh(); DT = 1 / 30; H.command('toggle'); S = run(H, 2)")
tr = [l for l in ev("LOG").values() if "HoverHold: trace +" in l]
check("trace in the hover too: %d lines at 30 fps" % len(tr), 29 <= len(tr) <= 33)

# --- 3b. v1.34 step calls (Toni: "make the voice call after the last click") ---------------------
print("== v1.34 step calls: one call after the last click")
def stepVoices(): return [v for v in ev("allVoice()").split(",") if v.startswith("cp_turning") or v.startswith("cp_moving")]
check("default crewHoverCallQuietS 1.2 s", ev("H.DEFAULTS.crewHoverCallQuietS") == 1.2)
ex("H = fresh(); H.command('toggle'); S = run(H, 3); VOICE, TEXTS = {}, {}")
ex("for i = 1, 5 do H.command('right'); run(H, 0.4) end")
check("5 Turn Right clicks 0.4 s apart: target 140 at once, no call yet", abs(ev("H.hold().hdgTarget") - 140) < 0.01 and stepVoices() == [] and "turning right" not in ev("allText()"))
ex("run(H, 0.7)")
check("still quiet 1.1 s after the last click: no call", stepVoices() == [])
ex("run(H, 0.2)")
check("1.3 s after the last click: one 'Turning right' and the text once", stepVoices() == ["cp_turning_right.ogg"] and ev("allText()").count("turning right to heading 140") == 1)
check("log sums the clicks", "step calls: heading 5 right, 0 left = +50 deg applied, target 140.0 - call cp_turning_right.ogg" in ev("allLog()"))
ex("run(H, 5)")
check("no repeat later", stepVoices() == ["cp_turning_right.ogg"])
ex("VOICE, TEXTS = {}, {}; H.command('right'); run(H, 1.0); H.command('left'); run(H, 1.0); H.command('left'); run(H, 1.0)")
check("right, left, left each within the quiet period: still no call (timer restarted)", stepVoices() == [])
ex("run(H, 0.3)")
check("then one 'Turning left' (net -10) to heading 130", stepVoices() == ["cp_turning_left.ogg"] and "turning left to heading 130" in ev("allText()"))
ex("VOICE, TEXTS = {}, {}; H.command('up'); run(H, 0.3); H.command('down'); run(H, 3)")
check("up then down (net zero): no call, no text", stepVoices() == [] and "moving" not in ev("allText()") and "height 1 up, 1 down" in ev("allLog()") and "net zero, no call" in ev("allLog()"))
ex("VOICE, TEXTS = {}, {}; H.command('up'); run(H, 0.6); H.command('right'); run(H, 0.7)")
check("axes separate: the height call goes 1.3 s after its click though a turn click came after it", stepVoices() == ["cp_moving_up.ogg"])
ex("run(H, 0.6)")
check("then the heading call", stepVoices() == ["cp_moving_up.ogg", "cp_turning_right.ogg"])
ex("run(H, 30); VOICE, TEXTS = {}, {}; H.command('down'); H.command('down'); run(H, 2)")
check("'Moving down' with the final target", stepVoices() == ["cp_moving_down.ogg"] and ev("allText()").count("moving down to") == 1)
ex("run(H, 30); VOICE, TEXTS = {}, {}; for i = 1, 6 do H.command('right') end; run(H, 0.5); H.command('toggle'); run(H, 3)")
check("handed back before the quiet period: no step call", not engaged() and stepVoices() == [] and "step calls dropped" in ev("allLog()"))

ex("H.command('toggle'); run(H, 3); VOICE, TEXTS = {}, {}; run(H, 3)")
check("re-engaged: the old clicks don't come back", stepVoices() == [])
ex("for i = 1, 4 do H.command('down') end; run(H, 0.2)")
check("at the lower limit: 'as low as I go' at once", "as low as I go" in ev("allText()"))
ex("run(H, 2)")
check("... and the call for what was applied (down)", stepVoices() == ["cp_moving_down.ogg"])
ex("run(H, 40); VOICE, TEXTS = {}, {}; H.command('down'); run(H, 2)")
check("a click fully at the limit: limit text only, no 'Moving down'", stepVoices() == [] and "as low as I go" in ev("allText()"))
# v1.34 (Toni, 15 Dec): the low-limit line voiced at once, every press, beside the text; 5 ft -> cp_low_limit_5ft.ogg
def lowVoices(): return [v for v in ev("allVoice()").split(",") if v.startswith("cp_low_limit")]
check("... the low-limit line voiced: cp_low_limit_5ft.ogg (limit 5 ft)", lowVoices() == ["cp_low_limit_5ft.ogg"])
ex("VOICE, TEXTS = {}, {}; H.command('down'); H.command('down'); run(H, 0.05)")
check("two quick presses at the limit: two low-limit calls at once (not debounced), two texts",
      lowVoices() == ["cp_low_limit_5ft.ogg", "cp_low_limit_5ft.ogg"] and ev("allText()").count("as low as I go") == 2)
ex("run(H, 2)")
check("... and no step call after the quiet period", stepVoices() == [])
ex("VOICE, TEXTS = {}, {}; CONFIG.units = 'metric'; H.command('down'); run(H, 0.05); CONFIG.units = nil")
check("metric (limit shown as '2 m'): the generic cp_low_limit.ogg", lowVoices() == ["cp_low_limit.ogg"] and "2 m is as low as I go" in ev("allText()"))
ex("VOICE, TEXTS = {}, {}; CONFIG.crewHoverMinTargetFt = 10; H.command('down'); H.command('down'); run(H, 0.05)")
check("a 10 ft limit: the generic clip", "cp_low_limit.ogg" in lowVoices() and "cp_low_limit_5ft.ogg" not in lowVoices())
ex("CONFIG.crewHoverMinTargetFt = nil; run(H, 2)")
ex("H = cruiseAC(100); H.command('level'); run(H, 3); VOICE = {}; H.command('right'); run(H, 2)")
check("Level Flt: step click refused, no call", engaged() and stepVoices() == [] and "for the hover hold" in ev("lastText()"))
# --- v1.44 Move Left / Move Right (Toni, 20 Dec): the hover point 10 ft sideways --------------------
print("== v1.44 Move Left / Move Right")
check("default crewHoverSideStepFt 10", ev("H.DEFAULTS.crewHoverSideStepFt") == 10)
ex("H = fresh(); H.command('toggle'); S = run(H, 20); P0 = { x = H.hold().px, z = H.hold().pz }; HD0 = H.hold().hdgTarget; VOICE, TEXTS = {}, {}")
ex("H.command('moveright'); run(H, 0.1); H.command('moveright'); run(H, 0.1); H.command('moveright'); run(H, 0.3)")
ex("DX, DZ = H.hold().px - P0.x, H.hold().pz - P0.z; HR = math.rad(HD0); SIDE = -DX * math.sin(HR) + DZ * math.cos(HR); FWD = DX * math.cos(HR) + DZ * math.sin(HR)")
check("3 x Move Right in a row: two accepted, the point 20 ft (%.2f m) right of the nose, none forward (%.2f m); heading target kept" % (ev("SIDE"), ev("FWD")),
      abs(ev("SIDE") - 20 * FT) < 0.01 and abs(ev("FWD")) < 0.01 and abs(ev("H.hold().hdgTarget") - ev("HD0")) < 0.01)
# v1.46 (Toni, 21-22 Dec): several presses in a row put the point out of limits and he handed back; 8 m allows two
check("v1.46 default crewHoverMoveMaxM 8", ev("H.DEFAULTS.crewHoverMoveMaxM") == 8)
check("v1.46 the third press before he has caught up: refused, 'Wait for me to get stabilized first', logged",
      ev("allText()").count("Wait for me to get stabilized first") == 1 and "move right refused: the hover point would be" in ev("allLog()"))
check("no call before the quiet period", stepVoices() == [])
ex("run(H, 1.0)")
check("one 'Moving right' after the last accepted click, text 'moving right 20 ft'", stepVoices() == ["cp_moving_right.ogg"]
      and ev("allText()").count("moving right 20 ft") == 1 and "step calls: sideways 2 right, 0 left" in ev("allLog()"))
ex("S = run(H, 40); VOICE, TEXTS = {}, {}; H.command('moveright'); run(H, 2)")
check("v1.46 settled on the new point: the next Move Right is accepted", stepVoices() == ["cp_moving_right.ogg"]
      and "Wait for me" not in ev("allText()"))
ex("for i = 1, 6 do H.command('moveright'); run(H, 0.1) end; run(H, 2)")
ex("PFAR = math.sqrt((AC.x - H.hold().px)^2 + (AC.z - H.hold().pz)^2)")
check("v1.46 six quick presses: the point never more than 8 m from the aircraft (%.2f m), still engaged" % ev("PFAR"),
      ev("PFAR") <= 8.0 and engaged())
ex("S = run(H, 40)")
ex("DX, DZ = AC.x - P0.x, AC.z - P0.z; SIDE = -DX * math.sin(HR) + DZ * math.cos(HR); PERR = math.sqrt((AC.x - H.hold().px)^2 + (AC.z - H.hold().pz)^2)")
check("the helicopter moves to it and holds (%.2f m right, %.2f m from the point), still engaged" % (ev("SIDE"), ev("PERR")),
      ev("SIDE") > 30 * FT - 0.5 and ev("PERR") < 0.5 and engaged())
ex("VOICE, TEXTS = {}, {}; H.command('moveleft'); run(H, 2)")
check("Move Left: 'Moving left', 10 ft", stepVoices() == ["cp_moving_left.ogg"] and "moving left 10 ft" in ev("allText()"))
ex("run(H, 40); VOICE, TEXTS = {}, {}; H.command('moveleft'); run(H, 0.3); H.command('moveright'); run(H, 2)")   # v1.46: settled first
check("left then right (net zero): no call", stepVoices() == [] and "net zero, no call" in ev("allLog()"))
ex("H.command('toggle'); run(H, 3); H = cruiseAC(100); H.command('level'); run(H, 3); VOICE = {}; H.command('moveleft'); run(H, 2)")
check("Level Flt: Move refused", stepVoices() == [] and "for the hover hold" in ev("lastText()"))
ex("H.command('level'); run(H, 3)")

import os as _os
SND = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "../../mod/Mods/Services/DCSCrew/Aircraft/SA342/Sounds")
_clips = ["cp_turning_left.ogg", "cp_turning_right.ogg", "cp_moving_up.ogg", "cp_moving_down.ogg", "cp_moving_left.ogg", "cp_moving_right.ogg", "cp_hands_off.ogg",
          "cp_low_limit_5ft.ogg", "cp_low_limit.ogg", "cp_stabilize_please.ogg"]
_have = [c for c in _clips if _os.path.exists(_os.path.join(SND, c))]
check("step call, hands-off, low-limit and stabilize clips in Sounds/ with vol80/60/40/20 copies", len(_have) == len(_clips) and all(_os.path.exists(_os.path.join(SND, v, c)) for c in _clips for v in ("vol80", "vol60", "vol40", "vol20")))



# --- v1.34 the pilot's hardware input overriding (Toni's v1.33 log l.2320-2410, engage 2 at 01:01:39) -----------
print("== v1.34 hands off: the pilot's hardware axis overriding")
HOVER133 = _os.path.join(__import__("tempfile").gettempdir(), "dcscrew_hh133_%d.lua" % _os.getpid())
check("defaults: crewHoverPedalBlockErrDeg 3", ev("H.DEFAULTS.crewHoverPedalBlockErrDeg") == 3)
check("defaults: crewHoverOverrideBlockS 10, crewHoverHandsOffRepeatS 8, pedal pattern 0.15 / 0.3 deg/s / 2 s, arg tol 0.05 for 0.5 s",
      ev("H.DEFAULTS.crewHoverOverrideBlockS") == 10 and ev("H.DEFAULTS.crewHoverHandsOffRepeatS") == 8 and ev("H.DEFAULTS.crewHoverPedalBlockOff") == 0.15
      and ev("H.DEFAULTS.crewHoverPedalBlockRate") == 0.3 and ev("H.DEFAULTS.crewHoverPedalDetectS") == 2
      and ev("H.DEFAULTS.crewHoverOverrideTol") == 0.05 and ev("H.DEFAULTS.crewHoverOverrideS") == 0.5)
# Toni's engage 2: 52 ft, heading 180, his pedals at 0.519 (arg 266 0.519), FMAG on; at +6.3 / +6.7 s Turn Right x2;
# his feet hold the pedals where they are (our LoSetCommand 2015 lost) - the log: yaw offset to +0.300, r 0.0, heading 180.3
TONIY = "fmag = 1, y = 250 + 15.8, psi = 180, th = 0.2, th0 = 0.2, ph = 1.5, ph0 = 1.5, trim = { [2015] = 0.519 }"
def toni_feet(extra="", path=None):
    if path: ex("HOVERPATH = '%s'" % path)
    ex("H = fresh({ %s%s }); DT = 1 / 60; H.command('toggle'); S = run(H, 6)" % (TONIY, extra))
    if path: ex("HOVERPATH = '%s'" % HOVER.replace("\\", "/"))
    ex("AC.ignore[2015] = true; VOICE, TEXTS = {}, {}; T0 = AC.t")
    ex("S = run(H, 0.3); H.command('right'); S = run(H, 0.4); H.command('right')")
def hands(): return ev("allText()").count("Hands off the controls please")
def handsV(): return ev("allVoice()").split(",").count("cp_hands_off.ogg")
# v1.33 on the same replay: the false flip and the handback, as in DCS (the v1.33 HoverHold from git, 3e50d80)
import subprocess as _sp, tempfile as _tf
_hh133 = HOVER133
_src = _sp.run(["git", "show", "3e50d80:mod/Mods/Services/DCSCrew/Aircraft/SA342/Hover/HoverHold.lua"], capture_output=True,
               cwd=_os.path.dirname(_os.path.abspath(__file__)))
HAVE133 = _src.returncode == 0
if HAVE133:
    open(_hh133, "wb").write(_src.stdout)
else:
    print("    (git or commit 3e50d80 not available: the v1.33 comparisons are skipped)")
if HAVE133: toni_feet(path=_hh133)
if HAVE133: ex("S = run(H, 20)")
if HAVE133: check("replay on v1.33: 'yaw looks reversed - sign flipped' then 'the pedals went the wrong way twice' (as in Toni's log)",
      "yaw looks reversed" in ev("allLog()") and "wrong way twice" in ev("lastText()") and not engaged())
# v1.34, arg 266 shows his pedals (the direct proof)
toni_feet()
ex("""MAXY, MINY, NB = 0, 1, 0; S = run(H, 9, function() local o = H.override(); if o and o.pb and o.pb.mode == 'blocked' then NB = NB + 1; local u = AC.sent[2015]; MAXY = math.max(MAXY, u); MINY = math.min(MINY, u) end end)""")
lg = ev("allLog()")
check("arg 266 off the command: 'pedals not answering (arg 266 off ...)' logged with arg and command, no sign flip",
      "pedals not answering (arg 266 off the command" in lg and "command sent" in lg and "looks reversed" not in lg and engaged())
check("the call once: 'Boss, I have control. Hands off the controls please.' text and cp_hands_off.ogg (%d / %d)" % (hands(), handsV()), hands() == 1 and handsV() == 1)
check("while blocked the yaw command is back on trim 0.519 (sent %.3f..%.3f in %d blocked frames; the quiet retries push again)" % (ev("MINY"), ev("MAXY"), ev("NB")),
      ev("NB") > 60 and abs(ev("MAXY") - 0.519) < 0.01 and abs(ev("MINY") - 0.519) < 0.01)
check("position and height still held (pos %.2f m, h %.1f ft)" % (ev("S.pos"), ev("S.h") / FT), ev("S.maxPos") < 1.0 and abs(ev("S.h") / FT - 52) < 1.5)
check("raw line has arg 266 / arg 104 and the pedal state", any("arg 266 0.5" in l and "arg 104" in l and "pedals blocked" in l for l in ev("LOG").values()))
ex("S = run(H, 3)")
check("still overridden ~10 s after the first detection: normal handback, 'the pedals are still overridden', brake back on (%r)" % ev("lastText()")[:110],
      not engaged() and "you have control, magnetic brake is back on - the pedals are still overridden" in ev("lastText()") and ev("AC.fmag") == 1
      and "pedals not answering for 1" in ev("allLog()") and hands() == 1)
t_back = [l for l in ev("LOG").values() if "pedals not answering for" in l]
# the arg shows our command (no proof): the behaviour pattern - pushing >= 0.15, r < 0.3 deg/s, the error not shrinking
toni_feet(", argSent = { [2015] = true }")
ex("S = run(H, 8)")
lg = ev("allLog()")
check("arg 266 shows our command: the behaviour pattern trips ('pushing ... not turning'), no flip, the call once",
      "pedals not answering (pushing" in lg and "looks reversed" not in lg and engaged() and hands() == 1)
ex("S = run(H, 6)")
check("... retries quietly, still blocked -> handback at ~10 s ('still overridden'), the call still once (%d)" % hands(),
      not engaged() and "the pedals are still overridden" in ev("lastText()") and "trying the heading hold again" in ev("allLog()") and hands() == 1)
# feet off again: heading hold resumes, nothing said
toni_feet()
ex("S = run(H, 4); AC.ignore[2015] = nil; S = run(H, 25)")
lg = ev("allLog()")
check("feet off (arg proof): the retry finds it turning the way we push - 'pedals answering again', heading hold back, turns to 200 (%.1f), nothing more said, still holding" % ev("AC.psi"),
      engaged() and "pedals answering again (turning" in lg and abs(ev("AC.psi") - 200) < 1.5 and hands() == 1
      and "you have control" not in ev("allText()").lower())
toni_feet(", argSent = { [2015] = true }")
ex("S = run(H, 5); AC.ignore[2015] = nil; S = run(H, 25)")
lg = ev("allLog()")
check("feet off (behaviour): the quiet retry finds it answering, turns to 200 (%.1f), nothing more said" % ev("AC.psi"),
      engaged() and "pedals answering again" in lg and abs(ev("AC.psi") - 200) < 1.5 and hands() == 1 and "looks reversed" not in lg)
# the genuine reversed pedals still flip (the heading turns the WRONG way)
ex("H = fresh({ sign = { [2015] = -1 } }); H.command('toggle'); S = run(H, 3); AC.r = 5; S = run(H, 40)")
check("a genuinely reversed yaw (turns the wrong way) still flips the sign, no hands-off call",
      "yaw looks reversed" in ev("allLog()") and hands() == 0 and "pedals not answering" not in ev("allLog()"))
# the cyclic: his hand on it (arg 71 off our command by 0.15); the helicopter trimmed for his stick, so it stays put
ex("H = fresh({ fmag = 1 }); H.command('toggle'); S = run(H, 4); VOICE, TEXTS = {}, {}")
ex("TR0 = AC.trim[2014]; AC.ignore[2014] = true; AC.u[2014] = AC.sent[2014] + 0.15; AC.trim[2014] = AC.u[2014]; S = run(H, 2)")
lg = ev("allLog()")
check("hand on the cyclic: 'cyclic (roll) not answering ... arg 71' logged, the call once, still holding, no flip",
      "cyclic (roll) not answering: arg 71" in lg and hands() == 1 and handsV() == 1 and engaged() and "looks reversed" not in lg)
check("... the roll command kept where it was while overridden (no wind-up), still overridden after 2 s",
      ev("H.override().ov.roll.on") == True and "cyclic answering again" not in lg)
ex("AC.ignore[2014] = nil; AC.trim[2014] = TR0; S = run(H, 3)")
check("hand off the cyclic after 2 s: 'cyclic answering again', nothing said, still holding",
      "cyclic answering again" in ev("allLog()") and hands() == 1 and engaged())
ex("AC.ignore[2015] = true; S = run(H, 0.2); H.command('right'); H.command('right'); S = run(H, 3)")
check("pedals overridden within 8 s of the cyclic call: logged, not said again within crewHoverHandsOffRepeatS 8 s",
      "hands off: the pedals are overridden - not said again" in ev("allLog()") and hands() == 1)
ex("AC.ignore[2015] = nil; S = run(H, 20); AC.ignore[2013] = true; AC.u[2013] = AC.sent[2013] - 0.15; AC.trim[2013] = AC.u[2013]; S = run(H, 2)")
check("a new event (pitch) after more than 8 s: the call again (%d)" % hands(), hands() == 2 and handsV() == 2 and engaged())
ex("S = run(H, 9)")
check("the cyclic still overridden ~10 s: handback 'the cyclic is still overridden' (%r)" % ev("lastText()")[:100],
      not engaged() and "the cyclic is still overridden" in ev("lastText()"))
# Level Flt: his hand on the (frozen) collective
ex("H = cruiseAC(100, { fmag = 1 }); H.command('level'); S = run(H, 5); VOICE, TEXTS = {}, {}")
ex("AC.ignore[2087] = true; AC.u[2087] = AC.sent[2087] + 0.12; AC.trim[2087] = AC.u[2087]; S = run(H, 2)")
check("Level Flt, hand on the collective: 'collective (coll) not answering: arg 104', the call, still holding",
      "collective (coll) not answering: arg 104" in ev("allLog()") and hands() == 1 and engaged())
ex("S = run(H, 9)")
check("Level Flt: the collective still overridden -> handback, FMAG back on (%r)" % ev("lastText()")[:100],
      not engaged() and "the collective is still overridden" in ev("lastText()") and ev("AC.fmag") == 1)
ex("H = cruiseAC(100); H.command('level'); S = run(H, 5); AC.ignore[2015] = true; AC.u[2015] = AC.sent[2015] + 0.1; AC.trim[2015] = AC.u[2015]; S = run(H, 2)")
check("Level Flt, feet on the pedals: arg 266 proof, the call, yaw damper back on trim",
      "pedals not answering (arg 266" in ev("allLog()") and hands() == 1 and engaged() and abs(ev("AC.sent[2015] - H.hold().base.yaw")) < 1e-6)
# false triggers: the probe's steps, arg lag / slew, saturation, normal manoeuvres
def no_ov(): lg = ev("allLog()"); return "not answering" not in lg and "hands off" not in lg and hands() == 0
ex("H = fresh({ %s, argLag = 3, argSlew = 0.15 }); DT = 1 / 60; H.command('toggle'); S = run(H, 3)" % TONI1)
ex("for i = 1, 5 do H.command('right') end; for i = 1, 3 do H.command('up') end; S = run(H, 30)")
ex("S = run(H, 20, function(t) if t < 3 then AC.gust.f = 0.6; AC.gust.r = -0.3 else AC.gust.f = 0; AC.gust.r = 0 end end)")
check("no false trigger: Toni's engage 1 trims, arg 3 frames late + 0.15 / frame slew, probe, turns, climb, gust", engaged() and no_ov())
ex("H = fresh({ argLag = 2 }); DT = 1 / 30; H.command('toggle'); S = run(H, 3); AC.trim[2015] = AC.trim[2015] + 0.2")
ex("for i = 1, 9 do H.command('left') end; S = run(H, 50)")
check("no false trigger: 90 deg turn against a 0.2 pedal trim shift (yaw offset near its limit, still turning) - heading %.1f" % ev("AC.psi"),
      engaged() and no_ov() and min(abs(ev("AC.psi")), abs(ev("AC.psi") - 360)) < 2)
for n, a0p, cp, cr, fm in TONIC:
    cruise(n, a0p, cp, cr, fm)
    ex("H.command('level'); S = run(H, 15)")
    check("no false trigger: Toni's cruise engage %d (argSlew 0.15, FMAG settle, probe) in Level Flt 15 s" % n, engaged() and no_ov())

# --- v1.34 Toni's 16 Dec log (v1.33; Special "no trim", springless stick: c = 0 in hover and cruise) ----------------
print("== v1.34 Toni's 16 Dec log: probe guess, arg lag, Level Flt authority / saturation / capture")
check("defaults: crewLevelProbeGuess 'last', crewLevelPitchAuthority 0.25, capture 200 / 50 fpm, 30 s",
      ev("H.DEFAULTS.crewLevelProbeGuess") == "last" and ev("H.DEFAULTS.crewLevelPitchAuthority") == 0.25
      and ev("H.DEFAULTS.crewLevelCaptureFpm") == 200 and ev("H.DEFAULTS.crewLevelCaptureDoneFpm") == 50 and ev("H.DEFAULTS.crewLevelCaptureMaxS") == 30)
# engage 1 (01:30:02): arg 74 0.301, arg 71 -0.054 (= his joystick, c 0), FMAG on, 103 kt, 825 fpm
TON1 = "fmag = 1, trim = { [2013] = -0.301, [2014] = -0.054 }, c = { [2013] = 0, [2014] = 0 }"
ex(RCHOOK)
ex("H = cruiseAC(103, { %s }); DT = 1 / 60; H.command('level'); S = run(H, 3)" % TON1)
ps = sent("PC", 2013); unhook()
check("engage 1 with the default 'last' (c 0): the first pitch command on his stick (%.3f, his -0.301), no jump to centre (worst %.3f), engaged"
      % (ps[0] if ps else 9, max(abs(v + 0.301) for v in ps) if ps else 9),
      engaged() and ps and abs(ps[0] + 0.301) < 0.005 and max(abs(v + 0.301) for v in ps) <= 0.05 and "guess +0.000 from nominal" in ev("allLog()"))
ex(RCHOOK)
ex("H = cruiseAC(103, { %s }); DT = 1 / 60; CONFIG.crewLevelProbeGuess = 'centered'; H.command('level'); S = run(H, 3)" % TON1)
ps = sent("PC", 2013); unhook()
check("... 'centered' (the v1.33 default) on the same stick: the first pitch command 0.000 - the 0.30 jump to centre of his log",
      ps and abs(ps[0]) < 0.005)
# the arg lag: his roll -0.054 still 0.000 three frames later -> v1.33 "doesn't answer". The stand-in: from the second
# probe command on, a new command shows only 3 frames after it was sent (his pitch arrived on the 4th frame)
LAGHOOK = "function() local P = H.hold().P; if H.hold().phase == 'probe' and P and P.roll and P.roll.st ~= 'find' then AC.argDelay = AC.argDelay or { [2013] = 3, [2014] = 3 } end end"
def lagrun(path=None, guess="centered", n=3):
    if path: ex("HOVERPATH = '%s'" % path)
    ex("H = cruiseAC(103, { %s }); DT = 1 / 60" % TON1)
    if path: ex("HOVERPATH = '%s'" % HOVER.replace("\\", "/"))
    if guess: ex("CONFIG.crewLevelProbeGuess = '%s'" % guess)
    ex("H.command('level'); S = run(H, 3, %s)" % LAGHOOK.replace("= 3, [2014] = 3", "= %d, [2014] = %d" % (n, n)))
if HAVE133:
    lagrun(HOVER133)
    check("arg lag replay on v1.33: the probe declines 'doesn't answer' after 3 unmoved frames (as in his log)",
          not engaged() and "doesn't answer - declining" in ev("allLog()") and "not arg = " in ev("allLog()"))
lagrun()
check("arg lag replay on v1.34 (his frame sequence, 'centered'): waits for the arg, probe done, engaged, no 'doesn't answer'",
      engaged() and "probe done in" in ev("allLog()") and "doesn't answer" not in ev("allLog()"))
lagrun(guess=None)
check("... with the default 'last': engaged", engaged() and "doesn't answer" not in ev("allLog()"))
lagrun(n=6)
check("... a 6-frame (100 ms) lag: still engaged", engaged() and "doesn't answer" not in ev("allLog()"))
ex("H = cruiseAC(103, { %s }); DT = 1 / 60; AC.k[2014] = 0; H.command('level'); S = run(H, 3)" % TON1)
check("a roll axis that really doesn't answer: still declined ('doesn't answer'), after the lag wait",
      not engaged() and "probe roll: doesn't answer" in ev("allLog()"))
ex("H = fresh({ argLag = 4 }); DT = 1 / 60; H.command('toggle'); S = run(H, 3)")
check("hover with a 4-frame arg lag: probe ok, holding", engaged() and "probe done in" in ev("allLog()"))
ex(r"""
TONI4 = { { 0, 1183.0, 3.24, 83, -2.8, 4.4 }, { 1, 1186.3, 3.17, 82, -3.3, 3.1 }, { 2, 1189.0, 2.29, 82, -4.5, 2.0 }, { 3, 1190.8, 1.18, 84, -5.9, 1.2 }, { 4, 1191.6, 0.58, 85, -6.2, 0.5 }, { 5, 1192.0, 0.30, 87, -6.2, 0.2 }, { 6, 1192.3, 0.20, 89, -6.1, 0.0 }, { 7, 1192.5, 0.21, 90, -5.8, 0.1 }, { 8, 1192.7, 0.26, 92, -5.6, 0.3 }, { 9, 1193.0, 0.30, 92, -5.5, 0.5 }, { 10, 1193.3, 0.25, 93, -5.4, 0.7 }, { 11, 1193.5, 0.17, 94, -5.5, 0.7 }, { 12, 1193.6, 0.05, 95, -5.5, 0.5 }, { 13, 1193.6, -0.08, 95, -5.6, 0.3 }, { 14, 1193.4, -0.22, 96, -5.7, 0.0 }, { 15, 1193.2, -0.34, 97, -5.7, -0.2 }, { 16, 1192.8, -0.44, 98, -5.7, -0.3 }, { 17, 1192.3, -0.52, 99, -5.7, -0.3 }, { 18, 1191.7, -0.55, 99, -5.7, -0.2 }, { 19, 1191.2, -0.51, 100, -5.6, -0.1 }, { 20, 1190.7, -0.41, 100, -5.4, 0.1 }, { 21, 1190.4, -0.27, 100, -5.3, 0.2 },
  -- ASSUMED beyond his last raw line (21 s): the nose comes up a little (his handback: attitude error 0.8 -> 1.3 at 21.7 s)
  { 22, 1190.2, -0.15, 100, -4.9, 0.2 }, { 23, 1190.1, -0.05, 100, -4.8, 0.2 }, { 24, 1190.1, 0.0, 100, -4.8, 0.2 } }
-- the logged state, open loop (our commands change nothing); climb = true: after 12 s it keeps climbing 0.3 m/s instead
function toni4(climb)
  local function at(tt)
    local R = TONI4
    if tt <= 0 then return R[1] end
    local i = math.min(#R - 1, math.floor(tt) + 1)
    local a, b = R[i], R[i + 1]
    local f = math.min(1, tt - a[1])
    local o = {}
    for k = 2, 6 do o[k] = a[k] + f * (b[k] - a[k]) end
    if climb and tt > 12 then o[2], o[3] = 1193.6 + 0.3 * (tt - 12), 0.3 end
    return o
  end
  local t0
  return function()
    local hh = H.hold()
    if hh and hh.phase == "hold" and not t0 then t0 = AC.t end
    local o = at(t0 and (AC.t - t0) or 0)
    local ps = AC.th
    AC.y, AC.vy, AC.th, AC.ph = o[2], o[3], o[5], o[6]
    AC.q, AC.p, AC.r = (AC.th - ps) / DT, 0, 0
    local v = o[4] * 0.5144
    AC.vx, AC.vz, AC.psi = 0, v, 90
  end
end
""")
def toni4(path=None, cfg="", climb=False, secs=22):
    if path: ex("HOVERPATH = '%s'" % path)
    ex("H = cruiseAC(83, { fmag = 1, y = 1181.3, ground = 902, th = -2.9, th0 = -2.9, ph = 4.2, trim = { [2013] = -0.151, [2014] = -0.043 }, c = { [2013] = 0, [2014] = 0 } }); DT = 1 / 60; AC.vy = 3.15%s" % cfg)
    if path: ex("HOVERPATH = '%s'" % HOVER.replace("\\", "/"))
    ex("H.command('level'); S = run(H, %g, toni4(%s))" % (secs, "true" if climb else "false"))

if HAVE133:
    toni4(HOVER133, secs=24)
    check("engage 4 replay (his 1 Hz state, open loop) on v1.33: 'pitch at the authority limit (-0.15) ... attitude error 0.8 -> 1.3 deg - handing back' (as in his log)",
          not engaged() and "attitude error 0.8 -> 1.3 deg - handing back" in ev("allLog()"))
toni4(None, "; CONFIG.crewLevelPitchAuthority = 0.15; CONFIG.crewLevelCaptureFpm = 0", secs=24)
check("... v1.34 (authority 0.15, no capture - only the saturation fix): at the limit, the altitude error closing - keeps it, logged",
      engaged() and "but the altitude error is closing" in ev("allLog()") and "handing back" not in ev("allLog()"))
toni4(None, "; CONFIG.crewLevelPitchAuthority = 0.15; CONFIG.crewLevelCaptureFpm = 0", climb=True, secs=24)
check("... the same, but still climbing after 12 s (the altitude error growing): hands back 'at my control limit'",
      not engaged() and "growing - handing back" in ev("allLog()") and "control limit" in ev("lastText()"))
toni4(None, secs=24)
check("... v1.34 defaults on the replay: altitude capture logged, never handed back", engaged() and "altitude capture - engaged climbing at 6" in ev("allLog()"))
# altitude capture on the stand-in: the pilot's collective set for a 620 fpm climb (frozen there), engaged climbing
TON4 = "fmag = 1, trim = { [2013] = -0.151, [2014] = -0.043 }, c = { [2013] = 0, [2014] = 0 }"
CLIMB = "AC.u[2087] = AC.trim[2087] + %g / (12 * AC.gammaTau * AC.sens * AC.sign[2087]); AC.vy = %g"
def capture(vy, cfg=""):
    ex("H = cruiseAC(83, { %s }); DT = 1 / 60; %s%s; Y0 = AC.y" % (TON4, CLIMB % (vy, vy), cfg))
    ex("H.command('level'); YMAX, YMIN, ST = AC.y, AC.y, {}; S = run(H, 40, function() YMAX = math.max(YMAX, AC.y); YMIN = math.min(YMIN, AC.y); ST[H.status] = true end)")
def stat(k): return any(k in str(x) for x in ev("ST").keys())
# (v1.34 cyclic-only capture: crewLevelCaptureColl off; the v1.35 level-off collective is tested below)
NOCOLL = "; CONFIG.crewLevelCaptureColl = false"
capture(3.15, NOCOLL)
hold = ev("H.hold().alt0"); lg = ev("allLog()")
check("capture (620 fpm): 'altitude capture' logged, the engage text says 'levelling off' (%r)" % ev("TEXTS[1]")[:80],
      "altitude capture - engaged climbing at 620 fpm" in lg and "levelling off, wings level" in ev("TEXTS[1]") and "holding" not in ev("TEXTS[1]").split(" - ")[1][:9])
check("... levelled off where the VS passed zero: logged with the altitude, text 'levelling off, holding X ft' (%r)" % ev("lastText()"),
      "Level Flt: levelled off after" in lg and ev("lastText()").startswith("Copilot: levelling off, holding ") and ev("allText()").count("levelling off, holding") == 1)
check("... holds the capture altitude %.1f m (%+.1f above the engage altitude): overshoot %.2f m, end %.2f m off" % (hold, hold - ev("Y0"), ev("YMAX") - hold, ev("AC.y") - hold),
      engaged() and hold > ev("Y0") + 1 and ev("YMAX") - hold < 0.5 and abs(ev("AC.y") - hold) < 1)
check("... the status said 'levelling off' during the capture, then 'holding'", stat("levelling off") and stat("Level Flt, holding"))
capture(3.15, "; CONFIG.crewLevelCaptureFpm = 0")
check("capture off (crewLevelCaptureFpm 0): holds the engage altitude, 'holding X ft' at engage, comes back down %.1f m" % (ev("YMAX") - ev("Y0")),
      engaged() and abs(ev("H.hold().alt0") - ev("Y0")) < 1e-6 and "holding" in ev("TEXTS[1]") and "levelling off" not in ev("allText()")
      and ev("YMAX") - ev("Y0") > 2 and abs(ev("AC.y") - ev("Y0")) < 1)
capture(-3.15, NOCOLL)
hold = ev("H.hold().alt0")
check("capture sinking 620 fpm: levels off below the engage altitude (%+.1f m), undershoot %.2f m" % (hold - ev("Y0"), hold - ev("YMIN")),
      engaged() and hold < ev("Y0") - 1 and hold - ev("YMIN") < 0.5 and "engaged sinking at 620 fpm" in ev("allLog()"))
capture(0.76)
check("150 fpm (below 200): no capture, holds the engage altitude", engaged() and "altitude capture" not in ev("allLog()") and abs(ev("H.hold().alt0") - ev("Y0")) < 1e-6)
capture(3.15, "; CONFIG.crewLevelCaptureMaxS = 0.3")
check("capture time limit (crewLevelCaptureMaxS): holds where it is then, logged", engaged() and "(capture time limit)" in ev("allLog()"))

# --- v1.35 the level-off collective (Toni, 16 Dec: "the middle option") ------------------------------------------
print("== v1.35 level-off collective: Toni's v1.34 log 16:56:46 (983 fpm / 84 kt, collective frozen at climb power)")
import tempfile as _tf2
_hh134 = _os.path.join(_tf2.gettempdir(), "dcscrew_hh134_%d.lua" % _os.getpid())
_src134 = _sp.run(["git", "show", "f07bebf:mod/Mods/Services/DCSCrew/Aircraft/SA342/Hover/HoverHold.lua"], capture_output=True,
                  cwd=_os.path.dirname(_os.path.abspath(__file__)))
HAVE134 = _src134.returncode == 0
if HAVE134:
    open(_hh134, "wb").write(_src134.stdout)
else:
    print("    (git or commit f07bebf not available: the v1.34 comparison is skipped)")
ex(r"""
-- his engage: 521.5 m, 983 fpm, 84 kt, pitch -3.1, bank -2.0; the probe's settings (arg 104 0.667 = command -0.333,
-- pedal 0.182); the energy stand-in fitted to his log (v1.34 on it: +81 m and ~400 fpm at the 30 s limit, as logged).
-- kc: m/s of climb per unit of collective command - 19 from his levers (0.667 at 983 fpm, ~0.535 level at 94 kt)
function lvl135(o)
  o = o or {}
  HOVERPATH = o.path or HOVERREAL
  local vy = o.vy or 4.99
  H = cruiseAC(84, { fmag = 1, y = 521.5, ground = 0, th = -3.1, th0 = -3.1, ph = -2.0,
     trim = { [2013] = -0.144, [2014] = -0.118, [2015] = 0.182, [2087] = -0.333 }, c = { [2013] = 0, [2014] = 0 },
     sign = { [2015] = o.yawSign or 1 }, energy = { ps0 = vy, kV = 0.31, kd = 0.034, kc = o.kc or 19 } })
  HOVERPATH = HOVERREAL
  AC.vy = vy; DT = 1 / 60
  setModel(MODEL0); MODEL.Kth = 4.8
  for k, v in pairs(o.cfg or {}) do CONFIG[k] = v end
  H.command('level')
  R = { y0 = AC.y, ymax = AC.y, ymin = AC.y, rate = 0, dev = 0, ffMin = 0, ffMax = 0, psiMax = 0, frozenDev = 0, levelAt = nil, hb = nil }
  local lastC, psi0, frozenC
  S = run(H, o.secs or 70, function(t)
    local h = H.hold()
    if not h or not h.LV then return end
    local c = AC.sent[2087]
    if c and h.base and h.base.coll then
      R.dev = math.max(R.dev, math.abs(c - h.base.coll))
      if lastC then R.rate = math.max(R.rate, math.abs(c - lastC) / DT) end
      lastC = c
    end
    psi0 = psi0 or AC.psi
    R.psiMax = math.max(R.psiMax, math.abs(((AC.psi - psi0 + 180) % 360) - 180))
    R.ffMin, R.ffMax = math.min(R.ffMin, h.LV.ffY or 0), math.max(R.ffMax, h.LV.ffY or 0)
    if h.LV.collFrozen then
      R.levelAt = R.levelAt or AC.t
      frozenC = frozenC or c
      R.frozenDev = math.max(R.frozenDev, math.abs(c - frozenC))
    end
    R.ymax, R.ymin = math.max(R.ymax, AC.y), math.min(R.ymin, AC.y)
    R.ySent = AC.sent[2015]; R.yBase, R.yOff, R.ySign, R.ff = h.base.yaw, h.off.yaw, h.sign.yaw, h.LV.ffY
  end)
  setModel(MODEL0)
end
""")
lua.globals().HOVERREAL = HOVER.replace("\\", "/")
def R(k): return ev("R.%s" % k)
import re as _re
def levelled():
    m = _re.search(r"Level Flt: levelled off after ([0-9.]+) s at [0-9.]+ m \(([+-][0-9.]+) m", ev("allLog()"))
    return (float(m.group(1)), float(m.group(2))) if m else (None, None)
check("defaults: crewLevelCaptureColl on, Kv 0.02, rate 0.05 arg/s, authority 0.15 arg, level 2 s, pedal FF +0.7 (right pedal for lever up)",
      ev("H.DEFAULTS.crewLevelCaptureColl") is True and ev("H.DEFAULTS.crewLevelCaptureCollKv") == 0.02 and ev("H.DEFAULTS.crewLevelCaptureCollRate") == 0.05
      and ev("H.DEFAULTS.crewLevelCaptureCollAuthority") == 0.15 and ev("H.DEFAULTS.crewLevelCaptureLevelS") == 2 and ev("H.DEFAULTS.crewLevelCollYawFF") == 0.7)
if HAVE134:
    ex("lvl135({ path = '%s' })" % _hh134.replace("\\", "/"))
    s, gain = levelled()
    check("v1.34 (f07bebf) on the 983 fpm replay: the capture runs into its 30 s limit %+.1f m up (his log +81.6 m / 400 fpm)" % (gain or 0),
          "(capture time limit)" in ev("allLog()") and gain is not None and gain > 60)
ex("lvl135()")
s, gain = levelled(); lg = ev("allLog()")
check("v1.35 on the same replay: levelled off after %s s (< 30), %+.1f m from the engage altitude, no time limit, still engaged at 70 s, no handback" % (s, gain or 0),
      s is not None and s < 30 and gain < 25 and "(capture time limit)" not in lg and engaged() and "handing back" not in lg and abs(ev("AC.vy")) < 0.3)
check("... engage text 'levelling off, using the collective, then freezing it' (%r)" % ev("TEXTS[1]")[-110:],
      "levelling off, using the collective, then freezing it" in ev("TEXTS[1]") and "lowering it, at most 0.050 arg/s, within 0.15 arg" in lg)
check("... levelled-off text 'levelled off, holding X ft, collective frozen' once, logged 'collective frozen again at arg 104' (%r)" % ev("lastText()"),
      ev("allText()").count("levelled off, holding") == 1 and "collective frozen" in ev("lastText()") and "Level Flt: collective frozen again at arg 104 0.5" in lg)
check("... the collective frozen after the level-off: moved %.2g over the remaining %.0f s" % (R("frozenDev"), 70 - (R("levelAt") or 70)),
      R("levelAt") is not None and R("frozenDev") < 1e-9 and 70 - R("levelAt") > 30)
check("... the lever rate %.4f arg/s <= 0.05, the move %.3f arg <= 0.15 (arg = command x 0.5)" % (R("rate") * 0.5, R("dev") * 0.5),
      R("rate") * 0.5 <= 0.05 + 1e-6 and R("dev") * 0.5 <= 0.15 + 1e-9 and R("dev") > 0.05)
check("... lever DOWN (climb) -> LEFT pedal feed-forward (%+.3f .. %+.3f, + = right)" % (R("ffMin"), R("ffMax")), R("ffMin") < -0.05 and R("ffMax") <= 0)
check("... the feed-forward is in the pedal command (yaw sign 1): sent - base - off = %+.4f = FF %+.4f" % (R("ySent") - R("yBase") - R("yOff"), R("ff")),
      abs((R("ySent") - R("yBase") - R("yOff")) - R("ff")) < 1e-6 and R("ySign") == 1)
ex("lvl135({ yawSign = -1, cfg = { crewHoverYawSign = -1 } })")
check("... reversed pedal axis (crewHoverYawSign -1, 'signs ... yaw -1'): the FF command flips (sent - base + off = %+.4f), the pedal still goes LEFT" % (R("ySent") - R("yBase") + R("yOff")),
      R("ySign") == -1 and R("ff") < 0 and abs((R("ySent") - R("yBase")) - (-1) * (R("yOff") + R("ff"))) < 1e-6 and engaged())
psiFF = None
ex("lvl135()"); psiFF = R("psiMax")
ex("lvl135({ cfg = { crewLevelCollYawFF = 0 } })")
check("... the feed-forward helps the yaw damper: heading excursion %.2f deg with FF 0.7, %.2f deg without" % (psiFF, R("psiMax")), psiFF < R("psiMax"))
ex("lvl135({ cfg = { crewLevelYawDamper = false } })")
check("... yaw damper off: no pedal feed-forward either (the pedals untouched)", R("ffMin") == 0 and R("ffMax") == 0)
ex("lvl135({ kc = 12 })")
s, gain = levelled(); lg = ev("allLog()")
check("weaker lever (12 m/s per unit): at the 0.15 arg limit (%.3f), logged, the pitch takes the rest: levelled after %s s %+.1f m, no handback" % (R("dev") * 0.5, s, gain or 0),
      abs(R("dev") * 0.5 - 0.15) < 1e-6 and "the collective at its level-off limit (-0.150 arg" in lg and s is not None and s < 30 and engaged() and "handing back" not in lg)
ex("lvl135({ cfg = { crewLevelCaptureCollRate = 0.02, crewLevelCaptureCollAuthority = 0.05 } })")
check("configurable: rate 0.02 / authority 0.05 -> %.4f arg/s, %.3f arg" % (R("rate") * 0.5, R("dev") * 0.5),
      R("rate") * 0.5 <= 0.02 + 1e-6 and abs(R("dev") * 0.5 - 0.05) < 1e-6 and engaged())
ex("lvl135({ vy = -4.99 })")
s, gain = levelled(); lg = ev("allLog()")
check("sinking 983 fpm: lever UP ('raising it', frozen %+.3f arg above), levelled after %s s %+.1f m, no handback" % (R("dev") * 0.5, s, gain or 0),
      "raising it" in lg and _re.search(r"collective frozen again at arg 104 [0-9.]+ \(command [-0-9.]+\), \+0\.", lg) is not None
      and s is not None and s < 30 and gain > -25 and engaged())
check("... lever UP (sink) -> RIGHT pedal feed-forward (%+.3f .. %+.3f)" % (R("ffMin"), R("ffMax")), R("ffMax") > 0.05 and R("ffMin") >= 0)
ex("lvl135({ vy = -4.99, cfg = { crewHoverTorqueMax = 40 } })")
check("... torque above crewHoverTorqueMax: not raising the collective (logged), the lever stays (%.4f)" % R("dev"),
      "not raising the collective" in ev("allLog()") and R("dev") < 1e-9)
ex("lvl135({ cfg = { crewLevelCaptureColl = false } })")
check("crewLevelCaptureColl false: the v1.34 cyclic-only capture (old texts, lever never moves %.2g)" % R("dev"),
      R("dev") < 1e-9 and "levelling off, wings level" in ev("TEXTS[1]") and "using the collective" not in ev("allText()"))
ex("lvl135({ vy = 0.76 })")
check("engaged level (150 fpm, below 200): no capture, the collective never moves (%.2g), no pedal FF" % R("dev"),
      "altitude capture" not in ev("allLog()") and R("dev") < 1e-9 and R("ffMin") == 0 and R("ffMax") == 0 and engaged())
ex("H = cruiseAC(60); CM = 0; DT = 1 / 60; H.command('level'); S = run(H, 30, function() local h = H.hold(); if h and h.LV and h.base and h.base.coll then CM = math.max(CM, math.abs(AC.sent[2087] - h.base.coll)) end end)")
check("engaged level at 60 kt: the collective never moves (%.2g)" % ev("CM"), ev("CM") < 1e-9 and engaged())
# --- 21. v1.37 (Toni): "Stabilize it for me please, Boss." on an out-of-parameters hover decline -------------
print("== v1.37 stabilize call on an out-of-parameters decline")
STAB = "cp_stabilize_please.ogg"
def stabN(): return ev("allVoice()").count(STAB)
for name, init, want, clips in [
        ("too high (800 ft)", "y = 250 + 800 * 0.3048", "too high", STAB),
        ("moving 7.8 kt", "vx = 4", "still moving", STAB),
        ("sinking 236 fpm", "vy = -1.2", "sinking", STAB),
        ("climbing 236 fpm", "vy = 1.2", "climbing", STAB),
        ("banked 15 deg", "ph = 15", "level it out first", "cp_level_first.ogg+" + STAB),
        ("pitched 15 deg", "th = 15, th0 = 15", "level it out first", "cp_level_first.ogg+" + STAB)]:
    ex("H = fresh({ %s }); H.command('toggle')" % init)
    check("v1.37 %s: declines, text kept (%r), clips %s, nothing sent" % (name, ev("lastText()"), V()),
          not engaged() and want in ev("lastText()") and "can't take control" in ev("lastText()") and V() == clips
          and ev("AC.nsent") == 0 and "out of parameters - " + STAB in ev("allLog()"))
for name, init, want in [("on the ground", "y = 250 + 0.5", "on the ground"), ("low rotor", "nr = 330", "rotor is low")]:
    ex("H = fresh({ %s }); H.command('toggle')" % init)
    check("v1.37 %s: declines without the stabilize call (%r, clips %r)" % (name, ev("lastText()"), V()),
          not engaged() and want in ev("lastText()") and stabN() == 0)
ex("H = fresh(); Export.LoIsOwnshipExportAllowed = function() return false end; H.command('toggle')")
check("v1.37 own-ship export blocked: no stabilize call", not engaged() and stabN() == 0)
ex("Export.LoIsOwnshipExportAllowed = nil")
ex("H = fresh({ noArg = { [104] = true } }); H.command('toggle')")
check("v1.37 an unreadable arg: no stabilize call (%r)" % ev("lastText()")[:60], not engaged() and "can't see where" in ev("lastText()") and stabN() == 0)
ex("H = fresh({ ignore = { [2087] = true } }); H.command('toggle'); S = run(H, 2)")
check("v1.37 a probe decline (collective doesn't answer): no stabilize call", not engaged() and "doesn't answer" in ev("allText()") and stabN() == 0)
ex("H = cruiseAC(35); H.command('level')")
check("v1.37 Level Flt too slow: cp_too_slow only (%s)" % V(), V() == "cp_too_slow.ogg")
ex("H = cruiseAC(60, { ph = 35, ph0 = 35 }); H.command('level')")
check("v1.37 Level Flt banked: cp_level_first only (%s)" % V(), V() == "cp_level_first.ogg")
# rate limit: requests at 0, 2, 4.9 s -> one clip; 5.0 s -> again; every request keeps its text
ex("H = fresh({ vx = 4 })")
for t in (0, 2, 4.9, 5.0, 6, 10.5):
    ex("AC.t = %r; H.command('toggle')" % t)
check("v1.37 repeated requests at 0 / 2 / 4.9 / 5.0 / 6 / 10.5 s: the call at 0, 5.0, 10.5 only (%d), 6 texts (%d), logged"
      % (stabN(), ev("#TEXTS")), stabN() == 3 and ev("#TEXTS") == 6 and all("still moving" in ev("TEXTS[%d]" % i) for i in range(1, 7))
      and ev("allLog()").count("not played again") == 3)
ex("H = fresh({ ph = 15 }); H.command('toggle'); AC.t = 1; H.command('toggle')")
check("v1.37 rate-limited attitude decline still plays cp_level_first (%s)" % V(), V() == "cp_level_first.ogg+%s,cp_level_first.ogg" % STAB)
ex("H = fresh({ vx = 4 }); CONFIG.crewHoverStabilizeEveryS = 0; H.command('toggle'); AC.t = 0.5; H.command('toggle')")
check("v1.37 crewHoverStabilizeEveryS 0: every decline (%d)" % stabN(), stabN() == 2)
ex("H = fresh({ vx = 4 }); CONFIG.crewHoverStabilizeEveryS = -1; H.command('toggle')")
check("v1.37 crewHoverStabilizeEveryS -1: never, text kept", stabN() == 0 and "still moving" in ev("lastText()"))
ex("H = fresh({ vx = 4 }); H.command('toggle'); AC.vx = 0; AC.t = 1; H.command('toggle')")
check("v1.37 a decline then a good hover 1 s later: engages (the call doesn't block it)", engaged() and stabN() == 1)
check("v1.37 default crewHoverStabilizeEveryS 5", ev("H.DEFAULTS.crewHoverStabilizeEveryS") == 5)
_src = open(HOVER).read()
check("v1.37 %s named once as a string in HoverHold.lua, and in the Sounds folder (+ vol80/60/40/20, real Ogg)" % STAB, _src.count('"%s"' % STAB) == 1
      and all(open(os.path.join(MOD, "Aircraft", "SA342", "Sounds", d, STAB), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20")))

print("== v1.43 Follow Viviane / Athos")
ex(r"""
SIGHT = 120
AC_ADI = 0
local arg0, dev0 = argument, getDevice
function argument(n)
  if n == 218 then return AC_ADI end
  if n == 118 then
    if math.abs(AC_ADI - 0.33) > 0.05 then return 0.25 end       -- not CAM: the bar shows something else
    local d = ((SIGHT - AC.psi + 540) % 360) - 180
    return math.max(-0.68, math.min(0.68, d / 3 * 0.68))
  end
  return arg0(n)
end
function getDevice(n)
  local d = dev0(n)
  if not d then return nil end
  local pca = d.performClickableAction
  d.performClickableAction = function(self, cmd, v) pca(self, cmd, v); if n == 9 and cmd == 3007 and not ADI_STUCK then AC_ADI = v end end
  return d
end
""")
ex("H = fresh(); H.command('follow')")
check("v1.43 Follow before the hover: 'use Hover Control first'", "use Hover Control first" in ev("lastText()") and not ev("H.hold().follow"))
ex("H = fresh(); H.command('toggle'); S = run(H, 3); SIGHT = 120; AC_ADI = 0; H.command('follow')")
check("v1.43 Follow: ADI selector to CAM (9:3007=0.33), 'following the Viviane, ADI on CAM', status",
      "9:3007=0.33" in ev("allClicks()") and "following the Viviane, ADI on CAM" in ev("lastText()") and "following the Viviane" in ev("H.status"))
ex("MAXR = 0; S = run(H, 25, function() if math.abs(AC.r) > MAXR then MAXR = math.abs(AC.r) end end)")
err = (ev("SIGHT") - ev("AC.psi") + 540) % 360 - 180
check("v1.43 Follow: turns from 090 onto the sight 120 (now %.2f, %.2f deg off), at most the hover turn rate (%.1f deg/s)" % (ev("AC.psi"), err, ev("MAXR")),
      abs(err) < 0.7 and ev("MAXR") < ev("H.DEFAULTS.crewHoverTurnDegS") + 2)
check("v1.43 Follow: the hover position held in the turn (max %.2f m)" % ev("S.maxPos"), ev("S.maxPos") < 1.0)
ex("SIGHT = 95; S = run(H, 20)")
err = (ev("SIGHT") - ev("AC.psi") + 540) % 360 - 180
check("v1.43 Follow: the sight slewed left to 095 - follows (now %.2f)" % ev("AC.psi"), abs(err) < 0.7)
check("v1.43 Follow: bar logged", "follow: bar " in ev("allLog()"))
ex("H.command('follow')")
check("v1.43 Follow again: stops, selector back to ART (9:3007=0), said", ev("H.hold().follow") is None and ev("allClicks()").endswith("9:3007=0")
      and "stopped following the Viviane" in ev("lastText()"))
ex("H.command('follow'); S = run(H, 2); H.command('left')")
check("v1.43 Turn Left stops Follow (selector back) and turns 10 left", ev("H.hold().follow") is None and ev("allClicks()").endswith("9:3007=0")
      and abs(((ev("H.hold().hdgTarget") - ev("AC.psi") + 10) + 540) % 360 - 180) < 3)
ex("S = run(H, 10); H.command('follow'); S = run(H, 2); H.command('toggle')")
check("v1.43 handing back stops Follow quietly, selector back", ev("H.hold().follow") is None and ev("allClicks()").endswith("9:3007=0")
      and "stopped following" not in ev("lastText()"))
ex("H = fresh(); H.command('toggle'); S = run(H, 3); ADI_STUCK = true; AC_ADI = 0; H.command('follow'); S = run(H, 2); ADI_STUCK = nil")
check("v1.43 selector doesn't reach CAM: says so, stops", ev("H.hold().follow") is None and "didn't go to CAM" in ev("allText()"))
ex("H = fresh(); H.command('toggle'); S = run(H, 3); AC_ADI = 0.66")
ex("H.command('follow'); S = run(H, 3); H.command('follow')")
check("v1.43 selector put back where the pilot had it (VHF 0.66)", ev("allClicks()").endswith("9:3007=0.66"))
ex("""H = fresh(); H.command('toggle'); S = run(H, 3)
local sd = Export.LoGetSelfData; Export.LoGetSelfData = function() local d = sd(); d.Name = 'SA342L'; return d end
AC_ADI = 0; H.command('follow'); Export.LoGetSelfData = sd""")
check("v1.43 SA342L: following the Athos", "following the Athos" in ev("allText()"))
ex("""H.command('follow'); local sd = Export.LoGetSelfData; Export.LoGetSelfData = function() local d = sd(); d.Name = 'SA342Mistral'; return d end
H.command('follow'); Export.LoGetSelfData = sd""")
check("v1.43 Mistral: no sight to follow", "no sight to follow" in ev("lastText()") and ev("H.hold().follow") is None)
ex("H = cruiseAC(80); H.command('level'); S = run(H, 3); H.command('follow')")
check("v1.43 Level Flt: Follow refused (hover only)", "for the hover hold" in ev("lastText()"))
_cp = open(os.path.join(MOD, "Aircraft", "SA342", "SA342_CopilotAI.lua")).read()
check("v1.43 crew script: Hover page item 'Follow Viviane' (SA342M) / 'Follow Athos' (SA342L), not Mistral / Minigun",
      '(tn == "SA342M" and "Viviane") or (tn == "SA342L" and "Athos")' in _cp and 'hoverCmd("follow")' in _cp)

try: _os.remove(_hh134)
except OSError: pass

print("\nALL PASS" if ok_all else "\nSOME FAILED")
raise SystemExit(0 if ok_all else 1)
