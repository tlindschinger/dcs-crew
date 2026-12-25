# DCSCrew v1.25 offline test: "StripMap helper.pyw" v0.32 / v0.33 (Toni's v1.24 log: a v0.31 helper left
# running from the previous DCS session failed every build - "cannot import name
# 'draw_minute_marks' from 'kneeboard_core'" - because it reloaded stripmap only).
#   1. the bug as it was: stripmap reloaded alone runs against the old kneeboard_core
#   2. v0.32 reload_modules: kneeboard_core (and other modules of the folder) first, then stripmap
#   3. the real files: a stripmap.py that needs draw_minute_marks builds after kneeboard_core changed
#   4. newer_copy: a newer helper's heartbeat (or the same version with a lower pid)
#   5. main loop: a copy that sees a newer heartbeat stops (leaves request.txt to it)
#   6. main loop: an older copy still writing the heartbeat is stopped again after a minute
#   7. versions: HELPER_VERSION 0.34 (v1.36), = HelperStart.lua H.HELPER_VERSION
#   8. v1.30 / v0.33: on Windows the first copy starts itself again detached and quits - no heartbeat,
#      no taskkill before that; relaunch failed: carries on as before; FreeConsole guarded
#   9. v1.30: stripmap.py run(): windowless start on Windows relaunches detached, else builds (no --detached)
#  10. v1.36 / v0.34 (Toni's v1.35 log): a request left from before the helper started - older than
#      10 min, or already built (helper_done.txt) - is not built; a fresh one is
#  11. heartbeat during a slow (3 s) build: fresh all along, "busy <id> <s>"; idle again after
#  12. each build in its own process: ok, an error it reports, a crash (exit code), an uncaught
#      MemoryError and a hang (time limit) - the helper goes on, status.txt state=error with the reason
#  13. the build process can't be started: built in the helper as before
#  14. v1.37 / v0.35: the first copy closes the cmd.exe DCS left open (Windows Terminal tab) - mocked
#      process tables: cmd under DCS -> TerminateProcess(cmd, 0) (+ its conhost); cmd under explorer,
#      parent pythonw / unknown, parent gone, pid reused -> left; access denied / API failure -> logged,
#      the helper goes on; opt-out DCSCREW_KEEP_CMD=1 / keep_cmd.txt; stripmap.py per build the same, silent
# Runs the helper from a temp "Saved Games\DCS" copy with stand-in modules beside it.
import importlib, importlib.machinery, importlib.util, os, re, shutil, sys, tempfile, time
from env import check, done

HERE = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.normpath(os.path.join(HERE, "..", ".."))
SMDIR = os.path.join(TOP, "mod", "Mods", "Services", "DCSCrew", "Common", "StripMap")
sys.dont_write_bytecode = True

ROOT = tempfile.mkdtemp(prefix="sm125helper_")
D = os.path.join(ROOT, "Mods", "Services", "DCSCrew", "Common", "StripMap")
os.makedirs(D)
shutil.copy(os.path.join(SMDIR, "StripMap helper.pyw"), D)
shutil.copy(os.path.join(SMDIR, "leftover_cmd.py"), D)       # v1.37


def write(name, text):
    p = os.path.join(D, name)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    t = time.time() + write.n                  # a newer mtime each time (the source check)
    os.utime(p, (t, t))
    write.n += 2
write.n = 10


def load_helper():
    path = os.path.join(D, "StripMap helper.pyw")
    spec = importlib.util.spec_from_file_location("smhelper", path,
                                                  loader=importlib.machinery.SourceFileLoader("smhelper", path))
    h = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(h)
    return h


H = load_helper()
check("work folder found from the helper's place", os.path.normcase(H.WORK) == os.path.normcase(os.path.join(ROOT, "DCSCrew", "StripMap")))
os.makedirs(H.WORK, exist_ok=True)
sys.path.insert(0, D)
OLD_KC = "def draw_route():\n    return 'old'\n"
NEW_KC = "def draw_route():\n    return 'new'\n\ndef draw_minute_marks():\n    return 'marks'\n"
OLD_SM = "def main(args=None):\n    from kneeboard_core import draw_route\n    return draw_route()\n"
NEW_SM = "def main(args=None):\n    from kneeboard_core import draw_minute_marks\n    return draw_minute_marks()\n"
write("kneeboard_core.py", OLD_KC); write("stripmap.py", OLD_SM); write("other_local.py", "X = 1\n")
import stripmap  # noqa: E402
import other_local  # noqa: E402
check("stand-ins loaded: old stripmap + kneeboard_core", stripmap.main() == "old")

print("== 1. The v1.24 bug: stripmap reloaded alone")
write("kneeboard_core.py", NEW_KC); write("stripmap.py", NEW_SM)
sm = importlib.reload(stripmap)
try:
    sm.main(); err = ""
except ImportError as e:
    err = str(e)
check("ImportError: cannot import name 'draw_minute_marks' (as in Toni's log)", "draw_minute_marks" in err)

print("== 2. v0.32: the folder's modules first, then stripmap")
check("local_modules: kneeboard_core and other_local (not stripmap, not the helper)",
      H.local_modules() == ["kneeboard_core", "other_local"])
