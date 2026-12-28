# Offline test for the new Huey Copilot features (HueyCrew fork of MosquitoCrew):
#   1. LZ / PZ brief (marks "LZ Alpha", "pz 2", waypoint "lz-3"; automatic on selection; Status > LZ Brief)
#   2. helipad / FARP entries in Divert (RWY Length "All", "[pad]" labels, up to 6 entries)
#   3. vectors to a pad (four approach headings, the first into wind); DCSCrew 1.21: only with an ATC contact
#      (global DCSCREW_ATC from the mod's contact tracker, stood in here), the radio status gives the tuning help only
#   4. fuel in lb (low warning below 700 lb, Mi-8; spoken "w_pounds" / "n_thousand"); v0.02 no "insufficient fuel" below 50 kt
#   5. DF<kHz> mark parsing
#   6. Radio menu requests reaching the hook as "radio" text (open / read / tx / tune / af)
#   6b. v0.03: ships and FARPs (own + neutral) with bearing, distance and the mission's frequency; tuning them
# Stand-ins only, not DCS: hook + mission harness from crew_load_test.py, radio stand-in from radio_stub.py.
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(HERE + "/radio_stub.py", encoding="utf-8").read())   # make_root, setup, check, env(), msgs(), radio_calls() ...

_B = open(HERE + "/beacon_test.py", encoding="utf-8").read()
exec(_B[_B.index("STANDINS = "):_B.index("def mark(")])       # radioTransmission / mist.dynAdd stand-ins
hook, mission = env()
mission.execute(STANDINS)
mission.execute("MSG = {}")
nav = mission.eval("find(nil, 'Copilot')").id
def sub(parent, name):
    it = mission.eval(f"find({parent}, {name!r})")
    return it.id if it else None
def names(parent): return [c.name for c in mission.eval(f"children({parent})").values()]
def click(parent, name):
    it = mission.eval(f"find({parent}, {name!r})")
    assert it, f"no menu item {name!r} in {names(parent)}"
    it.cmd()
def clear(): mission.execute("MSG = {}"); hook.execute("PLAYED = {}")
def briefs(): return [m for m in msgs(mission) if re.match(r"Copilot: .* brief\n", m)]
def mark(idx, text, ev=26, x=30000, z=5000):
    mission.execute(f"fire({{id={ev}, idx={idx}, text={text!r}, pos={{x={x}, y=0, z={z}}}, coalition=2, groupID=-1, initiator=nil}})")

print("== 1. LZ / PZ brief")
# LZ ground 250 m; wind 10 m/s towards +z (east) -> from 270 grid, 19 kt
mission.execute("land.getHeight = function(p) if p.x == 30000 then return 250 end return 100 end")
clear(); mark(40, "", ev=25); mark(40, "LZ Alpha")
check("v1.40: first LZ mark placed: no brief yet (Toni: it came twice)", briefs() == [])
_dct = [n for n in names(sub(nav, "DCT Marker")) if "LZ" in n.upper()]
clear(); click(sub(nav, "DCT Marker"), _dct[0] if _dct else "LZ Alpha")
b = briefs()
print("   ", b[0].replace("\n", " | ") if b else "(no brief)")
check("v1.40: selected in DCT Marker: one brief", len(b) == 1 and b[0].startswith("Copilot: LZ Alpha brief"))
check("brief: elevation 820 ft (250 m)", b and "Elevation 820 ft" in b[0])
check("brief: wind from ~270 / 19 kt", b and re.search(r"Wind 2[67]\d\S* / 19 kt", b[0]))
check("brief: approach heading into wind", b and re.search(r"Approach heading 2[67]\d\S* \(into wind\)", b[0]))
check("brief: QNH / OAT / density altitude, bearing and range", b and "QNH " in b[0] and "density altitude" in b[0] and "From us: BRG" in b[0])
# v1.19: QNH also in mmHg, whole numbers, hPa x 0.750062 (as Status > Weather)
q = re.search(r"QNH (\d\d\.\d\d) in \((\d+) hPa, (\d+) mmHg\), OAT ", b[0]) if b else None
print("    QNH line:", q.group(0) if q else "-")
check("v1.19 brief: 'QNH NN.NN in (NNNN hPa, NNN mmHg), OAT' at 250 m (QFE 1013.25 -> QNH 1044 hPa, 783 mmHg)",
      q and abs(int(q.group(2)) - float(q.group(1)) * 33.8639) <= 0.7
      and abs(int(q.group(3)) - float(q.group(1)) * 33.8639 * 0.750062) <= 0.65 and int(q.group(2)) == 1044 and int(q.group(3)) == 783)
