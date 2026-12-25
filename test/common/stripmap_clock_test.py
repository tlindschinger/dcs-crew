# DCSCrew v1.24 offline test: the strip map's elapsed-time clock (StripMapClock.lua) and the
# StripMap helper start at DCS start-up (HelperStart.lua).
#   1. v1.28: the clock is its own window (ClockWindow.dlg, 424 x 186), shown at mission load without the
#      strip map (stripMapClockShow default shown), just below the strip map; face + hands at 0:00
#   2. knob: reset -> running -> stopped -> reset, each press logged; readout m:ss, hands follow
#   3. DCS model time: the clock stops while the sim is paused (model time frozen)
#   4. a hand picture is set only when its position changes (not every frame)
#   5. hours: h:mm:ss, the minute hand turns once an hour
#   6. clock key: none by default; set on the Special page (stripMapClockKey) -> bound, press logged
#      with the key; a key already used by DCSCrew refused; "none" unbinds it
#   7. shown / hidden from the Special page (stripMapClockShow): the clock window hides, the strip map
#      stays 424 x 758; Show/Hide Stopwatch (strip map row 2) shows it and sends the change to the page;
#      the clock window's Hide; it keeps running while hidden and while the strip map is hidden
#   7b. v1.28: dragged: kept on the screen, saved (stripMapClockPosition); a saved place off the screen
#      is pulled back; default beside the strip map when there is no room below it
#   7c. v1.29: arrow on the face (lower right, clear of the knob) hides / shows the text panel: 164 x 186,
#      left edge kept, re-clamped, saved (stripMapClockPanel) and logged; text boxes at 30 % background
#   8. mission stop resets the clock and hides its window (the setting stays); the next mission shows it
#   9. the pictures: 1 face + 60 minute + 60 seconds hand PNGs, 160 px, made by Clock/make_clock.py
#  10. helper started at DCS start (bundled pythonw + StripMap helper.pyw, start "" /MIN, v1.29: no /B), once;
#      v1.25: also when the running helper (heartbeat "<pid> <time> v<ver>") is older;
#      not when a helper's heartbeat is fresh, not without the bundled Python, not after a reload
#  10b. v1.36: a dead helper (stale heartbeat) is started again at mission load (onMissionLoadBegin) and at
#      mission stop (onSimulationStop), logged "at mission load" / "at mission stop" with the result; a fresh
#      heartbeat: not; HelperStart ctx.why in its log lines (nil = "at DCS start" as before)
# Stand-ins only (test/common/env.py), not DCS: how DCS draws the layered PNGs is ASSUMED.
import os, re, struct, time
from env import make_root, Env, check, done, put

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
CLOCK = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "Clock")
C = "CLKWINDOW.ClockBox."
PAGE = '''PAGEV, SETS = {}, {}
package.loaded["Options.Data"] = { getPlugin = function(p, k) return PAGEV[k] end,
  setPlugin = function(p, k, v) SETS[#SETS+1] = k; PAGEV[k] = v end, saveChanges = function() end }'''


def new_env(page=False):
    e = Env(make_root())
    e.run('''CMDS = {}
os.execute = function(c) CMDS[#CMDS+1] = c; return nil end
io.popen = function(c) CMDS[#CMDS+1] = c; return nil end''')
    if page: e.run(PAGE)
    e.frames(2)
    e.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); e.frames(2)
    return e


def pic(e, w):
    f = e.ev(f"(function() local s = {C}{w}.skin; s = type(s) == 'table' and s.skinData.states.released[1];"
             " return s and s.picture and s.picture.file or '' end)()")
    return os.path.basename(f.replace("\\", "/"))


def read(e): return e.ev(C + "ClockRead.text")
def knob(e): e.run(C + "ClockKnob:click()"); e.frames(0.1)
def size(e, w="SMWINDOW"): return tuple(e.ev("{" + w + ":getBounds()}").values())[2:]
def at(e, w="CLKWINDOW"): return tuple(e.ev("{" + w + ":getBounds()}").values())[:2]
def cvis(e): return e.ev("CLKWINDOW ~= nil and CLKWINDOW.visible") is True


