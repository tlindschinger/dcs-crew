# Offline test for the v1.12 slip-ball sideslip calls (OH-6A copilot + profile).
#  Mission side (OH6_CopilotAI.lua): flag 10704 = 10000 + round(ball arg * 1000) from the mod (0 = none; the
#   copilot sets it back to 0 when used), flag 10705 = 10000 / 20000 (sign +1 / -1) + round(threshold * 1000).
#   Step on the ball: ball * sign > threshold -> "Right pedal", < -threshold -> "Left pedal"; beta (3 deg) without
#   a fresh reading, or after the ball has stood at 0 for 60 s with beta beyond 3 deg; 60 kt / 10 ft gates, 10 s;
#   log "Copilot: ball raw <arg> beta <deg>" every 10 s above 60 kt.
#   v1.13: the flag is read every 0.5 s; a ball call needs the ball beyond the threshold on one side
#   for 2 s in a row; the OH-6A / OH-6A calls say "Right pedal please, Boss" / "Left pedal please, Boss".
#  Hook side (profile.lua I.frame): the slipBall args -> flags 10704 / 10705 about once a second.
# Stand-ins only, not DCS: harness.lua (player frame x forward, z right), the "mod" here is a 1 s timer.
import os, math, re, lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = HERE + "/../../mission/OH6_CopilotAI.lua"
PROFILE = HERE + "/../../mod/Mods/Services/DCSCrew/Aircraft/OH-6A/profile.lua"
ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: ok_all = False

SETUP = """
FLAGLOG = {}
local set = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v) FLAGLOG[#FLAGLOG + 1] = {f = tostring(f), v = v, t = timer.getTime()}; set(f, v) end
atmosphere.getWind = function() return {x = 0, y = 0, z = 0} end
coord = {LOtoLL = function(p) return 42 + p.x / 111000, 42 + p.z / 82600, 0 end}
-- the mod: sound ids taken (10720 back to 0), and the ball reading every second while BALLRAW is set
BALLCFG = 10250
timer.scheduleFunction(function(_, t)
  set("10720", 0)
  if BALLRAW then set("10704", 10000 + math.floor(BALLRAW * 1000 + 0.5)); set("10705", BALLCFG) end
  return t + 1
end, nil, 0.5)
trigger.action.setUserFlag('10725', 1)
"""
def new():
    m = L.LuaRuntime()
    m.execute(open(HERE + "/harness.lua", encoding="utf-8").read())
    m.execute(SETUP)
    m.execute(open(SCRIPT, encoding="utf-8").read())
    m.execute("runUntil(3)")
    return m
KT = 0.514444
def fly(m, kt, beta_deg):
    v = kt * KT
    m.execute(f"VEL = {{x = {v * math.cos(math.radians(beta_deg))}, y = 0, z = {v * math.sin(math.radians(beta_deg))}}}")
def ball(m, raw, cfg=10250):
    m.execute(f"BALLRAW = {'nil' if raw is None else raw}; BALLCFG = {cfg}")
    if raw is None: m.execute("trigger.action.setUserFlag('10704', 0)")
def run(m, dt): m.execute(f"runUntil(timer.getTime() + {dt})")
def pedal(m): return [x for x in m.eval("MSG").values() if "pedal" in x.lower() and "Sideslip" not in x]
def logs(m): return list(m.eval("LOG").values())
def fresh(m): m.execute("MSG = {}; LOG = {}")
def setting(m):
    st = m.eval("find(find(nil, 'Copilot').id, 'Settings')").id
    return m.eval(f"find({st}, 'Sideslip Calls')")