def lz_qnh(pa, elev):
    mission.execute(f"land.getHeight = function(p) if p.x == 30000 then return {elev} end return 100 end; "
                    f"atmosphere.getTemperatureAndPressure = function() return 288, {pa} end")
    clear(); click(sub(nav, "Status"), "LZ Brief")
    bb = briefs()
    m = re.search(r"QNH [^\n]*?\), OAT", bb[0]) if bb else None
    return m.group(0) if m else None
for pa, want in ((101325, "QNH 29.92 in (1013 hPa, 760 mmHg), OAT"), (98000, "QNH 28.94 in (980 hPa, 735 mmHg), OAT"),
                 (99990, "QNH 29.53 in (1000 hPa, 750 mmHg), OAT"), (103050, "QNH 30.43 in (1031 hPa, 773 mmHg), OAT")):
    got = lz_qnh(pa, 0)
    check("v1.19 brief at sea level, %d Pa: %r" % (pa, want), got == want)
mission.execute("land.getHeight = function(p) if p.x == 30000 then return 250 end return 100 end; "
                "atmosphere.getTemperatureAndPressure = function() return 288, 101325 end")
sel = sub(nav, "DCT Marker")
print("    markers:", names(sel))
check("'LZ Alpha' listed under DCT Marker as written", "LZ Alpha" in names(sel))
clear(); mark(41, "", ev=25); mark(41, "pz 2", x=-20000)
check("second mark 'pz 2' (lower case): listed, no brief while LZ Alpha is active", "pz 2" in names(sel) and not briefs())
clear(); click(sel, "pz 2")
b = briefs()
check("selecting 'pz 2' gives its brief (elevation 328 ft)", len(b) == 1 and b[0].startswith("Copilot: pz 2 brief") and "Elevation 328 ft" in b[0])
clear(); click(sub(nav, "Status"), "LZ Brief")
b = briefs()
check("Status > LZ Brief: brief of the active LZ / PZ", len(b) == 1 and b[0].startswith("Copilot: pz 2 brief"))
clear(); mark(42, "", ev=25); mark(42, "IP")
check("IP mark: no brief", not briefs())
mission.execute("mist.getGroupRoute = function() return {{x=0,y=0,alt=3000,name='Start'},{x=30000,y=8000,alt=3000,name='lz-3'},{x=60000,y=0,alt=3000,name='Home'}} end")
wp = sub(nav, "DCT Waypoint")
click(wp, "Refresh WPTs")
print("    waypoints:", names(wp))
item = [n for n in names(wp) if n.startswith("lz-3")]
clear(); click(wp, item[0]) if item else None
b = briefs()
check("waypoint 'lz-3': brief on selection", item and len(b) == 1 and b[0].startswith("Copilot: lz-3 brief"))
clear(); click(wp, [n for n in names(wp) if n.startswith("Home")][0])
check("waypoint 'Home': no brief", not briefs())
clear(); click(sub(nav, "Status"), "LZ Brief")
b = briefs()
check("Status > LZ Brief with a plain waypoint active: nearest LZ / PZ mark", len(b) == 1 and re.match(r"Copilot: (LZ Alpha|pz 2) brief", b[0]))
mission.execute("atmosphere.getWind = function() return {x=0, y=0, z=0.5} end")
clear(); click(sel, "LZ Alpha")
b = briefs()
check("calm: 'Wind calm ... any approach heading'", b and "Wind calm (1 kt) - any approach heading" in b[0])
mission.execute("atmosphere.getWind = function() return {x=0, y=0, z=10} end")

print("== 2. Helipads and FARPs in Divert")
mission.execute("""
local function ab(id, name, cat, x, z, rws)
  return {getID=function() return id end, getName=function() return name end,
    getDesc=function() return {category=cat} end, getRunways=function() return rws end,
    getPoint=function() return {x=x, y=100, z=z} end}
end
local function rw(len) return {{course=-math.rad(70), length=len, width=45, Name='x', position={x=20000, y=0, z=0}}} end
ABS = { ab(22, 'Kutaisi', 0, 20000, 0, rw(2500)), ab(24, 'Short Strip', 0, 9000, 0, rw(500)),
        ab(25, 'FARP London', 1, 5000, 0, {}), ab(26, 'Pad 2', 1, 6000, 0, {}), ab(27, 'Pad 3', 1, 7000, 0, {}),
        ab(28, 'Pad 4', 1, 8000, 0, {}), ab(29, 'Pad 5', 1, 8500, 0, {}), ab(30, 'Ship', 2, 1000, 0, {}) }
coalition.getAirbases = function() return ABS end""")
div = sub(nav, "Nearest")
rl = sub(div, "RWY Length")
check("RWY Length items", names(rl) == ["All Sites", "2000 ft RWY", "4000 ft RWY"])
sa = sub(div, "Airfields")
click(sa, "Refresh List")
lst = [n for n in names(sa) if n != "Refresh List"]
print("    All:", lst)
check("v0.03 default (All): nearest 6, ship first marked [ship], then pads [pad] with bearing + distance",
      len(lst) == 6 and re.match(r"Ship \[ship\] \(\d{3}[MT] 0\.5 NM\)$", lst[0])
      and re.match(r"FARP London \[pad\] \(\d{3}[MT] 2\.7 NM\)$", lst[1])
      and all("[pad]" in n for n in lst[1:6]) and not any("Short Strip" in n for n in lst))
