# Offline test for DCSCrew v1.02 mission-side items (Huey Copilot v0.04, Mosquito Navigator v3.25):
#   1. both scripts in one Lua state: no shared global except the *_LOADED version globals
#   2. own type only: in another aircraft no menu, idle, no menu text, window commands ignored;
#      the RESCAN flag (8715 / 7715, bumped by the hook on a slot change) rebuilds or removes the menu
#   3. failure events are ignored (v1.05): Status > Damage shows health only,
#      nothing is logged for them
#   4. S_EVENT_HIT on the player: "We're hit" + sound id 29 (we_hit.ogg), at most once per 10 s,
#      no "Taking fire" for the hit, off with Settings > Threat Calls
#   5. window / wheel names of data-built labels (CREW_TEXT.wheelName): one wheel line, commands
#      <= 15 characters, submenus <= 13; the F10 menu keeps the full label
# Stand-ins only, not DCS: test/huey/harness.lua and test/mosquito/harness.lua (no hook).
# The harness world.event has no HIT / failure ids; this test adds S_EVENT_HIT=2,
# S_EVENT_HUMAN_FAILURE=16, S_EVENT_DETAILED_FAILURE=17 (the values are made up here).
import os, lupa.lua51 as L
HERE = os.path.dirname(os.path.abspath(__file__))
TOP = HERE + "/../.."
ok_all = True
def check(name, cond):
    global ok_all
    print(("PASS " if cond else "FAIL ") + name)
    if not cond: ok_all = False

AC = {
    "huey": dict(harness=TOP + "/test/huey/harness.lua", script=TOP + "/mission/Huey_CopilotAI.lua",
                 root="Copilot", loaded="HUEY_COPILOT_LOADED", ver="0.14", own="UH-1H", match="UH-1H",
                 rescan="8715", present="8725", sound="8720", cmd="8721", seq="8730", unit="Huey-1"),
    "mosq": dict(harness=TOP + "/test/mosquito/harness.lua", script=TOP + "/mission/Mosquito_NavigatorAI.lua",
                 root="Navigator", loaded="MOSQUITO_NAVIGATOR_LOADED", ver="3.30", own="MosquitoFBMkVI", match="MOSQUITO",
                 rescan="7715", present="7725", sound="7720", cmd="7721", seq="7730", unit="Mossie-1"),
    # v1.08: Mi-8MTV2 copilot (the UH-1H script + 1000 on the flags)
    "mi8": dict(harness=TOP + "/test/mi8/harness.lua", script=TOP + "/mission/Mi8_CopilotAI.lua",
                root="Copilot", loaded="MI8_COPILOT_LOADED", ver="0.08", own="Mi-8MT", match="MI-8MT",
                rescan="9715", present="9725", sound="9720", cmd="9721", seq="9730", unit="Huey-1"),
    # v1.10: OH-6A copilot (the UH-1H script + 2000 on the flags)
    "oh6": dict(harness=TOP + "/test/oh6/harness.lua", script=TOP + "/mission/OH6_CopilotAI.lua",
                root="Copilot", loaded="OH6_COPILOT_LOADED", ver="0.10", own="OH-6A", match="OH-6A",
                rescan="10715", present="10725", sound="10720", cmd="10721", seq="10730", unit="Huey-1"),
}
EXTRA_EVENTS = "world.event.S_EVENT_HIT = 2; world.event.S_EVENT_SHOT = 1; world.event.S_EVENT_HUMAN_FAILURE = 16; world.event.S_EVENT_DETAILED_FAILURE = 17"
# map coordinates for the strip map (as divert_map_test.py); PLAYER marked as a DCS object (id_)
COORD = "coord = {LOtoLL = function(p) return 42 + p.x / 111000, 42 + p.z / 82600, 0 end}; PLAYER.id_ = 1"
# every setUserFlag call kept in order (flag, value, time)
FLAGLOG = """
FLAGLOG = {}
local set = trigger.action.setUserFlag
trigger.action.setUserFlag = function(f, v) FLAGLOG[#FLAGLOG + 1] = {f = tostring(f), v = v, t = timer.getTime()}; set(f, v) end
"""
def src(p): return open(p, encoding="utf-8").read()

