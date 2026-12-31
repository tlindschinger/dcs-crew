# Offline test of the v1.24 waypoint box (Common\Waypoint\Waypoint.lua) and its crew-script side
# (DCSCREW_WPT in the four crew scripts):
#   1. the crew scripts: a waypoint handed over as Waypoint.lua sends it becomes a mark with the
#      tag, the active marker (Direct to), listed under DCT Marker; LZ label / LZ brief (once) in the
#      helicopters; a markToGroup that fires the event at once does not list it twice; idle slot
#   2. the module alone (stand-in ctx): parse + map conversions, info line (lat/long, elevation,
#      bearing / distance / time, NM or km), the confirm step (Use = Check first), tag cycling,
#      "WPT n" names, the crew code, no crew -> the strip-map diversion text, nothing -> a message
#   3. the hook (test/common/env.py): the crew window's waypoint row in a UH-1H with the Copilot
#      loaded: Check, Use, the Copilot's "Direct to"; the F10 crosshair key from the config,
#      Capture (Export camera) into the box, Use from the crosshair window, export off
# Stand-ins only, not DCS.
import os, re, lupa.lua51 as L
from env import make_root, Env, check, done, put
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
WPDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "Waypoint") + "/"
BLOCK = ("Metric: X-00210739 Z-00717980\n"
         "Lat Long Standard: N 52°17'15\"   E  9°56'12\"\n"
         "Lat Long Precise: N 52°17'15.68\"   E  9°56'12.78\"\n"
         "Lat Long Decimal Minutes: N 52°17.261'   E  9°56.213'\n"
         "MGRS GRID: 32 U NC 63903 93450\n"
         "Altitude: 81 m / 267 feet")

# a flat stand-in map round the Germany sample: 1 deg lat = 111 km, 1 deg lon = 68 km
CONV = r'''
LAT0, LON0, X0, Z0 = 52.287689, 9.936883, -210739, -717980
function conv_ll(x, z) return LAT0 + (x - X0) / 111000, LON0 + (z - Z0) / 68000 end
function conv_xz(lat, lon) return X0 + (lat - LAT0) * 111000, Z0 + (lon - LON0) * 68000 end
'''

def module(extra=""):
    lua = L.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(CONV)
    lua.execute(r'''
LOG, SENT, DIVERTS, STATUS = {}, {}, {}, {}
CREW, UNITS, SELF_OK, ALLOWED = "Copilot", "imperial", true, true
EX = {
  LoIsOwnshipExportAllowed = function() return ALLOWED end,
  LoGetSelfData = function() if not SELF_OK then return nil end
    local la, lo = conv_ll(-210739 - 18520, -717980)
    return { Position = { x = -210739 - 18520, y = 500, z = -717980 }, LatLongAlt = { Lat = la, Long = lo, Alt = 500 } } end,
  LoGetVectorVelocity = function() return { x = 51.44, y = 0, z = 0 } end,     -- 100 kt north
  LoGeoCoordinatesToLoCoordinates = function(lon, lat) local x, z = conv_xz(lat, lon); return { x = x, z = z } end,
  LoLoCoordinatesToGeoCoordinates = function(x, z) local a, b = conv_ll(x, z); return { latitude = a, longitude = b } end,
  LoGetAltitude = function() return 55 end,
  LoGetCameraPosition = function() return { p = { x = -200000, y = 3000, z = -700000 } } end,
}
CREWDIV = {}
SM = { crewDivertFor = function(w) CREWDIV[#CREWDIV + 1] = w end, onDivert = function(t) DIVERTS[#DIVERTS + 1] = t end, wptDivert = function(t) DIVERTS[#DIVERTS + 1] = "W:" .. t end }
function widget(t) local w = { text = t or "" }
  function w:setText(s) self.text = s end; function w:getText() return self.text end
  function w:addMouseUpCallback(f) self.cb = f end; function w:click() self.cb(self) end
  function w:addFocusCallback(f) self.fcb = f end; function w:addKeyDownCallback(f) self.kcb = f end
  function w:getFocused() return self.focused end; function w:setFocused(v) self.focused = v end
  return w end
PANEL = { WptEdit = widget(), WptTag = widget("x"), WptCheck = widget(), WptUse = widget(), WptInfo = widget() }
''' + extra)
    make = lua.eval("function(p) return dofile(p) end")(WPDIR + "Waypoint.lua")
    ctx = lua.eval(r'''function(dir) return {
  log = function(m) LOG[#LOG + 1] = m end, now = function() return 0 end, dir = dir,
  addClick = function(w, f) w:addMouseUpCallback(f) end,
  lockKeyboard = function() LOCKED = true end, unlockKeyboard = function() LOCKED = false end,
  Export = function() return EX end,
  crewOn = function() return CREW end,
  toCrew = function(code) SENT[#SENT + 1] = code; return true end,
  units = function() return UNITS end,
  stripMap = function() return SM end,
  theatre = function() return "GermanyCW" end,
  magVar = function() return MAGVAR end,      -- v1.24 merge: nil = no variation (true bearing, T)
  clock = function() return 9 * 3600 + 30 * 60 end,
  status = function(t) STATUS[#STATUS + 1] = t end,
} end''')(WPDIR)
    lua.globals().WP = make(ctx)
    return lua

