# Offline test for T1154 tuning (MosquitoCrew v0.21; v0.22 reading lag, section 14; v0.26 timed warm-up, section 18;
# v0.27 radio_warming_up.ogg once per warm-up, sections 0, 17, 18).
# v0.21: power units (device 28, 3001 / 3003, args 305 / 306; no reading unless
# both are ON) and master switch S5 (3049, arg 218: STD-BI 0.1, TUNE 0.2, R/T 0.5).
# Stand-ins only, not DCS: a simulated T1154 (device 26 get_frequency; device 25
# range direct select 3040 = 0.0 / 0.1 / 0.2 for ranges 1 / 2 / 3 as in the
# Mosquito's default.lua, read back on device 0 argument 215; master oscillator
# preset knobs C2 3019 / C4 3022 / C17 3031 (0.0 = FREE, args 212 / 211 / 210)
# that lock their condenser when not on FREE; condensers 3002 / 3005 / 3014 with
# a non-linear dial; writes ignored unless in the navigator's seat), the R1155
# stand-in from radio_test.py, a terrain Radio.lua, and the mission harness
# from crew_load_test.py.
import os, tempfile, lupa.lua51 as L

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/crew_load_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index("LENGTHS = ")])          # make_root, setup, TEXT_HELPER, check
RT = open(HERE + "/radio_test.py", encoding="utf-8").read()
SIM_R = RT[RT.index("SIM = r'''") + 10: RT.index("'''", RT.index("SIM = r'''") + 10)]
RADIO_LUA = RT[RT.index("RADIO_LUA = r'''") + 16: RT.index("'''", RT.index("RADIO_LUA = r'''") + 16)]

SIM_T = r'''
-- presets start locked (not FREE) on every range: the mod must free them
TX = { range = 1, pos = {0.5, 0.5, 0.5}, preset = {0.3, 0.2, 0.5}, pending = nil, at = 0,
       sign = 1, stuck = false, power = true, writes = 0, ignored = 0, rangeClicks = {}, freeClicks = {},
       order = {}, lt = 0, ht = 0, mode = 0, ignorePower = false, ignoreMode = false, noArgs = false, ignoreRange = false, ignoreFree = false, lockedTurns = 0, oldRange = 0, minStep = 0,
       latched = {false, false, false}, latchReleases = 0, latchedTurns = 0 }   -- v0.24 click-stop lock
-- dial ends a bit past the marked range, frequency falls as the condenser turns
-- {low Hz, high Hz, condenser cmd, FREE cmd, preset arg}
local TR = { {5.4e6, 10.2e6, 3002, 3019, 212}, {2.95e6, 5.6e6, 3005, 3022, 211}, {195e3, 510e3, 3014, 3031, 210} }
local function settle() if TX.pending and DCS.getModelTime() >= TX.at then TX.range = TX.pending; TX.pending = nil end end
function TX.freq()
  local r = TR[TX.range]; local p = TX.pos[TX.range]
  return math.floor(r[2] - (r[2] - r[1]) * p ^ 1.5 + 0.5)
end
local tx = { get_frequency = function(self)
  settle()
  if not TX.power or TX.lt ~= 1 or TX.ht ~= 1 then return 0 end
  return TX.freq() end }
local cockpit = { get_argument_value = function(self, n)
  settle()
  if n == 215 then return (TX.range - 1) * 0.1 end
  if n == 305 then return TX.lt elseif n == 306 then return TX.ht elseif n == 218 then return TX.mode end
  for i, r in ipairs(TR) do if r[5] == n then return TX.preset[i] end end
  if n == 358 then return TX.pos[1] elseif n == 359 then return TX.pos[2] elseif n == 362 then return TX.pos[3] end
  return 0 end }
local rxPanel = Export.GetDevice(25)
local rxDev = Export.GetDevice(27)
local panel = { performClickableAction = function(self, cmd, v)
  if cmd == 3065 or cmd == 3074 or cmd == 3071 then return rxPanel:performClickableAction(cmd, v) end
  if SIM.seat ~= 2 then TX.ignored = TX.ignored + 1; return end
  TX.writes = TX.writes + 1
  if cmd == 3049 then
    TX.order[#TX.order + 1] = string.format('S%.1f', v)
    if not TX.ignoreMode then TX.mode = v end
    return
  end
  if cmd == 3038 then TX.oldRange = TX.oldRange + 1; return end   -- mouse command: the mod shouldn't use it
  if cmd == 3040 then
    TX.rangeClicks[#TX.rangeClicks + 1] = v; TX.order[#TX.order + 1] = 'R'
    if not TX.ignoreRange then TX.pending = math.floor(v * 10 + 0.5) + 1; TX.at = DCS.getModelTime() + 0.3 end
    return
  end
  for i, r in ipairs(TR) do
    if r[4] == cmd then
      TX.freeClicks[#TX.freeClicks + 1] = cmd; TX.order[#TX.order + 1] = 'F' .. i
      if not TX.ignoreFree then
        -- v0.24: a latched condenser lets go only when its knob comes back to FREE from a preset
        if TX.latched[i] and TX.preset[i] ~= 0 and v == 0 then
          TX.latchReleases = TX.latchReleases + 1
          if TX.latchReleases >= (TX.latchNeeds or 1) and not TX.latchForever then TX.latched[i] = false end
        end
        TX.preset[i] = v
      end
      return
    end
    if r[3] == cmd then
      TX.order[#TX.order + 1] = 'T' .. i
      if i == TX.range and not TX.stuck and math.abs(v) >= TX.minStep then
        if TX.latched[i] then TX.latchedTurns = TX.latchedTurns + 1
        elseif TX.preset[i] ~= 0 then TX.lockedTurns = TX.lockedTurns + 1
        else TX.pos[i] = math.max(0, math.min(1, TX.pos[i] + TX.sign * v * 0.5)) end
      end
      return
    end
  end end }
local power = { performClickableAction = function(self, cmd, v)
  if SIM.seat ~= 2 then TX.ignored = TX.ignored + 1; return end
  TX.writes = TX.writes + 1
  if cmd == 3001 then TX.order[#TX.order + 1] = 'L'; if not TX.ignorePower then TX.lt = v end
  elseif cmd == 3003 then TX.order[#TX.order + 1] = 'H'; if not TX.ignorePower then TX.ht = v end end end }
local exportGetDevice = Export.GetDevice
Export.GetDevice = function(id)
  if id == 27 then return rxDev elseif id == 25 then return panel elseif id == 26 then return tx elseif id == 28 then return power
  elseif id == 0 then if TX.noArgs then return nil end return cockpit end end
'''

