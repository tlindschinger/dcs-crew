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
2. Copy its three folders, `DCSCrew`, `Mods` and `Scripts`, into `Saved Games\DCS\` (merge with the folders already there). Nothing in the DCS game folder is changed. Strip-map MBTiles files go in `Saved Games\DCS\DCSCrew\Maps\`.
3. Double-click `Mods\Services\DCSCrew\Set up autoexec.cfg for DCSCrew.bat` once. It adds the two entries the mission bridge needs to `Config\autoexec.cfg`, keeps your own entries and makes a backup first.
4. Start DCS. Settings are on DCS Options > Special > DCSCrew.

Default keys: **Ctrl+V** opens the crew window and wheel, **Ctrl+Shift+V** opens the strip map. Both can be changed.

The strip map uses the Python that comes with DCSCrew. Only if it doesn't run on your PC, use `Install Python for DCSCrew.bat` in the same folder.

## Manual

The full manual comes in the download as `DCSCrew\DCSCrew_Manual.pdf` (after installing: `Saved Games\DCS\DCSCrew\DCSCrew_Manual.pdf`). It covers every menu, call and setting per aircraft, plus troubleshooting. `Saved Games\DCS\Logs\DCSCrew.log` shows what DCSCrew is doing; please attach it when you report a problem.

## Licence

DCSCrew is free for personal, non-commercial use with DCS World. Do not sell it or include it with paid products. It is not affiliated with Eagle Dynamics or with the developers of the aircraft modules. Third-party parts keep their own licences: the MIST scripting library, the crew voices made with ElevenLabs text to speech, and a portable Python 3.12 with Pillow. Map tile files you add are subject to the terms of their source.

## Version history

See [CHANGELOG.md](CHANGELOG.md).
