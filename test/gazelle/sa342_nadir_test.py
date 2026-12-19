# Offline test for DCSCrew Aircraft/SA342/Nav/SA342Nadir.lua v1.00 (Gazelle project, v1.35 candidate):
# wheel / menu Radio > "NADIR to Current" - the copilot keys the current point into the NADIR as BUT 9.
# Stand-ins only, not DCS: the NADIR of sa342_nadir_sim.lua follows the module's ASSUMED behaviour
# (Chuck's guide 2.4). 1-6 drive the module directly; 7 runs the whole hook (Common\Client sandbox,
# the copilot script's wheel, text key "nadir", the profile) as sandbox_first_test.py does.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "common")))
import lupa.lua51 as L
from env import check, done

DC = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew")
MODULE = os.path.join(DC, "Aircraft", "SA342", "Nav", "SA342Nadir.lua")
COPILOT = os.path.join(DC, "Aircraft", "SA342", "SA342_CopilotAI.lua")
PROFILE = os.path.join(DC, "Aircraft", "SA342", "profile.lua")
SIM = open(os.path.join(HERE, "sa342_nadir_sim.lua"), encoding="utf-8").read()

lua = L.LuaRuntime(unpack_returned_tuples=True)
lua.execute(SIM)
lua.globals().MODULE = MODULE
lua.execute(r'''
T = 0
function make(cfg)
  LOG, MSG, VOICE = {}, {}, {}
  CFG = cfg or {}
  N = dofile(MODULE)({ log = function(s) LOG[#LOG + 1] = s end, now = function() return T end, config = CFG,
    getDevice = function(id) if id == 22 then return NADIR end end, argument = nadirArg,
    Export = { list_cockpit_params = nadirParams, list_indication = nadirIndication },
    say = function(m) MSG[#MSG + 1] = m end, voice = function(f) VOICE[#VOICE + 1] = f end })
end
function run(sec) local t1 = T + sec; while T < t1 - 1e-9 do T = T + 0.02; N.frame() end end
function has(t, p) for _, s in ipairs(t) do if tostring(s):find(p, 1, true) then return true end end return false end
function join(t, sep) local o = {}; for _, v in ipairs(t) do o[#o + 1] = tostring(v) end; return table.concat(o, sep or " ") end
''')
ev, run = lua.eval, lua.execute
def fresh(setup="", cfg="nil"): run(f"nadirReset()\n{setup}\nmake({cfg})")
def msgs(): return list(ev("MSG").values())
def logs(): return list(ev("LOG").values())
def keys(lat, lon): return list(ev(f"N.keysFor({lat}, {lon})").values())
def enter(lat, lon, name="TGT", sec=25):
    r = ev(f"N.request({lat}, {lon}, {name!r})"); run(f"run({sec})"); return r

SRC = open(MODULE, encoding="utf-8").read()
print("== 1. Source")
check("ASCII only, NOT TESTED IN DCS / ASSUMED", all(ord(c) < 128 for c in SRC) and "NOT TESTED IN DCS" in SRC and "ASSUMED" in SRC)
check("BUT 9 is the only BUT (local BUT = 9; BUT 1-8 never touched)", "local BUT = 9" in SRC)
check("config keys for the unknowns: nadirTerreArg, nadirButArg, nadirEffCount / nadirEffMax, nadirKeys, nadirLonDigits, nadirUnknownAlign",
      all(k in SRC for k in ["nadirTerreArg", "nadirButArg", "nadirEffCount", "nadirEffMax", "nadirKeys", "nadirLonDigits", "nadirUnknownAlign"]))
CP = open(COPILOT, encoding="utf-8").read()
radio_menu = CP[CP.index('local menuRadio = navMenu.addSubMenuForGroup(gid, "Radio", menuRoot)'):CP.index("-- 6. Status")]
check("menu: \"NADIR to Current\" is a command in the Radio submenu", 'addCommandForGroup(gid, "NADIR to Current", menuRadio' in radio_menu)
check("wheel name NADIR->Current (fits 15)", '["NADIR to Current"] = "NADIR->Current"' in CP and len("NADIR->Current") <= 15)
calls = [i for i in range(len(CP)) if CP.startswith("CREW_TEXT.NADIR.toCurrent(", i) and not CP[max(0, i - 9):i] == "function "]
check(f"the copilot script calls toCurrent from the menu item only ({len(calls)} call)", len(calls) == 1 and "function() CREW_TEXT.NADIR.toCurrent(activeMarker) end" in radio_menu)
PR = open(PROFILE, encoding="utf-8").read()
check("profile: text key \"nadir\" -> nadir.request, module loaded from Nav\\SA342Nadir.lua",
      'key == "nadir"' in PR and "nadir.request(" in PR and "Nav\\\\SA342Nadir.lua" in PR)

