# v2.3 magnetic headings: grid->true correction, hook-supplied variation, fallback, toggle.
import lupa.lua51 as L, math
CONV = 2.0     # stand-in map convergence: true north lies at grid bearing +2 deg
DECL = -12.6   # stand-in DCS magvar result (12.6 W)
mis = L.LuaRuntime()
mis.execute(open('harness.lua').read())
mis.execute(f'''
env.mission = {{ theatre = "Normandy", date = {{Year = 1944, Month = 6, Day = 6}} }}
local c = math.rad({CONV})
coord = {{
  LOtoLL = function(p) local N = p.x*math.cos(c) + p.z*math.sin(c); local E = -p.x*math.sin(c) + p.z*math.cos(c)
                       return 49.3 + N/111000, -0.5 + E/(111000*math.cos(math.rad(49.3))), 0 end,
  LLtoLO = function(lat, lon) local N = (lat-49.3)*111000; local E = (lon+0.5)*111000*math.cos(math.rad(49.3))
                       return {{x = N*math.cos(c) - E*math.sin(c), y = 0, z = N*math.sin(c) + E*math.cos(c)}} end,
}}
atmosphere.getWind=function() return {{x=-10*math.cos(c), y=0, z=-10*math.sin(c)}} end   -- wind FROM true north
atmosphere.getTemperatureAndPressure=function() return 288, 101325 end
PLAYER.getPoint=function() return {{x=0,y=3000,z=0}} end
PLAYER.getVelocity=function() return {{x=120*math.cos(c),y=0,z=120*math.sin(c)}} end   -- tracking true north
mist.getGroupRoute=function() return {{{{x=0,y=0,alt=3000,name="Start"}},{{x=50000*math.cos(c),y=50000*math.sin(c),alt=0,name="Target"}}}} end
''')
mis.execute(open('../../mission/Mosquito_NavigatorAI.lua',encoding='utf-8').read())
g = mis.globals()

# Hook in its own Lua state, like the DCS GUI state
hook = L.LuaRuntime()
# Like DCS's "server" state: a bare state with DCS functions (trigger, timer) but
# none of the mission scripts' globals. Only flags are shared.
mis.execute("SERVER_ENV = {trigger = trigger, timer = timer, string = string, math = math, tostring = tostring}")
run_in_server = mis.eval("function(code) local f = assert(loadstring(code)); setfenv(f, SERVER_ENV); local r = f(); if r == nil then return '' end return tostring(r) end")
hook.globals().MIS_DOSTRING = lambda code: run_in_server(code)
hook.execute(f'''
REAL = 0
DCS = {{ getRealTime = function() return REAL end, setUserCallbacks = function(h) HANDLER = h end }}
HOOKLOG = {{}}
log = {{ INFO = 1, write = function(_, _, m) HOOKLOG[#HOOKLOG+1] = m end }}
net = {{ dostring_in = function(state, code) assert(state == "server"); return MIS_DOSTRING(code), true end }}
INITS = {{}}
package.preload["magvar"] = function() return {{
  init = function(mo, y) INITS[#INITS+1] = y.."-"..mo end,
  get_mag_decl = function(lat, lon) return math.rad({DECL}) end }} end
''')
hook.execute(open('../../mod/Mods/Services/DCSCrew/Aircraft/Mosquito/MosquitoAuto/MosquitoMagVar.lua').read())
H = hook.globals()
def frame(): H.REAL += 6; H.HANDLER.onSimulationFrame()

def last(pfx):
    m=[x for x in g.MSG.values() if x.startswith(pfx)]
    return m[-1].replace("\n"," | ") if m else None
nav=lambda: g.find(None,"Navigator").id
mis.execute("runUntil(4)")
wp=g.find(nav(),"DCT Waypoint").id; g.find(wp,"Refresh WPTs").cmd()
wp=g.find(nav(),"DCT Waypoint").id; g.find(wp,"Target (index 2)").cmd()
g.find(nav(),"Nav Updates").cmd()
status=g.find(nav(),"Status").id; settings=g.find(nav(),"Settings").id

print("1) no hook yet (per-map fallback, Normandy -10):")
mis.execute("runUntil(20)"); print("  ", last("NAV TO"))
g.find(status,"Weather").cmd(); print("  ", last("Navigator WX"))

print("2) hook running (stand-in DCS model -12.6):")
mis.execute("runUntil(25)"); H.HANDLER.onSimulationStart(); frame()
mis.execute("runUntil(40)"); print("  ", last("NAV TO"))
g.find(status,"Weather").cmd(); print("  ", last("Navigator WX"))
print("   hook log:", list(H.HOOKLOG.values()), "| magvar.init calls:", list(H.INITS.values()))
print("   flags:", {k:g.FLAGS[k] for k in ["7710","7711","7712","7713","7714"]})

print("3) toggle to TRUE:")
g.find(settings,"True / Magnetic").cmd(); print("  ", last("Navigator: headings"))
mis.execute("runUntil(55)"); print("  ", last("NAV TO"))
g.find(settings,"True / Magnetic").cmd(); print("  ", last("Navigator: headings"))

print("4) hook stops; after 120 s value goes stale -> fallback:")
mis.execute("runUntil(200)"); print("  ", last("NAV TO"))
print("5) hook keeps refreshing while position unchanged:")
for _ in range(3): frame(); mis.execute(f"runUntil(timer.getTime()+50)")
print("  ", last("NAV TO"), "| init calls:", len(H.INITS))
errs=[l for l in g.LOG.values() if "ERR" in l]; print("errors:", errs or "none")
