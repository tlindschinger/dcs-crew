# Offline test for the Navigator v3.27 (DCSCrew 1.16): Start Bomb Run keeps the point you're steering
# to when it is a target, and target names for markers and waypoints (one shared matcher).
# Toni's case: waypoint "target" in the mission, F10 mark "TARGET" added in flight and steered
# to; Bomb Run switched to the waypoint. Stand-ins only, not DCS: test/harness.lua, mark events
# fired by hand, activeMarker read through the Bomb Run function's upvalues.
# v3.28 (DCSCrew 1.19): marks also count with the word inside ("Bridge target"), exact > prefix > word
# inside then the newest, and the script's own AUTO TARGET mark (id 900501+) is never a TGT marker.
import math
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

# player at 0,0 heading north (harness). Waypoint "target" due north, the TARGET mark north-east.
WP = (40000, 0)
MK = (30000, 30000)

def new(names=("Start", "target", "Home")):
    lua = L.LuaRuntime()
    lua.execute(open('harness.lua').read())
    lua.execute("MARKS = {}; trigger.action.markToAll = function(id, t, pos) MARKS[#MARKS+1] = {id=id, t=t, x=pos.x, z=pos.z} end")
    lua.execute("trigger.action.removeMark = function(id) for i = #MARKS, 1, -1 do if MARKS[i].id == id then table.remove(MARKS, i) end end end")
    pts = ",".join("{x=%d,y=%d,alt=3000,name=%s}" % ((WP if i == 1 else (i * 90000, 0)) + (repr(n),)) for i, n in enumerate(names))
    lua.execute("mist.getGroupRoute=function() return {%s} end" % pts)
    lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
    lua.execute("runUntil(3); MSG = {}")
    lua.execute("""
    function UPV(f, name, depth, seen)
      seen = seen or {}; if seen[f] then return nil end; seen[f] = true
      local i = 1
      while true do
        local k, v = debug.getupvalue(f, i); if not k then return nil end
        if k == name then return v, true end
        if type(v) == "function" and depth > 0 then local r, ok = UPV(v, name, depth - 1, seen); if ok then return r, true end end
        i = i + 1
      end
    end""")
    return lua

def nav(lua): return lua.eval("find(nil, 'Navigator')").id
def sub(lua, name): return lua.eval(f"find({nav(lua)}, '{name}')").id
def items(lua, name): return {c.name: c for c in lua.eval(f"children({sub(lua, name)})").values()}
def mark(lua, idx, text, x=MK[0], z=MK[1], ev=25):
    lua.execute(f"fire({{id={ev}, idx={idx}, text={text!r}, pos={{x={x}, y=0, z={z}}}, coalition=2, groupID=-1, initiator=nil}})")
def bombrun(lua):
    lua.execute("MSG = {}"); lua.eval(f"find({nav(lua)}, 'Bomb Run')").cmd()
    return list(lua.eval("MSG").values())
def active(lua):
    return lua.eval(f"(function() local v = UPV(find({nav(lua)}, 'Bomb Run').cmd, 'activeMarker', 3) return v end)()")
def at(m, xz): return m is not None and abs(m.pos.x - xz[0]) < 1 and abs(m.pos.z - xz[1]) < 1
def auto_marks(lua): return [m for m in lua.eval("MARKS").values() if m.t == "AUTO TARGET"]
def nav_brg(lua):
    # bearing of the last "NAV TO" display (magnetic, so a few degrees off true)
    for x in reversed(list(lua.eval("MSG").values())):
        if "NAV TO" in x and "BRG" in x:
            return int(x.split("BRG ")[1][:3])
def brg_true(xz): return math.degrees(math.atan2(xz[1], xz[0])) % 360
def near(a, b, tol=15): return a is not None and min(abs(a - b), 360 - abs(a - b)) <= tol

print("== 1. Steering to the TARGET marker, a 'target' waypoint in the route (Toni's case)")
lua = new()
mark(lua, 50, "TARGET")
check("'TARGET' mark listed as TGT and steered to", "TGT" in items(lua, "DCT Marker") and at(active(lua), MK))
before = active(lua)
msgs = bombrun(lua)
check("Bomb Run keeps the marker: \"Bombing on the marker 'TARGET' you're steering to\"",
      any("Bombing on the marker 'TARGET' you're steering to" in m for m in msgs))
check("  same activeMarker, exact position", at(active(lua), MK) and lua.eval("function(a, b) return a == b end")(active(lua), before))
check("  no AUTO TARGET mark, no 'mission waypoint' message", auto_marks(lua) == [] and not any("mission waypoint" in m for m in msgs))
check("  release point computed", any("Release Point Calculated" in m for m in msgs))
lua.execute("MSG = {}; runUntil(timer.getTime() + 25)")
check("  25 s later: still on the marker (nav display bearing north-east, bomb run on)",
      at(active(lua), MK) and near(nav_brg(lua), brg_true(MK)) and lua.eval("FLAGS['7717']") == 1)

