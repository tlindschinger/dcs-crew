# DCSCrew v1.23 offline test: DCS Options > Special > DCSCrew (PENDING "Next version", item 2/3).
#   A. Common/Options/SpecialDefs.lua: the option list, config <-> page values, the checks,
#      the terrain list (Mods\terrains or the fixed list), the tile file lists
#   B. Common/Options/SpecialPage.lua with a stand-in Options.Data: first run = migration of
#      the keys, a page edit wins (checked), an in-game change goes to the page (setPlugin +
#      saveChanges), a failing push is logged once, the Other row replaces old by-type keys
#   C. in the hook (env.py): the page is read every 2 s, a changed key is bound at once and
#      the crew window's Settings box shows it; no Options.Data -> logged once, config only
#   D. entry.lua: declare_plugin "DCSCrew", Options dir, version = the hook's VERSION
#   E. Options/optionsDb.lua with stand-in DbOption / lfs: one option per page widget,
#      defaults from DCSCrewConfig.lua, tile drop-downs "Automatic" first, the files of both
#      maps folders, callbackOnShowDialog hides the maps that aren't installed
# Stand-ins only, not DCS: Options.Data, DbOption, the options loading itself are ASSUMED.
import os, re, shutil, tempfile
import lupa.lua51 as L
from env import make_root, Env, check, done, put, TOP

MOD = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew")
DEFS = os.path.join(MOD, "Common", "Options", "SpecialDefs.lua")
PAGE = os.path.join(MOD, "Common", "Options", "SpecialPage.lua")

CHECKS = r'''
CHK = {
  hotkey = function(v) if v:find("%+") and (v:find("Ctrl") or v:find("Alt") or v:find("Shift")) then return v end
                       return nil, "needs Ctrl, Shift or Alt" end,
  nav = function(v) if v:find("%s") then return nil, "no spaces" end return v end,
}
'''


def lua():
    l = L.LuaRuntime(unpack_returned_tuples=True)
    l.execute(CHECKS)
    l.execute(f"D = dofile({DEFS!r})")
    return l


print("== A. SpecialDefs")
l = lua()
keys = list(l.eval("D.keys()").values())
check("option names are unique", len(keys) == len(set(keys)))
check("Other row: only Map / Prev / Next", [k for k in keys if k.startswith("k") and k.endswith("Other")] == ["kMapOther", "kPrevOther", "kNextOther"])
check("Autopilot only for Mosquito and OH-6A", [k for k in keys if k.startswith("kAutopilot")] == ["kAutopilotMosquito", "kAutopilotOH6A"])
check("mapsFolder + 15 tiles<map> options (v1.47: + Balkans)", "mapsFolder" in keys and len([k for k in keys if k.startswith("tiles")]) == 15)
v = l.eval("D.values({})")
check("empty config: All aircraft row = the defaults",
      v.kWindowDefault == "Ctrl+v" and v.kMapDefault == "Ctrl+Shift+v" and v.kPrevDefault == "Ctrl+Shift+[" and v.kSelectDefault == "w"
      and not [k for k in keys if k.startswith("kMenu")])
check("units for aircraft without a crew: Imperial by default", l.eval("D.values({}).unitsOther") == "imperial"
      and l.eval("D.values({ units = 'metric' }).unitsOther") == "metric" and "unitsOther" in keys)
check("empty config: aircraft rows empty (= as All aircraft), tiles Automatic",
      v.kMapMosquito == "" and v.kSelectUH1H == "" and v.kAutopilotMosquito == "" and v.tilesCaucasus == "" and v.mapsFolder == "")
v = l.eval('''D.values({ stripMapHotkey = "", hotkey = "Ctrl+Alt+n",
  stripMapKeysByAircraft = { MosquitoFBMkVI = { map = "Ctrl+Alt+m", prev = "" } },
  stripMapKeysOther = { next = "Ctrl+Alt+." }, Mosquito = { navKeySelect = "q", autopilotHotkey = "" },
  stripMapMapsFolder = "D:\\\\Tiles", stripMapSpecialTiles = { Syria = "syria_z12.mbtiles" } })''')
check("config -> page: \"\" shown as none, own keys per type, Other row, folder, tile",
      v.kMapDefault == "none" and v.kWindowDefault == "Ctrl+Alt+n" and v.kMapMosquito == "Ctrl+Alt+m" and v.kPrevMosquito == "none"
      and v.kNextMosquito == "" and v.kNextOther == "Ctrl+Alt+." and v.kSelectMosquito == "q" and v.kAutopilotMosquito == "none"
      and v.mapsFolder == "D:\\Tiles" and v.tilesSyria == "syria_z12.mbtiles")

def set_(store, key, text):
    return l.eval(f'''(function() local e = D.index()[{key!r}]
        local ok, why = D.set({store}, e.row, e.col, {text!r}, CHK) return {{ ok = ok, why = why }} end)()''')