clear(); click(rl, "2000 ft RWY"); click(sa, "Refresh List")
lst = [n for n in names(sa) if n != "Refresh List"]
print("    2000 ft:", lst, [m for m in msgs(mission)][:1])
check("2000 ft: airfields only, no pads / ships, 1640 ft strip dropped", len(lst) == 1 and re.match(r"Kutaisi \(\d{3}[MT] 10\.8 NM\)$", lst[0]))
clear(); click(rl, "All Sites")
check("All: message names helipads / FARPs", any("all landing sites (airfields, helipads, FARPs)" in m for m in msgs(mission)))
click(sa, "Refresh List")

print("== 3. Vectors to a pad")
def expose(m):    # CREW_TEXT is a local of the Copilot chunk: take it from a menu function's upvalues
    m.execute("""
      local fn = find(find(find(nil,'Copilot').id,'Radio').id,'Say frequencies').cmd
      local i = 1
      while true do
        local n, v = debug.getupvalue(fn, i); if not n then break end
        if n == 'CREW_TEXT' then CT = v end; i = i + 1
      end""")
clear(); click(sa, [n for n in names(sa) if n.startswith("FARP London")][0])
hook.execute("frames(3)")
expose(mission)
check("divert entry knows it is a pad", mission.eval("CT.RADIO.divert.pad") is True and mission.eval("CT.RADIO.divert.id") == 25)
vf = sub(div, "Vectors Final")
vi = names(vf)
print("    Vectors to Final:", vi)
appr = [n for n in vi if n.startswith("Appr ")]
check("four approach headings, the first into wind", len(appr) == 4 and appr[0].endswith("(wind)")
      and all(not n.endswith("(wind)") for n in appr[1:]))
hd = [int(re.match(r"Appr (\d{3})", n).group(1)) for n in appr]
check("headings 90 degrees apart", all((hd[i + 1] - hd[i]) % 360 == 90 for i in range(3)))
check("pad without a mission frequency: 9719 = 10000000, mod answers 9718 = 100000009 (status 9)",
      mission.eval("trigger.misc.getUserFlag('9719')") == 10000000 and mission.eval("trigger.misc.getUserFlag('9718')") == 100000009)
clear(); click(vf, appr[0])   # refused at once (no frames: keep the timeline of the later calls)
m = msgs(mission)
check("1.21: pad without ATC (no contact, no frequency): 'Contact ATC to enable vectors', no vectors",
      any(x == "Copilot: Contact ATC to enable vectors - call FARP London inbound; no ATC frequency known for FARP London" for x in m)
      and mission.eval("CT.VEC.on") is not True and not any(x.startswith("Controller") for x in m))
mission.execute("DCSCREW_ATC = { seq = 100, id = 25, kind = 'airfield', name = 'FARP London', t = 0 }")   # a FARP with ATC
clear(); click(vf, appr[0]); hook.execute("frames(12)")
m = msgs(mission)
print("   ", [x for x in m if "radio" in x or x.startswith("Controller")][:2])
check("pad with an ATC contact (id 25): vectors, no 'Contact ATC'", not any("Contact ATC" in x or "without the radio check" in x for x in m))
intro = [x for x in m if x.startswith("Controller: Vectors for a three mile final")]
check("intro: landing direction %03d, QFE in inches (hPa, mmHg)" % hd[0], intro and
      re.search(r"landing direction %03d, QFE \d\d\.\d\d inches \(\d+ hPa, \d{3} mmHg\)" % hd[0], intro[0]))
played = [p.name for p in hook.eval("PLAYED").values()]
print("    played:", played[:10])
check("spoken: atc_vectors_pad, then the three heading digits", played[:1] == ["atc_vectors_pad.ogg"]
      and played[1:4] == ["atc_%s.ogg" % ch for ch in "%03d" % hd[0]])