write("other_local.py", "X = 2\n")
sm = H.reload_modules(stripmap)
check("build works with the new kneeboard_core", sm.main() == "marks")
check("other modules of the folder reloaded too", sys.modules["other_local"].X == 2)
check("modules from elsewhere not reloaded (re, os)", "re" not in H.local_modules() and "os" not in H.local_modules())
for n in ("stripmap", "kneeboard_core", "other_local"):
    sys.modules.pop(n, None)
sys.path.remove(D)

print("== 3. The real stripmap.py / kneeboard_core.py")
R = tempfile.mkdtemp(prefix="sm125real_")
for f in ("stripmap.py", "kneeboard_core.py"):
    shutil.copy(os.path.join(SMDIR, f), R)
kc = os.path.join(R, "kneeboard_core.py")
real_kc = open(kc, encoding="utf-8").read()
start = real_kc.index("def draw_minute_marks(")
end = real_kc.index("class MBTilesReader")
with open(kc, "w", encoding="utf-8") as f:              # the v1.23 kneeboard_core: no draw_minute_marks
    f.write(real_kc[:start] + real_kc[end:])
H.HERE = R
sys.path.insert(0, R)
import stripmap as real_sm  # noqa: E402
import kneeboard_core  # noqa: E402
check("old kneeboard_core loaded (no draw_minute_marks)", not hasattr(kneeboard_core, "draw_minute_marks"))
with open(kc, "w", encoding="utf-8") as f:
    f.write(real_kc)
t = time.time() + 50
os.utime(kc, (t, t))
real_sm = H.reload_modules(real_sm)
check("after reload_modules: draw_minute_marks there for stripmap", hasattr(sys.modules["kneeboard_core"], "draw_minute_marks"))
try:
    from PIL import Image
    img = real_sm.window_map(Image.new("RGB", (400, 600), "grey"), 0, "LEG 1/1", ["WP0", "WP1"], 420, 560, marks=(0, 300))
    check("window map with minute marks drawn", img.size == (420, 560))
except ImportError:
    print("    (Pillow missing - window map not drawn)")
sys.path.remove(R)
for n in ("stripmap", "kneeboard_core"):
    sys.modules.pop(n, None)
H.HERE = D
shutil.rmtree(R, ignore_errors=True)

print("== 4. newer_copy")
def beat(pid, ver, age=0):
    with open(H.ALIVE, "w") as f:
        f.write(f"{pid} {time.time():.0f}" + (f" v{ver}" if ver else "") + "\n")
    t = time.time() - age
    os.utime(H.ALIVE, (t, t))
me = os.getpid()
beat(me + 1, "0.40"); check("newer version (0.40) running: newer", H.newer_copy() == (me + 1, "0.40"))
beat(me + 1, "0.31"); check("older (0.31): not newer", H.newer_copy() is None and H.other_copy() == (me + 1, "0.31"))
beat(me + 1, None); check("no version (before 0.31): not newer", H.newer_copy() is None)
beat(1, H.HELPER_VERSION); check("same version, lower pid: that one stays", H.newer_copy() == (1, H.HELPER_VERSION))
beat(me + 1, H.HELPER_VERSION); check("same version, higher pid: this one stays", H.newer_copy() is None)
beat(me + 1, "0.40", age=30); check("stale heartbeat (30 s): nothing running", H.newer_copy() is None)
beat(me, "0.40"); check("own heartbeat: not another copy", H.newer_copy() is None)

print("== 5. Main loop: a newer copy takes over")
write("stripmap.py", OLD_SM); write("kneeboard_core.py", OLD_KC)
os.remove(H.ALIVE)
LOGS = []
H.log = lambda m: LOGS.append(m)
H.dcs_running = lambda: True
real_sleep = H.time.sleep
SLEEPS = []
def sleep_then_newer(s):
    SLEEPS.append(s)
    if len(SLEEPS) == 2:
        beat(me + 5, "0.40")
    if len(SLEEPS) > 20:
        raise SystemExit("loop did not stop")
H.time.sleep = sleep_then_newer
try:
    rc = H.main()
finally:
    H.time.sleep = real_sleep
check("stopped after the newer heartbeat (rc 0, 2 loops)", rc == 0 and len(SLEEPS) == 2)
check("logged: helper 0.40 (pid ...) is running - this 0.36 stops",
      any(re.match(r"helper 0\.40 \(pid \d+\) is running - this 0\.36 stops", l) for l in LOGS))
check("its heartbeat left alone (the newer copy's)", open(H.ALIVE).read().startswith(f"{me + 5} "))
sys.modules.pop("stripmap", None); sys.modules.pop("kneeboard_core", None)

print("== 6. Main loop: an older copy still running is stopped again")
LOGS.clear(); STOPS = []
beat(me + 7, "0.31")
H.stop_pid = lambda pid: (STOPS.append(pid), False)[1]
clock = [time.time()]
real_time = H.time.time
H.time.time = lambda: clock[0]
SLEEPS.clear()
def sleep_older(s):
    SLEEPS.append(s)
    clock[0] += 31
    beat(me + 7, "0.31")
    t = clock[0]
    os.utime(H.ALIVE, (t, t))
    if len(SLEEPS) == 5:
        beat(me + 9, "0.50"); os.utime(H.ALIVE, (t, t))
H.time.sleep = sleep_older
try:
    rc = H.main()
finally:
    H.time.sleep = real_sleep; H.time.time = real_time