# ---------------------------------------------------------------- 1. crew scripts
print("== 1. The crew scripts take the waypoint")
AC = [("Mosquito", "mosquito", "Mosquito_NavigatorAI.lua", "Navigator", False),
      ("UH-1H", "huey", "Huey_CopilotAI.lua", "Copilot", True),
      ("Mi-8MT", "mi8", "Mi8_CopilotAI.lua", "Copilot", True),
      ("OH-6A", "oh6", "OH6_CopilotAI.lua", "Copilot", True)]
W = module()
def crew_code(text, tag, idx):
    pv = W.eval("function(t, g) return WP.check(t, g) end")(text, tag)
    return W.eval("function(pv, i) return WP.crewCode(pv, i) end")(pv, idx)
code_tgt = crew_code("Bridge " + BLOCK.replace("\n", " "), "TGT", 903001)
code_lz = crew_code("Bravo N52 17.261 E009 56.213", "LZ", 903002)
code_plain = crew_code("Bridge N52 17.261 E009 56.213", "None", 903003)
check("crew code: an S_EVENT_MARK_ADDED-like event, text = the tag", "S_EVENT_MARK_ADDED" in code_tgt and 'text = "TGT"' in code_tgt
      and 'wptLabel = "Bridge"' in code_tgt and "idx = 903001" in code_tgt and "x = -210739.0" in code_tgt and "y = 81.0" in code_tgt)
