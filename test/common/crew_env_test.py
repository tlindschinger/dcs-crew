# Offline test for the crew mode. Middle Way release 1 (15 Dec 2026) added DCS Options > Special >
# DCSCrew "Crew runs in: Auto / Mission scripting / Sandbox"; v1.38 f made Auto = Sandbox; v1.39 (Toni,
# 18 Dec: "Having sandbox and mission scripting modes is confusing for new users") removed the selector:
# Sandbox with the mission bridge is the only mode.
#   A. The selector is gone: no page option runsIn (SpecialDefs, the page hook, optionsDb, options.dlg,
#      optionsData); a runsIn value left on the page changes nothing.
#   B. The full hook, single player, every crew aircraft (Mosquito, UH-1H, Mi-8, OH-6), with the client
#      stand-ins of client_sandbox_test.py and the mission environment answering, with no setting and
#      with an older config's crewRunsIn = "mission" / "sandbox" / "auto": client mode forced (one log
#      line), the crew in the client world, nothing to the mission state, the bridge up, the crew menu,
#      a voice played through the hook, the lost-features note shown once (message box + crew-window
#      status line + log). crewRunsIn = "mission": one log line says it is ignored.
#   D. Without the mission bridge (v1.40: 'server' refused; protected missions have it) every lost menu item answers "... not available
#      in Sandbox mode"; "... on a multiplayer client" on an MP client; the note is built from what the
#      mission allows (object export off: threat calls / moving ships added; aircraft export off: said).
#   C. Host; the Gazelle (sandbox-first); the next mission; another aircraft in the same mission.
# Stand-ins only, not DCS. The other crew tests (test/mosquito, huey, mi8, oh6) still run the crew
# scripts in env.py's stand-in mission state (DCSCREW_DEFAULT_CREW_ENV, offline tests only).
import os, sys
import lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
from env import check, done, TOP

MOD = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew")
DEFS = os.path.join(MOD, "Common", "Options", "SpecialDefs.lua")
PAGE = os.path.join(MOD, "Common", "Options", "SpecialPage.lua")

print("== A. The selector is gone (v1.39)")
l = L.LuaRuntime(unpack_returned_tuples=True)
l.execute(f"D = dofile({DEFS!r})")
keys = list(l.eval("D.keys()").values())
check("runsIn is not a page option; D.CREW_ENV / D.crewEnv / D.setCrewEnv gone", "runsIn" not in keys
      and l.eval("D.CREW_ENV") is None and l.eval("D.crewEnv") is None and l.eval("D.setCrewEnv") is None)
check("D.index / D.values: no runsIn", l.eval("D.index().runsIn") is None and l.eval("D.values({ crewRunsIn = 'mission' }).runsIn") is None)
OPTS = os.path.join(MOD, "Options")
for f in ["optionsDb.lua", "options.dlg", "optionsData.lua"]:
    t = open(os.path.join(OPTS, f), encoding="utf-8").read()
    check(f"{f}: no Crew runs in / runsIn / Mission scripting", "Crew runs in" not in t and "runsIn" not in t
          and "Mission scripting" not in t and "CREW_ENV" not in t)
t = open(PAGE, encoding="utf-8").read()
check("SpecialPage.lua: no crewenv kind", "crewenv" not in t)
l.execute('''
STORE = { hotkey = "Ctrl+Shift+n" }
PAGEV, SETS, LOGS = {}, {}, {}
OD = { getPlugin = function(p, k) return PAGEV[k] end, setPlugin = function(p, k, v) SETS[#SETS + 1] = { k, v }; PAGEV[k] = v end,
       saveChanges = function() end }
SP = dofile(PAGEPATH)({ log = function(m) LOGS[#LOGS + 1] = m end, defs = D, optionsData = OD,
  store = function() return STORE end, saveConfig = function() end,
  checkHotkey = function(v) return v end, checkNavKey = function(v) return v end })
'''.replace("PAGEPATH", repr(PAGE)))
l.execute("SP.sync()")
l.execute("PAGEV.runsIn = 'mission'"); r = l.eval("SP.sync()")
check("a runsIn value left on the page: nothing written to the config, nothing changed",
      l.eval("STORE.crewRunsIn") is None and (r is None or not r.crew))

