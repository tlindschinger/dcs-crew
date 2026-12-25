#!/usr/bin/env python3
"""Generates the DCS Options > Special > DCSCrew page (DCSCrew v1.23):
  mod/Mods/Services/DCSCrew/Options/options.dlg      the layout (DCS-ROLEX pattern: Window > containerPlugin Panel)
  mod/Mods/Services/DCSCrew/Options/optionsData.lua  the texts (cdata, "$NAME" in the .dlg)
The option names come from Common/Options/SpecialDefs.lua (read with lupa), so the page,
Options/optionsDb.lua and the hook (Common/Options/SpecialPage.lua) use one list.
Widget names: <option>EditBox / <option>ComboList / <option>CheckBox (v1.24) (DCS binds them to the option of that
name, as in DCS-ROLEX), labels <option>Label.

Layout, panel 974 x 680 (DCS-ROLEX: 974 x 600; v1.23: 620; v1.37: 680):
  title                                   y 10
  key help                                y 38
  column heads                            y 62
  7 key rows (label + 9 edit boxes; v1.28: no Menu column; v1.30: + Gazelle, step 25)  y 86 .. 260
  key help 2                              y 266
  second maps folder + F10 point key + units drop-down    y 298
  maps help                               y 326
  strip map clock key + clock shown/hidden y 354  (v1.24; v1.38: + Add beacon sound; v1.39: Crew runs in removed; v1.41: + Wheel Menu locks key presses)
  tiles help                              y 386
  14 map rows in 2 columns of 7           y 414 .. 606 (step 28)
  v1.24: crew on/off check boxes (v1.30: 5) y 614
  v1.37: crew calls - sideslip sensitivity + off, turn for track + off   y 644 (panel 680, was 650)
  v1.43: head select key + help                                             y 674 (panel 710)
The .dlg uses no globals (DCS may load it in an empty environment): a plain table
with numbers, like DCS-ROLEX's.
Use: python3 tools/make_options_dlg.py   (writes both files in place, CRLF)
"""
import os

from lupa import LuaRuntime

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..", "mod", "Mods", "Services", "DCSCrew")
DEFS = os.path.join(ROOT, "Common", "Options", "SpecialDefs.lua")
OUT_DLG = os.path.join(ROOT, "Options", "options.dlg")
OUT_DATA = os.path.join(ROOT, "Options", "optionsData.lua")

PANEL_W, PANEL_H = 974, 740     # v1.37: 680 (was 650) for the crew calls row; v1.43: 710 for the head row; v1.47: 740 (Balkans row)
LABEL_X, LABEL_W = 20, 110
COL_X0 = 135
HOTKEY_STEP, HOTKEY_W = 103, 100     # Ctrl+Shift+[ fits
NAV_STEP, NAV_W = 64, 60             # menu keys are short (w, a, Ctrl+w)


def col_xw(cols, i):
    x = COL_X0
    for c in cols[:i]:
        x += HOTKEY_STEP if c.kind == "hotkey" else NAV_STEP
    return x, (HOTKEY_W if cols[i].kind == "hotkey" else NAV_W)
ROW_Y0, ROW_STEP, ROW_H = 86, 25, 24     # v1.30: step 25 (was 30) for the seventh row (Gazelle)
TILE_Y0, TILE_STEP = 414, 28     # v1.24: 382 / 32 before the clock row
CLOCK_Y, TILES_HELP_Y = 354, 386
CREW_Y, CREW_STEP, CREW_W = 642, 165, 160     # v1.47: 614 before the Balkans row
CALLS_Y = 672     # v1.37: crew calls row (v1.47: was 644)
HEAD_Y = 702      # v1.43: head select key row (v1.47: was 674)     # v1.24: crew check boxes (v1.30: 5, was 205 / 200 for 4)
TILE_COLS = [(20, 140, 165, 290), (495, 140, 640, 310)]   # label x, label w, combo x, combo w


def load_defs():
    lua = LuaRuntime(unpack_returned_tuples=True)
    with open(DEFS, encoding="utf-8") as f:
        return lua.execute(f.read())


