# DCSCrew

**AI crew members and strip maps for DCS World.**

DCSCrew is a free mod that gives selected DCS aircraft a voiced AI navigator or copilot, and gives every aircraft a pre-GPS style strip map. The crew does what a navigator or copilot did before moving maps: steering calls along your route, tuning the radios, watching the engine and flight limits, and working out a diversion when plans change. You give orders through a radial wheel, as with Jester or George.

## Aircraft and crews

| Aircraft | Crew | Highlights |
| --- | --- | --- |
| Mosquito FB Mk VI | Navigator | Navigation calls, R1155 / T1154 radios, bomb run with corrections and a "bombs away" call when the bombs actually drop, impact report, engine limit and engine failure calls, altitude and wings-level hold, fuel and tank reports |
| UH-1H Huey | Copilot and crew chief | Navigation, radios, approach and hover calls, limit calls, drift calls from the crew chief, LZ brief |
| Mi-8MTV2 | Copilot and flight engineer | Navigation, R-863 / R-828 / Jadro / ARK-9 / ARK-UD radios, approach and hover calls, limit calls, fuel readouts |
| OH-6A Cayuse (community mod) | Copilot | Navigation, UHF / FM / ADF radios, limit calls, altitude and wings-level hold |
| SA342 Gazelle (M, L, Mistral, Minigun) | Copilot | Navigation, radios, NADIR entry, hover hold, level-flight hold, Follow Viviane / Athos |
| Any other aircraft | No crew | Strip map with your route, Refold/Divert maps, stopwatch, radar vectors |

Every crew speaks its calls aloud and shows them as text. The crew can be switched off per aircraft on the DCS Options > Special > DCSCrew page.

## Features

