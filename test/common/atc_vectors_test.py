# DCSCrew v1.21 offline test: Common\ATC\ATCVectors.lua - Divert list and vectors to a three-mile
# final for any aircraft (items 4 and 5), gated by the ATC contact (item 6, hook_dev's tracker).
# Two Lua states: the hook (the module, its ctx stand-ins) and a "server" state with DCS
# mission-API stand-ins (coalition, Airbase, world, coord, atmosphere, land) reached only
# through ctx.inServer, as net.dostring_in("server") would. A simple pilot flies the last
# heading the controller gave (rate one) and descends / climbs when told. Stand-ins only,
# not DCS: what the real "server" state offers is ASSUMED (see ATCVectors.lua).
import math, os, re, lupa.lua51 as L
from env import check, done, tree, make_root, Env

MOD = os.path.join(tree.SRC, "Common", "ATC", "ATCVectors.lua")
SOUNDS = os.path.join(tree.SRC, "Common", "Sounds")
NM = 1852.0
DECL = 6.0                      # Caucasus fallback (no magvar module offline)

SERVER = r'''
Airbase = { Category = { AIRDROME = 0, HELIPAD = 1, SHIP = 2 } }
local function mk(t)
  local ab = {}
  function ab:getID() return t.id end
  function ab:getName() return t.name end
  function ab:getTypeName() return t.type end
  function ab:getCoalition() return t.coa end
  function ab:getDesc() return { category = t.cat } end
  function ab:getPoint() return { x = t.x, y = t.y or 0, z = t.z } end
  function ab:getPosition()
    local h = math.rad(t.hdg or 0)
    return { p = ab:getPoint(), x = { x = math.cos(h), y = 0, z = math.sin(h) } }
  end
  function ab:getRunways() return t.rws or {} end
  ab.t = t
  return ab
end
SITES = {}
function addSite(t) local ab = mk(t); SITES[#SITES + 1] = ab; return ab end
coalition = { getAirbases = function(s) local o = {} for _, ab in ipairs(SITES) do if ab.t.coa == s then o[#o + 1] = ab end end return o end,
              getPlayers = function() return {} end }
Airbase.getByName = function(n) for _, ab in ipairs(SITES) do if ab.t.name == n then return ab end end end
-- the pilot
SIMP = { x = 0, y = 2438, z = 0, hdg = 0, tas = 120, air = true, cmd = nil, alt = nil, wind = { x = 0, z = 0 } }
local function vel() local h = math.rad(SIMP.hdg) return { x = SIMP.tas * math.cos(h) + SIMP.wind.x, y = 0, z = SIMP.tas * math.sin(h) + SIMP.wind.z } end
PLAYER = { isExist = function() return true end, getPoint = function() return { x = SIMP.x, y = SIMP.y, z = SIMP.z } end,
  getVelocity = function() return vel() end, inAir = function() return SIMP.air end, getCoalition = function() return 2 end,
  getTypeName = function() return "F-16C_50" end, getGroup = function() return { getName = function() return "Viper, 1" end } end,
  getPosition = function() local h = math.rad(SIMP.hdg) return { x = { x = math.cos(h), y = 0, z = math.sin(h) } } end }
NOPLAYER = false
world = { getPlayer = function() if NOPLAYER then return nil end return PLAYER end }
coord = { LOtoLL = function(p) return 42 + p.x / 111000, 41 + p.z / 82000 end,
          LLtoLO = function(lat, lon) return { x = (lat - 42) * 111000, y = 0, z = (lon - 41) * 82000 } end }
land = { getHeight = function() return 100 end }
WIND = { x = 0, y = 0, z = 0 }
atmosphere = { getWind = function() return WIND end, getTemperatureAndPressure = function() return 288, 100000 end }
function step(dt)
  if SIMP.cmd then
    local want = (SIMP.cmd + DECL) % 360
    local d = (want - SIMP.hdg) % 360; if d > 180 then d = d - 360 end
    local r = 3 * dt
    if math.abs(d) <= r then SIMP.hdg = want else SIMP.hdg = (SIMP.hdg + (d > 0 and r or -r)) % 360 end
  end
  if SIMP.alt then
    local dy = SIMP.alt - SIMP.y; local r = 7.62 * dt   -- 1,500 ft/min
    if math.abs(dy) <= r then SIMP.y = SIMP.alt else SIMP.y = SIMP.y + (dy > 0 and r or -r) end
  end
  local v = vel(); SIMP.x = SIMP.x + v.x * dt; SIMP.z = SIMP.z + v.z * dt
end
'''

