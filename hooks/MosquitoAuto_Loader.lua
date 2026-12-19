----------------------------------------------------------------
-- MosquitoAuto_Loader.lua  v1.1
-- DCS only auto-loads .lua files sitting directly in Scripts\Hooks,
-- so this tiny file loads the real code from the MosquitoAuto folder:
--   Scripts\Hooks\MosquitoAuto\MosquitoAuto.lua    (bomb panel, flag 7701)
--   Scripts\Hooks\MosquitoAuto\MosquitoMagVar.lua  (magnetic variation for
--                                                   Navigator v2.3+)
-- Each file is loaded separately, so a problem in one doesn't stop the other.
-- v1.1: also loads MosquitoMagVar.lua.
----------------------------------------------------------------
local FILES = {
    "MosquitoAuto.lua",
    "MosquitoMagVar.lua",
}

local okLfs, lfs = pcall(require, "lfs")
if not okLfs then
    log.write("MosquitoAuto", log.ERROR, "Loader failed: lfs not available: " .. tostring(lfs))
else
    local dir = lfs.writedir() .. [[Scripts\Hooks\MosquitoAuto\]]
    for _, name in ipairs(FILES) do
        local path = dir .. name
        if lfs.attributes(path) == nil then
            log.write("MosquitoAuto", log.ERROR, "Loader: file not found: " .. path)
        else
            local ok, err = pcall(dofile, path)
            if ok then
                log.write("MosquitoAuto", log.INFO, "Loader: loaded " .. name)
            else
                log.write("MosquitoAuto", log.ERROR, "Loader failed on " .. name .. ": " .. tostring(err))
            end
        end
    end
end
