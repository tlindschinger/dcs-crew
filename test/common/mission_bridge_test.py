# Offline test for Middle Way release 2 (16 Dec 2026): the single-player mission bridge
# (Common/Client/MissionBridge.lua hook side, MissionBridgeAgent.lua mission side).
#   1. The agent alone (a plain Lua state with trigger / world stand-ins): the call whitelist, the
#      event queue (bounded, dropped count), poll text is data only, more event ids on request
#      (S_EVENT_HIT / SHOT: initiator / target as name, coalition, point; the weapon's type and
#      target, and DCSCREW_BRIDGE.weapon(k) for its live state), stop.
#   2. The hook side alone: v1.40 protected mission -> bridge through 'server'; no agent file; parse.
#   3. The full hook, Sandbox mode (Special page) in single player, every crew aircraft: the bridge
#      comes up; F10 marks placed in the mission state reach the crew (TGT marker set, DCT Marker
#      item); a DF350 mark starts a transmitter in the mission state, removing it stops it; the
#      Nearest mark, Signal Flares and the Divert Beacon go to the mission state; the note leaves
#      out F10 marks / DF beacons / flares and (16 Dec) hit / gunfire calls / bomb reports; a hit on
#      us -> "We're hit", enemy shooting start close by and a shot at us -> "Taking fire"; Mosquito:
#      a bomb released by us is followed through the bridge to the impact report.
#   4. v1.40: protected mission -> bridge; 'server' refused -> release 1 answers; MP client: none; host: bridge.
#   4b. v1.36 (Toni's v1.35 log): the Gazelle (sandbox-first) in Auto in single player gets the
#      bridge too - F10 marks, DF350 mark, Divert Beacon, ADF to DF Mark, Signal Flares, "We're hit",
#      "Taking fire"; the load / startup log lines say sandbox-first and whether the bridge is up.
#      Gazelle on an MP client: no bridge, logged why; items say "not available". v1.40: protected: bridge.
#   5. Mission end stops it; an older agent's name-only event still works.
# Stand-ins only, not DCS.
import os, sys
import lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
from env import check, done, TOP

MOD = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew")
CLIENT_DIR = os.path.join(MOD, "Common", "Client")
AGENT = os.path.join(CLIENT_DIR, "MissionBridgeAgent.lua")
HOOKSIDE = os.path.join(CLIENT_DIR, "MissionBridge.lua")

print("== 1. The mission-side agent alone")
m = L.LuaRuntime(unpack_returned_tuples=True)
m.execute('''
CALLS, HANDLERS, REMOVED = {}, {}, 0
trigger = { action = {} }
for _, n in ipairs({ "markToAll", "markToGroup", "markToCoalition", "removeMark", "signalFlare",
                     "radioTransmission", "stopRadioTransmission", "explosion", "setUserFlag" }) do
  trigger.action[n] = function(...) CALLS[#CALLS + 1] = { n = n, a = { ... } } end
end
trigger.action.radioTransmission = function(f, p, mod, loop, hz, pw, name)
  if hz == -1 then error("bad frequency") end
  CALLS[#CALLS + 1] = { n = "radioTransmission", a = { f, p, mod, loop, hz, pw, name } }
end
world = { addEventHandler = function(h) HANDLERS[#HANDLERS + 1] = h end,
          removeEventHandler = function(h) REMOVED = REMOVED + 1
            for i, x in ipairs(HANDLERS) do if x == h then table.remove(HANDLERS, i) end end end }
function fire(e) for _, h in ipairs(HANDLERS) do h:onEvent(e) end end
function unit(n, c, p) return { getName = function() return n end, getCoalition = function() return c end,
                                getPoint = function() return p end } end
timer = { getTime = function() return T or 0 end }
''')
src = open(AGENT, encoding="utf-8").read()
r = m.execute(src)
check("agent answers 'DCSCrew bridge 1', one event handler", r == "DCSCrew bridge 1" and m.eval("#HANDLERS") == 1)
check("call markToAll: ok, args through (nil hole kept)",
      m.eval("DCSCREW_BRIDGE.call('markToAll', { n = 5, 7, 'TGT', { x = 1, y = 0, z = 2 }, nil, '' })") == "ok"
      and m.eval("CALLS[1].n") == "markToAll" and m.eval("CALLS[1].a[2]") == "TGT" and m.eval("CALLS[1].a[4]") is None
      and m.eval("CALLS[1].a[5]") == "")
check("a call outside the list (explosion) is refused, nothing done",
      m.eval("DCSCREW_BRIDGE.call('explosion', { n = 2, {}, 100 })").startswith("error: not a bridge call")
      and m.eval("#CALLS") == 1)
check("a failing call answers 'error: ...'", "bad frequency" in m.eval(
      "DCSCREW_BRIDGE.call('radioTransmission', { n = 7, 'f', {x=0,y=0,z=0}, 0, true, -1, 100, 'x' })"))
