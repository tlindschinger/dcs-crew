-- Mosquito_NavigatorAI.lua v2.4
-- Bearing (magnetic or true) & distance from CURRENTLY CONTROLLED aircraft to selected F10 marker, mission waypoint, or divert airfield.
-- Shows ground track, groundspeed, ETE, weapons, damage, and fuel planning info.
-- Auto-detects player unit. Markers: IP / TGT / LZ / PZ / HOME / NEAREST.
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

----------------------------------------------------------------
-- Duplicate-load guard (v1.7)
----------------------------------------------------------------
local NAV_VERSION = "2.4"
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
local BOMB_CORRECTION_INTERVAL = 10
local UPDATE_PAUSE_NAV = 2
local UPDATE_PAUSE_BOMB = 0.5

local BOMB_GRAVITY = 9.81
local BombCalcState = {
    active = false,
    fallTime = nil,
    initAltitude_ft = nil,
    initGS_kts = nil,
    bombsAwayCalled = false,
    soundFlip = false
    }

local M_TO_FT           = 3.28084
local FT_TO_M           = 0.3048
local MPS_TO_KTS        = 1.94384
local M_PER_NM          = 1852

local DIVERT_MIN_RWY_OPTIONS_FT = { 0, 2000, 4000, 6000 }

local USE_NAUTICAL_MILES = true

local markers           = {}
local activeMarker      = nil
local NAV_ACTIVE        = false
local FUEL_ACTIVE       = false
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
local SIDESLIP_ACTIVE = true   -- Settings > Toggle Sideslip Monitor
local HEADING_MAGNETIC = true  -- Settings > Toggle True / Magnetic (v2.3)

local lastSteerCueTime = -1e9  -- ensures first steering cue can play immediately

local AGL_FT_PER_M = 3.28084
local aglWasInAir = false
local aglArmed10 = false
local aglArmed5  = false
local lastAgl_ft = nil

local LANDING_LOOP_INTERVAL = 0.25 -- seconds (adjust as desired)

local FUEL_DISPLAY_INTERVAL = 30   -- seconds between periodic fuel readouts
local lastFuelDisplayTime   = -1e9
local KG_TO_LB              = 2.20462
local MENU_GROUP_ID         = nil  -- group the current Navigator menu belongs to

local updateFuelDisplay            -- forward declaration (defined after fuel helpers)
markerMenuItems = {}
waypointMenuItems = {}
divertLenItems = {}
divertAirfieldItems = {}

local function normalizeTag(text)
    if not text or type(text) ~= "string" then return nil end
    local up = text:upper()
    for _, tag in ipairs(MARKER_TAGS) do
        if up == tag then
            return tag
        end
    end
    return nil
end

local rebuildWaypointMenu
local rebuildMarkerMenu
local stopBombRunSilent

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

local function outTextLocal(msg, time)
    local uid = getPlayerUnitId()
    if not uid then return end
    trigger.action.outTextForUnit(uid, msg, time or 5, false)
end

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
local function initPlayerFromUnit(unit)
    if not unit or not unit:isExist() then return end

    PLAYER_UNIT_NAME = unit:getName()
    local g = unit:getGroup()
    PLAYER_GROUP_NAME = g and g:getName() or nil
    PLAYER_GROUP_ID   = g and g:getID() or nil

    outTextLocal("Navigator: Player unit = " .. PLAYER_UNIT_NAME, 3)

    -- Remove the previous Navigator menu (respawn / slot change) so we
    -- don't end up with two "Navigator" entries in F10.
    if menuRoot and MENU_GROUP_ID then
        pcall(missionCommands.removeItemForGroup, MENU_GROUP_ID, menuRoot)
    end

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
    menuBuilt = false
    MENU_GROUP_ID = nil
    activeMarker = nil
    -- markers{} is kept: F10 map marks survive a respawn.

    buildNavigatorMenu()

    if menuSelectRoot and rebuildMarkerMenu then
        rebuildMarkerMenu()
    end
    if menuSelectWpRoot and rebuildWaypointMenu then
        rebuildWaypointMenu()
    end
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
        FUEL_ACTIVE       = false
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
local function findExistingPlayerUnit()
    if not mist or not mist.DBs or not mist.DBs.humansByName then
        return nil
    end

    for unitName, _ in pairs(mist.DBs.humansByName) do
        local u = Unit.getByName(unitName)
        if u and u:isExist() and u:getPlayerName() then
            return u
        end
    end

    return nil
