/* Upscaled Art (Plant Tycoon) -- the game drawn with its pictures made 4x bigger by waifu2x, into a 3200x2400
   picture shown fitted to the window (../common/upscaled_art.h).  Active only when "Sharp Picture.ini" beside this
   DLL says Style=upscaled-art and the art is in "Upscaled Art\" beside it.

   THE GAME.  Plant Tycoon draws a fixed 800x600 picture with SDL 2.0.3 into a software surface of its own (the
   graphics' +0x30, made at 0x407E5B) and every frame hands it to SDL with SDL_UpdateTexture (0x404065), then
   SDL_RenderClear, SDL_RenderCopy and SDL_RenderPresent (the frame routine 0x404050).  It is Fish Tycoon's engine:
   one picture loader, 0x40A4D0 (thiscall: the image object, the picture's name; ret 4; the ARGB8888 surface at the
   object's +0), and two blitters, 0x4045A0 (SDL_UpperBlit as it is) and 0x404610 (thiscall: surface, x, y, the
   source's x1, y1, x2, y2, alpha, scale, centred; ret 0x28: SDL_UpperBlit at scale 1 and alpha 1, else its own
   scaled and faded drawing).  Anything else (fills, the game's pixel writes) is caught by the screen's check
   (../common/upscaled_art.h, NEVER WRONG).

   THE HOOKS.  Two entries, one call and seven import slots, all checked and written, or none (../ftfp_ds_fish/
   install_sites.h):
     0x40A4D0 (81 EC 40 01 00 00): a jump to loader(); 0x404610 (83 EC 5C D9 EE): a jump to blit_ex().
     0x408E8A (E8 to 0x402700), the text's call of its font recoloring: to recolor(), which notes the colored
       copy with its font sheet (its art is the sheet's art in that color).
     SDL_UpperBlit 0x46520C, SDL_FreeSurface 0x46517C: SDL2.dll's own.
     SDL_CreateWindow 0x4651B8, SDL_UpdateTexture 0x4651F8, SDL_RenderClear 0x4651FC, SDL_RenderCopy 0x465200,
     SDL_RenderPresent 0x465204: SDL2.dll's own or Sharp Picture.dll's (which installs first).
   When the window is not 800x600, SDL's Clear, Copy and Present of the frame are not called and the shadow is
   shown with our own Direct3D 9Ex device in the very rectangle SDL would draw the picture in (its logical-size
   viewport), so SDL's mouse conversion and Big Window's map every click exactly as before.  At 800x600, or if
   anything fails (then for the session), the frame goes on to the next one (Sharp Picture or SDL) as before.  No
   log; nothing is written.  Game files, art and saves are untouched. */
#define UA_SDL2 1
#include "../common/upscaled_art.h"
#define FTFP_SITE_MAX_BYTES 8
#include "../ftfp_ds_fish/install_sites.h"

#define LOADER_VA 0x0040A4D0u
#define RECOLOR_CALL_VA 0x00408E8Au   /* the text's call of the font recoloring 0x402700 */
#define RECOLOR_VA 0x00402700u
#define EX_VA 0x00404610u
#define BLIT_SLOT 0x0046520Cu
#define FREE_SLOT 0x0046517Cu
#define CREATE_WINDOW_SLOT 0x004651B8u
#define UPDATE_TEXTURE_SLOT 0x004651F8u
#define RENDER_CLEAR_SLOT 0x004651FCu
#define RENDER_COPY_SLOT 0x00465200u
#define RENDER_PRESENT_SLOT 0x00465204u
#define GRAPHICS_SCREEN 0x30

/* SDL_Renderer (2.0.3), as Big Window reads it: logical_w, the viewport (window pixels) and the scale. */
#define R_LOGICAL_W 0xC4
#define R_VIEWPORT_X 0xD4
#define R_VIEWPORT_Y 0xD8
#define R_SCALE_X 0x114
#define R_SCALE_Y 0x118

extern IMAGE_DOS_HEADER __ImageBase;

static const unsigned char LOADER_STOCK[6] = {0x81, 0xEC, 0x40, 0x01, 0x00, 0x00};
static const unsigned char RECOLOR_CALL_STOCK[5] = {0xE8, 0x71, 0x98, 0xFF, 0xFF};
static const unsigned char EX_STOCK[5] = {0x83, 0xEC, 0x5C, 0xD9, 0xEE};

