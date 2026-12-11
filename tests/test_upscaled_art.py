"""Upscaled Art (src/upscaled_art.py): the 4x art made from the player's game, cached, copied into the patched copy.
waifu2x is stood in for by nearest-neighbour 2x (no GPU needed)."""
from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import fish_patcher  # noqa: E402
import picture_image as pi  # noqa: E402
import upscaled_art as ua  # noqa: E402
import waifu2x_upscale  # noqa: E402


def png(w: int, h: int) -> bytes:
    img = pi.Image(w, h)
    for i in range(w * h):
        img.data[4 * i:4 * i + 4] = bytes((200, 100, 50, 255))
    return img.to_png()


def fake_many(pictures: dict, factor: int) -> dict:
    out = {}
    for k, img in pictures.items():
        big = pi.Image(img.width * factor, img.height * factor)
        for y in range(big.height):
            for x in range(big.width):
                s = 4 * ((y // factor) * img.width + x // factor)
                big.data[4 * (y * big.width + x):4 * (y * big.width + x) + 4] = img.data[s:s + 4]
        out[k] = big
    return out


class UpscaledArtTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.calls = []
        patch = mock.patch.object(waifu2x_upscale, "upscale_many",
                                  lambda p, f: self.calls.append(len(p)) or fake_many(p, f))
        patch.start()
        self.addCleanup(patch.stop)
        # a patcher with no settings of its own (its pictures: test_upscaled_art_coverage.py)
        (self.tmp / "data").mkdir()
        (self.tmp / "data" / "fish_manifest.json").write_text('{"settings": []}', encoding="utf-8")
        root = mock.patch.object(ua, "ROOT", self.tmp)
        root.start()
        self.addCleanup(root.stop)
        self.fish = self.tmp / "Fish Tycoon"
        (self.fish / "Assets").mkdir(parents=True)
        (self.fish / "Images").mkdir()
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("Tank_grid.PNG", png(8, 4))
            z.writestr("__MACOSX/._x.png", b"junk")
            z.writestr("readme.txt", b"no")
        (self.fish / "Assets" / "ft.dat").write_bytes(buf.getvalue())
        (self.fish / "Images" / "Loose.png").write_bytes(png(3, 3))
        (self.fish / "icon.bmp").write_bytes(b"BM not a picture")                # unreadable: left to the game

    def test_a_picture_the_patcher_replaces_is_the_patchers(self):
        # Plant Tycoon's new flowers: the patcher installs its own flowers64x64_grid.png over the game's
        (self.tmp / "mine" / "Images").mkdir(parents=True)
        (self.tmp / "mine" / "Images" / "Loose.png").write_bytes(png(5, 5))
        (self.tmp / "mine" / "Images" / "Extra.png").write_bytes(png(2, 2))
        manifest = {"settings": [{"id": "x", "asset_merge": {"source": "mine", "files": [
            {"path": "Images/Loose.png", "destination": "Images/Loose.png"},
            {"path": "Images/Extra.png", "destination": "Images/Extra.png"}]}}]}
        (self.tmp / "data" / "fish_manifest.json").write_text(__import__("json").dumps(manifest), encoding="utf-8")
        found = ua.sources(self.fish, "fish")
        self.assertEqual(found["images/loose.png"], png(5, 5))
        self.assertEqual(found["images/extra.png"], png(2, 2))

    def test_sources_and_build(self):
        self.assertEqual(sorted(ua.sources(self.fish, "fish")), ["icon.bmp", "images/loose.png", "tank_grid.png"])
        listing = ua.build(self.fish, "fish", self.tmp / "cache")
        self.assertEqual(listing["tank_grid.png"]["upscaled"], [32, 16])     # exactly 4x: sprite grids stay exact
        self.assertEqual(listing["images/loose.png"]["file"], "images/loose.png.png")
        self.assertTrue((self.tmp / "cache" / "images" / "loose.png.png").is_file())
        self.assertEqual(self.calls, [2])
        ua.build(self.fish, "fish", self.tmp / "cache")                     # cached: no waifu2x
        self.assertEqual(self.calls, [2])
        (self.fish / "Images" / "Loose.png").write_bytes(png(5, 5))         # changed picture: redone alone
        listing = ua.build(self.fish, "fish", self.tmp / "cache")
        self.assertEqual(self.calls, [2, 1])
        self.assertEqual(listing["images/loose.png"]["upscaled"], [20, 20])

    def test_install_only_for_upscaled_art(self):
        manifest = json.loads((ROOT / "data" / "fish_manifest.json").read_text(encoding="utf-8"))
        staging = self.tmp / "staging"
        bundle = self.tmp / "bundle"
        listing = ua.build(self.fish, "fish", bundle)
        for entry in listing.values():
            entry["png_sha256"] = __import__("hashlib").sha256((bundle / entry["file"]).read_bytes()).hexdigest()
        (bundle / ua.LISTING).write_text(json.dumps(listing), encoding="utf-8")
        with mock.patch.object(ua, "bundled", lambda which: bundle):
            with mock.patch.object(fish_patcher, "UPSCALED_ART_HIDDEN", True):      # hidden (v1.0.33): never
                self.assertEqual(fish_patcher.install_upscaled_art(manifest, {"sharp_picture"}, staging,
                                                                   "upscaled-art", self.fish, "fish"), [])
            hide = mock.patch.object(fish_patcher, "UPSCALED_ART_HIDDEN", False)   # shown: installed as before
            hide.start()
            self.addCleanup(hide.stop)
            for style in (None, "ai-4k", "pixel-sharp"):
                self.assertEqual(fish_patcher.install_upscaled_art(manifest, {"sharp_picture"}, staging, style,
                                                                   self.fish, "fish"), [])
            self.assertEqual(fish_patcher.install_upscaled_art(manifest, set(), staging, "upscaled-art",
                                                               self.fish, "fish"), [])
            rows = fish_patcher.install_upscaled_art(manifest, {"sharp_picture"}, staging, "upscaled-art",
                                                     self.fish, "fish")
            self.assertEqual(rows[0]["path"], "Fish Tycoon Fix Patcher DLLs/Upscaled Art")
            art = staging / rows[0]["path"]
            self.assertTrue((art / "tank_grid.png.png").is_file())
            self.assertTrue((art / ua.LISTING).is_file())
            self.assertFalse((self.fish / "Fish Tycoon Fix Patcher DLLs").exists())   # the game folder is only read
            (bundle / "tank_grid.png.png").write_bytes(b"changed")                    # a damaged bundle: refused
            with self.assertRaises(OSError):
                fish_patcher.install_upscaled_art(manifest, {"sharp_picture"}, staging, "upscaled-art",
                                                  self.fish, "fish")

    def test_the_art_ships_and_waifu2x_does_not(self):
        """The owner (2026-12-09): "Bundle the upscaled art ... Dont bundle the upscaler just the art itself"."""
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_release
        files = build_release.upscaled_art_files()
        for which, least in (("fish", 250), ("plant", 240)):
            folder = f"assets/{which}_tycoon_upscaled_art"
            self.assertIn(f"{folder}/upscaled_art.json", files)
            listing = json.loads((ROOT / folder / "upscaled_art.json").read_text(encoding="utf-8"))
            self.assertGreaterEqual(len(listing), least)
            for entry in listing.values():
                self.assertEqual(entry["upscaled"], [4 * entry["size"][0], 4 * entry["size"][1]])
                self.assertIn(f"{folder}/{entry['file']}", files)
        self.assertFalse(any(name.startswith("tools/") for name in build_release.FILES + files))

if __name__ == "__main__":
    unittest.main()
