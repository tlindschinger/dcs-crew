"""Chapters 6-7 and appendices."""
from lib import *

TREES = {
    "Mosquito": [
        "Navigator",
        "  Nav Updates",
        "  DCT Marker >      F10 marks | No F10 marks",
        "  DCT Waypoint >    Refresh WPTs, waypoints",
        "  Bomb Run",
        "  Control",
        "  Divert >",
        "    RWY Length >    0 ft, 2000 ft, 4000 ft, 6000 ft",
        "    Airfields >     nearest fields, Refresh List",
        "    Tune Radios >   R1155 to Beacon, R1155 to ATC, T1154 to ATC, Both to ATC",
        "    Vectors Final > runways, Stop Vectors",
        "    Divert Beacon, Strip Map, Signal Flares",
        "  Radio >",
        "    Enter R1155, R1155 to Divert, R1155 to DF Mark, Say R1155,",
        "    Enter T1154, T1154 to R1155, T1154 to Divert, Say T1154",
        "  Status >          Ammo, Weather, Fuel State, Say BRG/RNG, Tank contents",
        "  Settings >        Units km / NM, Metric/Imperial, True / Magnetic,",
        "                    Sideslip Calls, Turn Cues, Threat Calls, Voice Readouts,",
        "                    Reload DCSCrew",
    ],
    "UH-1H": [
        "Copilot",
        "  Nav Updates",
        "  DCT Marker >      F10 marks | No F10 marks",
        "  DCT Waypoint >    Refresh WPTs, waypoints",
        "  Divert >",
        "    RWY Length >    All Sites, 2000 ft RWY, 4000 ft RWY",
        "    Airfields >     nearest fields, Refresh List",
        "    Tune Radios >   VHF AM to ATC, UHF to ATC, VHF FM to ATC, ADF to Beacon",
        "    Vectors Final > runways, Stop Vectors",
        "    Divert Beacon, Strip Map, Signal Flares",
        "  Radio >",
        "    Enter VHF AM, Enter UHF, Enter VHF FM, Enter VOR/LOC, Enter ADF,",
        "    ADF to DF Mark, Say frequencies,",
        "    Transmit on >   VHF AM, UHF, VHF FM",
        "  Status >          Ammo, Weather, Fuel State, Say BRG/RNG, LZ Brief",
        "  Settings >        Units km / NM, Metric/Imperial, True / Magnetic,",
        "                    Sideslip Calls, Turn Cues, Threat Calls, Voice Readouts,",
        "                    Crew Calls, Reload DCSCrew",
    ],
    "Mi-8MTV2": [
        "Copilot",
        "  Nav Updates",
        "  DCT Marker >      F10 marks | No F10 marks",
        "  DCT Waypoint >    Refresh WPTs, waypoints",
        "  Divert >",
        "    RWY Length >    All Sites, 2000 ft RWY, 4000 ft RWY",
        "    Airfields >     nearest fields, Refresh List",
        "    Tune Radios >   VHF ATC (R-863), UHF ATC (R-863), FM ATC (R-828),",
        "                    ADF to Beacon",
        "    Vectors Final > runways, Stop Vectors",
        "    Divert Beacon, Strip Map, Signal Flares",
        "  Radio >",
        "    Enter R-863, Enter R-828, Enter Jadro, Enter ARK-9, Enter ARK-UD,",
        "    ADF to DF Mark, Say frequencies,",
        "    Transmit on >   R-863, R-828, Jadro",
        "  Status >          Ammo, Weather, Fuel State, Say BRG/RNG, LZ Brief",
        "  Settings >        (as UH-1H)",
    ],
    "OH-6A": [
        "Copilot",
        "  Nav Updates",
        "  DCT Marker >      F10 marks | No F10 marks",
        "  DCT Waypoint >    Refresh WPTs, waypoints",
        "  Control",
        "  Divert >",
        "    RWY Length >    All Sites, 2000 ft RWY, 4000 ft RWY",
        "    Airfields >     nearest fields, Refresh List",
        "    Tune Radios >   UHF to ATC, FM to ATC, ADF to Beacon",
        "    Vectors Final > runways, Stop Vectors",
        "    Divert Beacon, Strip Map, Signal Flares",
        "  Radio >",
        "    Enter UHF, Enter FM, Enter ADF, ADF to DF Mark, Say frequencies,",
        "    Transmit on >   UHF, FM",
        "  Status >          Ammo, Weather, Fuel State, Say BRG/RNG, LZ Brief",
        "  Settings >        (as UH-1H)",
    ],
    "SA342 Gazelle": [
        "Copilot",
        "  Nav Updates",
        "  DCT Marker >      F10 marks | No F10 marks",
        "  DCT Waypoint >    Refresh WPTs, waypoints",
        "  Hover >           Hover Control, Move Up, Move Down, Turn Left, Turn Right",
        "  Control - Level Flt   (wheel: Control Lvl Flt)",
        "  Divert >",
        "    RWY Length >    All Sites, 2000 ft RWY, 4000 ft RWY",
        "    Airfields >     nearest fields, Refresh List",
        "    Tune Radios >   VHF AM to ATC, UHF to ATC, FM to ATC, ADF to Beacon",
        "    Vectors Final > runways, Stop Vectors",
        "    Divert Beacon, Strip Map, Signal Flares",
        "  Radio >",
        "    Enter VHF AM, Enter UHF, Enter FM, Enter ADF, ADF to DF Mark,",
        "    Say frequencies, Transmit on > VHF AM, UHF, FM,",
        "    NADIR to Current   (wheel: NADIR->Current)",
        "  Status >          Ammo, Weather, Fuel State, Say BRG/RNG, LZ Brief",
        "  Settings >        (as UH-1H)",
    ],
}


