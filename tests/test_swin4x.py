"""picture_kit/swin4x.py: the one-pass 4x upscaler (swin_unet art scale4x) and its block repair.

The model is stood in for by a fake session (bilinear 4x of each tile, with deliberate damage) so these run anywhere;
the last test runs the real model when it is installed (WAIFU2X_SWIN_ONNX or tools\\waifu2x\\swin_unet\\art) and is
skipped otherwise."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import picture_image as pi  # noqa: E402
from picture_kit import swin4x  # noqa: E402


class FakeSession:
    """Nearest 4x of the tile's middle (the model's output: 4 x (tile - 16)), optionally damaged."""
    def __init__(self, damage: bool = False):
        self.damage, self.calls = damage, 0

    def run(self, names, feeds):
        self.calls += 1
        x = feeds["x"]
        assert x.dtype == np.float32 and x.ndim == 4 and x.shape[1] == 3
        assert x.shape[2] == swin4x.TILE and x.shape[3] == swin4x.TILE
        mid = x[:, :, swin4x.CONTEXT:-swin4x.CONTEXT, swin4x.CONTEXT:-swin4x.CONTEXT]
        y = mid.repeat(4, axis=2).repeat(4, axis=3)
        if self.damage:
            y = y.copy()
            y[:, :, ::8, :] = 1.0 - y[:, :, ::8, :]       # every other block's top row inverted
        return [y]


def picture(w, h, f):
    img = pi.Image(w, h)
    for y in range(h):
        for x in range(w):
            img.data[(y * w + x) * 4:(y * w + x) * 4 + 4] = bytes(f(x, y))
    return img


def arr(img):
    return np.frombuffer(bytes(img.data), np.uint8).reshape(img.height, img.width, 4)


class Swin4xTests(unittest.TestCase):
    def test_tile_size_is_the_sites(self):
        self.assertEqual((swin4x.TILE - 16) % 12, 0)
        self.assertEqual((swin4x.TILE - 16) % 16, 0)

    def test_opaque_picture_4x_exact_and_tiled(self):
        img = picture(300, 70, lambda x, y: (x % 256, y * 3, 77, 255))      # wider than one tile
        s = FakeSession()
        big = swin4x.upscale_array(s, img)
        self.assertEqual(big.shape, (280, 1200, 4))
        self.assertTrue((big[::4, ::4] == arr(img)).all())
        self.assertEqual(s.calls, 2)

    def test_transparency_kept_soft_alpha_keeps_its_strength(self):
        def f(x, y):
            if 2 <= x < 8 and 2 <= y < 8:
                return (0, 0, 0, 44 if x < 5 else 20)                      # a faint shadow
            if 10 <= x < 16 and 2 <= y < 8:
                return (200, 30, 30, 255)                                  # a solid sprite
            return (0, 0, 0, 0)
        img = picture(18, 10, f)
        big = swin4x.upscale_array(FakeSession(), img)
        self.assertEqual(big.shape, (40, 72, 4))
        a = big[..., 3]
        self.assertEqual(a[16, 12], 44)
        self.assertEqual(a[16, 24], 20)
        self.assertEqual(tuple(big[16, 52]), (200, 30, 30, 255))
        self.assertTrue((big[a == 0][:, :3] == 0).all())                   # no colour under clear pixels

    def test_repair_makes_every_block_pass(self):
        img = picture(40, 30, lambda x, y: ((x * 37) % 256, (y * 53) % 256, (x * y) % 256, 255 if x < 30 else 90))
        big = swin4x.upscale_array(FakeSession(damage=True), img)
        src = arr(img).copy()
        self.assertTrue(swin4x._bad_blocks(big, src)[0].any())             # the damage fails the check
        fixed, moved, replaced = swin4x.repair(big, src)
        self.assertFalse(swin4x._bad_blocks(fixed, src)[0].any())
        self.assertGreater(moved + replaced, 0)

    def test_repair_leaves_good_art_alone(self):
        img = picture(12, 12, lambda x, y: (x * 20, y * 20, 100, 255))
        big = swin4x.upscale_array(FakeSession(), img)
        before = big.copy()
        _, moved, replaced = swin4x.repair(big, arr(img).copy())
        self.assertEqual((moved, replaced), (0, 0))
        self.assertTrue((big == before).all())

    def test_real_model(self):
        try:
            model = swin4x.find_model()
            import onnxruntime  # noqa: F401
        except (swin4x.ModelMissing, ImportError):
            self.skipTest("the swin_unet model is not installed")
        img = picture(20, 16, lambda x, y: (x * 12, y * 15, 128, 255 if (x - 10) ** 2 + (y - 8) ** 2 < 40 else 0))
        stats = {}
        out = swin4x.upscale_many({"p": img}, 4, model, stats)["p"]
        self.assertEqual((out.width, out.height), (80, 64))
        self.assertFalse(swin4x._bad_blocks(arr(out).copy(), arr(img).copy())[0].any())


if __name__ == "__main__":
    unittest.main()
