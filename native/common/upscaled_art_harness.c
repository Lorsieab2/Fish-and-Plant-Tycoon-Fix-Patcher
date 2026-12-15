/* Test harness for Upscaled Art (tests/test_upscaled_art_dll.py builds and runs it; never shipped).  It compiles the
   very code the DLLs compile (upscaled_art.h, SDL 1.2's surface layout) with stand-in surfaces, and draws with the
   DLLs' Direct3D code into a hidden window.

   upscaled_art_harness check <orig.argb> <art.argb> <w> <h>
       The art check as a picture is loaded: prints "bad B of T accepted A".

   upscaled_art_harness scenario <seed> <frames> [busy|fade|change]
       A made-up game drawing frames on an 800x600 screen, shown in a 2560x1494 window: a background and sprites
       with art (the art is the picture made 4x bigger with a little noise, so it is not the original), sprites
       without art, blits clipped at the edges, scaled and faded draws (the games' blitter: nearest pixel, alpha
       (a * alpha + 127) >> 8), fills and pixel writes the hooks never see, and pictures changed after they were
       loaded; "fade" adds a whole-screen fade over it every frame, "change" a new background every frame (its art
       not decoded yet).  Each draw goes through the hooks' calls exactly as the DLLs make them, and each frame is
       shown as the DLLs show it.  After every frame the shadow is read back: every 4x4 block must be within the
       tolerance of its real pixel's neighborhood.  Prints "frames F off O art A of T ms M gpu G" (O must be 0; A:
       blocks not a single color; M: the CPU's time a frame, the game's drawing and the hooks and the frame shown; G:
       until the GPU finished it too).

   upscaled_art_harness show <cw> <ch> <x> <y> <w> <h> <out.argb>
       A test pattern in the shadow shown with the DLLs' Direct3D code into a hidden window's back buffer (read
       back), compared with a CPU reference of the same two Catmull-Rom passes: prints "worst D over N of T". */
#define UA_SDL2 0
#define UA_HARNESS
#include <wchar.h>
static unsigned int *ua_decode(const wchar_t *path, int *w, int *h);
#include "upscaled_art.h"
#include <stdio.h>

#define CW 2560
#define CH 1494

/* ------------------------------------------------------------------------- SDL 1.2 stand-ins */

typedef struct fake_format {
    void *palette;
    unsigned char bits, bytes, rloss, gloss, bloss, aloss, rshift, gshift, bshift, ashift;
    unsigned int rmask, gmask, bmask, amask, colorkey;
    unsigned char alpha;
} fake_format;

typedef struct fake_surface {
    unsigned int flags;
    fake_format *format;
    int w, h;
    unsigned short pitch;
    void *pixels;
    int offset;
    void *hwdata;
    short cx, cy;
    unsigned short cw, ch;
    unsigned int unused, locked;
} fake_surface;

static fake_format argb_format = {NULL, 32, 4, 0, 0, 0, 0, 16, 8, 0, 24, 0xFF0000u, 0xFF00u, 0xFFu, 0xFF000000u, 0,
                                  255};
static fake_format xrgb_format = {NULL, 32, 4, 0, 0, 0, 8, 16, 8, 0, 0, 0xFF0000u, 0xFF00u, 0xFFu, 0, 0, 255};

static fake_surface *make_surface(int w, int h, int alpha) {
    fake_surface *s = (fake_surface *)calloc(1, sizeof *s);
    s->flags = alpha ? 0x00010000u : 0;
    s->format = alpha ? &argb_format : &xrgb_format;
    s->w = w;
    s->h = h;
    s->pitch = (unsigned short)(w * 4);
    s->pixels = calloc((size_t)w * h, 4);
    s->cw = (unsigned short)w;
    s->ch = (unsigned short)h;
    return s;
}

static int __cdecl fake_lock(void *s) {
    ++((fake_surface *)s)->locked;
    return 0;
}
static void __cdecl fake_unlock(void *s) { --((fake_surface *)s)->locked; }

/* The art "files": ua_decode (the worker thread) finds the picture in a table instead of a PNG on disk and makes its
   4x art then, as reading a file would: the 1x picture, each pixel 4x4, with a little noise (seeded per picture, so
   every read gives the same art). Only the 1x copy is kept, so a scenario can load any number of pictures. */
#define MAX_ART 4096
static struct {
    wchar_t path[1024];
    unsigned int *pixels;   /* the 1x picture */
    int w, h;               /* its size (the art is 4x) */
    unsigned int seed;
} art_files[MAX_ART];
static volatile LONG art_count;

static unsigned int *ua_decode(const wchar_t *path, int *w, int *h) {
    LONG i, n = art_count;
    for (i = 0; i < n; ++i) {
        if (wcscmp(art_files[i].path, path) == 0) {
            const unsigned int *p = art_files[i].pixels;
            int pw = art_files[i].w, ph = art_files[i].h, x, y, k, j;
            unsigned int state = art_files[i].seed;
            unsigned int *art = (unsigned int *)malloc((size_t)pw * ph * 16 * 4);
            if (art == NULL) return NULL;
            for (y = 0; y < ph * 4; ++y) {
                for (x = 0; x < pw * 4; ++x) {
                    unsigned int c = p[(size_t)(y / 4) * pw + x / 4];
                    int noise;
                    state = state * 1103515245u + 12345u;
                    noise = (int)((state >> 16) % 9) - 4;
                    for (k = 0; k < 24; k += 8) {
                        j = (int)((c >> k) & 0xFF) + noise;
                        j = j < 0 ? 0 : (j > 255 ? 255 : j);
                        c = (c & ~(0xFFu << k)) | ((unsigned int)j << k);
                    }
                    art[(size_t)y * pw * 4 + x] = c;
                }
            }
            *w = pw * 4;
            *h = ph * 4;
            return art;
        }
    }
    return NULL;
}

static void setup(void) {
    ua_fn.lock = fake_lock;
    ua_fn.unlock = fake_unlock;
    wcscpy_s(ua_dir, 1024, L"C:\\nowhere\\Upscaled Art\\");
}

/* ------------------------------------------------------------------------- check */

static unsigned int *read_file(const char *path, size_t count) {
    unsigned int *p = (unsigned int *)malloc(count * 4);
    FILE *f = NULL;
    if (p == NULL || fopen_s(&f, path, "rb") != 0 || f == NULL || fread(p, 4, count, f) != count) {
        printf("cannot read %s\n", path);
        exit(2);
    }
    fclose(f);
    return p;
}

static int run_check(const char *orig_path, const char *art_path, int w, int h) {
    unsigned int *orig = read_file(orig_path, (size_t)w * h), *art = read_file(art_path, (size_t)w * h * 16);
    int x, y, bad = 0, accepted;
    for (y = 0; y < h; ++y) {
        for (x = 0; x < w; ++x) {
            bad += !ua_block_fits_at(art + (size_t)y * 4 * 4 * w + (size_t)x * 4, 4 * w, 0, orig, w, h, x, y);
        }
    }
    accepted = ua_check_art(art, 4 * w, orig, w, h);
    printf("bad %d of %d accepted %d\n", bad, w * h, accepted);
    {   /* the checked art, beside the art file */
        char out[1024];
        FILE *f;
        snprintf(out, sizeof out, "%s.checked", art_path);
        f = fopen(out, "wb");
        if (f != NULL) {
            fwrite(art, 4, (size_t)w * h * 16, f);
            fclose(f);
        }
    }
    return 0;
}

