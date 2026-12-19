# Offline test for mod/Scripts/Hooks/HueyCrew_hook.lua (v0.2+; v0.6 window layout: Flag test / Own a/c on the Settings panel).
# Stand-ins: lfs over a temp "Saved Games\DCS" folder, DialogLoader that
# builds widgets from the real .dlg, sound.playPreview, a separate "server"
# Lua state reached only through net.dostring_in (flags only), Export API.
import os, shutil, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "..", "..", "mod", "Scripts")
root = tempfile.mkdtemp()
wd = root + "/"
os.makedirs(root + "/Scripts/Hooks"); os.makedirs(root + "/Config"); os.makedirs(root + "/Logs")
import sys as _s; _s.path.insert(0, os.path.join(HERE, "..", "common")); import tree as _tree; _tree.install(root, ["OH-6A"], real_sounds=False)   # only the 4 stand-ins below
for n in ["fuel_low.ogg", "alt_on.ogg", "greeting.ogg", "Turn Left for Track.ogg", "notes.txt"]:
    open(root + "/Mods/Services/DCSCrew/Aircraft/OH-6A/Sounds/" + n, "w").write("x")

def winpath(p): return p.replace("\\", "/")

lua = L.LuaRuntime(unpack_returned_tuples=True)
server = L.LuaRuntime(unpack_returned_tuples=True)
server.execute("FLAGS={}; trigger={misc={getUserFlag=function(f) return FLAGS[tostring(f)] or 0 end},"
               "action={setUserFlag=function(f,v) FLAGS[tostring(f)]=v end}}")
def dostring_in(state, code):
    if state != "server": return ("", False)
    try:
        r = server.execute(code)
        return ("" if r is None else str(r), True)
    except Exception as e:
        return (str(e), False)

g = lua.globals()
g.py_isfile = lambda p: os.path.isfile(winpath(p))
g.py_isdir = lambda p: os.path.isdir(winpath(p))
g.py_list = lambda p: lua.table_from(sorted(os.listdir(winpath(p))))
g.py_dostring_in = dostring_in
g.WD = wd
lua.execute(r'''
LOG, PLAYED, STOPS = {}, {}, 0
local realopen = io.open
io.open = function(p, m) return realopen((p:gsub("\\", "/")), m) end
local realdofile = dofile
log = {INFO=1, ERROR=2, write=function(_, _, m) LOG[#LOG+1] = m end}
DCSCREW_DEFAULT_CREW_ENV = "mission"   -- v1.38 f: Auto = Sandbox in DCS; these tests stay on the mission state
net = {log=function(m) LOG[#LOG+1] = m end,
       dostring_in=function(s, c) return py_dostring_in(s, c) end}
sound = {playPreview=function(p) PLAYED[#PLAYED+1] = p end, stopPreview=function() STOPS = STOPS + 1 end}
TYPE = nil; T = 0
DCS = {getRealTime=function() return T end, getPlayerUnitType=function() return TYPE end,
       setUserCallbacks=function(h) HANDLER = h end}
Export = {LoIsOwnshipExportAllowed=function() return true end,
          LoGetSelfData=function() return {Heading=math.rad(95), LatLongAlt={Lat=49.25, Long=-0.5}, Flags={Born=true}} end,
          LoGetMagneticYaw=function() return math.rad(105) end,
          LoGetIndicatedAirSpeed=function() return 100 end,
          LoGetAltitudeAboveSeaLevel=function() return 1524 end}
local lfs = {writedir=function() return WD end,
  attributes=function(p, k)
    local m = py_isdir(p) and "directory" or (py_isfile(p) and "file" or nil)
    if not m then return nil end
    if k then return m end
    return {mode=m}
  end,
  dir=function(p) local t = py_list(p); local i = 0; return function() i = i + 1; return t[i] end end}
-- widget stand-in
local function widget(spec)
  local w = {spec=spec, visible=spec.params and spec.params.visible ~= false, text=spec.params and spec.params.text or "",
             hot={}, x=0, y=0}
  local b = spec.params and spec.params.bounds; if b and b[1] then b = b[1] end
  w.w, w.h = b and b.w or 0, b and b.h or 0
  if spec.type == "Window" then w.w, w.h = 0, 0 end  -- worst case: DCS ignores the .dlg size
  function w:setVisible(v) self.visible = v end
  function w:setText(t) self.text = t end
  function w:getSkin() return "default" end
  function w:setSkin(s) self.skin = s end
  function w:setHasCursor(c) self.cursor = c end
  function w:addMouseUpCallback(f) self.click = f end
  function w:addFocusCallback(f) self.focuscb = f end
  function w:addKeyDownCallback(f) self.keycb = f end
  function w:getFocused() return self.focused == true end
  function w:setFocused(v) self.focused = v; if self.focuscb then self.focuscb(self) end end
  function w:getText() return self.text end
  function w:addHotKeyCallback(k, f) self.hot[k] = f end
  function w:addPositionCallback(f) self.poscb = f end
  function w:getBounds() return self.x, self.y, self.w, self.h end
  function w:setBounds(x, y, ww, hh) self.x, self.y, self.w, self.h = x, y, ww, hh end
  function w:getPosition() return self.x, self.y end
  function w:setPosition(x, y) self.x, self.y = x, y end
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
package.preload["tools"] = function() return {safeDoFile=function(p)
  local f = loadfile((p:gsub("\\", "/"))); if not f then return nil end
  local env = {}; setfenv(f, env); f(); return env end} end
package.preload["me_utilities"] = function() return {saveInFile=function(t, name, p)
  local fh = io.open(p, "w"); fh:write(name .. " = {hotkey=" .. string.format("%q", t.hotkey) .. "}\n"); fh:close()
  SAVED = (SAVED or 0) + 1 end} end
function frames(sec) local stop = T + sec; while T < stop do T = T + 0.1; HANDLER.onSimulationFrame() end end
''')
lua.execute(open(MOD + "/Hooks/DCSCrew_hook.lua", encoding="utf-8").read())
ok = True
def check(name, cond):
    global ok; ok &= bool(cond); print(("PASS " if cond else "FAIL ") + name)

