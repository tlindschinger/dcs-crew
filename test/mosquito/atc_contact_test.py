# Offline test (DCSCrew 1.21, item 6): the Mosquito navigator's radar vectors gated by the ATC contact,
# end to end with hook_dev's real Common/ATC/ATCContact.lua fed with Toni's onRadioMessage lines
# (1 Dec probe). Stand-ins only, not DCS: one Lua state for the hook (ATCContact.lua), one for the
# mission (harness.lua + the navigator); ctx.inServer / ctx.toMission run their code in the mission
# state (as net.dostring_in("server") / a_do_script would - ASSUMED the same env as the crew scripts).
import os, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/vectors_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index('print("== 1.')])              # helpers: mission_env, airbase_lua, select_divert, vec_on, ...
_e = SRC.index("def expose(m):"); exec(SRC[_e:SRC.index("expose(m)\n", _e + 20)])
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

ATC_SRC = open(HERE + "/../../mod/Mods/Services/DCSCrew/Common/ATC/ATCContact.lua", encoding="utf-8").read()

def world(m, extra_airbases=""):
    # world.getAirbases / Airbase.getByName for the hook's field resolution, plus a second field and a ship
    m.execute(f"""
    SENAKI = {{getID=function() return 23 end, getName=function() return 'Senaki-Kolkhi' end, getCallsign=function() return 'Senaki' end,
      getDesc=function() return {{category=0}} end, getRunways=function() return {{}} end, getPoint=function() return {{x=-40000, y=10, z=0}} end}}
    SHIP = {{getID=function() return 7 end, getName=function() return 'CVN-71' end, getCallsign=function() return 'Roosevelt' end,
      getDesc=function() return {{category=Airbase.Category.SHIP}} end, getRunways=function() return {{}} end, getPoint=function() return {{x=90000, y=0, z=0}} end}}
    {extra_airbases}
    world.getAirbases = function() return {{AB, SENAKI, SHIP}} end
    Airbase.getByName = function(n) for _, a in ipairs(world.getAirbases()) do if a:getName() == n then return a end end end
    """)

def hook_for(m):
    h = L.LuaRuntime(unpack_returned_tuples=True)
    h.execute("LOG = {}")
    run_server = lambda code: m.eval("(function() " + code + " end)()")
    run_mission = lambda code: m.execute(code)
    ctx = h.eval("function(srv, mis, now) return { log = function(s) LOG[#LOG + 1] = s end, now = now, inServer = srv, toMission = mis,"
                 " playerKey = function() return 'MosquitoFBMkVI:Mossie-1' end, playerUnitName = function() return 'Mossie-1' end,"
                 " myPlayerId = function() return 1 end } end")(run_server, run_mission, lambda: m.eval("timer.getTime()"))
    factory = h.execute(ATC_SRC)
    return factory(ctx), h

def say(A, text): A.message(text)
def frames(A, m, s):                                     # hook frames while the mission runs
    for _ in range(int(s * 2)):
        m.execute("runUntil(timer.getTime() + 0.5)"); A.frame(True)
def started(m): return any(x.startswith("Controller: Vectors for a three mile final") for x in msgs(m))
def refused(m): return any("Contact ATC to enable vectors" in x for x in msgs(m)) and not any(x.startswith("Controller:") for x in msgs(m))