enum { I_BLIT, I_FREE, I_WINDOW, I_UPDATE, I_CLEAR, I_COPY, I_PRESENT, IMPORTS_N };

/* Each hooked import: its slot, its thunk (jmp [slot]), SDL2's name, and whether Sharp Picture may hold it. */
static const struct {
    unsigned int slot, thunk;
    const char *name;
    int shared;
} IMPORTS[IMPORTS_N] = {
    {BLIT_SLOT, 0x0044E696u, "SDL_UpperBlit", 0},
    {FREE_SLOT, 0x0044E66Cu, "SDL_FreeSurface", 0},
    {CREATE_WINDOW_SLOT, 0x0044E714u, "SDL_CreateWindow", 1},
    {UPDATE_TEXTURE_SLOT, 0x0044E6B4u, "SDL_UpdateTexture", 1},
    {RENDER_CLEAR_SLOT, 0x0044E6AEu, "SDL_RenderClear", 1},
    {RENDER_COPY_SLOT, 0x0044E6A8u, "SDL_RenderCopy", 1},
    {RENDER_PRESENT_SLOT, 0x0044E6A2u, "SDL_RenderPresent", 1},
};

typedef struct {
    unsigned char major, minor, patch;
} sdl_version;
typedef void(__cdecl *get_version_fn)(sdl_version *);
typedef void *(__fastcall *loader_fn)(void *self, void *edx, const char *name);
typedef void *(__fastcall *recolor_fn)(void *font, void *edx, unsigned int color);
typedef void(__fastcall *ex_fn)(void *self, void *edx, void *src, int x, int y, int sx1, int sy1, int sx2, int sy2,
                                float alpha, float scale, int centred);
typedef int(__cdecl *blit_fn)(void *src, int *sr, void *dst, int *dr);
typedef void(__cdecl *free_fn)(void *surface);
typedef void *(__cdecl *create_window_fn)(const char *, int, int, int, int, unsigned int);
typedef int(__cdecl *update_texture_fn)(void *, const void *, const void *, int);
typedef int(__cdecl *renderer_fn)(void *);
typedef int(__cdecl *copy_fn)(void *, void *, const void *, const void *);
typedef void(__cdecl *present_fn)(void *);
typedef int(__cdecl *wm_info_fn)(void *, void *);

static void *next[IMPORTS_N];
static wm_info_fn wm_info;

static int installed;
static int in_ex;                       /* inside 0x404610: its own SDL_UpperBlit is not drawn twice */
static HWND game_window;
static const void *frame_pixels;        /* the screen's pixels, as the frame hands them to SDL */
static int frame_pitch;
static void *frame_texture;
static int drawing;                     /* this frame is ours: SDL's Clear and Copy are skipped */

__declspec(naked) static void loader_stock(void) {
    __asm {
        sub esp, 0x140
        mov eax, 0x0040A4D6
        jmp eax
    }
}

__declspec(naked) static void ex_stock(void) {
    __asm {
        sub esp, 0x5C
        fldz
        mov eax, 0x00404615
        jmp eax
    }
}

static int is_screen(const void *surface) {
    return surface != NULL && frame_pixels != NULL && UA_PIXELS(surface) == frame_pixels &&
           UA_SURF_W(surface) == UA_W && UA_SURF_H(surface) == UA_H;
}

/* The screen while the shadow follows it: locked, its pixels for upscaled_art.h. */
static int lock_screen(void *surface) {
    if (ua_fn.lock(surface) != 0) return 0;
    ua_screen = (const unsigned char *)UA_PIXELS(surface);
    ua_screen_pitch = UA_PITCH(surface);
    return 1;
}

