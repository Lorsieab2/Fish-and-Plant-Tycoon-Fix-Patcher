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

import hashlib
import json
import shutil
import zipfile
from pathlib import Path
from typing import Callable

import picture_formats
import waifu2x_upscale

ROOT = Path(__file__).resolve().parents[1]
FOLDER = "Upscaled Art"             # beside the game's companion DLLs
LISTING = "upscaled_art.json"
EXTENSIONS = (".png", ".bmp", ".jpg", ".jpeg", ".gif", ".tga")   # every picture kind (the owner: "every single graphic")
BATCH = 80                          # pictures per waifu2x run (memory); each run costs ~20 s to start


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
    # every picture the patcher's own settings add (DS fish, store items, buttons, font sheets, ...): the game
    # loads them by the same names; a vanilla picture of the same name stays the game's (the patcher keeps it)
    manifest = json.loads((ROOT / "data" / f"{which}_manifest.json").read_text(encoding="utf-8"))
    for setting in manifest["settings"]:
        for key in ("asset_merge", "companion"):
            bundle = setting.get(key)
            if not isinstance(bundle, dict):
                continue
            for entry in bundle["files"]:
                destination = str(entry.get("destination", entry["path"])).replace("\\", "/").lower()
                if destination.endswith(EXTENSIONS) and destination.startswith("images/"):
                    out.setdefault(destination, (ROOT / bundle["source"] / entry["path"]).read_bytes())
    return out


def build(game: Path, which: str, out: Path, progress: Callable[[str], None] | None = None) -> dict:
    """Makes (or brings up to date) the 4x art of `game` in `out`; returns the listing. Pictures already there for
    the same source bytes are kept."""
    say = progress or (lambda _text: None)
    out.mkdir(parents=True, exist_ok=True)
    listing_path = out / LISTING
    try:
        listing = json.loads(listing_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        listing = {}
    found = sources(game, which)
    listing = {k: v for k, v in listing.items() if k in found}
    todo, digests = {}, {}
    for name, data in sorted(found.items()):
        digest = hashlib.sha256(data).hexdigest()
        entry = listing.get(name)
        if entry and entry.get("sha256") == digest and (out / entry["file"]).is_file():
            continue
        try:
            todo[name] = picture_formats.decode(name, data)
            digests[name] = digest
        except Exception:                      # a picture this reader cannot read: the game's own is drawn
            listing.pop(name, None)
    names = list(todo)
    if names:
        say(f"Upscaled Art: redrawing {len(names)} pictures 4x with waifu2x (about 10 minutes the first time)...")
    for start in range(0, len(names), BATCH):
        chunk = {n: todo[n] for n in names[start:start + BATCH]}
        big = waifu2x_upscale.upscale_many(chunk, 4)
        for name, image in big.items():
            file = name + ".png"
            (out / file).parent.mkdir(parents=True, exist_ok=True)
            (out / file).write_bytes(image.to_png())
            listing[name] = {"file": file, "sha256": digests[name], "size": [chunk[name].width, chunk[name].height],
                             "upscaled": [image.width, image.height]}
        listing_path.write_text(json.dumps(listing, indent=1, sort_keys=True), encoding="utf-8")
        say(f"Upscaled Art: {min(start + BATCH, len(names))} of {len(names)} done")
    listing_path.write_text(json.dumps(listing, indent=1, sort_keys=True), encoding="utf-8")
    return listing


def bundled(which: str) -> Path:
    return ROOT / "assets" / f"{which}_tycoon_upscaled_art"


def install(which: str, staging: Path, dll_folder: str) -> list[dict]:
    """Copies the bundled 4x art to "<dll_folder>\\Upscaled Art" in the staged copy, each file checked against its
    SHA-256. Returns the report's companion-file row (one for the folder)."""
    source = bundled(which)
    try:
        listing = json.loads((source / LISTING).read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise OSError(f"Upscaled Art: the bundled art is missing ({source}).") from exc
    target = staging / dll_folder / FOLDER
    if target.exists():
        shutil.rmtree(target)
    target.mkdir(parents=True)
    for name, entry in listing.items():
        data = (source / entry["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != entry["png_sha256"]:
            raise OSError(f"Upscaled Art: {entry['file']} is not the bundled file (SHA-256).")
        destination = target / entry["file"]
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
    shutil.copyfile(source / LISTING, target / LISTING)
    return [{"setting": "sharp_picture", "path": f"{dll_folder}/{FOLDER}", "action": "added",
             "pictures": len(listing)}]
