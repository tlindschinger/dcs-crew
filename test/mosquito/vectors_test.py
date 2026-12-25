# Offline test for radar vectors (MosquitoCrew v0.34 / Navigator v3.17; v3.21 runway choice menu; v3.19 reference point, 7b; v3.20 mark events, 7c) and the
# v3.17 menu renames. Stand-ins only, not DCS: an airbase with one runway
# (getRunways course = minus the heading, radians), wind from atmosphere.getWind,
# and a simple pilot that turns at rate one to the last heading the controller
# gave and descends at 1,000 ft/min when told. Part 2 runs the hook too (R1155
# stand-in and terrain Radio.lua from radio_test.py) for the radio check and voice.
import math, os, re, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
NAV = open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read()
HARNESS = open(HERE + "/harness.lua", encoding="utf-8").read()
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

NM = 1852.0
FIELD = (20000.0, 0.0)       # x (north), z (east)
ELEV_M = 100.0               # harness land.getHeight

SIMPILOT = r'''
SIMP = { x = 0, z = 0, y = 2438, hdg = 0, tas = 103, wind = {x = 0, z = 0}, cmd = nil, alt = nil, log = {}, done = false }
local function vel()
  local h = math.rad(SIMP.hdg)
  return { x = SIMP.tas * math.cos(h) + SIMP.wind.x, y = 0, z = SIMP.tas * math.sin(h) + SIMP.wind.z }
end
PLAYER.getPoint = function() return { x = SIMP.x, y = SIMP.y, z = SIMP.z } end
PLAYER.getVelocity = vel
PLAYER.getPosition = function()
  local h = math.rad(SIMP.hdg)
  return { p = PLAYER.getPoint(), x = { x = math.cos(h), y = 0, z = math.sin(h) }, y = { x = 0, y = 1, z = 0 }, z = { x = -math.sin(h), y = 0, z = math.cos(h) } }
end
local realOut = trigger.action.outTextForUnit
trigger.action.outTextForUnit = function(u, m, t)
  realOut(u, m, t)
  local h = m:match("^Controller: .-[Hh]eading (%d%d%d)")
  if h then SIMP.cmd = tonumber(h) % 360 end
  if m:match("Descend to 1,000") or m:match("Climb to 1,000") then SIMP.alt = ELEV + 1000 * 0.3048 end
  if m:match("^Controller:") then SIMP.log[#SIMP.log + 1] = string.format("%5.0f %s", timer.getTime(), m) end
  if m:match("Vectors complete") then SIMP.done = true; SIMP.doneAt = { x = SIMP.x, z = SIMP.z, y = SIMP.y, hdg = SIMP.hdg, trk = math.deg(math.atan2(vel().z, vel().x)) % 360 } end
end
function SIMP.step(dt)
  if SIMP.cmd then
    -- the pilot flies magnetic headings; the harness map has no variation unless DECL is set
    local want = (SIMP.cmd + (DECL or 0)) % 360
    local d = (want - SIMP.hdg) % 360; if d > 180 then d = d - 360 end
    local r = 3 * dt
    if math.abs(d) <= r then SIMP.hdg = want else SIMP.hdg = (SIMP.hdg + (d > 0 and r or -r)) % 360 end
  end
  if SIMP.alt then
    local dy = SIMP.alt - SIMP.y; local r = 5.08 * dt
    if math.abs(dy) <= r then SIMP.y = SIMP.alt else SIMP.y = SIMP.y + (dy > 0 and r or -r) end
  end
  local v = vel(); SIMP.x = SIMP.x + v.x * dt; SIMP.z = SIMP.z + v.z * dt
end
'''

def airbase_lua(rwy_hdg=70, ident=22, name="Kutaisi", runways=None):
    rws = runways or [(rwy_hdg, 2500)]
    rw = ",".join(f"{{course={-math.radians(h)!r}, length={l}, width=45, Name='x', position={{x={FIELD[0]}, y=0, z={FIELD[1]}}}}}" for h, l in rws)
    return f"""
AB = {{getID=function() return {ident} end, getName=function() return '{name}' end,
  getDesc=function() return {{category=0}} end, getRunways=function() return {{{rw}}} end,
  getPoint=function() return {{x={FIELD[0]}, y={ELEV_M}, z={FIELD[1]}}} end}}
coalition.getAirbases = function() return {{AB}} end
"""

def wind_lua(from_deg, kt):
    v = kt / 1.943844
    to = math.radians(from_deg + 180)
    return f"WIND = {{x={v*math.cos(to)!r}, y=0, z={v*math.sin(to)!r}}}; atmosphere.getWind = function() return WIND end; SIMP.wind = {{x=WIND.x, z=WIND.z}}"