# the copilot script is made by tools/port_sa342_from_oh6.py: the NADIR edits live there (a re-run keeps them)
import shutil, subprocess, tempfile
_t = tempfile.mkdtemp()
try:
    _top = os.path.normpath(os.path.join(HERE, "..", ".."))
    os.makedirs(os.path.join(_t, "tools"))
    shutil.copy(os.path.join(_top, "tools", "port_sa342_from_oh6.py"), os.path.join(_t, "tools"))
    shutil.copytree(os.path.join(DC, "Aircraft", "OH-6A"), os.path.join(_t, "mod", "Mods", "Services", "DCSCrew", "Aircraft", "OH-6A"))
    subprocess.run([sys.executable, os.path.join(_t, "tools", "port_sa342_from_oh6.py")], capture_output=True)
    _out = os.path.join(_t, "mod", "Mods", "Services", "DCSCrew", "Aircraft", "SA342", "SA342_CopilotAI.lua")
    check("tools/port_sa342_from_oh6.py makes SA342_CopilotAI.lua as it is (NADIR item and toCurrent included)",
          os.path.exists(_out) and open(_out, encoding="utf-8").read() == open(COPILOT, encoding="utf-8").read())
finally:
    shutil.rmtree(_t, ignore_errors=True)

print("== 2. Coordinates: rounding to 0.1 min, the key sequence")
def dm(v): return tuple(ev(f"{{N.dm({v})}}").values())
run("make()")
check("41.93216 (41 55.93) -> 41 55.9", dm(41.93216) == (41, 55, 9))
check("41.87650 (41 52.59) -> 41 52.6 (rounded, the guide truncates to 52.5)", dm(41.8765) == (41, 52, 6))
check("59.95 min carries: 41.99917 (41 59.95) -> 42 00.0", dm(41 + 59.95 / 60) == (42, 0, 0))
check("59.94 min stays: 41 59.9", dm(41 + 59.94 / 60) == (41, 59, 9))
check("negative: -33.5 -> 33 30.0", dm(-33.5) == (33, 30, 0))
k = keys(41.93216, 41.8765)
check(f"N / E (Kobuleti): {' '.join(k)}", k == ["9", "ENT", "EFF*", "N", "4", "1", "5", "5", "9", "DOWN", "EFF*", "E", "4", "1", "5", "2", "6", "ENT"])
k = keys(-34.6, -58.38)
check(f"S / W: {' '.join(k)}", k[3] == "S" and k[4:9] == ["3", "4", "3", "6", "0"] and k[11] == "W" and k[12:17] == ["5", "8", "2", "2", "8"])
k = keys(36.2362, -115.0342)
check(f"Nevada (Nellis, 115 02.1 W): 3-digit longitude {' '.join(k)}", k[11] == "W" and k[12:18] == ["1", "1", "5", "0", "2", "1"] and k[-1] == "ENT")
k = keys(43.6, 1.4)
check(f"1.4 E: 2-digit degrees (01 24.0) {' '.join(k)}", k[12:17] == ["0", "1", "2", "4", "0"])
run("make({ nadirLonDigits = 3 })")
check("nadirLonDigits = 3: 041 52.6", keys(41.93216, 41.8765)[12:18] == ["0", "4", "1", "5", "2", "6"])
run("make()")
check("text: '41 55.9 North, 041 52.6 East'", ev("N.text(41.93216, 41.8765)") == "41 55.9 North, 041 52.6 East")

print("== 3. The entry (cockpit params readable, TERRE / BUT set, aligned)")
fresh()
check("request accepted", enter(41.93216, 41.8765, "Kobuleti") is True)
check(f"BUT 9 stored: {ev('NS.db[9].h1')} {ev('NS.db[9].l1')} / {ev('NS.db[9].h2')} {ev('NS.db[9].l2')}",
      (ev("NS.db[9].h1"), ev("NS.db[9].l1"), ev("NS.db[9].h2"), ev("NS.db[9].l2")) == ("N", "41559", "E", "41526"))