m.execute("fire({ id = 25, idx = 4, text = 'TGT', pos = { x = 1, y = 2, z = 3 }, coalition = 2, groupID = -1, initiator = unit('Heli-1-1') })")
m.execute("fire({ id = 2, target = unit('Heli-1-1') })")   # not forwarded (marks only by default)
m.execute("fire({ id = 27, idx = 4 })")
txt = m.eval("DCSCREW_BRIDGE.poll()")
lst = m.eval("function(s) local f = loadstring('return ' .. s); setfenv(f, {}); return f() end")(txt)
check("poll: the two mark events as data (hit not forwarded by default)", len(lst) == 2 and lst[1].id == 25 and lst[2].id == 27)
check("poll: idx / text / pos / coalition / groupID / initiator name", lst[1].idx == 4 and lst[1].text == "TGT"
      and lst[1].pos.z == 3 and lst[1].coalition == 2 and lst[1].groupID == -1 and lst[1].initiator.name == "Heli-1-1")
check("poll empties the queue", m.eval("DCSCREW_BRIDGE.poll()") == "{}")
m.execute("for i = 1, 250 do fire({ id = 26, idx = i, text = 'x' }) end")
n, got_drop = 0, None
for _ in range(10):
    lst = m.eval("function(s) local f = loadstring('return ' .. s); setfenv(f, {}); return f() end")(m.eval("DCSCREW_BRIDGE.poll()"))
    for e in lst.values():
        if e.id == -1: got_drop = e.dropped
        else: n += 1
check("queue bounded at 200: 200 delivered, 50 reported dropped", n == 200 and got_drop == 50)
check("start({1, 2, 25, 26, 27}): more event ids on request", m.eval("DCSCREW_BRIDGE.start({ 1, 2, 25, 26, 27 })") == "ok")
m.execute("WX = true; W = { getDesc = function() return { typeName = 'SA-6 9M336', category = 1 } end,"
          " getTarget = function() return unit('Heli-1-1', 2) end, isExist = function() return WX end,"
          " getPoint = function() return { x = 5, y = 6, z = 7 } end, getVelocity = function() return { x = -1, y = -2, z = -3 } end }")
m.execute("fire({ id = 1, initiator = unit('SAM-1', 1, { x = 100, y = 10, z = 200 }), weapon = W });"
          " fire({ id = 2, initiator = unit('SAM-1', 1), target = unit('Heli-1-1', 2), weapon = W })")
PARSE = m.eval("function(s) local f = loadstring('return ' .. s); setfenv(f, {}); return f() end")
lst = PARSE(m.eval("DCSCREW_BRIDGE.poll()"))
check("shot / hit forwarded: initiator / target as name, coalition, point; weapon type and its target",
      len(lst) == 2 and lst[1].id == 1 and lst[2].id == 2 and lst[2].initiator.name == "SAM-1" and lst[2].initiator.coalition == 1
      and lst[1].initiator.p.z == 200 and lst[2].target.name == "Heli-1-1" and lst[2].target.coalition == 2
      and lst[2].weapon.type == "SA-6 9M336" and lst[2].weapon.category == 1 and lst[2].weapon.target.name == "Heli-1-1")
k = lst[1].weapon.k
w = PARSE(m.eval(f"DCSCREW_BRIDGE.weapon({k})"))
check("weapon(k): the live weapon - exists, point, velocity", w.x is True and w.p.y == 6 and w.v.z == -3)
m.execute("WX = false")
check("weapon(k) once it is gone: x = false, and forgotten", PARSE(m.eval(f"DCSCREW_BRIDGE.weapon({k})")).x is False
      and m.eval(f"DCSCREW_BRIDGE.w[{k}]") is None)
check("weapon(unknown k): x = false", PARSE(m.eval("DCSCREW_BRIDGE.weapon(99999)")).x is False)
m.execute("WX = true; T = 0; for i = 1, 70 do fire({ id = 1, initiator = unit('SAM-1', 1), weapon = W }) end; DCSCREW_BRIDGE.poll()")
check("weapons kept: at most 64", m.eval("(function() local n = 0 for _ in pairs(DCSCREW_BRIDGE.w) do n = n + 1 end return n end)()") == 64)
m.execute("T = 500; fire({ id = 1, initiator = unit('SAM-1', 1), weapon = W }); DCSCREW_BRIDGE.poll()")
check("weapons kept 200 s: older ones dropped", m.eval("(function() local n = 0 for _ in pairs(DCSCREW_BRIDGE.w) do n = n + 1 end return n end)()") == 1)
r = m.execute(src)
check("a second injection replaces the first (old handler removed)", r == "DCSCrew bridge 1" and m.eval("REMOVED") == 1
      and m.eval("#HANDLERS") == 1)
