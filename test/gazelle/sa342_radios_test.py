# Offline test for DCSCrew Aircraft/SA342/Radio/SA342Radios.lua v1.00 (Gazelle project).
# Stand-ins only, not DCS. The simulated sets follow the module's ASSUMED way of driving the
# Gazelle radios (performClickableAction on SYNC_CONTROLS 35, get_frequency / set_frequency on
# the radio devices, frequency drums as cockpit args): VHF AM TRAP 138A (5), UHF TRA 6031 (30),
# FM PR4G (27, 8 presets), ADF Nav 1 (20), the intercom push buttons. set_frequency can be made
# to do nothing per set, so the fallbacks (VHF dials, UHF keypad, FM presets, ADF knobs) run.
# Python 3 + lupa.
import os
import lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
DC = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew")
MODULE = os.path.join(DC, "Aircraft", "SA342", "Radio", "SA342Radios.lua")
TUNED = os.path.join(DC, "Common", "Radio", "TunedVoice.lua")
ok_all = True
def check(name, cond):
    global ok_all
    ok_all = ok_all and bool(cond)
    print(("PASS " if cond else "FAIL ") + name)

SIM = r'''
LOG, MSG, VOICE, CB, CLICKS, SETF = {}, {}, {}, {}, {}, {}
T = 0
local floor = math.floor
function reset()
  T = 0
  CFG = {}
  LOG, MSG, VOICE, CB, CLICKS, SETF = {}, {}, {}, {}, {}, {}
  A = { [128] = 0.33, [383] = 0.167, [272] = 0.25, [178] = 0.33, [273] = 0, [452] = 0, [453] = 0, [454] = 0 }
  S = { VHF = 124.0e6, UHF = 251.0e6, FM = 30.0e6, ADF = 300e3, sf = { VHF = true, UHF = true, FM = true, ADF = true },
        presets = { 30.0e6, 41.3e6, 45.0e6, 50.0e6, 55.0e6, 60.0e6, 65.0e6, 70.0e6 }, keys = "", sign = 1,
        vhfDrums = true, vhfDev = true, devFollows = true, lag = 0, hist = {}, icsEdge = "release", icsDead = {} }
  S.dev = nil                                   -- the AM radio's own frequency when set_frequency put it off the knobs
end
reset()
-- the VHF AM drums, S.lag s behind the knobs (S.hist: knob values with times)
local function shownVHF()
  if (S.lag or 0) <= 0 then return S.VHF end
  local v = S.hist[1] and S.hist[1].v or S.VHF
  for _, h in ipairs(S.hist) do if h.t <= T - S.lag then v = h.v end end
  if #S.hist == 0 then return S.VHF end
  return v
end
local function knob(v) S.hist[#S.hist + 1] = { t = T, v = v }; S.VHF = v; if S.devFollows then S.dev = nil end end
function vhfDev() if S.dev then return S.dev end return S.VHF end
local function vhfDrums()
  local mhz = shownVHF() / 1e6
  local hund = floor(mhz * 100 + 1e-6)          -- 124.525 -> 12452
  local d = { floor(hund / 10000) % 10, floor(hund / 1000) % 10, floor(hund / 100) % 10, floor(hund / 10) % 10, hund % 10 }
  return { [133] = d[1] / 10, [134] = d[2] / 10, [136] = d[3] / 10, [138] = d[4] / 10, [139] = d[5] / 10 }
end
local function adfDrums()
  local k = floor(S.ADF / 100 + 0.5)            -- tenths of kHz
  return { [158] = (floor(k / 1000) % 10) / 10, [159] = (floor(k / 100) % 10) / 10, [160] = (floor(k / 10) % 10) / 10, [161] = (k % 10) / 10 }
end
function argument(n)
  if n >= 133 and n <= 139 then if not S.vhfDrums then return nil end return vhfDrums()[n] or 0 end
  if n >= 158 and n <= 161 then return adfDrums()[n] end
  return A[n]
end
local function on(set)
  if set == "VHF" then return A[128] >= 0.2 elseif set == "UHF" then return A[383] >= 0.08
  elseif set == "FM" then return A[272] >= 0.12 else return A[178] >= 0.15 end
end
local function radio(set)
  if set == "VHF" then
    return {
      get_frequency = function(self) if not S.vhfDev then error("no get_frequency") end if not on(set) then return 0 end return vhfDev() end,
      -- Toni's log: "ext_set_frequency not implemented, used direct set" - the radio, not the knobs / drums
      set_frequency = function(self, hz) SETF[#SETF + 1] = hz; if S.sf[set] and on(set) then S.dev = hz end end,
    }
  end
  return {
    get_frequency = function(self) if not on(set) then return 0 end return S[set] end,
    set_frequency = function(self, hz) SETF[#SETF + 1] = hz; if S.sf[set] and on(set) then S[set] = hz end end,
  }
end
local KEYS = { [3175] = "0", [3166] = "1", [3167] = "2", [3168] = "3", [3169] = "4", [3170] = "5", [3171] = "6",
               [3172] = "7", [3173] = "8", [3174] = "9" }
ICS = { [3241] = 452, [3242] = 453, [3243] = 454, [3244] = 452, [3245] = 453, [3246] = 454 }
local sync = { performClickableAction = function(self, cmd, v)
  CLICKS[#CLICKS + 1] = cmd .. "=" .. string.format("%.3f", v)
  if cmd == 3141 then A[128] = v elseif cmd == 3161 then A[383] = v elseif cmd == 3191 then A[272] = v
  elseif cmd == 3103 then A[178] = v
  elseif cmd == 3144 then local f = S.VHF + (v > 0 and 1 or -1) * S.sign * 1e6
    if S.clamp then f = math.max(118e6 + (S.VHF % 1e6), math.min(f, 143e6 + (S.VHF % 1e6)))
    elseif f > 143.975e6 then f = f - 26e6 elseif f < 118e6 then f = f + 26e6 end
    knob(f)
  elseif cmd == 3142 then
    local m = floor(S.VHF / 1e6 + 1e-9); local k = floor((S.VHF - m * 1e6) / 25e3 + 0.5)
    k = (k + (v > 0 and 1 or -1) * S.sign) % 40; knob(m * 1e6 + k * 25e3)
  elseif KEYS[cmd] then if v > 0.5 then S.keys = S.keys .. KEYS[cmd] end
  elseif cmd == 3163 then if v > 0.5 then
      local khz = tonumber(S.keys); if khz and #S.keys == 6 then S.UHF = khz * 1000 end; S.keys = "" end
  elseif cmd == 3192 then A[273] = v; local ch = floor(v / 0.143 + 0.5) + 1; S.FM = S.presets[ch]
  elseif cmd == 3105 or cmd == 3106 or cmd == 3107 then
    local u = ({ [3105] = 100e3, [3106] = 10e3, [3107] = 1e3 })[cmd]
    S.ADF = S.ADF + (v > 0 and 1 or -1) * u
  elseif ICS[cmd] then
    -- IC1 push buttons: a radio-button group. S.icsEdge "release": selects on the release (0 after a 1), as Toni's
    -- v1.33 log (v1.00 sent only the 1, nothing moved); "press": selects on the 1. S.icsDead[cmd]: does nothing.
    -- 3244-3246 (keybind Radio Select) select on the press.
    local a = ICS[cmd]
    if S.icsDead[cmd] then return end
    local sel = (cmd >= 3244) and v > 0.5
      or (S.icsEdge == "press" and v > 0.5)
      or (S.icsEdge == "release" and v < 0.5 and S.icsDown == cmd)
    S.icsDown = (v > 0.5) and cmd or nil
    if sel then A[452], A[453], A[454] = 0, 0, 0; A[a] = 1 end
  end
end }
function mkdev() DEV = { [5] = radio("VHF"), [30] = radio("UHF"), [27] = radio("FM"), [20] = radio("ADF"), [35] = sync } end
CFG = {}
function make(path)
  R = dofile(path or MODULE)({
    log = function(s) LOG[#LOG + 1] = s end, now = function() return T end, config = CFG,
    say = function(m) MSG[#MSG + 1] = m end, argument = argument,
    getDevice = function(id) return DEV[id] end,
    voice = function(list) for _, f in ipairs(list) do VOICE[#VOICE + 1] = f end end,
    tunedVoicePath = TUNED,
  })
end
function run(sec) local t1 = T + sec; while T < t1 - 1e-9 do T = T + 0.05; R.frame() end end
function last(t) return t[#t] end
function has(t, p) for _, s in ipairs(t) do if tostring(s):find(p, 1, true) then return true end end return false end
'''
lua = L.LuaRuntime(unpack_returned_tuples=True)
g = lua.globals(); g.MODULE = MODULE; g.TUNED = TUNED
lua.execute(SIM)
def ev(c): return lua.eval(c)
def run(c): lua.execute(c)
def fresh(extra=""): run("reset(); mkdev()\n" + extra + "\nmake()")
def msgs(): return list(ev("MSG").values())
def tune(set_, val, sec=8):
    run(f"MSG, VOICE, CLICKS = {{}}, {{}}, {{}}; R.tune('{set_}', {val!r}); run({sec})")
    return msgs()

