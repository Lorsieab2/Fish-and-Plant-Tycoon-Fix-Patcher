/* Big Window (Plant Tycoon) -- the game's window opens 1024x768 instead of 800x600 (../common/big_window.h), and the
   mouse acts where the pointer is at any window size, full screen too.

   THE STOCK GAME.  Plant Tycoon draws a fixed 800x600 picture with SDL 2.0.3 (the SDL2.dll of the Virtual Villagers
   games, byte for byte).  Its window setup (0x407E95) makes a resizable 800x600 window (SDL_CreateWindow 0x407EB2),
   sets its minimum size to 800x600 (SDL_SetWindowMinimumSize 0x407EBD), notes its place and size
   (SDL_GetWindowPosition 0x407ECE, SDL_GetWindowSize 0x407EDF), then makes the renderer and an ARGB8888 streaming
   texture, sets the "linear" scale hint (0x407F12, after the texture: too late for it, so SDL scales nearest pixel)
   and SDL_RenderSetLogicalSize(800, 600): SDL stretches the picture over any bigger window.  Full screen
   (Options > Fullscreen, ldw.ini FullScreen=1; 0x4040D0) is "full screen desktop"; leaving it puts back the window
   size and place noted last (0x404169, 0x408D87).  The mouse: on every move, press and release the event pump asks
   SDL_GetMouseState (0x4043F0, 0x40441F, 0x404447), and so do the frame (0x408C50) and others; SDL 2.0.3 answers in
   WINDOW pixels, not the picture's.  So in any window bigger than 800x600, and in full screen, the game thinks the
   mouse is further right and down than it is.  60 frames after the full screen switch the game puts the pointer
   back where it was (SDL_WarpMouseInWindow 0x4040AE), in the same pixels.

   WHAT THIS COMPANION DOES.  Three of the game's SDL2.dll import slots (no byte of the game's code or of SDL2.dll):
     SDL_SetWindowMinimumSize  -- right after the window is made: the "linear" hint is set now, before the texture,
                                  so SDL's own stretch is smooth; then the window's client area is made 1024x768
                                  about the same middle (or the largest 4:3 size that fits the monitor's work area).
                                  The game then notes that size, so leaving full screen comes back to it.
     SDL_GetMouseState         -- converts SDL's answer exactly as SDL converts its own mouse events (the renderer's
                                  viewport and scale, SDL2.dll's event watch), kept inside the picture (black bars
                                  count as its nearest edge); buttons unchanged.  While Sharp Picture.dll draws the
                                  picture itself (black bars or stretched), its rectangle is used instead
                                  (FtfpSharpPictureRect).  In an 800x600 window this is the same number.
     SDL_WarpMouseInWindow     -- the reverse: the game's pixel to the middle of that pixel on the screen.
   This is the Virtual Villagers and Virtual Families patchers' full screen mouse fix (vf1fsmouse.dll), with the
   same SDL2.dll checks and conversions; only the game's call sites are Plant Tycoon's.

   ALL OR NONE.  Installed only when SDL2.dll is loaded, reports 2.0.3 and holds the stock bytes of its event watch's
   mouse conversion (the renderer fields read here are the ones it reads); the three thunks hold jmp [slot]; the
   window setup's, the pump's and the warp's calls are calls of those thunks; and the three slots hold SDL2.dll's
   own functions.  The three slots are then written together.  The result is in
   "Plant Tycoon Fix Patcher DLLs\Big Window.log".  Game files, art and saves are untouched. */
#include "../common/big_window.h"
#include <math.h>

#define MIN_SIZE_SLOT 0x004651BCu
#define MOUSE_STATE_SLOT 0x00465160u
#define WARP_SLOT 0x00465208u
#define PICTURE_W 800
#define PICTURE_H 600

extern IMAGE_DOS_HEADER __ImageBase;