OD_LUA = r'''PAGEV = PAGEV or {}
package.loaded["Options.Data"] = { getPlugin = function(p, k) return PAGEV[k] end,
  setPlugin = function(p, k, v) PAGEV[k] = v end, saveChanges = function() end }'''

SRC = open(os.path.join(HERE, "client_sandbox_test.py"), encoding="utf-8").read()
exec(SRC[SRC.index("CLIENT = r'''"):SRC.index("PROFILES = [")])   # CLIENT (Lua stand-ins)

AIRCRAFT = [
    # key, type, crew, crew-script global, unit id, label, page crew id, has the bomb note
    ("Mosquito", "MosquitoFBMkVI", "Navigator", "MOSQUITO_NAVIGATOR_LOADED", "101", "Mosquito", True),
    ("UH-1H", "UH-1H", "Copilot", "HUEY_COPILOT_LOADED", "102", "Huey", False),
    ("Mi-8MT", "Mi-8MT", "Copilot", "MI8_COPILOT_LOADED", "102", "Mi-8", False),
    ("OH-6A", "OH-6A", "Copilot", "OH6_COPILOT_LOADED", "102", "OH-6", False),
]
WHERE = {"sp": "single player", "host": "host"}


def make_env(keys, typ, uid, mode, where="sp", protected=False, nobridge=False):
    # protected = True: the 'mission' state answers "Invalid state name" (a protected mission) -
    # no mission bridge (Middle Way release 2), the release-1 Sandbox answers
    root = E.make_root(keys, sounds={k: ["greeting.ogg", "a1.ogg", "a2.ogg"] for k in keys})
    e = E.Env(root, run_hook=False)
    e.run("ORIG_DOSTRING = net.dostring_in")
    e.run(CLIENT)
    e.run("DCSCREW_DEFAULT_CREW_ENV = nil")     # v1.38 f: the real default here (env.py keeps other tests on the mission state)
    # the mission environment answers (single player / host); the crew code it gets is recorded
    e.run("net.dostring_in = function(s, c) DOSTRING[#DOSTRING+1] = s; return ORIG_DOSTRING(s, c) end")
    if protected:
        e.run("local d = net.dostring_in; net.dostring_in = function(s, c) if s == 'mission' then return 'Invalid state name', false end return d(s, c) end")
    if nobridge:   # v1.40: protected missions have the bridge; no bridge = the 'server' state refused (autoexec.cfg)
        e.run("local d = net.dostring_in; net.dostring_in = function(s, c) if s == 'server' then return 'not allowed', false end return d(s, c) end")
    if where == "sp":
        e.run("DCS.isMultiplayer = function() return false end; DCS.isServer = function() return true end")
    else:
        e.run("DCS.isMultiplayer = function() return true end; DCS.isServer = function() return true end")
    e.run(OD_LUA)
    # v1.39: no selector; mode = an older version's config value crewRunsIn (ignored, Sandbox anyway)
    if mode: E.put(root + "/Config/DCSCrewConfig.lua", f'config = {{ crewRunsIn = "{mode}" }}\n')
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"; FL.born = true')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    return e


def errors(e):
    return [x for x in e.log() if (("error" in x.lower() and "env.error" not in x) or "attempt to" in x)
            and "menu wheel: picture method" not in x and "strip map: picture method" not in x]


MENU_LUA = r'''
function MENU_ALL()
  local m = CORE().menu(); local t = {}
  local function walk(id, path, depth)
    for _, k in ipairs(m.kids[id] or {}) do
      local n = path .. m.items[k].name
      t[#t + 1] = n
      if depth < 3 then walk(k, n .. " > ", depth + 1) end
    end
  end
  walk(m.root, "", 0)
  return table.concat(t, "|")
end
'''


def msgs(e):
    # the message box rows, wrapped lines joined back into one message each
    out = []
    for r in e.ev("CL().messages.rows()").values():
        if r.startswith("  ") and out: out[-1] += " " + r.strip()
        else: out.append(r)
    return out


