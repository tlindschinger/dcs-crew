-- Stand-in for the Polychop SA342 NADIR (device 22) for test/gazelle/sa342_nadir_test.py.
-- Follows the module's ASSUMED behaviour (Chuck's guide 2.4), not DCS: knobs by absolute
-- performClickableAction values (3002 mode arg 331, 3003 parameter arg 332), keys act on the
-- press (1), the release (0) is counted. Parameter BUT and no line being edited: a digit
-- selects that BUT; ENT starts editing it (line 1, blinking), DOWN goes to line 2, EFF takes
-- the last digit (then the hemisphere) off the line, digits / hemisphere keys (line 1: 2 = N,
-- 8 = S; line 2: 6 = E, 4 = W, only on an empty line) write, ENT stores. The display as cockpit
-- params (NADIR\Main_page.lua names) or list_indication(2) text (NS.read = "params" / "ind" / "none").
NS = {}
function nadirReset()
  NS = { A = { [330] = 0.8, [331] = 0.4, [332] = 1.0 }, but = 1, edit = nil, l1 = "", l2 = "", h1 = "", h2 = "",
         db = {}, cautions = { ERR = false, NAV = false, AIR = false, PANNE = false }, read = "params",
         presses = {}, clicks = {}, knobDead = {}, effEach = 1, down = {} }
  for i = 1, 9 do NS.db[i] = { h1 = "N", l1 = "4" .. i .. "000", h2 = "E", l2 = "4" .. i .. "000" } end
end
nadirReset()
local NAME = { [3004] = "ENT", [3008] = "DOWN", [3009] = "0", [3023] = "EFF" }
for d = 1, 9 do NAME[3009 + d] = tostring(d) end
local function load() local p = NS.db[NS.but]; NS.h1, NS.l1, NS.h2, NS.l2 = p.h1, p.l1, p.h2, p.l2 end
NADIR = { performClickableAction = function(self, cmd, v)
  NS.clicks[#NS.clicks + 1] = cmd .. "=" .. string.format("%g", v)
  if cmd == 3002 or cmd == 3003 then
    if not NS.knobDead[cmd] then NS.A[cmd == 3002 and 331 or 332] = v end
    return
  end
  local k = NAME[cmd]
  if not k then return end
  if v < 0.5 then
    if NS.down[cmd] then NS.presses[#NS.presses + 1] = k end
    NS.down[cmd] = nil
    return
  end
  NS.down[cmd] = true
  if NS.drop and k == NS.drop then NS.drop = nil; return end   -- one press the NADIR misses
  local param = math.floor(NS.A[332] / 0.2 + 0.5)
  if param ~= 5 then return end
  if not NS.edit then
    if k:match("^%d$") and k ~= "0" then NS.but = tonumber(k); load()
    elseif k == "ENT" then NS.edit = 1 end
    return
  end
  local L, H = "l" .. NS.edit, "h" .. NS.edit
  if k == "ENT" then
    NS.db[NS.but] = { h1 = NS.h1, l1 = NS.l1, h2 = NS.h2, l2 = NS.l2 }; NS.edit = nil
  elseif k == "DOWN" then NS.edit = 2
  elseif k == "EFF" then
    for _ = 1, NS.effEach do
      if #NS[L] > 0 then NS[L] = NS[L]:sub(1, -2) else NS[H] = "" end
    end
  elseif k:match("^%d$") then
    local hem = NS.edit == 1 and ({ ["2"] = "N", ["8"] = "S" })[k] or ({ ["6"] = "E", ["4"] = "W" })[k]
    if NS[H] == "" and NS[L] == "" and hem then NS[H] = hem
    elseif #NS[L] < 6 then NS[L] = NS[L] .. k end
  end
end }
function nadirArg(n) return NS.A[n] end
local SL = { "centmille", "dixmille", "mille", "cent", "dix", "unit" }
local function slots(pre, digits, out)
  local pad = 6 - #digits
  for i, s in ipairs(SL) do
    local c = i > pad and digits:sub(i - pad, i - pad) or ""
    out[#out + 1] = string.format('%s_%s:"%s"', pre, s, c ~= "" and c or "0")
    out[#out + 1] = string.format("%s_%s_vis:%f", pre, s, c ~= "" and 1 or 0)
  end
end
function nadirParams()
  if NS.read ~= "params" then return "" end
  local o = {}
  slots("B", NS.l1, o); slots("D", NS.l2, o)
  o[#o + 1] = "A_N_vis:" .. (NS.h1 == "N" and 1 or 0); o[#o + 1] = "A_S_vis:" .. (NS.h1 == "S" and 1 or 0)
  o[#o + 1] = "C_E_vis:" .. (NS.h2 == "E" and 1 or 0); o[#o + 1] = "C_W_vis:" .. (NS.h2 == "W" and 1 or 0)
  o[#o + 1] = 'F_unit:"' .. NS.but .. '"'; o[#o + 1] = "F_unit_vis:1"; o[#o + 1] = 'F_dix:"0"'; o[#o + 1] = "F_dix_vis:0"
  for _, c in ipairs({ "ERR", "NAV", "AIR", "PANNE" }) do o[#o + 1] = "E_" .. c .. "_vis:" .. (NS.cautions[c] and 1 or 0) end
  o[#o + 1] = "OTHER_GAUGE:0.5"
  return table.concat(o, "\n") .. "\n"
end
function nadirIndication(i)
  if NS.read ~= "ind" or i ~= 2 then return "" end
  local o = {}
  local function el(n, v) o[#o + 1] = "-----------------------------------------\n" .. n .. "\n" .. v .. "\n" end
  local IND = { "CentMille", "DixMille", "Mille", "Cent", "Dix", "Unit" }
  local function line(d, suf) local pad = 6 - #d; for j, n in ipairs(IND) do if j > pad then el(n .. suf, d:sub(j - pad, j - pad)) end end end
  if NS.h1 ~= "" then el(NS.h1, NS.h1) end
  line(NS.l1, "")
  if NS.h2 ~= "" then el(NS.h2, NS.h2) end
  line(NS.l2, "I")
  el("F_unit", tostring(NS.but))
  for _, c in ipairs({ "ERR", "NAV", "AIR", "PANNE" }) do if NS.cautions[c] then el(c, c) end end
  return table.concat(o)
end