print("== 1. Clock window, 0:00")
e0 = Env(make_root()); e0.frames(2)
check("before a mission: no clock window", e0.ev("CLKWINDOW") is None)
e = new_env()
check("mission loaded: clock window shown without the strip map (default shown), logged",
      cvis(e) and e.ev("SMWINDOW") is None and e.logs("strip map: clock window shown at 600, 820"))
check("clock window 424 x 186, just below the strip map's default place (600, 60 + 758 + 2)",
      size(e, "CLKWINDOW") == (424, 186) and at(e) == (600, 820))
check("ClockWindow.dlg spawned once", sum(1 for v in e.ev("SPAWNS").values() if "ClockWindow" in v) == 1)
e.press("Ctrl+Shift+j"); e.frames(0.5)
check("strip map window 424 x 758 (no clock strip), no ClockBox in it",
      size(e) == (424, 758) and e.ev("SMWINDOW.ClockBox") is None)
check("face and hands at 0:00", (pic(e, "ClockFace"), pic(e, "ClockMin"), pic(e, "ClockSec"))
      == ("clock_face.png", "clock_min_00.png", "clock_sec_00.png"))
check("readout 0:00, Reset - knob: start", read(e) == "0:00" and e.ev(C + "ClockState.text") == "Reset - knob: start")
hint = e.ev(C + "ClockHint.text").split("\n")
check("hint: 4 short lines (fit 248 px), key none", len(hint) == 4 and all(len(l) <= 34 for l in hint) and "Key: none" in hint[1])

print("== 2. Knob: start, stop, reset")
knob(e)
check("press 1: running, logged", e.ev(C + "ClockState.text") == "Running - knob: stop"
      and e.logs("strip map clock: running (knob), elapsed 0:00"))
e.frames(65)
check("after 65 s: 1:05, minute hand 01, seconds hand 05", read(e) == "1:05" and pic(e, "ClockMin") == "clock_min_01.png"
      and pic(e, "ClockSec") == "clock_sec_05.png")
knob(e)
r = read(e)
check("press 2: stopped, logged with the time", e.ev(C + "ClockState.text") == "Stopped - knob: reset"
      and e.logs("strip map clock: stopped (knob), elapsed 1:05"))
e.frames(10)
check("stopped: the time stays", read(e) == r)
knob(e)
check("press 3: reset to 0:00, hands back", read(e) == "0:00" and pic(e, "ClockSec") == "clock_sec_00.png"
      and e.logs("strip map clock: reset (knob), elapsed 0:00"))

print("== 3. DCS model time: stops while paused")
e.run("MT = 1000; DCS.getModelTime = function() return MT end")
knob(e); e.run("MT = MT + 20"); e.frames(1)
check("20 s model time: 0:20", read(e) == "0:20")
e.frames(30)                                  # real time runs, model time frozen (paused)
check("paused 30 s (model time frozen): still 0:20", read(e) == "0:20")
e.run("MT = MT + 40"); e.frames(0.2)
check("unpaused, 40 s more: 1:00", read(e) == "1:00" and pic(e, "ClockMin") == "clock_min_01.png")

print("== 4. Pictures set only when a hand moves")
e.run(f'''SKINS = 0
for _, n in ipairs({{"ClockFace", "ClockMin", "ClockSec"}}) do
  local w = {C[:-1]}[n]; local f = w.setSkin
  w.setSkin = function(self, s) SKINS = SKINS + 1; return f(self, s) end
end''')
e.frames(3)                                   # 30 frames, model time frozen
check("30 frames, no hand moved: no picture set", e.ev("SKINS") == 0)
e.run("MT = MT + 1"); e.frames(0.1)
check("one second: only the seconds hand set (1 picture)", e.ev("SKINS") == 1 and pic(e, "ClockSec") == "clock_sec_01.png")
e.run("MT = MT + 59"); e.frames(0.1)
check("next minute: seconds + minute hand (2 more)", e.ev("SKINS") == 3 and pic(e, "ClockMin") == "clock_min_02.png")

print("== 5. Hours")
e.run("MT = MT + 3600 + 5 * 60"); e.frames(0.1)
check("1:07:00, minute hand at 07 (one turn an hour)", read(e) == "1:07:00" and pic(e, "ClockMin") == "clock_min_07.png")
knob(e); knob(e)