print("== 2. Steering to the target waypoint, a TGT marker present")
lua = new()
mark(lua, 51, "TGT")
wps = items(lua, "DCT Waypoint")
wpitem = [c for n, c in wps.items() if n.startswith("target")][0]
lua.execute("MSG = {}"); wpitem.cmd()
check("waypoint 'target' selected", at(active(lua), WP) and active(lua).tag == "WP2")
msgs = bombrun(lua)
check("Bomb Run keeps the waypoint: \"Bombing on the waypoint 'target' you're steering to\"",
      any("Bombing on the waypoint 'target' you're steering to" in m for m in msgs))
check("  activeMarker still WP2 (strip map keeps the waypoint active), AUTO TARGET on it",
      active(lua).tag == "WP2" and at(active(lua), WP) and len(auto_marks(lua)) == 1 and abs(auto_marks(lua)[0].x - WP[0]) < 1)
lua.execute("MSG = {}; runUntil(timer.getTime() + 25)")
check("  25 s later: still on the waypoint (bearing north)", active(lua).tag == "WP2" and near(nav_brg(lua), 0))
mark(lua, 51, "", ev=27)
check("  the last marker removed: the waypoint stays active", active(lua) is not None and active(lua).tag == "WP2")

print("== 3. Steering to something else: old order (TGT marker, then the target waypoint)")
lua = new()
mark(lua, 60, "Bridge")                          # an own plain mark, steered to
mark(lua, 61, "Target 1", x=20000, z=-20000)
mark(lua, 62, "Target 2", x=-30000, z=30000)     # newer TGT marker, same rank (v3.28: an exact "TGT" would win)
items(lua, "DCT Marker")["Bridge"].cmd()
check("steering to 'Bridge'", active(lua).txt == "Bridge")
msgs = bombrun(lua)
check("Bomb Run takes the newest TGT marker ('Target 2')", at(active(lua), (-30000, 30000))
      and any("Bombing on the TGT marker 'Target 2'" in m for m in msgs))
lua = new()
lua.eval(f"find({nav(lua)}, 'DCT Waypoint')")
items(lua, "DCT Waypoint")[[n for n in items(lua, "DCT Waypoint") if n.startswith("Home")][0]].cmd()
msgs = bombrun(lua)
check("steering to waypoint 'Home', no markers: the target waypoint, AUTO TARGET as before",
      at(active(lua), WP) and active(lua).tag == "TGT_WP" and any("Using mission waypoint 'target'" in m for m in msgs)
      and len(auto_marks(lua)) == 1)

print("== 4. 'Target 1' marker text")
lua = new(("Start", "Bridge", "Home"))
mark(lua, 70, "Target 1")
check("'Target 1' listed as TGT", "TGT" in items(lua, "DCT Marker"))
msgs = bombrun(lua)
check("Bomb Run on it (steered to), no target waypoint needed",
      at(active(lua), MK) and any("Bombing on the marker 'Target 1' you're steering to" in m for m in msgs))

print("== 5. Target names (one matcher): markers and waypoints")
YES = ["TGT", "TGT1", "tgt 2", "Target1", "TARGET 1", "Target-Bridge", "target", "Tgt.", "TARGET "]
NO = ["Targeting", "TGTX", "Targets", "Untargeted", "Bridge", "AUTO TARGET"]
lua = new(("Start", "Bridge", "Home"))
rank = lua.eval("(function() local CT = UPV(find(%d, 'Bomb Run').cmd, 'CREW_TEXT', 3) return CT.TGT.rank end)()" % nav(lua))
for t in YES: check(f"'{t}' is a target name", rank(t) in (1, 2))
for t in NO: check(f"'{t}' is not (prefix running into letters, or not at the start)", rank(t) is None)
check("'WP3 Target': rank 3 (word inside) only with wordInside", rank("WP3 Target") is None and rank("WP3 Target", True) == 3)
for t in NO[:4]: check(f"'{t}' is not a target with wordInside either", rank(t, True) is None)
for i, t in enumerate(YES):
    lua = new(("Start", "Bridge", "Home"))
    mark(lua, 80 + i, t)
    msgs = bombrun(lua)
    check(f"marker '{t}': TGT, Bomb Run on it", "TGT" in items(lua, "DCT Marker") and at(active(lua), MK)
          and any(f"Bombing on the marker '{t}'" in m for m in msgs))
for t in NO[:4]:
    lua = new(("Start", "Bridge", "Home"))
    mark(lua, 90, t)
    msgs = bombrun(lua)
    check(f"marker '{t}': not TGT, no bomb run on it", "TGT" not in items(lua, "DCT Marker")
          and not any("Bombing on" in m for m in msgs))
