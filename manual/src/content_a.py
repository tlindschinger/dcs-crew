"""Front matter and chapters 1-4."""
from lib import *


def cover(m):
    d = m.d
    t = d.add_table(rows=1, cols=1); no_borders(t)
    c = t.rows[0].cells[0]; shade(c, "1F3A5F")
    tr = t.rows[0]._tr.get_or_add_trPr(); hh = OxmlElement("w:trHeight")
    hh.set(qn("w:val"), str(int(9.5 * 567))); hh.set(qn("w:hRule"), "exact"); tr.append(hh)
    p = c.paragraphs[0]; p.paragraph_format.space_before = Pt(70); p.paragraph_format.left_indent = Cm(0.8)
    r = p.add_run("DCSCrew"); r.bold = True; r.font.size = Pt(40); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    p = c.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8)
    r = p.add_run("User Manual"); r.font.size = Pt(24); r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
    p = c.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8); p.paragraph_format.space_before = Pt(14)
    r = p.add_run("AI crew members for DCS World"); r.font.size = Pt(13); r.font.color.rgb = RGBColor(0xD0, 0xDA, 0xE8)
    for _ in range(3): d.add_paragraph()
    for txt, sz, b in (("Version 1.0 Public Release", 16, True), ("Applies to DCSCrew 1.0", 12, False),
                       ("December 2026", 11, False)):
        p = d.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8)
        r = p.add_run(txt); r.font.size = Pt(sz); r.bold = b; r.font.color.rgb = ACCENT
    for _ in range(2): d.add_paragraph()
    p = d.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8)
    add_runs(p, "Covers: Mosquito FB Mk VI navigator - UH-1H, Mi-8MTV2, OH-6A and SA342 Gazelle copilots - "
                "strip maps for all aircraft", size=10, color=GREY)
    for _ in range(9): d.add_paragraph()
    p = d.add_paragraph(); p.paragraph_format.left_indent = Cm(0.8)
    add_runs(p, "Author of the mod: Toni. DCSCrew is a free community modification. It is not a product of, "
                "and is not endorsed by, Eagle Dynamics or the developers of the aircraft modules.", size=8.5, color=GREY)


def revision(m):
    m.pagebreak()
    p = m.d.add_paragraph(); r = p.add_run("Revision and applicability"); r.bold = True; r.font.size = Pt(15); r.font.color.rgb = ACCENT
    m.table(["Manual version", "DCSCrew version", "Date", "Description"],
            [["1.0 Public Release", "1.0", "December 2026", "First release."]],
            [3.6, 2.6, 3.0, 7.4])
    m.p("**Applicability.** This manual applies to DCSCrew version 1.0.")
    m.p("**Conventions used in this manual.**")
    m.table(["Item", "Meaning"], [
        ["**Bold text**", "A menu item, button or label exactly as it appears in DCS or in the crew window."],
        ["Menu > Item", "A path through the wheel menu, for example **Divert > Tune Radios > ADF to Beacon**."],
        ["`Monospace`", "A file, folder, configuration value, key name or log line."],
        ["\"Quoted text\"", "A crew voice call or a text message as shown in DCS."],
        ["Saved Games\\DCS", "Your DCS user folder. With the open beta it can be named `DCS.openbeta`."],
    ], [4.0, 12.6])
    m.p("This manual uses three types of advisory box, as in aircraft flight manuals:")
    m.box("WARNING", "A procedure or condition that can cause loss of control of the aircraft if you do not follow it. In DCSCrew this applies when the crew moves the flight controls.")
    m.box("CAUTION", "A procedure or condition that can stop DCSCrew from working, delete your settings or give wrong results if you do not follow it.")
    m.box("NOTE", "Information that helps you use a function or explains how it operates.")


