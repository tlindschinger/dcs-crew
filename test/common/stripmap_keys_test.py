# DCSCrew v1.21 offline test (v1.20 + PENDING items 1-3): the strip map's keys and its Options panel.
#   v1.23: the key boxes and Apply buttons moved to DCS Options > Special > DCSCrew; the panel
#   shows the keys (KeysInfo). The tile drop-down starts with "Use Special page setting" (no
#   in-game pick), then "Automatic" (saved in-game as "*automatic*"), then the files. Sections
#   2-6 are v1.23; the v1.21 key-box checks are gone with the boxes.
#   v1.21: Map on/off key (stripMapHotkey) in the panel beside Prev/Next, in step with the crew
#   Settings box EditHk3; "Apply: All Aircraft" / "Apply: This Aircraft" buttons in place of the
#   scope toggle; the tiles chooser is a drop-down; Browse... (DCS FileDialog, ASSUMED - here a
#   stand-in) or a path box + Use for an .mbtiles file in any folder, saved per map.
#   v1.24: the drop-down and the read-only list are one clickable row per choice (MapRow1..8,
#   More... for paging, each click logged); Browse... is gone (no file dialog in the hook).
# The v1.20 list:
#   1. defaults Ctrl+Shift+[ / ] saved at the top level of DCSCrewConfig.lua, bound in every aircraft
#   2. Options button: the panel replaces the picture, the button reads Back, only Back + Close show
#   3. Apply for all aircraft: saved, the new keys work at once, the old ones go quiet
#   4. "Apply to this aircraft only": stripMapKeysByAircraft[<type>], wins over the shared pair,
#      other aircraft keep the shared keys; kept after a restart (config load)
#   5. switching back to all aircraft offers "Clear own keys"; clearing removes the override
#   6. checks: modifier needed, Prev <> Next, not the window / strip-map hotkey, not a profile
#      hotkey (all aircraft: every profile's; this aircraft: only its own), empty = no key
#   7. the crew Options panel can't take a strip-map leg key
#   8. Defaults button; typing in a key box locks DCS keys, Back unlocks
#   9. map tiles chooser: Automatic + covering files from maps_index.txt / the Maps folder,
#      choice saved per map, "Use and rebuild" passes --mbtiles-force; status shows the file in use
# Stand-ins only (test/common/env.py), not DCS: whether DCS accepts "Ctrl+Shift+[" / "]" as
# hotkey names (addHotKeyCallback) is ASSUMED.
import os
from env import make_root, Env, check, done, put

O = "SMWINDOW.OptBox."
def new_env(root=None):
    e = Env(root or make_root())
    e.run('''CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end''')
    e.frames(2)
    return e
def fly(e, t): e.run(f"HANDLER.onMissionLoadEnd(); TYPE = '{t}'"); e.frames(2)
def cfg(e, expr): return e.ev("SAVED_CONFIG" + expr)
def opt(e, w): return e.ev(O + w)
def open_options(e):
    # the map key in use (it changes in this test); a key with no action does nothing
    for k in ["Ctrl+Shift+j", "Ctrl+Alt+m", "Ctrl+Alt+3", "Ctrl+Alt+k", "Ctrl+Alt+l", "Ctrl+Alt+u", "Ctrl+Alt+v"]:
        if e.ev("SMWINDOW ~= nil and SMWINDOW.MapBox.visible"): break
        if k in e.hot(): e.press(k); e.frames(0.3)
    if not e.ev("SMWINDOW.OptBox.visible"): e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)
def keys(e, p, n, m=None, scope="All"):
    e.run(O + f"EditKeyPrev:setText({p!r})"); e.run(O + f"EditKeyNext:setText({n!r})")
    if m is not None: e.run(O + f"EditKeyMap:setText({m!r})")
    e.run(O + f"BtnApply{scope}:click()"); e.frames(0.2)
