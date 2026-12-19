# DCSCrew v1.00 offline test: first-run config migration.
# Config\MosquitoCrewConfig.lua and/or Config\HueyCrewConfig.lua -> Config\DCSCrewConfig.lua
# (shared settings at the top, aircraft settings in config.Mosquito / config["UH-1H"]);
# the old files are left in place and logged. Stand-ins only (test/common/env.py), not DCS.
import os
from env import make_root, Env, check, done, put

MOSQ_OLD = '''config = { hotkey = "Ctrl+Shift+k", volume = 60, onlyInMosquito = true, menuStyle = "wheel",
  keysV25 = true, navKeySelect = "w", dfDivertFrequency = 6.5, stripMapSpeed = 220,
  r1155SeatSwitch = false, refAltFt = 4000, stripMapMbtiles = [[E:\\Maps\\normandy.mbtiles]] }
'''
HUEY_OLD = '''config = { hotkey = "Ctrl+Shift+h", volume = 40, onlyInHuey = false, menuStyle = "boxes",
  navKeySelect = "space", dfDivertFrequency = 400, stripMapSpeed = 80, loadMagVar = false,
  terrainsFolder = [[D:\\DCS\\Mods\\terrains]], refAltFt = 1500 }
'''

def cfg(e): return e.ev("SAVED_CONFIG")

print("== 1. Only MosquitoCrewConfig.lua")
r = make_root(); put(r + "/Config/MosquitoCrewConfig.lua", MOSQ_OLD)
e = Env(r); e.frames(1)
c = cfg(e)
check("log: migrated MosquitoCrewConfig.lua, old file left",
      e.logs("config: migrated Config\\MosquitoCrewConfig.lua into Config\\DCSCrewConfig.lua ([Mosquito] settings; the old file is left in place)"))
check("no Huey migration line", not e.logs("HueyCrewConfig.lua into"))
check("DCSCrewConfig.lua written", e.config_file() is not None and "Mosquito" in e.config_file())
check("old file unchanged", open(r + "/Config/MosquitoCrewConfig.lua").read() == MOSQ_OLD)
check("shared settings at the top: hotkey, volume, stripMapMbtiles (v1.23: menuStyle dropped)",
      c.hotkey == "Ctrl+Shift+k" and c.volume == 60 and c.menuStyle is None and c.stripMapMbtiles.endswith("normandy.mbtiles"))
check("Mosquito settings in config.Mosquito", c.Mosquito.onlyInMosquito is True and c.Mosquito.dfDivertFrequency == 6.5
      and c.Mosquito.stripMapSpeed == 220 and c.Mosquito.r1155SeatSwitch is False and c.Mosquito.refAltFt == 4000)
check("UH-1H gets its defaults", c["UH-1H"].onlyInHuey is True and c["UH-1H"].dfDivertFrequency == 350
      and c["UH-1H"].stripMapSpeed == 90 and c["UH-1H"].loadMagVar is True)
check("hotkey from the old file is used", "Ctrl+Shift+k" in e.hot())

print("== 2. Only HueyCrewConfig.lua")
r = make_root(); put(r + "/Config/HueyCrewConfig.lua", HUEY_OLD)
e = Env(r); e.frames(1)
c = cfg(e)
check("log: migrated HueyCrewConfig.lua",
      e.logs("config: migrated Config\\HueyCrewConfig.lua into Config\\DCSCrewConfig.lua ([UH-1H] settings; the old file is left in place)"))
check("old file unchanged", open(r + "/Config/HueyCrewConfig.lua").read() == HUEY_OLD)
check("shared from the Huey file: hotkey, volume, navKeySelect space kept (no Mosquito v0.25 fix)",
      c.hotkey == "Ctrl+Shift+h" and c.volume == 40 and c.navKeySelect == "space")
check("Huey settings in config['UH-1H']", c["UH-1H"].onlyInHuey is False and c["UH-1H"].dfDivertFrequency == 400
      and c["UH-1H"].stripMapSpeed == 80 and c["UH-1H"].loadMagVar is False and c["UH-1H"].refAltFt == 1500
      and c["UH-1H"].terrainsFolder.endswith("terrains"))
check("loadMagVar = false honoured at hook load (read from the old file)", e.logs("MagVar: not loaded (loadMagVar = false)"))
check("Mosquito: fresh defaults, v0.25 keys already done (W selects)", c.Mosquito.keysV25 is True
      and c.Mosquito.stripMapSpeed == 240 and c.Mosquito.dfDivertFrequency == 5.5 and c.Mosquito.onlyInMosquito is False)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(2)