l.execute("S = {}")
r = set_("S", "kMapDefault", "none")
check("All aircraft Map = none -> stripMapHotkey \"\" (no key)", r.ok and l.eval("S.stripMapHotkey") == "")
r = set_("S", "kWindowDefault", "none")
check("All aircraft Window can't be none", not r.ok and l.eval("S.hotkey") is None)
r = set_("S", "kSelectDefault", "")
check("All aircraft Select can't be empty", not r.ok)
r = set_("S", "kMapMosquito", "Ctrl+Alt+m")
check("Mosquito Map -> stripMapKeysByAircraft.MosquitoFBMkVI.map", r.ok and l.eval("S.stripMapKeysByAircraft.MosquitoFBMkVI.map") == "Ctrl+Alt+m")
r = set_("S", "kMapMosquito", "")
check("Mosquito Map empty again -> the own pair is removed", r.ok and l.eval("S.stripMapKeysByAircraft.MosquitoFBMkVI") is None)
r = set_("S", "kPrevOther", "none")
check("Other Prev = none -> stripMapKeysOther.prev \"\"", r.ok and l.eval("S.stripMapKeysOther.prev") == "")
r = set_("S", "kSelectUH1H", "none")
check("aircraft Select can't be none", not r.ok and "none" in r.why)
r = set_("S", "kSelectUH1H", "e")
check("UH-1H Select = e -> config['UH-1H'].navKeySelect", r.ok and l.eval("S['UH-1H'].navKeySelect") == "e")
r = set_("S", "kAutopilotOH6A", "")
check("Autopilot empty -> Ctrl+Shift+a", r.ok and l.eval("S['OH-6A'].autopilotHotkey") == "Ctrl+Shift+a")
r = set_("S", "kAutopilotOH6A", " NONE ")
check("Autopilot none (any case, spaces) -> \"\"", r.ok and l.eval("S['OH-6A'].autopilotHotkey") == "")
r = set_("S", "kMapDefault", "j")
check("a hotkey without modifier is refused, config kept", not r.ok and "Ctrl" in r.why and l.eval("S.stripMapHotkey") == "")
check("setUnits: Metric -> top-level units = metric, nonsense refused",
      l.eval("D.setUnits(S, ' Metric ')") and l.eval("S.units") == "metric" and not l.eval("(D.setUnits(S, 'furlongs'))") and l.eval("S.units") == "metric")
l.execute('D.setTile(S, "Syria", " syria.mbtiles "); D.setTile(S, "Kola", "")')
check("setTile trims, \"\" = Automatic (nil)", l.eval("S.stripMapSpecialTiles.Syria") == "syria.mbtiles" and l.eval("S.stripMapSpecialTiles.Kola") is None)

# terrains / tile files with a stand-in lfs on a temp folder
tmp = tempfile.mkdtemp()
for d in ["Mods/terrains/Caucasus", "Mods/terrains/GermanyColdWar", "Mods/terrains/SomeThirdParty", "Maps1", "Maps2"]:
    os.makedirs(os.path.join(tmp, d))
put(os.path.join(tmp, "Mods/terrains/Syria"), "a file, not a folder")
for f in ["Maps1/caucasus_z12.mbtiles", "Maps1/World.MBTILES", "Maps1/notes.txt", "Maps2/germany_cw.mbtiles", "Maps2/caucasus_z12.mbtiles"]:
    put(os.path.join(tmp, f), "x")
l.globals().py_list = lambda p: l.table_from(sorted(os.listdir(p.replace("\\", "/"))))
l.globals().py_mode = lambda p: ("directory" if os.path.isdir(p.replace("\\", "/")) else "file" if os.path.exists(p.replace("\\", "/")) else None)
l.execute('''FLFS = { dir = function(p) local t = py_list(p); local i = 0
                       return function() i = i + 1; return t[i] end end,
               attributes = function(p, a) return py_mode(p) end }''')
ids = l.eval(f"(function() local ids, src = D.terrains(FLFS, {tmp!r}); return {{ ids = ids, src = src }} end)()")
check("Mods\\terrains read: installed maps only (GermanyColdWar -> GermanyCW, files and unknown folders skipped)",
      ids.src == "installed" and list(ids.ids.values()) == ["Caucasus", "GermanyCW"])
ids = l.eval(f"(function() local ids, src = D.terrains(FLFS, {tmp + '/nothere'!r}); return {{ ids = ids, src = src }} end)()")
check("Mods\\terrains not readable: the fixed list of 15 (v1.47: + Balkans)", ids.src == "fixed" and len(ids.ids) == 15)
ids = l.eval("(function() local ids, src = D.terrains(nil, ''); return { ids = ids, src = src } end)()")
check("no lfs: the fixed list", ids.src == "fixed")
files = list(l.eval(f"D.mapFiles(FLFS, {{ {tmp + '/Maps1'!r}, {tmp + '/Maps2/'!r}, '' }})").values())
check("mapFiles: .mbtiles of both folders, any case, no doubles, sorted", files == ["caucasus_z12.mbtiles", "germany_cw.mbtiles", "World.MBTILES"])
ff = list(l.eval(f"D.filesFor('GermanyCW', D.mapFiles(FLFS, {{ {tmp + '/Maps1'!r}, {tmp + '/Maps2'!r} }}))").values())
check("filesFor: names like the map first, then the rest", ff[0] == "germany_cw.mbtiles" and set(ff) == set(files))

