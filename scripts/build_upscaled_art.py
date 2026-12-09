"""Upscaled Art: every picture of the game made 4x bigger by waifu2x (2x, then 2x again), transparency kept
(src/waifu2x_upscale.py). Sprite sheets stay exact: 4x is a whole number, so every cell lands at 4x its place.

Usage: python scripts/build_upscaled_art.py <vanilla game folder> fish|plant <output folder>

Fish Tycoon's pictures are in Assets\\ft.dat (a zip) and Images\\; Plant Tycoon's in Images\\. Each output picture is
a PNG named as the game names it (lower case, "/" separators, ".png" added after the original name), listed in
upscaled_art.json with its original and new size. The game folder is only read.
"""
from __future__ import annotations

import json
import sys
import time
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import picture_formats  # noqa: E402
import picture_image as pi  # noqa: E402
import waifu2x_upscale  # noqa: E402

EXTENSIONS = (".png", ".bmp", ".jpg", ".jpeg")
BATCH = 80                     # pictures per waifu2x run (memory); each run costs ~20 s to start


def sources(game: Path, which: str) -> dict:
    """{game name: bytes} for every picture."""
    out = {}
    if which == "fish":
        with zipfile.ZipFile(game / "Assets" / "ft.dat") as archive:
            for name in archive.namelist():
                low = name.lower()
                if low.endswith(EXTENSIONS) and not low.startswith("__macosx"):
                    out[low.replace("\\", "/")] = archive.read(name)
    images = game / "Images"
    for path in images.rglob("*"):
        if path.suffix.lower() in EXTENSIONS:
            out.setdefault("images/" + path.relative_to(images).as_posix().lower(), path.read_bytes())
    return out


def main() -> int:
    if len(sys.argv) != 4 or sys.argv[2] not in ("fish", "plant"):
        raise SystemExit(__doc__)
    game, which, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    listing_path = out / "upscaled_art.json"
    listing = json.loads(listing_path.read_text(encoding="utf-8")) if listing_path.exists() else {}
    todo = {}
    for name, data in sorted(sources(game, which).items()):
        if name in listing and (out / listing[name]["file"]).exists():
            continue                                     # done in an earlier run
        try:
            todo[name] = picture_formats.decode(name, data)
        except Exception as exc:                         # a picture this reader cannot read: left to the game
            print(f"skipped {name}: {exc}")
    names = list(todo)
    print(f"{len(names)} pictures to upscale ({len(listing)} already done)")
    for start in range(0, len(names), BATCH):
        chunk = {n: todo[n] for n in names[start:start + BATCH]}
        t = time.time()
        big = waifu2x_upscale.upscale_many(chunk, 4)
        for name, image in big.items():
            file = name + ".png"
            (out / file).parent.mkdir(parents=True, exist_ok=True)
            (out / file).write_bytes(image.to_png())
            listing[name] = {"file": file, "size": [chunk[name].width, chunk[name].height],
                             "upscaled": [image.width, image.height]}
        listing_path.write_text(json.dumps(listing, indent=1, sort_keys=True), encoding="utf-8")
        print(f"{min(start + BATCH, len(names))}/{len(names)} done ({time.time() - t:.0f} s)", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
