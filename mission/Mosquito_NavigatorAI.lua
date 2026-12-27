-- Mosquito_NavigatorAI.lua v3.30 (DCSCrew 1.23)
-- v3.30 (DCSCrew 1.23): the "Add beacon sound" hint names Mods\Services\DCSCrew\Common\Tools\ (the mod moved).
-- v3.29 (DCSCrew 1.21): radar vectors need an ATC contact instead of a radio on the ATC frequency:
--   call the divert airfield's ATC (comms menu, Inbound) first; its "fly heading ... QFE ..." reply, heard by
--   the DCSCrew hook, enables vectors to that field until landing, Stop Vectors, "abort inbound" or an inbound
--   elsewhere (no time limit). Otherwise "Contact ATC to enable vectors". Nearest > Tune Radios stays.
-- v3.28 (DCSCrew 1.19): marks also count as TGT with the word inside ("Bridge target", "WP3 TGT", "Bridge (tgt)");
--   among TGT marks exact beats prefix beats word inside, then the newest. The script's own marks
--   (AUTO TARGET, Nearest; ids 900001-901000) are never TGT marks.
-- v3.27 (DCSCrew 1.16): Bomb Run keeps the point you're steering to when it is a target (a TGT or "Target..."
--   marker, or a waypoint named like the target waypoint); otherwise the newest TGT marker,
--   then the target waypoint. Marks reading "Target", "Target 1", "TGT-Bridge" are TGT markers.
-- v3.26 (DCSCrew 1.12): route text line "m,<tag>:<id>,<x>,<z>" (the active target, for the mod's automatic strip map);
--   divert flag value 2 = the mod's automatic map request (no texts), 1 = the window's Divert button.
-- v3.25 (DCSCrew 1.09): separate Metric/Imperial setting (altitudes in m or ft, fuel in kg or lb; km/NM stays for distance), QNH also in mmHg.
-- Bearing (magnetic or true) & distance from CURRENTLY CONTROLLED aircraft to selected F10 marker, mission waypoint, or divert airfield.
-- Shows ground track, groundspeed, ETE, weapons, damage, and fuel planning info.
-- Auto-detects player unit. Markers: IP / TGT / LZ / PZ / HOME / NEAREST, DF<freq> (beacon).
-- Player selects active marker or mission waypoint from an F10 list, or selects a divert airfield.
-- Multiplayer-friendly: menus and messages are per-player/group.
-- Requires MIST loaded first (DO SCRIPT FILE mist_4_5_x.lua).

--V1.1 Added ETA to nav display, and added QNH to weather display.
--V1.2 Changed ETA display to HH:MM:SS
--V1.3 No change to script; added sample mission to zip file
--V1.4 Player detection now MIST-based (mist.DBs.humansByName) so the
--     script works correctly even if it is loaded AFTER the player has
--     already spawned into their aircraft, not only via
--     S_EVENT_PLAYER_ENTER_UNIT.
--V1.6 Bomb panel setup moved out of Export.lua into a DCS hook
--     (Scripts\Hooks\MosquitoAuto). Start Bomb Run now sets mission flag
--     7701 = 1 instead of writing MosquitoTrigger.txt / MosquitoReload.txt,
--     so io/lfs no longer need to be desanitized in MissionScripting.lua.
--V1.7 Duplicate-load guard: only the first copy of the Navigator runs in a
--     mission (a second DO SCRIPT / injected copy logs and exits).
--V1.8 F10 menu reorganised: top level cut from 10 items to 8 (new Status
--     and Settings submenus). Restored the missing updateFuelDisplay()
--     (fuel %, lb, burn rate, endurance, fuel at target). Bomb release
--     calc no longer adds wind to an already ground-relative velocity.
--     Damage readout no longer shows "%%". Respawn/slot change removes the
--     old Navigator menu instead of stacking a second one, and keeps
--     placed IP/TGT/... markers. Leaving the aircraft cancels a bomb run.
--V1.9 Bombardier submenu replaced by a single top-level "Toggle Bomb Run"
--     (on: sets flag 7701 = 1 for the MosquitoAuto hook; off: flag 7701 = 0).
--     New Settings > "Toggle Sideslip Monitor" turns the pedal callouts
--     on/off (SIDESLIP_ACTIVE, on by default).
--V2.0 Bomb drag correction. The release solution is now a numerical
--     trajectory (gravity + quadratic air drag, DCS air density and wind
--     interpolated between release height and target height) instead of a
--     vacuum fall. Bomb type is read from the aircraft's loadout (250/500 lb
--     GP, MC, SAP); unknown types use the 500 lb GP values. The solution is
--     recomputed on every bomb-run update, so "Drop in" follows your actual
--     height and groundspeed. Tune with BOMB_DRAG_SCALE (1.0 = as modelled).
--V2.1 Bomb impact reports. Every bomb the player releases is tracked to
--     the ground; a 10 s message gives its distance from the target plus
--     long/short and left/right relative to the release track. Uses the
--     bomb-run target, or the selected marker/waypoint if no run is active.
--     Each impact is also logged to dcs.log for BOMB_DRAG_SCALE calibration.
--V2.2 Fuel commands moved into the Status submenu; top-level Fuel removed.
--V2.3 Magnetic headings. Bearings, track and wind are corrected from DCS
--     map-grid north to true north, then (by default) to magnetic using
--     DCS's own magvar model for the mission date and your position. The
--     variation comes from the MosquitoMagVar.lua hook (mission scripts
--     can't load magvar themselves); without the hook a per-map estimate
--     is used. Settings > Toggle True / Magnetic switches the reference.
--V2.4 Fix: the hook could never see the v2.3 request (hooks reach a separate
--     Lua state, not the one mission scripts run in), so the per-map estimate
--     was always used. Position and variation are now passed through mission
--     flags 7710-7714, which both sides can read. Needs MosquitoMagVar.lua v1.1.
--V2.5 Voice lines through the MosquitoCrew mod. When the mod is running
--     (flag 7725 > 0) each line is queued and sent as flag 7720 = sound id,
--     one at a time, and the mod plays it from Saved Games - no sounds
--     needed in the .miz. Without the mod, lines play from the .miz as
--     before (Sounds/Navigator/...). The mod can also load this file into
--     every mission by itself.
--V2.6 Messages in the MosquitoCrew window. When the mod is running, every
--     Navigator message is also sent to the mod (flags 7729-7981, three
--     characters per flag) and shown in its window. On-screen text is
--     unchanged. Repeating displays (nav, bomb-run corrections, fuel)
--     update in place in the window instead of piling up.
--V2.7 Navigator menu in the MosquitoCrew window. Every F10 Navigator item
--     (including the marker, waypoint and divert lists) is mirrored to the
--     mod, which shows it as buttons; pressing one sets flag 7721 = item id
--     and the Navigator runs the same function as the F10 item. The F10
--     menu itself is unchanged.
--V2.8 Timed drop cue: "Prepare to drop... Drop, now, now, NOW!" replaces
--     "Bombs away" as the voice line. It starts about 5 s before release so
--     the bombs go on the third "now" (the "Bombs away!" text still appears
--     at release). With the mod, the release time goes to the mod in flag
--     7727 and the mod starts the cue on the exact frame; without it, the
--     cue plays from the .miz (Sounds/Navigator/prepare_to_drop.ogg). The
--     release timer is now armed earlier (about 9 s out) to make room.
--     Spoken readouts through the mod: bearing, range and time to run
--     ("Steer one two five, range twenty-four miles, six minutes to run")
--     and fuel ("Fuel sixty percent, endurance two hours twenty minutes,
--     at the target forty percent"), on demand (Status > Say bearing &
--     range / Say fuel state) and automatically (bearing when a target is
--     chosen and every 3 min with nav updates on; fuel every 15 min once
--     the burn rate is known; warnings for fuel below 25 % and for not
--     enough fuel to reach the target). Settings > Toggle Voice Readouts.
--     Messages are no longer copied to the MosquitoCrew window (DCS
--     on-screen text only); the window still gets the menu.
--V2.9 Strip map: with the MosquitoCrew mod (v0.7+), your own group's route
--     (position, lat/lon, altitude, planned speed and name of each
--     waypoint), the map name and the waypoint picked in Select Waypoint are sent to the
--     mod, which builds track-up strip maps of each leg for its map window.
--     Sent again when the route or the selected waypoint changes, or when
--     the mod asks (flag 7728).
--V3.0 Turn cues ("Turn left / right for track"): Settings > Toggle Turn
--     Cues switches them on and off; they repeat at most every 20 s
--     (was 10 s) and are silent while the aircraft is on the ground.
--V3.1 R1155 tuning (needs the MosquitoCrew mod v0.10+, which turns the
--     knobs): new Radio menu - Enter R1155 frequency (opens the mod's
--     window with the frequency box ready), Tune R1155 to divert airfield
--     (the airfield's HF frequency from the map; its VHF frequency is shown
--     too), Say R1155 frequency. Divert also has Tune R1155 to divert
--     airfield. Requests go to the mod as text key "radio".
--V3.2 DF beacons. An F10 mark labelled DF<frequency> (e.g. DF5.5, DF 350,
--     DF350kc, DF4.25mc; plain numbers up to 19.1 are Mc/s, 72 and up kc/s)
--     puts a transmitting Bedford truck on the mark (from Toni's
--     DCS_DF_Beacon_MIST script; the truck takes the player's country) or,
--     if the truck can't be spawned or MOSQUITOCREW_DF.truck = false, a
--     vehicle-free transmitter at the mark point. Deleting the mark (or
--     changing its text) stops it. Nearest > Toggle DF beacon at divert
--     airfield transmits from the point the flares are fired from (no
--     vehicle; default 5.5 Mc/s since v3.3); it moves with a new divert selection. Radio > Tune R1155 to
--     DF beacon tunes to the latest beacon. Both need a morse sound file in
--     the mission (default l10n/DEFAULT/Y_morse_code.ogg); the MosquitoCrew
--     mod (v0.11) checks the .miz, passes the name found and the settings in
--     MOSQUITOCREW_DF, and warns when the mission has none.
--V3.3 Nearest > Tune R1155 submenu: Tune DF Beacon (the divert beacon's
--     frequency) and Tune ATC Freq (the airfield's HF). Turning the divert
--     beacon on no longer tunes the R1155. Default divert beacon 5.5 Mc/s.
--V3.4 Threat calls: "Taking fire" (an enemy missile aimed at us, a hit from
--     an enemy, or an enemy starting to shoot within 5 km; 20 s apart, with
--     the clock position in the text) and "Enemy aircraft at our N o'clock
--     (high/low)" (enemy aircraft in the air within 6 km with terrain line
--     of sight, nearest first, 8 s apart; called again if it moves 2+ hours
--     on the clock, or after 60 s out of sight). Settings > Toggle Threat
--     Calls. Voice via the mod (text key "say"), else Sounds/Navigator/ in
--     the .miz.
--V3.5 Start Bomb Run finds the target waypoint more reliably: case,
--     spaces and punctuation are ignored, and "TGT", "Target 1", "WP3
--     Target" also count (exact name first). If MIST has no route for the
--     group, the route is read from the mission itself (group or unit
--     name; dictionary-key names resolved; Vec2 points handled). When no
--     target is found, the message lists the waypoint names seen (or says
--     there's no route) and the same goes to dcs.log.
--V3.6 The route (target waypoint, Select Waypoint, strip map) is read from
--     the mission itself first; MIST is only a fallback. A mission that
--     loads its own (older) MIST no longer hides the waypoints.
--V3.7 T1154 transmitter tuning (needs MosquitoCrew mod v0.16). Radio menu:
--     Enter T1154 frequency, Tune T1154 to R1155 (net the transmitter to
--     the receiver), Tune T1154 to divert airfield, Say T1154 frequency.
--     Nearest > "Tune R1155" is now "Tune Radios", with Tune T1154 to ATC
--     Freq and Tune both to ATC Freq added. Only the T1154's frequency
--     (M.O. dial) is set; its output tuning is still up to you.
--V3.8 Toggle Navigator Control (top level): the MosquitoCrew mod (v0.17)
--     holds your altitude and keeps the wings level (pitch and roll only;
--     throttle and rudder stay yours). Text key "ap".
--V3.9 Your own F10 marks. Besides the named markers (IP / TGT / LZ / PZ /
--     HOME / NEAREST, placed by anyone - e.g. another player in
--     multiplayer), any mark you place yourself is added to DCT Marker,
--     under its text ("Mark <n>" while it has none). Yours = the mark's
--     initiator is your aircraft. Script marks (no initiator) and DF<freq>
--     marks are left out. A named marker renamed by someone else to plain
--     text is dropped from the list.
--V3.10 Status > "Tank contents": the MosquitoCrew mod (v0.23) reads the
--     six fuel contents gauges and reports each tank; the mod also warns by
--     itself when a tank runs low. Text key "fuel".
--V3.15 Your own F10 marks with no initiator: DCS often leaves the mark's
--     initiator out, so a plain-text mark you placed (e.g. "JU88") never
--     reached DCT Marker. A mark with no initiator now counts as yours
--     when it is visible to you (all, your coalition or your group); the
--     script's own AUTO TARGET mark stays out. Each mark event is logged in
--     dcs.log ("Navigator: mark ...").
--V3.24 (DCSCrew 1.07) No "Turn left / right for track" while radar vectors
--      are on; the cues come back when vectors stop or are discontinued.
--V3.23 (DCSCrew 1.05) Status > Damage shows health only; the failure-event
--      list is gone (DCS gives no failure names). "We're hit" unchanged.
--V3.22 (DCSCrew 1.02) Acts only in a Mosquito (type MosquitoFBMkVI); in
--      another type the menu is removed and the Navigator stays idle. The
--      hook's re-scan flag 7715 re-detects the player after a slot change.
--      buildNavigatorMenu is local (the Copilot's global of the same name
--      took over its menu). Vectors also when no ATC frequency is known for
--      the divert airfield (no radio check then). Status > Damage lists the
--      player unit's failure events (newest first); "We're hit" call on a
--      hit (10 s apart). Short one-line wheel labels (DCT Waypoint, Airfields,
--      Vectors Final, Enter R1155, R1155 to Divert ...).
--      Window / wheel get a short name for data-built labels ("Kutaisi 11",
--      "WP2 Target", marks cut to 15); the menu tree keeps the full label.
--V3.21 Nearest > "Vectors to Final" is a submenu: one item per runway of
--      the selected airfield ("RWY 25", the one most into wind marked
--      "(into wind)"), you pick the runway; "Stop Vectors" ends them.
--      Picking another runway while on switches to it.
--V3.20 Any mark whose text starts with "Nearest" (e.g. "Nearest RWY 25")
--      is listed as NEAREST under DCT Marker. The vectors threshold mark
--      is moved without losing the active reference (DCS fires the mark
--      removed / added events while the mark is replaced).
--V3.19 Vectors move the Navigator's reference point (BRG/RNG, the
--      "Nearest" map mark, the divert flares) to the threshold of the
--      runway in use; it goes back to the airfield when vectors stop.
--V3.18 Vectors also with the VHF (SCR-522) on a channel set to the divert
--      airfield's VHF frequency (mod v0.35, 7718 status bit 4).
--V3.17 Nearest > Vectors: radar vectors to a three-mile final (runway most
--      into wind, final approach point on runway heading at 1,000 ft QFE)
--      while a radio is on the divert airfield's ATC frequency (flags
--      7718 / 7719 with the mod). "Toggle" dropped from the menu names
--      (Nav Updates, Control, Distance units, True / Magnetic, Sideslip
--      Monitor, Turn Cues, Threat Calls, Voice Readouts, DF beacon at
--      divert airfield); Nearest > "Planning: set runway length and
--      refresh" is now "RWY Length".
--V3.16 flag 7717 = 1 while the bomb run is active.
--V3.14 Diversion strip map: Nearest > Strip Map (also the Divert button in
--      the strip-map window, flag 7716, and on its own when you pick a divert
--      airfield) sends text key "divert" - your position now, labelled
--      "FIX hh:mm" (mission time), to the active target. The mod draws a
--      one-leg map in the strip-map window. Route text line "v,1" while the
--      target is still the one the diversion map was drawn for.
--V3.13 Status submenu tidied: Ammo, Damage, Weather, Fuel State, Say
--      bearing & range, Tank contents. Fuel State = the spoken fuel state
--      plus the one-time fuel readout; the periodic fuel display (Start /
--      Stop Fuel Display) is gone. Weather adds cloud (base above sea level
--      and above the ground under the aircraft, cover, ceiling) and
--      visibility (fog, dust) from the mission weather.
--V3.12 F10 renames for the MosquitoCrew menu wheel: "Toggle Navigator Control"
--      -> "Toggle Control", "Toggle Bomb Run" -> "Bomb Run".
--V3.11 Nav Updates switch off by themselves after landing: once the
--     aircraft has been on the ground for 3 s (bounces don't count), BRG/RNG
--     stops with "Navigator: on the ground - BRG/RNG STOPPED". You can still
--     switch them on again while on the ground (until the next landing).
--     A bomb run is left alone. To disable: navOff = false in CREW_TEXT.GROUND.

----------------------------------------------------------------
-- Duplicate-load guard (v1.7)
----------------------------------------------------------------
local NAV_VERSION = "3.30"
if MOSQUITO_NAVIGATOR_LOADED then
    env.info("Navigator: v" .. NAV_VERSION .. " already loaded in this mission (v"
        .. tostring(MOSQUITO_NAVIGATOR_LOADED) .. ") - skipping duplicate load")
    return
end
MOSQUITO_NAVIGATOR_LOADED = NAV_VERSION
env.info("Navigator: v" .. NAV_VERSION .. " loaded")

local UPDATE_INTERVAL   = 12
local MARKER_TAGS       = { "IP", "TGT", "LZ", "PZ", "HOME", "NEAREST" }
local UPDATE_INTERVAL_NAV = 12
local UPDATE_INTERVAL_BOMB = 3
local BOMB_CORRECTION_INTERVAL = 10   -- v1.50: s per bomb-run call - speed, altitude, track in one call, then a pause (v1.48: one of the three every 8 s)
local UPDATE_PAUSE_NAV = 2
local UPDATE_PAUSE_BOMB = 0.5

local BOMB_GRAVITY = 9.81
local BombCalcState = {
    active = false,
    fallTime = nil,
    initAltitude_ft = nil,
    initGS_kts = nil,
    bombsAwayCalled = false,
    soundFlip = false,
    slot = 0          -- v1.48: last correction slot (1 speed, 2 altitude, 3 track)
    }

local M_TO_FT           = 3.28084
local FT_TO_M           = 0.3048
local MPS_TO_KTS        = 1.94384
local M_PER_NM          = 1852

local DIVERT_MIN_RWY_OPTIONS_FT = { 0, 2000, 4000, 6000 }

local USE_NAUTICAL_MILES = true

-- Settings > "Metric/Imperial" (DCSCrew 1.09, PENDING item 1, Toni's redesign; NOT the
-- distance setting: "Units km / NM" above is distance only, as before). Toni's name
-- "Units metric/imperial" is 21 characters; F10 / wheel labels must fit 15 (labels_test.py).
--   imperial (the default, the old behaviour): altitude ft, weight lb, speed kt
--   metric: altitude m, weight kg (fuel texts and spoken fuel), speed km/h (UNITS.speed is
--     there for speed calls; none use it yet - shown speeds stay kt)
-- Thresholds and calculations stay in internal units (ft, kg / lb, kt); only what is shown
-- and said changes. The setting is kept by the DCSCrew mod in Config\DCSCrewConfig.lua per
-- aircraft (config["Mosquito"].units = "imperial" / "metric"), so the reference-altitude and
-- crew calls in the mod follow it too. The mod writes it to flag UNITS.FLAG on every poll
-- (1 = imperial, 2 = metric, 0 = no mod) and this script follows each change of that flag
-- (UNITS.mirror, every 0.5 s). The menu item switches here at once and sends the new value
-- to the mod (text key "units"), which saves it. Without the mod it lasts for this mission.
-- (One table, not new locals: Lua 5.1 allows 200 locals in the main chunk.)
local UNITS = { mode = "imperial", FLAG = "7702", seen = 0, KG_TO_LB = 2.20462, KT_TO_KMH = 1.852,
                M_PER_FT = 0.3048 }
function UNITS.normalize(v)
    local s = string.lower(tostring(v or ""))
    if s == "metric" or s == "m" or s == "kg" or s == "km/h" then return "metric" end
    if s == "imperial" or s == "ft" or s == "lb" or s == "kt" then return "imperial" end
    return nil
end
function UNITS.set(v)
    UNITS.mode = UNITS.normalize(v) or UNITS.mode
    return UNITS.mode
end
function UNITS.toggle() return UNITS.set(UNITS.mode == "metric" and "imperial" or "metric") end
function UNITS.imperial() return UNITS.mode ~= "metric" end
function UNITS.describe() return UNITS.imperial() and "imperial (ft, lb, kt)" or "metric (m, kg, km/h)" end
-- the mod's flag: follow it when it changes (a toggle here is not undone by the old value)
function UNITS.mirror()
    local ok, v = pcall(trigger.misc.getUserFlag, UNITS.FLAG)
    v = ok and tonumber(v) or 0
    if v == UNITS.seen then return end
    UNITS.seen = v
    if v == 1 then UNITS.mode = "imperial" elseif v == 2 then UNITS.mode = "metric" end
end
-- altitude in ft -> value, "ft" / "m"
function UNITS.altitude(ft)
    if UNITS.imperial() then return ft, "ft" end
    return ft * UNITS.M_PER_FT, "m"
end
-- "1500 ft" / "457 m": rounded to stepFt / stepM, or cut to a whole number without them
-- (as the old "%d ft")
function UNITS.altText(ft, stepFt, stepM)
    local v, u = UNITS.altitude(ft)
    local step = (u == "ft") and stepFt or stepM
    if step then v = math.floor(v / step + 0.5) * step end
    return string.format("%d %s", v, u)
end
-- weight in kg -> value, "lb" / "kg", the spoken unit's word clip
function UNITS.weight(kg)
    if UNITS.imperial() then return kg * UNITS.KG_TO_LB, "lb", "w_pounds" end
    return kg, "kg", "w_kilograms"
end
function UNITS.weightFromLb(lb) return UNITS.weight(lb / UNITS.KG_TO_LB) end
function UNITS.weightText(kg)                       -- "820 lb" / "372 kg"
    local v, u = UNITS.weight(kg)
    return string.format("%.0f %s", v, u)
end
-- speed in kt -> value, "kt" / "km/h", the spoken unit's word clip (for speed calls)
function UNITS.speed(kt)
    if UNITS.imperial() then return kt, "kt", "w_knots" end
    return kt * UNITS.KT_TO_KMH, "km/h", "w_kilometres_per_hour"
end
function UNITS.speedText(kt)                        -- "90 kt" / "167 km/h"
    local v, u = UNITS.speed(kt)
    return string.format("%.0f %s", v, u)
end

local markers           = {}
local activeMarker      = nil
local NAV_ACTIVE        = false
local PLAYER_UNIT_NAME  = nil
local PLAYER_GROUP_NAME = nil
local PLAYER_GROUP_ID   = nil

local menuRoot              = nil
local menuSelectRoot        = nil
local menuSelectWpRoot      = nil
local markerMenuItems       = {}
local waypointMenuItems     = {}
local menuBuilt             = false

local divertMinRwyFt       = 0
local divertMenuRoot       = nil
local divertLenMenu        = nil
local divertChoiceMenu     = nil
local divertLenItems       = {}
local divertAirfieldItems  = {}

local nearestMarkIdCounter = 900001
local lastNearestMarkId    = nil

local lastFuelSampleFrac   = nil
local lastFuelSampleTime   = nil
local fuelBurnFracPerHour  = nil

local SIDESLIP_UPDATE_SEC = 10
local SIDESLIP_MIN_TAS_KTS = 60
local SIDESLIP_THRESH_DEG = 3
local SIDESLIP_ACTIVE = true   -- Settings > Sideslip Monitor
local HEADING_MAGNETIC = true  -- Settings > True / Magnetic (v2.3)

-- "Turn left / right for track" cues (one table: Lua 5.1 allows 200 locals here)
local TURN_CUE = {
    on = true,        -- Settings > Turn Cues (v3.0)
    interval = 20,    -- s between calls (v3.0, was 10)
    last = -1e9,      -- time of the last call; first cue can play at once
    deg = 10,         -- v1.37: deg between the bearing and the track before a cue (config turnForTrackDeg)
}

-- v1.37 (Toni, 17 Dec 2026; not tested in DCS): the crew call settings from DCS Options > Special >
-- DCSCrew, set by the mod before this script loads: DCSCREW_CALLS = { slipOn, slipHold, turnOn,
-- turnDeg }. The Mosquito's sideslip monitor is beta only (no ball hold): slipHold is not used
-- here. Off = off at mission start; Settings > Sideslip Monitor / Turn Cues switch them back on.
function TURN_CUE.config(c)
    if type(c) ~= "table" then return end
    local d = tonumber(c.turnDeg)
    if d and d >= 5 and d <= 90 then TURN_CUE.deg = d end
    if c.turnOn == false then TURN_CUE.on = false end
    if c.slipOn == false then SIDESLIP_ACTIVE = false end
    env.info(string.format("Navigator: sideslip monitor %s, turn cues %s (%.0f deg)",
        SIDESLIP_ACTIVE and "on" or "off", TURN_CUE.on and "on" or "off", TURN_CUE.deg))
end
TURN_CUE.config(DCSCREW_CALLS)

local AGL_FT_PER_M = 3.28084
local aglWasInAir = false
local aglArmed10 = false
local aglArmed5  = false
local lastAgl_ft = nil

local LANDING_LOOP_INTERVAL = 0.25 -- seconds (adjust as desired)

-- (DCSCrew 1.09: the unused local KG_TO_LB is gone - UNITS.KG_TO_LB - so the main chunk
-- stays under Lua 5.1's 200 locals with USE_NAUTICAL_MILES back)
local MENU_GROUP_ID         = nil  -- group the current Navigator menu belongs to

local updateFuelDisplay            -- forward declaration (defined after fuel helpers)
markerMenuItems = {}
waypointMenuItems = {}
divertLenItems = {}
divertAirfieldItems = {}

local rebuildWaypointMenu
local rebuildMarkerMenu
local stopBombRunSilent
local buildNavigatorMenu   -- v3.22: local (was global; the Copilot defines the same name)

local function getPlayerUnit()
    if not PLAYER_UNIT_NAME then return nil end
    local u = Unit.getByName(PLAYER_UNIT_NAME)
    if not u or not u:isExist() then return nil end
    return u
end

local function getPlayerPos()
    local u = getPlayerUnit()
    if not u then return nil end
    return u:getPoint()
end

local function getPlayerCoalition()
    local u = getPlayerUnit()
    if not u then return nil end
    return u:getCoalition()
end

local function getPlayerUnitId()
    local u = getPlayerUnit()
    if not u then return nil end
    return u:getID()
end

----------------------------------------------------------------
-- Messages to the MosquitoCrew window (v2.6). Hooks can only read mission
-- flags (numbers), so text is packed three bytes per flag:
--   7732.. data, 7731 length, 7730 sequence number (written last),
--   7729 the mod's ack (= last sequence it read). One message per slot.
-- Optional key: a message with the same key replaces the old one in the
-- window (for repeating displays). Must match MosquitoCrew_hook.lua.
----------------------------------------------------------------
local CREW_TEXT = { ACK = "7729", SEQ = "7730", LEN = "7731", DATA = 7732, MAXLEN = 750, MENU_MAXLEN = 2400,
                    LONG_KEYS = { menu = true, route = true },
                    PRESENT = "7725" }   -- data flags 7732-8531
local crewTextQueue, crewTextSeq, crewTextSentAt = {}, 0, -1e9

-- v3.27: target names - one matcher for markers and waypoints (marker parser, target
-- waypoint, Bomb Run). A name is a target when it starts with "tgt" or "target" in any case,
-- followed by nothing, a digit, a space or punctuation: TGT, TGT1, tgt 2, Target1, TARGET 1,
-- Target-Bridge. Deliberately NOT when the prefix runs into letters ("Targeting", "TGTX",
-- "Targets"): those are words, not target labels.
-- rank(text): 1 = exactly "Target" / "TGT", 2 = starts with it, 3 = has it as a word inside
-- ("WP3 Target", "Bridge (tgt)"; with rank(text, true) - v3.28: marks and waypoints
-- alike), nil = no target.
-- v3.28: the script's own marks (AUTO TARGET, 900501-901000; Nearest, from 900001) are
-- never TGT marks, by id: "AUTO TARGET" has the word target in it. ids = AUTO TARGET ids placed.
CREW_TEXT.TGT = { n = 0, ids = {}, OWN_MIN = 900001, OWN_MAX = 901000 }
function CREW_TEXT.TGT.scriptMark(idx)
    local n = tonumber(idx)
    return n ~= nil and (CREW_TEXT.TGT.ids[n] or (n >= CREW_TEXT.TGT.OWN_MIN and n <= CREW_TEXT.TGT.OWN_MAX)) or false
end
function CREW_TEXT.TGT.autoMark(pos)   -- the AUTO TARGET mark on a target waypoint
    local id = 900500 + math.random(1, 500)
    CREW_TEXT.TGT.ids[id] = true
    if CREW_TEXT.TGT.last then pcall(trigger.action.removeMark, CREW_TEXT.TGT.last) end   -- v1.45: one at a time
    CREW_TEXT.TGT.last = id
    trigger.action.markToAll(id, "AUTO TARGET", pos, true, "")
    local nh = CREW_TEXT.DF.notHere("F10 marks")   -- Middle Way r1: the mark isn't drawn in the client world
    if nh then outTextLocal("Navigator: No AUTO TARGET mark - " .. nh .. ".", 5) end
end
function CREW_TEXT.TGT.rank(text, wordInside)
    if type(text) ~= "string" then return nil end
    local name = " " .. text:lower():gsub("[%c]", " "):gsub("[^%w]+", " "):gsub("^%s+", ""):gsub("%s+$", "") .. " "
    if name == " target " or name == " tgt " then return 1 end
    if name:match("^ target[%s%d]") or name:match("^ tgt[%s%d]") then return 2 end
    if wordInside and (name:find(" target ", 1, true) or name:find(" tgt ", 1, true)) then return 3 end
    return nil
end

local function normalizeTag(text)
    if not text or type(text) ~= "string" then return nil end
    local up = text:upper()
    if up:sub(1, 7) == "NEAREST" then return "NEAREST" end   -- v3.20: "Nearest RWY 25" etc.
    for _, tag in ipairs(MARKER_TAGS) do
        if up == tag then
            return tag
        end
    end
    -- v3.27: "Target", "TARGET 1", "TGT1", "Target-Bridge" are TGT markers too (CREW_TEXT.TGT.rank);
    -- v3.28: also "Bridge target", "WP3 TGT" (word inside); never the script's own
    -- "AUTO TARGET" text (also excluded by id in MarkerHandler, CREW_TEXT.TGT.scriptMark)
    if up ~= "AUTO TARGET" and CREW_TEXT.TGT.rank(text, true) then return "TGT" end
    return nil
end


local function crewModPresent()
    local ok, v = pcall(trigger.misc.getUserFlag, CREW_TEXT.PRESENT)
    return ok and (tonumber(v) or 0) > 0
end

local function crewText(msg, key)
    if not crewModPresent() then return end
    msg = tostring(msg)
    local body = (key and key ~= "") and (key .. "\1" .. msg) or msg
    local maxlen = (key and CREW_TEXT.LONG_KEYS[key]) and CREW_TEXT.MENU_MAXLEN or CREW_TEXT.MAXLEN
    if #body > maxlen then body = body:sub(1, maxlen - 3) .. "..." end
    if key and key ~= "" and key ~= "say" then   -- a newer menu replaces a waiting one
        for i = #crewTextQueue, 1, -1 do
            if crewTextQueue[i].key == key then table.remove(crewTextQueue, i) end
        end
    end
    crewTextQueue[#crewTextQueue + 1] = { body = body, key = key }
    while #crewTextQueue > 8 do table.remove(crewTextQueue, 1) end
end

local function crewTextSend()
    if not crewTextQueue[1] then return end
    local ok, ack = pcall(trigger.misc.getUserFlag, CREW_TEXT.ACK)
    ack = ok and tonumber(ack) or 0
    if crewTextSeq > 0 and ack ~= crewTextSeq and timer.getTime() - crewTextSentAt < 2 then return end
    local body = table.remove(crewTextQueue, 1).body
    local n = 0
    for i = 1, #body, 3 do
        local a, b, c = body:byte(i, i + 2)
        trigger.action.setUserFlag(tostring(CREW_TEXT.DATA + n), a * 65536 + (b or 0) * 256 + (c or 0))
        n = n + 1
    end
    trigger.action.setUserFlag(CREW_TEXT.LEN, #body)
    crewTextSeq = crewTextSeq % 1000000 + 1
    trigger.action.setUserFlag(CREW_TEXT.SEQ, crewTextSeq)
    crewTextSentAt = timer.getTime()
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(crewTextSend)
    if not ok then env.error("Navigator: window text error: " .. tostring(err)) end
    return t + 0.2
end, nil, timer.getTime() + 1)

local function outTextLocal(msg, time, key)
    local uid = getPlayerUnitId()
    if not uid then return end
    trigger.action.outTextForUnit(uid, msg, time or 5, false)
end

----------------------------------------------------------------
-- R1155 tuning (v3.1). The knobs can only be turned from the Hooks
-- environment, so the request goes to the MosquitoCrew mod (text key
-- "radio"); the mod tunes and reports on screen. One table (Lua 5.1
-- allows 200 locals in this chunk and it is full, so it lives in CREW_TEXT).
----------------------------------------------------------------
CREW_TEXT.RADIO = { divert = nil }
-- v3.22: aircraft type check and re-scan. The Navigator acts only in a type
-- containing MATCH (MosquitoFBMkVI); in any other type it removes its menu
-- and stays idle. The hook bumps flag RESCAN on a slot change; we then look
-- for the player again (polled once a second; the first value is a baseline).
CREW_TEXT.SLOT = { MATCH = "MOSQUITO", RESCAN = "7715", NAME = "Navigator", last = nil, pending = nil, idle = nil, idleType = nil }
-- v3.11: Nav Updates off after landing (state kept here: the chunk is at its local limit)
CREW_TEXT.GROUND = { navOff = true, SETTLE_S = 3, since = nil, done = true }   -- done until first airborne   -- divert = { id = airbase id, name = }

function CREW_TEXT.RADIO.request(body)
    if not crewModPresent() then
        outTextLocal("Navigator: radio tuning needs the MosquitoCrew mod (R1155: v0.10 or later, T1154: v0.16)", 6)
        return false
    end
    crewText(body, "radio")
    return true
end

function CREW_TEXT.RADIO.enterFrequency()
    if CREW_TEXT.RADIO.request("open") then
        outTextLocal("Navigator: type the R1155 frequency in the MosquitoCrew window (e.g. 4250 or 4.25), then Enter", 8)
    end
end

-- v3.7: cmd = "af" (R1155, default), "taf" (T1154) or "baf" (both sets)
function CREW_TEXT.RADIO.tuneDivert(cmd)
    local d = CREW_TEXT.RADIO.divert
    if not d or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Navigator: No divert airfield selected. Use Nearest > Airfields first.", 6)
        return
    end
    CREW_TEXT.RADIO.request((cmd or "af") .. "|" .. tostring(d.id) .. "|" .. tostring(d.name):gsub("|", "/"))
end

-- v3.8: the navigator flies (the mod holds altitude, wings level)
function CREW_TEXT.RADIO.autopilot()
    if not crewModPresent() then
        outTextLocal("Navigator: taking control needs the MosquitoCrew mod (v0.17 or later)", 6)
        return
    end
    crewText("toggle", "ap")
end

-- v3.7: T1154 transmitter
function CREW_TEXT.RADIO.enterT1154()
    if CREW_TEXT.RADIO.request("topen") then
        outTextLocal("Navigator: type the T1154 frequency in the MosquitoCrew window (e.g. 4250 or 4.25), then Enter", 8)
    end
end

----------------------------------------------------------------
-- DF beacons (v3.2). Everything lives in CREW_TEXT.DF (no new locals - the
-- chunk is at Lua's 200-local limit). Settings come from the MosquitoCrew
-- mod in the global MOSQUITOCREW_DF (sound = file in the .miz, or false if
-- the mod found none; truck, unitType, power, divertHz); defaults otherwise.
-- Mark beacons: Bedford truck as in Toni's DCS_DF_Beacon_MIST.lua
-- (SetFrequency + TransmitMessage on its controller), else a point
-- transmitter (trigger.action.radioTransmission). Divert beacon: point
-- transmitter at the divert flare point. DCS only plays sound files that
-- are packed in the mission, so a mission without one stays silent.
----------------------------------------------------------------
CREW_TEXT.DF = { beacons = {}, last = nil, divert = nil, DEFAULT_SOUND = "l10n/DEFAULT/Y_morse_code.ogg" }

function CREW_TEXT.DF.settings()
    local c = (type(MOSQUITOCREW_DF) == "table") and MOSQUITOCREW_DF or {}
    local snd = c.sound
    return { sound = (type(snd) == "string" and snd ~= "") and snd or CREW_TEXT.DF.DEFAULT_SOUND,
             noSound = (snd == false),
             truck = c.truck ~= false, unitType = c.unitType or "Bedford_MWD",
             power = tonumber(c.power) or 100, divertHz = tonumber(c.divertHz) or 5500000,
             client = c.client == true, sandbox = c.sandbox == true, bridge = c.bridge == true, ndbs = (type(c.ndbs) == "table") and c.ndbs or {}, ndbErr = c.ndbErr }
end

-- Middle Way release 1 (Toni, 15 Dec 2026; not tested in DCS): the answer of a menu item the
-- client world can't do - "<what> not available in Sandbox mode" (Special page "Crew runs in:
-- Sandbox", the core sets sandbox = true) or "... on a multiplayer client"; nil = it works here.
-- Middle Way release 2: with the single-player mission bridge (the core sets bridge = true) F10
-- marks, flares and DF beacons work; needsEvents = the item needs mission events the bridge
-- doesn't forward - still "not available in Sandbox mode" (none since 16 Dec: shots / hits go too).
function CREW_TEXT.DF.notHere(what, needsEvents)
    local st = CREW_TEXT.DF.settings()
    if st.bridge then return needsEvents and (tostring(what) .. " not available in Sandbox mode") or nil end
    if st.sandbox then return tostring(what) .. " not available in Sandbox mode" end
    if st.client then return tostring(what) .. " not available on a multiplayer client" end
    return nil
end

-- "DF5.5" -> 5500000; "DF 350" / "DF350KC" -> 350000; "DF4.25MC" -> 4250000
function CREW_TEXT.DF.parse(text)
    if type(text) ~= "string" then return nil end
    local s = text:upper():gsub(",", "."):gsub("%s+", "")
    local num, unit = s:match("^DF([%d%.]+)([%a/]*)$")
    local v = tonumber(num or "")
    if not v or v <= 0 then return nil end
    -- v1.40 (Toni, 19 Dec): "FM" at the end = an FM beacon (homing); FM alone = Mc/s. Returns hz, modulation (0 AM, 1 FM)
    local fm = unit:find("FM$") ~= nil
    if fm then unit = unit:gsub("FM$", ""); if unit == "" then unit = "MC" end end
    unit = unit:gsub("/S$", ""):gsub("HZ$", "C")
    if unit == "MC" or unit == "M" then v = v * 1e6
    elseif unit == "KC" or unit == "K" then v = v * 1e3
    elseif unit ~= "" then return nil
    elseif v <= 19.1 then v = v * 1e6
    elseif v >= 72 then v = v * 1e3
    else return nil end
    return math.floor(v + 0.5), fm and 1 or 0
end

function CREW_TEXT.DF.format(hz, mod)
    if mod == 1 then return CREW_TEXT.DF.format(hz) .. " FM" end
    if hz >= 1e6 then return string.format("%.3f Mc/s", hz / 1e6) end
    return string.format("%d kc/s", math.floor(hz / 1e3 + 0.5))
end

function CREW_TEXT.DF.say(msg)
    env.info("Navigator: " .. msg)
    if getPlayerUnitId() then outTextLocal(msg, 10)
    else pcall(trigger.action.outText, msg, 10) end
end

function CREW_TEXT.DF.soundNote()
    if CREW_TEXT.DF.settings().noSound then
        return "\n(No beacon sound in this mission - it will be silent. Add one with" ..
               " Mods\\Services\\DCSCrew\\Common\\Tools\\Add beacon sound.pyw)"
    end
    return ""
end

-- vehicle-free transmitter 10 m above the ground at pos
function CREW_TEXT.DF.transmit(name, pos, hz, mod)
    local st = CREW_TEXT.DF.settings()
    local okH, h = pcall(land.getHeight, { x = pos.x, y = pos.z })
    local p = { x = pos.x, y = (okH and h or pos.y or 0) + 10, z = pos.z }
    pcall(trigger.action.stopRadioTransmission, name)
    return pcall(trigger.action.radioTransmission, st.sound, p, mod == 1 and 1 or 0, true, hz, st.power, name)
end

-- Bedford truck with a radio (Toni's script); returns the unit name or nil
function CREW_TEXT.DF.spawnTruck(id, pos, hz, coa, mod)
    local st = CREW_TEXT.DF.settings()
    if not (mist and mist.dynAdd) then return nil end
    local u = getPlayerUnit()
    local okC, cntry = pcall(function() return u and u:getCountry() end)
    if not okC or not cntry then cntry = (coa == 1) and "THIRDREICH" or "UK" end
    local gname = "DF_Beacon_Marker_" .. tostring(id)
    local uname = gname .. "_Unit_1"
    local ok = pcall(mist.dynAdd, { country = cntry, category = "vehicle", groupName = gname, name = gname,
        units = { { type = st.unitType, name = uname, x = pos.x, y = pos.z, alt = 0, speed = 0, heading = 0 } } })
    local unit = ok and Unit.getByName(uname)
    if not unit then return nil end
    local okR = pcall(function()
        local ctl = unit:getGroup():getController()
        ctl:setCommand({ id = "SetFrequency", params = { frequency = hz, modulation = mod == 1 and 1 or 0, power = st.power } })
        ctl:setCommand({ id = "TransmitMessage", params = { file = st.sound, subtitle = "", duration = 10, loop = true } })
    end)
    if not okR then pcall(function() unit:destroy() end); return nil end
    return uname
end

function CREW_TEXT.DF.start(id, pos, hz, label, coa, mod)
    local D, st = CREW_TEXT.DF, CREW_TEXT.DF.settings()
    mod = mod == 1 and 1 or 0
    local b = { id = id, hz = hz, label = label, pos = pos, mod = mod }
    if st.truck then b.unit = D.spawnTruck(id, pos, hz, coa, mod) end
    if not b.unit then
        b.tx = "MosquitoCrew_DF_" .. tostring(id)
        local ok, err = D.transmit(b.tx, pos, hz, mod)
        if not ok then
            D.say("Navigator: DF beacon " .. tostring(label) .. " failed: " .. tostring(err))
            return
        end
    end
    D.beacons[id] = b
    D.last = { hz = hz, mod = mod, label = "DF beacon " .. tostring(label) }
    D.lastMark = D.last          -- v1.24: Radio > R1155 to DF Mark tunes this one only
    D.say(string.format("Navigator: DF beacon set on %s (%s)%s", D.format(hz, mod),
        b.unit and "truck" or "no vehicle", D.soundNote()))
end

function CREW_TEXT.DF.stop(b, why)
    if not b then return end
    CREW_TEXT.DF.beacons[b.id] = nil
    if b.tx then pcall(trigger.action.stopRadioTransmission, b.tx) end
    if b.unit then
        local u = Unit.getByName(b.unit)
        if u and u:isExist() then
            pcall(function() u:getGroup():getController():setCommand({ id = "StopTransmission", params = {} }) end)
            pcall(function() u:destroy() end)
        end
    end
    if why then CREW_TEXT.DF.say("Navigator: DF beacon on " .. CREW_TEXT.DF.format(b.hz, b.mod) .. " " .. why) end
end

function CREW_TEXT.DF.onEvent(e)
    local D = CREW_TEXT.DF
    if e.id == world.event.S_EVENT_MARK_ADDED or e.id == world.event.S_EVENT_MARK_CHANGE then
        local hz, mod = D.parse(e.text)
        local old = D.beacons[e.idx]
        if old and old.hz == hz and (old.mod or 0) == (mod or 0) then return end
        if old then D.stop(old, "stopped") end
        if hz and e.pos then D.start(e.idx, e.pos, hz, e.text, e.coalition, mod) end
    elseif e.id == world.event.S_EVENT_MARK_REMOVED then
        D.stop(D.beacons[e.idx], "stopped (mark removed)")
    end
end

world.addEventHandler({ onEvent = function(_, e)
    local ok, err = pcall(CREW_TEXT.DF.onEvent, e)
    if not ok then env.error("Navigator: DF beacon error: " .. tostring(err)) end
end })

-- trucks can be destroyed: drop them (and say so) every 5 s
timer.scheduleFunction(function(_, t)
    for _, b in pairs(CREW_TEXT.DF.beacons) do
        if b.unit then
            local u = Unit.getByName(b.unit)
            if not u or not u:isExist() or (u.getLife and u:getLife() < 1) then
                b.unit = nil
                CREW_TEXT.DF.stop(b, "off the air (truck destroyed)")
            end
        end
    end
    return t + 5
end, nil, timer.getTime() + 5)

function CREW_TEXT.DF.stopDivert(quiet)
    local dv = CREW_TEXT.DF.divert
    if not dv then return end
    pcall(trigger.action.stopRadioTransmission, dv.tx)
    CREW_TEXT.DF.divert = nil
    if not quiet then CREW_TEXT.DF.say("Navigator: DF beacon at " .. tostring(dv.name) .. " off") end
end

function CREW_TEXT.DF.startDivert()
    local D, d = CREW_TEXT.DF, CREW_TEXT.RADIO.divert
    if D.settings().client then        -- v1.24: no transmitters on a multiplayer client
        outTextLocal(D.settings().sandbox and "Navigator: DF beacon not available in Sandbox mode - Nearest > Tune Radios > R1155 to Beacon tunes the nearest NDB instead."
            or "Navigator: No DF beacon on a multiplayer client - Nearest > Tune Radios > R1155 to Beacon tunes the nearest NDB instead.", 8)
        return
    end
    if not d or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Navigator: No divert airfield selected. Use Nearest > Airfields first.", 6)
        return
    end
    local hz = D.settings().divertHz
    local tx = "MosquitoCrew_DF_divert_" .. tostring(PLAYER_GROUP_ID or 0)
    local ok, err = D.transmit(tx, activeMarker.pos, hz)
    if not ok then D.say("Navigator: DF beacon failed: " .. tostring(err)); return end
    D.divert = { hz = hz, name = d.name, tx = tx }
    D.last = { hz = hz, label = "DF beacon " .. tostring(d.name) }
    D.say(string.format("Navigator: DF beacon on at %s, %s%s", tostring(d.name), D.format(hz), D.soundNote()))
end

function CREW_TEXT.DF.toggleDivert()
    if CREW_TEXT.DF.divert then CREW_TEXT.DF.stopDivert() else CREW_TEXT.DF.startDivert() end
end

-- Nearest > Tune Radios > R1155 to Beacon: the divert DF beacon's frequency (SP / host). v1.24: not
-- tuned when the beacon is off (v1.23 tuned the frequency anyway); on a multiplayer client (no
-- transmitters there) the closest NDB within 5 NM of the divert target, from the map's
-- Beacons.lua (the mod passes the list in the DF settings), none -> not tuned and said so.
CREW_TEXT.DF.NDB_RANGE_M = 5 * 1852

function CREW_TEXT.DF.nearestNdb(pos)
    local best, bestD
    for _, n in ipairs(CREW_TEXT.DF.settings().ndbs) do
        local dx, dz = (tonumber(n.x) or 0) - pos.x, (tonumber(n.z) or 0) - pos.z
        local dist = math.sqrt(dx * dx + dz * dz)
        if tonumber(n.hz) and dist <= CREW_TEXT.DF.NDB_RANGE_M and (not bestD or dist < bestD) then best, bestD = n, dist end
    end
    return best, bestD
end

-- ASSUMED (v1.24): the R1155 tune request refuses an NDB in its band gaps (500 - 600 kHz,
-- 1.5 - 3 MHz) with its usual message; not checked against the real set.
function CREW_TEXT.DF.tuneNdb(name, pos)
    local D, st = CREW_TEXT.DF, CREW_TEXT.DF.settings()
    if #st.ndbs == 0 and st.ndbErr then
        D.say("Navigator: No NDB list for this map (" .. tostring(st.ndbErr) .. ") - R1155 not tuned.")
        return
    end
    local n, dist = D.nearestNdb(pos)
    if not n then
        D.say("Navigator: No NDB within 5 NM of " .. tostring(name) .. " - R1155 not tuned.")
        return
    end
    local id = (n.cs and n.cs ~= "") and n.cs or tostring(n.name)
    D.say(string.format("Navigator: Nearest NDB to %s: %s, %s, %s from the field - tuning the R1155.", tostring(name), id,
        D.format(n.hz), string.format("%.1f NM", dist / 1852)))
    CREW_TEXT.RADIO.request("tune|" .. tostring(n.hz) .. "|" .. ("NDB " .. id):gsub("|", "/"))
end

function CREW_TEXT.DF.tuneDivert()
    local D, d = CREW_TEXT.DF, CREW_TEXT.RADIO.divert
    if not d or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Navigator: No divert airfield selected. Use Nearest > Airfields first.", 6)
        return
    end
    if D.settings().client then return D.tuneNdb(d.name, activeMarker.pos) end
    if not D.divert then
        outTextLocal("Navigator: DF beacon at " .. tostring(d.name) .. " is off - use Nearest > Divert Beacon first. R1155 not tuned.", 8)
        return
    end
    CREW_TEXT.RADIO.request("tune|" .. tostring(D.divert.hz) .. "|" .. ("DF beacon " .. tostring(d.name)):gsub("|", "/"))
end

-- Radio > R1155 to DF Mark (v1.24, was "R1155 to Beacon"): the last DF<freq> F10 mark only
-- (the divert beacon: Nearest > Tune Radios > R1155 to Beacon)
function CREW_TEXT.DF.tuneLast()
    local l = CREW_TEXT.DF.lastMark
    if not l then
        if CREW_TEXT.DF.settings().client then
            outTextLocal(CREW_TEXT.DF.settings().sandbox and "Navigator: No DF mark - F10 marks not available in Sandbox mode."
                or "Navigator: No DF mark - F10 marks don't reach a multiplayer client.", 8)
        else
            outTextLocal("Navigator: No DF mark yet. Put a DF<freq> mark on the map (e.g. DF5.5).", 8)
        end
        return
    end
    -- v1.40 (Toni, 19 Dec): a MHz or FM beacon is for a homing radio, not the R1155 - the pilot says which radio
    if l.mod == 1 or l.hz > 20000000 then
        outTextLocal("Navigator: DF beacon on " .. CREW_TEXT.DF.format(l.hz, l.mod) .. " is not for the R1155 - tune your homing radio" ..
            " with the Radio menu.", 8)
        return
    end
    CREW_TEXT.RADIO.request("tune|" .. tostring(l.hz) .. "|" .. l.label:gsub("|", "/"))
end

----------------------------------------------------------------
-- Navigator menu mirror (v2.7). All Navigator F10 calls go through
-- navMenu, which keeps the crew-window copy (id, parent,
-- name, function). The copy is sent to the MosquitoCrew window as text
-- (key "menu", one "id,parent,type,name" line per item); the window sets
-- flag 7721 = id when a button is pressed and we run that item here.
-- Flag 7724 = 1 from the mod asks for the menu to be sent again.
----------------------------------------------------------------
local CREW_MENU = { CMD = "7721", RESEND = "7724" }
local crewMenuItems, crewMenuNextId, crewMenuDirty, crewMenuSentAt = {}, 0, true, -1e9

local function crewMenuAdd(parent, name, isSub, fn, args)
    crewMenuNextId = crewMenuNextId + 1
    crewMenuItems[crewMenuNextId] = { id = crewMenuNextId, parent = parent and parent.crewId or 0,
        name = tostring(name), sub = isSub, fn = fn, args = args }
    crewMenuDirty = true
    return crewMenuNextId
end

local function crewMenuRemove(id)
    if not id or not crewMenuItems[id] then return end
    for cid, it in pairs(crewMenuItems) do
        if it.parent == id then crewMenuRemove(cid) end
    end
    crewMenuItems[id] = nil
    crewMenuDirty = true
end

-- DCSCrew v1.28: no F10 radio menu any more (Other > F10 entries); the crew window / wheel
-- is the menu. navMenu keeps only the window copy above - same tree, same functions, built
-- and rebuilt as before. Middle Way (16 Dec 2026): no F10 calls at all; the tests read the
-- tree through DCSCREW_MENU_TREE_MOSQUITO() (test/*/harness.lua; nobody calls it in DCS).
local navMenu = {}
function navMenu.addSubMenuForGroup(gid, name, parent)
    return { crewId = crewMenuAdd(parent, name, true) }
end
function navMenu.addCommandForGroup(gid, name, parent, fn, ...)
    return { crewId = crewMenuAdd(parent, name, false, fn, { ... }) }
end
function navMenu.removeItemForGroup(gid, path)
    if type(path) == "table" then crewMenuRemove(path.crewId) end
end
function DCSCREW_MENU_TREE_MOSQUITO() return crewMenuItems end

-- v3.22: the window / wheel name of a menu item, one wheel line: commands up to 15
-- characters, submenus 13 (the hook adds " >"). The menu tree keeps the full label.
-- "Kutaisi (360M 10.8 NM, ...)" -> "Kutaisi 11", "Target (index 2)" -> "WP2 Target",
-- "RWY 09 6600ft (wind)" -> "RWY 09 6600 wnd"; anything else longer is cut with "..".
function CREW_TEXT.wheelName(name, isSub)
    local max = isSub and 13 or 15
    local function cut(s, n)
        if #s <= n then return s end
        local c = n - 2
        while c > 1 and (s:byte(c + 1) or 0) >= 0x80 and (s:byte(c + 1) or 0) < 0xC0 do c = c - 1 end   -- whole UTF-8 characters
        return s:sub(1, c) .. ".."
    end
    if #name <= max then return name end
    if name == "R1155 to DF Mark" then return "R1155 DF Mark" end   -- v1.24: 16 characters; the menu tree keeps the full label
    local rwy, len = name:match("^RWY (%d+) (%d+)ft")           -- "RWY 09 6600ft (wind)" -> "RWY 09 6600 wnd"
    if rwy then return cut("RWY " .. rwy .. " " .. len .. (name:find("(wind)", 1, true) and " wnd" or ""), max) end
    local wp, idx = name:match("^(.-) %(index (%d+)%)$")
    if wp then
        local pre = "WP" .. idx
        if wp == pre then return pre end
        return pre .. " " .. cut(wp, max - #pre - 1)
    end
    local base, inner = name:match("^(.-) %((.*)%)$")
    local d = inner and (inner:match("([%d%.]+) NM") or inner:match("([%d%.]+) km"))
    if base and d and tonumber(d) then
        base = base:gsub(" %[%a+%]$", "")
        local ds = string.format("%d", math.floor(tonumber(d) + 0.5))
        return cut(base, max - #ds - 1) .. " " .. ds
    end
    return cut(name, max)
end

local function crewMenuText()
    local ids = {}
    for id in pairs(crewMenuItems) do ids[#ids + 1] = id end
    table.sort(ids)
    local lines = {}
    for _, id in ipairs(ids) do
        local it = crewMenuItems[id]
        lines[#lines + 1] = string.format("%d,%d,%s,%s", it.id, it.parent, it.sub and "s" or "c",
            (CREW_TEXT.wheelName((it.name:gsub("[\r\n]", " ")), it.sub)))
    end
    return table.concat(lines, "\n")
end

local function crewMenuService()
    if not crewModPresent() then crewMenuDirty = true; return end
    local ok, want = pcall(trigger.misc.getUserFlag, CREW_MENU.RESEND)
    if ok and (tonumber(want) or 0) ~= 0 then
        trigger.action.setUserFlag(CREW_MENU.RESEND, 0)
        crewMenuDirty = true
    end
    local now = timer.getTime()
    if crewMenuDirty and not CREW_TEXT.SLOT.idle and now - crewMenuSentAt >= 1 then   -- v3.22: nothing while idle
        crewMenuDirty, crewMenuSentAt = false, now
        crewText(crewMenuText(), "menu")
    end
    local okc, cmd = pcall(trigger.misc.getUserFlag, CREW_MENU.CMD)
    cmd = okc and tonumber(cmd) or 0
    if cmd ~= 0 then
        trigger.action.setUserFlag(CREW_MENU.CMD, 0)
        local it = crewMenuItems[cmd]
        if CREW_TEXT.SLOT.idle then return end   -- v3.22: not our aircraft
        if it and not it.sub and it.fn then
            env.info("Navigator: window command " .. it.name)
            local okr, err = pcall(it.fn, unpack(it.args or {}))
            if not okr then env.error("Navigator: window command '" .. it.name .. "' failed: " .. tostring(err)) end
        else
            outTextLocal("Navigator: that menu item is no longer available", 4)
        end
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(crewMenuService)
    if not ok then env.error("Navigator: window menu error: " .. tostring(err)) end
    return t + 0.2
end, nil, timer.getTime() + 1.1)

----------------------------------------------------------------
-- Player detection / initialization (event-driven AND late-load-safe)
----------------------------------------------------------------
-- initPlayerFromUnit() holds the shared setup that used to live only
-- inside the S_EVENT_PLAYER_ENTER_UNIT handler. It is now called from
-- BOTH the event handler (for slot changes/respawns after this script is
-- running) AND from scanForExistingPlayer() below (for a player already
-- seated in a unit at the moment this script is loaded -- e.g. a late
-- DO SCRIPT FILE call, a delayed load trigger, or a mid-mission load
-- order).
-- v3.22: true for our own type; a unit without a readable type counts as ours (as before)
function CREW_TEXT.SLOT.typeOf(unit)
    local ok, t = pcall(function() return unit:getTypeName() end)
    return (ok and type(t) == "string") and t or nil
end
function CREW_TEXT.SLOT.isOwnType(unit)
    local t = CREW_TEXT.SLOT.typeOf(unit)
    return t == nil or t:upper():find(CREW_TEXT.SLOT.MATCH, 1, true) ~= nil
end

-- v3.22: the player is in another type: menu off, no player, no calls
function CREW_TEXT.SLOT.goIdle(unit)
    local S = CREW_TEXT.SLOT
    local t = tostring(S.typeOf(unit) or "?")
    if CREW_TEXT.VEC and CREW_TEXT.VEC.on then pcall(CREW_TEXT.VEC.stop, "aircraft changed") end
    if stopBombRunSilent then pcall(stopBombRunSilent) end
    if menuRoot and MENU_GROUP_ID then
        pcall(navMenu.removeItemForGroup, MENU_GROUP_ID, menuRoot)
    end
    S.clearMenuState()
    PLAYER_UNIT_NAME, PLAYER_GROUP_NAME, PLAYER_GROUP_ID = nil, nil, nil
    NAV_ACTIVE = false
    if not S.idle or S.idleType ~= t then
        env.info(S.NAME .. ": player in a " .. t .. ", not a " .. S.MATCH .. " - menu removed, idle")
    end
    S.idle, S.idleType = true, t
end

local function initPlayerFromUnit(unit)
    if not unit or not unit:isExist() then return end
    if not CREW_TEXT.SLOT.isOwnType(unit) then CREW_TEXT.SLOT.goIdle(unit); return end   -- v3.22
    CREW_TEXT.SLOT.idle, CREW_TEXT.SLOT.idleType = false, nil

    PLAYER_UNIT_NAME = unit:getName()
    local g = unit:getGroup()
    PLAYER_GROUP_NAME = g and g:getName() or nil
    PLAYER_GROUP_ID   = g and g:getID() or nil

    outTextLocal("Navigator: Player unit = " .. PLAYER_UNIT_NAME, 3)

    -- Remove the previous Navigator menu (respawn / slot change) so we
    -- don't end up with two "Navigator" entries in F10.
    if menuRoot and MENU_GROUP_ID then
        pcall(navMenu.removeItemForGroup, MENU_GROUP_ID, menuRoot)
    end
    CREW_TEXT.SLOT.clearMenuState()

    buildNavigatorMenu()

    if menuSelectRoot and rebuildMarkerMenu then
        rebuildMarkerMenu()
    end
    if menuSelectWpRoot and rebuildWaypointMenu then
        rebuildWaypointMenu()
    end
end

-- menu handles forgotten (the F10 items are already removed)
function CREW_TEXT.SLOT.clearMenuState()
    menuRoot = nil
    menuSelectRoot = nil
    menuSelectWpRoot = nil
    divertMenuRoot = nil
    divertLenMenu = nil
    divertChoiceMenu = nil
    markerMenuItems = {}
    waypointMenuItems = {}
    divertLenItems = {}
    divertAirfieldItems = {}
    if CREW_TEXT.VEC then CREW_TEXT.VEC.menu, CREW_TEXT.VEC.items = nil, {} end   -- v3.21
    menuBuilt = false
    MENU_GROUP_ID = nil
    activeMarker = nil
    -- markers{} is kept: F10 map marks survive a respawn.
end

local PlayerHandler = {}

function PlayerHandler:onEvent(event)
    if event.id == world.event.S_EVENT_PLAYER_ENTER_UNIT then
        local unit = event.initiator
        if unit and unit:isExist() then
            initPlayerFromUnit(unit)
        end

    elseif event.id == world.event.S_EVENT_PLAYER_LEAVE_UNIT then
        PLAYER_UNIT_NAME  = nil
        PLAYER_GROUP_NAME = nil
        PLAYER_GROUP_ID   = nil
        NAV_ACTIVE        = false
        if stopBombRunSilent then stopBombRunSilent() end

        env.info("Navigator: Player left unit")
    end
end

world.addEventHandler(PlayerHandler)

----------------------------------------------------------------
-- Late-load player scan (MIST-based)
----------------------------------------------------------------
-- If this script loads AFTER the player has already spawned into a unit,
-- S_EVENT_PLAYER_ENTER_UNIT already fired (before we were listening) and
-- will not fire again for that same occupancy, so PLAYER_UNIT_NAME would
-- otherwise stay nil for the rest of the mission. MIST maintains
-- mist.DBs.humansByName, a live table keyed by unit name containing every
-- unit currently occupied by a human player, kept current by MIST's own
-- internal scheduler. We scan that table once, shortly after load, to
-- pick up a player who is already seated.
-- v3.22: world.getPlayer() first (single player), then MIST's list; a unit
-- of our own type wins, else the first human unit of another type (-> idle).
local function findExistingPlayerUnit()
    local cands = {}
    local okW, wp = pcall(function() return world.getPlayer and world.getPlayer() end)
    if okW and wp then cands[#cands + 1] = wp end
    if mist and mist.DBs and mist.DBs.humansByName then
        for unitName, _ in pairs(mist.DBs.humansByName) do
            cands[#cands + 1] = Unit.getByName(unitName)
        end
    end
    local other
    for _, u in ipairs(cands) do
        local ok, human = pcall(function() return u and u:isExist() and u:getPlayerName() end)
        if ok and human then
            if CREW_TEXT.SLOT.isOwnType(u) then return u end
            other = other or u
        end
    end
    return other
end

-- force (v3.22, re-scan): look again even if a player unit is known; true when one was found
local function scanForExistingPlayer(force)
    -- Don't clobber a player who already entered via the event handler
    -- (e.g. if S_EVENT_PLAYER_ENTER_UNIT happened to fire between load
    -- and this scan running).
    if PLAYER_UNIT_NAME and not force then return true end

    local u = findExistingPlayerUnit()
    if u then
        initPlayerFromUnit(u)
        return true
    end
    return false
end

-- MIST's humansByName table is populated by MIST's own scheduler shortly
-- after MIST itself loads, so we give it a brief delay before scanning
-- rather than checking on the very same frame this script executes.
timer.scheduleFunction(function(_, time)
    scanForExistingPlayer()
    return nil -- run once, do not reschedule
end, nil, timer.getTime() + 2)

-- v3.22: re-scan when the hook bumps the RESCAN flag (slot change); retried
-- once a second for up to 10 s until a human unit is found
function CREW_TEXT.SLOT.poll(t)
    local S = CREW_TEXT.SLOT
    local ok, v = pcall(trigger.misc.getUserFlag, S.RESCAN)
    v = ok and tonumber(v) or 0
    if S.last == nil then
        S.last = v
    elseif v ~= S.last then
        S.last, S.pending = v, t + 10
        env.info(S.NAME .. ": re-scan for the player (flag " .. S.RESCAN .. " = " .. v .. ")")
    end
    if S.pending then
        local found = scanForExistingPlayer(true)
        if found or t >= S.pending then S.pending = nil end
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(CREW_TEXT.SLOT.poll, t)
    if not ok then env.error("Navigator: re-scan error: " .. tostring(err)) end
    return t + 1
end, nil, timer.getTime() + 1.5)

----------------------------------------------------------------
-- Voice lines (v2.5): through the MosquitoCrew mod if it's running,
-- otherwise from the .miz (Sounds/Navigator/...).
-- Ids must match SOUND_IDS in MosquitoCrew_hook.lua.
----------------------------------------------------------------
local CREW_FLAGS = { SOUND = "7720", PRESENT = "7725" }
local CREW_SOUND_IDS = {
    ["bombs_away.ogg"] = 1, ["Turn Left for Track.ogg"] = 2, ["Turn Right for Track.ogg"] = 3,
    ["Left Pedal Boss.ogg"] = 4, ["Right Pedal Boss.ogg"] = 5,
    ["alt_on.ogg"] = 6, ["alt_50_high.ogg"] = 7, ["alt_100_high.ogg"] = 8, ["alt_200_high.ogg"] = 9,
    ["alt_over200_high_1.ogg"] = 10, ["alt_50_low.ogg"] = 11, ["alt_100_low.ogg"] = 12,
    ["alt_200_low.ogg"] = 13, ["alt_over200_low_1.ogg"] = 14,
    ["spd_on.ogg"] = 15, ["spd_10_fast.ogg"] = 16, ["spd_20_fast.ogg"] = 17, ["spd_over20_fast_1.ogg"] = 18,
    ["spd_10_slow.ogg"] = 19, ["spd_20_slow.ogg"] = 20, ["spd_over20_slow_1.ogg"] = 21,
    ["10_height above.ogg"] = 22, ["5_height above.ogg"] = 23,
    ["prepare_to_drop.ogg"] = 24, ["drop_now_short.ogg"] = 25,
    ["fuel_low.ogg"] = 26, ["fuel_short.ogg"] = 27, ["fuel_calc.ogg"] = 28,
    ["we_hit.ogg"] = 29,   -- v3.22
}
local CREW_QUEUE_MAX = 3      -- older lines are dropped if more pile up
local CREW_STALE_S   = 6      -- a line not sent within 6 s is dropped
local crewQueue = {}

local function crewPresent()
    local ok, v = pcall(trigger.misc.getUserFlag, CREW_FLAGS.PRESENT)
    return ok and (tonumber(v) or 0) > 0
end

local function navSound(file)
    local id = CREW_SOUND_IDS[file]
    if id and crewPresent() then
        crewQueue[#crewQueue + 1] = { id = id, t = timer.getTime() }
        while #crewQueue > CREW_QUEUE_MAX do table.remove(crewQueue, 1) end
    else
        trigger.action.outSound("Sounds/Navigator/" .. file)
    end
end

----------------------------------------------------------------
-- v3.22: damage. S_EVENT_HIT on the player unit: "We're hit" (sound id 29,
-- we_hit.ogg), at most once per HIT_GAP s (Settings > Threat Calls).
-- v3.23: the failure-event list in Status > Damage was removed. DCS's
-- failure events give no failure name (only "human failure"), so the
-- list told the crew nothing.
----------------------------------------------------------------
CREW_TEXT.DMG = { HIT_GAP = 10, lastHit = -1e9 }

-- S_EVENT_HIT on us (called from the threat handler): true when "We're hit"
-- was called or was called less than HIT_GAP s ago (no "Taking fire" then)
function CREW_TEXT.DMG.weHit()
    local D = CREW_TEXT.DMG
    local now = timer.getTime()
    if now - D.lastHit < D.HIT_GAP then return true end
    D.lastHit = now
    outTextLocal("Navigator: We're hit", 5)
    navSound("we_hit.ogg")
    env.info("Navigator: we're hit")
    return true
end

----------------------------------------------------------------
-- Threat call-outs (v3.4): "Taking fire" and "Enemy aircraft at our
-- N o'clock (high/low)". One table (the main chunk is at Lua's 200-local
-- limit). Settings > Toggle Threat Calls. Spotting is an approximation:
-- enemy aircraft in the air within SPOT_RANGE with terrain line of sight
-- (land.isVisible); clouds, sun and the AI's real detection are not used.
----------------------------------------------------------------
CREW_TEXT.THREAT = {
    on = true,
    SPOT_RANGE = 6000,     -- m, enemy aircraft closer than this are called
    SPOT_POLL = 2,         -- s between scans
    SPOT_GAP = 8,          -- s, no two aircraft calls closer together
    SPOT_REPEAT = 30,      -- s, a contact is called again if its clock moved 2+ hours
    SPOT_LOST = 60,        -- s out of sight before it counts as a new contact
    FIRE_RANGE = 5000,     -- m, an enemy that starts shooting this close = taking fire
    FIRE_GAP = 20,         -- s between "Taking fire" calls
    HIGH_LOW_DEG = 7,      -- elevation angle for "high" / "low"
    contacts = {}, lastSpot = -1e9, lastFire = -1e9,
}

function CREW_TEXT.THREAT.voice(name)
    if crewModPresent() then
        crewText(name, "say")
    else
        trigger.action.outSound("Sounds/Navigator/" .. name .. ".ogg")
    end
end

-- clock position (1-12) and "high"/"low"/nil of point q seen from unit u
function CREW_TEXT.THREAT.clock(u, q)
    local pos = u:getPosition()
    local p = pos.p
    local hdg = math.atan2(pos.x.z, pos.x.x)
    local dx, dz, dy = q.x - p.x, q.z - p.z, q.y - p.y
    local rel = (math.deg(math.atan2(dz, dx) - hdg)) % 360
    local c = math.floor(rel / 30 + 0.5) % 12
    if c == 0 then c = 12 end
    local horiz = math.sqrt(dx * dx + dz * dz)
    local elev = math.deg(math.atan2(dy, math.max(horiz, 1)))
    local T = CREW_TEXT.THREAT
    local level = (elev > T.HIGH_LOW_DEG and "high") or (elev < -T.HIGH_LOW_DEG and "low") or nil
    return c, level, math.sqrt(horiz * horiz + dy * dy)
end

function CREW_TEXT.THREAT.distText(m)
    if USE_NAUTICAL_MILES then return string.format("%.1f miles", m / M_PER_NM) end
    return string.format("%.1f km", m / 1000)
end

function CREW_TEXT.THREAT.isEnemy(obj)
    local mine = getPlayerCoalition()
    if not obj or not mine then return false end
    local ok, c = pcall(function() return obj:getCoalition() end)
    return ok and c ~= nil and c ~= 0 and c ~= mine
end

function CREW_TEXT.THREAT.takingFire(src)
    local T = CREW_TEXT.THREAT
    local now = timer.getTime()
    if not T.on or now - T.lastFire < T.FIRE_GAP then return end
    local u = getPlayerUnit()
    if not u then return end
    T.lastFire = now
    local where = ""
    local okP, q = pcall(function() return src and src:getPoint() end)
    if okP and q then
        local c, level = T.clock(u, q)
        where = string.format(" - %d o'clock%s", c, level and (" " .. level) or "")
    end
    outTextLocal("Navigator: Taking fire" .. where .. "!", 6)
    T.voice("taking_fire")
end

function CREW_TEXT.THREAT.onEvent(e)
    local T = CREW_TEXT.THREAT
    if not T.on or not PLAYER_UNIT_NAME or not e then return end
    local function isMe(obj)
        local ok, n = pcall(function() return obj and obj:getName() end)
        return ok and n == PLAYER_UNIT_NAME
    end
    local ev = world.event
    if e.id == ev.S_EVENT_SHOT and T.isEnemy(e.initiator) and e.weapon then
        local ok, tgt = pcall(function() return e.weapon:getTarget() end)
        if ok and isMe(tgt) then T.takingFire(e.initiator) end
    elseif e.id == ev.S_EVENT_HIT and isMe(e.target) then
        if CREW_TEXT.DMG.weHit() then return end   -- v3.22: "We're hit" covers the hit
        if not e.initiator or T.isEnemy(e.initiator) then T.takingFire(e.initiator) end
    elseif e.id == ev.S_EVENT_SHOOTING_START and T.isEnemy(e.initiator) then
        local u = getPlayerUnit()
        local okP, q = pcall(function() return e.initiator:getPoint() end)
        if u and okP and q then
            local p = u:getPoint()
            local dx, dy, dz = q.x - p.x, q.y - p.y, q.z - p.z
            if dx * dx + dy * dy + dz * dz <= T.FIRE_RANGE * T.FIRE_RANGE then T.takingFire(e.initiator) end
        end
    end
end

world.addEventHandler({ onEvent = function(_, e)
    local ok, err = pcall(CREW_TEXT.THREAT.onEvent, e)
    if not ok then env.error("Navigator: threat call error: " .. tostring(err)) end
end })

-- Scan for enemy aircraft and call the nearest new (or moved) one.
function CREW_TEXT.THREAT.scan()
    local T = CREW_TEXT.THREAT
    local u = getPlayerUnit()
    local mine = getPlayerCoalition()
    if not T.on or not u or not mine or not (coalition.getGroups and land.isVisible and Group) then return end
    local now = timer.getTime()
    local p = u:getPoint()
    if not p then return end   -- v1.43: no own point yet (client / sandbox world)
    local eye = { x = p.x, y = p.y + 2, z = p.z }
    local best
    for _, coa in ipairs({ 1, 2 }) do
        if coa ~= mine then
            for _, cat in ipairs({ Group.Category.AIRPLANE, Group.Category.HELICOPTER }) do
                for _, g in ipairs(coalition.getGroups(coa, cat) or {}) do
                    for _, eu in ipairs(g:getUnits() or {}) do
                        local okS, name, q, air = pcall(function()
                            if not eu:isExist() or (eu.isActive and not eu:isActive()) then return nil end
                            return eu:getName(), eu:getPoint(), eu:inAir()
                        end)
                        if okS and name and q and air then
                            local dx, dy, dz = q.x - p.x, q.y - p.y, q.z - p.z
                            local d2 = dx * dx + dy * dy + dz * dz
                            if d2 <= T.SPOT_RANGE * T.SPOT_RANGE and land.isVisible(eye, q) then
                                local c, level, dist = T.clock(u, q)
                                local k = T.contacts[name]
                                if not k or now - k.seen > T.SPOT_LOST then
                                    k = { said = nil, clock = nil }
                                    T.contacts[name] = k
                                end
                                k.seen = now
                                local moved = k.clock and math.min((c - k.clock) % 12, (k.clock - c) % 12) >= 2
                                local due = not k.said or (moved and now - k.said >= T.SPOT_REPEAT)
                                if due and (not best or dist < best.dist) then
                                    best = { k = k, c = c, level = level, dist = dist }
                                end
                            end
                        end
                    end
                end
            end
        end
    end
    if best and now - T.lastSpot >= T.SPOT_GAP then
        T.lastSpot = now
        best.k.said, best.k.clock = now, best.c
        outTextLocal(string.format("Navigator: Enemy aircraft, %d o'clock%s, %s", best.c,
            best.level and (" " .. best.level) or "", T.distText(best.dist)), 6)
        T.voice("bandit_" .. best.c .. (best.level and ("_" .. best.level) or ""))
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(CREW_TEXT.THREAT.scan)
    if not ok then env.error("Navigator: aircraft spotting error: " .. tostring(err)) end
    return t + CREW_TEXT.THREAT.SPOT_POLL
end, nil, timer.getTime() + 3)

----------------------------------------------------------------
-- Drop cue (v2.8). LEAD_S = seconds from the start of the file to the
-- final "now"; the cue starts that long before release. With the mod the
-- release time (model time, ms) goes in flag 7727 and the mod times the
-- start itself (its own .cue file can override LEAD_S); without the mod it
-- is played from the .miz here. If there's less than LEAD_S left, the
-- short "now, now, NOW!" is used.
----------------------------------------------------------------
local DROP_CUE = { FLAG = "7727", FILE = "prepare_to_drop.ogg", LEAD_S = 5.01,
                   SHORT_FILE = "drop_now_short.ogg", SHORT_LEAD_S = 1.76, LATE_S = 0.4 }
local dropCue = { sentMs = nil, fallback = nil }

local function dropCueReset()
    dropCue.sentMs, dropCue.fallback = nil, nil
    pcall(trigger.action.setUserFlag, DROP_CUE.FLAG, 0)
end

-- ttd = seconds to release. Returns seconds until it must run again (only
-- for the no-mod path, to hit the start moment), or nil.
local function dropCueUpdate(ttd)
    if crewPresent() then
        local ms = math.floor((timer.getTime() + ttd) * 1000 + 0.5)
        if not dropCue.sentMs or math.abs(ms - dropCue.sentMs) >= 20 then
            trigger.action.setUserFlag(DROP_CUE.FLAG, ms)
            dropCue.sentMs = ms
        end
        return nil
    end
    if dropCue.fallback == "done" then return nil end
    dropCue.fallback = dropCue.fallback or "full"
    if dropCue.fallback == "full" then
        if ttd > DROP_CUE.LEAD_S + 0.05 then return ttd - DROP_CUE.LEAD_S end
        if ttd >= DROP_CUE.LEAD_S - DROP_CUE.LATE_S then
            trigger.action.outSound("Sounds/Navigator/" .. DROP_CUE.FILE)
            dropCue.fallback = "done"
            return nil
        end
        dropCue.fallback = "short"
    end
    if ttd > DROP_CUE.SHORT_LEAD_S + 0.05 then return ttd - DROP_CUE.SHORT_LEAD_S end
    if ttd >= DROP_CUE.SHORT_LEAD_S - DROP_CUE.LATE_S then
        trigger.action.outSound("Sounds/Navigator/" .. DROP_CUE.SHORT_FILE)
    end
    dropCue.fallback = "done"
    return nil
end

-- Sends one queued line at a time; the mod clears flag 7720 when it has
-- taken the request, so nothing is overwritten.
timer.scheduleFunction(function(_, t)
    while crewQueue[1] and t - crewQueue[1].t > CREW_STALE_S do table.remove(crewQueue, 1) end
    if crewQueue[1] then
        local ok, cur = pcall(trigger.misc.getUserFlag, CREW_FLAGS.SOUND)
        if ok and (tonumber(cur) or 0) == 0 then
            trigger.action.setUserFlag(CREW_FLAGS.SOUND, table.remove(crewQueue, 1).id)
        end
    end
    return t + 0.2
end, nil, timer.getTime() + 1)

----------------------------------------------------------------
-- Heading reference (v2.3): grid -> true -> magnetic
----------------------------------------------------------------
-- DCS x/z axes point to map-grid north/east. Grid north differs from true
-- north by the map's convergence angle, which we measure with coord.LOtoLL /
-- coord.LLtoLO. Magnetic variation comes from DCS's magvar model via the
-- MosquitoMagVar.lua hook (v1.1+). Hooks can't see mission-script variables,
-- so both sides talk through mission flags (integers):
--   Navigator -> hook: LAT = (lat+90)*1e5, LON = (lon+180)*1e5, DATE = year*100+month
--   hook -> Navigator: DECL = decl*100 + 100000 (deg, east +), BEAT = counter
-- The flag numbers must match MosquitoMagVar.lua.
local MAGVAR_FLAGS = { LAT = "7710", LON = "7711", DATE = "7712", DECL = "7713", BEAT = "7714" }
local MAGVAR_DECL_OFFSET = 100000

-- Fallback variation (deg, east +) if the hook is not installed. Values as
-- used by MOOSE UTILS.GetMagneticDeclination; one number per map.
local MAGVAR_FALLBACK = {
    Normandy = -10, TheChannel = -10, Caucasus = 6, Nevada = 12,
    PersianGulf = 2, Syria = 5, MarianaIslands = 2, Falklands = 12,
    SinaiMap = 4.8, Sinai = 4.8, Kola = 15, Afghanistan = 3, Iraq = 4.4,
    GermanyCW = 0.1,
}
local MAGVAR_HOOK_MAX_AGE_S = 120   -- older hook values are treated as stale
local MAGVAR_REQ_INTERVAL_S = 10

local function getMissionDate()
    local d = env and env.mission and env.mission.date
    if type(d) == "table" then return d.Year or 1944, d.Month or 6, d.Day or 1 end
    return 1944, 6, 1
end

-- Angle (deg) to ADD to a grid bearing to get a true bearing at pos.
local function getGridToTrueDeg(pos)
    if not (pos and coord and coord.LOtoLL and coord.LLtoLO) then return 0 end
    local ok, corr = pcall(function()
        local lat, lon = coord.LOtoLL(pos)
        local n = coord.LLtoLO(lat + 0.1, lon, 0)
        -- grid bearing of true north; true = grid - that
        return -math.deg(math.atan2(n.z - pos.z, n.x - pos.x))
    end)
    if ok and corr then return corr end
    return 0
end

-- Hook heartbeat: the hook bumps the BEAT flag each time it answers.
local magBeatLast, magBeatTime = 0, nil
local function checkMagBeat()
    local ok, beat = pcall(trigger.misc.getUserFlag, MAGVAR_FLAGS.BEAT)
    beat = ok and tonumber(beat) or 0
    if beat ~= 0 and beat ~= magBeatLast then
        magBeatLast, magBeatTime = beat, timer.getTime()
    end
end

-- Variation in deg (east +), plus a short description of where it came from.
local function getMagVar()
    checkMagBeat()
    if magBeatTime and (timer.getTime() - magBeatTime) <= MAGVAR_HOOK_MAX_AGE_S then
        local ok, raw = pcall(trigger.misc.getUserFlag, MAGVAR_FLAGS.DECL)
        raw = ok and tonumber(raw) or 0
        if raw ~= 0 then
            return (raw - MAGVAR_DECL_OFFSET) / 100,
                   string.format("DCS model, %d", (getMissionDate()))
        end
    end
    local theatre = env and env.mission and env.mission.theatre or "?"
    local fb = MAGVAR_FALLBACK[theatre]
    if fb then return fb, "map estimate - no data from MosquitoMagVar hook" end
    return 0, "unknown map - no data from MosquitoMagVar hook"
end

local function formatVar(decl)
    if math.abs(decl) < 0.05 then return "0.0°" end
    return string.format("%.1f°%s", math.abs(decl), decl >= 0 and "E" or "W")
end

-- Grid bearing (deg) -> displayed bearing (deg) and its suffix ("T"/"M").
local function toDisplayBearing(gridDeg, pos)
    local b = gridDeg + getGridToTrueDeg(pos)
    local suffix = "T"
    if HEADING_MAGNETIC then
        local decl = getMagVar()
        b = b - decl                      -- magnetic = true - east variation
        suffix = "M"
    end
    return (b % 360 + 360) % 360, suffix
end

local function fmtBearing(gridDeg, pos)
    local b, sfx = toDisplayBearing(gridDeg, pos)
    local r = math.floor(b + 0.5) % 360
    if r == 0 then r = 360 end
    return string.format("%03d°%s", r, sfx)
end

-- Publish our position for the hook every few seconds.
timer.scheduleFunction(function(_, t)
    local ok = pcall(function()
        local u = getPlayerUnit()
        if u and coord and coord.LOtoLL then
            local lat, lon = coord.LOtoLL(u:getPoint())
            local y, mo = getMissionDate()
            trigger.action.setUserFlag(MAGVAR_FLAGS.LAT,  math.floor((lat + 90)  * 1e5 + 0.5))
            trigger.action.setUserFlag(MAGVAR_FLAGS.LON,  math.floor((lon + 180) * 1e5 + 0.5))
            trigger.action.setUserFlag(MAGVAR_FLAGS.DATE, y * 100 + mo)
        end
        checkMagBeat()
    end)
    return t + MAGVAR_REQ_INTERVAL_S
end, nil, timer.getTime() + 3)

----------------------------------------------------------------
-- Position / velocity helpers
----------------------------------------------------------------
local function getPlayerGroundTrackAndSpeed()
    local u = getPlayerUnit()
    if not u then return nil, nil end
    local v = u:getVelocity()

    local vx = v.x
    local vz = v.z

    local speed_mps = math.sqrt(vx * vx + vz * vz)
    local speed_kts = speed_mps * MPS_TO_KTS

    local track_deg = math.deg(math.atan2(vz, vx))
    if track_deg < 0 then track_deg = track_deg + 360 end

    return track_deg, speed_kts
end

------Player AGL----
local function getPlayerAGL_ft()
  local p = getPlayerPos()
  if not p then return nil end
  local ground_msl = land.getHeight({ x = p.x, y = p.z }) -- terrain height MSL [web:88]
  return (p.y - ground_msl) * AGL_FT_PER_M
end

----------------------------------------------------------------
-- Weather: wind & OAT at player
----------------------------------------------------------------
local function getWindAndOATAtPlayer()
    local p = getPlayerPos()
    if not p then
        outTextLocal("Navigator WX: No player unit detected", 5)
        return
    end

    local windVec = atmosphere.getWind(p)
    local windSpeed_mps = math.sqrt(windVec.x^2 + windVec.y^2 + windVec.z^2)
    local windSpeed_kts = windSpeed_mps * MPS_TO_KTS

    local windDirFrom = math.deg(math.atan2(windVec.z, windVec.x))
    if windDirFrom < 0 then windDirFrom = windDirFrom + 360 end
    windDirFrom = (windDirFrom + 180) % 360

    local tempK, pressurePa = atmosphere.getTemperatureAndPressure(p)
    local tempC = tempK - 273.15
    local alt_ft = p.y * M_TO_FT

    local _, qnhPa = atmosphere.getTemperatureAndPressure({x=p.x, y=0, z=p.z})
    local qnh_hPa = qnhPa * 0.01
    local qnh_inHg = qnh_hPa * 0.02953
    local magDecl, magSrc = getMagVar()

    local msg = string.format(
        "Navigator WX\nTrue Alt: %s\nWind: %s / %.0f kt\nOAT: %.1f °C\nQNH: %.1f hPa / %.2f inHg / %.0f mmHg\nVar: %s (%s)",
        UNITS.altText(alt_ft),             -- DCSCrew 1.09: ft / m (Metric/Imperial)
        fmtBearing(windDirFrom, p),
        windSpeed_kts,
        tempC,
        qnh_hPa,
        qnh_inHg,
        qnh_hPa * 0.750062,
        formatVar(magDecl),
        magSrc
    )

    -- v3.13 cloud and visibility. DCS gives scripts no in-flight reading of
    -- either, so this is the mission's weather (env.mission.weather), which
    -- is the same everywhere on the map; "above ground" uses the terrain
    -- under the aircraft. Preset layers (hundreds of ft, at the preset's own
    -- base) from DCS Real Weather's preset table; the whole stack is assumed
    -- to move with the mission's cloud base.
    local wx = env and env.mission and env.mission.weather
    if type(wx) == "table" then
        local PRESETS = {
            Preset1 = "FEW070", Preset2 = "FEW080 SCT230", Preset3 = "SCT080 FEW210", Preset4 = "SCT080 SCT240",
            Preset5 = "SCT140 FEW270 BKN400", Preset6 = "SCT080 FEW400", Preset7 = "BKN075 SCT210 SCT400",
            Preset8 = "SCT180 FEW360 FEW400", Preset9 = "BKN075 SCT200 FEW410", Preset10 = "SCT180 FEW360 FEW400",
            Preset11 = "BKN180 BKN320 FEW410", Preset12 = "BKN120 SCT220 FEW410", Preset13 = "BKN120 BKN260 FEW410",
            Preset14 = "BKN070 FEW410", Preset15 = "SCT140 BKN240 FEW400", Preset16 = "BKN140 BKN280 FEW400",
            Preset17 = "BKN070 BKN200 BKN320", Preset18 = "BKN130 BKN250 BKN380", Preset19 = "OVC090 BKN230 BKN310",
            Preset20 = "BKN130 BKN280 FEW380", Preset21 = "BKN070 OVC170", Preset22 = "OVC070 BKN170",
            Preset23 = "OVC110 BKN180 SCT320", Preset24 = "OVC030 OVC170 BKN340", Preset25 = "OVC120 OVC220 OVC400",
            Preset26 = "OVC090 BKN230 SCT320", Preset27 = "OVC080 BKN250 BKN340",
            RainyPreset1 = "OVC030 OVC280 FEW400 RA", RainyPreset2 = "OVC030 SCT180 FEW400 RA",
            RainyPreset3 = "OVC060 OVC190 SCT340 RA", RainyPreset4 = "SCT080 FEW360 -RA",
            RainyPreset5 = "BKN070 BKN200 BKN320 -RA", RainyPreset6 = "OVC090 BKN230 BKN310 -RA",
            NEWRAINPRESET4 = "SCT080 SCT120 RA",
        }
        local okG, gH = pcall(land.getHeight, { x = p.x, y = p.z })
        local ground_ft = (okG and type(gH) == "number" and gH or 0) * M_TO_FT
        local function ft(n) return UNITS.altText(n, 100, 10) end   -- nearest 100 ft / 10 m
        local function dist(m)
            if m >= 50000 then return USE_NAUTICAL_MILES and "27 NM+" or "50 km+" end
            if USE_NAUTICAL_MILES then return string.format("%.1f NM", m / M_PER_NM) end
            return m < 5000 and string.format("%.1f km", m / 1000) or string.format("%.0f km", m / 1000)
        end
        local cl = type(wx.clouds) == "table" and wx.clouds or {}
        local base_ft = (tonumber(cl.base) or 0) * M_TO_FT
        local layers, precip = {}, nil
        local preset = cl.preset and PRESETS[cl.preset]
        if preset then
            local shift
            for cov, h, rain in preset:gmatch("(%u%u%u)(%d%d%d)") do
                local hft = tonumber(h) * 100
                shift = shift or (base_ft - hft)
                layers[#layers + 1] = { cov = cov, base = hft + shift }
            end
            precip = preset:match("%-RA") and "light rain" or (preset:match(" RA") and "rain") or nil
        else
            local d = tonumber(cl.density) or 0
            if d > 0 then
                local cov = d <= 2 and "FEW" or (d <= 5 and "SCT" or (d <= 8 and "BKN" or "OVC"))
                layers[1] = { cov = cov, base = base_ft, top = base_ft + (tonumber(cl.thickness) or 0) * M_TO_FT }
            end
            local pr = tonumber(cl.iprecptns) or 0
            precip = ({ [1] = "rain", [2] = "thunderstorm", [3] = "snow", [4] = "snowstorm" })[pr]
        end
        local cloudLine
        if #layers == 0 and cl.preset and not preset then
            cloudLine = string.format("Cloud: preset %s, base %s (%s above ground here)", tostring(cl.preset),
                ft(base_ft), ft(math.max(0, base_ft - ground_ft)))
        elseif #layers == 0 then
            cloudLine = "Cloud: clear"
        else
            local low = layers[1]
            cloudLine = string.format("Cloud: %s %s (%s above ground here%s)", low.cov, ft(low.base),
                ft(math.max(0, low.base - ground_ft)),
                low.base > alt_ft and string.format(", %s above you", ft(low.base - alt_ft))
                    or string.format(", %s below you", ft(alt_ft - low.base)))
            local ceil
            for _, l in ipairs(layers) do if l.cov == "BKN" or l.cov == "OVC" then ceil = l; break end end
            cloudLine = cloudLine .. "\nCeiling: " .. (ceil and string.format("%s (%s above ground)", ft(ceil.base),
                ft(math.max(0, ceil.base - ground_ft))) or "none")
            if #layers > 1 then
                local more = {}
                for i = 2, #layers do more[#more + 1] = layers[i].cov .. " " .. ft(layers[i].base) end
                cloudLine = cloudLine .. "\nAbove: " .. table.concat(more, ", ")
            elseif low.top then
                cloudLine = cloudLine .. "\nTops: " .. ft(low.top)
            end
        end
        local visM = type(wx.visibility) == "table" and tonumber(wx.visibility.distance) or nil
        local visLine = "Visibility: " .. (visM and dist(visM) or "?")
        local fog = type(wx.fog) == "table" and wx.fog or nil
        if wx.enable_fog and fog and (tonumber(fog.visibility) or 0) > 0 then
            local top_ft = (tonumber(fog.thickness) or 0) * M_TO_FT
            visLine = visLine .. string.format("; fog up to %s, %s in it%s", ft(top_ft), dist(tonumber(fog.visibility)),
                (alt_ft - ground_ft) <= top_ft and " (you are in it)" or "")
        end
        if wx.enable_dust and tonumber(wx.dust_density) then
            visLine = visLine .. "; dust, " .. dist(tonumber(wx.dust_density))
        end
        if precip then visLine = visLine .. "; " .. precip end
        msg = msg .. "\n" .. cloudLine .. "\n" .. visLine .. "\n(mission weather)"
    end

    outTextLocal(msg, 10)

end

----------------------------------------------------------------
-- Fuel helpers
----------------------------------------------------------------
local function sampleFuelBurn()
    local u = getPlayerUnit()
    if not u then
        lastFuelSampleFrac  = nil
        lastFuelSampleTime  = nil
        fuelBurnFracPerHour = nil
        return
    end

    local now = timer.getTime()
    local f   = u:getFuel()

    if lastFuelSampleFrac and lastFuelSampleTime then
        local dt = now - lastFuelSampleTime
        if dt >= 180 then
            local df = lastFuelSampleFrac - f
            if df > 0 then
                local fracPerSec      = df / dt
                fuelBurnFracPerHour   = fracPerSec * 3600
            end
            lastFuelSampleFrac = f
            lastFuelSampleTime = now
            return
        end
    end

    if not lastFuelSampleFrac or not lastFuelSampleTime then
        lastFuelSampleFrac = f
        lastFuelSampleTime = now
    end
end

local function estimateFuelAtTargetFraction(dist_m, gs_kts)
    local u = getPlayerUnit()
    if not u then return nil end

    local fNow = u:getFuel()
    if not fNow then return nil end
    if not fuelBurnFracPerHour or fuelBurnFracPerHour <= 0 then return nil end
    if not gs_kts or gs_kts <= 1 then return nil end

    local dist_nm = dist_m / M_PER_NM
    local ete_hr  = dist_nm / gs_kts

    local burnFrac = fuelBurnFracPerHour * ete_hr
    local fAtTgt   = fNow - burnFrac

    return fAtTgt, ete_hr
end

local function estimateEnduranceHours()
    local u = getPlayerUnit()
    if not u then return nil end

    local fNow = u:getFuel()
    if not fNow then return nil end
    if not fuelBurnFracPerHour or fuelBurnFracPerHour <= 0 then return nil end

    return fNow / fuelBurnFracPerHour
end


----------------------------------------------------------------
-- Weapons / ammo helper
----------------------------------------------------------------
local function showPlayerAmmo()
    local u = getPlayerUnit()
    if not u then
        outTextLocal("Navigator Weapons: No player aircraft detected", 5)
        return
    end

    local ammo = u:getAmmo()
    if not ammo or #ammo == 0 then
        outTextLocal("Navigator Weapons: No ammo data available", 5)
        return
    end

    local lines = {}
    lines[#lines+1] = "Navigator Weapons"

    for _, entry in ipairs(ammo) do
        local count = entry.count or 0
        local desc  = entry.desc or {}
        local typeName = desc.typeName or "UNKNOWN"
        lines[#lines+1] = string.format("%d x %s", count, typeName)
    end

    local msg = table.concat(lines, "\n")
    outTextLocal(msg, 10)
end

----------------------------------------------------------------
-- Airfield / divert helpers
----------------------------------------------------------------
local function getMaxRunwayLengthM(airbase)
    local runways = airbase:getRunways()
    if not runways then return 0 end
    local maxLen = 0
    for i = 1, #runways do
        local rw = runways[i]
        if rw.length and rw.length > maxLen then
            maxLen = rw.length
        end
    end
    return maxLen
end

local function findNearestFriendlyAirfields(minRunwayFt, maxCount)
    local result = {}

    local playerPos = getPlayerPos()
    if not playerPos then return result end

    local coa = getPlayerCoalition()
    if not coa then return result end

    local airbases = coalition.getAirbases(coa)
    local minRwyM = minRunwayFt * FT_TO_M

    for _, ab in ipairs(airbases) do
        local desc = ab:getDesc()
        if desc and desc.category == Airbase.Category.AIRDROME then
            local maxLenM = getMaxRunwayLengthM(ab)
            if maxLenM >= minRwyM then
                local abPos = ab:getPoint()
                local dx = abPos.z - playerPos.z
                local dz = abPos.x - playerPos.x
                local dist = math.sqrt(dx*dx + dz*dz)
                table.insert(result, {
                    airbase = ab,
                    pos     = abPos,
                    dist    = dist
                })
            end
        end
    end

    table.sort(result, function(a, b) return a.dist < b.dist end)

    local trimmed = {}
    local limit = math.min(maxCount or 5, #result)
    for i = 1, limit do
        trimmed[i] = result[i]
    end
    return trimmed
end

local function clearDivertAirfieldEntries()
    if divertChoiceMenu then
        for _, path in pairs(divertAirfieldItems) do
            navMenu.removeItemForGroup(PLAYER_GROUP_ID, path)
        end
        divertAirfieldItems = {}
    end
end

local function setDivertTarget(airbase, pos)
    if not pos then
        outTextLocal("Navigator: Divert error (no airfield position)", 5)
        return
    end

    nearestMarkIdCounter = nearestMarkIdCounter + 1
    local markId = nearestMarkIdCounter

    if lastNearestMarkId then
        trigger.action.removeMark(lastNearestMarkId)
    end

    if PLAYER_GROUP_ID then
        trigger.action.markToGroup(markId, "Nearest", pos, PLAYER_GROUP_ID, false, "")
    else
        trigger.action.markToAll(markId, "Nearest", pos, true, "")
    end

    lastNearestMarkId = markId
    local okId, abId = pcall(function() return airbase:getID() end)
    CREW_TEXT.RADIO.divert = { id = okId and abId or nil, name = airbase:getName(), ab = airbase }   -- v3.17: ab for vectors

    activeMarker = {
        id  = markId,
        pos = pos,
        txt = "Nearest",
        tag = "NEAREST"
    }
    if CREW_TEXT.DF.divert then   -- v3.2: the divert DF beacon moves with the divert
        CREW_TEXT.DF.stopDivert(true)
        CREW_TEXT.DF.startDivert()
    end

    NAV_ACTIVE = true

    local nhMark = CREW_TEXT.DF.notHere("F10 marks")   -- Middle Way r1: no Nearest mark in the client world
    outTextLocal(nhMark and string.format("Navigator: Divert set on %s – BRG/RNG ACTIVE (no Nearest mark - %s)", airbase:getName(), nhMark)
        or string.format("Navigator: Divert mark set on %s (Nearest) – BRG/RNG ACTIVE", airbase:getName()),
        7
    )
    if CREW_TEXT.VEC and CREW_TEXT.VEC.buildMenu then pcall(CREW_TEXT.VEC.buildMenu) end   -- v3.21
    if CREW_TEXT.DIVMAP then                                          -- v3.14: fold the map
        local okM, errM = pcall(CREW_TEXT.DIVMAP.request, true)
        if not okM then env.error("Navigator: diversion strip map error: " .. tostring(errM)) end
    end
end

local function buildDivertAirfieldMenu()
    if not divertChoiceMenu then return end

    clearDivertAirfieldEntries()

    local list = findNearestFriendlyAirfields(divertMinRwyFt, 5)
    if #list == 0 then
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            "None found",
            divertChoiceMenu,
            function()
                outTextLocal("Navigator: No suitable divert airfields found", 5)
            end
        )
        divertAirfieldItems[1] = path
        return
    end

    for i, entry in ipairs(list) do
        local ab  = entry.airbase
        local dist_nm = entry.dist / M_PER_NM
        local label = string.format("%s (%.1f NM)", ab:getName(), dist_nm)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            divertChoiceMenu,
            function()
                setDivertTarget(ab, entry.pos)
            end
        )
        divertAirfieldItems[i] = path
    end
end

local function setDivertMinRunway(ft)
    divertMinRwyFt = ft
    outTextLocal(string.format("Navigator: Divert min runway set to %d ft and list refreshed", ft), 5)
    buildDivertAirfieldMenu()
end

local function buildDivertMenu()
    if divertMenuRoot or not PLAYER_GROUP_ID then return end

    divertMenuRoot = navMenu.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Nearest",
        menuRoot
    )
    divertLenMenu = navMenu.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "RWY Length",
        divertMenuRoot
    )

    for _, ft in ipairs(DIVERT_MIN_RWY_OPTIONS_FT) do
        local label = string.format("%d ft", ft)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            divertLenMenu,
            function() setDivertMinRunway(ft) end
        )
        divertLenItems[ft] = path
    end

    divertChoiceMenu = navMenu.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Airfields",
        divertMenuRoot
    )

    buildDivertAirfieldMenu()

    local divertTune = navMenu.addSubMenuForGroup(PLAYER_GROUP_ID, "Tune Radios", divertMenuRoot)   -- v3.3 (v3.7: was Tune R1155)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "R1155 to Beacon", divertTune,
        function() CREW_TEXT.DF.tuneDivert() end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "R1155 to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("af") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "T1154 to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("taf") end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "Both to ATC", divertTune,
        function() CREW_TEXT.RADIO.tuneDivert("baf") end)
    if CREW_TEXT.VEC then                                                         -- v3.21 runway choice
        CREW_TEXT.VEC.menu = navMenu.addSubMenuForGroup(PLAYER_GROUP_ID, "Vectors Final", divertMenuRoot)
        CREW_TEXT.VEC.items = {}
        CREW_TEXT.VEC.buildMenu()
    end
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "Divert Beacon", divertMenuRoot,
        function() CREW_TEXT.DF.toggleDivert() end)
    navMenu.addCommandForGroup(PLAYER_GROUP_ID, "Strip Map", divertMenuRoot,       -- v3.14
        function() CREW_TEXT.DIVMAP.request(false) end)

    navMenu.addCommandForGroup(
        PLAYER_GROUP_ID,
        "Refresh List",
        divertChoiceMenu,
        function()
            buildDivertAirfieldMenu()
            outTextLocal("Navigator: Divert list refreshed", 3)
        end
    )

    navMenu.addCommandForGroup(
        PLAYER_GROUP_ID,
        "Signal Flares",
        divertMenuRoot,
        function()
            local nh = CREW_TEXT.DF.notHere("Signal flares")   -- Middle Way r1: no flares in the client world
            if nh then outTextLocal("Navigator: " .. nh .. ".", 5); return end
            if not activeMarker or activeMarker.tag ~= "NEAREST" then
                outTextLocal("Navigator: No divert airfield selected. Use Nearest > Airfields first.", 5)
                return
            end
            local pos = activeMarker.pos
            local color = trigger.flareColor.Green
            local now = timer.getTime()

            for i = 0, 4 do
                timer.scheduleFunction(
                    function()
                        trigger.action.signalFlare(pos, color, 0)
                    end,
                    {},
                    now + i * 2
                )
            end
            outTextLocal("Navigator: Signal flares fired at divert airfield", 5)
        end
    )
end

----------------------------------------------------------------
-- BR helpers
----------------------------------------------------------------
local function getGridBearingAndRange(fromPt, toPt)
    local dx = toPt.z - fromPt.z
    local dz = toPt.x - fromPt.x
    local dist = math.sqrt(dx*dx + dz*dz)
    local headingTrue = math.deg(math.atan2(dx, dz))
    if headingTrue < 0 then headingTrue = headingTrue + 360 end
    return headingTrue, dist
end

local function formatBR(bearingGrid, dist_m, pos)
    local brgStr = fmtBearing(bearingGrid, pos)

    local distStr
    if USE_NAUTICAL_MILES then
        local dist_nm = dist_m / M_PER_NM
        distStr = string.format("%.1f NM", dist_nm)
    else
        if dist_m < 1000 then
            distStr = string.format("%.0f m", dist_m)
        else
            distStr = string.format("%.1f km", dist_m / 1000)
        end
    end

    return brgStr, distStr
end

----------------------------------------------------------------
-- Fuel display (needs BR helpers above)
----------------------------------------------------------------
local function formatHoursHM(hours)
    if not hours or hours < 0 then return "---" end
    local totalMin = math.floor(hours * 60 + 0.5)
    return string.format("%d:%02d", math.floor(totalMin / 60), totalMin % 60)
end

-- Fuel readout (Status > Fuel State; v3.13: no periodic display any more)
updateFuelDisplay = function()

    local u = getPlayerUnit()
    if not u then
        outTextLocal("Navigator Fuel: No player aircraft detected", 5)
        return
    end

    local f = u:getFuel()          -- fraction of internal capacity (>1 with drop tanks)
    if not f then
        outTextLocal("Navigator Fuel: Fuel data unavailable", 5)
        return
    end

    local desc = u:getDesc() or {}
    local maxKg = desc.fuelMassMax
    local lines = { "Navigator Fuel" }

    if maxKg and maxKg > 0 then
        lines[#lines+1] = string.format("Fuel: %.0f%% (~%s)", f * 100, UNITS.weightText(f * maxKg))
    else
        lines[#lines+1] = string.format("Fuel: %.0f%%", f * 100)
    end

    if fuelBurnFracPerHour and fuelBurnFracPerHour > 0 then
        if maxKg and maxKg > 0 then
            lines[#lines+1] = string.format("Burn: %.0f%%/hr (%s/hr)",
                fuelBurnFracPerHour * 100, UNITS.weightText(fuelBurnFracPerHour * maxKg))
        else
            lines[#lines+1] = string.format("Burn: %.0f%%/hr", fuelBurnFracPerHour * 100)
        end
        lines[#lines+1] = "Endurance: " .. formatHoursHM(estimateEnduranceHours())

        local p = getPlayerPos()
        if p and activeMarker and activeMarker.pos then
            local _, dist_m = getGridBearingAndRange(p, activeMarker.pos)
            local _, gs_kts = getPlayerGroundTrackAndSpeed()
            local fAtTgt, ete_hr = estimateFuelAtTargetFraction(dist_m, gs_kts)
            if fAtTgt then
                lines[#lines+1] = string.format("At %s: %.0f%% (ETE %s)%s",
                    activeMarker.tag or "TGT", fAtTgt * 100, formatHoursHM(ete_hr),
                    fAtTgt < 0 and "  ** INSUFFICIENT FUEL **" or "")
            end
        end
    else
        lines[#lines+1] = "Burn rate: calculating (needs ~3 min of flight)"
    end

    outTextLocal(table.concat(lines, "\n"), 10, "fuel")
end

----------------------------------------------------------------
-- Spoken readouts (v2.8). Sentences are built from word pieces in the
-- mod's Sounds folder (w_*, d_0-9, n_10-19, n_20-90, n_hundred) and sent
-- to the mod as text key "say". Needs the MosquitoCrew mod.
----------------------------------------------------------------
local VOICE_READOUTS         = true   -- Settings > Voice Readouts
local VOICE_BEARING_INTERVAL = 180    -- s between automatic bearing calls (nav updates on, no bomb run)
local VOICE_FUEL_INTERVAL    = 900    -- s between automatic fuel calls (once the burn rate is known)
local FUEL_LOW_FRAC          = 0.25   -- "fuel low" warning below this (fraction of internal fuel)
local lastBearingSay, lastFuelSay = -1e9, -1e9
local lastSayMarker          = nil
local fuelLowWarned          = false
local fuelShortWarnedFor     = nil    -- marker the "not enough fuel" warning was given for

-- Minor fix 9 (Toni, 13 Dec): while radar vectors are on, no automatic steering cues (the
-- "Steer ..., range ..., ... minutes to run" call and "Turn left / right for track"); the
-- controller's headings are the only steering. Vectors are the crew's own (CREW_TEXT.VEC.on,
-- wheel / menu) or the strip map's (Common\ATC\ATCVectors.lua in the hook, which sets the
-- global DCSCREW_VEC = { on = true|false } here - in the mission or, on an MP client, the
-- client sandbox; ASSUMED: same route as DCSCREW_ATC, core RL.vecToCrew). Requested
-- calls (wheel / menu "Bearing") still answer. Cues resume when the vectors end.
-- Returns true = keep quiet; logs one line per kind and minute while it does.
CREW_TEXT.CUES_QUIET = { LOG_S = 60, last = {}, n = 0 }
function CREW_TEXT.cuesQuiet(what)
    if not ((CREW_TEXT.VEC and CREW_TEXT.VEC.on) or (type(DCSCREW_VEC) == "table" and DCSCREW_VEC.on == true)) then return false end
    local q, t = CREW_TEXT.CUES_QUIET, timer.getTime()
    q.n = q.n + 1
    if not q.last[what] or t - q.last[what] >= q.LOG_S then
        q.last[what] = t
        env.info("Navigator: vectors on - automatic " .. tostring(what) .. " cue suppressed (" .. q.n .. " so far)")
    end
    return true
end

-- 0-999 as word pieces ("one hundred and twenty five")
local function numberPieces(n, out)
    out = out or {}
    n = math.floor((tonumber(n) or 0) + 0.5)
    if n < 0 then n = 0 end
    if n > 999 then n = 999 end
    if n >= 100 then
        out[#out + 1] = "d_" .. math.floor(n / 100)
        out[#out + 1] = "n_hundred"
        n = n % 100
        if n == 0 then return out end
        out[#out + 1] = "w_and"
    end
    if n < 10 then
        out[#out + 1] = "d_" .. n
    elseif n < 20 then
        out[#out + 1] = "n_" .. n
    else
        out[#out + 1] = "n_" .. (math.floor(n / 10) * 10)
        if n % 10 > 0 then out[#out + 1] = "d_" .. (n % 10) end
    end
    return out
end

local function addAll(list, more)
    for _, v in ipairs(more) do list[#list + 1] = v end
    return list
end

-- "/" in the list = short pause (GROUP_GAP_S in the mod) between word groups
local GROUP_BREAK = { w_range = true, w_endurance = true, fuel_calc = true, fuel_short = true, w_at_target = true }
local function sayPieces(list)
    if not crewModPresent() then return false end
    local out = {}
    for i, v in ipairs(list) do
        if i > 1 and GROUP_BREAK[v] and out[#out] ~= "/" then out[#out + 1] = "/" end
        out[#out + 1] = v
    end
    crewText(table.concat(out, ","), "say")
    return true
end

-- "Steer one two five, range twenty four miles, six minutes to run"
local function bearingPieces()
    local p = getPlayerPos()
    if not p or not activeMarker or not activeMarker.pos then return nil end
    local brg, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local disp = toDisplayBearing(brg, p)
    local deg = math.floor(disp + 0.5) % 360
    if deg == 0 then deg = 360 end
    local str = string.format("%03d", deg)
    local list = { "w_steer", "d_" .. str:sub(1, 1), "d_" .. str:sub(2, 2), "d_" .. str:sub(3, 3) }
    local dist = USE_NAUTICAL_MILES and dist_m / M_PER_NM or dist_m / 1000
    local d = math.floor(dist + 0.5)
    if d >= 1 then
        list[#list + 1] = "w_range"
        addAll(list, numberPieces(d))
        if USE_NAUTICAL_MILES then
            list[#list + 1] = (d == 1) and "w_mile" or "w_miles"
        else
            list[#list + 1] = (d == 1) and "w_kilometre" or "w_kilometres"
        end
    end
    local _, gs_kts = getPlayerGroundTrackAndSpeed()
    if gs_kts and gs_kts > 30 then
        local m = math.floor((dist_m / M_PER_NM) / gs_kts * 60 + 0.5)
        if m >= 1 and m <= 999 then
            list[#list + 1] = "/"
            addAll(list, numberPieces(m))
            list[#list + 1] = (m == 1) and "w_minute_to_run" or "w_minutes_to_run"
        end
    end
    return list
end

local function sayBearing(manual)
    local list = bearingPieces()
    if not list then
        if manual then outTextLocal("Navigator: No active marker selected", 3) end
        return false
    end
    lastBearingSay = timer.getTime()
    if not sayPieces(list) then
        if manual then outTextLocal("Navigator: spoken readouts need the MosquitoCrew mod", 5) end
        return false
    end
    return true
end

-- "Fuel sixty percent, endurance two hours twenty minutes, at the target forty percent"
local function fuelPieces()
    local u = getPlayerUnit()
    if not u then return nil end
    local f = u:getFuel()
    if not f then return nil end
    local list = { "w_fuel" }
    addAll(list, numberPieces(f * 100))
    list[#list + 1] = "w_percent"
    if not (fuelBurnFracPerHour and fuelBurnFracPerHour > 0) then
        list[#list + 1] = "fuel_calc"
        return list, f
    end
    local hours = estimateEnduranceHours()
    if hours then
        local totalMin = math.floor(hours * 60 + 0.5)
        local h, m = math.floor(totalMin / 60), totalMin % 60
        list[#list + 1] = "w_endurance"
        if h > 0 then
            addAll(list, numberPieces(h))
            list[#list + 1] = (h == 1) and "w_hour" or "w_hours"
        end
        if m > 0 or h == 0 then
            addAll(list, numberPieces(m))
            list[#list + 1] = (m == 1) and "w_minute" or "w_minutes"
        end
    end
    local p = getPlayerPos()
    if p and activeMarker and activeMarker.pos then
        local _, dist_m = getGridBearingAndRange(p, activeMarker.pos)
        local _, gs_kts = getPlayerGroundTrackAndSpeed()
        local fAtTgt = estimateFuelAtTargetFraction(dist_m, gs_kts)
        if fAtTgt then
            if fAtTgt < 0 then
                list[#list + 1] = "fuel_short"
            else
                list[#list + 1] = "w_at_target"
                addAll(list, numberPieces(fAtTgt * 100))
                list[#list + 1] = "w_percent"
            end
        end
    end
    return list, f
end

local function sayFuel(manual)
    local list = fuelPieces()
    if not list then
        if manual then outTextLocal("Navigator Fuel: No player aircraft detected", 5) end
        return false
    end
    lastFuelSay = timer.getTime()
    if not sayPieces(list) then
        if manual then outTextLocal("Navigator: spoken readouts need the MosquitoCrew mod", 5) end
        return false
    end
    return true
end

-- Called from the main loop: automatic bearing/fuel calls and fuel warnings.
local function voiceReadoutsStep()
    if not VOICE_READOUTS then return end
    local now = timer.getTime()
    local u = getPlayerUnit()
    if not u then return end

    -- fuel warnings (also from the .miz without the mod, via navSound)
    local f = u:getFuel()
    if f then
        if f < FUEL_LOW_FRAC and not fuelLowWarned then
            fuelLowWarned = true
            navSound("fuel_low.ogg")
            outTextLocal(string.format("Navigator Fuel: LOW - %.0f%%", f * 100), 8)
        elseif f > FUEL_LOW_FRAC + 0.05 then
            fuelLowWarned = false              -- refuelled / new sortie
        end
        local p = getPlayerPos()
        if p and activeMarker and activeMarker.pos and fuelShortWarnedFor ~= activeMarker then
            local _, dist_m = getGridBearingAndRange(p, activeMarker.pos)
            local _, gs_kts = getPlayerGroundTrackAndSpeed()
            local fAtTgt = estimateFuelAtTargetFraction(dist_m, gs_kts)
            if fAtTgt and fAtTgt < 0 then
                fuelShortWarnedFor = activeMarker
                navSound("fuel_short.ogg")
                outTextLocal("Navigator Fuel: ** INSUFFICIENT FUEL to reach " .. tostring(activeMarker.tag) .. " **", 8)
            end
        end
    end

    if not crewModPresent() then return end
    if NAV_ACTIVE and not BombCalcState.active and activeMarker and activeMarker.pos then
        if activeMarker ~= lastSayMarker or now - lastBearingSay >= VOICE_BEARING_INTERVAL then
            if not CREW_TEXT.cuesQuiet("steer") then   -- minor fix 9: not while vectors are on
                lastSayMarker = activeMarker
                sayBearing(false)
            else   -- the held call is dropped, not saved up: the cues resume one interval after the vectors end
                lastSayMarker = activeMarker
                lastBearingSay = now
            end
        end
    end
    if fuelBurnFracPerHour and fuelBurnFracPerHour > 0 and not BombCalcState.active
       and now - lastFuelSay >= VOICE_FUEL_INTERVAL then
        sayFuel(false)
    end
end

----------------------------------------------------------------
-- Mission waypoint helpers (MIST)
----------------------------------------------------------------
-- v3.6: read env.mission directly first (MIST only as a fallback), finding the group by name or by
-- the player's unit name. Waypoint names stored as dictionary keys are
-- resolved, and Vec2 "point" waypoints get x / y. CREW_TEXT.ROUTE.source
-- says where the route came from (for the bomb-run message).
CREW_TEXT.ROUTE = { source = nil }

function CREW_TEXT.ROUTE.dict(v)
    if type(v) ~= "string" then return v end
    if v:match("^DictKey_") and env.getValueDictByKey then
        local ok, r = pcall(env.getValueDictByKey, v)
        if ok and type(r) == "string" and r ~= "" then return r end
    end
    return v
end

function CREW_TEXT.ROUTE.fix(points)
    local out = {}
    for i, pt in ipairs(points or {}) do
        local p = {}
        for k, v in pairs(pt) do p[k] = v end
        if (not p.x or not p.y) and type(p.point) == "table" then p.x, p.y = p.point.x, p.point.y end
        p.name = CREW_TEXT.ROUTE.dict(p.name)
        if p.x and p.y then out[#out + 1] = p end
    end
    return out
end

function CREW_TEXT.ROUTE.fromMission()
    local R = CREW_TEXT.ROUTE
    if not (env.mission and env.mission.coalition) then return nil end
    for _, side in pairs(env.mission.coalition) do
        for _, cntry in pairs(type(side) == "table" and side.country or {}) do
            for _, cat in ipairs({ "plane", "helicopter" }) do
                for _, g in pairs(type(cntry[cat]) == "table" and cntry[cat].group or {}) do
                    local hit = R.dict(g.name) == PLAYER_GROUP_NAME
                    if not hit and PLAYER_UNIT_NAME then
                        for _, u in pairs(g.units or {}) do
                            if R.dict(u.name) == PLAYER_UNIT_NAME then hit = true end
                        end
                    end
                    if hit and g.route and g.route.points then return g.route.points end
                end
            end
        end
    end
    return nil
end

local function getPlayerRoutePoints()
    if not PLAYER_GROUP_NAME then return {} end
    local R = CREW_TEXT.ROUTE
    local route
    -- v3.6: the mission file first, MIST only as a fallback (a second, older
    -- MIST loaded by the mission broke the MIST lookup)
    do
        local ok, r = pcall(R.fromMission)
        if ok and type(r) == "table" and #r > 0 then route, R.source = r, "mission file" end
    end
    if not route and mist and mist.getGroupRoute then
        local ok, r = pcall(mist.getGroupRoute, PLAYER_GROUP_NAME, false)
        if ok and type(r) == "table" and #r > 0 then route, R.source = r, "MIST" end
    end
    if not route then
        R.source = nil
        return {}
    end
    return R.fix(route)
end

local function clearWaypointMenu()
    if not menuSelectWpRoot then return end
    for _, path in pairs(waypointMenuItems) do
        navMenu.removeItemForGroup(PLAYER_GROUP_ID, path)
    end
    waypointMenuItems = {}
end

local function selectWaypointFunc(idx, pos, name)
    return function()
        if not pos then
            outTextLocal("Navigator: Waypoint position invalid", 5)
            return
        end
        activeMarker = {
            id  = idx,
            pos = { x = pos.x, y = pos.y or 0, z = pos.z },
            txt = name or ("WP" .. tostring(idx)),
            tag = "WP" .. tostring(idx)
        }
        outTextLocal(
            string.format("Navigator: Selected waypoint %s", activeMarker.txt),
            5
        )
        if CREW_TEXT.BR_END then pcall(CREW_TEXT.BR_END, activeMarker) end   -- v1.51
    end
end

rebuildWaypointMenu = function()
    if not menuSelectWpRoot or not PLAYER_GROUP_ID then return end

    clearWaypointMenu()
    local pts = getPlayerRoutePoints()
    if not pts or #pts == 0 then
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            "No WPTs",
            menuSelectWpRoot,
            function()
                outTextLocal("Navigator: No mission waypoints available for this aircraft", 5)
            end
        )
        waypointMenuItems["none"] = path
        return
    end

    for i, pt in ipairs(pts) do
        local pos = { x = pt.x, y = pt.alt or 0, z = pt.y }
        local wpName = (pt.name and pt.name ~= "") and pt.name or ("WP" .. tostring(i))
        local label = string.format("%s (index %d)", wpName, i)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            menuSelectWpRoot,
            selectWaypointFunc(i, pos, wpName)
        )
        waypointMenuItems[i] = path
    end
end

----------------------------------------------------------------
-- Strip map route (v2.9). Sent to the MosquitoCrew window as text key
-- "route": "g,<group>", "t,<map>" (env.mission.theatre), then one "w,<idx>,<x>,<z>,<lat>,<lon>,<alt m>,
-- <speed kt>,<name>" line per waypoint and "a,<idx>" for the waypoint
-- chosen in DCT Waypoint (0 = none). The mod writes it to a CSV and
-- builds the leg maps. Flag 7728 = 1 from the mod asks for a resend.
----------------------------------------------------------------
local CREW_ROUTE = { RESEND = "7728", POLL_S = 2, MAX_WP = 30 }
local crewRouteLast, crewRouteSentAt = nil, -1e9

local function crewRouteText()
    if not PLAYER_GROUP_NAME then return nil end
    local pts = getPlayerRoutePoints()
    if not pts or #pts < 2 then return nil end
    local lines = { "g," .. (PLAYER_GROUP_NAME:gsub("[,\n\r]", " ")) }
    local theatre = env.mission and env.mission.theatre
    if theatre then lines[#lines + 1] = "t," .. tostring(theatre):gsub("[,\n\r]", " ") end
    for i, pt in ipairs(pts) do
        if i > CREW_ROUTE.MAX_WP then break end
        local okLL, lat, lon = pcall(coord.LOtoLL, { x = pt.x, y = 0, z = pt.y })
        if not okLL then lat, lon = 0, 0 end
        local name = (pt.name and pt.name ~= "") and tostring(pt.name) or ""
        name = name:gsub("[,\n\r\1]", " "):sub(1, 16)
        lines[#lines + 1] = string.format("w,%d,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s",
            i, pt.x, pt.y, lat, lon, tonumber(pt.alt) or 0, (tonumber(pt.speed) or 0) * 1.943844, name)
    end
    local active = 0
    if activeMarker and activeMarker.id and activeMarker.tag == ("WP" .. tostring(activeMarker.id)) then
        active = tonumber(activeMarker.id) or 0
    elseif activeMarker and activeMarker.tag == "TGT_WP" and activeMarker.wpIdx then
        active = tonumber(activeMarker.wpIdx) or 0   -- v1.51: the bomb run's 'Target' waypoint
    end
    lines[#lines + 1] = "a," .. active
    -- DCSCrew 1.12: "m,<id>,<x>,<z>" = the active target (any kind), so the mod can draw a
    -- strip map by itself when it changes. id = "<tag>:<mark id or text>", e.g. "WP3:3", "NEAREST:12"
    if activeMarker and activeMarker.pos and activeMarker.pos.x and activeMarker.pos.z then
        local mid = tostring(activeMarker.tag or "?") .. ":" .. tostring(activeMarker.id or activeMarker.txt or "")
        lines[#lines + 1] = string.format("m,%s,%.0f,%.0f", (mid:gsub("[,\n\r\1]", " ")), activeMarker.pos.x, activeMarker.pos.z)
    end
    lines[#lines + 1] = "v," .. ((CREW_TEXT.DIVMAP.forMarker and CREW_TEXT.DIVMAP.forMarker == activeMarker) and 1 or 0)
    return table.concat(lines, "\n")
end

-- v3.14 diversion strip map: text key "divert" = "g,<group>", "t,<map>",
-- "f,FIX hh:mm", then two "w," lines as in "route" (your position now, the
-- active target). auto = from picking a divert airfield (quiet without the mod).
CREW_TEXT.DIVMAP = { FLAG = "7716", forMarker = nil }
-- quiet (DCSCrew 1.12) = the mod's automatic map on a new target (flag value 2): no texts at all
function CREW_TEXT.DIVMAP.request(auto, quiet)
    if not crewModPresent() then
        if not auto then outTextLocal("Navigator: strip maps need the MosquitoCrew mod", 5) end
        return false
    end
    local p = getPlayerPos()
    if not p then if not quiet then outTextLocal("Navigator: No player aircraft for a strip map", 5) end; return false end
    local m = activeMarker
    if not m or not m.pos then
        if not quiet then outTextLocal("Navigator: No active waypoint or mark - select one first (Nearest > Airfields)", 5) end
        return false
    end
    local t = (timer.getAbsTime() or 0) % 86400
    local fix = string.format("FIX %02d:%02d", math.floor(t / 3600), math.floor((t % 3600) / 60))
    local dest
    if m.tag == "NEAREST" and CREW_TEXT.RADIO.divert and CREW_TEXT.RADIO.divert.name then
        dest = CREW_TEXT.RADIO.divert.name
    elseif m.tag and m.tag:match("^WP%d+$") then
        dest = (m.txt and m.txt ~= m.tag) and (m.tag .. " " .. m.txt) or m.tag
    else
        dest = m.txt or m.tag or "Target"
    end
    dest = tostring(dest):gsub("[,\n\r\1]", " "):sub(1, 24)
    local _, gs = getPlayerGroundTrackAndSpeed()
    local spd = (gs and gs >= 80) and gs or 0
    local function wline(i, pos, alt, name)
        local okLL, lat, lon = pcall(function() return coord.LOtoLL({ x = pos.x, y = 0, z = pos.z }) end)
        if not okLL or type(lat) ~= "number" then lat, lon = 0, 0 end
        return string.format("w,%d,%.0f,%.0f,%.6f,%.6f,%.0f,%.0f,%s", i, pos.x, pos.z, lat, lon, alt, i == 2 and spd or 0, name)
    end
    local lines = { "g," .. tostring(PLAYER_GROUP_NAME or ""):gsub("[,\n\r]", " ") }
    local theatre = env.mission and env.mission.theatre
    if theatre then lines[#lines + 1] = "t," .. tostring(theatre):gsub("[,\n\r]", " ") end
    lines[#lines + 1] = "f," .. fix
    lines[#lines + 1] = wline(1, p, p.y or 0, fix)
    lines[#lines + 1] = wline(2, m.pos, m.pos.y or 0, dest)
    crewText(table.concat(lines, "\n"), "divert")
    CREW_TEXT.DIVMAP.forMarker = m
    crewRouteLast = nil                       -- resend the route with "v,1"
    if not quiet then outTextLocal(string.format("Navigator: Folding the map - %s to %s (strip-map window)", fix, dest), 6) end
    return true
end

local function crewRouteService()
    if not crewModPresent() then crewRouteLast = nil; return end
    local ok, want = pcall(trigger.misc.getUserFlag, CREW_ROUTE.RESEND)
    if ok and (tonumber(want) or 0) ~= 0 then
        trigger.action.setUserFlag(CREW_ROUTE.RESEND, 0)
        crewRouteLast = nil
    end
    local okD, wantD = pcall(trigger.misc.getUserFlag, CREW_TEXT.DIVMAP.FLAG)   -- v3.14: window's Divert button
    if okD and (tonumber(wantD) or 0) ~= 0 then
        trigger.action.setUserFlag(CREW_TEXT.DIVMAP.FLAG, 0)
        if tonumber(wantD) == 2 then CREW_TEXT.DIVMAP.request(true, true)   -- DCSCrew 1.12: the mod's auto map (new target)
        else CREW_TEXT.DIVMAP.request(false) end                            -- 1 = the window's Divert button
    end
    local text = crewRouteText()
    if text and text ~= crewRouteLast then
        crewRouteLast, crewRouteSentAt = text, timer.getTime()
        crewText(text, "route")
    end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(crewRouteService)
    if not ok then env.error("Navigator: strip map route error: " .. tostring(err)) end
    return t + CREW_ROUTE.POLL_S
end, nil, timer.getTime() + 3)

-- ================================================================
-- BOMBARDIER / BOMB CALCULATOR FUNCTIONS
-- ================================================================

local function getTGTMarker()
    -- v3.27: the newest TGT marker when there are several. v3.28: best rank first
    -- (exact "TGT" / "Target", then prefix "Target 1", then word inside "Bridge target"),
    -- the newest within a rank. Never one of the script's own marks.
    local best, bestRank
    for id, m in pairs(markers) do
        if m.tag == "TGT" and not CREW_TEXT.TGT.scriptMark(m.id) then
            local r = CREW_TEXT.TGT.rank(m.txt, true) or 3
            if not best or r < bestRank or (r == bestRank and (m.seq or 0) > (best.seq or 0)) then
                best, bestRank = m, r
            end
        end
    end
    return best
end

-- v3.27: is the point we're steering to (activeMarker) a target? "marker" for an F10
-- marker tagged TGT or with a target name, "waypoint" for a selected waypoint (or the target
-- waypoint of an earlier bomb run) with a target name, "WP3 Target" included; nil otherwise.
function CREW_TEXT.TGT.kind(m)
    if not m or not m.pos or not m.pos.x or not m.pos.z then return nil end
    local isWP = m.tag == "TGT_WP" or (type(m.tag) == "string" and m.tag:match("^WP%d+$") ~= nil)
    if isWP then
        return (m.tag == "TGT_WP" or CREW_TEXT.TGT.rank(m.txt, true)) and "waypoint" or nil
    end
    if m.tag == "NEAREST" then return nil end
    if CREW_TEXT.TGT.scriptMark(m.id) then return nil end   -- v3.28: AUTO TARGET is not a user target
    if markers[m.id] == m and (m.tag == "TGT" or CREW_TEXT.TGT.rank(m.txt, true)) then return "marker" end
    return nil
end

-- ================================================================
-- BOMB BALLISTICS (v2.0): drag-corrected release solution
-- ================================================================
-- Point-mass trajectory: a = g + drag, drag = -k * rho * |v_air| * v_air,
-- k = Cd * A / (2 m). v_air = bomb velocity minus wind. Integrated with a
-- midpoint (RK2) step until the bomb reaches target elevation.
--
-- Mass from the DCS weapon data; diameter from the real bombs; Cd is an
-- estimate for a finned WWII bomb at subsonic speed. DCS uses its own
-- internal ballistics, so BOMB_DRAG_SCALE lets you calibrate: if bombs
-- still fall SHORT of the target, increase it; if they fall LONG, decrease
-- it (0 = vacuum, i.e. the old v1.x behaviour).
local BOMB_DRAG_ENABLED = true
local BOMB_DRAG_SCALE   = 1.0
local BOMB_SIM_DT       = 0.05   -- s
local BOMB_SIM_MAX_T    = 120    -- s, safety cap

-- Matched in order against the weapon typeName (first match wins).
local BOMB_BALLISTICS = {
    { pattern = "500LB_Bomb_Mk2", label = "500 lb MC",  mass = 231.8, diam = 0.328, cd = 0.30 }, -- MC Mk.II
    { pattern = "MC_500LB",       label = "500 lb MC",  mass = 213.0, diam = 0.328, cd = 0.32 }, -- MC Mk.I short tail
    { pattern = "SAP_500LB",      label = "500 lb SAP", mass = 213.0, diam = 0.292, cd = 0.30 },
    { pattern = "500LB.*Short",   label = "500 lb GP (short tail)", mass = 213.0, diam = 0.328, cd = 0.33 },
    { pattern = "500LB",          label = "500 lb GP",  mass = 213.2, diam = 0.328, cd = 0.30 },
    { pattern = "SAP_250LB",      label = "250 lb SAP", mass = 104.0, diam = 0.234, cd = 0.30 },
    { pattern = "250LB",          label = "250 lb",     mass = 104.3, diam = 0.262, cd = 0.30 },
}
local BOMB_DEFAULT = { label = "500 lb GP (assumed)", mass = 213.2, diam = 0.328, cd = 0.30 }

local function getLoadedBombBallistics(unit)
    local ok, ammo = pcall(function() return unit:getAmmo() end)
    if ok and type(ammo) == "table" then
        for _, entry in ipairs(ammo) do
            local d = entry.desc or {}
            local tn = d.typeName or ""
            -- Trust the DCS weapon category when present (RP-3 rockets have
            -- "LB" in their names too); fall back to the name otherwise.
            local isBomb
            if d.category ~= nil and Weapon and Weapon.Category then
                isBomb = (d.category == Weapon.Category.BOMB)
            else
                isBomb = tn:find("Bomb") ~= nil
            end
            if isBomb and (entry.count or 0) > 0 then
                for _, b in ipairs(BOMB_BALLISTICS) do
                    if tn:find(b.pattern) then
                        return b, tn
                    end
                end
                return BOMB_DEFAULT, tn
            end
        end
    end
    return BOMB_DEFAULT, nil
end

local function airDensity(pt)
    local T, P = atmosphere.getTemperatureAndPressure(pt)
    if not T or not P or T <= 0 then return 1.225 end
    return P / (287.05 * T)
end

-- Returns a solution table or nil:
--   fallTime (s), forward (m along current ground track), cross (m, + right),
--   vacFall (s), vacForward (m), bomb (ballistics entry), typeName
local function solveBombTrajectory(unit, targetPos)
    local p = unit:getPoint()
    local v = unit:getVelocity()
    if not p or not v then return nil end

    local targetElev = land.getHeight({ x = targetPos.x, y = targetPos.z }) or targetPos.y or 0
    local h0 = p.y - targetElev
    if h0 <= 0 then return nil end

    local gs = math.sqrt(v.x * v.x + v.z * v.z)
    if gs < 1 then return nil end
    local ux, uz = v.x / gs, v.z / gs           -- unit vector along ground track

    -- Vacuum reference (v1.x behaviour, ignores vertical speed)
    local vacFall = math.sqrt(2 * h0 / BOMB_GRAVITY)
    local vacForward = gs * vacFall

    local bomb, typeName = getLoadedBombBallistics(unit)
    local k = 0
    if BOMB_DRAG_ENABLED then
        local area = math.pi * (bomb.diam * 0.5) ^ 2
        k = BOMB_DRAG_SCALE * bomb.cd * area / (2 * bomb.mass)
    end

    -- Density and wind at both ends; interpolate with height in between
    -- (density log-linear, wind linear). No DCS calls inside the loop.
    local topPt = { x = p.x, y = p.y, z = p.z }
    local botPt = { x = targetPos.x, y = targetElev + 10, z = targetPos.z }
    local rhoTop, rhoBot = airDensity(topPt), airDensity(botPt)
    local lnTop, lnBot = math.log(rhoTop), math.log(rhoBot)
    local wTop, wBot = atmosphere.getWind(topPt), atmosphere.getWind(botPt)

    local function envAt(y)                     -- y = height above target
        local f = y / h0
        if f > 1 then f = 1 elseif f < 0 then f = 0 end
        local rho = math.exp(lnBot + (lnTop - lnBot) * f)
        return rho,
            wBot.x + (wTop.x - wBot.x) * f,
            wBot.y + (wTop.y - wBot.y) * f,
            wBot.z + (wTop.z - wBot.z) * f
    end

    local function accel(y, vx, vy, vz)
        local rho, wx, wy, wz = envAt(y)
        local ax, ay, az = vx - wx, vy - wy, vz - wz
        local va = math.sqrt(ax * ax + ay * ay + az * az)
        local c = k * rho * va
        return -c * ax, -BOMB_GRAVITY - c * ay, -c * az
    end

    -- state: horizontal displacement (x,z), height above target y, velocity
    local x, y, z = 0, h0, 0
    local vx, vy, vz = v.x, v.y, v.z
    local t, dt = 0, BOMB_SIM_DT
    local steps = math.floor(BOMB_SIM_MAX_T / dt)

    for _ = 1, steps do
        local a1x, a1y, a1z = accel(y, vx, vy, vz)
        local mvx, mvy, mvz = vx + a1x * dt * 0.5, vy + a1y * dt * 0.5, vz + a1z * dt * 0.5
        local my = y + vy * dt * 0.5
        local a2x, a2y, a2z = accel(my, mvx, mvy, mvz)
        local nx, ny, nz = x + mvx * dt, y + mvy * dt, z + mvz * dt
        local nvx, nvy, nvz = vx + a2x * dt, vy + a2y * dt, vz + a2z * dt
        if ny <= 0 then
            local frac = y / (y - ny)               -- interpolate impact inside the step
            x = x + (nx - x) * frac
            z = z + (nz - z) * frac
            t = t + dt * frac
            y = 0
            break
        end
        x, y, z, vx, vy, vz = nx, ny, nz, nvx, nvy, nvz
        t = t + dt
    end
    if y > 0 then return nil end                     -- didn't reach the ground within the cap

    local forward = x * ux + z * uz
    local cross   = -x * uz + z * ux                 -- + = right of track (DCS: x north, z east)

    return {
        fallTime   = t,
        forward    = forward,
        cross      = cross,
        vacFall    = vacFall,
        vacForward = vacForward,
        bomb       = bomb,
        typeName   = typeName,
    }
end

local function calculateBombReleasePoint(aircraftUnit, targetPos)
    local sol = solveBombTrajectory(aircraftUnit, targetPos)
    if not sol then return nil end
    BombCalcState.fallTime = sol.fallTime
    BombCalcState.forward  = sol.forward
    BombCalcState.solution = sol
    return sol.forward, sol.fallTime, sol
end

------------------------------------------------------------------
-- BOMB PANEL SETUP
-- The switches are pressed by the MosquitoAuto hook
-- (Saved Games\DCS\Scripts\Hooks\MosquitoAuto). This script only raises
-- a mission flag; the hook sees it, resets it to 0 and runs the sequence.
------------------------------------------------------------------
local BOMB_PANEL_FLAG = "7701"   -- must match CFG.FLAG in MosquitoAuto.lua

-- DCSCrew v1.24: on a multiplayer client (the crew runs in the client world,
-- Common\Client) there is no mission flag for the hook to see: the world gives
-- DCSCREW_CLIENT_BOMB_PANEL, which runs the same mosquito_bomb_panel.lua sequence
-- from the hook (MosquitoAuto). Single player / host: the flag, as before.
local function runMosquitoBombPanelSetup()
    local direct = rawget(_G, "DCSCREW_CLIENT_BOMB_PANEL")
    if type(direct) == "function" then
        local ok, started, why = pcall(direct)
        if ok and started then
            outTextLocal("Navigator: Setting up bomb panel...", 3)
        else
            outTextLocal("Navigator: Can't set up the bomb panel - " .. tostring(ok and why or started), 5)
        end
        return
    end
    trigger.action.setUserFlag(BOMB_PANEL_FLAG, 1)
    outTextLocal("Navigator: Setting up bomb panel...", 3)
end

local function resetMosquitoBombPanelFlag()
    trigger.action.setUserFlag(BOMB_PANEL_FLAG, 0)
end

-- v1.45 (Toni, 20 Dec): Stop Bomb Run closes the bomb doors. Flag 7701 = 2 (it also replaces a panel request
-- still waiting); on a client DCSCREW_CLIENT_BOMB_PANEL("close"). MosquitoAuto pushes the doors lever up.
local function closeMosquitoBombDoors()
    local direct = rawget(_G, "DCSCREW_CLIENT_BOMB_PANEL")
    if type(direct) == "function" then
        local ok, started, why = pcall(direct, "close")
        if not (ok and started) then
            env.info("Navigator: bomb doors not closed - " .. tostring(ok and why or started))
            return false
        end
        return true
    end
    trigger.action.setUserFlag(BOMB_PANEL_FLAG, 2)
    return true
end

------------------------------------------------------------------
-- SIDESLIP MONITOR
------------------------------------------------------------------
local function computeSideslipBetaDeg(unit)
    local pos = unit:getPosition()
    local p = pos.p
    local f = pos.x
    local u = pos.y
    local r = pos.z

    local vg = unit:getVelocity()
    if not vg then return nil end

    local w = atmosphere.getWind(p)

    local va = { x = vg.x - w.x, y = vg.y - w.y, z = vg.z - w.z }

    local v_fwd   = va.x * f.x + va.y * f.y + va.z * f.z
    local v_up    = va.x * u.x + va.y * u.y + va.z * u.z
    local v_right = va.x * r.x + va.y * r.y + va.z * r.z

    local tas_ms = math.sqrt(v_fwd*v_fwd + v_up*v_up + v_right*v_right)
    local tas_kts = tas_ms * 1.94384

    if tas_kts < SIDESLIP_MIN_TAS_KTS then
        return 0, tas_kts
    end

    local denom = math.sqrt(v_fwd*v_fwd + v_up*v_up)
    if denom < 0.1 then
        return 0, tas_kts
    end

    local beta_deg = math.deg(math.atan2(v_right, denom))
    return beta_deg, tas_kts
end

local function sideslipStep()
    if not SIDESLIP_ACTIVE then return end

    local unit = getPlayerUnit()
    if not unit then return end

    local beta_deg = computeSideslipBetaDeg(unit)
    if not beta_deg then return end

    if beta_deg > SIDESLIP_THRESH_DEG then
        outTextLocal("Right pedal please, Boss", 5)
        navSound("Right Pedal Boss.ogg")
    elseif beta_deg < -SIDESLIP_THRESH_DEG then
        outTextLocal("Left pedal please, Boss", 5)
        navSound("Left Pedal Boss.ogg")
    end
end
----------------------------------------------------------------
-- BOMB RUN
----------------------------------------------------------------
local function getTargetWaypoint()
    local pts = getPlayerRoutePoints()
    if not pts or #pts == 0 then return nil end

    -- v3.5: case and spaces don't matter. Best match wins: "Target" / "TGT"
    -- exactly, then a name starting with it ("Target 1", "TGT-Bridge"),
    -- then one containing the word ("WP3 Target", "Bridge (tgt)").
    local best, bestRank, bestIdx
    for i, pt in ipairs(pts) do
        local rank = CREW_TEXT.TGT.rank(pt.name, true)   -- v3.27: shared with the markers
        if rank and (not bestRank or rank < bestRank) then best, bestRank, bestIdx = pt, rank, i end
    end
    if not best then return nil end
    local groundY = land.getHeight({ x = best.x, y = best.y })
    return {
        pos = { x = best.x, y = groundY, z = best.y },
        txt = best.name,
        tag = "TGT_WP",
        wpIdx = bestIdx    -- v1.51: its place in the route, so the strip map's Follow goes on to the next one
    }
end

local function startBombRun()
    if BombCalcState.active then
        outTextLocal("Navigator: Bomb run already ACTIVE", 3)
        return
    end

    -- v3.27: the point we're steering to comes first when it is a target (a TGT /
    -- "Target" marker or a target waypoint); it is kept as it is, so the nav display, the
    -- strip map and the voice stay on it. Otherwise as before: TGT marker, then the waypoint.
    local tgtMarker
    local kind = CREW_TEXT.TGT.kind(activeMarker)
    if kind == "marker" then
        tgtMarker = activeMarker
        outTextLocal("Navigator: Bombing on the marker '" .. tostring(activeMarker.txt) .. "' you're steering to", 5)
    elseif kind == "waypoint" then
        tgtMarker = activeMarker
        if activeMarker.tag ~= "TGT_WP" then   -- an earlier bomb run already marked it
            CREW_TEXT.TGT.autoMark(activeMarker.pos)
        end
        outTextLocal("Navigator: Bombing on the waypoint '" .. tostring(activeMarker.txt) .. "' you're steering to", 5)
    end
    if tgtMarker then
        env.info("Navigator: bomb run on the current " .. kind .. " " .. tostring(tgtMarker.tag) .. " '" .. tostring(tgtMarker.txt) .. "'")
    else
        tgtMarker = getTGTMarker()
        if tgtMarker then
            outTextLocal("Navigator: Bombing on the TGT marker '" .. tostring(tgtMarker.txt) .. "'", 5)
        end
    end

    if not tgtMarker then
        local wpTarget = getTargetWaypoint()
        if wpTarget then
            tgtMarker = wpTarget

            CREW_TEXT.TGT.autoMark(wpTarget.pos)   -- v3.28: its id is remembered (never a TGT marker)

            outTextLocal("Navigator: Using mission waypoint '" .. tostring(wpTarget.txt) .. "' as bombing target", 5)
        end
    end

    if not tgtMarker then
        -- v3.5: say what the route looked like, so a misnamed waypoint is easy to spot
        local pts = getPlayerRoutePoints()
        local detail
        if not pts or #pts == 0 then
            detail = "no route found for group '" .. tostring(PLAYER_GROUP_NAME) .. "'" ..
                (mist and "" or " (MIST not loaded)")
        else
            local names = {}
            for i, pt in ipairs(pts) do
                if i > 12 then names[#names + 1] = "..."; break end
                names[#names + 1] = (type(pt.name) == "string" and pt.name ~= "") and ("'" .. pt.name .. "'") or ("WP" .. i .. " (no name)")
            end
            detail = string.format("route of '%s' (%d waypoints, from %s): %s", tostring(PLAYER_GROUP_NAME), #pts,
                tostring(CREW_TEXT.ROUTE.source), table.concat(names, ", "))
        end
        env.info("Navigator: no bombing target - " .. detail)
        outTextLocal("Navigator: No TGT marker or 'Target' waypoint found.\n" .. detail, 12)
        return
    end

    activeMarker = tgtMarker
    BombCalcState.target = tgtMarker   -- v1.45: Stop Bomb Run deselects it
    BombCalcState.bombsAwayCalled = false
    BombCalcState.slot, BombCalcState.quietLogged, BombCalcState.releasePassed = 0, nil, nil
    BombCalcState.bombsAwayTimer = nil
    dropCueReset()
    BombCalcState.bombCount = 0

    local playerUnit = getPlayerUnit()
    if not playerUnit then
        outTextLocal("Navigator: No player unit detected", 3)
        return
    end

    local aircraftPos = playerUnit:getPoint()
    local altitude_m = aircraftPos.y

    local releaseRange, fallTime, sol = calculateBombReleasePoint(playerUnit, tgtMarker.pos)
    if not releaseRange or not fallTime then
        outTextLocal("Navigator: Could not compute release point (target above aircraft or no groundspeed)", 5)
        return
    end

    BombCalcState.active   = true

    BombCalcState.navBefore = NAV_ACTIVE   -- v1.51: put back when the run ends past the target
    NAV_ACTIVE = true
    UPDATE_INTERVAL = UPDATE_INTERVAL_BOMB

    local altitude_ft = altitude_m * M_TO_FT
    local track_deg, gs_kts = getPlayerGroundTrackAndSpeed()

    BombCalcState.initAltitude_ft = altitude_ft
    BombCalcState.initGS_kts = gs_kts

    outTextLocal(
        string.format(
            "Release Point Calculated. Maintain %.0f feet and %.0f knots groundspeed",
            BombCalcState.initAltitude_ft,
            BombCalcState.initGS_kts
        ),
        30
    )

    -- Ballistics summary (drag vs vacuum)
    local dragShort_m = sol.vacForward - sol.forward
    local lines = {
        string.format("Navigator: %s - fall %.1f s, throw %.0f m", sol.bomb.label, sol.fallTime, sol.forward),
        string.format("Drag correction: release %.0f m (%.1f s) later than vacuum", dragShort_m,
            (BombCalcState.initGS_kts and BombCalcState.initGS_kts > 1)
                and dragShort_m / (BombCalcState.initGS_kts / MPS_TO_KTS) or 0),
    }
    if math.abs(sol.cross) >= 15 then
        lines[#lines+1] = string.format("Wind drift: bomb lands %.0f m %s of track - aim %s",
            math.abs(sol.cross), sol.cross > 0 and "right" or "left", sol.cross > 0 and "left" or "right")
    end
    outTextLocal(table.concat(lines, "\n"), 20)
    env.info(string.format(
        "Navigator: bomb solution type=%s (%s) h=%.0fm gs=%.1fm/s fall=%.2fs (vac %.2fs) throw=%.0fm (vac %.0fm) cross=%.0fm dragScale=%.2f",
        tostring(sol.typeName), sol.bomb.label, altitude_m - (land.getHeight({ x = tgtMarker.pos.x, y = tgtMarker.pos.z }) or 0),
        (BombCalcState.initGS_kts or 0) / MPS_TO_KTS, sol.fallTime, sol.vacFall, sol.forward, sol.vacForward,
        sol.cross, BOMB_DRAG_SCALE))

    local okPanel, err = pcall(runMosquitoBombPanelSetup)
    if not okPanel then
        env.error("Navigator: bomb panel setup failed: " .. tostring(err))
        outTextLocal("Navigator: Bomb panel setup FAILED - set panel manually", 8)
    end
end

local function stopBombRun()
    if not BombCalcState.active then
        outTextLocal("Navigator: Bomb run not active", 3)
        return
    end

    BombCalcState.active = false
    BombCalcState.bombsAwayCalled = false
    BombCalcState.slot, BombCalcState.quietLogged, BombCalcState.releasePassed = 0, nil, nil
    local doors = closeMosquitoBombDoors()   -- v1.45: replaces any pending panel request (flag 7701 = 2)
    dropCueReset()

    UPDATE_INTERVAL = UPDATE_INTERVAL_NAV

    -- v1.45 (Toni, 20 Dec): the target is no longer the nav source - BRG/RNG stop until a new one is chosen
    local deselected = false
    if BombCalcState.target and activeMarker == BombCalcState.target then
        activeMarker, NAV_ACTIVE, deselected = nil, false, true
        if CREW_TEXT.TGT.last then                 -- and its AUTO TARGET mark goes too
            pcall(trigger.action.removeMark, CREW_TEXT.TGT.last); CREW_TEXT.TGT.last = nil
        end
    end
    BombCalcState.target = nil

    outTextLocal("Navigator: BOMB RUN STOPPED" .. (doors and " - closing the bomb doors" or "") ..
        (deselected and "\nNavigator: target deselected - BRG/RNG STOPPED" or ""), 5)
end

-- Used when the player leaves the aircraft: cancel without messages.
stopBombRunSilent = function()
    if not BombCalcState.active then return end
    BombCalcState.active = false
    BombCalcState.bombsAwayCalled = false
    BombCalcState.slot, BombCalcState.quietLogged, BombCalcState.releasePassed = 0, nil, nil
    resetMosquitoBombPanelFlag()
    dropCueReset()
    UPDATE_INTERVAL = UPDATE_INTERVAL_NAV
    BombCalcState.target = nil
end
-- v1.51 (Toni, 25 Dec): past the target, a new waypoint chosen in DCT Waypoint - as the strip map's Follow
-- does when you fly past the target waypoint into the next leg - ends the bomb run: the new waypoint is
-- steered to, Nav Updates go back to what they were before Bomb Run, and the bomb doors close. "Past" =
-- bombs away was called, or the target is behind (more than 90 deg off the ground track). Before the
-- target, a new choice doesn't end the run (as before).
function CREW_TEXT.BR_END(m)
    if not (BombCalcState.active and BombCalcState.target and m and m ~= BombCalcState.target) then return end
    local passed = BombCalcState.bombsAwayCalled
    local p = getPlayerPos()
    if not passed and p then
        local brg = getGridBearingAndRange(p, BombCalcState.target.pos)
        local track = getPlayerGroundTrackAndSpeed()
        if brg and track then passed = math.abs((brg - track + 540) % 360 - 180) > 90 end
    end
    if not passed then return end
    local navWas = BombCalcState.navBefore
    BombCalcState.active = false
    BombCalcState.bombsAwayCalled = false
    BombCalcState.slot, BombCalcState.quietLogged, BombCalcState.releasePassed = 0, nil, nil
    local doors = closeMosquitoBombDoors()
    dropCueReset()
    UPDATE_INTERVAL = UPDATE_INTERVAL_NAV
    if CREW_TEXT.TGT.last then pcall(trigger.action.removeMark, CREW_TEXT.TGT.last); CREW_TEXT.TGT.last = nil end
    BombCalcState.target, BombCalcState.navBefore = nil, nil
    NAV_ACTIVE = navWas and true or false
    env.info("Navigator: bomb run ended past the target - steering to " .. tostring(m.txt) .. ", nav updates " .. (NAV_ACTIVE and "on" or "off"))
    outTextLocal("Navigator: past the target - bomb run ended" .. (doors and ", closing the bomb doors" or "") ..
        "\nNavigator: steering to " .. tostring(m.txt) .. (NAV_ACTIVE and " - nav updates ON" or ""), 8)
end

-- v3.16: flag 7717 = 1 while the bomb run is active (the mod's altitude callouts stop then)
timer.scheduleFunction(function(_, t)
    pcall(trigger.action.setUserFlag, "7717", BombCalcState.active and 1 or 0)
    return t + 1
end, nil, timer.getTime() + 1)
----------------------------------------------------------------
-- Radar vectors (v3.17): Nearest > Vectors to Final (v3.21: you pick the runway). A controller (female voice,
-- atc_*.ogg in the mod's Sounds folder) vectors you to a three-mile final
-- for the runway most into wind, arriving at the final approach point on
-- runway heading at 1,000 ft above the airfield (QFE). Available while a
-- divert airfield is selected and (v3.29, DCSCrew 1.21) there is an ATC
-- contact with it: flags 6741-6744 from the DCSCrew hook (CREW_TEXT.ATC).
-- Flags 7719 = divert airfield id (Navigator -> mod) and 7718 = id * 10 + radio
-- status from the mod stay for the tuning help (Nearest > Tune Radios); they no
-- longer gate the vectors. All in CREW_TEXT.VEC (the chunk is
-- at Lua's 200-local limit). Geometry in map-grid metres; headings
-- spoken magnetic.
----------------------------------------------------------------
CREW_TEXT.VEC = {
    FLAG_TUNED = "7718", FLAG_AF = "7719",
    POLL_S = 1, NM = 1852,
    FAP_NM = 3, JOIN_NM = 6, ICPT_DEG = 30, ICPT_LEG_NM = 3, PATTERN_NM = 3.5,
    GATE_FT = 1000, ALT_TOL_FT = 300, DESCENT_FT_PER_NM = 300,
    GAP_S = 8, LEG_GAP_S = 3, DETUNE_S = 5, GAIN_DEG_PER_NM = 30,
    on = false,
}

-- signed angle b - a in (-180, 180]
function CREW_TEXT.VEC.angDiff(a, b)
    local d = (b - a) % 360
    if d > 180 then d = d - 360 end
    return d
end

-- grid bearing (deg) from p to q (x north, z east)
function CREW_TEXT.VEC.brg(p, q)
    return (math.deg(math.atan2(q.z - p.z, q.x - p.x)) + 360) % 360
end

function CREW_TEXT.VEC.dist(p, q)
    local dx, dz = q.x - p.x, q.z - p.z
    return math.sqrt(dx * dx + dz * dz)
end

-- Runway ends (landing directions) from Airbase:getRunways(): grid heading
-- (deg; DCS course is minus the heading, in radians), threshold, length.
function CREW_TEXT.VEC.runwayEnds(ab)
    local ok, rws = pcall(function() return ab:getRunways() end)
    local ends = {}
    if not ok or type(rws) ~= "table" then return ends end
    for _, rw in ipairs(rws) do
        local c, len = rw.position, tonumber(rw.length) or 0
        if c and rw.course and len > 0 then
            local h0 = (-math.deg(rw.course)) % 360
            for _, h in ipairs({ h0, (h0 + 180) % 360 }) do
                local ux, uz = math.cos(math.rad(h)), math.sin(math.rad(h))
                ends[#ends + 1] = { hdg = h, len = len,
                    thr = { x = c.x - ux * len / 2, z = c.z - uz * len / 2 } }
            end
        end
    end
    return ends
end

-- Runway most into wind (headwind component); calm (< 3 kt): the end whose
-- final approach point is nearest to the aircraft.
function CREW_TEXT.VEC.pickRunway(ends, windFrom, windKt, p)
    local V, best, bestScore = CREW_TEXT.VEC, nil, -math.huge
    for _, e in ipairs(ends) do
        local score
        if windKt >= 3 then
            score = math.cos(math.rad(e.hdg - windFrom)) * windKt + e.len * 1e-6
        else
            local h = math.rad(e.hdg)
            local fap = { x = e.thr.x - math.cos(h) * V.FAP_NM * V.NM, z = e.thr.z - math.sin(h) * V.FAP_NM * V.NM }
            score = -(p and V.dist(p, fap) or 0) + e.len * 1e-3
        end
        if score > bestScore then best, bestScore = e, score end
    end
    return best
end

-- runway frame: a = distance out along the final approach (nm, + on the
-- approach side), c = lateral offset (nm, + to the right looking inbound)
function CREW_TEXT.VEC.toRwy(rw, p)
    local h = math.rad(rw.hdg)
    local ux, uz = math.cos(h), math.sin(h)
    local dx, dz = p.x - rw.thr.x, p.z - rw.thr.z
    return -(dx * ux + dz * uz) / CREW_TEXT.VEC.NM, (dz * ux - dx * uz) / CREW_TEXT.VEC.NM
end

function CREW_TEXT.VEC.fromRwy(rw, a, c)
    local h = math.rad(rw.hdg)
    local ux, uz = math.cos(h), math.sin(h)
    local NM = CREW_TEXT.VEC.NM
    return { x = rw.thr.x - ux * a * NM - uz * c * NM, z = rw.thr.z - uz * a * NM + ux * c * NM }
end

-- Points to fly through to the final approach point, from aircraft p:
-- straight in when inside 30 deg of the joining point, else a 30-degree
-- intercept leg, from a base leg (and downwind) when close in or beyond.
function CREW_TEXT.VEC.plan1(rw, p, ext)
    local V = CREW_TEXT.VEC
    local a, c = V.toRwy(rw, p)
    local s = c >= 0 and 1 or -1
    local J = V.JOIN_NM + (ext or 0)
    local wa = J + V.ICPT_LEG_NM * math.cos(math.rad(V.ICPT_DEG))
    local wc = s * V.ICPT_LEG_NM * math.sin(math.rad(V.ICPT_DEG))
    local pts, kind = {}, nil
    local function add(pa, pc, tag) pts[#pts + 1] = { p = V.fromRwy(rw, pa, pc), tag = tag } end
    if a >= J + 1 and math.abs(c) <= (a - J) * math.tan(math.rad(V.ICPT_DEG)) then
        kind = "straight in"
    elseif a >= wa then
        kind = "intercept"
        add(wa, wc, "w")
    else
        kind = "pattern"
        if a < 0.5 then add(0, s * V.PATTERN_NM, "downwind") end
        add(wa, s * V.PATTERN_NM, "base")
        add(wa, wc, "w")
    end
    add(J, 0, "join")
    add(V.FAP_NM, 0, "fap")
    return pts, kind
end

function CREW_TEXT.VEC.pathNm(p, pts)
    local V, d, from = CREW_TEXT.VEC, 0, p
    for _, q in ipairs(pts) do d = d + V.dist(from, q.p); from = q.p end
    return d / V.NM
end

-- High for the distance: a longer final (and so a longer pattern) until
-- there is room to descend at DESCENT_FT_PER_NM with 2 nm to spare.
function CREW_TEXT.VEC.plan(rw, p)
    local V = CREW_TEXT.VEC
    local above = p.y * M_TO_FT - (V.elevFt or 0) - V.GATE_FT
    local need = math.max(0, above) / V.DESCENT_FT_PER_NM + 2
    local pts, kind
    for ext = 0, 30 do
        pts, kind = V.plan1(rw, p, ext)
        if V.pathNm(p, pts) >= need then
            if ext > 0 then kind = kind .. string.format(", final extended to %d nm for the descent", V.JOIN_NM + ext) end
            break
        end
    end
    return pts, kind
end

-- magnetic heading (deg) for a grid heading at the airfield
function CREW_TEXT.VEC.toMag(gridDeg)
    local V = CREW_TEXT.VEC
    return (gridDeg + (V.g2t or 0) - (V.decl or 0)) % 360
end

-- "atc_2,atc_4,atc_0" for 240 (headings 001-360), runway "atc_2,atc_7"
function CREW_TEXT.VEC.digits(n, width)
    local s = string.format("%0" .. width .. "d", n)
    local out = {}
    for ch in s:gmatch("%d") do out[#out + 1] = "atc_" .. ch end
    return out
end

function CREW_TEXT.VEC.rwyNumber(rw)
    local n = math.floor(CREW_TEXT.VEC.toMag(rw.hdg) / 10 + 0.5) % 36
    return n == 0 and 36 or n
end

-- voice pieces (one queued line) and the on-screen text
function CREW_TEXT.VEC.say(pieces, text)
    outTextLocal("Controller: " .. text, 10)
    env.info("Navigator: vectors - " .. text)
    if #pieces > 0 and crewModPresent() then crewText(table.concat(pieces, ","), "say") end
end

-- v3.29 (DCSCrew 1.21): the ATC contact from the DCSCrew hook (shared flags, all aircraft):
-- 6741 airbase id (0 none, -1 contact whose field the hook couldn't resolve; name in DCSCREW_ATC.name),
-- 6742 kind (0 none, 1 airfield, 2 carrier), 6743 sequence (+1 at each change), 6744 model time of the
-- reply. DCSCREW_ATC = { seq, id, kind = "airfield"|"carrier", name, t } (cleared: { seq }) is for display
-- and the id -1 name match only; the flags are authoritative. Carrier without a SHIP airbase: id -1, "Marshal".
-- The hook clears the contact on landing, "abort inbound", an inbound elsewhere, Cancel and slot change;
-- we clear it on Stop Vectors and on the ground (6741 = 6742 = 0, 6743 + 1).
CREW_TEXT.ATC = { ID = "6741", KIND = "6742", SEQ = "6743", T = "6744" }
function CREW_TEXT.ATC.flag(f)
    local ok, v = pcall(trigger.misc.getUserFlag, f)
    return ok and tonumber(v) or 0
end
function CREW_TEXT.ATC.get()
    local A = CREW_TEXT.ATC
    local id = A.flag(A.ID)
    if id == 0 then return nil end
    local g = rawget(_G, "DCSCREW_ATC")
    local name = type(g) == "table" and g.name or nil
    return { id = id, kind = A.flag(A.KIND), name = type(name) == "string" and name or nil, seq = A.flag(A.SEQ) }
end
-- as the hook (draft 2): lower case, keep letters/digits and bytes >= 128 (UTF-8 names in other languages)
function CREW_TEXT.ATC.norm(t) return (type(t) == "string" and (t:lower():gsub("[^%w\128-\255]", ""))) or "" end
-- true when the contact is with airfield d ({ id, name }); else false and the contact (or nil).
-- id -1 (unresolved, e.g. another game language): the name decides - the same letters (norm), or
-- the words of one starting the other ("Kutaisi" / "Kutaisi-Kopitnari"; not "Kutai"), at least 4
-- letters. ASSUMED good enough: a localized name that is spelled differently won't match (refused).
function CREW_TEXT.ATC.words(t)
    local w = {}
    for x in (type(t) == "string" and t:lower() or ""):gmatch("[%w\128-\255]+") do w[#w + 1] = x end
    return w
end
function CREW_TEXT.ATC.forField(d)
    local A = CREW_TEXT.ATC
    local c = A.get()
    if not c or not d then return false, c end
    if c.id == d.id then return true, c end
    if c.id == -1 and c.name then
        local a, b = A.norm(c.name), A.norm(d.name)
        if #a < 4 or #b < 4 then return false, c end
        if a == b then return true, c end
        local wa, wb = A.words(c.name), A.words(d.name)
        if #wa > #wb then wa, wb = wb, wa end
        for i = 1, #wa do if wa[i] ~= wb[i] then return false, c end end
        return #wa > 0, c
    end
    return false, c
end
function CREW_TEXT.ATC.clear(why)
    local A = CREW_TEXT.ATC
    if A.flag(A.ID) == 0 then return end
    pcall(trigger.action.setUserFlag, A.ID, 0)
    pcall(trigger.action.setUserFlag, A.KIND, 0)
    pcall(trigger.action.setUserFlag, A.SEQ, A.flag(A.SEQ) + 1)
    env.info("Navigator: ATC contact cleared - " .. tostring(why))
end
-- the refusal text: no contact, or a contact with another field
function CREW_TEXT.ATC.refusal(d, c)
    local name = tostring(d and d.name or "the divert airfield")
    if c then
        return "Navigator: Contact ATC to enable vectors - our ATC contact is " ..
            tostring(c.name or (c.kind == 2 and "the carrier" or "another field")) .. ", not " .. name ..
            ". Call " .. name .. " (comms menu, ATC, Inbound)"
    end
    return "Navigator: Contact ATC to enable vectors - call " .. name .. " (comms menu, ATC, Inbound)" ..
        (crewModPresent() and "" or "; the MosquitoCrew mod hears the reply") ..
        ". Nearest > Tune Radios shows its frequencies"
end

-- v3.19: the divert reference point (activeMarker, the "Nearest" mark) to
-- the threshold of the runway in use while vectors are on, and back.
-- v3.20: the mark events DCS fires for this replacement are ignored
-- (NEAREST_MOVING); the reference table itself is listed under the new
-- mark id, so DCT Marker > NEAREST picks the same reference.
local NEAREST_MOVING = false
local function vecMoveMark(keep, pos, label, activate)
    nearestMarkIdCounter = nearestMarkIdCounter + 1
    local markId = nearestMarkIdCounter
    local oldId = lastNearestMarkId
    NEAREST_MOVING = true
    if oldId then pcall(trigger.action.removeMark, oldId) end
    if PLAYER_GROUP_ID then
        pcall(trigger.action.markToGroup, markId, label, pos, PLAYER_GROUP_ID, false, "")
    else
        pcall(trigger.action.markToAll, markId, label, pos, true, "")
    end
    NEAREST_MOVING = false
    lastNearestMarkId = markId
    if oldId and markers[oldId] then markers[oldId] = nil end
    if keep.id and keep.id ~= oldId and markers[keep.id] == keep then markers[keep.id] = nil end
    keep.pos, keep.txt, keep.id = pos, label, markId
    markers[markId] = keep
    if activate then activeMarker = keep end
    if rebuildMarkerMenu then pcall(rebuildMarkerMenu) end
    return markId
end

function CREW_TEXT.VEC.refToThreshold(rw, elevM, num)
    local V = CREW_TEXT.VEC
    if not activeMarker or activeMarker.tag ~= "NEAREST" then return end
    if not V.ref or V.ref.marker ~= activeMarker then
        V.ref = { marker = activeMarker, pos = activeMarker.pos, txt = activeMarker.txt }
    end
    local pos = { x = rw.thr.x, y = elevM, z = rw.thr.z }
    local label = string.format("Nearest RWY %02d", num)
    vecMoveMark(activeMarker, pos, label, true)
    outTextLocal(string.format("Navigator: reference point moved to the runway %02d threshold", num), 6)
end

function CREW_TEXT.VEC.refRestore(quiet)
    local V = CREW_TEXT.VEC
    local r = V.ref
    V.ref = nil
    if not r or r.marker.id ~= lastNearestMarkId then return end   -- divert mark replaced since: leave it
    -- the mark goes back; the reference only if it is still the active one
    vecMoveMark(r.marker, r.pos, r.txt or "Nearest", activeMarker == r.marker)
    if not quiet then outTextLocal("Navigator: reference point back to the airfield", 6) end
end

-- surface wind at the airfield: from (deg grid), kt; and the field elevation (m)
function CREW_TEXT.VEC.wind(ab)
    local c = ab:getPoint()
    local elev = (land and land.getHeight) and land.getHeight({ x = c.x, y = c.z }) or c.y or 0
    local okW, w = pcall(atmosphere.getWind, { x = c.x, y = elev + 10, z = c.z })
    w = (okW and type(w) == "table") and w or { x = 0, y = 0, z = 0 }
    local windKt = math.sqrt(w.x * w.x + w.z * w.z) * MPS_TO_KTS
    local windFrom = (math.deg(math.atan2(w.z, w.x)) + 180) % 360
    return windFrom, windKt, elev, c
end

-- v3.21: Nearest > Vectors to Final: "RWY nn" per runway end of the divert
-- airfield (sorted; "(into wind)" on the one most into a wind of 3 kt or
-- more; the length added when two ends share a number), then "Stop Vectors".
-- Rebuilt when an airfield is selected and when vectors start or stop.
function CREW_TEXT.VEC.buildMenu()
    local V = CREW_TEXT.VEC
    if not V.menu or not PLAYER_GROUP_ID then return end
    for _, path in ipairs(V.items or {}) do pcall(navMenu.removeItemForGroup, PLAYER_GROUP_ID, path) end
    V.items = {}
    local function add(label, fn)
        V.items[#V.items + 1] = navMenu.addCommandForGroup(PLAYER_GROUP_ID, label, V.menu, fn)
    end
    local d = CREW_TEXT.RADIO.divert
    local ends = (d and d.ab) and V.runwayEnds(d.ab) or {}
    if not d or not d.ab then
        add("No Divert Set", function() CREW_TEXT.VEC.start(nil) end)
    elseif #ends == 0 then
        add("No runway data", function() CREW_TEXT.VEC.start(nil) end)
    else
        local windFrom, windKt, _, c = V.wind(d.ab)
        local best = windKt >= 3 and V.pickRunway(ends, windFrom, windKt, nil) or nil
        local g2t, decl = getGridToTrueDeg(c), getMagVar()
        local list, count = {}, {}
        for i, e in ipairs(ends) do
            local n = math.floor(((e.hdg + (g2t or 0) - (decl or 0)) % 360) / 10 + 0.5) % 36
            if n == 0 then n = 36 end
            list[#list + 1] = { i = i, n = n, e = e }
            count[n] = (count[n] or 0) + 1
        end
        table.sort(list, function(a, b) if a.n ~= b.n then return a.n < b.n end return a.i < b.i end)
        for _, it in ipairs(list) do
            local label = string.format("RWY %02d", it.n)
            if count[it.n] > 1 then label = label .. string.format(" %dft", math.floor(it.e.len * M_TO_FT / 100 + 0.5) * 100) end
            if it.e == best then label = label .. " (wind)" end   -- v3.22: short wheel labels
            local id, idx = d.id, it.i
            add(label, function() CREW_TEXT.VEC.start(idx, id) end)
        end
    end
    add("Stop Vectors", function()
        if CREW_TEXT.VEC.on then
            CREW_TEXT.ATC.clear("Stop Vectors")   -- v3.29: cancel ends the ATC contact too
            CREW_TEXT.VEC.stop(nil, true)
        else outTextLocal("Navigator: vectors are not on", 4) end
    end)
end

function CREW_TEXT.VEC.stop(why, voice)
    local V = CREW_TEXT.VEC
    if not V.on then return end
    V.on = false
    V.refRestore()
    pcall(V.buildMenu)
    if voice then V.say({ "atc_off" }, "Vectors discontinued" .. (why and (" (" .. why .. ")") or ""))
    else outTextLocal("Navigator: vectors stopped" .. (why and (" - " .. why) or ""), 8) end
end

-- v3.21: idx = the runway end picked in the menu (V.runwayEnds order), abId
-- = the airfield the menu was built for
function CREW_TEXT.VEC.start(idx, abId)
    local V = CREW_TEXT.VEC
    local d = CREW_TEXT.RADIO.divert
    if not d or not d.ab or not activeMarker or activeMarker.tag ~= "NEAREST" then
        outTextLocal("Navigator: No divert airfield selected. Use Nearest > Airfields first.", 6)
        return false
    end
    -- v3.29 (DCSCrew 1.21): an ATC contact with the divert airfield instead of the radio check
    local okC, c = CREW_TEXT.ATC.forField(d)
    if not okC then
        outTextLocal(CREW_TEXT.ATC.refusal(d, c), 10)
        env.info("Navigator: vectors refused - no ATC contact with " .. tostring(d.name) .. " (flags 6741/6742 = " ..
            CREW_TEXT.ATC.flag(CREW_TEXT.ATC.ID) .. "/" .. CREW_TEXT.ATC.flag(CREW_TEXT.ATC.KIND) .. ")")
        return false
    end
    local u = getPlayerUnit()
    if not u then outTextLocal("Navigator: No player aircraft", 5); return false end
    local p = u:getPoint()
    local ends = V.runwayEnds(d.ab)
    if #ends == 0 then
        outTextLocal("Navigator: no runway data for " .. tostring(d.name) .. " - vectors not available", 8)
        return false
    end
    if abId and abId ~= d.id then
        outTextLocal("Navigator: the divert airfield has changed - pick the runway again under Vectors Final", 6)
        pcall(V.buildMenu)
        return false
    end
    local rw = idx and ends[idx]
    if not rw then
        outTextLocal("Navigator: pick a runway under Nearest > Vectors Final", 6)
        return false
    end
    if V.on then                                      -- another runway while on: switch
        V.on = false
        V.refRestore(true)
    end
    local windFrom, windKt, elev, c = V.wind(d.ab)
    local okP, _, pa = pcall(atmosphere.getTemperatureAndPressure, { x = rw.thr.x, y = elev, z = rw.thr.z })
    V.g2t = getGridToTrueDeg(c)
    V.decl = getMagVar()
    V.rw, V.elevFt, V.id, V.name = rw, elev * M_TO_FT, d.id, d.name
    V.qfe = math.floor(((okP and tonumber(pa)) or 101325) / 100 + 0.5)
    V.pts, V.kind = V.plan(rw, p)
    V.leg, V.lastHdg, V.lastCall, V.tunedAt = 1, nil, -1e9, timer.getTime()
    V.descended, V.climbed, V.icptSaid = false, false, nil
    V.on = true
    local num = V.rwyNumber(rw)
    local pieces = { "atc_vectors" }
    for _, x in ipairs(V.digits(num, 2)) do pieces[#pieces + 1] = x end
    pieces[#pieces + 1] = "/"; pieces[#pieces + 1] = "atc_qfe"
    for _, x in ipairs(V.digits(V.qfe, V.qfe >= 1000 and 4 or 3)) do pieces[#pieces + 1] = x end
    pieces[#pieces + 1] = "atc_millibars"
    V.intro = { pieces = pieces, text = string.format("Vectors for a three mile final, runway %02d, QFE %d millibars", num, V.qfe) }
    env.info(string.format("Navigator: vectors %s rwy %02d (grid %.0f, %s), elev %.0f ft, wind %.0f/%.0f kt, QFE %d",
        tostring(d.name), num, rw.hdg, V.kind, V.elevFt, windFrom, windKt, V.qfe))
    V.refToThreshold(rw, elev, num)
    pcall(V.buildMenu)
    V.service(true)
    return true
end

function CREW_TEXT.VEC.toggle()
    if CREW_TEXT.VEC.on then CREW_TEXT.VEC.stop(nil, true) else CREW_TEXT.VEC.start() end
end

-- once a second while on: leg, heading, altitude calls
function CREW_TEXT.VEC.service(first)
    local V = CREW_TEXT.VEC
    if not V.on then return end
    local u = getPlayerUnit()
    if not u then V.stop("no aircraft"); return end
    local okA, air = pcall(u.inAir, u)
    if okA and air == false then CREW_TEXT.ATC.clear("on the ground"); V.stop("on the ground"); return end
    local d = CREW_TEXT.RADIO.divert
    if not d or d.id ~= V.id then V.stop("divert airfield changed", true); return end
    if V.ref and activeMarker and activeMarker.tag == "NEAREST" and activeMarker ~= V.ref.marker
       and activeMarker.id == lastNearestMarkId then
        V.ref = nil                                   -- v3.19: same airfield picked again: threshold again
        V.refToThreshold(V.rw, V.elevFt / M_TO_FT, V.rwyNumber(V.rw))
    end
    local t = timer.getTime()
    -- v3.29: the ATC contact must last (a few seconds' gap is allowed, as for the old radio check)
    if CREW_TEXT.ATC.forField({ id = V.id, name = V.name }) then V.tunedAt = t
    elseif t - (V.tunedAt or t) > V.DETUNE_S then
        V.stop("ATC contact with " .. tostring(V.name) .. " ended", true)
        return
    end
    local p = u:getPoint()
    local vel = u:getVelocity()
    local gs = math.sqrt(vel.x * vel.x + vel.z * vel.z)
    local okPos, pos = pcall(u.getPosition, u)
    local nose = (okPos and pos and pos.x) and (math.deg(math.atan2(pos.x.z, pos.x.x)) + 360) % 360 or nil
    local track = gs > 5 and (math.deg(math.atan2(vel.z, vel.x)) + 360) % 360 or nose or 0
    nose = nose or track
    local drift = gs > 30 and math.max(-25, math.min(25, V.angDiff(track, nose))) or 0
    local NM = V.NM
    -- legs: the first is direct to its point, later ones are tracked (cross-track steering)
    local leg = V.pts[V.leg]
    local function legCourse(i)
        local from = i > 1 and V.pts[i - 1].p or nil
        return from and V.brg(from, V.pts[i].p) or nil
    end
    local want, legChanged
    for _ = 1, #V.pts do
        leg = V.pts[V.leg]
        local course = legCourse(V.leg) or V.brg(p, leg.p)
        local toGo = V.dist(p, leg.p)
        local along = toGo * math.cos(math.rad(V.angDiff(course, V.brg(p, leg.p))))
        local nxt = V.pts[V.leg + 1]
        if leg.tag == "fap" then
            local a, c = V.toRwy(V.rw, p)
            if a <= V.FAP_NM then
                if math.abs(c) <= 1 and math.abs(V.angDiff(V.rw.hdg, track)) <= 45 then
                    local pieces = { "atc_final" }
                    for _, x in ipairs(V.digits(V.rwyNumber(V.rw), 2)) do pieces[#pieces + 1] = x end
                    pieces[#pieces + 1] = "/"; pieces[#pieces + 1] = "atc_complete"
                    V.say(pieces, string.format("Three miles final, runway %02d. Vectors complete.", V.rwyNumber(V.rw)))
                    V.on = false
                    pcall(V.buildMenu)
                    return
                end
                V.pts, V.kind = V.plan(V.rw, p)     -- missed the gate: round again
                V.leg, legChanged = 1, true
                env.info("Navigator: vectors - missed the final approach point, re-planned (" .. V.kind .. ")")
            else
                break
            end
        else
            local lead = 0
            if nxt then
                local turn = math.abs(V.angDiff(course, V.brg(leg.p, nxt.p)))
                local r = gs / math.rad(3)                         -- rate-one turn radius
                lead = r * math.tan(math.rad(math.min(turn, 150) / 2)) + gs * 4
            end
            if along <= math.min(lead, 3 * NM) or along <= 0 then
                V.leg, legChanged = V.leg + 1, true
            else
                break
            end
        end
    end
    leg = V.pts[V.leg]
    local course = legCourse(V.leg)
    if course and V.leg > 1 then
        -- cross-track error (m, + right of course), steer back at up to 30 deg
        local from = V.pts[V.leg - 1].p
        local b = V.brg(from, p)
        local xtk = V.dist(from, p) * math.sin(math.rad(V.angDiff(course, b)))
        if math.abs(xtk) > 3 * NM and leg.tag ~= "fap" then
            V.pts, V.kind = V.plan(V.rw, p)
            V.leg, legChanged = 1, true
            env.info("Navigator: vectors - well off the leg, re-planned (" .. V.kind .. ")")
            leg, course = V.pts[1], nil
            want = V.brg(p, leg.p)
        else
            want = course - math.max(-V.ICPT_DEG, math.min(V.ICPT_DEG, xtk / NM * V.GAIN_DEG_PER_NM))
        end
    else
        want = V.brg(p, leg.p)
    end
    local final = leg.tag == "fap"
    local step = final and 5 or 10
    local raw = V.toMag(want + drift)
    local hdg = math.floor(raw / step + 0.5) * step % 360
    if hdg == 0 then hdg = 360 end
    local pieces, text = {}, nil
    local gap = legChanged and V.LEG_GAP_S or V.GAP_S
    -- a new heading only when the wanted one is a full step away from the
    -- last one (no see-saw between two values), and not while the aircraft
    -- is still turning onto the last one unless it is 30 deg or more out
    local off = V.lastHdg and math.abs(V.angDiff(V.lastHdg, raw)) or 999
    local turning = V.lastHdg and math.abs(V.angDiff(V.toMag(nose), V.lastHdg)) > 10
    local change = off >= step and (not turning or off >= 30 or legChanged)
    if first or (change and t - V.lastCall >= gap) then
        local turn = V.angDiff(V.toMag(nose), hdg)
        local word = math.abs(turn) < 5 and "fly" or (turn > 0 and "right" or "left")
        pieces = { word == "fly" and "atc_fly_heading" or ("atc_turn_" .. word) }
        for _, x in ipairs(V.digits(hdg, 3)) do pieces[#pieces + 1] = x end
        text = (word == "fly" and "Fly heading " or ("Turn " .. word .. " heading ")) .. string.format("%03d", hdg)
        if leg.tag == "join" and V.leg > 1 and V.pts[V.leg - 1].tag == "w" and V.icptSaid ~= V.pts[V.leg] then
            pieces[#pieces + 1] = "atc_intercept"; text = text .. " to intercept final"
            V.icptSaid = V.pts[V.leg]
        end
        V.lastHdg, V.lastCall = hdg, t
    end
    -- altitude: descend when the distance left gets short, climb if low
    local above = p.y * M_TO_FT - V.elevFt - V.GATE_FT
    local remain = V.dist(p, leg.p)
    for i = V.leg + 1, #V.pts do remain = remain + V.dist(V.pts[i - 1].p, V.pts[i].p) end
    local altPiece, altText
    if not V.descended and above > V.ALT_TOL_FT and remain / NM <= above / V.DESCENT_FT_PER_NM + 3 then
        V.descended, altPiece, altText = true, "atc_descend", "Descend to 1,000 feet."
    elseif not V.climbed and above < -V.ALT_TOL_FT then
        V.climbed, altPiece, altText = true, "atc_climb", "Climb to 1,000 feet."
    end
    if altPiece then
        if #pieces > 0 then pieces[#pieces + 1] = "/" end
        pieces[#pieces + 1] = altPiece
        text = text and (text .. ". " .. altText) or altText
    end
    if first and V.intro then
        local all = {}
        for _, x in ipairs(V.intro.pieces) do all[#all + 1] = x end
        if #pieces > 0 then all[#all + 1] = "/" end
        for _, x in ipairs(pieces) do all[#all + 1] = x end
        pieces, text = all, V.intro.text .. (text and (". " .. text) or "")
        V.intro = nil
    end
    if text then V.say(pieces, text) end
end

timer.scheduleFunction(function(_, t)
    local ok, err = pcall(function()
        local d = CREW_TEXT.RADIO.divert
        trigger.action.setUserFlag(CREW_TEXT.VEC.FLAG_AF, (d and tonumber(d.id)) or 0)
        CREW_TEXT.VEC.service(false)
    end)
    if not ok then env.error("Navigator: vectors error: " .. tostring(err)) end
    return t + CREW_TEXT.VEC.POLL_S
end, nil, timer.getTime() + 1)
----------------------------------------------------------------
-- F10 menu construction and maintenance (per-group)
----------------------------------------------------------------
local function clearMarkerMenu()
    if not menuSelectRoot or not PLAYER_GROUP_ID then return end
    for markerId, path in pairs(markerMenuItems) do
        navMenu.removeItemForGroup(PLAYER_GROUP_ID, path)
        markerMenuItems[markerId] = nil
    end
end
local function selectMarkerFunc(markerId)
    return function()
        local m = markers[markerId]
        if m then
            activeMarker = m
            outTextLocal(
                string.format("Navigator: Selected %s marker", m.tag),
                5
            )
        else
            outTextLocal("Navigator: Marker no longer valid", 5)
        end
    end
end

rebuildMarkerMenu = function()
    if not menuSelectRoot or not PLAYER_GROUP_ID then return end

    clearMarkerMenu()

    for id, m in pairs(markers) do
        local label = string.format("%s", m.tag)
        local path = navMenu.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            menuSelectRoot,
            selectMarkerFunc(id)
        )
        markerMenuItems[id] = path
    end

    if not next(markers) and activeMarker and activeMarker.seq then
        activeMarker = nil   -- v3.27: only a marker; a waypoint or the divert stays
    end
    if not next(markers) then
        local nh = CREW_TEXT.DF.notHere("F10 map marks")   -- Middle Way r1: the item answers in the client world
        if nh then
            markerMenuItems.none = navMenu.addCommandForGroup(PLAYER_GROUP_ID, "No F10 marks", menuSelectRoot,
                function() outTextLocal("Navigator: " .. nh .. " - use the waypoint box or the F10 point key.", 6) end)
        end
    end
end

-- F10 layout (v2.2) - 7 top-level items, every submenu well under 10:
--   Navigator
--     Nav Updates
--     DCT Marker      >
--     DCT Waypoint    >
--     Bomb Run           (flag 7701 = 1 on / 0 off)
--     Toggle Navigator Control (v3.8: mod holds altitude + wings level)
--     Divert          >  Runway length / Select Airfield /
--                        Tune Radios > Tune R1155 to DF Beacon / R1155, T1154,
--                          both to ATC Freq (v3.3, v3.7) /
--                        Toggle DF beacon (v3.2) / Flares
--     Radio           >  Enter R1155 frequency / Tune R1155 to divert airfield /
--                        Tune R1155 to DF beacon (v3.2) / Say R1155 frequency /
--                        Enter T1154 frequency / Tune T1154 to R1155 /
--                        Tune T1154 to divert airfield / Say T1154 frequency (v3.7)
--                        (tuning needs the MosquitoCrew mod)
--     Status          >  Weapons / Damage / Wind, Temp, QNH /
--                        Start Fuel Display / Stop Fuel Display / Fuel Status
--     Settings        >  Distance units / Metric/Imperial / True-Magnetic / Sideslip Monitor / Turn Cues
function buildNavigatorMenu()   -- v3.22: assigns the local declared at the top
    if menuBuilt or not PLAYER_GROUP_ID then return end
    local gid = PLAYER_GROUP_ID

    menuRoot = navMenu.addSubMenuForGroup(gid, "Navigator", nil)
    MENU_GROUP_ID = gid

    -- 1. Nav updates
    navMenu.addCommandForGroup(gid, "Nav Updates", menuRoot,
        function()
            NAV_ACTIVE = not NAV_ACTIVE
            local status = NAV_ACTIVE and "STARTED" or "STOPPED"
            outTextLocal("Navigator: BRG/RNG " .. status, 5)
        end
    )

    -- 2. Markers
    menuSelectRoot = navMenu.addSubMenuForGroup(gid, "DCT Marker", menuRoot)
    if CREW_TEXT.DF.notHere("F10 map marks") and rebuildMarkerMenu then rebuildMarkerMenu() end   -- Middle Way r1: "No F10 marks"

    -- 3. Waypoints
    menuSelectWpRoot = navMenu.addSubMenuForGroup(gid, "DCT Waypoint", menuRoot)
    navMenu.addCommandForGroup(gid, "Refresh WPTs", menuSelectWpRoot,
        function() rebuildWaypointMenu() end
    )

    -- 4. Bomb run toggle: start sets flag 7701 = 1 (MosquitoAuto arms the
    --    panel), stop sets it back to 0. If the start can't compute a
    --    release point it stays OFF and says why.
    navMenu.addCommandForGroup(gid, "Bomb Run", menuRoot,
        function()
            if BombCalcState.active then stopBombRun() else startBombRun() end
        end
    )

    -- 4b. Navigator flies (v3.8)
    navMenu.addCommandForGroup(gid, "Control", menuRoot, function() CREW_TEXT.RADIO.autopilot() end)

    -- 5. Divert
    buildDivertMenu()

    -- 5b. Radio (v3.1): the MosquitoCrew mod turns the R1155 knobs
    local menuRadio = navMenu.addSubMenuForGroup(gid, "Radio", menuRoot)
    navMenu.addCommandForGroup(gid, "Enter R1155", menuRadio, function() CREW_TEXT.RADIO.enterFrequency() end)
    navMenu.addCommandForGroup(gid, "R1155 to Divert", menuRadio, function() CREW_TEXT.RADIO.tuneDivert() end)
    navMenu.addCommandForGroup(gid, "R1155 to DF Mark", menuRadio, function() CREW_TEXT.DF.tuneLast() end)
    navMenu.addCommandForGroup(gid, "Say R1155", menuRadio, function() CREW_TEXT.RADIO.request("read") end)
    navMenu.addCommandForGroup(gid, "Enter T1154", menuRadio, function() CREW_TEXT.RADIO.enterT1154() end)
    navMenu.addCommandForGroup(gid, "T1154 to R1155", menuRadio, function() CREW_TEXT.RADIO.request("tnet") end)
    navMenu.addCommandForGroup(gid, "T1154 to Divert", menuRadio, function() CREW_TEXT.RADIO.tuneDivert("taf") end)
    navMenu.addCommandForGroup(gid, "Say T1154", menuRadio, function() CREW_TEXT.RADIO.request("tread") end)

    -- 6. Status (fuel commands live here since v2.2)
    local menuStatus = navMenu.addSubMenuForGroup(gid, "Status", menuRoot)
    navMenu.addCommandForGroup(gid, "Ammo",    menuStatus, showPlayerAmmo)
    navMenu.addCommandForGroup(gid, "Weather", menuStatus, getWindAndOATAtPlayer)
    navMenu.addCommandForGroup(gid, "Fuel State", menuStatus,      -- v3.13: spoken + one-time readout
        function()
            updateFuelDisplay()
            if crewModPresent() then sayFuel(false) end   -- quiet without the mod (the readout is there)
        end
    )
    navMenu.addCommandForGroup(gid, "Say BRG/RNG", menuStatus,
        function() sayBearing(true) end
    )
    navMenu.addCommandForGroup(gid, "Tank contents", menuStatus,
        function()
            if not crewModPresent() then
                outTextLocal("Navigator: tank contents need the MosquitoCrew mod (v0.23 or later)", 6)
                return
            end
            crewText("report", "fuel")
        end
    )

    -- 7. Settings
    local menuSettings = navMenu.addSubMenuForGroup(gid, "Settings", menuRoot)
    navMenu.addCommandForGroup(gid, "Units km / NM", menuSettings,
        function()
            USE_NAUTICAL_MILES = not USE_NAUTICAL_MILES
            local mode = USE_NAUTICAL_MILES and "NM" or "km"
            outTextLocal("Navigator: Distance units set to " .. mode, 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Metric/Imperial", menuSettings,   -- DCSCrew 1.09 (PENDING item 1)
        function()
            UNITS.toggle()
            crewText(UNITS.mode, "units")          -- the mod saves it (DCSCrewConfig.lua)
            outTextLocal("Navigator: Units set to " .. UNITS.describe(), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "True / Magnetic", menuSettings,
        function()
            HEADING_MAGNETIC = not HEADING_MAGNETIC
            if HEADING_MAGNETIC then
                local d, src = getMagVar()
                outTextLocal(string.format("Navigator: headings MAGNETIC (°M) - var %s (%s)", formatVar(d), src), 8)
            else
                outTextLocal("Navigator: headings TRUE (°T)", 5)
            end
        end
    )
    navMenu.addCommandForGroup(gid, "Sideslip Calls", menuSettings,
        function()
            SIDESLIP_ACTIVE = not SIDESLIP_ACTIVE
            outTextLocal("Navigator: Sideslip monitor " .. (SIDESLIP_ACTIVE and "ON" or "OFF"), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Turn Cues", menuSettings,
        function()
            TURN_CUE.on = not TURN_CUE.on
            outTextLocal("Navigator: Turn cues (turn left / right for track) " .. (TURN_CUE.on and "ON" or "OFF"), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Threat Calls", menuSettings,
        function()
            CREW_TEXT.THREAT.on = not CREW_TEXT.THREAT.on
            outTextLocal("Navigator: Threat calls (taking fire, enemy aircraft) " ..
                (CREW_TEXT.THREAT.on and "ON" or "OFF"), 5)
        end
    )
    navMenu.addCommandForGroup(gid, "Voice Readouts", menuSettings,
        function()
            VOICE_READOUTS = not VOICE_READOUTS
            outTextLocal("Navigator: Voice readouts (bearing, fuel) " .. (VOICE_READOUTS and "ON" or "OFF") ..
                (VOICE_READOUTS and not crewModPresent() and " - needs the MosquitoCrew mod for bearing/fuel calls" or ""), 5)
        end
    )

    menuBuilt = true
    outTextLocal("Navigator: menu ready (crew window)", 5)
end

-----------Sound for Bombing Corrections------------------
-- v1.48 (Toni, 23 Dec): lateral calls on the bomb run. The angle is the bearing to the target
-- minus the ground track (as "Turn left / right for track"), in whole degrees, + = target right.
-- Within ON_DEG: "On target."; to SLIGHT_DEG: "Come slightly left / right."; more: "Come left /
-- right <n> degrees." Spoken from pieces via the mod (George: br_*, w_degrees); text only
-- without it.
CREW_TEXT.BR_LAT = { ON_DEG = 2, SLIGHT_DEG = 5, QUIET_S = 10, MIN_DIST_M = 300 }
function CREW_TEXT.BR_LAT.classify(d)
    local BL = CREW_TEXT.BR_LAT
    local n = math.floor(math.abs(d) + 0.5)
    local side = d > 0 and "right" or "left"
    if n <= BL.ON_DEG then return { kind = "on", n = n } end
    if n <= BL.SLIGHT_DEG then return { kind = "slight", side = side, n = n } end
    return { kind = "come", side = side, n = math.min(n, 180) }
end
function CREW_TEXT.BR_LAT.measure()
    local p = getPlayerPos()
    if not (p and activeMarker and activeMarker.pos) then return nil end
    local brg, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local track_deg, gs_kts = getPlayerGroundTrackAndSpeed()
    if not (brg and dist_m and track_deg and gs_kts) or gs_kts <= 60 or dist_m <= CREW_TEXT.BR_LAT.MIN_DIST_M then return nil end
    return CREW_TEXT.BR_LAT.classify((brg - track_deg + 540) % 360 - 180)
end
function CREW_TEXT.BR_LAT.pieces(c)
    if c.kind == "on" then return { "br_on_target" } end
    if c.kind == "slight" then return { "br_slightly_" .. c.side } end
    local list = { "br_come_" .. c.side }
    addAll(list, numberPieces(c.n))
    list[#list + 1] = "w_degrees"
    return list
end
function CREW_TEXT.BR_LAT.text(c)
    if c.kind == "on" then return "on target" end
    if c.kind == "slight" then return "come slightly " .. c.side end
    return string.format("come %s %d degrees", c.side, c.n)
end
function CREW_TEXT.BR_LAT.say(c)
    sayPieces(CREW_TEXT.BR_LAT.pieces(c))
end

-- v1.50: the clip names, for the one combined bomb-run call (CREW_TEXT.BR_LAT.combined)
function CREW_TEXT.BR_LAT.altClip(altRounded)
    if math.abs(altRounded) < 50 then return "alt_on" end
    if altRounded > 0 then
        if altRounded < 100 then return "alt_50_high" elseif altRounded < 200 then return "alt_100_high"
        elseif altRounded < 250 then return "alt_200_high" else return "alt_over200_high_1" end
    end
    if altRounded > -100 then return "alt_50_low" elseif altRounded > -200 then return "alt_100_low"
    elseif altRounded > -250 then return "alt_200_low" else return "alt_over200_low_1" end
end
function CREW_TEXT.BR_LAT.spdClip(gsRounded)
    if math.abs(gsRounded) < 10 then return "spd_on" end
    if gsRounded > 0 then
        if gsRounded < 20 then return "spd_10_fast" elseif gsRounded < 30 then return "spd_20_fast" else return "spd_over20_fast_1" end
    end
    if gsRounded > -20 then return "spd_10_slow" elseif gsRounded > -30 then return "spd_20_slow" else return "spd_over20_slow_1" end
end
local function playAltSound(altRounded) navSound(CREW_TEXT.BR_LAT.altClip(altRounded) .. ".ogg") end
local function playSpeedSound(gsRounded) navSound(CREW_TEXT.BR_LAT.spdClip(gsRounded) .. ".ogg") end
----------------------------------------------------------------
-- Co‑Pilot Deviation Calculations on Bomb Run
----------------------------------------------------------------
local function updateBombRunCorrections()
    if not BombCalcState.active then return end

    local unit = getPlayerUnit()
    if not unit or not unit:isExist() then return end
    if not unit:getPlayerName() then return end

    local p = unit:getPoint()
    local altitude_ft = p.y * M_TO_FT
    local _, gs_kts = getPlayerGroundTrackAndSpeed()

    local initAlt = BombCalcState.initAltitude_ft
    local initGS  = BombCalcState.initGS_kts

    if not initAlt or not initGS then return end

    local altDiff = altitude_ft - initAlt
    local gsDiff  = gs_kts - initGS

    local altRounded = math.floor((altDiff / 50) + 0.5) * 50
    local gsRounded  = math.floor((gsDiff / 10) + 0.5) * 10

    -- v1.50 (Toni, 25 Dec): one call every BOMB_CORRECTION_INTERVAL with all three, in turn -
    -- speed, altitude, track ("On speed / on altitude / come left nine degrees") - then a pause.
    -- (v1.48 gave one of the three per 8 s slot, so the track call came only every 24 s.) None in
    -- the last QUIET_S before release (the drop cue "Prepare to drop ... drop now!" has the air)
    -- or after "Bombs away". Without the mod: speed and altitude from the mission's sounds.
    local BL = CREW_TEXT.BR_LAT
    local ttd = BL.ttd and BL.ttd()     -- computeTimeToDrop (defined further down)
    local quiet = BombCalcState.bombsAwayCalled or (ttd and ttd < BL.QUIET_S)
    local lat = BL.measure()
    if quiet then
        if not BombCalcState.quietLogged then
            BombCalcState.quietLogged = true
            env.info(string.format("Navigator: bomb run corrections quiet - %s", BombCalcState.bombsAwayCalled and "bombs away" or string.format("%.0f s to release", ttd)))
        end
    else
        local list = { BL.spdClip(gsRounded), "/", BL.altClip(altRounded) }
        if lat and not CREW_TEXT.cuesQuiet("bomb run track") then
            list[#list + 1] = "/"
            addAll(list, BL.pieces(lat))
        end
        if not sayPieces(list) then
            -- mission's own sounds play at once, so the altitude clip waits for the speed clip
            playSpeedSound(gsRounded)
            timer.scheduleFunction(function() playAltSound(altRounded) return nil end, nil, timer.getTime() + 2.6)
        end
    end

    ---altitude message---
    local altMsg = ""
    if math.abs(altRounded) < 50 then
        altMsg = "on altitude"
    elseif altRounded > 0 then
        altMsg = string.format("%d ft high", altRounded)
    else
        altMsg = string.format("%d ft low", math.abs(altRounded))
    end

    ---speed message

    local gsMsg = ""
    if math.abs(gsRounded) < 10 then
        gsMsg = "on speed"
    elseif gsRounded > 0 then
        gsMsg = string.format("%d knots fast", gsRounded)
    else
        gsMsg = string.format("%d knots slow", math.abs(gsRounded))
    end

    local msg = string.format("Bomb Run Correction: You are %s and %s", altMsg, gsMsg)
    if lat then msg = msg .. ", " .. CREW_TEXT.BR_LAT.text(lat) end
    outTextLocal(msg, 5, "corr")

end
----------------------------------------------------------------
-- Nav and fuel displays
----------------------------------------------------------------
----------------------------------------------------------------
-- Release timing (v2.0)
----------------------------------------------------------------
-- Seconds of lead for the "Bombs away" call (reaction time). 0 = call it
-- at the computed release instant.
local BOMBS_AWAY_LEAD_S = 0

-- Seconds until release, from a fresh drag-corrected solution at the
-- aircraft's current height and groundspeed. nil if it can't be solved.
local function computeTimeToDrop()
    if not BombCalcState.active or not activeMarker or not activeMarker.pos then return nil end
    local u = getPlayerUnit()
    if not u then return nil end
    local ok, fwd = pcall(calculateBombReleasePoint, u, activeMarker.pos)
    if not ok or not fwd then return nil end
    local _, gs_kts = getPlayerGroundTrackAndSpeed()
    if not gs_kts or gs_kts <= 1 then return nil end
    local _, dist_m = getGridBearingAndRange(u:getPoint(), activeMarker.pos)
    return (dist_m - fwd) / (gs_kts / MPS_TO_KTS) - BOMBS_AWAY_LEAD_S
end
CREW_TEXT.BR_LAT.ttd = computeTimeToDrop   -- v1.48: for the quiet time in updateBombRunCorrections

-- v1.51 (Toni, 26 Dec): "Bombs away" only when the bombs have really gone: the mod sees the bomb count
-- on the stations drop, says "Navigator: Bombs away!" itself and sets flag 7703 = 1 (once per stick).
-- Here that ends the bomb run's calls (bombsAwayCalled) and the drop cue. The computed release moment
-- only ends the drop cue's timing now; without the mod there is no "Bombs away" call.
CREW_TEXT.BA = { FLAG = "7703" }
timer.scheduleFunction(function(_, t)
    local ok, v = pcall(trigger.misc.getUserFlag, CREW_TEXT.BA.FLAG)
    if ok and (tonumber(v) or 0) > 0 then
        trigger.action.setUserFlag(CREW_TEXT.BA.FLAG, 0)
        env.info("Navigator: bombs away (the mod saw the bomb count drop)")
        if BombCalcState.active then
            BombCalcState.bombsAwayCalled = true
            dropCue.sentMs = nil
            pcall(trigger.action.setUserFlag, DROP_CUE.FLAG, 0)
        end
    end
    return t + 0.2
end, nil, timer.getTime() + 1)

local function fireBombsAway()
    if BombCalcState.bombsAwayCalled or BombCalcState.releasePassed or not BombCalcState.active then return end
    BombCalcState.releasePassed = true          -- v1.51: the computed moment, once per run
    dropCue.sentMs = nil
    pcall(trigger.action.setUserFlag, DROP_CUE.FLAG, 0)
    local nh = CREW_TEXT.DF.notHere("Bomb impact reports", false)   -- r1: no shot event in the client world; r2 (16 Dec): the bridge forwards it
    if nh then outTextLocal("Navigator: " .. nh .. ".", 8) end
end

-- How far out the release timer is armed: room for the drop cue plus one
-- display interval (v2.8; was UPDATE_INTERVAL + 1).
local function bombsAwayArmWindow()
    return DROP_CUE.LEAD_S + UPDATE_INTERVAL + 1
end

-- Arms a one-shot timer chain up to the release moment; each step re-solves
-- (handles speed/height changes on the run), keeps the drop cue's release
-- time current and fires "Bombs away" at release.
local function scheduleBombsAway(t)
    if BombCalcState.bombsAwayCalled or BombCalcState.releasePassed or BombCalcState.bombsAwayTimer then return end
    local armedAt, armedTtd = timer.getTime(), t
    local function check(_, now)
        BombCalcState.bombsAwayTimer = nil
        if BombCalcState.bombsAwayCalled or not BombCalcState.active then return nil end
        local ttd = computeTimeToDrop()
        if ttd then
            armedAt, armedTtd = now, ttd
        else
            ttd = armedTtd - (now - armedAt)   -- no fresh solution: count down the last one
        end
        if ttd <= 0.1 then
            fireBombsAway()
            return nil
        end
        if ttd > bombsAwayArmWindow() + 2 then   -- run changed; main loop will re-arm
            dropCueReset()
            return nil
        end
        local step = math.min(ttd, 0.5)
        local nextIn = dropCueUpdate(ttd)
        if nextIn and nextIn > 0.02 then step = math.min(step, nextIn) end
        BombCalcState.bombsAwayTimer = true
        return now + step
    end
    BombCalcState.bombsAwayTimer = true
    timer.scheduleFunction(check, nil, timer.getTime() + 0.05)
end

local function updateNavDisplay()
    if not NAV_ACTIVE then return end

    local p = getPlayerPos()
    if not p then
        outTextLocal("Navigator: No player unit detected", 3)
        return
    end

    if not activeMarker or not activeMarker.pos then
        outTextLocal("Navigator: No active marker selected", 3)
        return
    end

    local brgTrue, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local brStr, distStr  = formatBR(brgTrue, dist_m, p)
    local track_deg, gs_kts = getPlayerGroundTrackAndSpeed()

    -- Turn cues: own 1 s loop since v3.0 (TURN_CUE.step, below)

    local trackStr = track_deg and fmtBearing(track_deg, p) or "---"
    local gsStr    = gs_kts   and string.format("%.0f kt", gs_kts)    or "---"
    local eteStr = "---"
    local ete_min = nil

    if gs_kts and gs_kts > 1 then
        local dist_nm = dist_m / M_PER_NM
        ete_min = (dist_nm / gs_kts) * 60
        eteStr = string.format("%.1f min", ete_min)
    end

    local label = activeMarker.tag

    if not BombCalcState.active then
        local etaStr = "---"
        if ete_min then
            local nowSec = timer.getAbsTime()
            local etaSec = nowSec + ete_min * 60
            etaSec = etaSec % 86400
            local etaH = math.floor(etaSec / 3600)
            local etaM = math.floor((etaSec % 3600) / 60)
            local etaS = math.floor(etaSec % 60)
            etaStr = string.format("%02d:%02d:%02d", etaH, etaM, etaS)
        end

        local msg = string.format(
            "NAV TO %s: BRG %s RNG %s ETA %s\nOUR CURRENT TRK %s GS %s ETE %s",
            label, brStr, distStr, etaStr, trackStr, gsStr, eteStr
        )
        outTextLocal(msg, UPDATE_INTERVAL - UPDATE_PAUSE_NAV, "nav")

    else
        local timeToDrop = computeTimeToDrop()
        if not timeToDrop and ete_min and BombCalcState.fallTime then
            timeToDrop = ete_min * 60 - BombCalcState.fallTime   -- fallback: vacuum-style
        end

        local dropStr = "---"
        if timeToDrop then
            dropStr = timeToDrop >= 0 and string.format("%.1f s", timeToDrop) or "PASSED release point"
        end

        local msg = string.format(
            "NAV TO %s: BRG %s RNG %s\nOUR CURRENT TRK %s\nDrop in %s",
            label,
            brStr,
            distStr,
            trackStr,
            dropStr
        )

        -- The display only refreshes every few seconds, so instead of
        -- calling "Bombs away" up to one interval early, schedule it for
        -- the computed release moment (v2.0). Armed early enough for the
        -- 5 s drop cue (v2.8).
        if timeToDrop and timeToDrop <= bombsAwayArmWindow() then
            scheduleBombsAway(timeToDrop)
        end

        outTextLocal(msg, UPDATE_INTERVAL - UPDATE_PAUSE_BOMB, "nav")
    end
end

-----------------------LANDING ALTITUDE CALLOUT----------------------
local function landingCalloutLoop(_, time)
  local unit = getPlayerUnit()
  if not unit or not unit:isExist() then
    -- No player yet; keep polling
    aglWasInAir = false
    lastAgl_ft = nil
    return time + 1.0
  end

  local inAir = unit:inAir() == true  -- airborne state [web:101]
  local agl_ft = getPlayerAGL_ft()

  -- (Re)arm when we become airborne (i.e., ready for the *next* landing)
  if inAir and not aglWasInAir then
    aglArmed10 = true
    aglArmed5  = true
    lastAgl_ft = agl_ft
  end

  -- Fire once on DOWNWARD crossing while airborne
  if inAir and agl_ft and lastAgl_ft then
    if aglArmed10 and lastAgl_ft > 15 and agl_ft <= 15 then
      outTextLocal("Ten feet above", 2)
      navSound("10_height above.ogg")
      aglArmed10 = false
    end
    if aglArmed5 and lastAgl_ft > 10 and agl_ft <= 10 then
      outTextLocal("Five feet above", 2)
      navSound("5_height above.ogg")
      aglArmed5 = false
    end
  end

  -- Touchdown: reset (next takeoff will re-arm)
  if (not inAir) and aglWasInAir then
    aglArmed10 = false
    aglArmed5  = false
    lastAgl_ft = nil
  end

  if inAir then
    lastAgl_ft = agl_ft
  end

  -- v3.11: Nav Updates off once settled on the ground (re-armed in the air)
  local G = CREW_TEXT.GROUND
  if inAir then
    G.since, G.done = nil, false
  elseif G.navOff and not G.done then
    G.since = G.since or time
    if time - G.since >= G.SETTLE_S then
      G.done = true
      if NAV_ACTIVE and not BombCalcState.active then
        NAV_ACTIVE = false
        outTextLocal("Navigator: on the ground - BRG/RNG STOPPED", 5)
      end
    end
  end
  aglWasInAir = inAir

  return time + LANDING_LOOP_INTERVAL
end

----------------------------------------------------------------
-- Marker handler (global marks, but menu/use is per-player)
----------------------------------------------------------------
local MarkerHandler = {}

-- v3.9: was this mark placed by the player? DCS gives the unit that placed
-- it as event.initiator. Compared by unit name.
-- v3.15: DCS often sends player marks with no initiator (seen in single
-- player: a "JU88" mark was never listed). A mark with no initiator now
-- counts as yours when you can see it (all / your coalition / your group)
-- and it isn't one of this script's own marks (AUTO TARGET).
function MarkerHandler.isOwn(event)
    local u = getPlayerUnit()
    if not u then return false end
    local ini = event.initiator
    if ini then
        local ok, name = pcall(function() return ini:getName() end)
        return ok and name ~= nil and name == u:getName()
    end
    if type(event.text) == "string" and event.text:upper() == "AUTO TARGET" then return false end
    local okC, coa = pcall(function() return u:getCoalition() end)
    local c, g = tonumber(event.coalition), tonumber(event.groupID)
    if c and c >= 0 and okC and coa and c ~= coa then return false end
    if g and g >= 0 and PLAYER_GROUP_ID and g ~= PLAYER_GROUP_ID then return false end
    return true
end

-- Label for one of the player's own marks: first line of its text, trimmed,
-- or "Mark <idx>" when it has none.
function MarkerHandler.ownLabel(event)
    local t = type(event.text) == "string" and event.text or ""
    t = (t:match("^[^\r\n]*") or ""):gsub("^%s+", ""):gsub("%s+$", "")
    if t == "" then return "Mark " .. tostring(event.idx) end
    if #t > 24 then t = t:sub(1, 24) end
    if t:upper():match("^WP%d+$") then t = t .. " mark" end   -- not a waypoint tag
    return t
end

function MarkerHandler.isDF(text)
    local ok, hz = pcall(function() return CREW_TEXT.DF.parse(text) end)
    return ok and hz ~= nil
end

function MarkerHandler:onEvent(event)
    if NEAREST_MOVING then return end   -- v3.20: the vectors threshold mark being replaced
    if event.id == world.event.S_EVENT_MARK_CHANGE
       or event.id == world.event.S_EVENT_MARK_ADDED then
        local tag, own = normalizeTag(event.text), false
        local scriptMark = CREW_TEXT.TGT.scriptMark(event.idx)
        if scriptMark and tag ~= "NEAREST" then
            tag = nil   -- v3.28: the script's own marks (AUTO TARGET) are never listed or tagged
        elseif not tag and not MarkerHandler.isDF(event.text) and MarkerHandler.isOwn(event) then
            tag, own = MarkerHandler.ownLabel(event), true
        end
        local old = markers[event.idx]
        env.info(string.format("Navigator: mark %s %q initiator=%s coalition=%s group=%s -> %s",
            tostring(event.idx), tostring(event.text), event.initiator and "unit" or "none",
            tostring(event.coalition), tostring(event.groupID), tag and ("listed as " .. tag) or "not listed"))
        if tag then
            if old and old.tag == tag then
                old.pos, old.txt = event.pos or old.pos, event.text
                return
            end
            CREW_TEXT.TGT.n = CREW_TEXT.TGT.n + 1
            local m = {
                id  = event.idx,
                pos = event.pos,
                txt = event.text,
                tag = tag,
                own = own,
                seq = CREW_TEXT.TGT.n   -- v3.27: newest TGT marker wins
            }
            markers[event.idx] = m

            buildNavigatorMenu()
            rebuildMarkerMenu()

            if not activeMarker or (old and activeMarker == old) then
                activeMarker = m
            end

            outTextLocal(
                string.format("Navigator: %s marker set", tag),
                5
            )
        elseif old then
            -- renamed to something that is neither a named marker nor ours
            markers[event.idx] = nil
            if activeMarker == old then activeMarker = nil end
            rebuildMarkerMenu()
            outTextLocal(
                string.format("Navigator: %s marker removed", old.tag),
                5
            )
        end

    elseif event.id == world.event.S_EVENT_MARK_REMOVED then
        if markers[event.idx] then
            local removedTag = markers[event.idx].tag
            markers[event.idx] = nil

            if activeMarker and activeMarker.id == event.idx then
                activeMarker = nil
            end

            rebuildMarkerMenu()

            outTextLocal(
                string.format("Navigator: %s marker removed", removedTag),
                5
            )
        end
    end
end

world.addEventHandler(MarkerHandler)

-- v1.24: a waypoint typed / pasted in the crew window or the strip map, or taken with the F10
-- crosshair (Common\Waypoint\Waypoint.lua). The hook calls DCSCREW_WPT[...](e) through
-- a_do_script; e looks like an S_EVENT_MARK_ADDED (text = the tag, or the label / "WPT n").
-- The point becomes an F10 mark of the player's group (not on an MP client: no marks there) and
-- the active marker, so it counts like a mark with that tag (Direct to, bomb run, LZ brief).
-- ASSUMED (not tested in DCS): markToGroup sends S_EVENT_MARK_ADDED at once (as the NEAREST
-- marks expect); if not, the event is handed to MarkerHandler here.
DCSCREW_WPT = DCSCREW_WPT or {}
DCSCREW_WPT["Mosquito"] = function(e)
    if CREW_TEXT.SLOT.idle or not getPlayerUnit() or type(e) ~= "table" or not e.pos then return false end
    if not markers[e.idx] and not (mist and mist.client) and PLAYER_GROUP_ID then
        pcall(trigger.action.markToGroup, e.idx, e.text, e.pos, PLAYER_GROUP_ID, false, "")
    end
    if not markers[e.idx] then MarkerHandler:onEvent(e) end
    local m = markers[e.idx]
    if not m then return false end
    activeMarker, NAV_ACTIVE = m, true
    outTextLocal("Navigator: Direct to " .. tostring(m.tag), 7)
    return true
end

----------------------------------------------------------------
-- BOMB IMPACT REPORTS (v2.1)
----------------------------------------------------------------
-- On S_EVENT_SHOT for a bomb released by the player, the weapon is polled
-- until it reaches the ground. Poll interval shrinks as it nears the
-- ground (adaptive, ~2 cm..0.5 s) and the impact point is interpolated
-- between the last two samples, so the result is accurate to a few metres.
-- If the bomb is destroyed before it is seen at ground level (it hit a
-- building/vehicle, or exploded on contact between polls), the last
-- sample is extended along its velocity with land.getIP().
local IMPACT_MSG_TIME     = 10     -- seconds the impact message stays up
local IMPACT_GROUND_AGL_M = 1.5    -- "on the ground" threshold
local IMPACT_MAX_TRACK_S  = 180    -- give up after this long

local function isBombWeapon(weapon)
    local ok, desc = pcall(function() return weapon:getDesc() end)
    if ok and desc then
        if desc.category ~= nil and Weapon and Weapon.Category then
            return desc.category == Weapon.Category.BOMB, desc
        end
        local tn = desc.typeName or ""
        if tn:find("Bomb") then return true, desc end
    end
    return false, nil
end

local function bombLabelFor(typeName)
    for _, b in ipairs(BOMB_BALLISTICS) do
        if typeName and typeName:find(b.pattern) then return b.label end
    end
    return "bomb"
end

-- v1.49 (Toni, 23 Dec): one report per stick. Bombs released within GAP_S of the one before
-- are one stick; when the last of them is down (or lost) the Navigator gives one line with
-- the mean of the distances from the target (and the mean long / short, left / right), and
-- the Navigator says "Looks like we hit about <n> metres from the target." (rounded to 10 m;
-- "Looks like a direct hit!" under 5 m; "Looks like we missed by over a kilometre." from
-- 995 m). Spoken from pieces via the mod (George: br_hit_about, w_metres_from_target,
-- br_direct_hit, br_missed_km); text only without it.
CREW_TEXT.STICK = { GAP_S = 3, SETTLE_S = 1, cur = nil }
function CREW_TEXT.STICK.open(now)
    local S = CREW_TEXT.STICK
    local st = S.cur
    if not st or st.closed or now - st.lastRelease > S.GAP_S then
        st = { n = 0, pending = 0, hits = {}, lastRelease = now }
        S.cur = st
    end
    st.n, st.pending, st.lastRelease = st.n + 1, st.pending + 1, now
    return st
end
function CREW_TEXT.STICK.done(st)
    -- one bomb of the stick is down or lost; report when none is still falling
    st.pending = st.pending - 1
    if st.pending > 0 or st.closed then return end
    timer.scheduleFunction(function()
        if st.pending > 0 or st.closed then return nil end
        st.closed = true
        CREW_TEXT.STICK.report(st)
        return nil
    end, nil, timer.getTime() + CREW_TEXT.STICK.SETTLE_S)
end
function CREW_TEXT.STICK.add(rec, dist, along, cross)
    local st = rec.stick
    if not st then return end
    st.hits[#st.hits + 1] = { dist = dist, along = along, cross = cross, label = rec.label, targetName = rec.targetName }
    rec.stickDone = true
    CREW_TEXT.STICK.done(st)
end
function CREW_TEXT.STICK.lost(rec)
    if rec.stick and not rec.stickDone then rec.stickDone = true; CREW_TEXT.STICK.done(rec.stick) end
end
function CREW_TEXT.STICK.pieces(mean)
    if mean < 5 then return { "br_direct_hit" } end
    local m = math.floor(mean / 10 + 0.5) * 10
    if m >= 1000 then return { "br_missed_km" } end
    local list = { "br_hit_about" }
    addAll(list, numberPieces(m))
    list[#list + 1] = "w_metres_from_target"
    return list
end
function CREW_TEXT.STICK.report(st)
    local n = #st.hits
    if n == 0 then
        outTextLocal("Navigator: bomb impacts not seen", IMPACT_MSG_TIME)
        return
    end
    local sd, sa, sc = 0, 0, 0
    for _, h in ipairs(st.hits) do sd, sa, sc = sd + h.dist, sa + h.along, sc + h.cross end
    local mean, along, cross = sd / n, sa / n, sc / n
    local parts = {}
    if math.abs(along) >= 1 then parts[#parts + 1] = string.format("%.0f m %s", math.abs(along), along > 0 and "long" or "short") end
    if math.abs(cross) >= 1 then parts[#parts + 1] = string.format("%.0f m %s", math.abs(cross), cross > 0 and "right" or "left") end
    local distStr = (USE_NAUTICAL_MILES or mean < 1000) and string.format("%.0f m", mean) or string.format("%.2f km", mean / 1000)
    local what = (n == 1) and ("Bomb (" .. st.hits[1].label .. ")") or string.format("%d bombs", n)
    if st.n > n then what = what .. string.format(" (%d of %d seen)", n, st.n) end
    outTextLocal(string.format("Navigator: %s - %s %s from %s%s", what, (n == 1) and "impact" or "mean impact", distStr, st.hits[1].targetName,
        (#parts > 0) and (" (" .. table.concat(parts, ", ") .. ")") or ""), IMPACT_MSG_TIME)
    env.info(string.format("Navigator: stick of %d (%d seen) mean dist=%.1fm along=%.1fm cross=%.1fm", st.n, n, mean, along, cross))
    sayPieces(CREW_TEXT.STICK.pieces(mean))
end

local function reportBombImpact(rec, impact)
    local tgt = rec.target
    local dx = impact.x - tgt.x            -- north
    local dz = impact.z - tgt.z            -- east
    local dist = math.sqrt(dx * dx + dz * dz)
    local along = dx * rec.ux + dz * rec.uz        -- + = long (beyond target)
    local cross = -dx * rec.uz + dz * rec.ux       -- + = right of track

    local function part(v, pos, neg)
        if math.abs(v) < 1 then return nil end
        return string.format("%.0f m %s", math.abs(v), v > 0 and pos or neg)
    end
    local parts = {}
    parts[#parts+1] = part(along, "long", "short")
    parts[#parts+1] = part(cross, "right", "left")
    local detail = (#parts > 0) and (" - " .. table.concat(parts, ", ")) or ""

    local distStr
    if USE_NAUTICAL_MILES or dist < 1000 then
        distStr = string.format("%.0f m", dist)
    else
        distStr = string.format("%.2f km", dist / 1000)
    end

    -- v1.49 (Toni, 23 Dec): no line per bomb; the stick's mean is reported once (CREW_TEXT.STICK)
    CREW_TEXT.STICK.add(rec, dist, along, cross)

    env.info(string.format(
        "Navigator: impact bomb=%d type=%s dist=%.1fm along=%.1fm cross=%.1fm flight=%.2fs releaseH=%.0fm releaseGS=%.1fm/s method=%s dragScale=%.2f",
        rec.n, tostring(rec.typeName), dist, along, cross, impact.t - rec.t0,
        rec.releaseH, rec.releaseGS, impact.method, BOMB_DRAG_SCALE))
end

local function trackBomb(rec, now)
    local w = rec.weapon
    local exists = false
    pcall(function() exists = w:isExist() end)

    if exists then
        local p = w:getPoint()
        local v = w:getVelocity()
        local agl = p.y - (land.getHeight({ x = p.x, y = p.z }) or 0)

        if agl <= IMPACT_GROUND_AGL_M then
            -- Project the last little bit (<= IMPACT_GROUND_AGL_M) to the
            -- ground along the current velocity; if already below ground,
            -- interpolate back between the last two samples.
            local impact = { x = p.x, z = p.z, t = now, method = "sample" }
            local descent = -(v.y or 0)
            if agl >= 0 and descent > 0.5 then
                local dt = agl / descent
                impact.x, impact.z, impact.t = p.x + v.x * dt, p.z + v.z * dt, now + dt
                impact.method = "project"
            elseif agl < 0 and rec.last and rec.last.agl > 0 then
                local f = rec.last.agl / (rec.last.agl - agl)
                impact.x = rec.last.p.x + (p.x - rec.last.p.x) * f
                impact.z = rec.last.p.z + (p.z - rec.last.p.z) * f
                impact.t = rec.last.t + (now - rec.last.t) * f
                impact.method = "interp"
            end
            reportBombImpact(rec, impact)
            return nil
        end

        rec.last = { p = p, v = v, agl = agl, t = now }
        if now - rec.t0 > IMPACT_MAX_TRACK_S then CREW_TEXT.STICK.lost(rec); return nil end

        -- next poll: about half the estimated time to ground
        local descent = -(v.y or 0)
        local ttg = (descent > 1) and (agl / descent) or 1
        local dt = ttg * 0.5
        if dt > 0.5 then dt = 0.5 elseif dt < 0.01 then dt = 0.01 end
        return now + dt
    end

    -- Weapon gone before we saw it at ground level.
    local last = rec.last
    if not last then CREW_TEXT.STICK.lost(rec); return nil end
    local v = last.v
    local speed = math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
    local impact = { x = last.p.x, z = last.p.z, t = last.t, method = "lastpos" }
    if speed > 1 then
        local dir = { x = v.x / speed, y = v.y / speed, z = v.z / speed }
        local ok, ip = pcall(land.getIP, last.p, dir, speed * (now - last.t) + 50)
        if ok and ip then
            impact.x, impact.z = ip.x, ip.z
            impact.t = last.t + math.sqrt((ip.x - last.p.x)^2 + (ip.y - last.p.y)^2 + (ip.z - last.p.z)^2) / speed
            impact.method = "getIP"
        else
            local dtl = now - last.t
            impact.x, impact.z = last.p.x + v.x * dtl, last.p.z + v.z * dtl
            impact.method = "extrap"
        end
    end
    reportBombImpact(rec, impact)
    return nil
end

local ImpactHandler = {}

function ImpactHandler:onEvent(event)
    if event.id ~= world.event.S_EVENT_SHOT then return end
    local init = event.initiator
    if not init or not PLAYER_UNIT_NAME then return end
    local okName, name = pcall(function() return init:getName() end)
    if not okName or name ~= PLAYER_UNIT_NAME then return end

    local w = event.weapon
    if not w then return end
    local isBomb, desc = isBombWeapon(w)
    if not isBomb then return end

    -- Target: bomb-run target, else whatever is selected.
    if not activeMarker or not activeMarker.pos then
        outTextLocal("Navigator: Bomb released - no target selected, impact not scored", 5)
        return
    end

    local up = init:getPoint()
    local uv = init:getVelocity()
    local gs = math.sqrt(uv.x * uv.x + uv.z * uv.z)
    local ux, uz = 1, 0
    if gs > 1 then ux, uz = uv.x / gs, uv.z / gs end

    BombCalcState.bombCount = (BombCalcState.bombCount or 0) + 1
    local now = timer.getTime()
    local rec = {
        n          = BombCalcState.bombCount,
        weapon     = w,
        typeName   = desc and desc.typeName,
        label      = bombLabelFor(desc and desc.typeName),
        target     = { x = activeMarker.pos.x, z = activeMarker.pos.z },
        targetName = (activeMarker.tag == "TGT_WP" or activeMarker.tag == "TGT") and "target" or (activeMarker.tag or "target"),
        ux = ux, uz = uz,
        t0 = now,
        releaseH  = up.y - (land.getHeight({ x = up.x, y = up.z }) or 0),
        releaseGS = gs,
    }
    rec.stick = CREW_TEXT.STICK.open(now)   -- v1.49: one report per stick
    timer.scheduleFunction(function(_, t) return trackBomb(rec, t) end, nil, now + 0.1)
end

world.addEventHandler(ImpactHandler)


-- "Turn left / right for track" (v3.0): checked every second in its own loop
-- so the spacing is TURN_CUE.interval (the display loop runs every 12 s);
-- only with nav updates on, Settings > Toggle Turn Cues on and in the air.
function TURN_CUE.step()
    if not (NAV_ACTIVE and TURN_CUE.on and activeMarker and activeMarker.pos) then return end
    if BombCalcState.active then return end   -- v1.48: the bomb run's own track calls instead
    local now = timer.getTime()
    if (now - TURN_CUE.last) < TURN_CUE.interval then return end
    local u = getPlayerUnit()
    if not u then return end
    local okA, inAir = pcall(u.inAir, u)
    if not (okA and inAir == true) then return end
    local p = getPlayerPos()
    if not p then return end
    local brgTrue, dist_m = getGridBearingAndRange(p, activeMarker.pos)
    local track_deg, gs_kts = getPlayerGroundTrackAndSpeed()
    if not (brgTrue and track_deg and gs_kts and dist_m) then return end
    if gs_kts <= 60 or dist_m <= 1000 then return end
    -- signed smallest diff: + means bearing is to the right of current track
    local diff = (brgTrue - track_deg + 540) % 360 - 180
    -- v3.24 / minor fix 9: quiet while vectors are on (also the strip map's, DCSCREW_VEC)
    if math.abs(diff) > TURN_CUE.deg and CREW_TEXT.cuesQuiet("turn") then TURN_CUE.last = now; return end
    if diff > TURN_CUE.deg then
        navSound("Turn Right for Track.ogg")
        TURN_CUE.last = now
    elseif diff < -TURN_CUE.deg then
        navSound("Turn Left for Track.ogg")
        TURN_CUE.last = now
    end
end

----------------------------------------------------------------
-- Main update
----------------------------------------------------------------
local function updateNavigator()
    sampleFuelBurn()
    updateNavDisplay()
    local ok, err = pcall(voiceReadoutsStep)
    if not ok then env.error("Navigator: voice readout error: " .. tostring(err)) end
end

-----------LOOPS--------------
local function sideslipLoop(_, time)
    pcall(sideslipStep)
    return time + SIDESLIP_UPDATE_SEC
end

timer.scheduleFunction(sideslipLoop, nil, timer.getTime() + 1)

local function bombCorrectionLoop(_, time)
    pcall(updateBombRunCorrections)
    return time + BOMB_CORRECTION_INTERVAL
end

timer.scheduleFunction(bombCorrectionLoop, nil, timer.getTime() + 2)

local function mainLoop(arg, time)
    pcall(updateNavigator)
    return time + UPDATE_INTERVAL
end

timer.scheduleFunction(mainLoop, {}, timer.getTime() + 2)

timer.scheduleFunction(function(_, time)
    local ok, err = pcall(TURN_CUE.step)
    if not ok then env.error("Navigator: turn cue error: " .. tostring(err)) end
    return time + 1
end, nil, timer.getTime() + 2)

timer.scheduleFunction(landingCalloutLoop, nil, timer.getTime() + 1.0)


-- DCSCrew 1.09 (PENDING item 1): follow the mod's Metric/Imperial setting (flag UNITS.FLAG)
timer.scheduleFunction(function(_, time)
    pcall(UNITS.mirror)
    return time + 0.5
end, nil, timer.getTime() + 0.5)

outTextLocal(
    "Navigator LOADED – Enter aircraft, place IP/TGT/LZ/PZ/HOME markers or use mission waypoints",
    7
)