def new(a, ptype=None, present=False):
    m = L.LuaRuntime()
    m.execute(src(a["harness"]))
    m.execute(EXTRA_EVENTS)
    m.execute(COORD)
    m.execute(FLAGLOG)
    if ptype: m.execute(f"PLAYER_TYPE = {ptype!r}")
    if present: m.execute(f"trigger.action.setUserFlag('{a['present']}', 1)")
    return m

def roots(m, a): return [c for c in m.eval("children(nil)").values() if c.name == a["root"]]
def logs(m): return list(m.eval("LOG").values())
def msgs(m): return list(m.eval("MSG").values())
def writes(m, flag, since=0.0):
    return [(e.v, e.t) for e in m.eval("FLAGLOG").values() if e.f == flag and e.t >= since]
def now(m): return m.eval("timer.getTime()")
def run(m, dt): m.execute(f"runUntil(timer.getTime() + {dt})")
def item(m, a, *path):
    p = None
    for n in (a["root"],) + path:
        it = m.eval(f"find({'nil' if p is None else p}, {n!r})")
        if not it: return None
        p = it.id
    return it

print("== 1. Both scripts in one Lua state: no shared globals")
def globals_of(a):
    m = L.LuaRuntime(); m.execute(src(a["harness"])); m.execute(EXTRA_EVENTS); m.execute(COORD)
    m.execute("BEFORE = {}; for k in pairs(_G) do BEFORE[k] = true end")
    m.execute(src(a["script"]))
    m.execute("runUntil(5)")
    return set(m.eval("(function() local r = {} for k in pairs(_G) do if not BEFORE[k] then r[#r + 1] = k end end return r end)()").values())
gh, gm = globals_of(AC["huey"]), globals_of(AC["mosq"])
print("    Copilot globals:", sorted(gh)); print("    Navigator globals:", sorted(gm))
# v1.24: DCSCREW_WPT is one table on purpose (the waypoint box; each script adds its own entry)
SHARED_OK = {"DCSCREW_WPT"}
shared = sorted((gh & gm) - {"HUEY_COPILOT_LOADED", "MOSQUITO_NAVIGATOR_LOADED"} - SHARED_OK)
check("no global defined by both scripts (except *_LOADED): %s" % (shared or "none"), not shared)
check("each script sets its own version global", "HUEY_COPILOT_LOADED" in gh and "MOSQUITO_NAVIGATOR_LOADED" in gm)
m = new(AC["huey"])
m.execute(src(AC["huey"]["script"])); m.execute(src(AC["mosq"]["script"])); run(m, 5)
check("both loaded into one state: both version globals, no script errors",
      m.eval("HUEY_COPILOT_LOADED") == "0.14" and m.eval("MOSQUITO_NAVIGATOR_LOADED") == "3.30"
      and not any(l.startswith("SCHEDERR") or l.startswith("ERR") for l in logs(m)))
check("  in a UH-1H: Copilot menu only", len(roots(m, AC["huey"])) == 1 and len(roots(m, AC["mosq"])) == 0)
# v1.08: the Mi-8 script next to the other two
gi = globals_of(AC["mi8"]); print("    Mi-8 Copilot globals:", sorted(gi))
shared = sorted(((gi & gh) | (gi & gm)) - {"HUEY_COPILOT_LOADED", "MOSQUITO_NAVIGATOR_LOADED", "MI8_COPILOT_LOADED"} - SHARED_OK)
check("v1.08: no global shared by the Mi-8 script and the other two (except *_LOADED): %s" % (shared or "none"), not shared)
check("v1.08: the Mi-8 script sets MI8_COPILOT_LOADED", "MI8_COPILOT_LOADED" in gi)
m = new(AC["mi8"])
for k in ("huey", "mosq", "mi8"): m.execute(src(AC[k]["script"]))
run(m, 5)
check("v1.08: all three loaded into one state: three version globals, no script errors",
      m.eval("HUEY_COPILOT_LOADED") == "0.14" and m.eval("MOSQUITO_NAVIGATOR_LOADED") == "3.30" and m.eval("MI8_COPILOT_LOADED") == "0.08"
      and not any(l.startswith("SCHEDERR") or l.startswith("ERR") for l in logs(m)))
