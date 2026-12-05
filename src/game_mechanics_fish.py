"""Fish Tycoon's Game Mechanics page: the facts.

Traced in the vanilla LDW "Fish Tycoon.exe" (v1.6.2). Every chance is the
game's own test with its exact odds (game_mechanics.chance).
"""

from __future__ import annotations

from game_mechanics import Fact, GamePage, Group, at_most, below, chance, each
from unicode_data import NAME_BOX_BYTES
from breeding_fish import BODY_NAMES, FIN_NAMES, ds_index, species_name

STEP = "one age step (5, 10 or 15 real-time minutes at 2x speed, Normal and 1/2 speed)"


def page() -> GamePage:
    return GamePage(
        game_id="fish",
        title="Fish Tycoon",
        intro=(
            "How Fish Tycoon really works underneath, read from the game's code. Every chance below "
            "is the game's own roll: Random(n) is the C runtime's rand() % n, so a roll like "
            "\"Random(100) <= 40\" is 41.04%, not 41%."
        ),
        time_and_units=(
            "Two clocks (see Clocks for every timer). Game time is fish age steps: the speed option "
            "sets the real-time length of one step, 2x speed 5 minutes, Normal 10 minutes (the "
            "default), 1/2 speed 15 minutes, and Stop Time pauses it; it keeps counting while the "
            "game is closed. Real time is the wall clock: it ignores the speed setting, and most "
            "real-time timers only run while the game is open, in their own screen. A fish is a "
            "baby at age 1-5, a teen at 6-19 and an adult from 20 (game time). \"Per step\" means "
            "once per age step of each fish. Difficulty is Easy, Medium (the default) or Hard."
        ),
        groups=(
            Group("Clocks", CLOCKS),
            Group("Time away (catch-up)", TIME_AWAY),
            Group("Which tank counts", SCOPE),
            Group("Ages and stages", AGES),
            Group("Health", HEALTH),
            Group("Sickness", SICKNESS),
            Group("Food", FOOD),
            Group("Breeding and babies", BREEDING),
            Group("Eggs", EGGS),
            Group("Magic fish", MAGIC_FISH),
            Group("Magic fish one by one: how to get each", MAGIC_HOW),
            Group("Medicines and chemicals", CONSUMABLES),
            Group("Permanent store items", PERMANENT_ITEMS),
            Group("Research", RESEARCH),
            Group("Everything together: a tank with every upgrade, research and creature", TOTALS),
            Group("Selling and customers", SELLING),
            Group("Names and numbers: every body and fin", NAMES_AND_NUMBERS,
                  note="The game shows names, the code uses numbers (genes). This table gives each gene "
                       "its in-game body name, fin name and rarity."),
            Group("Species and prices", PRICES),
            Group("A new game", NEW_GAME),
            Group("Goals and popups", GOALS),
            Group("DS store animals", DS_ANIMALS,
                  note="Only with the DS Store Items setting. The store calls them \"magically enhancing\"; "
                       "these are their real effects."),
            Group("3 extra tanks (patcher)", EXTRA_TANKS,
                  note="Only with the 3 extra tanks setting (on by default)."),
            Group("Extra supply slots (patcher)", SUPPLY_SLOTS,
                  note="Only with the Extra supply slots setting (on by default), which also turns on the "
                       "store's Upgrades screen they are sold on."),
            Group("Time Warp (patcher)", TIME_WARP, note="Only with the Time Warp setting (on by default), which also turns on the store's Upgrades screen it lives on."),
            Group("Names and letters", TEXT_ENTRY),
            Group("Music and sounds", MUSIC),
            Group("Hidden keys, clicks and cheats", HIDDEN),
            Group("Plant Tycoon's topics here", OTHER_GAME),
            Group("Chance and timer index", INDEX),
        ),
    )



def gn(gene: int) -> str:
    """A gene with its in-game names, body then fin: "11 (Comet / Crimson)"."""
    i = ds_index(gene)
    return f"{gene} ({BODY_NAMES[i]} / {FIN_NAMES[i]})"


def genes_named(genes) -> str:
    return ", ".join(gn(g) for g in genes)


def sp(body: int, fin: int) -> str:
    """A species with its numbers: "Crimson Comet (11, 11)" (body, fin)."""
    return f"{species_name(body, fin)} ({body}, {fin})"


def _tier(gene: int) -> str:
    if gene > 20:
        return {23: "rare", 24: "half-rare", 25: "rare", 26: "common", 27: "rare", 28: "half-rare",
                29: "rare"}[gene]
    return "rare" if gene % 2 else ("common" if gene % 4 == 0 else "half-rare")


NAMES_AND_NUMBERS = (
    Fact("A fish is a body gene and a fin gene. A species is called its fin name then its body name, "
         "so body 11 with fin 11 is the Crimson Comet. Below, each gene is listed as number, body "
         "name, fin name and rarity (common / half-rare / rare)."),
) + tuple(
    Fact(f"Gene {g}: body {BODY_NAMES[ds_index(g)]}, fin {FIN_NAMES[ds_index(g)]}, {_tier(g)}.",
         subs=(("Only with the DS Exclusive Fish setting.",) if g > 20 else ()))
    for g in tuple(range(0, 21)) + tuple(range(23, 30))
) + (
    Fact("Genes 21 and 22 are not used by fish: 21 is the Golden Seahorse's sprite slot and 22 its body."),
)

CLOCKS = (
    Fact(
        "Game time = age steps (5, 10 or 15 real-time minutes at 2x speed, Normal and 1/2 speed). "
        "It is the wall clock turned into steps, so it keeps counting while the game is closed (the "
        "save keeps the clock), caught up when the tank screen next updates (see Time away). Stop "
        "Time throws the banked time away. Game time runs: fish ageing, health, sickness, food, "
        "breeding and pregnancy (4 age steps), and research (about 49 age steps).",
    ),
    Fact(
        "Real time = the wall clock or the game's own tick counter, the same at every speed. None "
        "of these timers is paused by Stop Time except the ambient sounds, and none counts while "
        "the game is closed:",
        subs=(
            "Fish update check: every 301 real-time seconds or more, only while the tank screen is "
            "open (see Time away for the short waits).",
            "Selling: one sale roll per real-time second while the selling scene is open, none for "
            "5 real-time seconds after a sale. It keeps rolling while a message box covers the "
            "selling scene (code reading, not seen live).",
            "Customers decide every quarter real-time second (26 hundredths in practice); they "
            "stand still while a message box is open.",
            "Autosave: every 30 real-time minutes from the game's start, in any screen, but not "
            "while a message box is open.",
            "Thought bubbles and the shop's click texts stay 4-5 real-time seconds; tank hints 2 "
            "real-time seconds.",
            "Random tank sounds: due 210 real-time seconds after the last check, on the tank screen "
            "only (the first 630 real-time seconds after the intro); skipped under Stop Time (see "
            "Music and sounds).",
            "Tutorial waits (real-time): the next tip 25 seconds after a mating, 500 seconds (shown "
            "at the first fish update after that, so 500-801 seconds) after the \"basics\" tip, "
            "7 seconds after returning from the species screen. The three share one timer, so a "
            "later one replaces an earlier one. They start over after a restart.",
            "Splash screen: 3 real-time seconds (6 in the full version). The \"Real Hours Played\" "
            "statistic counts real time from your first tank visit to quitting, this session only.",
        ),
    ),
    Fact(
        "While a message box is open (tips, Buy?, Options, Statistics, Unlock), the screen behind "
        "it is still drawn but its update stops: fish do not update, customers freeze, and the "
        "autosave waits. The game keeps running when it is not the active window or is minimised.",
    ),
    Fact(
        "Speed 1/2 speed, Normal and 2x speed change only game time. Stop Time pauses fish steps, "
        "research and the ambient sounds; nothing else checks it.",
    ),
    Fact(
        "The speed is saved with the game and loaded as the save holds it. The game only ever "
        "sets 2x speed, Normal, 1/2 speed or Stop Time, but a save edited or damaged to hold "
        "speed 0 crashes the game to the desktop as soon as a fish ages (an age step divides "
        "by the speed).",
        patched=(("fix_vanilla_bugs", "a save with speed 0 loads at Normal speed instead of "
                  "crashing; every other speed loads as saved."),),
    ),
)

TIME_AWAY = (
    Fact(
        "Fish only update while the tank screen is open: once every 301 real-time seconds or more, "
        "at once when you open the tank screen or switch tanks, and again 11 real-time seconds "
        "later; also 2 real-time seconds after the Unknown Chemical, 8 after Growth Hormone, 5 "
        "after the starter eggs and 11 after other eggs. It is put off 10 real-time seconds while "
        "you drag a fish. In the store, the selling scene, the species screen or the options, nothing "
        "updates; the time is caught up the next time the tank screen opens.",
    ),
    Fact(
        "Every update covers all four tanks (Tank One, Tank Two, the selling tank and the "
        "isolation tank), whichever is on screen.",
        patched=(("extra_tanks", "and Tank 4, Tank 5 and Tank 6, with the same catch-up."),),
    ),
    Fact(
        "An update turns each fish's banked real time into age steps and runs every step's "
        "health, sickness, food and death checks one by one. The time banked at once is capped:",
        subs=(
            "More than 72 real-time hours (259200 s) banked: 72 hours of steps, so 864 steps at 2x "
            "speed, 432 at Normal and 288 at 1/2 speed.",
            "Up to 72 real-time hours, by speed. 2x speed: up to 32400 real-time seconds (108 "
            "steps) is kept, more becomes 25200 s (84 steps). Normal: more than 25200 real-time "
            "seconds becomes 25200 s (42 steps). 1/2 speed: more than 18000 real-time seconds is "
            "raised to 25200 s (28 steps).",
            "So time away is not counted evenly. At Normal speed, 71 real-time hours away gives 42 "
            "steps (7 hours' worth) and 73 real-time hours away gives 432 steps (72 hours' worth).",
            "The rest of the banked time below one step is kept for the next update.",
        ),
    ),
    Fact(
        "Stop Time: no fish ages, eats, gets sick or dies, and research stops. Paused real time "
        "is thrown away, also while the game is closed. Leaving Stop Time resets every fish's banked "
        "time.",
    ),
    Fact(
        "Research uses its own timer, which is never capped: all time away counts in full.",
    ),
    Fact(
        "A pregnant fish gives birth at the first update after her due age, so a mother who is due "
        "while you are away gives birth when you return, and her babies start older: they catch up "
        "the steps they missed at their next update.",
    ),
    Fact(
        "If the computer's clock goes backwards, a fish whose last update is in the future is set to "
        "30 real-time seconds ago.",
    ),
)

AGES = (
    Fact("Babies are 1-5, teens 6-19, adults 20 and up. A fish shows as a baby from age 1."),
    Fact(
        "From an egg (age 1) to adult (20) is 19 steps: 95, 190 or 285 real-time minutes at 2x "
        "speed, Normal and 1/2 speed.",
        patched=(("slider_fish_growth_speed", "one step is 600 x speed / (slider x 10) real-time seconds instead "
                  "of 60 x speed (0x41FFE9, 0x42006C), so steps come the slider's times as often, with their "
                  "health, sickness, food, pregnancy and birth checks; the catch-up caps on real time are "
                  "unchanged, and the Time Warp's hours give the slider's times as many steps."),),
    ),
    Fact(
        "Only adults get sick, count as magic fish, breed, sell, or reveal their species. Growth "
        "Hormone works up to age 40.",
    ),
    Fact(
        "There is no death of old age and no age limit. The only effect of old age is +15 to the "
        "sickness odds above age 600 (see Sickness).",
    ),
    Fact("The Golden Seahorse never ages."),
    Fact(
        "The tank screen shows no count of its fish or their stages.",
        patched=(("tank_greenhouse_counts", "three lines at the top left of the water, for the tank on "
                  "screen: \"Fish: 12 of 21 (8 adults, 3 teens, 1 baby)\" (of 30 with Bigger tanks) with "
                  "these same stages, then its creatures (the Golden Seahorse and DS Store Items' animals, "
                  "read from their own animal records), then \"Isolation tank: 1 of 1 (1 adult)\". A line "
                  "\"Sick: 2 fungus, 1 ick  Low Health: 3\" shows when live fish are sick (+0x40: 1 fungus, 2 "
                  "ick) or have Low Health (health 1-25, exactly when the game draws the health bar red, "
                  "0x41BF33; German \"Niedrige Gesundheit\"); the isolation line gets it too. A \"Counts: "
                  "On/Off\" button at the water's top right (694, 60) hides them, remembered in Tank Counts.ini "
                  "beside the DLL, never the save. Dead "
                  "fish are shown apart as \"Dead: n\". With 3 extra tanks it counts Tanks 4-6 too, and the "
                  "lines sit lower (y 136), under the tank's name and For sale button. Drawn every frame "
                  "over everything in the tank (first thing in the tank screen's overlay, 0x443A70), "
                  "under only what the hand holds and popups; display only."),),
    ),
)

HEALTH = (
    Fact(
        "Health runs from 0 to 100. Each age step, each fish's health changes by the sum of the "
        "parts below, then is clamped to 0-100. A fish at 0 dies at the end of that step and stays "
        "in the tank as a dead fish until you throw it away.",
        subs=(
            "Rarity by Fish Environment research level (L1 / L2 / L3): common genes +1 / +3 / +5, "
            "half-rare genes -1 / +1 / +3, rare genes -19 / -6 / 0. A fish takes the rarest of "
            "its body and fin.",
            f"Temperature Regulator owned: {at_most(100, 40)} chance of +1.",
            f"Aeration System owned: {at_most(100, 40)} chance of +1.",
            f"Easy difficulty: {at_most(100, 30)} chance of +1.",
            "If the fish is sick or its food is below 5, a positive total becomes 0; if it is sick, "
            "-1 more.",
        ),
        patched=(("blue_dead", "a dead fish is drawn pure blue: the game's dead-fish pictures (the dead baby and "
                  "teen sheet, the dead adult sheet, the DS fish's dead sheet) have every visible pixel set to "
                  "exactly RGB(0,0,255) as they load (alpha kept, so the shape stays), wherever the fish is "
                  "drawn. Living fish are drawn as before; saves and the fish's data are unchanged."),
                 ("red_dead", "the same, in pure red RGB(255,0,0) (the two settings exclude each other)."),),
    ),
    Fact(
        f"Common genes are {genes_named((0, 4, 8, 12, 16, 20))}; half-rare genes are "
        f"{genes_named((2, 6, 10, 14, 18))}; every odd gene is rare (see Names and numbers).",
        patched=(("ds_fish", f"the DS genes follow the DS game's rarity: {genes_named((23, 25, 27, 29))} are rare, "
                  f"{genes_named((24, 28))} half-rare, {gn(26)} common. For health, though, every fish with a DS body or a "
                  "DS fin is rare, whatever its other part: -19 / -6 / 0 a step at Fish Environment "
                  "level 1 / 2 / 3, exactly like the stock rare fish, so it keeps its health only at "
                  "level 3 (the DLL's tier at 0x41DF68). Sickness keeps the body's own DS tier."),),
    ),
    Fact(
        "There is no survival roll: a fish whose health reaches 0 dies.",
        patched=(("ds_store", "with a Moray Eel in the tank (swimming or in its rock), a dying fish "
                  f"survives at health 10 on {below(10, 1)}."),),
    ),
    Fact(
        "Overfeeding: feeding a fish whose food would go above 100 costs it 2 health. The Golden "
        "Seahorse is never hurt by it.",
    ),
)

