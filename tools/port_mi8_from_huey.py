#!/usr/bin/env python3
"""One-off (DCSCrew v1.08): the mechanical part of the Mi-8MT copy of the UH-1H
files. Kept for the record, like build_tree_from_sources.py - the outputs were
then edited by hand (header, radio sets, OAT flag, fuel figures, ...), so do NOT
re-run it over the edited files.

  Aircraft/UH-1H/Huey_CopilotAI.lua   -> Aircraft/Mi-8MT/Mi8_CopilotAI.lua
  Aircraft/UH-1H/MagVar/HueyMagVar.lua -> Aircraft/Mi-8MT/MagVar/Mi8MagVar.lua

Flags: the Huey's 8701-9531 block + 1000 = 9701-10531 (the Mosquito has
7701-8531, the Huey 8701-9531; a block at 86xx would overlap the Huey's text
data flags 8732-9531).
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AC = os.path.join(HERE, "..", "mod", "Scripts", "DCSCrew", "Aircraft")
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AC, "Mi-8MT")


def flags(s):
    s = re.sub(r"\b87(\d\d)\b", r"97\1", s)          # 8701-8799 -> 9701-9799
    return re.sub(r"\b9531\b", "10531", s)          # end of the text-data block


COPILOT = [
    ("HUEY_COPILOT_LOADED", "MI8_COPILOT_LOADED"),
    ("HUEYCREW_DF", "MI8CREW_DF"),
    ("HueyCrew_DF_", "Mi8Crew_DF_"),
    ("Scripts\\\\HueyCrew\\\\Tools\\\\", "Scripts\\\\DCSCrew\\\\Common\\\\Tools\\\\"),
    ("HueyMagVar", "Mi8MagVar"),
    ("Scripts\\Hooks\\HueyCrew_hook.lua", "Scripts\\Hooks\\DCSCrew_hook.lua"),
    ("HueyCrew_hook.lua", "DCSCrew_hook.lua"),
    ("HueyCrew", "DCSCrew"),
    ('MATCH = "UH-1H"', 'MATCH = "MI-8MT"'),
    ("in the Huey", "in the Mi-8"),
    ("the Huey's", "the Mi-8's"),
    ("a UH-1H", "a Mi-8MT"),
]
MAGVAR = [
    ("HueyMagVar", "Mi8MagVar"),
    ("Scripts\\HueyCrew\\MagVar\\", "Scripts\\DCSCrew\\Aircraft\\Mi-8MT\\MagVar\\"),
    ("Scripts\\Hooks\\HueyCrew_hook.lua", "Scripts\\Hooks\\DCSCrew_hook.lua"),
    ("HueyCrew", "DCSCrew"),
]


def port(src, dst, reps):
    s = open(src, encoding="utf-8", newline="").read()
    s = flags(s)
    for a, b in reps:
        s = s.replace(a, b)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, "w", encoding="utf-8", newline="").write(s)
    left = [l for l in s.splitlines() if re.search(r"Huey|HUEY|UH-1H|\b87\d\d\b", l)]
    print(dst, "-", len(left), "lines still naming the Huey / 87xx:")
    for l in left: print("   ", l.strip()[:120])


port(os.path.join(AC, "UH-1H", "Huey_CopilotAI.lua"), os.path.join(OUT, "Mi8_CopilotAI.lua"), COPILOT)
port(os.path.join(AC, "UH-1H", "MagVar", "HueyMagVar.lua"), os.path.join(OUT, "MagVar", "Mi8MagVar.lua"), MAGVAR)
