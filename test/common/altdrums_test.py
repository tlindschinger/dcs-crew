# DCSCrew offline test (v1.12; Toni, OH-6A: the altimeter drums read right but the
# reference-altitude reading jumps 1000 ft): counter drums in Altitude/RefAlt.lua.
#   1. profiles: the OH-6A has altimeterArgs.drums = "auto"; the Mosquito, UH-1H and Mi-8 have no
#      drums setting (smooth / metric, as before)
#   2. the smooth decode is unchanged (the v0.33 formula, re-done here in Python) and a module
#      without drums never samples and always uses it
#   3. both decodes around 999/1000, 1999/2000, 9999/10000 (and 19,999/20,000, below zero) and
#      across x500-x899, with each drum ahead or behind by up to 0.4 of a digit
#   4. "auto": learning from the drum fraction while the pointer is in x300-x700, the latest
#      sample's model before the lock, the lock after 5 in a row, ambiguous samples ignored,
#      a later flip after 5 in a row of the other kind (logged), readings right on a climb
#   5. raw log with the callouts off ("auto" only) naming the model; smooth aircraft read nothing
#      while the callouts are off; mission start restarts the sample / raw-log timers
# Stand-ins only (made-up drum values for both models), nothing here runs DCS.
import os, re, math, lupa.lua51 as L
from env import check, done

TOP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODULE = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "Altitude", "RefAlt.lua")
AC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Aircraft")

print("== 1. Profiles")
def alt_args(a):
    m = re.search(r"^\s*altimeterArgs\s*=\s*(\{[^\n]*\})", open(os.path.join(AC, a, "profile.lua"), encoding="utf-8").read(), re.M)
    return m.group(1) if m else None
src = {a: alt_args(a) for a in ("Mosquito", "UH-1H", "Mi-8MT", "OH-6A")}
print("   ", src)
check("OH-6A: altimeterArgs = { 304, 325, 326, drums = \"auto\" }", src["OH-6A"] == '{ 304, 325, 326, drums = "auto" }')
check("UH-1H { 180, 179, 178 }, Mi-8 metric, Mosquito default: no drums setting",
      src["UH-1H"] == "{ 180, 179, 178 }" and "metres = true" in src["Mi-8MT"] and "drums" not in src["Mi-8MT"]
      and src["Mosquito"] is None)

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().MODULE = MODULE
lua.execute(r'''
-- stand-in altimeter: pointer = (ft mod 1000) / 1000; drums "smooth" turn with it, "odometer"
-- drums stay on their digit and roll from x900 (1000 ft drum) / x9,900 (10,000 ft drum);
-- E1 / E2 = drum 1 / 2 ahead (+) or behind (-), in digits
function enc(ft, model, e1, e2)
  e1, e2 = e1 or 0, e2 or 0
  local p = (ft % 1000) / 1000
  local d1, d2
  if model == "odometer" then
    local f, a10 = ft % 1000, ft % 10000
    d1 = math.floor(a10 / 1000) + (f >= 900 and (f - 900) / 100 or 0)
    d2 = math.floor((ft % 100000) / 10000) + (a10 >= 9900 and (a10 - 9900) / 100 or 0)
  else
    d1 = (ft % 10000) / 1000
    d2 = (ft % 100000) / 10000
  end
  return p, ((d1 + e1) / 10) % 1, ((d2 + e2) / 10) % 1
end
function make(args)
  local E = { T = 0, ALT = 1000, MODEL = "smooth", E1 = 0, E2 = 0, LOGS = {}, CFG = {}, READS = 0 }
  local A = args or {}
  E.M = dofile(MODULE)({ log = function(m) E.LOGS[#E.LOGS + 1] = m end, config = E.CFG, saveConfig = function() end,
    now = function() return E.T end,
    argument = function(n)
      E.READS = E.READS + 1
      local p, d1, d2 = enc(E.ALT, E.MODEL, E.E1, E.E2)
      local a = E.M and E.M.ARGS or A
      if n == (a[1] or 68) then return p elseif n == (a[2] or 69) then return d1 elseif n == (a[3] or 70) then return d2 end
      return 0
    end,
    trueAltFt = function() return E.ALT + 200 end, bombRun = function() return false end,
    voice = function() end, outText = function() end, altArgs = args, crew = "Copilot" })
  -- fly to ft at fpm, frames every 0.1 s; returns the worst |reading - altitude| seen (altitude())
  function E.fly(to, fpm, check_each)
    local worst = 0
    local step = (to >= E.ALT and 1 or -1) * fpm / 600
    while (step > 0 and E.ALT < to) or (step < 0 and E.ALT > to) do
      E.T = E.T + 0.1
      E.ALT = (step > 0) and math.min(to, E.ALT + step) or math.max(to, E.ALT + step)
      E.M.frame()
      if check_each then
        local a = E.M.altitude()
        if a then worst = math.max(worst, math.abs(a - E.ALT)) end
      end
    end
    return worst
  end
  function E.hold(sec) local t0 = E.T; while E.T < t0 + sec - 1e-9 do E.T = E.T + 0.1; E.M.frame() end end
  function E.logs(pat) local n = 0; for _, l in ipairs(E.LOGS) do if l:find(pat, 1, true) then n = n + 1 end end; return n end
  return E
end
''')