def info(e): return opt(e, "OptInfo.text")
def acts(e, key):  # what a key does now
    n = len(e.logs(f"hotkey {key} pressed"))
    if key not in e.hot(): return None
    e.press(key); e.frames(0.1)
    l = e.logs(f"hotkey {key} pressed")
    return l[-1].split("(")[-1].rstrip(")") if len(l) > n else None

print("== 1. Defaults")
root = make_root()
e = new_env(root)
check("top level stripMapKeyPrev / Next = Ctrl+Shift+[ / ], stripMapHotkey Ctrl+Shift+j",
      cfg(e, ".stripMapKeyPrev") == "Ctrl+Shift+[" and cfg(e, ".stripMapKeyNext") == "Ctrl+Shift+]" and cfg(e, ".stripMapHotkey") == "Ctrl+Shift+j")
check("stripMapKeysByAircraft and stripMapMbtilesForced saved as empty tables",
      e.ev("type(SAVED_CONFIG.stripMapKeysByAircraft)") == "table" and e.ev("type(SAVED_CONFIG.stripMapMbtilesForced)") == "table")
fly(e, "F-16C_50")
check("bound in an aircraft without a profile", acts(e, "Ctrl+Shift+[") == "smprev" and "Ctrl+Shift+j" in e.hot())
check("hotkeys log line names the leg keys", e.logs("strip-map legs Ctrl+Shift+[ / Ctrl+Shift+]"))

print("== 2. Options button, the panel (v1.23: keys shown, set on the Special page)")
open_options(e)
check("OptBox shown, picture hidden", opt(e, "visible") is True and e.ev("SMWINDOW.MapPic.visible") is False)
check("bottom row: only Back + Close (row 2 hidden too)", e.ev("SMWINDOW.MapBox.BtnOptions.text") == "Back"
      and [n for n in ["BtnPrev", "BtnNext", "BtnFollow", "BtnRebuild", "BtnDivert", "BtnClock", "BtnVectors", "LblRow2"]
           if e.ev(f"SMWINDOW.MapBox.{n}.visible")] == []
      and e.ev("SMWINDOW.MapBox.BtnClose.visible") is True)
check("v1.23: no key boxes, Apply, Defaults or Clear own keys in the panel",
      all(e.ev(O + n) is None for n in ["EditKeyMap", "EditKeyPrev", "EditKeyNext", "BtnApplyAll", "BtnApplyThis",
                                       "BtnKeysDefault", "BtnClearOverride", "LblKeyMap", "LblKeyPrev", "LblKeyNext"]))
check("title points to the Special page", opt(e, "LblKeys.text") == "Strip-map keys: DCS Options > Special > DCSCrew")
check("KeysInfo: the three keys, all aircraft; v1.24 third line: the clock knob key (none)", opt(e, "KeysInfo.text") ==
      "Map on/off: Ctrl+Shift+j   Prev leg: Ctrl+Shift+[\nNext leg: Ctrl+Shift+]   (all aircraft)\nClock knob: none (all aircraft)")
check("info: keys now + where to set them", "Keys now: Map on/off Ctrl+Shift+j, Prev leg Ctrl+Shift+[, Next leg Ctrl+Shift+] (all aircraft)"
      " - set on DCS Options > Special > DCSCrew" in info(e))
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)
check("Back: picture again, Options text back", opt(e, "visible") is False and e.ev("SMWINDOW.MapPic.visible") is True
      and e.ev("SMWINDOW.MapBox.BtnOptions.text") == "Options")

PAGE = '''PAGEV, SETS = {}, {}
package.loaded["Options.Data"] = { getPlugin = function(p, k) return PAGEV[k] end,
  setPlugin = function(p, k, v) SETS[#SETS+1] = k; PAGEV[k] = v end, saveChanges = function() end }'''
def page_env(root=None):
    e = Env(root or make_root())
    e.run('''CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end''')
    e.run(PAGE); e.frames(2)
    return e