check("vectors on", mission.eval("CT.VEC.on") is True)
hook.execute("frames(8)")
check("ATC contact: vectors stay on with no radio tuned", mission.eval("CT.VEC.on") is True)
clear(); click(vf, "Stop Vectors"); hook.execute("frames(3)")
check("Stop Vectors: atc_off", [p.name for p in hook.eval("PLAYED").values()] == ["atc_off.ogg"])
# v0.03 (item 7): an airfield (not a pad) with no known frequency; 1.21: vectors only with an ATC contact
clear(); click(rl, "2000 ft RWY"); click(rl, "All Sites")
mission.execute("ABS[#ABS + 1] = ABS[2]; ABS[2] = ABS[1]")   # Short Strip into the nearest 6 (twice: dedupe by name)
mission.execute("table.remove(ABS, 8)")                      # drop Ship (index 8) for this step
click(sa, "Refresh List")
clear(); click(sa, [n for n in names(sa) if n.startswith("Short Strip")][0]); hook.execute("frames(3)")
vi2 = names(vf)
clear(); click(vf, [n for n in vi2 if n.startswith("RWY")][0])
check("1.21: airfield with no ATC frequency, no contact: 'Contact ATC to enable vectors', not on",
      any(x == "Copilot: Contact ATC to enable vectors - call Short Strip inbound; no ATC frequency known for Short Strip" for x in msgs(mission))
      and mission.eval("CT.VEC.on") is not True)
mission.execute("DCSCREW_ATC = { seq = 200, id = 24, kind = 'airfield', name = 'Short Strip', t = 0 }")
clear(); click(vf, [n for n in vi2 if n.startswith("RWY")][0])
check("1.21: with an ATC contact (id 24): vectors on", mission.eval("CT.VEC.on") is True
      and not any("Contact ATC" in x for x in msgs(mission)))
hook.execute("frames(8)")
check("v0.03: and they stay on (no detune stop)", mission.eval("CT.VEC.on") is True)
clear(); click(vf, "Stop Vectors"); hook.execute("frames(15)")
check("v0.03: stopped", mission.eval("CT.VEC.on") is False)
clear()

print("== 4. Fuel in lb")
st = sub(nav, "Status")
clear(); click(st, "Fuel State"); hook.execute("frames(6)")
fl = [x for x in msgs(mission) if "Copilot Fuel" in x]
check("Fuel State: 90% of 631 kg = 1252 lb", fl and "Fuel: 1252 lb (90%)" in fl[0])
said = [p.name for p in hook.eval("PLAYED").values()]
print("    spoken:", said)
check("spoken: w_fuel d_1 n_thousand d_2 n_hundred w_and n_50 w_pounds", said[:8] == ["w_fuel.ogg", "d_1.ogg", "n_thousand.ogg", "d_2.ogg",
      "n_hundred.ogg", "w_and.ogg", "n_50.ogg", "w_pounds.ogg"])
mission.execute("FUEL = 0.54"); clear(); click(st, "Fuel State"); hook.execute("frames(8)")   # v1.51: louder clips are ~2 ms longer each
said = [p.name for p in hook.eval("PLAYED").values()]
i = said.index("w_fuel.ogg") if "w_fuel.ogg" in said else -1
check("751 lb -> 750: 'fuel seven hundred and fifty pounds' (no thousand)", i >= 0 and said[i:i + 6] == ["w_fuel.ogg", "d_7.ogg", "n_hundred.ogg", "w_and.ogg", "n_50.ogg", "w_pounds.ogg"])
mission.execute("FUEL = 0.52")      # 723 lb: not yet low (the main loop runs every 12 s)
clear(); hook.execute("frames(14)")
check("723 lb: no low warning (limit 700 lb)", not any("LOW" in x for x in msgs(mission)))
mission.execute("FUEL = 0.48")      # 668 lb
clear(); hook.execute("frames(14)")
low = [x for x in msgs(mission) if "Copilot Fuel: LOW" in x]
print("   ", low)
check("668 lb: 'Copilot Fuel: LOW - 668 lb' once, fuel_low.ogg", low == ["Copilot Fuel: LOW - 668 lb"]
      and "fuel_low.ogg" in [p.name for p in hook.eval("PLAYED").values()])
clear(); hook.execute("frames(26)")
check("no repeat while still low", not any("LOW" in x for x in msgs(mission)))
mission.execute("FUEL = 0.9")

