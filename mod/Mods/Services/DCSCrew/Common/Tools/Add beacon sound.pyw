"""Add beacon sound.pyw - DCSCrew v1.00 (from MosquitoCrew v0.11 / HueyCrew v0.01)

DCS only plays sound files that are packed inside the mission (.miz), so DF
beacons (F10 marks "DF5.5", Divert > Toggle DF beacon) are silent in a mission
without one. This tool copies Y_morse_code.ogg (next to this file) into one or
more .miz files as l10n/DEFAULT/Y_morse_code.ogg and lists it in the mission's
resource table (mapResource).

Use: double-click and pick the mission(s), or drop .miz files on this file.
Do it before loading the mission: DCS keeps an open mission's file locked,
so close the mission (or pick it before loading it) and then run this.
A copy of each original is kept as <name>.miz.bak (the first time only).
Missions that already contain Y_morse_code.ogg are left alone.

If you later re-save the mission in the Mission Editor and the DCSCrew
log says "no beacon sound in this mission", run this again (or add the file in
the Mission Editor with a "Sound to Country" trigger action).
"""
import os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
SOUND = os.path.join(HERE, "Y_morse_code.ogg")
NAME = "Y_morse_code.ogg"
ARC = "l10n/DEFAULT/" + NAME
RESKEY = "ResKey_DCSCrewDF"   # MosquitoCrew used ResKey_MosquitoCrewDF, HueyCrew ResKey_HueyCrewDF


def add_mapresource(text):
    if NAME in text:
        return text
    entry = '    ["%s"] = "%s",\n' % (RESKEY, NAME)
    m = re.search(r"mapResource\s*=\s*\{\s*\n?", text)
    if not m:
        return "mapResource = \n{\n" + entry + "} -- end of mapResource\n"
    return text[:m.end()] + entry + text[m.end():]


def process(path):
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        if any(n.lower() == ARC.lower() for n in names):
            return "already has the beacon sound"
        bak = path + ".bak"
        if not os.path.exists(bak):
            shutil.copy2(path, bak)
        tmp = path + ".tmp"
        found_res = False
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as out:
            for info in z.infolist():
                data = z.read(info.filename)
                if info.filename == "l10n/DEFAULT/mapResource":
                    data = add_mapresource(data.decode("utf-8")).encode("utf-8")
                    found_res = True
                out.writestr(info, data)
            if not found_res:
                out.writestr("l10n/DEFAULT/mapResource", add_mapresource(""))
            out.write(SOUND, ARC)
    try:
        os.replace(tmp, path)
    except PermissionError:
        os.remove(tmp)
        raise
    return "beacon sound added"


def main():
    files = [a for a in sys.argv[1:] if a.lower().endswith(".miz")]
    gui = None
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox
        gui = tk.Tk()
        gui.withdraw()
    except Exception:
        pass
    if not files and gui:
        start = os.path.join(os.path.expanduser("~"), "Saved Games", "DCS", "Missions")
        files = list(filedialog.askopenfilenames(
            title="Missions to add the DF beacon sound to",
            initialdir=start if os.path.isdir(start) else None,
            filetypes=[("DCS missions", "*.miz")]))
    if not files:
        return
    if not os.path.isfile(SOUND):
        report = "Y_morse_code.ogg is missing from " + HERE
    else:
        lines = []
        for f in files:
            try:
                lines.append("%s: %s" % (os.path.basename(f), process(f)))
            except PermissionError:
                lines.append("%s: in use - close the mission in DCS (or the Mission Editor), then try again" % os.path.basename(f))
            except Exception as e:
                lines.append("%s: FAILED - %s" % (os.path.basename(f), e))
        report = "\n".join(lines)
    if gui:
        messagebox.showinfo("DCSCrew - beacon sound", report)
    else:
        print(report)


if __name__ == "__main__":
    main()
