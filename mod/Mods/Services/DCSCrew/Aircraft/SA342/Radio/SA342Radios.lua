----------------------------------------------------------------
-- DCSCrew SA342Radios.lua  v1.01 (DCSCrew 1.30, v1.34 candidate, Gazelle project)
-- The copilot reads and tunes the Polychop SA342 Gazelle radios (Hooks/GUI
-- environment, sandbox-first: GetDevice / cockpit args only, nothing in the
-- mission). Same interface as OH-6A Radio\OH6Radios.lua (make(ctx) -> M with
-- SETS, LABELS, norm, label, format, parse, read, readDecoded, isOn, channel,
-- busy, tune, stop, setTransmit, frame, airfieldFreqs, tunedTo, tuneAirfield,
-- missionStart, missionStop, status, statusOf), v1.29 spoken read-back
-- through ctx.tunedVoicePath.
--
--   VHF = VHF AM TRAP 138A  118.000-143.975 MHz, 25 kHz   (device AM_RADIO 5)
--   UHF = UHF TRA 6031      225.000-399.975 MHz, 25 kHz   (device UHF_RADIO 30)
--   FM  = FM PR4G TRC 9600  30.000-87.975 MHz, 8 mission presets (FM_RADIO 27)
--   ADF = ADF (Nav 1)       150-1799.5 kHz                (device ADF 20)
-- Sources: the module's Cockpit\Scripts (clickabledata.lua CD, mainpanel_init
-- MP, Radio\Device\*.lua), the SA342 manual ch. 7-8 and the SRS SA342 export
-- (args 133-139, 128, 383, 272, 452-454).
--
-- NOT TESTED IN DCS. Every way of driving the sets is ASSUMED:
--   * Reading: VHF AM get_frequency on AM_RADIO (v1.01), else the frequency
--     drums (args 133 hundreds, 134 tens, 136 units, 138 tenths, 139 hundredths
--     of MHz; each digit / 10, as SRS). UHF = get_frequency on UHF_RADIO rounded
--     down to the kHz (SRS: "odd rounding"). FM = get_frequency on FM_RADIO.
--     ADF = get_frequency on ADF, else the Nav 1 drums (args 158-161, digit / 10;
--     ASSUMED the hundreds drum is a plain 0-9 drum, so drums only below 1000 kHz).
--   * On / off: VHF selector arg 128 (A 0 / M 0.33 / SIL 0.66 / TEST 0.99,
--     CD:107), UHF mode arg 383 (0 = off, steps 0.167, CD:248), FM main arg 272
--     (0 = AR off, steps 0.25, CD:113), ADF mode arg 178 (0 = off, steps 0.33,
--     CD:238). Switching on: performClickableAction on SYNC_CONTROLS (35), the
--     device every Gazelle clickable uses, command 3000 + Button_n.
--   * Tuning, first try for every set: set_frequency(Hz) on the radio device,
--     then the reading must show it within VERIFY_MAX. If it doesn't:
--       VHF: the dials, closed loop on the drums: freq dial Button_144 (MHz)
--            and decimals Button_142 (25 kHz), both relative axes (CD:108-110),
--            clicks of +-0.1, direction learned from the drums.
--       UHF: the keypad as the manual says ("2-5-1-0-0-0-VLD", ch. 7.4):
--            UHF_0..9 = Button_175 / Button_166-174, VLD = Button_163 (CD:250-264).
--       FM:  the PR4G only has its 8 mission presets (manual ch. 7.3): the
--            channel selector Button_192 ((n - 1) * 0.143, arg 273) is stepped
--            through the channels until one reads the wanted frequency.
--       ADF: the Nav 1 knobs Button_105 / 106 / 107 (hundreds / tens / units,
--            relative), closed loop on the drums.
--   * Transmit selector (v1.01): the pilot intercom push buttons (IC1) VHF
--     Button_241 (arg 452), FM1 Button_242 (453), UHF Button_243 (454) are a
--     radio-button group (Toni): pressing one selects it, the one selected before
--     comes out by itself. Only the WANTED button is pressed, once, and only if it
--     isn't in already; the others are never clicked. A press is a press AND a
--     release, as the cockpit mouse sends it: the clickable is a
--     default_button_axis (clickable_defs.lua: action / stop_action = command_1,
--     arg_value 1, use_release_message -> cmd = 1 on press, cmd = 0 on release;
--     DCS-BIOS definePushButton 3241 / 452 the same). v1.00 sent only the 1 (and
--     clicked the others to "release" them). If the wanted arg doesn't go in, the
--     keybind command "Radio Select" Button_244 / 245 / 246 (Input default.lua,
--     down 1 / up 0) is pressed once. Args 452-454 logged before and after.
--   * VHF AM (v1.01): the reading is the RADIO's frequency (get_frequency on
--     AM_RADIO, rounded to the kHz), the drums only if that can't be read (or
--     don't follow the dials). Tuned by the dials only (set_frequency set the radio
--     but not the drums / display; cfg.radioVhfSetFrequency = true tries it
--     first again). The dial loop acts only on a steady reading (waits for it to
--     move after a click and to stay put TM.STEADY) and snaps it to the 25 kHz
--     grid; after it gets there a confirm step re-reads after TM.SETTLE (more
--     clicks if it moved off) and every tune is re-checked TM.POSTCHECK s later
--     (retuned once). M.diag logs drum args, get_frequency, selector 128 and the
--     25/50 kHz switch 130 before / after; tunedTo logs why a set doesn't count.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", version = "1.01", statusOf = {} }
    local cfg = ctx.config or {}
    local floor, abs = math.floor, math.abs

    local TM = { SETTLE = 0.4, POWER_WAIT = 1.5, VERIFY_MAX = 2.0, KEY = 0.15, DIAL = 0.3, CH = 0.6, TX = 0.3,
                 STEADY = 0.3, MOVE_WAIT = 1.2, POSTCHECK = 3.0 }
    if type(cfg.radioTiming) == "table" then
        for k, v in pairs(cfg.radioTiming) do if TM[k] and tonumber(v) then TM[k] = tonumber(v) end end
    end

    M.SETS = { "VHF", "UHF", "FM", "ADF" }
    M.LABELS = { VHF = "VHF AM", UHF = "UHF", FM = "FM", ADF = "ADF" }

    local DEFAULT_DEV = { AM_RADIO = 5, ADF = 20, FM_RADIO = 27, UHF_RADIO = 30, SYNC_CONTROLS = 35 }
    local function devId(name)
        local t = ctx.devices
        local v = type(t) == "table" and tonumber(t[name]) or nil
        return v or DEFAULT_DEV[name]
    end
    M.devId = devId

    local function now() local ok, t = pcall(ctx.now); return ok and tonumber(t) or 0 end
    local function log(s) pcall(ctx.log, "SA342Radios: " .. s) end
    local function say(msg, sec) if ctx.say then pcall(ctx.say, msg, sec or 6) else log(msg) end end
    local function device(name)
        if not ctx.getDevice then return nil end
        local id = devId(name)
        if not id then return nil end
        local ok, d = pcall(ctx.getDevice, id)
        return (ok and d) or nil
    end
    local function argument(n)
        if not ctx.argument then return nil end
        local ok, v = pcall(ctx.argument, n)
        return ok and tonumber(v) or nil
    end
    M.argument = argument
    local function click(cmd, value)
        local d = device("SYNC_CONTROLS")
        if not d then log("SYNC_CONTROLS not available for command " .. cmd); return false end
        local ok, err = pcall(function() return d:performClickableAction(cmd, value) end)
        if not ok then log("command " .. cmd .. " = " .. tostring(value) .. " failed: " .. tostring(err)) end
        return ok
    end
    local function getFreq(name)
        local d = device(name)
        if not d then return nil end
        local ok, v = pcall(function() return d:get_frequency() end)
        v = ok and tonumber(v) or nil
        if not v or v ~= v or v <= 0 then return nil end
        return v
    end
    local function digit(n) local v = argument(n); if not v then return nil end; return floor(v * 10 + 0.5) % 10 end
    local function f2(v) return v and string.format("%.2f", v) or "nil" end
    local function rawFreq(name)
        local d = device(name)
        if not d then return "no device" end
        local ok, v = pcall(function() return d:get_frequency() end)
        if not ok then return "error " .. tostring(v) end
        if tonumber(v) then return string.format("%.0f Hz", tonumber(v)) end
        return tostring(v)
    end
    -- a cockpit parameter list (list_cockpit_params) filtered by a name prefix, or nil
    local function params(prefix)
        local fn
        local E = ctx.Export
        if type(E) == "function" then local ok, t = pcall(E); E = ok and t or nil end
        if type(E) == "table" and type(E.list_cockpit_params) == "function" then fn = E.list_cockpit_params
        elseif type(list_cockpit_params) == "function" then fn = list_cockpit_params end
        if not fn then return nil end
        local ok, txt = pcall(fn)
        if not ok or type(txt) ~= "string" then return nil end
        local out = {}
        for name, v in txt:gmatch("(" .. prefix .. "[%w_]*):%s*([^\n]+)") do out[#out + 1] = name .. " " .. v:gsub("%s+$", "") end
        return #out > 0 and table.concat(out, ", ") or nil
    end

    ------------------------------------------------------------
    -- The sets
    ------------------------------------------------------------
    local D = {}
    D.VHF = { label = "VHF AM", lo = 118e6, hi = 143.975e6, step = 25e3, tol = 5e3, dec = 3, dev = "AM_RADIO",
              example = "124.5", power = { arg = 128, cmd = 3141, on = 0.33, min = 0.2 },
              tx = { cmd = 3241, sel = 3244, arg = 452 }, kind = "comm", fallback = "dials",
              decode = function()
                  local a, b, c, d1, d2 = digit(133), digit(134), digit(136), digit(138), digit(139)
                  if not (a and b and c and d1 and d2) then return nil end
                  local mhz = a * 100 + b * 10 + c + d1 / 10 + d2 / 100
                  if mhz < 100 then return nil end
                  return floor(mhz * 1e6 / 25e3 + 0.5) * 25e3      -- 124.52 on the drums = 124.525
              end,
              dials = { { cmd = 3144, unit = 1e6, name = "MHz dial" }, { cmd = 3142, unit = 25e3, name = "decimals dial" } } }
    D.UHF = { label = "UHF", lo = 225e6, hi = 399.975e6, step = 25e3, tol = 5e3, dec = 3, dev = "UHF_RADIO",
              example = "251", power = { arg = 383, cmd = 3161, on = 0.167, min = 0.08 },
              tx = { cmd = 3243, sel = 3246, arg = 454 }, kind = "comm", fallback = "keypad", floorKhz = true }
    D.FM  = { label = "FM", lo = 30e6, hi = 87.975e6, step = 25e3, tol = 5e3, dec = 3, dev = "FM_RADIO",
              example = "41.3", power = { arg = 272, cmd = 3191, on = 0.25, min = 0.12 },
              tx = { cmd = 3242, sel = 3245, arg = 453 }, kind = "comm", fallback = "presets", nch = 8,
              chan = { cmd = 3192, arg = 273, step = 0.143 } }
    D.ADF = { label = "ADF", adf = true, lo = 150e3, hi = 1799.5e3, step = 500, tol = 600, dev = "ADF",
              example = "525", power = { arg = 178, cmd = 3103, on = 0.33, min = 0.15 },
              rxOnly = true, kind = "adf", fallback = "drums",
              decode = function()
                  local h, t, u, d = digit(158), digit(159), digit(160), digit(161)
                  if not (h and t and u) then return nil end
                  local khz = h * 100 + t * 10 + u + (d or 0) / 10
                  if khz <= 0 then return nil end
                  return floor(khz * 1000 + 0.5)
              end,
              dials = { { cmd = 3105, unit = 100e3, name = "hundreds knob" }, { cmd = 3106, unit = 10e3, name = "tens knob" },
                        { cmd = 3107, unit = 1e3, name = "units knob" } } }
    M.DEFS = D

    local ALIAS = { AM = "VHF", VHFAM = "VHF", TRAP138 = "VHF", TRAP138A = "VHF", ["TRAP138A"] = "VHF",
                    TRA6031 = "UHF", PR4G = "FM", FM1 = "FM", VHFFM = "FM", NAV1 = "ADF" }
    local function norm(radio)
        local s = tostring(radio or ""):upper():gsub("[%s%-]+", "")
        s = ALIAS[s] or s
        return D[s] and s or nil
    end
    M.norm = norm
    function M.label(radio) local r = norm(radio); return r and M.LABELS[r] or tostring(radio) end

    local function fmtHz(def, hz)
        if def.adf then
            if hz % 1000 == 0 then return string.format("%d kHz", floor(hz / 1000)) end
            return string.format("%.1f kHz", hz / 1000)
        end
        return string.format("%.3f MHz", hz / 1e6)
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
        local s = fmtHz(def, def.lo) .. " - " .. fmtHz(def, def.hi)
        if def.nch then s = s .. ", or channels 1 - " .. def.nch end
        return s
    end
    local function snap(def, hz) return floor(hz / def.step + 0.5) * def.step end
    local function inRange(def, hz) return hz ~= nil and hz >= def.lo - 1 and hz <= def.hi + 1 end

    function M.read(radio)
        local r = norm(radio)
        local def = r and D[r]
        if not def then return nil end
        local v, src = getFreq(def.dev), "get_frequency"
        if v and def.floorKhz then v = floor(v / 1000) * 1000 end
        if v and not def.adf then v = floor(v / 1000 + 0.5) * 1000 end
        if v and def.adf then v = floor(v / 100 + 0.5) * 100 end
        -- v1.35: the sets read ~1 kHz high (126001001 Hz): within tol of the 25 kHz grid -> the grid (says 126.000, not 126.001)
        if v and not def.adf and def.step and math.abs(v - snap(def, v)) <= 2000 then v = snap(def, v) end
        if not v and def.decode then
            local ok, x = pcall(def.decode)
            if ok and x then v, src = x, "drums" else src = nil end
        end
        return v, src
    end
    -- v1.01: everything the copilot can see of a set, for the log
    function M.diag(radio)
        local r = norm(radio)
        local def = r and D[r]
        if not def then return "?" end
        local parts = {}
        local cur, src = M.read(r)
        parts[#parts + 1] = "reads " .. (cur and fmtHz(def, cur) or "nil") .. " (" .. tostring(src) .. ")"
        parts[#parts + 1] = "get_frequency(" .. def.dev .. " " .. tostring(devId(def.dev)) .. ") " .. rawFreq(def.dev)
        if r == "VHF" then
            local raw = {}
            for _, n in ipairs({ 133, 134, 136, 138, 139 }) do raw[#raw + 1] = n .. "=" .. f2(argument(n)) end
            local ok, dr = pcall(def.decode)
            parts[#parts + 1] = "drums " .. table.concat(raw, " ") .. " = " .. ((ok and dr) and fmtHz(def, dr) or "?")
            parts[#parts + 1] = "selector 128=" .. f2(argument(128)) .. ", 25/50 kHz 130=" .. f2(argument(130))
                .. ", dials 129=" .. f2(argument(129)) .. " 131=" .. f2(argument(131))
            local p = params("AM_Radio")
            if p then parts[#parts + 1] = "params " .. p end
        elseif r == "ADF" then
            local ok, dr = pcall(def.decode)
            parts[#parts + 1] = "drums = " .. ((ok and dr) and fmtHz(def, dr) or "?") .. ", mode 178=" .. f2(argument(178))
        else
            parts[#parts + 1] = "power arg " .. def.power.arg .. "=" .. f2(argument(def.power.arg))
            if def.chan then parts[#parts + 1] = "channel arg " .. def.chan.arg .. "=" .. f2(argument(def.chan.arg)) end
        end
        return table.concat(parts, ", ")
    end
    function M.readDecoded(radio)
        local def = D[norm(radio) or ""]
        if not (def and def.decode) then return nil end
        local ok, v = pcall(def.decode)
        return ok and v or nil
    end
    function M.isOn(radio)
        local def = D[norm(radio) or ""]
        if not def then return nil end
        local v = argument(def.power.arg)
        if v == nil then return nil end
        return v >= def.power.min
    end
    function M.channel(radio)
        local def = D[norm(radio) or ""]
        if not (def and def.chan) then return nil end
        local v = argument(def.chan.arg)
        if v == nil then return nil end
        return floor(v / def.chan.step + 0.5) + 1
    end

    function M.parse(radio, text)
        local def = D[norm(radio) or ""]
        if not def then return nil, "unknown radio '" .. tostring(radio) .. "' (VHF AM, UHF, FM or ADF)" end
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
            local bare = tonumber(s:match("^(%d)$") or "")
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
    -- Jobs: power -> set_frequency -> fallback -> verify
    ------------------------------------------------------------
    local jobs = {}
    local checks = {}                      -- v1.01: re-read a set TM.POSTCHECK s after it was tuned
    local ORDER = { "VHF", "UHF", "FM", "ADF", "ICS" }
    local learnedSign = {}                 -- dial cmd -> +1 / -1 (which way a +0.1 click turns)
    M.learnedSign = learnedSign

    function M.busy(radio)
        if radio == nil then return next(jobs) ~= nil end
        local r = norm(radio) or tostring(radio):upper()
        return jobs[r] ~= nil
    end
    local function setStatus(r, s) M.statusOf[r] = s; M.status = s end
    local function callback(job, ok, hz, msg)
        if job.cb then
            local okc, err = pcall(job.cb, ok, hz, msg)
            if not okc then log("done callback failed: " .. tostring(err)) end
        end
    end

    local tunedVoice
    local function readBack(kind, hz)
        if tunedVoice == nil then
            tunedVoice = false
            local path = ctx.tunedVoicePath
            if not path then
                local src = (debug.getinfo(1, "S").source or ""):gsub("^@", "")
                local sep = src:find("\\", 1, true) and "\\" or "/"
                local dir = src
                for _ = 1, 4 do dir = dir and dir:match("^(.*)[\\/][^\\/]+$") end
                path = dir and (dir .. sep .. "Common" .. sep .. "Radio" .. sep .. "TunedVoice.lua")
            end
            local ok, T = pcall(dofile, path)
            if ok and type(T) == "table" then tunedVoice = T
            else log("tuned voice: " .. tostring(path) .. " not loaded (" .. tostring(T) .. ") - text only") end
        end
        if tunedVoice then
            local ok, err = pcall(tunedVoice.say, ctx, kind, hz, 3)
            if not ok then log("tuned voice error: " .. tostring(err)) end
        end
    end

    local function finish(job, ok, hz, msg)
        jobs[job.radio] = nil
        job.done = true
        local def = job.def
        if ok then
            local what = (job.ch and ("channel " .. job.ch .. (hz and (", " .. fmtHz(def, hz)) or "")))
                or fmtHz(def, hz or job.target)
            if job.foundCh then what = what .. " (preset channel " .. job.foundCh .. ")" end
            setStatus(job.radio, def.label .. " " .. what)
            log(job.radio .. ": tuned " .. what .. " by " .. tostring(job.how) .. " - after: " .. M.diag(job.radio))
            if job.target and not job.noPost then
                checks[#checks + 1] = { radio = job.radio, target = job.target, label = job.label, at = now() + TM.POSTCHECK,
                                        retuned = job.retune }
            end
            say("Copilot: " .. def.label .. " tuned to " .. what .. (job.label and (" - " .. job.label) or ""), 6)
            if hz then readBack(def.kind, hz) end
            callback(job, true, hz, what)
        else
            setStatus(job.radio, def.label .. ": not tuned (" .. msg .. ")")
            log(job.radio .. ": failed: " .. msg)
            say("Copilot: couldn't tune the " .. def.label .. " - " .. msg, 8)
            callback(job, false, M.read(job.radio), msg)
        end
    end

    local function matches(job, hz)
        if not hz then return false end
        if job.ch then return M.channel(job.radio) == job.ch end
        return abs(hz - job.target) <= job.def.tol
    end

    local STEP = {}
    function STEP.power(job, t)
        local def = job.def
        local on = M.isOn(job.radio)
        if on ~= false then job.phase = job.ch and "presets" or "setfreq"; return end
        if not job.powerAt then
            if cfg.radioPowerOn == false then return finish(job, false, nil, "it's switched off (radioPowerOn = false)") end
            log(job.radio .. ": switching on (" .. def.power.cmd .. " = " .. def.power.on .. ")")
            click(def.power.cmd, def.power.on)
            job.powerAt = t
            return
        end
        if t - job.powerAt > TM.POWER_WAIT then return finish(job, false, nil, "it doesn't switch on") end
    end
    function STEP.setfreq(job, t)
        local def = job.def
        if not job.sfAt then
            local cur = M.read(job.radio)
            if matches(job, cur) then job.how = "already set"; job.phase, job.cfAt = "confirm", nil; return end
            if job.radio == "VHF" and cfg.radioVhfSetFrequency ~= true then
                -- v1.01: set_frequency puts the radio on it but leaves the drums / display (Toni's v1.33 log:
                -- "ext_set_frequency not implemented, used direct set", drums stayed 124.000)
                log("VHF: tuning by the dials (set_frequency skipped - it doesn't move the drums)")
                job.phase = def.fallback
                return
            end
            local d = device(def.dev)
            local ok, err = false, "no device"
            if d then ok, err = pcall(function() return d:set_frequency(job.target) end) end
            log(string.format("%s: set_frequency(%d) %s", job.radio, job.target, ok and "called" or ("failed: " .. tostring(err))))
            job.sfAt = t
            if not ok then job.phase = def.fallback end
            return
        end
        local cur = M.read(job.radio)
        if matches(job, cur) then
            job.how = "set_frequency"
            log(job.radio .. ": set_frequency shows - " .. M.diag(job.radio))
            job.phase, job.cfAt = "confirm", nil
            return
        end
        if t - job.sfAt >= TM.VERIFY_MAX then
            log(job.radio .. ": set_frequency didn't show (reads " .. tostring(cur) .. ") - " .. def.fallback .. "; " .. M.diag(job.radio))
            job.phase = def.fallback
        end
    end
    -- UHF keypad: six digits of the kHz, then VLD
    local KEY = { ["0"] = 3175, ["1"] = 3166, ["2"] = 3167, ["3"] = 3168, ["4"] = 3169, ["5"] = 3170,
                  ["6"] = 3171, ["7"] = 3172, ["8"] = 3173, ["9"] = 3174, VLD = 3163 }
    function STEP.keypad(job, t)
        if not job.keys then
            job.keys = {}
            for ch in string.format("%06d", floor(job.target / 1000 + 0.5)):gmatch("%d") do job.keys[#job.keys + 1] = ch end
            job.keys[#job.keys + 1] = "VLD"
            job.ki, job.kAt = 1, t - 1
            log(job.radio .. ": keypad " .. table.concat(job.keys, "-"))
        end
        if t - job.kAt < TM.KEY then return end
        job.kAt = t
        if job.down then click(KEY[job.down], 0); job.down = nil; job.ki = job.ki + 1; return end
        local k = job.keys[job.ki]
        if k then click(KEY[k], 1); job.down = k; return end
        job.phase, job.vAt, job.how = "verify", t, "keypad"
    end
    -- closed-loop dials (VHF AM dials, ADF Nav 1 knobs), unit by unit
    -- v1.01: the reading the loop works on - the radio's frequency, or the drums if the radio's doesn't follow the dials
    local function loopRead(job)
        if job.forceDrums then return M.readDecoded(job.radio) end
        return M.read(job.radio)
    end
    local function resetDial(job) job.di, job.last, job.lastErr, job.flipped, job.still, job.rewound = 1, nil, nil, nil, 0, nil end
    function STEP.dials(job, t)
        local def = job.def
        if job.dAt and t - job.dAt < TM.DIAL then return end
        local cur = loopRead(job)
        if def.adf and not cur then return finish(job, false, nil, "the ADF drums can't be read") end
        if not cur then return finish(job, false, nil, "the frequency drums can't be read") end
        if not def.adf then cur = snap(def, cur) end         -- v1.01: on the 25 kHz grid, never floor a 118.0999
        if def.adf and job.target >= 1000e3 and not M.readDecoded(job.radio) then
            return finish(job, false, cur, "set_frequency didn't take it and the knobs only reach below 1000 kHz")
        end
        if not job.dialLog then
            job.dialLog = true
            log(job.radio .. ": dials from " .. fmtHz(def, cur) .. " to " .. fmtHz(def, job.target) .. " - before: " .. M.diag(job.radio))
        end
        -- v1.01: act on a steady reading only. After a click wait for it to move (up to TM.MOVE_WAIT), then for it to
        -- stay put TM.STEADY. v1.00 read every 0.3 s whatever the drums were doing, so a lagging reading made it click
        -- again (overshoot), flip the learned sign, and stop on a passing value - one 25 kHz step off.
        if job.clickAt and cur == job.preClick and t - job.clickAt < TM.MOVE_WAIT then return end
        if cur ~= job.seen then job.seen, job.seenAt = cur, t; return end
        if t - job.seenAt < TM.STEADY then return end
        job.clickAt = nil
        if matches(job, cur) then job.how = job.how or "dials"; job.phase, job.cfAt = "confirm", nil; return end
        job.di = job.di or 1
        local dl = def.dials[job.di]
        if not dl and not job.rewound then          -- a later dial carried into an earlier one: once more
            job.rewound, job.di = true, 1
            return
        end
        if not dl then return finish(job, false, cur, "the dials didn't reach it (reads " .. fmtHz(def, cur) .. ")") end
        local above = (dl.unit >= 1e6) and 1e9 or (def.dials[job.di - 1] and def.dials[job.di - 1].unit or 1e9)
        local function part(hz) return floor((hz % above) / dl.unit + 1e-6) end
        -- a dial that wraps round (the 25 kHz decimals: 40 steps in the MHz) goes the short way,
        -- and a step across the wrap counts as one step, not 39
        local n = (above < 1e9) and floor(above / dl.unit + 0.5) or nil
        local function wrap(x)
            if not n then return x end
            x = x % n
            if x > n / 2 then x = x - n end
            return x
        end
        local err = wrap(part(job.target) - part(cur))
        if job.last and job.lastErr then
            local moved = wrap(job.lastErr - err)
            if moved == 0 then
                job.still = (job.still or 0) + 1
                if job.still >= 3 then
                    if job.radio == "VHF" and not job.forceDrums and M.readDecoded(job.radio) then
                        job.forceDrums, job.still, job.seen, job.last, job.lastErr = true, 0, nil, nil, nil
                        log("VHF: get_frequency doesn't follow the " .. dl.name .. " - closing the loop on the drums; " .. M.diag(job.radio))
                        return
                    end
                    return finish(job, false, cur, "the " .. dl.name .. " doesn't move")
                end
            else
                job.still = 0
                if (moved > 0) ~= (job.last > 0) and not job.flipped then
                    learnedSign[dl.cmd] = -(learnedSign[dl.cmd] or 1); job.flipped = true
                    log(job.radio .. ": " .. dl.name .. " turns the other way - sign " .. learnedSign[dl.cmd])
                end
            end
        end
        if err == 0 then job.di, job.last, job.lastErr, job.flipped, job.still = job.di + 1, nil, nil, nil, 0; return end
        job.clicks = (job.clicks or 0) + 1
        if job.clicks > 120 then return finish(job, false, cur, "too many dial clicks (reads " .. fmtHz(def, cur) .. ")") end
        local dir = (err > 0 and 1 or -1)
        local v = 0.1 * dir * (learnedSign[dl.cmd] or 1)
        log(string.format("%s: %s %+.1f (%d = %.1f), reads %s, %d step(s) to go", job.radio, dl.name, v > 0 and 0.1 or -0.1,
            dl.cmd, v, fmtHz(def, cur), abs(err)))
        click(dl.cmd, v)
        job.last, job.lastErr, job.dAt, job.clickAt, job.preClick = dir, err, t, t, cur
    end
    -- v1.01: got there - read again after TM.SETTLE; moved off -> more clicks (twice at most); the radio's frequency
    -- and the drums compared and logged
    function STEP.confirm(job, t)
        local def = job.def
        if not job.cfAt then job.cfAt = t; return end
        if t - job.cfAt < TM.SETTLE then return end
        local cur = M.read(job.radio)
        if not matches(job, cur) then
            job.reconfirm = (job.reconfirm or 0) + 1
            log(string.format("%s: moved off after %s (reads %s) - %s", job.radio, tostring(job.how), cur and fmtHz(def, cur) or "nil",
                M.diag(job.radio)))
            if job.reconfirm > 2 or not def.dials then
                return finish(job, false, cur, "it doesn't stay on " .. fmtHz(def, job.target) .. " (reads "
                    .. (cur and fmtHz(def, cur) or "nothing") .. ")")
            end
            resetDial(job); job.seen, job.clickAt, job.how = nil, nil, "dials"
            job.phase = "dials"
            return
        end
        if job.radio == "VHF" then
            local dr = M.readDecoded("VHF")
            local dev = getFreq(def.dev)
            if dr and dev and abs(dr - floor(dev / 1000 + 0.5) * 1000) > def.tol then
                log(string.format("VHF: WARNING the radio is on %s but the drums show %s - %s", fmtHz(def, floor(dev / 1000 + 0.5) * 1000),
                    fmtHz(def, dr), M.diag("VHF")))
            end
        end
        return finish(job, true, cur)
    end
    STEP.drums = STEP.dials
    -- FM presets: wanted channel, or search the 8 channels for the frequency
    function STEP.presets(job, t)
        local def = job.def
        local c = def.chan
        if job.ch then
            if not job.cAt then click(c.cmd, (job.ch - 1) * c.step); job.cAt = t; return end
            if t - job.cAt < TM.CH then return end
            if M.channel(job.radio) == job.ch then job.how = "channel selector"; return finish(job, true, M.read(job.radio)) end
            return finish(job, false, nil, "the channel selector didn't move to " .. job.ch)
        end
        job.pc = job.pc or 0
        if job.cAt and t - job.cAt < TM.CH then return end
        if job.cAt then
            local cur = M.read(job.radio)
            if matches(job, cur) then job.how, job.foundCh = "presets", job.pc; return finish(job, true, cur) end
        end
        job.pc = job.pc + 1
        if job.pc > def.nch then
            if job.startCh then click(c.cmd, (job.startCh - 1) * c.step) end
            return finish(job, false, nil, "no FM preset has " .. fmtHz(def, job.target)
                .. " (the PR4G only tunes its 8 mission-editor presets)")
        end
        click(c.cmd, (job.pc - 1) * c.step)
        job.cAt = t
    end
    function STEP.verify(job, t)
        local cur = M.read(job.radio)
        if matches(job, cur) then return finish(job, true, cur) end
        if t - job.vAt >= TM.VERIFY_MAX then
            return finish(job, false, cur, "it reads " .. (cur and fmtHz(job.def, cur) or "nothing") .. " after the " .. tostring(job.how))
        end
    end

    function M.tune(radio, hz, label, cb, retune)
        local r = norm(radio)
        local def = r and D[r]
        local function refuse(msg)
            say("Copilot: " .. msg, 8)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        if not def then return refuse("unknown radio '" .. tostring(radio) .. "' (VHF AM, UHF, FM or ADF)") end
        local want, err, note
        if type(hz) == "number" then
            if isChan(def, hz) then want = hz
            else
                want = snap(def, hz)
                if not inRange(def, want) then err = fmtHz(def, hz) .. " is outside the " .. def.label .. " range (" .. rangeText(def) .. ")"
                elseif abs(want - hz) > 1 and not def.adf then note = fmtHz(def, hz) .. " is between the 25 kHz steps" end
            end
        else
            want, err = M.parse(r, hz)
        end
        if err or not want then return refuse((err or "no frequency") .. " - not tuned") end
        if not device(def.dev) and not device("SYNC_CONTROLS") then
            return refuse("can't reach the " .. def.label .. " radio (are you in the Gazelle?)")
        end
        local keep = {}
        for _, c in ipairs(checks) do if c.radio ~= r then keep[#keep + 1] = c end end
        checks = keep
        local old = jobs[r]
        if old then
            jobs[r] = nil; old.done = true
            log(r .. ": tuning to " .. fmt(def, old.want) .. " replaced by " .. fmt(def, want))
            callback(old, false, M.read(r), "replaced by a new request")
        end
        local job = { radio = r, def = def, want = want, label = label, cb = cb, phase = "power", startCh = M.channel(r),
                      retune = retune }
        if isChan(def, want) then job.ch = want else job.target = want end
        jobs[r] = job
        setStatus(r, def.label .. ": tuning to " .. fmt(def, want) .. "...")
        say("Copilot: tuning the " .. def.label .. " to " .. fmt(def, want) .. (note and (" (" .. note .. ")") or "")
            .. (label and (" (" .. label .. ")") or ""), 4)
        log(string.format("%s: tune request %s, reads %s, %s - before: %s", r, fmt(def, want), tostring(M.read(r)),
            M.isOn(r) == nil and "on/off unknown" or (M.isOn(r) and "on" or "off"), M.diag(r)))
        return true
    end

    function M.stop(radio)
        local r = norm(radio) or (radio and tostring(radio):upper())
        for _, k in ipairs(r and { r } or ORDER) do
            local job = jobs[k]
            if job then jobs[k] = nil; job.done = true; callback(job, false, nil, "stopped") end
        end
    end

    ------------------------------------------------------------
    -- Transmit selector (pilot intercom IC1 push buttons)
    ------------------------------------------------------------
    local function icsArgs()
        return string.format("args 452 VHF %s, 453 FM %s, 454 UHF %s", f2(argument(452)), f2(argument(453)), f2(argument(454)))
    end
    -- v1.01: the IC1 push buttons are a radio-button group - press the wanted one (press 1 + release 0), once, if it
    -- isn't in already; never click the others (they come out by themselves)
    function M.setTransmit(radio, cb)
        local r = norm(radio)
        local function no(msg)
            say("Copilot: " .. msg, 6)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        if not r then return no("unknown radio '" .. tostring(radio) .. "'") end
        if D[r].rxOnly then return no("the " .. D[r].label .. " is receive only - transmit selector left where it is") end
        if not device("SYNC_CONTROLS") then return no("can't reach the intercom (are you in the Gazelle?)") end
        if jobs.ICS then callback(jobs.ICS, false, nil, "replaced by a new request"); jobs.ICS = nil end
        local tx = D[r].tx
        log("ICS: transmit on " .. r .. " requested - before: " .. icsArgs())
        jobs.ICS = { radio = "ICS", target = r, tx = tx, cb = cb, step = "check", msg = "transmitting on the " .. D[r].label }
        return true
    end
    local function icsStep(job, t)
        local tx = job.tx
        local function done(ok, msg)
            jobs.ICS = nil
            if ok then setStatus("ICS", "Intercom: " .. msg) end
            say("Copilot: " .. msg, ok and 5 or 8)
            callback(job, ok, nil, msg)
        end
        if job.step == "release" then
            if t - job.at < TM.KEY then return end
            click(job.cmd, 0)
            log(string.format("ICS: %s button released (%d = 0)", job.target, job.cmd))
            job.step, job.at = "wait", t
            return
        end
        if job.step == "wait" then
            if t - job.at < TM.TX * 2 then return end
            job.step = "check"
            log("ICS: after " .. job.cmd .. " = 1 / 0: " .. icsArgs())
        end
        local pos = argument(tx.arg)
        if pos == nil then
            if job.sent then log("ICS: arg " .. tx.arg .. " can't be read - assuming the press took"); return done(true, job.msg) end
            log("ICS: arg " .. tx.arg .. " can't be read - pressing " .. tx.cmd .. " once")
        elseif pos > 0.5 then
            log("ICS: " .. job.target .. " button in" .. (job.sent and "" or " already - nothing pressed") .. " - " .. icsArgs())
            return done(true, job.msg)
        end
        job.sent = (job.sent or 0) + 1
        local cmd = (job.sent == 1) and tx.cmd or (job.sent == 2 and tx.sel) or nil
        if not cmd or (pos == nil and job.sent > 1) then
            return done(false, "the intercom " .. D[job.target].label .. " button didn't go in (pressed " .. tx.cmd .. " and "
                .. tx.sel .. ", arg " .. tx.arg .. " = " .. f2(pos) .. ")")
        end
        log(string.format("ICS: %s button press (%d = 1, %s) - before: %s", job.target, cmd,
            job.sent == 1 and "the cockpit button" or "the keybind Radio Select command", icsArgs()))
        click(cmd, 1)
        job.cmd, job.step, job.at = cmd, "release", t
    end

    local function postChecks(t)
        local keep = {}
        for _, c in ipairs(checks) do
            if t < c.at then keep[#keep + 1] = c
            else
                local def = D[c.radio]
                local cur = M.read(c.radio)
                local ok = cur ~= nil and abs(cur - c.target) <= def.tol
                log(string.format("%s: %.0f s after tuning %s: %s - %s", c.radio, TM.POSTCHECK, fmtHz(def, c.target),
                    ok and "still on it" or "MOVED OFF", M.diag(c.radio)))
                if not ok and not c.retuned and not jobs[c.radio] then
                    say("Copilot: the " .. def.label .. " moved off " .. fmtHz(def, c.target) .. " (reads "
                        .. (cur and fmtHz(def, cur) or "nothing") .. ") - tuning again", 6)
                    M.tune(c.radio, c.target, c.label, nil, true)
                end
            end
        end
        checks = keep
    end
    function M.frame()
        if next(jobs) == nil and #checks == 0 then return end
        local t = now()
        if #checks > 0 then
            local okP, errP = pcall(postChecks, t)
            if not okP then checks = {}; log("post-check error: " .. tostring(errP)) end
        end
        for _, k in ipairs(ORDER) do
            local job = jobs[k]
            if job then
                local ok, err = pcall(function()
                    if k == "ICS" then icsStep(job, t) else STEP[job.phase](job, t) end
                end)
                if not ok then
                    log(k .. ": tuning error: " .. tostring(err))
                    if jobs[k] == job then jobs[k] = nil; callback(job, false, nil, "internal error: " .. tostring(err)) end
                end
            end
        end
    end

    ------------------------------------------------------------
    -- Airfield frequencies (Common\Radio\MapRadio.lua, as the other aircraft)
    ------------------------------------------------------------
    local radioCache = {}
    local mapRadio
    local function findMapRadio()
        if mapRadio ~= nil then return mapRadio end
        local path = ctx.mapRadioPath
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
    local function classify(hz)
        if hz >= D.UHF.lo and hz <= D.UHF.hi + 1 then return "uhf" end
        if hz >= D.VHF.lo and hz <= D.VHF.hi + 1 then return "vhf" end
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
                for _, band in ipairs({ 2, 3, 1, 0 }) do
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
    function M.airfieldFreqs(id)
        local list, err = loadRadioList()
        local e = list and tonumber(id) and list[tonumber(id)]
        if not e then return nil, err or ("no frequencies listed for airfield " .. tostring(id)) end
        return { vhf = e.vhf, uhf = e.uhf, fm = e.fm, callsign = e.callsign }
    end
    local tunedSeen = {}
    -- bits: 1 VHF AM, 2 UHF, 4 FM on the airfield's frequency (within 5 kHz, not off); 9 = none listed
    function M.tunedTo(id)
        local e = M.airfieldFreqs(id)
        if not e or not (e.vhf or e.uhf or e.fm) then return 9 end
        local bits = 0
        local function check(radio, hz, bit)
            if not hz then return end
            local cur = M.read(radio)
            local on = M.isOn(radio)
            local yes = cur ~= nil and abs(cur - hz) <= 5000 and on ~= false
            if yes then bits = bits + bit end
            -- v1.01: say why, when it changes
            local key = tostring(id) .. ":" .. radio
            local sig = (yes and "yes" or "no") .. ":" .. tostring(cur) .. ":" .. tostring(on)
            if tunedSeen[key] ~= sig then
                tunedSeen[key] = sig
                log(string.format("tunedTo airfield %s: %s wants %s - %s%s", tostring(id), radio, fmtHz(D[radio], hz),
                    yes and "on it" or ("not on it" .. (on == false and " (switched off)" or "")), " - " .. M.diag(radio)))
            end
        end
        check("VHF", e.vhf, 1); check("UHF", e.uhf, 2); check("FM", e.fm, 4)
        return bits
    end
    local AF = { { "VHF", "vhf", "VHF AM" }, { "UHF", "uhf", "UHF" }, { "FM", "fm", "FM" } }
    function M.tuneAirfield(radio, id, name, cb)
        local r = norm(radio)
        local e, err = M.airfieldFreqs(id)
        name = (name and name ~= "") and name or (e and e.callsign) or ("airfield " .. tostring(id))
        local function none(msg)
            say("Copilot: " .. msg, 8)
            if cb then pcall(cb, false, nil, msg) end
            return false
        end
        if not r then return none("unknown radio '" .. tostring(radio) .. "'") end
        if D[r].adf then return none("no ADF frequency is listed for " .. name) end
        if not e then return none("no radio frequencies found for " .. name .. (err and (" (" .. err .. ")") or "")) end
        local others = {}
        for _, a in ipairs(AF) do
            if a[1] ~= r and e[a[2]] then others[#others + 1] = a[3] .. " " .. string.format("%.3f MHz", e[a[2]] / 1e6) end
        end
        local extra = #others > 0 and (" (" .. table.concat(others, ", ") .. ")") or ""
        local def = D[r]
        local hz = e[r:lower()]
        if not hz then return none(name .. " has no " .. def.label .. " frequency" .. extra) end
        say("Copilot: " .. name .. " " .. def.label .. " " .. fmtHz(def, hz) .. extra, 8)
        return M.tune(r, hz, name, cb)
    end

    function M.missionStart()
        jobs, checks, tunedSeen = {}, {}, {}
        radioCache = {}
        M.status, M.statusOf = "", {}
    end
    function M.missionStop()
        M.stop()
        jobs, checks = {}, {}
        M.status, M.statusOf = "", {}
    end

    return M
end