typedef struct {
    unsigned char major, minor, patch;
} sdl_version;
typedef void(__cdecl *get_version_fn)(sdl_version *);
typedef void(__cdecl *min_size_fn)(void *, int, int);
typedef unsigned int(__cdecl *mouse_state_fn)(int *, int *);
typedef void(__cdecl *warp_fn)(void *, int, int);
typedef void *(__cdecl *get_renderer_fn)(void *);
typedef void(__cdecl *logical_size_fn)(void *, int *, int *);
typedef int(__cdecl *wm_info_fn)(void *, void *);
typedef int(__cdecl *set_hint_fn)(const char *, const char *);
typedef int(__stdcall *picture_fn)(int *, int *, int *, int *);

/* Each hooked import: its slot, its thunk (jmp [slot]) and the calls of it checked. */
static const struct {
    unsigned int slot, thunk, calls[3];
    const char *name;
} IMPORTS[3] = {
    {MIN_SIZE_SLOT, 0x0044E70Eu, {0x00407EBDu, 0, 0}, "SDL_SetWindowMinimumSize"},
    {MOUSE_STATE_SLOT, 0x0044E642u, {0x004043F0u, 0x0040441Fu, 0x00404447u}, "SDL_GetMouseState"},
    {WARP_SLOT, 0x0044E69Cu, {0x004040AEu, 0, 0}, "SDL_WarpMouseInWindow"},
};

/* SDL_Renderer (2.0.3): logical_w, the viewport (x, y in window pixels) and the scale, as the event watch reads
   them (pinned by WATCH below). */
#define R_LOGICAL_W 0xC4
#define R_VIEWPORT_X 0xD4
#define R_VIEWPORT_Y 0xD8
#define R_SCALE_X 0x114
#define R_SCALE_Y 0x118

/* SDL_RendererEventWatch, case SDL_MOUSEMOTION (RVA 0xBBF0B): with a logical size, x -= viewport.x (+0xD4),
   y -= viewport.y (+0xD8), x /= scale.x (+0x114), y /= scale.y (+0x118), each truncated. */
static const unsigned char WATCH[] = {
    0x8B, 0x4D, 0x0C, 0x81, 0x39, 0x00, 0x04, 0x00, 0x00, 0x0F, 0x85, 0xA3, 0x01, 0x00, 0x00, 0x8B, 0x55, 0xFC,
    0x83, 0xBA, 0xC4, 0x00, 0x00, 0x00, 0x00, 0x0F, 0x84, 0x8E, 0x01, 0x00, 0x00, 0x8B, 0x45, 0x0C, 0x8B, 0x4D,
    0xFC, 0x8B, 0x50, 0x14, 0x2B, 0x91, 0xD4, 0x00, 0x00, 0x00, 0x8B, 0x45, 0x0C, 0x89, 0x50, 0x14, 0x8B, 0x4D,
    0x0C, 0x8B, 0x55, 0xFC, 0x8B, 0x41, 0x18, 0x2B, 0x82, 0xD8, 0x00, 0x00, 0x00, 0x8B, 0x4D, 0x0C, 0x89, 0x41,
    0x18, 0x8B, 0x55, 0x0C, 0xDB, 0x42, 0x14, 0x8B, 0x45, 0xFC, 0xD8, 0xB0, 0x14, 0x01, 0x00, 0x00,
};
#define WATCH_RVA 0xBBF0Bu
#define WATCH_Y_RVA 0xBBF6Eu   /* fild [edx+0x18]; fdiv [eax+0x118] */
static const unsigned char WATCH_Y[] = {
    0x8B, 0x55, 0x0C, 0xDB, 0x42, 0x18, 0x8B, 0x45, 0xFC, 0xD8, 0xB0, 0x18, 0x01, 0x00, 0x00,
};

static min_size_fn real_min_size;
static mouse_state_fn real_mouse_state;
static warp_fn real_warp;
static get_renderer_fn get_renderer;
static logical_size_fn logical_size;
static wm_info_fn wm_info;
static set_hint_fn set_hint;

static int installed;
static void *game_window;   /* SDL's window, from the window setup */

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
    for (k = 0; k < 3 && IMPORTS[i].calls[k] != 0; ++k) {
        BYTE call[5] = {0xE8};
        int rel = (int)(IMPORTS[i].thunk - (IMPORTS[i].calls[k] + 5));
        memcpy(call + 1, &rel, 4);
        if (!same_bytes(IMPORTS[i].calls[k], call, 5)) return 0;
    }
    return 1;
}

