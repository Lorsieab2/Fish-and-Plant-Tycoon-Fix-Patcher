"""Pin the "Dead fish and brown/dead plant parts are colored blue" setting into both manifests.

    python -X utf8 scripts/pin_blue_dead.py

Run after rebuilding "Blue Dead Fish.dll" and "Blue Dead Plants.dll" (scripts/build_ftfp_blue_dead_fish.ps1,
scripts/build_ftfp_blue_dead_plant.ps1). It records each DLL by size and SHA-256 as a loader tail
("loader_tail": src/ds_fish_loader.py, with_tails): the startup loader loads it after the other
companions and the setting is left out of the executable pins, so no pin changes. Off by default.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTING_ID = "blue_dead"

GAMES = {
    "fish": ("assets/fish_tycoon_blue_dead", "Blue Dead Fish.dll", "Fish Tycoon Fix Patcher DLLs",
             "In Fish Tycoon a dead fish (a fish at health 0 stays in the tank until you throw it away) is drawn "
             "from the game's dead-fish pictures. With this setting those pictures get a bright blue overlay "
             "that follows the shape of the sprite, so a dead fish is easy to spot in every tank and everywhere "
             "else it is drawn. Living fish look exactly as before."),
    "plant": ("assets/plant_tycoon_blue_dead", "Blue Dead Plants.dll", "Plant Tycoon Fix Patcher DLLs",
              "In Plant Tycoon a dead branch or leaf, and every part of a dead plant, is drawn from the game's "
              "brown (dead) pictures. With this setting those pictures get a bright blue overlay that follows "
              "the shape of the sprite, in the greenhouses, the nursery, the selling screens, the pruning zoom "
              "and everywhere else they are drawn. Living parts look exactly as before. (The game draws no "
              "wilted flower or head differently: a dead plant draws no flowers at all.)"),
}


def entry(game: str) -> dict:
    source, dll, folder, what = GAMES[game]
    data = (ROOT / source / dll).read_bytes()
    return {
        "id": SETTING_ID,
        "name": "Dead fish and brown/dead plant parts are colored blue",
        "summary": "Clearly denotes dead fish and plants with a bright blue overlay.",
        "description": what + " Runs as a companion DLL the game loads at start; it changes nothing if the game's "
                       "code is not the stock code, and saves are unchanged.",
        "category": "main",
        "default": False,
        "separate_output": True,
        "companion": {"source": source, "loader_tail": dll, "files": [
            {"path": dll, "destination": f"{folder}/{dll}", "size": len(data),
             "sha256": hashlib.sha256(data).hexdigest().upper()}]},
    }


def main() -> int:
    for game in GAMES:
        path = ROOT / "data" / f"{game}_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        ids = [s["id"] for s in manifest["settings"]]
        if SETTING_ID in ids:
            manifest["settings"][ids.index(SETTING_ID)] = entry(game)
        else:
            manifest["settings"].append(entry(game))
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{game}: pinned {GAMES[game][1]} (a loader tail; no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
