# DCSCrew offline test (v1.13; Toni, OH-6A: "sometimes gives a 1,000 feet
# below call when another call is given", dcs.log 15:51:22 "A thousand feet below (-41 ft)", then
# "Five hundred below (1011)"). Altitude/RefAlt.lua with counter drums:
#   1. the bug reproduced: a stepping 1000 ft drum (325 = 0.1000 exactly, as in Toni's raw log)
#      that steps a little before / after the 100 ft drum (304) wraps decodes 1000 ft out
#   2. replay of Toni's flight around a 1500 ft reference, climbing 900 -> 2100 and descending
#      2100 -> 900, with 325 leading and lagging the wrap by 20 / 60 ft: every reading within
#      1 ft, the calls exactly 500 / 200 below, 200 / 500 above (and back), no 1000 ft call
#   3. the 10,000 ft rollover with 325 and 326 both leading / lagging; no true altitude at all
#   4. one bad sample (300+ ft jump) ignored and logged; a lasting shift (new pressure setting)
#      re-anchors after 2 s
#   5. band debounce (all aircraft): a band held under 1 s gives no call, 1 s or more does
#   6. smooth pointers (no drums setting) have no continuity step; mission start forgets the
#      last reading
# Stand-ins only (made-up drum values), nothing here runs DCS.
import os, lupa.lua51 as L
from env import check, done

TOP = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODULE = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "Altitude", "RefAlt.lua")

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.globals().MODULE = MODULE
lua.execute(r'''
-- stand-in OH-6A altimeter: 304 = (ft mod 1000) / 1000; 325 / 326 step a whole digit (0.1) at
-- x000 / x0,000 ft, each E1 / E2 ft early (+, leading on a climb) or late (-)
function enc(ft, e1, e2)
  local p = (ft % 1000) / 1000
  local d1 = math.floor((ft + (e1 or 0)) / 1000) % 10
  local d2 = math.floor((ft + (e2 or 0)) / 10000) % 10
  return p, d1 / 10, d2 / 10
end
function make(drums, args)
  local E = { T = 0, ALT = 900, E1 = 0, E2 = 0, GLITCH = 0, SHIFT = 0, TRUE = true, LOGS = {}, VOICE = {}, CFG = {} }
  args = args or { 304, 325, 326, drums = drums }
  E.M = dofile(MODULE)({ log = function(m) E.LOGS[#E.LOGS + 1] = m end, config = E.CFG, saveConfig = function() end,
    now = function() return E.T end,
    argument = function(n)
      local p, d1, d2 = enc(E.ALT + E.SHIFT + E.GLITCH, E.E1, E.E2)
      if n == args[1] then return p elseif n == args[2] then return d1 elseif n == args[3] then return d2 end
      return 0
    end,
    trueAltFt = function() if E.TRUE then return E.ALT - 25 end end,   -- altimeter reads 25 ft above true
    bombRun = function() return false end,
    voice = function(f) E.VOICE[#E.VOICE + 1] = f end, outText = function() end, altArgs = args, crew = "Copilot" })
  -- fly to ft at fpm, a frame every 0.1 s; returns the worst |altitude() - shown altitude|
  function E.fly(to, fpm)
    local worst = 0
    local step = (to >= E.ALT and 1 or -1) * fpm / 600
    while (step > 0 and E.ALT < to) or (step < 0 and E.ALT > to) do
      E.T = E.T + 0.1
      E.ALT = (step > 0) and math.min(to, E.ALT + step) or math.max(to, E.ALT + step)
      E.M.frame()
      local a = E.M.altitude()
      if a then worst = math.max(worst, math.abs(a - E.ALT - E.SHIFT)) end
    end
    return worst
  end
  function E.hold(sec) local t0 = E.T; while E.T < t0 + sec - 1e-9 do E.T = E.T + 0.1; E.M.frame() end end
  function E.said() local r = {}; for i, f in ipairs(E.VOICE) do r[i] = f end; E.VOICE = {}; return r end
  function E.logs(pat) local n = 0; for _, l in ipairs(E.LOGS) do if l:find(pat, 1, true) then n = n + 1 end end; return n end
  return E
end
''')
enc = lua.eval("enc")
make = lua.eval("make")
said = lambda E: list(lua.eval("function(E) return E.said() end")(E).values())
fly = lambda E, to, fpm: lua.eval("function(E, a, b) return E.fly(a, b) end")(E, to, fpm)
hold = lambda E, s: lua.eval("function(E, s) E.hold(s) end")(E, s)

print("== 1. The bug: stepping drums decode 1000 ft out near a rollover")
E = make("odometer")
M = E.M
check("Toni's raw sample 304=0.7694 325=0.1000 -> 1769 ft", round(M.decode(lua.table(0.7694, 0.1, 0.0))) == 1769)
bad = [(ft, e, round(M.decodeOdometer(*enc(ft, e, e)))) for ft in (959, 1952, 1979, 2010, 1010) for e in (-60, 0, 60)
       if abs(M.decodeOdometer(*enc(ft, e, e)) - ft) > 500]
print("    decoded 1000 ft out:", bad)
check("959 ft decodes as -41 (the log's 'A thousand feet below (-41 ft)')", (959, 0, -41) in bad)
check("1952 / 1979 ft decode as 952 / 979 (the log's 'Five hundred below (952)' / '(979)')",
      (1952, 0, 952) in bad and (1979, 0, 979) in bad)
check("continuity is on for counter drums ('odometer' and 'auto'), off for smooth pointers",
      M.CONT is True and make("auto").M.CONT is True and lua.eval("make(nil, {180, 179, 178}).M.CONT") is False)