/* The game's renderer (NULL until the window setup has made it). */
static const unsigned char *renderer(void) {
    const unsigned char *r;
    if (game_window == NULL) return NULL;
    r = (const unsigned char *)get_renderer(game_window);
    if (r == NULL || *(const int *)(r + R_LOGICAL_W) == 0) return NULL;
    return r;
}

/* While Sharp Picture.dll draws the picture itself, where it is (x, y, w, h in window pixels). */
static int sharp_picture(int *x, int *y, int *w, int *h) {
    static picture_fn picture;
    if (picture == NULL) {
        HMODULE sharp = GetModuleHandleA("Sharp Picture.dll");   /* only if it is loaded */
        if (sharp == NULL) return 0;
        picture = (picture_fn)GetProcAddress(sharp, "FtfpSharpPictureRect");
        if (picture == NULL) return 0;
    }
    return picture(x, y, w, h) && *w > 0 && *h > 0;
}

static int clamp(int v, int size) { return v < 0 ? 0 : (v >= size ? size - 1 : v); }

/* Window pixels -> the game's own pixels, exactly as SDL's event watch converts its events; inside the picture. */
static void to_game(int *x, int *y) {
    const unsigned char *r = renderer();
    int w = 0, h = 0, px, py, pw, ph;
    float sx, sy;
    if (r == NULL) return;
    logical_size((void *)r, &w, &h);
    if (w <= 0 || h <= 0) return;
    if (sharp_picture(&px, &py, &pw, &ph)) {
        if (x != NULL) *x = clamp((int)floor((double)(*x - px) * w / pw), w);
        if (y != NULL) *y = clamp((int)floor((double)(*y - py) * h / ph), h);
        return;
    }
    sx = *(const float *)(r + R_SCALE_X);
    sy = *(const float *)(r + R_SCALE_Y);
    if (!(sx > 0.0f) || !(sy > 0.0f)) return;
    if (x != NULL) *x = clamp((int)((double)(*x - *(const int *)(r + R_VIEWPORT_X)) / (double)sx), w);
    if (y != NULL) *y = clamp((int)((double)(*y - *(const int *)(r + R_VIEWPORT_Y)) / (double)sy), h);
}

/* The game's own pixels -> window pixels: the middle of that game pixel on the screen. */
static void to_window(int *x, int *y) {
    const unsigned char *r = renderer();
    int px, py, pw, ph, w = 0, h = 0;
    float sx, sy;
    if (r == NULL) return;
    if (sharp_picture(&px, &py, &pw, &ph)) {
        double ax, ay;
        logical_size((void *)r, &w, &h);
        if (w <= 0 || h <= 0) return;
        ax = (double)pw / w;
        ay = (double)ph / h;
        *x = px + (int)ceil((double)*x * ax + (ax > 1.0 ? (ax - 1.0) * 0.5 : 0.0));
        *y = py + (int)ceil((double)*y * ay + (ay > 1.0 ? (ay - 1.0) * 0.5 : 0.0));
        return;
    }
    sx = *(const float *)(r + R_SCALE_X);
    sy = *(const float *)(r + R_SCALE_Y);
    if (!(sx > 0.0f) || !(sy > 0.0f)) return;
    /* The window pixels of game pixel x are x * scale (inclusive) to (x + 1) * scale: the whole one nearest their
       middle (the window is never smaller than the picture: its minimum size). */
    *x = *(const int *)(r + R_VIEWPORT_X) + (int)ceil((double)*x * sx + ((double)sx - 1.0) * 0.5);
    *y = *(const int *)(r + R_VIEWPORT_Y) + (int)ceil((double)*y * sy + ((double)sy - 1.0) * 0.5);
}

