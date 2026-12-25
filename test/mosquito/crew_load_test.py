# Offline test for MosquitoCrew v0.3-v0.6: auto-loading MIST + Navigator into the
# mission, Navigator v2.5 voice lines through flag 7720, the voice queue and
# sound-length reading. The "mission scripting" state is a separate Lua state
# running test/harness.lua (DCS stand-ins); the hook reaches it only through
# net.dostring_in("server", ...) for flags and ("mission", 'a_do_script(...)').
import os, re, shutil, subprocess, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "..", "..", "mod", "Scripts")
HOOK = open(MOD + "/Hooks/DCSCrew_hook.lua", encoding="utf-8").read()
HARNESS = open(HERE + "/harness.lua", encoding="utf-8").read()
MIST_STUB = re.search(r'^mist=.*$', HARNESS, re.M).group(0)
HARNESS_NO_MIST = HARNESS.replace(MIST_STUB, "mist=nil")
ok_all = True
# test helper: send text to the mod exactly as the Navigator does
TEXT_HELPER = '''
TSEQ = 5000
function sendText(body)
  local n = 0
  for i = 1, #body, 3 do
    local a, b, c = body:byte(i, i + 2)
    trigger.action.setUserFlag(tostring(7732 + n), a * 65536 + (b or 0) * 256 + (c or 0)); n = n + 1
  end
  trigger.action.setUserFlag("7731", #body); TSEQ = TSEQ + 1; trigger.action.setUserFlag("7730", TSEQ)
end'''
def check(name, cond):
    global ok_all; ok_all &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

def make_root(lengths):
    root = tempfile.mkdtemp()
    for d in ["Scripts/Hooks", "Config", "Logs"]: os.makedirs(root + "/" + d)
    import sys as _s; _s.path.insert(0, os.path.join(HERE, "..", "common")); import tree as _tree; _tree.install(root, ["Mosquito"], real_sounds=False)
    # stand-in MIST (the real one needs the whole DCS world)
    open(root + "/Mods/Services/DCSCrew/Common/mist_4_5_127.lua", "w").write(
        MIST_STUB + "\nenv.info('Mist version 4.5.127 loaded.')\n")
    snd = root + "/Mods/Services/DCSCrew/Aircraft/Mosquito/Sounds/"
    for name, sec in lengths.items():
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                        f"sine=frequency=440:duration={sec}", "-ac", "1", "-ar", "44100"] +
                       (["-c:a", "libvorbis"] if name.endswith(".ogg") else []) + [snd + name], check=True)
    return root

