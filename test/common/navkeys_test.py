# Offline test (v1.10; v1.28: one key for the window and the menu): crew-menu keys set in
# Settings, per aircraft.
#   1. CrewWindow.dlg: four menu-key boxes (Prev / Next / Back / Select, v1.28: no Menu box) +
#      "Keyboard menu: On/Off" in SetBox, nothing overlaps, everything inside the panel (480 x 204),
#      texts fit their widgets (estimate: 8 px/char buttons, 7 px labels), menu keys 10 px from the right edge
#   2. read order: the aircraft's own value, then the top level, then the defaults; an Apply
#      without changes copies nothing down (existing configs keep working); the Window key
#      shows the window on the menu with the keyboard highlight, pressed again it hides it
#   3. checks on Apply: empty / malformed refused, duplicates of DCSCrew keys refused (window,
#      strip map, profile hotkey, another menu key), modifier combos (Ctrl+w) allowed, a key
#      DCS refuses in addHotKeyCallback is reported
#   4. rebind at once: the old key goes quiet, the new one acts; saved per aircraft
#   5. profile change re-applies that aircraft's keys; boxes show them
#   6. Keyboard menu On/Off per aircraft (Off: the Window key shows the wheel, no highlight);
#      Default keys = this aircraft's defaults
#   7. typing in a box locks DCS keys, Esc reverts; kept after a restart
#   8. v1.28 migration of a saved Menu key (navKeyMenu): dropped everywhere; a saved Window key
#      stays; with no Window key saved there, a Menu key with a modifier that is no other
#      DCSCrew key becomes the Window key (shared or that aircraft's own); Special page kMenu*
# Stand-ins only (test/common/env.py), not DCS: which key names DCS accepts, and how DCS
# treats a plain letter key that is also bound in the aircraft, are NOT tested here.
import os, lupa.lua51 as L
from env import make_root, Env, check, done, put

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
DLG = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "CrewWindow.dlg")
NAV = ["Prev", "Next", "Back", "Select"]

print("== 1. Settings panel layout")
l = L.LuaRuntime(); l.execute(open(DLG, encoding="utf-8").read())
sb = l.eval("dialog.children.SetBox")
pw, ph = sb.params.bounds.w, sb.params.bounds.h
kids = {k: v for k, v in sb.children.items()}
rects = {k: (v.params.bounds.x, v.params.bounds.y, v.params.bounds.w, v.params.bounds.h, v.params.text or "", v.type) for k, v in kids.items()}
need_names = [f"EditNav{n}" for n in NAV] + [f"LblNav{n}" for n in NAV] + ["BtnNavKeys"]
check("SetBox has EditNav* / LblNav* boxes and BtnNavKeys", all(n in kids for n in need_names))
check("v1.28: no Menu key box (EditNavMenu / LblNavMenu gone)", "EditNavMenu" not in kids and "LblNavMenu" not in kids)
check("v1.28: Prev / Next on the Window row, Back / Select on the Strip map row",
      rects["EditNavPrev"][1] == rects["EditHk1"][1] == rects["EditNavNext"][1]
      and rects["EditNavBack"][1] == rects["EditHk3"][1] == rects["EditNavSelect"][1])
check("BtnNavKeys text 'Keyboard menu: On'", rects.get("BtnNavKeys", (0,) * 5)[4] == "Keyboard menu: On")
check(f"every Settings widget inside the panel ({pw} x {ph})",
      all(x >= 0 and y >= 0 and x + w <= pw and y + h <= ph for x, y, w, h, _, _ in rects.values()))
over = [(a, b) for a in rects for b in rects if a < b and
        rects[a][0] < rects[b][0] + rects[b][2] and rects[b][0] < rects[a][0] + rects[a][2] and
        rects[a][1] < rects[b][1] + rects[b][3] and rects[b][1] < rects[a][1] + rects[a][3]]