def ch6(m):
    m.h(1, "6 Aircraft")
    m.p("This chapter describes what each crew member does in his aircraft. The common menus (Divert, Status, "
        "Settings) are in chapters 4 and 5; the complete wheel trees are in Appendix B.")

    # ================= Mosquito
    m.h(2, "6.1 Mosquito FB Mk VI - Navigator", False)
    m.p("The navigator sits on the right. He gives navigation updates and turn cues, works the R1155 receiver and "
        "the T1154 transmitter, runs the bomb run, keeps the aircraft level on request and reports fuel.")
    m.figure("Mosquito Wheel Main Menu.png", "Mosquito navigator top menu.", width=7.2, max_h=7.2)
    m.h(3, "6.1.1 Navigation", False)
    m.bullets(["**Nav Updates**: bearing, distance and time to the current target or waypoint.",
               "Turn cues when the track error exceeds the **Turn for track** value (default 10 deg); sideslip calls from the slip ball.",
               "Magnetic bearings take the local magnetic variation into account."])
    m.h(3, "6.1.2 R1155 receiver", False)
    m.p("The R1155 is the receiver and direction finder. The navigator tunes it coarse first, then fine, to within "
        "2 kc/s of the wanted frequency, and reads it back (\"R1155 tuned to ...\").")
    m.table(["Item", "Function"], [
        ["**Enter R1155**", "Type the frequency in the radio row and press **Tune** (kc/s or Mc/s)."],
        ["**R1155 to Divert**", "Tune to the divert field's beacon."],
        ["**R1155 to DF Mark**", "Tune to a DF beacon (5.7)."],
        ["**Say R1155**", "Read the present R1155 frequency."],
    ], [4.0, 12.6])
    m.p("To turn the R1155 controls the mod briefly moves you to the navigator's seat and back. The configuration "
        "value `r1155SeatSwitch = false` in `DCSCrewConfig.lua` turns this off.")
    m.h(3, "6.1.3 T1154 transmitter", False)
    m.table(["Item", "Function"], [
        ["**Enter T1154**", "Type a frequency and press **Tune**."],
        ["**T1154 to R1155**", "Set the transmitter to the receiver frequency."],
        ["**T1154 to Divert**", "Set the transmitter to the divert field's frequency."],
        ["**Say T1154**", "Read the present T1154 frequency."],
    ], [4.0, 12.6])
    m.p("For R/T the navigator switches L.T. ON and H.T. ON, sets S5 to STD-BI, selects TUNE and then R/T. The set "
        "needs about 95 seconds to warm up (\"Radio is warming up, stand-by.\"). He tunes the master oscillator; "
        "the output stage is left to the pilot. Frequency ranges:")
    m.table(["Range", "Colour", "Frequencies"], [
        ["1", "Blue", "10 - 5.5 Mc/s"], ["2", "Red", "5.5 - 3.0 Mc/s"], ["3", "Yellow", "500 - 200 kc/s"],
    ], [2.5, 3.0, 11.1])
    m.figures_row([("Mosquito radio.png", "Mosquito Radio submenu."),
                   ("Mosquito Radio Enter R1155.png", "Full window with the R1155 entry row; the status shows R and T frequencies.")], max_h=8)
    m.h(3, "6.1.4 Bomb run", False)
    m.p("**Bomb Run** starts a bomb run on the target. The target is chosen in this order: the target the navigator "
        "is already steering to; else the newest F10 mark tagged TGT; else the target waypoint of the route "
        "(names starting with TGT or Target).")
    m.steps([
        "Set up the approach to the target at the bombing height and speed.",
        "Select **Bomb Run**. The navigator sets up the bomb panel (cover, bombs, fuzes, stations) and gives steering.",
        "Hold the height and speed you had when you selected Bomb Run. The navigator calls deviations in turn: height in 50 ft steps (\"on\", 50, 100 or 200 high or low) and speed in 10 kt steps.",
        "About 5 seconds before release he calls \"Prepare to drop ...\", then \"Drop, now, now, NOW\". Release the bombs on the last word.",
        "He calls \"Bombs away\" and, with the mission bridge, reports the impact: distance long or short and left or right.",
    ], "Procedure - bomb run")
    m.figure("Mosquito Bomb Run.png", "Mosquito bomb run: the bomb panel the navigator sets (circled) and the Bomb Run item.", width=14, max_h=10)
    m.p("The release point is drag-corrected for 250 lb and 500 lb GP, MC and SAP bombs. Reference altitude calls "
        "are quiet during the run.")
    m.box("NOTE", "In a protected mission or on a multiplayer client there is no impact report (3.4).")
    m.h(3, "6.1.5 Control - altitude and wings level", False)
    m.p("**Control** (or the Autopilot key, default `Ctrl+Shift+a`) makes the navigator hold the altitude and keep "
        "the wings level with pitch and roll. Throttles, trim and rudder stay with you.")
    m.bullets(["He takes control only from a near-level attitude; otherwise: \"Level her out a bit first, Skipper - then I'll take her.\"",
               "He lets go beyond 60 deg of bank or 35 deg of pitch.",
               "Press **Control** or the key again to take control back."])
    m.box("WARNING", "While the navigator has control he moves the control column. Be ready to take over when he "
                     "lets go at a bank or pitch limit.")
    m.h(3, "6.1.6 Fuel", False)
    m.p("The navigator reports fuel every 15 minutes and warns below 25 %. **Status > Tank contents** reads the tank gauges.")

    # ================= UH-1H
    m.h(2, "6.2 UH-1H - Copilot and crew chief", False)
    m.p("The copilot handles navigation, radios and limits. The crew chief gives drift calls in the hover and on "
        "landing. There are no UH-1H screenshots in this edition; the menus look like those of the Gazelle in chapters 4 and 5.")
    m.h(3, "6.2.1 Radios", False)
    m.p("**Radio** holds **Enter VHF AM**, **Enter UHF**, **Enter VHF FM**, **Enter VOR/LOC**, **Enter ADF**, "
        "**ADF to DF Mark**, **Say frequencies** and **Transmit on >** (VHF AM, UHF, VHF FM). **Divert > Tune "
        "Radios** holds **VHF AM to ATC**, **UHF to ATC**, **VHF FM to ATC** and **ADF to Beacon**. The copilot "
        "reads back, for example \"Radio tuned to one two four decimal five zero\".")
    m.h(3, "6.2.2 Calls", False)
    m.table(["Call", "When"], [
        ["Height 500, 300, 200, 100, 50 ft", "On approach, when sinking more than 200 fpm."],
        ["\"Sink rate, watch your descent\"", "High sink rate close to the ground."],
        ["\"Hovering at 38 psi\" (example)", "Hover power after 3 s below 5 kt and 200 fpm."],
        ["Drift calls, \"Skids down\"", "Crew chief, in the hover and at touchdown."],
        ["\"Right / Left pedal please, Boss\"", "Slip ball off centre for the sideslip time (4.5.2)."],
        ["Torque", "Above 50 psi."],
        ["EGT, gas producer", "EGT limit; N1 above 101.5 %."],
        ["Rotor high / low", "Above 335 / below 305 rpm, in steps of 5."],
        ["Engine rpm low", "Below 6,200 rpm."],
        ["Fuel low", "Below 300 lb or 25 %."],
    ], [5.6, 11.0], size=8.5)
    m.p("**Status > LZ Brief** gives a brief on the landing zone. The divert list includes FARPs and ships with **All Sites**.")

    # ================= Mi-8
    m.h(2, "6.3 Mi-8MTV2 - Copilot and flight engineer", False)
    m.p("The copilot (voice \"Dmitry\") handles navigation, radios and limits; the flight engineer gives drift calls "
        "and \"Wheels down\". There are no Mi-8 screenshots in this edition.")
    m.h(3, "6.3.1 Radios", False)
    m.p("**Radio** holds **Enter R-863**, **Enter R-828**, **Enter Jadro**, **Enter ARK-9**, **Enter ARK-UD**, "
        "**ADF to DF Mark**, **Say frequencies** and **Transmit on >** (R-863, R-828, Jadro). **Divert > Tune "
        "Radios** holds **VHF ATC (R-863)**, **UHF ATC (R-863)**, **FM ATC (R-828)** and **ADF to Beacon**.")
    m.h(3, "6.3.2 Calls", False)
    m.table(["Call", "When"], [
        ["Height calls on approach", "As UH-1H, read from the metric VD-10K altimeter."],
        ["\"Hovering at 9.7 EPR\" (example)", "Hover power; in EPR below 24 deg C outside air temperature, else in percent."],
        ["Vortex ring", "Conditions for vortex ring state."],
        ["Drift calls, \"Wheels down\"", "Flight engineer, in the hover and at touchdown."],
        ["Rotor high / low", "Above 100 % / below 92 %."],
        ["EGT", "Above 990 deg C."],
        ["Fuel, for example \"Fuel, two hundred seventy litres\"", "Fuel state in litres."],
    ], [6.0, 10.6], size=8.5)

    # ================= OH-6A
    m.h(2, "6.4 OH-6A - Copilot", False)
    m.p("The OH-6A is a community mod. DCSCrew adds a copilot who handles navigation, radios and limits and can "
        "hold altitude and wings level. There are no OH-6A screenshots in this edition.")
    m.h(3, "6.4.1 Radios", False)
    m.p("UHF (ARC-51), FM (ARC-54) and ADF (ARC-83). **Radio** holds **Enter UHF**, **Enter FM**, **Enter ADF**, "
        "**ADF to DF Mark**, **Say frequencies** and **Transmit on >** (UHF, FM). **Divert > Tune Radios** holds "
        "**UHF to ATC**, **FM to ATC** and **ADF to Beacon**.")
    m.box("NOTE", "ADF homing in the OH-6A mod itself is not reliable. The copilot tunes the ADF; the needle depends on the aircraft mod.")
    m.h(3, "6.4.2 Calls", False)
    m.table(["Call", "Limit"], [
        ["Height calls on approach", "From the simulator height above ground."],
        ["Torque", "80.3 psi"], ["TOT", "749 deg C / 843 deg C"], ["N1", "104 %"],
        ["Rotor high / low", "514 / 465 rpm"], ["N2 low", "Below 95 %"], ["Fuel low", "80 lb"],
    ], [6.0, 10.6], size=8.5)
    m.h(3, "6.4.3 Control - altitude and wings level", False)
    m.steps([
        "Fly level at 40 kt or more, with bank within 30 deg and pitch within 20 deg.",
        "Select **Control** or press the Autopilot key (default `Ctrl+Shift+a`).",
        "The copilot confirms: \"I have control - holding <altitude> ft, wings level, collective frozen, damping the yaw.\"",
        "To take control back, select **Control** or press the key again.",
    ], "Procedure - OH-6A Control")
    m.bullets(["Too slow: \"Get me above forty knots first.\" Not level: \"Level it out a bit first, then I'll take it\".",
               "He lets go below 30 kt."])
    m.box("WARNING", "With Control on, the collective is frozen and the copilot moves cyclic and pedals. When he "
                     "lets go below 30 kt you must be ready to fly at once.")

    # ================= Gazelle
    m.h(2, "6.5 SA342 Gazelle - Copilot", False)
    m.p("The copilot works in the Polychop SA342M, L, Mistral and Minigun. In addition to navigation, radios and "
        "calls, he can hold a hover and hold level flight.")
    m.h(3, "6.5.1 Radios and NADIR", False)
    m.p("VHF AM, UHF, FM (PR4G, 8 presets) and ADF. **Radio** holds **Enter VHF AM**, **Enter UHF**, **Enter FM**, "
        "**Enter ADF**, **ADF to DF Mark**, **Say frequencies**, **Transmit on >** and **NADIR to Current** "
        "(wheel: **NADIR->Current**), which keys the current navigation point into the NADIR as BUT 9.")
    m.figures_row([("Radio.png", "Gazelle Radio submenu."), ("Radio_Transmit on.png", "Transmit on: VHF AM, UHF, FM.")], max_h=6.5)
    m.h(3, "6.5.2 Calls", False)
    m.table(["Call", "When / limit"], [
        ["Height 500, 300, 200, 100, 50 ft", "On approach."],
        ["Vortex ring, drift calls, \"Skids down\"", "Approach, hover and touchdown."],
        ["\"Hovering at NN percent\"", "Hover power."],
        ["Torque", "95 %"],
        ["T4 high (text only)", "550 deg C"],
        ["NG high (text only)", "44,300 rpm"],
        ["Rotor high / low", "430 / 360 and 330 rpm"],
    ], [6.0, 10.6], size=8.5)
    m.h(3, "6.5.3 Hover hold", False)
    m.p("When you select **Hover** in the main menu, the copilot takes control and holds the present spot, height "
        "and heading. The Hover menu opens at the same time. **Move Up** and **Move Down** change the height by 10 ft. "
        "**Turn Left** and **Turn Right** change the heading by 10 deg for each press (\"Moving up.\" and so on).")
    m.figure("Hover.png", "Hover menu. In the current menu, Hover Control is the first item, at the top of the wheel.",
             width=6.5, max_h=6.5)
    m.p("The copilot takes control only within these limits:")
    m.bullets(["Ground speed less than 6 kt.", "Vertical speed less than 200 fpm.",
               "Height from 3 ft to less than 700 ft.", "Bank and pitch within 10 deg."])
    m.p("Outside the limits he does not take control and gives the reason, for example \"Stabilize it for me "
        "please, Boss\". The Hover menu opens.")
    m.steps([
        "Bring the Gazelle to a steady hover within the limits.",
        "Select **Hover** in the main menu. The copilot calls \"I have control\". If the magnetic brake is on, he adds \"turning off the magnetic brake\".",
        "Let go of the controls. To adjust, use **Move Up**, **Move Down**, **Turn Left** and **Turn Right**.",
        "To take back control, hold the controls in the hover position. Select **Hover Control** in the Hover menu. He calls \"You have control, magnetic brake is back on\".",
        "If the copilot did not take control (outside the limits), stabilize the hover and select **Hover Control**.",
    ], "Procedure - hover hold")
    m.p("The lowest height he holds is 5 ft: \"Five feet is as low as I go. You land it.\"")
    m.box("WARNING", ["While the copilot has control, he ignores your control inputs. If you move a control, he calls "
                      "\"Boss, I have control. Hands off the controls please.\" and keeps control. If you continue to "
                      "move the controls for 10 seconds, he hands back control and gives the reason.",
                      "To take back control, select **Hover Control** or **Control - Level Flt**. Moving the controls "
                      "does not give you control.",
                      "Do not select **Hover Control** directly after **Hover** in the main menu. The copilot then hands "
                      "back control at once."])
    m.p("He also hands back control by himself, and gives the reason, when:")
    m.bullets(["The aircraft data is lost.", "Rotor rpm is less than 340, or NG is less than 30,000.",
               "Bank is more than 20 deg or pitch is more than 15 deg.",
               "The aircraft is more than 15 m from the spot or the height.", "The aircraft touches down.",
               "The hover diverges in the first 3 seconds.", "A control axis gets to its limit."])
    m.h(3, "6.5.4 Control - Level Flt", False)
    m.steps([
        "Fly at 40 kt or more, near level.",
        "Select **Control - Level Flt** (wheel: **Control Lvl Flt**). The copilot holds altitude and wings level, damps the yaw and freezes the collective. If you are climbing or descending more than 200 fpm he levels off first and then holds the new altitude.",
        "To take control back, select **Control - Level Flt** again.",
    ], "Procedure - level-flight hold")
    m.p("He lets go below 30 kt. **Move Up** and **Move Down** are not available during Level Flt.")
    m.box("WARNING", "As in the hover hold, your inputs are ignored while the copilot has control, and only the Control menu hands back.")