print("== 4b. v0.02: no 'insufficient fuel' below 50 kt ground speed")
# burn rate learnt over 2 x 3 min (0.05 of the tank per 200 s), then a mark 400 km away
mission.execute("FUEL = 0.9"); hook.execute("frames(200)")
mission.execute("FUEL = 0.85"); hook.execute("frames(200)")
mission.execute("FUEL = 0.80"); hook.execute("frames(30)")
mission.execute("VEL = {x=10, y=0, z=0}")       # 19 kt: hover taxi
clear(); mark(60, "", ev=25); mark(60, "Far LZ", x=400000, z=0); click(sel, "Far LZ"); hook.execute("frames(30)")
check("19 kt: no INSUFFICIENT FUEL text, no fuel_short.ogg", not any("INSUFFICIENT" in x for x in msgs(mission))
      and "fuel_short.ogg" not in [p.name for p in hook.eval("PLAYED").values()])
clear(); click(st, "Fuel State"); hook.execute("frames(6)")
fl = [x for x in msgs(mission) if "Copilot Fuel" in x]
print("   ", fl[0].replace("\n", " | ") if fl else "(none)")
check("19 kt: Fuel State shows 'At Far LZ: - (below 50 kt)', no fuel_short spoken", fl and "At Far LZ: - (below 50 kt)" in fl[0]
      and "fuel_short.ogg" not in [p.name for p in hook.eval("PLAYED").values()])
mission.execute("VEL = {x=120, y=0, z=0}")      # 233 kt
clear(); hook.execute("frames(30)")
w = [x for x in msgs(mission) if "INSUFFICIENT FUEL to reach Far LZ" in x]
check("233 kt: warning given once (text and fuel_short.ogg)", len(w) == 1 and "fuel_short.ogg" in [p.name for p in hook.eval("PLAYED").values()])
mission.execute("VEL = nil; FUEL = 0.9")

print("== 5. DF<kHz> marks")
cases = {"DF350": 350000, "df 350": 350000, "DF350KHZ": 350000, "DF350K": 350000, "DF350KC": 350000, "DF1,5M": 1500000,
         "DF1.5MHZ": 1500000, "DF305.5": 305500, "DF99": None, "DF0": None, "DF3000M": None, "DF350X": None, "DF": None, "350": None}
for t, want in cases.items():
    got = mission.eval(f"(CT.DF.parse({t!r}))")
    check(f"DF.parse({t!r}) = {want}", got == want)
# v1.40 (Toni, 19 Dec): MHz / FM beacons. No unit 30.00-75.00 = MHz FM; FM suffix optional; 30-75 MHz is FM
for t, want in {"DF30.30": (30300000, 1), "df30.30fm": (30300000, 1), "DF 30.30 FM": (30300000, 1), "DF75": (75000000, 1),
                "DF251.0MHz": (251000000, 0), "df251.0mhz": (251000000, 0), "DF251": (251000, 0), "DF40MHZ": (40000000, 1),
                "DF76": (None, None)}.items():
    got = tuple(mission.eval(f"{{CT.DF.parse({t!r})}}").values()) or (None, None)
    check(f"v1.40: DF.parse({t!r}) = {want}", got == want)
check("v1.40: format 30.300 MHz FM", mission.eval("CT.DF.format(30300000, 1)") == "30.300 MHz FM")
check("format: 350 kHz / 1.500 MHz", mission.eval("CT.DF.format(350000)") == "350 kHz" and mission.eval("CT.DF.format(1500000)") == "1.500 MHz")
clear(); mark(50, "", ev=25); mark(50, "DF350", x=10000, z=0); hook.execute("frames(3)")
m = msgs(mission)
print("   ", [x for x in m if "DF" in x or "350" in x][:3])
check("DF350 mark: beacon on 350 kHz announced", any("350 kHz" in x for x in m))

