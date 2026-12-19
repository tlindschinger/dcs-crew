# Offline test for DCSCrew Aircraft/Mi-8MT/Radio/Mi8Radios.lua v1.08.
# Stand-ins only, not DCS. Self-contained: python3 + lupa (pip install lupa).
# Simulated sets follow the Mi-8MT clickabledata.lua semantics as the module
# assumes them (TUMB / multiposition / radio_wheel_arc / axis = absolute
# position, radio_wheel_1 = +-0.1 per step), with a get_frequency readout
# that updates every 0.2 s plus an optional extra lag, sets that start off,
# circuit breakers off, no electrical power, knobs that turn the other way,
# a stuck knob, R-828 presets the module has to find, an ARK-9 whose reading
# is off the dial model (offset, other fine-knob scale), an ARK-9 / R-828 /
# ARK-UD without a get_frequency reading, and a terrain Radio.lua.
import os, sys, tempfile
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MODULE = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "Mi-8MT", "Radio", "Mi8Radios.lua")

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
local function steps(v) local n = v / 0.1; return n >= 0 and math.floor(n + 0.5) or -math.floor(-n + 0.5) end
local function wrap(x, a, b) local n = b - a + 1; return a + ((x - a) % n) end
local TENS = { [0] = 10, 11, 12, 13, 14 }
for i = 5, 22 do TENS[i] = 17 + i end
local UD = { 114.166e6, 114.333e6, 114.583e6, 121.5e6, 123.1e6, 124.1e6 }

function SIM.reset()
  SIM.cb = { [627] = 0, [643] = 0, [644] = 0, [625] = 0 }
  SIM.r863 = { mod = 1, unit = 1, idx = 2, mhz = 4, k100 = 0, q = 0, sign = 1, wrap = false, stuck = {} }   -- 124.000, FM, MEMORY
  SIM.r828 = { pwr = 0, compass = 1, ch = 0.0, asu = 0, asuPresses = 0,
               preset = { 30.0e6, 35.5e6, 41.3e6, 44.0e6, 50.0e6, 52.5e6, 55.0e6, 58.0e6, 21.0e6, 25.0e6 }, hasFreq = true }
  SIM.jadro = { pwr = 0, mode = 0, mhz = 2, d = { 0, 0, 0, 0 }, sign = 1, err = 120 }
  SIM.arc9 = { mode = 0, dialer = 1, main = { 0.15, 0.0, 0.0 }, backup = { 0.3, 0.5, 0.0 }, K = 50e3, c = 2300,
               hasFreq = true, fineStuck = false }
  SIM.arkud = { mode = 0, ch = 0.0, wave = 1, hasFreq = true }
  SIM.spu = { [550] = 0.4, [553] = 1, [842] = 0.0, [845] = 0 }
  SIM.hist = { VHF = {}, FM = {}, HF = {}, ADF = {}, ARKUD = {} }
  SIM.clicks = {}
  SIM.lag, SIM.elec, SIM.nodev, SIM.throw = 0, true, false, false
  SIM.nextSample = SIM.T
  SIM.sample()
end

function SIM.on(set)
  if not SIM.elec then return false end
  if set == "VHF" then return SIM.cb[627] > 0.5 end
  if set == "FM" then return SIM.r828.pwr > 0.5 end
  if set == "HF" then return SIM.jadro.pwr > 0.5 and SIM.jadro.mode > 0.25 end
  if set == "ADF" then return SIM.cb[643] > 0.5 and SIM.arc9.mode > 0.05 end
  if set == "ARKUD" then return SIM.cb[644] > 0.5 and SIM.arkud.mode > 0.05 end
end
function SIM.r828ch() return math.floor(SIM.r828.ch / 0.1 + 0.5) + 1 end
function SIM.arc9dial(name)
  local d = SIM.arc9[name]
  return (math.floor(d[1] / 0.05 + 0.5) + 1) * 100e3 + (math.floor(d[2] * 10 + 0.5) % 10) * 10e3
end
function SIM.freq(set)
  if set == "VHF" then local s = SIM.r863; return (TENS[s.idx] * 10 + s.mhz) * 1e6 + s.k100 * 1e5 + s.q * 25e3 end
  if set == "FM" then return SIM.r828.preset[SIM.r828ch()] end
  if set == "HF" then local s = SIM.jadro; return s.mhz * 1e6 + s.d[1] * 1e5 + s.d[2] * 1e4 + s.d[3] * 1e3 + s.d[4] * 100 end
  if set == "ADF" then
    local a = SIM.arc9
    local name = a.dialer > 0.5 and "main" or "backup"
    return SIM.arc9dial(name) + a[name][3] * a.K + a.c
  end
  if set == "ARKUD" then
    if SIM.arkud.wave < 0.5 then return 243e6 end
    return UD[math.floor(SIM.arkud.ch / 0.1 + 0.5) + 1]
  end
end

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
  for i = #h, 1, -1 do if h[i].t <= SIM.T - SIM.lag + 1e-9 then return h[i].hz end end
  return h[1] and h[1].hz or 0
