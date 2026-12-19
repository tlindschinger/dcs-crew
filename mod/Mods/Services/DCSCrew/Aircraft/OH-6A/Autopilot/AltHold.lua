----------------------------------------------------------------
-- Aircraft\OH-6A\Autopilot\AltHold.lua  v0.01 (DCSCrew 1.11)
-- "Copilot, take control" for the OH-6A Cayuse community mod: the copilot holds
-- the altitude you were at with small pitch-attitude changes on the cyclic and
-- keeps the wings level, and damps the yaw with small pedal inputs. The
-- collective and throttle stay yours: set cruise power with the collective,
-- then hand over (Toni's design, 25 Nov 2026: no collective). The speed changes
-- with the pitch; that's accepted.
-- Hooks/GUI environment.
--
-- Made from the Mosquito's Autopilot\AltHold.lua v0.18 (Edward's cut-down
-- DCS-FlightAssistant autopilot, MIT, (c) 2023 jmossr): the hotkey / menu / voice
-- flow ("I have control" / "You have control"), the 0.07 s sample time (last
-- inputs repeated in between) and the restart after a time gap (pause, alt-tab).
--
-- v1.12 - smoother control (Toni's first flight, 25 Nov 2026: "It needs
-- smoothing. It lets the nose drop, VSI goes to -1000, then it waits for an
-- altitude deviation before an abrupt pitch up"; dcs.log lines 5639-5710). The
-- v1.11 PDi loops are replaced by:
--   * outer loop: pitch target = pitch at engage + crewApAltKh * altitude error
--     (low-passed, tau crewApAltTauS) - crewApAltKv * vertical speed + a small,
--     slow integral (crewApAltKi, held within +-crewApAltIMaxDeg). The vertical-
--     speed term dominates: a 5 m/s sink raises the target 10 deg (clamped to
--     +-crewApPitchRangeDeg) before much height is lost. The target moves at most
--     crewApPitchTargetRate (1 deg/s).
--   * inner loops: cyclic = cyclic at engage + P on the pitch (bank) error - D on
--     the pitch (roll) rate + a small integral, within +-crewApPitchAuthority
--     (0.08) / +-crewApRollAuthority (0.05) of the cyclic at engage, moving at most
--     crewApPitchCyclicRate / crewApRollCyclicRate (0.04) per second. The rates
--     are the change of LoGetADIPitchBankYaw pitch / bank, low-passed (0.15 s).
--     The integrals stop while the output is at the authority limit; reaching the
--     limit is logged ("at the +0.080 authority limit").
--   * The cockpit cyclic pitch arg 214 shows MINUS the 2001 command (Toni's log:
--     command -0.161 -> arg 0.160, -0.233 -> 0.232, -0.439 -> 0.439; roll 215 and
--     pedals 213 have the command's sign). v1.11 started the cyclic from arg 214
--     as it was, so it commanded the opposite of the stick at engage (0.29 ->
--     -0.29 in arg terms): that jump, our own command, pitched it up to 20 deg
--     within a second and made it let go (engagements at 06:18:07 and 06:21:08).
--     crewApPitchArgSign = -1 fixes the start; the log warns if a cockpit axis
--     reads reversed against the command.
--   * Raw log lines every 1 s for the first 30 s after engaging, then every 5 s,
--     with the pitch rate, the pitch target and every loop term.
--   The gains are ASSUMED, tuned on the stand-in in test/oh6/autopilot_test.py,
--   which is retuned to the log: about 0.3 of cyclic gives about 20 deg of pitch
--   within a second, and the pitch drives the vertical speed hard (about 0.65 m/s
--   per deg).
--
-- v1.13 - faster, and the collective frozen (Toni's v1.12 flight,
-- dcs.log lines 2867-2943 and 2964-3067: "smooth but responding extremely slowly, not
-- holding altitude or changing attitude if I change collective. Maybe the copilot should
-- take the collective as well and just freeze it in place"). In that log the cyclic sat at
-- the +-0.08 / +-0.05 limits for minutes (run 1: 160 m+ lost after the collective went
-- down; run 2: a 1.2-2 m/s climb after it went up), and the steady response is about
-- 0.04 of cyclic per degree of pitch, 3-4 times the old Kp:
--   * Collective hold (crewApCollectiveHold, on): at engage the copilot freezes the
--     collective where the cockpit shows it (arg 210, COLLECTIVE_COCKPIT, 0..1,
--     mainpanel_init.lua l.32-36) and sends it every frame on crewApCollectiveCmd (2087)
--     as 2 * arg - 1 (ALL ASSUMED, AXES 8). Self-check in the first second: a small
--     probe (COLL_PROBE) must show on arg 210; if arg 210 goes to the mirror (1 - arg)
--     the sign is flipped once ("collective reversed?"); if it doesn't follow at all the
--     copilot carries on without the collective hold. The pilot moving his collective
--     (arg 210 more than COLL_TOL off for COLL_OVERRIDE_S) stops the hold; it is frozen
--     again at the new setting once that has been steady for COLL_STEADY_S ("New
--     collective setting, holding it", text only).
--   * Inner loops faster: pitch Kp 0.03 / Ki 0.008 / Kd 0.02 within +-0.20 at 0.10/s,
--     roll Kp 0.02 / Ki 0.004 / Kd 0.015 within +-0.12 at 0.10/s; the pitch target moves
--     2 deg/s. Feed-forward: crewApPitchFF (0.04 of cyclic per degree the target is away
--     from the engage pitch) goes straight onto the cyclic, so the integral only trims.
--     Outer-loop gains unchanged. Saved v1.12 default gains are moved to these once
--     (P.fixConfig in profile.lua); values changed by hand are kept.
--   * The stand-in in test/oh6/autopilot_test.py is retuned: about 0.04 of cyclic per
--     degree of steady pitch (the v1.12 log), plus a fast part that fades, so the v1.11
--     jump of 0.58 (not 0.3, as the v1.12 note above has it) still gives about 20 deg
--     within a second. Every gain is still ASSUMED.
--   * Raw log line: adds the FF term and "coll arg / sent".
--
-- v1.14 - the collective on the right axis (Toni's v1.13 log, dcs.log lines 5415-5560: every
-- engage logged "collective doesn't follow LoSetCommand 2087" and held nothing):
--   * crewApCollectiveCmd 2004, crewApCollectiveSign -1 (AXES 8, ASSUMED). The self-check tries
--     the commands in turn - crewApCollectiveCmd first, then 2004 (sign -1) / 2087 (sign 1),
--     whichever isn't it - and logs which one follows ("collective follows LoSetCommand 2004").
--     Saved v1.13 defaults (2087 / 1) are moved to 2004 / -1 once (P.fixConfig, apCollRev = 2).
--   * A wrong sign: an absolute axis can't be probed by a step alone, so the first probe
--     frame with a wrong sign sends the collective to its mirror (arg a -> 1 - a). The probe
--     now goes away from mid-travel (towards mid only within COLL_PROBE of the ends), so the
--     mirror always shows as arg 210 moving the wrong way, and the sign is flipped on the
--     first frame that shows it (0.5 % of travel); the log gives the frames and seconds the
--     mirror lasted. If arg 210 doesn't come back after the flip (further towards the
--     mirror, or not halfway back within COLL_BACK_S) nothing more is sent.
--   * No collective hold: the copilot keeps flying the altitude on pitch and the wings
--     level; the text says "Altitude hold is on pitch only" and so does the window status.
-- v1.35 - level-off on the collective (Toni, 16 Dec 2026, after the Gazelle's v1.34 log: engaged at 983 fpm
-- with the collective frozen at climb power, the pitch alone couldn't stop the climb). Until now the OH-6A
-- held the engage altitude and never moved the lever itself. Now, engaged climbing or sinking faster than
-- crewApCaptureFpm (200 fpm) with the collective hold on, the copilot levels off:
--   * the hold altitude follows us while he levels off (the pitch damps the VS, no altitude term);
--   * once the collective self-check is done (state "hold") he moves the lever: down to stop a climb, up to
--     stop a sink, rate = -crewApCaptureCollKv * VS within +-crewApCaptureCollRate arg 210/s, the move within
--     +-crewApCaptureCollAuthority of the engage setting; not up while the torque is above 95 % of
--     crewTorqueMaxPsi. At the authority limit the hold altitude stops following and the pitch's altitude
--     term takes the rest;
--   * level (|VS| < crewApCaptureDoneFpm for crewApCaptureLevelS) or after crewApCaptureMaxS: he holds the
--     altitude where he is and freezes the collective again at its new setting (logged). From there it's the
--     normal hold: collective frozen, cyclic only;
--   * pedal feed-forward with the yaw damper: crewApCollYawFF * the lever move (arg 210) on the pedals.
--     Toni: the OH-6A needs LEFT pedal for more collective (- on the 2003 command, + = right pedal, AXES 6),
--     so -0.6 (the size ASSUMED): lever down -> right pedal, lever up -> left pedal;
--   * the pilot moving his collective (the v1.13 rule) ends the level-off: his setting is frozen once steady,
--     the altitude held is where we are then. The hotkey / menu hands back as before.
--   Engaged level (or with the collective hold off, or crewApCaptureColl false) nothing changes.
--   NOT tested in DCS; every number is ASSUMED, tuned on the stand-in in test/oh6/autopilot_test.py.
-- Low-speed guard (like the Mosquito's): below crewApLowSpeedKt (45) the pitch
-- target is not raised above the present pitch (the nose doesn't come up further).
-- Yaw damper (Toni, 25 Nov 2026): PEDALS (2003) damp the yaw rate and hold the
-- sideslip near zero (beta as the copilot script's sideslip monitor works it out,
-- CREW_TEXT.SLIP.beta, from the velocity, the wind and the attitude), within
-- +-crewApYawAuthority (0.15) of the pedal position at engage and at most
-- crewApYawRateLimit (0.3) per second. Not a heading hold: the heading drifts
-- with wings level. The copilot script's sideslip calls are quiet while the
-- copilot has control (the profile sets mission flag 10703 = 1).
-- The throttle is never touched.
--
-- Gates: takes control only at crewApMinEngageKt (40) IAS or more, bank within
-- crewApMaxBankDeg (30) and pitch within crewApMaxPitchDeg (20). No height gates
-- (Toni, 25 Nov 2026: usable in low-level tactical flight and low over water); the
-- altitude held is the sim altitude above sea level at engage (LoGetSelfData
-- Position.y, as in the Mosquito), not the height above the ground. Lets go below
-- crewApLetGoKt (30), beyond those bank and pitch limits, as soon as a torque,
-- TOT, N1 or rotor limit (the crew-call limits, Crew\CrewCalls.lua settings,
-- manual p.11-12) is passed, when the cyclic
-- doesn't answer (crewApResponseCheck), and when the hook says the player left
-- the OH-6 or the mission stopped. When it lets go the last cyclic and pedal
-- inputs stay until the pilot moves them (DCS doesn't re-centre axes): said in
-- the text.
--
-- NOT tested in DCS. How the OH-6A EFM takes axis commands is ASSUMED (the list
-- under AXES), and every gain is a guess tuned only against the stand-in
-- helicopter in test/oh6/autopilot_test.py.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", engaged = false, VERSION = "0.01" }

    local MIN_SAMPLE_TIME = 0.07
    local MAX_SAMPLE_TIME = MIN_SAMPLE_TIME * 50
    local RATE_FILTER_TAU_S = 0.15       -- pitch / roll rate low-pass
    local RAW_FAST_S, RAW_FAST_FOR_S, RAW_SLOW_S = 1, 30, 5   -- raw log: every 1 s for 30 s, then every 5 s
    local KT, FT = 0.514444, 0.3048      -- -> m/s, m
    local FPM = FT / 60                  -- ft/min -> m/s
    -- v1.13: collective hold (AXES 8; every number here ASSUMED, not tested in DCS)
    local COLL_ARG = 210                 -- COLLECTIVE_COCKPIT, 0..1 (mainpanel_init.lua l.32-36)
    local COLL_CHECK_S = 1.0             -- self-check: arg 210 must follow within this time
    local COLL_PROBE, COLL_PROBE_S = 0.01, 0.5   -- probe: 1 % of travel (v1.14: away from mid) for the first 0.5 s
    local COLL_TOL, COLL_OVERRIDE_S = 0.03, 0.3  -- pilot moved it: arg 210 this far off for this long
    local COLL_STEADY_TOL, COLL_STEADY_S = 0.01, 1.0   -- re-freeze once steady within 0.01 for 1 s
    -- v1.14: the commands tried in turn (crewApCollectiveCmd / crewApCollectiveSign first), with
    -- the sign each one starts with (AXES 8; ASSUMED)
    local COLL_BACK_S = 0.3              -- after a sign flip arg 210 must be at least halfway back within this
    local COLL_CANDIDATES = { { cmd = 2004, sign = -1 }, { cmd = 2087, sign = 1 } }

    ------------------------------------------------------------
    -- Settings (config["OH-6A"], saved in DCSCrewConfig.lua). The gains are
    -- ASSUMED: tuned against the stand-in model only, not in DCS.
    ------------------------------------------------------------
    local DEFAULTS = {
        crewApMinEngageKt = 40, crewApLetGoKt = 30,     -- Toni's spec (no height gates)
        crewApMaxBankDeg = 30, crewApMaxPitchDeg = 20,
        crewApPitchRangeDeg = 8,          -- pitch target within +-8 deg of the pitch at engage
        crewApLowSpeedKt = 45,            -- below this the nose isn't raised further
        -- v1.12: outer loop, pitch target (deg, added to the pitch at engage) =
        --   AltKh * altitude error (m, low-passed AltTauS s) - AltKv * vertical speed (m/s)
        --   + integral of AltKi * altitude error (held within +-AltIMaxDeg), moving at
        --   most PitchTargetRate deg/s
        crewApAltKh = 0.3, crewApAltKv = 2.0, crewApAltKi = 0.005, crewApAltIMaxDeg = 2, crewApAltTauS = 1.5,
        crewApPitchTargetRate = 2.0,      -- v1.13: was 1.0
        -- inner loops: cyclic offset from the cyclic at engage (axis units) = FF (pitch only)
        --   + Kp * error (deg) - Kd * rate (deg/s) + integral of Ki * error, within +-Authority,
        --   moving at most CyclicRate per second. v1.13: faster (v1.12: pitch 0.012 /
        --   0.012 / 0.003, +-0.08, 0.04/s; roll 0.01 / 0.01 / 0.002, +-0.05, 0.04/s), and the
        --   feed-forward FF = PitchFF * (pitch target - pitch at engage, deg): Toni's v1.12 log
        --   has about 0.04 of cyclic per degree of steady pitch change (ASSUMED from that log)
        crewApPitchKp = 0.03, crewApPitchKd = 0.02, crewApPitchKi = 0.008,
        crewApPitchAuthority = 0.20, crewApPitchCyclicRate = 0.10, crewApPitchFF = 0.04,
        crewApRollKp = 0.02, crewApRollKd = 0.015, crewApRollKi = 0.004,
        crewApRollAuthority = 0.12, crewApRollCyclicRate = 0.10,
        -- v1.13: the copilot freezes the collective at engage (AXES 8, ASSUMED)
        crewApCollectiveHold = true, crewApCollectiveCmd = 2004, crewApCollectiveSign = -1,   -- v1.14 (v1.13: 2087 / 1)
        -- v1.35 level-off on the collective (see the header): engaged at |VS| > CaptureFpm; lever rate
        -- -CollKv * VS (arg 210/s per m/s) within +-CollRate, within +-CollAuthority of the engage setting;
        -- level = |VS| < DoneFpm for LevelS s (or MaxS s); pedal FF CollYawFF per arg 210 (- = left pedal
        -- for more collective, Toni; size ASSUMED). CaptureFpm 0 or CaptureColl false = v1.34 (hold the engage altitude)
        crewApCaptureFpm = 200, crewApCaptureDoneFpm = 50, crewApCaptureMaxS = 30, crewApCaptureLevelS = 2,
        crewApCaptureColl = true, crewApCaptureCollKv = 0.02, crewApCaptureCollRate = 0.05,
        crewApCaptureCollAuthority = 0.15, crewApCollYawFF = -0.6,
        -- yaw damper: pedal (axis units) = BetaP * beta + BetaI * integral(beta) - Damp * yaw rate
        -- (beta rad, + = air from the right; yaw rate rad/s, + = nose right), within
        -- +-YawAuthority of the pedals at engage, at most YawRateLimit per second
        crewApYawDamper = true,
        crewApYawBetaP = 0.5, crewApYawBetaI = 0.3, crewApYawDamp = 1.0,
        crewApYawAuthority = 0.15, crewApYawRateLimit = 0.3,
        -- AXES (ASSUMED, see below)
        crewApPitchCmd = 2001, crewApRollCmd = 2002, crewApYawCmd = 2003,
        crewApPitchSign = 1, crewApRollSign = 1, crewApYawSign = 1,
        -- cockpit arg -> command units (v1.12, Toni's log: arg 214 = -command)
        crewApPitchArgSign = -1, crewApRollArgSign = 1, crewApYawArgSign = 1,
        crewApSeedFromCockpit = true,     -- start the cyclic and pedals from where the cockpit shows them
        crewApResponseCheck = true,       -- let go if the cockpit cyclic / pedals don't follow
    }
    -- AXES - how the OH-6A EFM is assumed to take the commands (ALL ASSUMED):
    --  1. Export.LoSetCommand(cmd, value) from the hooks environment reaches the
    --     EFM DLL like a joystick axis does (ed_fm_set_command). A community EFM
    --     may only read its own commands (EFM_commands 3014-3107, command_defs.lua
    --     l.239-275, e.g. joystickUp/Down/Left/Right 3030-3033 for keyboard cyclic)
    --     and ignore these: then nothing moves, and the response check lets go
    --     with "the cyclic doesn't answer".
    --  2. Cyclic pitch = 2001 (iCommandPlanePitch), roll = 2002 (iCommandPlaneRoll),
    --     -1..1, positive = nose up / roll right, as in the Mosquito (DCS-
    --     FlightAssistant's convention). The manual's AXIS COMMANDS table (p.5)
    --     names "Pitch", "Roll", "Pedals", "Collective", "Throttle" - the standard
    --     DCS axis names; the mod's Input/joystick/default.lua (v1.14, l.402-405; URL in
    --     AXES 8) binds them to 2002 "Roll Cyclic", 2001 "Pitch Cyclic", 2003 "Pedals" and
    --     2004 "Collective" (the signs are still ASSUMED).
    --     If the EFM inverts one, set crewApPitchSign / crewApRollSign = -1.
    --  3. The cockpit shows the cyclic: arg 214 pitch, 215 roll, -1..1
    --     (mainpanel_init.lua l.20-30, CYCLIC_PITCH_COCKPIT / CYCLIC_ROLL_COCKPIT).
    --     They show the EFM's input in the same units as the command, but arg 214
    --     with the opposite sign (Toni's dcs.log of 25 Nov 2026, lines 5639-5710:
    --     command -0.161 -> arg 0.160, -0.242 -> 0.244, -0.439 -> 0.439; roll and
    --     pedals the same sign): crewApPitchArgSign = -1, crewApRollArgSign = 1,
    --     crewApYawArgSign = 1 (cockpit value * ArgSign * command Sign = command).
    --     Seen in one log only, so still ASSUMED. Used to start each axis where it
    --     is (no jump on engaging) and for the response check.
    --  4. The EFM's cyclic force trim (TRIMMING_METHOD, TRIM_FADE_TIME,
    --     EFM_Helper.lua l.19-22, 34-36, 52) may add a trim offset to the axis.
    --     ASSUMED: the integral terms soak it up; if the cockpit args include the
    --     trim, the first command can jump by the trim offset (then set
    --     crewApSeedFromCockpit = false to start from 0).
    --  5. The pilot's joystick sends its axis only when it moves; DCSCrew sends
    --     every hook frame, so while the copilot flies, the cyclic is the
    --     copilot's (and the pedals, within +-15 %, and the collective, AXES 8).
    --     The throttle (the OH-6A's own Keys.throttleAxis, default.lua l.406) is never
    --     sent. Let go with the hotkey / menu.
    --  6. Pedals = 2003 (iCommandPlaneRudder), -1..1, positive = RIGHT pedal (nose
    --     right), as the DCS rudder axis; whether the OH-6A EFM takes 2003 from
    --     Export at all is as unknown as for 2001/2002. Wrong sign: crewApYawSign = -1.
    --     The cockpit shows the pedals as arg 213 (mainpanel_init.lua l.20-30,
    --     PEDALS_COCKPIT), ASSUMED in the same units (seed and response check).
    --  7. Beta: Export.LoGetVectorVelocity minus LoGetVectorWindVelocity (world
    --     m/s, x north, y up, z east) in the body axes made from LoGetSelfData
    --     Heading (true, rad) and LoGetADIPitchBankYaw pitch / bank (bank ASSUMED
    --     + = right wing down); the yaw rate is the change of Heading. Same
    --     formula and sign as the copilot script's CREW_TEXT.SLIP.beta (+ = air
    --     from the right -> right pedal), but without its 60 kt cut-off.
    --  8. Collective (v1.14): crewApCollectiveCmd 2004 (iCommandPlaneThrustCommon: the
    --     OH-6A's Input/joystick/default.lua l.405 binds its "Collective" axis to it,
    --     https://raw.githubusercontent.com/zbenesch/DCS-OH6A-Mod/HEAD/Input/joystick/default.lua),
    --     -1..1, crewApCollectiveSign -1: the DCS thrust-axis convention is -1 = full power,
    --     +1 = idle, so the command sent is -(2 * arg - 1) (ASSUMED). Then 2087
    --     (iCommandHelicopterCollective, the standard DCS helicopter collective axis, sign 1 =
    --     up; the v1.13 default, which Toni's v1.13 log shows doesn't move it, dcs.log l.5415-5560)
    --     if 2004 doesn't follow (COLL_CANDIDATES; ASSUMED). The OH-6A's own keyboard
    --     collective commands are collectiveUp / collectiveDown 3028 / 3029,
    --     command_defs.lua l.254-255 (default.lua l.87-88). The cockpit shows the collective as arg 210 (COLLECTIVE_COCKPIT, 0..1,
    --     mainpanel_init.lua l.32-36); the command sent is sign * (2 * arg - 1). All of it
    --     ASSUMED for this EFM.
    --     The self-check (a 1 % probe in the first second) flips the sign once if arg 210
    --     heads for its mirror, tries the next command if arg 210 doesn't follow, and drops
    --     the collective hold if none does. If
    --     the EFM keeps the keyboard collective (3028 / 3029) separately from the axis, the
    --     pilot's keys may not show as "the pilot moved it" (ASSUMED that they do).
    --     The tolerances (COLL_* above) are ASSUMED too.
    local function cfg(k)
        local c = ctx.config
        local v = c and c[k]
        if v == nil then v = DEFAULTS[k] end
        return v
    end
    local function num(k) return tonumber(cfg(k)) or DEFAULTS[k] end
    M.DEFAULTS = DEFAULTS

    ------------------------------------------------------------
    -- Loop state (v1.12: replaces the v1.11 PDi controllers)
    ------------------------------------------------------------
    local function clamp(x, lo, hi) return math.max(lo, math.min(hi, x)) end
    local function toward(x, want, step) return math.max(x - step, math.min(x + step, want)) end
    local L = {}                         -- loop state: see resetLoops
    M.loops = function() return L end

    local lastSampleTime = 0
    local holdAlt, levelPitch            -- altitude and pitch at engage
    local seed = { pitch = 0, roll = 0, yaw = 0 }   -- cyclic / pedal positions at engage (or after a gap)
    local yaw = {}                       -- yaw damper state (filtered beta / rate, integral, output)
    local cmd = {}                       -- last commands sent (axis units)
    local resp = {}                      -- response check windows
    local guard = false                  -- low-speed guard active
    local coll = { state = "off" }       -- collective hold: off / check / hold / pilot (AXES 8)
    local cap                            -- v1.35: the level-off (nil when not levelling off)
    local lastRawLog, engagedAt = -1e9, 0

    local function E() return ctx.Export and ctx.Export() or nil end

    local function say(msg, sec)
        ctx.log("AltHold: " .. msg)
        if ctx.outText then pcall(ctx.outText, msg, sec or 6) end
    end
    M.say = say

    local function voice(file)
        if ctx.voice then pcall(ctx.voice, file) end
    end

    -- Settings > Metric/Imperial (this aircraft)
    local function metric() local c = ctx.config; return c and c.units == "metric" end
    local function group(n)
        local s = tostring(n):reverse():gsub("(%d%d%d)", "%1,"):reverse()
        return (s:gsub("^,", ""):gsub("^%-,", "-"))
    end
    local function round10(x) return math.floor(x / 10 + 0.5) * 10 end
    local function fmtAlt(m)
        if metric() then return group(round10(m)) .. " m" end
        return group(round10(m / FT)) .. " ft"
    end
    local function fmtOff(m)
        if metric() then return string.format("%+d m", math.floor(m + 0.5)) end
        return string.format("%+d ft", round10(m / FT))
    end
    local function fmtSpd(kt)
        if metric() then return string.format("%d km/h", math.floor(kt * 1.852 + 0.5)) end
        return string.format("%d kt", math.floor(kt + 0.5))
    end

    local function exportNum(name)
        local ex = E()
        local f = ex and ex[name]
        if not f then return nil end
        local ok, v = pcall(f)
        v = ok and tonumber(v) or nil
        if v and v == v then return v end
        return nil
    end

    local function arg(n)
        if not ctx.argument then return nil end
        local ok, v = pcall(ctx.argument, n)
        if ok and type(v) == "number" and v == v then return v end
        return nil
    end
    -- cockpit cyclic / pedal position in command units (ASSUMED, AXES 3 and 6)
    local function cockpitAxes()
        local p, r, y = arg(214), arg(215), arg(213)
        return { pitch = p and p * num("crewApPitchArgSign") * num("crewApPitchSign"),
                 roll = r and r * num("crewApRollArgSign") * num("crewApRollSign"),
                 yaw = y and y * num("crewApYawArgSign") * num("crewApYawSign") }
    end
    local AXIS_ARG = { pitch = 214, roll = 215, yaw = 213 }
    local AXIS_CMD = { pitch = "crewApPitchCmd", roll = "crewApRollCmd", yaw = "crewApYawCmd" }
    local AXIS_NAME = { pitch = "cyclic", roll = "cyclic", yaw = "pedals" }
    local function yawOn() return cfg("crewApYawDamper") ~= false end
    local function collOn() return coll.state ~= "off" end
    -- v1.14: crewApCollectiveCmd with crewApCollectiveSign, then the other candidates
    local function collCandidates()
        local first = num("crewApCollectiveCmd")
        local list = { { cmd = first, sign = num("crewApCollectiveSign") } }
        for _, c in ipairs(COLL_CANDIDATES) do
            if c.cmd ~= first then list[#list + 1] = { cmd = c.cmd, sign = c.sign } end
        end
        return list
    end
    local function collCommand(v) return (coll.sign or num("crewApCollectiveSign")) * (coll.flip or 1) * (2 * v - 1) end
    local function collSend(ex, v)
        coll.lastWant = v
        if ex and ex.LoSetCommand then pcall(ex.LoSetCommand, coll.cmd, collCommand(v)) end
    end
    -- v1.14: (re)start the self-check on candidate i; the probe goes away from mid-travel
    -- (towards mid only within COLL_PROBE of the ends), so its mirror (1 - target) is always
    -- on the other side of mid and a wrong sign shows as arg 210 moving the wrong way
    local function collTry(i, t)
        local c = coll.cands[i]
        coll.ci, coll.cmd, coll.sign, coll.flip = i, c.cmd, c.sign, 1
        coll.start, coll.followed, coll.firstSent, coll.frames, coll.flipA = t, nil, nil, 0, nil
        local h = coll.hold
        local dir = (h >= 0.5) and 1 or -1
        if h + dir * COLL_PROBE > 1 or h + dir * COLL_PROBE < 0 then dir = -dir end
        coll.probe = dir * COLL_PROBE
    end

    local function vec(name)
        local ex = E()
        local f = ex and ex[name]
        if not f then return nil end
        local ok, v = pcall(f)
        if ok and type(v) == "table" and tonumber(v.x) and tonumber(v.y) and tonumber(v.z) then return v end
        return nil
    end
    -- sideslip (rad, + = air from the right), the copilot script's formula (AXES 7)
    local function betaOf(hdg, pitch, bank)
        local vg = vec("LoGetVectorVelocity")
        if not (vg and hdg) then return nil end
        local w = vec("LoGetVectorWindVelocity") or { x = 0, y = 0, z = 0 }
        local va = { x = vg.x - w.x, y = vg.y - w.y, z = vg.z - w.z }
        local ch, sh, cp, sp, cb, sb = math.cos(hdg), math.sin(hdg), math.cos(pitch), math.sin(pitch), math.cos(bank), math.sin(bank)
        local f = { x = cp * ch, y = sp, z = cp * sh }
        local u0 = { x = -sp * ch, y = cp, z = -sp * sh }
        local r0 = { x = -sh, y = 0, z = ch }
        local r = { x = cb * r0.x - sb * u0.x, y = cb * r0.y - sb * u0.y, z = cb * r0.z - sb * u0.z }
        local u = { x = cb * u0.x + sb * r0.x, y = cb * u0.y + sb * r0.y, z = cb * u0.z + sb * r0.z }
        local vf = va.x * f.x + va.y * f.y + va.z * f.z
        local vu = va.x * u.x + va.y * u.y + va.z * u.z
        local vr = va.x * r.x + va.y * r.y + va.z * r.z
        local denom = math.sqrt(vf * vf + vu * vu)
        if denom < 0.1 then return 0 end
        return math.atan2(vr, denom)
    end
    M.betaOf = betaOf

    local function gauge(name)
        if not ctx.gauge then return nil end
        local ok, v = pcall(ctx.gauge, name)
        if ok and type(v) == "number" and v == v then return v end
        return nil
    end

    local function read()
        local ex = E()
        if not (ex and ex.LoGetSelfData and ex.LoGetADIPitchBankYaw) then return nil end
        local ok, self = pcall(ex.LoGetSelfData)
        if not ok or type(self) ~= "table" or not self.Position then return nil end
        local okA, pitch, bank = pcall(ex.LoGetADIPitchBankYaw)
        if not okA or not pitch or not bank then return nil end
        local hdg = tonumber(self.Heading)
        return { alt = self.Position.y, pitch = pitch, bank = bank, hdg = hdg, beta = betaOf(hdg, pitch, bank),
                 ias = exportNum("LoGetIndicatedAirSpeed"),
                 vs = exportNum("LoGetVerticalVelocity"),
                 torque = gauge("torque"), tot = gauge("tot"), n1 = gauge("n1"), nr = gauge("nr") }
    end
    M.read = read

    -- the crew-call limits (CrewCalls settings, manual p.11-12): the first one passed, or nil
    local function limitOver(s)
        local function lim(key, dflt) return tonumber(cfg(key)) or dflt end
        local tq, tot, n1 = lim("crewTorqueMaxPsi", 80.3), lim("crewTotMaxC", 749), lim("crewN1MaxPct", 104)
        local hi, lo = lim("crewRotorHighRpm", 514), lim("crewRotorLowRpm", 465)
        if s.torque and s.torque > tq then return string.format("torque %.1f psi, over %g", s.torque, tq) end
        if s.tot and s.tot > tot then return string.format("TOT %d C, over %g", math.floor(s.tot + 0.5), tot) end
        if s.n1 and s.n1 > n1 then return string.format("N1 %.1f %%, over %g", s.n1, n1) end
        if s.nr and s.nr > hi then return string.format("rotor %d rpm, over %g", math.floor(s.nr + 0.5), hi) end
        if s.nr and s.nr < lo then return string.format("rotor %d rpm, under %g", math.floor(s.nr + 0.5), lo) end
        return nil
    end

    -- at engage: everything from the present state (the cyclic offsets start at 0)
    local function resetLoops(s0)
        L = { altF = s0 and s0.alt or holdAlt, altI = 0, target = levelPitch or 0, cA = 0,   -- cA: the lever's level-off move (arg 210)
              up = 0, ip = 0, ur = 0, ir = 0, terms = {}, sat = {}, warned = {} }
        lastSampleTime = 0
        yaw = {}
        resp = {}
    end
    -- after a time gap (pause, alt-tab): keep the offsets, integrals and target,
    -- restart only what needs a previous sample (rates, yaw rate)
    local function restartAfterGap()
        L.lastPitch, L.lastBank, L.q, L.p = nil, nil, nil, nil
        yaw.hdg = nil
        resp = {}
    end

    -- why the copilot won't take control now (and the clip for it, v1.15), or nil.
    -- v1.16: the too-slow clip says "Get me above 40 knots first", so it plays only in
    -- knots (not metric) with crewApMinEngageKt 40; otherwise the text alone.
    local function refuseReason(s)
        if not s then return "can't take control - no flight data (are you in the OH-6?)" end
        if math.abs(s.bank) > math.rad(num("crewApMaxBankDeg")) or math.abs(s.pitch) > math.rad(num("crewApMaxPitchDeg")) then
            return "level it out a bit first - then I'll take it", "cp_level_first.ogg"
        end
        if not s.ias or s.ias < num("crewApMinEngageKt") * KT then
            local clip = (not metric() and num("crewApMinEngageKt") == 40) and "cp_too_slow.ogg" or nil
            return "too slow for me to hold it - " .. fmtSpd(num("crewApMinEngageKt")) .. " or more, then I'll take it", clip
        end
        local lim = limitOver(s)
        if lim then return "not with the " .. lim end
        return nil
    end

    function M.engage()
        if M.engaged then return true end
        local s = read()
        local why, clip = refuseReason(s)
        if why then
            if clip then voice(clip) end      -- "level it out" (v1.15) and "too slow" in kt at 40 (v1.16)
            say("Copilot: " .. why, 6); return false
        end
        holdAlt, levelPitch = s.alt, s.pitch
        cmd, guard = {}, false
        seed = { pitch = 0, roll = 0, yaw = 0 }
        if cfg("crewApSeedFromCockpit") ~= false then
            local a = cockpitAxes()
            seed.pitch, seed.roll, seed.yaw = a.pitch or 0, a.roll or 0, a.yaw or 0
        end
        resetLoops(s)
        engagedAt, lastRawLog = ctx.now(), -1e9
        -- v1.13: freeze the collective where it is (AXES 8)
        coll = { state = "off" }
        if cfg("crewApCollectiveHold") ~= false then
            local c = arg(COLL_ARG)
            if c then
                coll = { state = "check", hold = clamp(c, 0, 1), cands = collCandidates() }
                collTry(1, engagedAt)
            else
                ctx.log("AltHold: no cockpit collective (arg 210) - no collective hold")
            end
        end
        -- v1.35: engaged climbing / sinking: level off, the collective helping (only with the collective hold)
        cap = nil
        local capF = num("crewApCaptureFpm")
        if capF > 0 and s.vs and math.abs(s.vs) > capF * FPM and collOn() and cfg("crewApCaptureColl") ~= false then
            cap = { t0 = engagedAt, sgn = s.vs > 0 and 1 or -1, alt0 = holdAlt }
            ctx.log(string.format("AltHold: level-off - engaged %s at %d fpm (> %g): the collective moves for the level-off only"
                .. " (%s, at most %.3f arg 210/s, within %.2f of arg 210 %.3f), pedal feed-forward %+.2f per arg, then frozen again;"
                .. " the altitude held is where the VS stays near zero", s.vs > 0 and "climbing" or "sinking",
                math.floor(math.abs(s.vs) / FPM + 0.5), capF, s.vs > 0 and "lowering it" or "raising it",
                math.abs(num("crewApCaptureCollRate")), math.abs(num("crewApCaptureCollAuthority")), coll.hold, num("crewApCollYawFF")))
        end
        M.engaged = true
        M.status = cap and "levelling off on the collective, wings level" or ("holding " .. fmtAlt(holdAlt) .. ", wings level")
        ctx.log(string.format("AltHold: engaged at %.0f m, pitch %.1f deg, bank %.1f deg, %.0f kt, torque %s;"
            .. " cyclic starts at pitch %.2f roll %.2f, pedals %.2f (commands %d/%d/%s); collective %s; beta %s",
            holdAlt, math.deg(s.pitch), math.deg(s.bank), (s.ias or 0) / KT,
            s.torque and string.format("%.1f psi", s.torque) or "not read",
            seed.pitch, seed.roll, seed.yaw, num("crewApPitchCmd"), num("crewApRollCmd"),
            yawOn() and tostring(num("crewApYawCmd")) or "yaw damper off",
            collOn() and string.format("frozen at arg 210 %.3f (command %d, sign %g%s)", coll.hold, coll.cmd, coll.sign,
                coll.cands[2] and string.format(", then %d if it doesn't follow", coll.cands[2].cmd) or "") or "not held",
            s.beta and string.format("%.1f deg", math.deg(s.beta)) or "not read"))
        voice("cp_i_have_control.ogg")
        -- v1.15: the throttle isn't named (the governor keeps the rotor rpm)
        if cap then
            say("Copilot: I have control - levelling off, using the collective, then freezing it; wings level, "
                .. (yawOn() and "damping the yaw." or "pedals are yours."), 8)
        elseif collOn() and yawOn() then
            say("Copilot: I have control - holding " .. fmtAlt(holdAlt) .. ", wings level, collective frozen, damping the yaw.", 8)
        elseif collOn() then
            say("Copilot: I have control - holding " .. fmtAlt(holdAlt) .. ", wings level, collective frozen."
                .. " Pedals are yours.", 8)
        elseif yawOn() then
            say("Copilot: I have control - holding " .. fmtAlt(holdAlt) .. ", wings level, damping the yaw on the pedals."
                .. " Collective is yours.", 8)
        else
            say("Copilot: I have control - holding " .. fmtAlt(holdAlt) .. ", wings level. Collective and pedals are yours.", 8)
        end
        return true
    end

    function M.disengage(why)
        if not M.engaged then return false end
        M.engaged = false
        M.status = ""
        cap = nil
        -- all axes are released: nothing more is sent (the last inputs stay, DCS doesn't re-centre)
        local held = coll.state == "hold" or coll.state == "check"
        coll.state = "off"
        voice("cp_you_have_control.ogg")
        local stay
        if cmd.yaw and held then stay = ". The cyclic, collective and pedals stay where I left them until you move them."
        elseif cmd.yaw then stay = ". The cyclic and pedals stay where I left them until you move them."
        elseif held then stay = ". The cyclic and collective stay where I left them until you move them."
        else stay = ". The cyclic stays where I left it until you move the stick." end
        say("Copilot: you have control" .. (why and (" - " .. why) or "") .. stay, 10)
        return true
    end

    function M.toggle()
        if M.engaged then return M.disengage() else return M.engage() end
    end

    local function send()
        local ex = E()
        if not (ex and ex.LoSetCommand) or not cmd.pitch then return end
        pcall(ex.LoSetCommand, num("crewApPitchCmd"), cmd.pitch * num("crewApPitchSign"))
        pcall(ex.LoSetCommand, num("crewApRollCmd"), cmd.roll * num("crewApRollSign"))
        if cmd.yaw then pcall(ex.LoSetCommand, num("crewApYawCmd"), cmd.yaw * num("crewApYawSign")) end
    end

    -- yaw damper step: pedal offset from the pedals at engage (AXES 6 / 7)
    local function damp(s, dt)
        if not (yawOn() and s.beta and s.hdg) then return end
        local rate = 0
        if yaw.hdg then
            local d = s.hdg - yaw.hdg
            if d > math.pi then d = d - 2 * math.pi elseif d < -math.pi then d = d + 2 * math.pi end
            rate = d / dt
        end
        yaw.hdg = s.hdg
        yaw.beta = yaw.beta and (yaw.beta + dt / (0.5 + dt) * (s.beta - yaw.beta)) or s.beta
        yaw.rate = yaw.rate and (yaw.rate + dt / (0.3 + dt) * (rate - yaw.rate)) or rate
        local auth = math.abs(num("crewApYawAuthority"))
        local out = yaw.out or 0
        local integ = (yaw.integ or 0) + num("crewApYawBetaI") * yaw.beta * dt
        integ = math.max(-auth, math.min(auth, integ))
        local raw = num("crewApYawBetaP") * yaw.beta + integ - num("crewApYawDamp") * yaw.rate
        -- anti-windup: don't let the integral run on into a saturated output
        if (raw > auth and integ > (yaw.integ or 0)) or (raw < -auth and integ < (yaw.integ or 0)) then
            integ = yaw.integ or 0
            raw = num("crewApYawBetaP") * yaw.beta + integ - num("crewApYawDamp") * yaw.rate
        end
        yaw.integ = integ
        raw = math.max(-auth, math.min(auth, raw))
        local step = math.abs(num("crewApYawRateLimit")) * dt
        out = math.max(out - step, math.min(out + step, raw))
        yaw.out = out
        -- v1.35: + the torque-reaction feed-forward for the copilot's level-off lever move (0 otherwise)
        L.ffY = num("crewApCollYawFF") * (L.cA or 0)
        cmd.yaw = math.max(-1, math.min(1, seed.yaw + out + L.ffY))
    end
    M.yawState = function() return yaw end
    M.lastCommands = function() return cmd end

    -- v1.13: the collective hold, every hook frame (AXES 8). Sends
    -- sign * flip * (2 * value - 1) on the command being tried (v1.14: a candidate list,
    -- crewApCollectiveCmd first) while checking or holding.
    local function collFrame(t)
        if coll.state == "off" then return end
        local a = arg(COLL_ARG)
        local ex = E()
        if coll.state == "check" then
            local age = t - coll.start
            local target = coll.hold + coll.probe
            local want = coll.hold + ((age < COLL_PROBE_S) and coll.probe or 0)
            if a and coll.firstSent then
                if math.abs(a - target) <= 0.25 * COLL_PROBE then coll.followed = true end
                -- our command reached the EFM with the wrong sign: arg 210 heads for the mirror
                -- (1 - target), the wrong way from where it was (or past the probe, near the ends)
                local mirror = 1 - target
                local dirM = (mirror >= coll.hold) and 1 or -1
                local wrong
                if dirM * coll.probe < 0 then wrong = (a - coll.hold) * dirM > 0.5 * COLL_PROBE
                else wrong = (a - target) * dirM > 0.5 * COLL_PROBE end
                -- after the flip: arg 210 must come back - not further towards the mirror, and at least
                -- halfway back to the probe within COLL_BACK_S
                local again = coll.flipA and ((a - coll.flipA) * dirM > 0.5 * COLL_PROBE
                    or (t - coll.flipT >= COLL_BACK_S and math.abs(a - target) > 0.5 * math.abs(coll.flipA - target)))
                if coll.flipA and math.abs(a - target) <= 0.5 * math.abs(coll.flipA - target) then coll.flipA = nil end
                if wrong and coll.flip == 1 then
                    local signWas = coll.sign
                    ctx.log(string.format("AltHold: collective reversed? arg 210 reads %.3f for my %.3f on LoSetCommand %d"
                        .. " (command %.3f; the mirror is %.3f) - a mirror jump for %d frame(s), %.2f s; flipping the"
                        .. " collective sign for this engagement%s", a, target, coll.cmd, signWas * (2 * target - 1), mirror,
                        coll.frames, t - coll.firstSent,
                        coll.ci == 1 and string.format("; set crewApCollectiveSign = %d", -signWas) or ""))
                    coll.flip = -1
                    coll.flipA, coll.flipT = a, t
                    coll.start, coll.followed, coll.frames = t, nil, 0
                    age = 0
                    want = target
                elseif again then
                    -- it doesn't come back with the sign flipped either (the pilot moving it?): stop sending at once
                    ctx.log(string.format("AltHold: collective doesn't come back: arg 210 reads %.3f for my %.3f on"
                        .. " LoSetCommand %d with the sign flipped (%.3f when I flipped it) - the pilot moving it?"
                        .. " Not sending the collective any more", a, target, coll.cmd, coll.flipA))
                    say("Copilot: I can't hold the collective - it's yours. Altitude hold is on pitch only.", 6)
                    coll.state, coll.dropped = "off", true
                    return
                end
            end
            if age >= COLL_CHECK_S then
                if not coll.followed then
                    ctx.log(string.format("AltHold: collective doesn't follow LoSetCommand %d (arg 210 %s, my probe to"
                        .. " %.3f)%s", coll.cmd, a and string.format("%.3f", a) or "not read", target,
                        coll.cands[coll.ci + 1] and string.format(" - trying LoSetCommand %d", coll.cands[coll.ci + 1].cmd)
                            or " - carrying on without the collective hold (altitude hold on pitch only)"))
                    if coll.cands[coll.ci + 1] then
                        collTry(coll.ci + 1, t)
                        collSend(ex, coll.hold + coll.probe)
                        coll.firstSent, coll.frames = t, 1
                        return
                    end
                    say("Copilot: I can't hold the collective - it's yours. Altitude hold is on pitch only.", 6)
                    coll.state, coll.dropped = "off", true
                    return
                end
                coll.state = "hold"
                ctx.log(string.format("AltHold: collective follows LoSetCommand %d (sign %d)%s; holding arg 210 %.3f"
                    .. " (command %.3f)", coll.cmd, coll.sign * coll.flip,
                    coll.ci > 1 and string.format(" - not %d; set crewApCollectiveCmd = %d, crewApCollectiveSign = %d",
                        coll.cands[1].cmd, coll.cmd, coll.sign * coll.flip) or "",
                    coll.hold, collCommand(coll.hold)))
                want = coll.hold
            end
            collSend(ex, want)
            coll.firstSent = coll.firstSent or t
            coll.frames = (coll.frames or 0) + 1
            return
        end
        if coll.state == "hold" then
            if a and math.abs(a - coll.hold) > COLL_TOL then
                coll.over = coll.over or t
                if t - coll.over >= COLL_OVERRIDE_S then
                    coll.state, coll.over = "pilot", nil
                    coll.ref, coll.since = a, t
                    ctx.log(string.format("AltHold: the pilot moved the collective (arg 210 %.3f, I held %.3f) -"
                        .. " not sending it until it is steady", a, coll.hold))
                    return
                end
            else
                coll.over = nil
            end
            collSend(ex, coll.hold)
            return
        end
        -- "pilot": nothing sent; freeze again once it has been steady
        if not a then return end
        if math.abs(a - coll.ref) > COLL_STEADY_TOL then coll.ref, coll.since = a, t; return end
        if t - coll.since >= COLL_STEADY_S then
            coll.state, coll.hold = "hold", clamp(a, 0, 1)
            ctx.log(string.format("AltHold: new collective setting, holding arg 210 %.3f (command %.3f)", coll.hold,
                collCommand(coll.hold)))
            say("Copilot: New collective setting, holding it.", 5)
            collSend(ex, coll.hold)
        end
    end
    M.collective = function() return coll end

    -- one inner loop: offset from the cyclic at engage; returns the new offset
    -- and logs reaching the authority limit (once until it is well clear again)
    local function inner(axis, err, rate, dt, kp, kd, ki, auth, slew, ff)
        local iKey, uKey = axis == "pitch" and "ip" or "ir", axis == "pitch" and "up" or "ur"
        local P, D, F = kp * err, -kd * rate, ff or 0
        local raw = F + P + D + L[iKey]
        if math.abs(raw) < auth then   -- integrate only while not at the limit
            L[iKey] = clamp(L[iKey] + ki * err * dt, -auth, auth)
            raw = F + P + D + L[iKey]
        end
        local want = clamp(raw, -auth, auth)
        L[uKey] = toward(L[uKey], want, slew * dt)
        L.terms[axis] = { F = F, P = P, D = D, I = L[iKey], want = raw }
        local at = math.abs(raw) >= auth
        if at and not L.sat[axis] then
            L.sat[axis] = true
            ctx.log(string.format("AltHold: cyclic %s at the %+.3f authority limit (wants %+.3f: FF %+.3f P %+.3f D %+.3f I %+.3f)",
                axis, raw > 0 and auth or -auth, raw, F, P, D, L[iKey]))
        elseif L.sat[axis] and math.abs(raw) < 0.8 * auth then
            L.sat[axis] = nil
        end
        return L[uKey]
    end

    -- v1.35: the level-off (see the header); the lever moves coll.hold (state "hold" only)
    local function levelOff(s, vs, t, dt)
        local c = cap
        local small = math.abs(vs) < num("crewApCaptureDoneFpm") * FPM
        if small then c.lvl = c.lvl or t else c.lvl = nil end
        local done = c.lvl ~= nil and t - c.lvl >= num("crewApCaptureLevelS")
        local timeUp = t - c.t0 > num("crewApCaptureMaxS")
        local pilot = coll.state == "pilot" or coll.state == "off"
        L.cRate = 0
        if not (done or timeUp or pilot) then
            if coll.state == "hold" then
                c.h0 = c.h0 or (coll.hold - L.cA)
                local rmax = math.abs(num("crewApCaptureCollRate"))
                local rate = clamp(-num("crewApCaptureCollKv") * vs, -rmax, rmax)
                local tqMax = 0.95 * (tonumber(cfg("crewTorqueMaxPsi")) or 80.3)
                if rate > 0 and s.torque and s.torque > tqMax then
                    rate = 0
                    if not c.tqLogged then
                        c.tqLogged = true
                        ctx.log(string.format("AltHold: level-off: torque %.1f psi (over %.1f) - not raising the collective", s.torque, tqMax))
                    end
                end
                local auth = math.abs(num("crewApCaptureCollAuthority"))
                local was = L.cA
                L.cA = clamp(L.cA + rate * dt, -auth, auth)
                local h = clamp(c.h0 + L.cA, 0, 1)
                L.cA = h - c.h0
                coll.hold = h
                L.cRate = (L.cA - was) / dt
                if math.abs(L.cA) >= auth - 1e-9 and math.abs(was) < auth - 1e-9 and not c.lim then
                    c.lim = s.alt   -- the lever can't do more: the pitch's altitude term takes the rest from here
                    ctx.log(string.format("AltHold: level-off: the collective at its limit (%+.3f of arg 210 from the engage setting),"
                        .. " VS %d fpm - the pitch takes the rest, back to %.1f m", L.cA, math.floor(vs / FPM + 0.5), s.alt))
                end
            end
            if not c.lim then holdAlt, L.altF = s.alt, s.alt end
            return
        end
        holdAlt, L.altF, L.altI, cap = s.alt, s.alt, 0, nil
        ctx.log(string.format("AltHold: levelled off after %.1f s at %.1f m (%+.1f m from the engage altitude), VS %d fpm%s - holding it",
            t - c.t0, s.alt, s.alt - c.alt0, math.floor(vs / FPM + 0.5),
            pilot and " (the pilot moved the collective)" or (done and "" or " (level-off time limit)")))
        if coll.state == "hold" then
            ctx.log(string.format("AltHold: collective frozen again at arg 210 %.3f (command %.3f), %+.3f from the engage setting;"
                .. " pedal feed-forward %+.3f - cyclic only from here", coll.hold, collCommand(coll.hold), L.cA, L.ffY or 0))
            say("Copilot: levelled off, holding " .. fmtAlt(holdAlt) .. ", collective frozen.", 5)
        else
            say("Copilot: levelled off, holding " .. fmtAlt(holdAlt) .. ".", 5)
        end
    end
    M.levelOff = function() return cap end

    local function fly(s, dt, t)
        -- outer loop: altitude and vertical speed -> pitch target
        L.altF = L.altF + dt / (num("crewApAltTauS") + dt) * (s.alt - L.altF)
        local vs = s.vs
        if not vs then vs = L.lastAlt and (s.alt - L.lastAlt) / dt or 0 end
        L.lastAlt = s.alt
        if cap then levelOff(s, vs, t or ctx.now(), dt) end
        local err = holdAlt - L.altF
        guard = s.ias ~= nil and s.ias < num("crewApLowSpeedKt") * KT
        local range = num("crewApPitchRangeDeg")
        local hT, vT = num("crewApAltKh") * err, -num("crewApAltKv") * vs
        local raw = hT + vT + L.altI
        if not guard and math.abs(raw) < range then
            local imax = math.abs(num("crewApAltIMaxDeg"))
            L.altI = clamp(L.altI + num("crewApAltKi") * err * dt, -imax, imax)
            raw = hT + vT + L.altI
        end
        local want = levelPitch + math.rad(clamp(raw, -range, range))
        if guard then want = math.min(want, s.pitch) end   -- slow: the nose doesn't come up further
        L.target = toward(L.target, want, math.rad(num("crewApPitchTargetRate")) * dt)
        L.terms.alt = { h = hT, v = vT, i = L.altI, vs = vs }
        -- rates: change of the attitude, low-passed
        local a = dt / (RATE_FILTER_TAU_S + dt)
        if L.lastPitch then
            L.q = (L.q or 0) + a * ((s.pitch - L.lastPitch) / dt - (L.q or 0))
            L.p = (L.p or 0) + a * ((s.bank - L.lastBank) / dt - (L.p or 0))
        end
        L.lastPitch, L.lastBank = s.pitch, s.bank
        -- inner loops: pitch error -> cyclic pitch, bank -> 0 -> cyclic roll
        -- v1.13: feed-forward, the cyclic the target change needs (the integral only trims)
        local ff = num("crewApPitchFF") * math.deg(L.target - levelPitch)
        local up = inner("pitch", math.deg(L.target - s.pitch), math.deg(L.q or 0), dt, num("crewApPitchKp"),
            num("crewApPitchKd"), num("crewApPitchKi"), math.abs(num("crewApPitchAuthority")), math.abs(num("crewApPitchCyclicRate")), ff)
        local ur = inner("roll", -math.deg(s.bank), math.deg(L.p or 0), dt, num("crewApRollKp"),
            num("crewApRollKd"), num("crewApRollKi"), math.abs(num("crewApRollAuthority")), math.abs(num("crewApRollCyclicRate")))
        cmd.pitch = clamp(seed.pitch + up, -1, 1)
        cmd.roll = clamp(seed.roll + ur, -1, 1)
        damp(s, dt)
        send()
    end

    -- the cockpit cyclic / pedals should follow the commands (AXES 1 / 3 / 6):
    -- over each 4 s window, an axis whose command spans 0.04 or more while its
    -- cockpit position spans less than 0.004 doesn't answer (ASSUMED thresholds;
    -- v1.12: was 0.1 / 0.01, smaller now the cyclic has +-0.08 / +-0.05).
    -- Also logs once per engagement when an axis reads reversed (AXES 3).
    local function responseCheck(t)
        if cfg("crewApResponseCheck") == false then return nil end
        local a = cockpitAxes()
        for _, k in ipairs({ "pitch", "roll", "yaw" }) do
            if a[k] and cmd[k] and not L.warned[k] and t - engagedAt >= 0.5 and math.abs(cmd[k]) >= 0.05
                and math.abs(a[k] + cmd[k]) < 0.2 * math.abs(cmd[k]) then
                L.warned[k] = true
                ctx.log(string.format("AltHold: the cockpit %s %s (arg %d) reads %.3f for my command %.3f - reversed?"
                    .. " Check crewAp%sArgSign", AXIS_NAME[k], k, AXIS_ARG[k], a[k], cmd[k], k == "pitch" and "Pitch"
                    or (k == "roll" and "Roll" or "Yaw")))
            end
        end
        for _, k in ipairs({ "pitch", "roll", "yaw" }) do
            local w = resp[k]
            if a[k] and cmd[k] then
                if not w then
                    resp[k] = { t = t, cmin = cmd[k], cmax = cmd[k], amin = a[k], amax = a[k] }
                else
                    w.cmin, w.cmax = math.min(w.cmin, cmd[k]), math.max(w.cmax, cmd[k])
                    w.amin, w.amax = math.min(w.amin, a[k]), math.max(w.amax, a[k])
                    if t - w.t >= 4 then
                        resp[k] = nil
                        if w.cmax - w.cmin >= 0.04 and w.amax - w.amin < 0.004 then return k end
                    end
                end
            end
        end
        return nil
    end

    -- every hook frame
    function M.frame()
        if not M.engaged then return end
        local s = read()
        if not s then M.disengage("lost the flight data"); return end
        if math.abs(s.bank) > math.rad(num("crewApMaxBankDeg")) or math.abs(s.pitch) > math.rad(num("crewApMaxPitchDeg")) then
            -- v1.12: was it our own input? the last commands against the start and the authority
            local a = cockpitAxes()
            ctx.log(string.format("AltHold: let go at %.1f deg pitch, %.1f deg bank; my cyclic pitch %.3f (engage %.3f, %+.3f of"
                .. " +-%.2f), roll %.3f (engage %.3f, %+.3f of +-%.2f); cockpit 214/215 in command units %s %s",
                math.deg(s.pitch), math.deg(s.bank), cmd.pitch or seed.pitch, seed.pitch, L.up or 0,
                num("crewApPitchAuthority"), cmd.roll or seed.roll, seed.roll, L.ur or 0, num("crewApRollAuthority"),
                a.pitch and string.format("%.3f", a.pitch) or "-", a.roll and string.format("%.3f", a.roll) or "-"))
            M.disengage(string.format("it's at %d deg bank, %d deg pitch", math.floor(math.deg(s.bank) + 0.5),
                math.floor(math.deg(s.pitch) + 0.5)))
            return
        end
        if s.ias and s.ias < num("crewApLetGoKt") * KT then
            M.disengage("below " .. fmtSpd(num("crewApLetGoKt"))); return
        end
        local lim = limitOver(s)
        if lim then M.disengage(lim); return end
        local t = ctx.now()
        local okC, errC = pcall(collFrame, t)
        if not okC then ctx.log("AltHold: collective error: " .. tostring(errC)) end
        if not M.engaged then return end
        local dt = t - lastSampleTime
        if dt > MAX_SAMPLE_TIME or dt < 0 then
            restartAfterGap()           -- time gap: rates restart, offsets and target kept
            lastSampleTime = t
            return
        elseif dt < MIN_SAMPLE_TIME then
            send()                      -- hold the last inputs between samples
            return
        end
        lastSampleTime = t
        local ok, err = pcall(fly, s, dt, t)
        if not ok then ctx.log("AltHold: fly error: " .. tostring(err)) end
        local bad = responseCheck(t)
        if bad then
            ctx.log("AltHold: the cockpit " .. AXIS_NAME[bad] .. " " .. bad .. " (arg " .. AXIS_ARG[bad]
                .. ") doesn't follow LoSetCommand " .. num(AXIS_CMD[bad])
                .. " - does the OH-6A EFM take export axis commands?")
            M.disengage("the " .. AXIS_NAME[bad] .. (bad == "yaw" and " don't" or " doesn't") .. " answer my inputs (see DCSCrew.log)")
            return
        end
        if t - lastRawLog >= ((t - engagedAt < RAW_FAST_FOR_S) and RAW_FAST_S or RAW_SLOW_S) - 1e-6 then
            lastRawLog = t
            local a = cockpitAxes()
            local A, P, R = L.terms.alt or {}, L.terms.pitch or {}, L.terms.roll or {}
            local function f3(x) return x and string.format("%.3f", x) or "-" end
            local function lim(k) return L.sat[k] and " LIMIT" or "" end
            ctx.log(string.format("AltHold: raw +%.0f s alt %.1f m (filtered %.1f, hold %.1f), vs %.2f m/s, %.0f kt;"
                .. " pitch %.1f deg (engage %.1f), rate %+.1f deg/s, target %.1f deg [alt %+.2f vs %+.2f int %+.2f deg];"
                .. " cyclic pitch %.3f = engage %.3f %+.3f [FF %+.3f P %+.3f D %+.3f I %+.3f]%s;"
                .. " bank %.1f deg, rate %+.1f deg/s; cyclic roll %.3f = engage %.3f %+.3f [P %+.3f D %+.3f I %+.3f]%s;"
                .. " pedals %s; cockpit 214/215/213 in command units %s %s %s; coll arg %s / sent %s (%s); beta %s, yaw rate %s%s",
                t - engagedAt, s.alt, L.altF or s.alt, holdAlt, A.vs or s.vs or 0, (s.ias or 0) / KT,
                math.deg(s.pitch), math.deg(levelPitch), math.deg(L.q or 0), math.deg(L.target or levelPitch),
                A.h or 0, A.v or 0, A.i or 0,
                cmd.pitch or 0, seed.pitch, L.up or 0, P.F or 0, P.P or 0, P.D or 0, P.I or 0, lim("pitch"),
                math.deg(s.bank), math.deg(L.p or 0), cmd.roll or 0, seed.roll, L.ur or 0, R.P or 0, R.D or 0, R.I or 0, lim("roll"),
                cmd.yaw and string.format("%.3f", cmd.yaw) or "-", f3(a.pitch), f3(a.roll), f3(a.yaw),
                f3(arg(COLL_ARG)), (coll.state == "hold" or coll.state == "check") and coll.lastWant
                    and f3(collCommand(coll.lastWant)) or "-",
                coll.state == "hold" and string.format("hold %.3f on %d", coll.hold, coll.cmd)
                    or (coll.state == "check" and string.format("check %d", coll.cmd)) or coll.state,
                s.beta and string.format("%.1f deg", math.deg(s.beta)) or "-",
                yaw.rate and string.format("%.1f deg/s", math.deg(yaw.rate)) or "-",
                (cap or (L.cA or 0) ~= 0) and string.format("; collective %+.3f arg 210 (%s, %+.3f/s), pedal FF %+.3f", L.cA or 0,
                    cap and "levelling off" or "frozen", L.cRate or 0, L.ffY or 0) or ""))
        end
        local off = s.alt - holdAlt
        M.status = cap and "levelling off on the collective, wings level" or "holding " .. fmtAlt(holdAlt) .. (math.abs(off) >= 15 * FT and (" (" .. fmtOff(off) .. ")") or "")
            .. (coll.dropped and " on pitch only" or "") .. (guard and ", slow: nose held" or "")
    end

    function M.holdAltitude() return holdAlt end
    function M.holdPitch() return levelPitch end
    function M.lowSpeedGuard() return guard end
    function M.missionStart() M.engaged = false; M.status = ""; coll = { state = "off" }; cap = nil end
    function M.missionStop() M.engaged = false; M.status = ""; coll = { state = "off" }; cap = nil end

    return M
end