# ---------------------------------------------------------------- chapter 1
def ch1(m):
    m.h(1, "1 Introduction")
    m.h(2, "1.1 What DCSCrew is", False)
    m.p("DCSCrew is a free modification for DCS World. It adds AI crew members to aircraft that have no crew AI "
        "of their own. The crew member:")
    m.bullets(["Gives recorded voice calls and short text messages.",
               "Tunes the radios and helps you navigate.",
               "Monitors the engine and flight limits.",
               "In some aircraft, flies the aircraft when you ask."])
    m.p("You give orders through a radial wheel menu in a small crew window. DCSCrew also draws strip maps of your "
        "route for all aircraft.")
    m.p("Toni, an air-ambulance helicopter pilot, wrote DCSCrew. The calls and procedures follow normal two-crew "
        "practice. The crew member states what he does, reads back frequencies and hands back control with a clear call.")
    m.h(2, "1.2 Supported aircraft", False)
    m.table(["Aircraft (DCS module)", "Crew member", "Main tasks"], [
        ["Mosquito FB Mk VI", "Navigator", "Navigation calls, R1155 and T1154 radios, bomb run with drop cues, altitude and wings-level control, fuel and tank reports"],
        ["UH-1H Huey", "Copilot and crew chief", "Navigation, radios, approach and hover calls, limit calls, drift calls from the crew chief, LZ brief"],
        ["Mi-8MTV2", "Copilot and flight engineer", "Navigation, R-863 / R-828 / Jadro / ARK-9 / ARK-UD radios, approach and hover calls, limit calls"],
        ["OH-6A (community mod)", "Copilot", "Navigation, UHF / FM / ADF radios, limit calls, altitude and wings-level control (Control)"],
        ["SA342 Gazelle (M, L, Mistral, Minigun)", "Copilot", "Navigation, radios, NADIR entry, hover hold, level-flight hold (Control - Level Flt)"],
        ["Any other aircraft", "No crew", "Strip map with route, divert maps, stopwatch and (single player / own server) radar vectors"],
    ], [4.4, 3.4, 8.8])
    m.p("You can switch off the crew for each aircraft type on the Special options page (see 4.5). An aircraft "
        "with its crew switched off operates as \"Any other aircraft\".")
    m.h(2, "1.3 Licence and home use", False)
    m.p("DCSCrew is free. It is for personal, non-commercial use with DCS World at home. Do not sell it. Do not "
        "include it with paid products. DCSCrew is not affiliated with Eagle Dynamics or with the developers of "
        "the aircraft modules. DCS World and the modules are the property of their owners.")
    m.p("The package contains third-party components with their own licences:")
    m.bullets(["The MIST mission scripting library.",
               "A portable Python 3.12 with the Pillow imaging library, for the strip-map helper."])
    m.p("The terms of their source apply to map tile files (MBTiles) that you add.")
    m.h(2, "1.4 Development history", False)
    m.p("This is an upgrade to my previous NavigatorAI script, released January 2026.")


