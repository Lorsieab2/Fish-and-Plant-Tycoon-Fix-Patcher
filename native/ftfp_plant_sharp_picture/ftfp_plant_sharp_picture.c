/* Sharp Picture (Plant Tycoon) -- "Sharp Full Screen Picture (AI 4K Filter)": the game's picture drawn sharp at the
   window's own size, up to 4K, with the filter of the Virtual Villagers and Virtual Families patchers
   (../common/sharp_picture.h).

   THE STOCK GAME.  Plant Tycoon draws a fixed 800x600 picture with SDL 2.0.3 -- the SDL2.dll of the Virtual
   Villagers games, byte for byte.  Its window setup (0x407E95) makes a resizable window (SDL_CreateWindow 0x407EB2),
   a renderer, an ARGB8888 streaming texture and SDL_RenderSetLogicalSize(800, 600), and every frame its frame
   routine 0x404050 hands SDL the picture with SDL_UpdateTexture (0x404065), then SDL_RenderClear (0x40406E),
   SDL_RenderCopy (0x40407F) and SDL_RenderPresent (0x404088): the Virtual Villagers frame routine.  SDL stretches
   the picture over a bigger window (maximized, full screen) nearest-neighbour at an uneven factor, so it is blocky.

   WHAT THIS COMPANION DOES.  Its SDL_UpdateTexture import also remembers the finished picture; when the window is
   not 800x600, SDL_RenderClear and SDL_RenderCopy then do nothing and SDL_RenderPresent draws the picture with the
   filter into a Direct3D 9Ex device of our own on the game's window and presents it -- black bars at the sides
   (the default), or stretched to fill ("Stretch=1" in "Sharp Picture.ini" beside this DLL, the patcher's Settings
   window), in the style the patcher's Picture tab chose ("Style=pixel-sharp" for Pixel-Sharp, else the AI 4K
   Filter).  At exactly 800x600 SDL draws, as stock.  The game reads the mouse itself (SDL_GetMouseState, window
   pixels), so the mouse is left alone here: every click lands where it did before.  Big Window.dll (the Big Window
   setting), which converts the mouse to the picture's pixels, asks where the filter drew the picture
   (FtfpSharpPictureRect), so bars and stretch both map exactly.

   HD ART (HDScale=2 or 4 in "Sharp Picture.ini"; the Upscaling tab's HD art): the HD renderer (../common/hd/
   hd_render.h, the Virtual Villagers Fun Patcher's, forked for these games) records the game's drawing and draws it
   again on the GPU at 2x or 4x with the packaged HD art, then shows it through the filter as set -- whenever the
   filter would draw.  It hooks six of the game's drawing routines and four SDL import slots, all or none, after the
   filter installed; if any part of it fails the filter draws the game's own picture as before.

   ALL OR NONE.  Installed only when SDL2.dll is loaded and reports 2.0.3, the five thunks and the frame routine's
   four calls hold their stock bytes, and the five import slots hold SDL2.dll's own functions; the five slots are
   then written together.  No other byte of the game or of SDL2.dll is written.  Any Direct3D failure stops the filter
   for the session and SDL draws as before (its texture is kept current every frame).  The result is in
   "Plant Tycoon Fix Patcher DLLs\Sharp Picture.log".  Game files, art and saves are untouched. */
#define SP_FRAME_W 800
#define SP_FRAME_H 600
#include "../common/sharp_picture.h"
#include <wchar.h>

/* The game's import slots (SDL2.dll) */
#define CREATE_WINDOW_SLOT 0x004651B8u
#define UPDATE_TEXTURE_SLOT 0x004651F8u
#define RENDER_CLEAR_SLOT 0x004651FCu
#define RENDER_COPY_SLOT 0x00465200u
#define RENDER_PRESENT_SLOT 0x00465204u

extern IMAGE_DOS_HEADER __ImageBase;

typedef struct {
    unsigned char major, minor, patch;
} sdl_version;
typedef void(__cdecl *get_version_fn)(sdl_version *);
typedef void *(__cdecl *create_window_fn)(const char *, int, int, int, int, unsigned int);
typedef int(__cdecl *update_texture_fn)(void *, const void *, const void *, int);
typedef int(__cdecl *renderer_fn)(void *);
typedef int(__cdecl *copy_fn)(void *, void *, const void *, const void *);
typedef void(__cdecl *present_fn)(void *);
typedef int(__cdecl *wm_info_fn)(void *, void *);

