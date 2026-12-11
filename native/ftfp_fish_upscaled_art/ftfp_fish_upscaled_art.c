/* Upscaled Art (Fish Tycoon) -- the game drawn with its pictures made 4x bigger by waifu2x, into a 3200x2400
   picture shown fitted to the window (../common/upscaled_art.h).  Active only when "Sharp Picture.ini" beside this
   DLL says Style=upscaled-art and the art is in "Upscaled Art\" beside it.

   THE GAME.  Fish Tycoon is an SDL 1.2 game; its 800x600 picture is SDL's screen surface (the graphics' +0x30),
   shown once a frame by SDL_Flip (thunk 0x42A62A, slot 0x4401C8).  Every picture comes from one loader,
   0x409AB0 (thiscall: the image object, the picture's name; ret 4): "\images\<name>" if there is such a file, else
   the name in Assets\ft.dat; it leaves the SDL surface at the object's +0.  Pictures reach the screen through two
   blitters (tests/fish_draw_emulator.py): 0x404150, SDL_UpperBlit as it is, and 0x4041C0 (thiscall: surface, x, y,
   the source's x1, y1, x2, y2, alpha, scale, centered; ret 0x28), SDL_UpperBlit at scale 1 and alpha 1, else its own
   scaled and faded drawing into the screen's pixels.  The text (0x4087E0, or Unicode Text.dll's) blits its letters
   with SDL_UpperBlit or 0x4041C0 too.  The game's color fills (the dimming behind a window, panels) are one
   routine, 0x403610 (thiscall: the graphics, its rectangle x1, y1, x2, y2, red, green, blue and alpha 0..1; ret
   0x14): SDL_FillRect at alpha 1, else its own blend into the screen's pixels; they are drawn the same in the
   shadow (ua_filled), so the art under them stays upscaled.  Anything else (the game's pixel writes) is caught by
   the screen's check (../common/upscaled_art.h, NEVER WRONG).  The draws are noted as they happen and drawn on the
   GPU when the frame is shown (../common/upscaled_art.h, AS FAST AS THE GAME).

   THE HOOKS.  Three entries, one call and three import slots, all checked and written, or none (../ftfp_ds_fish/
   install_sites.h):
     0x409AB0 (81 EC 40 01 00 00, sub esp, 0x140): a jump to loader(), which runs the loader and notes the
       surface's picture name.
     0x4041C0 (83 EC 4C D9 EE, sub esp, 0x4C; fldz): a jump to blit_ex(), which runs the blitter and draws the same
       into the shadow.
     0x403610 (83 EC 0C 55 56, sub esp, 0xC; push ebp; push esi): a jump to fill(), which runs the fill and fills
       the same in the shadow.
     0x40884A (E8 to 0x402730), the text's call of its font recoloring: to recolor(), which notes the colored
       copy with its font sheet (its art is the sheet's art in that color).
     SDL_UpperBlit 0x44018C (thunk 0x42A600), SDL_FreeSurface 0x440178 (thunk 0x42A5E2): SDL.dll's own.
     SDL_Flip 0x4401C8 (thunk 0x42A62A): SDL.dll's, Maximizable Window's or Sharp Picture's (which install first).
   When the windowed picture is shown at another size than 800x600, the shadow is drawn in Maximizable Window's
   rectangle (its black bars, rounded down as it rounds them), so every click lands where it did; its window
   procedure draws it again on WM_PAINT.  At 800x600, in full screen, or if anything fails (then for the session),
   the flip goes on to the next one as before.  No log; nothing is written.  Game files, art and saves are
   untouched. */
#define UA_SDL2 0
#include "../common/upscaled_art.h"
#define FTFP_SITE_MAX_BYTES 8
#include "../ftfp_ds_fish/install_sites.h"

#define SDL_FULLSCREEN 0x80000000u
#define LOADER_VA 0x00409AB0u
#define RECOLOR_CALL_VA 0x0040884Au   /* the text's call of the font recoloring 0x402730 */
#define RECOLOR_VA 0x00402730u
#define EX_VA 0x004041C0u
#define FILL_VA 0x00403610u
#define BLIT_SLOT 0x0044018Cu
#define BLIT_THUNK 0x0042A600u
#define FREE_SLOT 0x00440178u
#define FREE_THUNK 0x0042A5E2u
#define FLIP_SLOT 0x004401C8u
#define FLIP_THUNK 0x0042A62Au
#define GRAPHICS_SCREEN 0x30
#define GRAPHICS_CLIP 0x38            /* the graphics' clip: x1, y1, x2, y2 */

extern IMAGE_DOS_HEADER __ImageBase;

