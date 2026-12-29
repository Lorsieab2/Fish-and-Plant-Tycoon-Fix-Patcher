/* Store Upgrades and Items -- the store's Upgrades view in PC Plant Tycoon.

   WHAT.  An "Upgrades" link on the teal bricks at the left of the store opens
   a second view of the store that shows only the new items, each where it
   would sit in the stock store:
     * Legendary Seeds (lower right, the seed shelves): three a day, $5000
       each, any foliage with one of the 14 new flowers (genes 24-37, from
       "Unused Flowers.dll", which loads this DLL).  The stock packets keep
       their stock rolls; only these can grow the new flowers.  Their art is
       each foliage's Extinct seed recoloured prismatic.
     * Radioactive Plant Formula (upper right, the chemicals): chemical 36,
       3 doses, $10000.  On a plant: full health, every dead branch alive
       again, the largest size, as many flowers as the plant can hold,
       grown to full bloom, and always 5 seeds: all of them ripe at once on
       a pollinated plant, all 5 at its next pollination on any other.
       Sold, a treated plant pays its species' highest selling price; the
       nursery and the Set Price of Plant popup show "Treated: $M" beside
       its set price (nowhere else).
     * Revival Potion (beside it): chemical 37, 3 doses, $10000.  On a dead
       plant: alive again at full health, and for sale again if it was
       when it died.  No chemical takes a plant off sale.
     * Revita-Seed (beside that): chemical 38, 3 doses, $2500.  On a plant
       that has given all its seeds: it can be pollinated again.
     * Radioactive Plant Formula Bomb (under the formula): chemical 39, 3
       doses, $30000.  The formula's full effect on every live plant of the
       greenhouse on screen, the pots the stock Fertilizer Bomb reaches.
     * seeds bred from the new flowers (self-pollinated or crossed) get the
       Legendary seed art too.
     * one "Extra Seed Box" item (upper left, where the stock store shows
       its seed boxes, beside the Extra Greenhouse) selling the Fourth to
       Ninth Seed Box in order, $1000 each, when "Extra Seed Boxes.dll" is
       beside this DLL; that DLL holds the boxes, this one sells them with
       the Extra Greenhouse's Yes / No;
     * Automatic Sprinklers and the Auto-Healer ($10,000 each, bought once):
       every live potted plant in every greenhouse kept at the best water
       level, and free of pests at full health (auto_upgrades.h);
     * Muta-Flower and Muta-Foliage (chemicals 48 and 49, 3 doses, $2500
       each): the stock Mutation Liquid's dose for the flower only or the
       foliage only (muta_chemicals.h);
     * with their settings ("<name>.ini" beside this DLL): the Time Warp
       clock and Add Money ($950 for +$1,000); with Free upgrades every item
       on this view costs $0 (the stock store keeps its prices).
   The link is hidden on the Upgrades view; the bottom bar's "Supplies" plate
   leads back.  docs/plant-tycoon-upgrades-design.md has every address.

   HOW.  FtfpUpgradesStartup() (called by the New Flowers DLL before WinMain)
   writes every site in upgrade_sites.h -- all of them or none -- after
   checking each holds exactly its vanilla bytes.  The seed and chemical
   sheet records are pointed at this mod's taller copies of the stock sheets
   (the stock files are never changed), so every stock draw site shows the
   new seeds and bottle with no code hook.

   STATE.  The three Legendary packets on sale are kept per slot in
   "<save folder>\Plant Tycoon Fix Patcher Data\Plant Upgrades <slot>.dat";
   bought seeds and formula doses live in the stock seed and chemical trays,
   so the save keeps its stock layout. */
#include <windows.h>
#include <string.h>
#include <stdio.h>
#include "../ftfp_ds_fish/install_sites.h"
#include "../common/sidecar_guard.h"
#include "upgrade_sites.h"
#include "../common/time_warp_popup.h"
#include "../common/store_price.h"
#include "../common/max_sale_price.h"
#include "../common/exe_stem.h"

#define FOLIAGES 23
#define FIRST_NEW_FLOWER 24
#define NEW_FLOWERS 14
#define LEGENDARY_COUNT 3
#define LEGENDARY_PRICE 5000
#define LEGENDARY_TRASH 10
#define LEGENDARY_FRAME_BASE 95             /* frame 95 + foliage on the taller seed sheet */
#define FIRST_LEGENDARY_INDEX 52            /* purchase-dialog indices 52..54 */
#define FORMULA_ID 36                       /* chemical id = purchase-dialog index */
#define FORMULA_PRICE 10000
#define FORMULA_DOSES 3
#define FORMULA_NAME_ID 0x1F0               /* a string id above the game's last (0x1B2) */
/* The two new chemicals: id = purchase-dialog index = tray id, and the game
   draws chemical c as frame 2c - 54 of the chemical sheet (rows 10 and 11).
   Dialog indices 37-51 are stock store items too, so 37-39 are only these
   chemicals while a dialog opened from the Upgrades view is up (upgrade_dialog). */
#define REVIVAL_ID 37
#define REVIVAL_PRICE 10000
#define REVITA_ID 38
#define REVITA_PRICE 2500
#define NEW_DOSES 3
#define REVIVAL_NAME_ID 0x1F5
#define REVITA_NAME_ID 0x1F6
#define BOMB_ID 39                          /* the Radioactive Plant Formula Bomb: row 12 */
#define BOMB_PRICE 30000
#define BOMB_NAME_ID 0x1F7
#define POT_SEEDS_HELD_BACK 0x7C            /* see on_pollinated */
/* The pot record's +0x9F, the padding after its three flag bytes that no game code reads or writes
   (see restore_sale), is this DLL's one byte, with one of two marks that never meet:
     * SALE_KEPT ('S'): a dead plant that was for sale when it died (the Revival Potion);
     * RADIOACTIVE ('R'): a live plant given the Radioactive Plant Formula, by a dose or its Bomb
       (the owner, 2026-10-31, "Always pays the max"): sold, it pays its species' highest selling
       price (sale_price).
   'R' is set only on a live plant (apply_formula returns on a dead one) and 'S' only on a dead
   one (stub_dead_untag), which clears 'R' first: a plant that dies is no longer treated, and a
   revived one is not treated either.  A sale (stub_sale_cash) and a new plant in the pot
   (stub_plant_seed, every planting) clear it.  It is in the pot's record, so it goes wherever the
   plant goes: the save (the state), and Extra Greenhouses' greenhouses and nurseries, which move
   whole records (the off-screen nurseries sell with their pots arranged into the 15 spots). */
#define POT_MARK 0x9F
#define RADIOACTIVE 0x52                    /* 'R' */
#define LINK_SPRITE 0x8B                    /* the one sprite id the game leaves free */
#define EXTRA_BOXES 6                       /* the Fourth to Ninth Seed Box */
#define BOX_PRICE 1000                      /* each */
/* The one "Extra Seed Box" item: the stock seed box's art (Tools_Grid frame 4,
   80 x 80, already the shelf's size) drawn at scale 1 where the stock store
   draws its first seed box, the tool shelf's top row beside the Extra
   Greenhouse (404, 50): the art is visible over x 468-536, y 64-112, 17 px
   right of the greenhouse's (to 450). */
#define BOX_X 461
#define BOX_Y 50
#define BOX_FRAME 4

/* Free upgrades ("Free Upgrades.ini" beside this DLL): every item on the
   Upgrades view costs $0.  The stock store keeps its prices.  Everything is
   Free ("Everything Free.ini") implies it; that setting's executable patches
   make the stock store's own prices $0 too. */
static volatile unsigned char free_upgrades = 0;
/* Free upgrades / Everything is Free: $0; else the price, through the Store Prices slider (the
   stock dialog's prices, its own Legendary and chemical prices included, are scaled by
   Difficulty Sliders.dll where the dialog's price is set). */
static int price(int normal) { return free_upgrades ? 0 : ftfp_store_price(normal); }

#define SHEET_SEEDS 0x2E
#define SHEET_SHADOW 0xB0
#define SHEET_TOOLS 0xB2
#define SHEET_CHEMICALS 0xB3
#define SHEET_TICK 0x25
#define SOUND_BUTTON 0xC

/* ---------------------------------------------------------------- the game */

typedef int (__cdecl *random_fn)(int bound);
typedef void *(__cdecl *new_fn)(unsigned int size);
typedef void (__fastcall *sprite_fn)(void *mgr, int edx, int sheet, int frame, int x, int y, float scale, int alpha, int flag);
typedef void (__fastcall *shadow_fn)(void *mgr, int edx, int sheet, int x, int y, float scale, int alpha);
typedef void (__fastcall *dialog_ctor_fn)(void *dlg, int edx, int index);
typedef void (__fastcall *dialog_run_fn)(void *dlg, int edx, void *parent, int zero);
typedef void (__fastcall *dialog_dtor_fn)(void *dlg, int edx);
typedef void (__fastcall *tooltip_ctor_fn)(void *tip, int edx, int id, const RECT *rect, void *parent,
                                           const char *text, int colour, int font, int extra);
typedef void (__fastcall *tooltip_text_fn)(void *tip, int edx, const char *text, int colour, int font, int extra);
typedef void (__fastcall *add_control_fn)(void *scene, int edx, void *control);
typedef void (__fastcall *sound_fn)(void *sound, int edx, int id);
typedef void (__fastcall *cash_fn)(void *state, int edx, int delta);
typedef int (__fastcall *tray_slot_fn)(void *dlg, int edx);
typedef void (__fastcall *add_flowers_fn)(void *plant, int edx, int a, int b);

static const random_fn game_random = (random_fn)0x004033B0u;
static const new_fn game_new = (new_fn)0x0044E894u;
static const sprite_fn draw_sprite = (sprite_fn)0x004208F0u;
static const shadow_fn draw_shadow = (shadow_fn)0x004207F0u;
static const dialog_ctor_fn dialog_ctor = (dialog_ctor_fn)0x00432E90u;
static const dialog_run_fn dialog_run = (dialog_run_fn)0x00401C90u;
static const dialog_dtor_fn dialog_dtor = (dialog_dtor_fn)0x004307A0u;
static const tooltip_ctor_fn tooltip_ctor = (tooltip_ctor_fn)0x00409870u;
static const tooltip_text_fn tooltip_text = (tooltip_text_fn)0x00409AA0u;
static const add_control_fn add_control = (add_control_fn)0x0040B400u;
static const sound_fn play_sound = (sound_fn)0x0044A580u;
static const cash_fn add_cash = (cash_fn)0x0041ED70u;
static const tray_slot_fn free_tray_slot = (tray_slot_fn)0x00430900u;
#define TOOLTIP_FONT (*(int *)0x0048EB3Cu)
#define TOOLTIP_COLOUR (*(int *)0x00493CA0u)

#define AT(base, offset, type) (*(type *)((char *)(base) + (offset)))
#define SCENE_STATE(scene) AT(scene, 0x1BC, char *)
#define SCENE_SPRITES(scene) AT(scene, 0x1C0, void *)
#define SCENE_SOUND(scene) AT(scene, 0x1C4, void *)
#define SCENE_TOOLTIP(scene, slot) AT(scene, 0x10 + (slot) * 4, char *)

/* --------------------------------------------------------- legendary seeds */

/* A seed record, the stock layout (shop shelves, seed tray, seed box). */
typedef struct seed_record {
    int parent[4];
    int foliage, flower;
    int present;            /* low byte */
    int frame;
    int trash;
} seed_record;

static seed_record legendary[LEGENDARY_COUNT];

static void roll_legendary(const char *state) {
    int i, k;
    for (i = 0; i < LEGENDARY_COUNT; ++i) {
        seed_record *s = &legendary[i];
        const seed_record *stock = (const seed_record *)(state + 0x5A4);    /* the first stock packet */
        for (k = 0; k < 4; ++k) s->parent[k] = stock->parent[k];
        s->foliage = game_random(FOLIAGES) + 1;
        s->flower = game_random(NEW_FLOWERS) + FIRST_NEW_FLOWER;
        s->present = 1;
        s->frame = LEGENDARY_FRAME_BASE + s->foliage;
        s->trash = LEGENDARY_TRASH;
    }
}

static void __cdecl on_roll(const char *state) { roll_legendary(state); }

static int __cdecl legendary_frame(int index) {
    int i = index - FIRST_LEGENDARY_INDEX;
    return (i >= 0 && i < LEGENDARY_COUNT) ? legendary[i].frame : 0;
}

/* The purchase: the packet goes to the first free seed-tray slot. */
static void __cdecl buy_legendary(char *dlg) {
    int i = AT(dlg, 0xB8, int) - FIRST_LEGENDARY_INDEX;
    char *state = AT(dlg, 0x74, char *);
    int slot;
    if (i < 0 || i >= LEGENDARY_COUNT || !(legendary[i].present & 0xFF)) return;
    slot = free_tray_slot(dlg, 0);
    if (slot < 0) return;
    memcpy(state + 0x52B88 + slot * 0x24, &legendary[i], sizeof legendary[i]);
    legendary[i].present = 0;
    add_cash(state, 0, -AT(dlg, 0x84, int));
}

/* ----------------------------------------------------------------- formula */

/* Set while the formula flowers a plant: every flower spot counts as free,
   even on a joint a branch grows from (stub_joint_free). */
static volatile unsigned char formula_flowering = 0;

/* A plant family's shape table: 0xF4-byte part definitions ending with id -1.
   +0x14/+0x18/+0x1C/+0x20 the part's box in its sheet, +0xA8 its flower spot
   count, +0xAC + i*12 the spots (x, y, flags).  Every definition has room for
   6; the empty ones past the count get spots on the part's own visible pixels
   (FORMULA_SPOTS, from the art).  The game reads a flower's spot by index
   without checking the count, so these draw everywhere, and only the formula
   raises the counts to reach them. */
#define DEF_STRIDE 0xF4
#define DEF_MAX 80
#define SPOTS 6

static void add_spots(void) {
    int k;
    for (k = 0; k < FORMULA_SPOT_COUNT; ++k) {
        int *spot = (int *)(UINT_PTR)FORMULA_SPOTS[k].at;
        if (spot[0] || spot[1] || spot[2]) continue;
        spot[0] = FORMULA_SPOTS[k].x;
        spot[1] = FORMULA_SPOTS[k].y;
    }
}

/* How many of a definition's spots, from the first, are in place. */
static int filled_spots(const char *def) {
    int i = 0;
    while (i < SPOTS && (AT(def, 0xAC + i * 12, int) || AT(def, 0xB0 + i * 12, int) || AT(def, 0xB4 + i * 12, int)))
        ++i;
    return i;
}

/* At start-up, before any save is drawn: every family's tables writable (the
   formula raises their counts for a moment) and their spots in place, so the
   formula's flowers draw where they grew after a restart too. */
static int shapes_ready = 0;

static void prepare_shapes(void) {
    int t;
    for (t = 0; t < SHAPE_TABLE_COUNT; ++t) {
        char *table = (char *)(UINT_PTR)SHAPE_TABLES[t];
        DWORD old;
        int n = 0;
        while (n < DEF_MAX && AT(table, n * DEF_STRIDE, int) != -1) ++n;
        if (!VirtualProtect(table, (SIZE_T)n * DEF_STRIDE, PAGE_READWRITE, &old)) return;
    }
    add_spots();
    shapes_ready = 1;
}

static int known_table(const char *table) {
    int t;
    for (t = 0; t < SHAPE_TABLE_COUNT; ++t)
        if ((UINT_PTR)table == SHAPE_TABLES[t]) return 1;
    return 0;
}

/* add_flowers with every part's spot count raised to its spots in place
   (restored afterwards). */
