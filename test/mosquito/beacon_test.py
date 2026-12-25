# Offline test for DF beacons (MosquitoCrew v0.11 / Navigator v3.2).
# Stand-ins only, not DCS: trigger.action.radioTransmission/stopRadioTransmission,
# mist.dynAdd + a fake Bedford whose controller records commands, a .miz made
# with zipfile, and the hook/mission/R1155 stand-ins from radio_test.py.
import os, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(HERE + "/radio_test.py", encoding="utf-8").read()
exec(SRC[:SRC.index('print("== 1.')])        # SIM, env(), msgs(), logs(), check

STANDINS = r'''
TX, STOPPED, SPAWNED, CMDS = {}, {}, {}, {}
trigger.action.radioTransmission = function(file, p, mod, loop, hz, power, name)
  TX[name] = {file=file, x=p.x, y=p.y, z=p.z, mod=mod, loop=loop, hz=hz, power=power} end
trigger.action.stopRadioTransmission = function(name) TX[name] = nil; STOPPED[#STOPPED+1] = name end
PLAYER.getCountry = function() return 4 end
local units = {}
local realGet = Unit.getByName
Unit.getByName = function(n) return units[n] or realGet(n) end
TRUCK_OK = true
mist = mist or {}
mist.dynAdd = function(g)
  if not TRUCK_OK then return nil end
  SPAWNED[#SPAWNED+1] = g
  local u = g.units[1]; local alive = true
  local ctl = {setCommand=function(_, c) CMDS[#CMDS+1] = {unit=u.name, id=c.id, params=c.params} end}
  local grp = {getController=function() return ctl end}
  units[u.name] = {isExist=function() return alive end, getLife=function() return alive and 1 or 0 end,
    getGroup=function() return grp end, destroy=function() alive = false; units[u.name] = nil end,
    kill=function() alive = false end}
  return {name=g.groupName}
end
function KILL(n) units[n].kill() end
'''

def mark(mission, idx, text, ev=26, x=30000, z=5000):
    mission.execute(f"fire({{id={ev}, idx={idx}, text={text!r}, pos={{x={x}, y=0, z={z}}}, coalition=2}})")

def make_miz(names):
    p = tempfile.mkdtemp() + "/test mission.miz"
    with zipfile.ZipFile(p, "w") as z:
        z.writestr("mission", "mission = {}")
        z.writestr("l10n/DEFAULT/mapResource", "mapResource = \n{\n} -- end of mapResource\n")
        for n in names: z.writestr("l10n/DEFAULT/" + n, b"OggS" + os.urandom(3000))
    return p

def env_miz(miz, config_lua="nil"):
    hook, mission = setup(root, config_lua=config_lua)
    hook.execute(SIM)
    hook.execute("local rl = loadfile; loadfile = function(p) return rl((p:gsub('\\\\', '/'))) end")
    hook.globals().INST = inst; hook.globals().MIZPATH = miz
    hook.execute("require('lfs').currentdir = function() return INST end\n"
                 "DCS.getCurrentMission = function() return {mission={theatre='Caucasus', date={Year=1944, Month=6}}} end\n"
                 "DCS.getMissionFilename = function() return MIZPATH end")
    mission.execute(TEXT_HELPER)
    mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
    hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'; frames(3)")
    mission.execute(STANDINS)
    return hook, mission

print("== 1. Mod finds the beacon sound in the .miz and passes settings")
hook, mission = env_miz(make_miz(["Y_morse_code.ogg", "other.ogg"]))
df = mission.eval("MOSQUITOCREW_DF")
print("    MOSQUITOCREW_DF:", dict(df) if df else None)
check("Navigator v3.30 loaded", mission.eval("MOSQUITO_NAVIGATOR_LOADED") == "3.30")
check("sound found", df and df["sound"] == "l10n/DEFAULT/Y_morse_code.ogg")
check("defaults: truck, Bedford, 100 W, divert 5.5 Mc/s", df["truck"] == True and df["unitType"] == "Bedford_MWD" and df["power"] == 100 and df["divertHz"] == 5500000)
check("logged", logs(hook, "DF beacon sound in the mission: l10n/DEFAULT/Y_morse_code.ogg"))

