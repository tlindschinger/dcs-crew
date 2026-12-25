# Offline test (DCSCrew 1.22, 7 Dec): Toni's GermanyCW bug, end to end. DCS ATC names Damgarten by its
# Radio.lua callsign MELODRAMA (radioId 'airfield10_0'); ATCContact v1.0 logged "ATC contact: airfield
# MELODRAMA (id -1)" and the Navigator refused "no ATC contact with Damgarten (flags 6741/6742 = -1/1)".
# Here: hook_dev's real ATCContact.lua with the callsigns from the real Common/Radio/MapRadio.lua reading
# the real GermanyColdWar Radio.lua (test/mosquito/data), the mission state with harness.lua + the
# navigator (helpers from atc_contact_test.py / vectors_test.py), the divert airfield Damgarten (id 10).
# The radio lines are reconstructed (the dcs.log has no radio text): the probe lines with MELODRAMA.
# Stand-ins only, not DCS.
import os, shutil, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
_S = open(HERE + "/atc_contact_test.py", encoding="utf-8").read()
exec(_S[:_S.index('print("== 1. Toni')])                 # mission_env, world, say, frames, started, refused, msgs, ...
MAPRADIO = open(HERE + "/../../mod/Mods/Services/DCSCrew/Common/Radio/MapRadio.lua", encoding="utf-8").read()

tmp = tempfile.mkdtemp(prefix="rl121_hook_dev_mcs_")
os.makedirs(tmp + "/GermanyColdWar")
shutil.copy(HERE + "/data/GermanyColdWar_radio.lua", tmp + "/GermanyColdWar/Radio.lua")

def hook_cs(m):
    """as atc_contact_test.hook_for, plus ctx.radioCallsigns from the real MapRadio on GermanyCW"""
    h = L.LuaRuntime(unpack_returned_tuples=True)
    h.execute(r"""LOG = {}
    local rawopen = io.open
    io.open = function(p, m) return rawopen((p:gsub("\\", "/")), m) end""")
    h.globals().PYMODE = lambda p: "directory" if os.path.isdir(p.replace("\\", "/")) else ("file" if os.path.isfile(p.replace("\\", "/")) else None)
    mr = h.execute(MAPRADIO)(h.eval("function(f) return { log = function(s) LOG[#LOG + 1] = s end, getTheatre = function() return 'GermanyCW' end,"
                                    " folder = function() return f end, lfs = { attributes = function(p) return PYMODE(p) end } } end")(tmp + "\\GermanyColdWar"))
    run_server = lambda code: m.eval("(function() " + code + " end)()")
    run_mission = lambda code: m.execute(code)
    ctx = h.eval("function(srv, mis, now, mr) return { log = function(s) LOG[#LOG + 1] = s end, now = now, inServer = srv, toMission = mis,"
                 " playerKey = function() return 'MosquitoFBMkVI:Mossie-1' end, playerUnitName = function() return 'Mossie-1' end,"
                 " myPlayerId = function() return 1 end, radioCallsigns = function() return (mr.callsigns()) end } end")(
                     run_server, run_mission, lambda: m.eval("timer.getTime()"), mr)
    return h.execute(ATC_SRC)(ctx), h

def select_field(m, name):
    call(m, "Navigator", "Nearest", "Airfields", [n for n in items(m, "Navigator", "Nearest", "Airfields") if n.startswith(name)][0])

_airbase_lua = airbase_lua                               # mission_env's airfield: Damgarten, airbase id 10
def airbase_lua(*a, **k): return _airbase_lua(*a, **dict(k, ident=10, name="Damgarten"))

def setup(callsigns=True):
    m = mission_env(atc=None)
    m.execute("Airbase = Airbase or {}; Airbase.Category = Airbase.Category or {AIRDROME = 0, HELIPAD = 1, SHIP = 2}")
    m.execute("AB.getCallsign = function() return 'Damgarten' end")   # ASSUMED-like: whatever getCallsign gives, not MELODRAMA
    world(m, "COCH = {getID=function() return 9 end, getName=function() return 'Cochstedt' end, getDesc=function() return {category=0} end,"
             " getRunways=function() return {} end, getPoint=function() return {x=-60000, y=0, z=0} end}")
    m.execute("local f = world.getAirbases; world.getAirbases = function() local t = f(); t[#t + 1] = COCH; return t end")
    A, h = hook_cs(m) if callsigns else hook_for(m)
    select_field(m, "Damgarten"); m.execute("runUntil(timer.getTime() + 2); MSG = {}"); expose(m)
    return m, A, h

