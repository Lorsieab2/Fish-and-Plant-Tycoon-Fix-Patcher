"""Plant Tycoon's Game Mechanics page: the facts.

Traced in the vanilla LDW "Plant Tycoon.exe". Every chance is the game's own
test with its exact odds (game_mechanics.chance).
"""

from __future__ import annotations

from breeding_plant import (COMMON_GENES, ENDANGERED_GENES, EXTINCT_GENES, NEW_FLOWERS, STOCK_FLOWERS,
                            STOCK_FOLIAGES, part_word)
from game_mechanics import RAND_PERIOD, Fact, GamePage, Group, at_least, at_most, below, chance, each, rand_count
from unicode_data import NAME_BOX_BYTES


def page() -> GamePage:
    return GamePage(
        game_id="plant",
        title="Plant Tycoon",
        intro=(
            "How Plant Tycoon really works underneath, read from the game's code. Every chance below "
            "is the game's own roll: Random(n) is the C runtime's rand() % n, so \"Random(100) < 50\" "
            "is 50.05% and \"Random(10000) < 10\" is 0.12%."
        ),
        time_and_units=(
            "Two clocks (see Clocks for every timer). Game time is plant age units. "
            "The speed option sets the real-time length of one unit: Fast 2 "
            "minutes, Normal 10 minutes (the default; a game started with the tutorial runs at "
            "Fast), Slow 15 minutes; Stop Time pauses. Ages are in-game age units: a plant flowers "
            "at age 21 and is mature at 24. \"Per unit\" means once per age unit of each plant. "
            "Real time is the wall clock, the same at every speed. Plant aging (game time) and the "
            "seed shop's reroll (real time) also count time with the game closed; every other "
            "timer runs only while the game is open, in its own screen. "
            "Difficulty is Easy, Normal (the default) or Hard. The game's timers fire one second "
            "after their nominal time (a \"60-second\" timer runs every 61 seconds)."
        ),
        groups=(
            Group("Clocks", CLOCKS),
            Group("Time away (catch-up)", TIME_AWAY),
            Group("Where things count", SCOPE),
            Group("Ages and stages", AGES),
            Group("Water", WATER),
            Group("Health and soil", HEALTH),
            Group("Pests", PESTS),
            Group("Size", SIZE),
            Group("Names and numbers: every foliage and flower", NAMES_AND_NUMBERS,
                  note="The game shows names, the code uses numbers (genes). This table gives each gene "
                       "its in-game name and seed tier."),
            Group("Flowers", FLOWERS),
            Group("Pollination and seeds", SEEDS),
            Group("Mutation Liquid", MUTATION),
            Group("Shop seeds", SHOP_SEEDS),
            Group("A new game", NEW_GAME),
            Group("Selling and visitors", SELLING),
            Group("Prices", PRICES),
            Group("Tools and shears", TOOLS),
            Group("How many seeds you can hold", SEED_CAPACITY),
            Group("Chemicals", CHEMICALS),
            Group("Nursery ornaments", ORNAMENTS),
            Group("Magic plants", MAGIC),
            Group("Everything together: a pot with every upgrade and magic plant", TOTALS),
            Group("Bugs", BUGS + ALL_BUGS),
            Group("Bugs one by one", BUG_LIST),
            Group("Goals, messages and statistics", GOALS),
            Group("Sorting seeds", SORTING,
                  note="Only with the Sort Seeds button setting: a \"Sort Seeds\" button on the Seed Storage "
                       "title bar."),
            Group("Time Warp (patcher)", TIME_WARP, note="Only with the Time Warp setting (on by default), which also turns on the store's Upgrades screen it lives on."),
            Group("Names and letters", TEXT_ENTRY),
            Group("Extra greenhouses (patcher)", EXTRA_GREENHOUSES,
                  note="Only with the 5 extra greenhouses setting (on by default), which also turns on the "
                       "store's Upgrades screen the greenhouses are bought on."),
            Group("Extra nurseries (patcher)", EXTRA_NURSERIES,
                  note="Only with the 5 extra nurseries setting (on by default), which also turns on the "
                       "store's Upgrades screen the nurseries are bought on."),
            Group("Music and sounds", MUSIC),
            Group("Hidden keys, clicks and cheats", HIDDEN),
            Group("Fish Tycoon's topics here", OTHER_GAME),
            Group("Chance and timer index", INDEX),
        ),
    )


SCOPE = (
    Fact(
        "Quick answers: does it have to be in the nursery, or in a particular pot?",
        subs=(
            "Nursery ornaments: no placing at all; each one counts as soon as it is bought.",
            "Magic plants: no. Once found (a plant of the species alive at age 24, or made with "
            "Mutation Liquid) the effect is permanent and reaches every plant, even after your "
            "plant dies or is sold; the nursery's golden-pot display is only a picture.",
            "Plants for sale: they stay in their greenhouse pots, and everything still reaches "
            "them.",
        ),
    ),
    Fact(
        "Do duplicates stack? Magic plants: no; growing more plants of a magic species changes "
        "nothing, the effect is on or off. Nursery ornaments and tool upgrades are owned or not "
        "(one yes/no each), so there is nothing to stack. Plant Tycoon has no creatures.",
    ),
    Fact(
        "Where a plant stands never matters: no effect checks the pot, row or neighbours. All 15 "
        "pots update together.",
    ),
    Fact(
        "A plant for sale stays in its greenhouse pot, so it keeps aging and everything that reaches "
        "plants reaches it: Fruit of Life, the Fertilizer Bomb, the Insta-Grow Vaporbomb, single "
        "doses. No plant updates while you are in the nursery; that time is caught up in the "
        "greenhouse, so a plant can still sell on its last update's health.",
    ),
    Fact(
        "Magic plants are permanent once discovered (a plant of the species alive at age 24, or at "
        "once with Mutation Liquid). Their effects stay after the plant dies or is sold, and reach "
        "every plant; only a new game clears them.",
    ),
    Fact(
        "Nursery ornaments count as soon as they are bought; there is nothing to place. They only "
        "affect visitors.",
    ),
    Fact(
        "Upgrades are game-wide: soil and water upgrades apply to plants potted before them too; "
        "shears, nets and seed boxes apply when used. The full bug collection's bonus is permanent (see Bugs).",
    ),
)

CLOCKS = (
    Fact(
        "Game time = age units (2, 10 or 15 real-time minutes at Fast, Normal and Slow). It is the "
        "game's saved clock turned into units, so it keeps counting while the game is closed and is "
        "caught up in the greenhouse (see Time away). Stop Time (Options, or Space in the "
        "greenhouse) throws the elapsed time away. Game time runs: plant ageing, health, water, "
        "pests, size, seed ripening (7 age units), old age and flowering.",
    ),
    Fact(
        "Real time = the wall clock, the same at every speed:",
        subs=(
            "Plant update check: every 61 real-time seconds, only in the greenhouse, and at once "
            "on entering it. It still fires under Stop Time, but adds no age.",
            "Greenhouse check every 3 real-time seconds: bug arrivals (none under Stop Time), the "
            "random wind-chimes and the music check (see Music and sounds), and the seed shop's "
            "reroll check.",
            "Seed shop reroll: 86401 real-time seconds, counted with the game closed too, but "
            "checked only in the greenhouse, and only one reroll however long you were away.",
            "Nursery check every 2 real-time seconds, only in the nursery: visitors arrive and "
            "plants sell. It keeps going under Stop Time, so plants still sell while time is "
            "stopped. There is no catch-up for time spent elsewhere.",
            "A flying bug flies off 23 real-time seconds after it appears, Stop Time or not; a "
            "crawling bug pauses 2-8 real-time seconds at a time.",
            "Autosave: every 601 real-time seconds, in every screen, but not while a message box "
            "is open. Quitting does not save; only the autosave and opening the Supplies store "
            "save.",
            "Status-bar messages and tips stay 4-5 real-time seconds; nursery price bubbles and "
            "the Sundial's text 5 real-time seconds; splash pages 4 real-time seconds.",
            "Double-clicking a pot needs two clicks within 250 real-time milliseconds.",
        ),
    ),
    Fact(
        "Frame-based (the game draws at most 30 frames per real-time second): watering adds 6, 9 "
        "or 12 water per frame (at most 180, 270 or 360 per real-time second); Insta-Grow adds "
        "0.07 age units per frame, so its 7-14 units take at least about 3.3-6.7 real-time "
        "seconds. Insta-Grow keeps going under Stop Time and while a message box is open over the "
        "greenhouse.",
    ),
    Fact(
        "While a message box is open, the screen behind it is drawn but does not update: no plant "
        "update, bugs or visitors, and no autosave.",
    ),
)

TIME_AWAY = (
    Fact(
        "Plants only update in the greenhouse: every 61 real-time seconds, at once when you enter "
        "it, and when you change the speed in Options. Time spent anywhere else, or with the game "
        "closed, is caught up the next time you enter the greenhouse.",
    ),
    Fact(
        "Time away is not capped: every missed age unit is simulated one by one (infestation, "
        "health, water loss, dryness, old age, death), so plants can die while the game is closed. "
        "The caps in the code act only on the whole real-time seconds left over after the "
        "conversion (normally 0 or 1, kept for the next update), so they never change anything.",
    ),
    Fact(
        "A long catch-up is not exactly like live play:",
        subs=(
            "Its age tests use the plant's final age, not the unit being simulated: dry young "
            "plants shrink only if the final age is below 21, old-age rolls start if the final age "
            "is above 1720, and the species counts as discovered if the final age is 24 or more. A "
            "plant going from age 1650 to 1800 in one catch-up gets 150 old-age rolls instead of 81.",
            "Health and water are clamped to their limits only after the whole catch-up, so health "
            "can climb above 100 and act as a buffer for later units.",
            "A plant that dies part-way can come back: the next unit's health change still runs, "
            "and if it is positive the plant is alive at the end. In live play a dead plant is "
            "never updated again.",
            "Flowering and the age-7 branch roll run once, after the catch-up.",
        ),
    ),
    Fact(
        "Stop Time is saved with the game. Quit while time is stopped and nothing ages or decays "
        "while you are away; the stopped time is thrown away, not banked.",
    ),
    Fact(
        "The game's clock never runs backwards: it keeps the latest time it has seen, also in the "
        "save, so setting the computer's clock back cannot undo time.",
    ),
    Fact(
        "Insta-Grow and the Vaporbomb skip ahead without simulating the skipped units: no water, "
        "health, pest or old-age changes for them.",
    ),
)

AGES = (
    Fact(
        "A seed planted at age 0 starts at health 90. One age unit is 2, 10 or 15 real-time minutes "
        "(Fast, Normal, Slow).",
        patched=(("slider_plant_growth_speed", "the real time since a plant's last update counts the slider's "
                  "times over (0x42DFC2; a part second kept on average), so an age unit takes that many times "
                  "less real time, with every check it runs; time away and the Time Warp count the same way."),),
    ),
    Fact(
        f"Age 7, once: each live branch has {below(100, 10)} chance to die with everything on it "
        "(dead foliage). Foliage-linked bugs can appear from here.",
        patched=(("blue_dead", "brown (dead) parts are drawn pure blue: a dead branch or leaf, and every part of a "
                  "dead plant, is drawn from the foliage's brown picture, whose visible pixels are set to exactly "
                  "RGB(0,0,255) as it loads (alpha kept, so the shape stays), in the greenhouses, the nursery, "
                  "the selling screens and the pruning zoom. Living parts are drawn as before; plants and saves "
                  "are unchanged. (The game draws no wilted flower or head: a dead plant draws no flowers.)"),
                 ("red_dead", "the same, in pure red RGB(255,0,0) (the two settings exclude each other)."),),
    ),
    Fact("Age 21: the plant flowers. Plant Food, Bio-organic Plant Food and the Fertilizer Bomb's "
         "flowers and size only work before 21."),
    Fact(
        "Age 24: mature. The species counts as discovered, the plant can give and take pollen and "
        "can be put up for sale, and flower-linked bugs can appear. Flowers keep opening until age 28.",
    ),
    Fact(
        f"Above age 1720: each unit, {at_most(1000, 9)} chance that the plant dies of old age, "
        "99.3 more age units on average (real time: 3 h 19 min at Fast, 16 h 33 min at Normal, "
        "24 h 50 min at Slow). Age 1720 is 57 h 20 min of real time at Fast, 11 days 22 h 40 "
        "min at Normal and 17 days 22 h at Slow.",
        patched=(("no_old_age_plant_deaths", "plants never die of old age."),),
    ),
    Fact(
        "The greenhouse screen shows no count of its plants or their stages.",
        patched=(("tank_greenhouse_counts", "one line along the top of the greenhouse on screen: \"Plants: "
                  "9 of 15 (5 mature, 2 with buds, 2 seedlings)\", the pots holding a living plant, with "
                  "these same stages (a seedling before age 21, buds from 21, mature from 24); dead plants "
                  "are shown apart as \"Dead: n\"; a second line \"Infested: 2  Unhealthy: 1\" counts living plants "
                  "as the status panel names them (pest flag +0x28 set, else Unhealthy below health 30, "
                  "0x428551). A \"Counts: On/Off\" button on the wall (694, 26) hides them, remembered in "
                  "Greenhouse Counts.ini beside the DLL, never the save. With 5 extra greenhouses it counts "
                  "Greenhouses 2-6 too, "
                  "and once one is bought (the gold arrows show) the lines sit under the greenhouse's name (y 62) "
                  "and the button moves to (646, 4), right of the name. "
                  "Drawn every frame over everything in the greenhouse (at 0x4291D2 in its overlay), under "
                  "only what the hand holds, the bottom bar's text and popups; display only."),),
    ),
)

WATER = (
    Fact("Water runs from 0 to 1000. Planting needs soil and water 200 or more."),
    Fact(
        "The watering can adds 6, 9 or 12 per frame while held over a pot (Tap, Filtered, Isola "
        "water). How much that is per second depends on the frame rate.",
    ),
    Fact(
        "Each age unit a plant loses 6 + difficulty - water level (Easy 0, Normal 1, Hard 2; Tap 0, "
        "Filtered 1, Isola 2): 7 on Normal with Tap water. Pipe Cactus, Pear Cactus, Ball Cactus and "
        "Multiflora lose 3 less.",
        patched=(("slider_plant_thirst", "the loss is multiplied by the slider (0x42E1DC); a part is lost that "
                  "share of the time, by the DLL's own numbers."),),
    ),
    Fact(
        "Too dry (below 100): -1 health per unit, no health gains, and before age 21 "
        f"{below(100, 50)} chance per unit of size -1.",
    ),
    Fact("Too wet (above 900): the pest chance is tripled. There is no other overwatering penalty."),
)