check("crew code: no tag -> text = the label", 'text = "Bridge"' in code_plain and "wptTag = nil" in code_plain)
for key, d, script, crew, heli in AC:
    def fresh():
        m = L.LuaRuntime(unpack_returned_tuples=True)
        m.execute(open(os.path.join(TOP, "test", d, "harness.lua"), encoding="utf-8").read())
        m.execute(open(os.path.join(TOP, "mission", script), encoding="utf-8").read())
        m.execute("runUntil(3); MSG = {}")
        return m
    m = fresh()
    check(f"{key}: DCSCREW_WPT['{key}'] defined", m.eval(f"type(DCSCREW_WPT and DCSCREW_WPT[{key!r}])") == "function")
    root = m.eval(f"find(nil, {crew!r})")
    sel = root and m.eval(f"find({root.id}, 'DCT Marker')")
    m.execute(code_tgt)
    msgs = list(m.eval("MSG").values())
    items = [c.name for c in m.eval(f"children({sel.id})").values()] if sel else []
    check(f"{key}: TGT listed under DCT Marker {items}", "TGT" in items)
    check(f"{key}: '{crew}: Direct to TGT'", any(f"{crew}: Direct to TGT" in x for x in msgs))
    check(f"{key}: no script error", not any(l.startswith(("ERR", "SCHEDERR")) for l in m.eval("LOG").values()))
    m.execute("MSG = {}"); m.execute(code_lz)
    msgs = list(m.eval("MSG").values())
    items = [c.name for c in m.eval(f"children({sel.id})").values()] if sel else []
    if heli:
        check(f"{key}: LZ with a label -> 'LZ Bravo' {items}", "LZ Bravo" in items and any("Direct to LZ Bravo" in x for x in msgs))
    else:
        check(f"{key}: LZ -> 'LZ' {items}", "LZ" in items and any("Direct to LZ" in x for x in msgs))
    # markToGroup that sends the event at once (as DCS is ASSUMED to): listed once
    m = fresh()
    m.execute("trigger.action.markToGroup = function(idx, text, pos, gid) MTG = (MTG or 0) + 1; "
              "fire({id = 25, idx = idx, text = text, pos = pos, coalition = -1, groupID = gid}) end")
    m.execute(code_tgt)
    items = [c.name for c in m.eval(f"children({sel.id})").values()] if sel else []
    check(f"{key}: markToGroup with the player's group, listed once {items}", m.eval("MTG") == 1 and items.count("TGT") == 1)
    m.execute("MSG = {}; mist = mist or {}; mist.client = true; MTG = 0")
    m.execute(code_plain)
    items = [c.name for c in m.eval(f"children({sel.id})").values()] if sel else []
    check(f"{key}: MP client world (mist.client): no markToGroup, listed by the handler {items}",
          m.eval("MTG") == 0 and "Bridge" in items)
    if heli:
        # minor fix 10 (Toni's MP client log, Mi-8): the LZ brief once per DCT waypoint, not twice
        def briefs(m): return [x for x in m.eval("MSG").values() if "LZ Bravo brief" in x]
        LATER = "fire({id = 25, idx = 903002, text = 'LZ', wptTag = 'LZ', wptLabel = 'Bravo', pos = {x = 0, y = 0, z = 0}, coalition = -1, groupID = PLAYER_GROUP_ID})"
        m = fresh(); m.execute(code_lz)        # host, markToGroup event comes later (stand-in: none yet)
        check(f"{key}: host, mark event later: one LZ brief", len(briefs(m)) == 1 and any("Direct to LZ Bravo" in x for x in m.eval("MSG").values()))
        m.execute("MSG = {}; " + LATER.replace("text = 'LZ'", "text = 'LZ Bravo'"))
        check(f"{key}: host, the later mark event: no second brief", briefs(m) == [])
        m = fresh()
        m.execute("trigger.action.markToGroup = function(idx, text, pos, gid) MTG = (MTG or 0) + 1; "
                  "fire({id = 25, idx = idx, text = text, pos = pos, coalition = -1, groupID = gid}) end")
        m.execute(code_lz)
        check(f"{key}: host, markToGroup event at once: one LZ brief", m.eval("MTG") == 1 and len(briefs(m)) == 1)
        m = fresh(); m.execute("mist = mist or {}; mist.client = true"); m.execute(code_lz)
        check(f"{key}: MP client (no markToGroup): one LZ brief (was two)", len(briefs(m)) == 1)
        m = fresh(); m.execute("mist = mist or {}; mist.client = true"); m.execute(code_tgt); m.execute("MSG = {}"); m.execute(code_lz)
        check(f"{key}: MP client, another marker active first: one LZ brief", len(briefs(m)) == 1
              and any("Direct to LZ Bravo" in x for x in m.eval("MSG").values()))

