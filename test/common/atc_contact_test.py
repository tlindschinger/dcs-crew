# DCSCrew v1.21 offline test: the ATC contact tracker (Common\ATC\ATCContact.lua).
# Part A drives the module directly with Toni's exact probe lines (dcs.log, 1 Dec 2026,
# DCSCrew_ATCProbe v0.01) and a stand-in "server" state. Part B runs the real
# DCS-side server snippets (name resolution, nearest carrier) against stand-in
# Airbase / world tables. Part C goes through the hook: dispatcher -> core
# handler.onRadioMessage -> flags 6741-6744 and DCSCREW_ATC in the mission env. Part D / D2 / C2
# (v1.1): fields named by the map's Radio.lua callsign (MELODRAMA = GermanyCW Damgarten).
# Stand-ins only, not DCS.
import os, lupa.lua51 as L
from env import make_root, Env, check, done, TOP

SRC = open(os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "ATC", "ATCContact.lua"), encoding="utf-8").read()

# Toni's probe lines, verbatim
CARRIER_CALL = "Player: Marshal, 011, Marking mom's 144 for 23, angels 2, state 5.3"
CARRIER_REPLY = ("011, mother's weather is visibility ten plus miles, scattered clouds at 8000, altimeter is 29.93, "
                 "CASE I recovery, expected BRC 353, report see me at 10.")
ABORT = "PLAYER: 011, abort inbound, resuming mission"
K_CALL = "PLAYER: Kobuleti, Springfield 1, inbound"
K_REPLY = "ATC (Kobuleti): Springfield 1, Kobuleti, fly heading 347 for 15, QFE 29.86, runway 07, to pattern altitude"
NONAME_CALL = "PLAYER: , 010, inbound"
NOT_AUTH = "You are not authorized to land"
E_CALL = "PLAYER: Kobuleti, Enfield 1, inbound"
E_REPLY = "ATC (Kobuleti): Enfield 1, Kobuleti, fly heading 069 for 8, QFE 29.86, runway 07, to pattern altitude"
E_VISUAL = "ATC (Kobuleti): Enfield 1, cleared for visual, contact tower"
E_REQLAND = "PLAYER: Kobuleti, Enfield 1, request landing"
E_CLEARED = "ATC (Kobuleti): Enfield 1, Kobuleti, cleared to land, runway 07"
E_TAXI = "ATC (Kobuleti): Enfield 1, taxi to parking area"


def module():
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(r'''
T = 0; LOG = {}; SERVER = {}; MISSION = {}; ME = 1; KEY = "A-10A|1"; UNITNAME = "Enfield 1"
POLL = function() return "none|" .. (FLAGS["6741"] or 0) .. "|" .. (FLAGS["6743"] or 0) end   -- answer to the 2 s poll
RESOLVE = { Kobuleti = "21|Kobuleti" }             -- field -> "id|name" answer
CARRIER = "55|CVN-74 John C. Stennis"
FLAGS = {}
function server(code)
  SERVER[#SERVER+1] = code
  for k, v in code:gmatch("setUserFlag%('(%d+)', (%-?%d+)%)") do FLAGS[k] = tonumber(v) end
  if code:find("inAir", 1, true) then return POLL() end
  if code:find("Category.SHIP", 1, true) then return CARRIER end
  local wid = code:match("local want = (%d+)\n")            -- v1.1: callsign's airfield id -> name
  if wid then if BYID == false then return nil end return (BYID or {})[tonumber(wid)] or "-1|" end
  local want = code:match("local want = \"(.-)\"\n")
  if want then return RESOLVE[want] or "-1|" end
  return "ok"
end
''')
    make = lua.execute(SRC)
    g = lua.globals()
    A = make(lua.table_from({
        "log": lua.eval("function(m) LOG[#LOG+1] = m end"),
        "now": lua.eval("function() return T end"),
        "inServer": lua.eval("function(c) return server(c) end"),
        "toMission": lua.eval("function(c) MISSION[#MISSION+1] = c; return true end"),
        "playerKey": lua.eval("function() return KEY end"),
        "playerUnitName": lua.eval("function() return UNITNAME end"),
        "myPlayerId": lua.eval("function() return ME end"),
        "radioCallsigns": lua.eval("function() return CALLSIGNS end"),
        "divertTarget": lua.eval("function() return DIVERT end"),
    }))
    return lua, g, A


def say(A, g, line, dt=5):
    g.T = g.T + dt
    A.message(line)


def c(A):
    x = A.contact()
    return dict(x) if x else None


def logs(g, s): return [l for l in g.LOG.values() if s in l]


print("== A1. Parsing the probe lines")
lua, g, A = module()
p = A.parse(K_CALL)
check("player call: addressee Kobuleti, callsign Springfield 1, request inbound",
      p.kind == "call" and p.addressee == "Kobuleti" and p.callsign == "Springfield 1" and p.request == "inbound")