check("no two Settings widgets overlap %s" % (over or ""), not over)
# text width estimate (DCS renders wider than Consolas metrics): buttons (bold) 8 px per character
# + 8 px padding, labels (Consolas 12 edit boxes) 7 px + 6 px
def need(t, ty): return len(t) * (8 if ty == "Button" else 7) + (8 if ty == "Button" else 6)
tight = [(k, t, w, need(t, ty)) for k, (x, y, w, h, t, ty) in rects.items() if t and k != "SetInfo" and need(t, ty) > w]
check("label / button texts fit their width (8 px/char buttons, 7 px labels) %s" % (tight or ""), not tight)
check("BtnNavKeys fits 'Keyboard menu: Off' (18 chars, 152 px)", rects["BtnNavKeys"][2] >= need("Keyboard menu: Off", "Button"))
MARGIN = 10
edge = [(k, rects[k][0] + rects[k][2]) for k in need_names if rects[k][0] + rects[k][2] > pw - MARGIN]
check(f"menu-key column and button end at least {MARGIN} px before the right edge %s" % (edge or ""), not edge)
check("menu-key boxes are editable, 76 px wide (Ctrl+w and longer key names fit, 7 px/char)",
      all(not kids[f"EditNav{n}"].params.readOnly and rects[f"EditNav{n}"][2] >= need("Ctrl+Alt+w", "EditBox") for n in NAV))
check("v1.28: the Window box tooltip says it opens the menu", "menu" in (kids["EditHk1"].params.tooltip or ""))

print("== 2. Read order: aircraft, top level, defaults; the Window key opens the menu")
SND = {"Mosquito": ["greeting.ogg"], "UH-1H": ["greeting.ogg"]}
root = make_root(sounds=SND)
# like Toni's old file: the shared select key "q" at the top level, the Huey keeps its own "w"
# (and the old Menu keys, dropped at load: plain letters can't be the Window key)
put(root + "/Config/DCSCrewConfig.lua",
    'config = { hotkey = "Ctrl+Shift+n", navKeyMenu = "q", navKeySelect = "q", '
    '["UH-1H"] = { navKeyMenu = "w", navKeySelect = "w" } }\n')
e = Env(root); e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(3)
S = "WINDOW.SetBox."
def box(n): return e.ev(S + f"EditNav{n}.text")
def info(): return e.ev(S + "SetInfo.text")
def settings():
    if not e.shown(): e.press("Ctrl+Shift+n"); e.frames(0.3)
    if not e.ev("WINDOW.SetBox.visible"): e.run(S.replace("SetBox.", "Box.") + "BtnSettings:click()"); e.frames(0.2)
def close():
    if e.shown(): e.press("Ctrl+Shift+n"); e.frames(0.3)
def menu_open(): return e.shown() and bool(e.ev("WINDOW.MenuBox.visible"))
def pressed(k):      # the key is bound to a DCSCrew action now (runHotkey logs it)
    n = len(e.logs(f"hotkey {k} pressed (")); e.press(k); e.frames(0.2); return len(e.logs(f"hotkey {k} pressed (")) > n
def acts(k, action):
    close(); e.press("Ctrl+Shift+n"); e.frames(0.3)
    n = len(e.logs(f"hotkey {k} pressed ({action})")); e.press(k); e.frames(0.2)
    r = len(e.logs(f"hotkey {k} pressed ({action})")) > n; close(); return r
def apply(**kw):
    for n, v in kw.items(): e.run(S + f"EditNav{n}:setText({v!r})")
    e.run(S + "BtnApply:click()"); e.frames(0.2)
cfg = lambda expr: e.ev("SAVED_CONFIG" + expr)
check("v1.28: the old Menu keys q / w dropped, logged (plain letters: not a Window key)",
      cfg(".navKeyMenu") is None and cfg("['UH-1H'].navKeyMenu") is None
      and e.logs("config [all aircraft]: the Menu key q is gone (v1.28) - the Window key Ctrl+Shift+n now shows the window and the menu")
      and e.logs("config [UH-1H]: the Menu key w is gone (v1.28) - not a Window key"))
check("v1.28: no key bound to the old Menu action", not any("(navmenu)" in x for x in e.log())
      and "navKeyMenu" not in str(e.logs("hotkeys:")))
