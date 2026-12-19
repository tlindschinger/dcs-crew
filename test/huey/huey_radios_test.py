# Offline test for HueyCrew Radio/HueyRadios.lua v0.03 (v0.02 checks kept).
# Stand-ins only, not DCS. Self-contained: python3 + lupa (pip install lupa).
# Simulated sets follow the UH-1H clickabledata.lua semantics as the module
# assumes them (TUMB = absolute position, relative LEV = +-0.1 per detent),
# with a get_frequency readout that updates every 0.2 s (device_timer_dt)
# plus an optional extra lag, sets that start off / in the wrong mode, no
# electrical power, knobs that turn the other way, a stuck knob, a stiff
# ADF dial (dial end), a band switch wired differently, and a terrain
# Radio.lua in the DCS format.
import os, sys, tempfile
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "UH-1H", "Radio", "HueyRadios.lua")

ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    if not cond:
        ok_all = False

SIM = r'''
LOG, MSG, CB = {}, {}, {}
CFG = {}
SIM = { T = 0, lag = 0, elec = true, nodev = false, throw = false, nextSample = 0, clicks = {} }
local function near(a, b) return math.abs(a - b) < 0.03 end
local function clamp(x, a, b) if x < a then return a elseif x > b then return b end return x end
local function detents(v) local n = v / 0.1; return n >= 0 and math.floor(n + 0.5) or -math.floor(-n + 0.5) end
local function wrap(x, a, b) local n = b - a + 1; return a + ((x - a) % n) end
local function digit(x) return math.floor(x * 10 + 0.5) % 10 end

-- ADF scale, ADF_ARN_83.lua, x10 kHz
local ADFTAB = {
  { {0.0, 190e3}, {0.026, 195e3}, {0.05, 200e3}, {0.076, 210e3}, {0.55, 400e3} },
  { {0.0, 400e3}, {0.027, 410e3}, {0.054, 420e3}, {0.083, 425e3}, {0.111, 450e3}, {0.55, 850e3} },
  { {0.0, 850e3}, {0.027, 875e3}, {0.056, 900e3}, {0.083, 950e3}, {0.55, 1800e3} } }
local function interp(tab, x)
  if x <= tab[1][1] then return tab[1][2] end
  for i = 2, #tab do if x <= tab[i][1] then local a, b = tab[i-1], tab[i]; return a[2] + (b[2]-a[2]) * (x-a[1]) / (b[1]-a[1]) end end
  return tab[#tab][2]
end

function SIM.reset()
  SIM.vhf = { pwrArg = 0.85, onValue = 1.0, mhz = 118, khz = 0, sign = 1, ksign = 1, wrap = false, stuck = false }
  SIM.uhf = { fn = 0.0, mode = 0.0, preset = 251e6, tens = 30, ones = 0, fifty = 0, sign = -1, modeStuck = false }
  SIM.fm  = { mode = 0.0, w = {0.3, 0.0, 0.0, 0.0}, ignore = false }
  SIM.vor = { pwr = 0.8, mhz = 108, frac = 0, sign = -1 }
  SIM.adf = { mode = 0.0, band = 0, pos = 0.2, k = 1.0, pmax = 0.55, map = { [-1] = 1, [0] = 2, [1] = 3 }, hasFreq = true }
  SIM.ics = { [23] = 0, [24] = 0, [25] = 0, [26] = 0, [27] = 1, [28] = 0, [30] = 0.1 }
  SIM.hist = { VHF = {}, UHF = {}, FM = {}, VOR = {}, ADF = {} }
  SIM.clicks = {}
  SIM.lag, SIM.elec, SIM.nodev, SIM.throw = 0, true, false, false
  SIM.jump, SIM.jumpBy = nil, 0
  SIM.nextSample = SIM.T
  SIM.sample()
end

function SIM.freq(set)
  if set == "VHF" then return SIM.vhf.mhz * 1e6 + SIM.vhf.khz * 25e3 end
  if set == "UHF" then
    local u = SIM.uhf
    if near(u.mode, 0.0) then return u.preset elseif near(u.mode, 0.2) then return 243e6 end
    return (u.tens * 10 + u.ones) * 1e6 + u.fifty * 50e3
  end
  if set == "FM" then
    local w = SIM.fm.w
    return (math.floor(w[1] * 10 + 0.5) * 10 + digit(w[2])) * 1e6 + digit(w[3]) * 1e5 + (w[4] > 0.05 and 5 or 0) * 1e4
  end
  if set == "VOR" then return SIM.vor.mhz * 1e6 + SIM.vor.frac * 50e3 end
  if set == "ADF" then return interp(ADFTAB[SIM.adf.map[SIM.adf.band]], SIM.adf.pos) + 3.7 end  -- not exact, like DCS
end
function SIM.uhfManual() local u = SIM.uhf; return (u.tens * 10 + u.ones) * 1e6 + u.fifty * 50e3 end

function SIM.on(set)
  if not SIM.elec then return false end
  if set == "VHF" then return near(SIM.vhf.pwrArg, SIM.vhf.onValue) end
  if set == "UHF" then return SIM.uhf.fn > 0.05 end
  if set == "FM" then return SIM.fm.mode > 0.05 end
  if set == "VOR" then return SIM.vor.pwr > 0.85 end
  if set == "ADF" then return SIM.adf.mode > 0.05 end
end

-- readout sampled every 0.2 s, returned SIM.lag s late
function SIM.sample()
  while SIM.T >= SIM.nextSample - 1e-9 do
    for set, h in pairs(SIM.hist) do
      h[#h + 1] = { t = SIM.nextSample, hz = SIM.freq(set) }
      if #h > 200 then table.remove(h, 1) end
    end
    SIM.nextSample = SIM.nextSample + 0.2
  end
end
function SIM.readout(set)
  local h = SIM.hist[set]
  local lag = SIM.lag
  -- jumping lag (v1.20 test): every other SIM.jump s the reading is SIM.jumpBy s older
  if SIM.jump and math.floor(SIM.T / SIM.jump) % 2 == 1 then lag = lag + SIM.jumpBy end
  for i = #h, 1, -1 do if h[i].t <= SIM.T - lag + 1e-9 then return h[i].hz end end
  return h[1] and h[1].hz or 0
end

local function radio(set, act)
  return {
    get_frequency = function(self)
      if SIM.throw then error("simulated DCS error") end
      if set == "ADF" and not SIM.adf.hasFreq then return 0 end
      return SIM.readout(set)
    end,
    is_on = function(self) return SIM.on(set) end,
    performClickableAction = function(self, cmd, v)
      SIM.clicks[#SIM.clicks + 1] = set .. ":" .. cmd .. "=" .. string.format("%.4f", v)
      act(cmd, v)
    end }
end

DEV = {}
DEV[20] = radio("VHF", function(cmd, v)
  local s = SIM.vhf
  if cmd == 3001 then s.pwrArg = v
  elseif cmd == 3004 and not s.stuck then
    local x = s.mhz + detents(v) * s.sign
    s.mhz = s.wrap and wrap(x, 116, 149) or clamp(x, 116, 149)
  elseif cmd == 3005 then
    local x = s.khz + detents(v) * s.ksign
    s.khz = s.wrap and wrap(x, 0, 39) or clamp(x, 0, 39)
  end end)
DEV[22] = radio("UHF", function(cmd, v)
  local s = SIM.uhf
  if cmd == 3006 then s.fn = v
  elseif cmd == 3005 then if not s.modeStuck then s.mode = v end
  elseif cmd == 3002 then s.tens = wrap(s.tens + detents(v) * s.sign, 22, 39)
  elseif cmd == 3003 then s.ones = wrap(s.ones + detents(v) * s.sign, 0, 9)
  elseif cmd == 3004 then s.fifty = wrap(s.fifty + detents(v) * s.sign, 0, 19)
  end end)
DEV[23] = radio("FM", function(cmd, v)
  local s = SIM.fm
  if cmd == 3007 then s.mode = v
  elseif cmd >= 3001 and cmd <= 3004 and not s.ignore then
    local lim = { {0.3, 0.7}, {0, 0.9}, {0, 0.9}, {0, 0.1} }
    local i = cmd - 3000
    s.w[i] = clamp(v, lim[i][1], lim[i][2])
  end end)
DEV[25] = radio("VOR", function(cmd, v)
  local s = SIM.vor
  if cmd == 3003 then s.pwr = v
  elseif cmd == 3001 then s.mhz = clamp(s.mhz + detents(v) * s.sign, 108, 126)
  elseif cmd == 3002 then s.frac = wrap(s.frac + detents(v) * s.sign, 0, 19)
  end end)
DEV[27] = radio("ADF", function(cmd, v)
  local s = SIM.adf
  if cmd == 3001 then s.mode = v
  elseif cmd == 3002 then s.band = math.floor(v + 0.5)
  elseif cmd == 3003 then s.pos = clamp(s.pos + v * s.k, 0, s.pmax)
  end end)
DEV[21] = { performClickableAction = function(self, cmd, v)
  SIM.clicks[#SIM.clicks + 1] = "ICS:" .. cmd .. "=" .. string.format("%.2f", v)
  local map = { [3001] = 23, [3002] = 24, [3003] = 25, [3004] = 26, [3005] = 27, [3006] = 28, [3008] = 30 }
  if map[cmd] then SIM.ics[map[cmd]] = v end end }

function ARG(n)
  local v, u, f, a = SIM.vhf, SIM.uhf, SIM.fm, SIM.adf
  if n == 5 then return v.pwrArg end
  if n == 1 then return math.floor(v.mhz / 10) % 10 / 10 end
  if n == 2 then return v.mhz % 10 / 10 end
  if n == 3 then return math.floor(v.khz * 25 / 100) / 10 end
  if n == 4 then return (v.khz * 25 % 100) / 100 end
  if n == 15 then return u.mode elseif n == 17 then return u.fn end
  if n >= 10 and n <= 14 then
    local hz = SIM.uhfManual()
    local mhz = math.floor(hz / 1e6)
    if n == 10 then return math.floor(mhz / 100) - 2 end
    if n == 11 then return math.floor(mhz / 10) % 10 / 10 end
    if n == 12 then return mhz % 10 / 10 end
    if n == 13 then return math.floor(hz % 1e6 / 1e5) / 10 end
    if n == 14 then return math.floor(hz % 1e5 / 1e4) / 10 end
  end
  if n >= 31 and n <= 34 then return f.w[n - 30] end
  if n == 35 then return f.mode end
  if n == 51 then return SIM.vor.pwr end
  if n >= 46 and n <= 50 then
    local hz = SIM.vor.mhz * 1e6 + SIM.vor.frac * 50e3
    local d = { math.floor(SIM.vor.mhz / 100), math.floor(SIM.vor.mhz / 10) % 10, SIM.vor.mhz % 10,
                math.floor(hz % 1e6 / 1e5), math.floor(hz % 1e5 / 1e4) }
    return d[n - 45] / 10
  end
  if n == 43 then return a.mode elseif n == 38 then return a.band elseif n == 45 then return a.pos end
  if SIM.ics[n] then return SIM.ics[n] end
  return 0
end

-- terrain files: the module builds Windows paths
local ioOpen, lf = io.open, loadfile
io.open = function(p, m) return ioOpen((p:gsub("\\", "/")), m) end
loadfile = function(p) return lf((p:gsub("\\", "/"))) end

CTX = { log = function(s) LOG[#LOG + 1] = s end, now = function() return SIM.T end, config = CFG,
        getDevice = function(id) if SIM.nodev then return nil end if id == 0 then return nil end return DEV[id] end,
        argument = function(n) return ARG(n) end,
        say = function(m, sec) MSG[#MSG + 1] = m end,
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
'''

