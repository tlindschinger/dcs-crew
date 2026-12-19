----------------------------------------------------------------
-- DCSCrew_loader.lua (v1.23): the body of the DCSCrew hook, moved out of
-- Scripts\Hooks\DCSCrew_hook.lua with the mod (Mods\Services\DCSCrew\Common\).
-- The hook finds the mod root and runs this file once at DCS start; it is not
-- reloaded ("Reload DCSCrew" loads the core, the profiles, the modules and the
-- stand-alone hooks again, not this file: DCS restart needed after changing it).
-- What it does: opens Logs\DCSCrew.log, calls DCS.setUserCallbacks once (one
-- dispatcher forwarding to the current core), builds the core (Common\DCSCrew_core.lua),
-- the reload and the file fingerprint for reload-on-change, sets DCSCREW_LOADER.
-- Called as dofile(path)(A): A.version (the hook's VERSION), A.lfs, A.wd (Saved
-- Games\DCS\), A.rootRel (Mods\Services\DCSCrew\ or the old Scripts\DCSCrew\),
-- A.root (wd .. rootRel), A.oldRoot (an old Scripts\DCSCrew\ left next to the new
-- place, or nil), A.log (the hook's log, before this file opened Logs\DCSCrew.log).
----------------------------------------------------------------
return function(A)
local VERSION = A.version
local lfs = A.lfs
local WD = A.wd or ""
local ROOT_REL = A.rootRel
local BASE_DIR = A.root
local CORE_PATH = BASE_DIR .. [[Common\DCSCrew_core.lua]]
local OLD_ROOT = A.oldRoot
local logFile = io.open(WD .. [[Logs\DCSCrew.log]], "w")
local function log(msg)
    msg = tostring(msg)
    if logFile then
        logFile:write("[" .. os.date("%H:%M:%S") .. "] " .. msg .. "\r\n")
        logFile:flush()
    end
    pcall(function() _G.log.write("DCSCrew", _G.log.INFO, msg) end)
end

-- callbacks forwarded to the core / the stand-alone hooks (no "Try" callbacks:
-- those answer DCS with a return value)
local CB_NAMES = { "onSimulationFrame", "onMissionLoadBegin", "onMissionLoadEnd", "onSimulationStart",
    "onSimulationStop", "onSimulationPause", "onSimulationResume", "onPlayerChangeSlot", "onGameEvent",
    "onNetConnect", "onNetDisconnect", "onNetMissionChanged", "onPlayerConnect", "onPlayerDisconnect",
    "onPlayerStart", "onPlayerStop",
    "onRadioMessage" }   -- v1.21: radio calls / ATC replies (ATC contact; Toni's probe, 1 Dec)

local L = { core = nil, pending = nil, slots = {}, fp = nil, errs = {}, wrapOk = true }
local realSetUserCallbacks = DCS.setUserCallbacks

------------------------------------------------------------
-- Stand-alone hooks (MosquitoAuto, MosquitoMagVar, HueyMagVar) call
-- DCS.setUserCallbacks themselves. While they load, that call is answered here:
-- the n-th handler of a profile gets a forwarding table, registered with DCS
-- once; a reload points the same table at the new handler.
------------------------------------------------------------
local function proxySlot(id, h)
    local slot = L.slots[id]
    if not slot then
        slot = { proxy = {} }
        L.slots[id] = slot
        local function add(name)
            if slot.proxy[name] then return end
            slot.proxy[name] = function(...)
                local cur = slot.h
                local f = cur and cur[name]
                if f then return f(...) end
            end
        end
        for _, n in ipairs(CB_NAMES) do add(n) end
        for n, f in pairs(h) do if type(n) == "string" and type(f) == "function" then add(n) end end
        slot.h = h
        realSetUserCallbacks(slot.proxy)
    else
        for n, f in pairs(h) do
            if type(n) == "string" and type(f) == "function" and not slot.proxy[n] then
                log("reload: stand-alone hook " .. id .. " has a new callback " .. n .. " - it runs after a DCS restart")
            end
        end
        slot.h = h
    end
    return slot
end

local function runStandalone(key, fn, ...)
    local n, got = 0, {}
    local okW = pcall(function()
        DCS.setUserCallbacks = function(h)
            n = n + 1
            if type(h) == "table" then got[#got + 1] = key .. "#" .. n; proxySlot(key .. "#" .. n, h) end
        end
    end)
    if not okW then
        -- DCS table not writable: the hooks register themselves (as in v1.01), and
        -- a reload leaves them alone
        L.wrapOk = false
        if L.standaloneDone and L.standaloneDone[key] then
            log("reload: stand-alone hooks of " .. key .. " not reloaded (DCS restart needed)")
            return true
        end
    end
    local ok, err = pcall(fn, ...)
    if okW then DCS.setUserCallbacks = realSetUserCallbacks end
    L.standaloneDone = L.standaloneDone or {}
    L.standaloneDone[key] = true
    -- handlers of this profile from an earlier load that weren't registered again: switched off
    for id, slot in pairs(L.slots) do
        if id:sub(1, #key + 1) == key .. "#" and tonumber(id:sub(#key + 2)) > n then slot.h = nil end
    end
    if L.reloading and L.inMission then
        -- reloaded mid-mission: the new handlers start as DCS would have started them
        for _, id in ipairs(got) do
            local h = L.slots[id].h
            if h and h.onSimulationStart then
                local okS, errS = pcall(h.onSimulationStart)
                if not okS then log("reload: " .. id .. " onSimulationStart: " .. tostring(errS)) end
            end
        end
    end
    return ok, err
end

------------------------------------------------------------
-- Files under the mod root: compile check and change fingerprint
------------------------------------------------------------
local function walk(dir, out)
    out = out or {}
    if not (lfs and lfs.dir) then return out end
    local okD, iter, obj = pcall(lfs.dir, dir)
    if not okD or not iter then return out end
    local names = {}
    for name in iter, obj do
        if name ~= "." and name ~= ".." then names[#names + 1] = name end
    end
    table.sort(names)
    for _, name in ipairs(names) do
        local p = dir .. name
        local mode = lfs.attributes(p, "mode")
        if mode == "directory" then
            -- Sounds\ (clips) and Python\ (the bundled Python, v1.23) are not mod code
            local lower = name:lower()
            if lower ~= "sounds" and lower ~= "python" then walk(p .. "\\", out) end
        elseif mode == "file" then
            local ext = name:match("%.(%w+)$")
            ext = ext and ext:lower()
            if ext == "lua" or ext == "dlg" then out[#out + 1] = p end
        end
    end
    return out
end

local function readFile(p)
    local f = io.open(p, "rb")
    if not f then return nil end
    local t = f:read("*a"); f:close()
    return t
end

-- path -> "size/modification" (or the file's text where lfs gives no times)
local function fingerprint()
    local fp = {}
    for _, p in ipairs(walk(BASE_DIR)) do
        local ok, a = pcall(lfs.attributes, p)
        if ok and type(a) == "table" and a.modification then
            fp[p] = tostring(a.size) .. "/" .. tostring(a.modification)
        else
            fp[p] = readFile(p) or ""
        end
    end
    return fp
end

local function changedFiles(old, new)
    local list = {}
    for p, v in pairs(new) do if old[p] ~= v then list[#list + 1] = p end end
    for p in pairs(old) do if new[p] == nil then list[#list + 1] = p .. " (removed)" end end
    table.sort(list)
    return list
end

local function compileAll()
    local bad = {}
    for _, p in ipairs(walk(BASE_DIR)) do
        if p:lower():match("%.lua$") then
            local text = readFile(p)
            if not text then
                bad[#bad + 1] = p .. ": can't read"
            else
                local f, err = loadstring(text, "@" .. p)
                if not f then bad[#bad + 1] = tostring(err) end
            end
        end
    end
    return bad
end

------------------------------------------------------------
-- Load / reload the core
------------------------------------------------------------
local H = { log = log, version = VERSION, runStandalone = runStandalone,
    root = BASE_DIR, rootRel = ROOT_REL, oldRoot = OLD_ROOT }   -- v1.23: the mod root
function H.requestReload(why) L.pending = why or "requested"; log("reload requested (" .. tostring(L.pending) .. ")") end

local function buildCore(strict)
    if strict then
        local bad = compileAll()
        if #bad > 0 then
            for _, b in ipairs(bad) do log("reload: does not compile: " .. b) end
            return nil, "a file does not compile: " .. bad[1]
        end
    end
    local text = readFile(CORE_PATH)
    if not text then return nil, "not found: " .. CORE_PATH end
    local chunk, err = loadstring(text, "@" .. CORE_PATH)
    if not chunk then return nil, tostring(err) end
    local okM, make = pcall(chunk)
    if not okM or type(make) ~= "function" then return nil, "core file: " .. tostring(make) end
    local okC, core = pcall(make, H)
    if not okC or type(core) ~= "table" or type(core.handler) ~= "table" then return nil, "core: " .. tostring(core) end
    if strict and L.core then
        local had, has = L.core.profileKeys(), core.profileKeys()
        for key in pairs(had) do
            if not has[key] then return nil, "the " .. key .. " profile did not load (see the lines above)" end
        end
    end
    return core
end

local function say(msg, sec)
    log(msg)
    if L.core and L.core.outText then pcall(L.core.outText, msg, sec or 10) end
end

local function reload(why)
    log("reload (" .. tostring(why) .. ")")
    local new, err = buildCore(true)
    if not new then
        say("DCSCrew: reload failed - " .. tostring(err) .. ". The old version keeps running (see DCSCrew.log)", 15)
        L.fp = fingerprint()           -- not tried again at every mission load
        return false
    end
    local okH, hand = pcall(L.core.handoff)
    if not okH then log("reload: handoff: " .. tostring(hand)); hand = nil end
    L.inMission = hand and hand.inMission
    local okS, errS = pcall(L.core.stop)
    if not okS then log("reload: stopping the old core: " .. tostring(errS)) end
    L.core = new
    L.reloading = true
    local okT, errT = pcall(new.start, hand, true)
    L.reloading = false
    if not okT then log("reload: start: " .. tostring(errT)) end
    L.fp = fingerprint()
    L.reloads = (L.reloads or 0) + 1
    say("DCSCrew v" .. tostring(new.version) .. " reloaded", 6)
    return true
end

------------------------------------------------------------
-- The one set of DCS callbacks
------------------------------------------------------------
local dispatcher = {}
for _, name in ipairs(CB_NAMES) do
    dispatcher[name] = function(...)
        if name == "onSimulationFrame" and L.pending then
            local why = L.pending
            L.pending = nil
            local ok, err = pcall(reload, why)
            if not ok then log("reload error: " .. tostring(err)) end
        elseif name == "onMissionLoadEnd" and L.fp and L.core then
            local on = L.core.getConfig and L.core.getConfig("reloadOnChange")
            if on ~= false then
                local okF, fp = pcall(fingerprint)
                local list = okF and changedFiles(L.fp, fp) or {}
                if #list > 0 then
                    local ok, err = pcall(reload, "files changed: " .. table.concat(list, ", ", 1, math.min(#list, 5)) ..
                        (#list > 5 and (" and " .. (#list - 5) .. " more") or ""))
                    if not ok then log("reload error: " .. tostring(err)) end
                end
            end
        end
        local c = L.core
        local f = c and c.handler[name]
        if not f then return end
        local ok, err = pcall(f, ...)
        if not ok then
            local n = (L.errs[name] or 0) + 1
            L.errs[name] = n
            if n <= 20 then log(name .. " error: " .. tostring(err)) end
        end
    end
end

-- for the offline tests and the log; v1.23: set before the core loads (the stand-alone hooks read .root)
DCSCREW_LOADER = { version = VERSION, state = L, reload = function(why) return reload(why or "test") end,
    root = BASE_DIR, rootRel = ROOT_REL, oldRoot = OLD_ROOT }   -- v1.23: for the stand-alone hooks (MosquitoAuto)
local core, err = buildCore(false)
if not core then
    log("DCSCrew load error: " .. tostring(err))
    if net and net.log then net.log("DCSCrew: load error: " .. tostring(err)) end
else
    L.core = core
    realSetUserCallbacks(dispatcher)
    local ok, errS = pcall(core.start, nil, false)
    if not ok then log("DCSCrew start error: " .. tostring(errS)) end
    local okF, fp = pcall(fingerprint)
    L.fp = okF and fp or {}
end
end
