r"""
StripMap helper.pyw - DCSCrew strip-map helper (v0.36; DCSCrew v1.00 paths)

v0.36 (DCSCrew v1.41, Toni 19 Dec: the cmd window still stays open, "close python immediately when DCS
closes, not 15 minutes later"): DCS is checked every 5 s (was 60 s). Once this helper has seen DCS
running, it stops as soon as DCS is gone. Started by hand before DCS (never seen DCS yet): the 15-minute
rule as before. helper_log says v0.35's cmd.exe check found its parent already gone each time
("parent process ... already gone"), so the open window is probably held by the running helper; if it
closes when the helper stops, that confirms it.

v0.35 (DCSCrew v1.37): with Windows Terminal as the default terminal a blank cmd.exe tab stayed
open after DCS started the helper (Toni, v1.36; v0.33's detached relaunch didn't remove it). The
first copy, once the detached one is started, ends its parent cmd.exe with exit code 0 so the tab
closes - only when that cmd.exe was started by DCS.exe (leftover_cmd.py; a user's own cmd is left
alone). One helper_log line says what it did. Off with DCSCREW_KEEP_CMD=1 or keep_cmd.txt in
Saved Games\DCS\DCSCrew\StripMap. ASSUMED (not tested in DCS): see leftover_cmd.py.

v0.34 (DCSCrew v1.36): Toni's v1.35 log - at start the helper rebuilt the request left from the
day before (other theatre and options against today's route) and never finished; its heartbeat
was only written between builds, so the mod (and a second copy he started) took it for dead, and
the second copy's build of today's route never finished either. Now:
- request.txt is only built when it is new: the last finished build id is kept in
  helper_done.txt, and at start a request older than STALE_REQUEST_S (10 min) is skipped
  ("skipped stale request ...").
- a heartbeat thread writes helper_alive.txt every second during a build, with
  "busy <build id> <seconds>" after the version (the mod shows it).
- each build runs in its own Python process (same Python, stripmap.py --detached) with a
  time limit (BUILD_TIMEOUT_S 120 s; DCSCREW_STRIPMAP_TIMEOUT_S sets another). A crash, a
  MemoryError or a hang fails that build only: status.txt gets state=error with the reason, the
  log the exit code and the end of its error output, and the helper keeps running. If that
  process can't be started the build runs in this one as before.
ASSUMED (not tested in DCS / on Toni's PC): what kept his builds from finishing (see PENDING.md).

v0.33 (DCSCrew v1.30): Toni's v1.29 log/screenshot - with Windows Terminal as the
default terminal, an empty "cmd.exe" tab stayed open while the helper ran, even
started with 'start "" /MIN' (no /B). cmd's start lets the child inherit handles,
so this pythonw probably held the terminal's console (ConPTY) handle. Now, on
Windows, the copy that DCS (or a double-click) starts frees any console and starts
itself again detached (--detached: DETACHED_PROCESS, new process group, no
inherited handles, stdin/out/err to NUL), then quits at once, so cmd and the tab
can close. That first copy writes no heartbeat and stops no other copy; if the
new start fails it carries on itself as before.
ASSUMED (not tested in DCS / on Toni's PC): the inherited handle is what kept the
tab open, and the detached copy holds none.

v0.32 (DCSCrew v1.25): each build reloads kneeboard_core (and any other module from
this folder) before stripmap - a v0.31 copy left running from the previous DCS
session kept the old kneeboard_core and every v1.24 build failed with
"cannot import name 'draw_minute_marks'". A copy that sees a newer helper's
heartbeat stops at once (no two copies reading request.txt); an older copy
that could not be stopped is tried again every minute. The mod starts this
file at DCS start when the running copy is older (HelperStart.lua).

v0.31: the heartbeat file carries the helper version. A copy from before
v0.31 still running (it can't draw the diversion map) is stopped and
replaced when you double-click this file; a copy of the same version
keeps running and this one quits.

For PCs where DCS doesn't start programs from its hooks (the strip-map
window then says "DCS didn't start Python"). Double-click this file once
(before or while DCS runs). It has no window; it watches
Saved Games\DCS\DCSCrew\StripMap\request.txt, which the mod writes
whenever it wants maps, and builds them with stripmap.py. It quits by itself
within 5 seconds after DCS is closed (v0.36), or after 15 minutes if DCS
hasn't been started since the helper started. Only one copy runs at a time.

Start it with Windows instead: press Win+R, type  shell:startup , and put a
shortcut to this file in that folder.

Needs Pillow for the Python that opens .pyw files:  py -m pip install pillow
Log: Saved Games\DCS\DCSCrew\StripMap\helper_log.txt
"""
import importlib
import os
import subprocess
import sys
import threading
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
# this file is in <Saved Games\DCS>\Mods\Services\DCSCrew\Common\StripMap (DCSCrew v1.23)
# or <Saved Games\DCS>\Scripts\DCSCrew\Common\StripMap (v1.00-v1.22)