print("== 3. The Special page sets the shared keys; the panel shows them")
e = page_env(); fly(e, "F-16C_50")
e.run('PAGEV.kMapDefault = "Ctrl+Alt+m"; PAGEV.kPrevDefault = "Ctrl+Alt+,"; PAGEV.kNextDefault = "Ctrl+Alt+."'); e.frames(2.5)
check("saved at the top level", cfg(e, ".stripMapKeyPrev") == "Ctrl+Alt+," and cfg(e, ".stripMapKeyNext") == "Ctrl+Alt+."
      and cfg(e, ".stripMapHotkey") == "Ctrl+Alt+m")
check("new keys work at once, old ones quiet", acts(e, "Ctrl+Alt+.") == "smnext" and acts(e, "Ctrl+Shift+]") is None
      and acts(e, "Ctrl+Shift+j") is None)
open_options(e)
check("panel shows the page's keys", opt(e, "KeysInfo.text").startswith("Map on/off: Ctrl+Alt+m   Prev leg: Ctrl+Alt+,\nNext leg: Ctrl+Alt+.   (all aircraft)\n"))
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.1)

print("== 4. The page's Other aircraft row: own keys for aircraft without a crew")
e.run('PAGEV.kPrevOther = "Ctrl+Alt+1"; PAGEV.kNextOther = "Ctrl+Alt+2"; PAGEV.kMapOther = "Ctrl+Alt+3"'); e.frames(2.5)
check("own keys work in the F-16, shared ones quiet", acts(e, "Ctrl+Alt+1") == "smprev" and acts(e, "Ctrl+Alt+,") is None
      and acts(e, "Ctrl+Alt+3") == "stripmap")
open_options(e)
check("panel: own keys of the F-16C_50", opt(e, "KeysInfo.text") ==
      "Map on/off: Ctrl+Alt+3   Prev leg: Ctrl+Alt+1\nNext leg: Ctrl+Alt+2   (own keys of the F-16C_50)\nClock knob: none (all aircraft)")
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.1)
e.run("TYPE = 'UH-1H'"); e.frames(3)
check("UH-1H (a crew, its row empty): the shared keys", acts(e, "Ctrl+Alt+,") == "smprev" and acts(e, "Ctrl+Alt+1") is None)

print("== 5. Crew Settings: EditHk3 is the same map key (in step both ways), same checks")
e3 = page_env(); fly(e3, "UH-1H")
e3.press("Ctrl+Shift+n"); e3.frames(0.3)
if not e3.ev("WINDOW.SetBox.visible"): e3.run("WINDOW.Box.BtnSettings:click()"); e3.frames(0.2)
check("EditHk3 shows the map key", e3.ev("WINDOW.SetBox.EditHk3.text") == "Ctrl+Shift+j")
e3.run("WINDOW.SetBox.EditHk3:setText('Ctrl+Shift+[')"); e3.run("WINDOW.SetBox.BtnApply:click()"); e3.frames(0.2)
check("strip-map hotkey = Prev leg key refused", "already the strip-map Prev leg key" in e3.ev("WINDOW.SetBox.SetInfo.text")
      and cfg(e3, ".stripMapHotkey") == "Ctrl+Shift+j")
menu0 = e3.ev("WINDOW.SetBox.EditNavBack.text")
e3.run("WINDOW.SetBox.EditHk3:setText('Ctrl+Shift+j')"); e3.run("WINDOW.SetBox.EditNavBack:setText('Ctrl+Shift+]')")
e3.run("WINDOW.SetBox.BtnApply:click()"); e3.frames(0.2)
check("menu key = Next leg key refused", "already the strip-map Next leg key" in e3.ev("WINDOW.SetBox.SetInfo.text"))
e3.run(f"WINDOW.SetBox.EditNavBack:setText({menu0!r})"); e3.frames(0.1)
e3.run("WINDOW.SetBox.EditHk3:setText('Ctrl+Alt+k')"); e3.run("WINDOW.SetBox.BtnApply:click()"); e3.frames(2.5)
check("crew Settings sets the map key (shared)", cfg(e3, ".stripMapHotkey") == "Ctrl+Alt+k" and acts(e3, "Ctrl+Shift+j") is None
      and acts(e3, "Ctrl+Alt+k") == "stripmap")
