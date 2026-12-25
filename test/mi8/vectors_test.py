# Offline test for radar vectors (HueyCrew v0.34 / Copilot v3.17; v0.02 runway choice menu; v3.19 reference point, 7b; v3.20 mark events, 7c) and the
# v3.17 menu renames. Stand-ins only, not DCS: an airbase with one runway
# (getRunways course = minus the heading, radians), wind from atmosphere.getWind,
# and a simple pilot that turns at rate one to the last heading the controller
# gave and descends at 1,000 ft/min when told. Part 2 runs the hook too (radio stand-in
# from radio_stub.py: R-863 / UHF / R-828, flag 9718 bits 1 / 2 / 4) for the radio check and voice.
# DCSCrew 1.21: vectors need an ATC contact (global DCSCREW_ATC / flags 6741-6744 from the mod's
# ATC contact tracker, stood in here); the radio status only gives the tuning hint.
import math, os, re, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
NAV = open(HERE + "/../../mission/Mi8_CopilotAI.lua", encoding="utf-8").read()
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

def mission_env(wind=(250, 15), decl=None, rwy_hdg=70, runways=None, status=221):
    m = L.LuaRuntime(unpack_returned_tuples=True)
    m.execute(HARNESS)
    m.execute("ELEV = 100")
    m.execute(SIMPILOT)
    if decl is not None:
        m.execute(f"DECL = {decl}; env.mission = {{theatre = 'Normandy'}}")
    m.execute(airbase_lua(rwy_hdg, runways=runways))
    m.execute(wind_lua(*wind))
    m.execute("trigger.action.setUserFlag('9725', 1)")        # the mod is present
    m.execute(NAV)
    m.execute("runUntil(5)")
    m.execute(ATC_LUA)
    m.execute(f"FIXED_STATUS = {status}")
    # the mod's answer for the divert airfield (part 2 checks the real one)
    m.execute("timer.scheduleFunction(function(_, t) if FIXED_STATUS then trigger.action.setUserFlag('9718', FIXED_STATUS) end; return t + 1 end, nil, timer.getTime() + 0.5)")
    return m

# DCSCrew 1.21: the mod's ATC contact, stood in: ATC_CONTACT(id, kind, name) (newer than the flags), ATC_NONE()
ATC_LUA = '''
function ATC_SEQ() return math.max(trigger.misc.getUserFlag('6743'), type(DCSCREW_ATC) == 'table' and DCSCREW_ATC.seq or 0) + 1 end
function ATC_CONTACT(id, kind, name) DCSCREW_ATC = { seq = ATC_SEQ(), id = id, kind = kind or 'airfield', name = name, t = timer.getTime() } end
function ATC_NONE() DCSCREW_ATC = { seq = ATC_SEQ() } end
ATC_CONTACT(22, 'airfield', 'Kutaisi')
'''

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

def vec_items(m): return items(m, "Copilot", "Nearest", "Vectors Final")

def vec_on(m, rwy="25", contact=True):
    """v0.02: pick the runway under Nearest > Vectors to Final (1.21: after an ATC contact with Kutaisi)"""
    if contact: m.execute("ATC_CONTACT(22, 'airfield', 'Kutaisi')")
    name = [n for n in vec_items(m) if n.startswith("RWY " + rwy)]
    assert name, (rwy, vec_items(m))
    call(m, "Copilot", "Nearest", "Vectors Final", name[0])

def vec_off(m): call(m, "Copilot", "Nearest", "Vectors Final", "Stop Vectors")

def msgs(m): return list(m.eval("MSG").values())