def find_writedir(here):
    r"""Saved Games\DCS: the part before Mods\Services\DCSCrew or Scripts\DCSCrew."""
    parts = os.path.normpath(here).replace("/", "\\").split("\\")
    low = [p.lower() for p in parts]
    for i in range(len(low) - 2, 0, -1):
        if low[i] == "dcscrew" and (low[i - 1] == "scripts" or (low[i - 1] == "services" and i >= 2 and low[i - 2] == "mods")):
            cut = i - 1 if low[i - 1] == "scripts" else i - 2
            return "\\".join(parts[:cut]) if os.sep == "\\" else os.sep.join(parts[:cut])
    return os.path.abspath(os.path.join(here, "..", "..", "..", ".."))


WRITEDIR = find_writedir(HERE)
WORK = os.path.join(WRITEDIR, "DCSCrew", "StripMap")
REQUEST = os.path.join(WORK, "request.txt")
ALIVE = os.path.join(WORK, "helper_alive.txt")
LOG = os.path.join(WORK, "helper_log.txt")
IDLE_QUIT_S = 15 * 60
DCS_CHECK_S = 5.0            # v0.36: was 60 s
POLL_S = 0.5
DONE = os.path.join(WORK, "helper_done.txt")          # v0.34: last finished build id
CHILD_ERR = os.path.join(WORK, "helper_build_err.txt")  # v0.34: the build process's error output
STALE_REQUEST_S = 10 * 60    # v0.34: at start, an older request.txt is not built
BUILD_TIMEOUT_S = 120        # v0.34: a build process running longer is stopped
BEAT_S = 1.0                 # v0.34: heartbeat during a build
CREATE_NO_WINDOW = 0x08000000
HELPER_VERSION = "0.36"      # kept in sync with HelperStart.lua (stripmap_clock_test, stripmap_helper_test)
DETACHED_ARG = "--detached"  # v0.33: this copy was started detached by the first one
IS_WINDOWS = os.name == "nt"
DETACHED_PROCESS = 0x00000008
CREATE_NEW_PROCESS_GROUP = 0x00000200


def log(msg):
    try:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(time.strftime("[%H:%M:%S] ") + msg + "\n")
    except OSError:
        pass


def other_copy():
    """(pid, version) of another helper with a fresh heartbeat, else None. Version "" = before v0.31."""
    try:
        with open(ALIVE, encoding="utf-8") as f:
            parts = f.read().split()
        pid = int(parts[0])
        if pid == os.getpid() or time.time() - os.path.getmtime(ALIVE) >= 5:
            return None
        ver = parts[2][1:] if len(parts) > 2 and parts[2].startswith("v") else ""
        return pid, ver
    except (OSError, ValueError, IndexError):
        return None


def other_copy_running():
    return other_copy() is not None


def vkey(v):
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return (0,)


def stop_pid(pid):
    # ASSUMED (not tested on Toni's PC): taskkill /F stops a pythonw.exe of the same user without
    # a prompt; if not, the older copy is tried again every minute and the log says so
    if os.name != "nt":
        return False
    try:
        r = subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, text=True, timeout=10,
                           creationflags=0x08000000)
        return r.returncode == 0
    except Exception:
        return False


def local_modules():
    """(v0.32) names of the loaded modules that are files in this folder, except stripmap
    and this script."""
    here = os.path.normcase(os.path.abspath(HERE))
    out = []
    for name, mod in list(sys.modules.items()):
        f = getattr(mod, "__file__", None)
        if not f or name in ("__main__", "stripmap") or mod is sys.modules.get("__main__"):
            continue
        try:
            if os.path.normcase(os.path.dirname(os.path.abspath(f))) == here:
                out.append(name)
        except (TypeError, ValueError):
            pass
    return sorted(out)


def reload_modules(stripmap):
    """(v0.32) kneeboard_core and the other local modules first, then stripmap, so a newer
    stripmap.py never runs against an older kneeboard_core. Returns the new stripmap."""
    for name in local_modules():
        importlib.reload(sys.modules[name])
    return importlib.reload(stripmap)