RADIO_LUA = r'''-- stand-in for Mods\terrains\Caucasus\Radio.lua (same layout as DCS)
radio = {
	{radioId = 'airfield22_0'; role = {"ground", "tower", "approach"}; callsign = {{["common"] = {_("Kutaisi"), "Kutaisi"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 4250000.000000}; [UHF] = {MODULATIONTYPE_AM, 263000000.000000}; [VHF_HI] = {MODULATIONTYPE_AM, 134000000.000000}; [VHF_LOW] = {MODULATIONTYPE_AM, 41300000.000000}};};
	{radioId = 'airfield23_0'; role = {"ground", "tower", "approach"}; callsign = {{["common"] = {_("Senaki-Kolkhi"), "Senaki-Kolkhi"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 3850000.000000}; [VHF_HI] = {MODULATIONTYPE_AM, 132000000.000000}};};
	{radioId = 'airfield24_0'; role = {"tower"}; callsign = {{["common"] = {_("Nohf"), "Nohf"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 4000000.000000}};};
	{radioId = 'airfield25_0'; role = {"tower"}; callsign = {{["common"] = {_("Highvhf"), "Highvhf"}}}; frequency = {[VHF_HI] = {MODULATIONTYPE_AM, 152000000.000000}; [UHF] = {MODULATIONTYPE_AM, 250000000.000000}};};
	{radioId = 'beacon_x'; frequency = {[HF] = {MODULATIONTYPE_AM, 300000}}};
}
'''

