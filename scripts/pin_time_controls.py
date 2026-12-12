"""Pin the "Time Controls" setting into both manifests.

    python -X utf8 scripts/pin_time_controls.py

Run after rebuilding the two "Time Controls.dll" (scripts/build_ftfp_time_controls.ps1). It records
assets/<game>_tycoon_time_controls/Time Controls.dll by size and SHA-256, copied to each game's
"<Game> Tycoon Fix Patcher DLLs" folder, as a loader tail ("loader_tail": src/ds_fish_loader.py,
with_tails): the startup loader loads it after every other companion, and the setting is left out of the
executable pins, so no combination needs a new pin.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SETTING_ID = "time_controls"
DLL_NAME = "Time Controls.dll"
FOLDERS = {"fish": "Fish Tycoon Fix Patcher DLLs", "plant": "Plant Tycoon Fix Patcher DLLs"}

SUMMARIES = {
    "fish": "A Time Controls... button in Options opens a small window to pause, resume and pick a speed: "
            "1/2, Normal and 2x, plus new 5x and 10x. Saves always hold Normal.",
    "plant": "A Time Controls... button in Options opens a small window to pause, resume and pick a speed: "
             "Slow, Normal and Fast (5x), plus a new 10x. Saves always hold Normal.",
}
DESCRIPTIONS = {
    "fish": (
        "The Main Menu's Options popup is a little taller, with a Time Controls... button under the Game Speed "
        "choices. It opens a small window with Pause and Resume and the speeds: the game's own 1/2, Normal and 2x, "
        "and two new ones, 5x and 10x (10x is the fastest the game can run). Research speeds up with the fish, "
        "as at 2x; customers and sales stay on real time. A save made at 5x or 10x holds Normal, and the speed "
        "you chose goes on after the save; loading a game always starts at Normal or the game's own speed, so "
        "time away from the game is never played at 5x or 10x. Time Warp plays its hours at Normal. Runs as a "
        "companion DLL the game loads at start, after the others."
    ),
    "plant": (
        "The Main Menu's Options screen gets a Time Controls... button beside Done. It opens a small window with "
        "Pause and Resume and the speeds: the game's own Slow, Normal and Fast (5x), and a new 10x (the fastest "
        "the game can run). The Space key still pauses and unpauses in the greenhouse, at any speed. A save made "
        "at 10x holds Normal, and 10x goes on after the save; loading a game always starts at the game's own "
        "speed, so time away from the game is never played at 10x. Time Warp plays its hours at Normal. Runs as "
        "a companion DLL the game loads at start, after the others."
    ),
}


def setting(game: str) -> dict:
    return {
        "id": SETTING_ID,
        "name": "Time Controls",
        "summary": SUMMARIES[game],
        "description": DESCRIPTIONS[game],
        "category": "main",
        "default": True,
        "separate_output": True,
    }


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def companion(game: str) -> dict:
    source = f"assets/{game}_tycoon_time_controls"
    data = (ROOT / source / DLL_NAME).read_bytes()
    return {"source": source, "loader_tail": DLL_NAME, "files": [
        {"path": DLL_NAME, "destination": f"{FOLDERS[game]}/{DLL_NAME}", "size": len(data), "sha256": sha256(data)},
    ]}


def pin(game: str) -> None:
    path = ROOT / "data" / f"{game}_manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    entry = setting(game)
    entry["companion"] = companion(game)
    ids = [s["id"] for s in manifest["settings"]]
    if SETTING_ID in ids:
        manifest["settings"][ids.index(SETTING_ID)] = entry
    else:
        manifest["settings"].append(entry)
    path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> int:
    for game in ("fish", "plant"):
        pin(game)
        print(f"{game}: pinned {DLL_NAME} (a loader tail; no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
