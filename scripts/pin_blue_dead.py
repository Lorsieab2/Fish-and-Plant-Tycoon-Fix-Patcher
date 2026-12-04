"""Pin the two "Dead fish and brown/dead plant parts are colored blue / red" settings into both manifests.

    python -X utf8 scripts/pin_blue_dead.py

Run after rebuilding "Blue Dead Fish.dll" and "Blue Dead Plants.dll" (scripts/build_ftfp_blue_dead_fish.ps1,
scripts/build_ftfp_blue_dead_plant.ps1). It records each DLL by size and SHA-256 as a loader tail
("loader_tail": src/ds_fish_loader.py, with_tails): the startup loader loads it after the other
companions and the settings are left out of the executable pins, so no pin changes. Both are off by default and
exclude each other (`conflicts_settings`); both use the same DLL, which reads "Dead Colour.ini" beside it (the
patcher writes it: src/fish_patcher.py, dead_colour_ini).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SETTINGS = {
    "blue_dead": ("blue", "pure blue", "red_dead"),
    "red_dead": ("red", "pure red", "blue_dead"),
}

GAMES = {
    "fish": ("assets/fish_tycoon_blue_dead", "Blue Dead Fish.dll", "Fish Tycoon Fix Patcher DLLs",
             "In Fish Tycoon a dead fish (a fish at health 0 stays in the tank until you throw it away) is drawn "
             "from the game's dead-fish pictures. With this setting every visible pixel of those pictures is "
             "painted %(what)s, keeping the sprite's own shape, so a dead fish is easy to spot in every tank and "
             "everywhere else it is drawn. Living fish look exactly as before."),
    "plant": ("assets/plant_tycoon_blue_dead", "Blue Dead Plants.dll", "Plant Tycoon Fix Patcher DLLs",
              "In Plant Tycoon a dead branch or leaf, and every part of a dead plant, is drawn from the game's "
              "brown (dead) pictures. With this setting every visible pixel of those pictures is painted %(what)s, "
              "keeping the sprite's own shape, in the greenhouses, the nursery, the selling screens, the pruning "
              "zoom and everywhere else they are drawn. Living parts look exactly as before. (The game draws no "
              "wilted flower or head differently: a dead plant draws no flowers at all.)"),
}


def entry(game: str, setting_id: str) -> dict:
    source, dll, folder, what = GAMES[game]
    colour, pure, other = SETTINGS[setting_id]
    data = (ROOT / source / dll).read_bytes()
    return {
        "id": setting_id,
        "name": f"Dead fish and brown/dead plant parts are colored {colour}",
        "summary": f"Clearly denotes dead fish and plants with a bright {colour} overlay.",
        "description": (what % {"what": pure + " (it keeps the sprite's own alpha)"})
                       + " Turning it on turns off the other colour setting. Runs as a companion DLL the game "
                       "loads at start, with the colour in Dead Colour.ini beside it; it changes nothing if the "
                       "game's code is not the stock code, and saves are unchanged.",
        "category": "main",
        "default": False,
        "separate_output": True,
        "conflicts_settings": [other],
        "companion": {"source": source, "loader_tail": dll, "files": [
            {"path": dll, "destination": f"{folder}/{dll}", "size": len(data),
             "sha256": hashlib.sha256(data).hexdigest().upper()}]},
    }


def main() -> int:
    for game in GAMES:
        path = ROOT / "data" / f"{game}_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        for setting_id in SETTINGS:
            ids = [s["id"] for s in manifest["settings"]]
            if setting_id in ids:
                manifest["settings"][ids.index(setting_id)] = entry(game, setting_id)
            else:
                manifest["settings"].append(entry(game, setting_id))
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{game}: pinned {GAMES[game][1]} (a loader tail; no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