print("== 6. Radio menu -> hook \"radio\" text")
rm = sub(nav, "Radio")
def radio_req(*path):
    hook.execute("RADIO_CALLS = {}; LOG = {}"); clear()
    p = rm
    for x in path[:-1]: p = sub(p, x)
    click(p, path[-1]); hook.execute("frames(12)")
    return [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
for set_, label in [("VHF", "R-863"), ("FM", "R-828"), ("HF", "Jadro"), ("ADF", "ARK-9"), ("ARKUD", "ARK-UD")]:
    r = radio_req(f"Enter {label}")
    check(f"Enter {label} frequency -> 'open|{set_}' (window asks for the frequency)", r == [f"open|{set_}"]
          and f"{label}: type the frequency" in (hook.eval("WINDOW.NavText.text") or ""))
check("Copilot tells where to type", any("type the ARK-UD frequency in the DCSCrew window" in x for x in msgs(mission)))
hook.execute("RADIO_STUB.FREQ.VHF = 134000000; RADIO_STUB.FREQ.ADF = 350000")
r = radio_req("Say frequencies")
said = [x for x in msgs(mission) if x.startswith("Copilot: R-863")]
print("   ", said)
check("Say frequencies -> 'read|ALL' -> all five sets read out", r == ["read|ALL"] and said and
      said[0] == "Copilot: R-863 134.000 MHz, R-828 off / unreadable, Jadro off / unreadable, ARK-9 350 kHz, ARK-UD off / unreadable")
for set_, label in [("VHF", "R-863"), ("FM", "R-828"), ("HF", "Jadro")]:
    r = radio_req("Transmit on", label)
    check(f"Transmit on > {label} -> 'tx|{set_}' -> radio.setTransmit", r == [f"tx|{set_}"] and radio_calls(hook) == [f"tx|{set_}"]
          and hook.eval("RADIO_STUB.TX") == set_)
r = radio_req("ADF to DF Mark")
print("    ADF to DF beacon:", r, radio_calls(hook))
check("ADF to DF beacon -> 'tune|ADF|350000|<label>'", len(r) == 1 and r[0].startswith("tune|ADF|350000|")
      and freq(hook, "ADF") == 350000)
# Tune Radios to the divert airfield (Kutaisi in RADIO_AF)
click(rl, "2000 ft RWY"); click(sa, "Refresh List")
click(sa, [n for n in names(sa) if n.startswith("Kutaisi")][0])
tr = sub(div, "Tune Radios")
for set_, item in [("VHF", "VHF ATC (R-863)"), ("UHF", "UHF ATC (R-863)"), ("FM", "FM ATC (R-828)")]:
    hook.execute("RADIO_CALLS = {}; LOG = {}")
    click(tr, item); hook.execute("frames(12)")
    check(f"Nearest > Tune Radios > {item} -> 'af|{set_}|22|Kutaisi'", radio_calls(hook) == [f"af|{set_}|22|Kutaisi"])
hook.execute("frames(3)")
check("R-863 (last tuned to UHF) + R-828 on Kutaisi -> 9718 = 226", mission.eval("trigger.misc.getUserFlag('9718')") == 226)

print("== 6b. v0.03: ships and FARPs - own and neutral, frequency from the mission, tuning")
mission.execute("""
local function ab(id, name, cat, x, z)
  return {getID=function() return id end, getName=function() return name end,
    getDesc=function() return {category=cat} end,
    -- v0.04: a ship returns a runway entry without course / length (Toni: Tarawa "No runway data")
    getRunways=function() if cat == 2 then return { { position = {x=x, y=0, z=z} } } end return {} end,
    -- v0.05: a ship moves (SHIP_POS) and has a heading (SHIP_HDG, grid deg)
    getPoint=function() if cat == 2 and SHIP_POS then return {x=SHIP_POS.x, y=0, z=SHIP_POS.z} end return {x=x, y=0, z=z} end,
    getPosition=function()
      if cat ~= 2 then return nil end
      local h = math.rad(SHIP_HDG or 0)
      local q = (SHIP_POS or {x=x, z=z})
      return { p = {x=q.x, y=0, z=q.z}, x = {x=math.cos(h), y=0, z=math.sin(h)} }
    end,
    isExist=function() return true end}
end
SHIP_HDG = 45
ABS_OWN = { ABS[1], ab(40, 'CV Essex', 2, 0, 9260), ab(41, 'FARP Paris', 1, -3704, 0) }
ABS_NEUTRAL = { ab(42, 'Neutral FARP', 1, 0, -1852), ab(43, 'Neutral Field', 0, 1000, 1000), ab(41, 'FARP Paris', 1, -3704, 0) }
coalition.getAirbases = function(c) if c == 0 then return ABS_NEUTRAL end return ABS_OWN end
env.mission = { coalition = {
  blue = { country = { { ship = { group = { { units = { { name = 'CV Essex', unitId = 40, frequency = 127500000, modulation = 0 } } } } },
                         static = { group = { { units = { { name = 'FARP Paris', unitId = 41, type = 'FARP', heliport_frequency = '38.6', heliport_modulation = 1 } } } } } } } },
  neutrals = { country = { { static = { group = { { units = { { name = 'Neutral FARP', unitId = 42, type = 'FARP' } } } } } } } } } }
CT.SITES.idx = nil
""")
click(rl, "All Sites"); click(sa, "Refresh List")
lst = [n for n in names(sa) if n != "Refresh List"]
print("    All:", lst)
def entry(prefix): return next((n for n in lst if n.startswith(prefix)), None)
check("neutral FARP listed, neutral airfield not", entry("Neutral FARP [pad] (") is not None and entry("Neutral Field") is None)
check("FARP listed once (own + neutral lists)", len([n for n in lst if n.startswith("FARP Paris")]) == 1)
e = entry("CV Essex")
check("ship: [ship], bearing ~090, 5.0 NM, mission frequency 127.5 MHz AM",
      e is not None and re.match(r"CV Essex \[ship\] \((0[89]\d|1[01]\d)[MT] 5\.0 NM, 127\.5 MHz AM\)$", e))
e = entry("FARP Paris")
check("FARP: [pad], bearing ~180, 2.0 NM, 38.6 MHz FM", e is not None and re.match(r"FARP Paris \[pad\] \((1[6-9]\d)[MT] 2\.0 NM, 38\.6 MHz FM\)$", e))
check("no frequency in the mission: none shown", entry("Neutral FARP") is not None and "MHz" not in entry("Neutral FARP"))
clear(); click(sa, entry("CV Essex")); hook.execute("frames(3)")
check("ship divert: kind ship, pad geometry, frequency kept", mission.eval("CT.RADIO.divert.kind") == "ship"
      and mission.eval("CT.RADIO.divert.pad") is True and mission.eval("CT.RADIO.divert.freq.hz") == 127500000)
hook.execute("RADIO_CALLS = {}; LOG = {}"); clear()
click(tr, "VHF ATC (R-863)"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
print("    VHF ATC (R-863) (ship):", reqs, [x for x in msgs(mission) if "CV Essex" in x][:2])
check("ship VHF ATC (R-863) -> 'tune|VHF|127500000|CV Essex' (mission frequency, not the map's list)", reqs == ["tune|VHF|127500000|CV Essex"]
      and freq(hook, "VHF") == 127500000)
hook.execute("RADIO_CALLS = {}; LOG = {}"); clear()
click(tr, "UHF ATC (R-863)"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
check("ship UHF ATC (R-863): no request, 'not a UHF frequency, use R-863'", reqs == []
      and any("CV Essex is on 127.5 MHz AM - not a R-863 UHF frequency, use R-863" in x for x in msgs(mission)))
vi3 = names(vf)
mission.execute("DCSCREW_ATC = { seq = 300, id = -1, kind = 'carrier', name = 'Marshal', t = 0 }")   # 1.21: Marshal check-in
clear(); click(vf, [n for n in vi3 if n.startswith("Appr ")][0]); hook.execute("frames(3)")
m3 = msgs(mission)
print("    ship vectors:", m3[:2], "9719 =", mission.eval("trigger.misc.getUserFlag('9719')"), "9718 =", mission.eval("trigger.misc.getUserFlag('9718')"))
check("ship vectors: radio checked against the mission frequency (9719 = 10127500, R-863 on it -> status 1), vectors on",
      mission.eval("trigger.misc.getUserFlag('9719')") == 10127500 and mission.eval("trigger.misc.getUserFlag('9718')") == 101275001
      and not any("no radio on" in x or "Contact ATC" in x for x in m3) and mission.eval("CT.VEC.on") is True)
clear(); click(vf, "Stop Vectors"); hook.execute("frames(3)")
check("1.21: Stop Vectors ends the Marshal contact (6741 = 0)", mission.eval("trigger.misc.getUserFlag('6741')") == 0)
hook.execute("RADIO_CALLS = {}; LOG = {}"); clear()
hook.execute("RADIO_STUB.FREQ['VHF'] = 118450000"); hook.execute("frames(3)")
clear(); click(vf, [n for n in names(vf) if n.startswith("Appr ")][0]); hook.execute("frames(3)")
m4 = msgs(mission)
check("ship vectors, R-863 on Manston's 118.45 instead: 'no radio on CV Essex's ATC frequency', vectors off",
      any("no radio on CV Essex's ATC frequency" in x for x in m4) and mission.eval("CT.VEC.on") is not True
      and any(x.startswith("Copilot: Contact ATC to enable vectors - check in with Marshal / the ship's ATC; no radio on") for x in m4))
hook.execute("RADIO_STUB.FREQ['VHF'] = 127500000"); hook.execute("frames(3)")
print("== 6c. v0.05: ship heading first, the divert follows the ship")
mission.execute("ESS = ABS_OWN[2]")
check("ship: first pad direction = the ship's heading (grid 045), then 90 degrees apart",
      [round(mission.eval(f"CT.VEC.padEnds(ESS)[{i}].hdg")) % 360 for i in range(1, 5)] == [45, 135, 225, 315])
vi5 = names(vf); ap5 = [n for n in vi5 if n.startswith("Appr ")]
print("    ship approaches:", ap5)
check("ship menu: first 'Appr nnn (ship)', no '(wind)', labels <= 15 characters",
      len(ap5) == 4 and ap5[0].endswith(" (ship)") and not any("(wind)" in n for n in ap5) and all(len(n) <= 15 for n in ap5))
mission.execute("""MARKS = {}
local mtg = trigger.action.markToGroup
trigger.action.markToGroup = function(id, txt, pos, ...) MARKS[#MARKS + 1] = { id = id, txt = txt, x = pos.x, z = pos.z }; if mtg then return mtg(id, txt, pos, ...) end end""")
mission.execute("DCSCREW_ATC = { seq = 400, id = -1, kind = 'carrier', name = 'Marshal', t = 0 }")
clear(); click(vf, ap5[0]); hook.execute("frames(2)")
check("vectors on to the ship", mission.eval("CT.VEC.on") is True)
thr0 = (mission.eval("CT.VEC.rw.thr.x"), mission.eval("CT.VEC.rw.thr.z")); p0 = mission.eval("CT.VEC.pts[#CT.VEC.pts].p.z")
mission.execute("SHIP_POS = { x = 0, z = 9260 + 30 }"); hook.execute("frames(61)")
check("ship moved 30 m: nothing moved (under 50 m)", mission.eval("CT.VEC.rw.thr.z") == thr0[1] and len(mission.eval("MARKS")) == 0)
mission.execute("SHIP_POS = { x = 500, z = 9260 + 1000 }"); hook.execute("frames(61)")
mk = list(mission.eval("MARKS").values())
print("    after the ship moved:", [(m.txt, round(m.x), round(m.z)) for m in mk])
check("ship moved ~1.1 km: within 60 s the Nearest mark is redrawn at the ship",
      len(mk) >= 1 and abs(mk[-1].x - 500) < 1 and abs(mk[-1].z - 10260) < 1 and mk[-1].txt.startswith("Nearest"))
check("... the vector plan moved with it (pad point and final points)",
      abs(mission.eval("CT.VEC.rw.thr.x") - 500) < 1 and abs(mission.eval("CT.VEC.rw.thr.z") - 10260) < 1
      and abs(mission.eval("CT.VEC.pts[#CT.VEC.pts].p.z") - (p0 + 1000)) < 1 and mission.eval("CT.VEC.on") is True)
check("... and the reference kept for the stop moved too", abs(mission.eval("CT.VEC.ref.pos.z") - 10260) < 1)
clear(); click(vf, "Stop Vectors"); hook.execute("frames(3)")
mission.execute("SHIP_POS = { x = 900, z = 11000 }; SHIP_HDG = 90"); hook.execute("frames(61)")
mk = list(mission.eval("MARKS").values())
ap6 = [n for n in names(vf) if n.startswith("Appr ")]
check("vectors off: the mark still follows, the approach headings follow the ship's new course",
      abs(mk[-1].x - 900) < 1 and abs(mk[-1].z - 11000) < 1 and ap6 != ap5 and ap6[0].endswith(" (ship)"))
mission.execute("SHIP_POS = nil; SHIP_HDG = 45")

clear(); click(vf, "Stop Vectors"); hook.execute("frames(3)")
clear(); click(sa, entry("FARP Paris")); hook.execute("frames(3)")
hook.execute("RADIO_CALLS = {}; LOG = {}")
click(tr, "FM ATC (R-828)"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
check("FARP FM ATC (R-828) -> 'tune|FM|38600000|FARP Paris'", reqs == ["tune|FM|38600000|FARP Paris"])
clear(); click(sa, entry("Neutral FARP")); hook.execute("frames(3)")
hook.execute("RADIO_CALLS = {}; LOG = {}")
click(tr, "VHF ATC (R-863)"); hook.execute("frames(12)")
reqs = [l.split("radio request: ", 1)[1] for l in hook.eval("LOG").values() if "radio request: " in l]
check("FARP without a mission frequency -> map list request 'af|VHF|42|Neutral FARP' (as v0.02)", reqs == ["af|VHF|42|Neutral FARP"])
check("mission frequencies logged", any("ship / FARP radio frequencies read from the mission" in l for l in mission.eval("LOG").values()))

# without the mod: no request, a message instead
mission.execute("trigger.action.setUserFlag('9725', 0)")
mission.execute("MSG = {}"); click(rm, "Say frequencies")
check("without the mod (9725 = 0): 'radio tuning needs the DCSCrew mod'", any("radio tuning needs the DCSCrew mod" in x for x in msgs(mission)))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
