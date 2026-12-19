r"""
leftover_cmd.py - DCSCrew v1.37 (StripMap helper v0.35): close the cmd.exe that DCS left open.

At DCS start HelperStart.lua runs os.execute('start "" /MIN "<pythonw>" "StripMap helper.pyw"').
DCS runs that through cmd.exe. With Windows Terminal as the default terminal, Toni's PC keeps a blank
tab titled C:\WINDOWS\system32\cmd.exe open (no "[process exited]", so the cmd.exe is apparently still
alive). v0.33's FreeConsole + detached relaunch did not remove it. Now the first (not --detached) copy,
once its detached copy is started, looks up its own parent with Toolhelp32 (no psutil). Only when that
parent is cmd.exe AND the cmd.exe's own parent is DCS.exe (so a user's own cmd is never touched) is it
ended with TerminateProcess(h, 0). Exit code 0, so Windows Terminal's default close-on-exit
("graceful") closes the tab. A console host (conhost.exe / OpenConsole.exe) whose parent is that
cmd.exe is ended too. A Windows Terminal's own OpenConsole (its parent is WindowsTerminal.exe) is not.

close_leftover_cmd() never raises; it returns (outcome, one log line):
  "closed"  closed the leftover cmd.exe window (pid N, parent DCS.exe)
  "left"    parent is X (pid N) - left alone / cmd.exe under X - left alone
  "gone"    parent process already gone - nothing to close
  "off"     DCSCREW_KEEP_CMD=1 or keep_cmd.txt - not checked
  "failed"  could not close ... (reason)

Opt-out: environment DCSCREW_KEEP_CMD=1, or a file keep_cmd.txt in Saved Games\DCS\DCSCrew\StripMap.

ASSUMED (not tested in DCS / on Toni's PC): the blank tab belongs to that cmd.exe and closes when it ends
with code 0; DCS.exe is the cmd.exe's parent (os.execute -> system() -> cmd.exe /c); the pid of an ended
parent is not reused by another cmd.exe under DCS in the moment between (also checked by start time
where Windows gives it).
"""
import ctypes
import os

KEEP_ENV = "DCSCREW_KEEP_CMD"
KEEP_FILE = "keep_cmd.txt"
DCS_EXES = ("dcs.exe", "dcs_server.exe")
CONSOLE_HOSTS = ("conhost.exe", "openconsole.exe")


def _base(exe):
    return os.path.basename(str(exe or "").replace("\\", "/")).lower()


