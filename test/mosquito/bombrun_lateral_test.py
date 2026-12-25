# DCSCrew v1.48 (Toni, 23 Dec) offline test: the Navigator's lateral calls on the Mosquito bomb run.
#   - angle = bearing to the target minus the ground track, whole degrees: within 2 "On target.",
#     3-5 "Come slightly left / right.", 6+ "Come left / right <n> degrees."
#   - the correction slots (BOMB_CORRECTION_INTERVAL, 8 s) go speed, altitude, track in turn, one
#     call per slot
#   - no calls in the last 10 s before release, nor after "Bombs away"
#   - "Turn left / right for track" quiet during the bomb run
# Stand-ins only, not DCS: test/harness.lua (player at 0,0, the 'target' waypoint 40 km north),
# the velocity and position set by hand; spoken pieces decoded from the text flags 7730-7732,
# sound cues from flag 7720 (ids: alt 6-14, speed 15-23, Turn Left / Right for Track 2 / 3;
# the sideslip monitor's pedal calls 4 / 5, from the stand-in wind, are left out).
import math
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

CAPTURE = r'''
SAID, CUES = {}, {}
local set0 = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v)
  set0(f, v)
  f = tostring(f)
  if f == "7730" then
    local len, out = FLAGS["7731"] or 0, {}
    for i = 0, math.ceil(len / 3) - 1 do
      local n = FLAGS[tostring(7732 + i)] or 0
      out[#out + 1] = string.char(math.floor(n / 65536), math.floor(n / 256) % 256, n % 256)
    end
    SAID[#SAID + 1] = { t = timer.getTime(), body = table.concat(out):sub(1, len) }
    set0("7729", v)
  elseif f == "7720" and (tonumber(v) or 0) > 0 then
    CUES[#CUES + 1] = { t = timer.getTime(), id = v }
    set0("7720", 0)
  end
end
POS = { x = 0, y = 3000, z = 0 }
VEL = { x = 120, y = 0, z = 0 }
PLAYER.getPoint = function() return { x = POS.x, y = POS.y, z = POS.z } end
PLAYER.getPosition = function()                -- nose along the velocity: no sideslip calls
  local v = math.sqrt(VEL.x ^ 2 + VEL.z ^ 2)
  return { p = { x = POS.x, y = POS.y, z = POS.z }, x = {x=VEL.x/v,y=0,z=VEL.z/v}, y = {x=0,y=1,z=0}, z = {x=-VEL.z/v,y=0,z=VEL.x/v} } end
PLAYER.getVelocity = function() return { x = VEL.x, y = VEL.y, z = VEL.z } end
function TRACK(deg) VEL.x, VEL.z = 120 * math.cos(math.rad(deg)), 120 * math.sin(math.rad(deg)) end
'''

def new():
    lua = L.LuaRuntime()
    lua.execute(open('harness.lua').read())
    lua.execute("mist.getGroupRoute=function() return {{x=0,y=0,alt=3000,name='Start'},{x=40000,y=0,alt=3000,name='target'},{x=90000,y=0,alt=3000,name='Home'}} end")
    lua.execute(CAPTURE)
    lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
    lua.execute("FLAGS['7725'] = 1; runUntil(3); MSG = {}")
    return lua

def nav(lua): return lua.eval("find(nil, 'Navigator')").id
def bombrun(lua): lua.eval(f"find({nav(lua)}, 'Bomb Run')").cmd()
def now(lua): return lua.eval("timer.getTime()")
def run(lua, s): lua.execute(f"runUntil(timer.getTime() + {s})")
def says(lua, t0): return [(s.t, s.body.split("\1", 1)[1]) for s in lua.eval("SAID").values() if s.t >= t0 and s.body.startswith("say\1")]
def lat(lua, t0): return [(t, b) for t, b in says(lua, t0) if b.startswith("br_")]
def cues(lua, t0): return [(c.t, c.id) for c in lua.eval("CUES").values() if c.t >= t0]
def kind(id_): return "alt" if 6 <= id_ <= 14 else "spd" if 15 <= id_ <= 23 else "turn" if id_ in (2, 3) else str(id_)
def BL(lua):
    lua.execute("""
    function UPV(f, name, depth, seen)
      seen = seen or {}; if seen[f] then return nil end; seen[f] = true
      local i = 1
      while true do
        local k, v = debug.getupvalue(f, i); if not k then return nil end
        if k == name then return v, true end
        if type(v) == "function" and depth > 0 then local r, ok = UPV(v, name, depth - 1, seen); if ok then return r, true end end
        i = i + 1
      end
    end""")
    return lua.eval("UPV(find(find(nil,'Navigator').id,'Bomb Run').cmd, 'CREW_TEXT', 4).BR_LAT")

def UPVAL(lua, name):
    BL(lua)
    r = lua.eval(f"UPV(find(find(nil,'Navigator').id,'Bomb Run').cmd, '{name}', 4)")
    return r[0] if isinstance(r, tuple) else r

