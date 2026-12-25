# DCSCrew v1.01 offline test: sound lookup, Aircraft\<type>\Sounds first, then Common\Sounds.
# Stand-ins only (test/common/env.py), not DCS.
from env import make_root, Env, check, done, put
import env as _envmod; _envmod.MISSION_PATH = True   # v1.43: not moved to the Sandbox path yet (runs the crew in the stand-in mission state)

def path_of(e, name):
    hits = [p for _, n, p in e.played() if n == name]
    return hits[-1] if hits else None

r = make_root(sounds={"Mosquito": ["greeting.ogg", "only_mosquito.ogg", "both.ogg"],
                      "UH-1H": ["greeting.ogg", "both.ogg"]},
              common_sounds=["both.ogg", "only_common.ogg", "fuel_low.ogg", "bombs_away.ogg", "cv.ogg"])
put(r + "/Mods/Services/DCSCrew/Common/Sounds/vol60/cv.ogg", "x vol60 common")
put(r + "/Mods/Services/DCSCrew/Aircraft/Mosquito/Sounds/vol60/both.ogg", "x vol60 mosquito")
put(r + "/Mods/Services/DCSCrew/Aircraft/UH-1H/Sounds/vol60/only_common.ogg", "x vol60 huey")

print("== 1. Mosquito")
e = Env(r); e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(3)
def say(fn, *names):     # one at a time (the queue drops lines older than a few seconds)
    for n in names: e.run(f"{fn}('{n}')"); e.frames(4)
say("MOSQUITOCREW_VOICE", "both", "only_common", "only_mosquito")
check("in both folders: the aircraft copy plays", "Aircraft\\Mosquito\\Sounds\\both.ogg" in (path_of(e, "both.ogg") or ""))
check("only in Common\\Sounds: played from there", "Common\\Sounds\\only_common.ogg" in (path_of(e, "only_common.ogg") or ""))
check("only in the aircraft folder", "Aircraft\\Mosquito\\Sounds\\only_mosquito.ogg" in (path_of(e, "only_mosquito.ogg") or ""))
e.mission.execute("trigger.action.setUserFlag('7720', 1)"); e.frames(4)
check("flag bridge finds a Common clip (bombs_away.ogg)", "Common\\Sounds\\bombs_away.ogg" in (path_of(e, "bombs_away.ogg") or ""))
e.press("Ctrl+Shift+n"); e.frames(1.2)
check("window counts both folders, each name once (3 + 5 - 1 = 7)", "Sounds: 7 " in e.text())
print("    " + e.text().split("\n")[0])
say("MOSQUITOCREW_VOICE", "missing_clip")
check("missing everywhere: logged with the aircraft folder",
      e.logs("Aircraft\\Mosquito\\Sounds\\missing_clip.ogg") and e.logs("sound not found: "))

print("== 2. Volume copies: aircraft volNN first, then Common volNN, then the full-volume file")
e.run("SAVED_CONFIG.volume = 60")
say("MOSQUITOCREW_VOICE", "both", "only_common", "cv")
check("vol60 copy in the aircraft folder used", "Aircraft\\Mosquito\\Sounds\\vol60\\both.ogg" in (path_of(e, "both.ogg") or ""))
check("vol60 copy only in Common: Common\\Sounds\\vol60 used", "Common\\Sounds\\vol60\\cv.ogg" in (path_of(e, "cv.ogg") or ""))
check("no vol60 copy anywhere: full-volume file", "Common\\Sounds\\only_common.ogg" in (path_of(e, "only_common.ogg") or ""))

print("== 3. UH-1H: its own folder first")
e.run("SAVED_CONFIG.volume = 100; TYPE = 'UH-1H'"); e.frames(4)
check("greeting from the UH-1H folder", "Aircraft\\UH-1H\\Sounds\\greeting.ogg" in (path_of(e, "greeting.ogg") or ""))
e.run("HUEYCREW_VOICE('both')"); e.frames(4)
check("both.ogg from the UH-1H folder", "Aircraft\\UH-1H\\Sounds\\both.ogg" in (path_of(e, "both.ogg") or ""))
e.run("HUEYCREW_VOICE('only_mosquito')"); e.frames(4)
check("the Mosquito's own clip is not used for the Huey", e.logs("Aircraft\\UH-1H\\Sounds\\only_mosquito.ogg"))
e.mission.execute("trigger.action.setUserFlag('8720', 26)"); e.frames(4)
check("flag 8720 = 26: fuel_low.ogg from Common", "Common\\Sounds\\fuel_low.ogg" in (path_of(e, "fuel_low.ogg") or ""))
e.run("SAVED_CONFIG.volume = 60; HUEYCREW_VOICE('only_common')"); e.frames(4)
check("UH-1H vol60 copy of a Common clip (aircraft volNN folder first)",
      "Aircraft\\UH-1H\\Sounds\\vol60\\only_common.ogg" in (path_of(e, "only_common.ogg") or ""))