SRC = open(MODULE, encoding="utf-8").read()
print("== 1. Source, sets, parsing")
check("ASCII only, NOT TESTED IN DCS / ASSUMED", all(ord(c) < 128 for c in SRC) and "NOT TESTED IN DCS" in SRC and "ASSUMED" in SRC)
fresh()
check("sets VHF / UHF / FM / ADF", list(ev("R.SETS").values()) == ["VHF", "UHF", "FM", "ADF"])
check("aliases: AM, TRAP138A, PR4G, NAV1", [ev(f"R.norm('{a}')") for a in ("AM", "TRAP 138A", "PR4G", "nav 1")] == ["VHF", "VHF", "FM", "ADF"])
for set_, txt, hz in (("VHF", "124.5", 124.5e6), ("VHF", "121.525", 121.525e6), ("UHF", "251", 251e6), ("FM", "41.3", 41.3e6),
                     ("FM", "ch3", 3), ("FM", "3", 3), ("ADF", "525", 525e3), ("ADF", "1750.5", 1750.5e3)):
    check(f"parse {set_} '{txt}' = {hz:g}", ev(f"R.parse('{set_}', '{txt}')") == hz)
for set_, txt in (("VHF", "150"), ("UHF", "200"), ("FM", "90"), ("ADF", "100"), ("FM", "ch9")):
    v = lua.eval(f"{{R.parse('{set_}', '{txt}')}}")
    check(f"parse {set_} '{txt}' refused: {v[2]}", v[1] is None and v[2])