end

local function radio(set, act)
  return {
    get_frequency = function(self)
      if SIM.throw then error("simulated DCS error") end
      if set == "FM" and not SIM.r828.hasFreq then return 0 end
      if set == "ADF" and not SIM.arc9.hasFreq then return 0 end
      if set == "ARKUD" and not SIM.arkud.hasFreq then return 0 end
      if set == "HF" then return SIM.readout(set) + SIM.jadro.err end
      return SIM.readout(set)
    end,
    is_on = function(self) return SIM.on(set) end,
    performClickableAction = function(self, cmd, v)
      SIM.clicks[#SIM.clicks + 1] = set .. ":" .. cmd .. "=" .. string.format("%.4f", v)
      act(cmd, v)
    end }
end

DEV = {}
DEV[1] = { performClickableAction = function(self, cmd, v)
  SIM.clicks[#SIM.clicks + 1] = "ELEC:" .. cmd .. "=" .. string.format("%.2f", v)
  local map = { [3068] = 627, [3084] = 643, [3085] = 644, [3066] = 625 }
  if map[cmd] then SIM.cb[map[cmd]] = v end end }
DEV[38] = radio("VHF", function(cmd, v)
  local s = SIM.r863
  if cmd == 3001 then s.mod = v elseif cmd == 3002 then s.unit = v
  elseif s.stuck[cmd] then return
  elseif cmd == 3006 then s.idx = clamp(s.idx + steps(v) * s.sign, 0, 22)
  elseif cmd == 3007 then local x = s.mhz + steps(v) * s.sign; s.mhz = s.wrap and wrap(x, 0, 9) or clamp(x, 0, 9)
  elseif cmd == 3008 then local x = s.k100 + steps(v) * s.sign; s.k100 = s.wrap and wrap(x, 0, 9) or clamp(x, 0, 9)
  elseif cmd == 3009 then local x = s.q + steps(v) * s.sign; s.q = s.wrap and wrap(x, 0, 3) or clamp(x, 0, 3)
  end end)
DEV[39] = radio("FM", function(cmd, v)
  local s = SIM.r828
  if cmd == 3001 then s.ch = clamp(v, 0, 0.9)
  elseif cmd == 3005 then s.pwr = v
  elseif cmd == 3006 then s.compass = v
  elseif cmd == 3003 then if v > 0.5 and s.asu < 0.5 then s.asuPresses = s.asuPresses + 1 end; s.asu = v
  end end)
DEV[37] = radio("HF", function(cmd, v)
  local s = SIM.jadro
  if cmd == 3013 then s.pwr = v elseif cmd == 3001 then s.mode = v
  elseif cmd == 3002 then s.mhz = clamp(s.mhz + steps(v) * s.sign, 2, 17)
  elseif cmd >= 3003 and cmd <= 3006 then local i = cmd - 3002; s.d[i] = wrap(s.d[i] + steps(v) * s.sign, 0, 9)
  end end)
DEV[40] = radio("ADF", function(cmd, v)
  local a = SIM.arc9
  if cmd == 3003 then a.mode = v elseif cmd == 3011 then a.dialer = v
  elseif cmd == 3008 then a.main[1] = clamp(v, 0, 0.55) elseif cmd == 3009 then a.main[2] = clamp(v, 0, 0.9)
  elseif cmd == 3007 then if not a.fineStuck then a.main[3] = clamp(v, -0.2, 0.4) end
  elseif cmd == 3005 then a.backup[1] = clamp(v, 0, 0.55) elseif cmd == 3006 then a.backup[2] = clamp(v, 0, 0.9)
  elseif cmd == 3004 then if not a.fineStuck then a.backup[3] = clamp(v, -0.2, 0.4) end
  end end)
DEV[41] = radio("ARKUD", function(cmd, v)
  local s = SIM.arkud
  if cmd == 3001 then s.mode = v elseif cmd == 3004 then s.ch = clamp(v, 0, 0.5) elseif cmd == 3003 then s.wave = v end end)
DEV[36] = { performClickableAction = function(self, cmd, v)
  SIM.clicks[#SIM.clicks + 1] = "SPU:" .. cmd .. "=" .. string.format("%.2f", v)
  local map = { [3003] = 550, [3004] = 553, [3011] = 842, [3012] = 845 }
  if map[cmd] then SIM.spu[map[cmd]] = v end end }

function ARG(n)
  local r, f, j, a, u = SIM.r863, SIM.r828, SIM.jadro, SIM.arc9, SIM.arkud
  if SIM.cb[n] then return SIM.cb[n] end
  if n == 369 then return r.mod elseif n == 132 then return r.unit end
  if n == 157 then return r.idx / 100 elseif n == 158 then return r.mhz / 10 elseif n == 159 then return r.k100 / 10 end
  if n == 160 then return r.q * 0.25 end
  if n == 735 then return f.ch elseif n == 756 then return f.pwr elseif n == 757 then return f.compass elseif n == 738 then return f.asu end
  if n == 484 then return j.pwr elseif n == 744 then return j.mode end
  if n == 750 then return math.floor(j.mhz / 10) / 10 elseif n == 745 then return (j.mhz % 10) / 10 end
  if n >= 746 and n <= 749 then return j.d[n - 745] / 10 end
  if n == 446 then return a.mode elseif n == 469 then return a.dialer end
  if n == 678 then return a.main[1] elseif n == 452 then return a.main[2] elseif n == 451 then return a.main[3] end
  if n == 675 then return a.backup[1] elseif n == 450 then return a.backup[2] elseif n == 449 then return a.backup[3] end
  if n == 456 then return u.mode elseif n == 457 then return u.ch elseif n == 454 then return u.wave end
  if SIM.spu[n] then return SIM.spu[n] end
  return 0
end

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
function count(prefix)
  local n = 0
  for _, c in ipairs(SIM.clicks) do if c:sub(1, #prefix) == prefix then n = n + 1 end end
  return n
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
    ex("SIM.reset(); MSG = {}; LOG = {}; CB = {}; for k in pairs(CFG) do CFG[k] = nil end " + cfg + "; load()")
def prefixed(): return all(m.startswith("Copilot: ") for m in msgs())

# ------------------------------------------------------------------
print("== 0. Lua 5.1 chunk")
src = open(MODULE).read()
check("compiles with Lua 5.1 (also: under 200 locals per function)", ev("loadstring") (src) is not None)
check("version 1.08", ev("M.version") == "1.08")
check("no emojis / non-ASCII in the module", all(ord(ch) < 128 for ch in src))
check("header marks assumptions", src.count("ASSUMED") >= 5 and "Not yet tried in a live cockpit" in src)

print("== 1. Parse, format, names")
cases = [("VHF", "121.5", 121500000), ("VHF", "100", 100000000), ("VHF", "149.975", 149975000),
         ("VHF", "220", 220000000), ("VHF", "399.975", 399975000), ("VHF", "251", 251000000),
         ("VHF", "124,075", 124075000), ("VHF", "121.51", 121500000), ("UHF", "305.25", 305250000),
         ("R-863", "243", 243000000), ("FM", "41.3", 41300000), ("FM", "20", 20000000), ("FM", "59.975", 59975000),
         ("FM", "ch 3", 3), ("FM", "channel 10", 10), ("FM", "3", 3), ("FM", "10", 10), ("FM", "#7", 7),
         ("HF", "4.25", 4250000), ("HF", "4250 kHz", 4250000), ("HF", "17.9999", 17999900), ("HF", "2", 2000000),
         ("Jadro", "3.8505", 3850500), ("ADF", "305", 305000), ("ADF", "305 kHz", 305000), ("ADF", "0.305", 305000),
         ("ADF", "1290", 1290000), ("ADF", "150", 150000), ("ARK-9", "395.5", 395500),
         ("ARKUD", "121.5", 121500000), ("ARKUD", "114.166", 114166000), ("ARK-UD", "243", 243000000),
         ("ARKUD", "4", 4), ("ARKUD", "ch6", 6)]
for r, t, want in cases:
    got = first(ev(f"M.parse({r!r}, {t!r})"))
    check(f"parse {r} '{t}' -> {want}", got == want)
for r, t in [("VHF", "150"), ("VHF", "219.975"), ("VHF", "400"), ("VHF", "99.9"), ("FM", "60"), ("FM", "11"),
             ("FM", "ch 11"), ("HF", "18"), ("HF", "1.9"), ("ADF", "100"), ("ADF", "1400"), ("ARKUD", "130"),
             ("ARKUD", "7"), ("VHF", "abc"), ("VHF", ""), ("VHF", "121.5 xx"), ("VOR", "110")]:
    res = ev(f"M.parse({r!r}, {t!r})")
    res = res if isinstance(res, tuple) else (res, None)
    check(f"parse {r} '{t}' rejected ({res[1]})", res[0] is None and bool(res[1]))
for r, hz, want in [("VHF", 121500000, "121.500 MHz"), ("UHF", 251000000, "251.000 MHz"), ("FM", 41300000, "41.300 MHz"),
                    ("FM", 3, "channel 3"), ("HF", 4250000, "4.2500 MHz"), ("ADF", 305000, "305 kHz"),
                    ("ADF", 395500, "395.5 kHz"), ("ARKUD", 121500000, "121.500 MHz"), ("ARKUD", 7, "243.000 MHz (DW)")]:
    check(f"format {r} {hz} -> '{want}'", ev(f"M.format({r!r}, {hz})") == want)
check("SETS order (UHF not a set)", list(ev("M.SETS").values()) == ["VHF", "FM", "HF", "ADF", "ARKUD"])
check("labels", [ev(f"M.label('{k}')") for k in ["VHF", "UHF", "FM", "HF", "ADF", "ARKUD"]] ==
      ["R-863", "R-863", "R-828", "Jadro", "ARK-9", "ARK-UD"])
check("norm aliases", [ev(f"M.norm('{k}')") for k in ["UHF", "r-863", "R828", "jadro", "ARK-9", "arc-ud", "VOR"]] ==
      ["VHF", "VHF", "FM", "HF", "ADF", "ARKUD", None])

print("== 2. Read / decode / isOn")
fresh()
check("R-863 reads 124.000 (get_frequency)", ev("M.read('VHF')") == (124000000, "get_frequency"))
check("read('UHF') is the R-863", ev("M.read('UHF')") == (124000000, "get_frequency"))
check("R-863 drums decode 124.000", ev("M.readDecoded('VHF')") == 124000000)
ex("SIM.r863.idx = 12; SIM.r863.mhz = 1; SIM.r863.k100 = 2; SIM.r863.q = 3")
check("R-863 drums decode 291.275 (index 12 = 29)", ev("M.readDecoded('VHF')") == 291275000)
check("R-863 off (circuit breaker 627 off)", ev("M.isOn('VHF')") is False and ev("M.isOn('UHF')") is False)
ex("SIM.jadro.mhz = 13; SIM.jadro.d = {8, 5, 0, 5}; SIM.T = SIM.T + 0.2; SIM.sample()")
check("Jadro decodes 13.8505 from the knob args", ev("M.readDecoded('HF')") == 13850500)
check("Jadro read rounded to 100 Hz", first(ev("M.read('HF')")) == 13850600)
check("ARK-9 model decode main dialer 0.15/0.0/0.0 = 400 kHz", abs(ev("M.readDecoded('ADF')") - 400000) < 1)
ex("SIM.arc9.dialer = 0")
check("ARK-9 model decode backup dialer 0.3/0.5 = 750 kHz", abs(ev("M.readDecoded('ADF')") - 750000) < 1)
check("ARK-UD decode channel 1 MW = 114.166", ev("M.readDecoded('ARKUD')") == 114166000)
ex("SIM.arkud.wave = 0")
check("ARK-UD decode DW = 243.0", ev("M.readDecoded('ARKUD')") == 243000000)
check("R-828 decode unknown before its channels are read", ev("M.readDecoded('FM')") is None)
ex("SIM.throw = true")
check("get_frequency throwing: no crash, decoded instead", ev("M.read('VHF')") == (291275000, "cockpit arguments"))
ex("SIM.throw = false")

print("== 3. R-863 from circuit breaker OFF, FM, MEMORY; 124.000 -> 251.000 across the gap, lag 0.5 s")
fresh("SIM.lag = 0.5")
check("tune accepted", ev("tune('VHF', '251', 'AWACS')") is True)
check("busy('VHF') / busy('UHF') / busy()", ev("M.busy('VHF')") and ev("M.busy('UHF')") and ev("M.busy()") and not ev("M.busy('FM')"))
done = ev("runUntilIdle(120)")
c = cb()
print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg)
check("finished", done)
check("R-863 on 251.000", ev("SIM.freq('VHF')") == 251000000)
check("circuit breaker 627 ON, unit DIAL (132 = 0), modulation AM (369 = 0)",
      ev("SIM.cb[627]") == 1.0 and ev("SIM.r863.unit") == 0.0 and ev("SIM.r863.mod") == 0.0)
check("callback ok, 251000000, once", c.ok is True and c.hz == 251000000 and c.n == 1)
check("'Copilot: R-863 tuned to 251.000 MHz - AWACS'", any(m.startswith("Copilot: R-863 tuned to 251.000 MHz - AWACS") for m in msgs()))
check("all messages start with 'Copilot: '", prefixed())
check("10 MHz knob clicks: 12 -> 25 is index 2 -> 8, 6 clicks (no overshoot)", ev("count('VHF:3006')") == 6)
check("lag logged", bool(logs("reading lag")))
check("status string", "251.000" in ev("M.status") and "251.000" in ev("M.statusOf.VHF"))

print("== 4. R-863 knobs turn the other way and wrap; 399.975 then 100.000")
fresh("SIM.cb[627] = 1; SIM.r863.unit = 0; SIM.r863.mod = 0; SIM.r863.sign = -1; SIM.r863.wrap = true")
ev("tune('UHF', 399.975e6)")
done = ev("runUntilIdle(150)")
check(f"reversed knobs: on 399.975 ({ev('SIM.freq(\"VHF\")')})", done and ev("SIM.freq('VHF')") == 399975000 and cb().ok)
check("direction learnt (logged)", bool(logs("turns the other way")))
ex("CB = {}"); ev("tune('VHF', 100e6)"); ev("runUntilIdle(150)")
check("and down to 100.000 with the learnt direction", ev("SIM.freq('VHF')") == 100000000 and cb().ok)

print("== 5. R-863 modulation config")
fresh("CFG.radioR863Modulation = 'keep'; SIM.cb[627] = 1")
ev("tune('VHF', 124.1e6)"); ev("runUntilIdle(60)")
check("'keep': modulation left on FM, still tuned", ev("SIM.r863.mod") == 1 and ev("SIM.freq('VHF')") == 124100000 and cb().ok)

print("== 6. No electrical power: R-863 won't come on, everything put back")
fresh("SIM.elec = false")
ev("tune('VHF', 121.5e6)"); ev("runUntilIdle(60)")
c = cb()
check("failed with a power hint", c.ok is False and "power" in (c.msg or ""))
check("circuit breaker put back OFF, unit MEMORY, modulation FM",
      ev("SIM.cb[627]") == 0 and ev("SIM.r863.unit") == 1 and ev("SIM.r863.mod") == 1)
check("frequency unchanged 124.000", ev("SIM.freq('VHF')") == 124000000)
check("failure message prefixed", prefixed() and any("couldn't tune the R-863" in m for m in msgs()))

print("== 7. Stuck 100 kHz knob: tuned back, switches put back")
fresh("SIM.cb[627] = 1; SIM.r863.stuck[3008] = true")
ev("tune('VHF', 131.25e6)"); ev("runUntilIdle(150)")
c = cb()
check("failed", c.ok is False and "100 kHz knob" in (c.msg or ""))
check(f"tuned back to 124.000 ({ev('SIM.freq(\"VHF\")')})", ev("SIM.freq('VHF')") == 124000000)
check("unit switch back to MEMORY, modulation back to FM", ev("SIM.r863.unit") == 1 and ev("SIM.r863.mod") == 1)
check("radioPowerOn = false refuses to switch on", (fresh("CFG.radioPowerOn = false"), ev("tune('VHF', 121.5e6)"), ev("runUntilIdle(30)"),
      cb().ok is False and ev("SIM.cb[627]") == 0)[-1])

print("== 8. Range and device checks")
fresh()
check("175 MHz refused (gap)", ev("tune('VHF', 175e6)") is False and cb().ok is False and "range" in cb().msg)
check("R-828 channel 11 refused", ev("tune('FM', 'ch 11')") is False)
ex("SIM.nodev = true")
check("no device: refused, Mi-8 hint", ev("tune('VHF', 121.5e6)") is False and "Mi-8" in cb().msg)
check("messages prefixed", prefixed())

print("== 9. R-828 off, NAV: find 41.3 among the presets")
fresh("SIM.lag = 0.3")
ev("tune('FM', '41.3', 'Kutaisi')")
done = ev("runUntilIdle(120)")
c = cb()
print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg, msgs()[-1])
check("finished ok on channel 3 = 41.300", done and c.ok is True and ev("SIM.r828ch()") == 3 and c.hz == 41300000)
check("power ON, compass COMM", ev("SIM.r828.pwr") == 1 and ev("SIM.r828.compass") == 0)
check("ASU tuner pressed once and released", ev("SIM.r828.asuPresses") == 1 and ev("SIM.r828.asu") == 0)
check("'R-828 tuned to channel 3, 41.300 MHz - Kutaisi'", any("R-828 tuned to channel 3, 41.300 MHz - Kutaisi" in m for m in msgs()))
check("channels 1-3 learnt", [ev(f"M.learned.fm[{i}]") for i in (1, 2, 3)] == [30000000, 35500000, 41300000])
check("read('FM') = 41.300", first(ev("M.read('FM')")) == 41300000)
n0 = ev("count('FM:3001')")
ex("CB = {}"); ev("tune('FM', 30e6)"); ev("runUntilIdle(60)")
check("30.000 from the learnt map: one selector move", cb().ok and ev("SIM.r828ch()") == 1 and ev("count('FM:3001')") - n0 == 1)

print("== 10. R-828: frequency on no channel -> fail, channel and switches put back")
fresh("SIM.r828.ch = 0.4")
ev("tune('FM', 33e6)"); ev("runUntilIdle(200)")
c = cb()
check("failed, lists the channels", c.ok is False and "no channel is set to 33.000 MHz" in (c.msg or "") and "5 50.000" in c.msg)
check("channel selector back on 5, power back OFF, compass back NAV",
      ev("SIM.r828ch()") == 5 and ev("SIM.r828.pwr") == 0 and ev("SIM.r828.compass") == 1)

print("== 11. R-828 channel requests")
fresh("SIM.r828.pwr = 1; SIM.r828.compass = 0")
ev("tune('FM', 'channel 5')"); ev("runUntilIdle(60)")
check("channel 5 = 50.000", cb().ok and ev("SIM.r828ch()") == 5 and cb().hz == 50000000)
fresh("SIM.r828.pwr = 1; SIM.r828.compass = 0; SIM.r828.hasFreq = false")
ev("tune('FM', 41.3e6)"); ev("runUntilIdle(60)")
check("no reading: frequency request fails with the channel hint", cb().ok is False and "channel number" in (cb().msg or ""))
ex("CB = {}"); ev("tune('FM', 8)"); ev("runUntilIdle(60)")
check("no reading: channel 8 set by position", cb().ok is True and ev("SIM.r828ch()") == 8)
fresh("CFG.radioR828Asu = false; SIM.r828.pwr = 1; SIM.r828.compass = 0")
ev("tune('FM', 2)"); ev("runUntilIdle(60)")
check("radioR828Asu = false: no tuner press", cb().ok and ev("SIM.r828.asuPresses") == 0)

print("== 12. Jadro off -> 4.2500 (reading 120 Hz off), reversed knobs")
fresh("SIM.jadro.sign = -1; SIM.lag = 0.3")
ev("tune('HF', '4.25')")
done = ev("runUntilIdle(200)")
c = cb()
print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg)
check("finished ok on 4.2500", done and c.ok is True and ev("SIM.freq('HF')") == 4250000)
check("power ON, mode AM", ev("SIM.jadro.pwr") == 1 and ev("SIM.jadro.mode") == 1.0)
ex("CB = {}"); ev("tune('Jadro', 17.9999e6)"); ev("runUntilIdle(300)")
check("17.9999", cb().ok and ev("SIM.freq('HF')") == 17999900)
fresh("SIM.jadro.pwr = 1; SIM.jadro.mode = 0.5")
ev("tune('HF', 3.85e6)"); ev("runUntilIdle(200)")
check("mode OM left alone (not OFF)", cb().ok and ev("SIM.jadro.mode") == 0.5)

print("== 13. ARK-9: breaker and mode off, main dialer, reading 2.3 kHz off the model")
fresh("SIM.lag = 0.3")
ev("tune('ADF', '305', 'NDB KT')")
done = ev("runUntilIdle(120)")
c = cb()
f = ev("SIM.freq('ADF')")
print("    ", round(ev("SIM.T") - T0, 1), "s,", c.msg, f)
check("finished ok within 1 kHz", done and c.ok is True and abs(f - 305000) <= 1000)
check("breaker 643 ON, mode COMP", ev("SIM.cb[643]") == 1 and ev("SIM.arc9.mode") == 0.1)
check("backup dialer untouched", list(ev("SIM.arc9.backup").values()) == [0.3, 0.5, 0.0])
check("'ARK-9 tuned to 305 kHz - NDB KT'", any("ARK-9 tuned to 305 kHz - NDB KT" in m for m in msgs()))
print("== 14. ARK-9 backup dialer active, other fine scale and a bigger offset")
fresh("SIM.cb[643] = 1; SIM.arc9.mode = 0.3; SIM.arc9.dialer = 0; SIM.arc9.K = 35e3; SIM.arc9.c = 8000")
ev("tune('ADF', 1035e3)")
done = ev("runUntilIdle(120)")
f = ev("SIM.freq('ADF')")
check(f"backup dialer tuned ({f})", done and cb().ok is True and abs(f - 1035000) <= 1000)
check("main dialer untouched, dialer switch untouched, mode LOOP left alone",
      list(ev("SIM.arc9.main").values()) == [0.15, 0.0, 0.0] and ev("SIM.arc9.dialer") == 0 and ev("SIM.arc9.mode") == 0.3)
n = ev("count('ADF:')")
check(f"converged in under 20 actions ({n})", n < 20)
print("== 15. ARK-9 without get_frequency: set by the dial model")
fresh("SIM.cb[643] = 1; SIM.arc9.mode = 0.1; SIM.arc9.hasFreq = false; SIM.arc9.c = 0")
ev("tune('ADF', 520e3)"); ev("runUntilIdle(60)")
check("ok, dials at 400 + 100 + 20 kHz", cb().ok is True and abs(ev("SIM.freq('ADF')") - 520000) <= 1000)
print("== 16. ARK-9 stuck tune knob and a big offset: fail, dials put back")
fresh("SIM.cb[643] = 1; SIM.arc9.mode = 0.1; SIM.arc9.fineStuck = true; SIM.arc9.c = 7000")
ev("tune('ADF', 1003e3)"); ev("runUntilIdle(120)")
check("failed", cb().ok is False)
check("main dials back on 0.15 / 0.0", list(ev("SIM.arc9.main").values())[:2] == [0.15, 0.0])
check("back on the start frequency (407.0 kHz with this offset)", abs(ev("SIM.freq('ADF')") - 407000) < 1)
fresh()
check("1400 kHz refused", ev("tune('ADF', 1400e3)") is False)

print("== 17. ARK-UD")
fresh()
ev("tune('ARKUD', '121.5')"); done = ev("runUntilIdle(60)")
check("121.5 = channel 4, MW, breaker on, mode NARROW", done and cb().ok and abs(ev("SIM.arkud.ch") - 0.3) < 1e-6 and ev("SIM.arkud.wave") == 1
      and ev("SIM.cb[644]") == 1 and ev("SIM.arkud.mode") == 0.1)
ex("CB = {}"); ev("tune('ARK-UD', 243e6)"); ev("runUntilIdle(60)")
check("243 = wave DW", cb().ok and ev("SIM.arkud.wave") == 0 and cb().hz == 243000000)
ex("CB = {}"); ev("tune('ARKUD', 'ch 6')"); ev("runUntilIdle(60)")
check("channel 6 = 124.1 (wave back to MW)", cb().ok and ev("SIM.arkud.wave") == 1 and abs(ev("SIM.arkud.ch") - 0.5) < 1e-6)
fresh("CFG.radioArkUdMode = 0.2; SIM.arkud.hasFreq = false")
ev("tune('ARKUD', 114.583e6)"); ev("runUntilIdle(60)")
check("no reading: channel 3 by position, mode WIDE from config", cb().ok and abs(ev("SIM.arkud.ch") - 0.2) < 1e-6 and ev("SIM.arkud.mode") == 0.2)

print("== 18. SPU-7 setTransmit")
fresh()
ev("M.setTransmit('FM')"); ev("runUntilIdle(10)")
check("R-828: left selector 0.2, RADIO, SPU breaker on", ev("SIM.spu[550]") == 0.2 and ev("SIM.spu[553]") == 0 and ev("SIM.cb[625]") == 1)
check("right panel untouched", ev("SIM.spu[842]") == 0.0 and ev("SIM.spu[845]") == 0)
ev("M.setTransmit('UHF')"); ev("runUntilIdle(10)")
check("UHF -> R-863 position 0.0", ev("SIM.spu[550]") == 0.0)
ev("M.setTransmit('ADF')"); ev("runUntilIdle(10)")
check("ARK-9 0.4, 'receive only'", ev("SIM.spu[550]") == 0.4 and "receive only" in msgs()[-1])
ev("M.setTransmit('ICS')"); ev("runUntilIdle(10)")
check("ICS -> switch 553 = 1", ev("SIM.spu[553]") == 1)
fresh("CFG.radioSpuSeat = 'both'")
ev("M.setTransmit('HF')"); ev("runUntilIdle(10)")
check("both seats: Jadro 0.1 left and right", ev("SIM.spu[550]") == 0.1 and ev("SIM.spu[842]") == 0.1)
check("unknown set refused", ev("M.setTransmit('VOR')") is False)
check("messages prefixed", prefixed())

print("== 19. A new request replaces the running one")
fresh("SIM.lag = 0.3")
ex("OLD = {}; M.tune('VHF', 251e6, nil, function(ok, h, m) OLD = { ok = ok, msg = m } end)"); ev("frames(2.0)")
check("first job is mid-way (a click still on its way through the 0.3 s lag)", ev("M.busy('VHF')") is True)
ev("tune('VHF', 124.1e6)")
check("old job told 'replaced'", ev("OLD.ok") is False and ev("OLD.msg") == "replaced by a new request")
ev("runUntilIdle(120)")
check("on 124.100, ok", cb().ok and ev("SIM.freq('VHF')") == 124100000)
fresh("SIM.lag = 0.3; SIM.r863.stuck[3008] = true")
ev("tune('VHF', 251e6)"); ev("frames(2.0)")
ev("tune('VHF', 131.25e6)"); ev("runUntilIdle(150)")
check("replacement then failure: breaker, unit and modulation put back as found before the first job",
      cb().ok is False and ev("SIM.cb[627]") == 0 and ev("SIM.r863.unit") == 1 and ev("SIM.r863.mod") == 1)
for d in (0.5, 1.1, 1.7):
    fresh("SIM.lag = 0.5")
    ex("OLD = {}; M.tune('VHF', 399.975e6, nil, function(ok, h, m) OLD = { ok = ok, msg = m } end)"); ev(f"frames({d})")
    ev("tune('UHF', 220e6)"); ev("runUntilIdle(150)")
    check(f"replaced after {d} s with 0.5 s lag: on 220.000", cb().ok and ev("SIM.freq('VHF')") == 220000000 and ev("OLD.msg") == "replaced by a new request")
ev("M.stop()")
check("stop() with nothing running is harmless", not ev("M.busy()"))

print("== 20. Airfields from the map's Radio.lua, tunedTo bits")
fresh("SIM.cb[627] = 1; SIM.r863.unit = 0; SIM.r863.mod = 0")
fq = ev("M.airfieldFreqs(22)")
check("Kutaisi: VHF 134, UHF 263, FM 41.3", fq is not None and fq.vhf == 134000000 and fq.uhf == 263000000 and fq.fm == 41300000)
check("tunedTo(22) = 0 before", ev("M.tunedTo(22)") == 0)
ex("CB = {}"); ev("M.tuneAirfield('VHF', 22, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(120)")
check("tuneAirfield VHF -> 134.000", cb().ok and ev("SIM.freq('VHF')") == 134000000)
check("tunedTo(22) = 1", ev("M.tunedTo(22)") == 1)
check("message 'Kutaisi VHF 134.000 MHz (UHF 263.000 MHz, FM 41.300 MHz, HF 4.2500 MHz)'",
      any("Kutaisi VHF 134.000 MHz (UHF 263.000 MHz, FM 41.300 MHz, HF 4.2500 MHz)" in m for m in msgs()))
ex("CB = {}"); ev("M.tuneAirfield('UHF', 22, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(120)")
check("tuneAirfield UHF -> R-863 on 263.000", cb().ok and ev("SIM.freq('VHF')") == 263000000)
ex("CB = {}"); ev("M.tuneAirfield('FM', 22, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(120)")
check("tuneAirfield FM -> R-828 channel 3", cb().ok and ev("SIM.r828ch()") == 3)
check("tunedTo(22) = 2 + 4 = 6", ev("M.tunedTo(22)") == 6)
check("tunedTo(24) = 9 (HF only)", ev("M.tunedTo(24)") == 9)
ex("CB = {}"); ev("M.tuneAirfield('HF', 24, nil, function(ok, h, m) CB = { ok = ok, hz = h, msg = m } end)"); ev("runUntilIdle(200)")
check("tuneAirfield HF -> Jadro on Nohf 4.0000 MHz", cb().ok and ev("SIM.freq('HF')") == 4000000)
check("tuneAirfield ADF refused (no ARK-9 airfield frequency)", ev("M.tuneAirfield('ADF', 22)") is False)
check("tunedTo(99) = 9 (unknown)", ev("M.tunedTo(99)") == 9)
ex("CB = {}")
check("Senaki has no UHF: refused", ev("M.tuneAirfield('UHF', 23, nil, function(ok, h, m) CB = { ok = ok, msg = m } end)") is False and cb().ok is False)
check("airfield 25 VHF 152 is not an R-863 frequency, UHF 250 is",
      ev("M.airfieldFreqs(25).vhf") is None and ev("M.airfieldFreqs(25).uhf") == 250000000)
check("messages prefixed", prefixed())

print("== 21b. v1.29: spoken read-back once a crew tuning is confirmed")
VSETUP = ("VOICE = {}; DOWN = false; CTX.voice = function(l) VOICE[#VOICE + 1] = type(l) == 'table' and table.concat(l, ' ') or l end; "
          "CTX.down = function() return DOWN end")
def voices(): return list(ev("VOICE").values())
fresh(); ex(VSETUP)
ev("tune('VHF', 124.5e6, 'Kutaisi')"); ex("frames(0.5)")
check("nothing spoken while the knobs step", voices() == [])
ev("runUntilIdle(150)")
check("R-863 124.500: one read-back radio_tuned_to 1 2 4 decimal 5 0", cb().ok and voices() == ["radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_5.ogg d_0.ogg"])
check("text line kept", any(m.startswith("Copilot: R-863 tuned to 124.500 MHz - Kutaisi") for m in msgs()))
fresh(); ex(VSETUP)
ev("tune('HF', 3.85e6)"); ev("runUntilIdle(200)")
check("Jadro 3.85: radio_tuned_to 3 decimal 8 5", cb().ok and voices() == ["radio_tuned_to.ogg d_3.ogg decimal.ogg d_8.ogg d_5.ogg"])
fresh(); ex(VSETUP)
ev("tune('ADF', 520e3, 'NDB')"); ev("runUntilIdle(60)")
check("ARK-9 520 kHz: adf_tuned_to 5 2 0 kilohertz", cb().ok and voices() == ["adf_tuned_to.ogg d_5.ogg d_2.ogg d_0.ogg kilohertz.ogg"])
fresh(); ex(VSETUP)
ev("tune('ARKUD', 'ch 6')"); ev("runUntilIdle(60)")
check("ARK-UD channel 6: read back as its frequency 124.10", cb().ok and voices() == ["radio_tuned_to.ogg d_1.ogg d_2.ogg d_4.ogg decimal.ogg d_1.ogg d_0.ogg"])
fresh("SIM.elec = false"); ex(VSETUP)
ev("tune('VHF', 121.5e6)"); ev("runUntilIdle(60)")
check("tuning failed (no power): no read-back", cb().ok is False and voices() == [])
fresh(); ex(VSETUP + "; DOWN = true")
ev("tune('VHF', 124.1e6)"); ev("runUntilIdle(60)")
check("stood down: tuned, text only, no read-back", cb().ok is True and voices() == [] and bool(logs("stood down - no read-back")))
fresh(); ex(VSETUP)
ex("SIM.r863.mhz = (SIM.r863.mhz + 1) % 10; SIM.jadro.mhz = 5; frames(3)")
check("pilot's own knob turns: no read-back", voices() == [])
ex("CTX.voice = nil; CTX.down = nil")

print("== 21. Mission start / stop")
ev("tune('VHF', 121.5e6)")
ev("M.missionStop()")
check("missionStop stops jobs and clears status", not ev("M.busy()") and ev("M.status") == "")
ev("M.missionStart()")
check("missionStart forgets the R-828 channel map", ev("M.learned.fm[3]") is None)
ex("SIM.T = SIM.T + 1; M.frame()")
check("frame() with nothing to do is harmless", True)

print()
print("ALL PASS" if ok_all else "SOME FAILED")
sys.exit(0 if ok_all else 1)