print("== 6. Clock key (Special page, default none)")
e6 = new_env(page=True)
check("default: no clock key in the hotkeys", "smclock" not in str(e6.logs("hotkeys:")) and e6.ev("SAVED_CONFIG.stripMapClockKey") == "")
e6.run('PAGEV.stripMapClockKey = "Ctrl+Alt+c"'); e6.frames(2.5)
check("page key saved at the top level", e6.ev("SAVED_CONFIG.stripMapClockKey") == "Ctrl+Alt+c")
check("hotkeys line names the clock key", e6.logs("clock Ctrl+Alt+c"))
check("key bound", "Ctrl+Alt+c" in e6.hot())
e6.press("Ctrl+Alt+c"); e6.frames(0.2)
check("key before the window was opened: clock running, logged with the key",
      e6.logs("hotkey Ctrl+Alt+c pressed (smclock)") and e6.logs("strip map clock: running (key Ctrl+Alt+c)"))
e6.press("Ctrl+Shift+j"); e6.frames(1.2)
check("window opened: the clock already runs", e6.ev(C + "ClockState.text") == "Running - knob: stop" and read(e6) != "0:00")
check("hint shows the key", "Key: Ctrl+Alt+c (Special page)" in e6.ev(C + "ClockHint.text"))
e6.run("SMWINDOW.MapBox.BtnOptions:click()"); e6.frames(0.2)
check("Options KeysInfo third line: Clock knob: Ctrl+Alt+c", e6.ev("SMWINDOW.OptBox.KeysInfo.text").split("\n")[2] == "Clock knob: Ctrl+Alt+c (all aircraft)")
e6.run("SMWINDOW.MapBox.BtnOptions:click()"); e6.frames(0.2)
e6.run('PAGEV.stripMapClockKey = "Ctrl+Shift+j"'); e6.frames(2.5)
check("the strip map key as clock key: refused, logged, the key still toggles the map",
      e6.logs("strip map clock key Ctrl+Shift+j not used - already the stripmap key") and e6.logs("clock none (Ctrl+Shift+j taken)"))
e6.run('PAGEV.stripMapClockKey = "ctrl+alt"'); e6.frames(2.5)
check("a bad key from the page refused, kept", e6.logs("Special page: strip map clock key 'ctrl+alt'"))
e6.run('PAGEV.stripMapClockKey = "none"'); e6.frames(2.5)
n0 = len(e6.logs("(smclock)"))
e6.press("Ctrl+Alt+c"); e6.frames(0.1)
check("none: no clock key (the old key does nothing)", e6.ev("SAVED_CONFIG.stripMapClockKey") == "" and len(e6.logs("(smclock)")) == n0)

print("== 7. Shown / hidden: Special page, Show/Hide Stopwatch, Hide")
e6.run('PAGEV.stripMapClockShow = "hide"'); e6.frames(2.5)
check("page: hide -> saved false, clock window hidden, strip map still 424 x 758", e6.ev("SAVED_CONFIG.stripMapClockShow") is False
      and not cvis(e6) and size(e6) == (424, 758))
check("logged: Special page change + clock window hidden", e6.logs("Special page: strip map clock = hide")
      and e6.logs("strip map: clock window hidden"))
check("Options page: no Clock button any more", e6.ev("SMWINDOW.OptBox.BtnClock") is None)
check("row 2: Show/Hide Stopwatch shown", e6.ev("SMWINDOW.MapBox.BtnClock.visible") is True
      and e6.ev("SMWINDOW.MapBox.BtnClock.text") == "Show/Hide Stopwatch")
r0 = read(e6)
e6.frames(3)
check("hidden: readout not updated (pictures only drawn when shown)", read(e6) == r0)
e6.run("SMWINDOW.MapBox.BtnClock:click()"); e6.frames(2.5)
check("Show/Hide Stopwatch: shown again, saved, sent to the page, logged", cvis(e6) and e6.ev("SAVED_CONFIG.stripMapClockShow") is True
      and e6.ev("PAGEV.stripMapClockShow") == "show" and e6.logs("strip map: clock on (Show/Hide Stopwatch)"))
