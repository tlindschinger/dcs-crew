# One-off: builds mod/Scripts/DCSCrew from the shipped MosquitoCrew v0.44 and HueyCrew v0.02 trees.
# Kept for the record; the files it copies are then edited by hand (hook, profiles, StripMap, ...).
import os, shutil, filecmp, sys
SRC = sys.argv[1] if len(sys.argv) > 1 else "/home/user/workspace/dcscrew_src"
DST = sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mod", "Scripts", "DCSCrew")
MQ = SRC + "/mosquito_v0.44/Scripts/MosquitoCrew"
HU = SRC + "/huey_v0.02/Scripts/HueyCrew"
# Navigator voice set from the MosquitoCrew repo (the shipped mod zip leaves it to a separate download)
NAVSET = sys.argv[3] if len(sys.argv) > 3 else "/home/user/workspace/projects/dcs-mosquito-navigator-yq84pCLISCGkrGbkAU8bvg/files/mod/voice_set_algenib"
def cp(a, b):
    os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b)
C = DST + "/Common"; M = DST + "/Aircraft/Mosquito"; H = DST + "/Aircraft/UH-1H"
for f in ["mist_4_5_127.lua", "Altitude/RefAlt.lua"]: cp(MQ + "/" + f, C + "/" + f)
for d in ["StripMap", "Wheel"]:
    for f in os.listdir(MQ + "/" + d): cp(MQ + "/" + d + "/" + f, C + "/" + d + "/" + f)
cp(MQ + "/Tools/Add beacon sound.pyw", C + "/Tools/Add beacon sound.pyw")
cp(MQ + "/Tools/Y_morse_code.ogg", C + "/Tools/Y_morse_code.ogg")
cp(MQ + "/NavigatorWindow.dlg", C + "/CrewWindow.dlg")
for f in ["Mosquito_NavigatorAI.lua", "Radio/R1155.lua", "Radio/T1154.lua", "Autopilot/AltHold.lua", "Fuel/Tanks.lua",
          "MosquitoAuto/MosquitoAuto.lua", "MosquitoAuto/MosquitoMagVar.lua", "MosquitoAuto/mosquito_bomb_panel.lua", "MosquitoAuto/README.txt"]:
    cp(MQ + "/" + f, M + "/" + f)
for f in ["Huey_CopilotAI.lua", "Radio/HueyRadios.lua", "Crew/CrewCalls.lua", "MagVar/HueyMagVar.lua"]:
    cp(HU + "/" + f, H + "/" + f)
# sounds: a base clip goes to Common when it is byte-identical in both mods (Mosquito = shipped Sounds
# plus the Navigator voice set); volNN copies differ between the mods: see below
mq = {f: MQ + "/Sounds/" + f for f in os.listdir(MQ + "/Sounds") if f.endswith(".ogg")}
mq.update({f: NAVSET + "/" + f for f in os.listdir(NAVSET) if f.endswith(".ogg") and f not in mq})
hu = {f: HU + "/Sounds/" + f for f in os.listdir(HU + "/Sounds") if f.endswith(".ogg")}
common = sorted(f for f in mq if f in hu and filecmp.cmp(mq[f], hu[f], shallow=False))
for f in common: cp(hu[f], C + "/Sounds/" + f)
for f in os.listdir(MQ + "/Sounds"):
    if f.endswith(".ogg") and f not in common: cp(MQ + "/Sounds/" + f, M + "/Sounds/" + f)
for f in hu:
    if f not in common: cp(hu[f], H + "/Sounds/" + f)
for v in ["vol20", "vol40", "vol60", "vol80"]:
    for f in os.listdir(MQ + "/Sounds/" + v): cp(MQ + "/Sounds/" + v + "/" + f, M + "/Sounds/" + v + "/" + f)
    for f in os.listdir(HU + "/Sounds/" + v):
        # a Common clip's volume copy goes to Common\Sounds\volNN unless the Mosquito has its own
        # (different) copy; the UH-1H reads its own volNN folder first, then Common's: no change
        if f in common and not os.path.isfile(MQ + "/Sounds/" + v + "/" + f):
            cp(HU + "/Sounds/" + v + "/" + f, C + "/Sounds/" + v + "/" + f)
        else:
            cp(HU + "/Sounds/" + v + "/" + f, H + "/Sounds/" + v + "/" + f)
cp(MQ + "/Sounds/README.txt", M + "/Sounds/README.txt"); cp(HU + "/Sounds/README.txt", H + "/Sounds/README.txt")
print("common clips:", len(common), "Mosquito base:", len(os.listdir(M + "/Sounds")), "UH-1H base:", len([f for f in os.listdir(H + "/Sounds") if f.endswith(".ogg")]))