/* ------------------------------------------------------------------------- scenario */

static unsigned int rng_state;
static unsigned int rnd(void) {
    rng_state = rng_state * 1664525u + 1013904223u;
    return rng_state >> 8;
}
static int rnd_in(int lo, int hi) { return lo + (int)(rnd() % (unsigned int)(hi - lo + 1)); }

static fake_surface *screen;
static HWND window;

/* A picture "loaded" by the game: a surface with its pixels, noted by ua_loaded, and art for it. */
static fake_surface *load_picture(int w, int h, int alpha, int with_art, int smooth) {
    static int n;
    char name[64];
    fake_surface *s = make_surface(w, h, alpha);
    unsigned int *p = (unsigned int *)s->pixels, base = rnd() | 0xFF000000u;
    int x, y;
    for (y = 0; y < h; ++y) {
        for (x = 0; x < w; ++x) {
            unsigned int c;
            if (smooth) {
                c = 0xFF000000u | ((unsigned int)((x * 255) / w) << 16) | ((unsigned int)((y * 255) / h) << 8) |
                    ((base >> (x / 9 + y / 7) % 8) & 0x7Fu);
            } else {
                c = (rnd() & 0x00FFFFFFu) | 0xFF000000u;
            }
            if (alpha) {
                int dx = 2 * x - w, dy = 2 * y - h, r = dx * dx * h * h + dy * dy * w * w, rr = w * w * h * h;
                unsigned int a = r < rr / 2 ? 255u : (r < rr ? (unsigned int)(255 - (r - rr / 2) * 255 / (rr / 2)) : 0u);
                c = (c & 0xFFFFFFu) | (a << 24);
            }
            p[(size_t)y * w + x] = c;
        }
    }
    sprintf_s(name, sizeof name, "pic%d.png", n++);
    ua_loaded(s, name);
    if (with_art && art_count < MAX_ART) {
        LONG at = art_count;
        unsigned int *copy = (unsigned int *)malloc((size_t)w * h * 4);
        if (copy == NULL) {
            printf("out of memory\n");
            exit(2);
        }
        memcpy(copy, p, (size_t)w * h * 4);
        ua_art_path(art_files[at].path, "", name);
        art_files[at].pixels = copy;
        art_files[at].w = w;
        art_files[at].h = h;
        art_files[at].seed = rnd();
        InterlockedIncrement(&art_count);
    }
    return s;
}

static unsigned int blend1(unsigned int d, unsigned int s, unsigned int a) {
    unsigned int out = 0;
    int c;
    for (c = 0; c < 24; c += 8) {
        out |= ((((s >> c) & 0xFFu) * a + ((d >> c) & 0xFFu) * (255 - a) + 127) / 255) << c;
    }
    return out | (d & 0xFF000000u);
}

/* The time spent in the DLLs' code (the hooks' calls and the frame shown), and in the GPU's phases. */
static LARGE_INTEGER dll_t0, freq;
static double dll_ms, show_ms, phase_ms[3];
static void dll_in(void) { QueryPerformanceCounter(&dll_t0); }
static void dll_out(void) {
    LARGE_INTEGER t;
    QueryPerformanceCounter(&t);
    dll_ms += 1000.0 * (double)(t.QuadPart - dll_t0.QuadPart) / (double)freq.QuadPart;
}

static void use_screen(void) {
    ua_screen = (const unsigned char *)screen->pixels;
    ua_screen_pitch = screen->pitch;
}

/* SDL 1.2's blit (the reference the "game" draws with), through the hooks as hook_blit does. */
static void game_blit(fake_surface *src, int sx, int sy, int w, int h, int dx, int dy) {
    int sr[4] = {sx, sy, w, h}, c[6], mirror, i, j;
    use_screen();
    dll_in();
    mirror = ua_clip_blit(src, sr, screen, dx, dy, c);
    if (mirror) ua_before(src, c);
    dll_out();
    if (!mirror) return;
    for (j = 0; j < c[3]; ++j) {
        for (i = 0; i < c[2]; ++i) {
            unsigned int s = ((unsigned int *)src->pixels)[(size_t)(c[1] + j) * src->w + c[0] + i];
            unsigned int *d = (unsigned int *)screen->pixels + (size_t)(c[5] + j) * UA_W + c[4] + i;
            *d = (src->flags & 0x10000u) ? blend1(*d, s, s >> 24) : (s | 0xFF000000u);
        }
    }
    dll_in();
    ua_after_blit(src, c);
    dll_out();
}

/* The games' scaled and faded blitter, nearest pixel (its own drawing), through the hooks as blit_ex does. */
static void game_ex(fake_surface *src, int x, int y, int sx1, int sy1, int sx2, int sy2, float scale, float alpha,
                    int centered) {
    int r[4], i, j, sw = sx2 - sx1, sh = sy2 - sy1;
    unsigned int ga = (unsigned int)(alpha * 255.0f + 0.5f);
    use_screen();
    dll_in();
    if (!ua_ex_rect(x, y, sw, sh, scale, centered, r)) {
        dll_out();
        return;
    }
    ua_sync(r[0] - 1, r[1] - 1, r[2] + 2, r[3] + 2);
    dll_out();
    for (j = 0; j < r[3]; ++j) {
        for (i = 0; i < r[2]; ++i) {
            int X = r[0] + i, Y = r[1] + j;
            unsigned int s, a;
            if (X < 0 || Y < 0 || X >= UA_W || Y >= UA_H) continue;
            s = ((unsigned int *)src->pixels)[(size_t)(sy1 + j * sh / r[3]) * src->w + sx1 + i * sw / r[2]];
            a = (src->flags & 0x10000u) ? ((s >> 24) * ga + 127) >> 8 : ga;
            ((unsigned int *)screen->pixels)[(size_t)Y * UA_W + X] =
                blend1(((unsigned int *)screen->pixels)[(size_t)Y * UA_W + X], s, a);
        }
    }
    dll_in();
    ua_after_ex(src, sx1, sy1, sw, sh, r, alpha);
    dll_out();
}