root = make_root({"bombs_away.ogg": 1.0, "radio_warming_up.ogg": 2.7})   # v0.27: the warm-up clip (stand-in)
inst = tempfile.mkdtemp() + "/DCS World"
os.makedirs(inst + "/Mods/terrains/Caucasus")
open(inst + "/Mods/terrains/Caucasus/Radio.lua", "w").write(RADIO_LUA)

def env(config_lua="nil"):
    hook, mission = setup(root, config_lua=config_lua)
    hook.execute(SIM_R); hook.execute(SIM_T)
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
def txf(hook): return hook.eval("TX.freq()")

hook, mission = env("{config={t1154WarmUpS=0}}")   # v0.26: sections 1-17 without the timed warm-up (section 18)
check("T1154 module loaded", logs(hook, "T1154 tuning loaded"))
WU = "radio_warming_up.ogg"
def wu(hook): return [p for p in hook.eval("PLAYED").values() if p.name == WU]

print("== 0. v0.27: radio_warming_up.ogg in the mod (Aircraft/Mosquito/Sounds, vol copies), named in T1154.lua and the profile")
TSRC = open(os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "Mosquito", "Radio", "T1154.lua"), encoding="utf-8").read()
PSRC = open(os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "Mosquito", "profile.lua"), encoding="utf-8").read()
SND = os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew", "Aircraft", "Mosquito", "Sounds")
check("v0.27: radio_warming_up.ogg and vol80/60/40/20 copies, all real Ogg",
      all(open(os.path.join(SND, d, WU), "rb").read(4) == b"OggS" for d in ("", "vol80", "vol60", "vol40", "vol20")))
check("v0.27: T1154.lua names it once, through ctx.voice; both warm-up texts call warmVoice",
      TSRC.count(WU) == 2 and 'pcall(ctx.voice, "radio_warming_up.ogg")' in TSRC
      and 'warmVoice(t)\n                say("Navigator: the T1154 is warming up - ready in' in TSRC
      and 'warmVoice(t)\n                    say("Navigator: the T1154 is still warming up' in TSRC)
check("v1.17: the profile gives the T1154 a voice (C.soundExists / C.enqueue, 'not in Sounds - text only')",
      'mlog("T1154: " .. file .. " not in Sounds - text only")' in PSRC)
check("v0.27: no emojis / non-ASCII characters in T1154.lua", all(ord(c) < 128 for c in TSRC))

print("== 1. Every range by text key: range, check, FREE, then tune")
for hz, rng in [(4250000, 2), (9255000, 1), (444000, 3), (300000, 3), (5500000, None), (3011000, 2), (7710000, 1), (6872000, 1)]:
    hook.execute("SIM.seatLog = {}; TX.order = {}; TX.rangeClicks = {}")
    mission.execute(f"MSG = {{}}; sendText('radio\\1ttune|{hz}|test')"); hook.execute("frames(48)")
    f = txf(hook); tol = 1000 if hz > 1e6 else 500
    last = logs(hook, "T1154: on")[-1:]
    r = hook.eval("TX.range")
    full = list(hook.eval("TX.order").values())
    order = [o for o in full if o[0] in "RFT"]
    tunes = [o for o in order if o.startswith("T")]
    check(f"{hz} Hz -> {f} Hz {last}", abs(f - hz) < tol and (rng is None or r == rng)
          and list(hook.eval("SIM.seatLog").values()) == [2, 1] and any("T1154 tuned to" in m for m in msgs(mission)))
    check(f"  order R, F{r}, then only T{r} ({order[:3]}...)", order[0] == "R" and order[1] == f"F{r}"
          and tunes and all(o == f"T{r}" for o in tunes) and "R" not in order[1:])
    check(f"  L, H, STD-BI, TUNE first, R/T last ({full[:4]} ... {full[-1]})", full[:4] == ["L", "H", "S0.1", "S0.2"]
          and full[-1] == "S0.5" and full.count("S0.5") == 1)
    check(f"  range switch value {[0.0, 0.1, 0.2][r - 1]}", list(hook.eval("TX.rangeClicks").values()) == [[0.0, 0.1, 0.2][r - 1]])