check("hook registered callbacks", g.HANDLER is not None)
lua.execute("frames(4)")
W = g.WINDOW
check("window created from .dlg", W is not None)
check("window starts hidden", W.skin == "hidden" and not W.NavText.visible)
check("hotkey Ctrl+Shift+n registered", W.hot["Ctrl+Shift+n"] is not None)
check("config file written", os.path.isfile(root + "/Config/DCSCrewConfig.lua"))
# hotkey shows window
lua.execute("WINDOW.hot['Ctrl+Shift+n']()")
check("hotkey opens window (v1.18: on the menu, status box hidden)", W.skin == "default" and W.Box.visible and not W.NavText.visible and W.cursor and W.visible)
check("window 480x610 (v1.24: waypoint rows) on the menu (v1.23: always the wheel, no status box; 306 with Options)", W.w == 480 and W.h == 610)
check("hotkey press logged", any("pressed (toggle)" in l for l in g.LOG.values()))
print("   window text:\n     " + W.NavText.text.replace("\n", "\n     "))
check("4 sound files found (.txt ignored)", "Sounds: 4 " in W.NavText.text)
check("window shows Copilot status and Mag var (no bomb panel)", "Copilot: not loaded yet" in W.NavText.text
      and "Mag var: error" in W.NavText.text and "Bomb panel" not in W.NavText.text)
_L = list(g.LOG.values())
check("missing modules logged, hook keeps running (MagVar, strip map, radio, crew calls, RefAlt)",
      any(l.startswith("OH6MagVar hook: failed") for l in _L) and any("strip map load error" in l for l in _L)
      and any("radio load error" in l and "OH6Radios.lua" in l for l in _L)
      and any("crew calls load error" in l and "CrewCalls.lua" in l for l in _L) and any("RefAlt load error" in l for l in _L))
check("no removed modules loaded (MosquitoAuto, R1155, Tanks); the missing autopilot logged",
      not any(x in l for l in _L for x in ["MosquitoAuto", "R1155", "Tanks"])
      and any("AltHold load error" in l and "OH-6A" in l for l in _L))