HOOK = r'''
T = 0; OWN = true; INMISSION = true; CONTACT = nil; SERVER_OK = true; UNITS_MODE = "imperial"; UNIT_TYPE = "F-16C_50"
OUT, QUEUED, LOGS = {}, {}, {}
CTX = {
  log = function(m) LOGS[#LOGS + 1] = m end,
  now = function() return T end, modelTime = function() return T end,
  inServer = function(code) if not SERVER_OK then return nil end return py_server(code) end,
  outText = function(m) OUT[#OUT + 1] = m end,
  enqueueList = function(names) QUEUED[#QUEUED + 1] = names end,
  atcContact = function() return CONTACT end,
  atcClear = function(why) CLEARED = why; CONTACT = nil end,
  isOwn = function() return OWN end, inMission = function() return INMISSION end,
  getMission = function() return { mission = { theatre = "Caucasus", date = { Year = 2005, Month = 6 }, start_time = 3600 * 10 } } end,
  playerUnit = function() return "1001" end,
  units = function() return UNITS_MODE end, unitType = function() return UNIT_TYPE end,   -- v1.23
}
E = dofile(MODPATH)(CTX)
'''


class World:
    def __init__(self):
        self.s = L.LuaRuntime(unpack_returned_tuples=True)
        self.s.execute(f"DECL = {DECL}")
        self.s.execute(SERVER)
        self.calls = []
        self.errors = []
        self.h = L.LuaRuntime(unpack_returned_tuples=True)
        self.h.globals().py_server = self.server
        self.h.globals().MODPATH = MOD
        self.h.execute(HOOK)

    def server(self, code):
        self.calls.append(code)
        try:
            f = self.s.eval("loadstring")(code)
            if f is None:
                self.errors.append(("compile", code[:200])); return None
            return f()
        except Exception as e:
            self.errors.append((str(e), code[:200])); return None

    def site(self, lua):
        self.s.execute(f"addSite({lua})")

    def wind(self, from_deg, kt):
        v = kt / 1.943844; to = math.radians(from_deg + 180)
        self.s.execute(f"WIND = {{x={v*math.cos(to)!r}, y=0, z={v*math.sin(to)!r}}}; SIMP.wind = {{x=WIND.x, z=WIND.z}}")

    def at(self, x, z, alt_ft=8000, hdg=0):
        self.s.execute(f"SIMP.x, SIMP.z, SIMP.y, SIMP.hdg, SIMP.cmd, SIMP.alt = {x}, {z}, {alt_ft*0.3048}, {hdg}, nil, nil")

    def contact(self, lua):
        self.h.execute(f"CONTACT = {lua}")

    def dests(self, n=10):
        r = self.h.eval(f"E.destinations({n})")
        return [dict(t) for t in r.values()] if r else []

    def said(self):
        return list(self.h.eval("E.said").values())

    def fly(self, limit_s=3600):
        """run the pilot and E.frame() at 2 Hz until vectors end; returns the time flown"""
        t0 = self.h.eval("T")
        while self.h.eval("T") - t0 < limit_s and self.h.eval("E.active() ~= nil"):
            last = self.h.eval("E.lastSaid") or ""
            m = re.search(r"[Hh]eading (\d\d\d)", last)
            if m: self.s.execute(f"SIMP.cmd = {int(m.group(1)) % 360}")
            if "Descend to 1,000" in last or "Climb to 1,000" in last:
                self.s.execute("SIMP.alt = 100 + 1000 * 0.3048")
            self.s.execute("step(0.5)")
            self.h.execute("T = T + 0.5; E.frame()")
        return self.h.eval("T") - t0


FIELD = (20000.0, 0.0)
def airfield(name="Kobuleti", ident=24, coa=2, x=FIELD[0], z=FIELD[1], hdg=70, length=2400, rws=None):
    rws = rws or [(hdg, length)]
    r = ",".join(f"{{course={-math.radians(h)!r}, length={l}, position={{x={x}, y=0, z={z}}}}}" for h, l in rws)
    return f"{{id={ident}, name={name!r}, type={name!r}, coa={coa}, cat=0, x={x}, y=18, z={z}, rws={{{r}}}}}"

def standard():
    w = World()
    w.site(airfield())                                                     # 20 km north
    w.site(airfield("Batumi", 22, 2, -30000.0, 10000.0, 130, 2500))
    w.site(airfield("Senaki-Kolkhi", 23, 1, 5000.0, 2000.0))               # red: not listed
    w.site("{id=101, name='FARP London', type='FARP', coa=2, cat=1, x=3000, y=0, z=3000}")
    w.site("{id=102, name='CVN-71 Theodore Roosevelt', type='CVN_71', coa=0, cat=2, x=-60000, y=20, z=-40000, hdg=353}")
    w.site("{id=103, name='Perry', type='PERRY', coa=2, cat=2, x=-50000, y=10, z=-30000, hdg=90}")
    w.at(0, 0)
    return w


