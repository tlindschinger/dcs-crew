# Offline test for R1155 tuning (MosquitoCrew v0.10 / Navigator v3.1).
# v1.02: menu labels of Navigator v3.22 (15 characters max), Enter R1155 sets the box back to R1155.
# Stand-ins only, not DCS: a simulated R1155 (device 27 get_frequency, device 25
# band switch 3065 / coarse 3074 / fine 3071, writes ignored unless the player
# is in the navigator's seat via LoSetCommand(1602, 2)), a terrain Radio.lua in
# the real DCS format, and the mission harness from crew_load_test.py.
import os, re, shutil, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check
MOD = os.path.join(HERE, "..", "..", "mod", "Scripts")

# Simulated R1155. Each band: frequency falls as the knob position rises
# (positive turn = lower frequency, as Edward measured), non-linear scale.
SIM = r'''
SIM = { seat = 1, band = 0, pos = {0.30, 0.50, 0.50, 0.50, 0.50}, pendingBand = nil, bandAt = 0,
        writes = 0, ignored = 0, sign = 1, seatLog = {} }
local BANDS = { {7.5e6, 18.5e6}, {3.0e6, 7.5e6}, {600e3, 1500e3}, {200e3, 500e3}, {75e3, 200e3} }
local function idx() return math.floor(SIM.band * 10 + 0.5) + 1 end
function SIM.freq()
  local b = BANDS[idx()]; local p = SIM.pos[idx()]
  local c = p ^ 1.7                       -- non-linear dial
  return math.floor(b[2] - (b[2] - b[1]) * c + 0.5)
end
local function now() return DCS.getModelTime() end
Export = Export or {}
Export.LoSetCommand = function(c, v) if c == 1602 then SIM.seat = v; SIM.seatLog[#SIM.seatLog+1] = v end end
local r1155 = { get_frequency = function(self)
  if SIM.pendingBand and now() >= SIM.bandAt then SIM.band = SIM.pendingBand; SIM.pendingBand = nil end
  return SIM.freq() end }
local panel = { performClickableAction = function(self, cmd, v)
  if SIM.seat ~= 2 then SIM.ignored = SIM.ignored + 1; return end
  SIM.writes = SIM.writes + 1
  if cmd == 3065 then SIM.pendingBand = v; SIM.bandAt = now() + 0.2
  elseif cmd == 3074 or cmd == 3071 then
    local k = idx(); local scale = (cmd == 3074) and 1.0 or 0.04
    SIM.pos[k] = math.max(0, math.min(1, SIM.pos[k] + SIM.sign * v * scale))
  end end }
Export.GetDevice = function(id) if id == 27 then return r1155 elseif id == 25 then return panel end end
'''

RADIO_LUA = r'''-- stand-in for Mods\terrains\Caucasus\Radio.lua (same layout as DCS)
radio = {
	{radioId = 'airfield22_0'; role = {"ground", "tower", "approach"}; callsign = {{["common"] = {_("Kutaisi"), "Kutaisi"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 4250000.000000}; [UHF] = {MODULATIONTYPE_AM, 263000000.000000}; [VHF_HI] = {MODULATIONTYPE_AM, 134000000.000000}; [VHF_LOW] = {MODULATIONTYPE_AM, 41300000.000000}};};
	{radioId = 'airfield23_0'; role = {"ground", "tower", "approach"}; callsign = {{["common"] = {_("Senaki-Kolkhi"), "Senaki-Kolkhi"}}}; frequency = {[HF] = {MODULATIONTYPE_AM, 3850000.000000}; [VHF_HI] = {MODULATIONTYPE_AM, 132000000.000000}};};
	{radioId = 'airfield24_0'; role = {"tower"}; callsign = {{["common"] = {_("Nohf"), "Nohf"}}}; frequency = {[VHF_HI] = {MODULATIONTYPE_AM, 120000000.000000}};};
	{radioId = 'beacon_x'; frequency = {[HF] = {MODULATIONTYPE_AM, 300000}}};
}
'''

root = make_root({"bombs_away.ogg": 1.0})
inst = tempfile.mkdtemp() + "/DCS World"
os.makedirs(inst + "/Mods/terrains/Caucasus")
open(inst + "/Mods/terrains/Caucasus/Radio.lua", "w").write(RADIO_LUA)