m.execute("DCSCREW_BRIDGE.stop()")
check("stop: handler removed, no more events", m.eval("#HANDLERS") == 0)

print("== 2. The hook side alone")
h = L.LuaRuntime(unpack_returned_tuples=True)
h.execute(f'''
MK = dofile({HOOKSIDE!r}); LOGS = {{}}
function mk(answer, path)
  SENT = {{}}
  return MK({{ log = function(s) LOGS[#LOGS + 1] = s end, agentPath = path or {AGENT!r},
              dostring = function(st, c) SENT[#SENT + 1] = st; return answer(st, c) end }})
end
function logs(s) local n = 0 for _, l in ipairs(LOGS) do if l:find(s, 1, true) then n = n + 1 end end return n end
''')
h.execute("B = mk(function(st, c) if st == 'mission' then return 'Invalid state name', false end return 'DCSCrew bridge 1', true end)")
ok = h.eval("B.start('t')")
check("v1.40: protected mission ('mission' state blocked): the bridge comes up through 'server' (Toni, 19 Dec)",
      ok and h.eval("B.up()") and "mission" not in list(h.eval("SENT").values()))
h.execute("B.stop('t')")
h.execute("B = mk(function() return 'ok', true end, '/nonexistent/agent.lua')")
ok, why = h.eval("B.start('t')")
check("agent file missing: not started", not ok and why == "agent missing")
h.execute("B = mk(function(st, c) return '', true end)")
ok, why = h.eval("B.start('t')")
check("the agent doesn't answer: not started", not ok and why == "no answer")
check("parse: data only (no globals in the poll text)", h.eval("B.parse('{ os.exit() }')") is None
      and h.eval("B.parse('{ [1] = { id = 25 } }')[1].id") == 25)
check("call / poll while down: nothing", h.eval("select(2, B.call('markToAll', 1))") == "no mission bridge"
      and h.eval("#B.poll(10)") == 0)

print("== 2b. v1.40: autoexec.cfg lists (DCS 2.9.18+): userhooks in allow_unsafe_api, server in allow_dostring_in")
import tempfile
AE = os.path.join(tempfile.mkdtemp(), "autoexec.cfg")
h.execute(f"""
function mkA(answer)
  SENT = {{}}
  return MK({{ log = function(s) LOGS[#LOGS + 1] = s end, agentPath = {AGENT!r}, autoexecPath = {AE!r},
              dostring = function(st, c) SENT[#SENT + 1] = st; return answer(st, c) end }})
end
function MV(t) local r = {{}} for i, m in ipairs(t) do r[i] = m.value end return table.concat(r, ",") end""")
def miss(text):
    h.globals().TXT = text
    return h.eval("MV(B.autoexecMissing(TXT))")
TONI = 'if not net then net = {} end\nnet.allow_unsafe_api = { "userhooks", }\nnet.allow_dostring_in = { "server", }\n'
check("autoexecMissing: Toni's file (both lists, no mission) -> nothing missing", miss(TONI) == "")
check("autoexecMissing: server commented out inside the list -> server",
      miss('net.allow_unsafe_api = { "userhooks" }\nnet.allow_dostring_in = {\n  -- "server",\n  "export",\n}') == "server")
check("autoexecMissing: the old call form doesn't count -> both",
      miss('net.allow_dostring_in("server")\nnet.allow_dostring_in("mission")') == "userhooks,server")
check("autoexecMissing: table.insert form counts (what the .bat adds)",
      miss("table.insert(net.allow_unsafe_api, 'userhooks')\ntable.insert(net.allow_dostring_in, \"server\")") == "")
check("autoexecMissing: no file -> both", miss(None) == "userhooks,server")
check("linesText: both", h.eval("B.linesText(B.autoexecMissing(nil))") ==
      '"userhooks" in net.allow_unsafe_api and "server" in net.allow_dostring_in')
NOANS = "function(st, c) return 'not allowed', false end"
open(AE, "w").write('net.allow_unsafe_api = { "userhooks", }\n')
h.execute("LOGS = {}"); h.execute(f"B = mkA({NOANS})")
ok, why = h.eval("B.start('t')")
check("server missing, the agent doesn't answer: reason autoexec, B.missing = server, logged with the .bat, only 'server' tried",
      not ok and why == "autoexec" and h.eval("MV(B.missing)") == "server"
      and h.eval("logs('not started - autoexec.cfg has no \"server\" in net.allow_dostring_in')") == 1
      and h.eval("logs('Set up autoexec.cfg for DCSCrew.bat')") == 1 and list(h.eval("SENT").values()) == ["server"])