p = A.parse(K_REPLY)
check("ATC reply: field Kobuleti, body starts with the callsign", p.kind == "reply" and p.field == "Kobuleti"
      and p.body.startswith("Springfield 1, Kobuleti, fly heading 347"))
p = A.parse(CARRIER_CALL)
check("carrier call: Marshal / 011 / request with commas kept",
      p.kind == "call" and p.addressee == "Marshal" and p.callsign == "011" and p.request.startswith("Marking mom's 144 for 23, angels 2"))
check("carrier reply: plain line", A.parse(CARRIER_REPLY).kind == "plain")
p = A.parse(NONAME_CALL)
check("call without a field name: addressee empty, callsign 010", p.kind == "call" and p.addressee == "" and p.callsign == "010")
check("'You are not authorized to land': plain", A.parse(NOT_AUTH).kind == "plain")
check("norm: lowercase, punctuation out, UTF-8 kept", A.norm("Batumi-Int'l ") == "batumiintl" and A.norm("Кобулети") == "Кобулети")

print("== A2. Carrier: Marshal call + reply = contact; abort inbound clears (probe t=139..166)")
check("no contact at start; text says contact ATC", c(A) is None and A.text() == "Contact ATC to enable vectors")
say(A, g, CARRIER_CALL); check("call alone: no contact", c(A) is None)
say(A, g, CARRIER_REPLY, 11)
x = c(A)
check("v1.54 carrier contact, no ship yet (never the nearest - Toni): id -1, no name", x and x["kind"] == "carrier" and x["id"] == -1 and x["field"] == "" and x["callsign"] == "011")
check("  logged 'not yet chosen'", logs(g, "ATC contact: carrier, not yet chosen"))
check("  bindShip: an airfield is not taken", A.bindShip(lua.table_from({"abId": 21, "name": "Kobuleti", "kind": "airfield"})) is False and c(A)["id"] == -1)
check("  bindShip: the carrier picked for Divert / vectors becomes the contact", A.bindShip(lua.table_from({"abId": 55, "name": "CVN-74 John C. Stennis", "kind": "carrier"})) is True
      and c(A)["id"] == 55 and c(A)["field"] == "CVN-74 John C. Stennis")
check("  then another ship is not taken", A.bindShip(lua.table_from({"abId": 56, "name": "LHA-1 Tarawa", "kind": "ship"})) is False and c(A)["id"] == 55)
check("flags: 6741 = 55, 6742 = 2, 6743 = 2, 6744 = time", g.FLAGS["6741"] == 55 and g.FLAGS["6742"] == 2 and g.FLAGS["6743"] == 2 and g.FLAGS["6744"] == int(g.T))
check("DCSCREW_ATC sent to the mission env", "DCSCREW_ATC = { seq = 2, id = 55, kind = \"carrier\"" in list(g.MISSION.values())[-1])
check("A.text() nil with a contact", A.text() is None)
say(A, g, ABORT, 16)
check("abort inbound clears", c(A) is None and logs(g, "cleared (abort inbound)"))
check("flags cleared, seq 3; global { seq = 3 }", g.FLAGS["6741"] == 0 and g.FLAGS["6742"] == 0 and g.FLAGS["6743"] == 3
      and list(g.MISSION.values())[-1] == "DCSCREW_ATC = { seq = 3 }")

print("== A3. Airfield: Kobuleti inbound + heading/QFE reply (probe t=190..195)")
say(A, g, K_CALL, 24); check("call alone: no contact", c(A) is None)
say(A, g, K_REPLY, 5)
x = c(A)
check("airfield contact Kobuleti id 21, callsign Springfield 1", x and x["kind"] == "airfield" and x["id"] == 21
      and x["field"] == "Kobuleti" and x["callsign"] == "Springfield 1")
check("flags: 6741 = 21, 6742 = 1", g.FLAGS["6741"] == 21 and g.FLAGS["6742"] == 1)

print("== A4. Inbound without a field name clears; 'not authorized' gives none (probe t=407..411)")
say(A, g, NONAME_CALL, 200)
check("inbound elsewhere (no name) clears", c(A) is None and logs(g, "cleared (inbound to an unnamed field)"))
say(A, g, NOT_AUTH, 4)
check("not authorized: still no contact, logged", c(A) is None and logs(g, "You are not authorized to land - no contact"))

print("== A5. Enfield 1: contact kept through visual / landing clearance, cleared at taxi (probe t=418..645)")
say(A, g, E_CALL, 7); say(A, g, E_REPLY, 5)
check("Enfield 1 contact Kobuleti", c(A) and c(A)["callsign"] == "Enfield 1" and c(A)["id"] == 21)
seq0 = c(A)["seq"]
for line, dt in [(E_VISUAL, 129), (E_REQLAND, 5), (E_CLEARED, 5)]:
    say(A, g, line, dt)
