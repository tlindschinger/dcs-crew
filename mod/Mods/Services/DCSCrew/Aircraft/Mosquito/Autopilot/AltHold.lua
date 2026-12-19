----------------------------------------------------------------
-- MosquitoCrew AltHold.lua  v0.18 (v0.18: spoken "I have control" / "You have control")
-- "Navigator, take control": the navigator holds the altitude you were at
-- and keeps the wings level, with pitch and roll inputs only (Hooks/GUI
-- environment).
--
-- A cut-down version of Edward's EdwardHoldAutopilot.lua, which ported the
-- DCS-FlightAssistant autopilot (MIT, (c) 2023 jmossr). Kept, with Edward's tuned
-- Mosquito gains unchanged:
--   * the PDi controller (with Edward's anti-windup fix),
--   * altitude -> pitch target (altitude low-passed, tau 1.5 s),
--   * pitch target -> elevator (Export.LoSetCommand 2001),
--   * bank -> 0 -> ailerons (2002),
--   * the 0.07 s sample time (last inputs repeated in between) and the
--     reset after a time gap (pause, alt-tab).
-- Left out: heading hold and turn anticipation, rudder/sideslip (2003), the
-- big-climb profile, overspeed protection, the request-file bridge and
-- diagnostics. Edward's stall protection is replaced by a simple guard:
-- below 60 m/s IAS (~117 kt) the pitch target is held at or below level.
-- Throttle, trim and rudder stay yours.
-- Two changes from Edward's loop, both found with a stand-in flight model
-- (not DCS): the pitch target starts from the pitch at engage, and a fast
-- error change holds the integral instead of clearing it.
--
-- Safety: lets go if the bank passes 60 deg or the pitch 35 deg (someone
-- else is flying it, or something's badly wrong), and when the hook says
-- the player left the Mosquito or the mission stopped. When it lets go the
-- last inputs stay until you move the stick (DCS doesn't re-centre axes).
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", engaged = false }

    local MIN_SAMPLE_TIME = 0.07
    local MAX_SAMPLE_TIME = MIN_SAMPLE_TIME * 50
    local ALTITUDE_FILTER_TAU_S = 1.5
    local MIN_SPEED_MS    = 60          -- ~117 kt; clean stall is ~105 kt (AP.2019E para 43)
    local LOW_SPEED_P     = 0.01        -- rad of nose-down per m/s below MIN_SPEED_MS
    local LIMIT_BANK      = math.rad(60)
    local LIMIT_PITCH     = math.rad(35)
    local CMD_PITCH, CMD_ROLL = 2001, 2002

    ------------------------------------------------------------
    -- PDi controller, from EdwardHoldAutopilot.lua (DCS-FlightAssistant's
    -- extensions/PDi.lua), unchanged apart from the unused getters.
    ------------------------------------------------------------
    local function createPDiController(p, d, i, diCutOff, minOutput, maxOutput, maxOutputChangePerSecond)
        local lastError = 0
        local error
        local errorChangeSpeed = 0
        local accumError = 0
        local output = 0
        local target = 0
        local preparePDiFunction

        local function limitOutput(pdiValue, deltaTime)
            local maxDeltaOutput = deltaTime * maxOutputChangePerSecond
            local outputLimLow = output - maxDeltaOutput
            local outputLimHigh = output + maxDeltaOutput
            outputLimLow = outputLimLow > minOutput and outputLimLow or minOutput
            outputLimHigh = outputLimHigh < maxOutput and outputLimHigh or maxOutput
            return (pdiValue < outputLimLow and outputLimLow) or (pdiValue > outputLimHigh and outputLimHigh) or pdiValue
        end

        local function preparePDi(value, deltaTime)
            lastError = error
            error = target - value
            errorChangeSpeed = (error - lastError) / deltaTime
            -- Edward's anti-windup: clear the integral once it disagrees with the error's sign
            if accumError ~= 0 and ((accumError > 0 and error < 0) or (accumError < 0 and error > 0)) then
                accumError = 0
            elseif not diCutOff or errorChangeSpeed > -diCutOff and errorChangeSpeed < diCutOff then
                accumError = accumError + error * deltaTime
            end
            -- (Edward's version cleared the integral when the error changes fast;
            -- here it is only held. Clearing it threw away the altitude loop's
            -- level-flight pitch every time the vertical speed passed 2 m/s,
            -- which made a slow ~12 s height cycle about 15 m low in testing.)
        end

        local function prepareInitial(value, _)
            error = target - value
            errorChangeSpeed = 0
            accumError = 0
            output = 0
            preparePDiFunction = preparePDi
        end

        local function process(value, deltaTime)
            preparePDiFunction(value, deltaTime)
            local pdiValue = error * p + errorChangeSpeed * d + accumError * i
            output = limitOutput(pdiValue, deltaTime)
            return output
        end

        local function setTarget(value)
            if error then
                local lastKnownValue = target - error
                error = value - lastKnownValue
            end
            target = value
        end

        local function reset() preparePDiFunction = prepareInitial end
        reset()
        return { process = process, setTarget = setTarget, getTarget = function() return target end, reset = reset }
    end

    -- Edward's Mosquito gains (from DCS-FlightAssistant's MosquitoFBMkVI.lua)
    local pitchControl    = createPDiController(2, 0.1, 0.2, 0.15, -1, 1, 3)
    local bankControl     = createPDiController(3, 0.4, 0.5, 0.3, -1, 1, 3)
    local altitudeControl = createPDiController(0.002, 0.015, 0.001, 2, -0.1, 0.2, 0.05)

    local lastSampleTime, filteredAltitude, pitchInput, rollInput = 0, nil, nil, nil
    local holdAlt
    local levelPitch = 0.05     -- pitch at engage (clamped): where the pitch target starts

    local function E() return ctx.Export and ctx.Export() or nil end

    local function say(msg, sec)
        ctx.log("AltHold: " .. msg)
        if ctx.outText then pcall(ctx.outText, msg, sec or 6) end
    end
    M.say = say

    local function voice(file)
        if ctx.voice then pcall(ctx.voice, file) end
    end

    local function feet(m) return math.floor(m / 0.3048 / 10 + 0.5) * 10 end
    local function fmtFt(m)
        local s = tostring(feet(m)):reverse():gsub("(%d%d%d)", "%1,"):reverse()
        return (s:gsub("^,", "")) .. " ft"
    end

    local function resetControllers()
        lastSampleTime = 0
        filteredAltitude = nil
        pitchControl.reset()
        bankControl.reset()
        altitudeControl.reset()
    end

    local function read()
        local ex = E()
        if not (ex and ex.LoGetSelfData and ex.LoGetADIPitchBankYaw) then return nil end
        local ok, self = pcall(ex.LoGetSelfData)
        if not ok or type(self) ~= "table" or not self.Position then return nil end
        local okA, pitch, bank = pcall(ex.LoGetADIPitchBankYaw)
        if not okA or not pitch or not bank then return nil end
        local okS, ias = pcall(ex.LoGetIndicatedAirSpeed)
        return { alt = self.Position.y, pitch = pitch, bank = bank, ias = okS and tonumber(ias) or nil }
    end

    function M.engage()
        if M.engaged then return true end
        local s = read()
        if not s then say("Navigator: can't take control - no flight data (are you in the Mosquito?)", 6); return false end
        if math.abs(s.bank) > LIMIT_BANK or math.abs(s.pitch) > LIMIT_PITCH then
            say("Navigator: level her out a bit first, Skipper - then I'll take her", 6)
            return false
        end
        resetControllers()
        holdAlt = s.alt
        levelPitch = math.max(-0.05, math.min(0.1, s.pitch))
        altitudeControl.setTarget(holdAlt)
        pitchControl.setTarget(0.05)
        bankControl.setTarget(0)
        M.engaged = true
        M.status = "holding " .. fmtFt(holdAlt) .. ", wings level"
        voice("i_have_control.ogg")
        say("Navigator: I have control - holding " .. fmtFt(holdAlt) .. ", wings level. Throttle and rudder are yours.", 8)
        return true
    end

    function M.disengage(why)
        if not M.engaged then return false end
        M.engaged = false
        M.status = ""
        voice("you_have_control.ogg")
        say("Navigator: you have control" .. (why and (" - " .. why) or ""), 8)
        return true
    end

    function M.toggle()
        if M.engaged then return M.disengage() else return M.engage() end
    end

    local function send()
        local ex = E()
        if ex and ex.LoSetCommand then
            pcall(ex.LoSetCommand, CMD_PITCH, pitchInput or 0)
            pcall(ex.LoSetCommand, CMD_ROLL, rollInput or 0)
        end
    end

    local function fly(s, dt)
        if not filteredAltitude then
            filteredAltitude = s.alt
        else
            filteredAltitude = filteredAltitude + dt / (ALTITUDE_FILTER_TAU_S + dt) * (s.alt - filteredAltitude)
        end
        -- the altitude loop's output is added to the pitch she had at engage, so
        -- the hold starts from the attitude you were flying (Edward started from
        -- 0 and let the integral find the level pitch: a sag on engaging)
        local pitchTarget = levelPitch + altitudeControl.process(filteredAltitude, dt)
        if s.ias and s.ias < MIN_SPEED_MS then
            pitchTarget = math.min(pitchTarget, -(MIN_SPEED_MS - s.ias) * LOW_SPEED_P)
        end
        pitchControl.setTarget(pitchTarget)
        pitchInput = pitchControl.process(s.pitch, dt)
        rollInput = bankControl.process(s.bank, dt)
        send()
    end

    -- every hook frame
    function M.frame()
        if not M.engaged then return end
        local s = read()
        if not s then M.disengage("lost the flight data"); return end
        if math.abs(s.bank) > LIMIT_BANK or math.abs(s.pitch) > LIMIT_PITCH then
            M.disengage(string.format("she's at %d deg bank, %d deg pitch", math.floor(math.deg(s.bank) + 0.5),
                math.floor(math.deg(s.pitch) + 0.5)))
            return
        end
        local t = ctx.now()
        local dt = t - lastSampleTime
        if dt > MAX_SAMPLE_TIME or dt < 0 then
            resetControllers()          -- time gap: start clean, targets kept
            altitudeControl.setTarget(holdAlt)
            pitchControl.setTarget(0.05)
            bankControl.setTarget(0)
            lastSampleTime = t
            return
        elseif dt < MIN_SAMPLE_TIME then
            send()                      -- hold the last inputs between samples
            return
        end
        lastSampleTime = t
        local ok, err = pcall(fly, s, dt)
        if not ok then ctx.log("AltHold: fly error: " .. tostring(err)) end
        local off = s.alt - holdAlt
        M.status = "holding " .. fmtFt(holdAlt) .. (math.abs(off) >= 15 and string.format(" (%+d)", feet(off)) or "")
    end

    function M.holdAltitude() return holdAlt end
    function M.missionStart() M.engaged = false; M.status = "" end
    function M.missionStop() M.engaged = false; M.status = "" end

    return M
end