check("presets all FREE now", list(hook.eval("TX.preset").values()) == [0, 0, 0])
check("no turns while a preset was locked", hook.eval("TX.lockedTurns") == 0)
check("old mouse range command 3038 not used", hook.eval("TX.oldRange") == 0)
check("R1155 untouched", hook.eval("SIM.writes") == 0)

print("== 2. Reversed condenser")
hook.execute("TX.sign = -1")
mission.execute("sendText('radio\\1ttune|4800000|x')"); hook.execute("frames(48)")
check("converges reversed (%d Hz)" % txf(hook), abs(txf(hook) - 4800000) < 1000)
hook.execute("TX.sign = 1")

print("== 3. Out of range, typed rejects")
mission.execute("MSG = {}; sendText('radio\\1ttune|1200000|x')"); hook.execute("frames(1)")
check("1.2 Mc/s refused", any("outside" in m for m in msgs(mission)))

print("== 4. Window: selector cycles, typed box tunes the T1154, then Both")
hook.execute("WINDOW.hot['Ctrl+Shift+n'](); frames(0.5)")
check("selector button shows R1155", hook.eval("WINDOW.MenuBox.BtnRadioSel.text") == "R1155")
hook.execute("WINDOW.MenuBox.BtnRadioSel:click(); frames(0.2)")
check("selector -> T1154", hook.eval("WINDOW.MenuBox.BtnRadioSel.text") == "T1154")
rx0 = hook.eval("SIM.freq()")
hook.execute("WINDOW.MenuBox.EditFreq:setFocused(true); WINDOW.MenuBox.EditFreq:setText('3.5'); WINDOW.MenuBox.EditFreq.keycb(WINDOW.MenuBox.EditFreq, 'return'); frames(48)")
check("box tuned the T1154 to 3.5 Mc/s (%d)" % txf(hook), abs(txf(hook) - 3500000) < 1000 and hook.eval("SIM.freq()") == rx0)
info = hook.eval("WINDOW.MenuBox.RadioInfo.text"); print("    window:", info)
check("window shows R and T", info.startswith("R ") and "T 3.50" in info and len(info) <= 34)
hook.execute("WINDOW.MenuBox.EditFreq:setText('1200'); WINDOW.MenuBox.EditFreq.keycb(WINDOW.MenuBox.EditFreq, 'return'); frames(1)")
check("1200 kc/s rejected in T1154 mode", "outside the T1154" in hook.eval("WINDOW.NavText.text") and abs(txf(hook) - 3500000) < 1000)
hook.execute("WINDOW.MenuBox.BtnRadioSel:click(); frames(0.2)")
check("selector -> Both", hook.eval("WINDOW.MenuBox.BtnRadioSel.text") == "Both")
hook.execute("SIM.seatLog = {}; WINDOW.MenuBox.EditFreq:setText('5200'); WINDOW.MenuBox.EditFreq.keycb(WINDOW.MenuBox.EditFreq, 'return'); frames(80)")
check("both on 5.2 Mc/s (R %d, T %d)" % (hook.eval("SIM.freq()"), txf(hook)),
      abs(hook.eval("SIM.freq()") - 5200000) < 2000 and abs(txf(hook) - 5200000) < 1000)
print("    seats:", list(hook.eval("SIM.seatLog").values()))
check("ends in the pilot seat", hook.eval("SIM.seat") == 1)
hook.execute("WINDOW.MenuBox.BtnRadioSel:click(); frames(0.2)")
check("selector back to R1155", hook.eval("WINDOW.MenuBox.BtnRadioSel.text") == "R1155")

print("== 5. Navigator menus")
mission.execute("""
local function ab(id, name, x, z) return {getID=function() return id end, getName=function() return name end,
  getDesc=function() return {category=0} end, getRunways=function() return {{length=2400}} end,
  getPoint=function() return {x=x, y=0, z=z} end} end
coalition.getAirbases = function() return {ab(22, 'Kutaisi', 20000, 0), ab(23, 'Senaki-Kolkhi', 40000, 0), ab(24, 'Nohf', 60000, 0)} end
MSG = {}""")
nav = mission.eval("find(nil, 'Navigator')").id
radio = mission.eval(f"find({nav}, 'Radio')").id
items = [c.name for c in mission.eval(f"children({radio})").values()]
check("Radio menu has the T1154 items", items[4:] == ["Enter T1154", "T1154 to R1155", "T1154 to Divert", "Say T1154"])
div = mission.eval(f"find({nav}, 'Nearest')").id
dtune = mission.eval(f"find({div}, 'Tune Radios')").id
sel = mission.eval(f"find({div}, 'Airfields')").id
mission.execute(f"find({sel}, 'Refresh List').cmd()")
names = [c.name for c in mission.eval(f"children({sel})").values()]
mission.execute(f"children({sel})[{[i for i, n in enumerate(names) if n.startswith('Senaki')][0] + 1}].cmd()")
mission.execute(f"MSG = {{}}; find({dtune}, 'T1154 to ATC').cmd()"); hook.execute("frames(48)"); print("    ", msgs(mission), logs(hook, "T1154")[-3:])
check("T1154 to Senaki HF 3.85 (%d)" % txf(hook), abs(txf(hook) - 3850000) < 1000 and any("Senaki" in m and "T1154 tuned" in m for m in msgs(mission)))
mission.execute(f"children({sel})[{[i for i, n in enumerate(names) if n.startswith('Kutaisi')][0] + 1}].cmd()")
mission.execute(f"MSG = {{}}; find({dtune}, 'Both to ATC').cmd()"); hook.execute("frames(80)")
check("both to Kutaisi 4.25 (R %d, T %d)" % (hook.eval("SIM.freq()"), txf(hook)),
      abs(hook.eval("SIM.freq()") - 4250000) < 2000 and abs(txf(hook) - 4250000) < 1000)
