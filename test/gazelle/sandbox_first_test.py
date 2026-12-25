# Offline test for the Gazelle project: the SA342 profile is SANDBOX-FIRST (Toni, 15 Dec 2026).
# The crew runs in the Common\Client sandbox in single player, as the host and as a multiplayer client,
# even when the mission environment answers; one log line says so. The full hook with the client
# stand-ins of test/common/client_sandbox_test.py (Export flight data, terrain, mission table, sound
# module, message box). Then the wheel: the Gazelle's top-level items, the Hover submenu, (v1.36) Divert
# Beacon / Signal Flares / ADF to DF Mark in the menu again (the mission bridge), and the hover hold driven from the wheel ("Control" at the top level and in
# Hover, Move Up / Turn Right) against a cockpit stand-in whose stick args follow LoSetCommand.
# Stand-ins only, not DCS.
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
COMMON = os.path.normpath(os.path.join(HERE, "..", "common"))
sys.path.insert(0, COMMON)
import env as E
from env import check, done

SRC = open(os.path.join(COMMON, "client_sandbox_test.py"), encoding="utf-8").read()
exec(SRC[SRC.index("CLIENT = r'''"):SRC.index("PROFILES = [")])   # CLIENT (Lua stand-ins)

# the cockpit: device 0 args - the stick / pedals / collective follow LoSetCommand as Toni's first DCS
# test measured (v1.31: arg 74 = -command, arg 71 / 266 = command; v1.32: pitch / roll arg offset -0.09 as in Toni's log, collective arg 104 = -0.5 * command
# + 0.5), the Gazelle gauges in the green; other devices as CLIENT's
COCKPIT = r'''
GENERIC = Export.GetDevice(1)
AXV = { [2013] = 0.1, [2014] = -0.05, [2015] = 0.2, [2087] = 0.2 }
AXSENT = {}
ARGS = { [52] = 0.79, [135] = 0.80, [16] = 0.40, [15] = 0.5, [94] = 0.1 }
local AXARG = { [74] = 2013, [71] = 2014, [266] = 2015 }
DEV0 = { get_argument_value = function(_, n)
  if n == 74 then return -AXV[2013] - 0.09 end
  if n == 71 then return AXV[2014] - 0.09 end
  if AXARG[n] then return AXV[AXARG[n]] end
  if n == 104 then return -0.5 * AXV[2087] + 0.5 end
  return ARGS[n] or 0 end }
rawset(Export, "GetDevice", function(id) if id == 0 then return DEV0 end; return GENERIC end)
rawset(Export, "LoSetCommand", function(c, v) AXSENT[#AXSENT + 1] = { c = c, v = v }; if AXV[c] then AXV[c] = v end end)
IAS = 58
rawset(Export, "LoGetIndicatedAirSpeed", function() return IAS end)
function HOVERNOW() FL.vx = 0; FL.vy = 0; FL.vz = 0; FL.agl = 6; FL.y = 106; IAS = 2 end
'''


def gazelle_env(where="sp", typ="SA342M", extra=None):
    root = E.make_root(["SA342"] + (extra or []), sounds={"SA342": ["greeting.ogg", "cp_i_have_control.ogg", "cp_you_have_control.ogg",
                                                                   "cp_moving_up.ogg", "cp_moving_down.ogg", "cp_turning_left.ogg", "cp_turning_right.ogg",
                                                                   "cp_hands_off.ogg", "cp_low_limit_5ft.ogg", "cp_low_limit.ogg"]})
    e = E.Env(root, run_hook=False)
    e.run("ORIG_DOSTRING = net.dostring_in")
    e.run(CLIENT)
    if where != "client":
        # the mission environment answers (single player / host)
        e.run("net.dostring_in = function(s, c) DOSTRING[#DOSTRING+1] = s; return ORIG_DOSTRING(s, c) end")
    if where == "sp":
        e.run("DCS.isMultiplayer = function() return false end; DCS.isServer = function() return true end")
    elif where == "host":
        e.run("DCS.isMultiplayer = function() return true end; DCS.isServer = function() return true end")
    e.run(COCKPIT)
    e.run(f'TYPE = "{typ}"; UNIT_ID = "102"; FL.born = true')
    e.run(f'MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "{typ}"')
    e.load_hook()
    e.run("HANDLER.onMissionLoadEnd()")
    return e


