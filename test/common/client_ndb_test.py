# Offline test for DCSCrew v1.24: Nearest > Tune Radios > ADF / R1155 to Beacon on a multiplayer
# CLIENT (no DF transmitters there): the crew tunes the closest NDB within 5 NM of the divert
# target, from the map's Mods\terrains\<map>\Beacons.lua (Common\Radio\MapRadio.lua R.ndbs, passed
# to the crew script in its DF settings global); none within 5 NM -> no tuning, the crew says so.
# Also: Divert Beacon on a client says it isn't available; Radio > ADF / R1155 to DF Mark says
# F10 marks don't reach a client. All four crews. Stand-ins only (client_sandbox_test.py's
# client world, a fake Beacons.lua), not DCS.
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import env as E
from env import check, done

_S = open(os.path.join(HERE, "client_sandbox_test.py"), encoding="utf-8").read()
exec(_S[_S.index("CLIENT = r'''"):_S.index("\nfor key, typ, crew, glob, uid in PROFILES:")])   # CLIENT, PROFILES, errors()

# Kutaisi (terrain airdrome 21) is at x = -1000, z = 2000 in the client stand-ins
BEACONS_NEAR = r'''
-- written like a DCS terrain Beacons.lua (constants defined outside the file)
beacons = {
    { display_name = _('Kutaisi'); beaconId = 'airfield21_0'; type = BEACON_TYPE_VOR; callsign = 'KTV';
      frequency = 113600000.0; position = { -1000.0, 45.0, 2100.0 }; };
    { display_name = _('Kutaisi NDB'); beaconId = 'airfield21_1'; type = BEACON_TYPE_AIRPORT_HOMER; callsign = 'KT';
      frequency = 477000.0; position = { 1500.0, 45.0, 3000.0 }; };
    { display_name = _('Far NDB'); beaconId = 'world_1'; type = BEACON_TYPE_HOMER; callsign = 'FAR';
      frequency = 300000.0; position = { -1000.0, 45.0, 14000.0 }; };
    { display_name = _('Broadcast'); beaconId = 'world_2'; type = BEACON_TYPE_BROADCAST_STATION; callsign = '';
      frequency = 1200000.0; position = { 3000.0, 45.0, 2000.0 }; };
    { display_name = _('TACAN'); beaconId = 'world_3'; type = BEACON_TYPE_TACAN; callsign = 'TCN';
      frequency = 1108000000.0; channel = 44; position = { -1000.0, 45.0, 2000.0 }; };
}
'''
BEACONS_FAR = r'''
beacons = {
    { display_name = _('Far NDB'); type = BEACON_TYPE_HOMER; callsign = 'FAR'; frequency = 300000.0;
      position = { -1000.0, 45.0, 14000.0 }; };
}
'''

RADIO = {"Mosquito": "R1155", "UH-1H": "ADF", "Mi-8MT": "ADF", "OH-6A": "ADF"}
CREW = {"Mosquito": "Navigator", "UH-1H": "Copilot", "Mi-8MT": "Copilot", "OH-6A": "Copilot"}

MENU_LUA = r'''
function MENU_FIND(path)
  local m, press = CORE().menu()
  local cur = m.root
  for name in path:gmatch("[^>]+") do
    local found
    for _, id in ipairs(m.kids[cur] or {}) do
      local n = m.items[id].name
      if n == name or n:sub(1, #name) == name then found = id; break end
    end
    if not found then return nil end
    cur = found
  end
  return cur
end
function MENU_PRESS(path)
  local id = MENU_FIND(path)
  if not id then return false end
  local _, press = CORE().menu(); press(id); return true
end
function MENU_NAMES(path)
  local m = CORE().menu(); local t = {}
  for _, id in ipairs(m.kids[MENU_FIND(path) or -1] or {}) do t[#t+1] = m.items[id].name end
  return table.concat(t, "|")
end
'''


def env_with(key, typ, uid, beacons):
    inst = tempfile.mkdtemp()
    if beacons is not None:
        E.put(inst + "/Mods/terrains/Caucasus/Beacons.lua", beacons)
    root = E.make_root([key], sounds={key: ["a1.ogg"]})
    e = E.Env(root, run_hook=False)
    e.run(CLIENT)
    e.run(MENU_LUA)
    e.hook.globals().INST = inst
    e.run("require('lfs').currentdir = function() return INST end")
    e.run(f'TYPE = "{typ}"; UNIT_ID = "{uid}"')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    e.frames(6)
    return e


def press(e, path, wait=3):
    ok = e.ev(f"MENU_PRESS({path!r})")
    e.frames(wait)
    return ok


def rows(e):
    # messages wrap over rows; join continuation rows ("  ...") back to one line each
    out = []
    for r in e.ev("CL().messages.rows()").values():
        if r.startswith("  ") and out: out[-1] += " " + r.strip()
        else: out.append(r)
    return out


def requests(e):
    return [l.split("radio request: ", 1)[1] for l in e.log() if "radio request: " in l]


def select_kutaisi(e, crew):
    press(e, f"Nearest>Airfields>Refresh List")
    return press(e, f"Nearest>Airfields>Kutaisi")


