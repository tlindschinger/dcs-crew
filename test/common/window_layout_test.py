# DCSCrew v1.18 offline test: crew window clean-up.
#   1. CrewWindow.dlg: no Sound test / Stop buttons, no sound-test hotkey row; bottom row
#      Map / Options / Close, same width, even gaps, same margins left and right; the
#      Options panel (SetBox): nothing overlaps, everything inside, texts fit
#      (estimate: 8 px/char + 8 for buttons, 7 px/char + 6 for labels)
#   2. hook, menu (v1.23: always the wheel): status box hidden, menu panel at y 0, bar right
#      under it, window 480 x 610 (v1.24: + the waypoint rows) - no gap, nothing overlaps or sticks out
#   3. Options: status box shown at the top, panel at y 50, window 480 x 306;
#      the button reads "Navigate" and takes you back
#   4. v1.23: no boxes layout - no Boxes / Wheel button, no 480 x 256 window on any way back
#   5. a new status line shows in the window title bar for 8 s (status box hidden); the
#      menu title row keeps the menu path
#   6. old DCSCrewConfig.lua with hotkeySoundTest: dropped on load, Ctrl+Shift+m not bound
#   7-9. v1.35 LESS / MORE: toggle both ways, hidden controls and window height (top-left kept),
#      status / entry texts kept while hidden, Window key and hub Close, saved across missions and
#      sessions, default full view, all five aircraft
# Stand-ins only (test/common/env.py), not DCS: how DCS draws the window at these sizes is
# NOT tested here (see window_mock.py for a drawing from the same geometry).
import os, lupa.lua51 as L
from env import make_root, Env, check, done, put

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
DLG = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "CrewWindow.dlg")
TITLE = 22      # DCS window title bar (WH.TITLE in the core)

d = L.LuaRuntime(); d.execute(open(DLG, encoding="utf-8").read())
dlg = d.eval("dialog")
TYPES = {}
for pn, p in dlg.children.items():
    TYPES[pn] = p.type
    for cn, c in (p.children or {}).items(): TYPES[pn + "." + cn] = c.type