def errors(e):
    return [l for l in e.log() if (("error" in l.lower() and "env.error" not in l) or "attempt to" in l)
            and "menu wheel: picture method" not in l and "strip map: picture method" not in l]


def mission_scripts(e):
    # crew / MIST / copilot code sent to the mission state (the env's own flag polling excluded)
    return [s for s in e.ev("DOSTRING").values() if "a_do_script" in s or "SA342_COPILOT" in s or "mist" in s.lower()]


WHERE = {"sp": "single player", "host": "host", "client": "multiplayer client"}
for where, label in WHERE.items():
    print(f"== 1. {label}: the crew in client/sandbox mode")
    e = gazelle_env(where)
    e.frames(8)
    check(f"{where}: one log line 'sandbox-first ... ({label})'",
          len(e.logs(f"Gazelle: sandbox-first - crew runs in client/sandbox mode ({label}), mission environment not used")) == 1)
    check(f"{where}: copilot script loaded into the client world", e.logs("loading Copilot into this client's world")
          and e.ev("W().env and W().env.SA342_COPILOT_LOADED ~= nil"))
    check(f"{where}: no crew code sent to the mission environment", not mission_scripts(e))
    check(f"{where}: no net.dostring_in('mission') crew (no a_do_script)", not e.scripts_sent())
    check(f"{where}: copilot menu received", e.logs("Copilot menu received"))
    check(f"{where}: status 'on this PC (sandbox-first / multiplayer client)'",
          e.logs("on this PC (sandbox-first)") or (where == "client" and e.logs("on this PC (multiplayer client)")))
    if where != "client":
        check(f"{where}: client mode forced although the mission env answers", e.logs("client mode forced for this mission (sandbox-first: SA342)"))
    check(f"{where}: no errors", not errors(e))
    if errors(e): print("    ", errors(e)[:4])
    e.frames(5)
    check(f"{where}: still one sandbox-first line after more frames", len(e.logs("sandbox-first - crew runs in client/sandbox mode")) == 1)

print("== 2. Every variant takes the Gazelle profile")
for typ in ["SA342L", "SA342Mistral", "SA342Minigun"]:
    e = gazelle_env("sp", typ)
    e.frames(6)
    check(f"{typ}: Gazelle profile, sandbox-first", e.logs(f"player aircraft: {typ} (Gazelle)") and e.logs("Gazelle: sandbox-first")
          and e.ev("W().env and W().env.SA342_COPILOT_LOADED ~= nil"))

print("== 3. Next mission in another aircraft: the mission state again")
e = gazelle_env("sp", extra=["UH-1H"])
e.frames(6)
e.run("HANDLER.onSimulationStop()"); e.frames(1)
e.run('TYPE = "UH-1H"; MISSION.mission.coalition.blue.country[1].helicopter.group[1].units[1].type = "UH-1H"')
e.run("HANDLER.onMissionLoadEnd()")
e.frames(8)
check("UH-1H after the Gazelle: copilot loaded (v1.43: the Sandbox path, as in DCS; not sandbox-first)", e.crew_loads() >= 1)
check("UH-1H: no sandbox-first line for it", not [l for l in e.logs("sandbox-first - crew runs") if "UH-1H" in l])
check("no errors", not errors(e))

print("== 4. The wheel")
e = gazelle_env("sp")
e.frames(8)
def key(k, wait=0.6): e.run(f"WINDOW.hot['{k}']()"); e.frames(wait)
def buttons(): return [e.ev(f"WINDOW.MenuBox.Menu{i}.text").replace(" >", "") for i in range(1, 10) if e.ev(f"WINDOW.MenuBox.Menu{i}.visible")]
def title(): return e.ev("WINDOW.MenuBox.MenuTitle.text")
NAV = {"hl": 0, "stack": []}   # the core's highlight rules: into a submenu -> first item; a click keeps it;
                               # back -> the submenu we came from