def env(config_lua="nil"):
    hook, mission = setup(root, config_lua=config_lua)
    hook.execute(SIM)
    hook.execute("local rl = loadfile; loadfile = function(p) return rl((p:gsub('\\\\', '/'))) end")
    hook.globals().INST = inst
    hook.execute("require('lfs').currentdir = function() return INST end\n"
                 "DCS.getCurrentMission = function() return {mission={theatre='Caucasus', date={Year=1944, Month=6}}} end")
    mission.execute(TEXT_HELPER)
    mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
    hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3)")
    return hook, mission

def msgs(mission): return list(mission.eval("MSG").values())
def logs(hook, s): return [l for l in hook.eval("LOG").values() if s in l]

print("== 1. Typed frequencies")
hook, mission = env()
R = hook.eval("nil")
parse = hook.eval("function(t) return 1 end")
hook.execute("function P(t) local m = dofile(WD .. 'Mods/Services/DCSCrew/Aircraft/Mosquito/Radio/R1155.lua')({log=function() end, config={}, now=function() return 0 end}); return m.parse(t) end")
cases = {"4250": 4250000, "4.25": 4250000, "4,25 mc": 4250000, "4250kc": 4250000, "400": 400000,
         "9.255": 9255000, "140 kc/s": 140000, "18": 18000000, "0.4mc": 400000}
for t, want in cases.items():
    got = hook.eval(f"P({t!r})")
    got = got[0] if isinstance(got, tuple) else got
    check(f"'{t}' -> {want} Hz", got == want)
for t in ["30", "abc", "25 mc", "550 kc", "", "4250 xx"]:
    r = hook.eval(f"P({t!r})"); r = r if isinstance(r, tuple) else (r, None)
    check(f"'{t}' rejected ({r[1]})", r[0] is None and r[1])

print("== 2. Window box: type 4250, Enter -> band switch + coarse/fine, back in pilot seat")
hook.execute("WINDOW.hot['Ctrl+Shift+n'](); frames(0.5)")
check("R1155 row in the window", hook.eval("WINDOW.MenuBox.EditFreq ~= nil and WINDOW.MenuBox.BtnTune.text == 'Tune'"))
hook.execute("WINDOW.MenuBox.EditFreq:setFocused(true)")
check("box locks the keyboard while typing", hook.eval("LOCKED") == True)
hook.execute("WINDOW.MenuBox.EditFreq:setText('4250'); WINDOW.MenuBox.EditFreq.keycb(WINDOW.MenuBox.EditFreq, 'return'); frames(8)")
f = hook.eval("SIM.freq()")
print("    now", f, "Hz; band", hook.eval("SIM.band"), "writes", hook.eval("SIM.writes"), "seats", list(hook.eval("SIM.seatLog").values()))
check("tuned within 2 kc/s of 4.250 Mc/s", abs(f - 4250000) < 2000)
check("band switched to 7.5-3.0 (0.1)", abs(hook.eval("SIM.band") - 0.1) < 1e-9)
check("navigator seat, then pilot seat again", list(hook.eval("SIM.seatLog").values()) == [2, 1] and hook.eval("SIM.seat") == 1)
check("keyboard unlocked after Enter", hook.eval("LOCKED") == False)
check("on-screen 'tuned' message", any("R1155 tuned to 4.2" in m for m in msgs(mission)))
print("    ", logs(hook, "R1155: on")[-1:])
print("    window:", hook.eval("WINDOW.MenuBox.RadioInfo.text"))
check("window shows the frequency", "4.2" in hook.eval("WINDOW.MenuBox.RadioInfo.text"))

print("== 3. Every band, from wherever the dial was")
for hz in [9255000, 400000, 140000, 1200000, 3011000, 18000000, 7400000, 76000]:
    hook.execute(f"SIM.seatLog = {{}}; MODR = nil")
    mission.execute(f"sendText('radio\\1tune|{hz}|test')")
    hook.execute("frames(10)")
    f = hook.eval("SIM.freq()")
    steps = [l for l in logs(hook, "R1155: on")][-1:]
    check(f"{hz} Hz -> {f} Hz {steps}", abs(f - hz) < 2000 and hook.eval("SIM.seat") == 1)

print("== 4. Knob turning the other way round (sign learnt)")
hook.execute("SIM.sign = -1")
mission.execute("sendText('radio\\1tune|5500000|x')"); hook.execute("frames(10)")
check("converges with reversed knob (%d Hz)" % hook.eval("SIM.freq()"), abs(hook.eval("SIM.freq()") - 5500000) < 2000)
hook.execute("SIM.sign = 1")