check("cleared for visual / request landing / cleared to land: same contact", c(A) and c(A)["seq"] == seq0)
say(A, g, E_TAXI, 83)
check("taxi to parking clears (landed)", c(A) is None and logs(g, "cleared (landed (taxi to parking))"))

print("== A6. No time limit; AI traffic ignored; inbound elsewhere clears")
say(A, g, E_CALL, 10); say(A, g, E_REPLY, 5)
g.T = g.T + 7200; A.frame(True)
check("contact still there after 2 h", c(A) is not None)
say(A, g, "ATC (Kobuleti): Enfield 1-2, Kobuleti, fly heading 100 for 10, QFE 29.86, runway 07, to pattern altitude")
say(A, g, "ATC (Batumi): Uzi 1, Batumi, fly heading 200 for 20, QFE 29.90, runway 13, to pattern altitude")
check("replies to Enfield 1-2 / Uzi 1 change nothing", c(A)["id"] == 21 and c(A)["seq"] == seq0 + 2)
g.RESOLVE.Batumi = "22|Batumi"
say(A, g, "PLAYER: Batumi, Enfield 1, inbound")
check("inbound to Batumi clears the Kobuleti contact", c(A) is None and logs(g, "cleared (inbound to Batumi)"))
say(A, g, "ATC (Batumi): Enfield 1, Batumi, fly heading 200 for 20, QFE 29.90, runway 13, to pattern altitude")
check("Batumi reply: contact Batumi id 22", c(A) and c(A)["id"] == 22)
say(A, g, "PLAYER: Batumi, Enfield 1, request landing")
check("request landing at the same field: kept", c(A) and c(A)["id"] == 22)
say(A, g, "Player: Marshal, Enfield 1, Marking mom's 144 for 23, angels 2, state 5.3")
check("a Marshal call clears the airfield contact", c(A) is None)
say(A, g, "Enfield 1, mother's weather is visibility ten plus miles, CASE I recovery, expected BRC 353, report see me at 10.")
check("Marshal reply: carrier contact", c(A) and c(A)["kind"] == "carrier")
say(A, g, "PLAYER: Kobuleti, Enfield 1, inbound")
check("inbound to an airfield clears the carrier contact", c(A) is None)

print("== A7. Other languages: field-name match plus numbers")
g.RESOLVE["Кобулети"] = None
say(A, g, "ИГРОК: Кобулети, Енфилд 1, на подход")
say(A, g, "УВД (Кобулети): Енфилд 1, Кобулети, курс 347, удаление 15, давление 758, полоса 07")
x = c(A)
check("Russian-style reply to our call: contact, name unresolved (id -1)", x and x["kind"] == "airfield" and x["id"] == -1 and x["field"] == "Кобулети")
check("flag 6741 = -1 for an unresolved name", g.FLAGS["6741"] == -1)
say(A, g, "УВД (Кобулети): Енфилд 1, посадку разрешаю, полоса 07")
check("a later reply without heading / pressure: contact kept", c(A) is not None)
A.clear("test")
say(A, g, "УВД (Сенаки): Енфилд 1, Сенаки, курс 100, 20, давление 760")
check("non-English reply from a field we did not call: no contact", c(A) is None)
say(A, g, "ИГРОК: Кобулети, Енфилд 1, на подход")
say(A, g, "УВД (Кобулети): Енфилд 1, Кобулети, курс 347, удаление 15, давление 758", 125)
check("non-English reply more than 120 s after the call: no contact", c(A) is None)

print("== A8. Landing poll, crew-script clear, landing event, aircraft change")
say(A, g, E_CALL); say(A, g, E_REPLY)
g.POLL = lua.eval("function() return 'ground|21|' .. FLAGS['6743'] end")
for _ in range(30): g.T = g.T + 0.5; A.frame(True)
check("on the ground from the start (never airborne): kept", c(A) is not None)
g.POLL = lua.eval("function() return 'air|21|' .. FLAGS['6743'] end")
for _ in range(10): g.T = g.T + 0.5; A.frame(True)
g.POLL = lua.eval("function() return 'ground|21|' .. FLAGS['6743'] end")
for _ in range(4): g.T = g.T + 0.5; A.frame(True)
check("just touched down (< 3 s): kept", c(A) is not None)
for _ in range(10): g.T = g.T + 0.5; A.frame(True)
check("in the air, then 3 s on the ground: cleared (landed)", c(A) is None and logs(g, "cleared (landed)"))
say(A, g, E_CALL); say(A, g, E_REPLY)
s = int(g.FLAGS["6743"])
g.POLL = lua.eval("function() return 'air|0|%d' end" % (s + 1))
for _ in range(6): g.T = g.T + 0.5; A.frame(True)
check("crew script cleared (6741 = 0, seq + 1): hook drops it", c(A) is None and logs(g, "cleared by the crew script"))
g.POLL = lua.eval("function() return 'air|21|' .. FLAGS['6743'] end")
say(A, g, E_CALL); say(A, g, E_REPLY)
A.gameEvent("landing", 7, 1, "Kobuleti")
check("landing event of another player: kept", c(A) is not None)
A.gameEvent("landing", 1, 1, "Kobuleti")
check("own landing event: cleared", c(A) is None)
say(A, g, E_CALL); say(A, g, E_REPLY)
g.KEY = "UH-1H|2"; g.T = g.T + 1; A.frame(True)
check("aircraft / unit change: cleared", c(A) is None and logs(g, "aircraft / unit change"))
say(A, g, E_CALL); say(A, g, E_REPLY)
n0, s0 = len(g.MISSION), len(g.SERVER)
for _ in range(25): g.T = g.T + 0.5; A.frame(True)
print("    re-sent:", len(g.MISSION) - n0)
check("global re-sent every 10 s (1-2 times in 12.5 s), flags not re-written", 1 <= len(g.MISSION) - n0 <= 2
      and all("DCSCREW_ATC = { seq" in m for m in list(g.MISSION.values())[n0:])
      and not any("setUserFlag" in x for x in list(g.SERVER.values())[s0:]))
