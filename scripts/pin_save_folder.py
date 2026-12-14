"""Pin the "Custom save folder" setting into both manifests.

    python -X utf8 scripts/pin_save_folder.py

Run after rebuilding "FTFP Save Folder.dll" (scripts/build_ftfp_save_folder.ps1). It records
assets/save_folder/FTFP Save Folder.dll by size and SHA-256, copied to each game's
"<Game> Tycoon Fix Patcher DLLs" folder. Its companion is a loader tail that the startup loader loads
FIRST (src/ds_fish_loader.py, HEAD_EXPORTS), so it is left out of the executable pins like every tail
and no combination needs a new pin.

The DLL is the Virtual Villagers Fun Patcher's native/vvfp_save_folder/ byte for byte (the owner's
"Full coverage" decision, 2026-12-11: one approach in every patcher). With no folder chosen it changes
nothing.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import ds_fish_loader  # noqa: E402

SOURCE = "assets/save_folder"
SETTING_ID = ds_fish_loader.SAVE_FOLDER_SETTING
DLL_NAME = ds_fish_loader.SAVE_FOLDER_DLL
FOLDERS = {"fish": "Fish Tycoon Fix Patcher DLLs", "plant": "Plant Tycoon Fix Patcher DLLs"}
TITLES = {"fish": "Fish Tycoon", "plant": "Plant Tycoon"}


def setting(game: str) -> dict:
    title = TITLES[game]
    return {
        "id": SETTING_ID,
        "name": "Custom save folder",
        "summary": "Lets this copy keep its saves in a folder you choose on the Tools tab (Save Folder...). "
                   "Documents until you choose one.",
        "description": (
            f"Lets this copy of {title} save somewhere other than Documents: choose the folder on the Tools "
            "tab, Save Folder..., with the game closed; it applies from the next game start, with no patching "
            "again. The game still makes its own LDW save folder inside the one you choose. Everything in the save folder in use is copied there first and checked; your saves in "
            "Documents are never moved or deleted. If the chosen folder can't be used when the game starts, "
            "the game saves in Documents as usual and tells you once. Runs as a companion DLL the game loads "
            "at start, before the others; with no folder chosen it changes nothing."
        ),
        "category": "main",
        "default": True,
        "separate_output": True,
    }


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().upper()


def companion(game: str) -> dict:
    data = (ROOT / SOURCE / DLL_NAME).read_bytes()
    return {"source": SOURCE, "loader_tail": DLL_NAME, "files": [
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
        print(f"{game}: pinned {DLL_NAME} (loaded first; no executable pins change)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