close(); e.press("Ctrl+Shift+n"); e.frames(0.3)
check("v1.28: the Window key shows the window on the menu, keyboard highlight on",
      menu_open() and ("Menu keys: a / d move, q select, s back (at the top: close), Ctrl+Shift+n close" in e.text()
                       or "Sandbox mode - off here" in e.text()))   # v1.43: Sandbox path - its status line stays
e.press("Ctrl+Shift+n"); e.frames(0.3)
check("v1.28: pressed again it hides the window (and leaves the menu)", not e.shown())
settings()
check("Mosquito (no own value): boxes show the top-level a / d / s / q", [box(n) for n in NAV] == ["a", "d", "s", "q"])
check("Mosquito: q selects in the open menu", acts("q", "navselect"))
close(); check("  and q does not open the window (no Menu key)", not (pressed("q") and e.shown()) and not e.shown())
e.run("TYPE = 'UH-1H'"); e.frames(3)
settings()
check("UH-1H (own w): boxes show a / d / s / w", [box(n) for n in NAV] == ["a", "d", "s", "w"])
check("UH-1H: w selects, q does nothing", acts("w", "navselect") and not pressed("q"))
settings(); apply()
check("Apply without changes: 'Keys saved and active', nothing copied into [UH-1H]",
      "saved and active" in info() and cfg("['UH-1H'].navKeyPrev") is None and cfg("['UH-1H'].navKeys") is None)
check("top level unchanged (q)", cfg(".navKeySelect") == "q")

print("== 3. Checks on Apply")
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3); settings()
saves = e.ev("SAVES")
BASE = ["a", "d", "s", "q"]
for vals, want, what in [
        (dict(Prev=""), "Menu key Prev: empty", "empty"),
        (dict(Prev="Foo+a"), "'Foo' is not Ctrl, Shift, Alt or Win", "bad modifier"),
        (dict(Prev="Ctrl+"), "no key after the modifiers", "modifier only"),
        (dict(Prev="a$"), "is not a DCS key name", "bad key name"),
        (dict(Next="Ctrl+Shift+n"), "Menu key Next: Ctrl+Shift+n is already the window hotkey", "window hotkey"),
        (dict(Select="Ctrl+Shift+n"), "Menu key Select: Ctrl+Shift+n is already the window hotkey", "v1.28: Select = Window key"),
        (dict(Back="Ctrl+Shift+j"), "is already the strip-map hotkey", "strip-map hotkey"),
        (dict(Back="a"), "Menu key Back: a is already the Prev menu key", "another menu key"),
        (dict(Select="d"), "is already the Next menu key", "Select = Next")]:
    settings()
    for n in NAV: e.run(S + f"EditNav{n}:setText({BASE[NAV.index(n)]!r})")
    apply(**vals)
    check(f"refused: {what} ({info()!r})", want in info())
ap = e.ev("SAVED_CONFIG.autopilotHotkey or SAVED_CONFIG.Mosquito.autopilotHotkey")
if ap:
    for n in NAV: e.run(S + f"EditNav{n}:setText({BASE[NAV.index(n)]!r})")
    apply(Next=ap)
    check(f"refused: the Mosquito autopilot hotkey {ap}", "is already the control hotkey" in info())
check("nothing saved by the refused tries", e.ev("SAVES") == saves and cfg(".Mosquito.navKeySelect") is None)

print("== 4. Rebind at once, saved for this aircraft")
for n in NAV: e.run(S + f"EditNav{n}:setText({BASE[NAV.index(n)]!r})")
apply(Select="e", Prev="Ctrl+a", Next=" D ")
check("accepted: Ctrl+a / d / e (spaces dropped, one letter lower case)", "saved and active" in info()
      and [box(n) for n in NAV] == ["Ctrl+a", "d", "s", "e"])
check("saved in [Mosquito]: navKeySelect e, navKeyPrev Ctrl+a; d / s not copied (same as the top level)",
      cfg(".Mosquito.navKeySelect") == "e" and cfg(".Mosquito.navKeyPrev") == "Ctrl+a"
      and cfg(".Mosquito.navKeyNext") is None and cfg(".Mosquito.navKeyBack") is None and cfg(".Mosquito.navKeyMenu") is None)
