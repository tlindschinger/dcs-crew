# DCSCrew v1.51 (Toni, 26 Dec) offline test: the voice queue's stale rule.
#   - a line waiting more than 6 s (STALE_S) is still dropped ("dropped stale line ...")
#   - the Mosquito's R1155 / T1154 voice lines are queued with keep = 30 s, so "Tuning the T eleven fifty-four,
#     stand by" and "warming up" are not dropped behind the R1155 read-back (DCS log 26 Dec: both dropped)
# Stand-ins only (test/common/env.py), not DCS.
import os
from env import make_root, Env, check, done, TOP
import env as _envmod; _envmod.MISSION_PATH = True

core = open(os.path.join(TOP, "mod/Mods/Services/DCSCrew/Common/DCSCrew_core.lua"), encoding="utf-8").read()
prof = open(os.path.join(TOP, "mod/Mods/Services/DCSCrew/Aircraft/Mosquito/profile.lua"), encoding="utf-8").read()
check("core: a queued line carries keep, the stale check uses it (static)",
      "keep = tonumber(keep)" in core and "(queue[1].keep or STALE_S)" in core)
check("core: C.enqueue / C.enqueueList pass keep on (static)",
      "enqueue = function(name, keep) enqueue(name, P, keep) end" in core and "enqueueList = function(names, keep) enqueueList(names, P, keep) end" in core)
check("Mosquito: the R1155 and T1154 voice lines use RADIO_KEEP_S = 30 (static)",
      "local RADIO_KEEP_S = 30" in prof and prof.count("C.enqueueList(names, RADIO_KEEP_S)") == 2 and "C.enqueue(file, RADIO_KEEP_S)" in prof)

r = make_root(sounds={"Mosquito": ["a.ogg", "b.ogg", "c.ogg", "d.ogg"]})
e = Env(r); e.frames(1)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(3)
e.run("MOSQUITOCREW_VOICE('a'); MOSQUITOCREW_VOICE('b'); MOSQUITOCREW_VOICE('c'); MOSQUITOCREW_VOICE('d')"); e.frames(30)
print("    played:", [n for _, n, _ in e.played()], "dropped:", e.logs("dropped stale line"))
check("an ordinary line waiting past 6 s is still dropped as stale (d.ogg)", e.logs("dropped stale line d.ogg"))
done()
