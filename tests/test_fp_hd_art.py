"""src/fp_hd_art.py: FP's side of installing the HD art with VV's package_hd_art (copied byte for byte).

Light tests: made-up games and art in a temporary folder, the committed listings, and (when this machine has them)
the vanilla games' own picture sources. The PNGs themselves are not needed."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import fp_hd_art  # noqa: E402
import package_hd_art  # noqa: E402
from ldw_paths import VANILLA_GAMES  # noqa: E402

try:
    import numpy
except ImportError:
    numpy = None
HAS_NUMPY = numpy is not None

# VV's src/package_hd_art.py at 6eb678e38 (PR #1064, the compressed pictures' colors; git blob 7a0a3f33), line endings
# as LF.
VV_PACKAGER_SHA256 = "1583a14b23328bd1dcf50ce4a293d239b91b4b91c1447168d1ebf02bab83a65a"


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _entry(key: str, source: bytes, file: str, png: bytes) -> dict:
    return {"file": file, "source": key, "source_sha256": _sha(source), "kind": "whole", "logical_w": 8,
            "logical_h": 8, "texture_w": 16, "texture_h": 16, "gutter": 0, "png_sha256": _sha(png)}


def _index(dest: Path) -> dict[str, list[str]]:
    lines = (dest / "index.txt").read_text(encoding="ascii").splitlines()
    return {f[1]: f for f in (line.split("\t") for line in lines) if f[0] == "P"}


class Packager(unittest.TestCase):
    def test_package_hd_art_is_vvs_byte_for_byte(self) -> None:
        data = (ROOT / "src" / "package_hd_art.py").read_bytes().replace(b"\r\n", b"\n")
        self.assertEqual(_sha(data), VV_PACKAGER_SHA256)


@unittest.skipUnless(HAS_NUMPY, "the BC3 encoder needs numpy")
class CompressedColors(unittest.TestCase):
    """The compressed copy of a big picture is what the game shows, so its colors must be the picture's own."""

    def worst(self, block) -> float:
        shown = package_hd_art.bc3_decode(package_hd_art.bc3_blocks(block), 4, 4)
        return float(numpy.abs(shown[..., :3] - block[..., :3].astype(float)).max())

    def test_two_colors_in_one_block_both_stay(self) -> None:
        # red coral on green leaves turned gray-brown (v1.0.34 and v1.0.35)
        for one, two in (((220, 30, 20), (20, 200, 30)), ((250, 210, 10), (20, 60, 200)), ((230, 20, 230), (30, 160, 40))):
            with self.subTest(colors=(one, two)):
                block = numpy.full((4, 4, 4), 255, numpy.uint8)
                block[..., :3] = one
                block[1:3, :, :3] = two
                self.assertLessEqual(self.worst(block), 6)

    def test_a_flat_color_stays(self) -> None:
        for value in range(0, 256, 15):
            block = numpy.full((4, 4, 4), 255, numpy.uint8)
            block[..., :3] = (value, 128, 255 - value)
            self.assertLessEqual(self.worst(block), 2, value)


