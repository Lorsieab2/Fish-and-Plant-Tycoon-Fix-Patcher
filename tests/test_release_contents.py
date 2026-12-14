"""The release ZIP carries every file the patcher needs to start; the HD art ships beside it, one ZIP per game and
scale, and every asset stays under GitHub's limit."""
from __future__ import annotations

from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class ReleaseContentsTests(unittest.TestCase):
    def setUp(self) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_release

        self.release = build_release

    def test_every_imported_module_is_packaged(self) -> None:
        # v1.0.18 shipped without src/cheat.py and the patcher would not start.
        self.assertEqual(self.release.missing_modules(self.release.FILES), [])

    def test_the_import_walk_reaches_the_whole_patcher(self) -> None:
        reached = self.release.imported_modules()
        for name in ("tycoon_fix_patcher_gui", "tycoon_fix_patcher", "cheat", "experimental",
                     "tools_tab", "picture_studio", "breeding_collectopedia", "game_mechanics_window"):
            self.assertIn(name, reached)

    def test_a_dropped_module_is_reported(self) -> None:
        files = [name for name in self.release.FILES if name != "src/cheat.py"]
        self.assertEqual(self.release.missing_modules(files), ["src/cheat.py"])

    def test_every_listed_file_exists(self) -> None:
        missing = [name for name in self.release.FILES if not (ROOT / name).is_file()]
        self.assertEqual(missing, [])



class ReleaseSplitTests(unittest.TestCase):
    """GitHub refuses a release asset of 2 GiB or more: the patcher's ZIP has no HD art, and each game's art at each
    scale is its own ZIP, whose files keep the paths the patcher reads them from."""

    @classmethod
    def setUpClass(cls) -> None:
        sys.path.insert(0, str(ROOT / "scripts"))
        sys.path.insert(0, str(ROOT / "src"))
        import build_release
        import fp_hd_art
        import fish_patcher

        cls.release, cls.hd, cls.fp = build_release, fp_hd_art, fish_patcher
        cls.plan = build_release.release_plan(make=False)

    def test_the_patcher_zip_comes_first_and_has_no_hd_art(self) -> None:
        name, files = self.plan[0]
        self.assertEqual(name, self.release.NAME)
        self.assertEqual([f for f in files if f.startswith("assets/hd_art/")], [])
        self.assertTrue(set(self.release.FILES) <= set(files))

    def test_one_zip_per_game_and_scale(self) -> None:
        names = [name for name, _files in self.plan[1:]]
        self.assertEqual(names, [f"Fish-and-Plant-Tycoon-Fix-Patcher-{self.release.VERSION}-{g}-HD-Art-{s}x.zip"
                                 for g in ("Fish", "Plant") for s in (2, 4)])
        self.assertEqual(self.hd.release_label("plant", 4), "Plant HD Art 4x")

    def test_each_hd_art_zip_unzips_where_the_patcher_reads_it(self) -> None:
        self.assertEqual(self.fp.HD_ART, ROOT / "assets" / "hd_art")
        for (name, files), (game, scale) in zip(self.plan[1:], [(g, s) for g in ("fish", "plant") for s in (2, 4)]):
            with self.subTest(name=name):
                folder = self.hd.art_folder(game, scale).relative_to(ROOT).as_posix()
                self.assertIn(f"{folder}/listing.json", files)
                self.assertTrue(all(f.startswith(folder + "/") for f in files))
                self.assertTrue(any(f.endswith(".dds") for f in files))     # the build's BC3 copies ride along

    def test_every_asset_is_under_the_limit(self) -> None:
        self.assertEqual(self.release.ASSET_LIMIT, 1_900_000_000)
        rows = self.release.dry_run()
        self.assertEqual([r["file"] for r in rows], [name for name, _files in self.plan])
        for row in rows:
            self.assertLess(row["at_most"], self.release.ASSET_LIMIT, row["file"])

    def test_the_gate_refuses_an_asset_at_the_limit(self) -> None:
        self.release.check_asset_size("x.zip", self.release.ASSET_LIMIT - 1)
        with self.assertRaisesRegex(RuntimeError, "under 1,900,000,000"):
            self.release.check_asset_size("x.zip", self.release.ASSET_LIMIT)
        known = {"big.dds": self.release.ASSET_LIMIT}
        with mock.patch.object(self.release, "release_plan", return_value=[("big.zip", ["big.dds"])]), \
                mock.patch.object(self.release, "dds_sizes", return_value=known):
            with self.assertRaisesRegex(RuntimeError, "big.zip"):
                self.release.dry_run()

    def test_a_build_over_the_limit_fails_and_leaves_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as out, \
                mock.patch.object(self.release, "OUTPUTS", Path(out)), \
                mock.patch.object(self.release, "ASSET_LIMIT", 100):
            with self.assertRaisesRegex(RuntimeError, "split it further"):
                self.release.build_zip("too-big.zip", ["LICENSE", "README.md"], pinned=False)
            self.assertEqual(list(Path(out).iterdir()), [])

    def test_a_build_under_the_limit_is_checked_and_recorded(self) -> None:
        with tempfile.TemporaryDirectory() as out, mock.patch.object(self.release, "OUTPUTS", Path(out)):
            manifest = self.release.build_zip("small.zip", ["LICENSE", "README.md"], pinned=False)
            with zipfile.ZipFile(Path(out) / "small.zip") as archive:
                self.assertEqual(sorted(archive.namelist()), ["LICENSE", "README.md"])
            self.assertEqual(manifest["size"], (Path(out) / "small.zip").stat().st_size)
            self.assertTrue((Path(out) / "small.manifest.json").is_file())

    def test_the_split_is_checked(self) -> None:
        patcher, *art = self.plan
        with self.assertRaisesRegex(RuntimeError, "must not carry HD art"):
            self.release.check_split([(patcher[0], patcher[1] + [art[0][1][0]])] + art)
        with self.assertRaisesRegex(RuntimeError, "must hold only"):
            self.release.check_split([patcher, art[1], art[0]] + art[2:])
        with self.assertRaisesRegex(RuntimeError, "two release assets"):
            self.release.check_split([patcher, (art[0][0], art[0][1] + art[0][1][:1])] + art[1:])

    def test_the_upscaling_tab_names_a_missing_download(self) -> None:
        self.assertEqual(self.hd.missing_note("fish"), "")             # the repository has every scale
        with tempfile.TemporaryDirectory() as empty, mock.patch.object(self.hd, "ART", Path(empty)):
            self.assertEqual(self.hd.missing_scales("plant"), [2, 4])
            note = self.hd.missing_note("plant")
        self.assertIn('"Plant HD Art 2x" and "Plant HD Art 4x"', note)
        self.assertIn("unzip it into this patcher's folder", note)
        gui = (ROOT / "src" / "tycoon_fix_patcher_gui.py").read_text(encoding="utf-8")
        self.assertIn("fp_hd_art.missing_note(gid)", gui)
        self.assertIn("separate download", gui)
        for doc in ("README.md", "How to Use.txt"):
            self.assertIn("HD-Art-2x.zip", (ROOT / doc).read_text(encoding="utf-8"), doc)


if __name__ == "__main__":
    unittest.main()
