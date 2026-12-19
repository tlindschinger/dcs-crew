# Checks the v2.0 drag-corrected bomb solution against stand-in DCS functions.
import lupa.lua51 as L
lua=L.LuaRuntime()
lua.execute(open('harness.lua').read())
lua.execute('''
atmosphere.getTemperatureAndPressure=function(p) local h=p.y; local T=288.15-0.0065*h; return T, 101325*(T/288.15)^5.2559 end
atmosphere.getWind=function() return WIND end
WIND={x=0,y=0,z=0}
PLAYER.getAmmo=function() return {{count=4, desc={typeName=AMMO, category=3}}} end
AMMO="British_MC_500LB_Bomb_Mk2"
land.getHeight=function() return 0 end
''')
src=open('../../mission/Mosquito_NavigatorAI.lua',encoding='utf-8').read()
# expose the solver for testing
src=src.replace("local function calculateBombReleasePoint(","_G.SOLVE = solveBombTrajectory\nlocal function calculateBombReleasePoint(")
lua.execute(src)
g=lua.globals()
def case(alt_ft,gs_kt,ammo="British_MC_500LB_Bomb_Mk2",wind=(0,0),vy=0):
    lua.execute(f'AMMO="{ammo}"; WIND={{x={wind[0]},y=0,z={wind[1]}}}')
    v=gs_kt/1.94384
    lua.execute(f'PLAYER.getPoint=function() return {{x=0,y={alt_ft*0.3048},z=0}} end; PLAYER.getVelocity=function() return {{x={v},y={vy},z=0}} end')
    s=g.SOLVE(g.PLAYER, lua.eval('{x=50000,y=0,z=0}'))
    print(f"{ammo[8:30]:22} {alt_ft:6} ft {gs_kt:3} kt wind(N,E)={wind}: fall {s.fallTime:5.2f}s (vac {s.vacFall:5.2f})  throw {s.forward:6.0f} m (vac {s.vacForward:6.0f})  drag {s.vacForward-s.forward:5.0f} m  cross {s.cross:5.0f} m  [{s.bomb.label}]")
case(10000,233); case(10000,233,"British_GP_250LB_Bomb_Mk4"); case(10000,233,"British_SAP_500LB_Bomb_Mk5")
case(5000,240); case(1000,250); case(300,260); case(50,260)
case(10000,233,wind=(0,15))   # 15 m/s crosswind from the west
case(10000,233,"Unknown_Thing_Bomb")
