"""How much memory the modded games need, shown before a copy is made and on the Upscaling tab (the owner, 2026-12-30:
"put a prompt in the patcher saying how much memory is required").

Measured on 2026-12-30 with the real games: every patch of Owner's Defaults on, a 3840x2160 window, new saves and
full ones (30 fish a tank, six full greenhouses), rounds of the main screens.  Memory: the most the game's process held
(Fish Tycoon 231 / 331 / 758 MB and Plant Tycoon 241 / 383 / 633 MB with HD art off / 2x / 4x).  Graphics memory: what the game used without HD art (276 and 260 MB)
plus the whole HD art set (317 / 1240 and 379 / 1499 MB), the most the HD art may keep loaded.  Rounded up.
"""
from __future__ import annotations

import ctypes
import os
from collections.abc import Mapping

#            HD art scale: (memory in MB, graphics memory in MB)
NEEDED = {
    "fish": {0: (300, 300), 2: (400, 600), 4: (800, 1600)},
    "plant": {0: (300, 300), 2: (400, 700), 4: (700, 1800)},
}
TITLES = {"fish": "Fish Tycoon", "plant": "Plant Tycoon"}
HD_NAMES = {0: "no HD art", 2: "2x HD art", 4: "4x HD art"}


def size(mb: int) -> str:
    return f"{mb / 1000:.1f} GB" if mb >= 1000 else f"{mb} MB"


def line(game: str, scale: int) -> str:
    """One game's need, as "about 700 MB of memory and up to 1.8 GB of graphics memory"."""
    memory, graphics = NEEDED[game][scale if scale in NEEDED[game] else 0]
    return f"about {size(memory)} of memory and up to {size(graphics)} of graphics memory"


def this_pc() -> tuple[int, int] | None:
    """(installed, free) memory of this PC in bytes, or None when Windows does not say."""
    if os.name != "nt":
        return None

    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (name, ctypes.c_ulonglong) for name in ("total", "free", "total_page", "free_page", "total_virtual",
                                                    "free_virtual", "extended")]

    status = Status(length=ctypes.sizeof(Status))
    try:
        if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
            return None
    except (AttributeError, OSError):
        return None
    return status.total, status.free


def message(scales: Mapping[str, int], pc: tuple[int, int] | None) -> str:
    """The question asked before the copies are made; scales is each chosen game's HD art scale."""
    parts = ["Memory needed while playing:", ""]
    parts += [f"{TITLES[game]} ({HD_NAMES.get(scale, HD_NAMES[0])}): {line(game, scale)}."
              for game, scale in scales.items()]
    if pc is not None:
        parts += ["", f"This PC has {pc[0] / 2 ** 30:.0f} GB of memory, {pc[1] / 2 ** 30:.1f} GB free right now."]
        if pc[1] < sum(NEEDED[g][s if s in NEEDED[g] else 0][0] for g, s in scales.items()) * 1_000_000:
            parts.append("That may not be enough: close other programs before you play.")
    parts += ["", "On a PC without its own graphics card, graphics memory comes out of the normal memory too."]
    if any(scales.values()):
        parts.append("If it is too much, choose a smaller HD art size on the Upscaling tab.")
    parts += ["The game gives the memory back when you close it.", "", "Create the modded copy now?" if len(scales) == 1
              else "Create the modded copies now?"]
    return "\n".join(parts)
