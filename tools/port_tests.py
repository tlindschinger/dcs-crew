#!/usr/bin/env python3
"""Port the offline tests of MosquitoCrew v0.44 and HueyCrew v0.02 into
test/mosquito and test/huey of DCSCrew v1.00.

Only paths, file names, the hook version string, the config/log file names and
the config layout (aircraft settings now under config.Mosquito / config["UH-1H"])
are changed. Every other change is listed in CHANGED below (and in the report).
Run from anywhere: python3 tools/port_tests.py <mosquito repo> <huey repo>
"""
import os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
TGT = os.path.normpath(os.path.join(HERE, ".."))

TREE = 'import sys as _s; _s.path.insert(0, os.path.join(HERE, "..", "common")); import tree as _tree; '

# replacements for both suites ({A} = aircraft folder, {OLD} = MosquitoCrew/HueyCrew)
COMMON = [
    ('os.path.join(HERE, "..", "mod", "Scripts")', 'os.path.join(HERE, "..", "..", "mod", "Scripts")'),
    ('HERE + "/../mission/archive/', 'HERE + "/data/'),
    ('HERE + "/../mission/', 'HERE + "/../../mission/'),
    ("'../mission/", "'../../mission/"),
    ('MOD + "/../voice_samples/', 'HERE + "/data/'),
    ('"/Hooks/{OLD}_hook.lua"', '"/Hooks/DCSCrew_hook.lua"'),
    ('HERE + "/../mod/Scripts/{OLD}/Altitude/', 'HERE + "/../../mod/Scripts/DCSCrew/Common/Altitude/'),
    ("'../mod/Scripts/{OLD}/", "'../../mod/Scripts/DCSCrew/Aircraft/{A}/"),
    ('os.path.join(HERE, "..", "mod", "Scripts", "{OLD}", ', 'os.path.join(HERE, "..", "..", "mod", "Scripts", "DCSCrew", "Aircraft", "{A}", '),
    ('os.path.join(MOD, "{OLD}", "Tools", ', 'os.path.join(MOD, "DCSCrew", "Common", "Tools", '),
    ('Scripts/{OLD}/Sounds', 'Scripts/DCSCrew/Aircraft/{A}/Sounds'),
    ('Scripts/{OLD}/mist_4_5_127.lua', 'Scripts/DCSCrew/Common/mist_4_5_127.lua'),
    ('Scripts/{OLD}/NavigatorWindow.dlg', 'Scripts/DCSCrew/Common/CrewWindow.dlg'),
    ('Scripts/{OLD}/StripMap/', 'Scripts/DCSCrew/Common/StripMap/'),
    ('Scripts/{OLD}/', 'Scripts/DCSCrew/Aircraft/{A}/'),
    ('root + "/{OLD}/StripMap/"', 'root + "/DCSCrew/StripMap/"'),
    ('root + "/{OLD}/Maps"', 'root + "/DCSCrew/Maps"'),
    ("--mbtiles-dir Saved Games {OLD}\\\\Maps", "--mbtiles-dir Saved Games DCSCrew\\\\Maps"),
    ("'{OLD}\\\\Maps\"'", "'DCSCrew\\\\Maps\"'"),
    ('/Logs/{OLD}.log', '/Logs/DCSCrew.log'),
    ('/Config/{OLD}Config.lua', '/Config/DCSCrewConfig.lua'),
    ('"Scripts\\\\{OLD}\\\\Sounds\\\\"', '"Scripts\\\\DCSCrew\\\\Aircraft\\\\{A}\\\\Sounds\\\\"'),
]

# aircraft settings live under config.<key> now (SAVED_CONFIG = the saved table)
# (keys a profile's one-time fix or a module writes; a value given flat in a test
# config stays at the top level, where every profile reads it as a fallback)
AIRCRAFT_KEYS = {"mosquito": ["keysV25", "dfDivertFrequency", "refAltFt"], "huey": ["refAltFt"]}

