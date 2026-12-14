"""A copy whose executable name has a dot ("Fish Tycoon - Modded.v2.exe", a player's rename): before this version the
companions kept their data under the name up to its LAST dot, the game (and now the companions) under the FIRST. A
patch copies the patcher's data folder over (save_folder.carry_last_dot_data), so bought tanks, ornaments, slots...
are still there: copied, never moved, never replacing a file, never through a link. Every folder is temporary."""

from __future__ import annotations

from argparse import Namespace
import hashlib
import io
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tests"))

import save_folder  # noqa: E402

WINDOWS = os.name == "nt"
GAMES = (("fish", "Fish Tycoon"), ("plant", "Plant Tycoon"))


def junction(link: Path, target: Path) -> None:
    import _winapi
    _winapi.CreateJunction(str(target), str(link))


class CarryTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.documents = self.root / "Documents"
        self.copy = self.root / "Games" / "Modded"
        self.copy.mkdir(parents=True)

    def old_data(self, title: str, twin: str, files: dict[str, bytes], root: Path | None = None) -> Path:
        data = (root or self.documents) / "LDW" / twin / f"{title} Fix Patcher Data"
        data.mkdir(parents=True)
        for name, body in files.items():
            (data / name).write_bytes(body)
        return data

    def carry(self, names, title):
        return save_folder.carry_last_dot_data(self.copy, names, title, documents=self.documents)

    def test_a_dotted_name_carries_the_data_over_for_both_games(self) -> None:
        for game, title in GAMES:
            with self.subTest(game=game):
                self.setUp()
                old = self.old_data(title, f"{title} - Modded.v2",
                                    {"Extra Tanks 1.dat": b"tanks", "Unicode Text.ini": b"ini"})
                (self.documents / "LDW" / f"{title} - Modded" / f"{title}0.ldw").parent.mkdir(parents=True)
                (self.documents / "LDW" / f"{title} - Modded" / f"{title}0.ldw").write_bytes(b"save")
                carried = self.carry([f"{title} - Modded.v2.exe", f"{title} - Modded.exe"], title)
                self.assertEqual(len(carried), 1)
                new = self.documents / "LDW" / f"{title} - Modded" / f"{title} Fix Patcher Data"
                self.assertEqual(carried[0].target, new)
                self.assertEqual(sorted(carried[0].copied), ["Extra Tanks 1.dat", "Unicode Text.ini"])
                self.assertEqual((new / "Extra Tanks 1.dat").read_bytes(), b"tanks")
                self.assertEqual(sorted(p.name for p in old.iterdir()), ["Extra Tanks 1.dat", "Unicode Text.ini"])
                self.assertEqual(carried[0].problem, "")
                log = "\n".join(carried[0].lines())
                self.assertIn(f'"{title} - Modded.v2.exe": 2 file(s) copied', log)
                self.assertNotIn("WARNING", log)

    def test_only_the_patcher_data_folder_is_copied(self) -> None:
        """The last-dot folder may be another copy's own save folder ("X v1.exe" saves in LDW\\X v1, and "X v1.2.exe"
        cut at its last dot gives the same name): its saves are never copied."""
        self.old_data("Fish Tycoon", "Fish Tycoon v1.2", {"DS Fish 1.dat": b"ds"})
        (self.documents / "LDW" / "Fish Tycoon v1.2" / "Fish Tycoon1.ldw").write_bytes(b"another copy's save")
        carried = self.carry(["Fish Tycoon v1.2.exe"], "Fish Tycoon")
        self.assertEqual(carried[0].copied, ["DS Fish 1.dat"])
        self.assertEqual(sorted(p.name for p in (self.documents / "LDW" / "Fish Tycoon v1").iterdir()),
                         ["Fish Tycoon Fix Patcher Data"])

    def test_a_file_already_there_is_never_replaced(self) -> None:
        self.old_data("Plant Tycoon", "Plant Tycoon.v2", {"Extra Greenhouses 1.dat": b"old", "Seed Boxes 1.dat": b"s"})
        new = self.documents / "LDW" / "Plant Tycoon" / "Plant Tycoon Fix Patcher Data"
        new.mkdir(parents=True)
        (new / "Extra Greenhouses 1.dat").write_bytes(b"newer")
        carried = self.carry(["Plant Tycoon.v2.exe"], "Plant Tycoon")
        self.assertEqual(carried[0].kept, ["Extra Greenhouses 1.dat"])
        self.assertEqual(carried[0].copied, ["Seed Boxes 1.dat"])
        self.assertEqual((new / "Extra Greenhouses 1.dat").read_bytes(), b"newer")
        self.assertIn("  Kept (already there, not replaced): Extra Greenhouses 1.dat", carried[0].lines())
        # A second patch finds everything there: nothing copied again, nothing replaced.
        again = self.carry(["Plant Tycoon.v2.exe"], "Plant Tycoon")
        self.assertEqual(again[0].copied, [])
        self.assertEqual(sorted(again[0].kept), ["Extra Greenhouses 1.dat", "Seed Boxes 1.dat"])

    def test_no_carry_when_both_cuts_are_the_same(self) -> None:
        self.old_data("Fish Tycoon", "Fish Tycoon - Modded", {"Extra Tanks 1.dat": b"t"})
        for names in (["Fish Tycoon - Modded.exe"], ["Fish Tycoon.exe", "Fish Tycoon - Modded Upgrades.exe"], []):
            with self.subTest(names=names):
                self.assertEqual(self.carry(names, "Fish Tycoon"), [])

    def test_no_old_folder_is_no_carry(self) -> None:
        self.assertEqual(self.carry(["Fish Tycoon - Modded.v2.exe"], "Fish Tycoon"), [])
        self.assertFalse((self.documents / "LDW").exists())

    def test_the_copy_s_chosen_save_folder_is_used(self) -> None:
        chosen = self.root / "My Saves"
        chosen.mkdir()
        save_folder.write_choice(self.copy / "Fish Tycoon Fix Patcher DLLs", chosen)
        self.old_data("Fish Tycoon", "Fish Tycoon - Modded.v2", {"Extra Tanks 2.dat": b"t"}, root=chosen)
        self.old_data("Fish Tycoon", "Fish Tycoon - Modded.v2", {"Extra Tanks 3.dat": b"docs"})   # not this copy's
        carried = self.carry(["Fish Tycoon - Modded.v2.exe"], "Fish Tycoon")
        self.assertEqual(carried[0].copied, ["Extra Tanks 2.dat"])
        self.assertTrue((chosen / "LDW" / "Fish Tycoon - Modded" / "Fish Tycoon Fix Patcher Data" / "Extra Tanks 2.dat")
                        .is_file())
        self.assertFalse((self.documents / "LDW" / "Fish Tycoon - Modded").exists())

    @unittest.skipUnless(WINDOWS, "directory junctions")
    def test_a_junction_is_never_entered(self) -> None:
        outside = self.root / "Outside"
        outside.mkdir()
        (outside / "Extra Tanks 4.dat").write_bytes(b"not ours")
        old = self.old_data("Fish Tycoon", "Fish Tycoon - Modded.v2", {"Extra Tanks 1.dat": b"t"})
        junction(old / "Linked", outside)
        carried = self.carry(["Fish Tycoon - Modded.v2.exe"], "Fish Tycoon")
        self.assertEqual(carried[0].copied, ["Extra Tanks 1.dat"])
        new = self.documents / "LDW" / "Fish Tycoon - Modded" / "Fish Tycoon Fix Patcher Data"
        self.assertEqual([p.name for p in new.iterdir()], ["Extra Tanks 1.dat"])

    @unittest.skipUnless(WINDOWS, "directory junctions")
    def test_a_linked_data_folder_stops_the_carry(self) -> None:
        outside = self.root / "Outside"
        outside.mkdir()
        (outside / "Extra Tanks 1.dat").write_bytes(b"not ours")
        for which in ("source", "target"):
            with self.subTest(linked=which):
                self.setUp()
                outside = self.root / "Outside"
                outside.mkdir()
                (outside / "Extra Tanks 1.dat").write_bytes(b"not ours")
                old = self.old_data("Fish Tycoon", "Fish Tycoon - Modded.v2", {} if which == "source" else {"A 1.dat": b"a"})
                new = self.documents / "LDW" / "Fish Tycoon - Modded" / "Fish Tycoon Fix Patcher Data"
                if which == "source":
                    old.rmdir()
                    junction(old, outside)
                else:
                    new.parent.mkdir(parents=True)
                    junction(new, outside)
                carried = self.carry(["Fish Tycoon - Modded.v2.exe"], "Fish Tycoon")
                self.assertEqual(carried[0].copied, [])
                self.assertIn("folder shortcut", carried[0].problem)
                self.assertTrue(any(line.startswith("WARNING:") for line in carried[0].lines()))
                self.assertEqual(sorted(p.name for p in outside.iterdir()), ["Extra Tanks 1.dat"])

    def test_a_copy_that_fails_is_reported_not_raised(self) -> None:
        self.old_data("Fish Tycoon", "Fish Tycoon - Modded.v2", {"Extra Tanks 1.dat": b"t"})
        with mock.patch.object(save_folder, "_copy_verified", side_effect=OSError("disk full")):
            carried = self.carry(["Fish Tycoon - Modded.v2.exe"], "Fish Tycoon")
        self.assertIn("disk full", carried[0].problem)


