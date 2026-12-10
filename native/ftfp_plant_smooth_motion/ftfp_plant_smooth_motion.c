/* Smooth Motion (Plant Tycoon) -- "Smooth Motion (60 fps)": one more frame between two of the game's, every moving
   picture drawn halfway (../common/smooth_motion.h); the game still runs 30 ticks a second.

   THE GAME.  Plant Tycoon draws a fixed 800x600 picture with SDL 2.0.3 into a software surface of its own (the
   graphics' +0x30) and shows it with the frame routine 0x404050 (SDL_UpdateTexture of the graphics' texture +0x3C,
   SDL_RenderClear, SDL_RenderCopy and SDL_RenderPresent of its renderer +0x34).  It is Fish Tycoon's engine: the
   frame's end (0x408C30, thiscall on the graphics) draws the pointer, then SDL_GetTicks (0x408CEB), SDL_Delay
   until the graphics' +0x78 (0x408CFF), SDL_GetTicks again (0x408D07; the next frame is due 33 ms later), then the
   frame routine (0x408D18).  Pictures reach the screen through SDL_UpperBlit and the game's blitter with alpha and
   scale, 0x404610 (thiscall: surface, x, y, the source's x1, y1, x2, y2, alpha, scale, centred; ret 0x28).

   THE HOOKS.  One entry and four import slots, all checked and written, or none (../ftfp_ds_fish/install_sites.h):
     0x404610: a jump to blit_ex(), which notes the draw and calls the blitter: the game's own (sub esp, 0x5C;
       fldz -- 83 EC 5C D9 EE), or Upscaled Art's jump there (which installs first) in turn.
     SDL_UpperBlit 0x46520C (thunk 0x44E696), SDL_FreeSurface 0x46517C (thunk 0x44E66C): SDL2.dll's, or Upscaled
       Art's (which install first), in turn.
     SDL_GetTicks 0x465164 (thunk 0x44E648), SDL_Delay 0x465168 (thunk 0x44E64E): SDL2.dll's own.  Only the
       frame's end is looked at (by the return address); every other call goes straight on.
   The in-between frame is made inside the frame's SDL_Delay, when 20 ms or more are left: drawn, shown at the
   halfway time as the frame routine shows a frame (the four SDL calls through their slots: Sharp Picture,
   Upscaled Art or SDL, as a frame is), the game's frame put back, and the rest of the wait waited, so the game's
   frame is shown when it was before.  A wait that ran late pauses the in-between frames for a second.  Any fault:
   off for the session.  No log; nothing is written.  Game files and saves are untouched. */
#include <intrin.h>
#include "../common/smooth_motion.h"
#define FTFP_SITE_MAX_BYTES 8
#include "../ftfp_ds_fish/install_sites.h"

#pragma intrinsic(_ReturnAddress)

#define EX_VA 0x00404610u
#define BLIT_SLOT 0x0046520Cu
#define BLIT_THUNK 0x0044E696u
#define FREE_SLOT 0x0046517Cu
#define FREE_THUNK 0x0044E66Cu
#define TICKS_SLOT 0x00465164u
#define TICKS_THUNK 0x0044E648u
#define DELAY_SLOT 0x00465168u
#define DELAY_THUNK 0x0044E64Eu
#define UPDATE_TEXTURE_SLOT 0x004651F8u
#define RENDER_CLEAR_SLOT 0x004651FCu
#define RENDER_COPY_SLOT 0x00465200u
#define RENDER_PRESENT_SLOT 0x00465204u
#define WAIT_RETURN 0x00408D04u         /* after the frame's SDL_Delay */
#define SHOW_RETURN 0x00408D0Cu         /* after the SDL_GetTicks right before the frame routine */
#define GRAPHICS_SCREEN 0x30
#define GRAPHICS_RENDERER 0x34
#define GRAPHICS_TEXTURE 0x3C
#define MIN_WAIT 20                     /* ms left to wait, at least, for an in-between frame */
#define HALF 17                         /* the in-between frame is shown this long before the game's */
#define PAUSE 30                        /* frames without in-between frames after a late wait */

extern IMAGE_DOS_HEADER __ImageBase;

static const unsigned char EX_STOCK[5] = {0x83, 0xEC, 0x5C, 0xD9, 0xEE};