check("at start: older helper logged and stopped (taskkill)", STOPS[:1] == [me + 7]
      and any("older helper (pid %d, version 0.31) running - stopping it" % (me + 7) in l for l in LOGS))
check("still there a minute later: tried again", len(STOPS) >= 2 and all(p == me + 7 for p in STOPS)
      and any("still running - stopping it" in l for l in LOGS))
check("could not stop: logged", any("could not stop pid %d" % (me + 7) in l for l in LOGS))
sys.modules.pop("stripmap", None); sys.modules.pop("kneeboard_core", None)
if D in sys.path:
    sys.path.remove(D)

print("== 7. Versions")
check("v1.41: HELPER_VERSION 0.36 (a running v0.35 is replaced)", H.HELPER_VERSION == "0.36")
hs = open(os.path.join(SMDIR, "HelperStart.lua"), encoding="utf-8").read()
m = re.search(r'HELPER_VERSION = "([\d.]+)"', hs)
check("HelperStart.lua H.HELPER_VERSION = the helper's", m and m.group(1) == H.HELPER_VERSION)

print("== 8. v0.33: detached relaunch on Windows")
check("not Windows (this test PC): no relaunch, runs as before", H.IS_WINDOWS is (os.name == "nt") and
      (os.name == "nt" or not H.detach_needed([])) and H.free_console() is False)
H.IS_WINDOWS = True
check("Windows, plain start: relaunch", H.detach_needed([]) is True)
check("Windows, the detached copy (--detached): no relaunch", H.detach_needed(["--detached"]) is False)
check("FreeConsole guarded (no ctypes.windll here): False, no error", H.free_console() is False)
POPENS = []
class FakeP:
    pid = 4321
def fake_popen(cmd, **kw):
    POPENS.append((cmd, kw)); return FakeP()
real_popen = H.subprocess.Popen
H.subprocess.Popen = fake_popen
LOGS.clear(); STOPS = []
H.stop_pid = lambda pid: (STOPS.append(pid), False)[1]
beat(me + 7, "0.31")                                   # an older copy's heartbeat
alive_before = open(H.ALIVE).read()
H.time.sleep = lambda s: (_ for _ in ()).throw(AssertionError("loop entered"))
try:
    rc = H.main([])
finally:
    H.subprocess.Popen = real_popen; H.time.sleep = real_sleep
cmd, kw = POPENS[0] if POPENS else ([], {})
check("first copy: started itself again (same Python, this file, --detached) and quit (rc 0)", rc == 0 and len(POPENS) == 1
      and cmd[0] == sys.executable and os.path.basename(cmd[1]) == "StripMap helper.pyw" and cmd[2:] == ["--detached"])
check("detached: DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds, stdin/out/err to NUL",
      kw.get("creationflags") == 0x8 | 0x200 and kw.get("close_fds") is True
      and all(kw.get(k) is H.subprocess.DEVNULL for k in ("stdin", "stdout", "stderr")))
check("first copy: no heartbeat written, the older copy not stopped", open(H.ALIVE).read() == alive_before and STOPS == [])
check("logged: started detached (pid 4321) - this copy quits", any("started detached (pid 4321)" in l for l in LOGS))
check("v1.37: then the leftover cmd.exe check; here (no Windows API) one 'could not close' line, still rc 0",
      len([l for l in LOGS if "leftover cmd.exe" in l]) == 1
      and any("helper 0.36: could not close the leftover cmd.exe window (" in l for l in LOGS))
print("   relaunch fails: carries on here")
def bad_popen(cmd, **kw): raise OSError("blocked")
H.subprocess.Popen = bad_popen
LOGS.clear(); STOPS.clear()
class Stop(Exception): pass
H.time.sleep = lambda s: (_ for _ in ()).throw(Stop())
sys.path.insert(0, D)
try:
    try:
        H.main([])
        stopped = False
    except Stop:
        stopped = True
finally:
    H.subprocess.Popen = real_popen; H.time.sleep = real_sleep
check("relaunch failed: logged, then the normal start (older copy stopped, own heartbeat, loop)", stopped
      and any("could not start detached (OSError: blocked) - running here" in l for l in LOGS)
      and STOPS == [me + 7] and open(H.ALIVE).read().startswith(f"{me} ") and " v0.36" in open(H.ALIVE).read())
check("v1.37: relaunch failed: no cmd.exe check (only after the detached copy started)", not any("leftover cmd.exe" in l for l in LOGS))
LOGS.clear(); STOPS.clear()
H.time.sleep = lambda s: (_ for _ in ()).throw(Stop())
beat(me + 7, "0.31")
H.subprocess.Popen = fake_popen; POPENS.clear()
try:
    try:
        H.main(["--detached"]); stopped = False
    except Stop:
        stopped = True
finally:
    H.subprocess.Popen = real_popen; H.time.sleep = real_sleep
check("the detached copy: no second relaunch, normal start (stops the older copy, own heartbeat)",
      stopped and POPENS == [] and STOPS == [me + 7] and open(H.ALIVE).read().startswith(f"{me} "))
check("v1.37: the detached copy: no cmd.exe check", not any("leftover cmd.exe" in l for l in LOGS))
H.IS_WINDOWS = os.name == "nt"
sys.modules.pop("stripmap", None); sys.modules.pop("kneeboard_core", None)
if D in sys.path:
    sys.path.remove(D)