print("== 1. Ball to the right / left (step on the ball), the ball wins over beta")
m = new()
fly(m, 100, -5); ball(m, 0.4); fresh(m); run(m, 10.5)
print("   ", pedal(m), [l for l in logs(m) if "ball" in l][:3])
check("ball +0.400 with beta -5: 'Copilot: Right pedal please, Boss'", pedal(m) == ["Copilot: Right pedal please, Boss"])
check("  log: Copilot: ball raw +0.400 beta -5.0", any("Copilot: ball raw +0.400 beta -5.0" in l for l in logs(m)))
check("  log: sideslip from the slip ball", any("sideslip from the slip ball" in l for l in logs(m)))
check("  log: ball +0.400 (threshold 0.25, N s) ... right pedal", any(re.search(r"ball \+0\.400 \(threshold 0\.25, \d+ s\) at 100 kt TAS - right pedal", l) for l in logs(m)))
check("  sound id 30 (cp_pedal_right.ogg)", any(e.f == "10720" and e.v == 30 for e in m.eval("FLAGLOG").values()))
check("  flag 10704 set back to 0 after use", any(e.f == "10704" and e.v == 0 for e in m.eval("FLAGLOG").values()))
fly(m, 100, 5); ball(m, -0.4); fresh(m); run(m, 10)
check("ball -0.400 with beta +5: 'Copilot: Left pedal please, Boss'", pedal(m) == ["Copilot: Left pedal please, Boss"])
fresh(m); run(m, 30)
check("  every 10 s while it lasts (3 in 30 s)", len(pedal(m)) == 3)

print("== 2. Below the threshold: silent (beta not used while the ball reads)")
fly(m, 100, 8); ball(m, 0.2); fresh(m); run(m, 30)
check("ball +0.200 (threshold 0.25), beta +8: no call", pedal(m) == [])
check("  but the ball raw / beta log line every 10 s (3 in 30 s)", sum("Copilot: ball raw +0.200 beta +8.0" in l for l in logs(m)) == 3)
ball(m, -0.24); fresh(m); run(m, 20)
check("ball -0.240: no call", pedal(m) == [])

print("== 3. Sign and threshold from flag 10705 (profile slipBall signs, config ballThreshold)")
fly(m, 100, 0); ball(m, 0.4, 20250); fresh(m); run(m, 10)
check("sign -1: arg +0.400 = ball left -> Left pedal", pedal(m) == ["Copilot: Left pedal please, Boss"])
ball(m, 0.15, 10100); fresh(m); run(m, 10)
check("threshold 0.10: arg +0.150 -> Right pedal", pedal(m) == ["Copilot: Right pedal please, Boss"])

print("== 4. Dead flag: beta")
fly(m, 100, 5); ball(m, None); fresh(m); run(m, 10.5)
check("no reading, beta +5: Right pedal (beta)", pedal(m) == ["Copilot: Right pedal please, Boss"])
check("  log: ball raw none beta +5.0", any("Copilot: ball raw none beta +5.0" in l for l in logs(m)))
check("  log: sideslip from beta (no ball reading", any("sideslip from beta (no ball reading" in l for l in logs(m)))
check("  log: sideslip +5.0 deg ... right pedal", any("sideslip +5.0 deg at 100 kt TAS - right pedal" in l for l in logs(m)))
fly(m, 100, -5); fresh(m); run(m, 10)
check("no reading, beta -5: Left pedal", pedal(m) == ["Copilot: Left pedal please, Boss"])
ball(m, 0.5); fly(m, 100, 0); fresh(m); run(m, 10)
check("reading back: the ball again (Right pedal at beta 0)", pedal(m) == ["Copilot: Right pedal please, Boss"] and any("sideslip from the slip ball" in l for l in logs(m)))

print("== 5. Ball stuck at 0 for 60 s while beta > 3 deg: beta")
fly(m, 100, 0); ball(m, 0.0); fresh(m); run(m, 90)
check("ball 0, beta 0 for 90 s: silent, still the ball", pedal(m) == [] and not any("ball stuck" in l for l in logs(m)))
fly(m, 100, 5); fresh(m); run(m, 55)
check("ball 0, beta +5 for 55 s: silent", pedal(m) == [])
run(m, 20)   # zeroAt at the first 10 s step with beta +5, so the switch comes 60-70 s after the turn-in
check("  after 60 s: Right pedal from beta", pedal(m) and set(pedal(m)) == {"Copilot: Right pedal please, Boss"})
check("  log: beta (ball stuck at 0 while beta > 3 deg)", any("beta (ball stuck at 0 while beta > 3 deg)" in l for l in logs(m)))
fly(m, 100, 1); fresh(m); run(m, 20)
check("  stays on beta while the ball reads 0 (beta 1: silent, no switch back)", pedal(m) == [] and not any("from the slip ball" in l for l in logs(m)))
fly(m, 100, -5); ball(m, 0.3); fresh(m); run(m, 12)   # 12 s: the 2 s hold fits before the next step
check("  ball moves: the ball again (+0.300 -> Right pedal although beta -5)", pedal(m) == ["Copilot: Right pedal please, Boss"])
m2 = new(); fly(m2, 100, 5); ball(m2, 0.0); m2.execute("MSG = {}")
for _ in range(4):           # beta beyond 3 deg only now and then: the 60 s must be in one go
    run(m2, 40); fly(m2, 100, 1); run(m2, 10); fly(m2, 100, 5)