check("format", [ev("R.format('VHF', 124.5e6)"), ev("R.format('ADF', 525e3)"), ev("R.format('FM', 3)")] == ["124.500 MHz", "525 kHz", "channel 3"])

print("== 2. Reading")
fresh("S.VHF = 124.525e6; S.vhfDev = false")
check("VHF AM no get_frequency: read from the drums: 124.525 (drums show 124.52)", lua.eval("{R.read('VHF')}")[1] == 124.525e6 and lua.eval("{R.read('VHF')}")[2] == "drums")
fresh("S.vhfDrums = false; S.VHF = 131.0e6")
check("VHF AM drums unreadable: get_frequency", lua.eval("{R.read('VHF')}")[2] == "get_frequency" and ev("(R.read('VHF'))") == 131e6)
fresh("S.UHF = 251.0249e6")
check("UHF 251.0249 -> 251.025 (v1.35: rounded down to the kHz, then onto the 25 kHz grid)", ev("(R.read('UHF'))") == 251.025e6)
fresh("S.vhfDrums = false; S.VHF = 126001001")
check("v1.35: VHF reads 126001001 Hz (Toni's log) -> 126.000 MHz, not 126.001", ev("(R.read('VHF'))") == 126e6)
fresh("S.FM = 40400526")
check("v1.35: FM reads 40400526 Hz (Toni's log) -> 40.400 MHz, not 40.401", ev("(R.read('FM'))") == 40.4e6)
fresh("S.vhfDrums = false; S.VHF = 126010000")
check("v1.35: a reading 10 kHz off the grid is kept (126.010), so a wrong set still shows", ev("(R.read('VHF'))") == 126.01e6)
fresh("A[383] = 0")
check("UHF off: isOn false", ev("R.isOn('UHF')") is False)
fresh("A[273] = 2 * 0.143")
check("FM channel from arg 273: 3", ev("R.channel('FM')") == 3)