def newer_copy():
    """(v0.32) (pid, version) of another helper whose fresh heartbeat says it is newer than
    this one (or the same version with a lower pid, so one of two same copies stays)."""
    other = other_copy()
    if not other:
        return None
    pid, ver = other
    if vkey(ver) > vkey(HELPER_VERSION) or (vkey(ver) == vkey(HELPER_VERSION) and pid < os.getpid()):
        return other
    return None


def dcs_running():
    if os.name != "nt":
        return True
    try:
        out = subprocess.run(["tasklist", "/FI", "IMAGENAME eq DCS.exe", "/NH"], capture_output=True,
                             text=True, timeout=10, creationflags=0x08000000).stdout  # no console window
        return "dcs.exe" in out.lower()
    except Exception:
        return True


def read_request():
    try:
        with open(REQUEST, encoding="utf-8") as f:
            lines = [l.rstrip("\r\n") for l in f]
    except OSError:
        return None, None
    if not lines or lines[-1] != "end" or not lines[0].startswith("build="):
        return None, None          # being written
    return lines[0][6:], [l[4:] for l in lines[1:-1] if l.startswith("arg=")]


def free_console():
    """v0.33: let go of a console this process may have been given (guarded; Windows only)."""
    if not IS_WINDOWS:
        return False
    try:
        import ctypes
        return bool(ctypes.windll.kernel32.FreeConsole())
    except Exception:
        return False


def detach_needed(argv):
    """v0.33: relaunch detached? On Windows, unless this copy is already the detached one."""
    return IS_WINDOWS and DETACHED_ARG not in argv


def relaunch(argv):
    """v0.33: start this file again, detached, with the same arguments plus --detached.
    The new process gets no handles from this one (close_fds, std handles to NUL), no
    console (DETACHED_PROCESS) and its own process group. Returns its pid, or None."""
    # ASSUMED (not tested in DCS): CREATE_NO_WINDOW is not added - it is for console programs and is
    # ignored with DETACHED_PROCESS; pythonw.exe has no window anyway.
    try:
        p = subprocess.Popen([sys.executable, os.path.abspath(__file__)] + list(argv) + [DETACHED_ARG],
                             creationflags=DETACHED_PROCESS | CREATE_NEW_PROCESS_GROUP, close_fds=True,
                             stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             cwd=HERE)
        return p.pid
    except Exception as e:
        log(f"helper {HELPER_VERSION}: could not start detached ({type(e).__name__}: {e}) - running here")
        return None


def close_leftover_cmd():
    """v0.35: end the cmd.exe DCS left open (Windows Terminal tab), see leftover_cmd.py. Logs one line,
    never raises; returns the outcome ("closed", "left", "gone", "off", "failed")."""
    try:
        if HERE not in sys.path:
            sys.path.insert(0, HERE)
        import leftover_cmd
        outcome, msg = leftover_cmd.close_leftover_cmd(work=WORK)
    except Exception as e:
        outcome, msg = "failed", f"could not close the leftover cmd.exe window ({type(e).__name__}: {e})"
    log(f"helper {HELPER_VERSION}: {msg}")
    return outcome


def build_timeout():
    """v0.34: BUILD_TIMEOUT_S, or DCSCREW_STRIPMAP_TIMEOUT_S (seconds) when set"""
    try:
        v = float(os.environ.get("DCSCREW_STRIPMAP_TIMEOUT_S") or BUILD_TIMEOUT_S)
        return v if v > 0 else BUILD_TIMEOUT_S
    except ValueError:
        return BUILD_TIMEOUT_S


def heartbeat_text(busy=None, since=None):
    text = f"{os.getpid()} {time.time():.0f} v{HELPER_VERSION}"
    if busy:
        text += f" busy {busy} {max(0, int(time.time() - (since or time.time())))}"
    return text + "\n"


def write_heartbeat(busy=None, since=None):
    try:
        with open(ALIVE, "w", encoding="utf-8") as f:
            f.write(heartbeat_text(busy, since))
    except OSError:
        pass