os.remove(AE)
h.execute("LOGS = {}"); h.execute(f"B = mkA({NOANS})")
ok, why = h.eval("B.start('t')")
check("no autoexec.cfg: reason autoexec, both named, 'not found' logged",
      not ok and why == "autoexec" and h.eval("MV(B.missing)") == "userhooks,server"
      and h.eval("logs('autoexec.cfg not found, needs \"userhooks\" in net.allow_unsafe_api and \"server\" in net.allow_dostring_in')") == 1)
open(AE, "w").write(TONI)
h.execute("LOGS = {}"); h.execute(f"B = mkA({NOANS})")
ok, why = h.eval("B.start('t')")
check("file fine but no answer: 'no answer', nothing about protected missions", not ok and why == "no answer"
      and h.eval("logs('protected')") == 0)

CE = open(os.path.join(HERE, "crew_env_test.py"), encoding="utf-8").read()   # its helpers: make_env, msgs, answer ...
exec(CE[CE.index("OD_LUA = r'''"):CE.index("for key, typ, crew, glob, uid, label, bomb in AIRCRAFT:")])
exec(CE[CE.index("MENU_SRC = open"):CE.index("for key, typ, crew, glob, uid, label, bomb in AIRCRAFT:", CE.index("MENU_SRC = open"))])

REC = '''
MCALLS = {}
for _, n in ipairs({ "markToAll", "markToGroup", "markToCoalition", "removeMark", "signalFlare",
                     "radioTransmission", "stopRadioTransmission" }) do
  trigger.action[n] = function(...) MCALLS[#MCALLS + 1] = { n = n, a = { ... } } end
end
function MC(n) local t = {} for _, c in ipairs(MCALLS) do if c.n == n then t[#t + 1] = c end end return t end
'''


def mcalls(e, n): return list(e.mission.eval(f"MC({n!r})").values())


