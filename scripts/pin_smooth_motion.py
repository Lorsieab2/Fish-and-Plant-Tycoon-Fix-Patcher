"""Pin the "Smooth Motion (60 fps)" setting into both manifests.

    python -X utf8 scripts/pin_smooth_motion.py

Run after rebuilding "Smooth Motion.dll" (scripts/build_ftfp_smooth_motion.ps1). It records each game's DLL by
size and SHA-256 as a loader tail ("loader_tail": src/ds_fish_loader.py, with_tails): the startup loader loads
it after the other companions (the tails go in the order of their setting ids, so after Sharp Picture.dll, which
starts Upscaled Art.dll) and the setting is left out of the executable pins, so no pin changes. Off by default,
and Owner's Defaults leaves it off too (src/tycoon_fix_patcher_gui.py, OWNERS_DEFAULTS_OFF).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTING = "smooth_motion"
DLL = "Smooth Motion.dll"
NAME = "Smooth Motion (60 fps)"

GAMES = {
    "fish": ("assets/fish_tycoon_smooth_motion", "Fish Tycoon Fix Patcher DLLs", "fish, the pointer"),
    "plant": ("assets/plant_tycoon_smooth_motion", "Plant Tycoon Fix Patcher DLLs", "the pointer"),
}


def entry(game: str) -> dict:
    source, folder, movers = GAMES[game]
    data = (ROOT / source / DLL).read_bytes()
    return {
        "id": SETTING,
        "name": NAME,
        "summary": f"Smoother movement: 60 pictures a second instead of 30. Between two of the game's frames one "
                   f"more is shown, with {movers} and anything else that moves drawn halfway. The game runs at "
                   "its normal speed.",
        "description": "The game still runs 30 times a second, exactly as before: only the picture is smoother. "
                       "While the game waits for its next frame, one more frame is drawn and shown halfway "
                       "between the two, with each moving picture halfway between where it was and where it is "
                       "going. Anything it cannot be sure of is drawn exactly where the game drew it: things that "
                       "appear, disappear or jump, overlapping pictures that do not move together, and anything "
                       "the game draws without its own picture drawing. Picture changes, such as a fin flapping, "
                       "keep the game's own pace. If the computer has no time for the extra frame, it is skipped. "
                       "Works with Sharp Full Screen Picture (every style) and the other patches. Off unless you "
                       "tick it (not in Default Patches or Owner's Defaults). Not yet seen in a running game. Runs "
                       "as a companion DLL the game loads at start, after the others; saves and game files are "
                       "unchanged.",
        "category": "main",
        "default": False,
        "companion": {"source": source, "loader_tail": DLL, "files": [
            {"path": DLL, "destination": f"{folder}/{DLL}", "size": len(data),
             "sha256": hashlib.sha256(data).hexdigest().upper()}]},
    }


def main() -> int:
    for game in GAMES:
        path = ROOT / "data" / f"{game}_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        ids = [s["id"] for s in manifest["settings"]]
        if SETTING in ids:
            manifest["settings"][ids.index(SETTING)] = entry(game)
        else:
            manifest["settings"].append(entry(game))
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{game}: pinned {DLL} (a loader tail; no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