inst = tempfile.mkdtemp() + "/DCS World"
os.makedirs(inst + "/Mods/terrains/Caucasus")
open(inst + "/Mods/terrains/Caucasus/Radio.lua", "w").write(RADIO_LUA)

lua = L.LuaRuntime(unpack_returned_tuples=True)
G = lua.globals()
G.MODULE = MODULE
G.INST = inst
G.THEATRE = "Caucasus"
lua.execute(SIM)
lua.execute("SIM.reset(); load()")

def ev(s): return lua.eval(s)
def ex(s): return lua.execute(s)
def msgs(): return list(ev("MSG").values())
def logs(s): return [l for l in ev("LOG").values() if s in l]
def cb(): return ev("CB")
def fresh(cfg=""):
    # readings resampled after cfg, so the history matches the set as cfg leaves it
    ex("SIM.reset(); MSG = {}; LOG = {}; CB = {}; for k in pairs(CFG) do CFG[k] = nil end " + cfg +
       "; for k in pairs(SIM.hist) do SIM.hist[k] = {} end; SIM.nextSample = SIM.T; SIM.sample(); load()")

# ------------------------------------------------------------------
print("== 1. Parse and format")
cases = [("VHF", "121.5", 121500000), ("VHF", "121500", 121500000), ("VHF", "121.5 MHz", 121500000),
         ("VHF", "121,525", 121525000), ("VHF", "121.51", 121500000), ("VHF", "149.975", 149975000),
         ("UHF", "243", 243000000), ("UHF", "305.25", 305250000), ("UHF", "225", 225000000),
         ("UHF", "399.95", 399950000), ("FM", "30.05", 30050000), ("FM", "75.95", 75950000),
         ("FM", "41300 kHz", 41300000), ("VOR", "113.9", 113900000), ("VOR", "108", 108000000),
         ("ADF", "305 kHz", 305000), ("ADF", "305", 305000), ("ADF", "0.305", 305000),
         ("ADF", "1750", 1750000), ("ADF", "395.5", 395500), ("AM", "118", 118000000), ("nav", "110.3", 110300000)]
for r, t, want in cases:
    got = ev(f"M.parse({r!r}, {t!r})")
    got = got[0] if isinstance(got, tuple) else got
    check(f"parse {r} '{t}' -> {want}", got == want)
for r, t in [("VHF", "243"), ("VHF", "150"), ("VHF", "115.975"), ("UHF", "400"), ("UHF", "121.5"), ("FM", "76"),
             ("FM", "29.9"), ("VOR", "118"), ("ADF", "180"), ("ADF", "1800 kHz"), ("VHF", "abc"), ("VHF", ""),
             ("VHF", "121.5 xx"), ("HF", "4250")]:
    res = ev(f"M.parse({r!r}, {t!r})")
    res = res if isinstance(res, tuple) else (res, None)
    check(f"parse {r} '{t}' rejected ({res[1]})", res[0] is None and bool(res[1]))
for r, hz, want in [("VHF", 121500000, "121.500 MHz"), ("UHF", 305250000, "305.25 MHz"), ("FM", 30050000, "30.05 MHz"),
                    ("VOR", 113900000, "113.90 MHz"), ("ADF", 305000, "305 kHz"), ("ADF", 395500, "395.5 kHz")]:
    check(f"format {r} {hz} -> '{want}'", ev(f"M.format({r!r}, {hz})") == want)