check("ball 0, beta +5 in 40 s spells with beta 1 between: never beta", pedal(m2) == [])

print("== 5b. Hold: the ball beyond the threshold for 2 s in a row")
m3 = new(); fly(m3, 100, 0); ball(m3, 0.0)
def next_step(m):
    # run in 0.25 s steps until the 10 s step has just logged its "ball raw" line; returns its time
    n = sum("ball raw" in l for l in logs(m))
    while sum("ball raw" in l for l in logs(m)) == n: run(m, 0.25)
    return m.eval("timer.getTime()")
ts = next_step(m3)                       # a step at ts, the next at ts + 10
run(m3, 10 - 1.6 - (m3.eval("timer.getTime()") - ts))
fresh(m3); ball(m3, 0.4); run(m3, 1.6 + 0.3)
check("ball +0.400 for under 2 s before the step: no call", pedal(m3) == [])
check("  but the step logged it (ball raw +0.400)", any("ball raw +0.400" in l for l in logs(m3)))
fresh(m3); run(m3, 10)
check("still beyond at the next step (held about 12 s): Right pedal please, Boss", pedal(m3) == ["Copilot: Right pedal please, Boss"])
ball(m3, 0.0); ts = next_step(m3)
fresh(m3)
t = 0.0
while t < 30:                            # beyond / inside the threshold every second: never 2 s in a row
    ball(m3, 0.4 if int(t) % 2 == 0 else 0.1); run(m3, 1.0); t += 1.0
check("beyond for 1 s, inside for 1 s, for 30 s: no call", pedal(m3) == [])
ball(m3, -0.4); fresh(m3); run(m3, 1.2)
ball(m3, 0.4); run(m3, 1.2); ball(m3, -0.4); run(m3, 1.2); ball(m3, 0.4); run(m3, 15)
check("side changes restart the hold; then right for 15 s: one Right call per step only",
      pedal(m3) and set(pedal(m3)) == {"Copilot: Right pedal please, Boss"})
check("  log: ball +0.400 (threshold 0.25, N s), N >= 2", all(int(re.search(r"threshold 0\.25, (\d+) s", l).group(1)) >= 2
      for l in logs(m3) if "right pedal" in l and "ball +" in l) and any("ball +" in l and "right pedal" in l for l in logs(m3)))
ball(m3, None); fly(m3, 100, -5); run(m3, 10)   # a step within 3 s may still use the last reading
fresh(m3); run(m3, 12)
check("no reading for over 3 s: the held ball is dropped, beta -5 -> Left pedal please, Boss",
      pedal(m3) and set(pedal(m3)) == {"Copilot: Left pedal please, Boss"})

print("== 6. Gates: 60 kt, 10 ft AGL, in the air, Settings toggle")
m = new(); ball(m, 0.6)
fly(m, 55, 0); fresh(m); run(m, 30)
check("55 kt, ball +0.600: silent, no ball raw log", pedal(m) == [] and not any("ball raw" in l for l in logs(m)))
fly(m, 100, 0); m.execute("land.getHeight = function() return 3000 - 2.5 end"); fresh(m); run(m, 30)
check("8 ft AGL: silent", pedal(m) == [])
m.execute("land.getHeight = function() return 100 end; PLAYER.inAir = function() return false end"); fresh(m); run(m, 30)
check("inAir() false: silent", pedal(m) == [])
m.execute("PLAYER.inAir = function() return true end")
setting(m).cmd(); fresh(m); run(m, 30)
check("Sideslip Calls OFF: silent", pedal(m) == [])
setting(m).cmd(); fresh(m); run(m, 10)
check("ON again: Right pedal", pedal(m) == ["Copilot: Right pedal please, Boss"])
check("no script errors", not any(l.startswith("ERR") or l.startswith("SCHEDERR") for l in logs(m) + logs(m2)))

