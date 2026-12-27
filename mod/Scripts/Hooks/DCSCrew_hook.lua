----------------------------------------------------------------
-- DCSCrew_hook.lua  v1.45
-- v1.45: Gazelle hover limits widened; Mosquito Navigator voice George; Stop Bomb Run closes the bomb doors and deselects the target; DCSCrew icon
-- v1.44: Gazelle hover crosswind (12 deg tilt) and Move Left / Right; strip map Follow by position in every aircraft; head select through submenus; Gazelle ballThreshold 0.4
-- v1.43: Gazelle Follow Viviane / Athos; head select for the wheel; Wheel Menu locks key presses locks nothing unless only the menu keys can be locked; tests on the Sandbox path (batch 1)
-- v1.42: wheel hit cells above the picture and to the hub / rim, the mouse selection stays; Wheel Menu locks key presses locks only the menu keys; head tracking probe (log only)
-- v1.41: the whole wheel slice takes the mouse; Special page Wheel Menu locks key presses; strip map helper v0.36 stops when DCS closes; Gazelle probe v0.03 (ADI bars and source selector)
-- v1.40: autoexec.cfg lists (userhooks + server only; bridge in protected missions too); Special page is the default at each mission start; Special page check boxes save; DF marks on MHz / FM; Gazelle T4 / NG voice calls; wheel mouse hover highlights the wedge; LZ brief only when selected; Control key wording; OH-6A RefAlt log once; Gazelle Viviane / Athos probe v0.02
-- v1.39: one crew mode (Sandbox with the mission bridge; Crew runs in selector removed); autoexec.cfg lines named in the log and on screen; Set up autoexec.cfg for DCSCrew.bat; Gazelle Viviane heading probe (log only); Gazelle main menu Hover requests control
-- v1.38: Special page "Add beacon sound"; Gazelle Hover submenu with Hover Control first; dynamic MP slot route from the aircraft or the F10 route tool presets; waypoint box wrong-hemisphere hint; Crew runs in Auto = Sandbox with the mission bridge
-- v1.37: strip map helper v0.35 closes the leftover cmd.exe tab; Gazelle: "Stabilize it for me please, Boss" on a hover decline, sideslip calls twice as lenient; Special page: sideslip call sensitivity + off, turn for track 10/20/30 deg + off
-- v1.36: strip map helper v0.34 (stale-request skip, heartbeat during builds, build time limit, big/unindexed .mbtiles hardening, helper restart); Special page labels not translated (no "Bunker 1"); mission bridge for the Gazelle (sandbox-first) in SP / host
-- v1.35: Middle Way (Crew runs in Auto/Mission/Sandbox, SP mission bridge, no damage report/F10 menu); wheel LESS/MORE; Gazelle: hover to 700 ft, Level Flt level-off on the collective, radio 25 kHz snap, NADIR to Current; OH-6A: autopilot level-off, radio device ids read from the mod, ARC-83 layered tuning
-- v1.34: Gazelle: pilot-override hands-off call, Level Flt probe/authority/altitude capture, hover step calls, collective 0.25, radios (VHF readback, intercom select); waypoint box clears on Use; strip map uses real mbtiles zoom levels
-- v1.33: Gazelle: bounded restore on a declined engage (no more full-forward cyclic), probe waits for settled stick reads, Level Flt starts from a centred cyclic, per-frame engage trace
-- v1.32: Gazelle: safe engage (fixed control slopes, trim offset only, restore on failure), early/saturation exits, tighter limits; magnetic brake off while the copilot flies (calls); Control - Level Flt; Hover Control; firmer position hold
-- v1.31: Gazelle hover hold: gates 6 kt / 200 fpm; collective sign from the probe (no collective jab at engage); roll/pitch retuned with an oscillation guard; 4 Hz raw log for 20 s
-- v1.30: SA342 Gazelle copilot (all variants, sandbox-first: crew always in client mode) with hover hold (wheel Hover / Control); Prev/Next Leg set the navigation target at once; strip map helper v0.33 restarts detached (no Windows Terminal tab left open)
-- v1.29: the strip map helper starts minimized (no empty cmd window); crew read-back "Radio tuned to ..." after a radio tuning; stopwatch arrow hides or shows its text panel, text boxes at 30 % background.
-- v1.28: vectors to a 3 NM final at 1,000 ft (join 6 NM, downwind 3.5 NM); no automatic steer/turn cues while vectors are on; no F10 menu (wheel only); one Window key opens the window and the menu; stopwatch in its own window (Show/Hide Stopwatch); LZ brief once per DCT waypoint.
-- v1.27: wheel labels DCT Marker / DCT Waypoint; strip map Prev Leg / Next Leg show the route leg and make its end waypoint the crew's reference (no diversion map).
-- v1.26: a waypoint sent to the crew with Use also asks for the diversion strip map (multiplayer client had none); "Manual WP:" label beside the waypoint entry box.
-- v1.25: protected single-player missions run the crew in client mode; strip map helper v0.32 (older helper replaced at DCS start, all modules reloaded per build); minute numbers beside the 1-minute ticks.
-- v1.24: multiplayer client: Mosquito bomb panel from the hook, object export (carriers, threats), airfield sides, stand-down; client NDB tuning, "ADF/R1155 to DF Mark", crew on/off per aircraft on the Special page; waypoint box (Common\Waypoint) and F10 point crosshair; strip map clock, minute marks, clickable map rows, helper at DCS start.
-- v1.23: the mod moves to Mods\Services\DCSCrew (this file is the small loader; Common\DCSCrew_loader.lua), DCS Options > Special page, bundled Python; crew on a multiplayer client (Common\Client); the wheel is the only crew menu layout; QFE in mmHg in radar vectors (ATCVectors; Navigator v3.30, UH-1H Copilot 0.14, Mi-8 0.08, OH-6A 0.10); strip map: short Auto tile label, CUM time in leg headers, leg times h:mm:ss, kneeboard in the same format; stripmap.py 0.42.
-- v1.22: ATC contact resolves terrain radio callsigns, e.g. Damgarten = MELODRAMA on GermanyCW (ATCContact 1.1, MapRadio 1.03).
-- v1.21: radar vectors need an ATC contact (Common\ATC\ATCContact.lua v1.0, from onRadioMessage) instead of the radio check, all aircraft (Navigator v3.29, UH-1H Copilot 0.13, Mi-8 0.07, OH-6A 0.09); strip map Divert and Request vectors for any aircraft (Common\ATC\ATCVectors.lua); strip map Options: tile drop-down with Browse..., Apply: All Aircraft / This Aircraft, show / hide map key; stripmap.py 0.41.
-- v1.20: strip maps for any aircraft (StripMap MissionRoute / Options, Prev/Next leg keys, tile chooser); no greeting after the mission stops; MagVar v1.3 (polls only in a running mission and this aircraft); Mi-8 270 L fuel call; HueyRadios 0.03 (knob-direction mislearn fix).
-- v1.19: Mosquito Navigator v3.28 (TGT marks: word inside, best rank then newest, own marks excluded); LZ brief QNH also in mmHg (UH-1H Copilot 0.12, Mi-8 0.06, OH-6A 0.08).
-- v1.18: crew window clean-up (core): "Options" panel, status box only there, title-bar status line, Sound test / Stop and the sound-test hotkey removed.
-- v1.17: Mosquito T1154 v0.27: "Radio is warming up, stand-by." (radio_warming_up) with the warm-up texts, once per warm-up.
-- v1.16: OH-6A "too slow" clip (cp_too_slow, knots at 40 kt only); Mosquito Navigator v3.27 (Bomb Run keeps a steered-to target, Target/TGT names).
-- v1.15: OH-6A autopilot texts without the throttle, "level it out" clip (cp_level_first).
-- v1.14: OH-6A collective hold on 2004 (its own collective axis; 2087 tried next), pitch-only text without it.
-- v1.13: OH-6A autopilot faster with the collective frozen, RefAlt 1000 ft rollover fix, slip-ball hold 2 s, hover power call without height limits.
-- v1.12: OH-6A autopilot smoothed (pitch-arg sign fix), altimeter drums learned, N2 low call, slip-ball sideslip calls, automatic strip map.
-- v1.11: OH-6A autopilot (copilot takes control: altitude, wings level, yaw damper), sideslip calls back for the copilots, Settings layout.
-- v1.10: OH-6A Cayuse profile (copilot, community mod), Settings > menu keys per aircraft.
-- v1.09: separate Metric/Imperial setting (altitudes m/ft, kg/lb), QNH mmHg, hover check up to 60 ft, Common vol copies.
-- v1.08: Mi-8MT profile (copilot + flight engineer), metric RefAlt mode, profile order.
-- v1.07: version only (no turn-for-track cues while radar vectors are on).
-- v1.06: version only (UH-1H reference altitude reads the pilot's AAU-7/A altimeter;
--        RefAlt v0.34).
-- v1.05: version only (Status > Damage: failure-event list removed, health and
--        "We're hit" kept).
-- v1.04: version only (UH-1H: hover torque call after 3 s, ship approaches from the
--        ship's heading, ship divert followed every 60 s).
-- v1.03: version only (UH-1H: vectors to ships / FARPs check the mission frequency,
--        hover torque call level-only and spoken as one line).
-- v1.02: the hook is now a small loader; the core moved to
--   Scripts\DCSCrew\Common\DCSCrew_core.lua. "Reload DCSCrew" (Settings button,
--   or the crew menu's Settings) loads the core, the profiles, the aircraft
--   modules and the stand-alone hooks (MosquitoAuto, MagVar) again without
--   restarting DCS; at mission load this happens by itself when a .lua / .dlg
--   file under Scripts\DCSCrew changed (config reloadOnChange = false: off).
--   A reload that fails (a file doesn't compile, a profile that loaded before
--   doesn't, the core doesn't build) keeps the old version running and says so.
--   This file itself is not reloaded (DCS restart needed after changing it).
--   Also v1.02 (core): wheel labels on one line, RESCAN flags on slot change,
--   built-in Channel radio table, UH-1H radios share the R1155's Radio.lua reader.
-- v1.01: R1155 finds the map's Radio.lua when the terrain folder has another name
--   (Cold War Germany: map GermanyCW, folder GermanyColdWar). Strip map: no stuck
--   build when the StripMap helper has never run. Sounds: the old
--   Scripts\MosquitoCrew\Sounds and Scripts\HueyCrew\Sounds folders are searched
--   last, so voice-set clips installed there still play.
-- One hook for the DCSCrew mod: AI crews for several DCS aircraft.
-- Merged from MosquitoCrew v0.44 (DH.98 Mosquito navigator) and HueyCrew v0.02
-- (UH-1H copilot and crew chief). Nothing in v1.00 is new behaviour: each
-- aircraft keeps what its old mod did, through its profile.
--
-- Not yet tested in DCS (offline tests only, see test\run_all.sh).
--
-- Layout (Saved Games\DCS\; v1.23: the mod moved from Scripts\DCSCrew\ to Mods\Services\DCSCrew\):
--   Scripts\Hooks\DCSCrew_hook.lua              this file (finds the mod root, runs the loader)
--   Mods\Services\DCSCrew\entry.lua              DCS Options > Special page (v1.23)
--   Mods\Services\DCSCrew\Common\DCSCrew_loader.lua  the hook's body (v1.23: was this file)
--   Mods\Services\DCSCrew\Common\DCSCrew_core.lua    the shared core (v1.02: was this file)
--   Mods\Services\DCSCrew\Common\               shared files: CrewWindow.dlg, MIST, StripMap\,
--                                                 Altitude\RefAlt.lua, Wheel\, Tools\, Sounds\
--   Mods\Services\DCSCrew\Aircraft\<name>\profile.lua   one folder per aircraft: profile, mission script,
--                                                 aircraft modules, Sounds\
--   Config\DCSCrewConfig.lua                      settings: shared at the top level, one table per
--                                                 aircraft (config.Mosquito, config["UH-1H"])
--   Logs\DCSCrew.log                              log; module lines are tagged "[Mosquito] ..."
--
-- How the core works:
--   * DCS.setUserCallbacks is called once, here (one dispatcher that forwards to
--     the current core; the stand-alone hooks get one forwarding table each). Profiles are found by listing
--     the root's Aircraft\ (each folder with a profile.lua, in name order).
--   * The player's aircraft type picks the profile (profile.match(type)). The
--     first profile (by folder name) is used until you sit in a matching aircraft,
--     and the last one used stays selected when you leave it.
--   * In a mission, in an aircraft no profile matches: the window doesn't open
--     (and hides), hotkeys do nothing, no mission script is loaded and no
--     aircraft module runs (so no cockpit reads).
--   * Switching aircraft (e.g. Mosquito -> UH-1H -> Mosquito) stops the old
--     profile's modules, retitles the one window, rebinds the hotkeys and asks
--     the new crew script for its menu.
--   * Sounds are looked up in the aircraft's Sounds\ first, then in Common\Sounds\
--     (volNN copies the same way).
--   * The flag ranges stay per aircraft (Mosquito 7701-8531, UH-1H 8701-9531), so
--     the mission scripts are unchanged.
--   * Old hooks (Scripts\Hooks\MosquitoCrew_hook.lua, HueyCrew_hook.lua): a warning
--     in the log and one on-screen message per mission. If the old hook is
--     actually running (it replaces its voice global), that aircraft is left to it
--     so there aren't two windows / two pollers.
--   * First run: Config\MosquitoCrewConfig.lua and Config\HueyCrewConfig.lua are
--     read into DCSCrewConfig.lua (logged; the old files are left alone).
--
-- Change history of the two parent mods: see MosquitoCrew v0.44 and HueyCrew v0.02
-- (their hooks' headers); the shipped behaviour is unchanged.
----------------------------------------------------------------
-- v1.23: this file is now only the loader. The mod moved to
-- Saved Games\DCS\Mods\Services\DCSCrew\ (entry.lua: DCS Options > Special page);
-- the hook's body is Common\DCSCrew_loader.lua there. Install: copy the zip's
-- Mods and Scripts folders into Saved Games\DCS (merge).
local VERSION = "1.53"

local okLfs, lfs = pcall(require, "lfs")
if not okLfs then lfs = nil end
local WD = lfs and lfs.writedir() or ""
-- v1.23: the mod root (path helper). The mod moves to Mods\Services\DCSCrew\
-- (entry.lua, DCS Options > Special page); Scripts\DCSCrew\ is the old place. The
-- first folder that holds Common\DCSCrew_loader.lua is the root (an old v1.22
-- Scripts\DCSCrew\ has none, so it is never picked over the new place); every path the core,
-- the profiles and the modules load (crew scripts injected into the mission, MIST,
-- sounds, the strip map's stripmap.py, Python) is built from it (H.root,
-- DCSCREW_LOADER.root). Saved data stays in Saved Games\DCS\DCSCrew\.
local ROOT_RELS = { [[Mods\Services\DCSCrew\]], [[Scripts\DCSCrew\]] }
local function fileExists(p)
    local f = io.open(p, "rb")
    if f then f:close(); return true end
    return false
end
local function findRoot()
    for _, rel in ipairs(ROOT_RELS) do
        if fileExists(WD .. rel .. [[Common\DCSCrew_loader.lua]]) then return rel end
    end
    return ROOT_RELS[1]
end
local ROOT_REL = findRoot()
local BASE_DIR = WD .. ROOT_REL
-- an old Scripts\DCSCrew\ folder next to the new Mods\Services\DCSCrew\: a warning
-- (log, on-screen once per mission, crew window); its files are not loaded
local OLD_ROOT = nil
if ROOT_REL ~= ROOT_RELS[#ROOT_RELS] and lfs and lfs.attributes then
    local okA, mode = pcall(lfs.attributes, WD .. [[Scripts\DCSCrew]], "mode")
    if okA and mode == "directory" then OLD_ROOT = WD .. [[Scripts\DCSCrew\]] end
end
-- v1.23: the rest of the hook (log, callbacks, core, reload) is the root's
-- Common\DCSCrew_loader.lua
local LOADER_PATH = BASE_DIR .. [[Common\DCSCrew_loader.lua]]
local function hookLog(msg)
    local f = io.open(WD .. [[Logs\DCSCrew.log]], "w")
    if f then f:write("[" .. os.date("%H:%M:%S") .. "] " .. tostring(msg) .. "\r\n"); f:close() end
    pcall(function() _G.log.write("DCSCrew", _G.log.INFO, tostring(msg)) end)
end
local function loadLoader()
    local f = io.open(LOADER_PATH, "rb")
    if not f then return false, "not found" end
    local text = f:read("*a"); f:close()
    local chunk, err = loadstring(text, "@" .. LOADER_PATH)
    if not chunk then return false, err end
    return pcall(chunk)
end
local okL, run = loadLoader()
if not okL or type(run) ~= "function" then
    hookLog("DCSCrew: can't load " .. LOADER_PATH .. ": " .. tostring(run) ..
        " - copy the zip's Mods and Scripts folders into Saved Games\\DCS (merge)")
else
    local okR, errR = pcall(run, { version = VERSION, lfs = lfs, wd = WD, root = BASE_DIR,
        rootRel = ROOT_REL, oldRoot = OLD_ROOT })
    if not okR then hookLog("DCSCrew loader error: " .. tostring(errR)) end
end
