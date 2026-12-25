DCSCrew - SA342 Gazelle copilot (Gazelle project, DCSCrew 1.30 code; NOT TESTED IN DCS)
========================================================================================
Polychop SA342 Gazelle (community mod), every variant: DCS types SA342M, SA342L,
SA342Mistral, SA342Minigun (anything containing "SA342"). One profile, one copilot.
Nothing here has been flown in DCS. The offline tests (test/gazelle) use stand-ins.

SANDBOX-FIRST (Toni, 15 Dec 2026)
  The crew always runs in the DCSCrew client world (Common\Client\ClientWorld.lua):
  single player, multiplayer host and multiplayer client alike, even when the
  mission scripting environment can be reached. It only uses the export side:
  LoGet* data, Export.LoSetCommand, GetDevice (radio tuning), Export world objects
  and the ATC contact from DCS radio messages. No net.dostring_in('mission') crew,
  no F10 menu, no F10 marks, no DF beacons, no flares, no trigger text.
  DCSCrew.log says once per mission:
    Gazelle: sandbox-first - crew runs in client/sandbox mode (single player),
    mission environment not used
  (or "(host)" / "(multiplayer client)").
  Middle Way: the crew already lives where the Middle Way plan puts every crew
  (PENDING.md "Middle Way plan"); a later mission bridge would only add the items
  under "Not in the Gazelle" below, no rework of the profile.

FILES
  profile.lua            the profile (key "SA342", flags 11701-12531, sandboxFirst)
  SA342_CopilotAI.lua    the copilot script (made from the OH-6A's by
                         tools/port_sa342_from_oh6.py - edit the tool, not this file)
  Crew\CrewCalls.lua     voice calls (approach, vortex, hover drift, limits, hover torque)
  Radio\SA342Radios.lua  VHF AM / UHF / FM / ADF reading, tuning, transmit selector
  MagVar\SA342MagVar.lua magnetic variation hook
  Hover\HoverHold.lua    the hover hold (Hover > Hover Control) and Level Flt (Control - Level Flt)
  Nav\SA342Nadir.lua     Radio > NADIR to Current (keys the current point into the NADIR as BUT 9)
  Sounds\                the OH-6A copilot's clips (same voice), + vol80/60/40/20

WHEEL (top level)
  Nav Updates, DCT Marker, DCT Waypoint, Hover, Control - Level Flt, Divert, Radio, Status, Settings
  Hover > Hover Control, Move Up, Move Down, Turn Left, Turn Right
  (v1.32: the wheel shows "Control - Level Flt" as "Control Lvl Flt" - 15 characters.
  Either Control item hands back whichever hold is active.)