check("top level and [UH-1H] unchanged", cfg(".navKeySelect") == "q" and cfg("['UH-1H'].navKeySelect") == "w")
check("the old key q goes quiet, e selects at once", not acts("q", "navselect") and acts("e", "navselect"))
close(); e.press("Ctrl+Shift+n"); e.frames(0.2)
check("Ctrl+a (Prev) is bound and acts in the open menu", e.ev("WINDOW.hot['Ctrl+a']") is not None and pressed("Ctrl+a"))
close()
check("log: menu keys [Mosquito] ... (Options), saved", e.logs("menu keys [Mosquito]: Ctrl+a/d/s/e (Options), saved"))

print("== 5. Profile change re-applies that aircraft's keys")
e.run("TYPE = 'UH-1H'"); e.frames(3)
check("UH-1H: w selects, e (Mosquito's) does nothing", acts("w", "navselect") and not acts("e", "navselect"))
settings(); check("UH-1H boxes: a / d / s / w", [box(n) for n in NAV] == ["a", "d", "s", "w"])
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3)
check("back in the Mosquito: e again", acts("e", "navselect") and not acts("w", "navselect"))

print("== 6. Keyboard menu On/Off (per aircraft), Default keys")
e.run("TYPE = 'UH-1H'"); e.frames(3); settings()
e.run(S + "BtnNavKeys:click()"); e.frames(0.2)
check("UH-1H off: button 'Keyboard menu: Off', saved in [UH-1H], top level still on",
      e.ev(S + "BtnNavKeys.text") == "Keyboard menu: Off" and cfg("['UH-1H'].navKeys") is False and cfg(".navKeys") is True
      and "Keyboard menu off for the" in info())
close(); e.press("Ctrl+Shift+n"); e.frames(0.3)
check("off: the Window key still shows the wheel (menu panel), without the keyboard highlight",
      menu_open() and "Menu keys:" not in (e.text() or "") and not pressed("w"))
close()
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3)
check("Mosquito still on: e selects", acts("e", "navselect"))
e.run("TYPE = 'UH-1H'"); e.frames(3); settings()
check("UH-1H after the profile change: still off", e.ev(S + "BtnNavKeys.text") == "Keyboard menu: Off" and not acts("w", "navselect"))
settings(); e.run(S + "BtnNavKeys:click()"); e.frames(0.2)
check("on again: w selects", cfg("['UH-1H'].navKeys") is True and acts("w", "navselect"))
e.run("TYPE = 'MosquitoFBMkVI'"); e.frames(3); settings()
e.run(S + "BtnDefaults:click()"); e.frames(0.2)
check("Default keys in the Mosquito: a / d / s / w, saved in [Mosquito] (overrides the top-level q)",
      [box(n) for n in NAV] == ["a", "d", "s", "w"] and cfg(".Mosquito.navKeySelect") == "w"
      and cfg(".Mosquito.navKeyPrev") == "a" and cfg(".navKeySelect") == "q" and acts("w", "navselect") and not acts("e", "navselect"))
check("Default keys: window hotkey back to Ctrl+Shift+n, strip map Ctrl+Shift+j, no sound-test key (v1.18)",
      cfg(".hotkey") == "Ctrl+Shift+n" and cfg(".stripMapHotkey") == "Ctrl+Shift+j" and cfg(".hotkeySoundTest") is None)

print("== 7. Key refused by DCS, focus lock, Esc, restart")
e.run("local add = WINDOW.addHotKeyCallback; WINDOW.addHotKeyCallback = function(self, k, f) "
      "if k == 'F13' then error('unknown key F13') end; return add(self, k, f) end")