# ---------------------------------------------------------------- chapter 2
def ch2(m):
    m.h(1, "2 Installation and removal")
    m.h(2, "2.1 Package contents", False)
    m.p("The DCSCrew zip file contains two folders, `Mods` and `Scripts`. Their layout is the same as in your "
        "Saved Games\\DCS folder:")
    m.mono([
        "Saved Games\\DCS\\",
        "  Mods\\Services\\DCSCrew\\          the mod (crew scripts, sounds, strip map, Python)",
        "    Common\\                        shared core, strip-map helper, tools",
        "    Python\\                        portable Python 3.12 with Pillow",
        "    Set up autoexec.cfg for DCSCrew.bat",
        "    Install Python for DCSCrew.bat",
        "  Scripts\\Hooks\\DCSCrew_hook.lua   the file DCS loads at start",
    ])
    m.p("DCSCrew makes these files and folders when it runs:")
    m.table(["Location", "Content"], [
        ["`Saved Games\\DCS\\Config\\DCSCrewConfig.lua`", "Your settings (keys, units, options)."],
        ["`Saved Games\\DCS\\Logs\\DCSCrew.log`", "The DCSCrew log. DCSCrew writes it in each session."],
        ["`Saved Games\\DCS\\DCSCrew\\Maps\\`", "The folder for your MBTiles map files."],
        ["`Saved Games\\DCS\\DCSCrew\\StripMap\\`", "Work files of the strip-map helper, with `helper_log.txt`."],
    ], [7.6, 9.0])
    m.h(2, "2.2 Installing DCSCrew", False)
    m.steps([
        "Close DCS World.",
        "Unzip the DCSCrew package to a temporary folder.",
        "Copy the `Mods` and `Scripts` folders from the package into `Saved Games\\DCS`. If Windows asks, merge the folders.",
        "Make sure that `Saved Games\\DCS\\Scripts\\Hooks\\DCSCrew_hook.lua` and `Saved Games\\DCS\\Mods\\Services\\DCSCrew\\` exist.",
        "Double-click `Set up autoexec.cfg for DCSCrew.bat` in `Saved Games\\DCS\\Mods\\Services\\DCSCrew\\`. It adds the two lines below to `Saved Games\\DCS\\Config\\autoexec.cfg`. Press a key to close its window.",
        "Start DCS World and continue with 2.3.",
    ], "Procedure - install")
    m.mono(['net.allow_dostring_in("server")', 'net.allow_dostring_in("mission")'])
    m.p("The two lines let DCSCrew start the mission bridge (3.2). The mission bridge gives F10 marks, signal flares, "
        "DF beacons and hit calls. The `\"server\"` line also gives world data to the radar vectors and to the strip "
        "map. Without the lines the crew operates, but without these functions.")
    m.p("The `.bat` file finds your Saved Games folder, also on another drive. It operates on `DCS` and `DCS.openbeta`. "
        "If `autoexec.cfg` does not exist, it makes the file. If the file exists, it first makes a copy, "
        "`autoexec.cfg.bak`. It adds only the lines that are not there and keeps all other lines. You can run it again "
        "without problems.")
    m.box("CAUTION", "If you edit `autoexec.cfg` by hand, make a copy of the file first. Other mods can use the same "
                     "file. Do not remove lines that other mods need.")
    m.box("NOTE", "DCSCrew does not change files in the DCS World installation folder. You do not have to de-sanitize "
                  "the mission scripting environment.")
    m.h(2, "2.3 First start and the log file", False)
    m.p("When DCS starts, the hook loads the mod and writes the first lines to `Saved Games\\DCS\\Logs\\DCSCrew.log`. "
        "A normal start gives lines similar to these:")
    m.mono(["DCSCrew hook v1.0 loaded",
            "config loaded (hotkey ...)",
            "strip map loaded (hotkey ...)",
            "waypoint box loaded (F10 point key ...)"])
    m.steps([
        "Start DCS World and open **Options > Special**. Make sure that the list shows a **DCSCrew** page (see 4.5).",
        "Start a mission in a supported aircraft. Wait until you are in the cockpit.",
        "The crew greets you. Press `Ctrl+Shift+n` to open the crew window (see 4.1).",
        "If the crew does not greet you, open `DCSCrew.log`. Look for `DCSCrew load error:` lines (see chapter 7).",
    ], "Procedure - first start")
    m.p("Most lines in `DCSCrew.log` start with a tag for the crew, for example `[Mosquito]`. Load errors also go "
        "to the DCS log, `dcs.log`, in the same folder.")
    m.h(2, "2.4 Strip-map helper (bundled Python)", False)
    m.p("A small helper program, `StripMap helper.pyw` in `Mods\\Services\\DCSCrew\\Common\\`, draws the strip maps. "
        "It runs with the portable Python 3.12 and Pillow in `Mods\\Services\\DCSCrew\\Python\\`. You do not have "
        "to install Python.")
    m.bullets([
        "The helper starts automatically when DCS starts.",
        "It stops when DCS has not run for 15 minutes.",
        "It writes `helper_log.txt` and `helper_alive.txt` to `Saved Games\\DCS\\DCSCrew\\StripMap\\`.",
        "If the helper does not run, DCS shows \"Strip map helper isn't running - double-click StripMap helper.pyw (<folder>)\". Double-click the file in the folder that the message gives.",
        "If the bundled Python is missing or blocked, run `Install Python for DCSCrew.bat` from the DCSCrew folder.",
    ])
    m.p("The in-flight command **Settings > Reload DCSCrew** loads the crew scripts again without a DCS restart "
        "(see 4.2.4). DCS reads the hook file only when it starts.")
    m.h(2, "2.5 Removing DCSCrew", False)
    m.steps([
        "Close DCS World.",
        "Delete `Saved Games\\DCS\\Mods\\Services\\DCSCrew\\` and `Saved Games\\DCS\\Scripts\\Hooks\\DCSCrew_hook.lua`.",
        "Optional: delete `Saved Games\\DCS\\Config\\DCSCrewConfig.lua` and `Saved Games\\DCS\\DCSCrew\\` (settings, maps and strip-map work files).",
        "Optional: if no other mod needs them, remove the two `net.allow_dostring_in` lines from `autoexec.cfg`.",
    ], "Procedure - remove")


