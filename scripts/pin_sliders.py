"""Pin the Difficulty Sliders into the fish and plant manifests.

    python scripts/pin_sliders.py

Run after rebuilding "Difficulty Sliders.dll" (scripts/build_ftfp_fish_sliders.ps1 and
scripts/build_ftfp_plant_sliders.ps1). Each slider (src/difficulty_sliders.py) is a setting of its
own whose companion is that game's DLL, a loader tail ("loader_tail": src/ds_fish_loader.py,
with_tails): the startup loader loads it after the other companions and the settings are left out
of the executable pins, so no pin changes. The patcher writes "Difficulty Sliders.ini" beside it.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import difficulty_sliders as sliders  # noqa: E402

GAMES = {
    "fish": ("assets/fish_tycoon_sliders", "Fish Tycoon Fix Patcher DLLs"),
    "plant": ("assets/plant_tycoon_sliders", "Plant Tycoon Fix Patcher DLLs"),
}


def main() -> int:
    for game, (source, folder) in GAMES.items():
        path = ROOT / "data" / f"{game}_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        data = (ROOT / source / sliders.DLL_NAME).read_bytes()
        files = [{"path": sliders.DLL_NAME, "destination": f"{folder}/{sliders.DLL_NAME}", "size": len(data),
                  "sha256": hashlib.sha256(data).hexdigest().upper()}]
        for slider in sliders.game_sliders(game):
            entry = {
                "id": slider.setting_id,
                "name": slider.name,
                "summary": slider.summary,
                "description": slider.description,
                "category": "main",
                "default": False,
                "separate_output": True,
                "companion": {"source": source, "loader_tail": sliders.DLL_NAME, "files": files},
            }
            ids = [s["id"] for s in manifest["settings"]]
            if slider.setting_id in ids:
                manifest["settings"][ids.index(slider.setting_id)] = entry
            else:
                manifest["settings"].append(entry)
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{game}: pinned {sliders.DLL_NAME} for {len(sliders.game_sliders(game))} sliders (a loader tail; "
              "no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