for key, typ, crew, glob, uid, label, bomb in AIRCRAFT:
    # v1.39: one mode - with no setting and with an older config's crewRunsIn (mission / auto)
    for mode in ([None, "mission", "auto"] if key == "UH-1H" else [None, "mission"]):
        print(f"== B. {key}, single player, config crewRunsIn: {mode or 'not set'} (v1.39: Sandbox only)")
        e = make_env([key], typ, uid, mode)
        e.frames(8)
        one = f"{label}: crew runs in client/sandbox mode (single player), mission environment not used"
        check(f"{key} {mode}: one log line '{one}'", len(e.logs(one)) == 1)
        check(f"{key} {mode}: client mode forced, {crew} in the client world, nothing sent to the mission state",
              e.logs(f"client mode forced for this mission (sandbox: {key})")
              and e.logs(f"loading {crew} into this client's world") and not e.scripts_sent())
        check(f"{key} {mode}: the mission bridge is up", e.logs("mission bridge: up"))
        ign = "Crew runs in: Mission scripting (DCSCrewConfig.lua, older version) ignored - v1.39 has Sandbox mode only"
        check(f"{key} {mode}: " + ("the old setting ignored, logged once" if mode == "mission" else "no 'ignored' line"),
              len(e.logs(ign)) == (1 if mode == "mission" else 0))
        check(f"{key} {mode}: no errors", not errors(e))
        if errors(e): print("    ", errors(e)[:4])

    print(f"== B. {key}, single player, Sandbox: the crew's world, the note")
    e = make_env([key], typ, uid, None)
    e.frames(8)
    one = f"{label}: crew runs in client/sandbox mode (single player), mission environment not used"
    check(f"{key} sandbox: one log line '{one}'", len(e.logs(one)) == 1)
    check(f"{key} sandbox: client mode forced although the mission env answers",
          e.logs(f"client mode forced for this mission (sandbox: {key})"))
    check(f"{key} sandbox: {crew} loaded into the client world", e.logs(f"loading {crew} into this client's world")
          and e.ev(f"W().env and W().env.{glob} ~= nil"))
    check(f"{key} sandbox: nothing sent to the mission state (no a_do_script)", not e.scripts_sent())
    check(f"{key} sandbox: {crew} menu received", e.logs(f"{crew} menu received"))
    check(f"{key} sandbox: status 'on this PC (sandbox)'", e.logs("on this PC (sandbox)"))
    # the lost-features note: log, message box, crew-window status line - once
    note = [m for m in msgs(e) if "Sandbox mode - the " in m]
    check(f"{key} sandbox: note in the message box once", len(note) == 1 and f"the {crew} runs on this PC" in note[0])
    nt = note[0].replace("\n  ", " ") if note else ""
    check(f"{key} sandbox (mission bridge up): note lists only captures - not DF beacons / Signal Flares / F10 marks / hit / gunfire calls / DCS messages",
          "airfields captured during the mission" in nt and not any(x in nt for x in [
              "Divert Beacon", "Signal Flares", "F10 map marks", "We're hit", "Taking fire", "DCS message area", "bomb impact reports"]))
    check(f"{key} sandbox: no damage report in the note (gone in every mode)", "Status > Damage" not in nt)
    check(f"{key} sandbox: logged: what comes back through the bridge",
          e.logs("hit call, gunfire calls" + (", bomb reports" if bomb else "") + " work through the mission bridge)"))
    check(f"{key} sandbox: note logged once", len(e.logs(f"{label}: Sandbox mode - not available in single player here:")) == 1)
    e.press("Ctrl+Shift+n"); e.frames(0.3)
    txt = e.text() or ""
    check(f"{key} sandbox: crew window status line 'Sandbox mode - off here: captures'",
          "Sandbox mode - off here: captures" in txt and "F10 marks" not in txt and "hit call" not in txt)
    check(f"{key} sandbox: window and wheel menu show", e.shown() and e.ev("WINDOW.MenuBox.visible") and bool(e.ev("WINDOW.MenuBox.Menu1.text")))
    e.press("Ctrl+Shift+n"); e.frames(0.3)
    # a voice from the crew script: outSound in the world -> the hook's voice queue
    p0 = len(e.played()) + len(list(e.ev("CPLAYED").values()) if e.ev("CPLAYED ~= nil") else [])
    e.run("W().env.trigger.action.outSound('l10n/DEFAULT/a1.ogg')"); e.frames(2)
    p1 = len(e.played()) + len(list(e.ev("CPLAYED").values()) if e.ev("CPLAYED ~= nil") else [])
    check(f"{key} sandbox: a crew voice (outSound) plays through the hook", p1 > p0)
    # the client world as on an MP client (client_sandbox_test.py section 1), here in single player
    grp = "Own-1" if uid == "101" else "Heli-1"
    check(f"{key} sandbox: own unit = mission unit", e.ev("W().env.world.getPlayer():getName()") == grp + "-1")
    check(f"{key} sandbox: timers running in the world", e.ev("W().timerCount()") > 0)
    e.frames(5)
    pt = e.ev("W().env.world.getPlayer():getPoint()")
    check(f"{key} sandbox: own point follows LoGetSelfData", abs(pt.x - e.ev("FL.x")) < 1e-6 and abs(pt.z - e.ev("FL.z")) < 1e-6)
    check(f"{key} sandbox: route from the mission (mist.getGroupRoute)", e.ev(f"NSTR(W().env.mist.getGroupRoute('{grp}'))") >= 2)
    e.run(f"W().env.trigger.action.outTextForUnit({uid}, '{crew}: test line', 5)"); e.frames(0.3)
    check(f"{key} sandbox: crew text in the DCSCrew message box, none to the DCS message area",
          any(f"{crew}: test line" in m for m in msgs(e)) and not [o for o in e.out() if "test line" in o])
    check(f"{key} sandbox: MosquitoAuto sees client mode (DCSCREW_CLIENT_MODE)", e.ev("DCSCREW_CLIENT_MODE ~= nil and DCSCREW_CLIENT_MODE()") is True)
    e.frames(10)
    check(f"{key} sandbox: still one Sandbox line and one note after more frames",
          len(e.logs(one)) == 1 and len([m for m in msgs(e) if "Sandbox mode - the " in m]) <= 1
          and len(e.logs("Sandbox mode - not available in single player here:")) == 1)
    check(f"{key} sandbox: no errors", not errors(e))
    if errors(e): print("    ", errors(e)[:4])
    # the crew script is the same file in both modes, so its menu is too (release 1 doesn't hide the
    # items that can't work in Sandbox: they answer that they aren't available)
    e.run(MENU_LUA); sb = (e.ev("MENU_ALL()") or "").split("|")
    want = ["DCT Marker", "DCT Waypoint", "Nearest", "Nearest > Divert Beacon", "Nearest > Signal Flares", "Radio",
            "Status > Ammo", "Settings > Reload DCSCrew"] + (["Bomb Run"] if bomb else [])
    check(f"{key} sandbox: the full crew menu ({len(sb)} items, incl. {', '.join(want[-3:])})", all(w in sb for w in want))
    check(f"{key} sandbox: no Status > Damage (gone in every mode, 16 Dec)", "Status > Damage" not in sb)