# ---- availability ----
w = standard()
check("available in single player", w.h.eval("E.available()")[0] is True)
w.h.execute("OWN = false")
ok, why = w.h.eval("E.available()")
check("not available on someone else's server, says why", ok is False and "own server" in why)
check("someone else's server: no destinations", w.h.eval("E.destinations(5)") == (None, why) or w.dests() == [])
w = standard(); w.h.execute("SERVER_OK = false")
ok, why = w.h.eval("E.available()")
check("no 'server' access: not available, says why", ok is False and "server" in why)
w = standard(); w.h.execute("INMISSION = false")
check("not in a mission: not available", w.h.eval("E.available()")[0] is False)

# ---- destination list (shared by Divert and Request vectors) ----
w = standard()
d = w.dests()
names = [x["name"] for x in d]
check("server code ran without errors " + str(w.errors[:1]), not w.errors)
check("list nearest first", [x["distNm"] for x in d] == sorted(x["distNm"] for x in d))
check("enemy airfield not listed", "Senaki-Kolkhi" not in names)
check("own airfields, own FARP, neutral carrier and own ship listed",
      all(n in names for n in ["Kobuleti", "Batumi", "FARP London", "CVN-71 Theodore Roosevelt", "Perry"]))
kinds = {x["name"]: x["kind"] for x in d}
check("kinds airfield / farp / carrier / ship", kinds["Kobuleti"] == "airfield" and kinds["FARP London"] == "farp"
      and kinds["CVN-71 Theodore Roosevelt"] == "carrier" and kinds["Perry"] == "ship")
kob = [x for x in d if x["name"] == "Kobuleti"][0]
check("distance and magnetic bearing (grid 000 - 6 E = 354)", abs(kob["distNm"] - 20000 / NM) < 0.01 and abs(kob["brg"] - 354) < 0.5)
check("no contact: atc false everywhere", not any(x["atc"] for x in d))
check("max respected", len(w.dests(2)) == 2)
check("ids are strings (names, stable per mission)", all(isinstance(x["id"], str) for x in d))

# ---- runway list ----
w.wind(250, 15)
rw = [dict(r) for r in w.h.eval("E.runways('Kobuleti')").values()]
check("runway names magnetic (grid 070 / 250, 6 E -> 06 / 24)", [r["name"] for r in rw] == ["06", "24"])
check("runway most into wind marked", [r["name"] for r in rw if r.get("wind")] == ["24"])
check("runway hdg magnetic", abs(rw[0]["hdg"] - 64) < 0.5)
check("FARP: no runway pick", len(w.h.eval("E.runways('FARP London')")) == 0)
check("carrier: no runway pick", len(w.h.eval("E.runways('CVN-71 Theodore Roosevelt')")) == 0)
w2 = World(); w2.site(airfield(rws=[(70, 2400), (70, 1200)])); w2.at(0, 0); w2.dests()
names2 = [r.name for r in w2.h.eval("E.runways('Kobuleti')").values()]
check("parallel runways get their length: " + str(names2), names2 == ["06 7900ft", "06 3900ft", "24 7900ft", "24 3900ft"])

# ---- the gate ----
w = standard(); w.dests()
ok, msg = w.h.eval("E.request('Kobuleti', '24')")
check("no contact: 'Contact ATC to enable vectors'", ok is False and msg == "Contact ATC to enable vectors")
check("no contact: nothing said", w.said() == [] and w.h.eval("E.active()") is None)
w.contact("{id = 22, kind = 'airfield', field = 'Batumi', time = 1}")
ok, msg = w.h.eval("E.request('Kobuleti', '24')")
check("contact with another field: no vectors", ok is False and msg == "Contact ATC to enable vectors")
check("contact marks its own destination atc=true", {x["name"]: x["atc"] for x in w.dests()} ["Batumi"] is True)
w.contact("{id = 24, kind = 'airfield', field = 'Kobuleti', time = 1}")
check("FARP without its own contact: no vectors", w.h.eval("E.request('FARP London')")[1] == "Contact ATC to enable vectors")
check("ship without ATC: no vectors", w.h.eval("E.request('Perry')")[1] == "Contact ATC to enable vectors")
check("Kobuleti contact (id): atc true only there", [x["name"] for x in w.dests() if x["atc"]] == ["Kobuleti"])
w.contact("{id = -1, kind = 'airfield', field = 'kobuleti', raw = 'kobuleti', time = 1}")
check("unresolved contact (id -1): name match fallback", w.h.eval("E.contactFor(E.V.site or {name='Kobuleti', kind='airfield'})") is True)
check("name match: Senaki vs Senaki-Kolkhi", w.h.eval("E.nameMatch('Senaki', 'Senaki-Kolkhi')") is True)
check("name match: no false match Batumi / Kobuleti", w.h.eval("E.nameMatch('Batumi', 'Kobuleti')") is False)
check("name match: UTF-8 names compared as bytes", w.h.eval("E.nameMatch('Кобулети', 'Кобулети')") is True)
w.contact("{id = -1, kind = 'carrier', field = 'Marshal', time = 1}")
check("v1.54 Marshal / ship contact without a ship id: every ship airbase can still be picked (the pick binds it)",
      sorted(x["name"] for x in w.dests() if x["atc"]) == ["CVN-71 Theodore Roosevelt", "Perry"])
