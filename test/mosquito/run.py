import lupa.lua51 as L
lua=L.LuaRuntime()
src=open('../../mission/Mosquito_NavigatorAI.lua',encoding='utf-8').read()
lua.execute(open('./harness.lua').read())
lua.execute(src)
lua.execute("runUntil(3)")
g=lua.globals()
def tree(p=None,ind=0):
    for c in g.children(p).values():
        print("  "*ind+c.name+("" if c.cmd else " >")); tree(c.id,ind+1)
tree()
nav=g.find(None,"Navigator").id
print("top-level items:",len(g.children(nav)))
# load again -> guard
lua.execute(src)
print("navigator roots after 2nd load:",sum(1 for c in g.children(None).values() if c.name=="Navigator"))
# respawn
lua.execute("fire({id=20, initiator=PLAYER})")
print("navigator roots after respawn:",sum(1 for c in g.children(None).values() if c.name=="Navigator"))
nav=g.find(None,"Navigator").id
def call(*path):
    p=nav
    for n in path: c=g.find(p,n); p=c.id
    c.cmd()
lua.execute("MSG={}")
assert g.find(g.find(nav,"Status").id,"Damage") is None, "Status > Damage is gone (16 Dec 2026)"
call("Status","Weather"); call("Status","Fuel State")
call("DCT Waypoint","Refresh WPTs")
lua.execute("for i=1,40 do FUEL=FUEL-0.0005; runUntil(timer.getTime()+10) end")
call("DCT Waypoint","Target (index 2)")
lua.execute("runUntil(timer.getTime()+31)")
call("Bomb Run")
print("flag 7701 =",g.FLAGS["7701"])
lua.execute("runUntil(timer.getTime()+10)")
call("Bomb Run")
print("flag after stop =",g.FLAGS["7701"])
lua.execute("MSG={}"); lua.execute("runUntil(timer.getTime()+30)")
on=sum(1 for m in g.MSG.values() if "pedal" in m)
call("Settings","Sideslip Calls")
lua.execute("runUntil(timer.getTime()+60)")
off=sum(1 for m in g.MSG.values() if "pedal" in m)-on
print("pedal callouts: monitor on (30 s) =",on,"| monitor off (60 s) =",off)
call("Settings","Sideslip Calls")
seen=set()
for m in g.MSG.values():
    if m not in seen: seen.add(m); print("MSG:",m.replace("\n"," | "))
for l in g.LOG.values(): print("LOG:",l)
