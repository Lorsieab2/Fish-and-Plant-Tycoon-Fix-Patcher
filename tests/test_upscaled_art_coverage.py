"""Upscaled Art covers every picture (the owner, 2026-12-09: "make sure every single graphic is upscaled from any
source"): every picture name in each game's executable and in every DLL the patcher ships, every picture file the
patcher installs, and every picture in the vanilla game folders has a 4x copy in the bundled art, exactly 4x its size.
The vanilla checks run when the vanilla games are on this PC (they are only read)."""
from __future__ import annotations

import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import upscaled_art as ua  # noqa: E402

VANILLA = Path(r"C:\Users\Owner\OneDrive\Desktop\LDW Desktop Games!! And Other Stuff\Current Modded LDW Games"
               r"\Vanilla Games")
GAMES = {"fish": ("Fish Tycoon", "Fish Tycoon.exe"), "plant": ("Plant Tycoon", "Plant Tycoon.exe")}
NAME = re.compile(rb"[A-Za-z0-9_ ()\-]+\.(?:png|bmp|jpg|jpeg|gif|tga)\b", re.I)


def listing(which: str) -> dict:
    return json.loads((ua.bundled(which) / ua.LISTING).read_text(encoding="utf-8"))


def _named(low: str, art: dict) -> bool:
    return low in art or f"images/{low}" in art or low.split("/")[-1] in art or f"images/{low.split('/')[-1]}" in art


def covered(name: str, art: dict) -> bool:
    """`name` has 4x art. Also counted: a name a DLL matches as an ending ("dead_Grid.png": every sheet ending so
    has art, and one must exist), and a name with one stray byte before it in the exe ("Cbubble_lg.png")."""
    low = name.lower().replace("\\", "/").lstrip("/")
    if _named(low, art) or _named(low[1:], art):
        return True
    return any(key.endswith(low) for key in art)


def names_in(data: bytes) -> set[str]:
    return {m.group().decode("ascii").strip() for m in NAME.finditer(data)}


class Coverage(unittest.TestCase):
    def test_every_picture_named_by_a_shipped_dll(self):
        for which in GAMES:
            art = listing(which)
            prefix = f"assets/{which}_tycoon_"
            missing = set()
            for dll in (ROOT / "assets").rglob("*.dll"):
                rel = dll.relative_to(ROOT).as_posix()
                shared = not rel.startswith(("assets/fish_", "assets/plant_"))
                if rel.startswith(prefix) or shared:
                    missing |= {f"{rel}: {n}" for n in names_in(dll.read_bytes()) if not covered(n, art)}
            self.assertEqual(sorted(missing), [], which)

    def test_every_picture_the_patcher_installs(self):
        for which in GAMES:
            art = listing(which)
            manifest = json.loads((ROOT / "data" / f"{which}_manifest.json").read_text(encoding="utf-8"))
            missing = [f["destination"] for s in manifest["settings"] for k in ("asset_merge", "companion")
                       if isinstance(s.get(k), dict) for f in s[k]["files"]
                       if str(f.get("destination", f["path"])).lower().endswith(ua.EXTENSIONS)
                       and not covered(str(f.get("destination", f["path"])), art)]
            self.assertEqual(missing, [], which)

    def test_every_entry_is_exactly_4x(self):
        for which in GAMES:
            for name, entry in listing(which).items():
                self.assertEqual(entry["upscaled"], [4 * entry["size"][0], 4 * entry["size"][1]], name)
                self.assertTrue((ua.bundled(which) / entry["file"]).is_file(), name)

    @unittest.skipUnless(VANILLA.is_dir(), "the vanilla games are not on this PC")
    def test_every_picture_of_the_vanilla_games(self):
        for which, (folder, exe) in GAMES.items():
            art = listing(which)
            game = VANILLA / folder
            named = {n for n in names_in((game / exe).read_bytes()) if not n.lower().startswith("%")}
            # names the executable holds for pictures no version of the game ships (not in the game, ft.dat, the
            # Steam assets or the patcher): the game never loads them, so there is nothing to upscale
            never_shipped = {"plant": {"Idea1.png", "MenuButtonMain.png", "SPLASH1_BG.JPG", "SPLASH2_BG.JPG",
                                       "SPLASH2_BG.jpg", "SPLASH3_BG.JPG", "SPLASH3_BG.bmp",
                                       "collection_jar_leaves.png", "idea2.png", "wheel-barrow.png"}}.get(which, set())
            files = {k.split("/")[-1] for k in ua.sources(game, which)}
            for name in never_shipped:
                self.assertNotIn(name.lower(), files, name)
            self.assertEqual(sorted(n for n in named - never_shipped if not covered(n, art)), [],
                             f"{which}: named by the exe")
            self.assertEqual(sorted(set(ua.sources(game, which)) - set(art)), [], f"{which}: files")


if __name__ == "__main__":
    unittest.main()