print("== 2. DF5.5 mark -> Bedford truck on 5.5 Mc/s (as Toni's script)")
mission.execute("MSG = {}")
mark(mission, 501, "", ev=25)          # DCS: mark added empty, text comes as a change
mark(mission, 501, "DF5.5")
sp = mission.eval("SPAWNED")
check("one truck spawned", len(sp) == 1)
g = sp[1]; u = g.units[1]
check("player's country, vehicle, Bedford_MWD at the mark", g.country == 4 and g.category == "vehicle" and u.type == "Bedford_MWD" and u.x == 30000 and u.y == 5000)
cm = [(c.id, dict(c.params)) for c in mission.eval("CMDS").values()]
print("    commands:", cm)
check("SetFrequency 5.5 MHz AM", cm[0][0] == "SetFrequency" and cm[0][1]["frequency"] == 5500000 and cm[0][1]["modulation"] == 0)
check("TransmitMessage looped with the mission's sound", cm[1][0] == "TransmitMessage" and cm[1][1]["file"] == "l10n/DEFAULT/Y_morse_code.ogg" and cm[1][1]["loop"])
check("message", any("DF beacon set on 5.500 Mc/s (truck)" in m for m in msgs(mission)))
check("no silent-mission warning", not any("No beacon sound" in m for m in msgs(mission)))

print("== 3. Other formats; changing and removing marks")
# parse lives in CREW_TEXT.DF (a local table) - checked through mark events
for i, (text, want) in enumerate([("DF 350", 350000), ("df350kc", 350000), ("DF4.25MC", 4250000), ("DF 7,4", 7400000), ("DF140KC/S", 140000)]):
    mission.execute("CMDS = {}")
    mark(mission, 600 + i, text)
    c = mission.eval("CMDS[1]")
    check(f"'{text}' -> {want} Hz", c is not None and c.params.frequency == want)
for text in ["DF", "DF30", "DFX", "TGT", "DF5.5 extra"]:
    mission.execute("CMDS = {}"); mark(mission, 700, text)
    check(f"'{text}' ignored", mission.eval("CMDS[1]") is None)
mission.execute("MSG = {}; CMDS = {}")
mark(mission, 501, "DF6")
cm = [c.id for c in mission.eval("CMDS").values()]
check("text change: old truck stopped, new one on 6 Mc/s", cm[0] == "StopTransmission" and "SetFrequency" in cm and mission.eval("CMDS[#CMDS-1].params.frequency") == 6000000)
mission.execute("MSG = {}; CMDS = {}")
mark(mission, 501, "DF6", ev=27)
check("mark removed: transmission stopped, truck gone", mission.eval("CMDS[1].id") == "StopTransmission" and mission.eval("Unit.getByName('DF_Beacon_Marker_501_Unit_1')") is None)
check("removal message", any("stopped (mark removed)" in m for m in msgs(mission)))

print("== 4. Truck destroyed -> dropped within 5 s")
mark(mission, 800, "DF5.5")
mission.execute("MSG = {}; KILL('DF_Beacon_Marker_800_Unit_1'); runUntil(timer.getTime() + 6)")
check("off-the-air message", any("off the air (truck destroyed)" in m for m in msgs(mission)))

print("== 5. Truck can't spawn -> vehicle-free transmitter at the mark")
mission.execute("TRUCK_OK = false; MSG = {}")
mark(mission, 900, "DF5.5", x=12345, z=678)
tx = mission.eval("TX['MosquitoCrew_DF_900']")
check("point transmitter 5.5 Mc/s AM looped, 100 W, sound", tx and tx.hz == 5500000 and tx.mod == 0 and tx.loop and tx.power == 100 and tx.file == "l10n/DEFAULT/Y_morse_code.ogg")
check("at the mark, 10 m above ground", tx.x == 12345 and tx.z == 678 and tx.y == 110)
check("message says no vehicle", any("(no vehicle)" in m for m in msgs(mission)))
mark(mission, 900, "", ev=27)
check("removed -> stopRadioTransmission", mission.eval("TX['MosquitoCrew_DF_900']") is None)

