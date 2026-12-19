----------------------------------------------------------------
-- Common\Client\ClientSound.lua  v1.00 (DCSCrew v1.23)
-- Crew voices on a multiplayer client: require('sound').playSound(absolute path)
-- from the Hooks state (tools\sound_probe, Toni's log 12 Dec: plays in single
-- player and on a client, follows only the DCS main Volume slider). One clip
-- at a time - a new playSound cuts the old one off and there is no stopSound -
-- so the core's voice queue waits for each clip's length (same queue, same
-- priority / drop rules as before; only the player call differs).
-- Clip length: sound.getWaveInfo(path) where it gives one (ASSUMED: what it
-- returns is unknown - logged once, read as seconds or samples / rate when it
-- looks like that), else the core's .ogg / .wav header reader.
-- Not tested in DCS (offline: test\common\client_sandbox_test.py).
--
-- make(ctx) -> CS
--   ctx: log(msg), fallbackLength(path) -> seconds
--   CS.play(path) -> true | false, why
--   CS.length(path) -> seconds
--   CS.stop()              nothing to call (no stopSound); the queue is cleared by the core
--   CS.module() -> the sound module or nil
----------------------------------------------------------------
return function(ctx)
    local CS = {}
    local mod                       -- the sound module, false if missing
    local waveLogged = false
    local lengths = {}

    local function log(m) if ctx.log then pcall(ctx.log, "client sound: " .. tostring(m)) end end

    function CS.module()
        if mod == nil then
            local ok, s = pcall(require, "sound")
            if ok and type(s) == "table" then mod = s
            elseif type(rawget(_G, "sound")) == "table" then mod = rawget(_G, "sound")
            else mod = false; log("require('sound') failed: " .. tostring(s)) end
        end
        return mod or nil
    end

    function CS.play(path)
        local s = CS.module()
        if not (s and type(s.playSound) == "function") then return false, "sound.playSound not available" end
        local ok, err = pcall(s.playSound, path)
        if not ok then return false, tostring(err) end
        return true
    end

    local function describe(...)
        local t = {}
        for i = 1, select("#", ...) do
            local v = select(i, ...)
            if type(v) == "table" then
                local f = {}
                for k, x in pairs(v) do f[#f + 1] = tostring(k) .. "=" .. tostring(x) end
                table.sort(f)
                t[#t + 1] = "{" .. table.concat(f, ",") .. "}"
            else
                t[#t + 1] = type(v) .. ":" .. tostring(v)
            end
        end
        return table.concat(t, " ")
    end

    -- seconds from what getWaveInfo gave, or nil
    local function seconds(a, b, c, d)
        if type(a) == "table" then
            for _, k in ipairs({ "duration", "length", "time", "seconds", "len" }) do
                local v = tonumber(a[k])
                if v and v > 0 and v < 600 then return v end
            end
            local n = tonumber(a.samples or a.frames or a.sampleCount)
            local r = tonumber(a.rate or a.sampleRate or a.frequency or a.samplesPerSec)
            if n and r and r > 0 then return n / r end
            return nil
        end
        local v = tonumber(a)
        if v and v > 0 and v < 600 and b == nil then return v end
        return nil
    end

    function CS.length(path)
        if lengths[path] then return lengths[path] end
        local len
        local s = CS.module()
        if s and type(s.getWaveInfo) == "function" then
            local r = { pcall(s.getWaveInfo, path) }
            if not waveLogged then
                waveLogged = true
                log("getWaveInfo(" .. tostring(path):match("[^\\/]*$") .. ") -> " .. describe(unpack(r, 1, math.max(#r, 1))))
            end
            if r[1] then len = seconds(r[2], r[3], r[4], r[5]) end
        end
        if not len and ctx.fallbackLength then
            local ok, v = pcall(ctx.fallbackLength, path)
            len = ok and tonumber(v) or nil
        end
        len = len or 3
        lengths[path] = len
        return len
    end

    function CS.stop()
        local s = CS.module()
        if s and type(s.stopSound) == "function" then pcall(s.stopSound) end   -- not in the probed build
    end

    return CS
end