def select_divert(m):
    call(m, "Copilot", "Nearest", "Airfields", [n for n in items(m, "Copilot", "Nearest", "Airfields") if n.startswith("Kutaisi")][0])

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
top = items(m, "Copilot"); print("    Copilot:", top)
check("top level: Nav Updates, Divert, Radio; no Control (removed)", "Nav Updates" in top and "Nearest" in top and "Radio" in top and "Control" not in top)
div = items(m, "Copilot", "Nearest"); print("    Divert:", div)
check("Divert: RWY Length first, then Select Airfield", div[:2] == ["RWY Length", "Airfields"])
check("v0.02: Divert has 'Vectors Final' after Tune Radios", "Vectors Final" in div and div.index("Vectors Final") == div.index("Tune Radios") + 1)
check("  no plain 'Vectors' item", "Vectors" not in div)
print("    Vectors to Final (no airfield):", vec_items(m))
check("  no airfield: 'No Divert Set', 'Stop Vectors'", vec_items(m) == ["No Divert Set", "Stop Vectors"])
check("Divert: DF beacon at divert airfield", "Divert Beacon" in div)
sett = items(m, "Copilot", "Settings"); print("    Settings:", sett)
check("Settings names (Sideslip Calls back; Crew Calls)", sett == ["Units km / NM", "Metric/Imperial", "True / Magnetic", "Sideslip Calls", "Turn Cues", "Threat Calls", "Voice Readouts", "Crew Calls"])
allnames = [v.name for v in m.eval("MENU").values()]
check("no menu item says Toggle", not any("Toggle" in n for n in allnames))
check("no 'Planning' item", not any("Planning" in n for n in allnames))
check("RWY Length: All (incl. helipads, FARPs), 2000 / 4000 ft (airfields)", items(m, "Copilot", "Nearest", "RWY Length") == ["All Sites", "2000 ft RWY", "4000 ft RWY"])
check("Copilot v0.08", m.eval("MI8_COPILOT_LOADED") == "0.08")

