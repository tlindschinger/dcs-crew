# Offline test for DCSCrew Aircraft/OH-6A/Radio/OH6Radios.lua v1.10.
# Stand-ins only, not DCS. Self-contained: python3 + lupa (pip install lupa).
# The simulated radios copy the SetCommand logic of the OH-6A mod's Lua
# devices (anarc_51.lua, anarc_54.lua, anarc_83.lua, Intercom_Interface.lua)
# as the module assumes they are driven (performClickableAction -> SetCommand),
# with COM1 / COM2 get_frequency readings that update every 0.2 s plus an
# optional extra lag, sets that start off, no DC power, knobs that turn the
# other way, stuck controls, an undefined UHF preset, an ARC-83 tune control
# with another scale, device ids moved by ctx.devices, and a terrain Radio.lua.
import os, sys, tempfile, shutil
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "OH-6A", "Radio", "OH6Radios.lua")

ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        ok_all = False

SIM = r'''
LOG, MSG, CB = {}, {}, {}
CFG = {}
SIM = { T = 0, lag = 0, nextSample = 0, clicks = {}, errors = {} }
local function clamp(x, a, b) if x < a then return a elseif x > b then return b end return x end
local function round(x) return math.floor(x + 0.5) end
local BANDS = { [0] = { 190e3, 400e3 }, { 400e3, 850e3 }, { 850e3, 1800e3 } }

function SIM.reset()
  SIM.elec = { bat = -1, gen = 1 }                    -- hot: BATT, generator on
  SIM.dcParam = nil                                    -- DC_POWER_AVAIL via list_cockpit_params when set
  -- ARC-51: function OFF, PRESET mode, dials on 251.0 (as post_initialize), channel 1
  SIM.u = { sel1 = 0.0, sel2 = 1.0, t1 = 3 / 18, t2 = 0.1, t3 = 0.0, ch = 0.0, ten = 25, mhz = 1, deci = 0, pch = 1,
            presets = { 250.0, 264.0, 243.0 }, freq = 250.0e6, stuck = {} }
  -- ARC-54: OFF, 30.00
  SIM.f = { mode = 0.0, mc = 30, dmc = 0, sign = 1, stuck = {}, hasFreq = true }
  -- ARC-83: OFF, band 1, p = 0.0666 (anarc_83.lua defaults)
  -- v1.35: power = the knob (arg 64), powerPos / isOn = the device's power_position / is_on
  -- (cold start: post_initialize uses the undefined anarc83_mode, so the device keeps
  -- power_position 1 while the knob shows OFF), arg65 = the tune knob, mangle = DCS
  -- translates an outside performClickableAction on these elements (hypothesis a)
  SIM.a = { power = 0.0, band = 1, bandArg = 0.5, p = 0.0666, scale = 1.0, stuck = false, stuckUp = false, a317 = 0, a318 = 0.0666,
            powerPos = 1.0, isOn = false, arg65 = 0.0, mangle = false }
  SIM.hasSet = false                                   -- devices answer GetDevice(id):SetCommand
  SIM.sets, SIM.keys = {}, {}
  SIM.ic = { knob = 0.501, comm = 14 }
  SIM.hist = { COM1 = {}, COM2 = {} }
  SIM.clicks, SIM.errors = {}, {}
  SIM.lag, SIM.nodev, SIM.throw = 0, false, false
  SIM.jump, SIM.jumpBy = nil, 0
  SIM.nextSample = SIM.T
  SIM.sample()
end

function SIM.dc()
  if SIM.dcParam ~= nil then return SIM.dcParam > 0.5 end
  return math.abs(SIM.elec.bat) > 0.5 or SIM.elec.gen > 0.5
end
function SIM.uhfOn() return SIM.dc() and SIM.u.sel1 > 0.2 and SIM.u.sel1 < 0.7 end
function SIM.fmOn() return SIM.dc() and SIM.f.mode >= 0.2 and SIM.f.mode < 0.5 end
function SIM.freq(set)
  if set == "UHF" then return SIM.u.freq end
  if set == "FM" then return SIM.f.mc * 1e6 + SIM.f.dmc * 1e4 end
  if set == "ADF" then local r = BANDS[SIM.a.band]; return r[1] + (r[2] - r[1]) * SIM.a.p end
end

function SIM.sample()
  while SIM.T >= SIM.nextSample - 1e-9 do
    SIM.hist.COM1[#SIM.hist.COM1 + 1] = { t = SIM.nextSample, hz = SIM.freq("UHF") }
    SIM.hist.COM2[#SIM.hist.COM2 + 1] = { t = SIM.nextSample, hz = SIM.freq("FM") }
    for _, h in pairs(SIM.hist) do if #h > 200 then table.remove(h, 1) end end
    SIM.a.a317, SIM.a.a318 = SIM.a.band - 1, SIM.a.p     -- anarc_83.lua update(), every 0.2 s
    SIM.nextSample = SIM.nextSample + 0.2
  end
end
function SIM.readout(name)
  local h = SIM.hist[name]
  local lag = SIM.lag
  -- jumping lag (late readings): every other SIM.jump s the reading is SIM.jumpBy s older
  if SIM.jump and math.floor(SIM.T / SIM.jump) % 2 == 1 then lag = lag + SIM.jumpBy end
  for i = #h, 1, -1 do if h[i].t <= SIM.T - lag + 1e-9 then return h[i].hz end end
  return h[1] and h[1].hz or 0
end

-- anarc_51.lua SetCommand
local function arc51(cmd, v)
  local u = SIM.u
  if u.stuck[cmd] then return end
  local upd = false
  if cmd == 3241 then u.t1 = clamp(v, 0, 17 / 18); u.ten = round(22 + u.t1 * 18); upd = true
  elseif cmd == 3242 then u.t2 = clamp(v, 0, 0.9); u.mhz = round(u.t2 * 10); upd = true
  elseif cmd == 3243 then u.t3 = clamp(v, 0, 0.95); u.deci = round(u.t3 * 20) / 20; upd = true
  elseif cmd == 3240 then u.sel1 = v
  elseif cmd == 3239 then u.sel2 = v; upd = true
  elseif cmd == 3236 then u.ch = clamp(v, 0, 1); u.pch = round(u.ch * 19) + 1; upd = true
  end
  if upd then
    if u.sel2 > 0.5 then
      local f = u.presets[u.pch]
      if f == nil then error("attempt to perform arithmetic on a nil value (preset " .. u.pch .. ")") end
      u.freq = f * 1e6
    else
      u.freq = (10 * u.ten + u.mhz + u.deci) * 1e6
    end
  end
end
-- anarc_54.lua SetCommand
local function arc54(cmd, v)
  local f = SIM.f
  if f.stuck[cmd] then return end
  if cmd == 3231 then
    f.mc = clamp(f.mc + ((v * f.sign) > 0 and 1 or -1), 30, 69)
  elseif cmd == 3232 then
    f.dmc = f.dmc + ((v * f.sign) > 0 and 5 or -5)
    if f.dmc > 99 then f.dmc = 0 end
    if f.dmc < 0 then f.dmc = 95 end
  elseif cmd == 3235 then f.mode = v end
end
-- anarc_83.lua SetCommand (device_commands): the device state only, no knob
local function arc83set(cmd, v)
  local a = SIM.a
  if cmd == 3246 then a.powerPos = v; a.isOn = v > 0.2 and v < 0.4
  elseif cmd == 3248 then a.band = v * 2.0
  elseif cmd == 3249 then if not a.stuck and not (a.stuckUp and v > 0) then a.p = clamp(a.p + v * a.scale, 0, 1) end end
end
-- the device's own dev:performClickableAction(cmd, v, true): the knob, then SetCommand
local function arc83self(cmd, v)
  if cmd == 3246 then SIM.a.power = v elseif cmd == 3248 then SIM.a.bandArg = v end
  arc83set(cmd, v)
end
-- a performClickableAction from outside (the module's click)
local function arc83(cmd, v)
  local a = SIM.a
  if not a.mangle then arc83self(cmd, v); return end         -- as in Toni's 25 Nov 2026 log
  -- hypothesis (a): the TUMB switches ignore it; the relative cycled tune axis takes
  -- v as an absolute knob position and hands the device the wrapped knob change
  if cmd == 3249 then
    local new = v % 1
    local d = new - a.arg65
    if d > 0.5 then d = d - 1 elseif d < -0.5 then d = d + 1 end
    a.arg65 = new
    arc83set(3249, d * 0.1)
  end
end
-- anarc_83.lua key handlers (Keys counter from 10000: mode 10110 / 10111, band 10112 / 10113,
-- tune 10114 / 10115), reached through LoSetCommand without a device id
function SIM.key(id)
  local a = SIM.a
  SIM.keys[#SIM.keys + 1] = id
  id = id - (SIM.keyShift or 0)                        -- a mod with other Keys numbers
  if id == 10110 then a.powerPos = math.min(1, a.powerPos + 1 / 3); arc83self(3246, a.powerPos)
  elseif id == 10111 then a.powerPos = math.max(0, a.powerPos - 1 / 3); arc83self(3246, a.powerPos)
  elseif id == 10112 then a.band = math.min(2, a.band + 1); arc83self(3248, a.band * 0.5)
  elseif id == 10113 then a.band = math.max(0, a.band - 1); arc83self(3248, a.band * 0.5)
  elseif id == 10114 then arc83self(3249, 0.025)
  elseif id == 10115 then arc83self(3249, -0.025) end
end

local function dev(name, act, direct)
  return { performClickableAction = function(self, cmd, v)
    SIM.clicks[#SIM.clicks + 1] = name .. ":" .. cmd .. "=" .. string.format("%.4f", v)
    local ok, err = pcall(act, cmd, v)
    if not ok then SIM.errors[#SIM.errors + 1] = tostring(err) end     -- DCS logs a device error, no throw to the caller
  end, SetCommand = function(self, cmd, v)
    if not SIM.hasSet then error("attempt to call method 'SetCommand' (a nil value)") end
    SIM.sets[#SIM.sets + 1] = name .. ":" .. cmd .. "=" .. string.format("%.4f", v)
    local ok, err = pcall(direct or act, cmd, v)
    if not ok then SIM.errors[#SIM.errors + 1] = tostring(err) end
  end }
end
local function com(name, getOk)
  return { get_frequency = function(self)
    if SIM.throw then error("simulated DCS error") end
    if not getOk() then return 0 end
    return SIM.readout(name)
  end, performClickableAction = function() end }
end
-- v1.35: the mod of Toni's dcs.log of 16 Dec 2026 (COM1 13 ... INTERCOM_INTERFACE 19)
IDS = { COM1 = 13, COM2 = 14, AN_ARC_51 = 15, AN_ARC_54 = 16, AN_ARC_83 = 17, INTERCOM = 18, INTERCOM_INTERFACE = 19 }
function buildDevices(shift)
  DEV = {}
  DEV[IDS.COM1 + shift] = com("COM1", function() return true end)
  DEV[IDS.COM2 + shift] = com("COM2", function() return SIM.f.hasFreq end)
  DEV[IDS.AN_ARC_51 + shift] = dev("ARC51", arc51)
  DEV[IDS.AN_ARC_54 + shift] = dev("ARC54", arc54)
  DEV[IDS.AN_ARC_83 + shift] = dev("ARC83", arc83, arc83set)
  DEV[IDS.INTERCOM + shift] = { performClickableAction = function() end }
  DEV[IDS.INTERCOM_INTERFACE + shift] = dev("ICS", function(cmd, v)
    if cmd == 3216 then
      SIM.ic.knob = v
      local pos = round((v - 0.165) / (1 - 0.165) * 5)
      if pos == 2 then SIM.ic.comm = IDS.COM2 elseif pos == 3 then SIM.ic.comm = IDS.COM1 end
    end end)
  DEV[1 + shift] = { performClickableAction = function() end }
end
buildDevices(0)

function ARG(n)
  local u, f, a = SIM.u, SIM.f, SIM.a
  if n == 56 then return u.sel1 elseif n == 55 then return u.sel2 elseif n == 58 then return u.t1 end
  if n == 59 then return u.t2 elseif n == 60 then return u.t3 elseif n == 337 then return u.ch end
  if n == 52 then return f.mode end
  if n >= 328 and n <= 331 then
    local d = ({ math.floor(f.mc / 10), f.mc % 10, math.floor(f.dmc / 10), f.dmc % 10 })[n - 327]
    return d / 9.1
  end
  if n == 64 then return a.power elseif n == 66 then return a.bandArg end
  if n == 317 then return a.a317 elseif n == 318 then return a.a318 end
  if n == 347 then return SIM.ic.knob end
  if n == 367 then return SIM.elec.bat elseif n == 365 then return SIM.elec.gen end
  return 0
end

local ioOpen, lf = io.open, loadfile
io.open = function(p, m) return ioOpen((p:gsub("\\", "/")), m) end
loadfile = function(p) return lf((p:gsub("\\", "/"))) end

EXPORT = {}
CTX = { log = function(s) LOG[#LOG + 1] = s end, now = function() return SIM.T end, config = CFG,
        getDevice = function(id) if SIM.nodev then return nil end if id == 0 then return nil end return DEV[id] end,
        argument = function(n) return ARG(n) end,
        say = function(m, sec) MSG[#MSG + 1] = m end,
        Export = function() return EXPORT end,
        getTheatre = function() return THEATRE end, installDir = function() return INST end }

function load()
  M = dofile(MODULE)(CTX)
  return M
end
function frames(sec)
  local t1 = SIM.T + sec
  while SIM.T < t1 do
    SIM.T = SIM.T + 0.02
    SIM.sample()
    M.frame()
  end
end
function runUntilIdle(maxs)
  local t1 = SIM.T + (maxs or 120)
  while M.busy() and SIM.T < t1 do frames(0.1) end
  return not M.busy()
end
function tune(set, hz, label)
  CB = {}
  return M.tune(set, hz, label, function(ok, h, msg) CB = { ok = ok, hz = h, msg = msg, n = (CB.n or 0) + 1 } end)
end
function count(prefix)
  local n = 0
  for _, c in ipairs(SIM.clicks) do if c:sub(1, #prefix) == prefix then n = n + 1 end end
  return n
end
'''