static void flower_everything(char *plant) {
    add_flowers_fn add_flowers = (add_flowers_fn)AT(AT(plant, 0, char *), 0x44, void *);
    char *table = AT(plant, 4, char *);
    int saved[DEF_MAX], n = 0;
    if (shapes_ready && known_table(table))             /* else the plant's own spots only */
    for (n = 0; n < DEF_MAX && AT(table, n * DEF_STRIDE, int) != -1; ++n) {
        char *def = table + n * DEF_STRIDE;
        int filled = filled_spots(def);
        saved[n] = AT(def, 0xA8, int);
        if (filled > saved[n]) AT(def, 0xA8, int) = filled;
    }
    formula_flowering = 1;
    add_flowers(plant, 0, 360, 0);
    formula_flowering = 0;
    while (n-- > 0) AT(table + n * DEF_STRIDE, 0xA8, int) = saved[n];
}

/* Seeds (the owner, 2026-10-31: a plant given the formula always gives 5 seeds, and an
   already pollinated one gives all of them at once).  The game's seed state: pollination
   (0x4240A0) sets +0x6C, +0x98 = the age then, +0x90 = 0 ripe and +0x94 = seeds counted as
   taken already, Random(3) - +0x7C (5, 4 or 3 given), or 4 if infested (1 given); each plant
   update ripens min(age - +0x98 - 2, 5) - +0x94 seeds into +0x90 (0x42E0C6); a pick moves one
   from +0x90 to +0x94 (0x426208).  The old formula only gave back the held-back seeds of a
   plant already pollinated, still to ripen over 7 age units, and did nothing for one
   pollinated later: those got the stock 5, 4 or 3.  Now:
     * already pollinated: the held-back seeds are given back (+0x94 = the seeds picked) and
       all the rest are ripe now: +0x98 = age - 7, so the game's own ripening counts all 5 as
       ripe at every update, and +0x90 = 5 - +0x94 at once;
     * not pollinated yet: +0x7C = FORMULA_SEEDS, and the next pollination (on_pollinated)
       gives all 5 (+0x94 = 0), infested or not.  Planting a new plant clears +0x7C
       (stub_plant_seed), so the mark never passes to the pot's next plant.  The mark is in
       the pot's record, so it moves with the pot wherever the game or an extra greenhouse
       keeps it. */
#define FORMULA_SEEDS 0x35534652            /* "RFS5": +0x7C of a formula plant not pollinated yet */
#define RIPENING_UNITS 7                    /* 2 + 5: all 5 ripe (0x42E0DD-0x42E0E5) */

/* The age in whole units, as the ripening takes it (0x42E0CF-0x42E0D2: the float age through
   the CRT's _ftol, which truncates, as a C cast does). */
static int age_units(char *pot) { return (int)AT(pot, 0x10, float); }

static void formula_seeds(char *pot) {
    if (AT(pot, 0x6C, unsigned char)) {
        int held = AT(pot, POT_SEEDS_HELD_BACK, int) == FORMULA_SEEDS ? 0 : AT(pot, POT_SEEDS_HELD_BACK, int);
        int taken = AT(pot, 0x94, int) - held;
        if (taken < 0) taken = 0;
        AT(pot, 0x94, int) = taken;
        AT(pot, POT_SEEDS_HELD_BACK, int) = 0;
        AT(pot, 0x98, int) = age_units(pot) - RIPENING_UNITS;
        AT(pot, 0x90, int) = taken < 5 ? 5 - taken : 0;
    } else {
        AT(pot, POT_SEEDS_HELD_BACK, int) = FORMULA_SEEDS;
    }
}

/* Full health, every branch alive (dead ones, and the ones the plant's shape
   hides), largest size, a flower on every spot of every branch, grown to full
   bloom, and 5 seeds (formula_seeds).  The dose is already used (stock order). */
static void __cdecl apply_formula(char *greenhouse, int col, int row, char *plant) {
    char *state = AT(greenhouse, 0x68, char *);
    char *pot = state + 0x2188 + (row * 5 + col) * 0x5600;
    int k;
    if (AT(pot, 0x24, int) <= 0) return;                 /* a dead plant stays dead, as with the stock cures */
    AT(pot, 0x24, int) = 100;
    for (k = 0; k < 60; ++k) {
        int *type = &AT(pot, 0xA8 + k * 0x16C + 4, int);
        if (*type == 0) break;
        if (*type == 2 || *type == 4) *type = 1;          /* hidden or dead: alive (cut ones stay cut) */
    }
    AT(pot, 0x80, int) = 110;
    /* Skip the age-7 roll that kills branches: the byte the game itself sets once it has rolled
       (0x42E482).  A byte, never an int: the next bytes are the on-sale flag (+0x9D) and the sold
       flag (+0x9E), and a 4-byte write here took plants off sale. */
    AT(pot, 0x9C, unsigned char) = 1;
    if (plant != NULL && AT(plant, 4, void *) != NULL) {
        flower_everything(plant);
        AT(pot, 0x8C, int) = 100;
    }
    if (AT(pot, 0x10, float) < 28.0f && AT(pot, 0x14, float) < 28.0f) AT(pot, 0x14, float) = 28.0f;
    formula_seeds(pot);
    AT(pot, POT_MARK, unsigned char) = RADIOACTIVE;     /* sells for the highest price (sale_price) */
}

/* -------------------------------------------------------- Revival Potion */

/* How the vanilla game stores a dead plant.  The plant's age step (0x42E244)
   finds health (+0x24) at 0 or below and then, once:
     * shows the first-death tutorial page (0xC5, once a game);
     * +0x3C = 1, +0x24 = 0;
     * +0x94 (seeds taken) = 5 - +0x90 (ripe seeds): the ripe seeds can still be
       picked, the unripe ones are gone;
     * +0x44 and +0x48 (the plant's price and value) = 0.
   From then on the plant update (0x42DF80) returns at once while health <= 0
   (0x42DFA6): its clock (+0x04) stops, and it clears +0x9D (the plant's on-sale
   flag, the toggle at 0x427CDD) every update.  The greenhouse draws every part
   brown while health <= 0 (0x42E7AE) and refuses it pollen (0x425E4E).  No
   timer removes it: it stays until it is dug up.
   A dose on a dead plant: health 100, +0x3C = 0, its clock set to now (the
   game's clock 0x403430, as a planting sets it, 0x42FCAA), so the next update
   does not play the time it lay dead as time away; its value through the
   game's own value rule (0x42DD80, what every flowering ends with) and its
   price through the planting rule (0x42FD11-0x42FD9E): the death set the price
   to 0, and the planting rule is the only other code that sets a plant's price
   (the player never sets one).  Kept as the death left them, as the game's own
   healing would: parts that were dead before it died stay dead (only health 0
   drew the rest brown) and the seeds it lost.  On a live plant it does nothing.

   The on-sale flag comes back (the owner, 2026-10-30): a plant that was for
   sale when it died is for sale again.  The update's clear (0x42DF91, the
   dead_untag site) first marks the pot SALE_KEPT at +0x9F, a byte no code of
   the game reads or writes (the flags +0x9C/+0x9D/+0x9E are bytes; +0x9F is
   the padding before +0xA0).  The mark is in the pot's record, so it goes
   wherever the record goes: the save, and Extra Greenhouses' Greenhouses 2-6
   and nurseries, which move whole records.  A planting clears it
   (stub_plant_seed).  The dose puts the flag back when the plant can be sold
   (the stock toggle's test, 0x427C7D-0x427CC8: planted, a foliage, old enough,
   alive) and the nurseries have room: with Extra Greenhouses, at most 15 plants
   for sale per nursery owned over every greenhouse, the limit its Sell button
   keeps; then it says so and the plant stays off sale.  The stock game's 15
   pots always fit its 15 nursery spots. */
#define POT_HEALTH 0x24
#define POT_DIED 0x3C
#define POT_PRICE 0x44
#define POT_VALUE 0x48
#define POT_CLOCK 0x04
#define S_DIFFICULTY 0x518
#define S_PRICE_BONUS 0x2181                /* the byte the planting rule tests (0x42FD77) */
typedef void (__fastcall *plant_value_fn)(void *plant, int edx);
static const plant_value_fn plant_value = (plant_value_fn)0x0042DD80u;
typedef unsigned int (__cdecl *game_clock_fn)(void);
static const game_clock_fn game_clock = (game_clock_fn)0x00403430u;

static char *pot_at(char *greenhouse, int col, int row) {
    return AT(greenhouse, 0x68, char *) + 0x2188 + (row * 5 + col) * 0x5600;    /* as the stock use, 0x426660 */
}

/* The planting rule's price: the value (1 if 0) spread by a fifth, third or half
   by difficulty; with the bonus byte, value + 3 x value / 4. */
static void price_as_planted(const char *state, char *pot) {
    int value = AT(pot, POT_VALUE, int), base = value != 0 ? value : 1, spread;
    switch (AT(state, S_DIFFICULTY, int)) {
    case 0: spread = base / 5; break;
    case 1: spread = base / 3; break;
    default: spread = base / 2; break;
    }
    base += game_random(2 * spread) - spread;
    AT(pot, POT_PRICE, int) = AT(state, S_PRICE_BONUS, unsigned char) ? value + 3 * (value / 4) : base;
}

#define POT_PLANTED 0x38
#define POT_FOLIAGE 0x4C
#define POT_AGE 0x10
#define POT_FOR_SALE 0x9D
#define POT_SALE_KEPT POT_MARK
#define SALE_KEPT 0x53                      /* 'S': the plant was for sale when it died */
#define MATURE_AGE (*(const float *)0x004677E8u)     /* 24.0: the Sell button's "old enough" */
#define NURSERY_SPOTS 15

/* Room in the nurseries for one more plant for sale ("Extra Greenhouses.dll": its count over
   all six greenhouses, against 15 spots per nursery owned).  Without it, always. */
static int nursery_room(int *limit) {
    typedef int (__cdecl *count_fn)(void);
    HMODULE extra = GetModuleHandleW(L"Extra Greenhouses.dll");
    count_fn for_sale = extra ? (count_fn)GetProcAddress(extra, "FtfpExtraGreenhousesForSale") : NULL;
    count_fn nurseries = extra ? (count_fn)GetProcAddress(extra, "FtfpExtraNurseriesOwned") : NULL;
    int owned = nurseries != NULL ? nurseries() : 0;
    *limit = NURSERY_SPOTS * ((owned > 0 ? owned : 0) + 1);
    return for_sale == NULL || for_sale() < *limit;
}

static void restore_sale(char *pot) {
    wchar_t text[256];
    int limit;
    if (AT(pot, POT_SALE_KEPT, unsigned char) != SALE_KEPT) return;
    AT(pot, POT_SALE_KEPT, unsigned char) = 0;
    if (!AT(pot, POT_PLANTED, unsigned char) || AT(pot, POT_FOLIAGE, int) == 0
        || !(AT(pot, POT_AGE, float) >= MATURE_AGE) || AT(pot, POT_HEALTH, int) <= 0) return;
    if (nursery_room(&limit)) {
        AT(pot, POT_FOR_SALE, unsigned char) = 1;
        return;
    }
    if (!ftfp_counted_w(limit > NURSERY_SPOTS
                        ? L"This plant was for sale when it died, but your nurseries are full: only %d plants can be "
                          L"for sale at once, counting every greenhouse.\n\nIt is alive again, not for sale. Make room "
                          L"in the nursery, then put it on sale again."
                        : L"This plant was for sale when it died, but your nursery is full: only %d plants can be "
                          L"for sale at once, counting every greenhouse.\n\nIt is alive again, not for sale. Make room "
                          L"in the nursery, then put it on sale again.", &limit, 1, text, 256)) {
        swprintf_s(text, 256, L"This plant was for sale when it died, but your %s full: only %d plants can be "
                   L"for sale at once, counting every greenhouse.\n\nIt is alive again, not for sale. Make room "
                   L"in the nursery, then put it on sale again.", limit > NURSERY_SPOTS ? L"nurseries are"
                   : L"nursery is", limit);
    }
    tw_tell_as(L"Revival Potion", text);
}

static void apply_revival(char *greenhouse, int col, int row, char *plant) {
    char *state = AT(greenhouse, 0x68, char *);
    char *pot = pot_at(greenhouse, col, row);
    if (AT(pot, POT_HEALTH, int) > 0) return;
    if (AT(pot, POT_MARK, unsigned char) == RADIOACTIVE) AT(pot, POT_MARK, unsigned char) = 0;   /* died: not treated */
    AT(pot, POT_HEALTH, int) = 100;
    AT(pot, POT_DIED, int) = 0;
    AT(pot, POT_CLOCK, unsigned int) = game_clock();
    if (plant != NULL && AT(plant, 8, char *) == pot) plant_value(plant, 0);
    price_as_planted(state, pot);
    restore_sale(pot);
}

/* ------------------------------------------------------------ Revita-Seed */

/* How the vanilla game stores seed-giving: a fresh plant has +0x6C (pollinated,
   a byte) 0.  Pollination (0x4240A0) sets it to 1 for good, with +0x98 the age
   it was pollinated at, +0x90 = 0 ripe seeds and +0x94 = seeds taken already:
   0-2 of 5 (the game gives 5, 4 or 3), or 4 if infested (1 seed); this DLL's
   +0x7C keeps that held-back count (on_pollinated).  Each age step ripens
   min(age - +0x98 - 2, 5) - +0x94 seeds into +0x90 (0x42E0C6); picking one
   (0x426208) needs +0x94 below 5 ("no more seeds", 0x75) and a ripe seed, and
   moves one from +0x90 to +0x94.  A pollinated plant is never pollinated again
   ("already pollinated", 0x72, 0x425EA3).  So "depleted" is +0x6C set with
   +0x94 at 5 or more.  A dose on a depleted plant puts back exactly the fresh
   plant's state: +0x6C = 0 (pollen is taken again, by the game's own rules),
   +0x90 = 0, +0x94 = 0, +0x7C = 0.  The rest of the old pollination (+0x54-+0x74,
   +0x98) is only read while +0x6C is set and is rewritten by the next one.  On
   a plant that is not depleted it does nothing. */
#define POT_POLLINATED 0x6C
#define POT_RIPE 0x90
#define POT_TAKEN 0x94
#define SEEDS_PER_POLLINATION 5

static void apply_revita(char *greenhouse, int col, int row) {
    char *pot = pot_at(greenhouse, col, row);
    if (!AT(pot, POT_POLLINATED, unsigned char) || AT(pot, POT_TAKEN, int) < SEEDS_PER_POLLINATION) return;
    AT(pot, POT_POLLINATED, unsigned char) = 0;
    AT(pot, POT_RIPE, int) = 0;
    AT(pot, POT_TAKEN, int) = 0;
    AT(pot, POT_SEEDS_HELD_BACK, int) = 0;
}

/* ------------------------------------------- Radioactive Plant Formula Bomb */

/* The stock Fertilizer Bomb (chemical 32, case 0x426BA8 of the switch at
   0x4266B6) reaches every pot of the greenhouse on screen, wherever it is
   dropped: rows of columns (`cmp edi, 0x1D1` at 0x426D3A, 0x5D a column: 5),
   pots up to `cmp ebx, 0x50A00` at 0x426D54 (15 of 0x5600 bytes), each one
   that holds a plant (+0x38) with health above 0 (+0x24), its plant object
   from the greenhouse's plant table (0x42F6C0(row, col) on greenhouse + 0x70);
   then the shared tail 0x42720B.  The Formula Bomb is chemical 39: the same
   pots, read from those same two immediates, each given exactly one Formula
   dose (apply_formula, the code the Formula runs).  The bomb is spent before
   the switch, as every chemical's dose is. */
