-- Common\Radio\TunedVoice.lua  (DCSCrew v1.29)
-- The crew's spoken read-back after it tuned a radio (minor fix 12):
--   "Radio tuned to one two four decimal five zero"      (comm sets, MHz)
--   "ADF tuned to three nine five kilohertz"            (ADF / NDB, kHz)
--   "R1155 tuned to three nine five decimal five kilohertz" (Mosquito receiver)
-- Pure helper, loaded once by the aircraft profiles (dofile) and handed to the
-- radio modules as ctx.tunedVoice. The modules call T.say(ctx, kind, hz) at
-- their single "tuned" point only - never while the knobs are stepping, never
-- on a failed job, never for the pilot's own knob turns (those don't run a job).
-- Clips (Sounds of the aircraft first, then Common\Sounds; volNN copies by the
-- core): radio_tuned_to, adf_tuned_to, r1155_tuned_to, decimal, kilohertz, d_0..d_9.
-- ASSUMED - not checked in DCS: the read-back comes after the module's own "tuned"
--   confirmation (reading within tolerance), so it is heard once the set is really
--   on frequency; the queued clips play back to back like the other multi-clip lines.
-- ASSUMED (decision, not Toni's): two decimals always, a third / fourth only when not
--   zero (124.525, Jadro 3.5615); VOR / ARK-UD / T1154 use "Radio tuned to"; a preset
--   channel is read back as the frequency it shows (no "channel" clips); the WW2 sets
--   say "kilohertz" although their dials read kc/s.

local T = {}

-- "124.500" -> "124.50"; keeps at least two decimals (as the displays show them)
-- and the further ones only when not zero (25 kHz steps: 124.525, Jadro 3.5615)
function T.mhzText(hz, dec)
    local s = string.format("%." .. (dec or 3) .. "f", hz / 1e6)
    local ip, fp = s:match("^(%d+)%.(%d+)$")
    if not ip then return s end
    while #fp > 2 and fp:sub(-1) == "0" do fp = fp:sub(1, -2) end
    while #fp < 2 do fp = fp .. "0" end
    return ip .. "." .. fp
end

-- 395000 -> "395", 395500 -> "395.5"
function T.khzText(hz)
    local k = math.floor(hz / 100 + 0.5) / 10
    if k == math.floor(k) then return string.format("%d", k) end
    return string.format("%.1f", k)
end

-- "124.50" -> { "d_1.ogg", "d_2.ogg", "d_4.ogg", "decimal.ogg", "d_5.ogg", "d_0.ogg" }
function T.digits(s, out)
    out = out or {}
    for ch in s:gmatch(".") do
        if ch == "." then out[#out + 1] = "decimal.ogg"
        elseif ch:match("%d") then out[#out + 1] = "d_" .. ch .. ".ogg" end
    end
    return out
end

-- kind: "comm" (MHz), "adf" (kHz), "r1155" / "t1154" (Mosquito: Mc/s from
-- 1.6 MHz up, as their own texts, else kc/s). dec = the set's display decimals.
-- Returns the clip list and the spoken text (for the log), or nil.
function T.pieces(kind, hz, dec)
    hz = tonumber(hz)
    if not hz or hz <= 0 then return nil end
    local lead, khz
    if kind == "adf" then lead, khz = "adf_tuned_to.ogg", true
    elseif kind == "r1155" then lead, khz = "r1155_tuned_to.ogg", hz < 1.6e6
    elseif kind == "t1154" then lead, khz = "radio_tuned_to.ogg", hz < 1.6e6
    else lead, khz = "radio_tuned_to.ogg", false end
    local num = khz and T.khzText(hz) or T.mhzText(hz, dec)
    local list = T.digits(num, { lead })
    if khz then list[#list + 1] = "kilohertz.ogg" end
    return list, lead:gsub("%.ogg$", "") .. " " .. num .. (khz and " kHz" or "")
end

-- Speak it through ctx.voice (the profile's queued voice line: respects the
-- volume setting, 0 = silent). Not when the crew stood down (MP client).
-- True when queued.
function T.say(ctx, kind, hz, dec)
    if not ctx or type(ctx.voice) ~= "function" then return false end
    local list, what = T.pieces(kind, hz, dec)
    if not list then return false end
    local log = ctx.log or function() end
    if ctx.down then
        local ok, d = pcall(ctx.down)
        if ok and d then log("tuned voice: stood down - no read-back (" .. what .. ")"); return false end
    end
    log("tuned voice: " .. what)
    ctx.voice(list)
    return true
end

return T
