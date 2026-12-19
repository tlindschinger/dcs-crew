----------------------------------------------------------------
-- HueyCrew HueyRadios.lua  v0.03
-- v1.29 (minor fix 12): spoken read-back once a crew tuning is confirmed
--   (Common\Radio\TunedVoice.lua; "Radio / ADF tuned to ..."), not for the pilot's own knob turns.
-- v0.02 (DCSCrew v1.02): the map's Radio.lua is read by Common\Radio\MapRadio.lua
--   (shared with the Mosquito R1155): folder aliases, entry.lua, built-in Channel table.
-- v0.03 (DCSCrew v1.20): knob-direction
--   mislearn fix ported from Mi-8MT Radio\Mi8Radios.lua v1.08. A request that
--   replaces a job with an action still in flight (a knob click, ADF turn or
--   switch waiting to show) waits WAIT_MAX before its first action, so the
--   late reading of the old click is not taken as the new click going the
--   wrong way. If a knob's direction still changes twice in one job (late
--   readings), the job waits the full WAIT_MAX after every click (slow mode).
-- The copilot reads and tunes the UH-1H radios (Hooks/GUI environment):
--   VHF = AN/ARC-134 VHF AM   (device 20)  116.000-149.975 MHz, 25 kHz
--   UHF = AN/ARC-51BX UHF     (device 22)  225.00-399.95 MHz,   50 kHz
--   FM  = AN/ARC-131 VHF FM   (device 23)  30.00-75.95 MHz,     50 kHz
--   VOR = AN/ARN-82 VOR/LOC   (device 25)  108.00-117.95 MHz,   50 kHz
--   ADF = AN/ARN-83 ADF       (device 27)  190-1750 kHz, continuous dial
-- plus the pilot's C-1611/AIC intercom panel (device 21).
-- Not yet tried in a live cockpit: everything below comes from the UH-1H
-- cockpit scripts (devices.lua, command_defs.lua, clickabledata.lua,
-- mainpanel_init.lua, ADF_ARN_83.lua), the flight manual, and two third-
-- party export scripts used as a cross-check (DCS-BIOS UH-1H.lua,
-- SRS UH1H.lua). Commands: device_commands.Button_n = 3000 + n.
--
-- How the controls are driven (each one ASSUMED - not checked in DCS):
--   * performClickableAction(cmd, v) on a TUMB element sets the switch to
--     the absolute position v (as the Mosquito T1154 range switch does).
--     On a relative LEV element (relative = true) v is added to the knob,
--     and 0.1 is one detent (DCS-BIOS sends +-0.1 per click for these).
--   * The direction of every relative knob is a starting guess only; the
--     loop learns it from the first click that moves the reading.
--   * get_frequency() is the main reading (Hz). It is rounded to 1 kHz
--     (10 Hz for the ADF), as SRS does, because it is not exact. The
--     radios update every 0.2 s (device_timer_dt), so after each click the
--     reading is watched until it has changed and then been still for
--     QUIET s, or WAIT_MAX s have passed (T1154 v0.22 method).
--     If get_frequency gives nothing, the reading is decoded from the
--     frequency drums / wheels (cockpit arguments, see each set below).
--   * is_on() (as used by SRS) tells whether a set is powered. If it can't
--     be called, the power switch argument is used instead.
--
-- ARC-134 VHF AM, device 20 (clickabledata MHZ-/KHZ-SELECTOR-PTR):
--   Button_1 3001 arg 5  power OFF/PWR, TUMB, positions 0.85 / 1.0.
--        ASSUMED - not checked in DCS: 1.0 = PWR. Which one is ON is checked with is_on(); if
--        1.0 does not switch it on, 0.85 is tried, else put back.
--   Button_4 3004 arg 7  MHz knob, relative, ASSUMED - not checked in DCS: +0.1 = +1 MHz.
--   Button_5 3005 arg 8  kHz knob, relative, guess +0.1 = +25 kHz.
--   (Button_3 3003 arg 9 is the volume, not the kHz knob; arg 5 is the
--    power ring, not the MHz knob.) Drums: args 1, 2, 3 (MHz tens, units,
--    tenths: digit / 10), arg 4 (last two kHz digits / 100).
-- ARC-51BX UHF, device 22:
--   Button_6 3006 arg 17 function OFF 0.0 / T/R 0.1 / T/R+G 0.2 / ADF 0.3
--        (SRS reads 0.2 as T/R+G). Set to T/R only if OFF.
--   Button_5 3005 arg 15 frequency mode, ASSUMED - not checked in DCS: PRESET 0.0 / MAN 0.1 /
--        GD XMIT 0.2 (SRS: 0.0 = preset). Always set to MAN for tuning.
--   Button_2 3002 arg 18 10 MHz, Button_3 3003 arg 19 1 MHz, Button_4
--        3004 arg 20 50 kHz: relative, cyclic, guess -0.1 = up one step
--        (DCS-BIOS "INC" = -0.1). Drums: arg 10 (hundreds, 0 = 2, 1 = 3),
--        args 11-14 (digit / 10).
-- ARC-131 VHF FM, device 23 (multiposition_tumb_limited, absolute):
--   Button_1 3001 arg 31 tens 0.3-0.7 (= 3-7), Button_2 3002 arg 32 units
--   0.0-0.9, Button_3 3003 arg 33 tenths 0.0-0.9, Button_4 3004 arg 34
--   hundredths 0.0 = 0 / 0.1 = 5. Button_7 3007 arg 35 mode OFF 0.0 /
--   T/R 0.1 / RETRAN 0.2 / HOME 0.3: set to T/R only if OFF.
-- ARN-82 VOR/LOC, device 25 (WHOLE-/FRACTIONAL-MHZ-SELECTOR-KNOB-PTR):
--   Button_3 3003 arg 51 power OFF 0.8 / PWR 0.9 / TEST 1.0 -> PWR.
--   Button_1 3001 arg 52 whole MHz, Button_2 3002 arg 53 fractional
--   (50 kHz): relative, guess -0.1 = up (DCS-BIOS). Button_4 = volume.
--   Drums: args 46-50 (digit / 10).
-- ARN-83 ADF, device 27 (GAIN-CONTROL-PTR, TUNE-CONTROL-PTR):
--   Button_1 3001 arg 43 mode OFF 0.0 / ADF 0.1 / ANT 0.2 / LOOP 0.3
--        (DCS-BIOS order) -> ADF.
--   Button_2 3002 arg 38 band, TUMB -1 / 0 / 1. ASSUMED - not checked in DCS: -1 = 190-400,
--        0 = 400-850, 1 = 850-1750 kHz (key list order). Checked from the
--        reading after switching; other positions tried and learnt if the
--        reading lands on another band.
--   Button_3 3003 arg 39 tune knob, relative and continuous: closed loop,
--        read and turn (T1154 method), rate learnt each turn, guess
--        +value = higher frequency. The dial (arg 45, 0-0.55) and the
--        scale tables in ADF_ARN_83.lua give a fallback reading.
-- C-1611/AIC intercom, device 21 (only the pilot's panel is clickable;
--   the copilot's is "N/F". SRS only reads it in the pilot's seat):
--   Button_8 3008 arg 30 transmit selector PVT 0.0 / INT 0.1 / 1 (FM) 0.2
--        / 2 (UHF) 0.3 / 3 (VHF AM) 0.4 / 4 0.5 (SRS uses the same values).
--   Receiver switches, 2-position TUMB, ASSUMED - not checked in DCS: 1.0 = ON (SRS: > 0.5 on):
--        Button_1 3001 arg 23 = 1 FM, Button_2 3002 arg 24 = 2 UHF,
--        Button_3 3003 arg 25 = 3 VHF AM, Button_6 3006 arg 28 = NAV.
--        (DCS-BIOS labels 1 and 3 the other way round; clickabledata,
--        the manual and SRS agree on 1 = FM, 3 = VHF AM.)
--
-- Jobs: one per set, one action per frame at most, a new request on the
-- same set replaces the running one. A set that is off is switched on
-- (config radioPowerOn = false: report it instead). On failure, a knob
-- set is tuned back to the frequency it was on, and every switch or wheel
-- the job moved is put back where it was (config radioRestore = false:
-- leave it). After a good tune the set's receiver switch on the intercom
-- panel goes ON (config radioReceiverOn = false: leave it). A job that
-- replaces one with an action still in flight waits WAIT_MAX (ADF:
-- ADF_WAIT_MAX) first; if a knob's direction keeps changing (late
-- readings) the loop waits the full WAIT_MAX after each click.
-- Config: radioPowerOn, radioRestore, radioReceiverOn, radioAdfToleranceHz,
-- radioTiming = { QUIET = .., WAIT_MAX = .., ... }, terrainsFolder.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", version = "0.03", statusOf = {} }
    local cfg = ctx.config or {}
    local floor, abs = math.floor, math.abs

    local TM = { SWITCH_SETTLE = 0.4, POWER_WAIT = 3.0, QUIET = 0.15, WAIT_MAX = 1.2, ADF_WAIT_MAX = 1.5,
                 VERIFY_S = 0.4, VERIFY_MAX = 2.0, BAND_SETTLE = 0.6, WHEEL_SETTLE = 0.3, ICS_SETTLE = 0.3 }
    if type(cfg.radioTiming) == "table" then
        for k, v in pairs(cfg.radioTiming) do if TM[k] and tonumber(v) then TM[k] = tonumber(v) end end
    end
    local POS_TOL = 0.03
    local ADF_DAMPING, ADF_MAX_DELTA, ADF_MIN_DELTA, ADF_MAX_TURNS = 0.7, 0.1, 0.0002, 60

    M.SETS = { "VHF", "UHF", "FM", "VOR", "ADF" }
    M.LABELS = { VHF = "VHF AM", UHF = "UHF", FM = "VHF FM", VOR = "VOR/LOC", ADF = "ADF" }

    ------------------------------------------------------------
    -- DCS access (every call protected)
    ------------------------------------------------------------
    local function now()
        local ok, t = pcall(ctx.now)
        return ok and tonumber(t) or 0
    end
    local function log(s) pcall(ctx.log, "HueyRadios: " .. s) end
    local function say(msg, sec)
        log(msg)
        if ctx.say then pcall(ctx.say, msg, sec or 6) end
    end
    local function device(id)
        if not ctx.getDevice then return nil end
        local ok, d = pcall(ctx.getDevice, id)
        if ok and d then return d end
        return nil
    end
    local function argument(n)
        if ctx.argument then
            local ok, v = pcall(ctx.argument, n)
            return ok and tonumber(v) or nil
        end
        local d = device(0)
        if not d then return nil end
        local ok, v = pcall(function() return d:get_argument_value(n) end)
        return ok and tonumber(v) or nil
    end
    M.argument = argument
    local function click(dev, cmd, value)
        local d = device(dev)
        if not d then log("device " .. dev .. " not available for command " .. cmd); return false end
        local ok, err = pcall(function() return d:performClickableAction(cmd, value) end)
        if not ok then log("device " .. dev .. " command " .. cmd .. " = " .. tostring(value) .. " failed: " .. tostring(err)) end
        return ok
    end
    local function near(a, b) return a ~= nil and b ~= nil and abs(a - b) < POS_TOL end
    local function digit(x) return x and (floor(x * 10 + 0.5) % 10) or nil end

    ------------------------------------------------------------
    -- ADF scale (ADF_ARN_83.lua scale_concordance, dial arg 45 0-0.55, x10 kHz)
    ------------------------------------------------------------
    local ADF_BANDS = {
        { label = "190-400 kHz",  lo = 190e3, hi = 400e3,  dialHi = 400e3,  sel = -1,
          tab = { {0.0, 190e3}, {0.026, 195e3}, {0.05, 200e3}, {0.076, 210e3}, {0.55, 400e3} } },
        { label = "400-850 kHz",  lo = 400e3, hi = 850e3,  dialHi = 850e3,  sel = 0,
          tab = { {0.0, 400e3}, {0.027, 410e3}, {0.054, 420e3}, {0.083, 425e3}, {0.111, 450e3}, {0.55, 850e3} } },
        { label = "850-1750 kHz", lo = 850e3, hi = 1750e3, dialHi = 1800e3, sel = 1,
          tab = { {0.0, 850e3}, {0.027, 875e3}, {0.056, 900e3}, {0.083, 950e3}, {0.55, 1800e3} } },
    }
    M.ADF_BANDS = ADF_BANDS
    local learned = { sign = {}, adfSel = {}, adfRate = {}, vhfPower = nil }
    M.learned = learned

    local function adfSel(i) return learned.adfSel[i] or ADF_BANDS[i].sel end
    local function adfBandFor(hz)
        if not hz then return nil end
        for i, b in ipairs(ADF_BANDS) do
            if hz >= b.lo and (hz < b.hi or (i == #ADF_BANDS and hz <= b.hi)) then return i end
        end
    end
    local function adfOnDial(i, hz)
        local b = ADF_BANDS[i]
        return hz ~= nil and hz >= b.lo * 0.995 and hz <= b.dialHi * 1.005
    end
    local function adfBandAtArg(pos)
        if not pos then return nil end
        for i = 1, #ADF_BANDS do if near(pos, adfSel(i)) then return i end end
    end
    local function interp(tab, x)
        if x <= tab[1][1] then return tab[1][2] end
        for i = 2, #tab do
            if x <= tab[i][1] then
                local a, b = tab[i - 1], tab[i]
                return a[2] + (b[2] - a[2]) * (x - a[1]) / (b[1] - a[1])
            end
        end
        return tab[#tab][2]
    end

    ------------------------------------------------------------
    -- Set definitions
    ------------------------------------------------------------
    local D = {}
    D.VHF = { id = "VHF", dev = 20, lo = 116e6, hi = 149.975e6, step = 25e3, tol = 5000, dec = 3, kind = "detent",
        round = 1000, example = "121.5", rx = { cmd = 3003, arg = 25, name = "receiver 3 (VHF AM)" }, ics = 0.4,
        switches = {
            { name = "power switch (OFF/PWR)", cmd = 3001, arg = 5, values = { 1.0, 0.85 }, power = true, byIsOn = true },
        },
        knobs = {
            { name = "MHz knob", cmd = 3004, arg = 7, step = 0.1, sign = 1, span = 34,
              part = function(h) return floor(h / 1e6 + 1e-9) end },
            { name = "kHz knob", cmd = 3005, arg = 8, step = 0.1, sign = 1, span = 40,
              part = function(h) return floor((h % 1e6) / 25e3 + 1e-6) end },
        },
        decode = function()
            local a1, a2, a3, a4 = argument(1), argument(2), argument(3), argument(4)
            if not (a1 and a2 and a3 and a4) then return nil end
            return (100 + digit(a1) * 10 + digit(a2)) * 1e6 + digit(a3) * 1e5 + (floor(a4 * 100 + 0.5) % 100) * 1e3
        end,
        onFromArgs = function()
            local p = argument(5)
            if p and learned.vhfPower then return near(p, learned.vhfPower) end
            return nil
        end }
    D.UHF = { id = "UHF", dev = 22, lo = 225e6, hi = 399.95e6, step = 50e3, tol = 5000, dec = 2, kind = "detent",
        round = 1000, example = "243 or 305.25", rx = { cmd = 3002, arg = 24, name = "receiver 2 (UHF)" }, ics = 0.3,
        switches = {
            { name = "function switch (T/R)", cmd = 3006, arg = 17, values = { 0.1 }, power = true, off = 0.0 },
            { name = "mode switch (MAN)", cmd = 3005, arg = 15, values = { 0.1 } },
        },
        knobs = {
            { name = "10 MHz knob", cmd = 3002, arg = 18, step = 0.1, sign = -1, span = 18,
              part = function(h) return floor(h / 1e7 + 1e-9) end },
            { name = "1 MHz knob", cmd = 3003, arg = 19, step = 0.1, sign = -1, span = 10,
              part = function(h) return floor(h / 1e6 + 1e-9) % 10 end },
            { name = "50 kHz knob", cmd = 3004, arg = 20, step = 0.1, sign = -1, span = 20,
              part = function(h) return floor((h % 1e6) / 50e3 + 1e-6) end },
        },
        decode = function()
            local a = { argument(10), argument(11), argument(12), argument(13), argument(14) }
            for i = 1, 5 do if not a[i] then return nil end end
            local hundreds = 2 + floor(a[1] + 0.5)
            return (hundreds * 100 + digit(a[2]) * 10 + digit(a[3])) * 1e6 + digit(a[4]) * 1e5 + digit(a[5]) * 1e4
        end,
        onFromArgs = function() local p = argument(17); if p then return p > 0.05 end end }
    D.FM = { id = "FM", dev = 23, lo = 30e6, hi = 75.95e6, step = 50e3, tol = 5000, dec = 2, kind = "wheels",
        round = 1000, example = "30.05", rx = { cmd = 3001, arg = 23, name = "receiver 1 (FM)" }, ics = 0.2,
        switches = {
            { name = "mode switch (T/R)", cmd = 3007, arg = 35, values = { 0.1 }, power = true, off = 0.0 },
        },
        wheels = {
            { name = "tens wheel", cmd = 3001, arg = 31, value = function(h) return floor(h / 1e7 + 1e-9) / 10 end },
            { name = "units wheel", cmd = 3002, arg = 32, value = function(h) return (floor(h / 1e6 + 1e-9) % 10) / 10 end },
            { name = "tenths wheel", cmd = 3003, arg = 33, value = function(h) return (floor(h / 1e5 + 1e-9) % 10) / 10 end },
            { name = "hundredths wheel", cmd = 3004, arg = 34, value = function(h) return (floor(h / 1e4 + 1e-9) % 10) >= 5 and 0.1 or 0.0 end },
        },
        decode = function()
            local a, b, c, d = argument(31), argument(32), argument(33), argument(34)
            if not (a and b and c and d) then return nil end
            return (floor(a * 10 + 0.5) * 10 + digit(b)) * 1e6 + digit(c) * 1e5 + (d > 0.05 and 5 or 0) * 1e4
        end,
        onFromArgs = function() local p = argument(35); if p then return p > 0.05 end end }
    D.VOR = { id = "VOR", dev = 25, lo = 108e6, hi = 117.95e6, step = 50e3, tol = 5000, dec = 2, kind = "detent",
        round = 1000, example = "113.9", rx = { cmd = 3006, arg = 28, name = "NAV receiver" },
        switches = {
            { name = "power switch (PWR)", cmd = 3003, arg = 51, values = { 0.9 }, power = true },
        },
        knobs = {
            { name = "whole MHz knob", cmd = 3001, arg = 52, step = 0.1, sign = -1, span = 19,
              part = function(h) return floor(h / 1e6 + 1e-9) end },
            { name = "fractional MHz knob", cmd = 3002, arg = 53, step = 0.1, sign = -1, span = 20,
              part = function(h) return floor((h % 1e6) / 50e3 + 1e-6) end },
        },
        decode = function()
            local a = { argument(46), argument(47), argument(48), argument(49), argument(50) }
            for i = 1, 5 do if not a[i] then return nil end end
            return (digit(a[1]) * 100 + digit(a[2]) * 10 + digit(a[3])) * 1e6 + digit(a[4]) * 1e5 + digit(a[5]) * 1e4
        end,
        onFromArgs = function() local p = argument(51); if p then return p > 0.85 end end }
    D.ADF = { id = "ADF", dev = 27, lo = 190e3, hi = 1750e3, step = 500, tol = tonumber(cfg.radioAdfToleranceHz) or 400,
        kind = "adf", adf = true, round = 10, moveHz = 20, example = "305 (kHz)", rx = { cmd = 3006, arg = 28, name = "NAV receiver" },
        switches = {
            { name = "mode switch (ADF)", cmd = 3001, arg = 43, values = { 0.1 }, power = true },
        },
        decode = function()
            local i, pos = adfBandAtArg(argument(38)), argument(45)
            if not (i and pos) then return nil end
            return interp(ADF_BANDS[i].tab, pos)
        end,
        onFromArgs = function() local p = argument(43); if p then return p > 0.05 end end }
    for id, def in pairs(D) do def.label = M.LABELS[id] end
    M.DEFS = D

    local ALIAS = { AM = "VHF", VHFAM = "VHF", ["ARC-134"] = "VHF", ARC134 = "VHF", ["ARC-51"] = "UHF", ARC51 = "UHF",
                    VHFFM = "FM", ["ARC-131"] = "FM", ARC131 = "FM", NAV = "VOR", LOC = "VOR", ["VOR/LOC"] = "VOR",
                    ILS = "VOR", ["ARN-82"] = "VOR", ARN82 = "VOR", ["ARN-83"] = "ADF", ARN83 = "ADF" }
    local function norm(radio)
        local s = tostring(radio or ""):upper():gsub("%s+", "")
        s = ALIAS[s] or s
        return D[s] and s or nil
    end
    M.norm = norm
    function M.label(radio) local r = norm(radio); return r and M.LABELS[r] or tostring(radio) end

    ------------------------------------------------------------
    -- Reading, formatting, parsing
    ------------------------------------------------------------
    local function fmt(def, hz)
        if not hz then return "?" end
        if def.adf then
            if hz % 1000 == 0 then return string.format("%d kHz", floor(hz / 1000)) end
            return string.format("%.1f kHz", hz / 1000)
        end
        return string.format("%." .. def.dec .. "f MHz", hz / 1e6)
    end
    function M.format(radio, hz)
        local def = D[norm(radio) or ""]
        if not def then return hz and string.format("%.3f MHz", hz / 1e6) or "?" end
        return fmt(def, tonumber(hz))
    end
    local function rangeText(def) return fmt(def, def.lo) .. " - " .. fmt(def, def.hi) end
    local function snap(def, hz) return floor(hz / def.step + 0.5) * def.step end
    local function inRange(def, hz) return hz ~= nil and hz >= def.lo - 1 and hz <= def.hi + 1 end

    local function rawFreq(def)
        local d = device(def.dev)
        if not d then return nil end
        local ok, v = pcall(function() return d:get_frequency() end)
        v = ok and tonumber(v) or nil
        if not v or v ~= v or v <= 0 then return nil end
        return v
    end
    -- Hz (rounded) and where it came from, or nil
    function M.read(radio)
        local def = D[norm(radio) or ""]
        if not def then return nil end
        local v, src = rawFreq(def), "get_frequency"
        if not v and def.decode then
            local ok, x = pcall(def.decode)
            v, src = ok and x or nil, "cockpit arguments"
        end
        if not v then return nil end
        return floor(v / def.round + 0.5) * def.round, src
    end
    function M.readDecoded(radio)
        local def = D[norm(radio) or ""]
        if not (def and def.decode) then return nil end
        local ok, v = pcall(def.decode)
        return ok and v or nil
    end
    -- true / false, or nil if it can't be told
    function M.isOn(radio)
        local def = D[norm(radio) or ""]
        if not def then return nil end
        local d = device(def.dev)
        if d then
            local ok, v = pcall(function() return d:is_on() end)
            if ok and type(v) == "boolean" then return v end
        end
        if def.onFromArgs then
            local ok, v = pcall(def.onFromArgs)
            if ok and type(v) == "boolean" then return v end
        end
        return nil
    end

    -- "121.5", "121500", "121.5 MHz", "243", "305 kHz", "0.305 MHz" ...
    -- Without a unit the number is tried as MHz, then kHz, then Hz (ADF:
    -- kHz, then MHz, then Hz) and the first that fits the set is taken.
    function M.parse(radio, text)
        local def = D[norm(radio) or ""]
        if not def then return nil, "unknown radio '" .. tostring(radio) .. "'" end
        if type(text) == "number" then text = tostring(text) end
        local s = tostring(text or ""):lower():gsub(",", "."):gsub("%s+", "")
        local num, unit = s:match("^(%d*%.?%d*)([%a/]*)$")
        local v = tonumber(num or "")
        if not v or v <= 0 then return nil, "type a frequency, e.g. " .. def.example end
        local mult
        if unit:match("^m") then mult = { 1e6 }
        elseif unit:match("^k") then mult = { 1e3 }
        elseif unit == "hz" or unit == "h" then mult = { 1 }
        elseif unit ~= "" then return nil, "unknown unit '" .. unit .. "' (use MHz or kHz)"
        elseif def.adf then mult = { 1e3, 1e6, 1 }
        else mult = { 1e6, 1e3, 1 } end
        local first
        for _, m in ipairs(mult) do
            local hz = snap(def, v * m)
            first = first or hz
            if inRange(def, hz) then return hz end
        end
        return nil, fmt(def, first) .. " is outside the " .. def.label .. " range (" .. rangeText(def) .. ")"
    end

    ------------------------------------------------------------
    -- Jobs
    ------------------------------------------------------------
    local jobs = {}        -- radio id (or "ICS") -> job
    local ORDER = { "VHF", "UHF", "FM", "VOR", "ADF", "ICS" }

    function M.busy(radio)
        if radio == nil then return next(jobs) ~= nil end
        local r = norm(radio) or tostring(radio):upper()
        return jobs[r] ~= nil
    end

    local function setStatus(radio, s)
        M.statusOf[radio] = s
        M.status = s
    end

    local function callback(job, ok, hz, msg)
        if job.cb then
            local okc, err = pcall(job.cb, ok, hz, msg)
            if not okc then log("done callback failed: " .. tostring(err)) end
        end
    end

    -- remember a switch / wheel position before the job first moves it
    local function remember(job, cmd, arg, name)
        local key = cmd .. ":" .. arg
        if job.orig.seen[key] then return end
        job.orig.seen[key] = true
        local v = argument(arg)
        if v then
            job.orig.sw[#job.orig.sw + 1] = { cmd = cmd, arg = arg, value = v, name = name }
        else
            log(job.radio .. ": " .. name .. " position not readable - can't be put back if this fails")
        end
    end

    local function restoreSwitches(job)
        if cfg.radioRestore == false then return end
        for i = #job.orig.sw, 1, -1 do
            local s = job.orig.sw[i]
            local cur = argument(s.arg)
            if not near(cur, s.value) then
                click(job.def.dev, s.cmd, s.value)
                log(string.format("%s: %s put back to %.2f (was %s)", job.radio, s.name, s.value, cur and string.format("%.2f", cur) or "?"))
            end
        end
    end

    local function finish(job, ok, hz, msg)
        if jobs[job.radio] == job then jobs[job.radio] = nil end
        job.done = true
        callback(job, ok, hz, msg)
    end

    local function finalFail(job, why)
        restoreSwitches(job)
        local hz = M.read(job.radio)
        local def = job.def
        setStatus(job.radio, def.label .. ": tuning failed" .. (hz and (", on " .. fmt(def, hz)) or ""))
        say(string.format("Copilot: couldn't tune the %s to %s - %s", def.label, fmt(def, job.want), why), 10)
        log(string.format("%s: failed after %d actions: %s", job.radio, job.steps, why))
        finish(job, false, hz, why)
    end

    local resetTune   -- forward

    local function fail(job, why)
        local def = job.def
        local hz = M.read(job.radio)
        if job.restoring then
            finalFail(job, job.failWhy .. "; couldn't put it back on " .. fmt(def, job.startHz) .. " (" .. why .. ")")
            return
        end
        if cfg.radioRestore ~= false and def.kind ~= "wheels" and job.moved and job.startHz and hz
            and abs(hz - job.startHz) > def.tol and M.isOn(job.radio) ~= false then
            log(string.format("%s: %s - tuning back to %s", job.radio, why, fmt(def, job.startHz)))
            job.restoring, job.failWhy, job.target = true, why, job.startHz
            resetTune(job, now())
            return
        end
        finalFail(job, why)
    end

    local function receiverOn(job)
        if cfg.radioReceiverOn == false or not job.def.rx then return end
        local rx = job.def.rx
        local cur = argument(rx.arg)
        if near(cur, 1.0) then return end
        click(21, rx.cmd, 1.0)
        log(string.format("%s: intercom %s ON (%d = 1.0, was %s)", job.radio, rx.name, rx.cmd, cur and string.format("%.2f", cur) or "?"))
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

    local function succeed(job, hz)
        local def = job.def
        if job.restoring then
            finalFail(job, job.failWhy .. "; put back on " .. fmt(def, hz))
            return
        end
        receiverOn(job)
        setStatus(job.radio, def.label .. " " .. fmt(def, job.want))
        say("Copilot: " .. def.label .. " tuned to " .. fmt(def, job.want) .. (job.label and (" - " .. job.label) or ""), 6)
        readBack(def.adf and "adf" or "comm", job.want, def.dec)
        log(string.format("%s: on %d Hz after %d actions (%.1f s)", job.radio, hz, job.steps, now() - job.t0))
        finish(job, true, hz, "tuned")
    end

    -- after an action: wait until the reading has changed and been still
    -- for QUIET s, or maxWait s have passed. True when done waiting.
    local function waitDone(job, hz, t, maxWait)
        local w = job.wait
        if hz and abs(hz - w.seen) >= (job.def.moveHz or 1) then
            w.seen, w.changedAt = hz, t
            w.firstAt = w.firstAt or t
        end
        if t - w.at >= maxWait then return true end
        if job.slow then return false end      -- slow mode: always the full wait
        return w.changedAt ~= nil and (t - w.changedAt) >= TM.QUIET
    end
    local function lagNote(job)
        local w = job.wait
        if w.firstAt and not job.lagLogged then
            job.lagLogged = true
            log(string.format("%s: reading lag %.2f s after an action", job.radio, w.firstAt - w.at))
        end
        return w.firstAt and string.format("moved after %.2f s", w.firstAt - w.at) or "no change"
    end

    resetTune = function(job, t)
        local def = job.def
        job.wait, job.steps0 = nil, job.steps
        if def.kind == "detent" then
            job.ks = {}
            for _, k in ipairs(def.knobs) do
                job.ks[k.name] = { sign = learned.sign[def.id .. k.cmd] or k.sign, still = 0, flipped = false, clicks = 0 }
            end
            job.phase = "knobs"
        elseif def.kind == "wheels" then
            job.wi, job.wtries, job.wsent = 1, 0, false
            job.phase = "wheels"
        else
            job.band, job.at = nil, nil
            job.phase = "adfband"
        end
    end

    local function toVerify(job, t)
        job.phase, job.until_, job.verifyAt = "verify", t + TM.VERIFY_S, t
    end

    ------------------------------------------------------------
    -- Phase: power / mode switches
    ------------------------------------------------------------
    local function switchStep(job, t)
        local def = job.def
        if job.holdUntil and t < job.holdUntil then return end    -- let the replaced job's last action show
        local sw = def.switches[job.si]
        if not sw then
            job.phase, job.readyAt = "ready", t
            return
        end
        local ss = job.ss
        if not ss then
            local cur, on = argument(sw.arg), M.isOn(job.radio)
            local need
            if sw.byIsOn then
                if on ~= nil then need = not on else need = not near(cur, sw.values[1]) end
            elseif sw.off ~= nil then
                if cur then need = near(cur, sw.off) else need = (on == false) end
            else
                need = not near(cur, sw.values[1])      -- not readable: set it anyway (absolute position)
            end
            if not need then
                log(string.format("%s: %s ok (%s%s)", job.radio, sw.name, cur and string.format("%.2f", cur) or "position not readable",
                    on == nil and "" or (on and ", set on" or ", set off")))
                job.si = job.si + 1
                return
            end
            if sw.power and cfg.radioPowerOn == false then
                finalFail(job, "the " .. def.label .. " is off (" .. sw.name .. ") - switch it on, or set radioPowerOn = true")
                return
            end
            local cands = {}
            for _, v in ipairs(sw.values) do
                if not (sw.byIsOn and near(cur, v) and #sw.values > 1) then cands[#cands + 1] = v end
            end
            remember(job, sw.cmd, sw.arg, sw.name)
            ss = { cands = cands, ci = 0, tries = 0, send = true, from = cur }
            job.ss = ss
        end
        if ss.send then
            if ss.tries == 0 then ss.ci = ss.ci + 1 end
            local v = ss.cands[ss.ci]
            if not v then
                finalFail(job, "the " .. def.label .. " doesn't come on (" .. sw.name ..
                    ") - no electrical power? (battery, generator, circuit breaker)")
                return
            end
            if not click(def.dev, sw.cmd, v) then finalFail(job, "the " .. sw.name .. " command was refused"); return end
            job.steps = job.steps + 1
            ss.tries = ss.tries + 1
            log(string.format("%s: %s %d = %.2f (was %s), try %d", job.radio, sw.name, sw.cmd, v,
                ss.from and string.format("%.2f", ss.from) or "?", ss.tries))
            ss.send, ss.at, ss.value = false, t + TM.SWITCH_SETTLE, v
            return
        end
        if t < ss.at then return end
        local pos = argument(sw.arg)
        if pos and not near(pos, ss.value) then
            if ss.tries < 2 then
                log(string.format("%s: %s at %.2f, wanted %.2f - again", job.radio, sw.name, pos, ss.value))
                ss.send = true
                return
            end
            finalFail(job, string.format("the %s didn't move (at %.2f, wanted %.2f)", sw.name, pos, ss.value))
            return
        end
        if sw.power then
            local on = M.isOn(job.radio)
            if on == false then
                if t - ss.at < TM.POWER_WAIT then return end      -- warming up
                log(string.format("%s: still off %.1f s after %s = %.2f", job.radio, TM.POWER_WAIT, sw.name, ss.value))
                ss.send, ss.tries = true, 0                         -- next candidate position
                return
            end
            if sw.byIsOn and on then learned.vhfPower = ss.value end
            log(string.format("%s: %s at %s, set %s", job.radio, sw.name, pos and string.format("%.2f", pos) or "(not readable)",
                on == nil and "on/off not readable - assumed on" or "on"))
        end
        job.ss = nil
        job.si = job.si + 1
    end

    ------------------------------------------------------------
    -- Phase: detent knobs (ARC-134, ARC-51, ARN-82)
    ------------------------------------------------------------
    local function knobStep(job, t)
        local def = job.def
        local hz = M.read(job.radio)
        if not hz then fail(job, "lost the frequency reading"); return end
        if job.wait then
            if not waitDone(job, hz, t, TM.WAIT_MAX) then return end
            local w = job.wait
            local k, ks = w.knob, job.ks[w.knob.name]
            local after = k.part(snap(def, hz))
            local d = after - w.part
            log(string.format("%s: after click %d: %s %d -> %d, reads %d Hz (%s)", job.radio, job.steps, k.name, w.part, after, hz, lagNote(job)))
            job.wait = nil
            if d == 0 then
                ks.still = ks.still + 1
                if ks.still >= 2 then
                    if ks.flipped then
                        fail(job, "the " .. k.name .. " doesn't move (end of its range, or not taking the command)")
                        return
                    end
                    ks.flipped, ks.still, ks.sign = true, 0, -ks.sign
                    log(job.radio .. ": " .. k.name .. " not moving, trying the other direction")
                end
            else
                ks.still = 0
                job.moved = true
                local dir = d > 0 and 1 or -1
                if abs(d) > k.span / 2 then dir = -dir end          -- went round the end of the dial
                if dir ~= w.dir then
                    ks.sign = -ks.sign
                    ks.flips = (ks.flips or 0) + 1
                    if ks.flips >= 2 and not job.slow then
                        job.slow = true
                        log(job.radio .. ": direction keeps changing - late readings? waiting the full time after each click")
                    end
                    log(string.format("%s: %s turns the other way (%+.1f = %s) - learnt", job.radio, k.name, w.value, dir > 0 and "up" or "down"))
                end
                learned.sign[def.id .. k.cmd] = ks.sign
            end
        end
        local sh = snap(def, hz)
        for _, k in ipairs(def.knobs) do
            local cur, want = k.part(sh), k.part(job.target)
            if cur ~= want then
                local ks = job.ks[k.name]
                ks.clicks = ks.clicks + 1
                if ks.clicks > k.span * 2 + 6 then
                    fail(job, string.format("the %s didn't reach its position after %d clicks", k.name, ks.clicks - 1))
                    return
                end
                local dir = want > cur and 1 or -1
                local v = k.step * dir * ks.sign
                if not click(def.dev, k.cmd, v) then fail(job, "the " .. k.name .. " command was refused"); return end
                job.steps = job.steps + 1
                job.wait = { at = t, seen = hz, knob = k, part = cur, dir = dir, value = v }
                log(string.format("%s: click %d: %s %d = %+.2f (%d -> %d) at %d Hz, target %d Hz%s", job.radio, job.steps, k.name,
                    k.cmd, v, cur, want, hz, job.target, job.restoring and " (putting back)" or ""))
                return
            end
        end
        toVerify(job, t)
    end

    ------------------------------------------------------------
    -- Phase: ARC-131 wheels (absolute positions)
    ------------------------------------------------------------
    local function wheelStep(job, t)
        local def = job.def
        local wh = def.wheels[job.wi]
        if not wh then toVerify(job, t); return end
        local want = wh.value(job.target)
        if job.wsent then
            if t < job.until_ then return end
            local pos = argument(wh.arg)
            if pos == nil or near(pos, want) then
                if pos == nil then log(job.radio .. ": " .. wh.name .. " position not readable - checked from the frequency at the end") end
                job.wi, job.wtries, job.wsent = job.wi + 1, 0, false
                return
            end
            if job.wtries < 2 then
                log(string.format("%s: %s at %.2f, wanted %.1f - again", job.radio, wh.name, pos, want))
                job.wsent = false
                return
            end
            fail(job, string.format("the %s doesn't move (at %.2f, wanted %.1f)", wh.name, pos, want))
            return
        end
        local pos = argument(wh.arg)
        if near(pos, want) then job.wi = job.wi + 1; return end
        remember(job, wh.cmd, wh.arg, wh.name)
        if not click(def.dev, wh.cmd, want) then fail(job, "the " .. wh.name .. " command was refused"); return end
        job.steps, job.wtries, job.wsent, job.moved = job.steps + 1, job.wtries + 1, true, true
        job.until_ = t + TM.WHEEL_SETTLE
        log(string.format("%s: %s %d = %.1f (was %s)", job.radio, wh.name, wh.cmd, want, pos and string.format("%.2f", pos) or "?"))
    end

    ------------------------------------------------------------
    -- Phase: ARN-83 band switch, then read-and-turn tuning
    ------------------------------------------------------------
    local function adfBandStep(job, t)
        local def = job.def
        local want = adfBandFor(job.target)
        local b = job.band
        if not b then
            local pos, hz = argument(38), M.read(job.radio)
            local onArg = pos ~= nil and near(pos, adfSel(want))
            local onFreq, elsewhere = adfOnDial(want, hz), false
            for i = 1, #ADF_BANDS do if i ~= want and adfOnDial(i, hz) then elsewhere = true end end
            if onFreq and (onArg or (pos == nil and not elsewhere)) then
                log(string.format("%s: band %s ok (switch %s, reads %s)", job.radio, ADF_BANDS[want].label,
                    pos and string.format("%.1f", pos) or "?", fmt(def, hz)))
                job.phase = "adftune"
                return
            end
            local order, seen = {}, {}
            local function add(v) if v and not seen[v] then seen[v] = true; order[#order + 1] = v end end
            add(adfSel(want)); add(-1); add(0); add(1)
            b = { order = order, i = 0, want = want, send = true }
            job.band = b
            remember(job, 3002, 38, "band switch")
        end
        if b.send then
            b.i = b.i + 1
            local v = b.order[b.i]
            if not v then fail(job, "the band switch didn't select " .. ADF_BANDS[want].label); return end
            if not click(def.dev, 3002, v) then fail(job, "the band switch command was refused"); return end
            job.steps = job.steps + 1
            b.send, b.at, b.value = false, t + TM.BAND_SETTLE, v
            log(string.format("%s: band switch 3002 = %d for %s", job.radio, v, ADF_BANDS[want].label))
            return
        end
        if t < b.at then return end
        local hz, pos = M.read(job.radio), argument(38)
        local good = adfOnDial(want, hz)
        if good and pos and not near(pos, b.value) then good = false end
        if good then
            if b.value ~= ADF_BANDS[want].sel then log(string.format("%s: band %s is at switch position %d - learnt", job.radio, ADF_BANDS[want].label, b.value)) end
            learned.adfSel[want] = b.value
            job.moved = true
            job.phase = "adftune"
            return
        end
        local other = adfBandFor(hz)
        log(string.format("%s: band switch %d gives %s (switch %s) - not %s", job.radio, b.value, fmt(def, hz),
            pos and string.format("%.1f", pos) or "?", ADF_BANDS[want].label))
        if other and other ~= want and hz and adfOnDial(other, hz) and not adfOnDial(want, hz) then learned.adfSel[other] = b.value end
        b.send = true
    end

    local function adfTuneStep(job, t)
        local def = job.def
        local hz = M.read(job.radio)
        if not hz then fail(job, "lost the frequency reading"); return end
        local band = adfBandFor(job.target)
        local a = job.at
        if not a then
            local b = ADF_BANDS[band]
            a = { rate = learned.adfRate[band] or ((b.dialHi - b.lo) / 0.55), still = 0, flipped = false, turns = 0 }
            job.at = a
        end
        if job.wait then
            if not waitDone(job, hz, t, TM.ADF_WAIT_MAX) then return end
            log(string.format("%s: after turn %d: %d Hz (was %d, %s), dial %s", job.radio, a.turns, hz, a.lastHz, lagNote(job),
                argument(45) and string.format("%.4f", argument(45)) or "?"))
            job.wait = nil
            local moved = hz - a.lastHz
            if abs(moved) >= def.moveHz then
                local rate = moved / a.lastDelta
                if abs(rate) > 1000 then a.rate = rate; learned.adfRate[band] = rate end
                a.still = 0
                job.moved = true
            else
                a.still = a.still + 1
                if a.still >= 3 then
                    if a.flipped then
                        fail(job, "the tuning dial stopped at " .. fmt(def, hz) .. " (end of the dial on the " .. ADF_BANDS[band].label .. " band?)")
                        return
                    end
                    a.flipped, a.still, a.rate = true, 0, -a.rate
                    log(job.radio .. ": dial not moving, trying the other direction")
                end
            end
        end
        local err = job.target - hz
        if abs(err) <= def.tol then toVerify(job, t); return end
        a.turns = a.turns + 1
        if a.turns > ADF_MAX_TURNS then fail(job, "not on frequency after " .. ADF_MAX_TURNS .. " turns (at " .. fmt(def, hz) .. ")"); return end
        local delta = (err / a.rate) * ADF_DAMPING
        if a.still > 0 then delta = delta * 2 ^ a.still end
        if delta > ADF_MAX_DELTA then delta = ADF_MAX_DELTA elseif delta < -ADF_MAX_DELTA then delta = -ADF_MAX_DELTA end
        if abs(delta) < ADF_MIN_DELTA then delta = delta < 0 and -ADF_MIN_DELTA or ADF_MIN_DELTA end
        if not click(def.dev, 3003, delta) then fail(job, "the tune knob command was refused"); return end
        job.steps = job.steps + 1
        a.lastHz, a.lastDelta = hz, delta
        job.wait = { at = t, seen = hz }
        log(string.format("%s: turn %d: 3003 = %+.4f at %d Hz (target %d, rate %.0f Hz/unit)%s", job.radio, a.turns, delta, hz,
            job.target, a.rate, job.restoring and " (putting back)" or ""))
    end

    ------------------------------------------------------------
    -- Phase: final check
    ------------------------------------------------------------
    local function verifyStep(job, t)
        if t < job.until_ then return end
        local def = job.def
        local hz, src = M.read(job.radio)
        if hz and abs(hz - job.target) <= def.tol then
            log(string.format("%s: reads %d Hz (%s), decoded %s", job.radio, hz, src, tostring(M.readDecoded(job.radio))))
            succeed(job, hz)
            return
        end
        if t - job.verifyAt < TM.VERIFY_MAX then return end
        if not job.reverified then
            job.reverified = true
            log(string.format("%s: reads %s, not %s - once more", job.radio, fmt(def, hz), fmt(def, job.target)))
            resetTune(job, t)
            return
        end
        fail(job, "the set reads " .. fmt(def, hz) .. " instead")
    end

    local function readyStep(job, t)
        local def = job.def
        local hz = M.read(job.radio)
        if not hz then
            if t - job.readyAt < TM.POWER_WAIT then return end
            fail(job, "the set gives no frequency reading")
            return
        end
        job.startHz = job.carryStart or hz
        log(string.format("%s: starting from %d Hz, target %d Hz (%s)", job.radio, hz, job.target, def.kind))
        resetTune(job, t)
    end

    local STEP = { switches = switchStep, ready = readyStep, knobs = knobStep, wheels = wheelStep,
                   adfband = adfBandStep, adftune = adfTuneStep, verify = verifyStep }

    ------------------------------------------------------------
    -- Public: tune
    ------------------------------------------------------------
    function M.tune(radio, hz, label, cb)
        local r = norm(radio)
        local def = r and D[r]
        local function refuse(msg)
            say("Copilot: " .. msg, 8)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        if not def then return refuse("unknown radio '" .. tostring(radio) .. "'") end
        local want, err
        if type(hz) == "number" then
            want = snap(def, hz)
            if not inRange(def, want) then err = fmt(def, hz) .. " is outside the " .. def.label .. " range (" .. rangeText(def) .. ")" end
        else
            want, err = M.parse(r, hz)
        end
        if err or not want then return refuse((err or "no frequency") .. " - not tuned") end
        if not device(def.dev) then return refuse("can't reach the " .. def.label .. " set (are you in the Huey?)") end
        local t = now()
        local old = jobs[r]
        local job = { radio = r, def = def, target = want, want = want, label = label, cb = cb, t0 = t,
                      phase = "switches", si = 1, steps = 0, orig = { sw = {}, seen = {} } }
        if old then
            -- the new job takes over what the old one had already moved
            job.orig, job.carryStart, job.moved = old.orig, old.startHz, old.moved
            if old.wait or old.ss or old.wsent then
                job.holdUntil = t + (def.kind == "adf" and TM.ADF_WAIT_MAX or TM.WAIT_MAX)
                log(string.format("%s: an action of the replaced job is still in flight - waiting %.1f s", r, job.holdUntil - t))
            end
            jobs[r] = nil
            old.done = true
            log(r .. ": tuning to " .. fmt(def, old.want) .. " replaced by " .. fmt(def, want))
            callback(old, false, M.read(r), "replaced by a new request")
        end
        jobs[r] = job
        setStatus(r, def.label .. ": tuning to " .. fmt(def, want) .. "...")
        say("Copilot: tuning the " .. def.label .. " to " .. fmt(def, want) .. (label and (" (" .. label .. ")") or ""), 4)
        log(string.format("%s: tune request %d Hz, reads %s, %s", r, want, tostring(M.read(r)),
            M.isOn(r) == nil and "on/off unknown" or (M.isOn(r) and "on" or "off")))
        return true
    end

    function M.stop(radio)
        local r = norm(radio) or (radio and tostring(radio):upper())
        local list = r and { r } or ORDER
        for _, k in ipairs(list) do
            local job = jobs[k]
            if job then
                jobs[k] = nil
                job.done = true
                callback(job, false, job.def and M.read(k) or nil, "stopped")
            end
        end
    end

    ------------------------------------------------------------
    -- Public: transmit selector (pilot's C-1611/AIC panel)
    ------------------------------------------------------------
    local ICS_SEL = { PVT = 0.0, INT = 0.1, FM = 0.2, UHF = 0.3, VHF = 0.4 }
    local ICS_NAME = { PVT = "PVT", INT = "INT", FM = "1 (FM)", UHF = "2 (UHF)", VHF = "3 (VHF AM)" }

    function M.setTransmit(radio, cb)
        local key = tostring(radio or ""):upper()
        local r = norm(radio) or ((key == "PVT" or key == "INT") and key or nil)
        if not r then
            say("Copilot: unknown radio '" .. tostring(radio) .. "'", 6)
            if cb then pcall(cb, false, nil, "unknown radio") end
            return false
        end
        if not device(21) then
            say("Copilot: can't reach the intercom panel (are you in the Huey?)", 6)
            if cb then pcall(cb, false, nil, "no intercom") end
            return false
        end
        local acts = {}
        if ICS_SEL[r] then
            acts[#acts + 1] = { name = "transmit selector " .. ICS_NAME[r], cmd = 3008, arg = 30, value = ICS_SEL[r] }
        end
        if D[r] and D[r].rx then
            acts[#acts + 1] = { name = D[r].rx.name .. " ON", cmd = D[r].rx.cmd, arg = D[r].rx.arg, value = 1.0 }
        end
        if jobs.ICS then callback(jobs.ICS, false, nil, "replaced by a new request") end
        local note = (r == "VOR" or r == "ADF") and (M.LABELS[r] .. " is receive only - NAV receiver on") or nil
        jobs.ICS = { radio = "ICS", target = r, acts = acts, i = 1, tries = 0, cb = cb, note = note, steps = 0 }
        return true
    end

    local function icsStep(job, t)
        local a = job.acts[job.i]
        if not a then
            local msg = job.note or ("transmitting on " .. ICS_NAME[job.target] ..
                ((D[job.target] and D[job.target].rx) and (", " .. D[job.target].rx.name .. " on") or ""))
            jobs.ICS = nil
            setStatus("ICS", "Intercom: " .. msg)
            say("Copilot: " .. msg, 5)
            callback(job, true, nil, msg)
            return
        end
        if not job.at then
            local cur = argument(a.arg)
            if near(cur, a.value) then job.i = job.i + 1; return end
            if not click(21, a.cmd, a.value) then
                jobs.ICS = nil
                say("Copilot: the intercom panel didn't take the command (" .. a.name .. ")", 6)
                callback(job, false, nil, "command refused")
                return
            end
            job.tries, job.at = job.tries + 1, t + TM.ICS_SETTLE
            log(string.format("ICS: %s (%d = %.1f, was %s), try %d", a.name, a.cmd, a.value, cur and string.format("%.2f", cur) or "?", job.tries))
            return
        end
        if t < job.at then return end
        job.at = nil
        local pos = argument(a.arg)
        if pos == nil or near(pos, a.value) then
            if pos == nil then log("ICS: " .. a.name .. " position not readable - assumed") end
            job.i, job.tries = job.i + 1, 0
            return
        end
        if job.tries < 2 then return end
        jobs.ICS = nil
        local msg = string.format("the %s didn't move (at %.2f, wanted %.1f)", a.name, pos, a.value)
        say("Copilot: " .. msg, 8)
        callback(job, false, nil, msg)
    end

    ------------------------------------------------------------
    -- Frame
    ------------------------------------------------------------
    function M.frame()
        if next(jobs) == nil then return end
        local t = now()
        for _, k in ipairs(ORDER) do
            local job = jobs[k]
            if job then
                local ok, err = pcall(function()
                    if k == "ICS" then icsStep(job, t) else STEP[job.phase](job, t) end
                end)
                if not ok then
                    log(k .. ": tuning error: " .. tostring(err))
                    if jobs[k] == job then
                        jobs[k] = nil
                        if k ~= "ICS" then pcall(restoreSwitches, job) end
                        callback(job, false, nil, "internal error: " .. tostring(err))
                    end
                end
            end
        end
    end

    ------------------------------------------------------------
    -- Airfield frequencies from Mods\terrains\<map>\Radio.lua
    -- v0.02: read by the shared Common\Radio\MapRadio.lua (as the Mosquito's
    -- R1155): terrain folder aliases, entry.lua match, the file's dofile /
    -- require lines, built-in Channel table when the map lists no frequencies.
    ------------------------------------------------------------
    local radioCache = { theatre = nil, list = nil }
    local mapRadio
    local function findMapRadio()
        if mapRadio ~= nil then return mapRadio end
        local path = ctx.mapRadioPath
        if not path then
            local src = (debug.getinfo(1, "S").source or ""):gsub("^@", "")
            local sep = src:find("\\", 1, true) and "\\" or "/"
            local dir = src
            for _ = 1, 4 do dir = dir and dir:match("^(.*)[\\/][^\\/]+$") end   -- Radio, UH-1H, Aircraft, DCSCrew
            path = dir and (dir .. sep .. "Common" .. sep .. "Radio" .. sep .. "MapRadio.lua")
        end
        local f = path and io.open(path, "rb")
        local chunk, err
        if f then chunk, err = loadstring(f:read("*a"), "@" .. path); f:close() else err = "not found" end
        local ok, make = false, err
        if chunk then ok, make = pcall(chunk) end
        if ok and type(make) == "function" then
            mapRadio = make({ log = log, lfs = ctx.lfs, installDir = ctx.installDir, getTheatre = ctx.getTheatre,
                folder = function() return cfg.terrainsFolder end })
        else
            mapRadio = false
            log("Common\\Radio\\MapRadio.lua didn't load (" .. tostring(path) .. "): " .. tostring(make))
        end
        return mapRadio
    end
    -- which Huey set a listed frequency belongs to (by frequency, not band key)
    local function classify(hz)
        if hz >= D.VHF.lo and hz <= D.VHF.hi + 1 then return "vhf" end
        if hz >= D.UHF.lo and hz <= 399.975e6 + 1 then return "uhf" end
        if hz >= D.FM.lo and hz <= D.FM.hi + 1 then return "fm" end
    end
    local function loadRadioList()
        local theatre
        if ctx.getTheatre then local ok, th = pcall(ctx.getTheatre); theatre = ok and th or nil end
        if not theatre or theatre == "" then return nil, "map name unknown" end
        if radioCache.theatre == theatre then return radioCache.list, radioCache.err end
        radioCache.theatre, radioCache.list, radioCache.err = theatre, nil, nil
        local MR = findMapRadio()
        if not MR then radioCache.err = "Common\\Radio\\MapRadio.lua missing"; return nil, radioCache.err end
        MR.reset()
        local raw, err = MR.load()
        if not raw then radioCache.err = err; return nil, err end
        local list = {}
        for id, r in pairs(raw) do
            local e = { callsign = r.callsign, builtin = r.builtin }
            for _, set in ipairs(r.sets) do
                for _, band in ipairs({ 2, 3, 1, 0 }) do           -- VHF_HI, UHF, VHF_LOW, HF
                    local hz = set[band]
                    local key = hz and classify(hz)
                    if key and not e[key] then e[key] = floor(hz + 0.5) end
                end
            end
            list[id] = e
        end
        radioCache.list = list
        return list
    end
    M.airfieldList = loadRadioList

    -- { vhf = Hz, uhf = Hz, fm = Hz, callsign = "..." } (any may be missing)
    function M.airfieldFreqs(id)
        local list, err = loadRadioList()
        local e = list and tonumber(id) and list[tonumber(id)]
        if not e then return nil, err or ("no frequencies listed for airfield " .. tostring(id)) end
        return { vhf = e.vhf, uhf = e.uhf, fm = e.fm, callsign = e.callsign }
    end

    -- bits: 1 VHF AM, 2 UHF, 4 FM tuned (and not off) within 5 kHz of the
    -- airfield's frequency; 9 = the airfield lists none of these (or isn't known)
    function M.tunedTo(id)
        local e = M.airfieldFreqs(id)
        if not e or not (e.vhf or e.uhf or e.fm) then return 9 end
        local bits = 0
        local function check(radio, hz, bit)
            if not hz then return end
            local cur = M.read(radio)
            if cur and abs(cur - hz) <= 5000 and M.isOn(radio) ~= false then bits = bits + bit end
        end
        check("VHF", e.vhf, 1)
        check("UHF", e.uhf, 2)
        check("FM", e.fm, 4)
        return bits
    end

    local AF_KEY = { VHF = "vhf", UHF = "uhf", FM = "fm" }
    function M.tuneAirfield(radio, id, name, cb)
        local r = norm(radio)
        if not r then say("Copilot: unknown radio '" .. tostring(radio) .. "'", 6); return false end
        local def = D[r]
        local e, err = M.airfieldFreqs(id)
        name = (name and name ~= "") and name or (e and e.callsign) or ("airfield " .. tostring(id))
        local function none(msg)
            say("Copilot: " .. msg, 8)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        if not e then return none("no radio frequencies found for " .. name .. (err and (" (" .. err .. ")") or "")) end
        local others = {}
        for _, k in ipairs({ "VHF", "UHF", "FM" }) do
            if k ~= r and e[AF_KEY[k]] then others[#others + 1] = M.LABELS[k] .. " " .. fmt(D[k], e[AF_KEY[k]]) end
        end
        local extra = #others > 0 and (" (" .. table.concat(others, ", ") .. ")") or ""
        local hz = AF_KEY[r] and e[AF_KEY[r]]
        if not hz then return none(name .. " has no " .. def.label .. " frequency" .. extra) end
        say("Copilot: " .. name .. " " .. def.label .. " " .. fmt(def, hz) .. extra, 8)
        return M.tune(r, hz, name, cb)
    end

    function M.missionStart()
        jobs = {}
        radioCache.theatre, radioCache.list, radioCache.err = nil, nil, nil
        M.status, M.statusOf = "", {}
    end
    function M.missionStop()
        M.stop()
        jobs = {}
        M.status, M.statusOf = "", {}
    end

    return M
end