#define BOMB_COLUMNS (*(const int *)(UINT_PTR)0x00426D3Cu / 0x5D)
#define BOMB_POTS (*(const int *)(UINT_PTR)0x00426D56u / 0x5600)
typedef char *(__fastcall *plant_at_fn)(void *plants, int edx, int row, int col);
static const plant_at_fn plant_at = (plant_at_fn)0x0042F6C0u;

static void apply_bomb(char *greenhouse) {
    char *state = AT(greenhouse, 0x68, char *);
    int k, columns = BOMB_COLUMNS, pots = BOMB_POTS;
    if (columns <= 0) return;
    for (k = 0; k < pots; ++k) {
        char *pot = state + 0x2188 + k * 0x5600;
        int row = k / columns, col = k % columns;
        if (!AT(pot, 0x38, unsigned char) || AT(pot, POT_HEALTH, int) <= 0) continue;
        apply_formula(greenhouse, col, row, plant_at(AT(greenhouse, 0x70, void *), 0, row, col));
    }
}

/* ------------------------------------------- treated plants: the highest price */

/* A visitor's purchase (0x435C70: the on-sale flag off, the sold flag on, one more plant sold,
   then the species' asking price P read twice: into the money earned, state + 0x34, at
   0x435CF2, and into the cash through 0x41ED70 at 0x435D12; then the visitor and the "+$" ring,
   which keeps only the stand's place).  The buy roll that chose the plant (0x436BE0) is over, so
   its chance and timing are the asking price's, as stock.  A plant with the RADIOACTIVE mark is
   paid its species' highest selling price instead, at both reads: the Breeding Guide's "Highest
   selling" with Max effects (the highest asking price a visitor still buys at with every effect at
   its best; max_sale_price.h), never less than P.  The second read clears the mark.  The extra
   nurseries' off-screen sales are this same code on their arranged pots. */
#define POT_FLOWER 0x50

static void remember_treated_sale(const char *pot, int paid);
static void forget_treated_sale(const char *pot);

static int __cdecl sale_price(char *pot, int asking, int sold) {
    int best, paid;
    if (AT(pot, POT_MARK, unsigned char) != RADIOACTIVE) {
        if (sold) forget_treated_sale(pot);      /* this pot's sold line is an untreated plant's now */
        return asking;
    }
    best = ms_plant_max_price(AT(pot, 0x4C, int), AT(pot, POT_FLOWER, int));
    paid = best > asking ? best : asking;
    if (sold) {
        AT(pot, POT_MARK, unsigned char) = 0;
        remember_treated_sale(pot, paid);
    }
    return paid;
}

/* ------------------------------------- treated plants: the price shown beside the set price */

/* The owner (2026-10-31): "put the 'treated' price beside the normal 'set' price", and "Only show
   the treated price in: The nursery; The window that pops up when you set prices; Not anywhere
   else" -- never in the greenhouses.  The number is sale_price's, the price a sale pays.
     * the nursery's bottom bar (0x437C40, y 539): a click on a plant for sale shows "Asking Price:
       $P" (0x4366F9 stores P at nursery + 8, edi = the pot's offset; 0x437CDC draws it), and each
       sold plant shows "Plant sold! Price: $P" (0x437E77, its pot from the nursery's sold list at
       +0x10, row and column, index +0x50).  For a treated plant "Treated: $M" follows the "$P",
       14 px after it in the same font and colour (PTfontsmall, 0x44CCD0's), kept left of x 798.
       A sold plant's mark is spent by the sale, so the sale remembers what it paid (the last 8,
       as the sold list): the line shows it while that pot still holds the plant sold;
     * the Set Price of Plant popup (0x42FFE0, for the greenhouse's selected pot, its row at
       +0x54 and column at +0x58): "Treated: $M" centred under its "Price: $" line, at the popup's
       y 130, M for the price being typed (0x40C770 on its field, +0x50, kept to 9999 as its OK). */

typedef int (__fastcall *money_text_fn)(void *strings, int edx, int value, int x, int y);
typedef int (__fastcall *text_width_fn)(void *font, int edx, const char *text, float scale);
typedef void (__fastcall *text_fn)(void *graphics, int edx, const char *text, int x, int y, unsigned int colour,
                                   int font);
typedef void *(__cdecl *getter_fn)(void);
typedef int (__fastcall *field_value_fn)(void *field, int edx);

static const money_text_fn money_text = (money_text_fn)0x0044CCD0u;     /* "$P" at (x, y) */
static const text_width_fn text_width = (text_width_fn)0x00402380u;
static const text_fn draw_text = (text_fn)0x004092A0u;
static const getter_fn graphics_get = (getter_fn)0x00407A90u;
static const getter_fn game_state = (getter_fn)0x0041FCD0u;
static const field_value_fn field_value = (field_value_fn)0x0040C770u;
#define MONEY_COLOUR (*(unsigned int *)0x0049054Cu)                      /* 0x44CCD0's colour */
#define POPUP_TEXT_COLOUR MONEY_COLOUR
#define TREATED_GAP 14
#define SCREEN_RIGHT 798
#define POPUP_TREATED_Y 130                 /* under "Price: $" (y 100, 21 px), above OK */
#define POPUP_MAX_PRICE 9999                /* the popup's OK keeps at most 9999 (0x430588) */
#define SOLD_MEMORY 8                       /* the nursery's sold list holds 8 */

typedef struct treated_sale {
    const char *pot;
    int foliage, flower, paid;
} treated_sale;
static treated_sale treated_sales[SOLD_MEMORY];
static int treated_sales_next = 0;

/* A sale in an extra nursery that is not on screen: its plants stand on the shown nursery's spots
   for the roll, and its sale is never in the shown sold list, so it leaves these alone. */
static int unseen_sale(void) {
    typedef int (__cdecl *selling_fn)(void);
    HMODULE extra = GetModuleHandleW(L"Extra Greenhouses.dll");
    selling_fn selling = extra ? (selling_fn)GetProcAddress(extra, "FtfpExtraNurseriesSelling") : NULL;
    return selling != NULL && selling();
}

static void forget_treated_sale(const char *pot) {
    int i;
    if (unseen_sale()) return;
    for (i = 0; i < SOLD_MEMORY; ++i) if (treated_sales[i].pot == pot) treated_sales[i].pot = NULL;
}

static void remember_treated_sale(const char *pot, int paid) {
    treated_sale *s = &treated_sales[treated_sales_next];
    if (unseen_sale()) return;
    s->pot = pot;
    s->foliage = AT(pot, 0x4C, int);
    s->flower = AT(pot, POT_FLOWER, int);
    s->paid = paid;
    treated_sales_next = (treated_sales_next + 1) % SOLD_MEMORY;
}

/* What the pot's sold plant was paid when it was treated, else 0. */
static int treated_sale_paid(const char *pot) {
    int i;
    for (i = 0; i < SOLD_MEMORY; ++i) {
        const treated_sale *s = &treated_sales[(treated_sales_next + SOLD_MEMORY - 1 - i) % SOLD_MEMORY];
        if (s->pot == pot && s->foliage == AT(pot, 0x4C, int) && s->flower == AT(pot, POT_FLOWER, int)) return s->paid;
    }
    return 0;
}

/* The treated price of a pot's live plant for an asking price, else 0 (not treated). */
static int treated_price(char *pot, int asking) {
    if (pot == NULL || !AT(pot, POT_PLANTED, unsigned char) || AT(pot, POT_FOLIAGE, int) == 0
        || AT(pot, POT_HEALTH, int) <= 0 || AT(pot, POT_MARK, unsigned char) != RADIOACTIVE) return 0;
    return sale_price(pot, asking, 0);
}

static void *game_font(void) {
    void **graphics = (void **)graphics_get();
    return graphics != NULL && *graphics != NULL ? AT(*graphics, 0x5C, void *) : NULL;
}

static int width_of(const char *text) {
    void *font = game_font();
    return font != NULL ? text_width(font, 0, text, 1.0f) : 0;
}

/* "Treated: $M", 0-terminated, in out[32]. */
static void treated_text(char *out, int price) {
    sprintf_s(out, 32, "Treated: $%d", price);
}

/* 0x44CCD0's "$P" at (x, y), then "Treated: $M" after it when M > 0. */
static void money_then_treated(void *strings, int value, int x, int y, int treated) {
    char money[32], text[32];
    void *graphics;
    int at, w;
    money_text(strings, 0, value, x, y);
    if (treated <= 0 || (graphics = graphics_get()) == NULL) return;
    /* 0x44CCD0 moves "$P" left by 12, 16 or 20 px from 10, 100 or 1000 million (unsigned). */
    if ((unsigned int)value >= 1000000000u) x -= 20;
    else if ((unsigned int)value >= 100000000u) x -= 16;
    else if ((unsigned int)value >= 10000000u) x -= 12;
    sprintf_s(money, sizeof money, "$%d", value);
    treated_text(text, treated);
    w = width_of(text);
    at = x + width_of(money) + TREATED_GAP;
    if (at + w > SCREEN_RIGHT) at = SCREEN_RIGHT - w;
    draw_text(graphics, 0, text, at, y, MONEY_COLOUR, 0);
}

#define NURSERY_STATE(n) AT(n, 0xA3C, char *)
static int asking_offset = -1;                  /* the clicked plant's pot, as an offset from the first pot */
static int asking_foliage = 0, asking_flower = 0;

static void __cdecl on_asking_pick(char *nursery, int offset) {
    char *state = NURSERY_STATE(nursery), *pot;
    asking_offset = -1;
    if (state == NULL || offset < 0 || offset >= NURSERY_SPOTS * 0x5600) return;
    pot = state + 0x2188 + offset;
    asking_offset = offset;
    asking_foliage = AT(pot, POT_FOLIAGE, int);
    asking_flower = AT(pot, POT_FLOWER, int);
}