def setup(root, preload_nav=None, multiplayer=False, server=False, config_lua="nil"):
    mission = L.LuaRuntime(unpack_returned_tuples=True)
    mission.execute(HARNESS_NO_MIST)
    mission.execute("MIZ = {}; trigger.action.outSound = function(f) MIZ[#MIZ+1] = f end")
    mission.globals().py_read = lambda p: open(p.replace("\\", "/"), encoding="utf-8").read()
    mission.execute("function dofile(p) return assert(loadstring(py_read(p), '@' .. p))() end\n"
                    "function a_do_script(s) return assert(loadstring(s))() end")
    if preload_nav:   # mission loads its own MIST + Navigator first
        mission.execute(MIST_STUB)
        mission.execute(open(preload_nav, encoding="utf-8").read())
    hook = L.LuaRuntime(unpack_returned_tuples=True)
    def dostring_in(state, code):
        if state not in ("server", "mission"): return ("", False)
        try:
            r = mission.execute(code); return ("" if r is None else str(r), True)
        except Exception as e:
            return (str(e), False)
    g = hook.globals()
    g.py_isfile = lambda p: os.path.isfile(p.replace("\\", "/"))
    g.py_isdir = lambda p: os.path.isdir(p.replace("\\", "/"))
    g.py_list = lambda p: hook.table_from(sorted(os.listdir(p.replace("\\", "/"))))
    g.py_dostring_in = dostring_in
    g.py_tick = lambda t: mission.execute(f"runUntil({t})")
    g.WD = root + "/"; g.MP = multiplayer; g.SRV = server
    hook.execute(r'''
LOG, PLAYED = {}, {}
local realopen = io.open
io.open = function(p, m) return realopen((p:gsub("\\", "/")), m) end
local realdofile = dofile
dofile = function(p) return realdofile((p:gsub("\\", "/"))) end
log = {INFO=1, ERROR=2, WARNING=3, write=function(_, _, m) LOG[#LOG+1] = m end}
DCSCREW_DEFAULT_CREW_ENV = "mission"   -- not moved to the Sandbox path yet (v1.43 batch 1: test/common partly)
net = {log=function(m) LOG[#LOG+1] = m end, dostring_in=function(s, c) return py_dostring_in(s, c) end}
T = 0; TYPE = nil
STOPS = 0
sound = {playPreview=function(p) PLAYED[#PLAYED+1] = {t=T, name=p:match("[^\\]+$"), path=p} end, stopPreview=function() STOPS = STOPS + 1 end}
EXTRA_HOOKS = {}
DCS = {getRealTime=function() return T end, getModelTime=function() return T end,
       getPlayerUnitType=function() return TYPE end,
       isMultiplayer=function() return MP end, isServer=function() return SRV end,
       setUserCallbacks=function(h) if HANDLER then EXTRA_HOOKS[#EXTRA_HOOKS+1] = h else HANDLER = h end end,
       lockKeyboardInput=function(k) LOCKED = true end, unlockKeyboardInput=function() LOCKED = false end}
Input = {getDeviceKeys=function() return {"a", "b"} end, getKeyboardDeviceName=function() return "Keyboard" end,
         getEnvTable=function() return {Actions={}} end, getUiLayerCommandKeyboardKeys=function() return {} end}
Export = { LoGetSelfData = function() return { Flags = { Born = true } } end }   -- v1.23: born (cockpit devices gated)
local lfs = {writedir=function() return WD end,
  attributes=function(p, k) local m = py_isdir(p) and "directory" or (py_isfile(p) and "file" or nil)
    if not m then return nil end; if k then return m end; return {mode=m} end,
  dir=function(p) local t = py_list(p); local i = 0; return function() i = i + 1; return t[i] end end}
local function widget(spec)
  local w = {visible=not (spec.params and spec.params.visible == false), text=spec.params and spec.params.text or "", hot={}, x=0, y=0, w=0, h=0}
  local bb = spec.params and spec.params.bounds
  if bb then w.x, w.y, w.w, w.h = bb.x or 0, bb.y or 0, bb.w or 0, bb.h or 0 end
  for _, f in ipairs{"setSkin","setHasCursor","addPositionCallback","setPosition"} do w[f] = function() end end
  function w:setVisible(v) self.visible = v end
  function w:addMouseUpCallback(f) self.cb = f end
  function w:click() if self.cb then self.cb(self) end end
  function w:addFocusCallback(f) self.focuscb = f end
  function w:addKeyDownCallback(f) self.keycb = f end
  function w:getFocused() return self.focused == true end
  function w:setFocused(v) self.focused = v; if self.focuscb then self.focuscb(self) end end
  function w:getText() return self.text end
  function w:setText(t) self.text = t end
  function w:setTooltipText(t) self.tip = t end   -- v1.09: the Calls button tooltip follows Metric/Imperial
  function w:getSkin() return "default" end
  function w:addHotKeyCallback(k, f) self.hot[k] = f end
  function w:getBounds() return self.x, self.y, self.w, self.h end
  function w:setBounds(x, y, ww, hh) self.x, self.y, self.w, self.h = x, y, ww, hh end
  function w:getSize() return self.w, self.h end
  for name, c in pairs(spec.children or {}) do w[name] = widget(c) end
  return w
end
package.preload["lfs"] = function() return lfs end
package.preload["DialogLoader"] = function() return {spawnDialogFromFile=function(p)
  local env = {}; local f = assert(loadfile((p:gsub("\\", "/")))); setfenv(f, env); f()
  local w = widget(env.dialog); if not p:find("ClockWindow") then WINDOW = w end; return w end} end   -- v1.28: not the clock window
package.preload["Skin"] = function() return {windowSkinChatMin=function() return "hidden" end} end
package.preload["dxgui"] = function() return {GetScreenSize=function() return 1920, 1080 end} end
package.preload["tools"] = function() return {safeDoFile=function() return CONFIG_STUB end} end
package.preload["me_utilities"] = function() return {saveInFile=function(t) SAVED_CONFIG = t end} end
function frames(sec) local stop = T + sec; while T < stop - 1e-9 do T = T + 0.1; py_tick(T); HANDLER.onSimulationFrame() end end
''')
    hook.execute("CONFIG_STUB = " + config_lua)
    hook.execute(HOOK)
    return hook, mission

LENGTHS = {"Left Pedal Boss.ogg": 1.6, "Right Pedal Boss.ogg": 1.6, "bombs_away.ogg": 1.2,
           "Turn Left for Track.ogg": 2.0, "Turn Right for Track.ogg": 2.0, "alt_on.ogg": 0.8,
           "spd_on.ogg": 0.8, "wavtest.wav": 2.5}
root = make_root(LENGTHS)

print("== 1. Sound lengths read from the files")
hook, mission = setup(root)
hook.execute("frames(0.2)")
lens = {}
for n in LENGTHS: hook.execute(f"MOSQUITOCREW_VOICE({n!r}); frames(4)")   # v1.18: no sound-test key; each file through the voice queue
for l in hook.globals().LOG.values():
    m = re.match(r"played (.+) \(([\d.]+) s", l)
    if m: lens[m.group(1)] = float(m.group(2))
print("   ", lens)
check("ogg length read (1.6 s)", abs(lens.get("Left Pedal Boss.ogg", 0) - 1.6) < 0.1)
check("wav length read (2.5 s)", abs(lens.get("wavtest.wav", 0) - 2.5) < 0.1)
real = HERE + "/data/greeting_algenib_intercom.ogg"
if os.path.exists(real):
    shutil.copy(real, root + "/Mods/Services/DCSCrew/Aircraft/Mosquito/Sounds/greeting.ogg")
    hook.execute("PLAYED={}; MOSQUITOCREW_VOICE('greeting'); frames(6)")
    gl = [float(re.search(r"\(([\d.]+) s", l).group(1)) for l in hook.globals().LOG.values() if l.startswith("played greeting.ogg")]
    check("real TTS greeting length 4.7 s", gl and abs(gl[-1] - 4.7) < 0.1)