DFG = {"Mosquito": "MOSQUITO_DF", "UH-1H": "HUEYCREW_DF", "Mi-8MT": "MI8CREW_DF", "OH-6A": "OH6CREW_DF"}
for key, typ, crew, glob, uid, label, bomb in AIRCRAFT:
    print(f"== 3. {key}, Sandbox in single player: the mission bridge")
    e = make_env([key], typ, uid, "sandbox")
    e.mission.execute(REC)
    e.frames(8)
    check(f"{key}: bridge up (logged), agent in the mission state", e.logs("mission bridge: up (DCSCrew bridge 1")
          and e.mission.eval("DCSCREW_BRIDGE ~= nil and DCSCREW_BRIDGE.handler ~= nil") and e.ev("CL().bridgeOn()"))
    check(f"{key}: crew still in the client world, no crew script in the mission state",
          e.logs(f"loading {crew} into this client's world") and not e.scripts_sent() and e.mission.eval(glob) is None)
    dfg = e.ev("(function() for k, v in pairs(W().env) do if type(k) == 'string' and k:find('_DF$') and type(v) == 'table' then return k end end end)()")
    check(f"{key}: DF settings with bridge = true, no client / sandbox flags, no truck ({dfg})",
          dfg and e.ev(f"W().env.{dfg}.bridge") is True and e.ev(f"W().env.{dfg}.client") is None
          and e.ev(f"W().env.{dfg}.sandbox") is None and e.ev(f"W().env.{dfg}.truck") is False)
    note = " ".join(m_ for m_ in msgs(e) if "Sandbox mode - " in m_)
    check(f"{key}: the note leaves out F10 marks / DF beacons / flares / hit / gunfire calls / bomb reports / DCS messages",
          note and not any(x in note for x in ["F10 map marks", "Divert Beacon", "Signal Flares", "We're hit", "Taking fire",
                                                 "bomb impact reports", "DCS message area"]) and "airfields captured" in note)
    check(f"{key}: logged: those work through the mission bridge",
          e.logs("(F10 marks, DF beacons, flares, hit call, gunfire calls" + (", bomb reports" if bomb else "") + " work through the mission bridge)"))
    check(f"{key}: the agent forwards shots, hits, shooting start and marks (1, 2, 23, 25-27)",
          e.logs("events 1, 2, 23, 25, 26, 27") and all(e.mission.eval(f"DCSCREW_BRIDGE.handler ~= nil") for _ in [0]))
    e.run(PRESS_LUA)
    # an F10 mark placed by the player (the mission state's world event)
    e.mission.execute("fire({ id = 25, idx = 4242, text = 'TGT', pos = { x = 30000, y = 0, z = 5000 }, coalition = 2, groupID = -1 })")
    e.frames(1)
    check(f"{key}: F10 mark TGT reaches the {crew} ('TGT marker set')", any(f"{crew}: TGT marker set" in x for x in msgs(e)))
    names = (e.ev("MENU_NAMES('DCT Marker')") or "").split("|")
    check(f"{key}: DCT Marker lists TGT (no 'No F10 marks' item)", "TGT" in names and "No F10 marks" not in names)
    # a DF<freq> mark: a transmitter in the mission state
    n0 = len(mcalls(e, "radioTransmission"))
    e.mission.execute("fire({ id = 25, idx = 4243, text = 'DF350', pos = { x = 31000, y = 0, z = 5000 }, coalition = 2, groupID = -1 })")
    e.frames(1)
    rt = mcalls(e, "radioTransmission")[n0:]
    check(f"{key}: DF350 mark -> radioTransmission on 350 kHz in the mission state", len(rt) == 1 and rt[0].a[5] == 350000)
    e.frames(1)
    said = f"DF beacon set on {'350 kc/s' if bomb else '350 kHz'} (no vehicle)"
    check(f"{key}:   said '{said}'", e.logs(said))
    e.mission.execute("fire({ id = 27, idx = 4243 })"); e.frames(1)
    check(f"{key}: mark removed -> stopRadioTransmission", any(c.a[1] == rt[0].a[7] for c in mcalls(e, "stopRadioTransmission")) if rt else False)
    ok, got = answer(e, "Nearest>Airfields>Kutaisi")
    near = [c for c in mcalls(e, "markToAll") + mcalls(e, "markToGroup") if "Nearest" in str(c.a[2])]
    check(f"{key}: Nearest > Airfields > Kutaisi: the Nearest mark drawn in the mission state", ok and near
          and "no Nearest mark" not in got)
    e.frames(1)
    n0 = len(mcalls(e, "signalFlare"))
    ok, got = answer(e, "Nearest>Signal Flares"); e.frames(6)
    check(f"{key}: Signal Flares -> signalFlare in the mission state (green)", ok and len(mcalls(e, "signalFlare")) > n0
          and mcalls(e, "signalFlare")[-1].a[2] == 0 and "not available" not in got)
    n0 = len(mcalls(e, "radioTransmission"))
    k0 = len(msgs(e))
    ok, got = answer(e, "Nearest>Divert Beacon"); e.frames(2)
    check(f"{key}: Divert Beacon -> radioTransmission in the mission state", ok and len(mcalls(e, "radioTransmission")) > n0
          and e.logs(f"{crew}: DF beacon on at Kutaisi"))
    check(f"{key}: no 'not available' answers", not [x for x in msgs(e) if "not available in Sandbox mode" in x])
    # hit / shot events in the mission state (Toni, 16 Dec)
    me = e.ev("W().env.world.getPlayer():getName()")
    fx, fy, fz = e.ev("FL.x"), e.ev("FL.y") or 0, e.ev("FL.z")
    e.mission.execute(f"""
      function BU(n, c, p) return {{ getName = function() return n end, getCoalition = function() return c end,
                                     getPoint = function() return p end }} end
      ME = BU({me!r}, 2, {{ x = {fx}, y = {fy}, z = {fz} }})
      ENEMY = BU('ZSU-1', 1, {{ x = {fx} + 1500, y = {fy}, z = {fz} }})""")
    who = "Navigator" if bomb else "Copilot"
    e.mission.execute("fire({ id = 2, initiator = ENEMY, target = ME })"); e.frames(1)
    check(f"{key}: a hit on us in the mission state -> \"{who}: We're hit\"", any(f"{who}: We're hit" in x for x in msgs(e)))
    e.mission.execute("fire({ id = 23, initiator = ENEMY })"); e.frames(1)
    tf = e.logs(f"{who}: Taking fire")
    check(f"{key}: enemy shooting start 1.5 km away -> \"Taking fire\" with a clock position", len(tf) == 1 and "o'clock" in tf[0])
    e.frames(21)
    e.mission.execute("fire({ id = 1, initiator = ENEMY, weapon = { getDesc = function() return { typeName = 'ZU-23', category = 0 } end,"
                      " getTarget = function() return ME end, isExist = function() return true end } })"); e.frames(1)
    check(f"{key}: a shot at us (weapon target = us) -> \"Taking fire\" again (after the 20 s gap)",
          len(e.logs(f"{who}: Taking fire")) == 2)
    check(f"{key}: no errors from the hit / shot events", not errors(e))
    if errors(e): print("    ", errors(e)[:4])
    check(f"{key}: no errors", not errors(e))
    if errors(e): print("    ", errors(e)[:4])
    if bomb:
        src_ = open(os.path.join(MOD, "Aircraft", "Mosquito", "Mosquito_NavigatorAI.lua"), encoding="utf-8").read()
        check("Mosquito: after 'Bombs away!' no 'not available' line with the bridge (notHere(.., false); static)",
              'CREW_TEXT.DF.notHere("Bomb impact reports", false)' in src_)
        # a bomb released by us: the shot event and the weapon's fall through the bridge
        e.mission.execute(f"""
          BOMB = {{ x = true, p = {{ x = {fx} + 200, y = 400, z = {fz} }}, v = {{ x = 50, y = -60, z = 0 }} }}
          BW = {{ getDesc = function() return {{ typeName = 'British_GP_500LB_Bomb_Mk4', category = 3 }} end,
                  getTarget = function() return nil end, isExist = function() return BOMB.x end,
                  getPoint = function() return BOMB.p end, getVelocity = function() return BOMB.v end }}""")
        tgt = e.logs("TGT marker set")
        e.mission.execute("fire({ id = 1, initiator = ME, weapon = BW })"); e.frames(1)
        check("Mosquito: our bomb's shot event -> the weapon is tracked (no 'no target' line)",
              tgt and not e.logs("impact not scored"))
        e.mission.execute(f"BOMB.p = {{ x = {fx} + 400, y = 0.5, z = {fz} + 30 }}"); e.frames(2)
        # v1.49: one report per stick, 1 s after the last bomb is down; "Navigator:" (was "Bombardier:")
        for _ in range(40):
            if e.logs("Navigator: Bomb (500 lb GP) - impact"): break
            e.frames(1)
        imp = e.logs("Navigator: Bomb (500 lb GP) - impact")
        check("Mosquito: the bomb at ground level -> 'Navigator: Bomb (500 lb GP) - impact ... from ...' (v1.49: per stick)", len(imp) == 1)
        if not imp: print("    ", [x for x in msgs(e) if "Bomb" in x][-3:])
        check("Mosquito: weapon state asked through the bridge (DCSCREW_BRIDGE.weapon)", e.mission.eval("DCSCREW_BRIDGE.wn") >= 2)
        i = src_.index("function CREW_TEXT.TGT.autoMark(pos)")
        check("Mosquito: AUTO TARGET is a trigger.action.markToAll (goes through the bridge; static)",
              'trigger.action.markToAll(id, "AUTO TARGET", pos, true, "")' in src_[i:i + 500])