print("== 3. Tuning with set_frequency")
fresh()
m = tune("VHF", "121.5", 20)
check("v1.01 VHF AM 121.5 by the dials, set_frequency not called: %s" % m[-1:], ev("S.VHF") == 121.5e6 and ev("vhfDev()") == 121.5e6
      and "VHF AM tuned to 121.500 MHz" in m[-1] and ev("has(LOG, 'by dials')") and ev("#SETF") == 0
      and ev("has(LOG, 'set_frequency skipped')"))
v = list(ev("VOICE").values())
check("v1.29 spoken read-back 'radio tuned to 1 2 1 decimal 5' %s" % v, v[:1] == ["radio_tuned_to.ogg"] and "decimal.ogg" in v)
m = tune("UHF", "243"); check("UHF 243 by set_frequency", ev("S.UHF") == 243e6 and "UHF tuned to 243.000 MHz" in m[-1])
m = tune("ADF", "525"); v = list(ev("VOICE").values())
check("ADF 525 kHz, read-back 'ADF tuned to ... kilohertz'", ev("S.ADF") == 525e3 and v[:1] == ["adf_tuned_to.ogg"] and v[-1] == "kilohertz.ogg")
fresh("A[128] = 0")
m = tune("VHF", "124")
check("VHF AM off: switched on (3141 = 0.33), then tuned", "3141=0.330" in list(ev("CLICKS").values()) and ev("S.VHF") == 124e6)
fresh("A[128] = 0; DEV[35] = { performClickableAction = function() end }")
m = tune("VHF", "124")
check("doesn't switch on: 'it doesn't switch on' %s" % m[-1:], "doesn't switch on" in m[-1])
fresh()
m = tune("VHF", "150", 1)
check("out of range refused %s" % m[-1:], "outside the VHF AM range" in m[-1] and ev("S.VHF") == 124e6)

fresh("CFG.radioVhfSetFrequency = true")
m = tune("VHF", "121.5", 8)
check("radioVhfSetFrequency = true: set_frequency first; radio on it, drums not -> WARNING logged %s" % m[-1:],
      ev("#SETF") == 1 and ev("vhfDev()") == 121.5e6 and "tuned to 121.500" in m[-1] and ev("has(LOG, 'WARNING the radio is on 121.500 MHz but the drums show 124.000 MHz')"))
fresh()
check("v1.01 VHF AM read = the radio's frequency (get_frequency), not the drums", lua.eval("{R.read('VHF')}")[2] == "get_frequency")
run("S.dev = 118.1e6")
check("radio 118.100 with the drums on 124.000: read 118.100", ev("(R.read('VHF'))") == 118.1e6)
d = ev("R.diag('VHF')")
check("diag: drum args, get_frequency, selector, 25/50 kHz switch: %s" % d,
      "133=0.10" in d and "get_frequency(AM_RADIO 5) 118100000 Hz" in d and "= 124.000 MHz" in d and "selector 128=0.33" in d and "130=" in d)