class MadeUpGame(unittest.TestCase):
    """A Fish copy (its pictures in Assets\\ft.dat, one loose, one the patcher's) and a Plant copy."""

    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def make(self, game: str, pictures: dict[str, bytes], dat: dict[str, bytes], loose: dict[str, bytes],
             changed: frozenset = frozenset()) -> tuple[Path, Path]:
        """pictures: listing key -> the game bytes the art was made from; dat / loose: the copy's files."""
        copy, art = self.base / game, self.base / f"art-{game}"
        (copy / "Images").mkdir(parents=True)
        art.mkdir()
        for name, data in loose.items():
            (copy / "Images" / name).write_bytes(data)
        if dat:
            (copy / "Assets").mkdir()
            with zipfile.ZipFile(copy / "Assets" / "ft.dat", "w") as z:
                z.writestr("__MACOSX/._" + next(iter(dat)), b"junk")
                for name, data in dat.items():
                    z.writestr(name, data)
        entries = []
        for key, source in pictures.items():
            file = key.replace("/", "__") + ".png"
            png = b"hd " + key.encode()
            (art / file).write_bytes(png)
            entries.append(_entry(key, source + (b"!" if key in changed else b""), file, png))
        (art / "listing.json").write_text(json.dumps({"format": package_hd_art.FORMAT, "version": 1,
                                                      "game": fp_hd_art.CODE[game], "scale": 2,
                                                      "pictures": entries}), encoding="utf-8")
        return copy, art

    def fish(self, changed: frozenset = frozenset()) -> tuple[Path, Path]:
        return self.make(
            "fish",
            {"Images/bg.png": b"bg from ft.dat", "Images/FISH_adult_dead_Grid.png": b"dead sheet",
             "Images/loose.png": b"loose file", "ftfp/Images/DS_EEL_Grid.png": b"patcher eel",
             "Images/gone.png": b"not in this copy"},
            dat={"bg.png": b"bg from ft.dat", "fish_adult_dead_grid.png": b"dead sheet", "loose.png": b"old"},
            loose={"loose.png": b"loose file", "DS_EEL_Grid.png": b"patcher eel"}, changed=changed)

    def test_fish_sources_come_from_ft_dat_a_loose_file_winning(self) -> None:
        copy, art = self.fish()
        result = fp_hd_art.install("fish", 2, copy, art=art)
        dest = fp_hd_art.hd_folder("fish", copy, 2)
        index = _index(dest)
        self.assertEqual(set(index), {"bg.png", "fish_adult_dead_grid.png", "loose.png", "ds_eel_grid.png"})
        self.assertEqual(result["left_out"], ["Images/gone.png"])
        # the FNV the DLL checks is of the bytes the game's loader reads: the member, or the loose file
        self.assertEqual(index["bg.png"][13], f"{package_hd_art.fnv1a32(b'bg from ft.dat'):08X}")
        self.assertEqual(index["loose.png"][13], f"{package_hd_art.fnv1a32(b'loose file'):08X}")
        self.assertEqual(index["ds_eel_grid.png"][13], f"{package_hd_art.fnv1a32(b'patcher eel'):08X}")
        self.assertTrue((dest / "Images__bg.png.png").is_file())
        self.assertEqual(result["blue_dead_left_out"], [])

    def test_a_changed_ft_dat_member_keeps_the_games_own_art(self) -> None:
        copy, art = self.fish(changed=frozenset({"Images/bg.png"}))
        result = fp_hd_art.install("fish", 2, copy, art=art)
        self.assertIn("Images/bg.png", result["left_out"])
        self.assertNotIn("bg.png", _index(fp_hd_art.hd_folder("fish", copy, 2)))

    def test_blue_dead_leaves_the_dead_sheets_out(self) -> None:
        copy, art = self.fish()
        result = fp_hd_art.install("fish", 2, copy, blue_dead=True, art=art)
        dest = fp_hd_art.hd_folder("fish", copy, 2)
        self.assertEqual(result["blue_dead_left_out"], ["fish_adult_dead_grid.png"])
        self.assertEqual(result["pictures"], 3)
        self.assertNotIn("fish_adult_dead_grid.png", _index(dest))
        self.assertFalse((dest / "Images__FISH_adult_dead_Grid.png.png").exists())
        self.assertTrue((dest / "Images__bg.png.png").is_file())

    def test_plant_loose_files_and_its_dead_rule(self) -> None:
        copy, art = self.make(
            "plant", {"Images/Ananas.png": b"ananas", "Images/Ananas_dead.png": b"ananas dead",
                      "ptfp/Images/max_prices_button.png": b"button"},
            dat={}, loose={"Ananas.png": b"ananas", "Ananas_dead.png": b"ananas dead",
                           "max_prices_button.png": b"button"})
        result = fp_hd_art.install("plant", 2, copy, blue_dead=True, art=art)
        self.assertEqual(result["blue_dead_left_out"], ["ananas_dead.png"])
        self.assertEqual(set(_index(fp_hd_art.hd_folder("plant", copy, 2))), {"ananas.png", "max_prices_button.png"})

    def test_one_scale_at_a_time_and_disabled_removes_both(self) -> None:
        copy, art = self.fish()
        other = fp_hd_art.hd_folder("fish", copy, 4)
        other.mkdir(parents=True)
        (other / "stale.png").write_bytes(b"x")
        fp_hd_art.install("fish", 2, copy, art=art)
        self.assertFalse(other.exists())
        self.assertTrue(fp_hd_art.hd_folder("fish", copy, 2).is_dir())
        fp_hd_art.install("fish", 0, copy)
        self.assertFalse((copy / fp_hd_art.FILES_FOLDER["fish"] / fp_hd_art.HD_FOLDER / "2x").exists())

    def test_install_writes_nothing_outside_its_folder(self) -> None:
        copy, art = self.fish()
        before = sorted(p.relative_to(copy) for p in copy.rglob("*"))
        fp_hd_art.install("fish", 2, copy, art=art)
        hd = Path(fp_hd_art.FILES_FOLDER["fish"])
        after = sorted(p.relative_to(copy) for p in copy.rglob("*") if hd not in p.relative_to(copy).parents
                       and p.relative_to(copy) != hd)
        self.assertEqual(after, before)