def overlaps(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def fits(text, w, typ):
    n = len(text or "")
    return n == 0 or (n * 8 + 8 <= w if typ == "Button" else n * 7 + 6 <= w)


print("== 1. CrewWindow.dlg")
box = {k: v for k, v in dlg.children.Box.children.items()}
sb = {k: v for k, v in dlg.children.SetBox.children.items()}
check("Sound test and Stop buttons gone", "BtnSoundTest" not in box and "BtnStop" not in box)
check("sound-test hotkey row (LblHk2 / EditHk2) gone", "LblHk2" not in sb and "EditHk2" not in sb)
check("no 'Sound test' text anywhere in the .dlg (comment line aside)",
      not [l for l in open(DLG, encoding="utf-8") if "Sound test" in l and not l.startswith("--")])
row = sorted(((v.params.bounds.x, v.params.bounds.w, k, v.params.text) for k, v in box.items()))
print("    bottom row:", [(k, t, x, w) for x, w, k, t in row])
check("bottom row is Map / Options / Close", [k for _, _, k, _ in row] == ["BtnMap", "BtnSettings", "BtnClose"]
      and [t for *_, t in row] == ["Map", "Options", "Close"])
ws = {w for _, w, _, _ in row}
gaps = [row[i + 1][0] - (row[i][0] + row[i][1]) for i in range(len(row) - 1)]
left, right = row[0][0], 480 - (row[-1][0] + row[-1][1])
check(f"same widths {sorted(ws)}, even gaps {gaps}, margins {left} / {right}", len(ws) == 1 and len(set(gaps)) == 1
      and gaps[0] > 0 and left == right)
check("'Navigate' and 'Options' fit the button (8 px/char + 8)", all(fits(t, row[0][1], "Button") for t in ["Navigate", "Options"]))
R = {k: (v.params.bounds.x, v.params.bounds.y, v.params.bounds.w, v.params.bounds.h) for k, v in sb.items()}
pw, ph = dlg.children.SetBox.params.bounds.w, dlg.children.SetBox.params.bounds.h
check("Options panel: everything inside 480 x 204", all(x >= 0 and y >= 0 and x + w <= pw and y + h <= ph for x, y, w, h in R.values()))
ov = [(a, b) for a in R for b in R if a < b and overlaps(R[a], R[b])]
check(f"Options panel: nothing overlaps {ov}", not ov)
bad = [k for k, v in sb.items() if not fits(v.params.text, v.params.bounds.w, v.type)]
check(f"Options panel: texts fit {bad}", not bad)
check("Strip map hotkey row moved up to y 54 (where Sound test was)", R["LblHk3"][1] == 54 and R["EditHk3"][1] == 54)

# ---------------------------------------------------------------- hook
e = Env(make_root(sounds={"UH-1H": ["greeting.ogg"]}))
e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(3)


def b(path): return tuple(e.ev(f"{{{path}:getBounds()}}").values())


def visible_rects():
    """[(name, abs rect, text, type)] of what shows now, children of visible panels included."""
    out = []
    for pn in ["NavText", "MenuBox", "SetBox", "Box"]:
        if not e.ev(f"WINDOW.{pn}.visible"): continue
        px, py, pw, ph = b(f"WINDOW.{pn}")
        out.append((pn, (px, py, pw, ph), e.ev(f"WINDOW.{pn}.text"), TYPES[pn]))
        for cn in (dlg.children[pn].children or {}):
            if not e.ev(f"WINDOW.{pn}.{cn}.visible"): continue
            x, y, w, h = b(f"WINDOW.{pn}.{cn}")
            out.append((pn + "." + cn, (px + x, py + y, w, h), e.ev(f"WINDOW.{pn}.{cn}.text"), TYPES[pn + "." + cn]))
    return out


def layout_ok(state):
    W = b("WINDOW"); ch = W[3] - TITLE
    vis = visible_rects()
    tops = [(n, r) for n, r, *_ in vis if "." not in n]
    kids = [(n, r) for n, r, *_ in vis if "." in n]
    out = [n for n, r in tops + kids if r[0] < 0 or r[1] < 0 or r[0] + r[2] > W[2] or r[1] + r[3] > ch]
    check(f"{state}: everything inside the {W[2]} x {ch} window area {out}", not out)
    ov = [(a, c) for i, (a, ra) in enumerate(tops) for c, rc in tops[i + 1:] if overlaps(ra, rc)]
    check(f"{state}: status box / panel / bar don't overlap {ov}", not ov)
    ys = sorted((r[1], r[1] + r[3]) for _, r in tops)
    gaps = [ys[i + 1][0] - ys[i][1] for i in range(len(ys) - 1)]
    check(f"{state}: no empty band: top at y {ys[0][0]}, gaps {gaps} (2 px), bar ends {ch - ys[-1][1]} px above the frame bottom",
          ys[0][0] == 0 and all(g == 2 for g in gaps) and ch - ys[-1][1] == 0)
    return vis


print("== 2. Menu (wheel, v1.23: the only layout): no status box, no gap")
e.press("Ctrl+Shift+n"); e.frames(0.5)
check("window shown, status box hidden", e.shown() and e.ev("WINDOW.NavText.visible") is False)
check("bottom button reads 'Options'", e.ev("WINDOW.Box.BtnSettings.text") == "Options")
check(f"wheel: window 480 x 610 {b('WINDOW')[2:]}, menu panel y 0 h 558 {b('WINDOW.MenuBox')}, bar y 560 {b('WINDOW.Box')}",
      b("WINDOW")[2:] == (480, 610) and b("WINDOW.MenuBox")[1] == 0 and b("WINDOW.MenuBox")[3] == 558 and b("WINDOW.Box")[1] == 560)
layout_ok("menu")
check("logged", e.logs("window layout: 480x610") and e.logs("(wheel, status box hidden)") and not e.logs("window layout: 480x256"))

print("== 3. Options: status box at the top, Navigate back")
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)
check("Options panel shown, status box shown", e.ev("WINDOW.SetBox.visible") and e.ev("WINDOW.NavText.visible") is True
      and not e.ev("WINDOW.MenuBox.visible"))