end

local function scanForExistingPlayer()
    -- Don't clobber a player who already entered via the event handler
    -- (e.g. if S_EVENT_PLAYER_ENTER_UNIT happened to fire between load
    -- and this scan running).
    if PLAYER_UNIT_NAME then return end

    local u = findExistingPlayerUnit()
    if u then
        initPlayerFromUnit(u)
    end
end

-- MIST's humansByName table is populated by MIST's own scheduler shortly
-- after MIST itself loads, so we give it a brief delay before scanning
-- rather than checking on the very same frame this script executes.
timer.scheduleFunction(function(_, time)
    scanForExistingPlayer()
    return nil -- run once, do not reschedule
end, nil, timer.getTime() + 2)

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
        "Navigator WX\nTrue Alt: %d ft\nWind: %s / %.0f kt\nOAT: %.1f °C\nQNH: %.1f hPa / %.2f inHg\nVar: %s (%s)",
        alt_ft,
        fmtBearing(windDirFrom, p),
        windSpeed_kts,
        tempC,
        qnh_hPa,
        qnh_inHg,
        formatVar(magDecl),
        magSrc
    )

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
-- Damage helper
----------------------------------------------------------------
local function showPlayerDamage()
    local u = getPlayerUnit()
    if not u then
        outTextLocal("Navigator Damage: No player aircraft detected", 5)
        return
    end

    local life0 = u:getLife0()
    local life  = u:getLife()
    if not life0 or life0 <= 0 then
        outTextLocal("Navigator Damage: Life data unavailable", 5)
        return
    end

    local pct = (life / life0) * 100
    local dmg = 100 - pct

    local msg = string.format(
        "Navigator Damage\nHealth: %.1f%%\nDamage: %.1f%%",
        pct,
        dmg
    )
    outTextLocal(msg, 5)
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
            missionCommands.removeItemForGroup(PLAYER_GROUP_ID, path)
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

    activeMarker = {
        id  = markId,
        pos = pos,
        txt = "Nearest",
        tag = "NEAREST"
    }

    NAV_ACTIVE = true

    outTextLocal(
        string.format("Navigator: Divert mark set on %s (Nearest) – BRG/RNG ACTIVE", airbase:getName()),
        7
    )
end

