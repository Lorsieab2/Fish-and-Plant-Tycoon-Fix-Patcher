/* Test harness for Upscaled Art (tests/test_upscaled_art.py builds and runs it; never shipped).  It compiles the
   very code the DLLs compile (upscaled_art.h, SDL 1.2's surface layout) with stand-in surfaces.

   upscaled_art_harness check <orig.argb> <art.argb> <w> <h>
       The art check as a picture is loaded: prints "bad B of T accepted A".

   upscaled_art_harness scenario <seed> <frames>
       A made-up game drawing frames on an 800x600 screen: a background and sprites with art (the art is the
       picture made 4x bigger with a little noise, so it is not the original), sprites without art, blits clipped
       at the edges, scaled and faded draws (the games' blitter: nearest pixel, alpha (a * alpha + 127) >> 8),
       fills and pixel writes the hooks never see, and pictures changed after they were loaded.  Each draw goes
       through the hooks' calls exactly as the DLLs make them.  After every frame (the present's check) every
       4x4 block of the shadow must be within the tolerance of its real pixel's neighbourhood.  Prints
       "frames F off O art A of T ms M" (O must be 0; A: blocks still the art's own, not painted from a pixel).

   upscaled_art_harness show <cw> <ch> <x> <y> <w> <h> <out.argb>
       A test pattern in the shadow shown with the DLLs' Direct3D code into a hidden window's back buffer (read
       back), compared with a CPU reference of the same two Catmull-Rom passes: prints "worst D over N of T". */
#define UA_SDL2 0
#define UA_HARNESS
#include <wchar.h>
static void *ua_decode(const wchar_t *path);
#include "upscaled_art.h"
#include <stdio.h>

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
static void __cdecl fake_free(void *s) {
    if (s == NULL) return;
    free(((fake_surface *)s)->pixels);
    free(s);
}

/* The art "files": ua_decode is given the picture's name through a table instead of a PNG on disk. */
#define MAX_ART 64
static struct {
    wchar_t path[1024];
    fake_surface *art;
} art_files[MAX_ART];
static int art_count;
static const wchar_t *decode_path;
static void *__cdecl fake_rw(void *data, int size) {
    (void)data;
    (void)size;
    return (void *)1;
}
static void *__cdecl fake_img_load(void *rw, int freesrc) {
    int i;
    (void)rw;
    (void)freesrc;
    for (i = 0; i < art_count; ++i) {
        if (wcscmp(art_files[i].path, decode_path) == 0) {
            fake_surface *copy = make_surface(art_files[i].art->w, art_files[i].art->h, 1);
            memcpy(copy->pixels, art_files[i].art->pixels, (size_t)copy->w * copy->h * 4);
            return copy;
        }
    }
    return NULL;
}
static void *__cdecl fake_convert(void *s, void *format, unsigned int flags) {
    fake_surface *copy;
    (void)format;
    (void)flags;
    copy = make_surface(((fake_surface *)s)->w, ((fake_surface *)s)->h, 1);
    memcpy(copy->pixels, ((fake_surface *)s)->pixels, (size_t)copy->w * copy->h * 4);
    return copy;
}

static void *ua_decode(const wchar_t *path) {
    void *decoded, *argb;
    decode_path = path;
    decoded = fake_img_load(fake_rw(NULL, 0), 1);
    if (decoded == NULL) return NULL;
    argb = fake_convert(decoded, NULL, 0);
    fake_free(decoded);
    return argb;
}