HEALTH = (
    Fact(
        "Health runs from 0 to 100. Each age unit it changes by the plant's class and soil (Common / "
        "Bio-organic / Isola): class A +1 / +3 / +5, B -1 / +1 / +3, C -5 / -3 / +1, D -10 / -5 / +1. "
        "A gain is skipped while the plant is infested or too dry; a loss always applies.",
    ),
    Fact(
        "Classes, from the foliage and flower genes: D if either gene is above 17; otherwise C if "
        "either is even; otherwise B if either is 3, 7, 11 or 15; otherwise A. Common shop seeds are "
        "class A, Endangered B, Extinct C or D.",
    ),
    Fact("A plant at health 0 dies and is never updated again; its ripe seeds can still be "
         "collected, its unripe ones are lost, and its value and price become 0. It stays in its pot "
         "until you dig it up. \"Unhealthy\" shows below 30.",
         patched=(("plant_upgrades", "the Revival Potion brings a dead plant back at health 100 (see "
                   "Chemicals)."),)),
)

PESTS = (
    Fact(
        "Each age unit a clean plant becomes infested on Random(10000) < X, which is X in 8192 (not X "
        "in 10000). X by class and water (Tap / Filtered / Isola): A 10 / 5 / 1, B 20 / 10 / 5, "
        "C 100 / 20 / 10, D 200 / 100 / 50.",
        subs=(
            "Easy: X - X/20. Hard: X + X/20. Water above 900: x3. Fruit of Life: X/3.",
            f"Examples on Normal: class A on Tap water {chance(10000, 10)} per unit; class D on Tap "
            f"water {chance(10000, 200)}.",
        ),
        patched=(("slider_plant_infestation", "X (with every part above) is multiplied by the slider at the roll "
                  "(0x42CBC3): Random(10000) < X x N, the part of a whole rolled by the DLL's own numbers."),),
    ),
    Fact(
        "While infested: -1, -2 or -3 health per unit (Easy, Normal, Hard), "
        f"{below(100, 50)} chance per unit of size -1, no health gains, the sale price looks 3 times "
        "higher to visitors, and pollinating it gives only 1 seed. There is no contagion.",
    ),
    Fact("Insect Poison always cures it. The Fruit of Life magic plant cures it every unit."),
)

SIZE = (
    Fact(
        "Size runs from 50 to 110 and starts at 80. Plant Food and the Fertilizer Bomb raise it; "
        "pests (at any age) and dryness (before age 21) lower it. Above 90 the plant grows more flowers. A size "
        "above 100 looks the same as 100.",
    ),
)


def fo_(gene: int) -> str:
    return part_word("foliage", gene)


def gn_flower(gene: int) -> str:
    """A flower gene with its in-game name: "17 Citrus"."""
    return f"{gene} {part_word('flower', gene)}"


def gg(gene: int) -> str:
    """A gene used for both parts, foliage name then flower name: "13 (Maple / Fourpetal)"."""
    return f"{gene} ({part_word('foliage', gene)} / {part_word('flower', gene)})"


def gn_flowers(genes, sep: str = ", ") -> str:
    return sep.join(gg(g) for g in genes)


def _tier(gene: int, kind: str) -> str:
    if kind == "flower" and gene in NEW_FLOWERS:
        return "Legendary (Unused Flowers, only with that setting)"
    if gene in COMMON_GENES:
        return "Common"
    if gene in ENDANGERED_GENES:
        return "Endangered"
    return "Extinct"


NAMES_AND_NUMBERS = (
    Fact("A plant is a foliage gene and a flower gene. A species is called its flower name then its "
         "foliage name, so flower 13 on foliage 13 is the Fourpetal Maple. Below, each gene is listed "
         "as number and name, with the shop seed tier it comes in (Common, Endangered, Extinct; the "
         "Legendary tier holds the Unused Flowers)."),
) + tuple(
    Fact(f"Foliage {g}: {part_word('foliage', g)}, {_tier(g, 'foliage')}.") for g in STOCK_FOLIAGES
) + tuple(
    Fact(f"Flower {g}: {part_word('flower', g)}, {_tier(g, 'flower')}.")
    for g in list(STOCK_FLOWERS) + list(NEW_FLOWERS)
)

FLOWERS = (
    Fact(
        "At age 21, a plant with no flowers grows them: a counted flowers and b extra ones.",
        subs=(
            "Start a = 1, b = 1. Size above 90: a = 2 or 3, b = 1 or 2 (50.00% each).",
            "Flowers " + ", ".join(gn_flower(g) for g in (1, 3, 4, 5, 6, 7, 8, 10, 15, 19)) + " and "
            + gn_flower(22) + ": a + 1 or 2, b + 0 or 1 (50.00% each).",
            "Fruit of Life: a + 2.",
            "Health below 50: a - 2 and b = 0; below 80: a - 1 and b - 1.",
            f"If a is 0 or less it becomes 1 on {at_least(100, 10)}, else 0. If b is 0 or less "
            f"(also after health below 50) it becomes 1 on {at_least(100, 50)}, else 0.",
        ),
    ),
    Fact(
        "Extra flowers are real flowers, but while there are any, all flowers are drawn at 70% "
        "bloom; snipping extras raises the bloom. Bloom only changes the look.",
    ),
    Fact(
        "A plant that got flowers from Bio-organic Plant Food or the Fertilizer Bomb before age 21 "
        "never grows its natural flowers.",
    ),
)

SEEDS = (
    Fact(
        "Pollen can go from a live mature plant (24+) to another live mature plant that is not "
        "pollinated yet. It gives 5, 4 or 3 seeds (33.33% each), or 1 if the target is infested. A "
        "plant is pollinated only once: when its seeds are all picked it gives no more.",
        patched=(("plant_upgrades", "Revita-Seed makes a plant that has given all its seeds a fresh "
                  "plant again for seeds (see Chemicals)."),),
    ),
    Fact(
        "Seeds ripen one per age unit: the first 3, 4, 5 or 7 units after pollination (5, 4, 3 "
        "seeds, infested), and all are ripe after 7 age units: 60-70 real-time minutes at Normal "
        "(12-14 min at Fast, 90-105 min at Slow).",
    ),
    Fact(
        "Breeding has no randomness: the seed's foliage is the parents' foliages averaged and "
        "rounded up, and the same for the flower. Every seed of one pollination is the same.",
        patched=(("new_flowers", f"if either parent has a new flower ({gn_flower(24)} to {gn_flower(37)}) and the flower sum is "
                  f"odd, the flower is rounded down or up ({chance(2, 1)} each), one roll per "
                  "pollination; every seed of that pollination is still the same."),),
    ),
    Fact(
        f"Throwing a seed away pays by its flower: above 17 $10, even $5, {gn_flowers((3, 7, 11, 15))} $3, other odd $1. "
        "The seed box holds 40, 80 or 120 seeds by level.",
    ),
)

MUTATION = (
    Fact(
        "Mutation Liquid ($1000, 3 doses) works on any planted plant, at any age. "
        f"{chance(2, 1)}: the flower moves one step up or down ({chance(2, 1)} each); otherwise "
        "the foliage does, and the plant regrows in its new shape. Above 23 becomes 22, 0 becomes 2.",
        patched=(("new_flowers", "the flower steps over 1-37: a Tilia flower (23) can step up into the "
                  f"new flowers ({gn_flower(24)}), and 38 bounces back to {gn_flower(36)}. The foliage still stays within 1-23."),),
    ),
    Fact("The new species counts as discovered at once, and becomes a magic plant at once if it is "
         "one. These are the only random gene changes in the game.",
         patched=(("new_flowers", "breeding with a new flower also rounds an odd flower sum at "
                   "random (see Pollination and seeds)."),)),
)

SHOP_SEEDS = (
    Fact(
        "The seed shop offers 3 seeds of each tier and rerolls them after 86401 real-time seconds; "
        "only once, however long you were away. The reroll is checked every 3 real-time seconds in "
        "the greenhouse only, and it refills shelves you bought out. Nothing else in the store has "
        "a stock or a timer: chemicals, tool upgrades and ornaments can be bought at any time "
        "(the chemical tray and the seed tray have limited room).",
        patched=(("seed_refresh_key", "pressing R (or r) in the Supplies store rerolls all nine "
                  "packets at once with the same roll (0x41DC60, so the same odds), Legendary Seeds "
                  "included with Add new store upgrades and items. The next daily reroll still comes "
                  "at its usual time."),
                 ("slider_plant_store_prices", "every price in the store is the price x slider, rounded down, at "
                  "least $1: the purchase dialog's price (dialog + 0x84) is scaled where it is set (after each "
                  "seed packet's price, 0x430A3E to 0x431378; a tool's, 0x431551; a nursery item's, 0x432155; a "
                  "chemical's, 0x432721), so its Price line, cash test and charge agree, and Store Upgrades and "
                  "Items' own prices (Time Warp, Add $1,000, seed boxes, greenhouses, its tips) are scaled the "
                  "same way. $0 (Everything is Free, Free upgrades) stays $0."),),
    ),
    Fact(
        f"Common ($50): each gene {gn_flowers((1, 5, 9))} (20.001% each), {gn_flowers((13, 17), ' or ')} (19.998% each), so a Common seed "
        "is the magic Fourpetal Maple 3.999% of the time.",
    ),
    Fact(f"Endangered ($200): each gene {gn_flowers((3, 7, 11), ', ')} or {gn_flower(15)} (exactly 25% each). 1 seed in 16 is the magic "
         "Rosaceae Fern."),
    Fact(
        f"Extinct ($2000): each gene, separately, is {gn_flowers((18, 19), ' or ')} ({each(6, 0)} each) or "
        f"{gn_flowers((20, 21, 22, 23))} ({each(6, 5)} each) on {below(100, 15)}, otherwise one of "
        f"{gn_flowers(range(2, 17, 2))} (exactly 1 in 8 "
        "each).",
    ),
    Fact(
        "Legendary Seeds: not in the unpatched game.",
        patched=(("plant_upgrades", "three at a time on the store's Upgrades view, $5000 each, "
                  "rerolled with the stock seeds (once per 86401 real-time seconds): foliage "
                  f"Random(23) + 1 (1-16 {each(23, 0)} each, 17-23 {each(23, 22)} each; foliage 1 is {fo_(1)} and 23 is {fo_(23)}), flower one "
                  f"of the 14 new flowers {gn_flower(24)} to {gn_flower(37)} (24-31 {each(14, 0)} each, 32-37 {each(14, 13)} "
                  "each), so class D. Besides these, only Mutation Liquid and breeding from a "
                  "new-flower plant give the new flowers."),
                 ("free_upgrades", "they cost $0, still three per restock, each needing room in the "
                  "seed tray."),),
    ),
)

NEW_GAME = (
    Fact(
        f"A new game starts with $250, four plants in the first row (genes from {gn_flowers((1, 5, 9, 13, 17))}, "
        "never the magic Fourpetal Maple), aged as if 4799 real-time seconds had passed at the "
        "current speed (age 8 at most), with health 70-89 and water 400.",
    ),
    Fact(
        "Seed storage starts with a Citrus Maranta, a Jalapa Ball Cactus and two random Common-type "
        "seeds; the seed tray with four Common-type seeds that include foliage 1 (Reptans) and 17 (Ball Cactus) and flower "
        "1 (Spotted) and 17 (Citrus).",
    ),
)

# The Radioactive Plant Formula's price rule (Store Upgrades and Items, the owner 2026-10-31: "Always
# pays the max"; native/ftfp_plant_upgrades/ftfp_plant_upgrades.c, sale_price), shown under the
# formula, its Bomb and in Selling.
RADIOACTIVE_PRICE = (
    "Treated plants sell for the highest possible price: every live plant a Radioactive Plant Formula "
    "dose reaches, from the bottle or from the Formula Bomb, is marked as treated. When a visitor buys a "
    "treated plant you are paid its species' highest selling price instead of your asking price: the "
    "highest asking price a visitor still buys at with every effect at its best (the Golden Berries of "
    "Wealth, two Plant Food doses, 2 or more cut parts, a healthy flowering plant), that is the highest "
    "P from 1 to 9999 whose price seen P' stays below 2V; the Breeding Guide's Highest selling with Max "
    "effects. Example: a treated Fabled Lemonbush (V = 250) always sells for $1186. That one price goes "
    "into your cash and Money Earned. Whether and when it sells is still decided by your asking price "
    "and the plant as it is: the same Random(1300) roll every 2 real-time seconds in the nursery (see "
    "Selling and visitors). The mark is part of the pot's record, so it stays with the plant through "
    "moves between greenhouses (Extra Greenhouses), going on sale or off sale, every nursery, saves and "
    "loads, and no time passing (real time or age units) wears it off; with Extra Greenhouses the "
    "nurseries not on screen pay it too when they sell. It ends when the plant is sold, dies (a plant "
    "the Revival Potion brings back is not treated) or a new plant is planted in its pot. Where the "
    "treated price shows: beside the set price, as \"Treated: $M\" (M the price a sale pays), in two "
    "places only: the nursery's bottom bar, after \"Asking Price: $P\" when you click a treated plant "
    "for sale and after \"Plant sold! Price: $P\" when one is sold (there M is what it was paid); and "
    "the Set Price of Plant window (the greenhouse's Price button), under its price, for a treated "
    "plant, following the price as you type it. Nowhere else: the greenhouse panel's \"Price: $P\" and "
    "the rest of the greenhouses show only the set price."
)

