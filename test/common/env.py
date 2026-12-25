# Shared stand-ins for the test/common tests of DCSCrew v1.00 (v1.02: widget kill, WINDOWS list).
# Offline only, not DCS: a temp "Saved Games\DCS" folder with the mod tree,
# lfs / DialogLoader / Skin / dxgui / tools / me_utilities stand-ins, a counting
# Export API, sound.playPreview, and a separate "mission" Lua state (the
# Mosquito test harness, no MIST) reached only through net.dostring_in.
# Derived from test/mosquito/crew_load_test.py; config files are real files here
# (tools.safeDoFile reads them, me_utilities.saveInFile writes them) so the
# migration from MosquitoCrewConfig.lua / HueyCrewConfig.lua can be tested.
import os, re, sys, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tree

TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
HOOK = open(tree.HOOK_PATH, encoding="utf-8").read()
HARNESS = open(os.path.join(TOP, "test", "mosquito", "harness.lua"), encoding="utf-8").read()
MIST_STUB = re.search(r'^mist=.*$', HARNESS, re.M).group(0)
HARNESS_NO_MIST = HARNESS.replace(MIST_STUB, "mist=nil")
NAV = os.path.join(TOP, "mission", "Mosquito_NavigatorAI.lua")
COPILOT = os.path.join(TOP, "mission", "Huey_CopilotAI.lua")

ok_all = True
def check(name, cond):
    global ok_all
    ok_all &= bool(cond)
    print(("PASS " if cond else "FAIL ") + name)

def done():
    print("\nALL PASS" if ok_all else "\nSOME FAILED")
    sys.exit(0 if ok_all else 1)


def make_root(aircraft=None, sounds=None, common_sounds=None, layout="services"):
    """Temp Saved Games\\DCS with Mods\\Services\\DCSCrew (Common + the given aircraft, empty Sounds).
    sounds = {"Mosquito": ["a.ogg", ...]}, common_sounds = ["b.ogg"] (stand-in files).
    layout="scripts": the old Scripts\\DCSCrew (v1.22 and older)."""
    root = tempfile.mkdtemp()
    for d in ["Scripts/Hooks", "Config", "Logs"]: os.makedirs(root + "/" + d)
    tree.install(root, aircraft, real_sounds=False, layout=layout)
    mod = root + "/" + "/".join(tree.LAYOUTS[layout])
    open(mod + "/Common/mist_4_5_127.lua", "w").write(
        MIST_STUB + "\nenv.info('Mist version 4.5.127 loaded.')\n")
    for a, names in (sounds or {}).items():
        for n in names: put(mod + "/Aircraft/" + a + "/Sounds/" + n, "x " + a)
    for n in (common_sounds or []): put(mod + "/Common/Sounds/" + n, "x common")
    # v1.40: the mission bridge reads autoexec.cfg when its agent doesn't answer - Toni's file (DCS 2.9.18+ lists)
    put(root + "/Config/autoexec.cfg", 'if not net then net = {} end\nnet.allow_unsafe_api = { "userhooks", }\n'
        'net.allow_dostring_in = { "server", }\n')
    return root


