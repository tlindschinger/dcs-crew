# Offline test for MosquitoCrew v0.13 / Navigator v3.4: Navigator menu keys
# v1.02: "Units km / NM" label, injected "Reload DCSCrew" item.
# (W/A/D/S/Space), "Bomb panel set up complete", and the threat calls.
# Stand-ins only, not DCS: the hook/mission stand-ins from crew_load_test.py,
# fake enemy aircraft (coalition.getGroups), land.isVisible and weapon events.
import os, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
# v0.19: widgets keep the skin they're given; buttons start with a buttonSkinAwacs-like skin
SRC = SRC.replace('for _, f in ipairs{"setSkin","setHasCursor","addPositionCallback","setPosition"}',
                  'for _, f in ipairs{"setHasCursor","addPositionCallback","setPosition"}')
SRC = SRC.replace('function w:getSkin() return "default" end',
                  'function w:getSkin() return self.skin or (spec.type == "Button" and {skinData={states={'
                  'released={{bkg={center_center="0x303030ff"}, text={color="0xffffffff"}}}, '
                  'hover={{bkg={center_center="0x505050ff"}, text={color="0xffffffff"}}}}}} or "default") end\n'
                  '  function w:setSkin(s) self.skin = s end')
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check

THREAT = r'''
world.event.S_EVENT_SHOT = 1; world.event.S_EVENT_HIT = 2; world.event.S_EVENT_SHOOTING_START = 23
Group = {Category = {AIRPLANE = 0, HELICOPTER = 1, GROUND = 2}}
ENEMIES = {}      -- name -> {coa, cat, x, y, z, air}
BLOCKED = false
local function mk(n, e)
  return {getName=function() return n end, isExist=function() return true end, isActive=function() return true end,
          getPoint=function() return {x=e.x, y=e.y, z=e.z} end, inAir=function() return e.air ~= false end,
          getCoalition=function() return e.coa end}
end
function UNIT(n) return mk(n, ENEMIES[n]) end
coalition.getGroups = function(coa, cat)
  local out = {}
  for n, e in pairs(ENEMIES) do
    if e.coa == coa and (e.cat or 0) == cat then
      local u = mk(n, e); out[#out+1] = {getUnits=function() return {u} end}
    end
  end
  return out
end
land.isVisible = function() return not BLOCKED end
SOUNDS = {}
trigger.action.outSound = function(f) SOUNDS[#SOUNDS+1] = f end
'''

def nav_alone():
    m = L.LuaRuntime(unpack_returned_tuples=True)
    m.execute(open(HERE + "/harness.lua", encoding="utf-8").read())
    m.execute(THREAT)
    m.execute(open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read())
    m.execute("runUntil(5)")
    return m

def msgs(m): return [x for x in m.eval("MSG").values() if "Enemy aircraft" in x or "Taking fire" in x or "Threat calls" in x]
def sounds(m): return [x for x in m.eval("SOUNDS").values()]
def clear(m): m.execute("MSG = {}; SOUNDS = {}")

root = make_root({"bombs_away.ogg": 1.0, "bandit_12.ogg": 1.0, "taking_fire.ogg": 1.0, "bomb_panel_set.ogg": 1.0})

print("== 1. Menu keys registered (v0.13 layout: Space chosen in the config)")
hook, mission = setup(root, config_lua="{config = {navKeySelect = 'space', keysV25 = true}}")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3)")
hot = hook.eval("WINDOW.hot")
check("a, d, s, space registered (v1.28: no Menu key w)", all(hot[k] is not None for k in ["a", "d", "s", "space"]) and hot["w"] is None)
check("default keys saved in config", hook.eval("SAVED_CONFIG.navKeyMenu") is None and hook.eval("SAVED_CONFIG.navKeySelect") == "space")
hookD, _ = setup(root); hookD.execute("frames(1)")
check("v0.25 defaults: select = w", hookD.eval("SAVED_CONFIG.navKeySelect") == "w" and hookD.eval("SAVED_CONFIG.menuStyle") is None)   # v1.23: no menuStyle
hookM, _ = setup(root, config_lua="{config = {navKeySelect = 'space'}}"); hookM.execute("frames(1)")
check("saved old default space -> w (once)", hookM.eval("SAVED_CONFIG.Mosquito.navKeySelect") == "w" and hookM.eval("SAVED_CONFIG.Mosquito.keysV25") == True)

