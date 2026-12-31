"""DCSCrew v1.58: makes sure autoexec.cfg lets the DCSCrew mission bridge in.

Run by "Set up autoexec.cfg for DCSCrew.bat" with the Python that comes with DCSCrew
(before v1.58 this was PowerShell inside the .bat, which Windows Defender took for a trojan).

It needs
    "userhooks" in net.allow_unsafe_api   and   "server" in net.allow_dostring_in
(DCS 2.9.18 and later: both are lists, for example
    net.allow_unsafe_api = { "userhooks", }
    net.allow_dostring_in = { "server", } )
They give F10 map marks, signal flares, DF beacons and hit calls in single player and as host.
"mission" is not needed.
  1. Finds your Saved Games folder (also when it was moved to another drive) and in it
     DCS and DCS.openbeta (each one that exists).
  2. Creates Config\\autoexec.cfg if it is missing. An existing one is copied to
     autoexec.cfg.bak first (autoexec.cfg.bak1, .bak2 ... if that name is taken).
  3. Adds only what is missing, at the end, with table.insert - your own lists and every
     other line stay as they are. Safe to run twice.
Nothing else is changed.

Usage: setup_autoexec.py [--saved-games FOLDER] [--from FOLDER_OF_THE_BAT]
"""
import os
import re
import shutil
import sys

NEEDED = (("allow_unsafe_api", "userhooks"), ("allow_dostring_in", "server"))
HEADER = "-- added by DCSCrew (Set up autoexec.cfg for DCSCrew.bat)"
SAVED_GAMES_GUID = "{4C5C32FF-BB9D-43B0-B5B4-2D72E54EAAA4}"


def saved_games_from_registry():
    try:
        import winreg
    except ImportError:
        return None
    try:
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                           r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders")
        v, _ = winreg.QueryValueEx(k, SAVED_GAMES_GUID)
        p = os.path.expandvars(v)
        return p if os.path.isdir(p) else None
    except OSError:
        return None


def saved_games_from_bat(bat_dir):
    # the .bat is in <Saved Games>\DCS\Mods\Services\DCSCrew
    if not bat_dir:
        return None
    p = os.path.abspath(os.path.join(bat_dir, "..", "..", "..", ".."))
    return p if os.path.isdir(p) else None


def allowed(text):
    """{"list/value"} for every value in a net.<list> = { ... } table or a
    table.insert(net.<list>, "value") (text after "--" is a comment)."""
    code = "\n".join(re.sub(r"--.*$", "", line) for line in re.split(r"\r?\n", text))
    found = set()
    for lst, _ in NEEDED:
        for b in re.finditer(lst + r"\s*=\s*\{([^}]*)\}", code):
            for v in re.finditer(r"[\"']([A-Za-z0-9_]+)[\"']", b.group(1)):
                found.add(lst + "/" + v.group(1).lower())
        for v in re.finditer(r"table\.insert\s*\(\s*net\." + lst + r"\s*,\s*[\"']([A-Za-z0-9_]+)[\"']", code):
            found.add(lst + "/" + v.group(1).lower())
    return found


def addition(text, missing):
    nl = "\n" if re.search(r"[^\r]\n", text) else "\r\n"
    add = nl if text and not text.endswith("\n") else ""
    add += HEADER + nl + "if not net then net = {} end" + nl
    for lst, val in missing:
        add += 'if type(net.' + lst + ') ~= "table" then net.' + lst + ' = {} end' + nl
        add += 'table.insert(net.' + lst + ', "' + val + '")' + nl
    return add


def fix(root, out=print):
    cfg_dir = os.path.join(root, "Config")
    path = os.path.join(cfg_dir, "autoexec.cfg")
    os.makedirs(cfg_dir, exist_ok=True)
    exists = os.path.isfile(path)
    text = ""
    if exists:
        with open(path, "rb") as f:
            raw = f.read()
        text = raw.decode("utf-8-sig", errors="surrogateescape")
    have = allowed(text)
    missing = [(l, v) for l, v in NEEDED if l + "/" + v not in have]
    out(path)
    if not missing:
        out("  already lets DCSCrew in - nothing changed.")
        return "ok"
    bak = None
    if exists:
        bak, n = path + ".bak", 1
        while os.path.exists(bak):
            bak, n = path + ".bak" + str(n), n + 1
        shutil.copy2(path, bak)
    with open(path, "wb") as f:      # UTF-8, no byte-order mark
        f.write((text + addition(text, missing)).encode("utf-8", errors="surrogateescape"))
    out("  backed up as " + bak if bak else "  created (it did not exist)")
    for lst, val in missing:
        out('  added:  "' + val + '" to net.' + lst)
    return "changed"


def main(argv):
    sg = bat_dir = None
    i = 0
    while i < len(argv):
        if argv[i] == "--saved-games" and i + 1 < len(argv):
            sg, i = argv[i + 1], i + 2
        elif argv[i] == "--from" and i + 1 < len(argv):
            bat_dir, i = argv[i + 1], i + 2
        else:
            i += 1
    sg = sg or saved_games_from_registry() or saved_games_from_bat(bat_dir) \
        or os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Saved Games")
    print("Saved Games folder: " + sg)
    roots = [os.path.join(sg, n) for n in ("DCS", "DCS.openbeta") if os.path.isdir(os.path.join(sg, n))]
    if not roots:
        print("")
        print("No DCS folder found in " + sg + " (looked for DCS and DCS.openbeta).")
        print("Start DCS once so it creates its Saved Games folder, then run this again.")
        return 1
    for root in roots:
        print("")
        fix(root)
    print("")
    print("Done. Restart DCS for the change to take effect.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except Exception as e:      # shown in the .bat window
        print("Error: " + str(e))
        sys.exit(1)
