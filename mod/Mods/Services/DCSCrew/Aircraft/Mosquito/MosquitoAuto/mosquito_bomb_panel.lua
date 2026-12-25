----------------------------------------------------------------
-- mosquito_bomb_panel.lua  (Scripts\MosquitoCrew\MosquitoAuto)
-- Loaded by MosquitoAuto.lua each time a bomb run starts, so edits
-- here take effect on the next "Start Bomb Run" - no reload needed.
--
-- Each step: { delay_seconds, device_id, command_id, value }
----------------------------------------------------------------

local M = {}

M.sequence = {
    { 0.00,  5, 3059,  1 }, -- Bomb panel protective cover: OPEN
    { 0.20,  5, 3061,  1 }, -- Change-over switch: BOMBS
    { 0.35,  5, 3071,  1 }, -- Nose fuze: ON
    { 0.45,  5, 3073,  1 }, -- Tail fuze: ON
    { 0.55,  5, 3063,  1 }, -- Station 1 power: ON
    { 0.65,  5, 3065,  1 }, -- Station 2 power: ON
    { 0.75,  5, 3067,  1 }, -- Station 3 power: ON
    { 0.85,  5, 3069,  1 }, -- Station 4 power: ON
    -- Bomb doors lever (device 17 / 3001) DOWN = doors open. A rocker: one notch per push, 0 = release
    -- (v1.45: release, down, release, down, release - fully down from up or neutral)
    { 1.00, 17, 3001,  0 },
    { 1.10, 17, 3001, -1 },
    { 1.20, 17, 3001,  0 },
    { 1.30, 17, 3001, -1 },
    { 1.40, 17, 3001,  0 },
}

local startTime = 0
local index = 1

-- now = model time in seconds (supplied by the hook)
function M.start(now)
    startTime = now
    index = 1
end

-- click(device, command, value) is supplied by the hook.
-- Returns true when the whole sequence is finished.
function M.update(now, click)
    local elapsed = now - startTime

    -- fire every step that is due (handles low frame rates)
    while true do
        local step = M.sequence[index]
        if not step then
            return true
        end
        if elapsed < step[1] then
            return false
        end
        click(step[2], step[3], step[4])
        index = index + 1
    end
end

return M