check("... it goes to the Special page", e3.ev("PAGEV.kMapDefault") == "Ctrl+Alt+k")
open_options(e3)
check("... and the strip-map panel shows it", opt(e3, "KeysInfo.text").startswith("Map on/off: Ctrl+Alt+k "))
e3.run("SMWINDOW.MapBox.BtnOptions:click()"); e3.frames(0.1)
e3.run('PAGEV.kMapDefault = "Ctrl+Alt+l"'); e3.frames(2.5)
check("the page sets it -> the crew box shows it", e3.ev("WINDOW.SetBox.EditHk3.text") == "Ctrl+Alt+l" and acts(e3, "Ctrl+Alt+l") == "stripmap")
e3.run("WINDOW.SetBox.EditHk3:setText('Ctrl+Shift+n')"); e3.run("WINDOW.SetBox.BtnApply:click()"); e3.frames(0.2)
check("map key = crew window hotkey refused in Settings", cfg(e3, ".stripMapHotkey") == "Ctrl+Alt+l")

print("== 6. Keyboard lock (path box), a leg key goes back to the map")
open_options(e3)
e3.run(O + "EditMapPath:setFocused(true)")
check("typing in the path box locks DCS keys", e3.ev("LOCKED") is True)
e3.run("SMWINDOW.MapBox.BtnOptions:click()"); e3.frames(0.1)
check("Back unlocks them", e3.ev("LOCKED") is False)
open_options(e3)
e3.press("Ctrl+Shift+]"); e3.frames(0.2)
check("a leg key while the panel shows goes back to the map", e3.ev("SMWINDOW.OptBox.visible") is False)

def map_rows(e): return [opt(e, f"MapRow{i}.text") for i in range(1, 9) if opt(e, f"MapRow{i}.visible")]
def row(e, r): e.run(O + f"MapRow{r}:click()"); e.frames(0.1)

print("== 9. v1.24 map list: one clickable row per choice (no drop-down)")
e4 = new_env()
maps = e4.root + "/DCSCrew/Maps"
for n in ["caucasus_z12.mbtiles", "syria.mbtiles", "world_low.mbtiles"]: put(maps + "/" + n, "x")
fly(e4, "UH-1H")
W = e4.root + "/"
put(e4.root + "/DCSCrew/StripMap/maps_index.txt",
    "version=0.41\nbuild=1\ntheatre=Caucasus\nwaypoints=3\nused=\nforced=\n"
    f"file={W}DCSCrew\\Maps\\caucasus_z12.mbtiles|1.000|40,41,46,44|12|2\n"
    f"file={W}DCSCrew\\Maps\\syria.mbtiles|0.000|34,32,40,37|11|0\n"
    f"file={W}DCSCrew\\Maps\\world_low.mbtiles|0.500||8|0\n")
open_options(e4)
check("label: map tiles for Caucasus - click a row", opt(e4, "LblMaps.text") == "Map tiles for Caucasus - click a row")
check("v1.24: no drop-down button, drop-down rows, read-only list or Browse... button",
      all(e4.ev(O + n) is None for n in ["BtnMapChoice", "DropItem1", "MapList", "BtnBrowse"]))
rows = map_rows(e4)
check("rows: Use Special page setting (saved, chosen), Automatic, covering files best first, syria (0 %) left out",
      len(rows) == 4 and rows[0] == "> Use Special page setting  [saved]" and rows[1].startswith("  Auto: ")
      and rows[2].startswith("  caucasus_z12.mbtiles - covers 100%, z12") and rows[3].startswith("  world_low.mbtiles - covers 50%"))