def ch7(m):
    m.h(1, "7 Troubleshooting")
    m.h(2, "7.1 Where to look", False)
    m.bullets(["`Saved Games\\DCS\\Logs\\DCSCrew.log` - the DCSCrew log (start here).",
               "`Saved Games\\DCS\\Logs\\dcs.log` - DCS log; load errors also appear here.",
               "`Saved Games\\DCS\\DCSCrew\\StripMap\\helper_log.txt` - strip-map helper."])
    m.h(2, "7.2 Common problems", False)
    m.table(["Symptom", "Check / action"], [
        ["No crew, no window", "Make sure that `DCSCrew.log` exists and shows `DCSCrew hook v1.0 loaded`. If not, do the install again (2.2). Look for `DCSCrew load error:`."],
        ["Crew silent in one aircraft", "`crew off for <type> (Special page)`: tick the crew under **Crew on:** (4.5.2)."],
        ["\"Crew stood down on this server\"", "The server does not export own-aircraft data. Nothing to do on the client side."],
        ["Message \"DCSCrew: add net.allow_dostring_in(...)\"", "A line is missing in `autoexec.cfg`. Run `Set up autoexec.cfg for DCSCrew.bat` (2.2), then restart DCS."],
        ["No F10 marks, no DF beacon", "The mission bridge is not up (3.2). Read the `mission bridge:` line. In a protected mission or on a multiplayer client this is normal."],
        ["Vectors refused", "\"Contact ATC to enable vectors\": call ATC, field, Inbound first."],
        ["Strip map stays empty", "\"Strip map helper isn't running\": double-click `StripMap helper.pyw`. Check `helper_log.txt`."],
        ["Grey strip map", "No tile file covers the route. Add an MBTiles file (5.1.2) or pick one in Options (5.1.3)."],
        ["New map file not listed", "Restart DCS; new files are found at DCS start."],
        ["No beacon sound", "Check **Add beacon sound** and the `DF beacon:` line in the log (5.7)."],
        ["No voice, text only", "`sound not found:` lines in the log: reinstall the mod files."],
        ["After you edit scripts or the configuration", "Select **Settings > Reload DCSCrew** two times within 5 s. If a file has an error, `reload: does not compile:` gives the file and line."],
    ], [4.8, 11.8], size=8.5)
    m.h(2, "7.3 Reporting a problem", False)
    m.steps([
        "Note the aircraft, the map, single player or multiplayer, and what you did.",
        "Close DCS (so that the log is complete).",
        "Send `Saved Games\\DCS\\Logs\\DCSCrew.log` to Toni with the description. Add `helper_log.txt` for strip-map problems and `dcs.log` for load errors.",
    ], "Procedure - report a problem")