settings(); apply(Prev="F13")
check(f"DCS refusing a key is reported in Settings ({info()!r})", info().startswith("DCS did not accept: F13") and "unknown key F13" in info() and "Saved anyway" in info())
check("  and logged", e.logs("navigator key F13 not accepted by DCS"))
apply(Prev="Ctrl+a")
settings(); e.run(S + "EditNavBack:setFocused(true)")
check("typing in a menu-key box locks the DCS keys", e.ev("LOCKED") is True)
e.run(S + "EditNavBack:setText('x'); " + S + "EditNavBack.keycb(" + S + "EditNavBack, 'escape')")
check("Esc reverts the box and unlocks", box("Back") == "s" and e.ev("LOCKED") is False)
e.run(S + "EditNavBack:setFocused(true); " + S + "EditNavBack:setText('Alt+s'); " + S + "EditNavBack.keycb(" + S + "EditNavBack, 'return')")
check("Enter in a menu-key box applies", cfg(".Mosquito.navKeyBack") == "Alt+s" and e.ev("LOCKED") is False)
close()
e2 = Env(root); e2.frames(1)
e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e2.frames(3)
h2 = e2.ev("WINDOW.hot")
check("after a restart: Mosquito keys from [Mosquito] (Ctrl+a, Alt+s, w), top-level q not used",
      h2["Ctrl+a"] is not None and h2["Alt+s"] is not None and e2.logs("menu keys Ctrl+a/d/Alt+s/w"))
e2.run("TYPE = 'UH-1H'"); e2.frames(3)
check("after a restart: UH-1H keys a/d/s/w", e2.logs("menu keys a/d/s/w"))
check("after a restart: no Menu key migration again (nothing left to drop)", not e2.logs("is gone (v1.28)"))

print("== 8. v1.28: a saved Menu key becomes the Window key where none was saved")
print("== v1.42: Wheel Menu locks key presses locks only the menu keys")
_r2 = make_root(sounds=SND); put(_r2 + "/Config/DCSCrewConfig.lua", "config = { navKeysLockDCS = true, headLog = true, headSelectHotkey = 'Ctrl+Shift+h' }\n")
e2 = Env(_r2); e2.frames(1)
e2.run("TYPE = 'MosquitoFBMkVI'"); e2.frames(3)
e2.press("Ctrl+Shift+n"); e2.frames(0.3)
lk = sorted(list(e2.ev("LOCKED_KEYS").values())) if e2.ev("LOCKED_KEYS") else None
check(f"wheel opened with the Window key: only the menu keys locked for DCS ({lk})", e2.ev("LOCKED") is True and lk == ["a", "d", "s", "w"])
check("  logged", e2.logs("wheel menu: locked for DCS while open: "))
_r3 = make_root(sounds=SND); put(_r3 + "/Config/DCSCrewConfig.lua", "config = { navKeysLockDCS = true }\n")
e3 = Env(_r3); e3.run("Input.getDeviceKeys = function() return { 1, 2, 17, 30, 31, 32 } end"); e3.frames(1)
e3.run("TYPE = 'MosquitoFBMkVI'"); e3.frames(3); e3.press("Ctrl+Shift+n"); e3.frames(0.3)
check("v1.43: DCS key list without names (Toni's v1.42 log): nothing locked (Toni), list sample logged once",
      e3.ev("LOCKED") is not True and e3.logs("wheel menu: DCS key list (6 keys, first 6): 1(number) 2(number) 17(number)")
      and e3.logs("menu keys not found in DCS's key list - no key locked"))
e3.press("Ctrl+Shift+n"); e3.frames(0.3); e3.press("Ctrl+Shift+n"); e3.frames(0.3)
check("  opened again: the list is logged only once", len(e3.logs("wheel menu: DCS key list")) == 1)
print("== v1.42: head tracking probe - where the view points vs the nose, while the wheel shows")
e2.run("""local h = 1.5 + math.rad(30); local p = math.rad(-10)
Export.LoGetCameraPosition = function() return { x = { x = math.cos(h) * math.cos(p), y = math.sin(p), z = math.sin(h) * math.cos(p) },
  y = { x = 0, y = 1, z = 0 }, z = { x = 0, y = 0, z = 1 }, p = { x = 0, y = 0, z = 0 } } end""")
