# DCSCrew v1.20 offline test: after the mission stops (main menu) no aircraft
# detection and no greeting; the next mission detects and greets again. The four
# MagVar modules (UH-1H 8710, Mi-8MT 9710, OH-6A 10710, Mosquito 7710) poll the
# mission flags only in a running mission and only for the player's aircraft; a
# nil flag read (no mission) does not break string.format.
# Stand-ins only (test/common/env.py), not DCS. In DCS the hook gets every
# callback from DCS; here they are called on every registered handler.
from env import make_root, Env, check, done
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

SND = {a: ["greeting.ogg"] for a in ("Mosquito", "UH-1H", "Mi-8MT", "OH-6A")}
FLAG = {"UH-1H": "8710", "Mi-8MT": "9710", "OH-6A": "10710", "Mosquito": "7710"}

e = Env(make_root(sounds=SND))
e.run(r'''
SERVER = {}
local realDo = net.dostring_in
net.dostring_in = function(s, c) if s == "server" then SERVER[#SERVER+1] = c end; return realDo(s, c) end
function allcb(name) for _, h in ipairs(CALLBACKS) do if h[name] then h[name]() end end end
function allframes(sec) local stop = T + sec
  while T < stop - 1e-9 do T = T + 0.1; py_tick(T); allcb("onSimulationFrame") end end
''')

def polled():
    """aircraft whose MagVar read its flags since the last call"""
    calls = list(e.ev("SERVER").values()); e.run("SERVER = {}")
    return sorted(a for a, f in FLAG.items() if any(f"g('{f}')" in c for c in calls))

def greetings(): return sum(1 for _, n, _ in e.played() if n == "greeting.ogg")

def start(): e.run("allcb('onMissionLoadEnd'); allcb('onSimulationStart')")

check("7 handlers registered (dispatcher, MosquitoAuto, 5 MagVar)", len(e.ev("CALLBACKS")) == 7)

print("== 1. Main menu before any mission: Mi-8MT reported, nothing happens")
e.run("TYPE = 'Mi-8MT'"); e.frames(1); e.run("allframes(12)")
check("no 'player aircraft' log", not e.logs("player aircraft:"))
check("no greeting", greetings() == 0)
check("no MagVar polls the mission flags", polled() == [])

print("== 2. Mission in the Mi-8MT: only Mi8MagVar polls")
start(); e.run("allframes(12)")
check("player aircraft: Mi-8MT logged once", len(e.logs("player aircraft: Mi-8MT")) == 1)
check("greeting played once", greetings() == 1)
p = polled()
print("    polled:", p)
check("only the Mi-8MT flags (9710-9712) polled", p == ["Mi-8MT"])

print("== 3. Flag reads giving nil: no format error")
e.mission.execute("REAL_GUF = trigger.misc.getUserFlag; trigger.misc.getUserFlag = function() return nil end")
e.run("allframes(12)")
e.mission.execute("trigger.misc.getUserFlag = REAL_GUF")
# (the core's own flag poll may log its own read failure here; only the MagVar read is checked)
check("no MagVar format error ('bad argument', 'getUserFlag' read failed)",
      not e.logs("bad argument") and not [l for l in e.logs("dostring_in('server') failed") if "g('9710')" in l])
check("Mi8MagVar still polling", polled() == ["Mi-8MT"])

print("== 4. Mission stops; DCS still reports Mi-8MT in the main menu (25 Nov dcs.log 02:24:19)")
e.run("allcb('onSimulationStop')"); e.run("allframes(15)")
check("simulation stopped logged", e.logs("simulation stopped"))
check("no second 'player aircraft' log", len(e.logs("player aircraft:")) == 1)
check("no greeting in the main menu", greetings() == 1)
check("no MagVar polls after the stop", polled() == [])
check("no format error after the stop", not e.logs("bad argument"))

print("== 5. Next mission, same aircraft: detection and greeting re-armed")
start(); e.run("allframes(12)")
check("player aircraft: Mi-8MT logged again", len(e.logs("player aircraft: Mi-8MT")) == 2)
check("greeting played again", greetings() == 2)
check("Mi8MagVar polls again (only it)", polled() == ["Mi-8MT"])

print("== 6. Slot change to the UH-1H, then an F-16 (no profile)")
e.run("TYPE = 'UH-1H'"); e.run("allframes(2)"); polled(); e.run("allframes(12)")
check("only the UH-1H flags polled", polled() == ["UH-1H"])
e.run("TYPE = 'F-16C_50'"); e.run("allframes(2)"); polled(); e.run("allframes(12)")
check("F-16: no MagVar polls", polled() == [])
e.run("TYPE = 'OH-6A'"); e.run("allframes(2)"); polled(); e.run("allframes(12)")
check("OH-6A: only the OH-6A flags polled", polled() == ["OH-6A"])
e.run("TYPE = 'MosquitoFBMkVI'"); e.run("allframes(2)"); polled(); e.run("allframes(12)")
check("Mosquito: only the Mosquito flags polled", polled() == ["Mosquito"])
e.run("allcb('onSimulationStop')"); e.run("allframes(12)")
check("stopped again: no polls", polled() == [])

done()
