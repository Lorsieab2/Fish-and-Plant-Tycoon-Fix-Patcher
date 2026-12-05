"""The Difficulty Sliders (the owner, 2026-12-03): "Sliders to make the game easier/harder", in the
Virtual Families / Virtual Villagers patchers' style (the Virtual Families 1 patcher's
patcher/vf1_sliders.py), for Fish Tycoon and Plant Tycoon.

Each slider is a patch row of its own (off by default; Select All Patches and Owner's Defaults tick
it, Owner's Defaults at 1x) with a Settings... button that opens its own window: a track, a number
box and a "?" guide. The numbers go from 0.1 to 10 in tenths, 1 the normal game; the label reads
-10 to 10 (10 is 10 times, -2 half, -10 a tenth), as in the other patchers.

The numbers are remembered in patcher_local_settings.json ("difficulty_sliders": {game: {id:
number}}) and written by the patcher into "Difficulty Sliders.ini" beside "Difficulty
Sliders.dll" (native/common/difficulty_sliders.h), one line per ticked slider ("SalePrices=2").
The DLL reads it at start; a slider whose row is off is not in the file and changes nothing.

Store Prices (the owner, 2026-12-04: "Add it anyway"): the stock store's prices are scaled in
"Difficulty Sliders.dll" (Fish: the 20 instructions that use the item table's price reads, which
Everything is Free rewrites into zeros; Plant: the 12 places the purchase dialog's price is set),
and the companions that charge their own prices (DS Store Items, Multiple Ornaments, Store
Upgrades and Items: Time Warp, Add $1,000, the DS items, the ornament copies, the Legendary seeds,
the new chemicals, seed boxes and greenhouses) ask its FtfpStorePrice export
(native/common/store_price.h), so what is shown, tested and charged is one number everywhere.

Left out (the owner: leave out a slider whose mechanic cannot be found or proven safe):
  * Breeding / pollination success: neither game has a roll for it (breeding and pollination
    always succeed), so there is nothing to scale.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

INI_NAME = "Difficulty Sliders.ini"
DLL_NAME = "Difficulty Sliders.dll"
SECTION = "Sliders"
MULTIPLIER_MINIMUM_TENTHS = 1          # 0.1x
MULTIPLIER_MAXIMUM = 10                # 10x
DEFAULT = 1                            # the normal game
SLIDER_STEPS = 1000                    # the track: logarithmic, 1,000 steps, 1 in the middle
HOW_TO_SET = ("Tick it, click its Settings... button, then move the slider or type a number in the box: 10 is "
              "10 times, -2 half, -10 a tenth, 1 the normal game.")
OFF_LINE = "Off unless ticked. Select All Patches and Owner's Defaults tick it; Owner's Defaults at 1, the normal game."


def multiplier_tenths(value) -> int | None:
    """A multiplier as tenths (2 -> 20, 0.5 -> 5), or None when it is not a number of at most one decimal place."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value \
            or value in (float("inf"), float("-inf")):
        return None
    tenths = round(value * 10)
    return tenths if abs(value * 10 - tenths) < 1e-6 else None


def multiplier_number(tenths: int) -> int | float:
    """The multiplier `tenths` stand for: an int when whole (20 -> 2), else one decimal place (5 -> 0.5)."""
    return tenths // 10 if tenths % 10 == 0 else round(tenths / 10, 1)


