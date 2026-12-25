-- Altitude/RefAlt.lua  v0.35 (DCSCrew 1.08) + DCSCrew 1.09 and 1.13 changes (no module version bump)
-- DCSCrew 1.40 (Toni's v1.39 test, 19 Dec, OH-6A hovering at 1842 ft: "RefAlt: drum rollover: decoded 842 ft,
--   taken as 1842 ft" about twice a second; raw 304=0.8419 325=0.1000 326=0.0000): the reading was right, the log
--   spammed. 1. a rollover correction is logged once per run of the same correction (again when it changes or
--   stops and comes back); 2. "auto" also learns with the pointer at x150-x300 and x700-x850 ft, where the two
--   models still differ clearly: odometer = the drum within 0.05 of a digit, smooth = within 0.05 of the pointer
--   (x300-x700: as before). At x842 ft the odometer drum is learned, so the decode is right without a correction.
-- DCSCrew 1.13 (Toni, OH-6A: "sometimes gives a 1,000 feet below call when
--   another call is given", log 15:51:22 "-41 ft" then "1011"): the OH-6A's drums step at x000
--   (325 = 0.1000 exactly), and around each rollover the 100 ft drum (304) wraps a little before
--   or after the 1000 ft drum (325) steps, so one reading is 1000 ft out. With counter drums
--   (altArgs.drums "odometer" / "auto"; smooth pointers and metric unchanged):
--   1. continuity: of the decoded value and the value +-1000 ft (and +-10,000 ft) the one
--      nearest the last accepted reading (if not older than ANCHOR_S = 2 s) is taken, else the
--      one nearest true altitude + the learned altimeter offset (pressure setting; follows
--      reading - true altitude slowly);
--   2. a reading more than JUMP_FT = 300 ft per 0.5 s (time since the previous sample) from the
--      last accepted one is not used
--      (the last one is kept, logged "RefAlt: altimeter jump ... ignored"); after ANCHOR_S it
--      re-anchors on true altitude + offset, so a real change (new pressure setting) comes back;
--   3. all aircraft: a new callout band must hold ZONE_S = 1 s before it is called (and
--      before the band changes), so one odd reading can't give a call.
-- v1.09 (PENDING item 1, Settings > Metric/Imperial): config units = "metric" (per
--   aircraft profile, DCSCrewConfig.lua; default "imperial" = unchanged) puts the reference
--   altitude in metres: the box takes metres, the window and texts show metres, and the
--   calls are "One hundred metres above / below" and "Three hundred metres above / below"
--   (ref_100m_above.ogg ...) instead of the 200 / 500 / 1000 ft steps. 100 m and 300 m are new
--   lines, not conversions. Same hysteresis (HYST_FT = 50 ft, i.e. 15.24 m) and re-arm logic.
--   Internally the reference, the altitude and the 3000 ft check stay in feet; the bands are
--   worked out in the unit shown. A change of the setting (read every poll) starts silently
--   from the band you are in, like a new reference. Empty box: present altitude to the
--   nearest 100 ft / 10 m.
-- v1.12 (Toni, OH-6A: the reading jumps 1000 ft): counter drums. ctx.altArgs.drums =
--   "smooth" (default, all aircraft so far: the 1000 / 10,000 ft drum or pointer turns
--   with the 100 ft pointer, the v0.33 decode), "odometer" (the drum stays on its digit
--   and only rolls while the pointer goes from 9 to 0, x900 -> x000 ft; the 10,000 ft drum
--   from x9,900 to x0,000) or "auto" (the OH-6A: learned in flight). The pointer always
--   gives the hundreds; a drum only picks the thousand, rounded to the nearest whole one
--   after taking off where it should be for the pointer, so a drum up to 0.4 of a digit
--   ahead or behind can't add or drop 1000 ft. With the smooth decode an odometer drum
--   reads 1000 ft low from x500 to x899 ft, which fits Toni's jump.
--   "auto": while the pointer is between x300 and x700 ft (once a second at most) the
--   1000 ft drum's fraction of a digit, frac(drum * 10), is compared with pointer / 1000:
--   within 0.15 = a smooth sample, under 0.1 or over 0.9 = an odometer sample, else
--   nothing. 5 samples in a row of one kind lock that model ("RefAlt: altimeter drums
--   look smooth / odometer"); until then the latest sample's model is used (smooth before
--   the first). Sampling goes on: 5 in a row of the other kind switch it, logged. In
--   "auto" the raw log (60 s) runs even with the callouts off and names the model.
-- v0.35: metric two-pointer altimeter (ctx.altArgs.metres = true, the Mi-8's
--   VD-10K): altArgs[1] = fine pointer, one turn = 1000 m; altArgs[2] = coarse
--   pointer, one turn = 10,000 m (Mi-8 mainpanel_init.lua VD_10K_L_10 arg 20
--   input 0-1000, VD_10K_L_100 arg 19 input 0-10000, output 0-1; ASSUMED that
--   the hook reads these gauge outputs on device 0, not checked in DCS). The
--   reading is converted to feet; everything else (reference in feet, lines, checks)
--   is unchanged. Three-pointer feet altimeters (Mosquito, UH-1H): no change.
-- v0.34: the altimeter's cockpit arguments come from the profile (ctx.altArgs;
--   default 68/69/70, the Mosquito). The UH-1H uses the pilot's AAU-7/A,
--   args 180/179/178 (100 / 1000 / 10,000 ft pointers, from the Huey's
--   mainpanel_init.lua) - before, the Huey read the Mosquito's 68/69/70,
--   got 0 ft and showed -1,500 at 1,500 ft with no calls. All three pointers
--   at exactly 0 while the true altitude is above 1000 ft counts as not
--   readable (true altitude used). Calls and texts name the crew
--   (ctx.crew: "Copilot" / "Navigator").
-- v0.33: altitude from the cockpit altimeter (was true altitude).
-- v0.33: altitude from the cockpit altimeter (was true altitude).
-- Reference altitude and deviation callouts. Loaded by MosquitoCrew_hook.lua;
-- returns make(ctx).
--
-- The player types a reference altitude (feet) in the Navigator window and
-- turns the callouts on. The navigator then calls 200, 500 and 1000 feet
-- above / below the reference each time one of those lines is crossed, in
-- either direction:
--   leaving the reference:  "Two hundred feet above" -> "Five hundred ..." -> "A thousand ..."
--   coming back to it:      "A thousand feet above"  -> "Five hundred ..." -> "Two hundred ..."
-- Inside 200 ft nothing is said. A line only counts as recrossed on the way
-- back once you are HYST_FT inside it, so hovering on a line doesn't chatter.
-- If several lines are crossed between two checks, only the last one is said.
-- Each call is spoken and shown as a short text. Calls are at least GAP_S apart; a call that has to wait is replaced by a
-- newer one.
-- No calls while the Navigator's bomb run is active (flag 7717 = 1, Navigator
-- v3.16+); the band is tracked silently then, so nothing piles up for after.
-- Turning the callouts on, or a new reference, starts silently from the band
-- you are in.
--
-- Altitude (v0.33): the cockpit altimeter, read from its three pointers
-- (cockpit arguments on device 0, from DCS-BIOS Mosquito.lua - NOT yet
-- checked in DCS): 68 = 100 ft pointer, 69 = 1000 ft pointer, 70 = 10,000 ft
-- pointer. ASSUMED: each is 0-1 for one turn of its dial, i.e. 68 = (ft mod
-- 1000) / 1000, 69 = (ft mod 10,000) / 10,000, 70 = ft / 100,000. So the
-- calls follow what the altimeter shows, with whatever pressure is set on it.
-- Check: if the reading is more than 3000 ft from the true altitude (Export
-- LoGetAltitudeAboveSeaLevel) the scale is taken as wrong and true altitude
-- is used instead, with "(true alt)" in the window and a log line. Raw
-- pointer values go to MosquitoCrew.log ("RefAlt: altimeter raw ...") every
-- 60 s while the callouts are on, so the scale can be corrected from a flight.
-- config refAltSource = "true" uses true altitude only.
--
-- ctx: log, now, config, saveConfig, argument(n) -> number|nil,
--      trueAltFt() -> number|nil, bombRun() -> bool, voice(file),
--      outText(msg, sec) (optional)

