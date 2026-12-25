# DCSCrew minor fix 9 (after v1.27; Toni, 13 Dec) offline test: no automatic steering cues while
# radar vectors are on - neither the "Steer ..., range ..., ... minutes to run" readout (every
# 180 s / on a new nav target) nor "Turn left / right for track". Two sources of vectors:
#   a. the crew's own (Navigator > Nearest > Vectors Final: CREW_TEXT.VEC.on)
#   b. the strip map's (the hook's Common\ATC\ATCVectors.lua; the core sets the global
#      DCSCREW_VEC = { on = true|false } in the crew's env - stood in here)
# The pilot's own request (Status > Say BRG/RNG) still answers, the controller's headings still
# come, a log line says a cue was kept quiet (once a minute per kind), and the cues come back
# when the vectors end.
# Stand-ins only, not DCS: the vectors_test.py harness (airbase, wind, a pilot flying the
# controller's headings, the ATC contact); spoken pieces decoded from the text flags 7730-7732,
# sound cues from flag 7720 (ids 2 / 3 = Turn Left / Right for Track).
import math, os, re

HERE = os.path.dirname(os.path.abspath(__file__))
_V = open(HERE + "/vectors_test.py", encoding="utf-8").read()
exec(_V[:_V.index('print("== 1.')])        # mission_env, vec_on / vec_off, call, items, check, FIELD, NM ...

CAPTURE = r'''
SAID, CUES = {}, {}
local set0 = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v)
  set0(f, v)
  f = tostring(f)
  if f == "7730" then                            -- a text message: decode, acknowledge
    local len, out = FLAGS["7731"] or 0, {}
    for i = 0, math.ceil(len / 3) - 1 do
      local n = FLAGS[tostring(7732 + i)] or 0
      out[#out + 1] = string.char(math.floor(n / 65536), math.floor(n / 256) % 256, n % 256)
    end
    SAID[#SAID + 1] = { t = timer.getTime(), body = table.concat(out):sub(1, len) }
    set0("7729", v)
  elseif f == "7720" and (tonumber(v) or 0) > 0 then -- a sound cue: the mod plays it at once
    CUES[#CUES + 1] = { t = timer.getTime(), id = v }
    set0("7720", 0)
  end
end
function FLY(secs)
  local stop = timer.getTime() + secs
  while timer.getTime() < stop do SIMP.step(0.5); runUntil(timer.getTime() + 0.5) end
end
'''

def said(m, t0=0):
    return [s.body for s in m.eval("SAID").values() if s.t >= t0]
def steers(m, t0=0): return [b for b in said(m, t0) if b.startswith("say\1w_steer")]
def atc(m, t0=0): return [b for b in said(m, t0) if b.startswith("say\1atc_")]
def turns(m, t0=0): return [c.id for c in m.eval("CUES").values() if c.t >= t0 and c.id in (2, 3)]
def quiet_logs(m, kind): return [l for l in m.eval("LOG").values() if ("automatic " + kind + " cue suppressed") in l]
def now(m): return m.eval("timer.getTime()")

def point_off(m, deg=40):
    """head the aircraft so the nav target (Target, 50 km north of the start) is deg to the right"""
    x, z = m.eval("SIMP.x"), m.eval("SIMP.z")
    brg = math.degrees(math.atan2(0 - z, 50000 - x)) % 360
    m.execute(f"SIMP.cmd, SIMP.alt = nil, nil; SIMP.hdg = {(brg - deg) % 360}")

m = mission_env()
m.execute(CAPTURE)
m.execute("""
  local fn = find(find(find(find(nil,'Navigator').id,'Nearest').id,'Vectors Final').id,'Stop Vectors').cmd
  local i = 1
  while true do
    local n, v = debug.getupvalue(fn, i); if not n then break end
    if n == 'CREW_TEXT' then CT = v end; i = i + 1
  end
  function CREW_TEXT_VEC_ON() return CT.VEC.on end""")   # CREW_TEXT is local to the chunk; the menu closure reaches it
