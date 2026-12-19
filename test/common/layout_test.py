# DCSCrew v1.00 offline test (v1.02: core file, MapRadio, 29 sound ids, RESCAN flag): the mod tree (and the release zip, if built).
# Checks the folder layout from SPEC.md, the profile fields the core needs,
# that every .ogg is a real Ogg file (no Git LFS pointer) and that the mission
# copies in mission/ match the shipped ones. Files only, not DCS.
import os, sys, zipfile, lupa.lua51 as L
from env import check, done, tree, TOP

S = tree.SRC                                   # v1.23: mod/Mods/Services/DCSCrew
MODTOP = os.path.normpath(os.path.join(TOP, "mod"))
HOOKS = os.path.join(MODTOP, "Scripts", "Hooks")
REQUIRED = [
    "../../../Scripts/Hooks/DCSCrew_hook.lua", "Common/DCSCrew_loader.lua",
    "Common/DCSCrew_core.lua", "Common/Radio/MapRadio.lua", "Common/Sounds/we_hit.ogg",
    "Common/CrewWindow.dlg", "Common/README.txt", "Common/mist_4_5_127.lua", "Common/Altitude/RefAlt.lua",
    "Common/StripMap/StripMap.lua", "Common/StripMap/StripMapWindow.dlg", "Common/StripMap/stripmap.py",
    "Common/StripMap/ClockWindow.dlg",                                     # v1.28: the clock window
    "Common/StripMap/StripMap helper.pyw", "Common/Wheel/wheel_0.png", "Common/Tools/Add beacon sound.pyw",
    "Common/Tools/Y_morse_code.ogg",
    "Aircraft/Mosquito/profile.lua", "Aircraft/Mosquito/Mosquito_NavigatorAI.lua", "Aircraft/Mosquito/Radio/R1155.lua",
    "Aircraft/Mosquito/Radio/T1154.lua", "Aircraft/Mosquito/Autopilot/AltHold.lua", "Aircraft/Mosquito/Fuel/Tanks.lua",
    "Aircraft/Mosquito/MosquitoAuto/MosquitoAuto.lua", "Aircraft/Mosquito/MosquitoAuto/MosquitoMagVar.lua",
    "Aircraft/Mosquito/MosquitoAuto/mosquito_bomb_panel.lua",
    "Aircraft/UH-1H/profile.lua", "Aircraft/UH-1H/Huey_CopilotAI.lua", "Aircraft/UH-1H/Radio/HueyRadios.lua",
    "Aircraft/UH-1H/Crew/CrewCalls.lua", "Aircraft/UH-1H/MagVar/HueyMagVar.lua",
    # v1.08: Mi-8MTV2
    "Aircraft/Mi-8MT/profile.lua", "Aircraft/Mi-8MT/Mi8_CopilotAI.lua", "Aircraft/Mi-8MT/Radio/Mi8Radios.lua",
    "Aircraft/Mi-8MT/Crew/CrewCalls.lua", "Aircraft/Mi-8MT/MagVar/Mi8MagVar.lua",
    # v1.10: OH-6A Cayuse (community mod)
    "Aircraft/OH-6A/profile.lua", "Aircraft/OH-6A/OH6_CopilotAI.lua", "Aircraft/OH-6A/Radio/OH6Radios.lua",
    "Aircraft/OH-6A/Crew/CrewCalls.lua", "Aircraft/OH-6A/MagVar/OH6MagVar.lua",
    "Aircraft/OH-6A/Radio/OH6ModDefs.lua",                                 # v1.35: the mod's own device ids
    # v1.23: DCS Options > Special page, the Python that comes with DCSCrew, the Python installer
    "entry.lua", "Options/optionsDb.lua", "Options/options.dlg", "Options/optionsData.lua",
    "Common/Options/SpecialDefs.lua", "Common/Options/SpecialPage.lua", "Common/StripMap/selftest.py",
    "Python/pythonw.exe", "Python/python.exe", "Python/python312.zip", "Python/python312._pth", "Python/_sqlite3.pyd",
    "Python/sqlite3.dll", "Python/LICENSE.txt", "Python/README.txt", "Python/Lib/site-packages/PIL/Image.py",
    "Install Python for DCSCrew.bat",
    "Common/StripMap/leftover_cmd.py", "Python/_ctypes.pyd",                # v1.37: closes the cmd.exe DCS left open
    "Set up autoexec.cfg for DCSCrew.bat",                                 # v1.39: the mission bridge's two lines
]

