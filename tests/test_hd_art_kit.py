"""picture_kit.hd_art (kit 7.3): the patcher's windows draw a picture from the shipped HD art (listing.json, format
"vvfp-hd-art-listing" v1) at k times the size; a mod-changed or unknown picture, or damaged art, never uses it."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from picture_image import Image  # noqa: E402
from picture_kit import hd_art  # noqa: E402


def solid(w, h, rgba_at):
    return Image(w, h, b"".join(bytes(rgba_at(x, y)) for y in range(h) for x in range(w)))


class HdArtTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        k, g = 2, 2
        # a 2 x 1 grid of 3 x 2 cells: HD cell c holds red = 10 + c, green = the HD texel's x inside the cell
        tw, th = 2 * (3 * k + 2 * g), 2 * k + 2 * g
        cell = lambda x, y: (10 + x // (3 * k + 2 * g), ((x % (3 * k + 2 * g)) - g) % 256, y, 255)
        grid = solid(tw, th, cell).to_png()
        whole = solid(8, 6, lambda x, y: (x, y, 7, 255)).to_png()
        self.src = b"original grid bytes"
        pictures = [
            {"file": "g.png", "source": "Images/g.png", "source_sha256": hashlib.sha256(self.src).hexdigest(),
             "scale": k, "kind": "grid", "logical_w": 6, "logical_h": 2, "texture_w": tw, "texture_h": th,
             "cell_w": 3, "cell_h": 2, "cols": 2, "rows": 1, "gutter": g,
             "png_sha256": hashlib.sha256(grid).hexdigest()},
            {"file": "w.png", "source": "Images/w.png", "source_sha256": "0" * 64, "scale": k, "kind": "whole",
             "logical_w": 4, "logical_h": 3, "texture_w": 8, "texture_h": 6, "gutter": 0,
             "png_sha256": hashlib.sha256(whole).hexdigest()},
        ]
        folder = self.tmp / "fish" / "2x"
        folder.mkdir(parents=True)
        (folder / "g.png").write_bytes(grid)
        (folder / "w.png").write_bytes(whole)
        (folder / hd_art.LISTING).write_text(json.dumps(
            {"format": hd_art.FORMAT, "version": 1, "game": "fish", "scale": k, "pictures": pictures}))

    def test_off_or_missing_is_none(self):
        self.assertIsNone(hd_art.open_hd_art(self.tmp, "fish", 0, Image))
        self.assertIsNone(hd_art.open_hd_art(self.tmp, "fish", 4, Image))
        self.assertIsNone(hd_art.open_hd_art(self.tmp, "plant", 2, Image))

    def test_whole_and_cells(self):
        art = hd_art.open_hd_art(self.tmp, "fish", 2, Image)
        self.assertEqual(art.scale, 2)
        w = art.picture("Images/w.png", (1, 1, 2, 1))
        self.assertEqual((w.width, w.height), (4, 2))
        self.assertEqual(w.data[:4], bytes((2, 2, 7, 255)))              # logical (1, 1) -> texel (2, 2)
        c1 = art.picture("Images/g.png", (3, 0, 3, 2))                     # exactly cell 1
        self.assertEqual((c1.width, c1.height), (6, 4))
        self.assertEqual(c1.data[:4], bytes((11, 0, 2, 255)))              # past the gutter, cell 1's first texel
        part = art.picture("Images/g.png", (4, 1, 1, 1))                   # inside cell 1
        self.assertEqual(part.data[:4], bytes((11, 2, 4, 255)))
        self.assertIsNone(art.picture("Images/g.png", (2, 0, 2, 2)))       # crosses two cells
        self.assertIsNone(art.picture("Images/none.png"))

    def test_changed_or_damaged_is_not_used(self):
        art = hd_art.open_hd_art(self.tmp, "fish", 2, Image)
        self.assertIsNotNone(art.picture("Images/g.png", (0, 0, 3, 2), source_bytes=self.src))
        self.assertIsNone(art.picture("Images/g.png", (0, 0, 3, 2), source_bytes=b"a mod's picture"))
        (self.tmp / "fish" / "2x" / "w.png").write_bytes(b"damaged")
        with self.assertRaises(OSError):
            hd_art.open_hd_art(self.tmp, "fish", 2, Image).picture("Images/w.png")


if __name__ == "__main__":
    unittest.main()