print("== 6. Nearest > DF beacon at divert airfield (flare point, no vehicle) + R1155 tuned")
mission.execute("""
local function ab(id, name, x, z) return {getID=function() return id end, getName=function() return name end,
  getDesc=function() return {category=0} end, getRunways=function() return {{length=2400}} end,
  getPoint=function() return {x=x, y=0, z=z} end} end
coalition.getAirbases = function() return {ab(22, 'Kutaisi', 20000, 0), ab(23, 'Senaki-Kolkhi', 40000, 0)} end
MSG = {}; FLARES = {}; trigger.action.signalFlare = function(p) FLARES[#FLARES+1] = p end""")
nav = mission.eval("find(nil, 'Navigator')").id
div = mission.eval(f"find({nav}, 'Nearest')").id
items = [c.name for c in mission.eval(f"children({div})").values()]
print("    Divert:", items)
check("Divert menu has the toggle", "Divert Beacon" in items)
radio = mission.eval(f"find({nav}, 'Radio')").id
ritems = [c.name for c in mission.eval(f"children({radio})").values()]
print("    Radio:", ritems)
check("Radio menu has Tune R1155 to DF beacon", ritems == ["Enter R1155", "R1155 to Divert", "R1155 to DF Mark", "Say R1155", "Enter T1154", "T1154 to R1155", "T1154 to Divert", "Say T1154"])
mission.execute(f"find({div}, 'Divert Beacon').cmd()")
check("no divert -> told to select one", any("No divert airfield selected" in m for m in msgs(mission)))
sel = mission.eval(f"find({div}, 'Airfields')").id
mission.execute(f"find({sel}, 'Refresh List').cmd()")
kids = list(mission.eval(f"children({sel})").values())
ki = [i for i, c in enumerate(kids) if c.name.startswith("Kutaisi")][0] + 1
mission.execute(f"children({sel})[{ki}].cmd(); MSG = {{}}")
nspawn = len(mission.eval("SPAWNED"))
mission.execute(f"find({div}, 'Divert Beacon').cmd()")
hook.execute("frames(12)")
tx = mission.eval("TX['MosquitoCrew_DF_divert_11']")
mission.execute(f"find({div}, 'Signal Flares').cmd(); runUntil(timer.getTime() + 10)")
fl = mission.eval("FLARES[1]")
print("    tx", dict(tx) if tx else None, "flare", (fl.x, fl.z) if fl else None)
check("divert beacon 5.5 Mc/s from the flare point", tx and tx.hz == 5500000 and fl and tx.x == fl.x and tx.z == fl.z)
check("no truck for the divert beacon", len(mission.eval("SPAWNED")) == nspawn)
m = msgs(mission); print("    messages:", m[:3])
check("message", any("DF beacon on at Kutaisi, 5.500 Mc/s" in x for x in m))
check("R1155 not retuned by the toggle", abs(hook.eval("SIM.freq()") - 5500000) > 2000 and not any("tuning the R1155" in x for x in m))
dtune = mission.eval(f"find({div}, 'Tune Radios')").id
check("Nearest > Tune R1155 > Tune DF Beacon / Tune ATC Freq", [c.name for c in mission.eval(f"children({dtune})").values()] == ["R1155 to Beacon", "R1155 to ATC", "T1154 to ATC", "Both to ATC"])
mission.execute(f"MSG = {{}}; find({dtune}, 'R1155 to Beacon').cmd()"); hook.execute("frames(12)")
check("Tune DF Beacon -> 5.5 Mc/s", abs(hook.eval("SIM.freq()") - 5500000) < 2000 and any("tuned to 5.5" in x and "Kutaisi" in x for x in msgs(mission)))
mission.execute(f"MSG = {{}}; find({dtune}, 'R1155 to ATC').cmd()"); hook.execute("frames(12)")
check("Tune ATC Freq -> Kutaisi HF 4.25 Mc/s", abs(hook.eval("SIM.freq()") - 4250000) < 2000)
# new divert -> beacon moves
sk = [i for i, c in enumerate(kids) if c.name.startswith("Senaki")][0] + 1
mission.execute(f"MSG = {{}}; children({sel})[{sk}].cmd()"); hook.execute("frames(2)")
tx2 = mission.eval("TX['MosquitoCrew_DF_divert_11']")
check("beacon moved with the divert", tx2 and tx2.x == 40000 and any("DF beacon on at Senaki" in x for x in msgs(mission)))
mission.execute(f"MSG = {{}}; find({div}, 'Divert Beacon').cmd()")
check("toggle off", mission.eval("TX['MosquitoCrew_DF_divert_11']") is None and any("DF beacon at Senaki-Kolkhi off" in x for x in msgs(mission)))
f0 = hook.eval("SIM.freq()")
mission.execute(f"MSG = {{}}; find({dtune}, 'R1155 to Beacon').cmd()"); hook.execute("frames(12)")
check("v1.24: R1155 to Beacon with the divert beacon off: says so, R1155 not tuned", any("is off" in x and "R1155 not tuned" in x for x in msgs(mission))
      and abs(hook.eval("SIM.freq()") - f0) < 1)
