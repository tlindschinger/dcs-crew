"""Chapter 5 - common features."""
from lib import *


def ch5(m):
    m.h(1, "5 Common features")
    # ---------------- 5.1 strip maps
    m.h(2, "5.1 Strip maps", False)
    m.p("A strip map is a map picture of one route leg, drawn along the track from the leg start to the leg end, "
        "with the track line, minute marks and the leg data. DCSCrew draws strip maps for every aircraft, with or "
        "without a crew. The maps are made from MBTiles map files by the strip-map helper (2.5) and are shown in "
        "the strip-map window.")
    m.h(3, "5.1.1 Strip-map window", False)
    m.p("Open and close the strip map with the **Map on/off** key (default `Ctrl+Shift+j`) or with **Map** in the "
        "crew window. The header shows the leg number and the leg data: magnetic track, distance, leg time at the "
        "planned speed and the cumulative time, for example `LEG 1/4  114M 9.0 NM 1:32 @ 350 kt 1:32 CUM`.")
    m.figure("Strip Map with Non Copilot aircraft.png", "Strip map in an aircraft without a DCSCrew crew. "
             "Leg 1 of 4 with leg data, track line and minute marks; Request vectors at the bottom.", width=15.5, max_h=10.5)
    m.table(["Button / key", "Function"], [
        ["**Prev Leg** / **Next Leg** (`Ctrl+Shift+[` / `Ctrl+Shift+]`)", "Show the previous or next leg of the route."],
        ["**Follow**", "Follow the aircraft: the map shows the leg you are flying."],
        ["**Rebuild**", "Draw the maps again, for example after a route change or a new tile file."],
        ["**Options**", "Strip-map options, including the map tile file (5.1.3)."],
        ["**Divert**", "Draw a strip map from the present position to an airfield (5.2.3)."],
        ["**Show / Hide Stopwatch**", "Stopwatch above the strip map (5.8)."],
        ["**Request vectors** / **Cancel vectors**", "Aircraft without crew only, single player or own server: radar vectors (5.2.3)."],
        ["**Close**", "Close the strip map."],
    ], [6.4, 10.2], size=8.5)
    m.p("When the crew gets a new navigation target (Direct to, divert), DCSCrew draws a diversion strip map to it "
        "automatically if **Auto strip map: On** is set in the Options panel (4.3).")
    m.h(3, "5.1.2 Map tiles (MBTiles)", False)
    m.p("The strip-map picture comes from MBTiles files: one file holds the map tiles of an area at several zoom "
        "levels. DCSCrew searches these places:")
    m.bullets(["`Saved Games\\DCS\\DCSCrew\\Maps\\` - always searched. Put your MBTiles files here.",
               "The **Second maps folder** set on the Special page (4.5.2), for example a map collection on another drive.",
               "The old `MosquitoCrew\\Maps\\` and `HueyCrew\\Maps\\` folders, if they still exist."])
    m.p("New files in these folders appear after a DCS restart. Large files are read through their tile index; "
        "files for other theatres are not read, and a file that is too slow is skipped with a line in `helper_log.txt`.")
    m.h(3, "5.1.3 Choosing the tile file", False)
    m.p("By default DCSCrew uses the file that covers most of the route (**Automatic** = best cover). You can fix "
        "the choice per DCS map in two places:")
    m.bullets(["On the Special page: **<map>: tile file** (4.5.2). This is the general setting.",
               "In the strip-map **Options**: the tile list shows **Use Special page setting**, the automatic choice and every file with how much of the route it covers. A pick here wins over the Special page until you select **Use Special page setting** again."])
    m.figure("strip map options.png", "Strip map Options: tile file list with route cover, path box for a file in any folder, Use and rebuild.", width=11, max_h=10)
    m.steps([
        "Open the strip map and press **Options**.",
        "Pick a file in the tile list, or type the full path of an `.mbtiles` file in the path box and press **Use**.",
        "Press **Use and rebuild**. The choice is saved for this DCS map and the strip maps are drawn again.",
    ], "Procedure - select a tile file")
    m.p("**Picture method** selects how the window shows the map picture. Keep the default unless the picture does not appear.")
    m.h(3, "5.1.4 Included maps and own maps", False)
    m.p("Some MBTiles files made by Toni are shipped with the release. Toni does not have a licence to include "
        "every map he uses, so other maps must be obtained by the user from the original sources listed in "
        "Appendix D. Appendix D also describes how to make your own MBTiles from map scans with QGIS.")
    m.table(["Map", "Theatre", "Source", "Licence"], [
        ["(list to follow)", "", "", ""], ["", "", "", ""], ["", "", "", ""],
    ], [5.0, 3.6, 4.4, 3.6])
    m.box("NOTE", "The optional Caucasus map `caucasus_gs200_1980s.mbtiles` (Soviet General Staff 1:200,000, zoom 7 to 12) "
                  "is distributed separately from the zip file. It goes into `Saved Games\\DCS\\DCSCrew\\Maps\\`.")

    # ---------------- 5.2 divert
    m.h(2, "5.2 Divert", False)
    m.p("The **Divert** menu helps you go to an airfield, a FARP or a ship. Select the field first, then tune the "
        "radios and request vectors.")
    m.figure("Divert.png", "Divert submenu.", width=7.2, max_h=7.2)
    m.table(["Item", "Function"], [
        ["**RWY Length >**", "Minimum runway length for the airfield list. Mosquito: 0 ft, 2000 ft, 4000 ft, 6000 ft. Helicopters: All Sites (includes FARPs and ships), 2000 ft RWY, 4000 ft RWY."],
        ["**Airfields >**", "The nearest fields with distance; selecting one makes it the divert field. **Refresh List** reads the list again."],
        ["**Tune Radios >**", "Tune radios to the ATC frequency of the divert field or the ADF to its beacon (list per aircraft in chapter 6)."],
        ["**Vectors Final >**", "Radar vectors to a runway of the divert field; **Stop Vectors** ends them (5.2.2)."],
        ["**Divert Beacon**", "The crew names and tunes the beacon for the divert field."],
        ["**Strip Map**", "Draws a strip map from the present position to the divert field."],
        ["**Signal Flares**", "Fires signal flares (needs the mission bridge, see 3.4)."],
    ], [3.6, 13.0], size=8.5)
    m.figures_row([("RWY Length.png", "RWY Length (helicopter)."),
                   ("Airfields.png", "Airfields with distance in NM."),
                   ("Tune Radios.png", "Tune Radios (Gazelle).")], max_h=5.2)
    m.h(3, "5.2.1 Procedure - divert", False)
    m.steps([
        "Select **Divert > RWY Length >** and the minimum length you need.",
        "Select **Divert > Airfields >** and the field. The crew confirms the field.",
        "Select **Divert > Tune Radios >** and the radio to set to the field's ATC frequency.",
        "Call ATC: DCS comms menu, **ATC**, the field, **Inbound**. This is needed for vectors.",
        "Select **Divert > Vectors Final >** and the runway, or fly the strip map (**Divert > Strip Map**).",
    ])
    m.h(3, "5.2.2 Radar vectors", False)
    m.figure("Vectors Final.png", "Vectors Final: runways of the divert field and Stop Vectors.", width=6.5, max_h=6.5)
    m.p("Vectors bring you to a final approach point 3 NM from the runway at 1,000 ft above the field (QFE). "
        "You join about 6 NM out; a downwind leg is flown about 3.5 NM abeam. The first call gives the runway and "
        "the QFE, for example \"Vectors for a three mile final, runway 12, QFE ...\". The text gives the QFE in inches, hPa "
        "and mmHg; it is spoken in inches, in mmHg with Metric units and in the Mi-8, and in millibars by the Mosquito navigator. For a ship the first approach direction is the ship's heading.")
    m.bullets(["Vectors need ATC contact. Without it the reply is \"Contact ATC to enable vectors - call <field> (comms menu, ATC, Inbound)\".",
               "During vectors the automatic steer and turn cues are suppressed (`vectors on - automatic steer cue suppressed` in the log).",
               "**Stop Vectors** ends the vectors."])
    m.h(3, "5.2.3 Divert and vectors in aircraft without a crew", False)
    m.p("In aircraft without a DCSCrew crew the strip-map window has its own **Divert** list and, in single player "
        "or on your own server, a **Request vectors** button.")
    m.figures_row([("Strip map divert menu for single pilot aircraft.png", "Strip map Divert list: strip map from here to a field."),
                   ("Vectors Request via strip map single-pilot aircraft.png", "Request vectors: runway choice and the ATC contact hint.")], max_h=7.5)
    m.steps([
        "Open the strip map and press **Divert**. Select the field; the strip map is drawn from your position to it.",
        "Contact the field's ATC: DCS comms menu, **ATC**, the field, **Inbound**.",
        "Press **Request vectors** and select the runway. **Cancel vectors** ends them.",
    ], "Procedure - vectors without a crew")

    # ---------------- 5.3 waypoint box
    m.h(2, "5.3 Waypoint box and coordinate formats", False)
    m.p("The waypoint box (**Manual WP**) in the full crew window and in the strip-map window takes a position, "
        "shows what it understood and then sends it to the crew as a Direct to, or draws a diversion strip map.")
    m.h(3, "5.3.1 Accepted formats", False)
    m.table(["Format", "Example"], [
        ["Degrees and decimal minutes", "`N4155.2 E04151.5` or `N4134.5E4138.1`"],
        ["Decimal degrees", "`41.9200 41.8583`"],
        ["MGRS", "`37T GG 12345 67890`"],
        ["DCS metric X / Z", "the Metric values of the DCS coordinates dialog"],
        ["Text copied from the DCS F10 map", "Paste with `Ctrl+V` (5.3.3)"],
    ], [6.0, 10.6])
    m.p("A name can be written before the position, for example `Bridge N4134.5E4138.1`. Without a name the point "
        "is called `WPT n`. The tag button next to the box cycles through **None**, **TGT**, **IP**, **LZ**, **PZ** and "
        "**HOME**; the tag tells the crew what the point is (for example a bomb target for the Mosquito).")
    m.h(3, "5.3.2 Procedure - enter a waypoint", False)
    m.steps([
        "Type or paste the position in the **Manual WP** box.",
        "Set the tag button if the point has a role (for example **TGT**).",
        "Press **Check** (or Enter). The box shows the position as read, the ground elevation, and the magnetic bearing and distance from you, followed by \"Use?\".",
        "If the position is right, press **Use**. The crew flies Direct to the point; in the strip map a diversion map is drawn to it.",
    ])
    m.figures_row([("Manual Input waypoint.png", "Check: the typed position with name, elevation, bearing and distance."),
                   ("Manual Input Waypoint Use.png", "Use: \"Direct to Bridge - sent to the Copilot\" and the diversion map.")], max_h=8)
    m.p("If a position is off the current map, the box gives a hint, for example \"W041°50.100' is off this map - "
        "did you mean E041°50.100'?\".")
    m.figures_row([("Screenshot 2026-12-17 215736.png", "Position typed with W instead of E; Check gives the hemisphere hint."),
                   ("Screenshot 2026-12-17 215806.png", "The same entry with the tag button set to TGT.")], max_h=6.5)
    m.h(3, "5.3.3 Copying a position from the F10 map", False)
    m.steps([
        "On the DCS F10 map, Alt+click the point. DCS shows its coordinates dialog.",
        "Press **COPY** in the dialog.",
        "Click in the **Manual WP** box and press `Ctrl+V`, then **Check** and **Use**.",
    ])
    m.figure("Map alt+click copy.png", "DCS F10 map coordinates dialog (Alt+click) with the COPY button marked.", width=8, max_h=8)

    # ---------------- 5.4 F10 crosshair
    m.h(2, "5.4 F10 crosshair point tool", False)
    m.p("The F10 point tool takes the position under a crosshair on the F10 map. It needs a key, set as **F10 point "
        "key** on the Special page (none by default), and needs the export of map data to be allowed.")
    m.steps([
        "Open the F10 map and press the F10 point key. The **F10 point** window with a crosshair opens.",
        "Move the map so that the point is under the cross.",
        "Set the tag (for example **LZ**) and press **Capture**. The waypoint box receives the point as `MARK n` with its position.",
        "Press **Use** to send it to the crew, or **Close**.",
    ], "Procedure - capture a point")
    m.figures_row([("Crosshairs Tool.png", "F10 point window with tag, Capture, Use and Close."),
                   ("Screenshot 2026-12-17 235648.png", "Captured point MARK 2 (TGT) after Check, ready for Use.")], max_h=7.5)

    # ---------------- 5.5 DCT markers
    m.h(2, "5.5 F10 map marks and DCT Marker", False)
    m.p("F10 map marks that you place in DCS appear in **DCT Marker >**. Selecting one sends the crew Direct to it. "
        "When there are none, the menu shows **No F10 marks**. In single player and on your own server the marks "
        "come through the mission bridge (3.2).")
    m.p("The mark text names the point. Some names have a meaning for the crew:")
    m.table(["Mark text", "Meaning"], [
        ["`TGT`, `Target...`", "Target, used by the Mosquito bomb run (6.1.4)."],
        ["`IP`", "Initial point."],
        ["`LZ`, `PZ`", "Landing zone, pick-up zone (LZ Brief in the helicopters)."],
        ["`HOME`", "Home base."],
        ["`DCT`", "Direct-to point."],
        ["`DF<frequency>`", "DF beacon (5.7)."],
    ], [4.4, 12.2])
    m.figures_row([("F10 Map Markers.png", "F10 map marks PZ, extract, hold and LZ."),
                   ("DCT Markers.png", "The same marks in DCT Marker.")], max_h=6.5)

    # ---------------- 5.6 DCT waypoint and routes
    m.h(2, "5.6 Routes and DCT Waypoint", False)
    m.p("**DCT Waypoint >** lists the route waypoints with their index. **Refresh WPTs** reads the route again. "
        "The strip map uses the same route.")
    m.figure("DCT Waypoints.png", "DCT Waypoint: Refresh WPTs and the route waypoints with index.", width=6.5, max_h=6.5)
    m.p("DCSCrew takes the route from the first of these sources that has one:")
    m.steps([
        "The mission: the waypoints of your group in the mission.",
        "Dynamic slots: the route of the aircraft itself, as planned in the DCS planner with \"use on next spawn\". Waypoints are named WP1 to WPn (`client: dynamic slot: route from the aircraft (Export.LoGetRoute)` in the log).",
        "The F10 route tool presets saved by DCS in `Saved Games\\DCS\\Config\\RouteToolPresets\\<map>.lua`.",
    ])
    m.p("When several F10 route tool presets exist, DCSCrew picks one by name in this order: a preset named exactly "
        "as your group or unit; else one whose name contains the aircraft type (for example \"UH-1H Batumi\"); else "
        "one whose name contains \"DCSCrew\"; else the first by name.")
    m.box("NOTE", "A preset is read as saved when you spawn. Changes made after spawning are used after a slot change or a mission reload.")

    # ---------------- 5.7 DF beacons
    m.h(2, "5.7 DF beacons and beacon sound", False)
    m.p("A DF beacon is a radio beacon placed at an F10 mark so that you can home on it with the ADF (helicopters) "
        "or the R1155 (Mosquito).")
    m.steps([
        "Place an F10 mark with the text `DF` and a frequency, for example `DF400` or `DF5.5`. Values up to 19.1 are read as MHz (Mc/s), values from 72 up as kHz.",
        "Select **Radio > ADF to DF Mark** (Mosquito: **R1155 to DF Mark**). The radio is tuned to the beacon.",
        "Home on the beacon with the needle.",
    ], "Procedure - DF beacon")
    m.figure("DF Marker.png", "F10 mark DF400 and the resulting beacon on 430.00 kHz in the radio row.", width=12, max_h=8)
    m.p("A beacon needs a sound in the mission. With **Add beacon sound** ticked on the Special page (default), "
        "DCSCrew adds `Y_morse_code.ogg` to the loaded mission when it is missing. The `.miz` file itself is not changed. "
        "This works in single player and when you host. If needed, the tool `Common\\Tools\\Add beacon sound.pyw` adds the sound to a mission file.")
    m.box("NOTE", "DF beacons need the mission bridge. On a multiplayer client or in a protected mission use "
                  "**Divert > Tune Radios > ADF to Beacon**, which tunes the nearest NDB.")

    # ---------------- 5.8 stopwatch
    m.h(2, "5.8 Stopwatch and clock", False)
    m.p("The stopwatch shows the elapsed time. It runs on DCS model time, so it stops while DCS is paused. Minute "
        "marks on the strip map count from the first waypoint.")
    m.bullets(["Start, stop and reset with the knob at the lower left, or with the **Strip map clock key** set on the Special page.",
               "The arrow at the right hides or shows the text panel; **Hide** hides the stopwatch.",
               "In the strip-map window **Show / Hide Stopwatch** places it above the map. **Clock: Shown / Hidden** on the Special page sets the default."])
    m.figures_row([("Stopwatch.png", "Stopwatch with the text panel."),
                   ("Stopwatch condensed.png", "Stopwatch with the panel hidden."),
                   ("Stopwatch Full.png", "Stopwatch above the strip map.")], max_h=8.5)

    # ---------------- 5.9 reference altitude
    m.h(2, "5.9 Reference altitude", False)
    m.p("The reference altitude gives calls when you are off a chosen altitude: 200, 500 and 1,000 ft above or below "
        "(100 and 300 m with Metric units). A call is given when the band has been held for 1 second.")
    m.steps([
        "In the full crew window, type the altitude in the **Ref ft** box and press **Set**.",
        "Press **Calls OFF** to switch the calls on. The button then reads **Calls ON**.",
        "Press the button again to switch the calls off.",
    ], "Procedure - reference altitude")
    m.figure("Reference Altitude.png", "Reference altitude 1,500 ft set. Press Calls OFF to turn the callouts on.", width=8.5, max_h=10)
    m.p("The calls are off at mission start and are quiet during a Mosquito bomb run. A sudden jump of the "
        "altimeter reading is ignored (`RefAlt: altimeter jump ... ignored` in the log).")

    # ---------------- 5.10 units
    m.h(2, "5.10 Units and bearings", False)
    m.p("Use **Settings > Units km / NM**, **Metric/Imperial** and **True / Magnetic** (4.2.4). In aircraft without a crew the strip map uses **Units (no crew)** from the Special page.")