static const unsigned char LOADER_STOCK[6] = {0x81, 0xEC, 0x40, 0x01, 0x00, 0x00};
static const unsigned char RECOLOR_CALL_STOCK[5] = {0xE8, 0xE1, 0x9E, 0xFF, 0xFF};
static const unsigned char EX_STOCK[5] = {0x83, 0xEC, 0x4C, 0xD9, 0xEE};
static const unsigned char FILL_STOCK[5] = {0x83, 0xEC, 0x0C, 0x55, 0x56};

typedef struct sdl_wm_info {
    BYTE major, minor, patch;
    HWND window;
    HGLRC gl_context;
} sdl_wm_info;

typedef void *(__fastcall *loader_fn)(void *self, void *edx, const char *name);
typedef void *(__fastcall *recolor_fn)(void *font, void *edx, unsigned int color);
typedef void(__fastcall *ex_fn)(void *self, void *edx, void *src, int x, int y, int sx1, int sy1, int sx2, int sy2,
                                float alpha, float scale, int centered);
typedef void(__fastcall *fill_fn)(void *self, void *edx, int *rect, float red, float green, float blue, float alpha);
typedef int(__cdecl *blit_fn)(void *src, short *sr, void *dst, short *dr);
typedef void(__cdecl *free_fn)(void *surface);
typedef int(__cdecl *flip_fn)(void *surface);
typedef int(__cdecl *wm_info_fn)(sdl_wm_info *info);

static blit_fn next_blit;
static free_fn next_free;
static flip_fn next_flip;
static wm_info_fn sdl_wm_info_get;

static int installed;
static int in_ex;                       /* inside 0x4041C0: its own SDL_UpperBlit is not drawn twice */
static void *screen;                    /* the surface flipped last */
static void *shown;                     /* the surface whose frame we showed last (for WM_PAINT) */
static HWND game_window;
static WNDPROC next_window_proc;

/* The game's code, from the instruction after each hooked entry. */
__declspec(naked) static void loader_stock(void) {
    __asm {
        sub esp, 0x140
        mov eax, 0x00409AB6
        jmp eax
    }
}

__declspec(naked) static void ex_stock(void) {
    __asm {
        sub esp, 0x4C
        fldz
        mov eax, 0x004041C5
        jmp eax
    }
}

__declspec(naked) static void fill_stock(void) {
    __asm {
        sub esp, 0xC
        push ebp
        push esi
        mov eax, 0x00403615
        jmp eax
    }
}

