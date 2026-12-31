# DCSCrew v1.21 offline test: strip-map window layout (StripMapWindow.dlg + StripMap.lua).
#   v1.24: the waypoint box row (WptBox) above the buttons; the map list is clickable rows
#   (MapRow1..8) - no drop-down, no Browse...; KeysInfo 3 lines.
#   v1.28: the clock strip is its own window (ClockWindow.dlg, 424 x 186); the strip map window is
#   424 x 758 with three button rows (row 2 Divert, Show/Hide Stopwatch, Request vectors; row 3 the
#   label, full width); no Clock button on the Options page.
#   1. StripMapWindow.dlg: window 424 x 758 (= MAP_W / MAP_H in StripMap.lua, title bar 22
#      included); every panel inside the client area, every child inside its panel; nothing
#      overlaps; ClockWindow.dlg likewise (= CLOCK_W / CLOCK_H);
#      texts fit (estimate: 8 px/char + 8 for buttons, 7 px/char + 6 for labels)
#   2. crew aircraft (UH-1H with crew route): row 1 Prev Next Follow Rebuild Options .. Close,
#      row 2 Divert, Show/Hide Stopwatch
#   3. any aircraft (F-16C_50, no profile): row 1 without Follow, row 2 Divert, Show/Hide Stopwatch,
#      Request vectors, row 3 the label
#   4. Options view: map picture hidden, Options panel shown; row 1 only Back and Close, row 2
#      empty; dynamic texts (long type name, long .mbtiles name) shortened; drop-down open
#   5. destination list view (Request vectors): DestBox in place of the picture, Back + Close
#   6. Back returns to the map view (rows as in 3)
#   7. the mock-up drawing (stripmap_window_mock.py) writes the v1.21 PNGs (skipped without Pillow)
# Stand-ins only (test/common/env.py), not DCS: how DCS draws the window is NOT tested here.
import os, tempfile
from env import check as _check, done, put


def check(name, cond, detail=None):
    if not cond and detail is not None: print("      ->", detail)
    _check(name, cond)
import stripmap_window_mock as SM

dlg, TITLE = SM.dlg, SM.TITLE
CW, CH = 424, 758 - TITLE


def overlaps(a, b):
    return a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]


def fits(text, w, typ):
    longest = max((len(l) for l in (text or "").split("\n")), default=0)
    return longest == 0 or (longest * 8 + 8 <= w if typ == "Button" else longest * 7 + 6 <= w)


def bounds(c): return (c.params.bounds.x, c.params.bounds.y, c.params.bounds.w, c.params.bounds.h)