print("== 5. Out of band, and seat switch off while in the pilot seat")
mission.execute("MSG = {}; sendText('radio\\1tune|25000000|x')"); hook.execute("frames(1)")
check("25 Mc/s refused on screen", any("outside" in m for m in msgs(mission)))
hook2, mission2 = env("{config={r1155SeatSwitch=false}}")
mission2.execute("sendText('radio\\1tune|4250000|x')"); hook2.execute("frames(15)")
check("no seat change", list(hook2.eval("SIM.seatLog").values()) == [])
check("writes ignored from the pilot seat (%d)" % hook2.eval("SIM.ignored"), hook2.eval("SIM.ignored") > 0 and hook2.eval("SIM.writes") == 0)
check("gives up with a clear message", any("couldn't tune" in m for m in msgs(mission2)))
check("not stuck busy", not any("Tuning to" in hook2.eval("WINDOW.MenuBox.RadioInfo.text") for _ in [0]))

print("== 6. Navigator menus (F10 Radio + Divert) -> divert airfield HF")
mission.execute("""
local function ab(id, name, x, z) return {getID=function() return id end, getName=function() return name end,
  getDesc=function() return {category=0} end, getRunways=function() return {{length=2400}} end,
  getPoint=function() return {x=x, y=0, z=z} end} end
coalition.getAirbases = function() return {ab(22, 'Kutaisi', 20000, 0), ab(23, 'Senaki-Kolkhi', 40000, 0), ab(24, 'Nohf', 60000, 0)} end
MSG = {}""")
nav = mission.eval("find(nil, 'Navigator')").id
radio = mission.eval(f"find({nav}, 'Radio')")
check("Navigator > Radio menu", radio is not None)
items = [c.name for c in mission.eval(f"children({radio.id})").values()]
print("    Radio:", items)
check("Radio items", items == ["Enter R1155", "R1155 to Divert", "R1155 to DF Mark", "Say R1155", "Enter T1154", "T1154 to R1155", "T1154 to Divert", "Say T1154"])
div = mission.eval(f"find({nav}, 'Nearest')").id
dtune = mission.eval(f"find({div}, 'Tune Radios')").id
check("Nearest > Tune R1155 > Tune DF Beacon / Tune ATC Freq", [c.name for c in mission.eval(f"children({dtune})").values()] == ["R1155 to Beacon", "R1155 to ATC", "T1154 to ATC", "Both to ATC"])
mission.execute(f"find({radio.id}, 'R1155 to Divert').cmd()")
check("no divert yet -> told to select one", any("No divert airfield selected" in m for m in msgs(mission)))
# pick Kutaisi from Nearest > Select Airfield (refresh first so our airbases are listed)
sel = mission.eval(f"find({div}, 'Airfields')").id
mission.execute(f"find({sel}, 'Refresh List').cmd()")
kids = [c.name for c in mission.eval(f"children({sel})").values()]; print("    airfields:", kids)
kut = [c for c in mission.eval(f"children({sel})").values() if c.name.startswith("Kutaisi")][0]
mission.execute(f"children({sel})[{[c.name for c in mission.eval(f'children({sel})').values()].index(kut.name) + 1}].cmd()")
mission.execute(f"MSG = {{}}; find({dtune}, 'R1155 to ATC').cmd()")
hook.execute("frames(12)")
m = msgs(mission); print("    messages:", m)
check("Kutaisi HF + VHF shown", any("Kutaisi HF 4.250 Mc/s" in x and "VHF 134.000" in x for x in m))
check("tuned to Kutaisi HF", abs(hook.eval("SIM.freq()") - 4250000) < 2000 and any("tuned to 4.2" in x and "Kutaisi" in x for x in m))
check("Radio.lua read from the DCS folder", logs(hook, "airfield frequency sets read from"))
# Say R1155 frequency
mission.execute(f"MSG = {{}}; find({radio.id}, 'Say R1155').cmd()"); hook.execute("frames(1)")
check("Say R1155 frequency", any("R1155 is on 4.2" in x for x in msgs(mission)))
# Enter R1155 frequency: window opens with box focused
hook.execute("WINDOW.Box.BtnClose:click()")
mission.execute(f"MSG = {{}}; find({radio.id}, 'Enter R1155').cmd()"); hook.execute("frames(1)")
check("window opened with the R1155 box focused", hook.eval("WINDOW.Box.visible") and hook.eval("WINDOW.MenuBox.EditFreq.focused") == True and hook.eval("LOCKED") == True)
check("Navigator tells you to type it", any("type the R1155 frequency" in x for x in msgs(mission)))
# v1.02 (item 8): Enter T1154 switches the box to the T1154, Enter R1155 switches it back
sel_txt = lambda: hook.eval("WINDOW.MenuBox.BtnRadioSel.text")
check("box selector shows R1155", sel_txt() == "R1155")
hook.execute("WINDOW.Box.BtnClose:click()")
mission.execute(f"MSG = {{}}; find({radio.id}, 'Enter T1154').cmd()"); hook.execute("frames(1)")
check("Enter T1154: box selector T1154", sel_txt() == "T1154")
hook.execute("WINDOW.Box.BtnClose:click()")
mission.execute(f"MSG = {{}}; find({radio.id}, 'Enter R1155').cmd()"); hook.execute("frames(1)")
check("Enter R1155 after T1154: box selector back to R1155, box focused", sel_txt() == "R1155"
      and hook.eval("WINDOW.MenuBox.EditFreq.focused") == True)
