"""Where this machine keeps the unmodified (vanilla) LDW games the tests and scripts read.

FTFP_VANILLA_GAMES overrides it; otherwise the first of the known folders that holds the games,
or the first of them when none does (the tests that need the games then skip)."""

from __future__ import annotations

import os
from pathlib import Path

_KNOWN = (
    Path.home() / "Downloads" / "Current Modded LDW Games and Dumps" / "Vanilla Games",
    Path.home() / "OneDrive" / "Desktop" / "LDW Desktop Games!! And Other Stuff" / "Read-Only Vanilla LDW Games",
)


def _vanilla_games() -> Path:
    chosen = os.environ.get("FTFP_VANILLA_GAMES")
    if chosen:
        return Path(chosen)
    for folder in _KNOWN:
        if (folder / "Fish Tycoon" / "Fish Tycoon.exe").is_file() or (folder / "Plant Tycoon" / "Plant Tycoon.exe").is_file():
            return folder
    return _KNOWN[0]


VANILLA_GAMES = _vanilla_games()