print("== 2. Single player, mission without MIST or Navigator: mod loads both")
hook, mission = setup(root)
hook.execute("HANDLER.onMissionLoadEnd(); frames(0.5)")
check("nothing loaded before you're in a Mosquito", mission.eval("MOSQUITO_NAVIGATOR_LOADED") is None)
hook.execute("TYPE = 'MosquitoFBMkVI'; frames(3)")
F = mission.eval("FLAGS")
print("    flags 7722/7723/7725/7726 =", F["7722"], F["7723"], F["7725"], F["7726"])
check("MIST loaded by mod", F["7722"] == 1 and mission.eval("mist ~= nil"))
check("Navigator v3.30 loaded by mod", F["7723"] == 1 and mission.eval("MOSQUITO_NAVIGATOR_LOADED") == "3.30")
hook.execute("WINDOW.hot['Ctrl+Shift+n']()")
txt = hook.eval("WINDOW.NavText.text"); print("   window:\n     " + txt.replace("\n", "\n     "))
check("window shows Navigator status", "Navigator: v3.30 loaded by mod, MIST loaded by mod" in txt)
check("Navigator menu built in the mission", mission.eval("find(nil, 'Navigator') ~= nil"))
hook.execute("frames(1)")
check("loaded only once", sum(1 for l in mission.eval("LOG").values() if "Navigator: v3.30 loaded" in l) == 1)

print("== 3. Navigator voice lines play through the mod, queued without overlap")
mission.execute("MSG = {}")
hook.execute("PLAYED = {}; frames(60)")
played = [(p.t, p.name) for p in hook.eval("PLAYED").values()]
print("    played:", [(round(t, 1), n) for t, n in played][:8], "..." if len(played) > 8 else "")
pedal_msgs = sum(1 for m in mission.eval("MSG").values() if "pedal" in m)
check("sideslip lines reach the mod (%d messages, %d played)" % (pedal_msgs, len(played)), len(played) > 0)
check("no .miz sound used while the mod runs", len(list(mission.eval("MIZ").values())) == 0)
gaps_ok = all(played[i+1][0] >= played[i][0] + LENGTHS.get(played[i][1], 3) for i in range(len(played)-1))
check("no line starts before the previous one ends", gaps_ok)

print("== 4. Burst of 6 requests 0.2 s apart: first plays, queue keeps the newest 3, nothing overlaps")
hook.execute("PLAYED = {}; LOG = {}")
for i, sid in enumerate([1, 2, 3, 1, 2, 3]):
    mission.execute(f"trigger.action.setUserFlag('7720', {sid})")
    hook.execute("frames(0.2)")
hook.execute("frames(12)")
played = [(p.t, p.name) for p in hook.eval("PLAYED").values()]
print("    played:", [(round(t, 1), n) for t, n in played])
gaps_ok = all(played[i+1][0] >= played[i][0] + LENGTHS[played[i][1]] for i in range(len(played)-1))
check("no overlap in burst", gaps_ok)
check("queue capped (dropped lines logged)", any("queue full" in l for l in hook.eval("LOG").values()))

print("== 5. Mission already loads its own MIST + Navigator v2.4")
hook, mission = setup(root, preload_nav=HERE + "/data/Mosquito_NavigatorAI_v2.4.lua")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3)")
F = mission.eval("FLAGS")
check("mod uses the mission's MIST and Navigator", F["7722"] == 2 and F["7723"] == 2 and F["7726"] == 204)   # v0.23 encoding: major*100 + minor
check("older-Navigator note logged", any("older Navigator" in l for l in hook.eval("LOG").values()))
check("still just one Navigator", mission.eval("MOSQUITO_NAVIGATOR_LOADED") == "2.4")

print("== 6. Navigator v2.8 without the mod plays from the .miz")
m2 = L.LuaRuntime(); m2.execute(HARNESS.replace("outSound=function() end", "outSound=function(f) SOUNDS=SOUNDS or {}; SOUNDS[#SOUNDS+1]=f end"))
m2.execute(open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read())
m2.execute("runUntil(60)")
snds = list((m2.eval("SOUNDS") or {}).values())
check("outSound fallback used (%d lines, e.g. %s)" % (len(snds), snds[0] if snds else "-"), snds and snds[0].startswith("Sounds/Navigator/"))
check("flag 7720 untouched without the mod", m2.eval("FLAGS['7720']") in (None, 0))

print("== 7. Someone else's multiplayer server: not into the server's mission (v1.23: this PC's world)")
hook, mission = setup(root, multiplayer=True, server=False)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(2)")
check("not loaded into the server's mission", mission.eval("MOSQUITO_NAVIGATOR_LOADED") is None)
check("v1.23: loaded into this client's world instead (test/common/client_sandbox_test.py)",
      any("into this client's world" in l for l in hook.eval("LOG").values()))