static void *__fastcall loader(void *self, void *edx, const char *name) {
    void *result = ((loader_fn)(void *)loader_stock)(self, edx, name);
    __try {
        if (self != NULL && *(void **)self != NULL) ua_loaded(*(void **)self, name);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return result;
}

/* The text's font in a color (0x402700, thiscall: the font, the color 0x00BBGGRR; ret 4): a copy of the
   font's sheet with each pixel ANDed with the color (the sheet is white), made once a color and kept.  The copy
   is noted with its sheet, so its art is the sheet's art in that color. */
static void *__fastcall recolor(void *font, void *edx, unsigned int color) {
    void *made = ((recolor_fn)(void *)(UINT_PTR)RECOLOR_VA)(font, edx, color);
    __try {
        void *image = font != NULL ? *(void **)((char *)font + 0xC) : NULL;
        void *sheet = image != NULL ? *(void **)image : NULL;
        if (made != NULL && sheet != NULL && made != sheet) {
            ua_recolored(made, sheet, ((color & 0xFFu) << 16) | (color & 0xFF00u) | ((color >> 16) & 0xFFu));
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
    return made;
}

static void __fastcall blit_ex(void *self, void *edx, void *src, int x, int y, int sx1, int sy1, int sx2, int sy2,
                               float alpha, float scale, int centred) {
    int mirror = 0, plain = 0, c[6], r[4];
    void *dst = NULL;
    if (ua_live && !ua_failed && src != NULL) {
        __try {
            dst = *(void **)((char *)self + GRAPHICS_SCREEN);
            if (is_screen(dst) && src != dst && scale > 0.0f && alpha > 0.0f && lock_screen(dst)) {
                plain = scale == 1.0f && alpha == 1.0f;
                if (plain) {
                    int sr[4];
                    sr[0] = sx1;
                    sr[1] = sy1;
                    sr[2] = sx2 - sx1;
                    sr[3] = sy2 - sy1;
                    mirror = ua_clip_blit(src, sr, dst, x, y, c);
                    if (mirror) ua_before(c);
                } else {
                    mirror = ua_ex_rect(x, y, sx2 - sx1, sy2 - sy1, scale, centred & 0xFF, r);
                    if (mirror) ua_sync(r[0] - 1, r[1] - 1, r[2] + 2, r[3] + 2);
                }
                ua_fn.unlock(dst);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            mirror = 0;
        }
    }
    ++in_ex;
    ((ex_fn)(void *)ex_stock)(self, edx, src, x, y, sx1, sy1, sx2, sy2, alpha, scale, centred);
    --in_ex;
    if (mirror && ua_fn.lock(src) == 0) {
        if (lock_screen(dst)) {
            __try {
                if (plain) {
                    ua_after_blit(src, c);
                } else {
                    ua_after_ex(src, sx1, sy1, sx2 - sx1, sy2 - sy1, r, alpha);
                }
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                ua_fail();
            }
            ua_fn.unlock(dst);
        }
        ua_fn.unlock(src);
    }
}

static int __cdecl hook_blit(void *src, int *sr, void *dst, int *dr) {
    int mirror = 0, c[6], result;
    if (ua_live && !ua_failed && !in_ex && src != NULL && src != dst) {
        __try {
            if (is_screen(dst) && lock_screen(dst)) {
                mirror = ua_clip_blit(src, sr, dst, dr != NULL ? dr[0] : 0, dr != NULL ? dr[1] : 0, c);
                if (mirror) ua_before(c);
                ua_fn.unlock(dst);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            mirror = 0;
        }
    }
    result = ((blit_fn)next[I_BLIT])(src, sr, dst, dr);
    if (mirror && result == 0 && ua_fn.lock(src) == 0) {
        if (lock_screen(dst)) {
            __try {
                ua_after_blit(src, c);
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                ua_fail();
            }
            ua_fn.unlock(dst);
        }
        ua_fn.unlock(src);
    }
    return result;
}

static void __cdecl hook_free(void *surface) {
    if (surface != NULL) {
        __try {
            ua_forget(surface);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
    }
    ((free_fn)next[I_FREE])(surface);
}

static void *__cdecl hook_create_window(const char *title, int x, int y, int w, int h, unsigned int flags) {
    void *window = ((create_window_fn)next[I_WINDOW])(title, x, y, w, h, flags);
    if (window != NULL && game_window == NULL) {
        unsigned char info[64];
        memset(info, 0, sizeof info);
        info[0] = 2;   /* SDL_VERSION 2.0.3 */
        info[2] = 3;
        if (wm_info(window, info) && *(HWND *)(info + 8) != NULL) game_window = *(HWND *)(info + 8);
    }
    return window;
}

/* The window's client size when the shadow should be shown: not minimised, not 800x600. */
static int scaled(int *cw, int *ch) {
    RECT r;
    if (game_window == NULL || ua_failed || IsIconic(game_window)) return 0;
    if (!GetClientRect(game_window, &r) || r.right <= 0 || r.bottom <= 0) return 0;
    if (r.right == UA_W && r.bottom == UA_H) return 0;
    *cw = r.right;
    *ch = r.bottom;
    return 1;
}

static int __cdecl hook_update_texture(void *texture, const void *rect, const void *pixels, int pitch) {
    int result = ((update_texture_fn)next[I_UPDATE])(texture, rect, pixels, pitch);   /* SDL's picture: current */
    int cw, ch;
    drawing = 0;
    if (rect == NULL && pixels != NULL && pitch >= UA_W * 4 && !ua_failed) {
        if (pixels != frame_pixels) ua_stop();   /* another screen: start again from its pixels */
        frame_pixels = pixels;
        frame_pitch = pitch;
        frame_texture = texture;
        if (scaled(&cw, &ch)) {
            drawing = 1;
        } else {
            ua_stop();
            if (ua_dev != NULL) ua_free_device();   /* back at 800x600: SDL draws again */
        }
    }
    return result;
}

static int __cdecl hook_render_clear(void *renderer) {
    return drawing ? 0 : ((renderer_fn)next[I_CLEAR])(renderer);
}

static int __cdecl hook_render_copy(void *renderer, void *texture, const void *from, const void *to) {
    return drawing && texture == frame_texture ? 0 : ((copy_fn)next[I_COPY])(renderer, texture, from, to);
}

/* Where SDL draws the picture (its logical-size viewport), in window pixels. */
static int sdl_rect(const unsigned char *r, int *x, int *y, int *w, int *h) {
    float sx, sy;
    if (r == NULL || *(const int *)(r + R_LOGICAL_W) != UA_W) return 0;
    sx = *(const float *)(r + R_SCALE_X);
    sy = *(const float *)(r + R_SCALE_Y);
    if (!(sx > 0.0f) || !(sy > 0.0f)) return 0;
    *x = *(const int *)(r + R_VIEWPORT_X);
    *y = *(const int *)(r + R_VIEWPORT_Y);
    *w = (int)floor(UA_W * (double)sx + 0.5);
    *h = (int)floor(UA_H * (double)sy + 0.5);
    return 1;
}

/* Shows the frame from the shadow; 1 when it is on the screen. */
static int present(void *renderer) {
    int cw, ch, x = 0, y = 0, w = 0, h = 0, ok;
    if (!scaled(&cw, &ch)) return 0;
    ua_screen = (const unsigned char *)frame_pixels;
    ua_screen_pitch = frame_pitch;
    ok = ua_live ? 1 : ua_start();
    if (ok) ua_sync(0, 0, UA_W, UA_H);
    if (ok && !sdl_rect((const unsigned char *)renderer, &x, &y, &w, &h)) ua_fit(cw, ch, 0, 1, &x, &y, &w, &h);
    return ok && ua_show(game_window, cw, ch, x, y, w, h, 1);
}

static void __cdecl hook_render_present(void *renderer) {
    if (drawing) {
        int ok = 0;
        drawing = 0;
        __try {
            ok = present(renderer);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            ok = 0;
        }
        if (ok) return;
        ua_fail();   /* from now on the frame goes on as before */
        ((renderer_fn)next[I_CLEAR])(renderer);
        ((copy_fn)next[I_COPY])(renderer, frame_texture, NULL, NULL);
    }
    ((present_fn)next[I_PRESENT])(renderer);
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
    HMODULE sdl = GetModuleHandleA("SDL2.dll"), image = GetModuleHandleA("SDL2_image.dll");
    static unsigned char expect[IMPORTS_N][4];
    static void *const hooks[IMPORTS_N] = {(void *)hook_blit, (void *)hook_free, (void *)hook_create_window,
                                           (void *)hook_update_texture, (void *)hook_render_clear,
                                           (void *)hook_render_copy, (void *)hook_render_present};
    ftfp_site_write w[3 + IMPORTS_N];
    get_version_fn get_version;
    sdl_version version;
    int i;
    if (sdl == NULL || image == NULL) return 0;
    get_version = (get_version_fn)GetProcAddress(sdl, "SDL_GetVersion");
    wm_info = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWindowWMInfo");
    ua_fn.lock = (int(__cdecl *)(void *))GetProcAddress(sdl, "SDL_LockSurface");
    ua_fn.unlock = (void(__cdecl *)(void *))GetProcAddress(sdl, "SDL_UnlockSurface");
    ua_fn.free_surface = (void(__cdecl *)(void *))GetProcAddress(sdl, "SDL_FreeSurface");
    ua_fn.rw_from_mem = (void *(__cdecl *)(void *, int))GetProcAddress(sdl, "SDL_RWFromMem");
    ua_fn.convert_format =
        (void *(__cdecl *)(void *, unsigned int, unsigned int))GetProcAddress(sdl, "SDL_ConvertSurfaceFormat");
    ua_fn.get_blend = (int(__cdecl *)(void *, int *))GetProcAddress(sdl, "SDL_GetSurfaceBlendMode");
    ua_fn.get_color_key = (int(__cdecl *)(void *, unsigned int *))GetProcAddress(sdl, "SDL_GetColorKey");
    ua_fn.get_alpha_mod = (int(__cdecl *)(void *, unsigned char *))GetProcAddress(sdl, "SDL_GetSurfaceAlphaMod");
    ua_fn.get_color_mod = (int(__cdecl *)(void *, unsigned char *, unsigned char *, unsigned char *))GetProcAddress(
        sdl, "SDL_GetSurfaceColorMod");
    ua_fn.img_load_rw = (void *(__cdecl *)(void *, int))GetProcAddress(image, "IMG_Load_RW");
    if (get_version == NULL || wm_info == NULL || ua_fn.lock == NULL || ua_fn.unlock == NULL ||
        ua_fn.free_surface == NULL || ua_fn.rw_from_mem == NULL || ua_fn.convert_format == NULL ||
        ua_fn.get_blend == NULL || ua_fn.get_color_key == NULL || ua_fn.get_alpha_mod == NULL ||
        ua_fn.get_color_mod == NULL || ua_fn.img_load_rw == NULL) {
        return 0;
    }
    version.major = version.minor = version.patch = 0;
    get_version(&version);
    if (version.major != 2 || version.minor != 0 || version.patch != 3) return 0;
    memset(w, 0, sizeof w);
    ftfp_site_branch(&w[0], LOADER_VA, 6, LOADER_STOCK, 0xE9, (const void *)loader);
    ftfp_site_branch(&w[1], EX_VA, 5, EX_STOCK, 0xE9, (const void *)blit_ex);
    for (i = 0; i < IMPORTS_N; ++i) {
        unsigned char jump[6] = {0xFF, 0x25};
        void *own = (void *)GetProcAddress(sdl, IMPORTS[i].name), *now;
        memcpy(jump + 2, &IMPORTS[i].slot, 4);
        if (own == NULL || !ftfp_site_holds(IMPORTS[i].thunk, jump, 6)) return 0;
        now = *(void *volatile *)(UINT_PTR)IMPORTS[i].slot;
        if (now != own && !(IMPORTS[i].shared && inside("Sharp Picture.dll", now))) return 0;
        next[i] = now;
        memcpy(expect[i], &now, 4);
        ftfp_site_imm32(&w[2 + i], IMPORTS[i].slot, 4, expect[i], 0, (unsigned int)(UINT_PTR)hooks[i]);
    }
    ftfp_site_branch(&w[2 + IMPORTS_N], RECOLOR_CALL_VA, 5, RECOLOR_CALL_STOCK, 0xE8, (const void *)recolor);
    return ftfp_install_sites(w, 3 + IMPORTS_N);
}

/* Called once by the executable's startup loader, before WinMain (a loader tail). */
int __stdcall FtfpStartup(void) {
    if (installed) return 1;
    __try {
        installed = ua_chosen((HMODULE)&__ImageBase) && install();
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        installed = 0;
    }
    return installed;
}

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}