check("SETS order and labels", list(ev("M.SETS").values()) == ["VHF", "UHF", "FM", "VOR", "ADF"]
      and [ev(f"M.LABELS.{k}") for k in ["VHF", "UHF", "FM", "VOR", "ADF"]] == ["VHF AM", "UHF", "VHF FM", "VOR/LOC", "ADF"])

# ------------------------------------------------------------------
print("== 2. Read / isOn")
fresh()
check("VHF reads 118.000 (get_frequency)", ev("M.read('VHF')") == (118000000, "get_frequency"))
check("VHF off at start", ev("M.isOn('VHF')") is False)
check("UHF reads its preset 251.0 in PRESET mode", ev("M.read('UHF')")[0] == 251000000)
check("UHF drums decode the manual knobs 300.00", ev("M.readDecoded('UHF')") == 300000000)
check("VHF drums decode 118.000", ev("M.readDecoded('VHF')") == 118000000)
check("VOR drums decode 108.00", ev("M.readDecoded('VOR')") == 108000000)
check("FM wheels decode 30.00", ev("M.readDecoded('FM')") == 30000000)
check("ADF reads ~ 400-850 band dial 0.2", abs(ev("M.read('ADF')")[0] - ev("SIM.freq('ADF')")) < 20)
ex("SIM.adf.hasFreq = false")
r = ev("M.read('ADF')")
check(f"ADF falls back to the dial arguments ({r})", r[1] == "cockpit arguments" and abs(r[0] - ev("SIM.freq('ADF')")) < 50)
ex("SIM.throw = true")
check("get_frequency throwing: no crash, decoded instead", ev("M.read('VHF')") == (118000000, "cockpit arguments"))
ex("SIM.throw = false")

# ------------------------------------------------------------------
print("== 3. VHF AM from OFF, readout lag 0.5 s")
fresh("SIM.lag = 0.5")
check("tune accepted", ev("tune('VHF', '121.5', 'Kutaisi tower')") is True)
check("busy('VHF') / busy()", ev("M.busy('VHF')") and ev("M.busy()") and not ev("M.busy('UHF')"))
done = ev("runUntilIdle(90)")
c = cb()
print("    ", ev("SIM.T"), "s,", logs("on 121500000")[-1:], c.msg)
check("finished", done)
check("VHF on 121.500 and powered (1.0)", ev("SIM.freq('VHF')") == 121500000 and ev("SIM.vhf.pwrArg") == 1.0)
check("callback ok, 121500000", c.ok is True and c.hz == 121500000 and c.n == 1)
check("receiver 3 (arg 25) ON", ev("SIM.ics[25]") == 1.0)
check("'Copilot: VHF AM tuned to 121.500 MHz - Kutaisi tower' on screen", any(m.startswith("Copilot: VHF AM tuned to 121.500 MHz - Kutaisi tower") for m in msgs()))
check("all messages start with 'Copilot: '", all(m.startswith("Copilot: ") for m in msgs()))
check("lag logged", logs("reading lag"))
check("each click logged", len(logs("VHF: click")) >= 8)
check("status string", "121.500" in ev("M.status"))
check("no MHz overshoot (MHz knob clicks == 3)", len([x for x in ev("SIM.clicks").values() if x.startswith("VHF:3004")]) == 3)

print("== 4. VHF knobs turn the other way, wrap at the dial ends")
fresh("SIM.vhf.pwrArg = 1.0; SIM.vhf.sign = -1; SIM.vhf.ksign = -1; SIM.vhf.wrap = true; SIM.vhf.mhz = 116")
ev("tune('VHF', 149.975e6)")
done = ev("runUntilIdle(120)")
check(f"reversed + wrapping knobs: on 149.975 ({ev('SIM.freq(\"VHF\")')})", done and ev("SIM.freq('VHF')") == 149975000 and cb().ok)
check("direction learnt (logged)", logs("turns the other way"))
ex("CB = {}"); ev("tune('VHF', 116.0e6)"); ev("runUntilIdle(120)")
check("and back down to 116.000 with the learnt direction", ev("SIM.freq('VHF')") == 116000000 and cb().ok)

print("== 5. VHF power ON is 0.85, not 1.0 (is_on decides)")
fresh("SIM.vhf.onValue = 0.85; SIM.vhf.pwrArg = 1.0")
ev("tune('VHF', 127.0e6)"); ev("runUntilIdle(60)")
check("tried 1.0? no - current 1.0 is off, so 0.85 sent; tuned", cb().ok and ev("SIM.vhf.pwrArg") == 0.85 and ev("SIM.freq('VHF')") == 127000000)

print("== 6. No electrical power: VHF won't come on, switch put back")
fresh("SIM.elec = false")
ev("tune('VHF', 121.5e6)"); ev("runUntilIdle(60)")
c = cb()
print("    ", c.msg)
check("fails with a power message", c.ok is False and "electrical power" in c.msg)
check("power switch back at 0.85 (as found)", ev("SIM.vhf.pwrArg") == 0.85)
check("frequency untouched (118.000)", ev("SIM.freq('VHF')") == 118000000)
check("on-screen failure message", any("couldn't tune the VHF AM" in m for m in msgs()))

print("== 7. radioPowerOn = false: set off -> report, touch nothing")
fresh("CFG.radioPowerOn = false")
ev("tune('VHF', 121.5e6)"); ev("runUntilIdle(10)")
check("refused because off", cb().ok is False and "is off" in cb().msg)
check("no clicks sent", len(ev("SIM.clicks")) == 0)

