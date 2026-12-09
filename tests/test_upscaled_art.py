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

    def test_sources_and_build(self):
        self.assertEqual(sorted(ua.sources(self.fish, "fish")), ["images/loose.png", "tank_grid.png"])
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
        with mock.patch.object(ua, "CACHE", self.tmp / "cache"):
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
        self.assertFalse((self.fish / "Fish Tycoon Fix Patcher DLLs").exists())     # the game folder is only read

    def test_waifu2x_ships_with_the_patcher(self):
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_release
        for name in ("waifu2x-ncnn-vulkan.exe", "vcomp140.dll", "LICENSE", "models-cunet/noise0_scale2.0x_model.bin",
                     "models-cunet/noise0_scale2.0x_model.param"):
            self.assertIn(f"tools/waifu2x/{name}", build_release.FILES)
            self.assertTrue((ROOT / "tools" / "waifu2x" / name).is_file())
        with mock.patch.dict("os.environ", {"WAIFU2X_EXE": ""}):
            self.assertEqual(waifu2x_upscale.find_exe().parent, (ROOT / "tools" / "waifu2x").resolve())


if __name__ == "__main__":
    unittest.main()