SELLING = (
    Fact(
        "A plant can go up for sale when it is alive and mature (24+). When it sells you get the "
        "species' asking price P.",
        patched=(("slider_plant_sale_prices", "the cash (and Money Earned) is the price paid, P or the treated "
                  "price, times the slider, rounded down (0x435CD8, 0x435D1B): the difference goes through the "
                  "game's own cash add, which keeps the cash within its limits; the asking price and so the "
                  "sale odds are unchanged."),
                 ("plant_upgrades", "a plant treated with the Radioactive Plant Formula (or its Bomb) is "
                  "paid its species' highest selling price instead (never less than P), in every nursery; "
                  "its chance to sell is still P's, as below. " + RADIOACTIVE_PRICE),),
    ),
    Fact(
        "A plant stays for sale until you take it off sale (the Sell button, or a visitor buys it). "
        "A dead plant is taken off sale at every update while it is dead. No chemical takes a plant "
        "off sale.",
        patched=(("plant_upgrades", "the new chemicals (the Radioactive Plant Formula and its Bomb, "
                  "Revita-Seed and the Revival Potion) never take a plant off sale either, and the Revival "
                  "Potion puts a plant that was for sale when it died back on sale (see Chemicals)."),),
    ),
    Fact(
        "Every 2 real-time seconds in the nursery, each plant for sale rolls Random(1300) <= k x E, "
        "with E = half the visitors browsing, rounded down. Visitors see a price P' (below) and "
        "compare it with the species' value V:",
        subs=(
            "Only in a game started with the tutorial, before your first sale: k = 70 when P' is "
            "below 3V.",
            "P' at least half below V (not infested): k = 30.",
            "P' below V by less than half (not infested): k = 10.",
            "P' from V to 1.5V, or an infested plant below V: k = 5.",
            "P' above 1.5V and below 2V: k = 2.",
            "P' of 2V or more: never sells.",
            f"Examples: k = 5 with 10 visitors browsing (E = 5), {at_most(1300, 25)}; k = 30 with "
            f"20 browsing, {at_most(1300, 300)}.",
        ),
    ),
    Fact(
        "Visitors see the price P changed, in this order: x5 if over-pruned (the root cut, or more "
        "than 65% of parts cut), otherwise -1/8 with 2 or more cut parts; +1/3 with dead foliage; "
        "+1/4 below health 15; x2 with no flowers (unless over-pruned); -1/5 for one Plant Food "
        "dose and again for a second; x3 if infested; -1/4 with the Golden Berries of Wealth.",
    ),
    Fact(
        "Visitors: up to 8 + 47 x S / 78 (8-55), where S is 2 per plant for sale, 1 or 4 per "
        "ornament (see Nursery ornaments), 4 for the Rose of Joy, 2 per other magic plant and 4 for "
        f"the full bug collection. Every 2 real-time seconds in the nursery, below the limit, "
        f"{below(100, 55)} chance that "
        "1, 2 or 3 arrive (33.33% each); the count can overshoot the limit by 2.",
    ),
    Fact(
        "A new visitor stays on Random(100) < 20 + 60 x T / 67, between 20.02% and 80.04%; T counts "
        "like S with the Fountain at 5 and the Sign, Fence, Gate and Refurbishment at 2, and no bug "
        f"bonus. After each activity a visitor leaves on {below(100, 20)}.",
    ),
    Fact("Visitors' thought bubbles only comment on the plant (no flowers, pruned, cheap, expensive, "
         "unhealthy, dead foliage, pests, fair); they change nothing."),
)

PRICES = (
    Fact(
        "There are 529 species: 23 foliages x 23 flowers (genes 1-23); the price setup (0x41DBD0) "
        "walks the same 23 x 23 value and price cells. The Statistics screen's Species Discovered "
        "(0x44C572-0x44C59F) counts the discovered flags of those 23 x 23 species, so it tops out "
        "at 529; no screen shows a total, and the tip \"There are over 500 different species of "
        "Plants!\" is the only other figure.",
        patched=(("new_flowers", "851 species: 23 foliages x 37 flowers (the 14 unused flowers, genes "
                  "24-37, Nightingale to Prunus), 322 more. Species Discovered (from 0x44C5A1) adds the discovered new species, "
                  "so it tops out at 851."),),
    ),
    Fact(
        "Each species has a value V = its foliage's base + its flower's add, with 8 exceptions "
        "(the top is the Fabled Lemonbush at 250).",
    ),
    Fact(
        "At a new game each species' asking price P is V minus d on "
        f"{at_most(100, 50)}, otherwise V plus d, with d = Random(V/2).",
    ),
    Fact(
        "Except after a save that has found the Flower of Knowledge: then a new game prices "
        "every species at V + 3 x (V/4 rounded down), the Flower of Knowledge price, though the "
        "new game has not found it. The new game (0x41EF30) prices every species (0x41DBD0, "
        "called at 0x41EFB8) before it clears the magic plant flags (0x41F170), so the price "
        "setup reads the Flower of Knowledge flag of the save that was loaded before it. The game "
        "loads your last save when it starts, so starting a new slot right after opening the game "
        "is enough.",
        label="E",
        patched=(("fix_vanilla_bugs", "the new game clears the magic plant flags (the same seven bytes, "
                  "0x2180-0x2186) just before its price setup (0x41EFB8 calls 0x464950, which clears them "
                  "and goes on to 0x41DBD0), so a new game always gets the normal prices. Finding the "
                  "Flower of Knowledge still raises them. A save already priced this way is re-priced "
                  "the first time it loads (the load's call at 0x41EEF9 goes through 0x464970): when its "
                  "Flower of Knowledge flag is clear and every species it has not discovered (V of 4 or "
                  "more) asks exactly V + 3 x (V/4), those species get V -+ Random(V/2) as at a new game. "
                  "Without the flag no price can be that high (Random(V/2) is at most V/2 - 1). "
                  "Discovered species keep their prices, which you may have set; a save with any other "
                  "undiscovered price, or that has found the Flower of Knowledge, is left alone. Nothing "
                  "else changes, and the game saves the new prices at its next save."),
                 ("new_flowers", "the 322 new species are priced the same way: the Flower of Knowledge "
                  "price at a new game in the stock game, the normal prices with Fix Vanilla Bugs, and a "
                  "save's New Flowers file is re-priced by the same rule as it loads.")),
    ),
    Fact(
        "Discovering the Flower of Knowledge resets every asking price to V + 3 x (V/4 rounded "
        "down), once, "
        "overwriting prices you set.",
    ),
    Fact(
        "\"Set species price\": typed values above 9999 become 9999. The arrows step by 1, 5, 10, "
        "25 or 100 by price, never below 1 and with no top; they apply at once and Cancel does not "
        "undo them.",
        patched=(("optimize_prices", "an \"Optimize Prices\" button on the Nursery's bottom bar asks Yes/No "
                  "and then sets every discovered species' asking price to the Breeding Guide's best price per "
                  "day: the price P (1 to 9999) with the most money per real day for one pot kept selling the "
                  "species at Normal speed (24 age units to grow, then a nursery tick every 2 real-time seconds "
                  "until it sells), for a healthy, flowering plant with no Plant Food or pruning, the price "
                  "seen a quarter lower with the Golden Berries of Wealth, and visitors at the limit 8 + "
                  "47 x S / 78, all browsing, S counting the ornaments owned, the magic plants found, the full "
                  "bug collection and all 15 sale spots filled. It writes only the asking price of discovered "
                  "species (the Unused Flowers too with that setting) and says how many it set."),),
    ),
    Fact(
        "The highest asking price that sells is the largest P whose price seen P' stays below 2V (the "
        "buy roll, 0x436BE0). For a healthy, flowering, unpruned plant without Plant Food or pests that "
        "is 2V - 1; with the Golden Berries of Wealth (P' = P - P/4) it is the largest P with P - P/4 "
        "below 2V, higher (V = 100: 199 without, 265 with; V = 250: 499 and 665). The Golden Berries "
        "(state + 0x2183, read at 0x436E22) are the only save-wide step of the price seen. The others "
        "are each plant's own: Plant Food and 2+ cut parts lower that plant's P' (a higher limit for "
        "it), dead foliage, health below 15, no flowers, over-pruning and pests raise it. Visitors, "
        "ornaments, magic plants and bugs change only E (the odds), never the limit, and the Flower of "
        "Knowledge only resets asking prices. Above 1.5V the roll is the lowest, k = 2, so plants at "
        "the limit sell much more slowly than at the best price per day. The one exception is a "
        "tutorial game before its first sale (k = 70 below 3V, see Selling).",
        patched=(("optimize_prices", "a \"Max Prices\" button, left of Optimize Prices on the Nursery's brick "
                  "strip (x 449-611, y 561-599), asks Yes/No (\"Set every discovered species to its highest "
                  "selling price? Plants at this price sell much more slowly.\") and then sets every "
                  "discovered species' asking price to that limit for a healthy, flowering, unpruned plant "
                  "without Plant Food or pests, with the Golden Berries of Wealth if the save has found them "
                  "(read when you click). The per-plant effects are left out, as they differ plant by plant, "
                  "and visitors are not read, as they change only the odds. It writes only the asking price "
                  "of discovered species (the Unused Flowers too with that setting) and says how many it "
                  "set."),),
    ),
)

TOOLS = (
    Fact(
        "Upgrades are bought in the Supplies store's Tool Upgrades column, each needing the one "
        "before, and work game-wide at once: every pot, including plants already potted and plants "
        "for sale.",
    ),
    Fact(
        "Soil: Common (from the start), Bio-organic $850, Soil from Isola $3000. It sets each age "
        "unit's health change by the plant's class (Common / Bio-organic / Isola):",
        subs=(
            "Class A +1 / +3 / +5, B -1 / +1 / +3, C -5 / -3 / +1, D -10 / -5 / +1.",
            "So only Isola soil keeps every class healthy; on Common soil a class D plant loses 10 "
            "health a unit. A gain is skipped while the plant is infested or too dry.",
        ),
    ),
    Fact(
        "Water: Tap (from the start), Filtered $650, Water from Isola $2700. Three effects (Tap / "
        "Filtered / Isola):",
        subs=(
            "The watering can adds 6 / 9 / 12 water per frame held over a pot.",
            "Each unit a plant loses 6 + difficulty minus 0 / 1 / 2 water (see Water).",
            "The pest odds X out of 10000 per unit: class A 10 / 5 / 1, B 20 / 10 / 5, C 100 / 20 / "
            "10, D 200 / 100 / 50 (see Pests).",
        ),
    ),
    Fact(
        "Shears: Dull (from the start), Sharp $500, Golden $1200. They change what pruning does "
        "(below): Sharp shears hurt a green part or flower less than Dull ones, Golden shears never "
        "hurt it, and Golden shears heal more when cutting a dead part.",
    ),
    Fact(
        "Net: Crude Butterfly Net (from the start), Large $1000, Golden $4500. The Large and Golden nets catch in "
        "a 60 x 40 box instead of 40 x 25. With the Golden net held, flying bugs only flee when the "
        "cursor is within 40 x 25 instead of 70 x 65, so they are much easier to catch.",
    ),
    Fact(
        "Seed boxes: First (from the start), Second $700, Third $700. Each opens a 40-seed drawer in "
        "Seed Storage: 40, 80 or 120 seeds. With every unlocked drawer full, the greenhouse says "
        "\"Your seed box is already full!\" and the seed is not moved.",
        patched=(("plant_upgrades", "one Extra Seed Box item on the store's Upgrades view, beside the Extra "
                  "Greenhouse, sells the Fourth to Ninth Seed Box one click at a time, in order ($1000 each, a "
                  "Yes / No each, the tooltip saying which is next, e.g. \"Extra Seed Box 4 of 6\", a tick "
                  "once all six are owned). The Fourth to Sixth open a second 120-seed chest, the Seventh to "
                  "Ninth a third: "
                  "gold arrows on the Seed Storage title bar step through boxes 1-3, 4-6 and 7-9 (each "
                  "chest once it has a box, then round again), and the greenhouse fills boxes 4-6 once 1-3 "
                  "are full, then 7-9. See How many seeds you can hold."),
                 ("free_upgrades", "the Extra Seed Box costs $0, its boxes still in order."),
                 ("sort_seeds", "a Sort Seeds button sorts every unlocked box (see Sorting seeds).")),
    ),
    Fact(
        "Shears on a dead part (plant alive): Dull +0 to +3 health, Sharp +0 to +3, Golden +2 to +6. "
        "On a green part or a flower: Dull -10 to -24, Sharp -7 to -13, Golden no damage. Pruning "
        "can kill a plant.",
    ),
    Fact(
        "Automatic Sprinklers: not in the unpatched game.",
        patched=(("plant_upgrades", "Automatic Sprinklers ($10,000), on the store's Upgrades view (the tool "
                  "shelf, under the Extra Greenhouse), bought once: at the top of every age unit of every "
                  "live potted plant (time away and the Time Warp unit by unit, before that unit's pest "
                  "roll reads the water) and after each update, the water is set to 800. The best band is "
                  "108-900: below 100 after a unit's drop (6 + difficulty - the water upgrade, at most 8) "
                  "the plant is too dry (-1 health, no health gain, size loss before age 21); above 900 "
                  "the pest odds triple; nothing else reads the water, so 800 is never dry and never too "
                  "wet (it rests at 792-800). Nothing in the update raises the water; water you add by "
                  "hand above 900 is back at 800 before the next pest roll. Dead plants and empty pots are never watered. A purchase waters every "
                  "live plant at once. Click it again on the Upgrades view and answer Yes to unpurchase "
                  "it: it stops at once, nothing it did is undone, there is no refund and buying it again "
                  "costs the full price. Kept per save slot in \"Plant Tycoon Fix Patcher Data\\Auto "
                  "Upgrades <slot>.dat\"; a new game starts without it."),
                 ("extra_greenhouses", "Greenhouses 2-6 too, on screen or not."),
                 ("free_upgrades", "Automatic Sprinklers cost $0."),),
    ),
    Fact(
        "Auto-Healer: not in the unpatched game.",
        patched=(("plant_upgrades", "Auto-Healer ($10,000), on the store's Upgrades view (the chemicals "
                  "shelf, beside the Formula Bomb), bought once: at the top of every age unit of every "
                  "live potted plant and after each update, pests are cleared (each cure counts under "
                  "Plants Cured, as Insect Poison counts) and health is set to 100. Pests and health "
                  "(Dead, Infested, Unhealthy) are the game's only plant problems; dead parts come from "
                  "the age-7 branch roll, part of how the plant grows, and stay (the Radioactive Plant "
                  "Formula brings them back). It never revives a plant: one at health 0 is dead (the "
                  "Revival Potion's job), and one that dies of old age during a catch-up is left as the "
                  "game leaves it. Old age still ends a plant's life (No old age plant deaths stops "
                  "that). A purchase heals every live plant at once. Unpurchase as the sprinklers; kept "
                  "in the same \"Auto Upgrades <slot>.dat\"."),
                 ("extra_greenhouses", "Greenhouses 2-6 too, on screen or not."),
                 ("free_upgrades", "the Auto-Healer costs $0."),),
    ),
)

