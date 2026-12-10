/* The test harness for smooth_motion.h (tests/test_smooth_motion.py): a made-up game draws two ticks into an
   800x600 screen through the same notes the DLLs' hooks make, then the in-between frame is made and compared with
   the frame it must be, drawn here independently.  Prints "ok <name>" or "FAIL <name>: why" for each scenario;
   the exit code is the number of failures.  Test-only; not shipped. */
#include <stdio.h>
#include "smooth_motion.h"

typedef struct pic {
    int w, h;
    unsigned int *px;                   /* ARGB: alpha in the top byte */
} pic;

static unsigned int screen_px[SM_W * SM_H];
static int chain_draws, plain_draws;

static int sm_screen_lock(unsigned int **pixels, int *pitch_px) {
    *pixels = screen_px;
    *pitch_px = SM_W;
    return 1;
}

static void sm_screen_unlock(void) {}

static unsigned int blend(unsigned int dst, unsigned int src, float alpha) {
    unsigned int a = (unsigned int)(((src >> 24) & 0xFF) * alpha + 0.5f), out = 0xFF000000u;
    int shift;
    for (shift = 0; shift < 24; shift += 8) {
        unsigned int s = (src >> shift) & 0xFF, d = (dst >> shift) & 0xFF;
        out |= ((s * a + d * (255 - a) + 127) / 255) << shift;
    }
    return out;
}

/* The made-up game's blitter: plain (alpha 1, scale 1) or with alpha and scale (nearest), as sm_rect_of says. */
static void raw_draw(int kind, const pic *p, const sm_draw *d, int w, int h, int centred) {
    sm_rec r;
    int rect[4], x, y;
    memset(&r, 0, sizeof r);
    r.kind = (unsigned char)kind;
    r.w = w;
    r.h = h;
    r.centred = centred;
    sm_rect_of(&r, d, rect);
    for (y = rect[1]; y < rect[3]; ++y) {
        for (x = rect[0]; x < rect[2]; ++x) {
            int sx = d->sr[0] + (int)((x - rect[0]) * (float)w / (float)(rect[2] - rect[0]));
            int sy = d->sr[1] + (int)((y - rect[1]) * (float)h / (float)(rect[3] - rect[1]));
            if (x < 0 || y < 0 || x >= SM_W || y >= SM_H || sx < 0 || sy < 0 || sx >= p->w || sy >= p->h) continue;
            screen_px[y * SM_W + x] = blend(screen_px[y * SM_W + x], p->px[sy * p->w + sx], d->alpha);
        }
    }
}

static void sm_draw_again(const sm_rec *r, const sm_draw *d, int chain) {
    if (chain) {
        ++chain_draws;
    } else {
        ++plain_draws;
    }
    raw_draw(r->kind, (const pic *)r->src, d, r->w, r->h, r->centred);
}

/* ---------------------------------------------------------------------------------------- the made-up game */

static pic *make_pic(int w, int h, unsigned int seed, int holes) {
    pic *p = (pic *)malloc(sizeof(pic));
    int i;
    p->w = w;
    p->h = h;
    p->px = (unsigned int *)malloc((size_t)w * h * 4);
    for (i = 0; i < w * h; ++i) {
        seed = seed * 1103515245u + 12345u;
        p->px[i] = (holes && (seed >> 28) == 0) ? 0 : (0xFF000000u | (seed >> 8));
    }
    return p;
}

static const void *const SITE_A = (const void *)(UINT_PTR)0x401000;
static const void *const SITE_B = (const void *)(UINT_PTR)0x402000;

/* One draw, as a hook notes it and the game draws it.  sr: x, y, w, h (plain) or the cell's top-left (ex). */
static void game_plain(const void *site, pic *p, int x, int y, int sx, int sy, int w, int h) {
    sm_draw d;
    memset(&d, 0, sizeof d);
    d.x = x;
    d.y = y;
    d.sr[0] = sx;
    d.sr[1] = sy;
    d.sr[2] = w;
    d.sr[3] = h;
    d.alpha = d.scale = 1.0f;
    sm_note(SM_PLAIN, site, NULL, p, 0, w, h, &d, 0);
    raw_draw(SM_PLAIN, p, &d, w, h, 0);
}

static void game_ex(const void *site, pic *p, int x, int y, int sx, int sy, int w, int h, float alpha, float scale,
                    int centred) {
    sm_draw d;
    d.x = x;
    d.y = y;
    d.sr[0] = sx;
    d.sr[1] = sy;
    d.sr[2] = sx + w;
    d.sr[3] = sy + h;
    d.alpha = alpha;
    d.scale = scale;
    sm_note(SM_EX, site, (void *)1, p, 0, w, h, &d, centred);
    raw_draw(SM_EX, p, &d, w, h, centred);
}