print("== 9. v1.30: stripmap.py started per build")
spec = importlib.util.spec_from_file_location("sm_real130", os.path.join(SMDIR, "stripmap.py"))
SMR = importlib.util.module_from_spec(spec); spec.loader.exec_module(SMR)
MAINS, RELS = [], []
SMR.main = lambda argv=None: (MAINS.append(argv), 7)[1]
real_rel = SMR.relaunch
SMR.relaunch = lambda argv: (RELS.append(list(argv)), 99)[1]
SMR.IS_WINDOWS = True
check("Windows, windowless (pythonw: no stdout): relaunched detached, quits", SMR.run(["--out", "x"], stdout=None) == 0
      and RELS == [["--out", "x"]] and MAINS == [])
check("Windows, the detached copy: builds, --detached not passed to the builder",
      SMR.run(["--out", "x", "--detached"], stdout=None) == 7 and MAINS == [["--out", "x"]] and len(RELS) == 1)
check("Windows, from a console (stdout there): builds here", SMR.run(["--out", "y"], stdout=sys.stdout) == 7
      and MAINS[-1] == ["--out", "y"] and len(RELS) == 1)
SMR.relaunch = lambda argv: (RELS.append(list(argv)), None)[1]
check("relaunch failed: builds here", SMR.run(["--out", "z"], stdout=None) == 7 and MAINS[-1] == ["--out", "z"])
SMR.IS_WINDOWS = False; SMR.relaunch = real_rel
check("not Windows: builds here, no relaunch", SMR.run(["--out", "w"], stdout=None) == 7 and len(RELS) == 2)
RP = []
import subprocess as _sp
_orig = _sp.Popen
_sp.Popen = lambda cmd, **kw: (RP.append((cmd, kw)), FakeP())[1]
try:
    pid = real_rel(["--out", "q"])
finally:
    _sp.Popen = _orig
check("stripmap.py relaunch: same Python, stripmap.py, args + --detached, detached flags, NUL handles", pid == 4321
      and RP[0][0][0] == sys.executable and os.path.basename(RP[0][0][1]) == "stripmap.py" and RP[0][0][2:] == ["--out", "q", "--detached"]
      and RP[0][1]["creationflags"] == 0x208 and RP[0][1]["close_fds"] is True and RP[0][1]["stdout"] is _sp.DEVNULL)
print("== 10. v0.34: stale request at start")
LOGS.clear()
BUILDS = []
real_iso = H.build_isolated
H.build_isolated = lambda bid, args, hb=None: (BUILDS.append(bid), 0)[1]
class Stop(Exception): pass
def run_main_once(loops=1):
    n = [0]
    def sl(s):
        n[0] += 1
        if n[0] >= loops:
            raise Stop()
    H.time.sleep = sl
    try:
        H.main([])
    except Stop:
        pass
    finally:
        H.time.sleep = real_sleep
def request(bid, age=0, args=("--out", "x")):
    with open(H.REQUEST, "w", encoding="utf-8") as f:
        f.write(f"build={bid}\n" + "".join(f"arg={a}\n" for a in args) + "end\n")
    t = time.time() - age
    os.utime(H.REQUEST, (t, t))
for f in (H.ALIVE, H.DONE):
    if os.path.exists(f): os.remove(f)
request("1797388954480", age=20 * 3600)           # yesterday's (Toni: 19:40, built again at start)
run_main_once()
check("request from 20 h ago: not built, logged 'skipped stale request ...'", BUILDS == []
      and any(l.startswith("skipped stale request 1797388954480 (written") for l in LOGS))
request("1797465082321", age=30)
run_main_once()
check("fresh request (30 s) at start: built", BUILDS == ["1797465082321"])
BUILDS.clear(); LOGS.clear()
H.save_done("1797465082321")
request("1797465082321", age=30)
run_main_once()
check("helper_done.txt: the request already built is not built again after a restart", BUILDS == []
      and any("already built" in l for l in LOGS) and H.read_done() == "1797465082321")
run_main_once(loops=2)
request("1797465244111", age=0)                  # a new one while running (any age later on)
run_main_once(loops=2)
check("a new request while running: built", BUILDS == ["1797465244111"])
H.build_isolated = real_iso
os.remove(H.REQUEST)

print("== 11. v0.34: heartbeat during a slow build")
FAKE = r"""import os, sys, time
a = sys.argv[1:]
out, b, mode = a[a.index("--out") + 1], a[a.index("--build") + 1], a[a.index("--mode") + 1]
def st(state, msg):
    with open(os.path.join(out, "status.txt"), "w") as f:
        f.write("build=%s\nstate=%s\nmessage=%s\n" % (b, state, msg))
open(os.path.join(out, "argv.txt"), "w").write(repr(sys.argv) + "|" + repr(sys.flags.dont_write_bytecode))
st("running", "building maps")
if mode == "ok":
    st("ok", "2 legs"); sys.exit(0)
if mode == "slow":
    time.sleep(3); st("ok", "slow"); sys.exit(0)
if mode == "error":
    st("error", "route has fewer than 2 waypoints"); sys.exit(3)
if mode == "crash":
    sys.stderr.write("Windows fatal exception: access violation\n"); sys.stderr.flush(); os._exit(5)
if mode == "memory":
    raise MemoryError("tile mosaic 40000 x 40000")
if mode == "hang":
    time.sleep(120)
"""
write("stripmap.py", FAKE)
OUT = os.path.join(ROOT, "DCSCrew", "StripMap")
def args(bid, mode):
    return ["--out", OUT, "--build", bid, "--mode", mode]