SICKNESS = (
    Fact(
        "Only adults get sick, and only when not sick already. Each age step a fish rolls "
        "Random(10000) < X; its sickness is then fungus or ick, "
        f"{chance(2, 1)} each.",
        subs=(
            "X by the body's rarity and Fish Food research level (L1 / L2 / L3): common 10 / 5 / 1, "
            "half-rare 20 / 10 / 3, rare 30 / 20 / 5. Only the body counts, and Fish Environment "
            "research does not change it.",
            "Easy: X - X/5. Hard: X + X/2.",
            "Plant of Curing owned: X halved, always. Otherwise the Cleaning Snail halves it on "
            f"{at_most(100, 49)}. Stock, the two never stack. With the \"Snail and Plant of Curing "
            "stack\" setting (on by default) they do: the plant halves X, then the snail halves it "
            f"again on {at_most(100, 49)}. The halving comes before the +6 and +15 below, so those "
            "are never halved.",
            "Each other sick fish in the same tank: +6 (not on Easy), dead fish that were sick "
            "included.",
            "Age above 600: +15.",
        ),
        patched=(("slider_fish_sickness", "X (with every part above, the Snail and Curing halving included) is "
                  "multiplied by the slider at the roll (0x41E2A8): Random(10000) < X x N, the part of a whole "
                  "rolled by the DLL's own numbers, so 10x can reach always."),),
    ),
    Fact(
        "Example: a rare-bodied adult with no Food research on Medium is sick on Random(10000) < 30, "
        f"{chance(10000, 30)} per step.",
    ),
    Fact(
        "A second age bonus, +30 above age 800, is dead code: the age-600 test catches every such "
        "fish first.",
    ),
    Fact(
        "A sick fish cannot gain health and loses 1 extra each step (see Health), loses a pregnancy "
        "at every step, and sells far less easily (see Selling and customers).",
    ),
)

SCOPE = (
    Fact(
        "Quick answers: does it have to be in the selling tank (or any particular tank)?",
        subs=(
            "Ornaments: no. Each one owned adds a customer wherever it is, and it can never be "
            "thrown away.",
            "Golden Seahorse and customers: it does not need to be in the selling tank. Its 2 more "
            "customers and walk-over points come from owning it, from any tank, even after it is "
            "gone.",
            "Golden Seahorse's DS-exclusive health bonus (with DS Store Items): it works only on "
            "the fish in the tank the seahorse is swimming in (see Permanent store items).",
            "Magic fish: to be found, a live adult in any tank (then it counts for customers "
            "forever, even if it dies). For its effect, yes: it must be a live adult in the same "
            "tank as the fish it acts on (Fertility and Mutation: the tank where the mother gives "
            "birth). Selling-tank fish only get it from a magic fish in the selling tank.",
            "Plants, snail, aerator, regulator and research: no, they work in every tank.",
        ),
        patched=(("ds_store", "Puffer Fish, Sting Ray and Moray Eel: yes, each acts only on the "
                  "fish in its own tank, and a creature in the selling tank is never sold."),
                 ("multiple_ornaments", "Ornament copies: no tank counts; they are decoration only and "
                  "add nothing anywhere. The original's customer still counts from any tank: it comes "
                  "from owning the ornament, not from where it is."),),
    ),
    Fact(
        "Do duplicates stack? (two or more of the same thing)",
        subs=(
            "Magic fish: no. Two of the same magic fish in a tank work exactly like one (the game "
            "only checks whether at least one live adult is there): still one extra baby, still +1 "
            "health, one Growth or Mutation roll.",
            "Ornaments, plants, the snail, the aerator, the regulator and the Second Tank: each can "
            "only be bought once, so there are no duplicates.",
            "Golden Seahorse, stock effects: no. More seahorses (with Buy Multiple Golden "
            "Seahorses) add no more customers or walk-over points; owning one is what counts.",
        ),
        patched=(("multiple_ornaments", "Ornaments: no. You can buy copies, but the effect comes from "
                  "owning the ornament (its store-item dword, state + item x 20 + 0x78, which a copy never "
                  "touches): with 0, 1 or 10 copies the selling scene gets the same customers and the "
                  "\"more decor\" thought the same odds."),
                 ("ds_store", f"the DS-exclusive effects: Golden Seahorse and Sting Ray stack, "
                  f"each one in a tank gives its own {below(100, 82)} roll for +1 health; Puffer "
                  f"Fish stack, each one gives +1 food and its own {below(100, 60)} roll for +1 "
                  f"more (food and health still cap at 100); Moray Eels do not stack, a dying fish "
                  f"gets one {below(10, 1)} roll however many eels are in the tank."),),
    ),
    Fact(
        "Every update runs all four tanks together: the first tank, Tank Two, the selling tank and "
        "the isolation tank. A tank you are not looking at keeps going (0x41FE70, tanks 0-3).",
        patched=(("extra_tanks", "Tank 4, Tank 5 and Tank 6 too, by a second run of the same "
                  "update (see 3 extra tanks)."),),
    ),
    Fact(
        "Magic fish work only in their own tank: a live adult (age 20 or more) of the species must "
        "be in the same tank as the fish it acts on (0x41DE90 scans only that tank).",
        subs=(
            "Health, Sustenance, Growth and Curing act on the fish in their tank, the isolation tank "
            "included.",
            "Fertility and Mutation act at a birth: what counts is the tank the mother gives birth "
            "in. Births never happen in the isolation tank, so there they do nothing.",
            "The customer bonus of a discovered magic species is permanent and counts everywhere.",
        ),
    ),
    Fact(
        "Owned items work in every tank, wherever they are drawn: the Aeration System, Temperature "
        "Regulator, Cleaning Snail, all four plants, research and the Golden Seahorse are game-wide "
        "flags. The snail and plants are only drawn in the tank screens; that is all.",
    ),
    Fact(
        "Ornaments count wherever they are: each one owned adds a customer, in any tank. Moving "
        "them is only decoration. The only tank-specific part of the customer count is the adults "
        "in the selling tank.",
    ),
    Fact(
        "Things you use act on the tank you are looking at (never directly on the isolation tank):",
        subs=(
            "Food and the Ick and Fungal Treatments: every fish in that tank, plus the fish in the "
            "isolation tank if there is one.",
            "Vitamins, Growth Hormone and the Unknown Chemical: only that tank's fish.",
            "Eggs hatch into that tank.",
        ),
    ),
    Fact("Sickness spreads per tank: each other sick fish in the same tank adds 6 to the odds "
         "(not on Easy)."),
    Fact("DS store animals act only on the fish in their own tank.",
         patched=(("ds_store", "the Stingray, Pufferfish and Moray Eel each count only in the tank "
                   "they are in."),)),
)

FOOD = (
    Fact(
        "Food runs from 0 to 100. Feeding gives every live fish in the tank you are looking at +50, and the fish in "
        "the isolation tank too, capped at 100, "
        "whatever the Fish Food research level; research only changes the food's look.",
    ),
    Fact(
        "Each age step a fish loses food by Fish Food research level: L1 always -1, "
        f"L2 -1 on {at_most(100, 60)}, L3 -1 on {at_most(100, 30)}.",
        patched=(("slider_fish_hunger", "when the fish loses food it loses the slider's number instead of 1 "
                  "(0x420527, 0x420542, 0x42054E); a part (0.5) is lost that share of the time, by the DLL's "
                  "own numbers. The game's roll is the same."),),
    ),
    Fact(
        "Starving: at food 2 or less, food drops to 0 and the fish loses 1 health per step.",
        subs=(
            "The Plant of Incubation ($200) rescues starving fish: "
            f"{at_most(100, 20)} chance per step of food +5. (The two plants do each other's job in "
            "the game: see Permanent store items. With Fix Vanilla Bugs it is the Plant of Nutrition.)",
            "Magic Fish of Sustenance in the tank: the -1 health is never taken (see Magic fish).",
        ),
    ),
)

BREEDING = (
    Fact(
        "Breeding is certain: there is no roll and no male or female. Drop an adult fish on the "
        "isolation tank while another fish is in it, and the fish already there becomes pregnant, "
        "as long as it is a live, healthy, adult fish that is not already pregnant. The fish you "
        "dropped can be sick; it goes back to its tank unchanged.",
    ),
    Fact(
        "She is due at her age + 3 and gives birth at the first update after that: 4 age steps "
        "after mating, which is 3 to 4 step lengths of real time (her part-step already banked "
        "counts): 15-20, 30-40 or 45-60 real-time minutes at 2x speed, Normal and 1/2 speed. While she stays in the "
        "isolation tank her pregnancy is frozen; she gives birth once she is back in another tank "
        "and has aged a step.",
    ),
    Fact(
        "A litter is 1 baby, +1 with a live adult Magic Fish of Fertility in her tank, +1 with the "
        "Plant of Fertility: 1-3 babies. Neither parent pays anything for it.",
    ),
    Fact(
        "A baby's body is the parents' bodies averaged and rounded down, and the same for the fin. "
        "Babies start at health 100 and food 90, in their mother's tank.",
        patched=(("ds_fish", "for a body (or fin) pair with a DS gene, the DS game's rule: the "
                  "average, with an odd total rounded up or down at random, one roll per litter "
                  "shared by body and fin; a pair without a DS gene still rounds down."),),
    ),
    Fact(
        "A baby born into a full tank (21 fish) is lost without a message. The game's "
        "\"One of your tanks is full!\" warning is never shown.",
        patched=(("bigger_tanks", "Tank 1, Tank 2 and the Sale Tank (Tank 3) hold 30 fish, and with 3 extra "
                  "tanks so do Tanks 4-6 (the isolation tank still holds one). Fish 22-30 get everything fish 1-21 get: ageing, food, health, "
                  "sickness and its spread, breeding, magic fish, medicines, chemicals, growth hormone, "
                  "the store animals' effects, customers and selling."),),
    ),
    Fact("A sick mother loses her pregnancy; a dead mother never gives birth."),
)

EGGS = (
    Fact(
        "Every egg type hatches Random(2) + 3 babies (3 or 4, "
        f"{chance(2, 1)} each), +1 with the Plant of Nutrition ($350; the Plant of "
        "Incubation with Fix Vanilla Bugs), +1 on "
        "Easy. Eggs hatch at age 1 in the tank you drop them in.",
    ),
    Fact(
        f"Common Fish Eggs ($120): body and fin each one of {genes_named((0, 4, 8, 12, 16, 20))} (1 in 6 each), so "
        "1 egg in 36 is the magic Greenfin Spotanus.",
    ),
    Fact(f"Unusual Fish Eggs ($450): body and fin each one of {genes_named((2, 6, 10, 14, 18))} (1 in 5 each)."),
    Fact(
        f"Rare Fish Eggs ($1200): body and fin each one of {genes_named(range(0, 19, 2))} (1 in 10 each). Never a "
        "rare (odd) gene and never 20.",
    ),
    Fact(
        "Eggs only go in slot #4.",
        patched=(("universal_supply_slots", "eggs, medicines and chemicals can go in any of slots "
                  "2-4."),),
    ),
    Fact(
        "Exotic Fish Eggs: not in the unpatched game.",
        patched=(("ds_store", "Exotic Fish Eggs ($2300; slot #4, or any of slots 2-4 with Universal "
                  "supply slots, where they stack like the other eggs) hatch as many babies as the "
                  "other eggs, each with a random DS-only body and a random DS-only fin (genes "
                  f"{genes_named(range(23, 30))}, 1 in 7 each)."),
                 ("free_upgrades", "Exotic Fish Eggs cost $0."),),
    ),
)

MAGIC_FISH = (
    Fact(
        "A magic fish counts when a live adult of its species is in the same tank. Finding all "
        "seven wins the game.",
    ),
    Fact("Fertility, Greenfin Spotanus (body 20, fin 16): one extra baby per litter in its tank."),
    Fact(
        "Sustenance, Speckled Leaffish (14, 14): starving fish in its tank never lose health. "
        "The game rolls Random(0) to allow the loss, and Random(0) is always 0.",
    ),
    Fact(
        "Curing, Crimson Comet (11, 11): does nothing. Its cure needs Random(0) to be non-zero, and "
        "Random(0) is always 0.",
        patched=(("crimson_comet_20_percent_cure",
                  f"each sick fish in its tank is cured on {below(100, 20)} per age step."),),
    ),
    Fact(
        f"Growth, Oriental Goldbulb (10, 9): each fish in its tank rolls {at_most(100, 10)} on "
        "every update for each step it takes plus one, when the fish's banked real time "
        "(before it is turned into steps) is over 270 seconds; a success adds 1 age, with its own health, sickness and "
        "food step.",
        subs=(
            "Live play gives about 2, 3 or 4 rolls per step (2x speed, Normal, 1/2 speed); a long "
            "time away gives about 1 roll per step, because a catch-up is one update.",
        ),
    ),
    Fact(
        "Health, Orange Snooper (5, 8): +1 health to every fish in its tank, each age step, after "
        "the step's (already clamped) health change, then clamped to 100 again. So a fish the "
        "health change left at 0 is raised to 1 and survives that step, unless starvation takes "
        "the point back.",
    ),
    Fact(
        f"Mutation, Wasp Grouper (13, 6): at each birth in its tank, {at_most(100, 15)} chance to "
        "move the father's stored body or fin one step up or down before the babies' genes are "
        "averaged. Once per litter.",
        subs=("Stock bug: the fin step tests the body's value for its 0 and 20 bounce.",),
        patched=(("ds_fish", "the step can also go from 20 into the DS genes, and the fin step "
                  "tests the fin's own value (the stock bug is fixed)."),),
    ),
    Fact(
        "The Golden Guppy, Canary Fire-Arrow (7, 7): no effect. The game never checks for it, but "
        "it counts toward the seven.",
    ),
    Fact(
        "Each magic species you have discovered also makes customers 1 point more likely to walk "
        "to the tanks (see Selling and customers).",
    ),
)