A.reset("mission stop")
check("reset clears", c(A) is None)
say(A, g, E_REPLY)
check("after reset: reply without a call still makes a contact (English heading/QFE)", c(A) is not None)

print("== B. DCS-side snippets run against stand-in Airbase / world")
srv = L.LuaRuntime(unpack_returned_tuples=True)
srv.execute(r'''
local function ab(id, name, cat, x, z, cs)
  return { getID = function() return id end, getName = function() return name end,
           getCallsign = function() return cs end, getDesc = function() return { category = cat } end,
           getPoint = function() return { x = x, y = 0, z = z } end }
end
BASES = { ab(21, "Kobuleti", 0, 0, 0, "Kobuleti"), ab(22, "Batumi", 0, 1000, 0),
          ab(23, "Senaki-Kolkhi", 0, 5000, 0), ab(24, "Kutaisi", 0, 9000, 0, "Kopitnari"),
          ab(55, "CVN-74 John C. Stennis", 2, 50000, 0), ab(56, "LHA-1 Tarawa", 2, 20000, 0),
          ab(31, "FARP London", 1, 300, 300) }
Airbase = { Category = { AIRDROME = 0, HELIPAD = 1, SHIP = 2 },
  getByName = function(n) for _, a in ipairs(BASES) do if a:getName() == n then return a end end end }
world = { getAirbases = function() return BASES end,
  getPlayer = function() return { getPoint = function() return { x = 19000, y = 0, z = 0 } end, inAir = function() return true end } end }
Unit = { getByName = function() return nil end }
FL = {}
trigger = { misc = { getUserFlag = function(f) return FL[f] end }, action = { setUserFlag = function(f, v) FL[f] = v end } }
''')
run = srv.eval("function(code) local f = assert(loadstring(code)); return f() end")
lua2, g2, A2 = module()
g2.server = lambda code: run(code)
for heard, want in [("Kobuleti", "21|Kobuleti"), ("kobuleti", "21|Kobuleti"), ("Senaki", "23|Senaki-Kolkhi"),
                    ("Kopitnari", "24|Kutaisi"), ("Senaki Kolkhi", "23|Senaki-Kolkhi"), ("Kxx", None)]:
    g2.UNITNAME = ""
    say(A2, g2, f"PLAYER: {heard}, Enfield 1, inbound"); say(A2, g2, f"ATC ({heard}): Enfield 1, {heard}, fly heading 347 for 15, QFE 29.86")
    x = c(A2)
    got = f"{x['id']}|{x['field']}" if x and x["id"] > 0 else None
    check(f"resolve '{heard}' -> {want}", got == want)
    A2.clear("test")
say(A2, g2, CARRIER_CALL); say(A2, g2, CARRIER_REPLY)
x = c(A2)
check("v1.54 carrier: not by distance (Tarawa at 1 km not taken): no ship yet", x and x["id"] == -1)
check("flags written in the server state: 6741 = -1, 6742 = 2", srv.eval("FL['6741']") == -1 and srv.eval("FL['6742']") == 2)
srv.execute("world.getPlayer = function() return { getPoint = function() return { x = 0, y = 0, z = 0 } end, inAir = function() return false end } end; BASES[5] = BASES[1]; BASES[6] = BASES[2]")
A2.clear("test"); say(A2, g2, CARRIER_CALL); say(A2, g2, CARRIER_REPLY)
x = c(A2)
check("carrier with no ship in the world: id -1, no name", x and x["id"] == -1 and x["field"] == "")
for _ in range(6): g2.T = g2.T + 0.5; A2.frame(True)
check("poll snippet runs in the server state (on the ground, never airborne): kept, no error",
      c(A2) is not None and not logs(g2, "poll error"))
