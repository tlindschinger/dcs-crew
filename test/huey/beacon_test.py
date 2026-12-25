# Offline test for DF beacons (HueyCrew v0.02 / Copilot v0.02; from MosquitoCrew v0.11 / Navigator v3.2).
# DF<kHz> marks (DF350 = 350 kHz, for the ADF ARN-83), M 818 truck, divert beacon 350 kHz, ADF tuning.
# Stand-ins only, not DCS: trigger.action.radioTransmission/stopRadioTransmission,
# mist.dynAdd + a fake truck whose controller records commands, a .miz made
# with zipfile, and the hook/mission/radio stand-ins from radio_stub.py.
import os, subprocess, sys, tempfile, zipfile
HERE = os.path.dirname(os.path.abspath(__file__))
exec(open(HERE + "/radio_stub.py", encoding="utf-8").read())   # stub radios, env(), msgs(), logs(), check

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

def env_miz(miz, config_lua="nil", pre=""):
    hook, mission = setup(root, config_lua=config_lua)
    hook.execute(AIRFIELDS)
    hook.execute("local rl = loadfile; loadfile = function(p) return rl((p:gsub('\\\\', '/'))) end")
    hook.globals().INST = inst; hook.globals().MIZPATH = miz
    hook.execute("require('lfs').currentdir = function() return INST end\n"
                 "DCS.getCurrentMission = function() return {mission={theatre='Caucasus', date={Year=1970, Month=6}}} end\n"
                 "DCS.getMissionFilename = function() return MIZPATH end")
    if pre: hook.execute(pre)
    mission.execute(TEXT_HELPER)
    mission.execute("trigger.action.outText = function(m) MSG[#MSG+1] = m end")
    hook.execute("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'; frames(3)")
    mission.execute(STANDINS)
    return hook, mission

print("== 1. Mod finds the beacon sound in the .miz and passes settings")
hook, mission = env_miz(make_miz(["Y_morse_code.ogg", "other.ogg"]))
df = mission.eval("HUEYCREW_DF")
print("    HUEYCREW_DF:", dict(df) if df else None)
check("Copilot v0.14 loaded", mission.eval("HUEY_COPILOT_LOADED") == "0.14")
check("sound found", df and df["sound"] == "l10n/DEFAULT/Y_morse_code.ogg")
check("defaults: truck, M 818, 100 W, divert 350 kHz", df["truck"] == True and df["unitType"] == "M 818" and df["power"] == 100 and df["divertHz"] == 350000)
check("logged", logs(hook, "DF beacon sound in the mission: l10n/DEFAULT/Y_morse_code.ogg"))

print("== 2. DF350 mark -> M 818 truck on 350 kHz (as Toni's script)")
mission.execute("MSG = {}")
mark(mission, 501, "", ev=25)          # DCS: mark added empty, text comes as a change
mark(mission, 501, "DF350")
sp = mission.eval("SPAWNED")
check("one truck spawned", len(sp) == 1)
g = sp[1]; u = g.units[1]
check("player's country, vehicle, M 818 at the mark", g.country == 4 and g.category == "vehicle" and u.type == "M 818" and u.x == 30000 and u.y == 5000)
cm = [(c.id, dict(c.params)) for c in mission.eval("CMDS").values()]
print("    commands:", cm)
check("SetFrequency 350 kHz AM", cm[0][0] == "SetFrequency" and cm[0][1]["frequency"] == 350000 and cm[0][1]["modulation"] == 0)
check("TransmitMessage looped with the mission's sound", cm[1][0] == "TransmitMessage" and cm[1][1]["file"] == "l10n/DEFAULT/Y_morse_code.ogg" and cm[1][1]["loop"])
check("message", any("DF beacon set on 350 kHz (truck)" in m for m in msgs(mission)))
check("no silent-mission warning", not any("No beacon sound" in m for m in msgs(mission)))