print("== B. SpecialPage with a stand-in Options.Data")
l = lua()
l.execute(r'''
PAGEV, SETS, SAVES_OD, LOGS, CFGSAVES = {}, {}, 0, {}, 0
FAIL_SET = false
OD = { getPlugin = function(p, k) assert(p == "DCSCrew"); return PAGEV[k] end,
       setPlugin = function(p, k, v) if FAIL_SET then error("no write") end; SETS[#SETS+1] = k .. "=" .. v; PAGEV[k] = v end,
       saveChanges = function() SAVES_OD = SAVES_OD + 1 end }
STORE = { hotkey = "Ctrl+v", stripMapHotkey = "Ctrl+Alt+j",
          stripMapKeysByAircraft = { ["F-16C_50"] = { prev = "Ctrl+Alt+1" }, MosquitoFBMkVI = { next = "Ctrl+Alt+2" } } }
function mk() return dofile(PAGE_PATH)({ log = function(m) LOGS[#LOGS+1] = m end, defs = D, optionsData = OD,
    store = function() return STORE end, saveConfig = function() CFGSAVES = CFGSAVES + 1 end,
    checkHotkey = CHK.hotkey, checkNavKey = CHK.nav }) end
function logs(s) local n = 0 for _, m in ipairs(LOGS) do if m:find(s, 1, true) then n = n + 1 end end return n end
''')
l.globals().PAGE_PATH = PAGE
# the page shows the defaults optionsDb.lua took from the config
l.execute("for k, v in pairs(D.values(STORE)) do PAGEV[k] = v end; SP = mk()")
r = l.eval("SP.sync()")
check("first run: nothing changes, the config is saved with specialPage", r.n == 0 and not r["keys"] and l.eval("CFGSAVES") == 1
      and l.eval("STORE.specialPage.page.kMapDefault") == "Ctrl+Alt+j" and l.eval("STORE.specialPage.cfg.kNextMosquito") == "Ctrl+Alt+2")
check("first run logged", l.eval("logs('first run')") == 1)
r = l.eval("SP.sync()")
check("second sync: no change, no save", r.n == 0 and l.eval("CFGSAVES") == 1 and l.eval("#SETS") == 0)

l.execute('PAGEV.kMapDefault = "Ctrl+Alt+m"; PAGEV.kSelectMosquito = "q"; PAGEV.tilesSyria = "syria.mbtiles"')
r = l.eval("SP.sync()")
check("page edits win: key, aircraft key, tile -> config", r["keys"] and r.tiles and r.n == 3
      and l.eval("STORE.stripMapHotkey") == "Ctrl+Alt+m" and l.eval("STORE.Mosquito.navKeySelect") == "q"
      and l.eval("STORE.stripMapSpecialTiles.Syria") == "syria.mbtiles" and l.eval("CFGSAVES") == 2)
check("each page change logged with the old value", l.eval("logs('All aircraft Map on/off = Ctrl+Alt+m (was Ctrl+Alt+j)')") == 1)
check("nothing written back to the page", l.eval("#SETS") == 0)

l.execute('PAGEV.unitsOther = "metric"')
r = l.eval("SP.sync()")
check("page units Metric -> top-level units (for the radar vectors), not a key change",
      l.eval("STORE.units") == "metric" and r.units and not r["keys"] and r.n == 1)
l.execute('STORE.units = nil')
r = l.eval("SP.sync()")
check("units reset in the config (nil = imperial) -> Imperial written to the page", l.eval("PAGEV.unitsOther") == "imperial")
# v1.24: the F10 point key (Common/Waypoint crosshair), top-level crosshairHotkey, default none
check("v1.58: F10 point key on the page, Alt+v by default, empty = off", "xhairKey" in list(l.eval("D.keys()").values())
      and l.eval("D.values({}).xhairKey") == "Alt+v" and l.eval("D.values({ crosshairHotkey = '' }).xhairKey") == "" and l.eval("D.values({ crosshairHotkey = 'Ctrl+Alt+x' }).xhairKey") == "Ctrl+Alt+x")
l.execute('PAGEV.xhairKey = "Ctrl+Shift+F"')
r = l.eval("SP.sync()")
check("v1.24: page F10 point key -> crosshairHotkey, counts as a key change (bound at once)",
      l.eval("STORE.crosshairHotkey") == "Ctrl+Shift+F" and r["keys"] and r.n == 1)
l.execute('PAGEV.xhairKey = "x"')
r = l.eval("SP.sync()")
check("v1.24: F10 point key without a modifier refused, logged", l.eval("STORE.crosshairHotkey") == "Ctrl+Shift+F"
      and l.eval("logs(\"F10 point key 'x' - needs Ctrl\")") == 1)
l.execute('PAGEV.xhairKey = "none"')
r = l.eval("SP.sync()")
check("v1.24: F10 point key none -> \"\" (off)", l.eval("STORE.crosshairHotkey") == "" and r["keys"])
l.execute("SETS = {}; SAVES_OD = 0")
l.execute('PAGEV.kPrevDefault = "p"')
r = l.eval("SP.sync()")
check("a wrong page key is logged and not used", l.eval("STORE.stripMapKeyPrev") is None and l.eval("logs(\"'p' - needs Ctrl\")") == 1)
r = l.eval("SP.sync()")
check("... only once (the page value is remembered)", l.eval("logs(\"'p' - needs Ctrl\")") == 1)