# Radio > R1155 to DF Mark (v1.24) -> latest DF mark
mission.execute("TRUCK_OK = true"); mark(mission, 950, "DF4.6")
mission.execute(f"MSG = {{}}; find({radio}, 'R1155 to DF Mark').cmd()"); hook.execute("frames(12)")
check("Tune R1155 to DF beacon -> 4.6 Mc/s", abs(hook.eval("SIM.freq()") - 4600000) < 2000)

print("== 7. Mission without a beacon sound -> warning, still transmits")
hook, mission = env_miz(make_miz(["briefing.ogg"]))
check("sound = false passed", mission.eval("MOSQUITOCREW_DF.sound") == False)
mission.execute(f"MSG = {{}}; find(find(find(nil, 'Navigator').id, 'Radio').id, 'R1155 to DF Mark').cmd()"); hook.execute("frames(12)")
check("v1.24: Radio > R1155 to DF Mark before any DF mark: says so",
      any("No DF mark yet. Put a DF<freq> mark on the map (e.g. DF5.5)." in x for x in msgs(mission)))
check("logged", logs(hook, "no beacon sound in this mission"))
mission.execute("MSG = {}"); mark(mission, 1, "DF5.5")
check("warning on screen", any("No beacon sound in this mission" in m and "Add beacon sound.pyw" in m for m in msgs(mission)))
print("== 8. Other morse/beacon file names accepted; config truck=false")
hook, mission = env_miz(make_miz(["NDB_beacon.ogg"]), "{config={dfBeaconTruck=false, dfDivertFrequency=4.5, dfBeaconPower=300}}")
check("NDB_beacon.ogg picked", mission.eval("MOSQUITOCREW_DF.sound") == "l10n/DEFAULT/NDB_beacon.ogg")
mark(mission, 2, "DF5.5")
tx = mission.eval("TX['MosquitoCrew_DF_2']")
check("truck off -> point transmitter, 300 W, that sound", tx and tx.power == 300 and tx.file == "l10n/DEFAULT/NDB_beacon.ogg" and len(mission.eval("SPAWNED")) == 0)
check("divert frequency 4.5 Mc/s", mission.eval("MOSQUITOCREW_DF.divertHz") == 4500000)

hook, mission = env_miz(make_miz(["Y_morse_code.ogg"]), "{config={dfDivertFrequency=350}}")
check("saved v0.11 default 350 becomes 5.5 Mc/s", mission.eval("MOSQUITOCREW_DF.divertHz") == 5500000 and hook.eval("SAVED_CONFIG.Mosquito.dfDivertFrequency") == 5.5)
hook, mission = env_miz(make_miz(["Y_morse_code.ogg"]), "{config={dfDivertFrequency=400}}")
check("other kc/s values kept (400 -> 400 kc/s)", mission.eval("MOSQUITOCREW_DF.divertHz") == 400000)

print("== 9. Without the mod: Navigator defaults")
m3 = L.LuaRuntime(); m3.execute(HARNESS); m3.execute(STANDINS.replace("mist = mist or {}", "mist = mist or {}"))
m3.execute(open(HERE + "/../../mission/Mosquito_NavigatorAI.lua", encoding="utf-8").read()); m3.execute("runUntil(3)")
m3.execute("fire({id=26, idx=3, text='DF5.5', pos={x=1, y=0, z=2}, coalition=2})")
c = m3.eval("CMDS[2]")
check("truck with default sound", c and c.params.file == "l10n/DEFAULT/Y_morse_code.ogg")

print("== 10. Add beacon sound.pyw")
tool = os.path.join(MOD, "..", "Mods", "Services", "DCSCrew", "Common", "Tools", "Add beacon sound.pyw")
miz = make_miz([])
r = subprocess.run([sys.executable, tool, miz], capture_output=True, text=True, env=dict(os.environ, DISPLAY=""))
print("    ", r.stdout.strip(), r.stderr.strip()[-200:])
with zipfile.ZipFile(miz) as z:
    names = z.namelist(); res = z.read("l10n/DEFAULT/mapResource").decode()
check("sound added to the .miz", "l10n/DEFAULT/Y_morse_code.ogg" in names and "mission" in names)
check("listed in mapResource", '"Y_morse_code.ogg"' in res)
check("backup kept", os.path.isfile(miz + ".bak"))
r2 = subprocess.run([sys.executable, tool, miz], capture_output=True, text=True, env=dict(os.environ, DISPLAY=""))
check("second run leaves it alone", "already has" in r2.stdout)
hook, mission = env_miz(miz)
check("mod then finds it", mission.eval("MOSQUITOCREW_DF.sound") == "l10n/DEFAULT/Y_morse_code.ogg")
print("ALL PASS" if ok_all else "SOME FAILED")