check("it kept running while hidden (readout moved on)", read(e6) != r0 and e6.ev(C + "ClockState.text") == "Running - knob: stop")
e6.run("SMWINDOW.MapBox.BtnClock:click()"); e6.frames(0.2)
check("Show/Hide Stopwatch again: hidden", not cvis(e6) and e6.logs("strip map: clock off (Show/Hide Stopwatch)"))
e6.run("SMWINDOW.MapBox.BtnClock:click()"); e6.frames(0.2)
e6.press("Ctrl+Shift+j"); e6.frames(0.5)
check("strip map hidden: the clock window stays (independent)", e6.ev("SMWINDOW.MapBox.visible") is False and cvis(e6))
r1 = read(e6); e6.frames(2.2)
check("strip map hidden: the clock still runs and updates", read(e6) != r1)
e6.run(C + "ClockHide:click()"); e6.frames(0.2)
check("clock window's Hide: hidden, saved false, logged", not cvis(e6) and e6.ev("SAVED_CONFIG.stripMapClockShow") is False
      and e6.logs("strip map: clock off (clock window Hide)"))
e6.run("SMWINDOW.MapBox.BtnClock:click()"); e6.frames(0.2)
check("Show/Hide Stopwatch: shown again", cvis(e6))

print("== 7b. Dragged, kept on the screen, saved; default beside the strip map")
e6.run("CLKWINDOW.x, CLKWINDOW.y = 1800, 1000; CLKWINDOW:poscb()")
check("dragged half off the screen: pulled back to 1496, 894 (1920 x 1080), saved",
      at(e6) == (1496, 894) and e6.ev("SAVED_CONFIG.stripMapClockPosition.x") == 1496
      and e6.ev("SAVED_CONFIG.stripMapClockPosition.y") == 894)
e6.run("CLKWINDOW.x, CLKWINDOW.y = -50, 300; CLKWINDOW:poscb()")
check("dragged off the left edge: x 0", at(e6) == (0, 300))
e6.run("SMWINDOW.x, SMWINDOW.y = 40, 40; SMWINDOW.poscb(SMWINDOW)"); e6.frames(0.2)
check("moving the strip map does not move the clock window", at(e6) == (0, 300))
def env_with(cfg):
    r = make_root()
    put(r + "/Config/DCSCrewConfig.lua", "config = " + cfg + "\n")
    e = Env(r); e.frames(2)
    e.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); e.frames(2)
    return e
e7 = env_with("{ stripMapClockPosition = { x = 5000, y = -40 } }")
check("saved place off the screen (5000, -40): pulled back to 1496, 0", cvis(e7) and at(e7) == (1496, 0))
e7 = env_with("{ stripMapPosition = { x = 900, y = 300 } }")
check("strip map low on the screen (y 300): no room below -> left of it (900 - 426 = 474, 300)", at(e7) == (474, 300))
e7 = env_with("{ stripMapPosition = { x = 100, y = 300 } }")
check("no room below or left: right of it (100 + 426 = 526, 300)", at(e7) == (526, 300))
e7 = env_with("{ stripMapClockShow = false }")
check("saved hidden: not shown at mission load, no window made yet", e7.ev("CLKWINDOW") is None)
e7.run("HANDLER.onSimulationStop()"); e7.frames(0.5)

print("== 7c. v1.29: arrow on the face hides / shows the text panel")
PANEL = ["ClockTitle", "ClockHide", "ClockRead", "ClockState", "ClockHint"]
def panel_vis(e): return [e.ev(C + n + ".visible") for n in PANEL]
def arrow(e): e.run(C + "ClockArrow:click()"); e.frames(0.2)
e8 = env_with("{ stripMapClockPosition = { x = 1400, y = 500 } }")
check("default: panel shown, arrow '<', window 424 x 186", all(v is not False for v in panel_vis(e8))
      and e8.ev(C + "ClockArrow.text") == "<" and size(e8, "CLKWINDOW") == (424, 186))