w.contact("{id = 102, kind = 'carrier', field = 'CVN-71 Theodore Roosevelt', time = 1}")
check("Marshal contact with the ship id: that carrier", [x["name"] for x in w.dests() if x["atc"]] == ["CVN-71 Theodore Roosevelt"])

# ---- on the ground ----
w = standard(); w.dests(); w.contact("{id = 24, kind = 'airfield', field = 'Kobuleti', time = 1}")
w.s.execute("SIMP.air = false")
ok, msg = w.h.eval("E.request('Kobuleti', '24')")
check("on the ground: no vectors", ok is False and "air" in msg)

# ---- a full approach: 25 nm south-west, 8000 ft, runway 24 into wind ----
def approach(start_brg, dist_nm, hdg, rwy="24", alt=8000, wind=(250, 15)):
    w = standard(); w.wind(*wind)
    x = FIELD[0] + dist_nm * NM * math.cos(math.radians(start_brg)); z = FIELD[1] + dist_nm * NM * math.sin(math.radians(start_brg))
    w.at(x, z, alt, hdg); w.dests()
    w.contact("{id = 24, kind = 'airfield', field = 'Kobuleti', time = 1}")
    ok, msg = w.h.eval(f"E.request('Kobuleti', {rwy!r})")
    return w, ok, msg

w, ok, msg = approach(200, 25, 30)
check("request with contact: ok " + str(msg), ok is True and "Kobuleti" in msg and "runway 24" in msg)
act = w.h.eval("E.active()")
check("active() names the field and runway", act is not None and act.name == "Kobuleti" and act.runway == "24" and act.id == "Kobuleti")
first = w.said()[0]
check("intro: vectors, runway, QFE in inches, hPa and mmHg (v1.23): " + first,
      first.startswith("Vectors for a three mile final, runway 24, QFE 29.53 inches (1000 hPa, 750 mmHg)") and "heading" in first)
check("first queued line: atc_vectors, runway digits, pause, QFE digits (Imperial: inches 2953)",
      list(w.h.eval("QUEUED[1]").values())[:8] == ["atc_vectors.ogg", "atc_2.ogg", "atc_4.ogg", "atc_qfe.ogg", "atc_2.ogg", "atc_9.ogg", "atc_5.ogg", "atc_3.ogg"]
      and w.h.eval("QUEUED[1].pause[3]") is True and "atc_millimetres.ogg" not in list(w.h.eval("QUEUED[1]").values()))
check("controller text on screen", w.h.eval("OUT[1]").startswith("Controller: Vectors for a three mile final"))
check("status line", (w.h.eval("E.status()") or "").startswith("Vectors: Kobuleti rwy 24, heading"))
secs = w.fly()
s = w.said()
check("vectors complete: " + s[-1], s[-1] == "Three miles final, runway 24. Vectors complete.")
check("active() nil when complete (map comes back)", w.h.eval("E.active()") is None)
check("descend call given", any("Descend to 1,000 feet" in x for x in s))
# where the aircraft is: about three miles out on the extended centreline of grid 250
px, pz = w.s.eval("SIMP.x"), w.s.eval("SIMP.z")
h = math.radians(250); ux, uz = math.cos(h), math.sin(h); tx, tz = FIELD[0] - ux * 1200, FIELD[1] - uz * 1200
a = -((px - tx) * ux + (pz - tz) * uz) / NM; c = ((pz - tz) * ux - (px - tx) * uz) / NM
check(f"at the gate: {a:.1f} nm out, {c:.2f} nm off", 2.0 <= a <= 3.05 and abs(c) <= 1)
check(f"at about 1,000 ft QFE ({w.s.eval('SIMP.y') / 0.3048 - 328:.0f})", abs(w.s.eval("SIMP.y") / 0.3048 - 100 / 0.3048 - 1000) < 400)
check(f"in reasonable time ({secs:.0f} s)", secs < 1500)
missing = sorted({n for q in w.h.eval("QUEUED").values() for n in q.values() if isinstance(n, str)
                  and not os.path.isfile(os.path.join(SOUNDS, n))})