MAGIC_HOW = (
    Fact(
        "How a magic fish is found: at a fish update (the tank screen, see Clocks), any tank holding "
        "a live adult (age 20 or more) of the species. The first one sets the species' asking "
        "price and shows its message once (\"You discovered the Magic Fish of ...! ... This fish "
        "was added to your trophy case.\"), with either answer to the tutorial question. It stays "
        "found for the rest of the game, even if the fish dies. Each one found is +1 to the "
        "customers' walk-over roll and lights a decal on the tank's top strip.",
        subs=(
            "Breeding: a baby's gene is the parents' genes averaged and rounded down, so gene t "
            "needs parents adding up to 2t or 2t + 1. Gene 20 needs both parents at 20. Two Common "
            "or two Uncommon eggs' fish give only even genes; a Common with an Uncommon gives odd "
            "ones.",
            "Rare-gene fish (any odd gene) lose 19 health an age step at Fish Environment level "
            "1 and cannot grow up from an egg there: research Environment, or skip ages with "
            "Growth Hormone, or make an adult one with the Unknown Chemical.",
            "Unknown Chemical: per dose, each fish in the tank moves one particular gene one "
            "particular way on about 6.5% (body +1 6.52%, body -1 6.51%, fin +1 6.51%, fin -1 "
            "6.49%), so a fish one step from a magic one becomes it on about 6.5% per dose.",
        ),
        patched=(("ds_fish", f"the DS genes add routes, never remove one: a DS gene {gn(23)} can step "
                  f"down to {gn(20)}, and a DS x PC pair averages over the DS order (for example a DS "
                  "parent 21 with a PC 19 always gives 20). Exotic Fish Eggs hatch only DS genes, so "
                  "never a magic fish."),),
    ),
    Fact(
        "Fertility, Greenfin Spotanus (body 20 Spotanus, fin 16 Greenfin), common genes, base price B = 48.",
        subs=(
            "Every new game: the first starter egg is always one (see A new game).",
            "Common Fish Eggs: 2.777% per egg. Never from Unusual or Rare eggs.",
            "Breeding: both parents need body 20; for example Spined Spotanus (20, 12) x Twin-Fin "
            "Spotanus (20, 20), both from Common eggs, or two Greenfin Spotanus.",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(19, 16), (20, 15), (20, 17)]) + ".",
            "Effect: one more baby per litter in its tank.",
        ),
    ),
    Fact(
        "Sustenance, Speckled Leaffish (14, 14: body Leaffish, fin Speckled), half-rare genes, B = 55.",
        subs=(
            "Unusual Fish Eggs: 3.999% per egg; Rare Fish Eggs: 1.000% per egg. Never from Common "
            "eggs.",
            "Breeding: Spined Stickfish (12, 12) x Greenfin Beta (16, 16), both Common; or Flagged "
            "Goldbulb (10, 18) x Golden Bananafish (18, 10), both Uncommon.",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(13, 14), (15, 14), (14, 13), (14, 15)]) + ".",
            "Effect: starving fish in its tank never lose health. Its message says you won't need "
            "to feed as often; food still drops at the normal rate.",
        ),
    ),
    Fact(
        "Curing, Crimson Comet (11, 11: body Comet, fin Crimson), rare genes, B = 70.",
        subs=(
            "Never from eggs. Breeding a Common with an Uncommon: Orange Fruitfish (8, 8) x Speckled "
            "Leaffish (14, 14), Spined Stickfish (12, 12) x Golden Goldbulb (10, 10), or Pink "
            "Fatfish (4, 4) x Flagged Bananafish (18, 18).",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(10, 11), (12, 11), (11, 10), (11, 12)]) + ".",
            "Effect: none in the unpatched game (its cure can never happen; see Magic fish).",
        ),
        patched=(("crimson_comet_20_percent_cure", f"each sick fish in its tank is cured on "
                  f"{below(100, 20)} per age step."),),
    ),
    Fact(
        "Growth, Oriental Goldbulb (10, 9: body Goldbulb, fin Oriental), rare genes, B = 70.",
        subs=(
            "Never from eggs. Breeding needs a Rare-egg or bred parent: Golden Stickfish (12, 10) "
            "x Orange Fruitfish (8, 8), Orange Goldbulb (10, 8) x Golden Goldbulb (10, 10), or "
            "Spined Leaffish (14, 12) x Wasp Goldshark (6, 6).",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(9, 9), (11, 9), (10, 8), (10, 10)]) + ".",
            "Effect: fish in its tank sometimes gain an extra age step (see Magic fish).",
        ),
    ),
    Fact(
        "Health, Orange Snooper (5, 8: body Snooper, fin Orange), rare genes, B = 70.",
        subs=(
            "Never from eggs. Breeding: Orange Arrowfish (2, 8) x Orange Fruitfish (8, 8), Orange "
            "Goldshark (6, 8) x Orange Fatfish (4, 8), or Pink Shark (0, 4) x Spined Goldbulb (10, "
            "12).",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(4, 8), (6, 8), (5, 7), (5, 9)]) + ".",
            "Effect: +1 health per age step to every fish in its tank.",
        ),
    ),
    Fact(
        "Mutation, Wasp Grouper (13, 6: body Grouper, fin Wasp), rare genes, B = 95.",
        subs=(
            "Never from eggs. Breeding: Pink Goldbulb (10, 4) x Orange Beta (16, 8), Wasp Leaffish "
            "(14, 6) x Wasp Stickfish (12, 6), or Hornet Bananafish (18, 2) x Golden Fruitfish (8, "
            "10).",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(12, 6), (14, 6), (13, 5), (13, 7)]) + ".",
            "Effect: a 16.02% chance per litter in its tank to move one of the father's genes one "
            "step. Its message says babies can be unrelated to either parent; the change is one "
            "step at most.",
        ),
    ),
    Fact(
        "The Golden Guppy, Canary Fire-Arrow (7, 7: body Fire-Arrow, fin Canary), rare genes, B = 190, the highest base price.",
        subs=(
            "Never from eggs. Breeding a Common with an Uncommon: Pink Fatfish (4, 4) x Golden "
            "Goldbulb (10, 10), Orange Fruitfish (8, 8) x Wasp Goldshark (6, 6), or Silky "
            "Stickfish (12, 0) x Speckled Arrowfish (2, 14).",
            f"Unknown Chemical from " + ", ".join(sp(*p) for p in [(6, 7), (8, 7), (7, 6), (7, 8)]) + ".",
            "Effect: none (its message says it will make you rich; only its high price does). It "
            "counts toward the seven.",
        ),
    ),
)

# The Radioactive Growth Hormone's price rule (DS Store Items, the owner 2026-10-31: "Always pays the
# max"; native/ftfp_ds_store/ftfp_ds_store.c, on_fish_sale), shown under the hormone and in Selling.
RADIOACTIVE_PRICE = (
    "Allows treated fish to sell at max price, regardless of their set value. "
    "Treated fish sell for the highest possible price: each fish a dose heals (every fish that was in "
    "the tank before the births) is marked as treated. When a treated fish is sold, from the Sale Tank, "
    "or from Tanks 4-6 with 3 extra tanks, you are paid its species' highest selling price, 2B - 1, with "
    "B the species' base price after both Advertising research levels (B + B/10, then + B/7, each "
    "rounded down) whatever you have researched, instead of your asking price: the Breeding Guide's "
    "Highest selling with Max effects. Example: a treated Golden Guppy (B = 190) always sells for "
    "$475. That one price is what the sale adds to your money and to Money Earned. Which fish sells and when is still decided by your asking "
    "price, exactly as for any fish: the same Random(900) roll once a real-time second (see Selling "
    "and customers). The mark is part of the fish's record, so it stays with the fish through moves "
    "between tanks, the isolation tank, Tanks 4-6, every slot with Bigger tanks, saves and loads, and "
    "no time passing (real time or age steps) wears it off. A ClonaFish clone of a treated fish is "
    "treated too (it is an exact copy). Babies are never treated: neither the dose's newborns nor any "
    "later baby. The mark ends when the fish is sold, dies (a fish the Revival Potion brings back is "
    "not treated) or is thrown away. "
    "The treated price is shown beside the price you set, for a treated fish only, in two places: "
    "the Fish Store (the selling screen Sell Fish opens, where fish are sold), where the sold fish's "
    "panel shows \"Price: $40\" (your asking price) and \"Treated: $475\" (what it was paid) at the "
    "foot of the sold fish's box; and the Species Chart (the window where you set a price, for the "
    "fish in the isolation tank), where \"Treated: $475\" is under \"Price: $40\" and follows the price "
    "as you change it. The number shown is exactly what the sale pays. It is shown nowhere else: not "
    "in any tank (the Sale Tank included), and an untreated fish's prices look as in the unpatched game."
)