def put(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write(text)


MISSION_PATH = False     # v1.43: True = this test still runs the crew in the stand-in mission state

STANDINS = r'''
-- v1.43: the Sandbox path by default, as in DCS. A test not moved yet sets env.MISSION_PATH = True (the
-- test-only mission-state crew load; DCSCREW_DEFAULT_CREW_ENV = "mission", never set in DCS)
DCSCREW_DEFAULT_CREW_ENV = nil
LOG, PLAYED, CALLBACKS, SPAWNS = {}, {}, {}, {}
EXPORT_CALLS = {}
-- v1.24: no real programs from the offline hook (the helper start at DCS start-up); tests
-- that look at the commands set their own os.execute / io.popen (CMDS)
EXECS = {}
os.execute = function(c) EXECS[#EXECS+1] = c; return 0 end
local realopen = io.open
io.open = function(p, m) return realopen((p:gsub("\\", "/")), m) end
local realdofile = dofile
dofile = function(p) return realdofile((p:gsub("\\", "/"))) end
log = {INFO=1, ERROR=2, WARNING=3, write=function(_, _, m) LOG[#LOG+1] = m end}
net = {log=function(m) LOG[#LOG+1] = m end, dostring_in=function(s, c) return py_dostring_in(s, c) end}
T = 0; TYPE = nil
sound = {playPreview=function(p) PLAYED[#PLAYED+1] = {t=T, name=p:match("[^\\]+$"), path=p} end, stopPreview=function() end}
DCS = {getRealTime=function() return T end, getModelTime=function() return T end,
       getPlayerUnitType=function() return TYPE end,
       isMultiplayer=function() return false end, isServer=function() return false end,
       getCurrentMission=function() return {mission={theatre="Caucasus", date={Year=1944, Month=6}}} end,
       setUserCallbacks=function(h) CALLBACKS[#CALLBACKS+1] = h; if not HANDLER then HANDLER = h end end,
       lockKeyboardInput=function(k) LOCKED = true; LOCKED_KEYS = k end, unlockKeyboardInput=function() LOCKED = false end}
Input = {getDeviceKeys=function() return {"a", "b", "d", "s", "w", "q", "n", "Space"} end, getKeyboardDeviceName=function() return "Keyboard" end,
         getEnvTable=function() return {Actions={}} end, getUiLayerCommandKeyboardKeys=function() return {} end}
-- every Export call is counted (cockpit reads); plausible values
local function count(name) EXPORT_CALLS[name] = (EXPORT_CALLS[name] or 0) + 1 end
local device = setmetatable({}, {__index=function(_, k) return function() count("device:" .. k); return 0 end end})
local values = {
  LoGetSelfData=function() return {Heading=1.5, LatLongAlt={Lat=42, Long=41, Alt=1000}, Name=TYPE, Flags={Born=true}} end,
  GetDevice=function() return device end,
  LoIsOwnshipExportAllowed=function() return true end,
}
Export = setmetatable({}, {__index=function(_, k)
  return function(...) count(k); local f = values[k]; if f then return f(...) end; return 0 end end})
function exportCalls() local n = 0; for _, v in pairs(EXPORT_CALLS) do n = n + v end; return n end
local lfs = {writedir=function() return WD end,
  attributes=function(p, k)
    -- v1.36: real mtimes only for paths containing MTIME_FOR (a test sets it, e.g. "helper_alive")
    if k == "modification" and MTIME_FOR and p:find(MTIME_FOR, 1, true) then return py_mtime(p) end
    local m = py_isdir(p) and "directory" or (py_isfile(p) and "file" or nil)
    if not m then return nil end; if k then return m end; return {mode=m} end,
  dir=function(p) local t = py_list(p); local i = 0; return function() i = i + 1; return t[i] end end,
  mkdir=function(p) return py_mkdir(p) end}
local function widget(spec)
  local w = {visible=not (spec.params and spec.params.visible == false), text=spec.params and spec.params.text or "", hot={}, x=0, y=0, w=0, h=0}
  local bb = spec.params and spec.params.bounds
  if bb then w.x, w.y, w.w, w.h = bb.x or 0, bb.y or 0, bb.w or 0, bb.h or 0 end
  for _, f in ipairs{"setHasCursor"} do w[f] = function() end end
  function w:addPositionCallback(f) self.poscb = f end                       -- v1.28: a test can drag (drag(w, x, y))
  function w:setPosition(x, y) self.x, self.y = x, y end
  function w:getPosition() return self.x, self.y end
  function w:setSkin(s) self.skin = s end
  function w:setVisible(v) self.visible = v end
  function w:addMouseUpCallback(f) self.cb = f end
  function w:addMouseEnterCallback(f) self.entercb = f end                    -- v1.40: the wheel's mouse hover
  function w:addMouseLeaveCallback(f) self.leavecb = f end
  function w:enter() if self.entercb then self.entercb(self) end end
  function w:leave() if self.leavecb then self.leavecb(self) end end
  function w:click() if self.cb then self.cb(self) end end
  function w:addFocusCallback(f) self.focuscb = f end
  function w:addKeyDownCallback(f) self.keycb = f end
  function w:getFocused() return self.focused == true end
  function w:setFocused(v) self.focused = v; if self.focuscb then self.focuscb(self) end end
  function w:getText() return self.text end
  function w:setText(t) self.text = t end
  function w:setTooltipText(t) self.tip = t end
  function w:getSkin() return "default" end
  function w:addHotKeyCallback(k, f) self.hot[k] = f end
  function w:removeHotKeyCallback(k) self.hot[k] = nil end
  function w:kill() self.killed = true; self.visible = false; KILLED = (KILLED or 0) + 1 end   -- v1.02 (reload)
  function w:getBounds() return self.x, self.y, self.w, self.h end
  function w:setBounds(x, y, ww, hh) self.x, self.y, self.w, self.h = x, y, ww, hh end
  function w:getSize() return self.w, self.h end
  for name, c in pairs(spec.children or {}) do w[name] = widget(c) end
  return w
end
package.preload["lfs"] = function() return lfs end
package.preload["DialogLoader"] = function() return {spawnDialogFromFile=function(p)
  SPAWNS[#SPAWNS+1] = p
  local env = {}; local f = assert(loadfile((p:gsub("\\", "/")))); setfenv(f, env); f()
  local w = widget(env.dialog)
  if p:find("CrewWindow") then WINDOW = w; WINDOWS = WINDOWS or {}; WINDOWS[#WINDOWS+1] = w end   -- v1.02: all of them (reload test)
  if p:find("StripMapWindow") then SMWINDOW = w end   -- v1.20: the strip-map window
  if p:find("ClockWindow") then CLKWINDOW = w end     -- v1.28: the strip map's clock window
  return w end} end
package.preload["Skin"] = function() return {windowSkinChatMin=function() return "hidden" end} end
package.preload["dxgui"] = function() return {GetScreenSize=function() return 1920, 1080 end} end
package.preload["tools"] = function() return {safeDoFile=function(p)
  local f = loadfile((p:gsub("\\", "/"))); if not f then return nil end
  local env = {}; setfenv(f, env); local ok = pcall(f); if not ok then return nil end; return env end} end
local function ser(v, ind)
  if type(v) == "string" then return string.format("%q", v) end
  if type(v) ~= "table" then return tostring(v) end
  local keys = {}
  for k in pairs(v) do keys[#keys+1] = k end
  table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
  local out = {}
  for _, k in ipairs(keys) do
    local key = type(k) == "string" and k:match("^[%a_][%w_]*$") and k or ("[" .. ser(k) .. "]")
    out[#out+1] = ind .. "  " .. key .. " = " .. ser(v[k], ind .. "  ")
  end
  return "{\n" .. table.concat(out, ",\n") .. "\n" .. ind .. "}"
end
package.preload["me_utilities"] = function() return {saveInFile=function(t, name, p)
  SAVED_CONFIG = t; SAVES = (SAVES or 0) + 1
  local fh = io.open(p, "w"); fh:write(name .. " = " .. ser(t, "") .. "\n"); fh:close() end} end
function frames(sec) local stop = T + sec; while T < stop - 1e-9 do T = T + 0.1; py_tick(T); HANDLER.onSimulationFrame() end end
function logs(s) local n = 0; for _, l in ipairs(LOG) do if l:find(s, 1, true) then n = n + 1 end end; return n end
'''


class Env:
    """One DCS session: hook state + mission state."""
    def __init__(self, root, run_hook=True):
        self.root = root
        self.mission_calls = []          # code sent to net.dostring_in("mission")
        m = self.mission = L.LuaRuntime(unpack_returned_tuples=True)
        m.execute(HARNESS_NO_MIST)
        m.execute("OUT = {}; trigger.action.outText = function(t, s) OUT[#OUT+1] = t end")
        m.globals().py_read = lambda p: open(p.replace("\\", "/"), encoding="utf-8").read()
        m.execute("function dofile(p) return assert(loadstring(py_read(p), '@' .. p))() end\n"
                  "function a_do_script(s) return assert(loadstring(s))() end")
        h = self.hook = L.LuaRuntime(unpack_returned_tuples=True)
        g = h.globals()
        g.py_isfile = lambda p: os.path.isfile(p.replace("\\", "/"))
        g.py_mtime = lambda p: (lambda q: os.path.getmtime(q) if os.path.isfile(q) else None)(p.replace("\\", "/"))
        g.py_isdir = lambda p: os.path.isdir(p.replace("\\", "/"))
        g.py_list = lambda p: h.table_from(sorted(os.listdir(p.replace("\\", "/"))))
        g.py_mkdir = lambda p: (os.makedirs(p.replace("\\", "/"), exist_ok=True), True)[1]
        g.py_dostring_in = self._dostring_in
        g.py_tick = lambda t: m.execute(f"runUntil({t})")
        g.WD = root + "/"
        h.execute(STANDINS)
        if MISSION_PATH: h.execute('DCSCREW_DEFAULT_CREW_ENV = "mission"')   # v1.43: a test not moved yet
        if run_hook: self.load_hook()

    def load_hook(self):
        self.hook.execute(HOOK)

    def _dostring_in(self, state, code):
        if state not in ("server", "mission"): return ("", False)
        if state == "mission": self.mission_calls.append(code)
        try:
            r = self.mission.execute(code); return ("" if r is None else str(r), True)
        except Exception as e:
            return (str(e), False)

    # helpers
    def run(self, code): return self.hook.execute(code)
    def ev(self, code): return self.hook.eval(code)
    def frames(self, sec): self.hook.execute(f"frames({sec})")
    def log(self): return list(self.hook.eval("LOG").values())
    def logs(self, s): return [l for l in self.log() if s in l]
    def out(self): return list(self.mission.eval("OUT").values())
    def played(self): return [(p.t, p.name, p.path) for p in self.hook.eval("PLAYED").values()]
    def window(self): return self.hook.eval("WINDOW")
    def hot(self): w = self.window(); return dict(w.hot) if w else {}
    def press(self, key): self.hook.execute(f"WINDOW.hot['{key}']()")
    def text(self): return self.hook.eval("WINDOW.NavText.text")
    # v1.18: NavText only shows with Options; v1.35: in the LESS (wheel-only) view the bar is hidden too
    def shown(self): return bool(self.hook.eval("WINDOW.Box.visible") or self.hook.eval("WINDOW.MenuBox.visible"))
    def export_calls(self): return self.hook.eval("exportCalls()")
    def crew_loads(self):
        """v1.43: crew scripts loaded - into this PC's world (Sandbox, as in DCS) or sent to the mission state"""
        return len(self.logs("into this client's world")) + len(self.scripts_sent())

    def scripts_sent(self): return [c for c in self.mission_calls if "a_do_script" in c]
    def config_file(self):
        p = self.root + "/Config/DCSCrewConfig.lua"
        return open(p, encoding="utf-8").read() if os.path.isfile(p) else None