def old_smooth(p100, p1000, p10000):        # the v0.33 decode, as it was
    fine = (p100 % 1) * 1000
    n1 = math.floor(((p1000 % 1) * 10000 - fine) / 1000 + 0.5) % 10
    a = n1 * 1000 + fine
    n2 = math.floor(((p10000 % 1) * 100000 - a) / 10000 + 0.5) % 10
    a = n2 * 10000 + a
    return a - 100000 if a > 90000 else a

print("== 2. Smooth decode unchanged; no drums setting = smooth, no sampling")
S = lua.eval("make(nil)")
M = S.M
enc = lua.eval("enc")
grid = [(ft, e) for ft in range(-900, 30001, 37) for e in (-0.4, -0.2, 0, 0.2, 0.4)]
diff = [(ft, e) for ft, e in grid if abs(M.decodeAltimeter(*enc(ft, "smooth", e, e)) - old_smooth(*enc(ft, "smooth", e, e))) > 1e-6]
check("decodeAltimeter = the v0.33 formula (%d altitudes x 5 drum offsets) %s" % (len(grid) // 5, diff[:3] or ""), not diff)
o = [old_smooth(*enc(ft, "odometer")) for ft in (1600, 9600)]
check("decodeAltimeter on odometer drums still as before: 1600 -> %d, 9600 -> %d (Toni's jump)" % tuple(o),
      (M.decodeAltimeter(*enc(1600, "odometer")), M.decodeAltimeter(*enc(9600, "odometer"))) == (600, -1400) and o == [600, -1400])
check("no drums setting: DRUMS smooth, model smooth, locked, decode = decodeAltimeter",
      (M.DRUMS, M.drumModel, M.drumLocked) == ("smooth", "smooth", True)
      and M.decode(lua.table(*enc(1600, "odometer"))) == 600)
S.ALT, S.MODEL = 300, "odometer"
lua.eval("function(E) E.fly(12000, 1000) end")(S)
check("smooth aircraft: no samples on an odometer climb (sampleDrums nil, model smooth, no drums log)",
      M.sampleDrums(0.5, 0.0) is None and M.drumModel == "smooth" and S.logs("drums") == 0)
check("smooth aircraft, callouts off: the altimeter isn't read and nothing is logged", S.READS == 0 and len(S.LOGS) == 0)
U = lua.eval("make({ 180, 179, 178 })")
check("UH-1H args: DRUMS smooth", U.M.DRUMS == "smooth" and U.M.drumModel == "smooth")
MI = lua.eval("make({ 20, 19, metres = true })")
check("Mi-8 metric args: DRUMS smooth (drums ignored for metres)", MI.M.DRUMS == "smooth")
MX = lua.eval("make({ 20, 19, metres = true, drums = 'auto' })")
check("metres + drums = 'auto': still smooth (two-pointer metric decode)", MX.M.DRUMS == "smooth" and MX.M.drumLocked)

print("== 3. Both decodes at the rollovers and across x500-x899, drums ahead / behind by up to 0.4 digit")
OFFS = [-0.4, -0.3, -0.2, -0.1, 0, 0.1, 0.2, 0.3, 0.4]
ROLL = [990, 999, 999.9, 1000, 1001, 1010, 1990, 1999, 1999.9, 2000, 2001, 2010,
        9900, 9950, 9990, 9999, 9999.9, 10000, 10001, 10010, 19990, 19999, 20000, 20001, -100, -1, 0]
MID = list(range(500, 900, 25)) + [1500, 1650, 1899, 2500, 2899, 5550, 9500, 9899, 12650, 19899, 29550]
def worst(fn, model, alts):
    bad = []
    for ft in alts:
        for e1 in OFFS:
            for e2 in OFFS:
                r = fn(*enc(ft, model, e1, e2))
                if abs(r - ft) > 0.01: bad.append((ft, e1, e2, round(r, 1)))
    return bad
b = worst(M.decodeOdometer, "odometer", ROLL)
check("odometer decode at 999/1000, 1999/2000, 9999/10000, 19,999/20,000, -100 (%d cases) %s" % (len(ROLL) * 81, b[:3] or ""), not b)
b = worst(M.decodeOdometer, "odometer", MID)
check("odometer decode across x500-x899 (%d cases) %s" % (len(MID) * 81, b[:3] or ""), not b)
b = worst(M.decodeAltimeter, "smooth", ROLL + MID)
check("smooth decode, smooth drums, same altitudes (%d cases) %s" % (len(ROLL + MID) * 81, b[:3] or ""), not b)
b = [ft for ft in MID if ft % 1000 > 500 and abs(M.decodeAltimeter(*enc(ft, "odometer")) - ft) < 999]
check("(why: the smooth decode reads odometer drums 1000 ft or more out above x500, to x899) %s" % (b or ""), not b)

print("== 4. drums = \"auto\": learning")
A = lua.eval("make({ 304, 325, 326, drums = 'auto' })")
AM = A.M
check("start: auto, smooth model, not locked", (AM.DRUMS, AM.drumModel, AM.drumLocked) == ("auto", "smooth", False))
check("v1.40: pointer outside x150-x850: no sample", AM.sampleDrums(0.10, 0.0) is None and AM.sampleDrums(0.90, 0.0) is None)
check("v1.40: x250 with the drum between digit and pointer (frac 0.12): no sample (edges need 0.05)", AM.sampleDrums(0.25, 0.012) is None)
A.T = 10
check("x500, drum on its digit (frac 0.02): odometer sample, used at once, not locked",
      AM.sampleDrums(0.5, 0.102) == "odometer" and AM.drumModel == "odometer" and not AM.drumLocked)
check("a second sample within 1 s is ignored", AM.sampleDrums(0.5, 0.15) is None)
A.T = 11
check("x500, drum frac 0.62 (0.12 from 0.5): smooth sample, used at once (latest sample)",
      AM.sampleDrums(0.5, 0.162) == "smooth" and AM.drumModel == "smooth")
A.T = 12
check("x500, drum frac 0.3: neither (ambiguous), model unchanged", AM.sampleDrums(0.5, 0.13) is None and AM.drumModel == "smooth")
for i in range(3):
    A.T = 13 + i
    AM.sampleDrums(0.5, 0.15)
check("4 smooth in a row: still learning", AM.drumLocked is False and A.logs("drums look") == 0)
A.T = 16
AM.sampleDrums(0.6, 0.16)
print("   ", [l for l in A.LOGS.values() if "drums" in l])
check("5th smooth in a row: locked, logged 'RefAlt: altimeter drums look smooth (5 samples in a row)'",
      AM.drumLocked is True and AM.drumModel == "smooth" and A.logs("RefAlt: altimeter drums look smooth (5 samples in a row)") == 1)
for i in range(4):
    A.T = 17 + i
    AM.sampleDrums(0.5, 0.101)
check("locked: 4 odometer samples in a row don't change it", AM.drumModel == "smooth" and AM.drumLast == "odometer")
A.T = 21
AM.sampleDrums(0.5, 0.199)
check("5th: switched to odometer, logged 'drums now look odometer (were smooth ...)'",
      AM.drumModel == "odometer" and A.logs("RefAlt: altimeter drums now look odometer (were smooth") == 1)

print("== 4b. v1.40: Toni's OH-6A hover at 1842 ft (raw 304=0.8419 325=0.1000 326=0.0000)")
H = lua.eval("make({ 304, 325, 326, drums = 'auto' })")
HM = H.M
kinds = []
for i in range(5):
    H.T = 10 + 1.1 * i
    kinds.append(HM.sampleDrums(0.8419, 0.1000))
check("x842 with the drum on its digit: odometer samples (the edges learn now)", kinds == ["odometer"] * 5)
check("... 5 in a row lock odometer, logged", HM.drumModel == "odometer" and HM.drumLocked
      and any("drums look odometer" in l for l in H.LOGS.values()))
check("odometer decode of Toni's values: 1842 ft (smooth said 842)", round(HM.decode(lua.table(0.8419, 0.1000, 0.0))) == 1842
      and round(HM.decodeAltimeter(0.8419, 0.1000, 0.0)) == 842)
check("smooth drums at x200 / x800 (frac = pointer): smooth samples", (lambda X: [X.M.sampleDrums(0.2, 0.12), (setattr(X, "T", 5), X.M.sampleDrums(0.8, 0.18))[1]])(lua.eval("make({ 304, 325, 326, drums = 'auto' })")) == ["smooth", "smooth"])
R = lua.eval("make({ 304, 325, 326, drums = 'auto' })")
RM = R.M
n0 = len(R.LOGS)
for i in range(20):                                   # the smooth model still in use: every reading corrected
    RM.resolve(842, 1842 - 30, 1 + 0.5 * i)
rl = [l for l in list(R.LOGS.values())[n0:] if "drum rollover" in l]
check("a steady run of the same correction (20 readings, 10 s): logged once, not twice a second", len(rl) == 1)
RM.resolve(1842, 1842 - 30, 12)                         # correct for a moment
RM.resolve(842, 1842 - 30, 12.5)                        # and the correction again
rl = [l for l in R.LOGS.values() if "drum rollover" in l]
check("it stops and comes back: logged again", len(rl) == 2)

print("== 5. drums = \"auto\" on a climb, callouts off (frames only)")
for model in ("odometer", "smooth"):
    E = lua.eval("make({ 304, 325, 326, drums = 'auto' })")
    E.ALT, E.MODEL = 0, model
    w = lua.eval("function(E) return E.fly(12000, 1000, true) end")(E)
    print("    %s: worst error %.2f ft, model %s, locked %s; %s" % (model, w, E.M.drumModel, E.M.drumLocked,
          [l for l in E.LOGS.values() if "drums look" in l]))
    check("%s drums: climb 0 -> 12,000 ft at 1000 fpm read right all the way (worst %.2f ft)" % (model, w), w < 0.01)
    check("%s drums: learned, locked and logged once" % model,
          E.M.drumModel == model and E.M.drumLocked and E.logs("RefAlt: altimeter drums look " + model) == 1 and E.logs("now look") == 0)
    raw = [l for l in E.LOGS.values() if "altimeter raw" in l]
    print("   ", raw[-1] if raw else None)
    check("%s: raw log with the callouts off, once a minute, names the model and both readings" % model,
          len(raw) == 12 and raw[-1].startswith("RefAlt: altimeter raw 304=") and "325=" in raw[-1] and "326=" in raw[-1]
          and ("(drums %s, locked; smooth " % model) in raw[-1] and "odometer " in raw[-1])
    check("%s: callouts still off, no calls" % model, E.M.on is False and E.M.status == "")
E = lua.eval("make({ 304, 325, 326, drums = 'auto' })")
E.ALT, E.MODEL, E.E1, E.E2 = 0, "odometer", -0.05, -0.05
w = lua.eval("function(E) return E.fly(6000, 1000, true) end")(E)
check("odometer drums lagging 0.05 digit: learned odometer, read right (worst %.2f ft)" % w, E.M.drumModel == "odometer" and w < 0.01)
E.T, n0 = 0, E.logs("altimeter raw")          # next mission: model time from 0 again
E.M.missionStart()
lua.eval("function(E) E.hold(61) end")(E)
check("mission start: model time from 0 - raw log and sampling go on, the learned model stays",
      E.logs("altimeter raw") > n0 and E.M.drumModel == "odometer" and E.M.drumLocked)
F = lua.eval("make({ 304, 325, 326, drums = 'odometer' })")
F.ALT, F.MODEL = 0, "odometer"
w = lua.eval("function(E) return E.fly(3000, 1000, true) end")(F)
check("drums = 'odometer' (fixed): no learning, reads odometer drums right (worst %.2f ft)" % w,
      F.M.drumModel == "odometer" and F.M.drumLocked and F.logs("drums look") == 0 and w < 0.01)

done()