check("v1.23 info: the Special page's setting for this map (Automatic), the source of the tiles", "Special page for this map: Automatic" in info(e4)
      and "overridden here" not in info(e4))
check("path box, Use, Use and rebuild, picture method shown under the rows", all(opt(e4, f"{n}.visible") is True for n in
      ["EditMapPath", "BtnPathUse", "BtnMapUse", "BtnMethod"]))
row(e4, 3)
check("click row 3: caucasus_z12 chosen (not saved yet)", map_rows(e4)[2].startswith("> caucasus_z12.mbtiles")
      and map_rows(e4)[0].startswith("  Use Special") and "Use and rebuild saves it" in info(e4)
      and cfg(e4, ".stripMapMbtilesForced.Caucasus") is None)
check("click logged: strip map: map row 3 (caucasus_z12.mbtiles)", e4.logs("strip map: map row 3 (caucasus_z12.mbtiles)"))
e4.run(O + "BtnMapUse:click()"); e4.frames(0.3)
forced = cfg(e4, ".stripMapMbtilesForced.Caucasus")
check("Use and rebuild: saved per map (stripMapMbtilesForced.Caucasus)", forced and forced.endswith("caucasus_z12.mbtiles"))
check("the chosen file marked saved", "[saved]" in map_rows(e4)[2] and "[saved]" not in map_rows(e4)[0])
check("v1.23 info: chosen here overrides the Special page", "overridden here until you choose Use Special page setting" in info(e4)
      and "(chosen here)" in info(e4) or "none yet (chosen here)" in info(e4))
for i in range(12): put(maps + f"/extra_{i:02d}.mbtiles", "x")
e4.run("SMWINDOW.MapBox.BtnOptions:click()"); e4.frames(0.1); open_options(e4)
rows = map_rows(e4)
check("many files: 7 choices + More... (page 1/3)", len(rows) == 8 and rows[7] == "More... (page 1/3)")
row(e4, 8)
check("More: page 2", map_rows(e4)[-1] == "More... (page 2/3)" and map_rows(e4)[0].strip().startswith("extra_"))
check("More logged with the page", e4.logs("strip map: map row 8 (More..., page 2/3)"))
check("long names fit the 404 px row", all(len(r) <= 49 for r in map_rows(e4)))
row(e4, 8); row(e4, 8)
check("More on the last page: back to page 1", map_rows(e4)[-1] == "More... (page 1/3)")
e4.run("SMWINDOW.MapBox.BtnOptions:click()"); e4.frames(0.1)
check("strip map shows 'Options' again after Back", e4.ev("SMWINDOW.MapBox.BtnOptions.text") == "Options")

print("== 10. Path box + Use (v1.24: no Browse...)")
open_options(e4)
other = e4.root + "/Elsewhere/my_tiles.mbtiles"
put(other, "x")
e4.run(O + f"EditMapPath:setText({('  \"' + other + '\"  ')!r})"); e4.run(O + "BtnPathUse:click()"); e4.frames(0.3)
check("Use: quotes / spaces trimmed, saved for this map", cfg(e4, ".stripMapMbtilesForced.Caucasus") == other)
check("note names the folder; rebuild started", "my_tiles.mbtiles (saved for Caucasus) from " in info(e4) and "rebuilding" in info(e4))
check("the file outside the folders is in the rows, chosen", any(r.startswith("> my_tiles.mbtiles") for r in map_rows(e4)))
for bad, want in [("", "Type or paste the full path"), (e4.root + "/Elsewhere/x.png", "Not an .mbtiles file: x.png"),
                  (e4.root + "/Elsewhere/gone.mbtiles", "File not found: ")]:
    e4.run(O + f"EditMapPath:setText({bad!r})"); e4.run(O + "BtnPathUse:click()"); e4.frames(0.1)
    check(f"refused: {want}", want in info(e4) and cfg(e4, ".stripMapMbtilesForced.Caucasus") == other)
