DCSCrew strip map (v0.9; any aircraft since DCSCrew v1.20)
======================================================

A track-up map of each leg of your own route, in its own window while you fly
(works in VR like the Navigator window). No mission setup, no export script,
no respawn: the Navigator sends your group's waypoints to the mod, the mod
starts stripmap.py in the background and shows the leg you are flying.

DCSCrew v1.37 (not yet tested in DCS)
  Helper v0.35: with Windows Terminal as the default terminal a blank
  cmd.exe tab stayed open at DCS start. The first copy, once its detached
  copy runs, ends its parent cmd.exe with exit code 0 so the tab closes -
  only when DCS.exe started that cmd.exe (leftover_cmd.py, Toolhelp32).
  A cmd of your own is left alone. One helper_log.txt line ("closed the
  leftover cmd.exe window ..." / "... left alone" / "could not close ...").
  stripmap.py started per build does the same, silently. Off with
  DCSCREW_KEEP_CMD=1 or keep_cmd.txt in Saved Games\DCS\DCSCrew\StripMap.
  ASSUMED (not tested in DCS).

DCSCrew v1.36 (not yet tested in DCS)
  Helper v0.34: an old request (over 10 min, or already built) is not
  built again at start ("skipped stale request" in helper_log.txt). The
  heartbeat runs on its own thread, also during a build ("busy <id> <s>",
  shown in the window). Each build runs in a child process with a 120 s
  limit (DCSCREW_STRIPMAP_TIMEOUT_S); a crash, MemoryError or time-out
  gives state=error with the reason and the helper keeps running.
  Big .mbtiles files: only index-bound queries, files for other theatres
  or whose bounds miss the route are not read, a file without the tiles
  index is read on a time budget and skipped when too slow ("file X too
  slow - skipped"). Maps are capped at 36 MP (lower zoom, "too big at zN").
  The hook starts a dead helper again at build start, mission load and
  mission stop. ASSUMED (not tested in DCS).

DCSCrew v1.34 (not yet tested in DCS)
  No more all-grey map for a very close waypoint: the zoom comes from the
  levels that really have tiles (metadata maxzoom only clamped to them; no
  maxzoom used to mean 18). Per leg the deepest real zoom with tiles at the
  waypoints and around the leg, else one level down. A very short leg is
  scaled up from the deepest real zoom; track line, circles and minute
  marks keep their size and place. The build line in dcs.log ends with
  "| zoom: z12 (tiles 8-12, metadata 8-16), N tiles found, 0 missing,
  scaled xNN" and a note when the metadata disagrees.

DCSCrew v1.30 (not yet tested in DCS)
  Prev Leg / Next Leg: once the crew's DCT Waypoint command is sent, the
  leg's end waypoint is the strip map's target (no 30 s confirm window,
  LEG_EXPECT_S gone); the crew's answer, however late, draws no diversion
  map. Quick clicks: the last one wins (auto.legQ, answers in order). Not
  sent: no change. Other new targets still draw their diversion map.
  Helper v0.33 / stripmap.py: with Windows Terminal as default terminal
  the empty cmd.exe tab stayed in v1.29 (the child inherited the console).
  On Windows both now start a detached copy of themselves (--detached,
  DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, NUL handles) and the first
  copy quits before any heartbeat or taskkill; relaunch failed: runs as
  before. stripmap.py only when started windowless (pythonw, no stdout);
  the 2> error file is unchanged. HelperStart H.HELPER_VERSION 0.33, so a
  running v0.32 is replaced. ASSUMED (not tested in DCS).

DCSCrew v1.29 (not yet tested in DCS)
  No command window left open from DCS start: the helper and stripmap.py
  start with 'start "" /MIN' (was /B, which kept cmd.exe's console open
  while the helper ran; closing it stopped the helper). A brief console
  flash may remain.
  Stopwatch: the arrow at the face's lower right (ClockArrow, "<" / ">")
  hides / shows the text panel; collapsed the window is 164 x 186, left
  edge kept, kept on the screen, saved (stripMapClockPanel). Hide is in the
  panel (arrow first, or Show/Hide Stopwatch). Text boxes 30 % background
  (0x0000004d, was 0x000000a0).

DCSCrew v1.28 (not yet tested in DCS)
  The clock is its own window (ClockWindow.dlg, "Stopwatch"): drag it, the
  place is saved (stripMapClockPosition) and kept on the screen; first time
  just below the strip map. Show/Hide Stopwatch (row 2, beside Divert), its
  Hide button or the Special page; independent of the strip map window,
  shown in a mission only. Keeps running while hidden. Window 424 x 758:
  row 2 Divert / Show/Hide Stopwatch / vectors, row 3 the status text. No
  Clock button on the Options page.

DCSCrew v1.27 (not yet tested in DCS)
  Prev Leg / Next Leg (were < Prev / Next >): with a crew, the leg shown and
  the crew's nav target (the leg's end waypoint, its DCT Waypoint item) move
  together; no diversion map for that change. From a diversion map toward
  route WP n: Next Leg = leg n > n+1, Prev Leg = leg n-1 > n. Toward a marker
  or airfield: the leg toward the last route waypoint. No crew: page only.
  DCT Waypoint / DCT Marker in the wheel still draw the diversion map.

DCSCrew v1.25 (not yet tested in DCS)
  Helper v0.32: reloads kneeboard_core before stripmap on each build; an older
  helper still running at DCS start is replaced (HelperStart.lua). Small minute
  numbers beside the 1-minute ticks.

DCSCrew v1.24 (not yet tested in DCS)
  Clock strip above the map (own window since v1.28; StripMapClock.lua, pictures from Clock/make_clock.py):
  knob = start / stop / reset, DCS model time. Minute marks on the maps and
  kneeboard pages. Options: clickable map rows, no Browse.... The helper is
  started at DCS start (HelperStart.lua).
  Waypoint box under the map (Common\Waypoint): Check / Use; Use without a crew
  draws a diversion map to the point.

DCSCrew v1.21 (not yet tested in DCS)
  Two button rows. Row 1: Prev, Next (Prev Leg / Next Leg since v1.27), Follow, Rebuild, Options, Close.
    Row 2: Divert, Request vectors (Cancel vectors while they run), status.
  Divert (any aircraft): the nearest airfields, FARPs and ships replace the
    map (12 a page, More...); pick one and the strip map is drawn from your
    position to it. No ATC contact needed. Back returns to the map.
  Request vectors: the same list (ATC = the field you are in contact with),
    then the runway; vectors to a three-mile final. Without an ATC contact:
    "Contact ATC to enable vectors". Both need single player or your own
    server (world data); elsewhere the buttons are hidden and the status
    line says why. Crew aircraft keep their crew's Divert.
  ATC contact (all aircraft, also the crews' vectors; Common\ATC\ATCContact.lua):
    call the field on the comms menu (F1 ATC > the field > Inbound); its
    reply "ATC (<field>): ... fly heading ... QFE ..." is the contact. At a
    carrier the Marshal reply counts. Ships / FARPs without ATC: no vectors.
    No time limit; it ends on landing, "abort inbound", an inbound call to
    another field, Cancel vectors, an aircraft change or mission end.
  ASSUMED (not tested in DCS): Common\ATC\ATCVectors.lua l.254 / l.264 (the
    mission API and world.getPlayer() in the server state), l.238 (magvar),
    l.393 (carrier types); ATCContact.lua l.19-21 / l.256 (landing), l.39 /
    l.156 (carrier = nearest ship); StripMap.lua l.1101 (row-2 text width).
  Options: Map on/off key (stripMapHotkey, default Ctrl+Shift+j) beside
    Prev / Next; the crew Settings "Strip map" box shows the same key.
    "Apply: All Aircraft" / "Apply: This Aircraft" (own keys: { prev, next,
    map }). Defaults fills the boxes; Apply saves.
  Map tiles: a drop-down (Automatic + every .mbtiles). "Browse..." uses the
    DCS file dialog if the hook has it (ASSUMED: StripMapOptions.lua l.257,
    the mission editor's FileDialog); else type / paste the full
    path of an .mbtiles file in any folder and press "Use". Saved per map.
  stripmap.py 0.41: a chosen file outside the map folders is in the index.

DCSCrew v1.20 (not yet tested in DCS)
  Any aircraft: without a DCSCrew profile (F-16C, A-10C, Gazelle, ...),
    Ctrl+Shift+j opens the strip map on its own. The route is read from the
    mission: the group of the unit you sit in (MissionRoute.lua). Same in the
    UH-1H / Mi-8 / OH-6A when the crew script can't run (someone else's
    server). No Divert button (back in v1.21) and no automatic diversion map
    in this mode; Follow only when the mission allows your own position.
    Kneeboard pages go to Kneeboard\<aircraft type>. Speed for legs
    without one: stripMapSpeed, else 90 kt for helicopters, 240 kt otherwise.
  Leg keys: Prev leg / Next leg, default Ctrl+Shift+[ and Ctrl+Shift+]
    (they also open the window if it is closed). Set them in Options:
    "Apply to all aircraft" (stripMapKeyPrev / stripMapKeyNext) or "Apply to
    this aircraft only" (stripMapKeysByAircraft = { ["F-16C_50"] = {...} });
    "Clear own keys" goes back to the shared ones. A key that is already a
    DCSCrew key is refused, as in the crew window.
  Options button (reads Back while the panel shows): the leg keys, Apply,
    Defaults, the map tiles chooser and Picture method (was Method).
    Map tiles: < > step through "Automatic (best cover)" and every .mbtiles
    file, with how much of the route each covers (from maps_index.txt, which
    stripmap.py writes with each build). "Use and rebuild" saves the choice
    for this map (stripMapMbtilesForced = { Caucasus = [[...]] }) and builds
    again; a chosen file is used whatever it covers. If it is gone, the
    automatic choice is used and the status line says so.
  stripmap.py 0.40, by hand:  --mbtiles-force <file>  --maps-index <txt>
    --index-only (only writes the index; no Pillow needed)

Needs (on the DCS PC)
  Python 3 from python.org (the "py"/"pyw" launcher is installed with it)
  Pillow:   open a command prompt and run   py -m pip install pillow
            (check:  py -c "import PIL; print(PIL.__version__)")

Use
  Ctrl+Shift+j (or the Map button in the Navigator window) shows/hides it.
  The window follows the leg ending at the waypoint picked in
  Navigator > DCT Waypoint; with none picked, the leg nearest your aircraft.
  Prev Leg / Next Leg page through the legs and, with a crew, set the leg's
  end waypoint as its target (v1.27); Follow goes back to the leg flown.
  Rebuild draws the maps again. Options > Picture method: see "First test".
  Tracks are magnetic (header "186M", compass labels, kneeboard pages): the
  mod gets the variation at each waypoint from DCS's own magvar model for
  the mission date (per-map estimate if that fails). The map stays drawn
  along the true track, as the ground is.
  The maps are built automatically when the route arrives (a few seconds
  after you spawn) and again if it changes. The status line says
  "Building maps..." / "Maps ready" / what went wrong.

First test in DCS
  Open the window right after spawning: it shows test_pattern.png until the
  maps are ready. DCS has no documented way to show a picture file in a
  window, so four methods are built in. If you see no picture (or only a
  plain box), open Options and press Picture method until the test picture
  appears; the choice is saved (stripMapPicMethod in DCSCrewConfig.lua).
  Saved Games\DCS\Logs\DCSCrew.log says which method is used and any
  errors.

Map tiles (v0.8: picked automatically)
  Put your .mbtiles files in   Saved Games\DCS\DCSCrew\Maps
  (the old MosquitoCrew\Maps and HueyCrew\Maps folders are searched too)
  (the mod creates the folder). Any file names. For each route the mod
  checks every file there and uses the one that covers your waypoints (from
  the file's "bounds", or the tiles under the waypoints if it has none). If
  several cover it: the one set for this map in the config, then a file name
  that matches the map (caucasus, syria, channel, nttr, ...), then the most
  detailed one. None covers it: grey background, and the status line says so.
  The map name comes from the mission (Caucasus, Nevada, Normandy,
  PersianGulf, TheChannel, Syria, MarianaIslands, Falklands, SinaiMap, Kola,
  Afghanistan, Iraq, GermanyCW, ...). The status line and DCSCrew.log
  show which file was used.

Settings (Saved Games\DCS\Config\DCSCrewConfig.lua)
  stripMapHotkey     "Ctrl+Shift+j" (also in the crew window's Options and, since
                     v1.21, in the strip map's Options)
  stripMapPython     "pyw" = find Python automatically (see below); or a full
                     path, e.g. [[C:\Python312\pythonw.exe]] (tried first)
  stripMapMbtiles    optional: one .mbtiles to prefer on any map (its folder
                     is searched too); "" = just use the Maps folder
  stripMapMapsFolder optional: another folder of .mbtiles files, e.g.
                     [[E:\Maps]] (searched as well as the Maps folder)
  stripMapMbtilesByMap  optional: one file per map, e.g.
                     { Caucasus = [[E:\Maps\cauc.mbtiles]], Syria = [[E:\Maps\syria.mbtiles]] }
                     (still only used if it covers the route)
  stripMapKneeboard  true = also write 1200x1600 pages to
                     Saved Games\DCS\Kneeboard\MosquitoFBMkVI or Kneeboard\UH-1H (the DCS kneeboard
                     shows them after the next respawn; OpenKneeboard at once)
  stripMapSpeed      240 kt for legs without a planned speed
  stripMapAutoBuild  false = only build on Rebuild

Files
  Saved Games\DCS\DCSCrew\StripMap\route.csv   your route (same columns
      as waypoint_export.csv plus Name, Speed_kts, Alt_m - the kneeboard GUI
      can open it too)
  ...\win_leg<N>_b<build>.png   the window maps (new names each build,
      because DCS keeps pictures it has loaded; old ones are deleted)
  ...\status.txt, stripmap_error.txt (Python errors)

By hand:  py stripmap.py --csv route.csv --out . --build 1 --theatre Caucasus --mbtiles-dir <folder>

If the window says "DCS won't start Python here"
  On some PCs DCS doesn't let its scripts start programs. Then use the helper:
  double-click  Scripts\DCSCrew\Common\StripMap\StripMap helper.pyw  once,
  before or while DCS runs. It has no window; it builds the maps whenever the
  mod asks (Saved Games\DCS\DCSCrew\StripMap\request.txt) and quits by
  itself 15 minutes after DCS closes. The waiting build starts as soon as it
  runs. To have it start with Windows: Win+R, shell:startup, and put a
  shortcut to the helper there. Log: DCSCrew\StripMap\helper_log.txt.
  The helper runs with the Python that opens .pyw files; check it has Pillow:
  py -c "import PIL"   (if not:  py -m pip install pillow)

If the window says "Python didn't start"
  The mod tries, in order: stripMapPython (if you changed it), the Python
  launcher pyw.exe, every pythonw.exe in C:\Python3NN, C:\Program Files\Python3NN,
  %LOCALAPPDATA%\Programs\Python\Python3NN and %LOCALAPPDATA%\Python\pythoncore-*
  (newest first), then plain "pyw" and "pythonw". The window shows what
  Windows said for each one; DCSCrew.log has the full commands.
  Fix: set stripMapPython = [[C:\PythonNNN\pythonw.exe]] (the folder that has
  python.exe - pythonw.exe is next to it), and install Pillow for that same
  Python:   C:\PythonNNN\python.exe -m pip install pillow

Known limits
  A console window may flash for a moment when a build starts (DCS starts
  programs through cmd.exe).
  Building takes a few seconds per leg (Toni's zoom search draws large maps).