- **Strip maps for any aircraft**: a per-leg, track-up strip map with minute marks for watch-map-ground navigation, built from your mission route (or the F10 route tool's "New route" in a dynamic slot). Map choices: your own MBTiles files, the map's own DCS charts (the F10 map's artwork, no download needed), or a terrain relief map with contours, towns and airfields drawn from DCS's terrain.
- **Diversions**: Refold/Divert draws a new strip map from your position to the nearest airfields or ships; in crew aircraft the crew handles it.
- **Radar vectors**: call ATC (or a ship with a helideck) on the radio, then request vectors; a simulated controller brings you to a 3-mile final with headings, distances and QFE.
- **Crew calls**: steering and turn cues, limits (torque, temperatures, overboost, overspeed), drift and hover calls, LZ briefs, fuel states.
- **Taking control**: in the Mosquito, OH-6A and Gazelle the crew can hold altitude and wings level; the Gazelle copilot will hover for you.
- **Mission bridge**: in single player and on your own server, F10 map marks, flares, DF beacons and hit / gunfire calls.
- **Multiplayer**: the crew and strip map also run as a client on other servers (without the mission bridge).

## Installation

1. Download the latest zip from [Releases](../../releases).
2. Copy its two folders, `Mods` and `Scripts`, into `Saved Games\DCS\` (merge with the folders already there). Nothing in the DCS game folder is changed.
3. Double-click `Mods\Services\DCSCrew\Set up autoexec.cfg for DCSCrew.bat` once. It adds the two entries the mission bridge needs to `Config\autoexec.cfg`, keeps your own entries and makes a backup first.
4. Start DCS. Settings are on DCS Options > Special > DCSCrew.

Default keys: **Ctrl+V** opens the crew window and wheel, **Ctrl+Shift+V** opens the strip map. Both can be changed.

The strip map uses the Python that comes with DCSCrew. Only if it doesn't run on your PC, use `Install Python for DCSCrew.bat` in the same folder.

## Manual

The full manual (`DCSCrew_Manual_1.0.docx`) covers every menu, call and setting per aircraft, plus troubleshooting. `Saved Games\DCS\Logs\DCSCrew.log` shows what DCSCrew is doing; please attach it when you report a problem.

## Licence

DCSCrew is free for personal, non-commercial use with DCS World. Do not sell it or include it with paid products. It is not affiliated with Eagle Dynamics or with the developers of the aircraft modules. Third-party parts keep their own licences: the MIST scripting library, the crew voices made with ElevenLabs text to speech, and a portable Python 3.12 with Pillow. Map tile files you add are subject to the terms of their source.

## Version history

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
- Strip map: the Follow button now reads "Following" while following; click it again to stop (it reads "Follow" again).
- Wheel menu: the "Divert" submenu is now called "Nearest". Its items are unchanged (Divert Beacon, R1155 to Divert, etc.).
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

- Strip map helper (v0.35): with Windows Terminal as the default terminal, DCS start no longer leaves a blank cmd.exe tab open. The helper closes the cmd.exe that DCS started it from, and only that one; a cmd window of your own is never touched. helper_log.txt says what it did. To keep the old behaviour, set DCSCREW_KEEP_CMD=1 or put an empty keep_cmd.txt in Saved Games\DCS\DCSCrew\StripMap.
- Crew call settings, DCS Options > Special > DCSCrew (all aircraft, from the next mission): "Sideslip call sensitivity" Low (10 s) / Med (4 s, default) / High (2 s) - how long the slip ball must stay off centre before a pedal call (it was always 2 s; config ballThresholdTime). "Sideslip calls off" starts them off. "Turn for track" 10 / 20 / 30 deg (default 10, as before; config turnForTrackDeg) - how far the track may be off the bearing before "Turn left / right for track". "Turn for track calls off" starts those off. In flight the wheel's Settings > Sideslip Calls and Settings > Turn Cues switch them on and off. The Mosquito navigator's sideslip monitor has no hold time, so only the off box applies there.

## v1.36 (built 16 Dec; not yet tested in DCS)

- Special page, "Crew runs in": the drop-down shows Auto / Mission scripting / Sandbox again. In v1.35 DCS's own translation dictionary turned "Sandbox" into "Bunker 1". The page's labels (Units, Clock, tile "Automatic" and the rest) are now plain English and no longer go through DCS's translation.
- Strip map helper (v0.34): it no longer rebuilds an old request when it starts, keeps its heartbeat going during a build, and runs each build in its own process with a 120 s limit. A crash, memory error or time-out shows a message in the window, and the helper keeps running. Very large or unindexed .mbtiles files (for example a 9 GB zoom-14 file) no longer stall builds. Files for other theatres are not read, queries use the tiles index, and a file that is too slow is skipped with a line in helper_log.txt. If the helper is dead, DCSCrew starts it again at build start, at mission load and on return to the menu. While it waits, the window says "Strip map helper isn't running - double-click StripMap helper.pyw (folder)".
- Gazelle: the single-player mission bridge now starts whenever the crew runs in the sandbox in single player or as host. That covers the Gazelle's sandbox-first mode (Crew runs in Auto too) as well as Sandbox on the Special page; in v1.35 it started only for the Special page setting. So the Gazelle now has F10 marks (TGT / LZ / DF), Divert > Divert Beacon, Radio > ADF to DF Mark, Divert > Signal Flares and "We're hit" / "Taking fire". There is still no bridge on a multiplayer client or in a protected mission; those items then answer "not available". DCSCrew.log says whether the bridge is up and why not (`mission bridge: up (...)` / `mission bridge: not started - multiplayer client` / `... protected mission`). The load line now says `(Common\Client, sandbox-first, mission bridge up)` instead of "protected mission".

## Middle Way release 2 (not yet tested in DCS)

Toni's decisions of 16 Dec. Offline tests only (`test/common/mission_bridge_test.py`).

- Single-player mission bridge. In Sandbox mode (Special page "Crew runs in: Sandbox") in single player and as the host, the crew still runs in the client sandbox, but a small mission-side agent (`Common\Client\MissionBridgeAgent.lua`, sent once per mission through the mission scripting state) does what only the mission can do:
  - F10 map marks: the crew reads the DCT / IP / TGT / LZ / PZ / HOME and DF<freq> marks again and draws its own (Nearest; Mosquito: AUTO TARGET).
  - Divert > Signal Flares.
  - DF beacons (radio transmitters): DF<freq> marks, Divert > Divert Beacon, Radio > R1155 / ADF to DF Mark. They are point transmitters, with no DF truck.
  - Hit and shot events (Toni, 16 Dec): "We're hit", "Taking fire" for gunfire, AAA, shots and hits, and the Mosquito's bomb impact reports (the agent keeps the bomb, and the navigator follows it to the ground through the bridge). With the bridge up, the client world's own "missile closing" shot event is off, so a missile is called once.
- The agent only runs a fixed list of calls (marks, flares, transmitters) and forwards the shot, hit, shooting-start and mark events, with the units as name, side and position.
- No bridge in a protected mission, on a multiplayer client or for the Gazelle. There, those items say "not available" as in release 1.
- The once-per-mission note lists only what is really lost. With the bridge, that is airfield captures during the mission (plus missile / threat calls if object export is off). Crew texts stay in the DCSCrew message box, with nothing in the DCS message area (Toni, 16 Dec); that is no longer listed as a loss, with or without the bridge.
- Status > Damage is gone for every aircraft and in every mode. The F10 radio menu was already gone in v1.28; the crew window and the wheel are the only menus. "We're hit" stays.

## Middle Way release 1 (not yet tested in DCS)

DCS Options > Special > DCSCrew has a new drop-down, "Crew runs in" (all aircraft, beside the strip map clock). It is read at mission start, so a change applies from the next mission.

- Auto (default): as before. The crew runs in the mission scripting environment in single player and as the host. On a multiplayer client, or in a protected (encrypted) single-player mission, it runs in the client sandbox.
- Mission scripting: in release 1 the same as Auto. It keeps the mission environment when a later release makes Auto run in the sandbox.
- Sandbox: every crew runs in the client sandbox in single player and as the host too, the way the Gazelle does. That is the same crew script, with flight data from Export, cockpit tuning through GetDevice, voices played by the hook and texts in the DCSCrew message box. One log line says so, e.g. "Huey: Crew runs in: Sandbox (Special page) - crew runs in client/sandbox mode (single player), mission environment not used".
- The Gazelle always runs in the sandbox, whatever this setting says.

In Sandbox mode some single-player features aren't available (release 2 brings marks, flares and DF beacons back through the mission bridge, except in a protected mission). When the mode starts, the crew window's status line and the message box list them once, and DCSCrew.log has the full list:

- Mosquito, UH-1H, Mi-8, OH-6A:
  - F10 map marks: DCT Marker (IP / TGT / LZ / PZ / HOME marks), DF<freq> marks, and the marks the crew draws (Nearest; Mosquito: AUTO TARGET). Helicopters: LZ Brief works for waypoints only. The waypoint box and the F10 point key still work.
  - DF beacons: Divert > Divert Beacon and Radio > R1155 / ADF to DF Mark. Divert > Tune Radios > R1155 / ADF to Beacon tunes the map's NDB within 5 NM of the divert field instead.
  - Divert > Signal Flares.
  - The "We're hit" call (no hit events). (Release 2: Status > Damage is gone in every mode.)
  - "Taking fire" for gunfire, AAA and hits. Missiles closing on you are still called while object export is on.
  - Airfields captured during the mission (sides as at mission start).
  - (Not listed since 16 Dec: crew texts show in the DCSCrew message box, not the DCS message area.)
- Mosquito only: bomb impact reports (no shot event for your bombs). The bomb panel opens from the hook, as on a client.

These items stay in the menu, and each one answers when you pick it (Toni, 15 Dec): "Copilot: Signal flares not available in Sandbox mode.", "DF beacon not available in Sandbox mode - Divert > Tune Radios > ADF to Beacon tunes the nearest NDB instead.", "No DF mark - F10 marks not available in Sandbox mode.", and in DCT Marker a "No F10 marks" item ("F10 map marks not available in Sandbox mode - use the waypoint box or the F10 point key."). LZ Brief with no LZ waypoint, the divert airfield ("no Nearest mark") and the Mosquito's AUTO TARGET mark say the same. After "Bombs away!" the Mosquito's bombardier says "Bomb impact reports not available in Sandbox mode." On a multiplayer client, Signal Flares now answers "... not available on a multiplayer client" too (it used to fire nothing).

The note is built from what the mission allows, once per mission. If object export is off, it adds the missile and threat calls and the moving ships in the divert list. If aircraft export is off, it says so first: the crew can't start until it comes on, and then the full note shows.

Sandbox also applies when you host a multiplayer mission (Toni, 15 Dec).

## v1.34 candidates (not yet tested in DCS)

Gazelle hover hold, Toni's request of 15 Dec: voice calls for the step commands. Tested offline only.

- Hover > Move Up / Move Down now say "Moving up." / "Moving down." (cp_moving_up.ogg / cp_moving_down.ogg), and Turn Left / Turn Right say "Turning left." / "Turning right." (cp_turning_left.ogg / cp_turning_right.ogg).
- Every click still moves the target at once. The call waits until there has been no click of that axis (height or heading) for crewHoverCallQuietS (1.2 s). It then plays once with the final target, and the text plays once with it ("Copilot: moving up to 50 ft", "Copilot: turning right to heading 140"). Five Turn Right clicks give one "Turning right" after the last one.
- A click the other way within the quiet period restarts the timer, and the call follows the net change. If the net change is zero (for example up then down), there is no call. Height and heading are timed separately.
- "That's as low / high as I go" at a height limit is still said at once. A click that the limit stops completely gets no "Moving" call.
- No call comes after the hold has been handed back (Control, a safety exit). The log sums the clicks, for example "step calls: heading 5 right, 0 left = +50 deg applied, target 140.0 - call cp_turning_right.ogg".
- Level Flt has no step items (unchanged): Move Up / Down and Turn Left / Right exist only in the Hover submenu and are refused during Level Flt.

Gazelle hover hold and Level Flt, Toni's v1.33 log (15 Dec): the pilot's own controls overriding the copilot. Tested offline only.

- In Toni's log the pedals did not answer: the yaw offset sat at +0.300 with no yaw rate and the heading frozen, and v1.33 read that as "reversed" and flipped the sign. Now "not answering" is told apart from "reversed". Not answering means the arg is off the command sent, or (in the hover) the yaw command is 0.15 or more from trim for 2 s, the yaw rate is under 0.3 deg/s and the heading is 3 deg or more off and not closing. The sign is never flipped for it.
- On any axis (cyclic pitch / roll, pedals, collective), if the stick arg (74 / 71 / 266 / 104) stays off the copilot's command for 0.5 s, he says "Boss, I have control. Hands off the controls please." (cp_hands_off.ogg, with text). He says it once per event, with crewHoverHandsOffRepeatS (8 s) before it is said again. The log names the axis.
- He keeps control. Your input never hands it back. Pedals: the yaw goes back to trim, he keeps holding position and height, and he tries the heading hold again every 2 s or when arg 266 is back on his command. He resumes silently when the heading answers. Cyclic / collective: that axis keeps its last command (no wind-up), and the other axes keep flying.
- If the override lasts crewHoverOverrideBlockS (10 s), he says the normal "You have control" with the reason (for example "the pedals are still overridden"), and the magnetic brake goes back on.
- The "reversed" check remains, but only for a yaw rate opposite to the push while the pedals answer.
- Arg 266 and arg 104 are now in the per-frame trace and in the 4 Hz raw lines.
- The low-limit line ("5 ft is as low as I go - you land it") is now voiced, at once and on every press, together with the text. If the limit shown is 5 ft, he plays cp_low_limit_5ft.ogg ("Five feet is as low as I go. You land it."). Any other limit, including metric, gets cp_low_limit.ogg ("That's as low as I go. You land it."). It is not part of the step-call quiet period.

Gazelle Level Flt and probe, Toni's log of 16 Dec (v1.33, Special "no trim" with a springless stick). Tested offline only.

- crewLevelProbeGuess now defaults to "last" (the last Level Flt offset of the flight, else c = 0). With his setup c is 0 in both hover and cruise. The old "centered" default sent the cyclic to centre (0.30) for about 60 ms on engage 1. "centered" is still available for a sprung stick with the magnetic-brake trim.
- The probe no longer declines on arg lag. In his engage 1 the roll arg had not moved 3 frames after the command, and the probe said "doesn't answer"; his pitch arrived on the 4th frame. Now a command that should move an arg (including the first one) gets at least 6 frames and 0.15 s before it is judged. That adds about 50 ms to a probe.
- Level Flt pitch authority is raised from 0.15 to 0.25. Engages 2 and 4 sat at the 0.15 limit while the frozen climb power turned into speed. The pitch target is still kept within 8 deg of the engage attitude.
- The "cyclic (pitch) is at my control limit" handback now needs the altitude error to be growing as well (1 m from its smallest since the limit was reached). Engage 4 had been handed back while the altitude error was closing.
- Altitude capture (Toni approved): if he engages at more than 200 fpm climbing or sinking, he says "levelling off", brings the VS to zero and holds the altitude where it got there. Once level he says "Copilot: levelling off, holding X ft". crewLevelCaptureFpm 0 turns it off.

Strip map, Toni's report of 15 Dec: no terrain (all grey tiles) for a very close waypoint. Tested offline only.

- The zoom now comes from the levels the tile file really has, not from its metadata. A file whose metadata claims a deeper zoom than its tiles (or has no maxzoom, which counted as 18) no longer gets a map built at a zoom with no tiles.
- Each leg uses the deepest real zoom with tiles at the waypoints and around the leg. Where that level has gaps it drops a level.
- A very short leg is built at the deepest real zoom and scaled up. The track line, the waypoint circles and the minute marks stay at their normal size and in the right place. The map is not sharper than the file's deepest zoom.
- dcs.log: the "strip map: build ... ok" line ends with "| zoom: z12 (tiles 8-12, metadata 8-16), 12 tiles found, 0 missing, scaled x58.3 - metadata maxzoom 16 but tiles to 12" (per leg on a route build).

## v1.33 candidates (not yet tested in DCS)

Gazelle, after Toni's DCS test of v1.32 (single player). The hover was fine, but every Control - Level Flt engage at 100-110 kt was declined with "the cyclic (pitch) moves the wrong way". The decline then left the pitch command at -1.000 (full forward cyclic), and the nose dropped (-1164 fpm at 132 kt). These fixes are tested offline only.

- Cause: in cruise the magnetic brake trims the stick well forward. The arg reads about 0.36 off the command (in the hover about -0.08), and your joystick was within 0.016 of centre on all five engages. The copilot's first command used the hover's offset, so it was 0.45 off. The cockpit stick arg moves at most about 0.15 per frame, so the probe's quick "first read that moved" caught it part-way. It got an offset of +0.067 every time (your arg + 0.150 at all 4 engages). The next read then looked like "the wrong way". The restore drew a line through that half-way read, got the wrong slope, and drove the command to full forward. FMAG switching is not the cause: engage 4 had FMAG already off and failed the same way. With the per-frame limit, the offline stand-in reproduces your log exactly (0.533 / 0.683 on engage 1, 0.468 / 0.585 on engage 4, then -1.000).
- SAFETY: a decline (or Control during the probe) now puts each axis on ONE estimate of where you had it, and never sends more than 0.05 from it. The estimate is the verified command; else the fixed slope through the last settled reading; else, if the readings disagree with the slope, the first command. He never follows the arg. If an axis isn't exactly back, he leaves it on the estimate, stops, and says "I put the cyclic back where I think you had it - move your cyclic to take it back."
- Probe: a "first read that moved" only counts if the move is under 0.12 (one frame - the hover's case, unchanged). A bigger move waits for steady reads. A correction must agree with the fixed slope, else he declines without correcting further. The offset limit is 0.6 (was 0.35; your cruise trim was 0.36). Offsets are now kept per mode (hover / Level Flt).
- Level Flt only: the first cyclic command assumes your joystick is centred (crewLevelProbeGuess "centered"; "last" = the last Level Flt offset). After FMAG goes off he waits until the stick args are steady (0.3 s within 0.004, at most 1.5 s, else he declines without sending anything). The hover is unchanged: no wait, same first command.
- Log: the stick args 74 / 71, the commands sent and the FMAG arg every frame for the first 1 s of every engage ("trace +0.017 s ..."), and 0.5 s more when a decline starts. Every restore command and its estimate are logged.

## v1.32 (not yet tested in DCS)

Gazelle hover hold, after Toni's DCS test of v1.31 (single player). Engage 1: the probe took the cyclic's small trim offset (the arg reads about 0.09 off the command) for a "mirrored" axis and left a bogus roll base of +0.245, beyond the 0.2 authority: 22 deg of bank and a 30 m slide before the exit. Engage 2 reused that wrong mirror for pitch and roll. These fixes are tuned on an offline stand-in only.

- Probe without guessing: the mirror switch and the slope learning are gone. Each axis has a FIXED slope from your v1.30 log (pitch arg = -1 x command, roll +1, pedals +1, collective -0.5 with offset +0.5); at each engage the copilot only finds the offset c (arg = k x command + c). He first sends the command that should put the arg exactly where you have it (with the c from the last good engage this flight, else 0), waits until the arg has settled (2-3 steady frames), computes c from what he reads and corrects. Nothing is carried over from a failed engage. The log lists the offsets found ("probe done in N ms: offsets c pitch ..., roll ...").
- Checks: a small test step on each axis must move the arg the way the fixed slope says (not the other way, not under half or over twice as much), and |c| must stay within 0.35. If not, he declines with the reason ("I can't take control - the cyclic (roll) moves the wrong way ... You have control") and first puts every control back exactly where you had it; he never leaves a mirrored or made-up command in place. He also declines before sending anything if a control's position can't be read.
- New early exits: in the first 3 s after "I have control" he hands back if the bank or pitch moves more than 8 deg from where it was at engage or rolls / pitches faster than 15 deg/s ("it's diverging"). At any time: if the roll or pitch cyclic sits at his control limit for more than 1 s while that axis keeps going away, he hands back ("the cyclic (roll) is at my control limit and we're still going away").
- Tighter exits: bank 20 deg (was 30), pitch 15 deg (25), 15 m off the point (30). Height 15 m unchanged.
- Roll / pitch gains re-checked against your v1.31 log: roll Kp 0.006 / Kd 0.003 / Ki 0.012 (v1.31 0.004 / 0.0018 / 0.012), pitch 0.02 / 0.006 / 0.012 (0.025 / 0.008 / 0.012). On a model fitted to your engage 1 (with its control lag) the v1.31 roll loop was poorly damped (25 deg phase margin); the new gains give about 3.5x gain margin and 50+ deg phase margin on both axes.
- Unchanged: gates 6 kt / 200 fpm, collective direction from the probe, the softer pedals, the oscillation guard, the 4 Hz raw log for 20 s.
- Menus renamed: the wheel's top-level item is now "Control - Level Flt" (the wheel shows "Control Lvl Flt", its 15-character limit) and the Hover submenu's item is "Hover Control". Either one hands back whichever hold is active; the hover hold and Level Flt never run together.
- Magnetic brake (Toni's calls): at engage the copilot switches the magnetic brake (FMAG) OFF if it is on - "I have control, turning off the magnetic brake" - and at every handback (Control, a safety exit or a decline) back ON - "You have control, magnetic brake is back on". If it was already off he says so and leaves it off ("the magnetic brake stays off, as you had it"); if you left the Gazelle he doesn't touch it. The voice clips for the brake words are not made yet (text only; "I have control" / "You have control" still play). Holding the stick trimmer instead is opt-in only (crewHoverBrakeMethod = "trimmer") and untested: it falls back to FMAG if the trimmer can't be pressed, the probe fails with it held, or the cyclic doesn't answer in the first 3 s (then FMAG for the rest of the flight).
- New: Control - Level Flt, a port of the OH-6A autopilot's altitude hold. In forward flight at 40 kt IAS or more, bank within 30 and pitch within 20 deg, the copilot holds the altitude at engage with the cyclic pitch (vertical-speed-led), levels the wings with the cyclic roll and damps the yaw with the pedals; the collective is frozen where you had it. Your own stick, collective and pedals are ignored; only the Control items give it back. He lets go below 30 kt, past 30 deg bank or 20 deg pitch, if a cyclic axis stays at his control limit while it keeps going away, on low rotor / NG or lost data. Gains: the OH-6A's scaled to the Gazelle stand-in where that keeps a margin (roll 0.006 / 0.003 / 0.004, gain margin 3.6, phase margin 96 deg); the scaled OH-6A pitch gains have no margin on the Gazelle stand-in (its pitch answers 0.28 s late), so pitch is set from the margin analysis (0.018 / 0.007 / 0.006, gain margin 3.2, phase margin 74 deg); pedals scaled by the pedal power (x2.9).
- Firmer position hold (your 2.7 m/s engage drift went 7.5 m out and crept back with about an 8 s time constant): position gain 0.18 (0.12), up to 1.5 m/s back (1.0), wind integral 0.05 (0.04), tilt up to 6 deg (5). On the stand-in the same drift is back under 1 m in 8.5 s (10.5 s) and a steady side wind leaves 0.05 m (0.22 m); the outer loop costs a little margin (nominal roll phase margin 61 to 53 deg, gain margin 3.7 to 3.5).
- Offline stand-in (test/gazelle/hover_hold_test.py) fitted to your engage 1: the arg reads 0.09 off the command on pitch and roll and shows a command 1-3 frames late, roll 500 deg/s2 per unit of command (about 90 deg/s apparent), pitch 184; replayed with your logged commands it gives your bank within 0.4 deg RMS and your pitch within 0.1 deg. New tests replay engage 1 and engage 2 (also after a failed engage 1) at 20 / 30 / 60 fps: the first command is off by at most the 0.09-0.11 offset, on your position within 100 ms, no mirror and no bogus base.

## v1.31 (not yet tested in DCS)

Gazelle hover hold, after Toni's first DCS test of v1.30 (single player): both engages ended after about 5 s with "the attitude is beyond my limits", the roll swinging wider each time (bank 3, -1.7, 8.1, -10.6 deg ... past 30), and the collective first went the wrong way. These fixes are tuned on an offline stand-in only.

- Gates: he takes control below 6 kt ground speed and 200 fpm up or down (were 3 kt and 100 fpm). A saved config with the old 3 / 100 is moved to 6 / 200 once; values you changed by hand are kept.
- Collective direction: in the Gazelle a + collective command moves the lever DOWN (the log: arg 104 = -0.5 x command + 0.5). The copilot now takes the collective's direction from his probe at every engage (arg 104 up = lever up, as the torque showed), default `crewHoverCollSign` = -1; a value you set in the config still wins. Pitch, roll and pedals keep their settings (logged as ASSUMED).
- No collective jab at engage: the probe's first guess is now what your log measured (pitch arg = -command, collective -0.5 x command + 0.5). If a guess is ever wrong, he sees the control move on the next frame and corrects it at once (v1.30 held the wrong value for 0.12 s; on your first engage that was the collective at +0.31 with your lever at -0.31).
- Roll / pitch: much softer, better damped loops. Roll Kp 0.004 / Kd 0.0018 / Ki 0.012 (was 0.06 / 0.012 / 0.03), pitch 0.025 / 0.008 / 0.012 (was 0.06 / 0.012 / 0.03), cyclic authority 0.2 (0.25) and rate 0.6/s (0.4/s), a faster rate filter (0.05 s, was 0.1 s); the position loop gentler: max tilt 5 deg (8), max speed 1 m/s (2), PosK 0.12 (0.25), VelK 0.5 (0.6), VelKi 0.04 (0.08), tilt rate 4 deg/s (6). Pedals: Kp 0.05 / Ki 0.012 (0.1 / 0.02; they held heading within 0.6 deg in your test, the lower values keep them steady if the pedals are up to 3x more sensitive than assumed).
- Oscillation guard: if the bank (or pitch) swings back and forth three times in a row, each swing bigger, he halves that axis's gains and logs it; if it keeps growing he hands back early ("the roll is oscillating"), before the 30 degree exit.
- Log: for the first 20 s after "I have control" a raw line 4 times a second (was once a second), now with the pitch and bank rates and the P / D / I parts of every loop.
- Offline stand-in (test/gazelle/hover_hold_test.py) made more like the Gazelle: 0.15 s control lag, rate-type and lightly damped roll. With the v1.30 gains it swings like your log (bank peaks -2.3, 3.4, -19.0, 28.9 deg); with the new defaults it holds from 0.3x to 3x the assumed control sensitivity.

## Gazelle (not yet tested in DCS)

A copilot for the Polychop SA342 Gazelle (community mod), one profile for every variant (SA342M, SA342L, SA342 Mistral, SA342 Minigun). Ported from the OH-6A copilot, same voice (the OH-6A clips where the words are the same; no French accent). Nothing here has been flown in DCS; every cockpit argument, device id and limit is ASSUMED from the Gazelle's own Lua files, the manual and Chuck's guide, and the log says what the copilot read.

- Sandbox-first (Toni, 15 Dec): the Gazelle crew runs only in the DCSCrew client world (Common\Client), in single player, as host and as a multiplayer client alike, even when the mission environment is reachable. One log line says so: `Gazelle: sandbox-first - crew runs in client/sandbox mode (single player), mission environment not used`. It uses LoGet* / LoSetCommand / GetDevice / Export world objects and the ATC contact from radio messages only; no `net.dostring_in('mission')` crew, no F10 menu, no F10 marks, no DF beacons, no flares, no trigger text. It should carry over to the Middle Way plan unchanged (the crew already lives in the sandbox; a later mission bridge would only add the extras below).
- Crew calls: approach 500 / 300 / 200 / 100 / 50 ft (metric 200 / 100 / 50 / 20 m), vortex-ring warning, drift calls and "Skids down" in the hover, "Hovering at NN percent", limits: torque over 95 % (the Gazelle's torque lamp), T4 over 550 C, NG over 44,300 rpm, rotor over 430 or under 360 / 330 rpm. "T4 high" and "NG high" are text only (no clip yet); no N2 call (single-shaft Astazou).
- Radios: VHF AM (TRAP 138A), UHF (TRA 6031), FM (PR4G, its 8 mission presets only) and the ADF (Nav 1). The copilot first tries the set's own set_frequency, then the knobs: VHF frequency dials, UHF keypad (as the manual's "2-5-1-0-0-0-VLD"), FM channel selector, ADF knobs. Intercom transmit buttons for VHF / FM / UHF. v1.29 read-back ("Radio tuned to ...").
- As the OH-6A: magnetic variation, crew window and wheel menu, strip map, radar vectors with an ATC contact, DCT Waypoint, DCT Marker (the markers an MP client has: crosshair Capture / waypoint box, no F10 marks), Divert lists and Tune Radios (VHF AM to ATC, ADF to Beacon = nearest NDB), units, MP client.
- Hover hold (Toni, 15 Dec): in a stable hover pick "Control" (top of the wheel or Hover > Control) and the copilot says "I have control" and holds the ground position, the height above the ground at that point and the heading. Hover > Move Up / Move Down change the height by 10 ft a click, Turn Left / Turn Right the heading by 10 degrees; clicks add up and he moves there smoothly. "Control" again is the only way back ("You have control"): your own stick, collective and pedal movements are ignored, so there is no accidental handover. He declines (with the reason) unless ground speed is under 6 kt, vertical speed under 200 fpm (v1.31; v1.30: 3 kt / 100 fpm), height under 150 ft and the helicopter roughly level. He hands back by himself (with the reason) if the own-aircraft data stops (destroyed, crew dead or ejected), the rotor or the engine fails, the attitude gets extreme (bank over 20, pitch over 15 degrees; v1.31: 30 / 25), he is pushed more than 15 m (v1.31: 30 m) off the point or 15 m off the height, on touchdown, an axis turns out reversed twice, (v1.31) the roll or pitch keeps swinging wider after he has halved its gains, or (v1.32) it diverges in the first 3 s or a cyclic axis stays at his control limit while it keeps going away. He uses his own control loops through the joystick axis commands (Export.LoSetCommand), never the Gazelle's CVS auto-hover or autopilot modes, and probes each axis at engage; the log has the axis directions and readings. When he hands back, the controls stay where he left them until you move them.
- Not in the Gazelle (sandbox-first): reading F10 marks (DCT Marker from F10 marks), DF beacons (Divert Beacon, ADF to DF Mark), Signal Flares and "We're hit", DCS trigger text, any crew state in the mission environment.

## v1.30 (not yet tested in DCS)
- Strip map Prev Leg / Next Leg (crew aircraft): the shown leg's end waypoint is the
  strip map's nav target as soon as the crew's DCT Waypoint command is sent. No more
  30 s wait for the crew to confirm: however late the crew's new target comes back,
  it builds no diversion map. Several quick clicks: the last one wins, no map for any
  of them. If the command can't be sent (crew stood down, no menu yet), nothing
  changes. Any other new target (DCT Waypoint or DCT Marker in the wheel, NEAREST, a
  pasted or manual waypoint) still draws its diversion map. Host and multiplayer
  client alike.
- Strip map helper: the empty command window (a Windows Terminal tab, when that is
  the default terminal) that still stayed open from DCS start in v1.29 should now
  close. Helper v0.33 and the per-build stripmap.py start a detached copy of
  themselves and the first copy quits at once, so nothing holds the window. A
  running v0.32 helper is replaced at DCS start. A brief flash may remain.

## v1.29 (not yet tested in DCS)
- Strip map helper: the empty command window that stayed open from DCS start is
  gone. The helper (and the per-build stripmap.py) now starts without sharing that
  window's console (`start "" /MIN`, was `/B`), so the window closes at once. Closing
  that window used to stop the helper; there is nothing to close now. A brief console
  flash from DCS starting the command may remain.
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

- Stopwatch window: a small arrow at the lower right of the clock face hides the text
  panel (title, Hide, readout, state, hint); the window shrinks to just the clock
  (164 px wide), the arrow then points right and brings the panel back. The window
  keeps its left edge and stays on the screen; the choice is saved
  (`stripMapClockPanel`, default shown). With the panel hidden, Hide goes with it: use
  the arrow first, or Show/Hide Stopwatch on the strip map, or the Special page. The
  text boxes now have a 30 % dark background (were about 60 %); the text is unchanged.

## v1.28 (not yet tested in DCS)
- No F10 radio menu any more (Other > Navigator / Copilot) in all four aircraft:
  Mosquito Navigator, UH-1H, Mi-8 and OH-6A copilot. Use the crew window's menu
  wheel (Ctrl+Shift+n): same items, same commands, and DCT Marker / DCT Waypoint /
  divert lists rebuild there as before. Single player, multiplayer host and
  client alike. A crew script started from a mission without the DCSCrew mod
  now has no menu.
- One key for the crew window and its menu: the Window key (Ctrl+Shift+n, or yours)
  shows the window on the wheel with the keyboard highlight, as the Menu key (W) did;
  pressed again it hides the window. The Menu key is gone: its box in the window's
  Options, its column on DCS Options > Special > DCSCrew and `navKeyMenu`. A / D / W / S
  (previous / next / select / back) are unchanged; "Keyboard menu: Off" shows the wheel
  without the highlight.
- Saved settings: `navKeyMenu` is dropped at load and logged. A saved Window key stays;
  where none was saved (top level, or that aircraft's own table), an old Menu key with
  Ctrl/Shift/Alt (e.g. Shift+q) that is no other DCSCrew key becomes the Window key. A
  plain-letter Menu key (w) is just dropped.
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
- Strip map helper v0.32: each build reloads `kneeboard_core.py` (and the other files of its folder) before `stripmap.py`. A v0.31 helper left running from the last DCS session failed every v1.24 build ("cannot import name 'draw_minute_marks'"). At DCS start the hook now reads the running helper's version from `helper_alive.txt`; if it is older than the bundled one it starts the bundled helper anyway, which stops the old copy. Log: "strip map: older helper vX running - starting vY". A helper that sees a newer copy's heartbeat stops, so only one copy reads `request.txt`.
- Minute marks: a small number beside each 1-minute tick (1, 2, 3, 4, 6, ...), on the same side as the 5-minute labels (unchanged). Numbers that would hit a waypoint circle or label, a 5-minute label or the next number are left out (short legs); the ticks stay. Window maps (route and diversion) and kneeboard pages.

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
- Multiplayer client: Divert > Tune Radios > ADF to Beacon (helicopters) / R1155 to Beacon (Mosquito) tunes the closest NDB within 5 NM of the divert target, from the map's `Mods\terrains\<map>\Beacons.lua` (a client can't run the DF beacon). No NDB within 5 NM, or no beacon list: nothing is tuned and the crew says so. Divert Beacon on a client says it isn't available there.
- Single player / host: Divert > Tune Radios keeps the DF beacon, but a divert beacon that is off is no longer tuned ("DF beacon at X is off - use Divert > Divert Beacon first").
- Radio menu: "ADF to Beacon" / "R1155 to Beacon" is now "ADF to DF Mark" / "R1155 to DF Mark" (wheel: "R1155 DF Mark"). It tunes the last DF mark only; with none it says "No DF mark yet. Put a DF<kHz> mark on the map". Divert > Tune Radios keeps the "to Beacon" item.
- DCS Options > Special > DCSCrew: a "Crew on:" row with a check box per crew (Mosquito Navigator, UH-1H, Mi-8, OH-6 Copilot), ticked by default. Unticked: that crew isn't loaded from the next mission (single player, host and client) - no voices, wheel items or Mosquito auto bomb panel; the strip map stays on its key. Logged "crew off for <type> (Special page)". Saved as `crewOn = false` under the aircraft in DCSCrewConfig.lua.
- Waypoint box (crew window of all four aircraft, under the wheel, and the strip map window): paste an F10 Alt+click coordinate block (Ctrl+V) or type one (N4155.2 E04151.5, decimal degrees, MGRS, Metric X/Z), pick a tag (None / TGT / IP / LZ / PZ / HOME), Check shows the position (lat/long, elevation, bearing °M / distance (°T if no variation) / time from the aircraft), Use makes it the Direct-to / divert point. With a tag the crew takes it as an F10 mark with that tag (Mosquito Bomb Run TGT / IP, helicopter LZ brief). Name "WPT n" or the typed label. SP, host and multiplayer client; no Export needed.
- F10 point key (DCS Options > Special > DCSCrew, `crosshairHotkey`, default none): shows a small crosshair in the centre of the F10 view; Capture reads the camera position into the box as "MARK n" (needs Export allowed for the player's aircraft, says so otherwise).
- New: Common\Waypoint\Coords.lua (coordinate parser, own MGRS to lat/long), Waypoint.lua, Crosshair.dlg. Crew window 480 x 610 on the menu.
- Strip map elapsed-time clock: a strip above the map (black face, minute marks 0-60, sweep seconds hand, minute hand). The knob at the lower left cycles start, stop, reset. It runs on DCS model time (stops while paused) and resets on a new mission or slot. Pictures are made by `Common/StripMap/Clock/make_clock.py`. Optional clock key on the Special page (default none); show / hide on the Special page or the strip map Options (Clock on / off). Window 424 x 898 with the clock, 424 x 732 without.
- Minute marks on the strip maps and the kneeboard pages: a tick each minute from the first waypoint at the planned leg speeds, every 5th labelled (diverts count from the origin).
- Strip map Options: the map list is clickable rows (8 per page, "More..." for the next page) instead of the read-only list and the drop-down button. Each click is logged. The Browse... button is gone; the path box and Use stay.
- The strip map helper (`StripMap helper.pyw`, bundled pythonw) starts when DCS starts (hook load), one copy only. Log: "strip map: helper started at DCS start". The old start points stay as fallbacks.
- Waypoint Check: the bearing from the aircraft is magnetic (°M, the strip map's variation: DCS magvar, else the per-map estimate), °T only when no variation is available.
- Versions: hook and entry.lua 1.24; the crew scripts keep their numbers (v1.24 additions: DF Mark, client NDBs, DCSCREW_WPT).

## v1.23 (not yet tested in DCS)

- Radar vectors: the controller's QFE text now has mmHg too, "QFE 29.92 inches (1013 hPa, 760 mmHg)" (mmHg = hPa x 0.750062, rounded). This applies in any aircraft (strip map Request vectors) and in the UH-1H, Mi-8 and OH-6A copilot's Vectors Final.
- Spoken QFE: in mmHg ("QFE seven six zero millimetres") when the aircraft's Metric/Imperial setting is Metric, and always in the Mi-8 (its altimeters are set in mmHg). With Imperial it stays in inches. An aircraft without a DCSCrew profile reads a top-level `units = "metric"` in DCSCrewConfig.lua (set on DCS Options > Special > DCSCrew, see below). The Mosquito keeps millibars.
- New clip: Common\Sounds\atc_millimetres.ogg ("millimetres", Ada, same treatment as atc_millibars) with vol20/40/60/80 copies.
- Crew menu: the wheel is the only layout. The boxes (list) layout and its Options button
  (Boxes / Wheel) are gone; a saved `menuStyle` (shared or per aircraft) and the boxes-only
  `menuHighlightBkg` / `menuHighlightText` are dropped from DCSCrewConfig.lua on load, and
  the wheel shows. Window: 480 x 558 on the menu, 480 x 306 with Options (no 480 x 256).
- Nothing was boxes-only: more than 9 entries page with the More slice (mouse or keys, it wraps
  round), the radio frequency and reference-altitude rows sit under the wheel, status replies
  flash in the title bar. New: a label cut to 15 characters shows its full name as the slot's
  tooltip. CrewWindow.dlg: no Menu10, no Prev / Next page buttons; the Options row
  Apply / Defaults / Flag test / Own a/c is spread over the freed space.
- Crew on a multiplayer client (someone else's server): the Navigator and the
  UH-1H / Mi-8 / OH-6A copilots run their unchanged crew scripts on your PC, in
  a sandbox in the hook (`Common/Client/`), with stand-ins for the mission API
  built from Export data, the terrain and the mission file. Voices play through
  `require('sound').playSound`, one clip at a time; crew text shows in a small
  box. Single player and your own server are unchanged.
- If the server doesn't allow own-aircraft export, the crew stands down (note in
  the crew window); the strip map still shows the mission route. Checked every
  3 s and on each slot change; a slot change starts a fresh crew.
- Not on a client: AI traffic and enemy units, F10 marks, DF beacons (radio
  transmissions), moving carriers / ships (parked decks only), the Mosquito
  bomb-panel automation. Many stand-ins are ASSUMED (see code comments).
- Cockpit clicks and commands wait until the aircraft is born
  (`LoGetSelfData().Flags.Born`), in all modes.
- Strip map Options: the tile drop-down's automatic choice reads "Auto: caucasus_z12.mbtiles [saved]" (it was "Automatic (best cover) - now ...", cut off). A name too long for the button is cut in the middle so its end and the marks stay.
- Strip map leg header: each route leg adds the planned time from the route start to the end of that leg, e.g. leg 2/2 "2:00 @ 180 kt  7:00 CUM" (m:ss, h:mm:ss from an hour). Not on the divert map. Leg times are h:mm:ss from an hour too, and the kneeboard pages' LEG TIME / CUMULATIVE use the same format and times. A header too wide gets a smaller font, then two lines. stripmap.py 0.42.

Install and options:

- New place: the mod is now `Saved Games\DCS\Mods\Services\DCSCrew\` (with `entry.lua` for the DCS Options page). Only a small loader stays in `Scripts\Hooks\DCSCrew_hook.lua`; it finds the mod and runs `Common\DCSCrew_loader.lua` (the old hook's body: log, callbacks, core, reload). The zip has two folders, `Mods\` and `Scripts\`: copy both into `Saved Games\DCS\` (merge). Saved data stays in `Saved Games\DCS\DCSCrew\`, settings in `Config\DCSCrewConfig.lua`.
- Every loaded path (core, profiles, the crew scripts sent to the mission, MIST, sounds, the multiplayer-client files in `Common\Client\`, strip map, stripmap.py, MosquitoAuto, the StripMap helper) comes from the one mod root. An old `Scripts\DCSCrew\` left from v1.22 is not used; it gives a WARNING in the log, a line in the crew window and a message once per mission: delete it. The "Add beacon sound" hint in the crew scripts names the new `Mods\Services\DCSCrew\Common\Tools\` path.
- DCS Options > Special > DCSCrew (`entry.lua`, `Options/`, `Common/Options/`): all key binds per aircraft (and "Other aircraft" for the strip map), a second maps folder, Imperial / Metric for aircraft without a crew profile (top-level `units`, default Imperial), and a tile drop-down per map ("Automatic" first). On the first run the page takes the keys and units from `DCSCrewConfig.lua`; after that the page sets them. Keys changed in the crew window's Settings are written back to the page. The page is made with `tools/make_options_dlg.py`. There is no Browse button on the page.
- Strip map Options panel: the key boxes and the Apply / Defaults / Clear own keys buttons are gone (the keys are set on the Special page); the panel shows the keys in use. The tile drop-down starts with "Use Special page setting", then "Automatic", then the files. An in-game pick (a file, or Automatic) overrides the Special page for that map until you choose "Use Special page setting" again; the panel says where the tiles in use come from.
- Python: `Python\` holds python.org's embeddable Python 3.12.10 (amd64) with Pillow 13.0.0; the strip map tries it first, then the system Python. `tools/fetch_python.py` builds and checks it. `Install Python for DCSCrew.bat` (in `Mods\Services\DCSCrew\`) installs Python 3.12 and Pillow for the user (winget, else the python.org installer) and runs `Common\StripMap\selftest.py`. stripmap.py's "Pillow not installed" message points to it. The bundle adds about 18 MB to the zip.
- Versions: hook 1.23 (now the small loader; the old hook body is `Common\DCSCrew_loader.lua`); Navigator 3.30, Copilot UH-1H 0.14, Mi-8 0.08, OH-6A 0.10 (QFE in mmHg; the "Add beacon sound" hint names the new path); stripmap.py 0.42. New: `Common\Client\` Client, ClientWorld, ClientSound, ClientMessages 1.00; SpecialPage, SpecialDefs 1.0. Unchanged: ATCContact 1.1, MapRadio 1.03, T1154 0.27, HueyRadios 0.03; MagVar 1.3 and MosquitoAuto 1.2 keep their numbers (small v1.23 changes: client routing, no cockpit write before Flags.Born).

## v1.22

Bug-fix release. Nothing here has been tested in DCS.

- ATC contact with fields named by their radio callsign (Toni's GermanyCW log, 7 Dec).
  DCS ATC names a field by the callsign in the map's `Radio.lua`, not by the airfield
  name. On Cold War Germany Damgarten answers as "ATC (MELODRAMA): ...", Cochstedt as
  SADOVIJ, Dessau as Wurzen; on the Channel, Abbeville Drucat is Abelville. v1.21 found
  no airbase for MELODRAMA, so the contact had no airbase id (-1) and the Navigator
  refused vectors to Damgarten.
  - `Common/ATC/ATCContact.lua` 1.1 now looks up the callsign first, then the airbase
    name. The callsign gives airfield id N, and the server state gives that airbase's
    name. A call to "MELODRAMA" and the Damgarten contact count as the same field. The
    log reads e.g. "ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled".
  - `Common/Radio/MapRadio.lua` 1.03 adds `R.callsigns()` (airfield id -> callsign,
    from the map's `Radio.lua`; the profile's `terrainsFolder` if the map isn't found).
    The core passes it to the tracker (`loadATC`).
  - ASSUMED (not tested in DCS), in `Common/ATC/ATCContact.lua`: `Radio.lua`
    'airfieldN_' is the airbase with `getID()` N (l.9); the Channel's marker letter
    before some callsigns is not in the radio text (l.47). The v1.21 ASSUMED items are
    now at l.29-31 and l.332 (landing), l.51 and l.221 (carrier), l.178 (server-state API).
- Versions: hook 1.22; ATCContact 1.1, MapRadio 1.03. Unchanged: Navigator 3.29,
  Copilot UH-1H 0.13, Mi-8 0.07, OH-6A 0.09; stripmap.py 0.41; T1154 0.27,
  HueyRadios 0.03, MagVar 1.3.
- Tests: `test/common/atc_contact_test.py` adds the callsign cases (parts C2, D, D2);
  new `test/mosquito/atc_callsign_test.py` runs the GermanyCW case end to end with the
  real `Radio.lua` and the Navigator.

## v1.21

Nothing here has been tested in DCS.

- Radar vectors need an ATC contact, in all aircraft (UH-1H, Mi-8 and OH-6A copilots,
  Mosquito navigator, and the strip map's Request vectors). This replaces the old check
  that a radio was on the field's ATC frequency. Call the field on the DCS comms menu
  (F1 ATC > the field > Inbound). Its reply, "ATC (Kobuleti): ..., fly heading 347 for 15,
  QFE 29.86, ...", is the contact with that field. At a carrier the Marshal reply
  ("..., mother's weather is ... CASE I recovery, expected BRC ...") is the contact.
  - The hook reads the radio lines from the `onRadioMessage` callback (Toni's ATC probe,
    1 Dec, A-4E-C and A-10A). New module `Common/ATC/ATCContact.lua` v1.0. It passes the
    contact to the crew scripts as the mission global `DCSCREW_ATC` and flags 6741-6744.
  - No time limit. The contact ends on landing, with "abort inbound", with an inbound
    call to another field, with Cancel vectors / Stop Vectors, a change of aircraft, or
    when the mission loads or stops. "You are not authorized to land" is no contact.
  - No vectors without a contact: "Contact ATC to enable vectors". Ships and FARPs
    without ATC are still listed but never get vectors (a carrier through Marshal). The
    copilots' radio-tuning help stays: the message adds Divert > Tune Radios when no
    radio is on the field's frequency. Mosquito: Divert > Tune Radios stays.
  - Other game languages: the reply from the field you last called (within 120 s), with a
    three-digit heading and a pressure number, counts too.
  - Single player or your own server only: the field is looked up in the server state.
  - ASSUMED (not tested in DCS), all in `Common/ATC/ATCContact.lua`: landing is the
    `onGameEvent` "landing" event or a 2 s poll of `Unit:inAir()` that sees 3 s on the
    ground (l.19-21; the event's argument order l.256); the carrier is the nearest ship
    airbase to you (l.39, l.156); the `Airbase` / `world` API works in the server state (l.132).
  - Open: whether `onRadioMessage` fires for a multiplayer client.
- Strip-map window has two button rows (424 x 678). Row 1: Prev, Next, Follow, Rebuild,
  Options, Close. Row 2: Divert, Request vectors / Cancel vectors and a status line.
- Divert in any aircraft again: in an aircraft without a crew script, Divert shows the
  nearest airfields, FARPs and ships in place of the map; picking one draws the strip map
  from your position to it (no ATC contact needed). Request vectors uses the same list,
  then the runway, and asks for radar vectors to a three-mile final (needs an ATC contact,
  else "Contact ATC to enable vectors"). The map comes back after the pick. Both use
  `Common/ATC/ATCVectors.lua` and work only in single player or on your own server; on
  other servers the buttons are hidden and the status line says why. Crew aircraft keep
  their own Divert. ASSUMED (not tested in DCS), in `Common/ATC/ATCVectors.lua`: the
  server state has the mission scripting API (l.254) and `world.getPlayer()` is you in
  single player / the host (l.264); the hook state has DCS's magvar module (l.238); the
  carrier type names (l.393). The row-2 text fits about 7 px per character
  (`StripMap/StripMap.lua` l.1101).
- Strip-map Options: the Map on/off key (`stripMapHotkey`, default Ctrl+Shift+j) sits
  next to the Prev / Next leg keys and is the same key as the crew Settings "Strip map"
  box (each one updates the other, with the same clash checks). "Apply: All Aircraft" and
  "Apply: This Aircraft" replace the scope toggle (an aircraft's own keys can include its
  own map key). Defaults only fills the boxes.
- Map tiles: a drop-down (Automatic + every .mbtiles file) replaces the < > chooser.
  "Browse..." opens the DCS file dialog if the hook can use it (ASSUMED,
  `StripMap/StripMapOptions.lua` l.257: the mission editor's FileDialog). If it can't,
  type or paste the full path of an .mbtiles file in any folder and press "Use". The
  choice is saved per map. stripmap.py 0.41 lists such a file in maps_index.txt too.
- Versions: hook 1.21; Navigator 3.29, Copilot UH-1H 0.13, Mi-8 0.07, OH-6A 0.09 (the
  ATC contact rule; the profiles' missionVersion to match); ATCContact 1.0; stripmap.py 0.41.
  T1154 0.27, HueyRadios 0.03 and MagVar 1.3 are unchanged.
- Tests: `test/common/atc_contact_test.py` (the tracker, with Toni's probe lines),
  `atc_vectors_test.py` (Divert / vectors for any aircraft) and `test/mosquito/atc_contact_test.py`
  are new; the copilots' `copilot_features_test.py` / `vectors_test.py`, the Mosquito
  `vectors_test.py` and the strip-map tests are updated. `tools/atc_probe/` holds the probe
  hook that recorded the radio lines.

## v1.20

Nothing here has been tested in DCS.

- Strip maps for any aircraft. In an aircraft without a DCSCrew profile (F-16C, A-10C,
  Gazelle, ...) Ctrl+Shift+j opens the strip map on its own: no crew window, no crew
  script. The hook reads your flight's route from the mission (`DCS.getCurrentMission()`
  and the unit you sit in), in single player and as a multiplayer client. In the UH-1H,
  Mi-8 and OH-6A the same happens when the crew script cannot run (someone else's server).
  In this mode Divert is hidden and there is no automatic diversion map; Follow shows
  only when the mission lets the aircraft see its own position. New file
  `StripMap/MissionRoute.lua`.
- Before, an unsupported aircraft still loaded the first profile's crew instance and
  polled its flags every frame. Now it loads the config and the strip map only.
- Strip-map leg keys: Prev leg and Next leg hotkeys, by default Ctrl+Shift+[ and
  Ctrl+Shift+]. They are set in the strip map's Options, either "Apply to all aircraft"
  or "Apply to this aircraft only" (an override for one type, which can be cleared). They
  are saved in DCSCrewConfig.lua (`stripMapKeyPrev`, `stripMapKeyNext`,
  `stripMapKeysByAircraft`) and go through the same clash checks as the crew window keys.
- Strip-map Options panel (Options button; it reads Back while the panel shows): key
  boxes, scope, Apply / Defaults, and a map-tiles chooser. The chooser lists "Automatic
  (best cover)" and every .mbtiles file with how much of the route it covers. "Use and
  rebuild" saves the choice for this map (`stripMapMbtilesForced`) and draws the maps
  again. Picture method moved into the panel.
- stripmap.py 0.40: `--mbtiles-force` (that file whatever it covers; if it is gone, the
  automatic choice with a note), `--maps-index` (maps_index.txt for the chooser),
  `--index-only`; status.txt adds `tilesforced`.
- Mi-8 flight engineer: "Fuel, two hundred seventy litres" (new clip `fe_fuel_270`, with
  volume copies) when the 270 L FUEL warning light comes on. Airborne only, once the
  light has been on for 1 s, once per light-on; it re-arms after 5 s dark. No call while
  the LAMPS/FLASHER check switch is out of OFF. Its own on/off setting is
  `crewFuel270` (crew-call group `fuel`). ASSUMED, not checked in DCS: the lamp is arg 64 (from DCS-BIOS
  LMP_300_LEFT) and the check switch arg 150 (`Aircraft/Mi-8MT/Crew/CrewCalls.lua`
  l.144 and l.257), and the 1 s / 5 s times (l.190).
- No greeting after the mission stops. The hook used to detect the last aircraft again
  in the main menu and replay the greeting (Toni's 25 Nov dcs.log). Aircraft detection
  now runs only in a running mission, and the next mission detects and greets again.
- MagVar v1.3 (UH-1H, Mi-8, OH-6A, Mosquito): each module polls its mission flags only
  while a mission runs and only while you fly its aircraft. Before, all of them kept
  polling after the mission stopped, even with only one aircraft flown. A flag read with
  no mission no longer stops it with "bad argument #2 to format". The profiles hand the
  module its "active" check.
- UH-1H radios (HueyRadios 0.03): the knob-direction mislearn fix from the Mi-8's
  `Mi8Radios.lua`. A new request that replaces one with a knob click, ADF turn or switch
  still in flight waits before its first action, so the late reading of the old click
  isn't taken as the new click going the wrong way. If a knob's direction still flips
  twice in one job, the job waits after every click (slow mode).
- Versions: hook 1.20, HueyRadios 0.03, MagVar 1.3 (all four; the title lines now say
  1.3 as the log line does), stripmap.py 0.40. The crew scripts are unchanged: Navigator
  3.28, UH-1H Copilot 0.12, Mi-8 Copilot 0.06, OH-6A Copilot 0.08. The Mi-8
  `Crew/CrewCalls.lua` stays v0.01: its fuel group is noted "DCSCrew 1.20 (no module
  version bump)", as in 1.13.
- Tests: `test/common/stripmap_any_test.py`, `stripmap_keys_test.py`,
  `stripmap_window_layout_test.py` (+ `stripmap_window_mock.py`, which draws MOCK-UP
  PNGs), `stripmap_py_test.py`; `other_aircraft_test.py` updated (Ctrl+Shift+j now opens
  the strip map). New `test/common/mission_stop_test.py` (no detection or greeting after
  the stop, MagVar polls only in a running mission and the player's aircraft). The 270 L
  call in `test/mi8/mi8_crewcalls_test.py`. Replaced-job and jumping-lag cases in
  `test/huey/huey_radios_test.py` (17b, 17c) and `test/oh6/oh6_radios_test.py` (15b).

## v1.19

Nothing here has been tested in DCS.

- Mosquito Navigator v3.28, TGT marks: an F10 mark also counts as a TGT mark with the
  word inside ("Bridge target", "WP3 TGT", "Bridge (tgt)"), as waypoints already did.
  When there are several, the best name wins first: exactly "TGT" / "Target", then
  starting with it ("Target 2", "TGT1"), then the word inside; the newest wins only
  within the same kind.
- Behaviour change: an older exact "TGT" now beats a newer "Target 2". In v1.16-v1.18
  the newest TGT mark won. Steering to a target mark still keeps that mark for the bomb
  run, even when a better-named one exists.
- The navigator's own marks (AUTO TARGET, Nearest; ids 900001-901000) never count as
  TGT marks. This goes by id, because "AUTO TARGET" has the word target in it. AUTO
  TARGET is not listed or tagged under Select Marker.
- UH-1H, Mi-8 and OH-6A copilots: the LZ brief QNH line is also in mmHg, in whole
  numbers as in Status > Weather: "QNH 29.92 in (1013 hPa, 760 mmHg), OAT ...". The
  OH-6A script is regenerated from the UH-1H's by `tools/port_oh6_from_huey.py`.
- Versions: hook 1.19, Navigator 3.28, UH-1H Copilot 0.12, Mi-8 Copilot 0.06, OH-6A
  Copilot 0.08 (all four crew scripts changed). T1154 0.27 is unchanged.
- Tests: `test/mosquito/bombrun_target_test.py` sections 6-8 (word inside for marks,
  AUTO TARGET never a TGT mark, rank then newest); the LZ brief mmHg checks in
  `copilot_features_test.py` for the UH-1H, Mi-8 and OH-6A (the last two regenerated by
  the port tools); version strings in every suite.

## v1.18

Nothing here has been tested in DCS. Crew window clean-up, the same in all four
aircraft (shared core `Common/DCSCrew_core.lua` and `Common/CrewWindow.dlg`):

- The panel with the keys, volume and tests is now called "Options" (it was
  "Settings"). The crew menu's own Settings submenu keeps its name. Bottom row: Map /
  Options / Close, three buttons of the same width. Inside Options the middle button
  reads "Navigate" and takes you back to the menu or the wheel.
- The status box at the top (Aircraft / Sounds / Volume, crew status, Voice) only
  shows while Options is open. On the menu the window starts with the menu itself,
  with no gap: 480 x 256 (boxes), 480 x 558 (wheel), 480 x 306 with Options.
- Short replies that used to appear in the status box ("Sent: ...", radio and
  reference-altitude replies, the menu-key hint) show for 8 s in the window's title
  bar, e.g. "Copilot - Sent: Units km". The menu title row keeps the menu path.
- Removed: the "Sound test" and "Stop" buttons, the sound-test hotkey box in Options
  and the Ctrl+Shift+m hotkey itself. An old `hotkeySoundTest` entry in
  `DCSCrewConfig.lua` is dropped on the next start (logged once), so Ctrl+Shift+m is
  free for DCS again. "Test voice" in Options still plays the greeting.
- Versions: hook 1.18. The crew scripts are unchanged: UH-1H Copilot 0.11, Mi-8
  Copilot 0.05, OH-6A Copilot 0.07, Mosquito Navigator 3.27 (and T1154 0.27).
- Tests: new `test/common/window_layout_test.py` (with the `window_mock.py`
  stand-in): the `.dlg` has no Sound test / Stop / sound-test hotkey row; the bottom
  row is even; nothing in Options overlaps, sticks out or is cut off; the window
  sizes for boxes, wheel and Options; the title-bar status line for 8 s; the old
  config entry dropped. The window, key and wheel tests in every suite follow the new
  layout and names.

## v1.17

Nothing here has been tested in DCS.

- Mosquito T1154 (`Radio/T1154.lua` v0.27): the two warm-up messages, "the T1154 is
  warming up - ready in ..." (the timed wait after L.T./H.T. ON) and "the T1154 is
  still warming up" (the dial turns but the reading doesn't follow), now also play a
  new navigator clip, `radio_warming_up` ("Radio is warming up, stand-by.", Gemini
  "algenib", base and vol20-80 in `Aircraft/Mosquito/Sounds`). It goes through the
  Mosquito's normal voice queue (the profile's `voice`, so the Sounds folders and the
  volume setting apply), like the autopilot clips.
- Once per warm-up: the clip plays at most once per L.T./H.T. ON, so a long wait, the
  "still warming up" fallback after the timed wait, or another tune request during the
  same warm-up doesn't repeat it. The texts are as before. Power switched off and on
  again is a new warm-up. If the power unit switches can't be read, it plays at most
  once in 180 s (the fallback wait's limit). Without the file, text only (logged).
- Versions: hook 1.17; T1154 0.27 (a hook-side module, not part of the Navigator
  script); Mosquito Navigator 3.27, UH-1H Copilot 0.11, Mi-8 Copilot 0.05 and OH-6A
  Copilot 0.07 unchanged.
- Tests: `test/mosquito/t1154_test.py` sections 0, 17 and 18: the clip once for the
  timed wait and once for "still warming up", from `Aircraft\Mosquito\Sounds`; not
  again for a second tune request in the same warm-up, over the whole wait, or when
  already warm; again after power off and on; text only without the file; the clip and
  its vol copies are real Ogg.

## v1.16

Nothing here has been tested in DCS.

- Mosquito Navigator 3.27, Bomb Run target: Toni's case was a mission waypoint
  "target" and an F10 mark "TARGET" added in flight and steered to. Start Bomb Run
  switched to the waypoint, because only a mark reading "TGT" (any case) counted as a
  TGT marker. Now:
  - Bomb Run keeps the point you're steering to when it is a target: a TGT or
    target-named F10 marker ("Bombing on the marker '...' you're steering to"), or a
    selected waypoint with a target name ("Bombing on the waypoint '...' you're
    steering to", AUTO TARGET mark on it). The nav display, the strip map and the
    voice stay on it.
  - Otherwise as before, with one change: the newest TGT marker (when there are
    several), then the target waypoint.
  - Removing the last F10 marker clears only a marker you were steering to; a
    waypoint or the divert stays active.
- Toni's target-prefix rule, one matcher for markers and waypoints: a name is a
  target when it starts with "TGT" or "Target", in any case, followed by nothing, a
  digit, a space or punctuation: `TGT`, `TGT1`, `tgt 2`, `Target`, `Target1`,
  `TARGET 1`, `Target-Bridge`. Not when the prefix runs into letters (`Targeting`,
  `TGTX`, `Targets`). Waypoints also match the word inside the name (`WP3 Target`,
  `Bridge (tgt)`), as since v3.5; F10 marks don't (a mark "WP3 Target" stays a plain
  mark). Best match for the target waypoint: exactly "Target" / "TGT", then a name
  starting with it, then the word inside.
- OH-6A autopilot: the "too slow for me to hold it - 40 kt or more" refusal now
  plays a new copilot clip, `cp_too_slow` ("Get me above forty knots first.",
  Gemini "algenib", base and vol20-80). The clip says knots, so it plays only with
  Imperial units and `crewApMinEngageKt` 40 (the default); in Metric or with another
  engage speed the refusal is text only.
- Versions: hook 1.16; Mosquito Navigator 3.27; OH-6A Copilot 0.07 (version only,
  for the OH-6A profile change); UH-1H Copilot 0.11 and Mi-8 Copilot 0.05 unchanged.
- Tests: new `test/mosquito/bombrun_target_test.py` (Toni's case with the marker and
  with the waypoint, the newest TGT marker, a non-target steer point, "Target 1",
  "WP3 Target" for waypoints only, marker removal). `test/oh6/autopilot_test.py`:
  `cp_too_slow` at 35 kt in knots (played once from the OH-6A Sounds folder), text
  only with `crewApMinEngageKt` 50 and in Metric, not for the other refusals or on
  engage; the clip and its vol copies are real Ogg.

## v1.15

Nothing here has been tested in DCS. From Toni's v1.14 flight ("the OH-6A autopilot
response is fantastic"; `collective follows LoSetCommand 2004 (sign -1)` on all four
engagements).

- OH-6A autopilot: the "I have control" texts no longer name the throttle, because the
  governor keeps the rotor rpm. They are now "... collective frozen, damping the
  yaw.", "... collective frozen. Pedals are yours.", "... damping the yaw on the
  pedals. Collective is yours." and "... wings level. Collective and pedals are
  yours." The copilot still never touches the throttle.
- OH-6A autopilot: the refusal "level it out a bit first - then I'll take it" (bank
  over `crewApMaxBankDeg` 30 or pitch over `crewApMaxPitchDeg` 20) now plays a new
  copilot clip, `cp_level_first` ("Level it out a bit first, then I'll take it.",
  Gemini "algenib", base and vol20-80). The other refusals stay text only. The
  UH-1H has no autopilot, so it has no such refusal.
- Versions: hook 1.15; OH-6A Copilot 0.06 (version only, for the OH-6A profile
  change); UH-1H Copilot 0.11, Mi-8 Copilot 0.05 and Mosquito Navigator 3.26
  unchanged.
- Tests: `test/oh6/autopilot_test.py` checks the new engage texts (no throttle) and
  `cp_level_first` (played once for too much bank and once for too much pitch, from
  the OH-6A Sounds folder; not for the other refusals or on engage; the base clip
  and its vol copies are real Ogg).

## v1.14

Nothing here has been tested in DCS. From Toni's v1.13 flight (his dcs.log, lines 5415-5560).

- OH-6A collective hold on the right axis. In v1.13 every engage logged `collective
  doesn't follow LoSetCommand 2087` and held nothing. The OH-6A binds its collective
  to `iCommandPlaneThrustCommon` = 2004, not 2087 (its
  [Input/joystick/default.lua](https://raw.githubusercontent.com/zbenesch/DCS-OH6A-Mod/HEAD/Input/joystick/default.lua),
  line 405).
  - `crewApCollectiveCmd` 2004, `crewApCollectiveSign` -1: the DCS thrust axis runs
    -1 = full power to +1 = idle, so the command sent is -(2 x arg - 1). ASSUMED.
  - The self-check tries the commands in turn: 2004 first, then 2087 (sign 1) if
    2004 doesn't follow. The log names the one that works (`collective follows
    LoSetCommand 2004 (sign -1)`; for 2087 it adds `set crewApCollectiveCmd = 2087,
    crewApCollectiveSign = 1`). The sign is still flipped once if arg 210 heads for
    its mirror.
  - A wrong sign: the collective is an absolute axis, so the first probe frame with
    a wrong sign puts it at its mirror (arg a -> 1 - a). That can't be avoided, so it
    is kept to one frame: the probe now goes away from mid-travel (towards mid only
    at the very ends), so the mirror always shows as arg 210 moving the wrong way, and
    the sign is flipped on the first frame that shows it. The log gives the frames and
    seconds (`a mirror jump for 1 frame(s), 0.02 s` on the 50 frames/s stand-in). If
    arg 210 doesn't come back after the flip (the pilot moving it?), nothing more is
    sent.
  - No collective hold: the copilot keeps flying the altitude on pitch and the wings
    level. Text: "Copilot: I can't hold the collective - it's yours. Altitude hold
    is on pitch only."; the window shows `holding X ft on pitch only`.
  - Saved v1.13 defaults (2087, sign 1) move to 2004 / -1 once (`P.fixConfig`, marker
    `apCollRev = 2`); values changed by hand are kept.
  - With the hold off, Toni's log shows the cyclic doing what it is told (cockpit
    214 = sent; -0.054 gave -2.7 deg/s at +1 s). Raising the collective from 0.535 to
    0.697 brought the nose up 3.6 deg with the cyclic at its -0.20 limit, and it
    climbed at 6 m/s. Pitch alone can't fight big collective changes; that's
    expected, and the gains are unchanged.
- Versions: hook 1.14; OH-6A Copilot 0.05 (version only, for the OH-6A profile
  change); UH-1H Copilot 0.11, Mi-8 Copilot 0.05 and Mosquito Navigator 3.26
  unchanged.
- Tests: `test/oh6/autopilot_test.py` sections 11-11d on 2004 / sign -1, new 11e
  (fallback to 2087, and 2087 set by hand), the mirror jump at 11 collective
  positions from 0 to 1 in 11b, a stuck mirror after the flip, and the migration
  in 10c.

## v1.13

Nothing here has been tested in DCS. From Toni's v1.12 flights (25 Nov 2026).

- OH-6A reference altitude: no more stray "A thousand feet below" (Toni's log:
  "-41 ft" at 959 ft, "952" at 1952 ft). The 1000 ft drum steps at x000, and the
  100 ft drum wraps a moment before or after it, so one reading was 1000 ft out. With
  counter drums, `RefAlt.lua` now takes the reading nearest the last one (or true
  altitude + the learned altimeter offset), and it ignores a jump of more than 300 ft
  per half second (logged `RefAlt: altimeter jump ... ignored`; after 2 s it starts
  again from true altitude + offset).
- All aircraft: a reference-altitude call needs the new band to hold for 1 s, so a
  single odd reading can't give a call (calls come about 1 s later).
- OH-6A autopilot faster, and the copilot freezes the collective (Toni's v1.12
  flight: "smooth but responding extremely slowly, not holding altitude or changing
  attitude if I change collective. Maybe the copilot should take the collective as
  well and just freeze it in place"; his dcs.log, lines 2867-2943 and 2964-3067).
  In that log the cyclic sat at its +-0.08 / +-0.05 limits for minutes: 160 m+ lost
  after the collective went down, a 1.2-2 m/s climb after it went up.
  - Collective hold (`crewApCollectiveHold`, on by default): at engage the copilot
    holds the collective where the cockpit shows it (arg 210, `COLLECTIVE_COCKPIT`)
    and sends it every frame on `crewApCollectiveCmd` 2087 as
    `crewApCollectiveSign` x (2 x arg - 1). All ASSUMED for this EFM.
  - Self-check in the first second: a 1 % probe must show on arg 210. If arg 210
    goes to its mirror, the sign is flipped once (`collective reversed?` in the log).
    If it doesn't follow, he carries on without the collective hold (`collective
    doesn't follow LoSetCommand 2087`; text "I can't hold the collective - it's
    yours.").
  - If the pilot moves his collective (more than 0.03 for 0.3 s), he stops sending
    it and holds the new setting once it has been steady for 1 s (logged; text "New
    collective setting, holding it.", no voice clip).
  - Engage text: "I have control - holding X ft, wings level, collective frozen,
    damping the yaw." On let-go all four axes are released as
    before ("The cyclic, collective and pedals stay where I left them ...").
  - Gains: pitch Kp 0.03, Ki 0.008, Kd 0.02 within +-0.20, moving at most 0.10 per
    second; roll Kp 0.02, Ki 0.004, Kd 0.015 within +-0.12 at 0.10 per second; pitch
    target 2 deg/s, still within +-8 deg of the engage pitch. New feed-forward
    `crewApPitchFF` (0.04 of cyclic per degree of target change, as in the log), so
    the integral only trims. Outer-loop gains unchanged.
  - Saved v1.12 default gains move to the new ones once (`P.fixConfig`, marker
    `apGainsRev = 2`); values changed by hand are kept.
  - The raw log line adds `coll arg / sent` and the FF term.
  - Test stand-in retuned to the new log: about 0.04 of cyclic per degree of steady
    pitch, plus a fast part that fades, so the v1.11 jump of 0.58 still gives about
    20 deg within a second. New tests: collective self-check (probe, reversed, no
    answer), pilot override and re-freeze, Toni's two cases (collective up 0.13:
    v1.12 gains climb 257 ft at the -0.08 limit, the new gains hold within 11 ft;
    collective down 0.10 at +13 s: within 21 ft), and the saved-gain move.
- OH-6A slip ball: `ballThreshold` default 0.12 (v1.12: 0.25; arg 302 moves only
  0.2-0.4 for 5-8 deg of slip in Toni's log). A saved 0.25 moves to 0.12 once.
- Slip-ball calls (UH-1H, Mi-8, OH-6A copilots): the ball is read every 0.5 s, and a
  call needs it beyond the threshold on the same side for 2 s in a row (before: one
  reading every 10 s, no hold). A reading older than 3 s counts as none (then the
  computed sideslip, as before). The UH-1H and OH-6A calls now say "Right pedal
  please, Boss" / "Left pedal please, Boss", with new `cp_pedal_right` /
  `cp_pedal_left` clips (base and vol20-80). The Mi-8 keeps "Right pedal" / "Left pedal".
- Hover power call (UH-1H torque, Mi-8 EPR / percent, OH-6A torque): no height
  limits any more (Toni: "the OH-6 might hover below 5 feet, and for entering
  confined areas or slinging external loads we'll want the power calls at
  higher altitudes"). `crewHoverTqMinFt` / `crewHoverTqMaxFt` are gone (they
  were 5 / 60 ft in the UH-1H, 6 / 60 ft in the Mi-8 and 2 / 60 ft in the
  OH-6A); the keys in an old saved config are ignored. The call needs only:
  airborne (the on-ground flag, not a height), ground speed under
  `crewHoverTqSlowKt` 5 kt and level (under `crewHoverTqMaxVsFpm` 200 fpm) for
  `crewHoverTqHoldS` 3 s. Unchanged: one call per take-off hover; after real
  flight (above `crewHoverTqFlownFt` 50 ft or over `crewHoverTqFlownKt` 30 kt)
  one landing-hover call; no repeat in the same hover until the helicopter has
  moved (over 10 kt, or more than max(20 ft, 20 %) from the call height). So a
  call at 5 ft, then a hover taxi up to a 150 ft OGE hover over a confined area,
  gives one new call. The drift calls (`crewHoverMaxFt`) are unchanged.
- Optional Caucasus map: `caucasus_gs200_1980s.mbtiles` (Soviet General Staff
  1:200,000, zoom 7-12) goes in `Saved Games\DCS\DCSCrew\Maps\`. It is shipped
  separately, not in the zip.
- Versions: hook 1.13; crew scripts UH-1H Copilot 0.11, Mi-8 Copilot 0.05, OH-6A
  Copilot 0.04; Mosquito Navigator 3.26 (unchanged).
- Tests: new `test/common/refalt_rollover_test.py`; new sections in
  `test/oh6/autopilot_test.py` (10b, 11-11d, 12), the three `slipball_test.py` (the
  2 s hold), the hover power sections of `crewcalls_test.py`, `mi8_crewcalls_test.py`
  and `oh6_crewcalls_test.py`, and the `refalt_test.py` band debounce.

## v1.12

Nothing here has been tested in DCS. Mostly from Toni's OH-6A notes (25 Nov 2026).

- OH-6A reference altitude: the altimeter's 1000 ft and 10,000 ft drums (args 325
  and 326) may turn smoothly or roll like an odometer near x900. The profile now
  sets `altimeterArgs.drums = "auto"`, and `RefAlt.lua` learns the model in flight.
  While the pointer is between x300 and x700, it compares the drum fraction with
  the pointer. After 5 samples in a row it locks the model and logs
  `RefAlt: altimeter drums look smooth` or `... odometer`, and it logs again if
  the model later flips. The odometer decode takes the hundreds from the pointer.
  The `altimeter raw` log line also runs with no reference altitude set. Other
  aircraft stay `"smooth"` (unchanged). Test: `test/common/altdrums_test.py`.
- OH-6A copilot: "N2 low" (new clip `cp_n2_low`) below 95 % N2, airborne with the
  rotor up (manual p.10: the engine-out light and tone come on below 95 %). It
  re-arms above 97 % and is never called on the ground during start-up or shutdown.
  Settings `crewN2LowPct` and `crewN2RearmPct`. The autopilot doesn't let go on it.
- OH-6A: Toni confirmed the gauge scales (torque 120 psi full scale, N1 x 1.2,
  rotor 468 rpm at 100 %) and the 80 lb low-fuel warning, so they are no longer
  ASSUMED.
- OH-6A autopilot smoothed after Toni's first flight ("It needs smoothing. It lets
  the nose drop, VSI goes to -1000, then it waits for an altitude deviation before an
  abrupt pitch up"; his dcs.log, lines 5639-5710).
  - The jumps at engage were our own input. Cockpit arg 214 shows minus the 2001
    command, so v1.11 started the cyclic on the wrong side of centre and pitched the
    aircraft to 20 deg within a second. New `crewApPitchArgSign = -1`, and the log
    warns if a cockpit axis reads reversed.
  - Outer loop: pitch target = `crewApAltKh` x altitude error - `crewApAltKv` x
    vertical speed + a small, slow integral; vertical speed dominates. The target
    moves at most 1 deg/s.
  - Inner loops: cyclic = cyclic at engage + P on the pitch or bank error - D on the
    pitch or roll rate + a small integral. That stays within +-0.08 (pitch) and
    +-0.05 (roll) of the cyclic at engage and moves at most 0.04 per second.
    Reaching the limit is logged.
  - New `crewAp*` keys. The v1.11 gain keys are removed from a saved config.
  - Raw log lines every 1 s for 30 s after engaging, then every 5 s, with the pitch
    rate, the target and each loop term.
  - The stand-in in `test/oh6/autopilot_test.py` is retuned to the log: 0.3 of
    cyclic gives about 20 deg of pitch, at about 0.65 m/s of vertical speed per deg.
    A kick plus a downdraft now gives under 2 deg of pitch change and under 300 fpm.
    All gains are still ASSUMED.
- OH-6A ADF (AN/ARC-83): the copilot still tunes it, but ADF homing in the mod is
  unreliable ("tries to home but doesn't act correctly"). That is the mod's
  behaviour, not DCSCrew's. The ADF status line says "(homing unreliable in the mod)".
- UH-1H, Mi-8 and OH-6A copilots: the sideslip calls follow the cockpit slip ball.
  About once a second the mod reads the ball's cockpit arg (profile `slipBall`:
  UH-1H arg 133, Mi-8 args 15 / 94 / 23, OH-6A arg 302) and passes it to the
  copilot (flags BALL / BALL_CFG: 8704/8705, 9704/9705, 10704/10705). The calls
  stay the same ("Right pedal" / "Left pedal"): ball right of `ballThreshold` (0.25 of
  full deflection) gives right pedal. Without a reading, or with the ball stuck at 0,
  he goes back to the computed sideslip (3 deg). The arg signs and scales are
  ASSUMED; the log line `Copilot: ball raw <arg> beta <deg>` is there to check them.
- Strip map, all four aircraft: a new nav target (Select Waypoint, the next
  waypoint, a divert airfield, an F10 mark target) gets its diversion map by itself,
  as if you had pressed Divert. The map window doesn't open. When you open it, the
  new map is there, and an open window changes in place. At most one request every
  5 s, and only for a new target (another id, or moved more than 100 m). A build
  that is already running is waited for (at most one waits). The crew sends no
  "Folding the map" message for these. Setting `stripMapAuto` (default true) and the
  "Auto strip map: On/Off" button in the crew window's Settings. The crew scripts
  send the active target in a new route line `m` and accept divert flag value 2
  (the mod's automatic request).
- Versions: hook 1.12; crew scripts UH-1H Copilot 0.10, Mi-8 Copilot 0.04, OH-6A
  Copilot 0.03, Mosquito Navigator 3.26.
- Tests: `test/common/altdrums_test.py`, `test/common/stripmap_auto_test.py`,
  `slipball_test.py` for the three copilots, and new sections in
  `test/oh6/autopilot_test.py`, `oh6_crewcalls_test.py`, `oh6_radios_test.py` and the
  strip-map / diversion-map tests.

## v1.11

Nothing here has been tested in DCS.

- OH-6A: the copilot can take control (`Aircraft/OH-6A/Autopilot/AltHold.lua`,
  made from the Mosquito autopilot). Hotkey Ctrl+Shift+a (`autopilotHotkey`), F10
  Copilot > Control, or the crew menu. "I have control" / "You have control" in the
  copilot's voice (new clips `cp_i_have_control`, `cp_you_have_control`).
  - He holds the altitude at engage (sim altitude above sea level) with the cyclic
    pitch (pitch target within 8 deg of the pitch at engage), keeps the wings level
    with the cyclic roll and damps the yaw on the pedals (sideslip near zero, within
    15 % of the pedal position at engage). It is not a heading hold. The collective
    and throttle stay with the pilot.
  - Takes control only at 40 kt IAS or more, within 30 deg of bank and 20 deg of
    pitch; no height gates. Lets go below 30 kt, beyond those limits, on a torque,
    TOT, N1 or rotor limit, when the controls don't answer, and when you leave the
    OH-6 or the mission stops. The cyclic and pedals then stay where he left them.
  - Settings `crewAp*` in `config["OH-6A"]`. Every gain, and how the OH-6A EFM takes
    the axis commands (LoSetCommand 2001 / 2002 / 2003, signs, args 213-215), is
    ASSUMED (see the file's header).
  - Mission flag 10703 = 1 while he has control; his sideslip calls are quiet then.
- UH-1H, Mi-8 and OH-6A copilots: sideslip monitor back. Settings > Sideslip Calls
  (on by default): "Right pedal" / "Left pedal" (`cp_pedal_right`, `cp_pedal_left`)
  for more than 3 deg of sideslip, every 10 s, at 60 kt TAS or more and 10 ft AGL
  or more. Copilot versions: UH-1H 0.09, Mi-8 0.03, OH-6A 0.02.
- Crew window Settings: the right column ends 10 px from the edge and
  "Keyboard menu: Off" fits its button.
- Tests: `test/oh6/autopilot_test.py` (stand-in helicopter), `sideslip_test.py`
  for the three copilots.

## v1.10

Nothing here has been tested in DCS.

- New OH-6A Cayuse profile for the community mod (`Aircraft/OH-6A/`, type name
  `OH-6A`, confirmed by Toni's dcs.log). Flags 10701-11531 (the UH-1H's + 2000).
  It has a copilot only, with the UH-1H copilot's voice (Gemini "algenib").
  - The UH-1H feature set: nav, marks, divert (airfields, ships, FARPs),
    vectors, strip map, reference altitude, Damage and "We're hit", turn cues,
    fuel, km/NM and Metric/Imperial, magnetic variation (`OH6MagVar`).
  - Radio tuning (`Radio/OH6Radios.lua`): UHF AN/ARC-51, FM AN/ARC-54 and ADF
    AN/ARC-83. There is no VHF AM set, so the radar-vectors radio check used
    UHF (bit 2) and FM (bit 4). Since v1.21 vectors need an ATC contact instead;
    the radio-tuning help still uses UHF and FM.
  - Crew calls (`Crew/CrewCalls.lua`): height callouts from the sim's height
    above ground (the OH-6A has no radar altimeter), sink rate, drift and skids
    down, hover torque "Hovering at NN psi" (2-60 ft), and limits from the
    manual: torque 80.3 psi, TOT 749/843 C, N1 104 %, rotor 514/465 rpm.
  - Cockpit device ids are one table in the profile (`P.devices`). The
    altimeter args (304/325/326), gauge scales and the 80 lb low-fuel warning
    are ASSUMED.
  - Sounds: copies of the UH-1H copilot clips, plus new `cp_tot_high`,
    `cp_drift_*` and `cp_skids_down`.
- Settings: the crew-menu keys can be changed in game, per aircraft (the
  default W / A / D / S may clash with an aircraft's own key bindings). There
  are boxes for Menu / Prev / Next / Back / Select and a "Keyboard menu: On/Off"
  button. "Apply keys" checks and saves them (`config.<aircraft>`); "Default
  keys" restores W A D S W.
- Tests: `test/oh6` (ported from `test/huey` by `tools/port_oh6_tests.py`, plus
  the OH-6A radio and crew-call tests), run by default by `run_all.sh`, and
  `test/common/navkeys_test.py` for the menu keys.

## v1.09

Nothing here has been tested in DCS.

- Two units settings in Settings, in all three aircraft:
  - "Units km / NM" is back as it was in v1.08: distance only, per
    mission, NM by default.
  - New "Metric/Imperial": imperial (the default) is today's ft, lb and kt.
    Metric is m for every altitude, kg for weight, and km/h for future speed
    calls (shown speeds stay kt). Distance does not follow it.
  - Metric/Imperial is saved by the mod per aircraft in
    `Config/DCSCrewConfig.lua` (`units = "imperial"` or `"metric"` in the
    aircraft's table, so the Mi-8 can be metric and the UH-1H imperial). The
    mod sets flag UNITS (Mosquito 7702, UH-1H 8702, Mi-8 9702: 1 imperial,
    2 metric) and the crew script follows it whenever it changes. The menu
    item switches at once and sends the new value to the mod, which saves it.
    Without the mod the switch lasts for the mission. Any other value in the
    config is set back to "imperial" and saved.
- Metric fuel: fuel texts in kg, and the UH-1H and Mi-8 copilots say
  "kilograms"; the Mosquito shows "(~kg)" next to the percent and still speaks
  percent. Fuel thresholds stay in lb inside; the Mosquito tank watch stays in
  gallons.
- Metric altitude texts: Weather True Alt, cloud base, tops, ceiling and fog
  height, and the LZ brief elevation and density altitude are in m.
- Metric reference altitude (all three aircraft): the window box takes metres
  ("Ref m"), the window and texts show metres, and the calls are "One hundred
  metres above/below" and "Three hundred metres above/below" in place of the
  200 / 500 / 1000 ft calls. The hysteresis (50 ft, 15.24 m) and the re-arm
  logic are the same. Set with an empty box takes the altimeter to the
  nearest 10 m. Switching units starts the bands again silently.
- Metric radar-altitude calls (UH-1H and Mi-8 crew calls): 200, 100, 50 and
  20 m in place of 500 / 300 / 200 / 100 / 50 ft. These are new trigger
  points with the same re-arm and sink-rate logic. The status shows "RA N m".
- Hover power call (UH-1H and Mi-8): the take-off hover band now goes up to
  60 ft (crewHoverTqMaxFt 60; it was 10 ft in the UH-1H and 16 ft in the
  Mi-8). The lower limit is unchanged (UH-1H 5 ft, Mi-8 6 ft) and the band is
  the same in metric. After real flight (above crewHoverTqFlownFt 50 ft or
  crewHoverTqFlownKt 30 kt), a slow, level hover is called once at any
  height. The call is not repeated in the same hover; it comes again only
  after the helicopter has moved (over 10 kt, or about 20 ft up or down).
  Before, a steady hover above 50 ft repeated the call every few seconds.
- New clips: `w_kilograms` (UH-1H, Mi-8); `ref_100m_above/below` and
  `ref_300m_above/below` (Common, algenib; Mi-8, Dmitry); `cp_20` (UH-1H,
  Mi-8). `Common/Sounds/volNN` now has copies of every Common clip (atc_*
  and ref_* added), so the Mi-8's ATC and Common clips follow the volume
  setting. The aircraft's own copies are still used first.
- Status > Weather: QNH also in mmHg (all aircraft).

## v1.08

- New Mi-8MTV2 profile (`Aircraft/Mi-8MT/`, type name `Mi-8MT`, flags
  9701-10531). It has the UH-1H feature set: nav, marks, divert (airfields,
  ships, FARPs), vectors, strip map, radio tuning (R-863, R-828, ARK-9,
  ARK-UD), reference altitude, Status > Damage, "We're hit", turn cues and
  fuel, plus crew calls from the copilot and flight engineer. Every
  cockpit-argument scale is ASSUMED and marked as such in the code.
- Reference altitude: new metric two-pointer mode for the Mi-8's VD-10K
  (args 20/19, metres, converted to ft). The Mosquito and UH-1H decoders are
  unchanged.
- Profiles are sorted by a new `order` field (Mosquito, UH-1H, Mi-8MT), so the
  main-menu default stays the Mosquito.

## v1.07

- Mosquito and UH-1H: no "Turn left / right for track" cues while radar
  vectors are on. They come back when vectors are stopped, discontinued or
  complete.

## v1.06

- UH-1H reference altitude: read from the pilot's AAU-7/A altimeter (cockpit
  arguments 180/179/178). Before, the Huey read the Mosquito's altimeter
  arguments, got 0 ft, showed -1,500 at 1,500 ft and made no calls.
- Reference altitude: an altimeter reading of exactly 0 on all three pointers
  while the true altitude is above 1000 ft counts as unreadable (true altitude
  is used, "(true alt)" shown). Calls and texts say "Copilot:" in the Huey.

## v1.05

- Status > Damage (Mosquito and UH-1H) shows health only. The failure-event
  list is gone: DCS's failure events carry no failure name, so every entry
  read "human failure". The "We're hit" call is unchanged.

## v1.04

- UH-1H hover torque call after 3 s of hover (crewHoverTqHoldS, was 5).
- UH-1H vectors to a ship: the first approach direction is the ship's heading
  ("Appr 270 (ship)"), the others 90 degrees apart.
- UH-1H ship divert: every 60 s the Nearest mark, the divert DF beacon and a
  running vector plan move to the ship's current position (when it has moved
  50 m or more); the approach headings follow its course while vectors are off.

## v1.03

- UH-1H vectors to a ship, FARP or helipad: the radio is checked against the
  site's frequency from the mission (before, the site's id was looked up in the
  map's airfield list - on the Channel the Tarawa, id 5, was checked against
  Manston). A ship (DCS gives it no runway data) gets the four approach
  directions of a pad instead of "No runway data". (Since v1.21 vectors need an
  ATC contact instead of the radio check.)
- UH-1H hover torque call: only in a level hover (vertical speed under 200 fpm,
  crewHoverTqMaxVsFpm), not in a slow vertical climb; the clips are queued as
  one line, so the number and "psi" are no longer dropped behind a readout.

## v1.02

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
  the airfield (assumed tuned by hand). Replaced in v1.21 by the ATC contact rule.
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

## v1.01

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

## Install

The full install notes are in `mod/Mods/Services/DCSCrew/Common/README.txt`, which also ships in the zip. In short:

1. Delete the old mods: `Saved Games\DCS\Scripts\Hooks\MosquitoCrew_hook.lua`, `HueyCrew_hook.lua`, `MosquitoAuto_Loader.lua` (if present), and the folders `Saved Games\DCS\Scripts\MosquitoCrew\` and `Scripts\HueyCrew\`.
2. Unzip the zip anywhere and copy its two folders, `Mods` and `Scripts`, into `Saved Games\DCS\` (merge with the folders already there). You get `Mods\Services\DCSCrew\...` (the mod) and `Scripts\Hooks\DCSCrew_hook.lua` (the loader). Updating from v1.22 or older: delete `Saved Games\DCS\Scripts\DCSCrew\` (v1.23 warns while it is there). Your settings, maps and kneeboards are not in it.
3. `Saved Games\DCS\Config\autoexec.cfg` must allow `"userhooks"` in `net.allow_unsafe_api` and `"server"` in `net.allow_dostring_in` (v1.40: lists since DCS 2.9.18, e.g. `net.allow_dostring_in = { "server", }`; `"mission"` is not needed). They let the mission bridge in (F10 marks, flares, DF beacons, hit calls). Run `Set up autoexec.cfg for DCSCrew.bat` in `Mods\Services\DCSCrew\` to add what is missing, then restart DCS.
4. Put strip-map `.mbtiles` files in `Saved Games\DCS\DCSCrew\Maps\`. The old `MosquitoCrew\Maps\` and `HueyCrew\Maps\` folders are still searched if they exist. The optional Caucasus map `caucasus_gs200_1980s.mbtiles` (Soviet General Staff 1:200,000, zoom 7-12) goes there too; it is shipped separately, not in the zip.
5. Keys, the second maps folder, the tile file per map and Imperial / Metric for aircraft without a crew are on DCS Options > Special > DCSCrew (v1.23). For the strip map's Python see `Install Python for DCSCrew.bat` in `Mods\Services\DCSCrew\` (only needed if the Python that comes with DCSCrew doesn't work).
6. Settings are saved in `Config\DCSCrewConfig.lua`. On the first start the mod builds this file from `MosquitoCrewConfig.lua` and `HueyCrewConfig.lua` and leaves the old files untouched. The log is `Logs\DCSCrew.log`.

## Building the zip

The zip holds `mod/`'s two folders at its top level (v1.23):

```
Mods/Services/DCSCrew/...        the mod (entry.lua, Options/, Common/, Aircraft/, Python/, the two .bat files)
Scripts/Hooks/DCSCrew_hook.lua   the loader
```

1. `git lfs pull` (the sounds and the Python binaries are Git LFS files; the layout test refuses pointers).
2. `python3 tools/fetch_python.py --check` (the bundled Python matches the pinned versions).
3. Remove any `__pycache__` under `mod/`, then zip from inside `mod/`: `cd mod && zip -r -X ../DCSCrew_v<version>.zip Mods Scripts`.
4. `DCSCREW_ZIP=DCSCrew_v<version>.zip bash test/run_all.sh common` checks it (`layout_test.py`: top level `Mods/` + `Scripts/` only, no `Scripts/DCSCrew/`, the same files as `mod/`, real Ogg and PE files).

## Repository layout

- `mod/` is what ships: `mod/Mods/Services/DCSCrew/` (the mod root, v1.23; it was `mod/Scripts/DCSCrew/`) and `mod/Scripts/Hooks/`.
- `mod/Scripts/Hooks/DCSCrew_hook.lua` is a small loader: it finds the mod root and runs `Common/DCSCrew_loader.lua`, which owns the log and reloads the core when files change.
- `mod/Mods/Services/DCSCrew/entry.lua`, `Options/` (v1.23): the DCS Options > Special page; `Python/`: the bundled Python; `Install Python for DCSCrew.bat`.
- `mod/Mods/Services/DCSCrew/Common/DCSCrew_core.lua` is the core. It handles config and migration, the log, sounds, the crew window, the menu bridge, loading crew scripts into missions, strip-map glue, profile dispatch and old-hook detection.
- `mod/Mods/Services/DCSCrew/Common/` holds everything the aircraft share:
  - `CrewWindow.dlg`
  - `StripMap/`
  - `ATC/` (v1.21): `ATCContact.lua` (the ATC contact from the radio messages) and `ATCVectors.lua` (Divert list and vectors for any aircraft)
  - `Altitude/RefAlt.lua`
  - `Wheel/` and `Tools/`
  - `mist_4_5_127.lua`
  - `Sounds/`: clips that are byte-identical in both mods, plus volNN copies of every shared clip (atc_* and ref_* added in v1.09 for the Mi-8)
  - `README.txt`: install notes and how to add an aircraft
- `mod/Mods/Services/DCSCrew/Aircraft/Mosquito/` holds:
  - `profile.lua`
  - `Mosquito_NavigatorAI.lua` (v3.29)
  - `Radio/` (R1155, T1154), `Autopilot/AltHold.lua` and `Fuel/Tanks.lua`
  - `MosquitoAuto/` (bomb panel and MosquitoMagVar)
  - `Sounds/` (Mosquito volNN copies)
- `mod/Mods/Services/DCSCrew/Aircraft/UH-1H/` holds:
  - `profile.lua`
  - `Huey_CopilotAI.lua` (v0.13)
  - `Radio/HueyRadios.lua`, `Crew/CrewCalls.lua` and `MagVar/HueyMagVar.lua`
  - `Sounds/`
- `mod/Mods/Services/DCSCrew/Aircraft/Mi-8MT/` holds (v1.08):
  - `profile.lua`
  - `Mi8_CopilotAI.lua` (v0.07)
  - `Radio/Mi8Radios.lua`, `Crew/CrewCalls.lua` and `MagVar/Mi8MagVar.lua`
  - `Sounds/`
- `mod/Mods/Services/DCSCrew/Aircraft/OH-6A/` holds (v1.10):
  - `profile.lua`
  - `OH6_CopilotAI.lua` (v0.09)
  - `Radio/OH6Radios.lua`, `Crew/CrewCalls.lua`, `MagVar/OH6MagVar.lua` and `Autopilot/AltHold.lua` (v1.11)
  - `Sounds/`
- `mod/Mods/Services/DCSCrew/Aircraft/SA342/` holds (Gazelle project, sandbox-first; no `mission/` copy):
  - `profile.lua`, `README.txt`
  - `SA342_CopilotAI.lua` (v1.00, made from the OH-6A's by `tools/port_sa342_from_oh6.py`)
  - `Radio/SA342Radios.lua`, `Crew/CrewCalls.lua`, `MagVar/SA342MagVar.lua` and `Hover/HoverHold.lua`
  - `Sounds/` (OH-6A clips)
- `mission/` has copies of the crew scripts for mission makers. They are identical to the ones under `Aircraft/`.
- `hooks/MosquitoAuto_Loader.lua` is the old stand-alone loader, kept for reference. DCSCrew loads MosquitoAuto itself.
- `test/` has the offline tests (see below).
- `tools/` has these scripts:
  - `build_tree_from_sources.py`: a one-off script that built the `mod/` tree from the two shipped mods
  - `port_tests.py`: regenerates `test/mosquito` and `test/huey` from the two source repos
  - `port_mi8_tests.py`: regenerates the ported part of `test/mi8` from `test/huey`
  - `port_mi8_from_huey.py`: the one-off first port of the Mi-8 crew script and MagVar hook, which were then edited by hand. Don't run it again.
  - `port_oh6_from_huey.py`: makes the OH-6A crew script (and its `mission/` copy) and `OH6MagVar.lua` from the UH-1H's. It can be re-run: the hand changes are in its FIXES list.
  - `port_oh6_tests.py`: regenerates the ported part of `test/oh6` from `test/huey`
  - `port_sa342_from_oh6.py` (Gazelle project): makes `SA342_CopilotAI.lua` from the OH-6A crew script (sandbox-first: the mission-only items left out). It can be re-run.
  - `make_options_dlg.py` (v1.23): writes `Options/options.dlg` and `Options/optionsData.lua` (the DCS Options > Special page) from `Common/Options/SpecialDefs.lua`
  - `fetch_python.py` (v1.23): builds `Python/` from the python.org embeddable zip and the Pillow wheel (fixed versions and SHA-256), `--check` compares the folder with them
  - `make_stripmap_dlg.py`: writes `Common/StripMap/StripMapWindow.dlg` and (v1.28) `Common/StripMap/ClockWindow.dlg` (rewritten for v1.21; re-run it after a layout change)
  - `make_dlg.py`: the old MosquitoCrew v0.7 crew-window generator, copied unchanged. Its output no longer matches the hand-edited `CrewWindow.dlg`.
  - `atc_probe/`: the diagnostic hook (v0.01) that logged DCS's radio callbacks for the ATC contact rule

## Tests

You need Python 3 and `lupa` (`pip install lupa`). Then run:

```
bash test/run_all.sh                 # all suites: common, mosquito, huey, mi8, oh6, gazelle
bash test/run_all.sh mosquito        # one suite
JOBS=8 LOGDIR=/tmp/logs bash test/run_all.sh
```

The suites are:

- `test/common`: new tests for profile dispatch, other aircraft, config migration, old-hook detection, sound lookup, map folders, layout, the units helper (`units_test.py`) and the crew window layout (`window_layout_test.py`, with the `window_mock.py` stand-in), the strip map in any aircraft, its keys, window and builder (`stripmap_*_test.py`), what stops with the mission (`mission_stop_test.py`), and the ATC contact and any-aircraft vectors (`atc_contact_test.py`, `atc_vectors_test.py`). This suite also checks the release zip if it has been built.
- `test/mosquito` and `test/huey`: every offline test from the two source repos, ported to the new paths. The checks are the same apart from renames and the changes listed in the v1.00 report.
- `test/mi8`: the UH-1H tests ported by `tools/port_mi8_tests.py` (its FIXES list has every change by hand), plus the Mi-8's own radio and crew-call tests.
- `test/oh6`: the UH-1H tests ported by `tools/port_oh6_tests.py` (FIXES as for the Mi-8), plus the OH-6A's own radio and crew-call tests.
- `test/gazelle` (Gazelle project): the crew in client/sandbox mode in single player, as host and as an MP client, every variant, the wheel (`sandbox_first_test.py`); the hover hold against a small dynamics stand-in (`hover_hold_test.py`: v1.30 vs v1.31 gains on a Gazelle-like stand-in with control lag, engage gates, probe without a jump, collective sign from the probe, sensitivity 0.3x-3x, oscillation guard, 4 Hz raw log, step targets, gust return, Control from both menus, stick moves ignored, safety exits, no oscillation; v1.32: the FMAG / trimmer clicks and calls, Level Flt on a forward-flight stand-in, the firmer position hold); the Gazelle radios and crew calls (`sa342_radios_test.py`, `sa342_crewcalls_test.py`).

## Adding an aircraft

Create `mod/Mods/Services/DCSCrew/Aircraft/<Type>/profile.lua`. Put the crew script and modules next to it and its sounds in `Sounds/`. The profile fields are listed in `Common/README.txt` under "ADD AN AIRCRAFT". The existing profiles are working examples.