CONSUMABLES = (
    Fact(
        "The stock game shows no dose count and no tooltip on the supply slots: what is left of a "
        "supply is only in its record (+8, the count; the Unknown Chemical is one use whatever its "
        "count, 0x4210B7 setting it to 1 before the use, and eggs one batch, the hatch clearing the slot).",
        patched=(("ds_store", "every supply slot shows a tooltip while the mouse is over it (in the hint's own "
                  "box, under the top bar): the item's name and the doses, uses or egg batches left as the game "
                  "will spend them -- the Unknown Chemical's count with Unknown Chemical: 3 uses or Universal "
                  "supply slots, an egg stack's with Universal supply slots; the fish food by name only, as "
                  "the game keeps no amount of it; the extra slots too with Extra supply slots."),),
        label="E",
    ),
    Fact(
        "Buying one fills its supply slot: medicines go in slot #2, chemicals in slot #3, eggs in slot "
        "#4 (any of 2-4 with Universal supply slots). A medicine, Fish Vitamins or Growth Hormone "
        "purchase holds 3 doses; the Unknown Chemical 1; eggs are one batch. Each use spends one, on "
        "the tank you are looking at. There is no cooldown: \"one drop every half hour\" is only "
        "advice.",
        patched=(("extra_supply_slots", "with the seven extra slots bought, 11 supply slots in all: when "
                  "the item's own slot is full the first free extra slot takes it (with Universal supply "
                  "slots: a stack of the same item anywhere first, then the first free slot of all 11)."),),
    ),
    Fact(
        "The trash can (bottom right of the tank screen) takes only fish: a fish dropped on it is "
        "thrown away after \"Delete this fish?\" while it lives (a dead one at once), with the trash "
        "sound, and counts under Fish Trashed. Food, medicines, chemicals and eggs let go anywhere "
        "outside the tank, the trash can included, go back to their slot with a hint, and an "
        "ornament dropped on it just rests there: none of them can be thrown away.",
        patched=(("ds_store", "Exotic Fish Eggs, the Radioactive Growth Hormone, the Revival Potion and "
                  "ClonaFish let go on the trash can are thrown away with everything left in their slot "
                  "(every dose, or every hatch of a stack), with the trash sound and no question (the "
                  "game asks only about a fish). Only that slot is emptied. The food and the game's own "
                  "medicines, chemicals and eggs still go back to their slot. The slots belong to no "
                  "tank, so this is the same on Tanks 4-6. The Moray Eel and its rock go together: "
                  "trashing either takes the other, from whichever tank it is in, Tanks 4-6 included."),
                 ("fix_vanilla_bugs", "every medicine, chemical and egg (the starter eggs and the Unknown "
                  "Chemical too) let go on the trash can is thrown away with everything left in its slot, "
                  "with the trash sound and no question; only that slot is emptied, from any slot 2-4 or "
                  "an extra slot. Off the can the hints are as stock, and in the tank it is used as stock. "
                  "The fish food is never thrown away. A store ornament let go on the trash can goes after "
                  "\"Delete this fish?\" (No keeps it where it was let go): its ownership goes with it, so it "
                  "no longer brings a customer and can be bought again."),
                 ("multiple_ornaments", "the extra copies can be thrown away (see Ornaments); the "
                  "original cannot unless Fix Vanilla Bugs is on."),),
    ),
    Fact(
        "Ick Treatment ($30, 3 doses): every fish with ick in the tank you use it on, and the fish in "
        "the isolation tank, is cured on Random(100) < C: Easy 70 "
        f"({chance(100, 70)}), Medium 40 ({chance(100, 40)}), Hard 25 ({chance(100, 25)}). Each fish "
        "rolls on its own; a failed roll leaves it sick, and you can dose again at once. It does "
        "nothing for fungus.",
    ),
    Fact(
        "Fungal Treatment ($40, 3 doses): the same for fungus, with the same odds; it does nothing for "
        "ick. In the tutorial, until the breeding tip appears, any medicine (Ick or Fungal "
        "Treatment) cures a fungus-sick fish with no roll; the first such cure brings up that tip, "
        "and after that the normal odds apply.",
    ),
    Fact(
        "Fish Vitamins ($140, 3 doses): each fish in the tank you use it on with health 1-99 gains "
        "6-15 health (Random(10) + 6, 10% each), capped at 100. Sick fish get it too, but it does not "
        "cure them. Dead fish (health 0) and fish at 100 get nothing. It does not reach the isolation "
        "tank.",
    ),
    Fact(
        "Growth Hormone ($380, 3 doses): each fish in the tank you use it on aged 40 or less gains "
        "2-6 age (Random(5) + 2, 20% each), so babies and teens grow up sooner. Only one age step's "
        "health, sickness and food checks run for the whole jump (the last one); on Hard every "
        "skipped step runs. Fish older than 40 and dead fish get nothing. A new game starts with 1 dose in slot #3.",
    ),
    Fact(
        f"Unknown Chemical ($650): each live fish (not the Golden Seahorse) in the tank you use it on "
        f"is changed on {at_most(100, 25)}. Then its body changes on {at_most(100, 49)}, otherwise its "
        f"fin; the gene moves one step up on {at_most(100, 49)}, otherwise down, but always down at "
        "20 and always up at 0. One dose. It is how you reach odd (rare) genes and new species "
        "without breeding.",
        patched=(
            ("unknown_chemical_three_uses", "one purchase gives 3 doses."),
            ("ds_fish", f"a body or fin at 20 can also step up into the DS genes ({genes_named(range(23, 30))}), with the "
             "same odds; 29 is the new end."),
        ),
    ),
    Fact(
        "Radioactive Growth Hormone: not in the unpatched game.",
        patched=(("ds_store", "Radioactive Growth Hormone ($10,000, 3 doses), on the store's Upgrades "
                  "page: a chemical for slot #3 (any of slots 2-4 with Universal supply slots, where "
                  "each purchase adds 3 doses), used on a tank like Growth Hormone. Each dose reaches "
                  "every live fish in the tank you use it on, any age, fry included (Growth Hormone "
                  "itself stops at 40 and is unchanged). First every pregnant one gives birth at once, "
                  "exactly as at the end of a pregnancy: the same litter (1, +1 with a Magic Fish of "
                  "Fertility, +1 with the Plant of Fertility), the Magic Fish's 16% mutation of the "
                  "father's genes, and no baby where the tank has no room; the babies are born aged 1, "
                  "and the isolation tank never gives birth, as in the game. The babies stay babies, exactly as a natural "
                  "birth makes them (aged 1, their species name hidden until they are adults, as for "
                  "any baby); a later dose grows them up. Then each fish that was in the tank before the "
                  "births: a fish under 20 becomes 20 (an adult) at once, "
                  "older fish keep their age, and every one gets health 100 and is cured of ick or "
                  "fungus (each cure counts under Fish Cured). On every difficulty, Hard included, only "
                  "one step's health, sickness and food checks run at the next update (as Growth "
                  "Hormone does on Easy and Medium), so the skipped steps never make the fish ill or "
                  "hungry. Dead fish, the other tanks and the store animals (Golden Seahorse included, "
                  "in their own animal records, never fish slots) get nothing. "
                  + RADIOACTIVE_PRICE),
                 ("free_upgrades", "the Radioactive Growth Hormone costs $0."),),
    ),
    Fact(
        "Revival Potion: not in the unpatched game.",
        patched=(("ds_store", "Revival Potion ($10,000, 3 doses), on the store's Upgrades page: a "
                  "chemical for slot #3 like the Radioactive Growth Hormone. Each dose revives every "
                  "dead fish in the tank you use it on, at health 100. In the game a dead fish is only "
                  "a fish at health 0: it stays in the tank, drawn dead on the bottom, until you throw "
                  "it away (nothing removes it), and it no longer ages, eats or gets sick. Revived, it "
                  "keeps its age, food, sickness and pregnancy, and the time it lay dead is not played "
                  "as time away. Every fish slot of the tank is reached (with Bigger tanks too); the "
                  "other tanks and the store animals are not."),
                 ("free_upgrades", "the Revival Potion costs $0."),),
    ),
    Fact(
        "ClonaFish: not in the unpatched game.",
        patched=(("ds_store", "ClonaFish ($2,500, 3 doses), on the store's Upgrades page: a chemical "
                  "for slot #3 like the Radioactive Growth Hormone. Each dose clones every live fish "
                  "in the tank you use it on once, any species, so each dose doubles the tank (3 fish "
                  "become 6, then 12). The fish there before the dose are cloned; this dose's clones "
                  "are cloned by the next dose. The clone is an exact copy, the "
                  "same species, age, health, food, sickness, gender and pregnancy, added through the "
                  "game's own add-fish code into the first free slot. Fish are cloned in slot "
                  "order until the tank is full; the rest get no clone. If not one clone fits, the "
                  "game's \"The tank is full!\" shows. Dead fish, the Golden Seahorse and the store "
                  "animals are never cloned. The dose is used either way. A clone of a fish treated with "
                  "the Radioactive Growth Hormone is treated too: it also sells for its species' highest "
                  "price (see Radioactive Growth Hormone)."),
                 ("free_upgrades", "ClonaFish costs $0."),),
    ),
    Fact(
        "Muta-Fin and Muta-Body: not in the unpatched game.",
        patched=(("ds_store", "Muta-Fin and Muta-Body ($2,500 each, 3 doses), on the store's Upgrades page: "
                  "chemicals for slot #3 like the Radioactive Growth Hormone. Each dose is the Unknown "
                  "Chemical's for one part only. It reaches the same fish: every live fish in the tank you "
                  "use it on (health not 0), any age, babies too, not the Golden Seahorse or the store "
                  f"animals, never the isolation tank or another tank. Each one is changed on {at_most(100, 25)}, "
                  "the Unknown Chemical's own roll; then Muta-Fin always steps its fin and Muta-Body always "
                  f"its body (the Unknown Chemical picks the body on {at_most(100, 49)}, else the fin), one "
                  f"step up on {at_most(100, 49)}, otherwise down, but always down at 20 and always up at 0. "
                  "The other part never changes. So a fish's fin (or body) moves on about 26% a dose, "
                  "about twice the Unknown Chemical's 13% for one particular part. The change is "
                  "immediate, in real time: the fish is redrawn at once and the next fish update comes "
                  "1 real-time second later, as after the Unknown Chemical. A new species is discovered "
                  "as with the Unknown Chemical: by the game, once the fish is an adult (age 20, in age "
                  "steps). The dose is used whether or not any fish changed."),
                 ("ds_fish", "the step is DS Exclusive Fish's, as for the Unknown Chemical: 20 can step up "
                  f"into {gn(23)} and 23 down into {gn(20)}, and {gn(29)} is the end (always down). Without it the DS genes "
                  "are never reached."),
                 ("free_upgrades", "Muta-Fin and Muta-Body cost $0."),),
    ),
    Fact("Common, Unusual and Rare Fish Eggs: see Eggs."),
)

PERMANENT_ITEMS = (
    Fact(
        "Each permanent item is bought once and works game-wide from then on, in all four tanks "
        "(see Which tank counts), whichever tank you were in when you bought it.",
        patched=(("extra_tanks", "and in Tanks 4-6."),),
    ),
    Fact(
        f"Aeration System ($70): each age step, each fish gets {at_most(100, 40)} chance of +1 "
        "health, added before the step's total is taken. If the fish is sick or its food is below 5, "
        "a positive total becomes 0, so it only helps healthy, fed fish. It also adds bubbles and a "
        "sound.",
    ),
    Fact(
        f"Temperature Regulator ($175): a second, separate {at_most(100, 40)} chance of +1 health per "
        "fish per step, with the same rule for sick or hungry fish. With both, a fish gets 0, 1 or 2 "
        "of these points a step.",
    ),
    Fact(
        f"Cleaning Snail ($80): an adult's sickness odds X are halved on {at_most(100, 49)} each step. "
        "Stock, it does nothing once you own the Plant of Curing (the two never stack). It is drawn "
        "in the tank you are looking at; that is only for show.",
        patched=(("snail_curing_stack", "it still halves the odds when you own the Plant of Curing, "
                  "so with both the odds are quartered on the snail roll."),),
    ),
    Fact(
        "Golden Seahorse ($1300): no effect on fish. It brings 2 more customers to the selling "
        "scene and makes each customer 2 points (out of 100, every quarter real-time second) more "
        "likely to walk to the tanks. Both count even after it is gone. It arrives as an adult in "
        "Tank One (Tank Two, then the selling tank, if that is full) and never ages with time, "
        "eats, gets sick or breeds, and overfeeding never hurts it. Growth Hormone still raises "
        "its age number.",
        patched=(
            ("golden_seahorse_repurchase", "it can be bought any number of times, even while one "
             "is in a tank; extra ones add no customers or walk-over points."),
            ("ds_store", f"it also gives healthy, fed fish in its tank {below(100, 82)} chance of +1 "
             "health each step. It lives in its tank's own animal records (5 per tank, not fish "
             "slots), which Growth Hormone never reaches, so its age number stays."),
        ),
    ),
    Fact(
        "The Golden Seahorse's health and food meters (shown while you hold it) start at health "
        "80-94 (80 + Random(15)) and food 50. Nothing in the game lowers "
        "them: its age step is skipped, so it never goes hungry, loses health or dies, and "
        "overfeeding never hurts it. Feeding its tank raises its food by 50, up to 100, as for a fish.",
        patched=(("fix_vanilla_bugs", "it arrives with health 100 and food 100, and a seahorse already "
                  "in a save is filled to 100 and 100 the first time the save is loaded; it then stays "
                  "full."),),
    ),
    Fact(
        "Does the Golden Seahorse have to be in a particular tank? Its stock effects (2 more "
        "customers, 2 walk-over points) do not care: they come from owning it, from any tank, and "
        "stay after it is gone.",
        patched=(("ds_store", f"its DS health bonus does care: it works only in the tank the "
                  f"seahorse is swimming in (Tank One, Tank Two or the selling tank, or Tanks 4-6 "
                  f"with 3 extra tanks; never the isolation tank), and only while it is there. Each age step, every fish in that "
                  f"tank that is not sick, has food above 5 and is alive gets {below(100, 82)} for "
                  "+1 health (capped at 100); the seahorse itself and the other creatures get "
                  "nothing. Two seahorses in one tank (with Buy Multiple Golden Seahorses) roll "
                  "twice, and a Sting Ray in the same tank adds its own roll."),),
    ),
    Fact(
        "A Golden Seahorse in the selling tank is never sold in normal play. The stock sale code "
        "(0x424240, run every real-time second) does not check for it, so it does look at it as a "
        "live adult, but its price lookup lands just past the species table, where both the asking "
        "price and the base price read 0 (in every save checked). 0 is \"2B or more\", which never "
        "sells.",
        subs=(
            "One exception: in a game started with the tutorial, until its \"basics\" tip (tutorial "
            "popup 19) has shown and while you have sold at most 1 fish, any fish priced under $50 is treated as a big bargain. In "
            "that short window a seahorse in the selling tank could sell, for $0.",
        ),
        patched=(("ds_store", "the sale code skips it (and the DS animals) entirely."),),
    ),
    Fact(
        "The two plants do each other's job. The Plant of Incubation ($200, \"increases the "
        f"viability of purchased eggs\") rescues starving fish: a fish at food 2 or less has "
        f"{at_most(100, 20)} chance each step of food +5. The Plant of Nutrition ($350) adds 1 egg to "
        "every egg batch (Common, Unusual, Rare).",
        patched=(("fix_vanilla_bugs", "the effects are swapped back: the Plant of Incubation adds the "
                  "egg (Exotic Fish Eggs too) and the Plant of Nutrition rescues starving fish. Names, "
                  "pictures and prices are unchanged, and plants already owned switch over."),),
    ),
    Fact(
        "Plant of Curing ($650): every adult's sickness odds X are halved, every step, in every tank. "
        "Stock, it makes the Cleaning Snail useless. It does not cure a sick fish.",
        patched=(("snail_curing_stack", "the Cleaning Snail halves the odds again on top of it (half "
                  "the time), so both together quarter them about half the time."),),
    ),
    Fact(
        "Plant of Fertility ($1250): every litter gets one more baby (1-3 with the Magic Fish of "
        "Fertility). It does not change eggs.",
    ),
    Fact(
        "Ornaments (Shell $20, Pagoda $50, Diver $350, Fancy Coral $950, Sunken Antique Column $1500, "
        "Sunken Ship $3500): each one owned brings 1 more customer to the selling scene, whichever "
        "tank it is in: they do not need to be in the selling tank (the customer count reads only "
        "which ornaments you own). That is their only effect. An ornament can never be thrown "
        "away (the trash can ignores them), so once bought it counts for the rest of the game.",
        subs=(
            "A purchase drops it into the tank you are looking at; drag it to place it, or onto the "
            "Tank Two button to move it there (with the Second Tank). Each ornament can be bought "
            "once (6 in all); a tank has room for 6.",
            "Fewer ornaments make the customers' diver \"?\" thought (they want more decor) more "
            "likely: it shows when Random(4) is above the number you own. The thought changes "
            "nothing.",
        ),
        patched=(("multiple_ornaments",
                  "each ornament can be bought again once you own it, at its stock price (Shell $20 to "
                  "Sunken Ship $3500; Free upgrades does not apply, it is not an Upgrades item), into the "
                  "tank you came from: up to 10 extra copies per tank, \"The tank is full!\" after that. "
                  "A copy is decoration only. It is drawn, falls to the gravel, and is picked up, dragged, "
                  "dropped and moved to another tank's button by the game's own ornament code (the Second "
                  "Tank's button still needs the Second Tank), so it looks and moves exactly like the "
                  "original, drawn in front of the originals. The trash can takes a copy after the game's "
                  "\"Delete?\" question; the original still can never be thrown away. The effect stays "
                  "one customer per ornament owned: copies never add one, and trashing copies never takes "
                  "it away. Copies are kept per save slot in \"Fish Tycoon Fix Patcher Data\\Ornaments "
                  "<slot>.dat\"; the save keeps its layout."),
                 ("fix_vanilla_bugs", "an ornament let go on the trash can is thrown away after \"Delete this "
                  "fish?\": its ownership goes too, so it no longer brings a customer and the store sells it "
                  "again."),),
    ),
    Fact(
        "Second Tank ($450): unlocks Tank Two, a second full-size tank (21 fish) with its own fish, "
        "ornaments and magic fish. You can drop fish and ornaments on its button to move them.",
        patched=(("bigger_tanks", "it holds 30 fish, like Tank One and the selling tank."),),
    ),
    Fact(
        "Auto-Feeder: not in the unpatched game.",
        patched=(("ds_store", "Auto-Feeder ($10,000), on the store's Upgrades page, bought once: every age step of "
                  "every live fish in every tank (Tank One, Tank Two, the selling tank and the isolation "
                  "tank; every fish slot, 30 with Bigger tanks; time away and the Time Warp step by step, "
                  "on screen or not) sets its food to 100 (full), right after the step's sickness roll and "
                  "before the step's food drop (so food rests at 99-100). Below 5 food a fish gains no health "
                  "and at 2 or less it starves (food 0, -1 health a step): full, neither happens. Feeding by "
                  "hand gives +50 and, in the unpatched game, costs 2 health when it would pass 100 "
                  "(overfeeding); while the Auto-Feeder is owned the fish is full and a feeding by hand never "
                  "costs health (food stays 100), as the Golden Seahorse is never hurt. Without it, feeding "
                  "is stock. Nothing else in the game treats full food badly: food is read only by the health "
                  "tick, starvation, the clamps, the meter and feeding. The game keeps no water quality or "
                  "pollution; the falling food is only drawn. Dead fish, the Golden Seahorse and the store animals are "
                  "never touched. A purchase feeds every fish at once. Units of Food Given counts only "
                  "food you drop. Click it again on the Upgrades page (once it is selected) and answer Yes "
                  "to unpurchase it: it stops at once, nothing it did is undone, there is no refund and "
                  "buying it again costs the full price. Kept per save slot in \"Fish Tycoon Fix Patcher "
                  "Data\\Auto Upgrades <slot>.dat\"; a new game starts without it."),
                 ("extra_tanks", "Tanks 4-6 too, on screen or not."),
                 ("free_upgrades", "the Auto-Feeder costs $0."),),
    ),
    Fact(
        "Auto-Healer: not in the unpatched game.",
        patched=(("ds_store", "Auto-Healer ($10,000), on the store's Upgrades page, bought once: every age step of "
                  "every live fish in every tank (as the Auto-Feeder), right after the sickness roll, "
                  "clears fungus or ick (each cure counts under Fish Cured, as the medicines count) and "
                  "sets health to 100, and again at the step's end (after the clamps, before the death "
                  "test). So a fish never stays sick: no lost pregnancy, no health loss, no spreading, no "
                  "lost sales. It never revives: a fish at health 0 is dead, and one whose health reaches "
                  "0 within a step is left to die (that can only happen to a fish that was nearly dead "
                  "when it was bought: the purchase heals every live fish at once). The Golden Seahorse "
                  "and the store animals are never touched. Unpurchase as the Auto-Feeder. Kept in the "
                  "same \"Auto Upgrades <slot>.dat\"."),
                 ("extra_tanks", "Tanks 4-6 too, on screen or not."),
                 ("free_upgrades", "the Auto-Healer costs $0."),),
    ),
)