RADIO_LUA = r'''-- stand-in for Mods\terrains\Caucasus\Radio.lua (same layout as DCS)
radio = {
	{radioId = 'airfield22_0'; role = {"ground", "tower", "approach"}; callsign = {{["common"] = {_("Kutaisi"), "Kutaisi"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 4250000.000000}; [UHF] = {MODULATIONTYPE_AM, 263000000.000000}; [VHF_HI] = {MODULATIONTYPE_AM, 134000000.000000}; [VHF_LOW] = {MODULATIONTYPE_AM, 41300000.000000}};};
	{radioId = 'airfield23_0'; role = {"ground", "tower", "approach"}; callsign = {{["common"] = {_("Senaki-Kolkhi"), "Senaki-Kolkhi"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 3850000.000000}; [VHF_HI] = {MODULATIONTYPE_AM, 132000000.000000}; [VHF_LOW] = {MODULATIONTYPE_AM, 40300000.000000}};};
	{radioId = 'airfield24_0'; role = {"tower"}; callsign = {{["common"] = {_("Nohf"), "Nohf"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 4000000.000000}};};
	{radioId = 'airfield25_0'; role = {"tower"}; callsign = {{["common"] = {_("Highuhf"), "Highuhf"}}}; frequency = {[VHF_HI] = {MODULATIONTYPE_AM, 152000000.000000}; [UHF] = {MODULATIONTYPE_AM, 251025000.000000}};};
}
'''

tmp = tempfile.mkdtemp()
inst = tmp + "/DCS World"
os.makedirs(inst + "/Mods/terrains/Caucasus")
open(inst + "/Mods/terrains/Caucasus/Radio.lua", "w").write(RADIO_LUA)

lua = L.LuaRuntime(unpack_returned_tuples=True)
G = lua.globals()
G.MODULE = MODULE
G.INST = inst
G.THEATRE = "Caucasus"
lua.execute(SIM)
lua.execute("SIM.reset(); load()")
T0 = 0