def lua_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def widget(name, kind, skin, x, y, w, h, text="", tooltip="", ind="\t\t\t\t\t"):
    extra = ""
    # v1.40 (Toni's v1.39 test, 19 Dec): DCS binds an option to the widget named <key>Checkbox (lower-case b, as in
    # DCS-SRS / DCS-ROLEX); "<key>CheckBox" showed the static "state" and was never saved
    if kind == "CheckBox":    # v1.24; ASSUMED: "state" is the initial tick (DCS binds the option value)
        extra = f'{ind}\t\t["state"] = true,\n'
    if kind == "EditBox":
        extra = (f'{ind}\t\t["acceptDecimalPoint"] = false,\n{ind}\t\t["multiline"] = false,\n'
                 f'{ind}\t\t["numeric"] = false,\n{ind}\t\t["password"] = false,\n{ind}\t\t["readOnly"] = false,\n')
    return (f'{ind}["{name}"] = {{\n'
            f'{ind}\t["params"] = {{\n'
            f'{ind}\t\t["bounds"] = {{ ["h"] = {h}, ["w"] = {w}, ["x"] = {x}, ["y"] = {y} }},\n'
            f'{ind}\t\t["enabled"] = true,\n'
            f'{extra}'
            f'{ind}\t\t["text"] = {lua_str(text)},\n'
            f'{ind}\t\t["tooltip"] = {lua_str(tooltip)},\n'
            f'{ind}\t\t["visible"] = true,\n'
            f'{ind}\t\t["zindex"] = 0,\n'
            f'{ind}\t}},\n'
            f'{ind}\t["skin"] = {skin},\n'
            f'{ind}\t["type"] = "{kind}",\n'
            f'{ind}}},\n')


SKINS = '''local EditBoxSkin = {
	["params"] = {
		["name"] = "editBoxSkin_loginNew",
	}
}

local CheckBoxSkin = {
	["params"] = {
		["name"] = "checkBoxSkin_options",
	}
}

local ComboListSkin = {
	["params"] = {
		["name"] = "comboListSkin_options",
	}
}

local TitleSkin = {
	["params"] = {
		["name"] = "staticOptionsTitleSkin",
	},
	["states"] = {
		["released"] = {
			[1] = {
				["text"] = {
					["horzAlign"] = {
						["type"] = "min"
					}
				}
			}
		}
	}
}

local LabelSkin = {
	["params"] = {
		["name"] = "staticOptionsCaptionSkin",
	}
}

local HelpSkin = {
	["params"] = {
		["name"] = "staticSkin2",
	},
	["states"] = {
		["released"] = {
			[1] = {
				["text"] = {
					["fontSize"] = 10,
					["horzAlign"] = {
						["type"] = "min"
					}
				}
			}
		}
	}
}
'''