check("every clip played is in Common\\Sounds " + str(missing), not missing)
check("pad clips copied to Common\\Sounds (+ volume copies)",
      all(os.path.isfile(os.path.join(SOUNDS, d, f)) for d in ["", "vol20", "vol40", "vol60", "vol80"] for f in ["atc_vectors_pad.ogg", "atc_final_pad.ogg"]))
check("server code ran without errors " + str(w.errors[:1]), not w.errors)
check("service throttled to about 1 Hz (server calls)", len(w.calls) < secs * 1.2 + 20)

print("== v1.23: QFE in mmHg (text always; spoken with Metric, and always in a Mi-8)")
w = standard()
def qparts(hpa, mm):
    p, t, i, m = w.h.eval(f"E.V.qfeParts({hpa}, {'true' if mm else 'false'})")
    return list(p.values()), t, i, m
p, t, i, m = qparts(1013, False)
check("qfeParts(1013, inches): 2991, text 29.91 inches (1013 hPa, 760 mmHg)", p == ["atc_2", "atc_9", "atc_9", "atc_1"] and t == "29.91 inches (1013 hPa, 760 mmHg)" and (i, m) == (2991, 760))
p, t, i, m = qparts(1013, True)
check("qfeParts(1013, mm): seven six zero millimetres", p == ["atc_7", "atc_6", "atc_0", "atc_millimetres"] and t == "29.91 inches (1013 hPa, 760 mmHg)")
check("mmHg = hPa x 0.750062 rounded: 1000 -> 750, 995 -> 746, 1030 -> 773, 980 -> 735",
      [qparts(h, True)[3] for h in (1000, 995, 1030, 980)] == [750, 746, 773, 735])
check("three mmHg digits for low pressure (900 hPa -> 675)", qparts(900, True)[0] == ["atc_6", "atc_7", "atc_5", "atc_millimetres"])
def inmm(units, utype):
    w.h.execute(f"UNITS_MODE = {units!r}; UNIT_TYPE = {utype!r}" if utype else f"UNITS_MODE = {units!r}; UNIT_TYPE = nil")
    return w.h.eval("E.qfeInMm()")
check("spoken unit: Imperial F-16 -> inches", inmm("imperial", "F-16C_50") is False)
check("spoken unit: Metric F-16 -> mmHg", inmm("metric", "F-16C_50") is True)
check("spoken unit: Mi-8MT, Imperial setting -> mmHg (always in the Mi-8)", inmm("imperial", "Mi-8MT") is True)
check("spoken unit: Mi-8MTV2 / mi-8 (any case) -> mmHg", inmm("imperial", "Mi-8MTV2") is True and inmm("imperial", "mi-8mt") is True)
check("spoken unit: Mi-24P is not a Mi-8 -> inches", inmm("imperial", "Mi-24P") is False)
check("spoken unit: no type known, Imperial -> inches", inmm("imperial", None) is False)
w.h.execute("CTX_UNITS, CTX.units, CTX.unitType = CTX.units, nil, nil")
check("spoken unit: ctx without units/unitType -> inches (old behaviour)", w.h.eval("E.qfeInMm()") is False)
w.h.execute("CTX.units = function() error('boom') end")
check("spoken unit: ctx.units error -> inches, no error", w.h.eval("E.qfeInMm()") is False)
w.h.execute("CTX.units = CTX_UNITS; CTX.unitType = function() return UNIT_TYPE end")

def approach_mm(units, utype):
    global UNITS_SET
    w = standard(); w.wind(250, 15)
    w.h.execute(f"UNITS_MODE = {units!r}; UNIT_TYPE = {utype!r}")
    x = FIELD[0] + 25 * NM * math.cos(math.radians(200)); z = FIELD[1] + 25 * NM * math.sin(math.radians(200))
    w.at(x, z, 8000, 30); w.dests()
    w.contact("{id = 24, kind = 'airfield', field = 'Kobuleti', time = 1}")
    ok, msg = w.h.eval("E.request('Kobuleti', '24')")
    return w, ok
w, ok = approach_mm("metric", "A-10A")
q = list(w.h.eval("QUEUED[1]").values())
check("Metric A-10A: intro text unchanged (inches, hPa, mmHg): " + w.said()[0],
      ok is True and w.said()[0].startswith("Vectors for a three mile final, runway 24, QFE 29.53 inches (1000 hPa, 750 mmHg)"))