# ---------------------------------------------------------------- 2. the module
print("== 2. Waypoint.lua with a stand-in ctx")
W = module()
ev = W.eval
pv = ev("function(t) return WP.check(t, 'None') end")(BLOCK)
check("copy block: x/z from the Metric line, elevation 81 m", pv.x == -210739 and pv.z == -717980 and pv.y == 81 and pv.src == "metric")
check("  lat/long from the map (x/z -> lat/long)", abs(pv.lat - 52.287689) < 1e-6)
check(f"  name WPT 1, info '{pv.info}'", pv.name == "WPT 1" and "N52°17.261' E009°56.213'" in pv.info and "266 ft" in pv.info)
check("  bearing / distance / time from the aircraft (10 NM south, 100 kt)", re.search(r"- 360°T 10\.0 NM 6 min", pv.info))
W.execute("MAGVAR = 3")
pv = ev("function(t) return WP.check(t, 'None') end")(BLOCK)
check(f"  v1.24: magnetic with the variation (3 E: 357°M) '{pv.info}'", re.search(r"- 357°M 10\.0 NM 6 min", pv.info))
W.execute("MAGVAR = -10")
pv = ev("function(t) return WP.check(t, 'None') end")(BLOCK)
check(f"  v1.24: 10 W: 010°M '{pv.info}'", re.search(r"- 010°M 10\.0 NM", pv.info))
W.execute("MAGVAR = nil")
pv = ev("function(t) return WP.check(t, 'IP') end")("Hill N52 17.261 E009 56.213")
check("lat/long typed: x/z from the map, ground height 55 m, tag", abs(pv.x - -210739) < 2 and abs(pv.z - -717980) < 2 and pv.y == 55
      and pv.name == "Hill" and pv.tag == "IP" and pv.info.startswith("Hill (IP):"))
W.execute("UNITS = 'metric'")
pv = ev("function(t) return WP.check(t) end")(BLOCK)
check(f"metric: m and km '{pv.info}'", "81 m" in pv.info and re.search(r"18\.[56] km", pv.info))
W.execute("UNITS = 'imperial'; SELF_OK = false")
pv = ev("function(t) return WP.check(t) end")(BLOCK)
check(f"no own position: no bearing '{pv.info}'", "°T" not in pv.info)
W.execute("SELF_OK = true")
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("nothing here")
check(f"no position -> why '{r[2]}'", r[1] is None and r[2])
W.execute("EX.LoGeoCoordinatesToLoCoordinates = nil")
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("N52 17.261 E009 56.213")
check(f"lat/long without a conversion -> says so '{r[2]}'", r[1] is None and "Metric" in r[2])
W.execute("EX.LoGeoCoordinatesToLoCoordinates = function(lon, lat) local x, z = conv_xz(lat, lon); return { x = x, z = z } end")
# v1.38 e (Toni, 17 Dec: W for E on the Caucasus): the wrong-hemisphere hint
W.execute("EX.LoGeoCoordinatesToLoCoordinates = function(lon, lat) if lon < 0 then return nil end local x, z = conv_xz(lat, lon); return { x = x, z = z } end")
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("N52 17.261 W009 56.213")
check(f"v1.38 e: W typed for E (no conversion there) -> '{r[2]}'",
      r[1] is None and r[2] == "W009°56.213' is off this map - did you mean E009°56.213'?")
W.execute("EX.LoGeoCoordinatesToLoCoordinates = function(lon, lat) local x, z = conv_xz(lat, lon); return { x = x, z = z } end")
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("S52 17.261 E009 56.213")
check(f"v1.38 e: S typed for N (converts, but 11,600 km away) -> '{r[2]}'",
      r[1] is None and r[2] == "S52°17.261' is off this map - did you mean N52°17.261'?")
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("S52 17.261 W009 56.213")
check(f"v1.38 e: both swapped -> the whole position '{r[2]}'",
      r[1] is None and r[2].startswith("S52°17.261' W009°56.213' is off this map - did you mean N52°17.261' E009°56.213'"))
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("N52 17.261 E009 56.213")
check("v1.38 e: the right point: no hint", r[1] is not None)
r = ev("function(t) local a, b = WP.check(t); return {a, b} end")("N10 00.000 E120 00.000")
check(f"v1.38 e: far off and no swap helps -> taken as typed (no hint) ", r[1] is not None or "did you mean" not in (r[2] or ""))

print("   the box")
W.execute("B = WP.attach(PANEL, 'crew')")
check("attach: tag button reads None", ev("PANEL.WptTag.text") == "None")
W.execute("PANEL.WptEdit:setText(...)", ) if False else W.eval("function(t) PANEL.WptEdit:setText(t) end")(BLOCK)
W.execute("PANEL.WptUse:click()")
check("Use before Check = the confirm step: shows the point, sends nothing",
      ev("#SENT") == 0 and ev("PANEL.WptInfo.text").endswith("- Use?") and "WPT 1" in ev("PANEL.WptInfo.text"))