e4.run(O + f"EditMapPath:setFocused(true)")
e4.run(O + f"EditMapPath.text = {other!r}; " + O + "EditMapPath.keycb(" + O + "EditMapPath, 'return')"); e4.frames(0.1)
check("Enter in the path box = Use, unlocks", "my_tiles.mbtiles (saved" in info(e4) and e4.ev("LOCKED") is False)
OPT_SRC = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mod", "Mods", "Services", "DCSCrew",
                            "Common", "StripMap", "StripMapOptions.lua"), encoding="utf-8").read()
check("v1.24: no FileDialog code left in StripMapOptions.lua", "FileDialog" not in OPT_SRC and "browse" not in OPT_SRC.lower().replace("browse...", ""))
e4.run("SMWINDOW.MapBox.BtnOptions:click()"); e4.frames(0.1)
e4.run("TYPE = 'F-16C_50'"); e4.frames(1)

print("== 11. Forced file goes to stripmap.py; the status names the file in use (F-16, mission route)")
e5 = new_env()
e5.run('''MIS = {mission = {theatre = "Caucasus", coalition = {blue = {country = {{plane = {group = {
  {name = "Viper-1", units = {{unitId = 12, name = "Viper-1-1"}}, route = {points = {
    {x = -281000, y = 647000, alt = 20, speed = 0, name = "A"}, {x = -271000, y = 640000, alt = 3000, speed = 200, name = "B"}}}}}}}}}}}}
DCS.getCurrentMission = function() return MIS end
DCS.getPlayerUnit = function() return 12 end
rawset(Export, "LoCoordsToLatLong", function(x, z) return {latitude = 42 + x / 1110000, longitude = 41 + z / 800000} end)''')
put(e5.root + "/DCSCrew/Maps/cauc.mbtiles", "x")
fly(e5, "F-16C_50")
open_options(e5)
row(e5, 3); e5.run(O + "BtnMapUse:click()"); e5.frames(0.3)
req = open(e5.root + "/DCSCrew/StripMap/request.txt", encoding="utf-8").read().split("\n")
fi = req.index("arg=--mbtiles-force") if "arg=--mbtiles-force" in req else -1
check("request.txt: --mbtiles-force <chosen file>", fi >= 0 and req[fi + 1].endswith("cauc.mbtiles"))
check("Options note: rebuilding with the file", "cauc.mbtiles (saved for Caucasus) - rebuilding" in info(e5))
bid = [l for l in req if l.startswith("build=")][0][6:]
put(e5.root + "/DCSCrew/StripMap/StripMap_01.png", "png")
put(e5.root + "/DCSCrew/StripMap/status.txt", f"build={bid}\nstate=ok\nkind=route\nmessage=1 map, tiles cauc.mbtiles (chosen in Options)\n"
    f"theatre=Caucasus\ntiles={req[fi + 1][4:]}\ntilesforced=1\ntilesnote=cauc.mbtiles (chosen in Options)\nleg=1|StripMap_01.png|1|A|2|B|90|10|5|240\n")
e5.frames(1.5)
check("panel: tiles in use cauc.mbtiles (chosen here)", "Tiles in use: cauc.mbtiles (chosen here)" in info(e5))
check("row marks it in use and saved", any("cauc.mbtiles" in l and "[in use, saved]" in l for l in map_rows(e5)))
row(e5, 1); e5.run(O + "BtnMapUse:click()"); e5.frames(0.3)
check("v1.23 Use Special page setting: the in-game pick removed", cfg(e5, ".stripMapMbtilesForced.Caucasus") is None
      and "Map tiles: Special page setting (Automatic) - rebuilding" in info(e5))
