# Offline test for Navigator v3.9: named markers from anyone plus the player's own F10 marks.
# Stand-ins only, not DCS: test/harness.lua, mark events fired by hand.
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

lua = L.LuaRuntime()
lua.execute(open('harness.lua').read())
lua.execute("OTHER = {getName=function() return 'Spitfire-2' end}")
lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
lua.execute("runUntil(3); MSG = {}")
nav = lua.eval("find(nil, 'Navigator')").id
sel = lua.eval(f"find({nav}, 'DCT Marker')").id

def mark(idx, text, ev=26, who="nil", x=30000, z=5000, coa=2, gid=-1):
    lua.execute("MSG = {}")
    lua.execute(f"fire({{id={ev}, idx={idx}, text={text!r}, pos={{x={x}, y=0, z={z}}}, coalition={coa}, groupID={gid}, initiator={who}}})")
    return list(lua.eval("MSG").values())
def items(): return [c.name for c in lua.eval(f"children({sel})").values()]
def active(): return lua.eval("(function() local n,v = 1 while true do local k,x = debug.getlocal(1,n) if not k then return nil end n=n+1 end end)()")

print("== 1. Named markers from another player (as before)")
mark(10, "", ev=25, who="OTHER")
check("other player's empty mark ignored", items() == [])
m = mark(10, "TGT", who="OTHER")
check("other player's TGT listed and announced", items() == ["TGT"] and any("TGT marker set" in x for x in m))
m = mark(11, "ip", who="nil")
check("script/unknown-author IP listed", sorted(items()) == ["IP", "TGT"])
m = mark(10, "TGT", who="OTHER")
check("same text again: no repeat message", not any("marker set" in x for x in m))

print("== 2. Other players' plain marks are not listed")
m = mark(12, "Bridge", ev=25, who="OTHER")
check("other player's 'Bridge' not listed", "Bridge" not in items() and not m)
m = mark(13, "AUTO TARGET", ev=25, who="nil")
check("script mark (no initiator) not listed", "AUTO TARGET" not in items())

print("== 2b. v3.15: plain marks with no initiator (DCS often leaves it out)")
m = mark(14, "", ev=25, who="nil"); m = mark(14, "JU88", who="nil")
check("JU88 with no initiator listed", "JU88" in items() and any("JU88 marker set" in x for x in m))
lua.execute("print(PLAYER and PLAYER.getCoalition and PLAYER:getCoalition())")
m = mark(15, "Red mark", ev=25, who="nil", coa=1)
check("no initiator, other coalition: not listed", "Red mark" not in items())
m = mark(16, "Other group", ev=25, who="nil", gid=987654)
check("no initiator, another group only: not listed", "Other group" not in items())
mark(14, "", ev=27); mark(14, "", ev=27)
check("JU88 removed", "JU88" not in items())

print("== 3. Player's own marks")
m = mark(20, "", ev=25, who="PLAYER")
check("own empty mark listed as 'Mark 20'", "Mark 20" in items() and any("Mark 20 marker set" in x for x in m))
m = mark(20, "Railway bridge\nsecond line", who="PLAYER")
check("text typed: renamed to first line", "Railway bridge" in items() and "Mark 20" not in items())
m = mark(21, "  a very long name for a mark that goes on  ", ev=25, who="PLAYER")
check("trimmed, 24 characters", "a very long name for a m" in items())
m = mark(22, "WP3", ev=25, who="PLAYER")
check("'WP3' not taken as a waypoint tag", "WP3 mark" in items())
m = mark(23, "DF5.5", ev=25, who="PLAYER")
check("own DF mark left to the DF beacon", not any(n.startswith("DF") for n in items()))
m = mark(24, "tgt", ev=25, who="PLAYER")
check("own 'tgt' still the TGT tag", items().count("TGT") == 2)

print("== 4. Selecting and navigating to an own mark")
c = [x for x in lua.eval(f"children({sel})").values() if x.name == "Railway bridge"][0]
lua.execute("MSG = {}"); c.cmd()
check("selected", any("Selected Railway bridge marker" in x for x in lua.eval("MSG").values()))
lua.eval(f"find({nav}, 'Nav Updates')").cmd()
lua.execute("MSG = {}; runUntil(timer.getTime() + 30)")
check("nav display to it", any("NAV TO Railway bridge" in x for x in lua.eval("MSG").values()))

print("== 5. Renames and removal")
m = mark(10, "Bridge", who="OTHER")
check("TGT renamed by someone else to plain text: dropped", items().count("TGT") == 1 and any("TGT marker removed" in x for x in m))
m = mark(20, "", ev=27, who="PLAYER")
check("own mark removed", "Railway bridge" not in items() and any("Railway bridge marker removed" in x for x in m))
lua.execute("MSG = {}; runUntil(timer.getTime() + 30)")
check("no nav to the removed mark", not any("Railway bridge" in x for x in lua.eval("MSG").values()))

check("v1.28: DCT Marker rebuilds made no F10 entries (no missionCommands call)", lua.eval("MC_CALLS") == 0)
print("ALL PASS" if ok_all else "SOME FAILED")