check("BUT 1-8 unchanged", all(ev(f"NS.db[{i}].l1") == f"4{i}000" and ev(f"NS.db[{i}].l2") == f"4{i}000" for i in range(1, 9)))
check("the NADIR is on BUT 9, not editing", ev("NS.but") == 9 and ev("NS.edit") is None)
pr = list(ev("NS.presses").values())
check(f"presses start '9 ENT', EFF until empty (5 digits + the N), end ENT: {' '.join(pr)}", pr[:2] == ["9", "ENT"] and pr[-1] == "ENT"
      and pr[2:8] == ["EFF"] * 6 and pr[8] == "2")
check("no digit 1-8 pressed before the 9 / ENT (no other BUT selected)", pr[0] == "9")
cl = list(ev("NS.clicks").values())
check("every key 1 then 0 (pairs on the same command)", all(cl[i].endswith("=1") and cl[i + 1] == cl[i][:-1] + "0" for i in range(0, len(cl), 2)))
check("knobs not turned (already TERRE / BUT)", not [c for c in cl if c.startswith("3002") or c.startswith("3003")])
m = msgs()
check(f"said: {m[-1:]}", m and m[-1] == "Copilot: NADIR BUT 9 set to Kobuleti, 41 55.9 North, 041 52.6 East")
check("voice cp_nadir_set.ogg asked", list(ev("VOICE").values()) == ["cp_nadir_set.ogg"])
lg = logs()
check("log: plan with the keys", ev("has(LOG, 'plan: BUT 9 = Kobuleti (41 55.9 North, 041 52.6 East), keys 9 ENT EFF* N 4 1 5 5 9 DOWN EFF* E 4 1 5 2 6 ENT')"))
check("log: every press ('key EFF (3023) 1/0')", ev("has(LOG, 'key EFF (3023) 1/0')") and ev("has(LOG, 'key 9 (3018) 1/0')") and ev("has(LOG, 'key DOWN (3008) 1/0')"))
check("log: EFF count needed per line", ev("has(LOG, 'line1: digits gone after 5 EFF, hemisphere still shown (N ) - one more EFF')") and ev("has(LOG, 'line1 empty after 6 EFF')") and ev("has(LOG, 'line2 empty after 6 EFF')"))
check("log: knobs before / after and the readback", ev("has(LOG, 'before: knobs brightness 330=0.80, mode 331=0.40 (TERRE), parameter 332=1.00 (BUT)')")
      and ev("has(LOG, 'knobs after: brightness 330=0.80, mode 331=0.40 (TERRE)')")
      and ev("has(LOG, 'readback: display (params): BUT 9, line 1 [N 41559], line 2 [E 41526], cautions none')"))
check("busy while keying, then free", not ev("N.busy()"))
fresh()
enter(36.2362, -115.0342, "Nellis")
check(f"Nevada: W 115021 stored ({ev('NS.db[9].h2')} {ev('NS.db[9].l2')}), said West",
      ev("NS.db[9].l2") == "115021" and ev("NS.db[9].h2") == "W" and "036 14.2 North" not in msgs()[-1] and "115 02.1 West" in msgs()[-1])
fresh()
enter(-34.6, -58.38, "BA")
check("S / W stored: S 34360 / W 58228", (ev("NS.db[9].h1"), ev("NS.db[9].l1"), ev("NS.db[9].h2"), ev("NS.db[9].l2")) == ("S", "34360", "W", "58228"))

print("== 4. Knobs: only TERRE / BUT, before and after logged")
fresh("NS.A[331] = 0.2; NS.A[332] = 0.0")
enter(41.93216, 41.8765)
check("VEILLE -> TERRE (3002 = 0.4), VENT -> BUT (3003 = 1)", ev("NS.A[331]") == 0.4 and ev("NS.A[332]") == 1.0
      and "3002=0.4" in ev("join(NS.clicks)") and "3003=1" in ev("join(NS.clicks)"))
check("log: knob before / after ('mode TERRE: 3002 = 0.40 (arg 331 was 0.20)', 'arg 331 now 0.40')",
      ev("has(LOG, 'mode TERRE: 3002 = 0.40 (arg 331 was 0.20)')") and ev("has(LOG, 'mode TERRE: arg 331 now 0.40')")
      and ev("has(LOG, 'parameter BUT: 3003 = 1.00 (arg 332 was 0.00)')"))
check("entry done after the knobs", ev("NS.db[9].l1") == "41559")
fresh("NS.A[332] = 0.8; NS.knobDead[3003] = true")
enter(41.93216, 41.8765)
check(f"parameter knob doesn't turn: stopped, no key pressed: {msgs()[-1:]}", "parameter knob didn't turn" in msgs()[-1]
      and ev("#NS.presses") == 0 and ev("NS.db[9].l1") == "49000")
