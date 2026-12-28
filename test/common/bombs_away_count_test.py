# DCSCrew v1.51 (Toni, 26 Dec) offline test: the Mosquito's "Bombs away" comes only from the bomb count.
#   - the hook reads the stations (Export.LoGetPayloadInfo, weapon level1 4 / level2 5 = bombs); when the
#     count drops: "Navigator: Bombs away!", bombs_away.ogg, flag 7703 = 1 - once per stick (3 s)
#   - a count that goes up (rearming) gives no call; no payload data: one log line, no call
#   - the Navigator: flag 7703 ends the bomb run's calls (bombsAwayCalled) and clears it; the release
#     (shot) event and the computed release moment give no "Bombs away" (checked in dropcue.py / impact_stick_test)
# Stand-ins only (test/common/env.py), not DCS. ASSUMED: the payload table shape (Stations[i].weapon.level1..4, count).
from env import make_root, Env, check, done
import env as _envmod; _envmod.MISSION_PATH = True

r = make_root(aircraft=["Mosquito"], sounds={"Mosquito": ["bombs_away.ogg"]})
e = Env(r); e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(3)
e.run('''
BOMBS = 4
rawset(Export, "LoGetPayloadInfo", function()
  return { CurrentStation = 1, Stations = {
    { weapon = { level1 = 4, level2 = 5, level3 = 9, level4 = 37 }, count = math.min(BOMBS, 2) },
    { weapon = { level1 = 4, level2 = 5, level3 = 9, level4 = 37 }, count = math.max(BOMBS - 2, 0) },
    { weapon = { level1 = 4, level2 = 7, level3 = 33, level4 = 0 }, count = 2 },   -- fuel tanks: not bombs
  } }
end)''')
e.frames(1)
def calls(): return [t for t in e.out() if t == "Navigator: Bombs away!"]
def sounds(): return [n for _, n, _ in e.played() if n == "bombs_away.ogg"]

print("== 1. Full load, nothing released")
e.frames(2)
check("no call", not calls() and not sounds())

print("== 2. A stick of four, 0.3 s apart")
for n in (3, 2, 1, 0):
    e.run(f"BOMBS = {n}"); e.frames(0.3)
e.frames(3)
check("one 'Navigator: Bombs away!'", len(calls()) == 1)
check("bombs_away.ogg once", len(sounds()) == 1)
mlog = [l for l in e.mission.eval("LOG").values()] if e.mission.eval("LOG") else []
navseen = [l for l in mlog if "bombs away (the mod saw the bomb count drop)" in l]
check("flag 7703 -> the Navigator saw it and cleared it", e.mission.eval("trigger.misc.getUserFlag('7703')") == 0
      and (navseen or e.mission_calls and any("7703" in c for c in e.mission_calls)))
check("log: 'bombs away: bomb count 4 -> 3'", e.logs("bombs away: bomb count 4 -> 3"))

print("== 3. Rearmed, then a second stick")
e.run("BOMBS = 4"); e.frames(1)
check("rearming (count up): no call", len(calls()) == 1)
e.run("BOMBS = 2"); e.frames(1)
check("second stick: a second call", len(calls()) == 2 and len(sounds()) == 2)

print("== 4. No payload data")
e2 = Env(make_root(aircraft=["Mosquito"], sounds={"Mosquito": ["bombs_away.ogg"]})); e2.frames(1)
e2.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e2.frames(3)
check("one log line, no call", len(e2.logs("bombs away: no payload data")) == 1 and not [t for t in e2.out() if "Bombs away" in t])
done()