def status():
    with open(os.path.join(OUT, "status.txt")) as f:
        return dict(l.rstrip("\n").split("=", 1) for l in f if "=" in l)
import threading
hb = H.Heartbeat(period=0.25)
LOGS.clear()
res, beats = [], []
th = threading.Thread(target=lambda: res.append(H.build_isolated("51", args("51", "slow"), hb)))
t0 = time.time(); th.start()
while th.is_alive():
    time.sleep(0.4)
    try:
        txt = open(H.ALIVE).read()
        if txt:                                   # 22 Dec: a read during the rewrite can see it empty (flaky)
            beats.append((time.time() - os.path.getmtime(H.ALIVE), txt))
    except OSError:
        pass
th.join()
check("slow build (3 s): done, rc 0, logged 'finished (0)'", res == [0] and time.time() - t0 >= 3
      and any(l == "build 51 finished (0)" for l in LOGS))
check("heartbeat fresh all through the build (never > 2 s old; was: not written at all)",
      len(beats) >= 5 and all(age < 2 for age, _ in beats[:-1]))
check("heartbeat says 'busy 51 <seconds>' after the version", all(re.match(r"^\d+ \d+ v0\.36 busy 51 \d+\n$", t) for _, t in beats[:-1])
      and int(beats[-2][1].split()[-1]) >= 2)
check("idle heartbeat again after the build (no 'busy')", " busy" not in open(H.ALIVE).read()
      and open(H.ALIVE).read().startswith(f"{os.getpid()} "))
check("helper_done.txt = the build", H.read_done() == "51")
argv_txt = open(os.path.join(OUT, "argv.txt")).read()
check("build process: stripmap.py beside the helper, the request's args + --detached, -B (no __pycache__)",
      "stripmap.py" in argv_txt and "'--mode', 'slow', '--detached']" in argv_txt and argv_txt.endswith("|1"))

print("== 12. v0.34: crash, MemoryError, hang - the helper goes on")
LOGS.clear()
check("ok build: finished (0), state ok", H.build_isolated("61", args("61", "ok"), hb) == 0 and status()["state"] == "ok")
rc = H.build_isolated("62", args("62", "error"), hb)
check("an error it reports: its message kept (state=error), logged with the exit code", rc == 3
      and status() == {"build": "62", "state": "error", "message": "route has fewer than 2 waypoints"}
      and any(l.startswith("build 62 finished (3) - error reported") for l in LOGS))
rc = H.build_isolated("63", args("63", "crash"), hb)
st = status()
check("crash (os._exit 5): state=error, 'crashed (exit code 5)' with the error output", rc == 5 and st["build"] == "63"
      and st["state"] == "error" and "Map build crashed (exit code 5)" in st["message"]
      and "access violation" in st["message"] and "helper keeps running" in st["message"])
check("crash logged: exit code and the end of its error output",
      any(l.startswith("build 63 crashed (exit code 5) - Windows fatal exception: access violation") for l in LOGS))
rc = H.build_isolated("64", args("64", "memory"), hb)
st = status()
check("uncaught MemoryError (Toni's stripmap_error.txt): state=error naming it, exit code 1", rc == 1
      and st["state"] == "error" and "MemoryError: tile mosaic 40000 x 40000" in st["message"])
check("MemoryError logged with the traceback's last lines", any(l.startswith("build 64 crashed (exit code 1)")
      and "MemoryError" in l for l in LOGS))
os.environ["DCSCREW_STRIPMAP_TIMEOUT_S"] = "1.5"
check("time limit: 120 s, DCSCREW_STRIPMAP_TIMEOUT_S sets another", H.BUILD_TIMEOUT_S == 120 and H.build_timeout() == 1.5)
t0 = time.time()
rc = H.build_isolated("65", args("65", "hang"), hb)
el = time.time() - t0
st = status()
check("hang: stopped after the time limit (1.5 s here), state=error 'stopped after 2 s'", rc is None and el < 10
      and st["state"] == "error" and st["message"].startswith("Map build stopped after 2 s (too slow or stuck)"))
check("hang logged: 'stopped after 2 s (time limit)'", any(l.startswith("build 65 stopped after 2 s (time limit)") for l in LOGS))
del os.environ["DCSCREW_STRIPMAP_TIMEOUT_S"]
check("after all that: heartbeat idle and fresh, done = the last build", " busy" not in open(H.ALIVE).read()
      and time.time() - os.path.getmtime(H.ALIVE) < 3 and H.read_done() == "65")
LOGS.clear()
request("66", args=args("66", "crash"))
BUILT = []
def sl(s):
    if s != H.POLL_S:                            # subprocess's own waits (time.sleep is shared)
        return real_sleep(s)
    if len(BUILT) >= 1 or any("build 66" in l for l in LOGS):
        BUILT.append(1)
    if len(BUILT) >= 2:
        raise Stop()
H.time.sleep = sl
try:
    H.main([])
except Stop:
    pass
finally:
    H.time.sleep = real_sleep