def key(k, wait=1.5): hook.execute(f"WINDOW.hot['{k}'](); frames({wait})")
def buttons(): return [hook.eval(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10) if hook.eval(f"WINDOW.MenuBox.Menu{i}.visible")]
def hidden(): return hook.eval("WINDOW.MenuBox.visible") is False or not hook.eval("WINDOW.Box.visible")   # v1.18: NavText only with Options
def title(): return hook.eval("WINDOW.MenuBox.MenuTitle.text")
def bkg(i, st="released"): return hook.eval(f"WINDOW.MenuBox.Menu{i}:getSkin().skinData.states.{st}[1].bkg.center_center")
def txt(i): return hook.eval(f"WINDOW.MenuBox.Menu{i}:getSkin().skinData.states.released[1].text.color")
# v1.23: always the wheel - the highlighted slice has white text (and its slice picture), no "> " marker
def marked(): return [hook.eval(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10)
                      if hook.eval(f"WINDOW.MenuBox.Menu{i}.visible") and txt(i) == "0xffffffff"]

print("== 2. A / D / Space / S do nothing until the Window key opens the menu")
mission.execute("MSG = {}")
key("d"); key("space")
check("window still hidden", hidden())
check("no command sent", not list(mission.eval("MSG").values()))

print("== 3. v1.28: the Window key opens the menu with the first item highlighted")
key("Ctrl+Shift+n")
top = buttons(); print("    top:", top)
check("window shown on the menu", not hidden() and title() == "Navigator")
check("first item highlighted, no \"> \" marker", marked() == [top[0]] and not top[0].startswith("> "))
check("v1.23 (wheel): highlighted item white on the transparent slot, the others amber",
      txt(1) == "0xffffffff" and bkg(1) == "0x00000000" and txt(2) == "0xd8b030ff" and bkg(2) == "0x00000000")
check("status line lists the keys", "a / d move, space select, s back (at the top: close), Ctrl+Shift+n close" in hook.eval("WINDOW.NavText.text"))

print("== 4. D / A move (and wrap), Space opens a submenu")
key("d"); check("D: second item", marked() == [buttons()[1]])
check("v1.23: white text moves with it", txt(2) == "0xffffffff" and txt(1) == "0xd8b030ff")
key("a"); key("a"); check("A from the first wraps to the last", marked() == [buttons()[-1]])
names = [b.replace(" >", "") for b in buttons()]
idx = names.index("Settings")
key("d")   # back to first
for _ in range(idx): key("d", 0.2)
check("highlight on Settings", marked() and "Settings" in marked()[0])
key("space")
check("Space opens Settings", title() == "Navigator > Settings")
check("first Settings item highlighted", marked() == [buttons()[0]])
check("v1.23: white text on the first Settings item only", marked() == [buttons()[0]] and len(buttons()) <= 9)

print("== 5. Space runs a command")
sett = buttons()
print("    settings:", sett)
target = [i for i, b in enumerate(sett) if b.startswith("Units km / NM")][0]   # v1.02 label
for _ in range(target): key("d", 0.2)
mission.execute("MSG = {}")
key("space", 2)
check("command ran in the Navigator", any("Distance units set to" in m for m in mission.eval("MSG").values()))
check("menu stays open, highlight kept", title() == "Navigator > Settings" and marked() and "Units km / NM" in marked()[0])
check("Toggle Threat Calls in Settings", "Threat Calls" in sett)
check("v1.02: Reload DCSCrew added at the end of Settings", sett[-1] == "Reload DCSCrew")

print("== 6. S goes back to the item you came from; at the top it closes")
key("s")
check("S: back at the top", title() == "Navigator")
check("highlight on Settings again", marked() and "Settings" in marked()[0])
key("s")
check("S at the top closes the window", hidden())
mission.execute("MSG = {}"); key("space"); key("d")
check("keys inert once closed", not list(mission.eval("MSG").values()) and hidden())

print("== 7. The Window key closes; R1155 box focus blocks the keys")
key("Ctrl+Shift+n"); check("Window key opens", not hidden()); key("Ctrl+Shift+n"); check("Window key closes", hidden())
key("Ctrl+Shift+n")
hook.execute("WINDOW.MenuBox.EditFreq:setFocused(true)")
before = marked(); key("d"); key("s")
check("keys ignored while typing a frequency", marked() == before and not hidden())
hook.execute("WINDOW.MenuBox.EditFreq:setFocused(false)")
key("Ctrl+Shift+n"); check("Window key closes after the box loses focus", hidden())
check("DCS keyboard not locked by default", not hook.eval("LOCKED"))