MENU_SRC = open(os.path.join(HERE, "client_ndb_test.py"), encoding="utf-8").read()
exec(MENU_SRC[MENU_SRC.index("MENU_LUA = r'''"):MENU_SRC.index("\n\n\n", MENU_SRC.index("MENU_LUA = r'''"))].replace("MENU_LUA", "PRESS_LUA", 1))
RADIO = {"Mosquito": "R1155", "UH-1H": "ADF", "Mi-8MT": "ADF", "OH-6A": "ADF"}


def answer(e, path):
    n0 = len(msgs(e))
    ok = e.ev(f"MENU_PRESS({path!r})")
    e.frames(0.5)
    return ok, " ".join(msgs(e)[n0:])


for key, typ, crew, glob, uid, label, bomb in AIRCRAFT:
    print(f"== D. {key}, Sandbox without the mission bridge ('server' refused): every lost item answers")
    e = make_env([key], typ, uid, "sandbox", nobridge=True)
    e.frames(8)
    e.run(PRESS_LUA)
    NA = "not available in Sandbox mode"
    nt = " ".join(m.replace("\n  ", " ") for m in msgs(e) if "Sandbox mode - the " in m)
    check(f"{key} protected: the note lists hit / gunfire calls" + (", bomb reports" if bomb else "") + ", F10 marks; no DCS messages (16 Dec)",
          all(x in nt for x in ["We're hit", "Taking fire", "F10 map marks", "Signal Flares"] + (["bomb impact reports"] if bomb else []))
          and "DCS message area" not in nt)
    items = [("Nearest>Signal Flares", f"{crew}: Signal flares {NA}."),
             ("Nearest>Divert Beacon", f"{crew}: DF beacon {NA} - Nearest > Tune Radios > {RADIO[key]} to Beacon"),
             (f"Radio>{RADIO[key]} " + ("DF Mark" if bomb else "to DF Mark"), f"{crew}: No DF mark - F10 marks {NA}."),
             ("DCT Marker>No F10 marks", f"{crew}: F10 map marks {NA} - use the waypoint box or the F10 point key.")]
    if not bomb:
        items.append(("Status>LZ Brief", f"select a waypoint named LZ... or PZ... (F10 marks {NA})"))
    for path, want in items:
        ok, got = answer(e, path)
        check(f"{key} sandbox: {path.replace('>', ' > ')} answers '{want[:60]}'", ok and want in got)
        if not (ok and want in got): print("     got:", ok, got[:200])
    ok, got = answer(e, "Nearest>Airfields>Kutaisi")
    if not (ok and "no Nearest mark" in got): print("     got:", ok, got[:200], e.ev("MENU_NAMES('Nearest>Airfields')"))
    check(f"{key} sandbox: Nearest > Airfields > (first): set, '(no Nearest mark - F10 marks {NA})'",
          ok and "BRG/RNG ACTIVE (no Nearest mark - F10 marks " + NA + ")" in got)
    check(f"{key} sandbox: no '... multiplayer client' answer", not [m for m in msgs(e) if "multiplayer client" in m])
    check(f"{key} sandbox: no errors after the presses", not errors(e))
    if errors(e): print("    ", errors(e)[:4])
    if bomb:
        src = open(os.path.join(MOD, "Aircraft", "Mosquito", "Mosquito_NavigatorAI.lua"), encoding="utf-8").read()
        i = src.index('local function fireBombsAway()')   # v1.51: the computed-moment fallback (no release events)
        check("Mosquito: fireBombsAway asks notHere('Bomb impact reports', false) for the answer; no 'Bombs away!' there (v1.51: bomb count only) (static)",
              'CREW_TEXT.DF.notHere("Bomb impact reports", false)' in src[i:i + 700] and 'Bombs away!' not in src[i:i + 700])
        i = src.index('trigger.action.markToAll(id, "AUTO TARGET", pos, true, "")')
        check("Mosquito: the AUTO TARGET mark answers 'No AUTO TARGET mark - ' .. notHere (static)",
              '"Navigator: No AUTO TARGET mark - " .. nh' in src[i:i + 300])