local function buildDivertAirfieldMenu()
    if not divertChoiceMenu then return end

    clearDivertAirfieldEntries()

    local list = findNearestFriendlyAirfields(divertMinRwyFt, 5)
    if #list == 0 then
        local path = missionCommands.addCommandForGroup(
            PLAYER_GROUP_ID,
            "No suitable airfields found",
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
        local path = missionCommands.addCommandForGroup(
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

    divertMenuRoot = missionCommands.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Nearest",
        menuRoot
    )
    divertLenMenu = missionCommands.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Planning: set runway length and refresh",
        divertMenuRoot
    )

    for _, ft in ipairs(DIVERT_MIN_RWY_OPTIONS_FT) do
        local label = string.format("%d ft", ft)
        local path = missionCommands.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            divertLenMenu,
            function() setDivertMinRunway(ft) end
        )
        divertLenItems[ft] = path
    end

    divertChoiceMenu = missionCommands.addSubMenuForGroup(
        PLAYER_GROUP_ID,
        "Select Airfield",
        divertMenuRoot
    )

    buildDivertAirfieldMenu()

    missionCommands.addCommandForGroup(
        PLAYER_GROUP_ID,
        "Refresh divert list",
        divertChoiceMenu,
        function()
            buildDivertAirfieldMenu()
            outTextLocal("Navigator: Divert list refreshed", 3)
        end
    )

    missionCommands.addCommandForGroup(
        PLAYER_GROUP_ID,
        "Request Signal Flare at Divert Airfield",
        divertMenuRoot,
        function()
            if not activeMarker or activeMarker.tag ~= "NEAREST" then
                outTextLocal("Navigator: No divert airfield selected. Use 'Select Airfield' first.", 5)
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

-- Fuel readout. Periodic calls (main loop) only show when FUEL_ACTIVE and
-- at most every FUEL_DISPLAY_INTERVAL seconds; force = true (one-time menu
-- item) always shows.
updateFuelDisplay = function(force)
    if not force then
        if not FUEL_ACTIVE then return end
        local now = timer.getTime()
        if (now - lastFuelDisplayTime) < FUEL_DISPLAY_INTERVAL then return end
        lastFuelDisplayTime = now
    end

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
        lines[#lines+1] = string.format("Fuel: %.0f%% (~%.0f lb)", f * 100, f * maxKg * KG_TO_LB)
    else
        lines[#lines+1] = string.format("Fuel: %.0f%%", f * 100)
    end

    if fuelBurnFracPerHour and fuelBurnFracPerHour > 0 then
        if maxKg and maxKg > 0 then
            lines[#lines+1] = string.format("Burn: %.0f%%/hr (%.0f lb/hr)",
                fuelBurnFracPerHour * 100, fuelBurnFracPerHour * maxKg * KG_TO_LB)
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

    outTextLocal(table.concat(lines, "\n"), 10)
end

----------------------------------------------------------------
-- Mission waypoint helpers (MIST)
----------------------------------------------------------------
local function getPlayerRoutePoints()
    if not PLAYER_GROUP_NAME then return {} end
    if not mist or not mist.getGroupRoute then
        outTextLocal("Navigator: MIST not available for waypoint route", 5)
        return {}
    end

    local route = mist.getGroupRoute(PLAYER_GROUP_NAME, false)
    if not route or type(route) ~= "table" then
        return {}
    end
    return route
end

local function clearWaypointMenu()
    if not menuSelectWpRoot then return end
    for _, path in pairs(waypointMenuItems) do
        missionCommands.removeItemForGroup(PLAYER_GROUP_ID, path)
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
    end
end

rebuildWaypointMenu = function()
    if not menuSelectWpRoot or not PLAYER_GROUP_ID then return end

    clearWaypointMenu()
    local pts = getPlayerRoutePoints()
    if not pts or #pts == 0 then
        local path = missionCommands.addCommandForGroup(
            PLAYER_GROUP_ID,
            "No mission waypoints available",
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
        local path = missionCommands.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            menuSelectWpRoot,
            selectWaypointFunc(i, pos, wpName)
        )
        waypointMenuItems[i] = path
    end
end

-- ================================================================
-- BOMBARDIER / BOMB CALCULATOR FUNCTIONS
-- ================================================================

local function getTGTMarker()
    for id, m in pairs(markers) do
        if m.tag == "TGT" then
            return m
        end
    end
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

local function runMosquitoBombPanelSetup()
    trigger.action.setUserFlag(BOMB_PANEL_FLAG, 1)
    outTextLocal("Bombardier: Setting up bomb panel...", 3)
end

local function resetMosquitoBombPanelFlag()
    trigger.action.setUserFlag(BOMB_PANEL_FLAG, 0)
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
        trigger.action.outSound("Sounds/Navigator/Right Pedal Boss.ogg")
    elseif beta_deg < -SIDESLIP_THRESH_DEG then
        outTextLocal("Left pedal please, Boss", 5)
        trigger.action.outSound("Sounds/Navigator/Left Pedal Boss.ogg")
    end
end
----------------------------------------------------------------
-- BOMB RUN
----------------------------------------------------------------
local function getTargetWaypoint()
    local pts = getPlayerRoutePoints()
    if not pts or #pts == 0 then return nil end

    for i, pt in ipairs(pts) do
        if pt.name and type(pt.name) == "string" then
            local name = pt.name:lower()
            if name == "target" then
                local groundY = land.getHeight({ x = pt.x, y = pt.y })

                return {
                    pos = { x = pt.x, y = groundY, z = pt.y },
                    txt = pt.name,
                    tag = "TGT_WP"
                }
            end
        end
    end

    return nil
end

local function startBombRun()
    if BombCalcState.active then
        outTextLocal("Bombardier: Bomb run already ACTIVE", 3)
        return
    end

    local tgtMarker = getTGTMarker()

    if not tgtMarker then
        local wpTarget = getTargetWaypoint()
        if wpTarget then
            tgtMarker = wpTarget

            local autoTargetMarkId = 900500 + math.random(1, 500)
            trigger.action.markToAll(
                autoTargetMarkId,
                "AUTO TARGET",
                wpTarget.pos,
                true,
                ""
            )

            outTextLocal("Bombardier: Using mission waypoint 'Target' as bombing target", 5)
        end
    end

    if not tgtMarker then
        outTextLocal("Bombardier: No TGT marker or 'Target' waypoint found.", 5)
        return
    end

    activeMarker = tgtMarker
    BombCalcState.bombsAwayCalled = false
    BombCalcState.bombsAwayTimer = nil
    BombCalcState.bombCount = 0

    local playerUnit = getPlayerUnit()
    if not playerUnit then
        outTextLocal("Bombardier: No player unit detected", 3)
        return
    end

    local aircraftPos = playerUnit:getPoint()
    local altitude_m = aircraftPos.y

    local releaseRange, fallTime, sol = calculateBombReleasePoint(playerUnit, tgtMarker.pos)
    if not releaseRange or not fallTime then
        outTextLocal("Bombardier: Could not compute release point (target above aircraft or no groundspeed)", 5)
        return
    end

    BombCalcState.active   = true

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
        string.format("Bombardier: %s - fall %.1f s, throw %.0f m", sol.bomb.label, sol.fallTime, sol.forward),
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
        outTextLocal("Bombardier: Bomb panel setup FAILED - set panel manually", 8)
    end
end

local function stopBombRun()
    if not BombCalcState.active then
        outTextLocal("Bombardier: Bomb run not active", 3)
        return
    end

    BombCalcState.active = false
    BombCalcState.bombsAwayCalled = false
    resetMosquitoBombPanelFlag()   -- cancel any pending panel request

    UPDATE_INTERVAL = UPDATE_INTERVAL_NAV

    outTextLocal("Bombardier: BOMB RUN STOPPED", 3)
end

-- Used when the player leaves the aircraft: cancel without messages.
stopBombRunSilent = function()
    if not BombCalcState.active then return end
    BombCalcState.active = false
    BombCalcState.bombsAwayCalled = false
    resetMosquitoBombPanelFlag()
    UPDATE_INTERVAL = UPDATE_INTERVAL_NAV
end
----------------------------------------------------------------
-- F10 menu construction and maintenance (per-group)
----------------------------------------------------------------
local function clearMarkerMenu()
    if not menuSelectRoot or not PLAYER_GROUP_ID then return end
    for markerId, path in pairs(markerMenuItems) do
        missionCommands.removeItemForGroup(PLAYER_GROUP_ID, path)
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
        local path = missionCommands.addCommandForGroup(
            PLAYER_GROUP_ID,
            label,
            menuSelectRoot,
            selectMarkerFunc(id)
        )
        markerMenuItems[id] = path
    end

    if not next(markers) then
        activeMarker = nil
    end
end

-- F10 layout (v2.2) - 7 top-level items, every submenu well under 10:
--   Navigator
--     Toggle Nav Updates
--     Select Marker   >
--     Select Waypoint >
--     Toggle Bomb Run    (flag 7701 = 1 on / 0 off)
--     Divert          >  Runway length / Select Airfield / Flares
--     Status          >  Weapons / Damage / Wind, Temp, QNH /
--                        Start Fuel Display / Stop Fuel Display / Fuel Status
--     Settings        >  Distance units / True-Magnetic / Sideslip Monitor
function buildNavigatorMenu()
    if menuBuilt or not PLAYER_GROUP_ID then return end
    local gid = PLAYER_GROUP_ID

    menuRoot = missionCommands.addSubMenuForGroup(gid, "Navigator", nil)
    MENU_GROUP_ID = gid

    -- 1. Nav updates
    missionCommands.addCommandForGroup(gid, "Toggle Nav Updates", menuRoot,
        function()
            NAV_ACTIVE = not NAV_ACTIVE
            local status = NAV_ACTIVE and "STARTED" or "STOPPED"
            outTextLocal("Navigator: BRG/RNG " .. status, 5)
        end
    )

    -- 2. Markers
    menuSelectRoot = missionCommands.addSubMenuForGroup(gid, "Select Marker", menuRoot)

    -- 3. Waypoints
    menuSelectWpRoot = missionCommands.addSubMenuForGroup(gid, "Select Waypoint", menuRoot)
    missionCommands.addCommandForGroup(gid, "Refresh waypoints from mission", menuSelectWpRoot,
        function() rebuildWaypointMenu() end
    )

    -- 4. Bomb run toggle: start sets flag 7701 = 1 (MosquitoAuto arms the
    --    panel), stop sets it back to 0. If the start can't compute a
    --    release point it stays OFF and says why.
    missionCommands.addCommandForGroup(gid, "Toggle Bomb Run", menuRoot,
        function()
            if BombCalcState.active then stopBombRun() else startBombRun() end
        end
    )

    -- 5. Divert
    buildDivertMenu()

    -- 6. Status (fuel commands live here since v2.2)
    local menuStatus = missionCommands.addSubMenuForGroup(gid, "Status", menuRoot)
    missionCommands.addCommandForGroup(gid, "Weapons: Current ammo",  menuStatus, showPlayerAmmo)
    missionCommands.addCommandForGroup(gid, "Damage: Airframe status", menuStatus, showPlayerDamage)
    missionCommands.addCommandForGroup(gid, "Wind, Temp, QNH",        menuStatus, getWindAndOATAtPlayer)
    missionCommands.addCommandForGroup(gid, "Start Fuel Display", menuStatus,
        function()
            FUEL_ACTIVE = true
            lastFuelDisplayTime = -1e9   -- show on the next loop tick
            outTextLocal("Navigator Fuel: Display STARTED (every " .. FUEL_DISPLAY_INTERVAL .. " s)", 5)
        end
    )
    missionCommands.addCommandForGroup(gid, "Stop Fuel Display", menuStatus,
        function()
            FUEL_ACTIVE = false
            outTextLocal("Navigator Fuel: Display STOPPED", 5)
        end
    )
    missionCommands.addCommandForGroup(gid, "Fuel Status (one-time)", menuStatus,
        function() updateFuelDisplay(true) end
    )

    -- 7. Settings
    local menuSettings = missionCommands.addSubMenuForGroup(gid, "Settings", menuRoot)
    missionCommands.addCommandForGroup(gid, "Toggle distance units (km / NM)", menuSettings,
        function()
            USE_NAUTICAL_MILES = not USE_NAUTICAL_MILES
            local mode = USE_NAUTICAL_MILES and "NM" or "km"
            outTextLocal("Navigator: Distance units set to " .. mode, 5)
        end
    )
    missionCommands.addCommandForGroup(gid, "Toggle True / Magnetic", menuSettings,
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
    missionCommands.addCommandForGroup(gid, "Toggle Sideslip Monitor", menuSettings,
        function()
            SIDESLIP_ACTIVE = not SIDESLIP_ACTIVE
            outTextLocal("Navigator: Sideslip monitor " .. (SIDESLIP_ACTIVE and "ON" or "OFF"), 5)
        end
    )

    menuBuilt = true
    outTextLocal("Navigator: F10 menu ready (Navigator)", 5)
end

-----------Sound for Bombing Corrections------------------
local function playAltSound(altRounded)
    if math.abs(altRounded) < 50 then
        trigger.action.outSound("Sounds/Navigator/alt_on.ogg")

    elseif altRounded >= 50 and altRounded <= 200 then
        if altRounded < 100 then
        trigger.action.outSound("Sounds/Navigator/alt_50_high.ogg")
        elseif altRounded < 200 then
        trigger.action.outSound("Sounds/Navigator/alt_100_high.ogg")
        else
        trigger.action.outSound("Sounds/Navigator/alt_200_high.ogg")
        end
    elseif altRounded >= 250 then
        trigger.action.outSound("Sounds/Navigator/alt_over200_high_1.ogg")

    elseif altRounded <= -50 and altRounded >= -200 then
        if altRounded > -100 then
        trigger.action.outSound("Sounds/Navigator/alt_50_low.ogg")
        elseif altRounded > -200 then
        trigger.action.outSound("Sounds/Navigator/alt_100_low.ogg")
        else
        trigger.action.outSound("Sounds/Navigator/alt_200_low.ogg")
        end

    elseif altRounded <= -250 then
        trigger.action.outSound("Sounds/Navigator/alt_over200_low_1.ogg")
    end
end

local function playSpeedSound(gsRounded)
    if math.abs(gsRounded) < 10 then
        trigger.action.outSound("Sounds/Navigator/spd_on.ogg") -- plays to all (fine for SP) [web:10]

    elseif gsRounded >= 10 and gsRounded <= 20 then
        if gsRounded == 10 then
        trigger.action.outSound("Sounds/Navigator/spd_10_fast.ogg") -- [web:10]
        else -- 20
        trigger.action.outSound("Sounds/Navigator/spd_20_fast.ogg") -- [web:10]
        end

    elseif gsRounded >= 30 then
        trigger.action.outSound("Sounds/Navigator/spd_over20_fast_1.ogg") -- [web:10]

    elseif gsRounded <= -10 and gsRounded >= -20 then
        if gsRounded == -10 then
        trigger.action.outSound("Sounds/Navigator/spd_10_slow.ogg") -- [web:10]
        else -- -20
        trigger.action.outSound("Sounds/Navigator/spd_20_slow.ogg") -- [web:10]
        end

    elseif gsRounded <= -30 then
        trigger.action.outSound("Sounds/Navigator/spd_over20_slow_1.ogg") -- [web:10]
    end

end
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

    BombCalcState.soundFlip = not BombCalcState.soundFlip

    if BombCalcState.soundFlip then
    playAltSound(altRounded)
    else
    playSpeedSound(gsRounded)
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
    outTextLocal(msg, 5)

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

local function fireBombsAway()
    if BombCalcState.bombsAwayCalled or not BombCalcState.active then return end
    BombCalcState.bombsAwayCalled = true
    trigger.action.outSound("Sounds/Navigator/bombs_away.ogg")
    outTextLocal("Bombardier: Bombs away!", 5)
end

-- Arms a one-shot timer for the release moment; on expiry it re-solves
-- and either fires or re-arms (handles speed/height changes on the run).
local function scheduleBombsAway(t)
    if BombCalcState.bombsAwayCalled or BombCalcState.bombsAwayTimer then return end
    local function check(_, now)
        BombCalcState.bombsAwayTimer = nil
        if BombCalcState.bombsAwayCalled or not BombCalcState.active then return nil end
        local ttd = computeTimeToDrop()
        if not ttd or ttd <= 0.1 then
            fireBombsAway()
            return nil
        end
        if ttd > UPDATE_INTERVAL + 1 then return nil end   -- run changed; main loop will re-arm
        BombCalcState.bombsAwayTimer = true
        return now + math.min(ttd, 0.5)
    end
    BombCalcState.bombsAwayTimer = true
    timer.scheduleFunction(check, nil, timer.getTime() + math.max(0.05, math.min(t, 0.5)))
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

    -- Steering cue (track vs bearing) -----------------------------------------
    -- Steering cue (rate-limited to every 10 seconds) -------------------------
    do
        if track_deg and brgTrue then
            local now = timer.getTime()  -- seconds since mission start [web:76]
            if (now - lastSteerCueTime) >= 10 then
            -- signed smallest diff: + means bearing is to the right of current track
                local diff = (brgTrue - track_deg + 540) % 360 - 180

                if diff > 10 and gs_kts > 60 and dist_m > 1000 then
                    trigger.action.outSound("Sounds/Navigator/Turn Right for Track.ogg")
                    lastSteerCueTime = now
                elseif diff < -10 and gs_kts > 60 and dist_m > 1000 then
                    trigger.action.outSound("Sounds/Navigator/Turn Left for Track.ogg")
                    lastSteerCueTime = now
                end
            end
        end
    end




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
        outTextLocal(msg, UPDATE_INTERVAL - UPDATE_PAUSE_NAV)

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
        -- the computed release moment (v2.0).
        if timeToDrop and timeToDrop <= UPDATE_INTERVAL + 1 then
            scheduleBombsAway(timeToDrop)
        end

        outTextLocal(msg, UPDATE_INTERVAL - UPDATE_PAUSE_BOMB)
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
      trigger.action.outSound("Sounds/Navigator/10_height above.ogg")
      aglArmed10 = false
    end
    if aglArmed5 and lastAgl_ft > 10 and agl_ft <= 10 then
      outTextLocal("Five feet above", 2)
      trigger.action.outSound("Sounds/Navigator/5_height above.ogg")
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
  aglWasInAir = inAir

  return time + LANDING_LOOP_INTERVAL
end

----------------------------------------------------------------
-- Marker handler (global marks, but menu/use is per-player)
----------------------------------------------------------------
local MarkerHandler = {}

function MarkerHandler:onEvent(event)
    if event.id == world.event.S_EVENT_MARK_CHANGE
       or event.id == world.event.S_EVENT_MARK_ADDED then
        local tag = normalizeTag(event.text)
        if tag then
            markers[event.idx] = {
                id  = event.idx,
                pos = event.pos,
                txt = event.text,
                tag = tag
            }

            buildNavigatorMenu()
            rebuildMarkerMenu()

            if not activeMarker then
                activeMarker = markers[event.idx]
            end

            outTextLocal(
                string.format("Navigator: %s marker set", tag),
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

    outTextLocal(string.format("Bombardier: Bomb %d (%s) impact %s from %s%s",
        rec.n, rec.label, distStr, rec.targetName, detail), IMPACT_MSG_TIME)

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
        if now - rec.t0 > IMPACT_MAX_TRACK_S then return nil end

        -- next poll: about half the estimated time to ground
        local descent = -(v.y or 0)
        local ttg = (descent > 1) and (agl / descent) or 1
        local dt = ttg * 0.5
        if dt > 0.5 then dt = 0.5 elseif dt < 0.01 then dt = 0.01 end
        return now + dt
    end

    -- Weapon gone before we saw it at ground level.
    local last = rec.last
    if not last then return nil end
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
        outTextLocal("Bombardier: Bomb released - no target selected, impact not scored", 5)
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
    timer.scheduleFunction(function(_, t) return trackBomb(rec, t) end, nil, now + 0.1)
end

world.addEventHandler(ImpactHandler)

----------------------------------------------------------------
-- Main update
----------------------------------------------------------------
local function updateNavigator()
    sampleFuelBurn()
    updateNavDisplay()
    updateFuelDisplay()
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

timer.scheduleFunction(landingCalloutLoop, nil, timer.getTime() + 1.0)


outTextLocal(
    "Navigator LOADED – Enter aircraft, place IP/TGT/LZ/PZ/HOME markers or use mission waypoints",
    7
)