check("Metric A-10A: spoken QFE seven five zero millimetres " + str(q[3:8]),
      q[:8] == ["atc_vectors.ogg", "atc_2.ogg", "atc_4.ogg", "atc_qfe.ogg", "atc_7.ogg", "atc_5.ogg", "atc_0.ogg", "atc_millimetres.ogg"])
check("Metric A-10A: the heading follows the millimetres", any(n in q[8:] for n in ["atc_turn_left.ogg", "atc_turn_right.ogg", "atc_fly_heading.ogg"]))
w, ok = approach_mm("imperial", "Mi-8MT")
q = list(w.h.eval("QUEUED[1]").values())
check("Mi-8MT with Imperial: spoken in mmHg all the same", ok is True and q[3:8] == ["atc_qfe.ogg", "atc_7.ogg", "atc_5.ogg", "atc_0.ogg", "atc_millimetres.ogg"])
check("atc_millimetres in Common\\Sounds and vol20/40/60/80, real Ogg (no LFS pointer)",
      all(open(os.path.join(SOUNDS, d, "atc_millimetres.ogg"), "rb").read(4) == b"OggS" for d in ["", "vol20", "vol40", "vol60", "vol80"]))
sizes = [os.path.getsize(os.path.join(SOUNDS, d, "atc_millimetres.ogg")) for d in ["", "vol80", "vol60", "vol40", "vol20"]]
check("atc_millimetres: a short clip, every volume copy present " + str(sizes), all(3000 < n < 60000 for n in sizes))

# from the north-east (pattern), no runway given (into wind)
w, ok, msg = approach(40, 12, 220, rwy=None)
check("no runway given: into wind (24) " + str(msg), ok is True and "runway 24" in msg)
w.fly()
check("pattern approach completes: " + w.said()[-1], w.said()[-1].endswith("Vectors complete."))

# straight in from far out on the extended centreline; high and close (final extended); calm wind
for name, start, hdg, alt, wind in [
        ("straight in", (70, 30), 250, 6000, (250, 15)),
        ("high and close", (300, 6), 120, 12000, (250, 15)),
        ("calm, from the east", (90, 20), 270, 5000, (0, 0))]:
    w, ok, msg = approach(start[0], start[1], hdg, rwy="24", alt=alt, wind=wind)
    secs = w.fly()
    check(f"{name}: completes ({secs:.0f} s) " + w.said()[-1], w.said()[-1].endswith("Vectors complete.") and secs < 2400)
    if name == "high and close":
        check("high and close: final extended for the descent (log)", any("extended" in str(l) for l in w.h.eval("LOGS").values()))

# ---- contact cleared while vectors are on ----
w, ok, msg = approach(200, 25, 30)
for _ in range(20): w.s.execute("step(0.5)"); w.h.execute("T = T + 0.5; E.frame()")
w.contact("nil")
w.s.execute("step(0.5)"); w.h.execute("T = T + 1; E.frame()")
check("contact cleared (abort inbound / landing / elsewhere): vectors discontinued",
      w.h.eval("E.active()") is None and "Vectors discontinued (no ATC contact)" in w.said()[-1])
check("discontinued clip atc_off", [n for n in w.h.eval("QUEUED[#QUEUED]").values() if isinstance(n, str)] == ["atc_off.ogg"])

# ---- cancel ----
w, ok, msg = approach(200, 25, 30)
check("cancel", w.h.eval("E.cancel()") == "Vectors discontinued" and w.h.eval("E.active()") is None)
check("cancel also ends the ATC contact (atcClear 'cancel')", w.h.eval("CLEARED") == "cancel" and w.h.eval("CONTACT") is None)
check("after cancel: a new request needs a new contact", w.h.eval("E.request('Kobuleti', '24')")[1] == "Contact ATC to enable vectors")
check("cancel when off", w.h.eval("E.cancel()") == "Vectors are not on")

# ---- landed / no aircraft ----
w, ok, msg = approach(200, 25, 30)
w.s.execute("SIMP.air = false"); w.h.execute("T = T + 2; E.frame()")
check("on the ground: vectors stop", w.h.eval("E.active()") is None)
w, ok, msg = approach(200, 25, 30)
w.s.execute("NOPLAYER = true")
for _ in range(8): w.h.execute("T = T + 1; E.frame()")
check("no aircraft for 5 s: vectors stop", w.h.eval("E.active()") is None)
w, ok, msg = approach(200, 25, 30)
w.h.execute("INMISSION = false; T = T + 2; E.frame()")
check("mission stopped: vectors stop", w.h.eval("E.active()") is None)
w, ok, msg = approach(200, 25, 30)
w.h.execute("E.reset()")
check("reset: off", w.h.eval("E.active()") is None)