static void __cdecl on_asking_draw(void *strings, int value, int x, int y, char *nursery) {
    int treated = 0;
    __try {
        char *state = NURSERY_STATE(nursery);
        if (state != NULL && asking_offset >= 0) {
            char *pot = state + 0x2188 + asking_offset;
            if (AT(pot, POT_FOLIAGE, int) == asking_foliage && AT(pot, POT_FLOWER, int) == asking_flower)
                treated = treated_price(pot, value);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        treated = 0;
    }
    money_then_treated(strings, value, x, y, treated);
}

static void __cdecl on_sold_draw(void *strings, int value, int x, int y, char *nursery) {
    int treated = 0;
    __try {
        char *state = NURSERY_STATE(nursery);
        int i = AT(nursery, 0x50, int);
        if (state != NULL && i >= 0 && i < SOLD_MEMORY) {
            int row = AT(nursery, 0x10 + i * 8, int), col = AT(nursery, 0x14 + i * 8, int);
            if (row >= 0 && row < 3 && col >= 0 && col < 5) treated = treated_sale_paid(state + 0x2188 + (row * 5 + col) * 0x5600);
        }
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        treated = 0;
    }
    money_then_treated(strings, value, x, y, treated);
}

/* The Set Price of Plant popup's overlay (its vtable's +0x1C, stock the empty 0x416730). */
static void __fastcall price_popup_overlay(char *popup) {
    __try {
        char *state = (char *)game_state(), *pot;
        void *graphics = graphics_get(), *field = AT(popup, 0x50, void *);
        int row = AT(popup, 0x54, int), col = AT(popup, 0x58, int), asking, treated, w;
        char text[32];
        if (state == NULL || graphics == NULL || field == NULL || row < 0 || row >= 3 || col < 0 || col >= 5) return;
        pot = state + 0x2188 + (row * 5 + col) * 0x5600;
        asking = field_value(field, 0);
        if (asking > POPUP_MAX_PRICE) asking = POPUP_MAX_PRICE;
        if (asking < 0) asking = 0;
        treated = treated_price(pot, asking);
        if (treated <= 0) return;
        treated_text(text, treated);
        w = width_of(text);
        draw_text(graphics, 0, text, AT(popup, 0x14, int) + (AT(popup, 0x1C, int) - AT(popup, 0x14, int) - w) / 2,
                  AT(popup, 0x18, int) + POPUP_TREATED_Y, POPUP_TEXT_COLOUR, 0);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
    }
}

/* The chemical-use switch's new chemicals (the dose is already spent, stock order). */
static void __cdecl apply_chemical(char *greenhouse, int col, int row, char *plant, int id) {
    switch (id) {
    case FORMULA_ID: apply_formula(greenhouse, col, row, plant); break;
    case REVIVAL_ID: apply_revival(greenhouse, col, row, plant); break;
    case REVITA_ID: apply_revita(greenhouse, col, row); break;
    case BOMB_ID: apply_bomb(greenhouse); break;
    default: break;
    }
}

/* After a pot's pollination (0x4240A0's tail, hooked by "Unused Flowers.dll"):
   * a seed with one of the new flowers gets its Legendary (prismatic) art;
   * the seeds the game held back (it gives 5, 4 or 3, or 1 if the plant is
     infested, by counting 0-2 or 4 seeds as used) are kept in +0x7C, the
     record's "seed bonus" that no stock code writes, so the formula can give
     them back.  The stock count subtracted +0x7C, so it is added back first. */
static void __cdecl on_pollinated(char *pot) {
    int held_back = AT(pot, 0x94, int);
    if (AT(pot, POT_SEEDS_HELD_BACK, int) == FORMULA_SEEDS) held_back = 0;     /* given the formula: all 5 */
    else if (held_back != 4) held_back += AT(pot, POT_SEEDS_HELD_BACK, int);
    AT(pot, 0x94, int) = held_back;
    AT(pot, POT_SEEDS_HELD_BACK, int) = held_back;
    if (AT(pot, 0x68, int) >= FIRST_NEW_FLOWER && AT(pot, 0x64, int) >= 1 && AT(pot, 0x64, int) <= FOLIAGES) {
        AT(pot, 0x70, int) = LEGENDARY_FRAME_BASE + AT(pot, 0x64, int);
        AT(pot, 0x74, int) = LEGENDARY_TRASH;
    }
}

/* ------------------------------------------------------------- seed boxes */

/* "Extra Seed Boxes.dll": the boxes themselves, and its save events. */
typedef struct ftfp_box_events {
    int version;
    void (__cdecl *save)(char *state, int slot);
    void (__cdecl *load)(const char *state, int slot);
    void (__cdecl *remove)(int slot);
    void (__cdecl *new_game)(void);
    int (__cdecl *owned)(int box);
    void (__cdecl *set_owned)(int box, int value);
} ftfp_box_events;
typedef const ftfp_box_events *(__stdcall *boxes_startup_fn)(void);

static const ftfp_box_events *boxes = NULL;

/* The boxes this "Extra Seed Boxes.dll" knows: version 1 the Fourth-Sixth, version 2 all six. */
static int box_count(void) { return boxes == NULL ? 0 : boxes->version >= 2 ? EXTRA_BOXES : 3; }

/* The boxes bought, in order: a box counts only when every box before it is owned. */
static int boxes_bought(void) {
    int n = 0;
    while (n < box_count() && boxes->owned(n)) ++n;
    return n;
}

/* ----------------------------------------------------------------- strings */

static const char LEGENDARY_TITLE[] = "Legendary Seeds\n";
static const char LEGENDARY_DESC[] =
    "These ultra-rare seeds were only recently\nrediscovered on Isola and require the\nbest of care to survive.";
static const char FORMULA_TITLE[] = "Radioactive Plant Formula\n";
static const char FORMULA_DESC[] =
    "Causes maximum flower and plant growth\nand restores full health to plants.\nNo more dead leaves! Always 5 seeds! Allows\ntreated plants to sell at max price, regardless\nof their set value. Contains 3 doses.\n";
static const char FORMULA_NAME[] = "Radioactive Plant Formula";
/* The owner's names and descriptions (docs/revival-potion-spec.md), wrapped as the formula's. */
static const char REVIVAL_TITLE[] = "Revival Potion\n";
static const char REVIVAL_DESC[] =
    "This magical potion instantly revives\ndead plants and restores them to full\nhealth. Contains 3 doses.\n";
static const char REVIVAL_NAME[] = "Revival Potion";
static const char REVITA_TITLE[] = "Revita-Seed\n";
static const char REVITA_DESC[] =
    "Revitalizes depleted plants so they\ncan produce more seeds.\nContains 3 doses.\n";
static const char REVITA_NAME[] = "Revita-Seed";
static const char BOMB_TITLE[] = "Radioactive Plant Formula Bomb\n";
static const char BOMB_DESC[] =
    "The Radioactive Plant Formula for\nevery plant in the greenhouse.\nAllows treated plants to sell at max\nprice, regardless of their set value.\nContains 3 doses.\n";
static const char BOMB_NAME[] = "Radioactive Plant Formula Bomb";
static const char BOX_TITLE[] = "Extra Seed Box";
static const wchar_t *const BOX_NAMES[EXTRA_BOXES] = { L"Fourth", L"Fifth", L"Sixth", L"Seventh", L"Eighth", L"Ninth" };

static volatile unsigned char building_legendary = 0;     /* a Legendary dialog is being built */
static volatile unsigned char building_chem = 0;          /* the new chemical (36-38) whose dialog is being built */
static volatile unsigned char upgrade_dialog = 0;         /* a dialog opened from the Upgrades view is up */

/* ------------------------------------------------------------- store view */

static int upgrades_view = 0;
static int link_hover = 0;
static int hover_x = -1, hover_y = -1;
#define TIP_FORMULA LEGENDARY_COUNT
#define TIP_REVIVAL (LEGENDARY_COUNT + 1)
#define TIP_REVITA (LEGENDARY_COUNT + 2)
#define TIP_BOMB (LEGENDARY_COUNT + 3)
#define TIP_BOXES (LEGENDARY_COUNT + 4)        /* the one Extra Seed Box item */
#define TIPS (TIP_BOXES + 1)
static char *tips[TIPS];
static char tip_text[TIPS][64];

#define LINK_X 128                 /* the link's frame is 64 x 17, centred at (160, 281) on the bricks */
#define LINK_Y 273
#define LINK_W 64
#define LINK_H 17
static const RECT PLATE = { 462, 540, 574, 600 };     /* the bottom bar's "Supplies" plate */

static int inside(const RECT *r, int x, int y) { return x >= r->left && x <= r->right && y >= r->top && y <= r->bottom; }

/* A tooltip control (0x409870) is a 0x10-byte shell around its body (+0xC).  The body takes every
   mouse move itself (0x409D70): over its rect (+0x10 left, +0x14 top, +0x18 right, +0x1C bottom,
   inclusive) it is hovered (+0x3A), anywhere else not, and the screen draws every hovered body that
   has text (0x40B540 -> 0x409E10 -> 0x409B70).  Nothing reads the shell's +8, so a tooltip is hidden
   by emptying its rect (no point is ever in it) and clearing its hover; shown, it gets its rect back. */
#define TIP_BODY 0x0C
#define BODY_RECT 0x10
#define BODY_HOVER 0x3A
#define TIP_NOWHERE 0x7FFF

static RECT body_rect(const char *tip) {
    const char *body = AT(tip, TIP_BODY, const char *);
    RECT r;
    r.left = AT(body, BODY_RECT + 0, int);
    r.top = AT(body, BODY_RECT + 4, int);
    r.right = AT(body, BODY_RECT + 8, int);
    r.bottom = AT(body, BODY_RECT + 12, int);
    return r;
}

__declspec(noinline) static void tip_place(char *tip, const RECT *r, int shown) {
    char *body;
    if (tip == NULL) return;
    AT(tip, 8, unsigned char) = (unsigned char)shown;
    body = AT(tip, TIP_BODY, char *);
    if (body == NULL) return;
    AT(body, BODY_RECT + 0, int) = shown ? r->left : TIP_NOWHERE;
    AT(body, BODY_RECT + 4, int) = shown ? r->top : TIP_NOWHERE;
    AT(body, BODY_RECT + 8, int) = shown ? r->right : -TIP_NOWHERE;
    AT(body, BODY_RECT + 12, int) = shown ? r->bottom : -TIP_NOWHERE;
    if (!shown) AT(body, BODY_HOVER, unsigned char) = 0;
}

static RECT seed_rect(int i) { RECT r = { 598 + 60 * i, 290, 648 + 60 * i, 355 }; return r; }
static const RECT FORMULA_RECT = { 610, 63, 655, 115 };
/* The chemical shelf's next two places, 57 px apart as the store's shelves are. */
#define REVIVAL_X (598 + 57)
#define REVITA_X (598 + 2 * 57)
static const RECT REVIVAL_RECT = { REVIVAL_X + 12, 63, REVIVAL_X + 57, 115 };
static const RECT REVITA_RECT = { REVITA_X + 12, 63, REVITA_X + 57, 115 };
/* The bomb under the formula, on the shelf's second row (61 px down, as the stock shelves). */
#define BOMB_X 598
#define BOMB_Y (55 + 61)
static const RECT BOMB_RECT = { BOMB_X + 12, BOMB_Y + 8, BOMB_X + 57, BOMB_Y + 60 };
static const RECT LINK_RECT = { LINK_X - 2, LINK_Y - 2, LINK_X + LINK_W + 2, LINK_Y + LINK_H + 2 };
static const RECT BOX_RECT = { BOX_X + 10, BOX_Y + 2, BOX_X + 67, BOX_Y + 63 };

/* ------------------------------------------------------------ time warp */

/* The Time Warp setting ships "Time Warp.ini" beside this DLL.  The item sits
   on the Upgrades view's empty Nursery shelf; its picture is frame 26 (row 13)
   of the chemicals sheet this DLL already extends.  Clicking it asks for the
   hours in a Windows popup, confirms, charges $500 and moves every live pot's
   time stamp back that far, then runs the game's own plant update (0x41D810,
   the call the Options screen makes), exactly as if the player had been away:
   the catch-up has no cap.  The seed shop's restock time (state+0x5A0) and
   the Sundial's start (state+0x30) move back too.  Once the update has run,
   an OK box says the hours, age units and price. */
#define WARP_PRICE 500
#define WARP_FRAME 26                       /* row 13: rows 10-12 are chemicals 37-39 */
#define WARP_X 300
#define WARP_Y 296
#define S_CASH 0x217C
#define S_SPEED 0x534
#define S_RESTOCK 0x5A0
#define S_STARTED 0x30
#define POTS 15
#define POT(state, k) ((state) + 0x2188 + (k) * 0x5600)
typedef unsigned int (__cdecl *mono_clock_fn)(void);
typedef void (__fastcall *plants_update_fn)(void *state, int edx);
static const mono_clock_fn mono_clock = (mono_clock_fn)0x00403430u;
static const plants_update_fn update_plants = (plants_update_fn)0x0041D810u;
static const RECT WARP_RECT = { WARP_X, WARP_Y, WARP_X + 64, WARP_Y + 64 };
static int warp_on = 0;
static char *warp_tip = NULL;
static char warp_tip_text[64];

static void time_warp(char *scene) {
    char *state = SCENE_STATE(scene);
    wchar_t text[256];
    unsigned int now, dt;
    int numbers[3];
    int hours, k, live, speed, cost = price(WARP_PRICE);
    if (state == NULL) return;
    if (AT(state, S_SPEED, int) > 100) {
        tw_tell(L"Time is stopped. Resume it in Time Controls or Options, then warp.");
        return;
    }
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost) {        /* the game's cash is unsigned (0x430D13) */
        tw_tell(L"You can't afford to buy this yet! A Time Warp costs $500.");
        return;
    }
    numbers[0] = cost;
    if (!ftfp_counted_w(L"Costs $%d. Your plants grow, ripen seeds and need water, and the seed shop restocks if due, "
                        L"as if you had been away.", numbers, 1, text, 256)) {
        swprintf_s(text, 256, L"Costs $%d. Your plants grow, ripen seeds and need water, and the seed shop "
                   L"restocks if due, as if you had been away.", cost);
    }
    hours = tw_ask_hours(text);
    if (hours <= 0) return;
    numbers[0] = hours;
    numbers[1] = cost;
    numbers[2] = hours;
    if (!ftfp_counted_w(L"Warp %d {%1: one=hour | other=hours} for $%d?\n\nYour plants will age %d {%3: one=hour | "
                        L"other=hours}, as if you had been away that long. This cannot be undone.", numbers, 3, text, 256)) {
        swprintf_s(text, 256, L"Warp %d hour%s for $%d?\n\nYour plants will age %d hour%s, as if you had been "
                   L"away that long. This cannot be undone.", hours, hours == 1 ? L"" : L"s", cost, hours,
                   hours == 1 ? L"" : L"s");
    }
    if (!tw_confirm(text)) return;
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost) return;
    add_cash(state, 0, -cost);
    play_sound(SCENE_SOUND(scene), 0, SOUND_BUTTON);
    /* Time Controls' 10x (1) is no stock speed: the time so far is played at it (as Options does before
       a speed change), then the hours at Normal, as time away does after a load; 10x goes on after. */
    live = AT(state, S_SPEED, int);
    speed = live == 2 || live == 10 || live == 15 ? live : 10;
    if (speed != live) {
        if (AT(state, S_STARTED, int) != 0) update_plants(state, 0);
        AT(state, S_SPEED, int) = speed;
    }
    now = mono_clock();
    dt = (unsigned int)hours * 3600u;
    for (k = 0; k < POTS; ++k) {
        char *pot = POT(state, k);
        unsigned int stamp = AT(pot, 0x04, unsigned int);
        if (AT(pot, 0x4C, int) == 0 || stamp == 0 || AT(pot, 0x24, int) <= 0) continue;
        if (stamp > now) stamp = now;                  /* a fresh seed's stamp is a second ahead */
        AT(pot, 0x04, unsigned int) = stamp - dt;
    }
    {   /* "Extra Greenhouses.dll" (its own setting): the same for its pots. */
        typedef void (__cdecl *extra_warp_fn)(unsigned int dt, unsigned int now);
        HMODULE extra = GetModuleHandleW(L"Extra Greenhouses.dll");
        extra_warp_fn extra_warp = extra ? (extra_warp_fn)GetProcAddress(extra, "FtfpExtraGreenhousesWarp") : NULL;
        if (extra_warp != NULL) extra_warp(dt, now);
    }
    AT(state, S_RESTOCK, unsigned int) -= dt;          /* the greenhouse's next 3-s check restocks if due */
    if (AT(state, S_STARTED, unsigned int) > dt) AT(state, S_STARTED, unsigned int) -= dt;
    update_plants(state, 0);
    AT(state, S_SPEED, int) = live;
    /* One age unit per 60 x speed seconds, and the catch-up has no cap: every unit of dt was played. */
    tw_done(hours, dt / (60u * (unsigned int)speed),
            L"age unit", cost,
            L"Time Warp done: %d {%1: one=hour | other=hours} played (%d {%2: one=age unit | other=age units}). "
            L"$%d paid.");
}

/* ------------------------------------------------------------ add money */

/* The Add Money setting ships "Add Money.ini" beside this DLL.  A pile of
   gold coins (frame 28, row 14 of the chemicals sheet) sits beside the Time
   Warp clock: $950, or $0 with Free upgrades, then +$1,000, any number of
   times.  Both go through the game's own cash function (0x41ED70), which
   keeps the cash between $0 and $4,000,000,000 (the double at 0x467F78). */
#define MONEY_PRICE 950
#define MONEY_GAIN 1000
#define MONEY_FRAME 28                      /* row 14 */
#define MONEY_X 370
#define MONEY_Y 296
static const RECT MONEY_RECT = { MONEY_X, MONEY_Y, MONEY_X + 64, MONEY_Y + 64 };
static int money_on = 0;
static char *money_tip = NULL;
static char money_tip_text[64];

static void add_money(char *scene) {
    char *state = SCENE_STATE(scene);
    wchar_t text[128];
    int cost = price(MONEY_PRICE);
    if (state == NULL) return;
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost) {
        tw_tell_as(L"Add $1,000", L"You can't afford to buy this yet! +$1,000 costs $950.");
        return;
    }
    swprintf_s(text, 128, L"Buy +$1,000 for $%d?", cost);
    if (!tw_confirm_as(L"Add $1,000", text)) return;
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost) return;
    add_cash(state, 0, -cost);
    add_cash(state, 0, MONEY_GAIN);
    play_sound(SCENE_SOUND(scene), 0, SOUND_BUTTON);
}

/* ------------------------------------------- extra greenhouses and nurseries */

/* "Extra Greenhouses.dll" (the 5 extra greenhouses and 5 extra nurseries
   settings) sells Greenhouses 2-6 and Nurseries 2-6 here: two items, each
   bought in order like the Extra Seed Boxes, $10,000 each ($0 with Free
   upgrades), through the same Yes / No as Add Money, with the stock tick once
   all five are owned.  The greenhouse stands on the tool shelf beside the seed
   boxes: a small, opaque greenhouse the size of the shelf's tools (row 15,
   frame 30, of this mod's chemicals sheet, made from the game's greenhouse2.png
   by scripts/build_plant_upgrades_assets.py), drawn at scale 1.  It used to be
   the game's greenhouse1.png (sprite 0xC2), a 157 x 207 garden picture with
   soft, see-through edges: the 0.29 passed here does not shrink it, so it
   came out full size across three shelves.  The game's sprite table has one
   spare record, which the Upgrades link uses, so the icon shares this mod's
   chemicals sheet as the Time Warp clock and Add Money's coins do.  The
   nursery stands on the Nursery shelf beside Add Money: the game's own golden
   pot (goldpot.png, the nursery's display), pre-scaled to the clock's and the
   coins' visible height (row 20, frame 40, of the chemicals sheet), drawn at
   scale 1.  It used to be sprite 0x2C with a scale of 0.84, which the store's
   draw ignores, so it came out at its full 76 x 64, taller than its neighbours.
   An item shows only while its setting is on (its Owned export says -1 when
   it is off). */
#define EXTRA_PRICE 10000
#define EXTRA_COUNT 5
#define EXTRA_ITEMS 2
typedef int (__cdecl *extra_fn)(void);

typedef struct extra_item {
    const char *title;
    const wchar_t *caption, *all_owned, *too_poor, *confirm;
    const char *owned_export, *buy_export;
    int sprite, frame, x, y;               /* the picture's top left */
    float scale;
    int shadow_x, shadow_y, tick_x, tick_y;
    RECT rect;
} extra_item;

#define GREENHOUSE_FRAME 30                 /* row 15 of the chemicals sheet: rows 13 and 14 are Time Warp and Add Money */
#define NURSERY_FRAME 40                    /* row 20: the golden pot, 52 px tall as the clock beside it */
#define NURSERY_X 449                       /* the pot's art at 453-514 x 305-356, centred where the full-size one was */
#define NURSERY_Y 296