check("bottom button reads 'Navigate'", e.ev("WINDOW.Box.BtnSettings.text") == "Navigate")
check(f"window 480 x 306, status box y 0, panel y 50, bar y 256", b("WINDOW")[2:] == (480, 306) and b("WINDOW.NavText")[1] == 0
      and b("WINDOW.SetBox")[1] == 50 and b("WINDOW.Box")[1] == 256)
vis = layout_ok("Options")
names = {n for n, *_ in vis}
check("no Sound test / Stop / sound-test box on show", not {"Box.BtnSoundTest", "Box.BtnStop", "SetBox.EditHk2"} & names)
check("status box text as before (Aircraft / Sounds / Volume)", "Aircraft: UH-1H" in e.ev("WINDOW.NavText.text"))
check("tooltip says Options / Navigate", "Options" in (e.ev("WINDOW.Box.BtnSettings.tip") or "") and "Navigate" in (e.ev("WINDOW.Box.BtnSettings.tip") or ""))
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)
check("Navigate: back to the wheel, status box hidden, 480 x 610 again", e.ev("WINDOW.MenuBox.visible") and e.ev("WINDOW.NavText.visible") is False
      and b("WINDOW")[2:] == (480, 610) and e.ev("WINDOW.Box.BtnSettings.text") == "Options")
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2); e.run("WINDOW.Box.BtnClose:click()"); e.frames(0.2)
check("Close from Options hides everything", not e.shown() and e.ev("WINDOW.NavText.visible") is False and not e.ev("WINDOW.SetBox.visible"))
e.press("Ctrl+Shift+n"); e.frames(0.2)
check("v1.28: opens again on the wheel menu (the Window key always opens the menu), 480 x 610",
      e.ev("WINDOW.MenuBox.visible") and not e.ev("WINDOW.SetBox.visible") and e.ev("WINDOW.NavText.visible") is False
      and b("WINDOW")[2:] == (480, 610))

print("== 4. v1.23: no boxes layout")
check("no Boxes / Wheel button in Options (BtnMenuStyle gone)", "BtnMenuStyle" not in sb and e.ev("WINDOW.SetBox.BtnMenuStyle") is None)
check("no menuStyle in the saved config", e.ev("SAVED_CONFIG.menuStyle") is None and "menuStyle" not in (e.config_file() or ""))
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)
check("Options from the wheel: 480 x 306, panel y 50", b("WINDOW")[2:] == (480, 306) and b("WINDOW.SetBox")[1] == 50)
layout_ok("Options (from the wheel)")
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)
check("back on the wheel: 480 x 610", b("WINDOW")[2:] == (480, 610))
layout_ok("wheel again")
e.run("WINDOW.Box.BtnClose:click()"); e.frames(0.2); e.press("Ctrl+Shift+n"); e.frames(0.3)
check("Close and open again: the wheel, 480 x 610", b("WINDOW")[2:] == (480, 610) and e.ev("WINDOW.MenuBox.WheelPic.visible") is True)
check("never a 480 x 256 window", not e.logs("window layout: 480x256"))

print("== 5. Status line in the window title bar while the status box is hidden")
check("v1.28: on open the title bar shows the crew (v1.43 Sandbox path: the Sandbox status stays, no menu-key hint)",
      e.window().text.split(" - ")[0] in ("Navigator", "Copilot"))
e.frames(9)      # v1.28: the hint (STATUS_S 8 s) is gone
t0, c0 = e.ev("WINDOW.MenuBox.MenuTitle.text"), e.window().text
e.run("WINDOW.MenuBox.BtnRefSet:click()"); e.frames(0.2)
cap = e.window().text
print(f"    title bar {c0!r} -> {cap!r}")
check("RefAlt reply shows in the title bar ('<crew> - Reference altitude ...'), menu path kept",
      cap.startswith(c0 + " - Reference altitude") and e.ev("WINDOW.MenuBox.MenuTitle.text") == t0)
