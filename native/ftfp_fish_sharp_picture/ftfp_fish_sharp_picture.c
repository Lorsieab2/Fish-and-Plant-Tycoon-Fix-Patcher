/* Sharp Picture (Fish Tycoon) -- "Sharp Full Screen Picture (AI 4K Filter)": the game's picture drawn sharp at the
   window's own size, up to 4K, with the filter of the Virtual Villagers and Virtual Families patchers
   (../common/sharp_picture.h).

   THE GAME.  Fish Tycoon is an SDL 1.2 game: its 800x600 picture is SDL's screen surface, shown once a frame by
   SDL_Flip (thunk 0x42A62A, jmp [0x4401C8], from 0x408736).  Full screen is a real 800x600 display mode, so the
   picture is only ever shown bigger in a window: the Maximizable Window setting (native/ftfp_fish_window) lets the
   window be maximized and resized and its screensaver cover the monitor, and draws the picture scaled with GDI's
   smoothing (HALFTONE), its shape kept with black bars; it maps the mouse back to the picture for that rectangle.

   WHAT THIS COMPANION DOES.  It wraps that same SDL_Flip slot (after Maximizable Window, which installs first):
   whenever the windowed picture is shown at another size than 800x600, the picture is drawn with the filter into a
   Direct3D 9Ex device of our own on the game's window and presented, exactly in Maximizable Window's rectangle
   (the same black bars, rounded down as it rounds them, or the whole client area with Stretch to Screen), so every
   click lands where it did.  Its window procedure draws the picture again on WM_PAINT.  At 800x600, in full screen,
   for a picture that is not 32 bits a pixel, or if Direct3D fails (then for the session), the flip goes on to
   Maximizable Window and SDL exactly as before.  Black bars or stretched: "Stretch=1" in "Sharp Picture.ini"
   stretches, read with the same rule by Maximizable Window, which maps the mouse per axis for either.  The style is
   the Picture tab's ("Style=pixel-sharp" in "Sharp Picture.ini" for Pixel-Sharp, else the AI 4K Filter).

   HD ART (HDScale=2 or 4 in "Sharp Picture.ini"; the Upscaling tab's HD art): the HD renderer (../common/hd/
   hd_render.h, the Virtual Villagers Fun Patcher's, forked for these games) records the game's drawing and draws it
   again on the GPU at 2x or 4x with the packaged HD art, then shows it through the filter as set -- whenever the
   filter would draw.  It hooks six of the game's drawing routines and four SDL import slots, all or none, after the
   filter installed; if any part of it fails the filter draws the game's own picture as before.

   ALL OR NONE.  Installed only when the thunk holds its stock bytes and the slot holds SDL.dll's SDL_Flip or
   Maximizable Window's wrapper; nothing else of the game or of SDL.dll is written.  The result is in
   "Fish Tycoon Fix Patcher DLLs\Sharp Picture.log".  Game files, art and saves are untouched. */
#define SP_FRAME_W 800
#define SP_FRAME_H 600
/* SDL 1.2's window class has its own DC (CS_OWNDC), which clips a blt-model present to the part of the window on
   the monitor: the flip model instead (sharp_picture.h, SP_FLIP_MODEL). */
#define SP_FLIP_MODEL
#include "../common/sharp_picture.h"
#include <wchar.h>

#define SDL_FULLSCREEN 0x80000000u
#define FLIP_THUNK 0x0042A62Au
#define FLIP_SLOT 0x004401C8u

extern IMAGE_DOS_HEADER __ImageBase;

static const BYTE flip_thunk[6] = {0xFF, 0x25, 0xC8, 0x01, 0x44, 0x00};

/* SDL 1.2's SDL_PixelFormat, SDL_Surface (leading fields) and SDL_SysWMinfo. */
typedef struct sdl_format {
    void *palette;
    BYTE bits_per_pixel, bytes_per_pixel;
    BYTE rloss, gloss, bloss, aloss, rshift, gshift, bshift, ashift;
    DWORD rmask, gmask, bmask, amask;
} sdl_format;

typedef struct sdl_surface {
    DWORD flags;
    sdl_format *format;
    int w, h;
    WORD pitch;
    void *pixels;
} sdl_surface;