srv.execute("AIR = true; world.getPlayer = function() return { getPoint = function() return { x = 0, y = 0, z = 0 } end, inAir = function() return AIR end } end")
for _ in range(6): g2.T = g2.T + 0.5; A2.frame(True)
srv.execute("AIR = false")
for _ in range(12): g2.T = g2.T + 0.5; A2.frame(True)
check("poll snippet: airborne then on the ground 3 s -> cleared (landed)", c(A2) is None and logs(g2, "cleared (landed)"))

print("== C. Through the hook: dispatcher -> core -> flags / mission global")
e = Env(make_root(sounds={}))
e.mission.execute(r'''
Airbase = { Category = { SHIP = 2 }, getByName = function(n) if n == "Kobuleti" then return
  { getID = function() return 21 end, getName = function() return "Kobuleti" end } end end }
world = world or {}; world.getAirbases = function() return {} end
world.getPlayer = function() return { getPoint = function() return { x = 0, y = 0, z = 0 } end, inAir = function() return true end } end
''')
e.run("net.get_my_player_id = function() return 1 end")
e.frames(1)
e.run(f"HANDLER.onRadioMessage({K_CALL!r}, 4.9, true, 4.9); HANDLER.onRadioMessage({K_REPLY!r}, 16.77, true, 16.77)")
check("before the mission: radio messages ignored", not e.logs("ATC contact:"))
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'A-10A'"); e.frames(2)
e.run(f"HANDLER.onRadioMessage({K_CALL!r}, 4.9, true, 4.9)"); e.frames(1)
e.run(f"HANDLER.onRadioMessage({K_REPLY!r}, 16.77, true, 16.77)"); e.frames(1)
check("hook log: ATC contact airfield Kobuleti (id 21)", e.logs("ATC contact: airfield Kobuleti (id 21) - vectors enabled"))
fl = lambda f: e.mission.eval(f"trigger.misc.getUserFlag('{f}')")
check("mission flags 6741 = 21, 6742 = 1, 6743 = 1", fl("6741") == 21 and fl("6742") == 1 and fl("6743") == 1)
check("DCSCREW_ATC in the mission env: id 21, kind airfield, name Kobuleti",
      e.mission.eval("DCSCREW_ATC and DCSCREW_ATC.id") == 21 and e.mission.eval("DCSCREW_ATC.kind") == "airfield"
      and e.mission.eval("DCSCREW_ATC.name") == "Kobuleti")
e.run("HANDLER.onGameEvent('landing', 99, 1, 'Kobuleti')"); e.frames(1)
check("onGameEvent forwarded; another player's landing keeps it", fl("6741") == 21)
e.run(f"HANDLER.onRadioMessage({ABORT!r}, 4.21, true, 4.21)"); e.frames(1)
check("abort inbound: flags 0 / 0, seq 2, global { seq = 2 }", fl("6741") == 0 and fl("6742") == 0 and fl("6743") == 2
      and e.mission.eval("DCSCREW_ATC.id") is None and e.mission.eval("DCSCREW_ATC.seq") == 2)
e.run(f"HANDLER.onRadioMessage({K_CALL!r}); HANDLER.onRadioMessage({K_REPLY!r})"); e.frames(1)
check("contact again", fl("6741") == 21)
e.run("HANDLER.onSimulationStop()"); e.frames(1)
check("mission stop clears (flags 0)", fl("6741") == 0 and e.logs("ATC contact cleared (mission stop)"))
e.run(f"HANDLER.onRadioMessage({K_CALL!r}); HANDLER.onRadioMessage({K_REPLY!r})"); e.frames(1)
check("after the stop: messages ignored", fl("6741") == 0)
check("no hook callback errors", not e.logs(" error: "))


print("== D. v1.1: DCS ATC names the field by the map's Radio.lua callsign (Toni's GermanyCW log, 7 Dec)")
# dcs.log 19:16:21: "ATC contact: airfield MELODRAMA (id -1) - vectors enabled", then the Navigator:
# "vectors refused - no ATC contact with Damgarten (flags 6741/6742 = -1/1)". The radio text itself
# wasn't logged; the lines below follow the Kobuleti probe lines with the callsign MELODRAMA (DCS
# also logged the missing waves speech/.../player/callsign/melodrama and .../atc/callsign/melodrama).
import shutil, tempfile
DATA = os.path.join(TOP, "test", "mosquito", "data")
MAPRADIO = open(os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "Radio", "MapRadio.lua"), encoding="utf-8").read()
M_CALL = "PLAYER: MELODRAMA, Enfield 1, inbound"
M_REPLY = "ATC (MELODRAMA): Enfield 1, MELODRAMA, fly heading 112 for 23, QFE 29.92, runway 09, to pattern altitude"