RESEARCH = (
    Fact(
        "Each research line starts at level 1 and can be bought twice: Fish Food $200 then $650, "
        "Fish Environment $500 then $1750, Advertising $350 then $1500.",
    ),
    Fact(
        "A research gains 2 points for every age step's worth of real time and finishes at 100. "
        "It starts at 1 with one step already counted, so it takes about 49 steps: about 4 h 5 min, "
        "8 h 10 min or 12 h 15 min of real time at 2x speed, Normal and 1/2 speed. Its timer is never capped, so "
        "time away counts in full; Stop Time throws the time away.",
    ),
    Fact(
        "Fish Food research: its level (state + 0x244) starts at 1; the first purchase ($200) raises "
        "it to 2 and the second ($650) to 3, each after the research finishes. The level does three "
        "things, and nothing else:",
        subs=(
            "Food lasts longer. Each age step a fish loses 1 food: at level 1 always, at level 2 on "
            f"{at_most(100, 60)}, at level 3 on {at_most(100, 30)}. So one feeding (+50) lasts about 50 "
            "steps at level 1, about 82 at level 2 and about 161 at level 3, and a full fish (100) "
            "takes about 98, 160 or 316 steps to start starving (food 2 or less).",
            "Adults get sick less often: the sickness roll's base X (out of 10000 per step) is, at "
            "levels 1 / 2 / 3, common bodies 10 / 5 / 1, half-rare 20 / 10 / 3, rare 30 / 20 / 5 "
            "(see Sickness for what else changes X).",
            "The food looks different: flakes at level 1, pellets at level 2, live food at level 3. "
            "Feeding still gives every fish +50 food, capped at 100, at every level.",
            "It does not change health, breeding, prices or customers.",
        ),
    ),
    Fact(
        "Fish Environment research ($500 then $1750): changes only the part of each step's health "
        "change that comes from the fish's rarest gene (its body or fin, whichever is rarer):",
        subs=(
            "Common genes: +1 / +3 / +5 health per step at levels 1 / 2 / 3.",
            "Half-rare genes: -1 / +1 / +3.",
            "Rare (odd) genes: -19 / -6 / 0. So at level 1 a rare fish loses 19 health a step "
            "(dies in about 6 steps without help); level 3 makes rare fish safe.",
            "It does not change sickness, food, breeding, prices or customers.",
        ),
        patched=(("ds_fish", "every fish with a DS body or a DS fin counts as rare here: -19 / -6 / 0, "
                  "so DS fish need level 3."),),
    ),
    Fact(
        "Advertising research ($350 then $1500): three effects, all in the selling scene:",
        subs=(
            "More customers: the crowd counted when you open the selling scene includes 2 x level x "
            "(adults in the selling tank / 3, rounded down, + Random(2) + 2).",
            "Customers walk to the tanks more often: +2 points per level on the quarter real-time second "
            "Random(100) roll (see Selling and customers).",
            "On finishing level 2 every species' base price rises by a tenth, on level 3 by a "
            "seventh; your asking prices stay, so they become better bargains (higher sale odds).",
            "The shop's posters change at levels 2 and 3; that is only for show.",
        ),
    ),
)

TOTALS = (
    Fact(
        "Health per age step for one fish that is not sick and has food 5 or more (above 5 for the "
        "DS creatures), with Fish Environment level 3, the Aeration System and the Temperature "
        "Regulator, on Medium:",
        subs=(
            f"Environment level 3: common genes +5, half-rare +3, rare 0. Aeration System and "
            f"Temperature Regulator: {at_most(100, 40)} each for +1, so +0.82 on average.",
            "A live adult Orange Snooper (Magic Fish of Health) in the same tank: +1 more.",
            f"With DS Store Items, each Golden Seahorse and each Sting Ray swimming in the same "
            f"tank: {below(100, 82)} for +1 more, so +0.82 on average each.",
            "Averages with the Snooper: common +6.8, half-rare +4.8, rare +1.8 a step; add +0.82 "
            "for each seahorse or Sting Ray. Health never goes above 100. On Easy add "
            f"{at_most(100, 30)} for +1.",
            "A sick fish gets none of the plus side and loses 1; a fish with food below 5 gets none "
            "of it either.",
        ),
    ),
    Fact(
        "Food per age step with Fish Food level 3: -1 on " + at_most(100, 30) + " (-0.31 on "
        "average). With DS Store Items, each Puffer Fish in the tank gives a healthy, fed fish +1 "
        f"and {below(100, 60)} for +1 more (+1.60 on average), so with one Puffer food goes up by "
        "about 1.29 a step instead of down (capped at 100). A starving fish (food 2 or less) with "
        "the starvation plant owned gets " + at_most(100, 20) + " for +5 food, and with a "
        "Speckled Leaffish (Magic Fish of Sustenance) in the tank it never loses health to "
        "starvation.",
    ),
    Fact(
        "Sickness with Fish Food level 3 and the Plant of Curing: the base odds out of 10000 per "
        "step are common 1, half-rare 3, rare 5, halved by the Plant of Curing (stock, the Cleaning Snail "
        "adds nothing on top; with the \"Snail and Plant of Curing stack\" setting, on by default, it "
        "halves it again half the time). The halving is before the +6 per other sick fish and the +15 "
        "for age above 600, so those are never halved. Medicines cure as usual; the Crimson Comet only cures with its "
        "patch.",
    ),
    Fact(
        "Death: a fish whose health reaches 0 dies, unless (with DS Store Items) a Moray Eel is in "
        f"the tank: then it survives at health 10 on {below(10, 1)}.",
    ),
    Fact(
        "Breeding with everything: a litter is 3 babies (1, +1 Plant of Fertility, +1 Magic Fish "
        "of Fertility in the mother's tank); eggs hatch 4 or 5 (+1 from the egg plant), 5 or 6 on "
        "Easy.",
    ),
    Fact(
        "Customers with everything: 4 + 6 ornaments + 2 for the Golden Seahorse + 6 x (adults in "
        "the selling tank / 3, rounded down, + 2 or 3) with Advertising level 3, and each customer "
        "walks to the tanks on Random(100) < 7 + 2 x 3 + 2 = up to 15 (15.01%) with all seven magic "
        "fish found. None of this depends on which tank the ornaments, seahorse or magic fish are "
        "in.",
    ),
)

SELLING = (
    Fact(
        "Customers: 4 + 1 per ornament owned + 2 for the Golden Seahorse + 2 x Advertising level x "
        "(adults in the selling tank / 3, rounded down, + Random(2) + 2). Counted once each time you "
        "open the selling scene; they keep coming and going until you leave.",
        patched=(("bigger_tanks", "the adults counted here stop at 21, the most a stock selling tank "
                  "holds, so 30 adults bring the same crowd as 21 and no fish's odds go past the stock "
                  "game's best."),),
    ),
    Fact(
        "Selling only happens while the selling scene is open. Once every real-time second, the "
        "adults in the selling tank are tried in slot order; the first that sells ends that second. "
        "After a sale there is no other for 5 real-time seconds.",
        patched=(("bigger_tanks", "the selling tank holds 30, and every adult in it (slots 1-30) is "
                  "tried each second with the same odds as in the stock game; still at most one sale a "
                  "second."),
                 ("extra_tanks", "each of Tanks 4-6 with its For sale button On is tried after the Sale "
                  "Tank, in order, with the same odds; still at most one sale a second (see 3 extra "
                  "tanks)."),),
    ),
    Fact(
        "Each fish rolls Random(900) <= T, with K = (N + 2) / 2 rounded down and N the customers "
        "browsing or at the tank. P is your asking price, B the species' base price:",
        subs=(
            "P below B by at least half of B (rounded down): T = 30K. With no customers browsing, "
            f"{at_most(900, 30)}.",
            f"P below B by less than half: T = 10K ({at_most(900, 10)} with none browsing).",
            f"P from B to 1.5B: T = 4K ({at_most(900, 4)} with none browsing).",
            f"P above 1.5B, or the fish is sick: T = K ({at_most(900, 1)} with none browsing).",
            "P of 2B or more: never sells.",
            f"A sick fish also needs {at_most(100, 20)} on top.",
            "So more browsing customers raise every chance, and fish sell even with no one at the "
            "tank.",
        ),
    ),
    Fact("You are paid your asking price P, whatever it is, even 0.",
         patched=(("ds_store", "a fish treated with the Radioactive Growth Hormone is paid its species' "
                   "highest selling price, 2B - 1 with B after both Advertising levels, instead of P (never "
                   "less than P), from the Sale Tank and from Tanks 4-6 alike; its chance to sell each "
                   "real-time second is still P's, as above. " + RADIOACTIVE_PRICE),
                  ("slider_fish_sale_prices", "the money (and Money Earned) is the price paid, P or the treated "
                   "price, times the slider, rounded down, never above $2,147,483,647 (0x424044, 0x42406D); "
                   "the asking price and so the sale odds are unchanged."),)),
    Fact(
        "Every quarter real-time second (0.26 s in practice), each customer standing inside first "
        f"leaves on {below(100, 3)}; otherwise it walks over to the tanks on Random(100) < k, with "
        "k = magic species discovered + 2 x (Advertising level + Golden Seahorse). Example: "
        f"Advertising level 1 and nothing else, {below(100, 2)} for that second roll.",
    ),
    Fact(
        "Thought bubbles are only hints and change nothing: a frowning \"$!\" means a fish is "
        "overpriced (2B or more, or on Random(100) < 50 (50.05%) above 1.5B), a smiling \"$\" a bargain, a stinky "
        "fish a sick or dead one, a diver with \"?\" that customers want more ornaments, and a fish "
        "with \"?\" that 3 random looks at the selling tank found no adult (or only adults "
        "priced from B to 1.5B).",
    ),
)

PRICES = (
    Fact(
        "There are 441 species: 21 bodies x 21 fins (genes 0-20), one entry each in the species "
        "table (21 rows of 31 entries). The game's own count of species discovered, \"You have "
        "discovered %d species!\" (0x419240), walks exactly those 21 x 21 entries (0x41924B: 21 "
        "rows; 0x419253: 7 x 3 entries a row) and counts the ones with a price, so it tops out at "
        "441; no screen shows a total, and the tip \"Did you know there are over 400 species of "
        "fish?\" is the only other figure.",
        patched=(("ds_fish", f"784 species: 28 bodies x 28 fins (the DS version's 7 bodies and 7 fins, genes "
                  f"{genes_named(range(23, 30))}), 343 more. The count of species discovered (0x419240) is replaced by one that "
                  "also counts the 343 DS entries, so it tops out at 784."),),
    ),
    Fact(
        "Each species has a base price B from 4 to 190 (its fin's part plus its body's part, with "
        "13 fixed exceptions such as the Golden Guppy at 190).",
        patched=(("ds_fish", "DS species use the DS game's body and fin values, +10 for a matching "
                  "DS pair."),),
    ),
    Fact(
        "When a species is first discovered (a live adult in any tank), its asking price is set to "
        "B plus or minus Random(n), minus on "
        f"{at_most(100, 49)}, with n = B/10 on Easy, B/5 on Medium, B/2 on Hard.",
    ),
    Fact(
        "After that the asking price never changes by itself: only the species screen's arrows "
        "and keypad (0 to 9999) change it, and only Advertising changes B.",
        patched=(("optimize_prices", "an \"Optimize Prices\" button on the Species Chart's bottom bar, left "
                  "of Done, and the same button on the Fish Store screen (opened with Sell Fish), on its bottom "
                  "bar left of Done (544-693 x 547-596), asks Yes/No and then sets every discovered species' asking price to the Breeding "
                  "Guide's best price per day: the price P from 1 to 2B - 1 with the most money per real "
                  "day, the average over the two crowds 4 + ornaments owned + 2 for the Golden Seahorse + "
                  "2 x Advertising level x (a full selling tank / 3 + 2 or 3), each customer counted as "
                  "browsing, a full selling tank of 21 adults rolled once a real-time "
                  "second and 5 seconds without a roll after a sale; the lowest such P on a tie. It writes only "
                  "the asking price of discovered species (the DS species too with DS Exclusive Fish) and "
                  "says how many it set."),),
    ),
    Fact(
        "The highest asking price that sells is 2B - 1. The sale roll (0x424240) compares P only with "
        "the species' own B (P of 2B or more never sells, 0x4243DC-0x4243EA), so nothing else in a save "
        "moves this limit: ornaments, the Golden Seahorse, Advertising's customers and the magic fish "
        "found change only the odds (K), and a sick fish has the same limit. Advertising's research "
        "raises B itself (+ B/10 at level 2, then + B/7 at level 3), and the limit with it. Above 1.5B "
        f"the roll is the lowest, T = K ({at_most(900, 1)} with none browsing), so fish at the limit sell "
        "much more slowly than at the best price per day. The one exception is the tutorial's short "
        "window (see Permanent store items, the Golden Seahorse), where any price under $50 sells as a "
        "big bargain.",
        patched=(("optimize_prices", "a \"Max Prices\" button, left of Optimize Prices on the Species Chart's "
                  "bottom bar (x 400-519, y 546-598) and on the Fish Store screen's bottom bar (x 420-539, "
                  "y 547-596, between \"Your cash\" and Optimize Prices), asks Yes/No (\"Set every discovered "
                  "species to its highest selling price? Fish at this price sell much more slowly.\") and then "
                  "sets every discovered species' asking price to 2B - 1, B read from the species when you "
                  "click (so with Advertising's rises). Ornaments, the Golden Seahorse and the Advertising "
                  "level are not read: they never raise the limit. It writes only the asking price of "
                  "discovered species (the DS species too with DS Exclusive Fish) and says how many it set."),),
    ),
)