# airfield without HF
mission.execute(f"children({sel})[4].cmd(); MSG = {{}}; find({dtune}, 'R1155 to ATC').cmd()"); hook.execute("frames(2)")
print("    ", msgs(mission))
check("airfield without HF: says so, VHF given", any("Nohf has no HF frequency (VHF 120.000)" in x for x in msgs(mission)))

print("== 7. Without the mod")
m3 = L.LuaRuntime(); m3.execute(HARNESS); m3.execute(open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read()); m3.execute("runUntil(3)")
n3 = m3.eval("find(nil, 'Navigator')").id; r3 = m3.eval(f"find({n3}, 'Radio')").id
m3.execute(f"find({r3}, 'Enter R1155').cmd()")
check("needs-the-mod message", any("needs the MosquitoCrew mod" in x for x in m3.eval("MSG").values()))

print("== 8. Missing Radio.lua")
shutil.move(inst + "/Mods/terrains/Caucasus", inst + "/Mods/terrains/Hidden")
hook.execute("HANDLER.onMissionLoadEnd(); frames(3)")
# v1.02: the Navigator is already running -> no RESCAN at load (it keeps the divert selection)
check("v1.02: no RESCAN at load (flag 7715 still 0)", (mission.eval("trigger.misc.getUserFlag('7715')") or 0) == 0)
mission.execute(f"MSG = {{}}; find({dtune}, 'R1155 to ATC').cmd()"); hook.execute("frames(2)")
print("    ", msgs(mission))
check("clear message, no crash", any("no radio frequencies found" in x for x in msgs(mission)))
print("== 9. v1.29: spoken read-back once the R1155 is on frequency")
_snd = root + "/Mods/Services/DCSCrew/Common/Sounds/"
for _n in ["r1155_tuned_to", "radio_tuned_to", "decimal", "kilohertz"] + [f"d_{i}" for i in range(10)]:
    open(_snd + _n + ".ogg", "w").write("x common")
def heard(hook): return [p.name for p in hook.eval("PLAYED").values()]
hook, mission = env()
hook.execute("PLAYED = {}")
mission.execute("sendText('radio\\1tune|395000|NDB KT')"); hook.execute("frames(0.5)")
check("nothing spoken while the knobs turn", heard(hook) == [])
hook.execute("frames(20)")
check("tuned to 395 kc/s", abs(hook.eval("SIM.freq()") - 395000) < 2000 and any("R1155 tuned to 395.0 Kc/s - NDB KT" in m for m in msgs(mission)))
check("one read-back: r1155_tuned_to 3 9 5 kilohertz", heard(hook) == ["r1155_tuned_to.ogg", "d_3.ogg", "d_9.ogg", "d_5.ogg", "kilohertz.ogg"])
print("    ", heard(hook))
hook.execute("PLAYED = {}")
mission.execute("sendText('radio\\1tune|4250000|x')"); hook.execute("frames(25)")
check("4.25 Mc/s: r1155_tuned_to 4 decimal 2 5", heard(hook) == ["r1155_tuned_to.ogg", "d_4.ogg", "decimal.ogg", "d_2.ogg", "d_5.ogg"])
hook.execute("PLAYED = {}; SIM.pos[2] = 0.7; frames(5)")
check("pilot's own knob turn: no read-back", heard(hook) == [])
hook2, mission2 = env("{config={r1155SeatSwitch=false}}")
hook2.execute("PLAYED = {}")
mission2.execute("sendText('radio\\1tune|4250000|x')"); hook2.execute("frames(20)")
check("tuning failed: no read-back", any("couldn't tune" in m for m in msgs(mission2)) and heard(hook2) == [])

print("ALL PASS" if ok_all else "SOME FAILED")
