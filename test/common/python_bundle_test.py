# DCSCrew v1.23 offline test: the Python that comes with DCSCrew (PENDING "Next version" item 4 B)
# and "Install Python for DCSCrew.bat" (item 4 A).
#   1. <mod root>\Python: python.org's embeddable Python 3.12 amd64 (pythonw.exe, python.exe,
#      python312.dll/.zip), _sqlite3.pyd + sqlite3.dll, the sqlite3 package in python312.zip,
#      Pillow (cp312 win_amd64) in Lib\site-packages, the ._pth with Lib\site-packages + import site
#   2. every module stripmap.py, kneeboard_core.py, the helper and selftest.py import is there
#   3. the licence files (Python LICENSE.txt, Pillow's dist-info licence) and README.txt
#   4. tools/fetch_python.py --check (only when the two downloads are in its cache)
#   5. the .bat: ASCII, CRLF, winget then the python.org installer (per user, PrependPath, launcher),
#      pip install --user pillow, the self-test with both Pythons
#   6. selftest.py runs here (Linux Python + Pillow, if Pillow is installed)
# Offline only: nothing here runs Windows; that the embeddable Python starts from Saved Games
# on the user's PC is ASSUMED (python.org's embeddable package is made for this).
import ast, os, re, subprocess, sys, zipfile
from env import check, done, TOP

MOD = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew")
PY = os.path.join(MOD, "Python")
SP = os.path.join(PY, "Lib", "site-packages")

print("== 1. Files")
for f in ["pythonw.exe", "python.exe", "python312.dll", "python3.dll", "python312.zip", "_sqlite3.pyd", "sqlite3.dll",
          "vcruntime140.dll", "python312._pth"]:
    check(f"Python\\{f}", os.path.isfile(os.path.join(PY, f)) and os.path.getsize(os.path.join(PY, f)) > 0)
def lfs_pointer(p):
    with open(p, "rb") as fh: return fh.read(40).startswith(b"version https://git-lfs")
check("binaries are real files, not LFS pointers (git lfs pull done)",
      not any(lfs_pointer(os.path.join(PY, f)) for f in ["pythonw.exe", "python312.dll", "python312.zip", "_sqlite3.pyd"]))
with open(os.path.join(PY, "pythonw.exe"), "rb") as fh: head = fh.read(4096)
pe = head.find(b"PE\0\0")
check("pythonw.exe is a 64-bit Windows program (PE, machine x64)", head[:2] == b"MZ" and pe > 0 and head[pe + 4:pe + 6] == b"\x64\x86")
z = zipfile.ZipFile(os.path.join(PY, "python312.zip"))
zn = set(z.namelist())
check("python312.zip has the sqlite3 package", "sqlite3/__init__.pyc" in zn and "sqlite3/dbapi2.pyc" in zn)
pth = open(os.path.join(PY, "python312._pth"), "rb").read()
lines = [l.strip() for l in pth.decode("ascii").splitlines()]
check("._pth: python312.zip, ., Lib\\site-packages, import site (enabled)",
      lines[:3] == ["python312.zip", ".", "Lib\\site-packages"] and "import site" in lines and "#import site" not in lines)
check("._pth is CRLF", pth.count(b"\n") == pth.count(b"\r\n"))
pil = os.path.join(SP, "PIL")
check("Pillow in Lib\\site-packages\\PIL (Image, ImageDraw, ImageFont, _imaging cp312 win_amd64)",
      all(os.path.isfile(os.path.join(pil, f)) for f in ["__init__.py", "Image.py", "ImageDraw.py", "ImageFont.py"])
      and any(re.match(r"_imaging\.cp312-win_amd64\.pyd$", f) for f in os.listdir(pil)))
dist = [d for d in os.listdir(SP) if d.lower().startswith("pillow-") and d.endswith(".dist-info")]
check("one pillow-*.dist-info", len(dist) == 1)

print("== 2. Imports covered")
SRC = [os.path.join(MOD, "Common", "StripMap", f) for f in ["stripmap.py", "kneeboard_core.py", "StripMap helper.pyw", "selftest.py",
                                                                 "leftover_cmd.py"]]   # v1.37
mods = set()
for p in SRC:
    tree = ast.parse(open(p, encoding="utf-8").read())
    for n in ast.walk(tree):
        if isinstance(n, ast.Import): mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module and n.level == 0: mods.add(n.module.split(".")[0])