CHEMICALS = (
    Fact(
        "The chemical tray (the bottom row of the greenhouse's Tools box, under the four tools) has 4 "
        "slots, one chemical per slot with its doses (0x416410-0x416700: four records at state + "
        "0x53F84). Buying a chemical you already hold adds its doses to that bottle, else it takes the "
        "first free slot; with all 4 slots holding other chemicals the store says \"There is no room in "
        "your Chemical Tray.\" (0x4164B0). Pointing at a bottle shows a tooltip with its name and doses "
        "(0x4277A3, made the first time you point at that slot). The tray is "
        "shared by every greenhouse and shown in the store too.",
        patched=(("extra_chemical_slots", "once Extra Chemical Slots is bought on the store's Upgrades "
                  "screen ($10,000), a gold arrow on either side of the Tools box turns to a second page of 8 "
                  "slots in both rows of the box (the tools stay on page 1): 12 chemical slots in all. "
                  "Buying stacks onto the same chemical on either page, else fills the first free slot "
                  "of page 1, then of page 2; the tray is full only when all 12 are. Every slot's "
                  "tooltip says the chemical's name and \"N doses left\". A held bottle can be put on "
                  "any other slot (moved, stacked or swapped). The store's own tray picture shows "
                  "page 1."),),
    ),
    Fact("A chemical dose is used up before its effect is checked: using one where it cannot work "
         "wastes the dose."),
    Fact(
        "The Trash bin (by the cash) takes seeds and plants only. Seeds held from the seed tray "
        "or taken from a plant are sold for their value with the bin's sound, no question; a plant "
        "(selected, or dragged there) goes after \"Delete this plant?\" while it lives, at once when "
        "it is dead. A chemical bottle let go or clicked on the bin stays on the cursor, and the tools "
        "(the watering can, the shears, the net and the other tools on the rack) never reach the bin: "
        "neither can be thrown away. "
        "Clicking the bin while holding anything but a tool, with a plant selected, asks about that "
        "plant.",
        patched=(("plant_upgrades", "the Radioactive Plant Formula, the Formula Bomb, the Revival Potion "
                  "and Revita-Seed, held from the chemical tray and let go or clicked on the bin, are "
                  "thrown away with every dose left in the bottle, with the bin's sound and no question, "
                  "as a seed packet is (no money back: chemicals have no trash value). Only that bottle "
                  "goes: another bottle of the same chemical stays, and a selected plant is not asked "
                  "about or deleted. The game's own chemicals and the tools still never go in the bin. "
                  "The tray is shared by every greenhouse, so this is the same in Greenhouses 2-6."),
                 ("fix_vanilla_bugs", "every chemical bottle held from the tray (the game's own too, either "
                  "page with Extra Chemical Slots) let go or clicked on the bin is thrown away with every dose "
                  "left, with the bin's sound and no question, as a seed packet is; a selected plant is not "
                  "asked about or deleted. The tools still never reach the bin."),),
    ),
    Fact("Most chemicals act on the one pot you use them on, which must hold a plant (a plant for "
         "sale too). The Fertilizer Bomb and the Insta-Grow Vaporbomb act on every pot with a live "
         "plant."),
    Fact("Plant Food ($75, 15 doses): before age 21, size +5 to +14. Each dose also makes visitors "
         "see the price 1/5 lower, for up to 2 doses."),
    Fact("Vitamins ($125, 3 doses): health +5 to +14, up to 100."),
    Fact("Insect Poison ($65, 5 doses): cures pests, always."),
    Fact("Bio-organic Plant Food ($175, 25 doses): before age 21, adds flowers."),
    Fact("Plant Rescue Formula ($150, 1 dose): health to 100, if the plant is alive."),
    Fact(
        "Fertilizer Bomb ($150, 1 dose): every live plant gets health +3 to +7; those under age 21 "
        "also get flowers and size +5 to +14, which counts as a Plant Food dose.",
    ),
    Fact(
        "Insta-Grow ($250, 5 doses): the plant gains 7 to 14 age units (1 in 8 each) at 0.07 units "
        "per frame, so over 100-200 frames (its real-time length depends on the frame rate), with no "
        "water, health, pest or old-age changes for them. The Vaporbomb ($1500, 2 doses) does it to "
        "every live plant.",
    ),
    Fact("Mutation Liquid ($1000, 3 doses): changes one gene of the plant; see Mutation Liquid."),
    Fact(
        "Radioactive Plant Formula: not in the unpatched game.",
        patched=(("plant_upgrades", "Allows treated plants to sell at max price, regardless of their set value. "
                  "On the store's Upgrades view, $10,000, 3 doses, one pot per dose. "
                  "On a live plant: health 100, every dead (brown) part alive again, every hidden "
                  "branch of its shape grown, size 110 (the largest), grown to age 28 (full bloom), "
                  "flowers on every flower spot of every live, uncut part (its spots filled up to 6 "
                  "per part), no later dead leaves, and always 5 seeds: if it is already pollinated, all "
                  "5 of its seeds (less any already picked) are ripe at once; if not, its next "
                  "pollination gives all 5 (not 5, 4 or 3, and 5 even if infested). A plant planted "
                  "later in that pot does not inherit this. A dead plant stays dead. A plant for sale "
                  "stays for sale at its price. The Formula Bomb gives every plant it reaches the same. "
                  + RADIOACTIVE_PRICE),
                 ("free_upgrades", "it costs $0 (it still needs room in the chemical tray)."),),
    ),
    Fact(
        "Radioactive Plant Formula Bomb: not in the unpatched game.",
        patched=(("plant_upgrades", "Allows treated plants to sell at max price, regardless of their set value. "
                  "On the store's Upgrades view, under the formula, $30,000, 3 doses; "
                  "the Fertilizer Bomb's art made rainbow. Used like the Fertilizer Bomb: one bomb gives "
                  "every pot the Fertilizer Bomb reaches (every live plant in the greenhouse on screen) "
                  "exactly one Radioactive Plant Formula dose, with all of its effects: each of those "
                  "plants is treated and sells for its species' highest selling price (see Radioactive "
                  "Plant Formula and Selling and visitors)."),
                 ("free_upgrades", "it costs $0 (it still needs room in the chemical tray)."),),
    ),
    Fact(
        "Revival Potion: not in the unpatched game.",
        patched=(("plant_upgrades", "on the store's Upgrades view, beside the formula, $10,000, 3 doses, "
                  "one pot per dose. On a dead plant: alive again at health 100. Its age clock restarts "
                  "from now (the time it lay dead is not played as time away), and its value and price "
                  "are set again by the game's own rules (they were 0 while it was dead). Parts that were "
                  "dead before it died stay dead, as with the game's own healing (prune them or use the "
                  "formula); seeds that had not ripened when it died stay lost. A plant that was for sale "
                  "when it died is for sale again (while it was dead the game took it off sale every "
                  "update); if the nurseries already hold as many plants for sale as they can (with Extra "
                  "Greenhouses: 15 per nursery owned, counting every greenhouse), it stays off sale and a "
                  "message says so. On a live plant it does nothing (the dose is used)."),
                 ("free_upgrades", "it costs $0 (it still needs room in the chemical tray)."),),
    ),
    Fact(
        "Revita-Seed: not in the unpatched game.",
        patched=(("plant_upgrades", "on the store's Upgrades view, beside the Revival Potion, $2,500, 3 "
                  "doses, one pot per dose. On a plant that has given all its seeds (pollinated, and "
                  "all 5 seed places used, by picking or by the infested and 4-or-3-seed rolls): it is "
                  "a fresh plant again for seeds, so it can be pollinated again and gives 5, 4 or 3 "
                  "seeds (1 if infested) by the usual rules. On any other plant it does nothing (the "
                  "dose is used)."),
                 ("free_upgrades", "it costs $0 (it still needs room in the chemical tray)."),),
    ),
    Fact(
        "Muta-Flower and Muta-Foliage: not in the unpatched game.",
        patched=(("plant_upgrades", "on the store's Upgrades view, on the chemicals shelf's third row, "
                  "$2,500 each, 3 doses, one pot per dose. Each is the Mutation Liquid for one part only, "
                  "used the same way: on any planted plant with a foliage, at any age, live or dead. "
                  "Muta-Flower always steps the flower, Muta-Foliage always the foliage (the Mutation "
                  f"Liquid picks one at {chance(2, 1)}), one step up or down at {chance(2, 1)} each, with "
                  "the Mutation Liquid's own bounces: a flower above 23 becomes 22, a foliage of 24 "
                  "becomes 22, 0 becomes 2. The other part never changes. Muta-Foliage regrows the plant "
                  "in its new shape, as the Mutation Liquid does. Everything else is the Mutation "
                  "Liquid's too: the new species is discovered at once (no age needed) and becomes a "
                  "magic plant at once if it is one. The change is immediate."),
                 ("new_flowers", "Muta-Flower steps the flower over 1-37, as the Mutation Liquid does: a "
                  "Tilia flower (23) can step up into the new flowers (24), and 38 bounces back to 36. "
                  "Without it the new flowers are never reached."),
                 ("free_upgrades", "they cost $0 (they still need room in the chemical tray)."),),
    ),
)

ORNAMENTS = (
    Fact(
        "Nursery ornaments only bring visitors; they count as soon as they are bought (there is "
        "nothing to place) and visitors walk over to look at them. Each adds to two scores (see "
        "Selling and visitors):",
        subs=(
            "Stone Turtle $50, Sundial $150, Weather Vane $75, Charming Lantern $125, Owl Statuette "
            "$100, Country Wheelbarrow $300, Bird House $60, Cherub Statuette $325, Bench $550 and "
            "Cash Register $750: +1 to the visitor limit score S and +1 to the stay score T.",
            "Sign $675, Fence $1800, Gate $1000 and Refurbishment $2500: +4 to S and +2 to T.",
            "Fountain $4500: +4 to S and +5 to T.",
            "S sets the most visitors at once (8 + 47 x S / 78, rounded down; 1 point is about 0.6 "
            "visitors); T sets how likely a new visitor stays (20 + 60 x T / 67 out of 100).",
        ),
    ),
)

MAGIC = (
    Fact(
        "How a magic plant is found: a plant of its species alive (health above 0) at age 24 or "
        "more at a plant update in the greenhouse, or at once when a Mutation Liquid dose turns a "
        "plant into it (any age; passing through it counts even if a later dose moves on). Each is "
        "found once and stays found until a new game.",
        subs=(
            "On finding it, its message shows once in the greenhouse (within about 3 real-time "
            "seconds), with either answer to the tutorial question. The message says it was "
            "repotted and moved to the nursery; in fact your plant stays in its greenhouse pot and "
            "can be sold or bred like any other. The nursery shows a separate display plant of the "
            "species in a golden pot, and clicking it shows the message again.",
            "Every found magic plant is a place visitors walk to and adds 2 points to the visitor "
            "score S and the stay score T (the Rose of Joy 4). The Statistics screen counts them.",
            "Breeding: a seed's gene is the parents' genes averaged and rounded up, so foliage f "
            "needs parent foliages adding up to 2f - 1 or 2f, and the same for the flower. Two "
            f"Common seeds (genes {gn_flowers((1, 5, 9, 13, 17))}) or two Endangered ({gn_flowers((3, 7, 11, 15))}) give only odd "
            "genes; a Common with an Endangered gives only even genes 2-16. Averaging never leaves "
            "the parents' range.",
            "Mutation Liquid: each dose moves the flower (50%) or the foliage (50%) one step up or "
            "down (50% each), so a plant one step from a magic one reaches it with 1 dose in 4.",
        ),
    ),
    Fact(
        "Magic Tree of Fragrance, Fourpetal Maple (foliage 13 Maple, flower 13 Fourpetal), class A, value V = 44.",
        subs=(
            "Easiest of all: the two seeds every new game starts with in Seed Storage, the Citrus "
            "Maranta (9, 17) and the Jalapa Ball Cactus (17, 9), always breed it.",
            "Common shop seeds: 3.999% per seed (11.52% that at least one of the three on the "
            "shelf is one). Also Common seed Jalapa Maranta (9, 9) x Citrus Ball Cactus (17, 17), or Endangered seed Fragrant Lemonbush (11, 11) x Venomous Pipe Cactus (15, 15).",
            "Mutation Liquid from Extinct seed Blazing Bamboo (12, 12), Aureus Bamboo (12, 14) or Blazing Rare Oak (14, 12): 1 in 8 within 2 doses.",
            "Effect: bugs appear 1 point more often (+1.001% per 3-real-time-second greenhouse "
            "check).",
        ),
    ),
    Fact(
        "Rose of Joy, Rosaceae Fern (7, 7), class B, V = 75.",
        subs=(
            "Endangered shop seeds: exactly 6.25% per seed (17.60% that one of the three is). Or "
            "breed Common seed Bluestar Astera (5, 5) x Jalapa Maranta (9, 9), Common seed Jalapa Astera (5, 9) x Bluestar Maranta (9, 5), or Endangered seed Daisy Grass (3, 3) x Fragrant Lemonbush (11, 11).",
            "Mutation Liquid from Rosaceae Gladiatus (6, 7), Rosaceae Ananas (8, 7), Mystic Fern (7, 6) or Viola Fern (7, 8): 1 in 4 per dose.",
            "Effect: 4 points to the visitor score S and the stay score T instead of 2. Nothing "
            "else.",
        ),
    ),
    Fact(
        "Flower of Knowledge, Nox Orchid (4, 4), class C, V = 95.",
        subs=(
            "Extinct shop seeds: 1.1285% per seed. Or breed Common seed Bluestar Astera (5, 5) x Endangered seed Daisy Grass (3, 3), or "
            "Common seed Bluestar Reptans (1, 5) x Endangered seed Daisy Fern (7, 3).",
            "Mutation Liquid from Nox Grass (3, 4), Nox Astera (5, 4), Daisy Orchid (4, 3) or Bluestar Orchid (4, 5): 1 in 4 per dose.",
            "Effect: when it is found, every species' asking price is set once to V + 3 x (V/4 "
            "rounded down), overwriting prices you set. Its message says \"from now on\", but it "
            "is a one-time change: later prices you set stay.",
            "A new game started after a save that has it was loaded (the game loads your last save "
            "when it starts) begins with those raised prices, though the new game has not found it "
            "(see Prices). Fix Vanilla Bugs stops this.",
        ),
    ),
    Fact(
        "Golden Berries of Wealth, Aureus Scandens (2, 14), class C, V = 130.",
        subs=(
            "Extinct shop seeds: 1.1285% per seed. Or breed Common seed Fourpetal Reptans (1, 13) x Endangered seed Venomous Grass (3, 15), "
            "or Common seed Citrus Reptans (1, 17) x Endangered seed Fragrant Grass (3, 11).",
            "Mutation Liquid: from Aureus Reptans (1, 14) a foliage step always lands on 2 (0 bounces to 2), so 1 "
            "dose in 2; from Aureus Grass (3, 14), Fourpetal Scandens (2, 13) or Venomous Scandens (2, 15) 1 in 4.",
            "Effect: visitors see every asking price a quarter lower (P' - P'/4, rounded down), so "
            "plants sell more easily at the same price; you are still paid your full price.",
        ),
    ),
    Fact(
        "Fruit of Life, Mela Rare Oak (14, 16), class C, V = 110.",
        subs=(
            "Extinct shop seeds: 1.1285% per seed. Or breed Common seed Citrus Maple (13, 17) x Endangered seed Venomous Pipe Cactus (15, 15), "
            "or Common seed Citrus Ball Cactus (17, 17) x Endangered seed Venomous Lemonbush (11, 15).",
            "Mutation Liquid from Mela Maple (13, 16), Mela Pipe Cactus (15, 16), Venomous Rare Oak (14, 15) or Citrus Rare Oak (14, 17): 1 in 4 per dose.",
            "Effect, on every plant: +2 health and pests cured each age unit (if alive), the pest "
            "odds X divided by 3, and 2 more counted flowers when a plant flowers.",
            "Class C plants lose health on Common soil (-5 a unit), so grow it on Bio-organic or "
            "Isola soil, or use Mutation Liquid (no age needed).",
        ),
    ),
    Fact(
        "Fabled Rose of Isola, Fabled Lemonbush (11, 10), class C, V = 250, the highest value in "
        "the game.",
        subs=(
            "Never from the shop. No pair of Common and Endangered seeds breeds it in one go. Two "
            "ways: breed Common seed Jalapa Maranta (9, 9) x Extinct seed Fabled Bamboo (12, 10); or from Common seeds only, Fourpetal Maranta (9, 13) x Jalapa Maple (13, 9) gives Fragrant Lemonbush (11, 11), Jalapa Maranta (9, 9) x Jalapa Maple (13, 9) gives Jalapa Lemonbush (11, 9), then Fragrant Lemonbush (11, 11) x Jalapa Lemonbush (11, 9) gives "
            "it.",
            "Mutation Liquid from Fabled Fanleaf (10, 10), Fabled Bamboo (12, 10), Jalapa Lemonbush (11, 9) or Fragrant Lemonbush (11, 11): 1 in 4 per dose, 32.81% "
            "within a 3-dose bottle.",
            "Effect: only the 2 visitor points every magic plant gives.",
        ),
    ),
    Fact(
        "Finding all six shows the win screen (\"Amazing! With the restoration of the Magic "
        "Plants...\") when the last message shows. It gives no money or reward and the game "
        "goes on; the middle of the nursery opens it again (see Hidden keys, clicks and cheats).",
        patched=(("new_flowers", "the new flowers are never magic, but as parents they add routes: "
                  "a flower 24 (Nightingale) with a flower 8 (Viola) gives 16 (Mela, the Fruit of Life), with 4 (Nox) gives 14 (Aureus, the Golden "
                  "Berries), with 2 (Painted) gives 13 (Fourpetal, the Fragrance)."),),
    ),
)

