/* smooth_motion.h -- Smooth Motion (60 fps): between two of the game's frames, one more frame with every moving
   picture drawn halfway, so motion looks twice as smooth; the game still runs 30 ticks a second, as before
   (native/ftfp_fish_smooth_motion, native/ftfp_plant_smooth_motion).

   THE GAMES' LOOP.  Each tick the game updates, draws its whole frame into its 800x600 screen surface, then waits
   (SDL_Delay) until 33 ms after the last frame was shown, then shows the new one.  So while the game waits, the
   frame it will show next (tick N+1) is already drawn, and the one on the screen (tick N) is known too.

   THE IN-BETWEEN FRAME.  The hooks note every draw into the screen through the game's two blitters (SDL_UpperBlit
   and the game's blitter with alpha and scale): the picture, its source rectangle, where, alpha, scale.  While
   the game waits, halfway between the two frames, the draws of tick N+1 are drawn again in their order, from the
   screen as it was before the tick's first draw, with each draw that has a one-to-one partner in tick N drawn
   halfway between the two places (and alpha and scale halfway), in tick N's picture (a fin flap or any picture
   change keeps the game's own pace: the new picture shows with the game's frame).  Then the game's frame is put
   back exactly and shown when the game shows it.

   NEVER WRONG.  When in doubt, a draw is drawn as the game drew it:
     * partners: same blitter, same caller, same picture, same source size; each the other's nearest, the next
       nearest clearly farther (more than twice the distance plus 2 pixels), at most SM_FAR pixels apart.  Anything
       that appears, disappears, jumps, or could be another's partner is drawn as the game drew it;
     * the pixels the noted draws do not explain (fills, the game's own pixel writes, a DLL's own drawing, a picture
       freed or changed after it was drawn) are found by drawing tick N+1's draws again exactly and comparing with
       the game's frame; a moving draw whose rectangles touch one of those pixels is drawn as the game drew it, and
       those pixels are copied from the game's frame;
     * a moving draw drawn right before or after one that overlaps it and does not move the same way (or has no
       partner) is drawn as the game drew it too (the parts of one fish stay together), until nothing changes.
   Nothing moves at all: no in-between frame; the game's frame stays on the screen as before.

   THE INCLUDER provides sm_screen_lock (the screen's pixels, 32 bits a pixel), sm_screen_unlock and sm_draw_again
   (one noted draw again, with the given place, picture and alpha/scale; through every hook in front of the
   game's blitters or straight to them). */
#ifndef FTFP_SMOOTH_MOTION_H
#define FTFP_SMOOTH_MOTION_H

#include <windows.h>
#include <stdlib.h>
#include <string.h>

#define SM_W 800
#define SM_H 600
#define SM_MAX 4096                     /* draws noted a frame (more: no in-between frame for it) */
#define SM_FAR 64                       /* moved farther than this: drawn where the game drew it */
#define SM_EDGE 2                       /* pixels around a draw's rectangle that count as its own */
#define SM_BUCKETS 1024

enum { SM_PLAIN, SM_EX };
/* a draw in the in-between frame: no partner (as the game drew it); partner, nothing changes; partner, drawn
   in between; was in between, but a check failed (as the game drew it) */
enum { SM_NEW, SM_SAME, SM_MOVED, SM_KEPT };

typedef struct sm_draw {
    int x, y;
    int sr[4];                          /* plain: x, y, w, h of the source; ex: x1, y1, x2, y2 */
    float alpha, scale;
} sm_draw;

typedef struct sm_rec {
    unsigned char kind, dead, state, pad;
    int centred;                        /* ex: as the game passed it (low byte) */
    const void *site;                   /* the caller */
    void *self, *src;                   /* ex: the graphics object; the picture */
    int whole;                          /* plain: no source rectangle (the whole picture) */
    int w, h;                           /* the source rectangle's size */
    sm_draw real, mid;
    int rect[4];                        /* the game's draw on the screen: x0, y0, x1, y1 (x1, y1 past the end) */
    int box[4];                         /* that and the in-between draw's, with SM_EDGE, on the screen */
    int next;                           /* the next of its key (matching) */
} sm_rec;