# ---- carrier: Marshal contact, approach along the ship's heading, ship moves ----
w = standard(); w.at(-60000 - 25 * NM, -40000, 6000, 0); w.dests()
w.contact("{id = 102, kind = 'carrier', field = 'CVN-71 Theodore Roosevelt', time = 1}")
ok, msg = w.h.eval("E.request('CVN-71 Theodore Roosevelt')")
check("carrier vectors: approach along the ship heading 353 grid -> 350 mag: " + str(msg), ok is True and "landing direction 350" in msg)
check("carrier intro uses the pad clip", list(w.h.eval("QUEUED[1]").values())[0] == "atc_vectors_pad.ogg")
thr0 = (w.h.eval("E.V.rw.thr.x"), w.h.eval("E.V.rw.thr.z"))
w.s.execute("SITES[5].t.x = SITES[5].t.x + 400")
for _ in range(4): w.s.execute("step(0.5)"); w.h.execute("T = T + 0.5; E.frame()")
check("ship moved 400 m: the plan follows", abs(w.h.eval("E.V.rw.thr.x") - thr0[0] - 400) < 1)
w.fly()
check("carrier approach completes: " + w.said()[-1], w.said()[-1] == "Three miles final, landing direction 350. Vectors complete.")
check("server code ran without errors " + str(w.errors[:1]), not w.errors)

# FARP with its own (resolved) contact: into-wind direction
w = standard(); w.wind(90, 10); w.at(3000 - 15 * NM, 3000, 3000, 0); w.dests()
w.contact("{id = 101, kind = 'airfield', field = 'FARP London', time = 1}")
ok, msg = w.h.eval("E.request('FARP London')")
check("FARP with contact: approach into wind (grid 090 -> 084) " + str(msg), ok is True and "landing direction 080" in msg)

# ---- Divert text (no contact needed) ----
w = standard(); w.at(1000, 2000, 5000); w.dests()
txt = w.h.eval("E.divertText('Batumi')")
lines = txt.split("\n")
check("divert text without any contact", txt is not None and w.h.eval("CONTACT") is None)
check("divert: group, theatre, fix lines " + str(lines[:3]),
      lines[0] == "g,Viper  1" and lines[1] == "t,Caucasus" and re.match(r"^f,FIX \d\d:\d\d$", lines[2]))
w1 = lines[3].split(","); w2 = lines[4].split(",")
check("divert: w,1 = present position, named FIX", w1[:4] == ["w", "1", "1000", "2000"] and w1[8].startswith("FIX "))
check("divert: w,2 = destination with lat/lon and name", w2[:4] == ["w", "2", "-30000", "10000"] and w2[8] == "Batumi"
      and abs(float(w2[4]) - (42 - 30000 / 111000)) < 1e-4)
# StripMap.lua's parser reads it (two points)
sm = L.LuaRuntime(unpack_returned_tuples=True)
src = open(os.path.join(tree.SRC, "Common", "StripMap", "StripMap.lua"), encoding="utf-8").read()
m = re.search(r"    local function parseRoute\(text\).*?\n    end\n", src, re.S)
sm.execute(m.group(0).replace("local function parseRoute", "function parseRoute"))
r = sm.eval("parseRoute")(txt)
check("StripMap.parseRoute reads the divert text: 2 points, fix, theatre",
      len(r.wps) == 2 and r.theatre == "Caucasus" and r.fix.startswith("FIX ") and r.wps[2].name == "Batumi")
w.h.execute("OWN = false")
check("divert on someone else's server: nil, why", w.h.eval("E.divertText('Batumi')")[0] is None)
w = standard(); w.dests()
check("divert to the carrier: where the ship is now", (w.s.execute("SITES[5].t.x = -59000") or True)
      and w.h.eval("E.divertText('CVN-71 Theodore Roosevelt')").split("\n")[4].split(",")[2] == "-59000")
check("unknown destination", w.h.eval("E.divertText('Nowhere')")[1] == "Unknown destination")

print("== Through the hook: core loads ATCVectors.lua, contact from onRadioMessage, clips through the core queue")
e = Env(make_root(sounds={}, common_sounds=sorted(f for f in os.listdir(SOUNDS) if f.startswith("atc_"))), run_hook=False)
e.run('''local d0 = dofile
dofile = function(p) local r = d0(p)
  if tostring(p):find("ATCVectors", 1, true) then return function(c) VEC = r(c); return VEC end end
  return r end''')