l.execute('STORE.stripMapHotkey = "Ctrl+Alt+k"; STORE.hotkey = "Ctrl+Alt+n"')   # the crew window's Settings boxes
r = l.eval("SP.sync()")
check("in-game changes go to the page (setPlugin) and saveChanges is called once",
      sorted(l.eval("SETS").values()) == ["kMapDefault=Ctrl+Alt+k", "kWindowDefault=Ctrl+Alt+n"] and l.eval("SAVES_OD") == 1)
check("... and they are not read back as page edits", r.n == 0 and l.eval("STORE.stripMapHotkey") == "Ctrl+Alt+k")
r = l.eval("SP.sync()")
check("then stable: no more writes", l.eval("#SETS") == 2 and l.eval("SAVES_OD") == 1)

l.execute('FAIL_SET = true; STORE.stripMapHotkey = "Ctrl+Alt+u"; STORE.hotkey = "Ctrl+Alt+w"')
r = l.eval("SP.sync()")
check("push fails: config keeps the value, logged once", l.eval("STORE.stripMapHotkey") == "Ctrl+Alt+u" and l.eval("logs('could not write')") == 1)
r = l.eval("SP.sync()")
check("... and the old page value is not read back as an edit", l.eval("STORE.stripMapHotkey") == "Ctrl+Alt+u" and r.n == 0)
l.execute("FAIL_SET = false")

l.execute('PAGEV.kPrevOther = "Ctrl+Alt+9"')
r = l.eval("SP.sync()")
check("Other row set: replaces the by-type keys of non-crew aircraft, keeps the crew aircraft's",
      l.eval("STORE.stripMapKeysOther.prev") == "Ctrl+Alt+9" and l.eval("STORE.stripMapKeysByAircraft['F-16C_50']") is None
      and l.eval("STORE.stripMapKeysByAircraft.MosquitoFBMkVI.next") == "Ctrl+Alt+2" and l.eval("logs('F-16C_50 are replaced')") == 1)

l.execute("SP2 = mk()")
r = l.eval("SP2.sync()")
check("v1.40: a new session after a failed push: the page's value is the default again (key, logged)",
      r.n == 2 and r["keys"] and l.eval("STORE.stripMapHotkey") == "Ctrl+Alt+k" and l.eval("STORE.hotkey") == "Ctrl+Alt+n"
      and l.eval("logs('the in-game change was for one flight')") == 2)
check("a new session keeps the remembered values: then no change", l.eval("SP2.sync()").n == 0)

# v1.40 (Toni's v1.39 test): Options.Data without setPlugin, stopwatch shown in flight, Clock: Hidden on the page
l.execute(r'''
PAGEV = {}; LOGS = {}
OD2 = { getPlugin = function(p, k) return PAGEV[k] end }
STORE = { stripMapClockShow = false }
for k, v in pairs(D.values(STORE)) do PAGEV[k] = v end
SPN = dofile(PAGE_PATH)({ log = function(m) LOGS[#LOGS+1] = m end, defs = D, optionsData = OD2,
    store = function() return STORE end, saveConfig = function() end, checkHotkey = CHK.hotkey, checkNavKey = CHK.nav })
''')
CK = [k for k in keys if l.eval(f"D.index()[{k!r}].kind") == "clockshow"][0]
hidden = l.eval(f"PAGEV[{CK!r}]")
r = l.eval("SPN.sync()")
l.execute("STORE.stripMapClockShow = true")             # shown in flight (strip map / wheel)
r = l.eval("SPN.sync()")
check("no setPlugin: an in-game change can't reach the page, logged; it stays for this flight",
      l.eval("STORE.stripMapClockShow") is True and l.eval("logs('no setPlugin')") == 1 and l.eval(f"PAGEV[{CK!r}]") == hidden)
r = l.eval("SPN.sync()")
check("... still shown later in the same flight", l.eval("STORE.stripMapClockShow") is True and r.n == 0)
l.execute("SPN.missionStart()")
r = l.eval("SPN.sync()")
check("next mission start: the page's Hidden is applied again (clock change, logged)",
      l.eval("STORE.stripMapClockShow") is not True and r.clock and r.n == 1
      and l.eval("logs('the in-game change was for one flight')") == 1)
r = l.eval("SPN.sync()")
check("... and then stable", r.n == 0)
l.execute("SPN.missionStart()")
r = l.eval("SPN.sync()")
check("a mission start with config = page: nothing to do", r.n == 0)

l.execute("STORE2 = { stripMapHotkey = 'Ctrl+Alt+j' }; for k, v in pairs(D.values(STORE2)) do PAGEV[k] = v end; PAGEV.kMapDefault = 'Ctrl+Alt+z'; STORE = STORE2; SP3 = mk()")
r = l.eval("SP3.sync()")
check("first run with a page already changed (before the first mission): the page wins",
      l.eval("STORE.stripMapHotkey") == "Ctrl+Alt+z" and r["keys"])

l.execute("NOD = dofile(PAGE_PATH)({ log = function(m) LOGS[#LOGS+1] = m end, defs = D, optionsData = false, store = function() return STORE end, saveConfig = function() end })")
check("no Options.Data: sync gives nil, logged once", l.eval("NOD.sync()") is None and l.eval("NOD.sync()") is None and l.eval("logs('Options.Data not available')") == 1)

