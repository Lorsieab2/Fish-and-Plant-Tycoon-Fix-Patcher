"""Window-only live look: copy a patched game to a test folder, start it, wait, PrintWindow (full content) every
large visible window of the process, end it without saving. Usage: window_shot.py <game folder> <test dir> <out png> <secs>"""
import ctypes
import ctypes.wintypes as wt
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image

src, test, out, wait = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3]), float(sys.argv[4])
user32, gdi32 = ctypes.WinDLL("user32"), ctypes.WinDLL("gdi32")
ctypes.windll.shcore.SetProcessDpiAwareness(2)
if test.exists():
    shutil.rmtree(test)
shutil.copytree(src, test)
exe = next(p for p in test.glob("*.exe") if "uninst" not in p.name.lower())
proc = subprocess.Popen([str(exe)], cwd=str(test))


def windows():
    found = []

    @ctypes.WINFUNCTYPE(wt.BOOL, wt.HWND, wt.LPARAM)
    def cb(hwnd, _):
        p = wt.DWORD()
        user32.GetWindowThreadProcessId(hwnd, ctypes.byref(p))
        if p.value == proc.pid and user32.IsWindowVisible(hwnd):
            r = wt.RECT()
            user32.GetWindowRect(hwnd, ctypes.byref(r))
            found.append((hwnd, r.right - r.left, r.bottom - r.top))
        return True
    user32.EnumWindows(cb, 0)
    return found


def grab(hwnd, w, h):
    hdc = user32.GetWindowDC(hwnd)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mem, bmp)
    ok = user32.PrintWindow(hwnd, mem, 2)                    # PW_RENDERFULLCONTENT
    buf = ctypes.create_string_buffer(w * h * 4)

    class BIH(ctypes.Structure):
        _fields_ = [("biSize", wt.DWORD), ("biWidth", wt.LONG), ("biHeight", wt.LONG), ("biPlanes", wt.WORD),
                    ("biBitCount", wt.WORD), ("biCompression", wt.DWORD), ("biSizeImage", wt.DWORD),
                    ("biXPelsPerMeter", wt.LONG), ("biYPelsPerMeter", wt.LONG), ("biClrUsed", wt.DWORD),
                    ("biClrImportant", wt.DWORD)]
    bih = BIH(ctypes.sizeof(BIH), w, -h, 1, 32, 0, 0, 0, 0, 0, 0)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bih), 0)
    gdi32.DeleteObject(bmp); gdi32.DeleteDC(mem); user32.ReleaseDC(hwnd, hdc)
    return ok, Image.frombuffer("RGBA", (w, h), buf, "raw", "BGRA", 0, 1).convert("RGB")


try:
    time.sleep(wait)
    wins = windows()
    print("windows", [(w, h) for _, w, h in wins])
    big = [x for x in wins if x[1] >= 600]
    if big:
        hwnd, w, h = big[0]
        user32.ShowWindow(hwnd, 3)
        time.sleep(4)
        r = wt.RECT(); user32.GetWindowRect(hwnd, ctypes.byref(r))
        for i in range(2):
            ok, im = grab(hwnd, r.right - r.left, r.bottom - r.top)
            im.save(out.with_name(f"{out.stem}-{i}.png"))
            print("printwindow", ok, im.size)
            time.sleep(3)
    print("alive", proc.poll() is None)
finally:
    proc.kill()
    proc.wait()