print("== D. The note from what the mission allows")
e = make_env(["UH-1H"], "UH-1H", "102", "sandbox")
e.run("Export.LoIsObjectExportAllowed = function() return true end")
e.frames(8)
note = " ".join(m for m in msgs(e) if "Sandbox mode - the " in m)
check("object export on: no threat-calls line in the note", note and "missile and threat calls" not in note
      and "aircraft export is off" not in note)
e.press("Ctrl+Shift+n"); e.frames(0.3)
check("object export on: status line without 'threat calls'", "Sandbox mode - off here:" in (e.text() or "") and "threat calls" not in (e.text() or ""))
e = make_env(["UH-1H"], "UH-1H", "102", "sandbox")
e.run("Export.LoIsObjectExportAllowed = function() return false end")
e.frames(8)
note = " ".join(m for m in msgs(e) if "Sandbox mode - the " in m)
check("object export off: note adds the missile/threat calls and moving ships", "missile and threat calls, and moving ships" in note
      and "object export is off in this mission" in note)
check("object export off: logged too", e.logs("missile and threat calls, and moving ships in the divert list (object export is off"))
e.press("Ctrl+Shift+n"); e.frames(0.3)
check("object export off: status line ends with 'threat calls'", "threat calls" in (e.text() or ""))
e = make_env(["Mi-8MT"], "Mi-8MT", "102", "sandbox", nobridge=True)
e.run("Export.LoIsObjectExportAllowed = function() return true end; FL.allow = false")
e.frames(8)
note = " ".join(m for m in msgs(e) if "Sandbox mode - the " in m)
check("aircraft export off: the note says so (first), the crew can't start", "Not available here: aircraft export is off in this mission" in note
      and not e.logs("loading Copilot into this client's world"))