def appendices(m):
    m.h(1, "Appendix A - Default key bindings")
    m.table(["Function", "Default", "Notes"], [
        ["Window (crew window and menu)", "`Ctrl+Shift+n`", "Opens with keyboard highlight on the wheel; closes the window."],
        ["Map on/off (strip map)", "`Ctrl+Shift+j`", "All aircraft, also without crew."],
        ["Prev leg / Next leg", "`Ctrl+Shift+[` / `Ctrl+Shift+]`", "Strip map legs."],
        ["Autopilot", "`Ctrl+Shift+a`", "Mosquito Control, OH-6A Control. Not used in the Gazelle."],
        ["Prev item / Next item", "`a` / `d`", "Wheel menu, window open."],
        ["Back / Select", "`s` / `w`", "Back closes at the top level."],
        ["F10 point key", "none", "Set on the Special page."],
        ["Strip map clock key", "none", "Set on the Special page."],
    ], [5.0, 4.6, 7.0])
    m.p("Keys are set per aircraft on the Special page (4.5.1) or in the Options panel (4.3). Some screenshots in this manual show user-set keys.")
    m.h(1, "Appendix B - Wheel menu trees")
    for name, lines in TREES.items():
        keep_next(m.p("**%s**" % name))
        m.mono(lines, size=8)
    m.h(1, "Appendix C - Log message reference")
    m.table(["Log line (DCSCrew.log)", "Meaning"], [
        ["`DCSCrew hook v1.0 loaded`", "Normal start."],
        ["`DCSCrew v1.0 reloaded`", "Reload DCSCrew done."],
        ["`config loaded (hotkey ...)`, `strip map loaded ...`, `waypoint box loaded ...`", "Parts loaded with their keys."],
        ["`<aircraft>: crew runs in client/sandbox mode (...)`", "The crew runs in the DCS sandbox (3.1)."],
        ["`Gazelle: sandbox-first - ...`", "Gazelle crew runs in the sandbox."],
        ["`mission bridge: up (...)`", "Bridge running (3.2)."],
        ["`mission bridge: not started - autoexec.cfg has no net.allow_dostring_in(...) line ...`", "A line is missing in `autoexec.cfg` (2.2)."],
        ["`mission bridge: not started - the mission state doesn't answer (protected mission?)`", "Protected mission (3.3). Other reasons: `agent file missing`, `the agent didn't answer`."],
        ["`Sandbox mode - off here: <items>`", "Functions that are not available (status line, once in each mission)."],
        ["`greeting skipped - crew stood down on this server`", "Own-aircraft export off on the server."],
        ["`crew off for <type> (Special page)`", "Crew switched off for this aircraft."],
        ["`client: dynamic slot: route from the aircraft (Export.LoGetRoute): N waypoint(s)`", "Route from the dynamic-slot planner (5.6)."],
        ["`client: dynamic slot: route from the F10 route tool's saved route \"<name>\" (...)`", "Route from an F10 route tool preset."],
        ["`strip map: route read from the aircraft (Export.LoGetRoute, dynamic slot)`", "Strip map route source."],
        ["`DF beacon: no beacon sound in the mission - added Y_morse_code.ogg to the loaded mission (...)`", "Beacon sound added (5.7); `- beacon sound not added` gives the reason when it was not."],
        ["`ATC contact: airfield <name> (<callsign>, id N)`", "ATC contact found; vectors possible."],
        ["`vectors on - automatic steer cue suppressed (n so far)`", "Normal during vectors."],
        ["`RefAlt: altimeter jump ... ignored`", "Reference altitude ignored a jump."],
        ["`cockpit writes wait until the aircraft is born (Flags.Born)`", "Normal at spawn."],
        ["`DCSCrew load error: ...`", "The mod did not load. Send the log (7.3)."],
        ["`reload: does not compile: ...`", "A changed file has an error; the old code keeps running."],
        ["`sound not found: ...`", "A sound file is missing; the call is shown as text."],
        ["`Special page: could not write ...`", "The Special page could not save its settings."],
    ], [8.6, 8.0], size=8)
    m.h(1, "Appendix D - Map sources")
    m.h(2, "D.1 Included maps", False)
    m.p("The package contains these MBTiles files, made by Toni.")
    m.table(["Map", "Theatre", "Source", "Licence"], [
        ["(list to follow)", "", "", ""], ["", "", "", ""],
    ], [5.0, 3.6, 4.4, 3.6])
    m.box("CAUTION", "Toni does not have a licence to include all the MBTiles files that he uses. You must get maps "
                     "that are not in the list above from the original source, under the terms of that source. "
                     "Do not give map files to other persons if the terms do not allow it.")
    m.h(2, "D.2 Sources", False)
    m.table(["Source", "Address", "Content"], [
        ["CombatFlite", "https://www.combatflite.com/", "Flight planning tool for DCS with offline MBTiles maps."],
        ["Graveyard of Empires", "https://patreon.voronaworks.com/home", "Charts (ONC, TPC and others) prepared for DCS theatres, in MBTiles format."],
        ["QGIS", "https://qgis.org", "Free mapping software, used to georeference scans and export MBTiles."],
        ["University of Texas Libraries", "https://maps.lib.utexas.edu/maps/topo/", "Collection of scanned topographic maps."],
    ], [3.8, 6.2, 6.6], size=8.5)
    m.h(2, "D.3 Making MBTiles from map scans", False)
    m.p("Toni made his maps by georeferencing JPG scans of paper maps in QGIS and exporting them as MBTiles. "
        "The procedure below follows that method. Menu names are those of QGIS 3.")
    m.box("NOTE", "Higher zoom levels give sharper strip maps but much larger files. Very large files are read "
                  "through their tile index; a file that is too slow is skipped (5.1.2).")
    m.steps([
        "Obtain a scan of the map as a JPG file, for example from the University of Texas Libraries collection. Check that its terms allow your use.",
        "In QGIS add a reference layer (for example OpenStreetMap from **XYZ Tiles**) so that you can check the result.",
        "Open **Layer > Georeferencer** and load the JPG with **Open Raster**.",
        "Add control points: click a grid intersection or a clear landmark on the scan and enter its longitude and latitude, or pick the same point on the reference map. Use at least four points spread over the sheet.",
        "In **Transformation Settings** select the transformation (polynomial for a flat scan, thin plate spline for a distorted one), the target coordinate system (for example EPSG:4326) and an output GeoTIFF file.",
        "Start georeferencing. QGIS writes the GeoTIFF and adds it to the map. Compare it with the reference layer and correct control points if roads or coasts do not match.",
        "Open the Processing Toolbox and run **Raster tools > Generate XYZ tiles (MBTiles)**. Set the extent to the map layer, the zoom range (the optional Caucasus map uses 7 to 12), the tile format (JPG keeps files small) and an output `.mbtiles` file.",
        "Copy the `.mbtiles` file to `Saved Games\\DCS\\DCSCrew\\Maps\\` (or to your **Second maps folder**).",
        "Restart DCS. Select the file on the Special page or in the strip-map Options, or leave **Automatic** to use the file with the best cover.",
    ], "Procedure - make an MBTiles map with QGIS")