NEW_GAME = (
    Fact(
        "A new game starts with $300, food, 1 dose of Growth Hormone and the starter eggs in "
        "slot #4. Difficulty carries over from the options.",
    ),
    Fact(
        "Starter eggs: 7 babies if Tank One, Tank Two and the selling tank are all empty (the "
        "isolation tank is not checked), otherwise 3, all at age 4. The "
        "first is always a Greenfin Spotanus (body 20, fin 16), the Magic Fish of Fertility: the "
        "code adds it with fixed genes and throws its Random(5) away (0x41FD7C).",
        subs=(
            "The other babies: the second has body and fin each Random(5) x 4 (0-16); the third body "
            "Random(5) x 4 + 4 (4-20) and fin 0; the fourth body Random(5) x 4 and fin 20; the fifth "
            "to seventh body and fin each Random(6) x 4 (0-20), where a roll of Greenfin Spotanus "
            "becomes a Spined Spotanus (fin 12), so there is never a second one.",
            "So a new game always gets one, but you can still end up without it: buying other eggs "
            "before hatching the starter eggs replaces them (\"Replace eggs in slot #4?\"), a full "
            "tank silently loses the baby, and the magic fish only counts (and is announced) once it "
            "is an adult, so a Spotanus that starves, is sold or is trashed while young is never "
            "found.",
        ),
    ),
    Fact(
        "Answering Yes to \"Would you like HELP the first time?\" turns on the tutorial, sets 2x "
        "speed and adds 4 teen fish at age 19. No sets Normal speed and adds none.",
    ),
)

GOALS = (
    Fact(
        "The only goal is finding all seven magic fish. The seventh one's message is followed by "
        "the win screen (\"You have discovered the 7 Magic Fish of Isola! The lagoon and the "
        "ecosystem are saved...\"); a click or key goes back to the tank. It gives no money or "
        "reward, the game goes on, and it shows once per game. No tutorial popup or research "
        "popup gives money or items.",
    ),
    Fact(
        "Trophy Case (the strip at the top of the tank screen): the seven magic fish, each drawn "
        "with its name once found, or a \"?\" and \"#k/7\" until then. Clicking a found one "
        "shows its title (\"The Magic Fish of Fertility\" ...) for 2-3 real-time seconds; nothing "
        "else. Stats opens the Statistics screen.",
    ),
    Fact(
        "Statistics: Real Hours Played (real time since the game began), Units of Food Given, Fish "
        "Trashed, Fish Cured, Fish Sold, Average Price per Fish, Money Earned, Money Spent, Species "
        "Discovered and Magic Fish Found. None changes the game. Species discovery (a live adult of "
        "any species) only sets its asking price and counts here and on the shop poster.",
    ),
    Fact(
        "Not reachable (dead code): a second win popup text (\"Congratulations! You discovered the "
        "7 Magic Fish of Isola! The island is restored!...\") and a \"tank full\" popup are never "
        "queued.",
    ),
    Fact("The autosave runs every 30 real-time minutes, in any screen (not while a message box is "
         "open)."),
)

DS_ANIMALS = (
    Fact(
        "The Puffer Fish, Sting Ray and Moray Eel ($1250 each) are tank companions built like the "
        "Golden Seahorse: they never age, eat, get sick, breed or get sold, and customers ignore "
        "them. Their effects count only in the tank they are in. \"Healthy, fed\" means not sick "
        "and food above 5.",
        patched=(("ds_store", "the effects below apply."),
                 ("free_upgrades", "they cost $0 (still one of each in your tanks, unless Buy Multiple "
                  "Golden Seahorses is on)."),),
    ),
    Fact(f"Sting Ray: healthy, fed fish in its tank get {below(100, 82)} chance of +1 health each "
         "step."),
    Fact(
        "Puffer Fish: healthy, fed fish in its tank get +1 food each step, and "
        f"{below(100, 60)} chance of +1 more. With no Fish Food research this outpaces the step's "
        "-1.",
    ),
    Fact(
        f"Moray Eel: a fish in its tank that would die survives at health 10 on {below(10, 1)}. "
        "It counts while it swims and while it is in its rock.",
    ),
    Fact(f"Two Sting Rays or Puffer Fish in a tank each roll separately; extra Moray Eels add "
         f"nothing (one {below(10, 1)} roll per dying fish)."),
    Fact(
        "Their health and food meters work like the Golden Seahorse's: nothing in the game lowers "
        "them, and feeding their tank raises their food. A Moray Eel in its rock keeps its meters "
        "in the rock.",
        patched=(("ds_store", "they arrive with health 100 and food 100, and every Puffer Fish, Sting "
                  "Ray and Moray Eel already in a save (an eel in its rock too) is filled to 100 and 100 "
                  "the first time the save is loaded; they then stay full."),),
    ),
    Fact(
        "Where they live: each of Tank One, Tank Two and the selling tank has 5 animal places of its "
        "own (the Golden Seahorse uses them too), so animals never take a fish's place. They are kept "
        "beside the save, in \"Fish Tycoon Fix Patcher Data\\Tank Animals <slot>.dat\", written each "
        "time the game saves that slot. A save from an earlier build kept them in the tank's last fish "
        "places (26-30); the first time it loads they move to their own places, and those fish "
        "places are cleared only once the file is written. Their effects reach every fish in their "
        "tank, all 30 with Bigger tanks. With 3 extra tanks, Tanks 4-6 have 5 animal places each "
        "too; animals there move with their tank and are kept in its file (see 3 extra tanks). With "
        "Buy Multiple Golden Seahorses off, an animal can be bought only while none of its kind is in "
        "any tank, Tanks 4-6 included.",
    ),
)

SUPPLY_SLOTS = (
    Fact(
        "Supply slots: 4 in the stock game (slot #1 the fish food, #2 medicine, #3 chemicals, #4 eggs: "
        "records of 0x1C bytes at 0x2B8 + slot x 0x1C in the game's state). With this setting, 11: "
        "page 1 the stock 4, page 2 four more, page 3 three more (its fourth frame greyed). The two "
        "small arrows right of slot #4 turn the page (page 3 then page 1 again), and carrying an item "
        "over an arrow turns it once each time it comes onto it.",
        label="E",
    ),
    Fact(
        "How to get them: on the Supplies store's Upgrades screen (DS Store Items), Extra Supply Slots, "
        "$10,000 ($0 with Free upgrades), one purchase for all seven, then \"You already own this!\". "
        "Until then the arrows are grey and a click says \"You don't own the extra supply slots yet!\" "
        "just under the top bar. A new game has not bought them and empties them.",
        label="E",
    ),
    Fact(
        "An extra slot is a stock slot: picked up, its item takes the place of the stock slot it is used "
        "from (#2 medicine, #3 chemicals, #4 eggs; the stock slot's own item waits and comes back), so "
        "the game's own code uses it on the tank with the same doses, hatches, effects and trash as from "
        "slots 2-4 -- the patcher's Radioactive Growth Hormone, Revival Potion, ClonaFish and Exotic Fish "
        "Eggs included.",
        label="E",
    ),
    Fact(
        "Buying: the item goes where the stock store puts it, and when that slot is full (Universal "
        "supply slots: when no slot 2-4 has the same item or is free), to the extra slot it should go "
        "to: with Universal supply slots a stack of the same item first, else the first free slot; "
        "without it the first free extra slot, one purchase each (3 doses, the Unknown Chemical 1, eggs "
        "one batch). With all 11 full the store asks its own \"Replace ...?\" questions.",
        label="E",
    ),
    Fact(
        "Moving supplies: drop a held supply on any slot of the page shown. An empty slot takes it; the "
        "same item stacks (the counts add) with Universal supply slots; another item changes places. "
        "Without Universal supply slots slots #2-#4 keep their own kind, so a move that would put an "
        "item in another kind's slot is refused with the stock hint and nothing moves. The fish food "
        "never leaves slot #1 and nothing can be dropped on it.",
        label="E",
    ),
    Fact(
        "The page shown is written under the arrows, \"1/3\" to \"3/3\", once the slots are bought. "
        "The Supplies store shows the stock four only.",
        label="E",
    ),
)

EXTRA_TANKS = (
    Fact(
        "Tank 4, Tank 5 and Tank 6 are full tanks like Tank 1 and Tank 2. The game itself "
        "has room for four tanks only (Tank 1, Tank 2, the Sale Tank and the isolation tank, each a "
        "0x51EC-byte block of the game's state at 0x390 + tank x 0x51EC, the species table straight after), "
        "so the patcher keeps three more blocks of the same layout and runs the game's own code on them.",
        label="E",
    ),
    Fact(
        "How to get them: on the Supplies store's Upgrades screen (DS Store Items), the Extra Tank "
        "item, $10,000 each ($0 with Free upgrades), bought one after the other: Tank 4, then Tank 5, "
        "then Tank 6. Until then a tank's button is greyed out, a click or a drop on it says \"You don't "
        "own this tank yet!\" just under the top bar (and the fish swims back). A new game owns none. "
        "Tank 4 looks like Tank 1, Tank 5 like Tank 2 and Tank 6 like the Sale Tank without "
        "its For Sale sign (the game's own background and decorations, 0x41D140 and 0x41D340).",
        label="E",
    ),
    Fact(
        "How to reach them: either of the two small arrows left of the Tank 1 button switches the three "
        "tank buttons to Tank 4, Tank 5 and Tank 6, and back. Click a button to look at that tank. "
        "Drag a fish, animal or ornament onto a button to move it there; carried over either arrow, the "
        "buttons switch to the other three tanks (once each time it comes onto an arrow), so it can be "
        "dropped on any of the six, and let go on an arrow itself it stays where it was: into the first "
        "free place, up to the tank's size (21 fish, 30 with "
        "Bigger tanks; six ornaments), by the game's own code, and \"The tank is full!\" when there "
        "is none, as on the stock buttons.",
        label="E",
    ),
    Fact(
        "Moving things between tanks: fish of any age, sick or not (a pregnant fish keeps her pregnancy), "
        "the Golden Seahorse, the DS store animals, ornaments, the Moray Eel's rock (the eel goes with it "
        "when it is home) and Multiple ornaments' copies move by dropping them on a tank's button, carrying "
        "them over an arrow to reach the other page of buttons. The game's own move code places "
        "them: fish by AddFish, the store animals into the tank's own 5 animal places, ornaments by the ornament "
        "placement, six per tank.",
        label="E",
        subs=(
            "A full tank: \"The tank is full!\", and it goes back; Tank 2 not bought: \"You don't "
            "own a second tank yet!\" (both as the stock buttons).",
            "Not moved this way: food, medicines, chemicals and eggs held on the cursor are used in the "
            "tank on screen, and switching tanks puts them back (the stock switch, 0x421940). Eggs "
            "hatch in the tank on screen. The isolation tank has no button: drop a fish on it as "
            "usual. Store purchases go to the tank on screen (the stock Golden Seahorse to Tank 1 "
            "first).",
            "The trash can works on Tanks 4-6 as on any tank: fish, the store animals, Multiple "
            "ornaments' copies and DS Store Items' eggs and chemicals go in it (see Consumables); the "
            "Moray Eel and its rock go together even when one is in Tanks 4-6 and the other is not.",
        ),
    ),
    Fact(
        "The tank you look at is put in Tank 1's place while you look at it (Tank 1 waits in the "
        "patcher), so everything you use acts on it exactly as on a stock tank: food (the isolation fish "
        "fed too), the Ick and Fungal Treatments, Vitamins, Growth Hormone, the Unknown Chemical, eggs, "
        "ornaments and the trash.",
        label="E",
    ),
    Fact(
        "How they tick: each fish update, the game's own update runs once more with the three blocks the "
        "patcher holds in the places of Tank 1, Tank 2 and the Sale Tank and an empty isolation tank. "
        "Every fish keeps its own clock, so an extra tank's fish age, eat, heal, get sick, breed, give "
        "birth and die exactly as in a stock tank, also after time away (the same 72-hour cap). Magic "
        "fish, the Wasp Grouper and DS store animals count only in their own tank; research, the plants "
        "and owned items count everywhere, as in every tank. Research gains nothing from the second run.",
        label="E",
    ),
    Fact(
        "Selling: each of Tank 4, 5 and 6 has a \"For sale: Off/On\" button under its name "
        "(Off in a new game and when bought). On, it shows the Sale Tank's \"For Sale!\" sign (the "
        "game's own forsale.png and its shadow, at the Sale Tank's places) and its fish are for sale "
        "together with the Sale Tank's. The game's own sale code does all of it:",
        label="E",
        subs=(
            "Once a real-time second the game's sale roll (0x424240) runs over the Sale Tank, then over each "
            "tank with For sale On (Tanks 4-6, in order), each lent the Sale Tank's place, until a fish sells: "
            "every adult gets the game's own roll, with the same price rules and odds, and still at most one "
            "sale a second, then the 5-second pause. The fish is sold out of the tank it is really in.",
            "When the sale scene opens, its fish pictures and the \"Fish for sale\" number count every "
            "selling tank. The crowd counts every selling tank's adults, but never more than one full tank's "
            "(the tank size), so it never passes the stock maximum.",
            "A customer's thought looks at one of the selling tanks, picked by the game's Random.",
            "A fish treated with the Radioactive Growth Hormone (DS Store Items) sold from Tanks 4-6 is paid "
            "its species' highest selling price, exactly as from the Sale Tank: the mark moves with the "
            "tank's block (see Radioactive Growth Hormone).",
            "With every toggle Off the sale is the stock sale, call for call.",
        ),
    ),
    Fact(
        "Every tank screen shows its name under the top bar: Tank 1, Tank 2, Tank 3 (the Sale Tank), "
        "Tank 4, Tank 5, Tank 6 (Becken 1-6 in the German game).",
        label="E",
    ),
    Fact(
        "Game-wide effects work in Tanks 4-6 exactly as in the stock tanks, because they are read from "
        "the game's state by the game's own code, whatever tank is updated or sold from:",
        label="E",
        subs=(
            "research (Fish Food 0x244, Environment 0x258, Advertising 0x26C), read by the fish update, the "
            "health and sickness ticks (0x41DF50, 0x41E120) and the sale;",
            "owned items: the Aeration System, Temperature Regulator, Cleaning Snail and the four plants "
            "(0x118, 0x12C, 0x140, 0x168, 0x17C, 0x190, 0x1A4);",
            "ornaments owned and the Golden Seahorse's game-wide part: the customer count (0x423EF6-0x423F23);",
            "the magic fish found (their customer bonus) and the species prices, read by the sale;",
            "difficulty.",
        ),
    ),
    Fact(
        "Effects that are per tank in the stock game stay per tank: a live adult magic fish, the Wasp "
        "Grouper, a DS store animal and sick fish spreading sickness count only in their own tank, Tank 4-6 "
        "included (0x41DE90 and the sickness count read the tank being updated).",
        label="E",
    ),
    Fact(
        "Saved per save slot in \"Fish Tycoon Fix Patcher Data\\Extra Tanks <slot>.dat\" beside the "
        "saves, written whenever the game saves (on quitting and the 30-minute autosave), after the "
        "save itself; the save file keeps its stock layout, with Tank 1 in its place. The file holds "
        "each extra tank's block, then its 5 store-animal records (version 4), how many tanks are bought "
        "and the For sale buttons; a version-3 file kept the animals in fish records 26-30, and they are "
        "moved to the animal records when it loads. A missing file "
        "means empty extra tanks; a damaged one is set aside, never deleted, and a new game empties them.",
        label="E",
    ),
    Fact(
        "The starter eggs count a fish in an extra tank as a fish in a tank (3 eggs, not 7). The stock "
        "Golden Seahorse still goes to Tank 1 first (with DS Store Items, to the tank you came from).",
        label="E",
    ),
    Fact(
        "Not the same as a stock tank: the tutorial's sick-fish step can pick an extra tank's "
        "fish while you look at it; with more than one tank selling, the sale roll goes through the "
        "tanks in order (the Sale Tank first), as the stock roll goes through one tank's fish in order.",
    ),
)

