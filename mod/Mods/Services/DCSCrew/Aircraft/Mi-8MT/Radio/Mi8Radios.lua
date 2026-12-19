----------------------------------------------------------------
-- DCSCrew Mi8Radios.lua  v1.08
-- v1.29 (minor fix 12): spoken read-back once a crew tuning is confirmed
--   (Common\Radio\TunedVoice.lua; "Radio / ADF tuned to ..."), not for the pilot's own knob turns.
-- The copilot reads and tunes the Mi-8MTV2 radios (Hooks/GUI environment).
-- Same interface as UH-1H Radio\HueyRadios.lua v0.02 (make(ctx) -> M with
-- SETS, LABELS, norm, label, format, parse, read, readDecoded, isOn, busy,
-- tune, stop, setTransmit, frame, airfieldFreqs, tunedTo, tuneAirfield,
-- missionStart, missionStop, status, statusOf).
--   VHF   = R-863     (device 38) 100-149.975 and 220-399.975 MHz, 25 kHz
--   UHF   = alias of VHF (the R-863 is one set for both bands); not in SETS.
--           tuneAirfield("UHF", id) uses the airfield's UHF frequency.
--   FM    = R-828     (device 39) 10 preset channels, 20-59.975 MHz
--   HF    = Jadro-1A  (device 37) 2.0000-17.9999 MHz, 100 Hz
--   ADF   = ARK-9     (device 40) 150-1290 kHz, two dialers + fine tune
--   ARKUD = ARK-UD    (device 41) VHF channels 1-6, UHF 243.0 MHz
-- plus the SPU-7 intercom (device 36) for setTransmit.
-- Device ids: devices.lua counter() order (lines 10, 45-50), cross-checked
-- with dcs.log (SPU_7 36, JADRO_1A 37, R_863 38, R_828 39) and DCS-BIOS
-- Mi-8MT.lua (ARC-9 40, ARC-UD 41). ELEC_INTERFACE = 1 (circuit breakers).
-- Commands: device_commands.Button_n = 3000 + n; cb_start_cmd = Button_31
-- (command_defs.lua:638), so circuit breaker cb_start_cmd + k = 3031 + k.
--
-- Not yet tried in a live cockpit. Every value below comes from the
-- Mi-8MT cockpit scripts (clickabledata.lua = CD, Mi-8MTV-Commands-
-- default.lua = IN, devices.lua, command_defs.lua), the DCS Mi-8MTV2
-- flight manual (MAN = text line in the extracted manual), DCS-BIOS
-- Mi-8MT.lua (BIOS) and SRS Mi8.lua (SRS) as a cross-check.
--
-- How the controls are driven (each one ASSUMED - not checked in DCS):
--   * performClickableAction(cmd, v) on a TUMB / multiposition /
--     radio_wheel_arc / axis element sets the absolute position v
--     (IN value_down entries use absolute positions, e.g. IN:595-600).
--   * radio_wheel_1 elements are relative: +-0.1 is one step (CD:1018-1021,
--     IN:840-847 "Increase" = +0.1). The direction of every relative knob
--     is a starting guess; the loop learns it from the first click.
--   * get_frequency() is the main reading (Hz), as SRS uses it. If it
--     gives nothing, the reading is decoded from the cockpit arguments.
--   * is_on() tells whether a set is powered; if it can't be called, the
--     power switch / circuit breaker argument is used.
--
-- R-863, device 38 (all ASSUMED - not checked in DCS):
--   CB "Command Radio Station (R-863)" ELEC dev 1, cmd 3068 (cb+37),
--        arg 627, 1 = ON (CD:581, BIOS CB_R863).
--   Button_1 3001 arg 369 modulation AM 0 / FM 1 (IN:408-409, SRS >0.5 = FM)
--        -> AM (config radioR863Modulation = "AM" / "FM" / "keep").
--   Button_2 3002 arg 132 unit switch DIAL 0 / MEMORY 1 (IN:849-850) -> DIAL.
--   Knobs, radio_wheel_1, +0.1 = up one step (IN:840-847, CD:1018-1021):
--        Button_6 3006 arg 163 10 MHz, drum 157 = index / 100, index 0-22 =
--        10,11,12,13,14,22,...,39 (BIOS R863_FREQ1_POS);
--        Button_7 3007 arg 164 1 MHz, drum 158 = digit / 10;
--        Button_8 3008 arg 165 100 kHz, drum 159 = digit / 10;
--        Button_9 3009 arg 166 25 kHz, drum 160 = 0/0.25/0.5/0.75 (CD:1021
--        factor 2.5, BIOS bins 12.5/37.5/62.5).
--   Range MAN:3855-3856. Not in the 150-219.975 MHz gap.
-- R-828, device 39 (all ASSUMED - not checked in DCS):
--   Button_1 3001 arg 735 channel selector, TUMB, channel n = (n-1) * 0.1,
--        0-0.9 (CD:1030, BIOS step 0.1). ASSUMED absolute.
--   Button_5 3005 arg 756 power ON 1 (IN:931, CD:1035).
--   Button_6 3006 arg 757 compass switch COMM 0 / NAV 1 (IN:934-935) -> COMM.
--   Button_3 3003 arg 738 ASU tuner button (CD:1033): pressed (1 then 0)
--        after a channel change, ASSUMED needed (config radioR828Asu = false: skip).
--   The channel frequencies are set in the mission, so the module does not
--   know them: it reads each channel it visits (get_frequency) and keeps
--   the map for the mission. Range 20-59.975 MHz (MAN:4030).
-- Jadro-1A, device 37 (all ASSUMED - not checked in DCS):
--   Button_13 3013 arg 484 power ON 1 (IN:673, CD:1039).
--   Button_1 3001 arg 744 mode OFF 0 / OM 0.5 / AM 1.0 (IN:939-941,
--        CD:1055) -> AM, only if OFF.
--   Knobs, radio_wheel_1 style, +0.1 = up (IN:942-951, CD:1042-1052):
--        Button_2 3002 arg 745 1 MHz (tens drum 750), Button_3 3003 arg 746
--        100 kHz, Button_4 3004 arg 747 10 kHz, Button_5 3005 arg 748 1 kHz,
--        Button_6 3006 arg 749 100 Hz. Decode as BIOS (Mi-8MT.lua:482-500):
--        digit(750) digit(745) . digit(746..749).
--   Range MAN:3948. The knob loop uses the decoded arguments when they
--   can be read (SRS rounds get_frequency to 500 Hz); tolerance 500 Hz.
-- ARK-9, device 40 (all ASSUMED - not checked in DCS):
--   CB "Radio Compass MW (ARC-9)" ELEC dev 1, cmd 3084 (cb+53), arg 643 (CD:589).
--   Button_3 3003 arg 446 mode OFF 0 / COMP 0.1 / ANT 0.2 / LOOP 0.3
--        (CD:1230) -> COMP, only if OFF.
--   Button_11 3011 arg 469 dialer MAIN 1 / BACKUP 0 (IN:637-638): the active
--        dialer is tuned, the switch is left alone.
--   Main dialer: Button_8 3008 arg 678 100 kHz 0-0.55 step 0.05, Button_9
--        3009 arg 452 10 kHz 0-0.9 step 0.1 (radio_wheel_arc, absolute,
--        CD:1237-1238), Button_7 3007 arg 451 fine tune axis -0.2..0.4 (CD:1236).
--   Backup dialer: Button_5 3005 arg 675, Button_6 3006 arg 450, Button_4
--        3004 arg 449 (CD:1233-1235).
--   Model, ASSUMED: f = (p + 1) * 100 kHz + d * 10 kHz + v * 50 kHz for
--        100 kHz position p (0-11), 10 kHz position d (0-9), fine v
--        (MAN:4242-4247: 150-1290 kHz in 10 kHz steps, TUNE -10..+20 kHz).
--        The difference between the reading and the model is learnt each
--        step; the fine knob is then trimmed on the reading.
-- ARK-UD, device 41 (all ASSUMED - not checked in DCS):
--   CB "Radio Compass VHF (ARC-UD)" ELEC dev 1, cmd 3085 (cb+54), arg 644 (CD:590).
--   Button_1 3001 arg 456 mode OFF 0 / NARROW 0.1 / WIDE 0.2 / PULSE 0.3 /
--        RC 0.4 (IN:588-592) -> NARROW if OFF (config radioArkUdMode).
--   Button_4 3004 arg 457 channel 1-6 = 0.0-0.5 (IN:595-600, CD:1073).
--   Button_3 3003 arg 454 wave MW (VHF) 1 / DW (UHF) 0 (IN:604-605, CD:1076).
--   Fixed frequencies MAN:4370-4415: 114.166, 114.333, 114.583, 121.5,
--        123.1, 124.1 MHz; DW = 243.0 MHz (MAN:4401).
-- SPU-7, device 36 (all ASSUMED - not checked in DCS):
--   Button_3 3003 arg 550 pilot (left) source selector R-863 0 / JADRO 0.1
--        / R-828 0.2 / NF 0.3 / ARK-9 0.4 / ARK-UD 0.5 (CD:972, BIOS RADIO_SEL_L).
--   Button_11 3011 arg 842 copilot (right) selector, same values (CD:993).
--   Button_4 3004 arg 553 / Button_12 3012 arg 845 RADIO 0 / ICS 1
--        (CD:969/990, IN:982-983, SRS 553 > 0.5 = ICS).
--   CB "SPU (Intercom)" ELEC dev 1, cmd 3066 (cb+35), arg 625 (CD:579).
--   ASSUMED: the player sits left (config radioSpuSeat = "left" / "right" / "both").
--
-- Jobs: one per set, one action per frame at most, a new request on the
-- same set replaces the running one. A set that is off is switched on
-- (config radioPowerOn = false: report it instead). On failure the R-863
-- and Jadro are tuned back to the frequency they were on, and every
-- switch, channel selector or ARK-9 dial the job moved is put back where
-- it was (config radioRestore = false: leave it). A job that replaces one
-- with a click still in flight waits WAIT_MAX first; if a knob's direction
-- keeps changing (late readings) the loop waits the full WAIT_MAX per click.
-- Config: radioPowerOn, radioRestore, radioR863Modulation, radioR828Asu,
-- radioArkUdMode, radioSpuSeat, radioAdfToleranceHz, radioTiming, terrainsFolder.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", version = "1.08", statusOf = {} }
    local cfg = ctx.config or {}
    local floor, abs = math.floor, math.abs

    local TM = { SWITCH_SETTLE = 0.4, POWER_WAIT = 3.0, QUIET = 0.15, WAIT_MAX = 1.2, ADF_WAIT_MAX = 1.5,
                 VERIFY_S = 0.4, VERIFY_MAX = 2.0, CHANNEL_SETTLE = 1.0, ASU_PRESS = 0.3, ICS_SETTLE = 0.3 }
    if type(cfg.radioTiming) == "table" then
        for k, v in pairs(cfg.radioTiming) do if TM[k] and tonumber(v) then TM[k] = tonumber(v) end end
    end
    local POS_TOL = 0.03
    local ELEC, SPU = 1, 36

    M.SETS = { "VHF", "FM", "HF", "ADF", "ARKUD" }
    M.LABELS = { VHF = "R-863", UHF = "R-863", FM = "R-828", HF = "Jadro", ADF = "ARK-9", ARKUD = "ARK-UD" }

    ------------------------------------------------------------
    -- DCS access (every call protected)
    ------------------------------------------------------------
    local function now()
        local ok, t = pcall(ctx.now)
        return ok and tonumber(t) or 0
    end
    local function log(s) pcall(ctx.log, "Mi8Radios: " .. s) end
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
    local function near(a, b, tol) return a ~= nil and b ~= nil and abs(a - b) < (tol or POS_TOL) end
    local function digit(x) return x and (floor(x * 10 + 0.5) % 10) or nil end
    local function f2(v) return v and string.format("%.2f", v) or "?" end

    local learned = { sign = {}, fm = {}, arc9Off = {}, arc9Fine = nil }
    M.learned = learned

    ------------------------------------------------------------
    -- R-863 10 MHz drum (BIOS R863_FREQ1_POS)
    ------------------------------------------------------------
    local R863_TENS = { [0] = 10, 11, 12, 13, 14 }
    for i = 5, 22 do R863_TENS[i] = 17 + i end
    local function r863TensIndex(h)
        local t = floor(h / 1e7 + 1e-9)
        if t <= 14 then return t - 10 end
        return t - 17
    end

    ------------------------------------------------------------
    -- ARK-9 dialers and model
    ------------------------------------------------------------
    local ARC9_DIAL = {
        MAIN   = { name = "main", c100 = { name = "main 100 kHz knob", cmd = 3008, arg = 678, tol = 0.01 },
                   c10 = { name = "main 10 kHz knob", cmd = 3009, arg = 452, tol = 0.03 },
                   fine = { name = "main tune knob", cmd = 3007, arg = 451, tol = 0.002 } },
        BACKUP = { name = "backup", c100 = { name = "backup 100 kHz knob", cmd = 3005, arg = 675, tol = 0.01 },
                   c10 = { name = "backup 10 kHz knob", cmd = 3006, arg = 450, tol = 0.03 },
                   fine = { name = "backup tune knob", cmd = 3004, arg = 449, tol = 0.002 } },
    }
    local FINE_LO, FINE_HI, FINE_HZ = -0.2, 0.4, 50e3
    local function arc9Dialer()
        local s = argument(469)
        if s ~= nil and s < 0.5 then return "BACKUP" end
        return "MAIN"
    end
    local function arc9Model(dk)
        local dl = ARC9_DIAL[dk]
        local a, b, c = argument(dl.c100.arg), argument(dl.c10.arg), argument(dl.fine.arg)
        if not (a and b and c) then return nil end
        return (floor(a / 0.05 + 0.5) + 1) * 100e3 + digit(b) * 10e3 + c * FINE_HZ
    end
    -- dial positions for a model frequency, or nil + why
    local function arc9Solve(hz)
        local n10 = floor(hz / 10e3 + 0.5)
        local p, d = floor(n10 / 10) - 1, n10 % 10
        if p > 11 then p, d = 11, 9 end
        if p < 0 then return nil, nil, nil, "below the ARK-9 dial" end
        local v = (hz - ((p + 1) * 100e3 + d * 10e3)) / FINE_HZ
        if v < FINE_LO - 1e-9 or v > FINE_HI + 1e-9 then return nil, nil, nil, "beyond the ARK-9 tune knob" end
        return p, d, v
    end

    ------------------------------------------------------------
    -- ARK-UD channels
    ------------------------------------------------------------
    local ARKUD_CH = { 114.166e6, 114.333e6, 114.583e6, 121.5e6, 123.1e6, 124.1e6 }

    ------------------------------------------------------------
    -- Set definitions
    ------------------------------------------------------------
    local function modValue()
        local m = tostring(cfg.radioR863Modulation or "AM"):upper()
        if m == "KEEP" then return nil end
        return m == "FM" and 1.0 or 0.0
    end
    local D = {}
    D.VHF = { id = "VHF", dev = 38, lo = 100e6, hi = 399.975e6, gapLo = 149.975e6, gapHi = 220e6, step = 25e3, tol = 5000,
        dec = 3, kind = "detent", round = 1000, example = "121.5 or 251", spu = 0.0,
        switches = {
            { name = "circuit breaker R-863", dev = ELEC, cmd = 3068, arg = 627, values = { 1.0 }, power = true, off = 0.0 },
            { name = "unit switch (DIAL)", cmd = 3002, arg = 132, values = { 0.0 } },
        },
        knobs = {
            { name = "10 MHz knob", cmd = 3006, arg = 163, step = 0.1, sign = 1, span = 23, part = r863TensIndex },
            { name = "1 MHz knob", cmd = 3007, arg = 164, step = 0.1, sign = 1, span = 10,
              part = function(h) return floor(h / 1e6 + 1e-9) % 10 end },
            { name = "100 kHz knob", cmd = 3008, arg = 165, step = 0.1, sign = 1, span = 10,
              part = function(h) return floor((h % 1e6) / 1e5 + 1e-6) end },
            { name = "25 kHz knob", cmd = 3009, arg = 166, step = 0.1, sign = 1, span = 4,
              part = function(h) return floor((h % 1e5) / 25e3 + 1e-6) end },
        },
        decode = function()
            local a, b, c, d = argument(157), argument(158), argument(159), argument(160)
            if not (a and b and c and d) then return nil end
            local tens = R863_TENS[floor(a * 100 + 0.5)]
            if not tens then return nil end
            local q = floor(d * 100 / 25 + 0.5) % 4
            return (tens * 10 + digit(b)) * 1e6 + digit(c) * 1e5 + q * 25e3
        end,
        onFromArgs = function() local p = argument(627); if p then return p > 0.5 end end }
    local mv = modValue()
    if mv then
        table.insert(D.VHF.switches, { name = "modulation switch (" .. (mv > 0.5 and "FM" or "AM") .. ")", cmd = 3001, arg = 369, values = { mv } })
    end
    D.HF = { id = "HF", dev = 37, lo = 2e6, hi = 17.9999e6, step = 100, tol = 500, dec = 4, kind = "detent",
        round = 100, example = "4.25", spu = 0.1, partsFromDecode = true, waitMax = 2.0, verifyMax = 8.0,
        switches = {
            { name = "power switch", cmd = 3013, arg = 484, values = { 1.0 }, power = true, off = 0.0 },
            { name = "mode switch (AM)", cmd = 3001, arg = 744, values = { 1.0 }, power = true, off = 0.0 },
        },
        knobs = {
            { name = "1 MHz knob", cmd = 3002, arg = 745, step = 0.1, sign = 1, span = 16,
              part = function(h) return floor(h / 1e6 + 1e-9) - 2 end },
            { name = "100 kHz knob", cmd = 3003, arg = 746, step = 0.1, sign = 1, span = 10,
              part = function(h) return floor((h % 1e6) / 1e5 + 1e-6) end },
            { name = "10 kHz knob", cmd = 3004, arg = 747, step = 0.1, sign = 1, span = 10,
              part = function(h) return floor((h % 1e5) / 1e4 + 1e-6) end },
            { name = "1 kHz knob", cmd = 3005, arg = 748, step = 0.1, sign = 1, span = 10,
              part = function(h) return floor((h % 1e4) / 1e3 + 1e-6) end },
            { name = "100 Hz knob", cmd = 3006, arg = 749, step = 0.1, sign = 1, span = 10,
              part = function(h) return floor((h % 1e3) / 100 + 1e-6) end },
        },
        decode = function()
            local a = { argument(750), argument(745), argument(746), argument(747), argument(748), argument(749) }
            for i = 1, 6 do if not a[i] then return nil end end
            return (digit(a[1]) * 10 + digit(a[2])) * 1e6 + digit(a[3]) * 1e5 + digit(a[4]) * 1e4 + digit(a[5]) * 1e3 + digit(a[6]) * 100
        end,
        onFromArgs = function()
            local p, m = argument(484), argument(744)
            if p and m then return p > 0.5 and m > 0.25 end
        end }
    D.FM = { id = "FM", dev = 39, lo = 20e6, hi = 59.975e6, step = 25e3, tol = 5000, dec = 3, kind = "channel",
        round = 1000, example = "41.3 or channel 3", spu = 0.2, nch = 10, maxCode = 10, learn = true, asu = cfg.radioR828Asu ~= false,
        chSw = { name = "channel selector", cmd = 3001, arg = 735 },
        switches = {
            { name = "power switch", cmd = 3005, arg = 756, values = { 1.0 }, power = true, off = 0.0 },
            { name = "compass switch (COMM)", cmd = 3006, arg = 757, values = { 0.0 } },
        },
        options = function()
            local o = {}
            for ch = 1, 10 do o[ch] = { ch = ch, value = (ch - 1) * 0.1, hz = learned.fm[ch] } end
            return o
        end,
        current = function()
            local p = argument(735)
            if not p then return nil end
            local ch = floor(p / 0.1 + 0.5) + 1
            if ch < 1 or ch > 10 then return nil end
            return ch
        end,
        onFromArgs = function() local p = argument(756); if p then return p > 0.5 end end }
    D.FM.decode = function()
        local ch = D.FM.current()
        return ch and learned.fm[ch] or nil
    end
    local udMode = tonumber(cfg.radioArkUdMode) or 0.1
    D.ARKUD = { id = "ARKUD", dev = 41, lo = 114.166e6, hi = 243e6, step = 1000, tol = 5000, dec = 3, kind = "channel",
        round = 1000, example = "121.5 or channel 4", spu = 0.5, nch = 6, maxCode = 7, rxOnly = true,
        chSw = { name = "channel selector", cmd = 3004, arg = 457 },
        waveSw = { name = "wave switch", cmd = 3003, arg = 454 },
        switches = {
            { name = "circuit breaker ARK-UD", dev = ELEC, cmd = 3085, arg = 644, values = { 1.0 }, power = true, off = 0.0 },
            { name = "mode switch", cmd = 3001, arg = 456, values = { udMode }, power = true, off = 0.0 },
        },
        options = function()
            local o = {}
            for ch = 1, 6 do o[ch] = { ch = ch, value = (ch - 1) * 0.1, wave = 1.0, hz = ARKUD_CH[ch] } end
            o[7] = { ch = 7, wave = 0.0, hz = 243e6 }
            return o
        end,
        current = function()
            local w, p = argument(454), argument(457)
            if w ~= nil and w < 0.5 then return 7 end
            if not p then return nil end
            local ch = floor(p / 0.1 + 0.5) + 1
            if ch < 1 or ch > 6 then return nil end
            return ch
        end,
        onFromArgs = function()
            local c, m = argument(644), argument(456)
            if c and m then return c > 0.5 and m > 0.05 end
        end }
    D.ARKUD.decode = function()
        local ch = D.ARKUD.current()
        if ch == 7 then return 243e6 end
        return ch and ARKUD_CH[ch] or nil
    end
    D.ADF = { id = "ADF", dev = 40, lo = 150e3, hi = 1300e3, step = 500, tol = tonumber(cfg.radioAdfToleranceHz) or 1000,
        kind = "arc9", adf = true, rxOnly = true, round = 10, moveHz = 20, example = "305 (kHz)", spu = 0.4,
        switches = {
            { name = "circuit breaker ARK-9", dev = ELEC, cmd = 3084, arg = 643, values = { 1.0 }, power = true, off = 0.0 },
            { name = "mode switch (COMP)", cmd = 3003, arg = 446, values = { 0.1 }, power = true, off = 0.0 },
        },
        decode = function() return arc9Model(arc9Dialer()) end,
        onFromArgs = function()
            local c, m = argument(643), argument(446)
            if c and m then return c > 0.5 and m > 0.05 end
        end }
    for id, def in pairs(D) do def.label = M.LABELS[id] end
    M.DEFS = D

    local ALIAS = { UHF = "VHF", AM = "VHF", ["R-863"] = "VHF", R863 = "VHF",
                    ["R-828"] = "FM", R828 = "FM", JADRO = "HF", ["JADRO-1A"] = "HF", JADRO1A = "HF", YADRO = "HF",
                    ["ARK-9"] = "ADF", ARK9 = "ADF", ["ARC-9"] = "ADF", ARC9 = "ADF",
                    ["ARK-UD"] = "ARKUD", ["ARC-UD"] = "ARKUD", ARCUD = "ARKUD", UD = "ARKUD" }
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
    local function fmtHz(def, hz)
        if def.adf then
            if hz % 1000 == 0 then return string.format("%d kHz", floor(hz / 1000)) end
            return string.format("%.1f kHz", hz / 1000)
        end
        return string.format("%." .. def.dec .. "f MHz", hz / 1e6)
    end
    -- channel kinds: a small whole number is a channel number
    local function isChan(def, x) return def.kind == "channel" and x ~= nil and x >= 1 and x <= def.maxCode and x == floor(x) end
    local function fmt(def, x)
        if not x then return "?" end
        if isChan(def, x) then
            if def.id == "ARKUD" and x == 7 then return "243.000 MHz (DW)" end
            return "channel " .. floor(x)
        end
        return fmtHz(def, x)
    end
    function M.format(radio, hz)
        local def = D[norm(radio) or ""]
        if not def then return hz and string.format("%.3f MHz", hz / 1e6) or "?" end
        return fmt(def, tonumber(hz))
    end
    local function rangeText(def)
        if def.gapLo then return "100.000 - 149.975 or 220.000 - 399.975 MHz" end
        if def.id == "ARKUD" then return "114.166, 114.333, 114.583, 121.5, 123.1, 124.1 or 243 MHz" end
        return fmtHz(def, def.lo) .. " - " .. fmtHz(def, def.hi)
    end
    local function snap(def, hz) return floor(hz / def.step + 0.5) * def.step end
    local function inRange(def, hz)
        if hz == nil or hz < def.lo - 1 or hz > def.hi + 1 then return false end
        if def.gapLo and hz > def.gapLo + 1 and hz < def.gapHi - 1 then return false end
        if def.id == "ARKUD" then
            for _, o in ipairs(def.options()) do if abs(o.hz - hz) <= def.tol then return true end end
            return false
        end
        return true
    end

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
    function M.channel(radio)
        local def = D[norm(radio) or ""]
        if not (def and def.current) then return nil end
        local ok, ch = pcall(def.current)
        return ok and ch or nil
    end

    -- "121.5", "121500", "121.5 MHz", "251", "305 kHz", "4.25", "ch 3",
    -- "channel 3", "3" (R-828 / ARK-UD channel). Without a unit the number
    -- is tried as MHz, then kHz, then Hz (ARK-9: kHz, MHz, Hz).
    function M.parse(radio, text)
        local def = D[norm(radio) or ""]
        if not def then return nil, "unknown radio '" .. tostring(radio) .. "'" end
        if type(text) == "number" then text = tostring(text) end
        local s = tostring(text or ""):lower():gsub(",", "."):gsub("%s+", "")
        if def.kind == "channel" then
            local c = s:match("^channel(%d+)$") or s:match("^chan(%d+)$") or s:match("^ch(%d+)$") or s:match("^c(%d+)$")
                or s:match("^#(%d+)$") or s:match("^(%d)$")
            c = tonumber(c or s:match("^(10)$") or "")
            if c then
                if c >= 1 and c <= def.nch then return c end
                return nil, def.label .. " has channels 1 - " .. def.nch
            end
        end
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
        return nil, fmtHz(def, first) .. " is outside the " .. def.label .. " range (" .. rangeText(def) .. ")"
    end

    ------------------------------------------------------------
    -- Jobs
    ------------------------------------------------------------
    local jobs = {}        -- radio id (or "ICS") -> job
    local ORDER = { "VHF", "FM", "HF", "ADF", "ARKUD", "ICS" }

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

    -- remember a switch / selector / dial position before the job first moves it
    local function remember(job, dev, cmd, arg, name)
        local key = dev .. ":" .. cmd .. ":" .. arg
        if job.orig.seen[key] then return end
        job.orig.seen[key] = true
        local v = argument(arg)
        if v then
            job.orig.sw[#job.orig.sw + 1] = { dev = dev, cmd = cmd, arg = arg, value = v, name = name }
        else
            log(job.radio .. ": " .. name .. " position not readable - can't be put back if this fails")
        end
    end

    local function restoreSwitches(job)
        if cfg.radioRestore == false then return end
        for i = #job.orig.sw, 1, -1 do
            local s = job.orig.sw[i]
            local cur = argument(s.arg)
            if not near(cur, s.value, 0.001) then
                click(s.dev, s.cmd, s.value)
                log(string.format("%s: %s put back to %.3f (was %s)", job.radio, s.name, s.value, f2(cur)))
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
        setStatus(job.radio, def.label .. ": tuning failed" .. (hz and (", on " .. fmtHz(def, hz)) or ""))
        say(string.format("Copilot: couldn't tune the %s to %s - %s", def.label, fmt(def, job.want), why), 10)
        log(string.format("%s: failed after %d actions: %s", job.radio, job.steps, why))
        finish(job, false, hz, why)
    end

    local resetTune   -- forward

    local function fail(job, why)
        local def = job.def
        local hz = M.read(job.radio)
        if job.restoring then
            finalFail(job, job.failWhy .. "; couldn't put it back on " .. fmtHz(def, job.startHz) .. " (" .. why .. ")")
            return
        end
        -- knob sets: tune back; selector / dial sets go back with restoreSwitches
        if cfg.radioRestore ~= false and def.kind == "detent" and job.moved and job.startHz and hz
            and abs(hz - job.startHz) > def.tol and M.isOn(job.radio) ~= false then
            log(string.format("%s: %s - tuning back to %s", job.radio, why, fmtHz(def, job.startHz)))
            job.restoring, job.failWhy, job.target = true, why, job.startHz
            resetTune(job, now())
            return
        end
        finalFail(job, why)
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
            finalFail(job, job.failWhy .. "; put back on " .. fmtHz(def, hz))
            return
        end
        local what
        if job.ch then
            what = (def.id == "ARKUD" and job.ch == 7) and "243.000 MHz (DW)" or
                ("channel " .. job.ch .. (hz and (", " .. fmtHz(def, hz)) or ""))
        else
            what = fmtHz(def, job.want)
        end
        setStatus(job.radio, def.label .. " " .. what)
        say("Copilot: " .. def.label .. " tuned to " .. what .. (job.label and (" - " .. job.label) or ""), 6)
        -- a channel is read back as the frequency it shows (no "channel" clips)
        local sayHz = job.ch and ((def.id == "ARKUD" and job.ch == 7) and 243e6 or hz) or job.want
        readBack(def.adf and "adf" or "comm", sayHz, def.dec)
        log(string.format("%s: on %s Hz after %d actions (%.1f s)", job.radio, tostring(hz), job.steps, now() - job.t0))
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
        elseif def.kind == "channel" then
            job.cs = { tries = 0 }
            job.phase = "channel"
        else
            job.a = nil
            job.phase = "arc9"
        end
    end

    local function toVerify(job, t)
        job.phase, job.until_, job.verifyAt = "verify", t + TM.VERIFY_S, t
    end

    ------------------------------------------------------------
    -- Phase: power / mode switches (each may be on its own device)
    ------------------------------------------------------------
    local function switchStep(job, t)
        local def = job.def
        local sw = def.switches[job.si]
        if not sw then
            job.phase, job.readyAt = "ready", t
            return
        end
        local dev = sw.dev or def.dev
        if job.holdUntil and t < job.holdUntil then return end    -- let the replaced job's last action show
        local ss = job.ss
        if not ss then
            local cur, on = argument(sw.arg), M.isOn(job.radio)
            local need
            if sw.off ~= nil then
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
            remember(job, dev, sw.cmd, sw.arg, sw.name)
            ss = { tries = 0, send = true, from = cur, value = sw.values[1] }
            job.ss = ss
        end
        if ss.send then
            if not click(dev, sw.cmd, ss.value) then finalFail(job, "the " .. sw.name .. " command was refused"); return end
            job.steps = job.steps + 1
            ss.tries = ss.tries + 1
            log(string.format("%s: %s %d = %.2f (was %s), try %d", job.radio, sw.name, sw.cmd, ss.value, f2(ss.from), ss.tries))
            ss.send, ss.at = false, t + TM.SWITCH_SETTLE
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
        -- only the last power switch decides whether the set came on
        local lastPower = true
        for i = job.si + 1, #def.switches do if def.switches[i].power then lastPower = false end end
        if sw.power and lastPower then
            local on = M.isOn(job.radio)
            if on == false then
                if t - ss.at < TM.POWER_WAIT then return end      -- warming up
                finalFail(job, "the " .. def.label .. " doesn't come on (" .. sw.name ..
                    ") - no electrical power? (battery, generator, circuit breaker)")
                return
            end
            log(string.format("%s: %s at %s, set %s", job.radio, sw.name, pos and string.format("%.2f", pos) or "(not readable)",
                on == nil and "on/off not readable - assumed on" or "on"))
        end
        job.ss = nil
        job.si = job.si + 1
    end

    ------------------------------------------------------------
    -- Phase: detent knobs (R-863, Jadro)
    ------------------------------------------------------------
    local function knobRead(job)
        if job.def.partsFromDecode then
            local d = M.readDecoded(job.radio)
            if d then return d end
        end
        return M.read(job.radio)
    end
    local function knobStep(job, t)
        local def = job.def
        local hz = knobRead(job)
        if not hz then fail(job, "lost the frequency reading"); return end
        if job.wait then
            if not waitDone(job, hz, t, def.waitMax or TM.WAIT_MAX) then return end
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
    -- Phase: channel selectors (R-828, ARK-UD)
    ------------------------------------------------------------
    local function chanMove(job, t, opt)
        local def = job.def
        local cs = job.cs
        local w, p = def.waveSw and argument(def.waveSw.arg), argument(def.chSw.arg)
        local sw, value
        if opt.wave ~= nil and def.waveSw and not near(w, opt.wave) then
            sw, value = def.waveSw, opt.wave
        elseif opt.value ~= nil then
            sw, value = def.chSw, opt.value
        end
        if not sw then return false end
        remember(job, def.dev, sw.cmd, sw.arg, sw.name)
        if not click(def.dev, sw.cmd, value) then fail(job, "the " .. sw.name .. " command was refused"); return true end
        job.steps, job.moved, job.changed = job.steps + 1, true, true
        cs.tries = cs.tries + 1
        job.wait = { at = t, sw = sw, value = value, opt = opt }
        log(string.format("%s: %s %d = %.2f for %s (was %s)", job.radio, sw.name, sw.cmd, value, fmt(def, opt.ch),
            f2(sw == def.waveSw and w or p)))
        return true
    end

    local function channelStep(job, t)
        local def = job.def
        local cs = job.cs
        if job.wait then
            if t - job.wait.at < TM.CHANNEL_SETTLE then return end
            local w = job.wait
            job.wait = nil
            local pos = argument(w.sw.arg)
            if pos and not near(pos, w.value) then
                if cs.tries > 3 * (def.nch + 2) then fail(job, "the " .. w.sw.name .. " doesn't move"); return end
                log(string.format("%s: %s at %.2f, wanted %.2f - again", job.radio, w.sw.name, pos, w.value))
                return
            end
        end
        if cs.tries > 3 * (def.nch + 2) then fail(job, "too many selector moves"); return end
        local cur = def.current()
        local hz = rawFreq(def)
        hz = hz and floor(hz / def.round + 0.5) * def.round or nil
        local opts = def.options()
        if def.learn and cur and hz then
            if learned.fm[cur] ~= hz then log(string.format("%s: channel %d is %d Hz", job.radio, cur, hz)) end
            learned.fm[cur] = hz
            opts[cur].hz = hz
        end
        local opt
        if job.ch then
            opt = opts[job.ch]
        elseif cur and opts[cur].hz and abs(opts[cur].hz - job.target) <= def.tol then
            opt = opts[cur]
        else
            for _, o in ipairs(opts) do
                if o.hz and abs(o.hz - job.target) <= def.tol then opt = o; break end
            end
            if not opt and def.learn then
                if not hz then fail(job, "the set gives no frequency reading, so its channels can't be read - ask for a channel number (e.g. channel 3)"); return end
                local n = #opts
                for i = 1, n do
                    local c = ((cur or 1) - 1 + i) % n + 1
                    if not opts[c].hz then opt = opts[c]; break end
                end
                if opt then log(string.format("%s: reading channel %d", job.radio, opt.ch)) end
            end
            if not opt then
                local list = {}
                for _, o in ipairs(opts) do if o.hz then list[#list + 1] = o.ch .. " " .. fmtHz(def, o.hz) end end
                fail(job, "no channel is set to " .. fmtHz(def, job.target) .. (#list > 0 and (" (channels: " .. table.concat(list, ", ") .. ")") or ""))
                return
            end
        end
        local there = cur == opt.ch and not (opt.wave ~= nil and def.waveSw and not near(argument(def.waveSw.arg), opt.wave))
        if cur == nil and cs.sentFor == opt.ch then there = true end     -- selector not readable: trust the click
        if not there then
            cs.sentFor = opt.ch
            if chanMove(job, t, opt) then return end
            fail(job, "the channel selector doesn't reach " .. fmt(def, opt.ch))
            return
        end
        -- on the wanted channel; when probing, the next pass reads it
        if not job.ch and not (opt.hz and abs(opt.hz - job.target) <= def.tol) then
            if cur == nil then fail(job, "the channel selector position can't be read"); end
            return
        end
        job.ch = job.ch or opt.ch
        job.chHz = opt.hz
        if def.asu and job.changed then job.phase, job.asu = "asu", nil; return end
        toVerify(job, t)
    end

    local function asuStep(job, t)
        local def = job.def
        if not job.asu then
            if not click(def.dev, 3003, 1.0) then log(job.radio .. ": tuner button refused"); toVerify(job, t); return end
            job.steps = job.steps + 1
            job.asu = t
            log(job.radio .. ": tuner button 3003 pressed")
            return
        end
        if t - job.asu < TM.ASU_PRESS then return end
        click(def.dev, 3003, 0.0)
        log(job.radio .. ": tuner button 3003 released")
        toVerify(job, t)
    end

    ------------------------------------------------------------
    -- Phase: ARK-9 dials (absolute), then fine knob trim on the reading
    ------------------------------------------------------------
    local function arc9Step(job, t)
        local def = job.def
        local hz = M.read(job.radio)
        local dk = job.a and job.a.dk or arc9Dialer()
        local dl = ARC9_DIAL[dk]
        local a = job.a
        if not a then
            a = { dk = dk, tries = {}, sent = {}, sends = 0, trims = 0 }
            job.a = a
            log(string.format("%s: tuning the %s dialer", job.radio, dl.name))
        end
        if job.wait then
            if not waitDone(job, hz, t, TM.ADF_WAIT_MAX) then return end
            local w = job.wait
            log(string.format("%s: after %s = %.3f: reads %s (%s)", job.radio, w.c.name, w.value, tostring(hz), lagNote(job)))
            job.wait = nil
            local pos = argument(w.c.arg)
            if pos and abs(pos - w.value) > w.c.tol then
                a.tries[w.c.name] = (a.tries[w.c.name] or 0) + 1
                if a.tries[w.c.name] >= 3 then fail(job, string.format("the %s doesn't move (at %.3f, wanted %.3f)", w.c.name, pos, w.value)); return end
            else
                a.tries[w.c.name] = 0
            end
            if w.trim and hz and a.lastHz and abs(hz - a.lastHz) >= def.moveHz and abs(w.value - a.lastV) > 1e-6 then
                local scale = (hz - a.lastHz) / (w.value - a.lastV)
                if scale > 1000 and scale < 1e6 then learned.arc9Fine = scale end
            end
        end
        if hz and abs(hz - job.target) <= def.tol then toVerify(job, t); return end
        local function send(c, v, trim)
            remember(job, def.dev, c.cmd, c.arg, c.name)
            if not click(def.dev, c.cmd, v) then fail(job, "the " .. c.name .. " command was refused"); return end
            job.steps, job.moved = job.steps + 1, true
            job.wait = { at = t, seen = hz or 0, c = c, value = v, trim = trim }
            log(string.format("%s: %s %d = %.3f (target %d Hz)%s", job.radio, c.name, c.cmd, v, job.target,
                trim and " (trim)" or ""))
        end
        if not a.trimming then
            local m = arc9Model(dk)
            local off = learned.arc9Off[dk] or 0
            if hz and m then
                off = hz - m
                if abs(off) > 60e3 then log(string.format("%s: reading %d Hz is %d Hz off the dial model - ignored", job.radio, hz, off)); off = 0
                else learned.arc9Off[dk] = off end
            end
            local p, d, v, why = arc9Solve(job.target - off)
            if not p then fail(job, fmtHz(def, job.target) .. " is " .. why); return end
            local want = { { dl.c100, p * 0.05 }, { dl.c10, d * 0.1 }, { dl.fine, v } }
            for _, it in ipairs(want) do
                local c, wv = it[1], it[2]
                local cur = argument(c.arg)
                local key = c.name .. string.format("%.4f", wv)
                if ((cur == nil and not a.sent[key]) or (cur ~= nil and abs(cur - wv) > c.tol)) and a.sends < 15 then
                    a.sent[key], a.sends = true, a.sends + 1
                    send(c, wv)
                    return
                end
            end
            if not hz then toVerify(job, t); return end    -- positions are all there is to go by
            a.trimming = true
            log(string.format("%s: dials set, reads %d Hz - trimming the tune knob", job.radio, hz))
        end
        -- trim: secant on the fine knob
        if not hz then fail(job, "lost the frequency reading"); return end
        a.trims = a.trims + 1
        if a.trims > 12 then fail(job, "not on frequency after 12 trims (at " .. fmtHz(def, hz) .. ")"); return end
        local cur = argument(dl.fine.arg) or a.lastV or 0
        local scale = learned.arc9Fine or FINE_HZ
        local nv = cur + (job.target - hz) / scale
        if nv < FINE_LO then nv = FINE_LO elseif nv > FINE_HI then nv = FINE_HI end
        if abs(nv - cur) < 1e-4 then
            fail(job, "the tune knob is at its end (reads " .. fmtHz(def, hz) .. ")")
            return
        end
        a.lastHz, a.lastV = hz, cur
        send(dl.fine, nv, true)
    end

    ------------------------------------------------------------
    -- Phase: final check
    ------------------------------------------------------------
    local function verifyStep(job, t)
        if t < job.until_ then return end
        local def = job.def
        local hz, src = M.read(job.radio)
        if def.kind == "channel" then
            local raw = rawFreq(def)
            local okPos = def.current() == job.ch or def.current() == nil
            if okPos and (job.target == nil or raw == nil or abs(hz - job.target) <= def.tol)
                and (job.chHz == nil or raw == nil or abs(hz - job.chHz) <= def.tol) then
                log(string.format("%s: on %s, reads %s (%s)", job.radio, fmt(def, job.ch), tostring(hz), raw and src or "positions only"))
                succeed(job, hz or job.chHz)
                return
            end
        elseif hz and abs(hz - job.target) <= def.tol then
            log(string.format("%s: reads %d Hz (%s), decoded %s", job.radio, hz, src, tostring(M.readDecoded(job.radio))))
            succeed(job, hz)
            return
        end
        if t - job.verifyAt < (def.verifyMax or TM.VERIFY_MAX) then return end
        if not job.reverified then
            job.reverified = true
            log(string.format("%s: reads %s, not %s - once more", job.radio, tostring(hz), fmt(def, job.want)))
            resetTune(job, t)
            return
        end
        fail(job, "the set reads " .. (hz and fmtHz(def, hz) or "nothing") .. " instead")
    end

    local function readyStep(job, t)
        local def = job.def
        if M.isOn(job.radio) == false then
            if t - job.readyAt < TM.POWER_WAIT then return end
            finalFail(job, "the " .. def.label .. " is off - no electrical power? (battery, generator, circuit breaker)")
            return
        end
        local hz = (def.partsFromDecode and M.readDecoded(job.radio)) or M.read(job.radio)
        if not hz and def.kind ~= "channel" then
            if t - job.readyAt < TM.POWER_WAIT then return end
            fail(job, "the set gives no frequency reading")
            return
        end
        if def.kind == "channel" and not hz and def.learn and not job.ch and t - job.readyAt < TM.POWER_WAIT then return end
        job.startHz = job.carryStart or hz
        log(string.format("%s: starting from %s Hz, target %s (%s)", job.radio, tostring(hz), fmt(def, job.want), def.kind))
        resetTune(job, t)
    end

    local STEP = { switches = switchStep, ready = readyStep, knobs = knobStep, channel = channelStep,
                   asu = asuStep, arc9 = arc9Step, verify = verifyStep }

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
            if isChan(def, hz) then
                want = hz
                if hz > def.nch and not (def.id == "ARKUD" and hz == 7) then err = def.label .. " has channels 1 - " .. def.nch end
            else
                want = snap(def, hz)
                if not inRange(def, want) then err = fmtHz(def, hz) .. " is outside the " .. def.label .. " range (" .. rangeText(def) .. ")" end
            end
        else
            want, err = M.parse(r, hz)
        end
        if err or not want then return refuse((err or "no frequency") .. " - not tuned") end
        if not device(def.dev) then return refuse("can't reach the " .. def.label .. " (are you in the Mi-8?)") end
        local t = now()
        local old = jobs[r]
        local job = { radio = r, def = def, want = want, label = label, cb = cb, t0 = t,
                      phase = "switches", si = 1, steps = 0, orig = { sw = {}, seen = {} } }
        if isChan(def, want) then job.ch = want else job.target = want end
        if def.id == "ARKUD" and job.target then
            for _, o in ipairs(def.options()) do if abs(o.hz - job.target) <= def.tol then job.ch, job.target = o.ch, o.hz end end
        end
        if old then
            -- the new job takes over what the old one had already moved
            job.orig, job.carryStart, job.moved = old.orig, old.startHz, old.moved
            if old.wait then job.holdUntil = t + (def.waitMax or TM.WAIT_MAX) end
            jobs[r] = nil
            old.done = true
            log(r .. ": tuning to " .. fmt(def, old.want) .. " replaced by " .. fmt(def, want))
            callback(old, false, M.read(r), "replaced by a new request")
        end
        jobs[r] = job
        setStatus(r, def.label .. ": tuning to " .. fmt(def, want) .. "...")
        say("Copilot: tuning the " .. def.label .. " to " .. fmt(def, want) .. (label and (" (" .. label .. ")") or ""), 4)
        log(string.format("%s: tune request %s, reads %s, %s", r, fmt(def, want), tostring(M.read(r)),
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
    -- Public: SPU-7 source selector
    ------------------------------------------------------------
    local SEATS = {
        left  = { sel = { cmd = 3003, arg = 550 }, mode = { cmd = 3004, arg = 553 }, name = "left" },
        right = { sel = { cmd = 3011, arg = 842 }, mode = { cmd = 3012, arg = 845 }, name = "right" },
    }
    local function seats()
        local s = tostring(cfg.radioSpuSeat or "left"):lower()
        if s == "both" then return { SEATS.left, SEATS.right } end
        if s == "right" or s == "copilot" then return { SEATS.right } end
        return { SEATS.left }
    end

    function M.setTransmit(radio, cb)
        local key = tostring(radio or ""):upper()
        local r = norm(radio) or ((key == "ICS" or key == "INT" or key == "PVT") and "ICS" or nil)
        if not r then
            say("Copilot: unknown radio '" .. tostring(radio) .. "'", 6)
            if cb then pcall(cb, false, nil, "unknown radio") end
            return false
        end
        if not device(SPU) then
            say("Copilot: can't reach the SPU-7 intercom (are you in the Mi-8?)", 6)
            if cb then pcall(cb, false, nil, "no intercom") end
            return false
        end
        local acts = { { name = "SPU circuit breaker", dev = ELEC, cmd = 3066, arg = 625, value = 1.0 } }
        for _, s in ipairs(seats()) do
            if r == "ICS" then
                acts[#acts + 1] = { name = s.name .. " RADIO/ICS switch (ICS)", dev = SPU, cmd = s.mode.cmd, arg = s.mode.arg, value = 1.0 }
            else
                acts[#acts + 1] = { name = s.name .. " source selector (" .. D[r].label .. ")", dev = SPU, cmd = s.sel.cmd, arg = s.sel.arg, value = D[r].spu }
                acts[#acts + 1] = { name = s.name .. " RADIO/ICS switch (RADIO)", dev = SPU, cmd = s.mode.cmd, arg = s.mode.arg, value = 0.0 }
            end
        end
        if jobs.ICS then callback(jobs.ICS, false, nil, "replaced by a new request") end
        local msg
        if r == "ICS" then msg = "intercom only (ICS)"
        elseif D[r].rxOnly then msg = "listening on the " .. D[r].label .. " (receive only)"
        else msg = "transmitting on the " .. D[r].label end
        jobs.ICS = { radio = "ICS", target = r, acts = acts, i = 1, tries = 0, cb = cb, msg = msg, steps = 0 }
        return true
    end

    local function icsStep(job, t)
        local a = job.acts[job.i]
        if not a then
            jobs.ICS = nil
            setStatus("ICS", "SPU-7: " .. job.msg)
            say("Copilot: " .. job.msg, 5)
            callback(job, true, nil, job.msg)
            return
        end
        if not job.at then
            local cur = argument(a.arg)
            if near(cur, a.value) then job.i = job.i + 1; return end
            if not click(a.dev, a.cmd, a.value) then
                jobs.ICS = nil
                say("Copilot: the SPU-7 didn't take the command (" .. a.name .. ")", 6)
                callback(job, false, nil, "command refused")
                return
            end
            job.tries, job.at = job.tries + 1, t + TM.ICS_SETTLE
            log(string.format("ICS: %s (%d = %.1f, was %s), try %d", a.name, a.cmd, a.value, f2(cur), job.tries))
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
    -- Airfield frequencies from Mods\terrains\<map>\Radio.lua, read by the
    -- shared Common\Radio\MapRadio.lua (as the UH-1H and Mosquito do).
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
            for _ = 1, 4 do dir = dir and dir:match("^(.*)[\\/][^\\/]+$") end   -- Radio, Mi-8MT, Aircraft, DCSCrew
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
    -- which Mi-8 use a listed frequency has (by frequency, not band key)
    local function classify(hz)
        if hz >= 100e6 and hz <= 149.975e6 + 1 then return "vhf" end
        if hz >= 220e6 and hz <= 399.975e6 + 1 then return "uhf" end
        if hz >= D.FM.lo and hz <= D.FM.hi + 1 then return "fm" end
        if hz >= D.HF.lo and hz <= D.HF.hi + 1 then return "hf" end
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

    -- { vhf = Hz, uhf = Hz, fm = Hz, hf = Hz, callsign = "..." } (any may be missing)
    function M.airfieldFreqs(id)
        local list, err = loadRadioList()
        local e = list and tonumber(id) and list[tonumber(id)]
        if not e then return nil, err or ("no frequencies listed for airfield " .. tostring(id)) end
        return { vhf = e.vhf, uhf = e.uhf, fm = e.fm, hf = e.hf, callsign = e.callsign }
    end

    -- bits: 1 R-863 on the VHF frequency, 2 R-863 on the UHF frequency,
    -- 4 R-828 on the FM frequency (each within 5 kHz and not off);
    -- 9 = the airfield lists none of these (or isn't known)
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
        check("VHF", e.uhf, 2)
        check("FM", e.fm, 4)
        return bits
    end

    local AF = { VHF = { "vhf", "VHF", "VHF" }, UHF = { "uhf", "UHF", "VHF" }, FM = { "fm", "FM", "FM" }, HF = { "hf", "HF", "HF" } }
    function M.tuneAirfield(radio, id, name, cb)
        local r = norm(radio)
        if not r then say("Copilot: unknown radio '" .. tostring(radio) .. "'", 6); return false end
        local key = tostring(radio):upper():gsub("%s+", "")
        if key ~= "UHF" then key = r end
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
        for _, k in ipairs({ "VHF", "UHF", "FM", "HF" }) do
            if k ~= key and e[AF[k][1]] then others[#others + 1] = AF[k][2] .. " " .. fmtHz(D[AF[k][3]], e[AF[k][1]]) end
        end
        local extra = #others > 0 and (" (" .. table.concat(others, ", ") .. ")") or ""
        local hz = AF[key] and e[AF[key][1]]
        local band = AF[key] and AF[key][2] or def.label
        if not hz then return none(name .. " has no " .. band .. " frequency for the " .. def.label .. extra) end
        say("Copilot: " .. name .. " " .. band .. " " .. fmtHz(def, hz) .. extra, 8)
        return M.tune(r, hz, name, cb)
    end

    function M.missionStart()
        jobs = {}
        radioCache.theatre, radioCache.list, radioCache.err = nil, nil, nil
        learned.fm, learned.arc9Off = {}, {}
        M.status, M.statusOf = "", {}
    end
    function M.missionStop()
        M.stop()
        jobs = {}
        M.status, M.statusOf = "", {}
    end

    return M
end