for t in YES + ["WP3 Target"]:
    lua = new(("Start", t, "Home"))
    msgs = bombrun(lua)
    check(f"waypoint '{t}': the target waypoint", active(lua) is not None and at(active(lua), WP)
          and any("as bombing target" in m for m in msgs))
    items(lua, "DCT Waypoint")[[n for n in items(lua, "DCT Waypoint") if n.startswith("Home")][0]].cmd()
for t in NO[:4]:
    lua = new(("Start", t, "Home"))
    msgs = bombrun(lua)
    check(f"waypoint '{t}': no target", not any("as bombing target" in m for m in msgs))
lua = new(("Start", "WP3 Target", "Home"))
items(lua, "DCT Waypoint")[[n for n in items(lua, "DCT Waypoint") if n.startswith("WP3 Target")][0]].cmd()
msgs = bombrun(lua)
check("steering to waypoint 'WP3 Target': kept as the current target",
      active(lua).tag == "WP2" and any("Bombing on the waypoint 'WP3 Target'" in m for m in msgs))
mark(lua, 99, "WP3 Target")
check("mark 'WP3 Target' (v3.28: word inside): a TGT marker; steering stays on the waypoint",
      "TGT" in items(lua, "DCT Marker") and active(lua).tag == "WP2")
LOGS_LUA = lua

print("== 6. v3.28: word inside for marks")
for i, t in enumerate(["Bridge target", "WP3 TGT", "Bridge (tgt)", "the TARGET area"]):
    lua = new(("Start", "target", "Home"))
    mark(lua, 100 + i, t)
    m = list(lua.eval("MSG").values())
    msgs = bombrun(lua)
    check(f"mark '{t}': TGT marker set, steered to, Bomb Run on it (not the 'target' waypoint)",
          "TGT" in items(lua, "DCT Marker") and any("TGT marker set" in x for x in m)
          and at(active(lua), MK) and any(f"Bombing on the marker '{t}' you're steering to" in x for x in msgs)
          and auto_marks(lua) == [])
lua = new(("Start", "Bridge", "Home"))
mark(lua, 110, "Bridge")
mark(lua, 111, "Bridge target", x=-20000, z=-20000)
items(lua, "DCT Marker")["Bridge"].cmd()
msgs = bombrun(lua)
check("steering to 'Bridge', a 'Bridge target' mark: getTGTMarker finds it",
      at(active(lua), (-20000, -20000)) and any("Bombing on the TGT marker 'Bridge target'" in x for x in msgs))

print("== 7. v3.28: the script's own AUTO TARGET mark is never a TGT marker")
lua = new(("Start", "target", "Home"))
items(lua, "DCT Waypoint")[[n for n in items(lua, "DCT Waypoint") if n.startswith("Home")][0]].cmd()
msgs = bombrun(lua)
am = auto_marks(lua)
check("bomb run on the 'target' waypoint, AUTO TARGET placed (id 900501-901000)",
      active(lua).tag == "TGT_WP" and len(am) == 1 and 900501 <= am[0].id <= 901000)
aid = am[0].id
for ev, what in ((25, "added"), (26, "changed")):   # DCS fires the mark events for the script's own mark
    lua.execute("MSG = {}")
    mark(lua, aid, "AUTO TARGET", x=WP[0], z=WP[1], ev=ev)
    check(f"AUTO TARGET mark {what} event: not listed, no 'marker set', still on the waypoint",
          items(lua, "DCT Marker") == {} or "TGT" not in items(lua, "DCT Marker"))
    check(f"  ({what}) no message, activeMarker still TGT_WP",
          not any("marker set" in x for x in lua.eval("MSG").values()) and active(lua).tag == "TGT_WP")
check("  logged as not listed", any(f"mark {aid} \"AUTO TARGET\"" in l and "not listed" in l for l in lua.eval("LOG").values()))
bombrun(lua)                                       # stop
msgs = bombrun(lua)                                # start again
# v1.45: the stop deselects the target and removes its AUTO TARGET mark, so the restart finds the waypoint again
check("Bomb Run again: the 'target' waypoint, not the AUTO TARGET mark",
      active(lua).tag == "TGT_WP" and any("waypoint 'target'" in x for x in msgs)
      and not any("Bombing on the marker" in x or "TGT marker 'AUTO" in x for x in msgs))
check("  one AUTO TARGET mark (v1.45: the stop removed the old one)", len(auto_marks(lua)) == 1)
mark(lua, 900777, "Target", ev=25)
check("a mark with a script id (900777) reading 'Target': not a TGT marker", "TGT" not in items(lua, "DCT Marker"))
mark(lua, 900003, "Nearest", ev=25)
check("the script's Nearest mark (900003) is still listed as NEAREST", "NEAREST" in items(lua, "DCT Marker"))
mark(lua, 121, "AUTO TARGET", ev=25)
check("an 'AUTO TARGET' text with an ordinary id: not a TGT marker either", "TGT" not in items(lua, "DCT Marker"))
mark(lua, 120, "Target 7")
check("a user 'Target 7' mark beside them is TGT", "TGT" in items(lua, "DCT Marker"))