print("== 8. VHF MHz knob stuck: fail, kHz put back, switches put back")
fresh("SIM.vhf.stuck = true; SIM.vhf.khz = 4")
ev("tune('VHF', 125.0e6)"); ev("runUntilIdle(120)")
c = cb()
print("    ", c.msg)
check("fails: MHz knob doesn't move", c.ok is False and "MHz knob doesn't move" in c.msg)
check("power switch back OFF (0.85), as found", ev("SIM.vhf.pwrArg") == 0.85)
check("frequency still 118.100 (as found)", ev("SIM.freq('VHF')") == 118100000)

print("== 9. UHF from OFF in PRESET: function T/R, mode MAN, knobs (reversed)")
fresh("SIM.lag = 0.3")
ev("tune('UHF', '305.25')")
done = ev("runUntilIdle(120)")
print("    ", logs("UHF: on")[-1:])
check("UHF reads 305.25", done and cb().ok and ev("SIM.freq('UHF')") == 305250000)
check("function T/R (0.1), mode MAN (0.1)", ev("SIM.uhf.fn") == 0.1 and ev("SIM.uhf.mode") == 0.1)
check("receiver 2 (arg 24) ON", ev("SIM.ics[24]") == 1.0)
ex("CB = {}"); ev("tune('UHF', 225e6)"); ev("runUntilIdle(120)")
check("225.00 (lower end)", cb().ok and ev("SIM.freq('UHF')") == 225000000)
ex("CB = {}"); ev("tune('UHF', 399.95e6)"); ev("runUntilIdle(120)")
check("399.95 (upper end)", cb().ok and ev("SIM.freq('UHF')") == 399950000)

print("== 10. UHF mode switch won't go to MAN: fail, function and mode put back")
fresh("SIM.uhf.modeStuck = true")
ev("tune('UHF', 243e6)"); ev("runUntilIdle(60)")
c = cb()
print("    ", c.msg)
check("fails: mode switch didn't move", c.ok is False and "mode switch" in c.msg)
check("function back OFF, mode PRESET", ev("SIM.uhf.fn") == 0.0 and ev("SIM.uhf.mode") == 0.0)

print("== 11. FM from OFF, wheels")
for hz in [30.05e6, 75.95e6, 41.3e6, 55.0e6]:
    fresh("SIM.lag = 0.4") if hz == 30.05e6 else ex("CB = {}")
    ev(f"tune('FM', {hz})"); ev("runUntilIdle(60)")
    check(f"FM {hz/1e6:.2f} -> {ev('SIM.freq(\"FM\")')/1e6:.2f}", cb().ok and ev("SIM.freq('FM')") == int(hz))
check("FM mode T/R (0.1), receiver 1 (arg 23) ON", ev("SIM.fm.mode") == 0.1 and ev("SIM.ics[23]") == 1.0)
fresh("SIM.fm.mode = 0.3")
ev("tune('FM', 40e6)"); ev("runUntilIdle(60)")
check("FM in HOME is left in HOME", cb().ok and ev("SIM.fm.mode") == 0.3)
fresh("SIM.fm.ignore = true; SIM.fm.w = {0.4, 0.2, 0.5, 0.1}")
ev("tune('FM', 30.0e6)"); ev("runUntilIdle(60)")
check("FM wheels not moving -> fail, mode put back OFF: " + str(cb().msg), cb().ok is False and ev("SIM.fm.mode") == 0.0)

print("== 12. VOR/LOC from OFF")
fresh("SIM.lag = 0.2")
ev("tune('VOR', '113.9')"); done = ev("runUntilIdle(90)")
check("VOR 113.90, power PWR 0.9", done and cb().ok and ev("SIM.freq('VOR')") == 113900000 and ev("SIM.vor.pwr") == 0.9)
check("NAV receiver (arg 28) ON", ev("SIM.ics[28]") == 1.0)
ex("CB = {}"); ev("tune('VOR', 108.1e6)"); ev("runUntilIdle(90)")
check("VOR 108.10 (localizer)", cb().ok and ev("SIM.freq('VOR')") == 108100000)

print("== 13. ADF from OFF, every band, reading lag")
fresh("SIM.lag = 0.4")
for hz in [305e3, 1200e3, 190e3, 1750e3, 850e3, 395.5e3, 620e3]:
    ex("CB = {}")
    ev(f"tune('ADF', {hz})"); done = ev("runUntilIdle(120)")
    f = ev("SIM.freq('ADF')")
    turns = logs("ADF: on")[-1:]
    check(f"ADF {hz/1e3:.1f} kHz -> {f/1e3:.2f} kHz {turns}", done and cb().ok and abs(f - hz) <= 400)
check("ADF mode ADF (0.1), NAV receiver on", ev("SIM.adf.mode") == 0.1 and ev("SIM.ics[28]") == 1.0)

print("== 14. ADF band switch wired differently (learnt), knob reversed")
fresh("SIM.adf.mode = 0.1; SIM.adf.map = { [-1] = 3, [0] = 2, [1] = 1 }; SIM.adf.k = -0.6")
ev("tune('ADF', 300e3)"); done = ev("runUntilIdle(120)")
print("    ", logs("learnt")[-2:])
check(f"300 kHz reached ({ev('SIM.freq(\"ADF\")')})", done and cb().ok and abs(ev("SIM.freq('ADF')") - 300e3) <= 400)
check("band position learnt", logs("learnt"))

print("== 15. ADF dial end (stiff dial): fail, put back on the old frequency and mode")
fresh("SIM.adf.band = -1; SIM.adf.pos = 0.1; SIM.adf.pmax = 0.3")
start = ev("SIM.freq('ADF')")
ev("tune('ADF', 395e3)"); ev("runUntilIdle(200)")
c = cb()
print("    ", c.msg)
check("fails at the dial end", c.ok is False and "dial" in c.msg)
check(f"back on {start:.0f} Hz ({ev('SIM.freq(\"ADF\")'):.0f})", abs(ev("SIM.freq('ADF')") - start) <= 400)
check("mode back OFF, band as found", ev("SIM.adf.mode") == 0.0 and ev("SIM.adf.band") == -1)
check("message says it was put back", "put back" in c.msg)