print("== 1. Toni's airfield exchange: inbound call, 'fly heading ... QFE' reply -> vectors to that field")
m = mission_env(atc=None)
m.execute("Airbase = Airbase or {}; Airbase.Category = Airbase.Category or {AIRDROME = 0, HELIPAD = 1, SHIP = 2}")
world(m)
A, h = hook_for(m)
select_divert(m); m.execute("runUntil(timer.getTime() + 2); MSG = {}"); expose(m)
vec_on(m)
check("no contact yet: 'Contact ATC to enable vectors'", refused(m))
say(A, "PLAYER: Kutaisi, Springfield 1, inbound")
m.execute("MSG = {}"); vec_on(m)
check("only the call, no reply yet: still refused", refused(m))
say(A, "ATC (Kutaisi): Enfield 2, Kutaisi, fly heading 120 for 20, QFE 29.80, runway 25, to pattern altitude")
m.execute("MSG = {}"); vec_on(m)
check("a reply to another callsign (AI traffic): still refused", refused(m))
say(A, "ATC (Kutaisi): Springfield 1, Kutaisi, fly heading 347 for 15, QFE 29.86, runway 25, to pattern altitude")
check("hook: contact, flags 6741 = 22, 6742 = 1", m.eval("trigger.misc.getUserFlag('6741')") == 22 and m.eval("trigger.misc.getUserFlag('6742')") == 1)
check("  DCSCREW_ATC global in the mission: Kutaisi", m.eval("DCSCREW_ATC and DCSCREW_ATC.name") == "Kutaisi")
m.execute("MSG = {}"); vec_on(m)
check("vectors to Kutaisi start", started(m) and m.eval("CT.VEC.on") == True)
frames(A, m, 60)
check("60 s later still on (the radio isn't checked; no time limit)", m.eval("CT.VEC.on") == True)

print("== 2. Cleared: abort inbound, inbound elsewhere, Stop Vectors, landing")
say(A, "PLAYER: Kutaisi, Springfield 1, abort inbound, resuming mission")
m.execute("MSG = {}"); frames(A, m, 8)
check("'abort inbound': contact cleared, vectors discontinued", m.eval("trigger.misc.getUserFlag('6741')") == 0 and m.eval("CT.VEC.on") == False
      and any("ATC contact with Kutaisi ended" in x for x in msgs(m)))
say(A, "PLAYER: Kutaisi, Springfield 1, inbound")
say(A, "ATC (Kutaisi): Springfield 1, Kutaisi, fly heading 347 for 15, QFE 29.86, runway 25, to pattern altitude")
m.execute("MSG = {}"); vec_on(m)
check("new contact: vectors on again", started(m))
say(A, "PLAYER: Senaki-Kolkhi, Springfield 1, inbound")
m.execute("MSG = {}"); frames(A, m, 8)
check("an inbound to Senaki-Kolkhi: contact cleared, vectors discontinued", m.eval("CT.VEC.on") == False
      and m.eval("trigger.misc.getUserFlag('6741')") == 0)
say(A, "ATC (Senaki-Kolkhi): Springfield 1, Senaki, fly heading 090 for 30, QFE 29.90, runway 27, to pattern altitude")
check("  Senaki-Kolkhi's reply: contact id 23", m.eval("trigger.misc.getUserFlag('6741')") == 23)
m.execute("MSG = {}"); vec_on(m)
check("  vectors to Kutaisi (the divert airfield) refused, names Senaki-Kolkhi", refused(m) and any("contact is Senaki-Kolkhi, not Kutaisi" in x for x in msgs(m)))
say(A, "PLAYER: Kutaisi, Springfield 1, inbound")
say(A, "ATC (Kutaisi): Springfield 1, Kutaisi, fly heading 347 for 15, QFE 29.86, runway 25, to pattern altitude")
m.execute("MSG = {}"); vec_on(m); vec_off(m, recontact=False)
frames(A, m, 3)
check("Stop Vectors: the navigator clears the flags and the hook drops its contact", A.contact() is None
      and any("cleared by the crew script" in l for l in h.eval("LOG").values()))
m.execute("MSG = {}"); vec_on(m)
check("  then refused until ATC is called again", refused(m))
say(A, "PLAYER: Kutaisi, Springfield 1, inbound")
say(A, "ATC (Kutaisi): Springfield 1, Kutaisi, fly heading 347 for 15, QFE 29.86, runway 25, to pattern altitude")
m.execute("MSG = {}"); vec_on(m)
m.execute("PLAYER.inAir = function() return false end"); frames(A, m, 5)
check("landed: vectors stopped, the contact cleared on both sides", m.eval("CT.VEC.on") == False and A.contact() is None
      and m.eval("trigger.misc.getUserFlag('6741')") == 0)