static pic *bg, *fish, *fin, *fish2, *sheet, *scratch;

/* The background, drawn whole each tick. */
static void game_background(void) { game_plain(SITE_A, bg, 0, 0, 0, 0, SM_W, SM_H); }

/* The expected frame, drawn without notes. */
static unsigned int expected[SM_W * SM_H];

static void expect_begin(void) {
    sm_draw d;
    memset(&d, 0, sizeof d);
    d.sr[2] = SM_W;
    d.sr[3] = SM_H;
    d.alpha = d.scale = 1.0f;
    raw_draw(SM_PLAIN, bg, &d, SM_W, SM_H, 0);
}

static void expect_plain(pic *p, int x, int y, int sx, int sy, int w, int h) {
    sm_draw d;
    memset(&d, 0, sizeof d);
    d.x = x;
    d.y = y;
    d.sr[0] = sx;
    d.sr[1] = sy;
    d.alpha = d.scale = 1.0f;
    raw_draw(SM_PLAIN, p, &d, w, h, 0);
}

static void expect_ex(pic *p, int x, int y, int sx, int sy, int w, int h, float alpha, float scale, int centred) {
    sm_draw d;
    d.x = x;
    d.y = y;
    d.sr[0] = sx;
    d.sr[1] = sy;
    d.sr[2] = sx + w;
    d.sr[3] = sy + h;
    d.alpha = alpha;
    d.scale = scale;
    raw_draw(SM_EX, p, &d, w, h, centred);
}

static void expect_end(void) { memcpy(expected, screen_px, sizeof expected); }

static int failures;
static unsigned int real_frame[SM_W * SM_H];

/* The game showed its frame; tick N+1 starts. */
static void shown(void) { sm_next_frame(); }

static void begin(void) {
    sm_clear();
    memset(screen_px, 0, sizeof screen_px);
    chain_draws = plain_draws = 0;
}

static int differ(const unsigned int *a, const unsigned int *b, int *at) {
    int i;
    for (i = 0; i < SM_W * SM_H; ++i) {
        if (a[i] != b[i]) {
            *at = i;
            return 1;
        }
    }
    return 0;
}

/* After tick N+1 is drawn: the in-between frame must be `want_made` (made or not) and, when made, `expected`;
   afterwards the screen must hold the game's frame again. */
static void finish(const char *name, int want_made) {
    int made, at;
    memcpy(real_frame, screen_px, sizeof real_frame);
    made = sm_make(1);
    if (made != want_made) {
        printf("FAIL %s: made %d, want %d\n", name, made, want_made);
        ++failures;
    } else if (made && differ(screen_px, expected, &at)) {
        printf("FAIL %s: in-between frame off at (%d, %d): %08X, want %08X\n", name, at % SM_W, at / SM_W,
               screen_px[at], expected[at]);
        ++failures;
    } else if (!made && differ(screen_px, real_frame, &at)) {
        printf("FAIL %s: no in-between frame, but the screen changed at (%d, %d)\n", name, at % SM_W, at / SM_W);
        ++failures;
    } else {
        if (made) sm_restore(1);
        if (differ(screen_px, real_frame, &at)) {
            printf("FAIL %s: the game's frame not put back at (%d, %d)\n", name, at % SM_W, at / SM_W);
            ++failures;
        } else {
            printf("ok %s\n", name);
        }
    }
    shown();
}

