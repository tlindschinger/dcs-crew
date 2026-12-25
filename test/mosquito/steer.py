# Offline test (stand-ins, not DCS) for Navigator v3.0 turn cues:
# Settings > Turn Cues, 20 s spacing, silent on the ground.
import lupa.lua51 as L
lua=L.LuaRuntime(); g=lua.globals()
lua.execute(open('./harness.lua').read())
lua.execute("""SOUNDS={}; trigger.action.outSound=function(f) SOUNDS[#SOUNDS+1]={f=f,t=timer.getTime()} end
AIR=true; PLAYER.inAir=function() return AIR end
PLAYER.getPoint=function() return {x=0,y=3000,z=-20000} end
local gp=PLAYER.getPosition; PLAYER.getPosition=function() local p=gp(); p.p={x=0,y=3000,z=-20000}; return p end""")
lua.execute(open('../../mission/Mosquito_NavigatorAI.lua',encoding='utf-8').read())
lua.execute("runUntil(3)")
fails=0
def check(n,c):
    global fails
    print(("PASS " if c else "FAIL ")+n); fails+=0 if c else 1
nav=g.find(None,"Navigator").id
def call(*path):
    p=nav
    for n in path: c=g.find(p,n); p=c.id
    c.cmd()
check("Settings has Turn Cues", g.find(g.find(nav,"Settings").id,"Turn Cues") is not None)
call("DCT Waypoint","Refresh WPTs"); call("DCT Waypoint","Target (index 2)")
call("Nav Updates")
def cues(t):
    lua.execute("SOUNDS={}"); lua.execute(f"runUntil(timer.getTime()+{t})")
    return [s for s in g.SOUNDS.values() if "for Track" in s.f]
c=cues(100)
times=[s.t for s in c]
print("cues in air:",[(s.f.split('/')[-1],round(s.t,1)) for s in c])
check("turn right cues in the air", len(c)>=4 and all(s.f.endswith("Turn Right for Track.ogg") for s in c))
check("cues 20 s apart", all(20-1e-6<=b-a<=21 for a,b in zip(times,times[1:])))
check("not more than one per 20 s", len(c)<=6)
lua.execute("AIR=false")
check("no cues on the ground", len(cues(100))==0)
lua.execute("AIR=true"); lua.execute("MSG={}")
call("Nav Updates")   # v3.11: landing switched Nav Updates off
call("Settings","Turn Cues")
check("toggle message OFF", any("Turn cues" in m and "OFF" in m for m in g.MSG.values()))
check("no cues with toggle off", len(cues(100))==0)
call("Settings","Turn Cues")
check("toggle message ON", any("Turn cues" in m and "ON" in m for m in g.MSG.values()))
check("cues back with toggle on", len(cues(60))>=2)
# v1.07: no turn cues while vectors are on; back when they stop
lua.execute("""
  local fn = find(find(find(find(nil,'Navigator').id,'Nearest').id,'Vectors Final').id,'Stop Vectors').cmd
  local i = 1
  while true do local n, v = debug.getupvalue(fn, i); if not n then break end; if n == 'CREW_TEXT' then CT = v end; i = i + 1 end""")
lua.execute("CT.VEC.service = function() end; CT.VEC.on = true")   # stand-in: vectors on, no flight plan
check("v1.07: no turn cues while vectors are on", len(cues(100))==0)
lua.execute("CT.VEC.on = false")
check("v1.07: turn cues back after vectors stop", len(cues(60))>=2)
errs=[l for l in g.LOG.values() if "ERR" in l]
check("no script errors", not errs); print(errs[:3])
print("fails:",fails)