check("Mosquito sees Space as select key (shared value from the Huey file; the v0.25 fix is only for old Mosquito configs)",
      "menu keys a/d/s/space" in e.logs("hotkeys:")[-1])

print("== 3. Both old files")
r = make_root()
put(r + "/Config/MosquitoCrewConfig.lua", MOSQ_OLD); put(r + "/Config/HueyCrewConfig.lua", HUEY_OLD)
e = Env(r); e.frames(1)
c = cfg(e)
check("both migration lines", e.logs("migrated Config\\MosquitoCrewConfig.lua") and e.logs("migrated Config\\HueyCrewConfig.lua"))
check("shared top = the first profile's (Mosquito) values", c.hotkey == "Ctrl+Shift+k" and c.volume == 60 and c.menuStyle is None)
check("Huey's different shared values kept for the Huey", c["UH-1H"].hotkey == "Ctrl+Shift+h" and c["UH-1H"].volume == 40
      and c["UH-1H"].menuStyle is None and c["UH-1H"].navKeySelect == "space")   # v1.23: menuStyle "boxes" dropped
check("Mosquito has no copies of equal values", c.Mosquito.hotkey is None and c.Mosquito.volume is None)
check("each aircraft keeps its own settings", c.Mosquito.refAltFt == 4000 and c["UH-1H"].refAltFt == 1500
      and c.Mosquito.dfDivertFrequency == 6.5 and c["UH-1H"].dfDivertFrequency == 400)
e.run("HANDLER.onMissionLoadEnd(); TYPE = 'MosquitoFBMkVI'"); e.frames(2)
check("in the Mosquito: window hotkey Ctrl+Shift+k, volume 60", "window Ctrl+Shift+k" in e.logs("hotkeys:")[-1])
e.run("TYPE = 'UH-1H'"); e.frames(2)
check("in the Huey: window hotkey Ctrl+Shift+h (as in HueyCrew), Space selects",
      "window Ctrl+Shift+h" in e.logs("hotkeys:")[-1] and "menu keys a/d/s/space" in e.logs("hotkeys:")[-1])
e.press("Ctrl+Shift+h"); e.frames(1.2)
check("Huey window shows volume 40 %", e.shown() and "Volume 40%" in e.text())

print("== 4. Second start: DCSCrewConfig.lua is used, no new migration")
open(r + "/Config/MosquitoCrewConfig.lua", "w").write('config = { hotkey = "Ctrl+Shift+z" }\n')
e2 = Env(r); e2.frames(1)
check("no migration line", not e2.logs("config: migrated"))
check("hotkey still Ctrl+Shift+k", "Ctrl+Shift+k" in e2.hot() and "Ctrl+Shift+z" not in e2.hot())
check("old files still there", os.path.isfile(r + "/Config/MosquitoCrewConfig.lua") and os.path.isfile(r + "/Config/HueyCrewConfig.lua"))

print("== 5. No old files: fresh config")
r = make_root()
e = Env(r); e.frames(1)
c = cfg(e)
check("no migration line", not e.logs("config: migrated"))
check("defaults: hotkey Ctrl+Shift+n, both aircraft tables", c.hotkey == "Ctrl+Shift+n" and c.Mosquito.keysV25 is True
      and c["UH-1H"].onlyInHuey is True and c.Mosquito.onlyInMosquito is False)
check("the old v0.25 / v0.11 fixes don't touch a fresh UH-1H", c["UH-1H"].keysV25 is None and c["UH-1H"].dfDivertFrequency == 350)

print("== 6. Old Mosquito file from before v0.25 / v0.11: the one-time fixes run on the Mosquito settings")
r = make_root(); put(r + "/Config/MosquitoCrewConfig.lua", 'config = { navKeySelect = "space", dfDivertFrequency = 350 }\n')
e = Env(r); e.frames(1)
c = cfg(e)
check("Mosquito: Space -> W once, 350 -> 5.5 Mc/s", c.Mosquito.navKeySelect == "w" and c.Mosquito.keysV25 is True
      and c.Mosquito.dfDivertFrequency == 5.5)
check("UH-1H not affected (its default 350 kHz)", c["UH-1H"].dfDivertFrequency == 350 and c["UH-1H"].navKeySelect is None)

done()