def map_callsigns(lua, theatre, folder):
    """the real MapRadio.lua R.callsigns() in the given Lua state; folder = a map folder with Radio.lua"""
    lua.execute(r"""
    local rawopen = io.open
    io.open = function(p, m) return rawopen((p:gsub("\\", "/")), m) end""")
    mk = lua.execute(MAPRADIO)
    g = lua.globals()
    g.PYMODE = lambda p: "directory" if os.path.isdir(p.replace("\\", "/")) else ("file" if os.path.isfile(p.replace("\\", "/")) else None)
    ctx = lua.eval("function(th, f) return { log = function(s) MRLOG = (MRLOG or '') .. s .. '\\n' end, getTheatre = function() return th end,"
                   " folder = function() return f end, lfs = { attributes = function(p, k) return PYMODE(p) end } } end")(theatre, folder)
    return mk(ctx)

tmp = tempfile.mkdtemp(prefix="rl121_hook_dev_atc_")
for mapdir, src in [("GermanyColdWar", "GermanyColdWar_radio.lua"), ("TheChannel", "TheChannel_radio.lua")]:
    os.makedirs(os.path.join(tmp, mapdir)); shutil.copy(os.path.join(DATA, src), os.path.join(tmp, mapdir, "Radio.lua"))

lua, g, A = module()
R = map_callsigns(lua, "GermanyCW", tmp + "\\GermanyColdWar")
cs = R.callsigns()
check("MapRadio.callsigns(): GermanyCW airfield 10 = MELODRAMA, 9 = SADOVIJ, 83 = Wurzen (real Radio.lua)",
      cs is not None and cs[10] == "MELODRAMA" and cs[9] == "SADOVIJ" and cs[83] == "Wurzen")
check("  cached per map (same table on the next call)", lua.eval("function(r, cs) return rawequal((r.callsigns()), cs) end")(R, cs))
g.CALLSIGNS = cs
g.BYID = lua.table_from({10: "10|Damgarten", 9: "9|Cochstedt"})
check("A.callsignId('MELODRAMA') = 10, 'melodrama' = 10, 'Damgarten' = nil",
      A.callsignId("MELODRAMA") == 10 and A.callsignId("melodrama") == 10 and A.callsignId("Damgarten") is None)
say(A, g, M_CALL); say(A, g, M_REPLY)
x = c(A)
check("Inbound to MELODRAMA + reply: contact id 10, field Damgarten, raw MELODRAMA",
      x and x["id"] == 10 and x["field"] == "Damgarten" and x["raw"] == "MELODRAMA" and x["kind"] == "airfield")
check("  log: 'ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled'",
      logs(g, "ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled"))
check("  flags 6741 = 10, 6742 = 1; global name Damgarten",
      g.FLAGS["6741"] == 10 and g.FLAGS["6742"] == 1 and 'id = 10, kind = "airfield", name = "Damgarten"' in list(g.MISSION.values())[-1])
say(A, g, M_CALL)
check("PLAYER: MELODRAMA, ..., inbound again: the same field, kept", c(A) is not None)
say(A, g, "PLAYER: Damgarten, Enfield 1, inbound")
check("  inbound to 'Damgarten' (the airfield name): the same field, kept", c(A) is not None)
say(A, g, "PLAYER: SADOVIJ, Enfield 1, inbound")
check("  inbound to SADOVIJ (Cochstedt): cleared (inbound elsewhere)", c(A) is None and logs(g, "cleared (inbound to SADOVIJ)"))
say(A, g, M_REPLY.replace("MELODRAMA", "SADOVIJ"))
check("  SADOVIJ's reply (after a MELODRAMA reply-less call): contact 9 Cochstedt",
      c(A) and c(A)["id"] == 9 and c(A)["field"] == "Cochstedt")
say(A, g, M_CALL); say(A, g, M_REPLY)
say(A, g, "ATC (MELODRAMA): Enfield 1, taxi to parking area")
check("'taxi to parking' from MELODRAMA clears the Damgarten contact", c(A) is None and logs(g, "landed (taxi to parking)"))
say(A, g, M_REPLY, dt=500)
check("English reply without a call (no recent call): contact id 10 too", c(A) and c(A)["id"] == 10)
A.clear("t")
g.BYID = False
say(A, g, M_CALL); say(A, g, M_REPLY)
check("no server state (not our server): the map's id 10, the heard name", c(A) and c(A)["id"] == 10 and c(A)["field"] == "MELODRAMA")
A.clear("t"); g.BYID = None
say(A, g, M_CALL); say(A, g, M_REPLY)
check("no airbase with id 10 in the world: name lookup, then id -1 kept as before (logged)",
      c(A) and c(A)["id"] == -1 and logs(g, "but no airbase has that id"))
A.clear("t"); g.CALLSIGNS = None; g.BYID = lua.table_from({10: "10|Damgarten"})
say(A, g, M_CALL); say(A, g, M_REPLY)
check("without the callsign table: the old result (MELODRAMA, id -1) - the fallback", c(A) and c(A)["id"] == -1
      and logs(g, "ATC contact: airfield MELODRAMA (id -1) - vectors enabled"))