typedef struct sm_frame {
    int n, overflow;
    sm_rec rec[SM_MAX];
} sm_frame;

static int sm_screen_lock(unsigned int **pixels, int *pitch_px);
static void sm_screen_unlock(void);
static void sm_draw_again(const sm_rec *r, const sm_draw *d, int chain);

static int sm_failed;                   /* out of memory or a fault: off for the session */
static sm_frame *sm_prev, *sm_cur;      /* tick N's draws, tick N+1's */
static unsigned int *sm_s0, *sm_real;   /* the screen before tick N+1's first draw; tick N+1's frame */
static unsigned char *sm_odd;           /* 1: a pixel the noted draws do not explain */
static unsigned char sm_odd_row[SM_H];
static int sm_have_s0;
static int sm_heads[SM_BUCKETS], sm_prev_heads[SM_BUCKETS];

static int sm_ready_memory(void) {
    if (sm_failed) return 0;
    if (sm_prev != NULL) return 1;
    sm_prev = (sm_frame *)malloc(sizeof(sm_frame));
    sm_cur = (sm_frame *)malloc(sizeof(sm_frame));
    sm_s0 = (unsigned int *)malloc(SM_W * SM_H * 4);
    sm_real = (unsigned int *)malloc(SM_W * SM_H * 4);
    sm_odd = (unsigned char *)malloc(SM_W * SM_H);
    if (sm_prev == NULL || sm_cur == NULL || sm_s0 == NULL || sm_real == NULL || sm_odd == NULL) {
        free(sm_prev);
        free(sm_cur);
        free(sm_s0);
        free(sm_real);
        free(sm_odd);
        sm_prev = sm_cur = NULL;
        sm_s0 = sm_real = NULL;
        sm_odd = NULL;
        sm_failed = 1;
        return 0;
    }
    sm_prev->n = sm_cur->n = 0;
    sm_prev->overflow = sm_cur->overflow = 0;
    return 1;
}

/* Copies between the screen and a buffer of SM_W x SM_H (to_screen: buffer -> screen). */
static int sm_copy(unsigned int *buffer, int to_screen) {
    unsigned int *pixels;
    int pitch, y;
    if (!sm_screen_lock(&pixels, &pitch)) return 0;
    for (y = 0; y < SM_H; ++y) {
        if (to_screen) {
            memcpy(pixels + y * pitch, buffer + y * SM_W, SM_W * 4);
        } else {
            memcpy(buffer + y * SM_W, pixels + y * pitch, SM_W * 4);
        }
    }
    sm_screen_unlock();
    return 1;
}

/* The rectangle a draw covers on the screen (as the game's blitter makes it: the scaled size truncated, centred on
   the unscaled one when asked). */
static void sm_rect_of(const sm_rec *r, const sm_draw *d, int out[4]) {
    int x = d->x, y = d->y, w = r->w, h = r->h;
    if (r->kind == SM_EX && d->scale != 1.0f) {
        int sw = (int)(short)(int)(w * d->scale), sh = (int)(short)(int)(h * d->scale);
        if (r->centred & 0xFF) {
            x -= (sw - w) / 2;
            y -= (sh - h) / 2;
        }
        w = sw;
        h = sh;
    }
    out[0] = x;
    out[1] = y;
    out[2] = x + (w > 0 ? w : 0);
    out[3] = y + (h > 0 ? h : 0);
}