typedef struct sdl_rect {
    int x, y, w, h;
} sdl_rect;

typedef void(__fastcall *ex_fn)(void *self, void *edx, void *src, int x, int y, int sx1, int sy1, int sx2, int sy2,
                                float alpha, float scale, int centred);
typedef int(__cdecl *blit_fn)(void *src, sdl_rect *sr, void *dst, sdl_rect *dr);
typedef void(__cdecl *free_fn)(void *surface);
typedef unsigned int(__cdecl *ticks_fn)(void);
typedef void(__cdecl *delay_fn)(unsigned int ms);
typedef int(__cdecl *lock_fn)(void *surface);
typedef void(__cdecl *unlock_fn)(void *surface);
typedef int(__cdecl *update_texture_fn)(void *, const void *, const void *, int);
typedef int(__cdecl *renderer_fn)(void *);
typedef int(__cdecl *copy_fn)(void *, void *, const void *, const void *);
typedef void(__cdecl *present_fn)(void *);

static ex_fn next_ex;                   /* Upscaled Art's, or the game's (ex_stock) */
static blit_fn next_blit, sdl_blit;
static free_fn next_free;
static ticks_fn next_ticks;
static delay_fn next_delay;
static lock_fn sdl_lock;
static unlock_fn sdl_unlock;

static int installed;
static int in_ex;                       /* inside the blitter: its own SDL_UpperBlit is not noted again */
static int again;                       /* 0 noting; 1 drawing again past the hooks; 2 through them */
static int pause;
static int in_chain;                    /* Upscaled Art follows the draws: the game's frame is drawn again through it */
static void *loop_esi;                  /* esi at the frame's SDL_GetTicks: the graphics */
static void *graphics, *screen;         /* the frame's graphics and its screen (when it is one we draw) */

__declspec(naked) static void ex_stock(void) {
    __asm {
        sub esp, 0x5C
        fldz
        mov eax, 0x00404615
        jmp eax
    }
}

static int usable(void *surface) {
    const unsigned char *format;
    if (surface == NULL) return 0;
    if (*(const int *)((const char *)surface + 8) != SM_W || *(const int *)((const char *)surface + 12) != SM_H) return 0;
    format = *(const unsigned char *const *)((const char *)surface + 4);
    return format != NULL && format[8] == 32 && *(const int *)((const char *)surface + 0x10) >= SM_W * 4;
}

static int sm_screen_lock(unsigned int **pixels, int *pitch_px) {
    if (screen == NULL || sdl_lock(screen) != 0) return 0;
    *pixels = *(unsigned int **)((char *)screen + 0x14);
    *pitch_px = *(const int *)((char *)screen + 0x10) / 4;
    if (*pixels == NULL) {
        sdl_unlock(screen);
        return 0;
    }
    return 1;
}

static void sm_screen_unlock(void) { sdl_unlock(screen); }

static void sm_draw_again(const sm_rec *r, const sm_draw *d, int chain) {
    again = chain ? 2 : 1;
    if (r->kind == SM_EX) {
        (chain ? next_ex : (ex_fn)(void *)ex_stock)(r->self, NULL, r->src, d->x, d->y, d->sr[0], d->sr[1], d->sr[2],
                                                     d->sr[3], d->alpha, d->scale, r->centred);
    } else {
        sdl_rect s, t;
        s.x = d->sr[0];
        s.y = d->sr[1];
        s.w = d->sr[2];
        s.h = d->sr[3];
        t.x = d->x;
        t.y = d->y;
        t.w = t.h = 0;
        (chain ? next_blit : sdl_blit)(r->src, r->whole ? NULL : &s, screen, &t);
    }
    again = 0;
}

static void fail(void) {
    sm_failed = 1;
    again = 0;
}

static void __fastcall blit_ex(void *self, void *edx, void *src, int x, int y, int sx1, int sy1, int sx2, int sy2,
                               float alpha, float scale, int centred) {
    if (!again && !sm_failed && screen != NULL && self == graphics && src != NULL && src != screen) {
        __try {
            sm_draw d;
            d.x = x;
            d.y = y;
            d.sr[0] = sx1;
            d.sr[1] = sy1;
            d.sr[2] = sx2;
            d.sr[3] = sy2;
            d.alpha = alpha;
            d.scale = scale;
            sm_note(SM_EX, _ReturnAddress(), self, src, 0, sx2 - sx1, sy2 - sy1, &d, centred);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            fail();
        }
    }
    ++in_ex;
    next_ex(self, edx, src, x, y, sx1, sy1, sx2, sy2, alpha, scale, centred);
    --in_ex;
}