A.clear("t")
dup = lua.table_from({1: "Alpha", 2: "ALPHA", 3: "Bravo"})
g.CALLSIGNS = dup
check("a callsign shared by two fields is ambiguous (not used); others still are", A.callsignId("alpha") is None and A.callsignId("Bravo") == 3)

lua, g, A = module()
R = map_callsigns(lua, "TheChannel", tmp + "\\TheChannel")
cs = R.callsigns()
check("TheChannel (Radio.lua lists no frequencies): callsigns still read: 1 = Abelville, 14 = <marker>BigginHill",
      cs is not None and cs[1] == "Abelville" and cs[14] == "\u0132BigginHill" and cs[4] == "Dunkirk")
g.CALLSIGNS = cs; g.BYID = lua.table_from({1: "1|Abbeville Drucat", 14: "14|Biggin Hill"})
check("  'BigginHill' without the marker -> 14, 'Abelville' -> 1, 'Merville' (radioId not airfieldN) -> nil",
      A.callsignId("BigginHill") == 14 and A.callsignId("\u0132BigginHill") == 14 and A.callsignId("Abelville") == 1
      and A.callsignId("Merville") is None)
say(A, g, "PLAYER: Abelville, Enfield 1, inbound")
say(A, g, "ATC (Abelville): Enfield 1, Abelville, fly heading 200 for 12, QFE 29.90, runway 20, to pattern altitude")
check("  Channel: ATC (Abelville) -> Abbeville Drucat id 1", c(A) and c(A)["id"] == 1 and c(A)["field"] == "Abbeville Drucat")
lua, g, A = module()
R = map_callsigns(lua, "Caucasus", tmp + "\\nowhere")
x = R.callsigns()
check("a map without Radio.lua: callsigns nil + why (no error)", isinstance(x, tuple) and x[0] is None and "no Radio.lua" in x[1])

print("== D2. The callsign snippet in a stand-in server state")
srv2 = L.LuaRuntime(unpack_returned_tuples=True)
srv2.execute(r"""
local function ab(id, name) return { getID = function() return id end, getName = function() return name end,
  getCallsign = function() return nil end, getDesc = function() return { category = 0 } end } end
BASES = { ab(9, "Cochstedt"), ab(10, "Damgarten"), ab(83, "Dessau") }
Airbase = { Category = { SHIP = 2 }, getByName = function(n) for _, a in ipairs(BASES) do if a:getName() == n then return a end end end }
world = { getAirbases = function() return BASES end }
FL = {}; trigger = { misc = { getUserFlag = function(f) return FL[f] end }, action = { setUserFlag = function(f, v) FL[f] = v end } }""")
run2 = srv2.eval("function(code) local f = assert(loadstring(code)); return f() end")
lua, g, A = module()
g.server = lambda code: run2(code)
R = map_callsigns(lua, "GermanyCW", tmp + "\\GermanyColdWar")
g.CALLSIGNS = R.callsigns()
say(A, g, M_CALL); say(A, g, M_REPLY)
check("real snippet: MELODRAMA -> 10 Damgarten; flag 6741 = 10 in the server state",
      c(A) and c(A)["id"] == 10 and c(A)["field"] == "Damgarten" and srv2.eval("FL['6741']") == 10)
A.clear("t")
say(A, g, "PLAYER: Wurzen, Enfield 1, inbound"); say(A, g, "ATC (Wurzen): Enfield 1, Wurzen, fly heading 300 for 9, QFE 29.95")
check("real snippet: Wurzen (Dessau's callsign) -> 83 Dessau", c(A) and c(A)["id"] == 83 and c(A)["field"] == "Dessau")

print("== C2. Through the hook on GermanyCW: the core reads the map's Radio.lua (MapRadio) for the callsigns")
e = Env(make_root(sounds={}))
inst = tempfile.mkdtemp(prefix="rl121_hook_dev_inst_")
os.makedirs(inst + "/Mods/terrains/GermanyColdWar")
shutil.copy(os.path.join(DATA, "GermanyColdWar_radio.lua"), inst + "/Mods/terrains/GermanyColdWar/Radio.lua")
e.mission.execute(r"""
local function ab(id, name) return { getID = function() return id end, getName = function() return name end,
  getCallsign = function() return nil end, getDesc = function() return { category = 0 } end } end
Airbase = { Category = { SHIP = 2 }, getByName = function(n) return nil end }
world = world or {}; world.getAirbases = function() return { ab(9, "Cochstedt"), ab(10, "Damgarten") } end
world.getPlayer = function() return { getPoint = function() return { x = 0, y = 0, z = 0 } end, inAir = function() return true end } end
""")
e.run("net.get_my_player_id = function() return 1 end")
e.run(f"require('lfs').currentdir = function() return {inst!r} end")
e.run("DCS.getCurrentMission = function() return { mission = { theatre = 'GermanyCW', date = { Year = 1944, Month = 6 } } } end")
e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'A-10A'"); e.frames(2)
e.run(f"HANDLER.onRadioMessage({M_CALL!r}, 4.9, true, 4.9)"); e.frames(1)
e.run(f"HANDLER.onRadioMessage({M_REPLY!r}, 16.77, true, 16.77)"); e.frames(1)
check("hook log: 'ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled'",
      e.logs("ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled"))