print("== 16. Out of range, unknown set, no device")
fresh()
check("VHF 151 MHz refused", ev("tune('VHF', 151e6)") is False and cb().ok is False and "outside" in cb().msg)
check("UHF '121.5' refused", ev("tune('UHF', '121.5')") is False)
check("unknown set refused", ev("tune('HF', 4e6)") is False)
check("no clicks sent", len(ev("SIM.clicks")) == 0)
ex("SIM.nodev = true")
check("no device -> refused, message", ev("tune('VHF', 121.5e6)") is False and any("can't reach" in m for m in msgs()))
ex("SIM.nodev = false")

print("== 17. New request replaces the running one")
fresh()
ex("CB1 = {}; M.tune('VHF', 140e6, 'first', function(ok, h, m) CB1 = {ok = ok, msg = m} end)")
ex("frames(2)")
ev("tune('VHF', 120e6, 'second')")
ev("runUntilIdle(120)")
check("first told 'replaced'", ev("CB1.ok") is False and "replaced" in ev("CB1.msg"))
check("second tuned 120.000", cb().ok and ev("SIM.freq('VHF')") == 120000000)
ex("CB = {}; M.tune('VHF', 140e6); frames(1); M.tune('UHF', 300e6); frames(0.5)")
check("two sets at once: both busy", ev("M.busy('VHF')") and ev("M.busy('UHF')"))
ev("runUntilIdle(120)")
check("both tuned", ev("SIM.freq('VHF')") == 140000000 and ev("SIM.freq('UHF')") == 300000000)
ex("M.tune('FM', 50e6); frames(0.5); M.missionStop()")
check("missionStop cancels", not ev("M.busy()"))

print("== 17b. Replaced with a click still in flight (v1.20: knob-direction mislearn fix from Mi8Radios)")
SETS17 = [("VHF", 149.975e6, 118e6, "SIM.vhf.pwrArg = 1.0"), ("UHF", 399.95e6, 225e6, "SIM.uhf.fn = 0.1; SIM.uhf.mode = 0.1"),
          ("VOR", 117.95e6, 108e6, "SIM.vor.pwr = 1.0")]
for set_, a, b, cfg in SETS17:
    bad = []
    for lag in (0.3, 0.5):
        for d in (0.5, 0.9, 1.1, 1.5, 1.7, 2.3, 3.1):
            fresh(f"SIM.lag = {lag}; {cfg}")
            ex(f"OLD = {{}}; M.tune('{set_}', {a}, nil, function(ok, h, m) OLD = {{ ok = ok, msg = m }} end)"); ev(f"frames({d})")
            ev(f"tune('{set_}', {b})"); ev("runUntilIdle(200)")
            if not (cb().ok and ev(f"SIM.freq('{set_}')") == b and ev("OLD.msg") == "replaced by a new request"
                    and not logs("turns the other way")):
                bad.append((lag, d, cb().msg))
    check(f"{set_}: replaced after 0.5-3.1 s with 0.3 / 0.5 s lag: always on target, no direction mislearnt {bad}", not bad)
fresh("SIM.lag = 0.5; SIM.vhf.pwrArg = 1.0")
ex("M.tune('VHF', 149.975e6); frames(1.1)")
ev("tune('VHF', 118e6)")
check("the replacing job waits for the click in flight (logged)", logs("still in flight - waiting 1.2 s"))
ev("runUntilIdle(200)")
n0 = len([x for x in ev("SIM.clicks").values() if x.startswith("VHF:")])
ex("CB = {}"); ev("tune('VHF', 125e6)"); ev("runUntilIdle(200)")
check("next tune: learnt direction still right (7 MHz clicks, none wasted, no flip)",
      cb().ok and ev("SIM.freq('VHF')") == 125000000 and
      len([x for x in ev("SIM.clicks").values() if x.startswith("VHF:3004")]) - len([x for x in list(ev("SIM.clicks").values())[:n0] if x.startswith("VHF:3004")]) == 7
      and not logs("turns the other way"))
fresh("SIM.vhf.pwrArg = 1.0")
ex("M.tune('VHF', 130e6); frames(3)")
ev("tune('VHF', 120e6)")
check("nothing in flight (lag 0): no wait", not logs("still in flight"))
ev("runUntilIdle(120)")
check("  and tuned", cb().ok and ev("SIM.freq('VHF')") == 120000000)
fresh("SIM.lag = 0.3; SIM.vhf.pwrArg = 1.0; SIM.vhf.stuck = true")
ev("tune('VHF', 140e6)"); ev("frames(2.0)")
ev("tune('VHF', 131.25e6)"); ev("runUntilIdle(150)")
check("replacement then failure: back on 118.000, power as found", cb().ok is False and ev("SIM.freq('VHF')") == 118000000 and ev("SIM.vhf.pwrArg") == 1.0)
fresh("SIM.lag = 0.4")
ex("OLD = {}; M.tune('ADF', 1500e3, nil, function(ok, h, m) OLD = { ok = ok, msg = m } end); frames(4)")
ev("tune('ADF', 300e3)")
check("ADF replaced mid-turn: waits ADF_WAIT_MAX", ev("OLD.msg") == "replaced by a new request" and logs("still in flight - waiting 1.5 s"))
ev("runUntilIdle(200)")
check("  ADF on 300 kHz", cb().ok and abs(ev("SIM.freq('ADF')") - 300e3) <= 1000)

