"""Upscaled Art: every picture of the game (and every picture the patcher adds) made 4x bigger by waifu2x (the picture
kit, src/picture_kit/upscaled_art.py). Developer PC only: waifu2x-ncnn-vulkan in tools\\waifu2x or $WAIFU2X_EXE.

Usage: python scripts/build_upscaled_art.py <vanilla game folder> fish|plant <output folder>

Then: python scripts/bundle_upscaled_art.py <output folder> fish|plant. The game folder is only read; an output
folder from an earlier run is brought up to date (pictures whose source did not change are kept).
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import upscaled_art  # noqa: E402


def main() -> int:
    if len(sys.argv) != 4 or sys.argv[2] not in ("fish", "plant"):
        raise SystemExit(__doc__)
    listing = upscaled_art.build(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]), lambda t: print(t, flush=True))
    print(f"{len(listing)} pictures in {sys.argv[3]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