def ev(s): return lua.eval(s)
def ex(s): return lua.execute(s)
def msgs(): return list(ev("MSG").values())
def logs(s): return [l for l in ev("LOG").values() if s in l]
def cb(): return ev("CB")
def first(x): return x[0] if isinstance(x, tuple) else x
def fresh(cfg=""):
    global T0
    T0 = ev("SIM.T")
    ex("SIM.reset(); MSG = {}; LOG = {}; CB = {}; EXPORT = {}; CTX.devices = nil; buildDevices(0); "
       "for k in pairs(CFG) do CFG[k] = nil end " + cfg +
       "; SIM.hist = { COM1 = {}, COM2 = {} }; SIM.nextSample = SIM.T; SIM.sample(); load()")
def prefixed(): return all(m.startswith("Copilot: ") for m in msgs())
def mhz(set): return ev(f"SIM.freq('{set}')")

try:
    # ------------------------------------------------------------------
    print("== 0. Lua 5.1 chunk")
    src = open(MODULE).read()
    check("compiles with Lua 5.1 (also: under 200 locals per function)", ev("loadstring")(src) is not None)
    check("version 1.10", ev("M.version") == "1.10")
    check("no emojis / non-ASCII in the module", all(ord(ch) < 128 for ch in src))
    check("header marks assumptions", src.count("ASSUMED") >= 5 and "Not yet tried in a live cockpit" in src)
    check("never claims DCS verification", "verified in DCS" not in src.lower())

    print("== 1. Parse, format, names")
    cases = [("UHF", "251", 251000000), ("UHF", "225", 225000000), ("UHF", "399.95", 399950000),
             ("UHF", "251.05", 251050000), ("UHF", "251,1", 251100000), ("UHF", "251.02", 251000000),
             ("COM1", "243", 243000000), ("ARC-51", "300 MHz", 300000000), ("UHF", "ch 3", 3), ("UHF", "channel 20", 20),
             ("UHF", "3", 3), ("UHF", "20", 20), ("UHF", "#7", 7),
             ("FM", "41.3", 41300000), ("FM", "30", 30000000), ("FM", "69.95", 69950000), ("COM2", "41.35", 41350000),
             ("ARC-54", "41300 kHz", 41300000),
             ("ADF", "305", 305000), ("ADF", "305 kHz", 305000), ("ADF", "0.305", 305000), ("ADF", "190", 190000),
             ("ADF", "1799", 1799000), ("ARC-83", "395.5", 395500)]
    for r, t, want in cases:
        got = first(ev(f"M.parse({r!r}, {t!r})"))
        check(f"parse {r} '{t}' -> {want}", got == want)
    for r, t in [("UHF", "224"), ("UHF", "400"), ("UHF", "ch 21"), ("UHF", "21"), ("FM", "29.95"), ("FM", "70"),
                 ("FM", "ch 3"), ("ADF", "150"), ("ADF", "1800"), ("UHF", "abc"), ("UHF", ""), ("UHF", "251 xx"),
                 ("VHF", "121.5"), ("VOR", "110")]:
        res = ev(f"M.parse({r!r}, {t!r})")
        res = res if isinstance(res, tuple) else (res, None)
        check(f"parse {r} '{t}' rejected ({res[1]})", res[0] is None and bool(res[1]))
    check("VHF parse says there is no VHF AM radio", "no VHF AM radio" in ev("select(2, M.parse('VHF', '121.5'))"))
    for r, hz, want in [("UHF", 251000000, "251.000 MHz"), ("UHF", 3, "channel 3"), ("FM", 41300000, "41.300 MHz"),
                        ("ADF", 305000, "305 kHz"), ("ADF", 395500, "395.5 kHz")]:
        check(f"format {r} {hz} -> '{want}'", ev(f"M.format({r!r}, {hz})") == want)
    check("SETS order", list(ev("M.SETS").values()) == ["UHF", "FM", "ADF"])
    check("labels UHF / FM / ADF", [ev(f"M.label('{k}')") for k in ["UHF", "FM", "ADF"]] == ["UHF", "FM", "ADF"])
    check("norm aliases", [ev(f"M.norm('{k}')") for k in ["com1", "ARC-51", "an/arc-51", "COM2", "arc54", "ARC-83", "VHF", "VOR"]] ==
          ["UHF", "UHF", "UHF", "FM", "FM", "ADF", None, None])

    print("== 2. Read / decode / isOn")
    fresh()
    check("UHF reads the preset 250.000 (get_frequency of COM1)", ev("M.read('UHF')") == (250000000, "get_frequency"))
    check("UHF decode unknown in PRESET before the channel is read", ev("M.readDecoded('UHF')") is None)
    check("UHF channel() = 1 in PRESET", ev("M.channel('UHF')") == 1)
    ex("SIM.u.sel2 = 0")
    check("UHF dials decode 251.000 (tens 3/18 = 25, 1 MHz, 0)", ev("M.readDecoded('UHF')") == 251000000)
    ex("SIM.u.t1 = 17/18; SIM.u.t2 = 0.9; SIM.u.t3 = 0.95")
    check("UHF dials decode 399.950", ev("M.readDecoded('UHF')") == 399950000)
    check("UHF off (function OFF)", ev("M.isOn('UHF')") is False)
    ex("SIM.u.sel1 = 0.6666")
    check("UHF on at T/R+G with battery", ev("M.isOn('UHF')") is True)
    ex("SIM.elec.bat = 0; SIM.elec.gen = 0")
    check("UHF off with battery and generator off", ev("M.isOn('UHF')") is False)
    ex("EXPORT.list_cockpit_params = function() return 'BATTERY_VOLTAGE:24.0\\nDC_POWER_AVAIL:1.000000\\nX:0' end")
    check("DC_POWER_AVAIL parameter wins over the switches", ev("M.isOn('UHF')") is True)
    ex("EXPORT.list_cockpit_params = function() error('no params here') end")
    check("list_cockpit_params throwing: falls back to the switches", ev("M.isOn('UHF')") is False)
    ex("SIM.f.mc = 41; SIM.f.dmc = 35; SIM.T = SIM.T + 0.2; SIM.sample()")
    check("FM reads 41.350 (COM2)", first(ev("M.read('FM')")) == 41350000)
    check("FM drums 328-331 decode 41.350", ev("M.readDecoded('FM')") == 41350000)
    check("FM off (mode OFF)", ev("M.isOn('FM')") is False)
    ex("SIM.f.mode = 0.66")
    check("FM off at RETRAN (only T/R powers it)", ev("M.isOn('FM')") is False)
    check("ADF decode band 1, p 0.0666 = 430 kHz", abs(ev("M.readDecoded('ADF')") - 429970) < 1)
    check("ADF read from the arguments", ev("M.read('ADF')")[1] == "cockpit arguments")
    check("ADF off (function OFF)", ev("M.isOn('ADF')") is False)
    ex("SIM.throw = true")
    check("get_frequency throwing: no crash, decoded instead", ev("M.read('FM')") == (41350000, "cockpit arguments"))
    ex("SIM.throw = false")

    print("== 3. UHF from OFF and PRESET to 263.000, lag 0.5 s")
    fresh("SIM.lag = 0.5")
    check("tune accepted", ev("tune('UHF', '263', 'Kutaisi')") is True)
    check("busy('UHF') / busy('COM1') / busy()", ev("M.busy('UHF')") and ev("M.busy('COM1')") and ev("M.busy()") and not ev("M.busy('FM')"))
    done = ev("runUntilIdle(60)")
    c = cb()
    print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg)
    check("finished", done)
    check("UHF on 263.000", mhz("UHF") == 263000000)
    check("function T/R+G (0.6666), MANUAL", abs(ev("SIM.u.sel1") - 0.6666) < 1e-6 and ev("SIM.u.sel2") == 0.0)
    check("callback ok, 263000000, once", c.ok is True and c.hz == 263000000 and c.n == 1)
    check("'Copilot: UHF tuned to 263.000 MHz - Kutaisi'", any(m.startswith("Copilot: UHF tuned to 263.000 MHz - Kutaisi") for m in msgs()))
    check("all messages start with 'Copilot: '", prefixed())
    check("dials set by absolute value (10 MHz knob 4/18)", "ARC51:3241=0.2222" in list(ev("SIM.clicks").values()))
    check("no more than 6 ARC-51 actions", ev("count('ARC51:')") <= 6)
    check("status string", "263.000" in ev("M.status") and "263.000" in ev("M.statusOf.UHF"))
    ex("CB = {}"); ev("tune('UHF', 305.27e6)")
    check("305.270 between the 50 kHz steps: noted in the tuning message", any("between the 50 kHz steps" in m for m in msgs()))
    ev("runUntilIdle(60)")
    check("-> 305.250 (nearest step)", cb().ok and mhz("UHF") == 305250000)
    ex("CB = {}"); ev("tune('UHF', 399.95e6)"); ev("runUntilIdle(60)")
    check("399.950", cb().ok and mhz("UHF") == 399950000)
    ex("CB = {}"); ev("tune('UHF', 225e6)"); ev("runUntilIdle(60)")
    check("225.000", cb().ok and mhz("UHF") == 225000000)

    print("== 4. UHF function selector config and positions")
    fresh("CFG.radioUhfGuard = false")
    ev("tune('UHF', 251e6)"); ev("runUntilIdle(60)")
    check("radioUhfGuard = false: T/R 0.3333", cb().ok and abs(ev("SIM.u.sel1") - 0.3333) < 1e-6)
    fresh("SIM.u.sel1 = 0.3333; SIM.u.sel2 = 0; SIM.u.freq = 251e6")
    ev("tune('UHF', 252e6)"); ev("runUntilIdle(60)")
    check("already T/R: function selector left alone, nothing clicked on it", cb().ok and ev("count('ARC51:3240')") == 0)
    fresh("SIM.u.sel1 = 1.0")
    ev("tune('UHF', 251.5e6)"); ev("runUntilIdle(60)")
    check("ADF position (no power in the mod): moved to T/R+G", cb().ok and abs(ev("SIM.u.sel1") - 0.6666) < 1e-6 and mhz("UHF") == 251500000)

    print("== 5. UHF preset channels")
    fresh("SIM.u.sel1 = 0.6666; SIM.u.sel2 = 0; SIM.u.freq = 251e6")
    ev("tune('UHF', 'ch 2')"); done = ev("runUntilIdle(60)")
    c = cb()
    check("channel 2 -> PRESET, selector (2-1)/19, reads 264.000", done and c.ok and ev("SIM.u.sel2") == 1.0
          and abs(ev("SIM.u.ch") - 1 / 19) < 1e-6 and c.hz == 264000000)
    check("'UHF tuned to channel 2, 264.000 MHz'", any("UHF tuned to channel 2, 264.000 MHz" in m for m in msgs()))
    check("channel selector moved before PRESET (no lookup on the old channel)",
          [x for x in ev("SIM.clicks").values() if x.startswith("ARC51:")][:2] == ["ARC51:3236=0.0526", "ARC51:3239=1.0000"])
    check("channel 2 learnt", ev("M.learned.uhf[2]") == 264000000)
    check("decode on PRESET channel 2 = learnt 264.000", ev("M.readDecoded('UHF')") == 264000000)
    ex("CB = {}"); ev("tune('UHF', 3)"); ev("runUntilIdle(60)")
    check("number 3 = channel 3 = 243.000", cb().ok and mhz("UHF") == 243000000 and ev("M.channel('UHF')") == 3)
    ex("CB = {}"); ev("tune('UHF', 251e6)"); ev("runUntilIdle(60)")
    check("frequency again: back to MANUAL", cb().ok and ev("SIM.u.sel2") == 0.0 and mhz("UHF") == 251000000)
    fresh("SIM.u.sel1 = 0.6666; SIM.u.sel2 = 0; SIM.u.freq = 251e6")
    ev("tune('UHF', 'ch 9')"); ev("runUntilIdle(60)")
    check("channel without a preset: no crash in the module (the radio logs a Lua error)", cb().ok is not None and len(list(ev("SIM.errors").values())) >= 1)
    check("channel 9 still on the old 251.000: said so, not learnt", ev("M.learned.uhf[9]") is None
          and any("still reads 251.000 MHz - the channel may have no preset" in m for m in msgs()))
    ex("SIM.u.presets[4] = 251.0; CB = {}"); ev("tune('UHF', 'ch 4')"); ev("runUntilIdle(60)")
    check("channel 4 preset equal to the old reading: same note, not learnt (can't tell)", cb().ok and ev("M.learned.uhf[4]") is None)
    ex("CB = {}"); ev("tune('UHF', 'ch 2')"); ev("runUntilIdle(60)")
    check("channel 2 (different reading) learnt as usual", cb().ok and ev("M.learned.uhf[2]") == 264000000)

    print("== 6. No DC power: UHF won't come on, everything put back")
    fresh("SIM.elec.bat = 0; SIM.elec.gen = 0")
    ev("tune('UHF', 300e6)"); ev("runUntilIdle(60)")
    c = cb()
    check("failed with a power hint", c.ok is False and "power" in (c.msg or ""))
    check("function selector back OFF, mode PRESET kept, dials untouched", ev("SIM.u.sel1") == 0.0 and ev("SIM.u.sel2") == 1.0
          and abs(ev("SIM.u.t1") - 3 / 18) < 1e-9)
    check("failure message prefixed", prefixed() and any("couldn't tune the UHF" in m for m in msgs()))
    fresh("CFG.radioPowerOn = false")
    ev("tune('UHF', 300e6)"); ev("runUntilIdle(30)")
    check("radioPowerOn = false refuses to switch on", cb().ok is False and ev("SIM.u.sel1") == 0.0 and "radioPowerOn" in cb().msg)

    print("== 7. Stuck 1 MHz knob: fail, dials and selectors put back")
    fresh("SIM.u.stuck[3242] = true")
    ev("tune('UHF', 263e6)"); ev("runUntilIdle(60)")
    c = cb()
    check("failed on the 1 MHz knob", c.ok is False and "1 MHz knob" in (c.msg or ""))
    check("function OFF, PRESET, 10 MHz knob back on 3/18 again", ev("SIM.u.sel1") == 0.0 and ev("SIM.u.sel2") == 1.0
          and abs(ev("SIM.u.t1") - 3 / 18) < 1e-9)
    check("frequency back on the preset 250.000", mhz("UHF") == 250000000)

    print("== 8. FM from OFF 30.00 -> 41.30, lag 0.5 s")
    fresh("SIM.lag = 0.5")
    ev("tune('FM', '41.3', 'Kutaisi')")
    done = ev("runUntilIdle(120)")
    c = cb()
    print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg)
    check("finished ok on 41.300", done and c.ok is True and mhz("FM") == 41300000)
    check("mode T/R 0.33", abs(ev("SIM.f.mode") - 0.33) < 1e-6)
    check("11 megacycle clicks + 6 decimal clicks (no overshoot)", ev("count('ARC54:3231')") == 11 and ev("count('ARC54:3232')") == 6)
    check("'Copilot: FM tuned to 41.300 MHz - Kutaisi'", any(m.startswith("Copilot: FM tuned to 41.300 MHz - Kutaisi") for m in msgs()))
    check("lag logged", bool(logs("reading lag")))
    ex("CB = {}"); ev("tune('COM2', 69.95e6)"); ev("runUntilIdle(200)")
    check("69.950", cb().ok and mhz("FM") == 69950000)
    ex("CB = {}"); ev("tune('FM', 30e6)"); ev("runUntilIdle(200)")
    check("and back to 30.000", cb().ok and mhz("FM") == 30000000)
    fresh("SIM.f.mode = 0.33; SIM.f.sign = -1")
    ev("tune('FM', 35.5e6)"); ev("runUntilIdle(150)")
    check("knobs the other way: on 35.500, direction learnt", cb().ok and mhz("FM") == 35500000 and bool(logs("turns the other way")))
    fresh("SIM.f.mode = 0.66")
    ev("tune('FM', 31e6)"); ev("runUntilIdle(60)")
    check("RETRAN: moved to T/R", cb().ok and abs(ev("SIM.f.mode") - 0.33) < 1e-6)

    print("== 9. FM stuck decimal knob: tuned back")
    fresh("SIM.f.mode = 0.33; SIM.f.mc = 40; SIM.f.dmc = 10; SIM.f.stuck[3232] = true")
    ev("tune('FM', 45.55e6)"); ev("runUntilIdle(150)")
    c = cb()
    check("failed on the decimal knob", c.ok is False and "decimal knob" in (c.msg or ""))
    check(f"tuned back to 40.100 ({mhz('FM')})", mhz("FM") == 40100000)
    check("'put back on 40.100 MHz' in the reason", "put back on 40.100 MHz" in (c.msg or ""))

    print("== 10. FM without a COM2 reading: drums decoded")
    fresh("SIM.f.mode = 0.33; SIM.f.hasFreq = false")
    ev("tune('FM', 52.25e6)"); ev("runUntilIdle(150)")
    check("on 52.250 from the drum arguments", cb().ok and mhz("FM") == 52250000)

    print("== 11. ADF")
    fresh("SIM.lag = 0.3")
    ev("tune('ADF', '305', 'NDB KT')"); done = ev("runUntilIdle(60)")
    c = cb()
    f = mhz("ADF")
    print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg, f)
    check("finished ok within 1 kHz", done and c.ok is True and abs(f - 305000) <= 1000)
    check("function ADF 0.33, band 0 (190-400)", abs(ev("SIM.a.power") - 0.33) < 1e-6 and ev("SIM.a.band") == 0)
    check("'ADF tuned to 305 kHz - NDB KT'", any("ADF tuned to 305 kHz - NDB KT" in m for m in msgs()))
    check("v1.12: ADF status says the mod's homing is unreliable: " + ev("M.statusOf.ADF"),
          ev("M.statusOf.ADF") == "ADF 305 kHz (homing unreliable in the mod)")
    check("(the UHF status has no such note)", "homing" not in (ev("M.statusOf.UHF") or ""))
    check("a single tune step", ev("count('ARC83:3249')") == 1)
    ex("CB = {}"); ev("tune('ARC-83', 1035e3)"); ev("runUntilIdle(60)")
    check("1035 kHz: band 2", cb().ok and ev("SIM.a.band") == 2 and abs(mhz("ADF") - 1035000) <= 1000)
    ex("CB = {}"); ev("tune('ADF', 1799e3)"); ev("runUntilIdle(60)")
    check("1799 kHz", cb().ok and abs(mhz("ADF") - 1799000) <= 1000)
    fresh("SIM.a.power = 0.33; SIM.a.scale = 0.4")
    ev("tune('ADF', 700e3)"); ev("runUntilIdle(60)")
    check("tune control at another scale: converged, scale learnt", cb().ok and abs(mhz("ADF") - 700000) <= 1000
          and abs(ev("M.learned.adfScale") - 0.4) < 0.01)
    n = ev("count('ARC83:3249')")
    ex("CB = {}"); ev("tune('ADF', 520e3)"); ev("runUntilIdle(60)")
    check("next tune with the learnt scale: one step", cb().ok and ev("count('ARC83:3249')") - n == 1)
    fresh("SIM.a.power = 0.66")
    ev("tune('ADF', 400e3)"); ev("runUntilIdle(60)")
    check("ANT position (not working in the mod): moved to ADF; 400 kHz = band 1 start", cb().ok and abs(ev("SIM.a.power") - 0.33) < 1e-6
          and ev("SIM.a.band") == 1 and abs(mhz("ADF") - 400000) <= 1000)

    print("== 12. ADF stuck tune control: fail, band and tune setting put back")
    fresh("SIM.a.stuck = true")
    ev("tune('ADF', 1200e3)"); ev("runUntilIdle(60)")
    check("failed", cb().ok is False and "tune control" in (cb().msg or ""))
    check("band back to 1, function back OFF", ev("SIM.a.band") == 1 and ev("SIM.a.power") == 0.0)
    fresh("SIM.a.power = 0.33")
    ev("tune('ADF', 600e3)"); ev("frames(0.6)")
    p1 = ev("SIM.a.p")
    ex("SIM.a.stuckUp = true")
    ev("tune('ADF', 1790e3)"); ev("runUntilIdle(60)")
    check(f"replaced mid-way (setting {p1:.4f}), then stuck going up: failed", abs(p1 - 0.0666) > 0.01 and cb().ok is False)
    check(f"tune setting back where the first job found it (0.0666, now {ev('SIM.a.p'):.4f}), band 1",
          abs(ev("SIM.a.p") - 0.0666) < 0.002 and ev("SIM.a.band") == 1)

    print("== 13. Range and device checks")
    fresh()
    check("UHF 220 refused (below 225)", ev("tune('UHF', 220e6)") is False and cb().ok is False and "range" in cb().msg)
    check("FM 70 refused", ev("tune('FM', 70e6)") is False)
    check("ADF 150 kHz refused", ev("tune('ADF', 150e3)") is False)
    check("UHF ch 21 refused", ev("tune('UHF', 'ch 21')") is False)
    check("VHF refused: no VHF AM radio", ev("tune('VHF', 121.5e6)") is False and "no VHF AM radio" in cb().msg)
    ex("SIM.nodev = true")
    check("no device: refused, OH-6A hint", ev("tune('UHF', 251e6)") is False and "OH-6A" in cb().msg)
    check("messages prefixed", prefixed())

    print("== 14. Pilot intercom selector")
    fresh()
    ev("M.setTransmit('UHF')"); ev("runUntilIdle(10)")
    check("UHF -> knob 0.666, communicator COM1", abs(ev("SIM.ic.knob") - 0.666) < 1e-6 and ev("SIM.ic.comm") == 13)
    check("'transmitting on the UHF'", "transmitting on the UHF" in msgs()[-1])
    ev("M.setTransmit('FM')"); ev("runUntilIdle(10)")
    check("FM -> 0.499, communicator COM2", abs(ev("SIM.ic.knob") - 0.499) < 1e-6 and ev("SIM.ic.comm") == 14)
    ex("CB = {}"); ev("M.setTransmit('FM', function(ok, h, m) CB = { ok = ok, msg = m } end)"); ev("runUntilIdle(10)")
    check("already on FM: no click, ok", cb().ok is True and ev("count('ICS:')") == 2)
    ev("M.setTransmit('ICS')"); ev("runUntilIdle(10)")
    check("ICS -> INT 0.332", abs(ev("SIM.ic.knob") - 0.332) < 1e-6)
    check("ADF refused: receive only", ev("M.setTransmit('ADF')") is False and "receive only" in msgs()[-1])
    check("VHF refused", ev("M.setTransmit('VHF')") is False and "no VHF AM radio" in msgs()[-1])
    check("unknown set refused", ev("M.setTransmit('VOR')") is False)
    check("messages prefixed", prefixed())

    print("== 15. A new request replaces the running one")
    fresh("SIM.lag = 0.3")
    ex("OLD = {}; M.tune('FM', 60e6, nil, function(ok, h, m) OLD = { ok = ok, msg = m } end)"); ev("frames(3.0)")
    check("first job is mid-way", ev("M.busy('FM')") is True)
    ev("tune('FM', 35e6)")
    check("old job told 'replaced'", ev("OLD.ok") is False and ev("OLD.msg") == "replaced by a new request")
    ev("runUntilIdle(150)")
    check("on 35.000, ok", cb().ok and mhz("FM") == 35000000)
    for d in (0.5, 1.1, 1.7, 2.3):
        fresh("SIM.lag = 0.5")
        ex("OLD = {}; M.tune('FM', 69.95e6, nil, function(ok, h, m) OLD = { ok = ok, msg = m } end)"); ev(f"frames({d})")
        ev("tune('FM', 30.05e6)"); ev("runUntilIdle(200)")
        check(f"FM replaced after {d} s with 0.5 s lag: on 30.050", cb().ok and mhz("FM") == 30050000 and ev("OLD.msg") == "replaced by a new request")
    fresh("SIM.lag = 0.3; SIM.u.stuck[3243] = true")
    ev("tune('UHF', 263.5e6)"); ev("frames(1.0)")
    ev("tune('UHF', 300.5e6)"); ev("runUntilIdle(60)")
    check("UHF replacement then failure: function OFF and PRESET as found before the first job",
          cb().ok is False and ev("SIM.u.sel1") == 0.0 and ev("SIM.u.sel2") == 1.0 and mhz("UHF") == 250000000)
    fresh("SIM.lag = 0.3")
    ev("tune('UHF', 263e6)"); ev("frames(0.9)")
    ev("tune('UHF', 'ch 3')"); ev("runUntilIdle(60)")
    check("UHF frequency job replaced by a channel job: on channel 3", cb().ok and ev("M.channel('UHF')") == 3 and mhz("UHF") == 243000000)
    ev("M.stop()")
    check("stop() with nothing running is harmless", not ev("M.busy()"))

    print("== 15b. FM reading lag that jumps (late readings): slow mode")
    bad = []
    for jump, by in ((0.7, 0.6), (1.1, 0.6), (0.9, 0.8)):
        for a in (69.95e6, 30.05e6):
            fresh(f"SIM.f.mode = 0.33; SIM.f.mc = 45; SIM.jump = {jump}; SIM.jumpBy = {by}")
            ev(f"tune('FM', {a})"); ev("runUntilIdle(400)")
            if not (cb().ok and mhz("FM") == a):
                bad.append((jump, by, a, cb().msg))
    check(f"FM with the lag jumping 0.6-0.8 s: on target {bad}", not bad)
    fresh("SIM.f.mode = 0.33; SIM.jump = 0.7; SIM.jumpBy = 0.6")
    ev("tune('FM', 69.95e6)"); ev("runUntilIdle(400)")
    check("slow mode logged", cb().ok and bool(logs("direction keeps changing - late readings?")))

    print("== 16. Device ids from ctx.devices")
    # the older mod of Toni's 25 Nov 2026 log: every radio one higher
    fresh("CTX.devices = { COM1 = 14, COM2 = 15, AN_ARC_51 = 16, AN_ARC_54 = 17, AN_ARC_83 = 18, "
          "INTERCOM = 19, INTERCOM_INTERFACE = 20 }; buildDevices(1)")
    check("devId reads ctx.devices", ev("M.devId('AN_ARC_51')") == 16 and ev("M.devId('COM1')") == 14)
    ev("tune('UHF', 251e6)"); ev("runUntilIdle(60)")
    check("UHF tuned on the moved ids", cb().ok and mhz("UHF") == 251000000)
    ex("CB = {}"); ev("tune('FM', 33e6)"); ev("runUntilIdle(150)")
    check("FM tuned on the moved ids", cb().ok and mhz("FM") == 33000000)
    ev("M.setTransmit('UHF')"); ev("runUntilIdle(10)")
    check("intercom on the moved id", abs(ev("SIM.ic.knob") - 0.666) < 1e-6)
    fresh("CTX.devices = { COM1 = 14 }")
    check("names missing from ctx.devices fall back to the 16 Dec 2026 ids", ev("M.devId('AN_ARC_54')") == 16
          and ev("M.devId('AN_ARC_83')") == 17 and ev("M.devId('INTERCOM_INTERFACE')") == 19)

    print("== 17. Airfields from the map's Radio.lua, tunedTo bits")
    fresh("SIM.u.sel1 = 0.6666; SIM.u.sel2 = 0; SIM.u.freq = 251e6; SIM.f.mode = 0.33")
    fq = ev("M.airfieldFreqs(22)")
    check("Kutaisi: UHF 263, FM 41.3 (VHF_LOW), VHF AM 134 listed", fq is not None and fq.uhf == 263000000 and fq.fm == 41300000 and fq.vhf == 134000000)
    check("tunedTo(22) = 0 before", ev("M.tunedTo(22)") == 0)
    ex("CB = {}"); ev("M.tuneAirfield('UHF', 22, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(60)")
    check("tuneAirfield UHF -> 263.000", cb().ok and mhz("UHF") == 263000000)
    check("message 'Kutaisi UHF 263.000 MHz (FM 41.300 MHz, VHF AM 134.000 MHz)'",
          any("Kutaisi UHF 263.000 MHz (FM 41.300 MHz, VHF AM 134.000 MHz)" in m for m in msgs()))
    check("tunedTo(22) = 2", ev("M.tunedTo(22)") == 2)
    ex("CB = {}"); ev("M.tuneAirfield('FM', 22, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(150)")
    check("tuneAirfield FM -> 41.300", cb().ok and mhz("FM") == 41300000)
    check("tunedTo(22) = 2 + 4 = 6", ev("M.tunedTo(22)") == 6)
    ex("SIM.f.mode = 0")
    check("FM switched off: tunedTo(22) = 2", ev("M.tunedTo(22)") == 2)
    check("tuneAirfield VHF refused: no VHF AM radio, frequencies listed",
          ev("M.tuneAirfield('VHF', 22)") is False and "no VHF AM radio" in msgs()[-1] and "VHF AM 134.000" in msgs()[-1])
    check("tuneAirfield ADF refused", ev("M.tuneAirfield('ADF', 22)") is False)
    ex("CB = {}")
    check("Senaki has no UHF: refused, FM listed", ev("M.tuneAirfield('UHF', 23, nil, function(ok, h, m) CB = { ok = ok, msg = m } end)") is False
          and cb().ok is False and "FM 40.300" in cb().msg)
    check("tunedTo(24) = 9 (HF only)", ev("M.tunedTo(24)") == 9)
    check("tunedTo(99) = 9 (unknown)", ev("M.tunedTo(99)") == 9)
    check("airfield 25: VHF 152 listed as VHF AM, UHF 251.025 kept", ev("M.airfieldFreqs(25).uhf") == 251025000)
    ex("CB = {}"); ev("M.tuneAirfield('UHF', 25, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(60)")
    check("251.025 -> nearest 50 kHz step 251.050, tunedTo(25) = 0 (25 kHz off)", cb().ok and mhz("UHF") == 251050000 and ev("M.tunedTo(25)") == 0)
    check("messages prefixed", prefixed())

    print("== 17b. v1.29: spoken read-back once a crew tuning is confirmed")
    VSETUP = ("VOICE = {}; DOWN = false; CTX.voice = function(l) VOICE[#VOICE + 1] = type(l) == 'table' and table.concat(l, ' ') or l end; "
              "CTX.down = function() return DOWN end")
    def voices(): return list(ev("VOICE").values())
    fresh(); ex(VSETUP)
    ev("tune('UHF', '263', 'Kutaisi')"); ex("frames(0.5)")
    check("nothing spoken while the dials turn", voices() == [])
    ev("runUntilIdle(60)")
    check("UHF 263.000: one read-back radio_tuned_to 2 6 3 decimal 0 0", cb().ok and voices() == ["radio_tuned_to.ogg d_2.ogg d_6.ogg d_3.ogg decimal.ogg d_0.ogg d_0.ogg"])
    check("text line kept", any(m.startswith("Copilot: UHF tuned to 263.000 MHz - Kutaisi") for m in msgs()))
    fresh(); ex(VSETUP)
    ev("tune('FM', 45.55e6)"); ev("runUntilIdle(150)")
    check("FM 45.55: radio_tuned_to 4 5 decimal 5 5", cb().ok and voices() == ["radio_tuned_to.ogg d_4.ogg d_5.ogg decimal.ogg d_5.ogg d_5.ogg"])
    fresh(); ex(VSETUP)
    ev("tune('ADF', '305', 'NDB KT')"); ev("runUntilIdle(60)")
    check("ADF 305 kHz: adf_tuned_to 3 0 5 kilohertz", cb().ok and voices() == ["adf_tuned_to.ogg d_3.ogg d_0.ogg d_5.ogg kilohertz.ogg"])
    fresh("SIM.u.sel1 = 0.6666; SIM.u.sel2 = 0; SIM.u.freq = 251e6"); ex(VSETUP)
    ev("tune('UHF', 'ch 2')"); ev("runUntilIdle(60)")
    check("UHF channel 2: read back as its frequency 264.00", cb().ok and voices() == ["radio_tuned_to.ogg d_2.ogg d_6.ogg d_4.ogg decimal.ogg d_0.ogg d_0.ogg"])
    ex("VOICE = {}"); ev("tune('UHF', 'ch 9')"); ev("runUntilIdle(60)")
    check("channel that may have no preset (old reading): no read-back", voices() == [])
    fresh("SIM.elec.bat = 0; SIM.elec.gen = 0"); ex(VSETUP)
    ev("tune('UHF', 300e6)"); ev("runUntilIdle(60)")
    check("tuning failed (no DC power): no read-back", cb().ok is False and voices() == [])
    fresh(); ex(VSETUP + "; DOWN = true")
    ev("tune('UHF', 263e6)"); ev("runUntilIdle(60)")
    check("stood down: tuned, text only, no read-back", cb().ok is True and voices() == [] and bool(logs("stood down - no read-back")))
    fresh(); ex(VSETUP)
    ex("SIM.f.mc = 41; SIM.u.freq = 270e6; SIM.T = SIM.T + 0.2; SIM.sample(); frames(3)")
    check("pilot's own knob turns: no read-back", voices() == [])
    ex("CTX.voice = nil; CTX.down = nil")

    print("== 19. v1.35: ARC-83 when DCS mangles the outside click (Toni, 16 Dec 2026)")
    KEYS = "EXPORT.LoSetCommand = function(id) SIM.key(id) end"
    def nlist(t): return list(ev(t).values())
    def clicks83(cmd): return [c for c in nlist("SIM.clicks") if c.startswith("ARC83:%d" % cmd)]
    # (a) reproduced: only the click, which DCS ignores (switches) or mangles (tune)
    fresh("SIM.a.mangle = true")
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    check("stand-in (a), click only: function switch doesn't move, as in the log (0.00)",
          cb().ok is False and "function switch (ADF) didn't move" in cb().msg and ev("SIM.a.power") == 0.0)
    fresh("SIM.a.mangle = true; SIM.a.power = 0.33; SIM.a.powerPos = 0.33; SIM.a.isOn = true; SIM.a.p = 0.0806")
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    check("stand-in (a), click only: band switch doesn't move (band 1 -> 0)", cb().ok is False
          and "band switch doesn't move" in cb().msg and ev("SIM.a.band") == 1)
    fresh("SIM.a.mangle = true; SIM.a.power = 0.33; SIM.a.powerPos = 0.33; SIM.a.isOn = true; "
          "SIM.a.band = 0; SIM.a.bandArg = 0; SIM.a.p = 0.1462; SIM.sample()")
    p_moves = []
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    check("stand-in (a), click only: the tune doesn't converge from 220.7 kHz, setting put back",
          cb().ok is False and abs(mhz("ADF") - 350000) > 1000 and abs(ev("SIM.a.p") - 0.1462) < 0.02)
    check("stand-in (a): a wrong-way move isn't learnt as a scale", ev("M.learned.adfScale") is None
          and bool(logs("tune control doesn't follow the performClickableAction")))

    # the layered methods: keyboard commands and SetCommand present
    fresh("SIM.a.mangle = true; SIM.hasSet = true; " + KEYS)
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    f = mhz("ADF")
    check(f"cold set (knob OFF, device at LOOP): on by keyboard, band 1 -> 0, 350 kHz ({f:.0f})", cb().ok and abs(f - 350000) <= 1000)
    check("power on: knob at ADF (arg 64 1/3) and the device on (is_on)", abs(ev("SIM.a.power") - 1 / 3) < 0.01 and ev("SIM.a.isOn") is True)
    check("power by mode up / down keys 10110 / 10111 (LOOP first, then down twice)", nlist("SIM.keys")[:3] == [10110, 10111, 10111])
    check("band by band-down key 10113, knob on band 0 (arg 66 = 0)", 10113 in nlist("SIM.keys") and ev("SIM.a.bandArg") == 0.0)
    check("tune by SetCommand 3249, no tune click", any(x.startswith("ARC83:3249") for x in nlist("SIM.sets")) and not clicks83(3249))
    check("logged which method worked", bool(logs("function switch (ADF) follows the keyboard command"))
          and bool(logs("band switch follows the keyboard command")) and bool(logs("tune control follows the SetCommand")))
    check("methods remembered", ev("M.learned.adf.power") == "key" and ev("M.learned.adf.band") == "key" and ev("M.learned.adf.tune") == "set")
    ex("CB = {}; SIM.keys = {}"); ev("tune('ADF', 1035e3)"); ev("runUntilIdle(60)")
    check("band up 0 -> 2 by two band-up keys, 1035 kHz", cb().ok and ev("SIM.a.band") == 2 and nlist("SIM.keys") == [10112, 10112]
          and abs(mhz("ADF") - 1035000) <= 1000)
    ex("CB = {}; SIM.keys = {}"); ev("tune('ADF', 305e3)"); ev("runUntilIdle(60)")
    check("band down 2 -> 0 by two band-down keys, 305 kHz", cb().ok and ev("SIM.a.band") == 0 and nlist("SIM.keys") == [10113, 10113]
          and abs(mhz("ADF") - 305000) <= 1000)

    # Toni's third try: on, band 0, 220.7 kHz -> 350 kHz
    fresh("SIM.a.mangle = true; SIM.hasSet = true; " + KEYS + "; SIM.a.power = 0.33; SIM.a.powerPos = 0.33; SIM.a.isOn = true; "
          "SIM.a.band = 0; SIM.a.bandArg = 0; SIM.a.p = 0.1462; SIM.sample()")
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    tunes = len([x for x in nlist("SIM.sets") if x.startswith("ARC83:3249")])
    check(f"220.7 -> 350 kHz by SetCommand in {tunes} tune step(s), no keys, no clicks", cb().ok and abs(mhz("ADF") - 350000) <= 1000
          and tunes <= 2 and nlist("SIM.keys") == [] and not clicks83(3249))

    # no keyboard commands: SetCommand, the knob doesn't follow (mangled click)
    fresh("SIM.a.mangle = true; SIM.hasSet = true")
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    check("no LoSetCommand: power by SetCommand, knob still OFF - taken as on; band by SetCommand; 350 kHz",
          cb().ok and ev("SIM.a.isOn") is True and ev("SIM.a.power") == 0.0 and ev("SIM.a.band") == 0
          and abs(mhz("ADF") - 350000) <= 1000 and bool(logs("taken as on")))
    check("isOn: unknown (not off) while the knob doesn't show it", ev("M.isOn('ADF')") is None)
    ex("CB = {}"); ev("tune('ADF', 600e3)"); ev("runUntilIdle(60)")
    check("next job: not switched again, band 0 -> 1 by SetCommand, 600 kHz", cb().ok and ev("SIM.a.band") == 1
          and abs(mhz("ADF") - 600000) <= 1000 and bool(logs("function switch (ADF) ok")))
    ex("CB = {}; SIM.a.stuck = true"); ev("tune('ADF', 1200e3)"); ev("runUntilIdle(60)")
    check("stuck tune: fails, band put back to 1 by SetCommand", cb().ok is False and ev("SIM.a.band") == 1)

    # keyboard only for the tune (no SetCommand, mangled click): coarse 0.025 steps
    fresh("SIM.a.mangle = true; " + KEYS + "; SIM.a.power = 0.33; SIM.a.powerPos = 0.33; SIM.a.isOn = true; "
          "SIM.a.band = 0; SIM.a.bandArg = 0; SIM.a.p = 0.1462; SIM.sample()")
    ex("M.learned.adf.tune = 'key'"); ev("tune('ADF', 350e3)"); ev("runUntilIdle(90)")
    check("keyboard tune (learnt first): 25 tune-up keys, then 352 kHz is the closest step (0.025 = 5.25 kHz)",
          nlist("SIM.keys")[:25] == [10114] * 25 and bool(logs("keyboard tune steps (0.025) can't get closer than 352.0 kHz")))
    check("then SetCommand missing, the click mangled: fails, setting put back by keys (within one step)",
          cb().ok is False and abs(ev("SIM.a.p") - 0.1462) < 0.013 and bool(logs("tune setting put back")))
    fresh("SIM.a.mangle = true; " + KEYS + "; SIM.a.power = 0.33; SIM.a.powerPos = 0.33; SIM.a.isOn = true; "
          "SIM.a.band = 0; SIM.a.bandArg = 0; SIM.a.p = 0.1462; SIM.sample(); CFG.radioAdfToleranceHz = 3000")
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(90)")
    check(f"keyboard tune only, tolerance 3 kHz: on {mhz('ADF'):.0f}", cb().ok and abs(mhz("ADF") - 350000) <= 3000
          and ev("M.learned.adf.tune") == "key")

    # without the mangling (25 Nov 2026 behaviour) the SetCommand path is as exact
    fresh("SIM.hasSet = true; " + KEYS + "; SIM.a.power = 0.33; SIM.a.powerPos = 0.33; SIM.a.isOn = true")
    ev("tune('ADF', 500e3)"); ev("runUntilIdle(60)")
    check("plain mod: 430 -> 500 kHz in one SetCommand step", cb().ok and abs(mhz("ADF") - 500000) <= 1000
          and len([x for x in nlist("SIM.sets") if x.startswith("ARC83:3249")]) == 1)
    ev("M.missionStart()")
    check("missionStart forgets the ARC-83 methods", ev("M.learned.adf.tune") is None)

    print("== 20. v1.35: device ids and command numbers from the installed mod (OH6ModDefs.lua)")
    DEFS = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "OH-6A", "Radio", "OH6ModDefs.lua")
    dsrc = open(DEFS).read()
    check("OH6ModDefs compiles with Lua 5.1, ASCII only", ev("loadstring")(dsrc) is not None and all(ord(ch) < 128 for ch in dsrc))
    wd = tmp + "/Saved Games/DCS"
    scripts = wd + "/Mods/aircraft/OH-6A/Cockpit/Scripts"
    os.makedirs(scripts)
    # the 16 Dec 2026 layout (dcs.log "lua state still active"), counter() as in the mod
    names = ["GNS430", "WEAPON_SYSTEM", "GNS430_Radio", "BASIC_INDICATORS", "ENGINE_INTERFACE", "FUEL_INTERFACE",
             "LIGHT_INTERFACE", "GUNSIGHT", "COMPASS", "GUNNER", "SPECIAL_GEAR", "DOORS", "COM1", "COM2", "AN_ARC_51",
             "AN_ARC_54", "AN_ARC_83", "INTERCOM", "INTERCOM_INTERFACE"]
    open(scripts + "/devices.lua", "w").write("local count = 0\r\nlocal function counter()\r\n\tcount = count + 1\r\n\treturn count\r\nend\r\n"
        "devices = {}\r\n" + "".join('devices["%s"] = counter()\r\n' % n for n in names))
    # command_defs: one more key before the ARC-83 ones (Keys +1), device_commands as in the old mod
    keys = ["K%d" % i for i in range(110)] + ["anarc_83_mode_up", "anarc_83_mode_down", "anarc_83_band_up", "anarc_83_band_down",
            "anarc_83_tune_up", "anarc_83_tune_down"]
    dcs = ["c%d" % i for i in range(16)] + ["intercom_knob2select"] + ["c%d" % i for i in range(17, 30)] + \
          ["anarc54_tune1", "anarc54_tune2", "c32", "c33", "anarc54_mode", "anarc51_channel", "c36", "c37", "anarc51_selector2",
           "anarc51_selector1", "anarc51_tune1", "anarc51_tune2", "anarc51_tune3", "anarc83_loop", "anarc83_switch",
           "anarc83_power", "anarc83_gain", "anarc83_band", "anarc83_tune"]
    open(scripts + "/command_defs.lua", "w").write("local function counter()\n\tcount = count + 1\n\treturn count\nend\ncount = 10000\n"
        "Keys = {\n" + "".join("\t%s = counter(),\n" % k for k in keys) + "}\ncount = 3200\ndevice_commands = {\n"
        + "".join("\t%s = counter(),\n" % k for k in dcs) + "}\n")
    G.pyisfile = lambda q: os.path.isfile(q.replace("\\", "/"))
    G.pylist = lambda q: lua.table(*sorted(os.listdir(q.replace("\\", "/")))) if os.path.isdir(q.replace("\\", "/")) else lua.table()
    ex('LFS = { attributes = function(q, m) if pyisfile(q) then return "file" end return nil end, '
       'dir = function(q) local t, i = pylist(q), 0; return function() i = i + 1; return t[i] end end }')
    G.DEFS = DEFS
    G.WD = wd.replace("/", "\\") 
    ex("MD = dofile(DEFS)({ lfs = LFS, writedir = WD, installDir = function() return INST end, config = {} })")
    check("devices.lua found under Saved Games\\DCS\\Mods\\aircraft\\OH-6A\\Cockpit\\Scripts", ev("MD.dir") is not None
          and ev("MD.dir").endswith("Cockpit\\Scripts\\"))
    check("device ids read: AN_ARC_83 17, AN_ARC_51 15, COM1 13, INTERCOM_INTERFACE 19, GNS430 1",
          [ev("MD.devices.%s" % k) for k in ["AN_ARC_83", "AN_ARC_51", "COM1", "INTERCOM_INTERFACE", "GNS430"]] == [17, 15, 13, 19, 1])
    check("Keys read (shifted: mode up 10111, tune down 10116), device_commands from the file: anarc83_power 3246, intercom 3217",
          ev("MD.keys.anarc_83_mode_up") == 10111 and ev("MD.keys.anarc_83_tune_down") == 10116
          and ev("MD.commands.anarc83_power") == 3246 and ev("MD.commands.intercom_knob2select") == 3217)
    check("note for the log", "device ids" in ev("MD.note") and "commands from command_defs.lua" in ev("MD.note"))
    # the radios on those tables: the shifted keys are the ones sent
    fresh("SIM.a.mangle = true; SIM.hasSet = true; SIM.keyShift = 1; " + KEYS + "; CTX.keys = MD.keys; CTX.commands = MD.commands; "
          "CTX.devices = MD.devices")
    check("radio module uses the mod's numbers", ev("M.keyOf('anarc_83_band_down')") == 10114 and ev("M.cmdOf('anarc83_tune')") == 3249
          and ev("M.devId('AN_ARC_83')") == 17)
    ev("tune('ADF', 350e3)"); ev("runUntilIdle(60)")
    check("ADF tuned with the mod's key numbers (mode up 10111, band down 10114)", cb().ok and abs(mhz("ADF") - 350000) <= 1000
          and 10111 in nlist("SIM.keys") and 10114 in nlist("SIM.keys"))
    ex("CTX.keys = nil; CTX.commands = nil; SIM.keyShift = 0")
    # another folder name, found by its devices.lua
    os.rename(wd + "/Mods/aircraft/OH-6A", wd + "/Mods/aircraft/OH-6A Cayuse")
    os.makedirs(wd + "/Mods/aircraft/Other")
    ex("MD = dofile(DEFS)({ lfs = LFS, writedir = WD, config = {} })")
    check("other folder name: found by its devices.lua listing AN_ARC_83", ev("MD.devices") is not None and "OH-6A Cayuse" in ev("MD.dir"))
    ex("MD = dofile(DEFS)({ lfs = LFS, writedir = WD, config = { oh6ModFolder = WD .. [[\\Mods\\aircraft\\OH-6A Cayuse]] } })")
    check("config oh6ModFolder", ev("MD.devices.AN_ARC_83") == 17)
    open(wd + "/Mods/aircraft/OH-6A Cayuse/Cockpit/Scripts/devices.lua", "w").write("devices = {\n[\"AN_ARC_83\"] = this is not lua\n")
    ex("MD = dofile(DEFS)({ lfs = LFS, writedir = WD, config = {} })")
    check("a devices.lua that won't run: no ids, no error", ev("MD.devices") is None and "no device ids" in ev("MD.note"))
    ex("MD = dofile(DEFS)({ lfs = LFS, writedir = WD .. [[\\nowhere]], config = {} })")
    check("no mod folder: built-in ids, said so", ev("MD.devices") is None and "not found" in ev("MD.note"))
    check("the mod's files don't touch the hooks' globals (devices, Keys, device_commands)",
          ev("devices") is None and ev("Keys") is None and ev("device_commands") is None)

    print("== 18. Mission start / stop")
    ev("tune('UHF', 251e6)")
    ev("M.missionStop()")
    check("missionStop stops jobs and clears status", not ev("M.busy()") and ev("M.status") == "")
    ex("M.learned.uhf[2] = 264000000")
    ev("M.missionStart()")
    check("missionStart forgets the UHF presets", ev("M.learned.uhf[2]") is None)
    ex("SIM.T = SIM.T + 1; M.frame()")
    check("frame() with nothing to do is harmless", True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print()
print("ALL PASS" if ok_all else "SOME FAILED")
sys.exit(0 if ok_all else 1)