ab = tuple(e8.ev("{" + C + "ClockArrow:getBounds()}").values())
kb = tuple(e8.ev("{" + C + "ClockKnob:getBounds()}").values())
check("arrow 22 x 22 at the face's lower right (138, 138), inside the 160 px face at x/y 2",
      ab == (138, 138, 22, 22) and ab[0] + ab[2] <= 162 and ab[1] + ab[3] <= 162)
check("arrow clear of the knob (lower left)", kb[0] + kb[2] <= ab[0] or kb[1] + kb[3] <= ab[1])
arrow(e8)
check("collapsed: panel and Hide hidden, arrow '>', window 164 x 186, left edge kept (1400, 500)",
      all(v is False for v in panel_vis(e8)) and e8.ev(C + "ClockArrow.text") == ">"
      and size(e8, "CLKWINDOW") == (164, 186) and at(e8) == (1400, 500))
check("collapsed: saved (stripMapClockPanel false, place 1400, 500), logged",
      e8.ev("SAVED_CONFIG.stripMapClockPanel") is False and e8.ev("SAVED_CONFIG.stripMapClockPosition.x") == 1400
      and e8.logs("strip map: clock text panel hidden (arrow), window 164 x 186 at 1400, 500"))
check("collapsed: face, hands and knob stay", e8.ev(C + "ClockFace.visible") is not False
      and e8.ev(C + "ClockKnob.visible") is not False and pic(e8, "ClockFace") == "clock_face.png")
knob(e8)
check("collapsed: knob still starts the clock", e8.ev(C + "ClockState.text") == "Running - knob: stop")
e8.run("CLKWINDOW.x, CLKWINDOW.y = 1900, 500; CLKWINDOW:poscb()")
check("collapsed, dragged to the right edge: clamped to 1920 - 164 = 1756", at(e8) == (1756, 500))
arrow(e8)
check("expanded at the right edge: re-clamped to 1496 (the panel stays on the screen), 424 wide, arrow '<'",
      at(e8) == (1496, 500) and size(e8, "CLKWINDOW") == (424, 186) and e8.ev(C + "ClockArrow.text") == "<"
      and all(v is True for v in panel_vis(e8)) and e8.ev("SAVED_CONFIG.stripMapClockPanel") is True
      and e8.logs("strip map: clock text panel shown (arrow), window 424 x 186 at 1496, 500"))
e9 = env_with("{ stripMapClockPanel = false, stripMapClockPosition = { x = 1800, y = 10 } }")
check("saved collapsed: next DCS start just the clock (164 wide, arrow '>'), saved place kept on the screen",
      cvis(e9) and size(e9, "CLKWINDOW") == (164, 186) and e9.ev(C + "ClockArrow.text") == ">"
      and all(v is False for v in panel_vis(e9)) and at(e9) == (1756, 10))
dlg = open(os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "ClockWindow.dlg")).read()
def bkg(name):
    m = re.search(r'\["' + name + r'"\] = \{.*?\["center_center"\] = "(0x[0-9a-f]{8})"', dlg, re.S)
    return m and m.group(1)
check("text panel boxes at 30 % background (0x0000004d)", all(bkg(n) == "0x0000004d" for n in ["ClockTitle", "ClockRead", "ClockState", "ClockHint"]))
check("ClockArrow above the face (zindex 3, as the knob)",
      re.search(r'\["ClockArrow"\] = \{.*?\["zindex"\] = 3', dlg, re.S) is not None)


print("== 8. Mission stop: reset, the window hidden; shown again at the next mission")
e6.run("HANDLER.onSimulationStop()"); e6.frames(0.5)
check("reset at mission stop, logged", e6.logs("strip map clock: reset (mission stop)"))
check("clock window hidden at mission stop, the setting stays shown", not cvis(e6) and e6.ev("SAVED_CONFIG.stripMapClockShow") is True
      and e6.logs("strip map: clock window hidden (mission stop)"))
e6.frames(2)
check("no mission: stays hidden", not cvis(e6))
e6.run("HANDLER.onMissionLoadEnd()"); e6.frames(0.5)
check("next mission: shown again at the saved place", cvis(e6) and at(e6) == (0, 300))

print("== 9. Pictures (Clock/make_clock.py)")
def png_size(p):
    with open(p, "rb") as f: h = f.read(24)
    return struct.unpack(">II", h[16:24]) if h[:8] == b"\x89PNG\r\n\x1a\n" else None