mission.execute("MSG = {}; sendText('radio\\1tune|6100000|x')"); hook.execute("frames(40)")
mission.execute(f"MSG = {{}}; find({radio}, 'T1154 to R1155').cmd()"); hook.execute("frames(48)")
check("netted to R1155 (R %d, T %d)" % (hook.eval("SIM.freq()"), txf(hook)), abs(txf(hook) - hook.eval("SIM.freq()")) < 1000)
mission.execute("MSG = {}; sendText('radio\\1tune|7000000|x')"); hook.execute("frames(0.6)")
check("R1155 still tuning", hook.eval("WINDOW.MenuBox.RadioInfo.text").startswith("Tuning"))
mission.execute(f"find({radio}, 'T1154 to R1155').cmd()"); hook.execute("frames(80)")
print("    R", hook.eval("SIM.freq()"), [l for l in hook.eval("LOG").values()][-8:])
check("net while the R1155 is still tuning waits for it (T %d)" % txf(hook), abs(txf(hook) - 7000000) < 3000)
mission.execute(f"MSG = {{}}; find({radio}, 'Say T1154').cmd()"); hook.execute("frames(1)")
print("    ", msgs(mission), logs(hook, "T1154")[-4:]); check("Say T1154", any("T1154 is on 7.0" in m for m in msgs(mission)))
mission.execute(f"MSG = {{}}; find({radio}, 'Enter T1154').cmd()"); hook.execute("frames(1)")
check("Enter T1154 opens window on T1154", hook.eval("WINDOW.MenuBox.BtnRadioSel.text") == "T1154" and hook.eval("WINDOW.MenuBox.EditFreq.focused") == True)
mission.execute("MSG = {}; sendText('radio\\1tune|1200000|x')"); hook.execute("frames(40)")
mission.execute(f"MSG = {{}}; find({radio}, 'T1154 to R1155').cmd()"); hook.execute("frames(1)")
check("net with R1155 outside T1154 ranges refused", any("outside the T1154" in m for m in msgs(mission)))

print("== 6. Stuck dial, no power, pilot-seat only")
hook.execute("TX.stuck = true")
mission.execute("MSG = {}; sendText('radio\\1ttune|9000000|x')"); hook.execute("frames(60)")
m = msgs(mission); print("    ", m[-1:])
check("stuck dial: clear message, back in pilot seat", any("stopped moving" in x for x in m) and hook.eval("SIM.seat") == 1)
hook.execute("TX.stuck = false; TX.power = false")
mission.execute("MSG = {}; sendText('radio\\1ttune|9000000|x')"); hook.execute("frames(20)")
check("no power on the bus: says so after switching on", any("no frequency after switching on" in x for x in msgs(mission)))
hook.execute("TX.power = true")

print("== 7. Locked preset, positions not readable (frequency check only)")
hook.execute("TX.preset = {0.4, 0.4, 0.4}; TX.noArgs = true")
mission.execute("MSG = {}; sendText('radio\\1ttune|3600000|x')"); hook.execute("frames(48)")
check("tuned to 3.6 Mc/s with no argument readback (%d)" % txf(hook), abs(txf(hook) - 3600000) < 1000 and hook.eval("TX.preset[2]") == 0)
check("log says frequency check only", logs(hook, "checked from the frequency only") and logs(hook, "FREE assumed"))
hook.execute("TX.noArgs = false")

print("== 8. Range switch ignored: retried once, then a clear failure")
hook.execute("TX.ignoreRange = true; TX.rangeClicks = {}; TX.order = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|9000000|x')"); hook.execute("frames(20)")
m = msgs(mission); print("    ", m[-1:])
check("range: two tries, no knob touched, says so, pilot seat", len(list(hook.eval("TX.rangeClicks").values())) == 2
      and all(o == "R" for o in hook.eval("TX.order").values() if o[0] in "RFT")
      and any("didn't select Range 1" in x for x in m) and hook.eval("SIM.seat") == 1)
hook.execute("TX.ignoreRange = false")