# ---------------------------------------------------------------- chapter 3
def ch3(m):
    m.h(1, "3 Operating concepts")
    m.h(2, "3.1 Where the crew runs", False)
    m.p("DCS runs mod code in separate environments. DCSCrew runs the crew in the DCS sandbox, on your computer. "
        "This is the same in single player, when you host a server and when you fly on another server. In single "
        "player and when you host, DCSCrew also starts the mission bridge (3.2).")
    m.p("The log gives the environment for each mission, for example:")
    m.mono(["<aircraft>: crew runs in client/sandbox mode (single player), mission environment not used"])
    m.p("For the SA342 Gazelle the log line starts with `Gazelle: sandbox-first`.")
    m.h(2, "3.2 The mission bridge", False)
    m.p("Some information is available only in the running mission. In single player and when you host a server, "
        "DCSCrew puts a small agent in the mission. The agent sends this information to the crew:")
    m.bullets(["F10 map marks (DCT, IP, TGT, LZ, PZ, HOME, DF beacons and others).",
               "Signal flares from the **Divert** menu.",
               "DF beacons from DF marks (see 5.7).",
               "Hit and shot events: \"We're hit\", \"Taking fire\" and the Mosquito bomb impact reports."])
    m.p("The mission bridge needs the two `autoexec.cfg` lines from 2.2. When the bridge is up, the log shows "
        "`mission bridge: up (...)`. If the bridge cannot start, the log gives the reason:")
    m.table(["Log line", "Reason and action"], [
        ["`mission bridge: not started - autoexec.cfg has no net.allow_dostring_in(\"mission\") line ...`",
         "A line is missing in `autoexec.cfg`. Run `Set up autoexec.cfg for DCSCrew.bat` (2.2) and restart DCS."],
        ["`mission bridge: not started - the mission state doesn't answer (protected mission?)`",
         "Both lines are in `autoexec.cfg`, but the mission blocks scripting. This is a protected mission (3.3)."],
    ], [8.6, 8.0], size=8.5)
    m.p("When a line is missing, DCSCrew also shows this message once in each mission: \"DCSCrew: add "
        "net.allow_dostring_in(\"server\") and (\"mission\") to Saved Games\\DCS\\Config\\autoexec.cfg for map marks, flares, "
        "DF beacons and hit calls.\"")
    m.h(2, "3.3 Multiplayer clients and protected missions", False)
    m.p("On a multiplayer server that you do not host, there is no mission bridge. This also applies to a protected "
        "mission that blocks mission scripting. The crew operates without the functions of the bridge.")
    m.bullets([
        "If the server does not allow the export of your own aircraft data, the crew stands down: \"Crew stood down on this server\".",
        "If the server allows object export, the crew can use moving carriers, enemy aircraft calls and missile \"Taking fire\" calls.",
        "Menu items that need the bridge reply \"<item> not available on a multiplayer client\" or \"<item> not available in Sandbox mode\".",
    ])
    m.h(2, "3.4 What is available where", False)
    m.table(["Function", "Single player or host", "Multiplayer client or protected mission"], [
        ["Crew calls, radios, navigation, Control and hover hold", "Yes", "Yes (needs own-aircraft export)"],
        ["Strip maps, waypoint box, stopwatch", "Yes", "Yes"],
        ["F10 marks in the DCT Marker list", "Yes (bridge)", "No"],
        ["DF beacons from DF marks", "Yes (bridge)", "No - use ADF to Beacon"],
        ["Signal flares", "Yes (bridge)", "No"],
        ["\"We're hit\" and \"Taking fire\" (gunfire)", "Yes (bridge)", "Missiles only, with object export"],
        ["Mosquito bomb impact report", "Yes (bridge)", "No"],
        ["Airfield captures during the mission", "No", "No"],
        ["Threat calls", "Yes, if object export is on", "Yes, if object export is on"],
        ["Radar vectors (crew aircraft)", "Yes", "Yes"],
        ["Request vectors (strip map, aircraft without crew)", "Yes", "No (hidden)"],
    ], [6.4, 4.4, 5.8], size=8.5)
    m.p("Once in each mission the status line gives the functions that are not available, for example "
        "\"Sandbox mode - off here: captures\".")
    m.box("NOTE", "When the DF beacon is not available, the copilot says so and gives the alternative: "
                  "\"Copilot: DF beacon not available in Sandbox mode - Divert > Tune Radios > ADF to Beacon tunes the nearest NDB instead.\"")
    m.h(2, "3.5 How the crew talks", False)
    m.bullets([
        "Voice calls are recorded sound files. A text version of each call shows at the top of the screen. Some calls are text only, for example the Gazelle T4 and NG limits.",
        "Short replies to menu commands also show in the title bar of the crew window for 8 seconds.",
        "Frequencies are read back digit by digit, for example \"Radio tuned to one two four decimal five zero\".",
        "You can reduce the calls or switch them off with the **Settings** menu (see 4.2.4) and the crew-call options on the Special page.",
    ])


