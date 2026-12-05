/* Big Window (Fish Tycoon) -- the game's window opens 1024x768 instead of 800x600 (../common/big_window.h), and is
   that size again whenever the game goes back to a window (after full screen, after the screensaver).

   THE GAME.  Fish Tycoon is an SDL 1.2 game: it asks for its picture with SDL_SetVideoMode (thunk 0x42A606,
   jmp [0x440190]) from 0x407CC7 (start), 0x403D27 / 0x403D4B (the Fullscreen option) and 0x40877C (full screen
   restored), windowed (flags 0) or SDL_FULLSCREEN (a real 800x600 display mode).  A windowed mode is a window whose
   client area is the 800x600 picture.  The Maximizable Window setting (native/ftfp_fish_window, which this one
   needs) wraps that slot: it gives the window a sizing border and, at any size other than 800x600, draws the picture
   scaled into the client area (GDI's smoothing, or the Sharp Picture filter when that is on) and maps the mouse
   messages and SDL's own pointer reads back to the picture -- exactly, at any size.

   WHAT THIS COMPANION DOES.  It wraps the same slot after Maximizable Window: when the game has set a windowed
   800x600 mode, the window's client area is made 1024x768 about the same middle (or the largest 4:3 size that fits
   the monitor's work area), as if the player had dragged its edges there.  Maximizable Window then draws and maps
   that size like any other.  Full screen is left entirely to SDL.  The screensaver comes back to the window as it
   was (Maximizable Window keeps its place and size).

   ALL OR NONE.  Installed only when the thunk holds its stock bytes and the slot holds Maximizable Window's wrapper
   (so that setting is on and installed); nothing else of the game or of SDL.dll is written.  The result is in
   "Fish Tycoon Fix Patcher DLLs\Big Window.log".  Game files, art and saves are untouched. */
#include "../common/big_window.h"

#define SDL_FULLSCREEN 0x80000000u
#define SET_VIDEO_MODE_THUNK 0x0042A606u
#define SET_VIDEO_MODE_SLOT 0x00440190u
#define PICTURE_W 800
#define PICTURE_H 600

extern IMAGE_DOS_HEADER __ImageBase;

static const BYTE set_video_mode_thunk[6] = {0xFF, 0x25, 0x90, 0x01, 0x44, 0x00};

/* SDL 1.2's SDL_Surface (leading fields) and SDL_SysWMinfo. */
typedef struct sdl_surface {
    DWORD flags;
    void *format;
    int w, h;
} sdl_surface;

typedef struct sdl_wm_info {
    BYTE major, minor, patch;
    HWND window;
    HGLRC gl_context;
} sdl_wm_info;

typedef sdl_surface *(__cdecl *set_video_mode_fn)(int width, int height, int bpp, DWORD flags);
typedef int(__cdecl *wm_info_fn)(sdl_wm_info *info);

static set_video_mode_fn next_set_video_mode;   /* Maximizable Window's wrapper */
static wm_info_fn sdl_wm_info_get;
static int installed;

static sdl_surface *__cdecl hook_set_video_mode(int width, int height, int bpp, DWORD flags) {
    sdl_surface *result = next_set_video_mode(width, height, bpp, flags);
    __try {
        if (result != NULL && (result->flags & SDL_FULLSCREEN) == 0 && result->w == PICTURE_W &&
            result->h == PICTURE_H) {
            sdl_wm_info info;
            ZeroMemory(&info, sizeof(info));
            info.major = 1;
            info.minor = 2;
            info.patch = 15;
            if (sdl_wm_info_get(&info) == 1 && info.window != NULL &&
                (GetWindowLongA(info.window, GWL_STYLE) & WS_CAPTION) == WS_CAPTION) {
                bw_enlarge(info.window, PICTURE_W, PICTURE_H);
            }
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return result;
}

static int same_bytes(UINT_PTR address, const BYTE *expected, SIZE_T length) {
    MEMORY_BASIC_INFORMATION region;
    if (VirtualQuery((LPCVOID)address, &region, sizeof(region)) != sizeof(region)) return 0;
    if (region.State != MEM_COMMIT || (region.Protect & (PAGE_NOACCESS | PAGE_GUARD)) != 0) return 0;
    if ((UINT_PTR)region.BaseAddress + region.RegionSize < address + length) return 0;
    return memcmp((const void *)address, expected, length) == 0;
}

/* 1 when `p` is inside the image of the loaded module `name`. */
static int inside(const char *name, const void *p) {
    const BYTE *base = (const BYTE *)GetModuleHandleA(name);
    const IMAGE_DOS_HEADER *dos = (const IMAGE_DOS_HEADER *)base;
    const IMAGE_NT_HEADERS32 *nt;
    if (base == NULL || dos->e_magic != IMAGE_DOS_SIGNATURE) return 0;
    nt = (const IMAGE_NT_HEADERS32 *)(base + dos->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE) return 0;
    return (const BYTE *)p >= base && (const BYTE *)p < base + nt->OptionalHeader.SizeOfImage;
}

static int install(void) {
    HMODULE sdl = GetModuleHandleA("SDL.dll");
    void *now;
    DWORD old;
    if (sdl == NULL) return 0;
    sdl_wm_info_get = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWMInfo");
    if (sdl_wm_info_get == NULL) return 0;
    if (!same_bytes(SET_VIDEO_MODE_THUNK, set_video_mode_thunk, sizeof set_video_mode_thunk)) return 0;
    now = *(void *volatile *)SET_VIDEO_MODE_SLOT;
    if (!inside("Maximizable Window.dll", now)) return 0;
    if (!VirtualProtect((LPVOID)SET_VIDEO_MODE_SLOT, 4, PAGE_READWRITE, &old)) return 0;
    next_set_video_mode = (set_video_mode_fn)now;
    *(void *volatile *)SET_VIDEO_MODE_SLOT = (void *)hook_set_video_mode;
    VirtualProtect((LPVOID)SET_VIDEO_MODE_SLOT, 4, old, &old);
    return 1;
}

/* Called once by the executable's startup loader, before WinMain (a loader tail). */
int __stdcall FtfpStartup(void) {
    if (installed) return 1;
    __try {
        installed = install();
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    bw_write_log((HMODULE)&__ImageBase,
                 installed ? "Big Window: installed\r\n"
                           : "Big Window: not installed (SDL_SetVideoMode's thunk or Maximizable Window is not there)\r\n");
    return installed;
}

/* For the patcher's tests. */
int __stdcall FtfpBigWindowInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}