class CommittedListings(unittest.TestCase):
    def listing(self, game: str, scale: int) -> dict:
        return json.loads((fp_hd_art.art_folder(game, scale) / "listing.json").read_text(encoding="utf-8"))

    def test_every_key_is_one_the_sources_know(self) -> None:
        for game in ("fish", "plant"):
            for scale in fp_hd_art.SCALES:
                folders = {e["source"].rpartition("/")[0] for e in self.listing(game, scale)["pictures"]}
                self.assertLessEqual(folders, {"Images", f"{fp_hd_art.PREFIX[game]}/Images"}, (game, scale))

    def test_the_black_matted_pictures_have_the_games_colors(self) -> None:
        """hd_art_pipeline 1.0 left them lighter than the game's own (pale wings, light rims and shadows)."""
        for game in ("fish", "plant"):
            for scale in fp_hd_art.SCALES:
                old = [e["source"] for e in self.listing(game, scale)["pictures"]
                       if e["edge_unmatted"] and e["pipeline_version"] == "1.0"]
                self.assertEqual(old, [], (game, scale))

    def test_the_dead_sheets_blue_dead_tints(self) -> None:
        self.assertEqual(fp_hd_art.dead_sheets("fish", self.listing("fish", 4)),
                         {"fish_adult_dead_grid.png", "fish_teen_dead_grid.png", "fish_ds_adult_dead_grid.png"})
        plant = fp_hd_art.dead_sheets("plant", self.listing("plant", 4))
        self.assertGreater(len(plant), 10)
        self.assertTrue(all(n.endswith("_dead.png") for n in plant))


@unittest.skipUnless(importlib.util.find_spec("scipy"), "needs scipy (the art pipeline's)")
class MatchSource(unittest.TestCase):
    def test_a_lightened_picture_gets_the_sources_colors_back(self) -> None:
        import numpy as np
        from hd_art_pipeline import hd_art_build as build
        y, x = np.mgrid[:24, :24]
        alpha = np.clip(1.6 - np.hypot(x - 11.5, y - 11.5) / 7, 0, 1)                   # a soft round shadow
        source = np.dstack([alpha * 200, alpha * 60, alpha * 30, alpha * 255]).round().astype(np.uint8)
        light = source.copy()
        light[..., :3] = np.where(alpha[..., None] > 0, (200, 60, 30), 0)               # what un-matting makes of it
        for k in (2, 4):
            hd = light.repeat(k, 0).repeat(k, 1)
            seen = lambda p: build._box_down(np.dstack([p[..., :3] / 255.0 * (p[..., 3:] / 255.0), p[..., 3:] / 255.0]), k)
            want = np.dstack([source[..., :3] / 255.0 * (source[..., 3:] / 255.0), source[..., 3:] / 255.0])
            self.assertGreater(np.abs(seen(hd) - want).max(), 0.15, k)
            fixed = build.match_source(hd, source, k)
            self.assertEqual(fixed.shape, hd.shape)
            self.assertLess(np.abs(seen(fixed) - want).max(), 0.04, k)


@unittest.skipUnless((VANILLA_GAMES / "Fish Tycoon" / "Assets" / "ft.dat").is_file()
                     and (VANILLA_GAMES / "Plant Tycoon" / "Images").is_dir(), "needs the vanilla games")
class VanillaSources(unittest.TestCase):
    def test_every_game_picture_is_found_with_the_bytes_the_art_was_made_from(self) -> None:
        for game, folder in (("fish", "Fish Tycoon"), ("plant", "Plant Tycoon")):
            listing = json.loads((fp_hd_art.art_folder(game, 2) / "listing.json").read_text(encoding="utf-8"))
            with tempfile.TemporaryDirectory() as work:
                found = fp_hd_art.sources(game, listing, VANILLA_GAMES / folder, Path(work))
                for e in listing["pictures"]:
                    if e["source"].startswith("Images/"):
                        self.assertIn(e["source"], found, game)
                        self.assertEqual(_sha(Path(found[e["source"]]).read_bytes()), e["source_sha256"], e["source"])


if __name__ == "__main__":
    unittest.main()