print("== 4. Protected mission: bridge (v1.40); MP client: none; host: bridge")
e = make_env(["UH-1H"], "UH-1H", "102", "sandbox", protected=True)
e.mission.execute(REC)
e.frames(8)
check("v1.40: protected + Sandbox: bridge up through 'server' (Toni, 19 Dec: F10 marks and DF work there)",
      e.ev("CL().bridgeOn()") and e.logs("mission bridge: up") and e.mission.eval("DCSCREW_BRIDGE") is not None
      and not e.logs("the mission state doesn't answer"))
cw = open(os.path.join(CLIENT_DIR, "ClientWorld.lua"), encoding="utf-8").read()
i = cw.index("local function missileCheck()")
check("client world: no missile stand-in shot event while the bridge is up (the real shot comes through it; static)",
      "if Bm and Bm.up() then return end" in cw[i:i + 400])
e.run(PRESS_LUA)
ok, got = answer(e, "Nearest>Airfields>Kutaisi"); e.frames(1)
ok, got = answer(e, "Nearest>Signal Flares"); e.frames(6)
check("protected: Signal Flares through the bridge", mcalls(e, "signalFlare"))
NOSRV = "local d = net.dostring_in; net.dostring_in = function(s, c) if s == 'server' then return 'not allowed', false end return d(s, c) end"
e = make_env(["UH-1H"], "UH-1H", "102", "sandbox")
e.run(NOSRV); e.run("HANDLER.onMissionLoadEnd()"); e.frames(8)
note = " ".join(m_ for m_ in msgs(e) if "Sandbox mode - " in m_)
check("no bridge: the note lists F10 marks, DF beacons, Signal Flares, \"We're hit\", \"Taking fire\"; no DCS messages",
      not e.ev("CL().bridgeOn()") and all(x in note for x in ["F10 map marks", "Divert Beacon", "Signal Flares", "We're hit", "Taking fire"])
      and "DCS message area" not in note)
e.run(PRESS_LUA)
ok, got = answer(e, "Nearest>Signal Flares")
check("no bridge: Signal Flares 'not available in Sandbox mode' (release 1)", ok and "Signal flares not available in Sandbox mode." in got)
e = make_env(["OH-6A"], "OH-6A", "102", None)
e.run("DCS.isMultiplayer = function() return true end; DCS.isServer = function() return false end")
e.run("HANDLER.onMissionLoadEnd()"); e.frames(10)
check("MP client: no bridge, no agent", not e.ev("CL().bridgeOn()") and e.mission.eval("DCSCREW_BRIDGE") is None
      and not e.logs("mission bridge: up"))
check("v1.36: MP client: logged why there is no bridge", e.logs("mission bridge: not started - multiplayer client"))
e = make_env(["Mi-8MT"], "Mi-8MT", "102", "sandbox", where="host")
e.mission.execute(REC)
e.frames(8)
check("host + Sandbox: bridge up", e.ev("CL().bridgeOn()") and e.logs("mission bridge: up"))
e.run(PRESS_LUA)
ok, got = answer(e, "Nearest>Airfields>Kutaisi"); e.frames(1)
ok, got = answer(e, "Nearest>Signal Flares"); e.frames(6)
check("host: Signal Flares through the bridge", mcalls(e, "signalFlare"))

