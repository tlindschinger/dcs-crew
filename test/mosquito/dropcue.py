# Flies the stand-in aircraft at a 'Target' waypoint and checks where the computed release moment
# comes (v1.51: BombCalcState.releasePassed; "Bombs away" itself now waits for the real release),
# and when "Prepare to drop ... now now NOW" starts (v2.8):
#   without the mod: outSound from the .miz LEAD_S (5.01 s) before release
#   with the mod:    flag 7727 = release time in ms, the mod starts the cue
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

def fly(with_mod):
    lua = L.LuaRuntime()
    lua.execute(open('harness.lua').read())
    lua.execute('''
atmosphere.getTemperatureAndPressure=function(p) local h=p.y; local T=288.15-0.0065*h; return T, 101325*(T/288.15)^5.2559 end
atmosphere.getWind=function() return {x=0,y=0,z=0} end
land.getHeight=function() return 0 end
PLAYER.getAmmo=function() return {{count=4, desc={typeName="British_MC_500LB_Bomb_Mk2", category=3}}} end
X0=20000
PLAYER.getPoint=function() return {x=X0+120*timer.getTime(), y=3048, z=0} end
PLAYER.getVelocity=function() return {x=120,y=0,z=0} end
mist.getGroupRoute=function() return {{x=0,y=0,alt=3048,name="Start"},{x=50000,y=0,alt=0,name="Target"}} end
SND={}
trigger.action.outSound=function(f) SND[#SND+1]={t=timer.getTime(), f=f} end
CUEFLAG={}
local sf=trigger.action.setUserFlag
trigger.action.setUserFlag=function(k,v) if tostring(k)=="7727" then CUEFLAG[#CUEFLAG+1]={t=timer.getTime(), v=v} end return sf(k,v) end
''')
    if with_mod: lua.execute("trigger.action.setUserFlag('7725', 1)")
    lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
    lua.execute("runUntil(3)")
    g = lua.globals()
    nav = g.find(None, "Navigator").id
    g.find(nav, "Bomb Run").cmd()
    lua.execute('''
BA=nil; BATEXT=nil
local o=trigger.action.outTextForUnit
trigger.action.outTextForUnit=function(u,m,...) if m:find("Bombs away") and not BATEXT then BATEXT=timer.getTime() end return o(u,m,...) end
local function UPV(f, name, depth, seen)
  seen = seen or {}; if seen[f] then return nil end; seen[f] = true
  local i = 1
  while true do
    local k, v = debug.getupvalue(f, i); if not k then return nil end
    if k == name then return v end
    if type(v) == "function" and depth > 0 then local r = UPV(v, name, depth - 1, seen); if r then return r end end
    i = i + 1
  end
end
BCS = UPV(find(find(nil,'Navigator').id,'Bomb Run').cmd, 'BombCalcState', 4)
timer.scheduleFunction(function(_, t) if BCS.releasePassed and not BA then BA = t end return t + 0.01 end, nil, timer.getTime() + 0.01)
runUntil(260)''')
    return lua, g

lua, g = fly(False)
t = g.BA; x = 20000 + 120 * t
print(f"Bombs away at t={t:.1f}s, {50000-x:.0f} m before target (drag-corrected release distance: 2817 m)")
check("release about 2820 m short of the target", abs((50000 - x) - 2817) < 60)
cues = [(s.t, s.f) for s in g.SND.values() if "prepare_to_drop" in s.f or "drop_now_short" in s.f]
print("    no mod, cue sounds:", cues)
check("no mod: prepare_to_drop.ogg from the .miz", len(cues) == 1 and cues[0][1].endswith("prepare_to_drop.ogg"))
check("no mod: started 5.01 s before release (+-0.15)", cues and abs((t - cues[0][0]) - 5.01) < 0.15)
check("no mod: flag 7727 not used for a release time", not any(c.v > 0 for c in g.CUEFLAG.values()))
check("no mod: no old bombs_away line", not any("bombs_away" in s.f for s in g.SND.values()))

check("v1.51: no 'Bombs away!' text without a real release", g.BATEXT is None)

lua, g = fly(True)
t = g.BA
sets = [(c.t, c.v) for c in g.CUEFLAG.values()]
rel = [v for _, v in sets if v > 0]
print("    with mod, flag 7727 writes (t, ms):", [(round(a, 1), b) for a, b in sets][:6], "...")
check("with mod: flag 7727 = release time in ms (+-150 ms)", rel and abs(rel[-1] / 1000 - t) < 0.15)
check("with mod: armed at least 5 s ahead", rel and min(a for a, v in sets if v > 0) <= t - 5.0)
check("with mod: flag cleared at bombs away", sets and sets[-1][1] == 0)
check("with mod: no .miz cue sound", not any("prepare_to_drop" in s.f for s in g.SND.values()))
print("\nALL PASS" if ok_all else "\nSOME FAILED")