m.execute("SIMP.x, SIMP.z = %r, %r" % (FIELD[0] + 30 * NM * math.cos(math.radians(70)), FIELD[1] + 30 * NM * math.sin(math.radians(70))))
point_off(m)
call(m, "Navigator", "DCT Waypoint", "Refresh WPTs")
call(m, "Navigator", "DCT Waypoint", [n for n in items(m, "Navigator", "DCT Waypoint") if n.startswith("Target")][0])
call(m, "Navigator", "Nav Updates")

print("== 1. No vectors: automatic cues as before")
t0 = now(m); m.execute("FLY(200)")
print("    steer readouts:", len(steers(m, t0)), " turn cues:", turns(m, t0))
check("steer readout on the new nav target and after 180 s (2)", len(steers(m, t0)) == 2)
check("turn right cues (target to the right), 20 s apart", len(turns(m, t0)) >= 5 and set(turns(m, t0)) == {3})
check("no 'cue suppressed' log yet", not quiet_logs(m, "steer") and not quiet_logs(m, "turn"))

print("== 2. The crew's own vectors (Nearest > Vectors Final): automatic cues quiet")
m.execute("SIMP.alt = nil")
select_divert(m); t1 = now(m); vec_on(m)
check("vectors on", m.eval("CT.VEC.on") == True)
m.execute("FLY(400)")
ctrl = [s for s in msgs(m) if s.startswith("Controller:")]
print("    controller:", ctrl[:3], "... (%d)" % len(ctrl))
print("    steer readouts:", len(steers(m, t1)), " turn cues:", turns(m, t1), " ATC pieces:", len(atc(m, t1)))
check("vectors still on after 400 s (not complete yet)", m.eval("CT.VEC.on") == True)
check("no automatic steer readout in 400 s of vectors", steers(m, t1) == [])
check("no turn cue in 400 s of vectors", turns(m, t1) == [])
check("the controller's headings still come (text and ATC pieces)", len(ctrl) >= 2 and len(atc(m, t1)) >= 2)
ls, lt = quiet_logs(m, "steer"), quiet_logs(m, "turn")
print("    log:", (ls or ["-"])[0], "|", (lt or ["-"])[0])
check("log: 'Navigator: vectors on - automatic steer cue suppressed' (once a minute at most)", 1 <= len(ls) <= 7
      and ls[0].startswith("INFO Navigator: vectors on - automatic steer cue suppressed"))
check("log: turn cue suppressed, rate-limited (<= 1 per minute)", 1 <= len(lt) <= 7)
t2 = now(m); call(m, "Navigator", "Status", "Say BRG/RNG"); m.execute("FLY(2)")
check("requested Say BRG/RNG still answers during vectors", len(steers(m, t2)) == 1)

print("== 3. Vectors stopped: the cues come back")
vec_off(m); point_off(m)
t3 = now(m); m.execute("FLY(10)")
check("no saved-up steer readout right after the vectors end (next one after the normal interval)", steers(m, t3) == [])
m.execute("FLY(190)")
print("    steer readouts:", len(steers(m, t3)), " turn cues:", turns(m, t3))
check("off", m.eval("CT.VEC.on") is False)
check("automatic steer readout again within 180 s", len(steers(m, t3)) >= 1)
check("turn cues again", len(turns(m, t3)) >= 5)

print("== 4. The strip map's vectors (hook engine): DCSCREW_VEC = { on = true } from the core")
m.execute("DCSCREW_VEC = { on = true, t = 0 }"); point_off(m)
t4 = now(m); m.execute("FLY(400)")
print("    steer readouts:", len(steers(m, t4)), " turn cues:", turns(m, t4))
check("no automatic steer readout, no turn cue while DCSCREW_VEC.on", steers(m, t4) == [] and turns(m, t4) == [])
t5 = now(m); call(m, "Navigator", "Status", "Say BRG/RNG"); m.execute("FLY(2)")
check("requested Say BRG/RNG still answers", len(steers(m, t5)) == 1)
m.execute("DCSCREW_VEC = { on = false, t = 0 }"); point_off(m)
t6 = now(m); m.execute("FLY(200)")
check("DCSCREW_VEC.on false: steer readout and turn cues back", len(steers(m, t6)) >= 1 and len(turns(m, t6)) >= 5)

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