print("== 17c. Reading lag that jumps (late readings): slow mode")
for set_, a, b, cfg in SETS17:
    bad = []
    for jump, by in ((0.7, 0.6), (1.1, 0.6), (0.9, 0.8)):
        fresh(f"{cfg}; SIM.jump = {jump}; SIM.jumpBy = {by}")
        ev(f"tune('{set_}', {a})"); ev("runUntilIdle(400)")
        if not (cb().ok and ev(f"SIM.freq('{set_}')") == a):
            bad.append((jump, by, cb().msg))
    check(f"{set_}: lag jumping 0.6-0.8 s: on target {bad}", not bad)
check("slow mode logged", logs("direction keeps changing - late readings? waiting the full time after each click"))
fresh("SIM.vhf.pwrArg = 1.0; SIM.jump = 0.7; SIM.jumpBy = 0.6")
ev("tune('VHF', 149.975e6)"); ev("runUntilIdle(400)")
c1 = len(logs("turns the other way"))
ex("CB = {}"); ev("tune('VHF', 118e6)"); ev("runUntilIdle(400)")
check(f"slow mode is per job: the next job starts at the quick pace again ({c1} flips first)",
      cb().ok and len(logs("keeps changing")) <= 2)

print("== 18. Transmit selector")
fresh()
check("setTransmit UHF accepted", ev("M.setTransmit('UHF')") is True)
ex("frames(2)")
check("selector arg 30 = 0.3 (2 = UHF), receiver 2 ON", ev("SIM.ics[30]") == 0.3 and ev("SIM.ics[24]") == 1.0)
ex("M.setTransmit('VHF'); frames(2)")
check("VHF AM: 0.4, receiver 3 ON", ev("SIM.ics[30]") == 0.4 and ev("SIM.ics[25]") == 1.0)
ex("M.setTransmit('FM'); frames(2)")
check("FM: 0.2, receiver 1 ON", ev("SIM.ics[30]") == 0.2 and ev("SIM.ics[23]") == 1.0)
ex("MSG = {}; M.setTransmit('VOR'); frames(2)")
check("VOR: selector unchanged, NAV on, says receive only", ev("SIM.ics[30]") == 0.2 and ev("SIM.ics[28]") == 1.0
      and any("receive only" in m for m in msgs()))
ex("M.setTransmit('INT'); frames(2)")
check("INT: 0.1", ev("SIM.ics[30]") == 0.1)

print("== 19. Airfields (terrain Radio.lua)")
fresh()
e = ev("M.airfieldFreqs(22)")
check("Kutaisi: vhf 134.0, uhf 263.0, fm 41.3", e.vhf == 134e6 and e.uhf == 263e6 and e.fm == 41.3e6)
check("Radio.lua read from the DCS folder", logs("airfield frequency sets read from"))
check("152 MHz is not a VHF AM frequency", ev("M.airfieldFreqs(25).vhf") is None and ev("M.airfieldFreqs(25).uhf") == 250e6)
check("tunedTo(24) = 9 (HF only)", ev("M.tunedTo(24)") == 9)
check("tunedTo(99) = 9 (unknown)", ev("M.tunedTo(99)") == 9)
check("tunedTo(22) = 0 before tuning", ev("M.tunedTo(22)") == 0)
ex("CB = {}")
check("tuneAirfield VHF Kutaisi", ev("M.tuneAirfield('VHF', 22, nil, function(ok) CB.ok = ok end)") is True)
ev("runUntilIdle(120)")
check("VHF on 134.000", ev("SIM.freq('VHF')") == 134000000 and cb().ok)
check("tunedTo(22) = 1 (VHF)", ev("M.tunedTo(22)") == 1)
ev("M.tuneAirfield('UHF', 22)"); ev("runUntilIdle(120)")
ev("M.tuneAirfield('FM', 22)"); ev("runUntilIdle(120)")
check("tunedTo(22) = 7 (VHF + UHF + FM)", ev("M.tunedTo(22)") == 7)
ex("SIM.uhf.fn = 0")
check("UHF switched off -> tunedTo(22) = 5", ev("M.tunedTo(22)") == 5)
ex("MSG = {}")
check("tuneAirfield FM Senaki (none) refused", ev("M.tuneAirfield('FM', 23)") is False)
check("says it has no VHF FM frequency, lists VHF AM", any("Senaki-Kolkhi has no VHF FM frequency (VHF AM 132.000 MHz)" in m for m in msgs()))
check("tuneAirfield VOR refused", ev("M.tuneAirfield('VOR', 22)") is False)
G.THEATRE = "Nevada"
ex("M.missionStart()")
ex("MSG = {}")
check("missing Radio.lua: clear message, no crash", ev("M.tuneAirfield('VHF', 22)") is False and any("no radio frequencies found" in m for m in msgs()))
G.THEATRE = "Caucasus"

print("== 19b. Channel map: Radio.lua lists no frequencies -> built-in table (v0.02)")
import shutil
os.makedirs(inst + "/Mods/terrains/TheChannel", exist_ok=True)
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../mosquito/data/TheChannel_radio.lua"),
            inst + "/Mods/terrains/TheChannel/Radio.lua")
G.THEATRE = "TheChannel"
fresh()
e = ev("M.airfieldFreqs(4)")
check("Dunkirk Mardyck (id 4, k 8): VHF AM 118.40, UHF 250.40, VHF FM 38.80",
      e is not None and e.vhf == 118400000 and e.uhf == 250400000 and e.fm == 38800000)