print("== 9. FREE ignored: retried once, then a clear failure (no tuning on a locked dial)")
hook.execute("TX.ignoreFree = true; TX.preset = {0.3, 0.3, 0.3}; TX.order = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|450000|x')"); hook.execute("frames(20)")
m = msgs(mission); print("    ", m[-1:])
order = [o for o in hook.eval("TX.order").values() if o[0] in "RFT"]
check("FREE: R, F3 (off FREE), F3, F3, no turns, says so", order == ["R", "F3", "F3", "F3"] and any("C17 preset knob didn't go to FREE" in x for x in m))
hook.execute("TX.ignoreFree = false")

print("== 11. Set switched off, S5 on R/T: power, STD-BI, TUNE, tune, R/T")
hook.execute("TX.lt = 0; TX.ht = 0; TX.mode = 0.5; TX.order = {}; LOG = {}")
check("switched off: no reading", hook.eval("Export.GetDevice(26):get_frequency()") == 0)
mission.execute("MSG = {}; sendText('radio\\1ttune|5900000|x')"); hook.execute("frames(60)")
full = list(hook.eval("TX.order").values()); m = msgs(mission); print("    ", full[:6], "...", full[-1], m[-1:])
check("switched on, tuned, back on R/T (%d)" % txf(hook), hook.eval("TX.lt") == 1 and hook.eval("TX.ht") == 1
      and abs(hook.eval("TX.mode") - 0.5) < 1e-6 and abs(txf(hook) - 5900000) < 1000 and full[:5] == ["L", "H", "S0.1", "S0.2", "R"])
check("success message says R/T", any("T1154 tuned to 5.900 Mc/s, R/T" in x for x in m))
times = {l.split(": ")[1].split(" (")[0]: i for i, l in enumerate(hook.eval("LOG").values()) if "(device" in l}
check("STD-BI logged before TUNE", "S5 STD-BI" in times and "S5 TUNE" in times and times["S5 STD-BI"] < times["S5 TUNE"])

print("== 12. Power switch ignored / mode switch ignored")
hook.execute("TX.lt = 0; TX.ht = 0; TX.ignorePower = true; TX.order = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4100000|x')"); hook.execute("frames(20)")
m = msgs(mission); order = list(hook.eval("TX.order").values()); print("    ", order, m[-1:])
check("L.T. switch: two tries, nothing else touched, says so", order == ["L", "L"]
      and any("L.T. power unit switch didn't move" in x for x in m) and hook.eval("SIM.seat") == 1)
hook.execute("TX.ignorePower = false; TX.ignoreMode = true; TX.mode = 0; TX.order = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4100000|x')"); hook.execute("frames(24)")
m = msgs(mission); order = list(hook.eval("TX.order").values()); print("    ", order, m[-1:])
check("S5 stuck on OFF: STD-BI tried twice, no range or tuning", order == ["L", "H", "S0.1", "S0.1"]
      and any("master switch (STD-BI) didn't move" in x for x in m))
hook.execute("TX.ignoreMode = false")
# S5 refuses R/T after a good tune: tuned, but says R/T wasn't set
hook.execute("""local p = Export.GetDevice(25); ORIG_PCA = p.performClickableAction
p.performClickableAction = function(self, cmd, v) if cmd == 3049 and v > 0.45 then TX.order[#TX.order + 1] = 'S0.5x'; return end return ORIG_PCA(self, cmd, v) end""")
mission.execute("MSG = {}; sendText('radio\\1ttune|4300000|x')"); hook.execute("frames(60)")
m = msgs(mission); print("    ", [x for x in m if "T1154" in x][-1:])
check("R/T not taken: frequency reported, R/T failure said", any("T1154 on 4.299" in x and "master switch (R/T) didn't move" in x and "set the master switch to R/T" in x for x in m)
      and abs(txf(hook) - 4300000) < 1000)
hook.execute("Export.GetDevice(25).performClickableAction = ORIG_PCA")

print("== 13. t1154PowerAndMode = false: power and S5 left alone")
hook3, mission3 = env("{config={t1154PowerAndMode=false, t1154WarmUpS=0}}")
hook3.execute("TX.lt = 1; TX.ht = 1; TX.mode = 0.3; TX.order = {}")
mission3.execute("MSG = {}; sendText('radio\\1ttune|4250000|x')"); hook3.execute("frames(48)")
order = list(hook3.eval("TX.order").values())
check("no L / H / S writes, still tuned (%d)" % hook3.eval("TX.freq()"), not any(o[0] in "LHS" for o in order)
      and abs(hook3.eval("TX.freq()") - 4250000) < 1000 and hook3.eval("TX.mode") == 0.3)
hook3.execute("TX.lt = 0")
mission3.execute("MSG = {}; sendText('radio\\1ttune|4500000|x')"); hook3.execute("frames(3)")
check("switched off and setting off: says switch it on", any("switched on" in x for x in msgs(mission3)))