/* Each hooked import: its slot, its thunk (jmp [slot]) and the call sites in the game that use it. */
static const struct {
    unsigned int slot, thunk, calls[2];
    const char *name;
} IMPORTS[5] = {
    {CREATE_WINDOW_SLOT, 0x0044E714u, {0x00407EB2u, 0}, "SDL_CreateWindow"},
    {UPDATE_TEXTURE_SLOT, 0x0044E6B4u, {0x00404065u, 0}, "SDL_UpdateTexture"},
    {RENDER_CLEAR_SLOT, 0x0044E6AEu, {0x0040406Eu, 0}, "SDL_RenderClear"},
    {RENDER_COPY_SLOT, 0x0044E6A8u, {0x0040407Fu, 0}, "SDL_RenderCopy"},
    {RENDER_PRESENT_SLOT, 0x0044E6A2u, {0x00404088u, 0}, "SDL_RenderPresent"},
};

static create_window_fn real_create_window;
static update_texture_fn real_update_texture;
static renderer_fn real_render_clear;
static copy_fn real_render_copy;
static present_fn real_render_present;
static wm_info_fn wm_info;

static int installed;
static HWND game_window;
static int drawing;             /* this frame is ours: SDL's Clear and Copy are skipped */
static int shown;               /* the filter drew the last frame shown */
static const void *frame_pixels;
static int frame_pitch;
static void *frame_texture;

#define HD_WINDOW game_window
#include "../common/hd/hd_render.h"

static int same_bytes(UINT_PTR address, const BYTE *expected, SIZE_T length) {
    MEMORY_BASIC_INFORMATION region;
    if (VirtualQuery((LPCVOID)address, &region, sizeof(region)) != sizeof(region)) return 0;
    if (region.State != MEM_COMMIT || (region.Protect & (PAGE_NOACCESS | PAGE_GUARD)) != 0) return 0;
    if ((UINT_PTR)region.BaseAddress + region.RegionSize < address + length) return 0;
    return memcmp((const void *)address, expected, length) == 0;
}

/* jmp [slot] at the thunk, and a call of the thunk at each call site. */
static int stock_import(int i) {
    BYTE jump[6] = {0xFF, 0x25};
    int k;
    memcpy(jump + 2, &IMPORTS[i].slot, 4);
    if (!same_bytes(IMPORTS[i].thunk, jump, 6)) return 0;
    for (k = 0; k < 2 && IMPORTS[i].calls[k] != 0; ++k) {
        BYTE call[5] = {0xE8};
        int rel = (int)(IMPORTS[i].thunk - (IMPORTS[i].calls[k] + 5));
        memcpy(call + 1, &rel, 4);
        if (!same_bytes(IMPORTS[i].calls[k], call, 5)) return 0;
    }
    return 1;
}

/* The window's client size when the filter should draw it: not minimised, not 800x600. */
static int scaled(int *cw, int *ch) {
    RECT r;
    if (game_window == NULL || sp_failed || IsIconic(game_window)) return 0;
    if (!GetClientRect(game_window, &r) || r.right <= 0 || r.bottom <= 0) return 0;
    if (r.right == SP_FRAME_W && r.bottom == SP_FRAME_H) return 0;
    *cw = r.right;
    *ch = r.bottom;
    return 1;
}

static void *__cdecl hook_create_window(const char *title, int x, int y, int w, int h, unsigned int flags) {
    void *window = real_create_window(title, x, y, w, h, flags);
    if (window != NULL && game_window == NULL) {
        unsigned char info[64];
        memset(info, 0, sizeof info);
        info[0] = 2;   /* SDL_VERSION 2.0.3 */
        info[2] = 3;
        if (wm_info(window, info) && *(HWND *)(info + 8) != NULL) game_window = *(HWND *)(info + 8);
    }
    return window;
}

static int __cdecl hook_update_texture(void *texture, const void *rect, const void *pixels, int pitch) {
    int result = real_update_texture(texture, rect, pixels, pitch);   /* SDL keeps a current picture, always */
    int cw, ch;
    drawing = 0;
    if (rect == NULL && pixels != NULL && pitch >= SP_FRAME_W * 4) {
        hd_take_frame(pixels, pitch);
        if (scaled(&cw, &ch)) {
            drawing = 1;
            frame_pixels = pixels;
            frame_pitch = pitch;
            frame_texture = texture;
        } else {
            hd_frame(0);   /* HD art: HD stops drawing the frames */
            if (sp_dev != NULL) sp_free_device();   /* back at 800x600: SDL draws again, on its own */
        }
    }
    return result;
}

static int __cdecl hook_render_clear(void *renderer) {
    return drawing ? 0 : real_render_clear(renderer);
}

static int __cdecl hook_render_copy(void *renderer, void *texture, const void *from, const void *to) {
    return drawing && texture == frame_texture ? 0 : real_render_copy(renderer, texture, from, to);
}