/* A draw into the screen, before the game draws it.  The first of a tick keeps the screen as it was. */
static void sm_note(int kind, const void *site, void *self, void *src, int whole, int w, int h, const sm_draw *d,
                    int centred) {
    sm_rec *r;
    if (!sm_ready_memory()) return;
    if (!sm_have_s0) {
        if (!sm_copy(sm_s0, 0)) return;
        sm_have_s0 = 1;
        sm_cur->n = 0;
        sm_cur->overflow = 0;
    }
    if (sm_cur->n >= SM_MAX) {
        sm_cur->overflow = 1;
        return;
    }
    r = &sm_cur->rec[sm_cur->n++];
    memset(r, 0, sizeof *r);
    r->kind = (unsigned char)kind;
    r->site = site;
    r->self = self;
    r->src = src;
    r->whole = whole;
    r->w = w;
    r->h = h;
    r->centred = centred;
    r->real = *d;
    r->mid = *d;
    sm_rect_of(r, d, r->rect);
}

/* A picture is freed: no draw of it is drawn again or matched. */
static void sm_forget(const void *src) {
    int i;
    if (sm_prev == NULL || src == NULL) return;
    for (i = 0; i < sm_cur->n; ++i) {
        if (sm_cur->rec[i].src == src) sm_cur->rec[i].dead = 1;
    }
    for (i = 0; i < sm_prev->n; ++i) {
        if (sm_prev->rec[i].src == src) sm_prev->rec[i].dead = 1;
    }
}

/* The game showed its frame: tick N+1 becomes tick N. */
static void sm_next_frame(void) {
    sm_frame *t;
    if (sm_prev == NULL) return;
    if (!sm_have_s0) {               /* nothing drawn through the hooks this tick */
        sm_cur->n = 0;
        sm_cur->overflow = 0;
    }
    t = sm_prev;
    sm_prev = sm_cur;
    sm_cur = t;
    sm_cur->n = 0;
    sm_cur->overflow = 0;
    sm_have_s0 = 0;
}

/* Forgets both ticks (another screen surface, a fault). */
static void sm_clear(void) {
    if (sm_prev == NULL) return;
    sm_prev->n = sm_cur->n = 0;
    sm_prev->overflow = sm_cur->overflow = 0;
    sm_have_s0 = 0;
}

/* ------------------------------------------------------------------------------------------------- partners */

static unsigned int sm_key(const sm_rec *r) {
    unsigned int k = (unsigned int)(UINT_PTR)r->src * 2654435761u;
    k ^= (unsigned int)(UINT_PTR)r->site * 40503u;
    k ^= (unsigned int)r->w * 73856093u ^ (unsigned int)r->h * 19349663u;
    k ^= (unsigned int)r->kind * 83492791u ^ (unsigned int)(r->centred & 0xFF) * 2971215073u;
    return (k ^ (k >> 15)) % SM_BUCKETS;
}

static int sm_same_key(const sm_rec *a, const sm_rec *b) {
    return a->src == b->src && a->site == b->site && a->w == b->w && a->h == b->h && a->kind == b->kind &&
           (a->centred & 0xFF) == (b->centred & 0xFF);
}

static int sm_distance(const sm_rec *a, const sm_rec *b) {
    int dx = a->real.x - b->real.x, dy = a->real.y - b->real.y;
    if (dx < 0) dx = -dx;
    if (dy < 0) dy = -dy;
    return dx > dy ? dx : dy;
}

static void sm_chain(sm_frame *f, int *heads) {
    int i;
    for (i = 0; i < SM_BUCKETS; ++i) heads[i] = -1;
    for (i = f->n - 1; i >= 0; --i) {
        sm_rec *r = &f->rec[i];
        unsigned int b;
        r->next = -1;
        if (r->dead) continue;
        b = sm_key(r);
        r->next = heads[b];
        heads[b] = i;
    }
}

/* The nearest draw of `f` with r's key: its index (-1 when none), its distance and the next nearest's. */
static int sm_nearest(const sm_frame *f, const int *heads, const sm_rec *r, int *best, int *second) {
    int i, found = -1;
    *best = *second = 0x7FFFFFFF;
    for (i = heads[sm_key(r)]; i >= 0; i = f->rec[i].next) {
        const sm_rec *o = &f->rec[i];
        int d;
        if (!sm_same_key(o, r)) continue;
        d = sm_distance(o, r);
        if (d < *best) {
            *second = *best;
            *best = d;
            found = i;
        } else if (d < *second) {
            *second = d;
        }
    }
    return found;
}