print("== C. In the hook")
root = make_root()
e = Env(root)
e.run(r'''PAGEV, SETS, SAVES_OD = {}, {}, 0
package.loaded["Options.Data"] = { getPlugin = function(p, k) return PAGEV[k] end,
  setPlugin = function(p, k, v) SETS[#SETS+1] = k; PAGEV[k] = v end, saveChanges = function() SAVES_OD = SAVES_OD + 1 end }''')
e.frames(2)
check("first frames: the page is read, specialPage saved in DCSCrewConfig.lua",
      e.ev("type(SAVED_CONFIG.specialPage) == 'table' and SAVED_CONFIG.specialPage.page.kWindowDefault") == "Ctrl+v")
check("first run logged", len(e.logs("Special page: first run")) == 1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); e.frames(2)
e.run('PAGEV.kMapDefault = "Ctrl+Alt+m"'); e.frames(2.5)
check("a page key change: saved and bound at once", e.ev("SAVED_CONFIG.stripMapHotkey") == "Ctrl+Alt+m" and "Ctrl+Alt+m" in e.hot())
def acts(e, key):  # what a key does now (as in stripmap_keys_test.py)
    n = len(e.logs(f"hotkey {key} pressed"))
    if key not in e.hot(): return None
    e.press(key); e.frames(0.1)
    l = e.logs(f"hotkey {key} pressed")
    return l[-1].split("(")[-1].rstrip(")") if len(l) > n else None
check("the new key works, the old map key goes quiet", acts(e, "Ctrl+Alt+m") is not None and acts(e, "Ctrl+Shift+v") is None)
check("the crew window's Settings box shows the new key", e.ev("WINDOW.SetBox.EditHk3:getText()") == "Ctrl+Alt+m")
e.run('WINDOW.SetBox.EditHk1:setText("Ctrl+Alt+n")')
e.run("WINDOW.SetBox.BtnApply:click()"); e.frames(2.5)
check("a key set in the crew window (Apply) goes to the page", e.ev("SAVED_CONFIG.hotkey") == "Ctrl+Alt+n"
      and "kWindowDefault" in list(e.ev("SETS").values()) and e.ev("PAGEV.kWindowDefault") == "Ctrl+Alt+n" and e.ev("SAVES_OD") >= 1)
e2 = Env(make_root()); e2.frames(3)
check("no Options.Data in the hooks state: logged once, the crew runs on DCSCrewConfig.lua",
      len(e2.logs("Options.Data not available")) == 1 and e2.ev("SAVED_CONFIG.hotkey") == "Ctrl+v")

print("== D. entry.lua")
entry = open(os.path.join(MOD, "entry.lua"), encoding="ascii").read()
hook_ver = re.search(r'^local VERSION = "([^"]+)"', open(os.path.join(TOP, "mod", "Scripts", "Hooks", "DCSCrew_hook.lua"), encoding="utf-8").read(), re.M).group(1)
el = L.LuaRuntime()
el.execute('PLUGINS = {}; DONE = false; current_mod_path = "X"; _ = function(s) return s end\n'
           'function declare_plugin(id, t) PLUGINS[id] = t end; function plugin_done() DONE = true end')
el.execute(entry)
p = el.eval("PLUGINS.DCSCrew")
check("entry.lua declares DCSCrew and calls plugin_done", p is not None and el.eval("DONE"))
check(f"entry.lua version = hook VERSION ({hook_ver})", p is not None and p.version == hook_ver)
check("Options entry: name DCSCrew, dir Options", p.Options[1].name == "DCSCrew" and p.Options[1].dir == "Options")
check("entry.lua is CRLF, ASCII", open(os.path.join(MOD, "entry.lua"), "rb").read().count(b"\r\n") > 10)

print("== E. optionsDb.lua")
WDIR = tempfile.mkdtemp() + "/"
INST = tempfile.mkdtemp() + "/"
os.makedirs(INST + "Mods/terrains/Caucasus"); os.makedirs(INST + "Mods/terrains/Syria")
os.makedirs(WDIR + "Config"); os.makedirs(WDIR + "DCSCrew/Maps"); os.makedirs(WDIR + "Tiles2")
put(WDIR + "DCSCrew/Maps/caucasus_z11.mbtiles", "x"); put(WDIR + "Tiles2/syria_big.mbtiles", "x")
put(WDIR + "Config/DCSCrewConfig.lua", 'config = { stripMapHotkey = "Ctrl+Alt+j", stripMapMapsFolder = %r, ' % (WDIR + "Tiles2")
    + 'stripMapSpecialTiles = { Syria = "gone.mbtiles" }, Mosquito = { navKeyBack = "x" }, ["Mi-8MT"] = { crewOn = false } }\n')