local = {"kneeboard_core", "stripmap", "leftover_cmd", "relief", "charts"}   # v1.53: relief.py, v1.54: charts.py
pyds = {f[:-4].split(".")[0] for f in os.listdir(PY) if f.endswith(".pyd")}
def have(m):
    if m in local or m in sys.builtin_module_names or m in ("sys", "builtins", "time", "math", "_thread", "winreg", "msvcrt", "nt", "itertools", "errno"):
        return True   # built into python312.dll on Windows
    if m in pyds: return True
    if f"{m}.pyc" in zn or f"{m}/__init__.pyc" in zn: return True
    return os.path.isdir(os.path.join(SP, m)) or os.path.isfile(os.path.join(SP, m + ".py"))
missing = sorted(m for m in mods if not have(m))
check(f"all {len(mods)} imported modules are in the bundle ({', '.join(sorted(mods))})", not missing)
if missing: print("   missing:", missing)

print("== 3. Licences, README")
check("Python LICENSE.txt", "PYTHON SOFTWARE FOUNDATION LICENSE" in open(os.path.join(PY, "LICENSE.txt"), encoding="utf-8", errors="replace").read().upper())
lic = [os.path.join(dp, f) for dp, _, fs in os.walk(os.path.join(SP, dist[0])) for f in fs if f.upper().startswith("LICENSE")] if dist else []
check("Pillow licence in the dist-info", lic and "Pillow" in open(lic[0], encoding="utf-8", errors="replace").read())
rd = open(os.path.join(PY, "README.txt"), encoding="utf-8").read()
check("Python\\README.txt names the versions and sources", "3.12.10" in rd and "python.org" in rd and "Pillow" in rd)
check("no __pycache__ in the bundle", not [d for d, ds, _ in os.walk(PY) if "__pycache__" in ds])

print("== 4. fetch_python.py --check")
cache = "/tmp/pybundle"
if os.path.isfile(os.path.join(cache, "python-3.12.10-embed-amd64.zip")) and any(f.startswith("pillow-") for f in os.listdir(cache)):
    r = subprocess.run([sys.executable, "-B", os.path.join(TOP, "tools", "fetch_python.py"), "--check", "--root", MOD],
                       capture_output=True, text=True)
    check("the bundle is exactly the two downloads (hashes) + our ._pth / README", r.returncode == 0)
    if r.returncode: print(r.stdout[-800:], r.stderr[-800:])
else:
    print("  (skipped: downloads not in", cache + ")")

print("== 5. Install Python for DCSCrew.bat")
bat_p = os.path.join(MOD, "Install Python for DCSCrew.bat")
raw = open(bat_p, "rb").read()
check(".bat exists, ASCII", raw and all(b < 128 for b in raw))
check(".bat is CRLF", raw.count(b"\n") == raw.count(b"\r\n"))
bat = raw.decode("ascii")
check("winget: Python.Python.3.12 for this user, silent override", "winget install -e --id Python.Python.3.12 --scope user" in bat)
check("v1.58: no download in the .bat (Defender): no PowerShell, no installer URL; opens the python.org page",
      not re.search(r"powershell|invoke-|ftp/python", bat, re.I) and 'start "" "https://www.python.org/downloads/windows/"' in bat)
check("per user, PrependPath, py launcher, quiet (winget override)",
      all(s in bat for s in ["/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_launcher=1"]))
check("pip install --user --upgrade pillow", "-m pip install --user --upgrade pillow" in bat)
check("self-test with the installed and the bundled Python", '"%PY%" %PYSEL% "%SELFTEST%"' in bat and '"%BUNDLED%" "%SELFTEST%"' in bat)
check("paths relative to the .bat (%~dp0), fallback Saved Games\\DCS\\Mods\\Services\\DCSCrew",
      'set "HERE=%~dp0"' in bat and "Saved Games\\DCS\\Mods\\Services\\DCSCrew\\Common\\StripMap\\selftest.py" in bat)
check("does not use the bare python (Store alias)", not re.search(r"^\s*python\s", bat, re.M))
check("ends with pause", "\npause\r" in bat)
labels = set(re.findall(r"^:(\w+)", bat, re.M))
gotos = set(re.findall(r"(?:goto|call) :?(\w+)", bat, re.I)) - {"eof"}
check("every goto / call has its label", gotos <= labels)
check("parentheses balanced", bat.count("(") == bat.count(")"))

print("== 6. selftest.py")
try:
    import PIL  # noqa
    r = subprocess.run([sys.executable, "-B", os.path.join(MOD, "Common", "StripMap", "selftest.py")],
                       capture_output=True, text=True, timeout=600, cwd="/tmp")
    check("selftest.py: SELFTEST OK", r.returncode == 0 and "SELFTEST OK" in r.stdout)
    if r.returncode: print(r.stdout[-1500:], r.stderr[-1500:])
    check("selftest.py leaves no __pycache__ in StripMap",
          not os.path.isdir(os.path.join(MOD, "Common", "StripMap", "__pycache__")))
except ImportError:
    print("  (skipped: no Pillow here)")
done()