# v1.10: the OH-6 script next to the other three
go = globals_of(AC["oh6"]); print("    OH-6 Copilot globals:", sorted(go))
LOADED = {"HUEY_COPILOT_LOADED", "MOSQUITO_NAVIGATOR_LOADED", "MI8_COPILOT_LOADED", "OH6_COPILOT_LOADED"}
shared = sorted(((go & gh) | (go & gm) | (go & gi)) - LOADED - SHARED_OK)
check("OH-6: no global shared by the OH-6 script and the other three (except *_LOADED): %s" % (shared or "none"), not shared)
check("OH-6: the OH-6 script sets OH6_COPILOT_LOADED", "OH6_COPILOT_LOADED" in go)
m = new(AC["oh6"])
for k in ("huey", "mosq", "mi8", "oh6"): m.execute(src(AC[k]["script"]))
run(m, 5)
check("OH-6: all four loaded into one state: four version globals, no script errors",
      m.eval("HUEY_COPILOT_LOADED") == "0.14" and m.eval("MOSQUITO_NAVIGATOR_LOADED") == "3.30" and m.eval("MI8_COPILOT_LOADED") == "0.08"
      and m.eval("OH6_COPILOT_LOADED") == "0.10"
      and not any(l.startswith("SCHEDERR") or l.startswith("ERR") for l in logs(m)))
check("v1.24: all four: one DCSCREW_WPT table with each script's entry",
      sorted(m.eval("(function() local r = {} for k in pairs(DCSCREW_WPT) do r[#r + 1] = k end return r end)()").values())
      == ["Mi-8MT", "Mosquito", "OH-6A", "UH-1H"])