e.frames(9)
check("after 8 s the title bar is back to the crew name", e.window().text == c0)
e.run("WINDOW.Box.BtnSettings:click(); WINDOW.SetBox.BtnOwnship:click()"); e.frames(0.2)
check("in Options the status box has it, the title bar stays plain", e.window().text == c0 and "Own a/c" in e.ev("WINDOW.NavText.text"))
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)

print("== 6. Old hotkeySoundTest dropped")
r = make_root(sounds={"UH-1H": ["greeting.ogg"]})
put(r + "/Config/DCSCrewConfig.lua", 'config = { hotkey = "Ctrl+Shift+n", hotkeySoundTest = "Ctrl+Shift+m", volume = 80,\n'
    '  ["UH-1H"] = { hotkeySoundTest = "Ctrl+Shift+x" } }\n')
e2 = Env(r); e2.frames(1)
e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e2.frames(3)
check("Ctrl+Shift+m / Ctrl+Shift+x not bound", e2.ev("WINDOW.hot['Ctrl+Shift+m']") is None and e2.ev("WINDOW.hot['Ctrl+Shift+x']") is None)
check("window and strip-map hotkeys still bound", e2.ev("WINDOW.hot['Ctrl+Shift+n']") is not None and e2.ev("WINDOW.hot['Ctrl+Shift+j']") is not None)
check("hotkeySoundTest dropped from the saved file, other settings kept",
      "hotkeySoundTest" not in (e2.config_file() or "x hotkeySoundTest") and e2.ev("SAVED_CONFIG.volume") == 80)
check("logged once", len(e2.logs("hotkeySoundTest = Ctrl+Shift+m dropped")) == 1)
check("hotkeys log line without a sound-test key", e2.logs("hotkeys: window Ctrl+Shift+n, strip map") and not e2.logs("sound test"))

print("== 7. v1.35: LESS / MORE - only the wheel, or the full window")
def under_wheel(e):
    """MenuBox children placed below the wheel (y >= 452 at run time): the block LESS hides"""
    return [cn for cn in dlg.children.MenuBox.children if b(f"WINDOW.MenuBox.{cn}")[1] >= 452]

def less_state(e, name):
    W = b("WINDOW")
    hidden = [cn for cn in under_wheel(e) if e.ev(f"WINDOW.MenuBox.{cn}.visible")]
    return W, hidden

def compact_ok(e, state, xy):
    W = b("WINDOW")
    check(f"{state}: button reads MORE", e.ev("WINDOW.MenuBox.BtnLess.text") == "MORE")
    check(f"{state}: window 480 x 474 {W[2:]}, top-left kept {W[:2]} == {xy}", W[2:] == (480, 474) and W[:2] == xy)
    check(f"{state}: menu panel y 0 h 452 {b('WINDOW.MenuBox')}", b("WINDOW.MenuBox")[1] == 0 and b("WINDOW.MenuBox")[3] == 452)
    vis = [cn for cn in under_wheel(e) if e.ev(f"WINDOW.MenuBox.{cn}.visible")]
    check(f"{state}: everything under the wheel hidden ({len(under_wheel(e))} controls; still shown {vis}), bar hidden",
          len(under_wheel(e)) >= 15 and not vis and e.ev("WINDOW.Box.visible") is False)
    lb = b("WINDOW.MenuBox.BtnLess")
    check(f"{state}: LESS / MORE button visible, inside the 480 x 452 area {lb}", e.ev("WINDOW.MenuBox.BtnLess.visible")
          and lb[0] + lb[2] <= 480 and lb[1] + lb[3] <= 452)
    check(f"{state}: wheel picture and hub still shown", e.ev("WINDOW.MenuBox.WheelPic.visible") is True and e.ev("WINDOW.MenuBox.visible"))

def full_ok(e, state, xy=None):
    W = b("WINDOW")
    vis = [cn for cn in under_wheel(e) if not e.ev(f"WINDOW.MenuBox.{cn}.visible")]
    check(f"{state}: button reads LESS, window 480 x 610 {W[2:]}" + (f", top-left {W[:2]}" if xy else ""),
          e.ev("WINDOW.MenuBox.BtnLess.text") == "LESS" and W[2:] == (480, 610) and (xy is None or W[:2] == xy))
    check(f"{state}: all rows, the status line and the Map / Options / Close bar shown {vis}",
          not vis and e.ev("WINDOW.Box.visible") is True and b("WINDOW.Box")[1] == 560)