def run_db(install_dir):
    o = L.LuaRuntime(unpack_returned_tuples=True)
    g = o.globals()
    g.py_list = lambda p: o.table_from(sorted(os.listdir(p.replace("\\", "/"))))
    g.py_mode = lambda p: ("directory" if os.path.isdir(p.replace("\\", "/")) else "file" if os.path.exists(p.replace("\\", "/")) else None)
    g.INST = install_dir
    g.DCSCREW_OPTIONS_ROOT = MOD + "/"
    o.execute(r'''
local realload = loadfile
loadfile = function(p) return realload((p:gsub("\\", "/"))) end
local function fix(p) p = p:gsub("\\", "/"); if not p:find("^/") then p = INST .. p end; return p end
package.preload["lfs"] = function() return { writedir = function() return WDIR end,
    dir = function(p) local t = py_list(fix(p)); local i = 0; return function() i = i + 1; return t[i] end end,
    attributes = function(p, a) return py_mode(fix(p)) end } end
LOGS = {}
log = { INFO = 1, write = function(_, _, m) LOGS[#LOGS+1] = m end }
-- v1.36: a DCS gettext that changes words (Toni's v1.35 page: "Sandbox" showed as "Bunker 1")
_ = function(s) GETTEXT_CALLS = (GETTEXT_CALLS or 0) + 1; return "Bunker 1" end
local function Item(name) return { name = name, Value = function(self, v) self.value = v; return self end } end
local function new() local o = {}
    function o:setValue(v) self.value = v; return self end
    function o:editbox() self.kind = "editbox"; return self end
    function o:combo(items) self.kind = "combo"; self.items = items; return self end
    function o:checkbox() self.kind = "checkbox"; return self end
    return o end
package.preload["Options.DbOption"] = function() return { new = new, Item = Item } end
''')
    g.WDIR = WDIR
    return o, o.execute(open(os.path.join(MOD, "Options", "optionsDb.lua"), encoding="utf-8").read())
o, db = run_db(INST)
l = lua()
dbkeys = sorted(k for k in db.keys() if k != "callbackOnShowDialog")
check("optionsDb: one option per SpecialDefs key", dbkeys == sorted(keys))
check("defaults from DCSCrewConfig.lua (migration)", db.kMapDefault.value == "Ctrl+Alt+j" and db.kBackMosquito.value == "x" and db.kWindowDefault.value == "Ctrl+v")
check("key and folder options are edit boxes", db.kMapDefault.kind == "editbox" and db.mapsFolder.kind == "editbox" and db.mapsFolder.value == WDIR + "Tiles2")
cau = [(i.name, i.value) for i in db.tilesCaucasus["items"].values()]
check("tile drop-down: Automatic (\"\") first, v1.54 DCS charts (*charts*), v1.53 Terrain relief (*relief*), then the files of both folders, the map's own first",
      cau[0] == ("Automatic", "") and cau[1] == ("DCS charts", "*charts*") and cau[2] == ("Terrain relief", "*relief*") and cau[3] == ("caucasus_z11.mbtiles", "caucasus_z11.mbtiles") and ("syria_big.mbtiles", "syria_big.mbtiles") in cau)
syr = [(i.name, i.value) for i in db.tilesSyria["items"].values()]
check("a saved tile file that isn't there is listed as (not found) and stays selected",
      db.tilesSyria.value == "gone.mbtiles" and ("gone.mbtiles (not found)", "gone.mbtiles") in syr and syr[3][0] == "syria_big.mbtiles")
check("tile options are combos", all(db[k].kind == "combo" for k in keys if k.startswith("tiles")))
check("units: combo Imperial / Metric, default Imperial (no units in the config)",
      db.unitsOther.kind == "combo" and db.unitsOther.value == "imperial"
      and [(i.name, i.value) for i in db.unitsOther["items"].values()] == [("Imperial", "imperial"), ("Metric", "metric")])
check("v1.24: crew on/off: check boxes, default ticked, crewOn = false in the config unticked",
      all(db[k].kind == "checkbox" for k in ("crewMosquito", "crewUH1H", "crewMi8MT", "crewOH6A"))
      and db.crewMosquito.value is True and db.crewUH1H.value is True and db.crewOH6A.value is True and db.crewMi8MT.value is False)
# v1.36: the drop-down items are the literal labels - no gettext (DCS's dictionary: Sandbox -> Bunker 1)
check("v1.39: no Crew runs in option on the page", l.eval("D.CREW_ENV") is None and db.runsIn is None)
clk = [(i.name, i.value) for i in db[l.eval("D.CLOCK_SHOW")]["items"].values()]
check("v1.36: Clock items literal (Shown / Hidden), tile list starts with the literal Automatic",
      clk == [("Shown", "show"), ("Hidden", "hide")] and cau[0][0] == "Automatic")
check("v1.36: optionsDb.lua never calls the gettext _()", o.eval("GETTEXT_CALLS") is None)
od = open(os.path.join(MOD, "Options", "optionsData.lua"), encoding="ascii").read()
od_code = "\n".join(x for x in od.splitlines() if not x.lstrip().startswith("--"))
check("v1.36: optionsData.lua labels are plain strings (no _() calls), e.g. CLOCK_SHOW = \"Clock\"; v1.39: no CREW_ENV",
      "_(" not in od_code and 'CLOCK_SHOW = "Clock",' in od and "CREW_ENV" not in od)
