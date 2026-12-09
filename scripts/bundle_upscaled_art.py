"""Copies the 4x art made by scripts/build_upscaled_art.py into the patcher's bundled assets, each PNG re-saved
losslessly smaller, with each file's SHA-256 in upscaled_art.json (the picture kit's bundle; needs Pillow).

Usage: python scripts/bundle_upscaled_art.py <made art folder> fish|plant
Writes assets/<game>_tycoon_upscaled_art/ (the owner, 2026-12-09: "Bundle the upscaled art to save time").
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from picture_kit import upscaled_art as kit  # noqa: E402


def main() -> int:
    if len(sys.argv) != 3 or sys.argv[2] not in ("fish", "plant"):
        raise SystemExit(__doc__)
    target = ROOT / "assets" / f"{sys.argv[2]}_tycoon_upscaled_art"
    listing = kit.bundle(Path(sys.argv[1]), target)
    total = sum(e["png_size"] for e in listing.values())
    print(f"{sys.argv[2]}: {len(listing)} pictures, {total / 2**20:.0f} MB in {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
