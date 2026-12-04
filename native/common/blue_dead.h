/* blue_dead.h -- "Dead fish and brown/dead plant parts are colored blue", the part both games share.

   Both games draw a dead fish and a brown or dead plant part from sheets of their own: Fish Tycoon's
   FISH_teen_dead_Grid.png, FISH_adult_dead_Grid.png (and the DS fish's FISH_DS_adult_dead_Grid.png),
   Plant Tycoon's <foliage>_dead.png (every part of a dead plant and every dead branch is drawn from
   one). Nothing else is drawn from them. When the game has loaded such a sheet and turned it into
   its drawing format, the loader's last step (hooked by each game's DLL) hands the surface here
   and its pixels get a bright blue overlay: each colour moves two thirds of the way to blue, the
   pixel's alpha is left as it is, so the overlay follows the sprite's own shape and shading, and a
   pixel with no alpha stays as it was. Every draw of the sheet -- tanks, greenhouses, the nursery,
   the selling screens, the pruning zoom -- then shows it blue; living fish and parts are other
   sheets and are never touched. */
#ifndef FTFP_BLUE_DEAD_H
#define FTFP_BLUE_DEAD_H

#include <string.h>

#define FTFP_BLUE_R 0u
#define FTFP_BLUE_G 110u
#define FTFP_BLUE_B 255u
#define FTFP_BLUE_WEIGHT 170u        /* of 256 */

/* The name ends with the suffix, whatever the case. */
static int ftfp_name_ends(const char *name, const char *suffix) {
    size_t n = strlen(name), s = strlen(suffix), i;
    if (n < s) return 0;
    for (i = 0; i < s; ++i) {
        char a = name[n - s + i], b = suffix[i];
        if (a >= 'A' && a <= 'Z') a = (char)(a + 32);
        if (b >= 'A' && b <= 'Z') b = (char)(b + 32);
        if (a != b) return 0;
    }
    return 1;
}

static int ftfp_mask_shift(unsigned int mask) {      /* the shift of an 8-bit channel mask, or -1 */
    int shift = 0;
    if (mask == 0) return -1;
    while (!(mask & 1u)) { mask >>= 1; ++shift; }
    return mask == 0xFFu ? shift : -1;
}

/* One colour channel: two thirds of the way to the blue. */
static unsigned int ftfp_blue_mix(unsigned int c, unsigned int blue) {
    return (c * (256u - FTFP_BLUE_WEIGHT) + blue * FTFP_BLUE_WEIGHT + 128u) >> 8;
}

/* Tint a 32-bit surface's pixels in place; anything else is left alone. */
static void ftfp_blue_pixels(unsigned char *pixels, int width, int height, int pitch,
                             unsigned int rmask, unsigned int gmask, unsigned int bmask, unsigned int amask) {
    int rs = ftfp_mask_shift(rmask), gs = ftfp_mask_shift(gmask), bs = ftfp_mask_shift(bmask);
    int as = ftfp_mask_shift(amask), x, y;
    if (pixels == NULL || width <= 0 || height <= 0 || pitch < width * 4 || rs < 0 || gs < 0 || bs < 0 || as < 0) {
        return;
    }
    for (y = 0; y < height; ++y) {
        unsigned int *row = (unsigned int *)(pixels + (size_t)y * (size_t)pitch);
        for (x = 0; x < width; ++x) {
            unsigned int p = row[x];
            if (((p & amask) >> as) == 0) continue;
            p = (p & amask)
                | (ftfp_blue_mix((p & rmask) >> rs, FTFP_BLUE_R) << rs)
                | (ftfp_blue_mix((p & gmask) >> gs, FTFP_BLUE_G) << gs)
                | (ftfp_blue_mix((p & bmask) >> bs, FTFP_BLUE_B) << bs);
            row[x] = p;
        }
    }
}

#endif /* FTFP_BLUE_DEAD_H */
