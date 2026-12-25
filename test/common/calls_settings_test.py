# DCSCrew v1.37 candidate offline test (Toni, 17 Dec 2026): the crew call settings of DCS Options >
# Special > DCSCrew, all aircraft (top-level config keys):
#   ballThresholdTime  Sideslip call sensitivity Low 10 / Med 4 / High 2 s (default 4; a fixed 2 s before)
#   sideslipCalls      "Sideslip calls off" ticked = false
#   turnForTrackDeg    Turn for track 10 / 20 / 30 deg (default 10 = the fixed value before)
#   turnForTrackCalls  "Turn for track calls off" ticked = false
#   A. The hook: a saved config without the keys gets the defaults (migration); the crew loader sets
#      DCSCREW_CALLS = { slipOn, slipHold, turnOn, turnDeg } before the crew script (values clamped).
#   B. Each crew script (OH-6A, UH-1H, Mi-8MT, SA342 Gazelle - generated - and the Mosquito navigator)
#      takes them: the ball hold 2 / 4 / 10 s (copilots; the Mosquito has a beta-only monitor, no hold),
#      turn cues from 10 / 20 / 30 deg off track, off at mission start and back on with the crew menu /
#      wheel item Settings > Sideslip Calls / Turn Cues; no DCSCREW_CALLS = the defaults.
# Stand-ins only (test/common/env.py, the aircraft harness.lua files), not DCS.
import os, re, sys, math
import lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from env import make_root, Env, check, done, put, TOP
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

print("== A. The hook: defaults (migration) and the loader")
def hook_env(cfg):
    root = make_root(sounds={"OH-6A": ["greeting.ogg"]})
    if cfg is not None: put(root + "/Config/DCSCrewConfig.lua", cfg)
    e = Env(root)
    e.frames(2)
    e.run("HANDLER.onMissionLoadEnd(); TYPE = 'OH-6A'"); e.frames(4)
    return e
def calls(e):
    sent = [c for c in e.scripts_sent() if "DCSCREW_CALLS" in c]
    m = re.search(r"DCSCREW_CALLS = \{[^}]*\}", sent[-1]) if sent else None
    return m.group(0) if m else None
e = hook_env('config = { hotkey = "Ctrl+Shift+n", ["OH-6A"] = { ballThreshold = 0.12 } }\n')
check("A: a config saved before v1.37 (no ballThresholdTime): DCSCREW_CALLS slip on, 4 s, turn cues on, 10 deg",
      calls(e) == "DCSCREW_CALLS = { slipOn = true, slipHold = 4, turnOn = true, turnDeg = 10 }")
check("A: the settings are set before the crew script loads (prelude of the loader)",
      calls(e) and e.scripts_sent()[-1].index("DCSCREW_CALLS") < e.scripts_sent()[-1].index("OH6_CopilotAI.lua"))
check("A: in the mission state DCSCREW_CALLS.slipHold = 4", e.mission.eval("DCSCREW_CALLS and DCSCREW_CALLS.slipHold") == 4)
e = hook_env('config = { ballThresholdTime = 10, sideslipCalls = false, turnForTrackDeg = 30, turnForTrackCalls = false }\n')
check("A: config 10 s, sideslip off, 30 deg, turn cues off -> the loader passes them",
      calls(e) == "DCSCREW_CALLS = { slipOn = false, slipHold = 10, turnOn = false, turnDeg = 30 }")
e = hook_env('config = { ballThresholdTime = 2, turnForTrackDeg = 20, ["OH-6A"] = { ballThresholdTime = 10 } }\n')
check("A: an aircraft's own value (config[\"OH-6A\"].ballThresholdTime = 10) wins over the top level (2)",
      calls(e) == "DCSCREW_CALLS = { slipOn = true, slipHold = 10, turnOn = true, turnDeg = 20 }")
e = hook_env('config = { ballThresholdTime = 0, turnForTrackDeg = 500 }\n')
check("A: values out of range are clamped (0 s -> 0.5, 500 deg -> 90)",
      calls(e) == "DCSCREW_CALLS = { slipOn = true, slipHold = 0.5, turnOn = true, turnDeg = 90 }")
e = hook_env('config = { ballThresholdTime = "fast", turnForTrackDeg = "x" }\n')
check("A: values that aren't numbers -> the defaults 4 s / 10 deg",
      calls(e) == "DCSCREW_CALLS = { slipOn = true, slipHold = 4, turnOn = true, turnDeg = 10 }")
check("A: no hook errors", not [x for x in e.log() if "error" in x.lower() and "DF beacon" not in x])