static const extra_item EXTRA_ITEM[EXTRA_ITEMS] = {
    /* The picture's visible part is x 414..451, y 58..111 (its 70 x 70 cell at 404, 50): on the shelf line
       as the seed boxes beside it (x 468 on), inside the click rectangle.  Shadow and tick under its middle. */
    { "Extra Greenhouse", L"Extra Greenhouse", L"You already have all five extra greenhouses!",
      L"You can't afford to buy this yet! An extra greenhouse costs $10,000.",
      L"Buy Greenhouse %d for $%d?\n\nIt has 15 empty pots. The arrows on the greenhouse screen lead to it.",
      "FtfpExtraGreenhousesOwned", "FtfpExtraGreenhousesBuy", SHEET_CHEMICALS, GREENHOUSE_FRAME, 404, 50, 1.0f,
      408, 80, 403, 72, { 404, 52, 461, 113 } },
    { "Extra Nursery", L"Extra Nursery", L"You already have all five extra nurseries!",
      L"You can't afford to buy this yet! An extra nursery costs $10,000.",
      L"Buy Nursery %d for $%d?\n\nIt holds 15 more plants for sale. The arrows on the nursery screen lead to it.",
      "FtfpExtraNurseriesOwned", "FtfpExtraNurseriesBuy", SHEET_CHEMICALS, NURSERY_FRAME, NURSERY_X, NURSERY_Y, 1.0f,
      NURSERY_X + 0x19, NURSERY_Y + 0x1E, NURSERY_X + 19, NURSERY_Y + 22, { 453, 305, 514, 356 } },
};
static extra_fn extra_owned[EXTRA_ITEMS], extra_buy[EXTRA_ITEMS];
static char *extra_tip[EXTRA_ITEMS];
static char extra_tip_text[EXTRA_ITEMS][64];

static int extra_on(int i) { return extra_owned[i] != NULL && extra_owned[i]() >= 0; }

static void extra_tip_set(int i) {
    int owned = extra_owned[i]();
    if (owned >= EXTRA_COUNT) sprintf_s(extra_tip_text[i], 64, "%s\nSold out", EXTRA_ITEM[i].title);
    else sprintf_s(extra_tip_text[i], 64, "%s %i of %i\nPrice: $ %i", EXTRA_ITEM[i].title, owned + 1, EXTRA_COUNT,
                   price(EXTRA_PRICE));
}

static void buy_extra(char *scene, int i) {
    char *state = SCENE_STATE(scene);
    wchar_t text[256];
    int owned, cost = price(EXTRA_PRICE);
    if (state == NULL || !extra_on(i)) return;
    owned = extra_owned[i]();
    if (owned >= EXTRA_COUNT) {
        tw_tell_as(EXTRA_ITEM[i].caption, EXTRA_ITEM[i].all_owned);
        return;
    }
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost) {
        tw_tell_as(EXTRA_ITEM[i].caption, EXTRA_ITEM[i].too_poor);
        return;
    }
    swprintf_s(text, 256, EXTRA_ITEM[i].confirm, owned + 2, cost);
    if (!tw_confirm_as(EXTRA_ITEM[i].caption, text)) return;
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost || extra_owned[i]() != owned) return;
    add_cash(state, 0, -cost);
    extra_buy[i]();
    play_sound(SCENE_SOUND(scene), 0, SOUND_BUTTON);
    extra_tip_set(i);
    if (extra_tip[i] != NULL) tooltip_text(extra_tip[i], 0, extra_tip_text[i], TOOLTIP_COLOUR, 0, 0);
}

static void load_extras(void) {
    HMODULE module = GetModuleHandleW(L"Extra Greenhouses.dll");
    int i;
    if (module == NULL) return;
    for (i = 0; i < EXTRA_ITEMS; ++i) {
        extra_fn owned = (extra_fn)GetProcAddress(module, EXTRA_ITEM[i].owned_export);
        extra_fn buy = (extra_fn)GetProcAddress(module, EXTRA_ITEM[i].buy_export);
        if (owned != NULL && buy != NULL) {
            extra_owned[i] = owned;
            extra_buy[i] = buy;
        }
    }
}

#include "auto_upgrades.h"            /* Automatic Sprinklers and the Auto-Healer */
#include "../ftfp_chem_slots/chem_slots_file.h"
#include "chem_slots_link.h"          /* Extra Chemical Slots (its own DLL and setting) */
#include "muta_chemicals.h"           /* Muta-Flower and Muta-Foliage */

/* ------------------------------------------------------- the extra seed boxes */

/* One "Extra Seed Box" item sells the Fourth to Ninth Seed Box in order, through the same Yes / No
   as the Extra Greenhouse and Extra Nursery (the stock purchase dialog sold one box per item, which
   needs one shelf place per box), with the stock tick once all are owned.  Beside an older Seed
   Boxes DLL (version 1) it sells the Fourth-Sixth only. */
static char *box_tip_text(void) {
    char *text = tip_text[TIP_BOXES];
    int bought = boxes_bought(), all = box_count();
    if (bought >= all) sprintf_s(text, 64, "%s\nSold out", BOX_TITLE);
    else sprintf_s(text, 64, "%s %i of %i\nPrice: $ %i", BOX_TITLE, bought + 1, all, price(BOX_PRICE));
    return text;
}

static void buy_box(char *scene) {
    char *state = SCENE_STATE(scene);
    wchar_t text[256];
    int bought, all = box_count(), cost = price(BOX_PRICE);
    if (state == NULL || all == 0) return;
    bought = boxes_bought();
    if (bought >= all) {
        tw_tell_as(L"Extra Seed Box", all == EXTRA_BOXES ? L"You already have all six extra seed boxes!"
                                                         : L"You already have all three extra seed boxes!");
        return;
    }
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost) {
        tw_tell_as(L"Extra Seed Box", L"You can't afford to buy this yet! An extra seed box costs $1,000.");
        return;
    }
    swprintf_s(text, 256, L"Buy the %s Seed Box for $%d?\n\nEven more space for your seeds! It opens a 40-seed "
               L"drawer in Seed Storage (Boxes %s).", BOX_NAMES[bought], cost, bought < 3 ? L"4-6" : L"7-9");
    if (!tw_confirm_as(L"Extra Seed Box", text)) return;
    if (AT(state, S_CASH, unsigned int) < (unsigned int)cost || boxes_bought() != bought) return;
    add_cash(state, 0, -cost);
    boxes->set_owned(bought, 1);
    play_sound(SCENE_SOUND(scene), 0, SOUND_BUTTON);
    if (tips[TIP_BOXES] != NULL) tooltip_text(tips[TIP_BOXES], 0, box_tip_text(), TOOLTIP_COLOUR, 0, 0);
}

/* The stock items' tooltips (scene slots 6-53, made and retexted by the store's 0x446D40, which keeps
   their rect): hidden on the Upgrades view, their own rect kept here to give back on the stock view.
   Run on every switch and every frame of the Upgrades view, so one the store makes or remakes while
   it is up is hidden before the screen draws its tooltips. */
#define STOCK_TIP_FIRST 6
#define STOCK_TIP_LAST 53
static char *stock_tip[STOCK_TIP_LAST + 1];
static RECT stock_tip_rect[STOCK_TIP_LAST + 1];

__declspec(noinline) static void place_stock_tips(char *scene, int shown) {
    int slot;
    for (slot = STOCK_TIP_FIRST; slot <= STOCK_TIP_LAST; ++slot) {
        char *tip = SCENE_TOOLTIP(scene, slot);
        RECT now;
        if (tip == NULL || AT(tip, TIP_BODY, char *) == NULL) continue;
        now = body_rect(tip);
        if (now.left <= now.right && now.top <= now.bottom) {        /* its own rect: keep it */
            stock_tip[slot] = tip;
            stock_tip_rect[slot] = now;
        }
        if (stock_tip[slot] != tip) continue;                          /* never seen with a rect */
        tip_place(tip, &stock_tip_rect[slot], shown);
    }
}

static RECT tip_rect(int i) {
    return i < LEGENDARY_COUNT ? seed_rect(i) : i == TIP_FORMULA ? FORMULA_RECT : i == TIP_REVIVAL ? REVIVAL_RECT
           : i == TIP_REVITA ? REVITA_RECT : i == TIP_BOMB ? BOMB_RECT : BOX_RECT;
}

static void set_tooltips(char *scene) {
    int i;
    place_stock_tips(scene, !upgrades_view);
    for (i = 0; i < TIPS; ++i) {
        int shown = i < LEGENDARY_COUNT ? (legendary[i].present & 0xFF) : i < TIP_BOXES ? 1 : box_count() > 0;
        RECT r = tip_rect(i);
        if (tips[i] == NULL) continue;
        if (i == TIP_BOXES && box_count() > 0) tooltip_text(tips[i], 0, box_tip_text(), TOOLTIP_COLOUR, 0, 0);
        tip_place(tips[i], &r, upgrades_view && shown);
    }
    tip_place(warp_tip, &WARP_RECT, upgrades_view);
    tip_place(money_tip, &MONEY_RECT, upgrades_view);
    for (i = 0; i < EXTRA_ITEMS; ++i) {
        if (extra_tip[i] == NULL) continue;
        extra_tip_set(i);
        tooltip_text(extra_tip[i], 0, extra_tip_text[i], TOOLTIP_COLOUR, 0, 0);
        tip_place(extra_tip[i], &EXTRA_ITEM[i].rect, upgrades_view);
    }
    auto_set_tips(upgrades_view);
    chem_set_tip(upgrades_view);
    muta_set_tips(upgrades_view);
}

static char *make_tooltip(char *scene, int id, const RECT *r, const char *text) {
    char *tip = (char *)game_new(0x10);
    if (tip == NULL) return NULL;
    tooltip_ctor(tip, 0, id, r, scene, text, TOOLTIP_FONT, 0, 0);
    add_control(scene, 0, tip);
    return tip;
}

static void make_tooltips(char *scene) {
    int i;
    if (tips[0] != NULL) return;
    for (i = 0; i < TIPS; ++i) {
        RECT r = tip_rect(i);
        char *tip = (char *)game_new(0x10);
        if (tip == NULL) return;
        if (i < LEGENDARY_COUNT) sprintf_s(tip_text[i], sizeof tip_text[i], "%sPrice: $ %i", LEGENDARY_TITLE, price(LEGENDARY_PRICE));
        else if (i == TIP_FORMULA) sprintf_s(tip_text[i], sizeof tip_text[i], "%sPrice: $ %i", FORMULA_TITLE, price(FORMULA_PRICE));
        else if (i == TIP_REVIVAL) sprintf_s(tip_text[i], sizeof tip_text[i], "%sPrice: $ %i", REVIVAL_TITLE, price(REVIVAL_PRICE));
        else if (i == TIP_REVITA) sprintf_s(tip_text[i], sizeof tip_text[i], "%sPrice: $ %i", REVITA_TITLE, price(REVITA_PRICE));
        else if (i == TIP_BOMB) sprintf_s(tip_text[i], sizeof tip_text[i], "%sPrice: $ %i", BOMB_TITLE, price(BOMB_PRICE));
        else if (box_count() > 0) box_tip_text();
        else sprintf_s(tip_text[i], sizeof tip_text[i], "%s", BOX_TITLE);
        tooltip_ctor(tip, 0, 54 + i, &r, scene, tip_text[i], TOOLTIP_FONT, 0, 0);
        add_control(scene, 0, tip);
        tips[i] = tip;
    }
    if (warp_on && warp_tip == NULL) {
        sprintf_s(warp_tip_text, sizeof warp_tip_text, "Time Warp\nPrice: $ %i", price(WARP_PRICE));
        if ((warp_tip = make_tooltip(scene, 54 + TIPS, &WARP_RECT, warp_tip_text)) == NULL) return;
    }
    if (money_on && money_tip == NULL) {
        sprintf_s(money_tip_text, sizeof money_tip_text, "Add $1,000\nPrice: $ %i", price(MONEY_PRICE));
        money_tip = make_tooltip(scene, 55 + TIPS, &MONEY_RECT, money_tip_text);
    }
    for (i = 0; i < EXTRA_ITEMS; ++i) {
        if (!extra_on(i) || extra_tip[i] != NULL) continue;
        extra_tip_set(i);
        extra_tip[i] = make_tooltip(scene, 56 + TIPS + i, &EXTRA_ITEM[i].rect, extra_tip_text[i]);
    }
    auto_make_tips(scene);
    chem_make_tip(scene);
    muta_make_tips(scene);
}

static void switch_view(char *scene, int on) {
    upgrades_view = on;
    link_hover = 0;
    set_tooltips(scene);
}

/* activate(1) on entering the store, activate(0) on leaving: always the stock view first. */
static void __cdecl on_activate(char *scene, int on) {
    make_tooltips(scene);
    switch_view(scene, 0);
    (void)on;
}

/* Called at the top of the store's item drawing; 1 = the Upgrades view was drawn instead. */
static int __cdecl on_draw(char *scene) {
    void *mgr = SCENE_SPRITES(scene);
    int i;
    if (!upgrades_view) {
        draw_sprite(mgr, 0, LINK_SPRITE, link_hover ? 1 : 0, LINK_X, LINK_Y, 1.0f, 100, 1);
        return 0;
    }
    place_stock_tips(scene, 0);
    for (i = 0; i < LEGENDARY_COUNT; ++i) {
        int x = 602 + 57 * i;
        if (!(legendary[i].present & 0xFF)) continue;
        draw_shadow(mgr, 0, SHEET_SHADOW, x + 5, 320, 1.0f, 100);
        draw_sprite(mgr, 0, SHEET_SEEDS, legendary[i].frame, x, 315, 1.0f, 100, 1);
    }
    draw_shadow(mgr, 0, SHEET_SHADOW, 598 + 0x19, 55 + 0x1E, 1.0f, 100);
    draw_sprite(mgr, 0, SHEET_CHEMICALS, 2 * FORMULA_ID - 54, 598, 55, 1.0f, 100, 1);
    draw_shadow(mgr, 0, SHEET_SHADOW, REVIVAL_X + 0x19, 55 + 0x1E, 1.0f, 100);
    draw_sprite(mgr, 0, SHEET_CHEMICALS, 2 * REVIVAL_ID - 54, REVIVAL_X, 55, 1.0f, 100, 1);
    draw_shadow(mgr, 0, SHEET_SHADOW, REVITA_X + 0x19, 55 + 0x1E, 1.0f, 100);
    draw_sprite(mgr, 0, SHEET_CHEMICALS, 2 * REVITA_ID - 54, REVITA_X, 55, 1.0f, 100, 1);
    draw_shadow(mgr, 0, SHEET_SHADOW, BOMB_X + 0x19, BOMB_Y + 0x1E, 1.0f, 100);
    draw_sprite(mgr, 0, SHEET_CHEMICALS, 2 * BOMB_ID - 54, BOMB_X, BOMB_Y, 1.0f, 100, 1);
    if (box_count() > 0) {                   /* where the stock store draws its first seed box */
        draw_shadow(mgr, 0, SHEET_SHADOW, BOX_X + 0x19, BOX_Y + 0x1E, 1.0f, 100);
        draw_sprite(mgr, 0, SHEET_TOOLS, BOX_FRAME, BOX_X, BOX_Y, 1.0f, 100, 1);
        if (boxes_bought() >= box_count()) draw_shadow(mgr, 0, SHEET_TICK, BOX_X + 19, BOX_Y + 22, 1.0f, 100);
    }
    if (warp_on) {
        draw_shadow(mgr, 0, SHEET_SHADOW, WARP_X + 0x19, WARP_Y + 0x1E, 1.0f, 100);
        draw_sprite(mgr, 0, SHEET_CHEMICALS, WARP_FRAME, WARP_X, WARP_Y, 1.0f, 100, 1);
    }
    if (money_on) {
        draw_shadow(mgr, 0, SHEET_SHADOW, MONEY_X + 0x19, MONEY_Y + 0x1E, 1.0f, 100);
        draw_sprite(mgr, 0, SHEET_CHEMICALS, MONEY_FRAME, MONEY_X, MONEY_Y, 1.0f, 100, 1);
    }
    for (i = 0; i < EXTRA_ITEMS; ++i) {
        const extra_item *it = &EXTRA_ITEM[i];
        if (!extra_on(i)) continue;
        draw_shadow(mgr, 0, SHEET_SHADOW, it->shadow_x, it->shadow_y, 1.0f, 100);
        draw_sprite(mgr, 0, it->sprite, it->frame, it->x, it->y, it->scale, 100, 1);
        if (extra_owned[i]() >= EXTRA_COUNT) draw_shadow(mgr, 0, SHEET_TICK, it->tick_x, it->tick_y, 1.0f, 100);
    }
    auto_draw(mgr);
    chem_draw(mgr);
    muta_draw(mgr);
    return 1;
}