print("== 4. Fallbacks when set_frequency does nothing")
fresh("S.sf.VHF = false; S.vhfDev = false")
m = tune("VHF", "131.275", 40)
check("VHF AM by the dials, no get_frequency -> drums (MHz then decimals): %s" % m[-1:], ev("S.VHF") == 131.275e6 and "tuned to 131.275" in m[-1] and ev("has(LOG, 'by dials')"))
fresh("S.sf.VHF = false; S.sign = -1")
m = tune("VHF", "126.2", 40)
check("VHF AM dials that turn the other way: sign learned, tuned %s" % m[-1:], ev("S.VHF") == 126.2e6 and ev("has(LOG, 'turns the other way')"))
fresh("S.sf.VHF = false; S.VHF = 124.975e6")
m = tune("VHF", "124.025", 20)
n = sum(1 for c in ev("CLICKS").values() if c.startswith("3142"))
check("decimals dial goes the short way round (.975 -> .025: %d clicks)" % n, ev("S.VHF") == 124.025e6 and n <= 3)
fresh("S.sf.UHF = false")
m = tune("UHF", "264", 8)
check("UHF by the keypad 2-6-4-0-0-0-VLD %s" % m[-1:], ev("S.UHF") == 264e6 and ev("has(LOG, 'keypad 2-6-4-0-0-0-VLD')") and "UHF tuned to 264.000" in m[-1])
fresh("S.sf.FM = false")
m = tune("FM", "41.3", 15)
check("FM 41.3: found on preset channel 2 %s" % m[-1:], ev("S.FM") == 41.3e6 and "preset channel 2" in m[-1])
m = tune("FM", "ch5", 5)
check("FM channel 5 by the selector", ev("R.channel('FM')") == 5 and ev("S.FM") == 55e6 and "channel 5" in m[-1])
fresh("S.sf.FM = false; A[273] = 0.143")
m = tune("FM", "33.3", 15)
check("FM 33.3 in no preset: refused with the reason, back on channel 2 %s" % m[-1:],
      "no FM preset has 33.300 MHz" in m[-1] and ev("R.channel('FM')") == 2)
fresh("S.sf.ADF = false")
m = tune("ADF", "385", 30)
check("ADF 385 kHz by the Nav 1 knobs %s" % m[-1:], ev("S.ADF") == 385e3 and "tuned to 385 kHz" in m[-1])

print("== 5. Transmit selector (v1.01: radio-button group, press + release of the wanted button only)")
fresh("A[452] = 1")
run("MSG, CLICKS = {}, {}; R.setTransmit('UHF'); run(3)")
cl = list(ev("CLICKS").values())
check("VHF in -> UHF: only 3243 pressed (1) and released (0), UHF in, VHF out by itself %s" % cl,
      cl == ["3243=1.000", "3243=0.000"] and ev("A[454]") == 1 and ev("A[452]") == 0 and "transmitting on the UHF" in msgs()[-1])
check("logged before / after with args 452-454", ev("has(LOG, 'ICS: after 3243 = 1 / 0: args 452 VHF 0.00, 453 FM 0.00, 454 UHF 1.00')")
      and ev("has(LOG, 'before: args 452 VHF 1.00')"))
run("MSG, CLICKS = {}, {}; R.setTransmit('UHF'); run(2)")
check("UHF again: already in, nothing pressed", len(list(ev("CLICKS").values())) == 0 and "transmitting on the UHF" in msgs()[-1]
      and ev("has(LOG, 'already - nothing pressed')"))
run("MSG, CLICKS = {}, {}; R.setTransmit('FM'); run(3)")
cl = list(ev("CLICKS").values())
check("UHF -> FM: only 3242 %s" % cl, cl == ["3242=1.000", "3242=0.000"] and ev("A[453]") == 1 and ev("A[454]") == 0)
run("MSG, CLICKS = {}, {}; R.setTransmit('VHF'); run(3)")
cl = list(ev("CLICKS").values())
check("FM -> VHF: only 3241 %s" % cl, cl == ["3241=1.000", "3241=0.000"] and ev("A[452]") == 1 and ev("A[453]") == 0)
fresh("A[452] = 1; S.icsEdge = 'press'")
run("MSG, CLICKS = {}, {}; R.setTransmit('UHF'); run(3)")
check("a button that selects on the press: the same single press + release", list(ev("CLICKS").values()) == ["3243=1.000", "3243=0.000"] and ev("A[454]") == 1)
fresh("A[452] = 1; S.icsDead[3243] = true")
run("MSG, CLICKS = {}, {}; R.setTransmit('UHF'); run(4)")
cl = list(ev("CLICKS").values())
check("3243 doesn't move the arg: the keybind Radio Select 3246 once %s" % cl,
      cl == ["3243=1.000", "3243=0.000", "3246=1.000", "3246=0.000"] and ev("A[454]") == 1 and "transmitting on the UHF" in msgs()[-1])