names = ["clock_face.png"] + [f"clock_{k}_{i:02d}.png" for k in ("min", "sec") for i in range(60)]
check("121 PNGs, all 160 x 160", all(png_size(os.path.join(CLOCK, n)) == (160, 160) for n in names))
check("make_clock.py next to them", os.path.isfile(os.path.join(CLOCK, "make_clock.py")))
total = sum(os.path.getsize(os.path.join(CLOCK, n)) for n in names)
check(f"total size small ({total // 1024} KB < 1 MB)", total < 1024 * 1024)

print("== 10. Helper started at DCS start-up")
def boot(pythonw=True, alive_age=None, root=None):
    r = root or make_root()
    mod = r + "/Mods/Services/DCSCrew"
    if pythonw: put(mod + "/Python/pythonw.exe", "stand-in")
    if alive_age is not None:
        put(r + "/DCSCrew/StripMap/helper_alive.txt", "alive")
        t = time.time() - alive_age
        os.utime(r + "/DCSCrew/StripMap/helper_alive.txt", (t, t))
    return Env(r), r
eh, rh = boot()
ex = list(eh.ev("EXECS").values())
check("one command at hook load: start \"\" /MIN (v1.29: no /B) <bundled pythonw> <StripMap helper.pyw>", len(ex) == 1
      and ex[0].startswith('start "" /MIN "') and " /B " not in ex[0] and "Python\\pythonw.exe\" " in ex[0] and ex[0].endswith('Common\\StripMap\\StripMap helper.pyw"'))