check("main loop: a crashing build, then the loop goes on (state=error, helper running)",
      any(l.startswith("build 66 crashed") for l in LOGS) and status()["state"] == "error" and len(BUILT) >= 2)
os.remove(H.REQUEST)

LOGS.clear()
class Boom(BaseException): pass
real_wait = H.subprocess.Popen.wait
PIDS = []
def bad_wait(self, timeout=None):
    if timeout is not None and timeout > 50:
        PIDS.append(self.pid)
        raise Boom()
    return real_wait(self, timeout)
H.subprocess.Popen.wait = bad_wait
try:
    try:
        H.build_isolated("67", args("67", "hang"), hb); boom = False
    except Boom:
        boom = True
finally:
    H.subprocess.Popen.wait = real_wait
def gone(pid):
    try:
        os.kill(pid, 0)
    except OSError:
        return True
    try:                                         # a zombie child counts as stopped
        return os.waitpid(pid, os.WNOHANG)[0] == pid
    except ChildProcessError:
        return True
check("waiting fails (any exception): the build process is stopped, not left running", boom and PIDS and gone(PIDS[0]))
print("== 13. v0.34: the build process can't be started")
LOGS.clear()
write("stripmap.py", "import os\ndef main(args=None):\n    open(os.path.join(args[1], 'inproc.txt'), 'w').write('x')\n    return 0\n")
real_popen = H.subprocess.Popen
def no_popen(cmd, **kw): raise OSError("blocked")
H.subprocess.Popen = no_popen
try:
    rc = H.build_isolated("71", ["--out", OUT], hb)
finally:
    H.subprocess.Popen = real_popen
check("Popen fails: logged, built in the helper (rc 0)", rc == 0 and os.path.isfile(os.path.join(OUT, "inproc.txt"))
      and any("could not start the build process (OSError: blocked) - building here" in l for l in LOGS))

print("== 13b. v1.41 / v0.36: the helper stops within 5 s once DCS (seen running) is closed")
def run_loop(dcs_seq, max_loops=400):
    """dcs_seq: list of dcs_running() answers, one per check (the last repeats); returns rc, seconds run, checks"""
    t = [1000.0]; n = [0]; calls = []
    def dcs():
        calls.append(t[0]); v = dcs_seq[min(n[0], len(dcs_seq) - 1)]; n[0] += 1; return v
    def slp(s):
        t[0] += s
        if t[0] - 1000.0 > max_loops: raise Stop()
    saved = (H.dcs_running, H.time.time, H.time.sleep, H.other_copy, H.newer_copy, H.read_request)
    H.dcs_running, H.time.time, H.time.sleep = dcs, (lambda: t[0]), slp
    H.other_copy = H.newer_copy = lambda: None
    H.read_request = lambda: (None, None)
    LOGS.clear()
    try:
        try: rc = H.main([H.DETACHED_ARG])
        except Stop: rc = None
    finally:
        H.dcs_running, H.time.time, H.time.sleep, H.other_copy, H.newer_copy, H.read_request = saved
    return rc, t[0] - 1000.0, calls
rc, secs, calls = run_loop([True, True, True, False])
check(f"DCS running, then closed: stops within 5 s of the first 'not running' check ({secs:.1f} s, {len(calls)} checks)",
      rc == 0 and len(calls) == 4 and secs <= 4 * H.DCS_CHECK_S + 0.6 and any(l == "DCS closed - helper stops" for l in LOGS))
check("  checks every 5 s (was 60 s)", H.DCS_CHECK_S == 5.0 and all(4.9 <= b - a <= 5.6 for a, b in zip(calls, calls[1:])))
check("  heartbeat file removed", not os.path.exists(H.ALIVE))
rc, secs, calls = run_loop([False], max_loops=120)
check("started by hand, DCS not started yet: keeps running (the 15-minute rule)", rc is None and not any("helper stops" in l for l in LOGS))
rc, secs, calls = run_loop([False], max_loops=16 * 60)
check(f"... and stops after 15 minutes without DCS ({secs:.0f} s)", rc == 0 and 900 <= secs <= 906
      and any("DCS not running for 15 minutes" in l for l in LOGS))

print("== 14. v1.37 / v0.35: the cmd.exe DCS left open (Windows Terminal tab)")
sys.path.insert(0, D)
import leftover_cmd as LC
import ctypes
ME = 500
class FakeApi:
    def __init__(self, table, deny=(), times=None, snap_error=None, term_error=None):
        self.table, self.deny, self.times = table, set(deny), times or {}
        self.snap_error, self.term_error, self.killed = snap_error, term_error, []
    def snapshot(self):
        if self.snap_error: raise self.snap_error
        return dict(self.table)
    def started(self, pid): return self.times.get(pid)
    def terminate(self, pid, code=0):
        if self.term_error: raise self.term_error
        if pid in self.deny: return "access denied (error 5)"
        self.killed.append((pid, code)); return None
def tab(parent_exe, grand_exe="DCS.exe", extra=None):
    t = {ME: (400, "pythonw.exe"), 400: (300, parent_exe), 300: (4, grand_exe), 4: (0, "System")}
    t.update(extra or {})
    return t
NOENV = {}
api = FakeApi(tab("cmd.exe", extra={410: (400, "conhost.exe"), 900: (800, "OpenConsole.exe"), 800: (1, "WindowsTerminal.exe")}),
              times={400: 100, ME: 200})