e2.run("HANDLER.onMissionLoadEnd()"); e2.frames(1)
if not e2.shown(): e2.press("Ctrl+Shift+n"); e2.frames(0.3)
e2.frames(2.5)
hl = e2.logs("head: view ")
check(f"head: '30.0 deg right, 10.0 deg down' about once a second ({len(hl)} lines)", hl and "head: view 30.0 deg right, 10.0 deg down of the nose" in hl[-1] and 2 <= len(hl) <= 4)
e2.press("Ctrl+Shift+n"); e2.frames(0.3); n0 = len(e2.logs("head: view ")); e2.frames(3)
check("head: nothing while the wheel is hidden", len(e2.logs("head: view ")) == n0)
print("== v1.43: head select - the key, turn the head toward a slice, Select")
e2.run("""HY, HP = 0, 0
Export.LoGetCameraPosition = function() local h = 1.5 + math.rad(HY); local p = math.rad(HP)
  return { x = { x = math.cos(h) * math.cos(p), y = math.sin(p), z = math.sin(h) * math.cos(p) }, y = { x = 0, y = 1, z = 0 },
           z = { x = 0, y = 0, z = 1 }, p = { x = 0, y = 0, z = 0 } } end""")
check("head select key bound (hotkeys line)", "head select Ctrl+Shift+h" in e2.logs("hotkeys:")[-1])
def hsel():   # the highlighted slice = the wheel picture wheel_<n>.png
    f = e2.ev("""(function() local s = WINDOW.MenuBox.WheelPic.skin; local r = s and s.skinData and s.skinData.states.released[1]
      local p = r and (r.picture or r.bkg); return p and (p.file or tostring(p)) end)()""") or ""
    import re as _r; m = _r.search(r"wheel_(\d)\.png", f); return int(m.group(1)) if m else None
e2.run("HY, HP = 30, -20"); e2.press("Ctrl+Shift+h"); e2.frames(0.3)
check("key with the wheel hidden: the wheel opens, head select on, centre logged, hint", e2.shown()
      and e2.logs("head select: on, centre 30.0 / -20.0 deg") and "Head select: turn your head toward a slice" in (e2.text() or ""))
e2.run("HY, HP = 32, -18"); e2.frames(0.3)
check("within the 5 deg dead zone: no slice from the head", not e2.logs("head select: slot"))
e2.run("HY, HP = 38, -20"); e2.frames(0.3)
check("8 deg right: slot 3 (3 o'clock) highlighted", e2.logs("head select: slot 3") and hsel() == 3)
e2.run("HY, HP = 30, -12"); e2.frames(0.3)
check("8 deg up: slot 1", e2.logs("head select: slot 1") and hsel() == 1)
e2.run("HY, HP = -30, -12"); e2.frames(0.2)
check("a 60 deg jump in one sample (snap view): skipped", hsel() == 1 and len(e2.logs("head select: slot")) == 2)
e2.run("HY, HP = 24, -27"); e2.frames(0.1); e2.run("HY, HP = 25, -28"); e2.frames(0.3)
check("down, a little left (about 7 o'clock, 212 deg): slot 6", e2.logs("head select: slot 6") and hsel() == 6)
items = [e2.ev(f"WINDOW.MenuBox.Menu{i}.text") for i in range(1, 10)]
e2.press("w"); e2.frames(0.5)
check(f"v1.44: Select runs slot 6 ({items[5]!r}) and head select stays on", not e2.logs("head select: off")
      and (items[5].replace(" >", "") in (e2.ev("WINDOW.MenuBox.MenuTitle.text") or "") or e2.logs("menu command")))
n6 = len(e2.logs("head select: slot"))
e2.frames(0.5)
check("v1.44: the head still on the slice just selected: no new highlight from it", len(e2.logs("head select: slot")) == n6)
e2.run("HY, HP = 36, -15"); e2.frames(0.3)
check("v1.44: turning to another slice after the Select highlights it (submenu pick)", len(e2.logs("head select: slot")) == n6 + 1)
e2.frames(15); e2.press("w"); e2.frames(15)
check("v1.44: a second Select within 20 s restarts the 20 s (still on 30 s after the first)", not e2.logs("head select: off"))
e2.press("Ctrl+Shift+h"); e2.frames(0.2)
check("the key again cancels", e2.logs("head select: off (key again)"))
e2.press("Ctrl+Shift+h"); e2.frames(21)
check("timeout after 20 s with no selection", e2.logs("head select: off (timeout)"))

def env_with(text):
    r = make_root(sounds=SND); put(r + "/Config/DCSCrewConfig.lua", text)
    x = Env(r); x.frames(1); x.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); x.frames(3); return x