typedef struct sdl_wm_info {
    BYTE major, minor, patch;
    HWND window;
    HGLRC gl_context;
} sdl_wm_info;

typedef int(__cdecl *flip_fn)(sdl_surface *surface);
typedef int(__cdecl *lock_fn)(sdl_surface *surface);
typedef void(__cdecl *unlock_fn)(sdl_surface *surface);
typedef int(__cdecl *wm_info_fn)(sdl_wm_info *info);

static flip_fn next_flip;       /* what the slot held: Maximizable Window's wrapper or SDL_Flip */
static lock_fn sdl_lock;
static unlock_fn sdl_unlock;
static wm_info_fn sdl_wm_info_get;

static int installed;
static HWND game_window;
static WNDPROC next_window_proc;
static sdl_surface *last_surface;   /* the picture we drew last (for WM_PAINT) */

#define HD_FISH
#define HD_WINDOW game_window
#include "../common/hd/hd_render.h"

/* The window's client size when the filter should draw `surface`: a windowed 800x600 picture of 32 bits a pixel
   (x8r8g8b8), shown at another size, not minimised. */
static int scaled(const sdl_surface *surface, int *cw, int *ch) {
    const sdl_format *format;
    RECT r;
    if (sp_failed || surface == NULL || game_window == NULL || (surface->flags & SDL_FULLSCREEN) != 0) return 0;
    if (surface->w != SP_FRAME_W || surface->h != SP_FRAME_H || surface->pitch < SP_FRAME_W * 4) return 0;
    format = surface->format;
    if (format == NULL || format->bits_per_pixel != 32 || format->bytes_per_pixel != 4 || format->rmask != 0xFF0000u ||
        format->gmask != 0xFF00u || format->bmask != 0xFFu) {
        return 0;
    }
    if (IsIconic(game_window) || !GetClientRect(game_window, &r) || r.right <= 0 || r.bottom <= 0) return 0;
    if (r.right == SP_FRAME_W && r.bottom == SP_FRAME_H) return 0;
    *cw = r.right;
    *ch = r.bottom;
    return 1;
}