for key in ("huey", "mosq", "mi8", "oh6"):
    a = AC[key]; R = a["root"]
    print(f"\n== 2. {R}: own type only, RESCAN flag {a['rescan']}")
    m = new(a, ptype="P-51D", present=True)
    m.execute(src(a["script"])); run(m, 5)
    check(f"{R} v{a['ver']} loaded", m.eval(a["loaded"]) == a["ver"])
    check("in a P-51D: no menu", len(roots(m, a)) == 0)
    check("  log: idle, says the type once", sum(1 for l in logs(m) if f"player in a P-51D, not a {a['match']} - menu removed, idle" in l) == 1)
    check("  Status > Damage not reachable, no player unit", item(m, a, "Status") is None)
    run(m, 6)
    check("  no menu text once idle (flag %s not written after the first scan at 2 s)" % a["seq"], writes(m, a["seq"], 2.0) == [])
    m.execute(f"trigger.action.setUserFlag('{a['cmd']}', 1)"); run(m, 1)
    check("  window command ignored while idle (flag cleared, nothing run)",
          m.eval(f"trigger.misc.getUserFlag('{a['cmd']}')") == 0 and not any("window command" in l for l in logs(m)))
    m.execute("PLAYER_TYPE = nil"); run(m, 3)
    check("back in the own type, no RESCAN yet: still no menu", len(roots(m, a)) == 0)
    m.execute(f"trigger.action.setUserFlag('{a['rescan']}', 1)"); run(m, 3)
    check(f"RESCAN flag bumped: menu built for {a['own']}", len(roots(m, a)) == 1)
    check("  log: re-scan", any(f"re-scan for the player (flag {a['rescan']} = 1)" in l for l in logs(m)))
    t1 = now(m); run(m, 3)
    check("  menu text sent again", len(writes(m, a["seq"], t1 - 3)) > 0)
    m.execute(f"trigger.action.setUserFlag('{a['rescan']}', 2)"); run(m, 3)
    check("RESCAN in the same type: still one menu", len(roots(m, a)) == 1)
    m.execute(f"PLAYER_TYPE = 'F-16C_50'; trigger.action.setUserFlag('{a['rescan']}', 3)"); run(m, 3)
    check("RESCAN in an F-16: menu removed, idle", len(roots(m, a)) == 0
          and any("player in a F-16C_50, not a" in l for l in logs(m)))
    t2 = now(m); run(m, 5)
    check("  no menu text after that", writes(m, a["seq"], t2) == [])
    m.execute(f"PLAYER_TYPE = nil; mist.DBs.humansByName = {{}}; trigger.action.setUserFlag('{a['rescan']}', 4)"); run(m, 4)
    check("RESCAN with no human unit yet: no menu (retrying)", len(roots(m, a)) == 0)
    m.execute(f"mist.DBs.humansByName = {{[{a['unit']!r}] = {{}}}}"); run(m, 3)
    check("  unit shows up within 10 s: menu built", len(roots(m, a)) == 1)
    m.execute("world.getPlayer = function() return PLAYER end; mist.DBs.humansByName = {}; MSG = {}")
    m.execute(f"trigger.action.setUserFlag('{a['rescan']}', 5)"); run(m, 3)
    check("world.getPlayer() is enough (MIST list empty)", len(roots(m, a)) == 1
          and any(f"Player unit = {a['unit']}" in x for x in msgs(m)))
    check("no script errors", not any(l.startswith("SCHEDERR") or l.startswith("ERR") for l in logs(m)))

    print(f"== 3. {R}: no Status > Damage (gone, Middle Way 16 Dec 2026); failure events ignored (v1.05)")
    m = new(a, present=True); m.execute(src(a["script"])); run(m, 5)
    check("Status has no Damage item (Ammo still there)", item(m, a, "Status", "Damage") is None
          and item(m, a, "Status", "Ammo") is not None)
    m.execute("MSG = {}")
    m.execute("fire({id = 16, initiator = PLAYER, text = 'Hydraulic pump failure'})"); run(m, 30)
    m.execute("fire({id = 17, target = PLAYER, detail = 'Engine oil leak'})"); run(m, 30)
    m.execute("fire({id = 16})")
    check("failure events: no text", not any("Hydraulic" in x or "oil leak" in x or "human failure" in x for x in msgs(m)))
    check("no failure events logged", not any("failure event" in l for l in logs(m)))
    m.execute("MSG = {}"); m.execute("fire({id = 2, target = PLAYER})"); run(m, 2)
    check("S_EVENT_HIT still gives 'We're hit'", f"{R}: We're hit" in msgs(m))
    check("no script errors", not any(l.startswith("SCHEDERR") or l.startswith("ERR") for l in logs(m)))

    print(f"== 4. {R}: S_EVENT_HIT on the player -> \"We're hit\", sound id 29, once per 10 s")
    m = new(a, present=True); m.execute(src(a["script"])); run(m, 5)
    m.execute("MSG = {}"); t0 = now(m)
    m.execute("fire({id = 2, target = PLAYER})"); run(m, 2)
    check(f"text '{R}: We're hit'", f"{R}: We're hit" in msgs(m))
    check("  no 'Taking fire' for the hit", not any("Taking fire" in x for x in msgs(m)))
    check(f"  sound id 29 on flag {a['sound']}", (29 in [v for v, _ in writes(m, a["sound"], t0)]))
    m.execute(f"trigger.action.setUserFlag('{a['sound']}', 0)"); m.execute("MSG = {}"); t1 = now(m)
    m.execute("fire({id = 2, target = PLAYER})"); run(m, 3); m.execute("fire({id = 2, target = PLAYER})"); run(m, 2)
    check("two more hits within 10 s: no call", not any("We're hit" in x or "Taking fire" in x for x in msgs(m))
          and 29 not in [v for v, _ in writes(m, a["sound"], t1)])
    run(m, 6); m.execute("MSG = {}")
    m.execute("fire({id = 2, target = PLAYER})"); run(m, 2)
    check("after 10 s: called again", f"{R}: We're hit" in msgs(m))
    m.execute("OTHER = {getName = function() return 'Someone-2' end}"); run(m, 12)
    m.execute("MSG = {}; fire({id = 2, target = OTHER})"); run(m, 1)
    check("hit on another unit: no call", not any("We're hit" in x for x in msgs(m)))
    item(m, a, "Settings", "Threat Calls").cmd(); m.execute("MSG = {}")
    m.execute("fire({id = 2, target = PLAYER})"); run(m, 1)
    check("Threat Calls off: no call", not any("We're hit" in x for x in msgs(m)))
    m2 = new(a); m2.execute(src(a["script"])); m2.execute("SND = {}; trigger.action.outSound = function(f) SND[#SND + 1] = f end"); run(m2, 5)
    m2.execute("fire({id = 2, target = PLAYER})"); run(m2, 1)
    check("without the mod: we_hit.ogg from the .miz", any(s.endswith("/we_hit.ogg") for s in m2.eval("SND").values()))
    check("no script errors", not any(l.startswith("SCHEDERR") or l.startswith("ERR") for l in logs(m) + logs(m2)))