check("logged: file count and installed maps", any("2 tile file(s); maps installed: Caucasus, Syria" in m for m in o.eval("LOGS").values()))
o.execute(r'''
DLG = {}
local function w(x, y) local t = { x = x, y = y, w = 100, h = 24, vis = true }
  function t:getBounds() return self.x, self.y, self.w, self.h end
  function t:setBounds(x, y, w, h) self.x, self.y, self.w, self.h = x, y, w, h end
  function t:setVisible(v) self.vis = v end
  return t end
for i, t in ipairs({ "Caucasus", "Nevada", "Normandy", "PersianGulf", "TheChannel", "Syria" }) do
  DLG["tiles" .. t .. "Label"] = w(20, 382 + 32 * (i - 1)); DLG["tiles" .. t .. "ComboList"] = w(165, 382 + 32 * (i - 1)) end
''')
db.callbackOnShowDialog(o.eval("DLG"))
D_ = o.eval("DLG")
check("callbackOnShowDialog: maps not installed are hidden", not D_.tilesNevadaLabel.vis and not D_.tilesNevadaComboList.vis and D_.tilesCaucasusLabel.vis)
check("... the installed ones move up (Syria to the 2nd row)", D_.tilesSyriaLabel.y == 382 + 32 and D_.tilesSyriaComboList.y == 382 + 32 and D_.tilesSyriaComboList.x == 165)
# v1.47: the 15th map row (Balkans): with 14 or fewer maps installed the rows below the maps move up into it
o.execute(r'''
DLG2 = {}
local function w(x, y) local t = { x = x, y = y, w = 100, h = 24, vis = true }
  function t:getBounds() return self.x, self.y, self.w, self.h end
  function t:setBounds(x, y, w, h) self.x, self.y, self.w, self.h = x, y, w, h end
  function t:setVisible(v) self.vis = v end
  return t end
DLG2.tilesCaucasusLabel, DLG2.tilesCaucasusComboList = w(20, 414), w(165, 414)
DLG2.crewOnLabel, DLG2.headKeyEditBox, DLG2.slipSenseComboList = w(20, 642), w(160, 702), w(215, 672)
''')
db.callbackOnShowDialog(o.eval("DLG2"))
D2 = o.eval("DLG2")
check("v1.47: 2 maps installed: Crew on / crew calls / head key rows move up 28 into the unused Balkans row",
      D2.crewOnLabel.y == 614 and D2.slipSenseComboList.y == 644 and D2.headKeyEditBox.y == 674)
o2, db2 = run_db(INST + "nothere/")
o2.execute("DLG = { tilesNevadaLabel = { vis = true, setVisible = function(s, v) s.vis = v end, getBounds = function() return 1, 2, 3, 4 end }, tilesNevadaComboList = { vis = true, setVisible = function(s, v) s.vis = v end, getBounds = function() return 1, 2, 3, 4 end } }")
db2.callbackOnShowDialog(o2.eval("DLG"))
check("Mods\\terrains not readable: every map shown (fixed list)", o2.eval("DLG.tilesNevadaLabel.vis") and any("maps fixed" in m for m in o2.eval("LOGS").values()))
o3 = L.LuaRuntime(); o3.globals().DCSCREW_OPTIONS_ROOT = "/nothere/"
o3.execute('package.preload["Options.DbOption"] = function() return { new = function() end, Item = function() end } end; log = { INFO = 1, write = function(_, _, m) LASTLOG = m end }')
db3 = o3.execute(open(os.path.join(MOD, "Options", "optionsDb.lua"), encoding="utf-8").read())
check("SpecialDefs.lua missing: empty db, logged", len(list(db3.keys())) == 0 and "SpecialDefs.lua not found" in o3.eval("LASTLOG"))

print("== F. v1.37 crew calls: Sideslip call sensitivity / off, Turn for track / off (all aircraft)")
l = lua()
check("F: the four call options are page keys, last (v1.38: then Add beacon sound)", list(l.eval("D.keys()").values())[-6:] == ["slipSense", "slipOff", "turnDeg", "turnOff", "beaconSnd", "wheelLock"])   # v1.41
check("F: literal labels", [l.eval(f"D.CALLS[{i}].label") for i in range(1, 5)]
      == ["Sideslip call sensitivity", "Sideslip calls off", "Turn for track", "Turn for track calls off"])
check("F: empty config (a saved config from before v1.37) -> Med (4 s), sideslip on, 10 deg, turn cues on",
      [l.eval(f"D.values({{}}).{k}") for k in ("slipSense", "slipOff", "turnDeg", "turnOff")] == ["med", "false", "10", "false"])
check("F: config 10 / 2 / 3.5 / 7 s -> low / high / med / low; 20 / 30 / 12 / 27 deg -> 20 / 30 / 10 / 30",
      [l.eval(f"D.values({{ ballThresholdTime = {t} }}).slipSense") for t in (10, 2, 3.5, 7)] == ["low", "high", "med", "low"]
      and [l.eval(f"D.values({{ turnForTrackDeg = {d} }}).turnDeg") for d in (20, 30, 12, 27)] == ["20", "30", "10", "30"])
check("F: sideslipCalls / turnForTrackCalls false -> off boxes ticked",
      l.eval("D.values({ sideslipCalls = false }).slipOff") == "true" and l.eval("D.values({ turnForTrackCalls = false }).turnOff") == "true")