MUSIC = (
    Fact(
        "Everything the game plays is a file in its Sounds folder, played through the FMOD sound "
        "library: one music file (Tanked.xm) and 21 sound effects. None of it changes the game: fish, "
        "health, growth, breeding, customers, sales, money, research and the magic fish never read a "
        "sound. The only things the sound code reads or writes are the Sounds option, an unsaved "
        "timer for the random tank sound and \"is it still playing?\" checks that only decide "
        "whether to start another sound (0x423E4B, 0x416453). All of it is cosmetic only.",
    ),
    Fact(
        "The music: Tanked.xm is the game's only music. It plays once, at half volume, when the "
        "\"Would you like HELP the first time?\" screen opens (0x41C1F0, started at 0x41C241), and "
        "only if Sounds is Enabled. It does not loop, and nothing stops it when you answer, so it "
        "keeps playing over the tank until it ends (or you set Sounds to Disabled, or quit). That "
        "screen opens when you press Play on a game whose help question has not been answered yet "
        "(a new game); a game that has answered goes straight to the tank (0x41CC04), so you hear "
        "the music once per game, not at every start. No other code starts it.",
    ),
    Fact(
        "Tanked.xm plays for about 3 minutes 20 real-time seconds, worked out from the file's own tempo and "
        "pattern changes (an estimate; the file is a tracker module of 56 patterns that plays once).",
        label="U",
    ),
    Fact(
        "The sound that comes by itself while you play is not the music file. It is one of three "
        "long sound effects, clip1.wav (15.1 seconds), clip3.wav (11.4 seconds) or clip5.wav (24.6 "
        "seconds), played once at 30% volume, never looped (0x42211E-0x422168). The tank screen "
        "checks every frame:",
        subs=(
            "It is due at a stored time (real-time seconds, not saved). The check runs when the "
            "clock is later than that time (0x422105), so the real gap is 211 real-time seconds.",
            "If the check is less than 180 real-time seconds late (so 1 to 179 seconds after the due "
            "time, 0x422118) and Stop Time is not on (speed 9999, 0x422107), one clip plays: "
            f"clip1.wav {each(3, 0)}, clip3.wav {each(3, 1)}, clip5.wav {each(3, 2)} "
            "(Random(3), 0x42211E).",
            "Either way the next due time is now + 210 real-time seconds (0x422171-0x422177). Under "
            "Stop Time nothing plays but the time keeps being moved on.",
            "It only runs on the tank screen. If you were anywhere else (the store, the selling "
            "scene, the species screen, the menu) for 180 real-time seconds or more past the due "
            "time, that clip is skipped and the next is 210 real-time seconds after you come back.",
            "The first one: 630 real-time seconds after the help screen opened (0x41C24F), so 631 to "
            "809 real-time seconds on the tank. A saved game that skips the help screen starts with "
            "a due time of 0, which is more than 180 seconds late: nothing plays at once, and the "
            "first clip is 210 real-time seconds after you first open the tank (0x41AFEE).",
            "Nothing checks whether Tanked.xm is playing, so a clip can play over it. A closed game "
            "forgets the timer; every launch starts it again.",
        ),
    ),
    Fact(
        "The selling scene has a background sound too: fishstorefullfx.wav (13.7 real-time seconds long) loops at "
        "30% volume the whole time the scene is open. It starts when you enter (0x423E00 with arg "
        "true), unless Tanked.xm is still playing or it is already playing (0x423E4B-0x423E78), "
        "and stops when you leave (0x423FFF).",
    ),
    Fact(
        "At launch the splash screen plays ldwintro1.wav (5.7 real-time seconds long) once, at full volume "
        "(0x426033). The saved Sounds option is applied first (0x4185B7-0x4185D2), so Disabled "
        "silences it.",
    ),
    Fact(
        "Options has one sound setting, Sounds: Enabled or Disabled (Enabled is the default for a "
        "new game, 0x418AF0). It controls the music and every sound effect together; there is no "
        "volume control and no separate music setting. OK applies it at once (0x422F41-0x422F72): "
        "Disabled stops every sound and song playing right now and every later one is refused "
        "(0x40AE40, 0x40B220, 0x40AD69, 0x40B37F); Enabled starts nothing by itself. Cancel changes "
        "nothing. The setting is part of the save (the game state's byte +0x10, inside the block "
        "the save writes, 0x419161) and is applied when the game loads (0x4185B7).",
    ),
    Fact(
        "While the game window is not the active window (another program in front, or minimised), "
        "all sound is muted: the master sound volume and every playing track go to 0 and come back "
        "when you return (0x418490, 0x40B310, 0x40B460). The sounds keep playing silently and the "
        "random sound's timer keeps running; a change of mouse focus alone does not count (0x403E0A).",
    ),
)

HIDDEN = (
    Fact(
        "Hidden typed cheats on the tank screen (lowercase letters only; Shift or Caps Lock stops "
        "them). They work in every game, with no setting or debug mode, while the tank screen is "
        "up and the screensaver is off (handler 0x41ED10):",
        subs=(
            "c: +$1000 cash per press, no limit. The patcher setting \"Disable Press C for Cash Cheat\" (on by default) turns this off.",
            "u: marks this copy as the full (registered) version for the session, which unlocks "
            "the store's full-version-only items. Whether it lasts after a restart was not "
            "checked.",
            "w: shows the game-win screen within a fraction of a real-time second. It changes "
            "nothing: no magic fish is found or saved, and any click or key goes back to the "
            "tank.",
        ),
    ),
    Fact(
        "Add Money: not in the unpatched game. Money is a signed 32-bit number (state+0x38C), "
        "so it cannot go past $2,147,483,647; the stock sale (0x424074) and the c cheat add to it "
        "with no check.",
        patched=(("add_money", "a pile of gold coins on the Supplies store's Upgrades page, next to the "
                  "Time Warp clock: $950 ($0 with Free upgrades), the game's purchase question, then "
                  "+$1,000, any number of times. It stops at $2,147,483,647 and never wraps."),),
    ),
    Fact(
        "Cheats: the unpatched game's own are the hidden keys above. Every store price is in the "
        "state's item table (+0x74 + item x 20; research at +0x240, +0x254 and +0x268), read by the "
        "store panel (0x4274AD), the Buy click's money test (0x428118) and the purchases (0x427540, "
        "0x427600, 0x427B30, and the Golden Seahorse refund at 0x427EA2).",
        patched=(("everything_free", "Everything is Free (a cheat; Select All Patches and Owner's Defaults leave it off): each of those "
                  "reads gives $0, so every store item and research costs $0, shows $0 and is never refused "
                  "for money, and the Upgrades page's items (Add Money then $0 for +$1,000) are free as with "
                  "Free upgrades. One of each, items already owned, room in a slot and the research levels "
                  "stay. The table the save holds is never changed."),
                 ("slider_fish_store_prices", "the instruction that uses each of those reads (0x4274B1, 0x42811C, "
                  "0x427557, 0x427564, 0x427B87, 0x427B94, 0x427EA6, 0x427EB3 and the research levels' 0x427654 to "
                  "0x427782) gets price x slider, rounded down, at least $1, so the price shown, the money test "
                  "and the charge agree; $0 (Everything is Free) stays $0. DS Store Items' and Multiple "
                  "Ornaments' own prices are scaled the same way. The table the save holds is never changed."),),
    ),
    Fact(
        "Hidden click on the tank screen: the strip at the top of the tank, from (212, 4) to (480, "
        "44), opens the Trophy Case. There is no button there.",
    ),
    Fact(
        "Hidden clicks in the selling shop (\"Click around the shop for hidden tips!\"): each spot "
        "plays a sound and shows a line of text for 4-5 real-time seconds. None changes the game:",
        subs=(
            "Left of the window, (65, 111)-(103, 216): a random game tip (below). The first click "
            "in a tutorial game shows the fragile-hybrids tip instead.",
            "The poster, (118, 74)-(218, 141): \"You have discovered N species!\". The first click "
            "in a tutorial game shows the poster tip, which says clicking the poster again gives "
            "game tips; the code gives tips on the other spot, so the poster only shows the "
            "species count.",
            "(229, 139)-(335, 174): \"You have cured N fish!\". (342, 66)-(456, 106): \"You have "
            "fed your fish N times!\". (29, 266)-(99, 326): \"You have earned N Isola-bucks so "
            "far!\". (185, 146)-(230, 191): \"You have trashed N fish!\".",
            "(2, 325)-(36, 361) and (649, 122)-(729, 213): \"You have bought N of the 4 Magic "
            "Plants!\".",
            "(337, 111)-(637, 186), the selling tank: a sound only.",
            "With Advertising level 2 or 3, the bag display at (100, 231)-(145, 270): \"You have "
            "sold N fish!\". Level 2 also adds small plants and level 3 a sign and a sale sign; "
            "those have no click of their own.",
            "A click anywhere else on a customer makes it show a thought bubble.",
        ),
    ),
    Fact(
        "The random shop tip is one of 40, picked by Random(40): tips 1-8 2.502% each, 9-40 "
        "2.499% each (tip 20 and tip 28 are the same text, so that text is 5.0%). There is no "
        "memory, so a tip can repeat. The texts are the game's own and some are wrong (see the "
        "notes after the list):",
        subs=(
            "1. Did you know there are over 400 species of fish?",
            "2. If your baby fish are dying, research Fish Environment!",
            "3. The fish's 'age' does not refer to years, but more like hours.",
            "4. Most fish are inexpensive, but some are worth more than $300!",
            "5. Meds don't always work in one try.",
            "6. Breeding two identical fish produces offspring of the same species.",
            "7. New breeds start with a price somewhere near their true value.",
            "8. If you'd like to feed your fish less often, research better Food.",
            "9. Researching Fish Food makes fish get sick less often.",
            "10. Any adult fish in your selling tank can be purchased by customers in the store.",
            "11. Fish keep growing (and getting hungry!) even when the game is off.",
            "12. One way to find the Magic Fish is to keep track of every species combination.",
            "13. If you price your fish too high, they will sell slowly or not at all.",
            "14. If you price your fish too low, they will sell very fast but will make little money.",
            "15. Growth Hormone affects each fish a little differently.",
            "16. You cannot have more than 20 fish per tank.",
            "17. Fish from Isola don't die of old age!",
            "18. There is more than one approach to solving the game.",
            "19. Changing the price of a fish will change it for all fish of that species.",
            "20. To change the price of a species, use the 'Species' button.",
            "21. Diseases spread to other fish in the same tank!",
            "22. Ornaments help bring people into your store.",
            "23. Magic Fish help bring people into your store.",
            "24. Having lots of fish for sale helps bringing people into your store.",
            "25. Sick fish cannot be impregnated.",
            "26. Compare your game stats with those of other players via the Statistics Screen.",
            "27. You can click on the Magic Fish in the trophy case.",
            "28. To change the price of a species, use the 'Species' button.",
            "29. You can change the speed of time in the options menu.",
            "30. The cleaning snails reduce disease in every tank.",
            "31. Here on Isola, we use Isola-bucks!",
            "32. Magic Fish only affect fish in the tank they are swimming in.",
            "33. Dead Magic Fish are no longer beneficial.",
            "34. Dead fish increase disease among your fish.",
            "35. You can move ornaments between tanks.",
            "36. Researching Advertising will have a huge effect on crowds in your store.",
            "37. If you often have dead baby fish, research Fish Environment.",
            "38. Often the more fragile fish are more valuable.",
            "39. Hybrids are very fragile. They need more advanced Environment.",
            "40. Extremely rare hybrids are extremely fragile.",
            "Notes: tip 16 says 20 fish per tank; a tank holds 21. Tip 17 says fish don't die of "
            "old age; that is right, they only die of health 0.",
        ),
    ),
    Fact(
        "Tutorial tips (only in a game started with Yes to help): each shows once, one at a time, "
        "when its trigger happens (see Goals and popups). A message box closes with Escape or "
        "Return.",
    ),
    Fact(
        "Ordinary keys nobody mentions:",
        subs=(
            "Tank screen: Escape opens the main menu. In screensaver mode any key or click ends "
            "it and updates the fish at once. The Screensaver button slides the interface off and, "
            "in windowed mode, switches the display to 800x600 fullscreen until it ends (with Maximizable "
            "window, the window covers its monitor instead and the display is not changed).",
            "Species screen: number keys (top row or keypad) type the selected species' price, "
            "like the on-screen keypad, up to 4 digits; Escape is Done.",
            "Selling scene and Supplies store: Escape is Done. Trophy Case: Escape goes back.",
            "Message boxes: Return is the first button; Escape closes or cancels.",
            "Alt+F4 or closing the window quits.",
        ),
    ),
    Fact(
        "Not reachable (dead code, so nothing the player can do): a \"This copy of Fish Tycoon has "
        "expired\" check (its switch is never set), a Backspace branch on the species screen "
        "(the game never sends that key code), and F-keys, arrows, Tab and Delete (no screen "
        "uses them).",
    ),
    Fact(
        "The stores handle no hidden keys. The Supplies store (key handler 0x428770, shared with "
        "the Trophy Case) and the selling shop (key handler 0x423DB0) each react only to Escape "
        "(Done). No key redraws, restocks or reprices anything. Nothing in the Fish Tycoon store "
        "has a stock or a timer: medicines, chemicals and eggs can be bought at any time (one "
        "batch per supply slot), each permanent item and ornament once, and one research at a "
        "time; asking prices change only on the species screen.",
        patched=(("optimize_prices", "the Fish Store screen (the selling shop, opened with Sell Fish) has an "
                  "Optimize Prices button, left of Done, and a Max Prices button left of it, that also set "
                  "asking prices: every discovered species', exactly as the Species Chart's buttons do. The "
                  "shop's customers and sales are unchanged."),),
    ),
    Fact("The patcher adds no keys. Its additions are clicks: the store's Upgrades button, the DS "
         "animals and new chemicals (with DS Store Items), the Time Warp clock (with Time Warp), the "
         "Optimize Prices and Max Prices buttons (on the Species Chart and the Fish Store screen), and the tank arrows and For sale buttons "
         "(with 3 extra tanks)."),
)

