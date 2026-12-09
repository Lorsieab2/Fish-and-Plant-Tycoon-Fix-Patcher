"""Copies the 4x art made by scripts/build_upscaled_art.py (or the patcher's cache) into the patcher's bundled
assets, each PNG re-saved losslessly smaller (Pillow, optimize), with each file's SHA-256 in upscaled_art.json.

Usage: python scripts/bundle_upscaled_art.py <made art folder> fish|plant
Writes assets/<game>_tycoon_upscaled_art/ (the owner, 2026-12-09: "Bundle the upscaled art to save time").
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


def smaller(path: Path) -> bytes:
    data = path.read_bytes()
    image = Image.open(io.BytesIO(data))
    out = io.BytesIO()
    image.save(out, "PNG", optimize=True)
    small = out.getvalue()
    if len(small) >= len(data):
        return data
    if Image.open(io.BytesIO(small)).tobytes() != image.tobytes():   # lossless, checked
        raise SystemExit(f"re-save changed {path}")
    return small


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[2] not in ("fish", "plant"):
        raise SystemExit(__doc__)
    made, which = Path(sys.argv[1]), sys.argv[2]
    target = ROOT / "assets" / f"{which}_tycoon_upscaled_art"
    listing = json.loads((made / "upscaled_art.json").read_text(encoding="utf-8"))
    if target.exists():
        shutil.rmtree(target)
    names = sorted(listing)
    with ProcessPoolExecutor() as pool:
        results = list(pool.map(smaller, [made / listing[n]["file"] for n in names], chunksize=4))
    for name, data in zip(names, results):
        entry = listing[name]
        (target / entry["file"]).parent.mkdir(parents=True, exist_ok=True)
        (target / entry["file"]).write_bytes(data)
        entry["png_sha256"] = hashlib.sha256(data).hexdigest()
        entry["png_size"] = len(data)
    (target / "upscaled_art.json").write_text(json.dumps(listing, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    total = sum(e["png_size"] for e in listing.values())
    print(f"{which}: {len(names)} pictures, {total / 2**20:.0f} MB in {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