int main(void) {
    bg = make_pic(SM_W, SM_H, 7, 0);
    fish = make_pic(40, 24, 11, 1);
    fin = make_pic(16, 10, 13, 1);
    fish2 = make_pic(18, 10, 17, 1);
    sheet = make_pic(80, 24, 19, 1);                     /* two 40x24 cells */
    scratch = make_pic(30, 12, 23, 0);

    /* nothing moves: no in-between frame */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    finish("still", 0);

    /* one fish moves 10, 4: drawn at 105, 102 */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    expect_begin();
    expect_plain(fish, 105, 102, 0, 0, 40, 24);
    expect_end();
    game_background();
    game_plain(SITE_B, fish, 110, 104, 0, 0, 40, 24);
    finish("moves", 1);

    /* moved farther than SM_FAR: drawn where the game drew it */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_background();
    game_plain(SITE_B, fish, 100 + SM_FAR + 1, 100, 0, 0, 40, 24);
    finish("jumps", 0);

    /* two of the same picture close together: either could be the other's partner */
    begin();
    game_background();
    game_plain(SITE_B, fin, 100, 100, 0, 0, 16, 10);
    game_plain(SITE_B, fin, 108, 100, 0, 0, 16, 10);
    shown();
    game_background();
    game_plain(SITE_B, fin, 104, 100, 0, 0, 16, 10);
    game_plain(SITE_B, fin, 112, 100, 0, 0, 16, 10);
    finish("ambiguous", 0);

    /* two of the same picture far apart: each its own partner */
    begin();
    game_background();
    game_plain(SITE_B, fin, 100, 100, 0, 0, 16, 10);
    game_plain(SITE_B, fin, 400, 300, 0, 0, 16, 10);
    shown();
    expect_begin();
    expect_plain(fin, 102, 101, 0, 0, 16, 10);
    expect_plain(fin, 397, 300, 0, 0, 16, 10);
    expect_end();
    game_background();
    game_plain(SITE_B, fin, 104, 102, 0, 0, 16, 10);
    game_plain(SITE_B, fin, 394, 300, 0, 0, 16, 10);
    finish("pairs", 1);

    /* a fish appears and another disappears; the moving one moves, the new one is drawn as the game drew it */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 600, 500, 0, 0, 16, 10);
    shown();
    expect_begin();
    expect_plain(fish, 103, 100, 0, 0, 40, 24);
    expect_plain(fish2, 300, 300, 0, 0, 18, 10);
    expect_end();
    game_background();
    game_plain(SITE_B, fish, 106, 100, 0, 0, 40, 24);
    game_plain(SITE_B, fish2, 300, 300, 0, 0, 18, 10);
    finish("appears and disappears", 1);

    /* pixels no noted draw explains, touching the mover's rectangles: drawn where the game drew it */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_background();
    game_plain(SITE_B, fish, 108, 100, 0, 0, 40, 24);
    screen_px[110 * SM_W + 149] = 0xFF123456u;             /* a pixel write beside the fish */
    finish("odd pixels at the mover", 0);

    /* pixels no noted draw explains, far from the mover: kept, and the mover moves */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    expect_begin();
    expect_plain(fish, 104, 100, 0, 0, 40, 24);
    {
        int x, y;
        for (y = 400; y < 420; ++y) {
            for (x = 500; x < 560; ++x) screen_px[y * SM_W + x] = 0xFF00FF00u;
        }
    }
    expect_end();
    game_background();
    game_plain(SITE_B, fish, 108, 100, 0, 0, 40, 24);
    {
        int x, y;
        for (y = 400; y < 420; ++y) {
            for (x = 500; x < 560; ++x) screen_px[y * SM_W + x] = 0xFF00FF00u;   /* a fill the hooks never see */
        }
    }
    finish("odd pixels elsewhere", 1);

    /* a fish of two parts (body, fin) moving together */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 112, 94, 0, 0, 16, 10);
    shown();
    expect_begin();
    expect_plain(fish, 103, 101, 0, 0, 40, 24);
    expect_plain(fin, 115, 95, 0, 0, 16, 10);
    expect_end();
    game_background();
    game_plain(SITE_B, fish, 106, 102, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 118, 96, 0, 0, 16, 10);
    finish("parts together", 1);

    /* a fish whose fin has no partner (another picture size): the body stays with it, where the game drew it */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 112, 94, 0, 0, 16, 10);
    shown();
    game_background();
    game_plain(SITE_B, fish, 106, 102, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 118, 96, 0, 0, 15, 10);
    finish("parts torn", 0);

    /* a picture change (a flap) while moving: the in-between frame keeps tick N's picture, halfway */
    begin();
    game_background();
    game_plain(SITE_B, sheet, 200, 200, 0, 0, 40, 24);
    shown();
    expect_begin();
    expect_plain(sheet, 205, 200, 0, 0, 40, 24);
    expect_end();
    game_background();
    game_plain(SITE_B, sheet, 210, 200, 40, 0, 40, 24);
    finish("flap keeps its pace", 1);

    /* a picture changed after it was drawn (a reused scratch picture): its pixels are the game's; a mover across
       the screen still moves, one beside it does not */
    begin();
    game_background();
    game_plain(SITE_A, scratch, 300, 300, 0, 0, 30, 12);
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 330, 300, 0, 0, 16, 10);
    shown();
    game_background();
    game_plain(SITE_A, scratch, 300, 300, 0, 0, 30, 12);
    scratch->px[29] ^= 0x00FFFFFFu;                         /* changed after the draw */
    game_plain(SITE_B, fish, 104, 100, 0, 0, 40, 24);
    game_plain(SITE_B, fin, 332, 300, 0, 0, 16, 10);
    memcpy(real_frame, screen_px, sizeof real_frame);
    expect_begin();
    expect_plain(scratch, 300, 300, 0, 0, 30, 12);
    expect_plain(fish, 102, 100, 0, 0, 40, 24);
    expect_plain(fin, 332, 300, 0, 0, 16, 10);
    {
        int x, y;
        for (y = 300; y < 312; ++y) {
            for (x = 300; x < 330; ++x) screen_px[y * SM_W + x] = real_frame[y * SM_W + x];
        }
    }
    expect_end();
    memcpy(screen_px, real_frame, sizeof real_frame);
    finish("picture changed after its draw", 1);
    scratch->px[29] ^= 0x00FFFFFFu;

    /* a picture freed after its draw: never drawn again; its pixels are the game's */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    game_plain(SITE_A, fish2, 500, 100, 0, 0, 18, 10);
    shown();
    game_background();
    game_plain(SITE_B, fish, 104, 100, 0, 0, 40, 24);
    game_plain(SITE_A, fish2, 500, 100, 0, 0, 18, 10);
    sm_forget(fish2);
    memcpy(real_frame, screen_px, sizeof real_frame);
    expect_begin();
    expect_plain(fish, 102, 100, 0, 0, 40, 24);
    expect_plain(fish2, 500, 100, 0, 0, 18, 10);
    expect_end();
    memcpy(screen_px, real_frame, sizeof real_frame);
    finish("freed picture", 1);

    /* alpha and scale halfway too (the game's blitter with alpha and scale, centred) */
    begin();
    game_background();
    game_ex(SITE_B, fish, 300, 200, 0, 0, 40, 24, 0.5f, 1.0f, 1);
    shown();
    expect_begin();
    expect_ex(fish, 304, 202, 0, 0, 40, 24, 0.75f, 1.5f, 1);
    expect_end();
    game_background();
    game_ex(SITE_B, fish, 308, 204, 0, 0, 40, 24, 1.0f, 2.0f, 1);
    finish("alpha and scale", 1);

    /* the screen not drawn whole each tick: drawn again from the screen as it was before the tick */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_plain(SITE_A, bg, 100, 100, 100, 100, 40, 24);    /* the old place cleared from the background */
    game_plain(SITE_B, fish, 100, 130, 0, 0, 40, 24);
    memcpy(real_frame, screen_px, sizeof real_frame);
    expect_begin();
    expect_plain(fish, 100, 115, 0, 0, 40, 24);
    expect_end();
    memcpy(screen_px, real_frame, sizeof real_frame);
    finish("partial redraw", 1);

    /* different callers never pair */
    begin();
    game_background();
    game_plain(SITE_A, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_background();
    game_plain(SITE_B, fish, 104, 100, 0, 0, 40, 24);
    finish("other caller", 0);

    /* too many draws in a tick: no in-between frame */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_background();
    {
        int i;
        for (i = 0; i < SM_MAX; ++i) game_plain(SITE_A, fin, 700, 500, 0, 0, 16, 10);
    }
    game_plain(SITE_B, fish, 104, 100, 0, 0, 40, 24);
    finish("too many draws", 0);

    /* the in-between frame is drawn through the hooks (a picture style follows it), the check past them */
    begin();
    game_background();
    game_plain(SITE_B, fish, 100, 100, 0, 0, 40, 24);
    shown();
    game_background();
    game_plain(SITE_B, fish, 104, 100, 0, 0, 40, 24);
    memcpy(real_frame, screen_px, sizeof real_frame);
    chain_draws = plain_draws = 0;
    if (sm_make(1) != 1 || plain_draws != 2 || chain_draws != 2) {
        printf("FAIL drawn through the hooks: plain %d, through %d\n", plain_draws, chain_draws);
        ++failures;
    } else {
        sm_restore(1);
        if (chain_draws != 4 || memcmp(screen_px, real_frame, sizeof real_frame) != 0) {
            printf("FAIL drawn through the hooks: put back %d\n", chain_draws);
            ++failures;
        } else {
            printf("ok drawn through the hooks\n");
        }
    }
    shown();

    printf("%d failed\n", failures);
    return failures;
}
