# Offline test for the Gazelle's sideslip-call thresholds (v1.37, Toni: "It's very sensitive and difficult to fly
# accurately compared to the other helicopters, so we'll be more lenient"): double the OH-6A's.
#  SA342_CopilotAI.lua (made by tools/port_sa342_from_oh6.py): CREW_TEXT.SLIP.THRESH 6 deg (beta fallback),
#   BALL_THRESH 0.4 (v1.44; v1.37 0.24) (the ball threshold when flag 11705 carries none). Flags 11704 / 11705 (the OH-6A's + 1000).
#  profile.lua: ballThreshold default 0.4 (v1.44), the `or` fallback 0.4, P.fixConfig moves a saved
#   0.12 or 0.24 to 0.4 once (ballThresholdRev = 2); any other value is kept.
#  The OH-6A (and its mission copy) unchanged: 3 deg / 0.12.
# Stand-ins only, not DCS: test/oh6/harness.lua with the player in an "SA342M".
import os, re, lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
AC = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Aircraft")
SCRIPT = os.path.join(AC, "SA342", "SA342_CopilotAI.lua")
PROFILE = os.path.join(AC, "SA342", "profile.lua")
OH6 = os.path.join(AC, "OH-6A")
ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: ok_all = False

SRC = open(SCRIPT, encoding="utf-8").read()
print("== 1. The generated script's constants")
check("SA342_CopilotAI.lua: CREW_TEXT.SLIP THRESH = 6, BALL_THRESH = 0.4 (flags 11704 / 11705)",
      re.search(r"CREW_TEXT\.SLIP = \{[^}]*THRESH = 6,[^}]*BALL_FLAG = \"11704\", BALL_CFG = \"11705\", BALL_THRESH = 0\.4,", SRC) is not None)
TOOL = open(os.path.join(TOP, "tools", "port_sa342_from_oh6.py"), encoding="utf-8").read()
check("the substitution lives in tools/port_sa342_from_oh6.py (THRESH = 6 / BALL_THRESH = 0.4)",
      "THRESH = 6, MIN_AGL_FT" in TOOL and "BALL_THRESH = 0.4" in TOOL)
for f in (os.path.join(OH6, "OH6_CopilotAI.lua"), os.path.join(TOP, "mission", "OH6_CopilotAI.lua")):
    if os.path.exists(f):
        s = open(f, encoding="utf-8").read()
        check("OH-6A unchanged: %s THRESH = 3, BALL_THRESH = 0.12" % os.path.relpath(f, TOP),
              re.search(r"CREW_TEXT\.SLIP = \{[^}]*THRESH = 3,[^}]*BALL_THRESH = 0\.12,", s) is not None)
OP = open(os.path.join(OH6, "profile.lua"), encoding="utf-8").read()
check("OH-6A profile unchanged: ballThreshold = 0.12, `or 0.12`",
      re.search(r"ballThreshold\s*=\s*0\.12,", OP) is not None and "tonumber(config.ballThreshold) or 0.12" in OP)

print("== 2. Profile: default, fallback, one-time migration")
lua = L.LuaRuntime()
P = lua.eval("function(p) return dofile(p) end")(PROFILE)
check("v1.44 SA342 profile default ballThreshold 0.4", P.configDefaults.ballThreshold == 0.4)
PS = open(PROFILE, encoding="utf-8").read()
check("SA342 profile fallback `or 0.4`, no `or 0.12` left",
      "tonumber(config.ballThreshold) or 0.4" in PS and "or 0.12" not in PS)
fix = lua.eval("function(P, s) local own = loadstring('return ' .. s)(); local ch = P.fixConfig(own, own); return own, ch end")
for saved, want, wch in [
        ("{ ballThreshold = 0.12, hoverRev = 2 }", 0.4, True),             # Toni's saved v1.36 default
        ("{ ballThreshold = 0.12 }", 0.4, True),                           # with the hover migration too
        ("{ ballThreshold = 0.15, hoverRev = 2 }", 0.15, True),            # set by hand: kept
        ("{ ballThreshold = 0.3, hoverRev = 2 }", 0.3, True),
        ("{ ballThreshold = 0.24, hoverRev = 2, ballThresholdRev = 1 }", 0.4, True),     # v1.44: the v1.37 default moves to 0.4
        ("{ ballThreshold = 0.4, hoverRev = 2, ballThresholdRev = 1 }", 0.4, True),      # Toni set 0.4 by hand: kept
        ("{ ballThreshold = 0.3, hoverRev = 2, ballThresholdRev = 1 }", 0.3, True),
        ("{ ballThreshold = 0.12, hoverRev = 2, ballThresholdRev = 2 }", 0.12, False),   # already migrated: a later value is his
        ("{ ballThreshold = 0.24, hoverRev = 2, ballThresholdRev = 2 }", 0.24, False)]:
    own, ch = fix(P, saved)
    check("fixConfig %s -> ballThreshold %s, rev %s (%s)" % (saved, own.ballThreshold, own.ballThresholdRev, "changed" if ch else "unchanged"),
          own.ballThreshold == want and own.ballThresholdRev == 2 and bool(ch) == wch and own.hoverRev == 2)
own, ch = fix(P, "{ crewHoverMaxGsKt = 3, crewHoverMaxVsFpm = 100, ballThreshold = 0.12 }")
check("fixConfig: the hover migration still runs beside it (3 / 100 -> 6 / 200)",
      own.crewHoverMaxGsKt == 6 and own.crewHoverMaxVsFpm == 200 and own.ballThreshold == 0.4)