print("== 4c. v1.40: autoexec.cfg without \"server\": the note once per mission")
e = make_env(["UH-1H"], "UH-1H", "102", None)
open(e.root + "/Config/autoexec.cfg", "w").write('net.allow_unsafe_api = { "userhooks", }\nnet.allow_dostring_in = { "mission", }\n')
e.run(NOSRV); e.run("HANDLER.onMissionLoadEnd()"); e.frames(8)
NOTE = ('DCSCrew: autoexec.cfg needs "server" in net.allow_dostring_in for map marks, flares, DF beacons and hit calls.'
        ' Run "Set up autoexec.cfg for DCSCrew.bat" (Saved Games\\DCS\\Mods\\Services\\DCSCrew), then restart DCS.')
def shown(e): return len([x for x in e.log() if x.startswith("client message") and NOTE in x])
check("no bridge; log names what is missing, nothing about protected missions", not e.ev("CL().bridgeOn()")
      and e.logs('autoexec.cfg has no "server" in net.allow_dostring_in') and not e.logs("protected mission?"))
check("on-screen note: what autoexec.cfg needs and the .bat", shown(e) == 1)
e.run("if CL().slotChange then CL().slotChange() end"); e.frames(8)
check("still once in this mission", shown(e) == 1)

print("== 4b. v1.36: the Gazelle (sandbox-first) in Auto, single player: the bridge")
for typ, mode in [("SA342L", None), ("SA342M", "auto"), ("SA342M", "sandbox")]:
    e = make_env(["SA342"], typ, "102", mode)
    e.mission.execute(REC)
    e.frames(8)
    tag = f"Gazelle {typ}, Crew runs in {mode or 'default (Auto)'}"
    check(f"{tag}: bridge up, agent in the mission state", e.ev("CL().bridgeOn()") and e.logs("mission bridge: up (DCSCrew bridge 1")
          and e.mission.eval("DCSCREW_BRIDGE ~= nil and DCSCREW_BRIDGE.handler ~= nil"))
    check(f"{tag}: load line says sandbox-first and bridge up (not 'protected mission')",
          e.logs("loading Copilot into this client's world (Common\\Client, sandbox-first, mission bridge up)")
          and not e.logs("protected mission"))
    check(f"{tag}: startup line 'sandbox-first: mission bridge up (sandbox-first, ...)'; no marks / DF beacons in the not-here list",
          [x for x in e.logs("sandbox-first: mission bridge up (sandbox-first") if "F10 map marks" not in x and "DF beacons" not in x])
    check(f"{tag}: no crew script in the mission state", not e.scripts_sent() and e.mission.eval("SA342CREW_DF") is None)
    if typ != "SA342L": continue
    check("Gazelle: DF settings bridge = true, no client / sandbox flags, no truck",
          e.ev("W().env.SA342CREW_DF.bridge") is True and e.ev("W().env.SA342CREW_DF.client") is None
          and e.ev("W().env.SA342CREW_DF.sandbox") is None and e.ev("W().env.SA342CREW_DF.truck") is False)
    e.run(PRESS_LUA)
    e.mission.execute("fire({ id = 25, idx = 4242, text = 'TGT', pos = { x = 30000, y = 0, z = 5000 }, coalition = 2, groupID = -1 })")
    e.frames(1)
    check("Gazelle: F10 mark TGT through the bridge ('Copilot: TGT marker set')", any("Copilot: TGT marker set" in x for x in msgs(e)))
    names = (e.ev("MENU_NAMES('DCT Marker')") or "").split("|")
    check(f"Gazelle: DCT Marker lists TGT ({names})", "TGT" in names and "No F10 marks" not in names)
    e.mission.execute("fire({ id = 25, idx = 4244, text = 'LZ ALPHA', pos = { x = 30500, y = 0, z = 5200 }, coalition = 2, groupID = -1 })")
    e.frames(1)
    names = (e.ev("MENU_NAMES('DCT Marker')") or "").split("|")
    check(f"Gazelle: an LZ mark is listed too ({names})", any("LZ" in n for n in names))
    n0 = len(mcalls(e, "radioTransmission"))
    e.mission.execute("fire({ id = 25, idx = 4243, text = 'DF350', pos = { x = 31000, y = 0, z = 5000 }, coalition = 2, groupID = -1 })")
    e.frames(2)
    rt = mcalls(e, "radioTransmission")[n0:]
    check("Gazelle: DF350 mark -> radioTransmission on 350 kHz in the mission state, 'DF beacon set on 350 kHz (no vehicle)'",
          len(rt) == 1 and rt[0].a[5] == 350000 and e.logs("DF beacon set on 350 kHz (no vehicle)"))
    ok, got = answer(e, "Radio>ADF to DF Mark"); e.frames(2)
    check(f"Gazelle: Radio > ADF to DF Mark answers, not 'not available' ({got[:90]!r})", ok and "not available" not in got)
    ok, got = answer(e, "Nearest>Airfields>Kutaisi"); e.frames(1)
    n0 = len(mcalls(e, "signalFlare"))
    ok, got = answer(e, "Nearest>Signal Flares"); e.frames(6)
    check("Gazelle: Signal Flares -> signalFlare in the mission state", ok and len(mcalls(e, "signalFlare")) > n0 and "not available" not in got)
    n0 = len(mcalls(e, "radioTransmission"))
    ok, got = answer(e, "Nearest>Divert Beacon"); e.frames(2)
    check("Gazelle: Divert Beacon -> radioTransmission in the mission state", ok and len(mcalls(e, "radioTransmission")) > n0
          and e.logs("Copilot: DF beacon on at Kutaisi"))
    me = e.ev("W().env.world.getPlayer():getName()")
    fx, fy, fz = e.ev("FL.x"), e.ev("FL.y") or 0, e.ev("FL.z")
    e.mission.execute(f"""
      function BU(n, c, p) return {{ getName = function() return n end, getCoalition = function() return c end,
                                     getPoint = function() return p end }} end
      ME = BU({me!r}, 2, {{ x = {fx}, y = {fy}, z = {fz} }})
      ENEMY = BU('ZSU-1', 1, {{ x = {fx} + 1500, y = {fy}, z = {fz} }})""")
    e.mission.execute("fire({ id = 2, initiator = ENEMY, target = ME })"); e.frames(1)
    check("Gazelle: a hit on us -> \"Copilot: We're hit\"", any("Copilot: We're hit" in x for x in msgs(e)))
    e.mission.execute("fire({ id = 23, initiator = ENEMY })"); e.frames(1)
    check("Gazelle: enemy shooting start 1.5 km away -> \"Taking fire\"", e.logs("Copilot: Taking fire"))
    check("Gazelle: no 'not available' answers", not [x for x in msgs(e) if "not available" in x])
    check("Gazelle: no errors", not errors(e))
    if errors(e): print("    ", errors(e)[:4])
