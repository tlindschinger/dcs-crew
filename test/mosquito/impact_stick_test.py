# DCSCrew v1.49 (Toni, 23 Dec) offline test: one bomb impact report per stick.
#   - bombs released within 3 s of the one before are one stick; when the last is down, ONE line:
#     "Navigator: 4 bombs - mean impact <mean of the distances> from <target> (<mean> long / short,
#     <mean> left / right)"; one bomb: "Navigator: Bomb (500 lb MC) - impact ..."
#   - the Navigator says "Looks like we hit about <n> metres from the target" (n rounded to 10 m),
#     "Looks like a direct hit!" under 5 m, "... missed by over a kilometre" from 995 m
#   - a bomb that is lost (no ground seen) doesn't hold the report: "(3 of 4 seen)"
# Stand-ins only, not DCS: test/harness.lua, vacuum bombs as in impact.py, spoken pieces decoded
# from the text flags 7730-7732.
import math
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

lua = L.LuaRuntime()
lua.execute(open('harness.lua').read())
lua.execute('''
world.event.S_EVENT_SHOT = 1
Weapon = {Category={SHELL=0,MISSILE=1,ROCKET=2,BOMB=3}}
land.getHeight=function() return 0 end
land.getIP=function(o,d,dist) if d.y>=0 then return nil end local t=-o.y/d.y if t>dist then return nil end return {x=o.x+d.x*t,y=0,z=o.z+d.z*t} end
function makeBomb(p0,v0,lost)
  local t0=timer.getTime()
  local function st() local t=timer.getTime()-t0 return {x=p0.x+v0.x*t, y=p0.y+v0.y*t-4.905*t*t, z=p0.z+v0.z*t}, {x=v0.x,y=v0.y-9.81*t,z=v0.z} end
  return { getDesc=function() return {typeName="British_MC_500LB_Bomb_Mk2", category=3} end,
    isExist=function() if lost then return false end local p=st() return p.y > -0.5 end,
    getPoint=function() local p=st() return p end, getVelocity=function() local _,v=st() return v end }
end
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
''')
lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
lua.execute("FLAGS['7725'] = 1; runUntil(3)")
g = lua.globals()
nav = g.find(None, "Navigator").id
wp = g.find(nav, "DCT Waypoint").id
g.find(wp, "Refresh WPTs").cmd(); wp = g.find(nav, "DCT Waypoint").id
g.find(wp, "Target (index 2)").cmd()

H, GS = 300.0, 130.0
T = math.sqrt(2 * H / 9.81)
def release(long_, right, lost=False):
    x0 = 50000 + long_ - GS * T
    lua.execute(f"PLAYER.getPoint=function() return {{x={x0},y={H},z={right}}} end; PLAYER.getVelocity=function() return {{x={GS},y=0,z=0}} end")
    lua.execute(f"fire({{id=1, initiator=PLAYER, weapon=makeBomb({{x={x0},y={H},z={right}}},{{x={GS},y=0,z=0}},{'true' if lost else 'false'})}})")
def stick(bombs, gap=0.3):
    lua.execute("MSG = {}; SAID = {}")
    for b in bombs:
        release(*b); lua.execute(f"runUntil(timer.getTime() + {gap})")
    lua.execute(f"runUntil(timer.getTime() + {T + 4})")
    msgs = [m for m in g.MSG.values() if m.startswith("Navigator:") and "impact" in m]
    said = [s.split("\1", 1)[1] for s in g.SAID.values() if s.startswith("say\1")]
    return msgs, said

print("== 1. A stick of four: one line, the mean of the distances, one voice call")
b4 = [(40, 10), (20, -30), (-10, 0), (60, 20)]
want = sum(math.hypot(a, c) for a, c in b4) / 4
msgs, said = stick(b4)
print("    ", msgs, said)
check("one impact line for the stick", len(msgs) == 1)
check(f"  '4 bombs - mean impact {want:.0f} m' (mean of the distances)", msgs and f"4 bombs - mean impact {want:.0f} m from" in msgs[0])
check("  mean long / right: 28 m long, 0 m right -> '(28 m long)'", msgs and msgs[0].endswith("(28 m long)"))
r10 = int(math.floor(want / 10 + 0.5) * 10)
check(f"  said: Looks like we hit about {r10} metres from the target", said == ["br_hit_about,n_%d,w_metres_from_target" % r10])

print("== 2. One bomb; direct hit; over a kilometre")
msgs, said = stick([(-120, 0)])
check("one bomb: 'Bomb (500 lb MC) - impact 120 m'", len(msgs) == 1 and "Bomb (500 lb MC) - impact 120 m from" in msgs[0])
check("  said: ... about one hundred and twenty metres ...", said == ["br_hit_about,d_1,n_hundred,w_and,n_20,w_metres_from_target"])
msgs, said = stick([(2, 1), (-1, -2)])
check("under 5 m: 'Looks like a direct hit!'", said == ["br_direct_hit"])
msgs, said = stick([(1200, 0)])
check("from 995 m: 'Looks like we missed by over a kilometre.'", said == ["br_missed_km"] and ("1.20 km" in msgs[0] or "1200 m" in msgs[0]))

print("== 3. Two sticks 10 s apart: two reports; a lost bomb doesn't hold one up")
lua.execute("MSG = {}; SAID = {}")
msgs, said = stick([(30, 0), (50, 0)], gap=0.3)
msgs2, said2 = stick([(100, 0), (120, 0)], gap=0.3)
check("each stick its own report (40 m, then 110 m)", len(msgs) == 1 and "mean impact 40 m" in msgs[0] and len(msgs2) == 1 and "mean impact 110 m" in msgs2[0])
msgs, said = stick([(30, 0), (50, 0), (0, 0, True)])
check("a lost bomb: '2 bombs (2 of 3 seen) - mean impact 40 m'", len(msgs) == 1 and "2 bombs (2 of 3 seen) - mean impact 40 m" in msgs[0])

print("== 3b. v1.51: no 'Bombs away!' from the release event (the mod's bomb count gives it); flag 7703 ends the run's calls")
lua.execute("MSG = {}")
stick([(30, 0), (50, 0)])
check("release events: no 'Navigator: Bombs away!' here", not [m for m in g.MSG.values() if "Bombs away" in m])
g.find(nav, "Bomb Run").cmd(); lua.execute("runUntil(timer.getTime() + 1)")
lua.execute("""
function UPV(f, name, depth, seen)
  seen = seen or {}; if seen[f] then return nil end; seen[f] = true
  local i = 1
  while true do
    local k, v = debug.getupvalue(f, i); if not k then return nil end
    if k == name then return v end
    if type(v) == "function" and depth > 0 then local r = UPV(v, name, depth - 1, seen); if r then return r end end
    i = i + 1
  end
end
BCS = UPV(find(find(nil,'Navigator').id,'Bomb Run').cmd, 'BombCalcState', 4)""")
check("bomb run on, not bombs away yet", g.BCS.active and not g.BCS.bombsAwayCalled)
lua.execute("trigger.action.setUserFlag('7703', 1); runUntil(timer.getTime() + 0.5)")
check("flag 7703 from the mod: bombsAwayCalled, flag cleared", g.BCS.bombsAwayCalled and lua.eval("FLAGS['7703']") == 0)
g.find(nav, "Bomb Run").cmd()

print("== 4. The per-bomb log lines are still written (drag calibration)")
check("'Navigator: impact bomb=' log lines", sum("Navigator: impact bomb=" in l for l in g.LOG.values()) >= 10)

print("ALL PASS" if ok_all else "SOME FAILED")
raise SystemExit(0 if ok_all else 1)