l.execute(r"""
PAGEV, LOGS, CFGSAVES = {}, {}, 0
OD = { getPlugin = function(p, k) return PAGEV[k] end, setPlugin = function(p, k, v) PAGEV[k] = v end, saveChanges = function() end }
STORE = { hotkey = "Ctrl+v" }
SP = dofile(PAGE_PATH)({ log = function(m) LOGS[#LOGS+1] = m end, defs = D, optionsData = OD,
    store = function() return STORE end, saveConfig = function() CFGSAVES = CFGSAVES + 1 end,
    checkHotkey = CHK.hotkey, checkNavKey = CHK.nav })
function logs(s) local n = 0 for _, m in ipairs(LOGS) do if m:find(s, 1, true) then n = n + 1 end end return n end
for k, v in pairs(D.values(STORE)) do PAGEV[k] = v end
""".replace("PAGE_PATH", repr(PAGE)))
l.execute("SP.sync()")
for page, want in (("high", 2), ("low", 10), ("med", 4)):
    l.execute(f"PAGEV.slipSense = '{page}'"); r = l.eval("SP.sync()")
    check(f"F: page Sideslip call sensitivity {page} -> config ballThresholdTime {want}, applies next mission",
          l.eval("STORE.ballThresholdTime") == want and r.calls and not r["keys"])
for page, want in (("20", 20), ("30", 30), ("10", 10)):
    l.execute(f"PAGEV.turnDeg = '{page}'"); l.eval("SP.sync()")
    check(f"F: page Turn for track {page} -> config turnForTrackDeg {want}", l.eval("STORE.turnForTrackDeg") == want)
l.execute("PAGEV.slipOff = true; PAGEV.turnOff = true"); r = l.eval("SP.sync()")      # DCS check boxes hold booleans
check("F: off boxes ticked (booleans) -> sideslipCalls = false, turnForTrackCalls = false",
      l.eval("STORE.sideslipCalls") is False and l.eval("STORE.turnForTrackCalls") is False and r.calls)
l.execute("PAGEV.slipOff = false; PAGEV.turnOff = false"); l.eval("SP.sync()")
check("F: unticked -> both true again", l.eval("STORE.sideslipCalls") is True and l.eval("STORE.turnForTrackCalls") is True)
l.execute("PAGEV.slipSense = 'bunker 1'"); l.eval("SP.sync()")
check("F: a bad drop-down value is refused, config kept (4 s)", l.eval("STORE.ballThresholdTime") == 4)
l.execute("STORE.ballThresholdTime = 10; STORE.sideslipCalls = false"); l.eval("SP.sync()")
check("F: config edited by hand -> the page follows (low, off ticked)", l.eval("PAGEV.slipSense") == "low" and l.eval("PAGEV.slipOff") in (True, "true"))
put(WDIR + "Config/DCSCrewConfig.lua", "config = { ballThresholdTime = 2, turnForTrackDeg = 30, turnForTrackCalls = false }\n")
o, db = run_db(INST)
items = lambda k: [(i.name, i.value) for i in db[k]["items"].values()]
check("F: optionsDb: Sideslip call sensitivity drop-down, literal items Low (10 s) / Med (4 s) / High (2 s), config 2 s -> High",
      db.slipSense.kind == "combo" and items("slipSense") == [("Low (10 s)", "low"), ("Med (4 s)", "med"), ("High (2 s)", "high")]
      and db.slipSense.value == "high")
check("F: optionsDb: Turn for track drop-down 10 / 20 / 30 deg, config 30 -> 30",
      db.turnDeg.kind == "combo" and items("turnDeg") == [("10 deg", "10"), ("20 deg", "20"), ("30 deg", "30")] and db.turnDeg.value == "30")
check("F: optionsDb: off check boxes, sideslip unticked (default), turn for track ticked (turnForTrackCalls = false)",
      db.slipOff.kind == "checkbox" and db.slipOff.value is False and db.turnOff.kind == "checkbox" and db.turnOff.value is True)
check("F: optionsDb still never calls the gettext _()", o.eval("GETTEXT_CALLS") is None)

print("== G. v1.38 Add beacon sound (all aircraft, default ticked)")
l = lua()
check("G: empty config -> ticked", l.eval("D.values({}).beaconSnd") == "true")
check("G: beaconSoundAuto = false -> unticked", l.eval("D.values({beaconSoundAuto = false}).beaconSnd") == "false")
l.execute("S = {}; local c; for _, x in ipairs(D.CALLS) do if x.key == 'beaconSnd' then c = x end end; OK1 = c.set(S, 'false'); V1 = S.beaconSoundAuto; OK2 = c.set(S, 'true'); V2 = S.beaconSoundAuto")
check("G: unticking writes beaconSoundAuto = false, ticking true", l.eval("OK1") and l.eval("V1") is False and l.eval("OK2") and l.eval("V2") is True)
check("G: literal label", any(x.label == "Add beacon sound" for x in l.eval("D.CALLS").values()))

print("== H. v1.41 Wheel Menu locks key presses (navKeysLockDCS, default unticked)")
l = lua()
check("H: empty config -> unticked", l.eval("D.values({}).wheelLock") == "false")
check("H: navKeysLockDCS = true -> ticked", l.eval("D.values({navKeysLockDCS = true}).wheelLock") == "true")
l.execute("S = {}; local c; for _, x in ipairs(D.CALLS) do if x.key == 'wheelLock' then c = x end end; OK1 = c.set(S, 'true'); V1 = S.navKeysLockDCS; OK2 = c.set(S, 'false'); V2 = S.navKeysLockDCS")
check("H: ticking writes navKeysLockDCS = true, unticking false", l.eval("OK1") and l.eval("V1") is True and l.eval("OK2") and l.eval("V2") is False)
check("H: literal label", any(x.label == "Wheel Menu locks key presses" for x in l.eval("D.CALLS").values()))

done()