GOALS = (
    Fact(
        "The only goal is finding all six magic plants, which shows the win screen; play goes on "
        "afterwards. There is no map, chapter or island progression: the intro and the win text "
        "are the only story.",
    ),
    Fact(
        "One-time messages, each shown once per game in the greenhouse: the welcome (always), "
        "each magic plant (always), all 48 bugs caught (always, with $5000 once); and only in a game "
        "started with Yes to the tutorial: your first plant death, a plant pruned to death, your "
        "first sale (which also ends the first-sale bonus, see Selling and visitors) and the end "
        "of the tutorial. If 10 messages are already waiting, a new one is lost.",
    ),
    Fact(
        "Statistics screen: Real Hours Played (whole real-time hours since the game began, closed "
        "time included; the nursery Sundial shows it too), Money Earned, Plants Sold, Average "
        "Price, Plants Cured, Seeds Planted, Liters Water Used, Branches Pruned, Net Swung, Bugs "
        "Caught, Nursery Visitors (those who stay), Magic Plants Found and Species Discovered. "
        "None of them changes the game.",
    ),
    Fact(
        "Collections shows only the bug collection; there is no species or magic-plant catalogue. "
        "A plant's species name shows once it is age 24, whether or not the species was "
        "discovered before.",
    ),
    Fact(
        "Snapshots (F1 in the greenhouse, or the camera) save a picture named PlantTycoon_Snapshot "
        "to your Desktop.",
    ),
    Fact("Autosave runs every 601 real-time seconds; quitting does not save (see Clocks)."),
)

# The numbers below are checked against the code by tests/test_game_mechanics_seed_capacity.py: the
# drawer's 4 rows of 10 (0x4245FD, 0x424622), the 120-record box array and the three chests
# (native/ftfp_seed_boxes), the 8 tray slots (0x430910), the 5 ripe seeds a pot holds (0x42E0E0),
# 15 pots a greenhouse (native/ftfp_plant_upgrades POTS) and the 5 extra greenhouses.
SEED_CAPACITY = (
    Fact(
        "In storage: each seed box is one drawer of 4 rows x 10 slots = 40 seeds (the greenhouse's search, "
        "0x4245F0, and Seed Storage open 4 rows per drawer, 10 slots a row). The game's box array is 12 rows x "
        "10 = 120 records, one chest of three drawers.",
        subs=(
            "Stock, the First to Third Seed Box: 3 x 40 = 120 seeds.",
            "6 boxes (with the Fourth to Sixth): 6 x 40 = 240 seeds, in two chests.",
            "9 boxes (with the Fourth to Ninth): 9 x 40 = 360 seeds, in three chests.",
            "The seed tray beside the greenhouse holds 8 more, one seed a slot (2 rows x 4; the free-slot "
            "search 0x430900 stops at 8): 128, 248 or 368 with the boxes above.",
            "The seed shop's shelves (9 packets, and 3 Legendary Seeds on the Upgrades view) are for sale, not "
            "yours: a bought packet goes into a free tray slot, so it counts in the tray, never on top of it.",
            "The seed in your hand adds nothing: one picked up from the tray or a box stays in its slot until "
            "you drop it, and one taken from a plant is one of that plant's ripe seeds, counted off the plant "
            "as you take it (0x42625D).",
        ),
        patched=(("plant_upgrades", "the Fourth to Sixth Seed Box give 240 seeds of storage, and the Seventh "
                  "to Ninth 360."),),
    ),
    Fact(
        "On plants, counted separately: a pollinated plant ripens at most 5 seeds (0x42E0E0: min(age units "
        "since pollination - 2, 5), less those already taken), and a greenhouse has 15 pots: 5 x 15 = 75 seeds "
        "ripe at once.",
        patched=(("extra_greenhouses", "with Greenhouses 2-6 (6 greenhouses of 15 pots): 5 x 15 x 6 = 450."),),
    ),
    Fact(
        "Everything at once (storage, the tray and every ripe seed on a plant):",
        subs=(
            "Stock: 120 + 8 + 75 = 203.",
            "6 boxes, 1 greenhouse: 240 + 8 + 75 = 323.",
            "9 boxes, 1 greenhouse: 360 + 8 + 75 = 443.",
            "9 boxes and 6 greenhouses: 360 + 8 + 450 = 818.",
        ),
    ),
)

SORTING = (
    Fact(
        "Clicking Sort Seeds asks first (Yes / No). Yes sorts every seed in the unlocked seed box space at once; "
        "No, or holding a seed, changes nothing. The seed tray is never touched.",
    ),
    Fact(
        "Where seeds go: packed from the first slot, left to right, top to bottom, through the unlocked "
        "drawers in order: First, Second and Third Seed Box, then the Fourth, Fifth and Sixth (page 4-6), "
        "then the Seventh, Eighth and Ninth (page 7-9; both with Add new store upgrades and items). Boxes "
        "1-3 fill completely before any seed goes to boxes 4-6, and 4-6 before 7-9. Locked drawers are "
        "never written, and the empty slots end up at the end.",
    ),
    Fact(
        "Order, each key only breaking ties of the one before, lowest first:",
        subs=(
            "1. The class of the plant the seed grows, from its foliage and flower genes: A, then B, C, D "
            "(see Health and soil; the new flowers are D). A seed with no known child genes goes last.",
            "2. That plant's foliage gene.",
            "3. That plant's flower gene.",
            "4. The seed's own parent (the plant it ripened on): foliage, then flower.",
            "5. The pollen donor: foliage, then flower.",
            "Unknown parents (shop seeds, the \"?\" in the info panel) count as 0, so they come before every "
            "known parent of the same plant.",
            "6. Seeds equal on all of these keep their old order (top-left first, boxes 1-3 before 4-6, "
            "4-6 before 7-9).",
        ),
    ),
    Fact(
        "Safety: the sort builds the new boxes in a copy, checks that the copy holds exactly the same seeds "
        "(every byte, and as many) as before, and only then writes it; otherwise nothing changes. Saves are "
        "unchanged in layout.",
    ),
)

TOTALS = (
    Fact(
        "Health per age unit for a plant that is not infested and not too dry, with Soil from "
        "Isola and the Fruit of Life found: class A +5 +2 = +7, class B +3 +2 = +5, class C +1 +2 "
        "= +3, class D +1 +2 = +3 (capped at 100). Without the Fruit of Life on Common soil a class "
        "D plant loses 10 a unit.",
    ),
    Fact(
        "Pests with Water from Isola and the Fruit of Life: the odds X out of 10000 per unit are "
        "class A 1, B 5, C 10, D 50, then divided by 3 by the Fruit of Life, which also cures any "
        "pest every unit, so a plant is never infested for long.",
    ),
    Fact(
        "Water with Water from Isola: a plant loses 6 + difficulty - 2 water per unit (5 on "
        "Normal), and the watering can adds 12 per frame.",
    ),
    Fact(
        "Flowers: the Fruit of Life adds 2 counted flowers when a plant flowers at age 21; the "
        "Radioactive Plant Formula (patched) fills every flower spot.",
    ),
    Fact(
        "Selling with everything: the visitor score S counts 2 per plant for sale, every ornament "
        "(1 or 4 each), the six magic plants (12, the Rose of Joy 4 of them) and the full bug "
        "collection (4); the visitor limit is 8 + 47 x S / 78, at most 55. The Golden Berries "
        "make every price look a quarter lower. None of this depends on where a plant stands.",
    ),
)

# The 48 bugs, in the game's own collection order: number n is bug id n - 1, the order of the name
# table (0x41894D jumps through 0x418DA4), of the collected flags state + 0x53F4B + id and of the
# Collections screen's draw loop (0x418490-0x4184CB, sprite frame = id). Id = family x 12 + index:
# the four spawners add 0 (0x4177C0), 12 (0x417870), 24 (0x417900) and 36 (0x4179B0) to the index.
# tests/test_game_mechanics_bugs.py reads every table below back out of the vanilla executable.
BUG_NAMES = (
    "Blue Butterfly", "Mission Blue Butterfly", "Fern Butterfly", "Black Moth", "Pale Moth",
    "Lapis Butterfly", "Lemon Moth", "Amber Butterfly", "Plum Butterfly", "Cherry Butterfly", "Jet Moth",
    "Golden Butterfly",
    "Green Beetle", "Brown Bug", "Ladybug", "Shiny Blue Beetle", "Hiding Beetle", "Zebra Beetle", "Cockroach",
    "Mystic Scarab", "Ebony Scarab", "Fire Scarab", "Shiny Flower Beetle", "Golden Beetle",
    "Blue Dragonfly", "Pink Dragonfly", "Tiger Dragonfly", "Emerald Dragonfly", "Dart Dragonfly",
    "Fragile Dragonfly", "Ghost Dragonfly", "Glassy Dragonfly", "Fire Dragonfly", "Black Dragonfly",
    "Earth Dragonfly", "Golden Dragonfly",
    "Cactus Spider", "Yellow Spider", "Brown Spider", "Spotted Spider", "Pearly Spider", "Limelike Spider",
    "Bamboo Spider", "Cricket Spider", "Bumpy Spider", "Jade Spider", "Tahitian Spider", "Golden Spider",
)
BUG_FAMILIES = ("Butterfly", "Beetle", "Dragonfly", "Spider")   # family = id // 12
FAMILY_PLURAL = ("butterflies", "beetles", "dragonflies", "spiders")
# The game's own rarity, by index 0-3, 4-7, 8-11 within the family: the duplicate payout table 0x4167DC
# ($5 / $20 / $40, messages 0x8C-0x8E) and the Collections screen's hover text for a caught bug
# (0x419B4A-0x419B9B: string 0x1AE + 0, 1 or 2).
RARITIES = ("Common", "Uncommon", "Rare")
DUPLICATE_PAY = (5, 20, 40)

# The random draw (0x4180F0): family = Random(4) (jump table 0x4183E4), r = Random(100): r < 8 Rare and
# Random(2) picks, r < 25 Uncommon, else Common, Random(3) picks. In-family indices in pick order
# (0x418124-0x4183DC).
RANDOM_PICKS = (
    {"Common": (0, 1, 3), "Uncommon": (4, 5, 6), "Rare": (8, 9)},     # butterflies
    {"Common": (0, 1, 2), "Uncommon": (4, 5, 6), "Rare": (8, 9)},     # beetles
    {"Common": (0, 1, 3), "Uncommon": (4, 5, 6), "Rare": (8, 10)},    # dragonflies
    {"Common": (1, 2, 3), "Uncommon": (4, 5, 7), "Rare": (8, 9)},     # spiders
)
# The plant path (0x417F30): a pot qualifies with these genes (0x417FAB-0x41800C) ...
QUALIFY_FOLIAGE = (7, 8, 12, 14, 15, 17, 18, 22)   # from age 7 (0x4677E0)
QUALIFY_FLOWER = (6, 9, 11, 12, 18, 19, 20, 23)    # from age 24 (0x4677E8)
# ... and the gene's bug comes from the foliage spawner 0x417D50 (age 7+, jump tables 0x417E00/0x417E24)
# or the flower spawner 0x417E40 (age 24+, 0x417EF0/0x417F14): gene -> bug id.
FOLIAGE_BUGS = {4: 22, 7: 2, 8: 23, 12: 42, 15: 36, 17: 15, 22: 31, 23: 47}
FLOWER_BUGS = {4: 10, 6: 19, 9: 26, 10: 11, 11: 33, 12: 35, 14: 7, 20: 46}