def choose(label):
    items = buttons()
    if label not in items: return False
    k = items.index(label)
    for _ in range((k - NAV["hl"]) % len(items)): key("d", 0.1)
    t0 = title()
    key("w", 1.2)
    if title() != t0: NAV["stack"].append(k); NAV["hl"] = 0
    else: NAV["hl"] = k
    return True
def back(): key("s", 0.6); NAV["hl"] = NAV["stack"].pop() if NAV["stack"] else 0
e.press("Ctrl+Shift+n"); e.frames(0.5)
top = buttons()
# v1.32: "Control - Level Flt" is 19 characters - the wheel (15) shows "Control Lvl Flt" (CREW_TEXT.wheelName)
check(f"top level: {top}", top == ["Nav Updates", "DCT Marker", "DCT Waypoint", "Hover", "Control Lvl Flt", "Nearest", "Radio", "Status", "Settings"])
check("Hover submenu opens", choose("Hover") and title() == "Copilot > Hover")
hv = buttons()
check(f"Hover (v1.38: Hover Control first = top of the wheel, highlighted on opening): {hv}", hv[:5] == ["Hover Control", "Move Up", "Move Down", "Turn Left", "Turn Right"])
back()
check("back to the top", title() == "Copilot")
choose("Nearest"); dv = buttons()
# v1.36: Divert Beacon and Signal Flares are back (the mission bridge, SP / host; "not available" without it)
check(f"v1.36: Divert has Divert Beacon and Signal Flares: {dv}", "Divert Beacon" in dv and "Signal Flares" in dv)
if "Tune Radios" in dv:
    choose("Tune Radios"); tr = buttons()
    check(f"Nearest > Tune Radios: VHF AM to ATC, ADF to Beacon: {tr}",
          "VHF AM to ATC" in tr and "ADF to Beacon" in tr)
    back()
else:
    check("Nearest > Tune Radios exists", False)
back()
choose("Status"); st = buttons()
check(f"Status has no Damage: {st}", "Damage" not in st and st)
back()
check("menu: no 'Signal Flares' at the top (it is under Divert)", "Signal Flares" not in buttons())
choose("Radio"); rd = buttons()
check(f"v1.36: Radio has ADF to DF Mark: {rd}", "ADF to DF Mark" in rd)
back()

print("== 5. Hover hold from the wheel")
def msgs(): return " | ".join(e.ev("CL().messages.rows()").values())
check("v1.32: Control - Level Flt at 650 ft in forward flight: 'I have control - holding ... wings level'",
      choose("Control Lvl Flt") and (e.frames(1) or True) and [l for l in e.logs("HoverHold: said:") if "wings level" in l]
      and e.logs("Level Flt holding: altitude"))
check("v1.32: Hover > Hover Control hands Level Flt back (either item releases whichever hold is on)",
      choose("Hover") and e.logs("main menu Hover - copilot already has control, page only") and title() == "Copilot > Hover"
      and "you have control" not in msgs().lower()
      and choose("Hover Control") and "you have control" in msgs().lower() and (e.frames(0.5) or True)
      and e.ev("W().flags['11703']") == 0)
check("Hover Control at 650 ft in forward flight: declined with the reason (v1.35: 650 ft is under the 700 ft limit, so the speed)",
      choose("Hover Control") and "can't take control" in msgs() and "too high" not in msgs().split("can't take control")[-1][:80])
back()
r0 = msgs().count("can't take control")
check("v1.39: main menu Hover at 650 ft in forward flight: the refusal call, and the Hover page still opens",
      choose("Hover") and msgs().count("can't take control") == r0 + 1 and title() == "Copilot > Hover")
back()
e.run("HOVERNOW()"); e.frames(0.5)
check("v1.32: Control - Level Flt in a hover: declined, too slow", choose("Control Lvl Flt") and "too slow for me to hold it" in msgs())
n0 = e.ev("#AXSENT")
check("v1.39: main menu Hover in a stable hover takes control at once: 'I have control', Hover page open",
      choose("Hover") and (e.frames(1) or True) and "I have control" in msgs() and title() == "Copilot > Hover")