class Heartbeat:
    """v0.34: keeps helper_alive.txt fresh while a build runs (\"... busy <id> <s>\")."""
    def __init__(self, period=None):
        self.period = BEAT_S if period is None else period
        self.busy, self.since, self._stop, self._thread = None, None, None, None

    def start(self, build_id):
        self.stop()
        self.busy, self.since = build_id, time.time()
        self._stop = threading.Event()
        write_heartbeat(self.busy, self.since)
        self._thread = threading.Thread(target=self._run, args=(self._stop,), daemon=True)
        self._thread.start()

    def _run(self, ev):
        while not ev.wait(self.period):
            write_heartbeat(self.busy, self.since)

    def stop(self):
        if self._stop:
            self._stop.set()
            self._thread.join(5)
        self._stop = self._thread = None
        if self.busy:
            self.busy = None
            write_heartbeat()


def read_done():
    try:
        with open(DONE, encoding="utf-8") as f:
            return f.read().strip() or None
    except OSError:
        return None


def save_done(build_id):
    try:
        with open(DONE, "w", encoding="utf-8") as f:
            f.write(str(build_id) + "\n")
    except OSError:
        pass


def stale_at_start(build_id, done):
    """v0.34: why the request found at start is not built, or None (build it)"""
    if not build_id:
        return None
    if build_id == done:
        return f"request {build_id} already built"
    try:
        age = time.time() - os.path.getmtime(REQUEST)
    except OSError:
        return None
    if age > STALE_REQUEST_S:
        return f"skipped stale request {build_id} (written {age / 60:.0f} min before the helper started)"
    return None


def arg_after(args, name):
    try:
        return args[args.index(name) + 1]
    except (ValueError, IndexError):
        return None


def status_of(out, build_id):
    """state= of status.txt in out when it is for this build, else None"""
    try:
        with open(os.path.join(out, "status.txt"), encoding="utf-8") as f:
            kv = dict(l.rstrip("\r\n").split("=", 1) for l in f if "=" in l)
    except OSError:
        return None
    return kv.get("state") if kv.get("build") == str(build_id) else None


def write_error(out, build_id, message):
    """v0.34: state=error for this build (one step, like stripmap.write_status)"""
    if not out:
        return False
    try:
        os.makedirs(out, exist_ok=True)
        path = os.path.join(out, "status.txt")
        with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
            f.write(f"build={build_id}\nstate=error\nmessage=" + message.replace("\n", " ").replace("|", " ") + "\n")
        os.replace(path + ".tmp", path)
        return True
    except OSError:
        return False


def err_lines():
    try:
        with open(CHILD_ERR, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return []
    return [l.strip() for l in text.splitlines() if l.strip()]


def err_tail(n=300):
    """the end of the build process's error output, without its own "stripmap: " notes"""
    lines = [l for l in err_lines() if not l.startswith("stripmap: ")]
    return " | ".join(lines[-3:])[-n:]


def run_child(args, timeout):
    """v0.34: stripmap.py in its own process. ("exit", rc) / ("timeout", None), or None when
    the process could not be started (then the build runs in this one)."""
    cmd = [sys.executable, "-B", os.path.join(HERE, "stripmap.py")] + list(args) + [DETACHED_ARG]
    try:
        with open(CHILD_ERR, "w", encoding="utf-8") as err:
            p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=err, cwd=HERE,
                                 env=dict(os.environ, DCSCREW_HELPER_CHILD="1"),
                                 creationflags=CREATE_NO_WINDOW if IS_WINDOWS else 0)
    except Exception as e:
        log(f"could not start the build process ({type(e).__name__}: {e}) - building here")
        return None
    def stop():
        try:
            p.kill()
            p.wait(10)
        except Exception:
            pass
    try:
        return "exit", p.wait(timeout)
    except subprocess.TimeoutExpired:
        stop()
        return "timeout", None
    except BaseException:
        stop()                                         # waiting failed: don't leave it running
        raise


