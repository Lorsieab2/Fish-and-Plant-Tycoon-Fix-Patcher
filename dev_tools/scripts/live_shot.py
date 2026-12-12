"""Live look at one preview build: copy it to a test folder, start it, maximize its window, grab only the window's
area of the screen a few times, then end it (no save). Usage: live_shot.py <preview game folder> <test dir> <out png>"""
import ctypes
import ctypes.wintypes as wt
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import ImageGrab

src, test, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
user32 = ctypes.WinDLL("user32", use_last_error=True)
ctypes.windll.shcore.SetProcessDpiAwareness(2)

if test.exists():
    shutil.rmtree(test)
shutil.copytree(src, test)
exe = next(p for p in test.glob("*.exe") if "uninst" not in p.name.lower())
proc = subprocess.Popen([str(exe)], cwd=str(test))


def windows_of(pid):
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == pid and user32.IsWindowVisible(hwnd):
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            if r.right - r.left >= 600:
                found.append(hwnd)
        return True
    user32.EnumWindows(cb, 0)
    return found


try:
    hwnd = None
    for _ in range(60):
        time.sleep(0.5)
        w = windows_of(proc.pid)
        if w:
            hwnd = w[0]
            break
    if hwnd is None:
        raise SystemExit("no window")
    time.sleep(float(sys.argv[4]) if len(sys.argv) > 4 else 6)   # past the splash
    user32.ShowWindow(hwnd, 3)                      # SW_MAXIMIZE
    user32.SetForegroundWindow(hwnd)
    time.sleep(5)
    for i in range(4):
        r = wt.RECT()
        user32.GetClientRect(hwnd, ctypes.byref(r))
        pt = wt.POINT(0, 0)
        user32.ClientToScreen(hwnd, ctypes.byref(pt))
        box = (pt.x, pt.y, pt.x + r.right, pt.y + r.bottom)
        user32.SwitchToThisWindow(hwnd, True)
        user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)   # HWND_TOPMOST, no move/size/activate
        time.sleep(1)
        if "--topmost" in sys.argv:
            ImageGrab.grab(bbox=box, all_screens=True).save(out.with_name(f"{out.stem}-{i}.png"))
            print("shot (topmost)", box)
        elif user32.GetForegroundWindow() != hwnd:
            print("not in front; shot skipped")
        else:
            ImageGrab.grab(bbox=box, all_screens=True).save(out.with_name(f"{out.stem}-{i}.png"))
            print("shot", box)
        time.sleep(3)
    print("alive", proc.poll() is None)
finally:
    proc.kill()                                     # ended without saving
    proc.wait()
