"""Drive one test copy of a game from a command file, so menus can be clicked step by step.
Usage: game_driver.py <game folder> <test dir> <exe name> <commands file> <shots dir>
The game folder is copied to <test dir>, its exe renamed <exe name> (so its saves go to Documents/LDW/<exe stem>).
Commands, one per line, appended to the commands file (each run once, in order):
  click X Y         left click at game pixel (X, Y) of the 800x600 picture (injected window messages)
  key VK            a key press (virtual-key code, decimal)
  shot NAME         window-only picture to <shots dir>/NAME.png
  max               maximize the window
  measure SECS      CPU % of one core and peak RAM over SECS -> printed
  quit              end the game without saving
Prints one line per command done.  Ends the game (no save) on quit, on any error, or after 30 minutes."""
import ctypes
import ctypes.wintypes as wt
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import ImageGrab

src, test, exe_name, cmds, shots = (Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]),
                                    Path(sys.argv[5]))
user32, k32, psapi = ctypes.WinDLL("user32"), ctypes.WinDLL("kernel32"), ctypes.WinDLL("psapi")
ctypes.windll.shcore.SetProcessDpiAwareness(2)
user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
if test.exists():
    shutil.rmtree(test)
shutil.copytree(src, test)
old = next(p for p in test.glob("*.exe") if "uninst" not in p.name.lower())
exe = old.rename(test / exe_name)
shots.mkdir(parents=True, exist_ok=True)
cmds.write_text("", encoding="utf-8")
proc = subprocess.Popen([str(exe)], cwd=str(test))
handle = k32.OpenProcess(0x1000 | 0x0010, False, proc.pid)


class PMC(ctypes.Structure):
    _fields_ = [("cb", wt.DWORD), ("PageFaultCount", wt.DWORD), ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t)] + [(f"x{i}", ctypes.c_size_t) for i in range(6)]


def cpu_seconds():
    t = [wt.FILETIME() for _ in range(4)]
    k32.GetProcessTimes(handle, *[ctypes.byref(x) for x in t])
    return sum((x.dwHighDateTime << 32 | x.dwLowDateTime) for x in t[2:]) / 1e7


def window():
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        r = wt.RECT()
        user32.GetWindowRect(hwnd, ctypes.byref(r))
        if p.value == proc.pid and user32.IsWindowVisible(hwnd) and r.right - r.left >= 600:
            found.append(hwnd)
        return True
    user32.EnumWindows(cb, 0)
    return found[0] if found else None


def shot_window(hwnd, path):
    """The window's own pixels via PrintWindow (PW_RENDERFULLCONTENT), whatever covers it on screen."""
    from PIL import Image
    gdi32 = ctypes.WinDLL("gdi32")
    H = ctypes.c_void_p
    user32.GetDC.restype = H
    user32.GetDC.argtypes = [wt.HWND]
    user32.ReleaseDC.argtypes = [wt.HWND, H]
    user32.PrintWindow.argtypes = [wt.HWND, H, wt.UINT]
    gdi32.CreateCompatibleDC.restype = H
    gdi32.CreateCompatibleDC.argtypes = [H]
    gdi32.CreateCompatibleBitmap.restype = H
    gdi32.CreateCompatibleBitmap.argtypes = [H, ctypes.c_int, ctypes.c_int]
    gdi32.SelectObject.restype = H
    gdi32.SelectObject.argtypes = [H, H]
    gdi32.GetDIBits.argtypes = [H, H, wt.UINT, wt.UINT, ctypes.c_void_p, ctypes.c_void_p, wt.UINT]
    gdi32.DeleteObject.argtypes = [H]
    gdi32.DeleteDC.argtypes = [H]
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    w, h = r.right, r.bottom
    hdc = user32.GetDC(hwnd)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mem, bmp)
    user32.PrintWindow(hwnd, mem, 1 | 2)                           # client area, full content
    buf = ctypes.create_string_buffer(w * h * 4)
    bmi = (ctypes.c_uint32 * 10)(40, w, (-h) & 0xFFFFFFFF, 1 | (32 << 16), 0, 0, 0, 0, 0, 0)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, bmi, 0)
    Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB").save(path)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(hwnd, hdc)


def to_client(hwnd, x, y):
    r = wt.RECT()
    user32.GetClientRect(hwnd, ctypes.byref(r))
    cw, ch = r.right, r.bottom
    s = min(cw / 800, ch / 600)
    return int((cw - 800 * s) / 2 + (x + 0.5) * s), int((ch - 600 * s) / 2 + (y + 0.5) * s)


start = time.time()
done = 0
try:
    hwnd = None
    while hwnd is None and time.time() - start < 60:
        time.sleep(0.5)
        hwnd = window()
    print("window", bool(hwnd), flush=True)
    while time.time() - start < 1800 and proc.poll() is None:
        try:                                                       # the run script may be writing it right now
            lines = [x for x in cmds.read_text(encoding="utf-8").splitlines() if x.strip()]
        except OSError:
            time.sleep(0.3)
            continue
        if done >= len(lines):
            time.sleep(0.3)
            continue
        cmd = lines[done].split()
        done += 1
        if cmd[0] == "click":
            cx, cy = to_client(hwnd, int(cmd[1]), int(cmd[2]))
            lp = (cy << 16) | (cx & 0xFFFF)
            user32.PostMessageW(hwnd, 0x0200, 0, lp)              # WM_MOUSEMOVE
            time.sleep(0.15)
            user32.PostMessageW(hwnd, 0x0201, 1, lp)              # WM_LBUTTONDOWN
            time.sleep(0.1)
            user32.PostMessageW(hwnd, 0x0202, 0, lp)              # WM_LBUTTONUP
            time.sleep(0.8)
        elif cmd[0] == "key":
            vk = int(cmd[1])
            user32.PostMessageW(hwnd, 0x0100, vk, 1)
            time.sleep(0.1)
            user32.PostMessageW(hwnd, 0x0101, vk, 0xC0000001)
            time.sleep(0.8)
        elif cmd[0] == "max":
            user32.ShowWindow(hwnd, 3)
            time.sleep(3)
        elif cmd[0] == "shot":
            shot_window(hwnd, shots / f"{cmd[1]}.png")             # the game window only, never the screen
        elif cmd[0] == "measure":
            c0, t0 = cpu_seconds(), time.perf_counter()
            time.sleep(float(cmd[1]))
            c1, t1 = cpu_seconds(), time.perf_counter()
            pmc = PMC()
            pmc.cb = ctypes.sizeof(PMC)
            psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb)
            print(f"measure: CPU {100 * (c1 - c0) / (t1 - t0):.1f}% of one core, peak RAM "
                  f"{pmc.PeakWorkingSetSize / 2**20:.0f} MB", flush=True)
        elif cmd[0] == "quit":
            break
        print("done", " ".join(cmd), flush=True)
finally:
    proc.kill()                                                    # ended without saving
    proc.wait()
    print("ended", flush=True)
