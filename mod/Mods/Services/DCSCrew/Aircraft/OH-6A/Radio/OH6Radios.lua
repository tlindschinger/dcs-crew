----------------------------------------------------------------
-- DCSCrew OH6Radios.lua  v1.10
-- v1.29 (minor fix 12): spoken read-back once a crew tuning is confirmed
--   (Common\Radio\TunedVoice.lua; "Radio / ADF tuned to ..."), not for the pilot's own knob turns.
-- The copilot reads and tunes the OH-6A Cayuse (community mod) radios
-- (Hooks/GUI environment). Same interface as UH-1H Radio\HueyRadios.lua
-- v0.02 and Mi-8MT Radio\Mi8Radios.lua (make(ctx) -> M with SETS, LABELS,
-- norm, label, format, parse, read, readDecoded, isOn, channel, busy, tune,
-- stop, setTransmit, frame, airfieldFreqs, tunedTo, tuneAirfield,
-- missionStart, missionStop, status, statusOf).
--   UHF = AN/ARC-51 (clicks to AN_ARC_51, reading from COM1)
--         225.00-399.95 MHz, 50 kHz, preset channels 1-20
--   FM  = AN/ARC-54 (clicks to AN_ARC_54, reading from COM2)
--         30.00-69.95 MHz, 50 kHz
--   ADF = AN/ARC-83 (AN_ARC_83, Lua device, read from cockpit arguments)
--         190-1799 kHz in three bands
-- plus the pilot intercom selector (INTERCOM_INTERFACE) for setTransmit.
-- There is no VHF AM set: "VHF" is refused.
--
-- Device ids: always read from ctx.devices.<devices.lua name> (the
-- profile's single table). v1.35: the profile fills it from the installed
-- mod's own devices.lua (Radio\OH6ModDefs.lua), and command numbers come
-- from its command_defs.lua (ctx.commands / ctx.keys) by name. The defaults
-- below are only used when a name is missing: the mod of Toni's dcs.log of
-- 16 Dec 2026 (COM1 13, COM2 14, AN_ARC_51 15, AN_ARC_54 16, AN_ARC_83 17,
-- INTERCOM 18, INTERCOM_INTERFACE 19). His log of 25 Nov 2026 had an older
-- mod with each of them one higher (COM1 14 ... INTERCOM_INTERFACE 20); with
-- those ids v1.34 sent the ADF commands to the INTERCOM device (function
-- switch and band "didn't move") and the UHF ones to the FM set.
-- Commands: command_defs.lua:165 count = 3200, device_commands counter():
--   intercom_knob2select 3216, anarc54_tune1 3231, anarc54_tune2 3232,
--   anarc54_mode 3235, anarc51_channel 3236, anarc51_selector2 3239,
--   anarc51_selector1 3240, anarc51_tune1 3241, anarc51_tune2 3242,
--   anarc51_tune3 3243, anarc83_power 3246, anarc83_band 3248,
--   anarc83_tune 3249 (command_defs.lua:166-219).
--
-- Not yet tried in a live cockpit. Sources: the mod's Lua avionics
-- (anarc_51.lua, anarc_54.lua, anarc_83.lua, Intercom_Interface.lua,
-- uhf_radio.lua, fm_radio.lua), clickabledata.lua (CD), mainpanel_init.lua
-- (MP), Electric_System.lua (ES) and the DCS OH-6A manual (MAN = page).
--
-- How the controls are driven (each ASSUMED - not checked in DCS):
--   * The radios are Lua devices: GetDevice(id):performClickableAction(cmd,
--     v) runs the device's SetCommand(cmd, v), as the devices themselves do
--     for their key bindings (e.g. anarc_51.lua:145, anarc_54.lua:156).
--   * v1.35, ARC-83 only: each control has a list of ways, tried in turn
--     until the reading (args 64 / 317 / 318) shows it moved, and the one
--     that worked is logged ("... follows the SetCommand") and tried first
--     next time: function switch keyboard command (Keys.anarc_83_mode_up /
--     down via LoSetCommand, then SetCommand so the device is on), then
--     SetCommand + click (if the knob still doesn't show ADF the set is taken
--     as on); band keyboard command, SetCommand (then a click so the knob
--     matches), click; tune SetCommand (adds exactly v), click, keyboard
--     (+-0.025 steps, coarse). A tune step that moves the wrong way or too
--     little is not learnt as a scale - the next way is tried.
--   * COM1 / COM2 are the communicators the Lua radios set with
--     set_frequency (anarc_51.lua:271, anarc_54.lua:71); get_frequency() on
--     them is the main reading (Hz). If it gives nothing, the reading is
--     decoded from the cockpit arguments.
--   * Power is switched by the cefmRadio DLL (anarc_51.lua:214-218), so
--     is_on() of COM1 / COM2 is not used; on / off comes from the function
--     switches plus DC power: the cockpit parameter DC_POWER_AVAIL when
--     list_cockpit_params() can be called, otherwise the battery switch
--     (ES arg 367, OFF = 0, BATT = -1 at hot start, ES:73) or the
--     generator switch (arg 365, 1 = ON, ES:75).
--
-- AN/ARC-51 UHF (all ASSUMED - not checked in DCS):
--   anarc51_selector1 3240 arg 56 function OFF 0 / T/R 0.333 / T/R+G 0.667
--        / ADF 1.0 (CD:129-130, 4 positions step 1/3); powered only for
--        0.2 < v < 0.7 (anarc_51.lua:208-212) -> T/R+G 0.6666 as at hot
--        start (anarc_51.lua:124), config radioUhfGuard = false: T/R 0.3333.
--   anarc51_selector2 3239 arg 55 MANUAL 0 / PRESET 1 (anarc_51.lua:232-239).
--   anarc51_tune1 3241 arg 58 10 MHz: tens = round(22 + v * 18), 18
--        positions step 1/18 (anarc_51.lua:137-139, CD:132-133).
--   anarc51_tune2 3242 arg 59 1 MHz: round(v * 10), step 0.1 (anarc_51.lua:155-157).
--   anarc51_tune3 3243 arg 60 50 kHz: round(v * 20) / 20 MHz, step 0.05
--        (anarc_51.lua:173-175, CD:136-137).
--   f = 10 * tens + MHz + tune3 (anarc_51.lua:265); all absolute.
--   anarc51_channel 3236 arg 337 preset channel n = (n - 1) / 19
--        (anarc_51.lua:247-250, CD:121-122). Preset frequencies come from
--        the mission (anarc_51.lua:64-79); the module only learns them by
--        reading COM1 on a channel. A channel with no preset may raise a
--        Lua error inside the radio (anarc_51.lua:268, 271).
--   Range 225.00-399.95 MHz (MAN p.31, uhf_radio.lua:63).
-- AN/ARC-54 FM (all ASSUMED - not checked in DCS):
--   anarc54_mode 3235 arg 52 OFF 0 / T/R(PTT) 0.33 / RETRAN 0.66 / HOME
--        0.99 (CD:117-118); powered for 0.2 <= v < 0.5 (anarc_54.lua:181-189)
--        -> 0.33 as at hot start (anarc_54.lua:118).
--   anarc54_tune1 3231 arg 53 relative: v > 0 = +1 MHz, else -1 MHz, held at
--        30..69 (anarc_54.lua:145-153); click +-0.1 as the key binding.
--   anarc54_tune2 3232 arg 54 relative: v > 0 = +50 kHz, else -50 kHz,
--        wrapping 00..95 (anarc_54.lua:163-171); click +-0.05.
--   The direction of both knobs is still learnt from the first click.
--   Frequency drums: args 328-331 = digit / 9.1 (anarc_54.lua:56-67,
--        MP:277-299), decoded as the fallback reading.
--   Range 30.00-69.95 MHz (MAN p.30, anarc_54.lua:151-170).
-- AN/ARC-83 ADF (all ASSUMED - not checked in DCS):
--   The manual calls it "not functional" (MAN p.8 item 20), but
--   anarc_83.lua:142-178 homes on the tuned frequency (GetBearingADF) and
--   drives the bearing needle (ID_1351_ADF / ADF2, MP:467-477).
--   v1.12: Toni (25 Nov 2026) reports that the needle "tries to home
--   but doesn't act correctly" - the mod's own homing, not this module. The
--   tuning stays; the ADF status line says "(homing unreliable in the mod)".
--   anarc83_power 3246 arg 64 OFF 0 / ADF 0.33 / ANT 0.66 / LOOP 0.99
--        (CD:146-147); working only for 0.2 < v < 0.4 (anarc_83.lua:103-109)
--        -> 0.33.
--   anarc83_band 3248 arg 66 band = v * 2: 0 = 190-400, 1 = 400-850,
--        2 = 850-1800 kHz (anarc_83.lua:41-48, 111-112, CD:152-153).
--   anarc83_tune 3249 relative: the tune parameter p += v, held at 0..1
--        (anarc_83.lua:113-117); f = band low + (band high - band low) * p.
--   Reading: arg 317 = band - 1 and arg 318 = p, set every 0.2 s
--        (anarc_83.lua:175-176, MP:304-314). The tune click is sized from
--        the difference; a different scale is learnt from the result.
--   Range 190-1799 kHz (anarc_83.lua:12-13). Receive only.
-- Pilot intercom C-1611D/AIC (all ASSUMED - not checked in DCS):
--   intercom_knob2select 3216 arg 347 on INTERCOM_INTERFACE, 6 positions
--        v = 0.165 + k * 0.167 (CD:48-49). Position k = round((v - 0.165) /
--        0.835 * 5): 2 = FM radio (COM2), 3 = UHF radio (COM1)
--        (Intercom_Interface.lua:172-182, MAN p.17: 1 FM, 2 UHF). INT is
--        taken as k = 1 (0.332); the radio itself ignores it. Knob 1 (the
--        copilot's) is not functional (MAN p.16).
--
-- Jobs: one per set, one action per frame at most, a new request on the
-- same set replaces the running one. A set that is off is switched on
-- (config radioPowerOn = false: report it instead). On failure the ARC-54
-- is tuned back to the frequency it was on, and every switch, dial or
-- selector the job moved is put back where it was, the ARC-83 tune
-- setting too (config radioRestore = false: leave it). A job that
-- replaces one with an action still in flight waits WAIT_MAX first; if a
-- knob's direction keeps changing (late readings) the loop waits the full
-- WAIT_MAX after each click.
-- Config: radioPowerOn, radioRestore, radioUhfGuard, radioAdfToleranceHz,
-- radioTiming, terrainsFolder.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", version = "1.10", statusOf = {} }
    local cfg = ctx.config or {}
    local floor, abs = math.floor, math.abs

    local TM = { SWITCH_SETTLE = 0.4, POWER_WAIT = 3.0, QUIET = 0.15, WAIT_MAX = 1.2, ADF_WAIT_MAX = 1.0,
                 DIAL_SETTLE = 0.3, VERIFY_S = 0.4, VERIFY_MAX = 2.0, ICS_SETTLE = 0.3 }
    if type(cfg.radioTiming) == "table" then
        for k, v in pairs(cfg.radioTiming) do if TM[k] and tonumber(v) then TM[k] = tonumber(v) end end
    end
    local POS_TOL = 0.03

    M.SETS = { "UHF", "FM", "ADF" }
    M.LABELS = { UHF = "UHF", FM = "FM", ADF = "ADF" }

    ------------------------------------------------------------
    -- Device ids (ctx.devices first, devices.lua counter values as fallback)
    ------------------------------------------------------------
    -- v1.35: the mod of Toni's dcs.log of 16 Dec 2026 (one lower than 25 Nov)
    local DEFAULT_DEV = { COM1 = 13, COM2 = 14, AN_ARC_51 = 15, AN_ARC_54 = 16,
                          AN_ARC_83 = 17, INTERCOM = 18, INTERCOM_INTERFACE = 19 }
    local function devId(name)
        local t = ctx.devices
        local v = type(t) == "table" and tonumber(t[name]) or nil
        return v or DEFAULT_DEV[name]
    end
    M.devId = devId
    -- v1.35: command numbers by their command_defs.lua names (ctx.commands /
    -- ctx.keys = the installed mod's tables, read by Radio\OH6ModDefs.lua);
    -- these defaults are the counter() values of the mod's command_defs.lua
    -- (device_commands from 3200, Keys from 10000).
    local CMD_DEFAULT = { intercom_knob2select = 3216, anarc54_tune1 = 3231, anarc54_tune2 = 3232, anarc54_mode = 3235,
        anarc51_channel = 3236, anarc51_selector2 = 3239, anarc51_selector1 = 3240, anarc51_tune1 = 3241,
        anarc51_tune2 = 3242, anarc51_tune3 = 3243, anarc83_power = 3246, anarc83_band = 3248, anarc83_tune = 3249 }
    local KEY_DEFAULT = { anarc_83_mode_up = 10110, anarc_83_mode_down = 10111, anarc_83_band_up = 10112,
        anarc_83_band_down = 10113, anarc_83_tune_up = 10114, anarc_83_tune_down = 10115 }
    local function cmdOf(name)
        local t = ctx.commands
        return (type(t) == "table" and tonumber(t[name])) or CMD_DEFAULT[name]
    end
    local function keyOf(name)
        local t = ctx.keys
        return (type(t) == "table" and tonumber(t[name])) or KEY_DEFAULT[name]
    end
    M.cmdOf, M.keyOf = cmdOf, keyOf

    ------------------------------------------------------------
    -- DCS access (every call protected)
    ------------------------------------------------------------
    local function now()
        local ok, t = pcall(ctx.now)
        return ok and tonumber(t) or 0
    end
    local function log(s) pcall(ctx.log, "OH6Radios: " .. s) end
    local function say(msg, sec)
        log(msg)
        if ctx.say then pcall(ctx.say, msg, sec or 6) end
    end
    local function device(name)
        if not ctx.getDevice then return nil end
        local id = devId(name)
        if not id then return nil end
        local ok, d = pcall(ctx.getDevice, id)
        if ok and d then return d end
        return nil
    end
    local function argument(n)
        if ctx.argument then
            local ok, v = pcall(ctx.argument, n)
            return ok and tonumber(v) or nil
        end
        local ok0, d = pcall(ctx.getDevice, 0)
        if not (ok0 and d) then return nil end
        local ok, v = pcall(function() return d:get_argument_value(n) end)
        return ok and tonumber(v) or nil
    end
    M.argument = argument
    local function click(name, cmd, value)
        local d = device(name)
        if not d then log("device " .. name .. " (" .. tostring(devId(name)) .. ") not available for command " .. cmd); return false end
        local ok, err = pcall(function() return d:performClickableAction(cmd, value) end)
        if not ok then log("device " .. name .. " command " .. cmd .. " = " .. tostring(value) .. " failed: " .. tostring(err)) end
        return ok
    end
    -- v1.35: GetDevice(id):SetCommand(cmd, v) - the device's own SetCommand,
    -- no clickable element in between (ASSUMED: callable from the hooks
    -- environment as DCS-BIOS does). False if the device or method is missing.
    local setCmdNoted = {}
    local function setCmd(name, cmd, value)
        local d = device(name)
        if not d then log("device " .. name .. " (" .. tostring(devId(name)) .. ") not available for SetCommand " .. cmd); return false end
        local ok, err = pcall(function() return d:SetCommand(cmd, value) end)
        if not ok and not setCmdNoted[name] then
            setCmdNoted[name] = true
            log("device " .. name .. " SetCommand " .. cmd .. " = " .. tostring(value) .. " failed: " .. tostring(err))
        end
        return ok
    end
    -- v1.35: a keyboard command (Keys.*) through Export.LoSetCommand: the
    -- device's own key handler moves its control, as a key binding does. No
    -- device id needed. False if LoSetCommand isn't there.
    local function pressKey(id)
        if not id then return false end
        local E = ctx.Export
        if type(E) == "function" then local ok, t = pcall(E); E = ok and t or nil end
        local fn = type(E) == "table" and E.LoSetCommand or nil
        if type(fn) ~= "function" and type(LoSetCommand) == "function" then fn = LoSetCommand end
        if type(fn) ~= "function" then return false end
        local ok, err = pcall(fn, id)
        if not ok then log("LoSetCommand " .. id .. " failed: " .. tostring(err)) end
        return ok
    end
    local function near(a, b, tol) return a ~= nil and b ~= nil and abs(a - b) < (tol or POS_TOL) end
    local function round(x) return floor(x + 0.5) end
    local function f2(v) return v and string.format("%.2f", v) or "?" end

    -- a cockpit parameter by name via list_cockpit_params(), or nil
    local function param(name)
        local fn
        local E = ctx.Export
        if type(E) == "function" then local ok, t = pcall(E); E = ok and t or nil end
        if type(E) == "table" and type(E.list_cockpit_params) == "function" then fn = E.list_cockpit_params
        elseif type(list_cockpit_params) == "function" then fn = list_cockpit_params end
        if not fn then return nil end
        local ok, s = pcall(fn)
        if not ok or type(s) ~= "string" then return nil end
        local v = s:match(name .. ":%s*([%-%d%.eE]+)")
        return tonumber(v)
    end
    -- true / false, or nil if it can't be told
    local function dcOk()
        local p = param("DC_POWER_AVAIL")
        if p then return p > 0.5 end
        local bat, gen = argument(367), argument(365)
        if bat == nil and gen == nil then return nil end
        return (bat ~= nil and abs(bat) > 0.5) or (gen ~= nil and gen > 0.5)
    end

    local learned = { sign = {}, uhf = {}, adfScale = nil }
    M.learned = learned
    -- v1.35: how each ARC-83 control is driven, tried in this order until one
    -- moves it (the first that worked goes first next time):
    --   key   = the mod's keyboard command through LoSetCommand (the device's
    --           own key handler: mode / band one step, tune +-0.025)
    --   set   = GetDevice(id):SetCommand(cmd, v), the device's SetCommand direct
    --   click = GetDevice(id):performClickableAction(cmd, v) (v1.34 and before)
    local ADF_ORDER = { power = { "key", "set" }, band = { "key", "set", "click" }, tune = { "set", "click", "key" } }
    local ADF_HOW = { key = "keyboard command (LoSetCommand)", set = "SetCommand", click = "performClickableAction" }
    local ADF_KEY_STEP = 0.025                -- anarc_83.lua: Keys.anarc_83_tune_up / down
    learned.adf = {}
    M.ADF_ORDER = ADF_ORDER
    local function adfMethods(ctl)
        local list, w = {}, learned.adf[ctl]
        if w then list[1] = w end
        for _, m in ipairs(ADF_ORDER[ctl]) do if m ~= w then list[#list + 1] = m end end
        return list
    end
    local ADF_KEYS = { power = "anarc_83_mode_", band = "anarc_83_band_", tune = "anarc_83_tune_" }
    local function adfPress(ctl, up, n)
        local id = keyOf(ADF_KEYS[ctl] .. (up and "up" or "down"))
        for _ = 1, n or 1 do if not pressKey(id) then return false, id end end
        return true, id
    end

    ------------------------------------------------------------
    -- Set definitions
    ------------------------------------------------------------
    local UHF_FN = cfg.radioUhfGuard == false and 0.3333 or 0.6666
    local ICS_POS = { INT = 0.332, FM = 0.499, UHF = 0.666 }
    local ADF_BANDS = { [0] = { 190e3, 400e3 }, { 400e3, 850e3 }, { 850e3, 1800e3 } }
    local function adfBandFor(hz) if hz < 400e3 then return 0 elseif hz < 850e3 then return 1 end return 2 end

    local D = {}
    local C51 = {
        sel2 = { name = "mode selector", cmd = cmdOf("anarc51_selector2"), arg = 55, tol = 0.1 },
        t1 = { name = "10 MHz knob", cmd = cmdOf("anarc51_tune1"), arg = 58, tol = 0.02 },
        t2 = { name = "1 MHz knob", cmd = cmdOf("anarc51_tune2"), arg = 59, tol = 0.03 },
        t3 = { name = "50 kHz knob", cmd = cmdOf("anarc51_tune3"), arg = 60, tol = 0.02 },
        ch = { name = "preset channel selector", cmd = cmdOf("anarc51_channel"), arg = 337, tol = 0.02 },
    }
    D.UHF = { id = "UHF", dev = "AN_ARC_51", readDev = "COM1", lo = 225e6, hi = 399.95e6, step = 50e3, tol = 5000,
        dec = 3, kind = "dials", round = 1000, example = "251 or channel 3", nch = 20, ics = ICS_POS.UHF,
        switches = {
            { name = "function selector (" .. (UHF_FN > 0.5 and "T/R+G" or "T/R") .. ")", cmd = cmdOf("anarc51_selector1"), arg = 56,
              values = { UHF_FN }, power = true, ok = function(v) return v > 0.2 and v < 0.7 end },
        },
        plan = function(job)
            if job.ch then
                return { { C51.ch, (job.ch - 1) / 19 }, { C51.sel2, 1.0 } }
            end
            local n = round(job.target / 50e3)          -- 50 kHz steps
            local mhz = floor(n / 20)
            return { { C51.sel2, 0.0 }, { C51.t1, (floor(mhz / 10) - 22) / 18 }, { C51.t2, (mhz % 10) / 10 },
                     { C51.t3, (n % 20) / 20 } }
        end,
        current = function()
            local m, c = argument(55), argument(337)
            if m == nil or m < 0.5 or c == nil then return nil end
            local ch = round(c * 19) + 1
            if ch < 1 or ch > 20 then return nil end
            return ch
        end,
        onFromArgs = function()
            local s = argument(56)
            if s == nil then return nil end
            if not (s > 0.2 and s < 0.7) then return false end
            return dcOk()
        end }
    D.UHF.decode = function()
        local m = argument(55)
        if m ~= nil and m > 0.5 then
            local ch = D.UHF.current()
            return ch and learned.uhf[ch] or nil
        end
        local a, b, c = argument(58), argument(59), argument(60)
        if not (a and b and c) then return nil end
        return (10 * round(22 + a * 18) + round(b * 10)) * 1e6 + round(c * 20) * 50e3
    end
    D.FM = { id = "FM", dev = "AN_ARC_54", readDev = "COM2", lo = 30e6, hi = 69.95e6, step = 50e3, tol = 5000, dec = 3,
        kind = "detent", round = 1000, example = "41.3", ics = ICS_POS.FM,
        switches = {
            { name = "mode switch (T/R)", cmd = cmdOf("anarc54_mode"), arg = 52, values = { 0.33 }, power = true,
              ok = function(v) return v >= 0.2 and v < 0.5 end },
        },
        knobs = {
            { name = "megacycle knob", cmd = cmdOf("anarc54_tune1"), arg = 53, step = 0.1, sign = 1, span = 40,
              part = function(h) return floor(h / 1e6 + 1e-9) - 30 end },
            { name = "decimal knob", cmd = cmdOf("anarc54_tune2"), arg = 54, step = 0.05, sign = 1, span = 20,
              part = function(h) return floor((h % 1e6) / 5e4 + 1e-6) end },
        },
        decode = function()
            local a, b, c, d = argument(328), argument(329), argument(330), argument(331)
            if not (a and b and c and d) then return nil end
            local function dg(x) return round(x * 9.1) % 10 end
            local mhz, dec = dg(a) * 10 + dg(b), dg(c) * 10 + dg(d)
            if mhz < 30 or mhz > 69 then return nil end
            return mhz * 1e6 + dec * 1e4
        end,
        onFromArgs = function()
            local s = argument(52)
            if s == nil then return nil end
            if not (s >= 0.2 and s < 0.5) then return false end
            return dcOk()
        end }
    D.ADF = { id = "ADF", dev = "AN_ARC_83", lo = 190e3, hi = 1799e3, step = 500, tol = tonumber(cfg.radioAdfToleranceHz) or 1000,
        kind = "arc83", adf = true, rxOnly = true, round = 10, moveHz = 20, example = "305 (kHz)",
        bandSw = { name = "band switch", cmd = cmdOf("anarc83_band"), arg = 66, tol = 0.1 },
        tuneCmd = cmdOf("anarc83_tune"),
        switches = {
            { name = "function switch (ADF)", cmd = cmdOf("anarc83_power"), arg = 64, values = { 0.33 }, power = true, ctl = "power",
              ok = function(v) return v > 0.2 and v < 0.4 end },
        },
        band = function()
            local b = argument(317)
            if b ~= nil then b = round(b) + 1 else
                b = argument(66)
                if b == nil then return nil end
                b = round(b * 2)
            end
            if b < 0 then b = 0 elseif b > 2 then b = 2 end
            return b
        end,
        decode = function()
            local b, p = D.ADF.band(), argument(318)
            if b == nil or p == nil then return nil end
            local r = ADF_BANDS[b]
            return r[1] + (r[2] - r[1]) * p
        end,
        onFromArgs = function()
            local s = argument(64)
            if s == nil then return nil end
            if s > 0.2 and s < 0.4 then return true end
            -- v1.35: switched on by SetCommand while the knob (arg 64) didn't follow
            if learned.adfOnAt ~= nil and abs(s - learned.adfOnAt) < 0.001 then return nil end
            return false
        end }
    for id, def in pairs(D) do def.label = M.LABELS[id] end
    M.DEFS = D

    local ALIAS = { COM1 = "UHF", ["ARC-51"] = "UHF", ARC51 = "UHF", ["AN/ARC-51"] = "UHF", ANARC51 = "UHF",
                    COM2 = "FM", ["ARC-54"] = "FM", ARC54 = "FM", ["AN/ARC-54"] = "FM", ANARC54 = "FM",
                    ["ARC-83"] = "ADF", ARC83 = "ADF", ["AN/ARC-83"] = "ADF", ANARC83 = "ADF" }
    local function norm(radio)
        local s = tostring(radio or ""):upper():gsub("%s+", "")
        s = ALIAS[s] or s
        return D[s] and s or nil
    end
    M.norm = norm
    function M.label(radio) local r = norm(radio); return r and M.LABELS[r] or tostring(radio) end
    local function isVhf(radio)
        local s = tostring(radio or ""):upper():gsub("%s+", "")
        return s == "VHF" or s == "VHFAM" or s == "AM"
    end
    local NO_VHF = "the OH-6A has no VHF AM radio (UHF and FM only)"

    ------------------------------------------------------------
    -- Reading, formatting, parsing
    ------------------------------------------------------------
    local function fmtHz(def, hz)
        if def.adf then
            if hz % 1000 == 0 then return string.format("%d kHz", floor(hz / 1000)) end
            return string.format("%.1f kHz", hz / 1000)
        end
        return string.format("%." .. (def.dec or 3) .. "f MHz", hz / 1e6)
    end
    local function isChan(def, x) return def.nch ~= nil and x ~= nil and x >= 1 and x <= def.nch and x == floor(x) end
    local function fmt(def, x)
        if not x then return "?" end
        if isChan(def, x) then return "channel " .. floor(x) end
        return fmtHz(def, x)
    end
    function M.format(radio, hz)
        local def = D[norm(radio) or ""]
        if not def then return hz and string.format("%.3f MHz", hz / 1e6) or "?" end
        return fmt(def, tonumber(hz))
    end
    local function rangeText(def)
        if def.nch then return fmtHz(def, def.lo) .. " - " .. fmtHz(def, def.hi) .. ", or channels 1 - " .. def.nch end
        return fmtHz(def, def.lo) .. " - " .. fmtHz(def, def.hi)
    end
    local function snap(def, hz) return floor(hz / def.step + 0.5) * def.step end
    local function inRange(def, hz) return hz ~= nil and hz >= def.lo - 1 and hz <= def.hi + 1 end

    local function rawFreq(def)
        if not def.readDev then return nil end
        local d = device(def.readDev)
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
        if not (def and def.onFromArgs) then return nil end
        local ok, v = pcall(def.onFromArgs)
        if ok and type(v) == "boolean" then return v end
        return nil
    end
    function M.channel(radio)
        local def = D[norm(radio) or ""]
        if not (def and def.current) then return nil end
        local ok, ch = pcall(def.current)
        return ok and ch or nil
    end

    -- "251", "251.05", "251.05 MHz", "ch 3", "channel 3", "3" (UHF preset),
    -- "41.3", "305", "305 kHz". Without a unit the number is tried as MHz,
    -- then kHz, then Hz (ADF: kHz, MHz, Hz).
    function M.parse(radio, text)
        local def = D[norm(radio) or ""]
        if not def then
            if isVhf(radio) then return nil, NO_VHF end
            return nil, "unknown radio '" .. tostring(radio) .. "'"
        end
        if type(text) == "number" then text = tostring(text) end
        local s = tostring(text or ""):lower():gsub(",", "."):gsub("%s+", "")
        if def.nch then
            local c = s:match("^channel(%d+)$") or s:match("^chan(%d+)$") or s:match("^ch(%d+)$") or s:match("^c(%d+)$")
                or s:match("^#(%d+)$")
            if c then
                c = tonumber(c)
                if c >= 1 and c <= def.nch then return c end
                return nil, def.label .. " has preset channels 1 - " .. def.nch
            end
            local bare = tonumber(s:match("^(%d%d?)$") or "")
            if bare and bare >= 1 and bare <= def.nch then return bare end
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
    local ORDER = { "UHF", "FM", "ADF", "ICS" }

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
    local function remember(job, dev, cmd, arg, name, ctl)
        local key = dev .. ":" .. cmd .. ":" .. arg
        if job.orig.seen[key] then return end
        job.orig.seen[key] = true
        local v = argument(arg)
        if ctl == "band" then local b = D.ADF.band(); v = b and b * 0.5 or nil end    -- the device's band, not the knob
        if v then
            job.orig.sw[#job.orig.sw + 1] = { dev = dev, cmd = cmd, arg = arg, value = v, name = name, ctl = ctl }
        else
            log(job.radio .. ": " .. name .. " position not readable - can't be put back if this fails")
        end
    end

    -- v1.35: an ARC-83 switch to an absolute position by the method that
    -- worked for it (restore on failure)
    local function adfPut(ctl, value)
        local def = D.ADF
        local m = learned.adf[ctl] or "click"
        local cmd = ctl == "power" and def.switches[1].cmd or def.bandSw.cmd
        if ctl == "power" and not (value > 0.2 and value < 0.4) then learned.adfOnAt = nil end
        if m == "key" then
            local n
            if ctl == "power" then
                local cur = argument(64)
                n = cur and round((value - cur) * 3) or 0
            else
                local cur = def.band()
                n = cur and (round(value * 2) - cur) or 0
            end
            if n ~= 0 then adfPress(ctl, n > 0, abs(n)) end
            if ctl == "power" then setCmd(def.dev, cmd, value) end     -- the device state too
            return
        end
        if m == "set" then
            setCmd(def.dev, cmd, value)
            if ctl == "band" and learned.adfNoSync then return end
        end
        click(def.dev, cmd, value)
    end

    -- ARC-83: put the tune setting back (a relative control)
    local function restoreAdfTune(job)
        local p0 = job.orig.adfP
        if p0 == nil then return end
        local p = argument(318)
        if p == nil or abs(p - p0) < 1e-4 then return end
        local scale = learned.adfScale or 1
        local def, m = job.def, learned.adf.tune
        if m == "key" then
            local n = round((p0 - p) / ADF_KEY_STEP)
            if n ~= 0 then adfPress("tune", n > 0, math.min(abs(n), 40)) end
        elseif m == "click" then
            click(def.dev, def.tuneCmd, (p0 - p) / scale)
        elseif not setCmd(def.dev, def.tuneCmd, (p0 - p) / scale) then
            click(def.dev, def.tuneCmd, (p0 - p) / scale)
        end
        log(string.format("%s: tune setting put back to %.4f (was %.4f, %s)", job.radio, p0, p, ADF_HOW[m or "set"]))
    end

    local function restoreSwitches(job)
        if cfg.radioRestore == false then return end
        if job.def and job.def.kind == "arc83" then restoreAdfTune(job) end
        for i = #job.orig.sw, 1, -1 do
            local s = job.orig.sw[i]
            local cur = argument(s.arg)
            if s.ctl == "band" then local b = D.ADF.band(); cur = b and b * 0.5 or nil end
            local force = s.ctl == "power" and learned.adfOnAt ~= nil and not (s.value > 0.2 and s.value < 0.4)
            if force or not near(cur, s.value, 0.001) then
                if s.ctl then adfPut(s.ctl, s.value) else click(s.dev, s.cmd, s.value) end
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
        -- knob sets: tune back; dial / selector sets go back with restoreSwitches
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
            what = "channel " .. job.ch .. (hz and (", " .. fmtHz(def, hz)) or "")
            -- same reading as before on a channel not yet seen: perhaps no
            -- preset for it (anarc_51.lua:268 would fail) - don't learn it
            local same = hz and job.startHz and abs(hz - job.startHz) <= def.tol and job.startCh ~= job.ch
                         and learned.uhf[job.ch] == nil
            if same then
                what = "channel " .. job.ch .. ", but it still reads " .. fmtHz(def, hz) .. " - the channel may have no preset"
                log(string.format("%s: channel %d reads the old %s - not learnt", job.radio, job.ch, tostring(hz)))
            elseif hz and rawFreq(def) then learned.uhf[job.ch] = hz end
        else
            what = fmtHz(def, job.want)
        end
        -- v1.12 (Toni, 25 Nov 2026: "tries to home but doesn't act
        -- correctly"): the mod's own ARC-83 homing, not ours - tuning stays
        setStatus(job.radio, def.label .. " " .. what .. (def.kind == "arc83" and " (homing unreliable in the mod)" or ""))
        say("Copilot: " .. def.label .. " tuned to " .. what .. (job.label and (" - " .. job.label) or ""), 6)
        -- a channel is read back as the frequency it shows (no "channel" clips); none
        -- when the reading didn't change (the channel may have no preset)
        local sayHz = job.ch and hz or job.want
        if not (job.ch and what:find("may have no preset", 1, true)) then readBack(def.adf and "adf" or "comm", sayHz, def.dec) end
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
    local function lagNote(job, w)
        w = w or job.wait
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
        elseif def.kind == "dials" then
            job.plan, job.pi, job.ds = def.plan(job), 1, nil
            job.phase = "dials"
        else
            job.a = nil
            job.phase = "arc83"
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
            if sw.ok then
                if cur then need = not sw.ok(cur) else need = (on == false) end
            else
                need = not near(cur, sw.values[1])      -- not readable: set it anyway (absolute position)
            end
            if need and sw.ctl and on == nil and learned.adfOnAt ~= nil then need = false end   -- v1.35: on by SetCommand
            if not need then
                log(string.format("%s: %s ok (%s)", job.radio, sw.name, cur and string.format("%.2f", cur) or "position not readable"))
                job.si = job.si + 1
                return
            end
            if sw.power and cfg.radioPowerOn == false then
                finalFail(job, "the " .. def.label .. " is off (" .. sw.name .. ") - switch it on, or set radioPowerOn = true")
                return
            end
            remember(job, dev, sw.cmd, sw.arg, sw.name, sw.ctl)
            ss = { tries = 0, send = true, from = cur, value = sw.values[1] }
            if sw.ctl then ss.methods, ss.mi, ss.presses = adfMethods(sw.ctl), 1, 0 end
            job.ss = ss
        end
        if ss.send and sw.ctl then
            -- v1.35: ARC-83 function switch, by the methods in turn
            local m = ss.methods[ss.mi]
            if not m then finalFail(job, string.format("the %s didn't move (at %s, wanted %.2f)", sw.name, f2(argument(sw.arg)), ss.value)); return end
            local pos, sent, what = argument(sw.arg), false, nil
            if m == "key" then
                if pos ~= nil then
                    local up = pos < ss.value
                    local id
                    sent, id = adfPress(sw.ctl, up, 1)
                    ss.presses = ss.presses + 1
                    what = string.format("keyboard command %s (%s)", tostring(id), up and "mode up" or "mode down")
                end
            else
                local okS = setCmd(dev, sw.cmd, ss.value)
                local okC = click(dev, sw.cmd, ss.value)           -- the knob (arg) to match
                sent, ss.setOk = okS or okC, okS
                what = string.format("SetCommand %d = %.2f%s, then performClickableAction%s", sw.cmd, ss.value,
                    okS and "" or " (refused)", okC and "" or " (refused)")
            end
            if not sent then
                log(string.format("%s: %s: %s not available", job.radio, sw.name, ADF_HOW[m]))
                ss.mi = ss.mi + 1
                return
            end
            job.steps = job.steps + 1
            ss.tries = ss.tries + 1
            ss.lastPos = pos
            log(string.format("%s: %s by %s (was %s)", job.radio, sw.name, what, f2(pos)))
            ss.send, ss.at = false, t + TM.SWITCH_SETTLE
            return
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
        if sw.ctl and not ss.checked then
            local m = ss.methods[ss.mi]
            if pos ~= nil and sw.ok(pos) then
                ss.checked = true
                if m == "key" then setCmd(dev, sw.cmd, pos) end     -- the device state as well (is_on)
                if learned.adf[sw.ctl] ~= m then
                    log(string.format("%s: %s follows the %s", job.radio, sw.name, ADF_HOW[m]))
                    learned.adf[sw.ctl] = m
                end
                learned.adfOnAt = nil
                ss.at = t
            elseif m == "key" and pos ~= nil and not near(pos, ss.lastPos, 0.01) and ss.presses < 6 then
                ss.send = true                                     -- moved one step: on to the next
                return
            elseif m == "set" and ss.setOk then
                -- the device took the value; the knob doesn't show it
                ss.checked = true
                learned.adf[sw.ctl] = m
                learned.adfOnAt = pos or -1
                log(string.format("%s: %s set by SetCommand, the knob (arg %d) still reads %s - taken as on",
                    job.radio, sw.name, sw.arg, f2(pos)))
                ss.at = t
            else
                log(string.format("%s: %s doesn't follow the %s (at %s)", job.radio, sw.name, ADF_HOW[m], f2(pos)))
                ss.mi, ss.send = ss.mi + 1, true
                return
            end
        end
        if pos and not near(pos, ss.value) and not ss.checked then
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
                    ") - no electrical power? (battery / generator switch)")
                return
            end
            log(string.format("%s: %s at %s, set %s", job.radio, sw.name, pos and string.format("%.2f", pos) or "(not readable)",
                on == nil and "on/off not readable - assumed on" or "on"))
        end
        job.ss = nil
        job.si = job.si + 1
    end

    ------------------------------------------------------------
    -- Phase: relative knobs (ARC-54)
    ------------------------------------------------------------
    local function knobStep(job, t)
        local def = job.def
        local hz = M.read(job.radio)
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
                    log(string.format("%s: %s turns the other way (%+.2f = %s) - learnt", job.radio, k.name, w.value, dir > 0 and "up" or "down"))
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
    -- Phase: absolute dials and selectors (ARC-51)
    ------------------------------------------------------------
    local function dialStep(job, t)
        local def = job.def
        local it = job.plan[job.pi]
        if not it then toVerify(job, t); return end
        local c, v = it[1], it[2]
        local ds = job.ds
        if not ds then
            local cur = argument(c.arg)
            if cur ~= nil and abs(cur - v) <= c.tol then job.pi = job.pi + 1; return end
            remember(job, def.dev, c.cmd, c.arg, c.name)
            ds = { tries = 0, send = true, from = cur }
            job.ds = ds
        end
        if ds.send then
            if not click(def.dev, c.cmd, v) then fail(job, "the " .. c.name .. " command was refused"); return end
            job.steps, job.moved = job.steps + 1, true
            ds.tries, ds.send, ds.at = ds.tries + 1, false, t + TM.DIAL_SETTLE
            log(string.format("%s: %s %d = %.4f (was %s)%s", job.radio, c.name, c.cmd, v, f2(ds.from),
                ds.tries > 1 and (", try " .. ds.tries) or ""))
            return
        end
        if t < ds.at then return end
        local pos = argument(c.arg)
        if pos ~= nil and abs(pos - v) > c.tol then
            if ds.tries < 3 then ds.send = true; return end
            fail(job, string.format("the %s doesn't move (at %.3f, wanted %.3f)", c.name, pos, v))
            return
        end
        job.ds, job.pi = nil, job.pi + 1
    end

    ------------------------------------------------------------
    -- Phase: ARC-83 band switch, then the relative tune control
    ------------------------------------------------------------
    local function adfStep(job, t)
        local def = job.def
        local hz = M.readDecoded(job.radio)
        local a = job.a
        if not a then
            a = { band = adfBandFor(job.target), trims = 0, bandActs = 0, moved = false,
                  bm = { list = adfMethods("band"), i = 1 }, tm = { list = adfMethods("tune"), i = 1, bad = 0 } }
            job.a = a
        end
        local bm, tm = a.bm, a.tm
        if job.wait then
            if not waitDone(job, hz, t, TM.ADF_WAIT_MAX) then return end
            local w = job.wait
            job.wait = nil
            if w.band then
                local b = def.band()
                log(string.format("%s: after band %d: band %s, reads %s (%s)", job.radio, a.band, tostring(b), tostring(hz), lagNote(job, w)))
                if w.sync then
                    if b ~= a.band then
                        learned.adfNoSync = true
                        log(string.format("%s: the performClickableAction to match the band knob moved the band to %s - no knob sync from now on",
                            job.radio, tostring(b)))
                    end
                elseif b == a.band then
                    if learned.adf.band ~= w.method then
                        log(string.format("%s: band switch follows the %s", job.radio, ADF_HOW[w.method]))
                        learned.adf.band = w.method
                    end
                    local knob = argument(def.bandSw.arg)
                    if w.method == "set" and not learned.adfNoSync and knob ~= nil and not near(knob, a.band * 0.5, def.bandSw.tol) then
                        click(def.dev, def.bandSw.cmd, a.band * 0.5)
                        job.wait = { at = t, seen = hz, band = true, sync = true, method = "set" }
                        log(string.format("%s: band knob (arg %d) at %.2f - performClickableAction %d = %.1f to match",
                            job.radio, def.bandSw.arg, knob, def.bandSw.cmd, a.band * 0.5))
                        return
                    end
                elseif w.method == "key" and b ~= nil and b ~= w.from then
                    -- one band further: the next key press
                else
                    log(string.format("%s: band switch doesn't follow the %s (band %s)", job.radio, ADF_HOW[w.method], tostring(b)))
                    if learned.adf.band == w.method then learned.adf.band = nil end
                    bm.i = bm.i + 1
                end
            else
                local p = argument(318)
                local moved = p and (p - w.p) or 0
                log(string.format("%s: after tune %+.4f: setting %.4f -> %s, reads %s (%s, %s)", job.radio, w.value, w.p,
                    p and string.format("%.4f", p) or "?", tostring(hz), lagNote(job, w), ADF_HOW[w.method]))
                local exp = w.expect
                local still = abs(moved) < 1e-5
                local wrong = not still and (moved > 0) ~= (exp > 0)
                if not still then a.moved = true end
                if not still and not wrong and abs(moved) >= 0.25 * abs(exp) then
                    tm.bad = 0
                    if learned.adf.tune ~= w.method then
                        log(string.format("%s: tune control follows the %s", job.radio, ADF_HOW[w.method]))
                        learned.adf.tune = w.method
                    end
                    if w.method ~= "key" then
                        local sc = moved / w.value
                        if sc > 0.05 and sc < 20 and abs(sc - 1) > 0.02 and abs(sc - (learned.adfScale or 1)) > 0.02 then
                            learned.adfScale = sc
                            log(string.format("%s: tune control scale %.3f - learnt", job.radio, sc))
                        end
                    end
                else
                    tm.bad = tm.bad + 1
                    if wrong or tm.bad >= 2 then
                        log(string.format("%s: tune control doesn't follow the %s (moved %+.4f for %+.4f)%s", job.radio,
                            ADF_HOW[w.method], moved, exp, tm.list[tm.i + 1] and (" - trying the " .. ADF_HOW[tm.list[tm.i + 1]]) or ""))
                        if learned.adf.tune == w.method then learned.adf.tune, learned.adfScale = nil, nil end
                        tm.i, tm.bad = tm.i + 1, 0
                    end
                end
            end
        end
        if not hz then fail(job, "lost the frequency reading"); return end
        local b = def.band()
        if b ~= a.band then
            a.bandActs = a.bandActs + 1
            local m = bm.list[bm.i]
            if not m or a.bandActs > 8 then fail(job, "the band switch doesn't move"); return end
            local sw = def.bandSw
            remember(job, def.dev, sw.cmd, sw.arg, sw.name, "band")
            local sent, what = false, ADF_HOW[m]
            if m == "key" then
                if b ~= nil then
                    local id
                    sent, id = adfPress("band", b < a.band, 1)
                    what = string.format("keyboard command %s (band %s)", tostring(id), b < a.band and "up" or "down")
                end
            elseif m == "set" then
                sent = setCmd(def.dev, sw.cmd, a.band * 0.5)
                what = string.format("SetCommand %d = %.1f", sw.cmd, a.band * 0.5)
            else
                sent = click(def.dev, sw.cmd, a.band * 0.5)
                what = string.format("performClickableAction %d = %.1f", sw.cmd, a.band * 0.5)
            end
            if not sent then
                log(string.format("%s: band switch: %s not available", job.radio, ADF_HOW[m]))
                bm.i = bm.i + 1
                return
            end
            job.steps, job.moved = job.steps + 1, true
            job.wait = { at = t, seen = hz, band = true, method = m, from = b }
            log(string.format("%s: band switch by %s (band %s -> %d)", job.radio, what, tostring(b), a.band))
            return
        end
        if abs(hz - job.target) <= def.tol then toVerify(job, t); return end
        a.trims = a.trims + 1
        if a.trims > 16 then fail(job, "not on frequency after 16 tune steps (at " .. fmtHz(def, hz) .. ")"); return end
        local p = argument(318)
        if p == nil then fail(job, "the tune setting can't be read"); return end
        local m = tm.list[tm.i]
        if not m then
            fail(job, a.moved and ("the tune control doesn't follow (keyboard, SetCommand or click; at " .. fmtHz(def, hz) .. ")")
                or "the tune control doesn't move")
            return
        end
        local r = ADF_BANDS[a.band]
        local wantP = (job.target - r[1]) / (r[2] - r[1])
        local want = wantP - p
        if abs(want) < 1e-6 then fail(job, "reads " .. fmtHz(def, hz) .. " at the wanted tune setting"); return end
        if m == "key" then
            local n = round(abs(want) / ADF_KEY_STEP)
            if n == 0 then
                log(string.format("%s: the keyboard tune steps (%.3f) can't get closer than %s", job.radio, ADF_KEY_STEP, fmtHz(def, hz)))
                tm.i, tm.bad = tm.i + 1, 0
                if not tm.list[tm.i] then fail(job, "the keyboard tune steps can't get closer than " .. fmtHz(def, hz)) end
                return
            end
            n = math.min(n, 12)
            local ok, id = adfPress("tune", want > 0, n)
            if not ok then
                log(string.format("%s: tune: %s not available", job.radio, ADF_HOW[m]))
                tm.i, tm.bad = tm.i + 1, 0
                return
            end
            local v = (want > 0 and 1 or -1) * n * ADF_KEY_STEP
            job.steps, job.moved = job.steps + 1, true
            job.wait = { at = t, seen = hz, p = p, value = v, expect = v, method = m }
            log(string.format("%s: tune by keyboard command %s x %d (setting %.4f -> %.4f, target %d Hz)", job.radio, tostring(id), n, p, wantP, job.target))
            return
        end
        local v = want / (learned.adfScale or 1)
        local sent
        if m == "set" then sent = setCmd(def.dev, def.tuneCmd, v) else sent = click(def.dev, def.tuneCmd, v) end
        if not sent then
            log(string.format("%s: tune: %s not available", job.radio, ADF_HOW[m]))
            tm.i, tm.bad = tm.i + 1, 0
            return
        end
        job.steps, job.moved = job.steps + 1, true
        job.wait = { at = t, seen = hz, p = p, value = v, expect = want, method = m }
        log(string.format("%s: tune %d = %+.4f by %s (setting %.4f -> %.4f, target %d Hz)", job.radio, def.tuneCmd, v, ADF_HOW[m], p, wantP, job.target))
    end

    ------------------------------------------------------------
    -- Phase: final check
    ------------------------------------------------------------
    local function verifyStep(job, t)
        if t < job.until_ then return end
        local def = job.def
        local hz, src = M.read(job.radio)
        if job.ch then
            if def.current() == job.ch or def.current() == nil then
                log(string.format("%s: on channel %d, reads %s (%s)", job.radio, job.ch, tostring(hz), tostring(src)))
                succeed(job, hz)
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
            finalFail(job, "the " .. def.label .. " is off - no electrical power? (battery / generator switch)")
            return
        end
        local hz = M.read(job.radio)
        if not hz and not job.ch then
            if t - job.readyAt < TM.POWER_WAIT then return end
            fail(job, "the set gives no frequency reading")
            return
        end
        job.startHz = job.carryStart or hz
        if job.carryStart then job.startCh = job.carryStartCh else job.startCh = def.current and def.current() or nil end
        if def.kind == "arc83" and job.orig.adfP == nil then job.orig.adfP = argument(318) end
        log(string.format("%s: starting from %s Hz, target %s (%s)", job.radio, tostring(hz), fmt(def, job.want), def.kind))
        resetTune(job, t)
    end

    local STEP = { switches = switchStep, ready = readyStep, knobs = knobStep, dials = dialStep,
                   arc83 = adfStep, verify = verifyStep }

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
        if not def then return refuse(isVhf(radio) and NO_VHF or ("unknown radio '" .. tostring(radio) .. "'")) end
        local want, err, note
        if type(hz) == "number" then
            if isChan(def, hz) then
                want = hz
            else
                want = snap(def, hz)
                if not inRange(def, want) then err = fmtHz(def, hz) .. " is outside the " .. def.label .. " range (" .. rangeText(def) .. ")"
                elseif abs(want - hz) > 1 and not def.adf then note = fmtHz(def, hz) .. " is between the " .. floor(def.step / 1000) .. " kHz steps" end
            end
        else
            want, err = M.parse(r, hz)
        end
        if err or not want then return refuse((err or "no frequency") .. " - not tuned") end
        if not device(def.dev) then return refuse("can't reach the " .. def.label .. " radio (are you in the OH-6A?)") end
        local t = now()
        local old = jobs[r]
        local job = { radio = r, def = def, want = want, label = label, cb = cb, t0 = t,
                      phase = "switches", si = 1, steps = 0, orig = { sw = {}, seen = {} } }
        if isChan(def, want) then job.ch = want else job.target = want end
        if old then
            -- the new job takes over what the old one had already moved
            job.orig, job.carryStart, job.moved = old.orig, old.startHz, old.moved
            job.carryStartCh = old.startCh
            if old.wait or old.ss or old.ds then job.holdUntil = t + (def.waitMax or TM.WAIT_MAX) end
            jobs[r] = nil
            old.done = true
            log(r .. ": tuning to " .. fmt(def, old.want) .. " replaced by " .. fmt(def, want))
            callback(old, false, M.read(r), "replaced by a new request")
        end
        jobs[r] = job
        setStatus(r, def.label .. ": tuning to " .. fmt(def, want) .. "...")
        say("Copilot: tuning the " .. def.label .. " to " .. fmt(def, want) .. (note and (" (" .. note .. ")") or "")
            .. (label and (" (" .. label .. ")") or ""), 4)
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
    -- Public: pilot intercom selector
    ------------------------------------------------------------
    function M.setTransmit(radio, cb)
        local key = tostring(radio or ""):upper():gsub("%s+", "")
        local r = norm(radio) or ((key == "ICS" or key == "INT" or key == "PVT") and "ICS" or nil)
        local function no(msg)
            say("Copilot: " .. msg, 6)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        if not r then return no(isVhf(radio) and NO_VHF or ("unknown radio '" .. tostring(radio) .. "'")) end
        if r ~= "ICS" and D[r].rxOnly then
            return no("the " .. D[r].label .. " is receive only - transmit selector left where it is")
        end
        if not device("INTERCOM_INTERFACE") then return no("can't reach the intercom (are you in the OH-6A?)") end
        local value = r == "ICS" and ICS_POS.INT or D[r].ics
        local name = "intercom selector (" .. (r == "ICS" and "INT" or D[r].label) .. ")"
        if jobs.ICS then callback(jobs.ICS, false, nil, "replaced by a new request") end
        local msg = r == "ICS" and "intercom only (INT)" or ("transmitting on the " .. D[r].label)
        jobs.ICS = { radio = "ICS", target = r, acts = { { name = name, cmd = cmdOf("intercom_knob2select"), arg = 347, value = value } },
                     i = 1, tries = 0, cb = cb, msg = msg, steps = 0 }
        return true
    end

    local function icsStep(job, t)
        local a = job.acts[job.i]
        if not a then
            jobs.ICS = nil
            setStatus("ICS", "Intercom: " .. job.msg)
            say("Copilot: " .. job.msg, 5)
            callback(job, true, nil, job.msg)
            return
        end
        if not job.at then
            local cur = argument(a.arg)
            if near(cur, a.value, 0.02) then job.i = job.i + 1; return end
            if not click("INTERCOM_INTERFACE", a.cmd, a.value) then
                jobs.ICS = nil
                say("Copilot: the intercom didn't take the command (" .. a.name .. ")", 6)
                callback(job, false, nil, "command refused")
                return
            end
            job.tries, job.at = job.tries + 1, t + TM.ICS_SETTLE
            log(string.format("ICS: %s (%d = %.3f, was %s), try %d", a.name, a.cmd, a.value, f2(cur), job.tries))
            return
        end
        if t < job.at then return end
        job.at = nil
        local pos = argument(a.arg)
        if pos == nil or near(pos, a.value, 0.02) then
            if pos == nil then log("ICS: " .. a.name .. " position not readable - assumed") end
            job.i, job.tries = job.i + 1, 0
            return
        end
        if job.tries < 2 then return end
        jobs.ICS = nil
        local msg = string.format("the %s didn't move (at %.3f, wanted %.3f)", a.name, pos, a.value)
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
    -- shared Common\Radio\MapRadio.lua (as the other aircraft do).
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
            for _ = 1, 4 do dir = dir and dir:match("^(.*)[\\/][^\\/]+$") end   -- Radio, OH-6A, Aircraft, DCSCrew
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
    -- which use a listed frequency has (by frequency, not band key);
    -- "vhf" (AM) is only listed for information
    local function classify(hz)
        if hz >= D.UHF.lo and hz <= D.UHF.hi + 1 then return "uhf" end
        if hz >= D.FM.lo and hz <= D.FM.hi + 1 then return "fm" end
        if hz >= 108e6 and hz <= 156e6 then return "vhf" end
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

    -- { uhf = Hz, fm = Hz, vhf = Hz (AM, no set for it), callsign = "..." }
    function M.airfieldFreqs(id)
        local list, err = loadRadioList()
        local e = list and tonumber(id) and list[tonumber(id)]
        if not e then return nil, err or ("no frequencies listed for airfield " .. tostring(id)) end
        return { vhf = e.vhf, uhf = e.uhf, fm = e.fm, callsign = e.callsign }
    end

    -- bits: 2 UHF on the airfield's UHF frequency, 4 FM on its FM frequency
    -- (each within 5 kHz and not off); bit 1 (VHF AM) is never set;
    -- 9 = the airfield lists neither (or isn't known)
    function M.tunedTo(id)
        local e = M.airfieldFreqs(id)
        if not e or not (e.uhf or e.fm) then return 9 end
        local bits = 0
        local function check(radio, hz, bit)
            if not hz then return end
            local cur = M.read(radio)
            if cur and abs(cur - hz) <= 5000 and M.isOn(radio) ~= false then bits = bits + bit end
        end
        check("UHF", e.uhf, 2)
        check("FM", e.fm, 4)
        return bits
    end

    local AF = { { "UHF", "uhf", "UHF" }, { "FM", "fm", "FM" }, { "VHF", "vhf", "VHF AM" } }
    function M.tuneAirfield(radio, id, name, cb)
        local r = norm(radio)
        local e, err = M.airfieldFreqs(id)
        name = (name and name ~= "") and name or (e and e.callsign) or ("airfield " .. tostring(id))
        local function none(msg)
            say("Copilot: " .. msg, 8)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        local others = {}
        if e then
            for _, a in ipairs(AF) do
                if a[1] ~= r and e[a[2]] then
                    others[#others + 1] = a[3] .. " " .. string.format("%.3f MHz", e[a[2]] / 1e6)
                end
            end
        end
        local extra = #others > 0 and (" (" .. table.concat(others, ", ") .. ")") or ""
        if not r or D[r].adf then
            if isVhf(radio) then return none(NO_VHF .. " - " .. name .. extra) end
            return none(r and ("no ADF frequency is listed for " .. name) or ("unknown radio '" .. tostring(radio) .. "'"))
        end
        if not e then return none("no radio frequencies found for " .. name .. (err and (" (" .. err .. ")") or "")) end
        local def = D[r]
        local hz = e[r == "UHF" and "uhf" or "fm"]
        if not hz then return none(name .. " has no " .. def.label .. " frequency" .. extra) end
        say("Copilot: " .. name .. " " .. def.label .. " " .. fmtHz(def, hz) .. extra, 8)
        return M.tune(r, hz, name, cb)
    end

    function M.missionStart()
        jobs = {}
        radioCache.theatre, radioCache.list, radioCache.err = nil, nil, nil
        learned.uhf, learned.adfScale = {}, nil
        learned.adf, learned.adfOnAt, learned.adfNoSync = {}, nil, nil
        M.status, M.statusOf = "", {}
    end
    function M.missionStop()
        M.stop()
        jobs = {}
        M.status, M.statusOf = "", {}
    end

    return M
end