print("== B. The crew scripts")
AC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Aircraft")
CREWS = [  # name, script, harness dir, menu root, flag prefix (ball / sound / present), player type
    ("OH-6A", os.path.join(TOP, "mission", "OH6_CopilotAI.lua"), "oh6", "Copilot", "10", None),
    ("UH-1H", os.path.join(TOP, "mission", "Huey_CopilotAI.lua"), "huey", "Copilot", "8", None),
    ("Mi-8MT", os.path.join(TOP, "mission", "Mi8_CopilotAI.lua"), "mi8", "Copilot", "9", None),
    ("SA342", os.path.join(AC, "SA342", "SA342_CopilotAI.lua"), "oh6", "Copilot", "11", "SA342M"),
    ("Mosquito", os.path.join(TOP, "mission", "Mosquito_NavigatorAI.lua"), "mosquito", "Navigator", "7", None),
]
KT = 0.514444
def new(crew, calls_lua=None, ball=True):
    name, script, hdir, root, fp, ptype = crew
    m = L.LuaRuntime()
    m.execute(open(os.path.join(TOP, "test", hdir, "harness.lua"), encoding="utf-8").read())
    m.execute(("PLAYER_TYPE = %r\n" % ptype if ptype else "") + """
SOUNDS = {}
local set = trigger.action.setUserFlag
trigger.action.outSound = function(f) SOUNDS[#SOUNDS + 1] = { f = f, t = timer.getTime() } end
atmosphere.getWind = function() return { x = 0, y = 0, z = 0 } end
coord = { LOtoLL = function(p) return 42 + p.x / 111000, 42 + p.z / 82600, 0 end }
AIR = true; PLAYER.inAir = function() return AIR end
PLAYER.getVelocity = function() return VEL or { x = 120, y = 0, z = 0 } end   -- (the Mosquito harness has no VEL)
BALLCFG = 10250
timer.scheduleFunction(function(_, t)
  set("FP720", 0)
  if BALLRAW and USE_BALL then set("FP704", 10000 + math.floor(BALLRAW * 1000 + 0.5)); set("FP705", BALLCFG) end
  return t + 1
end, nil, 0.5)
""".replace("FP", fp))
    m.globals().USE_BALL = ball
    # the mod present (sounds by flag id) only for the ball tests; the turn cue tests hear trigger.action.outSound
    if ball: m.execute(f"trigger.action.setUserFlag('{fp}725', 1)")
    if calls_lua: m.execute("DCSCREW_CALLS = " + calls_lua)
    m.execute(open(script, encoding="utf-8").read())
    m.execute("runUntil(3)")
    return m
def run(m, dt): m.execute(f"runUntil(timer.getTime() + {dt})")
def logs(m): return list(m.eval("LOG").values())
def msgs(m): return list(m.eval("MSG").values())
def pedal(m): return [x for x in msgs(m) if "pedal" in x.lower() and "Sideslip" not in x]
def fresh(m): m.execute("MSG = {}; LOG = {}; SOUNDS = {}")
def menu(m, crew, *path):
    p = m.eval(f"find(nil, '{crew[3]}')").id
    for n in path:
        c = m.eval(f"find({p}, '{n}')")
        if c is None: return False
        p = c.id
    c.cmd(); return True
def fly(m, kt, ang):   # ground speed along ang deg from north (the nose is north): beta = ang, track = ang
    v = kt * KT
    m.execute(f"VEL = {{x = {v * math.cos(math.radians(ang))}, y = 0, z = {v * math.sin(math.radians(ang))}}}")
def next_step(m):      # run until the 10 s sideslip step logs its "ball raw" line; its time
    n = sum("ball raw" in l for l in logs(m))
    for _ in range(200):
        if sum("ball raw" in l for l in logs(m)) > n: break
        run(m, 0.25)
    return m.eval("timer.getTime()")
def held_call(crew, hold, x):
    """the ball beyond the threshold x s before a 10 s step (none before): a call at that step?
    hold None: no DCSCREW_CALLS (the script's own default)"""
    m = new(crew, None if hold is None else f"{{ slipOn = true, slipHold = {hold}, turnOn = false, turnDeg = 10 }}")
    fly(m, 100, 0); m.execute("BALLRAW = 0.0")
    ts = next_step(m); ts = next_step(m)
    k = int(math.ceil((x + 0.5) / 10))         # the step x s after the ball goes out: k steps on
    run(m, 10 * k - x - (m.eval("timer.getTime()") - ts))
    m.execute("BALLRAW = 0.4")
    for _ in range(k): fresh(m); next_step(m)  # only the k-th step counts
    return bool(pedal(m)), m
def turn_cues(m, t=60):
    m.execute("SOUNDS = {}"); run(m, t)
    return [s.f for s in m.eval("SOUNDS").values() if "for Track" in s.f]
def nav_on(m, crew):
    menu(m, crew, "DCT Waypoint", "Refresh WPTs"); menu(m, crew, "DCT Waypoint", "Target (index 2)"); menu(m, crew, "Nav Updates")
def errs(m): return [l for l in logs(m) if "ERR" in l or "attempt to" in l]

