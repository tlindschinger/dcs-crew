DCSCrew v1.45 - AI crews for DCS World: Mosquito navigator, UH-1H, Mi-8, OH-6A and Gazelle copilot
==================================================================================================
One mod that replaces MosquitoCrew v0.44 and HueyCrew v0.02. One hook with a
shared core; each aircraft has a profile with its own crew script, modules and
sounds. The behaviour in each aircraft is the same as in the old mod.
Not yet tested in DCS (the offline tests in the repository pass).

## v1.60 (built 1 Jan)

- The manual comes in the download as a PDF: DCSCrew\DCSCrew_Manual.pdf (Saved Games\DCS\DCSCrew\ after installing). A fresh PDF is made from the Word manual in every build (tools/make_manual_pdf.sh).

## v1.59 (built 31 Dec; not yet tested in DCS)

- The download has a third folder, DCSCrew\Maps, for strip-map MBTiles files: copy DCSCrew, Mods and Scripts into Saved Games\DCS. DCSCrew also makes Saved Games\DCS\DCSCrew\Maps when DCS starts (before, only with the first strip map).

## v1.58 (built 31 Dec; not yet tested in DCS)

- Windows Defender: the two .bat files no longer use PowerShell (Defender removed the download as a trojan). "Set up autoexec.cfg for DCSCrew.bat" now runs Common\Tools\setup_autoexec.py with the Python that comes with DCSCrew (same job: backup, adds only what is missing; without Python it shows the lines to add). "Install Python for DCSCrew.bat" installs with winget, or opens the python.org download page.
- F10 point key: default Alt+V. Set it empty on the Special page to turn it off.
- Strip map Divert / Request vectors list: clicks were sometimes missed or needed several tries; the list no longer redraws while it is open.
- README: a description of the mod for GitHub; the version history is in CHANGELOG.md.
- Manual: Toni's edits; Alt+V.

## v1.57 (built 30 Dec; not yet tested in DCS)

- Mosquito: engine failure call - an engine dropping below 500 RPM in flight: "Left / Right engine failure. Emergency procedures, boss." (George), and the oil pressure call when the oil goes as the engine stops. The stop is logged with the engine's readings.
- Strip map routes: your unit's route in the mission first; a dynamic slot, or a mission group with no route, uses the route saved as "New route".
- Manual: route order.

## v1.56 (built 30 Dec; not yet tested in DCS)

- Default keys: crew window / wheel Ctrl+V (as Jester, George and Petrovich), strip map Ctrl+Shift+V. Keys you have already set stay.
- Strip map: on Automatic, a map with no tile file covering the route now uses DCS charts for route and diversion maps alike (e.g. South Atlantic).
- Strip map Options: DCS charts and Terrain relief can be chosen in the map list.
- Strip map route from the F10 route tool: only the route saved as "New route" is used. Make it in the planner on the slot selection page before you spawn.
- Voices: quiet clips levelled (Mi-8 Copilot "1", "2", "4", "fourteen", "mile"; some shared, UH-1H, OH-6A and Gazelle clips).
- Manual: new keys, route on spawn, DCS charts / Terrain relief in the strip map Options.

## v1.55 (built 27 Dec; not yet tested in DCS)

- Radar vectors: a ship or carrier contact is never chosen by distance. It is the ship the call names, else the ship chosen in Refold/Divert; when you call first, the first ship you pick afterwards in Refold/Divert or Request vectors becomes the contact, and another ship in the fleet is not taken after that.
- Strip map: the ATC label shows the state from your call, e.g. "ATC contact: Naval-1-1 (inbound)", or "ATC contact: ship (inbound) - pick it in Refold/Divert" while no ship is chosen yet.
- (v1.54 was built but not released: DCS charts map type, ship ATC contacts, the radio log, Refold/Divert - all included here.)

## v1.54 (built 27 Dec; not yet tested in DCS)