e = ev("M.airfieldFreqs(10)")
check("Eastchurch (id 10, k 1): VHF AM 118.05, UHF 250.05, VHF FM 38.45",
      e is not None and e.vhf == 118050000 and e.uhf == 250050000 and e.fm == 38450000)
check("log says built-in table used", logs("built-in TheChannel ATC table used"))
check("id 9 (not on the list) -> tunedTo 9", ev("M.tunedTo(9)") == 9)
ex("CB = {}")
check("tuneAirfield VHF Biggin Hill (id 14, k 4)", ev("M.tuneAirfield('VHF', 14, nil, function(ok) CB.ok = ok end)") is True)
ev("runUntilIdle(120)")
check("VHF on 118.200", ev("SIM.freq('VHF')") == 118200000 and cb().ok)
os.makedirs(inst + "/Mods/terrains/Emptymap", exist_ok=True)
open(inst + "/Mods/terrains/Emptymap/Radio.lua", "w").write("radio = { {radioId = 'airfield1_0'; callsign = {{['common'] = {'A', 'A'}}}; frequency = {};}; }\n")
G.THEATRE = "Emptymap"
fresh(); ex("MSG = {}")
check("map with no frequencies and no built-in table: says so", ev("M.tuneAirfield('VHF', 1)") is False
      and any("this map lists no airfield frequencies" in m for m in msgs()))
G.THEATRE = "Caucasus"

print("== 20. Errors inside a job don't escape frame()")
fresh()
ev("tune('VHF', 130e6)"); ex("frames(1); DEV[20].is_on = function() error('boom') end; frames(1)")
ok = ev("pcall(runUntilIdle, 120)")
check("frame() never raised", ok is True or (isinstance(ok, tuple) and ok[0] is True))
print("    ", cb().msg)

print("== 20b. v1.29: spoken read-back once a crew tuning is confirmed")
VSETUP = ("VOICE = {}; DOWN = false; CTX.voice = function(l) VOICE[#VOICE + 1] = type(l) == 'table' and table.concat(l, ' ') or l end; "
          "CTX.down = function() return DOWN end")
def voices(): return list(ev("VOICE").values())
fresh(); ex(VSETUP)
ev("tune('VHF', 124.5e6, 'Kutaisi')"); ex("frames(0.5)")
check("nothing spoken while the knobs step", voices() == [])
ev("runUntilIdle(120)")
check("VHF 124.500: tuned", cb().ok is True)
check("one read-back: radio_tuned_to 1 2 4 decimal 5 0", voices() == ["radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_5.ogg d_0.ogg"])
check("text line kept", any(m.startswith("Copilot: VHF AM tuned to 124.500 MHz - Kutaisi") for m in msgs()))
fresh(); ex(VSETUP)
ev("tune('VHF', 124.525e6)"); ev("runUntilIdle(120)")
check("124.525: third decimal spoken", voices() == ["radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_5.ogg d_2.ogg d_5.ogg"])
fresh(); ex(VSETUP)
ev("tune('UHF', 251e6)"); ev("runUntilIdle(120)")
check("UHF 251.00 (two decimals as on the display)", cb().ok and voices() == ["radio_tuned_to.ogg d_2.ogg d_5.ogg d_1.ogg decimal.ogg d_0.ogg d_0.ogg"])
fresh(); ex(VSETUP)
ev("tune('ADF', 395e3, 'NDB KT')"); ev("runUntilIdle(120)")
check("ADF 395 kHz: adf_tuned_to 3 9 5 kilohertz", cb().ok and voices() == ["adf_tuned_to.ogg d_3.ogg d_9.ogg d_5.ogg kilohertz.ogg"])
fresh("SIM.vhf.stuck = true"); ex(VSETUP)
ev("tune('VHF', 130e6)"); ev("runUntilIdle(120)")
check("tuning failed (stuck MHz knob): no read-back", cb().ok is False and voices() == [])
fresh(); ex(VSETUP + "; DOWN = true")
ev("tune('VHF', 130e6)"); ev("runUntilIdle(120)")
check("stood down: tuned, text only, no read-back", cb().ok is True and voices() == [] and bool(logs("stood down - no read-back")))
fresh(); ex(VSETUP)
ex("SIM.vhf.mhz = 127; SIM.vhf.khz = 4; frames(3)")
check("pilot's own knob turns: no read-back", voices() == [])
fresh(); ex(VSETUP + "; CTX.tunedVoicePath = '/nonexistent/TunedVoice.lua'")
ev("tune('VHF', 130e6)"); ev("runUntilIdle(120)")
check("helper missing: tuned, text only, logged", cb().ok is True and voices() == [] and bool(logs("not loaded")))
ex("CTX.tunedVoicePath = nil; CTX.voice = nil; CTX.down = nil")

print("== 21. Lua 5.1 locals")
src = open(MODULE, encoding="utf-8").read()
# Lua 5.1 refuses to compile a function with more than 200 locals or 60
# upvalues, and rejects goto, //, and bit operators, so compiling it is the check.
n = ev(f"(function() local f, e = loadfile({MODULE!r}); return f and 1 or e end)()")
check("compiles in Lua 5.1 (" + ev("_VERSION") + ")", n == 1)
check("no emojis / non-ASCII in the module", all(ord(ch) < 128 for ch in src))
check("header says v0.03 and lists ASSUMED items", "v0.03" in src[:3000] and src.count("ASSUMED - not checked in DCS") >= 5)
check("header notes the v1.20 knob-direction fix", "mislearn fix ported from Mi-8MT" in src[:3000])

print("ALL PASS" if ok_all else "SOME FAILED")
sys.exit(0 if ok_all else 1)
