# Drops simulated bombs and checks the v2.1 impact reports against the analytic impact point.
import lupa.lua51 as L, math
lua=L.LuaRuntime()
lua.execute(open('harness.lua').read())
lua.execute('''
world.event.S_EVENT_SHOT = 1
Weapon = {Category={SHELL=0,MISSILE=1,ROCKET=2,BOMB=3}}
land.getHeight=function() return 0 end
land.getIP=function(o,d,dist) if d.y>=0 then return nil end local t=-o.y/d.y if t>dist then return nil end return {x=o.x+d.x*t,y=0,z=o.z+d.z*t} end
-- vacuum bomb; optionally destroyed above ground (hit a building) at killY
function makeBomb(p0,v0,typeName,cat,killY)
  local t0=timer.getTime()
  local function st() local t=timer.getTime()-t0 return {x=p0.x+v0.x*t, y=p0.y+v0.y*t-4.905*t*t, z=p0.z+v0.z*t}, {x=v0.x,y=v0.y-9.81*t,z=v0.z} end
  return { getDesc=function() return {typeName=typeName, category=cat} end,
    isExist=function() local p=st() return p.y > (killY or -0.5) end,
    getPoint=function() local p=st() return p end, getVelocity=function() local _,v=st() return v end }
end
''')
lua.execute(open('../../mission/Mosquito_NavigatorAI.lua',encoding='utf-8').read())
lua.execute("runUntil(3)")
g=lua.globals()
# select the 'Target' waypoint (x=50000, z=0) as the target
nav=g.find(None,"Navigator").id
wp=g.find(nav,"DCT Waypoint").id
g.find(wp,"Refresh WPTs").cmd(); wp=g.find(nav,"DCT Waypoint").id
g.find(wp,"Target (index 2)").cmd()
def drop(name, ex_long, ex_right, h=300.0, gs=130.0, typeName="British_MC_500LB_Bomb_Mk2", cat=3, killY=None, who="PLAYER"):
    T=math.sqrt(2*h/9.81)
    x0=50000+ex_long-gs*T; z0=ex_right
    lua.execute(f"PLAYER.getPoint=function() return {{x={x0},y={h},z={z0}}} end; PLAYER.getVelocity=function() return {{x={gs},y=0,z=0}} end")
    kill = "nil" if killY is None else str(killY)
    init = "PLAYER" if who=="PLAYER" else "{getName=function() return 'AI-2' end}"
    lua.execute(f'MSG={{}}; fire({{id=1, initiator={init}, weapon=makeBomb({{x={x0},y={h},z={z0}}},{{x={gs},y=0,z=0}},"{typeName}",{cat},{kill})}}); runUntil(timer.getTime()+{T+2})')
    msgs=[m for m in g.MSG.values() if "impact" in m or "Bomb released" in m]
    print(f"{name:42} expected {ex_long:+.0f} long/{ex_right:+.0f} right -> {msgs[0] if msgs else '(no message)'}")
drop("Bomb 1: 300 ft, 40 m long, 10 m right", 40, 10)
drop("Bomb 2: 300 ft, 25 m short, 30 m left", -25, -30)
drop("Bomb 3: 10,000 ft, 120 m short, on line", -120, 0, h=3048, gs=120)
drop("Bomb 4: hits a building 8 m up, 15 m long", 15, 0, killY=8)
drop("AI wingman's bomb (should be ignored)", 5, 5, who="AI")
drop("Rocket (should be ignored)", 5, 5, typeName="British_HE_60LBSAPNo2_3INCHNo1", cat=2)
for l in g.LOG.values():
    if "impact" in l: print("LOG:", l[5:])
