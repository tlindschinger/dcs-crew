----------------------------------------------------------------
-- Common\Client\Client.lua  v1.00 (DCSCrew v1.23)
-- The crew on a multiplayer CLIENT (someone else's server). Single player and
-- the host are unchanged (the mission scripting environment, as before).
-- On a client (DCS.isMultiplayer() and not DCS.isServer()):
--   * ClientWorld.lua: a sandbox in the Hooks state with stand-ins for the
--     mission API; the core's net.dostring_in("server" / "mission") code (flag
--     polls, the crew-script loader, ATC) runs in it, so the unmodified crew
--     script runs here and talks to the core through the same flags.
--   * stand-down: while the server doesn't allow own-aircraft export
--     (Export.LoIsOwnshipExportAllowed() false) the world is torn down and the
--     crew stands down with a crew-window note; the strip map keeps the mission
--     route. Checked every 3 s and on each slot change; when export is allowed
--     again the crew starts fresh.
--   * slot change (onPlayerChangeSlot with the own id, or another player unit)
--     = a fresh world; mission stop = none.
--   * voices: ClientSound.lua (require('sound').playSound, one clip at a time).
--   * messages: ClientMessages.lua (own on-screen box).
--   * v1.24: other units / missiles / moving ships: ClientObjects.lua (Export.LoGetWorldObjects,
--     only while the server allows object export); the Navigator's bomb panel goes straight
--     to MosquitoAuto (DCSCREW_MOSQUITO_BOMB_PANEL in the hook state).
--   * v1.24: stood down = no greeting, crew commands answer CL.DOWN_REPLY (core).
--   * v1.25: protected (encrypted) single-player mission: the mission Lua state is blocked
--     (net.dostring_in('mission') -> "Invalid state name"), so the core calls CL.force(why)
--     and the crew runs here exactly as on a client, for this mission only (CL.missionLoad /
--     CL.stop clear it). Forced mode never stands down (single player: own-aircraft export
--     is not a server setting); object export is still checked as on a client.
--   * v1.30: sandbox-first profiles (P.sandboxFirst, the SA342 Gazelle; Toni, 15 Dec): the core
--     calls CL.force(why, true) for them in single player and as the host too, even when the
--     mission state answers - the crew runs here as on a client. Unlike the protected-mission
--     mode, texts go to the own message box (no 'server' outText) and nothing is sent to the
--     mission state; CL.unforce(why) ends it when the player changes to an aircraft whose
--     profile isn't sandbox-first. Voices: playPreview as in the other forced mode (the one
--     transport difference to an MP client, which uses require('sound').playSound).
-- Not tested in DCS (offline: test\common\client_sandbox_test.py, test\gazelle\sandbox_first_test.py).
--
-- make(ctx) -> CL
--   ctx: log, now, modelTime, dir (this folder), inMission(), soundLength(path),
--        playMissionSound(file), onStandDown(msg), onResume(why), setStatus(msg)
--   CL.on()                    a multiplayer client, or v1.25 forced client mode
--   CL.force(why) / CL.forced()  v1.25: client mode for this mission (protected SP mission)
--   CL.force(why, true), CL.sandbox(), CL.unforce(why)  v1.30: sandbox-first profile (SP / host)
--   CL.force(why, true, note)  Middle Way r1: Special page "Crew runs in: Sandbox" (note = what SP loses)
--   CL.bridgeOn()              Middle Way r2: the single-player mission bridge is up (MissionBridge.lua)
--                              v1.36: for any sandbox run (Special page Sandbox or sandbox-first, the Gazelle)
--   CL.bridgeWhy()             v1.36: why the bridge is up / not up (the startup log), or nil before the try
--   CL.label()                 v1.25: "multiplayer client" / "protected mission" (v1.30: "sandbox-first";
--                              Middle Way r1: "sandbox")
--   CL.ready()                 the world is up (made here when it can be)
--   CL.blocked()               why the crew stands down, or nil
--   CL.down() -> bool          v1.24: stood down now, or would be (export off, checked live)
--   CL.run(code) -> string|nil  ("server" code)
--   CL.dostringIn(state, code) -> res, success
--   CL.frame()                 every hook frame
--   CL.slotChange(id)          onPlayerChangeSlot
--   CL.missionLoad(), CL.stop(why)
--   CL.play(path), CL.length(path)   voices on a client
--   CL.showText(text, sec, clear)
--   CL.radioMessage()          logs once that onRadioMessage fires on a client
--   CL.world, CL.messages, CL.sound  (tests)
----------------------------------------------------------------
local CHECK_S = 3          -- export-allowed re-check
local START_RETRY_S = 1    -- world start retry (no own-aircraft data yet)
local UNIT_POLL_S = 1      -- player unit change check