return function(ctx)
    local M = {}
    local LINES   = { 200, 500, 1000 }
    local HYST_FT = 50
    -- v1.09: the metric set (lines in m; hysteresis the same 50 ft)
    local M_PER_FT = 0.3048
    local SETS = {
        imperial = { lines = LINES, hyst = HYST_FT, unit = "ft", word = "feet", file = "ref_%d_%s.ogg",
                     words = { [200] = "Two hundred", [500] = "Five hundred", [1000] = "A thousand" },
                     factor = 1, maxText = "40,000 ft", example = "type the altitude in feet, e.g. 5000", present = 100 },
        metric   = { lines = { 100, 300 }, hyst = HYST_FT * M_PER_FT, unit = "m", word = "metres", file = "ref_%dm_%s.ogg",
                     words = { [100] = "One hundred", [300] = "Three hundred" },
                     factor = M_PER_FT, maxText = "12,192 m", example = "type the altitude in metres, e.g. 1500", present = 10 },
    }
    M.SETS = SETS
    local POLL_S  = 0.5
    local GAP_S   = 2.5
    local MIN_FT, MAX_FT = 0, 40000
    M.LINES, M.HYST_FT, M.GAP_S = LINES, HYST_FT, GAP_S

    local function cfg() return ctx.config or {} end
    -- v1.09: "imperial" / "metric" (config units, read each time)
    function M.units() return cfg().units == "metric" and "metric" or "imperial" end
    local function U() return SETS[M.units()] end
    function M.unit() return U().unit end
    function M.toUnit(ft) return ft * U().factor end
    M.ref = tonumber(cfg().refAltFt)          -- remembered between flights
    M.on = false                              -- off at the start of every mission
    M.band = nil                              -- signed: -1000, -500, -200, 0, 200, 500, 1000 (metric: -300 .. 300 m)
    M.dev = nil                               -- last deviation, ft (+ = above)
    M.paused = false                          -- bomb run
    M.status = ""
    local lastPoll, lastCall, pending = -1e9, -1e9, nil
    local ARGS = ctx.altArgs or { 68, 69, 70 }   -- 100 / 1000 / 10,000 ft pointers
    local METRES = ARGS.metres == true          -- v0.35: { fine, coarse, metres = true }
    local NPTR = METRES and 2 or 3
    local CREW = ctx.crew or "Navigator"
    M.ARGS = ARGS
    local CHECK_FT, RAW_LOG_S = 3000, 60
    M.source = nil                    -- "altimeter" / "true alt" / nil
    local lastRawLog, lastSource = -1e9, nil
    local lastUnits = nil             -- v1.09: the setting the bands were worked out in
    -- v1.12: counter drums (see the header)
    local DRUMS = (not METRES and (ARGS.drums == "odometer" or ARGS.drums == "auto") and ARGS.drums) or "smooth"
    M.DRUMS = DRUMS
    M.drumModel = DRUMS == "odometer" and "odometer" or "smooth"   -- the decode in use
    M.drumLocked = DRUMS ~= "auto"
    M.drumLast = nil                  -- "auto": kind of the latest unambiguous sample
    local DRUM_LOCK_N, DRUM_SAMPLE_S = 5, 1
    M.DRUM_LOCK_N = DRUM_LOCK_N
    local drumRun, drumRunN, lastDrumSample = nil, 0, -1e9
    -- v1.13: continuity for counter drums, band debounce (see the header)
    local CONT = DRUMS ~= "smooth"
    local JUMP_FT, ANCHOR_S, ZONE_S, OFFSET_K = 300, 2, 1, 0.05
    M.JUMP_FT, M.ANCHOR_S, M.ZONE_S, M.CONT = JUMP_FT, ANCHOR_S, ZONE_S, CONT
    local acc = { alt = nil, t = -1e9, sampleT = -1e9, offset = nil, rejected = 0 }
    M.acc = acc
    local zoneCand, zoneSince = nil, nil

    -- three pointer values (0-1 per turn) -> feet. The 100 ft pointer gives
    -- the last three digits, the other two only say which thousand / ten
    -- thousand, so a little lag or slack in them doesn't matter.
    function M.decodeAltimeter(p100, p1000, p10000)
        local fine = (p100 % 1) * 1000
        local n1 = math.floor(((p1000 % 1) * 10000 - fine) / 1000 + 0.5) % 10
        local alt10k = n1 * 1000 + fine
        local n2 = math.floor(((p10000 % 1) * 100000 - alt10k) / 10000 + 0.5) % 10
        local alt = n2 * 10000 + alt10k
        if alt > 90000 then alt = alt - 100000 end      -- just below the zero mark
        return alt
    end

    -- v1.12: odometer drums -> feet. The pointer gives the last three digits;
    -- r = how far the 1000 ft drum should have rolled for this pointer position (0 below
    -- x900 ft, then up to 1 at x000), so round(drum * 10 - r) is its digit even when
    -- the drum is up to 0.4 of a digit ahead or behind. The 10,000 ft drum the same way,
    -- rolling from x9,900 to x0,000 ft.
    function M.decodeOdometer(p100, p1000, p10000)
        local fine = (p100 % 1) * 1000
        local r1 = fine >= 900 and (fine - 900) / 100 or 0
        local n1 = math.floor((p1000 % 1) * 10 - r1 + 0.5) % 10
        local alt10k = n1 * 1000 + fine
        local r2 = alt10k >= 9900 and (alt10k - 9900) / 100 or 0
        local n2 = math.floor((p10000 % 1) * 10 - r2 + 0.5) % 10
        local alt = n2 * 10000 + alt10k
        if alt > 90000 then alt = alt - 100000 end      -- just below the zero mark
        return alt
    end

    -- v1.12, drums "auto": one sample of the drum model (see the header)
    function M.sampleDrums(p100, p1000)
        if DRUMS ~= "auto" or type(p100) ~= "number" or type(p1000) ~= "number" then return nil end
        local t = ctx.now()
        if t - lastDrumSample < DRUM_SAMPLE_S then return nil end
        local f = p100 % 1
        if f < 0.15 or f > 0.85 then return nil end
        lastDrumSample = t
        local fr = ((p1000 % 1) * 10 + 1e-9) % 1          -- 0.1 * 10 is 0.99999.. in floating point
        if fr > 1 - 2e-9 then fr = 0 end
        local kind
        if f >= 0.3 and f <= 0.7 then
            if math.abs(fr - f) <= 0.15 then kind = "smooth"
            elseif fr < 0.1 or fr > 0.9 then kind = "odometer" end
        else                                              -- v1.40: the edges, tighter tolerances
            if math.abs(fr - f) <= 0.05 then kind = "smooth"
            elseif fr < 0.05 or fr > 0.95 then kind = "odometer" end
        end
        if not kind then return nil end
        M.drumLast = kind
        if kind == drumRun then drumRunN = drumRunN + 1 else drumRun, drumRunN = kind, 1 end
        if not M.drumLocked then
            M.drumModel = kind
            if drumRunN >= DRUM_LOCK_N then
                M.drumLocked = true
                ctx.log(string.format("RefAlt: altimeter drums look %s (%d samples in a row)", kind, drumRunN))
            end
        elseif kind ~= M.drumModel and drumRunN >= DRUM_LOCK_N then
            ctx.log(string.format("RefAlt: altimeter drums now look %s (were %s; %d samples in a row)", kind, M.drumModel, drumRunN))
            M.drumModel = kind
        end
        return kind
    end

    -- v0.35: two pointer values (0-1 per turn) of a metric altimeter -> feet.
    -- fine: one turn = 1000 m (gives the last three digits), coarse: one turn =
    -- 10,000 m (only says which thousand). Below the zero mark (coarse just under
    -- a full turn) reads negative: above 9000 m is taken as below sea level
    -- (ASSUMED; the Mi-8 doesn't fly above 9000 m, about 29,500 ft).
    local M_TO_FT = 1 / 0.3048
    function M.decodeMetric(pFine, pCoarse)
        local fine = (pFine % 1) * 1000
        local n = math.floor(((pCoarse % 1) * 10000 - fine) / 1000 + 0.5) % 10
        local m = n * 1000 + fine
        if m > 9000 then m = m - 10000 end
        return m * M_TO_FT, m
    end
    local function decode(v)
        if METRES then return (M.decodeMetric(v[1], v[2])) end
        if M.drumModel == "odometer" then return M.decodeOdometer(v[1], v[2], v[3]) end
        return M.decodeAltimeter(v[1], v[2], v[3])
    end
    M.decode = decode

    -- v1.13: the decoded value a (counter drums) -> the reading used, by continuity;
    -- returns the altitude (the last accepted one when this sample jumps)
    function M.resolve(a, tru, t)
        local fresh = acc.alt ~= nil and t - acc.t <= ANCHOR_S
        local anchor = fresh and acc.alt or (tru and tru + (acc.offset or 0)) or nil
        local sinceSample = t - acc.sampleT            -- the allowance grows with the time between
        acc.sampleT = t                                -- samples, not while a reading is held
        local best = a
        if anchor then
            local bestD = math.huge
            for j = -1, 1 do
                for k = -1, 1 do
                    local c = a + k * 1000 + j * 10000
                    local d = math.abs(c - anchor)
                    if d < bestD - 1e-9 then best, bestD = c, d end
                end
            end
        end
        if fresh then
            local allow = JUMP_FT * math.max(1, sinceSample / POLL_S)
            if math.abs(best - acc.alt) > allow then
                acc.rejected = acc.rejected + 1
                if acc.rejected == 1 then
                    ctx.log(string.format("RefAlt: altimeter jump %.0f -> %.0f ft (decoded %.0f) in %.1f s ignored",
                        acc.alt, best, a, t - acc.t))
                end
                return acc.alt
            end
        elseif acc.alt and anchor and math.abs(best - acc.alt) > JUMP_FT then
            ctx.log(string.format("RefAlt: altimeter re-anchored on true altitude + offset: %.0f ft (was %.0f)", best, acc.alt))
        end
        -- v1.40: once per run of the same correction (Toni's log: twice a second in a steady hover)
        local corr = best - a
        if best == a then
            acc.rollLogged = nil
        elseif acc.alt and acc.rollLogged ~= corr then
            ctx.log(string.format("RefAlt: drum rollover: decoded %.0f ft, taken as %.0f ft (logged once while it lasts)", a, best))
            acc.rollLogged = corr
        end
        acc.alt, acc.t, acc.rejected = best, t, 0
        if tru then
            local off = best - tru
            acc.offset = acc.offset and (acc.offset + OFFSET_K * (off - acc.offset)) or off
        end
        return best
    end

    -- altimeter reading in feet, or true altitude if it can't be read / looks wrong
    function M.altitude()
        local tru = ctx.trueAltFt and ctx.trueAltFt()
        local alt, src
        if cfg().refAltSource ~= "true" and ctx.argument then
            local v = {}
            for i = 1, NPTR do v[i] = ctx.argument(ARGS[i]) end
            if v[1] and v[2] and (METRES or v[3]) then
                local t = ctx.now()
                M.sampleDrums(v[1], v[2])
                if (M.on or DRUMS == "auto") and t - lastRawLog >= RAW_LOG_S then
                    lastRawLog = t
                    local raw = {}
                    for i = 1, NPTR do raw[i] = string.format("%d=%.4f", ARGS[i], v[i]) end
                    ctx.log(string.format("RefAlt: altimeter raw %s -> %.0f ft%s, true %s ft%s", table.concat(raw, " "),
                        decode(v), METRES and string.format(" (%.0f m)", select(2, M.decodeMetric(v[1], v[2]))) or "",
                        tru and string.format("%.0f", tru) or "-",
                        DRUMS ~= "smooth" and string.format(" (drums %s%s; smooth %.0f, odometer %.0f)", M.drumModel,
                            DRUMS == "auto" and (M.drumLocked and ", locked" or ", learning") or "",
                            M.decodeAltimeter(v[1], v[2], v[3]), M.decodeOdometer(v[1], v[2], v[3])) or ""))
                end
                local a = decode(v)
                local dead = v[1] == 0 and v[2] == 0 and (METRES or v[3] == 0) and tru and tru > 1000
                if CONT and not dead then a = M.resolve(a, tru, t) end      -- v1.13
                if not dead and (not tru or math.abs(a - tru) <= CHECK_FT) then alt, src = a, "altimeter" end
            end
        end
        if not alt and tru then alt, src = tru, "true alt" end
        if src ~= lastSource then
            lastSource = src
            ctx.log("RefAlt: altitude from " .. tostring(src or "nowhere") ..
                ((src == "true alt" and cfg().refAltSource ~= "true") and " (altimeter not readable or more than 3000 ft out)" or ""))
        end
        M.source = src
        return alt, src
    end

    local function say(msg, sec)
        if ctx.outText then pcall(ctx.outText, msg, sec or 5) end
    end

    -- "5000", "5,000", "5000 ft", "5000ft" -> 5000; "" -> nil, "empty"
    -- v1.09, metric: "1500", "1,500 m", "1500 metres" -> feet (internal) of 1500 m,
    -- 0 - 12,192 m (40,000 ft)
    function M.parse(text)
        local metric = M.units() == "metric"
        local s = tostring(text or ""):lower():gsub("[%s,]", "")
        if metric then s = s:gsub("metres$", ""):gsub("meters$", ""):gsub("m$", "")
        else s = s:gsub("feet$", ""):gsub("ft$", "") end
        if s == "" then return nil, "empty" end
        local v = tonumber(s)
        if not v or not s:match("^%d+%.?%d*$") then return nil, U().example end
        v = math.floor(v + 0.5)
        local ft = metric and v / M_PER_FT or v
        if ft < MIN_FT or ft > MAX_FT + 0.5 then return nil, "altitude must be 0 - " .. U().maxText end
        return ft
    end

    function M.format(ft)
        ft = math.floor((tonumber(ft) or 0) + 0.5)
        local s = tostring(math.abs(ft)):reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
        return (ft < 0 and "-" or "") .. s
    end
    -- v1.09: an altitude in feet as shown: "5,000 ft" / "1,524 m"; for the box "5000" / "1524"
    function M.show(ft) return M.format(M.toUnit(tonumber(ft) or 0)) .. " " .. M.unit() end
    function M.boxText(ft) return tostring(math.floor(M.toUnit(tonumber(ft) or 0) + 0.5)) end
    -- present altitude (ft) -> a reference: to the nearest 100 ft / 10 m (in feet)
    function M.roundPresent(ft)
        local u = U()
        return math.floor(ft * u.factor / u.present + 0.5) * u.present / u.factor
    end

    -- band for a deviation, given the previous band (hysteresis on the way back). v1.09:
    -- dev and the bands in the unit shown (ft, or m with units = "metric")
    function M.bandFor(dev, prev)
        local set = U()
        local a = math.abs(dev)
        local side = dev >= 0 and 1 or -1
        local lvl = 0
        for _, t in ipairs(set.lines) do if a >= t then lvl = t end end
        prev = prev or 0
        if prev ~= 0 and (prev > 0) == (side > 0) then
            local p = math.abs(prev)
            if lvl < p and a > p - set.hyst then lvl = p end
        end
        return lvl == 0 and 0 or side * lvl
    end

    -- the line said for a band change, or nil
    function M.crossing(old, new)
        if old == new then return nil end
        local ao, an = math.abs(old), math.abs(new)
        local sameSide = old == 0 or new == 0 or (old > 0) == (new > 0)
        if new ~= 0 and (not sameSide or an > ao) then
            return new                                  -- leaving: the line just passed
        end
        -- coming back: the lowest line passed on the way in
        local side = old > 0 and 1 or -1
        local last
        for _, t in ipairs(U().lines) do
            if t > an and t <= ao then last = last or t end
        end
        return last and side * last or nil
    end

    function M.fileFor(line)
        return string.format(U().file, math.abs(line), line > 0 and "above" or "below")
    end
    function M.words(line)
        local set = U()
        return (set.words[math.abs(line)] or tostring(math.abs(line))) .. " " .. set.word .. " " .. (line > 0 and "above" or "below")
    end

    local function call(line)
        lastCall = ctx.now()
        ctx.voice(M.fileFor(line))
        say(CREW .. ": " .. M.words(line) .. " (reference " .. M.show(M.ref or 0) .. ")", 4)
    end

    local function resync()
        zoneCand, zoneSince = nil, nil                  -- v1.13
        local alt = M.altitude()
        lastUnits = M.units()
        if alt and M.ref then
            M.dev = alt - M.ref
            M.band = M.bandFor(M.toUnit(M.dev), nil)
        else
            M.band = nil
        end
        pending = nil
    end

    function M.setRef(ft)
        M.ref = ft
        local c = cfg(); c.refAltFt = ft
        if ctx.saveConfig then pcall(ctx.saveConfig) end
        resync()
        ctx.log("RefAlt: reference " .. (M.units() == "metric" and string.format("%.0f ft (%s)", ft, M.show(ft))
            or (tostring(ft) .. " ft")) .. (M.on and " (callouts on)" or ""))
    end

    -- "on" / "off" / "toggle"; returns the message for the window
    function M.set(what)
        local want = what == "on" or (what == "toggle" and not M.on)
        if want and not M.ref then
            return "Enter a reference altitude first"
        end
        M.on = want and true or false
        resync()
        ctx.log("RefAlt: callouts " .. (M.on and "on" or "off") .. (M.ref and (", reference " .. M.ref .. " ft") or ""))
        local msg = M.on and (CREW .. ": altitude callouts ON - reference " .. M.show(M.ref))
            or (CREW .. ": altitude callouts OFF")
        say(msg, 5)
        return msg
    end

    function M.frame()
        local t = ctx.now()
        if pending and lastUnits and M.units() ~= lastUnits then pending = nil end   -- v1.09
        if t - lastPoll < POLL_S then
            if pending and t - lastCall >= GAP_S then call(pending); pending = nil end
            return
        end
        lastPoll = t
        if not (M.on and M.ref) then
            M.status = ""
            if DRUMS == "auto" then M.altitude() end     -- v1.12: learn the drums, raw log
            return
        end
        local alt = M.altitude()
        if not alt then M.status = "no altitude"; return end
        M.dev = alt - M.ref
        local units = M.units()
        if units ~= lastUnits then                     -- v1.09: setting changed: start silently
            if lastUnits then ctx.log("RefAlt: units " .. units .. " - bands start again from here") end
            lastUnits, M.band, pending = units, nil, nil
        end
        local devU = M.toUnit(M.dev)
        local paused = ctx.bombRun and ctx.bombRun() or false
        if paused ~= M.paused then
            M.paused = paused
            ctx.log("RefAlt: callouts " .. (paused and "paused (bomb run)" or "resumed"))
        end
        local newBand = M.bandFor(devU, M.band)
        if M.band == nil or paused then
            M.band, pending, zoneCand = newBand, nil, nil
        elseif newBand ~= M.band then
            -- v1.13: the new band must hold ZONE_S before it counts
            if zoneCand ~= newBand then zoneCand, zoneSince = newBand, t end
            if t - zoneSince >= ZONE_S - 1e-6 then
                local line = M.crossing(M.band, newBand)
                M.band, zoneCand = newBand, nil
                if line then
                    pending = line
                    ctx.log(string.format("RefAlt: %s (%.0f ft, reference %d)", M.words(line), alt, M.ref))
                end
            end
        else
            zoneCand = nil
        end
        if pending and t - lastCall >= GAP_S then call(pending); pending = nil end
        M.status = string.format("%s%s %s%s%s", M.dev >= 0 and "+" or "-", M.format(math.abs(devU)), M.unit(),
            paused and " (bomb run)" or "", M.source == "true alt" and " (true alt)" or "")
    end

    function M.missionStart()
        M.on, M.band, M.dev, M.paused, M.status = false, nil, nil, false, ""
        lastPoll, lastCall, pending = -1e9, -1e9, nil
        lastDrumSample, lastRawLog = -1e9, -1e9   -- v1.12: model time starts again (the learned drums stay)
        acc.alt, acc.t, acc.sampleT, acc.rejected, acc.rollLogged = nil, -1e9, -1e9, 0, nil   -- v1.13 (the learned offset stays)
        zoneCand, zoneSince = nil, nil
    end
    M.missionStop = M.missionStart

    return M
end