print("== 14. v0.22/v0.23: the reading lags the dial (0.6 to 2.4 s)")
hook.execute("""
local dev = Export.GetDevice(26)
local orig = dev.get_frequency
TX.lag, TX.seen, TX.chgAt = 0.6, nil, nil
dev.get_frequency = function(self)
  local now = orig(self)
  if not TX.lag or TX.lag <= 0 then TX.seen = now; return now end
  if TX.seen == nil or now == 0 then TX.seen = now; return now end
  if now ~= TX.seen then
    if not TX.chgAt then TX.chgAt = DCS.getModelTime() end
    if DCS.getModelTime() - TX.chgAt >= TX.lag then TX.seen, TX.chgAt = now, nil end
  else TX.chgAt = nil end
  return TX.seen
end""")
for lag, hz in [(0.6, 4250000), (0.6, 9100000), (1.2, 3600000), (0.6, 444000), (2.0, 5000000), (2.4, 350000)]:
    hook.execute(f"TX.lag = {lag}; TX.seen = nil; LOG = {{}}")
    mission.execute(f"MSG = {{}}; sendText('radio\\1ttune|{hz}|lag')"); hook.execute("frames(240)")
    m = [x for x in msgs(mission) if "T1154" in x]
    tol = 1000 if hz > 1e6 else 500
    lagl = logs(hook, "reading lag")
    print("    ", m[-1:], lagl[:1])
    check(f"lag {lag} s: {hz} Hz tuned ({txf(hook)} Hz), no 'stopped moving'", abs(txf(hook) - hz) < tol
          and any("T1154 tuned to" in x for x in m) and not any("stopped moving" in x for x in m))
    check("  reading lag logged", bool(lagl))
hook.execute("TX.lag = 0.6; TX.seen = nil; TX.stuck = true")
mission.execute("MSG = {}; sendText('radio\\1ttune|9000000|x')"); hook.execute("frames(120)")
check("lag + really stuck dial: still gives up with the message", any("stopped moving" in x for x in msgs(mission)) and hook.eval("SIM.seat") == 1)
hook.execute("TX.stuck = false; TX.lag = 0")

print("== 15. v0.23: small turns that don't move the dial (dead zone), with a lagging reading")
for ms, hz in [(0.001, 4250000), (0.0005, 9100000), (0.002, 444000), (0.001, 3600000), (0.0003, 7000000)]:
    hook.execute(f"TX.lag = 1.0; TX.seen = nil; TX.minStep = {ms}; LOG = {{}}")
    mission.execute(f"MSG = {{}}; sendText('radio\\1ttune|{hz}|dz')"); hook.execute("frames(240)")
    m = [x for x in msgs(mission) if "T1154" in x]
    tol = 1000 if hz > 1e6 else 500
    print("    ", m[-1:])
    check(f"dead zone {ms}: {hz} Hz tuned ({txf(hook)} Hz), no 'stopped moving'", abs(txf(hook) - hz) < tol
          and any("T1154 tuned to" in x for x in m) and not any("stopped moving" in x for x in m))
hook.execute("TX.minStep = 0; TX.lag = 0")

print("== 16. v0.24: C4 dial latched by a click-stop with its knob already on FREE (Toni's log: 5.201 Mc/s, no change)")
hook.execute("TX.preset = {0, 0, 0}; TX.range = 2; TX.pos[2] = 0.14; TX.latched = {false, true, false}; TX.latchReleases = 0; TX.latchNeeds = 1; TX.latchedTurns = 0; LOG = {}; TX.order = {}")
print("     start", txf(hook), "Hz")
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|x')"); hook.execute("frames(160)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-1:])
check(f"knob off FREE and back first: unlatched, tuned 4.450 ({txf(hook)} Hz)", abs(txf(hook) - 4450000) < 1000 and any("T1154 tuned to 4.450" in x for x in m)
      and hook.eval("TX.latchedTurns") == 0)