W.execute("PANEL.WptTag:click()")
check("tag cycles None -> TGT, the info follows", ev("PANEL.WptTag.text") == "TGT" and "(TGT)" in ev("PANEL.WptInfo.text"))
W.execute("PANEL.WptUse:click()")
check("Use: sent to the crew", ev("#SENT") == 1 and 'text = "TGT"' in ev("SENT[1]") and "Direct to TGT WPT 1 - sent to the Copilot" == ev("PANEL.WptInfo.text"))
check("  status line in the crew window too", ev("STATUS[#STATUS]") == ev("PANEL.WptInfo.text"))
check("v1.26: Use also asks the crew for the diversion strip map", ev("#CREWDIV") == 1 and ev("CREWDIV[1]") == "TGT WPT 1" and ev("#DIVERTS") == 0)
check("v1.34: Use clears the entry box, ready for the next point", ev("PANEL.WptEdit.text") == "")
W.execute("PANEL.WptUse:click()")
check("Use again: Check first again (no double send)", ev("#SENT") == 1)
W.execute("for i = 1, 5 do PANEL.WptTag:click() end")
W.execute("PANEL.WptCheck:click()")
check("v1.34: Check on the cleared box says it's empty, sends nothing", ev("#SENT") == 1 and "empty" in ev("PANEL.WptInfo.text"))
W.eval("function(t) PANEL.WptEdit:setText(t) end")(BLOCK)
W.execute("PANEL.WptCheck:click(); PANEL.WptUse:click()")
check("next point: WPT 2, tag back to None, text = WPT 2", ev("#SENT") == 2 and 'text = "WPT 2"' in ev("SENT[2]"))
W.execute("PANEL.WptEdit.focused = true; PANEL.WptEdit.fcb(PANEL.WptEdit)")
check("focus locks the keyboard", ev("LOCKED") is True)
W.execute("PANEL.WptEdit.kcb(PANEL.WptEdit, 'escape')")
check("Escape unlocks", ev("LOCKED") is False)
W.eval("function(t) PANEL.WptEdit:setText(t) end")("x -200000 z -700000")
W.execute("PANEL.WptEdit.kcb(PANEL.WptEdit, 'return')")
check("Enter = Check", "WPT 3" in ev("PANEL.WptInfo.text") and ev("#SENT") == 2)

print("   no crew")
W.execute("CREW = nil; PANEL.WptUse:click()")
d = ev("DIVERTS[1]") or ""
check("no crew: strip-map diversion (wptDivert) from PPOS to the point", d.startswith("W:g,Divert\nt,GermanyCW\nf,FIX 09:30\nw,1,-229259,-717980,"))
check(f"  second point = the waypoint, 100 kt", "\nw,2,-200000,-700000," in d and d.rstrip().endswith(",100,WPT 3"))
check("v1.34: strip-map Use clears the box too", ev("PANEL.WptEdit.text") == "")
W.eval("function(t) PANEL.WptEdit:setText(t) end")("x -200000 z -700000")
W.execute("SM.wptDivert = nil; PANEL.WptCheck:click(); PANEL.WptUse:click()")
check("older strip map (no wptDivert): onDivert", (ev("DIVERTS[2]") or "").startswith("g,Divert"))
W.eval("function(t) PANEL.WptEdit:setText(t) end")("x -200000 z -700000")
W.execute("SM = nil; PANEL.WptCheck:click(); PANEL.WptUse:click()")
check("v1.34: nothing sent - the box keeps the text", ev("PANEL.WptEdit.text") == "x -200000 z -700000")
check("no crew, no strip map: says so", ev("PANEL.WptInfo.text") == "No crew and no strip map for this aircraft")