print("== 2. Vectors refused without a divert airfield / without an ATC contact (1.21)")
m.execute("MSG = {}"); call(m, "Copilot", "Nearest", "Vectors Final", "No Divert Set")
check("no divert airfield -> message", any("No divert airfield selected" in s for s in msgs(m)))
select_divert(m)
m.execute("runUntil(timer.getTime() + 2)")
print("    Vectors to Final (Kutaisi, wind 250/15):", vec_items(m))
check("v0.02: runways listed, 25 into wind, then Stop Vectors", vec_items(m) == ["RWY 07", "RWY 25 (wind)", "Stop Vectors"])
check("  nothing started by selecting the airfield", not any(s.startswith("Controller:") for s in msgs(m)))
check("flag 9719 = divert airfield id", m.eval("trigger.misc.getUserFlag('9719')") == 22)
def ctrl(m): return [s for s in msgs(m) if s.startswith("Controller:")]
m.execute("ATC_NONE(); FIXED_STATUS = 220; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m, contact=False)
check("no ATC contact, radio not on the ATC frequency -> 'Contact ATC to enable vectors' plus the tuning help, not on",
      any("Copilot: Contact ATC to enable vectors - call Kutaisi inbound; no radio on Kutaisi's ATC frequency - Nearest > Tune Radios sets the R-863 or R-828 to it" in s for s in msgs(m))
      and not ctrl(m))
m.execute("FIXED_STATUS = 221; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m, contact=False)
check("no ATC contact, radio tuned -> 'Contact ATC to enable vectors - call Kutaisi inbound' (no tuning help), not on",
      any(s == "Copilot: Contact ATC to enable vectors - call Kutaisi inbound" for s in msgs(m)) and not ctrl(m))
m.execute("FIXED_STATUS = 229; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m, contact=False)
check("no ATC contact, no ATC frequency known (status 9): refused too (no more 'without the radio check')",
      any(s == "Copilot: Contact ATC to enable vectors - call Kutaisi inbound; no ATC frequency known for Kutaisi" for s in msgs(m)) and not ctrl(m)
      and not any("without the radio check" in s for s in msgs(m)))
m.execute("ATC_CONTACT(30, 'airfield', 'Kobuleti'); MSG = {}"); vec_on(m, contact=False)
check("ATC contact with another field -> 'the ATC contact is with Kobuleti', not on",
      any("Contact ATC to enable vectors - the ATC contact is with Kobuleti" in s for s in msgs(m)) and not ctrl(m))
m.execute("ATC_CONTACT(22, 'airfield', 'Kutaisi'); FIXED_STATUS = 220; runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m, contact=False)
check("ATC contact with Kutaisi, no radio on its frequency: vectors on (the radio no longer gates)",
      ctrl(m) and not any("Contact ATC" in s for s in msgs(m)))
call(m, "Copilot", "Nearest", "Vectors Final", "Stop Vectors"); m.execute("runUntil(timer.getTime() + 2)")
check("Stop Vectors ends the contact: flags 6741 = 0, 6742 = 0, 6743 raised, global cleared",
      m.eval("trigger.misc.getUserFlag('6741')") == 0 and m.eval("trigger.misc.getUserFlag('6742')") == 0
      and m.eval("trigger.misc.getUserFlag('6743')") >= 1 and m.eval("DCSCREW_ATC.id") is None)
m.execute("MSG = {}"); vec_on(m, contact=False)
check("  then vectors again without a new call: 'Contact ATC to enable vectors'", any("Contact ATC to enable vectors" in s for s in msgs(m)) and not ctrl(m))
m.execute("DCSCREW_ATC = nil; trigger.action.setUserFlag('6741', 22); trigger.action.setUserFlag('6742', 1); trigger.action.setUserFlag('6743', 50); MSG = {}")
vec_on(m, contact=False)
check("no global, flags 6741 = 22 (fallback): vectors on", len(ctrl(m)) > 0)
call(m, "Copilot", "Nearest", "Vectors Final", "Stop Vectors"); m.execute("runUntil(timer.getTime() + 2)")
m.execute("DCSCREW_ATC = { seq = 3, id = 22, kind = 'airfield', name = 'Kutaisi' }; trigger.action.setUserFlag('6741', 0); trigger.action.setUserFlag('6743', 60); MSG = {}")
vec_on(m, contact=False)
check("global older than the flags (seq 3 < 60, flags say none): refused", any("Contact ATC to enable vectors" in s for s in msgs(m)) and not ctrl(m))
m.execute("DCSCREW_ATC = { seq = 61, id = -1, kind = 'airfield', name = 'KUTAISI' }; MSG = {}"); vec_on(m, contact=False)
check("id -1 (name not resolved), name 'KUTAISI': matched by name, vectors on", len(ctrl(m)) > 0)
call(m, "Copilot", "Nearest", "Vectors Final", "Stop Vectors"); m.execute("runUntil(timer.getTime() + 2)")
m.execute("DCSCREW_ATC = { seq = 70, id = -1, kind = 'carrier', name = 'Marshal' }; MSG = {}"); vec_on(m, contact=False)
check("carrier contact (Marshal, id -1) does not count for an airfield", any("Contact ATC to enable vectors - the ATC contact is with Marshal" in s for s in msgs(m)) and not ctrl(m))
m.execute("ATC_CONTACT(22, 'airfield', 'Kutaisi'); FIXED_STATUS = 221; runUntil(timer.getTime() + 2)")

# expose VEC.on for the flight loop (CREW_TEXT is local to the chunk; the menu closure reaches it)
def expose(m):
    m.execute("""
      local fn = find(find(find(find(nil,'Copilot').id,'Nearest').id,'Vectors Final').id,'Stop Vectors').cmd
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
check("QFE in inches, hPa and mmHg in brackets, no millibars", first and re.search(r"QFE 29\.91 inches \(1013 hPa, 760 mmHg\)", first[0]) and "millibars" not in first[0])
QFE_UNITS_LUA = """
  local i = 1
  while true do
    local n, v = debug.getupvalue(CT.VEC.start, i); if not n then break end
    if n == 'UNITS' then UNITS_T = v end; i = i + 1
  end"""
# the intro is cleared once spoken: keep its pieces (V.start calls V.service through the table)
m.execute("""local s0 = CT.VEC.service
  CT.VEC.service = function(...) if CT.VEC.intro then LAST_INTRO = CT.VEC.intro.pieces end; return s0(...) end""")
def qfe_pieces(m):
    p = list(m.eval("LAST_INTRO or {}").values())
    return p[p.index("atc_qfe") + 1:] if "atc_qfe" in p else None
m.execute("MSG = {}"); vec_off(m); m.execute("MSG = {}"); vec_on(m)   # again, with the pieces kept
QFE_ALWAYS_MM = True      # v1.23: the Mi-8 speaks the QFE in mmHg whatever the setting
INCHES, MM = ["atc_2", "atc_9", "atc_9", "atc_1"], ["atc_7", "atc_6", "atc_0", "atc_millimetres"]
if QFE_ALWAYS_MM:
    check("v1.23: QFE spoken in mmHg (always in this aircraft): seven six zero millimetres", qfe_pieces(m) == MM)
else:
    check("v1.23: Imperial (default): QFE spoken in inches, four digits, no millimetres", qfe_pieces(m) == INCHES)
    m.execute(QFE_UNITS_LUA)
    check("v1.23: UNITS reachable for the test", m.eval("UNITS_T ~= nil"))
    m.execute("MSG = {}"); vec_off(m); m.execute("UNITS_T.set('metric'); MSG = {}"); vec_on(m)
    first_m = [s for s in msgs(m) if s.startswith("Controller:")]
    print("    ", first_m[:1])
    check("v1.23: Metric: same text line (inches, hPa, mmHg)", first_m and re.search(r"QFE 29\.91 inches \(1013 hPa, 760 mmHg\)", first_m[0]))
    check("v1.23: Metric: QFE spoken in mmHg: seven six zero millimetres", qfe_pieces(m) == MM)
    m.execute("MSG = {}"); vec_off(m); m.execute("UNITS_T.set('imperial'); MSG = {}"); vec_on(m)
    check("v1.23: back to Imperial: inches again", qfe_pieces(m) == INCHES)
check("intro carries the first heading", first and re.search(r"(Fly|Turn (left|right)) heading \d{3}", first[0]))
m.execute("MSG = {}"); vec_off(m)
check("Stop Vectors: Vectors discontinued", any("Controller: Vectors discontinued" in s for s in msgs(m)) and m.eval("CT.VEC.on") == False)
m.execute("MSG = {}"); vec_on(m, "07")
first = [s for s in msgs(m) if s.startswith("Controller:")]
check("v0.02: runway 07 picked against the wind: vectors for runway 07", m.eval("CT.VEC.on") == True and first and "runway 07" in first[0])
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

print("== 7. Stops: ATC contact ended, divert changed, landed")
m = mission_env()
m.execute("function CREW_TEXT_VEC_ON() return true end")
select_divert(m); m.execute("runUntil(timer.getTime() + 2)"); expose(m)
m.execute("SIMP.x = 60000; MSG = {}"); vec_on(m)
m.execute("FIXED_STATUS = 220; runUntil(timer.getTime() + 8)")
check("1.21: radio retuned away (9718 = 220) for 8 s: vectors stay on (no radio check)", m.eval("CT.VEC.on") == True)
m.execute("ATC_NONE(); runUntil(timer.getTime() + 4)")
check("contact ended (abort inbound / landing / cancel in the mod) 4 s: vectors stay on", m.eval("CT.VEC.on") == True)
m.execute("runUntil(timer.getTime() + 4)")
check("contact ended > 5 s: stopped", m.eval("CT.VEC.on") == False and any("vectors stopped - no ATC contact with Kutaisi" in s for s in msgs(m)))
m.execute("ATC_CONTACT(22, 'airfield', 'Kutaisi'); MSG = {}"); vec_on(m, contact=False)
check("new contact: on again", m.eval("CT.VEC.on") == True)
m.execute("ATC_CONTACT(30, 'airfield', 'Kobuleti'); runUntil(timer.getTime() + 8)")
check("inbound call elsewhere (contact now Kobuleti) > 5 s: stopped", m.eval("CT.VEC.on") == False)
m.execute("MSG = {}"); vec_on(m)
m.execute("ATC_NONE(); runUntil(timer.getTime() + 2); ATC_CONTACT(22, 'airfield', 'Kutaisi'); runUntil(timer.getTime() + 8)")
check("contact gone 2 s and back: vectors stay on", m.eval("CT.VEC.on") == True)
m.execute("MSG = {}; CT.RADIO.divert = {id = 23, name = 'Other'}; runUntil(timer.getTime() + 2)")
check("divert changed: discontinued", m.eval("CT.VEC.on") == False and any("Vectors discontinued (divert airfield changed)" in s for s in msgs(m)))
select_divert(m); m.execute("runUntil(timer.getTime() + 2); MSG = {}"); vec_on(m)
m.execute("PLAYER.inAir = function() return false end; runUntil(timer.getTime() + 2)")
check("on the ground: stopped", m.eval("CT.VEC.on") == False and any("vectors stopped - on the ground" in s for s in msgs(m)))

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
m.execute("PLAYER.inAir = function() return true end")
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
check("divert mark listed: DCT Marker > NEAREST", items(m, "Copilot", "DCT Marker").count("NEAREST") == 1)
m.execute("SIMP.x = 60000; MSG = {}"); vec_on(m)
r = ref(m)
check("vectors on (mark events fired): reference kept, at the threshold", r and abs(r[0] - thr[0]) < 1 and r[2] == "Nearest RWY 25")
check("  no 'marker removed' / 'marker set' messages from the move", not any("marker removed" in x or "marker set" in x for x in msgs(m)))
sel = items(m, "Copilot", "DCT Marker")
print("    DCT Marker:", sel)
check("  'Nearest RWY 25' listed once as NEAREST", sel.count("NEAREST") == 1)
m.execute("MSG = {}"); call(m, "Copilot", "DCT Marker", "NEAREST")
r = ref(m)
check("  selecting it: the threshold, same reference as vectors", r and abs(r[0] - thr[0]) < 1 and any("Selected NEAREST marker" in x for x in msgs(m))
      and m.eval("AM() == CT.VEC.ref.marker"))
m.execute("runUntil(timer.getTime() + 5)")
check("  no repeated mark moves while on", sum(1 for x in m.eval("MARKS").values() if x.op == "add") == 2)
m.execute("MSG = {}"); vec_off(m)
r = ref(m)
check("discontinued: back at the airfield, still listed once as NEAREST", r and abs(r[0] - FIELD[0]) < 1 and r[2] == "Nearest"
      and items(m, "Copilot", "DCT Marker").count("NEAREST") == 1)
m.execute("""fire({id = world.event.S_EVENT_MARK_ADDED, idx = 4711, text = 'Nearest strip', pos = {x = 1000, y = 0, z = 2000}, coalition = 2})""")
check("any mark starting 'Nearest' (not the player's): listed as NEAREST", items(m, "Copilot", "DCT Marker").count("NEAREST") == 2)

print("== 8. With the mod: radio check and the controller's voice")
ok_before = ok_all
exec(open(HERE + "/radio_stub.py", encoding="utf-8").read())   # stub radios, env(), msgs(), logs(); resets ok_all
root = make_root({n: 0.5 for n in ['atc_vectors.ogg', 'atc_qfe.ogg', 'atc_millibars.ogg', 'atc_millimetres.ogg', 'atc_turn_left.ogg', 'atc_turn_right.ogg',
                                   'atc_fly_heading.ogg', 'atc_off.ogg', 'atc_descend.ogg'] + ['atc_%d.ogg' % i for i in range(10)]})
install_radio_stub(root)
hook, mission = env()
mission.execute(airbase_lua(70) + "atmosphere.getWind = function() return {x=0, y=0, z=0} end")
mission.execute("MSG = {}")
mission.execute("""function VECPICK(div, prefix)
  local vf = find(div, 'Vectors Final').id
  for _, c in pairs(children(vf)) do if c.name:sub(1, #prefix) == prefix then return c.cmd() end end
  error('no menu item ' .. prefix)
end""")
nav = mission.eval("find(nil, 'Copilot')").id
div = mission.eval(f"find({nav}, 'Nearest')").id
sel = mission.eval(f"find({div}, 'Airfields')").id
mission.execute(f"find({sel}, 'Refresh List').cmd()")
kut = [c for c in mission.eval(f"children({sel})").values() if c.name.startswith("Kutaisi")][0]
kut.cmd()
hook.execute("frames(3)")
check("mod answers 9718 = 220 (no radio on Kutaisi's frequencies)", mission.eval("trigger.misc.getUserFlag('9718')") == 220)
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
check("1.21: refused without an ATC contact, with the tuning help", any("Contact ATC to enable vectors - call Kutaisi inbound; no radio on Kutaisi" in s for s in msgs(mission)))
tune = mission.eval(f"find({div}, 'Tune Radios')").id
mission.execute(f"find({tune}, 'VHF ATC (R-863)').cmd()"); hook.execute("frames(12)")
print("    radio calls:", radio_calls(hook), "; 9718 =", mission.eval("trigger.misc.getUserFlag('9718')"))
check("Tune Radios > VHF ATC (R-863) Freq -> radio.tuneAirfield('VHF', 22, 'Kutaisi')", "af|VHF|22|Kutaisi" in radio_calls(hook))
check("R-863 on Kutaisi -> 9718 = 221", mission.eval("trigger.misc.getUserFlag('9718')") == 221)
check("hook logged the status", any("vectors: airfield 22 radio status 1" in l for l in hook.eval("LOG").values()))
mission.execute(f"find({tune}, 'UHF ATC (R-863)').cmd()"); hook.execute("frames(12)")
check("R-863 retuned to the UHF frequency (one set) -> 9718 = 222", mission.eval("trigger.misc.getUserFlag('9718')") == 222)
hook.execute("RADIO_STUB.FREQ.VHF = 121500000; RADIO_STUB.FREQ.UHF = 243000000"); mission.execute(f"find({tune}, 'FM ATC (R-828)').cmd()"); hook.execute("frames(12)")
check("R-828 alone -> 9718 = 224", mission.eval("trigger.misc.getUserFlag('9718')") == 224)
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
hook.execute("frames(3)")
check("1.21: still refused with a radio on the frequency but no ATC contact", any(s == "Copilot: Contact ATC to enable vectors - call Kutaisi inbound" for s in msgs(mission))
      and not any(s.startswith("Controller:") for s in msgs(mission)))
mission.execute("DCSCREW_ATC = { seq = 1000, id = 22, kind = 'airfield', name = 'Kutaisi', t = 0 }")
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
hook.execute("frames(3)")
check("ATC contact with Kutaisi (R-828 on it): vectors start", any(s.startswith("Controller: Vectors for a three mile final") for s in msgs(mission)))
hook.execute("RADIO_STUB.FREQ.FM = 30000000; frames(8)")
check("FM retuned elsewhere: 9718 = 220, vectors stay on (ATC contact, no radio check)", mission.eval("trigger.misc.getUserFlag('9718')") == 220
      and not any("vectors stopped" in s for s in msgs(mission)))
mission.execute(f"VECPICK({div}, 'Stop Vectors')"); hook.execute("frames(3)")
check("Stop Vectors ends the ATC contact (flag 6741 = 0)", mission.eval("trigger.misc.getUserFlag('6741')") == 0 and mission.eval("DCSCREW_ATC.id") is None)
# Nohf (id 24): no VHF/UHF/FM frequency known -> 9
expose(mission)
mission.execute("CT.RADIO.divert.id = 24"); hook.execute("frames(2.5)")
check("airfield without VHF/UHF/FM frequencies -> 24*10+9", mission.eval("trigger.misc.getUserFlag('9718')") == 249)
mission.execute("CT.RADIO.divert.id = 22"); hook.execute("RADIO_STUB.FREQ.VHF = 134000000; frames(2.5)")
check("back on Kutaisi, R-863 on it -> 221", mission.eval("trigger.misc.getUserFlag('9718')") == 221)
hook.execute("PLAYED = {}")
mission.execute("DCSCREW_ATC = { seq = 2000, id = 22, kind = 'airfield', name = 'Kutaisi', t = 0 }")
mission.execute(f"MSG = {{}}; VECPICK({div}, 'RWY 25')")
hook.execute("frames(12)")
played = [p.name for p in hook.eval("PLAYED").values()]
print("    played:", played)
intro = [s for s in msgs(mission) if s.startswith("Controller:")]
print("    ", intro[:1])
check("intro spoken: atc_vectors, runway digits, QFE four digits (inches), no millibars, then the heading",
      played[:1] == ["atc_vectors.ogg"] and "atc_qfe.ogg" in played and "atc_millibars.ogg" not in played
      and any(p in played for p in ["atc_turn_left.ogg", "atc_turn_right.ogg", "atc_fly_heading.ogg"]))
num = re.search(r"runway (\d\d)", intro[0]).group(1) if intro else "??"
check(f"runway digits spoken ({num})", played[1:3] == [f"atc_{num[0]}.ogg", f"atc_{num[1]}.ogg"])
q = re.search(r"QFE (\d\d)\.(\d\d) inches", intro[0]) if intro else None
qi = played.index("atc_qfe.ogg") if "atc_qfe.ogg" in played else -1
qm = re.search(r"QFE \d\d\.\d\d inches \(\d+ hPa, (\d{3}) mmHg\)", intro[0]) if intro else None
if QFE_ALWAYS_MM:   # v1.23
    check("QFE mmHg digits + millimetres spoken as in the text (%s)" % (qm.group(0) if qm else "?"), qm and qi >= 0
          and played[qi + 1:qi + 5] == ["atc_%s.ogg" % ch for ch in qm.group(1)] + ["atc_millimetres.ogg"])
else:
    check("QFE digits spoken as in the text (%s)" % (q.group(0) if q else "?"), q and qi >= 0
          and played[qi + 1:qi + 5] == ["atc_%s.ogg" % ch for ch in q.group(1) + q.group(2)]
          and "atc_millimetres.ogg" not in played)
    check("v1.23: the text has the mmHg too (%s)" % (qm.group(0) if qm else "?"), qm is not None)
hook.execute("PLAYED = {}")
mission.execute(f"VECPICK({div}, 'Stop Vectors')")
hook.execute("frames(3)")
check("off: atc_off spoken", [p.name for p in hook.eval("PLAYED").values()] == ["atc_off.ogg"])

ok_all = ok_all and ok_before
print("\nALL PASS" if ok_all else "\nSOME FAILED")