static void __cdecl hook_render_present(void *renderer) {
    if (drawing) {
        int ok = 0, now = 0, cw, ch;
        drawing = 0;
        __try {
            now = scaled(&cw, &ch);
            /* HD art: HD draws the frame when the filter would (the filter's own device then goes) */
            if (hd_frame(now)) {
                if (sp_dev != NULL) sp_free_device();
                shown = 1;
                return;
            }
            ok = now && sp_show(game_window, cw, ch, frame_pixels, frame_pitch);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            now = 1;
            ok = 0;
        }
        shown = ok;
        if (ok) return;
        if (now) sp_fail();   /* our device failed: from now on SDL draws (else the window went back to 800x600) */
        /* this frame: SDL's own Clear and Copy, skipped above */
        real_render_clear(renderer);
        real_render_copy(renderer, frame_texture, NULL, NULL);
    }
    shown = 0;
    real_render_present(renderer);
}

static int set_slot(unsigned int slot, void *value) {
    DWORD old;
    if (!VirtualProtect((LPVOID)(UINT_PTR)slot, 4, PAGE_READWRITE, &old)) return 0;
    *(void *volatile *)(UINT_PTR)slot = value;
    VirtualProtect((LPVOID)(UINT_PTR)slot, 4, old, &old);
    return 1;
}

static int install(void) {
    HMODULE sdl = GetModuleHandleA("SDL2.dll");
    get_version_fn get_version;
    sdl_version version;
    void *real[5];
    void *hooks[5];
    int i;
    if (sdl == NULL) return 0;
    get_version = (get_version_fn)GetProcAddress(sdl, "SDL_GetVersion");
    wm_info = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWindowWMInfo");
    if (get_version == NULL || wm_info == NULL) return 0;
    version.major = version.minor = version.patch = 0;
    get_version(&version);
    if (version.major != 2 || version.minor != 0 || version.patch != 3) return 0;
    for (i = 0; i < 5; ++i) {
        real[i] = (void *)GetProcAddress(sdl, IMPORTS[i].name);
        if (real[i] == NULL || !stock_import(i) || *(void *volatile *)(UINT_PTR)IMPORTS[i].slot != real[i]) return 0;
    }
    real_create_window = (create_window_fn)real[0];
    real_update_texture = (update_texture_fn)real[1];
    real_render_clear = (renderer_fn)real[2];
    real_render_copy = (copy_fn)real[3];
    real_render_present = (present_fn)real[4];
    hooks[0] = (void *)hook_create_window;
    hooks[1] = (void *)hook_update_texture;
    hooks[2] = (void *)hook_render_clear;
    hooks[3] = (void *)hook_render_copy;
    hooks[4] = (void *)hook_render_present;
    for (i = 0; i < 5; ++i) {
        if (!set_slot(IMPORTS[i].slot, hooks[i])) {
            while (--i >= 0) set_slot(IMPORTS[i].slot, real[i]);
            return 0;
        }
    }
    return 1;
}

/* "<this DLL's folder>\<name>" into path; 0 when it does not fit. */
static int beside(wchar_t *path, const wchar_t *name) {
    DWORD n = GetModuleFileNameW((HMODULE)&__ImageBase, path, 1024);
    wchar_t *slash;
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return 0;
    slash[1] = L'\0';
    if (wcslen(path) + wcslen(name) + 1 >= 1024) return 0;
    wcscat_s(path, 1024, name);
    return 1;
}

static const char *hd_status = "";

static void write_install_log(void) {
    wchar_t path[1024];
    const char *line = installed ? "Sharp Picture: installed\r\n"
                                 : "Sharp Picture: not installed (SDL 2.0.3 or the frame routine is not the stock one)\r\n";
    DWORD written;
    HANDLE file;
    if (!beside(path, L"Sharp Picture.log")) return;
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)strlen(line), &written, NULL);
    WriteFile(file, hd_status, (DWORD)strlen(hd_status), &written, NULL);
    CloseHandle(file);
}

/* Called once by the executable's startup loader, before WinMain (a loader tail). */
int __stdcall FtfpStartup(void) {
    wchar_t ini[1024];
    if (installed) return 1;
    __try {
        if (beside(ini, L"Sharp Picture.ini")) {
            sp_stretch = GetPrivateProfileIntW(L"Sharp Picture", L"Stretch", 0, ini) == 1;
            sp_style = sp_read_style(ini);   /* the Picture tab: Pixel-Sharp or AI 4K Filter */
            hd_read_settings(ini);           /* HD art: HDScale=, HDBudgetMB= */
        }
        installed = install();
        if (installed) hd_status = hd_start();
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    write_install_log();
    return installed;
}

/* Where the filter draws the picture in the window now (x, y, w, h in window pixels); 0 while SDL draws it. */
int __stdcall FtfpSharpPictureRect(int *x, int *y, int *w, int *h) {
    int cw, ch;
    if (!shown || x == NULL || y == NULL || w == NULL || h == NULL || !scaled(&cw, &ch)) return 0;
    sp_fit(cw, ch, x, y, w, h);
    return 1;
}

/* For the patcher's tests. */
int __stdcall FtfpSharpPictureInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}