def bug_rarity(bug_id: int) -> str:
    return RARITIES[bug_id % 12 // 4]


def random_bug_odds(bug_id: int) -> tuple[str, int, int, float] | None:
    """(rarity, pick n, pick value, % of random draws) for a bug the random draw gives, else None.
    The family (Random(4), exactly 25%), the rarity band of Random(100) and the pick multiplied."""
    family, index = divmod(bug_id, 12)
    for rarity, picks in RANDOM_PICKS[family].items():
        if index in picks:
            n, value = len(picks), picks.index(index)
            band = {"Rare": rand_count(100, 8), "Uncommon": rand_count(100, 25) - rand_count(100, 8),
                    "Common": RAND_PERIOD - rand_count(100, 25)}[rarity]
            pick = rand_count(n, value + 1) - rand_count(n, value)
            return rarity, n, value, 25 * band / RAND_PERIOD * pick / RAND_PERIOD
    return None


def _genes(kind: str, genes) -> str:
    names = [f"{part_word(kind, g)} {g}" for g in genes]
    return ", ".join(names[:-1]) + " or " + names[-1]


def bug_source(bug_id: int) -> str:
    """How the bug can appear, in the page's words."""
    odds = random_bug_odds(bug_id)
    if odds:
        rarity, n, value, pct = odds
        return (f"random draw: {FAMILY_PLURAL[bug_id // 12]}, {rarity}, Random({n}) = {value} "
                f"({each(n, value)}): {pct:.3f}% of random draws")
    if bug_id in FOLIAGE_BUGS.values():
        gene = next(g for g, b in FOLIAGE_BUGS.items() if b == bug_id)
        text = f"only from a plant: foliage {part_word('foliage', gene)} (gene {gene}) from age 7"
        if gene not in QUALIFY_FOLIAGE:
            lone = [g for g in QUALIFY_FLOWER if g not in FLOWER_BUGS]
            text += (f", and only when the pot qualifies by its flower, from age 24: "
                     f"{_genes('flower', QUALIFY_FLOWER)} (always this bug with {_genes('flower', lone)}; "
                     "with the others only when the foliage is tried first, 50.05%)")
        return text
    gene = next(g for g, b in FLOWER_BUGS.items() if b == bug_id)
    text = f"only from a plant: flower {part_word('flower', gene)} (gene {gene}) from age 24"
    if gene not in QUALIFY_FLOWER:
        lone = [g for g in QUALIFY_FOLIAGE if g not in FOLIAGE_BUGS]
        text += (f", and only when the pot qualifies by its foliage: {_genes('foliage', QUALIFY_FOLIAGE)} "
                 f"(always this bug with {_genes('foliage', lone)}; with the others only when the flower "
                 "is tried first, 49.95%)")
    return text


def bug_line(bug_id: int) -> str:
    return (f"{bug_id + 1}. {BUG_NAMES[bug_id]} - {BUG_FAMILIES[bug_id // 12]}, {bug_rarity(bug_id)} - "
            f"{bug_source(bug_id)}.")


BUGS = (
    Fact(
        "Every 3 real-time seconds in the greenhouse (its own check, 0x4288E8; never in the nursery, "
        "Seed Storage, the store or Collections), if no bug is out (0x428979) and time is running "
        "(no bug while Stop Time is on, 0x417BF4), a bug appears on Random(100) < t (0x417BF0), with "
        "t = 6 + (20 - bugs collected, at least 0) / 4 (0x417350 counts the collected flags): "
        f"{below(100, 11)} with none collected, down to {below(100, 6)} from 17. The Magic Tree of "
        f"Fragrance adds 1 to t (0x417C2B): {below(100, 12)} down to {below(100, 7)}.",
    ),
    Fact(
        f"Plant path (0x417F30), {at_most(100, 75)}: one random pot of the 15 (Random(15), 6.67% each) "
        f"is tried. It qualifies with foliage {_genes('foliage', QUALIFY_FOLIAGE)} from age 7, or flower "
        f"{_genes('flower', QUALIFY_FLOWER)} from age 24 (age units; neither health nor whether the "
        f"plant is alive is checked). Then, foliage first on {below(100, 50)}, otherwise flower first, "
        f"the first gene that has a bug gives it: foliage {_genes('foliage', FOLIAGE_BUGS)} (age 7+, "
        f"0x417D50) or flower {_genes('flower', FLOWER_BUGS)} (age 24+, 0x417E40). Each of those 16 genes "
        "has its own bug, and those 16 bugs come only this way (see Bugs one by one).",
        subs=(
            "Genes that qualify a pot but have no bug: foliage Rare Oak 14 and Glaber 18, flowers "
            "Arthurium 18, Venus 19 and Tilia 23. A qualifying pot whose two genes have no bug goes on "
            "to the random draw.",
            "Genes with a bug that do not qualify a pot: foliage Orchid 4 and Ridgeball 23, flowers Nox 4, "
            "Fabled 10 and Aureus 14. Their bug comes only when the pot's other gene qualifies it. So the "
            "Nox Orchid (4, 4) never brings a bug, and the Fabled Lemonbush (11, 10) never the Golden "
            "Butterfly.",
            "A pot that does not qualify, or the roll above failing, means the random draw.",
        ),
        patched=(("new_flowers", "the Unused Flowers (genes 24-37) neither qualify a pot nor have a bug: "
                  "both checks list stock genes only (0x417FE3-0x41800C, 0x417E75)."),),
    ),
    Fact(
        f"Random draw (0x4180F0): a random family, Random(4) (25% each), then with r = Random(100): a "
        f"Common bug on {at_least(100, 25)}, an Uncommon one on 8 <= r < 25 (17.02%), a Rare one on "
        f"{below(100, 8)}; Random(3) (Common, Uncommon) or Random(2) (Rare) picks one of the family's "
        "3, 3 or 2 bugs of that rarity. 32 of the 48 bugs come this way.",
    ),
    Fact(
        f"A bug you already have is skipped on {below(100, 40)} (0x4177DC and the other three "
        "spawners), and then nothing appears that time: no other gene, pot or draw is tried.",
    ),
    Fact(
        "Catching a new bug adds it to the collection (0x4174D5). Catching one you already have sells it "
        "(0x416750, table 0x4167DC): $5 for a Common, $20 for an Uncommon, $40 for a Rare bug, added to "
        "your cash and to Money Earned.",
    ),
    Fact("Butterflies and dragonflies fly off 23 real-time seconds after appearing; beetles and "
         "spiders walk until they leave."),
)

BUG_LIST = (
    Fact(
        "Number = the game's own collection order (bug id + 1): the order of its name table "
        "(0x418DA4), of the collected flags (state + 0x53F4B) and of the Collections screen's draw loop "
        "(0x418490), 12 per family: 1-12 butterflies, 13-24 beetles, 25-36 dragonflies, 37-48 spiders. "
        "The Collections screen shows the caught bugs' pictures and \"Collected: n out of 48\", with no "
        "numbers; pointing at a caught bug names its rarity. Rarity is the game's own: the first four of "
        "each family are Common, the next four Uncommon, the last four Rare (0x4167DC, 0x419B61). Ages "
        "are in-game age units; bugs come only to the greenhouse while time runs (see Bugs). A random "
        "draw's share is the family's 25% (Random(4) = 0 butterflies, 1 beetles, 2 dragonflies, 3 "
        f"spiders) x the rarity's band of Random(100) (Common {at_least(100, 25)}, Uncommon 8 <= r < 25 "
        f"(17.02%), Rare {below(100, 8)}) x the pick.",
        subs=tuple(bug_line(i) for i in range(48)),
    ),
    Fact(
        "Per 3-second check, a random-draw bug comes on t% x (the chance the plant path gives nothing) "
        f"x its share of random draws, and is then skipped on {below(100, 40)} if you already have it. "
        "With no qualifying pot in the greenhouse every bug is a random draw: the Blue Butterfly, "
        f"{random_bug_odds(0)[3]:.3f}% of draws, comes on "
        f"{100 * rand_count(100, 11) / RAND_PERIOD * random_bug_odds(0)[3] / 100:.3f}% of checks with "
        "none collected.",
    ),
    Fact(
        f"A plant bug comes from one pot on t% x 76.05% ({at_most(100, 75)}) x 6.67% (that pot picked) "
        "per check, about halved (50.05% foliage first, 49.95% flower first) when the pot is age 24 or "
        "more and its other gene has a bug too; more pots of the gene give more chances.",
    ),
)

ALL_BUGS = (
    Fact(
        "Catching all 48, the bonus. The catch that completes the collection (any catch, new or duplicate, after which all 48 flags "
        "are set, 0x417502-0x417515) gives, once per game: the message \"You found all the bugs ...\" "
        "(string 0xC8, 0x417523) and a $5000 grant from the Bug Collectors Society of Isola (0x417530 "
        "adds it to your cash, 0x41753D to Money Earned). The one-time flag (state + 0x53F40) is set by "
        "a new game (0x422022) and cleared when paid (0x417519).",
    ),
    Fact(
        "The bonus for all 48 is permanent: the collection is never emptied during a game (only a new game clears the 48 flags, "
        "0x41EF3F), and the game counts it each time it needs it (0x417350), so these hold for the rest "
        "of the game:",
        subs=(
            "Visitors: the full collection adds 4 to the visitor score S (0x43FFEB-0x43FFF5), so the "
            "nursery's visitor limit 8 + 47 x S / 78 rises by 2 or 3. The top limit of 55 needs it: 15 "
            "plants for sale (30) + every ornament (30) + all six magic plants (14) + the bugs (4) = 78. "
            "It is counted when you enter the nursery (0x43612B).",
            "It does not change the chance a visitor stays (that score has no bug bonus, 0x440060), the "
            "buy roll, prices or plants.",
            "The nursery shows part of your collection on display (drawn at 0x43789B-0x4378C8), and a "
            f"visitor who wanders goes to look at it on {below(100, 80)} (0x445D74-0x445D8B); this "
            "changes no sale.",
            "Bugs keep coming at the lowest rate (t = 6, or 7 with the Magic Tree of Fragrance); each is "
            f"now one you have, skipped on {below(100, 40)}, and pays $5 / $20 / $40 when caught.",
            "Nothing else: Plant Tycoon has no trophies or score, and the win screen needs only the six "
            "magic plants.",
        ),
        patched=(("optimize_prices", "Max Prices counts the full bug collection's 4 in the visitor score it "
                  "prices for (native/ftfp_plant_prices, as 0x43FF00 does)."),),
    ),
)

MUSIC = (
    Fact(
        "Plant Tycoon has five music files, all Ogg Vorbis streamed through the FMOD sound library "
        "from its Sounds folder: menu.ogg and song1.ogg to song4.ogg (Options calls the four songs "
        "\"Music Tracks\" 1 to 4). Every piece plays once from start to end and never loops (loop "
        "off, 0x4499F0 with 0x40BD80). Music is cosmetic only: no plant, bug, visitor, sale or "
        "money ever reads it, and the only things the music code reads are the Options settings "
        "below.",
    ),
    Fact(
        "Lengths of the original files, read from the files and not from the game's code: menu.ogg "
        "3:36, song1.ogg 3:10, song2.ogg 4:18, song3.ogg 4:00, song4.ogg 4:09.",
        label="U",
    ),
    Fact(
        "Which screen asks for which music (every caller of the music routine, 0x4499F0; one piece "
        "plays at a time):",
        subs=(
            "The main menu (0x4297D1, every frame): if nothing is playing, menu.ogg starts. A piece "
            "already playing is left alone, so the menu does not interrupt a song.",
            "Story page 1 and Story page 2 (0x4217D0, 0x4217E6, 0x421F50, every frame): menu.ogg is "
            "forced. If it is not the piece playing, whatever is playing stops at once and menu.ogg "
            "starts from the beginning (0x449A19-0x449A5F).",
            "The greenhouse (0x4289F1, with its check every 3 real-time seconds), the nursery "
            "(0x437B78, every 2 real-time seconds), the Collections screen (0x419594), the seed box "
            "(0x434252) and the Supplies store (0x447CCD), the last three every frame: if nothing is "
            "playing, the next ticked song starts. They never interrupt a piece that is playing, so "
            "a song carries on through every screen, and menu.ogg too.",
            "No other screen asks for music; whatever plays carries on.",
        ),
    ),
    Fact(
        "The order: after menu.ogg, or when nothing has played yet, the cycle goes song 1, 2, 3, 4 "
        "and back to 1, skipping the songs that are not ticked in Options; a piece that ends is "
        "followed by the next ticked one at the next check (at most 3 real-time seconds in the "
        "greenhouse, 2 in the nursery, one frame elsewhere). With one song ticked it repeats; with "
        "none ticked nothing plays after the current piece, but the menu and Story screens still "
        "play menu.ogg (0x449A79-0x449AE3).",
    ),
    Fact(
        "Options, Music Tracks (four check boxes, 1 to 4, each one a song; all ticked in a new game, "
        "0x41D200): ticking a box starts that song at once, from the start, and stops whatever else "
        "is playing, unless that song is already the one playing (0x449B20, from 0x42B68D). "
        "Unticking the song that is playing stops it, and the next ticked song starts at once. "
        "Unticking another song changes nothing now; the cycle just skips it later.",
    ),
    Fact(
        "Options has two sliders, Sounds and Music, both starting at half (a new game, 0x41D200). "
        "The Music slider is the volume of the music: it changes the piece playing right now "
        "(0x42C48D, 0x449C40) and every later piece; the menu piece and the songs share it, and "
        "all the way to the left is silent. The Sounds slider is a multiplier on every later "
        "sound effect (stored by 0x449EF0, used by 0x44A550); it does not touch the music and does "
        "not change a sound effect already playing. There is no on/off switch for sound in "
        "Plant Tycoon: the two \"disabled\" flags the sound code has (0x493B81, 0x493B82) are "
        "never set. Both sliders and the four boxes are saved with the game (the block the save "
        "writes, 0x41D156, holds +0x51C Music, +0x520 to +0x52C the four boxes and +0x530 "
        "Sounds, so they are kept by the autosave like every other setting) and applied when the "
        "game starts (0x41CA2F-0x41CA54).",
    ),
    Fact(
        "While the game window is not the active window (another program in front, or minimised), "
        "all sound is muted: the master sound volume and every playing track go to 0 and come back "
        "when you return (0x41D030, 0x40BD20, 0x40BC70, 0x40BE70). The pieces keep playing "
        "silently and the greenhouse checks keep running.",
    ),
    Fact(
        "The opening splash screens play teachangelY.ogg (6.3 real-time seconds long, a sound effect, not one of "
        "the music pieces) once when the first one appears, after the sound volume is set to half "
        "(0x44A7E9-0x44A800). It is not music and it is not affected by the Music slider.",
    ),
    Fact(
        "The sound that comes by itself in the greenhouse is not music either: every 3 real-time "
        "seconds the greenhouse rolls "
        f"{at_most(220, 2)}; if it hits, one of two wind-chime sound effects plays: windchimes_1.ogg "
        f"{below(100, 50)}, otherwise windchimes_2.ogg, once, asked for at 10 times the Sounds "
        "slider (0x4289B3-0x4289E7). That is on average one chime about every 220 real-time "
        "seconds in the greenhouse.",
    ),
)

HIDDEN = (
    Fact(
        "Greenhouse keys (lowercase letters only):",
        subs=(
            "2 or s: Seed Storage. 3 or p: the Supplies store. 4 or c: Collections. 5 or n: the "
            "Nursery. 1 or m: the greenhouse itself (nothing).",
            "Space: Stop Time on or off (\"Time Paused\" / \"Unpaused\"), the same as the Options "
            "setting.",
            "Escape: the main menu. F1: the snapshot (camera) screen.",
            "F10: opens the asking-price box with none of the Price button's checks. With no pot "
            "selected (as on entering the greenhouse) it works on a pot that does not exist and "
            "writes past the game's data when you press OK. What that does was not tested; do "
            "not use it.",
        ),
    ),
    Fact(
        "Add Money: not in the unpatched game. Every change of cash goes through 0x41ED70, which "
        "keeps it between $0 and $4,000,000,000 (the double at 0x467F78).",
        patched=(("add_money", "a pile of gold coins on the Nursery shelf of the Supplies store's "
                  "Upgrades view, next to the Time Warp clock: $950 ($0 with Free upgrades), Yes/No, "
                  "then +$1,000 through 0x41ED70, any number of times. Cash stops at $4,000,000,000."),),
    ),
    Fact(
        "Cheats: every store purchase goes through the purchase window (0x430950), which holds the "
        "price at window + 0x84: its cash tests, its \"Price: $\" line and the Buy charge "
        "(0x41ED70 with minus the price, 0x432D96-0x432E1D) all read it.",
        patched=(("everything_free", "Everything is Free (a cheat; Select All Patches and Owner's Defaults leave it off): each of those "
                  "reads gives $0, so seeds, tools, chemicals and nursery items cost $0, show \"Price: $0\" "
                  "and are never refused for cash, and every Upgrades item (Add Money then $0 for +$1,000) "
                  "is free as with Free upgrades. Three Legendary Seeds a day, room in the trays, owned "
                  "tools and the buying order stay."),),
    ),
    Fact(
        "Keys on the other screens:",
        subs=(
            "Seed Storage: 1 or m greenhouse, 3 or p store, 4 or c Collections, 5 or n Nursery; "
            "Escape back to the greenhouse.",
            "Supplies store: 1 or m greenhouse, 2 or s Seed Storage, 4 or c Collections, 5 or n "
            "Nursery; Escape greenhouse.",
            "Collections: 1 or m greenhouse, 2 or s Seed Storage, 3 or p store, 5 or n Nursery; "
            "Escape or F1 greenhouse. F3 hides or shows the mouse pointer (every other press "
            "hides it, in every screen, until F3 is pressed again there).",
            "Nursery: only 1 or m and Escape (both to the greenhouse). 3 and 4 change the first "
            "visitor's look (a leftover developer key; it changes nothing else).",
            "Splash screen: any key or click shows the next page; F1 skips straight to the "
            "greenhouse (what that does with no game loaded was not tested).",
            "Message boxes: Return is OK, Escape cancels. The price box takes digits and a minus "
            "sign first, so a zero or negative asking price can be typed (what then happens was "
            "not tested).",
        ),
    ),
    Fact(
        "Hidden clicks in the greenhouse:",
        subs=(
            "The faucet (x 754-804, y 430-505), when you hold nothing and click no pot: a random "
            "tip in the status bar for 4-5 real-time seconds (list below).",
            "Double-click the selected pot (no tool held): it shows the seed you planted "
            "(\"Displaying seed in this pot...\").",
        ),
    ),
    Fact(
        "A click on the greenhouse's empty background does nothing: a selected plant stays selected.",
        patched=(("greenhouse_click_deselect", "with nothing in your hand, a click on the empty floor (not a pot, "
                  "the left panel, a tool or chemical, the faucet, a button or an arrow) clears the selection "
                  "(the panel shows \"No plant selected\"); a click that did something before still does it "
                  "(selection number 99 at state +0x63E58 = none)."),),
    ),
    Fact(
        "Pruning: the shears cut the branch (with everything that grows on it) or the flower under the "
        "shears' tip, the one the game lights as you hover the plant (hit by the pixels each part draws).",
        patched=(("prune_zoom", "a click on a plant with the shears opens a zoom instead (the plant twice as large "
                  "in a grey box, the part under the tip flashing white as on the bench); clicks in the box prune "
                  "a working copy, with Undo and Redo, and the X writes the prunes into the real plant as the "
                  "game's own prunes would (leaving the greenhouse or saving does it too); nothing else can be "
                  "clicked while it is open."),),
    ),
    Fact(
        "Hidden clicks in the nursery (each only if you own the item):",
        subs=(
            "Bird House: a sound and an animation. Wheelbarrow: a sound and 3-22 sparkles. Stone "
            "Turtle: a sound and three animations. None of them changes visitors or sales.",
            "Sundial: a sound and \"Real Hours Played: N\" for 5 real-time seconds, where N is "
            "the whole real-time hours since the game was started, closed time included (not time "
            "played).",
            "A magic plant's display: shows that magic plant's message again. Nothing else.",
            "The middle of the nursery (363, 275, 75 x 71), once all six magic plants are found: "
            "the win screen again.",
            "A plant for sale: \"Asking Price: P\" for 5 real-time seconds. A visitor: a new "
            "thought bubble. Dragging a plant onto another sale spot swaps the two plants, also in "
            "the greenhouse.",
            "The Weather Vane, Lantern, Owl, Cherub, Bench, Fountain, Sign, Fence, Gate, Cash "
            "Register and Refurbishment do nothing when clicked.",
        ),
    ),
    Fact(
        "The faucet tip is one of 50, picked by Random(50): tips 1-18 2.002% each, 19-50 1.999% "
        "each, with no memory, so a tip can repeat (clicking while that same tip is showing "
        "changes nothing). One more is picked the same way for the loading screen at start-up. "
        "The texts are the game's own; tip 22 is wrong (an infested plant can be pollinated, for "
        "1 seed) and tips 33, 36 and 37 do not hold in the nursery:",
        subs=(
            "1. Time passes whether you're playing the game or not.",
            "2. Duplicate bugs are turned into cash.",
            "3. Careful! Pruning cannot be undone.",
            "4. Ornaments attract more visitors to your nursery.",
            "5. Some exotic plants survive only in special soil.",
            "6. Plants can be damaged by pruning.",
            "7. Pause the game if you go away for very long.",
            "8. Upgraded nets help you catch the faster bugs.",
            "9. Only mature plants display their name.",
            "10. Mature plants produce pollen.",
            "11. Plants produce seeds after you pollinate them.",
            "12. Infested plants have small black insects around them.",
            "13. Plants keep growing even when the game is off.",
            "14. Isola is pronounced ee-zoh-lah!",
            "15. Each Magic Plant has a unique effect.",
            "16. There are over 500 different species of Plants!",
            "17. You can drag seeds directly to the Seeds button.",
            "18. Magic Plants attract visitors to your store.",
            "19. You can breed and sell Magic Plants that you've found.",
            "20. If your plants are dying, buy better soil.",
            "21. There are many approaches to solving the game.",
            "22. Infested plants cannot be pollinated.",
            "23. Some plants can sell for more than $400.",
            "24. Pricing your plants too high inhibits sales.",
            "25. Double-clicking a pot will show what seed you planted.",
            "26. The supply shop's seed inventory changes once a day.",
            "27. Mutation Liquid changes the DNA of the plant.",
            "28. If your plants sell quickly, the price may be too low.",
            "29. The effect of Magic Plants is automatic and permanent.",
            "30. Magic Plants are automatically repotted in golden pots.",
            "31. You can't rush Mother Nature!",
            "32. The 'ESC' key will take you back one screen.",
            "33. There are hotkeys for moving between screens.",
            "34. Dead plants may still have seeds on them.",
            "35. Soil upgrades immediately benefit your plants.",
            "36. The number keys navigate from screen to screen.",
            "37. 'm', 'c', 'p', 's', and 'n' keys will change screens.",
            "38. Trashing a pot containing dirt gives you a new pot.",
            "39. Pruning dead foliage can improve plant health.",
            "40. Moving your hand too quickly scares bugs.",
            "41. Sneaking up on bugs with your net helps you catch them.",
            "42. Plants sell better if flowers are visible.",
            "43. You can share snapshots of your plants.",
            "44. Catching bugs can help finance your purchases.",
            "45. Trashing unwanted seeds turns them into cash.",
            "46. Plants with dead foliage don't sell well.",
            "47. Certain chemicals can advance your breeding program.",
            "48. You can rearrange your plants in the nursery.",
            "49. You can take snapshots of your favorite plants.",
            "50. The speed of time can be changed from Options.",
        ),
    ),
    Fact(
        "Not reachable (dead code): a \"d then w\" cheat for $50,000 cash in the greenhouse. The "
        "code needs a counter at 1 before d, and nothing ever sets it to 1, so it never pays.",
    ),
    Fact(
        "The Supplies store and its seed shelves handle no hidden keys. Its key handler (0x447950) "
        "reacts only to the screen keys 1 or m, 2 or s, 4 or c, 5 or n and to Escape (all listed "
        "above). In the unpatched game no key redraws or restocks the seed shelves or changes a price: the shelves "
        "change only with the reroll every 86401 real-time seconds (see Shop seeds).",
    ),
    Fact(
        "The patcher's own key: R (or r) in the Supplies store restocks the seed shelves "
        "(R refreshes the seed shop, on by default; nothing on any other screen). The patcher's "
        "other additions are clicks, not keys: the Upgrades link in the Supplies store "
        "and the gold box arrows (Add new store upgrades and items), the Sort Seeds button "
        "(Sort Seeds button), the Time Warp clock (Time Warp), the Optimize Prices and Max Prices "
        "buttons in the Nursery (Optimize Prices button), and the gold arrows on the greenhouse and nursery screens "
        "(5 extra greenhouses, 5 extra nurseries).",
    ),
)

OTHER_GAME = (
    Fact("Names and numbers: every body and fin: not in Plant Tycoon (see Names and numbers: every foliage and flower for its own table)."),
    Fact('Which tank counts: see Where things count (plants have no tanks; position never matters).'),
    Fact('Health: see Health and soil.'),
    Fact('Names and letters: the same here, see Names and letters.'),
    Fact("Music and sounds: see Music and sounds. Fish Tycoon has one music file and one Sounds setting, no sliders."),
    Fact('Sickness: see Pests. Plants have no other disease.'),
    Fact('Food: not in Plant Tycoon. Plants need water instead (see Water).'),
    Fact('Breeding and babies: see Pollination and seeds.'),
    Fact('Eggs: see Shop seeds.'),
    Fact("Magic fish and Magic fish one by one: see Magic plants (each one's own entry)."),
    Fact('Medicines and chemicals: see Chemicals and Mutation Liquid.'),
    Fact('Permanent store items: see Tools and shears (the upgrades) and Nursery ornaments.'),
    Fact('Everything together: a tank with every upgrade, research and creature: see Everything together: a pot with every upgrade and magic plant (plants have no creatures).'),
    Fact('Research: not in Plant Tycoon; the tool upgrades take its place (see Tools and shears).'),
    Fact('Selling and customers: see Selling and visitors.'),
    Fact('Species and prices: see Prices.'),
    Fact('Goals and popups: see Goals, messages and statistics.'),
    Fact("DS store animals: not in Plant Tycoon. The patcher's new Plant Tycoon items are in Shop seeds "
         "(Legendary Seeds), Chemicals (the Radioactive Plant Formula and its Bomb, the Revival Potion and "
         "Revita-Seed), Tools and shears (the Extra Seed Box: the Fourth to Ninth Seed Box), Extra greenhouses and Extra "
         "nurseries."),
    Fact("3 extra tanks (patcher): not in Plant Tycoon (plants have no tanks). Its counterparts are 5 extra "
         "greenhouses, Greenhouses 2-6 (see Extra greenhouses), and 5 extra nurseries (see Extra nurseries); "
         "the Fourth to Ninth Seed Box add storage (see Tools and shears and How many seeds you can hold)."),
    Fact("Extra supply slots (patcher): not in Plant Tycoon, whose held items are its tools and chemical "
         "tray, not supply slots (see Tools and shears and Chemicals)."),
)

TEXT_ENTRY = (
    Fact(
        "Copy and paste: none. The game's text boxes take only typed keys; Ctrl+V, Ctrl+C and the like do "
        "nothing.",
        patched=(("copy_paste_text_boxes", "while a text box has the typing cursor (a player's name, the new player's box, the price box), Ctrl+V or "
                  "Shift+Insert pastes the Windows clipboard's text at the cursor as if typed character by "
                  "character (composed first, NFC; line breaks and tabs become spaces, other control "
                  "characters are left out, the box keeps its limit, "
                  f"{NAME_BOX_BYTES:,} bytes for a name counted over its text and the paste, and its own "
                  "characters, digits only in a price box; a letter with its accents or a joined emoji goes "
                  "in whole or not at all; at most 8,192 UTF-16 units are read), Ctrl+C or Ctrl+Insert "
                  "copies the box's whole text (a player's whole name) and Ctrl+X cuts it; a held key does "
                  "it once. Any script with Render Unicode with In-Game Fonts or Use Unicode Font; with both "
                  "off only what the stock fonts draw, plain "
                  "ASCII (0x20-0x7E), what the stock game takes from SDL's text input (one-byte text only)."),)
    ),
    Fact(
        "A name (the player's, any text box) is at most 31 letters, one byte each, kept in the save "
        "as the game typed it. A text box whose text is wider than the box loses its last letters until it "
        "fits.",
        patched=(("unicode_ingame_fonts", "every name box (the player list's rows, the new player's) takes "
                  f"up to {NAME_BOX_BYTES:,} bytes as the save stores them (the box's own cap; one byte for a "
                  "Windows-1252 character, UTF-8 for any other), with no character limit, counted in whole "
                  "characters (a letter with its accents, an emoji sequence, a flag). A name that fits the "
                  "save's own 31-byte field is kept there as it is; a longer one as its short form (its start "
                  "of whole characters and \"...\", or \"2...\", \"3...\" so that no two names share one), "
                  "so the stock game still loads it, and the whole name is kept beside the save (Fix Patcher "
                  "Data\\Names <slot>.dat: one checked record a name, never removed). The game shows the "
                  "whole name wherever it shows the player's, ending in an ellipsis where it is wider than the "
                  "game's space for a name, and a text box shows its text fitted instead of cutting it."),
                 ("unicode_system_font", "the same as Render Unicode with In-Game Fonts."),)
    ),
    Fact(
        "What you can type: plain ASCII only. The game takes typed text (SDL's text input, UTF-8) "
        "only when it is one byte long, so any accented letter is dropped, though its text box "
        "would store any byte 0x20-0xFF.",
        patched=(("unicode_ingame_fonts", "any letter of any script (é ñ ß, Ç ğ İ, 山田, 한국어, emoji, "
                  "cuneiform ...), an input method's text included, stored as UTF-8; Backspace takes off a "
                  "whole letter."),
                 ("unicode_system_font", "the same as Render Unicode with In-Game Fonts."),)
    ),
    Fact(
        "What the font draws: PT Font Small has ASCII and Latin-1 from ¢ (U+00A2) on; it lacks the "
        "no-break space, ¡ and the Windows-1252 letters at 0x80-0x9F, drawn as its first letter.",
        patched=(("unicode_ingame_fonts", "those too, made in the font's own style; " + 'any other letter is drawn from Windows\' fonts in the font\'s own style (its capital height, baseline, stroke weight, side bearings and shading) and in the text\'s colour, from the first font of the shared fallback chain that has every code point of it (Segoe UI, Segoe UI Historic, Segoe UI Symbol, Segoe UI Emoji (in colour), the CJK fonts (Yu Gothic, Meiryo, Microsoft YaHei, Microsoft JhengHei, Malgun Gothic, SimSun-ExtB), Nirmala UI, Ebrima, Gadugi, Leelawadee UI ... Cambria Math, Noto if installed, then the fonts the patcher ships); a letter with a combining accent that has a precomposed form is that letter, scripts that join or reorder (Arabic, Hebrew, the Indic scripts, Thai ...) are shaped and ordered by Windows a whole run at a time, colour emoji keep their own colours, and a letter no font has is an empty box in the font\'s style (never "?"). Not yet seen in a running game.'),
                 ("unicode_system_font", 'every letter, ASCII too, is drawn with the font chosen in the patcher (Tools tab, Unicode Font..., or the Font box beside the setting; Segoe UI unless another; a font file works too), then the shared fallback chain, each game font keeping its line height, baseline, weight and shading, its size fitted so "The quick brown fox jumps over the lazy dog 0123456789" is as wide as the game draws it (within 60%-130%), in the game\'s colours (colour emoji in their own). Not yet seen in a running game.'),)
    ),
)


TIME_WARP = (
    Fact(
        "Not in the unpatched game.",
        patched=(("time_warp", "a clock on the Nursery shelf of the Supplies store's Upgrades view "
                  "(its tooltip shows the price). Clicking it opens the game's own popup (its own font): "
                  "type how many real-time hours should pass (1-72) or step them with the arrows, then Yes/No. It costs a flat $500, whatever the "
                  "hours. It is refused, with nothing charged, while time is stopped (Stop Time) or "
                  "with less than $500."),
                 ("free_upgrades", "a warp costs $0."),),
    ),
    Fact(
        "How much game time a warp gives depends on the speed setting, because the hours are "
        "real-time hours turned into age units exactly as time away is:",
        subs=(
            "Fast: 30 age units per hour, so 72 hours = 2160 units.",
            "Normal: 6 age units per hour, so 72 hours = 432 units.",
            "Slow: 4 age units per hour, so 72 hours = 288 units.",
            "Stop Time: refused (a stopped game throws time away).",
        ),
        patched=(("time_warp", "live check: at Normal, a 2-hour warp aged every plant 12 units and "
                  "moved the seed shop's restock 7200 real-time seconds closer; at Fast, a 1-hour warp "
                  "aged them 30 units."),),
    ),
    Fact(
        "What it does: exactly what time away does (Plant Tycoon has no catch-up cap). Every live "
        "plant's clock moves back by the hours and the game's own plant update runs at once, so "
        "each plant gets every age unit's water, health, pest, size, seed-ripening and old-age "
        "checks.",
        subs=(
            "Like a long time away, the whole warp is one catch-up, with its quirks (see Time away): "
            "age tests use the final age, so a long warp at Fast that ends past age 1720 rolls old age "
            "for every unit.",
            "The seed shop's restock time moves the same hours closer, so it restocks once at the "
            "next greenhouse check if it is due. The Sundial's Real Hours Played moves too.",
            "Not affected: nursery sales and visitors, bugs and the autosave. Dead plants and empty "
            "pots are left alone.",
            "Plants can dry out or die along the way, as they would while you were away.",
        ),
    ),
)

EXTRA_GREENHOUSES = (
    Fact(
        "Not in the unpatched game: one greenhouse of 15 pots.",
        patched=(("extra_greenhouses", "up to six greenhouses of 15 pots, 90 pots in all. Greenhouses 2-6 are "
                  "bought in order with the Extra Greenhouse item on the store's Upgrades screen (the tool "
                  "shelf): $10,000 each, $0 with Free upgrades, ticked once all five are owned; a new game "
                  "starts with none. Once one is owned, gold arrows on both sides of the greenhouse screen (the "
                  "game's own, as on the Seed Storage screen, beside the middle shelf) page through Greenhouse 1, the stock one, and the ones you "
                  "own, round again; the screen says \"Greenhouse n of m\". A greenhouse not yet bought "
                  "cannot be reached and takes no plant. Leaving the greenhouse and coming back shows the one "
                  "you last looked at."),),
    ),
    Fact(
        "Every greenhouse is the stock greenhouse screen, and the game's own code runs on its pots, so "
        "everything on this page holds pot for pot in every greenhouse: ageing, water, health and soil, "
        "pests, size, flowers, pollination and seeds, old age, every chemical (Plant Food, Bio-organic Plant "
        "Food, pesticides, Insta-Grow, the Fertilizer Bomb, Mutation Liquid, the Radioactive Plant Formula, "
        "...), every tool and tool upgrade, the water and soil upgrades, and every magic plant's effect.",
        subs=(
            "The two bombs reach every pot of the greenhouse they are used in, as in the stock game (one "
            "greenhouse per dose).",
            "Magic plants are found by growing one to age 24 in any greenhouse; their effects then reach every "
            "plant in every greenhouse.",
            "Bugs come only to the greenhouse on screen, as they come only while you are in the greenhouse in "
            "the stock game.",
        ),
        patched=(("extra_greenhouses", "checked in emulation: the same plant, planted and grown with the same "
                  "random numbers in Greenhouse 1 and in each of Greenhouses 2-6, ends byte for byte the same "
                  "after each update, each chemical, pollination, moving and emptying a pot."),),
    ),
    Fact(
        "Permanent, game-wide effects are kept once for the whole game, not per greenhouse, so every "
        "greenhouse and every nursery sees them exactly as Greenhouse 1 and Nursery 1 do:",
        subs=(
            "Magic plants and the Golden Berries, once found in any greenhouse (the Rose of Joy, the Flower of "
            "Knowledge and the rest): their effects reach every plant in every greenhouse, and the visitor "
            "bonus counts in every nursery.",
            "Tool upgrades, the Second to Ninth Seed Box, water and soil upgrades and every store purchase.",
            "Nursery ornaments: each counts in every nursery as soon as it is bought.",
            "Discovered species, prices, money, goals and statistics.",
            "Checked in emulation: with every magic plant found and every tool upgrade owned, a plant grows "
            "byte for byte the same in all six greenhouses (and differently without them), and switching "
            "greenhouses or nurseries never changes any of these values.",
        ),
    ),
    Fact(
        "Per greenhouse, as in the stock game, where it acts on the pots on screen: the Fertilizer Bomb and "
        "the other bomb reach the 15 pots of the greenhouse they are used in; bugs come to the greenhouse on "
        "screen.",
    ),
    Fact(
        "Clocks and time away: every plant update (every 61 real-time seconds in the greenhouse, at once on "
        "entering it, and after a Time Warp) updates all six greenhouses, one after the other, with the same "
        "clock. A greenhouse you are not looking at grows exactly as if it were on screen, and time away is "
        "caught up in every greenhouse when you come back. A Time Warp moves every live plant's clock in all "
        "six greenhouses.",
    ),
    Fact(
        "Moving things between greenhouses. The arrows do not change screen, so whatever you hold stays in "
        "your hand, as it does while you move over one greenhouse (the unpatched game empties your hand only "
        "when a screen opens: the greenhouse's own opening clears it, and so does the nursery's):",
        subs=(
            "A plant: drag it onto an arrow, as you drag it to another pot. It moves to the same pot place in "
            "the greenhouse that arrow leads to, or to that greenhouse's first empty pot if the place is taken, "
            "and that greenhouse is shown. If it has no empty pot, a box says so and the plant stays.",
            "Pollen: carried; dropped on a plant in another greenhouse it pollinates it exactly as the same two "
            "plants would within one greenhouse.",
            "Seeds taken from a plant: carried; plant them in an empty pot, drop them on the seed box or in the "
            "trash in any greenhouse, and they are the seeds of the plant they came from. Dropped anywhere "
            "else they go back to that plant.",
            "Seeds from the seed tray (Legendary Seeds too), tools and chemicals: carried, and they work on the "
            "new greenhouse's pots. The Trash bin is the same in every greenhouse: seeds and plants go in it, "
            "and so do the four chemicals of the Upgrades view (see Chemicals); the tools and the game's own "
            "chemicals never do.",
            "Nursery ornaments are never placed: each counts as soon as it is bought, so there is nothing to "
            "move.",
        ),
    ),
    Fact(
        "Selling: in the stock game you tag any mature, living plant for sale where it stands (select it, then "
        "the greenhouse's nursery button; or the button that tags them all), and it stays in its pot. The game "
        "has no other cap: the nursery's 15 spots are the 15 pots, so at most 15 plants can be for sale at "
        "once. With the extra greenhouses (and no extra nurseries) that stock maximum holds for all six "
        "together: at most 15 plants are for sale at once, counting every greenhouse. Putting a 16th up for sale "
        "says \"Your nursery is full!\"; the greenhouse's put-everything-up button stops at 15. The nursery "
        "shows the plants for sale from all six greenhouses, so visitors, prices and the visitor limit (2 per "
        "plant for sale, see Selling and visitors) are exactly the stock game's. Sold plants leave their pots as "
        "in the stock game. Extra nurseries raise the limit (see Extra nurseries).",
    ),
    Fact(
        "Every greenhouse screen is named at the top in the game's font: \"Greenhouse 1\" (the stock one) to "
        "\"Greenhouse 6\", with \" of m\" (m = the greenhouses you own) once you own more than one.",
    ),
    Fact(
        "Saves: the save file keeps the stock layout (Greenhouse 1's pots). Greenhouses 2-6 are kept beside "
        "it in \"Plant Tycoon Fix Patcher Data\\Extra Greenhouses <slot>.dat\", written with every save "
        "(to a temporary file, then renamed) and read back when the slot loads. A file that cannot be read "
        "is set aside as \".unreadable\" and never overwritten; deleting the slot deletes it. Switching the "
        "setting off hides Greenhouses 2-6 with their plants (they come back when it is on again), so empty "
        "them first.",
    ),
)

EXTRA_NURSERIES = (
    Fact(
        "Not in the unpatched game: one nursery of 15 spots, so at most 15 plants for sale at once.",
        patched=(("extra_nurseries", "Nurseries 2-6 are bought in order with the Extra Nursery item on the store's "
                  "Upgrades screen (the Nursery shelf): $10,000 each, $0 with Free upgrades, ticked once all five "
                  "are owned; a new game starts with none. Without any, the stock limit of 15 holds. Each one "
                  "bought adds 15 spots: 30, 45, 60, 75, 90 plants for sale at once."),),
    ),
    Fact(
        "Each nursery is the stock nursery screen, run by the game's own code, with its own 15 spots. Gold "
        "arrows at the top (the game's own) page through Nursery 1, the stock one, and the ones you own; each "
        "screen is named \"Nursery 1\" to \"Nursery 6\" (\" of m\" once you own more than one). Switching is "
        "instant and changes only the plants on the 15 stands: the visitors stay exactly as they are (where "
        "they walk, what they do, their timers), and so do the visitor limit counted when you entered the "
        "nursery (2 per plant for sale, see Selling and visitors) and the number browsing that the buy rolls "
        "use. Visitors never hold a plant: a comment looks at a stand's plant there and then, so after a switch "
        "they look at the new nursery's plants. A plant sold on a stand stays there, marked sold, until you "
        "leave the nursery; leaving empties the sold pots of every nursery, as the stock nursery empties its "
        "own. A plant you were dragging to rearrange the nursery goes back to its stand.",
        subs=(
            "Every sale rule (the buy roll, prices, visitors, comments) is the stock one, per nursery.",
            "All bought nurseries sell at once, but only while you are in the nursery (the stock game sells "
            "only there too). Every 2 real-time seconds the game's own buy roll runs for the nursery on "
            "screen, then once for each other nursery in order (Nursery 1, 2, ...), each roll over its own 15 "
            "spots in the stock order, all with the visitors browsing the nursery on screen (E = half of "
            "them, as in Selling and visitors). So with every nursery full, 90 plants roll every 2 seconds.",
            "Visitors come only to the nursery on screen, and its visitor limit counts its own plants for sale, "
            "never past the stock maximum. A plant sold in another nursery is paid and counted at once, with "
            "the cash register sound, but no visitor carries it off and no price marker shows; it leaves its "
            "pot when that nursery is shown or you go back to the greenhouse, like any sold plant. A plant "
            "treated with the Radioactive Plant Formula (Store Upgrades and Items) is paid its species' "
            "highest selling price there too, exactly as on screen: the mark moves with the plant's pot "
            "(see Radioactive Plant Formula).",
            "With no nursery bought the roll is the stock one alone.",
        ),
    ),
    Fact(
        "Getting a plant into a nursery: tag it for sale in its greenhouse (the nursery button, or the button "
        "that tags them all), as in the stock game; it stays in its pot. Tagged plants fill the nurseries in "
        "order: Nursery 1 first (a Greenhouse 1 plant at its own pot's spot, as in the stock game), then "
        "Nursery 2, and so on, Greenhouse 1's plants before Greenhouse 2's, pot by pot. When a plant sells or "
        "is taken off sale, the ones after it move up. Tagging one more than the nurseries hold says \"Your "
        "nurseries are full!\".",
    ),
    Fact(
        "Saves: the nurseries bought are kept with the extra greenhouses in \"Plant Tycoon Fix Patcher "
        "Data\\Extra Greenhouses <slot>.dat\". Switching the setting off brings back the stock limit of 15; "
        "take plants off sale until 15 or fewer are for sale first.",
    ),
)

INDEX = (
    Fact(
        "Every gameplay roll, with its exact odds:",
        subs=(
            f"Pests Random(10000) < X (X in 8192); old age {at_most(1000, 9)}; age-7 branches "
            f"{below(100, 10)}; size loss {below(100, 50)}.",
            f"Flowers: Random(2) rolls; a kept at 1 on {at_least(100, 10)}; b on {at_least(100, 50)}.",
            "Seeds: Random(3), 33.33% each.",
            "Mutation Liquid: Random(2), 50.00%, twice.",
            f"Shop seeds: Random(5), Random(4), Random(6), Random(8); Extinct high genes {below(100, 15)}.",
            "Selling: Random(1300) <= k x E every 2 real-time seconds in the nursery, per plant for "
            "sale.",
            f"Visitors: arrival {below(100, 55)}; 1-3 by Random(3); stay Random(100) < 20 + 60T/67; "
            f"leave {below(100, 20)}.",
            f"New asking prices: Random(V/2), minus on {at_most(100, 50)}.",
            f"Bugs: Random(100) < t; plant path {at_most(100, 75)}; duplicate skip {below(100, 40)}.",
            "Shears, Vitamins, Plant Food, Fertilizer Bomb, Insta-Grow: the ranges in their groups.",
        ),
    ),
    Fact(
        "Every timer:",
        subs=(
            "Age unit: 2, 10 or 15 real-time minutes (Fast, Normal, Slow).",
            "Plant update: every 61 real-time seconds in the greenhouse.",
            "Bugs, wind-chimes, music check and shop reroll check: every 3 real-time seconds in the "
            "greenhouse.",
            "Nursery (visitors and sales): every 2 real-time seconds while in the nursery.",
            "Shop reroll: 86401 real-time seconds.",
            "Autosave: every 601 real-time seconds while the game is open (not while a message box is "
            "open).",
        ),
    ),
)


if __name__ == "__main__":
    import sys

    import game_mechanics

    sys.stdout.write(game_mechanics.render_text(page()))