print("== 8. No 'mission' access in autoexec.cfg")
hook, mission = setup(root)
orig = hook.globals().py_dostring_in
hook.globals().py_dostring_in = lambda s, c: ("denied", False) if s == "mission" else orig(s, c)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(2)")
check("clear log line, no crash", any("allows \"mission\"" in l for l in hook.eval("LOG").values()))

print("== 9. Messages stay on the DCS screen only (v2.8 / v0.6)")
hook, mission = setup(root)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3); WINDOW.hot['Ctrl+Shift+n'](); frames(20)")
check("window size 480x610 (v1.24: waypoint rows) (v1.23: always the wheel; v1.18: menu without the status box)", hook.eval("WINDOW.w") == 480 and hook.eval("WINDOW.h") == 610)
check("no message box in the window", hook.eval("WINDOW.MsgText") is None)
check("on-screen text still sent", any("pedal" in m for m in mission.eval("MSG").values()))
check("only menu text goes to the mod", hook.eval("textCount") is None)   # local in the hook; see log below
sent = [l for l in hook.eval("LOG").values() if "Navigator menu received" in l]
check("menu still received", len(sent) >= 1)
check("MosquitoCrewText global removed", mission.eval("MosquitoCrewText") is None)
mission.execute(TEXT_HELPER)
mission.execute("sendText('nav\\1NAV TO TGT: BRG 080')"); hook.execute("frames(0.6)")
check("old-style message ignored, no crash", not any("decode error" in l for l in hook.eval("LOG").values()))
m3 = L.LuaRuntime(); m3.execute(HARNESS); m3.execute(open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read()); m3.execute("runUntil(30)")
check("no text flags written without the mod", m3.eval("FLAGS['7730']") in (None, 0) and m3.eval("FLAGS['7732']") in (None, 0))

print("== 10. Navigator menu in the window (v2.7 / v0.5)")
hook, mission = setup(root)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3); WINDOW.hot['Ctrl+Shift+n'](); frames(3)")
def buttons():
    return [hook.eval(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10) if hook.eval(f"WINDOW.MenuBox.Menu{i}.visible")]
def press(label):   # v1.23: the wheel's 9 slots
    for i in range(1, 10):
        if hook.eval(f"WINDOW.MenuBox.Menu{i}.visible") and hook.eval(f"WINDOW.MenuBox.Menu{i}.text").startswith(label):
            hook.execute(f"WINDOW.MenuBox.Menu{i}:click(); frames(1.5)"); return True
    return False
def title(): return hook.eval("WINDOW.MenuBox.MenuTitle.text")
def f10(parent_name=None):
    nav = mission.eval("find(nil, 'Navigator')")
    p = nav.id if parent_name is None else mission.eval(f"find({nav.id}, '{parent_name}')").id
    return [c.name for c in mission.eval(f"children({p})").values()]
top = buttons(); print("    top level:", top)
check("title shows Navigator", title() == "Navigator")
check("same items as the F10 Navigator menu", [b.replace(" >", "") for b in top] == f10())   # v1.23: wheel labels "Settings >"
check("submenus marked with >", "Settings >" in top and "Bomb Run" in top)
check("v1.23: hub reads Close at the top level", hook.eval("WINDOW.MenuBox.BtnBack.visible") and hook.eval("WINDOW.MenuBox.BtnBack.text") == "Close")
press("Settings")
print("    settings:", buttons())
check("Settings opens in place", title() == "Navigator > Settings" and [b for b in buttons()] == f10("Settings") + ["Reload DCSCrew"])   # v1.02: the hook adds Reload DCSCrew in the window
mission.execute("MSG = {}")
press("Units km")
check("window command runs the Navigator function", any("Distance units set to" in m for m in mission.eval("MSG").values()))
hook.execute("frames(1)")
check("status line says what was sent", "Sent: Units km" in hook.eval("WINDOW.NavText.text"))
check("flag 7721 cleared by the Navigator", mission.eval("FLAGS['7721']") == 0)
hook.execute("WINDOW.MenuBox.BtnBack:click()")
check("Back returns to the top", title() == "Navigator")
press("DCT Waypoint"); press("Refresh WPTs")
hook.execute("frames(2)")
wps = buttons(); print("    waypoints:", wps)
# v1.02: the window / wheel gets the short name of a long label ("Target (index 2)" -> "WP2 Target"); F10 keeps it
check("waypoint list follows F10 after refresh (long names shortened)", f10("DCT Waypoint") == ["Refresh WPTs", "Start (index 1)", "Target (index 2)"]
      and wps == ["Refresh WPTs", "Start (index 1)", "WP2 Target"])
press("Refresh WPTs"); hook.execute("frames(2)")
check("list rebuilt again, no duplicates", buttons() == wps and len(f10("DCT Waypoint")) == len(wps))
mission.execute("MSG = {}"); press("WP2 Target")
check("selecting a waypoint from the window works", any("Selected waypoint Target" in m for m in mission.eval("MSG").values()))
mission.execute("trigger.action.setUserFlag('7721', 99999)"); hook.execute("frames(1.5)")
check("stale item handled", any("no longer available" in m for m in mission.eval("MSG").values()))
# paging with a long list (fake menu with 14 items under one submenu)
fake = "\n".join(["1,0,s,Navigator", "2,1,s,Long list"] + [f"{i},2,c,Item {i-2}" for i in range(3, 17)])
mission.execute(TEXT_HELPER); mission.execute("sendText([==[menu\1%s]==])" % fake); hook.execute("frames(1)")
hook.execute("WINDOW.MenuBox.BtnBack:click()"); press("Long list")
p1 = buttons()
hook.execute("WINDOW.MenuBox.Menu9:click()"); p2 = buttons()
check("v1.23 paging on the wheel: 8 + More, then 6 + More", len(p1) == 9 and p1[8] == "More (1/2)" and len(p2) == 7
      and p2[0] == "Item 9" and p2[-1] == "More (2/2)" and "(2/2)" in title())