check("hook v1.38, log names the Copilot window", "DCSCrew hook v1.38 loaded" in _L and any("Copilot window created" in l for l in _L))
# v1.18: no Sound test / Stop buttons, no sound-test hotkey
check("no Sound test / Stop buttons, Ctrl+Shift+m not bound", W.Box.BtnSoundTest is None and W.Box.BtnStop is None and W.hot["Ctrl+Shift+m"] is None)
# enter the Huey -> greeting
lua.execute("HANDLER.onMissionLoadEnd(); TYPE='OH-6A'; frames(1.5)")
played = list(g.PLAYED.values())
check("greeting.ogg on entering the OH-6A, from the Saved Games path", played[-1].endswith("greeting.ogg") and "Mods\\Services\\DCSCrew\\Aircraft\\OH-6A\\Sounds\\" in played[-1])
check("window shows Huey detected", "(OH-6)" in W.NavText.text)
# flag bridge from a mission script (separate state)
server.execute("trigger.action.setUserFlag('10720', 2)")
lua.execute("frames(4)")
played = list(g.PLAYED.values())
check("flag 10720=2 plays Turn Left for Track.ogg", played[-1].endswith("Turn Left for Track.ogg"))
check("flag cleared after playing", server.eval("FLAGS['10720']") == 0)
server.execute("trigger.action.setUserFlag('10720', 6)")
lua.execute("frames(4)")
check("flag 10720=6 plays alt_on.ogg", list(g.PLAYED.values())[-1].endswith("alt_on.ogg"))
server.execute("trigger.action.setUserFlag('10720', 3)")   # file not installed
lua.execute("frames(4)")
check("missing file logged, no crash", any("sound not found" in l for l in g.LOG.values()))
lua.execute("WINDOW.SetBox.BtnBridge.click(); frames(4)")
check("Flag test button round trip -> sound 26 fuel_low.ogg", list(g.PLAYED.values())[-1].endswith("fuel_low.ogg")
      and any("flag 10720 = 26 -> fuel_low.ogg" in l for l in g.LOG.values()))
lua.execute("WINDOW.SetBox.BtnOwnship.click()")
print("   " + W.NavText.text.split("\n")[-2] + " " + W.NavText.text.split("\n")[-1].strip())
check("own-aircraft readout", "HDG 095°T" in W.NavText.text and "105°M" in W.NavText.text and "5000 ft" in W.NavText.text)
# drag window off-screen -> clamped
lua.execute("WINDOW:setPosition(5000, -50); WINDOW.poscb(WINDOW)")
check("window kept on screen", W.x == 1920 - 480 and W.y == 0)
lua.execute("WINDOW.Box.BtnClose.click()")
check("Close hides window", W.skin == "hidden")
lua.execute("WINDOW:setPosition(-900, 3000); WINDOW.hot['Ctrl+Shift+n']()")
check("reopened on screen", 0 <= W.x <= 1920-480 and 0 <= W.y <= 1080-306 and W.skin == "default")
lua.execute("WINDOW.hot['Ctrl+Shift+n']()")
check("hotkey hides again", W.skin == "hidden")
# leave aircraft / mission end
lua.execute("TYPE='Spitfire'; frames(1.5); HANDLER.onSimulationStop()")
check("stop sound on mission end", g.STOPS > 0)
# no server access -> warns once, no crash
g.py_dostring_in = lambda s, c: ("access denied", False)
lua.execute("HANDLER.onMissionLoadEnd(); frames(3)")
warn = [l for l in g.LOG.values() if "dostring_in('server')" in l]
check("no 'server' access logs one warning", len(warn) == 1)
print("\nLOG:"); [print("  " + l) for l in g.LOG.values()]
# missing .dlg -> logged, hook still runs
lua2 = None
os.remove(root + "/Mods/Services/DCSCrew/Common/CrewWindow.dlg")
lua.execute("WINDOW=nil; LOG={}")
lua.execute(open(MOD + "/Hooks/DCSCrew_hook.lua", encoding="utf-8").read())
lua.execute("frames(4)")
check("missing .dlg logged, no crash", any("window layout not found" in l for l in g.LOG.values()))
print("\nALL PASS" if ok else "\nSOME FAILED")
shutil.rmtree(root)