e.frames(10)
check("aircraft export off: one note only", len(e.logs("Mi-8: Sandbox mode - not available in single player here: aircraft export is off")) == 1)
e.run("FL.allow = true"); e.frames(10)
check("aircraft export back on: the crew starts, the full note once", e.logs("loading Copilot into this client's world")
      and len(e.logs("Mi-8: Sandbox mode - not available in single player here: F10 map marks")) == 1)

print("== D. MP client: the same items say '... on a multiplayer client'")
e = make_env(["OH-6A"], "OH-6A", "102", None)
e.run("DCS.isMultiplayer = function() return true end; DCS.isServer = function() return false end")
e.run("HANDLER.onMissionLoadEnd()"); e.frames(10)
e.run(PRESS_LUA)
ok, got = answer(e, "Nearest>Signal Flares")
check("MP client: Signal Flares answers 'not available on a multiplayer client'", ok and "Copilot: Signal flares not available on a multiplayer client." in got)
st_ = (e.ev("MENU_NAMES('Status')") or "").split("|")
check("MP client: no Status > Damage item (gone in every mode, 16 Dec)", "Ammo" in st_ and "Damage" not in st_)
ok, got = answer(e, "Nearest>Divert Beacon")
check("MP client: Divert Beacon keeps the v1.24 text", ok and "Copilot: No DF beacon on a multiplayer client" in got)
check("MP client: no Sandbox texts", not [m for m in msgs(e) if "Sandbox mode" in m])

print("== C1. Host")
e = make_env(["UH-1H"], "UH-1H", "102", None, where="host")
e.frames(8)
check("host: one line '(host)'", len(e.logs("Huey: crew runs in client/sandbox mode (host)")) == 1)
check("host: crew in the client world, nothing to the mission state", e.logs("loading Copilot into this client's world") and not e.scripts_sent())
check("host: no errors", not errors(e))

print("== C2. The Gazelle: sandbox-first, as before (an old crewRunsIn = mission changes nothing)")
for mode in [None, "mission"]:
    e = make_env(["SA342"], "SA342M", "102", mode)
    e.frames(8)
    check(f"Gazelle {mode}: the sandbox-first line only",
          len(e.logs("Gazelle: sandbox-first - crew runs in client/sandbox mode (single player), mission environment not used")) == 1
          and not e.logs("doesn't apply to the Gazelle"))
    check(f"Gazelle {mode}: crew in the client world, nothing to the mission state",
          e.logs("loading Copilot into this client's world") and not e.scripts_sent())
    check(f"Gazelle {mode}: no lost-features note (it was built without those features)",
          not e.logs("Sandbox mode - not available") and not [m for m in msgs(e) if "Sandbox mode - the " in m])
    check(f"Gazelle {mode}: status 'on this PC (sandbox-first)'", e.logs("on this PC (sandbox-first)"))

print("== C3. The next mission: Sandbox again, the note again, the old setting's line again")
e = make_env(["OH-6A"], "OH-6A", "102", "mission")
e.frames(8)
check("first mission: Sandbox, one 'ignored' line", e.logs("client mode forced for this mission (sandbox: OH-6A)")
      and len(e.logs("Mission scripting (DCSCrewConfig.lua, older version) ignored")) == 1 and not e.scripts_sent())
e.run("HANDLER.onSimulationStop()"); e.frames(1)
e.run("HANDLER.onMissionLoadEnd()"); e.frames(8)
check("next mission: client mode forced again, Copilot in the client world, no mission script",
      len(e.logs("client mode forced for this mission (sandbox: OH-6A)")) == 2 and not e.scripts_sent())
check("next mission: the note again (once for this mission)", len(e.logs("OH-6: Sandbox mode - not available in single player here:")) == 2)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:4])

print("== C4. Another aircraft in the same mission keeps Sandbox")
e = make_env(["UH-1H", "Mi-8MT"], "UH-1H", "102", None)
e.frames(8)
e.run('TYPE = "Mi-8MT"; MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "Mi-8MT"')
e.frames(10)
check("Mi-8 after the Huey: no unforce, no mission script", not e.logs("client mode off") and not e.scripts_sent())
check("Mi-8: its own line", len(e.logs("Mi-8: crew runs in client/sandbox mode")) == 1)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:4])

done()