/* A game's mirrored and tinted blitter (VV/VF-style: the color multiplied by a tint), unscaled, through ua_drew. */
static void game_drew(fake_surface *src, int x, int y, int sx1, int sy1, int sw, int sh, float alpha, unsigned int tint,
                      unsigned int flags) {
    int i, j, c;
    unsigned int ga = (unsigned int)(alpha * 255.0f + 0.5f);
    use_screen();
    dll_in();
    ua_sync(x, y, sw, sh);
    dll_out();
    for (j = 0; j < sh; ++j) {
        for (i = 0; i < sw; ++i) {
            int X = x + i, Y = y + j;
            int u = (flags & UA_DREW_FLIP_X) ? sw - 1 - i : i, v = (flags & UA_DREW_FLIP_Y) ? sh - 1 - j : j;
            unsigned int s, a, out = 0;
            if (X < 0 || Y < 0 || X >= UA_W || Y >= UA_H) continue;
            s = ((unsigned int *)src->pixels)[(size_t)(sy1 + v) * src->w + sx1 + u];
            for (c = 0; c < 24; c += 8) out |= ((((s >> c) & 0xFFu) * ((tint >> c) & 0xFFu) + 127u) / 255u) << c;
            s = (s & 0xFF000000u) | out;
            a = (src->flags & 0x10000u) ? ((s >> 24) * ga + 127) >> 8 : ga;
            ((unsigned int *)screen->pixels)[(size_t)Y * UA_W + X] =
                blend1(((unsigned int *)screen->pixels)[(size_t)Y * UA_W + X], s, a);
        }
    }
    dll_in();
    ua_drew(src, sx1, sy1, sw, sh, x, y, sw, sh, alpha, tint, UA_DREW_BLEND | flags, 0);
    dll_out();
}

/* The frame shown as the DLLs show it. */static int show_frame(void) {
    int x, y, w, h, ok;
    use_screen();
    dll_in();
    ua_fit(CW, CH, 0, 1, &x, &y, &w, &h);
    {
        double before = dll_ms;
        ok = ua_show(window, CW, CH, x, y, w, h, 1);
        dll_out();
        show_ms += dll_ms - before;
    }
    return ok;
}

/* Until the worker has done every picture handed to it. */
static void wait_for_art(void) {
    for (;;) {
        int n;
        if (ua_worker_state != 1) return;
        EnterCriticalSection(&ua_jobs_lock);
        n = ua_jobs;
        LeaveCriticalSection(&ua_jobs_lock);
        if (n == 0) return;
        Sleep(2);
    }
}

/* Until the GPU has done everything asked of it. */
static void wait_for_gpu(void) {
    static IDirect3DQuery9 *query;
    if (query == NULL &&
        FAILED(IDirect3DDevice9_CreateQuery((IDirect3DDevice9 *)ua_dev, D3DQUERYTYPE_EVENT, &query))) {
        return;
    }
    IDirect3DQuery9_Issue(query, D3DISSUE_END);
    while (IDirect3DQuery9_GetData(query, NULL, 0, D3DGETDATA_FLUSH) == S_FALSE) {
    }
}

/* The shadow read back (3200x2400). */
static const unsigned int *read_shadow(void) {
    static IDirect3DSurface9 *copy;
    static unsigned int *pixels;
    D3DLOCKED_RECT locked;
    int y;
    if (pixels == NULL) pixels = (unsigned int *)malloc((size_t)UA_SW * UA_SH * 4);
    if (copy == NULL && FAILED(IDirect3DDevice9_CreateOffscreenPlainSurface((IDirect3DDevice9 *)ua_dev, UA_SW, UA_SH,
                                                                            D3DFMT_X8R8G8B8, D3DPOOL_SYSTEMMEM, &copy,
                                                                            NULL))) {
        return NULL;
    }
    if (pixels == NULL || FAILED(IDirect3DDevice9_GetRenderTargetData((IDirect3DDevice9 *)ua_dev, ua_S.surf, copy)) ||
        FAILED(IDirect3DSurface9_LockRect(copy, &locked, NULL, D3DLOCK_READONLY))) {
        return NULL;
    }
    for (y = 0; y < UA_SH; ++y) {
        memcpy(pixels + (size_t)y * UA_SW, (const unsigned char *)locked.pBits + (size_t)y * locked.Pitch, UA_SW * 4);
    }
    IDirect3DSurface9_UnlockRect(copy);
    return pixels;
}

/* Does the block of screen pixel (x, y) fit it: its average within UA_TOL of the pixel's 3x3 neighborhood, channel
   by channel (the shadow and the screen are opaque)? */
static int block_fits(const unsigned int *shadow, int x, int y) {
    const unsigned int *block = shadow + (size_t)y * UA_K * UA_SW + (size_t)x * UA_K;
    const unsigned int *px = (const unsigned int *)screen->pixels;
    int sum[3] = {0, 0, 0}, lo[3] = {255, 255, 255}, hi[3] = {0, 0, 0}, i, j, k;
    for (j = 0; j < UA_K; ++j, block += UA_SW) {
        for (i = 0; i < UA_K; ++i) {
            sum[0] += (int)((block[i] >> 16) & 0xFFu);
            sum[1] += (int)((block[i] >> 8) & 0xFFu);
            sum[2] += (int)(block[i] & 0xFFu);
        }
    }
    for (j = y - 1; j <= y + 1; ++j) {
        if (j < 0 || j >= UA_H) continue;
        for (i = x - 1; i <= x + 1; ++i) {
            unsigned int p;
            if (i < 0 || i >= UA_W) continue;
            p = px[(size_t)j * UA_W + i];
            for (k = 0; k < 3; ++k) {
                int c = (int)((p >> (16 - 8 * k)) & 0xFFu);
                if (c < lo[k]) lo[k] = c;
                if (c > hi[k]) hi[k] = c;
            }
        }
    }
    for (k = 0; k < 3; ++k) {
        int avg = (sum[k] + UA_K * UA_K / 2) / (UA_K * UA_K);
        if (avg < lo[k] - UA_TOL || avg > hi[k] + UA_TOL) return 0;
    }
    return 1;
}

