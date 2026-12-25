----------------------------------------------------------------
-- MosquitoCrew T1154.lua  v0.27
-- v1.29 (minor fix 12): spoken read-back once a crew tuning is confirmed
--   (Common\Radio\TunedVoice.lua; "Radio tuned to ..."), not for the pilot's own knob turns.
-- v0.27 (DCSCrew 1.17): the warm-up texts ("warming up - ready in ...", "still
--   warming up") also play radio_warming_up.ogg ("Radio is warming up,
--   stand-by.", ctx.voice: the Mosquito's Sounds and volume folders), once
--   per warm-up: once per L.T./H.T. ON, so a long wait or another tune
--   request in the same warm-up doesn't repeat it (the texts are as before).
--   Power units that can't be read: at most once per WARM_MAX_S.
-- v0.26: Toni timed the warm-up in DCS: about 90 s (v0.25 log: the reading
--   followed the dial 89 s after the first turn, about 95 s after H.T. ON).
--   The module now watches the L.T./H.T. power unit switches (args 305 /
--   306) all the time and notes when both came on. When a tuning job finds
--   the set switched on less than WARM_UP_S ago, the navigator says how long
--   the wait is ("ready in about a minute and a half"), goes back to the
--   pilot's seat, makes no turns while waiting, and comes back to tune when
--   the time is up. Power found already on at mission start (hot start)
--   counts as warm. If the reading still doesn't follow (warm-up longer, or
--   start time unknown) the v0.25 wait is the fallback, with a nudge every
--   WARM_NUDGE_S (15 s, was 5 s) and the reading checked every frame. The
--   time it really took is logged ("warm-up took ... from H.T. ON").
-- v0.25: first try failed, second worked with nothing changed (Toni's log,
--   2026-11-22): the C4 dial argument moved with every turn while the
--   frequency reading stayed frozen on 5.201 Mc/s; about 95 s after the
--   set was switched on the reading suddenly followed the dial. The set
--   warms up after STD-BI (valve heaters; heard in the cockpit) and gives
--   no new reading until warm. Now: a turn that moves the dial but not the
--   reading means "warming up" - the navigator says so, waits, and nudges
--   the dial a little (alternately up and down) every WARM_POLL_S until the
--   reading follows, then carries on tuning. Gives up after WARM_MAX_S.
--   The dial position before each turn is taken before the command (it was
--   read just after it, so "was" showed the new value).
-- v0.24: Range 2 (C4) never moved in DCS: the reading stayed on 5.201 Mc/s
--   for every turn, both ways, with the C4 preset knob reading FREE (Toni's
--   log, 2026-11-22). Chuck's Guide: a condenser that has clicked into a
--   preset stays locked until its preset knob is reset to FREE - sending
--   FREE to a knob already on FREE may not release it. The preset knob is
--   now turned off FREE (position 0.1) and back to FREE before tuning, and
--   once more if the dial still doesn't move. The condenser's own position
--   (argument 358 / 359 / 362) is logged with every turn, to tell a dial
--   that doesn't turn from a reading that doesn't follow it.
-- v0.23: v0.22 still stopped in DCS (Toni). Every turn is now followed by
--   a fixed MOVE_WAIT_S (2.5 s) wait, longer while the reading is still
--   moving (up to READ_WAIT_MAX_S), before the next turn is worked out.
--   Each turn is logged with the reading before and after. A turn that
--   doesn't move the dial is doubled (was 2x, 3x), three times before the
--   other direction is tried.
-- v0.22: the transmitter's frequency reading lags the condenser (Toni,
--   2026-11-22: a short delay between the wheel reaching the frequency and
--   the reading). After each turn the reading is watched until it has
--   changed and then held still for 0.2 s, or 1.5 s has
--   passed; only then is the next turn worked out. "Not moving" now means
--   no change 1.5 s after a turn (twice) - before, four 50 ms
--   reads with the old value were taken as a stuck dial. The lag seen is
--   logged ("T1154: reading lag ...").
-- v0.21: before tuning, the set is switched on and put in TUNE, as in the
--   HF procedure (Chuck's Guide 4.2 steps 2, 3 and 6): L.T. power unit ON,
--   H.T. power unit ON, master switch S5 to STD-BI, then TUNE. After the
--   frequency is on target S5 goes to R/T (voice). Each switch is checked
--   from its cockpit argument where readable (one retry). Config
--   t1154PowerAndMode = false leaves power and S5 alone (v0.20 behaviour).
--   Power units: device 28 (RADIO_POWERUNIT) Button_1 / Button_3 = 3001 /
--   3003, value 1.0 (binding "..._power_unit_1"; taken as ON, args 305 /
--   306). S5 direct select: device 25, 3049, 0.1 STD-BI / 0.2 TUNE /
--   0.5 R/T (arg 218). Not yet tried in a live cockpit.
-- The navigator tunes the T1154 transmitter (Hooks/GUI environment), the
-- same way R1155.lua tunes the receiver.
--
-- v0.20: range switch and preset knobs from the Mosquito's own cockpit
--   files (devices.lua, command_defs.lua, clickabledata.lua and the
--   keyboard/joystick default.lua), replacing the guessed / learnt switch
--   mapping. Order, as in the T1154 procedure (Chuck's Guide): select the
--   range, check it, set that range's master oscillator preset knob to
--   FREE (a preset click-stop locks the condenser), check it, then tune.
--   Not yet tried in a live cockpit.
--
-- Controls (device 26 = T1154, get_frequency in Hz; device 25 = radio
-- interface, which takes the commands; device 0 arguments = positions):
--   3040 frequency range direct select (input binding, Button_40):
--          0.0 = Range 1, Blue,   10-5.5 Mc/s,  condenser C2
--          0.1 = Range 2, Red,    5.5-3.0 Mc/s, condenser C4
--          0.2 = Range 3, Yellow, 500-200 Kc/s, condenser C17
--        position read back from argument 215 (0.0 / 0.1 / 0.2)
--   Master oscillator preset knob, direct select, 0.0 = FREE:
--          C2 3019 (arg 212), C4 3022 (arg 211), C17 3031 (arg 210)
--   Master oscillator condensers (relative turns):
--          C2 3002, C4 3005, C17 3014
--   If the arguments can't be read, the range is checked from the
--   frequency instead (weaker: 5.3-5.7 Mc/s is on both H/F ranges) and
--   FREE is taken on trust; the log says so.
--   * Like the R1155, the controls are the navigator's: the mod moves you to
--     the navigator's seat (1602 = 2), tunes, and back (1602 = 1). Same
--     setting: r1155SeatSwitch = false turns that off.
--   * Closed loop, one turn per frame: the turn needed is worked out from
--     what the last turn did (rate re-learnt each time, either direction).
--     Done only when the transmitter reads within 1 kc/s (H/F) or 0.5 kc/s
--     (M/F) of the target. If the dial stops moving the direction is tried
--     once the other way, then it gives up and says where it stopped.
--   * Frequency: only the master oscillator is set. The output stage
--     (C15/C16, L6, tap switches) stays as it is. Power units and S5 are
--     set as above (unless t1154PowerAndMode = false).
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", lastHz = nil }

    local T1154_DEVICE, PANEL_DEVICE, POWER_DEVICE = 26, 25, 28
    local CMD_LT_POWER, CMD_HT_POWER, POWER_ON = 3001, 3003, 1.0   -- device 28
    local ARG_LT_POWER, ARG_HT_POWER = 305, 306
    local CMD_MODE, ARG_MODE = 3049, 218                           -- S5 direct select, device 25
    local MODE_STDBI, MODE_TUNE, MODE_RT = 0.1, 0.2, 0.5
    local POWER_SETTLE_S = 0.3
    local STDBI_SETTLE_S = 1.0
    local TUNE_SETTLE_S  = 0.5
    local CMD_RANGE_SELECT = 3040   -- direct select, value = range position
    local ARG_RANGE        = 215
    local POS_TOL          = 0.03   -- argument within this of the wanted position
    local SELECT_TRIES     = 2      -- command sent at most this many times per switch
    local SEAT_COMMAND, SEAT_PILOT, SEAT_NAVIGATOR = 1602, 1, 2
    local DAMPING        = 0.7
    local MAX_STEPS      = 60
    local STUCK_TURNS    = 3      -- turns with no change (after MOVE_WAIT_S each) before trying the other way / giving up
    local MOVE_WAIT_S    = 2.5    -- v0.23: fixed wait after every turn before the reading is used (Toni)
    local READ_QUIET_S   = 0.3    -- v0.23: ...and the reading unchanged this long (still moving = keep waiting)
    local READ_WAIT_MAX_S = 5.0   -- v0.23: but never wait longer than this after a turn
    local SEAT_SETTLE_S  = 0.3
    local RANGE_SETTLE_S = 0.5
    local PRESET_SETTLE_S = 0.5   -- v0.24: was 0.2
    local PRESET_OFF      = 0.1   -- v0.24: first preset position (A / J), used to release the lock
    local STEP_S         = 0.05
    local DIAL_MOVED     = 0.002  -- v0.25: condenser argument change that counts as "the dial turned"
    local WARM_POLL_S    = 15.0   -- v0.26: fallback wait: nudge this often (was 5 s); the reading is checked every frame
    local WARM_UP_S      = tonumber(ctx.config.t1154WarmUpS) or 95   -- v0.26: warm-up from L.T./H.T. ON (Toni: about 90 s; v0.25 log 89 s after the first turn)
    local WARM_MIN_WAIT_S = 3     -- v0.26: less than this left: just carry on
    local WARM_NUDGE     = 0.02   -- v0.25: nudge size (alternately + and -)
    local WARM_MAX_S     = 180    -- v0.25: give up warming up after this long

    -- lo/hi as marked, min/max a little wider (the dial's real ends aren't known)
    -- sel = range switch value (3040, arg 215); free / freeArg = that range's
    -- master oscillator preset knob direct-select command and argument
    local RANGES = {
        { n = 1, label = "Range 1 (Blue, 10-5.5 Mc/s)",   colour = "Blue",   lo = 5.5e6, hi = 10e6,  min = 5.3e6, max = 10.3e6,
          sel = 0.0, cmd = 3002, cond = "C2",  free = 3019, freeArg = 212, condArg = 358, seed = 3e6,   tol = 1000, mc = true },
        { n = 2, label = "Range 2 (Red, 5.5-3.0 Mc/s)",   colour = "Red",    lo = 3.0e6, hi = 5.5e6, min = 2.9e6, max = 5.7e6,
          sel = 0.1, cmd = 3005, cond = "C4",  free = 3022, freeArg = 211, condArg = 359, seed = 2e6,   tol = 1000, mc = true },
        { n = 3, label = "Range 3 (Yellow, 500-200 Kc/s)", colour = "Yellow", lo = 200e3, hi = 500e3, min = 190e3, max = 515e3,
          sel = 0.2, cmd = 3014, cond = "C17", free = 3031, freeArg = 210, condArg = 362, seed = 2.5e5, tol = 500 },
    }
    M.RANGES = RANGES

    local function rangeFor(hz)
        if not hz then return nil end
        local best, room = nil, -math.huge
        for _, r in ipairs(RANGES) do
            if hz >= r.min and hz <= r.max then
                local x = math.min(hz - r.lo, r.hi - hz) / (r.hi - r.lo)
                if x > room then best, room = r, x end
            end
        end
        return best
    end
    M.rangeFor = rangeFor
    M.bandFor = rangeFor

    local function fmt(hz)
        if not hz then return "?" end
        if hz >= 1.6e6 then return string.format("%.3f Mc/s", hz / 1e6) end
        return string.format("%.1f Kc/s", hz / 1e3)
    end
    M.format = fmt

    local function say(msg, sec)
        ctx.log("T1154: " .. msg)
        if ctx.outText then pcall(ctx.outText, msg, sec or 6) end
    end
    M.say = say

    local function device(id)
        local E = ctx.Export and ctx.Export() or nil
        if not (E and E.GetDevice) then return nil end
        local ok, d = pcall(E.GetDevice, id)
        return ok and d or nil
    end

    function M.read()
        local d = device(T1154_DEVICE)
        if not d then return nil end
        local ok, hz = pcall(d.get_frequency, d)
        hz = ok and tonumber(hz) or nil
        if hz and hz <= 0 then hz = nil end
        if hz then M.lastHz = hz end
        return hz
    end

    -- cockpit argument (switch / knob position), nil if it can't be read
    local function argument(n)
        local d = device(0)
        if not (d and d.get_argument_value) then return nil end
        local ok, v = pcall(d.get_argument_value, d, n)
        return ok and tonumber(v) or nil
    end
    M.argument = argument

    local function click(cmd, value, dev)
        local d = device(dev or PANEL_DEVICE)
        if not d then return false end
        local ok, err = pcall(d.performClickableAction, d, cmd, value)
        if not ok then ctx.log("T1154: click " .. cmd .. " failed: " .. tostring(err)) end
        return ok
    end

    local function seat(n)
        if ctx.config.r1155SeatSwitch == false then return end
        local E = ctx.Export and ctx.Export() or nil
        if E and E.LoSetCommand then pcall(E.LoSetCommand, SEAT_COMMAND, n) end
    end

    -- Typed frequency: same rules as the R1155 box, then checked against the
    -- transmitter's ranges.
    function M.parse(text)
        local hz, err
        if ctx.rx and ctx.rx.parse then
            hz, err = ctx.rx.parse(text)
        else
            local v = tonumber((tostring(text or ""):lower():gsub(",", "."):match("^%s*([%d%.]+)")))
            hz = v and (v <= 19.1 and v * 1e6 or v * 1e3) or nil
            err = "type a frequency, e.g. 4250 (kc/s) or 4.25 (Mc/s)"
        end
        if not hz then return nil, err end
        if not rangeFor(hz) then
            return nil, fmt(hz) .. " is outside the T1154's ranges (3.0-10 Mc/s, 200-500 Kc/s)"
        end
        return hz
    end

    ------------------------------------------------------------
    -- Tuning state machine (state == nil: idle)
    ------------------------------------------------------------
    local state

    function M.busy() return state ~= nil end

    -- v0.26: when did both power units come on? (nil = off, -huge = on at mission start)
    local power = { since = nil, sampled = false, n = 0 }   -- v0.27: n = power-ons seen (one warm-up each)
    local function watchPower()
        if ctx.inMosquito and not ctx.inMosquito() then power.since, power.sampled = nil, false; return end
        local lt, ht = argument(ARG_LT_POWER), argument(ARG_HT_POWER)
        if not (lt and ht) then return end
        local t = ctx.now()
        if lt >= 0.5 and ht >= 0.5 then
            if not power.since then
                power.since = power.sampled and t or -math.huge
                power.n = power.n + 1
                ctx.log(power.sampled and string.format("T1154: L.T./H.T. power on - warming up (about %d s)", WARM_UP_S)
                    or "T1154: power units already on at mission start - taken as warm")
            end
        elseif power.since then
            power.since = nil
            ctx.log("T1154: power units off")
        end
        power.sampled = true
    end
    -- seconds of warm-up left (0 = warm or unknown)
    local function warmLeft(t)
        if not power.since or power.since == -math.huge then return 0 end
        return math.max(0, power.since + WARM_UP_S - t)
    end
    M.warmLeft = function() return warmLeft(ctx.now()) end

    -- v0.27: "Radio is warming up, stand-by." once per warm-up (per power-on;
    -- power units unreadable: not again within WARM_MAX_S)
    local warmClip = { n = nil, at = nil }
    local function warmVoice(t)
        if power.n > 0 then
            if warmClip.n == power.n then return end
        elseif warmClip.n == 0 and t - warmClip.at < WARM_MAX_S then
            return
        end
        warmClip.n, warmClip.at = power.n, t
        if ctx.voice then pcall(ctx.voice, "radio_warming_up.ogg") end
    end
    M.WARM_UP_S = WARM_UP_S

    local function spokenWait(sec)
        if sec < 50 then return string.format("about %d seconds", math.max(5, math.floor(sec / 5 + 0.5) * 5)) end
        if sec < 70 then return "about a minute" end
        if sec < 105 then return "about a minute and a half" end
        return "about two minutes"
    end
    M.spokenWait = spokenWait

    function M.tune(hz, label)
        hz = tonumber(hz)
        local range = rangeFor(hz)
        if not range then
            say("T1154: " .. fmt(hz) .. " is outside the transmitter's ranges (3.0-10 Mc/s, 200-500 Kc/s) - not tuned", 8)
            return false
        end
        if not device(T1154_DEVICE) or not device(PANEL_DEVICE) then
            say("T1154: transmitter not reachable (are you in the Mosquito?)", 6)
            return false
        end
        if state then seat(SEAT_PILOT) end
        seat(SEAT_NAVIGATOR)
        local t = ctx.now()
        state = { phase = "seat", target = hz, range = range, label = label, until_ = t + SEAT_SETTLE_S,
                  steps = 0, tries = 0, rate = range.seed, nextStep = t, still = 0, flipped = false }
        M.status = "Tuning to " .. fmt(hz) .. "..."
        say("Navigator: tuning the T1154 to " .. fmt(hz) .. (label and (" (" .. label .. ")") or ""), 4)
        -- v1.49 (Toni, 23 Dec): the tuning keeps you in the navigator's seat a while (DCS takes the
        -- set's controls only from there), so George says so: "Tuning the T eleven fifty-four, stand by."
        if ctx.voice then pcall(ctx.voice, "t1154_tuning.ogg") end
        return true
    end

    -- v1.29 (minor fix 12): the spoken read-back once a crew tuning is done
    -- ("Radio tuned to one two four decimal five zero"), Common\Radio\TunedVoice.lua
    local tunedVoice
    local function readBack(kind, hz, dec)
        if tunedVoice == nil then
            tunedVoice = false
            local path = ctx.tunedVoicePath
            if not path then
                local src = (debug.getinfo(1, "S").source or ""):gsub("^@", "")
                local sep = src:find("\\", 1, true) and "\\" or "/"
                local dir = src
                for _ = 1, 4 do dir = dir and dir:match("^(.*)[\\/][^\\/]+$") end   -- Radio, <aircraft>, Aircraft, DCSCrew
                path = dir and (dir .. sep .. "Common" .. sep .. "Radio" .. sep .. "TunedVoice.lua")
            end
            local ok, T = pcall(dofile, path)
            if ok and type(T) == "table" then tunedVoice = T
            else ctx.log("tuned voice: " .. tostring(path) .. " not loaded (" .. tostring(T) .. ") - text only") end
        end
        if tunedVoice then
            local ok, err = pcall(tunedVoice.say, ctx, kind, hz, dec)
            if not ok then ctx.log("tuned voice error: " .. tostring(err)) end
        end
    end

    local function finish(ok, hz, why)
        local s = state
        state = nil
        seat(SEAT_PILOT)
        if ok then
            M.status = "T1154 " .. fmt(s.target)
            local rt = ctx.config.t1154PowerAndMode ~= false and ", R/T" or ""
            say("Navigator: T1154 tuned to " .. fmt(s.target) .. rt .. (s.label and (" - " .. s.label) or ""), 6)
            readBack("t1154", s.target, 3)
            ctx.log(string.format("T1154: on %d Hz after %d turns (%s, switch %.1f, %s FREE)", hz, s.steps, s.range.label, s.range.sel, s.range.cond))
        else
            M.status = "Tuning failed" .. (hz and (" at " .. fmt(hz)) or "")
            say(string.format("Navigator: couldn't tune the T1154 to %s - %s", fmt(s.target),
                why or (hz and string.format("stopped at %s after %d turns", fmt(hz), s.steps) or "no reading")), 10)
        end
    end

    -- Switches set before tuning (pre) and after it is on target (post)
    local PRE = {
        { name = "the L.T. power unit switch", dev = POWER_DEVICE, cmd = CMD_LT_POWER, value = POWER_ON, arg = ARG_LT_POWER, settle = POWER_SETTLE_S, short = "L.T. ON" },
        { name = "the H.T. power unit switch", dev = POWER_DEVICE, cmd = CMD_HT_POWER, value = POWER_ON, arg = ARG_HT_POWER, settle = POWER_SETTLE_S, short = "H.T. ON" },
        { name = "the master switch (STD-BI)", dev = PANEL_DEVICE, cmd = CMD_MODE, value = MODE_STDBI, arg = ARG_MODE, settle = STDBI_SETTLE_S, short = "S5 STD-BI" },
        { name = "the master switch (TUNE)",   dev = PANEL_DEVICE, cmd = CMD_MODE, value = MODE_TUNE,  arg = ARG_MODE, settle = TUNE_SETTLE_S,  short = "S5 TUNE" },
    }
    local POST = {
        { name = "the master switch (R/T)",    dev = PANEL_DEVICE, cmd = CMD_MODE, value = MODE_RT,    arg = ARG_MODE, settle = TUNE_SETTLE_S,  short = "S5 R/T" },
    }
    M.PRE, M.POST = PRE, POST

    -- Runs one list of switches: send, settle, check the argument, one retry.
    -- Returns "busy", "done", or nil plus the reason it failed.
    local function runSwitches(list, t)
        local sw = list[state.si]
        if not sw then return "done" end
        if state.swPhase == "send" then
            state.tries = state.tries + 1
            if not click(sw.cmd, sw.value, sw.dev) then return nil, sw.name .. " command was refused" end
            ctx.log(string.format("T1154: %s (device %d, %d = %.1f), try %d", sw.short, sw.dev, sw.cmd, sw.value, state.tries))
            state.swPhase, state.until_ = "check", t + sw.settle
            return "busy"
        end
        if t < state.until_ then return "busy" end
        local pos = argument(sw.arg)
        if pos and math.abs(pos - sw.value) >= POS_TOL then
            if state.tries < SELECT_TRIES then
                ctx.log(string.format("T1154: %s not set (arg %d at %.2f, wanted %.1f), again", sw.name, sw.arg, pos, sw.value))
                state.swPhase = "send"
                return "busy"
            end
            return nil, string.format("%s didn't move (at %.2f, wanted %.1f)", sw.name, pos, sw.value)
        end
        if not pos then ctx.log("T1154: " .. sw.short .. " position not readable - assumed") end
        state.si, state.tries, state.swPhase = state.si + 1, 0, "send"
        if list[state.si] then return "busy" end
        return "done"
    end

    local function step()
        local t = ctx.now()
        local r = state.range

        -- 1. In the navigator's seat: power units ON, S5 to STD-BI then TUNE
        if state.phase == "seat" then
            if t < state.until_ then return end
            if ctx.config.t1154PowerAndMode == false then
                state.phase = "ready"
            else
                state.phase, state.si, state.tries, state.swPhase = "pre", 1, 0, "send"
            end
        end

        if state.phase == "pre" then
            local res, why = runSwitches(PRE, t)
            if not res then finish(false, M.read(), why); return end
            if res == "busy" then return end
            state.phase = "ready"
        end

        -- 2. Is the set giving a reading? then select the range.
        if state.phase == "ready" then
            if not M.read() then
                finish(false, nil, ctx.config.t1154PowerAndMode == false
                    and "the transmitter gives no frequency (is it switched on? L.T./H.T. power units and master switch)"
                    or "the transmitter gives no frequency after switching on (L.T./H.T. ON, master switch TUNE)")
                return
            end
            state.phase, state.tries = "selectRange", 0
        end

        if state.phase == "selectRange" then
            state.tries = state.tries + 1
            if not click(CMD_RANGE_SELECT, r.sel) then
                finish(false, M.read(), "the range switch command was refused")
                return
            end
            ctx.log(string.format("T1154: range switch %.1f (%s), try %d", r.sel, r.label, state.tries))
            state.phase, state.until_ = "range", t + RANGE_SETTLE_S
            return
        end

        -- 3. Range switch settled: check it before touching any knob.
        if state.phase == "range" then
            if t < state.until_ then return end
            local pos = argument(ARG_RANGE)
            local good, seen
            if pos then
                good = math.abs(pos - r.sel) < POS_TOL
                seen = string.format("switch at %.2f, wanted %.1f", pos, r.sel)
            else
                local hz = M.read()
                good = hz and hz >= r.min and hz <= r.max
                seen = "reads " .. fmt(hz)
                if good then ctx.log("T1154: range switch position not readable - checked from the frequency only (" .. seen .. ")") end
            end
            if not good then
                if state.tries < SELECT_TRIES then
                    ctx.log("T1154: range switch not on " .. r.label .. " (" .. seen .. "), again")
                    state.phase = "selectRange"
                    return
                end
                finish(false, M.read(), "the range switch didn't select " .. r.label .. " (" .. seen .. ")")
                return
            end
            ctx.log("T1154: " .. r.label .. " selected (" .. seen .. ")")
            state.phase, state.tries = "unlock", 0
        end

        -- 4. That range's master oscillator preset knob off FREE and back
        --    (v0.24), so the condenser isn't held by a preset click-stop.
        if state.phase == "unlock" then
            if not click(r.free, PRESET_OFF) then
                finish(false, M.read(), "the " .. r.cond .. " preset knob command was refused")
                return
            end
            ctx.log(string.format("T1154: %s preset knob off FREE (%d = %.1f) to release the click-stop", r.cond, r.free, PRESET_OFF))
            state.phase, state.until_ = "unlocking", t + PRESET_SETTLE_S
            return
        end
        if state.phase == "unlocking" then
            if t < state.until_ then return end
            local pos = argument(r.freeArg)
            if pos then ctx.log(string.format("T1154: %s preset knob at %.2f", r.cond, pos)) end
            state.phase, state.tries = "selectFree", 0
        end

        if state.phase == "selectFree" then
            state.tries = state.tries + 1
            if not click(r.free, 0.0) then
                finish(false, M.read(), "the " .. r.cond .. " preset knob command was refused")
                return
            end
            ctx.log(string.format("T1154: %s preset knob to FREE (%d), try %d", r.cond, r.free, state.tries))
            state.phase, state.until_ = "free", t + PRESET_SETTLE_S
            return
        end

        if state.phase == "free" then
            if t < state.until_ then return end
            local pos = argument(r.freeArg)
            if pos and math.abs(pos) >= POS_TOL then
                if state.tries < SELECT_TRIES then
                    ctx.log(string.format("T1154: %s preset knob at %.2f, not FREE, again", r.cond, pos))
                    state.phase = "selectFree"
                    return
                end
                finish(false, M.read(), string.format("the %s preset knob didn't go to FREE (at %.2f)", r.cond, pos))
                return
            end
            if not pos then ctx.log("T1154: " .. r.cond .. " preset knob position not readable - FREE assumed") end
            local hz = M.read()
            if not hz then finish(false, nil, "lost the transmitter's reading"); return end
            local cp = argument(r.condArg)
            ctx.log(string.format("T1154: %s preset knob FREE, %s dial at %s, %d Hz", r.cond, r.cond, cp and string.format("%.4f", cp) or "?", hz))
            if state.resume then                      -- v0.24: unlocked again while stuck: carry on turning
                state.phase, state.resume = "tune", nil
                state.still, state.lastHz, state.lastDelta, state.nextStep, state.wait = 0, nil, nil, t, nil
                return
            end
            -- 5. Tune, starting with no history of earlier turns
            state.phase, state.steps, state.still, state.flipped = "tune", 0, 0, false
            state.rate, state.lastHz, state.lastDelta, state.nextStep = r.seed, nil, nil, t
            state.wait, state.lagLogged = nil, nil
            -- v0.26: switched on only just now: wait in the pilot's seat, no turns
            local left = warmLeft(t)
            if left > WARM_MIN_WAIT_S then
                state.phase = "warmKnown"
                state.warm = { readyAt = t + left, frozen = hz, since = t }
                state.warmSaid = true
                seat(SEAT_PILOT)
                M.status = "T1154 warming up..."
                ctx.log(string.format("T1154: switched on %.0f s ago - waiting %.0f s for the warm-up, back in the pilot's seat", WARM_UP_S - left, left))
                warmVoice(t)
                say("Navigator: the T1154 is warming up - ready in " .. spokenWait(left) .. ". I'll tune it then", 8)
            end
            return
        end

        -- v0.26: known warm-up wait, in the pilot's seat
        if state.phase == "warmKnown" then
            local wm = state.warm
            if t < wm.readyAt then return end
            ctx.log(string.format("T1154: warm-up time up (%.0f s) - back to the navigator's seat to tune", t - wm.since))
            seat(SEAT_NAVIGATOR)
            M.status = "Tuning to " .. fmt(state.target) .. "..."
            state.phase, state.until_, state.warm = "warmBack", t + SEAT_SETTLE_S, nil
            return
        end
        if state.phase == "warmBack" then
            if t < state.until_ then return end
            state.phase, state.nextStep = "tune", t
            return
        end

        -- 6. On target: master switch to R/T, then check the frequency again
        if state.phase == "post" then
            local res, why = runSwitches(POST, t)
            if not res then
                -- the frequency is right; only the mode switch is wrong
                local s = state
                state = nil
                seat(SEAT_PILOT)
                M.status = "T1154 " .. fmt(s.target) .. " (not R/T)"
                say("Navigator: T1154 on " .. fmt(s.onHz) .. ", but " .. why .. " - set the master switch to R/T", 10)
                return
            end
            if res == "busy" then return end
            local hz = M.read()
            if hz and math.abs(state.target - hz) < state.range.tol then finish(true, hz); return end
            finish(false, hz, "the frequency moved to " .. fmt(hz) .. " after switching to R/T")
            return
        end

        -- v0.25: warming up - nudge the dial now and then until the reading follows
        if state.phase == "warm" then
            local wm = state.warm
            local hz = M.read()
            if not hz then finish(false, nil, "lost the transmitter's reading"); return end
            if math.abs(hz - wm.frozen) >= 1 then
                ctx.log(string.format("T1154: reading follows the dial after %.0f s warming up (%d Hz)", t - wm.since, hz))
                if power.since and power.since ~= -math.huge then
                    ctx.log(string.format("T1154: warm-up took %.0f s from H.T. ON", t - power.since))
                end
                state.phase, state.warm = "tune", nil
                state.still, state.lastHz, state.lastDelta, state.nextStep, state.wait = 0, nil, nil, t, nil
                return
            end
            if t - wm.since > WARM_MAX_S then
                finish(false, hz, string.format("the transmitter's reading stayed at %s for %d s although the %s dial turns (not warmed up? try S5 STD-BI, wait, then TUNE)",
                    fmt(hz), WARM_MAX_S, state.range.cond))
                return
            end
            if t < wm.next then return end
            wm.n = wm.n + 1
            wm.sign = -wm.sign
            if not click(state.range.cmd, wm.sign * WARM_NUDGE) then
                finish(false, hz, "the " .. state.range.cond .. " tuning command was refused")
                return
            end
            ctx.log(string.format("T1154: warming up, nudge %d (%.2f), %.0f s", wm.n, wm.sign * WARM_NUDGE, t - wm.since))
            wm.next = t + WARM_POLL_S
            return
        end

        if t < state.nextStep then return end
        local hz = M.read()
        if not hz then finish(false, nil, "lost the transmitter's reading"); return end
        -- v0.22: wait for the reading to catch up with the last turn
        local w = state.wait
        if w then
            if math.abs(hz - w.seen) >= 1 then
                if not w.firstAt then w.firstAt = t end
                w.seen, w.changedAt = hz, t
            end
            local age = t - w.sentAt
            local quiet = (not w.changedAt) or (t - w.changedAt >= READ_QUIET_S)
            if age < READ_WAIT_MAX_S and (age < MOVE_WAIT_S or not quiet) then return end
            if w.firstAt and not state.lagLogged then
                state.lagLogged = true
                ctx.log(string.format("T1154: reading lag %.2f s after a turn", w.firstAt - w.sentAt))
            end
            local cp = argument(state.range.condArg)
            ctx.log(string.format("T1154: after turn %d: %d Hz (was %d, %s), %s dial %s (was %s)", state.steps, hz, state.lastHz or -1,
                w.firstAt and string.format("moved after %.2f s", w.firstAt - w.sentAt) or "no change",
                state.range.cond, cp and string.format("%.4f", cp) or "?", w.cond and string.format("%.4f", w.cond) or "?"))
            state.dialMoved = (not w.firstAt) and cp and w.cond and math.abs(cp - w.cond) >= DIAL_MOVED or false
            state.wait = nil
        end
        if state.lastHz and state.lastDelta and state.lastDelta ~= 0 then
            local moved = state.lastHz - hz
            if math.abs(moved) >= 1 then
                local rate = moved / state.lastDelta
                if math.abs(rate) > 1000 then state.rate = rate end
                state.still = 0
            elseif state.dialMoved then
                -- v0.25: the dial turned but the reading didn't follow: still warming up
                state.phase, state.warm = "warm", { since = t, frozen = hz, next = t + WARM_POLL_S, sign = -1, n = 0 }
                if power.since and power.since ~= -math.huge then
                    ctx.log(string.format("T1154: (%.0f s since H.T. ON - warm-up longer than %d s?)", t - power.since, WARM_UP_S))
                end
                ctx.log(string.format("T1154: dial turned but the reading stays at %d Hz - warming up, waiting", hz))
                if not state.warmSaid then
                    state.warmSaid = true
                    warmVoice(t)
                    say("Navigator: the T1154 is still warming up - I'll tune it as soon as it's ready", 6)
                end
                return
            else
                state.still = state.still + 1
                if state.still >= STUCK_TURNS then
                    if not state.relocked then              -- v0.24: release the click-stop once more
                        state.relocked, state.resume = true, true
                        ctx.log("T1154: dial not moving - " .. state.range.cond .. " preset knob off FREE and back again")
                        state.phase, state.tries = "unlock", 0
                        return
                    end
                    if state.flipped then
                        finish(false, hz, "the " .. state.range.cond .. " dial stopped moving at " .. fmt(hz) .. ", " .. fmt(math.abs(state.target - hz)) .. " from the target" ..
                            " (end of the range, or the dial locked by its preset click-stop - try turning it by hand)")
                        return
                    end
                    state.flipped, state.still, state.rate = true, 0, -state.rate
                    ctx.log("T1154: dial not moving, trying the other direction")
                end
            end
        end
        local err = state.target - hz
        if math.abs(err) < state.range.tol then
            if ctx.config.t1154PowerAndMode == false then finish(true, hz); return end
            state.phase, state.si, state.tries, state.swPhase, state.onHz = "post", 1, 0, "send", hz
            return
        end
        state.steps = state.steps + 1
        if state.steps > MAX_STEPS then finish(false, hz); return end
        local delta = -(err / state.rate) * DAMPING
        if state.still > 0 then delta = delta * 2 ^ state.still end   -- push through dead spots (v0.23: doubles each time)
        if delta > 1 then delta = 1 elseif delta < -1 then delta = -1 end
        local condBefore = argument(state.range.condArg)   -- v0.25: before the command
        if not click(state.range.cmd, delta) then
            finish(false, hz, "the " .. state.range.cond .. " tuning command was refused")
            return
        end
        state.lastHz, state.lastDelta = hz, delta
        state.wait = { sentAt = t, seen = hz, cond = condBefore }
        ctx.log(string.format("T1154: turn %d: %.4f at %d Hz (target %d)", state.steps, delta, hz, state.target))
        state.nextStep = t + STEP_S
    end

    function M.frame()
        local okP, errP = pcall(watchPower)
        if not okP then ctx.log("T1154: power watch error: " .. tostring(errP)) end
        if not state then return end
        local ok, err = pcall(step)
        if not ok then
            ctx.log("T1154: tuning error: " .. tostring(err))
            state = nil
            seat(SEAT_PILOT)
        end
    end

    function M.stop()
        if state then state = nil; seat(SEAT_PILOT) end
    end

    -- Airfield HF frequency (the R1155 module reads the map's Radio.lua)
    function M.tuneAirfield(id, name)
        local list, err
        if ctx.rx and ctx.rx.airfieldList then list, err = ctx.rx.airfieldList() end
        id = tonumber(id)
        local e = list and id and list[id]
        name = (name and name ~= "") and name or (e and e.callsign) or ("airfield " .. tostring(id))
        if not e then
            say("Navigator: no radio frequencies found for " .. name .. (err and (" (" .. err .. ")") or ""), 8)
            return false
        end
        if not e.hf then say("Navigator: " .. name .. " has no HF frequency", 8); return false end
        if not rangeFor(e.hf) then
            say("Navigator: " .. name .. " HF " .. fmt(e.hf) .. " is outside the T1154's ranges", 8)
            return false
        end
        return M.tune(e.hf, name)
    end

    -- Net the transmitter to the receiver (the real crews' way: tune the
    -- R1155 to the station, then the T1154 to the R1155)
    function M.tuneToReceiver()
        local hz = ctx.rx and ctx.rx.read and ctx.rx.read() or nil
        if not hz then say("Navigator: can't read the R1155 to net the T1154 to it", 6); return false end
        if not rangeFor(hz) then
            say("Navigator: the R1155 is on " .. fmt(hz) .. ", outside the T1154's ranges (3.0-10 Mc/s, 200-500 Kc/s)", 8)
            return false
        end
        return M.tune(hz, "netted to the R1155")
    end

    function M.missionStart() state = nil; M.status = ""; power.since, power.sampled = nil, false end
    function M.missionStop() M.stop(); M.status = "" end

    return M
end
