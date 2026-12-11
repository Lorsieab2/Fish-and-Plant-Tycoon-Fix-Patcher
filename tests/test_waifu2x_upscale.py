"""src/waifu2x_upscale.py: 2x / 4x with transparency kept, one waifu2x run per step for all pictures.

waifu2x itself is replaced by a nearest-neighbour 2x stand-in (so these run anywhere); the last test runs the
real waifu2x when it is installed (WAIFU2X_EXE or Tools\\waifu2x) and is skipped otherwise.
"""
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import picture_image as pi  # noqa: E402
import waifu2x_upscale as w  # noqa: E402


def sprite() -> pi.Image:
    """10x10: a clear border of 2, a solid red 6x6 square inside."""
    img = pi.Image(10, 10)
    for y in range(2, 8):
        for x in range(2, 8):
            img.data[(y * 10 + x) * 4:(y * 10 + x) * 4 + 4] = bytes((200, 30, 30, 255))
    return img


def fake_run(calls):
    def run(exe, src, dst):
        calls.append(src)
        dst.mkdir(parents=True, exist_ok=True)
        for f in src.glob("*.png"):
            img = pi.Image.from_png(f.read_bytes())
            big = pi.Image(img.width * 2, img.height * 2)
            for y in range(big.height):
                for x in range(big.width):
                    s = ((y // 2) * img.width + x // 2) * 4
                    big.data[(y * big.width + x) * 4:(y * big.width + x) * 4 + 4] = img.data[s:s + 4]
            (dst / f.name).write_bytes(big.to_png())
    return run


class Waifu2xUpscaleTests(unittest.TestCase):
    def setUp(self):
        self.calls = []
        p1 = mock.patch.object(w, "_run_folder", fake_run(self.calls))
        p2 = mock.patch.object(w, "find_exe", lambda extra=None: Path("waifu2x.exe"))
        p1.start(); p2.start()
        self.addCleanup(p1.stop); self.addCleanup(p2.stop)

    def test_sizes_and_transparency_kept(self):
        for factor in (2, 4):
            out = w.upscale(sprite(), factor)
            self.assertEqual((out.width, out.height), (10 * factor, 10 * factor))
            a = out.data[3::4]
            self.assertEqual(a[0], 0)                                     # a clear corner stays clear
            c = (5 * factor) * out.width + 5 * factor
            self.assertEqual(a[c], 255)                                   # the middle stays solid
            self.assertEqual(tuple(out.data[c * 4:c * 4 + 3]), (200, 30, 30))
            for i, v in enumerate(a):                                     # no colour under clear pixels
                if v == 0:
                    self.assertEqual(bytes(out.data[i * 4:i * 4 + 3]), b"\0\0\0")

    def test_soft_transparency_keeps_its_strength(self):
        """A faint shadow (alpha 44, then 20) keeps its alpha; only clear-next-to-solid edges are steepened."""
        img = pi.Image(10, 10)
        for y in range(2, 8):
            for x in range(2, 8):
                img.data[(y * 10 + x) * 4:(y * 10 + x) * 4 + 4] = bytes((0, 0, 0, 44 if x < 5 else 20))
        out = w.upscale(img, 4)
        a = out.data[3::4]
        self.assertEqual(a[(4 * 4) * 40 + 3 * 4], 44)
        self.assertEqual(a[(4 * 4) * 40 + 6 * 4], 20)
        before = sum(img.data[3::4]) * 16
        self.assertAlmostEqual(sum(a) / before, 1.0, delta=0.05)

    def test_no_dark_fringe(self):
        out = w.upscale(sprite(), 4)
        for i, v in enumerate(out.data[3::4]):
            if 0 < v < 255:                                               # an edge pixel has the sprite's colour
                self.assertGreater(out.data[i * 4], 150)

    def test_one_run_per_step_for_every_picture(self):
        w.upscale_many({"a": sprite(), "b": sprite(), "c": sprite()}, 4)
        self.assertEqual(len(self.calls), 2)

    def test_opaque_picture_stays_opaque(self):
        img = pi.Image(4, 4, bytearray(b"\x10\x20\x30\xff" * 16))
        out = w.upscale(img, 2)
        self.assertEqual(set(out.data[3::4]), {255})

    def test_only_2_or_4(self):
        with self.assertRaises(pi.PictureError):
            w.upscale(sprite(), 3)


class PictureStudioTests(unittest.TestCase):
    """Picture Studio's "waifu2x 2x / 4x" sizes."""

    def setUp(self):
        self.calls = []
        p1 = mock.patch.object(w, "_run_folder", fake_run(self.calls))
        p2 = mock.patch.object(w, "find_exe", lambda extra=None: Path("waifu2x.exe"))
        p1.start(); p2.start()
        self.addCleanup(p1.stop); self.addCleanup(p2.stop)

    def test_sizes_offered_and_chosen(self):
        import picture_studio as ps
        self.assertEqual(ps.export_options("w2x2"), {"margin": pi.MARGIN, "waifu2x": 2})
        self.assertEqual(ps.export_options("w2x4", margin=False), {"margin": 0, "waifu2x": 4})
        self.assertEqual(ps.export_options("4x")["scale"], 4)

    def test_single_save_upscales(self):
        out = pi.export(sprite(), margin=0, waifu2x=4)
        self.assertEqual((out.width, out.height), (24, 24))               # cropped to the 6x6 square, then 4x

    def test_save_all_is_one_waifu2x_run_per_step(self):
        import tempfile
        import picture_studio as ps
        with tempfile.TemporaryDirectory() as tmp:
            saver = ps._Saver({"margin": 0, "waifu2x": 2})
            for n in range(3):
                saver.add(sprite(), Path(tmp) / "same.png", f"p{n}")       # same name: kept apart
            self.assertEqual(saver.finish(), [])
            self.assertEqual(sorted(f.name for f in Path(tmp).iterdir()),
                             ["same (2).png", "same (3).png", "same.png"])
            self.assertEqual(len(self.calls), 1)
            big = pi.Image.from_png((Path(tmp) / "same.png").read_bytes())
            self.assertEqual((big.width, big.height), (12, 12))


class MissingTests(unittest.TestCase):
    def test_missing_tool_is_a_picture_error(self):
        with mock.patch.dict(os.environ, {"WAIFU2X_EXE": ""}), \
                mock.patch.object(Path, "is_file", lambda self: False):
            with self.assertRaises(w.Waifu2xMissing):
                w.find_exe()


class RealWaifu2xTests(unittest.TestCase):
    def test_real_tool_4x(self):
        try:
            w.find_exe()
        except w.Waifu2xMissing:
            self.skipTest("waifu2x is not installed here")
        out = w.upscale(sprite(), 4)
        self.assertEqual((out.width, out.height), (40, 40))
        self.assertEqual(out.data[3], 0)
        self.assertEqual(out.data[(20 * 40 + 20) * 4 + 3], 255)


if __name__ == "__main__":
    unittest.main()