print("== 2. Replay around a 1500 ft reference: climb and descent, 325 leading and lagging")
CLIMB = ["ref_500_below.ogg", "ref_200_below.ogg", "ref_200_above.ogg", "ref_500_above.ogg"]
DESC = ["ref_500_above.ogg", "ref_200_above.ogg", "ref_200_below.ogg", "ref_500_below.ogg"]
for drums in ("odometer", "auto"):
    for e in (-60, -20, 20, 60):
        E = make(drums); E.E1 = e
        if drums == "auto":                      # learn the drums first (x300-x700 samples)
            E.ALT = 400; hold(E, 8); fly(E, 900, 1500)
        E.ALT = 900; hold(E, 3)
        E.M.setRef(1500); E.M.set("on"); hold(E, 3); said(E)
        w1 = fly(E, 2100, 1900); hold(E, 4); s1 = said(E)
        w2 = fly(E, 900, 2800); hold(E, 4); s2 = said(E)
        tag = "%s, 325 %s %d ft" % (drums, "early" if e > 0 else "late", abs(e))
        check("%s: readings within 1 ft (worst %.1f / %.1f)" % (tag, w1, w2), w1 < 1 and w2 < 1)
        check("%s: climb calls %s" % (tag, s1 if s1 != CLIMB else "500b 200b 200a 500a"), s1 == CLIMB)
        check("%s: descent calls %s" % (tag, s2 if s2 != DESC else "500a 200a 200b 500b"), s2 == DESC)
        check("%s: no 1000 ft call, rollovers logged" % tag,
              E.logs("A thousand") == 0 and E.logs("drum rollover: decoded") >= 1 and E.logs("altimeter jump") == 0)

print("== 3. 10,000 ft rollover, both drums leading / lagging; no true altitude")
for e1, e2 in ((40, 40), (-40, -40), (40, -40), (-40, 40), (0, 60), (0, -60)):
    E = make("odometer"); E.E1, E.E2 = e1, e2
    E.ALT = 9700; hold(E, 2)
    w = max(fly(E, 10300, 2000), fly(E, 9700, 2000))
    check("9,700 <-> 10,300 ft, 325 %+d / 326 %+d ft: within 1 ft (worst %.1f)" % (e1, e2, w), w < 1)
E = make("odometer"); E.TRUE = False; E.E1 = -50
E.ALT = 850; hold(E, 2)
w = max(fly(E, 2150, 2000), fly(E, 850, 2000))
check("no true altitude: 850 <-> 2,150 ft by continuity alone, within 1 ft (worst %.1f)" % w, w < 1)

print("== 4. One bad sample ignored; a lasting shift re-anchors")
E = make("odometer")
E.ALT = 1300; hold(E, 3); E.M.setRef(1500); E.M.set("on"); hold(E, 3); said(E)
a0 = E.M.altitude()[0]
E.GLITCH = 450; hold(E, 0.5); a1 = E.M.altitude()[0]; E.GLITCH = 0; hold(E, 3)
check("450 ft glitch for one poll: reading held (%.0f -> %.0f), logged, no call" % (a0, a1),
      abs(a1 - 1300) < 1 and E.logs("RefAlt: altimeter jump 1300 -> 1750") >= 1 and said(E) == [])
E.SHIFT = 400; hold(E, 1.5)
check("400 ft shift (new pressure setting): held at first", abs(E.M.altitude()[0] - 1300) < 1)
hold(E, 2)
check("after 2 s: re-anchored on true altitude + offset, reads 1700", abs(E.M.altitude()[0] - 1700) < 1
      and E.logs("re-anchored on true altitude + offset: 1700") == 1)

print("== 5. Band debounce: under 1 s no call, 1 s or more a call")
lua.execute('''function smoothArg(E) return function(n)
  local ft = E.ALT
  if n == 180 then return (ft % 1000) / 1000 elseif n == 179 then return (ft % 10000) / 10000 else return (ft % 100000) / 100000 end
end end''')
E = lua.eval('''function()  -- smooth pointers (UH-1H args): debounce only
  local E = make(nil, {180, 179, 178})
  E.M = dofile(MODULE)({ log = function(m) E.LOGS[#E.LOGS + 1] = m end, config = E.CFG, saveConfig = function() end,
    now = function() return E.T end, argument = smoothArg(E), trueAltFt = function() return E.ALT end,
    bombRun = function() return false end, voice = function(f) E.VOICE[#E.VOICE + 1] = f end,
    altArgs = {180, 179, 178}, crew = "Copilot" })
  return E end''')()
E.ALT = 1500; hold(E, 1); E.M.setRef(1500); E.M.set("on"); hold(E, 3); said(E)
E.ALT = 1720; hold(E, 0.6); E.ALT = 1600; hold(E, 4)
check("+220 ft for 0.6 s: no call", said(E) == [] and E.M.band == 0)
E.ALT = 1720; hold(E, 0.9)
check("+220 ft: not called within the first second", said(E) == [])
hold(E, 1)
check("+220 ft held: 'Two hundred feet above' after about 1 s", said(E) == ["ref_200_above.ogg"] and E.M.band == 200)
check("smooth pointers: no continuity step (CONT false)", E.M.CONT is False and E.logs("drum rollover") == 0)

print("== 6. Mission start forgets the last reading (the offset stays)")
E = make("odometer"); E.ALT = 1300; E.M.altitude()     # callouts off: read once
check("reading accepted", E.M.acc.alt is not None and abs(E.M.acc.alt - 1300) < 1 and abs(E.M.acc.offset - 25) < 1)
E.M.missionStart()
check("after mission start: no last reading, offset kept", E.M.acc.alt is None and abs(E.M.acc.offset - 25) < 1)

done()