static void open_dialog(char *scene, int index) {
    __declspec(align(16)) unsigned char dlg[0x400];
    memset(dlg, 0, sizeof dlg);
    upgrade_dialog = 1;
    dialog_ctor(dlg, 0, index);
    dialog_run(dlg, 0, scene, 0);
    dialog_dtor(dlg, 0);
    upgrade_dialog = 0;
    set_tooltips(scene);                                  /* a bought packet's tooltip goes */
}

/* Button-down in the store; 1 = handled here (the stock item loops are skipped). */
static int __cdecl on_click(char *scene, int x, int y) {
    int i;
    if (!upgrades_view) {
        if (!inside(&LINK_RECT, x, y)) return 0;
        play_sound(SCENE_SOUND(scene), 0, SOUND_BUTTON);
        switch_view(scene, 1);
        return 1;
    }
    if (inside(&PLATE, x, y)) {
        play_sound(SCENE_SOUND(scene), 0, SOUND_BUTTON);
        switch_view(scene, 0);
        return 1;
    }
    for (i = 0; i < LEGENDARY_COUNT; ++i) {
        RECT r = seed_rect(i);
        if (inside(&r, x, y) && (legendary[i].present & 0xFF)) {
            open_dialog(scene, FIRST_LEGENDARY_INDEX + i);
            return 1;
        }
    }
    if (inside(&FORMULA_RECT, x, y)) open_dialog(scene, FORMULA_ID);
    if (inside(&REVIVAL_RECT, x, y)) open_dialog(scene, REVIVAL_ID);
    if (inside(&REVITA_RECT, x, y)) open_dialog(scene, REVITA_ID);
    if (inside(&BOMB_RECT, x, y)) open_dialog(scene, BOMB_ID);
    if (box_count() > 0 && inside(&BOX_RECT, x, y)) buy_box(scene);
    if (warp_on && inside(&WARP_RECT, x, y)) time_warp(scene);
    if (money_on && inside(&MONEY_RECT, x, y)) add_money(scene);
    for (i = 0; i < EXTRA_ITEMS; ++i) {
        if (extra_on(i) && inside(&EXTRA_ITEM[i].rect, x, y)) buy_extra(scene, i);
    }
    auto_click(scene, x, y);
    chem_click(scene, x, y);
    muta_click(scene, x, y);
    return 1;
}

static void __cdecl on_hover(int x, int y) {
    hover_x = x;
    hover_y = y;
    link_hover = !upgrades_view && inside(&LINK_RECT, x, y);
}

/* ----------------------------------------------------------------- sidecar */

#define SIDECAR_MAGIC 0x50555050u      /* "PPUP" */
#define SIDECAR_VERSION 1u
typedef BOOL (WINAPI *special_folder_fn)(HWND, LPWSTR, int, BOOL);

/* "<Documents>\LDW\<exe name>\Plant Tycoon Fix Patcher Data\Plant Upgrades <slot>.dat". */
static int sidecar_path(int slot, wchar_t *out, DWORD cap, int make_folder) {
    wchar_t exe[MAX_PATH];
    wchar_t *name;
    special_folder_fn special;
    HMODULE shell = LoadLibraryW(L"shell32.dll");
    DWORD n = GetModuleFileNameW(NULL, exe, MAX_PATH);
    if (shell == NULL || n == 0 || n >= MAX_PATH) return 0;
    special = (special_folder_fn)GetProcAddress(shell, "SHGetSpecialFolderPathW");
    if (special == NULL || !special(NULL, out, 0x0005 /* CSIDL_PERSONAL */, FALSE)) return 0;
    name = ftfp_exe_stem_w(exe);     /* the game's own cut: the first dot */
    if (wcslen(out) + wcslen(name) + 90 >= cap) return 0;
    wcscat_s(out, cap, L"\\LDW\\");
    wcscat_s(out, cap, name);
    wcscat_s(out, cap, L"\\Plant Tycoon Fix Patcher Data");
    if (make_folder) CreateDirectoryW(out, NULL);
    wcscat_s(out, cap, L"\\Plant Upgrades ");
    {
        wchar_t digits[12];
        int i = 0, v = slot;
        do { digits[i++] = (wchar_t)(L'0' + v % 10); v /= 10; } while (v && i < 11);
        while (i) { size_t len = wcslen(out); out[len] = digits[--i]; out[len + 1] = L'\0'; }
    }
    wcscat_s(out, cap, L".dat");
    return 1;
}