def multiplier_text(value) -> str:
    """A multiplier as players read it and the DLL parses it: "2", "0.5"."""
    tenths = multiplier_tenths(value)
    if tenths is None or tenths < 0:
        raise ValueError(f"not a multiplier: {value!r}")
    return str(tenths // 10) if tenths % 10 == 0 else f"{tenths // 10}.{tenths % 10}"


def clamp(value) -> int | float | None:
    """`value` rounded to a tenth and kept within 0.1-10, or None when it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return None
    if value in (float("inf"), float("-inf")):
        return MULTIPLIER_MAXIMUM if value > 0 else multiplier_number(MULTIPLIER_MINIMUM_TENTHS)
    tenths = round(value * 10)
    return multiplier_number(max(MULTIPLIER_MINIMUM_TENTHS, min(MULTIPLIER_MAXIMUM * 10, tenths)))


def saved_value(value) -> int | float:
    """A slider's number from a settings file, kept within its range; 1 when missing or not a number."""
    clamped = clamp(value)
    return DEFAULT if clamped is None else clamped


def parse_multiplier(text: str) -> int | float | None:
    """A typed number ("0.5", ".5", "2", "2x", "1,5", "-2"): rounded to a tenth, or None. Not range-checked."""
    cleaned = str(text).strip().rstrip("xX%").strip().replace(",", ".")
    if not cleaned or not cleaned.isascii():
        return None
    sign = ""
    if cleaned[0] in "+-":
        sign, cleaned = cleaned[0], cleaned[1:]
    whole, dot, fraction = cleaned.partition(".")
    if not (whole or fraction) or (whole and not whole.isdigit()) or (fraction and not fraction.isdigit()) \
            or (dot and not fraction and not whole):
        return None
    value = float(sign + (whole or "0") + "." + (fraction or "0"))
    value = max(-1e12, min(1e12, value))
    return multiplier_number(round(value * 10))


def multiplier_label(value) -> str:
    """The box's label (the other patchers'): "2" for x 2, "-2" for half, "1" the normal game."""
    if value >= 1:
        return multiplier_text(value)
    divisor = round(1 / value, 1)
    return "-" + (str(int(divisor)) if divisor == int(divisor) else f"{divisor:g}")


def typed_value(text: str):
    """What was typed in the box as the number it stands for ("-2" is half; -1 to 0 the normal game), kept within
    0.1-10, or None when nothing like a number was typed."""
    value = parse_multiplier(text)
    if value is None:
        return None
    if value <= -1:
        value = 1 / -value
    elif value <= 0:
        value = 1
    return clamp(value)


def slider_position(value) -> int:
    """The track step nearest a number (logarithmic, 0..SLIDER_STEPS, 1x in the middle)."""
    low, high = MULTIPLIER_MINIMUM_TENTHS / 10, MULTIPLIER_MAXIMUM
    value = min(max(float(value), low), high)
    return round(math.log(value / low) / math.log(high / low) * SLIDER_STEPS)


def slider_value(position) -> int | float:
    """The number at a track step, rounded to a tenth."""
    low, high = MULTIPLIER_MINIMUM_TENTHS / 10, MULTIPLIER_MAXIMUM
    position = min(max(float(position), 0.0), SLIDER_STEPS)
    raw = low * (high / low) ** (position / SLIDER_STEPS)
    return clamp(round(raw) if raw >= 10 else raw)


@dataclass(frozen=True)
class Slider:
    setting_id: str        # the patch row (manifest id)
    ini_key: str           # its line in "Difficulty Sliders.ini"
    name: str              # the row's name
    summary: str           # the row's one line
    description: str       # the row's longer text
    guide: tuple[str, ...]  # the "?" guide's lines


def _guide(first: str, *more: str) -> tuple[str, ...]:
    return (first, HOW_TO_SET, *more, OFF_LINE)


SLIDERS: dict[str, tuple[Slider, ...]] = {
    "fish": (
        Slider("slider_fish_store_prices", "StorePrices", "0.1-10x Store Prices",
               "Everything in the store costs this many times its price.",
               "Every price you pay in the Supplies store is its price times the slider, rounded down, never "
               "below $1: food, medicines, chemicals, eggs, plants, ornaments, Tank Two, the Golden Seahorse, "
               "research, and with their settings the DS items, the Upgrades screen, Time Warp, Add $1,000 and "
               "ornament copies. The price shown is the price charged. What is free (Everything is Free, Free "
               "upgrades) stays free. Runs as a companion DLL the game loads at start; saves are unchanged.",
               _guide("Makes everything in the Supplies store cost more (or less).",
                      "It covers every item and research level, the Upgrades screen, Time Warp, Add $1,000 and "
                      "ornament copies. The price you see is the price you pay. Prices are rounded down to the "
                      "dollar and never drop below $1.",
                      "What Everything is Free or Free upgrades makes free stays free. Add $1,000 still gives "
                      "$1,000.")),
        Slider("slider_fish_sale_prices", "SalePrices", "0.1-10x Sale Prices",
               "Every fish you sell pays this many times its price.",
               "When a customer buys a fish, the money you get (and Money Earned) is its price times the slider, "
               "rounded down to the dollar. Your asking prices, and so how fast fish sell, stay as they are; a "
               "treated fish's highest price (DS Store Items) is multiplied too. Runs as a companion DLL the game "
               "loads at start; saves are unchanged.",
               _guide("Makes every fish you sell pay more (or less) money.",
                      "Your asking price still decides how fast a fish sells; only the money you get changes. "
                      "Optimize Prices and Max Prices still choose the asking prices.",
                      "A treated fish's highest price (DS Store Items) is multiplied too. Money never goes past "
                      "$2,147,483,647.")),
        Slider("slider_fish_growth_speed", "GrowthSpeed", "0.1-10x Growth Speed",
               "Fish age this many times as fast.",
               "One age step takes the speed setting's time divided by the slider, so babies grow up, mothers give "
               "birth and every step's health, sickness and food checks come that many times as often. Time away "
               "and the Time Warp count the same way. Runs as a companion DLL the game loads at start; saves are "
               "unchanged.",
               _guide("Makes fish grow up faster (or slower).",
                      "Everything counted in age steps speeds up with it: pregnancy, hunger and the checks for "
                      "getting sick. Time away and the Time Warp's hours count the same way.",
                      "Research keeps its own clock and does not change.")),
        Slider("slider_fish_sickness", "Sickness", "0.1-10x Sickness Chance",
               "Adult fish get sick this many times as often.",
               "Each age step's chance of a fish getting sick is multiplied by the slider, after everything else "
               "that changes it (rarity, research, difficulty, the Plant of Curing and the Cleaning Snail, sick "
               "fish nearby, age). It never goes past always. Runs as a companion DLL the game loads at start; "
               "saves are unchanged.",
               _guide("Makes fish get sick more often (or less often).",
                      "It works on top of everything that changes the chance: the Plant of Curing, the Cleaning "
                      "Snail (and Snail and Plant of Curing stack), research and difficulty. It never goes past "
                      "always.",
                      "How sickness hurts a fish and the medicines stay the same.")),
        Slider("slider_fish_hunger", "Hunger", "0.1-10x Hunger",
               "Fish lose this many times as much food each age step.",
               "Whenever a fish would lose 1 food in an age step (always with Fish Food research level 1, less "
               "often at levels 2 and 3), it loses the slider's number instead; a part (0.5 food) is lost that "
               "share of the time. Feeding still gives +50. Runs as a companion DLL the game loads at start; saves "
               "are unchanged.",
               _guide("Makes fish get hungry faster (or slower).",
                      "Feeding still fills a fish by the same amount, so you feed more (or less) often. Fish Food "
                      "research still lowers how often a fish gets hungry.")),
    ),
    "plant": (
        Slider("slider_plant_store_prices", "StorePrices", "0.1-10x Store Prices",
               "Everything in the store costs this many times its price.",
               "Every price you pay in the Supplies store is its price times the slider, rounded down, never "
               "below $1: seeds, tools, chemicals and nursery items, and with their settings the Legendary "
               "Seeds, the new chemicals, Time Warp, Add $1,000, the seed boxes and greenhouses. The price shown "
               "is the price charged. What is free (Everything is Free, Free upgrades) stays free. Runs as a "
               "companion DLL the game loads at start; saves are unchanged.",
               _guide("Makes everything in the Supplies store cost more (or less).",
                      "It covers seeds, tools, chemicals, nursery items and everything on the Upgrades view. The "
                      "price you see is the price you pay. Prices are rounded down to the dollar and never drop "
                      "below $1.",
                      "What Everything is Free or Free upgrades makes free stays free. Add $1,000 still gives "
                      "$1,000.")),
        Slider("slider_plant_sale_prices", "SalePrices", "0.1-10x Sale Prices",
               "Every plant a visitor buys pays this many times its price.",
               "When a visitor buys a plant, the cash you get (and Money Earned) is the price paid times the "
               "slider, rounded down to the dollar. Your asking prices, and so how fast plants sell, stay as they "
               "are; a treated plant's highest price (Store Upgrades and Items) is multiplied too. Runs as a "
               "companion DLL the game loads at start; saves are unchanged.",
               _guide("Makes every plant you sell pay more (or less) money.",
                      "Your asking price still decides how fast a plant sells; only the cash you get changes. "
                      "Optimize Prices and Max Prices still choose the asking prices.",
                      "A treated plant's highest price (Store Upgrades and Items) is multiplied too.")),
        Slider("slider_plant_growth_speed", "GrowthSpeed", "0.1-10x Growth Speed",
               "Plants age this many times as fast.",
               "The real time between plant updates counts the slider's times over, so plants flower, ripen seeds "
               "and grow old that many times as fast, and need water and get pests per age unit as usual. Time "
               "away and the Time Warp count the same way. Runs as a companion DLL the game loads at start; saves "
               "are unchanged.",
               _guide("Makes plants grow up faster (or slower).",
                      "Everything counted in age units speeds up with it: flowering, seeds ripening, water use, "
                      "pests and old age. Time away and the Time Warp's hours count the same way.",
                      "Insta-Grow still adds the same age.")),
        Slider("slider_plant_infestation", "Infestation", "0.1-10x Infestation Chance",
               "Plants get pests this many times as often.",
               "Each age unit's chance of a clean plant becoming infested is multiplied by the slider, after "
               "everything else that changes it (class, water, difficulty, too much water, the Fruit of Life). It "
               "never goes past always. Runs as a companion DLL the game loads at start; saves are unchanged.",
               _guide("Makes plants get pests more often (or less often).",
                      "It works on top of everything that changes the chance: the water, difficulty, too much "
                      "water and the Fruit of Life. It never goes past always.",
                      "Insect Poison still cures pests.")),
        Slider("slider_plant_thirst", "Thirst", "0.1-10x Thirst",
               "Plants use this many times as much water each age unit.",
               "The water a plant loses each age unit (6 plus the difficulty, less for better water and the "
               "cacti) is multiplied by the slider; a part is lost that share of the time. Watering still adds "
               "the same. Runs as a companion DLL the game loads at start; saves are unchanged.",
               _guide("Makes plants dry out faster (or slower).",
                      "The watering can still adds the same water, so you water more (or less) often.")),
    ),
}
BY_ID = {s.setting_id: s for game in SLIDERS.values() for s in game}


def game_sliders(game_id: str) -> tuple[Slider, ...]:
    return SLIDERS.get(game_id, ())


def clean_values(values) -> dict[str, int | float]:
    """Every known slider's number from `values` (by setting id), kept within range; 1 for the rest."""
    values = values if isinstance(values, dict) else {}
    return {sid: saved_value(values.get(sid)) for sid in BY_ID}


def ini_text(game_id: str, enabled, values) -> str | None:
    """"Difficulty Sliders.ini" for the ticked sliders, or None when none is ticked."""
    values = clean_values(values)
    lines = [f"{s.ini_key}={multiplier_text(values[s.setting_id])}"
             for s in game_sliders(game_id) if s.setting_id in set(enabled)]
    if not lines:
        return None
    return "; Written by the patcher: the Difficulty Sliders' numbers (0.1 to 10, 1 the normal game).\r\n" \
           f"[{SECTION}]\r\n" + "".join(line + "\r\n" for line in lines)


def install_ini(game_id: str, manifest: dict, enabled, staging: Path, values) -> list[dict]:
    """Write "Difficulty Sliders.ini" beside the DLL when a slider is ticked."""
    text = ini_text(game_id, enabled, values)
    if text is None:
        return []
    folder = None
    for setting in manifest.get("settings", []):
        if setting.get("id") in BY_ID:
            for f in (setting.get("companion") or {}).get("files", []):
                if Path(str(f.get("destination", ""))).name == DLL_NAME:
                    folder = Path(str(f["destination"])).parent.as_posix()
    if folder is None:
        return []
    target = staging / folder / INI_NAME
    target.parent.mkdir(parents=True, exist_ok=True)
    replaced = target.exists()
    target.write_bytes(text.encode("ascii"))
    return [{"setting": "difficulty_sliders", "path": f"{folder}/{INI_NAME}",
             "action": "replaced" if replaced else "added"}]