print("== 3. Other formats; changing and removing marks")
# parse lives in CREW_TEXT.DF (a local table) - checked through mark events
for i, (text, want) in enumerate([("DF 350", 350000), ("df350kc", 350000), ("DF350KHZ", 350000), ("DF 1750", 1750000),
                                   ("DF 272,5", 272500), ("DF140KC/S", 140000), ("DF4.25MC", 4250000), ("DF1.2MHZ", 1200000)]):
    mission.execute("CMDS = {}")
    mark(mission, 600 + i, text)
    c = mission.eval("CMDS[1]")
    check(f"'{text}' -> {want} Hz", c is not None and c.params.frequency == want)
# v1.40 (Toni, 19 Dec): no unit 30.00-75.00 = MHz FM, FM suffix optional, MHz = AM above 75 MHz
for i, (text, want, mod) in enumerate([("DF30", 30000000, 1), ("df30.30fm", 30300000, 1), ("DF251.0MHz", 251000000, 0)]):
    mission.execute("CMDS = {}")
    mark(mission, 650 + i, text)
    c = mission.eval("CMDS[1]")
    check(f"v1.40: '{text}' -> {want} Hz, modulation {mod}", c is not None and c.params.frequency == want and c.params.modulation == mod)
for i, text in enumerate(["DF", "DF5.5", "DFX", "TGT", "DF350 extra", "DF350XYZ", "DF76"]):   # DF5.5 = 5.5 kHz: below 100 kHz
    mission.execute("CMDS = {}"); mark(mission, 700 + i, text)
    check(f"'{text}' ignored", mission.eval("CMDS[1]") is None)
mission.execute("MSG = {}; CMDS = {}")
mark(mission, 501, "DF400")
cm = [c.id for c in mission.eval("CMDS").values()]
check("text change: old truck stopped, new one on 400 kHz", cm[0] == "StopTransmission" and "SetFrequency" in cm and mission.eval("CMDS[#CMDS-1].params.frequency") == 400000)
mission.execute("MSG = {}; CMDS = {}")
mark(mission, 501, "DF400", ev=27)
check("mark removed: transmission stopped, truck gone", mission.eval("CMDS[1].id") == "StopTransmission" and mission.eval("Unit.getByName('DF_Beacon_Marker_501_Unit_1')") is None)
check("removal message", any("stopped (mark removed)" in m for m in msgs(mission)))

print("== 4. Truck destroyed -> dropped within 5 s")
mark(mission, 800, "DF350")
mission.execute("MSG = {}; KILL('DF_Beacon_Marker_800_Unit_1'); runUntil(timer.getTime() + 6)")
check("off-the-air message", any("off the air (truck destroyed)" in m for m in msgs(mission)))

print("== 5. Truck can't spawn -> vehicle-free transmitter at the mark")
mission.execute("TRUCK_OK = false; MSG = {}")
mark(mission, 900, "DF350", x=12345, z=678)
tx = mission.eval("TX['HueyCrew_DF_900']")
check("point transmitter 350 kHz AM looped, 100 W, sound", tx and tx.hz == 350000 and tx.mod == 0 and tx.loop and tx.power == 100 and tx.file == "l10n/DEFAULT/Y_morse_code.ogg")
check("at the mark, 10 m above ground", tx.x == 12345 and tx.z == 678 and tx.y == 110)
check("message says no vehicle", any("(no vehicle)" in m for m in msgs(mission)))
mark(mission, 900, "", ev=27)
check("removed -> stopRadioTransmission", mission.eval("TX['HueyCrew_DF_900']") is None)

