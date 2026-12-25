# Smoke test for the Huey copilot script (HueyCrew, Copilot v0.02) with the
# DCS stand-ins in harness.lua: menu tree, duplicate-load guard, respawn,
# Status items, waypoint selection, no script errors. Prints the menu tree.
import lupa.lua51 as L
ok_all = True
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)
lua=L.LuaRuntime()
src=open('../../mission/OH6_CopilotAI.lua',encoding='utf-8').read()
lua.execute(open('./harness.lua').read())
lua.execute(src)
lua.execute("runUntil(3)")
g=lua.globals()
def tree(p=None,ind=0):
    for c in g.children(p).values():
        print("  "*ind+c.name+("" if c.cmd else " >")); tree(c.id,ind+1)
tree()
nav=g.find(None,"Copilot").id
top=[c.name for c in g.children(nav).values()]
print("top-level items:",len(top))
check("top level: no Bomb Run; Control (the autopilot)", "Bomb Run" not in top and "Control" in top)
check("top level has Divert, Radio, Status, Settings", all(x in top for x in ["Nearest","Radio","Status","Settings"]))
sett=[c.name for c in g.children(g.find(nav,"Settings").id).values()]
check("Settings: Sideslip Calls (v1.11) and Crew Calls", "Sideslip Calls" in sett and "Crew Calls" in sett)
# load again -> guard
lua.execute(src)
n=sum(1 for c in g.children(None).values() if c.name=="Copilot")
print("copilot roots after 2nd load:",n); check("duplicate load skipped", n==1)
# respawn
lua.execute("fire({id=20, initiator=PLAYER})")
n=sum(1 for c in g.children(None).values() if c.name=="Copilot")
print("copilot roots after respawn:",n); check("respawn: one Copilot menu", n==1)
nav=g.find(None,"Copilot").id
def call(*path):
    p=nav
    for n in path: c=g.find(p,n); p=c.id
    c.cmd()
lua.execute("MSG={}")
check("Status has no Damage (gone, 16 Dec 2026)", g.find(g.find(nav,"Status").id,"Damage") is None); call("Status","Weather"); call("Status","Fuel State")
call("DCT Waypoint","Refresh WPTs")
lua.execute("for i=1,40 do FUEL=FUEL-0.0005; runUntil(timer.getTime()+10) end")
call("DCT Waypoint","Target (index 2)")
lua.execute("runUntil(timer.getTime()+31)")
seen=set()
for m in g.MSG.values():
    if m not in seen: seen.add(m); print("MSG:",m.replace("\n"," | "))
for l in g.LOG.values(): print("LOG:",l)
msgs=list(g.MSG.values())
check("WX / Fuel shown, no damage report", not any("Copilot Damage" in m for m in msgs) and any("Copilot WX" in m for m in msgs) and any("Copilot Fuel" in m for m in msgs))
check("fuel in lb", any("Copilot Fuel" in m and " lb (" in m for m in msgs))
check("waypoint selected", any("Selected waypoint Target" in m for m in msgs))
check("sideslip calls: 'Copilot: Left pedal please, Boss' (harness wind from the side above 60 kt)", "Copilot: Left pedal please, Boss" in msgs and not any("Right pedal" in m for m in msgs))
check("no Navigator / Bombardier text", not any("Navigator" in m or "Bombardier" in m for m in msgs))
check("loaded once, v0.10", sum(1 for l in g.LOG.values() if "Copilot: v0.10 loaded" in l)==1)
errs=[l for l in g.LOG.values() if "ERR" in l or "SCHEDERR" in l]
check("no script errors", not errs); print(errs[:3])
print("ALL PASS" if ok_all else "SOME FAILED")