check("  log: off FREE, dial position with each turn", logs(hook, "C4 preset knob off FREE (3022 = 0.1)") and logs(hook, ", C4 dial 0."))
order = [o for o in hook.eval("TX.order").values() if o[0] in "RFT"]
check("  order: R, F2 off, F2 FREE, then turns", order[:3] == ["R", "F2", "F2"] and order[3] == "T2")
# needs two releases: the second try while stuck frees it
hook.execute("TX.pos[2] = 0.14; TX.latched = {false, true, false}; TX.latchReleases = 0; TX.latchNeeds = 2; TX.latchedTurns = 0; LOG = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|x')"); hook.execute("frames(240)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-1:])
check(f"still latched after the first release: knob cycled again when stuck, then tuned ({txf(hook)} Hz)", abs(txf(hook) - 4450000) < 1000
      and logs(hook, "dial not moving - C4 preset knob off FREE and back again") and hook.eval("TX.latchedTurns") == 3)
# never lets go: clear message
hook.execute("TX.pos[2] = 0.14; TX.latched = {false, true, false}; TX.latchReleases = 0; TX.latchForever = true; LOG = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|x')"); hook.execute("frames(300)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-1:])
check("never lets go: gives up, says try turning it by hand, pilot seat", any("try turning it by hand" in x for x in m) and hook.eval("SIM.seat") == 1
      and hook.eval("TX.latchReleases") == 2)
hook.execute("TX.latchForever = false; TX.latched = {false, false, false}")

print("== 17. v0.25: set still warming up - dial turns, reading frozen for 95 s (Toni's log, 5.201 Mc/s)")
hook.execute("""
local dev = Export.GetDevice(26)
local orig2 = dev.get_frequency
dev.get_frequency = function(self)
  local now = orig2(self)
  if TX.warmUntil and DCS.getModelTime() < TX.warmUntil and now ~= 0 then
    TX.frozen = TX.frozen or now; return TX.frozen
  end
  TX.frozen = nil
  return now
end""")
hook.execute("TX.preset = {0, 0, 0}; TX.range = 2; TX.pos[2] = 0.05; TX.lag = 0; TX.seen = nil; TX.frozen = nil; TX.warmUntil = DCS.getModelTime() + 95; LOG = {}")
w0 = len(wu(hook))
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|Manston')"); hook.execute("frames(160)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-2:])
check(f"v0.27: 'still warming up': radio_warming_up.ogg played once over the 95 s wait ({len(wu(hook)) - w0})",
      len(wu(hook)) - w0 == 1 and "\\Aircraft\\Mosquito\\Sounds\\" in wu(hook)[-1].path)
check(f"warming up: says so once, waits, then tunes 4.450 ({txf(hook)} Hz)", abs(txf(hook) - 4450000) < 1000
      and any("T1154 tuned to 4.450" in x for x in m) and sum("still warming up" in x for x in m) == 1
      and not any("couldn't tune" in x for x in m))
check("  log: warming up detected, nudges, reading follows", logs(hook, "warming up, waiting") and logs(hook, "warming up, nudge")
      and logs(hook, "reading follows the dial after"))
check("  dial 'was' value is taken before the turn", any("(was 0.0500)" in l for l in logs(hook, "after turn 1:")))
# never warms up: gives up after WARM_MAX_S with a clear reason
hook.execute("TX.pos[2] = 0.05; TX.frozen = nil; TX.warmUntil = DCS.getModelTime() + 1000; LOG = {}")
w0 = len(wu(hook))
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|x')"); hook.execute("frames(220)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-1:])
check("never warms: gives up with 'not warmed up', pilot seat", any("not warmed up" in x for x in m) and hook.eval("SIM.seat") == 1)
check("v0.27: another tune request, the same power-on: 'still warming up' text again, the clip not again",
      sum("still warming up" in x for x in m) == 1 and len(wu(hook)) == w0)
hook.execute("TX.warmUntil = nil; TX.frozen = nil")

print("== 18. v0.26: warm-up timed from L.T./H.T. ON - says the wait, pilot's seat, no turns, then tunes")
hook, mission = env()   # default config: timed warm-up 95 s
hook.execute("""
local dev = Export.GetDevice(26)
local orig2 = dev.get_frequency
dev.get_frequency = function(self)
  local now = orig2(self)
  if TX.warmUntil and DCS.getModelTime() < TX.warmUntil and now ~= 0 then
    TX.frozen = TX.frozen or now; return TX.frozen
  end
  TX.frozen = nil
  return now
end""")
# power off, then the mod switches it on; the set stays frozen until 95 s after H.T. ON
hook.execute("TX.lt = 0; TX.ht = 0; TX.mode = 0; frames(1)")
hook.execute("""
local dev = Export.GetDevice(26)
local orig3 = dev.get_frequency
dev.get_frequency = function(self)
  if TX.ht == 1 and not TX.htAt then TX.htAt = DCS.getModelTime() end
  if TX.ht ~= 1 then TX.htAt = nil end
  if TX.htAt then TX.warmUntil = TX.htAt + 92 end
  return orig3(self)
end""")
hook.execute("TX.preset = {0, 0, 0}; TX.range = 2; TX.pos[2] = 0.05; TX.frozen = nil; TX.htAt = nil; LOG = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|Warm')"); hook.execute("frames(30)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-1:])
turns0 = sum(1 for o in hook.eval("TX.order").values() if str(o) == "T2")
check("says the wait: 'ready in about a minute and a half'", any("ready in about a minute and a half" in x for x in m))
check("v0.27: ...and plays radio_warming_up.ogg once, from Aircraft\\Mosquito\\Sounds",
      len(wu(hook)) == 1 and "\\Aircraft\\Mosquito\\Sounds\\radio_warming_up.ogg" in wu(hook)[0].path
      and not logs(hook, "radio_warming_up.ogg not in Sounds"))
check("  back in the pilot's seat while waiting", hook.eval("SIM.seat") == 1 and logs(hook, "waiting"))
# v0.27: a second tune request during the same warm-up: the text again, the clip not
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|Warm')"); hook.execute("frames(10)")
m = [x for x in msgs(mission) if "T1154" in x]
check("v0.27: second tune request in the same warm-up: 'warming up - ready in' again, no second clip",
      any("is warming up - ready in" in x for x in m) and len(wu(hook)) == 1)
hook.execute("frames(40)")
turns1 = sum(1 for o in hook.eval("TX.order").values() if str(o) == "T2")
check(f"  no turns during the wait ({turns0} -> {turns1})", turns1 == turns0)
hook.execute("frames(90)")
m = [x for x in msgs(mission) if "T1154" in x]; print("    ", m[-1:])
check(f"  then tunes 4.450 ({txf(hook)} Hz), no 'still warming up', no nudges", abs(txf(hook) - 4450000) < 1000
      and any("T1154 tuned to 4.450" in x for x in m) and not any("still warming up" in x for x in m)
      and not logs(hook, "warming up, nudge") and logs(hook, "warm-up time up"))
check("v0.27: still one radio_warming_up.ogg after the whole wait", len(wu(hook)) == 1)
# already warm: no wait
hook.execute("TX.pos[2] = 0.05; LOG = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4250000|Warm2')"); hook.execute("frames(60)")
m = [x for x in msgs(mission) if "T1154" in x]
check("already warm: no wait message, tunes", not any("warming up" in x for x in m) and any("T1154 tuned to 4.250" in x for x in m))
check("v0.27: already warm: no clip", len(wu(hook)) == 1)
# v0.27: power off and on again = a new warm-up: the clip again
hook.execute("TX.lt = 0; TX.ht = 0; TX.mode = 0; LOG = {}; frames(2)")
off_logged = bool(logs(hook, "T1154: power units off")); hook.execute("TX.pos[2] = 0.05; LOG = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|Warm3')"); hook.execute("frames(30)")
m = [x for x in msgs(mission) if "T1154" in x]
check("v0.27: power off and on again: a new warm-up, 'ready in' and the clip again (2 in all)",
      off_logged and any("is warming up - ready in" in x for x in m) and len(wu(hook)) == 2)
hook.execute("frames(120)")
check("  ...and it tunes after it", any("T1154 tuned to 4.450" in x for x in msgs(mission)))
# v0.27: no clip in the Sounds folder: the text alone, logged
os.remove(root + "/Mods/Services/DCSCrew/Aircraft/Mosquito/Sounds/" + WU)
hook.execute("TX.lt = 0; TX.ht = 0; TX.mode = 0; frames(2); TX.pos[2] = 0.05; LOG = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4450000|Warm4')"); hook.execute("frames(30)")
m = [x for x in msgs(mission) if "T1154" in x]
check("v0.27: clip missing: 'ready in' text only, logged 'radio_warming_up.ogg not in Sounds - text only'",
      any("is warming up - ready in" in x for x in m) and len(wu(hook)) == 2
      and logs(hook, "T1154: radio_warming_up.ogg not in Sounds - text only"))
hook.execute("frames(120); TX.warmUntil = nil; TX.frozen = nil")

print("== 10. Seat switch off")
hook2, mission2 = env("{config={r1155SeatSwitch=false}}")
mission2.execute("sendText('radio\\1ttune|4250000|x')"); hook2.execute("frames(60)")
check("seat switch off: writes ignored, gives up", hook2.eval("TX.writes") == 0 and any("couldn't tune the T1154" in x for x in msgs(mission2)))
print("== 19. v1.29: spoken read-back once the T1154 is on frequency")
_snd = root + "/Mods/Services/DCSCrew/Common/Sounds/"
for _n in ["r1155_tuned_to", "radio_tuned_to", "decimal", "kilohertz"] + [f"d_{i}" for i in range(10)]:
    open(_snd + _n + ".ogg", "w").write("x common")
def heard(hook): return [p.name for p in hook.eval("PLAYED").values() if p.name != WU]
hook, mission = env("{config={t1154WarmUpS=0}}")
hook.execute("PLAYED = {}")
mission.execute("MSG = {}; sendText('radio\\1ttune|4250000|Kutaisi')"); hook.execute("frames(2)")
check("nothing spoken while the dial turns", heard(hook) == [])
hook.execute("frames(50)")
check("tuned to 4.25 Mc/s", abs(txf(hook) - 4250000) < 1000 and any("T1154 tuned to 4.250 Mc/s, R/T - Kutaisi" in m for m in msgs(mission)))
check("one read-back: radio_tuned_to 4 decimal 2 5", heard(hook) == ["radio_tuned_to.ogg", "d_4.ogg", "decimal.ogg", "d_2.ogg", "d_5.ogg"])
print("    ", heard(hook))
hook.execute("PLAYED = {}")
mission.execute("sendText('radio\\1ttune|444000|x')"); hook.execute("frames(50)")
check("444 kc/s: radio_tuned_to 4 4 4 kilohertz", heard(hook) == ["radio_tuned_to.ogg", "d_4.ogg", "d_4.ogg", "d_4.ogg", "kilohertz.ogg"])
hook.execute("PLAYED = {}; TX.stuck = true")
mission.execute("MSG = {}; sendText('radio\\1ttune|9000000|x')"); hook.execute("frames(60)")
check("stuck dial (failed): no read-back", any("stopped moving" in x for x in msgs(mission)) and heard(hook) == [])
hook.execute("TX.stuck = false")

print("== v1.49: 'Tuning the T eleven fifty-four, stand by.' when a tuning starts (seat change)")
check("T1154.lua: M.tune plays t1154_tuning.ogg through ctx.voice",
      'pcall(ctx.voice, "t1154_tuning.ogg")' in TSRC and TSRC.index('pcall(ctx.voice, "t1154_tuning.ogg")') > TSRC.index("function M.tune("))

print("ALL PASS" if ok_all else "SOME FAILED")