print("== 6. Nearest > DF beacon at divert airfield (flare point, no vehicle) + ADF tuned")
mission.execute("""
local function ab(id, name, x, z) return {getID=function() return id end, getName=function() return name end,
  getDesc=function() return {category=0} end, getRunways=function() return {{length=2400}} end,
  getPoint=function() return {x=x, y=0, z=z} end} end
coalition.getAirbases = function() return {ab(22, 'Kutaisi', 20000, 0), ab(23, 'Senaki-Kolkhi', 40000, 0)} end
MSG = {}; FLARES = {}; trigger.action.signalFlare = function(p) FLARES[#FLARES+1] = p end""")
nav = mission.eval("find(nil, 'Copilot')").id
div = mission.eval(f"find({nav}, 'Nearest')").id
items = [c.name for c in mission.eval(f"children({div})").values()]
print("    Divert:", items)
check("Divert menu has the toggle", "Divert Beacon" in items)
radio = mission.eval(f"find({nav}, 'Radio')").id
ritems = [c.name for c in mission.eval(f"children({radio})").values()]
print("    Radio:", ritems)
check("Radio menu: Enter VHF AM/UHF/VHF FM/VOR/LOC/ADF, ADF to DF beacon, Say frequencies, Transmit on",
      ritems == ["Enter VHF AM", "Enter UHF", "Enter VHF FM", "Enter VOR/LOC",
                 "Enter ADF", "ADF to DF Mark", "Say frequencies", "Transmit on"])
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
tx = mission.eval("TX['HueyCrew_DF_divert_11']")
mission.execute(f"find({div}, 'Signal Flares').cmd(); runUntil(timer.getTime() + 10)")
fl = mission.eval("FLARES[1]")
print("    tx", dict(tx) if tx else None, "flare", (fl.x, fl.z) if fl else None)
check("divert beacon 350 kHz from the flare point", tx and tx.hz == 350000 and fl and tx.x == fl.x and tx.z == fl.z)
check("no truck for the divert beacon", len(mission.eval("SPAWNED")) == nspawn)
m = msgs(mission); print("    messages:", m[:3])
check("message", any("DF beacon on at Kutaisi, 350 kHz" in x for x in m))
check("ADF not retuned by the toggle", freq(hook, "ADF") is None and not any(c.startswith("tune|ADF") for c in radio_calls(hook)))
dtune = mission.eval(f"find({div}, 'Tune Radios')").id
check("Nearest > Tune Radios: VHF AM / UHF / VHF FM to ATC Freq, ADF to DF Beacon",
      [c.name for c in mission.eval(f"children({dtune})").values()] == ["VHF AM to ATC", "UHF to ATC", "VHF FM to ATC", "ADF to Beacon"])
mission.execute(f"MSG = {{}}; find({dtune}, 'ADF to Beacon').cmd()"); hook.execute("frames(12)")
print("    radio calls:", radio_calls(hook))
check("ADF to DF Beacon -> hook radio.tune('ADF', 350000, 'DF beacon Kutaisi')", radio_calls(hook)[-1] == "tune|ADF|350000|DF beacon Kutaisi"
      and freq(hook, "ADF") == 350000 and logs(hook, "radio request: tune|ADF|350000|DF beacon Kutaisi"))
for name, set_, want in [("VHF AM to ATC", "VHF", 134000000), ("UHF to ATC", "UHF", 263000000), ("VHF FM to ATC", "FM", 41300000)]:
    mission.execute(f"MSG = {{}}; find({dtune}, '{name}').cmd()"); hook.execute("frames(12)")
    check(f"{name} -> af|{set_}|22|Kutaisi, {set_} on {want}", radio_calls(hook)[-1] == f"af|{set_}|22|Kutaisi" and freq(hook, set_) == want)
# new divert -> beacon moves
sk = [i for i, c in enumerate(kids) if c.name.startswith("Senaki")][0] + 1
mission.execute(f"MSG = {{}}; children({sel})[{sk}].cmd()"); hook.execute("frames(2)")
tx2 = mission.eval("TX['HueyCrew_DF_divert_11']")
check("beacon moved with the divert", tx2 and tx2.x == 40000 and any("DF beacon on at Senaki" in x for x in msgs(mission)))
mission.execute(f"MSG = {{}}; find({div}, 'Divert Beacon').cmd()")
check("toggle off", mission.eval("TX['HueyCrew_DF_divert_11']") is None and any("DF beacon at Senaki-Kolkhi off" in x for x in msgs(mission)))
n_calls = len(radio_calls(hook))
mission.execute(f"MSG = {{}}; find({dtune}, 'ADF to Beacon').cmd()"); hook.execute("frames(12)")
check("v1.24: ADF to Beacon with the divert beacon off: says so, ADF not tuned", any("is off" in x and "ADF not tuned" in x for x in msgs(mission))
      and len(radio_calls(hook)) == n_calls)