print("\n== 5. Window / wheel names (CREW_TEXT.wheelName), F10 keeps the full label")
CASES = [("Kutaisi (10.8 NM)", False, "Kutaisi 11"), ("Senaki-Kolkhi (21.6 NM)", False, "Senaki-Kol.. 22"),
         ("Saint-Pierre-du-Mont (32.4 NM)", False, "Saint-Pier.. 32"), ("Kutaisi (360M 10.8 NM)", False, "Kutaisi 11"),
         ("Senaki-Kolkhi (360M 21.6 NM)", False, "Senaki-Kol.. 22"), ("Kutaisi (360T 20.0 km)", False, "Kutaisi 20"),
         ("CV Essex [ship] (090M 5.0 NM, 127.5 MHz AM)", False, "CV Essex 5"), ("FARP Paris [pad] (180M 2.0 NM, 38.6 MHz FM)", False, "FARP Paris 2"),
         ("Target (index 2)", False, "WP2 Target"), ("WP12 (index 12)", False, "WP12 (index 12)"), ("WP123 (index 123)", False, "WP123"), ("Initial Point Alpha (index 3)", False, "WP3 Initial P.."),
         ("Bridge near the long riv", False, "Bridge near t.."), ("RWY 09 6600ft (wind)", False, "RWY 09 6600 wnd"), ("RWY 09 5000ft", False, "RWY 09 5000ft"), ("RWY 09 5000ft long name", False, "RWY 09 5000"),
         ("DCT Waypoint", True, "DCT Waypoint"), ("Some long submenu name", True, "Some long s.."), ("Appr 360 (wind)", False, "Appr 360 (wind)")]
for key in ("huey", "mosq", "mi8", "oh6"):
    a = AC[key]; s_ = src(a["script"])
    i, j = s_.index("function CREW_TEXT.wheelName"), s_.index("local function crewMenuText()")
    w = L.LuaRuntime(); w.execute("CREW_TEXT = {}"); w.execute(s_[i:j])
    bad = []
    for name, sub, want in CASES:
        got = w.eval(f"CREW_TEXT.wheelName({name!r}, {'true' if sub else 'false'})")
        if got != want or len(got.encode()) > (13 if sub else 15): bad.append((name, got, want))
    check(f"{a['root']}: {len(CASES)} names shortened as expected %s" % (bad or ""), not bad)
    got = w.eval("CREW_TEXT.wheelName(%r, false)" % "M\u00fcndung der Stra\u00dfe X")   # 2-byte UTF-8 characters
    check(f"{a['root']}: UTF-8 not split when cut ({got!r})", got == "M\u00fcndung der .." and len(got.encode()) <= 15)
    check(f"{a['root']}: the menu export uses it, full labels kept in the menu tree",
          "CREW_TEXT.wheelName((it.name:gsub(" in s_ and 'string.format("%s (index %d)", wpName, i)' in s_)

print("\nALL PASS" if ok_all else "\nSOME FAILED")