static void setup(void) {
    ua_fn.lock = fake_lock;
    ua_fn.unlock = fake_unlock;
    ua_fn.free_surface = fake_free;
    ua_fn.rw_from_mem = fake_rw;
    ua_fn.img_load_rw = fake_img_load;
    ua_fn.convert = fake_convert;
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

/* A picture "loaded" by the game: a surface with its pixels, noted by ua_loaded, and art for it. */
static fake_surface *load_picture(int w, int h, int alpha, int with_art, int smooth) {
    static int n;
    char name[64];
    fake_surface *s = make_surface(w, h, alpha), *art;
    unsigned int *p = (unsigned int *)s->pixels, base = rnd() | 0xFF000000u;
    int x, y, i, j;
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
        art = make_surface(w * 4, h * 4, 1);
        for (y = 0; y < h * 4; ++y) {
            for (x = 0; x < w * 4; ++x) {
                unsigned int c = p[(size_t)(y / 4) * w + x / 4];
                int noise = (int)(rnd() % 9) - 4;
                for (i = 0; i < 24; i += 8) {
                    j = (int)((c >> i) & 0xFF) + noise;
                    j = j < 0 ? 0 : (j > 255 ? 255 : j);
                    c = (c & ~(0xFFu << i)) | ((unsigned int)j << i);
                }
                ((unsigned int *)art->pixels)[(size_t)y * w * 4 + x] = c;
            }
        }
        ua_art_path(art_files[art_count].path, "", name);
        art_files[art_count++].art = art;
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

/* SDL 1.2's blit (the reference the "game" draws with), through the hooks as hook_blit does. */
static void game_blit(fake_surface *src, int sx, int sy, int w, int h, int dx, int dy) {
    int sr[4] = {sx, sy, w, h}, c[6], mirror, i, j;
    ua_screen = (const unsigned char *)screen->pixels;
    ua_screen_pitch = screen->pitch;
    mirror = ua_clip_blit(src, sr, screen, dx, dy, c);
    if (mirror) ua_before(c);
    if (!mirror) return;
    for (j = 0; j < c[3]; ++j) {
        for (i = 0; i < c[2]; ++i) {
            unsigned int s = ((unsigned int *)src->pixels)[(size_t)(c[1] + j) * src->w + c[0] + i];
            unsigned int *d = (unsigned int *)screen->pixels + (size_t)(c[5] + j) * UA_W + c[4] + i;
            *d = (src->flags & 0x10000u) ? blend1(*d, s, s >> 24) : (s | 0xFF000000u);
        }
    }
    ua_after_blit(src, c);
}

/* The games' scaled and faded blitter, nearest pixel (its own drawing), through the hooks as blit_ex does. */
static void game_ex(fake_surface *src, int x, int y, int sx1, int sy1, int sx2, int sy2, float scale, float alpha,
                    int centred) {
    int r[4], i, j, sw = sx2 - sx1, sh = sy2 - sy1;
    unsigned int ga = (unsigned int)(alpha * 255.0f + 0.5f);
    ua_screen = (const unsigned char *)screen->pixels;
    ua_screen_pitch = screen->pitch;
    if (!ua_ex_rect(x, y, sw, sh, scale, centred, r)) return;
    ua_sync(r[0] - 1, r[1] - 1, r[2] + 2, r[3] + 2);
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
    ua_after_ex(src, sx1, sy1, sw, sh, r, alpha);
}

static int run_scenario(unsigned int seed, int frames) {
    fake_surface *background, *sprites[12], *plain[3];
    int f, k, off = 0, art_blocks = 0, total = 0, x, y;
    LARGE_INTEGER t0, t1, freq;
    double ms = 0;
    rng_state = seed;
    screen = make_surface(UA_W, UA_H, 0);
    background = load_picture(UA_W, UA_H, 0, 1, 1);
    for (k = 0; k < 12; ++k) sprites[k] = load_picture(rnd_in(8, 140), rnd_in(8, 110), 1, k < 10, 1);
    for (k = 0; k < 3; ++k) plain[k] = load_picture(rnd_in(4, 60), rnd_in(4, 40), k == 0, 0, 0);
    ua_screen = (const unsigned char *)screen->pixels;
    ua_screen_pitch = screen->pitch;
    if (!ua_start()) return 2;
    QueryPerformanceFrequency(&freq);
    for (f = 0; f < frames; ++f) {
        QueryPerformanceCounter(&t0);
        game_blit(background, 0, 0, UA_W, UA_H, 0, 0);
        for (k = 0; k < 40; ++k) {
            int kind = rnd_in(0, 9);
            fake_surface *s = kind < 7 ? sprites[rnd_in(0, 11)] : plain[rnd_in(0, 2)];
            int sx = rnd_in(0, s->w - 1), sy = rnd_in(0, s->h - 1), w = rnd_in(1, s->w - sx), h = rnd_in(1, s->h - sy);
            if (rnd_in(0, 2) == 0) {
                sx = sy = 0;
                w = s->w;
                h = s->h;
            }
            if (rnd_in(0, 2) == 0) {
                game_blit(s, sx, sy, w, h, rnd_in(-60, UA_W), rnd_in(-60, UA_H));
            } else {
                float scale = rnd_in(0, 3) == 0 ? 1.0f : 0.4f + (float)rnd_in(0, 160) / 100.0f;
                float alpha = rnd_in(0, 2) == 0 ? 1.0f : (float)rnd_in(5, 100) / 100.0f;
                game_ex(s, rnd_in(-60, UA_W), rnd_in(-60, UA_H), sx, sy, sx + w, sy + h, scale, alpha, rnd_in(0, 1));
            }
        }
        /* drawing the hooks never see: a fill, some "text" pixels */
        {
            int fx = rnd_in(0, UA_W - 50), fy = rnd_in(0, UA_H - 30), fw = rnd_in(1, 50), fh = rnd_in(1, 30);
            unsigned int colour = rnd() | 0xFF000000u;
            for (y = fy; y < fy + fh; ++y) {
                for (x = fx; x < fx + fw; ++x) ((unsigned int *)screen->pixels)[(size_t)y * UA_W + x] = colour;
            }
            for (k = 0; k < 300; ++k) {
                ((unsigned int *)screen->pixels)[(size_t)rnd_in(0, UA_H - 1) * UA_W + rnd_in(0, UA_W - 1)] =
                    rnd() | 0xFF000000u;
            }
        }
        /* a picture changed by the game after it was loaded */
        if (f % 2 == 1) {
            fake_surface *s = sprites[rnd_in(0, 9)];
            for (k = 0; k < 20; ++k) {
                ((unsigned int *)s->pixels)[(size_t)rnd_in(0, s->h - 1) * s->w + rnd_in(0, s->w - 1)] =
                    rnd() | 0xFF000000u;
            }
        }
        /* the present */
        ua_screen = (const unsigned char *)screen->pixels;
        ua_screen_pitch = screen->pitch;
        ua_sync(0, 0, UA_W, UA_H);
        QueryPerformanceCounter(&t1);
        ms += 1000.0 * (double)(t1.QuadPart - t0.QuadPart) / (double)freq.QuadPart;
        /* every block within the tolerance of its pixel's neighbourhood */
        for (y = 0; y < UA_H; ++y) {
            for (x = 0; x < UA_W; ++x) {
                const unsigned int *block = ua_shadow + (size_t)y * 4 * UA_SW + (size_t)x * 4;
                unsigned int first = block[0];
                int i, j, uniform = 1;
                if (!ua_fits(x, y)) {
                    if (getenv("UA_DEBUG") != NULL) {
                        printf("off at %d %d frame %d pixel %08x ref %08x block %08x %08x %08x %08x\n", x, y, f,
                               ((unsigned int *)screen->pixels)[(size_t)y * UA_W + x], ua_ref[(size_t)y * UA_W + x], block[0], block[1],
                               block[UA_SW], block[UA_SW + 3]);
                    }
                    ++off;
                }
                for (j = 0; j < 4; ++j) {
                    for (i = 0; i < 4; ++i) uniform &= block[(size_t)j * UA_SW + i] == first;
                }
                art_blocks += !uniform;
                ++total;
            }
        }
    }
    printf("frames %d off %d art %d of %d ms %.1f\n", frames, off, art_blocks, total, ms / frames);
    return 0;
}

/* ------------------------------------------------------------------------- show */

static double cr(double x) {
    x = fabs(x);
    if (x < 1.0) return (1.5 * x - 2.5) * x * x + 1.0;
    if (x < 2.0) return ((-0.5 * x + 2.5) * x - 4.0) * x + 2.0;
    return 0.0;
}

/* One axis of the CPU reference: in[n_in] -> out at window coordinate `at` (pixel centre), as the shader. */
static double axis(const double *in, int n_in, int stride, double at, const float c[4], const float k[4]) {
    double local = at - c[0], centre, first, sum = 0, total = 0;
    int i;
    if (local < 0.0 || local > c[1]) return -1.0;
    centre = local * n_in / c[1] - 0.5;
    first = floor(centre - k[1]) + 1.0;
    for (i = 0; i < (int)k[2]; ++i) {
        double t = first + i, w = cr((t - centre) * k[0]);
        int tc = (int)(t < 0 ? 0 : (t > n_in - 1 ? n_in - 1 : t));
        sum += w * in[(size_t)tc * stride];
        total += w;
    }
    return sum / total;
}

static int run_show(int cw, int ch, int px, int py, int pw, int ph, const char *out_path) {
    HWND hwnd;
    IDirect3DSurface9 *back = NULL, *copy = NULL;
    D3DLOCKED_RECT locked;
    unsigned int *gpu = (unsigned int *)malloc((size_t)cw * ch * 4);
    double *plane = (double *)malloc((size_t)UA_SW * UA_SH * sizeof(double)), *rows;
    float cx[8], cy[8];
    int x, y, ch_i, worst = 0;
    long long over = 0;
    FILE *f = NULL;
    ua_shadow = (unsigned int *)VirtualAlloc(NULL, (size_t)UA_SW * UA_SH * 4, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    rows = (double *)malloc((size_t)cw * UA_SH * sizeof(double));
    if (gpu == NULL || plane == NULL || ua_shadow == NULL || rows == NULL) return 2;
    for (y = 0; y < UA_SH; ++y) {
        for (x = 0; x < UA_SW; ++x) {
            unsigned int r = (unsigned int)((x / 37 + y / 53) % 2 ? 230 : 20);
            unsigned int g = (unsigned int)(x * 255 / UA_SW), b = (unsigned int)((x ^ y) & 0xFF);
            if ((x - 1600) * (x - 1600) + (y - 1200) * (y - 1200) < 400 * 400) r = g = b = (x % 4 == 0) ? 255 : 0;
            ua_shadow[(size_t)y * UA_SW + x] = (r << 16) | (g << 8) | b;
        }
    }
    hwnd = CreateWindowExW(0, L"STATIC", L"upscaled art harness", WS_POPUP, 0, 0, cw, ch, NULL, NULL, NULL, NULL);
    if (hwnd == NULL) return 2;
    ua_dirty = 1;
    if (!ua_ready(hwnd, cw, ch) || !ua_upload() || !ua_render(px, py, pw, ph)) {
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
            for (x = 0; x < UA_SW; ++x) plane[(size_t)y * UA_SW + x] = ((ua_shadow[(size_t)y * UA_SW + x] >> ch_i) & 0xFF) / 255.0;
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
    IDirect3DSurface9_Release(copy);
    IDirect3DSurface9_Release(back);
    ua_free_device();
    DestroyWindow(hwnd);
    return 0;
}

int main(int argc, char **argv) {
    setup();
    if (argc == 6 && strcmp(argv[1], "check") == 0) return run_check(argv[2], argv[3], atoi(argv[4]), atoi(argv[5]));
    if (argc == 4 && strcmp(argv[1], "scenario") == 0) return run_scenario((unsigned int)atoi(argv[2]), atoi(argv[3]));
    if (argc == 9 && strcmp(argv[1], "show") == 0) {
        return run_show(atoi(argv[2]), atoi(argv[3]), atoi(argv[4]), atoi(argv[5]), atoi(argv[6]), atoi(argv[7]),
                        argv[8]);
    }
    printf("usage: see the comment at the top of upscaled_art_harness.c\n");
    return 2;
}