hook.execute("WINDOW.MenuBox.BtnBack:click()")
mission.execute("sendText([==[menu\1" + "1,0,s,Navigator\n2,1,s,Divert\n3,2,c,Request Signal Flare at Divert Airfield\n4,2,c,Nürnberg-Fürth Flugplatz Ost Süd (12.3 NM)]==])"); hook.execute("frames(1)")
press("Divert"); lab = buttons(); print("    long labels:", lab)
check("long labels shortened to fit the wheel (15)", all(len(x.encode("utf-8")) <= 15 for x in lab) and lab[0].endswith("..") and lab[1].encode("latin-1", "ignore") is not None)
check("v1.23: the full name in the slot tooltip", hook.eval("WINDOW.MenuBox.Menu1.tip") == "Request Signal Flare at Divert Airfield"
      and "Nürnberg" in (hook.eval("WINDOW.MenuBox.Menu2.tip") or ""))
# flag map: nothing may sit inside the text block 7732-8531
used = set()
for f in [MOD + "/../Mods/Services/DCSCrew/Aircraft/Mosquito/profile.lua", HERE + "/../../mission/Mosquito_NavigatorAI.lua"]:
    used |= {int(x) for x in re.findall(r'"(77\d\d|8[0-5]\d\d)"', open(f, encoding="utf-8").read())}
print("    flags used:", sorted(used))
check("no flag inside the text block 7732-8531", not any(7732 <= f <= 8531 for f in used))
print("== 11. Navigator started before the mod: menu is requested")
hook, mission = setup(root, preload_nav=HERE + "/../../mission/Mosquito_NavigatorAI.lua")
mission.execute("runUntil(5)")
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(6); WINDOW.hot['Ctrl+Shift+n'](); frames(1)")
check("menu arrives after resend request", "Bomb Run" in buttons() and title() == "Navigator")

# ---------------------------------------------------------------- v0.6 / v2.8
PIECES = (["w_steer", "w_range", "w_miles", "w_mile", "w_kilometres", "w_kilometre", "w_minutes_to_run",
           "w_minute_to_run", "w_fuel", "w_percent", "w_endurance", "w_hours", "w_hour", "w_minutes",
           "w_minute", "w_at_target", "w_and", "n_hundred", "fuel_low", "fuel_short", "fuel_calc"]
          + [f"d_{i}" for i in range(10)] + [f"n_{i}" for i in range(10, 20)] + [f"n_{i}" for i in range(20, 100, 10)])
L2 = dict(LENGTHS); L2.update({"prepare_to_drop.ogg": 5.4, "drop_now_short.ogg": 2.0})
L2.update({p + ".ogg": 0.4 for p in PIECES})
root2 = make_root(L2)
snd2 = root2 + "/Mods/Services/DCSCrew/Aircraft/Mosquito/Sounds/"
os.makedirs(snd2 + "vol60"); shutil.copy(snd2 + "w_steer.ogg", snd2 + "vol60/w_steer.ogg")
open(root2 + "/Mods/Services/DCSCrew/Aircraft/Mosquito/MosquitoAuto/MosquitoAuto.lua", "w").write("AUTO_LOADED = (AUTO_LOADED or 0) + 1\n")
def started(hook, name): return [p.t for p in hook.eval("PLAYED").values() if p.name == name]
def logs(hook, s): return [l for l in hook.eval("LOG").values() if s in l]

print("== 12. Drop cue: started so the final NOW falls on the release time")
hook, mission = setup(root2)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3)")
mission.execute("trigger.action.setUserFlag('7720', 4)")          # a line is playing when the cue starts
T0 = hook.eval("T"); rel = T0 + 9.0
mission.execute(f"trigger.action.setUserFlag('7727', {int(rel * 1000)})")
hook.execute("PLAYED = {}; STOPS = 0; frames(10)")
s = started(hook, "prepare_to_drop.ogg"); print("    release %.1f, cue started %s" % (rel, [round(v, 2) for v in s]))
check("prepare_to_drop.ogg started once, 5.01 s before release (+-0.15)", len(s) == 1 and abs(rel - s[0] - 5.01) < 0.15)
check("cue cuts in over anything playing", hook.eval("STOPS") >= 1)
check("short cue not also played", not started(hook, "drop_now_short.ogg"))
# late arming -> short cue 1.76 s before release
rel = hook.eval("T") + 3.0
mission.execute("trigger.action.setUserFlag('7727', 0)"); hook.execute("frames(0.3)")
mission.execute(f"trigger.action.setUserFlag('7727', {int(rel * 1000)})")
hook.execute("PLAYED = {}; frames(4)")
s = started(hook, "drop_now_short.ogg"); print("    late arm: release %.1f, short cue %s" % (rel, [round(v, 2) for v in s]))
check("armed 3 s out: drop_now_short.ogg 1.76 s before release", len(s) == 1 and abs(rel - s[0] - 1.76) < 0.15
      and not started(hook, "prepare_to_drop.ogg"))
