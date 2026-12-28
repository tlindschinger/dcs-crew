# DCSCrew v1.51 (Toni, 25 Dec) offline test: the bomb run ends once past the target when the next route
# waypoint is chosen (the strip map's Follow does that: DCT Waypoint, as Next Leg) -
#   - the 'Target' waypoint found by Bomb Run keeps its route index, so the route sent to the strip map has
#     it as the active waypoint ("a,2"), and Follow knows which leg comes next
#   - past the target (bombs away, or the target more than 90 deg off the track), choosing another waypoint
#     ends the bomb run: steering to it, Nav Updates as before Bomb Run, bomb doors closed (flag 7701 = 2)
#   - before the target, choosing another waypoint doesn't end the run (as before)
# Stand-ins only, not DCS: test/harness.lua, position / velocity set by hand; texts from flags 7730-7732.
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

CAPTURE = r'''
SAID = {}
local set0 = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v)
  set0(f, v)
  if tostring(f) == "7730" then
    local len, out = FLAGS["7731"] or 0, {}
    for i = 0, math.ceil(len / 3) - 1 do
      local n = FLAGS[tostring(7732 + i)] or 0
      out[#out + 1] = string.char(math.floor(n / 65536), math.floor(n / 256) % 256, n % 256)
    end
    SAID[#SAID + 1] = table.concat(out):sub(1, len)
    set0("7729", v)
  end
end
coord = coord or { LOtoLL = function(p) return 42 + p.x / 111000, 41 + p.z / 82000, 0 end }   -- stand-in
POS = { x = 0, y = 3000, z = 0 }
VEL = { x = 120, y = 0, z = 0 }
PLAYER.getPoint = function() return { x = POS.x, y = POS.y, z = POS.z } end
PLAYER.getPosition = function() return { p = { x = POS.x, y = POS.y, z = POS.z }, x = {x=1,y=0,z=0}, y = {x=0,y=1,z=0}, z = {x=0,y=0,z=1} } end
PLAYER.getVelocity = function() return { x = VEL.x, y = VEL.y, z = VEL.z } end
function UPV(f, name, depth, seen)
  seen = seen or {}; if seen[f] then return nil end; seen[f] = true
  local i = 1
  while true do
    local k, v = debug.getupvalue(f, i); if not k then return nil end
    if k == name then return v, true end
    if type(v) == "function" and depth > 0 then local r, ok = UPV(v, name, depth - 1, seen); if ok then return r, true end end
    i = i + 1
  end
end
'''

def new():
    lua = L.LuaRuntime()
    lua.execute(open('harness.lua').read())
    lua.execute("mist.getGroupRoute=function() return {{x=0,y=0,alt=3000,name='Start'},{x=40000,y=0,alt=3000,name='Target'},{x=90000,y=0,alt=3000,name='Home'}} end")
    lua.execute(CAPTURE)
    lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
    lua.execute("FLAGS['7725'] = 1; runUntil(3); MSG = {}")
    return lua

def nav(lua): return lua.eval("find(nil, 'Navigator')").id
def cmd(lua, name): lua.eval(f"find({nav(lua)}, '{name}')").cmd()
def up(lua, name):
    r = lua.eval(f"UPV(find(find(nil,'Navigator').id,'Bomb Run').cmd, '{name}', 5)")
    return r[0] if isinstance(r, tuple) else r
def dct(lua, label):
    lua.eval(f"find({nav(lua)}, 'DCT Waypoint')").id
    wp = lua.eval(f"find({nav(lua)}, 'DCT Waypoint')").id
    item = [c for c in lua.eval(f"children({wp})").values() if c.name.startswith(label)][0]
    item.cmd()
def run(lua, s): lua.execute(f"runUntil(timer.getTime() + {s})")
def routes(lua): return [s for s in lua.eval("SAID").values() if s.startswith("route\1")]

for navOn in (True, False):
    print(f"== Nav Updates {'ON' if navOn else 'OFF'} before Bomb Run")
    lua = new()
    if bool(up(lua, "NAV_ACTIVE")) != navOn: cmd(lua, "Nav Updates")
    check(f"  nav updates {'on' if navOn else 'off'}", bool(up(lua, "NAV_ACTIVE")) == navOn)
    cmd(lua, "Bomb Run")
    bs = up(lua, "BombCalcState")
    am = up(lua, "activeMarker")
    check("  bomb run on the 'Target' waypoint (TGT_WP, route index 2)", bs.active and am.tag == "TGT_WP" and am.wpIdx == 2)
    lua.execute("SAID = {}; FLAGS['7728'] = 1"); run(lua, 5)
    r = routes(lua)
    check("  route to the strip map: active waypoint 'a,2'", r and "\na,2\n" in r[-1].replace("\1", "\n") + "\n")
    # before the target: choosing Home doesn't end the run
    lua.execute("POS.x = 20000"); dct(lua, "Home"); run(lua, 1)
    check("  before the target: Home chosen, bomb run still on", up(lua, "BombCalcState").active)
    dct(lua, "Target"); run(lua, 1)
    # past the target: Home chosen (as the strip map's Follow does)
    lua.execute("POS.x = 41500; MSG = {}; FLAGS['7701'] = 0"); dct(lua, "Home"); run(lua, 1)
    bs = up(lua, "BombCalcState"); am = up(lua, "activeMarker")
    check("  past the target: bomb run ended", not bs.active)
    check("  steering to Home (WP3)", am and am.tag == "WP3")
    check(f"  nav updates back {'on' if navOn else 'off'}", bool(up(lua, "NAV_ACTIVE")) == navOn)
    check("  bomb doors closing (flag 7701 = 2)", lua.eval("FLAGS['7701']") == 2)
    msgs = [m for m in lua.eval("MSG").values() if "past the target - bomb run ended" in m]
    check("  message: 'past the target - bomb run ended'", len(msgs) == 1)
    check("  log line", any("bomb run ended past the target - steering to Home" in l for l in lua.eval("LOG").values()))

print("== After bombs away (target still ahead of the nose): ends too")
lua = new()
cmd(lua, "Bomb Run"); lua.execute("POS.x = 39000")
up(lua, "BombCalcState").bombsAwayCalled = True
dct(lua, "Home"); run(lua, 1)
check("  bomb run ended", not up(lua, "BombCalcState").active)

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