m.execute("PLAYER.inAir = function() return true end")

print("== 3. No contact: not authorized, carrier Marshal")
say(A, "PLAYER: , 010, inbound"); say(A, "You are not authorized to land")
m.execute("MSG = {}"); vec_on(m)
check("'You are not authorized to land': no contact, refused", refused(m) and m.eval("trigger.misc.getUserFlag('6741')") == 0)
say(A, "Player: Marshal, 011, Marking mom's 144 for 23, angels 2, state 5.3")
say(A, "011, mother's weather is visibility ten plus miles, scattered clouds at 8000, altimeter is 29.93, CASE I recovery, expected BRC 353, report see me at 10.")
print("    flags 6741/6742:", m.eval("trigger.misc.getUserFlag('6741')"), m.eval("trigger.misc.getUserFlag('6742')"))
check("Marshal reply: carrier contact, v1.54 no ship yet (6742 = 2, 6741 = -1 - never the nearest)", m.eval("trigger.misc.getUserFlag('6742')") == 2 and m.eval("trigger.misc.getUserFlag('6741')") == -1)
m.execute("MSG = {}"); vec_on(m)
print("    ", msgs(m)[-2:])
check("  vectors to Kutaisi refused (the Mosquito's divert list has airfields only)", refused(m) and any("contact is Marshal" in x for x in msgs(m)))

print("== 4. Another game language: the field name resolved by the hook, or by the navigator for id -1")
say(A, "PLAYER: Kutaisi, Springfield 1, abort inbound, resuming mission")
say(A, "PLAYER: Kutaisi, Springfield 1, Anflug")
say(A, "ATC (Kutaisi): Springfield 1, Kutaisi, Steuerkurs 347 für 15, QFE 29,86, Piste 25")
check("German-style reply to our call: contact 22 (language-neutral rule)", m.eval("trigger.misc.getUserFlag('6741')") == 22)
m.execute("MSG = {}"); vec_on(m)
check("  vectors on", started(m))
vec_off(m, recontact=False); frames(A, m, 3)
m.execute("""local orig = world.getAirbases
  world.getAirbases = function() return {} end
  Airbase.getByName = function() return nil end""")   # the hook can't resolve the name: id -1 + name
say(A, "PLAYER: KUTAISI, Springfield 1, inbound")
say(A, "ATC (KUTAISI): Springfield 1, KUTAISI, fly heading 347 for 15, QFE 29.86, runway 25")
check("unresolved field: 6741 = -1, DCSCREW_ATC.name = 'KUTAISI'", m.eval("trigger.misc.getUserFlag('6741')") == -1 and m.eval("DCSCREW_ATC.name") == "KUTAISI")
m.execute("MSG = {}"); vec_on(m)
check("  the navigator matches the name to its divert airfield Kutaisi: vectors on", started(m))
vec_off(m, recontact=False); frames(A, m, 3)
say(A, "PLAYER: Кутаиси, Springfield 1, inbound")
say(A, "ATC (Кутаиси): Springfield 1, Кутаиси, курс 347, QFE 29.86, полоса 25")
check("Cyrillic field name unresolved: 6741 = -1", m.eval("trigger.misc.getUserFlag('6741')") == -1)
m.execute("MSG = {}"); vec_on(m)
check("  doesn't match 'Kutaisi': refused (ASSUMED: a localized spelling can't be matched)", refused(m))

# (the strip-map route needs coord.LOtoLL, which harness.lua doesn't stand in for; unrelated to vectors)
check("no script errors (mission)", not any(("ERR" in l or "SCHEDERR" in l) and "strip map route error" not in l for l in m.eval("LOG").values()))
check("no errors (hook)", not any("error" in l.lower() for l in h.eval("LOG").values()))
print("\nALL PASS" if ok_all else "\nSOME FAILED")
