"""The names of the patcher's own files beside the saves.

"<save folder>\\Patcher\\<what> <n>.dat" since v1.0.39: short, because a save folder and its backups
inside it must stay under Windows' limit of 260 characters in a path. Before, they were
"<save folder>\\<Game> Tycoon Fix Patcher Data\\<longer what> <n>.dat"; the game's add-ons rename such
a file the first time they need it (native/common/side_path.h has the same names), so the tools read
both: a save not yet played since, or an older backup put back.
"""

from __future__ import annotations

from pathlib import Path

FOLDER = "Patcher"
OLD_FOLDERS = {"fish": "Fish Tycoon Fix Patcher Data", "plant": "Plant Tycoon Fix Patcher Data"}
MARKER, OLD_MARKER = "Unicode.ini", "Unicode Text.ini"
OLD_NAMES = {                       # the short name: the one before
    "fish": {"Tanks": "Extra Tanks", "Supplies": "Extra Supply Slots", "Animals": "Tank Animals",
             "Ornaments": "Ornaments", "DS Fish": "DS Fish", "Auto": "Auto Upgrades", "Names": "Names"},
    "plant": {"Greenhouses": "Extra Greenhouses", "Chemicals": "Extra Chemical Slots", "Flowers": "New Flowers",
              "Upgrades": "Plant Upgrades", "Seeds": "Seed Boxes", "Auto": "Auto Upgrades", "Names": "Names"},
}


def is_data_folder(game_id: str, name: str) -> bool:
    return name.casefold() in (FOLDER.casefold(), OLD_FOLDERS[game_id].casefold())


def folders(game_id: str, save_folder) -> list[Path]:
    """The folders the patcher's files can be in, the present one first."""
    return [Path(save_folder) / FOLDER, Path(save_folder) / OLD_FOLDERS[game_id]]


def short_name(game_id: str, what: str) -> str:
    """The present name of `what`, given either name."""
    for new, old in OLD_NAMES[game_id].items():
        if what.casefold() in (new.casefold(), old.casefold()):
            return new
    return what


def path(game_id: str, save_folder, what: str, slot: int, kind: str = "") -> Path:
    """The file `what` (its short name) of save number `slot`: under its old name only while that is
    the one there."""
    new, old = folders(game_id, save_folder)
    new = new / f"{what} {int(slot)}{kind}.dat"
    old = old / f"{OLD_NAMES[game_id][what]} {int(slot)}{kind}.dat"
    return old if not new.is_file() and old.is_file() else new


def marker(game_id: str, save_folder) -> Path:
    """The file "Unicode Text.dll" leaves for the tools."""
    new, old = folders(game_id, save_folder)
    return old / OLD_MARKER if not (new / MARKER).is_file() and (old / OLD_MARKER).is_file() else new / MARKER