SUITES = {
    "mosquito": dict(
        A="Mosquito", OLD="MosquitoCrew", ver="0.44", luakey="Mosquito",
        extra=[
            ('shutil.copytree(MOD + "/MosquitoCrew", root + "/Scripts/MosquitoCrew")',
             TREE + '_tree.install(root, ["Mosquito"], real_sounds=False)'),
            # the shipped panel file is now found in the DCSCrew folder (first in PANEL_FILES)
            ('"MosquitoAuto v1.2 loaded, panel file found in MosquitoCrew\\\\MosquitoAuto"',
             '"MosquitoAuto v1.2 loaded, panel file found in DCSCrew\\\\Aircraft\\\\Mosquito\\\\MosquitoAuto"'),
            ('"MosquitoCrew\\\\MosquitoAuto\\\\mosquito_bomb_panel.lua"',
             '"DCSCrew\\\\Aircraft\\\\Mosquito\\\\MosquitoAuto\\\\mosquito_bomb_panel.lua"'),
        ],
        per_file={"crew_load_test.py": [
            # the flag numbers moved from the hook into the profile
            ('for f in [MOD + "/Hooks/DCSCrew_hook.lua", ', 'for f in [MOD + "/DCSCrew/Aircraft/Mosquito/profile.lua", ')],
                  "keys_test.py": [
            # the v0.25 Space -> W fix is a Mosquito setting now (config.Mosquito.navKeySelect)
            ('hookM.eval("SAVED_CONFIG.navKeySelect") == "w"', 'hookM.eval("SAVED_CONFIG.Mosquito.navKeySelect") == "w"')],
                  "autopilot_test.py": [
            # spec: in an aircraft without a DCSCrew profile the hotkeys do nothing
            # (MosquitoCrew answered "I can only fly the Mosquito")
            ('check("won\'t fly another type", any("only fly the Mosquito" in m for m in msgs()))',
             'check("another type (no DCSCrew profile): the autopilot hotkey does nothing", not msgs() and any("ignored (no DCSCrew profile for SpitfireLFMkIX)" in l for l in hook.eval("LOG").values()))')]},
        fixtures=[("mission/archive/Mosquito_NavigatorAI_v2.4.lua", "data/Mosquito_NavigatorAI_v2.4.lua"),
                  ("mod/voice_samples/greeting_algenib_intercom.ogg", "data/greeting_algenib_intercom.ogg")]),
    "huey": dict(
        A="UH-1H", OLD="HueyCrew", ver="0.02", luakey="['UH-1H']",
        extra=[
            ('shutil.copytree(MOD + "/HueyCrew", root + "/Scripts/HueyCrew")\n    if not real_sounds:\n        shutil.rmtree(root + "/Scripts/HueyCrew/Sounds"); os.makedirs(root + "/Scripts/HueyCrew/Sounds")',
             TREE + '_tree.install(root, ["UH-1H"], real_sounds=real_sounds)'),
            ('shutil.copytree(MOD + "/HueyCrew", root + "/Scripts/HueyCrew")\nshutil.rmtree(root + "/Scripts/HueyCrew/Sounds"); os.makedirs(root + "/Scripts/HueyCrew/Sounds")',
             TREE + '_tree.install(root, ["UH-1H"], real_sounds=False)'),
        ],
        per_file={"crew_load_test.py": [
            # the flag numbers moved from the hook into the profile
            ('for f in [MOD + "/Hooks/DCSCrew_hook.lua", ', 'for f in [MOD + "/DCSCrew/Aircraft/UH-1H/profile.lua", '),
            ('open(MOD + "/Hooks/DCSCrew_hook.lua", encoding="utf-8").read()))',
             'open(MOD + "/DCSCrew/Aircraft/UH-1H/profile.lua", encoding="utf-8").read()))')]},
        fixtures=[("mod/voice_samples/greeting_algenib_intercom.ogg", "data/greeting_algenib_intercom.ogg")]),
}


def port(suite, src_repo):
    S = SUITES[suite]
    out = os.path.join(TGT, "test", suite)
    if os.path.isdir(out): shutil.rmtree(out)
    shutil.copytree(os.path.join(src_repo, "test"), out,
                    ignore=shutil.ignore_patterns("run_all.sh", "__pycache__"))
    for s, d in S["fixtures"]:
        sp = os.path.join(src_repo, s)
        if not os.path.isfile(sp):   # the Huey repo has no voice samples: take the Mosquito one
            sp = os.path.join(sys.argv[1], s)
        shutil.copy(sp, os.path.join(out, d))
    reps = S["extra"] + [(a.replace("{OLD}", S["OLD"]).replace("{A}", S["A"]),
                          b.replace("{OLD}", S["OLD"]).replace("{A}", S["A"])) for a, b in COMMON]
    reps.append((f'"hook v{S["ver"]} loaded"', '"DCSCrew hook v1.00 loaded"'))   # the log line names the mod now
    reps.append((f"hook v{S['ver']} loaded", "hook v1.00 loaded"))
    reps.append((f"hook v{S['ver']},", "hook v1.00,"))
    for k in AIRCRAFT_KEYS[suite]:
        reps.append((f"SAVED_CONFIG.{k}", f"SAVED_CONFIG{('.' if not S['luakey'].startswith('[') else '')}{S['luakey']}.{k}"))
    for f in sorted(os.listdir(out)):
        p = os.path.join(out, f)
        if not (f.endswith(".py") or f.endswith(".lua")): continue
        s = open(p, encoding="utf-8").read()
        for a, b in reps: s = s.replace(a, b)
        for a, b in SUITES[suite].get("per_file", {}).get(f, []):
            assert a in s, (f, a)
            s = s.replace(a, b)
        open(p, "w", encoding="utf-8").write(s)
    print("ported", suite, "->", out)


if __name__ == "__main__":
    port("mosquito", sys.argv[1])
    port("huey", sys.argv[2])