# DCSCrew 1.21: vectors need an ATC contact (hook_dev's ATCContact.lua, flags 6741 id / 6742 kind / 6743 seq /
# 6744 time, global DCSCREW_ATC). Stand-in for the hook: ATC_CONTACT(id, kind, name) sets / clears it, and like
# the hook it drops the contact when the mission side clears the flags (0 / 0 with a new seq).
ATC_STANDIN = """
function ATC_CONTACT(id, kind, name)
  local seq = trigger.misc.getUserFlag('6743') + 1
  HOOKATC = id and { id = id, kind = kind or 1, name = name } or nil
  trigger.action.setUserFlag('6741', id or 0); trigger.action.setUserFlag('6742', id and (kind or 1) or 0)
  trigger.action.setUserFlag('6744', math.floor(timer.getTime())); trigger.action.setUserFlag('6743', seq)
  HOOKSEQ = seq
  DCSCREW_ATC = HOOKATC and { seq = seq, id = id, kind = (kind == 2) and 'carrier' or 'airfield', name = name, t = math.floor(timer.getTime()) } or { seq = seq }
end
timer.scheduleFunction(function(_, t)
  if HOOKATC and trigger.misc.getUserFlag('6741') == 0 and trigger.misc.getUserFlag('6743') ~= HOOKSEQ then
    HOOKATC = nil; HOOKSEQ = trigger.misc.getUserFlag('6743'); DCSCREW_ATC = { seq = HOOKSEQ }; HOOKDROPS = (HOOKDROPS or 0) + 1
  end
  return t + 2
end, nil, 1)
"""
def contact(m, ident=22, kind=1, name="Kutaisi"):
    m.execute(f"ATC_CONTACT({ident}, {kind}, {name!r})" if ident is not None else "ATC_CONTACT(nil)")

def mission_env(wind=(250, 15), decl=None, rwy_hdg=70, runways=None, status=221, atc=22):
    m = L.LuaRuntime(unpack_returned_tuples=True)
    m.execute(HARNESS)
    m.execute("ELEV = 100")
    m.execute(SIMPILOT)
    if decl is not None:
        m.execute(f"DECL = {decl}; env.mission = {{theatre = 'Normandy'}}")
    m.execute(airbase_lua(rwy_hdg, runways=runways))
    m.execute(wind_lua(*wind))
    m.execute("trigger.action.setUserFlag('7725', 1)")        # the mod is present
    m.execute(ATC_STANDIN)
    m.execute(NAV)
    m.execute("runUntil(5)")
    if atc is not None: contact(m, atc)              # ATC called before (most sections)
    m.execute(f"FIXED_STATUS = {status}")
    # the mod's answer for the divert airfield (part 2 checks the real one)
    m.execute("timer.scheduleFunction(function(_, t) if FIXED_STATUS then trigger.action.setUserFlag('7718', FIXED_STATUS) end; return t + 1 end, nil, timer.getTime() + 0.5)")
    return m

def menu_id(m, *path):
    cur = "nil"
    for p in path:
        it = m.eval(f"find({cur}, {p!r})")
        if it is None: return None
        cur = str(it.id)
    return int(cur)

def items(m, *path):
    return [c.name for c in m.eval(f"children({menu_id(m, *path)})").values()]

def call(m, *path):
    parent = menu_id(m, *path[:-1])
    m.eval(f"find({parent}, {path[-1]!r})").cmd()

def vec_items(m): return items(m, "Navigator", "Nearest", "Vectors Final")

def vec_on(m, rwy="25"):
    """v3.21: pick the runway under Nearest > Vectors to Final"""
    name = [n for n in vec_items(m) if n.startswith("RWY " + rwy)]
    assert name, (rwy, vec_items(m))
    call(m, "Navigator", "Nearest", "Vectors Final", name[0])

def vec_off(m, recontact=True):
    call(m, "Navigator", "Nearest", "Vectors Final", "Stop Vectors")
    # DCSCrew 1.21: Stop Vectors also ends the ATC contact; most sections then call ATC again
    if recontact: contact(m)

def msgs(m): return list(m.eval("MSG").values())

def select_divert(m):
    call(m, "Navigator", "Nearest", "Airfields", [n for n in items(m, "Navigator", "Nearest", "Airfields") if n.startswith("Kutaisi")][0])

def fly(m, start, hdg, alt_ft=8000, limit_s=3600, rwy="25"):
    """start = (bearing deg from the field, distance nm); returns the aircraft state at 'Vectors complete'."""
    b, d = start
    x = FIELD[0] + d * NM * math.cos(math.radians(b)); z = FIELD[1] + d * NM * math.sin(math.radians(b))
    m.execute(f"SIMP.x, SIMP.z, SIMP.y, SIMP.hdg, SIMP.cmd, SIMP.alt, SIMP.done, SIMP.log = {x}, {z}, {alt_ft*0.3048}, {hdg}, nil, nil, false, {{}}")
    m.execute("MSG = {}")
    vec_on(m, rwy)
    t0 = m.eval("timer.getTime()")
    m.execute(f"""
      local stop = timer.getTime() + {limit_s}
      while timer.getTime() < stop and not SIMP.done do
        SIMP.step(0.5); runUntil(timer.getTime() + 0.5)
        if not CREW_TEXT_VEC_ON() and not SIMP.done then break end
      end""")
    return m.eval("SIMP.doneAt"), m.eval("timer.getTime()") - t0, list(m.eval("SIMP.log").values())