check("LoSetCommand on 2013 / 2014 / 2015 / 2087 (probe and hold)",
      {c for c in [e.ev(f"AXSENT[{i}].c") for i in range(n0 + 1, e.ev("#AXSENT") + 1)]} >= {2013, 2014, 2015, 2087})
check("the probe found the stick args", e.logs("probe pitch: LoSetCommand 2013 ok") and e.logs("probe coll: LoSetCommand 2087 ok"))
check("v1.32: fixed slopes, Toni's trim offset found (c pitch / roll -0.090) and logged, no mirror, collective sign -1 from the probe",
      e.logs("probe done in") and e.logs("pitch -0.090") and e.logs("roll -0.090") and not e.logs("mirror")
      and e.logs("probe coll: sign -1 from the probe"))
check("'I have control' played", [x for x in e.ev("CPLAYED").values() if x.name == "cp_i_have_control.ogg"]
      or [x for x in e.played() if x[1] == "cp_i_have_control.ogg"])
check("flag 11703 = 1 in the client world (sideslip calls quiet)", e.ev("W().flags['11703']") == 1)
# v1.34: each click moves the target at once; the call ("Moving up" + text) comes after crewHoverCallQuietS without a click
def played(n): return [x for x in e.ev("CPLAYED").values() if x.name == n] or [x for x in e.played() if x[1] == n]
check("Hover > Move Up: 'moving up to 30 ft' and 'Moving up' after the quiet period",
      choose("Move Up") and (e.frames(1.5) or True) and "moving up to 30 ft" in msgs() and played("cp_moving_up.ogg"))
choose("Move Up"); e.frames(1.5)
check("clicks add up: 'moving up to 40 ft'", "moving up to 40 ft" in msgs())
check("Hover > Turn Right: heading target + 10, 'Turning right'", choose("Turn Right") and (e.frames(3) or True)
      and "turning right to heading" in msgs() and played("cp_turning_right.ogg"))
check("the menu stays in Hover after a click", title() == "Copilot > Hover")
# the pilot's stick moving: ignored (the copilot keeps sending)
e.run("AXV[2013] = -0.6"); e.frames(0.5)
check("pilot stick moved: still engaged, the copilot's command back on 2013", "you have control" not in msgs().lower()
      and abs(e.ev("AXV[2013]") + 0.6) > 0.05)
check("Hover > Hover Control hands back: 'You have control'", choose("Hover Control") and "you have control" in msgs().lower())
check("flag 11703 = 0 again", (e.frames(0.5) or True) and e.ev("W().flags['11703']") == 0)
n1 = e.ev("#AXSENT"); e.frames(1)
check("nothing sent after the hand-back", e.ev("#AXSENT") == n1)
back()
def said(t): return sum(1 for l in e.logs("HoverHold: said:") if t.lower() in l.lower())
h0, y0 = said("I have control"), said("you have control")
check("v1.39: main menu Hover takes it again, the top-level Control - Level Flt gives the hover back",
      choose("Hover") and (e.frames(1) or True) and said("I have control") == h0 + 1
      and (back() or True) and choose("Control Lvl Flt") and said("you have control") == y0 + 1)
h0, y0 = said("I have control"), said("you have control")
check("v1.39: main menu Hover, then Hover Control at once: control taken and handed back (re-request item stays first)",
      choose("Hover") and (e.frames(1) or True) and said("I have control") == h0 + 1
      and choose("Hover Control") and said("you have control") == y0 + 1)
check("Move Up without control: 'use Hover Control first'", choose("Move Up") and "use Hover Control first" in msgs())
# safety exit: own data gone
choose("Hover Control"); e.frames(1)
back()
y0 = said("you have control")
e.run("FL.allow = false"); e.frames(2)
check("own-aircraft data gone: hands back with the reason", said("you have control") == y0 + 1)
e.run("FL.allow = true"); e.frames(3)
check("no errors", not errors(e))
if errors(e): print("    ", errors(e)[:4])

done()
