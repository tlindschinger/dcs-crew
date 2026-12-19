#!/usr/bin/env python3
"""Generates mod/Mods/Services/DCSCrew/Common/StripMap/StripMapWindow.dlg and (v1.28)
StripMap/ClockWindow.dlg (DCSCrew v1.24 - v1.28).

v1.28 strip map window, 424 x 758 (22 title bar + 736); the clock is its own window now:
  MapPic   the leg picture                                   y 0..560
  OptBox   Options panel, in place of the picture (hidden)   y 0..560
  DestBox  destination / runway list for Divert and Request vectors, in place of the picture (hidden)
  MapInfo  status lines                                      y 562..598
  WptBox   manual waypoint row (Common/Waypoint/Waypoint.lua wires it)  y 600..652
  MapBox   three button rows                                 y 654..736
           row 1: Prev Leg, Next Leg (v1.27), Follow, Rebuild, Options (Back), Close  (the hook packs the visible ones)
           row 2: Divert, Show/Hide Stopwatch (v1.28), Request vectors / Cancel vectors
           row 3: LblRow2 (why Divert / vectors are off, or the vectors state), full width (v1.28: the
                  stopwatch button left too little room for it in row 2)
v1.28 clock window ClockWindow.dlg, 424 x 186 (22 title bar + 164): the ClockBox panel (face, hands,
knob, readout, Hide button), draggable on its own.
Only Button, EditBox, Static and Panel widgets, as in v1.20 (no ComboList).
v1.24 Options panel: the map list is a column of clickable rows (MapRow1..8, row 8 = More... when
there are more pages); path box + Use stay. v1.28: the Clock button is gone (now Show/Hide Stopwatch).
Use: python3 tools/make_stripmap_dlg.py   (writes both .dlg files in place)
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SM_DIR = os.path.join(HERE, "..", "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
OUT = os.path.join(SM_DIR, "StripMapWindow.dlg")
CLOCK_OUT = os.path.join(SM_DIR, "ClockWindow.dlg")          # v1.28
W = 424
CLOCK_H = 164                       # v1.24: the clock strip (v1.28: the clock window's body)
CLOCK_PX = 160                      # face / hand pictures (Clock/make_clock.py --size)
KNOB_X, KNOB_Y, KNOB_R = 19, 141, 15   # knob centre and radius in the face picture (make_clock.py KNOB)
PIC_Y = 0                           # v1.28: was CLOCK_H + 2 (the clock is its own window)
PIC_W, PIC_H = 420, 560
INFO_Y, INFO_H = PIC_Y + PIC_H + 2, 36
WPT_Y, WPT_H = INFO_Y + INFO_H + 2, 52
BOX_Y, BOX_H = WPT_Y + WPT_H + 2, 82      # v1.28: three rows (was 56)
CLOCK_WIN_H = CLOCK_H + 22
CLOCK_SMALL_W = 2 + CLOCK_PX + 2     # v1.29: text panel hidden - just the face (StripMap.lua CLOCK_SMALL_W)
ARROW_S = 22                        # v1.29: the panel arrow, lower right of the face
ARROW_X = ARROW_Y = 2 + CLOCK_PX - ARROW_S - 2
PANEL_BG = "0x0000004d"             # v1.29: text panel boxes at 30 % (was 0x000000a0)
WIN_H = BOX_Y + BOX_H + 22
MAP_ROWS, DEST_ROWS = 8, 12


def q(s): return s.replace("\\", "\\\\").replace('"', '\\"')


def editbox(name, x, y, w, h=24, text="", readonly=True, multiline=False, bg="0x000000a0", tab=80, visible=True, tip="", ind=16, font=12):
    p = " " * ind
    return f'''{p}["{name}"] = {{
{p}    ["params"] = {{
{p}        ["acceptDecimalPoint"] = false,
{p}        ["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},
{p}        ["enabled"] = true,
{p}        ["multiline"] = {str(multiline).lower()},
{p}        ["numeric"] = false,
{p}        ["password"] = false,
{p}        ["readOnly"] = {str(readonly).lower()},
{p}        ["tabOrder"] = {tab},
{p}        ["text"] = "{q(text)}",
{p}        ["textWrapping"] = {str(multiline).lower()},
{p}        ["tooltip"] = "{q(tip)}",
{p}        ["visible"] = {str(visible).lower()},
{p}        ["zindex"] = 0
{p}    }},
{p}    ["skin"] = {{
{p}        ["params"] = {{ ["name"] = "editBoxNew" }},
{p}        ["states"] = {{
{p}            ["released"] = {{
{p}                [1] = {{
{p}                    ["bkg"] = {{ ["center_center"] = "{bg}" }},
{p}                    ["text"] = {{ ["font"] = "CONSOLA.TTF", ["fontSize"] = {font}, ["lineHeight"] = {font - 1} }}
{p}                }}
{p}            }}
{p}        }}
{p}    }},
{p}    ["type"] = "EditBox"
{p}}},
'''


def label(name, x, y, w, text="", h=24, tip="", visible=True, multiline=False, font=12):
    return editbox(name, x, y, w, h, text, True, multiline, tip=tip, visible=visible, font=font)


def edit(name, x, y, w, tip="", tab=81):
    return editbox(name, x, y, w, 24, "", False, False, bg="0x202020e0", tab=tab, tip=tip)


def button(name, x, y, w, text, tip="", h=24, visible=True, ind=16):
    p = " " * ind
    return f'''{p}["{name}"] = {{
{p}    ["params"] = {{
{p}        ["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},
{p}        ["enabled"] = true,
{p}        ["tabOrder"] = 0,
{p}        ["text"] = "{q(text)}",
{p}        ["tooltip"] = "{q(tip)}",
{p}        ["visible"] = {str(visible).lower()},
{p}        ["zindex"] = 1
{p}    }},
{p}    ["skin"] = {{ ["params"] = {{ ["name"] = "buttonSkinAwacs" }} }},
{p}    ["type"] = "Button"
{p}}},
'''


def panel(name, y, h, children, visible=True):
    return f'''        ["{name}"] = {{
            ["children"] = {{
{children}            }},
            ["params"] = {{
                ["bounds"] = {{ ["h"] = {h}, ["w"] = {W}, ["x"] = 0, ["y"] = {y} }},
                ["enabled"] = true,
                ["text"] = "",
                ["tooltip"] = "",
                ["visible"] = {str(visible).lower()},
                ["zindex"] = 0
            }},
            ["skin"] = {{ ["params"] = {{ ["name"] = "panelSkin" }} }},
            ["type"] = "Panel"
        }},
'''


pic = f'''        ["MapPic"] = {{
            ["params"] = {{
                ["bounds"] = {{ ["h"] = {PIC_H}, ["w"] = {PIC_W}, ["x"] = 2, ["y"] = {PIC_Y} }},
                ["enabled"] = true,
                ["text"] = "",
                ["tooltip"] = "",
                ["visible"] = true,
                ["zindex"] = 0
            }},
            ["skin"] = {{
                ["params"] = {{ ["name"] = "staticSkin" }},
                ["states"] = {{
                    ["released"] = {{
                        [1] = {{ ["bkg"] = {{ ["center_center"] = "0x203040ff" }} }}
                    }}
                }}
            }},
            ["type"] = "Static"
        }},
'''

# Options panel
o = ""
# v1.23: the keys are set on DCS Options > Special > DCSCrew (no key boxes / Apply here);
# the panel shows them and keeps the map-tile chooser
o += label("LblKeys", 10, 6, 404, "Strip-map keys: DCS Options > Special > DCSCrew", tip="Map on/off, the Prev / Next leg keys and the clock knob key are set on the Special page")
o += label("KeysInfo", 10, 34, 404, "", h=48, multiline=True, tip="The keys in use now")
o += label("LblMaps", 10, 92, 404, "Map tiles", tip="Click a row to choose, then Use and rebuild")
# v1.24: one clickable row per choice (Special page setting, Automatic, the files); row 8 = More... when paged
for i in range(1, MAP_ROWS + 1):
    o += button(f"MapRow{i}", 10, 120 + 26 * (i - 1), 404, "", "Click to choose this map-tile setting (Use and rebuild saves it)", visible=False)
o += edit("EditMapPath", 10, 332, 336, "Full path of an .mbtiles file in any folder (Ctrl+V pastes), then Use", 84)
o += button("BtnPathUse", 352, 332, 62, "Use", "Use the file in the box for this map and rebuild")
o += button("BtnMapUse", 10, 362, 160, "Use and rebuild", "Save the choice for this map and build the maps with it")
o += button("BtnMethod", 254, 362, 160, "Picture method", "Try the next way of showing the picture (for testing)")
# v1.28: BtnClock gone (Show/Hide Stopwatch on the map page); OptInfo moved up into its place
o += label("OptInfo", 10, 392, 404, "", h=162, multiline=True)

# v1.24: the elapsed-time clock strip (v1.28: in its own window, ClockWindow.dlg). Face, minute hand and seconds hand are three
# pictures of the same size laid over each other (Clock/clock_*.png); the knob is a button over the
# knob drawn in the face (lower left).
def static(name, x, y, w, h, z, ind=16):
    p = " " * ind
    return f'''{p}["{name}"] = {{
{p}    ["params"] = {{
{p}        ["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},
{p}        ["enabled"] = true,
{p}        ["text"] = "",
{p}        ["tooltip"] = "",
{p}        ["visible"] = true,
{p}        ["zindex"] = {z}
{p}    }},
{p}    ["skin"] = {{
{p}        ["params"] = {{ ["name"] = "staticSkin" }},
{p}        ["states"] = {{ ["released"] = {{ [1] = {{ ["bkg"] = {{ ["center_center"] = "0x00000000" }} }} }} }}
{p}    }},
{p}    ["type"] = "Static"
{p}}},
'''


c = ""
c += static("ClockFace", 2, 2, CLOCK_PX, CLOCK_PX, 0)
c += static("ClockMin", 2, 2, CLOCK_PX, CLOCK_PX, 1)
c += static("ClockSec", 2, 2, CLOCK_PX, CLOCK_PX, 2)
kb = button("ClockKnob", 2 + KNOB_X - KNOB_R, 2 + KNOB_Y - KNOB_R, 2 * KNOB_R, "",
            "Knob: start, stop, reset (key: Special page)", h=2 * KNOB_R)
c += kb.replace('["zindex"] = 1', '["zindex"] = 3')
# v1.29: arrow at the face's lower right (over the screw, clear of the knob at the lower left): shows / hides
# the text panel on the right; the window is then CLOCK_SMALL_W wide (just the face). Above the face like the knob.
ab = button("ClockArrow", ARROW_X, ARROW_Y, ARROW_S, "<", "Hide / show the text panel (the window shrinks to the clock)", h=ARROW_S)
c += ab.replace('["zindex"] = 1', '["zindex"] = 3')
# v1.29: text panel boxes at 30 % background (0x4d), text unchanged
c += editbox("ClockTitle", 172, 6, 192, 24, "Elapsed time", bg=PANEL_BG, tip="Runs on DCS time: stops when paused, right at accelerated time")
c += button("ClockHide", 368, 6, 52, "Hide", "Hide the stopwatch (it keeps running; Show/Hide Stopwatch on the strip map)")   # v1.28
c += editbox("ClockRead", 172, 32, 248, 28, "0:00", bg=PANEL_BG, tip="Minutes:seconds since start", font=20)
c += editbox("ClockState", 172, 62, 248, 24, "Reset - knob: start", bg=PANEL_BG)
c += editbox("ClockHint", 172, 90, 248, 70, "", multiline=True, bg=PANEL_BG)

# v1.24: manual waypoint row (widgets wired by waypoint_dev's Common/Waypoint/WaypointUI.lua)
wp = ""
wp += editbox("LblWpt", 3, 2, 80, 24, "Manual WP:", tab=0)           # v1.26 (was edited in the .dlg)
wp += edit("WptEdit", 86, 2, 153, "F10 Alt+click copy (Ctrl+V), lat/long, MGRS or x/z", 85)
wp += button("WptTag", 242, 2, 56, "None", "Tag: None / TGT / IP / LZ / PZ / HOME")
wp += button("WptCheck", 301, 2, 56, "Check", "Show the position before use")
wp += button("WptUse", 360, 2, 61, "Use", "Use as Direct-to")
wp += label("WptInfo", 3, 28, 418, "", h=22)

# Destination list (Divert / Request vectors)
d = ""
d += label("LblDest", 10, 6, 404, "Nearest airfields, FARPs and ships")
for i in range(1, DEST_ROWS + 1):
    d += button(f"DestItem{i}", 10, 34 + 28 * (i - 1), 404, "", "", visible=False)
d += button("BtnDestMore", 10, 376, 404, "More...", "Next page of the list", visible=False)
d += label("DestInfo", 10, 408, 404, "", h=146, multiline=True)

b = ""
# v1.27: "Prev Leg" / "Next Leg" (72 px; also the crew's DCT Waypoint to the leg's end waypoint)
for n, t, x, w, tip in [("BtnPrev", "Prev Leg", 3, 72, "Previous leg; the crew steers to its end waypoint (key: see Options)"),
                        ("BtnNext", "Next Leg", 78, 72, "Next leg; the crew steers to its end waypoint (key: see Options)"),
                        ("BtnFollow", "Follow", 153, 56, "Show the leg you are flying (selected waypoint or nearest leg)"),
                        ("BtnRebuild", "Rebuild", 212, 64, "Build the maps again from the current route"),
                        ("BtnOptions", "Options", 279, 64, "Map options: keys, map tiles, picture method (Back returns to the map)"),
                        ("BtnClose", "Close", 373, 48, "Hide the map window")]:
    b += button(n, x, 2, w, t, tip)
b += button("BtnDivert", 3, 30, 64, "Divert", "Strip map from here to a destination (crew aircraft: the crew's active target)")
# v1.28: the stopwatch window on / off (it keeps running when hidden); Request vectors 128 (8 px/char + 8)
b += button("BtnClock", 70, 30, 160, "Show/Hide Stopwatch", "Show or hide the elapsed-time clock window (also on the Special page)")
b += button("BtnVectors", 233, 30, 128, "Request vectors", "Vectors to a three-mile final (needs an ATC contact first)")
b += label("LblRow2", 3, 56, 418, "", tip="")             # v1.28: own row (was right of the buttons)



def window(header, h, title, z, children):
    return f'''{header}
dialog = {{
    ["type"] = "Window",
    ["params"] = {{
        ["bounds"] = {{ [1] = {{ ["h"] = {h}, ["w"] = {W}, ["x"] = 0, ["y"] = 0 }} }},
        ["draggable"] = true,
        ["enabled"] = true,
        ["hasCursor"] = true,
        ["lockFlow"] = false,
        ["modal"] = false,
        ["offscreen"] = false,
        ["resizable"] = false,
        ["zOrder"] = {z},
        ["text"] = "{title}"
    }},
    ["skin"] = {{
        ["params"] = {{ ["name"] = "windowSkin" }},
        ["skins"] = {{
            ["header"] = {{
                ["skinData"] = {{
                    ["params"] = {{
                        ["hasCloseButton"] = false,
                        ["insets"] = {{ ["bottom"] = 2, ["left"] = 2, ["right"] = 2, ["top"] = 2 }}
                    }},
                    ["states"] = {{
                        ["released"] = {{
                            [1] = {{ ["bkg"] = {{ ["center_center"] = "0x00000066" }}, ["text"] = {{ ["color"] = "0xffffffaa" }} }},
                            [2] = {{ ["bkg"] = {{ ["center_center"] = "0x00000066" }}, ["text"] = {{ ["color"] = "0xffffffaa" }} }}
                        }}
                    }}
                }}
            }}
        }},
        ["states"] = {{
            ["released"] = {{ [1] = {{ ["bkg"] = {{ ["center_center"] = "0x00000000" }} }} }}
        }}
    }},
    ["children"] = {{
{children}    }}
}}
'''


SM_HEADER = f'''-- StripMapWindow.dlg  (DCSCrew v1.28 clock in its own window, v1.24 waypoint row, v1.23 Options panel, v1.21; made by tools/make_stripmap_dlg.py - size must match MAP_W/MAP_H in StripMap.lua: {W} x {WIN_H})
-- Strip-map window: the leg picture (MapPic), the options panel (OptBox) or the destination list (DestBox) in the
-- same place, a status line, the manual waypoint row (WptBox) and three button rows (row 2: Divert,
-- Show/Hide Stopwatch, Request vectors; row 3: a status label).'''
CLOCK_HEADER = f'''-- ClockWindow.dlg  (DCSCrew v1.29 panel arrow ClockArrow, text boxes at 30 % background; v1.28; made by tools/make_stripmap_dlg.py - size must match CLOCK_W/CLOCK_H in StripMap.lua: {W} x {CLOCK_WIN_H})
-- The strip map's elapsed-time clock (StripMapClock.lua) in its own draggable window: the ClockBox panel with the
-- face and hand pictures laid over each other, the knob button, the readout and a Hide button. v1.29: ClockArrow
-- (face, lower right) hides / shows the text panel; then the window is {CLOCK_SMALL_W} wide (StripMap.lua sets it).
-- ASSUMED (not tested in DCS): the hand PNGs keep their transparency over the face in this window too.'''
out = window(SM_HEADER, WIN_H, "Strip map", 111,
             f'''{pic}{panel("OptBox", PIC_Y, PIC_H, o, visible=False)}{panel("DestBox", PIC_Y, PIC_H, d, visible=False)}{editbox("MapInfo", 0, INFO_Y, W, INFO_H, multiline=True, ind=8)}{panel("WptBox", WPT_Y, WPT_H, wp)}{panel("MapBox", BOX_Y, BOX_H, b)}''')
clock_out = window(CLOCK_HEADER, CLOCK_WIN_H, "Stopwatch", 112, panel("ClockBox", 0, CLOCK_H, c))
with open(OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(out)
print("wrote", os.path.normpath(OUT), "window", W, "x", WIN_H)
with open(CLOCK_OUT, "w", encoding="utf-8", newline="\n") as f:
    f.write(clock_out)
print("wrote", os.path.normpath(CLOCK_OUT), "window", W, "x", CLOCK_WIN_H)