fl = lambda f: e.mission.eval(f"trigger.misc.getUserFlag('{f}')")
check("mission flags 6741 = 10, 6742 = 1; DCSCREW_ATC.name = Damgarten",
      fl("6741") == 10 and fl("6742") == 1 and e.mission.eval("DCSCREW_ATC.name") == "Damgarten")
e.run("HANDLER.onRadioMessage('PLAYER: MELODRAMA, Enfield 1, inbound')"); e.frames(1)
check("  the player's next MELODRAMA inbound keeps it", fl("6741") == 10)
e.run("HANDLER.onRadioMessage('PLAYER: SADOVIJ, Enfield 1, inbound')"); e.frames(1)
check("  an inbound to SADOVIJ clears it", fl("6741") == 0)
check("no hook callback errors", not e.logs(" error: "))
shutil.rmtree(tmp, ignore_errors=True); shutil.rmtree(inst, ignore_errors=True)

print("== v1.54. Every radio line logged; a call-shaped reply from the field we called (Toni, Naval-1-1)")
lua, g, A = module()
g.RESOLVE["Naval-1-1"] = "77|Naval-1-1"
say(A, g, "PLAYER: Naval-1-1, Rotary 6, inbound")
check("  the call is logged as 'radio: ...'", logs(g, "radio: PLAYER: Naval-1-1, Rotary 6, inbound"))
say(A, g, "Naval-1-1: Rotary 6, Naval-1-1, fly heading 213 for 12, QFE 29.92, to pattern altitude")
cc = c(A)
check("  a reply written like a call, from the field we called, to our callsign -> contact", cc is not None and cc["field"] == "Naval-1-1" and cc["id"] == 77)
lua, g, A = module()
say(A, g, "PLAYER: Naval-1-1, Rotary 6, inbound")
say(A, g, "ATC (Naval-1-1): Rotary 6, wait")
check("  a reply not taken as a contact is logged", logs(g, "ATC: reply from Naval-1-1 not taken as a contact") and c(A) is None)

print("== v1.54. A ship with a helideck (Toni's log, 27 Dec): the call names no station, the reply has no prefix")
lua, g, A = module()
g.CARRIER = "88|Naval-1-1"
say(A, g, "PLAYER: Batumi, Chevy 1, request taxi to runway")
say(A, g, "ATC (Batumi): Chevy 1, Batumi, cleared to taxi to runway 31")
check("  taxi clearance: no contact", c(A) is None)
say(A, g, "PLAYER: , 016, inbound", dt=70)
say(A, g, "016, fly heading 286 for 2, QFE 29.93, runway 04, to pattern altitude", dt=2)
cc = c(A)
check("  'PLAYER: , 016, inbound' + '016, fly heading 286 ... QFE 29.93' -> ship contact; no divert chosen: no ship yet (not the nearest)",
      cc is not None and cc["kind"] == "ship" and cc["id"] == -1 and cc["request"] == "inbound")
check("  flag 6742 = 2 (carrier or ship)", g.FLAGS["6742"] == 2)
A.bindShip(lua.table_from({"abId": 91, "name": "Naval-1-1", "kind": "ship"}))
check("  Refold/Divert to Naval-1-1 after the call -> the contact (logged 'picked after the call')",
      c(A)["id"] == 91 and c(A)["field"] == "Naval-1-1" and logs(g, "ATC contact: ship Naval-1-1 (id 91, picked after the call)"))
lua, g, A = module()
say(A, g, "016, fly heading 286 for 2, QFE 29.93, runway 04, to pattern altitude")
check("  the same reply without our call first: no contact", c(A) is None)
lua, g, A = module()
g.CARRIER = "88|Naval-1-1"
lua.execute('DIVERT = { abId = 91, name = "Naval-2-1", kind = "ship" }')
say(A, g, "PLAYER: , 016, inbound")
say(A, g, "016, fly heading 120 for 4, QFE 29.92, runway 22, to pattern altitude", dt=2)
cc = c(A)
check("  Toni (27 Dec): the ship chosen for Divert (Naval-2-1, id 91), not the nearest", cc is not None and cc["id"] == 91 and cc["field"] == "Naval-2-1")
lua, g, A = module()
g.CARRIER = "88|Naval-1-1"
lua.execute('DIVERT = { abId = 21, name = "Kobuleti", kind = "airfield" }')
say(A, g, "PLAYER: , 016, inbound")
say(A, g, "016, fly heading 120 for 4, QFE 29.92, runway 22, to pattern altitude", dt=2)
check("  divert to an airfield: not taken for the ship - no ship yet", c(A)["id"] == -1)

done()
