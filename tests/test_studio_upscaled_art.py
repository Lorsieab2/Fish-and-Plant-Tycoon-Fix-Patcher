"""Picture Studio's Upscaled Art 4x (the owner, 2026-12-09: "make sure picture studio can have the upscaled art
too"): pictures drawn 4x from the patcher's bundled 4x game art, laid out exactly as the game lays them out."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import picture_image as pi          # noqa: E402
import picture_studio as ps         # noqa: E402


class _Source:
    def __init__(self, files):
        self.files = files

    def read(self, name):
        return self.files.get(name)


def _solid(w, h, rgba):
    image = pi.Image(w, h)
    image.data[:] = bytes(rgba) * (w * h)
    return image


class StudioUpscaledArtTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        art = self.root / "assets" / "fish_tycoon_upscaled_art"
        art.mkdir(parents=True)
        # a 2-cell sheet; its 4x art paints the second cell blue, which game-size art cannot be enlarged into
        big = _solid(16, 8, (255, 0, 0, 255))
        for y in range(8):
            for x in range(8, 16):
                big.data[(y * 16 + x) * 4:(y * 16 + x) * 4 + 4] = bytes((0, 0, 255, 255))
        (art / "sheet.png").write_bytes(big.to_png())
        (art / "upscaled_art.json").write_text(json.dumps({"sheet.png": {"file": "sheet.png"}}), encoding="utf-8")
        self.patch = mock.patch.object(pi, "__file__", str(self.root / "src" / "picture_image.py"))
        self.patch.start()
        self.sheets = pi.Sheets(_Source({"sheet.png": _solid(4, 2, (255, 0, 0, 255)).to_png(),
                                         "loose.png": _solid(3, 3, (0, 255, 0, 255)).to_png()}))

    def tearDown(self):
        self.patch.stop()
        self.tmp.cleanup()

    def test_cells_come_from_the_4x_art_at_4x_their_place(self):
        plan = [pi.Draw("sheet.png", 2, 1, 1, 5, 7)]
        small = pi.render_plan(self.sheets, plan)
        with pi.upscaled_art("fish"):
            big = pi.render_plan(self.sheets, plan)
        self.assertEqual((small.width, small.height), (2, 2))
        self.assertEqual((big.width, big.height), (8, 8))
        self.assertEqual(big.pixel(3, 3), (0, 0, 255, 255))          # the 4x art's own pixels
        self.assertEqual(pi.upscaling(), 1)                            # off again after the with

    def test_art_too_big_to_decode_is_left_and_the_cell_enlarged(self):
        import json
        from picture_kit import studio
        listing = self.root / "assets" / "fish_tycoon_upscaled_art" / "upscaled_art.json"
        listing.write_text(json.dumps({"sheet.png": {"file": "sheet.png", "upscaled": [16, 8]}}), encoding="utf-8")
        with mock.patch.object(studio, "MAX_PIXELS", 100), pi.upscaled_art("fish"):
            big = pi.render_plan(self.sheets, [pi.Draw("sheet.png", 2, 1, 1, 0, 0)])
        self.assertEqual((big.width, big.height), (8, 8))
        self.assertEqual(big.pixel(3, 3), (255, 0, 0, 255))          # the game's own cell, not the blue art

    def test_a_picture_without_4x_art_is_enlarged(self):
        with pi.upscaled_art("fish"):
            big = pi.render_plan(self.sheets, [pi.Draw("loose.png", 1, 1, 0, 0, 0)])
        self.assertEqual((big.width, big.height), (12, 12))
        self.assertEqual(big.pixel(6, 6)[1], 255)

    def test_the_size_choice(self):
        options = ps.export_options(ps.UPSCALED_ART_SIZE)
        self.assertTrue(options["upscaled_art"])
        self.assertEqual(options["margin"], pi.MARGIN * pi.UPSCALE)
        self.assertNotIn("scale", options)


if __name__ == "__main__":
    unittest.main()
