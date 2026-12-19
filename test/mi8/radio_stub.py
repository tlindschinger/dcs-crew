# Shared set-up for tests that need the hook's radio module (beacon_test.py, vectors_test.py,
# copilot_features_test.py). Replaces the MosquitoCrew radio_test.py preamble (R1155 simulator).
#
# The real Radio\Mi8Radios.lua turns cockpit knobs and has its own test (mi8_radios_test.py, owned
# by another agent). Here a stand-in module with the same interface is written over it in the temp
# "Saved Games" folder, so these tests check the mission -> hook path: the Copilot's "radio" text
# ("open|SET", "read|SET", "tune|SET|Hz|label", "af|SET|airbase id|name", "tx|SET") reaching
# radio.tune / tuneAirfield / setTransmit / read, and radio.tunedTo(id) feeding flag 9718.
#
# Use:  exec(open(HERE + "/radio_stub.py").read())   -> make_root, setup, check, TEXT_HELPER (from
#       crew_load_test.py), root, env(), msgs(), logs(), radio_calls(), freq()
import os, re, shutil, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
_SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(_SRC[:_SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check
MOD = os.path.join(HERE, "..", "..", "mod", "Scripts")

# Stand-in for Scripts\HueyCrew\Radio\Mi8Radios.lua (runs in the hook state).
# RADIO_AF[id] = {VHF = Hz, UHF = Hz, FM = Hz}: the airfield frequencies the real module reads from
# the terrain's Radio.lua. RADIO_CALLS records every call as text.
RADIO_STUB = r'''
return function(ctx)
  local M = { SETS = { "VHF", "FM", "HF", "ADF", "ARKUD" }, status = "stub radios", FREQ = {}, TX = nil }
  RADIO_STUB, RADIO_CALLS, RADIO_AF = M, RADIO_CALLS or {}, RADIO_AF or {}
  local function rec(s) RADIO_CALLS[#RADIO_CALLS + 1] = s end
  local function put(set, hz) M.FREQ[set] = hz; if set == "VHF" or set == "UHF" then M.FREQ.VHF, M.FREQ.UHF = hz, hz end end
  function M.read(set) return M.FREQ[set == "UHF" and "VHF" or set] end
  function M.format(set, hz)
    if hz >= 1e6 then return string.format("%.3f MHz", hz / 1e6) end
    return string.format("%d kHz", math.floor(hz / 1e3 + 0.5))
  end
  function M.parse(set, text)
    local v = tonumber((tostring(text):gsub(",", ".")))
    if not v then return nil, "not a number" end
    if set == "ADF" then return math.floor(v * 1e3 + 0.5) end
    return math.floor(v * 1e6 + 0.5)
  end
  function M.tune(set, hz, label)
    rec("tune|" .. tostring(set) .. "|" .. tostring(hz) .. "|" .. tostring(label)); put(set, hz)
    ctx.say("Copilot: " .. set .. " tuned to " .. M.format(set, hz) .. (label and (" (" .. label .. ")") or ""), 6)
  end
  function M.tuneAirfield(set, id, name)
    rec("af|" .. tostring(set) .. "|" .. tostring(id) .. "|" .. tostring(name))
    local a = RADIO_AF[id]
    if a and a[set] then put(set, a[set]); ctx.say("Copilot: " .. set .. " tuned to " .. name .. " " .. M.format(set, a[set]), 6)
    else ctx.say("Copilot: " .. tostring(name) .. " has no " .. set .. " frequency", 6) end
  end
  function M.setTransmit(set) rec("tx|" .. tostring(set)); M.TX = set end
  function M.tunedTo(id)
    local a = RADIO_AF[id]
    if not a or not (a.VHF or a.UHF or a.FM) then return 9 end
    local b = 0
    if a.VHF and M.FREQ.VHF == a.VHF then b = b + 1 end
    if a.UHF and M.FREQ.VHF == a.UHF then b = b + 2 end
    if a.FM and M.FREQ.FM == a.FM then b = b + 4 end
    return b
  end
  function M.busy() return false end
  function M.frame() end
  function M.missionStart() rec("missionStart") end
  function M.missionStop() rec("missionStop") end
  function M.airfieldList() return {} end
  return M
end
'''

def install_radio_stub(root):
    os.makedirs(root + "/Mods/Services/DCSCrew/Aircraft/Mi-8MT/Radio", exist_ok=True)
    open(root + "/Mods/Services/DCSCrew/Aircraft/Mi-8MT/Radio/Mi8Radios.lua", "w", encoding="utf-8").write(RADIO_STUB)

root = make_root({"fuel_low.ogg": 1.0})
install_radio_stub(root)
inst = tempfile.mkdtemp() + "/DCS World"
os.makedirs(inst + "/Mods/terrains/Caucasus")

AIRFIELDS = "RADIO_AF = { [22] = {VHF = 134000000, UHF = 263000000, FM = 41300000}, [23] = {VHF = 132000000}, [24] = {} }"

def env(config_lua="nil", aircraft="Mi-8MT"):
    hook, mission = setup(root, config_lua=config_lua)
    hook.execute(AIRFIELDS)
    hook.execute("local rl = loadfile; loadfile = function(p) return rl((p:gsub('\\\\', '/'))) end")
    hook.globals().INST = inst
    hook.execute("require('lfs').currentdir = function() return INST end\n"
                 "DCS.getCurrentMission = function() return {mission={theatre='Caucasus', date={Year=1970, Month=6}}} end")
    mission.execute(TEXT_HELPER)
    mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
    hook.execute(f"HANDLER.onMissionLoadEnd(); TYPE = '{aircraft}'; frames(3)")
    return hook, mission

def msgs(mission): return list(mission.eval("MSG").values())
def logs(hook, s): return [l for l in hook.eval("LOG").values() if s in l]
def radio_calls(hook): return list((hook.eval("RADIO_CALLS") or {}).values()) if hook.eval("RADIO_CALLS") else []
def freq(hook, set_): return hook.eval(f"RADIO_STUB and RADIO_STUB.FREQ['{set_}']")
