"""Speed check of one patched game copy: copy it to a test folder, start it, wait past the splash, maximize the window
(or leave it at 800x600 with --small), then measure the process's CPU time and memory over N seconds, grab one
window-only picture, and end it without saving.  Prints: label, CPU % of one core, peak working set MB.
Usage: perf_run.py <game folder> <test dir> <out png> <label> <seconds> [--small]"""
import ctypes
import ctypes.wintypes as wt
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import ImageGrab

src, test, out, label, secs = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4], float(sys.argv[5])
small = "--small" in sys.argv
user32, k32 = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32")
psapi = ctypes.WinDLL("psapi")
ctypes.windll.shcore.SetProcessDpiAwareness(2)
if test.exists():
    shutil.rmtree(test)
shutil.copytree(src, test)
exe = next(p for p in test.glob("*.exe") if "uninst" not in p.name.lower())
proc = subprocess.Popen([str(exe)], cwd=str(test))


class PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t), ("a", ctypes.c_size_t), ("b", ctypes.c_size_t),
                ("c", ctypes.c_size_t), ("d", ctypes.c_size_t), ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t)]


def cpu_seconds(h):
    c, e, k, u = wt.FILETIME(), wt.FILETIME(), wt.FILETIME(), wt.FILETIME()
    k32.GetProcessTimes(h, ctypes.byref(c), ctypes.byref(e), ctypes.byref(k), ctypes.byref(u))
    return ((k.dwHighDateTime << 32 | k.dwLowDateTime) + (u.dwHighDateTime << 32 | u.dwLowDateTime)) / 1e7


def window():
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == proc.pid and user32.IsWindowVisible(hwnd):
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right - r.left >= 600:
                found.append(hwnd)
        return True
    user32.EnumWindows(cb, 0)
    return found[0] if found else None


try:
    h = k32.OpenProcess(0x1000 | 0x0010, False, proc.pid)      # QUERY_LIMITED_INFORMATION | VM_READ
    hwnd = None
    for _ in range(120):
        time.sleep(0.5)
        hwnd = window()
        if hwnd:
            break
    if hwnd is None:
        raise SystemExit("no window")
    time.sleep(25)                                             # past the splash, into the game
    if not small:
        user32.ShowWindow(hwnd, 3)                             # maximized: the filter / Upscaled Art at work
    user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)
    time.sleep(8)                                              # art loaded, settled
    c0, t0 = cpu_seconds(h), time.perf_counter()
    time.sleep(secs)
    c1, t1 = cpu_seconds(h), time.perf_counter()
    pmc = PMC()
    pmc.cb = ctypes.sizeof(PMC)
    psapi.GetProcessMemoryInfo(h, ctypes.byref(pmc), pmc.cb)
    r = wt.RECT()
    user32.GetWindowRect(hwnd, ctypes.byref(r))
    ImageGrab.grab((r.left, r.top, r.right, r.bottom), all_screens=True).save(out)
    print(f"{label}: CPU {100 * (c1 - c0) / (t1 - t0):.1f}% of one core, peak RAM "
          f"{pmc.PeakWorkingSetSize / 2**20:.0f} MB, window {r.right - r.left}x{r.bottom - r.top}, "
          f"alive {proc.poll() is None}")
finally:
    proc.kill()                                                # ended without saving
    proc.wait()
