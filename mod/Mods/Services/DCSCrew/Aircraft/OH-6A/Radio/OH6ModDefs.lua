----------------------------------------------------------------
-- DCSCrew - Aircraft/OH-6A/Radio/OH6ModDefs.lua  (v1.35)
-- Reads the installed OH-6A mod's own device ids and command numbers at
-- load time, so a mod update that adds or removes a device does not send
-- the crew's radio commands to the wrong device.
--
-- Why: Toni's dcs.log of 16 Dec 2026 ("lua state still active ...") shows
-- a newer OH-6A mod (GNS430 added, RWR gone): COM1 13, COM2 14,
-- AN_ARC_51 15, AN_ARC_54 16, AN_ARC_83 17, INTERCOM_INTERFACE 19 - one
-- lower than in his log of 25 Nov 2026 (COM1 14 ... AN_ARC_83 18). The
-- built-in ids were the old ones, so the ADF function switch and band
-- clicks went to the INTERCOM device and nothing moved, and the UHF knob
-- clicks went to the FM set.
--
-- How (ASSUMED - not checked in DCS): the mod's Cockpit\Scripts\devices.lua
-- and command_defs.lua are plain Lua tables built with counter(); they are
-- run here in an empty environment (no DCS functions, dofile / require do
-- nothing) and the devices, Keys and device_commands tables are taken
-- from it. Searched: config oh6ModFolder, then
-- <Saved Games>\DCS\Mods\aircraft\OH-6A, <DCS install>\Mods\aircraft\OH-6A,
-- then any folder in those Mods\aircraft whose devices.lua lists AN_ARC_83.
-- Nothing found or a file that won't run: nil (the built-in ids stay).
--
-- make(ctx) -> R  with R.devices, R.keys, R.commands (tables or nil),
-- R.dir (the Scripts folder used) and R.note (one line for the log).
-- ctx: lfs, writedir (string), installDir (string or function), config.
----------------------------------------------------------------
return function(ctx)
    local lfs = ctx.lfs
    local R = { note = "" }

    local function isFile(p)
        if lfs and lfs.attributes then
            local ok, m = pcall(lfs.attributes, p, "mode")
            return ok and m == "file"
        end
        local f = io.open(p, "r")
        if f then f:close() return true end
        return false
    end
    local function slash(d)
        if d == nil or d == "" then return nil end
        d = tostring(d)
        if not d:find("[\\/]$") then d = d .. "\\" end
        return d
    end
    local function readAll(p)
        local f = io.open(p, "r")
        if not f then return nil end
        local s = f:read("*a")
        f:close()
        return s
    end

    -- run one of the mod's definition files; returns its environment or nil, err
    local function runDefs(p)
        local src = readAll(p)
        if not src then return nil, "can't read " .. p end
        local fn, err = loadstring(src, "=" .. p)
        if not fn then return nil, tostring(err) end
        local noop = function() end
        local env = { math = math, string = string, table = table, pairs = pairs, ipairs = ipairs,
                      tonumber = tonumber, tostring = tostring, type = type, print = noop,
                      dofile = noop, require = noop, _ = function(s) return s end }
        setfenv(fn, env)
        local ok, e = pcall(fn)
        if not ok then return nil, tostring(e) end
        return env
    end

    local function numbers(t)
        if type(t) ~= "table" then return nil end
        local out, n = {}, 0
        for k, v in pairs(t) do
            if type(k) == "string" and type(v) == "number" then out[k] = v; n = n + 1 end
        end
        return n > 0 and out or nil
    end

    local function scriptsIn(modDir)
        modDir = slash(modDir)
        if not modDir then return nil end
        for _, sub in ipairs({ "Cockpit\\Scripts\\", "Cockpit\\", "" }) do
            if isFile(modDir .. sub .. "devices.lua") then return modDir .. sub end
        end
        return nil
    end

    local function findScripts()
        local cfg = ctx.config or {}
        local roots = {}
        local own = cfg.oh6ModFolder
        if type(own) == "string" and own ~= "" then
            local s = scriptsIn(own)
            if s then return s end
        end
        local wd = slash(ctx.writedir)
        if wd then roots[#roots + 1] = wd .. "Mods\\aircraft\\" end
        local inst = ctx.installDir
        if type(inst) == "function" then local ok, v = pcall(inst); inst = ok and v or nil end
        inst = slash(inst)
        if inst then roots[#roots + 1] = inst .. "Mods\\aircraft\\" end
        for _, r in ipairs(roots) do
            local s = scriptsIn(r .. "OH-6A")
            if s then return s end
        end
        -- another folder name: the one whose devices.lua has the ADF
        if lfs and lfs.dir then
            for _, r in ipairs(roots) do
                local ok, it, st = pcall(lfs.dir, r)
                if ok and it then
                    for name in it, st do
                        if name ~= "." and name ~= ".." and name:upper():find("OH") then
                            local s = scriptsIn(r .. name)
                            local txt = s and readAll(s .. "devices.lua")
                            if txt and txt:find("AN_ARC_83", 1, true) then return s end
                        end
                    end
                end
            end
        end
        return nil
    end

    local okFind, dir = pcall(findScripts)
    if not okFind or not dir then
        R.note = "OH-6A mod scripts (devices.lua) not found - built-in device ids used"
        return R
    end
    R.dir = dir
    local env, err = runDefs(dir .. "devices.lua")
    if env then R.devices = numbers(env.devices) end
    local notes = { (R.devices and "device ids" or ("no device ids (" .. tostring(err) .. ")")) .. " from " .. dir .. "devices.lua" }
    if isFile(dir .. "command_defs.lua") then
        local env2, err2 = runDefs(dir .. "command_defs.lua")
        if env2 then R.keys, R.commands = numbers(env2.Keys), numbers(env2.device_commands) end
        notes[#notes + 1] = (R.commands and "commands" or ("no commands (" .. tostring(err2) .. ")")) .. " from command_defs.lua"
    end
    R.note = table.concat(notes, ", ")
    return R
end