print("== 8. navKeysLockDCS and navKeys = false")
hook2, mission2 = setup(root, config_lua="{config = {navKeysLockDCS = true}}")
hook2.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3); WINDOW.hot['Ctrl+Shift+n'](); frames(1)")
check("lock on: keyboard locked while the menu is open", hook2.eval("LOCKED") is True)
hook2.execute("WINDOW.hot['s'](); frames(1)")   # v0.25 defaults: W selects, S at the top closes
check("unlocked when it closes", hook2.eval("LOCKED") is False)
hook3, _ = setup(root, config_lua="{config = {navKeys = false}}")
hook3.execute("frames(1)")
check("navKeys = false: no plain-letter keys", all(hook3.eval(f"WINDOW.hot['{k}']") is None for k in ["w", "a", "space"]))
hook4, _ = setup(root, config_lua="{config = {hotkey = 'w'}}")
hook4.execute("frames(1)")
check("a key already used as a hotkey is not taken twice",
      any("navigator key w (navKeySelect) is already a hotkey" in l for l in hook4.eval("LOG").values()))

print("== 9. Bomb panel set up complete")
hb, mb = setup(root)
mb.execute("""CLICKS = {}
_G.a_cockpit_perform_clickable_action = function(d, c, v) CLICKS[#CLICKS+1] = d .. '/' .. c .. '/' .. v end
trigger.action.outText = function(m) MSG[#MSG+1] = m end
world.getPlayer = function() return {isExist=function() return true end, getTypeName=function() return 'MosquitoFBMkVI' end} end""")
hb.execute("""function allFrames(sec) local stop = T + sec
  while T < stop - 1e-9 do T = T + 0.1; py_tick(T); HANDLER.onSimulationFrame()
    for _, h in ipairs(EXTRA_HOOKS) do if h.onSimulationFrame then h.onSimulationFrame() end end end end
for _, h in ipairs(EXTRA_HOOKS) do if h.onSimulationStart then h.onSimulationStart() end end""")
hb.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; allFrames(3); PLAYED = {}")
navid = mb.eval("find(nil, 'Navigator')").id
mb.eval(f"find({navid}, 'Bomb Run')").cmd()
hb.execute("allFrames(4)")
played = [p.name for p in hb.eval("PLAYED").values()]
print("    played:", played)
check("panel clicked, then bomb_panel_set.ogg spoken", len(list(mb.eval("CLICKS").values())) == 13 and "bomb_panel_set.ogg" in played)
check("'Bomb panel setup complete' text shown", any("Bomb panel setup complete" in m for m in mb.eval("MSG").values()))
check("logged", any("voice line requested: bomb_panel_set.ogg" in l for l in hb.eval("LOG").values()))

print("== 10. Enemy aircraft calls (Navigator alone, no mod)")
m = nav_alone()
clear(m)
m.execute("ENEMIES['Bf109-1'] = {coa=1, x=3000, y=3000, z=0}; runUntil(8)")
check("ahead, same height: 12 o'clock", any("Enemy aircraft, 12 o'clock, 1.6 miles" in x for x in msgs(m)))
check("voice bandit_12 from the .miz", "Sounds/Navigator/bandit_12.ogg" in sounds(m))
clear(m); m.execute("runUntil(20)")
check("not called again while it stays put", not msgs(m))
m.execute("ENEMIES['Bf109-1'].x = 0; ENEMIES['Bf109-1'].z = 3000; runUntil(30)")
check("moved to 3 o'clock: not before 30 s", not msgs(m))
m.execute("runUntil(40)")
check("called again at 3 o'clock", any("3 o'clock" in x for x in msgs(m)))
clear(m)
m.execute("ENEMIES['Fw190-1'] = {coa=1, x=-1000, y=3600, z=0}; runUntil(52)")
check("behind and above: 6 o'clock high", any("6 o'clock high" in x for x in msgs(m)) and "Sounds/Navigator/bandit_6_high.ogg" in sounds(m))
clear(m)
m.execute("ENEMIES['Ju88-1'] = {coa=1, x=0, y=2000, z=-1500}; runUntil(56)")
m.execute("ENEMIES['Me110-1'] = {coa=1, x=0, y=3000, z=-2500}; runUntil(57)")
m.execute("runUntil(70)")
c = msgs(m); print("    two new:", c)
check("two new contacts: nearest first, 8 s apart", len(c) == 2 and "9 o'clock low" in c[0] and "9 o'clock," in c[1])
clear(m)
m.execute("ENEMIES = {}; ENEMIES['far'] = {coa=1, x=9000, y=3000, z=0}; ENEMIES['friend'] = {coa=2, x=1000, y=3000, z=0};"
          "ENEMIES['parked'] = {coa=1, x=1000, y=100, z=500, air=false}; ENEMIES['helo'] = {coa=1, cat=1, x=500, y=3000, z=0}; BLOCKED = true; runUntil(90)")