out = LC.close_leftover_cmd(ME, api, NOENV)
check("cmd.exe under DCS.exe: TerminateProcess(cmd, 0) (exit code 0: WT's graceful close-on-exit closes the tab)",
      out[0] == "closed" and api.killed[0] == (400, 0))
check("log line: 'closed the leftover cmd.exe window (pid 400, parent DCS.exe)'",
      out[1].startswith("closed the leftover cmd.exe window (pid 400, parent DCS.exe)"))
check("its console host conhost.exe (parent: that cmd) closed too; Windows Terminal's own OpenConsole left",
      (410, 0) in api.killed and not any(p == 900 for p, _ in api.killed) and "conhost.exe (pid 410) closed" in out[1])
api = FakeApi(tab("CMD.EXE", "C:\\\\Program Files\\\\Eagle Dynamics\\\\DCS World\\\\bin\\\\dcs.exe"))
check("names case-insensitive, full paths fine", LC.close_leftover_cmd(ME, api, NOENV)[0] == "closed" and api.killed == [(400, 0)])
api = FakeApi(tab("cmd.exe", "DCS_server.exe"))
check("cmd.exe under DCS_server.exe (dedicated server): closed", LC.close_leftover_cmd(ME, api, NOENV)[0] == "closed")
api = FakeApi(tab("cmd.exe", "explorer.exe"))
out = LC.close_leftover_cmd(ME, api, NOENV)
check("cmd.exe under explorer.exe (the user's own cmd, a double-click): left alone, nothing ended",
      out == ("left", "parent cmd.exe (pid 400) runs under explorer.exe - left alone") and api.killed == [])
api = FakeApi(tab("cmd.exe", "WindowsTerminal.exe"))
check("cmd.exe in the user's terminal: left alone", LC.close_leftover_cmd(ME, api, NOENV)[0] == "left" and api.killed == [])
t = tab("cmd.exe"); del t[300]
api = FakeApi(t)
out = LC.close_leftover_cmd(ME, api, NOENV)
check("cmd.exe whose parent has ended (can't tell it was DCS): left alone",
      out == ("left", "parent cmd.exe (pid 400) runs under an ended process - left alone") and api.killed == [])
api = FakeApi(tab("pythonw.exe"))
out = LC.close_leftover_cmd(ME, api, NOENV)
check("parent pythonw.exe: 'parent is pythonw.exe (pid 400) - left alone'",
      out == ("left", "parent is pythonw.exe (pid 400) - left alone") and api.killed == [])
api = FakeApi(tab(""))
check("parent with no name: left alone", LC.close_leftover_cmd(ME, api, NOENV)[0] == "left" and api.killed == [])
api = FakeApi(tab("explorer.exe"))
check("parent explorer.exe (double-click, no cmd): left alone", LC.close_leftover_cmd(ME, api, NOENV)[0] == "left" and api.killed == [])
t = tab("cmd.exe"); del t[400]
api = FakeApi(t)
out = LC.close_leftover_cmd(ME, api, NOENV)
check("cmd already gone: 'parent process (pid 400) already gone - nothing to close'",
      out == ("gone", "parent process (pid 400) already gone - nothing to close") and api.killed == [])
api = FakeApi(tab("cmd.exe"), times={400: 300, ME: 200})
check("pid reused (that cmd.exe started after this process): left alone",
      LC.close_leftover_cmd(ME, api, NOENV)[0] == "left" and api.killed == [])
api = FakeApi(tab("cmd.exe"), deny=[400])
out = LC.close_leftover_cmd(ME, api, NOENV)
check("access denied: 'could not close the leftover cmd.exe window (pid 400, parent DCS.exe): access denied (error 5)'",
      out == ("failed", "could not close the leftover cmd.exe window (pid 400, parent DCS.exe): access denied (error 5)"))
api = FakeApi(tab("cmd.exe", extra={410: (400, "conhost.exe")}), deny=[410])
out = LC.close_leftover_cmd(ME, api, NOENV)
check("console host denied: cmd closed, the host's failure in the same line", out[0] == "closed"
      and "conhost.exe (pid 410) not closed: access denied" in out[1])
api = FakeApi({}, snap_error=OSError("CreateToolhelp32Snapshot failed (error 5)"))
out = LC.close_leftover_cmd(ME, api, NOENV)
check("snapshot fails: 'could not close ... (OSError: ...)', no exception",
      out == ("failed", "could not close the leftover cmd.exe window (OSError: CreateToolhelp32Snapshot failed (error 5))"))
api = FakeApi(tab("cmd.exe"), term_error=RuntimeError("boom"))
check("TerminateProcess raises: failed, no exception", LC.close_leftover_cmd(ME, api, NOENV)[0] == "failed")
api = FakeApi({1: (0, "x")})
check("this process not in the list: failed, nothing ended", LC.close_leftover_cmd(ME, api, NOENV)[0] == "failed" and api.killed == [])
check("no Windows API here (real WinApi): failed, no exception", LC.close_leftover_cmd(ME, None, NOENV)[0] == "failed")
api = FakeApi(tab("cmd.exe"))
out = LC.close_leftover_cmd(ME, api, {"DCSCREW_KEEP_CMD": "1"})
check("DCSCREW_KEEP_CMD=1: off, the process list not even read", out == ("off", "leftover cmd.exe check off (DCSCREW_KEEP_CMD=1)")
      and api.killed == [])