static int __cdecl hook_blit(void *src, sdl_rect *sr, void *dst, sdl_rect *dr) {
    if (again == 1) return sdl_blit(src, sr, dst, dr);
    if (!again && !in_ex && !sm_failed && screen != NULL && dst == screen && src != NULL && src != dst) {
        __try {
            sm_draw d;
            int w = sr != NULL ? sr->w : *(const int *)((const char *)src + 8);
            int h = sr != NULL ? sr->h : *(const int *)((const char *)src + 12);
            memset(&d, 0, sizeof d);
            d.x = dr != NULL ? dr->x : 0;
            d.y = dr != NULL ? dr->y : 0;
            if (sr != NULL) {
                d.sr[0] = sr->x;
                d.sr[1] = sr->y;
                d.sr[2] = sr->w;
                d.sr[3] = sr->h;
            }
            d.alpha = d.scale = 1.0f;
            sm_note(SM_PLAIN, _ReturnAddress(), NULL, src, sr == NULL, w, h, &d, 0);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            fail();
        }
    }
    return next_blit(src, sr, dst, dr);
}

static void __cdecl hook_free(void *surface) {
    if (surface != NULL && !sm_failed) {
        __try {
            if (surface == screen) {
                screen = NULL;
                sm_clear();
            } else {
                sm_forget(surface);
            }
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            fail();
        }
    }
    next_free(surface);
}

/* The frame's last SDL_GetTicks before the frame routine: the frame drawn is the one shown now. */
static void frame_shown(void) {
    void *now;
    if (sm_failed) return;
    __try {
        graphics = loop_esi;
        now = graphics != NULL ? *(void **)((char *)graphics + GRAPHICS_SCREEN) : NULL;
        if (!usable(now)) now = NULL;
        if (now != screen) {
            screen = now;
            sm_clear();
        } else {
            sm_next_frame();
        }
        if (pause > 0) --pause;
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        fail();
    }
}

static __declspec(noinline) unsigned int __cdecl ticks(void) {
    if (_ReturnAddress() == (void *)(UINT_PTR)SHOW_RETURN) frame_shown();
    return next_ticks();
}

/* SDL_GetTicks' slot: esi kept (at the frame's end it holds the graphics), then ticks(). */
__declspec(naked) static void ticks_entry(void) {
    __asm {
        mov loop_esi, esi
        jmp ticks
    }
}

/* The in-between frame shown as the frame routine 0x404050 shows a frame (its four SDL calls, through the slots). */
static void show(void) {
    void *renderer = *(void **)((char *)graphics + GRAPHICS_RENDERER);
    void *texture = *(void **)((char *)graphics + GRAPHICS_TEXTURE);
    ((update_texture_fn) * (void *volatile *)(UINT_PTR)UPDATE_TEXTURE_SLOT)(
        texture, NULL, *(void **)((char *)screen + 0x14), *(int *)((char *)screen + 0x10));
    ((renderer_fn) * (void *volatile *)(UINT_PTR)RENDER_CLEAR_SLOT)(renderer);
    ((copy_fn) * (void *volatile *)(UINT_PTR)RENDER_COPY_SLOT)(renderer, texture, NULL, NULL);
    ((present_fn) * (void *volatile *)(UINT_PTR)RENDER_PRESENT_SLOT)(renderer);
}