print("   crosshair capture")
W2 = module()
W2.execute("B = WP.attach(PANEL, 'stripmap')")
t = W2.eval("WP.captureToBoxes()")
check(f"capture: '{t}'", t == "MARK 1 Metric: X-200000 Z-700000 Altitude: 55 m")
check("  into the box, checked", W2.eval("PANEL.WptEdit.text") == t and W2.eval("PANEL.WptInfo.text").startswith("MARK 1:"))
W2.execute("ALLOWED = false")
r = W2.eval("function() local a, b = WP.captureToBoxes(); return {a, b} end")()
check(f"export off: no capture, says why '{r[2]}'", r[1] is None and "export" in r[2] and "export" in W2.eval("PANEL.WptInfo.text"))
W2.execute("ALLOWED = true; WP.reset()")
check("reset: MARK numbering again from 1", W2.eval("WP.capture()").startswith("MARK 1 "))

# ---------------------------------------------------------------- 3. the hook
print("== 3. In the hook: crew window row and the F10 crosshair (UH-1H, Copilot loaded)")
root = make_root()
put(root + "/Config/DCSCrewConfig.lua", 'config = { crosshairHotkey = "Ctrl+Shift+F" }\n')
e = Env(root)
e.run(r'''
local D = require("DialogLoader"); local o = D.spawnDialogFromFile
D.spawnDialogFromFile = function(p) local w = o(p); if p:find("Crosshair") then XHWIN = w end; return w end
''')
e.run(CONV)
e.run(r'''
local base = Export
Export = setmetatable({
  LoGetSelfData = function() local la, lo = conv_ll(-229259, -717980)
    return { Position = { x = -229259, y = 500, z = -717980 }, LatLongAlt = { Lat = la, Long = lo, Alt = 500 }, Name = TYPE, Flags = { Born = true } } end,
  LoLoCoordinatesToGeoCoordinates = function(x, z) local a, b = conv_ll(x, z); return { latitude = a, longitude = b } end,
  LoGeoCoordinatesToLoCoordinates = function(lon, lat) local x, z = conv_xz(lat, lon); return { x = x, z = z } end,
  LoGetAltitude = function() return 55 end,
  LoGetVectorVelocity = function() return { x = 0, y = 0, z = 0 } end,
  LoGetCameraPosition = function() return { p = { x = -200000, y = 3000, z = -700000 } } end,
  LoIsOwnshipExportAllowed = function() return not EXPORT_OFF end,
}, { __index = base })
''')
e.mission.execute("PLAYER_TYPE = 'UH-1H'")      # the Mosquito harness's player unit, as a UH-1H
e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(8)
check("waypoint module loaded, F10 point key logged", e.logs("waypoint box loaded (F10 point key Ctrl+Shift+F)"))
check("crew window box attached", e.logs("waypoint: box in the crew window"))
check("Copilot loaded in the mission", e.mission.eval("type(DCSCREW_WPT and DCSCREW_WPT['UH-1H'])") == "function")
e.press("Ctrl+v"); e.frames(0.3)
mb = "WINDOW.MenuBox"
check("rows at y 506 / 532 in the 558 px menu panel",
      e.ev(f"{mb}.WptEdit.y") == 506 and e.ev(f"{mb}.WptUse.y") == 506 and e.ev(f"{mb}.WptInfo.y") == 532 and e.ev(f"{mb}.h") == 558)
check("v1.26: 'Manual WP:' label left of the entry box",
      e.ev(f"{mb}.LblWpt.text") == "Manual WP:" and e.ev(f"{mb}.LblWpt.y") == 506
      and e.ev(f"{mb}.LblWpt.x") + e.ev(f"{mb}.LblWpt.w") < e.ev(f"{mb}.WptEdit.x"))
