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
      menu_open() and "Menu keys: a / d move, q select, s back (at the top: close), Ctrl+Shift+n close" in e.text())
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
    check(f"refused: the Mosquito autopilot hotkey {ap}", "is already the autopilot hotkey" in info())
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
def env_with(text):
    r = make_root(sounds=SND); put(r + "/Config/DCSCrewConfig.lua", text)
    x = Env(r); x.frames(1); x.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); x.frames(3); return x
x = env_with('config = { navKeyMenu = "Shift+q", navKeySelect = "w" }\n')
check("only a Menu key Shift+q saved (no Window key): it becomes the Window key, logged",
      x.ev("SAVED_CONFIG.hotkey") == "Shift+q" and x.ev("SAVED_CONFIG.navKeyMenu") is None
      and x.logs("config [all aircraft]: the Menu key Shift+q is gone (v1.28) - it is now the Window key (was Ctrl+Shift+n)"))
x.press("Shift+q"); x.frames(0.3)
check("  Shift+q shows the window on the menu with the highlight", x.shown() and bool(x.ev("WINDOW.MenuBox.visible"))
      and "Shift+q close" in (x.ev("WINDOW.NavText.text") or ""))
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