HOVER HOLD
  In a stable hover pick Hover > Hover Control. The copilot says
  "I have control" and holds the spot over the ground, the height above the ground
  at that spot and the heading. Move Up / Move Down: 10 ft a click, Turn Left /
  Turn Right: 10 degrees a click; clicks add up, he moves there smoothly. Hover
  Control (or Control - Level Flt) is the only way back ("You have control"): the pilot's stick, collective
  and pedals are ignored while he has it (Toni: no accidental handovers, no
  pilot-override takeover).
  He declines with the reason unless: ground speed < 6 kt, |vertical speed| < 200 fpm,
  3 ft <= height < 700 ft (v1.35; was 150), bank and pitch within 10 degrees, rotor not low, own-
  aircraft export allowed and Export.LoSetCommand there. (v1.31; v1.30: 3 kt / 100 fpm.)
  He hands back by himself, with the reason (text, voice, DCSCrew.log): own-aircraft
  data gone 0.5 s (destroyed, crew dead or ejected, slot left), rotor < 340 rpm or
  NG < 30,000 rpm for 1 s (rotor / engine failure), bank > 20 or pitch > 15 degrees,
  more than 15 m from the spot or 15 m off the height (v1.32; v1.31: 30 / 25 / 30 m),
  touchdown, an axis reversed
  twice, own-ship export blocked, mission stop (quietly); v1.31: the roll or pitch
  still swinging wider after he halved that axis's gains ("the roll is oscillating");
  v1.32: in the first 3 s the bank or pitch more than 8 degrees from the engage
  attitude or a roll / pitch rate over 15 deg/s ("it's diverging"), and at any time
  a cyclic axis at his control limit for over 1 s while that axis keeps going away.
  His own loops on the joystick axis commands (Export.LoSetCommand 2013 pitch,
  2014 roll, 2015 rudder, 2087 collective); the Gazelle's CVS auto-hover, ALT and
  speed modes are never touched; the SAS stays as the pilot set it. When he hands
  back he stops sending, so the controls stay where he left them until moved.
  ALL ASSUMED (not tested in DCS): that LoSetCommand from the hooks reaches the
  Gazelle's flight model; the cockpit args read back (StickPitch 74, StickRoll 71,
  Rudder 266, Collective 104); which way each axis moves the helicopter (+ = nose
  up / right / right pedal / up). At each engage he probes every axis (a tiny step,
  about 0.25 s) and logs what moved; a watchdog flips an axis that turns out
  reversed once (logged with the setting to fix it).
  v1.31 (Toni's first test; not yet tested in DCS): the probe's guess is what his
  log measured (arg 74 = -command, 71 / 266 = command, 104 = -0.5 x command + 0.5),
  so nothing moves at engage; a wrong guess is corrected on the next frame. The
  collective's direction comes from the probe (arg 104 up = lever up; in the Gazelle
  + command = lever down, crewHoverCollSign -1 by default; a config value wins).
  Softer roll / pitch / position loops, an oscillation guard (a growing swing halves
  that axis's gains, then he hands back), raw log lines 4 a second for 20 s with
  the rates and the P / D / I parts.
  v1.32 (Toni's v1.31 test; not yet tested in DCS): no more mirror switch or slope
  learning. Fixed slopes from the v1.30 log (arg 74 = -1 x command + c, 71 = +1, 266
  = +1, 104 = -0.5 x command + 0.5); at engage he finds only the offset c of each axis
  (pitch / roll about -0.09 in Toni's log): he sends the command that should match the
  pilot's arg (with the last good c of this flight, else 0), waits for the arg to
  settle, corrects, then checks a 0.02 step goes the expected way and |c| <= 0.35.
  If a check fails he declines with the reason and first puts every control back
  exactly on the pilot's position. A failed engage keeps nothing. The log lists the
  offsets. Roll gains 0.006 / 0.003 / 0.012, pitch 0.02 / 0.006 / 0.012.
  Settings (config.SA342): crewHoverPitchSign / RollSign / YawSign / CollSign (1 / -1),
  crewHoverMaxGsKt (6), crewHoverMaxVsFpm (200), crewHoverMaxAglFt and the exit limits
  (crewHoverExitBankDeg 20, crewHoverExitPitchDeg 15, crewHoverExitPosM 15),
  crewHoverEarlyS (3) / crewHoverEarlyDeg (8) / crewHoverEarlyRateDeg (15),
  crewHoverSatS (1), crewHoverOscGuard (true).
  v1.32 position loop firmer: crewHoverPosK 0.18 (0.12), crewHoverMaxSpeedMs 1.5
  (1.0), crewHoverVelKi 0.05 (0.04), crewHoverMaxTiltDeg 6 (5).
  v1.44 crosswind: crewHoverMaxTiltDeg 12 (6), the wind trim may use all of it,
  crewHoverExitPitchDeg 18 (15).

  v1.33 (Toni's v1.32 cruise test; not yet tested in DCS): if he declines, each control
  goes back to ONE estimate of where you had it and never more than 0.05 from it (v1.32
  chased the stick arg to full forward cyclic). If it isn't exactly back he says "move
  your cyclic to take it back" - a small move of your joystick does. The probe waits for
  the stick arg to stop moving (it moves at most ~0.15 a frame); offsets kept per mode;
  offset limit 0.6. Level Flt: first cyclic command assumes your joystick is centred
  (crewLevelProbeGuess "centered" / "last") and he waits for a steady stick after FMAG
  goes off (0.3 s, at most 1.5 s). Hover unchanged. The log has the stick args every
  frame for the first 1 s of every engage ("trace +").
  Settings: crewHoverRestoreMaxDev (0.05), crewHoverTraceS (1), crewLevelProbeGuess,
  crewLevelBrakeSteadyS (0.3), crewLevelBrakeSteadyTol (0.004), crewLevelBrakeMaxS (1.5).

  v1.34 (Toni's v1.33 log; not yet tested in DCS): your own controls. If a stick arg
  stays off his command (your hand or feet), or the pedals push without turning, he
  says once "Boss, I have control. Hands off the controls please." (again after 8 s at
  the earliest) and keeps control - your input never hands it back, and there is no sign
  flip. Pedals: yaw to trim, he holds position and height and retries the heading every
  2 s, silently. Cyclic / collective: that axis keeps his last input, the others fly on.
  After 10 s overridden: "You have control" with the reason, brake back on.
  Settings: crewHoverOverrideBlockS (10), crewHoverHandsOffRepeatS (8),
  crewHoverOverrideTol (0.05), crewHoverOverrideS (0.5), crewHoverPedalBlockOff (0.15),
  crewHoverPedalBlockRate (0.3), crewHoverPedalDetectS (2), crewHoverPedalBlockErrDeg
  (3), crewHoverPedalRetryS (2).
  The low-limit line is voiced at once with the text, every press ("Five feet is as
  low as I go. You land it." at 5 ft; "That's as low as I go..." otherwise).
  Level Flt (Toni's 16 Dec log): the first cyclic command now comes from the last offset
  (crewLevelProbeGuess "last" - with "no trim" and a springless stick it is 0), and the
  probe gives a lagging stick arg 0.15 s before judging it. Pitch authority 0.25 (was
  0.15); the "control limit" handback only while the altitude error grows. Engaged
  climbing or sinking at more than 200 fpm he says "levelling off", levels off, then
  "levelling off, holding X ft" (crewLevelCaptureFpm, 0 = off).
  v1.35 (Toni's choice; not tested in DCS): for that level-off only he also moves the
  collective - down to stop a climb, up to stop a sink, at most 0.05 arg/s
  (crewLevelCaptureCollRate), within 0.15 arg of where you had it
  (crewLevelCaptureCollAuthority), not up above crewHoverTorqueMax - with a pedal
  feed-forward for the torque (crewLevelCollYawFF 0.7: more collective, right pedal).
  He says "levelling off, using the collective, then freezing it"; once level (VS under
  50 fpm for 2 s) "levelled off, holding X ft, collective frozen", and from there the
  collective is frozen again and only the cyclic flies it. Engaged level, the collective
  never moves. crewLevelCaptureColl = false: the v1.34 cyclic-only capture.

  v1.34 (Toni's request; not yet tested in DCS): step calls. Every Move Up / Down, Turn
  Left / Right click moves the target at once; after no click of that axis for
  crewHoverCallQuietS (1.2 s) he says once "Moving up." / "Moving down." / "Turning
  left." / "Turning right." with the text (final target). A click the other way restarts
  the timer and the call follows the net change; net zero = no call. No call after the
  handback. Limit texts ("as low as I go") stay immediate.

MAGNETIC BRAKE (v1.32; NOT tested in DCS)
  Default (crewHoverBrakeMethod = "fmag", hover and Level Flt): at engage, if the
  magnetic brake switch (FMAG, arg 65) is ON, he switches it OFF ("I have control,
  turning off the magnetic brake"); at every handback - Control, a safety exit or a
  decline - he switches it back ON ("You have control, magnetic brake is back on").
  If it was already off: "the magnetic brake is already off" / "stays off, as you
  had it". If you left the Gazelle he doesn't touch it. Clicks: GetDevice(7)
  performClickableAction(3007, 0 / 1) (ASSUMED). Clips cp_magbrake_off / _on play
  after the "I have control" / "You have control" clips (see Sounds\README.txt).
  Opt-in, UNTESTED: crewHoverBrakeMethod = "trimmer" - he holds the stick trimmer
  (device 8, 3007 = 1, released 3008 = 0) and leaves the brake on. Falls back to
  FMAG when the trimmer can't be pressed, the probe fails with it held, or in the
  first 3 s the cyclic doesn't answer (then FMAG for the rest of the flight; a new
  mission tries the trimmer again). "none" leaves both alone. After every handback
  1 s of the stick args is logged ("after the handback ... no step / MOVED").

LEVEL FLT (v1.32, "Control - Level Flt"; NOT tested in DCS)
  A port of the OH-6A autopilot's altitude hold (Autopilot\AltHold.lua v1.13+).
  He takes it at >= 40 kt IAS, bank within 30 and pitch within 20 degrees, airborne,
  rotor not low; else he declines ("too slow for me to hold it", clip cp_too_slow;
  "level it out a bit first", cp_level_first). He holds the altitude at engage with
  the cyclic pitch (vertical speed first, then the altitude), rolls the wings level
  (5 deg/s) with the cyclic roll and only damps the yaw with the pedals (sideslip +
  yaw rate); the collective stays frozen where you had it. Your stick, collective
  and pedals are ignored; only the Control items give it back (FMAG back on). He
  lets go below 30 kt, past 30 deg bank / 20 deg pitch, a cyclic axis at its limit
  for over 1 s while it keeps going away, low rotor / NG, data lost, touchdown.
  Move Up / Down and Turn Left / Right are for the hover hold only. Raw log lines
  "Level Flt raw N s" every 1 s for 30 s, then every 5 s.
  Gains (ALL ASSUMED, stand-in only): roll 0.006 / 0.003 / 0.004 (authority 0.10),
  pitch 0.018 / 0.007 / 0.006 + FF 0.007 per deg (authority 0.15), altitude Kh 0.3,
  Kv 1.2, Ki 0.005; yaw damper 1.45 / 0.87 / 2.9 (authority 0.15).
  Settings: crewLevelMinEngageKt (40), crewLevelLetGoKt (30), crewLevelMaxBankDeg
  (30), crewLevelMaxPitchDeg (20), crewLevelYawDamper (true), crewLevel* gains.

NADIR TO CURRENT (v1.35, NOT TESTED IN DCS)
  Radio > NADIR to Current (wheel "NADIR->Current"): the copilot keys the current
  point (DCT Marker / DCT Waypoint / Divert) into the NADIR as BUT 9 - only when you
  pick the item, never on a DCT change; BUT 1-8 are never touched. The NADIR must be
  on and aligned (no ERR / NAV / PANNE); he sets the mode knob to TERRE and the
  parameter knob to BUT, then 9 ENT, EFF, N/S + lat, DOWN, EFF, E/W + long, ENT
  (minutes to 0.1, 3-digit degrees from 100 deg) and reads the display back.
  Otherwise he says why ("NADIR not aligned", "No current point") and presses nothing.
  DCSCrew.log "SA342Nadir:" lines: knobs before / after, every key, the EFF count,
  the readback. Settings (ASSUMED): nadirButArg (1.0), nadirTerreArg (0.4), nadirKeys,
  nadirEffMax (10), nadirEffCount (8), nadirAlignCautions, nadirIndication,
  nadirLonDigits, nadirTiming. Voiced: cp_nadir_* / cp_no_current_point.

MULTIPLAYER CLIENT
  Runs the same as in single player (the client world is the only path anyway). It
  needs the server to allow own-aircraft export; if not, the crew stands down and
  the hover hold declines ("this server blocks own-aircraft data").

THROUGH THE MISSION BRIDGE (v1.36, not yet tested in DCS)
  In single player and as host the mod's mission bridge is up for the Gazelle too
  (dcs.log / DCSCrew.log: "mission bridge: up"): F10 marks (TGT / LZ / DF), DF
  beacons (Divert > Divert Beacon, Radio > ADF to DF Mark), Divert > Signal Flares,
  "We're hit" / "Taking fire". On a multiplayer client or in a protected mission
  there is no bridge and those items answer "not available".

NOT IN THE GAZELLE (sandbox-first; mission environment only)
  The F10 menu (crew window / wheel instead), DCS trigger text, crew state in the
  mission.

LIMITS USED FOR THE CALLS (ASSUMED from the manual / Chuck's guide)
  torque lamp 95 %, T4 red 550 C, NG alarm 44,300 rpm (max 45,000), rotor green
  360-400 rpm, red 430. No N2 call (single-shaft Astazou). "T4 high" and "NG high"
  are text only until clips exist.