# a fresh window: default MORE (full view), nothing saved yet
r = make_root(sounds={"UH-1H": ["greeting.ogg"]})
put(r + "/Config/DCSCrewConfig.lua", 'config = { windowPosition = { x = 300, y = 120 } }\n')   # where the user dragged it
e = Env(r)
e.frames(1); e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(3)
e.press("Ctrl+Shift+n"); e.frames(0.5)
check(f"default: wheelCompact off (saved: {e.ev('SAVED_CONFIG and SAVED_CONFIG.wheelCompact')!r})",
      e.ev("SAVED_CONFIG and SAVED_CONFIG.wheelCompact") in (None, False))
full_ok(e, "default (full view)")
lb = b("WINDOW.MenuBox.BtnLess")
slots = [b(f"WINDOW.MenuBox.Menu{i}") for i in range(1, 10)] + [b("WINDOW.MenuBox.BtnBack")]
check(f"button bottom right of the wheel {lb}, above the radio row (y 454), on no wheel slot",
      lb[0] >= 380 and lb[0] + lb[2] <= 478 and lb[1] + lb[3] <= 452 and not any(overlaps(lb, s) for s in slots))
check("same skin as the window's other buttons (buttonSkinAwacs)",
      dlg.children.MenuBox.children.BtnLess.skin.params.name == dlg.children.Box.children.BtnClose.skin.params.name)
layout_ok("full view with the LESS button")
xy = b("WINDOW")[:2]
check(f"window at the saved position {xy}", xy == (300, 120))
e.run("WINDOW.MenuBox.WptEdit:setText('N41 30 E041 50'); WINDOW.MenuBox.EditFreq:setText('131.000'); WINDOW.MenuBox.EditRefAlt:setText('200')")
e.run("WINDOW.MenuBox.WptInfo:setText('Direct to LZ WPT 1 - sent to the Copilot')")
e.run("WINDOW.MenuBox.EditFreq:setFocused(true)")
e.run("WINDOW.MenuBox.BtnLess:click()"); e.frames(0.2)
compact_ok(e, "LESS", xy)
check("LESS: the focused frequency box lost the focus (keyboard given back)", e.ev("WINDOW.MenuBox.EditFreq.focused") is False)
check("LESS logged, layout logged", e.logs("crew window: LESS (wheel only)") and e.logs("window layout: 480x474") and e.logs("wheel LESS"))
check("LESS saved: wheelCompact = true in DCSCrewConfig.lua", e.ev("SAVED_CONFIG.wheelCompact") is True and "wheelCompact = true" in e.config_file())
# status updates while compact
e.frames(9); cap0 = e.window().text           # the menu-key hint gone from the title bar
e.run("WINDOW.MenuBox.BtnRefSet:click()"); e.frames(0.2)
ref = e.ev("WINDOW.MenuBox.RefInfo.text")
check(f"while LESS: the Ref ft reply still arrives (title bar {e.window().text!r}, hidden Ref box {ref!r})",
      e.window().text.startswith(cap0 + " - Reference altitude") and "200" in (ref or ""))
e.run("WINDOW.MenuBox.WptInfo:setText('Direct to WPT 3 - sent to the Copilot')")
e.press("Ctrl+Shift+n"); e.frames(0.2)
check("  Window key: hidden", not e.shown())
e.press("Ctrl+Shift+n"); e.frames(0.3)
check("  Window key again: shown, still LESS", e.shown())
compact_ok(e, "LESS after the Window key", xy)
e.run("WINDOW.MenuBox.BtnBack:click()"); e.frames(0.2)
check("while LESS: wheel hub Close hides the window", not e.shown())
e.press("Ctrl+Shift+n"); e.frames(0.3)
e.run("WINDOW.MenuBox.BtnLess:click()"); e.frames(0.2)
full_ok(e, "MORE", xy)
check("MORE: entry texts as before (Manual WP, frequency)", e.ev("WINDOW.MenuBox.WptEdit.text") == "N41 30 E041 50"
      and e.ev("WINDOW.MenuBox.EditFreq.text") == "131.000")