fresh("A[452] = 1; S.icsDead[3243] = true; S.icsDead[3246] = true")
run("MSG, CLICKS = {}, {}; R.setTransmit('UHF'); run(4)")
cl = list(ev("CLICKS").values())
check("neither moves it: the reason, no other button clicked %s %s" % (cl, msgs()[-1:]),
      all(c.startswith("3243") or c.startswith("3246") for c in cl) and "didn't go in" in msgs()[-1] and ev("A[452]") == 1)
run("MSG = {}; R.setTransmit('ADF'); run(1)")
check("ADF transmit refused (receive only)", "receive only" in msgs()[-1])

print("== 6. No device (not in the Gazelle)")
fresh("DEV = {}")
m = tune("VHF", "124", 1)
check("can't reach the radio %s" % m[-1:], "can't reach the VHF AM radio" in m[-1])
check("no tuning errors logged", not ev("has(LOG, 'tuning error')"))

print("== 7. Toni's v1.33 log (Syria, Marka 118.100 from 124.000; transmit VHF -> UHF)")
import subprocess, tempfile
OLD = None
try:
    src = subprocess.run(["git", "show", "main:mod/Mods/Services/DCSCrew/Aircraft/SA342/Radio/SA342Radios.lua"], cwd=HERE,
                         capture_output=True, text=True, check=True).stdout
    if 'version = "1.00"' in src:
        fd, OLD = tempfile.mkstemp(suffix=".lua"); os.write(fd, src.encode()); os.close(fd)
except Exception as e:
    print("(v1.00 from git not available: %s)" % e)
def replay(path, lag, clamp="true"):
    # S.clamp: the MHz dial stops at 118 / 143 (with wrap-round v1.00 runs off to 143 instead)
    run(f"reset(); mkdev(); S.lag = {lag}; S.clamp = {clamp}; A[452] = 1; make({'nil' if path is None else repr(path)})")
    run("MSG, CLICKS = {}, {}; R.tune('VHF', 118.1e6); run(40)")
    return ev("S.VHF"), ev("vhfDev()"), msgs()
if OLD:
    run("S_set_old = true")
    results = {}
    for lag in (0.35, 0.5, 0.7):
        k, dv, m = replay(OLD, lag)
        results[lag] = (k, m[-1] if m else "")
    bad = [(l, r) for l, r in results.items() if abs(r[0] - 118.1e6) > 1 and "tuned to 118.100" in r[1]]
    print("  v1.00 with lagging drums:", {l: ("%.3f" % (r[0] / 1e6), r[1]) for l, r in results.items()})
    check("v1.00 reproduces 'tuned 118.100 by dials' while the knobs end elsewhere (drums lagging): %s" % bad, len(bad) > 0)
    run(f"reset(); mkdev(); A[452] = 1; make({OLD!r}); MSG, CLICKS = {{}}, {{}}; R.setTransmit('UHF'); run(3)")
    check("v1.00 transmit VHF -> UHF: 'VHF AM button didn't release' (sent 3241 = 1 only)", "didn't release" in (msgs() or [""])[-1] and ev("A[452]") == 1)
    os.remove(OLD)
for clamp in ("true", "false"):
    for lag in (0, 0.35, 0.5, 0.7, 1.0):
        k, dv, m = replay(None, lag, clamp)
        check(f"v1.01 drums {lag} s behind (clamp {clamp}): knobs and radio on 118.100, said so {m[-1:]}",
              k == 118.1e6 and dv == 118.1e6 and "tuned to 118.100" in m[-1])
