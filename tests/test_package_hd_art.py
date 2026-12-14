"""src/package_hd_art.py: BC3 copies made from the committed PNGs, and the patch-time install (only pictures whose
game file is the one the art was made from; index.txt for the DLL)."""
from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

import package_hd_art  # noqa: E402

try:   # the BC3 encoder's (the build PC has it; CI does not)
    import numpy  # noqa: F401
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class PackageHdArtTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.art, self.game, self.dest = base / "art", base / "game", base / "dest"
        (self.game / "Images").mkdir(parents=True)
        self.art.mkdir()
        pictures = []
        for name, size, kind in (("bg.png", 512, "whole"), ("face.png", 16, "whole"), ("gone.png", 16, "whole"),
                                 ("modded.png", 16, "whole")):
            source = f"Images/{name}"
            original = b"original " + name.encode()
            if name != "gone.png":
                (self.game / "Images" / name).write_bytes(b"a mod's picture" if name == "modded.png" else original)
            file = source.replace("/", "__") + ".png"
            Image.frombytes("RGBA", (size * 2, size * 2), os.urandom(size * size * 16)).save(self.art / file)
            pictures.append({"file": file, "source": source, "source_sha256": _sha(original), "scale": 2,
                             "kind": kind, "logical_w": size, "logical_h": size, "texture_w": size * 2,
                             "texture_h": size * 2, "gutter": 0, "cell_w": size, "cell_h": size, "cols": 1, "rows": 1,
                             "png_sha256": _sha((self.art / file).read_bytes())})
        listing = {"format": package_hd_art.FORMAT, "version": 1, "game": "vv1", "scale": 2, "pictures": pictures}
        (self.art / "listing.json").write_text(json.dumps(listing), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    @unittest.skipUnless(HAS_NUMPY, "the BC3 encoder needs numpy")
    def test_bc3_made_once_and_records_its_png(self) -> None:
        self.assertEqual(package_hd_art.make_bc3(self.art)["made"], 1)
        dds = self.art / "bc3" / "Images__bg.png.dds"
        listing = package_hd_art.read_listing(self.art)
        self.assertEqual(package_hd_art.dds_png_sha256(dds), listing["pictures"][0]["png_sha256"])
        self.assertEqual(dds.stat().st_size, 128 + (1024 // 4) ** 2 * 16)
        self.assertEqual(package_hd_art.make_bc3(self.art), {"made": 0, "kept": 1, "worst_mean_error": 0.0})
        shipped = {p.relative_to(self.art).as_posix() for p in package_hd_art.shipped_files(self.art)}
        self.assertEqual(shipped, {"listing.json", "bc3/Images__bg.png.dds", "Images__bg.png.png", "Images__face.png.png",
                                   "Images__gone.png.png", "Images__modded.png.png"})

    @unittest.skipUnless(HAS_NUMPY, "the BC3 encoder needs numpy")
    def test_install_keeps_only_matching_pictures(self) -> None:
        package_hd_art.make_bc3(self.art)
        (self.dest).mkdir()
        (self.dest / "stale.png").write_bytes(b"old")
        result = package_hd_art.install(self.art, self.game, self.dest)
        self.assertEqual(result["pictures"], 2)
        self.assertEqual(sorted(result["left_out"]), ["Images/gone.png", "Images/modded.png"])
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()),
                         ["Images__bg.png.dds", "Images__face.png.png", "index.txt", "listing.json"])
        lines = (self.dest / "index.txt").read_text(encoding="ascii").splitlines()
        fnv = f"{package_hd_art.fnv1a32(b'original bg.png'):08X}"
        self.assertEqual(lines[0].split("\t"), ["P", "bg.png", "Images__bg.png.dds", "0", "512", "512", "1024", "1024",
                                                "512", "512", "1", "1", "0", fnv])
        self.assertEqual(lines[1].split("\t")[:3], ["P", "face.png", "Images__face.png.png"])

    def test_install_without_bc3_uses_the_png_and_refuses_a_changed_png(self) -> None:
        (self.art / "Images__face.png.png").write_bytes(b"not the art")
        result = package_hd_art.install(self.art, self.game, self.dest)
        self.assertIn("Images/face.png", result["left_out"])
        self.assertTrue((self.dest / "Images__bg.png.png").is_file())
        self.assertTrue(any("Images__face.png.png" in m for m in result["damaged"]))


class TooBigTests(unittest.TestCase):
    def test_textures_over_16384_are_named(self) -> None:
        listing = {"pictures": [{"source": "Images/a.png", "texture_w": 16384, "texture_h": 16384},
                                {"source": "Images/body.png", "texture_w": 11900, "texture_h": 18600},
                                {"source": "Images/wide.png", "texture_w": 16388, "texture_h": 8}]}
        self.assertEqual(package_hd_art.too_big(listing), ["Images/body.png: 11900x18600", "Images/wide.png: 16388x8"])

    def test_make_bc3_warns(self) -> None:
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as tmp:
            art = Path(tmp)
            listing = {"format": package_hd_art.FORMAT, "version": 1, "game": "vf2", "scale": 4, "pictures": [
                {"file": "x.png", "source": "Images/body.png", "kind": "grid", "logical_w": 2975, "logical_h": 4650,
                 "texture_w": 11900, "texture_h": 18600, "png_sha256": "0" * 64}]}
            (art / "listing.json").write_text(json.dumps(listing), encoding="utf-8")
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                package_hd_art.make_bc3(art)
            self.assertIn("WARNING", err.getvalue())
            self.assertIn("Images/body.png: 11900x18600 is over 16384 px", err.getvalue())


class TileFileTests(unittest.TestCase):
    """Sheets too big to decode whole in a 32-bit game install as tile files (the VF-sized round trip, read by the
    DLL's own index reader: tests/test_hd_renderer.py)."""

    def test_the_cut_matches_the_renderer(self) -> None:
        stride = 166 * 4 + 4
        boxes = [(i * stride, (i + 1) * stride) for i in range(50)]
        self.assertEqual(package_hd_art.tile_cuts(50 * stride, 8192, boxes)[:2], [0, 12 * stride])   # as the harness
        self.assertEqual(len(package_hd_art.tile_cuts(50 * stride, 8192, boxes)) - 1, 5)
        self.assertEqual(len(package_hd_art.tile_cuts(50 * stride, 2048, boxes)) - 1, 17)
        self.assertEqual(package_hd_art.tile_cuts(50 * stride, 600, boxes), [])
        self.assertEqual(package_hd_art.tile_cuts(50 * stride, 668, boxes, cap=4), [])
        self.assertEqual(package_hd_art.tile_cuts(9000, 8192, [(0, 9000)]), [])

    def test_which_pictures_become_tile_files(self) -> None:
        def entry(kind, w, h):
            return {"kind": kind, "texture_w": w, "texture_h": h}
        self.assertTrue(package_hd_art.needs_tile_files(entry("grid", 1328, 33200)))
        self.assertTrue(package_hd_art.needs_tile_files(entry("glyphs", 14024, 100)))
        self.assertTrue(package_hd_art.needs_tile_files(entry("grid", 6000, 6000)))       # 137 MB of RGBA
        self.assertFalse(package_hd_art.needs_tile_files(entry("grid", 5952, 5000)))
        self.assertFalse(package_hd_art.needs_tile_files(entry("whole", 9000, 9000)))     # never cut: one file

    def test_a_sheet_that_cannot_be_cut_installs_whole(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            art, game, dest = base / "art", base / "game", base / "dest"
            (game / "Images").mkdir(parents=True)
            art.mkdir()
            original = b"original big.png"
            (game / "Images" / "big.png").write_bytes(original)
            Image.new("RGBA", (8200, 8), (1, 2, 3, 255)).save(art / "big.png")
            entry = {"file": "big.png", "source": "Images/big.png", "source_sha256": _sha(original), "scale": 4,
                     "kind": "grid", "logical_w": 2050, "logical_h": 2, "texture_w": 8200, "texture_h": 8,
                     "cell_w": 2050, "cell_h": 2, "cols": 1, "rows": 1, "gutter": 0,
                     "png_sha256": _sha((art / "big.png").read_bytes())}   # one cell wider than a tile file
            (art / "listing.json").write_text(json.dumps({"format": package_hd_art.FORMAT, "version": 1,
                                                          "game": "vf1", "scale": 4, "pictures": [entry]}))
            package_hd_art.install(art, game, dest)
            self.assertTrue((dest / "big.png").is_file())
            self.assertEqual((dest / "index.txt").read_text().split("\t")[2], "big.png")


class SplitPictureTests(unittest.TestCase):
    """A picture split for GitHub's file size limit ("parts" + "rgba_sha256" instead of "file" + "png_sha256")."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        base = Path(self._tmp.name)
        self.art, self.game, self.dest = base / "art", base / "game", base / "dest"
        (self.game / "Images").mkdir(parents=True)
        self.art.mkdir()
        original = b"original map.png"
        (self.game / "Images" / "map.png").write_bytes(original)
        self.whole = Image.frombytes("RGBA", (24, 30), os.urandom(24 * 30 * 4))
        parts, y = [], 0
        for i, height in enumerate((12, 10, 8), 1):
            file = f"Images__map.png.part{i}.png"
            self.whole.crop((0, y, 24, y + height)).save(self.art / file)
            parts.append({"file": file, "y": y, "height": height, "png_sha256": _sha((self.art / file).read_bytes())})
            y += height
        entry = {"source": "Images/map.png", "source_sha256": _sha(original), "scale": 2, "kind": "whole",
                 "logical_w": 12, "logical_h": 15, "texture_w": 24, "texture_h": 30, "gutter": 0,
                 "parts": parts, "rgba_sha256": _sha(self.whole.tobytes())}
        self.listing = {"format": package_hd_art.FORMAT, "version": 1, "game": "vv1", "scale": 2, "pictures": [entry]}
        self._write()

    def _write(self) -> None:
        (self.art / "listing.json").write_text(json.dumps(self.listing), encoding="utf-8")

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_three_parts_round_trip(self) -> None:
        result = package_hd_art.install(self.art, self.game, self.dest)
        self.assertEqual((result["pictures"], result["left_out"], result["damaged"]), (1, [], []))
        with Image.open(self.dest / "Images__map.png.png") as im:
            self.assertEqual(im.convert("RGBA").tobytes(), self.whole.tobytes())
        line = (self.dest / "index.txt").read_text(encoding="ascii").splitlines()[0].split("\t")
        self.assertEqual(line[:8], ["P", "map.png", "Images__map.png.png", "0", "12", "15", "24", "30"])
        shipped = {p.relative_to(self.art).as_posix() for p in package_hd_art.shipped_files(self.art)}
        self.assertEqual(shipped, {"listing.json", "Images__map.png.part1.png", "Images__map.png.part2.png",
                                   "Images__map.png.part3.png"})

    def test_a_bad_part_hash_refuses_the_picture(self) -> None:
        self.listing["pictures"][0]["parts"][1]["png_sha256"] = "0" * 64
        self._write()
        result = package_hd_art.install(self.art, self.game, self.dest)
        self.assertEqual((result["pictures"], result["left_out"]), (0, ["Images/map.png"]))
        self.assertIn("Images__map.png.part2.png: damaged part", result["damaged"][0])
        self.assertFalse((self.dest / "Images__map.png.png").exists())
        with self.assertRaisesRegex(ValueError, "damaged part"):
            package_hd_art.stitch_parts(self.art, self.listing["pictures"][0])

    def test_a_wrong_whole_hash_or_size_refuses_the_picture(self) -> None:
        entry = self.listing["pictures"][0]
        entry["rgba_sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "rgba_sha256"):
            package_hd_art.stitch_parts(self.art, entry)
        entry["rgba_sha256"], entry["texture_h"] = _sha(self.whole.tobytes()), 32
        with self.assertRaisesRegex(ValueError, "30 rows high, the picture is 32"):
            package_hd_art.stitch_parts(self.art, entry)

    @unittest.skipUnless(HAS_NUMPY, "the BC3 encoder needs numpy")
    def test_a_big_split_picture_gets_its_bc3_from_the_stitched_whole(self) -> None:
        big = Image.frombytes("RGBA", (1024, 1024), os.urandom(1024 * 1024 * 4))
        entry = self.listing["pictures"][0]
        parts, y = [], 0
        for i, height in enumerate((400, 400, 224), 1):
            file = f"Images__map.png.part{i}.png"
            big.crop((0, y, 1024, y + height)).save(self.art / file)
            parts.append({"file": file, "y": y, "height": height, "png_sha256": _sha((self.art / file).read_bytes())})
            y += height
        entry.update(logical_w=512, logical_h=512, texture_w=1024, texture_h=1024, parts=parts,
                     rgba_sha256=_sha(big.tobytes()))
        self._write()
        self.assertEqual(package_hd_art.make_bc3(self.art)["made"], 1)
        self.assertEqual(package_hd_art.dds_png_sha256(self.art / "bc3" / "Images__map.png.dds"), entry["rgba_sha256"])
        self.assertEqual(package_hd_art.make_bc3(self.art)["kept"], 1)
        result = package_hd_art.install(self.art, self.game, self.dest)
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["Images__map.png.dds", "index.txt", "listing.json"])
        self.assertEqual(result["pictures"], 1)


class ListingNameTests(unittest.TestCase):
    """Ported from the Virtual Villagers patcher's tests/test_package_hd_art.py at bf0bbd524 (PR #1032), with FP's
    game name and FP's four committed listings.
An HD art pack may come from someone else: every name its listing gives a file must be one plain file name
    (a source key a relative "/" path of them), or the listing is refused whole before anything is written, and every
    file written must resolve directly in its folder."""

    BAD_FILES = ("..\\x.png", "../x.png", "C:x.png", "C:\\x.png", "\\\\server\\s\\x.png", "sub\\x.png", "sub/x.png",
                 "", ".", "..", " x.png", "x.png ", "x.png.", "x.png:stream", "a\tb.png", "a\nb.png", "a\0b.png",
                 "x*.png", "CON", "con.png", "NUL.tile00_00.png", "COM1.png", "lpt9 .png", "caf\u00e9.png", None, 7)
    BAD_SOURCES = ("..\\..\\x", "C:\\x", "C:x", "\\\\server\\x", "/Images/x.png", "Images/../x.png", "Images//x.png",
                   "Images/x.png/", "Images\\x.png", "", "Images/.")

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.art, self.game, self.dest = self.base / "art", self.base / "game", self.base / "dest"
        self.outside = self.base / "outside"     # a sibling folder: must stay empty
        for folder in (self.game / "Images", self.art, self.outside):
            folder.mkdir(parents=True)
        original = b"original face.png"
        (self.game / "Images" / "face.png").write_bytes(original)
        self.file = "Images__face.png.png"
        Image.frombytes("RGBA", (32, 32), os.urandom(32 * 32 * 4)).save(self.art / self.file)
        self.entry = {"file": self.file, "source": "Images/face.png", "source_sha256": _sha(original), "scale": 2,
                      "kind": "whole", "logical_w": 16, "logical_h": 16, "texture_w": 32, "texture_h": 32,
                      "gutter": 0, "png_sha256": _sha((self.art / self.file).read_bytes())}

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _write(self, *pictures: dict) -> None:
        listing = {"format": package_hd_art.FORMAT, "version": 1, "game": "ft", "scale": 2, "pictures": list(pictures)}
        (self.art / "listing.json").write_text(json.dumps(listing), encoding="utf-8")

    def _everything(self) -> set[str]:
        return {p.relative_to(self.base).as_posix() for p in self.base.rglob("*")}

    def _assert_refused(self, *pictures: dict) -> None:
        """The listing is refused, and nothing is written: not outside dest, and not in dest either (an earlier
        install is left as it was)."""
        self._write(*pictures)
        self.dest.mkdir(exist_ok=True)
        (self.dest / "index.txt").write_text("an earlier install\n", encoding="ascii")
        before = self._everything()
        with self.assertRaisesRegex(ValueError, "listing refused"):
            package_hd_art.install(self.art, self.game, self.dest)
        with self.assertRaisesRegex(ValueError, "listing refused"):
            package_hd_art.read_listing(self.art)
        self.assertEqual(self._everything(), before)
        self.assertEqual(list(self.outside.iterdir()), [])
        self.assertEqual((self.dest / "index.txt").read_text(encoding="ascii"), "an earlier install\n")

    def test_a_forged_file_is_refused_before_anything_is_written(self) -> None:
        for file in self.BAD_FILES:
            with self.subTest(file=file):
                self._assert_refused(dict(self.entry, file=file), dict(self.entry, source="Images/other.png"))

    def test_a_forged_part_file_is_refused(self) -> None:
        for file in self.BAD_FILES:
            with self.subTest(file=file):
                split = {k: v for k, v in self.entry.items() if k not in ("file", "png_sha256")}
                split.update(rgba_sha256="0" * 64, parts=[
                    {"file": "Images__face.png.part1.png", "y": 0, "height": 16, "png_sha256": "0" * 64},
                    {"file": file, "y": 16, "height": 16, "png_sha256": "0" * 64}])
                self._assert_refused(split)

    def test_a_forged_source_is_refused_not_mapped(self) -> None:
        split = {k: v for k, v in self.entry.items() if k not in ("file", "png_sha256")}
        split.update(rgba_sha256="0" * 64, parts=[
            {"file": "Images__face.png.part1.png", "y": 0, "height": 32, "png_sha256": "0" * 64}])
        for source in self.BAD_SOURCES:
            with self.subTest(source=source):
                self._assert_refused(dict(split, source=source))           # whole_name would come from it
                self._assert_refused(dict(self.entry, source=source))      # and it names a file in the game
        self._assert_refused(dict(split, source=None))
        self._assert_refused("not a picture")

    def test_a_forged_derived_name_is_refused_before_anything_is_written(self) -> None:
        self._write(self.entry)
        before = self._everything()
        with self.assertRaisesRegex(ValueError, "derived picture"):
            package_hd_art.install(self.art, self.game, self.dest, cache=self.base / "cache", derived={
                "Images/..\\..\\outside\\x": ("Images/face.png", self.game / "Images" / "face.png")})
        self.assertEqual(self._everything(), before)

    def test_a_good_listing_still_installs(self) -> None:
        self._write(self.entry)
        result = package_hd_art.install(self.art, self.game, self.dest)
        self.assertEqual((result["pictures"], result["left_out"], result["damaged"]), (1, [], []))
        self.assertEqual(sorted(p.name for p in self.dest.iterdir()), ["Images__face.png.png", "index.txt",
                                                                        "listing.json"])
        self.assertEqual(list(self.outside.iterdir()), [])

    def test_plain_names(self) -> None:
        for name in ("Images__bg.png.png", "Images__cloud variations1.png.png", "Images__bg.png.dds", ".png",
                     "Images__Top-Waterfall.png.tile00_01.png", "vvfp__icon.png.png", "console.png", "com10.png"):
            with self.subTest(name=name):
                self.assertEqual(package_hd_art.plain_name(name), name)
        for name in self.BAD_FILES:
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    package_hd_art.plain_name(name)

    def test_every_write_resolves_directly_in_its_folder(self) -> None:
        self.assertEqual(package_hd_art._inside(self.dest, "x.png"), self.dest.resolve() / "x.png")
        for name in ("..", "../x.png", "..\\x.png", "sub/x.png", "C:\\x.png"):
            with self.subTest(name=name):
                with self.assertRaises(ValueError):
                    package_hd_art._inside(self.dest, name)
        if sys.platform == "win32":   # Windows' paths compare without regard to case
            upper = Path(str(self.dest.resolve()).upper())
            self.assertEqual(package_hd_art._inside(upper, "x.png").parent, self.dest.resolve())

    def test_every_committed_listing_passes(self) -> None:
        """The shipped art: each listing's every name (file, part files, installed name, .dds name, source key)."""
        listings = sorted((ROOT / "assets" / "hd_art").glob("*/*/listing.json"))
        self.assertEqual([p.relative_to(ROOT / "assets" / "hd_art").parent.as_posix() for p in listings],
                         [f"{game}/{k}x" for game in ("ft", "pt") for k in (2, 4)])
        for path in listings:
            with self.subTest(listing=path.parent.relative_to(ROOT).as_posix()):
                listing = package_hd_art.read_listing(path.parent)      # refuses any name check_names refuses
                self.assertTrue(listing["pictures"])
                for e in listing["pictures"]:
                    package_hd_art.check_names(e)
                    for part in e.get("parts", []):
                        package_hd_art.plain_name(part["file"])
                    package_hd_art.plain_name(package_hd_art.whole_name(e))
                    package_hd_art.plain_name(Path(package_hd_art.bc3_name(e)).name)


if __name__ == "__main__":
    unittest.main()