check("hidden by terrain: no call", not msgs(m))
m.execute("BLOCKED = false; runUntil(100)")
c = msgs(m); print("    seen:", c)
check("only the enemy helicopter (not far / friendly / on the ground)", len(c) == 1 and "12 o'clock" in c[0] and "0.3 miles" in c[0])

print("== 11. Taking fire")
clear(m)
m.execute("ENEMIES['flak'] = {coa=1, cat=2, x=0, y=100, z=2000}")
m.execute("fire({id=1, initiator=UNIT('flak'), weapon={getTarget=function() return PLAYER end}})")
c = msgs(m); print("    ", c)
check("missile aimed at us: Taking fire with clock", c == ["Navigator: Taking fire - 3 o'clock low!"])
check("voice taking_fire", sounds(m) == ["Sounds/Navigator/taking_fire.ogg"])
def hits(m): return [x for x in m.eval("MSG").values() if "We're hit" in x]
clear(m); m.execute("fire({id=2, target=PLAYER, initiator=UNIT('flak')})")
print("    hit:", list(m.eval("MSG").values()))
check("v1.02: hit right after the shot: \"We're hit\" only, no second Taking fire", not msgs(m) and len(hits(m)) == 1)
clear(m); m.execute("fire({id=2, target=PLAYER, initiator=UNIT('flak')})")
check("hit 0 s later: nothing (gap)", not msgs(m) and not hits(m))
m.execute("runUntil(125)"); m.execute("fire({id=2, target=PLAYER, initiator=UNIT('flak')})")
check("hit by an enemy after the gap: v1.02 \"We're hit\" (or Taking fire)", bool(hits(m)) or any("Taking fire" in x for x in msgs(m)))
clear(m); m.execute("runUntil(150)")
m.execute("fire({id=1, initiator=UNIT('flak'), weapon={getTarget=function() return nil end}})")
check("shot at something else: nothing", not msgs(m))
m.execute("ENEMIES['far88'] = {coa=1, cat=2, x=8000, y=100, z=0}; fire({id=23, initiator=UNIT('far88')})")
check("gun starts 8 km away: nothing", not msgs(m))
m.execute("fire({id=23, initiator=UNIT('flak')})")
check("gun starts 2 km away: Taking fire", any("Taking fire" in x for x in msgs(m)))
m.execute("ENEMIES['friendgun'] = {coa=2, cat=2, x=500, y=100, z=0}; runUntil(175); MSG = {}; fire({id=23, initiator=UNIT('friendgun')})")
check("friendly gun: nothing", not msgs(m))

print("== 12. Toggle Threat Calls")
nav = m.eval("find(nil, 'Navigator')"); sett = m.eval(f"find({nav.id}, 'Settings')")
t = m.eval(f"find({sett.id}, 'Threat Calls')")
m.execute(f"MENU[{t.id}].cmd()")
check("off message", any("Threat calls (taking fire, enemy aircraft) OFF" in x for x in msgs(m)))
clear(m)
m.execute("ENEMIES['new'] = {coa=1, x=2000, y=3000, z=0}; runUntil(200); fire({id=23, initiator=UNIT('flak')})")
check("off: no calls", not msgs(m))
m.execute(f"MENU[{t.id}].cmd(); runUntil(205)")
check("back on: calls again", any("Enemy aircraft" in x for x in msgs(m)))

print("== 13. With the mod: voice through the mod")
mission.execute(THREAT)
mission.execute("ENEMIES['Bf109-9'] = {coa=1, x=3000, y=3000, z=0}")
hook.execute("PLAYED = {}; frames(6)")
played = [p.name for p in hook.eval("PLAYED").values()]
print("    played:", played)
check("bandit_12.ogg played by the mod", "bandit_12.ogg" in played)
check("not also played from the .miz", "Sounds/Navigator/bandit_12.ogg" not in [x for x in mission.eval("SOUNDS").values()])
check("no script errors", not any("threat call error" in l or "spotting error" in l for l in mission.eval("LOG").values())
      and not any("error" in l.lower() for l in m.eval("LOG").values()))

print("ALL PASS" if ok_all else "SOME FAILED")