x = env_with('config = { navKeyMenu = "Shift+q", navKeySelect = "w" }\n')
check("only a Menu key Shift+q saved (no Window key): it becomes the Window key, logged",
      x.ev("SAVED_CONFIG.hotkey") == "Shift+q" and x.ev("SAVED_CONFIG.navKeyMenu") is None
      and x.logs("config [all aircraft]: the Menu key Shift+q is gone (v1.28) - it is now the Window key (was Ctrl+Shift+n)"))
x.press("Shift+q"); x.frames(0.3)
check("  Shift+q shows the window on the menu with the highlight", x.shown() and bool(x.ev("WINDOW.MenuBox.visible"))
      and ("Shift+q close" in (x.ev("WINDOW.NavText.text") or "") or "Sandbox mode - off here" in (x.ev("WINDOW.NavText.text") or "")))   # v1.43 Sandbox path
x.press("Shift+q"); x.frames(0.3)
check("  Shift+q again hides it", not x.shown())
check("  Ctrl+Shift+n is not a DCSCrew key any more", x.ev("WINDOW.hot['Ctrl+Shift+n']") is None)
x = env_with('config = { hotkey = "Ctrl+Shift+n", navKeyMenu = "Shift+q" }\n')
check("Window key and a different Menu key saved: the Window key stays, the Menu key is dropped, logged",
      x.ev("SAVED_CONFIG.hotkey") == "Ctrl+Shift+n" and x.ev("SAVED_CONFIG.navKeyMenu") is None
      and x.logs("the Menu key Shift+q is gone (v1.28) - the Window key Ctrl+Shift+n now shows the window and the menu"))
x = env_with('config = { hotkey = "Ctrl+Shift+n", Mosquito = { navKeyMenu = "Alt+m" }, ["UH-1H"] = { navKeyMenu = "Alt+u", hotkey = "Ctrl+Shift+h" } }\n')
check("per aircraft: Mosquito's own Menu key Alt+m becomes the Mosquito's Window key; the top level keeps Ctrl+Shift+n",
      x.ev("SAVED_CONFIG.Mosquito.hotkey") == "Alt+m" and x.ev("SAVED_CONFIG.hotkey") == "Ctrl+Shift+n"
      and x.ev("SAVED_CONFIG.Mosquito.navKeyMenu") is None
      and x.logs("config [Mosquito]: the Menu key Alt+m is gone (v1.28) - it is now the Window key of the Mosquito (was Ctrl+Shift+n)"))
check("  the UH-1H had its own Window key: kept, Alt+u dropped",
      x.ev("SAVED_CONFIG['UH-1H'].hotkey") == "Ctrl+Shift+h" and x.ev("SAVED_CONFIG['UH-1H'].navKeyMenu") is None)
x.press("Alt+m"); x.frames(0.3)
check("  in the Mosquito Alt+m opens the window", x.shown())
x = env_with('config = { navKeyMenu = "Ctrl+Shift+j" }\n')
check("a Menu key that is another DCSCrew key (strip map Ctrl+Shift+j): dropped, Window key the default",
      x.ev("SAVED_CONFIG.hotkey") == "Ctrl+Shift+n" and x.ev("SAVED_CONFIG.navKeyMenu") is None
      and x.logs("the Menu key Ctrl+Shift+j is gone (v1.28) - already stripMapHotkey"))
x = env_with('config = { hotkey = "Ctrl+Shift+n", navKeyMenu = "w", specialPage = { page = { kMenuDefault = "w", kWindowDefault = "Ctrl+Shift+n" },'
             ' cfg = { kMenuDefault = "w", kMenuMosquito = "", kWindowDefault = "Ctrl+Shift+n" } } }\n')
check("Special page memory of the Menu column (kMenu*) dropped, the rest kept",
      x.ev("SAVED_CONFIG.specialPage.page.kMenuDefault") is None and x.ev("SAVED_CONFIG.specialPage.cfg.kMenuMosquito") is None
      and x.ev("SAVED_CONFIG.specialPage.cfg.kWindowDefault") == "Ctrl+Shift+n")
done()