check("MORE: the status line shows the latest text (written while LESS)", e.ev("WINDOW.MenuBox.WptInfo.text") == "Direct to WPT 3 - sent to the Copilot")
check("MORE: the Ref ft reply written while LESS is there", e.ev("WINDOW.MenuBox.RefInfo.text") == ref)
layout_ok("MORE again")
check("MORE saved: wheelCompact = false", e.ev("SAVED_CONFIG.wheelCompact") is False and "wheelCompact = false" in e.config_file())
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)
check("Options from the full view: 480 x 306 as before, no LESS button there", b("WINDOW")[2:] == (480, 306)
      and not e.ev("WINDOW.MenuBox.visible"))
e.run("WINDOW.Box.BtnSettings:click()"); e.frames(0.2)

print("== 8. v1.35: LESS kept across missions and sessions")
e.run("WINDOW.MenuBox.BtnLess:click()"); e.frames(0.2)
saved = e.config_file()
e.run("HANDLER.onSimulationStop()"); e.frames(1); e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(3)
if not e.shown(): e.press("Ctrl+Shift+n"); e.frames(0.3)
compact_ok(e, "next mission", b("WINDOW")[:2])
r = make_root(sounds={"UH-1H": ["greeting.ogg"]})
put(r + "/Config/DCSCrewConfig.lua", saved)
e2 = Env(r); e2.frames(1); e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e2.frames(3)
e2.press("Ctrl+Shift+n"); e2.frames(0.3)
e = e2
compact_ok(e2, "new session (saved config with wheelCompact = true)", b("WINDOW")[:2])
e2.run("WINDOW.MenuBox.BtnLess:click()"); e2.frames(0.2)
full_ok(e2, "new session, MORE")
r = make_root(sounds={"UH-1H": ["greeting.ogg"]})
put(r + "/Config/DCSCrewConfig.lua", 'config = { hotkey = "Ctrl+Shift+n", volume = 80 }\n')
e = Env(r); e.frames(1); e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(3)
e.press("Ctrl+Shift+n"); e.frames(0.3)
full_ok(e, "an existing user's config without wheelCompact: full view")

print("== 9. v1.35: LESS / MORE in all five aircraft")
for t, crew in [("UH-1H", "Copilot"), ("Mi-8MT", ""), ("OH-6A", ""), ("MosquitoFBMkVI", ""), ("SA342M", "")]:
    e = Env(make_root(sounds={}))
    e.frames(1); e.run(f"HANDLER.onMissionLoadEnd(); TYPE = '{t}'"); e.frames(3)
    e.press("Ctrl+Shift+n"); e.frames(0.3)
    n = len(under_wheel(e))
    ok0 = e.shown() and b("WINDOW")[2:] == (480, 610)
    xy = b("WINDOW")[:2]
    e.run("WINDOW.MenuBox.BtnLess:click()"); e.frames(0.2)
    W = b("WINDOW"); vis = [cn for cn in under_wheel(e) if e.ev(f"WINDOW.MenuBox.{cn}.visible")]
    okL = W[2:] == (480, 474) and W[:2] == xy and not vis and e.ev("WINDOW.Box.visible") is False and e.ev("WINDOW.MenuBox.BtnLess.text") == "MORE"
    e.run("WINDOW.MenuBox.BtnLess:click()"); e.frames(0.2)
    vis = [cn for cn in under_wheel(e) if not e.ev(f"WINDOW.MenuBox.{cn}.visible")]
    okM = b("WINDOW")[2:] == (480, 610) and not vis and e.ev("WINDOW.Box.visible") is True
    check(f"{t}: full 480 x 610 -> LESS 480 x 474 ({n} controls under the wheel hidden, bar hidden) -> MORE all back",
          ok0 and okL and okM and n >= 15)
    # (the stand-in mission's crew-script errors, "client: env.error: ...", are not the window's)
    check(f"{t}: no hook errors", not [l for l in e.log() if (" error: " in l or "stack traceback" in l) and not l.startswith("client: ")])
done()