print("== 1. Layout")
missing = [p for p in REQUIRED if not os.path.isfile(os.path.join(S, p))]
check("all files from the SPEC layout present", not missing)
if missing: print("    missing:", missing)
check("Sounds folders: Common, Mosquito, UH-1H, Mi-8MT, OH-6A", all(os.path.isdir(os.path.join(S, p, "Sounds"))
      for p in ["Common", "Aircraft/Mosquito", "Aircraft/UH-1H", "Aircraft/Mi-8MT", "Aircraft/OH-6A"]))
check("no old hooks or old folders in the tree", not os.path.exists(os.path.join(MODTOP, "Scripts", "MosquitoCrew"))
      and not os.path.exists(os.path.join(MODTOP, "Scripts", "HueyCrew"))
      and sorted(os.listdir(HOOKS)) == ["DCSCrew_hook.lua"])
# v1.23: two folders, copied into Saved Games\DCS (merge): Mods\Services\DCSCrew and Scripts\Hooks
check("v1.23: mod/ is Mods + Scripts", sorted(os.listdir(MODTOP)) == ["Mods", "Scripts"])
check("v1.23: mod/Scripts holds only Hooks (no Scripts/DCSCrew)", sorted(os.listdir(os.path.join(MODTOP, "Scripts"))) == ["Hooks"])
check("v1.23: mod/Mods holds only Services/DCSCrew", sorted(os.listdir(os.path.join(MODTOP, "Mods"))) == ["Services"]
      and sorted(os.listdir(os.path.join(MODTOP, "Mods", "Services"))) == ["DCSCrew"])
_hook = open(os.path.join(HOOKS, "DCSCrew_hook.lua"), encoding="utf-8").read()
check("v1.23: the hook is a small loader (< 200 lines, runs Common\\DCSCrew_loader.lua)",
      _hook.count("\n") < 200 and "DCSCrew_loader.lua" in _hook and "setUserCallbacks(" not in _hook.split("----------------------------------------------------------------")[-1])

# v1.39 (Toni, 18 Dec): the autoexec.cfg set-up .bat (static checks; it runs on Windows only)
_bat = open(os.path.join(S, "Set up autoexec.cfg for DCSCrew.bat"), "rb").read()
_bt = _bat.decode("ascii")
_ps = _bt[_bt.rindex("#== PowerShell =="):]
check("v1.39: autoexec .bat: ASCII, CRLF only", b"\r\n" in _bat and _bat.count(b"\n") == _bat.count(b"\r\n"))
check("v1.39: autoexec .bat: the PowerShell part starts at its marker (the cmd line builds it from two halves)",
      _bt.count("#== PowerShell ==") == 1 and "'#== Power' + 'Shell =='" in _bt)
check("v1.39: autoexec .bat: Saved Games known folder (shell:SavedGames, then the registry), DCS and DCS.openbeta",
      "shell:SavedGames" in _ps and "4C5C32FF-BB9D-43B0-B5B4-2D72E54EAAA4" in _ps and "'DCS', 'DCS.openbeta'" in _ps)
check("v1.39: autoexec .bat: needs server and mission, backs up to .bak (numbered if taken), no BOM, waits for a key",
      "$needed = @('server', 'mission')" in _ps and '"$file.bak"' in _ps and "UTF8Encoding($false)" in _ps
      and "pause >nul" in _bt and "Restart DCS" in _ps)

check("v1.23: no __pycache__ in the mod tree", not [d for d, ds, _ in os.walk(MODTOP) if "__pycache__" in ds])

print("== 2. Profiles have what the core needs")
lua = L.LuaRuntime(unpack_returned_tuples=True)
NEED = ["key", "label", "crew", "missionVersion", "missionGlobal", "voiceGlobal", "dfGlobal", "verFormat",
        "textData", "flags", "soundIds", "configDefaults", "stripMap", "match", "create"]
FLAGS = ["RESCAN", "SOUND", "MIST", "NAV", "PRESENT", "NAVVER", "TEXT_ACK", "TEXT_SEQ", "TEXT_LEN", "MENU_CMD", "MENU_RESEND"]
used = {}
for a in ["Mosquito", "UH-1H", "Mi-8MT", "OH-6A"]:
    P = lua.execute(open(os.path.join(S, "Aircraft", a, "profile.lua"), encoding="utf-8").read())
    check(f"{a}: profile fields", all(P[k] is not None for k in NEED))
    check(f"{a}: flags", all(P.flags[k] is not None for k in FLAGS))
    n_ids = 29 if a == "Mosquito" else 31     # v1.11: 30 / 31 pedal calls (sideslip monitor, copilots)
    check(f"{a}: {n_ids} sound ids (29 = we_hit.ogg)", len(P.soundIds) == n_ids and P.soundIds[29] == "we_hit.ogg")
    if a != "Mosquito":
        check(f"{a}: 30 = cp_pedal_right.ogg, 31 = cp_pedal_left.ogg", P.soundIds[30] == "cp_pedal_right.ogg" and P.soundIds[31] == "cp_pedal_left.ogg")
    check(f"{a}: RESCAN flag", P.flags.RESCAN == {"Mosquito": "7715", "UH-1H": "8715", "Mi-8MT": "9715", "OH-6A": "10715"}[a])
    for k in FLAGS: used.setdefault(P.flags[k], []).append(a)