check("DCSCREW_KEEP_CMD=0: checked as usual", LC.close_leftover_cmd(ME, api, {"DCSCREW_KEEP_CMD": "0"})[0] == "closed")
KW = tempfile.mkdtemp(prefix="sm137keep_")
open(os.path.join(KW, "keep_cmd.txt"), "w").close()
api = FakeApi(tab("cmd.exe"))
check("keep_cmd.txt in the work folder: off", LC.close_leftover_cmd(ME, api, NOENV, KW) == ("off", "leftover cmd.exe check off (keep_cmd.txt)")
      and api.killed == [])
shutil.rmtree(KW, ignore_errors=True)
check("PROCESSENTRY32W is Windows' size (568 bytes on 64-bit, 556 on 32-bit)",
      ctypes.sizeof(LC.PROCESSENTRY32W) == (568 if ctypes.sizeof(ctypes.c_void_p) == 8 else 556))
e = LC.PROCESSENTRY32W()
for i, ch in enumerate("cmd.exe"): e.szExeFile[i] = ord(ch)
check("szExeFile read as UTF-16 up to the 0", LC.exe_name(e) == "cmd.exe")
check("Toolhelp32 / TerminateProcess used, no psutil", "CreateToolhelp32Snapshot" in open(LC.__file__).read()
      and "Process32NextW" in open(LC.__file__).read() and "psutil" not in open(LC.__file__).read().replace("no psutil", ""))
print("   the helper's close_leftover_cmd: one log line, never raises")
real_lc = sys.modules["leftover_cmd"]
class FakeLC:
    def __init__(self, res=None, err=None): self.res, self.err, self.calls = res, err, []
    def close_leftover_cmd(self, **kw):
        self.calls.append(kw)
        if self.err: raise self.err
        return self.res
f = FakeLC(("closed", "closed the leftover cmd.exe window (pid 400, parent DCS.exe)"))
sys.modules["leftover_cmd"] = f
LOGS.clear()
check("closed: logged 'helper 0.36: closed the leftover cmd.exe window (pid 400, parent DCS.exe)'",
      H.close_leftover_cmd() == "closed" and LOGS == ["helper 0.36: closed the leftover cmd.exe window (pid 400, parent DCS.exe)"]
      and f.calls == [{"work": H.WORK}])
sys.modules["leftover_cmd"] = FakeLC(err=ValueError("bad"))
LOGS.clear()
check("module raises: 'could not close ... (ValueError: bad)', returns failed",
      H.close_leftover_cmd() == "failed" and LOGS == ["helper 0.36: could not close the leftover cmd.exe window (ValueError: bad)"])
f = FakeLC(("closed", "closed the leftover cmd.exe window (pid 400, parent DCS.exe)"))
sys.modules["leftover_cmd"] = f
H.IS_WINDOWS = True
H.subprocess.Popen = fake_popen; POPENS.clear(); LOGS.clear()
try:
    rc = H.main([])
finally:
    H.subprocess.Popen = real_popen; H.IS_WINDOWS = os.name == "nt"
check("first copy on Windows: detached copy started, then the cmd.exe closed, rc 0 (order in the log)", rc == 0 and len(f.calls) == 1
      and [l for l in LOGS if "started detached" in l or "leftover" in l][-1].endswith("(pid 400, parent DCS.exe)")
      and LOGS.index([l for l in LOGS if "started detached" in l][0]) < LOGS.index([l for l in LOGS if "leftover" in l][0]))
print("   stripmap.py started per build: the same, silent")
f = FakeLC(("closed", "x"))
sys.modules["leftover_cmd"] = f
RELS.clear(); MAINS.clear()
SMR.relaunch = lambda argv: (RELS.append(list(argv)), 99)[1]
SMR.IS_WINDOWS = True
import io as _io, contextlib as _cl
buf = _io.StringIO()
with _cl.redirect_stderr(buf), _cl.redirect_stdout(buf):
    rc = SMR.run(["--csv", "r.csv", "--out", "C:/SG/DCSCrew/StripMap", "--build", "5"], stdout=None)
check("relaunched: the cmd.exe check with keep_cmd.txt looked up in --out; nothing printed (stderr = the launch-error file)",
      rc == 0 and f.calls == [{"work": "C:/SG/DCSCrew/StripMap"}] and buf.getvalue() == "")
f.calls.clear()
SMR.run(["--out", "x", "--detached"], stdout=None)
SMR.relaunch = lambda argv: None
SMR.run(["--out", "x"], stdout=None)
check("the detached copy, or relaunch failed: no cmd.exe check", f.calls == [])
sys.modules["leftover_cmd"] = FakeLC(err=OSError("x"))
SMR.relaunch = lambda argv: 99
check("stripmap.py: a failure there doesn't stop the run (rc 0)", SMR.run(["--out", "x"], stdout=None) == 0)
SMR.IS_WINDOWS = os.name == "nt"; SMR.relaunch = real_rel
sys.modules["leftover_cmd"] = real_lc
sys.modules.pop("stripmap", None); sys.modules.pop("kneeboard_core", None)
if D in sys.path:
    sys.path.remove(D)
shutil.rmtree(ROOT, ignore_errors=True)
done()