e = make_env(["SA342"], "SA342L", "102", None)
e.run("DCS.isMultiplayer = function() return true end; DCS.isServer = function() return false end")
e.run("HANDLER.onMissionLoadEnd()"); e.frames(10)
check("Gazelle on an MP client: no bridge, no agent, logged why", not e.ev("CL().bridgeOn()")
      and e.mission.eval("DCSCREW_BRIDGE") is None and e.logs("mission bridge: not started - multiplayer client"))
e.run(PRESS_LUA)
ok, got = answer(e, "Nearest>Signal Flares")
check(f"Gazelle MP client: Signal Flares 'not available on a multiplayer client' ({got[:80]!r})", ok and "not available on a multiplayer client" in got)
e = make_env(["SA342"], "SA342L", "102", None, protected=True)
e.mission.execute(REC)
e.frames(8)
check("v1.40: Gazelle in a protected mission: bridge up", e.ev("CL().bridgeOn()") and e.mission.eval("DCSCREW_BRIDGE") is not None)
check("Gazelle protected: startup line 'sandbox-first: mission bridge up'", e.logs("sandbox-first: mission bridge up"))
e.run(PRESS_LUA)
ok, got = answer(e, "Nearest>Airfields>Kutaisi"); e.frames(1)
ok, got = answer(e, "Nearest>Signal Flares"); e.frames(6)
check("Gazelle protected: Signal Flares through the bridge", mcalls(e, "signalFlare"))
check("Gazelle protected: no errors", not errors(e))

print("== 5. Mission end; an older agent's name-only hit event")
e = make_env(["UH-1H"], "UH-1H", "102", "sandbox")
e.frames(8)
me = e.ev("W().env.world.getPlayer():getName()")
e.run(f"CL().world.deliver({{ {{ id = 2, initiator = 'SAM-1', target = {me!r} }} }})"); e.frames(1)
check("a name-only hit event on the own unit through W.deliver still gives \"We're hit\"",
      any("Copilot: We're hit" in x for x in msgs(e)))
e.run("HANDLER.onSimulationStop()"); e.frames(1)
check("mission end: bridge down, agent handler removed", e.logs("mission bridge: down") and not e.ev("CL().bridgeOn()")
      and e.mission.eval("DCSCREW_BRIDGE.handler") is None)
e.run("HANDLER.onMissionLoadEnd()"); e.frames(8)
check("next mission (Sandbox): the bridge again", e.ev("CL().bridgeOn()") and len(e.logs("mission bridge: up")) == 2)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:4])

done()