# ---------------------------------------------------------------- chapter 4
def ch4(m):
    m.h(1, "4 Controls")
    m.h(2, "4.1 The crew window", False)
    m.p("All crew commands are given in the crew window. It opens with the **Window** key (default `Ctrl+Shift+n`). "
        "The same key closes it. The window title names the crew member (Navigator or Copilot) and shows short replies.")
    m.p("The window has two sizes. The button in the lower right corner switches between them; it shows the size "
        "you get when you press it. The last size is saved.")
    m.bullets(["**MORE** (default): wheel menu plus the rows below it - radio entry, reference altitude, waypoint box and the **Map**, **Options** and **Close** buttons. The button reads **LESS**.",
               "**LESS**: the wheel menu only. The button reads **MORE**."])
    m.figures_row([("Gaz Full Menu.png", "Crew window, full size (Gazelle top menu). The button at lower right reads LESS."),
                   ("Gaz Less.png", "Crew window, wheel only. The button at lower right reads MORE.")], max_h=10.5)
    m.p("The rows of the full window, from top to bottom:")
    m.table(["Row", "Controls", "Use"], [
        ["Radio", "radio button (for example **VHF AM**), entry box, **Tune**", "Type a frequency and tune the selected radio (see 4.4). The button cycles through the radios of the aircraft."],
        ["Reference altitude", "**Ref ft** box, **Set**, **Calls OFF / ON**, status text", "Set a reference altitude and switch its calls on or off (see 5.9)."],
        ["Waypoint", "**Manual WP** box, tag button (**None**, **TGT**, ...), **Check**, **Use**", "Enter a position and send it to the crew (see 5.3)."],
        ["Buttons", "**Map**, **Options**, **Close**, **LESS / MORE**", "Open the strip map, the Options panel (4.3), close the window, change size."],
    ], [3.0, 5.6, 8.0], size=8.5)
    m.h(2, "4.2 The radial wheel menu", False)
    m.h(3, "4.2.1 Layout", False)
    m.bullets([
        "Up to nine items are shown around the wheel. Longer menus get a **More** slice that pages to the next items.",
        "An item that opens a submenu ends in \" >\".",
        "Labels longer than 15 characters are shortened on the wheel; the full name appears as a tooltip. Some items have a short wheel name, for example **NADIR->Current** for NADIR to Current and **Control Lvl Flt** for Control - Level Flt.",
        "The centre of the wheel is **Back** in a submenu and **Close** at the top level.",
    ])
    m.h(3, "4.2.2 Using the wheel with mouse or keys", False)
    m.p("Click an item with the mouse, or use the menu keys. When the window is opened with the Window key, the "
        "keyboard highlight is on the wheel and the menu keys work at once.")
    m.table(["Default key", "Function"], [
        ["`a`", "Prev item - move the highlight back"],
        ["`d`", "Next item - move the highlight forward"],
        ["`w`", "Select - run the highlighted item or open its submenu"],
        ["`s`", "Back - one level up; at the top level it closes the window"],
    ], [3.4, 13.2])
    m.p("The menu keys act only while the crew window is open. They can be changed on the Special page, and "
        "**Keyboard menu** in the Options panel switches keyboard control of the wheel on or off.")
    m.h(3, "4.2.3 Menus common to all crews", False)
    m.p("The top level differs per aircraft (chapter 6). These menus are the same for all crews except where noted. "
        "The complete trees are in Appendix B.")
    m.table(["Menu", "Content"], [
        ["**Nav Updates**", "Bearing, distance and time to the current navigation target."],
        ["**DCT Marker >**", "Direct to an F10 map mark (see 5.5)."],
        ["**DCT Waypoint >**", "Direct to a route waypoint; **Refresh WPTs** reads the route again (see 5.6)."],
        ["**Divert >**", "Diversion airfields, radios to ATC, radar vectors, beacon, strip map, signal flares (see 5.2)."],
        ["**Radio >**", "Frequency entry and radio functions (chapter 6)."],
        ["**Status >**", "**Ammo**, **Weather**, **Fuel State**, **Say BRG/RNG**, plus **Tank contents** (Mosquito) or **LZ Brief** (helicopters)."],
        ["**Settings >**", "Units and call switches (4.2.4)."],
    ], [3.6, 13.0])
    m.figures_row([("Status.png", "Status submenu (helicopter): Ammo, Weather, Fuel State, Say BRG/RNG, LZ Brief."),
                   ("Settings.png", "Settings submenu (helicopter).")], max_h=7.5)
    m.h(3, "4.2.4 Settings menu", False)
    m.table(["Item", "Effect"], [
        ["**Units km / NM**", "Distances in kilometres or nautical miles."],
        ["**Metric/Imperial**", "Altitudes and speeds in metres and km/h or feet and knots."],
        ["**True / Magnetic**", "Bearings true or magnetic."],
        ["**Sideslip Calls**", "Pedal / slip-ball calls on or off for this flight."],
        ["**Turn Cues**", "Turn-for-track cues on or off for this flight."],
        ["**Threat Calls**", "Threat calls on or off."],
        ["**Voice Readouts**", "Spoken read-backs on or off (text stays)."],
        ["**Crew Calls**", "Helicopters only: routine crew calls on or off."],
        ["**Reload DCSCrew**", "Reloads the crew scripts. Press twice within 5 seconds."],
    ], [4.0, 12.6])
    m.p("Settings menu toggles apply at once for the current flight. The defaults are set on the Special page.")
    m.h(2, "4.3 The Options panel", False)
    m.p("**Options** in the crew window opens a panel with status and technical functions.")
    m.figure("Options Page.png", "Crew window Options panel. The key boxes in this picture show user-set keys.", width=8.5, max_h=10)
    m.table(["Control", "Use"], [
        ["Status lines", "Aircraft and crew version, the run mode, sounds found and current volume."],
        ["**Voice volume - / +**, **Test voice**", "Change the crew voice volume and play a test call."],
        ["Key boxes (**Window**, **Strip map**, **Prev**, **Next**, **Back**, **Select**)", "Change keys for this aircraft; **Apply keys** saves them, **Default keys** restores the defaults."],
        ["**Keyboard menu: On / Off**", "Wheel control by keys on or off."],
        ["**Flag test**, **Own a/c**", "Diagnostic functions: test cockpit writes and show own-aircraft data."],
        ["**Reload DCSCrew**", "Same as Settings > Reload DCSCrew."],
        ["**Auto strip map: On / Off**", "Open a diversion strip map automatically when the crew gets a new navigation target."],
        ["**Map**, **Navigate**, **Close**", "Open the strip map, return to the wheel, close the window."],
    ], [6.0, 10.6], size=8.5)
    m.h(2, "4.4 Entering a frequency in the window", False)
    m.steps([
        "Open the crew window in full size (button reads **LESS**).",
        "Click the radio button in the radio row until it shows the radio you want (for example **UHF**).",
        "Type the frequency in the entry box, for example `251` or `124.5`.",
        "Press **Tune**. The crew tunes the radio and reads the frequency back. The status text shows the frequency set.",
    ], "Procedure - tune a radio from the window")
    m.figure("Radio Tune Manual Entry.png", "Radio row: UHF selected, 251 typed, Tune pressed. The status shows the frequency set on the radio.", width=9, max_h=10)
    m.p("The **Radio > Enter ...** items in the wheel select the same entry box for the chosen radio.")
    m.h(2, "4.5 DCS Options - Special - DCSCrew", False)
    m.p("DCSCrew adds a page to **Options > Special** in DCS. DCSCrew saves the changes in `DCSCrewConfig.lua`. "
        "They apply from the next mission. The **Settings** wheel menu switches the same calls during a flight.")
    m.placeholder("DCS Options > Special > DCSCrew (screenshot to follow)")
    m.h(3, "4.5.1 Key grid", False)
    m.p("The top of the page is a grid of keys. Columns: **Window**, **Map on/off**, **Prev leg**, **Next leg**, "
        "**Autopilot**, **Prev item**, **Next item**, **Back**, **Select**. Rows: **All aircraft**, **Mosquito**, "
        "**UH-1H**, **Mi-8MTV2**, **OH-6A**, **SA342 Gazelle** and **Other aircraft**.")
    m.bullets([
        "Keys are written as modifiers plus key, for example `Ctrl+Shift+n`. Key names are those in `DCS World\\dxgui\\bind\\KeyNames.txt`. Menu keys can be a single key, for example `w`.",
        "An empty box in an aircraft row means \"as All aircraft\". `none` means no key.",
        "**Autopilot** exists for the Mosquito and the OH-6A only; empty means `Ctrl+Shift+a`.",
        "**Other aircraft** has only Map on/off, Prev leg and Next leg, because these aircraft have no DCSCrew crew.",
        "The Window key also opens the crew menu.",
    ])
    m.h(3, "4.5.2 Other settings", False)
    m.table(["Setting", "Values (default)", "Use"], [
        ["**Second maps folder**", "path (empty)", "An extra folder with MBTiles files (see 5.1.3)."],
        ["**F10 point key**", "key (none)", "Opens the F10 crosshair point tool (5.4)."],
        ["**Units (no crew)**", "Imperial / Metric", "Units of the strip map in aircraft without a crew."],
        ["**Strip map clock key**", "key (none)", "Starts, stops and resets the stopwatch (5.8)."],
        ["**Clock**", "Shown / Hidden", "Stopwatch shown with the strip map or not."],
        ["**Add beacon sound**", "ticked", "Adds the DF beacon sound to the loaded mission when needed (5.7)."],
        ["**<map>: tile file**", "Automatic / file", "Tile file per DCS map; Automatic = best cover (5.1.3)."],
        ["**Crew on:**", "Mosquito Navigator, UH-1H Copilot, Mi-8 Copilot, OH-6 Copilot, Gazelle Copilot (all on)", "Switch a crew off; the aircraft then gets the no-crew strip map only."],
        ["**Sideslip call sensitivity**", "Low (10 s) / Med (4 s) / High (2 s) (Med)", "How long the slip ball must be off centre before a pedal call."],
        ["**Sideslip calls off**", "unticked", "Pedal calls off by default."],
        ["**Turn for track**", "10 / 20 / 30 deg (10)", "Track error before a turn cue is given."],
        ["**Turn for track calls off**", "unticked", "Turn cues off by default."],
    ], [4.2, 5.0, 7.4], size=8.5)
    m.p("The tile-file list covers Caucasus, Nevada, Normandy 2, Persian Gulf, The Channel, Syria, Marianas, "
        "Marianas WWII, South Atlantic, Sinai, Kola, Afghanistan, Iraq and Cold War Germany.")
    m.box("NOTE", "If the page cannot save the settings, the log shows `Special page: could not write ...`.")