def build_isolated(build_id, args, hb=None):
    """v0.34: one build; whatever happens in it the helper goes on. Returns the exit code
    (None after a timeout)."""
    out = arg_after(args, "--out")
    timeout = build_timeout()
    if hb:
        hb.start(build_id)
    try:
        res = run_child(args, timeout)
        if res is None:
            return build_in_process(build_id, args)
        kind, rc = res
        for line in err_lines():                       # v1.36: e.g. "file X too slow - skipped"
            if line.startswith("stripmap: "):
                log(f"build {build_id}: {line[10:]}")
        state = status_of(out, build_id) if out else None
        if kind == "timeout":
            log(f"build {build_id} stopped after {timeout:.0f} s (time limit) - {err_tail() or 'no error output'}")
            write_error(out, build_id, f"Map build stopped after {timeout:.0f} s (too slow or stuck) - "
                        "see helper_log.txt. The helper keeps running")
            return None
        if rc == 0 and state == "ok":
            log(f"build {build_id} finished (0)")
        elif state == "error":
            log(f"build {build_id} finished ({rc}) - error reported in status.txt"
                + (f" - {err_tail()}" if err_tail() else ""))
        else:
            tail = err_tail()
            log(f"build {build_id} crashed (exit code {rc}) - {tail or 'no error output'}")
            last = tail.split(" | ")[-1] if tail else ""
            write_error(out, build_id, f"Map build crashed (exit code {rc})" + (f": {last[:120]}" if last else "")
                        + " - the helper keeps running")
        return rc
    finally:
        if hb:
            hb.stop()
        save_done(build_id)


def build_in_process(build_id, args):
    """as before v0.34 (the build process could not be started)"""
    try:
        sys.path.insert(0, HERE)
        import stripmap
        stripmap = reload_modules(stripmap)
        rc = stripmap.main(args)
        log(f"build {build_id} finished ({rc})")
        return rc
    except SystemExit as e:
        log(f"build {build_id}: bad arguments ({e})")
        write_error(arg_after(args, "--out"), build_id,
                    "StripMap helper could not read the request - double-click StripMap helper.pyw again")
    except Exception:
        log(traceback.format_exc())
    return None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else list(argv)
    os.makedirs(WORK, exist_ok=True)
    free_console()                                     # v0.33 (guarded)
    if detach_needed(argv):                            # v0.33: no heartbeat, no taskkill before this
        pid = relaunch(argv)
        if pid:
            log(f"helper {HELPER_VERSION} started detached (pid {pid}) - this copy (pid {os.getpid()}) quits")
            close_leftover_cmd()                       # v0.35: the Windows Terminal tab
            return 0
    other = other_copy()
    if other:
        pid, ver = other
        if vkey(ver) >= vkey(HELPER_VERSION):
            return 0                                   # an up-to-date copy is already running
        log(f"older helper (pid {pid}, version {ver or 'before 0.31'}) running - stopping it")
        log(f"stopped pid {pid}" if stop_pid(pid) else f"could not stop pid {pid} - close pythonw.exe in Task Manager")
    log(f"helper {HELPER_VERSION} started (Python {sys.version.split()[0]}, {sys.executable})")
    done, last_busy, last_dcs_check, last_stop_try = read_done(), time.time(), 0, time.time()
    seen_dcs = False                                   # v0.36: DCS seen running by this copy
    hb = Heartbeat()
    # v0.34: a request left from before the helper started is built only when it is recent
    first_id, _ = read_request()
    why = stale_at_start(first_id, done)
    if why:
        log(why)
        done = first_id
    while True:
        newer = newer_copy()                       # v0.32: a newer copy took over - leave request.txt to it
        if newer:
            log(f"helper {newer[1] or '?'} (pid {newer[0]}) is running - this {HELPER_VERSION} stops")
            return 0
        older = other_copy()
        if older and time.time() - last_stop_try > 60:   # v0.32: an older copy still writes the heartbeat
            last_stop_try = time.time()
            log(f"older helper (pid {older[0]}, version {older[1] or 'before 0.31'}) still running - stopping it")
            log(f"stopped pid {older[0]}" if stop_pid(older[0]) else f"could not stop pid {older[0]}")
        write_heartbeat()
        build_id, args = read_request()
        if build_id and build_id != done:
            done, last_busy = build_id, time.time()
            log(f"build {build_id}")
            try:
                build_isolated(build_id, args, hb)      # v0.34: own process, time limit, heartbeat thread
            except Exception:
                log(traceback.format_exc())
            last_busy = time.time()
        now = time.time()
        if now - last_dcs_check >= DCS_CHECK_S:
            last_dcs_check = now
            if dcs_running():
                last_busy, seen_dcs = now, True
            elif seen_dcs:                             # v0.36: DCS was running and is gone - stop now
                log("DCS closed - helper stops")
                try:
                    os.remove(ALIVE)
                except OSError:
                    pass
                return 0
        if now - last_busy > IDLE_QUIT_S:
            log("DCS not running for 15 minutes - helper stops")
            try:
                os.remove(ALIVE)
            except OSError:
                pass
            return 0
        time.sleep(POLL_S)


if __name__ == "__main__":
    sys.exit(main())