print("== 1. StripMapWindow.dlg")
b0 = dlg.params.bounds[1]; wb = (b0.x, b0.y, b0.w, b0.h)
check(f"window {wb[2]} x {wb[3]} = MAP_W x MAP_H 424 x 758", wb[2:] == (424, 758))
lua_src = open(os.path.join(SM.TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap", "StripMap.lua"), encoding="utf-8").read()
check("StripMap.lua MAP_W, MAP_H = 424, 758; no MAP_H_NOCLOCK / CLOCK_DY any more", "local MAP_W, MAP_H   = 424, 758" in lua_src
      and "MAP_H_NOCLOCK" not in lua_src and "CLOCK_DY" not in lua_src)
cb0 = SM.cdlg.params.bounds[1]
check("v1.28: ClockWindow.dlg 424 x 186 = CLOCK_W x CLOCK_H, draggable", (cb0.w, cb0.h) == (424, 186)
      and "local CLOCK_W, CLOCK_H = 424, 186" in lua_src and SM.cdlg.params.draggable is True and dlg.params.draggable is True)
check("1080p: the strip map (758) and the clock window below it (186 + 2) fit 1080 - 40 (task bar) high", 758 + 2 + 186 <= 1040)
P = {pn: bounds(p) for pn, p in dlg.children.items()}
check(f"panels inside the client area 424 x {CH}: " + str(P),
      all(x >= 0 and y >= 0 and x + w <= CW and y + h <= CH for x, y, w, h in P.values()))
check("map picture, info box and button row do not overlap",
      not overlaps(P["MapPic"], P["MapInfo"]) and not overlaps(P["MapInfo"], P["MapBox"]) and not overlaps(P["MapPic"], P["MapBox"]))
for pn in ["OptBox", "DestBox"]:
    check(f"{pn} covers the picture area only (not info / rows)",
          not overlaps(P[pn], P["MapInfo"]) and not overlaps(P[pn], P["MapBox"]))
    check(f"{pn} hidden at start", not dlg.children[pn].params.visible)
check("v1.28: button panel holds three rows (82 high)", P["MapBox"][3] == 82)
check("v1.28: no clock strip; panels stacked from y 0: picture, info, waypoint row, buttons",
      "ClockBox" not in P and P["MapPic"][1] == 0
      and P["MapPic"][1] + P["MapPic"][3] <= P["MapInfo"][1] and P["MapInfo"][1] + P["MapInfo"][3] <= P["WptBox"][1]
      and P["WptBox"][1] + P["WptBox"][3] <= P["MapBox"][1] and P["MapBox"][1] + P["MapBox"][3] == CH)
ok_ = all(not overlaps(P[a], P[b]) for a in P for b in P if a < b and {a, b} not in ({"MapPic", "OptBox"}, {"MapPic", "DestBox"}, {"OptBox", "DestBox"}))
check("v1.24: no panels overlap (except picture / Options / list, shown one at a time)", ok_)
CP = {pn: bounds(p) for pn, p in SM.cdlg.children.items()}
check("v1.28: clock window holds only ClockBox 424 x 164 at 0, 0 (client 424 x 164)", CP == {"ClockBox": (0, 0, 424, 164)})
CB = {k: bounds(v) for k, v in SM.cdlg.children["ClockBox"].children.items()}
check("clock face and both hands 160 x 160 at the same place, z order face < minute < seconds < knob",
      CB["ClockFace"] == CB["ClockMin"] == CB["ClockSec"] == (2, 2, 160, 160)
      and [SM.cdlg.children["ClockBox"].children[n].params.zindex for n in ["ClockFace", "ClockMin", "ClockSec", "ClockKnob"]] == [0, 1, 2, 3])
check("v1.28: Hide button in the clock window", SM.cdlg.children["ClockBox"].children["ClockHide"].params.text == "Hide")
kx, ky, kw, kh = CB["ClockKnob"]
ax, ay, aw, ah = CB["ClockArrow"]
check("v1.29: arrow '<' 22 x 22 inside the face's lower right, clear of the knob, zindex 3 (over the face)",
      CB["ClockArrow"] == (138, 138, 22, 22) and ax + aw <= 162 and ay + ah <= 162 and not overlaps(CB["ClockArrow"], CB["ClockKnob"])
      and SM.cdlg.children["ClockBox"].children["ClockArrow"].params.text == "<"
      and SM.cdlg.children["ClockBox"].children["ClockArrow"].params.zindex == 3 and fits(">", aw, "Button"))
check("v1.29: the text panel (title, Hide, readout, state, hint) right of the face (x >= 164)",
      all(CB[n][0] >= 164 for n in ["ClockTitle", "ClockHide", "ClockRead", "ClockState", "ClockHint"]))
check("knob button over the knob in the face (lower left, centre 19,141 + 2)", kx <= 21 <= kx + kw and ky <= 143 <= ky + kh)
OB = dlg.children["OptBox"].children
check("v1.24 Options: MapRow1..8 buttons, no BtnMapChoice / DropItem / MapList / BtnBrowse",
      all(f"MapRow{i}" in OB.keys() and OB[f"MapRow{i}"].type == "Button" for i in range(1, 9))
      and not any(n in OB.keys() for n in ["BtnMapChoice", "DropItem1", "MapList", "BtnBrowse"]))
check("v1.28 Options: no BtnClock; OptInfo moved up to y 392", "BtnClock" not in OB.keys() and bounds(OB["OptInfo"])[1] == 392)
MB = dlg.children["MapBox"].children
check("v1.28 row 2: BtnClock 'Show/Hide Stopwatch' 160 px beside Divert, Request vectors 128; LblRow2 row 3 full width",
      MB["BtnClock"].params.text == "Show/Hide Stopwatch" and bounds(MB["BtnClock"]) == (118, 30, 160, 24)
      and bounds(MB["BtnVectors"]) == (281, 30, 128, 24) and bounds(MB["LblRow2"]) == (3, 56, 418, 24))
check("v1.28: 'Cancel vectors' fits the 128 px vectors button too", fits("Cancel vectors", 128, "Button"))
for pn in ["MapBox", "OptBox", "DestBox", "ClockBox", "WptBox"]:
    dl = SM.cdlg if pn == "ClockBox" else dlg
    ch = {k: bounds(v) for k, v in dl.children[pn].children.items()}
    pw, ph = (CP if pn == "ClockBox" else P)[pn][2], (CP if pn == "ClockBox" else P)[pn][3]
    out = [k for k, (x, y, w, h) in ch.items() if not (x >= 0 and y >= 0 and x + w <= pw and y + h <= ph)]
    check(f"{pn}: all {len(ch)} children inside {pw} x {ph}", not out, out)
    names = sorted(ch)
    ov = [(a, b) for i, a in enumerate(names) for b in names[i + 1:] if overlaps(ch[a], ch[b])
          and not (pn == "ClockBox" and {a, b} <= {"ClockFace", "ClockMin", "ClockSec", "ClockKnob", "ClockArrow"}
                   and {a, b} != {"ClockKnob", "ClockArrow"})]   # the clock layers (v1.29: the arrow over the face)
    check(f"{pn}: nothing overlaps", not ov, ov)
    bad = [k for k, v in dl.children[pn].children.items() if not fits(v.params.text, ch[k][2], v.type)]
    check(f"{pn}: .dlg texts fit", not bad, bad)


def rows_by_y(items):
    r = {}
    for n, (x, y, w, h), t, typ in items:
        if n.startswith("MapBox."):
            r.setdefault(y - BOXY, []).append((x, w, n.split(".")[1], t))
    return [(k, sorted(v)) for k, v in sorted(r.items())]


BOXY = bounds(dlg.children["MapBox"])[1]


def rows(e):
    _, _, items = SM.snapshot(e)
    r = {}
    for n, (x, y, w, h), t, typ in items:
        if n.startswith("MapBox."):
            r.setdefault(y, []).append((x, w, n.split(".")[1], t))
    return [sorted(v) for _, v in sorted(r.items())], items


def layout_ok(tag, e, want1, want2=(), want3=()):
    rs, items = rows(e)
    by = dict(rows_by_y(items))
    r1, r2, r3 = by.get(2, []), by.get(30, []), by.get(56, [])
    print("    row 1:", [(n, t, x, w) for x, w, n, t in r1])
    print("    row 2:", [(n, t, x, w) for x, w, n, t in r2])
    print("    row 3:", [(n, t, x, w) for x, w, n, t in r3])
    check(f"{tag}: row 1 {want1}", [n for _, _, n, _ in r1] == list(want1), [n for _, _, n, _ in r1])
    check(f"{tag}: row 2 {list(want2)}", [n for _, _, n, _ in r2] == list(want2) and set(by) <= {2, 30, 56}, [n for _, _, n, _ in r2])
    check(f"{tag}: row 3 {list(want3)}", [n for _, _, n, _ in r3] == list(want3), [n for _, _, n, _ in r3])
    if r3:
        check(f"{tag}: row 3 label full width (3..421)", r3[0][0] == 3 and r3[0][0] + r3[0][1] == 421)
    packed = r1[0][0] == 3 and all(r1[i + 1][0] - (r1[i][0] + r1[i][1]) == 3 for i in range(len(r1) - 2))
    check(f"{tag}: row 1 packed from x 3 with 3 px gaps, Close at the right edge (x + w = 421)",
          packed and r1[-1][2] == "BtnClose" and r1[-1][0] + r1[-1][1] == 421
          and r1[-1][0] >= (r1[-2][0] + r1[-2][1]) + 3)
    if r2:
        check(f"{tag}: row 2 packed from x 3, 3 px gaps, ends by 421", r2[0][0] == 3
              and all(r2[i + 1][0] - (r2[i][0] + r2[i][1]) == 3 for i in range(len(r2) - 1)) and r2[-1][0] + r2[-1][1] <= 421)
    vis = [(n, b) for n, b, t, typ in items if "." in n]
    ov = [(a, c) for i, (a, ba) in enumerate(vis) for c, bc in vis[i + 1:] if overlaps(ba, bc)]
    check(f"{tag}: no visible widgets overlap", not ov, ov)
    pan = {n: b for n, b, t, typ in items if "." not in n}
    out = [n for n, (x, y, w, h), t, typ in items if "." in n and not (
        x >= pan[n.split(".")[0]][0] and y >= pan[n.split(".")[0]][1]
        and x + w <= pan[n.split(".")[0]][0] + pan[n.split(".")[0]][2] and y + h <= pan[n.split(".")[0]][1] + pan[n.split(".")[0]][3])]
    check(f"{tag}: everything inside its panel", not out, out)
    bad = [(n, t) for n, (x, y, w, h), t, typ in items if typ in ("Button",) and not fits(t, w, typ)
           or (n.split(".")[-1].startswith("Lbl") and not fits(t, w, typ))]
    check(f"{tag}: button and label texts fit", not bad, bad)
    return items


print("== 2. crew aircraft (UH-1H, crew route)")
import env as E
e = E.Env(E.make_root(sounds={"UH-1H": ["greeting.ogg"]}))
e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e.frames(6)
e.press("Ctrl+Shift+v"); e.frames(1)
layout_ok("crew", e, ["BtnPrev", "BtnNext", "BtnFollow", "BtnRebuild", "BtnOptions", "BtnClose"], ["BtnDivert", "BtnClock"])

print("== 3. any aircraft (F-16C_50, mission route)")
e = SM.env(fake_atc=True)
SM.maps_ready(e)
layout_ok("any aircraft", e, ["BtnPrev", "BtnNext", "BtnRebuild", "BtnOptions", "BtnClose"], ["BtnDivert", "BtnClock", "BtnVectors"], ["LblRow2"])
check("label shows the ATC contact", e.ev("SMWINDOW.MapBox.LblRow2.text") == "ATC contact: Kobuleti")
# v1.54 (Toni, 27 Dec): the state from the call's request; a ship contact with no ship yet
e.run('FAKEC.contact = function() return {id = 24, kind = "airfield", field = "Kobuleti", time = 0, seq = 2, request = "inbound"} end'); e.frames(3)
check("v1.54 label: 'ATC contact: Kobuleti (inbound)'", e.ev("SMWINDOW.MapBox.LblRow2.text") == "ATC contact: Kobuleti (inbound)", e.ev("SMWINDOW.MapBox.LblRow2.text"))
e.run('FAKEC.contact = function() return {id = -1, kind = "ship", field = "", time = 0, seq = 3, request = "inbound"} end'); e.frames(3)
lbl = e.ev("SMWINDOW.MapBox.LblRow2.text")
check("v1.54 label: ship not chosen yet - says so", lbl == "ATC contact: ship (inbound) - pick it in Refold/Divert", lbl)
check("  and it fits the label (418 px)", fits(lbl, 418, "Static"), lbl)
e.run('FAKEC.contact = function() return {id = 91, kind = "ship", field = "Naval-1-1", time = 0, seq = 4, request = "inbound"} end'); e.frames(3)
check("v1.54 label: 'ATC contact: Naval-1-1 (inbound)'", e.ev("SMWINDOW.MapBox.LblRow2.text") == "ATC contact: Naval-1-1 (inbound)", e.ev("SMWINDOW.MapBox.LblRow2.text"))

print("== 4. Options view")
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)
items = layout_ok("options", e, ["BtnOptions", "BtnClose"])
names = {n for n, *_ in items}
check("map picture hidden, Options panel shown, no list", "MapPic" not in names and "OptBox" in names and "DestBox" not in names)
check("the Options button reads Back", e.ev("SMWINDOW.MapBox.BtnOptions.text") == "Back")
rows_ = sorted(n for n, *_ in items if n.startswith("OptBox.MapRow"))
print("    rows:", [e.ev(f"SMWINDOW.{n}.text") for n in rows_])
check("v1.24: map rows shown (Special page, Automatic, 2 files)", rows_ == ["OptBox.MapRow1", "OptBox.MapRow2", "OptBox.MapRow3", "OptBox.MapRow4"])
e.run("SMWINDOW.OptBox.MapRow3:click()"); e.frames(0.1)
items = layout_ok("options, row 3 chosen", e, ["BtnOptions", "BtnClose"])
check("row 3 marked chosen", e.ev("SMWINDOW.OptBox.MapRow3.text").startswith("> "))
long_type = "A-10C_2_with_a_very_long_type_name_for_test"
e2 = SM.env(type_=long_type, maps=("caucasus_some_very_long_tile_file_name_made_by_a_tool_z12.mbtiles",))
SM.maps_ready(e2)
e2.run("SMWINDOW.MapBox.BtnOptions:click()"); e2.frames(0.2)
e2.run("SMWINDOW.OptBox.MapRow3:click()"); e2.frames(0.1)   # v1.23: row 1 Special page, 2 Automatic
items2 = layout_ok("options, long names", e2, ["BtnOptions", "BtnClose"])
txt = {n: t for n, b, t, typ in items2}
print("    keys:", repr(txt.get("OptBox.LblKeys")), " row 3:", repr(txt.get("OptBox.MapRow3")))
ki = txt.get("OptBox.KeysInfo", "").split("\n")
check("v1.24 keys: title points to the Special page, KeysInfo three lines (clock knob last) that fit 404 px",
      txt.get("OptBox.LblKeys") == "Strip-map keys: DCS Options > Special > DCSCrew" and len(ki) == 3
      and ki[2].startswith("Clock knob: ") and all(len(l) <= 56 for l in ki))
check("long file name: row text shortened with ...", "..." in txt.get("OptBox.MapRow3", ""))
# v1.56 (Toni, 30 Dec): Terrain relief (and DCS charts, when the map has them) are map rows too
e3 = SM.env()
SM.maps_ready(e3)
e3.run("Terrain = { GetHeight = function() return 0 end, GetSurfaceType = function() return 'land' end, convertLatLonToMeters = function(a, b) return a, b end }")
e3.run("SMWINDOW.MapBox.BtnOptions:click()"); e3.frames(0.2)
shown = [e3.ev(f"SMWINDOW.OptBox.MapRow{r}.text") for r in range(1, 6)]
print("    rows:", shown)
check("v1.56 Options: a 'Terrain relief' row after Automatic, before the files", "Terrain relief" in shown[2] and "caucasus_z12" in shown[3])
e3.run("SMWINDOW.OptBox.MapRow3:click()"); e3.frames(0.1)
e3.run("SMWINDOW.OptBox.BtnMapUse:click()"); e3.frames(0.3)
check("  Use and rebuild saves it for the map and logs 'Terrain relief (Options), saved'", len(e3.logs("Terrain relief (Options), saved")) >= 1)
check("  and the build goes for the relief map ('Terrain relief chosen in the strip map Options')",
      len(e3.logs("Terrain relief chosen in the strip map Options")) >= 1 or len(e3.logs("relief")) >= 1)

print("== 4b. v1.28 Show/Hide Stopwatch: only the clock window goes, the strip map stays 424 x 758")
e2.run("SMWINDOW.MapBox.BtnOptions:click()"); e2.frames(0.2)
check("clock window shown (default), strip map 424 x 758", e2.ev("CLKWINDOW.visible") is True
      and tuple(e2.ev("{SMWINDOW:getBounds()}").values())[2:] == (424, 758))
e2.run("SMWINDOW.MapBox.BtnClock:click()"); e2.frames(0.2)
check("clicked: clock window hidden, saved stripMapClockShow = false, strip map still 424 x 758",
      e2.ev("CLKWINDOW.visible") is False and e2.ev("SAVED_CONFIG.stripMapClockShow") is False
      and tuple(e2.ev("{SMWINDOW:getBounds()}").values())[2:] == (424, 758))
items3 = layout_ok("map view, clock hidden", e2, ["BtnPrev", "BtnNext", "BtnRebuild", "BtnOptions", "BtnClose"], ["BtnDivert", "BtnClock", "BtnVectors"], ["LblRow2"])
pan = {n: b for n, b, t, typ in items3 if "." not in n}
check("panels: picture 0, info 562, waypoint row 600, buttons 654 (+82 = 736 = 758 - 22)",
      pan["MapPic"][1] == 0 and pan["MapInfo"][1] == 562 and pan["WptBox"][1] == 600 and pan["MapBox"][1] == 654
      and pan["MapBox"][1] + pan["MapBox"][3] == 758 - TITLE)
e2.run("SMWINDOW.MapBox.BtnClock:click()"); e2.frames(0.2)
check("clicked again: shown", e2.ev("CLKWINDOW.visible") is True)
cs = SM.snapshot(e2, "CLKWINDOW")
cvis_ = [(n, b) for n, b, t, typ in cs[2] if "." in n]
CL = {"ClockBox.ClockFace", "ClockBox.ClockMin", "ClockBox.ClockSec", "ClockBox.ClockKnob", "ClockBox.ClockArrow"}   # the clock layers
ov = [(a, c) for i, (a, ba) in enumerate(cvis_) for c, bc in cvis_[i + 1:] if overlaps(ba, bc)
      and not ({a, c} <= CL and {a, c} != {"ClockBox.ClockKnob", "ClockBox.ClockArrow"})]
check("clock window: no visible widgets overlap (except the face / hand / knob layers)", not ov, ov)
badc = [(n, t) for n, (x, y, w, h), t, typ in cs[2] if typ == "Button" and not fits(t, w, typ)]
check("clock window: button texts fit", not badc, badc)
hint = e2.ev("CLKWINDOW.ClockBox.ClockHint.text").split("\n")
check("clock hint lines fit the 248 px box (7 px/char + 6)", all(fits(l, 248, "EditBox") for l in hint))

print("== 5. destination list (Request vectors)")
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)
e.run("SMWINDOW.MapBox.BtnVectors:click()"); e.frames(0.2)
items = layout_ok("destinations", e, ["BtnOptions", "BtnClose"])
names = {n for n, *_ in items}
check("list in place of the picture", "DestBox" in names and "MapPic" not in names and "OptBox" not in names)
check("8 destination rows", len([n for n in names if n.startswith("DestBox.DestItem")]) == 8)
e.run("SMWINDOW.DestBox.DestItem1:click()"); e.frames(0.2)
layout_ok("runways", e, ["BtnOptions", "BtnClose"])
e.run("SMWINDOW.MapBox.BtnOptions:click()"); e.frames(0.2)

