----------------------------------------------------------------
-- DCSCrew_SoundProbe.lua  v0.01  (diagnostic only, not part of DCSCrew)
-- Tests whether the Hooks (GUI) side of DCS can play our .ogg/.wav
-- voice clips by itself, without the mission environment
-- (trigger.action.outSound). That is what a multiplayer-client crew
-- would need. Method: DCS's own GUI sound module, require('sound')
-- .playSound(full path) - the call the opsdcs-crew mod uses.
--
-- Writes lines tagged "DCSCrewSoundProbe" to Saved Games\DCS\Logs\dcs.log.
-- Changes nothing in the game. Delete this file and the
-- Scripts\DCSCrewSoundProbe folder to remove it.
--
-- Sequence, counted in mission time from mission start and again from
-- every slot you take in multiplayer:
--   8 s  log: single player / host / client, player export, the module's functions
--  10 s  test A : voice clip (.ogg), Windows path      "Welcome aboard..."
--  16 s  test A2: the same clip, forward-slash path
--  22 s  test B : 880 Hz beep (.wav, 0.6 s)
--  28 s  test C : two clips 0.3 s apart ("sink rate" then "500")
--  36 s  test D : test A again (repeatable?)
----------------------------------------------------------------
local TAG = "DCSCrewSoundProbe"
local VERSION = "0.01"

local function out(msg)
    pcall(function() log.write(TAG, log.INFO, msg) end)
end

local okLfs, lfsMod = pcall(require, "lfs")
local WD = (okLfs and lfsMod and lfsMod.writedir and lfsMod.writedir()) or ""
local DIR = WD .. "Scripts\\DCSCrewSoundProbe\\"

local function fileExists(p)
    local f = io.open(p, "rb")
    if f then f:close(); return true end
    return false
end

local okSnd, sound = pcall(require, "sound")

local function describeModule()
    if not okSnd then return "require('sound') failed: " .. tostring(sound) end
    if type(sound) ~= "table" then return "require('sound') returned a " .. type(sound) end
    local names = {}
    for k, v in pairs(sound) do names[#names + 1] = tostring(k) .. ":" .. type(v) end
    table.sort(names)
    local mt = getmetatable(sound)
    return "sound module keys (" .. #names .. "): " .. table.concat(names, ", ")
        .. (mt and "  [has metatable]" or "")
end

local function play(label, path)
    local exists = fileExists(path)
    if not okSnd or type(sound) ~= "table" or type(sound.playSound) ~= "function" then
        out(label .. ": NO sound.playSound function - cannot test (file exists=" .. tostring(exists) .. ")")
        return
    end
    local ok, r1, r2 = pcall(sound.playSound, path)
    out(string.format("%s: playSound(%q) file exists=%s -> pcall ok=%s, returned %s, %s",
        label, path, tostring(exists), tostring(ok), tostring(r1), tostring(r2)))
end

local function envLine()
    local function g(f) local ok, v = pcall(f); if ok then return tostring(v) end return "err" end
    local mp = g(function() return DCS.isMultiplayer() end)
    local srv = g(function() return DCS.isServer() end)
    local exp = g(function() return Export.LoIsOwnshipExportAllowed() end)
    local me = g(function() return net.get_my_player_id() end)
    local self = g(function() local s = Export.LoGetSelfData(); return s and s.Name end)
    out(string.format("v%s env: multiplayer=%s server=%s (client = multiplayer and not server) " ..
        "ownship export=%s my player id=%s aircraft=%s writedir=%q",
        VERSION, mp, srv, exp, me, self, WD))
    out(describeModule())
end

local steps = {
    { t = 8,  f = envLine },
    { t = 10, f = function() play("test A (ogg, backslash path)", DIR .. "probe_voice.ogg") end },
    { t = 16, f = function() play("test A2 (ogg, forward slashes)", (DIR .. "probe_voice.ogg"):gsub("\\", "/")) end },
    { t = 22, f = function() play("test B (wav beep)", DIR .. "probe_tone.wav") end },
    { t = 28, f = function() play("test C1 (ogg 'sink rate')", DIR .. "probe_sinkrate.ogg") end },
    { t = 28.3, f = function() play("test C2 (ogg '500', 0.3 s after C1)", DIR .. "probe_500.ogg") end },
    { t = 36, f = function() play("test D (test A again)", DIR .. "probe_voice.ogg"); out("sequence done") end },
}

local t0, nextStep, running = nil, 1, false

local function restart(why)
    t0, nextStep, running = nil, 1, true
    out("sequence (re)started: " .. why)
end

local cb = {}
function cb.onSimulationStart() restart("mission start") end
function cb.onSimulationStop() running = false; out("mission stopped") end
function cb.onPlayerChangeSlot(id)
    local ok, me = pcall(function() return net.get_my_player_id() end)
    if ok and id == me then restart("you changed slot (player id " .. tostring(id) .. ")") end
end
function cb.onSimulationFrame()
    if not running then return end
    local ok, now = pcall(DCS.getModelTime)
    if not ok or type(now) ~= "number" or now <= 0 then return end
    if not t0 then t0 = now end
    local s = steps[nextStep]
    while s and now - t0 >= s.t do
        local okStep, err = pcall(s.f)
        if not okStep then out("step error: " .. tostring(err)) end
        nextStep = nextStep + 1
        s = steps[nextStep]
    end
    if not s then running = false end
end

DCS.setUserCallbacks(cb)
out("v" .. VERSION .. " loaded. " .. describeModule())