fresh("NS.A[331] = 0.6")
enter(41.93216, 41.8765)
check("MER -> TERRE for the entry (the procedure), logged", ev("NS.A[331]") == 0.4 and ev("has(LOG, 'arg 331 was 0.60')"))

print("== 5. Refusals: nothing pressed")
def refused(setup, lat=41.9, lon=41.8, cfg="nil"):
    fresh(setup, cfg); r = ev(f"N.request({lat}, {lon}, 'TGT')"); run("run(5)")
    return r is False and ev("#NS.clicks") == 0, (msgs() or [""])[-1]
ok, m = refused("NS.cautions.ERR = true; NS.cautions.NAV = true")
check(f"not aligned (ERR / NAV lit): {m}", ok and "NADIR not aligned (ERR, NAV lit)" in m and list(ev("VOICE").values()) == ["cp_nadir_not_aligned.ogg"])
ok, m = refused("NS.cautions.PANNE = true")
check(f"PANNE lit: not aligned: {m}", ok and "not aligned" in m)
ok, m = refused("NS.cautions.AIR = true")
check("AIR alone doesn't stop it (cfg nadirAlignCautions)", not ok)
ok, m = refused("NS.A[331] = 0")
check(f"mode ARRET: {m}", ok and "the NADIR is off (mode ARRET)" in m)
ok, m = refused("NS.A[331] = 1.0")
check(f"TEST SOL: {m}", ok and "TEST SOL" in m)
ok, m = refused("NS.A[330] = 0")
check(f"brightness OFF: {m}", ok and "brightness knob at OFF" in m)
ok, m = refused("", "nil", "nil")
check(f"no current point: {m}", ok and "No current point" in m)
ok, m = refused("NS.read = 'none'", cfg="{ nadirUnknownAlign = 'refuse' }")
check(f"display unreadable + nadirUnknownAlign 'refuse': {m}", ok and "can't read its cautions" in m)
fresh(); ev("N.request(41.9, 41.8, 'A')")
check("a second request while keying: 'still keying'", ev("N.request(41.9, 41.8, 'B')") is False and "still keying" in msgs()[-1])

print("== 6. Other readings of the display")
fresh("NS.read = 'ind'")
enter(41.93216, 41.8765, "Kobuleti")
check("list_indication(2) found and used for the readback", ev("has(LOG, 'NADIR display found at list_indication(2)')")
      and ev("has(LOG, 'readback: display (list_indication(2)): BUT 9, line 1 [N 41559], line 2 [E 41526]')") and "set to Kobuleti" in msgs()[-1])
fresh("NS.read = 'none'")
enter(41.93216, 41.8765)
check("display unreadable: fixed 8 EFF per line, entry still right (line cleared), logged as not confirmed",
      ev("NS.db[9].l1") == "41559" and ev("has(LOG, 'line1 8 EFF (fixed count')") and ev("has(LOG, 'WARNING: alignment cautions not readable')")
      and ev("has(LOG, 'entry not confirmed')"))
fresh("NS.effEach = 0")
enter(41.93216, 41.8765)
check(f"EFF doesn't clear the line: stopped after nadirEffMax: {msgs()[-1:]}", "didn't clear after 10 EFF" in msgs()[-1] and ev("NS.db[9].l1") == "49000")
fresh("NS.effEach = 0", "{ nadirEffMax = 3 }")
enter(41.93216, 41.8765)
check("nadirEffMax = 3", "after 3 EFF" in msgs()[-1])
fresh("NS.effEach = 2")
enter(41.93216, 41.8765)
check("display mismatch caught (an EFF that clears 2 is fine; readback compared)", "set to TGT" in msgs()[-1])
fresh("NS.drop = '5'")
enter(41.93216, 41.8765, "X")
check(f"a key the NADIR missed: the readback differs -> 'check it': {msgs()[-1:]}", "keyed to X" in msgs()[-1] and "check it" in msgs()[-1]
      and list(ev("VOICE").values()) == ["cp_nadir_check.ogg"])