def rwy_frame(px, pz, land_hdg):
    """distance out on final (nm) and lateral offset (nm) from the threshold of the landing direction"""
    h = math.radians(land_hdg); ux, uz = math.cos(h), math.sin(h)
    tx, tz = FIELD[0] - ux * 1250, FIELD[1] - uz * 1250
    dx, dz = px - tx, pz - tz
    return -(dx * ux + dz * uz) / NM, (dz * ux - dx * uz) / NM

print("== 1. Menu names (v3.17): no 'Toggle', RWY Length, Vectors in Divert")
m = mission_env()
m.execute("function CREW_TEXT_VEC_ON() return true end")
top = items(m, "Navigator"); print("    Navigator:", top)
check("top level: Nav Updates, Control", "Nav Updates" in top and "Control" in top)
div = items(m, "Navigator", "Nearest"); print("    Divert:", div)
check("Divert: RWY Length first, then Select Airfield", div[:2] == ["RWY Length", "Airfields"])
check("v3.21: Divert has 'Vectors Final' after Tune Radios", "Vectors Final" in div and div.index("Vectors Final") == div.index("Tune Radios") + 1)
check("  no plain 'Vectors' item", "Vectors" not in div)
print("    Vectors to Final (no airfield):", vec_items(m))
check("  no airfield: 'No Divert Set', 'Stop Vectors'", vec_items(m) == ["No Divert Set", "Stop Vectors"])
check("Divert: DF beacon at divert airfield", "Divert Beacon" in div)
sett = items(m, "Navigator", "Settings"); print("    Settings:", sett)
check("Settings names", sett == ["Units km / NM", "Metric/Imperial", "True / Magnetic", "Sideslip Calls", "Turn Cues", "Threat Calls", "Voice Readouts"])
allnames = [v.name for v in m.eval("MENU").values()]
check("no menu item says Toggle", not any("Toggle" in n for n in allnames))
check("no 'Planning' item", not any("Planning" in n for n in allnames))
check("RWY Length lists 0-6000 ft", items(m, "Navigator", "Nearest", "RWY Length") == ["0 ft", "2000 ft", "4000 ft", "6000 ft"])
check("Navigator v3.30", m.eval("MOSQUITO_NAVIGATOR_LOADED") == "3.30")