def build():
    D = load_defs()
    rows = [D.ROWS[i] for i in range(1, len(D.ROWS) + 1)]
    cols = [D.COLS[i] for i in range(1, len(D.COLS) + 1)]
    terrains = [D.TERRAINS[i] for i in range(1, len(D.TERRAINS) + 1)]
    cdata = [("TITLE", "DCSCrew"),
             ("KEYS_HELP", "Keys: Ctrl/Shift/Alt + key, e.g. Ctrl+Shift+n (names: DCS World\\dxgui\\bind\\KeyNames.txt). "
                           "Window also opens the crew menu. Menu keys may be one key (w)."),
             ("KEYS_HELP2", "Aircraft rows: empty = as All aircraft, none = no key; Control empty = Ctrl+Shift+a. "
                            "Other aircraft: no DCSCrew crew."),
             ("MAPS_FOLDER", "Second maps folder"),
             ("MAPS_HELP", "Searched with Saved Games\\DCS\\DCSCrew\\Maps for .mbtiles files. "
                           "New files show in the lists after a DCS restart."),
             ("TILES_HELP", "Map tiles per map (Automatic = best cover). A pick in the strip map's Options wins "
                            "until set back to Use Special page setting.")]
    w = []
    add = w.append
    add(widget("dcsCrewTitleLabel", "Static", "TitleSkin", 20, 10, 400, 25, "$TITLE"))
    add(widget("keysHelpLabel", "Static", "HelpSkin", 20, 38, 930, 20, "$KEYS_HELP"))
    for i, c in enumerate(cols):
        name = "col" + c.id
        cdata.append(("COL_" + c.id.upper(), c.label))
        x, cw = col_xw(cols, i)
        add(widget(name + "Label", "Static", "HelpSkin", x, 62, cw, 20, "$COL_" + c.id.upper()))
    for r, row in enumerate(rows):
        y = ROW_Y0 + r * ROW_STEP
        cdata.append(("ROW_" + row.id.upper(), row.label))
        add(widget("row" + row.id + "Label", "Static", "LabelSkin", LABEL_X, y, LABEL_W, ROW_H, "$ROW_" + row.id.upper()))
        for i, c in enumerate(cols):
            if D.hasCell(row, c):
                key = D.keyName(row, c)
                x, cw = col_xw(cols, i)
                add(widget(key + "EditBox", "EditBox", "EditBoxSkin", x, y, cw, ROW_H,
                           tooltip=f"{row.label}: {c.label}"))
    add(widget("keysHelp2Label", "Static", "HelpSkin", 20, 266, 930, 20, "$KEYS_HELP2"))
    add(widget("mapsFolderLabel", "Static", "LabelSkin", 20, 298, 170, ROW_H, "$MAPS_FOLDER"))
    add(widget("mapsFolderEditBox", "EditBox", "EditBoxSkin", 195, 298, 250, ROW_H,
               tooltip="e.g. E:\\Maps (empty = only Saved Games\\DCS\\DCSCrew\\Maps)"))
    # v1.24: the F10 crosshair key (Common/Waypoint), default none
    cdata.append(("XHAIR", "F10 point key"))
    add(widget(D.XHAIR_KEY + "Label", "Static", "LabelSkin", 455, 298, 115, ROW_H, "$XHAIR"))
    add(widget(D.XHAIR_KEY + "EditBox", "EditBox", "EditBoxSkin", 572, 298, 100, ROW_H,
               tooltip="Shows the F10 map crosshair (Capture = the point under it). Empty = none"))
    cdata.append(("UNITS", "Units (no crew)"))
    add(widget(D.UNITS_KEY + "Label", "Static", "LabelSkin", 682, 298, 130, ROW_H, "$UNITS"))
    add(widget(D.UNITS_KEY + "ComboList", "ComboList", "ComboListSkin", 815, 298, 135, ROW_H,
               tooltip="Imperial / Metric for aircraft without a DCSCrew crew (radar vectors)"))
    add(widget("mapsHelpLabel", "Static", "HelpSkin", 20, 326, 930, 20, "$MAPS_HELP"))
    # v1.24: the strip map's elapsed-time clock (all aircraft)
    cdata.append(("CLOCK_KEY", "Strip map clock key"))
    cdata.append(("CLOCK_SHOW", "Clock"))
    add(widget(D.CLOCK_KEY + "Label", "Static", "LabelSkin", 20, CLOCK_Y, 170, ROW_H, "$CLOCK_KEY"))
    add(widget(D.CLOCK_KEY + "EditBox", "EditBox", "EditBoxSkin", 195, CLOCK_Y, 100, ROW_H,
               tooltip="Clock knob: start, stop, reset (none = no key)"))
    add(widget(D.CLOCK_SHOW + "Label", "Static", "LabelSkin", 310, CLOCK_Y, 60, ROW_H, "$CLOCK_SHOW"))
    add(widget(D.CLOCK_SHOW + "ComboList", "ComboList", "ComboListSkin", 375, CLOCK_Y, 110, ROW_H,
               tooltip="Elapsed-time clock above the strip map: Shown / Hidden"))
    # v1.38 (Toni, 17 Dec): "Add beacon sound" check box on the clock row (default ticked)
    bs = next(c for c in (D.CALLS[i] for i in range(1, len(D.CALLS) + 1)) if c.key == D.BEACON_SND)
    cdata.append(("CALL_" + D.BEACON_SND.upper(), bs.label))
    add(widget(D.BEACON_SND + "Checkbox", "CheckBox", "CheckBoxSkin", 795, CLOCK_Y, 160, ROW_H,
               "$CALL_" + D.BEACON_SND.upper(),
               tooltip="Tick: a mission without a beacon sound gets one when it loads, for DF beacons "
                       "(the .miz is not changed; SP / host). From the next mission"))
    # v1.41 (Toni, 19 Dec): "Wheel Menu locks key presses" check box on the clock row (default unticked)
    wl = next(c for c in (D.CALLS[i] for i in range(1, len(D.CALLS) + 1)) if c.key == D.WHEEL_LOCK)
    cdata.append(("CALL_" + D.WHEEL_LOCK.upper(), wl.label))
    add(widget(D.WHEEL_LOCK + "Checkbox", "CheckBox", "CheckBoxSkin", 500, CLOCK_Y, 285, ROW_H,
               "$CALL_" + D.WHEEL_LOCK.upper(),
               tooltip="Tick: while the wheel menu is open, the menu keys go to DCSCrew only, so a wheel key "
                       "can't also work a cockpit control (e.g. the Gazelle's D). Other keys still reach DCS. "
                       "DCS blocks the whole key: with Shift+w as a menu key, w is blocked too while the wheel is open"))
    add(widget("tilesHelpLabel", "Static", "HelpSkin", 20, TILES_HELP_Y, 930, 20, "$TILES_HELP"))
    half = 7     # v1.47: two columns of 7 as before; a 15th map (Balkans) gets an eighth row in the left column
    for n, t in enumerate(terrains):
        if n < 2 * half:
            colx = TILE_COLS[n // half]
            y = TILE_Y0 + (n % half) * TILE_STEP
        else:
            colx = TILE_COLS[0]
            y = TILE_Y0 + (half + n - 2 * half) * TILE_STEP
        key = D.tileKey(t.id)
        cdata.append(("MAP_" + t.id.upper(), t.label))
        add(widget(key + "Label", "Static", "LabelSkin", colx[0], y, colx[1], ROW_H, "$MAP_" + t.id.upper()))
        add(widget(key + "ComboList", "ComboList", "ComboListSkin", colx[2], y, colx[3], ROW_H,
                   tooltip=f"{t.label}: tile file for the strip map"))
    # v1.24: crew on/off per aircraft, one row of check boxes
    crews = [D.CREWS[i] for i in range(1, len(D.CREWS) + 1)]
    cdata.append(("CREW_ON", "Crew on:"))
    add(widget("crewOnLabel", "Static", "LabelSkin", LABEL_X, CREW_Y, LABEL_W, ROW_H, "$CREW_ON"))
    for n, c in enumerate(crews):
        key = D.crewKey(c)
        cdata.append(("CREW_" + c.id.upper(), c.label))
        add(widget(key + "Checkbox", "CheckBox", "CheckBoxSkin", COL_X0 + n * CREW_STEP, CREW_Y, CREW_W, ROW_H,
                   "$CREW_" + c.id.upper(),
                   tooltip=f"Untick: no {c.label} from the next mission (no voices, wheel items; strip map stays)"))
    # v1.37 (Toni, 17 Dec): crew calls, all aircraft - label, drop-down, "... off" check box, twice
    calls = {c.key: c for c in (D.CALLS[i] for i in range(1, len(D.CALLS) + 1))}
    tips = {
        D.SLIP_SENSE: "How long the slip ball must stay off centre before a sideslip call: Low 10 s, Med 4 s, High 2 s. From the next mission",
        D.SLIP_OFF: "Tick: sideslip calls start off (wheel Settings > Sideslip Calls turns them on). From the next mission",
        D.TURN_DEG: "Turn left / right for track when the target is this far off the track. From the next mission",
        D.TURN_OFF: "Tick: turn for track calls start off (wheel Settings > Turn Cues turns them on). From the next mission",
    }
    # (label x, label w, combo x, combo w, box x, box w) per pair
    for (sense, off), (lx, lw, cx, cw, bx, bw) in [((D.SLIP_SENSE, D.SLIP_OFF), (20, 190, 215, 120, 345, 160)),
                                                  ((D.TURN_DEG, D.TURN_OFF), (520, 115, 640, 90, 740, 210))]:
        c = calls[sense]
        cdata.append(("CALL_" + sense.upper(), c.label))
        add(widget(sense + "Label", "Static", "LabelSkin", lx, CALLS_Y, lw, ROW_H, "$CALL_" + sense.upper()))
        add(widget(sense + "ComboList", "ComboList", "ComboListSkin", cx, CALLS_Y, cw, ROW_H, tooltip=tips[sense]))
        b = calls[off]
        cdata.append(("CALL_" + off.upper(), b.label))
        add(widget(off + "Checkbox", "CheckBox", "CheckBoxSkin", bx, CALLS_Y, bw, ROW_H, "$CALL_" + off.upper(),
                   tooltip=tips[off]))
    # v1.43 (Toni, 19 Dec): head select key (wheel slices by head movement)
    cdata.append(("HEAD_KEY", "Head select key"))
    cdata.append(("HEAD_HELP", "Look at a slice, Select. TrackIR / VR."))   # v1.49: shorter, for the stopwatch key
    add(widget(D.HEAD_KEY + "Label", "Static", "LabelSkin", 20, HEAD_Y, 135, ROW_H, "$HEAD_KEY"))
    add(widget(D.HEAD_KEY + "EditBox", "EditBox", "EditBoxSkin", 160, HEAD_Y, 100, ROW_H,
               tooltip="Head select: the wheel opens, the view now is the centre; turn your head a little toward a "
                       "slice (up = top slice) and press Select. none = no key"))
    add(widget("headHelpLabel", "Static", "HelpSkin", 275, HEAD_Y, 320, 20, "$HEAD_HELP"))
    # v1.49 (Toni, 23 Dec): Show/Hide Stopwatch key, on the head select row
    cdata.append(("CLOCKSHOW_KEY", "Show/Hide Stopwatch key"))
    add(widget(D.CLOCKSHOW_KEY + "Label", "Static", "LabelSkin", 610, HEAD_Y, 230, ROW_H, "$CLOCKSHOW_KEY"))
    add(widget(D.CLOCKSHOW_KEY + "EditBox", "EditBox", "EditBoxSkin", 845, HEAD_Y, 105, ROW_H,
               tooltip="Shows or hides the stopwatch (all aircraft; none = no key)"))
    body = "".join(w)
    dlg = ("-- DCSCrew v1.24: DCS Options > Special > DCSCrew (generated by tools/make_options_dlg.py - edit that)\n"
           "-- Pattern: DCS-ROLEX's Options\\options.dlg (Window > containerPlugin Panel; widget <option>EditBox /\n"
           "-- <option>ComboList). ASSUMED (not tested in DCS): the skin names, taken from DCS-ROLEX\n"
           "-- (editBoxSkin_loginNew, comboListSkin_options, staticOptionsCaptionSkin, staticOptionsTitleSkin,\n"
           "-- staticSkin2) exist in the DCS version in use; v1.24: checkBoxSkin_options (DCS's own options\n"
           "-- pages) and the <option>CheckBox binding.\n\n"
           + SKINS +
           "\ndialog = {\n"
           "\t[\"children\"] = {\n"
           "\t\t[\"containerPlugin\"] = {\n"
           "\t\t\t[\"children\"] = {\n"
           + body.replace("\n", "\n").replace("\t\t\t\t\t", "\t\t\t\t") +
           "\t\t\t},\n"
           "\t\t\t[\"type\"] = \"Panel\",\n"
           "\t\t\t[\"skin\"] = {\n\t\t\t\t[\"params\"] = {\n\t\t\t\t\t[\"name\"] = \"panelSkin\",\n\t\t\t\t},\n\t\t\t},\n"
           "\t\t\t[\"params\"] = {\n"
           "\t\t\t\t[\"enabled\"] = true,\n"
           f"\t\t\t\t[\"bounds\"] = {{ [\"x\"] = 0, [\"y\"] = 0, [\"w\"] = {PANEL_W}, [\"h\"] = {PANEL_H} }},\n"
           "\t\t\t\t[\"visible\"] = true,\n\t\t\t\t[\"tooltip\"] = \"\",\n\t\t\t\t[\"zindex\"] = 2,\n\t\t\t\t[\"text\"] = \"\",\n"
           "\t\t\t},\n"
           "\t\t},\n"
           "\t},\n"
           "\t[\"type\"] = \"Window\",\n"
           "\t[\"skin\"] = {\n\t\t[\"params\"] = {\n\t\t\t[\"name\"] = \"windowSkin\",\n\t\t},\n\t},\n"
           "\t[\"params\"] = {\n"
           "\t\t[\"bounds\"] = { [\"h\"] = 851, [\"w\"] = 1135, [\"x\"] = 0, [\"y\"] = 0 },\n"
           "\t\t[\"draggable\"] = true,\n\t\t[\"enabled\"] = true,\n\t\t[\"hasCursor\"] = true,\n"
           "\t\t[\"lockFlow\"] = false,\n\t\t[\"modal\"] = false,\n\t\t[\"text\"] = \"dialog\",\n\t\t[\"zOrder\"] = 1,\n"
           "\t},\n"
           "}\n")
    # v1.36: plain strings, no _() - DCS's dictionary translated "Sandbox" to "Bunker 1" (Toni's v1.35 log)
    data = ("-- DCSCrew v1.24: texts of DCS Options > Special > DCSCrew (generated by tools/make_options_dlg.py)\n"
            "-- v1.36: plain strings, not run through DCS's gettext _() (it changes short words: Sandbox -> Bunker 1)\n"
            "cdata = {\n" + "".join(f"\t{k} = {lua_str(v)},\n" for k, v in cdata) + "}\n")
    return dlg, data


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="ascii", newline="\r\n") as f:
        f.write(text)


if __name__ == "__main__":
    dlg, data = build()
    write(OUT_DLG, dlg)
    write(OUT_DATA, data)
    print("wrote", OUT_DLG, "and", OUT_DATA)