print("== 7. Hook side: profile slipBall -> flags 10704 / 10705")
h = L.LuaRuntime()
P = h.execute(open(PROFILE, encoding="utf-8").read())
h.execute("""
ARGS, SENT, MLOG, CFG = {}, {}, {}, {}
function mkC(P)
  return { lfs = {attributes = function() return nil end}, log = function() end, mlog = function(s) MLOG[#MLOG + 1] = s end,
    config = CFG, P = P, dir = "", commonDir = "", now = function() return 0 end, modelTime = function() return 0 end,
    cockpitArg = function(n) return ARGS[n] end, inServer = function(code) SENT[#SENT + 1] = code end,
    getFlag = function() return 0 end, setFlag = function() end, outText = function() end, enqueue = function() end,
    soundExists = function() return false end, getDevice = function() return nil end, Export = function() return nil end }
end""")
I = P.create(h.eval("mkC")(P))
args = list(P.slipBall.args.values()); signs = list(P.slipBall.signs.values())
print("    args", args, "signs", signs, "flags", P.flags.BALL, P.flags.BALL_CFG)
check("flags BALL 10704 / BALL_CFG 10705, configDefaults ballThreshold 0.12",
      P.flags.BALL == "10704" and P.flags.BALL_CFG == "10705" and P.configDefaults.ballThreshold == 0.12)
check("mission fallback threshold (no BALL_CFG yet) BALL_THRESH = 0.12", "BALL_THRESH = 0.12," in open(SCRIPT).read())
def sent(): return list(h.eval("SENT").values())
def frame(t, active=True): I.frame(t, active)
def want(raw, sign, thr=0.12):
    return "trigger.action.setUserFlag('10704', %d) trigger.action.setUserFlag('10705', %d)" % (
        10000 + math.floor(raw * 1000 + 0.5), (20000 if sign < 0 else 10000) + math.floor(thr * 1000 + 0.5))
h.execute(f"ARGS[{args[0]}] = 0.3"); frame(10.0)
check(f"arg {args[0]} = 0.3 -> 10704 = 10300, 10705 = sign {signs[0]} + 250", sent() == [want(0.3, signs[0])])
check("  log: slip ball: arg %d" % args[0], any(("slip ball: arg %d" % args[0]) in s for s in h.eval("MLOG").values()))
frame(10.5); check("  at most once a second", len(sent()) == 1)
frame(11.0); check("  again after 1 s", len(sent()) == 2)
h.execute(f"ARGS[{args[0]}] = -1.7; CFG.ballThreshold = 0.1"); frame(12.0)
check("arg -1.7 clamped to -1 (9000), config ballThreshold 0.1 -> +100", sent()[-1] == want(-1.0, signs[0], 0.1))
h.execute("SENT = {}"); frame(20.0, active=False)
check("not in the aircraft: nothing sent", sent() == [])
h.execute("ARGS = {}"); frame(30.0)
check("arg unreadable (nil): nothing sent (the copilot falls back to beta)", sent() == [])
h.execute("CFG.ballThreshold = nil")
if len(args) > 1:
    h.execute(f"ARGS = {{[{args[0]}] = 0, [{args[1]}] = 0.2}}"); frame(40.0)
    check(f"first arg at 0, arg {args[1]} = 0.2: arg {args[1]} with its sign", sent()[-1] == want(0.2, signs[1]))
    h.execute(f"ARGS = {{[{args[0]}] = 0, [{args[1]}] = 0}}"); frame(41.0)
    check(f"all at 0: arg {args[0]} (0 -> 10000)", sent()[-1] == want(0.0, signs[0]))
h.execute(f"ARGS = {{[{args[0]}] = 0.05}}; SENT = {{}}"); I.missionStart(); frame(0.0)
check("missionStart: sends again at once", sent() == [want(0.05, signs[0])])

print("\nALL PASS" if ok_all else "\nSOME FAILED")