# Radio > ADF to DF Mark (v1.24) -> latest DF mark
mission.execute("TRUCK_OK = true"); mark(mission, 950, "DF 460")
mission.execute(f"MSG = {{}}; find({radio}, 'ADF to DF Mark').cmd()"); hook.execute("frames(12)")
check("Radio > ADF to DF beacon -> latest beacon 460 kHz (mark text as label)", radio_calls(hook)[-1] == "tune|ADF|460000|DF beacon DF 460"
      and freq(hook, "ADF") == 460000)

print("== 7. Mission without a beacon sound -> warning, still transmits")
hook, mission = env_miz(make_miz(["briefing.ogg"]))
check("sound = false passed", mission.eval("HUEYCREW_DF.sound") == False)
check("logged", logs(hook, "no beacon sound in this mission"))
mission.execute(f"MSG = {{}}; find(find(find(nil, 'Copilot').id, 'Radio').id, 'ADF to DF Mark').cmd()"); hook.execute("frames(12)")
check("v1.24: Radio > ADF to DF Mark before any DF mark: says so, no tuning",
      any("No DF mark yet. Put a DF mark on the map (e.g. DF350, DF251.0MHz, DF30.30)." in x for x in msgs(mission)) and not radio_calls(hook))
mission.execute("MSG = {}"); mark(mission, 1, "DF350")
check("warning on screen", any("No beacon sound in this mission" in m and "Add beacon sound.pyw" in m for m in msgs(mission)))
print("== 8. Other morse/beacon file names accepted; config truck=false")
hook, mission = env_miz(make_miz(["NDB_beacon.ogg"]), "{config={dfBeaconTruck=false, dfDivertFrequency=400, dfBeaconPower=300}}")
check("NDB_beacon.ogg picked", mission.eval("HUEYCREW_DF.sound") == "l10n/DEFAULT/NDB_beacon.ogg")
mark(mission, 2, "DF350")
tx = mission.eval("TX['HueyCrew_DF_2']")
check("truck off -> point transmitter, 300 W, that sound", tx and tx.power == 300 and tx.file == "l10n/DEFAULT/NDB_beacon.ogg" and len(mission.eval("SPAWNED")) == 0)
check("divert frequency 400 kHz", mission.eval("HUEYCREW_DF.divertHz") == 400000)

hook, mission = env_miz(make_miz(["Y_morse_code.ogg"]), "{config={dfDivertFrequency=350}}")
check("350 stays 350 kHz (no MosquitoCrew 350 -> 5.5 Mc/s migration)", mission.eval("HUEYCREW_DF.divertHz") == 350000
      and hook.eval("SAVED_CONFIG.dfDivertFrequency") == 350)
hook, mission = env_miz(make_miz(["Y_morse_code.ogg"]), "{config={dfDivertFrequency=272500}}")
check("value already in Hz kept (272500 -> 272.5 kHz)", mission.eval("HUEYCREW_DF.divertHz") == 272500)

print("== 9. Without the mod: Copilot defaults")
m3 = L.LuaRuntime(); m3.execute(HARNESS); m3.execute(STANDINS.replace("mist = mist or {}", "mist = mist or {}"))
m3.execute(open(HERE + "/../../mission/Huey_CopilotAI.lua", encoding="utf-8").read()); m3.execute("runUntil(3)")
m3.execute("fire({id=26, idx=3, text='DF350', pos={x=1, y=0, z=2}, coalition=2})")
c = m3.eval("CMDS[2]")
check("truck with default sound", c and c.params.file == "l10n/DEFAULT/Y_morse_code.ogg")
check("default truck M 818 on 350 kHz", m3.eval("SPAWNED[1].units[1].type") == "M 818" and m3.eval("CMDS[1].params.frequency") == 350000)
m3.execute("MSG = {}; trigger.action.outText = function(m) MSG[#MSG+1] = m end")
nav3 = m3.eval("find(nil, 'Copilot')").id; r3 = m3.eval(f"find({nav3}, 'Radio')").id
m3.execute(f"find({r3}, 'ADF to DF Mark').cmd()")
check("without the mod: Radio item says the mod is needed", any("radio tuning needs the HueyCrew mod" in x for x in m3.eval("MSG").values()))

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
check("mod then finds it", mission.eval("HUEYCREW_DF.sound") == "l10n/DEFAULT/Y_morse_code.ogg")
print("== 11. v1.38: Add beacon sound (Special page) - copied into the loaded mission's temp folder")
def tempmission():
    t = tempfile.mkdtemp()
    os.makedirs(os.path.join(t, "Mission", "l10n", "DEFAULT"))
    return t