/* The screen while the shadow follows it: locked, its pixels for upscaled_art.h. */
static int lock_screen(void) {
    if (screen == NULL || ua_fn.lock(screen) != 0) return 0;
    ua_screen = (const unsigned char *)UA_PIXELS(screen);
    ua_screen_pitch = UA_PITCH(screen);
    if (ua_screen == NULL) {
        ua_fn.unlock(screen);
        return 0;
    }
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

/* The text's font in a color (0x402730, thiscall: the font, the color 0x00BBGGRR; ret 4): a copy of the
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
                               float alpha, float scale, int centered) {
    int mirror = 0, plain = 0, c[6], r[4];
    if (ua_live && !ua_failed && src != NULL) {
        __try {
            void *dst = *(void **)((char *)self + GRAPHICS_SCREEN);
            if (dst == screen && scale > 0.0f && alpha > 0.0f && lock_screen()) {
                plain = scale == 1.0f && alpha == 1.0f;
                if (plain) {
                    int sr[4];
                    sr[0] = sx1;
                    sr[1] = sy1;
                    sr[2] = sx2 - sx1;
                    sr[3] = sy2 - sy1;
                    mirror = ua_clip_blit(src, sr, dst, x, y, c);
                    if (mirror) ua_before(src, c);
                } else {
                    mirror = ua_ex_rect(x, y, sx2 - sx1, sy2 - sy1, scale, centered & 0xFF, r);
                    if (mirror) ua_sync(r[0] - 1, r[1] - 1, r[2] + 2, r[3] + 2);
                }
                ua_fn.unlock(screen);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            mirror = 0;
        }
    }
    ++in_ex;
    ((ex_fn)(void *)ex_stock)(self, edx, src, x, y, sx1, sy1, sx2, sy2, alpha, scale, centered);
    --in_ex;
    if (mirror && ua_fn.lock(src) == 0) {
        if (lock_screen()) {
            __try {
                if (plain) {
                    ua_after_blit(src, c);
                } else {
                    ua_after_ex(src, sx1, sy1, sx2 - sx1, sy2 - sy1, r, alpha);
                }
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                ua_fail();
            }
            ua_fn.unlock(screen);
        }
        ua_fn.unlock(src);
    }
}

/* The game's color fill (0x403610): the rectangle (x1, y1)-(x2, y2) clipped to the graphics' clip, filled with the
   color (each 0..1, times 255 truncated) at alpha 1, else blended over by round(alpha * 255).  The same fill in the
   shadow, so what is under it stays upscaled. */
static void __fastcall fill(void *self, void *edx, int *rect, float red, float green, float blue, float alpha) {
    int mirror = 0, blend = 0, x = 0, y = 0, w = 0, h = 0;
    unsigned int argb = 0;
    if (ua_live && !ua_failed && self != NULL && rect != NULL && alpha > 0.0f && alpha <= 1.0f) {
        __try {
            const int *clip = (const int *)((char *)self + GRAPHICS_CLIP);
            if (*(void **)((char *)self + GRAPHICS_SCREEN) == screen && lock_screen()) {
                x = rect[0] > clip[0] ? rect[0] : clip[0];
                y = rect[1] > clip[1] ? rect[1] : clip[1];
                w = (rect[2] < clip[2] ? rect[2] : clip[2]) - x;
                h = (rect[3] < clip[3] ? rect[3] : clip[3]) - y;
                mirror = ua_clip_screen(&x, &y, &w, &h);
                if (mirror) {
                    blend = alpha != 1.0f;
                    argb = ((unsigned int)(int)(red * 255.0) & 0xFFu) << 16 |
                           ((unsigned int)(int)(green * 255.0) & 0xFFu) << 8 |
                           ((unsigned int)(int)(blue * 255.0) & 0xFFu) |
                           (blend ? (unsigned int)(int)(alpha * 255.0 + 0.5) << 24 : 0xFF000000u);
                    if (blend) ua_sync(x, y, w, h);
                }
                ua_fn.unlock(screen);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            mirror = 0;
        }
    }
    ((fill_fn)(void *)fill_stock)(self, edx, rect, red, green, blue, alpha);
    if (mirror && lock_screen()) {
        __try {
            ua_filled(x, y, w, h, argb, blend);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            ua_fail();
        }
        ua_fn.unlock(screen);
    }
}

static int __cdecl hook_blit(void *src, short *sr, void *dst, short *dr) {
    int mirror = 0, c[6], result;
    if (ua_live && !ua_failed && !in_ex && src != NULL && dst != NULL && dst == screen && src != dst) {
        __try {
            int rect[4];
            if (sr != NULL) {
                rect[0] = sr[0];
                rect[1] = sr[1];
                rect[2] = (unsigned short)sr[2];
                rect[3] = (unsigned short)sr[3];
            }
            if (lock_screen()) {
                mirror = ua_clip_blit(src, sr != NULL ? rect : NULL, dst, dr != NULL ? dr[0] : 0,
                                      dr != NULL ? dr[1] : 0, c);
                if (mirror) ua_before(src, c);
                ua_fn.unlock(screen);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            mirror = 0;
        }
    }
    result = next_blit(src, sr, dst, dr);
    if (mirror && result == 0 && ua_fn.lock(src) == 0) {
        if (lock_screen()) {
            __try {
                ua_after_blit(src, c);
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                ua_fail();
            }
            ua_fn.unlock(screen);
        }
        ua_fn.unlock(src);
    }
    return result;
}

static void __cdecl hook_free(void *surface) {
    if (surface != NULL) {
        __try {
            ua_forget(surface);
            if (surface == screen) screen = NULL;
            if (surface == shown) shown = NULL;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
    }
    next_free(surface);
}

/* The window's client size when the shadow should be shown for `surface`: a windowed 800x600 picture of 32 bits a
   pixel (x8r8g8b8), shown at another size, not minimized. */
static int scaled(void *surface, int *cw, int *ch) {
    RECT rc;
    if (surface == NULL || game_window == NULL || (UA_FLAGS(surface) & SDL_FULLSCREEN) != 0) return 0;
    if (UA_SURF_W(surface) != UA_W || UA_SURF_H(surface) != UA_H || UA_FORMAT(surface) == NULL) return 0;
    if (UA_BPP(UA_FORMAT(surface)) != 32 || UA_MASK(UA_FORMAT(surface), 0) != 0xFF0000u ||
        UA_MASK(UA_FORMAT(surface), 1) != 0xFF00u || UA_MASK(UA_FORMAT(surface), 2) != 0xFFu) {
        return 0;
    }
    if (IsIconic(game_window) || !GetClientRect(game_window, &rc) || rc.right <= 0 || rc.bottom <= 0) return 0;
    if (rc.right == UA_W && rc.bottom == UA_H) return 0;
    *cw = rc.right;
    *ch = rc.bottom;
    return 1;
}

/* Shows the frame in `surface` from the shadow; 1 when it is on the screen. */
static int present(void *surface) {
    int cw, ch, x, y, w, h, ok = 0;
    if (!scaled(surface, &cw, &ch)) {
        ua_stop();
        if (ua_dev != NULL) ua_free_device();   /* back at 800x600 or full screen: the window is the game's again */
        screen = surface;
        shown = NULL;
        return 0;
    }
    if (surface != screen) ua_stop();
    screen = surface;
    if (!lock_screen()) return 0;
    __try {
        ok = ua_live ? 1 : ua_start();
        if (ok) {
            ua_fit(cw, ch, 0, 0, &x, &y, &w, &h);   /* Maximizable Window's rectangle */
            ok = ua_show(game_window, cw, ch, x, y, w, h, 1);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        ok = 0;
    }
    ua_fn.unlock(surface);
    if (!ok) {
        ua_fail();
        shown = NULL;
        return 0;
    }
    shown = surface;
    return 1;
}

static LRESULT CALLBACK window_proc(HWND window, UINT message, WPARAM wparam, LPARAM lparam) {
    if (message == WM_PAINT && shown != NULL && ua_dev != NULL && !ua_failed) {
        int ok = 0, cw, ch, x, y, w, h;
        PAINTSTRUCT paint;
        if (BeginPaint(window, &paint) != NULL) EndPaint(window, &paint);
        __try {
            if (scaled(shown, &cw, &ch)) {
                ua_fit(cw, ch, 0, 0, &x, &y, &w, &h);
                ok = ua_show(game_window, cw, ch, x, y, w, h, 0);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            ok = 0;
        }
        if (ok) return 0;
        shown = NULL;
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

static int __cdecl hook_flip(void *surface) {
    if (!ua_failed) {
        int ok = 0;
        __try {
            attach_window();
            ok = present(surface);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            ua_fail();
            ok = 0;
        }
        if (ok) return 0;
    }
    return next_flip(surface);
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

/* An import slot: its thunk is jmp [slot] and it holds `want` (or, with `others`, a companion's wrapper). */
static int slot_site(ftfp_site_write *w, unsigned int slot, unsigned int thunk, void *want, int others,
                     void *hook, void **now, unsigned char expect[4]) {
    unsigned char jump[6] = {0xFF, 0x25};
    memcpy(jump + 2, &slot, 4);
    if (want == NULL || !ftfp_site_holds(thunk, jump, 6)) return 0;
    *now = *(void *volatile *)(UINT_PTR)slot;
    if (*now != want && !(others && (inside("Maximizable Window.dll", *now) || inside("Sharp Picture.dll", *now)))) {
        return 0;
    }
    memcpy(expect, now, 4);
    ftfp_site_imm32(w, slot, 4, expect, 0, (unsigned int)(UINT_PTR)hook);
    return 1;
}

static int install(void) {
    HMODULE sdl = GetModuleHandleA("SDL.dll");
    static unsigned char expect[3][4];
    ftfp_site_write w[7];
    void *now[3];
    if (sdl == NULL) return 0;
    ua_fn.lock = (int(__cdecl *)(void *))GetProcAddress(sdl, "SDL_LockSurface");
    ua_fn.unlock = (void(__cdecl *)(void *))GetProcAddress(sdl, "SDL_UnlockSurface");
    sdl_wm_info_get = (wm_info_fn)GetProcAddress(sdl, "SDL_GetWMInfo");
    if (ua_fn.lock == NULL || ua_fn.unlock == NULL || sdl_wm_info_get == NULL) return 0;
    memset(w, 0, sizeof w);
    ftfp_site_branch(&w[0], LOADER_VA, 6, LOADER_STOCK, 0xE9, (const void *)loader);
    ftfp_site_branch(&w[1], EX_VA, 5, EX_STOCK, 0xE9, (const void *)blit_ex);
    if (!slot_site(&w[2], BLIT_SLOT, BLIT_THUNK, (void *)GetProcAddress(sdl, "SDL_UpperBlit"), 0, (void *)hook_blit,
                   &now[0], expect[0]) ||
        !slot_site(&w[3], FREE_SLOT, FREE_THUNK, (void *)GetProcAddress(sdl, "SDL_FreeSurface"), 0,
                   (void *)hook_free, &now[1], expect[1]) ||
        !slot_site(&w[4], FLIP_SLOT, FLIP_THUNK, (void *)GetProcAddress(sdl, "SDL_Flip"), 1, (void *)hook_flip,
                   &now[2], expect[2])) {
        return 0;
    }
    next_blit = (blit_fn)now[0];
    next_free = (free_fn)now[1];
    next_flip = (flip_fn)now[2];
    ftfp_site_branch(&w[5], RECOLOR_CALL_VA, 5, RECOLOR_CALL_STOCK, 0xE8, (const void *)recolor);
    ftfp_site_branch(&w[6], FILL_VA, 5, FILL_STOCK, 0xE9, (const void *)fill);
    return ftfp_install_sites(w, 7);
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