print("== 8. v3.28: rank among TGT marks - exact, then prefix, then word inside; newest within a rank")
lua = new(("Start", "Bridge", "Home"))
mark(lua, 130, "Bridge")                                   # own plain mark to steer to
mark(lua, 131, "TGT", x=11000, z=0)                        # oldest, exact
mark(lua, 132, "Target 2", x=12000, z=0)                   # prefix
mark(lua, 133, "Bridge target", x=13000, z=0)              # newest, word inside
def pick():
    # steer to 'Bridge' (not a target), start Bomb Run (the caller stops it again with bombrun)
    items(lua, "DCT Marker")["Bridge"].cmd()
    msgs = bombrun(lua)
    a = active(lua)
    return (a.txt if a and any("Bombing on the TGT marker" in x for x in msgs) else None), msgs
txt, msgs = pick()
check("exact 'TGT' beats the newer 'Target 2' and 'Bridge target'", txt == "TGT")
bombrun(lua); mark(lua, 131, "", ev=27)
txt, msgs = pick()
check("then prefix 'Target 2' beats the newer word-inside 'Bridge target'", txt == "Target 2")
bombrun(lua); mark(lua, 134, "Target 3", x=14000, z=0)
txt, msgs = pick()
check("within prefix rank the newest: 'Target 3' over 'Target 2'", txt == "Target 3")
bombrun(lua); mark(lua, 132, "", ev=27); mark(lua, 134, "", ev=27)
txt, msgs = pick()
check("only word inside left: 'Bridge target'", txt == "Bridge target")
bombrun(lua); mark(lua, 135, "WP3 TGT", x=15000, z=0)
txt, msgs = pick()
check("within word-inside rank the newest: 'WP3 TGT' over 'Bridge target'", txt == "WP3 TGT")
bombrun(lua); mark(lua, 133, "Target", ev=26)                # renamed: now exact
txt, msgs = pick()
check("'Bridge target' renamed to 'Target': now exact, wins", txt == "Target")
lua = new(("Start", "Bridge", "Home"))
mark(lua, 140, "Bridge target")                            # first mark: steered to
mark(lua, 141, "TGT", x=11000, z=0)
msgs = bombrun(lua)
check("steering to a word-inside mark keeps it over a better-ranked 'TGT'",
      at(active(lua), MK) and any("Bombing on the marker 'Bridge target' you're steering to" in x for x in msgs))

print("== v1.45 (Toni, 20 Dec): Stop Bomb Run closes the bomb doors and deselects the target")
lua = new()
mark(lua, 150, "TARGET")
msgs = bombrun(lua)
check("bomb run on the TARGET mark, flag 7701 = 1 (panel)", at(active(lua), MK) and lua.eval("trigger.misc.getUserFlag('7701')") == 1)
lua.execute("runUntil(4)")
msgs = bombrun(lua)                                        # second press = Stop Bomb Run
txt = " ".join(msgs)
check("Stop: flag 7701 = 2 (MosquitoAuto closes the bomb doors)", lua.eval("trigger.misc.getUserFlag('7701')") == 2)
check("Stop: the target is no longer the nav source", active(lua) is None)
check("Stop: says so (%r)" % txt[:120], "BOMB RUN STOPPED - closing the bomb doors" in txt and "target deselected - BRG/RNG STOPPED" in txt)
lua.execute("MSG = {}; runUntil(12)")
check("no 'No active marker selected' spam afterwards (BRG/RNG off)", not any("No active marker" in x for x in lua.eval("MSG").values()))
lua = new()
mark(lua, 151, "TARGET")
bombrun(lua); lua.execute("runUntil(4)")
lua.execute(f"(function() local f = UPV(find({nav(lua)}, 'Bomb Run').cmd, 'activeMarker', 3) end)()")
# steering elsewhere before the stop: a waypoint picked during the run stays
wp = lua.eval(f"children(find({nav(lua)}, 'DCT Waypoint').id)")
pick_wp = [c for c in wp.values() if "Home" in str(c.name)]
if pick_wp:
    pick_wp[0].cmd(); bombrun(lua)
    check("Stop after switching to another waypoint: that waypoint stays the nav source", active(lua) is not None and not at(active(lua), MK))

check("no script errors", not any("ERR" in l or "SCHEDERR" in l for l in lua.eval("LOG").values()))
print("\nALL PASS" if ok_all else "\nSOME FAILED")