static int sm_overlap(const int *a, const int *b, int edge) {
    return a[0] - edge < b[2] && b[0] < a[2] + edge && a[1] - edge < b[3] && b[1] < a[3] + edge;
}

static int sm_box_odd(const int *box) {
    int x, y;
    for (y = box[1]; y < box[3]; ++y) {
        const unsigned char *row;
        if (!sm_odd_row[y]) continue;
        row = sm_odd + y * SM_W;
        for (x = box[0]; x < box[2]; ++x) {
            if (row[x]) return 1;
        }
    }
    return 0;
}

/* Each of tick N+1's draws: its partner in tick N and its in-between draw.  Returns how many move. */
static int sm_pair(void) {
    int i, moved = 0;
    sm_chain(sm_prev, sm_prev_heads);
    sm_chain(sm_cur, sm_heads);
    for (i = 0; i < sm_cur->n; ++i) {
        sm_rec *r = &sm_cur->rec[i];
        const sm_rec *p;
        int j, back, d, d2, e, e2, mid[4];
        r->state = SM_NEW;
        if (r->dead || r->w <= 0 || r->h <= 0) continue;
        j = sm_nearest(sm_prev, sm_prev_heads, r, &d, &d2);
        if (j < 0 || d > SM_FAR || d2 <= 2 * d + 2) continue;
        p = &sm_prev->rec[j];
        back = sm_nearest(sm_cur, sm_heads, p, &e, &e2);
        if (back != i || e2 <= 2 * d + 2) continue;
        r->mid.x = p->real.x + (r->real.x - p->real.x) / 2;
        r->mid.y = p->real.y + (r->real.y - p->real.y) / 2;
        memcpy(r->mid.sr, p->real.sr, sizeof r->mid.sr);
        r->mid.alpha = (p->real.alpha + r->real.alpha) * 0.5f;
        r->mid.scale = (p->real.scale + r->real.scale) * 0.5f;
        if (memcmp(&r->mid, &r->real, sizeof r->mid) == 0) {
            r->state = SM_SAME;
            continue;
        }
        r->state = SM_MOVED;
        ++moved;
        sm_rect_of(r, &r->mid, mid);
        r->box[0] = (r->rect[0] < mid[0] ? r->rect[0] : mid[0]) - SM_EDGE;
        r->box[1] = (r->rect[1] < mid[1] ? r->rect[1] : mid[1]) - SM_EDGE;
        r->box[2] = (r->rect[2] > mid[2] ? r->rect[2] : mid[2]) + SM_EDGE;
        r->box[3] = (r->rect[3] > mid[3] ? r->rect[3] : mid[3]) + SM_EDGE;
        if (r->box[0] < 0) r->box[0] = 0;
        if (r->box[1] < 0) r->box[1] = 0;
        if (r->box[2] > SM_W) r->box[2] = SM_W;
        if (r->box[3] > SM_H) r->box[3] = SM_H;
    }
    return moved;
}

/* 1 when `o`, drawn right before or after the moving `r` and overlapping it, does not move with it. */
static int sm_torn(const sm_rec *r, const sm_rec *o) {
    if (!sm_overlap(r->rect, o->rect, 1)) return 0;
    if (o->state == SM_SAME) return 0;
    if (o->state != SM_MOVED) return 1;
    return o->mid.x - o->real.x != r->mid.x - r->real.x || o->mid.y - o->real.y != r->mid.y - r->real.y;
}