class WinApi:
    """The real Windows calls (ctypes, kernel32). snapshot() -> {pid: (ppid, exe)};
    started(pid) -> creation time (100 ns units) or None; terminate(pid, code) -> None or an error text."""

    def __init__(self):
        from ctypes import wintypes
        self.ctypes, self.wt = ctypes, wintypes
        self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k = self.k32
        k.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
        k.CreateToolhelp32Snapshot.argtypes = [wintypes.DWORD, wintypes.DWORD]
        k.Process32FirstW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
        k.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(PROCESSENTRY32W)]
        k.OpenProcess.restype = ctypes.c_void_p
        k.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k.TerminateProcess.argtypes = [ctypes.c_void_p, wintypes.UINT]
        k.CloseHandle.argtypes = [ctypes.c_void_p]
        k.GetProcessTimes.argtypes = [ctypes.c_void_p] + [ctypes.POINTER(wintypes.FILETIME)] * 4

    def snapshot(self):
        c, k = self.ctypes, self.k32
        h = k.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
        if not h or h == INVALID_HANDLE:
            raise OSError(f"CreateToolhelp32Snapshot failed (error {c.get_last_error()})")
        try:
            e = PROCESSENTRY32W()
            e.dwSize = c.sizeof(PROCESSENTRY32W)
            out = {}
            ok = k.Process32FirstW(h, c.byref(e))
            while ok:
                out[int(e.th32ProcessID)] = (int(e.th32ParentProcessID), exe_name(e))
                ok = k.Process32NextW(h, c.byref(e))
            return out
        finally:
            k.CloseHandle(h)

    def started(self, pid):
        c, k, wt = self.ctypes, self.k32, self.wt
        h = k.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            return None
        try:
            t = [wt.FILETIME() for _ in range(4)]
            if not k.GetProcessTimes(h, *[c.byref(x) for x in t]):
                return None
            return (t[0].dwHighDateTime << 32) | t[0].dwLowDateTime
        finally:
            k.CloseHandle(h)

    def terminate(self, pid, code=0):
        c, k = self.ctypes, self.k32
        h = k.OpenProcess(PROCESS_TERMINATE | PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not h:
            err = c.get_last_error()
            return "access denied (error 5)" if err == 5 else f"OpenProcess failed (error {err})"
        try:
            if not k.TerminateProcess(h, code):
                err = c.get_last_error()
                return "access denied (error 5)" if err == 5 else f"TerminateProcess failed (error {err})"
            return None
        finally:
            k.CloseHandle(h)


TH32CS_SNAPPROCESS = 0x00000002
PROCESS_TERMINATE = 0x0001
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
INVALID_HANDLE = (1 << (8 * ctypes.sizeof(ctypes.c_void_p))) - 1     # (HANDLE)-1 as c_void_p gives it


def _entry_type():
    DWORD, LONG = ctypes.c_uint32, ctypes.c_int32

    class PROCESSENTRY32W(ctypes.Structure):
        # szExeFile as UTF-16 code units (c_wchar is 4 bytes outside Windows; the size test runs on Linux)
        _fields_ = [("dwSize", DWORD), ("cntUsage", DWORD), ("th32ProcessID", DWORD),
                    ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", DWORD), ("cntThreads", DWORD),
                    ("th32ParentProcessID", DWORD), ("pcPriClassBase", LONG), ("dwFlags", DWORD),
                    ("szExeFile", ctypes.c_uint16 * 260)]
    return PROCESSENTRY32W


PROCESSENTRY32W = _entry_type()


def exe_name(e):
    units = []
    for u in e.szExeFile:
        if not u:
            break
        units.append(u)
    return bytes(b for u in units for b in (u & 0xFF, u >> 8)).decode("utf-16-le", "replace")


def keep_requested(env=None, work=None):
    env = os.environ if env is None else env
    if str(env.get(KEEP_ENV, "")).strip() not in ("", "0"):
        return f"{KEEP_ENV}={env.get(KEEP_ENV)}"
    if work and os.path.isfile(os.path.join(work, KEEP_FILE)):
        return KEEP_FILE
    return None


def close_leftover_cmd(pid=None, api=None, env=None, work=None):
    """See the module text. Never raises."""
    try:
        why = keep_requested(env, work)
        if why:
            return "off", f"leftover cmd.exe check off ({why})"
        pid = os.getpid() if pid is None else pid
        api = api or WinApi()
        table = api.snapshot()
        me = table.get(pid)
        if not me:
            return "failed", f"could not close the leftover cmd.exe window: this process (pid {pid}) not in the process list"
        ppid = me[0]
        parent = table.get(ppid)
        if not parent:
            return "gone", f"parent process (pid {ppid}) already gone - nothing to close"
        pexe = _base(parent[1])
        if pexe != "cmd.exe":
            return "left", f"parent is {parent[1] or '?'} (pid {ppid}) - left alone"
        grand = table.get(parent[0])
        if not grand or _base(grand[1]) not in DCS_EXES:
            gname = grand[1] if grand else "an ended process"
            return "left", f"parent cmd.exe (pid {ppid}) runs under {gname} - left alone"
        # pid reuse: the cmd.exe must have started before this process (when Windows tells)
        try:
            t_cmd, t_me = api.started(ppid), api.started(pid)
        except Exception:
            t_cmd = t_me = None
        if t_cmd is not None and t_me is not None and t_cmd > t_me:
            return "left", f"cmd.exe (pid {ppid}) started after this process (pid reused) - left alone"
        hosts = [(p, v[1]) for p, v in table.items() if v[0] == ppid and _base(v[1]) in CONSOLE_HOSTS]
        err = api.terminate(ppid, 0)
        if err:
            return "failed", f"could not close the leftover cmd.exe window (pid {ppid}, parent {grand[1]}): {err}"
        msg = f"closed the leftover cmd.exe window (pid {ppid}, parent {grand[1]})"
        for hp, hexe in hosts:
            try:
                herr = api.terminate(hp, 0)
            except Exception as e:
                herr = f"{type(e).__name__}: {e}"
            msg += f"; its console host {hexe} (pid {hp}) " + ("closed" if not herr else f"not closed: {herr}")
        return "closed", msg
    except Exception as e:
        return "failed", f"could not close the leftover cmd.exe window ({type(e).__name__}: {e})"