TMPDEF = "require('lfs').tempdir = function() return TMPD end"
t = tempmission()
hook, mission = env_miz(make_miz(["briefing.ogg"]), pre="TMPD = %r .. '\\\\'; " % t + TMPDEF)
dst = os.path.join(t, "Mission", "l10n", "DEFAULT", "Y_morse_code.ogg")
check("no sound in the .miz -> Y_morse_code.ogg copied to <temp>\\Mission\\l10n\\DEFAULT", os.path.isfile(dst)
      and open(dst, "rb").read(4) == b"OggS")
check("the crew gets it as the beacon sound", mission.eval("HUEYCREW_DF.sound") == "l10n/DEFAULT/Y_morse_code.ogg")
check("logged (added to the loaded mission)", logs(hook, "added Y_morse_code.ogg to the loaded mission"))
mission.execute("MSG = {}"); mark(mission, 1, "DF350")
check("no 'No beacon sound' warning", not any("No beacon sound in this mission" in m for m in msgs(mission)))
t = tempmission()
hook, mission = env_miz(make_miz(["briefing.ogg"]), "{config={beaconSoundAuto=false}}", pre="TMPD = %r; " % t + TMPDEF)
check("box unticked (beaconSoundAuto = false) -> nothing copied, sound = false, old warning",
      not os.path.isfile(os.path.join(t, "Mission", "l10n", "DEFAULT", "Y_morse_code.ogg"))
      and mission.eval("HUEYCREW_DF.sound") == False and logs(hook, "no beacon sound in this mission"))
t = tempmission()
hook, mission = env_miz(make_miz(["briefing.ogg"]), pre="TMPD = %r; " % t + TMPDEF +
                        "; DCS.isMultiplayer = function() return true end")
check("multiplayer client -> nothing copied",
      not os.path.isfile(os.path.join(t, "Mission", "l10n", "DEFAULT", "Y_morse_code.ogg")))
t = tempmission()
hook, mission = env_miz(make_miz(["briefing.ogg"]), pre="TMPD = %r; " % t + TMPDEF +
                        "; DCS.isMultiplayer = function() return true end; DCS.isServer = function() return true end")
check("multiplayer host -> copied (temp folder without a trailing backslash)",
      os.path.isfile(os.path.join(t, "Mission", "l10n", "DEFAULT", "Y_morse_code.ogg"))
      and mission.eval("HUEYCREW_DF.sound") == "l10n/DEFAULT/Y_morse_code.ogg")
t = tempmission()
hook, mission = env_miz(make_miz(["Y_morse_code.ogg"]), pre="TMPD = %r; " % t + TMPDEF)
check("the .miz has its own sound -> left alone, nothing copied",
      not os.path.isfile(os.path.join(t, "Mission", "l10n", "DEFAULT", "Y_morse_code.ogg"))
      and mission.eval("HUEYCREW_DF.sound") == "l10n/DEFAULT/Y_morse_code.ogg")
hook, mission = env_miz(make_miz(["briefing.ogg"]), pre="TMPD = '/nonexistent/x'; " + TMPDEF)
check("no Mission folder in temp -> logged, sound = false", mission.eval("HUEYCREW_DF.sound") == False
      and logs(hook, "beacon sound not added"))
print("ALL PASS" if ok_all else "SOME FAILED")