check("logged: strip map: helper started at DCS start", eh.logs("strip map: helper started at DCS start"))
eh.frames(2); eh.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); eh.frames(2)
check("not again at mission load", len(eh.ev("EXECS")) == 1)
import lupa.lua51 as LU
lu = LU.LuaRuntime()
HSF = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "HelperStart.lua")
lu.execute(f"HS = dofile({HSF!r})")
run_hs = lu.eval("""function(alive, files, execOk, aliveText, helperText)
  local L, X = {}, {}
  local texts = { alive = aliveText, helper = helperText }
  local function open(p)
    local t = p:find("helper_alive", 1, true) and texts.alive or (p:find("helper.pyw", 1, true) and texts.helper)
    if not t then return nil end
    return { read = function() return t end, close = function() end }
  end
  local lfs = { attributes = function(p, k)
      if k == "modification" then return p:find("helper_alive", 1, true) and alive or nil end
      return files[p] and "file" or nil end }
  local r = HS.start({ lfs = lfs, log = function(m) L[#L + 1] = m end, writedir = "W/", modRoot = "R/",
      now = function() return 1000 end, open = open,
      execute = function(c) if not execOk then error("blocked") end; X[#X + 1] = c; return 0 end })
  return r, table.concat(L, "|"), #X
end""")
both = lu.table_from({"R/Python\\pythonw.exe": True, "R/Common\\StripMap\\StripMap helper.pyw": True})
r, lg, nx = run_hs(998, both, True)
check("fresh heartbeat (2 s): not started, logged", r == "running" and nx == 0 and "helper already running at DCS start" in lg)
PYW = open(os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "StripMap helper.pyw"), encoding="utf-8").read()
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.31\n", PYW)
check("v1.25: fresh v0.31 heartbeat, bundled 0.36: started anyway, logged", r == "replaced" and nx == 1
      and "strip map: older helper v0.31 running - starting v0.36" in lg and "helper started at DCS start" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400\n", PYW)
check("heartbeat without a version (before v0.31): started anyway", r == "replaced" and nx == 1
      and "older helper (before v0.31) running - starting v0.36" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.32\n", PYW)
check("v1.30: fresh v0.32 heartbeat (the v1.29 helper), bundled 0.36: replaced", r == "replaced" and nx == 1
      and "older helper v0.32 running - starting v0.36" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.34\n", PYW)
check("v1.37: fresh v0.34 heartbeat (the v1.36 helper), bundled 0.36: replaced", r == "replaced" and nx == 1
      and "older helper v0.34 running - starting v0.36" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.35\n", PYW)
check("v1.41: fresh v0.35 heartbeat (the v1.37-v1.40 helper), bundled 0.36: replaced", r == "replaced" and nx == 1
      and "older helper v0.35 running - starting v0.36" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.36\n", PYW)
check("same version running: not started", r == "running" and nx == 0 and "already running at DCS start (v0.36)" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.40\n", PYW)
check("newer running: not started", r == "running" and nx == 0)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.36\n", 'x\nHELPER_VERSION = "0.37"\n')
check("bundled version read from the .pyw (0.37)", r == "replaced" and "starting v0.37" in lg)
r, lg, nx = run_hs(998, both, True, "4242 1797179400 v0.31\n", None)
check(".pyw unreadable: H.HELPER_VERSION (0.36) used", r == "replaced" and "starting v0.36" in lg)
r, lg, nx = run_hs(998, both, True, "garbage", PYW)
check("heartbeat unreadable: treated as running (as v1.24)", r == "running" and nx == 0)
hsv = lu.eval("HS.HELPER_VERSION")
check("H.HELPER_VERSION = HELPER_VERSION in StripMap helper.pyw", re.search(r'\nHELPER_VERSION = "' + re.escape(hsv) + '"', PYW) is not None)
check("versions compared by number (0.4 < 0.32 as the helper's vkey; 0.32 not < 0.32)",
      lu.eval("HS.older('0.31', '0.32') and HS.older('0.4', '0.32') and not HS.older('0.32', '0.32') and not HS.older('1.0', '0.32')"))
r, lg, nx = run_hs(400, both, True)
check("old heartbeat (10 min): started", r == "started" and nx == 1)
r, lg, nx = run_hs(None, both, False)
check("os.execute error: logged, no crash", r == "failed" and "helper start at DCS start failed" in lg)
r, lg, nx = run_hs(None, lu.table_from({"R/Python\\pythonw.exe": True}), True)
check("helper file missing: not started, logged", r == "no helper" and nx == 0 and "not found" in lg)
e4_, _ = boot(pythonw=False)
check("no bundled Python: not started, logged (the per-build fallbacks stay)", len(e4_.ev("EXECS")) == 0
      and e4_.logs("strip map: helper not started at DCS start - no bundled Python"))

print("== 10b. v1.36: a dead helper started again at mission load and at mission stop")
ef, rf = boot()
nf = len(ef.ev("EXECS"))
ef.run("HANDLER.onMissionLoadBegin()")
check("mission load before the first frame (strip map not loaded yet): HelperStart directly, logged",
      len(ef.ev("EXECS")) == nf + 1 and ef.logs("strip map: helper started at mission load (")
      and ef.logs("strip map: helper at mission load (strip map not loaded yet): started"))
eh, rh = boot()
eh.run('MTIME_FOR = "helper_alive"')                 # real heartbeat age (env.py v1.36)
eh.frames(2)
n0 = len(eh.ev("EXECS"))
eh.run("HANDLER.onMissionLoadBegin()"); eh.frames(0.5)
ex = list(eh.ev("EXECS").values())
check("mission load, no heartbeat: helper started again (same command as at DCS start)", len(ex) == n0 + 1 and ex[-1] == ex[0])
check("logged: 'helper started at mission load (...)' and 'heartbeat was stale at mission load - restart: started'",
      eh.logs("strip map: helper started at mission load (") and eh.logs("strip map: helper heartbeat was stale at mission load - restart: started"))
ALIVE = rh + "/DCSCrew/StripMap/helper_alive.txt"
put(ALIVE, "4242 1797179400 v0.34\n")
eh.run("HANDLER.onMissionLoadBegin()"); eh.frames(0.5)
check("mission load, fresh heartbeat: not started, logged 'helper running at mission load'",
      len(eh.ev("EXECS")) == n0 + 1 and eh.logs("strip map: helper running at mission load"))
eh.run("HANDLER.onMissionLoadEnd(); TYPE = 'F-16C_50'"); eh.frames(2)
t = time.time() - 600
os.utime(ALIVE, (t, t))                             # the helper died during the mission
eh.run("HANDLER.onSimulationStop()"); eh.frames(0.5)
check("mission stop, heartbeat 10 min old: helper started again, logged 'at mission stop'", len(eh.ev("EXECS")) == n0 + 2
      and eh.logs("strip map: helper started at mission stop (") and eh.logs("heartbeat was stale at mission stop - restart: started"))
eh.run("os.execute = function(c) error('blocked') end")
eh.run("HANDLER.onMissionLoadBegin()"); eh.frames(0.5)
check("os.execute fails at mission load: logged 'helper start at mission load failed', no error",
      eh.logs("strip map: helper start at mission load failed: ") and eh.logs("restart: failed"))
r, lg, nx = run_hs(400, both, True)
check("HelperStart without ctx.why: 'at DCS start' (unchanged)", r == "started" and "helper started at DCS start (" in lg)
r, lg, nx = lu.eval("""function(files) local L = {}
  local r = HS.start({ lfs = { attributes = function(p, k) if k == "modification" then return nil end; return files[p] and "file" or nil end },
    log = function(m) L[#L + 1] = m end, writedir = "W/", modRoot = "R/", why = "build start", execute = function() return nil end })
  return r, table.concat(L, "|"), 0 end""")(both)
check("ctx.why = 'build start': 'helper started at build start (... -> nil)' (Toni's SP: os.execute gives nothing)",
      r == "started" and "helper started at build start (" in lg and lg.endswith("-> nil)"))
CORE = open(os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "DCSCrew_core.lua"), encoding="utf-8").read()
check("core: handler.onMissionLoadBegin -> stripMap.ensureHelper('mission load')",
      re.search(r"function handler\.onMissionLoadBegin\(\)\s+if stripMap and stripMap\.ensureHelper then pcall\(stripMap\.ensureHelper, \"mission load\"\)", CORE) is not None)
check("core: onSimulationStop -> stripMap.missionStop (which calls ensureHelper('mission stop'))",
      "pcall(stripMap.missionStop)" in CORE and 'pcall(M.ensureHelper, "mission stop")' in open(os.path.join(TOP, "mod", "Mods",
      "Services", "DCSCrew", "Common", "StripMap", "StripMap.lua"), encoding="utf-8").read())
HS = open(os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "DCSCrew_core.lua"), encoding="utf-8").read()
check("core: only on the first load (not reloaded, no handoff)", "if not reloaded and type(handoff) ~= \"table\" then" in HS
      and "HelperStart.lua" in HS)
print("== v1.49: Show/Hide Stopwatch key (Special page, default none)")
e9 = new_env(page=True)
check("default: none, not in the hotkeys", e9.ev("SAVED_CONFIG.stripMapClockShowKey") == "" and "smclockshow" not in str(e9.logs("hotkeys:")))
e9.run('PAGEV.stripMapClockShowKey = "Ctrl+Alt+w"'); e9.frames(2.5)
check("page key saved at the top level, bound, named in the hotkeys line",
      e9.ev("SAVED_CONFIG.stripMapClockShowKey") == "Ctrl+Alt+w" and "Ctrl+Alt+w" in e9.hot() and e9.logs("stopwatch show/hide Ctrl+Alt+w"))
e9.press("Ctrl+Shift+j"); e9.frames(1.2)
v0 = cvis(e9)
e9.press("Ctrl+Alt+w"); e9.frames(0.5)
check("press: stopwatch hidden (was shown), saved", v0 and not cvis(e9) and e9.ev("SAVED_CONFIG.stripMapClockShow") is False
      and e9.logs("hotkey Ctrl+Alt+w pressed (smclockshow)"))
e9.press("Ctrl+Alt+w"); e9.frames(0.5)
check("press again: shown", cvis(e9) and e9.ev("SAVED_CONFIG.stripMapClockShow") is True)
e9.run('PAGEV.stripMapClockShowKey = "Ctrl+Shift+j"'); e9.frames(2.5)
check("the strip map key: refused and logged", e9.logs("stopwatch show/hide key Ctrl+Shift+j not used - already the stripmap key"))
e9.run('PAGEV.stripMapClockShowKey = "none"'); e9.frames(2.5)
check("none: saved empty", e9.ev("SAVED_CONFIG.stripMapClockShowKey") == "")

done()
