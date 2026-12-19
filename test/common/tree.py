# Test helper: install the DCSCrew mod tree (or a part of it) into a temporary
# "Saved Games\DCS" folder, the way the old tests copied Scripts\MosquitoCrew or
# Scripts\HueyCrew. Offline stand-ins only, not DCS.
#
#   install(root, ["Mosquito"])                     Common + Aircraft\Mosquito
#   install(root, ["UH-1H"], real_sounds=False)     Common + Aircraft\UH-1H, empty Sounds folders
#   install(root)                                   everything
import os, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.normpath(os.path.join(HERE, "..", "..", "mod", "Scripts"))   # Scripts\Hooks
SRC = os.path.normpath(os.path.join(HERE, "..", "..", "mod", "Mods", "Services", "DCSCrew"))   # v1.23: the mod root
HOOK_PATH = os.path.join(MOD, "Hooks", "DCSCrew_hook.lua")
ALL = sorted(os.listdir(os.path.join(SRC, "Aircraft")))


def _empty(d):
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(d)


LAYOUTS = {"scripts": ("Scripts", "DCSCrew"),               # v1.22 and older
           "services": ("Mods", "Services", "DCSCrew")}    # v1.23


def install(root, aircraft=None, real_sounds=True, layout="services"):
    """Copy the mod's Common and the given Aircraft\\<type> folders into
    root\\Mods\\Services\\DCSCrew (v1.23; layout="scripts": the old Scripts\\DCSCrew)."""
    aircraft = ALL if aircraft is None else ([aircraft] if isinstance(aircraft, str) else aircraft)
    dst = os.path.join(root, *LAYOUTS[layout])
    os.makedirs(os.path.join(dst, "Aircraft"), exist_ok=True)
    shutil.copytree(os.path.join(SRC, "Common"), os.path.join(dst, "Common"))
    for a in aircraft:
        shutil.copytree(os.path.join(SRC, "Aircraft", a), os.path.join(dst, "Aircraft", a))
    if not real_sounds:
        _empty(os.path.join(dst, "Common", "Sounds"))
        for a in aircraft: _empty(os.path.join(dst, "Aircraft", a, "Sounds"))
    return dst


def sounds(root, aircraft, layout="services"):
    return os.path.join(root, *LAYOUTS[layout], "Aircraft", aircraft, "Sounds") + "/"