check("no flag number shared by the profiles", all(len(v) == 1 for v in used.values()))
# v1.08: the text-data blocks (textData .. textData + 799) don't overlap another profile's flags
blocks = {}
for a in ["Mosquito", "UH-1H", "Mi-8MT", "OH-6A"]:
    P = lua.execute(open(os.path.join(S, "Aircraft", a, "profile.lua"), encoding="utf-8").read())
    nums = [int(P.flags[k]) for k in P.flags] + [int(P.textData), int(P.textData) + 799]
    blocks[a] = (min(nums), max(nums))
print("    flag blocks:", blocks)
check("flag blocks (incl. text data) don't overlap", all(blocks[a][1] < blocks[b][0] or blocks[b][1] < blocks[a][0]
      for a in blocks for b in blocks if a < b))

print("== 3. Sounds are real Ogg files")
bad = []
n = 0
for d, _, files in os.walk(S):
    for f in files:
        if f.lower().endswith(".ogg"):
            n += 1
            with open(os.path.join(d, f), "rb") as fh: head = fh.read(64)
            if not head.startswith(b"OggS") or b"git-lfs" in head: bad.append(os.path.join(d, f))
print("    .ogg files:", n)
check("every .ogg starts with OggS (no LFS pointers)", n > 0 and not bad)
check("Common\\Sounds has the shared clips", len([f for f in os.listdir(os.path.join(S, "Common", "Sounds")) if f.endswith(".ogg")]) > 100)

print("== 4. mission/ copies match the shipped crew scripts")
for a, f in [("Mosquito", "Mosquito_NavigatorAI.lua"), ("UH-1H", "Huey_CopilotAI.lua"), ("Mi-8MT", "Mi8_CopilotAI.lua"),
             ("OH-6A", "OH6_CopilotAI.lua")]:
    check(f"mission/{f} == Aircraft/{a}/{f}", open(os.path.join(TOP, "mission", f), "rb").read()
          == open(os.path.join(S, "Aircraft", a, f), "rb").read())

print("== 5. Release zip (if built)")
Z = os.path.normpath(os.path.join(TOP, "..", "..", "..", "DCSCrew_v1.24.zip"))
Z = os.environ.get("DCSCREW_ZIP", Z)
if os.path.isfile(Z):
    z = zipfile.ZipFile(Z)
    names = z.namelist()
    # v1.23: two folders: Mods/ (Mods/Services/DCSCrew, the mod) and Scripts/ (Scripts/Hooks, the loader)
    check("zip: top level is Mods/ and Scripts/", sorted({x.split("/")[0] for x in names}) == ["Mods", "Scripts"])
    check("zip: no Scripts/DCSCrew (v1.23: the mod is in Mods/Services/DCSCrew)", not [x for x in names if x.startswith("Scripts/DCSCrew")])
    roots = [r for r in ["Mods/Services/DCSCrew/"] if r + "Common/DCSCrew_core.lua" in names and r + "entry.lua" in names]
    check("zip: hook + both profiles", roots and all(x in names for x in ["Scripts/Hooks/DCSCrew_hook.lua",
          roots[0] + "Aircraft/Mosquito/profile.lua", roots[0] + "Aircraft/UH-1H/profile.lua"]))
    oggs = [x for x in names if x.lower().endswith(".ogg")]
    check("zip: every .ogg is real (OggS)", oggs and all(z.read(x)[:4] == b"OggS" for x in oggs))
    tree_files = sorted(os.path.relpath(os.path.join(d, f), MODTOP).replace(os.sep, "/")
                        for d, _, fs in os.walk(MODTOP) for f in fs)
    check("zip: same files as mod/", sorted(x for x in names if not x.endswith("/")) == tree_files)
    exe = [x for x in names if x.lower().endswith((".exe", ".dll", ".pyd"))]
    check("zip: the bundled Python's binaries are real (MZ, no LFS pointers)", all(z.read(x)[:2] == b"MZ" for x in exe))
    print("    zip:", Z, len(names), "entries,", len(oggs), "sounds")
else:
    print("    (no zip at " + Z + " - skipped)")

done()