print("== 4. The sound list covers both folders (v1.18: no sound-test key; status box count + voice calls)")
r2 = make_root(sounds={"UH-1H": ["a1.ogg"]}, common_sounds=["c1.ogg"])
e2 = Env(r2); e2.frames(1)
e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'UH-1H'"); e2.frames(2)
check("Ctrl+Shift+m is no DCSCrew key any more (not bound)", e2.ev("WINDOW.hot['Ctrl+Shift+m']") is None)
e2.press("Ctrl+Shift+n"); e2.frames(1)
check("status box counts the aircraft clip and the Common clip (Sounds: 2)", "Sounds: 2 " in e2.ev("WINDOW.NavText.text"))
e2.run("HUEYCREW_VOICE('a1')"); e2.frames(4); e2.run("HUEYCREW_VOICE('c1')"); e2.frames(4)
names = [n for _, n, _ in e2.played()]
check("the aircraft clip and the Common clip both play", "a1.ogg" in names and "c1.ogg" in names)

print("== 5. v1.01: old Scripts\\MosquitoCrew\\Sounds / HueyCrew\\Sounds searched last")
r3 = make_root(sounds={"Mosquito": ["greeting.ogg"], "UH-1H": ["greeting.ogg"]}, common_sounds=["both.ogg"])
put(r3 + "/Scripts/MosquitoCrew/Sounds/i_have_control.ogg", "x old mosquito")
put(r3 + "/Scripts/MosquitoCrew/Sounds/both.ogg", "x old mosquito both")
put(r3 + "/Scripts/MosquitoCrew/Sounds/vol60/Right Pedal Boss.ogg", "x old vol60")
put(r3 + "/Scripts/MosquitoCrew/Sounds/Right Pedal Boss.ogg", "x old")
put(r3 + "/Scripts/HueyCrew/Sounds/huey_only_old.ogg", "x old huey")
e3 = Env(r3); e3.frames(1)
e3.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e3.frames(3)
e3.run("MOSQUITOCREW_VOICE('i_have_control')"); e3.frames(4)
check("clip only in the old MosquitoCrew\\Sounds plays from there", "Scripts\\MosquitoCrew\\Sounds\\i_have_control.ogg" in (path_of(e3, "i_have_control.ogg") or ""))
e3.run("MOSQUITOCREW_VOICE('both')"); e3.frames(4)
check("DCSCrew copy wins over the old folder", "DCSCrew\\Common\\Sounds\\both.ogg" in (path_of(e3, "both.ogg") or ""))
e3.run("SAVED_CONFIG.volume = 60"); e3.mission.execute("trigger.action.setUserFlag('7720', 5)"); e3.frames(4)
check("flag 7720 = 5: Right Pedal Boss vol60 copy from the old folder", "Scripts\\MosquitoCrew\\Sounds\\vol60\\Right Pedal Boss.ogg" in (path_of(e3, "Right Pedal Boss.ogg") or ""))
e3.run("SAVED_CONFIG.volume = 100; MOSQUITOCREW_VOICE('huey_only_old')"); e3.frames(4)
check("the Mosquito doesn't use the old HueyCrew folder", path_of(e3, "huey_only_old.ogg") is None)
e3.run("TYPE = 'UH-1H'"); e3.frames(4); e3.run("HUEYCREW_VOICE('huey_only_old')"); e3.frames(4)
check("UH-1H: old HueyCrew\\Sounds searched last", "Scripts\\HueyCrew\\Sounds\\huey_only_old.ogg" in (path_of(e3, "huey_only_old.ogg") or ""))

done()
