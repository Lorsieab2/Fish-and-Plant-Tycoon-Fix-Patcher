"""Upscaled Art: every picture of the game made 4x bigger by waifu2x (2x, then 2x again), transparency kept
(waifu2x_upscale.py). Sprite sheets stay exact: 4x is a whole number, so every cell lands at 4x its place.

The owner (2026-12-08): the Picture tab's "Upscaled Art" style; (2026-12-09) "Bundle the upscaled art to save time.
Dont bundle the upscaler just the art itself". The art is made once by scripts/build_upscaled_art.py (waifu2x, on the
developer's PC) and scripts/bundle_upscaled_art.py, and ships in assets/<game>_tycoon_upscaled_art; patching copies
it (install), checking every file's SHA-256. The game folder is only read.

Each output picture is a PNG named as the game names it (lower case, "/" separators, ".png" added after the original
name), listed in upscaled_art.json with its original and new size.
"""
from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Callable

import picture_formats
from picture_kit import upscaled_art as kit
from picture_kit.upscaled_art import BATCH, EXTENSIONS, FOLDER, LISTING  # noqa: F401  (the kit's)

ROOT = Path(__file__).resolve().parents[1]


def sources(game: Path, which: str) -> dict[str, bytes]:
    """{game name: bytes} for every picture: Fish Tycoon's Assets\\ft.dat (a zip) and Images\\; Plant Tycoon's
    Images\\."""
    out: dict[str, bytes] = {}
    if which == "fish":
        with zipfile.ZipFile(game / "Assets" / "ft.dat") as archive:
            for name in archive.namelist():
                low = name.lower().replace("\\", "/")
                if low.endswith(EXTENSIONS) and not low.startswith("__macosx"):
                    out[low] = archive.read(name)
    images = game / "Images"
    if images.is_dir():
        for path in images.rglob("*"):
            if path.suffix.lower() in EXTENSIONS:
                out.setdefault("images/" + path.relative_to(images).as_posix().lower(), path.read_bytes())
    for path in game.iterdir():                # pictures beside the exe (icon.bmp)
        if path.is_file() and path.suffix.lower() in EXTENSIONS:
            out.setdefault(path.name.lower(), path.read_bytes())
    # every picture the patcher's own settings add or replace (DS fish, store items, buttons, font sheets, Plant
    # Tycoon's flower sheet with the new flowers, ...): the game loads them by the same names, so the patcher's
    # picture is the one upscaled (the DLL remakes any cell that differs from the picture the game really loaded)
    manifest = json.loads((ROOT / "data" / f"{which}_manifest.json").read_text(encoding="utf-8"))
    for setting in manifest["settings"]:
        for key in ("asset_merge", "companion"):
            bundle = setting.get(key)
            if not isinstance(bundle, dict):
                continue
            for entry in bundle["files"]:
                destination = str(entry.get("destination", entry["path"])).replace("\\", "/").lower()
                if destination.endswith(EXTENSIONS) and destination.startswith("images/"):
                    out[destination] = (ROOT / bundle["source"] / entry["path"]).read_bytes()
    return out


def build(game: Path, which: str, out: Path, progress: Callable[[str], None] | None = None) -> dict:
    """Makes (or brings up to date) the 4x art of `game` in `out` (the picture kit's build); returns the listing."""
    return kit.build(sources(game, which), out, picture_formats.decode, progress)


def bundled(which: str) -> Path:
    return ROOT / "assets" / f"{which}_tycoon_upscaled_art"


def install(which: str, staging: Path, dll_folder: str) -> list[dict]:
    """Copies the bundled 4x art to "<dll_folder>\\Upscaled Art" in the staged copy, each file checked against its
    SHA-256 (the picture kit's install). Returns the report's companion-file row (one for the folder)."""
    count = kit.install(bundled(which), staging / dll_folder / FOLDER)
    return [{"setting": "sharp_picture", "path": f"{dll_folder}/{FOLDER}", "action": "added", "pictures": count}]