/* The frame's wait: the in-between frame at the halfway time, then the rest of the wait.  1 when it waited. */
static int wait_in_between(unsigned int ms) {
    unsigned int deadline, now;
    int made = 0;
    if (sm_failed || pause > 0 || ms < MIN_WAIT || ms > 40 || screen == NULL || graphics == NULL) return 0;
    deadline = next_ticks() + ms;
    __try {
        made = sm_make(1);
        if (made) {
            now = next_ticks();
            if ((int)(deadline - HALF - now) > 0) next_delay(deadline - HALF - now);
            if ((int)(deadline - next_ticks()) > 4) show();
            sm_restore(in_chain);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        fail();
        __try {
            if (made) sm_copy(sm_real, 1);
        } __except (EXCEPTION_EXECUTE_HANDLER) {
        }
    }
    now = next_ticks();
    if ((int)(deadline - now) > 0) {
        next_delay(deadline - now);
    } else if (made) {
        pause = PAUSE;
    }
    return 1;
}

static void __cdecl delay(unsigned int ms) {
    if (_ReturnAddress() == (void *)(UINT_PTR)WAIT_RETURN && wait_in_between(ms)) return;
    next_delay(ms);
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

/* An import slot: its thunk is jmp [slot] and it holds `want` (or, with `shared`, Upscaled Art's wrapper). */
static int slot_site(ftfp_site_write *w, unsigned int slot, unsigned int thunk, void *want, int shared, void *hook,
                     void **now, unsigned char expect[4]) {
    unsigned char jump[6] = {0xFF, 0x25};
    memcpy(jump + 2, &slot, 4);
    if (want == NULL || !ftfp_site_holds(thunk, jump, 6)) return 0;
    *now = *(void *volatile *)(UINT_PTR)slot;
    if (*now != want && !(shared && inside("Upscaled Art.dll", *now))) return 0;
    memcpy(expect, now, 4);
    ftfp_site_imm32(w, slot, 4, expect, 0, (unsigned int)(UINT_PTR)hook);
    return 1;
}

static int install(void) {
    HMODULE sdl = GetModuleHandleA("SDL2.dll");
    static unsigned char expect[4][4], ex_now[5];
    ftfp_site_write w[5];
    void *now[4];
    if (sdl == NULL) return 0;
    sdl_blit = (blit_fn)GetProcAddress(sdl, "SDL_UpperBlit");
    sdl_lock = (lock_fn)GetProcAddress(sdl, "SDL_LockSurface");
    sdl_unlock = (unlock_fn)GetProcAddress(sdl, "SDL_UnlockSurface");
    if (sdl_blit == NULL || sdl_lock == NULL || sdl_unlock == NULL) return 0;
    /* the blitter's entry: the game's own bytes, or Upscaled Art's jump */
    memcpy(ex_now, (const void *)(UINT_PTR)EX_VA, 5);
    if (memcmp(ex_now, EX_STOCK, 5) == 0) {
        next_ex = (ex_fn)(void *)ex_stock;
    } else {
        const void *to;
        if (ex_now[0] != 0xE9) return 0;
        to = (const void *)(UINT_PTR)(EX_VA + 5u + *(const unsigned int *)(ex_now + 1));
        if (!inside("Upscaled Art.dll", to)) return 0;
        next_ex = (ex_fn)to;
    }
    memset(w, 0, sizeof w);
    ftfp_site_branch(&w[0], EX_VA, 5, ex_now, 0xE9, (const void *)blit_ex);
    if (!slot_site(&w[1], BLIT_SLOT, BLIT_THUNK, (void *)sdl_blit, 1, (void *)hook_blit, &now[0], expect[0]) ||
        !slot_site(&w[2], FREE_SLOT, FREE_THUNK, (void *)GetProcAddress(sdl, "SDL_FreeSurface"), 1,
                   (void *)hook_free, &now[1], expect[1]) ||
        !slot_site(&w[3], TICKS_SLOT, TICKS_THUNK, (void *)GetProcAddress(sdl, "SDL_GetTicks"), 0,
                   (void *)ticks_entry, &now[2], expect[2]) ||
        !slot_site(&w[4], DELAY_SLOT, DELAY_THUNK, (void *)GetProcAddress(sdl, "SDL_Delay"), 0, (void *)delay,
                   &now[3], expect[3])) {
        return 0;
    }
    next_blit = (blit_fn)now[0];
    next_free = (free_fn)now[1];
    next_ticks = (ticks_fn)now[2];
    next_delay = (delay_fn)now[3];
    in_chain = (void *)next_blit != (void *)sdl_blit;
    return ftfp_install_sites(w, 5);
}

/* Called once by the executable's startup loader, before WinMain (a loader tail, after Sharp Picture). */
int __stdcall FtfpStartup(void) {
    if (installed) return 1;
    __try {
        installed = install();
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
