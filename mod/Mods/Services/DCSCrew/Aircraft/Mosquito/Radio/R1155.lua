----------------------------------------------------------------
-- MosquitoCrew R1155.lua  v0.13
-- v1.29 (minor fix 12): spoken read-back once a crew tuning is confirmed
--   (Common\Radio\TunedVoice.lua; "R1155 tuned to ..."), not for the pilot's own knob turns.
-- v0.13 (DCSCrew v1.02): the map's Radio.lua is read by Common\Radio\MapRadio.lua
--   (shared with the UH-1H); built-in Channel ATC table when the map lists none.
-- v0.12 (DCSCrew v1.01): finds the map's Radio.lua when the terrain folder has another
--   name than the map (Cold War Germany: map GermanyCW, folder GermanyColdWar).
-- v0.11: an airfield with no entry, or no HF entry, in the map's Radio.lua is logged with what the file did give.
-- The navigator tunes the R1155 receiver (Hooks/GUI environment).
--
-- How it works (method from the "Edward" mod, which found it in the cockpit):
--   * Export.GetDevice works in the Hooks environment. Device 27 is the
--     R1155 (get_frequency, Hz). Device 25 holds its controls:
--       3065 FREQUENCIES (band) switch, absolute value 0.0/0.1/0.2/0.3/0.4
--       3074 coarse tuning knob, 3071 fine tuning knob (relative turns;
--            a positive turn lowers the frequency)
--   * The R1155 controls only take input from the navigator's seat. So the
--     mod moves you to the navigator's seat (command 1602 value 2), tunes,
--     and puts you back in the pilot's seat (1602 value 1). Takes a second
--     or two. Set r1155SeatSwitch = false in MosquitoCrewConfig.lua if you
--     tune while sitting in the navigator's seat yourself.
--   * Tuning is a closed loop, one knob turn per frame: read the frequency,
--     work out how far to turn from what the last turn did (the knob scale
--     is not linear), coarse knob until within 150 kc/s, then the fine knob,
--     done within 2 kc/s. Gives up after 40 turns and says where it ended.
--   * Airfield frequencies come from the map's own Mods\terrains\<map>\Radio.lua
--     (the same table DCS uses for ATC), looked up by airfield id.
----------------------------------------------------------------
return function(ctx)
    local M = { status = "", lastHz = nil }

    local R1155_DEVICE, PANEL_DEVICE = 27, 25
    local CMD = { BAND = 3065, COARSE = 3074, FINE = 3071 }
    local SEAT_COMMAND, SEAT_PILOT, SEAT_NAVIGATOR = 1602, 1, 2
    local TOLERANCE_HZ    = 2000
    local COARSE_SWITCH_HZ = 150000
    local DAMPING         = 0.7
    local MAX_STEPS       = 40
    local SEED_RATE       = { [3074] = 1000000, [3071] = 50000 }   -- Hz per unit turn (learnt as it goes)
    local SEAT_SETTLE_S   = 0.3
    local BAND_SETTLE_S   = 0.5
    local BAND_RETRIES    = 3
    local STEP_S          = 0.05   -- at least this long between turns

    -- Bands: lo/hi as marked on the panel, min/max the dial's real ends
    -- (slightly wider, as measured by Edward; bands 1 and 2 overlap 7.35-7.65)
    local BANDS = {
        { label = "18-7.5 Mc/s",   lo = 7.5e6, hi = 18.5e6, min = 7.35e6, max = 19.1e6, arg = 0.0, mc = true },
        { label = "7.5-3.0 Mc/s",  lo = 3.0e6, hi = 7.5e6,  min = 2.9e6,  max = 7.65e6, arg = 0.1, mc = true },
        { label = "1500-600 Kc/s", lo = 600e3, hi = 1500e3, min = 580e3,  max = 1570e3, arg = 0.2 },
        { label = "500-200 Kc/s",  lo = 200e3, hi = 500e3,  min = 185e3,  max = 515e3,  arg = 0.3 },
        { label = "200-75 Kc/s",   lo = 75e3,  hi = 200e3,  min = 72e3,   max = 205e3,  arg = 0.4 },
    }
    M.BANDS = BANDS

    -- Band to tune a frequency on: the one whose marked range holds it with
    -- the most room to spare (so 7.4 Mc/s goes on the 7.5-3.0 band).
    local function bandFor(hz)
        if not hz then return nil end
        local best, room = nil, -math.huge
        for _, b in ipairs(BANDS) do
            if hz >= b.min and hz <= b.max then
                local r = math.min(hz - b.lo, b.hi - hz) / (b.hi - b.lo)
                if r > room then best, room = b, r end
            end
        end
        return best
    end
    M.bandFor = bandFor

    -- Bands the dial could be on when it reads hz (two where they overlap)
    local function bandsAt(hz)
        local t = {}
        for _, b in ipairs(BANDS) do
            if hz and hz >= b.min and hz <= b.max then t[#t + 1] = b end
        end
        return t
    end
    local function onBand(hz, band)
        for _, b in ipairs(bandsAt(hz)) do if b == band then return true end end
        return false
    end

    local function fmt(hz)
        if not hz then return "?" end
        local b = bandFor(hz)
        if (b and b.mc) or (not b and hz > 1.6e6) then
            return string.format("%.3f Mc/s", hz / 1e6)
        end
        return string.format("%.1f Kc/s", hz / 1e3)
    end
    M.format = fmt

    local function say(msg, sec)
        ctx.log("R1155: " .. msg)
        if ctx.outText then pcall(ctx.outText, msg, sec or 6) end
    end

    local function device(id)
        local E = ctx.Export and ctx.Export() or nil
        if not (E and E.GetDevice) then return nil end
        local ok, d = pcall(E.GetDevice, id)
        return ok and d or nil
    end

    function M.read()
        local d = device(R1155_DEVICE)
        if not d then return nil end
        local ok, hz = pcall(d.get_frequency, d)
        hz = ok and tonumber(hz) or nil
        if hz then M.lastHz = hz end
        return hz
    end

    local function click(cmd, value)
        local d = device(PANEL_DEVICE)
        if not d then return false end
        local ok, err = pcall(d.performClickableAction, d, cmd, value)
        if not ok then ctx.log("R1155: click " .. cmd .. " failed: " .. tostring(err)) end
        return ok
    end

    local function seat(n)
        if ctx.config.r1155SeatSwitch == false then return end
        local E = ctx.Export and ctx.Export() or nil
        if E and E.LoSetCommand then pcall(E.LoSetCommand, SEAT_COMMAND, n) end
    end

    ------------------------------------------------------------
    -- Typed frequency: "4250" or "4250 kc" = 4250 kc/s, "4.25" or "4.25 mc" =
    -- 4.25 Mc/s. Without a unit, up to 19.1 means Mc/s and 72 or more means Kc/s
    -- (the R1155 can't tune 19.1-72 in either unit). 3000-19100 with no unit
    -- is taken as Kc/s too (e.g. 4250).
    ------------------------------------------------------------
    function M.parse(text)
        local s = tostring(text or ""):lower():gsub(",", "."):gsub("%s+", "")
        local num, unit = s:match("^([%d%.]+)([%a/]*)$")
        local v = tonumber(num or "")
        if not v or v <= 0 then return nil, "type a frequency, e.g. 4250 (kc/s) or 4.25 (Mc/s)" end
        local hz
        if unit:match("^m") then hz = v * 1e6
        elseif unit:match("^k") then hz = v * 1e3
        elseif unit:match("^h") then hz = v
        elseif unit ~= "" then return nil, "unknown unit '" .. unit .. "' (use kc or mc)"
        elseif v <= 19.1 then hz = v * 1e6
        elseif v >= 72 then hz = v * 1e3
        else return nil, num .. " is not on any R1155 band (75 Kc/s - 18.5 Mc/s)" end
        hz = math.floor(hz + 0.5)
        if not bandFor(hz) then return nil, fmt(hz) .. " is not on any R1155 band (75 Kc/s - 18.5 Mc/s)" end
        return hz
    end

    ------------------------------------------------------------
    -- Tuning state machine (state == nil: idle)
    ------------------------------------------------------------
    local state

    function M.busy() return state ~= nil end

    function M.tune(hz, label)
        hz = tonumber(hz)
        local band = bandFor(hz)
        if not band then
            say("R1155: " .. fmt(hz) .. " is outside the receiver's bands - not tuned", 6)
            return false
        end
        if not device(R1155_DEVICE) or not device(PANEL_DEVICE) then
            say("R1155: radio not reachable (are you in the Mosquito?)", 6)
            return false
        end
        if state then seat(SEAT_PILOT) end   -- a new request replaces a running one
        seat(SEAT_NAVIGATOR)
        local t = ctx.now()
        state = { phase = "seat", target = hz, band = band, label = label,
                  until_ = t + SEAT_SETTLE_S, steps = 0, retries = BAND_RETRIES,
                  rate = { [CMD.COARSE] = SEED_RATE[CMD.COARSE], [CMD.FINE] = SEED_RATE[CMD.FINE] },
                  nextStep = t }
        M.status = "Tuning to " .. fmt(hz) .. "..."
        say("Navigator: tuning the R1155 to " .. fmt(hz) .. (label and (" (" .. label .. ")") or ""), 4)
        -- v1.51 (Toni, 26 Dec): as the T1154 (v1.49) - the tuning keeps you in the navigator's seat a while
        if ctx.voice then pcall(ctx.voice, { "r1155_tuning.ogg" }) end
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

    local function finish(ok, hz)
        local s = state
        state = nil
        seat(SEAT_PILOT)
        if ok then
            M.status = "R1155 " .. fmt(s.target)   -- within 2 kc/s, the set's own accuracy
            say("Navigator: R1155 tuned to " .. fmt(s.target) .. (s.label and (" - " .. s.label) or ""), 6)
            readBack("r1155", s.target, 3)
            ctx.log(string.format("R1155: on %d Hz after %d turns", hz, s.steps))
        else
            M.status = "Tuning failed at " .. fmt(hz)
            say(string.format("Navigator: couldn't tune the R1155 to %s - stopped at %s after %d turns",
                fmt(s.target), fmt(hz), s.steps), 8)
        end
    end

    local function step()
        local t = ctx.now()
        if state.phase == "seat" or state.phase == "band" then
            if t < state.until_ then return end
            local hz = M.read()
            if not hz then finish(false, nil); return end
            local at = bandsAt(hz)
            -- switch unless the reading can only be the target band; the switch
            -- takes an absolute position, so setting it again does no harm
            local sure = (#at == 1 and at[1] == state.band)
            if state.phase == "band" then sure = onBand(hz, state.band) end
            if not sure then
                if state.phase == "band" then
                    if state.retries <= 0 then
                        ctx.log("R1155: band switch to " .. state.band.label .. " didn't take (reads " .. hz .. " Hz); trying anyway")
                        state.phase = "tune"
                        return
                    end
                    state.retries = state.retries - 1
                end
                click(CMD.BAND, state.band.arg)
                ctx.log("R1155: band switch to " .. state.band.label .. " (" .. state.band.arg .. "), was " ..
                    (#at > 0 and at[1].label or ("off-band " .. hz .. " Hz")))
                state.phase, state.until_ = "band", t + BAND_SETTLE_S
                return
            end
            state.phase = "tune"
            return
        end

        if t < state.nextStep then return end
        local hz = M.read()
        if not hz then finish(false, nil); return end
        -- learn Hz per unit turn from the last turn (either sign; ignore end stops)
        if state.lastHz and state.lastDelta and state.lastDelta ~= 0 then
            local rate = (state.lastHz - hz) / state.lastDelta
            if math.abs(rate) > 1000 then state.rate[state.lastCmd] = rate end
        end
        local err = state.target - hz
        if math.abs(err) < TOLERANCE_HZ then finish(true, hz); return end
        state.steps = state.steps + 1
        if state.steps > MAX_STEPS then finish(false, hz); return end
        local cmd = math.abs(err) >= COARSE_SWITCH_HZ and CMD.COARSE or CMD.FINE
        local delta = -(err / state.rate[cmd]) * DAMPING
        if delta > 1 then delta = 1 elseif delta < -1 then delta = -1 end
        click(cmd, delta)
        state.lastHz, state.lastDelta, state.lastCmd = hz, delta, cmd
        state.nextStep = t + STEP_S
    end

    function M.frame()
        if not state then return end
        local ok, err = pcall(step)
        if not ok then
            ctx.log("R1155: tuning error: " .. tostring(err))
            state = nil
            seat(SEAT_PILOT)
        end
    end

    function M.stop()
        if state then state = nil; seat(SEAT_PILOT) end
    end

    ------------------------------------------------------------
    -- Airfield frequencies from Mods\terrains\<map>\Radio.lua
    ------------------------------------------------------------
    -- v0.13: the file is read by the shared Common\Radio\MapRadio.lua (also used
    -- by the UH-1H), which adds the built-in Channel table; folded here to one
    -- frequency per band, first entry wins.
    local radioCache = { theatre = nil, list = nil }
    local mapRadio

    local function findMapRadio()
        if mapRadio ~= nil then return mapRadio end
        local path = ctx.mapRadioPath
        if not path then
            local src = (debug.getinfo(1, "S").source or ""):gsub("^@", "")
            local sep = src:find("\\", 1, true) and "\\" or "/"
            local dir = src
            for _ = 1, 4 do dir = dir and dir:match("^(.*)[\\/][^\\/]+$") end   -- Radio, Mosquito, Aircraft, DCSCrew
            path = dir and (dir .. sep .. "Common" .. sep .. "Radio" .. sep .. "MapRadio.lua")
        end
        local f = path and io.open(path, "rb")
        local chunk, err
        if f then chunk, err = loadstring(f:read("*a"), "@" .. path); f:close() else err = "not found" end
        local ok, make = false, err
        if chunk then ok, make = pcall(chunk) end
        if ok and type(make) == "function" then
            mapRadio = make({ log = function(m) ctx.log("R1155: " .. m) end, lfs = ctx.lfs,
                installDir = ctx.installDir, getTheatre = ctx.getTheatre,
                folder = function() return ctx.config.r1155TerrainsFolder end })
        else
            mapRadio = false
            ctx.log("R1155: Common\\Radio\\MapRadio.lua didn't load (" .. tostring(path) .. "): " .. tostring(make))
        end
        return mapRadio
    end

    local BAND_KEY = { [0] = "hf", [1] = "vhfLow", [2] = "vhfHi", [3] = "uhf" }
    local function loadRadioList()
        local theatre = ctx.getTheatre and ctx.getTheatre() or nil
        if not theatre then return nil, "map name unknown" end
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
                for band, hz in pairs(set) do
                    local key = BAND_KEY[band]
                    if key and not e[key] then e[key] = hz end
                end
            end
            list[id] = e
        end
        radioCache.list = list
        return list
    end
    M.airfieldList = loadRadioList

    -- Look up an airfield (mission Airbase:getID()) and tune its HF frequency.
    function M.tuneAirfield(id, name)
        id = tonumber(id)
        local list, err = loadRadioList()
        local e = list and id and list[id]
        name = (name and name ~= "") and name or (e and e.callsign) or ("airfield " .. tostring(id))
        if not e then
            local n, ids = 0, {}   -- v0.44: say in the log what the map's Radio.lua did give
            for k in pairs(list or {}) do n = n + 1; if #ids < 40 then ids[#ids + 1] = k end end
            table.sort(ids)
            ctx.log(string.format("R1155: no entry for airfield id %s (%s) on %s: %d airfield sets, ids %s", tostring(id), tostring(name),
                tostring(radioCache.theatre), n, table.concat(ids, ",")))
            say("Navigator: no radio frequencies found for " .. name .. (err and (" (" .. err .. ")") or ""), 8)
            return false
        end
        local others = {}
        if e.vhfLow then others[#others + 1] = string.format("VHF-FM %.3f", e.vhfLow / 1e6) end
        if e.vhfHi then others[#others + 1] = string.format("VHF %.3f", e.vhfHi / 1e6) end
        if e.uhf then others[#others + 1] = string.format("UHF %.3f", e.uhf / 1e6) end
        local extra = #others > 0 and (" (" .. table.concat(others, ", ") .. ")") or ""
        if not e.hf then
            ctx.log("R1155: airfield " .. tostring(id) .. " (" .. tostring(name) .. ") has no HF entry in the map's Radio.lua" .. extra)
            say("Navigator: " .. name .. " has no HF frequency" .. extra, 8)
            return false
        end
        if not bandFor(e.hf) then
            say("Navigator: " .. name .. " HF " .. fmt(e.hf) .. " is outside the R1155's bands" .. extra, 8)
            return false
        end
        say("Navigator: " .. name .. " HF " .. fmt(e.hf) .. extra, 8)
        return M.tune(e.hf, name)
    end

    function M.missionStart() state = nil; radioCache.theatre = nil; M.status = "" end
    function M.missionStop() M.stop(); M.status = "" end

    return M
end