print("== 7. The whole hook: wheel Radio > NADIR->Current, nothing on a DCT change")
SF = open(os.path.join(HERE, "sandbox_first_test.py"), encoding="utf-8").read()
exec(SF[SF.index("# the cockpit: device 0 args"):SF.index("def errors(e):")])
import env as E
SRC_CL = open(os.path.join(HERE, "..", "common", "client_sandbox_test.py"), encoding="utf-8").read()
exec(SRC_CL[SRC_CL.index("CLIENT = r'''"):SRC_CL.index("PROFILES = [")])
e = gazelle_env("sp")
e.run(SIM)
e.run("""
local GD = Export.GetDevice
rawset(Export, "GetDevice", function(id) if id == 22 then return NADIR end return GD(id) end)
local ga = DEV0.get_argument_value
DEV0.get_argument_value = function(s, n) if n >= 330 and n <= 332 then return NS.A[n] end return ga(s, n) end
rawset(Export, "list_cockpit_params", nadirParams)
rawset(Export, "list_indication", nadirIndication)
""")
e.frames(8)
def key(k, wait=0.6): e.run(f"WINDOW.hot['{k}']()"); e.frames(wait)
def buttons(): return [e.ev(f"WINDOW.MenuBox.Menu{i}.text").replace(" >", "") for i in range(1, 10) if e.ev(f"WINDOW.MenuBox.Menu{i}.visible")]
def title(): return e.ev("WINDOW.MenuBox.MenuTitle.text")
def wmsgs(): return " | ".join(e.ev("CL().messages.rows()").values())
NAV = {"hl": 0, "stack": []}
def choose(label):
    items = buttons()
    if label not in items: return False
    k = items.index(label)
    for _ in range((k - NAV["hl"]) % len(items)): key("d", 0.1)
    t0 = title(); key("w", 1.2)
    if title() != t0: NAV["stack"].append(k); NAV["hl"] = 0
    else: NAV["hl"] = k
    return True
def back(): key("s", 0.6); NAV["hl"] = NAV["stack"].pop() if NAV["stack"] else 0
check("NADIR module loaded", e.logs("NADIR to Current loaded"))
e.press("Ctrl+Shift+n"); e.frames(0.5)
check("Radio submenu opens", choose("Radio") and title() == "Copilot > Radio")
rb = buttons()
check(f"Radio has NADIR->Current: {rb}", "NADIR->Current" in rb)
check("no current point: 'No current point', nothing sent, nothing clicked", choose("NADIR->Current") and (e.frames(1) or True)
      and "No current point" in wmsgs() and not e.logs("NADIR request") and e.ev("#NS.clicks") == 0)
back()
check("DCT Waypoint > WP1", choose("DCT Waypoint") and choose("WP1 (index 1)") and (e.frames(3) or True) and "Selected waypoint" in wmsgs())
check("nothing automatic on the DCT change: no NADIR request, no click", not e.logs("NADIR request") and e.ev("#NS.clicks") == 0)
back()
choose("Radio")
check("Radio > NADIR->Current: request sent with lat / long and the name", choose("NADIR->Current") and (e.frames(2) or True)
      and [l for l in e.logs("NADIR request: set|") if "|WP1" in l])
e.frames(25)
check(f"BUT 9 keyed in the NADIR stand-in ({e.ev('NS.db[9].h1')} {e.ev('NS.db[9].l1')} / {e.ev('NS.db[9].h2')} {e.ev('NS.db[9].l2')})",
      e.ev("NS.but") == 9 and e.ev("NS.db[9].l1") != "49000" and e.ev("NS.db[1].l1") == "41000")
check("said on screen: 'Copilot: NADIR BUT 9 set to WP1, 41 57.3 North, ...'", e.logs("client message (10 s): Copilot: NADIR BUT 9 set to WP1, "))
errs = [l for l in e.log() if "error" in l.lower() or "attempt to" in l]   # env.error lines too
errs = [l for l in errs if "picture method" not in l]
check(f"no errors in the log {errs[:3]}", not errs)
SNDD = os.path.join(DC, "Aircraft", "SA342", "Sounds")
CLIPS = ("cp_nadir_set.ogg", "cp_nadir_not_aligned.ogg", "cp_nadir_off.ogg", "cp_no_current_point.ogg", "cp_nadir_check.ogg")
check("NADIR clips in Aircraft/SA342/Sounds with vol80/60/40/20 copies, real Ogg, listed in Sounds/README.txt",
      all(open(os.path.join(SNDD, d, n), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20") for n in CLIPS)
      and all(n in open(os.path.join(SNDD, "README.txt"), encoding="utf-8").read() for n in CLIPS))
src = open(MODULE, encoding="utf-8").read()
check("every NADIR clip name is played by SA342Nadir.lua", all('"' + n + '"' in src for n in CLIPS))
done()