/* One frame of the made-up game. */
static void game_frame(fake_surface *background, fake_surface *cover, fake_surface **sprites, fake_surface **plain,
                       int f, int frames, int kind) {
    int k, x, y;
    if (kind == 2) background = load_picture(UA_W, UA_H, 0, 1, 1);   /* a new screen, its art not ready yet */
    game_blit(background, 0, 0, UA_W, UA_H, 0, 0);
    for (k = 0; k < (kind == 3 ? 8 : 40); ++k) {
        int which = kind == 3 ? 0 : rnd_in(0, 9);
        fake_surface *s = which < 7 ? sprites[rnd_in(0, 11)] : plain[rnd_in(0, 2)];
        int sx = rnd_in(0, s->w - 1), sy = rnd_in(0, s->h - 1), w = rnd_in(1, s->w - sx), h = rnd_in(1, s->h - sy);
        if (rnd_in(0, 2) == 0) {
            sx = sy = 0;
            w = s->w;
            h = s->h;
        }
        if (rnd_in(0, 2) == 0) {
            game_blit(s, sx, sy, w, h, rnd_in(-60, UA_W), rnd_in(-60, UA_H));
        } else if (kind != 3 && rnd_in(0, 3) == 0) {   /* mirrored and tinted (ua_drew) */
            unsigned int tint = rnd_in(0, 1) ? 0xFFFFFFu : (rnd() & 0xFFFFFFu) | 0x404040u;
            game_drew(s, rnd_in(-60, UA_W), rnd_in(-60, UA_H), sx, sy, w, h,
                      rnd_in(0, 2) == 0 ? 1.0f : (float)rnd_in(5, 100) / 100.0f, tint,
                      (rnd_in(0, 1) ? UA_DREW_FLIP_X : 0u) | (rnd_in(0, 1) ? UA_DREW_FLIP_Y : 0u));
        } else {
            float scale = rnd_in(0, 3) == 0 ? 1.0f : 0.4f + (float)rnd_in(0, 160) / 100.0f;
            float alpha = rnd_in(0, 2) == 0 ? 1.0f : (float)rnd_in(5, 100) / 100.0f;
            game_ex(s, rnd_in(-60, UA_W), rnd_in(-60, UA_H), sx, sy, sx + w, sy + h, scale, alpha, rnd_in(0, 1));
        }
    }
    if (kind != 3) {   /* drawing the hooks never see: a fill, some "text" pixels */
        int fx = rnd_in(0, UA_W - 50), fy = rnd_in(0, UA_H - 30), fw = rnd_in(1, 50), fh = rnd_in(1, 30);
        unsigned int color = rnd() | 0xFF000000u;
        for (y = fy; y < fy + fh; ++y) {
            for (x = fx; x < fx + fw; ++x) ((unsigned int *)screen->pixels)[(size_t)y * UA_W + x] = color;
        }
        for (k = 0; k < 300; ++k) {
            ((unsigned int *)screen->pixels)[(size_t)rnd_in(0, UA_H - 1) * UA_W + rnd_in(0, UA_W - 1)] =
                rnd() | 0xFF000000u;
        }
    }
    if (kind == 1) {   /* a whole-screen fade */
        game_ex(cover, 0, 0, 0, 0, UA_W, UA_H, 1.0f, 0.05f + 0.9f * (float)f / (float)(frames > 1 ? frames - 1 : 1),
                0);
    }
    if (f % 2 == 1) {   /* a picture changed by the game after it was loaded */
        fake_surface *s = sprites[rnd_in(0, 9)];
        for (k = 0; k < 20; ++k) {
            ((unsigned int *)s->pixels)[(size_t)rnd_in(0, s->h - 1) * s->w + rnd_in(0, s->w - 1)] =
                rnd() | 0xFF000000u;
        }
    }
}

static int run_scenario(unsigned int seed, int frames, int kind) {
    fake_surface *background, *cover, *sprites[12], *plain[3];
    int f, k, off = 0, art_blocks = 0, total = 0, x, y;
    LARGE_INTEGER t0, t1, t2;
    double ms = 0, gpu_ms = 0;
    rng_state = seed;
    window = CreateWindowExW(0, L"STATIC", L"upscaled art harness", WS_POPUP, 0, 0, CW, CH, NULL, NULL, NULL, NULL);
    if (window == NULL) return 2;
    screen = make_surface(UA_W, UA_H, 0);
    background = load_picture(UA_W, UA_H, 0, 1, 1);
    cover = load_picture(UA_W, UA_H, 0, 1, 1);
    for (k = 0; k < 12; ++k) sprites[k] = load_picture(rnd_in(8, 140), rnd_in(8, 110), 1, k < 10, 1);
    for (k = 0; k < 3; ++k) plain[k] = load_picture(rnd_in(4, 60), rnd_in(4, 40), k == 0, 0, 0);
    use_screen();
    if (!ua_start() || !show_frame()) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    /* a first frame: each picture handed to the worker; its art ready for the frames measured */
    game_frame(background, cover, sprites, plain, 0, frames, kind == 2 ? 0 : kind);
    if (kind == 1) game_ex(cover, 0, 0, 0, 0, UA_W, UA_H, 1.0f, 0.5f, 0);
    if (!show_frame()) return 4;
    wait_for_art();
    dll_ms = show_ms = 0;
    for (f = 0; f < frames; ++f) {
        const unsigned int *shadow;
        wait_for_gpu();
        QueryPerformanceCounter(&t0);
        game_frame(background, cover, sprites, plain, f, frames, kind);
        if (!show_frame()) {
            printf("the frame failed\n");
            return 4;
        }
        QueryPerformanceCounter(&t1);
        wait_for_gpu();
        QueryPerformanceCounter(&t2);
        ms += 1000.0 * (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
        gpu_ms += 1000.0 * (double)(t2.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
        /* every block within the tolerance of its pixel's neighborhood */
        shadow = read_shadow();
        if (shadow == NULL) {
            printf("no read back\n");
            return 4;
        }
        for (y = 0; y < UA_H; ++y) {
            for (x = 0; x < UA_W; ++x) {
                const unsigned int *block = shadow + (size_t)y * 4 * UA_SW + (size_t)x * 4;
                unsigned int first = block[0];
                int i, j, uniform = 1;
                off += !block_fits(shadow, x, y);
                for (j = 0; j < 4; ++j) {
                    for (i = 0; i < 4; ++i) uniform &= block[(size_t)j * UA_SW + i] == first;
                }
                art_blocks += !uniform;
                ++total;
            }
        }
    }
    printf("frames %d off %d art %d of %d ms %.2f gpu %.2f dll %.2f show %.2f\n", frames, off, art_blocks, total,
           ms / frames, gpu_ms / frames, dll_ms / frames, show_ms / frames);
    {   /* the GPU's phases, one frame at a time: the frame's passes, the fit, the present */
        int x0, y0, w0, h0;
        LARGE_INTEGER a, b;
        ua_fit(CW, CH, 0, 1, &x0, &y0, &w0, &h0);
        for (f = 0; f < 10; ++f) {
            game_frame(background, cover, sprites, plain, f, frames, kind == 2 ? 0 : kind);
            use_screen();
            wait_for_gpu();
            QueryPerformanceCounter(&a);
            if (getenv("UA_PASSES") != NULL) {   /* (each pass timed on its own) */
                static RECT r[UA_MAX_CELLS];
                static double pass[6];
                LARGE_INTEGER p0, p1;
                int n, t, i;
                IDirect3DDevice9 *dev = (IDirect3DDevice9 *)ua_dev;
                QueryPerformanceCounter(&p0);
                ua_collect();
                ua_scan();
                QueryPerformanceCounter(&p1);
                pass[5] += 1000.0 * (double)(p1.QuadPart - p0.QuadPart) / (double)freq.QuadPart;
                for (t = 0; t < UA_TX * UA_TY; ++t) {   /* (as ua_frame, art arriving aside) */
                    ua_t_dirty[t] = ua_t_up[t];
                    ua_t_up[t] |= ua_t_redone[t];
                }
#define PASS(k, code) QueryPerformanceCounter(&p0); code; if (getenv("UA_CPU") == NULL) wait_for_gpu(); QueryPerformanceCounter(&p1); \
    pass[k] += 1000.0 * (double)(p1.QuadPart - p0.QuadPart) / (double)freq.QuadPart;
                PASS(0, ua_upload_screen())
                IDirect3DDevice9_BeginScene(dev);
                ua_states();
                PASS(1, if (ua_ndraws > 0) ua_replay())
                n = ua_rects(ua_c_smooth, UA_CX, UA_CY, UA_CS, 0, r);
                PASS(2, if (n > 0) ua_smooth_screen(r, n))
                n = ua_rects(ua_t_dirty, UA_TX, UA_TY, UA_TS, 1, r);
                PASS(3, if (n > 0) ua_check_blocks(r, n))
                IDirect3DDevice9_EndScene(dev);
                PASS(4, for (i = 0; i < n; ++i) { RECT s; s.left = r[i].left * 4; s.top = r[i].top * 4;
                    s.right = r[i].right * 4; s.bottom = r[i].bottom * 4;
                    IDirect3DDevice9_StretchRect(dev, ua_S2.surf, &s, ua_S.surf, &s, D3DTEXF_NONE); })
                ua_drop_draws();
                memset(ua_t_redo, 0, sizeof ua_t_redo);
                memset(ua_t_up, 0, sizeof ua_t_up);
                memset(ua_c_smooth, 0, sizeof ua_c_smooth);
                memset(ua_t_dirty, 0, sizeof ua_t_dirty);
                if (f == 9) printf("passes scan %.2f upload %.2f draws %.2f smooth %.2f check %.2f copy %.2f\n", pass[5] / 10, pass[0] / 10,
                                   pass[1] / 10, pass[2] / 10, pass[3] / 10, pass[4] / 10);
            } else {
                ua_frame();
            }
            if (getenv("UA_CPU") == NULL) wait_for_gpu();
            QueryPerformanceCounter(&b);
            phase_ms[0] += 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)freq.QuadPart;
            a = b;
            ua_render(x0, y0, w0, h0);
            if (getenv("UA_CPU") == NULL) wait_for_gpu();
            QueryPerformanceCounter(&b);
            phase_ms[1] += 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)freq.QuadPart;
            a = b;
            IDirect3DDevice9Ex_PresentEx(ua_dev, NULL, NULL, NULL, NULL, 0);
            if (getenv("UA_CPU") == NULL) wait_for_gpu();
            QueryPerformanceCounter(&b);
            phase_ms[2] += 1000.0 * (double)(b.QuadPart - a.QuadPart) / (double)freq.QuadPart;
        }
        printf("phases frame %.2f fit %.2f present %.2f\n", phase_ms[0] / 10, phase_ms[1] / 10, phase_ms[2] / 10);
    }
    {
        IDirect3DSurface9 *copy = NULL;
        D3DLOCKED_RECT locked;
        unsigned int *a = (unsigned int *)malloc((size_t)CW * CH * 4);
        int x0, y0, w0, h0, pass, worst = 0, c;
        ua_fit(CW, CH, 0, 1, &x0, &y0, &w0, &h0);
        IDirect3DDevice9_CreateOffscreenPlainSurface((IDirect3DDevice9 *)ua_dev, CW, CH, D3DFMT_X8R8G8B8,
                                                     D3DPOOL_SYSTEMMEM, &copy, NULL);
        for (pass = 0; pass < 2 && copy != NULL && a != NULL; ++pass) {
            if (pass == 1) {
                ua_fit_whole = 1;
                ua_render(x0, y0, w0, h0);
            }
            IDirect3DDevice9_GetRenderTargetData((IDirect3DDevice9 *)ua_dev, ua_W.surf, copy);
            IDirect3DSurface9_LockRect(copy, &locked, NULL, D3DLOCK_READONLY);
            for (y = 0; y < CH; ++y) {
                const unsigned int *row = (const unsigned int *)((const unsigned char *)locked.pBits + (size_t)y * locked.Pitch);
                for (x = 0; x < CW; ++x) {
                    if (pass == 0) {
                        a[(size_t)y * CW + x] = row[x];
                    } else {
                        for (c = 0; c < 24; c += 8) {
                            int d = abs((int)((row[x] >> c) & 0xFF) - (int)((a[(size_t)y * CW + x] >> c) & 0xFF));
                            if (d > worst) worst = d;
                        }
                    }
                }
            }
            IDirect3DSurface9_UnlockRect(copy);
        }
        printf("fit %d\n", worst);
        if (copy != NULL) IDirect3DSurface9_Release(copy);
        free(a);
    }
    ua_free_device();
    DestroyWindow(window);
    return 0;
}