/* The checks (NEVER WRONG above).  Returns how many still move. */
static int sm_check(void) {
    int i, changed = 1, moved = 0;
    for (i = 0; i < sm_cur->n; ++i) {
        sm_rec *r = &sm_cur->rec[i];
        if (r->state == SM_MOVED && sm_box_odd(r->box)) r->state = SM_KEPT;
    }
    while (changed) {
        changed = 0;
        for (i = 0; i < sm_cur->n; ++i) {
            sm_rec *r = &sm_cur->rec[i];
            int k;
            if (r->state != SM_MOVED) continue;
            for (k = i - 1; k >= 0 && sm_cur->rec[k].dead; --k) {
            }
            if (k >= 0 && sm_torn(r, &sm_cur->rec[k])) {
                r->state = SM_KEPT;
                changed = 1;
                continue;
            }
            for (k = i + 1; k < sm_cur->n && sm_cur->rec[k].dead; ++k) {
            }
            if (k < sm_cur->n && sm_torn(r, &sm_cur->rec[k])) {
                r->state = SM_KEPT;
                changed = 1;
            }
        }
    }
    for (i = 0; i < sm_cur->n; ++i) moved += sm_cur->rec[i].state == SM_MOVED;
    return moved;
}

/* ------------------------------------------------------------------------------------------------ the frame */

static void sm_draw_all(int in_between, int chain) {
    int i;
    for (i = 0; i < sm_cur->n; ++i) {
        const sm_rec *r = &sm_cur->rec[i];
        if (r->dead) continue;
        sm_draw_again(r, in_between && r->state == SM_MOVED ? &r->mid : &r->real, chain);
    }
}

/* While the game waits: the in-between frame drawn into the screen (`chain`: through every hook in front of the
   game's blitters, so a picture style that follows the draws draws it too).  1: the screen holds it (show it,
   then sm_restore); 0: the screen holds the game's frame, untouched. */
static int sm_make(int chain) {
    unsigned int *pixels;
    int pitch, x, y, odd = 0;
    if (sm_failed || sm_prev == NULL || !sm_have_s0 || sm_cur->overflow || sm_prev->overflow || sm_cur->n == 0 ||
        sm_prev->n == 0) {
        return 0;
    }
    if (sm_pair() == 0) return 0;
    if (!sm_copy(sm_real, 0) || !sm_copy(sm_s0, 1)) return 0;
    sm_draw_all(0, 0);                                     /* the game's frame again, from the noted draws */
    if (!sm_screen_lock(&pixels, &pitch)) {
        sm_copy(sm_real, 1);
        return 0;
    }
    for (y = 0; y < SM_H; ++y) {
        const unsigned int *a = pixels + y * pitch, *b = sm_real + y * SM_W;
        unsigned char *o = sm_odd + y * SM_W;
        unsigned char any = 0;
        for (x = 0; x < SM_W; ++x) {
            o[x] = (unsigned char)(a[x] != b[x]);
            any |= o[x];
        }
        sm_odd_row[y] = any;
        odd |= any;
    }
    sm_screen_unlock();
    if (sm_check() == 0) {
        sm_copy(sm_real, 1);
        return 0;
    }
    sm_copy(sm_s0, 1);
    sm_draw_all(1, chain);
    if (odd && sm_screen_lock(&pixels, &pitch)) {          /* what the draws do not explain: the game's pixels */
        for (y = 0; y < SM_H; ++y) {
            const unsigned int *b = sm_real + y * SM_W;
            const unsigned char *o = sm_odd + y * SM_W;
            unsigned int *a = pixels + y * pitch;
            if (!sm_odd_row[y]) continue;
            for (x = 0; x < SM_W; ++x) {
                if (o[x]) a[x] = b[x];
            }
        }
        sm_screen_unlock();
    }
    return 1;
}

/* After the in-between frame was shown: the game's frame back in the screen, exactly.  `chain`: drawn again
   through the hooks first, so a picture style that follows the draws holds the game's frame again. */
static void sm_restore(int chain) {
    if (chain) {
        sm_copy(sm_s0, 1);
        sm_draw_all(0, 1);
    }
    sm_copy(sm_real, 1);
}

#endif /* FTFP_SMOOTH_MOTION_H */