static void __cdecl hook_min_size(void *window, int w, int h) {
    real_min_size(window, w, h);
    __try {
        unsigned char info[64];
        if (game_window == NULL && window != NULL) {
            game_window = window;
            set_hint("SDL_RENDER_SCALE_QUALITY", "linear");   /* the game's own hint, before its texture */
            memset(info, 0, sizeof info);
            info[0] = 2;   /* SDL_VERSION 2.0.3 */
            info[2] = 3;
            if (wm_info(window, info) && *(HWND *)(info + 8) != NULL) bw_enlarge(*(HWND *)(info + 8), w, h);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

static unsigned int __cdecl hook_mouse_state(int *x, int *y) {
    unsigned int buttons = real_mouse_state(x, y);
    __try {
        to_game(x, y);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return buttons;
}

static void __cdecl hook_warp(void *window, int x, int y) {
    __try {
        if (window == game_window) to_window(&x, &y);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    real_warp(window, x, y);
}

/* SDL2.dll 2.0.3 with the stock event watch bytes, or NULL. */
static HMODULE stock_sdl(void) {
    HMODULE sdl = GetModuleHandleA("SDL2.dll");
    const unsigned char *base = (const unsigned char *)sdl;
    const IMAGE_NT_HEADERS32 *nt;
    get_version_fn get_version;
    sdl_version version;
    if (sdl == NULL) return NULL;
    get_version = (get_version_fn)GetProcAddress(sdl, "SDL_GetVersion");
    if (get_version == NULL) return NULL;
    version.major = version.minor = version.patch = 0;
    get_version(&version);
    if (version.major != 2 || version.minor != 0 || version.patch != 3) return NULL;
    if (((const IMAGE_DOS_HEADER *)base)->e_magic != IMAGE_DOS_SIGNATURE) return NULL;
    nt = (const IMAGE_NT_HEADERS32 *)(base + ((const IMAGE_DOS_HEADER *)base)->e_lfanew);
    if (nt->Signature != IMAGE_NT_SIGNATURE || WATCH_RVA + sizeof WATCH > nt->OptionalHeader.SizeOfImage ||
        WATCH_Y_RVA + sizeof WATCH_Y > nt->OptionalHeader.SizeOfImage) {
        return NULL;
    }
    if (memcmp(base + WATCH_RVA, WATCH, sizeof WATCH) != 0 || memcmp(base + WATCH_Y_RVA, WATCH_Y, sizeof WATCH_Y) != 0) {
        return NULL;
    }
    return sdl;
}

static int set_slot(unsigned int slot, void *value) {
    DWORD old;
    if (!VirtualProtect((LPVOID)(UINT_PTR)slot, 4, PAGE_READWRITE, &old)) return 0;
    *(void *volatile *)(UINT_PTR)slot = value;
    VirtualProtect((LPVOID)(UINT_PTR)slot, 4, old, &old);
    return 1;
}

static int install(void) {
    HMODULE sdl = stock_sdl();
    void *real[3];
    void *hooks[3];
    int i;
    if (sdl == NULL) return 0;
    get_renderer = (get_renderer_fn)GetProcAddress(sdl, "SDL_GetRenderer");
    logical_size = (logical_size_fn)GetProcAddress(sdl, "SDL_RenderGetLogicalSize");
    wm_info = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWindowWMInfo");
    set_hint = (set_hint_fn)GetProcAddress(sdl, "SDL_SetHint");
    if (get_renderer == NULL || logical_size == NULL || wm_info == NULL || set_hint == NULL) return 0;
    for (i = 0; i < 3; ++i) {
        real[i] = (void *)GetProcAddress(sdl, IMPORTS[i].name);
        if (real[i] == NULL || !stock_import(i) || *(void *volatile *)(UINT_PTR)IMPORTS[i].slot != real[i]) return 0;
    }
    real_min_size = (min_size_fn)real[0];
    real_mouse_state = (mouse_state_fn)real[1];
    real_warp = (warp_fn)real[2];
    hooks[0] = (void *)hook_min_size;
    hooks[1] = (void *)hook_mouse_state;
    hooks[2] = (void *)hook_warp;
    for (i = 0; i < 3; ++i) {
        if (!set_slot(IMPORTS[i].slot, hooks[i])) {
            while (--i >= 0) set_slot(IMPORTS[i].slot, real[i]);
            return 0;
        }
    }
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
                           : "Big Window: not installed (SDL 2.0.3 or the window setup is not the stock one)\r\n");
    return installed;
}

/* For the patcher's tests. */
int __stdcall FtfpBigWindowInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}