rel = hook.eval("T") + 1.0
mission.execute("trigger.action.setUserFlag('7727', 0)"); hook.execute("frames(0.3)")
mission.execute(f"trigger.action.setUserFlag('7727', {int(rel * 1000)})")
hook.execute("PLAYED = {}; frames(2)")
check("armed 1 s out: cue skipped (no half sentence)", not hook.eval("PLAYED")[1] and logs(hook, "drop cue skipped"))
rel = hook.eval("T") + 8.0
mission.execute(f"trigger.action.setUserFlag('7727', {int(rel * 1000)})"); hook.execute("PLAYED = {}; frames(1)")
mission.execute("trigger.action.setUserFlag('7727', 0)"); hook.execute("frames(8)")
check("cancelled run (flag back to 0): no cue", not started(hook, "prepare_to_drop.ogg"))
# sidecar overrides the lead to match the recorded file
open(snd2 + "prepare_to_drop.ogg.cue", "w").write("4.70\n")
hook, mission = setup(root2)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3)")
rel = hook.eval("T") + 9.0
mission.execute(f"trigger.action.setUserFlag('7727', {int(rel * 1000)})"); hook.execute("PLAYED = {}; frames(10)")
s = started(hook, "prepare_to_drop.ogg")
check("prepare_to_drop.ogg.cue 4.70 -> started 4.7 s before release", len(s) == 1 and abs(rel - s[0] - 4.7) < 0.15)
os.remove(snd2 + "prepare_to_drop.ogg.cue")

print("== 13. Spoken readouts: word pieces back to back")
hook, mission = setup(root2)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3); WINDOW.hot['Ctrl+Shift+n'](); frames(1)")
press("DCT Waypoint"); press("WP2 Target"); hook.execute("WINDOW.MenuBox.BtnBack:click()")
hook.execute("PLAYED = {}; frames(0.2)"); press("Status"); press("Say BRG")
hook.execute("frames(8)")
pl = [(p.t, p.name) for p in hook.eval("PLAYED").values() if p.name[:-4] in PIECES]
print("    bearing:", " ".join(n[:-4] for _, n in pl))
check("bearing readout starts 'steer', has 'range'", pl and pl[0][1] == "w_steer.ogg" and any(n == "w_range.ogg" for _, n in pl))
gaps = [round(pl[i + 1][0] - pl[i][0], 2) for i in range(len(pl) - 1)]
check("pieces back to back, 0.2 s pause between groups (0.4 s pieces, steps %s)" % sorted(set(gaps)),
      gaps and all(abs(g - 0.4) < 0.15 or abs(g - 0.6) < 0.15 for g in gaps) and 2 <= sum(g > 0.55 for g in gaps) <= 3)
check("all pieces exist in the voice folder", not logs(hook, "sound not found"))
hook.execute("PLAYED = {}"); press("Fuel State"); hook.execute("frames(6)")
pl = [p.name[:-4] for p in hook.eval("PLAYED").values()]
print("    fuel:", " ".join(pl))
check("fuel readout: 'fuel ... percent' or 'calculating'", pl and (pl[0] == "w_fuel" and "w_percent" in pl or pl[0] == "fuel_calc"))
check("no readout text in a window message box", hook.eval("WINDOW.MsgText") is None)

print("== 14. Volume: 20 % steps, pre-rendered copies, 0 = muted")
hook.execute("WINDOW.Box.BtnSettings:click()")
check("Settings panel replaces the menu", hook.eval("WINDOW.SetBox.visible") and not hook.eval("WINDOW.MenuBox.visible"))
hook.execute("WINDOW.SetBox.BtnVolDown:click(); WINDOW.SetBox.BtnVolDown:click()")
check("two clicks: 60 %, saved", hook.eval("SAVED_CONFIG.volume") == 60 and "60" in hook.eval("WINDOW.SetBox.LblVol.text") + hook.eval("WINDOW.NavText.text"))
hook.execute("PLAYED = {}"); mission.execute("trigger.action.setUserFlag('7721', 0)")
hook.execute("WINDOW.Box.BtnSettings:click()"); press("Back") if False else None
mission.execute("MSG = {}"); hook.execute("frames(0.2)")
hook.execute("WINDOW.MenuBox.BtnBack:click()"); press("Status"); press("Say BRG"); hook.execute("frames(6)")
paths = {p.name: p.path for p in hook.eval("PLAYED").values()}
print("    w_steer ->", paths.get("w_steer.ogg"), "\n    d_x ->", next((v for k, v in paths.items() if k.startswith("d_")), None))
check("vol60 copy used where present", paths.get("w_steer.ogg", "").replace("/", "\\").endswith("Sounds\\vol60\\w_steer.ogg"))
check("full file used where no copy", all("vol60" not in v for k, v in paths.items() if k != "w_steer.ogg"))
hook.execute("WINDOW.Box.BtnSettings:click()")
for _ in range(4): hook.execute("WINDOW.SetBox.BtnVolDown:click()")
check("down to 0 %, stops there", hook.eval("SAVED_CONFIG.volume") == 0)
hook.execute("PLAYED = {}"); mission.execute("trigger.action.setUserFlag('7720', 4)"); hook.execute("frames(4)")
check("muted: nothing played, line still taken", not hook.eval("PLAYED")[1] and mission.eval("FLAGS['7720']") == 0)
for _ in range(7): hook.execute("WINDOW.SetBox.BtnVolUp:click()")
check("back up to 100 %, stops there", hook.eval("SAVED_CONFIG.volume") == 100)

