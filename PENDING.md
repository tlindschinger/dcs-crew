# Pending changes (next release, after Toni's full test session)

v1.09 was published at Toni's request (24 Nov 2026). Collect further changes here until the next test session.

1. RELEASED in v1.09 (redesigned by Toni): two separate settings.
   - "Units km/NM" stays, for distance only (as before v1.08's units change).
   - New "Metric/Imperial" toggle, in all aircraft:
     - Imperial: ft, lb, kt (current behaviour).
     - Metric: kg, km/h (future speed calls) and all altitudes in metres.
       - Reference altitude is entered in m, with calls at 100 m and 300 m above/below.
       - Helicopter height callouts at 200/100/50/20 m.
   - New clips are needed per voice.
   - The commit be695f8 (single combined setting) is replaced by this.
2. RELEASED in v1.09: hover power call band up to 60 ft (UH-1H was 10, Mi-8 16), with Common vol copies for the shared clips.
2b. DONE in v1.20 (approved by Toni 30 Nov; not tested in DCS):
   - Mi-8 flight engineer: "Fuel, two hundred seventy litres" when the 270 L light comes on.
     DONE (30 Nov, not committed, not tested in DCS): Mi-8 Crew/CrewCalls.lua group fuel [crewFuel270],
     clip fe_fuel_270.ogg (voice_dev, Lev, 3.96 s, with vol copies). Lamp arg 64 ASSUMED
     (DCS-BIOS LMP_300_LEFT); airborne only, 1 s hold, once per light-on, re-armed after 5 s dark;
     held while the LAMPS/FLASHER check switch (arg 150, ASSUMED) is out of OFF.
   - Port the knob-direction mislearn fix from Mi8Radios back to HueyRadios.
     DONE in v1.20: UH-1H Radio/HueyRadios.lua v0.03 (replaced job waits for a click in flight; slow mode).
2c. DONE in v1.20 (found in the 25 Nov dcs.log, approved 30 Nov; not tested in DCS):
   - After the mission stops, the hook still detects the Mi-8 in the main menu and replays the greeting (02:24:19).
   - Mi8/Huey/Mosquito MagVar keep polling the mission flags after the mission stops, and all three poll even when only one aircraft is flown ('bad argument #2 to format').
   - DONE in v1.20: aircraft detection (and the greeting) only in a running mission; MagVar v1.3 in all four
     aircraft polls only in a running mission and for the aircraft flown, and a nil flag no longer breaks format.
3. Decided (Toni): the Mosquito's tank-by-tank report stays in imperial gallons whatever the units setting.
4. RELEASED in v1.09: the Status > Weather QNH line also shows mmHg ("QNH: 1013.2 hPa / 29.92 inHg / 760 mmHg") in all aircraft.
5. Results of Toni's v1.08 test session (to be added).

## Menu keys in Settings (Toni approved option 1, 24 Nov)
- Settings panel boxes for navKeyMenu/Prev/Next/Back/Select plus Keyboard menu On/Off, saved per aircraft, duplicate check, immediate rebind. (Shipped in v1.10, untested in DCS)

## v1.10 (OH-6A + menu keys) - open questions for Toni
- Altimeter drums 325/326 smooth or stepped? (check "RefAlt: altimeter raw" in dcs.log)
- Torque 120 psi full scale, N1 = arg x 1.2, rotor 468 rpm at 100 %?
- ARC-83 homing works in the mod?
- Low-fuel call at 80 lb ok? Want an N2 low call?
- OH6MagVar is a 4th poller: still subject to the post-stop polling fix (2c). (Done in v1.20.)

## After v1.11: slip ball for the sideslip monitor (Toni approved, 25 Nov)
- Hook reads ball arg (UH-1H 133, Mi-8 15/94/23, OH-6A 302), passes on a mission flag; call when ball > threshold (start 0.25 of full deflection, config key), 60 kt / 10 ft gates kept; fallback to beta calc if arg dead.
- "ball raw" log lines for calibration. OH-6A autopilot yaw damper may use the same signal.

## v1.11 open questions (OH-6A autopilot)
- EFM takes 2001/2002/2003 from Export? signs (+ = nose up / right roll / right pedal)? args 213-215 include trim? force-trim mode? Need "AltHold: raw" log lines.
- Stale: READMEs list Navigator v3.21 (file is 3.25); old "next release" comments from v1.09 still in some files.

## Next release: auto strip map on new nav target (Toni, 25 Nov)
- When a new nav target is picked (waypoint or marker/divert), build the strip map automatically, as the map menu's Divert button does now.

## Next release: OH-6A feedback (Toni, 25 Nov)
- Altimeter drums smooth/correct but RefAlt reading jumps 1000 ft: sync drum to pointer (shipped v1.12).
- Gauge scales and 80 lb low fuel confirmed.
- ARC-83 tries to home but misbehaves (mod issue): note only.
- Add copilot "N2 low" call (<95 % airborne, re-arm 97 %).

## v1.12 shipped: needs from Toni's next log
- "AltHold: raw", "authority limit", "reversed?" lines; "altimeter raw"/"drums look"; "ball raw" (set OH-6A ballThreshold); auto strip map timing.
- Stale "next release" lines from v1.09-v1.11 still to clean up.

## Next release: LZ Brief QNH in mmHg (Toni, 25 Nov) - DONE (28 Nov, not committed, not tested in DCS)
- LZ Brief shows QNH only in inHg and hPa ("QNH %.2f in (%d hPa)"). Add mmHg (hPa x 0.750062, whole numbers), as the WX report already does.
- Same LZ-brief code in Huey_CopilotAI.lua ~l.3240, Mi8_CopilotAI.lua ~l.3237 and OH6_CopilotAI.lua (ported). Fix all three (OH-6A via port_oh6_from_huey.py) and update the tests.
- DONE: "QNH 29.92 in (1013 hPa, 760 mmHg), OAT ..." (mmHg = QNH hPa x 0.750062, rounded) in Huey_CopilotAI.lua
  and Mi8_CopilotAI.lua by hand, OH6_CopilotAI.lua by re-running port_oh6_from_huey.py; mission/ copies identical.
  Tests: test/huey/copilot_features_test.py (format at 250 m, four sea-level pressures), ported to test/oh6 and
  test/mi8 with port_oh6_tests.py / port_mi8_tests.py. Mosquito: no LZ brief (nothing to change).
- Not changed: the radar-vectors intro "QFE NN.NN inches (NNNN hPa)" (a spoken ATC line, not the LZ brief).

## DONE in v1.20: strip maps for any aircraft (Toni, 30 Nov; not tested in DCS)
- Pre-flight-style strip maps (legs from the mission route) for ANY aircraft, independent of the navigator/copilot scripts. Simulates the strip maps a single-pilot aircraft's pilot would prepare.
- Route: the player's group waypoints from the mission, read hook-side (DCS.getCurrentMission() + DCS.getPlayerUnit() / slot to find the group), not via the crew script. Leg groundspeed = the mission waypoint speeds (fallback: stripMapSpeed).
- Window: Prev / Next only (maybe Follow, using own position from Export LoGetSelfData if allowed). Divert inoperative/hidden. No auto divert map.
- Open by hotkey (Ctrl+Shift+j) without the crew window or a crew profile. Works for unsupported aircraft; supported aircraft keep the crew-script route as now.
- To check: whether the hook can read the mission and slot on someone else's multiplayer server (it might make strip maps the one feature that works there); unit conversion of waypoint speeds; ship/airfield-start waypoints; late-activated groups.

## DONE in v1.20: strip map Options panel and keys (Toni, 30 Nov; not tested in DCS)
- Hotkeys for the strip map's Prev and Next buttons (saved in DCSCrewConfig.lua; the panel has a scope choice "Apply to all aircraft" / "Apply to this aircraft only" (per-aircraft value overrides the shared one; switching to all-aircraft should offer to clear the per-aircraft override); check for clashes with the menu keys and window hotkeys, as the crew Options panel does).
- New "Options" button at the bottom of the strip map window, which opens a map options panel:
  - key boxes for Prev and Next (Apply / Defaults, same input rules as the crew Options panel);
  - an MBTiles map chooser: list every .mbtiles in DCSCrew\Maps (and the old MosquitoCrew/HueyCrew Maps folders) that covers the current route/theatre, show which is in use, and let the user pick another. Save the choice per theatre (or per route area) and rebuild the maps with it. "Automatic" keeps today's choice of default.
  - stripmap.py needs a way to be told which MBTiles file to use (today it picks by bounds/tiles).
- Also applies to the any-aircraft strip maps item above.

## Decided (Toni, 30 Nov): Mosquito altitude calls stay in feet whatever the units setting (its instruments read in feet). No metre clips.

## DONE in v1.21: strip map Options, Divert / vectors for any aircraft, ATC contact for vectors (Toni, 30 Nov / 1 Dec; not tested in DCS)
1. DONE in v1.21 (not tested in DCS). Strip map Options, map tiles: replace the < / > chooser with a drop-down list (Automatic plus every .mbtiles found).
   Add "Browse..." to pick an .mbtiles file from any other folder, saved per theatre like now.
   To check: whether the DCS GUI file dialog (FileDialog, as used by the mission editor) loads in the hook state;
   fallback is a path text box plus "Use".
   - Done: drop-down + Browse... (FileDialog ASSUMED, StripMapOptions.lua l.257) and the path box + Use; stripmap.py 0.41.
2. DONE in v1.21 (not tested in DCS). Strip map Options, leg keys: replace the single scope toggle plus Apply with two buttons,
   "Apply: All Aircraft" and "Apply: This Aircraft"; each one applies the keys with that scope.
3. DONE in v1.21 (not tested in DCS). Strip map Options: add the open/close map key (stripMapHotkey, default Ctrl+Shift+j) next to the Prev/Next leg keys,
   so it can be changed in aircraft without a DCSCrew profile too. Keep it in sync with the crew Settings key field (EditHk3),
   and keep the clash checks. Scope (all aircraft / this aircraft) to follow item 2's buttons.
4. DONE in v1.21 (not tested in DCS). Strip map vectors to final for any aircraft (Toni, 1 Dec). Single player / own server only (needs world data).
   - Strip map button "Request vectors" / "Cancel vectors". The map is temporarily replaced by a selectable list of the
     nearest airfields, FARPs and ships (like the copilot's Divert), then the runway; the map comes back when vectors end.
   - Reuse the copilot's divert list and five-mile-final planner (move them into a shared module) and the Ada ATC clips.
   - Gate: instead of a radio-frequency check, vectors need an ATC contact first; otherwise "Contact ATC to enable vectors".
     Probe v0.01 (Toni's log, 1 Dec, A-4E-C and A-10A, Caucasus): the hook callback onRadioMessage(text, duration, ...)
     fires for both sides, e.g.
       "PLAYER: Kobuleti, Springfield 1, inbound"
       "ATC (Kobuleti): Springfield 1, Kobuleti, fly heading 347 for 15, QFE 29.86, runway 07, to pattern altitude"
       carrier: "Player: Marshal, 011, Marking mom's 144 for 23, ..." / "011, mother's weather is ... CASE I recovery, expected BRC 353, ..."
     onRadioCommand never fired; the comms-menu module (onMsgStart) was not found in package.loaded. Use onRadioMessage.
     Rule: an "ATC (<field>): ... fly heading ... QFE ..." reply enables vectors to <field> (until landing, cancel,
     or a new inbound elsewhere; NO time limit - Toni, 1 Dec). "abort inbound" clears it. "You are not authorized to land" = no contact.
   - Decided (Toni, 1 Dec): no vectors without an ATC contact, also for ships/FARPs without ATC (listed, but picking one
     says "Contact ATC to enable vectors"). Carrier: the Marshal reply ("..., mother's weather ... CASE ... BRC ...")
     counts as the contact. The contact has no time limit.
   - Open: non-English game language (match the field name only?); whether onRadioMessage fires for an MP client.
   - Done: Common/ATC/ATCContact.lua v1.0 (onRadioMessage tracker, flags 6741-6744 / DCSCREW_ATC) and
     Common/ATC/ATCVectors.lua (divert list + five-mile-final planner from the UH-1H copilot). Other languages:
     the reply from the field last called (120 s) with a 3-digit heading and a pressure counts. Still open: MP client.
5. DONE in v1.21 (not tested in DCS). Strip map Divert for any aircraft (Toni, 1 Dec): show the Divert button again in aircraft without a DCSCrew profile
   (hidden since v1.20). It opens the airfield / ship / FARP list as in the crew aircraft (same list as item 4, in place of
   the map); picking one builds the strip map from the present position to that destination, as before.
   No ATC contact needed for Divert. Single player / own server only (needs world data and own position);
   on other MP servers the button stays hidden or says why. Share the list and its code with item 4.
6. DONE in v1.21 (not tested in DCS; Navigator 3.29, UH-1H Copilot 0.13, Mi-8 0.07, OH-6A 0.09). ATC contact instead of the radio-frequency check for vectors in ALL aircraft (Toni, 1 Dec), including the
   UH-1H / Mi-8 / OH-6A copilots and the Mosquito navigator. Same rule as item 4 (onRadioMessage "ATC (<field>): ...
   fly heading ... QFE ..." or the carrier Marshal reply; no time limit; cleared by landing, cancel, "abort inbound",
   or an inbound elsewhere). Otherwise "Contact ATC to enable vectors". The copilots' radio-tuning help stays.
   Ships/FARPs without ATC: no vectors (carrier via Marshal). Match the field name for non-English languages.

## DONE in v1.22: ATC callsign fix (Toni's GermanyCW log, 7 Dec; not tested in DCS)
- DCS ATC names fields by the map's Radio.lua callsign ("ATC (MELODRAMA)" = Damgarten), so v1.21 had no airbase id and
  the Navigator refused vectors. ATCContact 1.1 maps callsign -> airfield id via MapRadio 1.03 R.callsigns(); hook 1.22.

## DONE in v1.23: everything approved 12 Dec (not tested in DCS)
- Mods\Services\DCSCrew + small hook loader, DCS Options > Special page, bundled Python; wheel-only crew menu;
  crew on a multiplayer client (Common\Client); QFE in mmHg in radar vectors; strip map Auto tile label, CUM time,
  h:mm:ss legs, kneeboard same format. Hook 1.23, Navigator 3.30, UH-1H 0.14, Mi-8 0.08, OH-6A 0.10, stripmap.py 0.42.

## Next version: tile drop-down label (found in the v1.21 Options mock-up, 1 Dec; Toni approved 12 Dec) - DONE in v1.23 (not tested in DCS)
- Tile drop-down: "Automatic (best cover) - now caucasus_z12.mbtiles [saved]" is cut to "... now cauca...". Shorter label,
  e.g. "Auto: caucasus_z12.mbtiles [saved]", so the file name fits.

## Next version: move to Mods\Services and a DCS Options > Special page (Toni, 7 Dec) - DONE in v1.23 (not tested in DCS)
1. Install layout: everything possible moves to Saved Games\DCS\Mods\Services\DCSCrew\ (core, profiles, aircraft modules,
   StripMap, ATC, Sounds, helper), with an entry.lua (declare_plugin, Options entry, version). Only a small loader stays in
   Scripts\Hooks\DCSCrew_hook.lua (DCS does not run Lua from Mods\Services by itself; same pattern as SRS / LotAtc).
   Saved data (config, maps, strip map output, kneeboard) stays in Saved Games\DCS\DCSCrew\.
   Upgrade: the hook detects an old Scripts\DCSCrew folder and says to delete it (or ignores it); README install steps.
   Paths to update: core loader, profiles, crew mission scripts, MagVar/MosquitoAuto, StripMap + helper, sounds, tests, zip layout.
2. Options > Special > DCSCrew page (optionsDb.lua + options.dlg, read with OptionsData.getPlugin, saved by DCS in
   Config\options.lua; pattern from Toni's DCS-ROLEX upload; allow_in_simulation = true):
   - all key binds at a glance: window, strip map on/off, Prev/Next leg, autopilot, menu keys, per aircraft
     (shared default plus a row per DCSCrew aircraft and "other aircraft");
   - second maps folder (edit box for a path; Browse button only if a DCS file dialog works there - to check);
   - later candidates: units (Metric/Imperial, km/NM) and other config-file settings.
   Migrate the current keys from DCSCrewConfig.lua once; decide which side wins afterwards (Special page = source of truth).
3. Strip map Options (Toni, 7 Dec): KEEP the map tile chooser in the in-game strip map Options as a backup, and keep
   the picture method there. Leg-key fields and the Apply buttons move to the Special page. Automatic tile choice
   searches DCSCrew\Maps and the second folder.
   Decided (Toni, 7 Dec): an in-game tile pick overrides the Special page for that theatre until set
   back to "Use Special page setting"; the strip map shows which one is in effect.
4. Special page, map tiles per theatre (Toni, 7 Dec): a list of terrains, each with a drop-down of the .mbtiles files
   found in DCSCrew\Maps and the second folder, with "Automatic" as the first option (default).
   optionsDb.lua builds the combo items with lfs when DCS loads the options (ASSUMED: at start-up, so new files need
   a DCS restart); the stored value is the file name, so a moved/removed file falls back to Automatic with a note.
   Terrain list: the installed terrains (Mods\terrains folders) or a fixed list - to check.
5. Decided (Toni, 7 Dec): the crew window Settings key boxes stay for now (kept in sync with the Special page).
6. Python for the strip map, ship both (Toni, 7 Dec):
   - B (main): bundle python.org's embeddable Python 3.12 (amd64) with Pillow preinstalled in
     Mods\Services\DCSCrew\Python\; StripMap tries it first (pythonw.exe), then the system Python as now.
     No install step; nothing on PATH. Include the Python/Pillow licence files. About +15-20 MB.
   - A (fallback): "Install Python for DCSCrew.bat" in the mod folder: checks py -3; if missing, installs Python 3.12
     per user (winget, else the python.org installer silently, PrependPath + launcher); pip install --user pillow;
     runs a stripmap self-test and reports. Only needed if the bundled Python is missing or blocked (antivirus).
   - Install steps for users: unzip, copy the Mods and Scripts folders into Saved Games\DCS (merge). Nothing to run
     unless the strip map reports that Python is missing; then run the .bat.

## Next version: remove the "boxes" menu layout (Toni, 7 Dec) - DONE in v1.23 (not tested in DCS)
- The wheel becomes the only crew menu layout. Remove the boxes (list) GUI and the Boxes/Wheel selector
  (Settings button BtnMenuStyle, config.menuStyle).
- Saved configs with menuStyle = "boxes" are migrated to the wheel silently; the key is then dropped.
- Clean out the boxes-only code in DCSCrew_core.lua (menuSkinNormal/HL, the 480 x 256 window size) and CrewWindow.dlg,
  and update the tests, READMEs and the manual (on hold) to match.
- To check: anything that only works in the boxes layout (e.g. long labels, more than 9 entries per page) needs a wheel
  equivalent before removal.

## Future version: crew on a multiplayer client (Toni, 12 Dec; method from the Edward mod) - DONE in v1.23 (not tested in DCS)
Sound probe v0.01 result (Toni, 12 Dec, SP and MP client): require('sound').playSound(full path) from the Hooks
side plays our .ogg and .wav clips. A new playSound cuts off the one playing ("sink rate" lost to "500"), so the
hook needs its own queue using clip durations (as the mission side's outSound queue does). Volume (Toni, 12 Dec): only the main Volume slider changes it; Helmet, In Cockpit and World do not. Use our own
crew volume setting (Sounds\volNN folders) for the level on a client.
dcs.log (12 Dec): played in SP (F4U-1D_CW), as MP client in spectators and in a UH-1H; that server had ownship
export on. Module 'sound' has 16 functions: exit, getDevices, getLayouts, getWaveInfo, init, pauseMusic, playMusic,
playPreview, playSound, resumeMusic, setEffectsGain, setMusicGain, stopMusic, stopPreview, update, updateS... (log
line cut). No stopSound. getWaveInfo may give clip length for the queue (to probe; else read the .ogg header).
Plan (Edward's pattern):
1. Client detection: DCS.isMultiplayer() and not DCS.isServer(). SP and host keep the mission-env scripts as now.
2. On a client, load the same crew scripts (Navigator, UH-1H/Mi-8/OH-6A copilots) into a setfenv sandbox in the
   hook, with stand-ins: own aircraft from LoGetSelfData/LoGetVectorVelocity/LoGetAltitudeAboveGroundLevel/TAS;
   timer from DCS.getModelTime(); land.getHeight = Terrain.GetHeight; coord via LoCoordinatesToGeoCoordinates;
   airbases from Terrain.GetTerrainConfig('Airdromes') + Radio.lua; user flags as in-memory values;
   trigger.action.outSound -> the hook sound queue; outText -> the crew window; no F10 menus.
3. Player export off (LoIsOwnshipExportAllowed() false): crew stands down with a message; the strip map from the
   mission route stays.
4. Cockpit writes only after LoGetSelfData().Flags.Born (Edward: earlier writes crash DCS) - also on SP/host.
5. Open: ships/moving carriers on a client (no export of other units); onRadioMessage on a client (ATC contact).

## Next version: cumulative time in the strip map header (Toni, 12 Dec) - DONE in v1.23 (not tested in DCS)
- Each leg header adds the planned time from the start of the route to the end of that leg, labelled "CUM",
  e.g. leg 1/2 "5:00 @ 240 kt  5:00 CUM", leg 2/2 "2:00 @ 180 kt  7:00 CUM" (stripmap.py l.375, the LEG i/n line).
- Sum of each leg's own time at its own planned speed. Format m:ss up to 59:59, h:mm:ss from 60 minutes (Toni).
- Divert map (one leg): no CUM (Toni, 12 Dec).
- Check the header still fits the strip width with the longer line (wrap or smaller font if not).

## Next version: QFE in mmHg in the spoken radar-vectors call (Toni approved 12 Dec) - DONE in v1.23 (not tested in DCS)
- The spoken vectors intro (ATCVectors.lua l.687-690; UH-1H/Mi-8/OH-6A copilots ~l.3052-3071) adds the QFE in mmHg.
  Text line: "QFE 29.92 inches (1013 hPa, 760 mmHg)". Spoken unit choice and clips: see the build notes.

## Approved 12 Dec: build everything above for the next version, including the multiplayer client - DONE in v1.23 (not tested in DCS)
(ships and moving carriers on a client to be tested later).

## Later (noted 12 Dec, after v1.23 MP client)
- Mosquito bomb-panel automation (MosquitoAuto) on a multiplayer client: skipped in v1.23 (crew-window note).
  -> FOR THE NEXT VERSION (Toni, 12 Dec): on a client the Navigator (client sandbox) calls the bomb-panel
  sequence directly instead of setting mission flag 7701, and the switches are pressed from the hook with
  Export.GetDevice(id):performClickableAction(cmd, value) (as Edward's EdwardControls.lua does on clients), behind
  the v1.23 Born gate; same mosquito_bomb_panel.lua and switch order; "bomb panel set up complete" through the
  client sound queue. SP/host keep the flag + mission-state route. Needs player export on (otherwise the crew
  is stood down anyway). To check in DCS: the switches move on a client, one at a time, and nothing is pressed
  before Born.
- On a client: AI/enemy units, F10 marks, DF beacons and moving ships are not available (v1.23 limits); test ships later.
- Moving ships on a client via world-object export (Toni, 12 Dec): in ClientWorld.lua read live ship positions
  from Export LoGetWorldObjects() (as Tacview does), heading from the object, speed from two samples a few seconds
  apart; moving friendly/neutral carriers then become divert targets with the moving-deck vectors. Only when the
  server allows object export (LoIsObjectExportAllowed()); otherwise keep the v1.23 behaviour and say why.
  To check in DCS: LoIsObjectExportAllowed() on real servers, whether other-coalition ships appear, and whether
  the object's unit name matches the mission unit name (for deck data). SP/host unchanged.
- Pasted F10 coordinates as a target (Toni, 12 Dec): F10 map Alt+click window has a copy-to-clipboard button.
  Add a paste row in the crew window and the strip map: edit box (Ctrl+V, ASSUMED to work in dxgui) plus a
  "Paste" button that reads the Windows clipboard via the bundled Python (fallback). Parse DMS, deg+decimal min,
  decimal deg and MGRS (all F10 Ctrl+Y formats); convert with the terrain module; the point stands in for an F10
  mark (marks don't reach a client): Direct-to leg / divert target with bearing, distance, time; name "PASTE n" or
  a typed label. Works in SP, host and client (no export needed).
  Needs from Toni (testing 13 Dec): the exact copied text for each F10 coordinate format; whether a DCS edit box
  accepts Ctrl+V.
  Got (Toni, 13 Dec, Germany map): one Alt+click copy gives the whole block, every format at once:
    Metric: X-00210739 Z-00717980
    Lat Long Standard: N 52°17'15"   E  9°56'12"
    Lat Long Precise: N 52°17'15.68"   E  9°56'12.78"
    Lat Long Decimal Minutes: N 52°17.261'   E  9°56.213'
    MGRS GRID: 32 U NC 63903 93450
    Altitude: 81 m / 267 feet
  Parser: prefer the Metric line (DCS's own x/z, sign + 8 digits: X = -210739, Z = -717980 -> no conversion
  at all, exact on every terrain); else Precise / Standard / Decimal-minutes lat/long; MGRS last. Altitude line
  -> point elevation. A single line pasted or typed alone works too. Ctrl+V in a DCS edit box: still to check. To check in DCS later: MGRS conversion on each terrain.
- F10 crosshair capture (Toni, 12 Dec), second way into the paste/manual target: as DCS TheWay does
  (dcsFiles/TheWay.lua), in the F10 view a key shows a small centre crosshair dialog; pressing it reads
  Export LoGetCameraPosition() (map centre) and LoGetAltitude(x, z) and stores the point as "MARK n" -> same
  Direct-to / divert path. No clipboard, no coordinate formats. Needs player export on (as TheWay).
  To check in DCS: LoGetCameraPosition() from our hook gives the F10 map centre; a hook dialog stays visible
  over the F10 map.
- Manual waypoint input box (Toni, 12 Dec), in the Navigator/crew window AND the strip map: one text box for a
  Direct-to waypoint. Typed by hand, or pasted from the F10 Alt+click copy (this box replaces the separate paste
  row above; the Python "Paste" button fills the same box if Ctrl+V doesn't work). Accepts the F10 formats
  (DMS, deg+decimal min, decimal deg, MGRS) and lenient hand-typed forms (e.g. N4155.2 E04151.5); shows the
  parsed position for confirmation before it becomes the Direct-to leg / divert target (bearing, distance, time).
  Works in SP, host and on any MP server regardless of export settings (no Export calls needed).
- Mi-8 copilot autopilot (Toni, 12 Dec): same logic as the OH-6A Autopilot\AltHold.lua (v1.13): on the hotkey /
  menu the copilot takes control, freezes the collective where it is, holds the altitude with the cyclic (pitch)
  and keeps the wings level (cyclic roll); "I have control" / "You have control"; voice lines in Dmitry's voice.
  New Aircraft\Mi-8MT\Autopilot\AltHold.lua from the OH-6 file, Mi-8 axes/args and gains (all ASSUMED, retuned
  for a much heavier, slower-responding helicopter; first flight with raw logging like the OH-6 v1.12).
  Questions/checks: the Mi-8's own autopilot (roll/pitch/yaw channels, altitude channel works on the collective)
  - keep its roll/pitch/yaw channels on as dampers and keep its altitude channel off while ours is engaged?
  Whether LoSetCommand cyclic/collective axes work with the Mi-8 trimmer (and the Special-option trimmer mode);
  yaw: leave pedals to the Mi-8 yaw channel (no yaw damper of ours) unless it drifts. Hotkey default TBD.
  Decided (Toni, 12 Dec): Mi-8 AP roll/pitch/yaw channels stay on as dampers, its altitude channel off while ours
  flies; pedals left to the Mi-8 yaw channel; hotkey Ctrl+Shift+a. Must work with any stick (spring, springless,
  FFB) and every Mi-8 trim option (None / Instant / Fade / Applied upon Recentering, or the older Default /
  Central / no-springs-FFB). Risk: the hand-back jump when the pilot's stick isn't where the copilot's cyclic is.
  Plan: hand back by pressing the Mi-8 trimmer at the copilot's cyclic, then a short fade; test each trim mode on
  Toni's stick (modes can be switched in Options). If it can't be made smooth in every mode: back burner.
  Needs from Toni: his Mi-8 Special-page trim settings and whether FFB is on.

## Multiplayer client gaps (Toni, 12 Dec)
1. ATC contact on a client: Toni checks tomorrow (13 Dec) whether onRadioMessage fires on a client (v1.23 log line).
   If it doesn't: on a client the player's own ATC radio call (the comms-menu call to the airfield) counts as the
   contact. Keep the v1.23 rule (contact from DCS's reply) everywhere it works.
2. Threat calls on a client: other aircraft, ground units and missiles in flight from Export LoGetWorldObjects()
   when the server allows object export (same source as the moving-ships item); otherwise no threat calls, as now.
3. Airfield sides on a client: starting coalition of airfields from the mission file the client already reads, so
   hostile airfields are marked/left out of the divert list. Captures during the mission are not seen (note it).
4. DF on a client (no transmitters can be created there): instead of the Divert Beacon / DF truck, the crew tunes
   the ADF/ARK to the closest NDB within 5 NM of the divert target, from the terrain's beacon list; none within
   5 NM -> no tuning, and the crew says so. (Distance assumed nautical miles.)
Not possible on a client (decided, not in pending): signal flares at the divert airfield (only the server can spawn
effects; the menu item says it's not available on a client) and the "We're hit" damage call (no hit events).
- Duplicate "ADF to Beacon" (Toni, 12 Dec): in the helicopters it's in Divert > Tune Radios (CREW_TEXT.DF.tuneDivert:
  the Divert Beacon) and in Radio (CREW_TEXT.DF.tuneLast: the LAST DF beacon - a DF<kHz> F10 mark such as DF350, or
  the divert beacon if that was last). Toni asked to keep it only under Divert > Tune Radios. Found: the Radio item
  is the only way to tune a DF-mark beacon. Proposed: rename the Radio item "ADF to DF Mark" (tunes the last DF
  mark only) instead of removing it; Mosquito "R1155 to Beacon" in Radio the same ("R1155 to DF Mark").
  Decided (Toni, 12 Dec): rename - helicopters "ADF to DF Mark", Mosquito "R1155 to DF Mark" (Radio menu; tunes the
  last DF mark only; no DF mark yet -> "No DF mark yet. Put a DF<kHz> mark on the map (e.g. DF350)."). Divert > Tune
  Radios keeps "ADF to Beacon" / "R1155 to Beacon" for the Divert Beacon. Update the wheel menu tree for the manual.

## PLANNED (Toni, 13 Dec): "Middle Way" - scoped 13 Dec, see "Middle Way plan" below (MP client test passed)
Run the crew in the Common\Client sandbox everywhere (SP, host and client: one crew, same behaviour, SP tests cover
MP; Export world objects always allowed in SP -> threats and moving ships). Use the mission environment only for
optional extras when it is reachable (SP / host with the autoexec "server" + "mission" lines): DF transmitters
(Divert Beacon, DF marks), signal flares, F10 marks, the "We're hit" call, the F10 menu, DCS text messages, live
airfield sides. Without the autoexec lines / on a client: sandbox only, with NDB tuning, the manual waypoint box and
crosshair capture in place of the extras. Decide only after Toni's client test shows the sandbox works in DCS.

## Strip map additions (Toni, 13 Dec)
1. Elapsed-time clock in a strip above the strip map (reference photo from Toni: aircraft ELAPSED TIME clock,
   black face, sweep seconds hand, minute hand, knob lower left; copy in ~/workspace/v123/elapsed_clock_reference.png,
   not in the repo). Face + hands as pre-made pictures (about 160 px; ~60 positions each for the seconds and minute
   hands, swapped every second, like the wheel slices; made by a script like make_wheel.py). The knob is one
   clickable button: start -> stop -> reset; optional key on the Special page key list. Runs on DCS model time
   (stops when paused, correct at accelerated time). Show/hide option for small screens.
   To check in DCS: the window with the extra strip fits; the hands step cleanly; the knob click area.
2. Minute marks on the strip map (stripmap.py): a small tick across the track every minute, bigger labelled ticks
   every 5 minutes ("5", "10", ...). Route map: counting up from the first waypoint, planned leg speeds (same times as
   the CUM header). Divert map: counting from the origin (aircraft position when the divert map is made) at the speed
   used for its header times. Kneeboard pages get the same marks. Starting the clock at the first waypoint lines its
   minute hand up with the marks (nothing extra to build).
- TGT? checkbox (Toni, 13 Dec) for the manual waypoint box and the F10 crosshair capture (Navigator/crew window and
  strip map): ticked, the point gets the status of a TGT marker / target waypoint (tag "TGT", as a mark reading
  "TGT" / "Target"): Mosquito bomb-run target (counts as the newest TGT marker in the v3.28 target choice), fuel/ETE
  "At TGT" lines, strip map target symbol. Unticked: a plain Direct-to point. Works on a client too (no F10 marks
  needed).
  -> Changed (Toni, 13 Dec): a tag drop-down replaces the TGT? checkbox: None (plain Direct-to, default) / TGT / IP /
  LZ / PZ / HOME (the crews' MARKER_TAGS). The point then counts as an F10 mark with that tag, in every aircraft
  (e.g. IP + TGT for a Mosquito bomb run, LZ for the helicopters' LZ Brief). Same in the crew window and the strip map.

## v1.23 test finding (Toni, 13 Dec): strip map Options - map list can't be selected
- Toni: the map list populated but there was no way to select a map.
- Cause (design): the list under "Map tiles" (MapList) is a read-only text label. Selection only works via the
  button above it ("Use Special page setting  v"), which opens rows of buttons, then "Use and rebuild".
  Not obvious; also unknown whether that button's click works in DCS (asked Toni).
- NEXT VERSION (Toni approved 13 Dec): replace the text list with clickable rows (one button per choice, More... for paging),
  drop the separate drop-down button; click a row = choose, "Use and rebuild" saves. Log each click ("strip map: map row n").
- F10 copy: Ctrl+V works in a DCS edit box (Special page maps-folder box, Toni 13 Dec). Not yet tried in an in-flight hook window (strip map path box); keep the Python Paste button only as a fallback if that fails.

## Next version: crew on/off per aircraft on the Special page (Toni approved 13 Dec)
- One checkbox per aircraft on DCS Options > Special > DCSCrew: Mosquito Navigator, Huey crew, Mi-8 crew, OH-6 crew (default on).
- Unticked: the hook doesn't load that aircraft's crew at mission start (no voices, no wheel menu items, no auto bomb
  panel, no client crew) - e.g. to run Edward in the Mosquito instead. Takes effect at the next mission start.
- Strip map stays available on its own key when the crew is off (Toni confirmed 13 Dec).
- Log line at start: "crew off for <type> (Special page)".
- Check in DCS: DbOption checkbox shows and saves in options.lua; unticked Mosquito + Edward installed -> no DCSCrew menu/voices, Edward works.

## v1.23 MP client log (Toni, 13 Dec) - findings
Worked (client, "Through The Inferno" GermanyCW, Mosquito then Huey): client world up, voices (getWaveInfo ok),
wheel/window commands, divert, R1155/T1154/VHF/UHF/ADF tuning via GetDevice, onRadioMessage fires on a client ->
ATC contact -> vectors with QFE inches/hPa/mmHg, crew calls, slip ball, slot change Mosquito -> Huey restart,
terrain runway keys. Export-off server (BASIS): crew stood down correctly (R1155 "radio not reachable" confirms export blocked).
SP Mosquito after: MIST + Navigator loaded by mod, route map built (helper), Special page key check rejected a paste.
- => ATC contact fallback (MP gaps item 1) NOT needed; keep onRadioMessage.
Fixes for the next version (proposed, awaiting Toni):
1. Strip map on a client: os.execute does nothing and io.popen is nil while connected to a server; the build waited
   ~6 min until the helper was started by hand. Fix: start "StripMap helper.pyw" (bundled pythonw) from the hook at
   DCS start-up, before any server join (single copy; it already quits 15 min after DCS closes). Log "helper started at DCS start".
2. Stood down (export off): the greeting still played and crew commands still ran (R1155 "radio not reachable").
   Fix: no greeting; window/wheel commands answer "crew stood down on this server" (strip map stays).
3. Browse... : "no file dialog in the hook" (both sessions). Fix: remove the button; path box + Use stay (Ctrl+V works).
4. Client "ADF to Beacon": said "DF beacon at Landstuhl is off" then tuned the ADF to 350 kHz anyway. Replaced by the
   NDB item (MP gaps item 4); until then don't tune when there's no beacon.

## DONE in v1.24 (Toni approved 13 Dec; built 13 Dec, not tested in DCS)
Everything above marked for the next version: Mosquito bomb panel on a client, moving ships / threat calls via
LoGetWorldObjects, airfield sides from the mission file, NDB tuning on a client, "ADF/R1155 to DF Mark" rename,
manual waypoint box (crew window + strip map) with the tag button and F10 point crosshair, elapsed-time clock,
minute marks, clickable map rows, Browse removed, helper started at DCS start, stand-down fix, per-aircraft crew
check boxes. Fix 4 applies in SP/host too (an off DF beacon is not tuned). Waypoint bearings shown in deg M.
Still open: Mi-8 autopilot (later), "Middle Way" (future), dead MosquitoAuto export fallback (Toni not asked again).

## Next version: protected (encrypted) missions - client-mode fallback in SP (Toni approved 13 Dec)
Toni's campaign test (v1.24, SP, protected campaign mission; that session's log not received - the dcs.log sent was a
later DCS start): the Navigator greeting played, the wheel opened but was blank, the strip map read the mission route
and found divert airfields, and vectors ran when started by hand (ATC contact did not start them).
=> the hook and the mission-file read work; only the crew injected into the mission is blocked.
Plan: in SP, when the crew injection fails (or the mission is protected), run the crew in client mode as on another
server (Export world objects, GetDevice tuning, onRadioMessage ATC contact). Auto, with a log line; maybe a Special-page
override. Same client limits: no F10 marks, DF beacons, flares or F10 menu.
Log received (13 Dec, Freeman's Folly campaign, "MJ-Wunderwaffe Chemistry", MosquitoFBMkVI, .pak.crypt):
- "Navigator not loaded: net.dostring_in('mission') failed: Invalid state name" - the mission Lua state is blocked
  (MosquitoAuto self-test mission: "Invalid state name"); server and export states work (self-test export ok,
  Export.LoLoCoordinatesToGeoCoordinates ok). Mission route read (PLAYER RED 4, 12 waypoints), divert list 3 airfields.
- So the trigger for the fallback is exactly this error. Also: the log line wrongly suggests autoexec.cfg here -
  say "protected mission - crew in client mode" instead. MosquitoMagVar then polls flags 7710-7712 for nothing
  (should use the client position source). The wheel is blank because its menu comes from the Navigator script.
v1.24 items seen working in that log (Toni's flight; still to confirm on screen): helper started at DCS start,
all builds ok, clickable map rows (rows 2/3/4, tiles saved for TheChannel), clock knob start, waypoint box from the
strip map with TGT / LZ tags, Options tile change rebuilds.

## v1.24 test finding (Toni's dcs.log, 13 Dec, "ship strike.miz", F4U - no profile, strip map only)
Every strip-map build failed: "ImportError: cannot import name 'draw_minute_marks' from 'kneeboard_core'".
Cause: a v1.23 helper (pythonw) was still running from the previous DCS session ("helper already running at DCS
start"); the helper reloads stripmap.py per build but keeps the old kneeboard_core module in memory.
Workaround: end pythonw.exe in Task Manager, then restart DCS.
Fix (next version): the helper reloads kneeboard_core (and any local module) before stripmap; HELPER_VERSION bump;
HelperStart.lua reads the version in helper_alive.txt and starts the bundled helper when the running one is older
(the new one already stops an older copy).
Not tested in that log (F4U has no profile): crew, waypoint box from the crew window. Waypoint box in the strip map
read lat/long and made a diversion map request (build failed as above). Clock window 424x898 shown.

## DONE in v1.25 (Toni approved 13 Dec; built 13 Dec, not tested in DCS)
- Protected SP missions: crew in client mode when net.dostring_in('mission') fails ("Invalid state name"); log text fixed.
- Strip map helper v0.32: reloads all local modules per build; HelperStart replaces an older running helper.
- Minute numbers beside the 1-minute ticks (5-minute bars unchanged); route, diversion and kneeboard maps.
Toni confirmed in v1.24 (13 Dec): minute marks, clock hand moves/resets (likes the digital display), TGT/LZ labels
on the diversion map, clickable map rows. F10 marks on a client: no Lua method known (M2W uses Alt+click) - not pursued.
Open: crew scripts' texts say "on a multiplayer client" also in a protected SP mission (generalise later if wanted).

## DONE in v1.26 (Toni approved 13 Dec; built 13 Dec, not tested in DCS)
Toni: v1.25 works very well in the campaign mission (13 Dec).
Toni confirmed in v1.24 MP (Persian Gulf, UH-1H): almost everything works; Divert to an airfield builds the map.
- Fix (ready, uncommitted until approval): a pasted waypoint sent with "Use" (crew window) built no strip map on a
  client. Cause: no mission route on the client, so the new target never reached the strip map. Now WP.use asks the
  crew for the quiet diversion map (StripMap.crewDivertFor, flag = 2), same path as Divert to an airfield.
- Label "Manual WP:" left of the waypoint entry box, in the crew window and the strip map window (entry box narrowed).
- Open: that MP client logged "airfield sides: not in the mission file (no mission file name)" - no route on the strip
  map on that server. Not fixed.

## DONE in v1.27 (Toni approved 13 Dec; built 13 Dec, not tested in DCS)
Toni, 13 Dec (revised the same day: the first fix was dropped).
- Wheel labels: "Select Marker" -> "DCT Marker", "Select WPT" -> "DCT Waypoint"
  in all four crew scripts (Huey, Mi-8, OH-6, Mosquito), tests and README.
  Behaviour unchanged: DCT Waypoint still builds the automatic diversion map
  (the aircraft may be off route, cutting a corner or skipping legs).
- Strip map "Prev Leg" / "Next Leg" (72 px buttons, were "< Prev" / "Next >"):
  show the previous / next route leg and make its end waypoint the crew's nav
  reference through the crew's own "DCT Waypoint > WPn" wheel item
  (core RL.selectRouteWaypoint, MENU_CMD flag; same path on a MP client). That
  target change does not build a diversion map (StripMap auto.expect, 30 s).
- From a diversion map toward route WP n: Next Leg = leg n -> n+1 (WP n+1),
  Prev Leg = leg (n-1) -> n (WP n, rejoin on that leg); ends clamp to the
  first / last leg. Diversion toward a non-route target (marker, NEAREST,
  pasted waypoint): both resume at the leg toward the crew's current / last
  route waypoint (first leg if that was WP1), else the leg nearest the
  aircraft. Crew aircraft: Next Leg no longer steps onto the diversion page;
  Follow shows it while the crew steers to that target.
- No crew (route from the mission file): page only, as before (Next Leg after
  the last leg still opens the Divert-list map).
- ASSUMED (needs DCS): the crew script answers the MENU_CMD for the waypoint
  item and resends the route with "m,WPn:n" within 30 s (host and MP client).
Toni confirmed v1.25 in MP (13 Dec, extensive test): works very well; manual waypoint map needed a Divert click on the strip map (fixed in v1.26/1.27: Use asks for it).

## Minor fixes list (started 13 Dec, Toni) - items 4-7, 9, 10 DONE in v1.28 (Toni approved 14 Dec; not tested in DCS); 12, 13 DONE in code (v1.29); 14, 15 DONE in code (v1.30), 14 replaces 3
Collect small fixes here; build only with Toni's approval.
1. Crew texts say "on a multiplayer client" also in a protected single-player mission (client-mode fallback, v1.25).
2. MP client (v1.24 log, Persian Gulf): "airfield sides: not in the mission file (no mission file name)" - the strip
   map had no route on that server.
3. Prev/Next Leg (v1.27): the crew must confirm the waypoint within 30 s, otherwise a diversion map is drawn (check in DCS).
   REPLACED by item 14 (v1.30): no confirm window any more.
11. Empty cmd.exe window stays open from DCS start (Toni, 14 Dec, screenshot; log "helper started at DCS start
   (start "" /B ...)"). DONE in code for v1.29 (not tested in DCS): helper start (HelperStart.lua) and per-build
   start (StripMap.lua) use 'start "" /MIN', no /B, so Python no longer shares cmd.exe's console; 2> error file,
   quoting and the helper replace logic unchanged. A brief console flash from os.execute itself may remain.
   NOT fixed in v1.29 (Toni's v1.29 log: start "" /MIN ... -> 0, but with Windows Terminal as default terminal the
   empty cmd.exe tab stayed; see 15).

## Middle Way plan (scoped 13 Dec by mpclient_dev; release 1 started 15 Dec, branch middle_way)
Crew always in the Common\Client sandbox; mission env only as a bridge for extras when reachable.
Size: ~8-10 files + new MissionBridge.lua; about +1500/-200 Lua lines, ~1000 test lines; 8 work steps.
Releases:
1. Special page "Crew runs in: Auto / Mission scripting / Sandbox" (Auto = today). Sandbox opt-in in SP, no bridge;
   test harness runs crew tests in both modes. Lets Toni compare one mission in both modes.
2. Outgoing bridge: DCS text, DF beacons / Divert Beacon / DF marks, flares, F10 marks, F10 menu.
3. Incoming relay: mark events, "We're hit", own shots / bomb impact scoring, live airfield sides.
4. Auto = Sandbox + bridge; Mission mode kept as fallback; MosquitoAuto flag 7701 retired after one release.
SP losses without the bridge: DF beacons/marks, flares, F10 marks as targets, "We're hit", impact scoring, F10 menu,
native DCS text, live captured sides. Values from Export instead of the mission API (fuel, ammo, life, in air) - ASSUMED
equal until flown. Risks: one-poll event delay, hook frame cost, double crew if a mission embeds the script (stays in
Mission mode). Open for Toni: is Export-based fidelity acceptable in SP (decide after release 1).

## Middle Way release 1 candidates (branch middle_way; not built, not tested in DCS)
Toni approved the code work on 15 Dec ("I think we are ready to start the Middle Way migration"). No build yet.
- Special page "Crew runs in: Auto / Mission scripting / Sandbox" (page option runsIn, config crewRunsIn, all aircraft,
  on the clock row). Read once per mission (first aircraft check); a change mid-mission is logged and applies from the
  next mission. Auto = as before; Mission scripting = Auto in release 1; Sandbox = CL.force(.., true) in SP / host for
  the Mosquito, UH-1H, Mi-8 and OH-6A, the Gazelle's mechanism (RL.sandboxMode). The Gazelle is always Sandbox.
- One log line: "<Huey>: Crew runs in: Sandbox (Special page) - crew runs in client/sandbox mode (single player|host),
  mission environment not used". Status "on this PC (sandbox)".
- Lost-features note (profile.lua sandboxLosses), once when the sandbox world starts: crew-window status line
  ("Sandbox mode - off here: F10 marks, DF beacons, flares, damage, gunfire calls, [bomb reports,] captures, DCS
  messages"), the full list in the message box (25 s) and DCSCrew.log. List: README.md "Middle Way release 1".
- Tests: test/common/crew_env_test.py (each of the 4 crews in SP in Auto / Mission scripting / Sandbox, host, Gazelle
  with Mission scripting, mid-mission change, aircraft change). Other crew tests run the Mission scripting path
  (mission-runtime harness); client_sandbox_test / client_ndb_test / gazelle tests run the sandbox path.
DCS checks (Toni):
1. Special page shows "Crew runs in" with Auto / Mission scripting / Sandbox; the choice is saved (DCSCrewConfig.lua
   crewRunsIn) and survives a DCS restart. ASSUMED: the DbOption combo binding works as for the clock drop-down.
2. SP, Sandbox, each of Mosquito / UH-1H / Mi-8 / OH-6A: the log line once; the crew window status line and the message
   box list what's off; wheel menu, voices, nav calls, radio tuning, strip map, threat calls work.
3. Same mission in Auto: the crew in the mission environment as before (DCS messages, F10 marks, DF beacons work).
4. Mosquito in Sandbox: bomb panel opens from the hook (no flag 7701). ASSUMED as on an MP client.
5. Threat calls / moving ships in SP Sandbox need Export.LoGetWorldObjects. ASSUMED allowed in single player.
6. Gazelle with Mission scripting: still Sandbox (log line says the setting doesn't apply).
7. Change the setting during a mission: log says it applies from the next mission; nothing changes until then.
8. Host with Sandbox: crew runs on the host's PC in the sandbox; MP clients unaffected.
Toni's decisions (15 Dec, after release 1):
1. Sandbox applies when hosting MP too - kept.
2. Lost items stay in the menu, each with a "not available" answer; every one must answer. DONE in code: Signal
   Flares, Status > Damage (removed 16 Dec), Divert Beacon, DF Mark, DCT Marker > "No F10 marks", LZ Brief (no LZ waypoint), the divert
   (no Nearest mark), Mosquito impact reports (after "Bombs away!") and AUTO TARGET mark. Sandbox: "... not available
   in Sandbox mode"; MP client: "... not available on a multiplayer client" (Flares / Damage new; DF texts as v1.24).
   CREW_TEXT.DF.notHere(what) in the 4 crew scripts (+ mission/ copies); the core adds sandbox = true to the DF global.
   The Gazelle (no such items, built by tools/port_sa342_from_oh6.py) is unchanged.
3. The note stays once per mission, built from what the mission allows ("some servers might have aircraft export but
   not object export"): object export off -> missile / threat calls and moving ships added; aircraft export off ->
   said first (the crew can't start; the full note follows once export comes on). RL.sandboxNote(P).build(av),
   CL.ready, W.objectsOn.
Release 1 stays on hold for building (Toni is testing v1.33).
More DCS checks:
9. Sandbox (protected mission, no bridge since release 2): pick Signal Flares, Divert Beacon, DF Mark, DCT Marker > No F10 marks, LZ Brief - each
   answers "... not available in Sandbox mode". Mosquito: the line after "Bombs away!".
10. Host a mission with object export off in the server settings (if DCS applies it to the host - ASSUMED it may not):
    the note lists the threat calls / moving ships.
Still open:
- Mission scripting in a protected mission: release 1 still falls back to client mode (otherwise no crew). OK? -> Toni 16 Dec: yes, keep the fallback.
- Is Export-based fidelity (fuel, ammo, in air, no damage) acceptable in SP? Decide after a side-by-side flight.
4. Vectors (Toni, 13 Dec; join/downwind approved; DONE in code + offline tests, not built, not tested in DCS): final
   approach fix at 3 NM and 1,000 ft above the airfield (was FAP_NM 5, GATE_FT 1500); join point 8 -> 6 NM, downwind
   offset 4.5 -> 3.5 NM. Same values in Common\ATC\ATCVectors.lua and the 4 crew scripts' own copies (+ mission/
   copies); all aircraft. Texts: "Vectors for a three mile final", "Three miles final, ... Vectors complete.",
   "Descend / Climb to 1,000 feet."; strip map tooltip / runway prompt "three-mile final". Clips re-made (Ada, same
   Azure voice and ww2_fx2 chain, same lead/tail): atc_vectors, atc_vectors_pad, atc_final, atc_final_pad,
   atc_descend, atc_climb + vol80/60/40/20, every copy (Common, UH-1H, Mi-8MT, OH-6A, Mosquito Sounds; 92 files).
   Descent logic unchanged (300 ft/NM to the gate, +2 NM plan margin, descend call at +3 NM; 1,000 ft at 3 NM is ~3.1 deg);
   base-to-intercept leg now 2 NM (was 3), turn leads stay below it. Offline gates: 2.97-2.99 NM, on the centreline, 1,000 ft.
5. Remove the F10 radio menu in all four aircraft (Toni, 13 Dec: never used, the wheel is better; Mosquito first,
   then the UH-1H, Mi-8 and OH-6A copilots). Keep the menu tree that feeds the wheel. DONE in code (7b993f4).
6. One key instead of Window + Menu (Toni, 13 Dec): the Window key shows the window and enters the wheel menu in one
   press; again hides it. The separate Menu key is removed from the Special page; saved Menu keys are migrated. DONE in code (fa11dc9).
7. Strip map: move the clock show/hide button from the map Options page to the bottom row of the map page, beside
   Divert, labelled "Show/Hide Stopwatch" (Toni, 13 Dec), and the clock in its own draggable window (Toni: yes).
   DONE in code (v128_clock b2bf6bf): ClockWindow.dlg "Stopwatch" 424x186 with Hide button, position saved/clamped;
   strip map 424x758; row 2 Divert / Show/Hide Stopwatch / Request vectors, info label on row 3.
8. Dev tool: tools/port_oh6_from_huey.py writes DCSCREW_WPT["UH-1H"] into the OH-6 copies (hand-fixed to "OH-6A", l.3795) - fix the port script (no mod change).
9. While vectors are active: no automatic "Steer xxx, range xx miles ..." cues either (Toni, 13 Dec), all aircraft; requested calls stay. DONE in code +
   offline tests, not built, not tested in DCS: CREW_TEXT.cuesQuiet() in the 4 crew scripts (+ mission/ copies) skips the
   automatic bearing call and the turn cues while the crew's VEC.on or DCSCREW_VEC.on (set by the core from
   ATCVectors.active(), on change + every 10 s, net.dostring_in / client-world dostring) is true; log rate-limited 60 s.
   Say BRG/RNG and the ATC headings unchanged. ASSUMED: DCSCREW_VEC reaches the crew env in DCS (same path as DCSCREW_ATC).
10. Duplicate LZ brief (Toni's MP client log, v1.27, Mi-8, Syria: "LZ MARK 1 brief" twice after crosshair Capture + Use).
   DONE in code + offline tests, not built, not tested in DCS: DCSCREW_WPT in the UH-1H / Mi-8MT / OH-6A copilots
   (+ mission/ copies) gave the brief after MarkerHandler:onEvent (client) or the markToGroup event (host) had already
   given it; it now briefs only if no brief came during the call (CREW_TEXT.LZ.nBriefs). Mosquito has no LZ brief.
   Tests: common/waypoint_box_test.py, one brief on host (event at once / later) and client (also with another marker active).
12. Crew read-back when the CREW tunes a radio (Toni approved 14 Dec; v1.29). DONE in code + offline tests, not built, not
   tested in DCS: Common\Radio\TunedVoice.lua, called at the radio modules' single "tuned" point (HueyRadios, Mi8Radios,
   OH6Radios succeed(); R1155 / T1154 finish(true)), so crew menu, window box, divert lists and MP client NDB tuning all
   speak once, after the set confirms; failed jobs, knob stepping and the pilot's own knob turns stay silent; none when
   stood down (C.down = CL.down) or crew off (no instance). "Radio tuned to 1 2 4 decimal 5 0" (MHz, 2 decimals, more
   only when not zero; channels read back as their frequency), "ADF tuned to 3 9 5 kilohertz", "R1155 tuned to ..."
   (kc/s below 1.6 Mc/s), T1154 "Radio tuned to ...". Clips: radio_tuned_to, adf_tuned_to, decimal, kilohertz (algenib,
   Common\Sounds), r1155_tuned_to (algenib, Mosquito\Sounds), the same four in Dmitry (Mi-8MT\Sounds), + vol copies.
   No SCR-522 crew tuning exists, so no channel-letter clips. Tests: common/tuned_voice_test.py, the four radio tests.
13. Stopwatch window: arrow at the face's lower right to show / hide the text panel; text boxes at 30 % background
   (Toni approved 14 Dec; v1.29). DONE in code + offline tests, not built, not tested in DCS: ClockArrow ("<" / ">",
   22 px at 138,138, zindex 3, clear of the knob) in ClockWindow.dlg; collapsed the window is 164 x 186 (just the face),
   left edge kept, re-clamped, saved (stripMapClockPanel, default true; place saved too) and logged. Hide goes with the
   panel (arrow, Show/Hide Stopwatch or the Special page still hide the window). ClockTitle / Read / State / Hint bkg
   0x0000004d (was 0x000000a0). Tests: stripmap_clock_test 7c, stripmap_window_layout_test; mocks v129_clock(_collapsed).
14. Strip map Prev/Next Leg: no confirm window (Toni, 14 Dec: "remove the requirement to confirm, and automatically make
   the endpoint of the strip map the navigation target"). DONE in code + offline tests (v1.30), not built, not tested in
   DCS: once ctx.selectRouteWaypoint(idx) is sent, M.legTarget sets auto.last = WP<n>:<n> at the route waypoint's place and
   drops any pending map; the crew's answer at any delay draws no diversion map. Quick clicks: auto.legQ (ids sent, in
   order) - each answer takes itself and those before it off, the last click wins; another new target ends the queue.
   Not sent: nothing changes. LEG_EXPECT_S / auto.expect / legExpected removed. Same on host and MP client (only the
   wheel command transport differs). Tests: common/stripmap_auto_test.py 8b / 8b2 / 8b3.
15. cmd.exe tab still open with Windows Terminal (Toni, v1.29 log line 751 + screenshot; follows 11). DONE in code +
   offline tests (v1.30), not tested in DCS: "StripMap helper.pyw" v0.33 on Windows calls FreeConsole (guarded), then,
   without --detached, starts itself again (same Python, --detached, DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP,
   close_fds, NUL handles) and quits before any heartbeat or taskkill; relaunch failed: carries on in-process.
   stripmap.py does the same when started windowless (stdout None); 2> error file unchanged. HelperStart
   H.HELPER_VERSION 0.33 (v0.32 replaced). ASSUMED: inherited ConPTY handle was the cause; CREATE_NO_WINDOW left out
   (ignored with DETACHED_PROCESS). Tests: stripmap_helper_test 7-9, stripmap_clock_test 10.
Toni (14 Dec, v1.27 MP client, Mi-8 Syria): crosshair waypoint selection on the F10 map is "fantastic"; Use -> diversion map built automatically (log).

## Middle Way 16 Dec: no damage report / F10 menu, release 2 mission bridge (branch middle_way; NOT TESTED IN DCS)
Toni's decisions of 16 Dec. Tests: test/common/mission_bridge_test.py (new), crew_env_test.py, crew_slot_test.py,
the four harnesses (DCSCREW_MENU_TREE_<crew>()), status tests.
A. Removed for all aircraft, every mode: Status > Damage (showPlayerDamage in the 4 crew scripts + mission/ copies, the
   Gazelle's dead copy, the "damage" note entry, the client-world "no damage report" note) and every F10 radio-menu
   call (navMenu keeps only the crew-window tree; the DCSCREW_MENU_TAP test hook is gone; the client world's
   missionCommands stand-in is silent). "We're hit" (CREW_TEXT.DMG.weHit) stays.
B. Release 2: single-player mission bridge. Sandbox mode (Special page) in SP / as host only; no bridge in a protected
   mission (the 'mission' probe fails), on an MP client or for the Gazelle (those keep the release-1 answers).
   - Hook side Common\Client\MissionBridge.lua (CL.bridge, started in CL.ready before the crew script's loader is built,
     stopped at mission load / stop / unforce); mission side Common\Client\MissionBridgeAgent.lua (DCSCREW_BRIDGE, sent
     with net.dostring_in('server')). Commands: markToAll / markToGroup / markToCoalition / removeMark / signalFlare /
     radioTransmission / stopRadioTransmission only. Events: 25-27 (marks), queued (200 max), polled every 0.2 s,
     handed to the crew's handlers by W.deliver (own unit by name, others as name-only stand-ins).
   - The core gives the DF global bridge = true (no client / sandbox flag, truck = false); CREW_TEXT.DF.notHere(what,
     needsEvents) answers nil with the bridge except for items that need events it doesn't forward (Mosquito bomb
     impact reports). Profile sandboxLosses entries with bridge = true (F10 marks, DF beacons, flares) leave the note.
   - Hit / shot (Toni, 16 Dec 6:00: yes): B.FORWARD = {1, 2, 23, 25, 26, 27} (23 = shooting start, which "Taking fire"
     uses too). Units cross as { name, coalition, p }; a weapon as { k, type, category, target }, and the sandbox asks
     DCSCREW_BRIDGE.weapon(k) (exists / point / velocity, once per model time step) - the Mosquito follows its bomb to
     the impact report. The agent keeps 64 weapons, 200 s at most. With the bridge up the client world's missile
     stand-in shot event is off (no double call). Profiles: hit call / gunfire calls / bomb reports tagged
     bridge = true (still listed in a protected mission, where there is no bridge); Mosquito notHere(.., false).
   - No outText (Toni, 16 Dec): crew texts stay in the DCSCrew message box; the "DCS messages" note entry is removed
     from the 4 profiles (not a loss), with or without the bridge.
   DCS checks (Toni):
   1. SP, Sandbox, each of Mosquito / UH-1H / Mi-8 / OH-6A: DCSCrew.log "mission bridge: up (DCSCrew bridge 1 ...)";
      the note no longer lists F10 marks / DF beacons / flares.
   2. Put TGT / IP / LZ / HOME marks on the F10 map: "<crew>: TGT marker set", DCT Marker lists them; LZ Brief on an LZ mark.
   3. A DF350 mark: "DF beacon set on 350 kHz (no vehicle)", the ADF / R1155 hears it; delete the mark: it stops.
   4. Divert > Airfields: the Nearest mark shows on the F10 map; Divert Beacon transmits; Signal Flares fire (green).
   5. Mosquito Bomb Run on a target waypoint: the AUTO TARGET mark shows; after "Bombs away!" the impact-reports line.
   6. Protected mission with Sandbox: log "mission bridge: not started"; items answer "not available in Sandbox mode".
   7. Host with Sandbox: the same as SP; MP clients unaffected.
   8. Status menu: no Damage item; no F10 "Other" crew menu anywhere.
   9. SP Sandbox, get hit (e.g. by AAA): "We're hit" once; enemy guns firing within 5 km: "Taking fire - N o'clock".
      An enemy missile: one call, not two (log: no "missile ... closing on us - shot event" line with the bridge).
   10. Mosquito, SP Sandbox: Bomb Run on a TGT mark, drop: no "not available" line after "Bombs away!", then
       "Bombardier: Bomb 1 (...) impact ... from target"; compare the distance with the Auto (mission) mode figure.
   11. The note in SP Sandbox with the bridge: "Sandbox mode - off here: captures" only; no "DCS messages" anywhere.
   12. DCSCrew.log "mission bridge: up (...) ... events 1, 2, 23, 25, 26, 27"; no "bridge event ... handler error".
   ASSUMED (not tested in DCS): net.dostring_in('server', code) runs in the mission scripting env and keeps globals
   between calls (MissionBridgeAgent.lua header); the 'mission' probe "return 'ok'" answers in an unprotected mission
   (MissionBridge.lua B.start); world.addEventHandler / removeEventHandler work there; marks the crew draws through
   the bridge fire mark events as in a mission script; a 0.2 s poll is cheap enough per hook frame; a weapon object
   kept by the agent answers isExist / getPoint / getVelocity until it is gone (MissionBridgeAgent.lua header); one
   dostring_in per frame while a bomb falls is cheap enough (MissionBridge.lua B.weapon); the Mosquito's bomb type
   names contain "Bomb" (the sandbox has no Weapon.Category table, so isBombWeapon falls back to the name).

## Gazelle project (Toni, 15 Dec; built 15 Dec on branch gazelle, NOT TESTED IN DCS, no version bump)
Polychop SA342 Gazelle copilot, one profile (Aircraft\SA342, key "SA342", order 5, flags 11701-12531) for SA342M /
SA342L / SA342Mistral / SA342Minigun. Ported from the OH-6A (tools/port_sa342_from_oh6.py), same voice and clips.
Hover hold (Aircraft\SA342\Hover\HoverHold.lua) to Toni's 15 Dec spec. Tests: test/gazelle (crew in client mode).
Sandbox-first (Toni, 15 Dec): profile.sandboxFirst = true -> the core forces client/sandbox mode in SP and as host too
(CL.force(why, sandbox) / CL.unforce in Common\Client\Client.lua, RL.sandboxMode in the core), one log line
"Gazelle: sandbox-first - crew runs in client/sandbox mode (<single player | host | multiplayer client>), mission
environment not used"; the next mission in a non-sandbox-first aircraft goes back to the mission state. No mission/ copy.
Middle Way: nothing to redo - the Gazelle is already where Middle Way release 1 "Sandbox" puts every crew; release 2/3
(the mission bridge) would bring back the items below for it as for the others.
Not in Gazelle (sandbox-first): F10 marks read (DCT Marker from F10 marks; crosshair Capture / waypoint box markers
stay), DF beacons (Divert > Divert Beacon, Radio > ADF to DF Mark), Divert > Signal Flares, Status > Damage,
"We're hit", DCS trigger text (texts go to the crew window), F10 radio menu (gone for all in v1.28 anyway), any crew
state in the mission environment.
ASSUMED (not tested in DCS):
- Device ids AM_RADIO 5, AUTOPILOT 7, ADF 20, FM_RADIO 27, UHF_RADIO 30, SYNC_CONTROLS 35 (devices.lua order);
  clickables via SYNC_CONTROLS performClickableAction(3000 + Button_n).
- Gauge args (mainpanel_init.lua): torque 16, T4 15, NG 135, rotor 52, radar alt 94; slip ball arg 20 sign +1.
- Limits: torque 95 % (lamp), T4 550 C (750 C transient), NG 44,300 rpm, rotor high 430, low 360 / 330, re-arm values;
  vortex ring figures from the UH-1H / OH-6A.
- Radios: set_frequency first; VHF AM drums args 133/134/136/138/139, dials Button_144 / 142 (the 25 kHz dial wraps
  round its 40 steps - the copilot goes the short way); UHF keypad; FM only its 8 presets (channel selector arg 273,
  step 0.143); ADF knobs Button_105-107 (only below 1000 kHz by the drums); intercom buttons toggle on a click.
- Hover hold: Export.LoSetCommand(2013 / 2014 / 2015 / 2087) from the hooks reaches the Gazelle's EFM like the joystick;
  cockpit args StickPitch 74 / StickRoll 71 / Rudder 266 (-1..1) / Collective 104 (0..1) follow those commands (probed at
  every engage); signs + = nose up / roll right / right pedal / collective up (watchdog flips once); the pilot's
  joystick only sends on movement so the copilot's per-frame commands win (stick ignored); trimmer / magnetic brake
  offset soaked up by the probe; SAS left as set; CVS auto-hover / autopilot never used. Gates GS < 6 kt, |VS| < 200 fpm (v1.31; v1.30 3 / 100),
  3-150 ft, bank / pitch < 10 deg, NR >= 350; exits as in Aircraft\SA342\README.txt. Gains tuned on a stand-in only.
- MP client: runs as in SP (needs own-ship export; else stands down and the hover hold declines).
- "T4 high" / "NG high" text only (no clips); hover torque uses the Common number clips + w_percent.
v1.34 candidates (Toni's request 15 Dec: voice calls for the hover step commands; local commits, NOT YET TESTED IN DCS):
- Step calls: cp_moving_up / cp_moving_down (crewHoverStepFt), cp_turning_left / cp_turning_right (crewHoverStepDeg),
  clips from voice_dev (99edbfa, with vol80/60/40/20 copies). Each click applies to the target at once; the call (and
  the text, also once, with the final target) goes after crewHoverCallQuietS 1.2 s with no click of that axis. A click
  either way restarts the timer; the call follows the net applied change; net zero = no call; height and heading
  separate. Limit texts stay immediate; a click fully stopped by the limit gets no call. Dropped at any handback (log
  "step calls dropped"), cleared at engage. Log "step calls: height N up, M down = +X m applied, target ... - call ...".
- Level Flt menu checked (not changed): the only Level Flt item is the top-level "Control - Level Flt" (wheel "Control
  Lvl Flt"); it has no step items. The Hover submenu's Move Up / Down, Turn Left / Right are refused during Level Flt
  ("... are for the hover hold - I'm holding level flight").
- Tests: hover_hold_test.py "v1.34 step calls" (5 clicks -> one call 1.2 s after the last, timer restart and net
  direction, net zero, separate axes, handback, re-engage, limits, Level Flt, clips present); sandbox_first_test.py
  wheel clicks now expect the call after the quiet period.
Toni to check in DCS (v1.34):
o. Hover, 5 quick Turn Right clicks: the turn starts at the first click, one "Turning right" (and one text, heading +50)
   about 1.2 s after the last click; log "step calls: heading 5 right, 0 left = +50 deg".
p. Move Up then Move Down quickly: no call. Move Up x3: one "Moving up" to +30 ft. If 1.2 s feels too long / short,
   say so (crewHoverCallQuietS).
q. Hand back (Hover Control) right after a few clicks: no step call after "You have control".
r. The four clips: loudness next to "I have control", wording clear over the rotor.

v1.34 candidates, part 2 (Toni's v1.33 log ~l.2320-2410, request 15 Dec + addition approved; NOT YET TESTED IN DCS):
Log facts (engage 2, 01:01:39): pedal trim 0.519, arg 266 = command (k 1, c 0). Turn Right at +6.3 / +6.7 s; the yaw
offset ramped to +0.300 (sent 0.819) by 8.5 s with r 0.0 deg/s and the heading frozen at 180.3 while the target went to
200; at ~11.2 s v1.33 flipped the sign (sent 0.219), handback ~1.4 s later. Engage 1: offset +0.300, r 0 for > 20 s,
once r 3.5 opposite the push (his feet). Raw lines 4 Hz for 20 s, then 5 s. Reading: not answering, not reversed.
Design:
- Not answering: arg off the command sent (k*u + c) by crewHoverOverrideTol 0.05 for crewHoverOverrideS 0.5 s (any
  axis), or pedals only, in the hover: |yaw cmd - trim| >= crewHoverPedalBlockOff 0.15 for crewHoverPedalDetectS 2 s,
  |r| < crewHoverPedalBlockRate 0.3, heading off >= crewHoverPedalBlockErrDeg 3 and not closing. Never a sign flip.
- Call "Copilot: Boss, I have control. Hands off the controls please." (cp_hands_off.ogg, voice_dev cb520d1) once per
  event, again only after crewHoverHandsOffRepeatS 8 s. Replaces the per-axis lines; the log names the axis
  ("pedals not answering (...)", "cyclic (roll) not answering: arg 71 ...", "hands off: ... - the call / not said again").
- He keeps control; the input itself never hands back. Pedals: yaw to trim, I 0, heading target = current heading;
  retry every crewHoverPedalRetryS 2 s or when arg 266 is back on the command; answering again (turning the way we
  push, or the heading closing by 1 deg) = heading hold again, nothing said. Cyclic / collective: that axis keeps its
  last command (frozen, no wind-up - without it the integrator walked onto his held stick and looked "answering"),
  the others fly on; the saturation exit and the reversed watchdog skip an overridden axis.
- crewHoverOverrideBlockS 10 s (replaces crewHoverPedalBlockS) from the first trip of the episode: "You have control"
  + "the pedals / the cyclic / the collective are / is still overridden", brake back on as usual.
- Yaw "reversed" check only for |r| >= 0.3 opposite the push while the pedals answer (arg 266 on the command).
- Arg 266 / 104 in the per-frame trace ("yaw sent X arg 266 Y, coll sent X arg 104 Y") and the hover raw line.
- Tests: hover_hold_test.py "v1.34 hands off" (236 checks in the file): Toni's engage-2 yaw replay at 60 fps (feet on
  at 6 s, Turn Right x2) - v1.33 code flips (reproduced), v1.34 calls once, no flip, yaw to trim, handback at 10 s;
  feet off -> silent resume; cyclic / collective hand-on and release; repeat delay; false-trigger guards: the probe's
  own steps, a 90 deg turn, normal arg lag (0.15 / frame), saturation, the Toni cruise engages. sandbox_first_test.py
  sounds list includes the clip.
Limits (offline): the reversed check would still flip for a heading turning opposite a saturated push with the arg
on the command; whether arg 266 / 74 / 71 / 104 show HIS input while LoSetCommand is sent is unknown (the arg check
depends on it; the pedal behaviour check does not); the cyclic "answering again" comes from the arg returning to the
frozen command - with a springless stick left where he let go, DCS may keep his position until the next command
frame wins (unknown).
crewLevelProbeGuess and a springless stick: "centered" assumes the joystick at 0 with the trim in c. In the Gazelle's
"joystick without springs" cyclic mode the cyclic follows the joystick 1:1 (c ~ 0), so "centered" would send the
cyclic to centre from the cruise position (~0.36 on arg 74 - a big nose-up step), while "last" (c_last per mode, else
nominal c 0) would be right. In the default / instant trim modes with a springless stick, "centered" is off by the
joystick's position and "last" is off by the trim change since the last Level Flt (first time: the whole cruise trim,
the v1.33 failure). Both are bounded by the 0.05 restore afterwards. Default NOT changed - ask Toni which cyclic trim
mode he set; if "joystick without springs", switch the default to "last".
Toni to check in DCS (v1.34, part 2):
s. Hover, feet on the pedals and hold them: one "Boss, I have control. Hands off..." (no "reversed", no sign flip),
   position and height held; keep them 10 s: "You have control - the pedals are still overridden", brake on.
t. Feet on for ~4 s then off: he resumes the heading silently (log "trying the heading hold again" / "answering again").
u. Hand on the cyclic, then the collective, in the hover and in Level Flt: the same call once (not again within 8 s),
   the other axes held; let go -> "cyclic answering again", nothing said.
v. Send the raw lines with arg 266 / 104 around a feet-on event: do the args show YOUR pedals / lever while he sends?
w. Normal hover with Turn Left / Right and Move Up / Down, no hands: no hands-off call at all (false triggers).
x. Which cyclic trim mode is set in Special > SA342 with the springless stick (for crewLevelProbeGuess).
Low-limit voice (Toni, 15 Dec): the "<limit> is as low as I go - you land it" text now has a clip, played at once
with the text on every press (outside the step-call debounce): limit shown "5 ft" -> cp_low_limit_5ft.ogg, any other
(metric "2 m", a changed crewHoverMinTargetFt) -> cp_low_limit.ogg (voice_dev 8ed355e). Tests: hover_hold_test.py.
y. Move Down to the 5 ft limit and press once more: "Five feet is as low as I go. You land it." at once, every press;
   no "Moving down" for a press the limit stopped completely.

v1.34 candidates, part 3 (Toni's 16 Dec log c7298d3b, v1.33 Mods files, hook still v1.29; Special "no trim", springless
stick; NOT YET TESTED IN DCS):
Log facts: offsets c = 0 in hover and cruise (cruise l.4049 arg 74 = -cmd + 0.000). The hover was excellent: climb, 10 deg
turns, the 5 ft low limit. Level Flt engages 2 (01:30:16) and 3 (01:42:13) held altitude to within 1 m, wings level.
- Engage 1 (01:30:02, 825 fpm, l.3991-4042): the "centred" first command sent pitch 0.000 (his 0.301) and roll 0.000
  (his -0.054). Roll c was found at once; then -0.054 was sent and arg 71 still read 0.000 at 3 frames, so v1.33 said
  "not arg = 1.00 * command + c" and declined with "the cyclic (roll) doesn't answer". The pitch's -0.301 showed only on
  the 4th frame (l.4020 -> 4030).
- Engage 2 (426 fpm, 98 -> 113 kt): off p sat at the 0.150 limit for ~20 s, overshoot ~10.7 m, back on the altitude
  after ~34 s. (root's note said engage 1; engage 1 declined, so this is engage 2.)
- Engage 4 (01:47:37, 619 fpm, 83 kt, l.5131-5242): overshoot 12.3 m (1181.3 -> 1193.6). off p at -0.150 from 16 s;
  at 21.7 s "pitch at the authority limit (-0.15) for 2.9 s, attitude error 0.8 -> 1.3 deg - handing back", while the
  altitude error was closing (1193.6 -> 1190.4 m).
- Hover at the 5 ft target (01:23-01:26, item 4, report only): h 2.4 m against 1.5 m for 3 min, off c -0.200 =
  crewHoverCollAuthority (0.2). P -0.075 + I -0.147 = -0.222 asked for, clamped at -0.2; torque 67 %. This is the
  collective's lower authority limit, not the I term: in ground effect at 1.5 m the hover needs more lever-down than
  0.2 from the collective at engage (~6.9 m). It holds steady; 1.5 m needs crewHoverCollAuthority ~0.25-0.3 (not
  changed - Toni's call; the low limit stays 5 ft).
Fixes:
1. crewLevelProbeGuess default "last" (c_last per mode, else nominal c 0). "centered" stays for a sprung stick with
   the FMAG trim (his v1.32 setup; those replays now set it explicitly).
2. Probe arg lag: a command that should move the arg (and the first command in find) is never judged before LAG_N 6
   frames AND LAG_S 0.15 s; the restore waits the same before a correction. Probes take ~50 ms longer (hover ~250 ms).
3. (a) crewLevelPitchAuthority 0.25 (was 0.15). Reasoning: with the collective frozen at climb power the extra power
   goes into speed, and each knot needs more forward cyclic. His level cruise sat at arg 74 0.30-0.40 at 98-113 kt;
   climbs were engaged at 0.15-0.30. From a climb base, 0.25 covers that range with margin. It stays well inside the
   arg range, and the attitude is still bounded by crewLevelPitchRangeDeg (8 deg from engage) and the 20 deg exit.
   (b) The pitch saturation exit also needs the altitude error growing (> 1 m above its smallest since the limit was
   reached); otherwise it is logged once as "... but the altitude error is closing - keeping it". Roll is unchanged.
   (c) Altitude capture (Toni approved 15 Dec, default on): engaged at |VS| > crewLevelCaptureFpm 200, the hold
   altitude follows the aircraft (no altitude term, VS loop only) until the VS passes zero or falls below
   crewLevelCaptureDoneFpm 50 (at the latest after crewLevelCaptureMaxS 30 s); then he holds that altitude. Engage
   text "... - levelling off, wings level, ..."; then "Copilot: levelling off, holding X ft" (text only, no clip).
   Logs "altitude capture - engaged climbing at N fpm" and "levelled off after T s at X m (+D m from the engage
   altitude)". Status "Level Flt, levelling off". crewLevelCaptureFpm 0 = off.
Tests (hover_hold_test.py "v1.34 Toni's 16 Dec log"):
- Engage 1: the "last" first command lands on his stick; "centered" reproduces the 0.30 jump.
- The arg-lag replay: v1.33 declines "doesn't answer", v1.34 engages, also with a 6-frame lag. A really dead roll axis
  still declines. A hover with a 4-frame lag on every frame now probes fine.
- Engage 4 replayed open loop from his 1 Hz state (plus 3 ASSUMED rows after his last raw line): v1.33 hands back
  "attitude error 0.8 -> 1.3 deg", exactly as in his log; v1.34 keeps it. A still-climbing variant hands back.
- Capture on the stand-in at 620 fpm climbing / sinking: overshoot < 0.5 m (capture off: comes back from ~3.4 m);
  under 200 fpm no capture; the time limit.
Limits: the stand-in levels off far more easily than his Gazelle (it needs ~0.04 of pitch offset), so the 0.25 and the
capture are tuned on his log numbers, not flown. The hold altitude in a capture is wherever the VS reaches zero. At
the capture the integrator starts at 0.
Toni to check in DCS (v1.34, part 3):
z1. Level Flt in a climb of ~600-800 fpm: "levelling off", a smooth level-off, then "levelling off, holding X ft";
    the overshoot from the engage altitude should be what the level-off takes, then held within ~1 m. Same in a descent.
z2. Level Flt at < 200 fpm: as before ("holding X ft" at once).
z3. Engage several times with the springless stick anywhere: no step in the log trace (first command = his stick),
    no "doesn't answer".
z4. If the nose goes further down than you like while it levels off from a fast climb, say so (crewLevelPitchAuthority
    0.25 / crewLevelPitchRangeDeg 8).

v1.34 candidates, part 4 (SA342 copilot radios, Toni's v1.33 log, Syria divert to Marka 01:40-01:44; branch gazelle_radios,
SA342Radios.lua v1.01; NOT YET TESTED IN DCS):
- Log facts: 01:40:30 set_frequency(118100000) -> "avBaseRadio::ext_set_frequency not implemented, used direct set": the AM
  radio takes the frequency but the drums stay on 124.000. v1.00 read the VHF from the drums only, so it went on to the dials
  (01:40:32.9-01:40:40.7, ~26 frames for ~10 clicks) and said "tuned 118.100 by dials"; the vectors status never became 1
  afterwards and Toni saw 118.075 (one 25 kHz step off). Offline replay: with the drums 0.35-1.0 s behind the clicks, v1.00
  stops on a lagging read and ends 1-2 steps past 118.100 while saying "tuned to 118.100".
- VHF fix: readback from get_frequency (the radio itself, kHz-rounded), drums only as a fallback / cross-check; set_frequency
  skipped for the VHF (radioVhfSetFrequency = true brings it back); dials click once, wait for the reading to move
  (up to 1.2 s) and be still 0.3 s, snap to the 25 kHz grid, then the next click; a match is re-read after the settle (back
  to the dials up to twice); 3 s post-check, one automatic retune if it moved off ("the VHF AM moved off ... - tuning again").
  If the radio and the drums disagree: "WARNING the radio is on X but the drums show Y". Log: "dials from X to Y - before:
  <diag>", one line per click ("reads X, N step(s) to go"), "tuned ... - after: <diag>", "3 s after tuning X: still on it /
  MOVED OFF". diag = get_frequency raw Hz, drum args 133/134/136/138/139 + decoded, selector 128, 25/50 kHz switch 130,
  dial args 129/131. tunedTo logs why a radio is / isn't on the airfield frequency when that changes.
- Transmit fix: the ICS selector is a radio-button group. Press only the wanted button (cmd 3241 VHF / 3242 FM / 3243 UHF
  on SYNC_CONTROLS 35, = 1 then = 0 as default_button_axis sends), only if its arg (452 / 453 / 454) isn't already in;
  never touch the others. Verify by the wanted arg > 0.5 (others logged); one retry with the keybind command
  (3244 / 3245 / 3246), then "the intercom X button didn't go in". v1.00 sent only "= 1" and clicked the others.
- Tests: test/gazelle/sa342_radios_test.py (74 checks): drum lag, wrap / clamp, reversed dial, radio vs drums, Toni's replay
  v1.00 vs v1.01, radio-group ICS (press-edge and release-edge), dead buttons.
Toni to check in DCS (v1.34, part 4):
z. Divert to an airfield (VHF from another frequency, e.g. 124.000 -> Marka 118.100): the VHF AM display shows exactly
   118.100; send the log lines "dials from", the per-click lines, "tuned ... after" and "3 s after tuning ... still on it".
   Any "WARNING the radio is on" or "closing the loop on the drums" line: send it.
aa. UHF to 253.100: does the UHF display show 253.100 after the set_frequency (it bypasses the panel)? Log line "UHF: set_frequency shows - ...".
ab. With VHF selected, ask to transmit on UHF: only the UHF button goes in, VHF pops out; log shows "3243 = 1 / 0" and the
   args after. Then back to VHF the same way (3241). Does the transmit selector in the cockpit match?
ac. After both: the vectors status line says the radios are on the airfield frequency (tunedTo "on it").


v1.33 candidates (Toni's v1.32 test, SP, dcs.log l.1093-1403; local commits, NOT YET TESTED IN DCS):
Log facts: hover fine (c pitch -0.083, roll -0.098, probe 150 ms). Level Flt l.1280 / 1317 / 1355 / 1389 at 102-109 kt,
FMAG ON at 1-3, already OFF at 4: pilot arg 74 0.383 / 0.375 / 0.347 / 0.318; first command from the hover c_last
(-0.466 / -0.458 / -0.430 / -0.402); first moved read = arg + 0.150 every time (16-50 ms) -> c +0.067; the verify read
0.683 / 0.675 / 0.639 / 0.585 -> "runs the wrong way"; the secant restore (slope +1 through the transient point) drove
the pitch command to -1.000 (arg 1.00); Toni: the nose dropped at once, VS -1164 fpm at 132 kt.
Diagnosis: (c) the probe read a MOVING arg. The cockpit stick arg moves at most ~0.15 per frame; the steady verify reads
fit arg = -command + c with c +0.367 / +0.367 / +0.359 / +0.334 and his joystick at -0.016 / -0.008 / +0.012 / +0.016
(the brake trims the stick; the joystick stays near centre). (a) rejected: engage 4 (FMAG already off, nothing switched)
failed identically. (b) rejected: every steady read and the -1.000 end state fit k = -1 with that c (arg clamped at 1).
The roll "drift" -0.098 -> -0.126 / -0.144 / -0.146 / -0.137 is the cruise roll trim, not a drift (moves < 0.15, read
whole). Stand-in with argSlew 0.15 replays v1.32 to the log values (0.533 / 0.683, 0.468 / 0.585, -1.000).
- SAFETY (fix 1): restore / Control during the probe send ONE estimate per axis (P.ranchor): okU > fixed slope through the
  last SETTLED point (only if all settled points agree with k: sign, 0.5-2x) > the first command (no settled point or
  inconsistent). Corrections only with the fixed slope, only if consistent, at most 2, clamped to anchor +-
  crewHoverRestoreMaxDev 0.05; no secant. Not back -> stays on the anchor, stops; text "... I put the cyclic back where
  I think you had it - move your cyclic to take it back." Logged: "restore pitch: command X = <how> (first command Y)"
  and "decline: ... (estimate, first command, bound)". Same in the hover.
- Probe: fast "first moved read" only for a move < FAST_MAX 0.12 (the hover's case; timing unchanged), else 2 steady
  reads. Verify: the settled points must agree with k (sign / 0.5-2x) before any correction, else declines ("wrong way"
  / "doesn't answer" / "moves too much"). C_MAX 0.35 -> 0.6. cLast per mode (hover / level).
- Level Flt only: crewLevelProbeGuess "centered" (pitch / roll u = 0, so c = the arg; "last" = level c_last / nominal);
  after FMAG switched off wait for arg 74 / 71 steady crewLevelBrakeSteadyS 0.3 within 0.004, max crewLevelBrakeMaxS 1.5
  (else declines, nothing sent, FMAG back on). Hover: no wait.
- Trace (crewHoverTraceS 1.0): "trace +t s (phase): pitch sent u arg 74 a, roll sent u arg 71 a, FMAG arg 65 f" every
  frame for 1 s from every engage, +0.5 s after a decline starts.
- Recommendation (fix 3): the steady-wait after FMAG off is in (Level Flt only) as a guard and a diagnostic, not as the
  fix - engage 4 shows the brake switch didn't cause it. Keeping the brake ON in Level Flt was rejected: it changes
  Toni's approved calls and the data show the brake state doesn't change the arg mapping at probe time.
- Tests: hover_hold_test.py section 14 - the 4 engages replayed (argSlew 0.15, Toni's c / joystick), default and with
  v1.32's first command, a forced decline in each (every restore command within 0.05 of the first estimate, none past
  -0.5), an arg turning against us (stays on the first command, "move your cyclic"), the hover bound, Control during
  the probe, the brake wait, the trace. On v1.32 code the replay fails as in DCS (-1.000).
Toni to check in DCS (v1.33):
k. Level Flt at 100 kt with FMAG ON: "brake: Level Flt - arg 74 / 71 steady for 0.3x s", "probe pitch: offset c +0.3x
   (... guess ... from joystick centred) - the first command was off by 0.0xx", "probe done", holding, no nose drop.
l. Send the "trace +" lines of the first 1 s of each engage (hover and Level Flt): they show how far the stick arg
   moves per frame after a send (expect <= ~0.15) and whether FMAG off moves the stick at all.
m. If he ever declines: "restore pitch: command ... = ..." within 0.05 of your position, the stick where you had it; if
   he says "move your cyclic to take it back", a small move of your joystick takes it back.
n. Hover: as v1.32 ("perfect") - offsets about -0.08 / -0.10, probe ~150 ms.

v1.32 candidates (Toni's v1.31 test, SP, dcs.log lines 1619-1705; local commits, NOT YET TESTED IN DCS):
Log facts: engage 1 - pitch arg 74 read -0.127 -> -0.241 for command 0.127 (c pitch -0.114), c roll -0.093; the v1.31
"arg moved -> mirror" rule misfired on that offset and left roll base +0.245 (> 0.2 authority): bank 3.8 -> 21.9 deg in
1 s, 30 m slide, "attitude beyond my limits". Engage 2 reused the learned mirror for pitch / roll; the arg was still
moving 33 ms after a send (1-3 frames of arg lag). Both cyclic signs confirmed from the log (+ = nose up, + = right).
- Probe: mirror switch and slope learning deleted. FIXED k (pitch -1, roll +1, yaw +1, coll -0.5 with c +0.5); per
  engage only c (arg = k x command + c): first send u = (a0 - c_last) / k (c_last = last GOOD c this flight, else the
  nominal 0 / 0.5), read after the arg settles (2-3 steady frames, tol 0.004), c = a - k u, resend, verify (<= 3
  corrections, |e| <= 0.005). Step check 0.02: the arg must move the k direction, 0.5-2x the expected. |c - nominal|
  <= 0.35. Fail -> "restore" phase: every axis back on the pilot's exact arg (from okU / known c / the secant through
  settled points), logged "back on the pilot's position" (or "NOT exactly back"), then declines with the reason. A
  failed engage stores nothing. Arg unreadable at engage -> declines before sending. Log: "probe done in N ms: offsets c
  pitch ..., roll ..., yaw ..., coll ...".
- Early exit (crewHoverEarlyS 3, crewHoverEarlyDeg 8, crewHoverEarlyRateDeg 15): first 3 s after "I have control", bank /
  pitch > 8 deg from the engage attitude or |p| / |q| > 15 deg/s -> "it's diverging - ...". Saturation exit
  (crewHoverSatS 1): roll / pitch offset at the 0.2 authority for > 1 s while that axis's attitude or position error
  grows -> "the cyclic (roll) is at my control limit and we're still going away".
- Exits: crewHoverExitBankDeg 20 (30), ExitPitchDeg 15 (25), ExitPosM 15 (30). Not in configDefaults, so nothing saved
  to migrate (a value set by hand is kept).
- Gains: roll Kp 0.006 Kd 0.003 Ki 0.012 (v1.31 0.004 / 0.0018 / 0.012), pitch 0.02 / 0.006 / 0.012 (0.025 / 0.008 /
  0.012). Linear margins on the fitted model incl. lag + 1 frame: roll v1.31 GM 6.1 PM 25 deg (ringing), new GM 3.7 PM
  48; pitch v1.31 GM 2.5 PM 54, new GM 3.2 PM 54; v1.30 roll GM 0.5 (unstable - Toni's v1.30 swings).
- Stand-in fitted to engage 1 (sent commands + logged speeds replayed open loop): roll 500 deg/s2 per unit, damping
  2.24, spring 2.7, sideslip 8.9 deg/s2 per m/s, lag 0.19 s; pitch 184, 2.79, 1.3, forward speed -1.9, lag 0.28 s; bank
  0.43 deg RMS, pitch 0.10 deg RMS. Cockpit: c_trim -0.09 pitch / roll, arg 1-3 frames late. Replays of engage 1 / 2:
  first command off <= |c_trim|, on the pilot's position within 100 ms (20 / 30 / 60 fps, lag 1-3), base exact, no mirror.
Toni to check in DCS (v1.32):
a. Each engage: "probe done in N ms: offsets c pitch ... roll ..." (expect about -0.09 to -0.11 on pitch / roll), no
   "mirror" anywhere, no jump of the stick at "I have control".
b. The first 3 s: bank / pitch within a few degrees; if he hands back "it's diverging", send the log lines.
c. A second engage in the same flight: the first command already right (offset kept from the first engage).
d. If he declines ("moves the wrong way" / "sits too far off"): the stick back exactly where you had it?

v1.32 additions (Toni approved 15 Dec: brake, Level Flt, firmer position hold; branch trimmer merged into main, NOT YET
TESTED IN DCS):
- Menus: top level "Control - Level Flt" (wheel label "Control Lvl Flt" via CREW_TEXT.wheelName SHORT, 15-char limit),
  Hover > "Hover Control". Either hands back whichever hold is active; hover and Level Flt are mutually exclusive.
- Brake: crewHoverBrakeMethod "fmag" DEFAULT (root / Toni final): FMAG (device 7, 3007, arg 65) OFF at engage if ON, back
  ON at every handback / decline (only if it was on; never when the pilot left the Gazelle). Calls: "I have control,
  turning off the magnetic brake" / "You have control, magnetic brake is back on"; already off -> "the magnetic brake is
  already off" / "stays off, as you had it"; decline texts end "Magnetic brake is back on.". Clips NEEDED (text only
  until made): cp_magbrake_off.ogg "Turning off the magnetic brake.", cp_magbrake_on.ogg "Magnetic brake is back on.".
  "trimmer" opt-in, UNTESTED: device 8 3007 = 1 held, 3008 = 0 released; falls back to FMAG if the press fails, the
  probe fails with it held (trimmer released, re-probe), or the response check (first 3 s: offset >= 0.04 pushing a
  growing error > 0.8 s, rate not answering) - then FMAG for the rest of the flight (reset at mission start).
- Level Flt (OH-6A AltHold v1.13+ port): gates >= 40 kt IAS, |bank| <= 30, |pitch| <= 20, airborne, NR; let go < 30 kt,
  attitude, saturation 1 s, NR / NG, data lost. Pitch: target = pitch0 + 0.3 x alt error - 1.2 x VS + I (0.005, +-2),
  +-8 deg, 2 deg/s; inner 0.018 / 0.007 / 0.006 + FF 0.007/deg, auth 0.15. Roll to 0 at 5 deg/s, 0.006 / 0.003 / 0.004,
  auth 0.10. Yaw damper 1.45 / 0.87 / 2.9, auth 0.15. Collective frozen at the pilot's position. Margins on the fitted
  stand-in (lag + frame): roll GM 3.6 PM 96, pitch GM 3.2 PM 74; the OH-6A pitch gains scaled (0.043 / 0.029) had GM 0.95.
  OH-6A Kv 2.0 -> 1.2 (the Gazelle's pitch inner loop is slower). Offline forward-flight stand-in: 60 s within 0.02 m,
  a 3 m/s updraft 2.3 m off and back, wings level from 10-30 deg at x0.5-x2; the yaw damper's effect there is modest
  (sideslip 3.1 vs 3.6 deg.s - 0.15 pedal authority). cp_too_slow.ogg copied from the OH-6A (same voice and words).
- Firmer position loop: PosK 0.18 (0.12), MaxSpeed 1.5 (1.0), VelKi 0.05 (0.04), MaxTilt 6 (5); VelK 0.5 / TiltRate 4
  kept. Stand-in 2.7 m/s engage drift: peak 5.2 m, < 1 m at 8.5 s (10.5 s); steady side load error 0.05 m (0.22 m). Outer
  loop margins (linear, inner loop closed): nominal roll PM 61 -> 53, GM 3.7 -> 3.5; pitch PM 54 -> 46, GM 3.4 -> 3.3; at
  x0.3 sensitivity the pitch PM is thin (20 -> 10 deg).
Toni to check in DCS (v1.32 additions):
e. FMAG: at engage the FMAG switch goes OFF in the cockpit ("brake: ... magnetic brake switched OFF (performClickableAction
   3007 = 0)") and back ON at the handback; the calls as above; with FMAG already off nothing is switched.
f. After each handback: "after the handback (fmag), 1 s: ... no step" - or "the stick MOVED".
g. Level Flt at 60-100 kt: wheel shows "Control Lvl Flt"; "Level Flt holding: altitude ..." then the "Level Flt raw" lines
   (alt / VS / pitch target / bank / beta). Altitude within ~50 ft, wings level, no pitch or roll porpoising; if a
   direction is wrong or it hunts, send the raw lines (signs pitch / roll / yaw are ASSUMED +1 as in the hover).
h. Level Flt declines at < 40 kt ("too slow", clip) and lets go when you slow below 30 kt.
i. Hover: a drift at engage comes back to the spot faster than before, without a roll swing.
j. Only if you try crewHoverBrakeMethod = "trimmer": the trimmer button shows held (arg 50 line), the cyclic answers
   while it is held, and after the release the brake keeps the last cyclic ("no step"); else it falls back to FMAG.

v1.31 candidates (Toni's first hover-hold test of v1.30, SP, 15 Dec; local commits, NOT YET TESTED IN DCS):
Log facts: probe pitch arg 74 = -1.000 x command -0.101, roll 71 = +1 x command -0.076, yaw 266 = +1 x command, coll
104 = -0.5 x command + 0.5; first engage sent the collective +0.307 with the lever at -0.307 for ~0.12 s (jab); the
collective loop drove the wrong way (torque 55 -> 84-92 %) until the watchdog flipped it after ~3 s; bank at 1 s: 3.0,
-1.7, 8.1, -10.6, 0.8, then > 30 deg ("attitude beyond my limits") ~5 s after each engage; pedals within 0.6 deg.
- Gates crewHoverMaxGsKt 6, crewHoverMaxVsFpm 200 (were 3 / 100); SA342 P.fixConfig moves saved 3 / 100 once (hoverRev 1).
- Probe guess = the measured mappings (pitch k -1, coll k -0.5 c 0.5; roll / yaw +1). From the first probe frame the arg
  must still read the pilot's position; if it moved, the mirror guess goes out at once (1-2 frames instead of 0.12 s).
  LoSetCommand sets a position, so the very first value is still a guess - with the measured defaults it is right.
- Collective sign from the probe slope (arg 104 up = lever up, confirmed by torque): sign = sign(k), -1 in Toni's
  Gazelle; explicit config crewHoverCollSign wins; default crewHoverCollSign -1. Pitch / roll / yaw NOT derived (no
  cockpit truth for nose-up on arg 74; the v1.30 pitch loop did not diverge with +1) - ASSUMED +1, logged.
- Retune (stand-in only): roll Kp 0.004 Kd 0.0018 Ki 0.012, pitch 0.025 / 0.008 / 0.012 (were 0.06 / 0.012 / 0.03),
  cyclic authority 0.2 (0.25), rate 0.6/s (0.4), rate filter 0.05 s (0.1); PosK 0.12 (0.25), MaxSpeed 1 m/s (2), VelK 0.5
  (0.6), VelKi 0.04 (0.08), MaxTilt 5 deg (8), TiltRate 4 deg/s (6); pedals Kp 0.05 Ki 0.012 (0.1 / 0.02).
- Oscillation guard (crewHoverOscGuard true): 3 reversing half swings each >= 1.2x the last (last >= 2.5 deg) -> that
  axis's gains halved (logged "roll oscillating ... roll gains halved"); again, or a swing >= 18 deg -> hands back "the
  roll is oscillating".
- Raw log 4 Hz for the first 20 s ("raw 1.25 s: ... pitch cur/target q, bank cur/target p, r, P/D/I p r y c, gain p r"),
  then every 5 s.
- Stand-in (test/gazelle/hover_hold_test.py): 0.15 s lag + 0.08 s response on every control, rate-type roll (natural
  ~2.5 rad/s, damping ~0.2), collective -> roll coupling. v1.30 gains there: bank peaks -2.3, 3.4, -19.0, 28.9 deg in 12 s
  (with the guard: halved, then handed back at 15 deg); v1.31 defaults: no back-and-forth swing (it only leans
  into the steady side wind), holds at x0.3 / x1 / x3
  sensitivity (x0.3: up to 2.3 m off after the gust / climb). The old attitude-type stand-in had no lag - why v1.30 passed.
Toni to check in DCS (v1.31):
a. Engage at < 6 kt / < 200 fpm: no collective (or any) jump at "I have control"; probe lines "sign -1 from the probe".
b. The roll stays calm: the 4 Hz raw lines for 20 s (bank / p, P/D/I) - any "oscillating ... gains halved" line?
c. Torque steady (no 55-92 % surge); heading still within ~1 deg; drift back to the spot is slow but steady (1 m/s max).
d. If it now feels too lazy (slow to stop a drift): send the raw lines - the gains can go up step by step.

Toni to check in DCS (DCSCrew.log lines in brackets):
1. SP, host and MP client: the "sandbox-first" line, the copilot loads ("Copilot v1.00 loaded ... on this PC"), the wheel
   opens with Hover / Control; nothing in dcs.log from the mission environment.
2. All four variants get the profile (M, L, Mistral, Minigun).
3. Crew calls: approach heights, torque limit at 95 %, T4 / NG / rotor calls (the "CrewCalls: raw" lines show what
   was read - compare with the gauges), drift calls and "Skids down", hover torque value vs the torque gauge.
4. Radios: tune VHF AM / UHF / FM / ADF from the menu and the window box - "by set_frequency" or the fallback in the
   log, the set shows the frequency, read-back voice; FM to a non-preset frequency is refused; transmit selector.
5. Magvar, strip map, vectors with ATC contact, DCT Waypoint, Divert > Tune Radios.
6. Hover hold, first in a calm hover over flat ground with SAS on:
   a. Control: "I have control"; log "HoverHold: probe" lines - does each axis move (args 74 / 71 / 266 / 104)? which
      sign? Does the helicopter stay put (raw lines every 1 s)?
   b. Move Up / Down, Turn Left / Right: smooth, no overshoot; several clicks add up.
   c. Move the real stick / collective / pedals: he keeps control (and the aircraft doesn't jerk).
   d. Control (top level and in Hover): "You have control"; controls stay where they were until you move them -
      is the handback comfortable, or does the stick position jump when you touch it?
   e. Gusts / wind: drifts back to the spot without oscillating.
   f. Declines: at 200 ft, moving, climbing.
   g. Safety exit: e.g. engine off (NG) in the hold; crash / eject.
   h. Any "looks reversed" or "doesn't answer" lines; trimmer (TRIM) effect.
7. MP client on a server with own-aircraft export blocked: crew stands down, hover hold declines.

v1.34 candidates, part 5 (Toni, 15 Dec 22:18; NOT YET TESTED IN DCS):
- Waypoint entry box (crew window and strip map): a successful Use (sent to the crew, or strip-map diversion) clears the
  box, ready for the next pasted point. If nothing was sent (no crew / no strip map, or Use = the confirm step) the text stays.
Toni to check in DCS (v1.34, part 5):
- ad: paste an F10 Alt+click copy, Check, Use -> the box is empty; paste a second one and Use works without deleting by hand.

v1.34 candidates, part 6 (Toni, 15 Dec: strip map all grey tiles for a very close waypoint, SYRIA_ESRI_LVL12.mbtiles;
NOT YET TESTED IN DCS):
- Cause (offline, with synthetic files; Toni's file not seen): the zoom came from the metadata maxzoom (no maxzoom = 18)
  and the 8192 px limit only. A 0.3 NM leg was built at z15 (5888 x 6656 px, 5 s); a file with tiles to z12 has none
  there, so every tile was lightgray.
- kneeboard_core: MBTilesReader.zooms = SELECT DISTINCT zoom_level FROM tiles (cached per file, 0.06 s for 1M tiles with
  the usual index); the metadata range is clamped to those levels, zoom_note says when it disagrees. create_leg_map
  takes the deepest real zoom that fits with a tile at / next to each waypoint and the midpoint and more than half the
  tiles of the leg's corridor box; else the next level down (best covered level if none). Short leg: one affine cut +
  scale (sub-pixel, track centred, 1200 px wide at most), waypoint pixels unrounded, route line and circles drawn after
  the scaling at page size. last_leg_px (minute marks) follows. No scale bar exists on these maps (nothing to adjust).
- stripmap.py: coverage() checks and scores at the real deepest zoom; status.txt zoom= line (per leg); StripMap.lua
  appends " | zoom: ..." to the build / diversion build ok lines. stripmap.py VERSION stays 0.42.
- Tests: common/stripmap_zoom_test.py (metadata 16 / no maxzoom / metadata inside / no tiles; 0.3, 0.7, 2 NM legs at
  Marka 31.97N 35.99E: z12, no lightgray, colour-coded tiles prove the place under the start and 60 / 300 px right of
  it; partial z12 -> z11; no file / outside: as before; divert build zoom= line; the Lua log lines).
Toni to check in DCS (v1.34, part 6):
- ae: Syria, SYRIA_ESRI_LVL12.mbtiles, a waypoint 0.3-1 NM away (Use / Divert > Strip Map): real terrain, not grey;
  dcs.log "strip map: diversion build ... ok ... | zoom: z12 (tiles .., metadata ..), N tiles found, 0 missing, scaled xNN"
  - please send that line (it shows what the file's metadata says).
- ag: a normal route (legs 5-40 NM): maps as before (same zoom or deeper, no grey); minute marks on the track.
- ah: the track line and circles on a very short leg: normal thickness, the circles on the waypoints, the track vertical.

v1.34 candidates, part 7 (Toni approved 15 Dec 22:25; NOT YET TESTED IN DCS):
- Gazelle hover: crewHoverCollAuthority 0.2 -> 0.25 (the 5 ft target held 2.3 m vs 1.5 m: off c clamped at -0.200 in ground effect).
Toni to check in DCS (v1.34, part 7):
- af: Hover Control at ~20 ft, Move Down to 5 ft -> settles near 5 ft (1.5 m) without hunting; log off c no longer pinned at -0.2.

## v1.35 (built 16 Dec, + Middle Way merged; NOT YET TESTED IN DCS)
- Crew wheel LESS/MORE button (Toni, 16 Dec): a LESS button at the bottom right of the wheel hides everything under it
  (radio/Tune, Ref ft/Set/Calls, Manual WP/Check/Use, status line, Map/Options/Close); the window shrinks to 480 x 474 with
  its top-left kept and the button reads MORE. Saved as wheelCompact in DCSCrewConfig (shared, like windowPosition); default
  full view. Toni to check in DCS (v1.35): e: button position/look; LESS shrinks the window with no empty area and keeps the
  top-left; f: hidden rows take no clicks; LESS while typing in a box gives the keyboard back to DCS; g: MORE restores the
  rows with their texts and the latest status line; h: the choice survives a mission restart and a DCS restart; i: wheel
  Close, the menu hotkeys and the Window key work while LESS, all five aircraft.
- Gazelle hover: maximum engage height crewHoverMaxAglFt 150 -> 700 ft and maximum Move Up target crewHoverMaxTargetFt
  200 -> 700 ft (Toni, 16 Dec: hovering beside a hill, cliff or building). Saved 150 / 200 in DCSCrewConfig become 700 / 700
  once (hoverRev 2); other hand-set values are kept. Height stays referenced to the ground under the engage point.
Toni to check in DCS (v1.35):
- a: Hover Control at ~400-650 ft AGL (GS < 6 kt, |VS| < 200 fpm): engages and holds; above 700 ft: "too high ... below 700 ft".
- b: Move Up to 700 ft: "700 ft is as high as I hover" at the limit.
- c: Beside a cliff / building edge: the height hold doesn't jump when the ground under you changes.
- Gazelle radios: readings within 2 kHz of the 25 kHz grid are snapped to it (Toni's v1.34 log: "VHF AM tuned to 126.001",
  "FM tuned to 40.401" - the sets read ~1 kHz high). Check d: tune VHF 126.000 / FM 40.400: the text and voice say .000 / .400.
- Level-off on the collective, Gazelle Level Flt and OH-6A autopilot (Toni, 16 Dec, "the middle option"; his v1.34 log 16:56:46:
  Level Flt engaged at 983 fpm / 84 kt, collective frozen at climb power, +82 m at the 30 s capture limit, then pitch -0.25
  for 11.7 s and a handback). Engaged at more than 200 fpm climbing or sinking, the copilot now moves the collective for the
  level-off only: down for a climb, up for a sink, rate -0.02 arg/s per m/s of VS within 0.05 arg/s, within 0.15 arg of the
  engage setting, not up above the torque limit (Gazelle crewHoverTorqueMax; OH-6A 95 % of crewTorqueMaxPsi). Level =
  |VS| < 50 fpm for 2 s (or 30 s): he freezes it again at the new setting (logged) and holds cyclic only, as before. At the
  0.15 limit the hold altitude stops following and the pitch takes the rest. Pedal feed-forward with the yaw damper,
  proportional to the lever move (Toni: the rotors turn opposite ways): Gazelle +0.7 pedal per arg 104 (more collective ->
  RIGHT pedal, size from the hover logs), OH-6A -0.6 per arg 210 (more collective -> LEFT pedal, size ASSUMED); lowered ->
  the other way. Texts: "levelling off, using the collective, then freezing it" at engage, "levelled off, holding X ft,
  collective frozen" once level (no new clips; the engage clip stays). Engaged level: the collective never moves. Gazelle:
  the stick / collective / pedals still don't hand back, only Control. OH-6A: new for it (it had no capture and held the
  engage altitude); the pilot moving his collective ends the level-off (his setting frozen once steady), hotkey / menu
  hand back as before. Off: crewLevelCaptureColl / crewApCaptureColl = false (OH-6A crewApCaptureFpm 0 = no level-off).
  Offline: the Gazelle replay of his 983 fpm engage levels off in 6.3 s at +12 m (v1.34 on the same stand-in: +81 m at 30 s).
Toni to check in DCS (v1.35):
- j: Gazelle Level Flt engaged climbing ~1000 fpm at ~85 kt: arg 104 goes down at most 0.05/s (DCSCrew.log "collective
  %+.3f arg (levelling off"), VS near 0 within ~10 s, "levelled off ... collective frozen" text, then arg 104 constant and no
  handback for 60 s. Note the pedal arg 266 and the heading: lowering should need LEFT pedal; if the nose swings the other
  way, crewLevelCollYawFF has the wrong sign (set -0.7) and tell me.
- k: Gazelle engaged sinking ~1000 fpm: arg 104 goes UP, right pedal, levelled and frozen; torque stays below crewHoverTorqueMax.
- l: Gazelle engaged level (< 200 fpm): arg 104 never moves (as in v1.34).
- m: OH-6A autopilot engaged climbing ~1000 fpm: arg 210 down at most 0.05/s, RIGHT pedal (arg 213 up), "levelled off ...
  collective frozen", then arg 210 constant. Sinking: arg 210 up, LEFT pedal. Wrong yaw direction: crewApCollYawFF = 0.6.
- n: OH-6A: move the collective yourself during the level-off: "the pilot moved the collective", "levelled off ... (the
  pilot moved the collective)", then "New collective setting, holding it". Engaged level: arg 210 never moves.
- Gazelle "NADIR to Current" (Toni, 16 Dec): new wheel item Radio > NADIR->Current (menu "NADIR to Current"). Only when
  selected (never on a DCT change), the copilot keys the current navigation point (DCT Marker / DCT Waypoint / Divert, the
  active marker) into the NADIR as BUT 9, following Chuck's guide 2.4: mode TERRE, parameter BUT, 9 ENT, EFF until the line
  is clear, N (2) / S (8) + DDMMt, DOWN, EFF, E (6) / W (4) + DDMMt or DDDMMt (3 digits from 100 deg, so Nevada 115 W),
  ENT. Minutes rounded to 0.1 (59.95 -> next degree). BUT 1-8 are never touched. Keys by performClickableAction on
  device 22 (sandbox, SP and MP alike), paced 0.12 s down / 0.15 s gap. Refuses (says why, presses nothing): NADIR mode
  ARRET or TEST SOL, display off, not aligned (ERR / NAV / PANNE lit), no current point, busy. The mode knob is moved only
  to TERRE (a pilot-set mode otherwise kept), the parameter knob only to BUT; before / after knob positions, every press,
  the EFF count per line and the display readback are logged ("SA342Nadir:" in DCSCrew.log). New file
  Aircraft\SA342\Nav\SA342Nadir.lua v1.00; copilot edits made through tools/port_sa342_from_oh6.py. ASSUMED (config keys):
  parameter knob BUT = 1.0 (nadirButArg), TERRE = 0.4 (nadirTerreArg, from Macro_sequencies), key commands 3004-3023
  (nadirKeys, from DCS-BIOS), EFF max 10 / blind 8 (nadirEffMax / nadirEffCount), alignment cautions (nadirAlignCautions),
  display from list_cockpit_params NADIR params (fallback list_indication, nadirIndication). Clips (algenib, 8a6b06c):
  cp_nadir_set, cp_nadir_not_aligned, cp_nadir_off, cp_no_current_point, cp_nadir_check (.ogg). Also: the threat
  scan no longer errors when the player unit has no point yet (CopilotAI:1218 nil 'p', seen on the client-world stand-in).
Toni to check in DCS (v1.35):
- o: NADIR aligned (TERRE, ~70 s after power-on, no ERR / NAV / PANNE), DCT Waypoint > a waypoint, then Radio >
  NADIR->Current: the knobs go to TERRE / BUT, BUT 9 holds the point (compare the NADIR with the F10 map), the text "NADIR
  BUT 9 set to <name>, DD MM.m North, 0DD MM.m East". Send DCSCrew.log: the "knobs before / after" lines (the real parameter
  detent for BUT - if the knob lands elsewhere set nadirButArg), "line1 / line2 empty after N EFF" (the EFF count), the
  "readback: display (params)" line (the format; "(indication N)" means list_indication was used) and the press list.
- p: NADIR just powered (not aligned): "NADIR not aligned (ERR, NAV lit) - BUT 9 not set", nothing pressed; mode ARRET:
  "the NADIR is off (mode ARRET) - BUT 9 not set"; no DCT selected: "No current point - select a DCT Marker, DCT Waypoint
  or Divert first". If the log says "alignment cautions not readable - entering anyway", tell me (nadirUnknownAlign).
- q: Change DCT Marker / DCT Waypoint / Divert several times: the NADIR keys never move by themselves; BUT 1-8 unchanged.
- r: Nevada (W, 3-digit longitude): BUT 9 shows W 115 xx.x; a southern / western point keys S (8) / W (4). In MP as a
  client: the same (sandbox-first). (No F10 menu since the Middle Way merge.)
- OH-6A radios after the OH-6A mod update (Toni, 16 Dec: "the copilot can't tune the ADF"). Cause found in his v1.34
  dcs.log: the mod now has a GNS430 and no RWR, so every radio device is one lower ("lua state still active AN_ARC_83, 17";
  25 Nov: 18). DCSCrew still used the old ids: the ADF function switch / band clicks went to the INTERCOM device (nothing
  moved), the tune clicks too (so what moved the tune setting up and down then is unclear - not our command, ASSUMED;
  Toni: did you touch the tune knob?), and the UHF clicks went to the FM set
  (same log, 17:54:24 "10 MHz knob doesn't move", UHF "reads 30001000"). His 25 Nov log shows the clicks working exactly
  on the right ids (+0.1556 -> 500.000 kHz, both band changes), so DCS mangling the click (hypothesis a) is not shown.
  Now: Radio\OH6ModDefs.lua reads the installed mod's Cockpit\Scripts\devices.lua and command_defs.lua at load (Saved
  Games\DCS\Mods\aircraft\OH-6A, the DCS folder, any Mods\aircraft folder whose devices.lua lists AN_ARC_83, or config
  oh6ModFolder) and the radios use those ids and command numbers by name; built-in fallback = the 16 Dec ids. The ARC-83
  also gets layered methods, each step checked on args 64 / 317 / 318, the next one tried when nothing moves (or the tune
  moves the wrong way - no longer learnt as a "scale"), the one that worked logged and tried first next time: function
  switch keyboard command (Keys mode up/down via LoSetCommand, then SetCommand) -> SetCommand + click (knob not following:
  "taken as on"); band keyboard command -> SetCommand (+ click so the knob matches) -> click; tune SetCommand -> click ->
  keyboard (0.025 steps, coarse). Restore-on-failure uses the method that worked. UH-1H / other radios untouched.
Toni to check in DCS (v1.35):
- s: DCSCrew.log at mission start: "radios: AN_ARC_83 is device 17, AN_ARC_51 15 (built-in ids changed: ...)" and
  "radios: device ids from ...\Cockpit\Scripts\devices.lua, commands from command_defs.lua". If it says "devices.lua not
  found", tell me the OH-6A mod folder (or set oh6ModFolder).
- t: ADF function switch OFF, band 400-850: Radio > ADF 350 kHz (Batumi DF): the function knob goes to ADF, the band knob
  to 190-400, "ADF tuned to 350 kHz". Send the DCSCrew.log lines "function switch (ADF) follows the ...", "band switch
  follows the ...", "tune control follows the ..." (which method works); "taken as on" means the knob didn't move - say
  whether the function knob shows OFF then.
- u: ADF on, band 190-400 at ~220 kHz: tune 350, then 1035 kHz (band up twice) and 305 kHz (band down twice); the
  frequency window shows each one. The needle homing stays the mod's own (unreliable).
- v: UHF 260.000 and FM 41.30 tune again (broken by the same id shift in v1.34).

## v1.36 (built 16 Dec at Toni's "publish"; NOT YET TESTED IN DCS)

v1.36 candidates (Toni's v1.35 log, SP, Gazelle SA342L, Crew runs in = Auto; local commit, NOT YET TESTED IN DCS):
- Special page "Crew runs in" drop-down showed "Auto / Mission scripting / Bunker 1": Options\optionsDb.lua ran the
  labels through DCS's gettext and DCS's dictionary translates "Sandbox" to "Bunker 1". Now plain strings for every
  combo item (Imperial / Metric, Shown / Hidden, Auto / Mission scripting / Sandbox, tile "Automatic") and for the page
  texts in Options\optionsData.lua (tools/make_options_dlg.py writes them without _()). entry.lua keeps _() for
  "DCSCrew" and its info line (not short generic words). Offline: test/common/special_page_test.py (a translating _()
  stand-in changes nothing).
- The SP mission bridge didn't start for the Gazelle: Client.lua started it only for Special page Sandbox. Now any
  sandbox run in SP / as host starts it (Special page Sandbox or a sandbox-first aircraft - the Gazelle, also in Auto);
  still none on an MP client or in a protected mission (the 'mission' probe). Every try is logged: "mission bridge: up
  (...)" or "mission bridge: not started - multiplayer client / protected mission / <MissionBridge reason>". The
  Gazelle script (tools/port_sa342_from_oh6.py, regenerated) keeps Divert > Divert Beacon, Radio > ADF to DF Mark and
  Divert > Signal Flares; F10 marks and hit / shot events reach it through the client world as in the OH-6A. The load
  line said "(Common\Client, protected mission)" for the Gazelle in SP; now "(Common\Client, sandbox-first, mission
  bridge up)" (or "..., no mission bridge"). Offline: test/common/mission_bridge_test.py section 4b,
  test/gazelle/sandbox_first_test.py.
Toni to check in DCS (v1.36):
- a: Options > Special > DCSCrew: "Crew runs in" lists Auto / Mission scripting / Sandbox (no "Bunker 1"); Units,
  Clock and the tile drop-downs read Imperial / Metric, Shown / Hidden, Automatic.
- b: Gazelle, SP, Crew runs in Auto: DCSCrew.log has "mission bridge: up (DCSCrew bridge 1, sandbox-first: SA342) ...",
  "loading Copilot into this client's world (Common\Client, sandbox-first, mission bridge up)" and "sandbox-first:
  mission bridge up (...); not in the crew's world here: ..." without F10 marks / DF beacons in that list.
- c: Gazelle, SP: F10 marks TGT, LZ... and DF350 (DCT Marker lists them; the DF350 mark gives "DF beacon set on 350
  kHz (no vehicle)"); Radio > ADF to DF Mark tunes the ADF to 350 and the needle points at the mark; Divert > Airfields
  > (a field), then Divert > Divert Beacon (ADF to Beacon / needle) and Divert > Signal Flares (green flares at the
  field); a hit on the Gazelle -> "Copilot: We're hit" (text only, no clip as in the OH-6A), enemy fire close by ->
  "Taking fire".
- d: Gazelle as an MP client: log "mission bridge: not started - multiplayer client"; Signal Flares answers "not
  available on a multiplayer client". In a protected mission: "mission bridge: not started - the mission state
  doesn't answer ..." and the items say "not available in Sandbox mode".
- e: Huey / OH-6A / Mi-8 / Mosquito in SP with Crew runs in Sandbox: bridge up as in v1.35 (unchanged).

v1.36 candidates, part 2: strip map helper (Toni's 16 Dec dcs.log / helper_log.txt / stripmap_error.txt; the helper died
or hung and SP builds waited for ever; Toni's 9 GB Caucasus z14 .mbtiles in DCSCrew\Maps; NOT YET TESTED IN DCS):
- Chain (from the logs and code; reproduced offline with a 2.6 GB z14 stand-in without the tiles index): at 19:40:45
  the helper rebuilt yesterday's last request (1797388954480, Caucasus), and v1.35's coverage scan (DISTINCT zoom_level)
  and tile reads on an unindexed file are full table scans: 458 s for a 4-leg Batumi build offline, 26 s per
  Afghanistan build just to rule the file out; on 9 GB from disk, minutes per scan. The heartbeat was written only
  between builds, so the hook saw a dead helper. Whether Toni's file has the index is ASSUMED unknown. The MemoryError
  traceback is from the older resize code (v1.33 line numbers).
- Helper v0.34 (HelperStart H.HELPER_VERSION 0.34, so a running v0.33 is replaced):
  - At start a request older than 10 min, or one already built (helper_done.txt), is skipped: "skipped stale
    request <id> (written N min before the helper started)".
  - The heartbeat comes from its own thread every second, also during a build: "pid time v0.34 busy <id> <s>".
  - Each build runs in a child process (same Python, -B, CREATE_NO_WINDOW) with a 120 s limit
    (DCSCREW_STRIPMAP_TIMEOUT_S). A crash, MemoryError or time-out writes state=error with the reason to status.txt
    and the helper keeps running; helper_log.txt gets the exit code and the stderr tail.
- stripmap.py / kneeboard_core.py:
  - Every query is index-bound: zoom levels by LIMIT 1 probes per level, tile reads by key, counts within a
    zoom/column range; no DISTINCT or COUNT over the whole table.
  - Files whose metadata bounds miss the route, or named for another theatre (no bounds), get no tile query at all.
  - No (zoom_level, tile_column, tile_row) index: logged, and reads run on a time budget. A file over the budget is
    skipped: "file X too slow - skipped (no tiles index)"; a file chosen in Options stops reading at 45 s of reads.
  - Only the tiles the leg cut-out needs are read and rotated. A map over 36 MP takes a lower zoom ("too big at zN"
    in the zoom line); every picture is checked before it is made (ImageTooBig, a message instead of a MemoryError).
- Hook: a stale heartbeat at build start starts the helper again (HelperStart, at most every 30 s), also at mission
  load (onMissionLoadBegin) and on return to the menu; each try is logged ("helper heartbeat was stale at <when> -
  restart: <result>"). The window shows "Strip map helper busy (build X, N s) - waiting" and, without a helper,
  "Strip map helper isn't running - double-click StripMap helper.pyw (<folder>)". request.txt is written again every
  60 s while waiting.
- Each fix on its own (offline): the stale skip removes only the start-up hang; the index-bound queries / budget /
  theatre skip break the whole chain (Afghanistan build 0.0 s on the file, Batumi 3.5 s with the file skipped,
  2.7 s at z14 when indexed); the child time limit turns any hang into an error after 120 s with the helper alive;
  the heartbeat thread shows a busy helper (no second copy started) but doesn't end a hang.
- ASSUMED: os.execute at mission load / mission stop starts the helper as at DCS start; a single blocking disk read
  can't be cut by the SQLite progress handler (the child time limit covers it); CREATE_NO_WINDOW keeps the child
  windowless under pythonw.
- Tests: common/stripmap_helper_test.py 10-13, stripmap_bigfile_test.py (new), stripmap_any_test.py 16,
  stripmap_clock_test.py 10b, stripmap_zoom_test.py 5b.
Toni to check in DCS (v1.36, part 2):
- f: helper_log.txt after DCS start: "StripMap helper v0.34", and "skipped stale request ..." if an old request.txt is
  there. dcs.log: "helper started at DCS start" (or replaced v0.33).
- g: during a build, helper_alive.txt holds "... v0.34 busy <id> <s>" and the strip map window says "Strip map helper
  busy (build ..., N s) - waiting" while another build runs. No console window appears for the build.
- h: with the 9 GB Caucasus file in Maps: an Afghanistan build is quick, no helper_log line about the file. A Caucasus
  build: helper_log "build <id>: stripmap: file <name> too slow - skipped (no tiles index)" if it has no index, else
  it is used. Please send that line. To fix the file for good: delete it, or add the index (sqlite3:
  CREATE UNIQUE INDEX tile_index ON tiles (zoom_level, tile_column, tile_row)).
- i: kill pythonw.exe (the helper) in Task Manager, then start a mission: dcs.log "helper heartbeat was stale at mission
  load - restart: started" and the helper back in helper_log.txt. Same after Esc > Quit to the menu ("at mission
  stop") and at the first strip map build ("at build start"). Say whether the helper really came back each time.
- j: a build that takes over 120 s (or set DCSCREW_STRIPMAP_TIMEOUT_S=5 to force it) shows "Map build stopped after
  N s (too slow or stuck) - see helper_log.txt. The helper keeps running", and the next build works.

## v1.37 (built 17 Dec at Toni's "go ahead"; NOT YET TESTED IN DCS)

- Blank Windows Terminal tab at DCS start (Toni, v1.36). With Windows Terminal as the default terminal, a blank tab titled
  C:\WINDOWS\system32\cmd.exe stayed open after HelperStart's os.execute('start "" /MIN pythonw "StripMap helper.pyw"').
  v0.33's FreeConsole and detached relaunch didn't remove it. Closing the tab by hand was harmless.
  - Helper v0.35 (HelperStart H.HELPER_VERSION 0.35, so a running v0.34 is replaced). The first (not --detached) copy
    starts the detached one, then looks up its own parent with Toolhelp32 (ctypes, no psutil) in the new
    Common\StripMap\leftover_cmd.py.
  - Only if the parent is cmd.exe and that cmd.exe's parent is DCS.exe (or DCS_server.exe) is the cmd.exe ended with
    TerminateProcess(h, 0). Exit code 0, so Windows Terminal's default "graceful" close-on-exit closes the tab. A
    conhost.exe / OpenConsole.exe whose parent is that cmd.exe is ended too; Windows Terminal's own OpenConsole is not.
  - A user's own cmd (under explorer.exe or a terminal), any other parent, a parent already gone and a reused pid (that
    cmd.exe started after the helper) are left alone.
  - Access denied or any API failure is logged and the helper goes on. One helper_log.txt line per start:
    "helper 0.35: closed the leftover cmd.exe window (pid N, parent DCS.exe)" / "parent is X (pid N) - left alone" /
    "parent cmd.exe (pid N) runs under X - left alone" / "parent process (pid N) already gone - nothing to close" /
    "could not close the leftover cmd.exe window (...)".
  - stripmap.py, when the hook starts it per build (no helper), does the same after its detached relaunch, silently:
    its stderr is the hook's launch-error file.
  - Off with DCSCREW_KEEP_CMD=1 or a file keep_cmd.txt in Saved Games\DCS\DCSCrew\StripMap ("leftover cmd.exe check
    off (...)").
  - ASSUMED: the blank tab belongs to that cmd.exe and closes when it ends with code 0; DCS.exe is the cmd.exe's parent
    (os.execute -> system() -> cmd.exe /c); the Toolhelp32 / OpenProcess / TerminateProcess calls work under pythonw
    without extra rights (same user); the PROCESSENTRY32W layout (568 bytes on 64-bit, checked offline).
  - Tests: common/stripmap_helper_test.py section 14 (mocked process tables), sections 7-9 (versions, first copy logs
    the check, the detached copy and a failed relaunch don't), stripmap_clock_test.py (0.35 replaces 0.34),
    python_bundle_test.py and layout_test.py (leftover_cmd.py, _ctypes.pyd).
Toni to check in DCS (v1.37):
- a: Windows Terminal as the default terminal: start DCS - no cmd.exe tab stays open (a short flash is fine).
  helper_log.txt: "helper 0.35 started detached (pid ...)", then "helper 0.35: closed the leftover cmd.exe window (pid
  N, parent DCS.exe)". If it says "left alone" or "could not close", please send that line.
- b: strip maps still build (Ctrl+Shift+j), and helper_alive.txt says v0.35.
- c: Windows Console Host as the default terminal: only a brief flash at DCS start, as before; the helper_log line as in a
  (or "already gone - nothing to close").
- d: double-click StripMap helper.pyw yourself: helper_log says "parent is explorer.exe (pid N) - left alone" (or cmd
  under explorer); nothing of yours is closed. From your own cmd window (pythonw "StripMap helper.pyw"): that window
  stays open.
- e: with DCSCREW_KEEP_CMD=1 set before starting DCS (or keep_cmd.txt in Saved Games\DCS\DCSCrew\StripMap): the tab stays
  and helper_log says "leftover cmd.exe check off".
- Gazelle hover hold: "Stabilize it for me please, Boss." (Toni). Hover / Hover Control declined for the flight
  parameters - too high (> crewHoverMaxAglFt 700 ft), still moving (GS > 6 kt), climbing / sinking (|VS| > 200 fpm),
  bank / pitch > 10 deg ("level it out first", after cp_level_first) - also plays cp_stabilize_please.ogg (voice_dev's
  clip, f0377a2); the text reason unchanged; at most once every crewHoverStabilizeEveryS (5 s; 0 = every decline,
  -1 = never), a repeat inside that just shows the text (logged "not played again"). Not on: on the ground, rotor low,
  no AGL / own-aircraft data / export blocked, an unreadable arg, probe / brake declines, any Level Flt decline.
  Only Hover\HoverHold.lua (SA342_CopilotAI.lua / tools/port_sa342_from_oh6.py untouched - the hover hold isn't ported).
  Other aircraft: no hover hold; the OH-6A AltHold (bank / pitch, < 40 kt, limits) and the Mosquito navigator's AltHold
  (bank / pitch) declines are cruise autopilots - no stabilize clip made for them, not wired.
Toni to check in DCS (v1.37):
- f: Gazelle at ~800 ft AGL, Hover > Hover Control: "too high for a hover hold" text and "Stabilize it for me
  please, Boss." Press Hover Control again at once (within 5 s): the text again, no voice. Again after 5 s: the voice.
- g: drifting > 6 kt, then sinking > 200 fpm: each declines with its reason and the call (5 s apart). Banked
  > 10 deg: "Level it out a bit first, then I'll take it." then "Stabilize it for me please, Boss.", one after the other.
- h: on the ground (skids down), Hover Control: "we're on the ground", no stabilize call. Level Flt below 40 kt:
  "Get me above forty knots first." only.
- Gazelle sideslip calls twice as lenient (Toni: "It's very sensitive and difficult to fly accurately compared to the
  other helicopters, so we'll be more lenient"). Gazelle only - OH-6A / UH-1H / Mi-8 / Mosquito unchanged.
  SA342\profile.lua ballThreshold 0.12 -> 0.24 (default and the fallback); P.fixConfig moves a saved 0.12 to 0.24 once
  (marker ballThresholdRev = 1), any other value is kept (the hover migration no longer returns early).
  SA342_CopilotAI.lua (tools/port_sa342_from_oh6.py, regenerated): beta fallback CREW_TEXT.SLIP.THRESH 3 -> 6 deg
  (no fresh ball reading / ball stuck at 0), BALL_THRESH 0.12 -> 0.24. Tests: test/gazelle/sa342_slipball_test.py.
Toni to check in DCS (v1.37):
- i: after the first load, Saved Games\DCS\Config\DCSCrewConfig.lua [SA342] has ballThreshold = 0.24 and
  ballThresholdRev = 1 (a value you set yourself, not 0.12, stays).
- j: Gazelle above 60 kt, a small slip (ball just off centre, about what made the call before): no "pedal please"
  call. About double that slip, held 2 s: "Right / Left pedal please, Boss"; DCSCrew.log / dcs.log "Copilot: ball
  +0.xxx (threshold 0.24, N s) at NNN kt TAS - right pedal". Send a few "ball raw" lines if it still feels too
  sensitive (or not enough).
- k: OH-6A the same flight: calls as before (threshold 0.12).
- Crew call settings on the Special page (Toni, 17 Dec: "make the 2 second hold check a variable ... default 4
  seconds"; "sometimes the turn xx for track calls are annoying"). One set for all aircraft (the page's global rows,
  like Units / Clock / Crew runs in), top-level config keys; an aircraft's own value in DCSCrewConfig.lua (e.g.
  ["OH-6A"] = { ballThresholdTime = 10 }) still wins for that aircraft. New row at the bottom of DCS Options >
  Special > DCSCrew (panel 974 x 680, was 650):
  - "Sideslip call sensitivity" drop-down Low (10 s) / Med (4 s) / High (2 s) = ballThresholdTime, default 4 (Med).
    The time the slip ball must stay off centre on one side before "Right / Left pedal please" (CREW_TEXT.SLIP.HOLD_S,
    a fixed 2 s since v1.13). A saved config without it gets 4 (SHARED_DEFAULTS). A value set by hand shows as the
    nearest step (>= 7 s Low, >= 3 s Med, else High) and is used as set (0.5 - 60 s).
  - "Sideslip calls off" check box = sideslipCalls false: the sideslip calls start off.
  - "Turn for track" drop-down 10 / 20 / 30 deg = turnForTrackDeg, default 10 deg - the value before (the fixed
    "> 10" in TURN_CUE.step), kept. Bearing to the nav target vs the ground track, beyond it "Turn left / right for
    track" (every 20 s, Nav Updates on, as before). By hand: 5 - 90 deg.
  - "Turn for track calls off" check box = turnForTrackCalls false: the turn cues start off.
  - Aircraft: OH-6A, UH-1H, Mi-8, Gazelle (SA342_CopilotAI.lua regenerated by tools/port_sa342_from_oh6.py; its
    0.24 / 6 deg thresholds kept) and the Mosquito navigator. The Mosquito's sideslip monitor is beta only (no ball,
    no hold): the sensitivity doesn't apply there, the off box does. Turn for track: all five.
  - Read when the crew script loads (mission start): the hook puts DCSCREW_CALLS = { slipOn, slipHold, turnOn,
    turnDeg } in front of the crew script (mission state and client world, same loader), the script logs "Copilot:
    sideslip calls on (ball held 4.0 s), turn cues on (10 deg)" ("Navigator: sideslip monitor on, turn cues on (10
    deg)"). A page change during a mission applies from the next mission (logged). In flight the existing crew
    menu / wheel items Settings > Sideslip Calls and Settings > Turn Cues switch them on and off (all five aircraft
    have both; nothing new in the menu).
  - Labels and drop-down items are literal strings (no gettext, v1.36). ASSUMED: the page shows the taller panel
    and the new combos / check boxes like the others (layout only checked offline).
  - The Gazelle item j above says "held 2 s": the hold is now 4 s by default.
  - Tests: common/calls_settings_test.py (new: loader + migration, each script's hold 2 / 4 / 10 s, 10 / 20 / 30 deg,
    off + menu on again), common/special_page_test.py section F, common/options_dlg_test.py,
    gazelle/sa342_slipball_test.py (a 12 s run widened to 15 s for the 4 s hold).
Toni to check in DCS (v1.37):
- l: DCS Options > Special > DCSCrew: the bottom row shows "Sideslip call sensitivity" [Med (4 s)], "Sideslip calls
  off" [ ], "Turn for track" [10 deg], "Turn for track calls off" [ ], nothing cut off or overlapping; the words
  exactly so (no translated / odd words as with "Bunker 1").
- m: OH-6A (or any helicopter) above 60 kt, hold a slip with the ball off centre: the pedal call comes only after
  about 4 s off centre (DCSCrew.log / dcs.log "ball ... (threshold 0.12, N s)", N >= 4). Set High, next mission: about
  2 s (as before v1.37); Low: about 10 s. dcs.log at mission start: "Copilot: sideslip calls on (ball held 2.0 s) ...".
- n: tick "Sideslip calls off", next mission: no pedal calls; Settings > Sideslip Calls (wheel): "Sideslip calls ...
  ON", calls come again. Mosquito: the same with its sideslip monitor.
- o: Turn for track 20 deg, next mission, Nav Updates on to a waypoint: no "Turn left / right for track" until the
  track is more than 20 deg off the bearing (10 deg before). Tick "Turn for track calls off": none at all;
  Settings > Turn Cues turns them on (and off again).
- p: Saved Games\DCS\Config\DCSCrewConfig.lua after the page: ballThresholdTime / sideslipCalls / turnForTrackDeg /
  turnForTrackCalls at the top level, as set.

## v1.38 (built 18 Dec; not tested in DCS)

- a: Add beacon sound automatically (Toni, 17 Dec). DCS Options > Special > DCSCrew, clock row: check box "Add beacon
  sound" (default ticked; config beaconSoundAuto). When the loaded mission has no beacon sound (findBeaconSound =
  false), the core copies Common\Tools\Y_morse_code.ogg into lfs.tempdir() .. "Mission\l10n\DEFAULT\" (where DCS
  unpacks the loaded mission; MOOSE uses the same folder) and gives the crew "l10n/DEFAULT/Y_morse_code.ogg". The .miz
  is not changed. SP and host only (not a multiplayer client). Log: "DF beacon: no beacon sound in the mission -
  added Y_morse_code.ogg to the loaded mission (...)", or "... - beacon sound not added" with the reason.
  ASSUMED: DCS's radioTransmission reads the sound from that temp folder, not only from inside the .miz. If the
  beacon is silent in DCS, fallback: the hook patches the .miz itself (as Add beacon sound.pyw does) when a mission
  is picked. Code: DCSCrew_core.lua autoBeaconSound(); SpecialDefs.lua D.BEACON_SND in D.CALLS;
  tools/make_options_dlg.py (x 795, y 354, w 160). Tests: huey/beacon_test.py section 11,
  common/special_page_test.py G, common/options_dlg_test.py.
  Check in DCS: a mission without Y_morse_code.ogg (e.g. a new one from the Mission Editor), DF350 mark: the morse
  is heard on the ADF at 350 kHz; DCSCrew.log has the "added Y_morse_code.ogg" line; the .miz file date unchanged.
  Untick the box: the old "No beacon sound in this mission" warning again.
- b: Gazelle wheel, Hover submenu (Toni, 17 Dec): Hover Control is now the first item - the top of the wheel and
  the item already highlighted when the Hover menu opens, so with the menu keys it is the next Select press after
  Hover. Order: Hover Control, Move Up, Move Down, Turn Left, Turn Right. tools/port_sa342_from_oh6.py (regenerated
  SA342_CopilotAI.lua), test/gazelle/sandbox_first_test.py. Check in DCS: wheel > Hover: Hover Control at 12 o'clock
  and highlighted; Select takes control at once.

- c: Route from the mission planner in a dynamic slot (Toni's MP log, 17 Dec: UH-1H, "unit not in the mission table
  (dynamic slot?): no route"). A dynamic-slot aircraft isn't in the mission table, so the route saved in the planner
  ("use on next spawn") is now read from the aircraft: Export.LoGetRoute() (world_point x / y = alt / z, speed_req).
  Crew (client world, Common\Client\ClientWorld.lua): mist.getGroupRoute(own group) falls back to it; log once
  "client: dynamic slot: route from the aircraft (Export.LoGetRoute): N waypoint(s)". Strip map
  (Common\StripMap\MissionRoute.lua R.exportGroup, StripMap.lua): same fallback; log "strip map: route read from the
  aircraft (Export.LoGetRoute, dynamic slot)". A unit in the mission table still uses the mission route.
  ASSUMED: LoGetRoute gives the planner route in the hook state on a client, for helicopters without an FMS; waypoint
  names are WP1..n (the aircraft's route has no names). Tests: common/client_sandbox_test.py 7,
  common/stripmap_any_test.py 3. Check in DCS: same server, planner route, spawn: DCSCrew.log has the two lines with
  the right number of waypoints; the copilot's Nav / turn cues and the strip map follow the planner route.

- d: The F10 map route tool's saved route as a further fallback (Toni, 17 Dec, his
  D:\Saved Games\DCS\Config\RouteToolPresets\Caucasus.lua: presets = { ["New route"] = { {x, y, alt, ETA, ...} } }).
  Order: mission table, then the aircraft's route (c), then <Saved Games>\Config\RouteToolPresets\<map>.lua
  (lfs.writedir(), any drive). All saved routes share that one file, in no fixed order (Toni's second file: "New
  route" + "Gel route"), so (Toni, 17 Dec, option 1): a route named exactly like the group / unit; else one whose name
  contains the aircraft type (e.g. "UH-1H Batumi"); else one containing "DCSCrew"; else the first by name. The log
  says which rule picked it. (A wheel choice list was declined as too confusing.) Leg speeds from the ETAs (the route tool's own, e.g. ~135 kt). Common\StripMap\MissionRoute.lua
  R.presetGroup (crew via Client.lua presetRoute, strip map via StripMap.lua). Logs: "client: dynamic slot: route from
  the F10 route tool's saved route "New route" (5 waypoints, 1 saved for Caucasus)" and "strip map: route read from
  the F10 route tool's saved route ...". Tests: client_sandbox_test.py 8, stripmap_any_test.py 3 (Toni's file as
  test/common/fixtures_route_presets_caucasus.lua). Check in DCS: dynamic slot; if the c line says 0 waypoints, the
  d line follows with the preset name and count; strip map and copilot follow it. Note: the preset is read as saved,
  so a route edited after spawning needs a slot change (or mission reload) to be picked up.

- e: Waypoint box (crew window and strip map): wrong-hemisphere hint (Toni, 17 Dec: typed N4150.0 W4150.1 on the
  Caucasus, got "no lat/long conversion on this map here"; E was meant). When typed lat/long doesn't convert or lands
  more than 1500 km from the aircraft (no own position: x or z beyond 3000 km), and swapping E/W, N/S or both lands
  on the map, the box says "W041°50.100' is off this map - did you mean E041°50.100'?" (the nearest swap; only the
  swapped half shown). Nothing is changed for you. Common\Waypoint\Waypoint.lua WP.hemisphereHint; tests:
  common/waypoint_box_test.py (v1.38 e). Check in DCS: Caucasus, type N4150.0 W4150.1, Check: the hint; with E: the
  point as before.

- f: Sandbox with the bridge is the default (Toni, 18 Dec: "Let's make Sandbox with bridge the default setting";
  Middle Way plan step 4). Crew runs in: Auto (and no setting) = Sandbox: client world in SP / host / MP client, the
  SP / host mission bridge where the mission answers (protected mission: Sandbox without it, as before). Mission
  scripting = the old Auto. Sandbox (explicit) unchanged. DCSCrew_core.lua RL.wantsSandbox: crewEnv() ~= "mission".
  Log: "<label>: Crew runs in: Auto (= Sandbox, v1.38) - crew runs in client/sandbox mode (single player), mission
  environment not used". The page labels are unchanged (Auto / Mission scripting / Sandbox).
  Tests: common/crew_env_test.py B (auto / not set -> Sandbox + bridge, all five aircraft), C3 now from Mission
  scripting. The older crew tests (env.py and the */crew_test.py, */crew_load_test.py stand-ins) set
  DCSCREW_DEFAULT_CREW_ENV = "mission" so they still cover the mission-scripting path; never set in DCS.
  Check in DCS: SP, Huey / Mi-8 / OH-6A / Mosquito with Crew runs in Auto: the log line above, "mission bridge: up",
  the "Sandbox mode - off here: captures" note once; F10 marks, flares, Divert Beacon, "We're hit" work; voices,
  wheel and strip map as in Sandbox. Then Mission scripting: crew in the mission state as before.


## v1.39 (built 18 Dec at Toni's "publish 1.39"; not tested in DCS)

Built in Claude (GitHub tlindschinger/dcs-crew, release "DCSCrew v1.39"). Items 1-5 below are DONE; notes after the list.


1. Remove Mission scripting mode (Toni, 18 Dec: "Having sandbox and mission scripting modes is confusing for new users").
   - The only mode is Sandbox WITH the bridge.
   - Remove the Crew runs in selector from the Special page.
   - Remove the mission-state crew path and every Mission scripting reference: code, log lines, README, Special page help.
   - The manual 1.0 must also drop the selector, the mode table and the autoexec.cfg dostring step, where they only serve Mission scripting.
   - Keep the protected-mission and MP client fallbacks (Sandbox without bridge, "not available" note once per mission).
   - A config value crewEnv="mission" left over from older versions is ignored, with one log line.
   - Tests: retire DCSCREW_DEFAULT_CREW_ENV and the mission-path crew tests; move the */crew_test.py checks onto the Sandbox path.
2. Clear autoexec.cfg message for the bridge (Toni, 18 Dec).
   - Today a blocked "mission" probe is logged as "protected mission?" even when autoexec.cfg lacks the line.
   - Tell the two cases apart: a missing net.allow_dostring_in("mission") or ("server") line versus a protected mission.
     ASSUMED: compare the error text; confirm against Toni's dcs.log for both cases.
   - New log line naming the missing autoexec.cfg line(s), plus one on-screen note per mission:
     "DCSCrew: add net.allow_dostring_in("server") and ("mission") to Saved Games\DCS\Config\autoexec.cfg for map marks, flares, DF beacons and hit calls."
   - README and Special page help: the two lines are required; drop "export".
3. autoexec.cfg setup .bat in the zip (Toni, 18 Dec; no Special page button).
   - Finds Saved Games\DCS (and DCS.openbeta) via the Windows Saved Games known folder, so it works with other drives.
   - Creates Config\autoexec.cfg if missing; backs up an existing one as autoexec.cfg.bak.
   - Appends net.allow_dostring_in("server") and ("mission") only if absent; keeps other lines; safe to run twice.
   - Shows what changed, reminds to restart DCS, waits for a key. README and manual install step point to it.
4. Gazelle Viviane heading probe (Toni, 18 Dec), log only, no crew action.
   - Find the TV indicator in list_indication(n), then log its text once per second for 2 min after the Viviane is switched on, plus each change.
     Look for W_hgisement / B_hgisement (relative bearing, e.g. "D045") and W_caz / B_caz.
   - The indicator id is unknown, so scan 0..20 once and log which id holds the TV strings.
   - Log prefix "Gazelle: viviane probe:". Sandbox only; off on other aircraft.
   - Check in DCS: switch the Viviane on, slew the sight left and right, switch between the advanced and normal pages, then send dcs.log.
   - Later, if readable: a "Follow Viviane" item in Hover (yaw toward the sight bearing, ±5° dead band, limited rate, stops on other Hover items, the Control menu, or a lost reading).
5. Gazelle main menu Hover = request control at once (Toni, 18 Dec).
   - Selecting Hover in the main menu does what Hover Control does (the same transfer-of-control request and gates:
     6 kt / 200 fpm; "Boss, I have control. Hands off the controls please.") and opens the Hover page in the same step.
   - If the copilot already has hover control: just open the page, no new request.
   - If outside the gates: the usual refusal call; the page still opens.
   - Hover Control stays as the first item on the Hover page (re-request after a refusal or a handback).
   - Handing back stays on the Control menu only.
   - Check in DCS: Hover from the main menu in a steady hover (request + page), while drifting > 6 kt (refusal + page), and again while already holding (page only).

Done (18 Dec, not tested in DCS):
- 1: RL.crewEnv / RL.wantsSandbox (DCSCrew_core.lua): Sandbox for every profile; crewRunsIn = "mission" in the config ->
  "Crew runs in: Mission scripting (DCSCrewConfig.lua, older version) ignored - v1.39 has Sandbox mode only" once per mission.
  Selector removed from SpecialDefs.lua, SpecialPage.lua, optionsDb.lua and tools/make_options_dlg.py (options.dlg /
  optionsData.lua regenerated). Log line now "<label>: crew runs in client/sandbox mode (<where>), mission environment
  not used"; note text "DCSCrew: Sandbox mode - the <crew> runs on this PC. Not available here: ...".
  NOT DONE (Toni, 18 Dec: publish now, migrate later): the mission-state load path stays in the core, reachable only
  through the test-only global DCSCREW_DEFAULT_CREW_ENV = "mission" (never set in DCS). See "v1.40 candidates".
  The manual drafts were not changed (draft2 already describes v1.39).
- 2: MissionBridge.lua reads autoexec.cfg (ctx.autoexecPath = lfs.writedir() .. Config\autoexec.cfg) when the mission
  probe or the agent fails: a missing line -> reason "autoexec" (log names the line(s) and the .bat), else "protected"
  as before. Client.lua shows Toni's note once per mission. This replaces the ASSUMED error-text comparison.
- 3: Mods\Services\DCSCrew\Set up autoexec.cfg for DCSCrew.bat (cmd + embedded PowerShell; shell:SavedGames, then the
  registry known folder, then %USERPROFILE%\Saved Games; .bak, .bak1 ... if taken; UTF-8 without BOM). Not run here
  (no Windows): static checks in test/common/layout_test.py only.
- 4: Aircraft\SA342\Nav\SA342Viviane.lua v0.01, loaded by the SA342 profile; config vivianeIndication (fix the id),
  vivianeProbe = false (off). test/gazelle/sa342_viviane_test.py.
- 5: core menuPress calls I.onSubmenu(name, top) when a submenu opens (in a mission, not stood down); SA342 profile:
  top-level "Hover" -> hoverRequest("request") (engaged: page only; else Hover Control's request).
  test/gazelle/sandbox_first_test.py section 5 updated (main menu Hover now takes control by itself).
- Tests: full suite 148 files, all pass.

Check in DCS (v1.39):
1. SP, Huey / Mi-8 / OH-6A / Mosquito: DCSCrew.log "<aircraft>: crew runs in client/sandbox mode (single player)" and
   "mission bridge: up"; DCS Options > Special > DCSCrew has no "Crew runs in" drop-down; Add beacon sound still on the clock row.
2. Remove the mission line from autoexec.cfg (keep a copy), restart DCS, start a mission: the on-screen
   "DCSCrew: add net.allow_dostring_in("mission") ..." note once; dcs.log / DCSCrew.log name the line, no "protected mission?".
3. Run "Set up autoexec.cfg for DCSCrew.bat": it names your Saved Games folder, backs up autoexec.cfg, adds the missing
   line; run it again: "already has both lines". Restart DCS: "mission bridge: up" again.
4. Gazelle, Viviane on, slew left and right, switch advanced / normal pages, then send the "Gazelle: viviane probe:" lines.
5. Gazelle: Hover from the main menu in a steady hover (control taken + Hover page), while drifting > 6 kt (refusal +
   page), and again while the copilot holds (page only). Note: Hover then Hover Control now hands control straight back.

## v1.40 candidates

1. Move the remaining crew tests onto the Sandbox path (Toni, 18 Dec: "publish now, migrate later").
   - 65 test files still run the crew scripts in env.py's stand-in mission state through DCSCREW_DEFAULT_CREW_ENV =
     "mission": test/common (atc_vectors, calls_settings, client_sandbox, crew_off, dispatch, mission_stop, navkeys,
     oldhook, other_aircraft, paths, protected_mission, reload, sounds, stripmap_any, units, waypoint_box,
     window_layout), mosquito (14), huey (11), mi8 (11), oh6 (12).
   - Batches: test/common first, then one aircraft at a time; push each batch when it passes.
   - When all are moved: remove DCSCREW_DEFAULT_CREW_ENV and the mission-state crew load path from DCSCrew_core.lua.

## Shelved, low priority (Toni, 17 Dec)

- Joystick buttons for DCSCrew keys: the strip map helper would read the buttons (Windows game-controller interface)
  and pass the presses to DCSCrew; Special page key boxes would take "JOY2 BTN7" with a button capture; a heartbeat
  check would restart the helper in flight. Until then: map buttons to the key combos with the stick's software,
  Joystick Gremlin or VoiceAttack.