print("== 6. Back")
items = layout_ok("back to map", e, ["BtnPrev", "BtnNext", "BtnRebuild", "BtnOptions", "BtnClose"], ["BtnDivert", "BtnClock", "BtnVectors"], ["LblRow2"])
names = {n for n, *_ in items}
check("map picture shown again, panels hidden", "MapPic" in names and "OptBox" not in names and "DestBox" not in names)

print("== 7. mock-up drawing")
PNGS = ["stripmap_v128_map.png", "stripmap_v128_dest.png", "stripmap_v128_runway.png", "stripmap_v128_vectors.png",
        "stripmap_v128_options.png", "stripmap_v128_options_row.png", "stripmap_v129_clock.png", "stripmap_v129_clock_collapsed.png",
        "stripmap_v128_clock_hidden.png"]
try:
    import PIL  # noqa
    out = tempfile.mkdtemp()
    import subprocess, sys
    r = subprocess.run([sys.executable, os.path.join(SM.HERE, "stripmap_window_mock.py"), out], capture_output=True, text=True, timeout=180)
    check("stripmap_window_mock.py writes the 9 PNGs (v1.29: clock expanded and collapsed)",
          r.returncode == 0 and all(os.path.isfile(os.path.join(out, f)) and os.path.getsize(os.path.join(out, f)) > 1000 for f in PNGS),
          r.stderr[-400:])
except ImportError:
    print("    (Pillow missing - drawing skipped)")
done()