for lag in (0.35, 0.7):
    run(f"reset(); mkdev(); S.lag = {lag}; S.vhfDev = false; S.clamp = true; S.sign = -1; make(); MSG = {{}}; R.tune('VHF', 118.1e6); run(60)")
    check(f"v1.01 drums only, {lag} s behind, dials reversed: 118.100 {msgs()[-1:]}", ev("S.VHF") == 118.1e6 and "tuned to 118.100" in msgs()[-1])
run("reset(); mkdev(); S.lag = 0.5; S.vhfDev = false; make(); MSG = {}; R.tune('VHF', 118.1e6); run(60)")
check("v1.01 no get_frequency, drums 0.5 s behind (loop on the drums): 118.100 %s" % msgs()[-1:], ev("S.VHF") == 118.1e6 and "tuned to 118.100" in msgs()[-1])
run("reset(); mkdev(); S.devFollows = false; S.dev = 124e6; make(); MSG = {}; R.tune('VHF', 118.1e6); run(60)")
check("radio doesn't follow the dials: loop on the drums, logged %s" % msgs()[-1:], ev("S.VHF") == 118.1e6 and ev("has(LOG, 'closing the loop on the drums')"))
# 118.075 left by someone after the tune: the post-check retunes once
run("reset(); mkdev(); make(); MSG = {}; R.tune('VHF', 118.1e6); run(12)")
run("S.VHF = 118.075e6; S.hist = {}; MSG = {}; run(1)")
check("post-check: after tuning, logged 'still on it'", ev("has(LOG, '3 s after tuning 118.100 MHz: still on it')"))
run("reset(); mkdev(); S.lag = 0; make(); MSG = {}; R.tune('VHF', 118.1e6); run(2.0)")
run("run(30)")
k = ev("S.VHF")
run("S.VHF = 118.075e6; S.hist = {}")
run("R.tune('VHF', 118.1e6); run(30)")
check("118.075 -> 118.100: one decimals click up %s" % [c for c in ev("CLICKS").values()][-3:], ev("S.VHF") == 118.1e6)
run("reset(); mkdev(); make(); MSG = {}; R.tune('VHF', 118.1e6); run(1)")
run("for i = 1, 400 do T = T + 0.05; R.frame(); if has(LOG, 'tuned 118.100') then break end end")
run("S.VHF = 118.075e6; S.hist = {}; run(5)")
check("moved off within 3 s: 'MOVED OFF', retuned once %s" % msgs()[-1:], ev("has(LOG, 'MOVED OFF')") and ev("S.VHF") == 118.1e6 and "moved off 118.100" in " ".join(msgs()))
# vectors status: tunedTo logs why
lua.execute("""
reset(); mkdev(); make()
R.airfieldFreqs = function(id) return { vhf = 118.1e6, uhf = 253.1e6, fm = 41.55e6, callsign = "Marka" } end
ST1 = R.tunedTo(67); ST1b = R.tunedTo(67); N1 = #LOG
S.VHF = 118.1e6; S.UHF = 253.1e6; ST2 = R.tunedTo(67)
""")
check("tunedTo: 0 with the VHF on 124.000, the reason logged once (not every second)",
      ev("ST1") == 0 and ev("ST1b") == 0 and ev("has(LOG, 'tunedTo airfield 67: VHF wants 118.100 MHz - not on it - reads 124.000 MHz')"))
check("tunedTo: VHF + UHF on Marka = 3, logged on the change", ev("ST2") == 3 and ev("#LOG") > ev("N1") and ev("has(LOG, 'VHF wants 118.100 MHz - on it')"))
d = ev("R.diag('UHF')")
check("UHF diag: raw get_frequency in Hz %s" % d, "get_frequency(UHF_RADIO 30) 253100000 Hz" in d)

print("\nALL PASS" if ok_all else "\nSOME FAILED")