/* ------------------------------------------------------------------------- static */

/* A screen that stays the same (the same draws each frame: a background, sprites with art copied, blended, mirrored
   and scaled, a picture with no art, "text" pixels the hooks never see; `night`: a whole-screen tinting fill over it
   all), and from the middle on a popup (a new picture with art, drawn each frame).  Nothing on the screen changes but
   the popup's arrival, so nothing should be made again but where it appears (and once more where its art arrives).
   Prints per-frame averages before, as and after the popup appears: the DLL's CPU time, the time until the GPU is
   done, and the window pixels made again (the fit's area), and the blocks off at the end (must be 0). */
static double fit_area(void) {
    double a = 0;
    int i;
    for (i = 0; i < ua_fit_n; ++i) {
        a += (double)(ua_fit_r[i].right - ua_fit_r[i].left) * (ua_fit_r[i].bottom - ua_fit_r[i].top);
    }
    return a * 16.0;   /* (4x pixels) */
}

static int run_static(int night, int frames) {
    fake_surface *background, *sprites[4], *plain, *popup = NULL;
    double cpu[3] = {0, 0, 0}, gpu[3] = {0, 0, 0}, area[3] = {0, 0, 0};
    int count[3] = {0, 0, 0}, busy[3] = {0, 0, 0}, f, k, x, y, off = 0, at = frames / 2;
    LARGE_INTEGER t0, t1;
    const unsigned int *shadow;
    rng_state = 11;
    window = CreateWindowExW(0, L"STATIC", L"upscaled art harness", WS_POPUP, 0, 0, CW, CH, NULL, NULL, NULL, NULL);
    if (window == NULL) return 2;
    screen = make_surface(UA_W, UA_H, 0);
    background = load_picture(UA_W, UA_H, 0, 1, 1);
    for (k = 0; k < 4; ++k) sprites[k] = load_picture(60 + 10 * k, 50 + 8 * k, 1, 1, 1);
    plain = load_picture(50, 30, 0, 0, 0);
    use_screen();
    if (!ua_start() || !show_frame()) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    for (f = -3; f < frames; ++f) {
        int x0, y0, w0, h0, phase = f < at ? 0 : (f < at + 3 ? 1 : 2);
        if (f == at) popup = load_picture(300, 200, 0, 1, 1);
        dll_ms = 0;
        wait_for_gpu();
        game_blit(background, 0, 0, UA_W, UA_H, 0, 0);
        game_blit(sprites[0], 0, 0, sprites[0]->w, sprites[0]->h, 40, 50);
        game_blit(sprites[1], 0, 0, sprites[1]->w, sprites[1]->h, 500, 380);
        game_drew(sprites[2], 620, 90, 0, 0, sprites[2]->w, sprites[2]->h, 0.7f, 0xFFFFFFu, UA_DREW_FLIP_X);
        game_ex(sprites[3], 150, 300, 0, 0, sprites[3]->w, sprites[3]->h, 1.5f, 1.0f, 0);
        game_blit(plain, 0, 0, plain->w, plain->h, 700, 540);
        if (popup != NULL) game_blit(popup, 0, 0, popup->w, popup->h, 250, 200);
        {
            unsigned int state = 99;
            for (k = 0; k < 300; ++k) {
                state = state * 1103515245u + 12345u;
                ((unsigned int *)screen->pixels)[(size_t)((state >> 8) % UA_H) * UA_W + (state >> 4) % UA_W] =
                    state | 0xFF000000u;
            }
        }
        if (night) {   /* the game's tinting fill over the whole screen (as the Fish fill hook mirrors it) */
            dll_in();
            ua_sync(0, 0, UA_W, UA_H);
            dll_out();
            for (k = 0; k < UA_W * UA_H; ++k) {
                unsigned int *px = (unsigned int *)screen->pixels + k;
                *px = blend1(*px, 0xFF102040u, 0x50);
            }
            dll_in();
            ua_filled(0, 0, UA_W, UA_H, 0x50102040u, 1);
            dll_out();
        }
        /* the frame shown as ua_show shows it (split, to see the area made again) */
        use_screen();
        QueryPerformanceCounter(&t0);
        dll_in();
        ua_fit(CW, CH, 0, 1, &x0, &y0, &w0, &h0);
        if (!ua_ready(window, CW, CH) || !ua_frame()) return 4;
        dll_out();
        if (f >= 0) {
            area[phase] += fit_area();
            busy[phase] += ua_fit_n > 0;
        }
        dll_in();
        if (!ua_present(x0, y0, w0, h0, 1)) return 4;
        dll_out();
        wait_for_gpu();
        QueryPerformanceCounter(&t1);
        if (f >= 0) {
            cpu[phase] += dll_ms;
            gpu[phase] += 1000.0 * (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
            ++count[phase];
        }
        if (f < 0 || f == at) wait_for_art();   /* (the art ready for the frames after) */
    }
    shadow = read_shadow();
    if (shadow == NULL) return 4;
    for (y = 0; y < UA_H; ++y) {
        for (x = 0; x < UA_W; ++x) off += !block_fits(shadow, x, y);
    }
    for (k = 0; k < 3; ++k) {
        printf("%s %s: dll %.3f ms shown+gpu %.3f ms made again %.0f px, in %d of %d frames\n",
               night ? "night" : "static", k == 0 ? "still" : (k == 1 ? "popup" : "after"),
               cpu[k] / (count[k] ? count[k] : 1), gpu[k] / (count[k] ? count[k] : 1),
               area[k] / (count[k] ? count[k] : 1), busy[k], count[k]);
    }
    printf("static off %d\n", off);
    ua_free_device();
    DestroyWindow(window);
    return 0;
}

/* ------------------------------------------------------------------------- mirrored */

/* One picture of random pixels drawn mirrored (`flags`: UA_DREW_FLIP_X / _Y) through ua_drew once its art is ready:
   each shadow pixel it covers must be the art's pixel read the mirrored way (the never-wrong passes would hide a
   mirroring mistake by remaking the blocks from the screen, so this looks at the art itself). */
static int run_mirrored(unsigned int flags) {
    const int X0 = 100, Y0 = 80, W = 64, H = 48;
    fake_surface *sprite;
    const unsigned int *shadow;
    unsigned int *art;
    int aw = 0, ah = 0, i, j, f, bad = 0;
    window = CreateWindowExW(0, L"STATIC", L"upscaled art harness", WS_POPUP, 0, 0, CW, CH, NULL, NULL, NULL, NULL);
    if (window == NULL) return 2;
    screen = make_surface(UA_W, UA_H, 0);
    sprite = load_picture(W, H, 0, 1, 0);
    use_screen();
    if (!ua_start() || !show_frame()) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    for (f = 0; f < 3; ++f) {   /* the first draw hands the picture to the worker; then drawn from its art */
        game_drew(sprite, X0, Y0, 0, 0, W, H, 1.0f, 0xFFFFFFu, flags);
        if (!show_frame()) return 4;
        wait_for_art();
        wait_for_gpu();
    }
    shadow = read_shadow();
    art = ua_decode(art_files[0].path, &aw, &ah);
    if (shadow == NULL || art == NULL || aw != W * UA_K || ah != H * UA_K) {
        printf("no read back\n");
        return 4;
    }
    for (j = 0; j < ah; ++j) {
        for (i = 0; i < aw; ++i) {
            int u = (flags & UA_DREW_FLIP_X) ? aw - 1 - i : i, v = (flags & UA_DREW_FLIP_Y) ? ah - 1 - j : j, c;
            unsigned int s = shadow[(size_t)(UA_K * Y0 + j) * UA_SW + UA_K * X0 + i], a = art[(size_t)v * aw + u];
            for (c = 0; c < 24; c += 8) {
                int d = (int)((s >> c) & 0xFFu) - (int)((a >> c) & 0xFFu);
                if (d > 2 || d < -2) {
                    ++bad;
                    break;
                }
            }
        }
    }
    free(art);
    printf("mirrored %u: %d of %d pixels off the art\n", flags, bad, aw * ah);
    return 0;
}

/* A picture drawn, then a blended fill over the whole screen (night, haze) through ua_filled: each shadow pixel over
   the picture must be its art blended with the fill's color (so the art stays upscaled under the tint). */
static int run_filled(unsigned int argb) {
    const int X0 = 100, Y0 = 80, W = 64, H = 48;
    fake_surface *sprite;
    const unsigned int *shadow;
    unsigned int *art, a = argb >> 24;
    int aw = 0, ah = 0, i, j, f, c, bad = 0;
    window = CreateWindowExW(0, L"STATIC", L"upscaled art harness", WS_POPUP, 0, 0, CW, CH, NULL, NULL, NULL, NULL);
    if (window == NULL) return 2;
    screen = make_surface(UA_W, UA_H, 0);
    sprite = load_picture(W, H, 0, 1, 0);
    use_screen();
    if (!ua_start() || !show_frame()) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    for (f = 0; f < 3; ++f) {
        game_drew(sprite, X0, Y0, 0, 0, W, H, 1.0f, 0xFFFFFFu, 0);
        dll_in();
        ua_sync(0, 0, UA_W, UA_H);
        dll_out();
        for (j = 0; j < UA_H; ++j) {   /* the game's fill: the color over what was there */
            for (i = 0; i < UA_W; ++i) {
                unsigned int *px = (unsigned int *)screen->pixels + (size_t)j * UA_W + i;
                *px = blend1(*px, argb | 0xFF000000u, a);
            }
        }
        dll_in();
        ua_filled(0, 0, UA_W, UA_H, argb, 1);
        dll_out();
        if (!show_frame()) return 4;
        wait_for_art();
        wait_for_gpu();
    }
    shadow = read_shadow();
    art = ua_decode(art_files[0].path, &aw, &ah);
    if (shadow == NULL || art == NULL) {
        printf("no read back\n");
        return 4;
    }
    for (j = 0; j < ah; ++j) {
        for (i = 0; i < aw; ++i) {
            unsigned int s = shadow[(size_t)(UA_K * Y0 + j) * UA_SW + UA_K * X0 + i], e = art[(size_t)j * aw + i];
            for (c = 0; c < 24; c += 8) {
                int want = (int)((((e >> c) & 0xFFu) * (255u - a) + ((argb >> c) & 0xFFu) * a + 127u) / 255u);
                int d = (int)((s >> c) & 0xFFu) - want;
                if (d > 3 || d < -3) {
                    ++bad;
                    break;
                }
            }
        }
    }
    free(art);
    printf("filled %08x: %d of %d pixels off the art under the fill\n", argb, bad, aw * ah);
    return 0;
}

/* Skin tones (kit v8): a sheet's 4x art toned with a mask and tone table (ua_tone_pixels) must be accepted against
   the game's toned 1x picture -- whole, and a part of it (VF's toned copies) -- and refused against the untoned one. */
static unsigned int tone_of(unsigned int c, unsigned int m, const unsigned int *lut, int cell) {
    int lum = (int)((77u * ((c >> 16) & 0xFFu) + 150u * ((c >> 8) & 0xFFu) + 29u * (c & 0xFFu)) >> 8), k;
    unsigned int t = lut[(size_t)cell * 256 + lum], r = 0;
    for (k = 0; k < 24; k += 8) {
        int v = (int)((c >> k) & 0xFFu), w = (int)((t >> k) & 0xFFu);
        r |= (unsigned int)(v + ((w - v) * (int)m + (w >= v ? 127 : -127)) / 255) << k;
    }
    return (c & 0xFF000000u) | r;
}

static int run_toned(void) {
    const int SW_ = 64, SH_ = 48, SCW = 16, SCH = 16, SCOLS = SW_ / SCW, SCELLS = (SW_ / SCW) * (SH_ / SCH);
    unsigned int *mask, *lut, *toned1, *plain1, *art, *out, *part1, *part4;
    int aw = 0, ah = 0, x, y, l, c, whole, wrong, part;
    rng_state = 7;
    load_picture(SW_, SH_, 0, 1, 1);
    plain1 = art_files[0].pixels;
    art = ua_decode(art_files[0].path, &aw, &ah);
    mask = (unsigned int *)malloc((size_t)SW_ * SH_ * 4);
    lut = (unsigned int *)malloc((size_t)SCELLS * 256 * 4);
    toned1 = (unsigned int *)malloc((size_t)SW_ * SH_ * 4);
    out = (unsigned int *)malloc((size_t)SW_ * SH_ * 16 * 4);
    part1 = (unsigned int *)malloc((size_t)32 * 16 * 4);
    part4 = (unsigned int *)malloc((size_t)32 * 16 * 16 * 4);
    if (art == NULL || !mask || !lut || !toned1 || !out || !part1 || !part4) return 2;
    for (y = 0; y < SH_; ++y) {   /* skin: the left half, a soft edge at x 30..33 */
        for (x = 0; x < SW_; ++x) {
            unsigned int m = x < 30 ? 255u : x < 34 ? (unsigned int)(255 - (x - 29) * 51) : 0u;
            mask[(size_t)y * SW_ + x] = m * 0x01010101u;
        }
    }
    for (c = 0; c < SCELLS; ++c) {   /* each cell its own tone curve */
        for (l = 0; l < 256; ++l) {
            unsigned int r = (unsigned int)(l * (6 + c % 3) / 10 + 40), g = (unsigned int)(l * 5 / 10 + 20 + c),
                         b = (unsigned int)(l * 3 / 10 + 10);
            lut[(size_t)c * 256 + l] = (r > 255 ? 255 : r) << 16 | g << 8 | b;
        }
    }
    for (y = 0; y < SH_; ++y) {   /* the game's toned picture (each 1x pixel toned) */
        for (x = 0; x < SW_; ++x) {
            toned1[(size_t)y * SW_ + x] = tone_of(plain1[(size_t)y * SW_ + x], mask[(size_t)y * SW_ + x] & 0xFFu, lut,
                                                x / SCW + (y / SCH) * SCOLS);
        }
    }
    ua_tone_pixels(art, aw, ah, mask, lut, SCELLS, SCW, SCH, 0, 0, aw, ah, out);
    whole = ua_check_art(out, aw, toned1, SW_, SH_);
    ua_tone_pixels(art, aw, ah, mask, lut, SCELLS, SCW, SCH, 0, 0, aw, ah, out);
    wrong = ua_check_art(out, aw, plain1, SW_, SH_);
    for (y = 0; y < 16; ++y) {   /* a part: (16, 16), 32 x 16 */
        for (x = 0; x < 32; ++x) part1[(size_t)y * 32 + x] = toned1[(size_t)(16 + y) * SW_ + 16 + x];
    }
    ua_tone_pixels(art, aw, ah, mask, lut, SCELLS, SCW, SCH, 16, 16, 32 * 4, 16 * 4, part4);
    part = ua_check_art(part4, 32 * 4, part1, 32, 16);
    printf("toned: whole %d part %d untoned %d\n", whole, part, wrong);
    return 0;
}

/* ------------------------------------------------------------------------- show */

static double cr(double x) {
    x = fabs(x);
    if (x < 1.0) return (1.5 * x - 2.5) * x * x + 1.0;
    if (x < 2.0) return ((-0.5 * x + 2.5) * x - 4.0) * x + 2.0;
    return 0.0;
}

/* One axis of the CPU reference: in[n_in] -> out at window coordinate `at` (pixel center), as the shader. */
static double axis(const double *in, int n_in, int stride, double at, const float c[4], const float k[4]) {
    double local = at - c[0], center, first, sum = 0, total = 0;
    int i;
    if (local < 0.0 || local > c[1]) return -1.0;
    center = local * n_in / c[1] - 0.5;
    first = floor(center - k[1]) + 1.0;
    for (i = 0; i < (int)k[2]; ++i) {
        double t = first + i, w = cr((t - center) * k[0]);
        int tc = (int)(t < 0 ? 0 : (t > n_in - 1 ? n_in - 1 : t));
        sum += w * in[(size_t)tc * stride];
        total += w;
    }
    return sum / total;
}

static int run_show(int cw, int ch, int px, int py, int pw, int ph, const char *out_path) {
    HWND hwnd;
    IDirect3DSurface9 *back = NULL, *copy = NULL, *up = NULL;
    D3DLOCKED_RECT locked;
    unsigned int *gpu = (unsigned int *)malloc((size_t)cw * ch * 4);
    unsigned int *pattern = (unsigned int *)malloc((size_t)UA_SW * UA_SH * 4);
    double *plane = (double *)malloc((size_t)UA_SW * UA_SH * sizeof(double)), *rows;
    float cx[8], cy[8];
    int x, y, ch_i, worst = 0;
    long long over = 0;
    FILE *f = NULL;
    rows = (double *)malloc((size_t)cw * UA_SH * sizeof(double));
    if (gpu == NULL || plane == NULL || pattern == NULL || rows == NULL) return 2;
    for (y = 0; y < UA_SH; ++y) {
        for (x = 0; x < UA_SW; ++x) {
            unsigned int r = (unsigned int)((x / 37 + y / 53) % 2 ? 230 : 20);
            unsigned int g = (unsigned int)(x * 255 / UA_SW), b = (unsigned int)((x ^ y) & 0xFF);
            if ((x - UA_SW / 2) * (x - UA_SW / 2) + (y - UA_SH / 2) * (y - UA_SH / 2) < 400 * 400) r = g = b = (x % 4 == 0) ? 255 : 0;
            pattern[(size_t)y * UA_SW + x] = (r << 16) | (g << 8) | b;
        }
    }
    hwnd = CreateWindowExW(0, L"STATIC", L"upscaled art harness", WS_POPUP, 0, 0, cw, ch, NULL, NULL, NULL, NULL);
    if (hwnd == NULL) return 2;
    if (!ua_ready(hwnd, cw, ch) ||
        FAILED(IDirect3DDevice9_CreateOffscreenPlainSurface((IDirect3DDevice9 *)ua_dev, UA_SW, UA_SH, D3DFMT_X8R8G8B8,
                                                            D3DPOOL_SYSTEMMEM, &up, NULL)) ||
        FAILED(IDirect3DSurface9_LockRect(up, &locked, NULL, 0))) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    for (y = 0; y < UA_SH; ++y) {
        memcpy((unsigned char *)locked.pBits + (size_t)y * locked.Pitch, pattern + (size_t)y * UA_SW, UA_SW * 4);
    }
    IDirect3DSurface9_UnlockRect(up);
    if (FAILED(IDirect3DDevice9_UpdateSurface((IDirect3DDevice9 *)ua_dev, up, NULL, ua_S.surf, NULL)) ||
        !ua_render(px, py, pw, ph)) {
        printf("no Direct3D 9Ex device\n");
        return 3;
    }
    if (FAILED(IDirect3DDevice9_GetBackBuffer((IDirect3DDevice9 *)ua_dev, 0, 0, D3DBACKBUFFER_TYPE_MONO, &back)) ||
        FAILED(IDirect3DDevice9_CreateOffscreenPlainSurface((IDirect3DDevice9 *)ua_dev, cw, ch, D3DFMT_X8R8G8B8,
                                                            D3DPOOL_SYSTEMMEM, &copy, NULL)) ||
        FAILED(IDirect3DDevice9_GetRenderTargetData((IDirect3DDevice9 *)ua_dev, back, copy)) ||
        FAILED(IDirect3DSurface9_LockRect(copy, &locked, NULL, D3DLOCK_READONLY))) {
        printf("no read back\n");
        return 3;
    }
    for (y = 0; y < ch; ++y) {
        memcpy(gpu + (size_t)y * cw, (const unsigned char *)locked.pBits + (size_t)y * locked.Pitch, (size_t)cw * 4);
    }
    IDirect3DSurface9_UnlockRect(copy);
    ua_axis(cx, cx + 4, px, pw, UA_SW);
    ua_axis(cy, cy + 4, py, ph, UA_SH);
    for (ch_i = 0; ch_i < 24; ch_i += 8) {
        for (y = 0; y < UA_SH; ++y) {
            for (x = 0; x < UA_SW; ++x) plane[(size_t)y * UA_SW + x] = ((pattern[(size_t)y * UA_SW + x] >> ch_i) & 0xFF) / 255.0;
        }
        for (y = 0; y < UA_SH; ++y) {
            for (x = 0; x < cw; ++x) {
                double v = axis(plane + (size_t)y * UA_SW, UA_SW, 1, x + 0.5, cx, cx + 4);
                rows[(size_t)y * cw + x] = v < 0 ? 0.0 : (v > 1 ? 1 : v);
            }
        }
        for (y = 0; y < ch; ++y) {
            for (x = 0; x < cw; ++x) {
                double v = axis(rows + x, UA_SH, cw, y + 0.5, cy, cy + 4);
                int want = v < 0 ? 0 : (int)floor((v > 1 ? 1 : v) * 255.0 + 0.5);
                int got = (int)((gpu[(size_t)y * cw + x] >> ch_i) & 0xFF), d = abs(got - want);
                if (d > worst) worst = d;
                if (d > 2) ++over;
            }
        }
    }
    if (fopen_s(&f, out_path, "wb") == 0 && f != NULL) {
        fwrite(gpu, 4, (size_t)cw * ch, f);
        fclose(f);
    }
    printf("worst %d over %lld of %lld\n", worst, over, (long long)cw * ch * 3);
    IDirect3DSurface9_Release(up);
    IDirect3DSurface9_Release(copy);
    IDirect3DSurface9_Release(back);
    ua_free_device();
    DestroyWindow(hwnd);
    return 0;
}

int main(int argc, char **argv) {
    QueryPerformanceFrequency(&freq);
    setup();
    if (getenv("UA_SCREEN_1024") != NULL) ua_size(1024, 768);
    if (getenv("UA_COMPRESSED") != NULL) ua_compressed = 1;   /* HDCompressed=1 */   /* a 1024x768 game (VV5, VF2) */
    if (argc == 6 && strcmp(argv[1], "check") == 0) return run_check(argv[2], argv[3], atoi(argv[4]), atoi(argv[5]));
    if (argc == 2 && strcmp(argv[1], "toned") == 0) return run_toned();
    if (argc == 3 && strcmp(argv[1], "filled") == 0) return run_filled((unsigned int)strtoul(argv[2], NULL, 16));
    if (argc == 3 && strcmp(argv[1], "mirrored") == 0) return run_mirrored((unsigned int)atoi(argv[2]));
    if (argc == 4 && strcmp(argv[1], "static") == 0) return run_static(strcmp(argv[2], "night") == 0, atoi(argv[3]));
    if ((argc == 4 || argc == 5) && strcmp(argv[1], "scenario") == 0) {
        int kind = argc == 5 ? (strcmp(argv[4], "fade") == 0 ? 1 : (strcmp(argv[4], "change") == 0 ? 2 : (strcmp(argv[4], "calm") == 0 ? 3 : 0))) : 0;
        return run_scenario((unsigned int)atoi(argv[2]), atoi(argv[3]), kind);
    }
    if (argc == 9 && strcmp(argv[1], "show") == 0) {
        return run_show(atoi(argv[2]), atoi(argv[3]), atoi(argv[4]), atoi(argv[5]), atoi(argv[6]), atoi(argv[7]),
                        argv[8]);
    }
    printf("usage: see the comment at the top of upscaled_art_harness.c\n");
    return 2;
}