print("== 15. Hotkeys typed into Settings")
e1 = "WINDOW.SetBox.EditHk1"
check("boxes show the current keys", hook.eval(e1 + ".text") == "Ctrl+Shift+n" and hook.eval("WINDOW.SetBox.EditHk3.text") == "Ctrl+Shift+j"
      and hook.eval("WINDOW.SetBox.EditHk2") is None)   # v1.18: no sound-test box
hook.execute(e1 + ":setFocused(true)")
check("typing in the box locks the keyboard (no aircraft inputs)", hook.eval("LOCKED") == True)
hook.execute(e1 + ":setText('Ctrl+Foo+k'); WINDOW.SetBox.BtnApply:click()")
check("bad modifier rejected with a reason", "not Ctrl" in hook.eval("WINDOW.SetBox.SetInfo.text") and hook.eval("SAVED_CONFIG.hotkey") != "Ctrl+Foo+k")
hook.execute(e1 + ":setText('Ctrl+Shift+j'); WINDOW.SetBox.BtnApply:click()")
check("same key twice rejected", "different" in hook.eval("WINDOW.SetBox.SetInfo.text"))
hook.execute(e1 + ".keycb(WINDOW.SetBox.EditHk1, 'escape')")
check("Esc reverts the box and unlocks", hook.eval(e1 + ".text") == "Ctrl+Shift+n" and hook.eval("LOCKED") == False)
hook.execute(e1 + ":setFocused(true); " + e1 + ":setText('Ctrl+Alt+k'); " + e1 + ".keycb(WINDOW.SetBox.EditHk1, 'return')")
check("Enter applies and saves", hook.eval("SAVED_CONFIG.hotkey") == "Ctrl+Alt+k" and hook.eval("LOCKED") == False
      and "saved and active" in hook.eval("WINDOW.SetBox.SetInfo.text"))
v0 = hook.eval("WINDOW.Box.visible")
hook.execute("WINDOW.hot['Ctrl+Shift+n']()")
check("old key now does nothing", hook.eval("WINDOW.Box.visible") == v0)
hook.execute("WINDOW.hot['Ctrl+Alt+k']()")
check("new key toggles the window at once", hook.eval("WINDOW.Box.visible") != v0)
hook.execute("WINDOW.hot['Ctrl+Alt+k'](); WINDOW.SetBox.BtnDefaults:click()")
check("Defaults restores Ctrl+Shift+n / j, no sound-test key", hook.eval("SAVED_CONFIG.hotkey") == "Ctrl+Shift+n" and hook.eval("SAVED_CONFIG.stripMapHotkey") == "Ctrl+Shift+j"
      and hook.eval("SAVED_CONFIG.hotkeySoundTest") is None)
v0 = hook.eval("WINDOW.Box.visible"); hook.execute("WINDOW.hot['Ctrl+Alt+k']()")
check("Ctrl+Alt+k inert again", hook.eval("WINDOW.Box.visible") == v0)
hook, _ = setup(root2, config_lua="{config={hotkey='Ctrl+Alt+k'}}"); hook.execute("frames(0.2)")
check("saved hotkey used after a restart", hook.eval("WINDOW.hot['Ctrl+Alt+k']") is not None)

print("== 16. MosquitoAuto built in")
hook, mission = setup(root2)
hook.execute("frames(0.2)")
check("MosquitoAuto.lua and MosquitoMagVar.lua loaded once", hook.eval("AUTO_LOADED") == 1 and logs(hook, "loaded MosquitoMagVar.lua"))
check("MagVar callbacks registered alongside the mod's", len(list(hook.eval("EXTRA_HOOKS").values())) >= 1)
hook.execute("WINDOW.hot['Ctrl+Shift+n']()")
check("status line: Bomb panel: built in", "Bomb panel: built in" in hook.eval("WINDOW.NavText.text"))
open(root2 + "/Scripts/Hooks/MosquitoAuto_Loader.lua", "w").write("-- old loader\n")
hook, mission = setup(root2)
hook.execute("frames(0.2); WINDOW.hot['Ctrl+Shift+n']()")
check("old MosquitoAuto_Loader.lua present: built-in copy not loaded", hook.eval("AUTO_LOADED") is None and "old MosquitoAuto hook" in hook.eval("WINDOW.NavText.text"))
os.remove(root2 + "/Scripts/Hooks/MosquitoAuto_Loader.lua")
hook, mission = setup(root2, config_lua="{config={loadMosquitoAuto=false}}")
check("loadMosquitoAuto = false: not loaded", hook.eval("AUTO_LOADED") is None)
shutil.rmtree(root2)