- Strip map: new map type "DCS charts" (Special page, each map's tile list). The maps come from the map's own raster charts in its RasterCharts folder, the same artwork as the F10 map in Map mode (checked on Normandy, Caucasus and Nevada), so no tile file has to be made. On Automatic, a map with no tile file covering the route uses the charts, then the relief map.
- Strip map: the Divert / Refold Map button is now "Refold/Divert" (asks the crew to divert in crew aircraft, draws the strip map to a field in single-pilot aircraft).
- Radar vectors: an inbound call to a ship with a helideck now counts as an ATC contact (the call names no station; it is taken as the ship chosen in the Refold/Divert list, else the nearest ship).
- DCSCrew.log lists every radio message ("radio: ...") for checking ATC contacts.
- Manual: DCS charts, Refold/Divert.

## v1.53 (built 27 Dec; not yet tested in DCS)

- Strip map: new map type "Terrain relief" (Special page, each map's tile list, and the in-game map pick). It is drawn from DCS's own terrain along the route: height colours, hill shading, contour lines (every 25-500 m depending on the ground, every fifth darker), sea, lakes and rivers, airfields with their runways and town names. Used by itself when no tile file covers the map. The terrain is read for a few seconds when the maps are built, then kept.
- Strip map: the Divert button is now "Refold Map" (same function).
- Manual: the relief map, Refold Map.

## v1.52 (built 27 Dec; not yet tested in DCS)

- Mosquito: "Tuning the T eleven fifty-four, stand by" and "the T1154 is warming up" are no longer dropped when they come during the R1155 read-back (Both radios); the radio lines may now wait up to 30 s in the voice queue.
- Mosquito: no overboost call at take-off (+18 lb); the call now comes above +18.75 lb.
- Terrain probe for a possible strip map fallback: once per DCS session, "terrain probe:" lines in DCSCrew.log (terrain functions, sample heights / surface types, timing).

## v1.51 (built 26 Dec; not yet tested in DCS)

- All crew voices louder: Ryan (Gazelle), George (Mosquito), Alexey and Lev (Mi-8), about 4-5 dB. Turn them down with the crew volume option if needed.
- Mosquito: past the target, with the strip map on Following, the bomb run ends when the map turns to the next leg - the navigator steers to the next route waypoint, closes the bomb doors, and Nav Updates go back to what they were before Bomb Run.
- Mosquito: "Bombs away" when the bombs have really gone - the mod watches the bomb count (works with or without the mission bridge), once per stick.
- Mosquito: George's engine limit calls, per engine - coolant and oil temperature high / over limit, oil pressure low (zero: once), overspeed, overboost, five minutes at combat power. Limits from the FB VI Pilot's Notes (Merlin 25).
- Mosquito: "Tuning the R eleven fifty-five, stand by." when an R1155 tuning starts; new take of the T1154 line and of "Bombs away".
- Manual: the past-the-target change, "Bombs away", the engine limit calls.

## v1.50 (built 25 Dec; not yet tested in DCS)

- Mosquito bomb run: the corrections are now one call every 10 s that covers speed, altitude and track in turn ("On speed. On altitude. Come left nine degrees."), then a pause - each is called every 10 s (in v1.48/1.49 the track call came only every 24 s). Still quiet in the last 10 s before release.
- Manual: bomb run step 3.

## v1.49 (built 23 Dec; not yet tested in DCS)

- Mosquito bomb impact: one report per stick instead of a line per bomb - the mean of the bombs' distances from the target, and on average how far long / short and left / right ("(3 of 4 seen)" if one was lost). George says "Looks like we hit about <n> metres from the target" (rounded to 10 m), "Looks like a direct hit!" under 5 m, or "Looks like we missed by over a kilometre."
- Mosquito T1154: when a tuning starts (it moves you to the navigator's seat for a while - DCS takes the set's controls only from there), George says "Tuning the T eleven fifty-four, stand by."
- Mosquito: the "Bombardier:" text lines now read "Navigator:".
- Show/Hide Stopwatch key (Special page, all aircraft, default none): does what the strip map's Show/Hide Stopwatch button does.
- Manual: the stick impact report, the Show/Hide Stopwatch key.

## v1.48 (built 23 Dec; not yet tested in DCS)

- Mosquito bomb run: the navigator now calls the track as well, in George's voice: "On target" within 2°, "Come slightly left / right" at 3° to 5°, "Come left / right <n> degrees" beyond. One call every 8 s, speed, altitude and track in turn (each every 24 s). All calls stop 10 s before release so the drop call is clear. "Turn left / right for track" is quiet during the run.
- Strip map: with Auto strip map on, a marker (e.g. an Mi-8 "lz" marker) picked as the first target of the mission now gets its map at once; before, only Divert built it.
- Crew window: while a frequency or reference-altitude entry is open, the wheel's Back button reads "Cancel Entry"; it (or the Back key) closes the entry and unlocks the keyboard.
- Mi-8: the copilot's pedal calls retaken ("Left / Right pedal please, Commander.").
- Manual: the bomb-run track calls, Cancel Entry, new screenshots (Figures 10, 19 and 20).

## v1.47 (built 23 Dec; not yet tested in DCS)

- New crew voices, made with ElevenLabs:
  - Gazelle copilot: Ryan (Yorkshire), 148 clips. He has his own numbers, bandit calls and radio read-back.
  - Mi-8: copilot Alexey and flight engineer Lev, both with a Russian accent.
  - The UH-1H and OH-6A keep their voices; the ATC controller is unchanged.
- Special page: a Balkans row in the map list, ready for its release in 2027. With 14 or fewer maps installed the page looks as before.
- Strip maps: a separate download, the maps-1 release (12 maps); see the manual, 5.1.4 and Appendix D.1.
- Manual: new screenshots (Special page, hover menu); the map list and an OpenTopoMap credit for the two Topo maps; the licence line about maps removed; ElevenLabs credits for the new voices.

## v1.46 (built 22 Dec; not yet tested in DCS)

- Strip map: a dashed red turn arrow from the end waypoint toward the next leg shows which way the turn goes after the waypoint. About 2 cm long at any map scale, on the window and the kneeboard pages; none on the last leg or a diversion map. On a right turn the waypoint's label moves to the left. Shows after a Rebuild or a new route.
- Gazelle hover: Move Left / Move Right are refused while the new hover point would be more than 8 m from the helicopter ("Wait for me to get stabilized first"). Two presses in a row (20 ft) go through; wait for him to settle before more. Several quick presses had put the point out of limits and he handed back.
- DCSCrew icon 10 % smaller, so its tile matches the other modules in the DCS list.
- Manual: new screenshots with "Nearest" (Gazelle full and wheel-only window, Mosquito, UH-1H, Mi-8 and OH-6A top menus); Follow tip (get established on the route first); turn arrow; hover move limit.

## v1.45 (built 20 Dec; not yet tested in DCS)

- Mosquito: Stop Bomb Run now really closes the bomb doors. The doors lever is a rocker that moves one notch per push, so the crew pushes it twice (with releases) both to open and to close; one push only reached neutral.
- Strip map: the Follow button reads "Following" while following; click it again to stop.
- Wheel menu: "Divert" is now called "Nearest" (its items are unchanged).
- Gazelle hover, from Toni's v1.44 log (two hand-backs in ordinary air): the copilot may move the cyclic further (authority 0.35, was 0.20), bank or pitch up to 15 deg to hold the spot (was 12), and hands back only at 30 deg bank / 25 deg pitch (was 20 / 18). The oscillation guard waits for a real growing swing (4 deg, growing 35 % each time; hands back at 25 deg), and at the stick limit the error must grow by 2 deg or 3 m before he hands back.
- Mosquito: a new Navigator voice, "George" (ElevenLabs), 132 clips including his own numbers, bandit calls and unit words. The drop cues land on the release mark: "Prepare to drop ... steady ... steady ... drop now!" and, late, "Now. Now. Now." (release on the last "now").
- Mosquito: Bomb Run pressed again (stop) closes the bomb doors and releases the target as the steering point: BRG/RNG stop and the AUTO TARGET mark is removed.
- Strip map Follow (crew aircraft): when you fly past the waypoint and the page turns to the next leg, that leg's end waypoint also becomes the crew's DCT Waypoint, so the steering cues follow the page. The page only turns after you have been seen on the current leg, so picking a waypoint you are already past doesn't skip ahead.
- DCSCrew icon (headset and "CREW" on a map) in the DCS main menu and on the Special page.
- Manual: CAUTION - maximum demonstrated crosswind for the Copilot's hover is 15 kt; hover hand-back limits 30 / 25 deg; head select works with any head tracking (TrackIR, OpenTrack, VR); bomb run step 6 (stop) and the new drop calls; ElevenLabs credited for George.

## v1.44 (built 20 Dec; not yet tested in DCS)

- Gazelle hover in a crosswind: the copilot may now bank or pitch up to 12 deg (was 6) to hold the point, and the wind trim may use all of it. In Toni's v1.43 test a 15 kt wind from 3 o'clock needed more than 6 deg, the Gazelle drifted 15 m and he handed back. The pitch hand-back limit is 18 deg (was 15) so a hard correction doesn't trip it.
- Gazelle Hover menu: Move Left / Move Right move the hover point 10 ft sideways (heading and height stay; Follow stays on). "Moving left." / "Moving right." after the last click, as for Move Up and Turn.
- Strip map Follow in the crew aircraft: the page now turns to the next leg as you fly past the waypoint, and keeps turning down the route by your position, as in aircraft without a crew (it used to stay on the leg to the DCT Waypoint choice). Follow still starts on the leg to the crew's target, and Prev / Next Leg still set the DCT Waypoint.
- Head select stays on through submenus: selecting an item restarts its 20 s; the head key again, closing the wheel or 20 s with no selection ends it. After a selection, turn toward another slice to highlight it.
- Gazelle sideslip ball threshold 0.4 (was 0.24); a saved 0.12 or 0.24 moves to 0.4 once, any other value is kept.
- Manual: Move Left / Right, the 18 deg pitch hand-back, strip map Follow, head select through submenus.

## v1.43 (built 19 Dec; not yet tested in DCS)

- Gazelle: "Follow Viviane" (SA342M) / "Follow Athos" (SA342L) in the Hover menu, while the copilot holds the hover. He turns the ADI source selector to CAM and turns the Gazelle onto the sight line from the ADI's vertical bar: more than 3 deg off at the hover turn rate, inside 3 deg he centres the bar and holds it. Slew the sight and he follows. Select it again, Turn Left / Right or hand back to stop; the selector goes back where you had it. Not in the Mistral or the Minigun. The Viviane / Athos probe is now off (config vivianeProbe = true turns it on).
- Head select for the wheel (TrackIR / VR): new Special page key "Head select key" (default none). Press it, the wheel opens and the present view is the centre; turn the head 5-45 deg toward a slice (up = top slice, right = 3 o'clock), it highlights; Select runs it. The key again, another menu key or 20 s ends it; snap views and jumps are ignored. The head log is off now (config headLog = true).
- "Wheel Menu locks key presses" locks no key unless it can lock exactly the four menu keys; until then it logs DCS's key list once so they can be found. (v1.42 found none and locked nothing.)
- Aircraft spotting: no error when the own aircraft has no position yet (Sandbox world).
- Tests: the offline tests run on the Sandbox path by default, as in DCS (batch 1); the rest still use the old stand-in mission path and move in later batches.
- Manual: UH-1H, Mi-8 and OH-6A wheel screenshots, fuel state, LZ brief and nav update pictures; Follow Viviane / Athos; head select.

## v1.42 (built 19 Dec; not yet tested in DCS)

- Menu wheel: every part of a slice now takes the mouse, also near the middle circle and at the rim (the invisible squares now sit above the wheel picture, smaller and reaching into the hub and over the rim). Pointing at a slice selects it and the selection stays when the mouse moves off; the menu keys carry on from there.
- "Wheel Menu locks key presses" now blocks only the four menu keys while the wheel is open; every other key still reaches DCS. DCS blocks a whole key, so a menu key with a modifier (e.g. Shift+W) blocks plain W too while the wheel is open.
- Head tracking probe, log only: while the wheel shows, DCSCrew.log gives once a second where the view points compared with the nose ("head: view 30.0 deg right, 10.0 deg down of the nose"). For choosing wheel slices by head later. Config headLog = false turns it off.
- Manual: the OH-6A ADF caution says its ADF homes only on beacons that are part of the DCS map, not mission or DF-mark beacons; Wheel Menu locks key presses entry updated.

## v1.41 (built 19 Dec; not yet tested in DCS)

- Menu wheel: the whole slice takes the mouse - pointing anywhere in a slice highlights it, a click runs it (was only over the slice's text). Invisible squares cover the wheel; the text and the middle button are unchanged.
- DCS Options > Special > DCSCrew: new check box "Wheel Menu locks key presses" (default unticked). Ticked, the menu keys (and every other key) go only to DCSCrew while the wheel is open, so a wheel key can't also work a cockpit control (e.g. D in the Gazelle). Applies at once.
- Strip map helper v0.36: the helper (Python) stops within about 5 seconds when DCS closes, instead of 15 minutes later. Started by hand before DCS: still the 15-minute rule. Check whether the leftover cmd window closes with it.
- Gazelle probe v0.03, log only: logs the ADI bars (118 / 119), the ADI source selector (218), the sight control stick (594 / 595) by name with every change; ignores the microphone lamps; keeps logging after the first 2 minutes; a second Gazelle in the same mission is noticed. For Follow Viviane / Athos.
- Manual: Wheel Menu locks key presses (4.5.2, 4.2.2).

## v1.40 (built 19 Dec; not yet tested in DCS)

- autoexec.cfg (fixes v1.39): since DCS 2.9.18 the entries are lists. DCSCrew needs only "userhooks" in net.allow_unsafe_api and "server" in net.allow_dostring_in; "mission" is not needed. The mission bridge now works in protected missions too (Toni's test), so only a multiplayer client runs without it. When the bridge can't start, the log and the on-screen note name what autoexec.cfg lacks. "Set up autoexec.cfg for DCSCrew.bat" is rewritten for the list format: it adds only what is missing with table.insert at the end, keeps your own entries, backs up first and is safe to run twice. Do not run the v1.39 .bat.
- DCS Options > Special > DCSCrew: the check boxes now save (Crew on, Add beacon sound, Sideslip calls off, Turn for track calls off). They were named "CheckBox" where DCS wants "Checkbox", so an untick was never saved.
- Special page values are the default at each mission start. When DCS can't write an in-game change back to the page (no setPlugin), the page value comes back at the next mission start; the in-game change lasts for that flight. Fixes the stopwatch showing at spawn with Clock: Hidden.
- Special page: the "Autopilot" key column is now "Control" (it hands control to or takes it from the copilot or navigator). Log lines say "control" too. Saved keys still apply.
- DF marks on MHz and FM for homing radios (helicopters): DF350 = 350 kHz, DF251.0MHz = 251.0 MHz AM, DF30.30 or DF30.30FM = 30.30 MHz FM (30.00-75.00 with no unit is MHz FM). Mosquito: the FM suffix only. ADF to DF Mark tunes kHz beacons only; tune a MHz / FM beacon with the Radio menu.
- Gazelle: voice calls for the T4 and NG limits ("T4 high", "NG high").
- Menu wheel: the mouse over a wedge highlights it as the keys do (gold wedge, white text); moving off goes back to the key selection. The label no longer disappears under the mouse.
- Helicopters: the LZ brief comes when you select the LZ (DCT Marker, a waypoint, Direct to), not when you place the mark, so it no longer plays twice.
- OH-6A: the RefAlt "drum rollover" correction is logged once while it lasts (was twice a second in a hover), and the altimeter drum model is also learned at x150-x300 and x700-x850 ft.
- Gazelle probe v0.02, log only ("Gazelle: viviane probe:"): which indicator readers work, the indicator ids with text every 30 s for 3 minutes, any indicator that changes, and the cockpit arguments that move (once a second, 2 minutes from the first change; gauges that move on their own are left out). SA342M = Viviane, SA342L = Athos. For a later "Follow Viviane" / "Follow Athos" item on the Hover page.

## v1.39 (built 18 Dec; not yet tested in DCS)

- One crew mode: Sandbox with the mission bridge. The "Crew runs in" drop-down is gone from DCS Options > Special > DCSCrew. The crew runs in the client sandbox in single player, as host and as a multiplayer client; in single player and as host the bridge adds F10 marks, flares, DF beacons, hit and gunfire calls. A protected mission or a multiplayer client still runs without the bridge, with the "not available" note once per mission. A crewRunsIn = "mission" left in DCSCrewConfig.lua by an older version is ignored (one log line). DCSCrew.log: "<aircraft>: crew runs in client/sandbox mode (...)".
- autoexec.cfg: when the mission bridge can't start, DCSCrew now reads Saved Games\DCS\Config\autoexec.cfg to tell a missing line from a protected mission. A missing line is named in DCSCrew.log ("autoexec.cfg has no net.allow_dostring_in(\"mission\") line ...") and on screen once per mission: "DCSCrew: add net.allow_dostring_in("server") and ("mission") to Saved Games\DCS\Config\autoexec.cfg for map marks, flares, DF beacons and hit calls." With both lines there it is still logged as a protected mission.
- "Set up autoexec.cfg for DCSCrew.bat" in Mods\Services\DCSCrew: finds your Saved Games folder (also on another drive) and DCS / DCS.openbeta, creates Config\autoexec.cfg if missing or backs up an existing one as autoexec.cfg.bak, adds only the missing server / mission lines, keeps everything else, and is safe to run twice. Restart DCS afterwards.
- Gazelle: Hover in the main menu now requests control at once, as Hover Control does (same 6 kt / 200 fpm gates and calls), and opens the Hover page in the same step. If the copilot already has control, the page just opens. Outside the gates you get the refusal call and the page still opens. Hover Control stays first on the Hover page to request again, or to hand back.
- Gazelle Viviane heading probe, log only: DCSCrew.log lines "Gazelle: viviane probe: ..." find the Viviane TV display in list_indication(0..20) and log its text once a second for 2 minutes after the Viviane comes on, plus each change. No crew action.

## v1.38 (built 18 Dec; not yet tested in DCS)

- DF beacon sound without the Python tool: DCS Options > Special > DCSCrew has "Add beacon sound" (ticked by default, beside Crew runs in). When a mission has no beacon sound, DCSCrew adds Y_morse_code.ogg to the loaded mission as it starts (single player and host), so DF beacons are heard. The .miz file itself is not changed. DCSCrew.log says whether it worked. "Add beacon sound.pyw" is still there as a fallback.
- Gazelle: in the wheel's Hover menu, Hover Control is now the first item, at the top of the wheel and already highlighted, so one Select after Hover takes control.
- Multiplayer dynamic slots: the route you save in the mission planner before spawning is now read from the aircraft, so the crew and the strip map use it. Before, a dynamic-slot aircraft had no route. If the aircraft has none, the route saved with the F10 map route tool (Saved Games\DCS\Config\RouteToolPresets\<map>.lua) is used. With several saved routes, name the one you want with the aircraft type (e.g. "UH-1H Batumi") or "DCSCrew"; otherwise the first by name is used.
- Waypoint box: typing W for E (or S for N) gives a hint such as "W041°50.100' is off this map - did you mean E041°50.100'?" instead of "no lat/long conversion".
- Crew runs in: Auto (the default) now means Sandbox with the single-player mission bridge. The crew runs in the client sandbox in single player, as host and as a multiplayer client alike; in single player and as host the bridge adds F10 marks, flares, DF beacons, hit and gunfire calls. A protected mission still runs in the sandbox without the bridge. "Mission scripting" on the Special page keeps the old way (crew in the mission environment). The "Sandbox mode - not available here" note shows once per mission. DCSCrew.log: "<aircraft>: Crew runs in: Auto (= Sandbox, v1.38) - crew runs in client/sandbox mode (...)".

## v1.37 (built 17 Dec; not yet tested in DCS)
- Crew call settings on DCS Options > Special > DCSCrew (all aircraft, from
  the next mission):
  Sideslip call sensitivity: Low (10 s) / Med (4 s, default) / High (2 s) -
  how long the slip ball must stay off centre before a pedal call (it was
  always 2 s). Config: ballThresholdTime.
  Sideslip calls off: the calls start off.
  Turn for track: 10 / 20 / 30 deg (default 10, as before) - how far the track
  may be off the bearing before "Turn left / right for track". Config:
  turnForTrackDeg.
  Turn for track calls off: those start off.
  In flight the wheel's Settings > Sideslip Calls and Settings > Turn Cues
  switch them on and off. The Mosquito navigator's sideslip monitor has no
  hold time: only the off box applies there.

## v1.36 (built 16 Dec; not yet tested in DCS)
- Special page "Crew runs in" shows Auto / Mission scripting / Sandbox again
  (v1.35: DCS's dictionary turned "Sandbox" into "Bunker 1"). The page labels
  are plain English now, not run through DCS's translation.
- Gazelle: the mission bridge starts for any sandbox run in single player or
  as host (sandbox-first in Auto too, not only Special page Sandbox): F10
  marks (TGT / LZ / DF), Divert Beacon, ADF to DF Mark, Signal Flares, "We're
  hit" / "Taking fire". No bridge on an MP client or in a protected mission
  (the items say "not available"). DCSCrew.log: "mission bridge: up (...)" or
  "mission bridge: not started - <why>"; the load line says sandbox-first.

## Middle Way release 2 (not yet tested in DCS)
- Single-player mission bridge (Common\Client\MissionBridge.lua, hook side;
  MissionBridgeAgent.lua, mission side, sent once per mission through the
  'server' state). Sandbox mode in single player / as host only: F10 marks
  (DCT / IP / TGT / LZ / PZ / HOME / DF<freq> marks read again, the crew's
  Nearest / AUTO TARGET marks drawn), Signal Flares and DF beacons (point
  transmitters, no truck) work again. The crew stays in the client sandbox.
- The agent runs only marks / flares / transmitters and forwards shot (1),
  hit (2), shooting start (23) and mark (25-27) events, units as name, side,
  position (Toni, 16 Dec). So "We're hit", "Taking fire" and the Mosquito's
  bomb impact reports work too: the agent keeps the bomb and the navigator
  asks its position through the bridge until it lands. With the bridge up
  the client world's "missile closing" stand-in shot event is off.
- No bridge in a protected mission, on an MP client or for the Gazelle:
  those items stay "not available" (release 1).
- The note lists only what is really lost (profile sandboxLosses entries
  with bridge = true are left out while the bridge is up): captures, and
  threat calls with object export off. Crew texts in the DCSCrew message
  box (none in the DCS message area) are no longer listed as a loss.
- Status > Damage removed for every aircraft, in every mode. No F10 radio
  menu (gone since v1.28): the crew window / wheel are the only menus.
  "We're hit" stays.

## Middle Way release 1 (not yet tested in DCS)
- DCS Options > Special > DCSCrew: "Crew runs in" Auto / Mission scripting /
  Sandbox (all aircraft; config crewRunsIn; read at mission start, a change
  applies from the next mission).
  - Auto (default) = as before. Mission scripting = the same in release 1.
  - Sandbox: the crew runs in the client sandbox (Common\Client) in single
    player and as host too, like the Gazelle. One log line says so. The
    Gazelle is always Sandbox.
- Not available in Sandbox (release 2: marks, flares, DF beacons come back
  through the mission bridge, not in a protected mission), shown once
  in the crew window status line and the message box, listed in the log:
  - all four (Mosquito, UH-1H, Mi-8, OH-6A): F10 marks as targets (DCT Marker,
    DF<freq> marks, the crew's Nearest / AUTO TARGET marks; LZ Brief only for
    waypoints); DF beacons (Divert Beacon, R1155 / ADF to DF Mark; R1155 /
    ADF to Beacon tunes the nearest map NDB); Signal Flares; "We're hit"
    (release 2: Status > Damage gone in every mode); "Taking fire" for gunfire / AAA / hits (missiles are
    still called with object export on); airfield captures during the
    mission. (Crew texts in the DCSCrew message box: not listed since 16 Dec.)
  - Mosquito: bomb impact reports.
  - Object export off in the mission: missile / threat calls and moving
    ships are added to the note; aircraft export off: the note says so
    (the crew can't start until it comes on).
- Each of these menu items answers "... not available in Sandbox mode"
  (on an MP client: "... not available on a multiplayer client"):
  Signal Flares, Divert Beacon, DF Mark, DCT Marker >
  No F10 marks, LZ Brief (no LZ waypoint), the divert (no Nearest mark);
  Mosquito: after "Bombs away!" (impact reports), AUTO TARGET mark.
- Profile field sandboxLosses = { { short =, text = }, ... } (the list above).

## v1.32 (not yet tested in DCS)
- Gazelle hover hold, after Toni's v1.31 test (engage 1: the probe took
  the cyclic's 0.09 trim offset for a mirrored axis and left a bogus roll
  base - 22 deg of bank, a 30 m slide; engage 2 reused the mirror).
  Tuned offline only:
  - No mirror switch, no slope learning: fixed slopes from the v1.30 log;
    at engage only each axis's offset is found (the last good one of this
    flight is the first guess, a failed engage keeps nothing); the log
    lists the offsets.
  - Checks: a small step must move the arg the expected way and the offset
    must stay within 0.35; if not he declines with the reason and first
    puts every control back exactly where you had it.
  - Early exits: in the first 3 s, more than 8 deg from the engage
    attitude or a roll / pitch rate over 15 deg/s; at any time, a cyclic
    axis at his control limit for over 1 s while it keeps going away.
  - Exits bank 20 deg (was 30), pitch 15 (25), 15 m off the spot (30).
  - Roll gains 0.006 / 0.003 / 0.012, pitch 0.02 / 0.006 / 0.012,
    checked on a stand-in fitted to Toni's log (with the control lag).
  - Menus: top level "Control - Level Flt" (wheel: "Control Lvl Flt"),
    Hover > "Hover Control"; either hands back whichever hold is on.
  - Magnetic brake: switched off at engage ("I have control, turning off
    the magnetic brake") and back on at every handback ("You have
    control, magnetic brake is back on") - only if it was on. Holding the
    trimmer instead is opt-in (crewHoverBrakeMethod = "trimmer"), untested.
  - New Control - Level Flt (the OH-6A altitude hold, ported): >= 40 kt,
    holds the altitude and the wings level, damps the yaw, collective
    frozen; lets go below 30 kt.
  - Firmer position hold (back to the spot faster, less wind offset).

## v1.31 (not yet tested in DCS)
- Gazelle hover hold, after Toni's first test (both engages ended after
  ~5 s, the roll swinging wider each time; the collective went the wrong
  way first). Tuned offline only:
  - He takes control below 6 kt and 200 fpm (were 3 kt / 100 fpm); saved
    3 / 100 become 6 / 200 once.
  - Collective direction from his probe (arg 104 up = lever up); in the
    Gazelle + command = lever down. Default crewHoverCollSign -1; a value
    set in the config wins.
  - No collective jab at engage: the first guess is what Toni's log
    measured; a wrong guess is corrected on the next frame.
  - Softer, better damped roll / pitch and position loops (max tilt 5
    deg, max speed 1 m/s); pedals a little softer.
  - Oscillation guard: a growing roll / pitch swing halves that axis's
    gains; if it keeps growing he hands back ("the roll is oscillating")
    before the 30 degree exit.
  - DCSCrew.log: raw lines 4 a second for the first 20 s, with the rates
    and the P / D / I parts.

## Gazelle (not yet tested in DCS)
- New: a copilot for the Polychop SA342 Gazelle (community mod), one profile
  (Aircraft\SA342) for the SA342M, SA342L, SA342 Mistral and SA342 Minigun.
  Same voice as the OH-6A copilot (its clips where the words are the same).
  Every cockpit argument, device id and limit is ASSUMED from the Gazelle's
  own Lua files and manual; nothing has been flown in DCS.
- Sandbox-first (Toni, 15 Dec): the Gazelle crew always runs in the DCSCrew
  client world (Common\Client), in single player, as host and as an MP
  client, even when the mission environment could be reached. DCSCrew.log:
  "Gazelle: sandbox-first - crew runs in client/sandbox mode (single
  player), mission environment not used". No crew code goes to the mission.
- Crew calls: approach 500 / 300 / 200 / 100 / 50 ft, vortex ring, drift
  calls and "Skids down", "Hovering at NN percent", torque limit (95 %), T4
  high (550 C), NG high (44,300 rpm), high rotor (430), low rotor (360 /
  330). "T4 high" and "NG high" are text only for now.
- Radios: VHF AM, UHF, FM (PR4G: its 8 mission presets only) and the ADF;
  the transmit selector (intercom VHF / FM / UHF buttons); read-back.
- As the OH-6A: magvar, the wheel, strip map, vectors, DCT Waypoint, DCT
  Marker (crosshair / waypoint box markers), Divert, Tune Radios, units.
- Hover hold: in a stable hover pick Control (top of the wheel, or Hover >
  Control): "I have control". The copilot holds the spot over the ground,
  the height above the ground there and the heading. Hover > Move Up / Move
  Down: 10 ft a click; Turn Left / Turn Right: 10 degrees a click; clicks
  add up, he moves there smoothly. Control again gives it back ("You have
  control") - the only way: your stick, collective and pedals are ignored
  while he has it. He says no (and why) unless under 6 kt, under 200 fpm
  up or down (v1.31), under 150 ft and about level. He gives it back by himself
  (and says why) when the own-aircraft data stops (destroyed, crew dead or
  ejected), the rotor or engine fails, the attitude gets extreme, he is
  pushed 15 m (v1.31: 30 m) off the spot or 15 m off the height, on touchdown,
  an axis turns out reversed twice, or (v1.32) it diverges in the first 3 s
  or a cyclic axis stays at his limit while it keeps going away. His own control loops on the joystick axes; the
  Gazelle's CVS auto-hover / autopilot modes are never used. Your controls
  stay where he left them until you move them.
- Not in the Gazelle (sandbox-first): F10 marks, DF beacons (Divert Beacon,
  ADF to DF Mark), Signal Flares, Status > Damage, "We're hit", DCS trigger
  text.

## v1.30 (not yet tested in DCS)
- Strip map Prev Leg / Next Leg: the leg's end waypoint is the strip
  map's nav target as soon as the crew's DCT Waypoint command is sent;
  no 30 s wait for the crew to confirm, no diversion map however late
  it answers. Quick clicks: the last one wins. Not sent: no change.
  Other new targets (wheel DCT Waypoint / Marker, NEAREST, pasted or
  manual waypoints) still draw their diversion map. Host and MP client.
- Strip map helper: the empty command window (Windows Terminal tab) that
  still stayed open in v1.29 should now close: helper v0.33 and the
  per-build stripmap.py start a detached copy of themselves and the first
  copy quits. A running v0.32 helper is replaced. A brief flash may remain.

## v1.29 (not yet tested in DCS)
- Strip map helper: the empty command window that stayed open from DCS
  start is gone. The helper (and the per-build stripmap.py) no longer shares
  that window's console (start "" /MIN, was /B), so it closes at once.
  Closing it used to stop the helper. A brief console flash may remain.
- Crew read-back after a radio tuning, spoken and on screen: when the crew tunes a
  radio for you (crew menu, window box, divert lists, ADF / R1155 to Beacon, MP client
  NDB tuning) it says the frequency once the set reads it: "Radio tuned to one two four
  decimal five zero" (MHz as on the display, two decimals, a third only when it isn't
  zero, e.g. 124.525), "ADF tuned to three nine five kilohertz" (decimal kHz if any).
  UH-1H, Mi-8 and OH-6A copilot (all their comm sets and the ADF; Mi-8 Jadro and ARK-UD
  too); Mosquito Navigator: "R1155 tuned to ..." (kilohertz below 1.6 Mc/s, else Mc/s
  digits) and "Radio tuned to ..." for the T1154. A preset channel is read back as the
  frequency it shows. Nothing while the knobs step, nothing when the tuning fails, nothing
  for your own knob turns, nothing when the crew is off or stood down (MP client). The
  voice follows the volume setting; the text line is the existing "... tuned to ..." one.
- New clips: radio_tuned_to, adf_tuned_to, decimal, kilohertz (Common\Sounds, the
  algenib voice of the Navigator / Huey / OH-6A copilot), r1155_tuned_to (Mosquito\Sounds),
  and radio_tuned_to, adf_tuned_to, decimal, kilohertz in the Mi-8 copilot's voice
  (Mi-8MT\Sounds), each with vol80/60/40/20 copies. Digits reuse d_0..d_9.

- Stopwatch window: an arrow at the lower right of the clock face hides
  the text panel; the window shrinks to just the clock (164 px wide) and
  the arrow brings it back. Left edge kept, kept on the screen, saved
  (stripMapClockPanel, default shown). Hide goes with the panel: arrow
  first, or Show/Hide Stopwatch, or the Special page. Text boxes at a
  30 % background.

## v1.28 (not yet tested in DCS)
- No F10 radio menu any more (Other > Navigator / Copilot) in all four aircraft:
  Mosquito Navigator, UH-1H, Mi-8 and OH-6A copilot. Use the crew window's menu
  wheel (Ctrl+v): same items, same commands, and DCT Marker / DCT Waypoint /
  divert lists rebuild there as before. Single player, multiplayer host and
  client alike. A crew script started from a mission without the DCSCrew mod
  now has no menu.
- One key for the crew window and its menu: the window key (Ctrl+v, or
  yours) shows the window on the wheel with the keyboard highlight, as the
  Menu key (W) did; pressed again it hides the window. The Menu key is gone
  (Options box, Special page column, navKeyMenu). A / D / W / S move, select
  and go back as before. A saved Menu key is dropped at load (logged): the
  saved window key stays; where none was saved (all aircraft, or that
  aircraft's own), a Menu key with Ctrl/Shift/Alt (e.g. Shift+q) becomes the
  window key. With "Keyboard menu: Off" the key shows the wheel without the
  highlight.
- Radar vectors, all aircraft: the final approach point is now 3 NM out at
  1,000 ft above the airfield (QFE), was 5 NM at 1,500 ft. The join point on
  the extended centreline moves from 8 to 6 NM and the downwind leg is flown
  3.5 NM abeam the runway (was 4.5). The controller says "Vectors for a three
  mile final", "Descend / Climb to 1,000 feet" and "Three miles final, ...
  Vectors complete."; the clips are re-made in the same voice.
- Radar vectors, all aircraft (SP / host and multiplayer client): while vectors
  are on (the crew's own or the strip map's) the crew gives no automatic
  "Steer ..., range ... miles, ... minutes to run" or "Turn left / right for
  track" calls. Asked-for calls still work (Say BRG/RNG from the wheel menu),
  and the controller's own headings stay. The cues come back when the vectors
  end, are complete or are cancelled. Log (once a minute at most): "vectors on
  - automatic steer cue suppressed (n so far)".
- UH-1H, Mi-8 and OH-6A: a waypoint sent with Use (crew window or crosshair)
  to an LZ / PZ now gives the copilot's LZ brief once (it came twice, seen on
  a multiplayer client; a host did the same).
- Strip map clock in its own window ("Stopwatch", 424 x 186). Drag it
  anywhere; the place is saved and kept on the screen. First time it sits
  just below the strip map (left or right of it if there is no room).
- Show or hide it with "Show/Hide Stopwatch" (strip map, row 2, beside
  Divert), the Hide button in the clock window or the Special page. It does
  not follow the strip map window: it shows in every mission until you hide
  it (the setting is saved), and goes at mission stop. It keeps running
  while hidden; knob, clock key and DCS model time as before.
- Strip map window 424 x 758 (no clock strip). Row 2: Divert, Show/Hide
  Stopwatch, Request / Cancel vectors. Row 3: the status text at full width.
  The Options page has no Clock button any more.

## v1.27 (not yet tested in DCS)
- Wheel menu: "Select Marker" is now "DCT Marker" and "Select WPT" is now
  "DCT Waypoint", in all four aircraft. Same items, same behaviour; picking a
  waypoint there still draws an automatic diversion map from your position
  (you may be off the route or cutting a corner).
- Strip map buttons "Prev Leg" / "Next Leg" (were "< Prev" / "Next >"). With a
  crew they show the previous / next leg of the route and make that leg's end
  waypoint the crew's nav target (as DCT Waypoint, so bearing and direct-to
  calls follow it). That change draws no diversion map. Works on a
  multiplayer client the same way (the crew's own menu item).
- From a diversion map toward route waypoint n: Next Leg = leg n to n+1
  (steer to n+1), Prev Leg = leg n-1 to n (rejoin on that leg, steer to n).
  Diversion toward a marker or airfield: both go back to the leg toward the
  last route waypoint the crew steered to. Follow still shows the diversion
  map while the crew steers to that target.
- Aircraft without a crew: page only, as before.

## v1.26 (not yet tested in DCS)
- A waypoint pasted into the waypoint box and sent with Use (crew window) now
  also asks the crew for the diversion strip map, as Divert to an airfield
  does. On a multiplayer client no map was built for it before. Log: "strip
  map: waypoint ... diversion map asked from the ...".
- "Manual WP:" label left of the waypoint entry box, in the crew window and the
  strip map window.

## v1.25 (not yet tested in DCS)
- Protected (encrypted) single-player missions: when the mission Lua state is
  blocked (net.dostring_in('mission') answers "Invalid state name"), the crew
  runs in client mode for that mission, as on someone else's server
  (Common\Client): wheel menu, voices, MagVar and the Mosquito bomb panel
  (switches from the hook) work; same limits as on a client (no F10 marks, DF
  beacons, flares or F10 menu). Log: "protected mission - crew in client mode
  (mission scripting blocked)". No stand-down in single player; voices through
  playPreview, crew messages through the 'server' state (own box if that
  fails). The next mission decides again.
- The log only suggests autoexec.cfg when the error isn't "Invalid state name".
- Strip map helper v0.32: an old helper left running from the last DCS session
  is replaced at DCS start ("strip map: older helper vX running - starting
  vY"); each build reloads all the strip map's Python files.
- Minute marks: small minute numbers beside the 1-minute ticks too (route,
  diversion and kneeboard maps); left out where there is no room.

## v1.24 (not yet tested in DCS)
- Multiplayer client, Mosquito bomb panel: the Navigator's Bomb Run runs the
  bomb-panel sequence straight from the hook (no flag 7701 on a client): same
  mosquito_bomb_panel.lua, same order, one switch at a time with
  Export.GetDevice(id):performClickableAction (as Edward), never before
  Flags.Born, Mosquito only; "bomb panel set up complete" through the client
  voice queue. Single player / host: flag 7701 as before.
- Multiplayer client, object export (only when the server allows it,
  LoIsObjectExportAllowed; Common\Client\ClientObjects.lua reads
  LoGetWorldObjects): moving carriers are divert targets (live position,
  heading from the object, speed from two samples); enemy aircraft calls;
  "Taking fire" when an enemy missile closes on us. No gunfire / AAA calls.
  Export not allowed: as v1.23, the log and the client note say why.
- Multiplayer client: airfield starting sides from the mission file
  (warehouses entry), hostile fields left out of the divert list. Captures
  during the mission are not seen on a client.
- Stood down on a client (own-aircraft export off): no greeting; crew
  commands (wheel, tune box, reference altitude, crew hotkeys) answer
  "Crew stood down on this server". The strip map stays.
- Multiplayer client: Divert > Tune Radios > ADF / R1155 to Beacon tunes the
  closest NDB within 5 NM of the divert target (Mods\terrains\<map>\Beacons.lua);
  none within 5 NM or no list: not tuned, the crew says so. Divert Beacon on a
  client says it isn't available.
- Single player / host: a divert DF beacon that is off is no longer tuned.
- Radio menu: "ADF to DF Mark" / "R1155 to DF Mark" (was "... to Beacon"): the
  last DF mark only, or "No DF mark yet". Divert > Tune Radios keeps "to Beacon".
- DCS Options > Special > DCSCrew: "Crew on:" check boxes per crew (default on).
  Unticked: that crew isn't loaded from the next mission (SP, host, client) -
  no voices, wheel items or Mosquito auto bomb panel; the strip map stays.
  Logged "crew off for <type> (Special page)"; config[<aircraft>].crewOn = false.
- Waypoint box (crew window, all four aircraft, and the strip map window):
  paste the F10 Alt+click block (Ctrl+V) or type a position (N4155.2 E04151.5,
  decimal degrees, MGRS, Metric X/Z). Tag None/TGT/IP/LZ/PZ/HOME, Check shows
  lat/long, elevation and bearing/distance from you, Use = Direct to / divert.
  A tag makes it an F10 mark for the crew (Bomb Run TGT/IP, LZ brief).
  Name "WPT n" or your label. SP, host and MP client; no Export needed.
- F10 point key (Options > Special > DCSCrew, crosshairHotkey, default Alt+v since v1.58):
  a crosshair in the F10 view centre; Capture fills the box as "MARK n".
  Needs Export allowed for your aircraft.
- Strip map clock: elapsed-time clock in a strip above the map. Knob (lower
  left): start, stop, reset. Runs on DCS model time. Show / hide on the Special
  page or strip map Options (Clock on / off); clock key on the Special page
  (default none). Window 424 x 898 (732 without the clock).
- Minute marks on the strip maps and kneeboard pages: a tick each minute from
  the first waypoint, every 5th labelled.
- Strip map Options: click a row of the map list to pick the tiles (no
  drop-down). Browse... removed; type the path and press Use.
- Strip map helper starts when DCS starts (one copy).
- Waypoint Check bearing is magnetic (°M, the strip map's variation); °T only
  when no variation is available.
- Versions: hook and entry.lua 1.24; crew scripts keep their numbers.

## v1.23 (not yet tested in DCS)
- Radar vectors (any aircraft, and the UH-1H / Mi-8 / OH-6A copilot): the
  QFE text adds mmHg: "QFE 29.92 inches (1013 hPa, 760 mmHg)" (hPa x 0.750062).
  Spoken in mmHg ("seven six zero millimetres") with Metric, and always in the
  Mi-8; Imperial stays in inches. Without a DCSCrew profile: top-level
  units = "metric" in DCSCrewConfig.lua. Mosquito: millibars, unchanged.
  New clip Common\Sounds\atc_millimetres.ogg (+ vol20/40/60/80).
- Crew menu: the wheel is the only layout. The boxes (list) layout and the
  Options button Boxes / Wheel are gone; a saved menuStyle (shared or per
  aircraft) and menuHighlightBkg / menuHighlightText are dropped on load.
  Window 480 x 558 on the menu, 480 x 306 with Options.
- Long menus page with the More slice (mouse or keys); the radio frequency and
  reference-altitude rows stay under the wheel. A label cut to 15 characters
  shows its full name as the slot tooltip.
- Crew on a multiplayer client (someone else's server): the crew scripts run
  unchanged on this PC (Common\Client\: Client.lua, ClientWorld.lua,
  ClientSound.lua, ClientMessages.lua) with stand-ins for the mission API
  from Export data, the terrain and the mission file. Voices through
  require('sound').playSound, one clip at a time (length from
  sound.getWaveInfo, else the file header). Single player and the host are
  unchanged. Own-aircraft export off: the crew stands down with a note,
  strip map keeps the mission route; re-checked every 3 s and on a slot
  change (fresh crew). Not on a client: AI / enemy units, F10 marks, DF
  beacons, moving ships, Mosquito bomb-panel automation.
- Cockpit clicks / commands only after LoGetSelfData().Flags.Born (all modes).
- ASSUMED: see the Common\Client files (export check, terrain calls, fuel,
  ammo, wind direction, getWaveInfo, onRadioMessage on a client).
- Strip map Options, tile drop-down: "Auto: <file in use> [saved]" instead of
  "Automatic (best cover) - now <file>" (was cut off); a long file name is
  cut in the middle ("caucasus_...res.mbtiles"), keeping its end and marks.
- Strip map leg header: "<t> CUM" at the end, the planned time from the route
  start to the end of the leg (each leg at its own speed; m:ss, h:mm:ss from
  60 minutes), e.g. "2:00 @ 180 kt  7:00 CUM". Not on the divert map. Too wide:
  smaller font (12 px at least), then two lines. stripmap.py 0.42; status
  leg= lines get an 11th field (cumulative minutes).
- Leg times are h:mm:ss from 60 minutes too ("1:40:00 @ 60 kt"); the
  kneeboard pages' LEG TIME / CUMULATIVE use the same format and the same
  times as the strip header (was "05:00", "105:00").
- New place: DCSCrew is now in Saved Games\DCS\Mods\Services\DCSCrew\; only a
  small loader stays in Scripts\Hooks\DCSCrew_hook.lua. Install: copy the zip's
  Mods and Scripts folders into Saved Games\DCS (merge). Delete an old
  Scripts\DCSCrew\ folder: it is not used, and the log, the crew window and a
  message once per mission remind you while it is there.
- DCS Options > Special > DCSCrew: the keys per aircraft, a second maps folder,
  Imperial / Metric for aircraft without a crew, and the map tiles per map. The
  first time, the page starts with your keys from DCSCrewConfig.lua; from then
  on the page sets them (the crew window's key boxes still work and update the
  page).
- Strip map Options: no key boxes / Apply any more (keys: Special page). The
  tile drop-down starts with "Use Special page setting", then "Automatic", then
  the files; a pick there wins over the page for that map until you choose
  "Use Special page setting" again.
- The strip map comes with its own Python (Python\, 3.12 with Pillow) and tries
  it first. If it doesn't work on your PC, run "Install Python for DCSCrew.bat"
  (in Mods\Services\DCSCrew\).
- Versions: hook 1.23 (now the small loader; the old hook body is Common\DCSCrew_loader.lua);
  Navigator 3.30, Copilot UH-1H 0.14, Mi-8 0.08, OH-6A 0.10; stripmap.py 0.42. New: Client,
  ClientWorld, ClientSound, ClientMessages 1.00; SpecialPage, SpecialDefs 1.0. Unchanged:
  ATCContact 1.1, MapRadio 1.03, T1154 0.27, HueyRadios 0.03; MagVar 1.3 and MosquitoAuto 1.2
  keep their numbers (small v1.23 changes: client routing, Flags.Born).

v1.22 changes (not yet tested in DCS)
- ATC contact (bug fix, Toni's GermanyCW log, 7 Dec): DCS ATC names a field
  by the map's radio callsign, not its name (Cold War Germany: "ATC
  (MELODRAMA)" is Damgarten, SADOVIJ Cochstedt, Wurzen Dessau; Channel:
  Abelville = Abbeville Drucat). The contact had no airbase id, so vectors
  to Damgarten were refused. ATCContact 1.1 reads the callsigns from the
  map's Radio.lua (Common\Radio\MapRadio.lua 1.03; the profile's
  terrainsFolder if the map isn't found) and logs e.g. "ATC contact:
  airfield Damgarten (MELODRAMA, id 10)".
  ASSUMED (Common\ATC\ATCContact.lua): Radio.lua airfieldN = airbase id N
  (l.9); landing seen by onGameEvent "landing" or Unit:inAir() (l.29-31,
  l.332); carrier = nearest ship airbase (l.51, l.221); Airbase / world API
  in the server state (l.178); the Channel's marker letter before some
  callsigns is not in the radio text (l.47).
- Versions: hook 1.22; ATCContact 1.1, MapRadio 1.03. Unchanged: Navigator
  3.29, Copilot UH-1H 0.13, Mi-8 0.07, OH-6A 0.09; stripmap.py 0.41; T1154
  0.27, HueyRadios 0.03, MagVar 1.3.

v1.21 changes (not yet tested in DCS)
- Radar vectors need an ATC contact, in all aircraft (UH-1H / Mi-8 / OH-6A
  copilots, Mosquito navigator, strip map). This replaces the check that a
  radio was on the field's ATC frequency. Call the field on the comms menu
  (F1 ATC > the field > Inbound); its reply "ATC (<field>): ... fly heading
  ... QFE ..." is the contact with that field. Carrier: the Marshal reply
  ("... mother's weather ... CASE ... BRC ...") counts.
  The hook reads the radio lines (onRadioMessage) in Common\ATC\ATCContact.lua
  v1.0 and passes the contact to the crew scripts (DCSCREW_ATC, flags
  6741-6744). No time limit; cleared by landing, "abort inbound", an inbound
  call to another field, Cancel vectors / Stop Vectors, an aircraft change,
  mission load / stop. "You are not authorized to land" is no contact.
  Without a contact: "Contact ATC to enable vectors" (the copilots add
  Divert > Tune Radios when no radio is on the field's frequency). Ships /
  FARPs without ATC: no vectors (carrier via Marshal). Other languages: the
  reply from the field you last called (120 s) with a heading and pressure.
  ASSUMED (Common\ATC\ATCContact.lua): landing seen by onGameEvent "landing"
  or Unit:inAir() (l.19-21, l.256); carrier = nearest ship airbase (l.39,
  l.156); Airbase / world API in the server state (l.132).
- Strip-map window: two button rows. Row 2 = Divert, Request / Cancel
  vectors and a status line.
- Any aircraft: Divert lists the nearest airfields / FARPs / ships in place
  of the map; a pick draws the strip map from your position to it.
  Request vectors: same list, then the runway; needs an ATC contact
  ("Contact ATC to enable vectors"). Single player / own server only
  (Common\ATC\ATCVectors.lua); elsewhere hidden, the status line says why.
  ASSUMED (ATCVectors.lua): mission API in the server state (l.254),
  world.getPlayer() = you / the host (l.264), magvar module (l.238),
  carrier type names (l.393).
- Strip-map Options: Map on/off key (stripMapHotkey) beside Prev / Next,
  kept in step with the crew Settings "Strip map" box; buttons
  "Apply: All Aircraft" / "Apply: This Aircraft".
- Map tiles: drop-down list; Browse... (DCS file dialog, ASSUMED:
  StripMap\StripMapOptions.lua l.257) or a path
  box + Use for an .mbtiles file in any folder, saved per map.
  stripmap.py 0.41.
- Versions: hook 1.21; Navigator 3.29, Copilot UH-1H 0.13, Mi-8 0.07, OH-6A
  0.09; ATCContact 1.0; stripmap.py 0.41; T1154 0.27, HueyRadios 0.03, MagVar
  1.3 (unchanged).

v1.20 changes (not yet tested in DCS)
- Strip maps for any aircraft: in an aircraft without a DCSCrew profile,
  Ctrl+Shift+v opens the strip map alone (no crew window). The route comes
  from the mission (your unit's group), single player or multiplayer
  client; also in the UH-1H / Mi-8 / OH-6A when the crew script can't run.
  Divert is hidden (no automatic diversion map); Follow only if the mission
  lets the aircraft see its own position. Other aircraft no longer load a
  crew instance.
- Strip-map leg keys Prev / Next (default Ctrl+Shift+[ and Ctrl+Shift+]),
  set in the strip map's Options for all aircraft or for this aircraft
  only; saved in DCSCrewConfig.lua; same clash checks as the crew keys.
- Strip-map Options panel: keys, scope, Apply / Defaults, map tiles chooser
  (Automatic or a file, saved per map, "Use and rebuild"), Picture method.
- stripmap.py 0.40: --mbtiles-force, --maps-index, --index-only.
- Mi-8 flight engineer: "Fuel, two hundred seventy litres" (fe_fuel_270)
  when the 270 L FUEL light comes on: airborne, after 1 s on, once per
  light-on, re-armed after 5 s dark; not while the LAMPS/FLASHER check
  switch is out of OFF. On/off: crewFuel270 (group fuel). Lamp arg 64 and
  check switch arg 150 are ASSUMED (Aircraft\Mi-8MT\Crew\CrewCalls.lua).
- No greeting replayed after the mission stops: the aircraft is detected
  only in a running mission (the next mission greets again).
- MagVar v1.3, all four aircraft: polls only in a running mission and only
  for the aircraft you fly; no more "bad argument #2 to format" without a
  mission.
- UH-1H radios (HueyRadios 0.03): the Mi-8's knob-direction mislearn fix (a
  replaced job waits for a click still in flight; slow mode if a knob's
  direction flips twice).
- Versions: hook 1.20; HueyRadios 0.03; MagVar 1.3; stripmap.py 0.40;
  Navigator 3.28, Copilot UH-1H 0.12, Mi-8 0.06, OH-6A 0.08 (unchanged).

v1.19 changes (not yet tested in DCS)
- Mosquito TGT marks: an F10 mark also counts as a TGT mark with the word
  inside ("Bridge target", "WP3 TGT", "Bridge (tgt)"), as waypoints already
  did. Among several TGT marks the best name wins first - exactly "TGT" /
  "Target", then starting with it ("Target 2"), then the word inside - and
  the newest only within the same kind. Change: an older exact "TGT" now
  beats a newer "Target 2" (before, the newest TGT mark won). Steering to a
  target mark still keeps that one for the bomb run.
- The navigator's own marks (AUTO TARGET, Nearest; ids 900001-901000) never
  count as TGT marks, by id; AUTO TARGET is not listed under Select Marker.
- UH-1H, Mi-8 and OH-6A: the LZ brief QNH line is also in mmHg, whole
  numbers as in Status > Weather: "QNH 29.92 in (1013 hPa, 760 mmHg), ...".
- Versions: hook 1.19; Navigator 3.28; Copilot UH-1H 0.12, Mi-8 0.06, OH-6A
  0.08; T1154 0.27 (unchanged).

v1.18 changes (not yet tested in DCS)
- Crew window clean-up. The panel with the keys, volume and tests is now
  called "Options" (it was "Settings"); the crew menu's own Settings submenu
  keeps its name. Bottom row: Map / Options / Close, three buttons of the same
  width; inside Options the middle button reads "Navigate" and takes you back
  to the menu or wheel.
- The status box at the top (Aircraft / Sounds / Volume, crew status, Voice)
  only shows while Options is open. On the menu the window starts with the
  menu itself, with no gap: 480 x 256 (boxes), 480 x 558 (wheel), 480 x 306
  with Options. Short replies that used to appear in the status box ("Sent:
  ...", radio and reference-altitude replies, the menu-key hint) show for 8 s
  in the window title bar, e.g. "Copilot - Sent: Units km".
- Removed: the "Sound test" and "Stop" buttons, the sound-test hotkey box in
  Options and the Ctrl+Shift+m hotkey itself. An old hotkeySoundTest entry in
  DCSCrewConfig.lua is dropped on the next start (logged once); Ctrl+Shift+m
  is free for DCS again. "Test voice" in Options still plays the greeting.
- Versions: hook 1.18; Copilot UH-1H 0.11, Mi-8 0.05, OH-6A 0.07; Navigator
  3.27 (all unchanged: the clean-up is in the shared core and window only).

v1.17 changes (not yet tested in DCS)
- Mosquito T1154: "the T1154 is warming up - ready in ..." and "the T1154
  is still warming up" are now also spoken: "Radio is warming up,
  stand-by." (new clip radio_warming_up, with the volume setting). Once per
  warm-up (per L.T./H.T. ON): a long wait or another tune request doesn't
  repeat it; the texts are as before.
- Versions: hook 1.17; T1154 0.27; Copilot UH-1H 0.11, Mi-8 0.05, OH-6A
  0.07; Navigator 3.27 (unchanged).

v1.16 changes (not yet tested in DCS)
- Mosquito Bomb Run: Start Bomb Run keeps the point you're steering to when
  it is a target - a TGT / "Target..." F10 marker, or a selected waypoint
  with a target name. Otherwise the newest TGT marker, then the target
  waypoint, as before. (Toni: with a waypoint "target" and a mark "TARGET"
  steered to, the bomb run switched to the waypoint.)
- Target names, the same for marks and waypoints: a name starting with TGT
  or Target in any case, then nothing, a digit, a space or punctuation (TGT,
  TGT1, tgt 2, Target, TARGET 1, Target-Bridge). Not "Targeting", "TGTX" or
  "Targets". Waypoints also count with the word inside ("WP3 Target").
- OH-6A autopilot: "too slow for me to hold it - 40 kt or more" is now
  spoken too (new clip cp_too_slow, "Get me above forty knots first."),
  only with Imperial units and crewApMinEngageKt 40; otherwise text only.
- Versions: hook 1.16; Copilot UH-1H 0.11, Mi-8 0.05, OH-6A 0.07; Navigator
  3.27.

v1.15 changes (not yet tested in DCS; from Toni's v1.14 flight, 25 Nov 2026)
- OH-6A autopilot: the "I have control" texts no longer name the throttle
  (the governor keeps the rotor rpm): "... collective frozen, damping the
  yaw.", "... collective frozen. Pedals are yours.", "... damping the yaw on
  the pedals. Collective is yours.", "... wings level. Collective and pedals
  are yours." The copilot still never touches the throttle.
- OH-6A autopilot: "Level it out a bit first, then I'll take it" (too much
  bank or pitch to take control) is now spoken too (new clip
  cp_level_first). The other refusals stay text only.
- Versions: hook 1.15; Copilot UH-1H 0.11, Mi-8 0.05, OH-6A 0.06; Navigator
  3.26 (unchanged).

v1.14 changes (not yet tested in DCS; from Toni's v1.13 flight, 25 Nov 2026)
- OH-6A collective hold on the right axis: in v1.13 the collective never
  followed 2087. The OH-6A's own collective axis is iCommandPlaneThrustCommon
  = 2004 (its Input\joystick\default.lua, line 405). Now crewApCollectiveCmd
  2004 with crewApCollectiveSign -1 (thrust axis: -1 = full power, ASSUMED);
  if 2004 doesn't follow, 2087 (sign 1) is tried next, and the log says which
  one works. A wrong sign can put the collective at its mirror for one frame
  only: the sign is flipped on the first frame that shows it (logged with the
  frames and seconds). Without the collective hold he keeps the altitude on
  pitch and the wings level: "I can't hold the collective - it's yours.
  Altitude hold is on pitch only." Saved v1.13 defaults (2087, sign 1) move to
  2004 / -1 once; values you changed are kept. All ASSUMED.
- Versions: hook 1.14; Copilot UH-1H 0.11, Mi-8 0.05, OH-6A 0.05; Navigator
  3.26 (unchanged).

v1.13 changes (not yet tested in DCS; from Toni's v1.12 flights, 25 Nov 2026)
- OH-6A reference altitude: no more stray "A thousand feet below" (Toni's log:
  "-41 ft" at 959 ft, "952" at 1952 ft). The 1000 ft drum steps at x000 and
  the 100 ft drum wraps a moment before or after it, so one reading was
  1000 ft out. Now, with counter drums, the reading nearest the last one (or
  true altitude + the learned altimeter offset) is taken, and a jump of more
  than 300 ft per half second is ignored (logged "RefAlt: altimeter jump ...
  ignored"; after 2 s it starts again from true altitude + offset).
- All aircraft: a reference-altitude call needs the new band to hold for 1 s,
  so a single odd reading can't give a call (calls come about 1 s later).
- OH-6A autopilot faster, and the copilot freezes the collective (Toni's v1.12
  flight: "smooth but responding extremely slowly, not holding altitude or
  changing attitude if I change collective"; the cyclic sat at its +-0.08 /
  +-0.05 limits for minutes). At engage he holds the collective where the
  cockpit shows it (arg 210, sent on 2087 as 2 x arg - 1, ASSUMED). In the
  first second a 1 % probe checks it: reversed -> the sign is flipped once
  ("collective reversed?" in the log); no answer -> he carries on without it
  ("I can't hold the collective - it's yours."). If you move your collective
  he lets it go and holds the new setting once it has been steady for 1 s
  ("New collective setting, holding it."). Text: "I have control - holding X
  ft, wings level, collective frozen, damping the yaw."
  crewApCollectiveHold = false gives the v1.12 behaviour. Gains: pitch Kp
  0.03 / Ki 0.008 / Kd 0.02 within +-0.20 at 0.10 per second, roll 0.02 /
  0.004 / 0.015 within +-0.12 at 0.10 per second, target 2 deg/s, plus a
  feed-forward of 0.04 of cyclic per degree of pitch target (crewApPitchFF).
  Saved v1.12 default gains move to the new ones once; values you changed are
  kept. The raw log line shows "coll arg / sent". All ASSUMED.
- OH-6A slip ball: ballThreshold default 0.12 (was 0.25); a saved 0.25 moves
  to 0.12 once.
- Slip-ball calls (UH-1H, Mi-8, OH-6A): the ball is read every 0.5 s and must
  stay beyond the threshold on the same side for 2 s in a row before a call
  (before: one reading every 10 s). A reading older than 3 s counts as none.
  UH-1H and OH-6A: "Right pedal please, Boss" / "Left pedal please, Boss"
  (new cp_pedal_right / cp_pedal_left clips); the Mi-8 keeps "Right pedal".
- Hover power call (UH-1H, Mi-8, OH-6A): no height limits any more, so it
  also comes below 5 ft and in a high hover (confined areas, external loads).
  crewHoverTqMinFt / crewHoverTqMaxFt are gone (were 5 / 60, 6 / 60 and
  2 / 60 ft); old saved keys are ignored. The call needs only: airborne (the
  on-ground flag), under 5 kt and level (under 200 fpm) for 3 s. Unchanged:
  the take-off and landing-hover rules, the 50 ft / 30 kt flown gate and the
  no-repeat rule (moved over 10 kt or max(20 ft, 20 %)), so a call at 5 ft
  and then a 150 ft OGE hover gives one new call. Drift calls unchanged.
- Optional Caucasus map caucasus_gs200_1980s.mbtiles (Soviet General Staff
  1:200,000, zoom 7-12): put it in Saved Games\DCS\DCSCrew\Maps\. It is
  shipped separately, not in this zip.
- Versions: hook 1.13; Copilot UH-1H 0.11, Mi-8 0.05, OH-6A 0.04; Navigator
  3.26 (unchanged).

v1.12 changes (not yet tested in DCS; mostly from Toni's OH-6A notes, 25 Nov 2026)
- OH-6A reference altitude: the altimeter's 1000 / 10,000 ft drums (args 325 /
  326) may be smooth or odometer-style (they roll only near x900). The mod now
  learns which in flight (profile altimeterArgs drums = "auto"): with the
  pointer between x300 and x700 it compares the drums with the pointer; after
  5 samples in a row it logs "RefAlt: altimeter drums look smooth / odometer"
  and decodes that way (no more 1000 ft jumps). The "altimeter raw" log line
  now also runs when no reference altitude is set. Other aircraft unchanged.
- OH-6A copilot calls "N2 low" (new clip cp_n2_low) below 95 % N2 when
  airborne with the rotor up (the engine-out warning level, manual p.10);
  re-armed above 97 %. Never on the ground (start-up, shutdown). Settings
  crewN2LowPct / crewN2RearmPct.
- OH-6A: the gauge scales (torque 120 psi full scale, N1 x 1.2, rotor 468 rpm
  at 100 %) and the 80 lb low-fuel warning were confirmed by Toni; they are no
  longer ASSUMED.
- OH-6A autopilot smoothed (Toni's first flight: "It needs smoothing"). The
  jumps at engage were our own input: cockpit arg 214 shows minus the 2001
  command, so v1.11 started the cyclic on the wrong side (crewApPitchArgSign =
  -1 now; the log warns if an axis reads reversed). Pitch target = crewApAltKh
  x altitude error - crewApAltKv x vertical speed + a small integral, at most
  1 deg/s. Cyclic = cyclic at engage + P on the error - D on the rate + a
  small integral, within +-0.08 pitch / +-0.05 roll and 0.04 per second;
  reaching the limit is logged. New crewAp* keys (the v1.11 gain keys are
  removed from the config). Raw log every 1 s for 30 s, then every 5 s, with
  each loop term. Gains ASSUMED (stand-in model only).
- OH-6A ADF (AN/ARC-83): the copilot still tunes it, but the mod's own ADF
  homing is unreliable ("tries to home but doesn't act correctly"). That is
  the mod, not DCSCrew; the ADF status line says so.
- Strip map, all four aircraft: a new nav target (Select Waypoint, the next
  waypoint, a divert airfield, an F10 mark target) gets its diversion map by
  itself, as if you had pressed Divert. The map window is not opened; when you
  open it the new map is there, and an open window changes in place. At most
  one request every 5 s, only when the target is new (another id or moved more
  than 100 m); a build already running is waited for (one waits at most). The
  crew sends no "Folding the map" message for these. Settings: stripMapAuto
  (default true) and the button "Auto strip map: On/Off" in the crew window's
  Settings.
- UH-1H, Mi-8, OH-6A copilots: the sideslip calls follow the cockpit slip
  ball. The mod reads the ball's arg about once a second (profile slipBall:
  UH-1H 133, Mi-8 15 / 94 / 23, OH-6A 302) and passes it on (flags BALL /
  BALL_CFG 8704/8705, 9704/9705, 10704/10705). Ball beyond ballThreshold
  (0.25 of full deflection) gives "Right pedal" / "Left pedal"; without a
  reading, or with the ball stuck at 0, the computed sideslip (3 deg) as
  before. Arg signs and scales ASSUMED; the log line "Copilot: ball raw"
  shows them.
- Versions: hook 1.12; Copilot UH-1H 0.10, Mi-8 0.04, OH-6A 0.03; Navigator
  3.26 (route line "m" and divert flag value 2 for the automatic strip map).

v1.11 changes (not yet tested in DCS)
- OH-6A: the copilot can take control (Aircraft\OH-6A\Autopilot\AltHold.lua,
  made from the Mosquito autopilot). Ctrl+Shift+a (autopilotHotkey), F10
  Copilot > Control or the crew menu; "I have control" / "You have control"
  (new clips cp_i_have_control, cp_you_have_control, algenib). He holds the
  altitude at engage (sim altitude, not height above ground) with the cyclic
  pitch (pitch target within 8 deg of the pitch at engage), keeps the wings
  level with the cyclic roll and damps the yaw on the pedals (sideslip near
  zero, within 15 % of the pedals at engage; not a heading hold). Collective
  and throttle stay yours. Takes control at 40 kt IAS or more, bank within 30
  and pitch within 20 deg; no height gates. Lets go below 30 kt, beyond those
  limits, on a torque / TOT / N1 / rotor limit, when the controls don't
  answer, when you leave the OH-6 or the mission stops; the cyclic and pedals
  then stay where he left them. Settings crewAp* in config["OH-6A"]. Gains and
  the EFM's axis commands (LoSetCommand 2001/2002/2003, signs, args 213-215)
  are ASSUMED. Flag 10703 = 1 while he has control (his sideslip calls are
  quiet then).
- UH-1H, Mi-8, OH-6A copilots: sideslip monitor back. Settings > Sideslip Calls
  (ON): "Right pedal" / "Left pedal" (cp_pedal_right / cp_pedal_left) for more
  than 3 deg of sideslip, every 10 s, at 60 kt TAS or more and 10 ft AGL or
  more. Copilot versions: UH-1H 0.09, Mi-8 0.03, OH-6A 0.02.
- Crew window Settings: the right column ends 10 px from the edge; "Keyboard
  menu: Off" fits its button.

v1.10 changes (not yet tested in DCS)
- New OH-6A Cayuse profile (community mod; Aircraft\OH-6A, type name OH-6A,
  confirmed by a dcs.log): a copilot only (no crew chief), the UH-1H copilot's
  voice. The UH-1H feature set: nav, marks, divert (airfields, ships, FARPs),
  vectors, strip map, radio tuning (UHF AN/ARC-51, FM AN/ARC-54, ADF AN/ARC-83;
  no VHF AM set), reference altitude (the counter-pointer altimeter, args
  304/325/326, scale ASSUMED), Damage and "We're hit", turn cues, fuel (low
  below 80 lb, ASSUMED), km/NM and Metric/Imperial, magnetic variation.
- OH-6A crew calls (copilot only): height callouts from the sim's height above
  ground (the OH-6A has no radar altimeter), sink rate, drift and skids down,
  hover torque "Hovering at NN psi" (2-60 ft), limits torque 80.3 psi, TOT
  749/843 C, N1 104 %, rotor 514 / 465 rpm (manual p.11-12). Gauge scales ASSUMED.
- Flags 10701-11531 (the UH-1H's + 2000). New clips cp_tot_high, cp_drift_*,
  cp_skids_down (algenib); the other OH-6A clips are UH-1H copies.
- Settings: the crew-menu keys can be changed in game, per aircraft (the
  default W / A / D / S may clash with an aircraft's own key bindings). Boxes
  Menu / Prev / Next / Back / Select, button "Keyboard menu: On/Off"; "Apply
  keys" checks and saves them (config.<aircraft>), "Default keys" = W A D S W.
  See 5. below.

v1.09 changes (not yet tested in DCS)
- Settings: "Units km / NM" is distance only, as before (per mission, NM by
  default). New "Metric/Imperial": imperial = ft, lb, kt (the default);
  metric = m for all altitudes, kg, km/h for future speed calls. Saved per
  aircraft in Config\DCSCrewConfig.lua: units = "imperial" / "metric" in the
  aircraft's table (any other value is set back to "imperial"). The mod sets
  flag UNITS (Mosquito 7702, UH-1H 8702, Mi-8 9702: 1 imperial, 2 metric);
  the crew script follows it. The menu item sends text "units" to the mod,
  which saves it.
- Metric: fuel in kg; Weather / LZ brief altitudes in m; reference altitude
  box and texts in m with calls at 100 / 300 m; UH-1H and Mi-8 radar-altitude
  calls at 200 / 100 / 50 / 20 m. Thresholds inside stay as they were.
- Hover power call (UH-1H, Mi-8): take-off band up to crewHoverTqMaxFt 60
  (was 10 / 16); crewHoverTqMinFt unchanged (5 / 6). Not repeated in the same
  hover; again only after the helicopter has moved.
- Status > Weather: QNH also in mmHg (all aircraft).
- New clips ref_100m/300m_above/below, cp_20; Common\Sounds\volNN copies of
  all Common clips.

v1.08 changes (not yet tested in DCS)
- New Mi-8MTV2 profile (Aircraft\Mi-8MT, type name Mi-8MT): copilot and flight
  engineer with the UH-1H feature set (nav, divert, vectors, strip map, radios
  R-863/R-828/Jadro/ARK-9/ARK-UD, reference altitude, damage, crew calls).
  Hover call: below 24 C "Hovering at X.X EPR" (higher IR-117), otherwise
  "Hovering NN percent" (higher engine RPM). Cockpit-argument scales ASSUMED.
- Reference altitude: metric two-pointer mode for the Mi-8 VD-10K (feet shown).

v1.07 changes
- Mosquito and UH-1H: no "Turn left / right for track" cues while radar
  vectors are on. They come back when vectors are stopped, discontinued or
  complete.

v1.06 changes
- UH-1H reference altitude: read from the pilot's AAU-7/A altimeter (cockpit
  arguments 180/179/178). Before, the Huey read the Mosquito's altimeter
  arguments, got 0 ft, showed -1,500 at 1,500 ft and made no calls.
- Reference altitude: an altimeter reading of exactly 0 on all three pointers
  while the true altitude is above 1000 ft counts as unreadable (true altitude
  is used, "(true alt)" shown). Calls and texts say "Copilot:" in the Huey.

v1.05 changes
- Status > Damage (Mosquito and UH-1H) shows health only. The failure-event
  list is gone: DCS's failure events carry no failure name, so every entry
  read "human failure". The "We're hit" call is unchanged.

v1.04 changes
- UH-1H hover torque call after 3 s of hover (crewHoverTqHoldS, was 5).
- UH-1H vectors to a ship: the first approach direction is the ship's heading
  ("Appr 270 (ship)"), the others 90 degrees apart.
- UH-1H ship divert: every 60 s the Nearest mark, the divert DF beacon and a
  running vector plan move to the ship's current position (when it has moved
  50 m or more); the approach headings follow its course while vectors are off.

v1.03 changes
- UH-1H vectors to a ship, FARP or helipad: the radio is checked against the
  site's frequency from the mission (before, the site's id was looked up in the
  map's airfield list - on the Channel the Tarawa, id 5, was checked against
  Manston). A ship (DCS gives it no runway data) gets the four approach
  directions of a pad instead of "No runway data". (Since v1.21 vectors need
  an ATC contact instead of the radio check.)
- UH-1H hover torque call: only in a level hover (vertical speed under 200 fpm,
  crewHoverTqMaxVsFpm), not in a slow vertical climb; the clips are queued as
  one line, so the number and "psi" are no longer dropped behind a readout.

v1.02 changes
- Reload: the hook is now a small loader. The crew code lives in
  Scripts\DCSCrew\Common\DCSCrew_core.lua and is reloaded at mission load when
  files have changed (reloadOnChange = true). Settings has "Reload DCSCrew" in
  the window and in the crew menu (press / select twice within 5 s). If the new
  files fail to load, the old version keeps running and a message is shown.
- UH-1H divert list: ships, FARPs and helipads (own coalition and neutral),
  with the mission frequency for Tune Radios.
- UH-1H radios: the same terrain-folder lookup as the R1155 (shared
  Radio\MapRadio.lua), e.g. Cold War Germany.
- The Channel: built-in airfield frequencies, used when the map's Radio.lua has
  none (e.g. Hawkinge VHF 118.50, HF 4.000).
- Menu wheel: all labels on one line again (DCS buttons don't draw a second
  line); shorter names, e.g. "Enter R1155", "T1154 to Divert", "Select WPT",
  "VHF AM to ATC". wheelLabelLines is no longer used.
- Vectors: start without the radio check when no ATC frequency is known for
  the airfield (assumed tuned by hand). Replaced in v1.21 by the ATC contact.
- Mosquito: "Enter R1155" switches the radio box back from the T1154.
- Status > Damage lists the player's failure events; "We're hit" on hits (at
  most every 10 s, off with the threat calls).
- Slot changes: each crew menu only appears in its own aircraft (UH-1H ->
  Mosquito -> UH-1H no longer loses the Copilot).
- UH-1H: no "Low rotor" on a ship deck at start-up; the rotor calls arm once
  the rotor has been up to crewRotorArmRpm (160).
- UH-1H: hover torque call "Hovering at 38 psi" on the take-off hover (5-10 ft,
  under 5 kt for 5 s) and the landing hover (under 5 kt for 5 s after flight).
  hoverTorqueCall = true; part of the crew calls toggle.
- New config keys: reloadOnChange, crewRotorArmRpm, hoverTorqueCall,
  crewHoverTqSlowKt 5, crewHoverTqHoldS 5, crewHoverTqMinFt 5,
  crewHoverTqMaxFt 10, crewHoverTqFlownFt 50, crewHoverTqFlownKt 30.

v1.01 changes
- Mosquito R1155: airfield frequencies found on maps whose terrain folder has
  another name than the map (Cold War Germany: map GermanyCW, folder
  Mods\terrains\GermanyColdWar). The file name's case doesn't matter.
- Mosquito sounds: the voice-set clips that were a separate download
  (i_have_control, you_have_control, the pedal calls, altitude / speed calls,
  w_at_target, bombs_away, ...) now ship in Aircraft\Mosquito\Sounds. The old
  Scripts\MosquitoCrew\Sounds and Scripts\HueyCrew\Sounds folders are also
  searched last, if you kept them.
- Strip map: no longer stuck ("waits for the running build") when the StripMap
  helper has never run on this PC.
- Menu wheel: narrower slice labels on two lines (replaced in v1.02).
- UH-1H: no "Low rotor" call on the ground (CrewCalls v0.02).

INSTALL
1. Delete the old mods first:
     Saved Games\DCS\Scripts\Hooks\MosquitoCrew_hook.lua
     Saved Games\DCS\Scripts\Hooks\HueyCrew_hook.lua
     Saved Games\DCS\Scripts\Hooks\MosquitoAuto_Loader.lua   (if you had it; MosquitoAuto is built in)
     Saved Games\DCS\Scripts\MosquitoCrew\
     Saved Games\DCS\Scripts\HueyCrew\
   If an old hook is still there, DCSCrew writes a WARNING in its log and shows
   "old MosquitoCrew hook found - delete it, DCSCrew replaces it" once per mission.
   If the old hook is actually running, DCSCrew leaves that aircraft to it (no
   second window, no second crew script).
2. Unzip the zip anywhere and copy its three folders, DCSCrew, Mods and Scripts,
   into Saved Games\DCS\ (merge with the folders already there; v1.23, DCSCrew v1.58):
     DCSCrew\DCSCrew_Manual.pdf          (the manual; v1.60)
     DCSCrew\Maps\                       (your strip-map MBTiles files go here)
     Mods\Services\DCSCrew\entry.lua, Options\   (DCS Options > Special > DCSCrew)
     Mods\Services\DCSCrew\Common\...     (loader, core, window, strip map, MIST, wheel, tools, shared sounds)
     Mods\Services\DCSCrew\Aircraft\...   (one folder per aircraft)
     Mods\Services\DCSCrew\Python\        (Python 3.12 + Pillow for the strip map)
     Mods\Services\DCSCrew\Install Python for DCSCrew.bat   (only if that Python doesn't work)
     Mods\Services\DCSCrew\Set up autoexec.cfg for DCSCrew.bat   (v1.40: lets the mission bridge in)
     Scripts\Hooks\DCSCrew_hook.lua        (the loader)
   From v1.22 or older: delete Saved Games\DCS\Scripts\DCSCrew\ (your settings,
   maps and kneeboards are not in it).
3. Saved Games\DCS\Config\autoexec.cfg must allow "userhooks" and "server" (v1.40: for the
   mission bridge - F10 marks, flares, DF beacons and hit calls; "mission" is not needed).
   Since DCS 2.9.18 these are lists, for example:
     if not net then net = {} end
     net.allow_unsafe_api = { "userhooks", }
     net.allow_dostring_in = { "server", }
   Run "Set up autoexec.cfg for DCSCrew.bat" in Mods\Services\DCSCrew\ to add what is missing
   (it keeps your own entries), then restart DCS.
4. Strip-map tiles (.mbtiles): put them in Saved Games\DCS\DCSCrew\Maps\.
   The optional Caucasus map caucasus_gs200_1980s.mbtiles (Soviet General Staff
   1:200,000, zoom 7-12) goes there too; it is shipped separately, not in the zip.
   The old Saved Games\DCS\MosquitoCrew\Maps\ and HueyCrew\Maps\ folders are still
   searched if they exist (the log says which folders are used), so you can move
   the files at your leisure.
5. Settings: Saved Games\DCS\Config\DCSCrewConfig.lua. On the first start it is
   made from Config\MosquitoCrewConfig.lua and Config\HueyCrewConfig.lua (the log
   says so; the old files are left in place and no longer read).
   Shared settings (hotkeys, window position, volume, menu keys, strip map, beacon
   sound) are at the top; aircraft settings are in config.Mosquito and
   config["UH-1H"]. An aircraft table can also hold its own copy of a shared
   setting, which then wins for that aircraft (the migration does this when the
   two old files had different values, e.g. different hotkeys).
   Crew-menu keys (navKeys on/off, navKeyPrev, navKeyNext, navKeyBack,
   navKeySelect) can be set in game: Options has a box for each and a
   "Keyboard menu: On/Off" button. They are saved for the aircraft you are in
   (in its table, e.g. config["UH-1H"].navKeyBack = "e"). Read order: the
   aircraft's own value, then the top-level value, then the default
   (a / d / s / w, on), so a file edited by hand keeps working. v1.28: there
   is no Menu key (navKeyMenu): the window key (hotkey) shows the window on
   the menu with the keyboard highlight and hides it again.
   stripMapAuto (v1.12, default true): diversion strip map when the nav
   target changes; Options button "Auto strip map: On/Off" (shared setting).
   A key is a DCS key name (DCS World\dxgui\bind\KeyNames.txt), with or
   without modifiers: w, space, F5, Ctrl+w. "Apply keys" (or Enter in a box)
   refuses an empty or malformed key and a key that is already a DCSCrew key
   (window, strip map, an aircraft hotkey such as the Mosquito
   autopilot, another menu key). A key DCS itself refuses is named in the
   Options text. New keys work at once and the old ones go quiet; after a
   change of aircraft that aircraft's keys apply. "Default keys" sets the
   window hotkeys and this aircraft's default menu keys. DCS keys are locked
   while you type in a box; Esc leaves the box unchanged.
6. Log: Saved Games\DCS\Logs\DCSCrew.log. Lines from aircraft modules are tagged,
   e.g. "[Mosquito] T1154: ...", "[UH-1H] CrewCalls: ...".

WHICH AIRCRAFT
  Mosquito  (type name contains "mosquito")   Navigator, R1155/T1154 radios, autopilot,
            fuel tanks, MosquitoAuto bomb panel, drop cue
  UH-1H     (type name contains "UH-1H")      Copilot and crew chief, VHF AM/UHF/VHF FM/VOR/ADF
            tuning, crew calls, magnetic variation
  Mi-8MT    (type name contains "Mi-8MT")     (v1.08) Copilot and flight engineer, R-863/R-828/
            ARK-9/ARK-UD tuning, crew calls, metric altimeter, magnetic variation
  OH-6A     (type name contains "OH-6A")      (v1.10) Copilot only, UHF/FM/ADF tuning,
            crew calls (sim height above ground: no radar altimeter), magnetic variation,
            the copilot takes control (v1.11: altitude, wings level, yaw damper;
            v1.12: smoother).
            ADF homing in the OH-6A mod is unreliable (the mod's behaviour; the
            copilot still tunes the ARC-83)
  Any other aircraft: no window, the hotkeys do nothing, no crew script is loaded
  into the mission and no cockpit values are read.
  Switching aircraft in a mission (e.g. Mosquito -> UH-1H -> Mosquito) switches the
  profile: the one crew window is retitled (Navigator / Copilot), closed, and the
  hotkeys and sound folder change with it.

KEYS (change them on DCS Options > Special > DCSCrew, v1.23, or in the window's Options)
  Ctrl+v         show the crew window on its menu (keyboard highlight) / hide it (v1.28)
  Ctrl+Shift+v   show/hide the strip map (v1.56 defaults; were Ctrl+Shift+n / j)
  Ctrl+Shift+a   Mosquito: autopilot on/off; OH-6A: copilot takes / gives back control (v1.11)
  A / D / W / S  menu: previous / next / select / back (S at the top closes)

LAYOUT  (v1.23: the mod root is Mods\Services\DCSCrew\, was Scripts\DCSCrew\)
  Scripts\Hooks\DCSCrew_hook.lua      loader: finds the mod root, runs Common\DCSCrew_loader.lua
  Mods\Services\DCSCrew\entry.lua, Options\   DCS Options > Special > DCSCrew (v1.23)
  Mods\Services\DCSCrew\Common\DCSCrew_loader.lua
                                       log, reload of the core when files change (v1.23: was the hook)
  Mods\Services\DCSCrew\Common\DCSCrew_core.lua
                                       the core: config, log, sounds, window, menu bridge,
                                       crew-script loading, profile dispatch
  Mods\Services\DCSCrew\Common\
    CrewWindow.dlg                     the crew window (one for all aircraft, retitled)
    StripMap\                          strip map (Lua + Python helper)
    ATC\                               ATC contact (ATCContact.lua), Divert / vectors for any aircraft (ATCVectors.lua)
    Altitude\RefAlt.lua                reference-altitude calls
    Wheel\                             menu-wheel pictures
    Tools\                             "Add beacon sound.pyw" + Y_morse_code.ogg
    mist_4_5_127.lua                   MIST, loaded into missions with the crew script
    Sounds\                            clips both aircraft use (+ volNN copies)
  Mods\Services\DCSCrew\Aircraft\Mosquito\
    profile.lua                        Mosquito profile
    Mosquito_NavigatorAI.lua           mission script (Navigator v3.29)
    Radio\R1155.lua, Radio\T1154.lua, Autopilot\AltHold.lua, Fuel\Tanks.lua
    MosquitoAuto\                      bomb panel + MosquitoMagVar (stand-alone hooks, loaded by the core)
    Sounds\                            Mosquito-only clips and volNN copies
  Mods\Services\DCSCrew\Aircraft\UH-1H\
    profile.lua                        UH-1H profile
    Huey_CopilotAI.lua                 mission script (Copilot v0.13)
    Radio\HueyRadios.lua, Crew\CrewCalls.lua, MagVar\HueyMagVar.lua
    Sounds\                            UH-1H-only clips and volNN copies
  Mods\Services\DCSCrew\Aircraft\OH-6A\     (v1.10)
    profile.lua                        OH-6A profile (P.devices = the cockpit device ids)
    OH6_CopilotAI.lua                  mission script (Copilot v0.09)
    Radio\OH6Radios.lua, Crew\CrewCalls.lua, MagVar\OH6MagVar.lua, Autopilot\AltHold.lua (v1.11)
    Radio\OH6ModDefs.lua               (v1.35) reads the OH-6A mod's own devices.lua / command_defs.lua
    Sounds\                            OH-6A clips (UH-1H copies + new) and volNN copies
  Sounds are looked up in the aircraft's Sounds\ first, then in Common\Sounds\
  (volume copies the same way: Aircraft\<type>\Sounds\volNN, then Common\Sounds\volNN,
  then the full-volume file).

ADD AN AIRCRAFT
  Make Mods\Services\DCSCrew\Aircraft\<Type>\profile.lua returning a table; the core
  finds every Aircraft\*\profile.lua at start, sorted by the profile's order
  field (v1.08; then folder-name order). The first is the main-menu default. Fields:
    order          sort position (Mosquito 1, UH-1H 2, Mi-8MT 3, OH-6A 4, SA342 5)
    sandboxFirst   (v1.30) true: the crew always runs in the client world (Common\Client),
                   also in single player and as host; no mission-environment crew
    sandboxLosses  (Middle Way r1) what SP loses when "Crew runs in" is Sandbox:
                   { { short = "F10 marks", text = "..." }, ... } (crew-window line / message)
    key            config table name and log tag, e.g. "Mosquito"
    label          short name for the window / log ("Aircraft: ... (label)")
    crew           crew member name (menu title, log lines), windowTitle (window title)
    match(type)    true for the DCS unit type names of this aircraft
    missionVersion, missionGlobal, verFormat   crew-script version check
    loadErrorLabel name used in "... load error" log lines
    flags          flag numbers: SOUND, MIST, NAV, PRESENT, NAVVER, TEXT_ACK, TEXT_SEQ,
                   TEXT_LEN, MENU_CMD, MENU_RESEND (+ optional CUE, BOMBRUN, VEC_*);
                   textData = first flag of the text block. Use a free flag range.
    soundIds       list: flag SOUND = n plays soundIds[n]
    flagTest       { id = n, expect = "..." } for the Options flag test
    voiceGlobal, dfGlobal, dfUnitType          voice-request global, DF beacon settings
    only           { key = "onlyIn...", missionOnly = bool } window only in this aircraft
    stripMap       { kneeboard, speed, routeResend, divFlag, crew, noRouteText }
    hotkeys        { { config = "...Hotkey", action = "...", label = "..." } }
    configDefaults this aircraft's settings (saved in config.<key>)
    altimeterArgs  reference-altitude pointers: { 100 ft, 1000 ft, 10,000 ft } cockpit
                   args, or (v1.08) { fine, coarse, metres = true } for a two-pointer
                   metric altimeter (fine 0-1000 m, coarse 0-10,000 m; read in ft)
                   (v1.12) drums = "smooth" (default) / "odometer" / "auto" for
                   counter drums in place of the 1000 / 10,000 ft pointers ("auto" is
                   learned in flight; the OH-6A uses it)
    freshConfig(own), fixConfig(view, own), divertHz(f), loadNote(...)   optional
    oldName, oldHook, oldConfig                old mod to warn about / migrate from
    standalone(C, oldHookFile)                 optional stand-alone hooks at hook load
    create(C)      returns the aircraft instance (all optional): load, frame, everyFrame, leave,
                   hotkey(action), onText, onExtraFlag, statusLines, statusExtra, settingsInfo,
                   radioInfo, radioSelect, radioSelLabel, radioCycle, radioOpenHint, tuneFromBox
                   (see the two profiles for the arguments)
  The crew script goes next to profile.lua (navigatorFile setting), sounds in its Sounds\.

MISSION FLAGS
  Mosquito 7701-8531, UH-1H 8701-9531, as in MosquitoCrew / HueyCrew (the mission scripts are unchanged).
  Mi-8MT 9701-10531 (v1.08: the UH-1H's + 1000; 9727 = outside air temperature for the hover call).
  OH-6A 10701-11531 (v1.10: the UH-1H's + 2000; 10727 unused; v1.11: 10703 = 1 while the copilot has control).
  SA342 11701-12531 (the OH-6A's + 1000, in the client world only; 11703 = 1 while the copilot holds the hover).
