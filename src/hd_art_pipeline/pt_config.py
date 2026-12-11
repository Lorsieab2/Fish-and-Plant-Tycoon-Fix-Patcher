"""Plant Tycoon: every picture the game shows and how each is cut (fp_config.py has the tables and their sources)."""
from __future__ import annotations

from pathlib import Path

from hd_art_pipeline import fp_config

GAME = "plant"


def pictures(source: Path) -> list:
    """Every picture Plant Tycoon shows, then the patcher's own, from `source` (a COPY of the game's folder)."""
    return fp_config.pictures(GAME, source)


def unused(source: Path) -> list:
    return fp_config.unused(GAME, source)
