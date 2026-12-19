# Offline test for Navigator v3.5: Start Bomb Run finding the target waypoint.
# Stand-ins only, not DCS: test/harness.lua with different waypoint names, a
# MIST that has no route, and an env.mission route (dictionary keys, Vec2 points).
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

def run(setup_lua):
    lua = L.LuaRuntime()
    lua.execute(open('harness.lua').read())
    lua.execute("MARKS = {}; trigger.action.markToAll = function(id, t, pos) MARKS[#MARKS+1] = {t=t, x=pos.x, z=pos.z} end")
    lua.execute(setup_lua)
    lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
    lua.execute("runUntil(3); MSG = {}")
    nav = lua.eval("find(nil, 'Navigator')").id
    lua.eval(f"find({nav}, 'Bomb Run')").cmd()
    msgs = list(lua.eval("MSG").values())
    return lua, msgs

def route(*names):
    pts = ",".join('{x=%d,y=0,alt=3000,name=%s}' % (i * 10000, "nil" if n is None else repr(n)) for i, n in enumerate(names))
    return "mist.getGroupRoute=function() return {%s} end" % pts

def target_mark(lua):
    for m in lua.eval("MARKS").values():
        if m.t == "AUTO TARGET": return m
def target_x(lua):
    m = target_mark(lua); return m.x if m else None

print("== 1. Name variants")
for names, want_x, label in [
    (("Start", "Target", "Home"), 10000, "'Target'"),
    (("Start", "TARGET ", "Home"), 10000, "'TARGET ' (trailing space)"),
    (("Start", "tgt", "Home"), 10000, "'tgt'"),
    (("Start", "Target 1", "Home"), 10000, "'Target 1'"),
    (("Start", "TGT-Bridge", "Home"), 10000, "'TGT-Bridge'"),
    (("Start", "WP3 Target", "Home"), 10000, "'WP3 Target'"),
    (("Start", "Target\n", "Home"), 10000, "'Target' with a newline"),
    (("Start", "WP2 target area", "Target", "Home"), 20000, "exact 'Target' preferred over 'WP2 target area'"),
]:
    lua, msgs = run(route(*names))
    check(f"{label}: bomb run on that waypoint", target_x(lua) == want_x and any("as bombing target" in m for m in msgs))
lua, msgs = run(route("Start", "Targets", "Untargeted", "Home"))
check("'Targets' / 'Untargeted' don't count", target_x(lua) is None)
print("    message:", msgs[-1].replace("\n", " | "))
check("message lists the waypoint names", "'Start', 'Targets', 'Untargeted', 'Home'" in msgs[-1] and "from MIST" in msgs[-1])

print("== 2. MIST has no route: read from the mission")
MISSION = '''
mist.getGroupRoute = function() return nil end
env.getValueDictByKey = function(k) return ({DictKey_WptName_2 = "Target", DictKey_GroupName_1 = "Mossie"})[k] or k end
env.mission = {coalition = {blue = {country = {{plane = {group = {
  {name = "Other", units = {{name = "Other-1"}}, route = {points = {{x = 1, y = 1, name = "Target"}}}},
  {name = "DictKey_GroupName_1", units = {{name = "Mossie-1"}}, route = {points = {
     {x = 0, y = 0, alt = 3000, name = "Start"},
     {point = {x = 40000, y = 500}, alt = 0, name = "DictKey_WptName_2"}}}},
}}}}}}}
'''
lua, msgs = run(MISSION)
check("route found by group name (dictionary key) in env.mission", target_x(lua) == 40000)
check("Vec2 point used for the position", target_mark(lua).z == 500)
lua, msgs = run(MISSION.replace('name = "DictKey_GroupName_1"', 'name = "Renamed"'))
check("found by the player's unit name when the group name differs", target_x(lua) == 40000)

lua, msgs = run(MISSION.replace("mist.getGroupRoute = function() return nil end",
    "mist.getGroupRoute = function() return {{x=0,y=0,name='Start'},{x=9,y=9,name='DictKey_WptName_2'}} end"))
check("mission file wins over a MIST route that doesn't have it", target_x(lua) == 40000)

print("== 3. No route at all")
lua, msgs = run("mist.getGroupRoute = function() return nil end; env.mission = {coalition = {}}")
print("    message:", msgs[-1].replace("\n", " | "))
check("says there's no route for the group", "no route found for group 'Mossie'" in msgs[-1])
check("logged to dcs.log", any("no bombing target" in l for l in lua.eval("LOG").values()))
check("no script errors", not any("ERR" in l or "SCHEDERR" in l for l in lua.eval("LOG").values()))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
