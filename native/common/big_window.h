/* Big Window (1024x768) -- shared by Fish Tycoon's and Plant Tycoon's "Big Window.dll".

   The owner (2026-12-05), after Virtual Families 1's window: "I want that for all games", "Always big" (with the
   Sharp Picture filter on or off).  The game's 800x600 window is made 1024x768 (New Believers' window size, which
   the Virtual Villagers and Virtual Families patchers use for every game) about the same middle.  The games are not
   DPI aware, so these are Windows' scaled pixels: at 150% display scaling the window is 1536x1152 on the screen.

   1024x768 is exactly 4:3, the picture's shape, so it fills the window with no black bars.  When 1024x768 and the
   window's frame do not fit the monitor's work area (a small screen), the largest 4:3 size that does is used, but
   never smaller than the game's own size: then the window is left as it is.  The window is moved, if it must be,
   so all of it stays on that monitor.  Nothing is saved anywhere. */
#ifndef FTFP_BIG_WINDOW_H
#define FTFP_BIG_WINDOW_H

#include <windows.h>
#include <string.h>
#include <wchar.h>

#define BW_W 1024
#define BW_H 768

/* The client size for a window whose client may be at most room_w x room_h: 1024x768, else the largest 4:3 size
   that fits; 0 when that is smaller than min_w x min_h (then nothing changes). */
static int bw_client_size(int room_w, int room_h, int min_w, int min_h, int *w, int *h) {
    int k = BW_W / 4;
    if (room_w / 4 < k) k = room_w / 4;
    if (room_h / 3 < k) k = room_h / 3;
    if (k <= 0 || 4 * k < min_w || 3 * k < min_h) return 0;
    *w = 4 * k;
    *h = 3 * k;
    return 1;
}

/* Where a window of outer size ow x oh goes: its middle where the middle (cx, cy) was, then moved inside `work`. */
static void bw_place(const RECT *work, int cx, int cy, int ow, int oh, int *x, int *y) {
    *x = cx - ow / 2;
    *y = cy - oh / 2;
    if (*x + ow > work->right) *x = work->right - ow;
    if (*y + oh > work->bottom) *y = work->bottom - oh;
    if (*x < work->left) *x = work->left;
    if (*y < work->top) *y = work->top;
}

/* Makes a normal (not minimized, not maximized) window's client area big; 1 when it is now. */
static int bw_enlarge(HWND window, int min_w, int min_h) {
    RECT outer, client;
    MONITORINFO monitor;
    HMONITOR on;
    int frame_w, frame_h, w, h, x, y;
    if (window == NULL || IsIconic(window) || IsZoomed(window)) return 0;
    if (!GetWindowRect(window, &outer) || !GetClientRect(window, &client)) return 0;
    frame_w = (outer.right - outer.left) - client.right;
    frame_h = (outer.bottom - outer.top) - client.bottom;
    on = MonitorFromWindow(window, MONITOR_DEFAULTTONEAREST);
    ZeroMemory(&monitor, sizeof(monitor));
    monitor.cbSize = sizeof(monitor);
    if (on == NULL || !GetMonitorInfoW(on, &monitor)) return 0;
    if (!bw_client_size((monitor.rcWork.right - monitor.rcWork.left) - frame_w,
                        (monitor.rcWork.bottom - monitor.rcWork.top) - frame_h, min_w, min_h, &w, &h)) {
        return 0;
    }
    if (w == client.right && h == client.bottom) return 1;
    bw_place(&monitor.rcWork, (outer.left + outer.right) / 2, (outer.top + outer.bottom) / 2, w + frame_w,
             h + frame_h, &x, &y);
    return SetWindowPos(window, NULL, x, y, w + frame_w, h + frame_h, SWP_NOZORDER | SWP_NOACTIVATE) != 0;
}

/* "<this DLL's folder>\Big Window.log": one line, the install's result. */
static void bw_write_log(HMODULE self, const char *line) {
    wchar_t path[1024];
    DWORD n = GetModuleFileNameW(self, path, 1024), written;
    wchar_t *slash;
    HANDLE file;
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return;
    slash[1] = L'\0';
    if (wcslen(path) + 16 >= 1024) return;
    wcscat_s(path, 1024, L"Big Window.log");
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)strlen(line), &written, NULL);
    CloseHandle(file);
}

#endif