e.hook.eval("function(t) WINDOW.MenuBox.WptEdit:setText(t) end")("LZ Bravo " + BLOCK)
for _ in range(3): e.run(f"{mb}.WptTag:click()")      # None -> TGT -> IP -> LZ
e.run(f"{mb}.WptCheck:click()")
info = e.ev(f"{mb}.WptInfo.text")
# v1.24 merge: magnetic from the strip map's variation (this harness: no DCS magvar module -> map estimate 6 E)
check(f"Check (magnetic): '{info}'", info.startswith("LZ Bravo (LZ): N52°17.261' E009°56.213' 266 ft - 354°M 10.0 NM") and info.endswith("Use?"))
e.mission.execute("MSG = {}")
e.run(f"{mb}.WptUse:click()"); e.frames(0.5)
sent = [c for c in e.scripts_sent() if "DCSCREW_WPT" in c]
check("Use: one a_do_script with DCSCREW_WPT", len(sent) == 1)
msgs = list(e.mission.eval("MSG").values())
check(f"the Copilot: 'Direct to LZ Bravo' {msgs[-3:]}", any("Copilot: Direct to LZ Bravo" in x for x in msgs))
check("info line", e.ev(f"{mb}.WptInfo.text") == "Direct to LZ Bravo - sent to the Copilot")
check("v1.34: the crew-window box is cleared after Use", e.ev(f"{mb}.WptEdit.text") == "")
check("v1.26: diversion map asked from the Copilot (flag = 2)", e.logs("diversion map asked from the Copilot"))
e.frames(5)
check(f"v1.26: the Copilot folds the diversion map to LZ Bravo {[l for l in e.log() if "diversion" in l][-3:]}",
      any("diversion map" in l and "> LZ Bravo" in l for l in e.log()))

print("   crosshair")
check("Ctrl+Shift+F bound", "Ctrl+Shift+F" in e.hot())
e.press("Ctrl+Shift+F"); e.frames(0.2)
check("crosshair window shown", e.ev("XHWIN ~= nil and XHWIN.visible") is True)
check("centred: the cross (130, 22 + 48) at the screen centre 960, 540",
      e.ev("XHWIN.x") == 960 - 130 and e.ev("XHWIN.y") == 540 - 22 - 48)
check("hint in the crosshair info line", "Capture" in (e.ev("XHWIN.XhInfo.text") or ""))
e.run("XHWIN.XhCapture:click()")
check(f"Capture -> MARK 1 in the crew box: {e.ev(mb + '.WptEdit.text')!r}",
      e.ev(f"{mb}.WptEdit.text") == "MARK 1 Metric: X-200000 Z-700000 Altitude: 55 m" and e.ev(f"{mb}.WptInfo.text").startswith("MARK 1 (LZ):"))
check("  and in the crosshair window", (e.ev("XHWIN.XhInfo.text") or "").startswith("MARK 1:"))
e.run("XHWIN.XhTag:click()")
e.mission.execute("MSG = {}")
e.run("XHWIN.XhUse:click()"); e.frames(0.3)
msgs = list(e.mission.eval("MSG").values())
check(f"Use in the crosshair window: 'Direct to TGT' {msgs[-2:]}", any("Copilot: Direct to TGT" in x for x in msgs))
e.press("Ctrl+Shift+F"); e.frames(0.2)
check("key again: crosshair hidden", e.ev("XHWIN.visible") is False)
e.run("EXPORT_OFF = true"); e.press("Ctrl+Shift+F"); e.frames(0.2)
check("export off: says so", "export" in (e.ev("XHWIN.XhInfo.text") or "").lower())
e.run("XHWIN.XhCapture:click()")
check("  Capture does nothing", e.ev(f"{mb}.WptEdit.text").startswith("MARK 1 ") and "export" in e.ev(f"{mb}.WptInfo.text"))
e.run("HANDLER.onSimulationStop()")
check("mission stop: crosshair hidden", e.ev("XHWIN.visible") is False)
# v1.58: no crosshairHotkey in the config -> the default Alt+v; "" -> off
for cfg, want in (("config = { }\n", "Alt+v"), ('config = { crosshairHotkey = "" }\n', "none")):
    r2 = make_root(); put(r2 + "/Config/DCSCrewConfig.lua", cfg)
    e2 = Env(r2); e2.mission.execute("PLAYER_TYPE = 'UH-1H'"); e2.frames(1)
    e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e2.frames(8)
    check(f"v1.58: {cfg.strip()} -> F10 point key {want}", e2.logs(f"waypoint box loaded (F10 point key {want})"))
done()