e.load_hook()
e.mission.execute(f"DECL = {DECL}")
e.mission.execute(SERVER)
e.mission.execute("world.getAirbases = function() return SITES end")
e.mission.execute(f"addSite({airfield()})")
e.run("net.get_my_player_id = function() return 1 end")
e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'A-10A'"); e.frames(2)
check("core loaded the engine (VEC)", e.ev("VEC ~= nil and VEC.request ~= nil") is True)
e.mission.execute(f"SIMP.x, SIMP.z, SIMP.y, SIMP.hdg = {FIELD[0] - 20 * NM}, 0, 2400, 0")
ok, msg = e.ev("VEC.destinations(5)") and e.ev("VEC.request('Kobuleti', '24')")
check("hook: no contact -> Contact ATC to enable vectors", ok is False and msg == "Contact ATC to enable vectors")
e.run('''HANDLER.onRadioMessage("PLAYER: Kobuleti, Enfield 1, inbound", 4.9, true, 4.9)'''); e.frames(1)
e.run('''HANDLER.onRadioMessage("ATC (Kobuleti): Enfield 1, Kobuleti, fly heading 069 for 8, QFE 29.86, runway 07, to pattern altitude", 16, true, 16)''')
e.frames(1)
contact = e.ev("VEC.contact()")
check("hook: contact reaches the engine " + str(contact and dict(contact)), contact is not None and contact.id == 24)
ok, msg = e.ev("VEC.request('Kobuleti', '24')")
check("hook: vectors on with the contact " + str(msg), ok is True)
e.frames(12)
names = [n for _, n, _ in e.played()]
check("hook: Ada's clips played through the core queue " + str(names[:6]), names[:3] == ["atc_vectors.ogg", "atc_2.ogg", "atc_4.ogg"])
check("hook: Controller text in the mission", any(t.startswith("Controller: Vectors for a three mile final, runway 24") for t in e.out()))
# minor fix 9 (Toni, 13 Dec): the crew's env learns the strip map's vectors are on (automatic steering cues quiet)
check("hook: DCSCREW_VEC = { on = true } in the crew's env while the vectors run",
      e.mission.eval("type(DCSCREW_VEC) == 'table' and DCSCREW_VEC.on") is True)
check("hook: log 'vectors on - crew steering cues quiet'", len(e.logs("vectors on - crew steering cues quiet")) == 1)
e.mission.execute("DCSCREW_VEC = nil"); e.frames(11)
check("hook: sent again within 10 s while on (a crew script loaded mid-vectors)",
      e.mission.eval("type(DCSCREW_VEC) == 'table' and DCSCREW_VEC.on") is True and len(e.logs("crew steering cues quiet")) == 1)
e.run('''HANDLER.onRadioMessage("PLAYER: Kobuleti, Enfield 1, abort inbound, resuming mission", 4, true, 4)'''); e.frames(2)
check("hook: abort inbound -> vectors discontinued", e.ev("VEC.active()") is None and any("Vectors discontinued (no ATC contact)" in t for t in e.out()))
check("hook: vectors ended -> DCSCREW_VEC.on false, log 'crew steering cues back'",
      e.mission.eval("DCSCREW_VEC.on") is False and len(e.logs("vectors off - crew steering cues back")) == 1)
print("== v1.23: the core passes units / unitType to the engine")
check("hook: A-10A, no top-level units: QFE spoken in inches", e.ev("VEC.qfeInMm()") is False)
e.run("if SAVED_CONFIG then SAVED_CONFIG.units = 'metric' end")
check("hook: A-10A, top-level units = 'metric' in DCSCrewConfig.lua: mmHg", e.ev("SAVED_CONFIG ~= nil") and e.ev("VEC.qfeInMm()") is True)
e.run("if SAVED_CONFIG then SAVED_CONFIG.units = nil end")
check("hook: back to no top-level units: inches", e.ev("VEC.qfeInMm()") is False)
e.run("TYPE = 'UH-1H'"); e.frames(3)
check("hook: UH-1H (profile, Imperial): inches", e.ev("VEC.qfeInMm()") is False)
e.run("SAVED_CONFIG['UH-1H'].units = 'metric'")
check("hook: UH-1H with its own Metric/Imperial = metric: mmHg", e.ev("VEC.qfeInMm()") is True)
e.run("SAVED_CONFIG['UH-1H'].units = 'imperial'; SAVED_CONFIG.units = 'metric'")
check("hook: UH-1H's own setting wins over a top-level units", e.ev("VEC.qfeInMm()") is False)
e.run("SAVED_CONFIG.units = nil; TYPE = 'Mi-8MT'"); e.frames(3)
check("hook: Mi-8MT (Imperial): mmHg, from the unit type", e.ev("VEC.qfeInMm()") is True)
e.run("HANDLER.onSimulationStop()"); e.frames(1)
check("no hook errors", not e.logs(" error"))

done()