req = open(e5.root + "/DCSCrew/StripMap/request.txt", encoding="utf-8").read().split("\n")
check("... and no --mbtiles-force in the next build (the page: Automatic)", "arg=--mbtiles-force" not in req)
row(e5, 2); e5.run(O + "BtnMapUse:click()"); e5.frames(0.3)
check("v1.23 Automatic chosen in-game: saved as *automatic* (overrides the Special page)",
      cfg(e5, ".stripMapMbtilesForced.Caucasus") == "*automatic*" and e5.logs("strip map: map tiles for Caucasus: automatic (Options), saved"))
req = open(e5.root + "/DCSCrew/StripMap/request.txt", encoding="utf-8").read().split("\n")
check("... no --mbtiles-force either", "arg=--mbtiles-force" not in req)

print("== 12. v1.23 Auto label: 'Auto: <file in use> [saved]', a long name cut in the middle")
def auto_built(e, req, tiles):
    bid = [l for l in req if l.startswith("build=")][0][6:]
    put(e.root + "/DCSCrew/StripMap/status.txt", f"build={bid}\nstate=ok\nkind=route\nmessage=1 map, tiles {os.path.basename(tiles)}\n"
        f"theatre=Caucasus\ntiles={tiles}\ntilesforced=0\ntilesnote=\nleg=1|StripMap_01.png|1|A|2|B|90|10|5|240\n")
    e.frames(1.5)
W5 = e5.root.replace("/", "\\") + "\\DCSCrew\\Maps\\"
auto_built(e5, req, W5 + "caucasus_z12.mbtiles")
check("row 2: '> Auto: caucasus_z12.mbtiles  [saved]' (the whole name)", opt(e5, "MapRow2.text") == "> Auto: caucasus_z12.mbtiles  [saved]")
check("the old long label is gone", "Automatic (best cover)" not in "".join(map_rows(e5)))
e5.run(O + "BtnMapUse:click()"); e5.frames(0.3)
req = open(e5.root + "/DCSCrew/StripMap/request.txt", encoding="utf-8").read().split("\n")
LONG = "caucasus_persian_gulf_syria_marianas_combined_z13_highres.mbtiles"
auto_built(e5, req, W5 + LONG)
r1 = opt(e5, "MapRow2.text")
print("   long:", r1)
check("long name row 2: '> Auto: ...' cut in the middle, fits the 404 px row (49 characters at 8 px)",
      r1.startswith("> Auto: caucasus_") and "..." in r1 and r1.endswith(".mbtiles  [saved]") and len(r1) <= 49)

print("== 13. v1.23 midCut / fitName (StripMapOptions.lua)")
try:
    import lupa.lua51 as lupa          # DCS is Lua 5.1
except ImportError:
    import lupa
L = lupa.LuaRuntime()
OPTF = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "StripMapOptions.lua")
mk = L.eval("function(p) return dofile(p) end")(OPTF)
OP = mk(L.table_from({"log": L.eval("function() end")}), L.table(), L.table())
mc, fn = OP["midCut"], OP["fitName"]
check("midCut: short name unchanged", mc("cauc.mbtiles", 20) == "cauc.mbtiles")
r = mc("abcdefghijklmnopqrstuvwxyz.mbtiles", 20)
check("midCut: 20 characters, both ends kept ('abcdefghi...mbtiles' style)", r == "abcdefghi....mbtiles" and len(r) == 20)
check("fitName: fits as is", fn("Auto: ", "x.mbtiles", "", 404, True) == "Auto: x.mbtiles")
r = fn("Auto: ", LONG, "  [saved]", 404, True)
check("fitName: prefix and suffix kept, name cut in the middle to the 49 characters", r.startswith("Auto: caucasus") and r.endswith(".mbtiles  [saved]") and len(r) == 49)
check("fitName: no room for the name - cut at the end (old rule)", fn("Auto: ", LONG, "x" * 40, 404, True).endswith("..."))

done()