OTHER_GAME = (
    Fact("Names and numbers: every foliage and flower: not in Fish Tycoon (see Names and numbers: every body and fin for its own table)."),
    Fact('Where things count: see Which tank counts.'),
    Fact('Names and letters: the same here, see Names and letters.'),
    Fact('Water: not in Fish Tycoon. Fish have food instead (see Food).'),
    Fact('Health and soil: see Health. Soil is not in Fish Tycoon; Fish Environment research plays its part (see Research).'),
    Fact('Pests: see Sickness (ick and fungus).'),
    Fact('Size: not in Fish Tycoon; fish have no size.'),
    Fact('Flowers: not in Fish Tycoon.'),
    Fact('Pollination and seeds: see Breeding and babies.'),
    Fact('Mutation Liquid: see the Unknown Chemical (Medicines and chemicals) and the Mutation fish (Magic fish).'),
    Fact("Shop seeds: see Eggs. Fish Tycoon's store has no daily stock (see Hidden keys, clicks and cheats)."),
    Fact('Selling and visitors: see Selling and customers.'),
    Fact("Music and sounds: Fish Tycoon has one music file and one Sounds setting (see Music and sounds); Plant Tycoon has five music files and volume sliders."),
    Fact('Prices: see Species and prices.'),
    Fact('Tools and shears (upgrades): not in Fish Tycoon; its permanent items and research take their place (see Permanent store items and Research).'),
    Fact('Chemicals: see Medicines and chemicals.'),
    Fact('Nursery ornaments: see the ornaments in Permanent store items.'),
    Fact('Magic plants: see Magic fish and Magic fish one by one.'),
    Fact('Everything together: a pot with every upgrade and magic plant: see Everything together: a tank with every upgrade, research and creature.'),
    Fact('Bugs (a collection): not in Fish Tycoon; the Trophy Case of magic fish is its only collection (see Goals and popups).'),
    Fact('Goals, messages and statistics: see Goals and popups.'),
    Fact("Sorting seeds: not in Fish Tycoon (the patcher's Sort Seeds button is Plant Tycoon only)."),
    Fact("How many seeds you can hold: not in Fish Tycoon, which has no seed storage; how many fish a tank "
         "holds is in Breeding and babies (and 3 extra tanks)."),
    Fact("Extra greenhouses (patcher): Plant Tycoon only. Fish Tycoon's own are 3 extra tanks, Tanks "
         "4-6 (see 3 extra tanks), and Bigger tanks: 30 fish (see Breeding and babies)."),
    Fact("Extra nurseries (patcher): Plant Tycoon only; Fish Tycoon sells from the Sale Tank (Tank 3), and "
         "with 3 extra tanks also from any of Tanks 4-6 with For sale On (see Selling and customers and "
         "3 extra tanks)."),
)

TEXT_ENTRY = (
    Fact(
        "Copy and paste: none. The game's text boxes take only typed keys; Ctrl+V, Ctrl+C and the like do "
        "nothing.",
        patched=(("copy_paste_text_boxes", "while a text box has the typing cursor (a player's name, the new player's box, the registration boxes), Ctrl+V or "
                  "Shift+Insert pastes the Windows clipboard's text at the cursor as if typed character by "
                  "character (composed first, NFC; line breaks and tabs become spaces, other control "
                  "characters are left out, the box keeps its limit, "
                  f"{NAME_BOX_BYTES:,} bytes for a name counted over its text and the paste, and its own "
                  "characters, digits only in a price box; a letter with its accents or a joined emoji goes "
                  "in whole or not at all; at most 8,192 UTF-16 units are read), Ctrl+C or Ctrl+Insert "
                  "copies the box's whole text (a player's whole name) and Ctrl+X cuts it; a held key does "
                  "it once. Any script with Render Unicode with In-Game Fonts or Use Unicode Font; with both "
                  "off only what the stock fonts draw, plain "
                  "ASCII (0x20-0x7E), what the stock game takes from the keyboard."),)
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
        "What you can type: plain ASCII only, 0x20-0x7E. The game reads the key's character "
        "(keysym.unicode) only when it is below 0x80, keeps only 0x20-0x7E, and drops every key "
        "pressed with Ctrl or Alt, so AltGr letters never arrive either. Its text box itself would "
        "store any byte 0x20-0xFF.",
        patched=(("unicode_ingame_fonts", "any letter of any script (é ñ ß, Ç ğ İ, 山田, 한국어, emoji, "
                  "cuneiform ...), AltGr letters, the emoji panel and input methods included, stored as UTF-8; "
                  "Backspace takes off a whole letter."),
                 ("unicode_system_font", "the same as Render Unicode with In-Game Fonts."),)
    ),
    Fact(
        "What the fonts draw: Paddington 18 and 30 and Triplex Sans Bold 16 have ASCII and only "
        "Ä Ö Ü ä ö ü of the accented letters (Paddington draws an empty box for % * + < = > [ \\ ] "
        "^ { | } ~). A letter a font lacks is drawn as its first letter, a space.",
        patched=(("unicode_ingame_fonts", "every Latin-1 letter and the Windows-1252 letters € ' ' \" \" "
                  "– — … ™ Œ Š Ž Ÿ ..., made in each font's own style, and real letters for Paddington's "
                  "boxes; " + 'any other letter is drawn from Windows\' fonts in the font\'s own style (its capital height, baseline, stroke weight, side bearings and shading) and in the text\'s colour, from the first font of the shared fallback chain that has every code point of it (Segoe UI, Segoe UI Historic, Segoe UI Symbol, Segoe UI Emoji (in colour), the CJK fonts (Yu Gothic, Meiryo, Microsoft YaHei, Microsoft JhengHei, Malgun Gothic, SimSun-ExtB), Nirmala UI, Ebrima, Gadugi, Leelawadee UI ... Cambria Math, Noto if installed, then the fonts the patcher ships); a letter with a combining accent that has a precomposed form is that letter, scripts that join or reorder (Arabic, Hebrew, the Indic scripts, Thai ...) are shaped and ordered by Windows a whole run at a time, colour emoji keep their own colours, and a letter no font has is an empty box in the font\'s style (never "?"). Not yet seen in a running game.'),
                 ("unicode_system_font", 'every letter, ASCII too, is drawn with the font chosen in the patcher (Tools tab, Unicode Font..., or the Font box beside the setting; Segoe UI unless another; a font file works too), then the shared fallback chain, each game font keeping its line height, baseline, weight and shading, its size fitted so "The quick brown fox jumps over the lazy dog 0123456789" is as wide as the game draws it (within 60%-130%), in the game\'s colours (colour emoji in their own). Not yet seen in a running game.'),)
    ),
)


TIME_WARP = (
    Fact(
        "Not in the unpatched game.",
        patched=(("time_warp", "a clock on the Supplies store's Upgrades page (next to the Exotic Fish "
                  "Eggs). Buy opens the game's own rope box (its own font): type how many real-time "
                  "hours should pass (1-72; nothing typed is 1), then OK/Cancel. It costs a flat $500, whatever the hours. It is refused, with "
                  "nothing charged, while time is stopped (Stop Time), with less than $500, or before a "
                  "tank has been opened since the game started."),
                 ("free_upgrades", "a warp costs $0."),),
    ),
    Fact(
        "How much game time a warp gives depends on the speed setting, because the hours are "
        "real-time hours turned into age steps exactly as time away is:",
        subs=(
            "2x speed: 12 age steps per hour, so 72 hours = 864 steps.",
            "Normal: 6 age steps per hour, so 72 hours = 432 steps.",
            "1/2 speed: 4 age steps per hour, so 72 hours = 288 steps.",
            "Stop Time: refused (a stopped game throws time away).",
        ),
        patched=(("time_warp", "live check: at Normal, a 12-hour warp aged new babies from age 4 to "
                  "76 (72 steps); at 2x speed, a 6-hour warp did the same and finished Fish Food "
                  "research."),),
    ),
    Fact(
        "What it does: exactly what time away does, but with no catch-up cap (the stock game would "
        "cut 7-72 real-time hours down to 7 hours' worth of age steps at Normal, see Time away).",
        subs=(
            "The hours go in 4-hour pieces, each followed by the game's own fish update, so every "
            "fish in all four tanks gets every age step's health, sickness, food, pregnancy and death "
            "checks, babies are born, magic fish can be found, and running research gains its 2 "
            "points per step (it finishes at most one level per 4-hour piece).",
            "A Growth fish (Oriental Goldbulb) gets one roll per step plus one per piece, fewer than "
            "in live play, the same as a long time away.",
            "Not affected: selling and customers (nothing sells during a warp), the autosave, and "
            "the Real Hours Played statistic.",
            "Fish can starve or die along the way, as they would while you were away.",
        ),
    ),
)

INDEX = (
    Fact(
        "The rolls that change fish, with their exact odds (the customers' own movement rolls "
        "are in Selling and customers):",
        subs=(
            f"Health: Temperature Regulator and Aeration System {at_most(100, 40)} each; Easy "
            f"{at_most(100, 30)}.",
            "Sickness: Random(10000) < X (see Sickness); fungus or ick "
            f"{chance(2, 1)}; Cleaning Snail {at_most(100, 49)}.",
            f"Food: Fish Food L2 {at_most(100, 60)}, L3 {at_most(100, 30)}; Plant of Incubation "
            f"(Nutrition with Fix Vanilla Bugs) {at_most(100, 20)}.",
            f"Growth fish {at_most(100, 10)}; Mutation fish {at_most(100, 15)}, then body or fin "
            f"and up or down {at_most(100, 49)} each.",
            f"Unknown Chemical {at_most(100, 25)}, then {at_most(100, 49)} twice.",
            f"Ick and Fungal Treatment: {below(100, 70)} / {below(100, 40)} / {below(100, 25)}.",
            "Fish Vitamins Random(10) + 6; Growth Hormone Random(5) + 2.",
            "Eggs: Random(2) + 3 babies; genes Random(6), Random(5) or Random(10). Starter "
            "eggs: Random(5) and Random(6) (see A new game).",
            "Selling: Random(900) <= T each real-time second; sick fish "
            f"{at_most(100, 20)}; customer walks to the tanks Random(100) < k.",
            f"New species price: Random(n), minus on {at_most(100, 49)}.",
            "Customers: crowd Random(2) (see Selling and customers).",
        ),
    ),
    Fact(
        "Every timer:",
        subs=(
            f"Age step: {STEP}.",
            "Fish and research update: every 301 real-time seconds or more on the tank screen, at "
            "once when it opens, and 11 real-time seconds after opening it or dropping eggs (see "
            "Time away for the other short waits).",
            "Pregnancy: 4 age steps.",
            "Research: about 49 age steps.",
            "Selling: one sale roll per real-time second; none for 5 real-time seconds after a "
            "sale; customers decide every quarter real-time second.",
            "Autosave: every 30 real-time minutes.",
            "Random tank sound: checked every frame on the tank screen, due 210 real-time seconds "
            "after the last check, played only if less than 180 real-time seconds late (see Music "
            "and sounds).",
        ),
    ),
)


if __name__ == "__main__":
    import sys

    import game_mechanics

    sys.stdout.write(game_mechanics.render_text(page()))
