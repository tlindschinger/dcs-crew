----------------------------------------------------------------
-- Aircraft\SA342\Hover\HoverHold.lua  v0.01 (DCSCrew 1.30, Gazelle project; v1.31 / v1.32 fixes below)
-- Hover hold for the Polychop SA342 Gazelle (Toni's spec, 15 Dec 2026): in a
-- stable hover the pilot hands control to the copilot from the crew window's
-- wheel ("Hover > Hover Control"; the Gazelle has no F10 menu). The copilot holds
--   * the ground position where he took it (LoGetSelfData Position, x north / z east),
--   * the height above the ground at that hover point, and
--   * the heading.
-- v1.31 (Toni's first DCS test, SP: both engages ended "attitude beyond my limits" after ~5 s,
-- the roll swinging wider each time; the collective went the wrong way for ~3 s). NOT yet tested
-- in DCS: gates 6 kt / 200 fpm; the collective's sign comes from the probe (arg 104 up = lever
-- up); much softer cyclic and position loops; an oscillation guard (OSC below); raw log lines 4 a
-- second for the first 20 s with the rates and the P / D / I terms.
-- v1.32 (Toni's v1.31 test, SP: the probe's mirror switch misfired on the cyclic trim offset -
-- a bogus +0.25 roll base, 22 deg of bank, a 30 m slide; on the second engage a mirrored roll /
-- pitch command at 38 ft before the decline). NOT yet tested in DCS: fixed slopes, only the trim
-- offset is found (AXES 3), consistency checks and a decline that puts the controls back first;
-- early-divergence and saturation exits, exits 20 deg / 15 deg / 15 m; gains re-checked on a
-- stand-in fitted to his log.
-- v1.32 also (Toni approved, 15 Dec 2026; NOT tested in DCS):
--   * MENUS: the wheel's top-level item is now "Control - Level Flt" (shown "Control Lvl Flt" on
--     the wheel, its 15-character limit) and the Hover submenu's is "Hover Control". Either one
--     hands back whichever hold is active; the two holds never run together.
--   * BRAKE: the magnetic brake switch (FMAG, device 7 command 3007, arg 65) is switched OFF at
--     engage if it was on ("I have control, turning off the magnetic brake") and back ON at every
--     handback ("You have control, magnetic brake is back on") - only if it was on at engage (else
--     "already off" / "stays off, as you had it"), never when the pilot left the Gazelle. That is the
--     DEFAULT (crewHoverBrakeMethod = "fmag"). Holding the trimmer instead ("trimmer") is opt-in
--     and UNTESTED: it falls back to FMAG if the trimmer can't be pressed, the probe fails with it
--     held, or the response check sees the cyclic not answering (then FMAG for the rest of the flight).
--   * LEVEL FLT ("Control - Level Flt"): a port of the OH-6A Autopilot\AltHold.lua (v1.13+) - cyclic
--     pitch holds the altitude at engage (vertical-speed-led), cyclic roll levels the wings, the
--     pedals only damp the yaw, the collective is frozen where the pilot had it. Gates >= 40 kt IAS,
--     bank within 30, pitch within 20; lets go below 30 kt, past 30 / 20 deg, saturation, rotor / NG,
--     data lost. See LEVEL FLT in DEFAULTS.
--   * v1.35 (Toni approved 16 Dec; NOT tested in DCS): engaged climbing / sinking at more than
--     crewLevelCaptureFpm, the copilot also moves the collective for the level-off only (down for a climb,
--     up for a sink; rate- and authority-limited, a torque-reaction pedal feed-forward), then freezes it
--     again at the new setting. Engaged level, the collective never moves. See crewLevelCaptureColl.
--   * a firmer position loop (Toni's 2.7 m/s engage drift: 7.5 m out, ~8 s to creep back).
-- v1.43 (Toni, 19 Dec; NOT tested in DCS): Hover > "Follow Viviane" (SA342M) / "Follow Athos" (SA342L), while
-- the copilot holds the hover. He turns the ADI source selector to CAM (FLIGHT_CONTROLS device 9, command 3007,
-- arg 218: 0 ART / 0.33 CAM (VIS) / 0.66 VHF / 0.99 DOP) and steers the hover heading onto the sight line from
-- the ADI's vertical bar (arg 118, Toni's v1.41 test: -0.68 = 3 deg left or more, +0.68 = 3 deg right or more,
-- 0 = on it): bar on its stop -> heading target FOLLOW_LEAD deg toward that side (he turns at
-- crewHoverTurnDegS); inside 3 deg -> heading target = heading + bar / 0.68 * 3 deg. Selecting it again,
-- Turn Left / Right or handing back stops it and puts the selector back where the pilot had it. If the
-- selector doesn't show CAM after 1 s he says so and stops. Same bar scale assumed for the Athos (Toni: ~3 deg).
-- Hover > Move Up / Move Down: the height target +-10 ft per click; Turn Left /
-- Turn Right: the heading target -+10 deg per click. Clicks add up; the copilot
-- moves to the new target smoothly (crewHoverClimbFtS ft/s, crewHoverTurnDegS deg/s).
-- "Hover Control" or "Control - Level Flt" is the ONLY way the pilot gets control back
-- (Toni: the real stick, collective and pedals are IGNORED - no pilot-override
-- takeover, so no accidental handovers). Safety exits hand back by themselves,
-- with "You have control" and the reason (text + DCSCrew.log): see EXITS below.
-- Hooks/GUI environment (export side): runs the same in single player, as host and
-- as a multiplayer client (sandbox-first). Needs Export.LoSetCommand and own-ship
-- export (LoIsOwnshipExportAllowed) - if the server blocks it the copilot declines.
--
-- NOT the Gazelle's own autopilot: the CVS auto-hover / ALT / speed modes are never
-- touched (Toni). The SAS stays as the pilot set it. DCSCrew's own loops:
--   position error -> wanted ground speed (<= crewHoverMaxSpeedMs) -> wanted
--   acceleration (+ slow integral for the wind) -> pitch / bank target around the
--   attitude at engage (<= crewHoverMaxTiltDeg) -> cyclic (PD + small I);
--   height error -> wanted vertical speed -> collective (P + I), torque guard;
--   heading error -> wanted yaw rate -> pedals (P + I).
-- Every output: an offset from where the control was at engage, within an authority
-- and moving at most a set rate per second (smooth, no jumps).
--
-- AXES (ALL ASSUMED, not tested in DCS - the log says what it found at each engage):
--  1. The Gazelle's joystick axes (Input\SA342_PILOT\joystick\default.lua l.89-92):
--     roll iCommandPlaneRollDelta (2014), pitch iCommandPlanePitchDelta (2013), rudder
--     iCommandPlaneRudderDelta (2015), collective iCommandPlaneCollective (2087), -1..1.
--     ASSUMED: Export.LoSetCommand(cmd, value) from the hooks reaches the Gazelle's
--     flight model like the joystick does. If it doesn't, the probe sees no stick move
--     and the copilot declines ("the cyclic doesn't answer").
--  2. Cockpit args (mainpanel_init.lua / arg_int.lua): StickPitch 74, StickRoll 71,
--     Rudder 266 (-1..1), Collective 104 (0..1). v1.32: FIXED slopes from Toni's clean
--     v1.30 probe (SP): arg 74 = -1 * command + c, arg 71 = command + c, arg 266 =
--     command + c, arg 104 = -0.5 * command + 0.5 (+ c). c is the trim offset (the
--     Gazelle's trimmer / magnetic brake; ~-0.09 to -0.11 on both cyclic axes in his
--     log, 0 on the pedals). Only c is found at engage - no slope is learned and nothing
--     but the last good c of this flight is carried to the next engage.
--  3. Probe at engage (v1.32): every arg must be readable (else he declines before
--     sending anything). Each axis gets u = (arg at engage - c_last) / k, where c_last
--     is the last good c of this flight (else the nominal c); once the arg has settled
--     (2-3 frames, steady), c = arg - k * u and u = (arg at engage - c) / k goes out -
--     repeated (at most 3 times) until the arg shows the pilot's position within 0.01.
--     So the first frames are off by at most |c - c_last| (~0.1, ~50 ms). Then a tiny
--     step (crewHoverProbeStep) must move the arg the way k says (0.5 .. 2 x the
--     expected move). Declines - with the reason, after putting every control back to
--     the pilot's position (the arg he had at engage) - when an arg doesn't answer,
--     runs the wrong way, moves too much, doesn't settle within 0.8 s, or |c| > 0.35.
--     (v1.31's "mirror if the arg moves" misfired on the trim offset in Toni's v1.31 test:
--     a bogus +0.25 roll base and 22 deg of bank - removed.)
--     v1.33 (Toni's v1.32 cruise log, l.1280-1403): the stick arg moves at most ~0.15 per
--     frame; the cruise trim offset (~+0.36 on arg 74) was 0.45 from the hover's c_last, so
--     "the first read that moved" caught it mid-way (c +0.067 every time), the verify read
--     looked "the wrong way" and the secant restore drove pitch to -1.000 (full forward).
--     Now: that first read counts only for a move < 0.12; corrections must agree with the
--     fixed slope; |c| <= 0.6; c_last per mode; a decline puts each axis on ONE estimate
--     (verified > fixed slope through the last settled read > the first command) and never
--     more than crewHoverRestoreMaxDev (0.05) from it - no secant, no chasing. Level Flt:
--     the first cyclic command from c_last / nominal c (crewLevelProbeGuess "last", v1.34;
--     v1.33 "centered") and the probe waits for steady stick args after FMAG off. A per-frame
--     arg trace for 1 s. v1.34: a command that should move an arg is never judged "doesn't
--     answer" before 6 frames and 0.15 s (Toni's arg took up to 4 frames).
--  4. Which way each axis moves the helicopter (crewHover*Sign, ASSUMED): + pitch
--     command = stick BACK (nose up), + roll = right, + rudder = right pedal (nose
--     right), + collective = UP. The collective's comes from the probe - arg 104 up is lever
--     up (Toni's log: torque and height rose with it), so the sign is the sign of the
--     probe step's arg move (-1 in his Gazelle: + command = lever DOWN); an explicit
--     crewHoverCollSign in the config wins. Pitch / roll / yaw: not derived (no cockpit
--     truth for "which way is nose up" on arg 74), ASSUMED +1 and logged (Toni's v1.31
--     log agrees: - pitch command nosed down, + roll rolled right). A watchdog flips an axis once if the helicopter goes
--     the wrong way while the copilot corrects ("pitch looks reversed - sign flipped,
--     set crewHoverPitchSign = -1"); a second time on the same axis he hands back.
--  5. The pilot's joystick only sends when it moves; the copilot sends every frame, so
--     his inputs win (stick moves ignored, as Toni wants). When he hands back he stops
--     sending: the last inputs stay until the pilot moves his controls.
--  6. Height: LoGetAltitudeAboveGroundLevel at engage fixes the ground height at the
--     hover point; then height = sim altitude - that ground height (smooth even if a
--     gust pushes the helicopter over a slope). The radar altimeter (arg 94) is read for
--     the texts and the log only.
--
-- GATES (engage; ASSUMED values, Toni's suggestions): in the Gazelle, airborne (sim
-- AGL >= crewHoverMinAglFt), ground speed < crewHoverMaxGsKt (6 kt; v1.30 3), |vertical
-- speed| < crewHoverMaxVsFpm (200 fpm; v1.30 100), height < crewHoverMaxAglFt (700 ft; v1.35, was 150), bank / pitch
-- within crewHoverMaxBankDeg / crewHoverMaxPitchDeg (10 / 10), rotor rpm not low.
-- Else he declines with the reason.
-- v1.37 (Toni; NOT yet tested in DCS): a hover-hold decline for the flight parameters - too high, still moving
-- (GS), climbing / sinking (VS), bank / pitch ("level it out first", after cp_level_first) - also plays
-- cp_stabilize_please.ogg ("Stabilize it for me please, Boss."), the text unchanged, at most once every
-- crewHoverStabilizeEveryS (5 s). NOT for: on the ground, rotor low, no AGL / own-aircraft data / export
-- blocked / no LoSetCommand, an unreadable arg, the probe / brake declines, any Level Flt decline.
-- EXITS (hand back by himself; ASSUMED values): left the Gazelle / slot / mission
-- stopped, own-aircraft data gone (destroyed, crew dead or ejected), rotor rpm <
-- crewHoverExitNr (340) or NG < crewHoverExitNg (30000 rpm) for 1 s (rotor / engine
-- failure), bank > crewHoverExitBankDeg (30; v1.32-1.44 20) or pitch > crewHoverExitPitchDeg
-- (25; v1.44 18, v1.32 15), more than crewHoverExitPosM (15 m; v1.31 30) from the hover point or
-- crewHoverExitHeightM (15 m) off the height target, touching down, an axis reversed
-- twice, own-ship export blocked, a cyclic axis still oscillating with its gains halved
-- (OSC). v1.32: EARLY - in the first crewHoverEarlyS (3 s) of the hold, bank or pitch
-- more than crewHoverEarlyDeg (8 deg) from the engage attitude or a roll / pitch rate
-- over crewHoverEarlyRateDeg (15 deg/s); SAT - a cyclic axis at its authority limit for
-- more than crewHoverSatS (1 s) while its attitude error or its position error grows.
-- OSC (v1.31, crewHoverOscGuard): three half swings of the pitch or bank error in a row,
-- reversing and each >= 1.35 x the one before (the last >= 4 deg; v1.31 1.2 / 2.5): that axis's gains are
-- halved (logged); if it happens again, or the swing reaches 25 deg (v1.31 18), he hands back -
-- "the roll is oscillating" - before the 30 deg exit.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", engaged = false, VERSION = "0.01", state = "off" }

    local KT, FT, FPM, G = 0.514444, 0.3048, 0.00508, 9.81
    local D2R, R2D = math.pi / 180, 180 / math.pi
    local RAMP_ACC_H, RAMP_ACC_HDG = 0.15, 1.5   -- target ramps speed up / slow down at m/s2, deg/s2
    local RATE_TAU = 0.05                   -- rate filter, s (v1.31; v1.30 0.1 s - less phase lag in the damping)
    local GAP_S = 0.5                       -- a longer frame gap (pause, alt-tab): filters restart

    local DEFAULTS = {
        -- gates (ASSUMED; Toni, after the first DCS test: GS < 6 kt, |VS| < 200 fpm; < ~150 ft AGL)
        crewHoverMaxGsKt = 6, crewHoverMaxVsFpm = 200, crewHoverMaxAglFt = 700, crewHoverMinAglFt = 3,
        crewHoverMaxBankDeg = 10, crewHoverMaxPitchDeg = 10, crewHoverMinNr = 350,
        -- v1.37 (Toni): an out-of-parameters hover decline also plays cp_stabilize_please.ogg ("Stabilize it for me
        -- please, Boss."), at most once every crewHoverStabilizeEveryS (0 = every decline, < 0 = never)
        crewHoverStabilizeEveryS = 5,
        -- exits (ASSUMED)
        crewHoverExitBankDeg = 30, crewHoverExitPitchDeg = 25, crewHoverExitPosM = 15, crewHoverExitHeightM = 15,   -- v1.45 (Toni: handed back for pitch in normal air) 30 / 25 (v1.44 20 / 18; v1.32 20 / 15)
        crewHoverEarlyS = 3, crewHoverEarlyDeg = 8, crewHoverEarlyRateDeg = 15, crewHoverSatS = 1,   -- v1.32 early-divergence / saturation exits
        crewHoverSatGrowDeg = 2, crewHoverSatGrowM = 3,   -- v1.45: at the limit, the error must grow this much (was 0.5 / 0.5)
        crewHoverExitNr = 340, crewHoverExitNg = 30000, crewHoverTorqueMax = 95,
        -- targets
        crewHoverStepFt = 10, crewHoverStepDeg = 10,
        crewHoverSideStepFt = 10,     -- v1.44 (Toni): Move Left / Move Right shift the hover point this far sideways
        -- v1.46 (Toni, 21 Dec: several Move Right presses in a row put the hover point out of limits and he handed
        -- back): a move is refused while it would put the hover point more than crewHoverMoveMaxM from where the
        -- aircraft is ("Wait for me to get stabilized first"). 8 m (Toni, 22 Dec: allow two presses): two 10 ft
        -- steps from a settled hover are ~6.1 m; a third before he has caught up (~9 m) waits. Inside the 15 m exit.
        crewHoverMoveMaxM = 8,
        -- v1.34 (Toni): one voice call per step axis ("Moving up / down", "Turning left / right") after no further click
        -- of that axis for crewHoverCallQuietS; every click still moves the target at once
        crewHoverCallQuietS = 1.2,
        -- v1.34 (Toni's v1.33 log: his feet on the pedals overrode LoSetCommand 2015): an axis is "not answering" when
        -- the yaw offset is >= crewHoverPedalBlockOff from trim for crewHoverPedalDetectS with |r| < crewHoverPedalBlockRate
        -- and the heading error not shrinking, or when arg 266 is off the command sent (crewHoverOverrideTol for
        -- crewHoverOverrideS). Toni (approved): any of it says "Boss, I have control. Hands off the controls please."
        -- (cp_hands_off.ogg; at most every crewHoverHandsOffRepeatS); yaw back to trim, a quiet retry every
        -- crewHoverPedalRetryS; still overridden after crewHoverOverrideBlockS on an axis -> the normal handback.
        -- The cyclic / collective: the arg check only, same call, same timeout.
        crewHoverOverrideBlockS = 10, crewHoverPedalBlockOff = 0.15, crewHoverPedalBlockRate = 0.3, crewHoverPedalDetectS = 2,
        crewHoverPedalBlockErrDeg = 3,   -- ... and the heading error at least this (a steady hold on a big pedal offset is fine)
        crewHoverPedalRetryS = 2, crewHoverOverrideTol = 0.05, crewHoverOverrideS = 0.5,
        crewHoverHandsOffRepeatS = 8,
        crewHoverMinTargetFt = 5, crewHoverMaxTargetFt = 700,
        crewHoverClimbFtS = 2, crewHoverTurnDegS = 3,
        -- position loop (gains ASSUMED, tuned on test/gazelle/hover_hold_test.py's stand-in only).
        -- v1.31 softer (Toni's first test: a growing roll oscillation): v1.30 PosK 0.25, MaxSpeed 2,
        -- VelK 0.6, VelKi 0.08, MaxTilt 8, TiltRate 6
        -- v1.32 firmer (Toni's log: a 2.7 m/s engage drift peaked at 7.5 m and crept back with a
        -- ~8 s time constant against the wind): v1.31 PosK 0.12, MaxSpeed 1.0, VelKi 0.04, MaxTilt 5.
        -- Stand-in, 2.7 m/s engage drift: back under 1 m in ~8.5 s (was ~10.5 s); with a steady
        -- 0.4 m/s/s side load the standing error is 0.05 m (was 0.22 m). VelK and TiltRate are
        -- kept so the outer loop costs little margin (linear check on the nominal stand-in: roll
        -- PM 61 -> 53 deg, GM 3.7 -> 3.5; pitch PM 54 -> 46 deg, GM 3.4 -> 3.3).
        crewHoverPosK = 0.18, crewHoverMaxSpeedMs = 1.5, crewHoverVelK = 0.5, crewHoverVelKi = 0.05,
        crewHoverMaxTiltDeg = 15, crewHoverTiltRateDeg = 4,   -- v1.45 15 (Toni's v1.44 test: bank 11-12 deg in a crosswind)   -- v1.44: 12 (was 6) - Toni's v1.43 test: a 15 kt crosswind from 3 o'clock needed more than 6 deg of bank
        -- cyclic inner loops: offset = Kp * error (deg) - Kd * rate (deg/s) + I.
        -- v1.31: much lower, more damping relative to Kp (stand-in: gain margin ~4 in roll with
        -- 0.15 s lag + 0.08 s response; stable from x0.3 to x3 the stand-in's sensitivity).
        -- v1.30: pitch and roll 0.06 / 0.012 / 0.03, authority 0.25, rate 0.4/s (that rate limit
        -- turned the larger swings into a lagging triangle wave - more phase lag, a growing swing)
        -- v1.32: re-checked on the stand-in FITTED to Toni's v1.31 log (roll 500 deg/s2 per unit, 0.19 s
        -- late; pitch 184, 0.23 s): v1.31 roll 0.004 / 0.0018 had a gain margin of 6 but only 25 deg of
        -- phase margin (a slow, poorly damped roll); pitch 0.025 / 0.008 a gain margin of only 2.7.
        -- Now roll gain margin 3.7, phase margin 47 deg; pitch 3.4, 56 deg (inner loops, with the lag).
        crewHoverPitchKp = 0.02, crewHoverPitchKd = 0.006, crewHoverPitchKi = 0.012,   -- v1.31 0.025 / 0.008 / 0.012
        crewHoverRollKp = 0.006, crewHoverRollKd = 0.003, crewHoverRollKi = 0.012,     -- v1.31 0.004 / 0.0018 / 0.012
        crewHoverCyclicAuthority = 0.35, crewHoverCyclicRate = 0.6,   -- v1.45 0.35 (was 0.2; Toni's v1.44 test: pitch at 0.20 in a crosswind)
        -- collective: offset = Kp * (wanted - actual vertical speed, m/s) + I
        crewHoverHeightK = 0.6, crewHoverMaxVsMs = 1.0, crewHoverCollKp = 0.15, crewHoverCollKi = 0.04,
        crewHoverCollAuthority = 0.25, crewHoverCollRate = 0.15,
        -- pedals: offset = Kp * (wanted - actual yaw rate, deg/s) + I
        crewHoverHeadingK = 0.8, crewHoverMaxYawRateDeg = 6, crewHoverYawKp = 0.05, crewHoverYawKi = 0.012,   -- v1.31 (v1.30 0.1 / 0.02: stable in DCS at x1, a 5 deg swing at x3 with lag)
        crewHoverYawAuthority = 0.3, crewHoverYawRate = 0.4,
        -- axes (AXES 1-4, ASSUMED)
        crewHoverPitchCmd = 2013, crewHoverRollCmd = 2014, crewHoverYawCmd = 2015, crewHoverCollCmd = 2087,
        crewHoverPitchSign = 1, crewHoverRollSign = 1, crewHoverYawSign = 1, crewHoverCollSign = -1,
        crewHoverProbeStep = 0.02,
        crewHoverOscGuard = true,   -- v1.31: halve an oscillating cyclic axis's gains, then hand back
        -- BRAKE (trimmer branch, Toni's proposal; ALL ASSUMED, not tested in DCS): "trimmer" = hold the
        -- stick trimmer while he flies (magnetic brake stays ON), "fmag" = switch the magnetic brake off
        -- and back on at handback (only if it was on), "none" = leave both alone (v1.32 main)
        -- v1.32 final (Toni, 15 Dec 2026): "fmag" is the DEFAULT for the hover and Level Flt; "trimmer" is opt-in only,
        -- UNTESTED (whether the cyclic follows LoSetCommand while the trimmer is held is unknown - Polychop's flight
        -- model is closed); with the trimmer the probe and the first-3-s response check fall back to "fmag"
        crewHoverBrakeMethod = "fmag",
        crewHoverRespS = 3, crewHoverRespOff = 0.04, crewHoverRespHoldS = 0.8,   -- trimmer response check (opt-in)
        crewHoverTrimDevice = 8, crewHoverTrimDown = 3007, crewHoverTrimUp = 3008,   -- CONTROLS, Button_7 / Button_8
        crewHoverTrimArg = 50,                                                       -- DEB-EFF stick button (ASSUMED shows the trimmer)
        crewHoverFmagDevice = 7, crewHoverFmagCmd = 3007, crewHoverFmagArg = 65,     -- AUTOPILOT Button_7, FMAG switch
        crewHoverTrimSwitchArg = 60,                                                 -- TRIM switch (logged only)
        crewHoverBrakeWaitS = 0,      -- > 0: wait this long after pressing / switching before the probe (0: the probe's
                                      -- settle / verify absorbs a trim change; the pilot's position is read before the press)
        -- v1.33 (Toni's v1.32 cruise log, ALL ASSUMED): SAFETY - a decline / Control during the probe puts each axis back
        -- on ONE estimate of the pilot's position (the verified command, else the fixed slope through the last SETTLED
        -- reading, else - if the readings disagree with the slope - the first command) and never moves more than
        -- crewHoverRestoreMaxDev from it (v1.32 chased the arg through a secant to full forward cyclic)
        crewHoverRestoreMaxDev = 0.05,
        crewHoverTraceS = 1.0,        -- log arg 74 / 71 and the commands every frame for the first 1 s of every engage
        -- Level Flt only: after FMAG is switched off, wait until arg 74 / 71 are steady (0.3 s within 0.004) before the
        -- probe; still moving after 1.5 s = decline (nothing sent). The hover is unchanged (no wait).
        crewLevelBrakeSteadyS = 0.3, crewLevelBrakeSteadyTol = 0.004, crewLevelBrakeMaxS = 1.5,
        -- Level Flt only: the first cyclic command of the probe. "centered" = the pilot's joystick centred (u = 0, so
        -- c = the arg: the magnetic brake trims the stick; Toni's 5 engages: his joystick within 0.016 of centre);
        -- "last" = the last good Level Flt offset of this flight, else the nominal. Pedals / collective: always "last".
        -- v1.34 default "last" (Toni's springless stick, Special "no trim": c = 0 in hover and cruise; "centered" sent
        -- the cyclic 0.30 to centre for ~60 ms, his log 16 Dec 01:30:02).
        crewLevelProbeGuess = "last",
        -- LEVEL FLT (v1.32, "Control - Level Flt"; a port of the OH-6A Autopilot\AltHold.lua v1.13+; ALL ASSUMED, tuned on
        -- the stand-in only). Gates and let-go as the OH-6A (Toni's spec): >= 40 kt IAS, bank within 30, pitch within 20;
        -- lets go below 30 kt. Outer loop: pitch target = pitch at engage + AltKh * altitude error (low-passed AltTauS)
        -- - AltKv * vertical speed + a slow integral, within +-PitchRangeDeg, moving PitchTargetRate deg/s; below
        -- LowSpeedKt the nose isn't raised further. Inner loops: offset = FF + Kp * error - Kd * rate + I.
        -- Gains: the OH-6A's scaled to the Gazelle stand-in fitted to Toni's log (roll 500 deg/s2 per unit = 2.9 x the
        -- OH-6A stand-in's 172: roll 0.02 / 0.015 / 0.004 -> 0.0069 / 0.0052 / 0.0014, gain margin 2.3; pitch 184 deg/s2
        -- per unit but 0.28 s late: the scaled OH-6A pitch 0.043 / 0.029 has NO margin (0.95), so pitch is set by the
        -- margin analysis instead): roll 0.006 / 0.003 / 0.004 (gain margin 3.6, phase margin 96 deg), pitch 0.018 /
        -- 0.007 / 0.006 (3.2, 74 deg), the FF the stand-in's steady 0.007 per deg (OH-6A 0.04).
        crewLevelMinEngageKt = 40, crewLevelLetGoKt = 30, crewLevelMaxBankDeg = 30, crewLevelMaxPitchDeg = 20,
        crewLevelPitchRangeDeg = 8, crewLevelLowSpeedKt = 45,
        crewLevelAltKh = 0.3, crewLevelAltKv = 1.2, crewLevelAltKi = 0.005, crewLevelAltIMaxDeg = 2, crewLevelAltTauS = 1.5,
        crewLevelPitchTargetRate = 2.0,
        crewLevelPitchKp = 0.018, crewLevelPitchKd = 0.007, crewLevelPitchKi = 0.006, crewLevelPitchFF = 0.007,
        -- v1.34: 0.25 (was 0.15). Toni's 16 Dec log: engage 2 (426 fpm, 98 -> 113 kt) sat at the 0.15 limit for ~20 s,
        -- engage 4 (619 fpm) too; with the collective frozen at climb power the extra power goes into speed and each
        -- knot needs more forward cyclic (his level cruise arg 74 0.30 - 0.40 at 98 - 113 kt, climbs engaged at 0.15 -
        -- 0.30). 0.25 from a climb base covers that cruise range with margin; the pitch target stays within
        -- crewLevelPitchRangeDeg (8) of the engage attitude, so more authority doesn't mean a steeper nose.
        crewLevelPitchAuthority = 0.25, crewLevelPitchCyclicRate = 0.3,
        -- v1.34 altitude capture (Toni approved 15 Dec): engaged at |VS| > crewLevelCaptureFpm he levels off (vertical
        -- speed to zero, no altitude term) and holds the altitude where the VS passes zero (or falls below
        -- crewLevelCaptureDoneFpm; at the latest after crewLevelCaptureMaxS). 0 = off (hold the engage altitude).
        crewLevelCaptureFpm = 200, crewLevelCaptureDoneFpm = 50, crewLevelCaptureMaxS = 30,
        -- v1.35 level-off collective (Toni approved 16 Dec; his v1.34 log 16:56:46: engaged at 983 fpm / 84 kt, the
        -- collective frozen at climb power - nose down only turned the climb into speed, still +400 fpm and +82 m at the
        -- 30 s limit, then the pitch saturated and he handed back). ONLY during the altitude capture (engaged at |VS| >
        -- crewLevelCaptureFpm) the copilot moves the lever: down to stop a climb, up to stop a sink, at a rate of
        -- CaptureCollKv * VS (arg 104 per s per m/s), at most CaptureCollRate arg/s, never more than CaptureCollAuthority
        -- (arg 104, lever travel 0..1) from the pilot's setting at engage; not raised above crewHoverTorqueMax. Level =
        -- |VS| < crewLevelCaptureDoneFpm for CaptureLevelS (or the capture time limit): the lever is frozen again at its
        -- new setting (logged) and the normal hold runs on (collective frozen, cyclic only). Engaged level: never moved.
        -- At the authority limit the hold altitude stops following us; the pitch's altitude term takes the rest.
        -- ALL ASSUMED (the stand-in only; Toni's lever: climb 0.67 -> level cruise 0.54 arg, so 0.15 covers it).
        crewLevelCaptureColl = true, crewLevelCaptureCollKv = 0.02, crewLevelCaptureCollRate = 0.05,
        crewLevelCaptureCollAuthority = 0.15, crewLevelCaptureLevelS = 2,
        -- torque reaction while the lever moves: pedal feed-forward = CollYawFF * lever move (arg 104), on top of the yaw
        -- damper (+ = right pedal, sent through the yaw sign, "signs ... yaw 1"). Toni (16 Dec): the Gazelle and OH-6A
        -- rotors turn opposite ways; on the Gazelle more collective needs RIGHT pedal, lowering it needs left - so +.
        -- 0.7 pedal per unit of lever from Toni's hover logs (arg 104 0.49 -> 0.67 with arg 266 0.38 -> 0.50; ASSUMED).
        -- Not with the yaw damper off (crewLevelYawDamper false: the pedals are untouched).
        crewLevelCollYawFF = 0.7,
        crewLevelRollKp = 0.006, crewLevelRollKd = 0.003, crewLevelRollKi = 0.004,
        crewLevelRollAuthority = 0.10, crewLevelRollCyclicRate = 0.3,
        crewLevelSatS = 1,
        -- yaw damper (pedals only): pedal = BetaP * beta + BetaI * integral(beta) - Damp * yaw rate (rad, rad/s), within
        -- +-YawAuthority of the pedals at engage, at most YawRateLimit per second. The OH-6A's 0.5 / 0.3 / 1.0 scaled by
        -- the stand-ins' pedal power (OH-6A 115, Gazelle 40 deg/s2 per unit: x2.9; = the hover's 0.05 per deg/s)
        crewLevelYawDamper = true, crewLevelYawBetaP = 1.45, crewLevelYawBetaI = 0.87, crewLevelYawDamp = 2.9,
        crewLevelYawAuthority = 0.15, crewLevelYawRateLimit = 0.3,
    }
    M.DEFAULTS = DEFAULTS
    local function cfg(k)
        local c = ctx.config
        local v = c and c[k]
        if v == nil then v = DEFAULTS[k] end
        return v
    end
    local function num(k) return tonumber(cfg(k)) or DEFAULTS[k] end

    -- the four axes: arg, the FIXED slope k and the nominal offset c of arg = k * command + c (AXES 2), sign key
    local AXES = {
        { name = "pitch", label = "cyclic (pitch)", cmdKey = "crewHoverPitchCmd", signKey = "crewHoverPitchSign", arg = 74, k = -1, c = 0, lo = -1, hi = 1 },
        { name = "roll", label = "cyclic (roll)", cmdKey = "crewHoverRollCmd", signKey = "crewHoverRollSign", arg = 71, k = 1, c = 0, lo = -1, hi = 1 },
        { name = "yaw", label = "pedals", plural = true, cmdKey = "crewHoverYawCmd", signKey = "crewHoverYawSign", arg = 266, k = 1, c = 0, lo = -1, hi = 1 },
        { name = "coll", label = "collective", cmdKey = "crewHoverCollCmd", signKey = "crewHoverCollSign", arg = 104, k = -0.5, c = 0.5, lo = 0, hi = 1, argUp = 1 },
    }
    M.AXES = AXES
    local AX = {}
    for _, a in ipairs(AXES) do AX[a.name] = a end

    local function log(s) if ctx.log then ctx.log("HoverHold: " .. s) end end
    local function say(s, sec) if ctx.outText then ctx.outText(s, sec or 6) end; log("said: " .. s) end
    M.say = say
    local function voice(f) if ctx.voice then ctx.voice(f) end end
    local function clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end
    local function toward(x, want, step) return math.max(x - step, math.min(x + step, want)) end
    local function wrap180(d) d = (d + 180) % 360; if d < 0 then d = d + 360 end; return d - 180 end
    local function metric() local c = ctx.config; return c and c.units == "metric" end
    local function group(n)
        local g = tostring(n):reverse():gsub("(%d%d%d)", "%1,"):reverse()
        return (g:gsub("^,", ""):gsub("^%-,", "-"))
    end
    local function fmtAlt(m)   -- Level Flt: to 10 ft / 10 m
        if metric() then return group(math.floor(m / 10 + 0.5) * 10) .. " m" end
        return group(math.floor(m / FT / 10 + 0.5) * 10) .. " ft"
    end
    local function fmtSpd(kt)
        if metric() then return string.format("%d km/h", math.floor(kt * 1.852 + 0.5)) end
        return string.format("%d kt", math.floor(kt + 0.5))
    end
    local function fmtH(m)
        if metric() then return string.format("%d m", math.floor(m + 0.5)) end
        return string.format("%d ft", math.floor(m / FT + 0.5))
    end
    local function fmtHdg(deg) return string.format("%03d", math.floor((deg % 360) + 0.5) % 360) end

    local function E() return ctx.Export and ctx.Export() or nil end
    local function call(f, ...)
        if type(f) ~= "function" then return nil end
        local ok, v = pcall(f, ...)
        if ok then return v end
        return nil
    end
    local function argRead(n)
        if not ctx.argument then return nil end
        local ok, v = pcall(ctx.argument, n)
        return ok and tonumber(v) or nil
    end
    local function gauge(name) return ctx.gauge and call(ctx.gauge, name) or nil end

    -- own-aircraft state; nil if the export can't give it
    local function sample()
        local Ex = E()
        if not Ex then return nil, "no export" end
        if Ex.LoIsOwnshipExportAllowed and call(Ex.LoIsOwnshipExportAllowed) == false then return nil, "blocked" end
        local d = call(Ex.LoGetSelfData)
        if type(d) ~= "table" or type(d.Position) ~= "table" then return nil, "no self data" end
        local v = call(Ex.LoGetVectorVelocity) or { x = 0, y = 0, z = 0 }
        local agl = call(Ex.LoGetAltitudeAboveGroundLevel)
        local s = {
            x = d.Position.x or 0, y = d.Position.y or 0, z = d.Position.z or 0,
            hdg = (d.Heading or 0) * R2D, pitch = (d.Pitch or 0) * R2D, bank = (d.Bank or 0) * R2D,
            vx = v.x or 0, vy = v.y or 0, vz = v.z or 0, agl = tonumber(agl),
        }
        s.gs = math.sqrt(s.vx * s.vx + s.vz * s.vz)
        s.ias = tonumber(call(Ex.LoGetIndicatedAirSpeed))   -- Level Flt (m/s)
        return s
    end
    -- Level Flt: sideslip (rad, + = air from the right), the OH-6A AltHold's formula (its AXES 7)
    local function betaOf(s)
        local Ex = E()
        local w = Ex and call(Ex.LoGetVectorWindVelocity)
        if type(w) ~= "table" then w = { x = 0, y = 0, z = 0 } end
        local va = { x = s.vx - (w.x or 0), y = s.vy - (w.y or 0), z = s.vz - (w.z or 0) }
        local hdg, pitch, bank = s.hdg * D2R, s.pitch * D2R, s.bank * D2R
        local ch, sh, cp, sp, cb, sb = math.cos(hdg), math.sin(hdg), math.cos(pitch), math.sin(pitch), math.cos(bank), math.sin(bank)
        local f = { x = cp * ch, y = sp, z = cp * sh }
        local u0 = { x = -sp * ch, y = cp, z = -sp * sh }
        local r0 = { x = -sh, y = 0, z = ch }
        local r = { x = cb * r0.x - sb * u0.x, y = cb * r0.y - sb * u0.y, z = cb * r0.z - sb * u0.z }
        local u = { x = cb * u0.x + sb * r0.x, y = cb * u0.y + sb * r0.y, z = cb * u0.z + sb * r0.z }
        local vf = va.x * f.x + va.y * f.y + va.z * f.z
        local vu = va.x * u.x + va.y * u.y + va.z * u.z
        local vr = va.x * r.x + va.y * r.y + va.z * r.z
        local den = math.sqrt(vf * vf + vu * vu)
        if den < 0.1 then return 0 end
        return math.atan2(vr, den)
    end
    M.betaOf = betaOf

    ------------------------------------------------------------
    -- state
    ------------------------------------------------------------
    local H = {}              -- hold state, see engage
    M.hold = function() return H end
    local cLast = { hover = {}, level = {} }   -- per mode, per axis: the trim offset c of the last GOOD probe this flight
                                               -- (v1.33: per mode - the cruise trim is far from the hover's)
    local flips = {}          -- per axis: sign flips this engagement
    M.cLast = function() return cLast end

    local function send(a, u)
        local Ex = E()
        u = clamp(u, -1, 1)
        H.sent = H.sent or {}
        H.sent[a.name] = u
        if Ex and Ex.LoSetCommand then pcall(Ex.LoSetCommand, H.cmd[a.name], u) end
    end
    M.sent = function() return H.sent end
    -- v1.33: arg 74 / 71 every frame for the first crewHoverTraceS of every engage (and 0.5 s after a decline starts),
    -- with the commands sent so far - the next log shows how the stick arg follows a send
    local function trace(t)
        local T = num("crewHoverTraceS")
        if T <= 0 or not H.te or (t - H.te > T and t > (H.traceTo or 0)) then return end
        local function f(v) return v and string.format("%.3f", v) or "-" end
        local sp, sr = H.sent and H.sent.pitch, H.sent and H.sent.roll
        local sy, sc = H.sent and H.sent.yaw, H.sent and H.sent.coll
        -- v1.34: the pedals (arg 266) and the collective (arg 104) too
        log(string.format("trace +%.3f s (%s): pitch sent %s arg 74 %s, roll sent %s arg 71 %s, FMAG arg %d %s, yaw sent %s arg 266 %s, coll sent %s arg 104 %s",
            t - H.te, tostring(H.phase), f(sp), f(argRead(74)), f(sr), f(argRead(71)), num("crewHoverFmagArg"), f(argRead(num("crewHoverFmagArg"))),
            f(sy), f(argRead(266)), f(sc), f(argRead(104))))
    end

    ------------------------------------------------------------
    -- BRAKE (trimmer branch; ALL ASSUMED). The Gazelle's cyclic has a magnetic brake (FMAG switch,
    -- AUTOPILOT device 7, Button_7 = 3007, arg 65 = 1 on) and a stick trimmer button ("SA342 Trimmer":
    -- CONTROLS device 8, down Button_7 = 3007 value 1, up Button_8 = 3008 value 0). Real-aircraft method
    -- (Toni): the brake stays ON and the copilot HOLDS the trimmer while he flies; releasing it at
    -- handback lets the brake capture his last cyclic as the new trim - no step on a spring stick.
    -- Engage: press and hold the trimmer (GetDevice(8):performClickableAction, else SetCommand), wait
    -- crewHoverBrakeWaitS, then the offset probe. If the trimmer can't be pressed - or the probe fails
    -- on the cyclic with it held - the trimmer is let go and the fallback runs: FMAG switched off (only
    -- if it was on) and back on at handback. Every handback releases / restores (not when the pilot
    -- has left the Gazelle - the cockpit isn't the Gazelle's any more). While holding: the trimmer
    -- button arg (50, if it showed the press) and the FMAG arg are watched, and a jump of the cyclic
    -- trim offset (the pilot's trimmer?) is logged. For 1 s after the handback the stick args are logged.
    ------------------------------------------------------------
    local SETTLE_TOL, SETTLE_N, STEP_N, VERIFY_TOL, C_MAX, PROBE_MAX, RESTORE_MAX   -- PROBE constants (set below)
    local B = nil                 -- { method, held, fmagWasOn, argOk, presses }
    local trimmerBad = nil        -- the trimmer response check failed this flight: the reason (then "fmag" until the next mission)
    local Post = nil              -- after the handback: { t0, a = { pitch, roll }, mx }
    M.brake = function() return B end
    local function click(devKey, cmd, value)
        if not ctx.getDevice then return false, "no GetDevice in this environment" end
        local okD, d = pcall(ctx.getDevice, num(devKey))
        if not okD or not d then return false, "device " .. num(devKey) .. " not found" end
        local ok, err = pcall(function() return d:performClickableAction(cmd, value) end)
        if ok then return true, "performClickableAction" end
        local ok2, err2 = pcall(function() return d:SetCommand(cmd, value) end)
        if ok2 then return true, "SetCommand" end
        return false, tostring(err) .. " / " .. tostring(err2)
    end
    local function fmt3(v) return v and string.format("%.2f", v) or "unreadable" end
    local function brakeState()
        local fm, tb, ts = argRead(num("crewHoverFmagArg")), argRead(num("crewHoverTrimArg")), argRead(num("crewHoverTrimSwitchArg"))
        return string.format("magnetic brake FMAG arg %d = %s (%s), trimmer button arg %d = %s, TRIM switch arg %d = %s",
            num("crewHoverFmagArg"), fmt3(fm), fm == nil and "unknown" or (fm >= 0.5 and "ON" or "OFF"),
            num("crewHoverTrimArg"), fmt3(tb), num("crewHoverTrimSwitchArg"), fmt3(ts)), fm, tb
    end
    -- the fallback: magnetic brake off (only if it is on)
    local function fmagOff(why)
        local _, fm = brakeState()
        if fm == nil then
            B = { method = "none" }
            log("brake: " .. why .. "; the FMAG switch can't be read - left alone (method: none)")
        elseif fm < 0.5 then
            B = { method = "fmag", fmagWasOn = false }
            log("brake: " .. why .. "; the magnetic brake is already OFF - nothing switched (method: fmag)")
        else
            local ok, how = click("crewHoverFmagDevice", num("crewHoverFmagCmd"), 0)
            if ok then
                B = { method = "fmag", fmagWasOn = true }
                log("brake: " .. why .. "; magnetic brake switched OFF (" .. how .. " " .. num("crewHoverFmagCmd") .. " = 0), back ON at handback (method: fmag)")
            else
                B = { method = "none" }
                log("brake: " .. why .. "; the FMAG switch can't be switched (" .. how .. ") - left ON (method: none)")
            end
        end
    end
    -- engage: returns the method used
    local function brakeEngage()
        local st = brakeState()
        log("brake at engage: " .. st)
        local m = cfg("crewHoverBrakeMethod")
        if m == "trimmer" and trimmerBad then
            fmagOff("the cyclic didn't answer with the trimmer held earlier this flight (" .. trimmerBad .. ")")
        elseif m == "trimmer" then
            local ok, how = click("crewHoverTrimDevice", num("crewHoverTrimDown"), 1)
            if ok then
                B = { method = "trimmer", held = true, presses = 1 }
                log("brake: trimmer pressed and held (" .. how .. " " .. num("crewHoverTrimDown") .. " = 1 on device " .. num("crewHoverTrimDevice") .. "), magnetic brake left as it is (method: trimmer)")
            else
                fmagOff("the trimmer can't be pressed (" .. how .. ")")
            end
        elseif m == "fmag" then
            fmagOff("crewHoverBrakeMethod = fmag")
        else
            B = { method = "none" }
            log("brake: crewHoverBrakeMethod = " .. tostring(m) .. " - trimmer and brake switch left alone (method: none)")
        end
        return B.method
    end
    -- release the trimmer / restore the brake switch. gone = not in the Gazelle any more: no clicks.
    -- Returns what the handback call says: "on" (FMAG back on), "failed" (couldn't switch it back on), "off" (it was
    -- off at engage and stays off), "trimfail" (the trimmer couldn't be released), else nil.
    local function brakeRelease(why, gone)
        if not B then return end
        local b = B
        B = nil
        if b.method == "none" then return end
        if gone then
            log("brake: not released / restored - " .. tostring(why) .. " (the cockpit isn't the Gazelle's any more)")
            return
        end
        if b.method == "trimmer" and b.held then
            local ok, how = click("crewHoverTrimDevice", num("crewHoverTrimUp"), 0)
            log(ok and ("brake: trimmer released (" .. how .. " " .. num("crewHoverTrimUp") .. " = 0) - the brake should take the last cyclic as the new trim")
                or ("brake: the trimmer could NOT be released (" .. how .. ") - press and release your trimmer"))
            return (not ok) and "trimfail" or nil
        elseif b.method == "fmag" and b.fmagWasOn then
            local _, fm = brakeState()
            if fm and fm >= 0.5 then
                log("brake: the magnetic brake is already back ON (the pilot?) - not switched")
                return "on"
            end
            local ok, how = click("crewHoverFmagDevice", num("crewHoverFmagCmd"), 1)
            log(ok and ("brake: magnetic brake switched back ON (" .. how .. " " .. num("crewHoverFmagCmd") .. " = 1)")
                or ("brake: the magnetic brake could NOT be switched back on (" .. how .. ") - switch FMAG on"))
            return ok and "on" or "failed"
        elseif b.method == "fmag" then
            log("brake: the magnetic brake was OFF at engage - left off")
            return "off"
        end
    end
    M.brakeRelease = brakeRelease

    local function setStatus()
        if not M.engaged then M.status = ""; return end
        if H.phase == "brake" or H.phase == "probe" or H.phase == "restore" then M.status = "taking control"; return end
        if H.mode == "level" then
            M.status = ((H.LV and H.LV.cap) and ("Level Flt, levelling off" .. (H.LV.cap.coll and " on the collective" or "")) or ("Level Flt, holding " .. fmtAlt(H.alt0))) .. ", wings level"
                .. ((H.LV and H.LV.guard) and ", slow: nose held" or "")
            return
        end
        M.status = "hovering " .. fmtH(H.hTarget) .. ", heading " .. fmtHdg(H.hdgTarget)
            .. (H.follow and (", following the " .. H.follow.name) or "")   -- v1.43
    end

    -- v1.43: Follow Viviane / Athos (see the header)
    local FOLLOW = { dev = 9, cmd = 3007, sel = 218, cam = 0.33, bar = 118, full = 0.68, edge = 0.65, deg = 3, lead = 20 }
    M.FOLLOW = FOLLOW
    local function sightName()
        local Ex = E()
        local ok, d = pcall(function() return Ex and Ex.LoGetSelfData and Ex.LoGetSelfData() end)
        local n = ok and type(d) == "table" and tostring(d.Name or "") or ""
        if n == "SA342L" then return "Athos" end            -- exact: "SA342Mistral" / "SA342Minigun" also start with SA342M
        if n == "SA342M" then return "Viviane" end
        return nil, n
    end
    M.sightName = sightName
    local function selector(v)
        if not ctx.getDevice then return false, "no GetDevice here" end
        local okD, d = pcall(ctx.getDevice, FOLLOW.dev)
        if not okD or not d then return false, "device " .. FOLLOW.dev .. " not found" end
        local ok, err = pcall(function() return d:performClickableAction(FOLLOW.cmd, v) end)
        return ok, ok and nil or tostring(err)
    end
    local function followStop(why, quiet)
        local F = H.follow
        if not F then return end
        H.follow = nil
        if F.prev and math.abs(F.prev - FOLLOW.cam) > 0.05 then
            local ok, err = selector(F.prev)
            log(string.format("follow: ADI selector back to %.2f%s", F.prev, ok and "" or (" failed: " .. tostring(err))))
        end
        log("follow: off (" .. tostring(why) .. ")")
        if not quiet then say("Copilot: stopped following the " .. F.name, 5) end
        setStatus()
    end
    M.followStop = followStop
    local function followStart(t)
        local name, typ = sightName()
        if not name then say("Copilot: no sight to follow in this Gazelle", 5); log("follow: refused - type " .. tostring(typ)); return end
        local prev = argRead(FOLLOW.sel)
        local ok, err = selector(FOLLOW.cam)
        if not ok then say("Copilot: I can't turn the ADI selector to CAM", 5); log("follow: selector click failed: " .. tostring(err)); return end
        H.follow = { name = name, prev = prev, at = t, checked = false }
        log(string.format("follow: on (%s) - ADI selector %s -> CAM", name, prev and string.format("%.2f", prev) or "unreadable"))
        say("Copilot: following the " .. name .. ", ADI on CAM", 5)
        setStatus()
    end
    -- each hold frame: the heading target from the bar
    local function followFrame(t, s)
        local F = H.follow
        if not F then return end
        if not F.checked and t - F.at >= 1 then
            F.checked = true
            local v = argRead(FOLLOW.sel)
            if not v or math.abs(v - FOLLOW.cam) > 0.05 then
                log("follow: ADI selector shows " .. tostring(v) .. ", not CAM")
                say("Copilot: the ADI selector didn't go to CAM - I can't follow the " .. F.name, 6)
                H.follow = nil
                setStatus()
                return
            end
        end
        local bar = argRead(FOLLOW.bar)
        if not bar then return end
        local off
        if math.abs(bar) >= FOLLOW.edge then off = (bar > 0 and 1 or -1) * FOLLOW.lead
        else off = bar / FOLLOW.full * FOLLOW.deg end
        H.hdgTarget = (s.hdg + off) % 360
        if t - (F.logAt or -1e9) >= 2 then
            F.logAt = t
            log(string.format("follow: bar %+.2f -> heading target %.1f (heading %.1f)", bar, H.hdgTarget, s.hdg))
        end
    end

    local function stop(why, quiet, gone)
        local was = M.engaged
        followStop(why or "handed back", true)      -- v1.43
        M.engaged, M.state = false, "off"
        H.phase = nil
        if H.calls and (H.calls.h or H.calls.y) then log("step calls dropped: the hold was handed back before the quiet period ended") end
        H.calls = nil   -- v1.34: no step call after the handback
        setStatus()
        if not was then return end
        log("hands back: " .. tostring(why or "Control"))
        local method = B and B.method
        local br = brakeRelease(why or "Control", gone)
        if method and method ~= "none" and not gone then
            Post = { t0 = ctx.now(), method = method, a = { pitch = argRead(AX.pitch.arg), roll = argRead(AX.roll.arg) }, mx = { pitch = 0, roll = 0 } }
            M.watching = true
        end
        if not quiet then
            -- Toni's calls (v1.32): "You have control, magnetic brake is back on" (clips cp_you_have_control.ogg +
            -- cp_magbrake_on.ogg)
            local head, clips = "Copilot: you have control", { "cp_you_have_control.ogg" }
            if br == "on" then head = head .. ", magnetic brake is back on"; clips[2] = "cp_magbrake_on.ogg"
            elseif br == "failed" then head = head .. " - I couldn't switch the magnetic brake back on, switch FMAG on"
            elseif br == "off" then head = head .. " - the magnetic brake stays off, as you had it"
            elseif br == "trimfail" then head = head .. " - I couldn't let go of the trimmer, press and release yours" end
            voice(#clips > 1 and clips or clips[1])
            if why then
                say(head .. " - " .. why .. ". Your controls stay where my last inputs left them until you move them.", 8)
            else
                say(head .. ".", 5)
            end
        end
        return br
    end
    -- the brake part of a decline's text
    local function brakeTail(br)
        if br == "on" then return " Magnetic brake is back on." end
        if br == "failed" then return " I couldn't switch the magnetic brake back on - switch FMAG on." end
        if br == "trimfail" then return " I couldn't let go of the trimmer - press and release yours." end
        return ""
    end
    M.disengage = function(why, gone)
        if not M.engaged and Post then Post, M.watching = nil, false; return end
        stop(why, nil, gone)
    end

    -- the probe starts from the pilot's position (read after the trimmer / brake took effect)
    local function startProbe(a0s)
        H.phase, H.t0 = "probe", ctx.now()
        H.fail, H.retry = nil, nil
        for _, a in ipairs(AXES) do
            H.cmd[a.name] = num(a.cmdKey)
            H.sign[a.name] = (tonumber(cfg(a.signKey)) or 1) < 0 and -1 or 1
            local a0 = a0s[a.name]
            H.a0[a.name] = a0
            local c0, how = cLast[H.mode][a.name] or a.c, cLast[H.mode][a.name] and "c_last" or "nominal"
            if H.mode == "level" and (a.name == "pitch" or a.name == "roll") and cfg("crewLevelProbeGuess") ~= "last" then
                c0, how = a0, "joystick centred"   -- u = 0
            end
            local u = clamp((a0 - c0) / a.k, -1, 1)
            H.P[a.name] = { st = "find", u = u, u1 = u, c0 = c0, how = how, n = 0, sn = 0, from = a0, pts = {}, it = 0, ts = ctx.now() }
            H.off[a.name], H.I[a.name] = 0, 0
        end
        setStatus()
        -- first probe frame right away
        for _, a in ipairs(AXES) do send(a, H.P[a.name].u) end
    end
    -- BRAKE wait (crewHoverBrakeWaitS > 0): >= that long and 3 frames, nothing sent; the probe then puts the
    -- cyclic back on the pilot's position read BEFORE the press / switch (no step if the trim moved)
    local function brakeWaitFrame(t)
        H.bwn = H.bwn + 1
        if H.lvWait then
            -- v1.33 Level Flt: arg 74 / 71 steady for crewLevelBrakeSteadyS (within crewLevelBrakeSteadyTol) after FMAG off
            local steady, rd = true, {}
            for _, n in ipairs({ "pitch", "roll" }) do
                local a = AX[n]
                local ar = argRead(a.arg)
                rd[#rd + 1] = string.format("%s %s", n, ar and string.format("%.3f", ar) or "?")
                H.bref = H.bref or {}
                local ref = H.bref[n]
                if not ar or not ref or math.abs(ar - ref) > num("crewLevelBrakeSteadyTol") then steady, H.bref[n] = false, ar end
            end
            if not steady then H.bst = t end
            if t - H.bst >= num("crewLevelBrakeSteadyS") and H.bwn >= 3 then
                log(string.format("brake: Level Flt - arg 74 / 71 steady for %.2f s after the brake (%s), %.2f s after the switch", t - H.bst, table.concat(rd, ", "), t - H.bw0))
                H.lvWait = nil
            elseif t - H.bw0 > num("crewLevelBrakeMaxS") then
                local br = stop(nil, true)
                say("Copilot: I can't take control - the cyclic keeps moving after the magnetic brake went off. You have control." .. brakeTail(br), 8)
                log(string.format("declined (Level Flt): arg 74 / 71 not steady %.1f s after the magnetic brake went off (%s) - nothing sent", t - H.bw0, table.concat(rd, ", ")))
                return
            else
                return
            end
        elseif t - H.bw0 < num("crewHoverBrakeWaitS") or H.bwn < 3 then return end
        log("brake: after " .. (B and B.method or "?") .. " - " .. (brakeState()))
        local a0s, moved = {}, {}
        for _, a in ipairs(AXES) do
            a0s[a.name] = argRead(a.arg)
            if not a0s[a.name] then
                local br = stop(nil, true)
                say("Copilot: I can't take control - I can't see where the " .. a.label .. " is. You have control." .. brakeTail(br), 6)
                log(string.format("declined: cockpit arg %d (%s) can't be read after the trimmer / brake", a.arg, a.name)); return
            end
            if H.a00 and H.a00[a.name] and math.abs(a0s[a.name] - H.a00[a.name]) > SETTLE_TOL then
                moved[#moved + 1] = string.format("%s arg %d %.3f -> %.3f", a.name, a.arg, H.a00[a.name], a0s[a.name])
            end
        end
        if #moved > 0 then log("brake: the controls moved while the trimmer / brake took effect: " .. table.concat(moved, ", ") .. " - putting them back") end
        startProbe(H.a00)
    end

    ------------------------------------------------------------
    -- engage: gates, then the trimmer / brake, then the probe
    ------------------------------------------------------------
    local MODE_TXT = { hover = "hover hold", level = "Level Flt" }
    -- v1.37: the hover gates that count as "out of parameters" (the pilot can fix them by flying)
    local STAB_CLIP = "cp_stabilize_please.ogg"
    local stabT                       -- ctx.now() when STAB_CLIP last played
    local function stabilizeClip(clip, why)
        local every = num("crewHoverStabilizeEveryS")
        if every < 0 then return clip end
        local t = ctx.now()
        if stabT and t >= stabT and t - stabT < every then
            log(string.format("decline (%s): %s not played again (%.1f s after the last, crewHoverStabilizeEveryS %g)", why, STAB_CLIP, t - stabT, every))
            return clip
        end
        stabT = t
        log("decline (" .. why .. "): out of parameters - " .. STAB_CLIP)
        if clip then return { clip, STAB_CLIP } end
        return STAB_CLIP
    end
    function M.engage(mode)
        if M.engaged then return end
        mode = mode == "level" and "level" or "hover"
        local Ex = E()
        if not (Ex and Ex.LoSetCommand) then
            say("Copilot: I can't take control here (no axis commands from the export - see DCSCrew.log)", 6)
            log("declined: Export.LoSetCommand missing"); return
        end
        local s, err = sample()
        if not s then
            if err == "blocked" then
                say("Copilot: I can't take control - this server blocks own-aircraft data", 6)
            else
                say("Copilot: I can't take control - no own-aircraft data", 6)
            end
            log("declined: " .. tostring(err)); return
        end
        local agl = s.agl
        if not agl and mode == "hover" then say("Copilot: I can't take control - no height above the ground", 6); log("declined: no AGL"); return end
        local onGround = ctx.onGround and call(ctx.onGround)
        local reason, clip, stab
        if mode == "level" then
            -- Level Flt gates (the OH-6A's): on the ground, >= 40 kt IAS, bank within 30, pitch within 20, rotor not low
            local nr = gauge("nr")
            if onGround == true or (agl and agl < num("crewHoverMinAglFt") * FT) then reason = "we're on the ground"
            elseif math.abs(s.bank) > num("crewLevelMaxBankDeg") or math.abs(s.pitch) > num("crewLevelMaxPitchDeg") then
                reason, clip = "level it out a bit first - then I'll take it", "cp_level_first.ogg"
            elseif not s.ias or s.ias < num("crewLevelMinEngageKt") * KT then
                reason = "too slow for me to hold it - " .. fmtSpd(num("crewLevelMinEngageKt")) .. " or more, then I'll take it"
                if not metric() and num("crewLevelMinEngageKt") == 40 then clip = "cp_too_slow.ogg" end
            elseif nr and nr < num("crewHoverMinNr") then reason = string.format("the rotor is low (%d rpm)", math.floor(nr + 0.5)) end
        elseif onGround == true or agl < num("crewHoverMinAglFt") * FT then reason = "we're on the ground"
        elseif agl > num("crewHoverMaxAglFt") * FT then
            reason, stab = "too high for a hover hold (" .. fmtH(agl) .. ", below " .. fmtH(num("crewHoverMaxAglFt") * FT) .. " please)", "height"
        elseif s.gs > num("crewHoverMaxGsKt") * KT then
            reason, stab = string.format("we're still moving (%.0f kt over the ground) - stop the drift first", s.gs / KT), "GS"
        elseif math.abs(s.vy) > num("crewHoverMaxVsFpm") * FPM then
            reason, stab = string.format("we're %s at %d fpm - steady it first", s.vy > 0 and "climbing" or "sinking", math.floor(math.abs(s.vy) / FPM + 0.5)), "VS"
        elseif math.abs(s.bank) > num("crewHoverMaxBankDeg") or math.abs(s.pitch) > num("crewHoverMaxPitchDeg") then
            reason, stab = "level it out first", "attitude"
        else
            local nr = gauge("nr")
            if nr and nr < num("crewHoverMinNr") then reason = string.format("the rotor is low (%d rpm)", math.floor(nr + 0.5)) end
        end
        if reason then
            if reason == "level it out first" then clip = "cp_level_first.ogg" end
            if stab then clip = stabilizeClip(clip, stab) end
            if clip then voice(clip) end
            say("Copilot: I can't take control - " .. reason, 6)
            log((mode == "level" and "declined (Level Flt): " or "declined: ") .. reason); return
        end
        -- v1.32: every arg must be readable - he has to see where the pilot's controls are
        local a0s = {}
        for _, a in ipairs(AXES) do
            a0s[a.name] = argRead(a.arg)
            if not a0s[a.name] then
                say("Copilot: I can't take control - I can't see where the " .. a.label .. " is", 6)
                log(string.format("declined: cockpit arg %d (%s) can't be read", a.arg, a.name)); return
            end
        end
        H = { mode = mode, phase = "brake", t0 = ctx.now(), te = ctx.now(), last = ctx.now(), cmd = {}, sign = {}, a0 = {}, base = {}, off = {}, I = {}, sent = {},
              P = {}, gscale = { pitch = 1, roll = 1 }, osc = {}, terms = {}, sat = {}, sh = {}, ct = {}, tj = {},
              ov = {}, ah = {}, ovSaid = {} }
        flips = {}
        Post, M.watching = nil, false
        -- hover point, targets
        H.px, H.pz = s.x, s.z
        H.ground = s.y - (agl or 0)
        H.h = agl
        H.hTarget, H.hCmd = agl, agl
        H.ias0 = s.ias
        H.alt0 = s.y           -- Level Flt: the sim altitude at engage (as the OH-6A: not the height above the ground)
        H.vy0 = s.vy           -- v1.34: altitude capture when engaged climbing / sinking
        H.hdgTarget, H.hdgCmd = s.hdg % 360, s.hdg % 360
        H.pitch0, H.bank0 = s.pitch, s.bank
        H.pitchT, H.bankT = s.pitch, s.bank
        H.ivf, H.ivr = 0, 0
        H.a00 = a0s
        local ra = gauge("ralt")
        log(string.format("engage (%s): AGL %s (radar altimeter %s), altitude %.0f m, IAS %s, GS %.1f kt, VS %d fpm, heading %s, pitch %.1f, bank %.1f; probing the axes",
            MODE_TXT[mode], agl and string.format("%.1f m", agl) or "unknown", ra and string.format("%.0f ft", ra) or "unreadable", s.y,
            s.ias and string.format("%.0f kt", s.ias / KT) or "unknown", s.gs / KT, math.floor(s.vy / FPM + 0.5), fmtHdg(s.hdg), s.pitch, s.bank))
        M.engaged, M.state = true, "probe"
        -- BRAKE: press and hold the trimmer (or the fallback), then the probe
        local bm = brakeEngage()
        -- v1.33: Level Flt waits for a steady cyclic after FMAG went off (the hover doesn't - Toni: "perfect")
        H.lvWait = mode == "level" and bm == "fmag" and B and B.fmagWasOn and num("crewLevelBrakeSteadyS") > 0 or nil
        if bm ~= "none" and (num("crewHoverBrakeWaitS") > 0 or H.lvWait) then
            H.phase, H.bw0, H.bwn, H.bst = "brake", ctx.now(), 0, ctx.now()
            setStatus()
            -- the pilot's position stays commanded while the trimmer / brake takes effect
            for _, a in ipairs(AXES) do H.cmd[a.name] = num(a.cmdKey) end
        else
            startProbe(a0s)
        end
        trace(ctx.now())
    end

    -- PROBE (v1.32, AXES 3): fixed slopes, only the trim offset c is found. Per axis:
    --   find   - u from c_last went out at engage; once the arg settles, c = arg - k * u
    --   verify - u = (pilot's arg - c) / k; settles on the pilot's arg within VERIFY_TOL (else
    --            corrected again, at most 3 times; an error that doesn't shrink = wrong way)
    --   step   - u + a tiny step must move the arg the way k says; then back to u: done
    -- Any failure: "restore" puts every control back on the pilot's arg, then he declines.
    SETTLE_TOL, SETTLE_N, STEP_N, VERIFY_TOL, C_MAX, PROBE_MAX, RESTORE_MAX = 0.004, 3, 5, 0.005, 0.6, 0.8, 0.6
    -- v1.33: Toni's v1.32 cruise log - the stick arg moves at most ~0.15 per frame, so v1.32's "first read that moved"
    -- (find) caught it mid-way: c +0.067 instead of ~+0.36, every time. The first moved read now counts only if it
    -- moved less than FAST_MAX (a move that fits in one frame - the hover's ~0.1, unchanged); a bigger one waits for
    -- STEADY_READS steady reads.
    local STEADY_READS, FAST_MAX = 2, 0.12
    -- v1.34: Toni's 16 Dec log (01:30:02) - roll -0.054 sent, arg 71 still 0.000 three frames later -> "doesn't answer";
    -- the pitch's 0.301 move arrived on the 4th frame (65 ms). A command that should move the arg but hasn't yet is
    -- never judged before LAG_N frames AND LAG_S seconds.
    local LAG_N, LAG_S = 6, 0.15
    M.PROBE = { SETTLE_TOL = SETTLE_TOL, VERIFY_TOL = VERIFY_TOL, C_MAX = C_MAX, PROBE_MAX = PROBE_MAX, SETTLE_N = SETTLE_N }
    -- a new probe value: the settle count restarts
    local function sendP(a, P, u)
        P.from = P.last or P.from
        local nu = clamp(u, -1, 1)
        P.exp, P.ts = math.abs(a.k * (nu - P.u)), ctx.now()
        P.u, P.n, P.sn, P.last = nu, 0, 0, nil
        send(a, P.u)
    end
    -- settled: STEADY_READS steady reads in a row, and either the arg has moved or SETTLE_N frames passed
    local function settled(P, ar, need, fast)
        P.n = P.n + 1
        local prev = P.last
        P.last = ar
        local mv = math.abs(ar - P.from)
        if fast and mv > SETTLE_TOL and mv < FAST_MAX then return true end
        -- v1.34: not moved yet but it should: the arg lags (up to ~4 frames seen) - wait, don't judge
        -- (find: the guess may be exactly right, so "no move" is only believed after the same wait)
        if mv <= SETTLE_TOL and (fast or (P.exp or 0) > 2 * SETTLE_TOL) and (P.n < LAG_N or ctx.now() - (P.ts or 0) < LAG_S) then return false end
        if prev and math.abs(ar - prev) <= SETTLE_TOL then P.sn = (P.sn or 0) + 1 else P.sn = 0 end
        if P.sn < STEADY_READS - 1 then return false end
        return math.abs(ar - P.from) > SETTLE_TOL or P.n >= need
    end
    -- do these settled points agree with the fixed slope? (every pair that differs in u: same sign, 0.5 .. 2 x k)
    -- (false, why: "wrong" / "small" / "big")
    local function consistent(a, pts)
        for i = 2, #pts do
            local du, da = pts[i].u - pts[i - 1].u, pts[i].a - pts[i - 1].a
            if math.abs(du) > 0.01 then
                local sl = da / du
                if math.abs(sl) < 0.5 * math.abs(a.k) then return false, "small" end
                if sl * a.k < 0 then return false, "wrong" end
                if math.abs(sl) > 2 * math.abs(a.k) then return false, "big" end
            end
        end
        return true
    end
    -- v1.33 SAFETY: ONE estimate of the pilot's position per axis - never a secant, never chasing the arg.
    -- Returns u, consistent?, how. Verified command > fixed slope through the last settled reading (only if every
    -- settled reading agrees with the slope) > the first command (nothing settled, or the readings disagree).
    local function estimate(a, P)
        if P.okU then return P.okU, true, "the verified command" end
        local pts = P.pts
        if #pts == 0 then return P.u1, false, "the first command (nothing settled)" end
        if not consistent(a, pts) then return P.u1, false, "the first command (the readings disagree with the slope)" end
        local p = pts[#pts]
        return clamp(p.u + (H.a0[a.name] - p.a) / a.k, -1, 1), true, "the fixed slope through the last settled reading"
    end
    M.estimate = estimate
    local function restoreU(a, P)
        if P.ranchor == nil then P.ranchor, P.rok, P.rhow = estimate(a, P) end
        return P.ranchor
    end
    local function bound(P, u)
        local dev = num("crewHoverRestoreMaxDev")
        return clamp(clamp(u, P.ranchor - dev, P.ranchor + dev), -1, 1)
    end
    local probeFail
    local function restoreFrame(t)
        local done = true
        for _, a in ipairs(AXES) do
            local P = H.P[a.name]
            if not P.rdone then
                local ar = argRead(a.arg)
                P.rn = P.rn + 1
                local prev = P.rlast
                P.rlast = ar
                if ar and prev and math.abs(ar - prev) <= SETTLE_TOL then P.rsn = P.rsn + 1 else P.rsn = 0 end
                local lagging = ar and P.rfrom and P.rexp > 2 * SETTLE_TOL and math.abs(ar - P.rfrom) <= SETTLE_TOL
                    and (P.rn < LAG_N or ctx.now() - P.rts < LAG_S)   -- v1.34: the arg hasn't followed yet
                if ar and not lagging and P.rn >= SETTLE_N and P.rsn >= STEADY_READS - 1 then
                    local e = ar - H.a0[a.name]
                    P.rpts[#P.rpts + 1] = { u = P.ru, a = ar }
                    if math.abs(e) <= VERIFY_TOL then
                        P.rdone, P.rerr = true, e
                    elseif P.rok and P.rit < 2 and consistent(a, P.rpts) then
                        -- one small correction with the FIXED slope, never beyond the anchor +- crewHoverRestoreMaxDev
                        local u = bound(P, P.ru - e / a.k)
                        if math.abs(u - P.ru) < 1e-4 then P.rdone, P.rerr = true, e
                        else
                            P.rexp, P.rts, P.rfrom = math.abs(a.k * (u - P.ru)), ctx.now(), ar
                            P.ru, P.rit, P.rn, P.rsn, P.rlast = u, P.rit + 1, 0, 0, nil; done = false
                        end
                    else
                        P.rdone, P.rerr = true, e   -- inconsistent / out of tries: stay on the estimate, stop
                    end
                else
                    done = false
                end
            end
            send(a, P.ru)
        end
        if done or t - H.rs0 > RESTORE_MAX then
            local notBack = {}
            for _, a in ipairs(AXES) do
                local P = H.P[a.name]
                local ar = argRead(a.arg)
                local e = ar and ar - H.a0[a.name]
                local back = e and math.abs(e) <= VERIFY_TOL
                if not back and (a.name == "pitch" or a.name == "roll") then notBack.cyclic = true
                elseif not back then notBack[#notBack + 1] = a.label end
                log(string.format("decline: %s %s - command %.3f (estimate %.3f from %s; first command %.3f; bound +-%.2f), arg %d %s (the pilot's %.3f)", a.name,
                    back and "back on the pilot's position" or "NOT exactly back on the pilot's position - left on the estimate, check it",
                    P.ru, P.ranchor, P.rhow, P.u1, num("crewHoverRestoreMaxDev"), a.arg, ar and string.format("%.3f", ar) or "unreadable", H.a0[a.name]))
            end
            local f = H.fail
            if H.retry then
                -- the cyclic failed with the trimmer held: let it go, fall back to the brake switch, probe again
                local ok, how = click("crewHoverTrimDevice", num("crewHoverTrimUp"), 0)
                log("brake: trimmer released after the failed probe (" .. (ok and how or ("FAILED: " .. how)) .. ")")
                fmagOff("the probe failed with the trimmer held (" .. f.a.label .. " " .. f.text .. ")")
                H.retried = true
                trimmerBad = "the probe failed with it held"
                if B.method ~= "none" and num("crewHoverBrakeWaitS") > 0 then
                    H.phase, H.bw0, H.bwn = "brake", t, 0
                else
                    startProbe(H.a00)
                end
                return
            end
            local br = stop(nil, true)
            local hint = (f.a.name == "pitch" or f.a.name == "roll") and " (check the Gazelle's trimmer / magnetic brake setting in Special options)" or ""
            local txt = f.text
            if f.a.plural then txt = txt:gsub("^doesn't", "don't"):gsub("^moves", "move"):gsub("^sits", "sit") end
            local take = {}
            if notBack.cyclic then take[#take + 1] = "cyclic" end
            for _, l in ipairs(notBack) do take[#take + 1] = l end
            local tail = #take > 0 and (" I put the " .. table.concat(take, " and ") .. " back where I think you had it - move your "
                .. table.concat(take, " and ") .. " to take it back.") or ""
            say("Copilot: I can't take control - the " .. f.a.label .. " " .. txt .. hint .. ". You have control." .. tail .. brakeTail(br), 8)
            voice(br == "on" and { "cp_you_have_control.ogg", "cp_magbrake_on.ogg" } or "cp_you_have_control.ogg")
        end
    end
    probeFail = function(a, why, text, t)
        local retry = B and B.method == "trimmer" and not H.retried and (a.name == "pitch" or a.name == "roll")
        log("probe " .. a.name .. ": " .. why .. (retry and " with the trimmer held - putting the controls back, then trying the brake switch instead"
            or " - declining, putting the controls back where the pilot had them"))
        H.phase, H.fail, H.rs0, H.retry = "restore", { a = a, text = text }, t, retry
        H.traceTo = math.max(H.traceTo or 0, t + 0.5)
        for _, x in ipairs(AXES) do
            local P = H.P[x.name]
            P.ru = restoreU(x, P)
            P.rn, P.rsn, P.rlast, P.rit, P.rdone, P.rpts = 0, 0, nil, 0, false, {}
            P.rexp, P.rts, P.rfrom = math.abs(x.k * (P.ru - P.u)), ctx.now(), argRead(x.arg)
            log(string.format("restore %s: command %.3f = %s (first command %.3f)%s", x.name, P.ru, P.rhow, P.u1,
                P.rok and string.format(", at most +-%.2f from it", num("crewHoverRestoreMaxDev")) or " - not moved from it"))
            send(x, P.ru)
        end
    end
    M.restoreNow = function()   -- Control pressed during the probe: put them back at once (the same bounded estimate)
        if H.phase ~= "probe" and H.phase ~= "restore" then return end
        for _, a in ipairs(AXES) do
            local P = H.P[a.name]
            if P then send(a, H.phase == "restore" and P.ru or (estimate(a, P))) end
        end
        log("Control during the probe: controls put back where the pilot had them")
    end

    local function probeFrame(t)
        if H.phase == "restore" then restoreFrame(t); return end
        local dt = t - H.t0
        local allDone = true
        for _, a in ipairs(AXES) do
            local P = H.P[a.name]
            local a0 = H.a0[a.name]
            if P.st ~= "done" then
                allDone = false
                local ar = argRead(a.arg)
                if not ar then probeFail(a, "the arg can't be read any more", "can't be seen any more", t); return end
                if P.st == "step" then
                    if settled(P, ar, STEP_N) then
                        P.pts[#P.pts + 1] = { u = P.u, a = ar }
                        local da, want = ar - P.a1, a.k * P.d
                        if math.abs(da) < 0.5 * math.abs(want) then
                            log(string.format("probe %s: arg %d %.3f -> %.3f for a %+.3f step on LoSetCommand %d (expected %+.3f)",
                                a.name, a.arg, P.a1, ar, P.d, H.cmd[a.name], want))
                            probeFail(a, "doesn't answer", "doesn't answer to my inputs", t); return
                        elseif da * want < 0 then
                            log(string.format("probe %s: arg %d %.3f -> %.3f for a %+.3f step (expected %+.3f)", a.name, a.arg, P.a1, ar, P.d, want))
                            probeFail(a, "runs the wrong way", "moves the wrong way for my inputs", t); return
                        elseif math.abs(da) > 2 * math.abs(want) then
                            log(string.format("probe %s: arg %d %.3f -> %.3f for a %+.3f step (expected %+.3f)", a.name, a.arg, P.a1, ar, P.d, want))
                            probeFail(a, "moves too much", "moves more than I expect for my inputs", t); return
                        end
                        P.st, P.u = "done", P.okU
                        send(a, P.u)
                        H.base[a.name] = P.u
                        log(string.format("probe %s: LoSetCommand %d ok - arg %d = %.2f * command %+.3f (slope fixed, offset found); step %+.3f moved it %+.3f (expected %+.3f); the pilot's position %.3f (arg %.3f)",
                            a.name, H.cmd[a.name], a.arg, a.k, P.c, P.d, da, want, P.u, a0))
                        -- AXES 4: which way the command moves the helicopter
                        local explicit = ctx.config and tonumber(ctx.config[a.signKey])
                        if a.argUp and not explicit then
                            H.sign[a.name] = ((da / P.d > 0) == (a.argUp > 0)) and 1 or -1
                            log(string.format("probe %s: sign %d from the probe (arg %d up = %s up, so + command = %s)",
                                a.name, H.sign[a.name], a.arg, a.label, H.sign[a.name] > 0 and "UP" or "DOWN"))
                        else
                            log(string.format("probe %s: sign %d from %s (%s)", a.name, H.sign[a.name],
                                explicit and ("the config " .. a.signKey) or "the default", explicit and "set by hand" or "ASSUMED, not derived"))
                        end
                    else
                        send(a, P.u)
                    end
                elseif settled(P, ar, SETTLE_N, P.st == "find") then   -- find / verify
                    P.pts[#P.pts + 1] = { u = P.u, a = ar }
                    local e = ar - a0
                    local cok, cwhy = consistent(a, P.pts)
                    if P.st == "verify" and not cok then   -- v1.33: never correct beyond what the slope explains
                        log(string.format("probe %s: arg %d %.3f for command %.3f after %.3f for %.3f - not arg = %.2f * command + c", a.name, a.arg,
                            ar, P.u, P.pts[#P.pts - 1].a, P.pts[#P.pts - 1].u, a.k))
                        if cwhy == "small" then probeFail(a, "doesn't answer", "doesn't answer to my inputs", t)
                        elseif cwhy == "big" then probeFail(a, "moves too much", "moves more than I expect for my inputs", t)
                        else probeFail(a, "runs the wrong way", "moves the wrong way for my inputs", t) end
                        return
                    end
                    if P.st == "verify" and math.abs(e) > VERIFY_TOL and math.abs(e) > math.abs(P.e) + SETTLE_TOL then
                        log(string.format("probe %s: arg %d %.3f after the correction, the pilot's %.3f (off %+.3f before) - not arg = %.2f * command + c",
                            a.name, a.arg, ar, a0, P.e, a.k))
                        probeFail(a, "runs the wrong way", "moves the wrong way for my inputs", t); return
                    end
                    if P.st == "find" then
                        P.c = ar - a.k * P.u
                        log(string.format("probe %s: offset c %+.3f (arg %d %.3f for command %.3f; guess %+.3f from %s) - the first command was off by %.3f for %.0f ms",
                            a.name, ar - a.k * P.u, a.arg, ar, P.u, P.c0, P.how, math.abs(e / a.k), dt * 1000))
                    end
                    if math.abs(e) <= VERIFY_TOL then
                        -- on the pilot's position: the step, away from the end it is nearer to
                        P.okU, P.a1 = P.u, ar
                        local dir = (ar > (a.lo + a.hi) / 2) and -1 or 1
                        if a.k < 0 then dir = -dir end
                        P.d = dir * num("crewHoverProbeStep")
                        P.st = "step"
                        sendP(a, P, P.u + P.d)
                    else
                        P.it = P.it + 1
                        local c = ar - a.k * P.u
                        if math.abs(c - a.c) > C_MAX then
                            log(string.format("probe %s: offset c %+.3f - more than %.2f off the nominal %+.2f", a.name, c, C_MAX, a.c))
                            probeFail(a, "offset too big", "sits too far off where I expect it", t); return
                        end
                        if P.it > 3 then probeFail(a, "doesn't settle on the pilot's position", "doesn't settle where I put it", t); return end
                        P.c, P.e = c, e
                        P.st = "verify"
                        sendP(a, P, (a0 - c) / a.k)
                    end
                else
                    send(a, P.u)
                end
            else
                send(a, P.u)
            end
        end
        if not allDone then
            if dt > PROBE_MAX then
                for _, a in ipairs(AXES) do
                    if H.P[a.name].st ~= "done" then probeFail(a, "didn't settle within " .. PROBE_MAX .. " s", "doesn't settle where I put it", t); return end
                end
            end
            return
        end
        local cs = {}
        for _, a in ipairs(AXES) do cLast[H.mode][a.name] = H.P[a.name].c; cs[#cs + 1] = string.format("%s %+.3f", a.name, H.P[a.name].c) end
        log(string.format("probe done in %.0f ms: offsets c %s (kept for the next engage this flight)", dt * 1000, table.concat(cs, ", ")))
        H.phase = "hold"; M.state = "hold"
        H.hold0 = t
        for _, a in ipairs(AXES) do send(a, H.base[a.name]) end
        -- Toni's calls (v1.32): "I have control, turning off the magnetic brake" (clips cp_i_have_control.ogg +
        -- cp_magbrake_off.ogg)
        local head, clips = "Copilot: I have control", { "cp_i_have_control.ogg" }
        if B and B.method == "fmag" and B.fmagWasOn then head = head .. ", turning off the magnetic brake"; clips[2] = "cp_magbrake_off.ogg"
        elseif B and B.method == "fmag" then head = head .. ", the magnetic brake is already off" end
        voice(#clips > 1 and clips or clips[1])
        if H.mode == "level" then
            H.LV = { altF = H.alt0, altI = 0, target = H.pitch0, terms = {}, cA = 0 }   -- cA: the lever's move (arg 104, + = up)
            local coll = cfg("crewLevelYawDamper") == false and "collective frozen; the pedals stay where they are" or "collective frozen, damping the yaw"
            local capF = num("crewLevelCaptureFpm")
            if capF > 0 and H.vy0 and math.abs(H.vy0) > capF * FPM then
                local useColl = cfg("crewLevelCaptureColl") ~= false
                H.LV.cap = { t0 = t, sgn = H.vy0 > 0 and 1 or -1, alt0 = H.alt0, coll = useColl or nil }
                log(string.format("Level Flt: altitude capture - engaged %s at %d fpm (> %d): levelling off, the hold altitude is where the VS %s%s",
                    H.vy0 > 0 and "climbing" or "sinking", math.floor(math.abs(H.vy0) / FPM + 0.5), capF,
                    useColl and "stays near zero" or "passes zero",
                    useColl and string.format("; the collective moves for the level-off only (%s, at most %.3f arg/s, within %.2f arg of arg 104 %.3f), pedal feed-forward %+.2f per arg, then frozen again",
                        H.vy0 > 0 and "lowering it" or "raising it", math.abs(num("crewLevelCaptureCollRate")), math.abs(num("crewLevelCaptureCollAuthority")),
                        H.a0.coll or -1, num("crewLevelCollYawFF")) or ""))
                if useColl then
                    coll = cfg("crewLevelYawDamper") == false and "the pedals stay where they are" or "damping the yaw"
                    say(head .. " - levelling off, using the collective, then freezing it; wings level, " .. coll .. ". \"Control - Level Flt\" or \"Hover Control\" gives it back.", 8)
                else
                    say(head .. " - levelling off, wings level, " .. coll .. ". \"Control - Level Flt\" or \"Hover Control\" gives it back.", 8)
                end
            else
                say(head .. " - holding " .. fmtAlt(H.alt0) .. ", wings level, " .. coll .. ". \"Control - Level Flt\" or \"Hover Control\" gives it back.", 8)
            end
            log(string.format("Level Flt holding: altitude %.1f m, pitch %.1f, bank %.1f, IAS %s; collective frozen at arg %.3f (command %.3f); yaw damper %s; signs pitch %d roll %d yaw %d coll %d (ASSUMED)",
                H.alt0, H.pitch0, H.bank0, H.ias0 and string.format("%.0f kt", H.ias0 / KT) or "unknown", H.a0.coll, H.base.coll,
                cfg("crewLevelYawDamper") == false and "off" or "on", H.sign.pitch, H.sign.roll, H.sign.yaw, H.sign.coll))
            setStatus()
            return
        end
        say(head .. " - holding the hover, " .. fmtH(H.hTarget) .. ", heading " .. fmtHdg(H.hdgTarget) .. ". \"Hover Control\" or \"Control - Level Flt\" gives it back.", 8)
        log(string.format("holding: point x %.1f z %.1f, height %.1f m over ground %.1f m, heading %.1f; signs pitch %d roll %d yaw %d coll %d (ASSUMED: + = nose up / right / right pedal / up)",
            H.px, H.pz, H.hTarget, H.ground, H.hdgTarget, H.sign.pitch, H.sign.roll, H.sign.yaw, H.sign.coll))
        setStatus()
    end

    ------------------------------------------------------------
    -- wrong-sign watchdog (AXES 4)
    ------------------------------------------------------------
    local WATCH = {
        pitch = { thr = 5, grow = 2, win = 0.6 },
        roll  = { thr = 5, grow = 2, win = 0.6 },
        yaw   = { thr = 8, grow = 3, win = 0.8 },
        coll  = { thr = 1.0, grow = 0.5, win = 0.8 },
    }
    local function watch(name, err, push, auth, t)
        local w = WATCH[name]
        H.w = H.w or {}
        local st = H.w[name] or {}
        H.w[name] = st
        -- push: the correction the loop asks for, in "fixing" direction when err * push > 0
        local fighting = math.abs(err) > w.thr and err * push > 0 and math.abs(push) > 0.5 * auth
        if not fighting then st.since, st.e0 = nil, nil; return end
        if not st.since then st.since, st.e0 = t, math.abs(err); return end
        if t - st.since >= w.win and math.abs(err) - st.e0 >= w.grow then
            st.since, st.e0 = nil, nil
            flips[name] = (flips[name] or 0) + 1
            if flips[name] >= 2 then
                return "the " .. AX[name].label .. " went the wrong way twice"
            end
            H.sign[name] = -H.sign[name]
            H.off[name], H.I[name] = 0, 0
            if name == "pitch" or name == "roll" then H.ivf, H.ivr = 0, 0 end
            log(string.format("%s looks reversed (error %.1f growing while correcting) - sign flipped to %d; set %s = %d if that is right",
                name, err, H.sign[name], AX[name].signKey, H.sign[name]))
        end
    end

    ------------------------------------------------------------
    -- oscillation guard (v1.31, Toni's first test: the bank swung 3, -1.7, 8.1, -10.6 ... past
    -- 30 deg in ~5 s). Per cyclic axis: the peak attitude error of each half swing. Three peaks in
    -- a row, each reversing and growing (>= OSC_GROW x the one before, the last >= OSC_MIN deg):
    -- that axis's gains are halved (logged); if it happens again he hands back early.
    ------------------------------------------------------------
    -- v1.45 (Toni: handed back for oscillation in normal air, with the 12 deg tilt of v1.44): 4 deg / 1.35 x / 25 deg
    -- (v1.31 2.5 / 1.2 / 18)
    local OSC_MIN, OSC_GROW, OSC_DEAD, OSC_HANDBACK = 4, 1.35, 0.5, 25
    local function oscGuard(name, e, t)
        local o = H.osc[name] or { peaks = {} }
        H.osc[name] = o
        if cfg("crewHoverOscGuard") == false then return end
        if math.abs(e) < OSC_DEAD then return end
        local sgn = e > 0 and 1 or -1
        if o.sgn ~= sgn then   -- a new half swing
            if o.sgn and o.peak then
                table.insert(o.peaks, o.peak * o.sgn)
                if #o.peaks > 3 then table.remove(o.peaks, 1) end
            end
            o.sgn, o.peak, o.since = sgn, 0, t
        end
        o.peak = math.max(o.peak, math.abs(e))
        local P = o.peaks
        local what = name == "roll" and "bank" or "pitch"
        -- the swing still building counts as the newest peak once it has outgrown the last one
        local growing = #P >= 2 and o.peak >= OSC_MIN and o.peak >= OSC_GROW * math.abs(P[#P])
            and math.abs(P[#P]) >= OSC_GROW * math.abs(P[#P - 1]) and math.abs(P[#P - 1]) >= OSC_DEAD
        local seq = growing and string.format("%.1f, %.1f, %.1f", P[#P - 1], P[#P], o.peak * o.sgn)
        if (H.gscale[name] or 1) > 0.6 then
            if growing then
                log(string.format("%s oscillating (%s error peaks %s deg, growing) - %s gains halved", name, what, seq, name))
                H.gscale[name] = 0.5
                H.I[name] = 0
                o.peaks, o.peak, o.sgn = {}, 0, nil   -- count the swings with the new gains only
            end
        elseif growing or o.peak >= OSC_HANDBACK then
            -- still growing with the gains halved: hand back now, well before the 30 deg exit
            log(string.format("%s still oscillating with the gains halved (%s error %s deg) - handing back", name, what,
                seq and ("peaks " .. seq) or string.format("%.1f", o.peak * o.sgn)))
            return "the " .. name .. " is oscillating"
        end
    end

    ------------------------------------------------------------
    -- trimmer response check (opt-in "trimmer" only; Toni / root, 15 Dec 2026, point 2). In the first crewHoverRespS
    -- (3 s) of a hold, per cyclic axis: our offset has pushed >= crewHoverRespOff (0.04) to fix a GROWING attitude
    -- error for more than crewHoverRespHoldS (0.8 s, ~3 x the fitted 0.28 s lag) and the attitude rate doesn't go
    -- the commanded way -> "the cyclic isn't answering with the trimmer held": he hands back (the trimmer is let go)
    -- and the rest of this flight uses the brake switch ("fmag"). The early / saturation exits stay the backstop.
    ------------------------------------------------------------
    local function respCheck(t, name, e, rateV, off)
        if not (B and B.method == "trimmer" and B.held) or t - H.hold0 > num("crewHoverRespS") then return end
        H.resp = H.resp or {}
        local st = H.resp[name]
        local pushing = math.abs(off) >= num("crewHoverRespOff") and off * e > 0 and rateV * off <= 0
        if not pushing then H.resp[name] = nil; return end
        if not st then H.resp[name] = { since = t, e0 = math.abs(e) }; return end
        if t - st.since > num("crewHoverRespHoldS") and math.abs(e) > st.e0 then
            local why = string.format("%s offset %+.3f for %.1f s, error %.1f -> %.1f deg, rate %+.1f deg/s", name, off, t - st.since, st.e0, math.abs(e), rateV)
            log("trimmer response check: the cyclic isn't answering with the trimmer held (" .. why .. ") - handing back; the brake switch (fmag) for the rest of this flight")
            trimmerBad = why
            return "the cyclic isn't answering with the trimmer held"
        end
    end

    ------------------------------------------------------------
    -- v1.34 CONTROLS NOT ANSWERING (Toni's v1.33 log l.2320-2410, 3 handbacks): his feet on the pedals overrode our
    -- LoSetCommand 2015 - the yaw offset went to its +0.300 limit with r 0.0 deg/s and the heading frozen at 180.3,
    -- and the old "yaw looks reversed" watchdog flipped the sign and handed back "the pedals went the wrong way twice".
    -- Now:
    --  * the arg check (every axis, hover and Level Flt): the cockpit arg against the commands of the last 8 frames
    --    (arg = k * command + c, c from this engage's probe; the stick arg lags / slews). Off by more than
    --    crewHoverOverrideTol for crewHoverOverrideS = direct proof of an override (logged with arg and command).
    --  * the pedals, hover only, also from the behaviour: yaw offset >= crewHoverPedalBlockOff from trim for
    --    crewHoverPedalDetectS with |r| < crewHoverPedalBlockRate and the heading error >= crewHoverPedalBlockErrDeg and
    --    not shrinking (a steady heading hold on a big pedal offset - wind, torque - is not an override).
    --  * Toni (approved, 15 Dec): every detection (any axis) -> "Boss, I have control. Hands off the controls please."
    --    (cp_hands_off.ogg + text), once per event, not again within crewHoverHandsOffRepeatS (8 s); the log names the
    --    axis. He keeps control - never a handback on the input itself.
    --  * pedals blocked: NO sign flip; the yaw
    --    command back to trim (the pilot's pedal position at engage), position and height held as before. Every
    --    crewHoverPedalRetryS a quiet retry of the heading hold; answering again (the arg back on the command, or the
    --    heading turning the way we push, or the error shrinking) -> heading hold again, nothing said. Not answering
    --    for crewHoverOverrideBlockS from the first detection -> the normal handback ("you have control ... - the pedals
    --    are still overridden"), brake back on as usual.
    --  * the cyclic / collective (arg check only): the same call; the overridden axis keeps its last command (no
    --    wind-up), the other axes fly on; arg back
    --    on the command -> nothing said; still overridden after crewHoverOverrideBlockS -> handback.
    ------------------------------------------------------------
    local OVNAME = { pitch = "cyclic", roll = "cyclic", coll = "collective", yaw = "pedals" }
    local function handsOff(t, what)
        if H.hoAt and t - H.hoAt < num("crewHoverHandsOffRepeatS") then
            log(string.format("hands off: %s - not said again (%.1f s since the last call)", what, t - H.hoAt)); return
        end
        H.hoAt = t
        log("hands off: " .. what .. " - the call")
        voice("cp_hands_off.ogg")
        say("Copilot: Boss, I have control. Hands off the controls please.", 6)
    end
    local function ovNote()   -- the commands of the last frames (before this frame's send)
        for _, n in ipairs({ "pitch", "roll", "yaw", "coll" }) do
            local u = H.sent[n]
            if u then
                local hs = H.ah[n] or {}
                H.ah[n] = hs
                hs[#hs + 1] = u
                if #hs > 8 then table.remove(hs, 1) end
            end
        end
    end
    local function expArg(n, u)
        local a, P = AX[n], H.P[n]
        local c = P and P.c or a.c
        if (n == "pitch" or n == "roll") and B and B.method == "trimmer" and B.held and H.ct[n] then c = H.ct[n] end
        -- the arg can't show past its end stops (saturation is not an override)
        return clamp(a.k * u + c, a.argUp and 0 or -1, 1)
    end
    -- "on" / "off" when the arg check changes state this frame; o.d = the arg minus the nearest expected value
    local function ovArg(t, n)
        local o = H.ov[n] or {}
        H.ov[n] = o
        local hs, ar = H.ah[n], argRead(AX[n].arg)
        o.ar = ar
        if not ar or not hs or #hs == 0 then o.d = nil; return end
        local best
        for _, u in ipairs(hs) do local r = ar - expArg(n, u); if not best or math.abs(r) < math.abs(best) then best = r end end
        o.d = best
        if math.abs(best) > num("crewHoverOverrideTol") then o.bad = o.bad or t; o.good = nil else o.good = o.good or t; o.bad = nil end
        if not o.on and o.bad and t - o.bad >= num("crewHoverOverrideS") then o.on = true; return "on" end
        if o.on and o.good and t - o.good >= num("crewHoverOverrideS") then o.on = false; return "off" end
    end
    local function ovLine(n)
        local o = H.ov[n] or {}
        return string.format("arg %d %s, command sent %s (expected arg %s)", AX[n].arg, o.ar and string.format("%.3f", o.ar) or "unreadable",
            H.sent[n] and string.format("%.3f", H.sent[n]) or "-", H.sent[n] and string.format("%.3f", expArg(n, H.sent[n])) or "-")
    end
    M.override = function() return H and { ov = H.ov, pb = H.pb, hand = H.hand } end
    -- the cyclic and the collective: returns the handback reason
    local function handWatch(t)
        H.hand = H.hand or {}
        for _, n in ipairs({ "pitch", "roll", "coll" }) do
            local ev = ovArg(t, n)
            local what = OVNAME[n]
            local hw = H.hand[what]
            if ev == "on" then
                log(string.format("%s (%s) not answering: %s - the pilot's hardware axis overriding? (no sign flip)", what, n, ovLine(n)))
                if not hw then
                    hw = { t0 = t, axes = {} }
                    H.hand[what] = hw
                    handsOff(t, "the " .. what .. " (" .. n .. ") is overridden")
                end
                hw.axes[n] = true
            elseif ev == "off" and hw then
                hw.axes[n] = nil
                log(string.format("%s (%s) answering again: %s", what, n, ovLine(n)))
                if not next(hw.axes) then H.hand[what] = nil; log(string.format("%s answering again after %.1f s", what, t - hw.t0)) end
            end
        end
        for _, what in ipairs({ "cyclic", "collective" }) do
            local hw = H.hand[what]
            if hw and t - hw.t0 >= num("crewHoverOverrideBlockS") then
                log(string.format("%s not answering for %.1f s - handing back", what, t - hw.t0))
                return "the " .. what .. " is still overridden"
            end
        end
    end
    -- the pedals: returns blocked (true = the yaw command stays on trim this frame), the handback reason.
    -- eh / oY / r: the heading error, our yaw offset (physical, + = right pedal) and the yaw rate (hover; nil in Level Flt)
    local function pedalWatch(t, eh, oY, r)
        local ev = ovArg(t, "yaw")
        local pb = H.pb
        local function trip(how)
            if not pb then pb = { t0 = t, n = 0 }; H.pb = pb end
            pb.mode, pb.since, pb.how, pb.n = "blocked", t, how, pb.n + 1
            log(string.format("pedals not answering (%s): yaw offset %+.3f from trim, r %s deg/s, heading off by %s; %s - the pilot's feet on the pedals? No sign flip; yaw back to trim (%.3f)%s",
                how, oY or 0, r and string.format("%+.2f", r) or "-", eh and string.format("%+.1f", eh) or "-", ovLine("yaw"), H.base.yaw,
                pb.n > 1 and string.format(" (retry %d, %.1f s since the first)", pb.n - 1, t - pb.t0) or ""))
            if pb.n == 1 then handsOff(t, "the pedals are overridden") end
            H.nb = nil
        end
        local function clear(how)
            log(string.format("pedals answering again (%s) after %.1f s - heading hold again; %s", how, t - pb.t0, ovLine("yaw")))
            H.pb, pb, H.nb = nil, nil, nil
        end
        -- the arg back on the command while we send trim proves nothing (his feet may hold the pedals at trim): it only
        -- starts the retry; answering again = the heading turns the way we push / the error shrinks (below)
        if ev == "on" and not (pb and pb.mode == "blocked") then trip(string.format("arg 266 off the command by %+.3f", H.ov.yaw.d or 0))
        elseif ev == "off" and pb and pb.mode == "blocked" and not eh then clear("arg 266 back on the command") end
        -- the behaviour (hover): pushing, not turning, the error not shrinking
        if eh and (not pb or pb.mode == "retry") then
            if math.abs(oY) >= num("crewHoverPedalBlockOff") and math.abs(r) < num("crewHoverPedalBlockRate")
                and math.abs(eh) >= num("crewHoverPedalBlockErrDeg") then
                local nb = H.nb
                if not nb or math.abs(eh) < nb.e0 - 0.5 then H.nb = { since = t, e0 = math.abs(eh) }
                elseif t - nb.since >= num("crewHoverPedalDetectS") then
                    trip(string.format("pushing %.1f s, not turning, heading off %.1f -> %.1f deg", t - nb.since, nb.e0, math.abs(eh)))
                end
            else
                H.nb = nil
            end
        end
        if pb and pb.mode == "retry" and eh then
            local thr = num("crewHoverPedalBlockRate")
            if math.abs(r) >= thr and r * oY > 0 and math.abs(oY) > 0.02 then clear(string.format("turning %+.1f deg/s the way we push", r))
            elseif math.abs(eh) < pb.e0 - 1 then clear(string.format("heading off %.1f -> %.1f deg", pb.e0, math.abs(eh))) end
        end
        if pb and pb.mode == "blocked" and not (H.ov.yaw and H.ov.yaw.on) and (t - pb.since >= num("crewHoverPedalRetryS") or ev == "off") then
            if eh then
                pb.mode, pb.e0 = "retry", math.abs(eh)
                log(string.format("pedals: trying the heading hold again (%.1f s since the first)", t - pb.t0))
            end
        end
        if pb and t - pb.t0 >= num("crewHoverOverrideBlockS") then
            log(string.format("pedals not answering for %.1f s - handing back", t - pb.t0))
            return true, "the pedals are still overridden"
        end
        return pb ~= nil and pb.mode == "blocked", nil
    end

    ------------------------------------------------------------
    -- the hold, per frame
    ------------------------------------------------------------
    local function holdFrame(t, dt, s)
        followFrame(t, s)                            -- v1.43
        ovNote()
        -- targets move smoothly toward the clicked ones
        -- (a smooth profile: speeds up and slows down at RAMP_ACC, so the copilot doesn't overshoot)
        local function ramp(rem, rate, vmax, acc)
            local want = (rem >= 0 and 1 or -1) * math.min(vmax, math.sqrt(2 * acc * math.abs(rem)))
            rate = toward(rate, want, acc * dt)
            local stepV = rate * dt
            if math.abs(stepV) >= math.abs(rem) or math.abs(rem) < 1e-3 then return rem, 0 end
            return stepV, rate
        end
        local dH, dHd
        dH, H.hRate = ramp(H.hTarget - H.hCmd, H.hRate or 0, num("crewHoverClimbFtS") * FT, RAMP_ACC_H)
        H.hCmd = H.hCmd + dH
        dHd, H.hdgRate = ramp(wrap180(H.hdgTarget - H.hdgCmd), H.hdgRate or 0, num("crewHoverTurnDegS"), RAMP_ACC_HDG)
        H.hdgCmd = (H.hdgCmd + dHd) % 360

        local h = s.y - H.ground
        -- rates (low-passed derivatives)
        local function rate(key, v, wrap)
            local prev = H["p_" .. key]
            H["p_" .. key] = v
            if prev == nil or dt <= 0 then return H["r_" .. key] or 0 end
            local d = v - prev
            if wrap then d = wrap180(d) end
            local r = d / dt
            local f = clamp(dt / RATE_TAU, 0, 1)
            H["r_" .. key] = (H["r_" .. key] or r) + f * (r - (H["r_" .. key] or r))
            return H["r_" .. key]
        end
        local q = rate("pitch", s.pitch)
        local p = rate("bank", s.bank)
        local r = rate("hdg", s.hdg, true)

        -- exits
        local ex, ez = H.px - s.x, H.pz - s.z
        local dist = math.sqrt(ex * ex + ez * ez)
        if math.abs(s.bank) > num("crewHoverExitBankDeg") or math.abs(s.pitch) > num("crewHoverExitPitchDeg") then
            return "the attitude is beyond my limits"
        end
        if dist > num("crewHoverExitPosM") then return string.format("we've drifted %d m from the hover point", math.floor(dist + 0.5)) end
        if math.abs(h - H.hCmd) > num("crewHoverExitHeightM") then return "we're too far off the height" end
        -- v1.32 EARLY: a divergence right after the engage (Toni's v1.31 engage 1: 23 deg/s of roll at 0.27 s)
        if t - H.hold0 < num("crewHoverEarlyS") then
            local db, dpi, lim, rl = s.bank - H.bank0, s.pitch - H.pitch0, num("crewHoverEarlyDeg"), num("crewHoverEarlyRateDeg")
            local what
            if math.abs(db) > lim then what = string.format("the bank moved %.0f deg", math.abs(db))
            elseif math.abs(dpi) > lim then what = string.format("the pitch moved %.0f deg", math.abs(dpi))
            elseif math.abs(p) > rl then what = string.format("it rolls at %.0f deg/s", math.abs(p))
            elseif math.abs(q) > rl then what = string.format("it pitches at %.0f deg/s", math.abs(q)) end
            if what then
                log(string.format("early exit %.2f s after the engage: %s (bank %.1f / pitch %.1f at engage, now %.1f / %.1f, p %.1f q %.1f deg/s)",
                    t - H.hold0, what, H.bank0, H.pitch0, s.bank, s.pitch, p, q))
                return "it's diverging - " .. what
            end
        end
        if s.agl and s.agl < 0.3 and s.vy > -0.2 then return "we're on the ground" end

        -- position -> attitude (body axes: f forward, r right)
        local hr = s.hdg * D2R
        local ch, sh = math.cos(hr), math.sin(hr)
        local ef, er = ex * ch + ez * sh, -ex * sh + ez * ch
        local vf, vr = s.vx * ch + s.vz * sh, -s.vx * sh + s.vz * ch
        local vmax = num("crewHoverMaxSpeedMs")
        local Kp = num("crewHoverPosK")
        local vfd, vrd = clamp(Kp * ef, -vmax, vmax), clamp(Kp * er, -vmax, vmax)
        local Kv, Kvi = num("crewHoverVelK"), num("crewHoverVelKi")
        -- v1.44: the wind integral may use the whole tilt (G tan(tilt); was a fixed 1.5 m/s2 = 8.7 deg)
        local tilt = num("crewHoverMaxTiltDeg")
        local imax = G * math.tan(tilt / R2D)
        H.ivf = clamp(H.ivf + Kvi * (vfd - vf) * dt, -imax, imax)
        H.ivr = clamp(H.ivr + Kvi * (vrd - vr) * dt, -imax, imax)
        local afd, ard = Kv * (vfd - vf) + H.ivf, Kv * (vrd - vr) + H.ivr
        local pitchWant = H.pitch0 + clamp(-math.atan(afd / G) * R2D, -tilt, tilt)
        local bankWant = H.bank0 + clamp(math.atan(ard / G) * R2D, -tilt, tilt)
        local tr = num("crewHoverTiltRateDeg") * dt
        H.pitchT = toward(H.pitchT, pitchWant, tr)
        H.bankT = toward(H.bankT, bankWant, tr)

        -- inner loops; physical offsets: + = nose up / roll right / right pedal / collective up
        local function loop(name, e, rateV, kp, kd, ki, auth, slew)
            -- v1.34: an axis the pilot overrides keeps its last command (no wind-up into / away from his input)
            if name ~= "yaw" and H.ov[name] and H.ov[name].on then return H.off[name] end
            local g = H.gscale[name] or 1   -- the oscillation guard halves it
            kp, kd, ki = kp * g, kd * g, ki * g
            local Iv = H.I[name] + ki * e * dt
            local want = kp * e - kd * rateV + Iv
            if math.abs(want) <= auth then H.I[name] = clamp(Iv, -auth, auth) end   -- no wind-up at the limit
            want = clamp(kp * e - kd * rateV + H.I[name], -auth, auth)
            H.off[name] = toward(H.off[name], want, slew * dt)
            H.terms[name] = { kp * e, -kd * rateV, H.I[name] }
            return H.off[name]
        end
        local ca, cr = num("crewHoverCyclicAuthority"), num("crewHoverCyclicRate")
        local ep, eb = H.pitchT - s.pitch, H.bankT - s.bank
        local why = oscGuard("pitch", ep, t) or oscGuard("roll", eb, t)
        if why then return why end
        local oP = loop("pitch", ep, q, num("crewHoverPitchKp"), num("crewHoverPitchKd"), num("crewHoverPitchKi"), ca, cr)
        local oR = loop("roll", eb, p, num("crewHoverRollKp"), num("crewHoverRollKd"), num("crewHoverRollKi"), ca, cr)
        -- v1.32 SAT: a cyclic axis at its authority limit for more than crewHoverSatS while its attitude
        -- error or its position error grows (Toni's v1.31 engage 1: roll at -0.20 for 8 s, sliding to 30 m)
        local function sat(name, o, eA, eP)
            local st = H.sat[name]
            if math.abs(o) < ca - 1e-6 or (H.ov[name] and H.ov[name].on) then H.sat[name] = nil; return end
            if not st then H.sat[name] = { since = t, eA = math.abs(eA), eP = math.abs(eP) }; return end
            if t - st.since > num("crewHoverSatS") and (math.abs(eA) > st.eA + num("crewHoverSatGrowDeg") or math.abs(eP) > st.eP + num("crewHoverSatGrowM")) then
                log(string.format("%s at the authority limit (%.2f) for %.1f s: attitude error %.1f -> %.1f deg, position error %.1f -> %.1f m - handing back",
                    name, o, t - st.since, st.eA, math.abs(eA), st.eP, math.abs(eP)))
                return "the " .. AX[name].label .. " is at my control limit and we're still going away"
            end
        end
        why = sat("pitch", oP, ep, ef) or sat("roll", oR, eb, er)
            or respCheck(t, "pitch", ep, q, oP) or respCheck(t, "roll", eb, p, oR)
        if why then return why end
        -- height -> vertical speed -> collective (torque guard)
        local vsFF = H.hRate   -- the ramp's own rate
        local vsWant = clamp(num("crewHoverHeightK") * (H.hCmd - h) + vsFF, -num("crewHoverMaxVsMs"), num("crewHoverMaxVsMs"))
        local evs = vsWant - s.vy
        local prevC = H.off.coll
        local oC = loop("coll", evs, 0, num("crewHoverCollKp"), 0, num("crewHoverCollKi"), num("crewHoverCollAuthority"), num("crewHoverCollRate"))
        local tq = gauge("torque")
        if tq and tq > num("crewHoverTorqueMax") and oC > prevC then
            H.off.coll, oC = prevC, prevC
            if not H.tqLogged then H.tqLogged = true; log(string.format("torque %.0f %% - not raising the collective", tq)) end
        end
        -- heading -> yaw rate -> pedals
        local eh = wrap180(H.hdgCmd - s.hdg)
        local rff = H.hdgRate   -- the ramp's own rate
        local rWant = clamp(num("crewHoverHeadingK") * eh + rff, -num("crewHoverMaxYawRateDeg"), num("crewHoverMaxYawRateDeg"))
        local er_ = rWant - r
        local oY = loop("yaw", er_, 0, num("crewHoverYawKp"), 0, num("crewHoverYawKi"), num("crewHoverYawAuthority"), num("crewHoverYawRate"))
        -- v1.34: the pedals / cyclic / collective not answering (the pilot's hardware axis overriding)
        local blocked
        blocked, why = pedalWatch(t, eh, oY, r)
        why = why or handWatch(t)
        if why then return why end
        if blocked then
            H.off.yaw, H.I.yaw, oY = 0, 0, 0               -- the yaw command back on trim
            H.hdgCmd, H.hdgRate = s.hdg, 0                   -- the heading hold restarts from here (smoothly) on the retry
        end

        -- watchdog (after the first second). v1.34: the yaw only counts as reversed when the heading TURNS the wrong
        -- way (|r| >= crewHoverPedalBlockRate opposite to our push) and arg 266 isn't off the command - not answering
        -- (no turn) is handled above, never by a sign flip
        if t - H.hold0 > 1.0 then
            local yawOpp = not H.pb and math.abs(r) >= num("crewHoverPedalBlockRate") and r * oY < 0 and not (H.ov.yaw and H.ov.yaw.on)
            local function ovr(n, push) return (H.ov[n] and H.ov[n].on) and 0 or push end
            why = watch("pitch", ep, ovr("pitch", oP), ca, t) or watch("roll", eb, ovr("roll", oR), ca, t)
                or watch("coll", evs, ovr("coll", oC), num("crewHoverCollAuthority"), t) or watch("yaw", eh, yawOpp and oY or 0, num("crewHoverYawAuthority"), t)
            if why then return why end
        end

        send(AX.pitch, H.base.pitch + H.sign.pitch * oP)
        send(AX.roll, H.base.roll + H.sign.roll * oR)
        send(AX.yaw, H.base.yaw + H.sign.yaw * oY)
        send(AX.coll, H.base.coll + H.sign.coll * oC)

        -- raw log: 4 a second for the first 20 s (the dynamics), then every 5 s
        local every = (t - H.hold0 < 20) and 0.25 or 5
        if not H.rawAt or t >= H.rawAt + every - 1e-6 then
            H.rawAt = (H.rawAt and t - H.rawAt < 2 * every) and H.rawAt + every or t
            local function pdi(n) local x = H.terms[n] or { 0, 0, 0 }; return string.format("%.3f/%.3f/%.3f", x[1], x[2], x[3]) end
            local function fmtA(v) return v and string.format("%.3f", v) or "-" end
            log(string.format("raw %.2f s: pos err %.1f m (f %.1f r %.1f), v f %.2f r %.2f, h %.1f/%.1f m vs %.2f, hdg %.1f/%.1f, pitch %.1f/%.1f q %.1f, bank %.1f/%.1f p %.1f, r %.1f deg/s, off p %.3f r %.3f y %.3f c %.3f, P/D/I p %s r %s y %s c %s, gain p %.2f r %.2f, sent p %.3f r %.3f y %.3f c %.3f%s",
                t - H.hold0, dist, ef, er, vf, vr, h, H.hCmd, s.vy, s.hdg, H.hdgCmd, s.pitch, H.pitchT, q, s.bank, H.bankT, p, r, oP, oR, oY, oC,
                pdi("pitch"), pdi("roll"), pdi("yaw"), pdi("coll"), H.gscale.pitch, H.gscale.roll,
                H.sent.pitch, H.sent.roll, H.sent.yaw, H.sent.coll, tq and string.format(", torque %.0f %%", tq) or "")
                .. string.format(", arg 266 %s, arg 104 %s%s", fmtA(argRead(266)), fmtA(argRead(104)), H.pb and (", pedals " .. H.pb.mode) or ""))
        end
        setStatus()
    end

    ------------------------------------------------------------
    -- LEVEL FLT, per frame (port of the OH-6A AltHold fly(); every gain ASSUMED, see DEFAULTS). Cyclic pitch holds
    -- the sim altitude at engage (vertical-speed-led outer loop), cyclic roll levels the wings (the bank target goes
    -- from the bank at engage to 0 at LEVEL_ROLL_RATE deg/s), the pedals only damp the yaw (sideslip + yaw rate), the
    -- collective stays frozen at the pilot's position (the probe's command, sent every frame). v1.35: except in the
    -- altitude capture's level-off (crewLevelCaptureColl), then frozen again at the new setting.
    ------------------------------------------------------------
    local LEVEL_ROLL_RATE, LEVEL_RATE_TAU = 5, 0.15
    local function levelFrame(t, dt, s)
        ovNote()
        local L = H.LV
        local function lp(key, v)
            local prev = L["p_" .. key]
            L["p_" .. key] = v
            if prev == nil or dt <= 0 then return L["r_" .. key] or 0 end
            local d = v - prev
            if key == "hdg" then d = wrap180(d) end
            local f = dt / (LEVEL_RATE_TAU + dt)
            L["r_" .. key] = (L["r_" .. key] or d / dt) + f * (d / dt - (L["r_" .. key] or d / dt))
            return L["r_" .. key]
        end
        local q, p, r = lp("pitch", s.pitch), lp("bank", s.bank), lp("hdg", s.hdg)
        -- exits (the OH-6A's): attitude, below 30 kt
        if math.abs(s.bank) > num("crewLevelMaxBankDeg") or math.abs(s.pitch) > num("crewLevelMaxPitchDeg") then
            log(string.format("Level Flt: let go at %.1f deg pitch, %.1f deg bank; offsets pitch %+.3f roll %+.3f", s.pitch, s.bank, H.off.pitch, H.off.roll))
            return string.format("it's at %d deg bank, %d deg pitch", math.floor(s.bank + 0.5), math.floor(s.pitch + 0.5))
        end
        if s.ias and s.ias < num("crewLevelLetGoKt") * KT then return "below " .. fmtSpd(num("crewLevelLetGoKt")) end
        if s.agl and s.agl < 0.3 and s.vy > -0.2 then return "we're on the ground" end
        -- outer loop: altitude and vertical speed -> pitch target
        L.altF = L.altF + dt / (num("crewLevelAltTauS") + dt) * (s.y - L.altF)
        -- v1.34 altitude capture: the hold altitude follows us (no altitude term) until the VS passes zero
        -- v1.35: with crewLevelCaptureColl the lever moves too (down for a climb, up for a sink) and the capture ends once
        -- level (|VS| < DoneFpm for CaptureLevelS) or at the time limit; then the lever is frozen again at its new setting
        local collRate = 0
        if L.cap then
            local c = L.cap
            local small = math.abs(s.vy) < num("crewLevelCaptureDoneFpm") * FPM
            local passed
            if c.coll then
                if small then c.lvl = c.lvl or t else c.lvl = nil end
                passed = c.lvl ~= nil and t - c.lvl >= num("crewLevelCaptureLevelS")
            else
                passed = s.vy * c.sgn <= 0 or small
            end
            if c.coll and not passed and t - c.t0 <= num("crewLevelCaptureMaxS") then
                -- the lever: rate = -Kv * VS within +-Rate, the move within +-Authority; not up past the torque limit;
                -- not while the pilot's hardware collective overrides it (it keeps its last command)
                local rmax = math.abs(num("crewLevelCaptureCollRate"))
                collRate = clamp(-num("crewLevelCaptureCollKv") * s.vy, -rmax, rmax)
                local tq = gauge("torque")
                if collRate > 0 and tq and tq > num("crewHoverTorqueMax") then
                    collRate = 0
                    if not c.tqLogged then c.tqLogged = true; log(string.format("Level Flt: torque %.0f %% - not raising the collective", tq)) end
                end
                if H.ov.coll and H.ov.coll.on then collRate = 0 end
                local auth = math.abs(num("crewLevelCaptureCollAuthority"))
                local was = L.cA
                L.cA = clamp(L.cA + collRate * dt, -auth, auth)
                if math.abs(L.cA) >= auth - 1e-9 and math.abs(was) < auth - 1e-9 and not c.lim then
                    -- the lever can't do more: the hold altitude stops following here, the pitch's altitude term takes the rest
                    c.lim = s.y
                    log(string.format("Level Flt: the collective at its level-off limit (%+.3f arg from the engage setting), VS %d fpm - the pitch takes the rest, back to %.1f m",
                        L.cA, math.floor(s.vy / FPM + 0.5), s.y))
                end
            end
            if passed or t - c.t0 > num("crewLevelCaptureMaxS") then
                H.alt0, L.altF, L.altI, L.cap = s.y, s.y, 0, nil
                log(string.format("Level Flt: levelled off after %.1f s at %.1f m (%+.1f m from the engage altitude), VS %d fpm%s - holding it",
                    t - c.t0, s.y, s.y - c.alt0, math.floor(s.vy / FPM + 0.5), passed and "" or " (capture time limit)"))
                if c.coll then
                    L.collFrozen = true
                    log(string.format("Level Flt: collective frozen again at arg 104 %.3f (command %.3f), %+.3f arg from the engage setting %.3f; pedal feed-forward %+.3f - cyclic only from here",
                        clamp((H.a0.coll or 0) + L.cA, 0, 1), H.base.coll + H.sign.coll * L.cA / math.abs(AX.coll.k), L.cA, H.a0.coll or -1, num("crewLevelCollYawFF") * L.cA))
                    say("Copilot: levelled off, holding " .. fmtAlt(H.alt0) .. ", collective frozen", 5)
                else
                    say("Copilot: levelling off, holding " .. fmtAlt(H.alt0), 5)
                end
            elseif not c.lim then
                H.alt0, L.altF = s.y, s.y
            end
        end
        local err = H.alt0 - L.altF
        local guard = s.ias ~= nil and s.ias < num("crewLevelLowSpeedKt") * KT
        L.guard = guard
        local range = num("crewLevelPitchRangeDeg")
        local hT, vT = num("crewLevelAltKh") * err, -num("crewLevelAltKv") * s.vy
        local raw = hT + vT + L.altI
        if not guard and math.abs(raw) < range then
            local imax = math.abs(num("crewLevelAltIMaxDeg"))
            L.altI = clamp(L.altI + num("crewLevelAltKi") * err * dt, -imax, imax)
            raw = hT + vT + L.altI
        end
        local want = H.pitch0 + clamp(raw, -range, range)
        if guard then want = math.min(want, s.pitch) end   -- slow: the nose doesn't come up further
        L.target = toward(L.target, want, num("crewLevelPitchTargetRate") * dt)
        L.terms.alt = { hT, vT, L.altI }
        -- inner loops
        local function inner(name, e, rateV, kp, kd, ki, auth, slew, ff)
            if H.ov[name] and H.ov[name].on then return H.off[name] end   -- v1.34: overridden - its last command
            ff = ff or 0
            local Iv = H.I[name] + ki * e * dt
            local w = ff + kp * e - kd * rateV + Iv
            if math.abs(w) <= auth then H.I[name] = clamp(Iv, -auth, auth) end
            w = clamp(ff + kp * e - kd * rateV + H.I[name], -auth, auth)
            H.off[name] = toward(H.off[name], w, slew * dt)
            H.terms[name] = { kp * e, -kd * rateV, H.I[name], ff }
            return H.off[name]
        end
        local pa, ra_ = num("crewLevelPitchAuthority"), num("crewLevelRollAuthority")
        local ep = L.target - s.pitch
        H.bankT = toward(H.bankT, 0, LEVEL_ROLL_RATE * dt)
        local eb = H.bankT - s.bank
        local oP = inner("pitch", ep, q, num("crewLevelPitchKp"), num("crewLevelPitchKd"), num("crewLevelPitchKi"), pa,
            num("crewLevelPitchCyclicRate"), num("crewLevelPitchFF") * (L.target - H.pitch0))
        local oR = inner("roll", eb, p, num("crewLevelRollKp"), num("crewLevelRollKd"), num("crewLevelRollKi"), ra_, num("crewLevelRollCyclicRate"))
        -- saturation: at the authority limit for more than crewLevelSatS while the attitude error grows
        local function sat(name, o, auth, eA)
            local st = H.sat[name]
            if math.abs(o) < auth - 1e-6 then H.sat[name] = nil; return end
            -- v1.34: pitch - only while the ALTITUDE error grows too (from its smallest since the limit was reached);
            -- Toni's engage 4 handed back at 1193.6 -> 1190.4 m, the error shrinking
            local eAlt = math.abs(err)
            if not st then H.sat[name] = { since = t, eA = math.abs(eA), eAltMin = eAlt }; return end
            st.eAltMin = math.min(st.eAltMin, eAlt)
            local altGrows = name ~= "pitch" or eAlt > st.eAltMin + 1
            if t - st.since > num("crewLevelSatS") and math.abs(eA) > st.eA + 0.5 and not altGrows and not st.said then
                st.said = true
                log(string.format("Level Flt: %s at the authority limit (%+.2f) for %.1f s, attitude error %.1f -> %.1f deg, but the altitude error is closing (%.1f m, smallest %.1f) - keeping it",
                    name, o, t - st.since, st.eA, math.abs(eA), eAlt, st.eAltMin))
            end
            if t - st.since > num("crewLevelSatS") and math.abs(eA) > st.eA + 0.5 and altGrows then
                log(string.format("Level Flt: %s at the authority limit (%+.2f) for %.1f s, attitude error %.1f -> %.1f deg%s - handing back",
                    name, o, t - st.since, st.eA, math.abs(eA), name == "pitch" and string.format(", altitude error %.1f m (smallest %.1f) growing", eAlt, st.eAltMin) or ""))
                return "the " .. AX[name].label .. " is at my control limit and it's still going away"
            end
        end
        local why = sat("pitch", oP, pa, ep) or sat("roll", oR, ra_, eb)
            or respCheck(t, "pitch", ep, q, oP) or respCheck(t, "roll", eb, p, oR)
        if why then return why end
        -- yaw damper (pedals): sideslip + yaw rate
        local oY = 0
        if cfg("crewLevelYawDamper") ~= false then
            local beta = betaOf(s)
            L.beta = L.beta and (L.beta + dt / (0.5 + dt) * (beta - L.beta)) or beta
            L.yr = L.yr and (L.yr + dt / (0.3 + dt) * (r * D2R - L.yr)) or r * D2R
            local auth = math.abs(num("crewLevelYawAuthority"))
            local integ = clamp((L.yI or 0) + num("crewLevelYawBetaI") * L.beta * dt, -auth, auth)
            local rawY = num("crewLevelYawBetaP") * L.beta + integ - num("crewLevelYawDamp") * L.yr
            if (rawY > auth and integ > (L.yI or 0)) or (rawY < -auth and integ < (L.yI or 0)) then
                integ = L.yI or 0
                rawY = num("crewLevelYawBetaP") * L.beta + integ - num("crewLevelYawDamp") * L.yr
            end
            L.yI = integ
            H.off.yaw = toward(H.off.yaw, clamp(rawY, -auth, auth), math.abs(num("crewLevelYawRateLimit")) * dt)
            oY = H.off.yaw
        end
        -- v1.34: the arg check on every axis (no heading hold here, so the pedals only from arg 266)
        local blocked
        blocked, why = pedalWatch(t, nil, oY, r)
        why = why or handWatch(t)
        if why then return why end
        if blocked then H.off.yaw, oY, L.yI = 0, 0, 0 end
        send(AX.pitch, H.base.pitch + H.sign.pitch * oP)
        send(AX.roll, H.base.roll + H.sign.roll * oR)
        -- v1.35: the lever's level-off move (0 unless engaged in a capture) and its torque-reaction pedal feed-forward
        local ffY = (blocked or cfg("crewLevelYawDamper") == false) and 0 or num("crewLevelCollYawFF") * L.cA   -- damper off: pedals untouched
        L.ffY = ffY
        send(AX.yaw, H.base.yaw + H.sign.yaw * (oY + ffY))
        send(AX.coll, H.base.coll + H.sign.coll * L.cA / math.abs(AX.coll.k))   -- frozen (moved only in the level-off)
        -- raw log: every 1 s for the first 30 s, then every 5 s
        local every = (t - H.hold0 < 30) and 1 or 5
        if not H.rawAt or t >= H.rawAt + every - 1e-6 then
            H.rawAt = t
            local function pdi(n) local x = H.terms[n] or { 0, 0, 0, 0 }; return string.format("%+.3f/%+.3f/%+.3f/%+.3f", x[4] or 0, x[1], x[2], x[3]) end
            local A = L.terms.alt or { 0, 0, 0 }
            log(string.format("Level Flt raw %.0f s: alt %.1f m (filtered %.1f, hold %.1f), vs %.2f m/s, IAS %s; pitch %.1f (engage %.1f) q %+.1f, target %.1f [alt %+.2f vs %+.2f int %+.2f]%s; bank %.1f (target %.1f) p %+.1f; beta %s, r %+.1f deg/s; off p %+.3f r %+.3f y %+.3f, FF/P/D/I p %s r %s; sent p %.3f r %.3f y %.3f c %.3f%s",
                t - H.hold0, s.y, L.altF, H.alt0, s.vy, s.ias and string.format("%.0f kt", s.ias / KT) or "-", s.pitch, H.pitch0, q, L.target,
                A[1], A[2], A[3], guard and " (slow: nose held)" or "", s.bank, H.bankT, p, L.beta and string.format("%.1f deg", L.beta * R2D) or "-", r,
                oP, oR, oY, pdi("pitch"), pdi("roll"), H.sent.pitch, H.sent.roll, H.sent.yaw, H.sent.coll,
                (L.cap and L.cap.coll or L.cA ~= 0) and string.format("; collective %+.3f arg (%s, %+.3f arg/s), pedal FF %+.3f", L.cA,
                    L.cap and "levelling off" or "frozen", collRate, L.ffY or 0) or ""))
        end
        setStatus()
    end

    -- after the handback: 1 s of the stick args (does the brake keep the last cyclic?)
    local function postFrame()
        local t = ctx.now()
        for _, n in ipairs({ "pitch", "roll" }) do
            local v = argRead(AX[n].arg)
            if v and Post.a[n] then Post.mx[n] = math.max(Post.mx[n], math.abs(v - Post.a[n])) end
            Post.now = Post.now or {}
            Post.now[n] = v
        end
        if t - Post.t0 >= 1.0 then
            local parts, big = {}, false
            for _, n in ipairs({ "pitch", "roll" }) do
                parts[#parts + 1] = string.format("%s arg %d %s -> %s (largest move %.3f)", n, AX[n].arg, fmt3(Post.a[n]), fmt3(Post.now[n]), Post.mx[n])
                if Post.mx[n] > 0.01 then big = true end
            end
            log("after the handback (" .. Post.method .. "), 1 s: " .. table.concat(parts, ", ") .. (big and " - the stick MOVED" or " - no step"))
            Post, M.watching = nil, false
        end
    end
    -- while holding: the pilot's trimmer / brake switch, and jumps of the cyclic trim offset
    local function brakeWatch(t)
        if B and B.method == "trimmer" and B.held and B.argOk == nil then
            local st, _, tb = brakeState()
            B.argOk = tb ~= nil and tb >= 0.5
            log(B.argOk and ("brake: the trimmer button arg shows it held - " .. st)
                or ("brake: the trimmer button arg doesn't show it held (ASSUMED held; the pilot's own trimmer can't be seen) - " .. st))
        end
        if B and B.method == "trimmer" and B.held and B.argOk then
            local tb = argRead(num("crewHoverTrimArg"))
            if tb and tb < 0.5 then
                B.upAt = B.upAt or t
                if t - B.upAt >= 0.1 and (B.presses or 1) < 10 then
                    local ok, how = click("crewHoverTrimDevice", num("crewHoverTrimDown"), 1)
                    B.presses, B.upAt = (B.presses or 1) + 1, nil
                    log(string.format("brake: the trimmer button came up during the hold (arg %d = %.2f - the pilot's trimmer press / release?) - %s",
                        num("crewHoverTrimArg"), tb, ok and ("pressed again (" .. how .. ")") or ("can't press it again (" .. how .. ")")))
                end
            else
                B.upAt = nil
            end
        end
        if B then
            local fm = argRead(num("crewHoverFmagArg"))
            if fm and B.fmLast and (fm >= 0.5) ~= (B.fmLast >= 0.5) then
                log("brake: the magnetic brake switch went " .. (fm >= 0.5 and "ON" or "OFF") .. " during the hold (the pilot?)")
            end
            B.fmLast = fm or B.fmLast
        end
        -- trim jump: the cyclic arg off every recent command by more than 0.03 for 0.15 s
        for _, n in ipairs({ "pitch", "roll" }) do
            local a, P = AX[n], H.P[n]
            local sh = H.sh[n] or {}
            H.sh[n] = sh
            if H.sent[n] then sh[#sh + 1] = H.sent[n]; if #sh > 4 then table.remove(sh, 1) end end
            if H.ct[n] == nil then H.ct[n] = P and P.c end
            local ar, c = argRead(a.arg), H.ct[n]
            if ar and c and #sh > 0 then
                local best
                for _, u in ipairs(sh) do local r = ar - (a.k * u + c); if not best or math.abs(r) < math.abs(best) then best = r end end
                if math.abs(best) > 0.03 then
                    H.tj[n] = H.tj[n] or t
                    if t - H.tj[n] >= 0.15 then
                        local j = ar - (a.k * sh[#sh] + c)
                        log(string.format("brake: the %s trim offset jumped by %+.3f (c %+.3f -> %+.3f; the pilot's trimmer or the brake?)", n, j, c, c + j))
                        H.ct[n], H.tj[n] = c + j, nil
                    end
                else
                    H.tj[n] = nil
                end
            end
        end
    end

    -- v1.34 STEP CALLS (Toni): "make the voice call after the last click (i.e. pause to check for more clicks before
    -- responding)". Per axis (h = height, y = heading): the clicks are summed; a click of the same axis either way
    -- restarts the quiet timer; after crewHoverCallQuietS without one the call goes ONCE in the net direction of what
    -- was applied (net zero = no call), with the text. Dropped when the hold is handed back.
    local CALLCLIP = { h = { [1] = "cp_moving_up.ogg", [-1] = "cp_moving_down.ogg" }, y = { [1] = "cp_turning_right.ogg", [-1] = "cp_turning_left.ogg" },
                       s = { [1] = "cp_moving_right.ogg", [-1] = "cp_moving_left.ogg" } }   -- v1.44 s = sideways (Move Left / Right)
    local function stepClick(ax, dir, applied)
        H.calls = H.calls or {}
        local c = H.calls[ax]
        if not c then c = { pos = 0, neg = 0, applied = 0 }; H.calls[ax] = c end
        if dir > 0 then c.pos = c.pos + 1 else c.neg = c.neg + 1 end
        c.applied, c.t = c.applied + applied, ctx.now()
    end
    M.calls = function() return H.calls end
    local function callsFrame(t)
        if not H.calls then return end
        for _, ax in ipairs({ "h", "y", "s" }) do
            local c = H.calls[ax]
            if c and t - c.t >= num("crewHoverCallQuietS") then
                H.calls[ax] = nil
                local eps = 0.01
                local dir = c.applied > eps and 1 or (c.applied < -eps and -1 or 0)
                local txt
                if ax == "h" then
                    txt = dir ~= 0 and ("Copilot: moving " .. (dir > 0 and "up" or "down") .. " to " .. fmtH(H.hTarget)) or nil
                    log(string.format("step calls: height %d up, %d down = %+.1f m applied, target %.1f m - %s", c.pos, c.neg, c.applied, H.hTarget,
                        dir ~= 0 and ("call " .. CALLCLIP.h[dir]) or "net zero, no call"))
                elseif ax == "s" then
                    txt = dir ~= 0 and ("Copilot: moving " .. (dir > 0 and "right" or "left") .. " " .. fmtH(math.abs(c.applied))) or nil
                    log(string.format("step calls: sideways %d right, %d left = %+.1f m applied, point x %.1f z %.1f - %s", c.pos, c.neg, c.applied, H.px, H.pz,
                        dir ~= 0 and ("call " .. CALLCLIP.s[dir]) or "net zero, no call"))
                else
                    txt = dir ~= 0 and ("Copilot: turning " .. (dir > 0 and "right" or "left") .. " to heading " .. fmtHdg(H.hdgTarget)) or nil
                    log(string.format("step calls: heading %d right, %d left = %+.0f deg applied, target %.1f - %s", c.pos, c.neg, c.applied, H.hdgTarget,
                        dir ~= 0 and ("call " .. CALLCLIP.y[dir]) or "net zero, no call"))
                end
                if dir ~= 0 then voice(CALLCLIP[ax][dir]); say(txt, 4) end
            end
        end
        if not H.calls.h and not H.calls.y and not H.calls.s then H.calls = nil end
    end

    function M.frame()
        if not M.engaged then
            if Post then postFrame() end
            return
        end
        local t = ctx.now()
        local dt = t - (H.last or t)
        H.last = t
        if dt <= 0 then   -- paused: keep the last inputs
            for _, a in ipairs(AXES) do if H.sent[a.name] then send(a, H.sent[a.name]) end end
            return
        end
        if dt > GAP_S then   -- pause / alt-tab: restart the filters, move the probe clock on
            log(string.format("frame gap %.1f s - filters restarted", dt))
            for _, k in ipairs({ "pitch", "bank", "hdg" }) do
                H["p_" .. k], H["r_" .. k] = nil, nil
                if H.LV then H.LV["p_" .. k], H.LV["r_" .. k] = nil, nil end
            end
            if H.phase == "probe" then H.t0 = H.t0 + dt end
            dt = 0
        end
        local s, err = sample()
        if not s then
            H.lostAt = H.lostAt or t
            if t - H.lostAt >= 0.5 then
                stop(err == "blocked" and "this server now blocks own-aircraft data" or "I've lost our own-aircraft data")
            end
            return
        end
        H.lostAt = nil
        trace(t)
        -- rotor / engine failure (1 s)
        local nr, ng = gauge("nr"), gauge("n1")
        if (nr and nr < num("crewHoverExitNr")) or (ng and ng < num("crewHoverExitNg")) then
            H.lowAt = H.lowAt or t
            if t - H.lowAt >= 1.0 then
                stop((nr and nr < num("crewHoverExitNr")) and string.format("rotor rpm low (%d)", math.floor(nr + 0.5))
                    or string.format("engine NG low (%d rpm)", math.floor(ng + 0.5)))
                return
            end
        else
            H.lowAt = nil
        end
        if H.phase == "brake" then brakeWaitFrame(t); return end
        if H.phase == "probe" or H.phase == "restore" then probeFrame(t); return end
        callsFrame(t)
        brakeWatch(t)
        local why
        if H.mode == "level" then why = levelFrame(t, dt, s) else why = holdFrame(t, dt, s) end
        if why then stop(why) end
    end

    ------------------------------------------------------------
    -- wheel / menu: "toggle" (Control), "up", "down", "left", "right", "moveleft", "moveright" (v1.44), "follow"
    ------------------------------------------------------------
    -- "toggle" = Hover Control, "level" = Control - Level Flt: either one hands back whichever hold is on (Toni)
    function M.command(what)
        if what == "toggle" or what == "level" then
            if M.engaged then
                if H.phase == "probe" or H.phase == "restore" then M.restoreNow() end
                stop(nil)
            else M.engage(what == "level" and "level" or "hover") end
            return
        end
        if not M.engaged or H.phase ~= "hold" then
            say(M.engaged and "Copilot: wait, I'm still taking control" or "Copilot: I don't have control - use Hover Control first", 5)
            return
        end
        if H.mode == "level" then
            say("Copilot: Move and Turn are for the hover hold - I'm holding level flight", 5)
            return
        end
        if what == "up" or what == "down" then
            local step = num("crewHoverStepFt") * FT * (what == "up" and 1 or -1)
            local lo, hi = num("crewHoverMinTargetFt") * FT, num("crewHoverMaxTargetFt") * FT
            local want = H.hTarget + step
            if want < lo - 0.01 then
                -- v1.34: voiced at once with the text, every press (not part of the step-call debounce)
                local shown = fmtH(lo)
                voice(shown == "5 ft" and "cp_low_limit_5ft.ogg" or "cp_low_limit.ogg")
                say("Copilot: " .. shown .. " is as low as I go - you land it", 5); want = lo
            elseif want > hi + 0.01 then
                say("Copilot: " .. fmtH(hi) .. " is as high as I hover", 5); want = hi
            end
            local before = H.hTarget
            H.hTarget = clamp(want, lo, hi)
            stepClick("h", what == "up" and 1 or -1, H.hTarget - before)   -- v1.34: the call and its text come after the last click
        elseif what == "follow" then                   -- v1.43: Follow Viviane / Athos (toggle)
            if H.follow then followStop("Follow selected again") else followStart(ctx.now()) end
            return
        elseif what == "left" or what == "right" then
            if H.follow then followStop("Turn " .. what) end       -- v1.43: the pilot steers again
            local d = num("crewHoverStepDeg") * (what == "right" and 1 or -1)
            H.hdgTarget = (H.hdgTarget + d) % 360
            stepClick("y", d > 0 and 1 or -1, d)
        elseif what == "moveleft" or what == "moveright" then   -- v1.44 (Toni): the hover point moves sideways
            local d = num("crewHoverSideStepFt") * FT * (what == "moveright" and 1 or -1)
            local hr = H.hdgTarget * D2R                           -- right of the nose: (-sin, cos) in x north / z east
            local nx, nz = H.px - math.sin(hr) * d, H.pz + math.cos(hr) * d
            local s = sample()                                     -- v1.46: not while he is still catching up
            if s then
                local far = math.sqrt((nx - s.x) ^ 2 + (nz - s.z) ^ 2)
                if far > num("crewHoverMoveMaxM") then
                    say("Copilot: Wait for me to get stabilized first", 5)
                    log(string.format("move %s refused: the hover point would be %.1f m from the aircraft (limit %.1f m)",
                        what == "moveright" and "right" or "left", far, num("crewHoverMoveMaxM")))
                    return
                end
            end
            H.px, H.pz = nx, nz
            stepClick("s", d > 0 and 1 or -1, d)
            log(string.format("hover point moved %s %.1f m: x %.1f z %.1f", what == "moveright" and "right" or "left", math.abs(d), H.px, H.pz))
        else
            log("unknown command " .. tostring(what)); return
        end
        log(string.format("targets: height %.1f m, heading %.1f", H.hTarget, H.hdgTarget))
        setStatus()
    end

    function M.missionStart() stop("mission start", true); cLast = { hover = {}, level = {} }; trimmerBad = nil; Post, M.watching = nil, false end
    function M.missionStop() stop("mission stopped", true); Post, M.watching = nil, false end
    return M
end