print("== 2. Vectors refused without a divert airfield / without an ATC contact (DCSCrew 1.21)")
m.execute("MSG = {}"); call(m, "Navigator", "Nearest", "Vectors Final", "No Divert Set")
check("no divert airfield -> message", any("No divert airfield selected" in s for s in msgs(m)))
select_divert(m)
m.execute("runUntil(timer.getTime() + 2)")
print("    Vectors to Final (Kutaisi, wind 250/15):", vec_items(m))
check("v3.21: runways listed, 25 into wind, then Stop Vectors", vec_items(m) == ["RWY 07", "RWY 25 (wind)", "Stop Vectors"])
check("  nothing started by selecting the airfield", not any(s.startswith("Controller:") for s in msgs(m)))
check("flag 7719 = divert airfield id", m.eval("trigger.misc.getUserFlag('7719')") == 22)
def refused(m): return any("Contact ATC to enable vectors" in s for s in msgs(m)) and not any(s.startswith("Controller:") for s in msgs(m))
contact(m, None); m.execute("FIXED_STATUS = 221; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m)
check("no ATC contact, R1155 on the frequency: 'Contact ATC to enable vectors' (the radio no longer counts)", refused(m))
check("  says whom to call and keeps the tuning help", any("call Kutaisi (comms menu, ATC, Inbound)" in s and "Nearest > Tune Radios" in s for s in msgs(m)))
check("  logged", any("vectors refused - no ATC contact with Kutaisi" in l for l in m.eval("LOG").values()))
m.execute("FIXED_STATUS = 229; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m)
check("no ATC contact, no frequency known (status 9): refused too", refused(m))
contact(m, 23, name="Senaki-Kolkhi"); m.execute("MSG = {}"); vec_on(m)
check("contact with another field (Senaki-Kolkhi): refused, names it", refused(m)
      and any("our ATC contact is Senaki-Kolkhi, not Kutaisi" in s for s in msgs(m)))
contact(m, 7, kind=2, name="CVN-71"); m.execute("MSG = {}"); vec_on(m)
check("carrier contact (Marshal): refused for Kutaisi", refused(m) and any("contact is CVN-71" in s for s in msgs(m)))
contact(m, -1, name="Marshal"); m.execute("MSG = {}"); vec_on(m)
check("unresolved contact 'Marshal' (id -1): refused", refused(m))
for nm in ["Кутаиси", "Kutai", "Senaki"]:
    contact(m, -1, name=nm); m.execute("MSG = {}"); vec_on(m)
    check(f"unresolved contact '{nm}' (id -1) doesn't match Kutaisi: refused", refused(m))
m.execute("DCSCREW_ATC = nil; trigger.action.setUserFlag('6741', -1); trigger.action.setUserFlag('6742', 1); MSG = {}"); vec_on(m)
check("id -1 and no DCSCREW_ATC global: refused", refused(m))
for nm in ["KUTAISI", "Kutaisi-Kopitnari", "kutaisi."]:
    contact(m, -1, name=nm); m.execute("MSG = {}"); vec_on(m)
    check(f"unresolved contact '{nm}' (id -1): matched by name, vectors on", any(s.startswith("Controller:") for s in msgs(m)))
    vec_off(m, recontact=False)
check("  Stop Vectors cleared it (6741 = 6742 = 0, seq + 1)", m.eval("trigger.misc.getUserFlag('6741')") == 0 and m.eval("trigger.misc.getUserFlag('6742')") == 0)
m.execute("runUntil(timer.getTime() + 3)")
check("  the hook stand-in dropped its contact on the cleared flags", m.eval("HOOKATC") is None and m.eval("HOOKDROPS") >= 1)
m.execute("MSG = {}"); vec_on(m)
check("  after Stop Vectors: refused until ATC is called again", refused(m))
contact(m, 22)
m.execute("FIXED_STATUS = 220; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m)
check("ATC contact with Kutaisi, radio NOT on its frequency (7718 = 220): vectors on", any(s.startswith("Controller:") for s in msgs(m)))
vec_off(m)
m.execute("FIXED_STATUS = 221; runUntil(timer.getTime() + 2)")

# expose VEC.on for the flight loop (CREW_TEXT is local to the chunk; the menu closure reaches it)
def expose(m):
    m.execute("""
      local fn = find(find(find(find(nil,'Navigator').id,'Nearest').id,'Vectors Final').id,'Stop Vectors').cmd
      local i = 1
      while true do
        local n, v = debug.getupvalue(fn, i); if not n then break end
        if n == 'CREW_TEXT' then CT = v end; i = i + 1
      end
      function CREW_TEXT_VEC_ON() return CT.VEC.on end""")

expose(m)
check("CREW_TEXT reachable for the test", m.eval("CT ~= nil and CT.VEC ~= nil"))

print("== 3. Runway choice, intro call, QFE")
m.execute("SIMP.x, SIMP.z = %r, %r; SIMP.hdg = 250; MSG = {}" % (FIELD[0] + 30 * NM * math.cos(math.radians(70)), FIELD[1] + 30 * NM * math.sin(math.radians(70))))
vec_on(m)
first = [s for s in msgs(m) if s.startswith("Controller:")]
print("    ", first[:1])
check("on", m.eval("CT.VEC.on") == True)
check("runway 25 (wind 250/15)", first and "runway 25" in first[0])
check("QFE 1013 millibars (field pressure)", first and "QFE 1013 millibars" in first[0])
check("intro carries the first heading", first and re.search(r"(Fly|Turn (left|right)) heading \d{3}", first[0]))
m.execute("MSG = {}"); vec_off(m)
check("Stop Vectors: Vectors discontinued", any("Controller: Vectors discontinued" in s for s in msgs(m)) and m.eval("CT.VEC.on") == False)
m.execute("MSG = {}"); vec_on(m, "07")
first = [s for s in msgs(m) if s.startswith("Controller:")]
check("v3.21: runway 07 picked against the wind: vectors for runway 07", m.eval("CT.VEC.on") == True and first and "runway 07" in first[0])
m.execute("MSG = {}"); vec_on(m, "25")
first = [s for s in msgs(m) if s.startswith("Controller:")]
check("  another runway while on: switched to 25, no 'discontinued'", m.eval("CT.VEC.on") == True and first and "runway 25" in first[0]
      and not any("discontinued" in s for s in msgs(m)))
m.execute("MSG = {}"); vec_off(m); m.execute("MSG = {}"); vec_off(m)
check("  Stop Vectors when off: 'vectors are not on'", any("vectors are not on" in s for s in msgs(m)))

print("== 4. Flights to the gate (rate-one turns, 200 kt, 8,000 ft start)")
cases = [
    ("straight in from 30 nm east-north-east", (70, 30), 250, (250, 15)),
    ("from the west, beyond the field", (250, 25), 70, (250, 15)),
    ("abeam, 15 nm north-north-west", (340, 15), 160, (250, 15)),
    ("close in, 3 nm north, heading away", (0, 3), 0, (250, 15)),
    ("strong crosswind 200/30 from the south", (120, 20), 300, (200, 30)),
    ("40 nm south, heading north", (180, 40), 0, (250, 15)),
]
for title, start, hdg, wind in cases:
    m = mission_env(wind=wind)
    m.execute("function CREW_TEXT_VEC_ON() return true end")
    select_divert(m); m.execute("runUntil(timer.getTime() + 2)")
    expose(m)
    done, secs, log = fly(m, start, hdg)
    print(f"  -- {title}: {len(log)} calls, {secs/60:.1f} min")
    for l in log: print("      " + l)
    if done is None:
        check(f"{title}: reached the gate", False); continue
    a, c = rwy_frame(done.x, done.z, 250)
    alt = done.y / 0.3048 - ELEV_M / 0.3048
    print(f"      gate: {a:.2f} nm out, {c:+.2f} nm lateral, track {done.trk:.0f}, heading {done.hdg:.0f}, {alt:.0f} ft above field")
    check(f"{title}: at three miles (2.5-3.2 nm)", 2.5 <= a <= 3.2)
    check(f"{title}: on the centreline (< 0.3 nm)", abs(c) < 0.3)
    check(f"{title}: tracking runway heading (within 5 deg)", abs((done.trk - 250 + 180) % 360 - 180) <= 5)
    check(f"{title}: 1,000 ft above the field (within 100 ft)", abs(alt - 1000) < 100)
    check(f"{title}: vectors off after the gate", m.eval("CT.VEC.on") == False)
    gaps = [float(l.split()[0]) for l in log]
    check(f"{title}: calls at least 3 s apart", all(b - a >= 3 for a, b in zip(gaps, gaps[1:])))

print("== 5. Magnetic headings (variation 10 W): runway 26, headings magnetic")
m = mission_env(wind=(250, 15), decl=-10)
m.execute("function CREW_TEXT_VEC_ON() return true end")
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("MAGV = 0")
done, secs, log = fly(m, (70, 30), 250, rwy="26")
print("      " + "\n      ".join(log[:3]))
check("runway 26 (070/250 grid + 10 W)", log and "runway 26" in log[0])
check("gate reached flying magnetic headings", done is not None and abs(rwy_frame(done.x, done.z, 250)[1]) < 0.3)
check("final heading spoken near 260", any(re.search(r"heading 2[56]\d", l) for l in log[-3:]))

print("== 6. Calm wind: the runway end nearest the aircraft; two runways")
m = mission_env(wind=(0, 0), runways=[(70, 2500), (150, 1500)])
m.execute("function CREW_TEXT_VEC_ON() return true end")
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("SIMP.x, SIMP.z = %r, %r; MSG = {}" % (FIELD[0] + 20 * NM * math.cos(math.radians(330)), FIELD[1] + 20 * NM * math.sin(math.radians(330))))
vec_on(m, "15")
first = [s for s in msgs(m) if s.startswith("Controller:")]
print("    ", first[:1])
check("calm, RWY 15 picked: runway 15", first and "runway 15" in first[0])
check("calm: no runway marked into wind", not any("(wind)" in n for n in vec_items(m)))
m.execute(wind_lua(60, 20)); m.execute("MSG = {}"); vec_off(m)
print("    Vectors to Final (two runways, wind 060/20):", vec_items(m))
check("menu rebuilt on stop: 4 runway ends, 07 into wind", vec_items(m) == ["RWY 07 (wind)", "RWY 15", "RWY 25", "RWY 33", "Stop Vectors"])
m.execute("MSG = {}"); vec_on(m, "07")
first = [s for s in msgs(m) if s.startswith("Controller:")]
check("wind 060/20: runway 07", first and "runway 07" in first[0])

print("== 7. Stops: ATC contact ended, divert changed, landed (DCSCrew 1.21: no radio check)")
m = mission_env()
m.execute("function CREW_TEXT_VEC_ON() return true end")
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("SIMP.x = 60000; MSG = {}"); vec_on(m)
m.execute("FIXED_STATUS = 220; runUntil(timer.getTime() + 30)")
check("radio retuned away (7718 = 220) for 30 s: vectors go on (the contact counts, not the radio)", m.eval("CT.VEC.on") == True)
m.execute("runUntil(timer.getTime() + 600)")
check("  and still on after 10 more minutes (no time limit)", m.eval("CT.VEC.on") == True)
contact(m, None); m.execute("runUntil(timer.getTime() + 4)")
check("contact cleared by the hook (e.g. 'abort inbound'): a 4 s gap keeps vectors", m.eval("CT.VEC.on") == True)
contact(m, 22); m.execute("runUntil(timer.getTime() + 8)")
check("  contact back within the gap: still on", m.eval("CT.VEC.on") == True)
contact(m, None); m.execute("MSG = {}; runUntil(timer.getTime() + 8)")
check("  contact gone > 5 s: 'Vectors discontinued (ATC contact with Kutaisi ended)'", m.eval("CT.VEC.on") == False
      and any("Vectors discontinued (ATC contact with Kutaisi ended)" in s for s in msgs(m)))
contact(m, 22); m.execute("MSG = {}"); vec_on(m)
contact(m, 23, name="Senaki-Kolkhi"); m.execute("MSG = {}; runUntil(timer.getTime() + 8)")
check("an inbound to another field: discontinued", m.eval("CT.VEC.on") == False and any("ATC contact with Kutaisi ended" in s for s in msgs(m)))
contact(m, 22); m.execute("MSG = {}"); vec_on(m)
m.execute("MSG = {}; CT.RADIO.divert = {id = 23, name = 'Other'}; runUntil(timer.getTime() + 2)")
check("divert changed: discontinued", m.eval("CT.VEC.on") == False and any("Vectors discontinued (divert airfield changed)" in s for s in msgs(m)))
select_divert(m); m.execute("runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m)
m.execute("PLAYER.inAir = function() return false end; runUntil(timer.getTime() + 2)")
check("on the ground: stopped", m.eval("CT.VEC.on") == False and any("vectors stopped - on the ground" in s for s in msgs(m)))
check("  and the ATC contact cleared (6741 = 0)", m.eval("trigger.misc.getUserFlag('6741')") == 0
      and any("ATC contact cleared - on the ground" in l for l in m.eval("LOG").values()))

print("== 7b. v3.19: reference point to the runway threshold while vectors are on")
m = mission_env()
m.execute("function CREW_TEXT_VEC_ON() return true end")
MARKLOG = """
MARKS = {}
trigger.action.markToGroup = function(id, txt, pos) MARKS[#MARKS + 1] = {op = 'add', id = id, txt = txt, x = pos.x, z = pos.z} end
trigger.action.removeMark = function(id) MARKS[#MARKS + 1] = {op = 'rm', id = id} end
"""
m.execute(MARKLOG)
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("""
  local i = 1
  while true do
    local n, v = debug.getupvalue(CT.VEC.refToThreshold, i); if not n then break end
    if n == 'activeMarker' then AM_IDX = i end; i = i + 1
  end
  function AM() local _, v = debug.getupvalue(CT.VEC.refToThreshold, AM_IDX); return v end""")
def ref(m):
    a = m.eval("AM()")
    return (a.pos.x, a.pos.z, a.txt) if a is not None else None
thr = (FIELD[0] - math.cos(math.radians(250)) * 1250, FIELD[1] - math.sin(math.radians(250)) * 1250)
r0 = ref(m)
check("before vectors: reference at the airfield", r0 and abs(r0[0] - FIELD[0]) < 1 and abs(r0[1] - FIELD[1]) < 1)
m.execute("SIMP.x = 60000; MSG = {}; MARKS = {}"); vec_on(m)
r1 = ref(m)
print("    ", r1, [s for s in msgs(m) if "reference" in s])
check("vectors on: reference at the runway 25 threshold", r1 and abs(r1[0] - thr[0]) < 1 and abs(r1[1] - thr[1]) < 1)
check("  map mark moved and renamed 'Nearest RWY 25'", any(x.op == "add" and x.txt == "Nearest RWY 25" and abs(x.x - thr[0]) < 1 for x in m.eval("MARKS").values())
      and any(x.op == "rm" for x in m.eval("MARKS").values()))
check("  message: reference point moved to the runway 25 threshold", any("reference point moved to the runway 25 threshold" in s for s in msgs(m)))
nav = [s for s in msgs(m) if s.startswith("NAV TO NEAREST")]
m.execute("MSG = {}"); vec_off(m)
r2 = ref(m)
check("discontinued: reference back at the airfield, mark 'Nearest'", r2 and abs(r2[0] - FIELD[0]) < 1 and r2[2] == "Nearest"
      and any("reference point back to the airfield" in s for s in msgs(m)))
vec_on(m); vec_off(m); vec_on(m)
r3 = ref(m)
check("on again (second time): threshold; the airfield position is kept for the way back", r3 and abs(r3[0] - thr[0]) < 1)
m.execute("PLAYER.inAir = function() return false end; runUntil(timer.getTime() + 2)")
r4 = ref(m)
check("landed: vectors stopped, reference back at the airfield", m.eval("CT.VEC.on") == False and r4 and abs(r4[0] - FIELD[0]) < 1)
m.execute("PLAYER.inAir = function() return true end"); contact(m)
# completed at the gate: the threshold stays the reference on final
m = mission_env(); m.execute("function CREW_TEXT_VEC_ON() return true end"); m.execute(MARKLOG)
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("""
  local i = 1
  while true do
    local n, v = debug.getupvalue(CT.VEC.refToThreshold, i); if not n then break end
    if n == 'activeMarker' then AM_IDX = i end; i = i + 1
  end
  function AM() local _, v = debug.getupvalue(CT.VEC.refToThreshold, AM_IDX); return v end""")
done, secs, log = fly(m, (70, 30), 250)
r5 = ref(m)
check("vectors complete: reference stays at the threshold on final", done is not None and r5 and abs(r5[0] - thr[0]) < 1 and abs(r5[1] - thr[1]) < 1)
m.execute("MSG = {}"); m.execute("PLAYER.getPoint = function() return {x = %r, y = 600, z = %r} end" % (FIELD[0], FIELD[1]))
m.execute("runUntil(timer.getTime() + 12)")
nav = [s for s in msgs(m) if "NAV TO" in s]
print("    ", nav[-1:])
# divert changed while on: the new airfield's mark is left alone
m = mission_env(); m.execute("function CREW_TEXT_VEC_ON() return true end"); m.execute(MARKLOG)
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("""
  local i = 1
  while true do
    local n, v = debug.getupvalue(CT.VEC.refToThreshold, i); if not n then break end
    if n == 'activeMarker' then AM_IDX = i end; i = i + 1
  end
  function AM() local _, v = debug.getupvalue(CT.VEC.refToThreshold, AM_IDX); return v end""")
m.execute("SIMP.x = 60000"); vec_on(m)
select_divert(m); m.execute("runUntil(timer.getTime() + 3)")
r6 = ref(m)
check("same airfield picked again while on: vectors go on, reference back to the threshold", m.eval("CT.VEC.on") == True
      and r6 and abs(r6[0] - thr[0]) < 1 and r6[2] == "Nearest RWY 25")
m.execute("MSG = {}"); vec_off(m)
r7 = ref(m)
check("  then discontinued: back to the airfield", r7 and abs(r7[0] - FIELD[0]) < 1 and r7[2] == "Nearest")

print("== 7c. v3.20: DCS-like mark events; 'Nearest...' marks listed and selectable")
EVLOG = """
MARKS = {}
trigger.action.markToGroup = function(id, txt, pos, gid)
  MARKS[#MARKS + 1] = {op = 'add', id = id, txt = txt, x = pos.x, z = pos.z}
  fire({id = world.event.S_EVENT_MARK_ADDED, idx = id, text = txt, pos = pos, groupID = gid, coalition = -1})
end
trigger.action.removeMark = function(id)
  MARKS[#MARKS + 1] = {op = 'rm', id = id}
  fire({id = world.event.S_EVENT_MARK_REMOVED, idx = id})
end
"""
UPV = """
  local i = 1
  while true do
    local n, v = debug.getupvalue(CT.VEC.refToThreshold, i); if not n then break end
    if n == 'activeMarker' then AM_IDX = i end; i = i + 1
  end
  function AM() local _, v = debug.getupvalue(CT.VEC.refToThreshold, AM_IDX); return v end"""
m = mission_env(); m.execute("function CREW_TEXT_VEC_ON() return true end"); m.execute(EVLOG)
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m); m.execute(UPV)
check("divert mark listed: DCT Marker > NEAREST", items(m, "Navigator", "DCT Marker").count("NEAREST") == 1)
m.execute("SIMP.x = 60000; MSG = {}"); vec_on(m)
r = ref(m)
check("vectors on (mark events fired): reference kept, at the threshold", r and abs(r[0] - thr[0]) < 1 and r[2] == "Nearest RWY 25")
check("  no 'marker removed' / 'marker set' messages from the move", not any("marker removed" in x or "marker set" in x for x in msgs(m)))
sel = items(m, "Navigator", "DCT Marker")
print("    DCT Marker:", sel)
check("  'Nearest RWY 25' listed once as NEAREST", sel.count("NEAREST") == 1)
m.execute("MSG = {}"); call(m, "Navigator", "DCT Marker", "NEAREST")
r = ref(m)
check("  selecting it: the threshold, same reference as vectors", r and abs(r[0] - thr[0]) < 1 and any("Selected NEAREST marker" in x for x in msgs(m))
      and m.eval("AM() == CT.VEC.ref.marker"))
m.execute("runUntil(timer.getTime() + 5)")
check("  no repeated mark moves while on", sum(1 for x in m.eval("MARKS").values() if x.op == "add") == 2)
m.execute("MSG = {}"); vec_off(m)
r = ref(m)
check("discontinued: back at the airfield, still listed once as NEAREST", r and abs(r[0] - FIELD[0]) < 1 and r[2] == "Nearest"
      and items(m, "Navigator", "DCT Marker").count("NEAREST") == 1)
m.execute("""fire({id = world.event.S_EVENT_MARK_ADDED, idx = 4711, text = 'Nearest strip', pos = {x = 1000, y = 0, z = 2000}, coalition = 2})""")
check("any mark starting 'Nearest' (not the player's): listed as NEAREST", items(m, "Navigator", "DCT Marker").count("NEAREST") == 2)

print("== 8. With the mod: radio status for the tuning help, the ATC contact gate and the controller's voice")
SRC = open(HERE + "/radio_test.py", encoding="utf-8").read()
ok_before = ok_all
SRC = SRC.replace("\t{radioId = 'beacon_x';", "\t{radioId = 'airfield25_0'; role = {\"tower\"}; callsign = {{[\"common\"] = {_(\"Far\"), \"Far\"}}}; frequency = {[VHF_HI] = {MODULATIONTYPE_AM, 160000000.000000}};};\n\t{radioId = 'beacon_x';")
assert "airfield25_0" in SRC
exec(SRC[:SRC.index('print("== 1.')].replace("root = make_root({\"bombs_away.ogg\": 1.0})",
     "root = make_root({n: 0.5 for n in ['atc_vectors.ogg', 'atc_qfe.ogg', 'atc_millibars.ogg', 'atc_turn_left.ogg', 'atc_turn_right.ogg', 'atc_fly_heading.ogg', 'atc_off.ogg', 'atc_descend.ogg'] + ['atc_%d.ogg' % i for i in range(10)]})"))
hook, mission = env()
mission.execute(airbase_lua(70) + "atmosphere.getWind = function() return {x=0, y=0, z=0} end")
mission.execute(ATC_STANDIN)
mission.execute("MSG = {}")
mission.execute("""function VECPICK(div, prefix)
  local vf = find(div, 'Vectors Final').id
  for _, c in pairs(children(vf)) do if c.name:sub(1, #prefix) == prefix then return c.cmd() end end
  error('no menu item ' .. prefix)
end""")
nav = mission.eval("find(nil, 'Navigator')").id
div = mission.eval(f"find({nav}, 'Nearest')").id
sel = mission.eval(f"find({div}, 'Airfields')").id
mission.execute(f"find({sel}, 'Refresh List').cmd()")
kut = [c for c in mission.eval(f"children({sel})").values() if c.name.startswith("Kutaisi")][0]
kut.cmd()
hook.execute("frames(3)")
check("mod answers 7718 = 220 (R1155 elsewhere)", mission.eval("trigger.misc.getUserFlag('7718')") == 220)
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
check("DCSCrew 1.21: refused without an ATC contact: 'Contact ATC to enable vectors'", any("Contact ATC to enable vectors" in s for s in msgs(mission))
      and not any(s.startswith("Controller:") for s in msgs(mission)))
# v0.35: SCR-522 VHF, device 24 (is_on + get_frequency); Kutaisi VHF_HI 134.000
hook.execute("""VHF = { on = true, hz = 124000000 }
local vhfDev = { is_on = function(self) return VHF.on end, get_frequency = function(self) return VHF.hz end }
local prevGD = Export.GetDevice
Export.GetDevice = function(id) if id == 24 then return vhfDev end return prevGD(id) end""")
hook.execute("frames(3)")
check("VHF on another channel: 7718 = 220", mission.eval("trigger.misc.getUserFlag('7718')") == 220)
hook.execute("VHF.hz = 134002000; frames(3)")
check("VHF channel on Kutaisi's 134.000 (2 kc/s off) -> 7718 = 224", mission.eval("trigger.misc.getUserFlag('7718')") == 224)
contact(mission, 22)
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
hook.execute("frames(3)")
check("ATC contact with Kutaisi: vectors start", any(s.startswith("Controller: Vectors for a three mile final") for s in msgs(mission)))
hook.execute("VHF.on = false; frames(8)")
check("VHF switched OFF: 7718 = 220, vectors go on (the contact counts)", mission.eval("trigger.misc.getUserFlag('7718')") == 220
      and not any("vectors stopped" in s or "discontinued" in s for s in msgs(mission)))
mission.execute(f"VECPICK({div}, 'Stop Vectors')"); contact(mission, 22)
hook.execute("VHF.on = true; VHF.hz = 134010000; frames(3)")
check("VHF 10 kc/s off is not tuned", mission.eval("trigger.misc.getUserFlag('7718')") == 220)
hook.execute("VHF.on = false; frames(3)")
# Nohf (id 24): VHF 120.000 only; Far (id 25, test-only): VHF 160 MHz, outside the SCR-522's 100-156
expose(mission)
hook.execute("VHF.on = true; VHF.hz = 120000000")
mission.execute("CT.RADIO.divert.id = 24"); hook.execute("frames(2.5)")
check("airfield with VHF only, channel on it -> 24*10+4", mission.eval("trigger.misc.getUserFlag('7718')") == 244)
hook.execute("VHF.hz = 160000000")
mission.execute("CT.RADIO.divert.id = 25"); hook.execute("frames(2.5)")
check("VHF 160 MHz (outside the SCR-522's 100-156) -> 9", mission.eval("trigger.misc.getUserFlag('7718')") == 259)
mission.execute("CT.RADIO.divert.id = 22"); hook.execute("VHF.on = false; frames(2.5)")
tune = mission.eval(f"find({div}, 'Tune Radios')").id
mission.execute(f"find({tune}, 'R1155 to ATC').cmd()")
hook.execute("frames(12)")
print("    R1155 at", hook.eval("SIM.freq()"), "Hz; 7718 =", mission.eval("trigger.misc.getUserFlag('7718')"))
check("R1155 tuned to Kutaisi HF -> 7718 = 221", mission.eval("trigger.misc.getUserFlag('7718')") == 221)
check("hook logged the status", any("vectors: airfield 22 radio status 1" in l for l in hook.eval("LOG").values()))
hook.execute("PLAYED = {}")
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
hook.execute("frames(12)")
played = [p.name for p in hook.eval("PLAYED").values()]
print("    played:", played)
intro = [s for s in msgs(mission) if s.startswith("Controller:")]
print("    ", intro[:1])
check("intro spoken: atc_vectors, runway digits, QFE digits, millibars, then the heading", played[:1] == ["atc_vectors.ogg"] and "atc_qfe.ogg" in played and "atc_millibars.ogg" in played
      and any(p in played for p in ["atc_turn_left.ogg", "atc_turn_right.ogg", "atc_fly_heading.ogg"]))
num = re.search(r"runway (\d\d)", intro[0]).group(1) if intro else "??"
check(f"runway digits spoken ({num})", played[1:3] == [f"atc_{num[0]}.ogg", f"atc_{num[1]}.ogg"])
hook.execute("PLAYED = {}")
mission.execute(f"VECPICK({div}, 'Stop Vectors')")
hook.execute("frames(3)")
check("off: atc_off spoken", [p.name for p in hook.eval("PLAYED").values()] == ["atc_off.ogg"])

ok_all = ok_all and ok_before
print("\nALL PASS" if ok_all else "\nSOME FAILED")