return function(ctx)
    local CL = {}
    local function log(m) pcall(ctx.log, m) end

    local function load(name)
        local path = ctx.dir .. name
        local okL, mk = pcall(dofile, path)
        if not okL or type(mk) ~= "function" then error(name .. " didn't load: " .. tostring(mk), 0) end
        return mk
    end

    local state = { forced = nil, down = nil, checkAt = -1e9, startAt = -1e9, unitAt = -1e9, noted = false, radioLogged = false }

    local function myId()
        local ok, id = pcall(function() return net.get_my_player_id() end)
        return ok and id or nil
    end

    CL.messages = load("ClientMessages.lua")({ log = ctx.log, now = ctx.now })
    function CL.showText(text, sec, clear)
        -- v1.25: forced client mode (protected single-player mission): the 'server' state still
        -- answers there, so the text goes on the normal DCS message line; the own box otherwise.
        -- ASSUMED: trigger.action.outText works in the 'server' state of a protected mission
        -- (Toni's log: the 'server' self-test answered; outText itself not seen).
        if state.forced and not state.sandbox and net and net.dostring_in then   -- v1.30: not sandbox-first
            local ok, res, success = pcall(net.dostring_in, "server", string.format("trigger.action.outText(%q, %d, %s) return 'ok'",
                tostring(text), math.floor(tonumber(sec) or 6), clear and "true" or "false"))
            if ok and success ~= false and res == "ok" then return end
            if not state.textFail then
                state.textFail = true
                log("client mode: outText through the 'server' state failed (" .. tostring(res) .. ") - own message box")
            end
        end
        CL.messages.show(text, sec, clear)
    end

    CL.sound = load("ClientSound.lua")({ log = ctx.log, fallbackLength = ctx.soundLength })
    -- v1.24: world objects (optional file: without it the v1.23 behaviour)
    do
        local okO, mkO = pcall(load, "ClientObjects.lua")
        if okO then
            CL.objects = mkO({ log = ctx.log, modelTime = ctx.modelTime,
                               Export = function() return rawget(_G, "Export") end })
        else
            log("client: " .. tostring(mkO) .. " - no other units / moving ships on a client")
        end
    end
    -- Middle Way release 2: the single-player mission bridge (optional file: without it release 1)
    do
        local okB, mkB = pcall(load, "MissionBridge.lua")
        if okB then
            CL.bridge = mkB({ log = ctx.log, agentPath = ctx.dir .. "MissionBridgeAgent.lua",
                dostring = function(st, code) return net.dostring_in(st, code) end,
                -- v1.39/v1.40: read to name what autoexec.cfg lacks
                autoexecPath = function() return require("lfs").writedir() .. [[Config\autoexec.cfg]] end })
        else
            log("client: " .. tostring(mkB) .. " - no mission bridge in Sandbox mode")
        end
    end
    CL.world = load("ClientWorld.lua")({
        objects = CL.objects,
        bridge = function() return CL.bridge end,
        bombPanel = function(what)                             -- v1.24: MosquitoAuto, hook state; v1.45 what "close" = doors
            local f = rawget(_G, "DCSCREW_MOSQUITO_BOMB_PANEL")
            if type(f) ~= "function" then return false, "the bomb panel automation (MosquitoAuto) isn't loaded" end
            return f(what)
        end,
        log = ctx.log, modelTime = ctx.modelTime, myPlayerId = myId,
        Export = function() return rawget(_G, "Export") end,
        showText = function(t, s, c) CL.showText(t, s, c) end,
        playSound = function(f) pcall(ctx.playMissionSound, f) end,
        -- v1.38 d: the F10 route tool's saved route (Common\StripMap\MissionRoute.lua R.presetGroup)
        presetRoute = function(theatre, prefer, typeName)
            local okR, R = pcall(dofile, ctx.dir:gsub([[Client\$]], "") .. [[StripMap\MissionRoute.lua]])
            if not okR or type(R) ~= "table" or not R.presetGroup then return nil, "MissionRoute.lua didn't load" end
            return R.presetGroup({ lfs = lfs }, theatre, prefer, typeName)
        end,
    })
    local W = CL.world

    local function mpClient()
        local okM, mp = pcall(function() return DCS.isMultiplayer() end)
        local okS, srv = pcall(function() return DCS.isServer() end)
        return okM and mp == true and not (okS and srv == true)
    end

    function CL.on() return state.forced ~= nil or mpClient() end

    -- v1.25: client mode for this mission (single player / host whose mission state is blocked)
    -- v1.30: sandbox = true for a sandbox-first profile (SP / host, the mission state is not used)
    -- Middle Way release 1: note = nil or { log =, text =, status = } (the core's RL.sandboxNote:
    -- what single player loses in Sandbox mode), shown once when the world starts (CL.ready)
    function CL.force(why, sandbox, note)
        if mpClient() then return end
        if state.forced then
            if sandbox and not state.sandbox then             -- protected mission, now sandbox-first too
                state.sandbox = true
                state.sbLabel = tostring(why):find("sandbox-first", 1, true) and "sandbox-first" or "sandbox"
                log("client mode: sandbox-first as well (" .. tostring(why) .. ")")
                state.bridgeTried, state.bridgeWhy = nil, nil   -- v1.36: try the bridge again (probe decides)
            end
            if sandbox and note and not state.note then state.note = note end
            return
        end
        state.forced = tostring(why or "mission scripting blocked")
        state.sandbox = sandbox and true or nil
        state.sbLabel = sandbox and (tostring(why):find("sandbox-first", 1, true) and "sandbox-first" or "sandbox") or nil
        state.note = sandbox and note or nil
        state.down, state.checkAt, state.startAt, state.noted, state.unit = nil, -1e9, -1e9, false, nil
        log("client mode forced for this mission (" .. state.forced .. ")")
    end
    function CL.forced() return state.forced end
    -- Middle Way release 2: the mission bridge is up (single player / host, mission state reachable).
    -- v1.36 (Toni's v1.35 log, Gazelle in Auto): for ANY sandbox run - Special page "Crew runs in:
    -- Sandbox" or a sandbox-first profile (the Gazelle). Not on an MP client (no mission state) and
    -- not in a protected mission (MissionBridge probes 'mission'): there F10 marks, flares, DF
    -- beacons and hit / shot events stay "not available". Each try is logged with why / why not.
    function CL.bridgeOn() return CL.bridge ~= nil and CL.bridge.up() end
    function CL.bridgeWhy() return state.bridgeWhy end
    local function bridgeStart()
        if not CL.bridge or state.bridgeTried or CL.bridge.up() then return end
        state.bridgeTried = true
        local why
        if mpClient() then
            why = "not started - multiplayer client (no mission state on a client)"
        elseif not state.sandbox then
            why = "not started - protected mission (client mode, the mission state is blocked)"
        else
            local ok, reason = CL.bridge.start(state.forced)
            if ok then
                state.bridgeWhy = "up (" .. tostring(state.sbLabel or "sandbox") .. ", " .. tostring(state.forced) .. ")"
                return
            end
            state.bridgeWhy = "not started - " .. tostring(reason or "failed") .. " (" .. tostring(state.sbLabel or "sandbox") .. ")"
            -- v1.39 (Toni, 18 Dec): a line missing from autoexec.cfg - one on-screen note per mission
            if reason == "autoexec" and not state.autoexecNoted then
                state.autoexecNoted = true
                local okT, lines = pcall(CL.bridge.linesText, CL.bridge.missing)
                lines = (okT and lines ~= "") and lines or '"server" in net.allow_dostring_in'
                CL.showText("DCSCrew: autoexec.cfg needs " .. lines .. " for map marks, flares, DF beacons and hit calls." ..
                    " Run \"Set up autoexec.cfg for DCSCrew.bat\" (Saved Games\\DCS\\Mods\\Services\\DCSCrew), then restart DCS.", 20)
            end
            return                                -- MissionBridge logged the detail
        end
        state.bridgeWhy = why
        log("mission bridge: " .. why)
    end
    local function bridgeStop(why)
        state.bridgeTried, state.bridgeWhy = nil, nil
        if CL.bridge then CL.bridge.stop(why) end
    end
    function CL.sandbox() return state.sandbox == true end
    -- v1.30: back to the mission state (a slot in an aircraft whose profile isn't sandbox-first);
    -- only a sandbox-first force is undone (a protected mission stays in client mode)
    function CL.unforce(why)
        if not state.sandbox then return false end
        if W.up() then W.stop(why or "sandbox-first off") end
        bridgeStop(why or "sandbox off")
        state.forced, state.sandbox, state.note = nil, nil, nil
        state.down, state.checkAt, state.startAt, state.noted, state.unit = nil, -1e9, -1e9, false, nil
        log("client mode off (" .. tostring(why or "sandbox-first off") .. ") - the crew uses the mission state again")
        return true
    end
    function CL.label()
        if state.sandbox then return state.sbLabel or "sandbox-first" end   -- Middle Way r1: "sandbox" (Special page)
        return state.forced and "protected mission" or "multiplayer client"
    end

    local function exportAllowed()
        local E = rawget(_G, "Export")
        if not (E and E.LoIsOwnshipExportAllowed) then return true end   -- ASSUMED: no such call = no block
        local ok, a = pcall(E.LoIsOwnshipExportAllowed)
        return ok and a ~= false
    end

    local function playerUnit()
        local ok, u = pcall(function() return DCS.getPlayerUnit() end)
        return ok and u ~= nil and tostring(u) or nil
    end

    local STAND_DOWN = "stood down - this server doesn't allow own-aircraft export (strip map: mission route only)"
    CL.DOWN_REPLY = "Crew stood down on this server"     -- v1.24: what crew commands answer while down

    local function standDown()
        if state.down then return end
        state.down = STAND_DOWN
        W.stop("own-aircraft export off")
        log("client: crew " .. STAND_DOWN)
        pcall(ctx.onStandDown, STAND_DOWN)
        CL.showText("DCSCrew: crew " .. STAND_DOWN, 15)
    end

    local function resume(why)
        state.down = nil
        state.startAt = -1e9
        log("client: crew starts again (" .. tostring(why) .. ")")
        pcall(ctx.onResume, why)
    end

    function CL.blocked() return state.down end

    -- v1.24: stood down, or about to be (the 3-s check hasn't run yet): no greeting, no commands
    function CL.down()
        if not CL.on() or state.forced then return false end   -- v1.25: never in forced (SP) mode
        if state.down then return true end
        return not exportAllowed()
    end

    function CL.ready()
        if not CL.on() then return false end
        bridgeStart()                      -- Middle Way r2: before the crew script's loader is built
        if W.up() then return true end
        if state.down or not ctx.inMission() then return false end
        local t = ctx.now()
        if t - state.startAt < START_RETRY_S then return false end
        state.startAt = t
        if not state.forced and not exportAllowed() then standDown(); return false end
        local ok, why = W.start()
        if not ok then
            -- Middle Way r1 (Toni, 15 Dec): Sandbox with aircraft export off - the world can't start
            -- (no LoGetSelfData); the note says so once (the full note follows if export comes on)
            local note = state.note
            if state.sandbox and note and type(note.build) == "function" and not note.ownOffShown and not exportAllowed() then
                note.ownOffShown = true
                local okO, obj, objWhy = pcall(W.objectsOn)
                local okB, b = pcall(note.build, { own = false, obj = okO and obj == true, objWhy = okO and objWhy or nil,
                                                   bridge = CL.bridgeOn() })
                if okB and type(b) == "table" then
                    log(tostring(b.log))
                    CL.showText(tostring(b.text), 25)
                    pcall(ctx.setStatus, tostring(b.status))
                end
            end
            return false
        end
        state.unit = playerUnit()
        if not state.noted then
            state.noted = true
            local n = W.notes()
            if state.sandbox and state.note then   -- Middle Way r1: Sandbox (Special page): what SP loses, once
                log("sandbox: not in the crew's world here: " .. table.concat(n, "; "))
                -- Toni, 15 Dec: built from what this mission allows (aircraft / object export)
                local note = state.note
                if type(note.build) == "function" then
                    local okO, obj, objWhy = pcall(W.objectsOn)
                    local okB, b = pcall(note.build, { own = exportAllowed(), obj = okO and obj == true, objWhy = okO and objWhy or nil,
                                                       bridge = CL.bridgeOn() })   -- Middle Way r2
                    if okB and type(b) == "table" then note = b end
                end
                log(tostring(note.log))
                CL.showText(tostring(note.text), 25)
                pcall(ctx.setStatus, tostring(note.status))
            elseif state.sandbox then     -- v1.30: sandbox-first (SP / host): a log line, no on-screen note
                log("sandbox-first: mission bridge " .. tostring(state.bridgeWhy or (CL.bridgeOn() and "up" or "not started")) ..
                    "; not in the crew's world here: " .. (#n > 0 and table.concat(n, "; ") or "nothing"))   -- v1.36
                pcall(ctx.setStatus, "Sandbox-first: crew in client mode (see DCSCrew.log)")
            elseif state.forced then      -- v1.25
                CL.showText("DCSCrew: protected mission - crew running in client mode. Not here: " .. table.concat(n, "; ") .. ".", 20)
                pcall(ctx.setStatus, "Protected mission: client mode - some services are off (see the message)")
            else
                CL.showText("DCSCrew: crew running on this PC (multiplayer client). Not here: " .. table.concat(n, "; ") .. ".", 20)
                pcall(ctx.setStatus, "Client mode - some services are off (see the message)")
            end
        end
        return true
    end

    function CL.run(code)
        if not CL.ready() then return nil end
        return W.run(code)
    end

    function CL.dostringIn(stateName, code)
        if not CL.ready() then return "no client world", false end
        return W.dostringIn(stateName, code)
    end

    local function restart(why)
        if W.up() then W.stop(why) end
        if state.down then return end
        resume(why)
    end
    -- (forced mode: restart() resumes too - state.down is never set there)

    function CL.frame()
        if not CL.on() then return end
        CL.messages.frame()
        if not ctx.inMission() then return end
        local t = ctx.now()
        if not state.forced and t - state.checkAt >= CHECK_S then   -- v1.25: no stand-down in forced mode
            state.checkAt = t
            local allowed = exportAllowed()
            if not allowed and not state.down then standDown()
            elseif allowed and state.down then resume("own-aircraft export allowed again") end
        end
        if W.up() and t - state.unitAt >= UNIT_POLL_S then
            state.unitAt = t
            local u = playerUnit()
            if u ~= state.unit then
                log("client: player unit " .. tostring(state.unit) .. " -> " .. tostring(u))
                restart("player unit changed")
            end
        end
        if W.up() then W.frame() end
        if W.up() and CL.bridgeOn() then                -- Middle Way r2: mission events (F10 marks)
            local list = CL.bridge.poll(t)
            if #list > 0 then W.deliver(list) end
        end
    end

    function CL.slotChange(id)
        if not CL.on() then return end
        local me = myId()
        if me ~= nil and id ~= nil and tostring(id) ~= tostring(me) then return end
        log("client: slot change (player " .. tostring(id) .. ")")
        state.checkAt = -1e9
        if not state.forced and not exportAllowed() then
            if W.up() then W.stop("slot change") end
            standDown()
            return
        end
        if state.down then resume("slot change, export allowed") return end
        restart("slot change")
    end

    function CL.missionLoad()
        W.stop("mission load")
        bridgeStop("mission load")
        state.autoexecNoted = nil                 -- v1.39: the autoexec.cfg note, once per mission
        state.forced, state.sandbox, state.note = nil, nil, nil   -- v1.25: the next mission decides again
        state.down, state.checkAt, state.startAt, state.noted, state.unit = nil, -1e9, -1e9, false, nil
    end

    function CL.stop(why)
        W.stop(why or "mission stop")
        bridgeStop(why or "mission stop")
        state.forced, state.sandbox, state.note = nil, nil, nil   -- v1.25
        state.down, state.noted, state.unit = nil, false, nil
        CL.messages.clear()
    end

    function CL.play(path) return CL.sound.play(path) end
    function CL.length(path) return CL.sound.length(path) end

    -- ASSUMED: onRadioMessage fires on a client too (probed only in single player); logged once
    function CL.radioMessage()
        if CL.on() and not state.radioLogged then
            state.radioLogged = true
            log("client: onRadioMessage fires on this client (the ATC contact can follow it)")
        end
    end

    return CL
end