/* Draws `surface` with the filter; 1 when it is on the screen. */
static int draw(sdl_surface *surface) {
    int cw, ch, ok = 0, now = 0;
    __try {
        now = scaled(surface, &cw, &ch);
        if (now && sdl_lock(surface) == 0) {
            ok = surface->pixels != NULL && sp_show(game_window, cw, ch, surface->pixels, surface->pitch);
            sdl_unlock(surface);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        now = 1;
        ok = 0;
    }
    if (ok) {
        last_surface = surface;
        return 1;
    }
    last_surface = NULL;
    if (now) {
        sp_fail();   /* from now on the game draws as before */
    } else if (sp_dev != NULL) {
        sp_free_device();   /* back at 800x600 or full screen: the window is the game's again */
    }
    return 0;
}

static LRESULT CALLBACK window_proc(HWND window, UINT message, WPARAM wparam, LPARAM lparam) {
    if (message == WM_PAINT && hd_shown) {
        PAINTSTRUCT paint;
        if (BeginPaint(window, &paint) != NULL) EndPaint(window, &paint);
        if (hd_repaint()) return 0;
        InvalidateRect(window, NULL, FALSE);
    } else if (message == WM_PAINT && last_surface != NULL && sp_dev != NULL) {
        PAINTSTRUCT paint;
        if (BeginPaint(window, &paint) != NULL) EndPaint(window, &paint);
        if (draw(last_surface)) return 0;
        InvalidateRect(window, NULL, FALSE);   /* not ours any more: the game paints it */
    }
    return CallWindowProcA(next_window_proc, window, message, wparam, lparam);
}

/* Finds SDL's window and puts our window procedure in front of the others (once). */
static void attach_window(void) {
    sdl_wm_info info;
    WNDPROC previous;
    if (game_window != NULL) return;
    ZeroMemory(&info, sizeof(info));
    info.major = 1;
    info.minor = 2;
    info.patch = 15;
    if (sdl_wm_info_get(&info) != 1 || info.window == NULL) return;
    previous = (WNDPROC)SetWindowLongPtrA(info.window, GWLP_WNDPROC, (LONG_PTR)window_proc);
    if (previous == NULL) return;
    next_window_proc = previous;
    game_window = info.window;
}

static int __cdecl hook_flip(sdl_surface *surface) {
    int cw, ch, now = 0;
    if (!sp_failed) {
        __try {
            attach_window();
            now = scaled(surface, &cw, &ch);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            now = 0;
        }
        /* HD art: HD draws the frame when the filter would (the filter's own device then goes) */
        if (hd_frame(now)) {
            last_surface = NULL;
            if (sp_dev != NULL) sp_free_device();
            return 0;
        }
        /* HD's device holds the window's one flip-model swap chain (HD draws from the next frame): the filter
           could not make its own, so this frame goes on as the game's */
        if (now && hd_dev != NULL) return next_flip(surface);
        if (draw(surface)) return 0;
    }
    return next_flip(surface);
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
    sdl_lock = (lock_fn)GetProcAddress(sdl, "SDL_LockSurface");
    sdl_unlock = (unlock_fn)GetProcAddress(sdl, "SDL_UnlockSurface");
    sdl_wm_info_get = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWMInfo");
    if (sdl_lock == NULL || sdl_unlock == NULL || sdl_wm_info_get == NULL) return 0;
    if (!same_bytes(FLIP_THUNK, flip_thunk, sizeof flip_thunk)) return 0;
    now = *(void *volatile *)FLIP_SLOT;
    if (now != (void *)GetProcAddress(sdl, "SDL_Flip") && !inside("Maximizable Window.dll", now)) return 0;
    if (!VirtualProtect((LPVOID)FLIP_SLOT, 4, PAGE_READWRITE, &old)) return 0;
    next_flip = (flip_fn)now;
    *(void *volatile *)FLIP_SLOT = (void *)hook_flip;
    VirtualProtect((LPVOID)FLIP_SLOT, 4, old, &old);
    return 1;
}

static const char *hd_status = "";

static void write_install_log(void) {
    wchar_t path[1024];
    const char *line = installed ? "Sharp Picture: installed\r\n"
                                 : "Sharp Picture: not installed (SDL_Flip's thunk or import slot is not the stock one)\r\n";
    DWORD n = GetModuleFileNameW((HMODULE)&__ImageBase, path, 1024), written;
    wchar_t *slash;
    HANDLE file;
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return;
    slash[1] = L'\0';
    if (wcslen(path) + 32 >= 1024) return;
    wcscat_s(path, 1024, L"Sharp Picture.log");
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)strlen(line), &written, NULL);
    WriteFile(file, hd_status, (DWORD)strlen(hd_status), &written, NULL);
    CloseHandle(file);
}

/* Called once by the executable's startup loader, before WinMain (a loader tail). */
int __stdcall FtfpStartup(void) {
    wchar_t ini[1024];
    DWORD n;
    wchar_t *slash;
    if (installed) return 1;
    sp_stretch = 0;   /* Maximizable Window's bars, unless Stretch=1 below (it reads the same key) */
    sp_round = 0;     /* its rectangle, rounded down as it rounds it */
    /* the Picture tab's style, in "Sharp Picture.ini" beside this DLL: Pixel-Sharp or AI 4K Filter */
    n = GetModuleFileNameW((HMODULE)&__ImageBase, ini, 1024);
    if (n > 0 && n < 1024 && (slash = wcsrchr(ini, L'\\')) != NULL && (size_t)(slash - ini) + 20 < 1024) {
        slash[1] = L'\0';
        wcscat_s(ini, 1024, L"Sharp Picture.ini");
        sp_style = sp_read_style(ini);
        sp_stretch = GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1;   /* the filter and HD art */
        hd_read_settings(ini);   /* HD art: HDScale=, HDBudgetMB= */
    }
    __try {
        installed = install();
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    if (installed) {
        __try {
            hd_status = hd_start();
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            hd_status = "HD Graphics: not started (an exception)\r\n";
        }
    }
    write_install_log();
    return installed;
}

/* For the patcher's tests. */
int __stdcall FtfpSharpPictureInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}