static void __cdecl on_save(char *state, int slot) {
    wchar_t path[1024], temp[1100];
    HANDLE file;
    DWORD header[3], written;
    if (boxes != NULL) boxes->save(state, slot);
    if (slot > 0) auto_save(slot);
    chem_save(state, slot);
    if (slot <= 0 || !sidecar_path(slot, path, 1024, 1)) return;
    if (!sc_keep(path)) return;
    wcscpy_s(temp, 1100, path);
    wcscat_s(temp, 1100, L".tmp");
    file = CreateFileW(temp, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    header[0] = SIDECAR_MAGIC;
    header[1] = SIDECAR_VERSION;
    header[2] = (DWORD)sizeof legendary;
    if (WriteFile(file, header, sizeof header, &written, NULL) && written == sizeof header
        && WriteFile(file, legendary, sizeof legendary, &written, NULL) && written == sizeof legendary) {
        CloseHandle(file);
        if (!sc_replace(temp, path)) DeleteFileW(temp);
    } else {
        CloseHandle(file);
        DeleteFileW(temp);
    }
}

static int valid_packets(const seed_record *s) {
    int i;
    for (i = 0; i < LEGENDARY_COUNT; ++i) {
        if (s[i].foliage < 1 || s[i].foliage > FOLIAGES || s[i].flower < FIRST_NEW_FLOWER
            || s[i].flower >= FIRST_NEW_FLOWER + NEW_FLOWERS || s[i].frame != LEGENDARY_FRAME_BASE + s[i].foliage) {
            return 0;
        }
    }
    return 1;
}

/* A save loaded: its packets, or (a save from before the mod, or a file that
   cannot be read, which is set aside) a fresh roll. */
static void __cdecl on_load(const char *state, int slot) {
    wchar_t path[1024];
    HANDLE file;
    DWORD header[3], got;
    int ok = 0;
    seed_record body[LEGENDARY_COUNT];
    if (slot <= 0) return;
    auto_load(slot);
    chem_load(state, slot);
    if (sidecar_path(slot, path, 1024, 0)) {
        file = sc_open(path);
        if (file != INVALID_HANDLE_VALUE) {
            ok = ReadFile(file, header, sizeof header, &got, NULL) && got == sizeof header
                 && header[0] == SIDECAR_MAGIC && header[1] == SIDECAR_VERSION && header[2] == sizeof body
                 && ReadFile(file, body, sizeof body, &got, NULL) && got == sizeof body && valid_packets(body);
            CloseHandle(file);
            if (!ok) {
                wchar_t aside[1100];
                wcscpy_s(aside, 1100, path);
                wcscat_s(aside, 1100, L".unreadable");
                MoveFileExW(path, aside, MOVEFILE_REPLACE_EXISTING);
            }
        }
    }
    if (ok) memcpy(legendary, body, sizeof legendary);
    else roll_legendary(state);
    if (boxes != NULL) boxes->load(state, slot);
}

static void __cdecl on_delete(int slot) {
    wchar_t path[1024];
    if (slot > 0 && sidecar_path(slot, path, 1024, 0)) DeleteFileW(path);
    if (slot > 0) auto_delete(slot);
    if (slot > 0) chem_delete(slot);
    if (boxes != NULL) boxes->remove(slot);
}

static void __cdecl on_new_game(void) {
    auto_new_game();
    chem_new_game();
    if (boxes != NULL) boxes->new_game();
}

/* -------------------------------------------------- the new chemicals in the trash */

/* The stock greenhouse trash (0x424680) takes seeds (sold for their value,
   no question, the trash bin's sound 0x23) and plants ("Delete this
   plant?"), never a chemical: a chemical let go there stays on the cursor.
   The four chemicals of the Upgrades view (36-39) held there are thrown away
   instead, the way the trash takes a seed packet: the bottle leaves the tray
   as the stock tray empties a used-up one (0x416500: the record's present
   byte 0), with every dose it still held; nothing is held any more (state
   +0x56C = 0, scene +0x105 = 0, as 0x424777); the trash bin's sound plays.
   The hit area is the stock trash's (0x4246DE, the game's own 0x435FF0).
   Only a held chemical-tray bottle of 36-39 is ever thrown away: the tools
   (held 1-4, which the stock trash never takes: 0x425FCC, 0x427317), pollen,
   the stock chemicals, seeds and plants go on to the stock code as before.
   A held item is state +0x56C: 5-8 = chemical-tray slot 0-3, whose record
   is state + 0x53F84 + slot * 0xC: present (byte), chemical id, doses. */
#define HELD_ITEM 0x56C
#define CHEM_TRAY 0x53F84
#define CHEM_TRAY_STRIDE 0xC
#define FIRST_TRAY_HELD 5
#define LAST_TRAY_HELD 8
#define TRASH_LEFT 0xAE
#define TRASH_TOP 0x20D
#define TRASH_W 0x38
#define TRASH_H 0x4B
#define SOUND_TRASH_BIN 0x23                 /* close_trash_bin.ogg (the sound table at 0x4495D1) */
#define GH_STATE(scene) AT(scene, 0x68, char *)
#define GH_SOUND(scene) AT(scene, 0x74, void *)
#define GH_DRAGGING(scene) AT(scene, 0x105, unsigned char)

typedef int (__fastcall *hit_fn)(void *scene, int edx, int x, int y, int left, int top, int w, int h);
static const hit_fn hit_rect = (hit_fn)0x00435FF0u;

static int is_new_chemical(int id) {
    return id == FORMULA_ID || id == REVIVAL_ID || id == REVITA_ID || id == BOMB_ID || is_muta(id);
}

/* 1 = a new chemical was held and is thrown away. */
static int __cdecl chem_trash(char *scene, int x, int y) {
    char *state = GH_STATE(scene), *bottle;
    int held;
    if (state == NULL) return 0;
    held = AT(state, HELD_ITEM, int);
    if (held < FIRST_TRAY_HELD || held > LAST_TRAY_HELD) return 0;
    bottle = state + CHEM_TRAY + (held - FIRST_TRAY_HELD) * CHEM_TRAY_STRIDE;
    if (bottle[0] == 0 || !is_new_chemical(AT(bottle, 4, int))) return 0;
    if ((hit_rect(scene, 0, x, y, TRASH_LEFT, TRASH_TOP, TRASH_W, TRASH_H) & 0xFF) == 0) return 0;
    bottle[0] = 0;
    AT(state, HELD_ITEM, int) = 0;
    GH_DRAGGING(scene) = 0;
    if (GH_SOUND(scene) != NULL) play_sound(GH_SOUND(scene), 0, SOUND_TRASH_BIN);
    return 1;
}

/* ------------------------------------------------------------------- stubs */

static const DWORD k_roll_back_unused = 0;
static const DWORD k_dialog_back = SITE_DIALOG_ENTRY_BACK;
static const DWORD k_picture_back = SITE_DIALOG_PICTURE_BACK;
static const DWORD k_price_buyable_back = SITE_PRICE_BUYABLE_BACK;
static const DWORD k_price_poor_back = SITE_PRICE_POOR_BACK;
static const DWORD k_price_tray_full_back = SITE_PRICE_TRAY_FULL_BACK;
static const DWORD k_done_back = SITE_DIALOG_DONE_BACK;
static const DWORD k_buy_back = SITE_BUY_SEED_BACK;
static const DWORD k_buy_close = 0x00432E5Au;          /* sound, close the dialog */
static const DWORD k_chem_price_back = SITE_CHEM_PRICE_BACK;
static const DWORD k_chem_doses_back = SITE_CHEM_DOSES_BACK;
static const DWORD k_apply_back = SITE_CHEM_APPLY_BACK;
static const DWORD k_apply_tail = 0x0042720Bu;         /* sound, keep or drop the bottle */
static const DWORD k_mutation_rest = 0x00426EFAu;      /* the Mutation Liquid's case after its step */
static const DWORD k_name_gh_back = SITE_TRAY_NAME_GREENHOUSE_BACK;
static const DWORD k_name_store_back = SITE_TRAY_NAME_STORE_BACK;
static const DWORD k_string_back = SITE_STRING_LOOKUP_BACK;
static const DWORD k_activate_back = SITE_STORE_ACTIVATE_BACK;
static const DWORD k_draw_back = SITE_STORE_DRAW_BACK;
static const DWORD k_draw_skip = 0x00447FF8u;          /* after the stock item grids */
static const DWORD k_click_back = SITE_STORE_CLICK_BACK;
static const DWORD k_click_done = 0x00448583u;         /* the mouse handler's exit */
static const DWORD k_hover_back = SITE_STORE_HOVER_BACK;
static const DWORD k_joint_free_back = SITE_JOINT_FREE_BACK;
static const DWORD k_plant_seed_back = SITE_PLANT_SEED_BACK;
static const DWORD k_dead_untag_back = SITE_DEAD_UNTAG_BACK;
static const DWORD k_sale_record_back = SITE_SALE_RECORD_BACK;
static const DWORD k_sale_cash_back = SITE_SALE_CASH_BACK;
static const DWORD k_add_cash = 0x0041ED70u;
static const DWORD k_asking_pick_back = SITE_ASKING_PICK_BACK;
static const DWORD k_game_time = 0x00403430u;
static const DWORD k_sprite_draw = 0x004208F0u;
static const float k_one = 1.0f;

/* 0x41DDDA: the tail of the daily seed roll (also run for a new game). */
__declspec(naked) static void stub_roll(void) {
    __asm {
        pop edi
        pop esi
        pop ebp
        pop ebx
        pop ecx
        pushad
        push ecx
        call on_roll
        add esp, 4
        popad
        ret
    }
}

/* 0x430950 purchase-dialog helper(index): 52..54 ride the Extinct seed path
   (6..8); 36, and 37 or 38 from the Upgrades view, the Vaporbomb path (35),
   each with its flag set. */
__declspec(naked) static void stub_dialog(void) {
    __asm {
        mov eax, [esp + 4]
        cmp eax, FORMULA_ID
        je chemical
        cmp byte ptr [upgrade_dialog], 0
        je seeds
        cmp eax, REVIVAL_ID
        je chemical
        cmp eax, REVITA_ID
        je chemical
        cmp eax, MUTA_FLOWER_ID
        je chemical
        cmp eax, MUTA_FOLIAGE_ID
        je chemical
        cmp eax, BOMB_ID
        jne seeds
    chemical:
        mov byte ptr [building_chem], al
        mov dword ptr [esp + 4], 35
        jmp stock
    seeds:
        sub eax, FIRST_LEGENDARY_INDEX
        cmp eax, LEGENDARY_COUNT - 1
        ja stock
        mov byte ptr [building_legendary], 1
        add eax, 6
        mov [esp + 4], eax
    stock:
        push -1
        push 0x463A67
        jmp k_dialog_back
    }
}

/* 0x430827 dialog picture: ecx = sprite manager, ebx/edi = picture position + 0x19.
   37 and 38 from the Upgrades view go straight to the chemicals' branch (stock
   0x4308CC: 27 up to the raised bound draws frame 2 x id - 54), past the stock
   test for items 37-51 at 0x43089E. */
static const DWORD k_picture_chemicals = 0x004308CCu;

__declspec(naked) static void stub_picture(void) {
    __asm {
        mov eax, [esi + 0xB8]
        cmp byte ptr [upgrade_dialog], 0
        je seed_picture
        cmp eax, REVIVAL_ID
        je chemical
        cmp eax, REVITA_ID
        je chemical
        cmp eax, MUTA_FLOWER_ID
        je chemical
        cmp eax, MUTA_FOLIAGE_ID
        je chemical
        cmp eax, BOMB_ID
        jne seed_picture
    chemical:
        jmp k_picture_chemicals
    seed_picture:
        sub eax, FIRST_LEGENDARY_INDEX
        cmp eax, LEGENDARY_COUNT - 1
        ja stock
        push ecx
        push dword ptr [esi + 0xB8]
        call legendary_frame
        add esp, 4
        pop ecx
        push 1
        push 100
        push dword ptr [k_one]
        lea edx, [edi - 0x19]
        push edx
        lea edx, [ebx - 0x19]
        push edx
        push eax
        push SHEET_SEEDS
        call dword ptr [k_sprite_draw]
        pop edi
        pop esi
        pop ebx
        ret
    stock:
        mov eax, [esi + 0xB8]
        jmp k_picture_back
    }
}

/* The Extinct path's three price writes: $5000 for a Legendary packet, $0
   with Free upgrades (the stock compare that follows, unsigned cash against
   this price at 0x430D13, then always finds it affordable). */
#define PRICE_STUB(NAME, BACK)                              \
    __declspec(naked) static void NAME(void) {              \
        __asm { mov dword ptr [esi + 0x84], 2000 }          \
        __asm { cmp byte ptr [building_legendary], 0 }      \
        __asm { je done }                                   \
        __asm { mov dword ptr [esi + 0x84], LEGENDARY_PRICE } \
        __asm { cmp byte ptr [free_upgrades], 0 }           \
        __asm { je done }                                   \
        __asm { mov dword ptr [esi + 0x84], 0 }             \
        __asm { done: jmp BACK }                            \
    }
PRICE_STUB(stub_price_buyable, k_price_buyable_back)
PRICE_STUB(stub_price_poor, k_price_poor_back)
PRICE_STUB(stub_price_tray_full, k_price_tray_full_back)

/* 0x433240 right after the helper: the flags only last while it runs. */
__declspec(naked) static void stub_done(void) {
    __asm {
        mov byte ptr [building_legendary], 0
        mov byte ptr [building_chem], 0
        cmp byte ptr [esi + 0xA8], 0
        jmp k_done_back
    }
}

/* 0x432D45 Buy, seed mode: ebp = dialog. */
__declspec(naked) static void stub_buy(void) {
    __asm {
        mov eax, [ebp + 0xB8]
        sub eax, FIRST_LEGENDARY_INDEX
        cmp eax, LEGENDARY_COUNT - 1
        ja stock
        pushad
        push ebp
        call buy_legendary
        add esp, 4
        popad
        jmp k_buy_close
    stock:
        mov eax, [ebp + 0x94]
        jmp k_buy_back
    }
}

/* 0x432716 chemical dialog: a new chemical's price, and room for it (its own id) in the tray. */
__declspec(naked) static void stub_chem_price(void) {
    __asm {
        movzx edx, byte ptr [building_chem]
        test edx, edx
        je stock
        cmp edx, FORMULA_ID
        jne revival
        mov edx, FORMULA_PRICE
        jmp maybe_free
    revival:
        cmp edx, REVIVAL_ID
        jne revita
        mov edx, REVIVAL_PRICE
        jmp maybe_free
    revita:
        cmp edx, REVITA_ID
        jne muta
        mov edx, REVITA_PRICE
        jmp maybe_free
    muta:
        cmp edx, MUTA_FLOWER_ID
        je muta_price
        cmp edx, MUTA_FOLIAGE_ID
        jne bomb
    muta_price:
        mov edx, MUTA_PRICE
        jmp maybe_free
    bomb:
        mov edx, BOMB_PRICE
    maybe_free:
        cmp byte ptr [free_upgrades], 0
        je priced
        xor edx, edx
    priced:
        mov ecx, [esi + 0x78]
        push eax
        movzx eax, byte ptr [building_chem]
        xchg eax, [esp]
        jmp k_chem_price_back
    stock:
        mov edx, [eax + ecx + 0x8C8]
        mov ecx, [esi + 0x78]
        push edi
        jmp k_chem_price_back
    }
}

/* 0x432E43 chemical Buy: the formula, and the Upgrades view's 37 and 38, come with 3 doses. */
__declspec(naked) static void stub_chem_doses(void) {
    __asm {
        cmp dword ptr [ebp + 0xB8], FORMULA_ID
        je three
        cmp byte ptr [upgrade_dialog], 0
        je stock
        cmp dword ptr [ebp + 0xB8], REVIVAL_ID
        je three
        cmp dword ptr [ebp + 0xB8], REVITA_ID
        je three
        cmp dword ptr [ebp + 0xB8], MUTA_FLOWER_ID
        je three
        cmp dword ptr [ebp + 0xB8], MUTA_FOLIAGE_ID
        je three
        cmp dword ptr [ebp + 0xB8], BOMB_ID
        jne stock
    three:
        mov edx, FORMULA_DOSES
        jmp k_chem_doses_back
    stock:
        mov edx, [eax + ecx + 0x8DC]
        jmp k_chem_doses_back
    }
}

/* 0x4266A6 a chemical used on a pot: esi = greenhouse, ebx = col, ebp = row, [esp+0x14] = plant,
   [esp+0x20] = the chemical.  36-38 run here, then the stock tail. */
__declspec(naked) static void stub_apply(void) {
    __asm {
        mov eax, [esp + 0x20]
        cmp eax, MUTA_FLOWER_ID
        je muta
        cmp eax, MUTA_FOLIAGE_ID
        je muta
        cmp eax, FORMULA_ID
        jb stock
        cmp eax, BOMB_ID
        ja stock
        mov edx, [esp + 0x14]
        pushad
        push eax
        push edx
        push ebp
        push ebx
        push esi
        call apply_chemical
        add esp, 20
        popad
        jmp k_apply_tail
    muta:                                 /* one branch of the Mutation Liquid's step, then its case */
        pushad
        push eax
        push ebp
        push ebx
        push esi
        call apply_muta
        add esp, 16
        popad
        jmp k_mutation_rest
    stock:
        add eax, -0x1B
        jmp k_apply_back
    }
}

/* Chemical tray tooltips: the new chemicals' names (tray ids are chemical ids, 27-38). */
__declspec(naked) static void stub_name_greenhouse(void) {
    __asm {
        cmp eax, FORMULA_ID
        jne revival
        mov eax, FORMULA_NAME_ID
        jmp k_name_gh_back
    revival:
        cmp eax, REVIVAL_ID
        jne revita
        mov eax, REVIVAL_NAME_ID
        jmp k_name_gh_back
    revita:
        cmp eax, REVITA_ID
        jne bomb
        mov eax, REVITA_NAME_ID
        jmp k_name_gh_back
    bomb:
        cmp eax, BOMB_ID
        jne muta_flower
        mov eax, BOMB_NAME_ID
        jmp k_name_gh_back
    muta_flower:
        cmp eax, MUTA_FLOWER_ID
        jne muta_foliage
        mov eax, MUTA_FLOWER_NAME_ID
        jmp k_name_gh_back
    muta_foliage:
        cmp eax, MUTA_FOLIAGE_ID
        jne stock
        mov eax, MUTA_FOLIAGE_NAME_ID
        jmp k_name_gh_back
    stock:
        add eax, 0x189
        jmp k_name_gh_back
    }
}

__declspec(naked) static void stub_name_store(void) {
    __asm {
        cmp edx, FORMULA_ID
        jne revival
        mov edx, FORMULA_NAME_ID
        jmp k_name_store_back
    revival:
        cmp edx, REVIVAL_ID
        jne revita
        mov edx, REVIVAL_NAME_ID
        jmp k_name_store_back
    revita:
        cmp edx, REVITA_ID
        jne bomb
        mov edx, REVITA_NAME_ID
        jmp k_name_store_back
    bomb:
        cmp edx, BOMB_ID
        jne muta_flower
        mov edx, BOMB_NAME_ID
        jmp k_name_store_back
    muta_flower:
        cmp edx, MUTA_FLOWER_ID
        jne muta_foliage
        mov edx, MUTA_FLOWER_NAME_ID
        jmp k_name_store_back
    muta_foliage:
        cmp edx, MUTA_FOLIAGE_ID
        jne stock
        mov edx, MUTA_FOLIAGE_NAME_ID
        jmp k_name_store_back
    stock:
        add edx, 0x189
        jmp k_name_store_back
    }
}

/* 0x44CA70 string(id) (thiscall, ret 4): this mod's texts. */
__declspec(naked) static void stub_string(void) {
    __asm {
        mov eax, [esp + 4]
        cmp eax, FORMULA_NAME_ID
        jne revival_name
        mov eax, offset FORMULA_NAME
        ret 4
    revival_name:
        cmp eax, REVIVAL_NAME_ID
        jne revita_name
        mov eax, offset REVIVAL_NAME
        ret 4
    revita_name:
        cmp eax, REVITA_NAME_ID
        jne bomb_name
        mov eax, offset REVITA_NAME
        ret 4
    bomb_name:
        cmp eax, BOMB_NAME_ID
        jne muta_flower_name
        mov eax, offset BOMB_NAME
        ret 4
    muta_flower_name:
        cmp eax, MUTA_FLOWER_NAME_ID
        jne muta_foliage_name
        mov eax, offset MUTA_FLOWER_NAME
        ret 4
    muta_foliage_name:
        cmp eax, MUTA_FOLIAGE_NAME_ID
        jne legendary_texts
        mov eax, offset MUTA_FOLIAGE_NAME
        ret 4
    legendary_texts:
        cmp byte ptr [building_legendary], 0
        je formula_texts
        cmp eax, 0x11D
        jne legendary_desc
        mov eax, offset LEGENDARY_TITLE
        ret 4
    legendary_desc:
        cmp eax, 0x11E
        jne formula_texts
        mov eax, offset LEGENDARY_DESC
        ret 4
    formula_texts:
        cmp byte ptr [building_chem], FORMULA_ID
        jne revival_texts
        cmp eax, 0x165
        jne formula_desc
        mov eax, offset FORMULA_TITLE
        ret 4
    formula_desc:
        cmp eax, 0x166
        jne stock
        mov eax, offset FORMULA_DESC
        ret 4
    revival_texts:
        cmp byte ptr [building_chem], REVIVAL_ID
        jne revita_texts
        cmp eax, 0x165
        jne revival_desc
        mov eax, offset REVIVAL_TITLE
        ret 4
    revival_desc:
        cmp eax, 0x166
        jne stock
        mov eax, offset REVIVAL_DESC
        ret 4
    revita_texts:
        cmp byte ptr [building_chem], REVITA_ID
        jne bomb_texts
        cmp eax, 0x165
        jne revita_desc
        mov eax, offset REVITA_TITLE
        ret 4
    revita_desc:
        cmp eax, 0x166
        jne stock
        mov eax, offset REVITA_DESC
        ret 4
    bomb_texts:
        cmp byte ptr [building_chem], BOMB_ID
        jne muta_flower_texts
        cmp eax, 0x165
        jne bomb_desc
        mov eax, offset BOMB_TITLE
        ret 4
    bomb_desc:
        cmp eax, 0x166
        jne stock
        mov eax, offset BOMB_DESC
        ret 4
    muta_flower_texts:
        cmp byte ptr [building_chem], MUTA_FLOWER_ID
        jne muta_foliage_texts
        cmp eax, 0x165
        jne muta_flower_desc
        mov eax, offset MUTA_FLOWER_TITLE
        ret 4
    muta_flower_desc:
        cmp eax, 0x166
        jne stock
        mov eax, offset MUTA_FLOWER_DESC
        ret 4
    muta_foliage_texts:
        cmp byte ptr [building_chem], MUTA_FOLIAGE_ID
        jne stock
        cmp eax, 0x165
        jne muta_foliage_desc
        mov eax, offset MUTA_FOLIAGE_TITLE
        ret 4
    muta_foliage_desc:
        cmp eax, 0x166
        jne stock
        mov eax, offset MUTA_FOLIAGE_DESC
        ret 4
    stock:
        mov eax, [esp + 4]
        test eax, eax
        jmp k_string_back
    }
}

/* 0x446D40 store activate(bool) (thiscall): ecx = store. */
__declspec(naked) static void stub_activate(void) {
    __asm {
        pushad
        push dword ptr [esp + 0x24]
        push ecx
        call on_activate
        add esp, 8
        popad
        push -1
        push 0x463E5E
        jmp k_activate_back
    }
}

/* 0x42D330 (stdcall-style, ret 0xC): is this flower spot free?  Yes to all
   while the formula flowers a plant. */
__declspec(naked) static void stub_joint_free(void) {
    __asm {
        cmp byte ptr [formula_flowering], 0
        je stock
        mov al, 1
        ret 0xC
    stock:
        mov eax, [esp + 0xC]
        mov edx, [esp + 8]
        jmp k_joint_free_back
    }
}

/* 0x42FCDD planting (esi = the pot): the stock writes, then +0x7C = 0 for the new plant. */
__declspec(naked) static void stub_plant_seed(void) {
    __asm {
        mov dword ptr [esi + 0x78], edx
        mov byte ptr [esi + 0x6C], 0
        mov dword ptr [esi + POT_SEEDS_HELD_BACK], 0
        mov byte ptr [esi + POT_SALE_KEPT], 0
        jmp k_plant_seed_back
    }
}

/* 0x42DF91 the plant update, health <= 0 (eax = the pot): the stock clear of the on-sale flag,
   first marking the pot when the flag was set (restore_sale).  No flags are live here. */
__declspec(naked) static void stub_dead_untag(void) {
    __asm {
        cmp byte ptr [eax + POT_MARK], RADIOACTIVE       /* dead: no longer treated */
        jne untag
        mov byte ptr [eax + POT_MARK], 0
    untag:
        cmp byte ptr [eax + POT_FOR_SALE], 0
        je clear
        mov byte ptr [eax + POT_SALE_KEPT], SALE_KEPT
    clear:
        mov byte ptr [eax + POT_FOR_SALE], 0
        jmp k_dead_untag_back
    }
}

/* 0x435CF2 in the sale (eax = the state, ecx = the price's index, edi = the pot's offset from the
   first pot, state + 0x2188): the money earned gets the price sale_price gives. */
__declspec(naked) static void stub_sale_record(void) {
    __asm {
        mov edx, [eax + ecx * 4]
        pushad
        push 0
        push edx
        lea edx, [eax + edi + 0x2188]
        push edx
        call sale_price
        add esp, 12
        mov [esp + 20], eax            /* edx in the pushad frame */
        popad
        add dword ptr [eax + 0x34], edx
        jmp k_sale_record_back
    }
}

/* 0x435D12 (ecx = the state, eax = the price's index, edi = the pot's offset): the cash gets the
   same price, and the mark is spent. */
__declspec(naked) static void stub_sale_cash(void) {
    __asm {
        mov edx, [ecx + eax * 4]
        pushad
        push 1
        push edx
        lea edx, [ecx + edi + 0x2188]
        push edx
        call sale_price
        add esp, 12
        mov [esp + 20], eax
        popad
        push edx
        call dword ptr [k_add_cash]
        jmp k_sale_cash_back
    }
}

/* 0x4366F9 a click on a plant for sale (esi = the nursery, edi = its pot's offset, edx = its asking
   price): the stock store of the price, the pot remembered, then the stock call of 0x403430
   (ecx is the state there, as stock). */
__declspec(naked) static void stub_asking_pick(void) {
    __asm {
        mov dword ptr [esi + 8], edx
        pushad
        push edi
        push esi
        call on_asking_pick
        add esp, 8
        popad
        call dword ptr [k_game_time]
        jmp k_asking_pick_back
    }
}

/* 0x437CDC and 0x437E77, called in place of 0x44CCD0 (ecx = the strings, then value, x, y on the
   stack; esi = the nursery): ret 0xC as 0x44CCD0. */
__declspec(naked) static void stub_asking_draw(void) {
    __asm {
        mov eax, esp
        push esi
        push dword ptr [eax + 12]
        push dword ptr [eax + 8]
        push dword ptr [eax + 4]
        push ecx
        call on_asking_draw
        add esp, 20
        ret 12
    }
}

__declspec(naked) static void stub_sold_draw(void) {
    __asm {
        mov eax, esp
        push esi
        push dword ptr [eax + 12]
        push dword ptr [eax + 8]
        push dword ptr [eax + 4]
        push ecx
        call on_sold_draw
        add esp, 20
        ret 12
    }
}

/* 0x447DA2 store draw, before the item grids: esi = store. */
__declspec(naked) static void stub_draw(void) {
    __asm {
        pushad
        push esi
        call on_draw
        add esp, 4
        mov [esp + 28], eax
        popad
        test eax, eax
        jnz skip
        xor ebx, ebx
        mov ebp, 0x13B
        jmp k_draw_back
    skip:
        jmp k_draw_skip
    }
}

/* 0x448173 store button-down, before the item loops: esi = store, edi/ebx = mouse x/y, eax = 0. */
__declspec(naked) static void stub_click(void) {
    __asm {
        pushad
        push ebx
        push edi
        push esi
        call on_click
        add esp, 12
        mov [esp + 28], eax
        popad
        test eax, eax
        jnz done
        mov [esp + 0x14], eax
        mov ebp, 0x122
        jmp k_click_back
    done:
        jmp k_click_done
    }
}

/* 0x448433 store mouse move (nothing held is tested next): edi/ebx = mouse x/y. */
__declspec(naked) static void stub_hover(void) {
    __asm {
        pushad
        push ebx
        push edi
        call on_hover
        add esp, 8
        popad
        mov eax, [esi + 0x1BC]
        jmp k_hover_back
    }
}

/* 0x425FF2, `call 0x424680` (thiscall greenhouse; x, y; ret 8, al = handled),
   the mouse-up off the pots: a new chemical in the trash is thrown away and
   the stock "handled" (al = 1) returned, else the stock trash runs. */
static const DWORD k_trash = 0x00424680u;

__declspec(naked) static void stub_trash_drop(void) {
    __asm {
        push ecx
        push dword ptr [esp + 0x0C]
        push dword ptr [esp + 0x0C]
        push ecx
        call chem_trash
        add esp, 12
        pop ecx
        test eax, eax
        jz stock
        mov al, 1
        ret 8
    stock:
        jmp dword ptr [k_trash]
    }
}

/* 0x4272DC in the press (0x426040), the press off the pots: esi = greenhouse,
   ebx = x, ebp = y.  Stock goes on to the selected plant's trash ("Delete this
   plant?", then the pot emptied, 0x42733B) or the put-back (0x427362).  A new
   chemical held on the trash is thrown away instead and the press ends
   through its own exit (0x42739C: al = 1), no plant asked about or emptied. */
static const DWORD k_press_back = SITE_TRASH_PRESS_BACK;
static const DWORD k_press_done = 0x0042739Cu;

__declspec(naked) static void stub_trash_press(void) {
    __asm {
        pushad
        push ebp
        push ebx
        push esi
        call chem_trash
        add esp, 12
        mov [esp + 28], eax
        popad
        test eax, eax
        jnz handled
        mov ecx, [esi + 0x68]
        mov eax, [ecx + 0x63E58]
        jmp dword ptr [k_press_back]
    handled:
        jmp dword ptr [k_press_done]
    }
}

/* ----------------------------------------------------------------- install */

static const char SEED_SHEET_FILE[] = "seed_grid_legendary.png";
static const char CHEM_SHEET_FILE[] = "Chemicals_Grid_upgrades.png";
static const char LINK_FILE[] = "upgrades_link.png";

#define CODE_ADDR(f) ((const void *)(UINT_PTR)(f))
#define CODE_SITES 30
#define DATA_SITES 7
#define TOTAL_SITES (CODE_SITES + DATA_SITES)
static ftfp_site_write writes[TOTAL_SITES];
static int installed = 0;

#define JMP(W, NAME, TO) ftfp_site_branch((W), SITE_##NAME##_VA, SITE_##NAME##_LEN, SITE_##NAME##_EXPECT, 0xE9, CODE_ADDR(TO))
#define CALL(W, NAME, TO) ftfp_site_branch((W), SITE_##NAME##_VA, SITE_##NAME##_LEN, SITE_##NAME##_EXPECT, 0xE8, CODE_ADDR(TO))

static void site_data(ftfp_site_write *w, unsigned int va, int length, const unsigned char *expect,
                      const void *bytes, int count) {
    w->va = va;
    w->length = length;
    w->expect = expect;
    memcpy(w->bytes, expect, (size_t)length);
    memcpy(w->bytes, bytes, (size_t)count);
}

static int prepare(void) {
    ftfp_site_write *w = writes;
    DWORD seed_file = (DWORD)(UINT_PTR)SEED_SHEET_FILE, chem_file = (DWORD)(UINT_PTR)CHEM_SHEET_FILE;
    DWORD seed_rows = 8, chem_rows = 23;           /* rows 10-12: chemicals 37-39, 13: Time Warp, 14: Add Money,
                                                      15: the Extra Greenhouse, 16: Automatic Sprinklers,
                                                      17: Auto-Healer, 18: Extra Chemical Slots,
                                                      19: its page arrows (Extra Chemical Slots.dll),
                                                      20: the Extra Nursery's golden pot,
                                                      21-22: chemicals 48-49 (Muta-Flower, Muta-Foliage) */
    DWORD link[6];
    DWORD popup_overlay = (DWORD)(UINT_PTR)price_popup_overlay;
    unsigned char bound = SITE_CHEM_PICTURE_BOUND_NEW;
    link[0] = LINK_SPRITE;
    link[1] = (DWORD)(UINT_PTR)LINK_FILE;
    link[2] = 0;
    link[3] = 0;
    link[4] = 2;                 /* columns: normal, hover */
    link[5] = 1;
    JMP(w++, ROLL_TAIL, stub_roll);
    JMP(w++, DIALOG_ENTRY, stub_dialog);
    JMP(w++, DIALOG_PICTURE, stub_picture);
    JMP(w++, PRICE_BUYABLE, stub_price_buyable);
    JMP(w++, PRICE_POOR, stub_price_poor);
    JMP(w++, PRICE_TRAY_FULL, stub_price_tray_full);
    JMP(w++, DIALOG_DONE, stub_done);
    JMP(w++, BUY_SEED, stub_buy);
    JMP(w++, CHEM_PRICE, stub_chem_price);
    JMP(w++, CHEM_DOSES, stub_chem_doses);
    JMP(w++, CHEM_APPLY, stub_apply);
    JMP(w++, TRAY_NAME_GREENHOUSE, stub_name_greenhouse);
    JMP(w++, TRAY_NAME_STORE, stub_name_store);
    JMP(w++, STRING_LOOKUP, stub_string);
    JMP(w++, STORE_ACTIVATE, stub_activate);
    JMP(w++, STORE_DRAW, stub_draw);
    JMP(w++, STORE_CLICK, stub_click);
    JMP(w++, STORE_HOVER, stub_hover);
    JMP(w++, JOINT_FREE, stub_joint_free);
    JMP(w++, PLANT_SEED, stub_plant_seed);
    CALL(w++, TRASH_DROP, stub_trash_drop);
    JMP(w++, TRASH_PRESS, stub_trash_press);
    JMP(w++, UNIT_TOP, stub_unit_top);
    JMP(w++, UNITS_DONE, stub_units_done);
    JMP(w++, DEAD_UNTAG, stub_dead_untag);
    JMP(w++, SALE_RECORD, stub_sale_record);
    JMP(w++, SALE_CASH, stub_sale_cash);
    JMP(w++, ASKING_PICK, stub_asking_pick);
    CALL(w++, ASKING_DRAW, stub_asking_draw);
    CALL(w++, SOLD_DRAW, stub_sold_draw);
    site_data(w++, SITE_CHEM_PICTURE_BOUND_VA, SITE_CHEM_PICTURE_BOUND_LEN, SITE_CHEM_PICTURE_BOUND_EXPECT, NULL, 0);
    writes[CODE_SITES].bytes[SITE_CHEM_PICTURE_BOUND_IMM_AT] = bound;
    site_data(w++, SITE_SEED_SHEET_FILE_VA, SITE_SEED_SHEET_FILE_LEN, SITE_SEED_SHEET_FILE_EXPECT, &seed_file, 4);
    site_data(w++, SITE_SEED_SHEET_ROWS_VA, SITE_SEED_SHEET_ROWS_LEN, SITE_SEED_SHEET_ROWS_EXPECT, &seed_rows, 4);
    site_data(w++, SITE_CHEM_SHEET_FILE_VA, SITE_CHEM_SHEET_FILE_LEN, SITE_CHEM_SHEET_FILE_EXPECT, &chem_file, 4);
    site_data(w++, SITE_CHEM_SHEET_ROWS_VA, SITE_CHEM_SHEET_ROWS_LEN, SITE_CHEM_SHEET_ROWS_EXPECT, &chem_rows, 4);
    site_data(w++, SITE_LINK_RECORD_VA, SITE_LINK_RECORD_LEN, SITE_LINK_RECORD_EXPECT, link, sizeof link);
    site_data(w++, SITE_PRICE_POPUP_OVERLAY_VA, SITE_PRICE_POPUP_OVERLAY_LEN, SITE_PRICE_POPUP_OVERLAY_EXPECT,
              &popup_overlay, 4);
    (void)k_roll_back_unused;
    return (int)(w - writes) == TOTAL_SITES;
}

static int append_text(char *out, int at, const char *text) {
    while (*text && at < 158) out[at++] = *text++;
    return at;
}

static int append_hex(char *out, int at, unsigned int v) {
    int shift;
    at = append_text(out, at, "0x");
    for (shift = 28; shift >= 0 && at < 158; shift -= 4) out[at++] = "0123456789ABCDEF"[(v >> shift) & 0xF];
    return at;
}

/* "<game>\Plant Tycoon Fix Patcher DLLs\Store Upgrades and Items.log". */
static void write_install_log(void) {
    wchar_t path[1024];
    char line[160];
    DWORD n = GetModuleFileNameW(NULL, path, 1024), written;
    wchar_t *slash;
    HANDLE file;
    int len = 0;
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return;
    slash[1] = L'\0';
    if (wcslen(path) + 64 >= 1024) return;
    wcscat_s(path, 1024, L"Plant Tycoon Fix Patcher DLLs\\Store Upgrades and Items.log");
    if (installed) {
        len = append_text(line, len, "Plant Upgrades: installed (all sites)\r\n");
    } else if (ftfp_failed_site != 0) {
        len = append_text(line, len, "Plant Upgrades: NOT installed; the code at ");
        len = append_hex(line, len, ftfp_failed_site);
        len = append_text(line, len, " is not the stock code this build expects\r\n");
    } else {
        len = append_text(line, len, "Plant Upgrades: NOT installed\r\n");
    }
    file = CreateFileW(path, GENERIC_WRITE, FILE_SHARE_READ, NULL, CREATE_ALWAYS, FILE_ATTRIBUTE_NORMAL, NULL);
    if (file == INVALID_HANDLE_VALUE) return;
    WriteFile(file, line, (DWORD)len, &written, NULL);
    CloseHandle(file);
}

/* The New Flowers DLL passes its save, load, delete and new-game events on to these. */
typedef struct ftfp_upgrades_events {
    int version;
    void (__cdecl *save)(char *state, int slot);
    void (__cdecl *load)(const char *state, int slot);
    void (__cdecl *remove)(int slot);
    void (__cdecl *new_game)(void);
    void (__cdecl *pollinated)(char *pot);   /* version 2: called by "Unused Flowers.dll" after its breeding rule */
} ftfp_upgrades_events;

static const ftfp_upgrades_events events = { 2, on_save, on_load, on_delete, on_new_game, on_pollinated };

EXTERN_C IMAGE_DOS_HEADER __ImageBase;

/* "Extra Seed Boxes.dll", when it is beside this DLL. */
static void load_boxes(void) {
    wchar_t path[1024];
    wchar_t *slash;
    HMODULE module;
    boxes_startup_fn startup;
    const ftfp_box_events *found;
    DWORD n = GetModuleFileNameW((HMODULE)&__ImageBase, path, 1024);
    if (n == 0 || n >= 1024 || (slash = wcsrchr(path, L'\\')) == NULL) return;
    slash[1] = L'\0';
    if (wcslen(path) + 40 >= 1024) return;
    wcscat_s(path, 1024, L"Extra Seed Boxes.dll");
    if (GetFileAttributesW(path) == INVALID_FILE_ATTRIBUTES) return;
    module = LoadLibraryW(path);
    if (module == NULL) return;
    startup = (boxes_startup_fn)GetProcAddress(module, "FtfpSeedBoxesStartup");
    if (startup == NULL) return;
    found = startup();
    if (found != NULL && (found->version == 1 || found->version == 2)) boxes = found;   /* 1: the Fourth-Sixth only */
}

/* Called once by "Unused Flowers.dll" after it installed, before WinMain. */
/* Free upgrades' file, or Everything is Free's (which implies it). */
static __declspec(noinline) int free_setting(void) {
    return ftfp_setting_on((HMODULE)&__ImageBase, L"Free Upgrades.ini")
           || ftfp_everything_free((HMODULE)&__ImageBase);
}

const ftfp_upgrades_events *__stdcall FtfpUpgradesStartup(void) {
    if (!installed) {
        __try {
            if (prepare() && ftfp_install_sites(writes, TOTAL_SITES)) installed = 1;
        } __except (EXCEPTION_EXECUTE_HANDLER) {
            installed = 0;
        }
        if (installed) {
            warp_on = tw_enabled((HMODULE)&__ImageBase);
            money_on = ftfp_setting_on((HMODULE)&__ImageBase, L"Add Money.ini");
            free_upgrades = (unsigned char)free_setting();
            __try {
                prepare_shapes();
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                shapes_ready = 0;
            }
        }
        write_install_log();
        if (installed) {
            __try {
                load_boxes();
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                boxes = NULL;
            }
            __try {
                load_extras();
            } __except (EXCEPTION_EXECUTE_HANDLER) {
                memset(extra_owned, 0, sizeof extra_owned);
                memset(extra_buy, 0, sizeof extra_buy);
            }
        }
    }
    return installed ? &events : NULL;
}

int __stdcall FtfpPlantUpgradesInstalled(void) { return installed; }

BOOL WINAPI DllMain(HINSTANCE instance, DWORD reason, LPVOID reserved) {
    (void)reserved;
    if (reason == DLL_PROCESS_ATTACH) DisableThreadLibraryCalls(instance);
    return TRUE;
}
