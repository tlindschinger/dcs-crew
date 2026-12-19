# Offline test for Navigator v3.11: Nav Updates off after landing.
# Stand-ins only, not DCS: test/harness.lua with PLAYER.inAir switched by hand.
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

lua = L.LuaRuntime()
lua.execute(open('harness.lua').read())
lua.execute("AIR = false; PLAYER.inAir = function() return AIR end")
lua.execute(open('../../mission/Mosquito_NavigatorAI.lua', encoding='utf-8').read())
lua.execute("runUntil(3); MSG = {}")
nav = lua.eval("find(nil, 'Navigator')").id
toggle = lua.eval(f"find({nav}, 'Nav Updates')").cmd
def run(sec): lua.execute(f"MSG = {{}}; runUntil(timer.getTime() + {sec})"); return list(lua.eval("MSG").values())
def stopped(m): return any("on the ground - BRG/RNG STOPPED" in x for x in m)
lua.execute("""fire({id=26, idx=5, text='TGT', pos={x=50000, y=0, z=0}, coalition=2})""")

print("== 1. Spawned on the ground")
toggle(); m = run(15)
check("switched on on the ground at start: stays on", not stopped(m) and any("NAV TO TGT" in x for x in m))

print("== 2. Take off, land")
lua.execute("AIR = true"); m = run(20)
check("airborne: nav continues", any("NAV TO TGT" in x for x in m))
lua.execute("AIR = false"); m = run(1.5); lua.execute("AIR = true"); m += run(2)
check("bounce (1.5 s on the ground): still on", not stopped(m))
lua.execute("AIR = false"); m = run(4)
check("on the ground 3 s: BRG/RNG STOPPED once", sum(stopped([x]) for x in m) == 1)
m = run(20)
check("no more nav display on the ground", not any("NAV TO" in x for x in m))

print("== 3. On again while on the ground")
toggle(); m = run(15)
check("manual on, on the ground: stays on", not stopped(m) and any("NAV TO TGT" in x for x in m))

print("== 4. Already off at landing: nothing said")
lua.execute("AIR = true"); run(5); toggle(); run(3)
lua.execute("AIR = false"); m = run(5)
check("nav was off: no message", not stopped(m))

print("ALL PASS" if ok_all else "SOME FAILED")
