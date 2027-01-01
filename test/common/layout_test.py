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
    "Aircraft/Mosquito/Radio/T1154.lua", "Aircraft/Mosquito/Autopilot/AltHold.lua", "Aircraft/Mosquito/Fuel/Tanks.lua", "Aircraft/Mosquito/Engine/Limits.lua",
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
    "Set up autoexec.cfg for DCSCrew.bat",                                 # v1.40: userhooks + server lists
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
check("v1.58: mod/ is DCSCrew (Maps folder with its note) + Mods + Scripts", sorted(os.listdir(MODTOP)) == ["DCSCrew", "Mods", "Scripts"]
      and sorted(os.listdir(os.path.join(MODTOP, "DCSCrew"))) == ["DCSCrew_Manual.pdf", "Maps"]
      and os.listdir(os.path.join(MODTOP, "DCSCrew", "Maps")) == ["Put MBTiles map files here.txt"])
check("v1.23: mod/Scripts holds only Hooks (no Scripts/DCSCrew)", sorted(os.listdir(os.path.join(MODTOP, "Scripts"))) == ["Hooks"])
check("v1.23: mod/Mods holds only Services/DCSCrew", sorted(os.listdir(os.path.join(MODTOP, "Mods"))) == ["Services"]
      and sorted(os.listdir(os.path.join(MODTOP, "Mods", "Services"))) == ["DCSCrew"])
_hook = open(os.path.join(HOOKS, "DCSCrew_hook.lua"), encoding="utf-8").read()
check("v1.23: the hook is a small loader (< 200 lines, runs Common\\DCSCrew_loader.lua)",
      _hook.count("\n") < 200 and "DCSCrew_loader.lua" in _hook and "setUserCallbacks(" not in _hook.split("----------------------------------------------------------------")[-1])

import re as _re
_re_bad = _re.compile(r"powershell|invoke-|downloadfile|bitsadmin|certutil|-encodedcommand", _re.I)
# v1.39 (Toni, 18 Dec): the autoexec.cfg set-up .bat. v1.58 (Toni, 31 Dec: Defender removed the GitHub zip as a
# trojan): no PowerShell any more; the .bat runs Common\Tools\setup_autoexec.py with the bundled Python
_bat = open(os.path.join(S, "Set up autoexec.cfg for DCSCrew.bat"), "rb").read()
_bt = _bat.decode("ascii")
check("v1.39: autoexec .bat: ASCII, CRLF only", b"\r\n" in _bat and _bat.count(b"\n") == _bat.count(b"\r\n"))
check("v1.58: no .bat in the mod uses PowerShell, Invoke-* or a download",
      not [f for f in os.listdir(S) if f.lower().endswith(".bat") and
           _re_bad.search(open(os.path.join(S, f), encoding="ascii").read())])
check("v1.58: autoexec .bat runs setup_autoexec.py with the bundled Python (isolated), then py -3, else shows the lines; waits for a key",
      r'set "SCRIPT=%HERE%Common\Tools\setup_autoexec.py"' in _bt and r'set "PY=%HERE%Python\python.exe"' in _bt
      and '"%PY%" -I -B "%SCRIPT%" --from "%HERE%."' in _bt and 'py -3 -I -B "%SCRIPT%"' in _bt
      and 'table.insert(net.allow_dostring_in, "server")' in _bt and "pause >nul" in _bt)
_labels = set(_re.findall(r"^:(\w+)", _bt, _re.M)); _gotos = set(_re.findall(r"goto :?(\w+)", _bt, _re.I)) - {"eof"}
check("v1.58: autoexec .bat: every goto has its label, parentheses balanced",
      _gotos <= _labels and _bt.count("(") == _bt.count(")"))
import subprocess as _sp, tempfile as _tf, shutil as _sh
import lupa.lua51 as _L
_SCR = os.path.join(S, "Common", "Tools", "setup_autoexec.py")
check("v1.58: setup_autoexec.py is there", os.path.isfile(_SCR))
def _run(sg):
    return _sp.run([sys.executable, "-I", "-B", _SCR, "--saved-games", sg], capture_output=True, text=True, timeout=60)
def _vals(text, l):
    lr = _L.LuaRuntime(); lr.execute(text); return list(lr.eval("net." + l + " or {}").values())