for crew in CREWS:
    name, copilot = crew[0], crew[3] == "Copilot"
    who = crew[3]
    print(f"-- {name}")
    if copilot:
        short, _ = held_call(crew, None, 3); long_, _ = held_call(crew, None, 6)
        check(f"{name}: no DCSCREW_CALLS (script alone / older mod): the default hold 4 s (3 s: no call, 6 s: call)",
              not short and long_)
    m = new(crew, "{ slipOn = true, slipHold = 4, turnOn = true, turnDeg = 10 }")
    if copilot:
        check(f"{name}: DCSCREW_CALLS taken, logged (ball held 4.0 s, 10 deg)",
              any(f"{who}: sideslip calls on (ball held 4.0 s), turn cues on (10 deg)" in l for l in logs(m)))
    else:
        check(f"{name}: DCSCREW_CALLS taken, logged (sideslip monitor on, turn cues 10 deg)",
              any("Navigator: sideslip monitor on, turn cues on (10 deg)" in l for l in logs(m)))
    sett = [c.name for c in m.eval(f"children(find(find(nil, '{who}').id, 'Settings').id)").values()]
    check(f"{name}: crew menu / wheel Settings has Sideslip Calls and Turn Cues", "Sideslip Calls" in sett and "Turn Cues" in sett)
    if copilot:
        # hold: x s beyond the threshold before the step -> a call only when x >= hold (sampling: 0.5 s, the
        # stand-in mod writes the flag every 1 s, so the margins are 1 / 2 s)
        for hold in (2, 4, 10):
            short, ms = held_call(crew, hold, hold - 1)
            long_, ml = held_call(crew, hold, hold + 2)
            check(f"{name}: hold {hold} s - ball beyond for {hold - 1} s: no call; for {hold + 2} s: Right pedal",
                  not short and long_ and all("Right pedal" in x for x in pedal(ml)))
        m = new(crew, "{ slipOn = false, slipHold = 4, turnOn = true, turnDeg = 10 }")
        check(f"{name}: slipOn false logged (sideslip calls off)", any(f"{who}: sideslip calls off" in l for l in logs(m)))
        fly(m, 100, 0); m.execute("BALLRAW = 0.4"); fresh(m); run(m, 30)
        check(f"{name}: sideslip calls off at mission start: ball +0.4 for 30 s, no call", pedal(m) == [])
        menu(m, crew, "Settings", "Sideslip Calls"); run(m, 0.1)
        check(f"{name}: Settings > Sideslip Calls turns them ON in flight", any("Sideslip calls" in x and "ON" in x for x in msgs(m)))
        fresh(m); run(m, 25)
        check(f"{name}: ... then Right pedal", pedal(m) and all("Right pedal" in x for x in pedal(m)))
    else:
        m = new(crew, "{ slipOn = false, slipHold = 4, turnOn = true, turnDeg = 10 }")
        check(f"{name}: slipOn false logged (sideslip monitor off); slipHold not used (beta only)",
              any("Navigator: sideslip monitor off" in l for l in logs(m)))
        fly(m, 200, 6); fresh(m); run(m, 30)
        check(f"{name}: sideslip monitor off at mission start: beta 6 for 30 s, no call", pedal(m) == [])
        menu(m, crew, "Settings", "Sideslip Calls"); run(m, 0.1)
        check(f"{name}: Settings > Sideslip Calls turns it ON in flight", any("Sideslip monitor ON" in x for x in msgs(m)))
        fresh(m); run(m, 25)
        check(f"{name}: ... then pedal calls", len(pedal(m)) > 0)
    # turn for track: target due north 50 km, track ang deg -> diff -ang (turn left)
    for deg in (10, 20, 30):
        res = []
        for ang in (deg - 5, deg + 5):
            m = new(crew, f"{{ slipOn = false, slipHold = 4, turnOn = true, turnDeg = {deg} }}", ball=False)
            fly(m, 200, ang); nav_on(m, crew)
            res.append(turn_cues(m))
        check(f"{name}: turn cues {deg} deg - track {deg - 5} deg off: silent; {deg + 5} deg off: Turn Left for Track",
              res[0] == [] and res[1] and all(f.endswith("Turn Left for Track.ogg") for f in res[1]))
    m = new(crew, "{ slipOn = false, slipHold = 4, turnOn = false, turnDeg = 10 }", ball=False)
    fly(m, 200, 40); nav_on(m, crew)
    check(f"{name}: turn cues off at mission start: 40 deg off track for 60 s, silent", turn_cues(m) == [])
    m.execute("MSG = {}"); menu(m, crew, "Settings", "Turn Cues"); run(m, 0.1)
    check(f"{name}: Settings > Turn Cues turns them ON in flight", any("Turn cues" in x and "ON" in x for x in msgs(m)))
    c = turn_cues(m)
    check(f"{name}: ... then Turn Left for Track", c and all(f.endswith("Turn Left for Track.ogg") for f in c))
    menu(m, crew, "Settings", "Turn Cues")
    check(f"{name}: ... and OFF again", turn_cues(m) == [])
    check(f"{name}: no script errors", not errs(m))

print("== C. The Gazelle is generated with it (tools/port_sa342_from_oh6.py)")
sa = open(os.path.join(AC, "SA342", "SA342_CopilotAI.lua"), encoding="utf-8").read()
check("C: SA342_CopilotAI.lua has CREW_TEXT.SLIP.config(DCSCREW_CALLS), HOLD_S = 4, TURN_CUE.deg",
      "CREW_TEXT.SLIP.config(DCSCREW_CALLS)" in sa and "HOLD_S = 4," in sa and "diff > TURN_CUE.deg" in sa
      and "BALL_THRESH = 0.4" in sa)
done()