for key, typ, crew_, glob, uid in PROFILES:
    crew, rad = CREW[key], RADIO[key]
    print(f"== {key}: closest NDB within 5 NM on a client")
    e = env_with(key, typ, uid, BEACONS_NEAR)
    check(f"{key}: crew loaded in the client world", e.logs(f"loading {crew} into this client's world"))
    check(f"{key}: NDBs read from Beacons.lua (VOR / TACAN left out)", e.logs("3 NDB(s) read from") and
          e.logs("client: 3 NDB(s) for Nearest > Tune Radios"))
    df = e.ev(f"W().env.{ {'Mosquito': 'MOSQUITOCREW_DF', 'UH-1H': 'HUEYCREW_DF', 'Mi-8MT': 'MI8CREW_DF', 'OH-6A': 'OH6CREW_DF'}[key] }")
    check(f"{key}: DF settings say client, with the NDB list", df.client is True and len(df.ndbs) == 3)
    tune = e.ev("MENU_NAMES('Nearest>Tune Radios')")
    radio = e.ev("MENU_NAMES('Radio')")
    print("    Tune Radios:", tune, "| Radio:", radio)
    check(f"{key}: Nearest > Tune Radios keeps '{rad} to Beacon'", f"{rad} to Beacon" in tune.split("|"))
    mark = "R1155 DF Mark" if key == "Mosquito" else "ADF to DF Mark"    # Mosquito: the 15-character wheel name
    check(f"{key}: Radio has '{mark}', no '{rad} to Beacon'",
          mark in radio.split("|") and f"{rad} to Beacon" not in radio.split("|"))
    # no divert yet
    press(e, f"Nearest>Tune Radios>{rad} to Beacon")
    check(f"{key}: no divert -> told to pick one, nothing tuned", any("No divert" in r for r in rows(e)) and not requests(e))
    check(f"{key}: Kutaisi selected", select_kutaisi(e, crew))
    e.run("LOG = {}")
    press(e, f"Nearest>Tune Radios>{rad} to Beacon", wait=4)
    rq = requests(e)
    print("    requests:", rq, [r for r in rows(e) if "NDB" in r][-1:])
    want = ("tune|477000|NDB KT" if key == "Mosquito" else "tune|ADF|477000|NDB KT")
    check(f"{key}: {rad} to Beacon -> closest NDB KT 477 (not the VOR / broadcast / far one)", rq == [want])
    check(f"{key}: crew says which NDB and how far",
          any(f"{crew}: Nearest NDB to Kutaisi: KT," in r and "1.5 NM from the field" in r and f"tuning the {rad}" in r for r in rows(e)))
    # Divert Beacon (DF transmitter) on a client
    press(e, "Nearest>Divert Beacon")
    check(f"{key}: Divert Beacon on a client says it isn't available",
          any("No DF beacon on a multiplayer client" in r and f"{rad} to Beacon tunes the nearest NDB" in r for r in rows(e)))
    check(f"{key}: no transmitter error logged", not e.logs("radio transmitters are not available"))
    e.run("LOG = {}")
    press(e, f"Radio>{mark}")
    check(f"{key}: Radio > {rad} to DF Mark on a client: marks don't reach it, nothing tuned",
          any("No DF mark - F10 marks don't reach a multiplayer client." in r for r in rows(e)) and not requests(e))
    check(f"{key}: no errors", not errors(e))
    if errors(e): print("    ", errors(e)[:5])

    print(f"== {key}: no NDB within 5 NM")
    e = env_with(key, typ, uid, BEACONS_FAR)
    select_kutaisi(e, crew)
    e.run("LOG = {}")
    press(e, f"Nearest>Tune Radios>{rad} to Beacon", wait=4)
    check(f"{key}: none within 5 NM -> says so, {rad} not tuned",
          any(f"{crew}: No NDB within 5 NM of Kutaisi - {rad} not tuned." in r for r in rows(e)) and not requests(e))

    if key == "UH-1H":
        print(f"== {key}: no Beacons.lua for the map")
        e = env_with(key, typ, uid, None)
        check("no Beacons.lua -> logged", e.logs("no Mods\\terrains\\Caucasus\\Beacons.lua found"))
        select_kutaisi(e, crew)
        e.run("LOG = {}")
        press(e, f"Nearest>Tune Radios>{rad} to Beacon", wait=4)
        check("no list -> says so, not tuned", any("No NDB list for this map" in r and "ADF not tuned" in r for r in rows(e))
              and not requests(e))

print("== MapRadio.ndbs: type and band filter")
import lupa.lua51 as L
lua = L.LuaRuntime(unpack_returned_tuples=True)
d = tempfile.mkdtemp()
E.put(d + "/Mods/terrains/Caucasus/Beacons.lua", BEACONS_NEAR.replace("BEACON_TYPE_BROADCAST_STATION", "1024"))
lua.globals().D = d
mk = lua.execute("local f = loadfile(...); return f()", os.path.join(E.TOP, "mod/Mods/Services/DCSCrew/Common/Radio/MapRadio.lua"))
R = lua.eval("function(mk) return mk({ log = function() end, installDir = function() return D end, getTheatre = function() return 'Caucasus' end }) end")(mk)
lua.execute("io.open = (function(o) return function(p, m) return o((p:gsub('\\\\', '/')), m) end end)(io.open)")
lst = R.ndbs()
got = sorted((n.callsign, n.hz, n.kind) for n in lst.values()) if lst else []
print("   ", got)
check("NDBs: homers + a numeric-type beacon in the NDB band; no VOR / TACAN",
      got == [("", 1200000, ""), ("FAR", 300000, "HOMER"), ("KT", 477000, "AIRPORT_HOMER")])
done()
