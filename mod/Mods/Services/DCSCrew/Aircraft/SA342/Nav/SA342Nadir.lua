----------------------------------------------------------------
-- DCSCrew SA342Nadir.lua  v1.00 (DCSCrew v1.35 candidate, Gazelle project)
-- Wheel / menu Radio > "NADIR to Current": the copilot keys the current
-- navigation point (the active DCT Marker / DCT Waypoint / Divert target of the
-- copilot script) into the NADIR as BUT 9 ("the copilot's point"). Only when the
-- item is selected - never automatically. BUT 1-8 are never touched.
-- Hooks/GUI environment, sandbox-first (SP, host and MP client): cockpit args,
-- list_cockpit_params / list_indication and performClickableAction on the NADIR
-- device only, nothing in the mission.
--
-- make(ctx) -> N. ctx: log, now, config, getDevice(id), argument(n), Export (table
-- or function), devices (P.devices), say(msg, sec), voice(file).
-- N.request(lat, lon, name) - start; N.frame() - every frame; N.busy();
-- N.missionStart(); N.missionStop(); N.keysFor(lat, lon) (the planned keys, tests);
-- N.dm(v) (degrees, minutes, tenths, rounded to 0.1 min); N.status.
--
-- Procedure (Chuck's DCS SA-342 Gazelle guide, 2.4 "How to Create & Track a But"):
--   mode TERRE, parameter BUT; the BUT number key (9), ENT; EFF until line 1 is
--   empty; N (2) / S (8), latitude DDMMt; DOWN; EFF until line 2 is empty;
--   E (6) / W (4), longitude DDMMt / DDDMMt; ENT.
--
-- Cockpit (Polychop Cockpit\Scripts): device NADIR 22 (devices.lua), commands
-- 3000 + Button_n (command_defs.lua), clickabledata.lua:81-104:
--   Button_1  NADIR_BRT Off/Brightness  arg 330 (axis; 0 = off - ASSUMED)
--   Button_2  NADIR_DOPPLER Mode        arg 331, 6 positions step 0.2:
--             ARRET 0, VEILLE 0.2, TERRE 0.4 (Macro_sequencies.lua sends 0.2
--             "NADIR - VEILLE" and 0.4 "NADIR - TERRE"), MER 0.6, ANEMO 0.8, TEST 1.0
--   Button_3  NADIR_VENT Parameter      arg 332, 6 positions step 0.2: VENT, C.M DEC,
--             V.S DER, TPS CAP, P.P, BUT clockwise on the panel (guide p. 255) -
--             ASSUMED BUT = 1.0 (cfg nadirButArg)
--   Button_4 ENT, 8 DOWN, 9 "0", 10-18 "1"-"9", 23 EFF (default_button: 1 on
--   press, 0 on release). Keys N = 2, S = 8, E = 6, W = 4 (the panel, guide).
-- Display (NADIR\Main_page.lua element_params): line 1 B_centmille .. B_unit (+ _vis),
--   hemisphere A_N_vis / A_S_vis; line 2 D_*, C_E_vis / C_W_vis; BUT number F_dix /
--   F_unit; cautions E_ERR_vis, E_NAV_vis, E_AIR_vis, E_PANNE_vis (guide 2.2: ERR,
--   AIR and NAV go out when the alignment is complete, ~70 s in VEILLE).
--
-- NOT TESTED IN DCS. ASSUMED, all logged so Toni's dcs.log settles them:
--   * performClickableAction(3002 / 3003, value) sets the knob to that position
--     (as the module's own macros do); the arg is read back after each turn;
--   * list_cockpit_params() shows the NADIR element params above (name:value);
--     else list_indication(n) (index cfg nadirIndication, else 0-20 searched);
--   * aligned = mode not ARRET, brightness > 0 and none of the cautions in
--     cfg nadirAlignCautions (ERR, NAV, PANNE) lit; unreadable -> cfg
--     nadirUnknownAlign "enter" (default: go on, said in the log) or "refuse";
--   * the line clears with EFF one digit at a time: EFF until the line's digits
--     are out, then one more if the N / S / E / W letter still shows (closed loop,
--     up to cfg nadirEffMax 10), else cfg nadirEffCount 8 when it can't be read;
--   * the longitude takes 2 degree digits below 100 deg ("41525", the guide) and
--     3 from 100 (Nevada "115123"); cfg nadirLonDigits 3 = always 3;
--   * the keys are cfg nadirKeys (a table name -> command) over the defaults.
-- Every press is logged ("NADIR: key EFF (3023) 1/0"), the args / params before
-- and after, the knob positions before and after, and the readback.
----------------------------------------------------------------
return function(ctx)
    local N = { VERSION = "1.00", status = "" }
    local cfg = ctx.config or {}
    local floor, abs = math.floor, math.abs
    local BUT = 9                                     -- the copilot's point; BUT 1-8 never touched

    local TM = { KEY = 0.12, GAP = 0.15, KNOB = 0.8, ENT = 0.5, READ = 0.8 }
    if type(cfg.nadirTiming) == "table" then
        for k, v in pairs(cfg.nadirTiming) do if TM[k] and tonumber(v) then TM[k] = tonumber(v) end end
    end
    local ARG = { BRT = 330, MODE = 331, PARAM = 332 }
    local MODE_NAMES = { [0] = "ARRET", "VEILLE", "TERRE", "MER", "ANEMO", "TEST SOL" }
    local PARAM_NAMES = { [0] = "VENT", "C.M DEC", "V.S DER", "TPS CAP", "P.P", "BUT" }
    local TERRE = tonumber(cfg.nadirTerreArg) or 0.4
    local BUTPOS = tonumber(cfg.nadirButArg) or 1.0
    local KEYS = { ENT = 3004, DES = 3005, AUX = 3006, IC = 3007, DOWN = 3008, ["0"] = 3009, EFF = 3023 }
    for d = 1, 9 do KEYS[tostring(d)] = 3009 + d end
    KEYS.N, KEYS.S, KEYS.E, KEYS.W = KEYS["2"], KEYS["8"], KEYS["6"], KEYS["4"]
    if type(cfg.nadirKeys) == "table" then
        for k, v in pairs(cfg.nadirKeys) do if tonumber(v) then KEYS[tostring(k)] = tonumber(v) end end
    end
    N.KEYS = KEYS
    local CMD_MODE, CMD_PARAM = 3002, 3003
    local CAUTIONS = type(cfg.nadirAlignCautions) == "table" and cfg.nadirAlignCautions
        or { "E_ERR_vis", "E_NAV_vis", "E_PANNE_vis" }
    local EFF_MAX = tonumber(cfg.nadirEffMax) or 10
    local EFF_COUNT = tonumber(cfg.nadirEffCount) or 8

    local function now() local ok, t = pcall(ctx.now); return ok and tonumber(t) or 0 end
    local function log(s) pcall(ctx.log, "SA342Nadir: " .. s) end
    local function say(msg, sec) if ctx.say then pcall(ctx.say, msg, sec or 8) else log(msg) end end
    local function voice(f) if ctx.voice then pcall(ctx.voice, f) end end
    local function devId()
        local t = ctx.devices
        return (type(t) == "table" and tonumber(t.NADIR)) or tonumber(cfg.nadirDevice) or 22
    end
    local function device()
        if not ctx.getDevice then return nil end
        local ok, d = pcall(ctx.getDevice, devId())
        return (ok and d) or nil
    end
    local function argument(n)
        if not ctx.argument then return nil end
        local ok, v = pcall(ctx.argument, n)
        return ok and tonumber(v) or nil
    end
    local function click(cmd, value)
        local d = device()
        if not d then log("NADIR device " .. devId() .. " not available for command " .. cmd); return false end
        local ok, err = pcall(function() return d:performClickableAction(cmd, value) end)
        if not ok then log("command " .. cmd .. " = " .. tostring(value) .. " failed: " .. tostring(err)) end
        return ok
    end
    local function E()
        local Ex = ctx.Export
        if type(Ex) == "function" then local ok, t = pcall(Ex); Ex = ok and t or nil end
        return type(Ex) == "table" and Ex or nil
    end
    local function f2(v) return v and string.format("%.2f", v) or "nil" end
    local function pos(v) return v and floor(v / 0.2 + 0.5) or nil end

    ------------------------------------------------------------
    -- coordinates: degrees -> deg, min, tenths (rounded to 0.1 min, 59.95 -> next degree)
    ------------------------------------------------------------
    function N.dm(v)
        local t = floor(abs(v) * 600 + 0.5)
        return floor(t / 600), floor((t % 600) / 10), t % 10
    end
    local function lonDigits(d) return (d >= 100 or tonumber(cfg.nadirLonDigits) == 3) and 3 or 2 end
    function N.text(lat, lon)        -- "41 55.9 North, 041 52.6 East"
        local a, b, c = N.dm(lat)
        local x, y, z = N.dm(lon)
        return string.format("%02d %02d.%d %s, %03d %02d.%d %s", a, b, c, lat >= 0 and "North" or "South",
            x, y, z, lon >= 0 and "East" or "West")
    end
    function N.digits(lat, lon)      -- "41559", "41526" / "115123"
        local a, b, c = N.dm(lat)
        local x, y, z = N.dm(lon)
        return string.format("%02d%02d%d", a, b, c), string.format("%0" .. lonDigits(x) .. "d%02d%d", x, y, z)
    end
    -- the planned key list (no knobs): { { key = "9" }, ..., { eff = 1 } marks the EFF loops }
    function N.keysFor(lat, lon)
        local la, lo = N.digits(lat, lon)
        local k = { tostring(BUT), "ENT", "EFF*", lat >= 0 and "N" or "S" }
        for c in la:gmatch("%d") do k[#k + 1] = c end
        k[#k + 1] = "DOWN"; k[#k + 1] = "EFF*"; k[#k + 1] = lon >= 0 and "E" or "W"
        for c in lo:gmatch("%d") do k[#k + 1] = c end
        k[#k + 1] = "ENT"
        return k
    end

    ------------------------------------------------------------
    -- the display: cockpit params, else list_indication
    ------------------------------------------------------------
    local function cockpitParams()
        local Ex = E()
        local fn = (Ex and type(Ex.list_cockpit_params) == "function" and Ex.list_cockpit_params)
            or (type(list_cockpit_params) == "function" and list_cockpit_params) or nil
        if not fn then return nil end
        local ok, txt = pcall(fn)
        if not ok or type(txt) ~= "string" or txt == "" then return nil end
        local P, n = {}, 0
        for name, v in txt:gmatch("([%w_]+):%s*([^\n]*)") do
            v = v:gsub("%s+$", ""):gsub('^"(.*)"$', "%1")
            P[name] = v; n = n + 1
        end
        return n > 0 and P or nil
    end
    local indIdx = tonumber(cfg.nadirIndication)
    local function indication()
        local Ex = E()
        local fn = (Ex and type(Ex.list_indication) == "function" and Ex.list_indication)
            or (type(list_indication) == "function" and list_indication) or nil
        if not fn then return nil end
        local function get(i) local ok, s = pcall(fn, i); return ok and type(s) == "string" and s or nil end
        if indIdx then return get(indIdx), indIdx end
        for i = 0, 20 do
            local s = get(i)
            if s and (s:find("\nF_unit\n", 1, true) or s:find("\nDixMille\n", 1, true) or s:find("\nnGEL\n", 1, true)
                      or s:find("\nPILE\n", 1, true)) then
                indIdx = i
                log("NADIR display found at list_indication(" .. i .. ")")
                return s, i
            end
        end
        return nil
    end
    -- list_indication text -> { name = value } (blocks "-----\nname\nvalue\n")
    local function parseInd(s)
        local t = {}
        if not s then return t end
        for name, val in s:gmatch("%-%-%-+\n([^\n]+)\n([^\n]*)") do t[name] = val end
        return t
    end
    local SLOTS_B = { "centmille", "dixmille", "mille", "cent", "dix", "unit" }
    local IND_B = { "CentMille", "DixMille", "Mille", "Cent", "Dix", "Unit" }
    local function on(P, name) local v = P and tonumber(P[name]); return v ~= nil and v > 0.5 end
    -- what the display shows: { line1 = "N 41559", line2 = "E 041526", but = "9", cautions = { ERR = true }, src }
    function N.display()
        local P = cockpitParams()
        local r = { cautions = {} }
        local function line(pre, hemis)
            local s, any = "", false
            for _, sl in ipairs(SLOTS_B) do
                local v, vis = P[pre .. "_" .. sl], P[pre .. "_" .. sl .. "_vis"]
                if v ~= nil then any = true end
                if v ~= nil and (vis == nil or (tonumber(vis) or 0) > 0.5) then s = s .. tostring(v):gsub("%s", "") end
            end
            if not any then return nil end
            local h = ""
            for _, hv in ipairs(hemis) do if on(P, hv[1]) then h = hv[2] end end
            return (h ~= "" and (h .. " ") or "") .. s
        end
        if P then
            r.src = "params"
            r.line1 = line("B", { { "A_N_vis", "N" }, { "A_S_vis", "S" } })
            r.line2 = line("D", { { "C_E_vis", "E" }, { "C_W_vis", "W" } })
            local fd, fu = P.F_dix, P.F_unit
            if fu ~= nil then
                r.but = ((fd and on(P, "F_dix_vis")) and tostring(fd) or "") .. ((P.F_unit_vis == nil or on(P, "F_unit_vis")) and tostring(fu) or "")
                r.but = r.but:gsub("%s", "")
            end
            local seen = false
            for _, c in ipairs({ "E_ERR_vis", "E_NAV_vis", "E_AIR_vis", "E_PANNE_vis", "E_GEL_vis", "E_PILE_vis" }) do
                if P[c] ~= nil then seen = true; r.cautions[c] = on(P, c) end
            end
            r.cautionsKnown = seen
        end
        if not (r.line1 or r.line2 or r.cautionsKnown) then
            local s, i = indication()
            if s then
                local t = parseInd(s)
                r.src = "list_indication(" .. tostring(i) .. ")"
                local function lineI(suffix, hemis)
                    local out, any = "", false
                    for _, nm in ipairs(IND_B) do
                        local v = t[nm .. suffix]
                        if v then any = true; out = out .. v:gsub("%s", "") end
                    end
                    if not any then return nil end
                    local h = ""
                    for _, hv in ipairs(hemis) do if t[hv[1]] then h = hv[2] end end
                    return (h ~= "" and (h .. " ") or "") .. out
                end
                r.line1 = lineI("", { { "N", "N" }, { "S", "S" } })
                r.line2 = lineI("I", { { "E", "E" }, { "W", "W" } })
                if t.F_unit then r.but = ((t.F_dix or "") .. t.F_unit):gsub("%s", "") end
                r.cautions = { E_ERR_vis = t.ERR ~= nil, E_NAV_vis = t.NAV ~= nil, E_AIR_vis = t.AIR ~= nil,
                               E_PANNE_vis = t.PANNE ~= nil }
                r.cautionsKnown = true
                r.raw = s:gsub("\n", " / ")
            end
        end
        return r
    end
    local function dispText(r)
        if not r or not r.src then return "display not readable (no NADIR params / list_indication)" end
        local c = {}
        for k, v in pairs(r.cautions or {}) do if v then c[#c + 1] = k:gsub("^E_", ""):gsub("_vis$", "") end end
        table.sort(c)
        return string.format("display (%s): BUT %s, line 1 [%s], line 2 [%s], cautions %s", r.src, tostring(r.but),
            tostring(r.line1), tostring(r.line2), (#c > 0 and table.concat(c, " ") or (r.cautionsKnown and "none" or "unknown")))
    end
    local function knobs()
        local b, m, p = argument(ARG.BRT), argument(ARG.MODE), argument(ARG.PARAM)
        return string.format("brightness 330=%s, mode 331=%s (%s), parameter 332=%s (%s)", f2(b), f2(m),
            tostring(MODE_NAMES[pos(m) or -1] or "?"), f2(p), tostring(PARAM_NAMES[pos(p) or -1] or "?"))
    end
    N.knobs = knobs

    ------------------------------------------------------------
    -- the job: a list of steps run from frame()
    ------------------------------------------------------------
    local job = nil
    function N.busy() return job ~= nil end

    local function finish(ok, msg, clip)
        if job then log((ok and "done: " or "stopped: ") .. msg .. " - knobs after: " .. knobs() .. "; " .. dispText(N.display())) end
        job = nil
        N.status = msg
        say("Copilot: " .. msg, 10)
        if clip then voice(clip) end
    end

    -- one line empty? (no digit visible) - nil when it can't be read
    local function lineEmpty(which)
        local r = N.display()
        local l = r[which]
        if l == nil then return nil end
        return not l:find("%d"), l
    end

    local function addPress(steps, key)
        steps[#steps + 1] = { kind = "key", key = key }
    end

    function N.request(lat, lon, name)
        lat, lon = tonumber(lat), tonumber(lon)
        name = (name and name ~= "") and tostring(name) or "the current point"
        log("NADIR to Current requested: " .. name .. " " .. tostring(lat) .. ", " .. tostring(lon))
        if job then say("Copilot: still keying the NADIR, wait a moment", 5); return false end
        if not (lat and lon) or abs(lat) > 90 or abs(lon) > 180 then
            N.status = "no current point"
            say("Copilot: No current point - select a DCT Marker, DCT Waypoint or Divert first", 8)
            voice("cp_no_current_point.ogg")
            log("refused: no current point (lat/long " .. tostring(lat) .. ", " .. tostring(lon) .. ")")
            return false
        end
        if not device() then
            say("Copilot: I can't reach the NADIR panel", 6)
            log("refused: NADIR device " .. devId() .. " not available")
            return false
        end
        local before = knobs()
        local r = N.display()
        log("before: knobs " .. before .. "; " .. dispText(r))
        if r.raw then log("before: list_indication raw: " .. r.raw) end
        local b, m = argument(ARG.BRT), argument(ARG.MODE)
        local mp = pos(m)
        local why
        if m == nil then
            why = nil   -- mode unreadable: logged, the cautions decide
            log("mode knob arg 331 not readable")
        elseif mp == 0 then why = "the NADIR is off (mode ARRET)"
        elseif mp == 5 then why = "the NADIR is in TEST SOL"
        end
        if not why and b ~= nil and b <= 0.01 and cfg.nadirBrightnessOff ~= false then why = "the NADIR is off (brightness knob at OFF)" end
        if not why then
            if r.cautionsKnown then
                local lit = {}
                for _, c in ipairs(CAUTIONS) do if r.cautions[c] then lit[#lit + 1] = c:gsub("^E_", ""):gsub("_vis$", "") end end
                if #lit > 0 then why = "NADIR not aligned (" .. table.concat(lit, ", ") .. " lit)" end
            elseif cfg.nadirUnknownAlign == "refuse" then
                why = "NADIR not aligned (I can't read its cautions)"
            else
                log("WARNING: alignment cautions not readable - entering anyway (cfg nadirUnknownAlign = \"refuse\" stops here)")
            end
        end
        if why then
            N.status = why
            log("refused: " .. why)
            say("Copilot: " .. why .. " - BUT " .. BUT .. " not set", 8)
            voice(why:find("aligned") and "cp_nadir_not_aligned.ogg" or "cp_nadir_off.ogg")
            return false
        end
        local la, lo = N.digits(lat, lon)
        local steps = {}
        if mp ~= pos(TERRE) then
            steps[#steps + 1] = { kind = "knob", cmd = CMD_MODE, arg = ARG.MODE, value = TERRE, name = "mode TERRE" }
        end
        if pos(argument(ARG.PARAM)) ~= pos(BUTPOS) then
            steps[#steps + 1] = { kind = "knob", cmd = CMD_PARAM, arg = ARG.PARAM, value = BUTPOS, name = "parameter BUT" }
        end
        addPress(steps, tostring(BUT)); addPress(steps, "ENT")
        steps[#steps + 1] = { kind = "check", what = "but" }
        steps[#steps + 1] = { kind = "eff", line = "line1" }
        addPress(steps, lat >= 0 and "N" or "S")
        for c in la:gmatch("%d") do addPress(steps, c) end
        addPress(steps, "DOWN")
        steps[#steps + 1] = { kind = "eff", line = "line2" }
        addPress(steps, lon >= 0 and "E" or "W")
        for c in lo:gmatch("%d") do addPress(steps, c) end
        addPress(steps, "ENT")
        steps[#steps + 1] = { kind = "readback" }
        job = { steps = steps, i = 1, at = now(), name = name, lat = lat, lon = lon, la = la, lo = lo,
                pressed = {}, effs = {}, phase = nil }
        N.status = "keying BUT " .. BUT
        log(string.format("plan: BUT %d = %s (%s), keys %s", BUT, name, N.text(lat, lon), table.concat(N.keysFor(lat, lon), " ")))
        say("Copilot: setting NADIR BUT " .. BUT .. " to " .. name, 5)
        return true
    end

    local function pressDown(key)
        local cmd = KEYS[key]
        if not cmd then log("no command for key " .. tostring(key)); return false end
        click(cmd, 1)
        job.down = { key = key, cmd = cmd }
        return true
    end

    function N.frame()
        if not job then return end
        local t = now()
        if t < job.at then return end
        if job.down then                                        -- release the key held down
            click(job.down.cmd, 0)
            job.pressed[#job.pressed + 1] = job.down.key
            log(string.format("key %s (%d) 1/0", job.down.key, job.down.cmd))
            job.down = nil
            job.at = t + TM.GAP
            return
        end
        local s = job.steps[job.i]
        if not s then finish(false, "NADIR: nothing left to do"); return end
        if s.kind == "key" then
            pressDown(s.key)
            job.i = job.i + 1
            job.at = t + TM.KEY
        elseif s.kind == "knob" then
            if not s.sent then
                local v0 = argument(s.arg)
                log(string.format("%s: %d = %.2f (arg %d was %s)", s.name, s.cmd, s.value, s.arg, f2(v0)))
                click(s.cmd, s.value)
                s.sent = true
                job.at = t + TM.KNOB
            else
                local v = argument(s.arg)
                log(string.format("%s: arg %d now %s", s.name, s.arg, f2(v)))
                if v ~= nil and pos(v) ~= pos(s.value) then
                    finish(false, "the NADIR " .. s.name:gsub(" .*", "") .. " knob didn't turn (arg " .. s.arg .. " = " .. f2(v)
                        .. ", wanted " .. f2(s.value) .. ") - BUT " .. BUT .. " not set")
                    return
                end
                job.i = job.i + 1
                job.at = t + TM.GAP
            end
        elseif s.kind == "check" then
            local r = N.display()
            log(string.format("after %d ENT: %s", BUT, dispText(r)))
            if r.but and r.but ~= "" and r.but ~= tostring(BUT) then
                finish(false, "the NADIR shows BUT " .. r.but .. ", not " .. BUT .. " - stopped before any digit")
                return
            end
            job.i = job.i + 1
            job.at = t + TM.GAP
        elseif s.kind == "eff" then
            s.n = s.n or 0
            local empty, txt = lineEmpty(s.line)
            if empty == nil then                                   -- not readable: the fixed count
                if s.n >= EFF_COUNT then
                    job.effs[#job.effs + 1] = s.line .. " " .. s.n .. " EFF (fixed count, display not readable)"
                    log(job.effs[#job.effs])
                    job.i = job.i + 1; job.at = t + TM.GAP; return
                end
            elseif empty and txt:find("[NSEW]") and not s.hem then
                s.hem = true                                       -- digits gone, the N / S / E / W still shown: one more EFF
                log(s.line .. ": digits gone after " .. s.n .. " EFF, hemisphere still shown (" .. txt .. ") - one more EFF")
            elseif empty then
                job.effs[#job.effs + 1] = s.line .. " empty after " .. s.n .. " EFF (" .. tostring(txt) .. ")"
                    .. (txt:find("[NSEW]") and " - the hemisphere letter stays" or "")
                log(job.effs[#job.effs])
                job.i = job.i + 1; job.at = t + TM.GAP; return
            elseif s.n >= EFF_MAX then
                finish(false, "the NADIR " .. s.line:gsub("line", "line ") .. " didn't clear after " .. s.n .. " EFF (shows "
                    .. tostring(txt) .. ") - stopped")
                return
            end
            s.n = s.n + 1
            pressDown("EFF")
            job.at = t + TM.KEY
        elseif s.kind == "readback" then
            if not s.waited then s.waited = true; job.at = t + TM.READ; return end
            local r = N.display()
            log("readback: " .. dispText(r) .. "; pressed " .. table.concat(job.pressed, " ") .. "; " .. table.concat(job.effs, "; "))
            if r.raw then log("readback: list_indication raw: " .. r.raw) end
            local want1 = (job.lat >= 0 and "N " or "S ") .. job.la
            local want2 = (job.lon >= 0 and "E " or "W ") .. job.lo
            local function same(have, want)
                if not have then return nil end
                local hd, wd = have:gsub("[^%d]", ""), want:gsub("[^%d]", "")
                hd = hd:gsub("^0+", ""); wd = wd:gsub("^0+", "")
                local hh, wh = have:match("^[NSEW]"), want:match("^[NSEW]")
                return hd == wd and (hh == nil or hh == wh)
            end
            local ok1, ok2 = same(r.line1, want1), same(r.line2, want2)
            local txt = "NADIR BUT " .. BUT .. " set to " .. job.name .. ", " .. N.text(job.lat, job.lon)
            if ok1 == false or ok2 == false then
                finish(false, txt:gsub(" set to ", " keyed to ") .. " - but the display shows " .. tostring(r.line1) .. " / "
                    .. tostring(r.line2) .. ", check it", "cp_nadir_check.ogg")
            else
                if ok1 == nil or ok2 == nil then log("readback: display not readable - entry not confirmed") end
                finish(true, txt, "cp_nadir_set.ogg")
            end
        end
    end

    function N.missionStart() job = nil; N.status = ""; indIdx = tonumber(cfg.nadirIndication) end
    function N.missionStop()
        if job and job.down then click(job.down.cmd, 0) end
        job = nil
    end
    return N
end