TONI = 'if not net then net = {} end\nnet.allow_unsafe_api = { "userhooks", }\nnet.allow_dostring_in = { "server", }\n'
for _name, _text, _changed in (
        ("missing file", None, True), ("empty file", "", True),
        ("only export allowed", 'net = { allow_dostring_in = { "export" } }\n', True),
        ("Toni's file without server", 'if not net then net = {} end\r\nnet.allow_unsafe_api = { "userhooks", }\r\nnet.allow_dostring_in = { "mission", }\r\n', True),
        ("commented-out server, old call form", 'net.allow_unsafe_api = { "userhooks" }\nnet.allow_dostring_in = { -- "server",\n}\nnet.allow_dostring_in("server")\n', None),
        ("Toni's autoexec.cfg (both lists)", TONI, False)):
    _sg = _tf.mkdtemp(); os.makedirs(os.path.join(_sg, "DCS", "Config"))
    _f = os.path.join(_sg, "DCS", "Config", "autoexec.cfg")
    if _text is not None: open(_f, "wb").write(_text.encode())
    if _name.startswith("commented"):   # not valid Lua: only the reader is checked
        sys.dont_write_bytecode = True      # no __pycache__ in the mod tree
        _sys = __import__("importlib.util").util
        _spec = _sys.spec_from_file_location("sa", _SCR); _m = _sys.module_from_spec(_spec); _spec.loader.exec_module(_m)
        check("v1.58: " + _name + " -> server missing", "allow_dostring_in/server" not in _m.allowed(_text))
        _sh.rmtree(_sg); continue
    _r = _run(_sg); _new = open(_f, "rb").read().decode()
    _bak = os.path.isfile(_f + ".bak")
    ok = _r.returncode == 0 and "userhooks" in _vals(_new, "allow_unsafe_api") and "server" in _vals(_new, "allow_dostring_in")
    ok = ok and ("export" not in (_text or "") or "export" in _vals(_new, "allow_dostring_in"))
    ok = ok and ("mission" not in (_text or "") or "mission" in _vals(_new, "allow_dostring_in"))
    if _changed:
        ok = ok and _new.startswith(_text or "") and _bak == (_text is not None) and not _new.startswith("\ufeff")
        ok = ok and ("\r\n" in _new) == ("\r\n" in (_text or "\r\n"))     # keeps the file's line ends (new: CRLF)
    else:
        ok = ok and _new == _text and not _bak and "nothing changed" in _r.stdout
    _r2 = _run(_sg)
    ok = ok and open(_f, "rb").read().decode() == _new and "nothing changed" in _r2.stdout   # safe to run twice
    check("v1.58: setup_autoexec.py on " + _name + ": valid Lua, both values, others kept, backup, run twice = no change", ok)
    if not ok: print(_r.stdout, _r.stderr, repr(_new))
    _sh.rmtree(_sg)
_sg = _tf.mkdtemp(); os.makedirs(os.path.join(_sg, "DCS", "Config")); os.makedirs(os.path.join(_sg, "DCS.openbeta"))
_f = os.path.join(_sg, "DCS", "Config", "autoexec.cfg"); open(_f, "w").write("x = 1\n"); open(_f + ".bak", "w").write("old")
_r = _run(_sg)
check("v1.58: DCS and DCS.openbeta both done; .bak taken -> .bak1",
      os.path.isfile(_f + ".bak1") and open(_f + ".bak").read() == "old"
      and os.path.isfile(os.path.join(_sg, "DCS.openbeta", "Config", "autoexec.cfg")))
_sh.rmtree(_sg)
_sg = _tf.mkdtemp(); _r = _run(_sg)
check("v1.58: no DCS folder -> says so, exit 1", _r.returncode == 1 and "No DCS folder found" in _r.stdout)
_sh.rmtree(_sg)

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
    check("zip: top level is DCSCrew/, Mods/ and Scripts/ (v1.58: DCSCrew/Maps)", sorted({x.split("/")[0] for x in names}) == ["DCSCrew", "Mods", "Scripts"]
          and "DCSCrew/Maps/Put MBTiles map files here.txt" in names)
    check("v1.60: zip has the manual as DCSCrew/DCSCrew_Manual.pdf (a real PDF, over 1 MB)",
          "DCSCrew/DCSCrew_Manual.pdf" in names and z.read("DCSCrew/DCSCrew_Manual.pdf")[:5] == b"%PDF-"
          and z.getinfo("DCSCrew/DCSCrew_Manual.pdf").file_size > 1000000)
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