own, ch = fix(P, "{ ballThreshold = 0.12, hoverRev = 2 }"); own2, ch2 = lua.eval("function(P, o) return o, P.fixConfig(o, o) end")(P, own)
check("fixConfig a second time: nothing changes", own2.ballThreshold == 0.4 and not ch2)

print("== 3. The copilot: small slip no call, about double -> call")
SETUP = """
FLAGLOG = {}
PLAYER_TYPE = "SA342M"
local set = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v) FLAGLOG[#FLAGLOG + 1] = {f = tostring(f), v = v, t = timer.getTime()}; set(f, v) end
atmosphere.getWind = function() return {x = 0, y = 0, z = 0} end
coord = {LOtoLL = function(p) return 42 + p.x / 111000, 42 + p.z / 82600, 0 end}
BALLCFG = 10240
timer.scheduleFunction(function(_, t)
  set("11720", 0)
  if BALLRAW then set("11704", 10000 + math.floor(BALLRAW * 1000 + 0.5)); set("11705", BALLCFG) end
  return t + 1
end, nil, 0.5)
trigger.action.setUserFlag('11725', 1)
"""
import math
KT = 0.514444
def new():
    m = L.LuaRuntime()
    m.execute(open(os.path.join(TOP, "test", "oh6", "harness.lua"), encoding="utf-8").read())
    m.execute(SETUP)
    m.execute(SRC)
    m.execute("runUntil(3)")
    return m
def fly(m, kt, beta):
    v = kt * KT
    m.execute(f"VEL = {{x = {v * math.cos(math.radians(beta))}, y = 0, z = {v * math.sin(math.radians(beta))}}}")
def ball(m, raw, cfg=10240):
    m.execute(f"BALLRAW = {'nil' if raw is None else raw}; BALLCFG = {cfg}")
    if raw is None: m.execute("trigger.action.setUserFlag('11704', 0)")
def run(m, dt): m.execute(f"runUntil(timer.getTime() + {dt})")
def pedal(m): return [x for x in m.eval("MSG").values() if "pedal" in x.lower() and "Sideslip" not in x]
def logs(m): return list(m.eval("LOG").values())
def fresh(m): m.execute("MSG = {}; LOG = {}")
m = new()
fly(m, 100, 0); ball(m, 0.15); fresh(m); run(m, 30)
check("ball +0.150 (over the OH-6A's 0.12, under 0.24): no call", pedal(m) == [])
ball(m, -0.22); fresh(m); run(m, 30)
check("ball -0.220: no call", pedal(m) == [])
ball(m, 0.30); fresh(m); run(m, 12)
check("ball +0.300: Right pedal", pedal(m) == ["Copilot: Right pedal please, Boss"])
check("  log: ball +0.300 (threshold 0.24, N s) ... right pedal",
      any(re.search(r"ball \+0\.300 \(threshold 0\.24, \d+ s\) at 100 kt TAS - right pedal", l) for l in logs(m)))
ball(m, -0.30); fresh(m); run(m, 12)
check("ball -0.300: Left pedal", pedal(m) == ["Copilot: Left pedal please, Boss"])
ball(m, 0.45, 10000); fresh(m); run(m, 15)   # v1.37: 15 s - the 4 s hold (ballThresholdTime) fits before a step
check("v1.44 flag 11705 without a threshold: the script's 0.4 (log threshold 0.40)",
      pedal(m) and set(pedal(m)) == {"Copilot: Right pedal please, Boss"} and any("(threshold 0.40," in l or "(threshold 0.4," in l for l in logs(m)))
ball(m, 0.30, 10000); fresh(m); run(m, 20)
check("  ... ball +0.300 then: no call", pedal(m) == [])

print("== 4. Beta fallback (no ball reading): 6 deg")
m = new(); ball(m, None)
fly(m, 100, 4); fresh(m); run(m, 30)
check("no ball, beta +4 (over the OH-6A's 3): no call", pedal(m) == [])
fly(m, 100, -5.5); fresh(m); run(m, 20)
check("no ball, beta -5.5: no call", pedal(m) == [])
fly(m, 100, 7); fresh(m); run(m, 10.5)
check("no ball, beta +7: Right pedal", pedal(m) == ["Copilot: Right pedal please, Boss"]
      and any("sideslip +7.0 deg at 100 kt TAS - right pedal" in l for l in logs(m)))
fly(m, 100, -7); fresh(m); run(m, 10)
check("no ball, beta -7: Left pedal", pedal(m) == ["Copilot: Left pedal please, Boss"])
m = new(); fly(m, 100, 5); ball(m, 0.0); fresh(m); run(m, 90)
check("ball stuck at 0 with beta +5 (under 6) for 90 s: silent, no switch to beta",
      pedal(m) == [] and not any("ball stuck" in l for l in logs(m)))
fly(m, 100, 7); fresh(m); run(m, 80)
check("  beta +7 for 80 s: 'beta (ball stuck at 0 while beta > 6 deg)', Right pedal",
      pedal(m) and set(pedal(m)) == {"Copilot: Right pedal please, Boss"} and any("ball stuck at 0 while beta > 6 deg" in l for l in logs(m)))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
raise SystemExit(0 if ok_all else 1)