class PatcherWiringTests(unittest.TestCase):
    """A re-patch of a copy whose executable a player renamed with a dot carries that name's data over."""

    def test_plant_patcher_carries_a_renamed_copy_s_data(self) -> None:
        import ds_fish_loader
        import plant_patcher
        import tycoon_fix_patcher as combined
        from test_new_flowers_patcher import synthetic_plant_exe
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        repo = root / "repo"
        manifest_path = repo / "data" / "plant_manifest.json"
        plant_patcher.write_json(manifest_path, combined.load_manifest("plant"))
        for folder in ("plant_tycoon_flowers", "plant_tycoon_upgrades"):
            shutil.copytree(ROOT / "assets" / folder, repo / "assets" / folder)
        game = root / "Plant Tycoon"
        (game / "Images").mkdir(parents=True)
        (game / "Plant Tycoon.exe").write_bytes(synthetic_plant_exe())
        documents = root / "Documents"
        args = Namespace(game_dir=str(game), manifest=str(manifest_path), output_dir=str(root / "Plant Tycoon - Modded"),
                         dry_run=False, enable=["new_flowers", "plant_upgrades"], disable=None, disable_all=True)
        digest = hashlib.sha256(ds_fish_loader.append_startup_loader(
            synthetic_plant_exe(), ds_fish_loader.PLANT)[0]).hexdigest().upper()

        def patch() -> str:
            with mock.patch.object(plant_patcher, "validate_original_executable",
                                   return_value={"path": "x", "sha256": "x"}), \
                    mock.patch.object(plant_patcher, "expected_patched_hash", return_value=digest), \
                    mock.patch.object(save_folder, "documents_folder", return_value=documents), \
                    mock.patch("sys.stdout", new_callable=io.StringIO) as out:
                self.assertEqual(plant_patcher.apply_manifest(args), 0)
            return out.getvalue()

        patch()
        made = Path(args.last_apply_summary["output_exe"]).parent
        exe = Path(args.last_apply_summary["output_exe"])
        renamed = exe.with_name(exe.stem + ".v2.exe")
        exe.rename(renamed)
        old = documents / "LDW" / (exe.stem + ".v2") / "Plant Tycoon Fix Patcher Data"
        old.mkdir(parents=True)
        (old / "Extra Greenhouses 1.dat").write_bytes(b"greenhouses")
        printed = patch()
        new = documents / "LDW" / exe.stem / "Plant Tycoon Fix Patcher Data"
        self.assertEqual((new / "Extra Greenhouses 1.dat").read_bytes(), b"greenhouses")
        self.assertTrue((old / "Extra Greenhouses 1.dat").is_file())
        self.assertIn(f'"{renamed.name}": 1 file(s) copied', printed)
        log = plant_patcher.read_json(made / "PlantTycoonFixPatchLog.json")
        self.assertEqual(log["last_dot_data_carried_over"][0]["copied"], ["Extra Greenhouses 1.dat"])

    def test_both_patchers_carry_after_the_copy_is_in_place(self) -> None:
        for name, title in (("fish_patcher.py", "Fish Tycoon"), ("plant_patcher.py", "Plant Tycoon")):
            text = (ROOT / "src" / name).read_text(encoding="utf-8")
            names = text.index('exe_names = sorted({p.name for p in output_fs.glob("*.exe")}')
            moved = text.index('shutil.move(str(output_fs), str(previous))')
            placed = text.index("os.replace(staging, output_fs)")
            carry = text.index(f'save_folder.carry_last_dot_data(output_fs, exe_names, "{title}")')
            self.assertLess(names, moved, name)          # the old copy's names, read before it is moved aside
            self.assertLess(placed, carry, name)         # copied only once the patch is in place


if __name__ == "__main__":
    unittest.main()