CALL = "PLAYER: MELODRAMA, Mossie 1, inbound"
REPLY = "ATC (MELODRAMA): Mossie 1, MELODRAMA, fly heading 112 for 23, QFE 29.92, runway 25, to pattern altitude"
fl = lambda m, f: m.eval(f"trigger.misc.getUserFlag('{f}')")
hlog = lambda h, s: [l for l in h.eval("LOG").values() if s in l]

print("== 1. Before the fix (no callsign table): Toni's log reproduced")
m, A, h = setup(callsigns=False)
say(A, CALL); say(A, REPLY)
check("hook: 'ATC contact: airfield MELODRAMA (id -1) - vectors enabled'", hlog(h, "ATC contact: airfield MELODRAMA (id -1) - vectors enabled"))
m.execute("MSG = {}"); vec_on(m)
check("  Navigator refuses: 'no ATC contact with Damgarten (flags 6741/6742 = -1/1)'", refused(m)
      and any("no ATC contact with Damgarten (flags 6741/6742 = -1/1)" in l for l in m.eval("LOG").values()))

print("== 2. With the map's callsigns (v1.1): MELODRAMA = Damgarten, id 10")
m, A, h = setup()
m.execute("MSG = {}"); vec_on(m)
check("no contact yet: refused", refused(m))
say(A, CALL); say(A, REPLY)
check("hook: 'ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled'",
      hlog(h, "ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled"))
check("  flags 6741 = 10, 6742 = 1; DCSCREW_ATC.name = Damgarten", fl(m, "6741") == 10 and fl(m, "6742") == 1
      and m.eval("DCSCREW_ATC and DCSCREW_ATC.name") == "Damgarten")
m.execute("MSG = {}"); vec_on(m)
check("  Navigator: vectors to Damgarten start", started(m) and m.eval("CT.VEC.on") == True)
frames(A, m, 20)
check("  20 s later still on", m.eval("CT.VEC.on") == True)
say(A, CALL)
m.execute("MSG = {}"); frames(A, m, 4)
check("PLAYER: MELODRAMA, ..., inbound again: the same field - contact and vectors kept", fl(m, "6741") == 10 and m.eval("CT.VEC.on") == True)
say(A, "PLAYER: SADOVIJ, Mossie 1, inbound")
m.execute("MSG = {}"); frames(A, m, 8)
check("PLAYER: SADOVIJ (Cochstedt), ..., inbound: inbound elsewhere - cleared, vectors discontinued",
      fl(m, "6741") == 0 and m.eval("CT.VEC.on") == False)
say(A, REPLY.replace("MELODRAMA", "SADOVIJ"))
check("  SADOVIJ's reply: contact 9 Cochstedt", fl(m, "6741") == 9 and hlog(h, "airfield Cochstedt (SADOVIJ, id 9)"))
m.execute("MSG = {}"); vec_on(m)
check("  vectors to Damgarten refused (contact is Cochstedt)", refused(m) and any("contact is Cochstedt, not Damgarten" in x for x in msgs(m)))
say(A, CALL); say(A, REPLY)
m.execute("MSG = {}"); vec_on(m)
check("back to MELODRAMA: vectors to Damgarten again", started(m))
vec_off(m, recontact=False); frames(A, m, 3)
check("Stop Vectors clears the Damgarten contact on both sides", A.contact() is None and fl(m, "6741") == 0)

check("no script errors (mission)", not any(("ERR" in l or "SCHEDERR" in l) and "strip map route error" not in l for l in m.eval("LOG").values()))
check("no errors (hook)", not any("error" in l.lower() for l in h.eval("LOG").values()))
shutil.rmtree(tmp, ignore_errors=True)
print("\nALL PASS" if ok_all else "\nSOME FAILED")
