----------------------------------------------------------------
-- DCSCrew ATCContact.lua  v1.1  (DCSCrew v1.22; v1.0 in DCSCrew v1.21, item 6)
-- v1.1 (7 Dec, Toni's GermanyCW test): DCS ATC names the field by the map's
--   Radio.lua callsign, not the airfield name ("ATC (MELODRAMA): ..." for
--   Damgarten, radioId 'airfield10_0'); the server lookup found no airbase, so
--   the contact had id -1 and the Navigator refused vectors to Damgarten. Now the
--   callsign table (ctx.radioCallsigns(), Common\Radio\MapRadio.lua) is tried
--   first: callsign -> airfield id N -> the airbase with getID() == N (server) for
--   its name. ASSUMED: Radio.lua 'airfieldN_' = Airbase getID() N. Calls and
--   replies are compared by that field (callsign or name), so "PLAYER: MELODRAMA,
--   ..., inbound" is the same field as the Damgarten contact. Log:
--   "ATC contact: airfield Damgarten (MELODRAMA, id 10) - vectors enabled".
-- The player's ATC contact, read from the radio messages DCS reports to the
-- hooks (onRadioMessage; Toni's probe, 1 Dec 2026). Vectors to final, in the
-- strip map and in the crew scripts, need a contact instead of a radio-frequency
-- check. No time limit (Toni, 1 Dec).
--
-- Contact made by
--   - an airfield reply to our callsign:  "ATC (Kobuleti): Springfield 1, Kobuleti,
--     fly heading 347 for 15, QFE 29.86, runway 07, to pattern altitude"
--     (English: "heading" and QFE/QNH; any language: the reply from the field we
--     last called, within 120 s, with a 3-digit heading and a pressure number)
--   - the carrier Marshal reply to our callsign: "011, mother's weather is ...
--     CASE I recovery, expected BRC 353, ..." (BRC / CASE / mother), after a call
-- Cleared by
--   - "abort inbound" ("PLAYER: 011, abort inbound, resuming mission")
--   - an inbound elsewhere: a call of the kind that made the contact (same
--     request word, e.g. "inbound", or a Marshal call) to another addressee
--   - landing: onGameEvent "landing" for us (ASSUMED: MP only - the SP probe
--     showed none), or a 2 s poll of the player unit while there is a contact:
--     in the air, then on the ground for 3 s (ASSUMED: Unit:inAir()), or an
--     English "taxi to parking" reply from the contact's field
--   - A.clear(why) (Cancel vectors), a change of aircraft / unit, mission load / stop
--   - the crew script: flags 6741 = 0, 6742 = 0, 6743 = 6743 + 1 (read back every 2 s)
-- "You are not authorized to land" is no contact (nothing changes).
-- Replies to other callsigns (AI traffic) are ignored once our callsign is known.
--
-- For the crew scripts (mission side), the SP / host hook writes:
--   flags 6741 ATC_ID   airbase getID() (carrier: the ship's), 0 none, -1 name not resolved
--         6742 ATC_KIND 0 none, 1 airfield (incl. FARP/helipad with ATC), 2 carrier or ship (v1.54)
--         6743 ATC_SEQ  +1 at every set / clear
--         6744 ATC_TIME model time (s) of the reply
--   global DCSCREW_ATC (mission scripting env, a_do_script) =
--         { seq = n, id = .., kind = "airfield"|"carrier", name = "..", t = .. } or { seq = n }
--         re-sent every 10 s while in a mission (a crew script loaded later sees it).
-- Field names are resolved: the map's Radio.lua callsign (v1.1; with or without
-- a leading non-ASCII marker such as the Channel's "\196\178BigginHill" - ASSUMED
-- DCS drops it in the text), then in the "server" state Airbase.getByName, norm()
-- equality on getName() / getCallsign(), a unique substring match; else id -1.
-- norm = lowercase, keep %w and bytes >= 128 (UTF-8 kept as is, no accent folding).
-- Carrier: the nearest airbase of category SHIP to the player (ASSUMED - the
-- Marshal lines name no ship).
--
-- ctx: log, now (model s), inServer(code) (nil where we may not), toMission(code)
--      (a_do_script; nil where we may not), playerKey() (type .. unit: changes
--      on a slot / aircraft change), playerUnitName(), myPlayerId(),
--      radioCallsigns() -> { [airfield id] = callsign } or nil (v1.1, optional)
----------------------------------------------------------------
local FLAGS = { ID = "6741", KIND = "6742", SEQ = "6743", TIME = "6744" }
local REPLY_WINDOW_S = 120
local POLL_S = 2
local RESEND_S = 10
local GROUND_S = 3

local function trim(s) return (tostring(s or ""):gsub("^%s+", ""):gsub("%s+$", "")) end
local function norm(s) return (tostring(s or ""):lower():gsub("[^%w\128-\255]", "")) end
local function lower(s) return tostring(s or ""):lower() end

-- one radio line -> { kind = "call" | "reply" | "plain", ... }
local function parse(text)
    local s = trim(text)
    local who, field, body = s:match("^([^:%(%)]-)%s*%(([^%)]*)%)%s*:%s*(.*)$")
    if field then return { kind = "reply", who = trim(who), field = trim(field), body = trim(body) } end
    local prefix, rest = s:match("^([^:%(%),]+):%s*(.*)$")
    if prefix and rest:find(",", 1, true) then
        local parts = {}
        for p in (rest .. ","):gmatch("([^,]*),") do parts[#parts + 1] = trim(p) end
        local request = table.concat(parts, ", ", 3)
        return { kind = "call", prefix = trim(prefix), addressee = parts[1] or "", callsign = parts[2] or "",
                 request = request, body = rest }
    end
    return { kind = "plain", body = s }
end

local function firstWord(s) return norm(tostring(s or ""):match("^%s*(%S+)") or "") end

-- starts with the callsign (case and spacing insensitive), followed by a comma or the end
local function addressedTo(body, cs)
    if not cs or cs == "" then return true end
    local b, c = lower(body), lower(trim(cs))
    if b:sub(1, #c) ~= c then return false end
    local nxt = b:sub(#c + 1, #c + 1)
    return nxt == "" or nxt == "," or nxt == " " or nxt == "."
end

local function looksLikeVectors(body, english)
    local b = lower(body)
    if english then
        return b:find("heading", 1, true) ~= nil and (b:find("qfe", 1, true) ~= nil or b:find("qnh", 1, true) ~= nil)
    end
    -- any language: a 3-digit heading and a pressure (nn.nn, or a second 3-4 digit number)
    local big = 0
    for n in b:gmatch("%f[%d]%d+%f[%D]") do if #n == 3 or #n == 4 then big = big + 1 end end
    local dec = b:find("%f[%d]%d%d[%.,]%d%d%f[%D]") ~= nil
    return big >= 1 and (dec or big >= 2) and b:find("%f[%d]%d%d%d%f[%D]") ~= nil
end

local function looksLikeMarshal(body)
    local b = lower(body)
    return b:find("brc", 1, true) ~= nil or b:find("case", 1, true) ~= nil or b:find("mother", 1, true) ~= nil
end

return function(ctx)
    local log = ctx.log or function() end
    local now = ctx.now or os.clock
    local A = { FLAGS = FLAGS, norm = norm, parse = parse }

    local contact          -- { id, kind, field, raw, time, seq, callsign, addrKey, reqKey, airborne, groundSince }
    local seq = 0
    local last             -- our last call: { addressee, callsign, request, reqKey, t }
    local myCallsign
    local inboundKeys = { inbound = true }       -- request words that made a contact (any language)
    local marshalAddr = { marshal = true }       -- addressees of calls that made a carrier contact
    local lastPoll, lastSend = -1e9, -1e9
    local lastKey

    local function server(code) if ctx.inServer then return ctx.inServer(code) end end

    -- v1.1: the map's callsign table, indexed by norm(callsign) -> airfield id
    local csSrc, csIndex = nil, {}
    local function callsignIndex()
        local t
        if ctx.radioCallsigns then local ok, r = pcall(ctx.radioCallsigns); t = ok and type(r) == "table" and r or nil end
        if t ~= csSrc then
            csSrc, csIndex = t, {}
            local dup = {}
            for id, cs in pairs(t or {}) do
                id = tonumber(id)
                if id and type(cs) == "string" then
                    local keys = { norm(cs), norm((cs:gsub("^[\128-\255]+", ""))) }
                    for _, k in ipairs(keys) do
                        if k ~= "" then
                            if csIndex[k] and csIndex[k] ~= id then dup[k] = true end
                            csIndex[k] = id
                        end
                    end
                end
            end
            for k in pairs(dup) do csIndex[k] = nil end   -- ambiguous: leave it to the server lookup
        end
        return csIndex
    end
    local function callsignId(name) return callsignIndex()[norm(name)] end
    A.callsignId = callsignId
    -- a field's key for comparing calls and replies: the callsign's airfield id, else the name
    local function fieldKey(name)
        local id = callsignId(name)
        if id then return "#" .. id end
        return norm(name)
    end

    local function publish(globalOnly)
        local c = contact
        if not globalOnly then server(string.format(
            "trigger.action.setUserFlag('%s', %d); trigger.action.setUserFlag('%s', %d); " ..
            "trigger.action.setUserFlag('%s', %d); trigger.action.setUserFlag('%s', %d); return 'ok'",
            FLAGS.ID, c and c.id or 0, FLAGS.KIND, c and ((c.kind == "carrier" or c.kind == "ship") and 2 or 1) or 0,
            FLAGS.SEQ, seq, FLAGS.TIME, c and math.floor(c.time) or 0)) end
        if ctx.toMission then
            -- v1.54: the crew scripts know "airfield" / "carrier": a ship contact goes as a carrier; with no ship
            -- yet the name "Marshal" (their "any ship divert" case)
            local gk = (c and c.kind == "ship") and "carrier" or (c and c.kind)
            local gn = (c and tostring(c.field or "") ~= "") and tostring(c.field) or "Marshal"
            local g = c and string.format("DCSCREW_ATC = { seq = %d, id = %d, kind = %q, name = %q, t = %d }",
                    seq, c.id, gk, gn, math.floor(c.time))
                or string.format("DCSCREW_ATC = { seq = %d }", seq)
            ctx.toMission(g)
        end
        lastSend = now()
    end

    -- airfield name -> id, resolved name (ASSUMED Airbase / world API in the "server" state)
    local function resolveByName(name)
        local res = server(string.format([[
local want = %q
local function norm(s) return (tostring(s or ''):lower():gsub('[^%%w\128-\255]', '')) end
local ab = Airbase.getByName(want)
if not ab then
  local n, hit, sub, nsub = norm(want), nil, nil, 0
  for _, a in ipairs(world.getAirbases() or {}) do
    local nm = norm(a:getName())
    local okC, cs = pcall(function() return a:getCallsign() end)
    if nm == n or (okC and cs and norm(cs) == n) then hit = a break end
    if n ~= '' and nm:find(n, 1, true) then sub = a; nsub = nsub + 1 end
  end
  ab = hit or (nsub == 1 and sub) or nil
end
if not ab then return '-1|' end
return tostring(ab:getID()) .. '|' .. tostring(ab:getName())]], name))
        local id, nm = tostring(res or ""):match("^(%-?%d+)|(.*)$")
        id = tonumber(id)
        if id and id > 0 then return id, nm end
        return -1, name
    end

    -- v1.1: the callsign table first, then the name lookup, then -1
    local function resolveField(name)
        local cid = callsignId(name)
        if cid then
            local res = server(string.format([[
local want = %d
for _, a in ipairs(world.getAirbases() or {}) do
  if a:getID() == want then return tostring(want) .. '|' .. tostring(a:getName()) end
end
return '-1|']], cid))
            local id, nm = tostring(res or ""):match("^(%-?%d+)|(.*)$")
            id = tonumber(id)
            if id and id > 0 and nm ~= "" then return id, nm end
            if res == nil then return cid, name end     -- no server state here: the map's id, the heard name
            log("ATC contact: callsign " .. tostring(name) .. " = airfield " .. cid .. " in Radio.lua, but no airbase has that id")
        end
        return resolveByName(name)
    end

    -- the nearest ship airbase to the player (ASSUMED: world.getPlayer / Unit.getByName, Airbase.Category.SHIP)
    local function resolveCarrier()
        local unitName = ctx.playerUnitName and ctx.playerUnitName() or ""
        local res = server(string.format([[
local u = (%q ~= '' and Unit.getByName(%q)) or (world.getPlayer and world.getPlayer())
if not u then return '-1|' end
local p = u:getPoint()
local best, bd
for _, a in ipairs(world.getAirbases() or {}) do
  local d = a:getDesc()
  if d and d.category == Airbase.Category.SHIP then
    local q = a:getPoint(); local dd = (q.x - p.x)^2 + (q.z - p.z)^2
    if not bd or dd < bd then best, bd = a, dd end
  end
end
if not best then return '-1|' end
return tostring(best:getID()) .. '|' .. tostring(best:getName())]], unitName, unitName))
        local id, nm = tostring(res or ""):match("^(%-?%d+)|(.*)$")
        id = tonumber(id)
        if id and id > 0 then return id, nm end
        return -1, "Marshal"
    end

    -- v1.54 (Toni, 27 Dec): a ship or carrier contact is never chosen by distance ("I don't want vectors to
    -- another ship in the fleet just because I happen to be overflying it"): the ship the call names (an
    -- airbase of that name), else the ship chosen in the strip map's Refold/Divert list (ctx.divertTarget()
    -- -> { abId, name, kind }), else none yet (id -1, no name): the first ship picked for Divert or vectors
    -- afterwards becomes the contact (A.bindShip). The nearest-ship lookup (resolveCarrier) is not used.
    local function isShipKind(k) return k == "ship" or k == "carrier" end
    local function resolveShip(raw)
        local r = trim(raw or "")
        if r ~= "" and norm(r) ~= "marshal" and norm(r) ~= "mother" then
            local id, nm = resolveField(r)
            if id and id > 0 then return id, nm end
        end
        local d = ctx.divertTarget and ctx.divertTarget() or nil
        if type(d) == "table" and isShipKind(d.kind) and tonumber(d.abId) and tonumber(d.abId) > 0 then
            return tonumber(d.abId), tostring(d.name or "")
        end
        return -1, ""
    end

    local function set(kind, raw, call)
        local id, name
        if isShipKind(kind) then id, name = resolveShip(raw) else id, name = resolveField(raw) end
        seq = seq + 1
        contact = { id = id, kind = kind, field = name, raw = raw, time = now(), seq = seq,
                    callsign = call and call.callsign or myCallsign,
                    addrKey = fieldKey(call and call.addressee or raw), reqKey = call and call.reqKey or nil }
        if call and call.reqKey and call.reqKey ~= "" then
            if kind == "carrier" then marshalAddr[norm(call.addressee)] = true else inboundKeys[call.reqKey] = true end
        end
        local heard = (raw and raw ~= "" and norm(raw) ~= norm(name)) and (tostring(raw) .. ", ") or ""
        if id < 0 and isShipKind(kind) then
            log(string.format("ATC contact: %s, not yet chosen (%s) - the ship picked next in Refold/Divert or vectors", kind,
                tostring(raw ~= "" and raw or "no station named")))
        else
            log(string.format("ATC contact: %s %s (%sid %d) - vectors enabled", kind, tostring(name), heard, id))
        end
        publish()
    end

    -- v1.54: a ship / carrier contact with no ship yet takes the one picked for Divert or vectors
    -- (site = { abId, name, kind }); true when the contact is (now) that ship
    function A.bindShip(site)
        local c = contact
        if not (c and isShipKind(c.kind) and type(site) == "table" and isShipKind(site.kind)) then return false end
        local id = tonumber(site.abId)
        if not id or id <= 0 then return false end
        if c.id == id then return true end
        if c.id > 0 then return false end                 -- already a ship: another one is not taken
        c.id, c.field = id, tostring(site.name or "")
        seq = seq + 1; c.seq = seq
        log(string.format("ATC contact: %s %s (id %d, picked after the call) - vectors enabled", c.kind, c.field, id))
        publish()
        return true
    end

    -- is this heard field name the contact's field? (callsign or airfield name)
    local function isContactField(name)
        local c = contact
        if not c then return false end
        local k = fieldKey(name)
        if k == c.addrKey or k == fieldKey(c.raw) or norm(name) == norm(c.field) then return true end
        local id = callsignId(name)
        return id ~= nil and c.id > 0 and id == c.id
    end

    function A.clear(why)
        if not contact then return end
        contact = nil
        seq = seq + 1
        log("ATC contact cleared (" .. tostring(why) .. ")")
        publish()
    end

    function A.contact()
        local c = contact
        if not c then return nil end
        return { id = c.id, kind = c.kind, field = c.field, raw = c.raw, time = c.time, seq = c.seq, callsign = c.callsign,
                 request = c.reqKey }                     -- v1.54: the call's request word ("inbound") for the label
    end

    function A.text() if contact then return nil end return "Contact ATC to enable vectors" end

    -- v1.54 (Toni, 27 Dec: Naval-1-1 "Arrival. Inbound" answered, no contact, no radio lines in the
    -- log): every radio line goes to DCSCrew.log ("radio: ..."), the first 300 of a DCS session
    local heardN = 0
    function A.message(text)
        if type(text) ~= "string" or text == "" then return end
        if heardN < 300 then
            heardN = heardN + 1
            log("radio: " .. text:gsub("[\r\n]+", " "))
        end
        local m = parse(text)
        local t = now()
        -- v1.54: a reply written like a call ("Naval-1-1: Rotary 6, ...") - the field we last called, to our
        -- callsign, within 120 s - is a reply from that field (ASSUMED form; not yet seen)
        if m.kind == "call" and last and t - last.t <= REPLY_WINDOW_S and last.callsign ~= ""
            and fieldKey(m.prefix) == fieldKey(last.addressee) and norm(m.addressee) == norm(last.callsign) then
            m = { kind = "reply", who = m.prefix, field = m.prefix, body = m.body }
        end
        if m.kind == "call" then
            if lower(m.body):find("abort", 1, true) then
                last = nil
                A.clear("abort inbound")
                return
            end
            local call = { addressee = m.addressee, callsign = m.callsign, request = m.request,
                           reqKey = firstWord(m.request), t = t }
            if m.callsign ~= "" then myCallsign = m.callsign end
            last = call
            if contact and not isContactField(m.addressee)
                and (inboundKeys[call.reqKey] or marshalAddr[norm(m.addressee)]) then
                A.clear("inbound to " .. (m.addressee ~= "" and m.addressee or "an unnamed field"))
            end
            return
        end
        local cs = last and last.callsign or myCallsign
        if m.kind == "reply" then
            if not addressedTo(m.body, cs) then return end
            local b = lower(m.body)
            if contact and contact.kind == "airfield" and b:find("taxi to parking", 1, true)
                and isContactField(m.field) then
                A.clear("landed (taxi to parking)")
                return
            end
            local recent = last and t - last.t <= REPLY_WINDOW_S and fieldKey(last.addressee) == fieldKey(m.field)
            if looksLikeVectors(m.body, true) or (recent and looksLikeVectors(m.body, false)) then
                set("airfield", m.field, recent and last or nil)
                last = nil
            elseif recent then
                log("ATC: reply from " .. tostring(m.field) .. " not taken as a contact (no heading + pressure)")
            end
            return
        end
        -- plain: carrier Marshal reply (no prefix), or e.g. "You are not authorized to land"
        if last and cs and cs ~= "" and t - last.t <= REPLY_WINDOW_S
            and addressedTo(m.body, cs) and looksLikeMarshal(m.body) then
            set("carrier", last.addressee, last)
            last = nil
        -- v1.54 (Toni's log, 27 Dec, AH-6L to Naval-1-1): a ship with a helideck - the call names no station
        -- ("PLAYER: , 016, inbound") and the reply has no prefix ("016, fly heading 286 for 2, QFE 29.93,
        -- runway 04, to pattern altitude") -> a ship contact: the ship chosen for Divert (else the nearest)
        elseif last and cs and cs ~= "" and t - last.t <= REPLY_WINDOW_S and trim(last.addressee) == ""
            and addressedTo(m.body, cs) and (looksLikeVectors(m.body, true) or looksLikeVectors(m.body, false)) then
            set("ship", "", last)
            last = nil
        elseif lower(m.body):find("not authorized", 1, true) then
            log("ATC: " .. m.body .. " - no contact")
            last = nil
        end
    end

    -- onGameEvent: "landing", playerID, unit_missionID, airdromeName (ASSUMED argument order)
    function A.gameEvent(ev, playerId)
        if ev ~= "landing" or not contact then return end
        local me = ctx.myPlayerId and ctx.myPlayerId()
        if me ~= nil and playerId ~= nil and playerId ~= me then return end
        A.clear("landed")
    end

    local function poll()
        local res = server(string.format([[
local n = %q
local u = (n ~= '' and Unit.getByName(n)) or (world.getPlayer and world.getPlayer())
local g = trigger.misc.getUserFlag
local st = 'none'
if u and u.inAir then st = u:inAir() and 'air' or 'ground' end
return st .. '|' .. tostring(g('%s') or 0) .. '|' .. tostring(g('%s') or 0)]],
            ctx.playerUnitName and ctx.playerUnitName() or "", FLAGS.ID, FLAGS.SEQ))
        if type(res) ~= "string" then return end
        local st, fid, fseq = res:match("^(%a+)|(%-?%d+)|(%-?%d+)$")
        fid, fseq = tonumber(fid), tonumber(fseq)
        if fid == 0 and fseq and fseq > seq then       -- the crew script cleared it (0 / 0 / seq + 1)
            seq = fseq
            A.clear("cleared by the crew script")
            return
        end
        if st == "air" then contact.airborne, contact.groundSince = true, nil
        elseif st == "ground" and contact.airborne then
            contact.groundSince = contact.groundSince or now()
            if now() - contact.groundSince >= GROUND_S then A.clear("landed") end
        end
    end

    function A.frame(inMission)
        if not inMission then return end
        local key = ctx.playerKey and ctx.playerKey()
        if key ~= lastKey then
            if lastKey ~= nil then A.clear("aircraft / unit change") end
            lastKey = key
        end
        local t = now()
        if contact and t - lastPoll >= POLL_S then
            lastPoll = t
            local ok, err = pcall(poll)
            if not ok then log("ATC contact poll error: " .. tostring(err)) end
        end
        if seq > 0 and t - lastSend >= RESEND_S then publish(true) end   -- the global only: a crew-script clear in the flags stays
    end

    function A.reset(why)
        A.clear(why or "mission")
        last, myCallsign, lastKey = nil, nil, nil
        lastPoll, lastSend = -1e9, -1e9
    end

    return A
end