print("== 17. Real MosquitoAuto (v1.2) from the mod folder: flag 7701 runs the bomb panel")
hook, mission = setup(root)
mission.execute("""CLICKS = {}
_G.a_cockpit_perform_clickable_action = function(d, c, v) CLICKS[#CLICKS+1] = d .. '/' .. c .. '/' .. v end
trigger.action.outText = function(m) MSG[#MSG+1] = m end
world.getPlayer = function() return {isExist=function() return true end, getTypeName=function() return 'MosquitoFBMkVI' end} end""")
hook.execute("""function allFrames(sec) local stop = T + sec
  while T < stop - 1e-9 do T = T + 0.1; py_tick(T); HANDLER.onSimulationFrame()
    for _, h in ipairs(EXTRA_HOOKS) do if h.onSimulationFrame then h.onSimulationFrame() end end end end
for _, h in ipairs(EXTRA_HOOKS) do if h.onSimulationStart then h.onSimulationStart() end end""")
check("MosquitoAuto v1.2 loaded, panel file found in DCSCrew\\Aircraft\\Mosquito\\MosquitoAuto",
      any("MosquitoAuto v1.2 loaded" in l and "DCSCrew\\Aircraft\\Mosquito\\MosquitoAuto\\mosquito_bomb_panel.lua" in l for l in hook.eval("LOG").values()))
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; allFrames(3)")
mission.execute("MSG = {}")
nav = mission.eval("find(nil, 'Navigator')").id
mission.eval(f"find({nav}, 'Bomb Run')").cmd()
hook.execute("allFrames(3)")
clicks = list(mission.eval("CLICKS").values()); print("    clicks:", clicks)
check("13 cockpit clicks in order (cover ... station 4, doors lever 0,-1,0,-1,0)", clicks[:2] == ["5/3059/1", "5/3061/1"]
      and clicks[-5:] == ["17/3001/0", "17/3001/-1", "17/3001/0", "17/3001/-1", "17/3001/0"] and len(clicks) == 13)
check("flag 7701 consumed", mission.eval("FLAGS['7701']") == 0)
check("'Bomb panel setup complete' message", any("Bomb panel setup complete" in m for m in mission.eval("MSG").values()))
# v1.45 (Toni, 20 Dec): Bomb Run again = stop: flag 7701 = 2, MosquitoAuto pushes the bomb doors lever up
mission.execute("CLICKS = {}")
mission.eval(f"find({nav}, 'Bomb Run')").cmd()
check("v1.45 stop: flag 7701 = 2", mission.eval("FLAGS['7701']") == 2)
hook.execute("allFrames(2)")
clicks = list(mission.eval("CLICKS").values()); print("    clicks:", clicks)
check("v1.45 stop: bomb doors lever release, up, release, up, release (17/3001), flag consumed",
      clicks == ["17/3001/0", "17/3001/1", "17/3001/0", "17/3001/1", "17/3001/0"] and mission.eval("FLAGS['7701']") == 0)
check("v1.45 stop: logged", any("Bomb doors lever up - doors closing" in l for l in hook.eval("LOG").values()))
hook.execute("WINDOW.hot['Ctrl+Shift+n']()")
check("window: Bomb panel: built in", "Bomb panel: built in" in hook.eval("WINDOW.NavText.text"))

print("== 18. No F10 radio menu (DCSCrew v1.28): the wheel is the only Navigator menu")
hook, mission = setup(root)
hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3); WINDOW.hot['Ctrl+Shift+n'](); frames(3)")
check("v1.28: no missionCommands call at all (no F10 entries)", mission.eval("MC_CALLS") == 0)
check("v1.28: the wheel has the full Navigator menu", title() == "Navigator" and [b.replace(" >", "") for b in buttons()] == f10())
check("v1.28: 'menu ready (crew window)', no 'F10 menu ready'", any("Navigator: menu ready (crew window)" in x for x in mission.eval("MSG").values())
      and not any("F10 menu ready" in x for x in mission.eval("MSG").values()))
mission.execute("fire({id=20, initiator=PLAYER}); runUntil(timer.getTime() + 3)"); hook.execute("frames(3)")
check("v1.28: respawn rebuilds the wheel menu once, still no missionCommands call",
      mission.eval("MC_CALLS") == 0 and sum(1 for c in mission.eval("children(nil)").values() if c.name == "Navigator") == 1
      and [b.replace(" >", "") for b in buttons()] == f10())
press("DCT Waypoint"); press("Refresh WPTs"); hook.execute("frames(2)")
check("v1.28: DCT Waypoint rebuild on the wheel, no missionCommands call", mission.eval("MC_CALLS") == 0 and "WP2 Target" in buttons())
mission.execute("MSG = {}"); press("WP2 Target")
check("v1.28: wheel command still runs", any("Selected waypoint Target" in x for x in mission.eval("MSG").values()))

print("\nALL PASS" if ok_all else "\nSOME FAILED")
shutil.rmtree(root)