print("== 1. The classes (classify): 2 on, 3-5 slightly, 6+ come <n> degrees; + = right")
lua = new()
bl = BL(lua)
cases = {0: "br_on_target", 2.4: "br_on_target", -2.4: "br_on_target", 2.6: "br_slightly_right", -3: "br_slightly_left",
         5.4: "br_slightly_right", -5.6: "br_come_left,d_6,w_degrees", 12: "br_come_right,n_12,w_degrees",
         -25: "br_come_left,n_20,d_5,w_degrees"}
for d, want in cases.items():
    got = ",".join(bl.pieces(bl.classify(d)).values())
    check(f"  {d:+} deg -> {want}", got == want)
check("  text: 'come left 12 degrees'", bl.text(bl.classify(-12)) == "come left 12 degrees")

print("== 2. Bomb run, target 9 deg to the left: speed, altitude, track in turn, 8 s apart")
lua = new()
bombrun(lua)
lua.execute("TRACK(9)")                 # track 009, target due north: 9 left
t0 = now(lua)
run(lua, 50)
seq = sorted([(t, kind(i)) for t, i in cues(lua, t0) if i not in (4, 5)] + [(t, "lat:" + b) for t, b in lat(lua, t0)])
print("    ", [(round(t - t0, 1), k) for t, k in seq])
kinds = [k.split(":")[0] for _, k in seq]
check("speed, altitude, track repeating", len(kinds) >= 6 and kinds[:6] == ["spd", "alt", "lat"] * 2)
gaps = [round(b[0] - a[0], 1) for a, b in zip(seq, seq[1:])]
check("one call per slot, 8 s apart", gaps and all(abs(g - 8) < 0.6 for g in gaps))
check("the track call: 'Come left nine degrees'", all(k == "lat:br_come_left,d_9,w_degrees" for _, k in seq if k.startswith("lat")))
check("no Turn Left / Right for Track during the bomb run", "turn" not in kinds)
msgs = [m for m in lua.eval("MSG").values() if "Bomb Run Correction" in m]
check("correction text has the track part", msgs and msgs[-1].endswith(", come left 9 degrees"))

print("== 3. On track / slightly right")
lua.execute("TRACK(359.2)"); t1 = now(lua); run(lua, 25)
check("within 2 deg: 'On target.'", [b for _, b in lat(lua, t1)][:1] == ["br_on_target"])
lua.execute("TRACK(356)"); t1 = now(lua); run(lua, 25)
check("4 deg right: 'Come slightly right.'", [b for _, b in lat(lua, t1)][:1] == ["br_slightly_right"])

print("== 4. Quiet in the last 10 s before release")
bl = BL(lua)
ttd = bl.ttd()
print("    time to release at 40 km:", round(ttd))
# move to about 12 s before release, then 7 s
step = 120
lua.execute(f"POS.x = {(ttd - 12) * step}")
t2 = now(lua); run(lua, 1.5)
print("    ttd now", round(bl.ttd(), 1))
lua.execute(f"POS.x = POS.x + {5 * step}")     # ~7 s to release (the harness doesn't move the aircraft)
t3 = now(lua); run(lua, 30)
print("    ttd now", round(bl.ttd(), 1))
check("no alt / speed / track call with < 10 s to release", not [x for x in cues(lua, t3) if kind(x[1]) in ("alt", "spd")] and not lat(lua, t3))
check("one log line for it", sum("bomb run corrections quiet" in l for l in lua.eval("LOG").values()) == 1 if lua.eval("LOG") else True)

print("== 5. Stop Bomb Run: Turn for track again; a new run starts with speed")
lua = new()
bombrun(lua); lua.execute("TRACK(30)"); run(lua, 20)
bombrun(lua)                                   # Bomb Run again = stop
if not UPVAL(lua, "NAV_ACTIVE"): lua.eval(f"find({nav(lua)}, 'Nav Updates')").cmd()
dw = lua.eval(f"find({nav(lua)}, 'DCT Waypoint')").id
[c for c in lua.eval(f"children({dw})").values() if c.name.lower().startswith("target")][0].cmd()   # Stop Bomb Run deselects the target (v1.45)
check("bomb run off, nav updates on", not UPVAL(lua, "BombCalcState").active and UPVAL(lua, "NAV_ACTIVE"))
t4 = now(lua); run(lua, 45)
check("after the bomb run: Turn Left for Track (30 deg off)", any(i == 2 for _, i in cues(lua, t4)))
bombrun(lua); t5 = now(lua); run(lua, 10)
first = sorted([(t, kind(i)) for t, i in cues(lua, t5) if kind(i) in ("alt", "spd")] + [(t, "lat") for t, _ in lat(lua, t5)])
check("new run: first call is speed", first and first[0][1] == "spd")

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
