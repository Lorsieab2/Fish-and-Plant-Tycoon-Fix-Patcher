"""Pin the "Sharp Full Screen Picture (AI 4K Filter)" setting into both manifests.

    python -X utf8 scripts/pin_sharp_picture.py

Run after rebuilding the two "Sharp Picture.dll" (scripts/build_ftfp_sharp_picture.ps1). It records
assets/<game>_tycoon_sharp_picture/Sharp Picture.dll by size and SHA-256, copied to "<Game> Fix Patcher DLLs", as a
loader tail ("loader_tail": src/ds_fish_loader.py, with_tails; src/fish_patcher.py, build_executable): the startup
loader loads it after every other companion, and the setting is left out of the executable pins, so no combination
needs a new pin. Off by default, as in the Virtual Villagers and Virtual Families patchers; Owner's Defaults ticks
it (src/tycoon_fix_patcher_gui.py, OWNERS_DEFAULTS_OFF does not hold it).
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SETTING_ID = "sharp_picture"
DLL_NAME = "Sharp Picture.dll"
UPSCALED_ART_DLL = "Upscaled Art.dll"
NAME = "Sharp Full Screen Picture (AI 4K Filter)"

COMMON = (
    "An AI filter made for these games (the AI 4K Filter; no art is replaced), the one the Virtual Villagers and "
    "Virtual Families patchers use: an edge-directed 2x scaler (twice, 4x, when the picture is shown more than "
    "twice its size), then a Catmull-Rom fit to the window, drawn by the graphics card (Direct3D 9). When the "
    "computer's graphics cannot keep up, it switches to a lighter version of the filter by itself. If the graphics "
    "card cannot run it, the game draws its picture as before. At the game's own size, 800x600, nothing changes. "
    "Not yet seen in a running game (checked with the game's own drawing code and the filter's reference). Runs as "
    "a companion DLL the game loads at start, after the others; saves and game files are unchanged."
)

SETTINGS = {
    "fish": {
        "id": SETTING_ID,
        "name": NAME,
        "summary": "Draws the game's picture sharp at the window's own size, up to 4K: smooth, crisp edges and text "
                   "instead of blurred, when the window is maximized, resized or shows the screensaver.",
        "description": (
            "Whenever Maximizable window shows the picture bigger or smaller than 800x600 (a maximized or resized "
            "window, the screensaver), the picture is drawn with the sharp filter instead of Windows' smoothing, "
            "in the same place with the same black bars, so every click lands where it did. Needs Maximizable "
            "window (full screen is a real 800x600 screen mode in Fish Tycoon, so it is not changed). " + COMMON
        ),
        "category": "main",
        "default": False,
        "separate_output": True,
        "requires_settings": ["maximizable_window"],
    },
    "plant": {
        "id": SETTING_ID,
        "name": NAME,
        "summary": "Draws the game's picture sharp at your screen's own size, up to 4K: smooth, crisp edges and text "
                   "instead of blocky, in full screen and in a maximized or resized window.",
        "description": (
            "Whenever the window is not 800x600 (full screen, maximized or resized), the picture is drawn with "
            "the sharp filter instead of the game's blocky stretch. It keeps its shape with black bars at the "
            "sides, or fills the whole window if you choose stretch (the Settings... button). The mouse is not "
            "changed: every click lands where it did. " + COMMON
        ),
        "category": "main",
        "default": False,
        "separate_output": True,
    },
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def companion(game: str) -> dict:
    source = f"assets/{game}_tycoon_sharp_picture"
    folder = f"{'Fish' if game == 'fish' else 'Plant'} Tycoon Fix Patcher DLLs"
    files = []
    # "Upscaled Art.dll" (the Picture tab's Upscaled Art) ships beside it; Sharp Picture.dll starts it only for
    # "Style=upscaled-art" (native/common/sharp_picture.h, sp_start_upscaled_art)
    for name in (DLL_NAME, UPSCALED_ART_DLL):
        data = (ROOT / source / name).read_bytes()
        files.append({"path": name, "destination": f"{folder}/{name}", "size": len(data), "sha256": sha256(data)})
    return {"source": source, "loader_tail": DLL_NAME, "files": files}


def main() -> int:
    for game, setting in SETTINGS.items():
        path = ROOT / "data" / f"{game}_manifest.json"
        manifest = json.loads(path.read_text(encoding="utf-8"))
        entry = dict(setting)
        entry["companion"] = companion(game)
        ids = [s["id"] for s in manifest["settings"]]
        if SETTING_ID in ids:
            manifest["settings"][ids.index(SETTING_ID)] = entry
        else:
            manifest["settings"].append(entry)
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"{game}: pinned {DLL_NAME} (a loader tail; no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
